#!/usr/bin/env python3
# How legato and how human a MIDI score is, track by track, to show a revision flows better.
#
# What it does: for every track with notes it pairs each note with the note that follows it in
# the same line (same track and channel; the next onset must come after the middle of the note
# and within --window seconds of its end, matched greedily, closest first) and measures the gap
# or overlap between them; counts same-pitch re-strikes (a pitch struck again within 3 ms of its
# own note-off, as block chords do with held common tones); how far onsets sit from the grid;
# velocity spread; CC11 expression movement and CC64 pedal presses. Drum tracks (channel 9) are
# listed but get no line metrics. Then a pooled "melody/line" summary over the string, choir,
# brass, reed and pipe tracks (GM programs 40-79) or over --tracks. --compare B prints both files
# and a side-by-side summary; --json writes all of it.
#
# How to run: python3 tools/flowstats.py MIDI [--compare MIDI_B] [--tracks NAME,NAME,...]
#             [--window 0.35] [--json OUT.json]

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midifile  # noqa: E402

DRUM_CH = 9            # GM percussion channel (0-based)
TOUCH_MS = 3.0         # gaps within +-3 ms count as touching; re-strikes within 3 ms
LINE_PROGRAMS = range(40, 80)   # GM strings, ensemble/choir, brass, reeds, pipes


def mean(values):
    """Arithmetic mean, or None for an empty list."""
    return sum(values) / len(values) if values else None


def pct(part, whole):
    """part as a percentage of whole, or None when whole is zero."""
    return 100.0 * part / whole if whole else None


def line_pairs(notes, window):
    """Match each note to at most one successor in its line. Returns (pairs, phrase_ends).

    notes all share a track and channel. A pair is (gap_ms, note, successor); a successor must
    start after the middle of the note and within window seconds of its end.
    """
    cands = []
    for i, n in enumerate(notes):
        half = n.start_s + 0.5 * (n.end_s - n.start_s)
        for j, m in enumerate(notes):
            if m.start_s > half and abs(m.start_s - n.end_s) <= window:
                cands.append((abs(m.start_s - n.end_s), abs(m.pitch - n.pitch), i, j))
    cands.sort()
    used_from, used_to, pairs = set(), set(), []
    for _, _, i, j in cands:
        if i not in used_from and j not in used_to:
            used_from.add(i)
            used_to.add(j)
            pairs.append(((notes[j].start_s - notes[i].end_s) * 1000.0, notes[i], notes[j]))
    return pairs, len(notes) - len(used_from)


def pair_metrics(gaps, ends):
    """Summary of a list of signed gaps in ms (negative = overlap) plus the phrase-end count."""
    over = [g for g in gaps if g < -TOUCH_MS]
    touch = [g for g in gaps if -TOUCH_MS <= g <= TOUCH_MS]
    pos = [g for g in gaps if g > TOUCH_MS]
    return {'pairs': len(gaps), 'gap_mean_ms': mean(gaps),
            'pos_gap_mean_ms': mean([g for g in gaps if g > 0]),
            'overlap_pct': pct(len(over), len(gaps)), 'touch_pct': pct(len(touch), len(gaps)),
            'gap_pct': pct(len(pos), len(gaps)), 'overlap_mean_ms': mean(over),
            'phrase_ends': ends}


def restrikes(notes):
    """Count note-ons whose previous note of the same pitch and channel ended 0-3 ms before."""
    last_end = {}
    count = 0
    for n in sorted(notes, key=lambda n: (n.start_s, n.pitch)):
        key = (n.ch, n.pitch)
        if key in last_end and 0.0 <= (n.start_s - last_end[key]) * 1000.0 <= TOUCH_MS:
            count += 1
        last_end[key] = max(last_end.get(key, n.end_s), n.end_s)
    return count


def timing(mid, ticks):
    """(count off the 1/32 grid, mean ms from each onset to the nearest 1/16 line)."""
    g32, g16 = mid.division / 8, mid.division / 4
    off = sum(1 for t in ticks if t % g32 != 0)
    dists = [abs(mid.tick_to_s(t) - mid.tick_to_s(round(t / g16) * g16)) * 1000.0 for t in ticks]
    return off, mean(dists)


def turning_points(values):
    """Direction changes in a value sequence: sign changes of successive non-zero differences."""
    diffs = [b - a for a, b in zip(values, values[1:]) if b != a]
    return sum(1 for a, b in zip(diffs, diffs[1:]) if (a > 0) != (b > 0))


def track_stats(mid, t, window):
    """All metrics of one track as a dict (line metrics are None for drum tracks)."""
    notes = t.notes
    drum = all(n.ch == DRUM_CH for n in notes)
    on_ticks = [e.tick for e in t.events if e.kind == 'note_on']
    span = max(n.end_s for n in notes) - min(n.start_s for n in notes)
    vels = [n.vel for n in notes]
    vmean = mean(vels)
    off, grid_ms = timing(mid, on_ticks)
    cc11 = [e for e in t.events if e.kind == 'cc' and e.d1 == 11]
    vals = [e.d2 for e in cc11]
    moved = sum(abs(b - a) for a, b in zip(vals, vals[1:]))
    cc64 = [e.d2 for e in t.events if e.kind == 'cc' and e.d1 == 64]
    presses = sum(1 for a, b in zip([0] + cc64, cc64) if a < 64 <= b)
    s = {'index': t.index, 'name': t.name, 'program': t.programs[0][3] if t.programs else None,
         'drum': drum, 'notes': len(notes), 'span_s': span,
         'offgrid_count': off, 'offgrid_pct': pct(off, len(on_ticks)), 'grid16_ms': grid_ms,
         'vel_mean': vmean, 'vel_sd': math.sqrt(mean([(v - vmean) ** 2 for v in vels])),
         'vel_distinct': len(set(vels)),
         'cc11_events': len(cc11), 'cc11_per_min': len(cc11) / (span / 60) if span > 0 else None,
         'cc11_turns': turning_points(vals), 'cc11_min': min(vals) if vals else None,
         'cc11_max': max(vals) if vals else None, 'cc11_move_per_s': moved / span if span > 0 else None,
         'cc64_events': len(cc64), 'cc64_presses': presses, 'gaps_ms': []}
    if drum:
        s.update({k: None for k in pair_metrics([], 0)})
        s.update({'restrikes': None, 'restrike_pct': None})
        return s
    ends = 0
    for ch in sorted({n.ch for n in notes}):
        pairs, e = line_pairs([n for n in notes if n.ch == ch], window)
        s['gaps_ms'] += [p[0] for p in pairs]
        ends += e
    s.update(pair_metrics(s['gaps_ms'], ends))
    s['restrikes'] = restrikes(notes)
    s['restrike_pct'] = pct(s['restrikes'], len(notes))
    return s


def aggregate(tracks, names):
    """Pool the line tracks: the --tracks names when given, else GM programs 40-79."""
    if names:
        sel = [s for s in tracks if s['name'] in names and not s['drum']]
    else:
        sel = [s for s in tracks if s['program'] in LINE_PROGRAMS and not s['drum']]
    gaps = [g for s in sel for g in s['gaps_ms']]
    notes = sum(s['notes'] for s in sel)
    span_min = sum(s['span_s'] for s in sel) / 60
    cc11 = sum(s['cc11_events'] for s in sel)
    agg = {'tracks': [s['name'] for s in sel], 'notes': notes}
    agg.update(pair_metrics(gaps, sum(s['phrase_ends'] for s in sel)))
    agg.update({'restrike_pct': pct(sum(s['restrikes'] for s in sel), notes),
                'offgrid_pct': pct(sum(s['offgrid_count'] for s in sel), notes),
                'cc11_events': cc11, 'cc11_per_min': cc11 / span_min if span_min > 0 else None,
                'cc11_turns': sum(s['cc11_turns'] for s in sel)})
    return agg


def analyze(path, window, names):
    """Parse a MIDI file and return {'file', 'tracks': [...], 'aggregate': {...}}."""
    mid = midifile.parse(path)
    tracks = [track_stats(mid, t, window) for t in mid.tracks if t.has_notes]
    return {'file': path, 'tracks': tracks, 'aggregate': aggregate(tracks, names)}


def num(v, width, dec=1):
    """A number right-aligned in width with dec decimals, or '-' when it is None."""
    if v is None:
        return f'{"-":>{width}}'
    return f'{v:{width}.{dec}f}' if dec else f'{int(v):{width}d}'


COLUMNS = [  # header, key, width, decimals
    ('trk', 'index', 3, 0), ('prg', 'program', 3, 0), ('notes', 'notes', 5, 0),
    ('pairs', 'pairs', 5, 0), ('gap', 'gap_mean_ms', 6, 1), ('+gap', 'pos_gap_mean_ms', 6, 1),
    ('ovl%', 'overlap_pct', 5, 0), ('tch%', 'touch_pct', 5, 0), ('gap%', 'gap_pct', 5, 0),
    ('ovlms', 'overlap_mean_ms', 6, 1), ('ends', 'phrase_ends', 4, 0),
    ('rstk', 'restrikes', 4, 0), ('rs%', 'restrike_pct', 5, 1), ('off%', 'offgrid_pct', 5, 1),
    ('gridms', 'grid16_ms', 6, 1), ('vel', 'vel_mean', 5, 1), ('velsd', 'vel_sd', 5, 1),
    ('vels', 'vel_distinct', 4, 0), ('cc11', 'cc11_events', 5, 0), ('/min', 'cc11_per_min', 6, 1),
    ('turn', 'cc11_turns', 4, 0), ('range', None, 7, 0), ('mov/s', 'cc11_move_per_s', 6, 1),
    ('cc64', 'cc64_events', 4, 0), ('ped', 'cc64_presses', 3, 0),
]
NAME_W = 20


def print_table(result):
    """Print the per-track table of one analyzed file."""
    print(f'\n{result["file"]}')
    print(f'{"track":<{NAME_W}} ' + ' '.join(f'{h:>{w}}' for h, _, w, _ in COLUMNS))
    for s in result['tracks']:
        cells = []
        for _, key, w, dec in COLUMNS:
            if key is None:
                rng = f'{s["cc11_min"]}-{s["cc11_max"]}' if s['cc11_events'] else '-'
                cells.append(f'{rng:>{w}}')
            else:
                cells.append(num(s[key], w, dec))
        name = s['name'][:NAME_W - 2] + (' *' if s['drum'] else '')
        print(f'{name:<{NAME_W}} ' + ' '.join(cells))
    if any(s['drum'] for s in result['tracks']):
        print('* drum track (channel 9): no line or re-strike metrics')


AGG_ROWS = [  # label, key, decimals
    ('notes', 'notes', 0), ('line pairs', 'pairs', 0), ('mean signed gap ms', 'gap_mean_ms', 1),
    ('mean positive gap ms', 'pos_gap_mean_ms', 1), ('overlap %', 'overlap_pct', 1),
    ('touch %', 'touch_pct', 1), ('gap %', 'gap_pct', 1), ('mean overlap ms', 'overlap_mean_ms', 1),
    ('phrase ends', 'phrase_ends', 0), ('same-pitch re-strike %', 'restrike_pct', 1),
    ('off 1/32 grid %', 'offgrid_pct', 1), ('CC11 events', 'cc11_events', 0),
    ('CC11 events per minute', 'cc11_per_min', 1), ('CC11 turning points', 'cc11_turns', 0),
]


def print_aggregate(agg):
    """Print the pooled melody/line block of one file."""
    print(f'\nmelody/line summary over {len(agg["tracks"])} tracks: {", ".join(agg["tracks"]) or "-"}')
    for label, key, dec in AGG_ROWS:
        print(f'  {label:<24} {num(agg[key], 9, dec)}')


def print_compare(a, b):
    """Print the pooled blocks of two files side by side with the change from A to B."""
    print(f'\nmelody/line summary, A = {a["file"]} ({len(a["aggregate"]["tracks"])} tracks), '
          f'B = {b["file"]} ({len(b["aggregate"]["tracks"])} tracks)')
    print(f'  {"metric":<24} {"A":>9} {"B":>9} {"change":>9}')
    for label, key, dec in AGG_ROWS:
        va, vb = a['aggregate'][key], b['aggregate'][key]
        ch = vb - va if va is not None and vb is not None else None
        print(f'  {label:<24} {num(va, 9, dec)} {num(vb, 9, dec)} {num(ch, 9, dec)}')


def main():
    """Parse arguments, measure one or two files, print the tables and write JSON."""
    ap = argparse.ArgumentParser(description='How legato and human a MIDI score is, per track.')
    ap.add_argument('midi', help='MIDI file to measure (A)')
    ap.add_argument('--compare', help='second MIDI file (B) to compare with A')
    ap.add_argument('--tracks', help='comma-separated track names to pool (default: GM programs 40-79)')
    ap.add_argument('--window', type=float, default=0.35,
                    help='seconds a successor onset may sit from the note end (default 0.35)')
    ap.add_argument('--json', help='also write every metric to this JSON file')
    args = ap.parse_args()
    names = [n.strip() for n in args.tracks.split(',')] if args.tracks else None

    print(f'file A: {args.midi}' + (f'\nfile B: {args.compare}' if args.compare else ''))
    print(f'window {args.window:.3f} s; gaps in ms, negative = overlap; touch = within '
          f'+-{TOUCH_MS:g} ms; grid ms = mean distance of onsets from the 1/16 grid')
    results = [analyze(args.midi, args.window, names)]
    if args.compare:
        results.append(analyze(args.compare, args.window, names))
    if names:
        for r in results:
            missing = [n for n in names if n not in [s['name'] for s in r['tracks']]]
            if missing:
                print(f'note: {r["file"]} has no track named {", ".join(missing)}')
    for r in results:
        print_table(r)
    if args.compare:
        print_compare(*results)
    else:
        print_aggregate(results[0]['aggregate'])

    if args.json:
        report = {'window_s': args.window, 'a': results[0]}
        if args.compare:
            report['b'] = results[1]
        with open(args.json, 'w') as f:
            json.dump(report, f, indent=2)
        print(f'\nwrote {args.json}')


if __name__ == '__main__':
    main()
