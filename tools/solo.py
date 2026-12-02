#!/usr/bin/env python3
# Per-track solo check for a MIDI file: renders each track on its own with the master settings.
#
# What it does: for every track that has notes, writes a MIDI made of the conductor (track 0)
# plus that track (the chunk bytes are copied unchanged), renders it with FluidSynth to a float
# WAV (in parallel), and reports per track: name, MIDI port, channels, bank:program, note count,
# most notes held at once, pitch range,
# active time range, peak, RMS over active 50 ms frames, spectral centroid of the active audio,
# share of energy below 80 Hz, share of the summed energy of all solos, and flags.
# Flags: SILENT (peak below -60 dBFS), HOT (peak above -1 dBFS), WARN (FluidSynth printed a
# warning; the text is printed under the table), VOICES (held notes x 2 stereo samples pass 80%
# of the polyphony, so FluidSynth may steal voices). Each solo is its own synth, so tracks on
# port 1 (which FluidSynth cannot tell from port 0) render correctly here.
# Disk use: each solo WAV is measured as soon as its render finishes and deleted straight away, so
# only the measurements stay in memory (--keep DIR keeps every MIDI and WAV instead). The WAVs go in
# a temporary folder inside /dev/shm (Linux's RAM folder) when it is writable and has room, otherwise inside the
# work folder (tools/paths.py: MUSIC_TOOLKIT_WORK, else the OS temp folder), or inside --tmpdir DIR; the folder used
# is printed. One WAV is estimated at
# (last note-off + 15 s) x 48000 x 2 channels x 4 bytes. The renders at a time are cut to what fits
# while --min-free GB stays free, free space is checked again before each further render starts
# (waiting for running renders when it is short), and the run stops with an error rather than fill
# the disk. The temporary folder is removed on every exit, errors and Ctrl+C included.
#
# How to run: python3 tools/solo.py MIDI [--sf2 PATH] [--gain 0.4] [--reverb ROOM,DAMP,WIDTH,LEVEL]
#             [--keep DIR] [--jobs 12] [--extra-sf2 PATH:BANKOFS] [--polyphony N]
#             [--tmpdir DIR] [--min-free 1.0]

import argparse
import concurrent.futures
import math
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
paths.use_venv()   # re-run under the toolkit venv when this python lacks numpy/scipy

import numpy as np
from scipy.io import wavfile

import midifile  # noqa: E402

warnings.filterwarnings('ignore', message='Chunk')

DEFAULT_SF2 = paths.soundfont()   # the GM SoundFont tools/paths.py finds (None when there is none)
DEFAULT_REVERB = '0.85,0.3,1.0,0.7'
RATE = 48000
FRAME_S = 0.05        # active-frame length for RMS and activity
ACTIVE_DB = -70.0     # frames quieter than this are not active
SILENT_DB = -60.0
HOT_DB = -1.0
FS_DEFAULT_POLYPHONY = 256   # FluidSynth's synth.polyphony when -o synth.polyphony is not passed
VOICE_WARN_SHARE = 0.8       # VOICES flag when held notes x 2 pass this share of the polyphony
WARN_RE = re.compile(r'warning|error|panic|no preset|not found|substituted', re.IGNORECASE)
SHM_DIR = '/dev/shm'         # RAM-backed folder tried first for the temporary WAVs
TAIL_ALLOW_S = 15.0          # seconds allowed after the last note-off when estimating a WAV's size
WAV_CHANNELS = 2
WAV_SAMPLE_BYTES = 4         # 32-bit float samples

# FluidSynth processes still running, so an early exit can stop them before their folder is removed.
_procs = set()
_procs_lock = threading.Lock()
_stopping = threading.Event()


def db(v):
    """Amplitude to dB (20 log10). Zero gives -inf."""
    return 20 * math.log10(v) if v > 0 else float('-inf')


def fmt_time(t):
    """Seconds to m:ss.cc."""
    m = int(t // 60)
    return f'{m}:{t - 60 * m:05.2f}'


def safe_name(s):
    """File-name-safe version of a track name."""
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_') or 'track'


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


def render_command(wav, mid, sf2, gain, reverb, extra_cmd, polyphony=None):
    """The FluidSynth command for one solo. Same settings as render.py, but warnings are not silenced."""
    cmd = ['fluidsynth', '-ni', '-g', f'{gain:g}', '-r', str(RATE)]
    room, damp, width, level = reverb.split(',')
    cmd += ['-o', 'synth.reverb.active=1', '-o', f'synth.reverb.room-size={room}',
            '-o', f'synth.reverb.damp={damp}', '-o', f'synth.reverb.width={width}',
            '-o', f'synth.reverb.level={level}', '-o', 'synth.chorus.active=0',
            '-o', 'audio.file.format=float']
    if polyphony is not None:
        cmd += ['-o', f'synth.polyphony={polyphony}']
    if extra_cmd:
        cmd += ['-f', extra_cmd]
    return cmd + ['-F', wav, sf2, mid]


def render_one(job):
    """Render one solo MIDI. Returns the WAV path, the exit code and the warning lines FluidSynth printed.

    The process is listed in _procs while it runs so stop_renders() can end it; once stopping has
    begun no new render starts (exit code -1).
    """
    cmd = render_command(job['wav'], job['mid'], job['sf2'], job['gain'], job['reverb'], job['extra_cmd'],
                         job['polyphony'])
    out = {'index': job['index'], 'wav': job['wav'], 'returncode': -1, 'warnings': [],
           'command': shlex.join(cmd)}
    with _procs_lock:
        if _stopping.is_set():
            return out
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace')
        _procs.add(p)
    try:
        _, err = p.communicate()
    finally:
        with _procs_lock:
            _procs.discard(p)
    out['returncode'] = p.returncode
    out['warnings'] = [line.strip() for line in err.splitlines() if WARN_RE.search(line)]
    return out


def stop_renders():
    """Stop any FluidSynth still running and keep new ones from starting. Safe to call more than once."""
    with _procs_lock:
        _stopping.set()
        procs = list(_procs)
    for p in procs:
        if p.poll() is None:
            p.terminate()
    for p in procs:
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()


def exit_on_sigterm(signum, frame):
    """Turn SIGTERM into a normal exit so the clean-up in main() still runs."""
    raise SystemExit(128 + signum)


def free_bytes(path):
    """Bytes free (for this user) on the filesystem that holds path."""
    return shutil.disk_usage(path).free


def wav_size_estimate(last_note_off_s):
    """Estimated bytes of one solo WAV: (last note-off + 15 s) x 48000 x 2 channels x 4 bytes."""
    return int(math.ceil((last_note_off_s + TAIL_ALLOW_S) * RATE * WAV_CHANNELS * WAV_SAMPLE_BYTES))


def file_size(path):
    """Size of a file in bytes, 0 when it does not exist (yet)."""
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def gb(n):
    """Bytes as a GB string (1 GB = 10^9 bytes)."""
    return f'{n / 1e9:.2f} GB'


def mb(n):
    """Bytes as an MB string (1 MB = 10^6 bytes)."""
    return f'{n / 1e6:.0f} MB'


def pick_work_base(requested, need):
    """Choose the folder the temporary solo folder is made in. Returns (folder, why it was chosen).

    --tmpdir wins. Otherwise /dev/shm when it exists, is writable and has need bytes free,
    else the work folder (paths.work_dir(): MUSIC_TOOLKIT_WORK, else the OS temp folder, which follows TMPDIR).
    """
    if requested:
        path = os.path.abspath(requested)
        os.makedirs(path, exist_ok=True)
        return path, 'from --tmpdir'
    if os.path.isdir(SHM_DIR) and os.access(SHM_DIR, os.W_OK | os.X_OK):
        free = free_bytes(SHM_DIR)
        if free >= need:
            return SHM_DIR, f'{gb(free)} free, the renders at a time need {gb(need)} with the reserve'
        why = f'{SHM_DIR} has {gb(free)} free but the renders at a time need {gb(need)} with the reserve'
    else:
        why = f'{SHM_DIR} is missing or not writable'
    return paths.work_dir(), f'work folder; {why}'


def read_float(path):
    """Read a float WAV as (samples, channels) float64."""
    rate, x = wavfile.read(path)
    if x.ndim == 1:
        x = x[:, None]
    return rate, x.astype(np.float64)


def analyse(x, rate, notes):
    """Measurements for one solo render. x is (samples, channels); notes are the track's Note objects."""
    mono = x.mean(axis=1)
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    total_energy = float(np.sum(x ** 2))
    # 50 ms frames: a frame is active when its RMS is above -70 dBFS.
    fl = int(round(FRAME_S * rate))
    nframes = len(mono) // fl
    frames = x[:nframes * fl].reshape(nframes, fl, x.shape[1])
    frame_ms = np.mean(frames ** 2, axis=(1, 2))
    frame_db = np.array([db(math.sqrt(v)) for v in frame_ms])
    active = frame_db > ACTIVE_DB
    out = {'peak_dbfs': db(peak), 'energy': total_energy, 'active_frames': int(active.sum())}
    if active.any():
        out['rms_active_dbfs'] = db(math.sqrt(float(np.mean(frame_ms[active]))))
        act_mono = mono[:nframes * fl].reshape(nframes, fl)[active].ravel()
        win = np.hanning(len(act_mono))
        spec = np.abs(np.fft.rfft(act_mono * win)) ** 2
        freqs = np.fft.rfftfreq(len(act_mono), 1.0 / rate)
        tot = float(spec.sum())
        out['centroid_hz'] = float(np.sum(freqs * spec) / tot) if tot > 0 else float('nan')
        out['below_80hz_pct'] = 100.0 * float(spec[freqs < 80].sum()) / tot if tot > 0 else 0.0
    else:
        out['rms_active_dbfs'] = float('-inf')
        out['centroid_hz'] = float('nan')
        out['below_80hz_pct'] = 0.0
    if notes:
        out['active_range_s'] = [min(n.start_s for n in notes), max(n.end_s for n in notes)]
    else:
        out['active_range_s'] = [0.0, 0.0]
    return out


def render_and_measure(jobs, notes, workdir, concurrency, size, reserve, keep):
    """Render the solos at most concurrency at a time, measure each WAV as it finishes, then delete it.

    notes maps track index to its Note objects. Before each further render starts, the free space in
    workdir must hold one more WAV of size bytes plus the reserve, on top of what the running renders
    have still to write; when it does not, it waits for a running render to finish (its WAV is
    deleted after measuring) and checks again, and stops with an error when nothing is running.
    With keep the WAVs stay. Returns {track index: (render result, analyse() measurements)}.
    """
    results = {}
    pending = list(jobs)
    running = {}   # future -> job; a finished render stays here until its WAV is measured
    waiting = False
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=concurrency)
    try:
        while pending or running:
            while pending and len(running) < concurrency:
                still_to_write = sum(max(0, size - file_size(j['wav'])) for j in running.values())
                free = free_bytes(workdir)
                if free - reserve - still_to_write < size:
                    break
                job = pending.pop(0)
                running[pool.submit(render_one, job)] = job
            if not running:
                raise SystemExit(f'disk space ran out in {workdir} with {len(pending)} of {len(jobs)} solos still to '
                                 f'render: {gb(free)} free, one more WAV needs {gb(size + reserve)} '
                                 f'({mb(size)} + {gb(reserve)} reserve)')
            short = bool(pending) and len(running) < concurrency
            if short and not waiting:
                print(f'  waiting for a render to finish: {gb(free)} free is too little to start another',
                      flush=True)
            waiting = short
            # Measure one finished render, then go back to starting renders, so FluidSynth keeps busy.
            done, _ = concurrent.futures.wait(running, return_when=concurrent.futures.FIRST_COMPLETED)
            fut = min(done, key=lambda f: running[f]['index'])
            running.pop(fut)
            res = fut.result()
            print(f'  done track {res["index"]:2d} (exit {res["returncode"]})', flush=True)
            if res['returncode'] != 0:
                raise SystemExit(f'fluidsynth failed for track {res["index"]}: {res["command"]}')
            rate, x = read_float(res['wav'])
            results[res['index']] = (res, analyse(x, rate, notes[res['index']]))
            del x
            if not keep:
                os.remove(res['wav'])
    finally:
        stop_renders()
        pool.shutdown(wait=True, cancel_futures=True)
    return results


def main():
    """Render every track with notes on its own, analyse the WAVs and print the table."""
    ap = argparse.ArgumentParser(description='Render and measure each track of a MIDI file on its own.')
    ap.add_argument('midi', help='MIDI file (track 0 is the conductor)')
    ap.add_argument('--sf2', default=DEFAULT_SF2,
                    help='base SoundFont (default: the GM SoundFont tools/paths.py finds, e.g. FluidR3_GM)')
    ap.add_argument('--gain', type=float, default=0.4, help='FluidSynth gain (default 0.4)')
    ap.add_argument('--reverb', default=DEFAULT_REVERB, help='FluidSynth reverb ROOM,DAMP,WIDTH,LEVEL')
    ap.add_argument('--keep', metavar='DIR', help='keep the solo MIDIs and WAVs in this folder')
    ap.add_argument('--jobs', type=int, default=12, help='renders at the same time (default 12)')
    ap.add_argument('--extra-sf2', action='append', default=[], metavar='PATH:BANKOFS',
                    help='extra SoundFont loaded at a bank offset, e.g. TimGM6mb.sf2:100 (repeatable)')
    ap.add_argument('--polyphony', type=int, metavar='N',
                    help=f'FluidSynth voice limit (synth.polyphony); default: not passed, so FluidSynth '
                         f'uses its own {FS_DEFAULT_POLYPHONY}')
    ap.add_argument('--tmpdir', metavar='DIR',
                    help=f'make the temporary folder for the solo WAVs in DIR (default: {SHM_DIR} when it is '
                         f'writable and has room, else the work folder: MUSIC_TOOLKIT_WORK, else the OS temp '
                         f'folder); not used with --keep')
    ap.add_argument('--min-free', type=float, default=1.0, metavar='GB',
                    help='GB to leave free on the WAV folder\'s filesystem (default 1.0)')
    args = ap.parse_args()
    args.sf2 = paths.soundfont_or_exit(args.sf2)

    mid = midifile.parse(args.midi)
    tracks = [t for t in mid.tracks if t.has_notes]
    if not tracks:
        raise SystemExit('no track has notes')
    polyphony = args.polyphony if args.polyphony is not None else FS_DEFAULT_POLYPHONY

    # Disk room: one solo WAV is estimated from the last note-off; --min-free stays free throughout.
    size = wav_size_estimate(mid.last_note_off_s)
    reserve = int(args.min_free * 1e9)
    jobs_wanted = min(max(1, args.jobs), len(tracks))
    keep = os.path.abspath(args.keep) if args.keep else None
    signal.signal(signal.SIGTERM, exit_on_sigterm)
    if keep:
        # Every WAV stays, so all of them must fit up front.
        os.makedirs(keep, exist_ok=True)
        workdir = keep
        free = free_bytes(keep)
        need = len(tracks) * size + reserve
        if free < need:
            raise SystemExit(f'not enough disk space to keep every solo WAV in {keep}: needs {gb(need)} '
                             f'({len(tracks)} WAVs x {mb(size)} + {gb(reserve)} reserve), {gb(free)} free')
        print(f'WAV folder: {keep} (--keep, every WAV stays; {gb(free)} free, needs {gb(need)})')
        if args.tmpdir:
            print('  --tmpdir is not used with --keep')
    else:
        base_dir, why = pick_work_base(args.tmpdir, jobs_wanted * size + reserve)
        workdir = tempfile.mkdtemp(prefix='solo_', dir=base_dir)
        print(f'WAV folder: {workdir} ({why})')

    try:
        free = free_bytes(workdir)
        concurrency = min(jobs_wanted, (free - reserve) // size)
        if concurrency < 1:
            raise SystemExit(f'not enough disk space in {workdir} for even one solo WAV: needs '
                             f'{gb(size + reserve)} ({mb(size)} WAV + {gb(reserve)} reserve), {gb(free)} free; '
                             f'free some space, lower --min-free or pass --tmpdir')

        extra_cmd = None
        if args.extra_sf2:
            extra_cmd = os.path.join(workdir, 'extra_sf2.cmd')
            with open(extra_cmd, 'w') as f:
                for item in args.extra_sf2:
                    path, _, offset = item.rpartition(':')
                    if not path or not offset.isdigit():
                        raise SystemExit(f'--extra-sf2 needs PATH:BANKOFS, got {item!r}')
                    f.write(f'load {path} 0 {offset}\n')

        # One MIDI per track with notes: conductor (track 0) + that track, chunk bytes unchanged.
        jobs = []
        for t in tracks:
            base = f'solo_{t.index:02d}_{safe_name(t.name)}'
            keep_idx = [0] if t.index == 0 else [0, t.index]
            mid_path = os.path.join(workdir, base + '.mid')
            midifile.write_subset(mid, keep_idx, mid_path)
            jobs.append({'index': t.index, 'mid': mid_path, 'wav': os.path.join(workdir, base + '.wav'),
                         'sf2': args.sf2, 'gain': args.gain, 'reverb': args.reverb, 'extra_cmd': extra_cmd,
                         'polyphony': args.polyphony})
        cut = f' (--jobs {args.jobs}, cut to fit the disk)' if concurrency < jobs_wanted else ''
        print(f'rendering {len(jobs)} solo tracks, {concurrency} at a time{cut}; about {mb(size)} per WAV, '
              f'{gb(reserve)} kept free ...', flush=True)
        notes = {t.index: t.notes for t in tracks}
        results = render_and_measure(jobs, notes, workdir, concurrency, size, reserve, keep)
    finally:
        stop_renders()
        if not keep:
            shutil.rmtree(workdir, ignore_errors=True)

    # Table rows, in track order.
    rows = []
    for t in tracks:
        res, m = results[t.index]
        pitches = [n.pitch for n in t.notes]
        progs = []
        for _, _, bank, prog in t.programs:
            pair = f'{bank}:{prog}'
            if pair not in progs:
                progs.append(pair)
        held = max_held_notes(t.notes)
        flags = []
        if m['peak_dbfs'] < SILENT_DB:
            flags.append('SILENT')
        if m['peak_dbfs'] > HOT_DB:
            flags.append('HOT')
        if res['warnings']:
            flags.append('WARN')
        if held * 2 > VOICE_WARN_SHARE * polyphony:
            flags.append('VOICES')
        rows.append({'index': t.index, 'name': t.name, 'port': t.ports[0] if t.ports else 0,
                     'channels': t.channels, 'programs': progs, 'notes': len(t.notes), 'held': held,
                     'pitch_low': midifile.note_name(min(pitches)), 'pitch_high': midifile.note_name(max(pitches)),
                     'active_range_s': m['active_range_s'], 'peak_dbfs': m['peak_dbfs'],
                     'rms_active_dbfs': m['rms_active_dbfs'], 'centroid_hz': m['centroid_hz'],
                     'below_80hz_pct': m['below_80hz_pct'], 'energy': m['energy'],
                     'flags': flags, 'warnings': res['warnings'], 'wav': res['wav'] if keep else None})
    total = sum(r['energy'] for r in rows)
    for r in rows:
        r['share_pct'] = 100.0 * r['energy'] / total if total > 0 else 0.0

    # Table.
    print()
    top = max(rows, key=lambda r: r['held'])
    poly_src = 'from --polyphony' if args.polyphony is not None else 'FluidSynth default'
    print(f'Polyphony {polyphony} ({poly_src}); most notes held at once in one solo: {top["held"]} '
          f'(x2 stereo = {top["held"] * 2} voices), track {top["index"]} {top["name"]}')
    if any('VOICES' in r['flags'] for r in rows):
        print(f'WARNING: some solos hold more than {VOICE_WARN_SHARE:.0%} of the polyphony (flag VOICES); '
              f'FluidSynth may steal voices, try a higher --polyphony')
    print()
    head = (f'{"Track":<22} {"port":>4} {"ch":<7} {"bank:prog":<12} {"notes":>5} {"held":>4} {"pitch range":<13} '
            f'{"active":<17} {"peak":>7} {"RMS":>7} {"centroid":>9} {"<80Hz":>6} {"share":>6}  flags')
    print(head)
    print('-' * len(head))
    for r in rows:
        chs = ','.join(str(c) for c in r['channels']) or '-'
        progs = ' '.join(r['programs'][:3]) + (' ...' if len(r['programs']) > 3 else '') or '-'
        pr = f'{r["pitch_low"]}-{r["pitch_high"]}'
        a0, a1 = r['active_range_s']
        act = f'{fmt_time(a0)}-{fmt_time(a1)}'
        cen = f'{r["centroid_hz"]:.0f} Hz' if not math.isnan(r['centroid_hz']) else '-'
        print(f'{r["name"][:22]:<22} {r["port"]:>4} {chs:<7} {progs[:12]:<12} {r["notes"]:>5} {r["held"]:>4} '
              f'{pr:<13} {act:<17} '
              f'{r["peak_dbfs"]:7.2f} {r["rms_active_dbfs"]:7.2f} {cen:>9} {r["below_80hz_pct"]:5.1f}% '
              f'{r["share_pct"]:5.1f}%  {" ".join(r["flags"])}')
    print()
    print(f'Summed energy of all solos: {total:.1f} (sum of squares)')
    warned = [r for r in rows if r['warnings']]
    if warned:
        print('\nFluidSynth warnings')
        for r in warned:
            print(f'  track {r["index"]} {r["name"]}:')
            for w in sorted(set(r['warnings'])):
                print(f'    {w}')
    if keep:
        print(f'\nkept solo MIDIs and WAVs in {keep}')


if __name__ == '__main__':
    main()
