#!/usr/bin/env python3
# Music tagger of the ear tools: AudioSet tags (genre, instruments, mood, music role) with confidences, from the
# Audio Spectrogram Transformer MIT/ast-finetuned-audioset-10-10-0.4593 (BSD-3-Clause, 527 AudioSet classes).
#
# What it does: decodes the track at 16 kHz mono, runs AST on 10.24 s chunks (hop 10 s), takes the sigmoid of
# every class, and reports the mean confidence over the track (and the peak chunk) for the music classes, sorted
# into GENRE, INSTRUMENT (incl. Choir, Singing), MOOD (Happy/Sad/Tender/Exciting/Angry/Scary/Funny music) and
# ROLE (Video game music, Soundtrack music, Background music, Dance music, ...). "Dance music" stands in for
# danceability. Also lists the top three tags per 30 s window. Essentia's genre/mood models were not used: their
# weights are CC BY-NC-ND (no commercial use), and this studio's music is commercial.
# Runs on the CPU (about 0.3 s per chunk with 8 threads).
#
# How to run: python3 tools/ear/tagger.py <audio> [--top 6] [--json out.json]
# (listen.py uses Tagger directly).

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fmt_time, load_audio, model_path, setup_torch, windows  # noqa: E402

SR = 16000
CHUNK = int(10.24 * SR)
HOP = 10 * SR

MOOD = {"Happy music", "Funny music", "Sad music", "Tender music", "Exciting music", "Angry music", "Scary music"}
ROLE = {"Background music", "Theme music", "Jingle (music)", "Soundtrack music", "Lullaby", "Video game music",
        "Christmas music", "Dance music", "Wedding music"}
EXTRA_INSTR = {"Choir", "Singing", "Chant", "Male singing", "Female singing", "Humming", "Synthetic singing"}
SKIP = {"Music", "Musical instrument", "Song"}  # too generic to say anything


class Tagger:
    """Loads AST once; tag() a file."""

    def __init__(self):
        self.torch = setup_torch()
        from transformers import ASTFeatureExtractor, ASTForAudioClassification
        d = model_path("hf", "ast-audioset")
        self.fe = ASTFeatureExtractor.from_pretrained(d)
        self.model = ASTForAudioClassification.from_pretrained(d).eval()
        labels = self.model.config.id2label
        self.labels = [labels[i] for i in range(len(labels))]
        idx = {n: i for i, n in enumerate(self.labels)}
        # AudioSet ontology order: 138-215 instruments, 216-265 genres, 266-275 roles, 276-282 moods
        self.group = {}
        for i, n in enumerate(self.labels):
            if n in SKIP:
                continue
            if n in MOOD:
                self.group[i] = "mood"
            elif n in ROLE:
                self.group[i] = "role"
            elif 216 <= i <= 265:
                self.group[i] = "genre"
            elif 138 <= i <= 215 or n in EXTRA_INSTR:
                self.group[i] = "instrument"
        self.music_idx = idx["Music"]

    def chunk_probs(self, y):
        """Sigmoid class probabilities (n_chunks, 527) and chunk start samples."""
        starts = list(range(0, max(1, len(y) - CHUNK // 3), HOP)) or [0]
        out = []
        for i in range(0, len(starts), 8):
            batch = [y[s:s + CHUNK] for s in starts[i:i + 8]]
            feats = self.fe(batch, sampling_rate=SR, return_tensors="pt")
            out.append(self.torch.sigmoid(self.model(**feats).logits).numpy())
        return np.concatenate(out), np.array(starts)

    def tag(self, path, top=6, win_s=30.0):
        """Tags with mean and peak confidence per group, and top tags per window; returns a dict."""
        y = load_audio(path, SR)
        P, starts = self.chunk_probs(y)
        mean, peak = P.mean(0), P.max(0)
        groups = {g: [] for g in ("genre", "instrument", "mood", "role")}
        for i, g in self.group.items():
            groups[g].append({"tag": self.labels[i], "conf": round(float(mean[i]), 3), "peak": round(float(peak[i]), 3)})
        for g in groups:
            groups[g] = sorted(groups[g], key=lambda t: -t["conf"])[:top]
        res = {"file": path, "duration_s": round(len(y) / SR, 1), "model": "MIT/ast-finetuned-audioset-10-10-0.4593",
               "music_conf": round(float(mean[self.music_idx]), 3), "groups": groups, "windows": [],
               "all": {self.labels[i]: round(float(mean[i]), 4) for i in self.group}}
        cand = np.array(sorted(self.group))
        for a, b in windows(len(y), SR, win_s):
            rows = np.where((starts >= a) & (starts < b))[0]
            if len(rows) == 0:
                continue
            m = P[rows].mean(0)[cand]
            best = cand[np.argsort(-m)[:3]]
            res["windows"].append({"start_s": round(a / SR, 1), "end_s": round(b / SR, 1),
                                   "top": [{"tag": self.labels[i], "conf": round(float(P[rows].mean(0)[i]), 3)}
                                           for i in best]})
        return res

    def conf(self, res, name):
        """Mean confidence of one music tag in a tag() result (0.0 for a tag outside the music groups)."""
        if "all" in res:
            return res["all"].get(name, 0.0)
        for g in res["groups"].values():
            for t in g:
                if t["tag"] == name:
                    return t["conf"]
        return 0.0


def print_report(res):
    """Plain-text tags per group, then the top tags per 30 s window."""
    print(f"TAGS (AST AudioSet) {os.path.basename(res['file'])}  {fmt_time(res['duration_s'])}  "
          f"music {res['music_conf']:.2f}")
    for g, tags in res["groups"].items():
        print(f"  {g:<10} " + ", ".join(f"{t['tag']} {t['conf']:.2f}" for t in tags))
    print("per 30 s window:")
    for w in res["windows"]:
        print(f"  {fmt_time(w['start_s'])}-{fmt_time(w['end_s'])}  " +
              ", ".join(f"{t['tag']} {t['conf']:.2f}" for t in w["top"]))


def main():
    ap = argparse.ArgumentParser(description="AudioSet music tags with confidences (AST).")
    ap.add_argument("audio")
    ap.add_argument("--top", type=int, default=6, help="tags shown per group (default 6)")
    ap.add_argument("--json", help="write the full result here")
    a = ap.parse_args()
    res = Tagger().tag(a.audio, a.top)
    print_report(res)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=1)


if __name__ == "__main__":
    from common import ensure_venv
    ensure_venv()
    main()
