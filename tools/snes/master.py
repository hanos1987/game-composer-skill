#!/usr/bin/env python3
# Master a 32 kHz S-DSP render (from tools/snes/render.py) to a 48 kHz release file.
#
# What it does: reads PREFIX_32k.wav (int16 stereo, 32000 Hz), converts to float, resamples
# to 48000 Hz (scipy resample_poly 3/2), applies a cosine fade-out over the last --fade seconds,
# then uses the repo's loudness method (ffmpeg): measure, a peak limiter in front only when the
# gain to the target would push the true peak past -1.5 dBTP, then two-pass loudnorm in linear
# mode (I=-14, TP=-1.5, LRA=--lra, default 20; loudnorm only stays linear when the measured
# loudness range fits under it, so very wide pieces need a larger value, up to 50). It writes PREFIX.wav (48 kHz, 24-bit), PREFIX.mp3 (320 kbps),
# PREFIX_waveform.png and PREFIX_master.json, and prints the measurements of the WAV and the MP3
# (integrated loudness, true peak, loudness range, duration, clipped samples). It fails unless
# the WAV lands at -14.0 +- 0.2 LUFS and <= -1.0 dBTP.
#
# How to run: python3 tools/snes/master.py PREFIX_32k.wav --out PREFIX [--fade 0.5] [--lufs -14] [--tp -1]
#                 [--lra 20]

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/, for paths.py
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np
from scipy.signal import resample_poly

OUT_RATE = 48000
PRE_TP = -1.5           # dBTP the limiter and loudnorm aim for (0.5 dB under the limit)
LUFS_TOL = 0.2
LRA = 20                # default loudnorm LRA target (--lra)
LRA_MAX = 50            # the largest LRA ffmpeg's loudnorm accepts


def run(cmd, log):
    """Run a command, record it in the log, and return the CompletedProcess (fails on error)."""
    log['commands'].append(cmd)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f'command failed ({r.returncode}): {" ".join(cmd)}\n{r.stderr[-2000:]}')
    return r


def read_wav16(path):
    """Read a 16-bit PCM WAV. Returns (rate, float64 array (n, channels) in -1..1)."""
    with wave.open(path, 'rb') as w:
        if w.getsampwidth() != 2:
            raise SystemExit(f'{path}: expected 16-bit PCM, got {8 * w.getsampwidth()}-bit')
        rate, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, ch)
    return rate, x.astype(np.float64) / 32768.0


def write_wav_float(path, x, rate):
    """Write a float32 WAV (IEEE float, format tag 3) with the scipy writer."""
    from scipy.io import wavfile
    wavfile.write(path, rate, x.astype(np.float32))


def last_json_block(text):
    """Return the last JSON object printed in ffmpeg's stderr (loudnorm prints one)."""
    blocks = re.findall(r'\{[^{}]*\}', text)
    if not blocks:
        raise SystemExit('no JSON block found in ffmpeg output')
    return json.loads(blocks[-1])


def parse_ebur128(text):
    """Read I, LRA and true peak from the Summary block of ffmpeg's ebur128 filter (peak=true)."""
    def first_after(marker, pattern):
        """The first number matching pattern after marker in the text (None if missing)."""
        i = text.find(marker)
        if i < 0:
            return None
        m = re.search(pattern, text[i:])
        return float(m.group(1)) if m else None
    return {
        'integrated_lufs': first_after('Integrated loudness:', r'I:\s+(-?[\d.]+|-?inf) LUFS'),
        'lra_lu': first_after('Loudness range:', r'LRA:\s+(-?[\d.]+|-?inf) LU'),
        'true_peak_dbtp': first_after('True peak:', r'Peak:\s+(-?[\d.]+|-?inf) dBFS'),
    }


def decode_float(path, log):
    """Decode any audio file to float32 (n, 2) with ffmpeg (for clip counts and duration)."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-i', path, '-f', 'f32le', '-ac', '2', '-'],
                       capture_output=True)
    log['commands'].append(['ffmpeg', '-i', path, '-f', 'f32le', '-ac', '2', '-'])
    if r.returncode != 0:
        raise SystemExit(f'could not decode {path}')
    return np.frombuffer(r.stdout, dtype='<f4').reshape(-1, 2)


def measure(path, log, full_scale):
    """Loudness (ebur128 peak mode), duration and clipped samples of a file.

    full_scale: the level counted as clipped (the largest positive code of the format, as float).
    """
    r = run(['ffmpeg', '-hide_banner', '-nostdin', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], log)
    m = parse_ebur128(r.stderr)
    x = decode_float(path, log)
    p = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], log)
    m['duration_s'] = round(float(p.stdout.strip()), 3)
    m['decoded_samples'] = int(len(x))
    m['clipped_samples'] = int(np.count_nonzero(np.abs(x) >= full_scale))
    m['sample_peak_dbfs'] = round(20 * np.log10(max(float(np.abs(x).max()), 1e-12)), 2)
    return m


def limiter(limit_db):
    """The ffmpeg peak limiter put in front of loudnorm (repo settings, delay compensated)."""
    return (f'alimiter=limit={10 ** (limit_db / 20):.5f}:attack=5:release=80:level=false:asc=1:latency=1')


def loudnorm_pass1(src, pre, target, lra, log):
    """Measure src through the pre-chain with loudnorm's first pass (LRA target lra). Returns its JSON dict."""
    chain = (pre + ',' if pre else '') + f'loudnorm=I={target}:TP={PRE_TP}:LRA={lra:g}:print_format=json'
    r = run(['ffmpeg', '-hide_banner', '-nostdin', '-i', src, '-af', chain, '-f', 'null', '-'], log)
    return last_json_block(r.stderr)


def main():
    """Master a 32 kHz render: resample, fade, loudness, WAV/MP3/PNG, measurements."""
    ap = argparse.ArgumentParser(description='Master a 32 kHz S-DSP render to 48 kHz, -14 LUFS, <= -1 dBTP.')
    ap.add_argument('wav', help='PREFIX_32k.wav from render.py')
    ap.add_argument('--out', required=True, help='output prefix: writes PREFIX.wav, .mp3, _waveform.png')
    ap.add_argument('--fade', type=float, default=0.5, help='cosine fade-out length in seconds (default 0.5)')
    ap.add_argument('--lufs', type=float, default=-14.0, help='target integrated loudness (default -14)')
    ap.add_argument('--tp', type=float, default=-1.0, help='true-peak ceiling in dBTP (default -1)')
    ap.add_argument('--lra', type=float, default=LRA,
                    help=f'loudnorm loudness-range target in LU, 1..{LRA_MAX} (default {LRA}); raise it for '
                         'very wide-range pieces so loudnorm stays linear')
    ap.add_argument('--color', default='0x4fc3f7', help='waveform colour (default 0x4fc3f7)')
    args = ap.parse_args()
    if not 1 <= args.lra <= LRA_MAX:
        ap.error(f'--lra must be between 1 and {LRA_MAX}')
    if args.fade < 0:
        ap.error('--fade must not be negative')
    log = {'params': vars(args), 'commands': [], 'status': 'running'}
    wav_path, mp3_path = args.out + '.wav', args.out + '.mp3'
    png_path, json_path = args.out + '_waveform.png', args.out + '_master.json'

    # 1-2. int16 -> float, 32000 -> 48000, cosine fade-out.
    rate, x = read_wav16(args.wav)
    if rate != 32000:
        raise SystemExit(f'{args.wav}: expected 32000 Hz, got {rate}')
    y = resample_poly(x, 3, 2, axis=0)
    nf = min(len(y), round(args.fade * OUT_RATE))
    if nf > 0:
        y[-nf:] *= (0.5 * (1 + np.cos(np.pi * np.arange(nf) / nf)))[:, None]
    log.update(input_samples=len(x), resampled_samples=len(y), fade_samples=nf,
               resampled_peak_dbfs=round(20 * np.log10(max(np.abs(y).max(), 1e-12)), 2))
    print(f'{args.wav}: {len(x)} samples at 32 kHz -> {len(y)} at 48 kHz ({len(y) / OUT_RATE:.3f} s), '
          f'fade {args.fade:g} s, peak {log["resampled_peak_dbfs"]} dBFS')

    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'pre.wav')
        write_wav_float(src, y, OUT_RATE)

        # 3. Measure; limiter in front only when the gain would push the true peak past -1.5 dBTP.
        j0 = loudnorm_pass1(src, '', args.lufs, args.lra, log)
        gain = args.lufs - float(j0['input_i'])
        log['measure'] = j0
        print(f"measured {j0['input_i']} LUFS, {j0['input_tp']} dBTP, LRA {j0['input_lra']}; "
              f'gain to {args.lufs:g} LUFS: {gain:+.2f} dB')
        pre = ''
        j1 = j0
        if float(j0['input_tp']) + gain > PRE_TP:
            # The limiter ceiling (before the gain) so the gained true peak lands under -1.5 dBTP;
            # tightened until loudnorm's first pass agrees (limiting lowers the loudness a little).
            lim_db = PRE_TP - gain - 0.3
            for attempt in range(8):
                pre = limiter(lim_db)
                j1 = loudnorm_pass1(src, pre, args.lufs, args.lra, log)
                over = float(j1['input_tp']) + (args.lufs - float(j1['input_i'])) - PRE_TP
                print(f'  limiter at {lim_db:.2f} dBFS: {j1["input_i"]} LUFS, {j1["input_tp"]} dBTP '
                      f'(gained TP {over + PRE_TP:+.2f} dBTP)')
                if over <= -0.05:
                    break
                lim_db -= over + 0.1
            log['limiter_db'] = round(lim_db, 3)
        else:
            print('  no limiter needed')
        log.update(pre_chain=pre, loudnorm_pass1=j1)

        # Pass 2: linear loudnorm with the pass 1 numbers, 48 kHz 24-bit.
        loud2 = (f'loudnorm=I={args.lufs}:TP={PRE_TP}:LRA={args.lra:g}'
                 f":measured_I={j1['input_i']}:measured_TP={j1['input_tp']}:measured_LRA={j1['input_lra']}"
                 f":measured_thresh={j1['input_thresh']}:offset=0:linear=true:print_format=json")
        chain = (pre + ',' if pre else '') + loud2
        r = run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', src, '-af', chain,
                 '-ar', str(OUT_RATE), '-c:a', 'pcm_s24le', wav_path], log)
        j2 = last_json_block(r.stderr)
        log['loudnorm_pass2'] = j2
        print(f"pass 2: {j2['normalization_type']}, output {j2['output_i']} LUFS, {j2['output_tp']} dBTP")
        if j2['normalization_type'] != 'linear':
            log.update(status='failed', failure='loudnorm fell back to dynamic mode')
            with open(json_path, 'w') as f:
                json.dump(log, f, indent=2)
            raise SystemExit('loudnorm fell back to dynamic mode (the result would not be linear)')

    # 4. MP3 and waveform.
    run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', wav_path, '-c:a', 'libmp3lame', '-b:a', '320k',
         mp3_path], log)
    run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', wav_path, '-filter_complex',
         f'showwavespic=s=1600x400:colors={args.color}', '-frames:v', '1', png_path], log)

    # Measurements of both files, and the checks.
    m_wav = measure(wav_path, log, (2 ** 23 - 1) / 2 ** 23)
    m_mp3 = measure(mp3_path, log, 1.0)
    log.update(wav=m_wav, mp3=m_mp3,
               outputs={'wav': wav_path, 'mp3': mp3_path, 'waveform': png_path, 'json': json_path})
    for name, m in (('WAV', m_wav), ('MP3', m_mp3)):
        print(f"{name}: {m['integrated_lufs']} LUFS, true peak {m['true_peak_dbtp']} dBTP, LRA {m['lra_lu']} LU, "
              f"{m['duration_s']} s, clipped samples {m['clipped_samples']}")
    problems = []
    if abs(m_wav['integrated_lufs'] - args.lufs) > LUFS_TOL:
        problems.append(f"WAV loudness {m_wav['integrated_lufs']} LUFS is not {args.lufs:g} +- {LUFS_TOL}")
    if m_wav['true_peak_dbtp'] > args.tp:
        problems.append(f"WAV true peak {m_wav['true_peak_dbtp']} dBTP is over {args.tp:g}")
    log['status'] = 'failed' if problems else 'ok'
    log['problems'] = problems
    with open(json_path, 'w') as f:
        json.dump(log, f, indent=2)
    if problems:
        raise SystemExit('master check failed: ' + '; '.join(problems))
    print(f'wrote {wav_path}, {mp3_path}, {png_path}, {json_path}')


if __name__ == '__main__':
    main()
