#!/usr/bin/env python3
# Measurement report for a rendered WAV, using the MIDI markers for sections.
#
# What it does: prints the duration, sample rate and bit depth; integrated loudness, loudness
# range and true peak (ffmpeg ebur128 with peak=true); sample peak and clipped samples per
# channel; the short-term (3 s, BS.1770 K-weighted, from ffmpeg ebur128) loudness timeline; a
# table of sections taken from the MIDI markers (RMS, first and second half, sample peak,
# loudest short-term); the loudest moments; a loop check when the markers say "loop start" and
# "loop end"; and, with --raw, the raw peak and how often the limiter acts. --json writes all of it.
#
# How to run: python3 tools/analyze.py WAV MIDI [--raw RAW.wav] [--pre-gain -1.5]
#             [--limit-db -3] [--json OUT.json]

import argparse
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np
from scipy.io import wavfile

import midifile  # noqa: E402
from render import parse_ebur128  # noqa: E402

warnings.filterwarnings('ignore', message='Chunk')
SILENT_R128 = -120.0  # ffmpeg's floor for silent short-term frames


def db(v):
    """Amplitude to dB (20 log10). Zero gives -inf."""
    return 20 * math.log10(v) if v > 0 else float('-inf')


def fmt_time(t):
    """Seconds to m:ss.cc."""
    m = int(t // 60)
    s = t - 60 * m
    return f'{m}:{s:05.2f}'


def wav_format(path):
    """Read the fmt chunk: sample format (PCM or float), channels, sample rate, bits per sample."""
    with open(path, 'rb') as f:
        data = f.read()
    if data[:4] != b'RIFF' or data[8:12] != b'WAVE':
        raise SystemExit(f'{path}: not a WAV file')
    pos = 12
    while pos + 8 <= len(data):
        cid = data[pos:pos + 4]
        size = struct.unpack('<I', data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]
        if cid == b'fmt ':
            tag, ch, rate, _, _, bits = struct.unpack('<HHIIHH', body[:16])
            if tag == 0xFFFE and size >= 26:
                tag = struct.unpack('<H', body[24:26])[0]  # sub-format GUID: 1 PCM, 3 float
            return {'format': 'float' if tag == 3 else 'PCM', 'channels': ch, 'rate': rate, 'bits': bits}
        pos += 8 + size + (size & 1)
    raise SystemExit(f'{path}: no fmt chunk')


def read_samples(path):
    """Read samples as float64 (samples, channels) scaled to -1..1, plus the sample rate."""
    rate, x = wavfile.read(path)
    if x.ndim == 1:
        x = x[:, None]
    if x.dtype.kind == 'i':
        x = x.astype(np.float64) / float(2 ** (8 * x.dtype.itemsize - 1))
    return rate, x.astype(np.float64)


def ffmpeg_text(args):
    """Run ffmpeg and return its stderr text."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin'] + args, capture_output=True,
                       text=True, errors='replace')
    if r.returncode != 0:
        raise SystemExit('ffmpeg failed: ' + r.stderr[-1000:])
    return r.stderr


def short_term_timeline(path):
    """Short-term loudness (LUFS) every 0.1 s from ffmpeg's ebur128 metadata. Returns (times, values)."""
    with tempfile.TemporaryDirectory() as tmp:
        meta = os.path.join(tmp, 'r128.txt')
        ffmpeg_text(['-i', path, '-af', f'ebur128=metadata=1,ametadata=print:file={meta}', '-f', 'null', '-'])
        times, vals = [], []
        t = None
        with open(meta) as f:
            for line in f:
                m = re.search(r'pts_time:([\d.]+)', line)
                if line.startswith('frame:') and m:
                    t = float(m.group(1))
                elif line.startswith('lavfi.r128.S=') and t is not None:
                    v = float(line.split('=', 1)[1])
                    times.append(t)
                    vals.append(v)
    return np.array(times), np.array(vals)


def section_of(t, sections):
    """Name of the section that contains time t."""
    for s in sections:
        if s['start'] <= t < s['end']:
            return s['name']
    return sections[-1]['name'] if sections else '-'


def build_sections(mid, duration):
    """Sections from the MIDI markers: each runs to the next marker, the last to the end of the file."""
    marks = [m for m in mid.markers if m.time_s < duration]
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].time_s if i + 1 < len(marks) else duration
        out.append({'name': m.text, 'start': m.time_s, 'end': min(end, duration)})
    return out


def rms_db(seg):
    """RMS in dBFS over all channels of a (samples, channels) block."""
    if seg.size == 0:
        return float('-inf')
    return db(math.sqrt(float(np.mean(seg ** 2))))


def window(x, rate, t0, t1):
    """Samples between t0 and t1 seconds, clamped to the file."""
    a = max(int(round(t0 * rate)), 0)
    b = min(int(round(t1 * rate)), len(x))
    return x[a:b]


def limiter_share(raw, rate, sections, pre_gain, limit_db):
    """Share of samples above the limiter ceiling after the pre-gain, total and per section."""
    gain = 10 ** (pre_gain / 20)
    lim = 10 ** (limit_db / 20)
    total_over = int(np.sum(np.abs(raw) * gain > lim))
    per = []
    for s in sections:
        seg = window(raw, rate, s['start'], s['end'])
        n = seg.size
        over = int(np.sum(np.abs(seg) * gain > lim)) if n else 0
        per.append({'name': s['name'], 'over': over, 'share_pct': 100.0 * over / n if n else 0.0})
    return {'total_over': total_over, 'total_share_pct': 100.0 * total_over / raw.size,
            'limit_linear': lim, 'pre_gain_db': pre_gain, 'per_section': per}


def main():
    """Measure the WAV and print the report. --json also writes it as JSON."""
    ap = argparse.ArgumentParser(description='Measure a rendered WAV against its MIDI markers.')
    ap.add_argument('wav', help='rendered WAV to measure')
    ap.add_argument('midi', help='MIDI file the WAV was rendered from (for the markers)')
    ap.add_argument('--raw', help='raw render before the gain and limiter (enables limiter activity)')
    ap.add_argument('--pre-gain', type=float, default=-1.5, help='gain used before the limiter, dB (default -1.5)')
    ap.add_argument('--limit-db', type=float, default=-3.0, help='limiter ceiling, dBFS (default -3)')
    ap.add_argument('--json', help='also write the whole report to this JSON file')
    args = ap.parse_args()

    fmt = wav_format(args.wav)
    rate, x = read_samples(args.wav)
    n, nch = x.shape
    duration = n / rate
    mid = midifile.parse(args.midi)
    report = {'wav': args.wav, 'midi': args.midi}

    # Basic facts.
    bits = fmt['bits']
    report['basic'] = {'duration_s': duration, 'duration': fmt_time(duration), 'rate': rate,
                       'channels': nch, 'bits': bits, 'format': fmt['format']}
    print(f'File:      {args.wav}')
    print(f'Duration:  {duration:.3f} s ({fmt_time(duration)})')
    print(f'Format:    {rate} Hz, {bits}-bit {fmt["format"]}, {nch} channels')

    # Loudness and true peak.
    ff = parse_ebur128(ffmpeg_text(['-i', args.wav, '-af', 'ebur128=peak=true', '-f', 'null', '-']))
    report['loudness'] = ff
    print(f"Integrated {ff['integrated_lufs']} LUFS   LRA {ff['lra_lu']} LU   True peak {ff['true_peak_dbtp']} dBTP")

    # Sample peak and clipping.
    peak_idx = np.unravel_index(np.argmax(np.abs(x)), x.shape)
    peak = float(np.abs(x[peak_idx]))
    clip_per = [int(np.sum(np.abs(x[:, c]) >= 0.9999)) for c in range(nch)]
    peak_t = peak_idx[0] / rate
    report['sample_peak'] = {'dbfs': db(peak), 'time_s': peak_t, 'channel': int(peak_idx[1]),
                             'clipped_per_channel': clip_per}
    print(f'Sample peak {db(peak):.2f} dBFS at {fmt_time(peak_t)} (channel {peak_idx[1]})')
    print(f'Clipped samples (|x| >= 0.9999) per channel: {clip_per}')

    # Short-term timeline.
    times, st = short_term_timeline(args.wav)
    sections = build_sections(mid, duration)
    valid = st > SILENT_R128
    if valid.any():
        i = int(np.argmax(np.where(valid, st, -np.inf)))
        loud_t, loud_v = float(times[i]), float(st[i])
    else:
        loud_t, loud_v = 0.0, float('-inf')
    report['short_term'] = {'max_lufs': loud_v, 'time_s': loud_t,
                            'section': section_of(loud_t, sections), 'frames': int(len(st))}
    print(f'Loudest short-term {loud_v:.2f} LUFS at {fmt_time(loud_t)} in "{section_of(loud_t, sections)}"')
    print(f'Sample peak time: {fmt_time(peak_t)} in "{section_of(peak_t, sections)}"')

    # Section table.
    print()
    print('Sections (from MIDI markers)')
    cols = [('#', 2), ('Section', 44), ('Start', 8), ('End', 8), ('RMS', 8), ('1st half', 9), ('2nd half', 9),
            ('Delta', 7), ('Peak', 8), ('Max ST', 8), ('@', 8)]
    head = ' '.join(f'{name:>{w}}' if name in ('#', 'Start', 'End', 'RMS', '1st half', '2nd half', 'Delta', 'Peak', 'Max ST', '@') else f'{name:<{w}}' for name, w in cols)
    print(head)
    print('-' * len(head))
    rows = []
    for i, s in enumerate(sections, 1):
        seg = window(x, rate, s['start'], s['end'])
        half = len(seg) // 2
        r_all = rms_db(seg)
        r1 = rms_db(seg[:half])
        r2 = rms_db(seg[half:])
        pk = db(float(np.max(np.abs(seg)))) if seg.size else float('-inf')
        m = (times >= s['start']) & (times < s['end']) & valid
        if m.any():
            j = np.where(m)[0][np.argmax(st[m])]
            st_max, st_t = float(st[j]), float(times[j])
        else:
            st_max, st_t = float('-inf'), s['start']
        row = {'index': i, 'name': s['name'], 'start': s['start'], 'end': s['end'], 'rms_dbfs': r_all,
               'first_half_dbfs': r1, 'second_half_dbfs': r2, 'delta_db': r2 - r1, 'peak_dbfs': pk,
               'max_short_term_lufs': st_max, 'max_short_term_time_s': st_t}
        rows.append(row)
        print(f'{i:>2} {s["name"][:44]:<44} {fmt_time(s["start"]):>8} {fmt_time(s["end"]):>8} '
              f'{r_all:8.2f} {r1:9.2f} {r2:9.2f} {r2 - r1:7.2f} {pk:8.2f} {st_max:8.2f} {fmt_time(st_t):>8}')
    report['sections'] = rows

    # Loop check.
    starts = [m for m in mid.markers if 'loop start' in m.text.lower()]
    ends = [m for m in mid.markers if 'loop end' in m.text.lower()]
    if starts and ends:
        ls, le = starts[0].time_s, ends[0].time_s
        before_end = rms_db(window(x, rate, le - 2, le))
        after_start = rms_db(window(x, rate, ls, ls + 2))
        before_start = rms_db(window(x, rate, ls - 2, ls))
        loop = {'start_s': ls, 'end_s': le, 'start_samples': int(round(ls * rate)),
                'end_samples': int(round(le * rate)), 'rms_2s_before_end_dbfs': before_end,
                'rms_2s_after_start_dbfs': after_start, 'rms_2s_before_start_dbfs': before_start,
                'seam_diff_db': after_start - before_end, 'start_diff_db': after_start - before_start}
        report['loop'] = loop
        print()
        print('Loop check')
        print(f'  loop start {ls:.3f} s ({loop["start_samples"]} samples at {rate} Hz), '
              f'loop end {le:.3f} s ({loop["end_samples"]} samples)')
        print(f'  RMS 2 s before loop end  {before_end:.2f} dBFS')
        print(f'  RMS 2 s after loop start {after_start:.2f} dBFS')
        print(f'  RMS 2 s before loop start {before_start:.2f} dBFS')
        print(f'  seam: after start minus before end  {after_start - before_end:+.2f} dB')
        print(f'  start: after start minus before start {after_start - before_start:+.2f} dB')
    else:
        print('\nLoop check: no "loop start" and "loop end" markers found')

    # Raw render and limiter activity.
    if args.raw:
        rate_r, raw = read_samples(args.raw)
        raw_peak = db(float(np.max(np.abs(raw))))
        act = limiter_share(raw, rate_r, sections, args.pre_gain, args.limit_db)
        act['raw_peak_dbfs'] = raw_peak
        report['raw'] = act
        print()
        print(f'Raw peak {raw_peak:.2f} dBFS (before the {args.pre_gain:g} dB gain)')
        print(f'Limiter at {args.limit_db:g} dBFS: {act["total_share_pct"]:.4f} % of samples above it')
        for p in act['per_section']:
            print(f'  {p["name"][:44]:<44} {p["share_pct"]:8.4f} %  ({p["over"]} samples)')

    if args.json:
        with open(args.json, 'w') as f:
            json.dump(report, f, indent=2, default=lambda o: float(o) if isinstance(o, np.floating) else str(o))
        print(f'\nwrote {args.json}')


if __name__ == '__main__':
    main()
