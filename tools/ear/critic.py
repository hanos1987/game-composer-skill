#!/usr/bin/env python3
# Audio-LLM critic of the ear tools: a local Qwen3-Omni-30B-A3B-Instruct listens to an excerpt of a render and
# answers in words (what it is, genre, instruments, production era, sound source, mix problems, style match).
#
# What it does: starts llama.cpp's llama-server on the CPU only (CUDA hidden, so no GPU is ever touched; on Linux as
# root inside a transient systemd scope with MemoryMax 28G and CPUQuota 1600 %, OOM score +500 via choom when there
# is one; always at nice 10 where nice exists), sends each excerpt as a
# 16 kHz mono WAV through the OpenAI-style chat API (input_audio), parses the labelled answer lines into a dict,
# then stops the server. One server per call of critique(); excerpts are asked one after another (one job at a time).
# Default excerpt: the loudest 30 s of the track (full arrangement, where mix problems show); --clips 2 adds the
# 30 s that start at 15 % of the track.
# Model: Qwen3-Omni-30B-A3B-Instruct Q4_K_M GGUF + Q8_0 mmproj (ggml-org, Apache-2.0) in
# $EAR_MODELS/gguf/qwen3-omni. Binary: $EAR_LLAMA_SERVER, else llama-server on PATH (a
# llama.cpp build with Qwen3-Omni audio support). Server log: $EAR_LLM_LOG, else critic-server.log in the work folder.
#
# How to run: python3 tools/ear/critic.py <audio> [--style "<target sentence>"] [--clips N] [--json out.json]
# (listen.py calls critique() directly).

import argparse
import base64
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GGUF_DIR, fmt_time, load_audio, loudest_window, paths  # noqa: E402

MODEL = os.path.join(GGUF_DIR, "qwen3-omni", "Qwen3-Omni-30B-A3B-Instruct-Q4_K_M.gguf")
MMPROJ = os.path.join(GGUF_DIR, "qwen3-omni", "mmproj-Qwen3-Omni-30B-A3B-Instruct-Q8_0.gguf")
THREADS = int(os.environ.get("EAR_LLM_THREADS", "16"))
LOG = os.environ.get("EAR_LLM_LOG") or os.path.join(paths.work_dir("ear", create=False), "critic-server.log")

SYSTEM = ("You are a senior film and video game composer and mix engineer with 25 years in the industry. "
          "You judge demo renders bluntly and precisely. You can tell a modern 2026 production (live orchestra, "
          "deep modern sample libraries, hybrid synths, designed sound, wide modern mix) from dated sound "
          "(General MIDI or soundfont synths, 1990s game music, cheap MIDI orchestra, chiptune).")

QUESTION = """Listen to this music excerpt carefully. Answer with exactly these labelled lines and nothing else:
DESCRIPTION: two sentences on what it sounds like.
GENRE: the closest genre or style.
INSTRUMENTS: the instruments you hear, most prominent first.
PRODUCTION ERA: the decade the production and sound quality suggest, then why in a few words.
SOUND SOURCE: one of: live recording / modern sample library / General MIDI or soundfont / chiptune / synthesizers; then why.
MIX PROBLEMS: concrete problems (buried or weak drums, muddy low end, harsh highs, thin, too dry, too much reverb, clipping, balance), or none.
DATED: yes or no, would a listener call this dated or old-fashioned, and why in a few words."""

STYLE_Q = "\nSTYLE MATCH: does it match \"{target}\"? Answer yes, partly or no, then why in a few words."

FIELDS = ["DESCRIPTION", "GENRE", "INSTRUMENTS", "PRODUCTION ERA", "SOUND SOURCE", "MIX PROBLEMS", "DATED",
          "STYLE MATCH"]


def find_server():
    """Path of a llama-server binary that supports Qwen3-Omni audio (EAR_LLAMA_SERVER, else PATH)."""
    p = paths.llama_server()
    if p and os.access(p, os.X_OK):
        return p
    raise FileNotFoundError("no llama-server found: put one on PATH or set EAR_LLAMA_SERVER "
                            "(or run listen.py --no-critic)")


def free_port():
    """An unused localhost TCP port."""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def wav_b64(y, sr):
    """Base64 of a 16-bit mono WAV holding y (float32, -1..1)."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    return base64.b64encode(buf.getvalue()).decode()


class Server:
    """llama-server on CPU in a systemd scope; use as a context manager."""

    def __init__(self, ctx=8192, threads=THREADS):
        for p in (MODEL, MMPROJ):
            if not os.path.exists(p):
                raise FileNotFoundError(f"model not found: {p} (see tools/ear/README.md, 'Models')")
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        cmd = [find_server(), "-m", MODEL, "--mmproj", MMPROJ, "-c", str(ctx), "-t", str(threads), "-ngl", "0",
               "--no-mmproj-offload", "-np", "1", "--host", "127.0.0.1", "--port", str(self.port), "--no-webui"]
        if shutil.which("nice"):
            cmd = ["nice", "-n", "10"] + cmd
        if shutil.which("systemd-run") and os.geteuid() == 0:
            cmd = ["systemd-run", "--scope", "--quiet", "--unit", f"ear-critic-{self.port}",
                   "-p", "MemoryMax=28G", "-p", f"CPUQuota={threads * 100}%"] + \
                  (["choom", "-n", "500", "--"] if shutil.which("choom") else []) + cmd
        env = dict(os.environ, CUDA_VISIBLE_DEVICES="", GGML_CUDA_NO_DEVICES="1")
        os.makedirs(os.path.dirname(os.path.abspath(LOG)), exist_ok=True)
        self.log = open(LOG, "ab")
        self.proc = subprocess.Popen(cmd, stdout=self.log, stderr=self.log, env=env)

    def __enter__(self):
        t0 = time.time()
        while time.time() - t0 < 900:
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited (code {self.proc.returncode}); see {LOG}")
            try:
                with urllib.request.urlopen(self.url + "/health", timeout=5) as r:
                    if json.load(r).get("status") == "ok":
                        self.load_s = time.time() - t0
                        return self
            except Exception:
                pass
            time.sleep(2)
        raise RuntimeError(f"llama-server did not become ready in 15 min; see {LOG}")

    def __exit__(self, *exc):
        self.proc.terminate()
        try:
            self.proc.wait(30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()

    def ask(self, y, sr, question, max_tokens=450):
        """Send one excerpt and one question; return (answer text, seconds taken, timings dict)."""
        body = {"messages": [{"role": "system", "content": SYSTEM},
                             {"role": "user", "content": [
                                 {"type": "input_audio", "input_audio": {"data": wav_b64(y, sr), "format": "wav"}},
                                 {"type": "text", "text": question}]}],
                "temperature": 0.2, "top_p": 0.9, "max_tokens": max_tokens}
        req = urllib.request.Request(self.url + "/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=1800) as r:
            out = json.load(r)
        return out["choices"][0]["message"]["content"], time.time() - t0, out.get("timings", {})


def parse(text):
    """Labelled answer lines -> dict (keys lower-case with underscores); unlabelled text goes to 'other'."""
    res, cur = {}, "other"
    pat = re.compile(r"^\s*\**\s*(" + "|".join(re.escape(f) for f in FIELDS) + r")\s*\**\s*:\s*\**\s*(.*)$", re.I)
    for line in text.splitlines():
        m = pat.match(line)
        if m:
            cur = m.group(1).lower().replace(" ", "_")
            res[cur] = m.group(2).strip()
        elif line.strip():
            res[cur] = (res.get(cur, "") + " " + line.strip()).strip()
    return res


def pick_clips(path, n=1, win=30.0):
    """Excerpt start times: the loudest win s first, then the win s starting at 15 % of the track."""
    y = load_audio(path, 8000)
    dur = len(y) / 8000
    starts = [loudest_window(y, 8000, win)]
    if n >= 2 and dur > 2 * win:
        s = max(0.0, min(dur * 0.15, dur - win))
        if abs(s - starts[0]) >= win:
            starts.append(s)
    if n >= 3 and dur > 3 * win:
        s = max(0.0, min(dur * 0.80, dur - win))
        if all(abs(s - t) >= win for t in starts):
            starts.append(s)
    return starts, dur


def critique(path, style=None, clips=1, win=30.0, starts=None, srv=None):
    """Ask the critic about clips of path; returns {'clips': [{start, raw, fields, seconds}], 'load_s', ...}.
    Pass a running Server as srv to reuse it across files."""
    if starts is None:
        starts, dur = pick_clips(path, clips, win)
    else:
        dur = len(load_audio(path, 8000)) / 8000
    q = QUESTION + (STYLE_Q.format(target=style) if style else "")
    out = {"file": path, "duration_s": dur, "model": os.path.basename(MODEL), "clips": []}

    def run(s_):
        out["load_s"] = round(getattr(s_, "load_s", 0.0), 1)
        for s in starts:
            y = load_audio(path, 16000, start=s, dur=win)
            text, secs, tm = s_.ask(y, 16000, q)
            out["clips"].append({"start_s": round(s, 1), "raw": text, "fields": parse(text), "seconds": round(secs, 1),
                                 "prompt_tokens": tm.get("prompt_n"), "gen_tok_per_s": tm.get("predicted_per_second")})

    if srv is not None:
        run(srv)
    else:
        with Server() as s_:
            run(s_)
    return out


def dated_vote(res):
    """1.0 if every clip's DATED line starts with yes, 0.0 if none, the share in between; None without answers."""
    v = [c["fields"].get("dated", "").strip().lower().startswith("yes") for c in res.get("clips", [])
         if c["fields"].get("dated")]
    return (sum(v) / len(v)) if v else None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("audio")
    ap.add_argument("--style", help="target style sentence to check against")
    ap.add_argument("--clips", type=int, default=1, help="excerpts to ask about (1-3, default 1)")
    ap.add_argument("--start", type=float, action="append", help="excerpt start in seconds (repeatable)")
    ap.add_argument("--json", help="write the result here")
    a = ap.parse_args()
    res = critique(a.audio, a.style, a.clips, starts=a.start)
    print(f"model load {res['load_s']} s")
    for c in res["clips"]:
        print(f"\n--- excerpt at {fmt_time(c['start_s'])} ({c['seconds']} s, {c['prompt_tokens']} prompt tokens, "
              f"{c['gen_tok_per_s'] and round(c['gen_tok_per_s'], 1)} tok/s)\n{c['raw'].strip()}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
