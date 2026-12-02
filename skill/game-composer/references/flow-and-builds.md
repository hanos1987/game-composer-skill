# Flow, phrasing, builds and loop seams

How to make notes move like players, and how to make a cue arrive. The numbers come from a stiff first draft
and its flow revision, measured with `tools/flowstats.py`. Flow means voice leading, legato and phrasing.

Contents: 1 What stiff MIDI looks like · 2 Voice-led chords · 3 Legato · 4 Phrasing: breath and bow, CC11 and velocity ·
5 Timing · 6 Piano pedal · 7 Ornaments and doublings · 8 Transitions and hand-offs · 9 Energy maps ·
10 Builds and climaxes · 11 Loop seams · 12 Flow targets

## 1. What stiff MIDI looks like

Measured on a stiff first draft:
- Every melody note was `dur * 0.97`: a 30-100 ms gap before each next note, 0% overlaps.
- Chords struck as blocks at every change, so held common tones were re-attacked: 30% re-strikes.
- A square melody: on-the-beat half and quarter notes, the same rhythm in all five statements, no pickups.
- CC11 as long linear ramps only (24 turning points in 278 s), one velocity per phrase, every onset on the grid.
- Every section's parts started together on its first downbeat.

Any one of these makes a mockup sound like a sequencer. Fix all of them by writing, not by post-processing.

## 2. Voice-led chords

- Write each chord part (strings, choir, pads, organ, brass pads) as 3-5 independent lines, not chord blocks.
  Hold common tones across changes (a tone held 2-4 bars is normal), move the other voices by the smallest step,
  and avoid parallel fifths and octaves between the outer voices.
- Use suspensions that resolve: keep a tone from the previous chord over the bar line, then step down into the
  new chord (4-3, 9-8, 7-6). They create the ache people call raw emotion.
- Spacing: wide below (octaves and fifths under C3), close above. No thirds below about C3 (the low-interval
  table is in theory.md).
- A line that keeps a pitch keeps the note sounding: one long note, not repeated attacks. Re-strike only on
  purpose (an accent, a new phrase).

## 3. Legato

- Sustained lines (strings, winds, brass, choir, pads, organ) overlap each note into the next by 24-60 ticks at
  PPQ 480, about 50-130 ms at slow tempos. At fast tempos use less (10-30 ticks) so lines don't smear.
- Same-pitch repeats can't overlap on one channel (the note-off kills the new note). End the first note 5-10
  ticks before the repeat.
- Detached is a choice: staccato as about 40-50% of the note value, marcato as about 70% with a higher velocity.
  Don't let 0.97 gates be the default.
- On the SNES driver, legato pitch changes without re-keying use CC68 (`tools/snes/driver.py`).

## 4. Phrasing: breath and bow, CC11 and velocity

- **Breath and bow (wind, bowed and voice sustains).** Every sustained wind, bowed or voice note gets all three:
  - a CC11 breath curve: a soft fade-in over 150-400 ms as the breath builds, a swell mid-note toward the
    phrase's high point, a gentle taper on release (points every 20-40 ms in the fade-in);
  - subtle CC1 vibrato, delayed 0.3-0.6 s after onset, on notes over about a beat: ramp CC1 from 0 to 20-50
    (gentle; 127 is about 72 cents peak-to-peak on a FluidR3 flute) and back to 0 before the next onset, so each
    note starts straight;
  - a pitch-bend scoop of 15-30 cents over 80-140 ms from onset: with the default RPN 0 range of 2 semitones,
    1 cent is about 41 bend units, so start 600-1200 units below centre (8192) and reach centre in 4-6 steps.

  Bend and CC1 act on the whole channel. Give a scooped line its own channel; a section chord on one channel
  scoops together, which suits a section entry but not inner voices moving on their own. If the instrument still
  sounds keyboard-triggered (flute, pan flute and shakuhachi presets often do), add a breath-chiff: a quiet note
  of roughly 20-60 ms on GM 121 Breath Noise at each onset, on its own channel under the line; on its own port,
  high-pass it (`--stem-fx N="highpass=f=1500"`) so it reads as air, not hiss. Check the preset responds to
  CC11, CC1 and bend before relying on them (instruments.md section 1; solo-render the line).
- **CC11 (expression)** shapes the inside of phrases: swell toward the phrase's high point (the longest or
  highest note) and taper at its end. Send it every 1/8 to 1/4 beat during a swell. Each sustained line gets its
  own curve; let sections of the orchestra breathe together at phrase ends.
- **CC7 (volume)** stays fixed as the mix level; don't automate it for phrasing.
- **Velocity** is the attack: strongest on beat 1, next on the middle of the bar, lighter off the beat, accents
  at phrase peaks. Add a small fixed jitter (+/-3) so repeated notes aren't identical.
- **CC1 (modulation)** adds LFO vibrato in FluidSynth. Use it delayed and gentle, as in the breath-and-bow rule,
  and test it in a solo render.
- Large dynamic arcs (a 40-bar build) come from orchestration and velocity ranges. CC11 adds the phrase-level
  breathing on top.

## 5. Timing

- Move every onset by a fixed pseudo-random 2-3 ticks either way (about 4-7 ms), seeded so renders are
  reproducible, so that doubled parts don't start on the same sample.
- Never humanize the loop-seam bars (the bar before the loop start, the last loop bar, and the downbeats after
  them). They must be identical.
- Mechanical or industrial cues may stay quantized on purpose. Say so in SPEC.md.
- Rubato is written into the tempo map (small tempo changes per bar or beat), not into note positions.

## 6. Piano pedal

- Legato pedalling: pedal up (CC64 0) just after each chord change, down (CC64 127) 30-60 ticks later, so the
  old chord clears and the new one sustains.
- Roll big chords low to high over 10-30 ticks.
- Keep the pedal off in fast staccato passages and in very low clusters, unless the mud is the point.

## 7. Ornaments and doublings

Progressions can sound odd and unexpected even when every chord is right. One cause: an ornamented theme
(pickups, turns, early arrivals, notes tied over the bar line) sounding against plain doublings of the same
theme and against held chords, making passing semitone clashes.

- If a theme is ornamented, every doubling plays the same ornament, or the doubling rests through it.
- An early arrival (anticipation) of a note that belongs to the next chord must not sit against a held tone
  a semitone away for more than a short passing moment in an exposed voice.
- After writing, run `tools/harmony_audit.py`. DOUBLING-CLASH and EXPOSED-CLASH flags are how this shows up.
  Typical worst cases: an anticipated A-flat, tied over the bar line, against chord tops still holding G, and a
  piano's plain G7 topped by F against strings holding G. The voice-led parts were right; the plain parts
  underneath hadn't been re-voiced to match them.
- When you re-voice a melody or an inner line, re-check every part that doubles or harmonizes it at that moment,
  piano and pads included.

## 8. Transitions and hand-offs

- Each new statement of a theme enters on a pickup while the last is still sounding (the new instrument's
  first note under the old one's last).
- Answer phrases across sections and registers (a line in the horns answered an octave up in the strings).
- Lead into section starts with something moving: a timpani or snare roll, a string run, a triplet pickup in
  several sections, a reverse cymbal, a choir breath. Vary the device from section to section.
- Stagger section entrances: not everything on beat 1 of the new section; some parts arrive a beat early or
  late.
- In a loop, the pickup into the loop start is also written in the last loop bar, so the jump back has the
  same lead-in.

## 9. Energy maps

Before writing notes, write an energy value 0-10 for every section (or every 4 bars) in SPEC.md, plus what
carries each rise (register, color, rhythm, harmony, texture). After the render, compare it with the per-bar
loudness from `tools/barlufs.py --json`: the section ranks of planned energy and measured short-term
loudness should agree (Spearman of about 0.8 or more), and the planned peak must be the measured peak.
Loudness isn't the only carrier of energy. A section planned at 8 through rhythm alone may measure quieter;
say so in the README rather than pushing its level.

## 10. Builds and climaxes

The shape comes from the brief and the catalog (many shapes and build routes are in form-orchestration.md).
When the cue does build to a climax, these targets come from builds that worked:

- **Earn it.** Save the top register, at least one color (trumpets, high choir, organ, a guitar) and the last
  6-10 dB for the climax. If everything is already playing at bar 30, nothing is left to arrive.
- **Measurable build.** `tools/barlufs.py` checks a long build: near-monotonic per-bar loudness up to the climax
  (Spearman 0.9 or more, at most 2 bars dipping more than 1 LU below the running maximum), the climax at least
  4 LU above every earlier section, the loudest bar inside the climax, and a fall after it. A strong long build
  measured +48 LU from start to peak and stood 5.8 LU clear.
- **Master gain.** A wide arc needs a low synth gain (0.27 there; 0.66 flattened its climax to 1.8 LU) and
  loudnorm in linear mode (the wide-LRA wrapper, engineering.md section 2). The limiter should touch under 1% of
  samples. If it works harder, lower `--gain`.
- **Pre-hit drop.** A bar of near silence, a cut to one voice or a held breath before the climax makes it hit
  harder than adding more.
- **Length.** For a 3-5 minute cue, a 12-16 bar climax at slow tempo. For a 60-90 s loop, a 4-8 bar peak
  or none. A climax every loop pass tires the player.
- **After the peak.** A real come-down, or a cut. Don't fade a climax gradually unless the story is
  exhaustion.
- **Non-build shapes.** Use barlufs' tables, not its PASS/FAIL arc checks, and compare with the energy map: the
  quiet parts sit well below the whole cue, the build part rises outside its designed dips, the climax is the
  loudest part, and the parts after it fall.

## 11. Loop seams

- Mark the loop with conductor-track markers whose text contains "loop start" and "loop end". analyze.py and
  barlufs read them.
- Write the last loop bar as an exact copy of the bar before the loop start, on every track, with no note
  sounding across either boundary. Don't humanize those bars.
- Reverb carries over: what rings into the loop end must match what rings into the loop start. Measured on the
  master, the 2 s before the loop end and the 2 s before the loop start should agree within 0.5 dB RMS.
- Any time-varying render processing (a `volume` expression in a `--stem-fx` chain, say) must also return to
  the pre-loop values before the loop end.
- Give the README the loop points in seconds and in samples at 48 kHz.
- **Standard loop output (every looping game track).** Beyond the exact copy above, deliver the seamless loop as
  an equal-power crossfade of 3-4 s (`tools/loopxfade.py`, default 3.5 s): the audio rendered past the loop end
  fades out with cos while the loop's first seconds fade in with sin, summed at the seam. So the render it is cut
  from needs at least 2 bars (or 4 s) after the loop end that repeat the loop's first bars (before the ending,
  if the cue has one; `examples/dawn-road` does this); the crossfade then joins the same music with the end's
  reverb still ringing. Then cut a 20 s seam-check clip around the wrap point. Pass the
  seam-check: the RMS on both sides within 0.5 dB, and no audible step (the sample difference at the wrap no
  larger than the track's own typical step). Commands: engineering.md section 6a.
- After the loop end, an ending (stinger or coda) is for when the fight or scene is over.

## 12. Flow targets

Run `python3 tools/flowstats.py <cue>/<name>.mid --tracks "<melody and sustained tracks>"`. With
`--compare` it reports two files side by side.

| Metric (melody and sustained lines) | Stiff draft | Flow target |
|---|---:|---:|
| Pairs that overlap (legato) | 0% | above 90% |
| Pairs with a real gap | 50% | under 2% (unless detached on purpose) |
| Notes re-striking a pitch already sounding | 20-30% | under 5% |
| Onsets off the 1/32 grid | 0% | most (humanized), except seam bars |
| CC11 turning points | about 1 per section | at least 1 per phrase per sustained line |
| Piano CC64 presses | 0 | one per chord change where the piano sustains |
