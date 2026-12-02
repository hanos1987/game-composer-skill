# tools/ear: an ear for the composer agent

Optional. These tools need about 1.2 GB of models and a torch install that you download yourself (see Setup); the
rest of the toolkit works without them.

The measurement tools (LUFS, spectra, RMS) can't tell when a render sounds dated: a cue can pass every level
check and still sound like a 1990s sound card. These tools listen to a render with three local models and say in
words what it sounds like, which style it is closest to, and whether to revise it before the director hears it.

```
python3 tools/ear/listen.py cues/<cue>/<name>.mp3 --style "<the cue's style reference sentence>"
```

It takes about 1.5 min on the CPU. `--no-critic` skips the language model (about 30 s, and it needs only the two
small models). `--json out.json` keeps every number. Each ear also runs alone: `style.py`, `tagger.py`,
`critic.py`. The scripts re-run themselves under the ear venv when the running python lacks torch, transformers
or laion_clap.

## The three ears

| Ear | File | Model (licence) | Runs on | What it gives |
|---|---|---|---|---|
| Style scorer | `style.py` | LAION-CLAP `music_audioset_epoch_15_esc_90.14` (CC0) | CPU, ~12 s per 3.5 min | prompt similarities per 30 s window and overall, era index |
| Tagger | `tagger.py` | `MIT/ast-finetuned-audioset-10-10-0.4593` (BSD-3-Clause) | CPU, ~20 s per 3.5 min | AudioSet genre, instrument, mood, role tags with confidences |
| Critic | `critic.py` | `Qwen3-Omni-30B-A3B-Instruct` Q4_K_M GGUF (Apache-2.0) via llama.cpp | CPU, ~28 s load + ~26 s per 30 s clip | description, genre, instruments, production era, sound source, mix problems, dated yes/no, style match |

The era index is CLAP's mean of (modern minus dated) similarity over prompt pairs that say the same music twice
and differ only in era words, so "orchestra" or "video game" can't decide it.

Not used, and why:
- **Essentia** genre/mood models: weights are CC BY-NC-ND (no commercial use). AST covers genre, instrument and
  mood under a permissive licence. Danceability comes from AST's "Dance music" tag.
- **Hugging Face `laion/larger_clap_music`**: that conversion is broken (every prompt embeds almost the same;
  HF discussion #2). `style.py` loads the original LAION weights instead.
- **Music Flamingo / Audio Flamingo 3** (music-specific audio LLMs, llama.cpp supports them): NVIDIA
  non-commercial licence. **MuQ-MuLan**, **MERT**: CC BY-NC.

## CPU only

Nothing here touches a GPU. The critic's llama-server runs with CUDA hidden (`CUDA_VISIBLE_DEVICES=""`, `-ngl 0`)
at nice 10; on Linux, run as root, it also goes in a transient systemd scope (MemoryMax 28G, CPUQuota 1600 %, OOM
score +500). It holds about 20 GB of RAM while it runs (the CPU backend repacks the weights), so the critic needs a
machine with 32 GB or more; use `--no-critic` on smaller ones. Torch uses `EAR_THREADS` threads (default 8), the
server `EAR_LLM_THREADS` (default 16).

## Setup

Nothing here is installed by `install.sh`, and nothing is downloaded for you: you choose to fetch the models and
the Python packages. The rest of the toolkit works without them.

Python packages (torch CPU build, transformers, laion_clap and helpers; a few GB) go in the toolkit venv, or in a
separate `.venv-ear` in the toolkit root (used for the ears when it exists; `MUSIC_TOOLKIT_EAR_PYTHON` overrides
both):

```
.venv/bin/python -m pip install -r requirements-ear.txt
.venv/bin/python -m pip install --no-deps -r requirements-ear-nodeps.txt   # laion_clap and friends, without their old pins
```

Models go in `models/` in the toolkit root (git-ignored; `EAR_MODELS` points elsewhere), 1.2 GB without the
critic, about 21 GB with it:

```
hf/laion_clap_orig/music_audioset_epoch_15_esc_90.14.safetensors   0.8 GB  (from lukewys/laion_clap .pt, weights only)
hf/roberta-tokenizer/                                              RoBERTa tokenizer files for CLAP (vocab.json,
                                                                   merges.txt, special_tokens_map.json, tokenizer_config.json)
hf/ast-audioset/                                                   0.33 GB (MIT/ast-finetuned-audioset-10-10-0.4593)
gguf/qwen3-omni/Qwen3-Omni-30B-A3B-Instruct-Q4_K_M.gguf            18.6 GB (critic only; ggml-org/Qwen3-Omni-30B-A3B-Instruct-GGUF)
gguf/qwen3-omni/mmproj-Qwen3-Omni-30B-A3B-Instruct-Q8_0.gguf       1.3 GB  (critic only)
```

To fetch them (from `models/`, with the `hf` command that huggingface-hub installs in the venv):

```
hf download MIT/ast-finetuned-audioset-10-10-0.4593 --local-dir hf/ast-audioset --exclude pytorch_model.bin
hf download lukewys/laion_clap music_audioset_epoch_15_esc_90.14.pt --local-dir hf/laion_clap_orig
# critic only:
hf download ggml-org/Qwen3-Omni-30B-A3B-Instruct-GGUF Qwen3-Omni-30B-A3B-Instruct-Q4_K_M.gguf \
   mmproj-Qwen3-Omni-30B-A3B-Instruct-Q8_0.gguf --local-dir gguf/qwen3-omni
```

`hf/roberta-tokenizer` needs the four tokenizer files of a RoBERTa-base tokenizer; save them once from the venv's
Python with `transformers.RobertaTokenizer.from_pretrained("FacebookAI/roberta-base").save_pretrained("hf/roberta-tokenizer")`.
The LAION `.pt` is a pickle: convert it once to safetensors, opened with `torch.load(..., weights_only=True)`
(allow-list the one numpy global the error message names) and saved with `safetensors.torch.save_file` under the
name above, so nothing unpickles at run time. The `.pt` can be deleted afterwards.

The critic (optional; skip it with `--no-critic`) also needs a llama.cpp `llama-server` built with Qwen3-Omni audio
support, on PATH or named by `EAR_LLAMA_SERVER`. Its log goes to `critic-server.log` in the work folder
(`EAR_LLM_LOG` overrides).

## Calibration (optional)

`listen.py` works without any calibration: CLAP prompts are ranked by raw similarity, the era index and the AST
tags are printed for reference, and the critic's words raise their own flags. With `--calibration FILE` (or
`EAR_CALIBRATION`) two more things switch on. The file is JSON:

```
{"strong_gap_share": 0.25,
 "separation": {"ast_theme": {"separates": true, "threshold": 0.3, "direction": -1, "gap_share": 0.5,
                              "liked": [0.1, 0.2], "dated": [0.4, 0.5]}},
 "catalog_embs": [[0.01, -0.03, "... one CLAP embedding per reference render ..."]]}
```

- `separation`, per number (`era_index`, `ast_vgm`, `ast_theme`, `ast_soundtrack`): whether it split the renders
  you liked from the ones you called dated, the line between them, which side is dated (`direction` 1: dated is
  below the line, -1: above), and how wide the gap was as a share of the range. A number past its line raises
  READS AS DATED (MIDI); it makes the verdict REVISE only when `gap_share` is at least `strong_gap_share`.
- `catalog_embs`: CLAP whole-track embeddings (`overall_emb` in `style.py --json`) of your own reference renders.
  Prompts are then ranked as z-scores against them ("more like this than the usual cue"), which fixes CLAP's habit
  of favouring wordy catch-all prompts.

## What the ears can and can't hear

- **No ear here hears "dated" the way a listener does.** A dated cue is mostly a matter of writing (old-fashioned
  rhythms, modes and fanfares, no modern percussion or synth layer), not of the sound source. AST's "Theme music"
  tag tends to catch the classic theme-tune / fanfare character; treat it as a hint, not proof.
- **The critic hears sound source, not taste, and only partly.** It tends to call library and hybrid renders
  "2010s-2020s" and many plain SoundFont renders "1990s", but its answers vary from run to run. It reliably tells
  16-bit from orchestra and names genre and instruments well. Treat it as a describer and a source of mix notes.
- **CLAP is good at the extremes.** Hybrid renders read most modern and 16-bit renders most dated; the same score
  through a different sound source moves the era index only a little.
- **Drums buried** comes from the critic's mix notes only. AST hears drums at about 0.00 even in a full-kit metal
  mix, so it can't judge drum level; cross-check with `tools/solo.py` energy shares.
- PASS means "no ear objects". It is not proof that a cue sounds modern; the director's ears decide.
