#!/usr/bin/env python3
# Master render with a raised loudnorm LRA target: the tools/render.py chain for cues with a very wide dynamic range.
#
# What it does: takes --lra VALUE (and optionally --render PATH) off the command line, imports
# render.py (by default the one next to this file, or PATH), sets its TARGET_LRA to VALUE, and runs
# render.main() with every other argument passed through unchanged. After the render it adds
# lra_target and wrapper to the params in OUTDIR/basename_render.json (skipped when render.py wrote
# no JSON this run). Exits with render.py's exit status.
#
# How to run (from the toolkit root):
#             python3 tools/master_lra.py --lra 30 [--render PATH/render.py]
#             MIDI --out OUTDIR/basename [every other tools/render.py option]
#
# Why it exists: render.py fixes TARGET_LRA at 20 LU. ffmpeg's loudnorm stays in linear mode
# only when the target LRA is at least the measured LRA, and a cue with a deliberate pp-to-fff
# arc can measure 24 LU or more, so with 20 loudnorm falls back to dynamic mode and render.py
# stops with status 2. In linear mode loudnorm applies one static gain and the LRA target has
# no effect on the audio, so raising it only prevents the fallback. render.py stays untouched.

import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RENDER = os.path.join(HERE, 'render.py')
DEFAULT_LRA = 20.0
LRA_MIN, LRA_MAX = 1.0, 50.0   # the range ffmpeg's loudnorm accepts for LRA
WRAPPER_NAME = 'tools/master_lra.py'


def split_args(argv):
    """Take --lra and --render off argv. Returns (lra, render_path, remaining args for render.py)."""
    ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    ap.add_argument('--lra', type=float, default=DEFAULT_LRA)
    ap.add_argument('--render', default=DEFAULT_RENDER)
    ours, rest = ap.parse_known_args(argv)
    if not LRA_MIN <= ours.lra <= LRA_MAX:
        sys.exit(f'master_lra.py: error: --lra {ours.lra:g} is outside {LRA_MIN:g}..{LRA_MAX:g}, '
                 f'the range loudnorm accepts')
    path = os.path.abspath(ours.render)
    if not os.path.isfile(path):
        sys.exit(f'master_lra.py: error: --render {path} is not a file')
    # A whole number goes in as an int so the loudnorm filter reads LRA=30, not LRA=30.0.
    lra = int(ours.lra) if ours.lra.is_integer() else ours.lra
    return lra, path, rest


def load_render(path):
    """Import render.py from path as module 'render', with its directory first on sys.path."""
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location('render', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules['render'] = module
    spec.loader.exec_module(module)
    return module


def render_json_path(rest):
    """Work out OUTDIR/basename_render.json from the --out argument, or None when there is none."""
    ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    ap.add_argument('--out')
    out = ap.parse_known_args(rest)[0].out
    if not out:
        return None
    return os.path.join(os.path.dirname(os.path.abspath(out)), os.path.basename(out) + '_render.json')


def stamp_json(path, lra, started):
    """Add lra_target and wrapper to the render JSON's params, if render.py wrote it during this run."""
    if not path or not os.path.isfile(path) or os.path.getmtime(path) < started:
        print(f'no render JSON written this run, so {path} is left alone')
        return
    with open(path) as f:
        log = json.load(f)
    log.setdefault('params', {})
    log['params']['lra_target'] = lra
    log['params']['wrapper'] = WRAPPER_NAME
    with open(path, 'w') as f:
        json.dump(log, f, indent=2)
    print(f'added lra_target {lra:g} to {path}')


def main(argv=None):
    """Load render.py, raise its LRA target, run it, record the target in its JSON, return its status."""
    lra, path, rest = split_args(sys.argv[1:] if argv is None else argv)
    render = load_render(path)
    render.TARGET_LRA = lra
    print(f'master_lra.py: using {path} with loudnorm LRA target {lra:g} LU', flush=True)
    json_path = render_json_path(rest)
    # Some filesystems keep whole-second mtimes, so allow one second of slack.
    started = time.time() - 1
    sys.argv = [path] + rest
    status = 0
    try:
        render.main()
    except SystemExit as e:
        status = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if not isinstance(e.code, (int, type(None))):
            print(e.code, file=sys.stderr)
    stamp_json(json_path, lra, started)
    return status


if __name__ == '__main__':
    sys.exit(main())
