# Theory reference: harmony, voice leading, modes, rhythm, keys

Load this when you need depth: picking a harmonic language, writing a modulation, checking voice
leading, setting an odd meter, planning a climax. Note names use octave numbers (C4 = MIDI 60,
A4 = 69). Ticks assume PPQ 480 (quarter = 480, 4/4 bar = 1920).

## Contents
1. How to use this file + harmonic language picker + harmonic clarity (the house rule)
2. Common-practice harmony (functions, cadences, applied chords, mixture, sequences, suspensions, pedals, harmonic rhythm)
3. Voice leading (rules, when to break them, chord list to legato lines in MIDI)
4. Modes and synthetic scales
5. Chromatic harmony (N6, augmented sixths, dim7, half-dim, minor iv, chromatic VL chords)
6. Chromatic mediants and hexatonic poles
7. Post-tonal and modern colors
8. Modulation (techniques, key-feel table, modulating inside a loop)
9. Counterpoint
10. Melody
11. Rhythm and meter (odd meters, polyrhythm, metric modulation, tuplet and swing ticks, groove, tempo bands)
12. Keys (all 24, instrument practicalities)
13. Tension and release toolkit

## 1. How to use this file

**The default trap.** Unguided cues land on C minor, 4/4, slow tempo, plain minor triads and a
Neapolitan or dim7 climax. Before writing, answer these five, and change at least two from that default:
1. **Tonic and mode**: not C minor. Choose for color and instrument range (section 12) and for mode (section 4).
2. **Harmonic language**: pick one main language and one guest from the table below.
3. **Meter and groove**: is 4/4 really the best fit? Consider 6/8, 3/4, 7/8, half-time (section 11).
4. **Tempo band**: pick it for the game function, not by habit (section 11).
5. **Climax device**: pick from section 13 so it is not N6 or dim7 again. Pick the release too.

**How a card is laid out** (sections 4, 6, 7): Feel / Use / Build (3-5 steps) / Voice-lead / Risk.

### Harmonic language picker

| Language | Sound / emotion | Game uses | Signature move | Risk |
|---|---|---|---|---|
| Major, functional | clear, warm, open | town, title, victory, puzzle solved | IV-V-I with 4-3 sus | bland or childish if triads only |
| Major + modal mixture | bittersweet, nostalgic | ending, memory, home lost | I-iv-I, I-bVI-bVII-I | sentimental |
| Aeolian (natural minor) | stoic, sad, epic | dungeon, lament, map | bVI-bVII-i | **the default trap**, overused |
| Harmonic minor | dramatic, classical-dark | villain, boss intro | V7(b9)-i, aug-2nd melody | melodrama |
| Melodic minor | bittersweet, refined, urban | tech city, intrigue | IV-V-i in minor (major IV) | lounge jazz |
| Dorian | hopeful melancholy, folk, cool | field, rogue, puzzle loop | i-IV | static jam |
| Phrygian | menace, heat, ancient | desert, enemy base | bII-i | stock "evil" |
| Phrygian dominant | fierce, exotic | sorcerer, desert boss | bII-I | caricature if run-heavy |
| Lydian | wonder, float, flight | sky, magic, discovery | I-II | loses home |
| Lydian dominant | bright, mystical, quirky | fairy, workshop, airship | I7#11 vamp, II/I | cartoon |
| Lydian augmented | weightless, uncanny shimmer | dream, crystal cave | Imaj7#5 hover | no gravity |
| Mixolydian | heroic swagger, folk joy | overworld, festival, pirate | bVII-I, bVII-IV-I | rock cliche |
| Locrian | broken, unstable | corruption, glitch world | i° over pedal, bII-i° | no home: keep short |
| Altered dominant | maximum pull | the bar before arrival | V7alt-i | jazz flavor |
| Hungarian minor / double harmonic | ritual, ancient, ornate | temple, final dungeon | aug 2nds, bII-I | caricature |
| Functional chromatic (N6, aug6, dim7) | gothic drama | villain reveal, climax | Ger6-V | **the usual default**: ration it |
| Chromatic mediants | awe, wonder, heroic lift | reveal, triumph, new area | I-bVI-I, I-III | key drifts if chained |
| Hexatonic poles | supernatural awe-dread | eldritch boss, ghost | C-Abm | camp if always loud |
| Quartal / quintal | open, modern, cold-heroic | sci-fi, mountains, menus | planed 4th stacks | vague, static |
| Clusters | pressure, terror | horror, stealth | swelling m2 cluster | mud in low register |
| Octatonic | menace, mechanism, chase | boss, chase, lair | tritone-paired triads | samey if long |
| Whole-tone | dream, warp, confusion | flashback, teleport | aug triads planed | no direction |
| Pentatonic | innocent, open, puzzle-friendly | menus, puzzle board, village | sus2 planing | no tension |
| Planing | color without function | magic, haze, power riffs | parallel triads | no drive |
| Ostinato / pedal | drive, inevitability | battle, build, timer | chords moving over fixed bass | monotony |
| Polychords / bitonal | grandeur, scale, strain | final boss, cosmic | D/C, F#/C | noise |
| Lament / ground bass | fate, grief | tragedy, boss phase loop | chromatic descent | cliche: vary rhythm |

A good default aim (until the director's notes say otherwise): raw emotion, a singing melody, long builds
into big climaxes, flowing legato voice leading. Languages that serve that best: mixture, chromatic mediants, Dorian,
Lydian, Mixolydian, pedal-point builds, sequences, suspensions chains.

### Harmonic clarity (the house rule)

A cue can be big, full and sinister and still lose the listener when its progressions feel odd and
unexpected. So every phrase stands on a clear functional backbone
(T / PD / D) or an unmistakable modal center. Spend surprise on purpose: at the default dial about ONE
prepared chromatic event per phrase, at a structural point (phrase peak, cadence, section turn), reached
by smooth voice leading (common tones, half steps) and resolved so the ear understands it afterwards.
No strings of unrelated colorful chords. Whatever language you pick from the table above, this rule
sits on top of it.

| Event | Prepare | Resolve |
|---|---|---|
| Neapolitan (bII6) | As the predominant in place of iv or ii6; bass on scale degree 4, b2 in the melody | To V (or cad 6/4 then V); b2 falls to the leading tone, bass 4 to 5 |
| Augmented 6th (It/Fr/Ger) | Predominant over b6 in the bass, reached from iv or i6 by step | b6 and #4 open outward to the octave on 5 (Ger6 goes through the cad 6/4 to avoid parallel 5ths) |
| Chromatic mediant (I-bVI, I-III) | Keep a common tone in the top voice, move the others by half or whole step; best at a section turn | Return by the same common tone, or treat the new chord as a temporary tonic for a whole phrase |
| Borrowed iv / bVI in major | After IV or I; the b6 arrives a half step from 5 or 6 | iv-I (plagal shadow), bVI-bVII-I or bVI-V; b6 falls to 5 |
| Dim7 pivot | Reached by half-step bass motion; any of its notes can act as a leading tone | Respell as viio7 of the new key and resolve to its tonic (or cad 6/4) on a strong beat |
| Deceptive move (V-vi / V-bVI) | A full, convincing V (dominant pedal, leading tone in the melody) | Leading tone up, the rest by step; re-cadence properly within 2-4 bars |

**Surprise budget by dial** (the cue brief sets the dial):

| Dial | Chromatic events | Where | Allowed |
|---|---|---|---|
| Predictable | 0 per phrase (maybe one secondary dominant) | cadences only | V/V, plagal |
| Familiar and strong + 1-2 goosebumps (the default) | about 1 per phrase, 1-2 big ones per cue | phrase peak or cadence, prepared | borrowed iv/bVI, deceptive, one Neapolitan or mediant per section |
| Adventurous | 1-2 per phrase | peaks, turns, cadences | + aug 6ths, dim7 pivots, mediant key shifts |
| Strange | free, around a stated pitch center | anywhere | planing, polychords, clusters, with a pedal or ostinato as the anchor |

**Clash checklist** (`tools/harmony_audit.py` flags these; the auditor judges them):
- Melody against chord: no unresolved m2 or m9 between the melody and a chord tone in an exposed voice
  (top, bass, solo). A non-chord tone resolves by step within a beat.
- Ornamented against plain doublings: if one part ornaments a line (turns, pickups, early arrivals) and
  another doubles it plain, they clash on every ornament. Ornament all doublings the same way, or rest the
  doubling through the ornament.
- Cross-relations: avoid a note and its chromatic alteration in different voices back to back (F in the
  bass, F# in the soprano) unless that clash is the point.
- Lower-interval limits (the lowest pitch at which the lower note of each interval stays clear):

| Interval | Lowest clear pitch | Interval | Lowest clear pitch |
|---|---|---|---|
| m2 | E3 (52) | P5 | Bb1 (34) |
| M2 | Eb3 (51) | m6 / M6 | F2 (41) |
| m3 | C3 (48) | m7 / M7 | F2 (41) |
| M3 | Bb2 (46) | m9 / M9 | Eb2 (39) |
| P4 | A2 (45) | octave | anywhere |
| tritone | B2 (47) | | |

## 2. Common-practice harmony

### Functions
| Function | Major (D major) | Minor (B minor) | Job |
|---|---|---|---|
| Tonic (T) | I D, vi Bm, iii F#m (weak) | i Bm, bIII D, bVI G (as T substitute) | home, rest |
| Pre-dominant (PD) | IV G, ii Em, ii7, IV6, N6 Eb/G, aug6 | iv Em, iiø7 C#ø7, bVI G, N6 C, aug6 | move away, prepare |
| Dominant (D) | V A, V7, vii°, vii°7 (borrowed), cad 6/4 | V F#, V7, vii°7 A#°7, bVII A (weak, modal) | pull home |

Default flow: T -> PD -> D -> T. Reversing (D -> PD, "retrogression") sounds modal or rock;
use it on purpose (Mixolydian, Dorian).

### Cadences
| Cadence | Chords (D major / B minor) | Feel | Use |
|---|---|---|---|
| Perfect authentic | A7 -> D, both root pos, D on top | full stop | end of cue, victory |
| Imperfect authentic | A7 -> D/F# or 3rd on top | softer stop | mid-piece |
| Half | ... -> A (end on V) | question, comma | phrase 1 end, loop seam |
| Plagal | G -> D | warm amen | after a PAC, hymn ending |
| Minor plagal | Gm -> D | aching warmth | memory, farewell |
| Deceptive | A7 -> Bm (V-vi) | surprise, extend | delay climax by 4 bars |
| Strong deceptive | A7 -> Bb (V-bVI) | lift, gasp | pre-climax swerve |
| Phrygian half | Em/G -> F# in B minor (bass G3->F#3, upper E4->F#4) | archaic, suspense | slow intro end |

Deceptive V-vi: leading tone rises (C#->D), other upper voices fall; double the 3rd of vi.

### Secondary dominants and leading-tone chords
V/x = the major triad or dom7 a 5th above x. vii°7/x = dim7 a semitone below x.
| Target (D major) | V7/x | vii°7/x |
|---|---|---|
| ii Em | B7 (B D# F# A) | D#°7 |
| iii F#m | C#7 (C# E# G# B) | E#°7 |
| IV G | D7 (D F# A C) | F#°7 |
| V A | E7 (E G# B D) | G#°7 |
| vi Bm | F#7 (F# A# C# E) | A#°7 |
Rules: the new leading tone rises a semitone; the 7th falls a step. Chain them for momentum:
F#7 -> B7 -> E7 -> A7 -> D (each a dom7 down a 5th) = maximum forward pull.

### Modal mixture (borrowed from the parallel minor), shown in D major
| Chord | Notes | Feel |
|---|---|---|
| iv Gm | G Bb D | ache, bittersweet (best: IV -> iv -> I, B->Bb->A line) |
| bVI Bb | Bb D F | warm swell, heroic |
| bVII C | C E G | swagger, open sky |
| bIII F | F A C | bold, rugged |
| iiø7 Eø7 | E G Bb D | longing pre-dominant |
| v Am | A C E | soft, weary dominant |
| i Dm | D F A | sudden shadow |
| bII Eb | Eb G Bb | dramatic swerve (N) |
Mixture in minor goes the other way: Picardy I at the end, major IV (Dorian), major V.

### Sequences (energy machines; 2-3 links then break the pattern)
- **Descending fifths** (D major): D - G - C#° - F#m - Bm - Em - A - D. Alternate root and 1st
  inversion, or add 7ths in alternating voices (each 7th prepared, falls a step). Feel: inevitable, unwinding.
- **Descending thirds / stepwise bass**: D - A/C# - Bm - F#m/A - G - D/F# - Em - A.
  Bass D3 C#3 B2 A2 G2 F#2 E2 A2. Feel: lyrical, falling, aching. Great under a long melody.
- **Ascending 5-6** (build): D - Bm/D - Em - C#°/E - F#m - D/F# - G. Chromatic version:
  D - B7/D# - Em - C#7/E# - F#m. Bass climbs by step; each step is tonicized. Feel: rising pressure.
- **Rising step pairs**: (A7 -> D) (B7 -> E) (C#7 -> F#) up by whole step. Feel: escalation.
- **Descending 7-6 chain**: upper voices in 6ths above a stepwise falling bass, each beat-1 a 7th
  suspended from the previous chord, resolving to the 6th. Feel: sorrow, legato strings at their best.

### Suspensions
Preparation (consonant, same voice) -> suspension (strong beat, dissonant) -> resolution (down by step).
| Type | Example over G2 bass | Notes |
|---|---|---|
| 4-3 | C4 -> B3 over G chord | most common; warm |
| 9-8 | A4 -> G4 over G | do not have the resolution note in another voice above |
| 7-6 | over a 6 chord, 7 -> 6 | chains well |
| 2-3 (bass sus) | bass held while the chord changes above | the bass resolves down |
| 7-8 retardation | resolves UP (e.g. F#4 -> G4) | yearning |
Ticks: prep on beat 3 of bar 1 (960-1920), tie over the barline as the dissonance (1920-2400), resolve at 2400.
Stagger suspensions between voices (one per beat) for flowing legato texture.

### Pedal points
| Pedal | Feel | How |
|---|---|---|
| Tonic | home, stillness, ritual | chords wander above; the more distant, the more tension |
| Dominant | build, anticipation | 4-16 bars of V in bass under i, iv, bVI, N, aug6; resolve on the downbeat of the climax |
| Double (1+5) | drone, ancient, vast | open fifth in low strings/organ |
| Inverted (top) | glow, a held star | high violins or flute on 5 or 1 while harmony moves below |
| Internal | shimmer | violas trill or hold the middle |

### Harmonic rhythm (the energy you do not hear as tempo)
| Chord changes | Effect |
|---|---|
| 1 per 2-4 bars | calm, open, ambient, exploration |
| 1 per bar | moving, song-like |
| 2 per bar | driving, active |
| 1 per beat | push, climax approach |
| faster at a cadence, slower on arrival | classic build; the arrival chord held 2+ bars |
Rules: accelerate harmonic rhythm into a climax, then hold the climax chord. Keep a slow harmonic
rhythm under a busy melody, and fast harmony under long notes. Change chords on strong beats; a
change on a weak beat that is held over a strong beat sounds like syncopation.

## 3. Voice leading

### Rules (break them only on purpose)
| Rule | Detail |
|---|---|
| No parallel 5ths / 8ves | between any two independent voices; contrary 5ths and 8ves (5th to 12th) count too |
| No hidden (direct) 5ths / 8ves in outer voices | similar motion into a P5/P8 is ok if the soprano moves by step |
| Doubling | root first; never double the leading tone or a chordal 7th; in a 6/4 double the bass; in vi of a deceptive cadence double the 3rd |
| Tendency tones | 7 -> 1, chordal 7th -> down a step, 4 -> 3 over V7, b6 -> 5, #4 -> 5, b2 -> 1 |
| Spacing | S-A and A-T at most an octave apart; bass-tenor can be up to a 12th |
| Range (SATB) | S C4-G5, A G3-C5, T C3-G4, B E2-C4 |
| Motion | outer voices contrary when possible; at least one voice moves against the others |
| Common tones | hold them in the same voice (tie in MIDI) |
| Smallest motion | other voices to the nearest chord tone, step or common tone first |
| Leaps | after a leap above a 4th, step back the other way; no augmented leaps (except for color on purpose) |
| Voice crossing / overlap | avoid in close harmony; ok briefly in orchestral writing |
| Low-interval limits | approx. lowest safe: m2 E3, M2 Eb3, m3 C3, M3 Bb2, P4 Bb2, P5 Bb1, P8 anywhere |

### When to break them
- **Planing**: whole chords move in parallel; it is one thickened line, not counterpoint (section 7).
- **Power chords**: parallel 5ths/8ves in low brass or distorted synth for weight and drive (battle riffs).
- **Organum**: parallel 4ths/5ths under a chant line for ancient, sacred, monastic color.
- **Orchestral doubling**: a line doubled at the octave is one voice; that is not a parallel.
- **Pads**: soft pads can move in parallel thirds/sixths freely; keep pad voices within a 4th per move.

### Recipe: chord list to 4+ independent legato lines (MIDI)
1. Write the bass line first, then a top line in contrary motion; that outer frame is the piece.
2. For each change, hold every common tone in its voice (extend the note; do not re-strike).
3. Move every other voice to the nearest chord tone (0-2 semitones best, 3-4 ok, leaps rare).
4. Check every voice pair for parallel 5ths/8ves; fix by moving one voice the other way or by changing the doubling.
5. Stagger: delay one voice's move by 240 or 480 ticks to make a suspension or anticipation; one moving voice per beat keeps the texture flowing.
6. Give each line its own rhythm: bass on beat 1, an inner voice suspending into beat 2, another passing on beat 3.
7. Legato in MIDI: next note-on at or 10-20 ticks before the previous note-off for legato patches; a repeated
   pitch must have a gap (note-off 10-30 ticks before the next note-on) or many synths drop it.

**Worked example (B minor, 6 chords: Bm, G, D/F#, Em7, F#sus4, F#), 4 voices, one bar each, sus bar split:**

| Voice | Bm | G | D/F# | Em7 | F#sus4 | F# |
|---|---|---|---|---|---|---|
| S | B4 | (B4 held) | A4 | G4 | F#4 | (held) |
| A | D4 | (held) | (held) | (held) | C#4 | (held) |
| T | F#3 | G3 | A3 | B3 | (B3 held = sus) | A#3 |
| B | B2 | G2 | F#2 | E2 | F#2 | (held) |

Ticks: Alto D4 0-7680 (four bars, one common tone), C#4 7680-9600. Soprano B4 0-3840, A4 3840-5760,
G4 5760-7680, F#4 7680-9600. Tenor F#3 0-1920, G3 1920-3840, A3 3840-5760, B3 5760-8640 (prepared in
Em7, suspended over F#), A#3 8640-9600. Bass B2 0-1920, G2 1920-3840, F#2 3840-5760, E2 5760-7680, F#2 7680-9600.
No parallels; bass and soprano move in contrary motion into the F# octave.

## 4. Modes and synthetic scales

Examples use different tonics on purpose. Keep a mode clear: (1) pedal or repeat the tonic,
(2) put the characteristic note in an outer voice and on strong beats, (3) cadence with the
mode's own cadence, (4) avoid the chord that turns it into major or minor (usually a major V).

| Mode | Formula | Char note | Example |
|---|---|---|---|
| Ionian | 1 2 3 4 5 6 7 | 4 and 7 (functional) | C D E F G A B |
| Dorian | 1 2 b3 4 5 6 b7 | natural 6 | D E F G A B C |
| Phrygian | 1 b2 b3 4 5 b6 b7 | b2 | E F G A B C D |
| Lydian | 1 2 3 #4 5 6 7 | #4 | F G A B C D E |
| Mixolydian | 1 2 3 4 5 6 b7 | b7 | G A B C D E F |
| Aeolian | 1 2 b3 4 5 b6 b7 | b6 | A B C D E F G |
| Locrian | 1 b2 b3 4 b5 b6 b7 | b5 | B C D E F G A |
| Harmonic minor | 1 2 b3 4 5 b6 7 | 7 with b6 (aug 2nd) | F# G# A B C# D E# |
| Melodic minor | 1 2 b3 4 5 6 7 | b3 with 6 and 7 | G A Bb C D E F# |
| Phrygian dominant (HM5) | 1 b2 3 4 5 b6 b7 | b2 with 3 | E F G# A B C D |
| Lydian dominant (MM4) | 1 2 3 #4 5 6 b7 | #4 with b7 | D E F# G# A B C |
| Altered (MM7) | 1 b2 #2 3 b5 #5 b7 | all altered tones | E F G G# Bb C D |
| Lydian augmented (MM3) | 1 2 3 #4 #5 6 7 | #5 | F G A B C# D E |
| Hungarian minor | 1 2 b3 #4 5 b6 7 | #4 and 7 (two aug 2nds) | A B C D# E F G# |
| Double harmonic | 1 b2 3 4 5 b6 7 | b2 and b6 with 3 and 7 | E F G# A B C D# |

### Dorian (D)
- Chords: i Dm, ii Em, bIII F, **IV G**, v Am, vi° B°, bVII C. Cadences: IV-i, bVII-i, v-i.
- Feel: hope inside sadness, folk, cool, resilient. Use: open fields, rogue hideout, puzzle loops, travel.
- Build: 1) D2 pedal; 2) Dm-G-Dm-G to plant B; 3) add C and Am; 4) end bVII-IV-i (C-G-Dm).
- Voice-lead Dm->G: D4 holds, F4->G4, A4->B4 (char note on top). Avoid A major (V) or it becomes D minor.

### Phrygian (E)
- Chords: i Em, **bII F**, bIII G, iv Am, v° B°, bVI C, bvii Dm. Cadences: bII-i, bvii-i, iv-i.
- Feel: menace, heat, ancient ritual, stalking. Use: desert, enemy fortress, cult, stealth.
- Build: 1) E2 pedal in low strings; 2) melody leans on F4 resolving to E4; 3) Em-F-Em-Dm; 4) end F-Em.
- Voice-lead F->Em: F->E, A->G, C->B (all steps down: menace by semitones). Avoid B major.

### Lydian (F)
- Chords: I F, **II G**, iii Am, #iv° B°, V C, vi Dm, vii Em. Cadences: II-I, vii-I.
- Feel: wonder, flight, innocence, magic light. Use: sky, discovery, magic shop, title screen.
- Build: 1) F pedal; 2) alternate F and G/F (the G triad over F bass = Lydian in one chord); 3) Am, Em color; 4) G/F -> F.
- Voice-lead F->G/F: F2 holds, A3->B3, C4->D4 (or G4). Keep B (the #4) high and long. Avoid Bb (becomes Ionian).

### Mixolydian (G)
- Chords: I G, ii Am, iii° B°, IV C, v Dm, vi Em, **bVII F**. Cadences: bVII-I, bVII-IV-I, v-I.
- Feel: heroic swagger, folk joy, sun, adventure. Use: overworld, festival, pirate ship, heroic return.
- Build: 1) G-F-C-G (double plagal); 2) Dm as soft dominant; 3) melody stresses F; 4) end F-G with a 4-3 over G.
- Voice-lead F->G: F->G, A->B, C->D (parallel triads are fine here) or C holds as a sus over G.

### Aeolian (A)
- Chords: i Am, ii° B°, bIII C, iv Dm, v Em, **bVI F**, bVII G. Cadences: bVI-bVII-i, iv-i, v-i.
- Feel: stoic, epic, sad. Use: dungeon, lament, world map. Default trap: use only with a reason.
- Build: 1) Am-F (b6 color); 2) C-G (relative lift); 3) Dm-Em (soft dominant); 4) F-G-Am.
- Voice-lead F->G->Am: keep C on top through F and over G as a sus (C->B), then A; bass F-G-A by step.

### Locrian (B)
- Chords: i° B°, bII C, biii Dm, iv Em, bV F, bVI G, bvii Am. Cadences: bII-i°, bV-i° over B pedal.
- Feel: broken, unstable, wrong. Use: corrupted zone, glitch level, nightmare.
- Build: 1) B1 pedal; 2) B°-C-B°; 3) F/B (tritone over the pedal); 4) keep it short (8-16 bars), escape to Phrygian.
- Voice-lead C->B°: C->B, E->D, G->F. The pedal gives it a home it cannot give itself.

### Harmonic minor (F#)
- Chords: i F#m, ii° G#°, III+ A+, iv Bm, **V C#**, VI D, vii°7 E#°7. Cadences: V(7)-i, vii°7-i, VI-V.
- Feel: dramatic, classical-dark, fated. Use: villain theme, boss intro, cutscene drama.
- Build: 1) i-iv; 2) VI-ii°; 3) V7 with b9 (D on top); 4) i, or deceptive V-VI.
- Voice-lead: E# -> F# rises; the b6 (D) falls to C#. The aug 2nd D-E# in melody is the signature; use it once per phrase.

### Melodic minor (G)
- Chords: i Gm(maj7), ii Am, III+ Bb+, **IV C**, V D, vi° E°, vii° F#°. Cadences: IV-V-i, ii-V-i.
- Feel: bittersweet, refined, intelligent, nocturnal. Use: tech city, intrigue, investigation, rain.
- Build: 1) Gm(maj7) hover; 2) Gm-C (bright IV); 3) Am-D; 4) back to Gm(maj7) or Gm6.
- Voice-lead Gm->C: G holds, Bb->C, D->E. Keep F# (raised 7) for the V chord only.

### Phrygian dominant (E)
- Chords: **I E**, **bII F**, iii° G#°, iv Am, v° B°, bVI+ C+, bvii Dm. Cadences: bII-I, iv-I, bvii-I.
- Feel: fierce, exotic, hot, sorcery. Use: desert boss, sorcerer, arena.
- Build: 1) E-F-E over E pedal; 2) Dm-E (bvii-I); 3) Am-E; 4) F-E with a b2-1 in the top voice.
- Voice-lead F->E: F->E, A->G#, C->B. Treat as a home key, not V of A.

### Lydian dominant (D)
- Chords: **I7 D7(#11)**, II E, iii° F#°, #iv° G#°, v Am, vi Bm, bVII+ C+. Cadences: II-I7, v-I.
- Feel: bright, mystical, playful, a little odd. Use: fairy, workshop, airship, toy level.
- Build: 1) D7#11 vamp (D F# A C G#); 2) E/D; 3) Am-D; 4) Bm-C+-D.
- Voice-lead: hold C (b7) and G# (#11) as a tritone shimmer on top; move the bass and middle only.

### Altered (E, resolving to A minor or A major)
- Use as a dominant only: E7alt -> Am. Upper structures: C/E (E7#5#9), Bb/E (E7b5b9).
- Feel: maximum dominant pull, sophistication. Use: the last bar before a big arrival.
- Voice-lead: G->A (or G#->A), F->E, C->C or B, Bb->A, D->C. Everything falls into the target.

### Lydian augmented (F)
- Chords: **I+ Fmaj7#5** (F A C# E), II G, III A, #iv° B°, #v° C#°, vi Dm, vii Em.
- Feel: weightless, shimmering, uncanny calm. Use: dream, crystal cave, fairy pool, afterlife.
- Build: 1) Fmaj7#5 hold; 2) G/F; 3) A/F; 4) return to Fmaj7#5 or slip to F major for relief.
- Voice-lead: keep F bass; move C# <-> D <-> C# and E <-> F# in upper voices.

### Hungarian minor (A)
- Chords: i Am (Am(maj7)), III+ C+, V E, bVI F, vii G#m. Melody lives on D#-E-F-E and F-G#-A.
- Feel: ancient, ritual, dark-ornate. Use: temple, final dungeon, ancient guardian.
- Build: 1) A pedal; 2) i with the D#-E melody; 3) F-E (bVI-V); 4) E7 -> Am.
- Risk: two aug 2nds sound like a costume; use them in one line, not everywhere.

### Double harmonic (E)
- Chords: I E, bII Fmaj7, iii G#m, iv Am, bVI+ C+. Cadences: bII-I, iv-I.
- Feel: ornate, sacred, sunbaked. Use: shrine, oasis, palace.
- Build: 1) E-F-E over E pedal; 2) Am-E; 3) melody F-G#-A-G#-F-E; 4) F-E.

## 5. Chromatic harmony

Examples in G minor and E minor. Remember: N6 and dim7 are the usual default; use them for one moment per cue, not as the climax engine.

### Neapolitan (bII, usually first inversion)
G minor: N6 = Ab major with C in the bass (C Eb Ab); double the bass. Go to V via cadential 6/4 or straight to V7.
Voicing chain: N6 C3 C4 Eb4 Ab4 -> cad 6/4 D3 Bb3 D4 G4 -> V7 D3 A3 C4 F#4 -> i G2 G3 Bb3 G4.
(Ab falls Ab4->G4->F#4->G4. Keep Ab and the following F# in the same voice: dim 3rd.)
Feel: anguish, tragic swerve. Alternative uses: root-position bII as a key area (Phrygian color), bII7 as a tritone sub.

### Augmented sixths (on b6 in minor; E minor shown)
| Type | Notes (E minor) | Resolution | Color |
|---|---|---|---|
| Italian It+6 | C E A# | C->B, A#->B, E->D# | spare, tense |
| French Fr+6 | C E F# A# | C->B, A#->B, E->D#, F#->F# | whole-tone, eerie |
| German Ger+6 | C E G A# | to cad 6/4 (G stays), then V; avoids parallel 5ths C-G -> B-F# | rich, dark |
Bass b6 falls to 5, top #4 rises to 5: the outward semitone wedge.

**Enharmonic reinterpretation:**
- Ger+6 C E G A# = C7 (C E G Bb) = V7 of F. E minor -> F major (up a semitone, shocking swerve).
- Any dom7 respelled as Ger+6 lands on V of the key a semitone below its natural target:
  B7 (V of E) as Ger+6 (B D# F# G##) -> A# -> D# minor. E minor -> D#/Eb (down a semitone, sinking).
- Fr+6 C E F# A# = Fr+6 of Bb minor (F# A# C E). Tritone pivot: E minor -> Bb.

### Diminished seventh as pivot (symmetric, 0-3-6-9)
G#°7 (G# B D F) in A minor. Respell any note as the root; it rises a semitone to the new tonic:
| Spelling | Resolves to |
|---|---|
| G# B D F | A / Am |
| B D F Ab | C / Cm |
| D F Ab Cb | Eb / Ebm |
| E# G# B D | F# / F#m |
One chord, four keys a minor third apart. Hold it, then pick a door. Feel: suspense, terror, "which way".

### Common-tone diminished seventh (embellishes a chord, does not modulate)
Formula over target chord root R: #2, #4, 6, R (R held).
F major: G# B D F -> F A C (G#->A, B->C, D->C, F holds). C major: D# F# A C -> C E G.
Feel: shimmer, warmth, a sigh on a held chord; great for a tonic chord that lasts 4 bars.

### Half-diminished
F#ø7 (F# A C E) in E minor = iiø7 -> B7 -> Em. Also reads as Am6 over F#.
Feel: yearning, unresolved love, unanswered question. Resolve one voice at a time (E->D#, C->B, A->A, F#->F#/B).
As color: alternate Dø7 and Fm6 (same notes) over different basses for a floating, longing loop.

### Minor iv in major (G major)
G -> C -> Cm -> G: inner line B3 -> C4 -> C4, E4 -> Eb4 -> D4. The Eb->D fall is the tear.
Variants: Cm6 (C Eb G A) -> G; Cm(add9) -> G; Ab (bII) -> G only as a dramatic Phrygian sting.

### Chromatic voice-leading chords
- **Line cliche (minor)**: Am, Am(maj7), Am7, Am6: inner line A-G#-G-F#. Mystery, noir, longing.
- **Line cliche (major)**: C, C+, C6, C7: G-G#-A-Bb. Rising hope, push to IV (F).
- **Chromatic passing dim7**: D - D#°7 - Em (bass D-D#-E). Smooth bass climb.
- **Chromatic slide**: Ab7 - G7 - C (parallel dom7s down by semitone into the target).
- **Chromatic wedge** (D major): Gm/Bb (Bb2 G3 D4 G4) -> Ger6 (Bb2 F3 D4 G#4) -> D/A (A2 F#3 D4 A4)
  -> A (A2 E3 C#4 A4). Top climbs G-G#-A while the bass falls Bb-A: the outward squeeze into V.

## 6. Chromatic mediants and hexatonic poles

Roots a third apart, at least one chord outside the key. Reference tonic C (transpose freely).

### From a major tonic (C major: C E G)
| Move | Target | Common tones | Voice leading | Feel |
|---|---|---|---|---|
| up M3 | E major | 1 (E) | C->B, E holds, G->G# | bright magic, sudden revelation |
| down M3 | Ab major | 1 (C) | C holds, E->Eb, G->Ab | warm swell, heroic sunrise, the world opens |
| up m3 | Eb major | 1 (G) | G holds, C->Bb, E->Eb | rugged strength, defiance, standing up |
| down m3 | A major | 1 (E) | E holds, C->C#, G->A | soaring brightness, flight, joy |
| up m3 minor | Eb minor | 0 | C->Bb, E->Eb, G->Gb | eclipse, sudden dark |
| down M3 minor | Ab minor | 0 | C->Cb, E->Eb, G->Ab (all semitones) | **hexatonic pole**: supernatural dread-awe |
| up M3 minor | E minor | 2 (diatonic) | C->B | soft shade |
| down m3 minor | A minor | 2 (diatonic) | G->A | relative sadness |

### From a minor tonic (C minor: C Eb G)
| Move | Target | Common tones | Voice leading | Feel |
|---|---|---|---|---|
| up M3 major | E major | 0 | C->B, Eb->E, G->G# | **hexatonic pole**: transformation, terrible wonder |
| down m3 major | A major | 0 | C->C#, Eb->E, G->A | miracle, light breaking in |
| up M3 minor | E minor | 1 (G) | C->B, Eb->E | melancholy lift |
| down m3 minor | A minor | 1 (C) | Eb->E, G->A | bittersweet clearing |
| up m3 minor | Eb minor | 1 (Eb) | C->Bb, G->Gb | deeper gloom |
| down M3 minor | Ab minor | 1 (Eb) | C->Cb, G->Ab | sinking, weight |

### Hexatonic cycle (one semitone per step, six chords)
C -> Cm -> Ab -> Abm -> E -> Em -> C. Each pair of opposite chords (C/Abm, Cm/E, Ab/Em) are poles.
Loop it slowly under a held melody for a vision or a transformation scene.

### How to use
- Hold the common tone in the top voice (a sustained high violin or flute) while the harmony shifts under it: the listener feels the floor move.
- Move all other voices by semitone or whole step; never leap a whole chord.
- Return: mediant out, mediant back (C-Ab-C), or chain equal steps home (C-E-Ab-C, C-Eb-F#-A-C).
- Heroic lift: I - bVI - bVII - I (C Ab Bb C); I - bIII - IV - I (C Eb F C); I - III - IV - I (C E F C).
- Threat: pole and back (C - Abm - C) with brass swell and low string tremolo.
- Wonder: I - III (C-E) at a quiet dynamic with harp and celesta, then hold E for 2 bars.

## 7. Post-tonal and modern colors

### Quartal and quintal
- Build: stack P4s (D3 G3 C4 F4) or P5s (C2 G2 D3 A3 E4). Add a M3 on top for warmth (D G C F A).
- Feel: open, modern, cold-heroic, vast. Use: sci-fi, mountains, menus, puzzle hub.
- Progression: 1) pick a mode (D Dorian); 2) plane a 3-note quartal stack up and down the scale over a D pedal;
  3) resolve to a stack containing the tonic and 5th. Voice-lead: move the stack by step; keep one note common when possible.

### Secundal clusters
- Build: 3-5 adjacent scale notes (E4 F#4 G4 A4) or chromatic (E4 F4 F#4 G4). Spread clusters wide in strings for less mud.
- Feel: pressure, dread, ice, held breath. Use: horror, stealth, timer pressure, the frame before a boss appears.
- Build in 3 steps: start with a single note, add one neighbor every 2 beats, swell with CC11, cut to silence or open fifth.
- Keep above C3. Below that, clusters turn to noise.

### Octatonic (two modes, three transpositions total)
- Half-whole on C: C Db Eb E F# G A Bb. Whole-half on C: C D Eb F F# G# A B.
- Half-whole on C holds major and minor triads and dom7s on C, Eb, F#, A (the 0-3-6-9 axis), two dim7s, and tritone pairs (C + F#).
- Feel: menace, machinery, chase, sorcery. Use: boss, chase, villain lair, puzzle with a ticking clock.
- Progression: 1) C - Eb - F# - A (minor-third chain of major triads); 2) stack C over F# (polychord); 3) ostinato C-Db-Eb-E; 4) exit by resolving one triad as V of a key.
- Voice-lead C->Eb: G holds, C->Bb, E->Eb. C->F#: C->C#, E->F#, G->A# (all small).

### Whole-tone
- Two collections: C D E F# G# A# and Db Eb F G A B. Chords: augmented triads, 7#5, 7b5, 9#5.
- Feel: dream, unreality, warp, flashback. Use: teleport, memory, magic effect, confusion status.
- Use 2-4 bars, then land on a real chord. Plane augmented triads by whole step; any note can lead anywhere.

### Hexatonic (augmented) scale
- C Eb E G Ab B (m3 + m2 alternating). Holds C, Cm, E, Em, Ab, Abm and C+.
- Feel: uncanny beauty, supernatural romance. Use: ghost, spirit realm, transformation.
- Progression: walk the hexatonic cycle (section 6) or alternate poles.

### Pentatonic harmony
- C major pentatonic C D E G A; A minor pentatonic A C D E G. Chords: sus2, sus4, add9, 6, 6/9, stacked 5ths.
- Feel: innocent, open, gentle, no friction. Use: puzzle board, menus, village, tutorial (nothing can sound wrong).
- Progression: plane sus2 chords (C-D-G, D-E-A, G-A-D) over a C pedal; add tension by moving the bass to a non-pentatonic note (F or B).

### Polychords and upper-structure triads
| Over C7 shell (C E Bb) | Triad | Result | Color |
|---|---|---|---|
| D major | D F# A | C13#11 | bright, Lydian dominant |
| Eb major | Eb G Bb | C7#9 | gritty |
| Ab major | Ab C Eb | C7#5#9 | dark, pulling |
| A major | A C# E | C13b9 | lush tension |
| F# major | F# A# C# | C7b5b9 | maximum clash |
Plain triad over triad: D/C = Lydian glow; Db/C = Phrygian menace; E/C = maj7#5 bloom; F#/C = tritone strain (climax only).
Voice: lower triad low and spread (C2 G2 E3), upper triad close and high (D5 F#5 A5) so the ear hears two layers.

### Slash chords
- Triad over a non-chord bass: G/C (Cmaj9 sus feel), F/G (soft dominant, sus), Bb/C (C9sus), D/E (E9sus4), Ab/Bb (Bb11).
- Use the bass line as melody and the triads as color. F/G -> C is a gentle release, never triumphant.

### Pedal-point harmony
- Fix the bass (and maybe 5th). Above it move: I - bVII/I - IV/I - I, or I - bII/I - I (Phrygian), or chromatic triads.
- Build: 1) pedal 8 bars; 2) chord rate doubles; 3) chords drift further away; 4) release by moving the bass on the climax downbeat.

### Planing
- Diatonic planing: same chord shape moving within the scale (qualities change). Gentle, modal.
- Chromatic (real) planing: exact shape moves chromatically (major triads C-Db-D). Power, strangeness, filmic weight.
- Use: chord-melody in brass, magic choirs, rock riffs.

### Ostinato-based harmony
- A 1-2 bar ostinato (8th notes in low strings or synth arpeggio) fixes the energy; harmony changes slowly above.
- Variation every 4-8 bars: change one note of the ostinato, change the chord above, add an octave.
- Use: battle, chase, timer, long builds.

### Bitonality
- Two keys at once in separate layers: C major in low strings, F# major in high winds. Keep each layer internally simple.
- Feel: strain, scale, two worlds colliding. Use: final boss, dimension rift. Resolve by letting one layer give in.

### Minor-major and split-third chords
- Am(maj7) A C E G#: noir, mystery, suspense; good as a tonic in spy/heist levels.
- Split third C E Eb G (E high, Eb low, or vice versa): grit, horror, blues-menace. Spread them an octave apart.

### Lydian-chromatic lift
- Raise the 4th to #4 then 5 over a static tonic: F4 (sus) -> F#4 -> G4 over C. Or I - II/I - I (C - D/C - C).
- Gives a glow and a lift without a key change. Use at the start of a melody's second phrase.

### Line cliches, lament bass, Andalusian, ground basses
- Lament bass (D minor): D-C#-C-B-Bb-A. Harmonize Dm, A/C#, Dm/C (or F/C), G/B, Gm/Bb, A. Diatonic version D-C-Bb-A.
- Andalusian (descending tetrachord): Am - G - F - E (i-bVII-bVI-V). In F# minor: F#m - E - D - C#.
- Ground bass / passacaglia: a 4-8 bar bass repeated unchanged; each pass adds a voice, a rhythm or an octave.
  Use for boss phases and long builds; vary the top every pass (melody, countermelody, canon, tutti).
- Avoid always descending: try an ascending ground (D-E-F#-G-A) for hope.

### "Epic" modal progressions (i-VI-III-VII is the default; rotate it or replace it)
| Progression (in E minor or E) | Mode | Feel |
|---|---|---|
| i - bVI - bIII - bVII (Em C G D) | Aeolian | stock epic; use sparingly |
| i - bVII - bVI - bVII (Em D C D) | Aeolian | grinding, tribal |
| i - IV - i - bVII (Em A Em D) | Dorian | proud, hopeful |
| i - bII - bVII - i (Em F D Em) | Phrygian | menace march |
| I - II - IV - I (E F# A E) | Lydian | wonder, flight |
| I - bVII - IV - I (E D A E) | Mixolydian | heroic swagger |
| i - bVI - IV - V (Em C A B) | minor + Dorian IV + major V | yearning lift |
| I - III - IV - iv (E G# A Am) | mediant + mixture | heroic then heartbreak |
| i - v - bVI - bIII - iv - i - iv - V | descending-4ths minor | stately, legato |
| I - bVI - bVII - I (E C D E) | mixture | triumphant arrival |

## 8. Modulation

### Techniques
| Technique | How | Example | Feel |
|---|---|---|---|
| Pivot chord | a chord in both keys becomes PD of the new key | D major -> A: Bm (vi of D = ii of A) -> E7 -> A | smooth |
| Common tone | hold one note, change everything under it | C major chord, hold E4, -> A major (E is 5th) | magical |
| Chromatic (voice-leading) | one voice moves by semitone into the new key's dominant | G -> G#°7 -> Am (A minor) | elegant |
| Enharmonic dim7 | respell the dim7 (section 5) | G#°7 = B°7 -> C | dramatic door |
| Enharmonic Ger6 | dom7 <-> Ger6 | C7 as Ger6 of E minor -> B -> Em | dark swerve |
| Direct (phrase) | new key at a phrase start, no prep | end in D, begin next phrase in F | bold cut |
| Sequential | repeat a phrase on a new degree; stay there | phrase in D, repeat in E | escalation |
| Mediant | chromatic mediant move as new tonic | D -> F or D -> Bb | awe, lift |
| Tritone | Fr6 or tritone-sub pivot | E minor -> Bb | otherworldly |
| Relative | same signature | D -> Bm | mood flip |
| Parallel | same tonic | D -> Dm | sudden shadow or dawn |

### The truck-driver lift and better alternatives
Up a semitone at a chorus repeat sounds cheap. Better:
1. **Pivot through the new V**: before going D -> E, insert B7sus4 - B7 (two beats) so it is prepared.
2. **bVII as springboard**: going up a whole step, the old tonic becomes bVII of the new key (D is bVII of E): D - D - E feels Mixolydian and heroic.
3. **Mediant lift**: go up a major third (D -> F#) with a held common tone (F#) on top.
4. **Relative side-step**: go to the new key's relative minor first, then its major (D -> C#m -> E).
5. **Delayed**: change key mid-phrase on beat 3, not the downbeat; the melody carries the ear through.
6. **Chromatic bass climb**: D - D#°7 - E over one bar.
7. **Lydian pivot**: I - II, then treat II as the new I (D -> E).
8. **Sequence it twice**: the last 2 bars of a phrase repeated a step higher twice, then the new key.

### What each target feels like (from a major tonic, D major)
| Target | Example | Feel |
|---|---|---|
| V (A) | up a 5th | brighter, more energy, small lift |
| IV (G) | down a 5th | relaxed, warmer, settling |
| vi / relative minor (Bm) | same notes | melancholy, inward |
| ii (Em) | | gentle shadow |
| iii (F#m) | | wistful, distant |
| parallel minor (Dm) | | sudden shadow, loss |
| +1 semitone (Eb) | | cheap lift unless prepared |
| +2 (E) | | strong heroic lift, final verse |
| bIII (F) | up m3 | bold, rugged |
| bVI (Bb) | down M3 | warm glow, nostalgia |
| III (F#) | up M3 | bright magic, startling |
| VI (B) | down m3 | uplift, brightening |
| tritone (Ab) | | alien, shock, another world |
| -1 semitone (C#/Db) | | deflation, sinking, dread |
| bII (Eb) as a key | | dramatic swerve |

### From a minor tonic (B minor)
| Target | Feel |
|---|---|
| III relative major (D) | hope, light, a memory |
| v minor (F#m) | darker, tense push |
| iv (Em) | deeper sorrow |
| parallel major (B) | triumph, sunrise, healing |
| bVI (G) | warm consolation |
| bVII (A) | stoic lift |
| +1 semitone minor (Cm) | tightening dread |
| +3 minor (Dm) | escalating danger (cycle of m3s) |
| -1 semitone (Bbm) | sinking, defeat |
| tritone (Fm) | nightmare |

### Modulating inside a game loop
- The loop's last bar must voice-lead into bar 1 exactly as if bar 1 followed it in the score. Write bar N+1 = bar 1 and check.
- Return routes: (a) end on V or a pivot of the home key; (b) equal-division cycles that come home by themselves:
  major thirds D -> F# -> Bb -> D (3 steps), minor thirds D -> F -> Ab -> B -> D (4 steps);
  (c) mediant out and back (D -> Bb -> D); (d) the B section in a near key, the last 2 bars back on home V.
- Keep the key change away from the seam; let the seam land on the home tonic or home V.
- MIDI: no note-off after the loop end tick; release sustain (CC64 = 0) and let tails end before the seam,
  or write the loop-intro tails into bar 1. Render loop x2 and listen to the seam before shipping.

## 9. Counterpoint

### Species principles (in brief)
| Species | Rule |
|---|---|
| 1st (note against note) | consonances only (P1, P5, P8, 3rds, 6ths); P4 is dissonant against the bass; contrary motion first |
| 2nd (2 against 1) | strong beat consonant; weak beat may be a passing dissonance |
| 3rd (4 against 1) | passing tones, neighbor tones, cambiata (step down, leap down a 3rd, step up) |
| 4th (syncopation) | suspensions: prepare, suspend, resolve down by step (7-6, 4-3, 9-8; 2-3 in the bass) |
| 5th (florid) | mix all; vary rhythm; climax note once |
General: no more than 3 parallel 3rds/6ths in a row; approach perfect intervals by contrary motion;
independence comes from rhythm and contour, not only from pitch.

### Invertible counterpoint
- At the octave (lines swap register): 5ths become 4ths, so treat 5ths as dissonances; prefer 3rds and 6ths.
- At the 12th: 6ths become 7ths, so avoid 6ths; 3rds become 10ths.
- At the 10th: parallel 3rds and 6ths become parallel 8ves and 5ths, so avoid them.
Use: a theme and countermelody that swap between cellos and violins in the second loop.

### Imitation, canon, fugato, stretto
- **Imitation**: a second voice repeats the motif 1-2 bars later at the octave, 5th or 4th.
- **Canon**: strict imitation for the whole phrase. Check each beat vertically; test with the melody against itself at the delay.
- **Fugato for battle builds**: subject (2-4 bars) in cellos/basses; answer a 5th up in violas; third entry violins;
  fourth entry horns or high winds an octave up. Each entry adds energy; the earlier voices continue in countersubject
  (rhythmically contrasting: long notes against the subject's 8ths, or 8ths against its long notes).
- **Stretto for climaxes**: entries overlap: first at the subject length, then half that, then one bar apart.
  The pile-up is the climax; land on a dominant pedal, then tutti tonic.

### Countermelody against a theme
1. Move when the theme holds; hold when the theme moves.
2. Contrary contour: theme rises, counter falls.
3. Different register (a 6th or 10th away on average) and timbre (horn under violin, cello under flute).
4. Start on a different beat (enter on beat 2 or the "and").
5. Use the chord's 3rd and 7th, the theme usually has roots and 5ths.

### Contrary-motion bass
Bass falls while the melody rises (and vice versa) at every important arrival. A rising melody over a falling bass = opening wide = climax.

### Keeping 4-8 lines clear in a MIDI mockup
- One line per register band (about an octave each); avoid two lines in the same octave with the same timbre.
- Distinct timbres per line; distinct rhythms (one long, one moving, one in 8ths, one in syncopation).
- Stagger note-ons (no more than two lines start a new note on the same tick unless it is a hit).
- Velocity and CC11 (expression) shape each line separately; the line with the theme sits 10-20 velocity above.
- Pan the lines apart (GM CC10): bass center, inner lines L/R 30-45 degrees, theme near center.
- Thin the middle: when the texture gets thick, cut doubling first, not lines.
- Check each line soloed: it must sing on its own.

## 10. Melody

### Contour and range
| Contour | Feel | Use |
|---|---|---|
| Arch (up, then down) | complete, satisfying | main themes |
| Inverted arch | sigh, then rise | laments that recover |
| Ascending | hope, striving | heroic, build |
| Descending | resignation, peace | ending, lullaby |
| Wave | flowing, narrative | exploration |
Range: singable theme 1 octave to an octave + 4th; SNES-style instrumental theme 1.5-2 octaves.

### Climax note
- One highest note per phrase group (8-16 bars), placed about 60-75% through, on a strong beat, held.
- Approach it by step or after a run; reach it on a non-tonic chord tone (3, 5, 9) over a strong chord (IV, bVI, V/V).
- Hold back the top note until the climax; earlier phrases peak 2-3 steps lower.

### Step/leap balance
- About 65-75% steps. After a leap larger than a 3rd, step back the other way (gap fill).
- Emotional leaps: rising 6th (yearning), octave (heroic), falling 5th (resolve). Use one per phrase.

### Sequences and motivic rhythm
- A 1-2 bar motif repeated 2-3 times, each a step higher (rising sequence) or lower; break the pattern on the 3rd or 4th time.
- Keep the motif's rhythm fixed and vary pitch; the rhythm is the hook.
- Phrase forms: period (4 bars question ending on V + 4 bars answer ending on I) and sentence (1 + 1 + 2: idea, repeat, development).

### Tension notes
- Appoggiatura: non-chord tone on a strong beat resolving by step (the emotional "catch").
- 9th, 11th, 13th, #4, b6 over the chord on long notes; resolve or hold them deliberately.
- Leading tone held across the barline before resolving.

### Singable vs instrumental
| Singable | Instrumental (virtuoso) |
|---|---|
| range <= octave + 3rd | 2+ octaves |
| mostly steps, breath every 2-4 bars | arpeggios, scale runs, octave leaps |
| long notes on vowels | 16ths, triplet runs, grace notes |
| tessitura in one comfortable band | register leaps for drama |

### SNES-era melody traits (8-voice limit thinking)
- Melody carries everything: wide range, clear hook rhythms (dotted 8ths, triplet pickups), memorable in 2 bars.
- Arpeggiated harmony in a fast separate voice (16th or 32nd broken chords) instead of sustained pads.
- Ornaments: quick grace-note slides (60-120 ticks), mordents, trills on long notes, pitch bend up into notes, delayed vibrato (start after 240 ticks).
- Echo/delay as part of the writing (dotted 8th echo = 360 ticks at a lower velocity).
- Octave doubling of the melody in a second voice for the climax; harmony in 3rds/6ths with the melody for warmth.
- Bold modulations at the loop's B section, then a return; long notes at the phrase peak.

## 11. Rhythm and meter

### Simple vs compound and the common meters
| Meter | Bar ticks | Feel | Use |
|---|---|---|---|
| 2/4 | 960 | march, urgent, simple | chase, retro action |
| 3/4 | 1440 | waltz, lyrical, turning | town, memory, music box |
| 4/4 | 1920 | neutral, square | everything (the default) |
| 6/8 | 1440 | lilting, rolling, 2 big beats | sea, travel, heroic gallop |
| 9/8 | 2160 | rolling triple-compound, expansive | field, flight |
| 12/8 | 2880 | broad swaying, blues or epic | big hymn, slow battle |
| 3/2 | 2880 | stately, broad | ceremony, sacred halls |

### Odd meters (8th = 240 ticks, 16th = 120)
| Meter | Bar ticks | Groupings | Beat ticks (accents) | Feel |
|---|---|---|---|---|
| 5/4 | 2400 | 3+2 or 2+3 | 0, 1440 (3+2) | restless march, lopsided, ominous |
| 5/8 | 1200 | 2+3, 3+2 | 0, 480 (2+3) | skipping, nervous, quick |
| 7/8 | 1680 | 2+2+3, 3+2+2, 2+3+2 | 0, 480, 960 (2+2+3) | driving, limping charge, battle with an extra kick |
| 7/4 | 3360 | 4+3, 3+4 | 0, 1920 (4+3) | heavy, grinding, colossal boss |
| 9/8 aksak | 2160 | 2+2+2+3 | 0, 480, 960, 1440 | dance, frantic, folk festival |
| 11/8 | 2640 | 3+3+3+2, 2+2+3+2+2 | 0, 720, 1440, 2160 (3+3+3+2) | unpredictable, mechanical boss |
| 13/8 | 3120 | 3+3+3+2+2, 4+4+5 (as 2+2+2+2+3+2) | 0, 720, 1440, 2160, 2640 | chaos, final boss |
| 15/16 | 1800 | 3+3+3+3+3, 4+4+4+3 | 0, 360, 720, 1080, 1440 | shimmering, quick, precise |
Accents in MIDI: group starts at velocity +15 to +25; the long group (3) gives the "limp". In exploration,
keep odd meters soft (harp, plucks); in battle, put the group starts on drums and low brass.

### Mixed and changing meters, additive rhythms
- Alternate 4/4 + 3/4 (7 beats) for a tilt; 3/4 + 3/4 + 2/4 for a stumble before a hit.
- Insert one 2/4 bar to delay an arrival; one 5/4 bar to stretch a cadence.
- Additive rhythm inside 4/4: 3+3+2 (eighths: 0, 720, 1440) is the engine of most driving grooves; 3+3+3+3+4 in 16ths over 2 bars.

### Hemiola
- 3/4 bars felt as one bar of 3/2 (two bars of 3 become three groups of 2) before a cadence: broadening.
- In 6/8: switch from 2 dotted quarters to 3 quarters (0, 480, 960) for a lift.

### Syncopation
- Anticipate the downbeat by an 8th (note-on at 1680 instead of 1920) for push.
- Tie across beat 3 (note-on at 720, held to 1200) for a lifting feel.

### Polyrhythm (exact ticks)
| Ratio | Span | Ticks |
|---|---|---|
| 3:2 | half note (960) | 3 x 320 vs 2 x 480 |
| 4:3 | dotted half (1440) | 4 x 360 vs 3 x 480 |
| 5:4 | whole bar (1920) | 5 x 384 vs 4 x 480 |
| 3:4:5 | whole bar (1920) | 640 / 480 / 384 |
| 2:3 in 6/8 | 1440 | 2 x 720 vs 3 x 480 |

### Polymeter
- A 5-beat ostinato (2400 ticks) over 4/4 realigns after 5 bars (20 beats). A 3-beat cell over 4/4 realigns after 3 bars.
- A 7-eighth cell (1680) over 4/4 realigns after 7 bars. Great for long builds: the realignment can be the climax downbeat.

### Metric modulation
Rule: new bpm = old bpm x (old note value / new note value), where each "note value" is how many of the
pivot note fit in one beat of that meter.
| Pivot | Old (q = beat) | Becomes | New bpm |
|---|---|---|---|
| triplet 8th (3 per beat) | q = 120 | new 8th (2 per beat) | 120 x 3/2 = 180 |
| dotted quarter (2/3 per beat) | q = 120 | new quarter (1 per beat) | 120 x (2/3)/1 = 80 |
| 8th (2 per beat) | q = 90 | new quarter (1 per beat) | 90 x 2/1 = 180 |
| quintuplet 16th (5 per beat) | q = 120 | new 16th (4 per beat) | 120 x 5/4 = 150 |
| quarter triplet (1.5 per beat) | q = 120 | new quarter | 120 x 1.5 = 180 |
| quarter (old) | q = 120 | new dotted quarter in 6/8 | dotted-q = 120 (8ths 360/min) |
MIDI tempo meta = 60,000,000 / bpm microseconds per quarter: 120 -> 500000, 180 -> 333333, 80 -> 750000, 150 -> 400000.
Alternative without a tempo change: keep the tempo map and write the new pulse as tuplets (180 bpm feel at 120 = triplet 8ths, 160 ticks).

### Tuplets in ticks (PPQ 480)
| Value | Ticks |
|---|---|
| quarter-note triplet | 320 |
| 8th triplet | 160 |
| 16th triplet / sextuplet 16th | 80 |
| quintuplet 8th (5 in a half) | 192 |
| quintuplet 16th (5 in a quarter) | 96 |
| septuplet 16th (7 in a quarter) | 480/7 = 68.57: use 69 68 69 68 69 68 69 |
| 9-tuplet 32nd | 53.33: use 53 53 54 repeating |
| dotted 8th / dotted quarter | 360 / 720 |

### Swing (per 8th-note pair = 480 ticks)
| Swing % | Long / short | Feel |
|---|---|---|
| 50 | 240 / 240 | straight |
| 54 | 259 / 221 | lilt |
| 58 | 278 / 202 | relaxed groove |
| 62 | 298 / 182 | medium swing |
| 66.7 | 320 / 160 | triplet swing |
| 75 | 360 / 120 | hard dotted shuffle |
16th swing: apply per 240-tick pair (66.7% = 160 / 80).

### Groove: energy without changing bpm
| Groove | Drums (4/4) | Perceived energy |
|---|---|---|
| Back-beat | kick 1 and 3, snare 2 and 4 | normal |
| Half-time | snare on 3 only, kick 1 | heavy, epic, half as fast |
| Double-time | snare every beat or 8ths, hats 16ths | frantic, twice as fast |
| Four-on-floor | kick every beat | relentless, dance, machine |
| Train / 16th pulse | 16th hats or strings | urgent momentum |
Builds: half-time verse -> back-beat -> double-time climax at one tempo.

### Tempo bands
| bpm | Energy | Use |
|---|---|---|
| 40-60 | still, grief, suspended | lament, death scene |
| 60-80 | awe, sorrow, calm | exploration, puzzle think-time |
| 80-100 | walking, curious | town, mystery |
| 100-120 | adventure, march | overworld, puzzle in motion |
| 120-140 | action | battle, chase |
| 140-160 | intense | hard battle, timer |
| 160-200 | frenzy (often felt half-time) | boss, final escape |

## 12. Keys

### All 24 keys
| Major | Sig | Rel minor | Notes |
|---|---|---|---|
| C | 0 | Am | plain, neutral; cello/viola open C gives a low tonic |
| G | 1# | Em | strings bright (G, D open); ideal for folk and pastoral |
| D | 2# | Bm | most resonant for strings; brilliant trumpet-in-D style fanfares |
| A | 3# | F#m | violins sing; joyful, bright |
| E | 4# | C#m | guitars and basses' open E; brilliant, hard on brass |
| B | 5# | G#m | gleaming, tense for winds |
| F# / Gb | 6# / 6b | D#m / Ebm | remote, glassy; fine in MIDI, notate as Gb for brass |
| Db | 5b | Bbm | warm, velvety; good for horns and harp (pedals) |
| Ab | 4b | Fm | soft, noble; brass and winds comfortable |
| Eb | 3b | Cm | heroic brass, warm winds; horn-friendly |
| Bb | 2b | Gm | band and brass home key; strong, round |
| F | 1b | Dm | pastoral, horns in F, warm |

| Minor | Sig | Rel major | Notes |
|---|---|---|---|
| Am | 0 | C | strings ok; plain, folk |
| Em | 1# | G | open E bass (E1) and cello/guitar resonance; dark but ringing |
| Bm | 2# | D | lonely, strong in strings |
| F#m | 3# | A | sharp, wistful |
| C#m | 4# | E | intense, guitar-friendly |
| G#m | 5# | B | tense, remote |
| D#m / Ebm | 6# / 6b | F# / Gb | very dark, remote |
| Bbm | 5b | Db | dark and soft; brass-friendly |
| Fm | 4b | Ab | deep, mournful brass |
| Cm | 3b | Eb | **overused default**; choose with a reason |
| Gm | 2b | Bb | brooding, good for violin (G open = tonic) |
| Dm | 1b | F | tragic, D open string resonance, strong cello |
Parallel key = same tonic, other mode (D major <-> D minor, 2# <-> 1b).

### Instrument practicalities
- Open strings: violin G3 D4 A4 E5; viola C3 G3 D4 A4; cello C2 G2 D3 A3; double bass E1 A1 D2 G2 (C1 with extension).
  Keys with tonic/dominant on G, D, A, E ring; drones and pedals on those notes are free resonance.
- Brass and winds favor flat keys (Bb, Eb, F, Ab); guitars favor E, A, D (open strings, power chords).
- Lowest notes (sounding): piano A0 (21), contrabassoon Bb0 (22), 5-string bass B0 (23), double bass E1 (28) or C1 (24) extended,
  tuba ~E1 (28) practical (pedals lower), bass guitar E1 (28), bassoon Bb1 (34), bass clarinet Bb1 (34) extended / D2,
  horn ~B1 (35) practical lower notes weak, cello C2 (36), trombone E2 (40) (pedal Bb1), guitar E2 (40),
  timpani ~D2 (38) on the largest drum, viola C3 (48), violin G3 (55).
- Tonic choice by bass: E, F, G tonics let the double bass and tuba play the low tonic (E1, F1, G1) with weight;
  C and D need the bass extension or octave up (C2/D2 is still strong on cello). Tonics below E1 need synth or organ.
- Timpani: tune to tonic and dominant within D2-A3; A minor/D minor/E minor sit well.

### Key choice in a mockup
- The tonic sets where every line sits. Transposing a theme up a 4th can lift the melody into the violins' brilliant E5-A5 band,
  or down into the warm cello A3-E4 band. Choose the key that puts the climax note where the lead instrument shines
  (violin around E6-A6 at climax, horn around F5, trumpet around Bb5-C6 sounding, flute D6-G6).
- Samples have different color by register; one key may sound darker than another simply because the low tonic hits a weaker sample zone.
- Vary keys across cues: list the keys of the last 3 cues and pick a new one at least a 3rd away.

## 13. Tension and release toolkit

### Tension devices, mild to extreme
| Rank | Device | Example | Note |
|---|---|---|---|
| 1 | add9 / add2 | D E F# A | soft color |
| 2 | sus2 / sus4 | D G A held | open question |
| 3 | 6/9, maj7 | Dmaj7 | glow, longing |
| 4 | minor 6th over a pedal | Bb over D pedal in D minor | ache |
| 5 | applied dominant | E7 -> A | forward pull |
| 6 | dominant pedal | A pedal 8+ bars | inevitability |
| 7 | cadential 6/4 held | D/A held 2 bars before A7 | the breath before |
| 8 | tritone | G# + D over E | instability |
| 9 | b9 | Bb over A7 | anguish |
| 10 | chromatic bass climb | D-D#-E-F-F#-G | pressure rises step by step |
| 11 | augmented / whole-tone sonority | D+ | unreality |
| 12 | cluster | E F F# G | crush |
| 13 | polychord | F#/C | strain |
| 14 | bitonal layers + ostinato + cresc. | | maximum |
Stack devices for a long build: 16 bars of dominant pedal + chromatic bass climb above it + faster harmonic rhythm + rising register + crescendo (CC11 from 40 to 120).

### Release options other than a plain V-i
| Release | Example | Feel |
|---|---|---|
| Plagal | IV-I / iv-I (G-D / Gm-D) | warm, amen |
| Backdoor | iv7 - bVII7 - I (Gm7 C7 D) | soft, nostalgic arrival |
| bVI - bVII - I | Bb C D | heroic triumph |
| bVII - I | C D | open, Mixolydian swagger |
| bII - I | Eb D | Phrygian, ancient |
| Tritone sub | Eb7 - D | smooth chromatic arrival |
| Common-tone dim7 | E#°7 - D (E# G# B D) | shimmering glow |
| Lydian II - I | E/D - D | wonder |
| Dorian IV - i | G - Dm | proud resolve |
| Picardy third | ... - D major in a D minor cue | dawn, healing |
| Deceptive then home | A7 - Bb - (2 bars) - A7 - D | extended payoff |
| Chromatic mediant arrival | A7 - F (then D) | awe |
| Suspension release | Dsus4 held 2 bars -> D | breath out |
| Pedal release | bass drops an octave or moves on the downbeat | floor opens |
| Silence | full stop 1 beat (480 ticks), then tutti | maximum impact |
| Land on a new key | climax arrives in bVI or III as new home | the world changed |
| Unresolved | end on sus2 or open 5th | loop-friendly, ongoing |

### Climax recipe (instead of N6/dim7)
1. 8-16 bars: dominant or tonic pedal, harmonic rhythm doubling every 4 bars, melody climbing by sequence.
2. 2 bars: deceptive move or a chromatic mediant swerve (V -> bVI, or I -> III).
3. 1 bar: cadential 6/4 or altered dominant, register at its widest, timpani roll.
4. Arrival: release from the table above on a downbeat, melody's top note, full orchestra, held 2+ bars.
5. After: drop the texture by half within 4 bars so the climax reads as a peak, not a plateau.
