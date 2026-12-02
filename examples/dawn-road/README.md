# Dawn Road (example cue)

A 40-second exploration loop for flute, strings, harp and cello, written as Python that writes General MIDI. It
shows what a finished cue folder holds: the brief and plan (`SPEC.md`), the score as code (`score.py`), and the MIDI
it writes (`dawn-road.mid`). Original music, free to use like the rest of the toolkit (MIT).

## Render it

From the toolkit root (needs Python 3, FluidSynth, ffmpeg and a General MIDI SoundFont; see `install.sh`):

```
python3 examples/dawn-road/score.py
python3 tools/render.py examples/dawn-road/dawn-road.mid --out cues/dawn-road/dawn-road
python3 tools/analyze.py cues/dawn-road/dawn-road.wav examples/dawn-road/dawn-road.mid
python3 tools/loopxfade.py cues/dawn-road/dawn-road.wav --mid examples/dawn-road/dawn-road.mid \
    --out cues/dawn-road/dawn-road-loop.wav --seam-check cues/dawn-road/dawn-road-seam.wav
```

1. `score.py` writes `dawn-road.mid` next to itself (the same bytes every run).
2. `render.py` makes `dawn-road.wav` (24-bit, 48 kHz, -14 LUFS), `dawn-road.mp3`, a waveform PNG and
   `dawn-road_render.json` (every command and measurement), about 58 s long.
3. `analyze.py` prints loudness, peaks, the sections from the MIDI markers and a loop check.
4. `loopxfade.py` cuts the loop (5.000 s to 45.000 s) with a 3.5 s equal-power crossfade at the wrap, writes a
   20 s seam-check clip (the wrap at 10 s), and prints PASS when the level matches on both sides of the wrap and
   the wrap has no click.

`cues/` is ignored by git, so renders stay out of the repository. `scripts/smoke_test.sh` runs the same four steps
in a temporary folder.

## What to look at in the score

- `CHORDS` and `MELODY`: the harmony and the tune, bar by bar.
- `COPIES`: bar 18 repeats bar 2 (the lead-in), and bars 19-20 repeat bars 3-4, so the render already holds the
  loop's own head after the loop end. That is what makes the crossfade seamless.
- `swell`, `vibrato` and `scoop`: CC11 breath swells, delayed CC1 vibrato and pitch-bend scoops. These are the
  small moves that keep sustained notes from sounding like a keyboard held down.
