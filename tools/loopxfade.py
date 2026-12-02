#!/usr/bin/env python3
# Seamless game loop from a rendered cue: an equal-power crossfade at the wrap, and a seam check.
#
# What it does: cuts the loop audio[start:end] out of a render of the whole cue (IN.wav, rendered from the MIDI's
# time 0, as tools/render.py does) and makes its wrap seamless. The loop points come from --start/--end in seconds,
# or from the cue's MIDI (--mid): the first marker (meta 0x06) whose text holds "loop start" and the first that
# holds "loop end", turned into seconds through the MIDI's tempo map (tools/midifile.py).
# Crossfade (X = --xfade, default 3.5 s, theta from 0 to pi/2 across it): the rendered audio just past the loop
# end (the reverb tail and whatever bars were written after the end) is laid over the loop's first X s:
#     head = audio[start:start+X] * sin(theta) + audio[end:end+X] * cos(theta)
# The loop's last sample is audio[end-1] and its first is now audio[end], so the wrap end -> start continues the
# rendered audio, and by X s the head is the plain loop again. sin/cos keep the power steady when the two sides
# are unrelated. When they are alike (the bars after the loop end repeat the loop's first bars, as they should),
# plain sin + cos would swell by up to 3 dB in the middle of the fade, so both curves are scaled by
# 1 / sqrt(1 + 2 r sin(theta) cos(theta)), r being the two sides' correlation (clipped to 0..1). That keeps the
# power steady in both cases: r = 0 gives plain sin/cos, r = 1 gives curves that add up to 1. --no-compensate
# uses plain sin/cos.
# Fallback: when fewer than X s were rendered after the loop end, the loop's last X s fade out (cos) and are
# added onto its first X s fading in (sin), with the same correlation scaling; the loop is then X s shorter, and
# the report says so (method "overlap"). Render a longer tail, or write bars after the loop end, to avoid it.
# Seam check: --seam-check SEAM.wav writes the last 10 s + the first 10 s of the loop (the wrap at 10.000 s; less
# when the loop is shorter than 20 s), to listen to the wrap.
# Report: loop length in s and samples; the RMS of the 2 s before the wrap (the loop's end) and the 2 s after it
# (the loop's start) and their difference; the sample step at the wrap (largest channel difference between the
# loop's last and first sample) against the 99.9th percentile of the loop's own sample steps. PASS when the RMS
# difference is within --rms-tol dB (default 0.5) and the wrap step is no larger than that percentile, else FAIL.
# The output keeps the input's sample rate and channels: 24-bit PCM WAV, or 32-bit float when the input is float
# (32-bit float always when the soundfile package is missing).
#
# How to run: python3 tools/loopxfade.py IN.wav (--start S --end E | --mid CUE.mid) [--xfade 3.5]
#                 --out LOOP.wav [--seam-check SEAM.wav] [--rms-tol 0.5] [--no-compensate] [--json] [--strict]
#             --json prints the report as JSON instead of text; --strict exits 1 when the seam check fails.

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np  # noqa: E402

import midifile  # noqa: E402

try:
    import soundfile
except ImportError:   # scipy fallback: reads any PCM depth, writes 32-bit float
    soundfile = None

XFADE_S = 3.5          # crossfade length, seconds
SEAM_HALF_S = 10.0     # seconds on each side of the wrap in the seam-check clip
RMS_WINDOW_S = 2.0     # RMS window on each side of the wrap
RMS_TOL_DB = 0.5       # largest RMS difference across the wrap that passes
STEP_PERCENTILE = 99.9
SILENCE_DB = -120.0    # RMS floor, so silence still prints as a number


def read_audio(path):
    """Read an audio file as float64 (samples, channels). Returns (data, rate, is_float)."""
    if soundfile is not None:
        info = soundfile.info(path)
        data, rate = soundfile.read(path, dtype='float64', always_2d=True)
        return data, rate, info.subtype in ('FLOAT', 'DOUBLE')
    from scipy.io import wavfile
    rate, x = wavfile.read(path)
    if x.ndim == 1:
        x = x[:, None]
    is_float = x.dtype.kind == 'f'
    if x.dtype.kind == 'i':
        x = x.astype(np.float64) / float(2 ** (8 * x.dtype.itemsize - 1))
    elif x.dtype.kind == 'u':
        x = (x.astype(np.float64) - 128.0) / 128.0
    return x.astype(np.float64), rate, is_float


def write_audio(path, data, rate, as_float):
    """Write (samples, channels) float audio as 32-bit float WAV (as_float, or without soundfile) or 24-bit PCM.
    Returns the format written."""
    os.makedirs(os.path.dirname(os.path.abspath(path)) or '.', exist_ok=True)
    if soundfile is None:
        from scipy.io import wavfile
        wavfile.write(path, rate, data.astype(np.float32))
        return 'FLOAT'
    subtype = 'FLOAT' if as_float else 'PCM_24'
    soundfile.write(path, data, rate, subtype=subtype, format='WAV')
    return subtype


def loop_points_from_midi(mid_path):
    """The loop start and end in seconds from the MIDI's markers ("loop start" / "loop end", case ignored)."""
    mid = midifile.parse(mid_path)
    starts = [m for m in mid.markers if 'loop start' in m.text.lower()]
    ends = [m for m in mid.markers if 'loop end' in m.text.lower()]
    if not starts or not ends:
        raise SystemExit(f'{mid_path}: needs markers whose text holds "loop start" and "loop end" '
                         f'(found: {", ".join(repr(m.text) for m in mid.markers) or "no markers"})')
    return starts[0].time_s, ends[0].time_s


def correlation(a, b):
    """Normalised correlation of two equal-length blocks (all channels together), clipped to 0..1; 0 when either
    is silent."""
    den = math.sqrt(float(np.sum(a * a)) * float(np.sum(b * b)))
    if den <= 0:
        return 0.0
    return min(1.0, max(0.0, float(np.sum(a * b)) / den))


def fade_curves(n, r):
    """Fade-in and fade-out gains over n samples: sin and cos of theta = 0 .. pi/2 (theta = pi/2 * i / n), both
    scaled by 1 / sqrt(1 + 2 r sin cos) so the power stays steady for sides with correlation r."""
    theta = (np.pi / 2) * np.arange(n) / n
    s, c = np.sin(theta), np.cos(theta)
    k = 1.0 / np.sqrt(1.0 + 2.0 * r * s * c)
    return s * k, c * k


def rms_db(x):
    """RMS level of a block in dBFS (all channels together), floored at SILENCE_DB."""
    if len(x) == 0:
        return SILENCE_DB
    v = math.sqrt(float(np.mean(x * x)))
    return max(SILENCE_DB, 20 * math.log10(v)) if v > 0 else SILENCE_DB


def make_loop(audio, rate, start_s, end_s, xfade_s=XFADE_S, compensate=True):
    """The seamless loop of audio between start_s and end_s (see the header). Returns (loop, info)."""
    n_total = len(audio)
    s0 = int(round(start_s * rate))
    s1 = int(round(end_s * rate))
    x = int(round(xfade_s * rate))
    if not 0 <= s0 < s1 <= n_total:
        raise ValueError(f'loop {start_s:.3f}-{end_s:.3f} s is not inside the audio (0-{n_total / rate:.3f} s)')
    if x < 1:
        raise ValueError('--xfade must be longer than one sample')
    length = s1 - s0
    info = {'rate': rate, 'channels': audio.shape[1], 'start_s': s0 / rate, 'end_s': s1 / rate,
            'start_samples': s0, 'end_samples': s1, 'xfade_s': x / rate, 'xfade_samples': x,
            'tail_after_end_s': round((n_total - s1) / rate, 6), 'compensated': bool(compensate)}
    if n_total - s1 >= x:
        if length <= x:
            raise ValueError(f'the loop ({length / rate:.3f} s) must be longer than the crossfade ({x / rate:.3f} s)')
        head, tail = audio[s0:s0 + x], audio[s1:s1 + x]
        r = correlation(head, tail) if compensate else 0.0
        g_in, g_out = fade_curves(x, r)
        loop = audio[s0:s1].copy()
        loop[:x] = head * g_in[:, None] + tail * g_out[:, None]
        info.update(method='tail', shortened_s=0.0, note='the audio after the loop end is crossfaded into the head')
    else:
        if length <= 2 * x:
            raise ValueError(f'only {(n_total - s1) / rate:.3f} s after the loop end, and the loop '
                             f'({length / rate:.3f} s) is too short for the overlap fallback (needs over 2 x '
                             f'{x / rate:.3f} s)')
        head, tail = audio[s0:s0 + x], audio[s1 - x:s1]
        r = correlation(head, tail) if compensate else 0.0
        g_in, g_out = fade_curves(x, r)
        loop = audio[s0:s1 - x].copy()
        loop[:x] = head * g_in[:, None] + tail * g_out[:, None]
        info.update(method='overlap', shortened_s=x / rate,
                    note=f'fewer than {x / rate:g} s after the loop end, so the loop\'s own last {x / rate:g} s '
                         f'were overlapped onto its head; the loop is {x / rate:g} s shorter than the markers')
    info.update(correlation=round(r, 4), loop_samples=len(loop), loop_s=len(loop) / rate)
    return loop, info


def seam_check(loop, rate, rms_tol=RMS_TOL_DB):
    """RMS on both sides of the wrap and the wrap's sample step against the loop's own steps. Returns a dict with
    'pass' and 'verdict'."""
    w = min(int(round(RMS_WINDOW_S * rate)), len(loop) // 2)
    before, after = rms_db(loop[-w:]), rms_db(loop[:w])
    steps = np.max(np.abs(np.diff(loop, axis=0)), axis=1) if len(loop) > 1 else np.zeros(1)
    typical = float(np.percentile(steps, STEP_PERCENTILE))
    wrap = float(np.max(np.abs(loop[0] - loop[-1])))
    delta = after - before
    rms_ok = abs(delta) <= rms_tol
    step_ok = wrap <= typical
    ok = rms_ok and step_ok
    return {'rms_window_s': w / rate, 'rms_before_db': round(before, 3), 'rms_after_db': round(after, 3),
            'rms_delta_db': round(delta, 3), 'rms_tol_db': rms_tol, 'rms_ok': rms_ok,
            'wrap_step': round(wrap, 6), 'step_p999': round(typical, 6), 'step_ok': step_ok,
            'pass': ok, 'verdict': 'PASS' if ok else 'FAIL'}


def seam_clip(loop, rate, half_s=SEAM_HALF_S):
    """The last half_s + the first half_s of the loop (each side at most half the loop). Returns (clip, half)."""
    half = min(int(round(half_s * rate)), len(loop) // 2)
    return np.concatenate([loop[-half:], loop[:half]]), half


def print_report(rep):
    """The report as plain text."""
    print(f'loop {rep["start_s"]:.3f} -> {rep["end_s"]:.3f} s of {rep["input"]} '
          f'({rep["rate"]} Hz, {rep["channels"]} ch)')
    print(f'  method {rep["method"]}: {rep["note"]}')
    print(f'  crossfade {rep["xfade_s"]:.3f} s ({rep["xfade_samples"]} samples), sides correlated r = '
          f'{rep["correlation"]:.3f}' + ('' if rep['compensated'] else ' (plain sin/cos, --no-compensate)'))
    print(f'  loop length {rep["loop_s"]:.3f} s ({rep["loop_samples"]} samples)'
          + (f', {rep["shortened_s"]:.3f} s shorter than the markers' if rep['shortened_s'] else ''))
    print(f'  RMS 2 s before the wrap {rep["rms_before_db"]:.2f} dBFS, after {rep["rms_after_db"]:.2f} dBFS, '
          f'difference {rep["rms_delta_db"]:+.2f} dB (pass within {rep["rms_tol_db"]:g})')
    print(f'  wrap step {rep["wrap_step"]:.5f}, the loop\'s 99.9th percentile step {rep["step_p999"]:.5f}')
    if rep.get('clipped_samples'):
        print(f'  WARNING {rep["clipped_samples"]} samples are over full scale in the 24-bit file')
    print(f'  wrote {rep["out"]} ({rep["format"]})' + (f' and {rep["seam_check"]}' if rep.get('seam_check') else ''))
    print(f'seam check: {rep["verdict"]}')


def main(argv=None):
    """Read the options, make the loop and the seam-check clip, print the report; exit 1 on FAIL with --strict."""
    ap = argparse.ArgumentParser(description='Seamless loop with an equal-power crossfade at the wrap, plus a '
                                             'seam check.')
    ap.add_argument('input', help='the rendered cue (WAV, rendered from the MIDI\'s time 0)')
    ap.add_argument('--start', type=float, help='loop start in seconds')
    ap.add_argument('--end', type=float, help='loop end in seconds')
    ap.add_argument('--mid', help='the cue\'s MIDI: loop points from its "loop start" / "loop end" markers')
    ap.add_argument('--xfade', type=float, default=XFADE_S, help=f'crossfade length in seconds (default {XFADE_S})')
    ap.add_argument('--out', required=True, help='the loop WAV to write')
    ap.add_argument('--seam-check', metavar='SEAM.wav', help='write the last 10 s + first 10 s of the loop here')
    ap.add_argument('--rms-tol', type=float, default=RMS_TOL_DB,
                    help=f'largest RMS difference across the wrap that passes, dB (default {RMS_TOL_DB})')
    ap.add_argument('--no-compensate', action='store_true',
                    help='plain sin/cos curves, without the scaling for alike sides')
    ap.add_argument('--json', action='store_true', help='print the report as JSON')
    ap.add_argument('--strict', action='store_true', help='exit 1 when the seam check fails')
    args = ap.parse_args(argv)
    if args.mid:
        if args.start is not None or args.end is not None:
            ap.error('give either --mid or --start and --end, not both')
        start_s, end_s = loop_points_from_midi(args.mid)
    elif args.start is not None and args.end is not None:
        start_s, end_s = args.start, args.end
    else:
        ap.error('give the loop points: --start S --end E, or --mid CUE.mid')

    audio, rate, is_float = read_audio(args.input)
    try:
        loop, info = make_loop(audio, rate, start_s, end_s, args.xfade, compensate=not args.no_compensate)
    except ValueError as e:
        raise SystemExit(f'loopxfade.py: {e}')
    rep = {'input': args.input, 'out': args.out, 'loop_source': args.mid or 'given seconds'}
    rep.update(info)
    rep.update(seam_check(loop, rate, args.rms_tol))
    rep['peak'] = round(float(np.max(np.abs(loop))), 6) if len(loop) else 0.0
    rep['format'] = write_audio(args.out, loop, rate, is_float)
    if rep['format'] == 'PCM_24':
        rep['clipped_samples'] = int(np.sum(np.abs(loop) > 1.0))
    if args.seam_check:
        clip, half = seam_clip(loop, rate)
        write_audio(args.seam_check, clip, rate, is_float)
        rep.update(seam_check=args.seam_check, seam_wrap_s=half / rate, seam_s=len(clip) / rate)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print_report(rep)
    if args.strict and not rep['pass']:
        raise SystemExit(1)
    return rep


if __name__ == '__main__':
    main()
