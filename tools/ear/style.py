#!/usr/bin/env python3
# Style scorer of the ear tools: scores a render against text prompts with LAION CLAP, music checkpoint
# music_audioset_epoch_15_esc_90.14 (HTSAT-base + RoBERTa, trained on music + AudioSet; weights CC0, code CC0).
#
# What it does: decodes the track at 48 kHz mono, cuts it into 10 s chunks (CLAP's input length), embeds every
# chunk, and averages the chunk embeddings into one embedding per 30 s window and one for the whole track.
# Each embedding is compared with each prompt's text embedding by cosine similarity. Prints a ranked table of the
# style bank for the whole track plus the top prompts per 30 s window. Extra prompts (--prompt, or the --style
# target) are ranked with the bank. The era index is separate: ERA_PAIRS holds prompt pairs that say the same
# music twice and differ only in era/production words ("... recorded with a real orchestra" vs "... played on a
# cheap General MIDI synthesizer"), so the content words ("orchestra", "video game") cancel out; the index is
# the mean of (modern minus dated) similarity over the pairs, positive = reads modern.
# zscores() re-ranks the prompts against reference renders (an optional calibration file keeps each reference
# render's embedding, see README.md): raw similarity favours wordy catch-all prompts, the z-score says how much
# more like a prompt this render is than the usual cue. listen.py ranks by z when it has such a file.
# Runs on the CPU (about 1 s per 10 s of audio with 8 threads); the model is loaded once per StyleScorer.
# Why not Hugging Face's laion/larger_clap_music: that conversion is broken (every text embeds almost the same,
# cosine 0.999 between "a dog barking" and "solo piano"; HF discussion #2), so this loads the original LAION
# weights (converted once from the .pt pickle to safetensors) into the laion_clap package, with its network
# fetches of roberta-base / bert / bart stubbed out (the checkpoint overwrites the RoBERTa weights anyway, and the
# RoBERTa tokenizer files are kept in $EAR_MODELS/hf/roberta-tokenizer). Needs the ear venv (README.md).
#
# How to run: python3 tools/ear/style.py <audio> [--prompt "<text>" ...] [--json out.json]
# (listen.py uses StyleScorer directly).

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fmt_time, load_audio, model_path, setup_torch, windows  # noqa: E402

SR = 48000
CHUNK_S = 10.0

# Style bank: group -> prompts, ranked for "closest style". Groups only label the table (and listen.py's flags).
BANK = {
    "modern": [
        "modern 2026 film score hybrid",
        "modern epic hybrid trailer music with orchestra, synths and big drums",
        "modern instrumental metalcore with heavy guitars and complex drums",
        "modern AAA video game soundtrack recorded with a live orchestra",
        "dark modern cinematic score with deep synth drones and sub booms",
    ],
    "dated": [
        "1990s General MIDI video game music",
        "cheap MIDI orchestra",
        "old PC game music played on a soundfont synthesizer",
    ],
    "retro": [
        "16-bit SNES video game music",
    ],
    "neutral": [
        "traditional fantasy orchestral music",
        "classical symphony orchestra recording",
    ],
}


def load_laion_clap(torch):
    """laion_clap.CLAP_Module (HTSAT-base, no fusion) with the music checkpoint, without any network fetch."""
    import transformers
    from safetensors.torch import load_file
    from transformers import RobertaConfig, RobertaModel, RobertaTokenizer
    tok = RobertaTokenizer.from_pretrained(model_path("hf", "roberta-tokenizer"))
    cfg = RobertaConfig(vocab_size=50265, max_position_embeddings=514, type_vocab_size=1, layer_norm_eps=1e-5,
                        pad_token_id=1, bos_token_id=0, eos_token_id=2)
    saved = {c: c.__dict__.get("from_pretrained") for c in
             (transformers.BertTokenizer, transformers.BartTokenizer, transformers.RobertaTokenizer, RobertaModel)}
    for c in (transformers.BertTokenizer, transformers.BartTokenizer, transformers.RobertaTokenizer):
        c.from_pretrained = classmethod(lambda cls, *a, **k: tok)
    RobertaModel.from_pretrained = classmethod(lambda cls, *a, **k: RobertaModel(cfg))
    try:
        import laion_clap
        m = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base", device="cpu")
    finally:
        for c, f in saved.items():
            if f is None:
                c.__dict__.get("from_pretrained") and delattr(c, "from_pretrained")
            else:
                c.from_pretrained = f
    sd = load_file(model_path("hf", "laion_clap_orig", "music_audioset_epoch_15_esc_90.14.safetensors"))
    missing, unexpected = m.model.load_state_dict(sd, strict=False)
    bad = [k for k in list(missing) + list(unexpected) if "position_ids" not in k]
    if bad:
        raise RuntimeError(f"CLAP checkpoint does not match the model: {bad[:5]}")
    m.model.eval()
    return m


# Matched pairs (modern, dated): same content words, only the era/production words differ.
ERA_PAIRS = [
    ("epic orchestral battle music from a modern 2020s film score, recorded with a real orchestra",
     "epic orchestral battle music from a 1990s computer game, played on a General MIDI synthesizer"),
    ("dark orchestral music with choir, modern hybrid film score production",
     "dark orchestral music with choir, cheap MIDI soundfont production"),
    ("orchestral video game soundtrack from a modern AAA game with a live orchestra",
     "orchestral video game soundtrack from an old PC game with a General MIDI sound card"),
    ("modern cinematic music with realistic orchestral samples, deep synths and big drums",
     "old-fashioned MIDI music with fake-sounding synthesized orchestra and drums"),
]


class StyleScorer:
    """Loads CLAP once; score() a file against the bank plus extra prompts."""

    def __init__(self):
        self.torch = setup_torch()
        self.model = load_laion_clap(self.torch)
        self._text_cache = {}

    def _unit(self, e):
        e = np.asarray(e, dtype=np.float32)
        return e / (np.linalg.norm(e, axis=-1, keepdims=True) + 1e-9)

    def text_emb(self, prompts):
        """Unit text embeddings (n, d) for a list of prompts, cached."""
        new = [p for p in prompts if p not in self._text_cache]
        if new:
            e = self._unit(self.model.get_text_embedding(new))
            self._text_cache.update(zip(new, e))
        return np.stack([self._text_cache[p] for p in prompts])

    def chunk_embs(self, y):
        """Unit audio embeddings (n_chunks, d) and chunk start samples, 10 s chunks (a short tail under a third
        of a chunk is dropped unless the track is shorter than one chunk; short chunks are repeat-padded)."""
        c = int(CHUNK_S * SR)
        starts = list(range(0, max(1, len(y) - c // 3), c)) or [0]
        embs = []
        for i in range(0, len(starts), 8):
            batch = []
            for s in starts[i:i + 8]:
                x = y[s:s + c]
                if len(x) < c:  # repeat-pad like CLAP's training
                    x = np.tile(x, int(np.ceil(c / max(1, len(x)))))[:c]
                batch.append(np.round(np.clip(x, -1, 1) * 32767) / 32767)  # CLAP's int16 quantize step
            embs.append(self._unit(self.model.get_audio_embedding_from_data(np.stack(batch).astype(np.float32))))
        return np.concatenate(embs), np.array(starts)

    def score(self, path, extra=None, win_s=30.0):
        """Similarity of every prompt to the whole track and to each win_s window; returns a dict."""
        y = load_audio(path, SR)
        prompts, group = [], {}
        for g, ps in BANK.items():
            for p in ps:
                prompts.append(p)
                group[p] = g
        for p in extra or []:
            if p not in group:
                prompts.append(p)
                group[p] = "target"
        T = self.text_emb(prompts)
        Tm = self.text_emb([m for m, _ in ERA_PAIRS])
        Td = self.text_emb([d for _, d in ERA_PAIRS])
        E, starts = self.chunk_embs(y)

        def summary(rows):
            v = E[rows].mean(0)
            v = v / (np.linalg.norm(v) + 1e-9)
            s = T @ v
            ranked = sorted(zip(prompts, s.tolist()), key=lambda t: -t[1])
            pairs = (Tm @ v) - (Td @ v)
            return {"ranked": [{"prompt": p, "group": group[p], "sim": round(v, 4)} for p, v in ranked],
                    "era_index": round(float(pairs.mean()), 4), "era_pairs": [round(float(x), 4) for x in pairs]}

        v = E.mean(0)
        res = {"file": path, "duration_s": round(len(y) / SR, 1), "model": "LAION-CLAP music_audioset_epoch_15",
               "overall": summary(np.arange(len(E))), "windows": [],
               "overall_emb": [round(float(x), 5) for x in v / (np.linalg.norm(v) + 1e-9)]}
        for a, b in windows(len(y), SR, win_s):
            rows = np.where((starts >= a) & (starts < b))[0]
            if len(rows) == 0:
                continue
            w = summary(rows)
            w.update(start_s=round(a / SR, 1), end_s=round(b / SR, 1))
            res["windows"].append(w)
        return res


    def zscores(self, res, catalog_embs):
        """Each overall prompt similarity as a z-score against reference renders (mean and spread of that prompt's
        similarity over their embeddings). Raw CLAP similarity favours wordy catch-all prompts (one prompt can top
        almost every render); the z-score says how much MORE like the prompt this render is than the usual cue.
        Returns the ranked list sorted by z, each item with sim, z, reference mean (cat_mean)."""
        ranked = res["overall"]["ranked"]
        C = np.asarray(catalog_embs, dtype=np.float32)
        T = self.text_emb([r["prompt"] for r in ranked])
        cs = C @ T.T
        mu, sd = cs.mean(0), cs.std(0) + 1e-6
        out = [dict(r, z=round(float((r["sim"] - m) / d), 2), cat_mean=round(float(m), 4))
               for r, m, d in zip(ranked, mu, sd)]
        return sorted(out, key=lambda r: -r["z"])


def print_report(res, top_win=3):
    """Plain-text ranked table for the whole track, then the top prompts and era index per window."""
    o = res["overall"]
    print(f"STYLE (CLAP {res['model']}) {os.path.basename(res['file'])}  {fmt_time(res['duration_s'])}")
    print(f"era index {o['era_index']:+.3f}  (matched modern-vs-dated prompt pairs; positive = reads modern; "
          f"pairs {' '.join(f'{x:+.3f}' for x in o['era_pairs'])})")
    print(f"{'rank':>4}  {'sim':>6}  {'group':<8} prompt")
    for i, r in enumerate(o["ranked"], 1):
        print(f"{i:>4}  {r['sim']:6.3f}  {r['group']:<8} {r['prompt']}")
    print("per 30 s window:")
    for w in res["windows"]:
        tops = "; ".join(f"{r['prompt']} {r['sim']:.3f}" for r in w["ranked"][:top_win])
        print(f"  {fmt_time(w['start_s'])}-{fmt_time(w['end_s'])}  era {w['era_index']:+.3f}  {tops}")


def main():
    ap = argparse.ArgumentParser(description="Score a render against style prompts with CLAP.")
    ap.add_argument("audio")
    ap.add_argument("--prompt", action="append", default=[], help="extra prompt to rank (repeatable)")
    ap.add_argument("--json", help="write the full result here")
    a = ap.parse_args()
    res = StyleScorer().score(a.audio, a.prompt)
    print_report(res)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=1)


if __name__ == "__main__":
    from common import ensure_venv
    ensure_venv()
    main()
