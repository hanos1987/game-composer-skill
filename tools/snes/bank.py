#!/usr/bin/env python3
# Sample bank builder for the SNES S-DSP model in tools/snes.
#
# What it does: for every sample in a piece's bank_spec.json, renders a one-note MIDI with
# FluidSynth (reverb and chorus off), mixes it to mono, trims the leading silence, then by mode:
#   tonal   - measures f0 by autocorrelation, resamples so one cycle is exactly `spc` samples,
#             and loops a whole number of cycles;
#   tail    - resamples to a fixed rate and loops a stretch of the decaying tail;
#   oneshot - resamples to a fixed rate, cuts to length and fades out to silence.
# Optional per sample: `bank` (CC0 bank select before the program change), `kit` (the drum kit
# program on channel 10) and `skip_s` (drop the first seconds after the trim, then a 5 ms fade-in,
# so a slow attack is skipped and the loop comes from the steady part).
# Loops start on a 16-sample block, are nudged (up to 4 blocks) to the best waveform match and
# crossfaded so the seam is smooth. Each sample is peak-normalized, BRR encoded (brr.py),
# decoded back and checked (SNR, max error, loop passes, loop seam, pitch). Writes
# DIR/<name>.brr, DIR/bank.json, DIR/preview/<name>.wav (decoded, 32 kHz) and lays the samples
# out in a 64 KB ARAM map, failing if they run into the echo buffer or past 64 KB.
#
# Resampling: scipy.signal.resample_poly with a rational approximation of the rate ratio
# (Fraction.limit_denominator(1000)); the rate stored in bank.json is the exact rate that
# fraction gives (48000 * up / down), and a tonal sample's f0 is rate / spc (the pitch its loop
# really plays at; the autocorrelation value is kept as f0_measured), so the driver's pitch
# maths stays exact.
# Two refinements of the spec, both for seamless loops: (1) loop starts whose match is within
# 10 % of the best compete on how well their first block codes with BRR filter 0 (that block
# is forced to filter 0 and its coding noise replays once per loop); (2) the equal-power
# crossfade is scaled by the correlation of the two stretches, so in-phase material gets no
# +3 dB bump in the middle of the fade.
#
# How to run: python3 tools/snes/bank.py cues/<cue>-16bit/bank_spec.json \
#                 --out cues/<cue>-16bit/bank
#             The spec's "sf2" may be left out (or "auto"): then the GM SoundFont tools/paths.py finds is used.

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/, for paths.py
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import brr  # noqa: E402
from midifile import make_track_chunk, meta_bytes, write_smf  # noqa: E402

DSP_RATE = 32000            # S-DSP output rate; previews are written at this rate
DIVISION = 480              # ticks per quarter note in the one-note MIDIs
TEMPO_US = 500000           # 120 bpm, so 960 ticks per second
SILENCE_DBFS = -50.0        # trim: first sample above this level...
TRIM_BACKOFF_S = 0.002      # ...minus 2 ms
REFINE_BLOCKS = 4           # loop start search range, in blocks either side
MATCH_TOLERANCE = 1.10      # loop starts within 10 % of the best match compete on filter-0 error
F0_SEARCH = 0.03            # f0 search: lags within +-3 % of the nominal period
PREVIEW_LOOP_S = 1.5        # looped samples play this long in the preview
SKIP_FADE_S = 0.005         # fade-in after skip_s


def note_hz(note):
    """Equal-tempered frequency of a MIDI note (A4 = 440 Hz)."""
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def parse_addr(v):
    """Read an address given as an int or a string such as "0x3A00"."""
    return int(v, 0) if isinstance(v, str) else int(v)


def source_label(s):
    """Short text for where a sample comes from, e.g. "prog 19", "8:80" (bank 8) or "drum 36" / "48:59" (kit 48)."""
    if 'drum' in s:
        return f'{s["kit"]}:{s["drum"]}' if 'kit' in s else f'drum {s["drum"]}'
    return f'{s["bank"]}:{s["prog"]}' if 'bank' in s else f'prog {s["prog"]}'


# ---------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------

def write_one_note_midi(path, s):
    """Write a one-track MIDI that plays the sample's notes at once and holds them.

    Melodic samples use channel 1 with program `prog` (after a CC0 bank select when the spec
    has `bank`); drums use channel 10 with key `drum` (after a program change to `kit` when
    given, e.g. 48 = orchestra kit). Notes are held for render_s - 0.3 s; a text event at render_s keeps the file (and so the
    FluidSynth render) running until render_s, leaving room for the release.
    """
    tps = DIVISION * 1e6 / TEMPO_US
    off_tick = round((s['render_s'] - 0.3) * tps)
    end_tick = round(s['render_s'] * tps)
    vel = int(s['vel'])
    events = [(0, meta_bytes(0x51, TEMPO_US.to_bytes(3, 'big')))]
    if 'drum' in s:
        ch, keys = 9, [int(s['drum'])]
        if 'kit' in s:
            events.append((0, bytes([0xC0 | ch, int(s['kit'])])))
    else:
        ch, keys = 0, [int(n) for n in s['notes']]
        if 'bank' in s:
            events.append((0, bytes([0xB0 | ch, 0, int(s['bank'])])))
        events.append((0, bytes([0xC0 | ch, int(s['prog'])])))
    # Note-ons at tick 0 (after the program change), note-offs together, then the end marker.
    for k in keys:
        events.append((0, bytes([0x90 | ch, k, vel])))
    for k in keys:
        events.append((off_tick, bytes([0x80 | ch, k, 0])))
    events.append((end_tick, meta_bytes(0x01, b'end')))
    write_smf(path, [make_track_chunk(events)], division=DIVISION, fmt=0)


def render_fluidsynth(sf2, mid, wav, rate):
    """Render a MIDI to a float WAV with FluidSynth, reverb and chorus off. Returns the command."""
    cmd = ['fluidsynth', '-ni', '-q', '-r', str(rate), '-g', '0.5',
           '-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0',
           '-o', 'audio.file.format=float', '-T', 'wav', '-F', wav, sf2, mid]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return cmd


def load_mono(wav):
    """Read a WAV and return (mono float64 in -1..1, rate); mono = (L + R) / 2."""
    with warnings.catch_warnings():
        # FluidSynth writes a chunk scipy does not know (harmless); keep the output clean.
        warnings.simplefilter('ignore', wavfile.WavFileWarning)
        rate, data = wavfile.read(wav)
    x = data.astype(np.float64)
    if data.dtype == np.int16:
        x /= 32768.0
    elif data.dtype == np.int32:
        x /= 2147483648.0
    if x.ndim == 2:
        x = x.mean(axis=1)
    return x, rate


def trim_leading(x, rate):
    """Drop the leading silence: start 2 ms before the first sample above -50 dBFS."""
    above = np.nonzero(np.abs(x) > 10.0 ** (SILENCE_DBFS / 20.0))[0]
    if len(above) == 0:
        raise ValueError('render is silent')
    start = max(0, int(above[0]) - round(TRIM_BACKOFF_S * rate))
    return x[start:]


def skip_start(x, rate, skip_s):
    """Drop the first skip_s seconds (a slow attack) and fade the new start in over 5 ms."""
    n = round(skip_s * rate)
    if n >= len(x):
        raise ValueError(f'skip_s {skip_s} is longer than the render')
    y = x[n:].copy()
    nf = max(1, round(SKIP_FADE_S * rate))
    y[:nf] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(nf) / nf))
    return y


# ---------------------------------------------------------------------------------------------
# Analysis and resampling
# ---------------------------------------------------------------------------------------------

def _ncorr(x, lag):
    """Normalized autocorrelation of x at an integer lag."""
    a, b = x[:-lag], x[lag:]
    den = math.sqrt(float(np.dot(a, a)) * float(np.dot(b, b)))
    return float(np.dot(a, b)) / den if den > 0 else 0.0


def _peak_lag(x, lo, hi):
    """Integer lag in lo..hi with the highest normalized autocorrelation, refined by a parabola."""
    lags = np.arange(lo - 1, hi + 2)
    r = np.array([_ncorr(x, int(l)) for l in lags])
    i = int(np.argmax(r[1:-1])) + 1
    a, b, c = r[i - 1], r[i], r[i + 1]
    den = a - 2 * b + c
    off = 0.5 * (a - c) / den if den != 0 else 0.0
    return float(lags[i]) + max(-0.5, min(0.5, off)), float(b)


def measure_f0(x, rate, nominal_hz):
    """Measure f0 of a steady tone by autocorrelation near its nominal period.

    The first search looks only at lags within +-3 % of the nominal period; the estimate is then
    sharpened at lags of many periods (each search kept within a fraction of one period, so it
    cannot jump to another harmonic). Returns (f0 in Hz, correlation at one period).
    """
    x = x - np.mean(x)
    t_nom = rate / nominal_hz
    lo, hi = int(math.floor(t_nom * (1 - F0_SEARCH))), int(math.ceil(t_nom * (1 + F0_SEARCH)))
    period, corr = _peak_lag(x, lo, hi)
    # Longer lags: m periods, searched +-(m * uncertainty) lags around m * period.
    unc = 0.25
    for m in (4, 16, 64):
        if m * period * 2 > len(x):
            break
        centre = m * period
        half = int(math.ceil(m * unc)) + 1
        lag, _ = _peak_lag(x, int(round(centre)) - half, int(round(centre)) + half)
        period = lag / m
        unc = 1.0 / m
    f0 = rate / period
    if abs(f0 / nominal_hz - 1) > F0_SEARCH:
        raise ValueError(f'f0 {f0:.2f} Hz is outside +-3 % of {nominal_hz:.2f} Hz')
    return f0, corr


def resample(x, src_rate, dst_rate):
    """Resample with resample_poly using a rational approximation of dst/src.

    Returns (resampled signal, the exact rate it is at: src_rate * up / down).
    """
    frac = Fraction(dst_rate / src_rate).limit_denominator(1000)
    up, down = frac.numerator, frac.denominator
    y = resample_poly(x, up, down)
    return y, src_rate * up / down


def find_loop_start(y, approx, loop_len, xfade, gain):
    """Pick the loop start: the multiple of 16 nearest approx, nudged up to 4 blocks either way.

    Each candidate is scored by the waveform match: the squared difference between the xfade
    samples before the loop end and the xfade samples before the loop start. Of the candidates
    whose match is within MATCH_TOLERANCE of the best (in RMS), the one whose first block
    encodes best with BRR filter 0 wins: that block is forced to filter 0 and replays on every
    pass, so its coding noise would tick once per loop. gain is the peak-normalize gain, so the
    filter-0 error is measured at the level that gets encoded. Returns (start, match RMS,
    filter-0 RMS error of the loop-start block).
    """
    centre = int(round(approx / 16.0)) * 16
    cands = []
    for k in range(-REFINE_BLOCKS, REFINE_BLOCKS + 1):
        ls = centre + 16 * k
        if ls < xfade or ls + loop_len > len(y):
            continue
        d = (y[ls + loop_len - xfade:ls + loop_len] - y[ls - xfade:ls]) * gain
        match = math.sqrt(float(np.dot(d, d)) / xfade)
        # Block 0 of an encode is always filter 0, so this is the loop-start block's error.
        blk = np.round(y[ls:ls + 16] * gain)
        e = brr.decode(brr.encode(blk)).astype(np.float64) - blk
        cands.append((ls, match, math.sqrt(float(np.dot(e, e)) / 16.0)))
    if not cands:
        raise ValueError(f'no room for a loop of {loop_len} samples near {centre}')
    best_match = min(c[1] for c in cands)
    ok = [c for c in cands if c[1] <= best_match * MATCH_TOLERANCE]
    return min(ok, key=lambda c: c[2])


def crossfade_loop(y, ls, loop_len, xfade):
    """Crossfade the last xfade samples of the loop into the samples before the loop start.

    Equal-power fade, corrected for how alike the two stretches are: with correlation rho the
    gains are cos/sin scaled by 1/sqrt(cos^2 + sin^2 + 2 rho cos sin), so the faded part keeps
    the power of its ends (for rho = 0 this is the plain cos/sin fade; for in-phase material it
    becomes a linear fade, avoiding the +3 dB bump a plain equal-power fade gives there). The
    last loop sample then leads straight into the loop start. Returns (sample, rho).
    """
    end = ls + loop_len
    a = y[end - xfade:end]
    b = y[ls - xfade:ls]
    den = math.sqrt(float(np.dot(a, a)) * float(np.dot(b, b)))
    rho = float(np.dot(a, b)) / den if den > 0 else 0.0
    r = min(1.0, max(0.0, rho))
    t = (np.arange(xfade) + 1.0) / xfade
    ga, gb = np.cos(0.5 * np.pi * t), np.sin(0.5 * np.pi * t)
    g = 1.0 / np.sqrt(ga * ga + gb * gb + 2.0 * r * ga * gb)
    out = y[:end].copy()
    out[end - xfade:end] = a * ga * g + b * gb * g
    return out, rho


# ---------------------------------------------------------------------------------------------
# Checks on the decoded sample
# ---------------------------------------------------------------------------------------------

def seam_check(stream, ls, loop_len):
    """Compare the jump across the loop seam with the normal sample-to-sample steps in the loop.

    stream holds the intro and at least two loop passes. Returns a dict: the seam step, the
    median, 99th percentile and max step inside the loop, the same for the second difference
    (slope change), and the ratios of the seam values to the 99th percentiles.
    """
    s = stream.astype(np.float64)
    j = ls + loop_len                       # first sample of loop pass 2
    loop = s[ls:j]
    d1 = np.abs(np.diff(loop))
    d2 = np.abs(np.diff(loop, 2))
    seam1 = abs(s[j] - s[j - 1])
    seam2 = abs(s[j + 1] - 2 * s[j] + s[j - 1])
    p99_1 = float(np.percentile(d1, 99)) or 1.0
    p99_2 = float(np.percentile(d2, 99)) or 1.0
    return {'seam_step': seam1, 'median_step': float(np.median(d1)), 'p99_step': p99_1,
            'max_step': float(d1.max()), 'step_ratio': seam1 / p99_1,
            'seam_curve': seam2, 'p99_curve': p99_2, 'curve_ratio': seam2 / p99_2}


def spectrum_peak(x, rate, lo_hz, hi_hz):
    """Frequency of the strongest spectral peak between lo_hz and hi_hz (Hann, zero-padded FFT).

    Returns (frequency, peak level relative to the spectrum's maximum in dB).
    """
    x = x - np.mean(x)
    n = 1 << int(math.ceil(math.log2(len(x) * 8)))
    mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    freqs = np.arange(len(mag)) * rate / n
    band = np.nonzero((freqs >= lo_hz) & (freqs <= hi_hz))[0]
    i = int(band[np.argmax(mag[band])])
    # Parabolic interpolation on log magnitude.
    a, b, c = np.log(mag[i - 1] + 1e-12), np.log(mag[i] + 1e-12), np.log(mag[i + 1] + 1e-12)
    den = a - 2 * b + c
    off = 0.5 * (a - c) / den if den != 0 else 0.0
    f = (i + off) * rate / n
    return f, 20.0 * math.log10(mag[i] / mag.max())


# ---------------------------------------------------------------------------------------------
# Building one sample
# ---------------------------------------------------------------------------------------------

def build_sample(s, spec, tmp, out_dir):
    """Render, shape, encode and check one sample. Writes its .brr and preview WAV.

    Returns a dict with the bank.json entry (key 'entry') and the check results for printing.
    """
    t0 = time.time()
    name = s['name']
    src_rate = int(spec.get('render_rate', 48000))
    mid = os.path.join(tmp, f'{name}.mid')
    wav = os.path.join(tmp, f'{name}.wav')
    write_one_note_midi(mid, s)
    render_fluidsynth(spec['sf2'], mid, wav, src_rate)
    x, got_rate = load_mono(wav)
    if got_rate != src_rate:
        raise ValueError(f'{name}: FluidSynth wrote {got_rate} Hz, expected {src_rate}')
    x = trim_leading(x, got_rate)
    skip_s = float(s.get('skip_s', 0.0))
    if skip_s > 0:
        x = skip_start(x, got_rate, skip_s)
    mode = s['mode']
    root = int(s['notes'][0]) if 'notes' in s else 60
    f0 = f0_measured = None
    f0_corr = None
    rho = None
    loop_match = loop_blk_rms = None
    target = 32767.0 * 10.0 ** (spec.get('peak_dbfs', -1.0) / 20.0)

    # Shape the sample by mode.
    if mode == 'tonal':
        # The steady part keeps its place before the note-off when the start was skipped.
        steady = x[int(0.3 * src_rate):int((s['render_s'] - 0.5 - skip_s) * src_rate)]
        f0_measured, f0_corr = measure_f0(steady, src_rate, note_hz(root))
        y, rate = resample(x, src_rate, f0_measured * s['spc'])
        # One cycle is exactly spc samples at the rate the resampler really gave, so that is
        # the f0 the loop plays at (within 0.05 cents of the measured one).
        f0 = rate / s['spc']
        loop_len = int(s['spc']) * int(s['loop_cycles'])
    elif mode in ('tail', 'oneshot'):
        y, rate = resample(x, src_rate, float(s['rate']))
        loop_len = int(s['loop_len']) if mode == 'tail' else 0
    else:
        raise ValueError(f'{name}: unknown mode {mode!r}')

    if mode in ('tonal', 'tail'):
        if loop_len % 16:
            raise ValueError(f'{name}: loop length {loop_len} is not a multiple of 16')
        xfade = int(s['xfade'])
        # The normalize gain the sample will get (its peak up to the latest possible loop end).
        last = int(round(s['preloop_s'] * rate / 16.0)) * 16 + 16 * REFINE_BLOCKS + loop_len
        gain = target / max(float(np.max(np.abs(y[:last]))), 1e-12)
        ls, loop_match, loop_blk_rms = find_loop_start(y, s['preloop_s'] * rate, loop_len,
                                                       xfade, gain)
        pcm, rho = crossfade_loop(y, ls, loop_len, xfade)
    else:
        # One-shot: whole blocks long, cosine fade that reaches exactly zero on the last sample.
        n = int(math.ceil(s['length_s'] * rate / 16.0)) * 16
        pcm = np.zeros(n)
        pcm[:min(n, len(y))] = y[:n]
        nf = max(2, round(s['fade_s'] * rate))
        pcm[n - nf:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(nf) / (nf - 1)))
        ls = None

    # Peak-normalize, then encode.
    peak = float(np.max(np.abs(pcm)))
    if peak <= 0:
        raise ValueError(f'{name}: sample is silent')
    pcm = np.round(pcm * (target / peak))
    t_enc = time.time()
    data = brr.encode(pcm, loop_start=ls)
    enc_s = time.time() - t_enc
    loop_block = None if ls is None else ls // 16

    # Decode back: the first pass and two loop passes, checked against the PCM.
    first = brr.decode(data)
    ref = np.asarray(pcm, dtype=np.float64)
    ref = np.concatenate([ref, np.zeros(len(first) - len(ref))])
    if loop_block is not None:
        intro, loop = brr.loop_stream(data, loop_block)    # raises if passes 2 and 3 differ
        stream = brr.decode_stream(data, loop_block, ls + 3 * loop_len)
        ref_stream = np.concatenate([ref, ref[ls:], ref[ls:]])
        seam = seam_check(stream, ls, loop_len)
        # The same check on the PCM before encoding, to tell crossfade from BRR effects.
        seam_pcm = seam_check(ref_stream, ls, loop_len)
    else:
        stream = first
        ref_stream = ref
        seam = seam_pcm = None
    err = np.abs(stream.astype(np.float64) - ref_stream[:len(stream)])
    snr = brr.snr_db(ref, first)
    snr_stream = brr.snr_db(ref_stream, stream)
    # Error of the loop-start block (forced to filter 0) against the rest of the loop (RMS).
    ls_block_rms = loop_err_rms = None
    if loop_block is not None:
        e = stream[ls:ls + loop_len].astype(np.float64) - ref[ls:ls + loop_len]
        ls_block_rms = float(np.sqrt(np.mean(e[:16] ** 2)))
        loop_err_rms = float(np.sqrt(np.mean(e[16:] ** 2)))

    # Preview: decoded, at root pitch, 32 kHz; looped samples play for 1.5 s.
    if loop_block is not None:
        n_prev = max(len(first), int(round(PREVIEW_LOOP_S * rate)))
        prev = brr.decode_stream(data, loop_block, n_prev)
    else:
        prev = first
    prev32, _ = resample(prev.astype(np.float64), rate, DSP_RATE)
    prev32 = np.clip(np.round(prev32), -32768, 32767).astype(np.int16)
    os.makedirs(os.path.join(out_dir, 'preview'), exist_ok=True)
    wavfile.write(os.path.join(out_dir, 'preview', f'{name}.wav'), DSP_RATE, prev32)
    with open(os.path.join(out_dir, f'{name}.brr'), 'wb') as f:
        f.write(data)

    # Pitch check, on an FFT of the looped part of the preview (32 kHz, played at root pitch).
    # Tonal: the fundamental against the note and against f0. Tail: the strongest partial of
    # the FluidSynth render around the loop (below 4 kHz) against the same partial in the loop,
    # which a loop of fixed length pulls onto multiples of rate / loop length.
    pitch = None
    if loop_block is not None and 'notes' in s:
        seg = prev32[int(round(len(intro) * DSP_RATE / rate)):].astype(np.float64)
        if mode == 'tonal':
            nominal = note_hz(root)
            fpk, lvl = spectrum_peak(seg, DSP_RATE, nominal * 0.94, nominal * 1.06)
            pitch = {'nominal_hz': nominal, 'fft_hz': fpk, 'level_db': lvl,
                     'cents_vs_note': 1200.0 * math.log2(fpk / nominal),
                     'cents_vs_f0': 1200.0 * math.log2(fpk / f0), 'cents_vs_render': None}
        else:
            t_ls = ls / rate
            raw = x[int(max(0.0, t_ls - 0.1) * src_rate):int((t_ls + 0.4) * src_rate)]
            f_raw, _ = spectrum_peak(raw, src_rate, 40.0, 4000.0)
            fpk, lvl = spectrum_peak(seg, DSP_RATE, f_raw * 0.97, f_raw * 1.03)
            pitch = {'render_hz': f_raw, 'fft_hz': fpk, 'level_db': lvl, 'cents_vs_note': None,
                     'cents_vs_f0': None, 'cents_vs_render': 1200.0 * math.log2(fpk / f_raw)}

    dec_peak = int(np.max(np.abs(first.astype(np.int32))))
    rms = float(np.sqrt(np.mean(prev32.astype(np.float64) ** 2)))
    entry = {
        'name': name, 'file': f'{name}.brr', 'mode': mode, 'source': source_label(s),
        'root': root, 'rate': rate, 'f0': f0, 'f0_measured': f0_measured,
        'samples': len(first), 'blocks': len(data) // 9, 'bytes': len(data),
        'loop_block': loop_block, 'loop_samples': loop_len if loop_block is not None else 0,
        'snr_db': round(snr, 2), 'max_err': int(err.max()), 'aram_addr': None,
        'bank': s.get('bank'), 'kit': s.get('kit'), 'skip_s': s.get('skip_s'),
    }
    return {
        'entry': entry, 'seam': seam, 'seam_pcm': seam_pcm, 'pitch': pitch, 'rho': rho,
        'loop_match': loop_match, 'loop_blk_rms': loop_blk_rms, 'f0_corr': f0_corr,
        'snr_stream': snr_stream, 'ls_block_rms': ls_block_rms, 'loop_err_rms': loop_err_rms,
        'dec_peak': dec_peak, 'preview_rms_dbfs':
        20.0 * math.log10(max(rms, 1e-9) / 32768.0), 'encode_s': enc_s,
        'build_s': time.time() - t0,
    }


# ---------------------------------------------------------------------------------------------
# ARAM map
# ---------------------------------------------------------------------------------------------

def aram_map(spec_aram, entries):
    """Lay the samples out in ARAM and give each its address (sets entry['aram_addr']).

    Regions: pages 0/1, the driver and sequence reserves, the sample directory (4 bytes per
    sample: start and loop address), the samples packed from sample_addr, and the echo buffer
    at 0x10000 - edl * 2048. Returns (map dict, list of problems; empty when it fits).
    """
    size = int(spec_aram.get('size', 65536))
    drv = int(spec_aram['reserved_driver_bytes'])
    seq = int(spec_aram['reserved_sequence_bytes'])
    dir_addr = parse_addr(spec_aram['dir_addr'])
    sample_addr = parse_addr(spec_aram['sample_addr'])
    edl = int(spec_aram['edl'])
    echo_bytes = edl * 2048 if edl else 4
    echo_addr = 0x10000 - edl * 2048 if edl else 0x10000 - 4

    # Fixed regions in address order, then the samples.
    regions = [('pages 0/1', 0x0000, 0x0200),
               ('driver', 0x0200, 0x0200 + drv),
               ('sequence', 0x0200 + drv, 0x0200 + drv + seq),
               ('sample directory', dir_addr, dir_addr + 4 * len(entries))]
    addr = sample_addr
    for e in entries:
        e['aram_addr'] = addr
        e['loop_addr'] = addr + 9 * e['loop_block'] if e['loop_block'] is not None else None
        addr += e['bytes']
    regions.append(('samples', sample_addr, addr))
    regions.append(('free', addr, echo_addr))
    regions.append(('echo buffer', echo_addr, echo_addr + echo_bytes))

    # Overlaps and bounds.
    problems = []
    if dir_addr % 256:
        problems.append(f'sample directory 0x{dir_addr:04X} is not on a page boundary')
    used = [r for r in regions if r[0] != 'free']
    for (na, sa, ea), (nb, sb, eb) in zip(used, used[1:]):
        if sb < ea:
            problems.append(f'{nb} at 0x{sb:04X} overlaps {na} (ends 0x{ea:04X})')
    if addr > echo_addr:
        problems.append(f'samples end at 0x{addr:04X}, past the echo buffer at 0x{echo_addr:04X}')
    end = max(r[2] for r in regions)
    if end > size:
        problems.append(f'map ends at 0x{end:04X}, past {size} bytes')
    out = {'size': size, 'dir_addr': dir_addr, 'sample_addr': sample_addr,
           'sample_end': addr, 'echo_addr': echo_addr, 'echo_bytes': echo_bytes, 'edl': edl,
           'free_bytes': echo_addr - addr,
           'regions': [{'name': n, 'start': s, 'end': e, 'bytes': e - s} for n, s, e in regions],
           'directory': [{'name': e['name'], 'start': e['aram_addr'], 'loop': e['loop_addr']
                          if e['loop_addr'] is not None else e['aram_addr']} for e in entries]}
    return out, problems


# ---------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------

def print_tables(results, amap):
    """Print the sample table, the check table and the ARAM map."""
    print()
    print(f'{"name":<8} {"source":<8} {"root":>4} {"rate":>10} {"f0":>8} {"samples":>7} '
          f'{"sec":>6} {"loop st":>7} {"loop len":>8} {"bytes":>6} {"SNR dB":>6} '
          f'{"maxerr":>6} {"ARAM":>6}')
    for r in results:
        e = r['entry']
        f0 = f'{e["f0"]:.3f}' if e['f0'] else '-'
        lst = str(e['loop_block'] * 16) if e['loop_block'] is not None else '-'
        lln = str(e['loop_samples']) if e['loop_block'] is not None else '-'
        print(f'{e["name"]:<8} {e["source"]:<8} {e["root"]:>4} {e["rate"]:>10.3f} {f0:>8} '
              f'{e["samples"]:>7} {e["samples"] / e["rate"]:>6.3f} {lst:>7} {lln:>8} '
              f'{e["bytes"]:>6} {e["snr_db"]:>6.1f} {e["max_err"]:>6} 0x{e["aram_addr"]:04X}')

    # Loop seam, pitch and level checks.
    print()
    print('checks: seam = jump across the loop seam vs the 99th percentile step in the loop '
          '(ratio; curve = same for the slope change; pcm = ratio before BRR);')
    print('        ls/loop err = RMS coding error of the filter-0 loop-start block / rest of '
          'the loop; pitch = FFT of the decoded loop (tonal: cents vs note and f0;')
    print('        tail: strongest render partial vs the loop)')
    print(f'{"name":<8} {"seam":>6} {"p99":>6} {"ratio":>5} {"curve":>5} {"pcm":>5} {"rho":>5} '
          f'{"ls err":>6} {"lp err":>6} {"pitch Hz":>8} {"vs note":>7} {"vs f0":>6} '
          f'{"vs rend":>7} {"peak":>6} {"rms dB":>6}')
    for r in results:
        e = r['entry']
        sm, sp, p = r['seam'], r['seam_pcm'], r['pitch']
        if sm:
            seam = (f'{sm["seam_step"]:>6.0f} {sm["p99_step"]:>6.0f} {sm["step_ratio"]:>5.2f} '
                    f'{sm["curve_ratio"]:>5.2f} {sp["step_ratio"]:>5.2f} {r["rho"]:>5.2f} '
                    f'{r["ls_block_rms"]:>6.0f} {r["loop_err_rms"]:>6.0f}')
        else:
            seam = ' '.join(f'{"-":>{w}}' for w in (6, 6, 5, 5, 5, 5, 6, 6))
        if p:
            def cents(v, w):
                """Format a cents value, or a dash when there is none."""
                return f'{v:>+{w}.2f}' if v is not None else f'{"-":>{w}}'
            pitch = (f'{p["fft_hz"]:>8.2f} {cents(p["cents_vs_note"], 7)} '
                     f'{cents(p["cents_vs_f0"], 6)} {cents(p["cents_vs_render"], 7)}')
        else:
            pitch = f'{"-":>8} {"-":>7} {"-":>6} {"-":>7}'
        print(f'{e["name"]:<8} {seam} {pitch} {r["dec_peak"]:>6} {r["preview_rms_dbfs"]:>6.1f}')

    # ARAM map.
    print()
    print(f'{"region":<17} {"start":>6} {"end":>6} {"bytes":>6}')
    for reg in amap['regions']:
        last = reg['end'] - 1 if reg['end'] > reg['start'] else reg['end']
        print(f'{reg["name"]:<17} 0x{reg["start"]:04X} 0x{last:04X} {reg["bytes"]:>6}')


def main():
    """Build the bank described by a bank_spec.json into --out."""
    ap = argparse.ArgumentParser(
        description='Build an S-DSP BRR sample bank from a bank_spec.json.')
    ap.add_argument('spec', help='bank_spec.json of the piece')
    ap.add_argument('--out', required=True, help='output folder for the .brr files and bank.json')
    ap.add_argument('--jobs', type=int, default=min(12, os.cpu_count() or 1),
                    help='samples built at once (default: up to 12)')
    args = ap.parse_args()
    t0 = time.time()
    with open(args.spec) as f:
        spec = json.load(f)
    if spec.get('sf2') in (None, '', 'auto'):
        spec['sf2'] = paths.soundfont_or_exit()
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    print(f'bank: {len(spec["samples"])} samples from {spec["sf2"]} -> {out_dir}')

    # Render and build every sample, several at once; the renders live in a temp folder.
    tmp = tempfile.mkdtemp(prefix='snes_bank_')
    try:
        with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futs = [pool.submit(build_sample, s, spec, tmp, out_dir) for s in spec['samples']]
            results = [fu.result() for fu in futs]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ARAM layout, bank.json, tables.
    entries = [r['entry'] for r in results]
    amap, problems = aram_map(spec['aram'], entries)
    total = sum(e['bytes'] for e in entries)
    bank = {'spec': os.path.basename(args.spec), 'sf2': spec['sf2'],
            'samples': entries, 'aram': amap, 'total_sample_bytes': total}
    with open(os.path.join(out_dir, 'bank.json'), 'w') as f:
        json.dump(bank, f, indent=2)
        f.write('\n')
    print_tables(results, amap)
    enc = sum(r['encode_s'] for r in results)
    n_enc = sum(r['entry']['samples'] for r in results)
    print(f'\ntotal sample bytes {total} ({total / 1024:.1f} KB), free before echo '
          f'{amap["free_bytes"]} bytes')
    print(f'encode: {n_enc} samples in {enc:.1f} s CPU ({n_enc / max(enc, 1e-9):.0f} samples/s); '
          f'build {time.time() - t0:.1f} s wall')
    print(f'wrote {os.path.join(out_dir, "bank.json")}')
    if problems:
        for p in problems:
            print(f'ERROR: {p}')
        sys.exit(1)


if __name__ == '__main__':
    main()
