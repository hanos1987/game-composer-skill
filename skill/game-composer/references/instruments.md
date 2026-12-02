# Instruments: ranges, idioms, GM fakes, SNES voices

Reference for choosing instruments, checking ranges and writing parts that play (and render) well.
All pitches are **sounding** MIDI numbers with C4 = 60 unless marked "written". GM program numbers are
**0-based** (the byte you send in a program change). Ticks assume **PPQ 480** (quarter 480, 8th 240, 16th 120,
32nd 60, 8th triplet 160, 16th triplet 80).

## Contents
1. How to use this file + range cheat sheet
2. Strings (violin, viola, cello, contrabass, sections, harp, techniques)
3. Woodwinds (piccolo to contrabassoon, saxophones)
4. Brass (horn, trumpet, trombones, tuba, euphonium, cimbasso, mutes, balance)
5. Orchestral percussion (timpani, drums, cymbals, tam-tam, mallets)
6. Choir
7. Pipe organ
8. Piano and keys
9. Band (guitars, bass, drum kit, GM drum map, grooves)
10. World instruments and percussion
11. Synths
12. SNES voices (S-DSP)
13. GM program table 0-127 (FluidR3_GM verdicts)
14. Pairing and doubling table

---

## 1. How to use this file

- Find the instrument, check the range against the cheat sheet, then read its row for idiom and the GM fake.
- **Real range beats synth range.** FluidSynth stretches every preset down to C0 and will happily play a flute
  at C2; it sounds fake. Stay inside the real range below. Several FluidR3 presets also go **silent above a
  ceiling** (measured, table in section 13): e.g. 43 Contrabass above G#3, 58 Tuba above B4, 19 Church Organ above C7.
- **Articulations in GM = separate tracks/programs.** No keyswitches. Sustain, tremolo (44), pizzicato (45) and
  muted brass (59) are different programs, so put each on its own channel.
- **Measured FluidSynth 2.3.4 + FluidR3 control behaviour** (house tests, 2026-11-17):

| Control | Works? | What it does |
|---|---|---|
| Velocity | yes | Mostly level: 127 -> 80 is about -8 dB, 127 -> 40 about -20 dB. Brightness barely changes (trumpet darkens a little). |
| CC7 volume / CC11 expression | yes | Both attenuate; CC11 curve: 90 = -6 dB, 64 = -12 dB, 32 = -24 dB. Use CC11 for swells, CC7 for track balance. |
| CC1 mod wheel | yes | Adds LFO vibrato: 127 gave ~72 cents peak-to-peak on flute (vs ~25 from the sample alone). 20-50 = gentle. |
| Pitch bend + RPN 0 | yes | CC101=0, CC100=0, CC6=semitones, CC38=cents. +12 range verified. Default range 2. |
| CC64 sustain / CC66 sostenuto | yes | Standard piano pedals. |
| CC65 + CC5/CC37 portamento | yes, legato only | Glides only when notes **overlap**. Time in ms ~= CC5*128 + CC37 (CC5=5 -> ~0.6 s/octave). For short glides use CC5=0, CC37=40-120. |
| CC10 pan, CC91 reverb, CC93 chorus | yes | Sends to FluidSynth's own reverb/chorus (render.py may also add an IR). |
| CC74 brightness | **no** | No audible change on any program tested (81, 48, 89, 0, 30). |
| CC67 soft pedal | **no** | No change on piano. Use lower velocity. |
| CC72/73 release/attack | **no** default modulators | Shape length with note-off timing instead. |
| Drum note-off | ~no | A 50 ms crash and a 2 s crash ring the same. You cannot choke a cymbal; closed hat 42 does cut open hat 46. |

- **Legato** = overlap the next note-on 20-60 ticks before the previous note-off (FluidSynth is polyphonic per
  channel, so the overlap crossfades). **Staccato** = note length 35-50 % of the grid value. **Accent** = +15-25 velocity.
- **More than 16 channels**: FluidSynth ignores the port meta event (FF 21); render.py splits by port and sums.
- **One soundfont plays everything.** The toolkit renders every program through the GM SoundFont render.py
  is given (FluidR3_GM by default; `MUSIC_TOOLKIT_SF2` or `--sf2` picks another, such as GeneralUser GS).
  There is no sampled-library engine, so the realism comes from the writing: ranges, legato, CC11, the
  breath-and-bow rule (flow-and-builds.md section 4) and layering.
- Audition before committing: `python3 tools/audition.py --sf2 SF2 --preset BANK:PROG --out DIR` (SF2 = the
  soundfont `python3 tools/paths.py` prints). The ceilings and verdicts in this file were measured on
  FluidR3_GM; with another GM soundfont, audition the presets you use (ceilings, levels and bank variations
  differ).

### Range cheat sheet (sounding)

| Instrument | Lowest | Highest (practical) | Sweet spot | GM |
|---|---|---|---|---|
| Violin | G3 55 | E7 100 (A7 105 solo) | D4-A6 | 40 (section 48/49) |
| Viola | C3 48 | E6 88 (A6 solo) | C4-A5 | 41 |
| Cello | C2 36 | A5 81 (C6 solo) | A2-A4 | 42 |
| Contrabass | E1 28 (C1 24 ext.) | G4 67 (FluidR3: G#3 56) | E1-D3 | 43 |
| Harp | Cb1 23 | G#7 104 | C3-C6 | 46 |
| Piccolo | D5 74 | C8 108 | A5-A7 | 72 |
| Flute | C4 60 (B3 59) | C7 96 (D7) | G4-G6 | 73 |
| Alto flute (G) | G3 55 | G6 91 (C6 practical) | G3-G5 | 73 |
| Oboe | Bb3 58 | G6 91 (A6) | F4-D6 | 68 |
| English horn (F) | E3 52 | C6 84 | A3-A5 | 69 |
| Clarinet (Bb) | D3 50 | G6 91 (Bb6) | D3-F4, B4-C6 | 71 |
| Bass clarinet (Bb) | Bb1 34 (Db2 37 w/o ext.) | F5 77 (Bb4 practical) | Bb1-F4 | 71 -8va |
| Bassoon | Bb1 34 | Eb5 75 | Bb1-G4 | 70 |
| Contrabassoon | Bb0 22 | C4 60 (F4) | Bb0-Bb2 | 70 -8va |
| Soprano sax (Bb) | Ab3 56 | Eb6 87 | C4-C6 | 64 |
| Alto sax (Eb) | Db3 49 | Ab5 80 | F3-F5 | 65 |
| Tenor sax (Bb) | Ab2 44 | Eb5 75 | C3-C5 | 66 |
| Baritone sax (Eb) | C2 36 (Db2 37) | Ab4 68 | C2-C4 | 67 |
| Horn (F) | B1 35 (F2 41 safe) | F5 77 | C3-C5 | 60 |
| Trumpet (Bb/C) | E3 52 / F#3 54 | C6 84 (D6 lead) | C4-G5 | 56 (mute 59) |
| Tenor trombone | E2 40 (pedals to Bb1 34) | Bb4 70 (F5 77) | Bb2-F4 | 57 |
| Bass trombone | Bb0 22 pedal, C2 36 normal | F4 65 | Bb1-F3 | 57 |
| Tuba | D1 26 (Bb0 pedal) | F4 65 | F1-F3 | 58 |
| Euphonium | Bb1 34 | Bb4 70 (C5) | Bb2-F4 | 57/58 |
| Cimbasso (F) | A0 21 | F4 65 | Bb0-Bb2 | 57 -8va + 58 |
| Timpani (4 drums) | D2 38 (C2 ext.) | A3 57 (C4 piccolo) | F2-F3 | 47, kit 48 keys 41-53 |
| Glockenspiel | G5 79 | C8 108 | C6-C7 | 9 |
| Xylophone | F4 65 | C8 108 | C5-C7 | 13 |
| Vibraphone | F3 53 | F6 89 | C4-C6 | 11 |
| Marimba (5 oct) | C2 36 | C7 96 | C3-C6 | 12 |
| Crotales | C6 84 | C8 108 | all | 9 (high), 112 |
| Tubular bells | C4 60 | F5 77 | C4-C5 | 14 |
| Celesta | C4 60 | C8 108 | C5-C7 | 8 |
| Soprano | C4 60 | A5 81 (C6) | E4-E5 | 52/53 |
| Alto | G3 55 | D5 74 (F5) | A3-C5 | 52/53 |
| Tenor | C3 48 | G4 67 (Bb4) | D3-E4 | 52/53 |
| Bass | E2 40 (C2 octavists) | C4 60 (D4) | G2-C4 | 52/53 |
| Piano | A0 21 | C8 108 | C2-C7 | 0 |
| Harpsichord | F1 29 | F6 89 | C3-C6 | 6 |
| Organ manual / pedal (8') | C2 36 / C2 36 | C7 96 / G4 67 | | 19, 8:19 |
| Guitar (std) | E2 40 | E6 88 (24 fret) | E2-E5 | 24-31 |
| Guitar drop D / 7-string | D2 38 / B1 35 | E6 88 | | 29/30 |
| Bass guitar 4 / 5-string | E1 28 / B0 23 | G4 67 | E1-E3 | 32-39 |

---

## 2. Strings

### Solo and section instruments

| Instr. | Strings (open) | Registers and dynamics | Idiom and limits | GM / fake |
|---|---|---|---|---|
| Violin | G3 D4 A4 E5 | G string dark, intense; D/A warm singing; E string brilliant. Above C7 thin, only loud and slow. Soft high (harmonics, p) is beautiful in section. | Melodies, fast runs (16ths at 160 bpm fine for sections), arpeggios across strings, tremolo, spiccato ostinati. Bow: one full bow ~4-8 s at p, 1-2 s at ff; slurs up to ~8-12 fast notes. | 40 solo (FluidR3 silent above E7, dip near A6); 48 section; 49 slower attack; 8:40 Slow Violin for legato solos; 110 Fiddle for folk. |
| Viola | C3 G3 D4 A4 | C string dark and hollow, A string nasal and penetrating. Weaker than violins at same dynamic; middle voice. | Inner harmony, countermelody in tenor/alto range, ostinati, doubling cello melody 8va up. | 41 (top B6). Section: 48 in the C3-A5 range. |
| Cello | C2 G2 D3 A3 | C string huge, A string singing tenor (D4-A4 = the "cello melody" register). Top above E5 strained, loud. | Bass lines, lyrical tenor melodies, pizz walking, 16th ostinati in low register (heavy, keep under ~140 bpm). | 42. |
| Contrabass | E1 A1 D2 G2 (C1 ext.) | Written an octave above sound. Weight only from E1-D3; above G3 thin. ff low is a growl, pp low is a felt pulse. | Doubles cello an octave below, pedals, pizz on beats, slow-moving lines. Fast passages muddy: keep 16ths short and rare. | 43 is **silent above G#3** in FluidR3. Above that use 42 or 48. |
| Section 48 / 49 | | Whole string section in one preset; FluidR3 top C7 (49 C#7). | Pads, chorales, unison melodies. 49 = slower attack for soft pads. | Split violins I/II, viola, cello, bass onto separate channels with 40-43 or 48 per register for real voicing. |

**Section vs solo**: sections are warmer, can sustain indefinitely (staggered bowing), no audible bow change,
pitch is "fat". Solo = intimate, vibrato audible, phrases need breaths (bow changes). For a solo line over a
section, use 40/42 on its own channel with CC1 20-40 and velocity 80-100; the section on 48 at CC11 70-90.

**Divisi**: a section splits into 2-3 parts (div. a2/a3). Each part gets thinner; div. a3 violins are pale.
In GM, write each divisi part on its own track at CC11 about 10-15 lower than the unison track.

**Standard string voicing**: Vln I melody (D5-E6), Vln II harmony a 3rd/6th below or octave below, Viola in
C4-A4, Cello at the bass or melody 8vb, Bass doubling cello 8vb. For "huge": violins in octaves (Vln I 8va),
violas + cellos in unison on the melody an octave or two lower.

### Harp

| Topic | Notes |
|---|---|
| Range | Cb1 23 - G#7 104. Sweet C3-C6. Bottom octave boomy, top octave short dry plinks. |
| Pedals | 7 pedals, one per pitch class (C D E F G A B), each flat/natural/sharp. A pitch class is one spelling across the whole instrument at a time. Pedal change ~a beat each, max ~2 at once. |
| Unplayable | Fast chromatic lines; chords needing C and C# together (use enharmonic: C and Db via B# = C); more than 4 notes per hand (no little fingers), span about a 10th per hand. Repeated fast notes on one string (dampens). |
| Glissando | Over the pedal setting: a scale or (with enharmonics) a 7th chord or pentatonic. Cheap and very effective. GM fake: 32nds or 64ths (60/30 ticks) up the set notes, velocity 60-90, ramp CC11; overlap each note (they ring). |
| Other | Harmonics (sound an octave above, soft bell, C3-C6 only); bisbigliando (soft tremolo between two strings); près de la table (guitar-like); arpeggiated chords. |
| GM | 46 (FluidR3 top B7). Notes ring: hold each note 1-4 beats even when written short, or use CC64. |

### String techniques and GM workarounds

| Technique | Sound | GM fake |
|---|---|---|
| Legato | Connected bow | Overlap 20-60 ticks; same channel. |
| Detaché / marcato | Separate bows, weight | Note length 80-90 %; velocity accents +15-25 on strong beats. |
| Staccato / spiccato | Short bounced | Length 35-50 % of the grid (16th at 120 bpm: 50-60 ticks), velocity 70-100. 45 Pizzicato layered at very low CC11 adds bite. |
| Pizzicato | Plucked | 45 on its own channel (FluidR3 top B6). Bass pizz: 45 low or 32 Acoustic Bass. Bartók snap: velocity 127 + 37 Side Stick. |
| Tremolo (bowed) | Shimmer, tension | 44 Tremolo Strings. Measured tremolo alternative: repeated 32nds (60 ticks, length 50) on 48 with velocity jitter ±8. |
| Fingered tremolo | Two notes alternating | Alternate 32nds between the two pitches on 48/40. |
| Trills | Fast upper-neighbour | Alternate 32nds or sextuplet 16ths (80 ticks); start on main note; end with a turn. Or pitch bend wiggle ±1-2 semitones at 12-14 Hz for small intervals (range 2). |
| Sul ponticello | Glassy, eerie | No GM program. Layer 44 at CC11 ~60 with 92 Bowed Glass or 99 Atmosphere quietly; in render, a high-pass on that stem. |
| Sul tasto | Soft, flute-like | 49 at low velocity + 73 Flute 8vb very quiet. |
| Harmonics | Pure whistling tones | 73 Flute or 79 Ocarina at p, or 92 Bowed Glass; 31 Guitar Harmonics goes silent above C6. |
| Col legno | Wooden tick | 115 Woodblock high + 45 Pizz at low velocity, both very short. |
| Double stops | Two strings at once | Solo: 6ths, 3rds, octaves, 5ths easy; on adjacent strings only. Fake: two notes on the same track. |
| Glissando / portamento | Slide | Pitch bend with RPN range 12 on a solo channel, or CC65 portamento with overlapping notes. Section glissandi: bend 48. |
| Col arco swell (hairpin) | Messa di voce | CC11 ramp 40 -> 110 -> 40 over the note, points every 30-60 ticks. |
| Senza vib -> vib | Cold to warm | CC1 0 -> 40 over 1-2 beats (FluidR3 samples already vibrate a little). |
| Con sordino | Muted, veiled | 49 or 48 with velocity 50-70, CC11 70, plus a gentle low-pass on the stem. |

---

## 3. Woodwinds

| Instr. | Range (sounding; written) | Registers and dynamics | Idiom | GM / fake |
|---|---|---|---|---|
| Piccolo | D5 74 - C8 108; written an octave lower | Low octave weak and hollow; top octave piercing, loud only (cuts through tutti). | Doubles flute or violins 8va, trills, bird calls, march obbligato. Short phrases at the top. | 72 (FluidR3 fine to B8). |
| Flute | C4 60 (B3 59) - C7 96 (D7 98) | Low octave (C4-G4) breathy, dark, **weak**: easily covered, needs thin scoring. Middle sweet. Top bright and loud: cannot play top notes softly. | Agile: runs, arpeggios, trills, flutter-tongue. Breath every 2-4 bars at moderate tempo. Double-tongued fast repeats. | 73. Flutter: CC1 127 + tremolo of CC11. Breathy: layer 121 Breath Noise at low level. |
| Alto flute (G) | G3 55 - G6 91, practical to C6; written a 4th up (C4 - C7) | Best in the low octave: velvet, soft. Upper register less special than flute. | Soft solos, eerie low colour, needs light accompaniment. | 73 played in G3-G5 at velocity 60-80, CC1 20. |
| Oboe | Bb3 58 - A6 93 (practical G6) | Lowest 5th (Bb3-D4) **hard to play soft**, honky. Middle F4-D6 plaintive, singing. Top thin. Penetrating at every dynamic. | Lyrical solos, pastoral or mournful melody. Long phrases tire the player (tiny reed, breath builds up): rest often. Fast staccato fine. | 68 (top B6). Prefer as soloist over strings. |
| English horn (F) | E3 52 - C6 84; written a 5th up (B3 - G6) | Darker oboe, best E3-C5. Top weak. | Slow melancholy solos, nocturnal colour. | 69 (FluidR3 silent above C6). |
| Clarinet (Bb) | D3 50 - Bb6 94 (practical G6); written a M2 up (E3 - C7) | Chalumeau D3-F#4 dark, rich, very soft possible. Throat G4-Bb4 weak and pale. Clarion B4-C6 bright, singing. Altissimo above C6 shrill. **Widest dynamic range** of the woodwinds: true pppp entries. | Arpeggios, wide leaps, fast runs, jazz and klezmer bends. Crossing the break (Bb4-B4) in fast trills is awkward. | 71. Niente entry: CC11 0 -> 80. |
| Bass clarinet (Bb) | Bb1 34 (with low C key; Db2 37 without) - F5 77, practical to Bb4; written treble clef a M9 up | Low register hollow, menacing, warm; can be very soft. Top thin. | Bass lines, low ostinati, dark melodies. Agile for its size. | No GM program: 71 an octave down (house used this). |
| Bassoon | Bb1 34 - Eb5 75 | Low Bb1-F2 reedy, heavy, hard to play soft. Middle warm, comic in staccato. Tenor D4-A4 plaintive, haunting. | Bass lines, staccato bounce, tenor solos, doubling cellos. | 70 (FluidR3 top B5). |
| Contrabassoon | Bb0 22 - C4 60 (F4 65); written an octave up | Low growl, slow to speak. Not for fast passages. | Doubles basses or tuba; sinister low pedals. | 70 an octave down. |

### Saxophones (all written Bb3 - F6 treble clef; altissimo above)

| Sax | Sounding range | Transposition | Character | GM |
|---|---|---|---|---|
| Soprano (Bb) | Ab3 56 - Eb6 87 | M2 down | Bright, oboe-like, hard to keep in tune soft. | 64 |
| Alto (Eb) | Db3 49 - Ab5 80 | M6 down | Sweet to biting; the classic solo sax. | 65 (FluidR3 top B5) |
| Tenor (Bb) | Ab2 44 - Eb5 75 | M9 down | Husky, smoky; rock and jazz lead. | 66 |
| Baritone (Eb) | C2 36 (low A) - Ab4 68 | Octave + M6 down | Punchy bottom of a horn section. | 67 (FluidR3 top B4) |

Sax idiom: scoops into notes (pitch bend from -1 semitone over 40-80 ticks), falls at phrase ends (bend down
2-5 semitones over 120-240 ticks, CC11 fading; RPN range 5-12), growl (CC1 high + slight velocity), subtone
(velocity 50-65). Horn-section stabs: alto+tenor+trumpet+trombone, short notes 60-120 ticks, velocity 100-115.

**Woodwind writing rules**: every player breathes, so give rests (a beat per 2-4 bars); low flute and throat
clarinet are weak (keep accompaniment thin); oboe and bassoon low register cannot whisper; double reeds cut,
flutes blend, clarinets melt into strings.

---

## 4. Brass

| Instr. | Range (sounding; written) | Registers and dynamics | Idiom | GM / fake |
|---|---|---|---|---|
| Horn (F) | B1 35 (F2 41 safe) - F5 77; written a 5th up | Low (below C3) dark, slow, needs space, pedal tones loud-ish only. Middle C3-C5 noble, warm, blends with everything. **High (above ~F4) = loud and heroic**; soft high notes risky. | Sustained harmony, heroic unison melodies (4 or 8 horns), rips (fast upward gliss, bend from -7 to 0 over 60-120 ticks), cuivré/stopped brassy accents. Not agile; fast tonguing limited. | 60 (FluidR3 top B6). Stopped/brassy: 60 velocity 120 layered with 61 at CC11 70. |
| Trumpet (Bb; C) | E3 52 (Bb) / F#3 54 (C) - C6 84, lead to D6+; written Bb a M2 up | Low (below C4) fuzzy, weak. Middle C4-G5 bright, fanfare. Top above A5 loud only, tiring. | Fanfares, repeated-note calls (double/triple tongue fast), heroic melodies, stabs. Endurance: rest after high passages. | 56. Muted: 59. |
| Tenor trombone | E2 40 - Bb4 70 (F5 77 solo); pedals Bb1 34 down to E1 | Low warm and dark; middle powerful; top tense, loud. Biggest blaring ff in the orchestra with tuba. | Chorales (3 trombones + tuba), slow powerful melodies, glissandi (only within a tritone on one partial), punchy stabs. Slide: fast passages with big position jumps are clumsy. | 57 (top B6). Gliss: pitch bend, range 6-12, over 120-480 ticks. |
| Bass trombone | Bb0 22 pedal, C2 36 normal - F4 65 | Gruff, massive low; best Bb1-F3. | Bass of the brass choir, low punches with tuba. | 57 in Bb1-F3. |
| Tuba (CC/BBb) | D1 26 (pedal Bb0) - F4 65 | Low F1-F2 the floor of the orchestra; middle round; top weak. Slow to speak in the depths. | Bass of brass, oom-pah, doubles basses, slow pedals. Breath: phrases 2-4 bars. | 58 (FluidR3 silent above B4). |
| Euphonium | Bb1 34 - Bb4 70 (C5) | Soft, round tenor tuba; mellow melodies. | Band solos, warm countermelodies. | 58 in its upper range or 57 at velocity 70-85. |
| Cimbasso (F) | A0 21 - F4 65 | Snarling, focused contrabass trombone; the film "brass floor". | Low aggressive pedals and hits under trombones. | 57 an octave down + 58 doubling at the same pitch, velocity 110+. |

### Mutes

| Mute | Sound | GM fake |
|---|---|---|
| Straight | Thin, nasal, edgy; can still play loud | 59 Muted Trumpet (sounds harmon-ish) or 56 at low CC11. Trombone: 59 transposed down rarely works; use 57 velocity 70 + stem low-pass. |
| Cup | Round, soft, dark | 56/57 velocity 60-75, CC11 70. |
| Harmon (stem out) | Buzzy, intimate, jazz | 59. |
| Plunger / wah | Vocal "wah" | 59 or 56 with CC11 opening and closing (40 <-> 110) per note. |
| Horn stopped (+) | Brassy, menacing at f; distant at p | f: 60 vel 120 layered with 61 at CC11 ~70. p: 60 vel 50 + a low-pass on that stem. |

### Brass balance (forte)

| Equals | Notes |
|---|---|
| 1 trumpet ~= 1 trombone ~= 2 horns | The standard rule; at ff trombones can exceed trumpets in the low-middle. |
| 1 horn ~= 2 woodwinds | Horns blend between brass and winds. |
| 1 tuba ~= 1 trombone | Tuba under three trombones balances a chorale. |
| 4 horns in unison ~= 2 trumpets | Heroic unison horn melody is ~as loud as a trumpet pair. |
| Full brass at ff > all woodwinds + strings in the middle register | Strings must be very high or very low to be heard against brass ff. |

GM levels are normalized, so you must **create** this balance: horns velocity 10-15 above trumpets for equal
weight, trumpets CC7 lower in tutti, tuba CC7 below trombones.

---

## 5. Orchestral percussion

| Instr. | Range / keys | Idiom | GM |
|---|---|---|---|
| Timpani | 32" D2-A2, 29" F2-C3, 26" Bb2-F3, 23" D3-A3; piccolo 20" to C4. Whole set D2 38 - A3 57, C2 36 extended. | One pitch per drum at a time; 4 drums = 4 pitches ready. Pedal retune: allow ~a beat per change, pedal gliss possible (pitch bend). Rolls (single-stroke tremolo) crescendo from pp to ff. Tonic-dominant hits, ostinati, rolls into climaxes. | 47 (FluidR3 top C7). Or kit 48 keys 41-53 = timpani F2-F3 chromatic (verified). Roll: repeated 32nds (60 ticks, length 55) with velocity ramp + jitter ±6; 16th-triplets for slow rolls. |
| Concert bass drum | Unpitched, deep | Single boom on downbeats, soft rolls as thunder, heartbeat (lub-dub: 16th apart, second softer). | Kit 48 key 36 (35 second drum); 8:116 Concert Bass Drum; standard kit 35/36 too punchy. Roll: 32nds at velocity 30-70. |
| Snare | Unpitched | Marches, rolls, flams, rim shots, buzz rolls. | Kit 48 keys 38/40 concert snares; standard 38/40. Flam: grace 15-30 ticks early at -30 velocity. Roll: 32nds (or 64ths 30 ticks) with velocity ramp. Rim click: 37. |
| Crash cymbals (pair) | | Climax crashes, let ring ("l.v."). Choke cannot be faked (drum note-off ignored). | Kit 48 keys 57/59 concert cymbals; standard 49/57. |
| Suspended cymbal | | Roll with soft mallets: swell from nothing into a downbeat. | 119 Reverse Cymbal (set length so its peak lands on the downbeat; pitch shifts its length), or 32nds of 51/52 with velocity 20 -> 100. |
| Tam-tam / gong | Unpitched, huge low wash | One stroke, let ring 6-10 s; soft strokes for dread, scraped for horror. | No GM key. House trick: 8:14 Church Bell played at C2 (used as gong in the 16-bit build). Layer 52 Chinese Cymbal soft + timpani low note + 119. |
| Glockenspiel | G5 79 - C8 108; written 2 octaves lower | Bell-like melody doubling, sparkle on top of flutes/violins. Hard mallets cut through anything. | 9 (FluidR3 to B8). |
| Xylophone | F4 65 - C8 108; written an octave lower | Dry, bright, fast runs, skeletal or comic. Rolls for sustain. | 13. Roll: 32nds alternating two mallets (same pitch). |
| Vibraphone | F3 53 - F6 89 | Sustained with pedal, motor vibrato, jazz voicings, soft ambient chords. | 11 (+CC64 for pedal). |
| Marimba | C2 36 - C7 96 (A2 45 for 4.3 oct.) | Warm wood; low rolls are organ-like; minimalist ostinati. | 12. Roll: 32nds or 16th-triplets, velocity 50-80. |
| Crotales | C6 84 - C8 108; written 2 octaves lower | Tiny pure bells, long ring, bowed shimmer. | 9 in its top octave, 112 Tinkle Bell, or 98 Crystal. |
| Tubular bells | C4 60 - F5 77 | Church bells, tolling; heard pitch ambiguous (strike tone). | 14; 8:14 Church Bell deeper. |
| Celesta | C4 60 - C8 108; written an octave lower | Magic, music-box sweetness, soft only. | 8. |
| Triangle, tambourine, woodblock | | Accents, shimmer, rhythm | Keys 80/81, 54, 76/77; castanets 8:115 or key 85. |

---

## 6. Choir

| Voice | Full range | Comfortable | Sweet / power | Notes |
|---|---|---|---|---|
| Soprano | C4 60 - C6 84 | C4-A5 | E4-E5 warm; G5-A5 radiant, **loud only** | Above G5 vowels blur to "ah". S1/S2 divisi. |
| Alto | F3 53 - F5 77 | G3-D5 | A3-C5 dark, rich | Low altos sound like tenors; good for chant. |
| Tenor | C3 48 - Bb4 70 | C3-G4 | D3-E4; F4-A4 thrilling, strained, loud | Top tenors give "heroic" choirs. |
| Bass | E2 40 (C2 36 octavists) - E4 64 | F2-C4 | G2-C4; low E2-A2 dark, soft | Octavists (C2-G2) = Russian depth, quiet. |

**Voicing**: SATB close (each within an octave of the next) = warm; open (tenor-bass a 10th or more) = grand.
Spread SATB over ~2.5 octaves. Unison men (T+B) in octaves = chant, warriors. Unison women = ethereal.
Pedal tones hummed by basses under everything = dread.

**GM choir presets** (no lyrics possible; vowel only):

| Preset | Character | Use for | Avoid |
|---|---|---|---|
| 52 Choir Aahs | Open "ah", mixed choir (FluidR3 top C#7) | Big choir chords, epic pads, chant in octaves | Fast lines (slow attack ~0.1-0.2 s). Write notes >= a beat. |
| 53 Voice Oohs | Closed "oo", softer, intimate (top C7) | Humming, lullaby, ghosts, soft chords, the men's hum | Climaxes (lacks bite). |
| 54 Synth Voice | Synthetic vocal pad (to C9) | Sci-fi, 80s, otherworldly | Realism. |
| 91 Pad 4 (choir) | Airy synth choir | Background halo | Front-of-mix. |
| 85 Lead 6 (voice) | Vocal-ish synth lead | Wordless synth melody | Choir. |

**Chant**: men's unison or octaves (T+B), stepwise modal lines (Dorian, Phrygian, Aeolian), long notes,
little rhythm. GM: 52 or 53 on two tracks an octave apart, CC1 0 (plain), velocity 80-90, swell each phrase with CC11.

**Big vs intimate**:
- **Big**: 52 doubled on 2-3 channels (one 6-10 cents detuned via RPN 1 fine tune or pitch bend +8), octaves in
  every part, brass doubling, wide IR reverb (wet 0.4-0.55), velocity 100-115, sustained tones with CC11 swells.
- **Intimate**: one 53 channel, close voicing in the middle register, velocity 55-75, CC11 60-80, short reverb.

---

## 7. Pipe organ

### Divisions
| Division | Role | Typical stops |
|---|---|---|
| Great (Grand Orgue) | Main chorus, loudest manual | Principals 16' 8' 4' 2', Mixture, Trumpet 8' |
| Swell (Récit) | Enclosed in a box (expression = CC11) | Flutes, strings, Voix Celeste, Oboe/Hautbois, Trompette |
| Choir / Positive | Lighter, solo colours | Gedackt 8', Flute 4', Nazard 2 2/3', Tierce 1 3/5', Cromorne |
| Pedal | Bass | 32' Bourdon/Principal, 16' Principal/Subbass, 8' Octave, 16' Bombarde |

Compass: manuals C2-C7 (MIDI 36-96 at 8'), pedals C2-G4 (36-67 at 8').

### Footage = transposition (one MIDI channel per stop)
| Footage | Offset (semitones) | Footage | Offset |
|---|---|---|---|
| 32' | -24 | 2 2/3' (Nazard, 12th) | +19 |
| 16' | -12 | 2' (Fifteenth) | +24 |
| 8' (unison) | 0 | 1 3/5' (Tierce, 17th) | +28 |
| 4' | +12 | 1 1/3' (Larigot, 19th) | +31 |
| 5 1/3' (Quint) | +7 | 1' | +36 |

**Mixtures** (III-V ranks): several high ranks (e.g. 2', 1 1/3', 1') that **break back** an octave as they
rise, so they never pass ~C7. Fake: one channel per rank at its offset; each note above the break drops an
octave. FluidR3 0:19 has **no samples above C7**, so any rank note > 96 must break back (house rule). Tierce
(+28) adds reedy, dark-gold colour; use only in full organ or cornet solo.

**Reeds**: Trumpet/Trompette 8' (bright brass), Hautbois 8' (soft nasal solo), Bombarde 16' (pedal blast),
Cromorne (hollow). GM fakes: TimGM6mb Reed Organ (if you have it: `--extra-sf2 PATH:100`, prog 20) is buzzier than FluidR3's,
good for Bombarde/Trompette; FluidR3 0:20 Reed Organ for a soft Hautbois.

### Registration recipes
| Level | Stops (offsets) | Presets |
|---|---|---|
| pp | Swell Voix Celeste pair (8', second channel ~8 cents sharp so it beats), box closed (CC11 40-60); Pedal 16' soft | TimGM6mb 100:19 for the celeste (steadiest tone, clean beating); 8:19 pedal |
| p | + Swell flute 8', or Great 8' alone; Pedal 16' | 0:19 8' |
| mp-mf (chorale) | Great 8' + 4'; Pedal 16' + 8' | 0:19 |
| f | Great 16' 8' 4' 2'; Pedal 16' 8' + 32' on key notes; Swell box open | 8:19 for 16'/32' (deepest fundamental), 0:19 upper |
| ff (plenum) | + Mixture IV (breaking back), Swell reeds coupled | + 100:20 Trompette |
| Full organ (tutti) | Everything: 32' 16' 8' 4' 2 2/3' 2' Mixture, Tierce, Bombarde 16', Trompette 8' | all of the above |

- **Loudness comes from stops, not velocity.** Organ pipes do not respond to touch: keep velocity fixed (e.g. 100)
  and add or remove stop channels to crescendo; one rank every 1-2 bars gives a measurable build.
- **Swell box** = CC11 on the Swell stop channels only (0-127, slow ramps over 1-4 bars).
- **32'** on 8:19 Church Organ 2 really reaches C0 (16 Hz) with the most fundamental; use it on key notes, not
  every note (mud). FluidR3_GS has no organs.
- Organ idiom: sustained chords with smooth voice leading, pedal points, toccata figuration (16ths over pedal),
  fugal entries, passacaglia grounds. Legato overlap 10-30 ticks (pipe organ speaks fast, no decay).
- More than 16 stop channels: put divisions on separate MIDI ports (render.py splits).
- GM 16 Drawbar (rock/gospel), 17 Percussive (click), 18 Rock (overdriven Leslie), 19 Church, 20 Reed;
  8:16/8:17 detuned organs (chorused).

---

## 8. Piano and keys

| Instr. | Range | Idiom | GM / fake |
|---|---|---|---|
| Grand piano | A0 21 - C8 108 | Below C2: thunder, use octaves or single notes (thirds mud below ~C3). C3-C6 core. Above C7 tinkle, short. Voicing: LH roots/10ths/open 5ths, RH melody on top with inner chord tones. Pedal blurs harmony: change on each chord (lift 10-30 ticks after the new chord, press again). Max ~10 notes, stretch a 9th-10th per hand. | 0. CC64 127/0; re-pedal just after each harmony change. Soft: velocity 30-60 (CC67 does nothing). 1 bright, 2 electric grand, 3 honky-tonk (detuned saloon). |
| Harpsichord | F1 29 - F6 89 | No dynamics: velocity barely matters; accent by thickness and timing (arpeggiate chords). Baroque figuration, ornaments (trills, mordents as 30-60 tick notes). | 6; 8:6 Coupled Harpsichord (two choirs, fuller). |
| Celesta | C4 60 - C8 108 (written 8vb) | See percussion. Soft magic, music box doubling. | 8. |
| Electric piano | E1-G7 | 4 Rhodes-style: warm, bell at high velocity, ballads, neo-soul; 5 FM (DX-like) glassy, 80s. Tremolo/chorus. | 4, 5; 8:4/8:5 detuned (chorused). CC1 adds wobble. |
| Clavinet | F1-E6 | Funky percussive 16ths, muted short notes. | 7. Notes 40-80 ticks, velocity accents. |
| Music box | C4-C8 | Lullabies, broken innocence, simple melody + sparse bass; comb has limited notes: keep it diatonic. | 10. Slightly detuned double (second track +10 cents) = old/cursed. |
| Accordion / bandoneon | F2-A6 | Bellows give swells (CC11), folk dance, tango (23). Chords on left hand buttons. | 21 Accordion, 8:21 Italian Accordion (musette tremolo), 23 Tango Accordion. |
| Harmonium / reed organ | C2-C7 | Hymns, drones, Indian classical/devotional, Victorian gloom. | 20 Reed Organ (FluidR3), TimGM6mb 100:20 (buzzier). |
| Harmonica | C4-C7 | Blues bends (pitch bend -1 to -2 st), train rhythms. | 22 (FluidR3 silent above B6). |

---

## 9. Band

### Electric guitar
| Topic | How |
|---|---|
| Ranges | Standard E2 40 - E6 88 (24 frets; D6 86 on 22). Drop D low D2 38. 7-string B1 35 (drop A: A1 33). Written an octave above sound. |
| Programs | 26 Jazz (clean, warm), 27 Clean, 28 Muted (palm-mute plucks, top B5), 29 Overdrive, 30 Distortion (rock and metal parts: engineering.md 3c), 31 Harmonics (**silent above C6**, house left it out), 8:30 Feedback Guitar (long screaming notes), 8:28 Funk, 8:25 12-string, 16:25 Mandolin. |
| Power chords | Root + 5th (+ octave): E2 B2 E3. Tritone or aug-5th variants for menace. On 30 keep power chords in E2-A3; full triads distort into mud. |
| Palm mute (chugs) | Short notes 40-70 ticks, velocity 90-110, root (+5th) only. 16th chugs at 120 ticks grid, gallop = 8th + two 16ths (240, 120, 120). 28 Muted at low level layered under 30 adds thump. |
| Tremolo picking | Repeated 16ths/32nds (120/60 ticks) at length 85-95 %, velocity jitter ±8. |
| Bends | RPN range 2 (whole step) or 12 for divebombs. "Scream": start a whole step low, bend up over a quarter beat (120 ticks), then wide vibrato: bend ±40-60 cents at 5-6 Hz. Release bends go back down. Pre-bend: start bent, release. |
| Vibrato | Pitch-bend sine ±20-50 cents, 5-7 Hz, starting 1/4 beat into a long note; points every 20-30 ticks. CC1 gives LFO vibrato too (less natural). |
| Slides | Pitch bend glide over 60-120 ticks with range 12; or overlap + portamento CC65. |
| Double-tracking | Two rhythm tracks, each its own take: the second 10-20 ms later with a few ticks of independent jitter per note, velocities ±5 different, strums staggered differently, panned CC10 0 and 127. An exact copy only gets louder; it doesn't widen. Lead: one track, centre. Both on their own port for EQ (engineering.md 3c). |
| Clean idioms | Arpeggiated chords (let notes ring: overlap), chorus pads, funk 16ths on 27/28, jazz chord stabs on 26. |

### Acoustic / nylon guitar
| Topic | How |
|---|---|
| Programs | 24 Nylon (classical, flamenco), 25 Steel (folk/pop strum); 8:24 Ukulele, 8:25 12-string, 105 Banjo. |
| Strumming | Roll the chord: downstroke low-to-high with 10-25 ticks between strings, upstroke high-to-low, lower velocity on up-strokes (-10 to -20), muted "chuck" = all notes 20-40 ticks at low velocity. Guitar chord shapes (6 notes, open strings), not piano voicings: e.g. E major = E2 B2 E3 G#3 B3 E4. |
| Fingerpicking | Bass on thumb (beats 1/3), treble arpeggio; let ring by overlapping. |
| Classical | Tremolo (repeated 32nd melody note over bass), rasgueado (very fast rolled strums, 5-10 ticks spread). |

### Bass guitar
| Type | GM | Idiom |
|---|---|---|
| Finger | 33 (FluidR3 top B5 for 33-37) | Round, sustained; locks with kick. E1 28 - G3 core. |
| Pick | 34 | Brighter attack; rock/metal 8ths, doubled with guitar roots. |
| Fretless | 35 | Singing slides (pitch bend), ballads, jazz. |
| Slap | 36, 37 | Funk: thumb on low octave, pop on high octave, ghost notes (velocity 30-45, 30-60 ticks). |
| Synth | 38, 39, 8:38, 8:39; sub = 8:80 Sine Wave | EDM, 80s, sub layers. Sub under C2 needs only the fundamental: 8:80. |

Rules: bass below C2 hits only on strong beats in dense mixes; leave room for the kick (kick and bass on the
same 8ths, or bass on off-beats in disco/house).

### GM percussion key map (channel 10, keys 35-81)

| Key | Name | Key | Name | Key | Name |
|---|---|---|---|---|---|
| 35 | Acoustic Bass Drum | 51 | Ride Cymbal 1 | 67 | High Agogo |
| 36 | Bass Drum 1 | 52 | Chinese Cymbal | 68 | Low Agogo |
| 37 | Side Stick | 53 | Ride Bell | 69 | Cabasa |
| 38 | Acoustic Snare | 54 | Tambourine | 70 | Maracas |
| 39 | Hand Clap | 55 | Splash Cymbal | 71 | Short Whistle |
| 40 | Electric Snare | 56 | Cowbell | 72 | Long Whistle |
| 41 | Low Floor Tom | 57 | Crash Cymbal 2 | 73 | Short Guiro |
| 42 | Closed Hi-Hat | 58 | Vibraslap | 74 | Long Guiro |
| 43 | High Floor Tom | 59 | Ride Cymbal 2 | 75 | Claves |
| 44 | Pedal Hi-Hat | 60 | Hi Bongo | 76 | Hi Wood Block |
| 45 | Low Tom | 61 | Low Bongo | 77 | Low Wood Block |
| 46 | Open Hi-Hat | 62 | Mute Hi Conga | 78 | Mute Cuica |
| 47 | Low-Mid Tom | 63 | Open Hi Conga | 79 | Open Cuica |
| 48 | Hi-Mid Tom | 64 | Low Conga | 80 | Mute Triangle |
| 49 | Crash Cymbal 1 | 65 | High Timbale | 81 | Open Triangle |
| 50 | High Tom | 66 | Low Timbale | | |

GS extras (FluidR3 has them): 27 High Q, 28 Slap, 29/30 Scratch, 31 Sticks, 32 Square Click, 33 Metronome
Click, 34 Metronome Bell, 82 Shaker, 83 Jingle Bell, 84 Bell Tree, 85 Castanets, 86 Mute Surdo, 87 Open Surdo.
Kits (program change on channel 10): 0 Standard, 8 Room, 16 Power (metal), 24 Electronic, 25 TR-808, 32 Jazz,
40 Brush, 48 Orchestra (35/36 concert BD, 38/40 concert snare, 41-53 timpani F2-F3, 57/59 concert cymbals).
Toms low to high: 41 43 45 47 48 50.

### Grooves (one 4/4 bar, PPQ 480, tick positions from the bar start)

| Groove | Kick (36) | Snare (38) | Hats / cymbal | Notes |
|---|---|---|---|---|
| Rock 8ths | 0, 960 (+1200 variation) | 480, 1440 | 42 every 240 | Hat velocity 90/70 alternating (on/off beats). |
| Half-time | 0, (720) | 960 | 42 every 240 or ride 51 every 240 | Feels half tempo; heavy. |
| Metal double kick | every 120 (16ths) or every 60 (32nds) | 480, 1440 | 49 crash every 480 or ride 53 | Kick velocity 100-115, keep even; bass guitar on roots. |
| Gallop | 0, 240, 360, 480, 720, 840, ... (8th + two 16ths) | 480, 1440 | 42 every 240 | Matches guitar gallop. |
| Blast beat | every 120 | every 120 (with kick) | 49/51 every 120 | Or "hammer": kick and snare alternate every 120. Snare velocity 90-100. |
| Funk 16ths | 0, 360, 840, 1080 | 480, 1440 (+ ghosts at 600, 1320, vel 30-40) | 42 every 120, accents on 8ths, 46 open on 1680 (closed at 1800) | Ghost notes make it funk. |
| Jazz swing | 36 feathered quarters vel 40 (or none) | comping 38 vel 40-60 off the triplet grid | Ride 51 at 0, 480, 800, 960, 1440, 1760 (swung 8ths: 320/160); 44 pedal hat at 480, 1440 | Brush kit 40 for ballads. |
| Breakbeat | 0, 600, 1080 | 480, 1200 (ghost 840), 1440 | 42 every 120 | Syncopated; swing 16ths a touch (second 16th +10-20 ticks). |
| Drum and bass (170-176 bpm) | 0, 1200 | 480, 1440 | 42 every 120, 46 at 1680 | Two-step: kick 0 and 1200 (or 600); snares on 2 and 4. |
| March | 36 on 0, 960 | 38 on 480, 1440 + roll (32nds) into bar ends, flams | 49 on 0 every 4 bars | Concert kit 48 for orchestral marches. |
| Four on the floor | every 480 | 39/38 on 480, 1440 | 46 open on off-beats 240, 720, ... | House/EDM/disco. |

Fills: toms 50 -> 48 -> 47 -> 45 -> 43 -> 41 in 16ths over the last beat or two, crash 49 + kick on the next
downbeat. Humanize: velocity ±6, timing ±5-10 ticks except kick/snare on the grid in metal.

---

## 10. World instruments and percussion

| Instrument | Range / character | Idiom | GM / fake |
|---|---|---|---|
| Taiko (o-daiko, nagado, shime) | Deep boom to high crack | Ensemble patterns, unison hits, accelerating rolls, rim clicks (kachi), shouts. Big = several drums in interlocking 8th/16th patterns. | 116 Taiko (tuned: G2 boom, D2 deeper; house used keys 35/41 in kit 48 with a taiko sample); 8:116 Concert BD; 117 Melodic Tom; rim: 37 or 75. |
| Frame drums (bodhrán, tar, daf) | Low boom + edge slap | Ostinati, triplet feels, processional | 116 soft, 117 low; edge = 37, jingles (daf) = 54/83. |
| Darbuka (doumbek) | Doum (low centre), tek (rim), ka (other hand) | Maqsum (D T - T D - T -), baladi, fast rolls | Doum 64 Low Conga or 61; tek 62 Mute Hi Conga or 37; ka 60 at lower velocity. |
| Tabla | Bayan (bass, bendable) + dayan (tuned treble) | Theka cycles (teental 16 beats), bols, bass glides | No real GM; dayan = 60/62, bayan = 64 + pitch bend on 117. Use sparingly; fake reads as fake. |
| Djembe | Bass, tone, slap | Interlocking West African patterns | Bass 64, tone 63, slap 62. |
| Cajón | Bass and snare-like slap | Flamenco, acoustic pop | Bass 36 soft, slap 38 soft or 39. |
| Congas / bongos | Open, muted, slap | Tumbao, martillo (bongos), Latin grooves | Keys 60-64; timbales 65/66; cowbell 56; claves 75. |
| Gamelan (Javanese/Balinese) | Bronze gongs, metallophones | Pelog (7-note, uneven) or slendro (5-note, near-equal) tunings; colotomic gong cycles mark phrases; interlocking parts (kotekan: two parts that together make one fast line). | 9, 11, 14, 112, 113 Agogo, 8:14 low gong. Retune with RPN 1 fine tune per channel or pitch bend for slendro/pelog. Detuned pairs (±10-20 cents) give the shimmer (ombak). |
| Koto | 13 strings, pentatonic tunings (e.g. hirajoshi) | Plucked arpeggios, pressing bends after the bridge (pitch bend up a half/whole step), tremolo | 107 Koto; 8:107 Taisho Koto (keyed, buzzier). |
| Shamisen | Banjo-like, percussive | Strong plectrum attacks, slides, sawari buzz | 106. |
| Shakuhachi | Breathy end-blown flute, D4-D6 | Long tones with breath swells (CC11), pitch bends (meri/kari ±1 st), sudden breath attacks | 77 Shakuhachi; add 121 Breath Noise. |
| Sitar | Drone strings + bends (meend) | Raga melody with slides, drone on Sa/Pa | 104 Sitar; meend via pitch bend range 2-5. Tanpura drone: 104 low or 16 organ low fifth. |
| Erhu | Two-string fiddle, D4-D7 | Expressive slides, vibrato, wailing melody | 110 Fiddle or 40 with pitch-bend slides, CC1 40. |
| Duduk | Apricot-wood double reed, low and mournful (E3-C5) | Long phrases over a drone (dam) | 69 English horn soft + CC1 30, or 71 low; drone on a second 69. |
| Bagpipe | Chanter A4-A5 Mixolydian-ish + drones (A3, A2) | Continuous sound (no rests), grace-note ornaments (very short notes 15-30 ticks) | 109 Bagpipe; drones on 109 or 20 at A2/A3. 111 Shanai for double reed. |
| Kalimba | C4-C7, plucked metal tines | Ostinati, lullabies, interlocking | 108. |
| Steel drum (pan) | C4-C6 tenor pan | Calypso, rolls on long notes | 114. Roll: 32nds. |
| Hand pan | D3-F5 single-scale (e.g. D minor) | Ambient, meditative ostinati | 114 soft + 11 Vibraphone, or 108; no exact GM. |
| Didgeridoo | One drone (~C2-E2) + overtones, circular breathing | Rhythmic drone with voice bursts | 87 Bass+Lead low or 18/20 at low pitch + CC11 rhythmic pulses; no good GM. |

**Suggesting a culture respectfully**:
- Prefer a real idiom detail (a scale, a rhythm cycle, an ornament style, a playing technique) over a cliché
  instrument sound slapped on Western harmony.
- Use one or two authentic colours inside your own language; do not mix cultures as generic "exotic".
- Avoid sacred material (ritual chants, specific liturgical melodies) for monsters or villains.
- Keep tunings honest where they matter (gamelan, maqam quarter tones via pitch bend), or stay clearly fantasy.
- If a GM preset sounds like a parody (tabla, didgeridoo), suggest the colour with percussion and modes instead.

---

## 11. Synths

**Modern cues build their synth and sound-design layer from these programs** (`references/engineering.md`
section 3 maps each role, such as warm pad, dark drone, pulse ostinato, arp, growl bass, choir pad, texture, sub
boom, riser, reversed swell and braam, to GM programs, layering and render options). Put the layer on its own
port so it can get its own room, EQ and width.

### GM 80-103 by family (FluidR3)
| # | Name | Good for | Watch out |
|---|---|---|---|
| 80 | Lead 1 Square | Chiptune melody, NES/Game Boy feel | Hollow; thin in low register. |
| 81 | Lead 2 Saw | Bright leads, supersaw-style stacks | Harsh alone; layer and detune. |
| 82 | Lead 3 Calliope | Fairground, whistle | Novelty. |
| 83 | Lead 4 Chiff | Breathy synth flute lead | |
| 84 | Lead 5 Charang | Distorted synth-guitar lead | |
| 85 | Lead 6 Voice | Wordless synth vocal | |
| 86 | Lead 7 Fifths | Parallel 5ths lead (big 80s) | Clashes in dense harmony. Quiet preset. |
| 87 | Lead 8 Bass+Lead | Bass lines with bite, acid-ish | |
| 88 | Pad 1 New Age | Bell-pad shimmer | |
| 89 | Pad 2 Warm | Warm, dark bed; rising pads | Slow attack (~0.3 s), quiet early. |
| 90 | Pad 3 Polysynth | 80s chord stabs and pads | |
| 91 | Pad 4 Choir | Airy vocal pad | |
| 92 | Pad 5 Bowed | Bowed glass, eerie (top F8, gap ~C#8) | Slow attack. |
| 93 | Pad 6 Metallic | Cold metallic shimmer | |
| 94 | Pad 7 Halo | Ethereal halo | |
| 95 | Pad 8 Sweep | Built-in filter sweep pad (the only sweep you get) | Sweep speed fixed. |
| 96 | FX 1 Rain | Twinkling texture | |
| 97 | FX 2 Soundtrack | Dark cinematic pad | |
| 98 | FX 3 Crystal | Glass bells, crotales stand-in | |
| 99 | FX 4 Atmosphere | Airy pluck-pad | |
| 100 | FX 5 Brightness | Bright shimmer pad | |
| 101 | FX 6 Goblins | Creepy evolving texture | Very quiet. |
| 102 | FX 7 Echoes | Built-in echo pad (silent above D7) | |
| 103 | FX 8 Sci-fi | Alien textures | |

Others: 38/39 Synth Bass 1/2, 8:38/8:39 Synth Bass 3/4, 8:80 Sine Wave (pure sub), 50/51 Synth Strings,
8:50 Synth Strings 3, 62/63 Synth Brass, 8:62/8:63 Synth Brass 3/4, 8:48 Orchestral Pad, 9:125 Burst Noise.

### Classic synth roles in GM
| Role | Recipe |
|---|---|
| Arpeggio | 80/81 (or 5 EP2) 16ths or 16th triplets, note length 60-80 %, velocity pattern accenting the first of each group; add a delay feel with a second track 3/16 later (360 ticks) at -12 velocity, panned opposite. |
| Sub bass | 8:80 Sine Wave, one note at a time, C1-C3 only; layer under 38/39 or 33 an octave down. |
| Pluck | 81 or 90 with very short notes (60-100 ticks) + reverb; 108 Kalimba or 45 Pizz for organic plucks. |
| Supersaw-style pad | 81 x3 channels: detune 0, +12, -12 cents (pitch bend or RPN 1), pan 32/64/96; or 81 + 90 + 50. Chords in C3-C5. |
| Sweep / riser | 95 Pad 8 Sweep, or CC11 crescendo + pitch bend up 12 over 2-4 bars on 81/103; 119 Reverse Cymbal under it. |
| Pad bed | 89 + 49 strings, slow CC11 swells. |
| Chip lead | 80 + vibrato via pitch bend (delayed ±20-30 cents, 6 Hz) and fast arpeggio chords (32nds cycling the triad). |

**Vibrato / LFO**: CC1 gives LFO vibrato at the preset's fixed rate (depth up to ~±35 cents at 127). For delayed or custom-rate
vibrato, write pitch-bend sine points every 20-30 ticks; start 150-300 ms into the note.

**What GM synths cannot do**: real filter sweeps or resonance (CC74 does nothing in FluidSynth+FluidR3), envelope
edits (CC72/73 ignored), unison detune within one voice, sidechain pumping (fake with CC11 dips after each kick:
CC11 40 on the kick, back to 127 over 240 ticks), wavetable motion, FM depth changes.
**What works for "filter" motion**: (1) crossfade a dark and a bright program on two channels with opposite CC11
ramps (e.g. 89 Warm -> 81 Saw); (2) per-stem ffmpeg filters in `render.py --stem-fx PORT=CHAIN` (static
low-pass/high-pass/EQ is proven in house; a time-varying cutoff via ffmpeg commands is untested); (3) built-in
sweeps (95, 102, 103).

---

## 12. SNES voices (S-DSP)

House pipeline: `tools/snes/` (SPEC.md). MIDI tracks 1-8 = voices 0-7, each monophonic; channel
10 drum hits from any voice; `bank.py` renders FluidR3 one-shots to BRR; `snes_song.json` holds instruments.

### What the chip does
| Feature | Facts | Composing consequence |
|---|---|---|
| Voices | Exactly 8, 32 kHz output, 16-bit mix | Every note-on must fit 8 voices; driver errors on a 9th or on overlap in a track. |
| Sound RAM | 64 KB total: driver ~6 KB, sequence ~6-8 KB, sample directory, samples, echo buffer | House banks: 11-14 samples, ~35-37 KB. |
| BRR samples | 9 bytes per 16 samples (~0.56 B/sample): 1 s at 32 kHz = 18 KB, at 16 kHz = 9 KB. House tonal loops: 0.1-0.5 s, 1-5 KB each, root around C4 at ~16.7 kHz. | Short looped samples; attacks are fake; long decays impossible except by looping a tail. |
| Pitch | 14-bit register, max 0x3FFF ~ 4x the native rate. A C4 sample at ~16.7 kHz tops out near B6. | Root high instruments (bells, music box) high (house: mbox at C6), low ones low (sub at C3, 4.2 kHz). |
| Interpolation | 4-point Gaussian: soft, slightly muffled highs | The "warm SNES blur": brighten samples before encoding if needed. |
| ADSR | Attack AR 0-15 (4.1 s ... instant), decay DR 0-7, sustain level SL (1/8 ... 8/8), sustain rate SR 0-31 (0 = hold) | Pads: slow attack + hold; plucks/bells: instant attack, decay to 4-6/8, long SR fade; drums: instant, ring on. |
| GAIN | direct, linear/exp decrease, linear/bent increase | Soft releases (house: GAIN exp on note-off, 110-870 ms); reverse cymbal = linear increase over 2 s. |
| Echo | Delay EDL x 16 ms (EDL 5 = 80 ms, 10 KB RAM; max 240 ms = 30 KB), feedback EFB, 8-tap FIR, per-voice on/off | The echo **is** the room. FIR = the only filter on the chip (on the echo path). House: EVOL 44-52, EFB 72-84, low-pass FIR. Echo off on bass, kick, sub (keeps the low end clean). |
| Noise | One global LFSR noise generator, 32 rates; any voice can play it instead of its sample | Hats, wind, surf, explosions with ADSR shaping. All noise voices share one noise pitch. |
| Pitch modulation | Hardware PMON (voice n modulated by voice n-1) exists | **Not in the house model** (not in SPEC.md): don't rely on it. Vibrato is done by rewriting the pitch register (driver `vibrato`). |
| Volume | 7-bit per side per voice; volume slides = register writes | Very quiet passages lose resolution; dynamic range narrower than GM (house: 30 LU build vs 48 in GM). |
| No filters | Except echo FIR | Brightness changes = change sample or instrument. |

### The sound of the era
Short looped samples (audible loop "buzz" on sustained notes), Gaussian softness, bright forward leads (horn,
trumpet, flute, square-ish), echo-washed pads and strings, punchy dry kick and bass, noise hats, timpani and
orchestra hits standing in for a full orchestra, vibrato on leads, fast arpeggios.

### Idiomatic 16-bit orchestration
| Trick | How |
|---|---|
| Arpeggios for chords | One voice cycles the triad in 32nds or 16ths (CC68 legato in house MIDI = pitch change only, no re-key) so it shimmers as a chord. Thin 4-note chords to 3 by dropping the 5th. |
| Voice stealing for accents | Crashes, gongs, bells get no voice of their own: each steals the voice where it costs least (priority x beats lost); sustained pads re-strike after. Log every steal. |
| One voice, many instruments | A voice changes instrument per section (V1: music box -> clarinet -> horn -> trumpet as the theme grows). |
| Drum kit on one voice | Kick, snare, hat share a voice; each hit cuts the last. Put fills where nothing else needs the voice. Hats from noise (no RAM). |
| Pads vs melody priority | Melody, bass, drums are sacred; pads and inner voices give way. Pads can drop to 2 notes or become an arpeggio. |
| Make 8 voices huge | Octave doubling (two voices on the theme, or echo feeding back the line); detuned pairs (same sample, ±6-15 cents) for chorus width; rhythmic interlock (two voices alternating 16ths sound like four parts); long echo on pads, dry punchy bass; each statement of the theme moves to a bigger voice. |
| Bass climbing / gliding pads | Pitch-register glides (pitch bend range 12) cost no voices. |
| Crescendo | Driver volume slides from CC11 (house used 1,283 writes in one cue). |
| Timpani as toms | One timpani sample pitched up = toms; crash a 5th up with a short envelope = ride. |

---

## 13. GM program table 0-127 (FluidR3_GM)

0-based numbers. "Top" = FluidR3 goes silent above that note (measured scan, 2026-11-17); otherwise samples
reach B7 or higher. Every preset plays down to C0 by stretching: respect the real range.

| # | Name | Family | Verdict (FluidR3) |
|---|---|---|---|
| 0 | Acoustic Grand Piano | Piano | Use: everything. |
| 1 | Bright Acoustic Piano | Piano | Use: pop/rock cutting piano. |
| 2 | Electric Grand Piano | Piano | Use: 80s CP feel. |
| 3 | Honky-tonk Piano | Piano | Use: saloon, broken/detuned. Avoid serious scenes. |
| 4 | Electric Piano 1 | Piano | Use: Rhodes ballads, lo-fi. |
| 5 | Electric Piano 2 | Piano | Use: FM glassy 80s, arps. |
| 6 | Harpsichord | Piano | Use: baroque, courtly, eerie toys. |
| 7 | Clavinet | Piano | Use: funk 16ths. |
| 8 | Celesta | Chromatic perc | Use: magic, lullaby. |
| 9 | Glockenspiel | Chromatic perc | Use: sparkle doubling. |
| 10 | Music Box | Chromatic perc | Use: innocence, creepy toy. |
| 11 | Vibraphone | Chromatic perc | Use: jazz, soft ambience. |
| 12 | Marimba | Chromatic perc | Use: warm ostinati. |
| 13 | Xylophone | Chromatic perc | Use: bright runs, skeleton/comic. |
| 14 | Tubular Bells | Chromatic perc | Use: tolling, church; 8:14 Church Bell deeper (gong stand-in). |
| 15 | Dulcimer | Chromatic perc | Use: folk/medieval hammered strings. |
| 16 | Drawbar Organ | Organ | Use: rock/gospel organ. |
| 17 | Percussive Organ | Organ | Use: key-click organ stabs. |
| 18 | Rock Organ | Organ | Use: overdriven rock organ. |
| 19 | Church Organ | Organ | Use: principal chorus. Top C7 (break mixtures back). 8:19 for 16'/32'. |
| 20 | Reed Organ | Organ | Use: harmonium, soft reed stop; TimGM6mb 100:20 buzzier. |
| 21 | Accordion | Organ | Use: folk, café; 8:21 Italian musette. |
| 22 | Harmonica | Organ | Use: blues, western. Top B6. |
| 23 | Tango Accordion | Organ | Use: bandoneon, tango. |
| 24 | Nylon Guitar | Guitar | Use: classical, flamenco, intimate. |
| 25 | Steel Guitar | Guitar | Use: folk strums. |
| 26 | Jazz Guitar | Guitar | Use: clean warm comping. Top B6. |
| 27 | Clean Guitar | Guitar | Use: clean arps, funk. |
| 28 | Muted Guitar | Guitar | Use: palm-mute layer, funk. Top B5. |
| 29 | Overdriven Guitar | Guitar | Use: crunch, layer with 30. |
| 30 | Distortion Guitar | Guitar | Use: metal rhythm/lead. 8:30 Feedback for long screams. |
| 31 | Guitar Harmonics | Guitar | Avoid: silent above C6. |
| 32 | Acoustic Bass | Bass | Use: upright jazz, folk. |
| 33 | Finger Bass | Bass | Use: pop/funk bass. Top B5 (33-37). |
| 34 | Pick Bass | Bass | Use: rock/metal bass. |
| 35 | Fretless Bass | Bass | Use: slides, ballads. |
| 36 | Slap Bass 1 | Bass | Use: funk slap. |
| 37 | Slap Bass 2 | Bass | Use: brighter slap. |
| 38 | Synth Bass 1 | Bass | Use: 80s/EDM bass. |
| 39 | Synth Bass 2 | Bass | Use: rounder synth bass. Top B6. |
| 40 | Violin | Strings | Use: solo violin. Top E7, weak note near A6. 8:40 Slow Violin for legato. |
| 41 | Viola | Strings | Use: solo viola. Top B6. |
| 42 | Cello | Strings | Use: solo/section cello. |
| 43 | Contrabass | Strings | Use: low bass only. **Top G#3**. |
| 44 | Tremolo Strings | Strings | Use: tension, shimmer. Top C7. |
| 45 | Pizzicato Strings | Strings | Use: pizz section. Top B6. |
| 46 | Orchestral Harp | Strings | Use: arpeggios, glissandi. |
| 47 | Timpani | Strings | Use: timpani. Top C7. |
| 48 | String Ensemble 1 | Ensemble | Use: main string section. Top C7. |
| 49 | String Ensemble 2 | Ensemble | Use: slow-attack soft strings. |
| 50 | Synth Strings 1 | Ensemble | Use: 80s string pad. |
| 51 | Synth Strings 2 | Ensemble | Use: softer synth strings. |
| 52 | Choir Aahs | Ensemble | Use: big choir. Top C#7. |
| 53 | Voice Oohs | Ensemble | Use: humming, intimate choir. Top C7. |
| 54 | Synth Voice | Ensemble | Use: sci-fi vocal pad. |
| 55 | Orchestra Hit | Ensemble | Use: 90s stabs, retro boss hits. Avoid modern realism. Top B6. |
| 56 | Trumpet | Brass | Use: fanfares, leads. |
| 57 | Trombone | Brass | Use: chorales, low brass. Top B6. |
| 58 | Tuba | Brass | Use: brass bass. Top B4. |
| 59 | Muted Trumpet | Brass | Use: harmon/straight mute, jazz, distant calls. Top B6. |
| 60 | French Horn | Brass | Use: horns, heroic unison. Top B6. |
| 61 | Brass Section | Brass | Use: stabs, quick full brass. 8:61 Brass 2. |
| 62 | Synth Brass 1 | Brass | Use: 80s brass stabs. |
| 63 | Synth Brass 2 | Brass | Use: softer synth brass. |
| 64 | Soprano Sax | Reed | Use: smooth solos. Top B6. |
| 65 | Alto Sax | Reed | Use: jazz/pop solo. Top B5. |
| 66 | Tenor Sax | Reed | Use: rock/jazz lead. |
| 67 | Baritone Sax | Reed | Use: section bottom. Top B4. |
| 68 | Oboe | Reed | Use: pastoral/lament solos. Top B6. |
| 69 | English Horn | Reed | Use: melancholy solos, duduk stand-in. Top C6. |
| 70 | Bassoon | Reed | Use: bass, comic staccato. Top B5. |
| 71 | Clarinet | Reed | Use: clarinet; 8vb for bass clarinet. |
| 72 | Piccolo | Pipe | Use: top doubling, marches. |
| 73 | Flute | Pipe | Use: flute, alto flute low. |
| 74 | Recorder | Pipe | Use: medieval, childlike. Top C7. |
| 75 | Pan Flute | Pipe | Use: Andean/pastoral, breathy. |
| 76 | Blown Bottle | Pipe | Use: eerie breathy tones. |
| 77 | Shakuhachi | Pipe | Use: Japanese flute colour. |
| 78 | Whistle | Pipe | Use: tin whistle, folk. |
| 79 | Ocarina | Pipe | Use: pure soft melody, harmonics stand-in. |
| 80 | Lead 1 (square) | Synth lead | Use: chiptune. |
| 81 | Lead 2 (sawtooth) | Synth lead | Use: bright leads, supersaw stacks. |
| 82 | Lead 3 (calliope) | Synth lead | Use: carnival. |
| 83 | Lead 4 (chiff) | Synth lead | Use: breathy lead. |
| 84 | Lead 5 (charang) | Synth lead | Use: synth-guitar lead. |
| 85 | Lead 6 (voice) | Synth lead | Use: vocal synth lead. |
| 86 | Lead 7 (fifths) | Synth lead | Use: 80s fifths lead; quiet. |
| 87 | Lead 8 (bass + lead) | Synth lead | Use: acid bass/lead. |
| 88 | Pad 1 (new age) | Synth pad | Use: bell pad. |
| 89 | Pad 2 (warm) | Synth pad | Use: warm dark bed (slow attack). |
| 90 | Pad 3 (polysynth) | Synth pad | Use: 80s stabs/pads. |
| 91 | Pad 4 (choir) | Synth pad | Use: airy choir pad. |
| 92 | Pad 5 (bowed) | Synth pad | Use: bowed glass, eerie (gap ~C#8-D8). |
| 93 | Pad 6 (metallic) | Synth pad | Use: cold sci-fi. |
| 94 | Pad 7 (halo) | Synth pad | Use: heavenly halo. |
| 95 | Pad 8 (sweep) | Synth pad | Use: built-in sweep, risers. |
| 96 | FX 1 (rain) | Synth FX | Use: twinkle texture. |
| 97 | FX 2 (soundtrack) | Synth FX | Use: dark film pad. |
| 98 | FX 3 (crystal) | Synth FX | Use: glass bells. |
| 99 | FX 4 (atmosphere) | Synth FX | Use: airy pluck-pad. |
| 100 | FX 5 (brightness) | Synth FX | Use: bright shimmer. |
| 101 | FX 6 (goblins) | Synth FX | Use: creepy texture; very quiet. |
| 102 | FX 7 (echoes) | Synth FX | Use: echo pad. Top D7. |
| 103 | FX 8 (sci-fi) | Synth FX | Use: alien textures. |
| 104 | Sitar | Ethnic | Use: sparingly; drone colour. |
| 105 | Banjo | Ethnic | Use: bluegrass, western. |
| 106 | Shamisen | Ethnic | Use: Japanese plucked colour. |
| 107 | Koto | Ethnic | Use: Japanese harp colour; 8:107 Taisho Koto. |
| 108 | Kalimba | Ethnic | Use: gentle ostinati. |
| 109 | Bagpipe | Ethnic | Use: Celtic/military, with drones. |
| 110 | Fiddle | Ethnic | Use: folk fiddle, erhu stand-in. Top E7, weak near A6. |
| 111 | Shanai | Ethnic | Use: nasal double-reed colour. |
| 112 | Tinkle Bell | Percussive | Use: crotales/sleigh shimmer. |
| 113 | Agogo | Percussive | Use: pitched bell pattern. |
| 114 | Steel Drums | Percussive | Use: Caribbean, hand pan stand-in. |
| 115 | Woodblock | Percussive | Use: pitched woodblock, col legno layer. |
| 116 | Taiko Drum | Percussive | Use: war drums (pitch it). |
| 117 | Melodic Tom | Percussive | Use: pitched toms, frame drums. |
| 118 | Synth Drum | Percussive | Use: 80s electronic tom. |
| 119 | Reverse Cymbal | Percussive | Use: swells into downbeats (quiet, builds). |
| 120 | Guitar Fret Noise | SFX | Use: realism layer, rarely. |
| 121 | Breath Noise | SFX | Use: breath layer for flutes/shakuhachi. |
| 122 | Seashore | SFX | Use: ambience. |
| 123 | Bird Tweet | SFX | Use: ambience. |
| 124 | Telephone Ring | SFX | Avoid in music. |
| 125 | Helicopter | SFX | Avoid; very quiet. |
| 126 | Applause | SFX | Avoid in music. |
| 127 | Gunshot | SFX | Use: rare hits; avoid otherwise. |

---

## 14. Pairing and doubling

### Classic doublings
| Doubling | Colour |
|---|---|
| Horn + cello (unison) | Warm, noble, romantic melody; the classic "heart" sound. |
| Flute + clarinet (octave, flute above) | Smooth, sweet, rounded upper melody. |
| Flute + oboe (unison) | Sweet with an edge; oboe gives focus. |
| Oboe + clarinet (unison) | Reedy blend, pastoral, slightly nasal. |
| Clarinet + viola | Dark velvet inner voice. |
| Bassoon + cello | Firm, woody bass or tenor line. |
| Bass clarinet + contrabass (8va apart) | Soft, dark, menacing low line. |
| Trumpet + xylophone | Bright, sharp attack; military or comic fanfare. |
| Trumpet + violins (unison/8va) | Heroic brilliance; trumpet adds point. |
| Horns + trombones (horns 8va) | Massive brass chorale. |
| Trombones + tuba + contrabass | The floor; dark power. |
| Violins + flute (8va up) | Airy shine on a string melody. |
| Violins + piccolo (2 octaves up) | Brilliant top for climaxes. |
| Glockenspiel + flute or violins | Sparkling, fairy-tale melody. |
| Celesta + harp | Magic, music box shimmer. |
| Piano + pizzicato | Crisp attack with string body. |
| Piano + harp (low) | Bell-like, epic bass notes. |
| Timpani + bass drum + low brass | Impact hits, trailer weight. |
| Choir (52) + strings (48) unison | Big, human pad; choir adds vowel, strings add sustain. |
| Choir men (T+B octaves) + low horns | Chanting warriors. |
| Organ + choir | Sacred, vast-church grandeur. |
| Distortion guitar + cello/basses | Metal-orchestral weight (keep guitar roots, strings the line). |
| Synth sub (8:80) + contrabass/tuba | Modern cinematic low end. |
| Saw lead (81) + strings 8va | Hybrid epic lead. |
| Marimba + pizzicato | Light, playful ostinato. |
| Harp + flute | Pastoral, gentle. |

### Combinations that mask or fight
| Combination | Problem | Fix |
|---|---|---|
| Low flute under any mid-range accompaniment | Flute below G4 vanishes | Thin the accompaniment, or move the flute up or to clarinet. |
| Horns in the middle vs trombones at f | Trombones bury horns | Horns double the line in octaves or rest; trombones lower. |
| Brass ff vs strings in the middle register | Strings inaudible | Strings very high (tremolo) or doubling brass; or drop brass dynamic. |
| Cello melody vs horns/trombones in the same register | Masked | Separate registers or rhythm. |
| Thirds/close chords below ~C3 | Mud | Use open 5ths/octaves low (see your theory reference for lower-interval limits). |
| Distortion guitar vs low strings/choir | Guitar eats 100-500 Hz | Strings up an octave, guitar roots only, EQ via stem-fx. |
| Cymbal crash vs high strings/choir sopranos | Wash covers the top | Crash on the downbeat, melody enters after. |
| Two lead melodies in the same octave | Confusion | Different octave, timbre or rhythm; one leads, one answers. |
| Sub bass + kick + contrabass + 8:19 32' all at once | Low-end overload, limiter pumping | Pick one owner of below 60 Hz per moment. |
| Piano pedal + string pad | Harmonic smear | Change pedal with each chord; thin the pad. |
| Oboe + trumpet (mute) in unison | Nasal clash, out-of-tune feel | Use one. |
| Choir Aahs (52) on fast lines | Slow attack smears | Keep choir on long notes; strings carry fast lines. |
