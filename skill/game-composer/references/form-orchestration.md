# Form, Orchestration and Motif Development

Depth reference for shaping a cue, building and orchestrating climaxes, and developing motifs.
Ranges and GM programs: instruments.md. Harmony, modes, meter: theory.md. Cue-type recipes:
cue-recipes.md. Legato, CC11 phrasing, build mechanics in MIDI: flow-and-builds.md.

## Contents

1. How to use this file
2. Form for games
   2.1 Loop forms · 2.2 Adaptive structures · 2.3 Common forms adapted to games
   2.4 Loop length and time budgets · 2.5 Long-play fatigue · 2.6 Loop seam craft
   2.7 Energy maps · 2.8 Climax placement · 2.9 Dynamic shapes (14)
3. Builds and climaxes
   3.1 Build axes · 3.2 Build recipes by axis · 3.3 Climax types
   3.4 Climax length · 3.5 The pre-climax drop · 3.6 Avoiding a flattened climax
4. Orchestration principles
   4.1 Spacing · 4.2 Doubling · 4.3 Balance · 4.4 Three planes · 4.5 Clarity and masking
   4.6 Color mixing · 4.7 Weight vs loudness · 4.8 Transparency · 4.9 The game mix
   4.10 Hybrid · 4.11 Small ensembles · 4.12 Eight SNES voices · 4.13 Mockup realism
5. Orchestration recipes (20 textures)
6. Motif development
   6.1 What makes a motif stick · 6.2 Shapes beyond the defaults · 6.3 Techniques
   6.4 Motif DNA · 6.5 Leitmotif transformation · 6.6 Linking themes across cues
7. Checklists: pre-writing · post-writing review

---

## 1. How to use this file

- Load it when planning a cue's shape, a climax, a texture, or how a theme will change.
- Before writing notes, pick **one form** (2.3), **one dynamic shape** (2.9), **one primary build
  axis** and one secondary (3.1), **one climax type** (3.3), **one or two textures** (5) and
  **two or three motif techniques** (6.3). Write the choices in SPEC.md, under the
  cue brief. Then draw the energy map (2.7).
- Run the checklists in section 7 before and after writing.

### The house default to break

This is the template an unguided composer falls into. Treat it as banned unless the director asks for it
by name:

```
Form:          near silence -> +1 layer every 8 bars -> 12-bar fff climax -> come-down -> loop all
Energy:        ▁▁▂▂▃▃▄▄▅▅▆▆▇▇████████▆▄▂   (one ramp, one plateau, one slide)
Orchestration: heartbeat perc -> full drums; choir murmur -> full choir
Motif:         same theme restated, louder and higher each time
```

Long builds, massive climaxes and raw emotion still work. Keep those, but change **how**:

| Default habit | Replace with (pick one per cue) |
|---|---|
| A layer every 8 bars | Irregular spans (6, 10, 4, 12); build on a different axis (register, harmony, rhythm, space); subtract before adding |
| Heartbeat to full drums | Drums arrive late or never; rhythm carried by strings, piano, choir syllables or bass ostinato; drums leave at the peak |
| Choir murmur to full choir | Choir only at one moment; solo voice; male choir low; choir as percussion (consonants); no choir |
| One 12-bar fff peak | Two-wave, terraced, false climax, sudden quiet after the hit, unison peak, apotheosis in major |
| Theme louder and higher | Fragment, invert, reharmonize, augment under a fast ostinato, move to bass, change mode or meter |
| Loop the whole build | Loop only the plateau; intro builds once, loop body stays at mid-high energy with internal waves |

"Needs to go somewhere": every cue must end its main span in a **different state** than it began:
new key, new mode, new texture, new tempo feel, or a theme finally heard complete.

---

## 2. Form for games

### 2.1 Loop forms

| Form | Layout | Use | Craft notes |
|---|---|---|---|
| Seamless loop body | `[Body]→[Body]…` | Exploration, menus, puzzles | Bar 1 must work both as an opening and as a continuation |
| Intro + loop | `[Intro 2-8][Body]→[Body]` | Area entry, battle start | Intro plays once; body must not depend on it to make sense |
| Intro + loop + outro | `[Intro][Body]…[Outro 1-4]` | Battles, timed events | Outro triggers on next bar (or beat); write one outro per harmonic region |
| Stinger ending | `[Body]…[Stinger 2-8 s]` | Victory, defeat, discovery, item | Start on tonic unison or degree 5 alone (fits most chords); music ducks 1 beat |
| Long multi-section loop | `[A][B][A'][C]→` | Towns, hubs, long puzzles | Contrast inside one loop delays fatigue; C returns to A naturally |
| Loop + rare variant | `[Body]×n, then [Body-alt]` | 20+ min areas | Engine picks alt every 3rd-4th pass; alt reorchestrates or omits melody |
| Plateau loop after one-shot build | `[Build once][Plateau body]→` | Long-build fans | Get the long build without repeating it every pass |

### 2.2 Adaptive structures

**Vertical layering (stems that add and remove)**

| Layer | Content | Register lane | Intensity |
|---|---|---|---|
| L0 bed | Pad, pedal, drone, ambience | Wide, low + high, empty middle | Always on |
| L1 pulse | Ostinato, light perc, plucked bass | C2-C4 | Low threat / movement |
| L2 motion | Harmony motion, counterlines | C3-C5 | Engaged |
| L3 theme | Melody or motif fragments | C4-C6 | Story-relevant / focused |
| L4 force | Low brass, drums, high strings, choir | Extremes | Combat / danger |

- Every stem shares tempo, length, harmonic rhythm. Each must sound complete with L0 alone.
- No stem may hold the only bass note unless it is L0; removing a layer must never leave a gap.
- Fades between states: 1-2 bars for up, 2-4 bars for down (players notice drops more).
- Layers should change **color and role**, not only add mass: L3 can replace L2 rather than stack.

**Horizontal re-sequencing (segments and transition bars)**

- Cut the cue into 4- or 8-bar segments at one tempo. Each segment ends on a chord that leads to
  at least two others.
- Exit points: every bar (combat) or every 2-4 bars (exploration). Mark them in the script.
- Transition bars: 1-2 bar bridges per pair (calm→tense: rising fill; tense→calm: held chord
  with tail). Write tails separately so they ring over the next segment.
- Keep a shared pulse grid so drums can continue across a switch while harmony changes.

**Phase-based boss music (shared material, three states)**

| Phase | Material | Change from previous |
|---|---|---|
| Phase 1 | Boss motif + ostinato X, tempo T | Establish: motif whole, ostinato steady |
| Phase 2 | Same ostinato X, motif fragmented, stretto | Key up m3 or M2, new family (low brass or choir), harmonic rhythm doubles |
| Desperation | X in diminution, motif in augmentation over it | Tempo T+8-12% or metric shift (4/4→7/8), drums half-time under double-time strings, mode darkens (Phrygian) or turns heroic for the player's side |

- Transition: 1-2 bar stinger on phase trigger, quantized to next bar; or a hard cut with a hit.
- The desperation phase should sound inevitable: it is phase 1's material at its most extreme,
  not new material. Save one register (piccolo/trumpet top, or E1 bass) for it.

### 2.3 Common forms adapted to games

| Form | Shape | Game use | Twist that avoids sameness |
|---|---|---|---|
| AABA | 8+8+8+8 | Towns, shops, character themes | B in new key/meter; last A reorchestrated, melody given to a new instrument |
| Verse-chorus | V C V C (bridge) C | Battle, overworld | Chorus is the hook; verses thin; bridge drops drums |
| Rondo | A B A C A (B A) | Hub areas, long dungeons | Each episode a new color and key; A shortened on each return |
| Theme and variations | A A1 A2 A3… | Long puzzle areas, progression | Each variation changes one parameter: meter, mode, texture, tempo feel |
| Passacaglia / ground | Fixed 4-8 bar bass, upper parts vary | Bosses, rituals, dread | Ground stays; everything above builds by texture and rhythm, not volume |
| Through-composed arc | No repeats, follows story | Cutscenes, endings | Anchor with 2-3 motif returns at structural points |
| Binary | A B (AABB) | Short loops, menus | B starts in a new key and returns home by its end |
| Ternary | A B A' | Calm areas, laments | B contrasts in texture first; A' returns changed (coda, new counterline) |
| Strophic | A A' A'' | Songs, lullabies, title | Same melody, new harmony and orchestration each strophe |
| Sonata-like | Expo (T1 home, T2 contrast) → Dev → Recap → Coda | Long cues 4-8 min, finales | Dev fragments both themes and travels keys; recap brings T2 home transformed |
| March and trio | March (I) → Trio (IV, lyrical) → March or Trio grandioso | Kingdom, army, parade | Trio grandioso as the climax instead of a louder march |
| Fanfare | Call → answer → flourish → cadence | Title, victory, reveal | Answer a step higher, flourish in winds, cadence deceptive then true |
| Bar form | A A B | Hero themes, anthems | B is longer and climbs to the peak; feels like an arrival |

### 2.4 Loop length and time budgets

Seconds = bars × beats per bar × 60 / bpm.

| Bars (4/4) | 72 bpm | 90 bpm | 120 bpm | 150 bpm | 180 bpm |
|---|---|---|---|---|---|
| 8 | 26.7 s | 21.3 s | 16 s | 12.8 s | 10.7 s |
| 16 | 53.3 s | 42.7 s | 32 s | 25.6 s | 21.3 s |
| 32 | 106.7 s | 85.3 s | 64 s | 51.2 s | 42.7 s |
| 64 | 213 s | 171 s | 128 s | 102 s | 85 s |

| Cue type | Loop body target | Bars to choose |
|---|---|---|
| Title / menu | 30-60 s | 16 |
| Town / hub | 60-120 s | 32-48 |
| Exploration / overworld | 90-180 s | 32-64 |
| Puzzle room (long stays) | 120-240 s | 48-64, low peak |
| Battle | 45-90 s | 32 (plus intro) |
| Boss (per phase) | 60-120 s | 32-48 per phase |
| Stinger | 2-8 s | 1-4 |

Short loops (under 45 s) need more variation, not less. Totals like 24, 40, 48 bars hide the seam
better than 32. Sample-accurate: bars × beats × 60 / bpm × 44100 must be an integer, or nudge bpm.

### 2.5 Making a 60-90 s loop survive 20 minutes

- **Ceiling below the top:** exploration and puzzle loops peak at mf-f, not fff. Keep fff for events.
- **No obvious climax every pass.** A peak that lands every 70 s becomes a clock. Use plateau,
  ebb-and-flow or call-and-answer shapes (2.9).
- **Melody rests 30-50% of the loop.** Give the ear empty bars where only texture moves.
- **Variation inside the loop:** A A' B A'' where each A changes one thing (counterline, register,
  reharmonization, a missing bar). Never repeat 8 bars verbatim twice in one loop.
- **Hidden returns:** bring the theme back in the bass, inner voice or as a rhythm only, so the
  ear recognizes it without hearing it announced.
- **Uneven phrase lengths:** a 6-bar or 10-bar phrase inside the loop breaks the predictable grid.
- **Soft downbeat at the seam** (hits at bar 1 mark every repeat); **under ~3 ideas at once**.
- **No piercing repeated timbres:** glock, high hats, high synth leads fatigue fastest; ration them.
- **Test:** render the loop 4× in a row, listen at low volume while doing something else. If you
  can tell when it restarts, or a sound starts to annoy you by pass 3, fix it.

### 2.6 Loop seam craft

| Problem | Fix |
|---|---|
| Reverb tail cut at loop start | Pre-loop bar: duplicate the loop's last bar before bar 1 in the render, then trim. Or render Body twice and cut the second copy so the first pass's tails are baked into its start |
| Pickup crosses the seam | Write the pickup inside the last bar; bar 1 restates the downbeat without a tie. Never tie a MIDI note across the loop point |
| Seam sounds like an ending | Last bar on V, IV, bVI or a suspended chord; avoid V-I + fermata + rest at the end |
| Seam is a jump in density | Match textures: the last 2 bars thin to roughly bar 1's density |
| Harmonic jolt | Harmonic return: last chord shares 2 notes with bar 1's chord, or is its dominant |
| Melody restarts obviously | Start the loop with the accompaniment; the melody enters at bar 2-5 |

### 2.7 Energy maps (draw before writing)

Score each bar (or 2-bar block) 0-9 before writing any notes. Energy = dynamics + density
(notes per beat) + register span + rhythmic activity + harmonic tension. Write the map in
SPEC.md, with section letters and the climax marked.

```
bars:    1-4  5-8  9-12 13-16 17-20 21-24 25-28 29-32 33-36 37-40 41-44 45-48
section: A    A    A'   A'    B     B     drop  B'    C     C     A''   A''
energy:  2    3    4    3     5     6     1     8     9     7     4     3
axis:    reg  reg  col  col   har   har   -     rhy   tut   tut   spc   spc
```

Rules:
- Adjacent 8-bar blocks must differ by at least 2 points somewhere, or by axis.
- Every rise needs a dip before the next rise (except deliberate long builds).
- Mark which axis carries each rise (register, color, rhythm, harmony, texture, space).
- If the map reads as one straight ramp, redesign it before writing.

### 2.8 Climax placement

| Placement | Position in cue | Effect | Use |
|---|---|---|---|
| Late | 85-95% | Maximum payoff, short aftermath | Finales, boss defeat, long build cues |
| Golden section | ~62% (bar ~40 of 64) | Feels natural, leaves room to resolve | Through-composed cues, cutscenes |
| Multiple peaks | e.g. 40%, 75%, 90% | Graded tension; each peak higher | Long cues, sonata-like forms |
| False climax | Approach at ~55%, deflect | Withholds payoff; real peak later hits harder | Twists, story reveals, long-build arcs |
| Terraced | Plateaus at 25/50/75% | Steady ascent without a ramp | Marches, processions, ascents |
| Front-loaded | 0-15% | Shock, then aftermath | Ambush, disaster, opening blasts |
| In loops | 60-75% of loop body | Seam comes from a relaxed state | Battle and boss loops |

False climax methods: deceptive cadence (V→bVI) at the expected hit; cut to a solo instrument; drop
the bass for 4 bars; stop the drums and let the motif continue alone.

### 2.9 Dynamic shapes

Curves read left to right over the cue. Pick one per cue and do not repeat the same shape in two
consecutive cues of a game.

| Shape | Curve | When to use | How to write it |
|---|---|---|---|
| Arch | `▁▂▃▄▅▆▇█▇▆▅▄▃▂▁` | Self-contained scenes, title | Peak near the middle; mirror the opening at the end |
| Long build | `▁▁▂▂▃▃▄▄▅▅▆▆▇▇██` | Ascents, countdowns, final approach | Build on 2-3 axes in turn, not only layers; end on the hit or a cut |
| Terraced | `▂▂▂▂▄▄▄▄▆▆▆▆████` | Processions, marches, levels of a tower | Sudden step changes, each plateau internally steady |
| Two-wave | `▂▄▆▅▃▂▃▅▇█▆▃` | Story cues with a setback | First wave peaks at ~70% of the second; dip between them |
| Front-loaded | `█▇▆▅▄▄▃▃▂▂▂▁` | Ambush, collapse, aftermath | Big opening statement, long decay into a quiet resolution |
| Ebb-and-flow | `▃▅▃▂▄▆▄▂▃▅▃▂` | Exploration loops, sea, wandering | Waves of 4-8 bars, no single peak; good for long play |
| Pulse plateau | `▂▅▆▆▆▆▆▆▆▆▅▂` | Puzzles, chases, timers | Steady ostinato; interest from color and harmony changes on top |
| Fade-in | `▁▁▁▂▂▂▃▃▄▄▅▅` | Area entry, dawn, slow realization | Arrives at a plateau and stays; no peak needed |
| Sudden drop | `▃▄▅▆▇██▁▁▂▃` | Shock, death, reveal | Cut everything at the top; one quiet voice continues |
| Call-and-answer blocks | `▇▇▂▂▇▇▂▂▇▇▂▂` | Battles, duels, dialogues between forces | Alternating tutti and solo blocks; vary block length |
| Spiral | `▂▄▃▅▄▆▅▇▆█` | Obsession, rising threat, labyrinths | Each return of the material a step higher with one more element |
| Valley | `▇▆▄▂▁▁▂▄▆▇` | Calm in the storm, eye of the hurricane | Loud frame, quiet center that carries the emotional core |
| Sawtooth | `▂▄▆█▂▄▆█▂▄▆█` | Waves of enemies, repeated attempts | Short builds that snap back; each snap to a different texture |
| Breath | `▁▃▅▃▁▃▅▃▁▃▅▃` | Sleep, meditation, underwater | Swells of 2-4 bars, symmetrical, low ceiling |

Combine shapes for long cues: e.g. fade-in → ebb-and-flow → false climax → valley → long build.

---

## 3. Builds and climaxes

### 3.1 Build axes

| Axis | What rises | Uses up | Pairs well with |
|---|---|---|---|
| Register | Span between lowest and highest note | Top and bottom octaves | Harmony, space |
| Color | Number and brightness of families | Instrument families | Rhythm |
| Rhythm | Subdivision, harmonic rhythm, tempo | Fast note values | Register |
| Harmony | Tension, key, bass motion | Keys, dissonance | Texture |
| Texture | Independent lines (or their merge) | Counterpoint density | Color |
| Subtraction | Contrast before the hit | Silence | Any |
| Space | Reverb, width, distance | Wetness, stereo field | Color |
| Dynamics | Velocity / CC11 | Headroom | Use last; never the only axis |

A build uses one primary axis and one secondary. Change the primary axis at least once in a build
longer than 24 bars.

### 3.2 Build recipes by axis

**By register**
- Bass descends: start with the bass at C3; walk down an octave over 16 bars; contrabass E1 only
  at the peak. Weight grows with no added loudness.
- Top ascends: melody climbs a 5th per section (A4 → E5 → B5); violins reach A6 only at the peak.
- Outward from the middle: start everything in C4-C5 (close, warm); bass and top split apart
  each phrase until the span is 5+ octaves. Very effective for reveals.
- Inward collapse: start wide, pull everything into one octave for an intense, claustrophobic peak.

**By color (family orders other than the default)**

| Order | Character |
|---|---|
| Winds → horns → strings → trumpets | Pastoral to noble |
| Low strings → low brass → choir → high strings | Dread to awe |
| Piano → strings → brass, drums never | Intimate to grand, no war feel |
| Solo voice → strings → full orchestra → solo voice alone at the peak | Raw emotion, the peak is exposed |
| Percussion → plucks → sustains | Mechanical to human |
| Synth → orchestra replaces synth | Cold to warm (or reverse for corruption) |

**By rhythm**
- Harmonic rhythm acceleration: chords every 2 bars → every bar → every half bar → every beat.
- Subdivision growth: quarter-note pulse → 8ths → triplets → 16ths in one ostinato voice only.
- Metric acceleration: 4/4 phrases, then 3/4 bars inserted, then 2/4: the phrases shorten.
- Tempo push: +2 bpm per 4 bars, max +10%; or hold tempo and halve note values (same effect,
  easier to loop).
- Hemiola: 3-against-2 in the last 2 bars before a cadence pushes forward.

**By harmony**
- Pedal then release: hold a bass pedal (D) for 8-16 bars while chords above tighten; release the
  bass to a new root at the peak.
- Chromatic bass climb: D-D#-E-F-F#-G under shifting chords, one step per bar or half bar.
- Sequence up: a 2-bar unit repeated up by step (D-E-F#) or by thirds (D-F-Ab-B, a cycle).
- Rising modulations: up a semitone or tone per section; up a minor 3rd is bolder.
- Tension stacking: triads → added 9ths → sus4 → clusters; resolve at the peak to a plain triad.
- Dominant prolongation: sit on V (or a V pedal) for 4-8 bars; the arrival on I is the climax.

**By texture**
- Unison to counterpoint: everyone on the motif in octaves; parts peel off into counterlines.
- Counterpoint collapsing to unison: busy polyphony that merges into one massive unison line at
  the peak (the "everyone agrees" moment).
- Canon density: canon at 2 bars → 1 bar → 1 beat (stretto) as the build.

**By subtraction**
- Remove the bass for 2-4 bars before the hit; its return is the hit.
- Thin to one line (solo violin, snare alone) for the bar before the tutti.
- Remove the melody so the ear wants it back; return it complete at the peak.

**By space**
- Dry to wet: start close and dry (low reverb send, CC91 ~20), open the reverb as the cue builds
  (CC91 → 70+). Peaks can then go dry for punch.
- Close to wide: start in mono-ish center (CC10 near 64), spread sections across the field.

### 3.3 Climax types

| Type | How | Feels like | Best for |
|---|---|---|---|
| Tutti hit | All families on one chord, short, then off | Impact | Reveals, boss entrance |
| Unison statement | Theme in 3-5 octaves, no harmony | Resolve, unity | Hero moments, final stand |
| Sudden quiet after the peak | Peak for 1-2 bars, cut to pp solo | Shock, grief | Death, sacrifice |
| Sustained plateau | 8-16 bars at high energy, internal motion | Endurance | Boss loops, chases |
| Breakdown into the final phrase | Strip to motif fragment, then last phrase alone | Clarity after chaos | Story endings |
| The lift | Key change up M2/m3 on the final chorus or A | Lift, renewal | Anthems, finales; use rarely |
| Apotheosis in major | Minor theme returns augmented, in major, full | Transcendence | Victory, ending credits |
| Refuses to resolve | Peak on V, bVI or a cluster; cut or fade without I | Unease, continuation | Cliffhangers, villain wins |
| Inverted climax | The loudest passage is the quietest, most exposed | Raw emotion | Emotional peaks, confessions |
| Rhythmic climax | Everyone joins one rhythm in unison hits | Force, determination | Battle peaks |
| Dissolve | Peak blurs into reverb and cluster, melts | Overwhelm, dream | Transformations, awakenings |

### 3.4 How long a climax should last

| Cue length | Peak duration | Note |
|---|---|---|
| Stinger (2-8 s) | 1-2 beats to 2 s | The whole stinger points at one hit |
| 30-60 s | 2-4 bars | Or no climax at all |
| 60-90 s loop | 4-8 bars, mf-f ceiling | Or a plateau instead |
| 2-3 min | 8-12 bars | Prepared by a drop |
| 4-6 min | 12-24 bars with sub-peaks | Internal shape needed: two waves inside the peak |

Rule: the peak is at most 15-20% of the cue. Longer than that and it is a plateau; give it internal
motion (harmonic rhythm, counterlines, call-and-answer) or it flattens.

### 3.5 The pre-climax drop

Why it works: the ear adapts to loudness within seconds; a short gap resets it, so the same
velocity hits harder. It also creates a held breath, the strongest form of expectation.

| Drop | Length | How |
|---|---|---|
| Full cut | 1/2-1 bar | Everything off; tails ring; hit on the downbeat |
| Held top note | 1-2 bars | Only a high violin or trumpet note remains |
| Solo rhythm | 1-2 bars | Snare roll or timpani crescendo alone |
| Bass-out | 2-4 bars | Remove all below C3; bass returns with the hit |
| Breath | 1 beat | Rest on beat 4, choir or strings inhale (short swell) |
| Hiccup | 1 beat early | Hit lands on beat 4 of the previous bar, then silence, then the real hit |

### 3.6 Avoiding a flattened climax

- Velocity ceiling before the peak: 100 max; peak 112-127. CC11 ceiling before the peak ~100.
- Save at least three of these exclusively for the peak:
  - top octave (trumpet above G5, violins above A6, piccolo)
  - bottom octave (contrabass/tuba below E2, timpani low)
  - cymbals and tam-tam
  - full choir or a new family not heard yet
  - full harmony with the 3rd in the bass register (or the bass's first root-position chord)
  - the complete theme (fragments only before)
  - the key change
- Don't fill every register at the same time before the peak. A wall of sound can't get bigger.
- Before the peak, keep the busiest rhythm in one voice only; at the peak, everyone joins.
- Check: compare bar-by-bar RMS of the render; the peak should be 3-6 dB above the pre-peak, and
  the drop before it at least 10 dB below.

---

## 4. Orchestration principles

### 4.1 Spacing: the harmonic-series rule

Wide intervals low, close intervals high. The lowest gap should be an octave or fifth.

| Interval | Lowest clear note (bottom note) |
|---|---|
| Octave | Any |
| Fifth | Bb1 |
| Fourth | A2 |
| Major 6th / minor 6th | F2 |
| Major 3rd | Bb2 |
| Minor 3rd | C3 |
| Major 2nd | Eb3 |
| Minor 2nd | E3 |

- Bass to tenor: octaves, fifths, tenths. Tenor to soprano: thirds, sixths, close voicings.
- Clusters low = mud or menace. Use on purpose, short, in low strings or piano.

### 4.2 Doubling choices and their weight

| Doubling | Effect | Weight |
|---|---|---|
| Unison, same family (2 violins sections) | Fuller, warmer, loses detail | + |
| Unison, mixed families (flute + violin) | New blended color | + |
| Octave, same family | Strength, clarity | ++ |
| Octave, mixed (cello + horn, trumpet 8va) | Heroic, cutting | ++ |
| Two octaves (bass, cello, viola) | Power line | +++ |
| Three or more octaves | Monumental unison | ++++ |
| Third / sixth doubling (parallel) | Sweetness, folk, intimacy | + |
| Fifth doubling (parallel) | Archaic, ritual, organ-like | + |

Rules: double the melody, not inner voices. Never octave-double a leading tone in exposed brass.
Unison doubling in a mockup smears phase; prefer octaves, or detune/offset slightly (4.13).

### 4.3 Balance tables

Relative power, rough units (orchestral reality; GM mockups may differ, so check by ear):

| Source | p | mf | ff |
|---|---|---|---|
| Violins I (full section) | 2 | 3 | 4 |
| Flute (1) | 1 | 1 | 2 (3 above C6) |
| Oboe / clarinet (1) | 1 | 2 | 3 |
| Horn (1) | 1 | 2 | 4 |
| Horns (4, unison) | 3 | 5 | 8 |
| Trumpet (1) | 1 | 3 | 6 |
| Trombone (1) | 1 | 3 | 6 |
| Tuba | 1 | 3 | 5 |
| Timpani | 1 | 3 | 8 |
| Choir (40) | 3 | 5 | 7 |

Short rules:
- At ff: one trumpet ≈ one trombone ≈ two horns ≈ a full violin section in the same register.
- At p, brass and winds balance one-to-one; brass dominates fast as dynamics rise.
- Strings can't fight ff brass on melody; give strings the fast figures, brass the long notes.
- Low flute (below G4) disappears under anything louder than mp.

### 4.4 The three planes

| Plane | Content | Rules |
|---|---|---|
| Foreground | Melody, motif, lead | One at a time (two only in planned dialogue). Clear register, distinct color |
| Middleground | Counterlines, harmony, answers | Move when the melody holds; rest when it moves |
| Background | Pads, pedals, ostinati, rhythm | Steady, low variety; changes slowly or by section |

- An idea can move between planes: the motif in background as an ostinato, then foreground.
- A cue with no foreground for long stretches is fine for exploration (texture-led).

### 4.5 Clarity and masking

- **One idea per register band:** bass (below C3), tenor (C3-C4), alto (C4-C5), soprano
  (C5-C6), air (above C6). Two ideas in the same band blur.
- **Keep the melody's octave clear:** nothing sustained in the melody's octave except its own
  doubling. Move pads an octave down or up, or thin them while the melody plays.
- **Low-mid mud (200-500 Hz, roughly G3-B4):** close-voiced sustains from piano, guitar, low
  strings, horns and choir pile up here. Spread voicings, cut inner doublings, give it to one
  family at a time.
- **Frequency masking in mockups:** samples with long releases and big reverb mask faster than
  real players. Shorten note-offs of accompaniment by 5-15%; lower reverb on low parts.
- **Sub clash:** only one instrument owns below C2 at any moment (contrabass, tuba, synth sub,
  timpani low, or kick).

### 4.6 Color mixing: blends vs contrasts

| Blends (merge into one color) | Contrasts (stay separate) |
|---|---|
| Horn + cello (warm, noble) | Oboe vs strings (cuts through) |
| Flute + clarinet (soft, round) | Trumpet vs strings |
| Clarinet + viola (dark middle) | Pizzicato vs sustained pad |
| Choir oo + strings pad | Muted trumpet vs open horn |
| Celesta + harp + glock 8va (sparkle) | Piano vs strings (attack vs bow) |

Use blends for harmony and pads; contrasts for melody and dialogue between lines. A cue built only
from blends sounds soft and anonymous; one built only from contrasts sounds busy.

### 4.7 Tutti weight vs loudness

- Weight comes from **low register, doubled bass, slow harmonic rhythm, long notes, full chords**.
- Loudness comes from **velocity, brass, high register, cymbals**.
- A heavy climax can be mf (low brass and strings in octaves, slow chorale). A loud passage can
  feel light (high strings and brass in fast figures, no bass).
- For "massive" peaks, use both: weight arrives first (bass returns), loudness lands on top.

### 4.8 Transparency for exploration and dialogue

- 2-4 active parts. Leave octaves empty.
- Prefer plucked, bell and short sounds (harp, pizz, celesta, marimba, piano) with a single pad.
- Melody fragments, not long melodies; long rests between phrases.
- Slow harmonic rhythm (1 chord per 2-4 bars) with color changes on top.

### 4.9 Orchestrating for the game mix

- **Voice and SFX live in 1-4 kHz.** Under dialogue: no lead melody, no bright brass or high
  strings; keep the music below C5 and above it only in soft pads. Make a dialogue-safe stem.
- **Combat SFX own the transients** (hits, slashes, UI clicks). Avoid music transients that mimic
  them: woodblock, rimshot, hi-hats on UI-like rhythms, sharp plucks on every beat.
- **Explosions and rumble own 40-120 Hz.** Keep the music's low end sustained and moderate; no
  constant kick on every beat in battle cues with heavy SFX.
- **Leave a pocket:** an open register band in loop cues where SFX can sit (often 1-3 kHz).

### 4.10 Hybrid orchestration (orchestra + synth + band)

| Element | Good role | Avoid |
|---|---|---|
| Synth sub bass | Sub-octave under contrabass/cello (one octave down) | Doubling at the same octave as the cellos (masking) |
| Synth arp / sequence | Pulse layer instead of string ostinato | Arp and string ostinato in the same register |
| Synth pad | Glue under strings, swell builds (CC11, or 95 Sweep in GM) | Pad holding the melody's octave |
| Drum kit | Groove plane, battle drive | Kit plus orchestral perc doing the same rhythm |
| Electric guitar (power chords) | Low-mid aggression | With low brass chords at the same time (mud) |
| Electric bass | Locks with kick, frees the contrabass for long notes | Bass and contrabass on different lines in one octave |

Rule: give each world a lane. Orchestra for harmony and melody, synth for pulse and sub, band for
groove; swap lanes at section changes to create contrast (orchestra takes the pulse in B).

### 4.11 Small-ensemble writing

- **String quartet:** cello is bass and also tenor melody (A3-A4 sings). Viola fills thirds, or
  doubles violin II at the octave below. Spread voicings wide; use double stops for a 5th voice.
  Variety comes from bowing and texture: pizz, tremolo, harmonics, sul pont, col legno.
- **Solo instrument + pad:** pad below the solo's register, slow harmonic rhythm, no rhythm in
  the pad. Solo gets space: rests, breaths, rubato. Change the pad's color at section changes.
- **Chamber (5-8 players, e.g. flute, clarinet, horn, piano, string quartet):** each part is a
  soloist; no doubling except for an important line. Piano carries harmony so strings can play
  lines. Ideal for intimate story cues and nostalgia.

### 4.12 Writing for 8 SNES voices

| Priority | Role | Voices |
|---|---|---|
| 1 | Melody | 1 |
| 2 | Bass | 1 |
| 3 | Drums (kick + snare share; hat/noise separate) | 1-2 |
| 4 | Harmony / counterline | 2-3 |
| 5 | Pad, echo doubles, color | 1-2 (expendable, stolen first by SFX) |

- **Arpeggio chords:** one voice cycles chord tones (D4-F4-A4) at 1/24 or 1/32 notes to fake a
  triad; slower (1/16) for a musical arp. Saves two voices.
- **Voice stealing:** assume SFX take voices 7-8. Put only expendable parts there; the melody and
  bass must never be on stealable voices.
- **Echo as space:** echo replaces reverb. Send melody and pads; keep bass and kick dry. Delay
  60-160 ms with moderate feedback for halls; long delay plus low-pass FIR for caves. Echo
  buffer costs sample memory (about 2 KB per 16 ms of delay).
- **Fake fullness:** two voices detuned a few cents for a chorus lead; echo plus a quieter delayed
  copy on a second voice for a canon effect; switching samples on one voice for a whole drum kit.
- **Form on 8 voices:** builds happen by register, rhythm, harmony and echo, since the voice count
  can't grow. Climax = all 8 voices active and the melody doubled at the octave.

### 4.13 Mockup realism

| Control | Role | Typical use |
|---|---|---|
| Velocity | Attack strength and sample layer (timbre) | Accents, note-level shape; ±3-6 per note for life |
| CC11 Expression | Phrase shape, swells, crescendos within a part | Continuous curves per phrase (see flow-and-builds.md) |
| CC7 Volume | Fixed track/section balance | Set once at the start; don't automate for phrasing |
| CC1 Mod wheel | Vibrato in FluidSynth (in sample libraries it is often a dynamics crossfade instead) | Delayed, gentle vibrato on sustained winds, strings and voice (the breath-and-bow rule in flow-and-builds.md) |
| CC64 Sustain | Piano and harp pedal | Change on each harmony change, 1-10 ticks after the new chord |
| CC91 / CC10 | Reverb send / pan | Space builds (3.2), seating plan |

- **Timing humanization:** ms per tick = 60000 / (bpm × 480). At 120 bpm, 1 tick ≈ 1.04 ms. Offset
  melodic parts ±3-10 ms (about ±3-10 ticks at 120 bpm), sustains a little later, percussion that
  must lock ±0-3 ms.
- **Section personality:** give each section a constant offset plus random jitter: strings +5-15
  ms (bow bite), brass ±5, winds ±5, harp/piano 0. Slow-attack samples (legato strings, choir)
  may need to start 20-60 ms early to sound on the beat.
- **Legato overlaps:** 10-40 ms overlap for legato lines; detached notes end 10-25% early. Full
  details in flow-and-builds.md.
- **Players' rubato:** a solo line can lead or lag the accompaniment by up to 20-30 ms in
  expressive places; stretch the last beat of a phrase slightly (tempo dip 2-5%).
- **Round-robin faking:** on repeated notes vary velocity by ±4-8 and timing by ±3-8 ms;
  optionally a pitch bend of ±3-8 cents (with default ±2 semitone range, 1 cent ≈ 41 units).

---

## 5. Orchestration recipes

| Texture | Instruments and registers | Use for |
|---|---|---|
| Shimmering stasis | Violins divisi high tremolo (E6-B6), celesta and harp harmonics, soft low pedal (D2) | Mystery, discovery, a puzzle about to open |
| March of dread | Low strings and bassoons ostinato in 2 (D2-D3), muted snare, low brass sustains, timpani on 1 | An enemy approaching, a siege |
| Pastoral open fifths | Strings open 5ths (D3-A3), flute/oboe melody (A4-D6), horn answers (F3-C5), harp | Fields, home village, dawn |
| Heroic unison | Horns + cellos unison (F3-F4), trombones below at peaks, strings 16th ostinato | Hero theme, call to adventure |
| Glass and air | Celesta, glock, vibraphone, flute flutter, high string harmonics, wet reverb | Ice caves, crystals, dreams |
| Machine ostinato | Interlocking staccato strings 16ths, marimba/xylophone, low piano, metal perc | Factories, timed puzzles, clockwork |
| Sacred low choir | Male choir oo/ah (C2-C4 open voicing), organ pedal, low strings, tam-tam swells | Temples, ancient ruins, rituals |
| Lament duet | Solo cello + English horn (or violin + viola) in imitation over a soft string pad | Loss, memorials, farewells |
| Warm hearth | Clarinets in low-middle, bassoon, soft horns, strings mid divisi, harp or guitar arps | Safe rooms, inns, save points |
| Storm engine | Low-mid string tremolo clusters, timpani rolls, brass swells, cymbal swells, low piano | Weather, chaos, collapse |
| Clockwork mischief | Pizz strings, staccato bassoon, glock, harpsichord or plucked synth | Tricksters, light puzzles, sneaking |
| Drone and ornament | Sustained low drone (D2 + A2), ornamented reed melody (oboe/English horn), frame drum, plucked harp | Deserts, long journeys, solitude |
| Underwater hush | Muted strings low, harp glissandi, slow vibraphone, low flute, filtered pad | Water levels, sinking, memory |
| Void and pulse | Sub pad, one low piano note repeated, a high string harmonic, empty middle | Horror, emptiness, the unknown |
| Brass chorale | Trombones, tuba, horns homophonic (F2-F4), trumpets top, timpani on cadences | Triumph, coronation, a vow |
| Chase spiccato | Strings spiccato 16ths (D3-D5), horn rips, toms, offbeat brass stabs | Chases, escapes, timers |
| Nocturne | Solo piano (melody C5-C6, wide left-hand arps), soft string pad, solo flute counterline | Night, reflection, letters |
| Ritual pulse | Interlocking low drums (toms, frame drums), low drone, choir syllables as rhythm | Tribes, summonings, war councils |
| Corrupted lullaby | Music box or celesta melody slightly detuned, sparse low strings, reverse swells | Creepy innocence, haunted places |
| Wide horizon | Cellos/basses low, violins high in octaves, empty middle; horns fill the middle late | Vista reveals, setting sail, endings |

---

## 6. Motif development

### 6.1 What makes a motif stick

| Feature | Guideline |
|---|---|
| Length | 3-7 notes; short enough to fragment, long enough to own |
| Interval fingerprint | One characteristic interval or pair (a rising m6, a tritone, a m2 + P4) |
| Rhythmic hook | A rhythm recognizable when tapped (dotted figure, syncopation, triplet in duple) |
| Contour | A clear shape (up-down, zigzag, leap then step back) |
| One surprise | One interval or note outside the obvious scale or direction |
| Ending | Ends somewhere other than the tonic so it can lead on |
| Test | It can be hummed after two hearings, and recognized by rhythm alone |

### 6.2 Motif shapes beyond the defaults

Avoid: step-wise minor-scale descents (A G F E D), and motifs that start on the tonic and leap a
fifth. Try instead:

| Shape | Example (D minor or D) | Character |
|---|---|---|
| Leap up, step back | A3 F4 E4 | Yearning |
| Rising sixth, falling semitone | D4 Bb4 A4 | Ache, romance |
| Turn around a note | E4 F4 D4 E4 | Restless, circling |
| Zigzag widening | D4 E4 C4 F4 Bb3 | Growing unease |
| Tritone cell | D4 G#4 A4 | Danger, otherness |
| Repeated note + leap | A4 A4 A4 D5 | Signal, call |
| Arpeggio with a wrong note | D4 F4 A4 C#5 Bb4 | Grandeur with a crack |
| Rising m3 + falling m2 + rising P4 | D4 F4 E4 A4 | All-purpose, used below |
| Rhythm-led, two pitches | D4 (e) D4 (e) A3 (q.) | Percussive theme for bosses |
| Major with raised 4th | D4 F#4 G#4 A4 | Wonder (Lydian) |
| Falling fourth chain | A4 E4 B4 F#4 | Ancient, stately |

### 6.3 Techniques (examples use M = D4 F4 E4 A4, rhythm q. e q q, D minor)

| Technique | Example | Use |
|---|---|---|
| Repetition | M M with the last note changed: D4 F4 E4 Bb4 | Establish, then surprise |
| Real sequence | Up M2: E4 G4 F#4 B4 | Lift, modulation |
| Tonal sequence | Up a step in key: E4 G4 F4 Bb4 | Smooth climb in key |
| Inversion | D4 B3 C4 G3 (tonal: D4 Bb3 C4 G3) | Answer, opposite force |
| Retrograde | A4 E4 F4 D4 | Hidden return, mirror worlds |
| Retrograde inversion | D4 G4 F#4 A4 | Distant relative of the theme |
| Augmentation | Rhythm h. q h h (2 bars) | Majesty, apotheosis, bass statement |
| Diminution | Rhythm e. s e e, twice per bar | Urgency, ostinato source |
| Fragmentation | Head D4 F4 only, sequenced: D4 F4, E4 G4, F4 A4 | Development, builds |
| Liquidation | D4 F4 E4 A4 → D4 F4 E4 → F4 E4 → E4 E4 E4 → pedal E | Dissolve into texture, before a drop |
| Extension | D4 F4 E4 A4 G4 Bb4 A4 D5 | Spin out a phrase, reach a peak |
| Truncation | D4 F4 E4 (leap withheld) | Unfinished; payoff saved for later |
| Interval expansion | D4 G4 F4 C5 (m3→P4, P4→P5) | Growth, heroism |
| Interval compression | D4 E4 Eb4 F#4 | Claustrophobia, decay |
| Rhythmic displacement | Same notes starting an eighth late | Unrest, syncopated drive |
| Metric shift | 7/8: D4 q, F4 e, E4 q, A4 q (2+1+2+2) | Off-balance, boss energy |
| Reharmonization | Under M: Bb – Gm – C – F instead of Dm – Dm – A – Dm | New emotion, same tune |
| Mode change: major | D4 F#4 E4 A4 | Hope, victory |
| Mode change: Phrygian | D4 F4 Eb4 A4 | Menace, darkness |
| Mode change: Lydian | D4 F#4 E4 A4 G#4 | Wonder, flight |
| Register and color | Bassoon D3 → oboe D5 → piccolo D6 | Same idea, new character |
| Canon | M in violins; M in violas 1 bar later | Pursuit, echoing ruins |
| Stretto | Entries 1 beat apart, at the 5th | Peak tension in a build |
| Combining motifs | M in horns, motif B in rhythm under it; or M's head + B's tail | Two characters meeting |
| Motif as bass | D2 F2 E2 A1 as a ground | Fate, inevitability |
| Motif as ostinato | D4 F4 E4 A4 in 8ths, looping | Machines, chases, puzzles |
| Motif as accompaniment | Dm arpeggio in M's contour: D4 F4 E4 A4 as 16th broken chord | Theme present without being stated |

Use 2-3 techniques per cue, and a different set in the next cue.

### 6.4 Motif DNA

Derive the whole cue from the motif's cell. Cell of M: (+m3, -m2, +P4), rhythm long-short-mid-mid.

| Element | Derived from M |
|---|---|
| Bass line | Moves in m3 and P4: D2 F2 C2 F2, or chromatic neighbors from the m2 |
| Chord roots | M's notes as roots: Dm – F – E – A (E as V/V, a bright lift) |
| Key plan | Sections in D minor → F major (up m3) → E (m2 below) → A (P4 above): M in macro form |
| Countermelody | Inversion of M against it, or the semitone neighbor (F-E) as a sigh figure |
| Rhythm / drums | Long-short-mid-mid (3+1+2+2 eighths) as the kick and snare pattern |
| Ostinato | M in diminution as a 16th string figure |
| Texture changes | Every 4 bars, one element enters per note of M's rhythm (long wait, short, mid, mid) |
| Phrase lengths | 3+1+2+2 bars (an 8-bar phrase with M's proportions) |

Result: unified even when the theme is absent, and the theme has something to arrive into.

### 6.5 Leitmotif transformation for story beats

| Mood | Mode / harmony | Rhythm / tempo | Orchestration | Shape change |
|---|---|---|---|---|
| Heroic | Major or Mixolydian, I-bVII-IV | Dotted, brisk | Horns + cellos unison, trumpets at peak | Interval expansion (P4 → P5), ends up |
| Tragic | Minor, iv and bVI, unresolved cadences | Augmented, slow, rubato | Solo cello or voice, thin pad | Truncation, last note falls instead of rises |
| Menacing | Phrygian, tritone substitutions, low clusters | Diminution into ostinato | Low brass, contrabassoon, low piano | Fragment the head; leap becomes tritone |
| Triumphant | Major, plagal and authentic cadences | Augmented, broad | Brass chorale, full strings, cymbals | Complete theme, extended to a high peak |
| Nostalgic | Major with added 6th/9th, IV-iv borrowing | Slow, rubato | Music box, solo piano, high register, wet | Fragment only, never finished |
| Corrupted | Whole-tone or octatonic, wrong-note harmony | Displaced, odd meter | Detuned celesta, reversed swells, distorted synth | Intervals bent by a semitone, retrograde |
| Mysterious | Lydian or unresolved sus chords | Free, long rests | Harp harmonics, celesta, flute low | Inversion, ends on a question (2nd or 7th) |
| Hopeful | Minor theme over major chords (or vice versa) | Moderate, steady | Oboe or flute over strings | Original shape, final note raised |

### 6.6 Linking themes across cues without sounding the same

- Share an **interval cell**, not a melody: the overworld uses (+m3, -m2, +P4) in D major for horns
  in 4/4; the dungeon uses the inverted cell in C# minor for bassoons in 7/8; the boss uses the cell
  as a diminished bass ostinato; the ending states the full theme augmented in major.
- Change at least **three** of: key, mode, meter, tempo, register, family, plane (foreground vs
  bass vs accompaniment), rhythm.
- Keep one thing fixed per link (usually the interval fingerprint or the rhythmic hook) so it's
  recognizable.
- Map motifs to story roles in a table before scoring the game: motif, character/idea, first cue,
  transformations planned, where it appears complete.
- Hold back the full version of the main theme until a key story beat; earlier cues use fragments.

---

## 7. Checklists

### Pre-writing (one screen)

- [ ] Cue type, game situation, how long the player stays, loop or one-shot.
- [ ] Previous cue's form, shape, build axis, climax type: this cue uses **different** ones.
- [ ] Form chosen (2.3) and why it fits the situation.
- [ ] Dynamic shape chosen (2.9); curve drawn.
- [ ] Energy map per bar or 2-bar block, with sections, axis per rise, drop and peak marked (2.7).
- [ ] Climax: placement (2.8), type (3.3), length (3.4), or deliberately none.
- [ ] Saved for the peak: at least three items from 3.6.
- [ ] Primary and secondary build axes (3.1); where the primary axis changes.
- [ ] Textures (5), plane per instrument (4.4), register lanes, melody octave clear, one owner below C2.
- [ ] Motif shape (6.2) and 2-3 development techniques (6.3); motif DNA for bass/rhythm (6.4).
- [ ] Where the full theme is heard (or why it isn't).
- [ ] Loop length in bars and seconds (2.4); seam plan (2.6); adaptive plan if needed (2.2).
- [ ] Game mix: dialogue, SFX and voice space (4.9).
- [ ] "Goes somewhere": the end state differs from the start state, and how.
- [ ] Write all of the above in SPEC.md, under the cue brief.

### Post-writing review (one screen)

- [ ] Does it sound like the house default (1)? If yes, change at least two of form, build axis,
      climax type, orchestration growth, motif treatment.
- [ ] Re-score the energy map by ear from the render; compare to the plan.
- [ ] No two adjacent 8-bar blocks with the same energy, axis and texture.
- [ ] The climax is bigger than anything before it (RMS +3-6 dB) and was not used up earlier.
- [ ] The drop before the peak (if used) is audible as a breath, not a mistake.
- [ ] Planes clear; one idea per register band; G3-B4 not muddy; no thirds below C3.
- [ ] Balance: melody audible over brass and percussion at every dynamic.
- [ ] Motif changed in 2+ ways (never just louder and higher), yet recognizable each time.
- [ ] Loop: rendered 4×, seam inaudible, no annoying timbre by pass 3, no peak acting as a clock.
- [ ] Adaptive: every stem combination works; L0 alone is complete.
- [ ] Mockup: CC7 balance set, CC11 phrasing present, humanized timing, legato overlaps.
- [ ] SNES: melody and bass on non-stealable voices; echo only where it helps.
- [ ] Ending: arrives in a new state; the last bar either ends or loops, clearly by design.
- [ ] The cue still has the long build, the big peak or the raw moment the brief asks for, done a new way.
