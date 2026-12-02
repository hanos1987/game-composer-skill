#!/usr/bin/env python3
# Master render chain for a MIDI file: FluidSynth, optional per-port stems, optional IR reverb, limiter, loudnorm.
#
# What it does: (a) renders the MIDI with FluidSynth to a 32-bit float WAV at 48 kHz;
# (b) optionally convolves it with an impulse response (make_ir.py or any stereo IR);
# (c) trims to the last note-off plus a tail, fades out, applies the gain and a peak limiter
# with ffmpeg; (d) two-pass loudnorm to -14 LUFS / -1 dBTP / LRA 20 (linear mode only; --lufs and
# --true-peak change the target, tools/master_lra.py the LRA);
# (e) writes a 24-bit WAV master, a 320 kbps MP3 and a waveform PNG; (f) measures the
# final WAV with ebur128; (g) writes OUTDIR/basename_render.json with every parameter,
# every command, both loudnorm JSON blocks and the measurements.
# Every command is printed as it runs. The render starts at the MIDI's time 0 (nothing is trimmed off the front).
# SoundFont: --sf2, else the General MIDI SoundFont tools/paths.py finds (MUSIC_TOOLKIT_SF2, then FluidR3_GM,
# GeneralUser GS or default-GM.sf2 in the usual Linux and macOS folders, then soundfonts/ in the toolkit root).
# Two ports: FluidSynth 2.3.4 ignores the MIDI port meta event (FF 21), so when tracks sit on more
# than one port the MIDI is split into one file per port (conductor track 0 + that port's tracks,
# chunk bytes unchanged), each is rendered with the same command to OUTDIR/raw_port<N>.wav, and
# the renders are summed sample by sample into OUTDIR/raw.wav. FluidSynth's reverb is linear, so
# the sum matches one synth with 16 channels per port. A one-port MIDI renders exactly as before.
# Voices: it counts the most notes held at once (per port render) and prints it next to the
# polyphony in effect, with a WARNING when held notes x 2 (stereo samples) pass 80% of it.
# Stems: --stem PORT:gain=DB,wet=W,dry=D and --stem-fx PORT=CHAIN (both repeatable) process each
# port on its own before the sum. Per port: render -> ffmpeg filter chain (float in, float out,
# same rate and length) to OUTDIR/fx_port<N>.wav -> static gain -> IR mix with that port's wet/dry
# -> OUTDIR/stem_port<N>.wav (float32). The stems are summed into raw_ir.wav (raw.wav without --ir)
# and the master chain carries on unchanged. A port with no settings gets gain 0, no filter and the
# global --wet/--dry. The filter chain has its own option because it holds commas and colons.
# Without --stem/--stem-fx nothing changes: the ports are summed first and the sum is convolved.
# Disk use: before rendering it checks the output folder's filesystem has room for the peak, estimated
# as (ports + 2) float WAVs ((ports + 3) with --keep-raw) of (last note-off + tail + 15 s) x 48000 x 2
# x 4 bytes, plus the 24-bit master (0.75 of one), plus --min-free GB, and refuses when it does not.
# Without --keep-raw each intermediate is deleted as soon as it is no longer needed: raw_port<N>.wav
# once summed or turned into its stem, fx_port<N>.wav and stem_port<N>.wav once the stems are summed,
# raw.wav once raw_ir.wav is written, the file the master is made from (raw_ir.wav, or raw.wav without
# an IR) once the final WAV is written, and the per-port MIDIs and the extra SoundFont command file
# once the renders are done. The JSON's cleanup block lists what was deleted. When the run stops on an
# error the remaining intermediates are kept and listed. --keep-raw keeps every intermediate (needed for
# tools/analyze.py --raw, which reads raw_ir.wav).
# Not in the core toolkit: the SFZ sample engine (--engine sfz and its options), the hybrid synth layer
# (--hybrid, --hybrid-map) and the glue master bus (--master-bus glue). Those options stop the run with a
# one-line message instead of rendering without them.
#
# How to run: python3 tools/render.py MIDI --out OUTDIR/basename [--sf2 PATH] [--gain 0.4]
#             [--reverb ROOM,DAMP,WIDTH,LEVEL] [--no-fs-reverb] [--tail 4] [--fade 0.5]
#             [--pre-gain -1.5] [--limit-db -3] [--ir IR.wav --wet W --dry D]
#             [--color 0x4fc3f7] [--extra-sf2 PATH:BANKOFS] [--polyphony N]
#             [--stem PORT:gain=DB,wet=W,dry=D] [--stem-fx PORT=FFMPEG_FILTER_CHAIN]
#             [--lufs -14] [--true-peak -1] [--keep-raw] [--min-free 1.0]

import argparse
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402
from scipy.io import wavfile  # noqa: E402

import midifile  # noqa: E402

warnings.filterwarnings('ignore', message='Chunk')

DEFAULT_SF2 = paths.soundfont()   # the GM SoundFont tools/paths.py finds (None when there is none)
DEFAULT_REVERB = '0.85,0.3,1.0,0.7'
RATE = 48000
TARGET_I = -14    # LUFS
TARGET_TP = -1    # dBTP
TARGET_LRA = 20   # LU
FS_DEFAULT_POLYPHONY = 256   # FluidSynth's synth.polyphony when -o synth.polyphony is not passed
VOICE_WARN_SHARE = 0.8       # warn when held notes x 2 pass this share of the polyphony
DISK_ALLOW_S = 15.0          # seconds added to last note-off + tail when estimating a float WAV's size
MASTER_SHARE = 0.75          # the 24-bit master is 3/4 the size of a float WAV of the same length
# Options of the extended toolkit (SFZ engine, hybrid layer, glue master bus) that the core toolkit does not include:
# option -> what it belongs to. NOT_IN_CORE_OK lists the values that only restate the core default and are accepted.
NOT_IN_CORE = {'--engine': 'the SFZ sample engine', '--map': 'the SFZ sample engine',
               '--work': 'the SFZ engine and hybrid layer', '--jobs': 'the SFZ engine and hybrid layer',
               '--sfz-polyphony': 'the SFZ sample engine', '--send-wet': 'the SFZ sample engine',
               '--send-ir': 'the SFZ sample engine', '--keep-work': 'the SFZ engine and hybrid layer',
               '--hybrid': 'the hybrid synth layer', '--hybrid-map': 'the hybrid synth layer',
               '--master-bus': 'the glue master bus'}
NOT_IN_CORE_OK = {'--engine': ('fluidsynth',), '--master-bus': ('auto', 'off')}


def run(cmd, log):
    """Run a command, print it, keep it in the log, and stop on failure. Returns the CompletedProcess."""
    line = shlex.join(cmd)
    print('$ ' + line, flush=True)
    log['commands'].append(line)
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f'command failed with exit {r.returncode}')
    return r


def read_float(path):
    """Read a WAV as float64 with shape (samples, channels). Integer PCM is scaled to -1..1."""
    rate, x = wavfile.read(path)
    if x.ndim == 1:
        x = x[:, None]
    if x.dtype.kind == 'i':
        x = x.astype(np.float64) / float(2 ** (8 * x.dtype.itemsize - 1))
    return rate, x.astype(np.float64)


def write_float32(path, rate, x):
    """Write float samples (samples, channels) as a 32-bit float WAV."""
    wavfile.write(path, rate, x.astype(np.float32))


def read_ir(ir_path, rate):
    """Read an impulse response and check it has the render's sample rate."""
    ir_rate, h = read_float(ir_path)
    if ir_rate != rate:
        raise SystemExit(f'IR is {ir_rate} Hz but the render is {rate} Hz; make the IR with --rate {rate}')
    return h


def mix_ir(x, h, dry, wet):
    """dry * x + wet * (x convolved with h), x zero-padded to len(x) + len(h) - 1 to keep the full tail."""
    n, m = len(x), len(h)
    length = n + m - 1
    out = np.zeros((length, x.shape[1]))
    for c in range(x.shape[1]):
        hc = h[:, min(c, h.shape[1] - 1)]  # a mono IR is used for both channels
        dry_c = np.zeros(length)
        dry_c[:n] = x[:, c]
        wet_c = signal.fftconvolve(x[:, c], hc, mode='full')
        out[:, c] = dry * dry_c + wet * wet_c
    return out


def convolve_ir(raw_path, ir_path, out_path, dry, wet):
    """Mix the dry render with its convolution with an impulse response. Output keeps the full reverb tail."""
    rate, x = read_float(raw_path)
    h = read_ir(ir_path, rate)
    write_float32(out_path, rate, mix_ir(x, h, dry, wet))
    return out_path


def port_groups(mid):
    """Group the tracks by MIDI port (meta 0x21). Returns {port: [track indices]}, conductor not included.

    A track without a port event is on port 0. A track that names more than one port stops the run,
    because its chunk cannot be split without changing its bytes. Tempo events outside track 0
    stop it too, since only the conductor is copied into every port's file.
    """
    groups = {}
    for t in mid.tracks[1:]:
        if len(t.ports) > 1:
            raise SystemExit(f'track {t.index} ({t.name}) names more than one port: {t.ports}')
        if any(e.kind == 'meta' and e.meta == 0x51 for e in t.events):
            raise SystemExit(f'track {t.index} ({t.name}) has tempo events; only track 0 may carry tempo '
                             f'when the MIDI is split by port')
        groups.setdefault(t.ports[0] if t.ports else 0, []).append(t.index)
    return dict(sorted(groups.items()))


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


def voice_check(label, held, polyphony):
    """Print the held-note count next to the polyphony, with a WARNING when voice stealing is likely."""
    risky = held * 2 > VOICE_WARN_SHARE * polyphony
    line = (f'{label}: at most {held} notes held at once (x2 stereo = {held * 2} voices), '
            f'polyphony {polyphony}')
    if risky:
        line = (f'WARNING {line}: over {VOICE_WARN_SHARE:.0%} of the polyphony, FluidSynth may steal '
                f'voices; try --polyphony {2 ** math.ceil(math.log2(held * 2 / VOICE_WARN_SHARE))}')
    print(line)
    return {'max_held_notes': held, 'voices_estimate': held * 2, 'polyphony': polyphony, 'warning': risky}


def sum_wavs(paths, out_path):
    """Sum float WAVs sample by sample in float64, zero-padding to the longest, and write float32.

    Returns (rate, peak of each input, peak of the sum, length of each input in samples).
    """
    rate = None
    parts = []
    for p in paths:
        r, x = read_float(p)
        if rate is not None and r != rate:
            raise SystemExit(f'{p} is {r} Hz but the other port renders are {rate} Hz')
        rate = r
        parts.append(x)
    length = max(len(x) for x in parts)
    chans = max(x.shape[1] for x in parts)
    out = np.zeros((length, chans))
    for x in parts:
        out[:len(x), :x.shape[1]] += x
    write_float32(out_path, rate, out)
    peaks = [float(np.max(np.abs(x))) if x.size else 0.0 for x in parts]
    return rate, peaks, float(np.max(np.abs(out))) if out.size else 0.0, [len(x) for x in parts]


def dbfs(v):
    """Amplitude to dBFS. Zero gives -inf."""
    return 20 * math.log10(v) if v > 0 else float('-inf')


def peak_rms(x):
    """Peak and RMS (over every sample of every channel) of a float signal, as amplitudes."""
    if not x.size:
        return 0.0, 0.0
    return float(np.max(np.abs(x))), float(np.sqrt(np.mean(np.square(x))))


STEM_KEYS = ('gain', 'wet', 'dry')


def parse_stems(stem_items, fx_items, have_ir):
    """Read --stem PORT:key=value[,key=value...] and --stem-fx PORT=CHAIN into {port: {key: value}}.

    Keys are gain (dB), wet and dry (numbers) and fx (the filter chain, from --stem-fx only).
    The same port may be named in several items, but each key only once per port.
    """
    stems = {}
    for item in stem_items:
        port_s, sep, body = item.partition(':')
        if not sep or not port_s.strip().isdigit() or not body.strip():
            raise SystemExit(f'--stem needs PORT:key=value[,key=value...], got {item!r}')
        s = stems.setdefault(int(port_s), {})
        for kv in body.split(','):
            key, eq, val = (part.strip() for part in kv.partition('='))
            if key == 'fx':
                raise SystemExit(f'--stem {item!r}: fx is not allowed in --stem because filter chains hold '
                                 f'commas; use --stem-fx {port_s.strip()}=CHAIN')
            if key not in STEM_KEYS or not eq:
                raise SystemExit(f'--stem {item!r}: unknown or empty setting {kv!r} '
                                 f'(keys: {", ".join(STEM_KEYS)}; fx goes in --stem-fx)')
            if key in s:
                raise SystemExit(f'--stem: {key} is set twice for port {port_s.strip()}')
            try:
                s[key] = float(val)
            except ValueError:
                raise SystemExit(f'--stem {item!r}: {key} needs a number, got {val!r}')
            if not math.isfinite(s[key]):
                raise SystemExit(f'--stem {item!r}: {key} must be a finite number')
    for item in fx_items:
        port_s, sep, chain = item.partition('=')
        if not sep or not port_s.strip().isdigit() or not chain.strip():
            raise SystemExit(f'--stem-fx needs PORT=FILTER_CHAIN, got {item!r}')
        s = stems.setdefault(int(port_s), {})
        if 'fx' in s:
            raise SystemExit(f'--stem-fx: port {port_s.strip()} has two filter chains')
        s['fx'] = chain.strip()
    if not have_ir:
        mixed = [p for p, s in stems.items() if 'wet' in s or 'dry' in s]
        if mixed:
            raise SystemExit(f'--stem wet/dry needs --ir (set for port {", ".join(map(str, mixed))})')
    return dict(sorted(stems.items()))


def apply_fx(in_path, out_path, chain, log):
    """Run an ffmpeg filter chain on a float WAV, float out, and keep its sample rate and length.

    The rate and channel count must come out unchanged (the run stops otherwise; nothing is resampled).
    A chain that adds or drops samples is padded with silence or trimmed at the end back to the input
    length, and that is printed. Returns (rate, samples, record).
    """
    rate, x = read_float(in_path)
    cmd = ['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', in_path, '-af', chain, '-c:a', 'pcm_f32le', out_path]
    run(cmd, log)
    out_rate, y = read_float(out_path)
    if out_rate != rate:
        raise SystemExit(f'filter chain changed the sample rate from {rate} to {out_rate} Hz: {chain}')
    if y.shape[1] != x.shape[1]:
        raise SystemExit(f'filter chain changed the channels from {x.shape[1]} to {y.shape[1]}: {chain}')
    rec = {'chain': chain, 'command': shlex.join(cmd), 'output': out_path,
           'input_samples': len(x), 'filter_samples': len(y), 'length_fix': 'none'}
    if len(y) != len(x):
        diff = len(y) - len(x)
        if diff > 0:
            y = y[:len(x)]
            rec['length_fix'] = f'trimmed {diff} samples from the end'
        else:
            y = np.vstack([y, np.zeros((-diff, y.shape[1]))])
            rec['length_fix'] = f'padded {-diff} samples of silence at the end'
        print(f'  filter chain gave {len(x) + diff} samples for {len(x)} in: {rec["length_fix"]} '
              f'(any latency stays in the signal), rewrote {out_path}')
        write_float32(out_path, rate, y)
    return rate, y, rec


def process_stem(port, raw_wav, setting, ir, outdir, log):
    """Turn one port render into OUTDIR/stem_port<N>.wav: filter chain, then gain, then IR mix.

    setting holds gain_db, fx (or None), and wet and dry (None without --ir). ir is the IR samples
    or None. Prints and returns the record for the JSON: settings, the fx run, lengths, peaks and RMS.
    """
    rate, x = read_float(raw_wav)
    pk, rms = peak_rms(x)
    rec = {'port': port, 'raw': raw_wav, 'settings': setting, 'raw_samples': len(x),
           'raw_peak_dbfs': dbfs(pk), 'raw_rms_dbfs': dbfs(rms)}
    if setting['fx']:
        rate, x, rec['fx'] = apply_fx(raw_wav, os.path.join(outdir, f'fx_port{port}.wav'), setting['fx'], log)
        pk, rms = peak_rms(x)
        rec.update(fx_peak_dbfs=dbfs(pk), fx_rms_dbfs=dbfs(rms))
    if setting['gain_db'] != 0:
        x = x * 10 ** (setting['gain_db'] / 20)
    if ir is not None:
        x = mix_ir(x, ir, setting['dry'], setting['wet'])
    stem_path = os.path.join(outdir, f'stem_port{port}.wav')
    x = x.astype(np.float32)
    write_float32(stem_path, rate, x)
    pk, rms = peak_rms(x.astype(np.float64))
    rec.update(stem=stem_path, stem_samples=len(x), peak=pk, peak_dbfs=dbfs(pk), rms_dbfs=dbfs(rms))
    if ir is not None:
        rec['ir_samples'] = len(ir)
    steps = ['fx' if setting['fx'] else None, f'gain {setting["gain_db"]:+g} dB',
             f'IR dry {setting["dry"]:g} wet {setting["wet"]:g}' if ir is not None else None]
    print(f'  stem_port{port}.wav ({", ".join(s for s in steps if s)}): peak {dbfs(pk):.2f} dBFS, '
          f'RMS {dbfs(rms):.2f} dBFS (render peak {rec["raw_peak_dbfs"]:.2f}, RMS {rec["raw_rms_dbfs"]:.2f}'
          + (f'; after fx peak {rec["fx_peak_dbfs"]:.2f}, RMS {rec["fx_rms_dbfs"]:.2f}' if setting['fx'] else '')
          + ')')
    lens = f'render {rec["raw_samples"]}'
    if setting['fx']:
        lens += f', fx {rec["fx"]["filter_samples"]} -> {rec["raw_samples"]}'
    if ir is not None:
        lens += f', + IR {len(ir)} - 1'
    print(f'    samples: {lens} = stem {len(x)} ({len(x) / rate:.3f} s)')
    return rec


def pre_chain(end_s, fade, pre_gain, limit_db):
    """The ffmpeg filters before loudnorm: trim, fade-out, gain, peak limiter (same as the README)."""
    lim = 10 ** (limit_db / 20)
    return (f'atrim=end={end_s:.2f},afade=t=out:st={end_s - fade:.2f}:d={fade:g},'
            f'volume={pre_gain:g}dB,alimiter=limit={lim:.3f}:attack=5:release=80:level=false:asc=1')


def last_json_block(text):
    """Return the last JSON object printed in ffmpeg's stderr (loudnorm prints one)."""
    blocks = re.findall(r'\{[^{}]*\}', text)
    if not blocks:
        raise SystemExit('no JSON block found in ffmpeg output')
    return json.loads(blocks[-1])


def parse_ebur128(text):
    """Read I, LRA and true peak from the Summary block of ffmpeg's ebur128 filter (peak=true)."""
    def first_after(marker, pattern):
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


def measure(path, log):
    """Measure a WAV with ffmpeg's ebur128 (peak mode) and return the summary numbers."""
    r = run(['ffmpeg', '-hide_banner', '-nostdin', '-i', path,
             '-af', 'ebur128=peak=true', '-f', 'null', '-'], log)
    return parse_ebur128(r.stderr)


def free_bytes(path):
    """Bytes free (for this user) on the filesystem that holds path."""
    return shutil.disk_usage(path).free


def gb(n):
    """Bytes as a GB string (1 GB = 10^9 bytes)."""
    return f'{n / 1e9:.2f} GB'


def mb(n):
    """Bytes as an MB string (1 MB = 10^6 bytes)."""
    return f'{n / 1e6:.0f} MB'


def disk_check(outdir, ports, seconds, keep_raw, min_free_gb):
    """Refuse to start when the output folder's filesystem cannot hold the render's peak disk use.

    seconds is last note-off + tail. One float WAV is (seconds + 15 s) x 48000 x 2 x 4 bytes; the peak
    is (ports + 2) of them ((ports + 3) with keep_raw), plus the 24-bit master (0.75 of one), plus the
    --min-free reserve. Prints the estimate and returns it as a record for the JSON.
    """
    wav = int(math.ceil((seconds + DISK_ALLOW_S) * RATE * 2 * 4))
    reserve = int(min_free_gb * 1e9)
    count = ports + (3 if keep_raw else 2)
    need = count * wav + int(MASTER_SHARE * wav) + reserve
    free = free_bytes(outdir)
    parts = (f'{count} float WAVs x {mb(wav)} + {mb(MASTER_SHARE * wav)} master + {gb(reserve)} reserve'
             + (', --keep-raw' if keep_raw else ''))
    if free < need:
        raise SystemExit(f'not enough disk space in {outdir}: this render needs about {gb(need)} at its peak '
                         f'({parts}), only {gb(free)} is free; free some space, lower --min-free or use '
                         f'another --out folder' + (' (or drop --keep-raw)' if keep_raw else ''))
    print(f'disk: about {gb(need)} needed at the peak ({parts}), {gb(free)} free in {outdir}')
    return {'float_wav_estimate_bytes': wav, 'reserve_bytes': reserve,
            'checks': [{'folder': outdir, 'free_bytes': free, 'needed_bytes': need}]}


def drop(path, cleanup):
    """Delete an intermediate file that is no longer needed, unless --keep-raw. Records it in cleanup."""
    if cleanup['kept_raw'] or not os.path.isfile(path):
        return
    size = os.path.getsize(path)
    os.remove(path)
    cleanup['deleted'].append(path)
    cleanup['bytes_freed'] += size


def report_kept(made, cleanup):
    """After a failure, say which intermediates are still on disk and where."""
    left = [p for p in made if p not in cleanup['deleted'] and os.path.isfile(p)]
    if left:
        print(f'stopped before the end; the intermediates are kept in {os.path.dirname(left[0])}: '
              + ', '.join(os.path.basename(p) for p in left), file=sys.stderr, flush=True)


def refuse_not_in_core(argv):
    """Stop with a one-line message when argv holds an option of the extended toolkit (NOT_IN_CORE). An option that
    only restates the core default (--engine fluidsynth, --master-bus auto/off) is dropped instead. Returns argv
    without those."""
    out, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a == '--':
            out += argv[i:]
            break
        name, eq, val = a.partition('=')
        if name in NOT_IN_CORE:
            takes_value = name in NOT_IN_CORE_OK
            if takes_value and not eq and i + 1 < len(argv):
                val = argv[i + 1]
            if val in NOT_IN_CORE_OK.get(name, ()):
                i += 1 if eq else 2
                continue
            raise SystemExit(f'render.py: {a if eq else name} ({NOT_IN_CORE[name]}) is not included in the core '
                             f'toolkit')
        out.append(a)
        i += 1
    return out


def main():
    """Read the options and run the master chain; when it stops on an error, say which intermediates are kept."""
    global TARGET_I, TARGET_TP   # --lufs and --true-peak change the final loudnorm target
    ap = argparse.ArgumentParser(description='Master render: FluidSynth, optional per-port stem processing, '
                                             'optional IR reverb, ffmpeg limiter and loudness chain.')
    ap.add_argument('midi', help='MIDI file to render')
    ap.add_argument('--out', required=True, help='output path without extension, e.g. OUTDIR/basename')
    ap.add_argument('--sf2', default=DEFAULT_SF2,
                    help='base SoundFont (default: the GM SoundFont tools/paths.py finds, e.g. FluidR3_GM)')
    ap.add_argument('--gain', type=float, default=0.4, help='FluidSynth gain (default 0.4)')
    ap.add_argument('--reverb', default=DEFAULT_REVERB, help='FluidSynth reverb ROOM,DAMP,WIDTH,LEVEL')
    ap.add_argument('--no-fs-reverb', action='store_true', help='turn FluidSynth reverb off')
    ap.add_argument('--tail', type=float, default=4.0, help='seconds kept after the last note-off (default 4)')
    ap.add_argument('--fade', type=float, default=0.5, help='fade-out length in seconds (default 0.5)')
    ap.add_argument('--pre-gain', type=float, default=-1.5, help='gain before the limiter, dB (default -1.5)')
    ap.add_argument('--limit-db', type=float, default=-3.0, help='limiter ceiling, dBFS (default -3)')
    ap.add_argument('--ir', help='stereo (or mono) impulse response WAV for convolution reverb')
    ap.add_argument('--wet', type=float, default=0.3, help='wet level of the IR convolution (default 0.3)')
    ap.add_argument('--dry', type=float, default=1.0, help='dry level of the IR convolution (default 1.0)')
    ap.add_argument('--color', default='0x4fc3f7', help='waveform colour (default 0x4fc3f7)')
    ap.add_argument('--extra-sf2', action='append', default=[], metavar='PATH:BANKOFS',
                    help='extra SoundFont loaded at a bank offset, e.g. TimGM6mb.sf2:100 (repeatable)')
    ap.add_argument('--polyphony', type=int, metavar='N',
                    help=f'FluidSynth voice limit (synth.polyphony); default: not passed, so FluidSynth '
                         f'uses its own {FS_DEFAULT_POLYPHONY}')
    ap.add_argument('--stem', action='append', default=[], metavar='PORT:KEY=VALUE[,KEY=VALUE...]',
                    help='per-port settings, applied to that port\'s render before the ports are summed: '
                         'gain=DB (static gain, default 0), wet=W,dry=D (that port\'s IR mix, needs --ir; '
                         'default the global --wet/--dry). e.g. --stem 1:gain=-2,wet=0.1,dry=1.0 '
                         '(repeatable; fx is not allowed here, use --stem-fx)')
    ap.add_argument('--stem-fx', action='append', default=[], metavar='PORT=CHAIN',
                    help='ffmpeg audio filter chain run on that port\'s float render before its gain and IR '
                         'mix; quote it, it holds commas and colons, e.g. '
                         '--stem-fx 1="highpass=f=80,asoftclip=type=tanh". It must keep the sample rate; '
                         'a change in length is padded or trimmed back (repeatable)')
    ap.add_argument('--keep-raw', action='store_true',
                    help='keep every intermediate (raw_port<N>.wav, raw.wav, raw_ir.wav, fx/stem files, per-port '
                         'MIDIs); by default each is deleted as soon as it is no longer needed')
    ap.add_argument('--min-free', type=float, default=1.0, metavar='GB',
                    help='GB to leave free on the output folder\'s filesystem; the run refuses to start when the '
                         'estimated peak would not leave it (default 1.0)')
    ap.add_argument('--lufs', type=float, default=TARGET_I, metavar='LUFS',
                    help='integrated loudness target for the final loudnorm, LUFS (default -14)')
    ap.add_argument('--true-peak', type=float, default=TARGET_TP, metavar='DBTP',
                    help='true-peak ceiling for the final loudnorm (default -1)')
    args = ap.parse_args(refuse_not_in_core(sys.argv[1:]))
    args.sf2 = paths.soundfont_or_exit(args.sf2)
    TARGET_I = args.lufs
    TARGET_TP = args.true_peak
    made = []   # intermediate files written so far
    cleanup = {'kept_raw': args.keep_raw, 'deleted': [], 'bytes_freed': 0}
    try:
        render_chain(args, made, cleanup)
    except BaseException:
        report_kept(made, cleanup)
        raise


def render_chain(args, made, cleanup):
    """Run the whole master chain and write the WAV, MP3, PNG and JSON record.

    Intermediates are added to made as they are written and deleted with drop() (which records them
    in cleanup) once they are no longer needed.
    """
    stems = parse_stems(args.stem, args.stem_fx, bool(args.ir))
    stem_mode = bool(args.stem or args.stem_fx)

    outdir = os.path.dirname(os.path.abspath(args.out))
    base = os.path.basename(args.out)
    os.makedirs(outdir, exist_ok=True)
    wav_path = os.path.join(outdir, base + '.wav')
    mp3_path = os.path.join(outdir, base + '.mp3')
    png_path = os.path.join(outdir, base + '_waveform.png')
    json_path = os.path.join(outdir, base + '_render.json')
    raw_path = os.path.join(outdir, 'raw.wav')
    raw_ir_path = os.path.join(outdir, 'raw_ir.wav')

    log = {'params': dict(vars(args)), 'commands': [], 'status': 'running'}
    mid = midifile.parse(args.midi)
    last_s = mid.last_note_off_s
    end_s = round(last_s + args.tail, 2)
    fade_start = round(end_s - args.fade, 2)
    log.update(last_note_off_s=last_s, trim_end_s=end_s, fade_start_s=fade_start)
    print(f'last note-off {last_s:.3f} s, trim end {end_s:.2f} s')
    groups = port_groups(mid)
    if stem_mode:
        if not groups:
            groups = {0: []}   # every note is in track 0
        missing = [p for p in stems if p not in groups]
        if missing:
            raise SystemExit(f'--stem/--stem-fx name port {", ".join(map(str, missing))}, but the MIDI only '
                             f'uses port {", ".join(map(str, groups))}')
    # Room for the peak disk use, checked before anything is written.
    cleanup['disk_check'] = disk_check(outdir, max(1, len(groups)), last_s + args.tail, args.keep_raw,
                                       args.min_free)

    # (a) FluidSynth. Extra SoundFonts go in a command file run with -f before the render.
    fs = ['fluidsynth', '-ni', '-q', '-g', f'{args.gain:g}', '-r', str(RATE)]
    if args.no_fs_reverb:
        fs += ['-o', 'synth.reverb.active=0']
    else:
        room, damp, width, level = args.reverb.split(',')
        fs += ['-o', 'synth.reverb.active=1', '-o', f'synth.reverb.room-size={room}',
               '-o', f'synth.reverb.damp={damp}', '-o', f'synth.reverb.width={width}',
               '-o', f'synth.reverb.level={level}']
    fs += ['-o', 'synth.chorus.active=0', '-o', 'audio.file.format=float']
    if args.polyphony is not None:
        fs += ['-o', f'synth.polyphony={args.polyphony}']
    if args.extra_sf2:
        cmd_file = os.path.join(outdir, base + '_extra_sf2.cmd')
        with open(cmd_file, 'w') as f:
            for item in args.extra_sf2:
                path, _, offset = item.rpartition(':')
                if not path or not offset.isdigit():
                    raise SystemExit(f'--extra-sf2 needs PATH:BANKOFS, got {item!r}')
                f.write(f'load {path} 0 {offset}\n')
        made.append(cmd_file)
        fs += ['-f', cmd_file]
        log['extra_sf2_command_file'] = cmd_file
    polyphony = args.polyphony if args.polyphony is not None else FS_DEFAULT_POLYPHONY
    if len(groups) <= 1 and not stem_mode:
        log['voices'] = voice_check('voices', max_held_notes(mid.notes), polyphony)
        made.append(raw_path)
        r = run(fs + ['-F', raw_path, args.sf2, args.midi], log)
        for line in r.stderr.splitlines():
            if line.strip():
                print('  fluidsynth: ' + line)
                log.setdefault('fluidsynth_messages', []).append(line)
    else:
        # FluidSynth ignores the port event: render each port on its own synth, then sum.
        # With stems, each port render is processed on its own first (one port: the whole MIDI).
        if len(groups) > 1:
            print(f'tracks use {len(groups)} MIDI ports; FluidSynth ignores ports, so rendering each port '
                  f'separately (conductor track 0 + that port\'s tracks) and ' +
                  ('processing each as a stem:' if stem_mode else 'summing:'))
        else:
            print('one MIDI port: rendering the whole MIDI and processing it as a stem:')
        split = {'ports': [], 'summed_output': raw_path}
        port_wavs = []
        for port, idx in groups.items():
            port_wav = os.path.join(outdir, f'raw_port{port}.wav')
            if len(groups) > 1:
                names = ', '.join(f'{i} {mid.tracks[i].name}' for i in idx)
                print(f'  port {port}: {len(idx)} tracks ({names})')
                port_mid = os.path.join(outdir, f'{base}_port{port}.mid')
                made.append(port_mid)
                midifile.write_subset(mid, [0] + idx, port_mid)
                notes = [n for i in idx for n in mid.tracks[i].notes]
            else:
                port_mid = args.midi
                notes = mid.notes
            entry = {'port': port, 'tracks': idx, 'midi': port_mid, 'raw': port_wav,
                     'voices': voice_check(f'port {port} voices', max_held_notes(notes), polyphony)}
            made.append(port_wav)
            r = run(fs + ['-F', port_wav, args.sf2, port_mid], log)
            if port_mid != args.midi:
                drop(port_mid, cleanup)
            for line in r.stderr.splitlines():
                if line.strip():
                    print(f'  fluidsynth (port {port}): ' + line)
                    entry.setdefault('fluidsynth_messages', []).append(line)
            split['ports'].append(entry)
            port_wavs.append(port_wav)
        if stem_mode:
            split['summed_output'] = None
        else:
            made.append(raw_path)
            rate, peaks, sum_peak, lengths = sum_wavs(port_wavs, raw_path)
            for port_wav in port_wavs:
                drop(port_wav, cleanup)
            for entry, peak, n in zip(split['ports'], peaks, lengths):
                entry.update(peak=peak, peak_dbfs=dbfs(peak), samples=n)
                print(f'  raw_port{entry["port"]}.wav: peak {dbfs(peak):.2f} dBFS, {n / rate:.3f} s')
            split.update(peak=sum_peak, peak_dbfs=dbfs(sum_peak), samples=max(lengths))
            print(f'  summed into {raw_path} (float64 sum, float32 file): peak {dbfs(sum_peak):.2f} dBFS, '
                  f'{max(lengths) / rate:.3f} s')
        log['port_split'] = split
    if args.extra_sf2:
        drop(cmd_file, cleanup)
    raw_src = raw_path

    # (b') stems: per port filter chain, gain and IR mix, then the sum (raw_ir.wav, or raw.wav without --ir).
    if stem_mode:
        ir = read_ir(args.ir, RATE) if args.ir else None
        sum_path = raw_ir_path if args.ir else raw_path
        print('processing stems (filter chain -> gain -> ' + ('IR mix' if args.ir else 'no IR') + '):')
        stem_log = {'settings': {}, 'ports': [], 'ir': args.ir, 'summed_output': sum_path}
        for port, port_wav in zip(groups, port_wavs):
            given = stems.get(port, {})
            setting = {'gain_db': given.get('gain', 0.0), 'fx': given.get('fx'),
                       'wet': given.get('wet', args.wet) if args.ir else None,
                       'dry': given.get('dry', args.dry) if args.ir else None,
                       'given': given}
            stem_log['settings'][str(port)] = setting
            if setting['fx']:
                made.append(os.path.join(outdir, f'fx_port{port}.wav'))
            made.append(os.path.join(outdir, f'stem_port{port}.wav'))
            stem_log['ports'].append(process_stem(port, port_wav, setting, ir, outdir, log))
            drop(port_wav, cleanup)
        stem_paths = [e['stem'] for e in stem_log['ports']]
        made.append(sum_path)
        rate, _, sum_peak, lengths = sum_wavs(stem_paths, sum_path)
        for e in stem_log['ports']:
            if 'fx' in e:
                drop(e['fx']['output'], cleanup)
            drop(e['stem'], cleanup)
        _, sum_x = read_float(sum_path)
        _, sum_rms = peak_rms(sum_x)
        stem_log.update(peak=sum_peak, peak_dbfs=dbfs(sum_peak), rms_dbfs=dbfs(sum_rms), samples=max(lengths))
        print(f'  summed {len(stem_paths)} stems into {sum_path} (float64 sum, float32 file): peak '
              f'{dbfs(sum_peak):.2f} dBFS, RMS {dbfs(sum_rms):.2f} dBFS, {max(lengths)} samples '
              f'({max(lengths) / rate:.3f} s)')
        log['stems'] = stem_log
        raw_src = sum_path
        if args.ir:
            log['ir_stage'] = {'ir': args.ir, 'per_port': True, 'output': raw_ir_path}

    # (b) optional convolution reverb (with stems it was done per port above).
    if args.ir and not stem_mode:
        print(f'convolving with {args.ir} (dry {args.dry:g}, wet {args.wet:g})')
        made.append(raw_ir_path)
        convolve_ir(raw_path, args.ir, raw_ir_path, args.dry, args.wet)
        drop(raw_path, cleanup)
        raw_src = raw_ir_path
        log['ir_stage'] = {'ir': args.ir, 'dry': args.dry, 'wet': args.wet, 'output': raw_ir_path}

    # (c) trim, fade, gain and limiter, then (d) two-pass loudnorm in linear mode.
    pre = pre_chain(end_s, args.fade, args.pre_gain, args.limit_db)
    log['pre_chain'] = pre
    p1 = run(['ffmpeg', '-hide_banner', '-nostdin', '-i', raw_src,
              '-af', f'{pre},loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json',
              '-f', 'null', '-'], log)
    j1 = last_json_block(p1.stderr)
    log['loudnorm_pass1'] = j1
    print(f"pass 1: {j1['input_i']} LUFS, {j1['input_tp']} dBTP, LRA {j1['input_lra']}, thresh {j1['input_thresh']}")
    lra = j1['input_lra']
    if float(lra) == 0:
        lra = '0.01'   # loudnorm reads measured_LRA=0 as "not measured" and then refuses linear mode
        log['measured_lra_zero'] = True
    loud2 = (f'loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}'
             f":measured_I={j1['input_i']}:measured_TP={j1['input_tp']}:measured_LRA={lra}"
             f":measured_thresh={j1['input_thresh']}:offset=0:linear=true:print_format=json")
    p2 = run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', raw_src,
               '-af', f'{pre},{loud2}', '-ar', str(RATE), '-c:a', 'pcm_s24le', wav_path], log)
    j2 = last_json_block(p2.stderr)
    log['loudnorm_pass2'] = j2
    print(f"pass 2: normalization {j2['normalization_type']}, output {j2['output_i']} LUFS, "
          f"{j2['output_tp']} dBTP, LRA {j2['output_lra']}")
    if j2['normalization_type'] != 'linear':
        excess = float(j1['input_tp']) + (TARGET_I - float(j1['input_i'])) - TARGET_TP
        msg = (f'loudnorm fell back to dynamic mode, so the result is not linear. Linear gain would put the '
               f'true peak {excess:.2f} dB above {TARGET_TP:g} dBTP (measured TP {j1["input_tp"]}, measured I '
               f'{j1["input_i"]}, measured LRA {j1["input_lra"]}); lower --pre-gain or --limit-db, or raise the '
               f'LRA target with tools/master_lra.py.')
        print(msg)
        log.update(status='failed', failure=msg)
        log['cleanup'] = cleanup
        with open(json_path, 'w') as f:
            json.dump(log, f, indent=2)
        raise SystemExit(2)
    drop(raw_src, cleanup)

    # (e) MP3 and waveform.
    run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', wav_path,
         '-c:a', 'libmp3lame', '-b:a', '320k', mp3_path], log)
    run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', wav_path,
         '-filter_complex', f'showwavespic=s=1600x400:colors={args.color}',
         '-frames:v', '1', png_path], log)

    # (f) measure the final WAV.
    final = measure(wav_path, log)
    log['final'] = final
    log['outputs'] = {'wav': wav_path, 'mp3': mp3_path, 'waveform': png_path, 'render_json': json_path}
    log['status'] = 'ok'
    print(f"final: {final['integrated_lufs']} LUFS, LRA {final['lra_lu']} LU, "
          f"true peak {final['true_peak_dbtp']} dBTP")
    log['cleanup'] = cleanup
    with open(json_path, 'w') as f:
        json.dump(log, f, indent=2)
    print(f'wrote {wav_path}, {mp3_path}, {png_path}, {json_path}')
    if args.keep_raw:
        print(f'kept every intermediate in {outdir} (--keep-raw)')
    else:
        print(f'deleted {len(cleanup["deleted"])} intermediates, freed {cleanup["bytes_freed"] / 1e6:.1f} MB; '
              f'pass --keep-raw to keep raw_ir.wav for tools/analyze.py --raw')


if __name__ == '__main__':
    main()
