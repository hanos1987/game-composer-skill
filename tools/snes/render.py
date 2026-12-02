#!/usr/bin/env python3
# Render an 8-voice MIDI on the SNES S-DSP model in tools/snes.
#
# What it does: reads the song config and its BRR sample bank, runs driver.py (MIDI -> voice
# schedule) and dsp.py (the S-DSP: voices, mixer, echo), and writes PREFIX_32k.wav (int16 stereo
# at 32000 Hz, the raw DSP output, last note-off + tail_s) and PREFIX_render.json (DSP settings,
# echo buffer size, per-voice stats, clamp counts, max voices, timing). With --stems DIR it also
# writes each voice alone (its dry signal plus its echo) as V1.wav .. V8.wav for mixing.
#
# How to run: python3 tools/snes/render.py MIDI --song SONG.json --out PREFIX [--stems DIR] [--seconds S]

import argparse
import json
import os
import sys
import time
import wave

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/, for paths.py
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import driver  # noqa: E402
import dsp  # noqa: E402


def write_wav16(path, x, rate=dsp.SAMPLE_RATE):
    """Write an (n, 2) int16 array as a 16-bit stereo WAV."""
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.ascontiguousarray(x, dtype='<i2').tobytes())


def load_sources(bank, bank_dir, names):
    """Decode the bank samples a schedule uses into dsp.Source objects (each once)."""
    out = {}
    for name in sorted(names):
        entry = bank[name]
        with open(os.path.join(bank_dir, entry['file']), 'rb') as f:
            data = f.read()
        out[name] = dsp.source_from_brr(name, data, entry.get('loop_block'))
    return out


def echo_params(cfg):
    """dsp.EchoParams from the song's "dsp" block."""
    return dsp.EchoParams(mvol=tuple(cfg['mvol']), evol=tuple(cfg['evol']), efb=int(cfg['efb']),
                          edl=int(cfg['edl']), fir=tuple(cfg['fir']))


def dbfs(x):
    """Peak of an int16 signal in dBFS (-inf when silent)."""
    pk = int(np.abs(x.astype(np.int32)).max()) if len(x) else 0
    return round(20 * np.log10(pk / 32768), 2) if pk else float('-inf')


def main():
    """Render a MIDI on the S-DSP model and write the WAV, report and optional stems."""
    ap = argparse.ArgumentParser(description='Render an 8-voice MIDI on the SNES S-DSP model.')
    ap.add_argument('midi', help='8-voice MIDI (track 0 conductor, tracks 1..8 voices)')
    ap.add_argument('--song', required=True, help='song config (snes_song.json); its bank path is relative to it')
    ap.add_argument('--out', required=True, help='output prefix, e.g. DIR/name -> DIR/name_32k.wav')
    ap.add_argument('--stems', metavar='DIR', help='also write each voice alone (dry + its echo) here')
    ap.add_argument('--seconds', type=float, help='render only this many seconds')
    args = ap.parse_args()
    t_start = time.time()

    # Song, bank and schedule.
    song, bank, bank_dir = driver.load_song(args.song)
    print(f'song {args.song}: {len(song["instruments"])} instruments, bank {len(bank)} samples')
    try:
        sch = driver.build(args.midi, song, bank, seconds=args.seconds)
    except driver.DriverError as e:
        print('driver errors:\n' + str(e))
        raise SystemExit(1)
    rep = sch.report
    print(f'driver: {rep["keyons"]} key-ons, {rep["early_koffs"]} early key-offs, '
          f'{rep["legato_changes"]} legato changes, {rep["vol_writes"]} volume-slide writes, '
          f'max keyed {rep["max_keyed"]}, '
          f'{sch.n_samples} samples ({sch.n_samples / dsp.SAMPLE_RATE:.3f} s)')
    used = {k.source for ks in sch.keyons for k in ks if not k.noise}
    t0 = time.time()
    sources = load_sources(bank, bank_dir, used)
    t_decode = time.time() - t0

    # The S-DSP.
    cfg = song['dsp']
    ep = echo_params(cfg)
    t0 = time.time()
    res = dsp.render(sch.keyons, sch.n_samples, sources, ep, sch.noise_changes, stems=bool(args.stems))
    t_dsp = time.time() - t0
    out = res['out']
    print(f'dsp: {t_dsp:.1f} s for {sch.n_samples / dsp.SAMPLE_RATE:.1f} s of audio; peak {dbfs(out)} dBFS; '
          f'clamps {res["clamps_total"]} {res["clamps"]}; max sounding {res["max_sounding"]}')
    if res['max_sounding'] > dsp.VOICES:
        raise SystemExit(f'{res["max_sounding"]} voices sounding at once')

    # Outputs.
    outdir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(outdir, exist_ok=True)
    wav_path = args.out + '_32k.wav'
    json_path = args.out + '_render.json'
    write_wav16(wav_path, out)
    stem_files = []
    if args.stems:
        os.makedirs(args.stems, exist_ok=True)
        for v, st in enumerate(res['stems']):
            if not sch.keyons[v]:
                continue
            p = os.path.join(args.stems, f'V{v + 1}.wav')
            write_wav16(p, st)
            stem_files.append({'voice': f'V{v + 1}', 'path': p, 'peak_dbfs': dbfs(st)})
        print(f'stems: {len(stem_files)} files in {args.stems}')

    voices = []
    for v in range(dsp.VOICES):
        d = next((s for s in rep['voices'] if s['voice'] == f'V{v + 1}'), {'voice': f'V{v + 1}', 'notes': 0})
        voices.append({**d, **res['voices'][v]})
    log = {
        'midi': args.midi, 'song': args.song, 'bank_dir': bank_dir,
        'sample_rate': dsp.SAMPLE_RATE,
        'dsp': {**cfg, 'echo_delay_samples': dsp.echo_delay(ep.edl),
                'echo_delay_ms': round(dsp.echo_delay(ep.edl) / dsp.SAMPLE_RATE * 1000, 3),
                'echo_buffer_bytes': dsp.echo_buffer_bytes(ep.edl),
                'echo_buffer_addr': f'0x{cfg.get("esa_page", 0) * 256:04X}'},
        'driver': {**song['driver'], **{k: rep[k] for k in ('keyons', 'early_koffs', 'legato_changes',
                                                           'vol_writes', 'max_keyed', 'max_scheduled', 'last_note_off_s')}},
        'samples_used': sorted(used),
        'noise_rate_writes': len(sch.noise_changes),
        'voices': voices,
        'clamps': res['clamps'], 'clamps_total': res['clamps_total'],
        'max_sounding': res['max_sounding'],
        'peak_dbfs': dbfs(out),
        'n_samples': sch.n_samples, 'duration_s': round(sch.n_samples / dsp.SAMPLE_RATE, 4),
        'timing_s': {'decode': round(t_decode, 2), 'dsp': round(t_dsp, 2), 'total': round(time.time() - t_start, 2)},
        'outputs': {'wav': wav_path, 'stems': stem_files},
    }
    with open(json_path, 'w') as f:
        json.dump(log, f, indent=2)
    print(f'wrote {wav_path}, {json_path} (total {time.time() - t_start:.1f} s)')


if __name__ == '__main__':
    main()
