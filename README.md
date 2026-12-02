# game-composer

An agent skill and a small Python toolkit for writing original game and film music. You describe a scene
("a 90-second looping exploration cue for a misty forest level"); the agent writes a spec, turns it into a
Python script that writes General MIDI, renders that MIDI to audio with FluidSynth, masters it, checks it, and
cuts a loop that wraps without a click or a jump in level. It works with Claude Code and with agents that read
the same `SKILL.md` format (Antigravity and others).

## What it does

Ask a coding agent for music with no help and you usually get a few tracks of block chords played straight
through a soundfont. This skill makes the agent work the way a composer and a mockup engineer would:

- **A written brief.** Function in the game, emotion arc, energy per section, loop points, length, a one-line
  style reference, and how surprising the harmony may be.
- **No repeats.** A catalog of every cue you make (`CATALOG.json`). Before writing notes, the plan is checked
  against it so a new cue doesn't land on the same key, tempo, meter, palette and shape as the last one.
- **A spec, then a score.** `SPEC.md` gives every note, velocity and controller; `score.py` transcribes it into
  MIDI; a separate check compares the MIDI with the spec note for note.
- **Checks on the MIDI.** A harmony audit (clashes, unresolved notes, too many surprises per phrase), flow stats
  (legato overlaps, re-struck notes, CC11 phrasing) and a breath-and-bow rule for winds, strings and voices
  (breath swells, delayed vibrato, a small pitch scoop into each long note).
- **A modern render from GM.** Orchestra plus a synth and sound-design layer (pads, drones, sub hits, risers,
  reversed swells) written as GM tracks on their own ports, a generated convolution room, per-port EQ and width,
  and a master at -14 LUFS / -1 dBTP.
- **Measured, not guessed.** Loudness, true peak and clipping; per-bar loudness plotted against the planned
  energy curve; each track soloed to catch silent or buried parts.
- **Loops that loop.** An equal-power crossfade (3.5 s by default) from the rendered tail into the loop head, a
  20 s clip around the wrap to listen to, and a pass/fail on the level and the sample step at the seam.

The craft lives in `skill/game-composer/references/`: cue recipes per game situation, harmony and modes,
form and orchestration, instrument ranges and GM programs, phrasing, and the engineering steps.

## What's in the box

| Path | What it is |
|---|---|
| `skill/game-composer/` | The agent skill: `SKILL.md` (the method) and `references/*.md` (the depth it loads step by step) |
| `tools/` | The Python tools the skill runs (table below), with their unit tests (`tools/test_*.py`) |
| `examples/dawn-road/` | A 40-second exploration loop for flute, strings, harp and cello: `SPEC.md`, `score.py`, the MIDI and a README |
| `scripts/smoke_test.sh` | Renders the example end to end and checks the files; prints `SMOKE OK` |
| `install.sh` | Checks what's missing, makes a Python venv, and links the skill into your agent's skill folders |
| `soundfonts/` | Drop a GM SoundFont here if your system has none (git-ignored) |
| `CATALOG.json` | The empty cue catalog; the skill adds an entry for each cue you finish |
| `cues/` | Where your cues go, one folder each (git-ignored) |

| Tool | What it does |
|---|---|
| `tools/render.py` | Renders a MIDI file with FluidSynth (per port), applies per-port stem settings and a convolution room, limits, normalizes to -14 LUFS, writes WAV, MP3, a waveform PNG and a JSON log |
| `tools/make_ir.py` | Generates a stereo hall or church impulse response for the room |
| `tools/master_lra.py` | Runs render.py with a wider loudness-range target, for cues with a very wide dynamic arc |
| `tools/loopxfade.py` | Cuts the loop from a render, crossfades the wrap (equal power), writes a 20 s seam-check clip and a pass/fail report |
| `tools/analyze.py` | Loudness, true peak, clipping, sections from the MIDI markers, and the loop-seam level check |
| `tools/barlufs.py` | Per-bar loudness against the energy plan, arc checks for long builds, and the loudness PNG |
| `tools/solo.py` | Renders each track alone: flags silent, too hot or voice-starved tracks and shows each one's share |
| `tools/flowstats.py` | Legato, re-strikes, timing spread, CC11 and pedal activity per track |
| `tools/harmony_audit.py` | Bar-by-bar chords and Roman numerals, with flags for clashes, unresolved notes and odd progressions |
| `tools/catalog.py` | The cue catalog: stats, the sameness check for a new plan or MIDI, adding cues and director notes |
| `tools/audition.py` | Measures how SoundFont presets sound (level, brightness, low end, attack) before you pick them |
| `tools/midifile.py` | The MIDI reader and writer the tools and scores share; run on a file it prints a summary |
| `tools/paths.py` | Finds the toolkit root, the soundfont, FluidSynth, ffmpeg, the work folder and the venv; run it to see what was found |
| `tools/snes/` | A model of the SNES sound chip (8 voices, BRR samples, echo) for 16-bit versions on request |
| `tools/ear/` | Optional listening check with local audio models; see below |

## Prerequisites

- Python 3.9 or newer
- FluidSynth and ffmpeg (with ffprobe)
- A General MIDI SoundFont (`.sf2`). None is shipped.

Ubuntu or Debian:

```
sudo apt install fluidsynth ffmpeg fluid-soundfont-gm
```

`fluid-soundfont-gm` puts FluidR3_GM at `/usr/share/sounds/sf2/FluidR3_GM.sf2`, where the tools find it.

macOS:

```
brew install fluid-synth ffmpeg
```

Then download a GM SoundFont, such as GeneralUser GS or FluidR3_GM, and either copy it into `soundfonts/` or
point the toolkit at it:

```
export MUSIC_TOOLKIT_SF2="$HOME/Music/GeneralUser-GS.sf2"
```

On Windows, use WSL2 with Ubuntu and follow the Ubuntu steps.

## Install

```
git clone https://github.com/<you>/game-composer-skill && cd game-composer-skill && ./install.sh
```

install.sh checks for Python, FluidSynth, ffmpeg and a soundfont and prints the install command for anything
missing (it never runs sudo or a package manager itself). Then it creates `.venv` with the packages from
`requirements.txt` (numpy, scipy, soundfile), writes the toolkit's path to `~/.config/music-toolkit/root` so the skill finds the tools from
any folder, and symlinks `skill/game-composer` into `~/.claude/skills/game-composer` (Claude Code) and
`~/.agents/skills/game-composer` (Antigravity). Running it again is safe.

| Flag | Effect |
|---|---|
| `--claude` | Install for Claude Code only |
| `--antigravity` | Install for Antigravity (`~/.agents/skills`) only |
| `--copy` | Copy the skill instead of linking it (run install.sh again after you edit the skill) |
| `--force` | Move an existing `game-composer` skill folder or link that isn't this toolkit's aside (to `game-composer.bak-<date>-<time>`), then install |
| `--no-venv` | Skip the venv; use your own Python with the packages from `requirements.txt` |
| `--dry-run` | Print what it would do and change nothing |
| `--uninstall` | Remove this toolkit's skill links or copies and its config file; the toolkit folder and `.venv` stay |

`PYTHON=/path/to/python3 ./install.sh` makes the venv with that Python. The per-bar loudness PNG
(`tools/barlufs.py --png`) also needs matplotlib: `.venv/bin/python -m pip install matplotlib`.

## Quick test

```
./scripts/smoke_test.sh
```

It runs `examples/dawn-road/score.py`, renders the MIDI with `tools/render.py`, measures it with
`tools/analyze.py`, cuts the loop with `tools/loopxfade.py --strict`, checks that every file is valid,
non-silent audio, and prints `SMOKE OK`. It works in a temporary folder and deletes it afterwards (`KEEP=1`
keeps it). If it fails, `python3 tools/paths.py` shows which piece is missing.

## Use it

Start your agent in any folder and ask for music in plain words. The skill loads on requests like these:

- "Write a 90-second looping exploration cue for a misty forest level."
- "Boss music for a fire golem, phase 2: faster and more desperate than phase 1."
- "A 4-second victory stinger in the same key as the town theme."
- "The forest cue feels flat. Make it go somewhere and build to a big finish."
- "Give me an SNES-style version of the town theme."

The agent says its choices back in a line or two ("slow 6/8, a lone flute over a warm pad, it opens up into a
major key at the end"), then works through the steps below. Each cue ends up in `cues/<cue-id>/` with
`SPEC.md`, `score.py`, the MIDI, the MP3, loudness and waveform PNGs, the loop file, the seam-check clip and a
README with the measurements and the exact commands to rebuild it.

You can also run the tools by hand. From the toolkit root, on the example:

```
python3 examples/dawn-road/score.py
mkdir -p cues/dawn-road
python3 tools/make_ir.py cues/dawn-road/ir_hall.wav --length 6 --rt60 3.4 --predelay 0.03 --seed 7
python3 tools/render.py examples/dawn-road/dawn-road.mid --out cues/dawn-road/dawn-road \
  --ir cues/dawn-road/ir_hall.wav --wet 0.22 --tail 6 --fade 2
python3 tools/analyze.py cues/dawn-road/dawn-road.wav examples/dawn-road/dawn-road.mid
python3 tools/loopxfade.py cues/dawn-road/dawn-road.wav --mid examples/dawn-road/dawn-road.mid \
  --out cues/dawn-road/dawn-road-loop.wav --seam-check cues/dawn-road/dawn-road-seam.wav --strict
```

## How a run works

1. **Brief.** The request becomes a cue brief and a style sentence.
2. **Plan.** A taste and era check, then `plan.json` is checked against the catalog (`tools/catalog.py check`).
3. **Spec.** `SPEC.md`: energy map, motif, harmony per phrase, form, orchestration, then every note.
4. **Score.** `score.py` transcribes the spec and writes the MIDI (standard-library Python plus `tools/midifile.py`).
5. **Verify.** Spec-vs-MIDI check, harmony audit, flow and breath stats, signature check against the catalog.
6. **Render.** `tools/make_ir.py` and `tools/render.py`: FluidSynth, room, per-port stems, master.
7. **Analyze.** `tools/analyze.py`, `tools/barlufs.py` and `tools/solo.py`; the score is revised until the numbers
   match the plan.
8. **Loop.** `tools/loopxfade.py` makes the loop file and the seam-check clip.

When the agent can start sub-agents, one writes `score.py` and others check the MIDI and the harmony
independently; otherwise it does the work itself and tells you which checks are still open.

## Optional: the ear check

`tools/ear/` listens to a render with three local models (a CLAP style scorer, an AudioSet tagger and an audio
language model run through llama.cpp) and says whether the cue sounds dated, off-style or like a 16-bit chip.
It needs extra Python packages (`requirements-ear.txt`), about 21 GB of models (1.2 GB without the language
model) and 32 GB of RAM for the full check. It runs on the CPU. `tools/ear/README.md` has the setup. Without
it, the skill does the same check in words and says the ear check is open.

## What's not included

- **Sampled orchestral libraries, software-synth patches and amp-capture guitar chains.** Everything renders
  through one GM SoundFont. The synth layer and the guitars are written for GM and shaped with ffmpeg filters
  per port. The MIDI is clean GM with named tracks, so you can take it into a DAW with your own libraries.
- **A SoundFont.** Install one as shown above.
- **Your cues.** `cues/` and the catalog start empty.

## Environment variables

| Variable | Effect |
|---|---|
| `MUSIC_TOOLKIT` | The toolkit root the skill uses. Overrides `~/.config/music-toolkit/root` |
| `MUSIC_TOOLKIT_SF2` | The SoundFont to render with. Default: FluidR3_GM or GeneralUser GS in the usual OS folders, then `soundfonts/` |
| `MUSIC_TOOLKIT_WORK` | Folder for big intermediate files. Default: `<OS temp>/music-toolkit` |

## Licence

MIT, see `LICENSE`. SoundFonts are not shipped and each has its own licence (FluidR3_GM is MIT-licensed; check
the licence of any other soundfont before you publish audio made with it).
