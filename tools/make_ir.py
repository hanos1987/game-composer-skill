#!/usr/bin/env python3
# Synthetic stereo cathedral or hall impulse response (wet only, no direct sound).
#
# What it does: makes independent seeded Gaussian noise per channel, splits it into octave
# bands (63 Hz to 16 kHz), gives each band its own exponential decay (RT60 interpolated on
# log frequency: low, mid and high anchors), starts it after the predelay with a 30 ms fade-in,
# adds sparse early reflections, normalises each channel to unit energy and writes a float32
# WAV. It then measures the RT60 of each octave band (Schroeder backward integration, T30 fit)
# and prints it next to the target, so the decay can be checked.
#
# How to run: python3 tools/make_ir.py OUT.wav [--length 10] [--rt60 6.5] [--lf-rt60 8.0]
#             [--hf-rt60 2.2] [--predelay 0.04] [--er 14] [--seed 1] [--rate 48000]

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np
from scipy import signal
from scipy.io import wavfile

BAND_CENTERS = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
ER_WINDOW_S = 0.12  # early reflections fall between the predelay and this time
FADE_IN_S = 0.03    # the diffuse tail fades in over this time after the predelay


def band_rt60(center_hz, lf, mid, hf):
    """RT60 for one band centre. Low at <=125 Hz, mid at 500-1000 Hz, high at >=8 kHz, log-interpolated."""
    x = np.log2(center_hz)
    xs = np.log2([125.0, 500.0, 1000.0, 8000.0])
    return float(np.interp(x, xs, [lf, mid, mid, hf]))


def band_edges(center_hz, rate):
    """Edges of an octave band around a centre frequency, or None when it is above Nyquist."""
    lo = center_hz / np.sqrt(2)
    hi = min(center_hz * np.sqrt(2), rate / 2 * 0.98)
    if lo >= rate / 2 * 0.98:
        return None
    return lo, hi


def band_filter(x, center_hz, rate):
    """Zero-phase octave bandpass of x around center_hz."""
    lo, hi = band_edges(center_hz, rate)
    sos = signal.butter(4, [lo, hi], btype='band', fs=rate, output='sos')
    return signal.sosfiltfilt(sos, x)


def make_channel(rng, n, rate, args, er_count):
    """Build one channel of the impulse response before normalisation."""
    pre = int(round(args.predelay * rate))
    out = np.zeros(n)
    tail_len = n - pre
    t = np.arange(tail_len) / rate
    fade = np.clip(t / FADE_IN_S, 0.0, 1.0)
    diffuse = np.zeros(tail_len)
    for c in BAND_CENTERS:
        if band_edges(c, rate) is None:
            continue
        noise = rng.standard_normal(tail_len)
        band = band_filter(noise, c, rate)
        rt = band_rt60(c, args.lf_rt60, args.rt60, args.hf_rt60)
        env = 10.0 ** (-3.0 * t / rt)  # amplitude falls 60 dB in RT60 seconds
        diffuse += band * env
    out[pre:] = diffuse * fade
    # Sparse early reflections between the predelay and 0.12 s, different in each channel.
    if er_count > 0 and args.predelay < ER_WINDOW_S:
        times = np.sort(rng.uniform(args.predelay, ER_WINDOW_S, er_count))
        for k, when in enumerate(times):
            idx = int(round(when * rate))
            if idx >= n:
                continue
            sign = 1.0 if rng.uniform() < 0.5 else -1.0
            amp = rng.uniform(0.5, 1.0) * (1.0 - 0.6 * k / max(er_count - 1, 1))
            out[idx] += sign * amp
    return out


def schroeder_t30(x, rate):
    """RT60 from the T30 fit of the Schroeder backward-integrated energy decay of x."""
    energy = x ** 2
    edc = np.cumsum(energy[::-1])[::-1]
    if edc[0] <= 0:
        return float('nan')
    db = 10 * np.log10(np.maximum(edc / edc[0], 1e-12))
    t = np.arange(len(x)) / rate
    sel = (db <= -5) & (db >= -35)
    if sel.sum() < 10:
        return float('nan')
    slope, _ = np.polyfit(t[sel], db[sel], 1)
    return -60.0 / slope


def measure(ir, rate, args):
    """Print the measured RT60 of each octave band (left channel) next to its target."""
    print('band   target RT60   measured T30 RT60')
    left = ir[:, 0]
    for c in BAND_CENTERS:
        if band_edges(c, rate) is None:
            continue
        target = band_rt60(c, args.lf_rt60, args.rt60, args.hf_rt60)
        measured = schroeder_t30(band_filter(left, c, rate), rate)
        print(f'{c:6d} Hz   {target:6.2f} s       {measured:6.2f} s')


def main():
    """Parse arguments, build the impulse response, write it and print the band RT60s."""
    ap = argparse.ArgumentParser(description='Make a synthetic stereo hall/cathedral impulse response.')
    ap.add_argument('out', help='output WAV path (float32, stereo)')
    ap.add_argument('--length', type=float, default=10.0, help='length in seconds (default 10)')
    ap.add_argument('--rt60', type=float, default=6.5, help='RT60 at 500-1000 Hz (default 6.5)')
    ap.add_argument('--lf-rt60', type=float, default=8.0, help='RT60 at <=125 Hz (default 8.0)')
    ap.add_argument('--hf-rt60', type=float, default=2.2, help='RT60 at >=8 kHz (default 2.2)')
    ap.add_argument('--predelay', type=float, default=0.04, help='silence before the tail, s (default 0.04)')
    ap.add_argument('--er', type=int, default=14, help='early reflection taps (default 14, 0 for none)')
    ap.add_argument('--seed', type=int, default=1, help='random seed (default 1)')
    ap.add_argument('--rate', type=int, default=48000, help='sample rate (default 48000)')
    args = ap.parse_args()

    rate = args.rate
    n = int(round(args.length * rate))
    rng = np.random.default_rng(args.seed)
    left = make_channel(rng, n, rate, args, args.er)
    right = make_channel(rng, n, rate, args, args.er)
    ir = np.stack([left, right], axis=1)
    for c in range(2):
        ir[:, c] /= np.sqrt(np.sum(ir[:, c] ** 2))  # unit energy per channel
    wavfile.write(args.out, rate, ir.astype(np.float32))
    print(f'wrote {args.out}: {args.length:g} s, {rate} Hz, stereo float32, seed {args.seed}')
    measure(ir, rate, args)


if __name__ == '__main__':
    main()
