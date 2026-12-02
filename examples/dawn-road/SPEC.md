# Dawn Road: spec

## Brief

A calm exploration loop for walking an open road at first light. Hopeful, unhurried, a little wistful. It should
sit under play for minutes without tiring the ear, so it stays at one gentle level (no build, no climax) and the
wrap must be inaudible.

- Function: exploration loop with a short intro and a soft ending for a straight play-through.
- Key and tempo: D major, 96 bpm, 4/4. 21 bars, 52.5 s of music plus a 4 s reverb tail.
- Instruments (General MIDI): Flute (73, melody), String Ensemble 1 (48, pad), Orchestral Harp (46, eighth-note
  arpeggios), Cello (42, bass).
- Loudness: the default master, -14 LUFS integrated, -1 dBTP ceiling.

## Form

| Bars | Seconds | Section | What happens |
|---|---|---|---|
| 1-2 | 0-5 | intro | harp, pad and cello on D; the flute's pickup E-F#-G over A7 in bar 2 |
| 3-10 | 5-25 | A (loop start at bar 3) | the motif and its answer, ending on a half cadence (bar 10, A) |
| 11-17 | 25-42.5 | B | the line lifts to B5; cello in half notes; G minor (borrowed iv) in bar 17 |
| 18 | 42.5-45 | lead-in | an exact copy of bar 2, so the loop ends the way it began |
| 19-20 | 45-50 | after the loop end | an exact copy of bars 3-4, for the loop crossfade |
| 21 | 50-53.75 | ending | a held D major chord fading out (only heard in a straight play-through) |

Loop: 5.000 s to 45.000 s (240000 to 2160000 samples at 48 kHz), 40 s long. Conductor markers "loop start" (bar 3)
and "loop end" (bar 19).

## Motif

A rising three-note pickup (E5, F#5, G5 over A7) that settles on a held F#5, then falls by step (E5, D5, C#5) to a
held B4 over B minor. Phrase A reaches higher the second time (F#5, A5) and peaks on B5. Phrase B starts on that B5 and
walks down through the chords, then darkens on Bb4 over G minor before the pickup returns.

## Harmony

One chord per bar:

```
intro  | D     | A7    |
A      | D     | Bm    | G     | A     | D     | Bm    | Em    | A     |
B      | G     | A     | F#m   | Bm    | Em    | G     | Gm    | A7    |
after  | D     | Bm    | D (ending, held)
```

Diatonic except the borrowed G minor in bar 17. `tools/harmony_audit.py` reports no flags with
`--key D:major --melody Flute --bass Cello --exclude Harp`.

## Expression

- CC11 breath swells on every sustained flute, string and cello note (in at about 72-78, up to about 100-108 at
  40% of the note, easing back to about 85).
- Delayed CC1 vibrato on flute notes of two beats or more: none for the first 0.4 s, then rising over 0.6 s.
- Small pitch-bend scoops (22 cents, about 0.15 s) into four flute notes; RPN 0 sets a 2-semitone range first.
- Light, seeded timing and velocity humanization, except in the seam bars (2-4 and their copies 18-20).
- Legato overlaps where a line changes pitch; nothing sounds across the loop start or the loop end.
