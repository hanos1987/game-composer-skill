#!/usr/bin/env python3
# Per-bar short-term loudness of a rendered WAV, with pass/fail checks for a build-climax-fall arc.
#
# What it does: builds the bar grid from the MIDI (tempo map and time signature; bars run from
# bar 1 to the bar holding the last note-off, the rest is the tail), reads ffmpeg's ebur128
# momentary and short-term loudness every 0.1 s, and prints per bar the power mean and maximum
# of the short-term loudness, the power mean of the momentary loudness and the change from the
# bar before. Then a table of sections from the MIDI markers (integrated loudness of each section
# on its own, short-term mean and maximum, first and last bar), then the arc checks: a near-
# monotonic build up to the climax section, the climax at least 4 LU above every earlier section,
# the loudest bar inside the climax, and a fall after it. --json writes all of it, --png a chart.
#
# How to run: python3 tools/barlufs.py WAV MIDI [--climax N] [--tol 1.0] [--json OUT.json]
#             [--png OUT.png]

import argparse
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np

import midifile  # noqa: E402

SILENT_LUFS = -70.0       # short-term or momentary values below this count as silence
BAR_LOW, BAR_HIGH = -50.0, -5.0   # LUFS range of the ASCII bar
BAR_WIDTH = 30            # characters of the ASCII bar at BAR_HIGH
CLIMAX_MARGIN_LU = 4.0    # the climax must be this far above every earlier section (integrated)
MAX_BUILD_DIPS = 2        # build bars allowed more than --tol below the running maximum
MIN_SPEARMAN = 0.9        # rank correlation of bar index and loudness the build needs


def fmt_time(t):
    """Seconds to m:ss.cc (rounded to centiseconds first, so 119.9999 prints 2:00.00)."""
    t = round(t, 2)
    m = int(t // 60)
    s = t - 60 * m
    return f'{m}:{s:05.2f}'


def fmt_lufs(v, width=7):
    """A loudness value with two decimals, or 'silent' when it is -inf."""
    return f'{v:{width}.2f}' if math.isfinite(v) else f'{"silent":>{width}}'


def power_mean(values):
    """Power mean of loudness values in dB: 10 log10(mean(10^(v/10))). Silence is left out."""
    v = np.asarray(values, dtype=float)
    v = v[v >= SILENT_LUFS]
    if v.size == 0:
        return float('-inf')
    return float(10 * np.log10(np.mean(10 ** (v / 10))))


def wav_duration(path):
    """Length of a WAV in seconds, from its fmt and data chunk headers (no samples are read)."""
    with open(path, 'rb') as f:
        head = f.read(12)
        if head[:4] != b'RIFF' or head[8:12] != b'WAVE':
            raise SystemExit(f'{path}: not a WAV file')
        rate = align = None
        while True:
            ch = f.read(8)
            if len(ch) < 8:
                break
            cid, size = ch[:4], struct.unpack('<I', ch[4:])[0]
            if cid == b'fmt ':
                body = f.read(size)
                _, _, rate, _, align = struct.unpack('<HHIIH', body[:14])
                if size & 1:
                    f.seek(1, 1)
            elif cid == b'data':
                if not rate or not align:
                    raise SystemExit(f'{path}: data chunk before fmt chunk')
                if size == 0xFFFFFFFF:   # streamed WAV with an unknown size: use the file size
                    size = os.path.getsize(path) - f.tell()
                return size / align / rate
            else:
                f.seek(size + (size & 1), 1)
    raise SystemExit(f'{path}: no data chunk')


def ffmpeg_text(args):
    """Run ffmpeg and return its stderr text."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin'] + args, capture_output=True,
                       text=True, errors='replace')
    if r.returncode != 0:
        raise SystemExit('ffmpeg failed: ' + r.stderr[-1000:])
    return r.stderr


def integrated_from_summary(text):
    """Integrated loudness from the Summary block of ffmpeg's ebur128 filter. -70 or less gives -inf."""
    i = text.rfind('Integrated loudness:')
    m = re.search(r'I:\s+(-?[\d.]+|-?inf) LUFS', text[i:]) if i >= 0 else None
    if not m:
        raise SystemExit('ffmpeg ebur128 printed no integrated loudness')
    v = float(m.group(1))
    return v if v > SILENT_LUFS else float('-inf')


def loudness_frames(path):
    """Momentary and short-term loudness every 0.1 s from ffmpeg's ebur128 metadata.

    Returns (ends, M, S, integrated). ffmpeg stamps each value with the start time of its 0.1 s
    frame, but the window includes that frame, so the window actually ends one frame later; ends
    holds those end times. integrated is the whole-file integrated loudness from the same run.
    """
    with tempfile.TemporaryDirectory() as tmp:
        meta = os.path.join(tmp, 'r128.txt')
        err = ffmpeg_text(['-i', path, '-af', f'ebur128=metadata=1,ametadata=print:file={meta}',
                           '-f', 'null', '-'])
        times, mom, short = [], [], []
        t = m_val = None
        with open(meta) as f:
            for line in f:
                if line.startswith('frame:'):
                    m = re.search(r'pts_time:([\d.]+)', line)
                    t = float(m.group(1)) if m else None
                    m_val = None
                elif line.startswith('lavfi.r128.M=') and t is not None:
                    m_val = float(line.split('=', 1)[1])
                elif line.startswith('lavfi.r128.S=') and t is not None:
                    times.append(t)
                    mom.append(m_val if m_val is not None else float('-inf'))
                    short.append(float(line.split('=', 1)[1]))
    times = np.array(times)
    step = float(np.median(np.diff(times))) if len(times) > 1 else 0.1
    return times + step, np.array(mom), np.array(short), integrated_from_summary(err)


def section_integrated(path, start, end):
    """BS.1770 gated integrated loudness of the WAV between start and end seconds (ffmpeg atrim)."""
    if end - start < 0.4:
        return float('-inf')
    err = ffmpeg_text(['-i', path, '-af', f'atrim=start={start:.6f}:end={end:.6f},ebur128',
                       '-f', 'null', '-'])
    return integrated_from_summary(err)


def time_signatures(mid):
    """Time signature changes (FF 58) as a sorted list of (tick, numerator, denominator). Default 4/4."""
    ts = {0: (4, 4)}
    for t in mid.tracks:
        for e in t.events:
            if e.kind == 'meta' and e.meta == 0x58 and len(e.data) >= 2:
                ts[e.tick] = (e.data[0], 2 ** e.data[1])
    return sorted((tick, n, d) for tick, (n, d) in ts.items())


def bar_grid(mid):
    """Bar start and end times (seconds) from bar 1 to the bar that holds the last note-off.

    A bar lasts numerator * 4 / denominator quarter notes. A time signature change that falls
    inside a bar starts a new bar there (the bar before it is cut short).
    Returns a list of dicts with bar, start, end, start_tick, end_tick, numerator, denominator.
    """
    if mid.division & 0x8000:
        raise SystemExit('SMPTE-timed MIDI has no bars; this tool needs ticks per quarter note')
    sigs = time_signatures(mid)
    last_off = mid.last_note_off_s
    bars = []
    tick = 0
    while True:
        start = mid.tick_to_s(tick)
        if bars and start >= last_off - 1e-9:
            break
        num, den = next((n, d) for tk, n, d in reversed(sigs) if tk <= tick)
        end_tick = tick + int(round(num * 4 / den * mid.division))
        nxt = [tk for tk, _, _ in sigs if tick < tk < end_tick]
        if nxt:
            end_tick = nxt[0]
        bars.append({'bar': len(bars) + 1, 'start': start, 'end': mid.tick_to_s(end_tick),
                     'start_tick': tick, 'end_tick': end_tick, 'numerator': num, 'denominator': den})
        tick = end_tick
        if not mid.notes:
            break
    return bars


def short_name(name):
    """Short label for a section: the part before the first '.' when that is short (e.g. 'VI'), else 12 chars."""
    head = name.split('.', 1)[0].strip()
    if '.' in name and 0 < len(head) <= 5:
        return head
    return name[:12]


def frames_in(ends, t0, t1):
    """Mask of the frames whose window ends in (t0, t1]."""
    return (ends > t0) & (ends <= t1)


def measure_span(ends, mom, short, t0, t1):
    """Short-term mean and max (with its time) and momentary mean of the frames in (t0, t1]."""
    sel = frames_in(ends, t0, t1)
    s = short[sel]
    loud = s >= SILENT_LUFS
    if loud.any():
        j = int(np.argmax(np.where(loud, s, -np.inf)))
        st_max, st_max_t = float(s[j]), float(ends[sel][j])
    else:
        st_max, st_max_t = float('-inf'), None
    return {'st_mean': power_mean(s), 'st_max': st_max, 'st_max_time': st_max_t,
            'm_mean': power_mean(mom[sel]), 'frames': int(sel.sum())}


def build_sections(mid, music_end):
    """Sections from the MIDI markers: each runs to the next marker, the last to the end of the music."""
    marks = [m for m in mid.markers if m.time_s < music_end - 1e-9]
    if not marks or marks[0].time_s > 1e-9:
        marks = [midifile.Marker('(before first marker)', 0, 0.0)] + marks
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].time_s if i + 1 < len(marks) else music_end
        out.append({'index': i + 1, 'name': m.text, 'short': short_name(m.text), 'start': m.time_s, 'end': end})
    return out


def section_of_time(t, sections):
    """Section dict that contains time t (the last one when t is past them all)."""
    for s in sections:
        if s['start'] - 1e-9 <= t < s['end'] - 1e-9:
            return s
    return sections[-1]


def ascii_bar(v):
    """A row of # scaled from BAR_LOW (empty) to BAR_HIGH (BAR_WIDTH characters)."""
    if not math.isfinite(v):
        return ''
    n = round((min(max(v, BAR_LOW), BAR_HIGH) - BAR_LOW) / (BAR_HIGH - BAR_LOW) * BAR_WIDTH)
    return '#' * n


def spearman(x, y):
    """Spearman rank correlation of x and y (average ranks for ties). nan with fewer than 3 points."""
    if len(x) < 3:
        return float('nan')
    from scipy.stats import spearmanr
    rho = spearmanr(x, y)[0]
    return float(rho)


def check_build(bars, climax, tol):
    """Build check over the bars before the climax section: rise, slope, rank correlation and dips."""
    build = [b for b in bars if b['bar'] < climax['first_bar']]
    loud = [b for b in build if math.isfinite(b['st_mean'])]
    res = {'name': 'build near-monotonic', 'bars': [build[0]['bar'], build[-1]['bar']] if build else None}
    if len(loud) < 3:
        res.update(status='FAIL', reason='fewer than 3 non-silent bars before the climax')
        return res
    idx = np.array([b['bar'] for b in loud], dtype=float)
    val = np.array([b['st_mean'] for b in loud])
    rise = float(build[-1]['st_mean'] - loud[0]['st_mean']) if math.isfinite(build[-1]['st_mean']) else float('-inf')
    slope = float(np.polyfit(idx, val, 1)[0])
    rho = spearman(idx, val)
    drops, dips = [], []
    run_max = float('-inf')
    prev = None
    for b in loud:
        v = b['st_mean']
        if prev is not None and v < prev['st_mean'] - tol:
            drops.append({'bar': b['bar'], 'change': v - prev['st_mean']})
        if v < run_max - tol:
            dips.append({'bar': b['bar'], 'below_max': v - run_max})
        run_max = max(run_max, v)
        prev = b
    ok = len(dips) <= MAX_BUILD_DIPS and rho >= MIN_SPEARMAN
    res.update(status='PASS' if ok else 'FAIL', total_rise_lu=rise, first_loud_bar=loud[0]['bar'],
               slope_lu_per_bar=slope, spearman=rho, drops=drops, below_running_max=dips,
               rule=f'at most {MAX_BUILD_DIPS} bars more than {tol:g} LU below the running max '
                    f'and Spearman >= {MIN_SPEARMAN}')
    return res


def check_margin(sections, climax):
    """Climax margin: integrated and st_max of the climax minus the highest of any earlier section."""
    earlier = [s for s in sections if s['index'] < climax['index']]
    res = {'name': 'climax margin'}
    if not earlier:
        res.update(status='FAIL', reason='the climax is the first section, nothing builds to it')
        return res
    top_i = max(earlier, key=lambda s: s['integrated'])
    top_m = max(earlier, key=lambda s: s['st_max'])
    mi = climax['integrated'] - top_i['integrated']
    mm = climax['st_max'] - top_m['st_max']
    res.update(status='PASS' if mi >= CLIMAX_MARGIN_LU else 'FAIL', integrated_margin_lu=mi,
               integrated_vs=top_i['short'], st_max_margin_lu=mm, st_max_vs=top_m['short'],
               rule=f'integrated margin >= {CLIMAX_MARGIN_LU:g} LU')
    return res


def check_loudest_bar(bars, climax):
    """The loudest bar of the piece (by st_mean) lies inside the climax section."""
    loud = [b for b in bars if math.isfinite(b['st_mean'])]
    res = {'name': 'loudest bar in climax'}
    if not loud:
        res.update(status='FAIL', reason='every bar is silent')
        return res
    top = max(loud, key=lambda b: b['st_mean'])
    inside = climax['first_bar'] <= top['bar'] <= climax['last_bar']
    res.update(status='PASS' if inside else 'FAIL', bar=top['bar'], st_mean=top['st_mean'],
               section=top['section'], climax_bars=[climax['first_bar'], climax['last_bar']])
    return res


def check_fall(sections, climax):
    """Fall: every later section is below the climax (integrated) and the last one is the quietest of them."""
    later = [s for s in sections if s['index'] > climax['index']]
    res = {'name': 'fall after climax'}
    if not later:
        res.update(status='FAIL', reason='no section after the climax')
        return res
    below = [s['integrated'] < climax['integrated'] for s in later]
    last = later[-1]
    last_quietest = all(last['integrated'] <= s['integrated'] for s in later)
    res.update(status='PASS' if all(below) and last_quietest else 'FAIL',
               later=[{'section': s['short'], 'integrated': s['integrated'], 'below_climax': b}
                      for s, b in zip(later, below)],
               all_below_climax=all(below), last_is_quietest=last_quietest,
               drop_to_last_lu=climax['integrated'] - last['integrated'])
    return res


def print_checks(checks, tol):
    """Print each arc check with PASS/FAIL and its numbers."""
    print()
    print('Arc checks')
    for c in checks:
        print(f'  [{c["status"]}] {c["name"]}')
        if 'reason' in c:
            print(f'         {c["reason"]}')
            continue
        if c['name'] == 'build near-monotonic':
            print(f'         bars {c["bars"][0]}-{c["bars"][1]}: total rise {c["total_rise_lu"]:+.2f} LU '
                  f'(bar {c["first_loud_bar"]} to bar {c["bars"][1]}), slope {c["slope_lu_per_bar"]:+.3f} LU/bar, '
                  f'Spearman {c["spearman"]:.3f}')
            d = ', '.join(f'{x["bar"]} ({x["change"]:+.2f})' for x in c['drops']) or 'none'
            print(f'         drops of more than {tol:g} LU from the bar before: {d}')
            d = ', '.join(f'{x["bar"]} ({x["below_max"]:+.2f})' for x in c['below_running_max']) or 'none'
            print(f'         more than {tol:g} LU below the running max: {d}')
            print(f'         rule: {c["rule"]}')
        elif c['name'] == 'climax margin':
            print(f'         integrated {c["integrated_margin_lu"]:+.2f} LU over {c["integrated_vs"]}, '
                  f'st_max {c["st_max_margin_lu"]:+.2f} LU over {c["st_max_vs"]} (rule: {c["rule"]})')
        elif c['name'] == 'loudest bar in climax':
            print(f'         loudest bar {c["bar"]} ({c["st_mean"]:.2f} LUFS, section {c["section"]}); '
                  f'climax bars {c["climax_bars"][0]}-{c["climax_bars"][1]}')
        elif c['name'] == 'fall after climax':
            later = ', '.join(f'{x["section"]} {fmt_lufs(x["integrated"], 0)}' for x in c['later'])
            print(f'         after the climax: {later}')
            print(f'         all below the climax: {"yes" if c["all_below_climax"] else "no"}; '
                  f'last section quietest of them: {"yes" if c["last_is_quietest"] else "no"}; '
                  f'drop from climax to last section {c["drop_to_last_lu"]:.2f} LU')


def plot(path, title, bars, sections, climax):
    """Write the per-bar chart: st_mean and st_max per bar, shaded sections, the climax-minus-4 LU line."""
    try:
        import matplotlib
    except ImportError:
        raise SystemExit('barlufs.py --png needs matplotlib (optional): .venv/bin/python -m pip install matplotlib')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def nan_inf(v):
        """-inf (silence) becomes nan so the line breaks there."""
        return v if math.isfinite(v) else float('nan')

    x = [b['bar'] for b in bars]
    mean = [nan_inf(b['st_mean']) for b in bars]
    mx = [nan_inf(b['st_max']) for b in bars]
    finite = [v for v in mean + mx if math.isfinite(v)]
    ref = climax['integrated'] - CLIMAX_MARGIN_LU
    if math.isfinite(ref):
        finite.append(ref)
    lo = math.floor(min(finite) - 3) if finite else -60
    hi = math.ceil(max(finite) + 3) if finite else 0

    plt.rcParams.update({'font.size': 13})
    fig, ax = plt.subplots(figsize=(16, 7), dpi=100)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    for k, s in enumerate(sections):
        if s['first_bar'] is None:
            continue
        x0, x1 = s['first_bar'] - 0.5, s['last_bar'] + 0.5
        if k % 2 == 0:
            ax.axvspan(x0, x1, color='#eceff4', zorder=0)
        if s['index'] == climax['index']:
            ax.axvspan(x0, x1, color='#fde2d6', zorder=0)
        ax.text((x0 + x1) / 2, hi - 0.4, s['short'], ha='center', va='top', fontsize=13,
                fontweight='bold' if s['index'] == climax['index'] else 'normal', color='#333333')
    ax.plot(x, mx, color='#9db8d9', linewidth=1.6, marker='.', markersize=6, label='short-term max', zorder=2)
    ax.plot(x, mean, color='#1f4e8c', linewidth=2.4, marker='o', markersize=5, label='short-term mean', zorder=3)
    if math.isfinite(ref):
        ax.axhline(ref, color='#c0392b', linestyle=':', linewidth=1.8, zorder=1,
                   label=f'climax integrated - {CLIMAX_MARGIN_LU:g} LU ({ref:.1f} LUFS)')
    ax.set_xlim(0.5, bars[-1]['bar'] + 0.5)
    ax.set_ylim(lo, hi)
    step = 1 if len(bars) <= 40 else 2 if len(bars) <= 80 else 4
    ax.set_xticks(list(range(1, bars[-1]['bar'] + 1, step)))
    ax.set_xlabel('Bar')
    ax.set_ylabel('LUFS')
    ax.set_title(title, fontsize=16)
    ax.grid(axis='y', color='#dddddd', linewidth=0.8, zorder=0)
    ax.legend(loc='lower right', fontsize=12, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(path, facecolor='white')
    plt.close(fig)


def json_safe(o):
    """Copy of o with -inf and nan floats turned into None, so the JSON stays standard."""
    if isinstance(o, dict):
        return {k: json_safe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [json_safe(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return float(o) if math.isfinite(o) else None
    if isinstance(o, np.integer):
        return int(o)
    return o


def main():
    """Measure every bar and section of the WAV, print the tables and the arc checks."""
    ap = argparse.ArgumentParser(description='Per-bar short-term loudness of a WAV and build-climax-fall checks.')
    ap.add_argument('wav', help='rendered WAV to measure')
    ap.add_argument('midi', help='MIDI file the WAV was rendered from (bars, tempo map, markers)')
    ap.add_argument('--climax', type=int, help='climax section number, 1-based (default: loudest integrated)')
    ap.add_argument('--tol', type=float, default=1.0, help='LU a build bar may drop before it counts (default 1.0)')
    ap.add_argument('--json', help='also write bars, sections and checks to this JSON file')
    ap.add_argument('--png', help='also write a chart to this PNG file (1600x700)')
    args = ap.parse_args()

    mid = midifile.parse(args.midi)
    duration = wav_duration(args.wav)
    grid = bar_grid(mid)
    music_end = grid[-1]['end']
    ends, mom, short, whole_i = loudness_frames(args.wav)
    sections = build_sections(mid, music_end)

    # Bars.
    bars = []
    prev = None
    for g in grid:
        m = measure_span(ends, mom, short, g['start'], g['end'])
        sec = section_of_time(g['start'], sections)
        change = (m['st_mean'] - prev) if prev is not None and math.isfinite(prev) and math.isfinite(m['st_mean']) else None
        bars.append({'bar': g['bar'], 'start': g['start'], 'end': g['end'],
                     'time_signature': f'{g["numerator"]}/{g["denominator"]}', 'section': sec['short'],
                     'section_index': sec['index'], **m, 'change': change})
        prev = m['st_mean']
    tail = None
    if duration > music_end + 1e-6:
        tail = {'start': music_end, 'end': duration, **measure_span(ends, mom, short, music_end, duration + 1)}

    print(f'File:      {args.wav}')
    print(f'Duration:  {duration:.3f} s ({fmt_time(duration)}), music ends {music_end:.3f} s '
          f'({fmt_time(music_end)}), integrated {fmt_lufs(whole_i, 0)} LUFS')
    print(f'Bars:      {len(bars)}, tempo changes: '
          + ', '.join(f'{bpm:.2f} bpm at {fmt_time(t)}' for t, bpm in mid.tempo_bpm))
    print('Short-term values are 3 s windows; each frame is assigned to the bar its window ends in.')
    print()
    print(f'{"Bar":>4} {"Start":>8} {"Sec":<5} {"ST mean":>7} {"ST max":>7} {"M mean":>7} {"Change":>7}  '
          f'({BAR_LOW:g} to {BAR_HIGH:g} LUFS)')
    print('-' * 80)
    for b in bars:
        ch = f'{b["change"]:+7.2f}' if b['change'] is not None else f'{"-":>7}'
        print(f'{b["bar"]:>4} {fmt_time(b["start"]):>8} {b["section"][:5]:<5} {fmt_lufs(b["st_mean"])} '
              f'{fmt_lufs(b["st_max"])} {fmt_lufs(b["m_mean"])} {ch}  {ascii_bar(b["st_mean"])}')
    if tail:
        print(f'{"tail":>4} {fmt_time(tail["start"]):>8} {"":<5} {fmt_lufs(tail["st_mean"])} '
              f'{fmt_lufs(tail["st_max"])} {fmt_lufs(tail["m_mean"])} {"-":>7}  {ascii_bar(tail["st_mean"])}'
              f'   (to {fmt_time(duration)}, not checked)')

    # Sections.
    for s in sections:
        inside = [b['bar'] for b in bars if b['section_index'] == s['index']]
        s['first_bar'] = inside[0] if inside else None
        s['last_bar'] = inside[-1] if inside else None
        s['integrated'] = section_integrated(args.wav, s['start'], s['end'])
        m = measure_span(ends, mom, short, s['start'], s['end'])
        s.update(st_mean=m['st_mean'], st_max=m['st_max'], st_max_time=m['st_max_time'])
    print()
    print('Sections (from MIDI markers; integrated = each section measured on its own)')
    head = (f'{"#":>2} {"Section":<40} {"Bars":>7} {"Start":>8} {"End":>8} {"Integr":>7} {"ST mean":>7} '
            f'{"ST max":>7} {"@":>8}')
    print(head)
    print('-' * len(head))
    for s in sections:
        bars_txt = f'{s["first_bar"]}-{s["last_bar"]}' if s['first_bar'] else '-'
        at = fmt_time(s['st_max_time']) if s['st_max_time'] is not None else '-'
        print(f'{s["index"]:>2} {s["name"][:40]:<40} {bars_txt:>7} {fmt_time(s["start"]):>8} {fmt_time(s["end"]):>8} '
              f'{fmt_lufs(s["integrated"])} {fmt_lufs(s["st_mean"])} {fmt_lufs(s["st_max"])} {at:>8}')

    # Climax and checks.
    if args.climax is not None:
        if not 1 <= args.climax <= len(sections):
            raise SystemExit(f'--climax must be 1 to {len(sections)}')
        climax = sections[args.climax - 1]
        how = 'from --climax'
    else:
        climax = max(sections, key=lambda s: s['integrated'])
        how = 'loudest integrated'
    if climax['first_bar'] is None:
        raise SystemExit(f'climax section "{climax["name"]}" holds no bars')
    print()
    print(f'Climax: section {climax["index"]} "{climax["name"]}" ({how}), bars {climax["first_bar"]}-'
          f'{climax["last_bar"]}, integrated {fmt_lufs(climax["integrated"], 0)} LUFS')
    checks = [check_build(bars, climax, args.tol), check_margin(sections, climax),
              check_loudest_bar(bars, climax), check_fall(sections, climax)]
    print_checks(checks, args.tol)
    passed = sum(c['status'] == 'PASS' for c in checks)
    print(f'\n{passed} of {len(checks)} checks pass')

    if args.json:
        report = {'wav': args.wav, 'midi': args.midi, 'duration_s': duration, 'music_end_s': music_end,
                  'integrated_lufs': whole_i, 'tol_lu': args.tol, 'climax_index': climax['index'],
                  'climax_chosen': how, 'bars': bars, 'tail': tail, 'sections': sections, 'checks': checks}
        with open(args.json, 'w') as f:
            json.dump(json_safe(report), f, indent=2)
        print(f'wrote {args.json}')
    if args.png:
        title = os.path.splitext(os.path.basename(args.wav))[0] + ': short-term loudness per bar'
        plot(args.png, title, bars, sections, climax)
        print(f'wrote {args.png}')


if __name__ == '__main__':
    main()
