#!/usr/bin/env python3
# Shared helpers for the ear tools (tools/ear/): where the models live, decoding audio, cutting windows.
#
# What it does: finds the model folder (tools/paths.py: EAR_MODELS, default models/ in the toolkit root), decodes any
# audio file ffmpeg can read into a mono float32 numpy array at the rate a model wants, cuts a track into
# fixed windows (30 s for the reports), finds the loudest window (the critic listens there by default),
# and caps torch's CPU threads so an ear check never takes the whole machine.
#
# ensure_venv() re-runs a script under the ear venv (paths.python('ear'): MUSIC_TOOLKIT_EAR_PYTHON or EAR_PY, else
# ROOT/.venv-ear when it exists, else ROOT/.venv) when the running python lacks torch or transformers, so
# `python3 tools/ear/<tool>.py` works.
#
# How to run: imported by style.py, tagger.py, critic.py and listen.py (same folder).

import logging
import os
import subprocess
import sys
import warnings

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/, for paths.py
import paths  # noqa: E402

import numpy as np  # noqa: E402

EAR_PY = paths.python("ear")
EAR_MODULES = ("numpy", "torch", "transformers", "laion_clap")   # what the ears need from their python

MODELS = paths.ear_models_dir()
HF_DIR = os.path.join(MODELS, "hf")
GGUF_DIR = os.path.join(MODELS, "gguf")
CPU_THREADS = int(os.environ.get("EAR_THREADS", "8"))


def model_path(*parts):
    """Absolute path of a downloaded model; raises with a plain message when it is missing."""
    p = os.path.join(MODELS, *parts)
    if not os.path.exists(p):
        raise FileNotFoundError(f"model not found: {p} (see tools/ear/README.md, 'Models')")
    return p


def ensure_venv():
    """Re-run the calling script under the ear venv's Python (it has torch, laion_clap and transformers 4.57) unless
    the running python already has what the ears need."""
    if paths.has_modules(*EAR_MODULES):
        return
    if not os.path.exists(EAR_PY) or paths.same_python(EAR_PY):
        raise SystemExit(f"the ear tools need {', '.join(EAR_MODULES)}: install requirements-ear.txt "
                         f"into {EAR_PY} (see tools/ear/README.md, 'Setup')")
    script = os.path.abspath(sys.argv[0])
    os.execv(EAR_PY, [EAR_PY, "-s", script] + sys.argv[1:])   # -s: no user site-packages


def setup_torch():
    """Import torch with a capped thread count (EAR_THREADS, default 8) and no gradients; quiet its warnings."""
    warnings.filterwarnings("ignore")
    for name in ("torch", "torch.utils._pytree", "transformers"):
        logging.getLogger(name).setLevel(logging.ERROR)
    import torch
    for name in ("torch", "torch.utils._pytree"):
        logging.getLogger(name).setLevel(logging.ERROR)
    torch.set_num_threads(max(1, CPU_THREADS))
    torch.set_grad_enabled(False)
    return torch


def load_audio(path, sr, start=None, dur=None):
    """Decode path to mono float32 at sr Hz with ffmpeg; start/dur in seconds cut an excerpt."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    out = subprocess.run(cmd, capture_output=True, check=False)
    if out.returncode != 0:
        raise RuntimeError(f"ffmpeg could not decode {path}: {out.stderr.decode(errors='replace')[-300:]}")
    return np.frombuffer(out.stdout, dtype=np.float32).copy()


def windows(n, sr, win_s=30.0, min_s=8.0):
    """(start, end) sample pairs of win_s windows; a short tail joins the last window unless it is >= min_s."""
    w = int(win_s * sr)
    if n <= w:
        return [(0, n)]
    out = [(s, min(s + w, n)) for s in range(0, n, w)]
    if len(out) > 1 and (out[-1][1] - out[-1][0]) < min_s * sr:
        last = out.pop()
        out[-1] = (out[-1][0], last[1])
    return out


def loudest_window(y, sr, win_s=30.0, skip_s=0.0):
    """Start time (s) of the win_s stretch with the highest RMS, on a 1 s grid, ignoring the first skip_s."""
    n = len(y)
    w = int(win_s * sr)
    if n <= w:
        return 0.0
    hop = sr
    sq = np.concatenate([[0.0], np.cumsum(y.astype(np.float64) ** 2)])
    best, best_s = -1.0, 0
    for s in range(int(skip_s * sr), n - w + 1, hop):
        e = sq[s + w] - sq[s]
        if e > best:
            best, best_s = e, s
    return best_s / sr


def fmt_time(sec):
    """m:ss for a time in seconds."""
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"
