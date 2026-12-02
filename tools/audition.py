#!/usr/bin/env python3
# Preset audition: measures how SoundFont presets sound, to choose sounds for a score.
#
# What it does: for each --preset BANK:PROG[:LABEL], writes a MIDI (CC0 bank, program change on
# channel 0, CC7=100, CC91=0, CC93=0) that plays each note alone for --dur seconds at velocity 100
# with 1 s gaps, then C3 at velocities 40, 80 and 127 (2 s each), then a chord C2 G2 C3 Eb3 G3 C4
# for 4 s. It renders each one dry (reverb and chorus off) at gain 0.4, 48 kHz float, and reports
# per note: RMS over the sustain (first 0.3 s skipped), spectral centroid, energy share below
# 100 Hz, fundamental level (energy within a semitone of f0 against the total), sustain wobble
# (std dev of 50 ms RMS frames; PULSE flag above --pulse-db, default 1.0 dB), and attack time to -3 dB of the steady level.
# Caveat: a 50 ms frame holds under 3 cycles below about 60 Hz, so low notes show some ripple from the tone itself.
# It also gives the RMS difference between velocities 40 and 127, the chord RMS, and a summary
# line per preset. The WAVs and MIDIs are kept in --out. It prints the most notes held at once
# next to the polyphony, with a WARNING when held notes x 2 (stereo samples) pass 80% of it.
#
# How to run: python3 tools/audition.py [--sf2 PATH] --preset BANK:PROG[:LABEL] [--preset ...]
#             [--notes 24,28,31,36,43,48,60,72,84] [--dur 3] [--polyphony N] --out DIR

import argparse
import concurrent.futures
import json
import math
import os
import re
import shlex
import subprocess
import sys
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np
from scipy.io import wavfile

import midifile  # noqa: E402

warnings.filterwarnings('ignore', message='Chunk')

PPQ = 480
TICKS_PER_S = PPQ * 2          # 120 bpm
RATE = 48000
GAIN = 0.4
GAP_S = 1.0
VELOCITY_NOTE = 48             # C3
VELOCITIES = (40, 80, 127)
VELOCITY_HOLD_S = 2.0
CHORD = (36, 43, 48, 51, 55, 60)  # C2 G2 C3 Eb3 G3 C4
CHORD_HOLD_S = 4.0
SKIP_S = 0.3                   # sustain measurements skip the first 0.3 s
WOBBLE_FLAG_DB = 1.0
FS_DEFAULT_POLYPHONY = 256   # FluidSynth's synth.polyphony when -o synth.polyphony is not passed
VOICE_WARN_SHARE = 0.8       # warn when held notes x 2 pass this share of the polyphony
WARN_RE = re.compile(r'warning|error|panic|no preset|not found|substituted', re.IGNORECASE)


def build_events(bank, prog, notes, dur):
    """Build the audition timeline. Returns (events for midifile, list of segment dicts)."""
    ev = [(0, midifile.meta_bytes(0x51, (500000).to_bytes(3, 'big'))),
          (0, bytes([0xB0, 0, bank])), (0, bytes([0xB0, 7, 100])),
          (0, bytes([0xB0, 91, 0])), (0, bytes([0xB0, 93, 0])),
          (0, bytes([0xC0, prog]))]
    segs = []
    t = 0.0

    def note(pitch, vel, hold, kind, label):
        nonlocal t
        on = int(round(t * TICKS_PER_S))
        off = int(round((t + hold) * TICKS_PER_S))
        ev.append((on, bytes([0x90, pitch, vel])))
        ev.append((off, bytes([0x80, pitch, 0])))
        segs.append({'kind': kind, 'label': label, 'pitch': pitch, 'vel': vel, 'start': t, 'dur': hold})
        t += hold + GAP_S

    for p in notes:
        note(p, 100, dur, 'note', midifile.note_name(p))
    for v in VELOCITIES:
        note(VELOCITY_NOTE, v, VELOCITY_HOLD_S, 'vel', f'{midifile.note_name(VELOCITY_NOTE)} v{v}')
    # The chord: all six notes at once.
    on = int(round(t * TICKS_PER_S))
    off = int(round((t + CHORD_HOLD_S) * TICKS_PER_S))
    for p in CHORD:
        ev.append((on, bytes([0x90, p, 100])))
        ev.append((off, bytes([0x80, p, 0])))
    segs.append({'kind': 'chord', 'label': 'chord', 'pitch': None, 'vel': 100, 'start': t,
                 'dur': CHORD_HOLD_S})
    t += CHORD_HOLD_S + GAP_S
    return ev, segs, t


def max_held_notes(notes):
    """Most notes held at the same moment (note-on to note-off). A note ending as another starts does not overlap."""
    edges = []
    for n in notes:
        if n.end_s > n.start_s:
            edges.append((n.start_s, 1))
            edges.append((n.end_s, -1))
    edges.sort()   # at equal times -1 sorts before +1
    held = peak = 0
    for _, step in edges:
        held += step
        peak = max(peak, held)
    return peak


def render_preset(job):
    """Write the MIDI for one preset and render it dry. Returns the job with the WAV path and warnings."""
    cmd = ['fluidsynth', '-ni', '-g', f'{GAIN:g}', '-r', str(RATE),
           '-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0',
           '-o', 'audio.file.format=float']
    if job.get('polyphony') is not None:
        cmd += ['-o', f'synth.polyphony={job["polyphony"]}']
    if job.get('extra_cmd'):
        cmd += ['-f', job['extra_cmd']]
    cmd += ['-F', job['wav'], job['sf2'], job['mid']]
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    if r.returncode != 0:
        raise SystemExit(f'fluidsynth failed for {job["label"]}: {shlex.join(cmd)}\n{r.stderr[-800:]}')
    warns = sorted({line.strip() for line in r.stderr.splitlines() if WARN_RE.search(line)})
    job['warnings'] = warns
    job['command'] = shlex.join(cmd)
    return job


def read_mono(path):
    """Read a float WAV and average the channels to mono. Returns (rate, mono)."""
    rate, x = wavfile.read(path)
    x = x.astype(np.float64)
    if x.ndim == 2:
        x = x.mean(axis=1)
    return rate, x


def db_of_power(p):
    """Power (mean square) to dB."""
    return 10 * math.log10(p) if p > 0 else float('-inf')


def spectrum(s, rate):
    """Hann-windowed power spectrum. Returns (frequencies, power)."""
    w = np.hanning(len(s))
    power = np.abs(np.fft.rfft(s * w)) ** 2
    return np.fft.rfftfreq(len(s), 1.0 / rate), power


def measure_window(x, rate, t0, t1, pitch=None):
    """Level, centroid, low-band share and f0 level of x between t0 and t1 seconds."""
    a, b = int(round(t0 * rate)), int(round(t1 * rate))
    s = x[a:b]
    out = {'rms_dbfs': db_of_power(float(np.mean(s ** 2)))}
    f, p = spectrum(s, rate)
    tot = float(p.sum())
    out['centroid_hz'] = float(np.sum(f * p) / tot) if tot > 0 else float('nan')
    out['below_100hz_pct'] = 100.0 * float(p[f < 100].sum()) / tot if tot > 0 else 0.0
    if pitch is not None:
        f0 = 440.0 * 2 ** ((pitch - 69) / 12)
        lo, hi = f0 * 2 ** (-1 / 12), f0 * 2 ** (1 / 12)
        band = float(p[(f >= lo) & (f <= hi)].sum())
        out['f0_rel_db'] = 10 * math.log10(band / tot) if band > 0 and tot > 0 else float('-inf')
    return out, s


def wobble_db(s, rate):
    """Std dev in dB of 50 ms RMS frames over a sustain. Returns (std, frame dB list)."""
    fl = int(round(0.05 * rate))
    n = len(s) // fl
    if n < 2:
        return 0.0
    frames = s[:n * fl].reshape(n, fl)
    dbs = np.array([db_of_power(float(np.mean(f ** 2))) for f in frames])
    dbs = dbs[np.isfinite(dbs)]
    return float(np.std(dbs)) if len(dbs) > 1 else 0.0


def attack_ms(x, rate, t0, t1, steady_db):
    """Time from onset until 10 ms RMS frames first reach steady_db - 3 dB. Returns milliseconds or None."""
    fl = int(round(0.01 * rate))
    a = int(round(t0 * rate))
    b = min(int(round(t1 * rate)), len(x))
    for i in range(a, b - fl, fl):
        if db_of_power(float(np.mean(x[i:i + fl] ** 2))) >= steady_db - 3:
            return (i - a) / rate * 1000.0
    return None


def analyse(segs, rate, x, pulse_db):
    """Measure every segment of one preset's render."""
    rows = []
    for sg in segs:
        t0 = sg['start'] + SKIP_S
        t1 = sg['start'] + sg['dur']
        m, s = measure_window(x, rate, t0, t1, sg.get('pitch'))
        row = dict(sg)
        row.update(m)
        row['wobble_db'] = wobble_db(s, rate)
        row['pulse'] = row['wobble_db'] > pulse_db
        row['attack_ms'] = attack_ms(x, rate, sg['start'], sg['start'] + sg['dur'], m['rms_dbfs'])
        rows.append(row)
    return rows


def print_table(label, rows, diff, chord_db):
    """Print one preset's table, the velocity difference and the chord level."""
    print()
    print(f'=== {label} ===')
    head = (f'{"segment":<10} {"RMS dB":>8} {"centroid":>9} {"<100Hz":>7} {"f0 rel":>8} '
            f'{"wobble":>7} {"attack":>8}  flags')
    print(head)
    print('-' * len(head))
    for r in rows:
        if r['kind'] == 'chord':
            continue
        f0 = f'{r["f0_rel_db"]:8.2f}' if 'f0_rel_db' in r and r.get('kind') == 'note' else f'{"-":>8}'
        att = f'{r["attack_ms"]:6.0f} ms' if r['attack_ms'] is not None else f'{"-":>8}'
        flags = 'PULSE' if r['pulse'] else ''
        print(f'{r["label"]:<10} {r["rms_dbfs"]:8.2f} {r["centroid_hz"]:7.0f} Hz {r["below_100hz_pct"]:6.1f}% '
              f'{f0} {r["wobble_db"]:7.2f} {att:>8}  {flags}')
    print(f'RMS v127 minus v40 (C3): {diff:+.2f} dB')
    print(f'Chord C2 G2 C3 Eb3 G3 C4 RMS: {chord_db:.2f} dBFS')


def summarise(rows_by_label):
    """One summary line per preset."""
    out = []
    for label, rows in rows_by_label.items():
        notes = [r for r in rows if r['kind'] == 'note']
        vel = {r['vel']: r for r in rows if r['kind'] == 'vel'}
        chord = [r for r in rows if r['kind'] == 'chord'][0]
        attacks = [r['attack_ms'] for r in notes if r['attack_ms'] is not None]
        worst = max(notes, key=lambda r: r['wobble_db'])
        out.append({
            'label': label,
            'mean_rms_dbfs': float(np.mean([r['rms_dbfs'] for r in notes])),
            'mean_centroid_hz': float(np.mean([r['centroid_hz'] for r in notes])),
            'mean_below_100hz_pct': float(np.mean([r['below_100hz_pct'] for r in notes])),
            'mean_f0_rel_db': float(np.mean([r['f0_rel_db'] for r in notes if np.isfinite(r['f0_rel_db'])])),
            'max_wobble_db': worst['wobble_db'],
            'max_wobble_note': worst['label'],
            'pulse_notes': sum(1 for r in notes if r['pulse']),
            'median_attack_ms': float(np.median(attacks)) if attacks else None,
            'vel_diff_db': vel[127]['rms_dbfs'] - vel[40]['rms_dbfs'],
            'chord_rms_dbfs': chord['rms_dbfs'],
        })
    return out


def main():
    """Write the audition MIDIs, render, measure and print the tables and the comparison."""
    ap = argparse.ArgumentParser(description='Audition SoundFont presets: level, colour, wobble and attack.')
    ap.add_argument('--sf2', default=paths.soundfont(),
                    help='SoundFont to audition (default: the GM SoundFont tools/paths.py finds)')
    ap.add_argument('--preset', action='append', required=True, metavar='BANK:PROG[:LABEL]',
                    help='preset to audition, e.g. 0:19:church1 (repeatable)')
    ap.add_argument('--notes', default='24,28,31,36,43,48,60,72,84', help='MIDI notes played one by one')
    ap.add_argument('--dur', type=float, default=3.0, help='length of each single note, seconds (default 3)')
    ap.add_argument('--pulse-db', type=float, default=WOBBLE_FLAG_DB,
                    help='sustain wobble above this many dB gets the PULSE flag (default 1.0)')
    ap.add_argument('--extra-sf2', action='append', default=[], metavar='PATH:BANKOFS',
                    help='extra SoundFont loaded at a bank offset, e.g. TimGM6mb.sf2:100 (repeatable)')
    ap.add_argument('--polyphony', type=int, metavar='N',
                    help=f'FluidSynth voice limit (synth.polyphony); default: not passed, so FluidSynth '
                         f'uses its own {FS_DEFAULT_POLYPHONY}')
    ap.add_argument('--out', required=True, help='folder for the MIDIs and WAVs')
    args = ap.parse_args()
    args.sf2 = paths.soundfont_or_exit(args.sf2)

    notes = [int(v) for v in args.notes.split(',') if v.strip()]
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    extra_cmd = None
    if args.extra_sf2:
        extra_cmd = os.path.join(out, 'extra_sf2.cmd')
        with open(extra_cmd, 'w') as f:
            for item in args.extra_sf2:
                path, _, offset = item.rpartition(':')
                if not path or not offset.isdigit():
                    raise SystemExit(f'--extra-sf2 needs PATH:BANKOFS, got {item!r}')
                f.write(f'load {path} 0 {offset}\n')

    jobs, segs_by = [], {}
    for spec in args.preset:
        parts = spec.split(':')
        if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
            raise SystemExit(f'--preset needs BANK:PROG[:LABEL], got {spec!r}')
        bank, prog = int(parts[0]), int(parts[1])
        label = parts[2] if len(parts) > 2 else f'{bank}_{prog}'
        ev, segs, total = build_events(bank, prog, notes, args.dur)
        base = os.path.join(out, label)
        midifile.write_smf(base + '.mid', [midifile.make_track_chunk(ev)], PPQ, fmt=0)
        jobs.append({'label': label, 'mid': base + '.mid', 'wav': base + '.wav', 'sf2': args.sf2,
                     'extra_cmd': extra_cmd, 'polyphony': args.polyphony})
        segs_by[label] = segs
        print(f'{label}: bank {bank} program {prog}, {total:.1f} s of audio')

    # Every preset plays the same timeline, so one count covers them all.
    polyphony = args.polyphony if args.polyphony is not None else FS_DEFAULT_POLYPHONY
    held = max_held_notes(midifile.parse(jobs[0]['mid']).notes)
    line = (f'at most {held} notes held at once (x2 stereo = {held * 2} voices), polyphony {polyphony}')
    if held * 2 > VOICE_WARN_SHARE * polyphony:
        line = f'WARNING {line}: over {VOICE_WARN_SHARE:.0%} of the polyphony, FluidSynth may steal voices'
    print(line)

    print(f'rendering {len(jobs)} presets ...', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(jobs))) as pool:
        done = list(pool.map(render_preset, jobs))

    rows_by_label = {}
    report = {}
    for job in done:
        rate, x = read_mono(job['wav'])
        rows = analyse(segs_by[job['label']], rate, x, args.pulse_db)
        vel = {r['vel']: r for r in rows if r['kind'] == 'vel'}
        diff = vel[127]['rms_dbfs'] - vel[40]['rms_dbfs']
        chord = [r for r in rows if r['kind'] == 'chord'][0]
        rows_by_label[job['label']] = rows
        report[job['label']] = {'rows': rows, 'vel_diff_db': diff, 'warnings': job['warnings']}
        print_table(job['label'], rows, diff, chord['rms_dbfs'])
        for w in job['warnings']:
            print(f'  FluidSynth: {w}')

    summary = summarise(rows_by_label)
    print()
    print('=== Comparison ===')
    head = (f'{"preset":<12} {"mean RMS":>9} {"centroid":>9} {"<100Hz":>7} {"f0 rel":>8} '
            f'{"max wobble":>11} {"PULSE":>6} {"attack":>8} {"v127-v40":>9} {"chord":>8}')
    print(head)
    print('-' * len(head))
    for s in summary:
        att = f'{s["median_attack_ms"]:6.0f} ms' if s['median_attack_ms'] is not None else '-'
        print(f'{s["label"]:<12} {s["mean_rms_dbfs"]:9.2f} {s["mean_centroid_hz"]:7.0f} Hz '
              f'{s["mean_below_100hz_pct"]:6.1f}% {s["mean_f0_rel_db"]:8.2f} '
              f'{s["max_wobble_db"]:5.2f} ({s["max_wobble_note"]}) {s["pulse_notes"]:>3} '
              f'{att:>8} {s["vel_diff_db"]:+8.2f} {s["chord_rms_dbfs"]:8.2f}')
    print(f'\nWAVs and MIDIs kept in {out}')
    with open(os.path.join(out, 'audition.json'), 'w') as f:
        json.dump({'summary': summary, 'presets': report}, f, indent=2, default=str)


if __name__ == '__main__':
    main()
