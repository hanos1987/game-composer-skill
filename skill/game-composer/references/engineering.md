# Engineering: score, render, measure, deliver

Everything runs from the toolkit root (SKILL.md, "Setup: find the toolkit") unless a command says `cd`. In
commands, `<cue>` is the cue folder `cues/<cue-id>`, and `$W` is a scratch folder for big intermediate files,
for example `W="${MUSIC_TOOLKIT_WORK:-${TMPDIR:-/tmp}/music-toolkit}/<cue-id>"; mkdir -p "$W"`. Tools are
Python 3 (numpy, scipy, soundfile; matplotlib for barlufs.py's loudness PNG, an optional extra:
`.venv/bin/python -m pip install matplotlib`) plus FluidSynth (tested with 2.3.4) and ffmpeg (6.1). A General
MIDI SoundFont does the sound: FluidR3_GM by default, or any GM `.sf2` named by `MUSIC_TOOLKIT_SF2` (GeneralUser
GS, for example). `tools/paths.py` finds the soundfont, the work folder and the venv Python (`python3
tools/paths.py` prints them). Scores use the standard library and `tools/midifile.py` only.

**Default render for every cue:** the modern render, i.e. the GM orchestra plus a synth and sound-design layer
written as GM tracks on their own ports (section 3), a convolution room, per-port stem processing and the master
chain. Plain orchestral, pure-MIDI or SNES renders only when the director asks for retro, SNES or classic.
Sampled orchestral libraries, software-synth patches and amp-capture guitar chains are out of scope of this
toolkit; the MIDI stays clean GM so the director can take it to those elsewhere.

Contents: 1 Folder and score style · 2 Orchestral render · 3 Modern layer in GM · 3c Rock and metal guitars in GM ·
4 SNES 16-bit · 5 Pure MIDI · 6 Measuring · 6a Loop output · 6b Ear check · 7 Sub-agent prompts · 8 README
template · 9 Save

## 1. Folder and score style

- New cue: `cues/<cue-id>/` under the toolkit root (kebab-case id = catalog id). Files are named `<name>` in snake_case.
- `score.py` writes `<name>.mid` next to itself: `python3 -I <cue>/score.py` from the toolkit root. PPQ 480,
  C4 = 60. It needs only the standard library and `tools/midifile.py` (found from the script's own location, two
  folders up).
- Read the example score for the house helpers before writing: `examples/dawn-road/score.py` (note names, CC
  and bend events, CC11 breath swells, delayed CC1 vibrato, bend scoops, seeded humanizing that skips the seam
  bars, the conductor track with markers, and the loop-head copy after the loop end). Copy the helpers. Don't
  copy its section table, track layout or program plan.
- Conductor track 0: title, tempo map (FF 51), time signatures (FF 58) at every meter change, markers (FF 06)
  for every section plus "loop start" and "loop end".
- Ports: put a port meta event (FF 21) at the top of each track when there are more than 16 channels, or when a
  group of tracks needs its own processing (the synth layer, the sub, the guitars; section 3). render.py renders
  each port separately and sums them, since FluidSynth ignores ports.
- `tools/midifile.py <file.mid>` prints a summary (tracks, channels, ranges, programs, markers). Use it as a
  first sanity check.

## 2. Orchestral render (FluidSynth + a GM SoundFont)

```
python3 tools/make_ir.py <cue>/ir_hall.wav --length 6 --rt60 3.4 --lf-rt60 4.2 --hf-rt60 1.4 --predelay 0.03 --seed 7
python3 tools/render.py <cue>/<name>.mid --out <cue>/<name> --gain 0.4 --reverb 0.85,0.3,1.0,0.7 \
  --ir <cue>/ir_hall.wav --wet 0.22 --dry 1.0 --tail 7 --fade 2 --polyphony 1024 --color 0x4fc3f7
```

What render.py does: FluidSynth float render per port, then the per-port stem settings, then the IR mix, then
trim to the last note plus the tail, then the fade, then -1.5 dB, then a -3 dBFS limiter, then two-pass linear
loudnorm to -14 LUFS / -1 dBTP, then a 24-bit WAV, a 320k MP3 and the waveform PNG. Every command and
measurement goes into `<name>_render.json`.

| Option | Use |
|---|---|
| `--sf2` | The SoundFont. Default: `MUSIC_TOOLKIT_SF2`, else FluidR3_GM or GeneralUser GS in the usual OS folders, then the toolkit's `soundfonts/` (`python3 tools/paths.py --soundfont` prints the one found). Name it in the README. |
| `--gain` | Synth gain. Set it so the limiter touches under 1% of samples: 0.4 for dense loud cues, about 0.27 for wide pp-fff arcs, up to 0.66 for quiet cues that never peak. Too high flattens the climax; too low and loudnorm can't reach -14 within the peak limit. |
| `--ir`, `--wet`, `--dry` | Convolution room from make_ir.py. Hall: rt60 3.4 s. Huge stone church: `--length 12 --rt60 7.0 --lf-rt60 7.6 --hf-rt60 2.4 --predelay 0.055 --er 18`. Dry rooms for chase or stealth: rt60 0.8-1.5 s. Change the room per cue too; it's part of the color. |
| `--reverb`, `--no-fs-reverb` | FluidSynth's own reverb (CC91 sends). With an IR, keep it low or turn it off so the two rooms don't blur. |
| `--extra-sf2 PATH:OFS` | Extra bank, e.g. `TimGM6mb.sf2:100` if you have it (MIDI bank 100 + program). |
| `--polyphony` | 1024 for big orchestral cues; render.py warns when held notes come near it. |
| `--stem PORT:gain=DB,wet=W,dry=D`, `--stem-fx PORT="ffmpeg chain"` | Per-port processing before the sum (synth-layer room and width, sub low-pass, guitar EQ, drive on a braam). PORT is the real port number from the track's FF 21 event; the render JSON's `stems.ports` list is positional. The chain must keep the sample rate; a change in length is padded or trimmed back. |
| `--lufs`, `--true-peak` | Target of the final loudnorm (default -14 LUFS, -1 dBTP). Keep the defaults, which the loudness check expects; change them only when the director's game or platform names its own target, and say so in the README. |
| `--keep-raw` | Keep the intermediates (`raw.wav`, `raw_ir.wav`, per-port files). analyze.py `--raw` needs them. |

**Wide-dynamic cues.** loudnorm stays linear only if its LRA target is at least the measured LRA. render.py
fixes it at 20 LU and stops with status 2 when loudnorm would go dynamic. For arcs wider than about 20 LU, use
the wide-LRA wrapper, which sets render.py's LRA target (1-50) and passes everything else through unchanged:
`python3 tools/master_lra.py --lra 30 <cue>/<name>.mid --out <cue>/<name> [render.py options]`.
Never accept dynamic loudnorm: it compresses the arc the cue was built for.

Preset choice: `python3 tools/audition.py --sf2 "$SF2" --preset 0:71:clarinet --preset 0:68:oboe
--out "$W/aud"` (`$SF2` = the soundfont `python3 tools/paths.py` prints) measures how candidate presets sound
(level, brightness, low energy, attack) before you commit to them. With a soundfont other than FluidR3_GM,
audition every preset the cue leans on: ceilings, levels and bank variations differ between soundfonts.

Clean up work folders through a guarded variable, in your commands and in agents' prompts:
`W="${MUSIC_TOOLKIT_WORK:-${TMPDIR:-/tmp}/music-toolkit}/<cue-id>"; ...; rm -rf "${W:?}"/*`. Never
`rm -rf $W/...`: an empty `W` expands to `/...`, and the unguarded form stalls agents on a permission prompt.

## 3. Modern layer in GM (synth and sound design): the default

Every modern cue carries a synth and sound-design layer beside the orchestra (SKILL.md 3B): at least a pad or
drone, sub weight, and one sound-design gesture at the form's joints. Here it is written as ordinary GM tracks
and shaped at render time; nothing else needs installing. Three habits make it work:

1. **Give the layer its own ports.** For example: orchestra and percussion on port 0, the synth layer (pads,
   drones, pulses, arps, textures) on port 1, the sub (sine and low synth bass) on port 2. render.py renders each
   port alone, so `--stem` and `--stem-fx` treat the layer apart from the orchestra.
2. **Write the motion into the MIDI.** GM synths have no filter envelopes, LFO edits or sidechain
   (instruments.md section 11 lists what works). Swells are CC11 curves, sweeps are pitch-bend ramps and
   program crossfades, ducking is a CC11 dip written after each hit, a tempo-synced delay is a second track of
   echo notes.
3. **Layer instead of trusting one preset.** One GM pad is thin; two programs an octave apart, or a pad under the
   string section, read as one big sound. A hit is a stack of drums, low brass and sub on the same tick.

**Roles** (0-based programs; `8:80` = bank 8, program 80, a variation present in FluidR3_GM; audition
variations in any other soundfont, a missing one falls back or goes silent):

| Role | GM recipe | Write it |
|---|---|---|
| Warm pad | 89 Warm Pad with 49 Strings 2 or 50 Synth Strings; 90 Polysynth for a brighter bed | chords under the strings, octaves 3-4, slow CC11 swells (89 speaks in about 0.3 s, so enter early) |
| Dark drone | 92 Bowed or 97 Soundtrack on roots and fifths, 8:80 Sine an octave below, 48 strings pp for body | octaves 1-2 (sine) and 2-3 (pad), very slow CC11 movement |
| Choir pad | 91 Choir Pad with 52 Choir Aahs low in the mix | 3-4 note chords, octaves 4-5 |
| Texture | 99 Atmosphere, 96 Rain, 100 Brightness, 88 New Age; 101 Goblins (very quiet) for unease | quiet bed, octaves 4-6, sparse notes |
| Sub swell | 8:80 Sine, one long note with a CC11 crescendo | one note across the build, C1-C2, **peaks at the note end** |
| Sub boom | 116 Taiko + kit 35/36 bass drum + a short 8:80 Sine note on the same tick, the sine bent down 2-5 semitones over the note (RPN 0 range 12) | sine at D1-A1 (26-33), hits on the downbeat |
| Impact | a sub boom + 47 Timpani low ff + crash (kit 49/57) + a short 61 Brass Section and 48 Strings ff stab, same tick (not 55 Orchestra Hit, which reads 90s) | section hits |
| Braam | 61 Brass Section + 57 Trombone + 58 Tuba + 81 Saw (62 Synth Brass alone reads 80s), root-5th-8ve, fff, a fast CC11 swell into each hit; on its own port with `asoftclip` for grit | octaves 2-3, 2-6 beats |
| Riser | 95 Sweep or 81 Saw with a CC11 crescendo and a pitch-bend ramp up (RPN 0 range 12) over 2-4 bars, plus a snare or suspended-cymbal roll crescendo | one note over the build, **peaks at the downbeat** |
| Reversed swell | 119 Reverse Cymbal, plus a pad chord with a fast CC11 crescendo that cuts dead on the downbeat | 2-4 beats, **ends exactly at the downbeat** |
| Pulse ostinato | 38/39 Synth Bass or 81 Saw, short notes; 8:80 Sine an octave below under E2 | 8ths/16ths, octaves 1-2; duck it from the booms |
| Growl bass | 87 Bass+Lead or 39 Synth Bass 2, 29 Overdriven Guitar an octave up, `asoftclip` on its port | action 8ths, octaves 1-2 |
| Arp | 81 Saw, 80 Square, 98 Crystal or 108 Kalimba, note length 60-80 %; the delay is a second track 3/16 later at -12 velocity, panned opposite | 16ths, octaves 4-5 |
| Ticking clock | 115 Woodblock, or kit 76/77 wood blocks and 37 side stick | 8ths or 16ths, alternate two pitches |
| Low piano | 0 Piano in low octaves with 89 Warm Pad under it and 8:80 Sine an octave below | single ominous notes and octaves |

119 Reverse Cymbal swells over a fixed time in the sample, whatever the note length. Render it once with
`tools/audition.py`, find where the swell peaks, and start the note that far before the downbeat; end it on the
downbeat.

**Ducking, written into the MIDI.** At each boom or impact, drop the pulse's and the pads' CC11 to about
0.63 of its current value (127 -> 80, about -8 dB on FluidSynth's curve: CC11 90 = -6 dB, 64 = -12 dB) and bring
it back over 200-250 ms. Dip the orchestra's sustained tracks to about 0.87 (127 -> 110, about -2.5 dB). Scale
the dip from the curve the phrase already has rather than writing a flat value over it.

**Render options for the layer** (port numbers as in the example above):

```
python3 tools/render.py <cue>/<name>.mid --out <cue>/<name> --ir <cue>/ir_hall.wav --wet 0.22 --dry 1.0 \
  --stem 1:gain=-1,wet=0.35,dry=0.9 --stem-fx 1="highpass=f=60,stereowiden=delay=12:feedback=0.2:crossfeed=0.3:drymix=0.8" \
  --stem 2:wet=0.0,dry=1.0 --stem-fx 2="lowpass=f=120" \
  --gain 0.4 --tail 6 --fade 2.5 --polyphony 1024
```

- Synth layer (port 1): more room than the orchestra (`wet` 0.3-0.4) so it sits behind and around it, a
  high-pass at 50-80 Hz so it leaves the low end to the sub, `stereowiden` or `extrastereo=m=1.3` for width.
- Sub (port 2): dry (`wet=0`), low-passed at 100-140 Hz, mono in effect. Keep its level so the sub is felt, not
  heard as a note: start around the cellos' level and check solo.py's energy share.
- Grit on a braam or growl bass port: `asoftclip=type=tanh`, after a high-pass. Keep port chains static (EQ,
  drive, width) and write motion over time into the MIDI, where the spec check and the loop seam can see it.
- An arc of sound design for a long build into a massive climax: a riser and a reversed swell both end on the
  downbeat of the big section with a sub swell under them; that downbeat gets impact + sub boom + braam
  together; the pulse and pads duck 6-8 dB from the boom and the orchestra 2-3 dB; most of the layer drops out
  for a bar before the hit (a pre-hit drop).
- Check the layer like any track: solo.py renders each one alone (shares, SILENT, HOT), and the render JSON's
  `stems` block shows each port's level.

## 3c. Rock and metal guitars in GM

For metal, metalcore, rock or djent cues, write the same parts a guitarist would play and make GM carry them:

- One track per part: rhythm L, rhythm R (a double), lead, clean. GM 30 Distortion for rhythm and lead, with 29
  Overdriven layered quietly for crunch and 28 Muted under the chugs for thump; 27 Clean or 26 Jazz for cleans.
- Real voicings: power chords root+5th(+8ve) in E2-A3 on 30 (full triads distort into mud), open add9s on
  cleans. Drop D low string D2 38; 7-string or drop B: B1 35; drop A: A1 33.
- Chugs as short low notes (40-70 % of the step), accents at velocity 118-127, everything on a 16th grid.
- Strum by hand: stagger the notes of a chord 10-25 ticks low-to-high on downstrokes, high-to-low and 10-20
  velocity softer on upstrokes (instruments.md section 9).
- Double-tracking: write the second rhythm track as its own take, not a copy: onsets 10-20 ms later with a few
  ticks of independent jitter, velocities a few points different, panned hard opposite (CC10 0 and 127).
- Put the guitars on their own port and cut them like a real rhythm tone, out of the snare's 2-5 kHz, for
  example `--stem-fx 1="highpass=f=80,equalizer=f=3600:t=q:w=1.5:g=-4,lowpass=f=9000"`.
- Leads: one track, centre, with pitch-bend vibrato and bends (instruments.md section 9) and more room (`wet`)
  than the rhythm guitars.

## 4. SNES 16-bit

A Python model of the S-DSP (`tools/snes/`, spec in `tools/snes/SPEC.md`): 8 voices, BRR samples in 64 KB of
sound RAM shared with the echo buffer, ADSR or GAIN envelopes, echo with an 8-tap FIR, a noise generator and
pitch bend. It needs only FluidSynth and the soundfont (for the samples). Build a cue in these steps (if
`examples/` holds an SNES example, copy its pattern; `tools/snes/SPEC.md` has the details):

1. `ARRANGEMENT.md`: the note-for-note spec. What each of V1-V8 plays per section, which instrument a voice
   switches to, voice-stealing rules for accents, and what is left out.
2. `score.py` writes an 8-track MIDI. Each track is one hardware voice and is monophonic. Pitched notes go on
   channels 1-7, drum hits on channel 10 from any voice, and no more than 8 notes sound at once. Chords become
   arpeggios. CC68 gives legato pitch changes without re-keying, CC11 becomes driver volume slides, and pitch
   bend needs an RPN 0 range.
3. `bank_spec.json` lists the samples (tonal, tail or oneshot, rendered from soundfont presets).
   `python3 tools/snes/bank.py <cue>/bank_spec.json --out <cue>/bank` builds them and fails if the samples
   run into the echo buffer or past 64 KB.
4. `snes_song.json` holds the instruments (sample, ADSR/GAIN, release, volume, echo on/off, vibrato) and the
   DSP settings (echo delay, feedback, FIR, master volume).
5. Render and master:
   ```
   python3 tools/snes/render.py <cue>/<name>.mid --song <cue>/snes_song.json --out <cue>/<name> [--stems <cue>/stems]
   python3 tools/snes/master.py <cue>/<name>_32k.wav --out <cue>/<name> --fade 2 --lra 20 --color 0x...
   ```
   master.py fails unless the result lands at -14.0 +/- 0.2 LUFS and at most -1.0 dBTP. Raise `--lra` (up to 50)
   for wide arcs so loudnorm stays linear.
6. Check the render JSON for voice counts and DSP clamp counts (they should be 0), and `voice_steals.txt`.
   The renderer's own tests: `python3 -m unittest tools/snes/test_snes.py tools/snes/test_brr.py`.

An 8-voice range is narrower than the orchestral one (30 LU against 48 for the same arc), because each voice
has a 7-bit volume register. Plan the energy map for it.

## 5. Pure MIDI

General MIDI only, named tracks, one program per track at tick 0 (or deliberate program changes), drums on
channel 10, the channel budget stated in the brief (e.g. 8 channels for SNES-style GM). Render a FluidSynth
preview anyway: the loudness, arc, solo and seam checks still apply, and the director will listen to the MP3.

## 6. Measuring

```
python3 tools/analyze.py <cue>/<name>.wav <cue>/<name>.mid --raw <cue>/raw_ir.wav --json "$W/an.json"
python3 tools/barlufs.py <cue>/<name>.wav <cue>/<name>.mid --png <cue>/<name>_loudness.png --json "$W/bars.json" [--climax N]
python3 tools/solo.py <cue>/<name>.mid --gain <same as master> --reverb 0.85,0.3,1.0,0.7 --polyphony 1024
python3 tools/flowstats.py <cue>/<name>.mid --tracks "Name,Name"
python3 tools/harmony_audit.py <cue>/<name>.mid --key C:minor --melody "Name,Name" --json "$W/harm.json"
python3 tools/catalog.py check <cue>/entry.json --midi <cue>/<name>.mid
```

- **analyze.py**: integrated loudness, LRA, true peak, clipped samples, sections from the markers, loudest
  moments, the loop check (RMS of the 2 s before the loop end and before the loop start), and limiter activity
  (with `--raw`; use `raw_ir.wav` when an IR was mixed, `raw.wav` otherwise; render with `--keep-raw`, or
  render.py deletes them).
- **barlufs.py**: short-term loudness per bar and per section, and the four arc checks for a long build.
  `--climax N` names the climax section when it isn't the loudest. The PNG is the loudness deliverable.
- **solo.py**: each track rendered alone. Flags: SILENT, HOT, WARN (FluidSynth printed a warning), VOICES.
  FluidSynth 2.3.4 prints no missing-preset warning without `-v`, so also confirm unusual bank:program choices
  with audition.py. Energy shares show who dominates; a melody under a few percent is probably buried.
  It keeps its big WAVs in a RAM folder when it can (`--tmpdir DIR` picks another folder).
- **flowstats.py**: legato, re-strikes, humanizing, CC11 and pedal activity (targets in flow-and-builds.md).
  For the breath-and-bow rule it shows CC11 movement per line; the CC1 vibrato and the bend scoops are checked
  in the spec check (section 7), since flowstats doesn't count them.
- **harmony_audit.py**: per beat bass, chord, Roman numeral, melody; flags UNRESOLVED-NCT, EXPOSED-CLASH,
  DOUBLING-CLASH, CROSS-RELATION, LOW-MUD, PARALLEL, and per phrase SURPRISE-BUDGET, NO-BACKBONE,
  ODD-PROGRESSION, then the 10 worst moments. Its chord labels are estimates; the auditor sub-agent judges
  them. Always pass `--key` and `--melody` (without `--melody` it can pick a gong or timpani as the tune), and
  `--exclude` bells used as gongs or other unpitched-in-practice tracks. `--only-flags` shortens the table.
  Triage: DOUBLING-CLASH and UNRESOLVED-NCT are almost never intended, so fix each one. SURPRISE-BUDGET and
  NO-BACKBONE show where the harmony gets "odd". EXPOSED-CLASH and LOW-MUD fire on every deliberate pedal and
  b9 voicing (a dense cue can show a couple of hundred), so review the worst ones and justify the deliberate
  ones as a group. A rising DOUBLING-CLASH count is what listeners hear as odd harmony.
- **catalog.py check**: the signature check (anti-sameness.md).

## 6a. Loop output (every looping track)

A game loops the file from its loop start to its loop end forever, so the wrap must not click, jump in level or
cut off the reverb. The score already hides the seam (flow-and-builds.md section 11: the last loop bar copies
the bar before the loop start). `tools/loopxfade.py` then cuts the loop out of the master and crossfades the wrap:
the audio rendered just past the loop end (the reverb tail and any bars written after it) fades out with cos
over the loop's first 3.5 s while the loop head fades in with sin, so the end's ring carries into the start. The
curves are scaled by how alike the two sides are, so the level stays steady whether they match or not.

```
python3 tools/loopxfade.py <cue>/<name>.wav --mid <cue>/<name>.mid --out <cue>/<name>-loop.wav \
  --seam-check "$W/<name>-seam-check.wav" --strict --json > "$W/loop.json"
ffmpeg -y -i <cue>/<name>-loop.wav -codec:a libmp3lame -b:a 320k <cue>/<name>-loop.mp3
ffmpeg -y -i "$W/<name>-seam-check.wav" -codec:a libmp3lame -b:a 320k <cue>/<name>-seam-check.mp3
```

- **Loop points** come from the MIDI's "loop start" and "loop end" markers (`--mid`), or `--start S --end E` in
  seconds. The input is the master WAV render.py wrote, which starts at MIDI time 0.
- **Write bars after the loop end.** For the best seam, the MIDI keeps playing past the loop end for at least the
  crossfade length (2 bars or 4 s, whichever is longer): a copy of the loop's first bars, so the tail is the
  loop head with the end's reverb ringing into it. A cue with an ending can put the ending after those copied
  bars (a straight play-through then hears the loop's opening once more before the ending, as in
  `examples/dawn-road`), or score.py can also write a loop-source MIDI (`<name>_loopsrc.mid`) with the copied bars
  in place of the ending, rendered with the same options for loopxfade.py. With less than 3.5 s after the
  loop end, the tool falls back to overlapping the loop's own last 3.5 s onto its start (method "overlap", a loop
  3.5 s shorter) and says so; write the bars instead.
- **`--xfade`** 3-4 s (default 3.5). Shorter only for a loop under about 15 s.
- **Pass** (`--strict` exits 1 on a fail): the RMS of the 2 s before the wrap and the 2 s after it within 0.5 dB,
  and the sample step at the wrap no larger than the 99.9th percentile of the loop's own steps. On a fail, fix
  the score (a level change across the seam, a note sounding across the boundary, automation that doesn't
  return) rather than the crossfade.
- **Listen to the seam-check clip** (the loop's last 10 s and first 10 s, the wrap at 10.000 s) before you call it
  done, and deliver it as `<name>-seam-check.mp3`.
- Deliver `<name>-loop.wav` for the game (WAV or OGG loop sample-accurately; MP3 adds encoder padding at the
  start) and `<name>-loop.mp3` for listening. Give the README the loop length in seconds and in samples, and the
  RMS difference and wrap step from the report.

## 6b. Ear check (optional: only when `tools/ear` and its models are installed)

The measurements can't hear era: a cue can pass all of them and still sound like early-90s game MIDI. The ear
tools listen. If `tools/ear/` is in the toolkit and its models are installed (`tools/ear/README.md` says how),
run it on the final MP3 with the cue's style reference sentence from the brief:

```
python3 tools/ear/listen.py <cue>/<name>.mp3 --style "<style reference sentence>" --json "$W/ear.json"
```

About 1.5 min, CPU only (it never touches a GPU; the critic model holds about 20 GB of RAM while it runs). With
less memory, or without the critic model, add `--no-critic` (CLAP and AST only, about 30 s) and say the critic's
view is missing. Without the ear tools, skip this step, do the era check in words (SKILL.md 3B) with extra care,
and tell the director the ear check is open. It prints: what the critic says it sounds like (genre,
instruments, production era, sound source), the closest styles from CLAP and where the target ranks, the CLAP
era index, AST tags (genre, instruments, mood, role, drum confidence), then flags and a verdict. A calibration
file (`--calibration FILE`, format in tools/ear/README.md) is optional: without it the two calibrated flags
(READS AS DATED, READS AS DATED MIDI) are off and styles are ranked by raw similarity; everything else works.

- **SOUNDS LIKE GM/SOUNDFONT** (the critic hears General MIDI / soundfont sound or calls it dated), **READS AS
  16-BIT** (critic or CLAP; ignored when the brief asks for retro), **OFF-STYLE** (the target ranks below 3rd and
  more than 1 z behind, or the critic says no), **DRUMS BURIED** (the critic's mix notes; cross-check with
  solo.py's energy shares) and, with a calibration file, **READS AS DATED** (a calibrated number on the dated
  side of its line): verdict REVISE.
  Lines marked "(note)" are weak signals and don't block. Revise the orchestration or the render (low-end
  weight, layered modern percussion, the synth and sound-design layer of section 3, a modern harmonic idiom; see
  interpretation.md's era check), re-render, and run the ear check again. Don't send it to the director until
  the verdict is PASS, or say plainly which flag you kept and why. This toolkit renders through a GM soundfont,
  so SOUNDS LIKE GM/SOUNDFONT can stay even on a well-written cue: keep it, name it, and fix every other flag.
- **MIX** lines are the critic's own mix notes. Listen for them in the numbers (solo shares, band balance) and
  fix what is real.
- Put the verdict and the flags in the README's "How it differs" section.

Limits (details in tools/ear/README.md): no ear hears "dated" the way a person does, and the critic's answers
vary from run to run. So the ear catches the obvious (16-bit, GM soundfont, theme-tune fanfare, clear
style misses), and the era check in words (SKILL.md section 3B) still matters. Treat PASS as "no ear objects",
not as proof the cue sounds modern.

## 7. Sub-agent prompts

Give each sub-agent exact files and forbid commits; use your strongest model and effort for them. Fill in
`<root>` (the toolkit root) and `<cue-id>` before you send a prompt. If you can't spawn agents, give these
prompts to whoever runs the session.

**Coder (transcribe the spec):**
> Transcribe `<root>/cues/<cue-id>/SPEC.md` into `<root>/cues/<cue-id>/score.py` exactly: every note, velocity,
> duration, CC, pitch bend, program, tempo, time signature, marker and port as the spec gives them, nothing
> added. Standard library plus `tools/midifile.py` only; house helpers as in `<root>/examples/dawn-road/score.py`;
> from `<root>`, `python3 -I cues/<cue-id>/score.py` writes `<name>.mid` next to it. Where the spec is ambiguous,
> stop and list the questions instead of guessing. Don't commit or touch other files. Report the note count per
> track and anything you had to interpret.

**Spec checker (independent):**
> Check `<root>/cues/<cue-id>/<name>.mid` against `<root>/cues/<cue-id>/SPEC.md` note for note. Do NOT read
> score.py or any tool that wrote the MIDI. Expand the spec with your own code into an expected event list,
> parse the MIDI with your own parser, and diff every note (start, end, pitch, velocity), CC, pitch bend,
> program change, tempo, time signature, marker, track name, channel and port. Also confirm the breath-and-bow
> rule on every sustained wind, bowed or voice note the spec marks: a CC11 swell, CC1 vibrato starting 0.3-0.6 s
> in on notes over about a beat, and a 15-30 cent bend scoop over 80-140 ms with the channel's RPN 0 range set.
> Report the mismatch count with each mismatch listed, and prove the check isn't vacuous (deliberately perturb
> your expansion and show it finds the change). Don't edit any project file.

**Harmonic auditor:**
> Audit the harmony of `<root>/cues/<cue-id>/<name>.mid` (brief and intended harmony in the SPEC.md beside it).
> From `<root>`, run `python3 tools/harmony_audit.py cues/<cue-id>/<name>.mid --key <key> --melody "<tracks>"`
> as raw data, then do your own Roman-numeral (or modal) analysis of every bar from the MIDI. Flag: phrases with
> no clear backbone (tonic, predominant, dominant, or a clear modal center); chromatic events that aren't
> prepared by common tones or half-step voice leading, aren't at a structural point, or aren't resolved; more
> surprise than the brief's dial allows (default about one per phrase); melody against chord clashes (unresolved
> m2/m9 in exposed voices); ornamented lines clashing with plain doublings; cross-relations; muddy low intervals.
> For each, give the bar, beat, tracks, notes, why it's a problem, and a concrete fix. Don't edit any project file.

The composer fixes each flag, or justifies it in the README's "Harmonic audit" section (bar, what it is, why
it stays).

## 8. README template

```
# <Title>
<One line: function in the game, the feel in plain words.> An original composition for <project>, <date>.
<Key and mode>, <tempo map>, <meter(s)>, <bars> bars, <m:ss>.

## Brief            (the cue brief table, short, with the style reference sentence)
## Story and function map
| Bars | Start | Section | What happens (music and game) | Energy plan | Measured (integrated / loudest ST) |
## Game loop        (bars, seconds, samples at 48 kHz, how the seam is made, the measured seam, the crossfade and seam-check result)
## How it differs   (taste fit and era check, then the catalog check: nearest cues and the axes that differ)
## Harmonic audit   (flags fixed; flags kept, with reasons)
## Master           (soundfont and room used, length, LUFS, dBTP, LRA, clipped, limiter activity, solo-check result, flow stats)
## Files
## Rebuild          (every command, in order)
## How it was checked (spec check, harmonic audit, measurements)
```

## 9. Save (and commit, if the cues are in git)

The cue folder holds everything; the toolkit keeps users' cues out of its own git (`cues/` is ignored). If the
director keeps cues in a git repo of their own:
1. Add the cue's big or rebuildable files to `.gitignore` under a heading for the cue: `<cue>/raw*.wav`,
   `<cue>/ir_*.wav`, `<cue>/<name>.wav`, `<cue>/<name>-loop.wav`, `<cue>/*_32k.wav`, `<cue>/stems/`,
   `<cue>/bank/preview/`, `<cue>/<name>_port*.mid`, `<cue>/*_extra_sf2.cmd`.
2. `git add` each file by name (`git add <cue>/score.py <cue>/SPEC.md ...`, plus `.gitignore` and the catalog files
   if they live in that repo). Never `git add -A` or `git add .`.
3. `git commit -m "Add <Title>, <one-line description>"`. Don't push unless the director asks.
