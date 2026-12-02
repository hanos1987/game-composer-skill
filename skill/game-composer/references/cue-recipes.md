# Cue recipes and devices library

Read ONE recipe (the cue you are writing) plus Part 2. Every field offers several options on purpose:
anti-sameness.md picks the values the catalog has not used yet. Never treat the first option as the default.
Instruments and GM programs: instruments.md. Scales, chords, voice leading: theory.md. Form, orchestration,
motif development: form-orchestration.md. Builds, legato, flow: flow-and-builds.md.

**The common rut (steer away unless the brief demands it):** slow C minor, ~54 bpm, 4/4, organ + choir,
heartbeat percussion growing to full kit, Neapolitan climax, build-from-silence form, half/quarter-only rhythm,
horn lead, low register. Part 2 ends with contrast pairs for each of these.

**Tick math (PPQ 480):** quarter 480 · 8th 240 · 16th 120 · 32nd 60 · 8th-triplet 160 · dotted quarter 720.
Bar lengths: 2/4 960 · 3/4 1440 · 4/4 1920 · 5/4 2400 · 6/8 1440 · 7/8 1680 · 9/8 2160 · 12/8 2880.
Seconds to ticks: `ticks = sec * bpm / 60 * 480`. Patterns below list onset ticks inside one bar.

**Loop craft (every looping recipe):**
- Loop points sit on bar lines. The last bar is a turnaround (V, bVII, IV, a fill or a pickup) that wants bar 1.
- No MIDI note may sustain across the seam: re-strike it in bar 1 instead.
- House method: one file with "loop start" / "loop end" markers, the last loop bar an exact copy of the
  bar before the loop start, loop points in seconds and samples in the README (flow-and-builds.md section 11).
  Optional extra for engines that need a bare loop file: render the loop body twice and keep the second pass, so
  its head carries the reverb/echo tail of the first; trim to exactly `bars * beats_per_bar * 60 / bpm` seconds.
- Intro plays once (before the loop start marker). Outros and stingers come after the loop end or as separate files.
- Adaptive play: vertical layering = stems with equal tempo, key and length, faded by game state;
  horizontal resequencing = sections that share cadence points, switched on bar or 2-bar boundaries.

## Contents

**Part 1: recipes**
1. Regular battle · 2. Mid-boss · 3. Boss, phase 1 · 4. Boss phase 2 / desperation · 5. Final battle
6. Chase / escape · 7. Stealth / infiltration · 8. Exploration (overworld) · 9. Dungeon / cave
10. Town / village · 11. Shop / safe room
12. Puzzle: 12a calm early puzzles · 12b hard late puzzles · 12c timed puzzle
13. Level-complete jingle · 14. Victory fanfare · 15. Defeat / game over · 16. Lament / grief
17. Emotional reveal / cutscene · 18. Menu / title screen · 19. Credits · 20. Stinger (2-6 s)

**Part 2: devices library**
A. Harmonic devices · B. Rhythmic engines · C. Melodic devices · D. Texture and color · E. Form and shape ·
F. Contrast pairs for the dark-boss rut · G. Older tags the check also matches

---

# Part 1: Recipes

## 1. Regular battle

- **Function**: Fire the player up for a fight they will hear hundreds of times; instant energy, a groove the hands
  can play to. Must not: tire by the 50th loop, crowd the 1-4 kHz band where hit SFX live, or spend a boss-sized climax.
- **Loop**: 16-32 bars, 30-60 s. 1-2 bar intro (run, fill or hit) then loop. Separate victory stinger.
  Optional low-HP layer (extra percussion, higher hats). Turnaround bar on V or a drum fill.
- **Tempo**: 135-185 bpm. 135-150 = punchy, chunky; 165+ = frantic, arcade. Half-time kit under double-time strings
  gives weight without losing speed.
- **Meter options**: `4/4` straight drive · `7/8 (2+2+3)` lurching, off-balance · `12/8` triplet charge, heroic swing
  (reads dated with a gallop or a brass call; SKILL.md 3B) · `5/4 (3+2)` restless and sharp.
- **Rhythmic engines**:
  - `16th-chug` low strings/guitar: 16 per bar, accents 0,360,720,1080,1440 (3+3+3+3+4).
  - `gallop` toms: per beat 0,240,360.
  - `ostinato-332` spiccato 8ths, accents 0,720,1440.
  - `backbeat` kit: kick 0,720,960 · snare 480,1440 · hat every 240.
  - `arpeggio-16th` synth or harp: 1-3-5-8 per beat at 0,120,240,360.
- **Harmonic options**:
  - Aeolian drive: Am–F–G–Am (A minor).
  - Dorian vamp, brighter grit: Dm7–G–C–Dm7 (D Dorian).
  - Phrygian bite: Em–F–Em–D (E Phrygian).
  - Chromatic-mediant punch: Em–Cm–Em–B (E minor).
  - Major heroic with mixture: D–Bb–C–D (D major, bVI–bVII borrowed).
- **Melody**: 2-bar hook + 2-bar answer, 8-bar period. Range up to a 10th. Mostly 8ths with one long note per phrase.
  Rests every 2 bars leave room for hit SFX. Must be hummable after one fight.
- **Palettes**:
  - Modern epic hybrid (default unless the director asks for retro): low brass and string ostinatos, taiko, toms and low
    booms, synth pulse and risers, choir; a unison low-brass hook.
  - Orchestral: low strings 16ths, horns unison hook, trumpet stabs, snare + timpani.
  - Band/synth: overdriven guitar power chords, picked bass, kit, square or saw lead, string ostinato.
  - SNES: V1 lead (brass/square) · V2 harmony 3rds · V3 bass · V4 arp-chord · V5 string stabs · V6 kick ·
    V7 snare + noise hat · V8 SFX reserve.
  - World: frame drums + plucked lute ostinato + double-reed lead.
- **Dynamic shape**: flat-loop with one terrace (B up a step) · two-wave (A drive, 2-bar breakdown, A' full) ·
  front-loaded (hardest bars first, B relaxes).
- **How games and films do it**: intro run doubles as the "fight start" cue; bass never stops while melody breathes;
  B section lifts to bVI or the relative major; 16-bit era leads with a bright lead line and busy bass;
  modern action leans on ostinato + percussion with brass stabs and less tune.
- **Clichés to avoid**: endless i–bVI–bVII; snare on 2 and 4 every bar for 32 bars; lead parked in the SFX octave;
  chromatic climbing bass on every loop.
- **Fresh angles**: a 7/8 groove that still dances; melody in the bass with chords above; Dorian major IV;
  2-bar drum drop mid-loop; swing battle for a comic or rogue enemy.
- **Catalog fields to fill**: function=battle · form_tags=[intro-loop, breakdown] · shape_tag=flat-loop | two-wave ·
  rhythm_tags=[16th-chug, gallop, ostinato-332, backbeat].

## 2. Mid-boss

- **Function**: One step above battle: "this one matters", without the boss's weight. Fights last 1-3 min.
  Must not reuse the boss theme whole (save it); may foreshadow a boss motif fragment, altered.
- **Loop**: 24-48 bars, 45-90 s. 2-4 bar intro. Optional half-HP layer or stinger into a tighter loop section.
- **Tempo**: 115-165 bpm. 115-130 = heavy stomp; 150-165 = frantic pressure.
- **Meter options**: `4/4` · `6/8` heavy compound (two big beats) · `5/4 (2+3)` limp · `4/4 + 3/4` pairs (7/4 feel).
- **Rhythmic engines**:
  - `taiko-ensemble`: low 0,720,1440 · mid 240,480,1200 · rim roll 1680-1920 every 60.
  - `ostinato-8th` low brass pedal: 8 repeated notes per bar, accent beat 1.
  - `tremolo-pulse` strings: 32nds with velocity peaks on each beat.
  - `hemiola` in 6/8: switch 2x3 to 3x2 (accents 0,480,960) every 4th bar.
- **Harmonic options**:
  - Minor-third cycle: Cm–Ebm–F#m–Am (C minor).
  - Phrygian pedal: Fm–Gb/F–Fm–Eb/F (F pedal).
  - Line-cliché minor: Am–Am(maj7)–Am7–Am6 (A minor).
  - Tritone shift: Dm–Abm–Dm–A (D minor).
- **Melody**: Motif-led: a 3-5 note cell repeated and sequenced rather than a long tune. Range a 6th-octave.
  Call (lead) and answer (low brass or bass).
- **Palettes**:
  - Orchestral: low brass, col legno strings, taiko, piccolo shrieks on accents.
  - Hybrid: pulsing synth bass, distorted bass guitar, string ostinato, low tom kit.
  - SNES: V1 brass lead · V2 string ostinato · V3 bass · V4 timpani · V5 orchestra stab · V6 kick · V7 snare/noise ·
    V8 SFX reserve.
  - Chamber: string quartet aggressive spiccato + piano low octaves.
- **Dynamic shape**: terraced (three levels, step every 8 bars) · two-wave · phase-shift at half HP.
- **How games and films do it**: one "tough enemy" cue serves several mid-bosses, so it stays story-neutral;
  same palette as battle plus a weight layer; more ostinato, less melody; the boss's interval planted early.
- **Clichés to avoid**: the battle theme with more drums; diminished stabs on every downbeat; orchestra hit per bar.
- **Fresh angles**: heavy 6/8; descending line-cliché in a middle voice; boss motif inverted; a solo violin
  or distorted lead as the enemy's "voice" duelling the player's lead.
- **Catalog fields to fill**: function=mid-boss · form_tags=[intro-loop, phase-shift] · shape_tag=terraced | two-wave ·
  rhythm_tags=[taiko-ensemble, ostinato-8th, hemiola].

## 3. Boss, phase 1

- **Function**: Establish the boss's identity and threat, and carry 3-8 min of fighting with a theme the player
  remembers. Must not peak early (phase 2 needs headroom) or telegraph phase changes before they happen.
- **Loop**: 48-96 bars, 1.5-3 min. 4-8 bar intro (or a separate cutscene-to-fight stinger), then loop.
  Write phase-2 stems or a sibling cue at a related tempo from the start.
- **Tempo**: 100-175 bpm. 100-120 = monumental, crushing; 140-175 = aggressive, kinetic.
  Half-time kit at 150 gives slow weight with fast strings. The common ~54 bpm is the rut; leave it.
- **Meter options**: `4/4` · `7/8 (3+2+2)` ritual lurch · `6/4` switching 3+3 and 2+2+2 · `5/4 (3+2)` ·
  `12/8` dark gallop (dated unless asked; SKILL.md 3B).
- **Rhythmic engines**:
  - `ostinato-332` low strings in 8ths, accents 0,720,1440.
  - `gallop` toms under sustained brass.
  - `16th-chug` cellos/guitars, rests on beat 4 every 2nd bar.
  - Choir or brass in syllabic 8ths on a rhythm cell (0,240,720,960,1440).
  - `double-time` hats over half-time snare (960 only).
- **Harmonic options**:
  - Phrygian bite: Em–F–G–F (E Phrygian).
  - Chromatic-mediant dread: Dm–F#m–Dm–Bbm (D minor).
  - Octatonic menace: G–Db/G–E/G–Bb/G (major triads a minor 3rd apart over a G pedal).
  - Dorian grandeur, tragic villain: Am–D–Am–G (A Dorian).
  - Aug-sixth cadence: Cm–Ab–Ab7(Ger+6)–G (C minor).
- **Melody**: Full theme 8-16 bars, antecedent and consequent. Motif 3-5 notes with a signature interval
  (tritone, minor 6th leap, b2 fall). Range up to a 12th. Long notes over a fast engine.
- **Palettes**:
  - Modern epic hybrid (default unless the director asks for retro): low brass theme over string ostinatos, cinematic
    percussion and booms, synth bass pulse, risers into phrase starts, choir sustains.
  - Orchestral: horns + low brass on theme, string ostinato, timpani, choir sustains (not chant).
  - Metal-hybrid: two guitars, double-kick kit, synth bass, strings doubling riffs.
  - SNES: V1 lead · V2 counter/choir pad · V3 bass · V4 string ostinato · V5 brass stabs · V6 kick + timpani ·
    V7 snare/crash noise · V8 SFX reserve.
  - Chamber-baroque: harpsichord ostinato + string orchestra + taiko.
- **Dynamic shape**: terraced · two-wave · arch · long-build-climax-fall only if the loop is 2 min or more.
- **How games and films do it**: theme announced over a hit or a held pedal; loop = A engine, B theme,
  C breakdown/development, A' return; boss motif ties to an earlier leitmotif; 16-bit era goes fast with a strong lead
  and arpeggiated bass; modern scores swap stems per phase and keep phrases short so switches land on bar lines.
- **Clichés to avoid**: Latin-sounding choir chant; organ; C or D minor by reflex; tritone in every bar;
  heartbeat intro; Neapolitan as the only climax chord.
- **Fresh angles**: a major-key boss (grand, tragic, seductive); odd meter; unusual lead (solo cello, reed, synth);
  shuffle menace; two silent beats before the theme returns.
- **Catalog fields to fill**: function=boss-p1 · form_tags=[intro-loop, rondo-return, breakdown] ·
  shape_tag=terraced | two-wave | arch · rhythm_tags=[ostinato-332, gallop, 16th-chug].

## 4. Boss phase 2 / desperation

- **Function**: The boss has changed; stakes and pressure rise and the player is rewarded for surviving.
  Usually shorter. Must not be phase 1 merely louder, and must hold peak energy without numbing.
- **Loop**: 32-64 bars, 1-2 min. 2-4 bar transition stinger from P1, landing on the next bar line.
  Either a sibling cue (+10-25% tempo) or the same cue with added stems and a key lift.
- **Tempo**: P1 +8 to +30 bpm; or double-time feel at P1 tempo; or the opposite: half-time, crushing and heavier.
- **Meter options**: P1 meter minus an 8th (`4/4 → 7/8`, a stumble) · `4/4 → 12/8` (gallop switch; dated unless asked) ·
  metric modulation (dotted 8th becomes the new quarter, x1.333) · `4/4 + 5/4` alternation.
- **Rhythmic engines**:
  - `blast`: kick and snare alternate every 120.
  - `double-time` snare 240,720,1200,1680 with 16th hats.
  - `polyrhythm-3-2`: string triplets (every 160) over 8th bass (every 240).
  - `tremolo-pulse` full strings, accents every 480.
- **Harmonic options**:
  - Step up a semitone from P1: Ebm–Cb–Db–Ebm (P1 was D minor).
  - Tritone shift: Ebm–Am–Ebm–Bb (Eb minor).
  - Diminished push: Cm–F#°7–G7(b9)–Cm (C minor).
  - Bitonal strain: F# major triad over a C minor bed.
  - Turn to major (the player gains ground): C–Ab–Bb–C (C, mixture).
- **Melody**: P1 theme fragmented, in diminution, inverted, or set in counterpoint against the hero theme.
- **Palettes**:
  - Orchestral: everything plus gong and sustained choir; trumpets up an octave.
  - Hybrid: fast synth arps, distorted bass, double-kick, reversed swells into downbeats.
  - SNES: V1 lead (fast) · V2 lead harmony 3rds/6ths · V3 bass 8ths · V4 arp-chord · V5 noise swell/choir ·
    V6 kick · V7 snare · V8 crash (steal from SFX only if the game allows).
  - Stripped: percussion and bass only, for a raw "nothing left" desperation.
- **Dynamic shape**: front-loaded (max at once) · pulse-ostinato (relentless) · ebb-and-flow (short gasps, then slam).
- **How games and films do it**: key up + tempo up + one new layer; P1 motif recast; sometimes the music strips to
  percussion for the last stretch; the hero theme breaks through when the tide turns.
- **Clichés to avoid**: P1 +1 semitone and nothing else; screaming choir; a crash on every downbeat.
- **Fresh angles**: go slower and heavier; reharmonize the boss theme in major (tragedy); drop the meter by an 8th;
  remove the bass for 4 bars (vertigo); hand the melody to the player's theme.
- **Catalog fields to fill**: function=boss-p2 · form_tags=[phase-shift, key-lift] ·
  shape_tag=front-loaded | pulse-ostinato | ebb-and-flow · rhythm_tags=[double-time, blast, polyrhythm-3-2].

## 5. Final battle

- **Function**: The story's resolution in music: every theme returns, emotion at maximum, length allowed.
  The long build into a massive climax lives here. Must not sound like one more boss track.
- **Loop**: 64-128+ bars, 3-6 min, often multi-movement (2-4 sections or separate cues per phase).
  The last phase may be one-shot, scored to the ending.
- **Tempo**: 90-180 bpm. 90-110 = grand chorale; 150-180 = all-out. Change tempo between movements.
- **Meter options**: `4/4` · `3/4` dark waltz (tragic grandeur) · `7/4 (4+3)` · mixed-meter per movement.
- **Rhythmic engines**:
  - `ostinato-332` across all strings, with hybrid percussion and a synth pulse.
  - `march`: snare 0,360,480,960,1320,1440 under brass (reads dated unless asked; SKILL.md 3B).
  - `arpeggio-16th` harp/synth over chorale.
  - Choir syllabic 8ths only in one movement, not throughout.
- **Harmonic options**:
  - Circle of fifths drive: Am–Dm–G–C (A minor, continue the sequence).
  - Chromatic-mediant hero steps: C–E–Ab–C (C major).
  - Aeolian cadence to Picardy: Cm–Ab–Bb–C (C minor ending major).
  - Hexatonic sublime: C–Abm–E–Cm (hexatonic poles).
  - Lydian ascent for the last phase: D–E/D–D–E/D (D Lydian).
- **Melody**: Every main theme transformed; hero vs villain in counterpoint; climax = the main theme in augmentation,
  full tutti. Quoting a quiet theme (town, title) at the peak hits hardest.
- **Palettes**:
  - Modern epic hybrid (default unless the director asks for retro): orchestra and choir over cinematic percussion,
    synth pulses and risers, sub weight.
  - Orchestral + choir (+ organ only if the catalog's organ count allows).
  - Rock-orchestral: guitars and kit under strings and brass.
  - SNES: V1 lead · V2 counter · V3 bass · V4 strings · V5 choir/brass pad · V6 kick/timpani · V7 snare/cymbal noise ·
    V8 bell layer (cinematic phase may take the SFX voice).
  - Chamber twist: solo piano + strings for the final, intimate phase.
- **Dynamic shape**: long-build-climax-fall · two-wave · false-climax then apotheosis.
- **How games and films do it**: leitmotif medley across movements; a new key and a heroic major for the last phase;
  stingers between phases; invented-language choir; a moment of near-silence before the final blow.
- **Clichés to avoid**: everything loud from bar 1; the boss theme +1; choir wall for 5 minutes.
- **Fresh angles**: open intimate (solo instrument with the hero motif) and build; mixed meter per movement;
  the town theme as the climax melody; a major-key finale.
- **Catalog fields to fill**: function=final-battle · form_tags=[apotheosis, false-climax, key-lift] ·
  shape_tag=long-build-climax-fall | two-wave · rhythm_tags=[march, ostinato-332, arpeggio-16th].

## 6. Chase / escape

- **Function**: Forward momentum and time pressure: keep moving. Not a fight, so less heroic melody.
  Must not drown gameplay cues (footsteps, collapse, timer beeps).
- **Loop**: 16-32 bars, 20-45 s. Ends with a one-shot "escaped" stinger or a fail cut. Optional faster layer
  near the end of a timer.
- **Tempo**: 150-200 bpm. 150 = driving; 190+ = panic. Double-time drums over half-time strings, or the reverse.
- **Meter options**: `4/4` · `7/8 (2+2+3)` stumbling run · `6/8` fast, two-beat gallop · `5/8 (3+2)` sprint loop.
- **Rhythmic engines**: `16th-chug` low strings · `gallop` toms 0,240,360 per beat · `ticking-clock` hats every 240
  at fixed velocity · `ostinato-8th` repeated-note spiccato · `breakbeat` kick 0,600,1200, snare 480,1440.
- **Harmonic options**:
  - Phrygian pedal: Am–Bb/A–Am–Bb/A (A pedal).
  - Rising line-cliché: Am–Am(#5)–Am6–Am7 (A minor).
  - Minor-third cycle: Am–Cm–Ebm–F#m (A minor).
  - Step-up modulation every 8 bars (+1 or +2).
- **Melody**: Short rising cells in sequence; or no tune at all, only ostinato and brass stabs.
- **Palettes**: orchestral (spiccato strings, snare, timpani, brass rips and falls) · synth (arp synth, electronic
  breakbeat, sub bass) · SNES: V1 lead · V2 arp · V3 bass 8ths · V4 string ostinato · V5 stab · V6 kick · V7 noise hat ·
  V8 SFX reserve.
- **Dynamic shape**: tempo-push (accelerando) · pulse-ostinato · terraced upward.
- **How games and films do it**: rising sequences and key lifts per section; accelerating tempo map;
  dead stop on escape, then stinger; repeated-note ostinato as a clock.
- **Clichés to avoid**: doubling a ticking SFX; 16th strings only for 30 s; one endless crescendo.
- **Fresh angles**: 5/8 sprint; bass-led melody; 1-beat pre-hit silence before the last dash; swing chase (comic).
- **Catalog fields to fill**: function=chase · form_tags=[intro-loop, key-lift] · shape_tag=pulse-ostinato | terraced ·
  rhythm_tags=[16th-chug, ticking-clock, tempo-push].

## 7. Stealth / infiltration

- **Function**: Tension without action. Leave the player able to hear guards and footsteps; react to detection.
  Must not have strong downbeats or a tune that pulls attention.
- **Loop**: 32-64 bars, 1-2 min, sparse so the seam is easy. Stems: calm / suspicious / alert. Alert stinger.
- **Tempo**: 70-110 bpm felt pulse. 70 = creeping; 110 = tight, clockwork. Or no felt pulse at all.
- **Meter options**: `4/4` with off-beat accents · `5/4 (2+3)` uneasy · `7/8` lurk · unmetered drone.
- **Rhythmic engines**:
  - Pizzicato walking bass: staccato 8ths, every 240, velocity 50-70.
  - `ticking-clock` rim or woodblock every 480, low velocity.
  - Syncopated bass pulse on the and of 2: 720 and 1680.
  - `tremolo-pulse` at pp, swelling only on the alert stem.
- **Harmonic options**:
  - Drone + cluster: C pedal under Db–Eb–D cluster shifts.
  - Whole-tone float: C+–D+–C+–Bb+ (augmented triads).
  - Noir minor-major 7th: Cm(maj7)–Abmaj7(#11)–Cm(maj7)–G7(b9) (C minor).
  - Quartal stacks moved by step: D-G-C → E-A-D → D-G-C → C-F-Bb.
- **Melody**: Minimal: 2-3 note fragments in low register (bass clarinet, bass flute), or none. No hooks.
- **Palettes**:
  - Chamber: pizzicato, bass clarinet, muted brass, sul ponticello tremolo.
  - Synth: filtered pulses, dark pad, sub bass.
  - SNES: V1 muted fragment lead · V2 pizzicato · V3 bass · V4 low pad · V5 rim/woodblock · V6 soft kick · V7 noise hat ·
    V8 SFX reserve. Alert stem fills V5-V7 densely.
  - Jazz trio: upright bass, brushes, vibraphone.
- **Dynamic shape**: flat-loop · ebb-and-flow · layer-stack (detection states).
- **How games and films do it**: vertical layering keyed to detection; music near the noise floor; silence as a tool;
  spy-film jazz in odd meter for lighter tone; a sudden hit + stem jump on alert.
- **Clichés to avoid**: heartbeat drum (the common rut); tick-tock doubling; a hooky spy riff.
- **Fresh angles**: pulse-less textures; playful pizzicato for a comic heist; music-box ghost; 5/4 walking bass.
- **Catalog fields to fill**: function=stealth · form_tags=[layer-stack, phase-shift] · shape_tag=flat-loop | ebb-and-flow ·
  rhythm_tags=[ticking-clock, odd-meter-5].

## 8. Exploration (overworld)

- **Function**: Invite wandering; scale and adventure. Heard for hours, so fatigue is the enemy.
  Must not demand attention; leave space for ambience.
- **Loop**: 48-96 bars, 2-4 min, ABAC or ABA'C. Day/night or region variants of one theme.
  Option: play the cue once, then 30-90 s of ambience before it returns.
- **Tempo**: 80-130 bpm. 80 = broad, vast; 120+ = jaunty, onward.
- **Meter options**: `4/4` · `6/8` lilting · `9/8 (3+3+3)` spacious · `3/4` broad and swaying.
- **Rhythmic engines**:
  - `arpeggio-16th` harp or piano, outward contour.
  - Walking quarter bass with passing tones.
  - Light `march` snare at pp for a heroic road.
  - `hemiola` every 4th bar of 3/4 for lift.
- **Harmonic options**:
  - Lydian wonder: F–G/F–F–G/F (F Lydian).
  - Mixolydian road: G–F–C–G (G Mixolydian).
  - Major with borrowed iv: C–F–Fm–C (C major).
  - Chromatic-mediant vista: C–E–C–Ab (C major).
  - Sus float: Csus2–Fsus2/C–Gsus4–C (C).
- **Melody**: Long and singable, 8-16 bars. Wide leaps early (space), steps later. Often the main game theme.
  Lead rests 1-2 bars per 8 so it never nags.
- **Palettes**:
  - Orchestral: strings, horns, flutes, harp.
  - Folk band: acoustic guitar, fiddle, whistle, hand drum.
  - SNES: V1 flute/strings lead · V2 counter · V3 bass · V4 harp arp · V5 string pad · V6 hand drum · V7 shaker noise ·
    V8 SFX reserve.
  - Chamber: piano + cello + clarinet.
- **Dynamic shape**: arch · ebb-and-flow · gentle terraced · long build to a full theme reprise in the last third.
- **How games and films do it**: main theme stated in full; percussion held back; 16-bit era uses a 1-2 min heroic
  theme loop; open-world scores play cues then fall silent; region instruments mark geography.
- **Clichés to avoid**: snare-march hero theme on every map; constant full orchestra; the same 4-chord loop everywhere.
- **Fresh angles**: 9/8 for vast spaces; solo instrument wandering over a drone; Lydian for strange lands;
  theme in the bass with high strings.
- **Catalog fields to fill**: function=exploration · form_tags=[rondo-return, intro-loop] · shape_tag=arch | ebb-and-flow ·
  rhythm_tags=[arpeggio-16th, hemiola].

## 9. Dungeon / cave

- **Function**: Unease, mystery, depth; long play sessions. Space and echo matter. Must not be horror at full
  volume, and must not mask trap and enemy SFX.
- **Loop**: 32-64 bars, 1.5-3 min. Sparse events so the seam hides. Optional deeper-floor variant (lower, slower).
- **Tempo**: 60-100 bpm or pulse-less. 60 = heavy, ancient; 100 = urgent descent.
- **Meter options**: `4/4` · `5/4` · `6/8` slow and rocking · unmetered.
- **Rhythmic engines**: `ostinato-8th` low marimba/harp on two notes · dripping `bell-tones` at irregular ticks
  (0, 1140, 2520 in a 2-bar cycle) · ritual toms 0,960 + triplet pickup 1600,1760 · `polymeter` 3-beat figure over 4/4.
- **Harmonic options**:
  - Drone + Phrygian: E drone, Em–F–Em–Dm.
  - Octatonic: Cm–Ebm–Cm–F#° over a C pedal.
  - Whole-tone: C+–D+–E+–D+.
  - Dorian mystery (no horror): Dm–Em/D–Dm–C/D.
  - Hexatonic: Cm–E–Cm–Ab.
- **Melody**: Fragmented 4-bar phrases, long rests; low flute or muted horn; or bell fragments only.
- **Palettes**:
  - Orchestral: low strings divisi, harp harmonics, bass clarinet, timpani rolls.
  - Synth: sub drone, glassy pads, metallic plucks.
  - SNES: V1 lead · V2 marimba ostinato · V3 bass · V4 pad · V5 bell drips · V6 tom · V7 noise wind · V8 SFX reserve.
    echo-wash on V1, V5 (long delay, high feedback).
  - World: frame drums, bowed metal, low flute.
- **Dynamic shape**: flat-loop · ebb-and-flow · fade-in.
- **How games and films do it**: heavy reverb/echo as "the room"; pedal bass for gravity; rare melodic events;
  deeper levels lose brightness and tempo; boss-door rooms drop the music.
- **Clichés to avoid**: dripping-water SFX as music; constant diminished chords; organ in the depths.
- **Fresh angles**: 6/8 lullaby-gone-wrong; music-box ghost; a warm Dorian theme for a friendly cave; marimba in 5/4.
- **Catalog fields to fill**: function=dungeon · form_tags=[intro-loop] · shape_tag=flat-loop | ebb-and-flow ·
  rhythm_tags=[ostinato-8th, polymeter].

## 10. Town / village

- **Function**: Safety, warmth, community and the character of a place; long dwell time. Must not be tense
  or busy enough to tire during menu-heavy shopping and talking.
- **Loop**: 32-64 bars, 1-2.5 min. AABA or ABAC. Night variant: same theme, thinner, slower.
- **Tempo**: 85-130 bpm. 85 = homely, sleepy; 120+ = bustling market.
- **Meter options**: `3/4` waltz · `6/8` jig · `4/4` swing/shuffle · `5/4` folk dance (unusual, characterful).
- **Rhythmic engines**:
  - `waltz`: bass 0, chords 480,960 per 1440.
  - Jig: 6/8 8ths, accents 0,720, bodhrán 0,240,480,720.
  - `shuffle`: hat 0,320,480,800,960,1280,1440,1760.
  - `clave` or `tresillo` for a warm coastal town.
- **Harmonic options**:
  - Diatonic with secondary dominant: C–A7–Dm–G7 (C major).
  - Mixolydian folk: D–C–G–D (D Mixolydian).
  - Dorian folk: Dm–C–Dm–G (D Dorian).
  - Major line-cliché: C–Cmaj7–C7–F (C major).
  - Melancholy town: Am–G–F–E (Andalusian).
- **Melody**: Tuneful, dance-like, the most whistleable line in the area. 4-bar phrases, clear answer phrases.
- **Palettes**:
  - Folk band: accordion, fiddle, guitar, whistle.
  - Chamber: woodwind quintet + pizzicato strings.
  - SNES: V1 flute/oboe lead · V2 accordion counter · V3 pizzicato bass · V4 guitar/harp chords · V5 glockenspiel ·
    V6 frame drum · V7 tambourine noise · V8 SFX reserve.
  - World: hammered dulcimer, hand percussion, drone.
- **Dynamic shape**: flat-loop · rondo-return · arch (gentle).
- **How games and films do it**: each town gets one instrument signature; dance meters; small ensembles;
  the main theme recast as a folk tune; a ruined-town variant in minor after a story event.
- **Clichés to avoid**: generic flute-and-pizz "village"; constant tambourine; I–IV–V only.
- **Fresh angles**: 5/4 folk dance; waltz with a modal-mixture chord in bar 7; jazz-shuffle city; music-box night.
- **Catalog fields to fill**: function=town · form_tags=[rondo-return] · shape_tag=flat-loop | rondo-return ·
  rhythm_tags=[waltz, shuffle].

## 11. Shop / safe room

- **Function**: Rest, reassurance, a little charm. Short visits that repeat constantly, so the lowest fatigue in the
  game. Must not be so catchy it annoys.
- **Loop**: 8-24 bars, 20-50 s. No intro, or a 1-bar pickup. Seam on a gentle turnaround (ii–V).
- **Tempo**: 70-110 bpm. 70 = lounge, hush; 105 = cheery bustle.
- **Meter options**: `4/4` lounge swing · `3/4` music-box · `6/8` lullaby · `4/4` bossa.
- **Rhythmic engines**: `swing` off-8ths at 320 · bossa: `clave` 0,360,720,1200,1440 + bass 0,720 ·
  music-box `arpeggio-16th` at low velocity · slow `waltz` with brushes.
- **Harmonic options**: jazz ii–V Cmaj7–Am7–Dm7–G7 (C) · Lydian float Fmaj7–G/F–Fmaj7–G/F (F Lydian) ·
  plagal comfort C–F–Fm–C (C) · backdoor C–Am7–Fm7–Bb7 (back to C).
- **Melody**: Short and polite, 2-bar ideas, lots of air; vibes or EP. Hook gentle, never insistent.
- **Palettes**: lounge (EP, brushes, upright bass, vibraphone) · music-box (celesta/music box + soft strings) ·
  SNES: V1 EP/vibes lead · V2 chords · V3 bass · V4 brush noise · V5 echo copy of lead · V6-V8 free or SFX
  (fewer voices sounds calmer).
- **Dynamic shape**: flat-loop.
- **How games and films do it**: tiny ensembles; jazz or bossa as "safe"; the save room often has its own calm theme
  heard across the game; dialogue-friendly mid-range left open.
- **Clichés to avoid**: elevator-music cheese; full drum kit; a tune so hooky it nags.
- **Fresh angles**: 6/8 lullaby; a music-box version of the main theme; harp + bass duo; a slight detuned-pair warmth.
- **Catalog fields to fill**: function=shop | safe-room · form_tags=[] · shape_tag=flat-loop · rhythm_tags=[swing, waltz].

## 12. Puzzle-solving (three tiers)

Shared rules for all tiers: the music supports concentration for 10-40 minutes per sitting. Leave 2-5 kHz clear for
feedback SFX (clicks, matches, locks); never use pitched percussion that sounds like a success chime; no lyrical
climaxes that pull focus. Addictive puzzle games use music to hold flow, stingers to reward clears, a tension layer as
the board fills, and pitch that climbs with streaks.

### 12a. Calm early puzzles

- **Function**: Teach in comfort; low stakes; curiosity. Must not create time pressure or fatigue.
- **Loop**: 48-96 bars, 2-4 min. Long, soft seam. Optional layer that fades in as the player makes progress.
- **Tempo**: 70-105 bpm. 70 = meditative; 100 = light, bouncy.
- **Meter options**: `4/4` · `6/8` gentle sway · `5/4 (3+2)` curious, quirky · `3/4` music-box.
- **Rhythmic engines**: `arpeggio-16th` harp/plucks at low velocity · marimba `ostinato-8th` on 2-3 pitches ·
  `polymeter` pluck (3 beats, 1440) over a 4/4 pad, slow phasing.
- **Harmonic options**: Lydian Cmaj7–D/C–Cmaj7–D/C (C Lydian) · sus float Dsus2–Gsus2–Asus4–Dsus2 (D) ·
  pentatonic stasis (C drone, melody C D E G A only) · quartal planing E-A-D → F#-B-E → G-C-F → F#-B-E.
- **Melody**: Simple, sparse, rest-heavy; 2-bar motifs; mid-high register clear of SFX pitches.
- **Palettes**: chamber (harp, flute, marimba, soft strings) · synth (soft pads, plucks, bells, gentle sub) ·
  SNES: V1 bell/flute lead · V2 marimba ostinato · V3 soft bass · V4 pad · V5 echo pluck · V6 light percussion ·
  V7-V8 SFX reserve (puzzles are SFX-heavy).
- **Dynamic shape**: flat-loop · ebb-and-flow · layer-stack (progress layers).
- **How games and films do it**: ambient-leaning loops; bright tuned percussion; soft tempo so moves feel unhurried;
  a world-themed instrument per chapter.
- **Clichés to avoid**: plinky toy piano forever; a melody that never rests.
- **Fresh angles**: 5/4 marimba; polymeter phasing; Lydian; a solo cello with harp.
- **Catalog fields to fill**: function=puzzle-calm · form_tags=[layer-stack] · shape_tag=flat-loop | ebb-and-flow ·
  rhythm_tags=[arpeggio-16th, polymeter].

### 12b. Hard late puzzles

- **Function**: Focus under strain; intricacy; a sense the stakes have grown. Must not panic the player or break flow.
- **Loop**: 48-96 bars, 2-3 min. Stems by board pressure: base / pressured / near-fail.
- **Tempo**: 90-130 bpm. 90 = brooding concentration; 125 = taut, clockwork.
- **Meter options**: `7/8 (2+2+3)` intricate · `5/4` · `4/4` with `polyrhythm-3-2` · `6/8` driving.
- **Rhythmic engines**: interlocking plucks (two 8th lines, the second offset by 120) · `ostinato-332` muted synth ·
  `polyrhythm-3-2` marimba triplets vs 8th bass · soft `breakbeat` on the pressured stem only.
- **Harmonic options**: Dorian Em–A–Em–D (E Dorian) · octatonic-lite Am–Cm–Am–Ebm (A minor) ·
  chromatic mediant Fm–Am–Fm–Db (F minor) · line-cliché Dm–Dm(maj7)–Dm7–Dm6 (D minor).
- **Melody**: Motivic cells that answer each other; counter-melody grows with the pressure stem.
- **Palettes**: hybrid (mallets, muted synth arps, light electronic kit, string pad) · chamber (string quartet pizz +
  spiccato, clarinet) · SNES: V1 lead · V2 interlock A · V3 interlock B · V4 bass · V5 pad · V6 percussion ·
  V7-V8 SFX reserve.
- **Dynamic shape**: terraced (pressure stems) · layer-stack · flat-loop.
- **How games and films do it**: same family as the calm theme, with tighter rhythm and darker modes; adaptive stems
  tied to how full the board is; later chapters re-voice earlier themes.
- **Clichés to avoid**: just the calm theme, faster; thriller pulses; constant 16th hats.
- **Fresh angles**: 7/8 interlock; theme in canon; a near-fail stem that drops to drone + ticking.
- **Catalog fields to fill**: function=puzzle-hard · form_tags=[layer-stack, phase-shift] · shape_tag=terraced ·
  rhythm_tags=[odd-meter-7, polyrhythm-3-2].

### 12c. Timed puzzle

- **Function**: Clear time pressure that sharpens, never paralyzes. The player must read the clock in the music.
- **Loop**: 16-32 bars, 30-60 s base loop plus threshold layers. Example: full time = base; 30 s left = +hats and
  +8% tempo or a key lift; 10 s left = double-time hats + `ticking-clock`. Stop dead at time-up; separate
  "beat the clock" stinger.
- **Tempo**: 110-170 bpm. 110 = pressing; 160+ = frantic last seconds. Tempo steps or double-time layers.
- **Meter options**: `4/4` · `7/8` · `6/8` · `5/4`.
- **Rhythmic engines**: `ticking-clock` every 480, then every 240 near the end · `tempo-push` +3 bpm per bar in the
  last 8 bars · `ostinato-8th` bass · `double-time` hats on the last-10-seconds layer.
- **Harmonic options**: step-up at each threshold (C → Db → D, loop C–Am–F–G) · pedal + rising line
  Am–Am(#5)–Am6–Am7 · Mixolydian bounce for friendly rounds G–F–C–G · minor-third cycle for the last stretch
  Am–Cm–Ebm–F#m.
- **Melody**: Short, rhythmic, repeated cell that rises with each threshold.
- **Palettes**: chip (square leads, arps, electronic kit) · light orchestral (spiccato, pizz, snare, glock) ·
  SNES: V1 lead · V2 arp · V3 bass · V4 pad · V5 tick (noise or woodblock) · V6 kick · V7-V8 SFX reserve.
- **Dynamic shape**: layer-stack · tempo-push · terraced.
- **How games and films do it**: tempo or key changes at time thresholds; a clock-like timbre; a hard stop for time-up;
  a short reward stinger on success.
- **Clichés to avoid**: ticking from the first second; a jarring tempo jump mid-bar.
- **Fresh angles**: shorten the meter (4/4 → 7/8) at the last threshold; drop all but bass + tick for the final 5 s.
- **Catalog fields to fill**: function=puzzle-timed · form_tags=[layer-stack, key-lift] · shape_tag=terraced ·
  rhythm_tags=[ticking-clock, tempo-push, double-time].

## 13. Level-complete jingle

- **Function**: Instant reward, a little dopamine hit, heard hundreds of times. Must stay pleasant on the 500th play,
  be distinct from the victory fanfare, and finish cleanly.
- **Loop**: One-shot, 2-8 s (1-4 bars). Ends on tonic (or on V if it chains into the next level). Tiers by score
  (1-3 stars = longer, brighter, higher), or the last note climbing with the streak.
- **Tempo**: 110-170 bpm. 110 = satisfied; 160 = bursting.
- **Meter options**: `4/4` one bar + hit · `3/4` flourish · `6/8` skip · free (fermata on the last chord).
- **Rhythmic engines**: rising `arpeggio-16th` into a held chord · triplet fanfare 0,160,320,480 then the hit ·
  drum-fill 16ths 1440-1920 into a crash on the final downbeat.
- **Harmonic options**: IV–V–I F–G–C · aeolian cadence Ab–Bb–C · chromatic-mediant sparkle C–E–F–C ·
  Lydian shine C–D/C–C (all in C).
- **Melody**: 3-7 notes rising, landing on tonic, 3rd or 5th; borrow the main theme's first interval.
- **Palettes**: orchestral (brass triad + glockenspiel + cymbal) · chip (square arpeggio + noise crash) ·
  SNES: V1-V3 brass triad · V4 bass · V5 glock/bell · V6 kick · V7 cymbal noise · V8 SFX (plays over the clear SFX).
- **Dynamic shape**: stinger (front-loaded hit with a short tail).
- **How games and films do it**: same jingle for every level so it becomes a reward signal; star tiers lengthen it;
  key matched to the level music, or a neutral key with a quick fade.
- **Clichés to avoid**: a full major-scale run; a cymbal tail longer than the jingle.
- **Fresh angles**: last chord in Lydian; a 3/4 flourish; a jingle that quotes the level's own motif.
- **Catalog fields to fill**: function=level-complete · form_tags=[button-ending] · shape_tag=stinger ·
  rhythm_tags=[arpeggio-16th].

## 14. Victory fanfare

- **Function**: Triumph after battle; recognizable at once. Heard often, so short and clean.
- **Loop**: One-shot fanfare 2-4 bars (3-8 s), then an optional loop for a results screen (8-16 bars, 15-30 s, relaxed).
- **Tempo**: 100-160 bpm. 100 = regal; 150 = cocky and quick.
- **Meter options**: `4/4` · `12/8` swagger · `3/4` regal · `2/4` brisk.
- **Rhythmic engines**: triplet brass calls 0,160,320 then a held note · dotted 0,360,480 (dotted 8th + 16th) ·
  snare roll 1440-1920 into the last downbeat · results loop in light `shuffle` or `march`.
- **Harmonic options**: aeolian cadence Ab–Bb–C · plagal mixture C–Fm–C · chromatic mediant C–Ab–C–E ·
  Mixolydian C–Bb–F–C (all in C).
- **Melody**: Arpeggio-melody bugle call: 1-5-8 shapes, dotted rhythm, a turn or grace before the last note.
- **Palettes**: orchestral (trumpets, horns, timpani, snare, cymbals) · band (guitar lead, kit, synth brass) ·
  SNES: V1-V3 brass triad · V4 bass · V5 timpani · V6 snare · V7 cymbal noise · V8 lead harmony or SFX.
- **Dynamic shape**: front-loaded (fanfare) then flat-loop (results).
- **How games and films do it**: fanfare in brass, results loop relaxed; key a step or mediant away from the battle
  music for freshness; consistent across the game.
- **Clichés to avoid**: identical rhythm to every other fanfare; a final held chord with no motion.
- **Fresh angles**: 12/8 swagger; fanfare on the main theme's head; bVII–I ending.
- **Catalog fields to fill**: function=victory · form_tags=[intro-loop, button-ending] · shape_tag=front-loaded ·
  rhythm_tags=[march].

## 15. Defeat / game over

- **Function**: Acknowledge the loss without punishing; invite a retry. In puzzle games keep it very short so the player
  retries instantly. Must not depress or drag.
- **Loop**: One-shot 4-12 s (puzzle: 2-4 s), or a soft loop on a continue screen (8-16 bars).
- **Tempo**: 50-90 bpm, or rubato. 50 = heavy grief; 85 = shrugging "try again".
- **Meter options**: `4/4` · `3/4` · free with fermatas · `6/8` lullaby.
- **Rhythmic engines**: falling half notes then silence · slow arpeggio stopping on a held chord ·
  `bell-tones` spaced 960 apart.
- **Harmonic options**: chromatic descent Cm–Cm/B–Cm/Bb–Ab (C minor) · minor plagal Fm–Cm ·
  unresolved Cm–Ab–G (stop on V) · hopeful retry Am–F–G–C (to the relative major).
- **Melody**: Inverted or slowed main motif; 3-6 notes falling; or the jingle's shape turned downward.
- **Palettes**: solo piano or music box · slow strings · SNES: V1 lead · V2 harmony · V3 bass · V4 pad ·
  V5 echo copy · V6-V8 SFX/free.
- **Dynamic shape**: stinger · fade-in (quiet retry loop).
- **How games and films do it**: a falling version of the main motif; a quick fade into a gentle continue loop;
  arcades use a short descending figure; story games use a sombre phrase.
- **Clichés to avoid**: a descending chromatic scale played straight; a slow minor dirge for a 2-minute puzzle.
- **Fresh angles**: end on a major chord (hope); a humorous wobble for light games; stop on an unresolved V.
- **Catalog fields to fill**: function=defeat · form_tags=[unresolved-ending] · shape_tag=stinger · rhythm_tags=[rubato].

## 16. Lament / grief

- **Function**: Hold space for loss; raw emotion without manipulation. Must not over-sweeten or rush.
- **Loop**: Often a one-shot cutscene cue (1-4 min) or a slow loop (2-3 min) for a memorial scene.
- **Tempo**: 48-80 bpm or rubato. 54 is the usual default; prefer 60-76, or a rubato tempo map.
- **Meter options**: `3/4` slow, sighing · `4/4` · `6/8` lullaby-lament · `5/4` unsettled grief.
- **Rhythmic engines**:
  - `rubato`: tempo dips 5-15% at phrase ends.
  - Slow arpeggio in 8ths (harp/piano) at 240.
  - `lament-bass` in half notes (960).
  - `ground-bass` 4-bar pattern repeating.
- **Harmonic options**:
  - Lament bass: Am–E/G#–Gmaj7–D/F# (A minor, continuing to F–E).
  - Ground bass: Dm–C–Bb–A (repeat with variations above).
  - Major with minor iv: C–Fm/C–C–Fm (C).
  - Suspension chain: circle of fifths with 7-6 suspensions: Am7–Dm7–G7–Cmaj7.
  - Picardy at the end: ... Dm–E–A (A minor ending major).
- **Melody**: Long arching phrases, appoggiaturas, chromatic sighs, a wide leap that falls back by step.
  The lead may be the main theme in a slow minor transformation.
- **Palettes**:
  - Solo + strings: cello or violin over string pad.
  - Chamber: piano + cello.
  - Voice: solo voice or wordless humming choir.
  - SNES: V1 lead · V2 counter · V3 bass · V4-V5 string pad · V6 harp · V7 echo copy of lead · V8 free.
- **Dynamic shape**: arch · long-build-climax-fall · fade-in.
- **How games and films do it**: solo instrument first, strings join later; restraint, with the peak at about
  two-thirds; silence after the peak; often the main theme recast.
- **Clichés to avoid**: piano-and-strings only; a sudden key-change climax; 54 bpm C minor.
- **Fresh angles**: 3/4 slow waltz; solo voice; a major key sad song; a theme stated without accompaniment.
- **Catalog fields to fill**: function=lament · form_tags=[unresolved-ending] · shape_tag=arch | long-build-climax-fall ·
  rhythm_tags=[rubato].

## 17. Emotional reveal / cutscene

- **Function**: Underline a story turn and sync to picture. Score the feeling, not each action.
- **Loop**: Through-composed one-shot, 30 s-3 min, sectioned by shot. Hit points: `tick = sec * bpm / 60 * 480`.
  Use tempo maps and 2/4 or 3/4 bars to land hits exactly.
- **Tempo**: 60-120 bpm with a tempo map. 60 = weight; 110 = urgent revelation.
- **Meter options**: mixed (`4/4` with inserted `2/4`, `3/4`) · `6/8` · free/rubato · `5/4`.
- **Rhythmic engines**: `tremolo-pulse` strings · `rubato` with fermatas on hits · building `ostinato-8th` that
  accelerates into the reveal · `pre-hit-silence` 1-4 beats before the reveal.
- **Harmonic options**: chromatic mediant C–E (awe) or Cm–Abm (dread) · deceptive Cm–Fm–G7–Ab (rug pulled) ·
  modal mixture C–Ab–Fm–C · step-up: the theme again a semitone higher · hexatonic poles C–Abm–C–Abm (uncanny).
- **Melody**: A known leitmotif recontextualized: major→minor, slowed, re-harmonized, or in a new instrument.
- **Palettes**: orchestral (strings, horns, harp, piano) · hybrid (pads, subs, risers, piano) · chamber (string
  quartet) · SNES: V1 lead · V2 counter · V3 bass · V4-V5 strings · V6 timpani · V7 cymbal noise · V8 echo lead.
- **Dynamic shape**: pre-hit-silence · long-build-climax-fall · arch · front-loaded.
- **How games and films do it**: hit key moments; silence before the reveal; a leitmotif recast; tempo map to picture;
  avoid mickey-mousing.
- **Clichés to avoid**: a riser into a braam; a choir swell; a tutti hit on every cut.
- **Fresh angles**: the reveal in silence, the music arriving 2 s later; a solo instrument in a remote key; bitonal.
- **Catalog fields to fill**: function=reveal · form_tags=[pre-hit-silence, key-lift] · shape_tag=long-build-climax-fall ·
  rhythm_tags=[rubato, tremolo-pulse].

## 18. Menu / title screen

- **Function**: The game's identity and first impression; idle time on the title. Menus stay subdued.
  Must not fatigue during long settings sessions.
- **Loop**: Title 1-3 min with an intro sting on the logo; menu loop 16-32 bars, low-key (can be a stripped version).
- **Tempo**: 70-130 bpm. 70 = majestic, mysterious; 120 = upbeat, arcade.
- **Meter options**: `4/4` · `3/4` · `6/8` · `5/4`.
- **Rhythmic engines**: `arpeggio-16th` behind the theme · soft 8th pulse on bass · light `march` for a heroic title ·
  pad only (no engine) for the menu loop.
- **Harmonic options**: Lydian D–E/D–D–E/D (D Lydian) · aeolian cadence C–Ab–Bb–C · chromatic mediant C–E–Ab–C ·
  sus float Csus2–Gsus4–Fsus2–Csus2 · modal mixture C–Fm–Ab–C (all in C unless marked).
- **Melody**: The main theme, the most memorable hook in the game: 4-bar motif + 8-bar phrase.
  Title gets the full theme; menu gets a fragment.
- **Palettes**: orchestral (strings, horns, harp, piano) · synth/chip (arps, pads, lead) · chamber (piano + string
  quartet) · SNES: V1 lead · V2 counter · V3 bass · V4 arp · V5 pad · V6 kick · V7 noise · V8 bell/echo
  (the title has no gameplay SFX, so all 8 voices are free; the menu needs V8 for cursor blips).
- **Dynamic shape**: fade-in · arch · front-loaded (title hit).
- **How games and films do it**: title sting on the logo, then the theme; attract-mode loop; ambient menus;
  puzzle games favor catchy, bright titles.
- **Clichés to avoid**: full-orchestra bombast for a cozy game; the main theme looped for the settings menu.
- **Fresh angles**: theme on a solo instrument; a 5/4 title; a music-box menu variant.
- **Catalog fields to fill**: function=title | menu · form_tags=[intro-loop, rondo-return] · shape_tag=fade-in | arch ·
  rhythm_tags=[arpeggio-16th].

## 19. Credits

- **Function**: Closure, reflection and a medley of themes; a long one-shot. Must not drag or be one theme looped.
- **Loop**: One-shot, 3-8 min, multi-section medley with transitions; tempo changes between sections.
- **Tempo**: 60-130 bpm, varied per section.
- **Meter options**: section-dependent: `4/4` ballad · `3/4` waltz · `6/8` · `5/4`.
- **Rhythmic engines**: `march` (heroic section) · `waltz` (town section) · ballad 8ths (lament section) ·
  `rubato` (last solo).
- **Harmonic options**: pivot chord between theme keys (A minor → C: Am–Dm (iv = ii)–G7–C) ·
  chromatic-mediant hand-offs C → E → Ab · step-up for the final section (C → Db) · modal mixture for a
  bittersweet close (C–Ab–Fm–C).
- **Melody**: Each theme once; the final section restates the main theme in augmentation; possibly end with the very
  first motif on a solo instrument.
- **Palettes**: orchestral + choir · band (pop/rock arrangement of the main theme) · chamber (solo piano coda) ·
  SNES: title voice plan, re-voiced per section (swap V1 timbre each theme).
- **Dynamic shape**: two-wave · apotheosis · unresolved-ending or button-ending.
- **How games and films do it**: suite/medley; an end-credits song; a quiet post-credits sting.
- **Clichés to avoid**: one theme looped for 5 minutes; every section at the same tempo.
- **Fresh angles**: a waltz credits; solo piano medley; end on an unresolved chord to hint at a sequel.
- **Catalog fields to fill**: function=credits · form_tags=[apotheosis, rondo-return] · shape_tag=two-wave ·
  rhythm_tags=[march, waltz, rubato].

## 20. Stinger (2-6 s event cue)

- **Function**: Mark an event instantly (item get, secret found, alert, door opens, piece locks, discovery, danger).
  Must be distinct from SFX and from other stingers, yet one family.
- **Loop**: One-shot, 1-3 bars. Either in the key of the underlying loop (duck the music), or key-neutral
  (unison, pentatonic, open 5ths) so it fits over anything.
- **Tempo**: match the underlying loop, or free.
- **Meter options**: free · one `4/4` bar · `3/4` flourish · `6/8`.
- **Rhythmic engines**: rising arpeggio in 16ths (120) or 32nds (60) · `grace-note-flick` into a held note ·
  drum fill into a hit · `cluster-swell` for danger.
- **Harmonic options**: unison/octave (key-neutral) · Cadd9 (discovery) · C + F# tritone (danger) ·
  C–E chromatic mediant (reveal) · Csus4 left hanging (something is coming).
- **Melody**: 2-5 notes, linked to a motif (the stinger is the motif's head).
- **Palettes**: orchestral (brass, harp gliss, cymbal) · chip (square arpeggio, noise) ·
  SNES: V1-V3 triad · V4 bell · V5 noise · V6-V8 free (stingers often steal voices from the loop).
- **Dynamic shape**: stinger · front-loaded · cluster-swell.
- **How games and films do it**: one stinger per event type, all sharing an instrument; key-neutral writing;
  the music ducks under it.
- **Clichés to avoid**: a stinger identical to an SFX; a tail too long.
- **Fresh angles**: a stinger from the level's motif; a reverse swell; silence as the stinger.
- **Catalog fields to fill**: function=stinger · form_tags=[stinger] · shape_tag=stinger · rhythm_tags=[].

---

# Part 2: Devices library

Each tag is usable in a catalog's harmonic_tags, rhythm_tags or form_tags. When anti-sameness.md asks for something
unused, pick from these rows. MIDI column: how to write it at PPQ 480 (GM program numbers 0-based, as in score.py and instruments.md).

## A. Harmonic devices

| tag | what it is | effect | MIDI |
|---|---|---|---|
| pedal-point | bass holds one note under changing chords | tension, gravity | bass held whole bars, re-struck each bar; chords move above |
| ground-bass | 2-8 bar bass line repeating under varied upper parts | inevitability, ritual | repeat the bass list verbatim; vary chords/melody each pass |
| lament-bass | bass falls tonic to dominant by step, often chromatic | grief, fate | bass A G# G F# F E in half notes (960) under minor chords |
| chromatic-mediant | chord a 3rd away, outside the key, sharing one note | awe, shock, lift | C→E or C→Ab; hold the common tone, move others by step |
| neapolitan | bII major, usually first inversion, before V | dark pathos (a common default) | in Cm: F-Ab-Db → G7 → Cm |
| aug-sixth | chord with an aug 6th resolving outward to V | climactic pull | in Cm: Ab-C-Eb-F# → G; bass Ab down, top F# up |
| diminished-seventh | stacked minor 3rds, four possible resolutions | alarm, pivot | B-D-F-Ab → C, or to any tonic a minor 3rd away |
| minor-third-cycle | tonic moves by minor 3rds | symmetry, endless threat | Cm→Ebm→F#m→Am, 1-2 bars each |
| octatonic | half-whole scale; triads a minor 3rd apart | menace, machinery | scale C Db Eb E F# G A Bb; chords C, Eb, F#, A |
| whole-tone | six-note scale of whole steps | dream, unreality | C D E F# G# A#; augmented triads |
| hexatonic | alternating m2 and M3; "polar" triads | uncanny, sublime | C major ↔ Ab minor (C-E-G ↔ Ab-B-Eb) |
| quartal | chords stacked in 4ths | open, modern or ancient | D-G-C-F; move in parallel |
| cluster | adjacent seconds stacked | dread, glare, shimmer | 4-6 notes within a 4th, e.g. 60-61-62-63 |
| polychord | two triads at once in separate registers | grandeur, strain | D major high over C major low |
| planing | one chord shape moved in parallel | color, chant | same voicing shifted by step: Cmaj7→Dmaj7→Ebmaj7 |
| modal-mixture | chords borrowed from the parallel mode | bittersweet | in C: Fm, Ab, Bb, Eb |
| picardy | minor piece ends on a major tonic | hope, release | last chord C-E-G instead of C-Eb-G |
| deceptive | V goes to vi or bVI instead of I | surprise, delay | G7→Am or G7→Ab |
| dorian-vamp | i–IV with the major 6th | groove, cool, noble | Dm7–G; B natural in the melody |
| lydian-lift | raised 4th; I–II | wonder, flight | F–G/F; melody leans on B natural |
| phrygian-bite | b2 over the tonic | menace, heat | Em–F–Em; melody E-F half step |
| mixolydian-rock | bVII–IV–I | swagger, folk-rock | D–C–G–D |
| line-cliche | one inner voice moves chromatically over a held chord | motion inside stasis, noir | Am–Am(maj7)–Am7–Am6: A G# G F# |
| andalusian | i–bVII–bVI–V descent | fatal, dramatic | Am–G–F–E |
| circle-of-fifths | roots fall by 5ths | momentum, baroque drive | Am–Dm–G–C–F–B°–E–Am |
| step-up-modulation | section repeats a semitone or tone higher | lift, urgency | transpose all pitched tracks +1/+2 at the section |
| tritone-shift | jump to a chord a tritone away | rupture, alien | Dm→Abm |
| bitonal | two keys at once in separate layers | conflict, irony | melody in F# major over a C minor bed |
| drone | sustained root/5th under everything | timeless, ritual | root + 5th held, re-struck every 2-4 bars |
| ostinato-harmony | harmony implied by a repeating figure | hypnotic | 1-bar arpeggio repeats; change one note every 2 bars |
| backdoor-cadence | bVII7–I or iv–I instead of V–I | warm, nostalgic | Bb7–C, Fm–C |
| aeolian-cadence | bVI–bVII–I (or i) | heroic, epic | Ab–Bb–C |
| sus-float | sus2/sus4 chords left unresolved | open, airy | Csus2–Fsus2–Gsus4 |
| major-minor-flip | same tonic alternates major and minor | emotional double-take | C–Cm–C–Cm by bar or by phrase |

## B. Rhythmic engines

| tag | what it is | effect | MIDI |
|---|---|---|---|
| half-quarter-only | only half and quarter notes | weight, solemnity (the common rut) | durations 960/480 only |
| heartbeat | lub-dub pairs | dread, life (a common default) | kick 0,180 per half bar, velocity 90/70 |
| gallop | 8th + two 16ths | charge | per beat 0,240,360 |
| 16th-chug | palm-muted 16ths | aggression, metal drive | 16 per bar; accents 0,360,720,1080,1440 |
| march | snare/timpani dotted patterns on a 2-beat pulse | resolve, military | snare 0,360,480,960,1320,1440 |
| waltz | oom-pah-pah in 3/4 | dance, nostalgia | bass 0, chords 480,960 per 1440 bar |
| ostinato-8th | repeated 8ths | motor, urgency | 8 per 4/4 bar on one or two pitches |
| ostinato-332 | 8ths grouped 3+3+2 | lilt inside drive | accents 0,720,1440 in 4/4 |
| swing | uneven 8ths | jazz, ease | off-8ths at 320 instead of 240 |
| shuffle | heavy swung groove in kit and bass | strut | hat 0,320,480,800...; kick 0,960; snare 480,1440 |
| odd-meter-5 | 5 beats, 3+2 or 2+3 | restless, asymmetric | 5/4 bar 2400; accents 0,1440 (3+2) |
| odd-meter-7 | 7 eighths, 2+2+3 etc. | lurch, tension | 7/8 bar 1680; accents 0,480,960 |
| mixed-meter | bar lengths change in a pattern | unstable, cinematic | alternate 4/4 (1920) and 3/4 (1440) or 7/8 |
| hemiola | three duple groups across two triple bars | tug, cadence push | in 3/4: accents 0,960,1920 over 2880 |
| polyrhythm-3-2 | triplets against duple | friction, shimmer | A every 320, B every 480 |
| polymeter | patterns of different length looping together | phasing, hypnosis | 3-beat (1440) pattern over 4/4 bars |
| metric-modulation | a note value becomes the new beat | tempo change without a break | new bpm = old × 480 / old_note_ticks (dotted 8th: x1.333) |
| tempo-push | gradual accelerando | rising panic | tempo event every bar, +2-4 bpm |
| rubato | elastic tempo | intimacy | tempo dips 5-15% at phrase ends; or offsets ±30 ticks |
| breakbeat | syncopated kit groove | modern drive | kick 0,600,1200; snare 480,1440; ghost 16ths |
| blast | alternating 16th kick and snare | chaos, peak | kick and snare alternate every 120 |
| taiko-ensemble | big drums interlocking | ritual power | low 0,720,1440; mid 240,480,1200; rim fill 1680-1920 |
| clave | 3-2 son clave | dance, warmth | 0,360,720,1200,1440 |
| tresillo | 3+3+2 single line in bass/kick | groove | 0,720,1440 |
| arpeggio-16th | chord tones cycled in 16ths | sparkle, motion | per beat 1-3-5-8 at 0,120,240,360 |
| tremolo-pulse | tremolo strings accented on the pulse | nervous energy | 32nds (60) with velocity peaks at 0,480,960,1440 |
| half-time | backbeat on beat 3 only | heavy, huge | kick 0; snare 960 |
| double-time | backbeat twice as often | urgency | snare 240,720,1200,1680; hats every 120 |
| backbeat | snare on 2 and 4 | pop/rock grounding | kick 0,960; snare 480,1440 |
| ticking-clock | metronomic high clicks | time pressure | rim/woodblock every 240 or 480, fixed velocity |

## C. Melodic devices

| tag | what it is | effect | MIDI |
|---|---|---|---|
| wide-leap-hook | opens with a 6th, octave or wider | heroic, yearning | first interval ≥ 9 semitones, then step back |
| pentatonic-hook | tune from a five-note scale | folk, catchy | scale degrees 1 2 3 5 6 only |
| chromatic-sigh | falling half-step pairs | grief, longing | pairs (Eb→D) 480+480, second note softer |
| appoggiatura | accented non-chord tone resolving by step | ache | on-beat dissonance, resolves on the next 8th/quarter |
| call-and-answer | phrase answered by another voice or register | dialogue, groove | 2 bars lead, 2 bars counter instrument |
| sequence-up | motif repeated a step higher | build | transpose the motif +2 per repeat |
| sequence-down | motif repeated a step lower | resignation | transpose the motif -2 per repeat |
| pedal-melody | melody repeats one note while harmony moves | obsession, tension | top voice fixed pitch; chords change below |
| ornamented-turn | turns/mordents on main notes | elegance, SNES-era flourish | upper-main-lower-main 16ths/32nds before a long note |
| arpeggio-melody | tune outlines the chords | fanfare, bright | melody notes = chord tones only |
| recitative | speech rhythm, free, sparse accompaniment | narrative, intimate | irregular durations over held chords |
| bell-tones | sparse high single notes, long decay | magic, loneliness | high register, velocity 60-80, long release |
| motor-melody | perpetual 16th line | virtuosic drive | continuous 120-tick notes, arch contour |
| stepwise-hymn | mostly steps, long notes | calm, noble | intervals ≤ 2 semitones, half/whole notes |
| blue-note | b3/b5/b7 inflection in major | swagger, soul | grace b3 into 3 |
| counter-melody | independent second line | richness | contrary motion; moves when the lead holds |
| long-note-over-motion | slow tune over a fast engine | grandeur within speed | whole-note melody over a 16th ostinato |
| grace-note-flick | quick grace into the main note | sparkle, SNES character | 30-60 tick note just before the main note |
| octave-displacement | melody notes jump octaves | angular, modern | move every 3rd note ±12 |

## D. Texture and color devices

| tag | what it is | effect | MIDI |
|---|---|---|---|
| unison-tutti | everyone plays the line | power, statement | same notes across tracks in octaves |
| canon | line imitated after a delay | inevitability, craft | copy the track, offset 1-2 bars |
| fugato | subject entries at the 5th/octave | mounting complexity | entries every 2-4 bars at +7/+12 |
| stretto | entries overlap closer and closer | climax compression | offset shrinks 2 bars → 1 bar → 2 beats |
| solo-and-pad | one voice over a sustained bed | intimacy | lead + pad with CC11 swells |
| antiphonal | groups alternate across space | ceremony, space | opposite CC10 pans; alternate phrases |
| klangfarben | melody passed note by note between instruments | color, kaleidoscope | split the melody across 3-4 tracks |
| cluster-swell | cluster crescendo | rising dread | CC11 0→127 over 2-4 bars |
| glass-and-air | high, soft, airy timbres | fragility, wonder | celesta/harmonics/flute, velocity 40-60 |
| sub-drone | very low sustained tone | dread, scale | C1-C2 synth bass held |
| organ-plenum | full organ chords | sacred, monumental (a common default) | GM 19 Church Organ, 4-5 note chords, low pedal |
| choir-chant | syllabic choir in rhythm | ritual, epic (a common default) | GM 52/53 short notes on 8ths |
| music-box-ghost | tinny, fragile tune | haunted childhood | GM 10 Music Box, high register, slight detune |
| echo-wash | long S-DSP echo, high feedback | cavern, dream (SNES) | long EDL, feedback 60-90%, echo on lead only |
| detuned-pair | two voices tuned slightly apart | chorus warmth (SNES trick) | duplicate track, pitch bend ±8-15 cents |
| arpeggio-chord | rapid arpeggio replaces a chord on one voice | chip shimmer, saves voices | cycle chord tones every 60 or 120 on one track |
| pizz-bed | pizzicato carries harmony and bass | lightness, wit | GM 45 Pizzicato, short notes |
| brass-chorale | slow brass hymn | dignity, resolution | 4-part brass half notes |
| string-tremolo-bed | tremolo strings sustained | suspense, shimmer | GM 44 Tremolo Strings or 32nd retriggers |
| chamber-thin | 2-4 solo instruments only | candor, intimacy | max 4 tracks, solo patches |
| theme-relay | the theme climbs through the orchestra: each statement a new color and a higher register, over a rising bass, answered across sections | grabs attention and builds without only getting louder | each statement on a new track a 4th to an octave higher, entering on a pickup under the last note of the one before; answers an octave up in another family |

## E. Form and shape devices

| tag | what it is | effect | MIDI |
|---|---|---|---|
| long-build-climax-fall | quiet → peak at ~70-85% → short descent | catharsis (the common rut) | velocity/CC11 ramp + layer entries |
| arch | rise to a central peak, then mirror back | balance | ABCBA, density up then down |
| terraced | stepped levels with plateaus | ritual escalation | section blocks, +8-15 velocity per step |
| flat-loop | constant energy | low fatigue | no section changes density by more than one layer |
| two-wave | two builds, the second higher | story inside a loop | second wave adds a layer and a key or octave lift |
| front-loaded | maximum at the start, then settles | impact | tutti bars 1-4, then thin |
| fade-in | emerges from near silence | mystery, dawn | CC11 rising over 4-16 bars |
| pulse-ostinato | one engine throughout, colors change | hypnosis | one ostinato track never stops |
| stinger | one short event | marker | 1-3 bars, one-shot |
| rondo-return | refrain returns between episodes | familiarity | ABACA |
| ebb-and-flow | repeated swells and recessions | breathing, organic | CC11 wave every 4-8 bars |
| false-climax | apparent peak cut off, real peak later | surprise, extra payoff | build, silence, thin restart, bigger rebuild |
| pre-hit-silence | 1-4 beats of silence before a hit | impact | all tracks rest before the downbeat |
| key-lift | modulation up at a section | lift | transpose +1/+2/+5 |
| breakdown | strip to 1-2 layers mid-piece | contrast, resets ears | bass + drum or pad only for 4-8 bars |
| apotheosis | theme in full glory at the end, transformed | transcendence | theme augmented, major, tutti |
| unresolved-ending | stops off the tonic | open question | end on V, iv or a sus chord |
| phase-shift | section change on game state | responsiveness | sibling cue or stems at the same tempo; switch on a bar line |
| layer-stack | stems added by game state | adaptive intensity | each layer a separate track group, all the same length |
| intro-loop | one-time intro, then the loop body | clean entry | export intro and loop separately, or mark loop start |
| button-ending | short decisive final hit | closure, wit | tutti stab on the last beat after a rest |

## F. Contrast pairs for the dark-boss rut

Pick from these inside the director's taste (SKILL.md 3A), on the axes where the catalog is stuck; never one per row.
In battle, boss and action cues, a 12/8 or 6/8 gallop, Dorian heroics and a lone horn call read dated unless
the director asks for them.

| overused | alternative 1 | alternative 2 | alternative 3 |
|---|---|---|---|
| minor key | lydian-lift (major, wondrous menace) | dorian-vamp (noble, grooving) | major-minor-flip |
| slow tempo (~54 bpm) | 140-170 with half-time kit | double-time at 100-120 | 96-110 march |
| 4/4 | odd-meter-7 (7/8) | 12/8 or 6/8 compound | mixed-meter or 5/4 |
| organ | brass-chorale | chamber-thin strings | synth arps or guitar |
| choir | solo voice or solo instrument | unison-tutti horns | glass-and-air |
| heartbeat | taiko-ensemble | ticking-clock | tremolo-pulse, or no percussion |
| neapolitan | chromatic-mediant | aug-sixth | deceptive or backdoor-cadence |
| build-from-silence | front-loaded | terraced | rondo-return |
| half-quarter-only rhythm | gallop | ostinato-332 | swing or shuffle |
| horn lead | solo cello or violin | synth or guitar lead | woodwind or reed lead |
| long-build shape | two-wave | ebb-and-flow | false-climax |
| low register | glass-and-air | bell-tones | octave-displacement into mid-high |

## G. Older tags the check also matches

These tags come from before this library. They stay valid (the check matches them), so use them when they
describe a new cue exactly.

| tag | what | group |
|---|---|---|
| harmonic-minor | minor with the raised 7th: V, V7, viio7, the augmented 2nd | harmonic |
| aeolian | natural minor: bVI and bVII, no leading tone | harmonic |
| tritone | the tritone as a featured melodic or harmonic interval | harmonic |
| chromatic-bass | bass climbing or falling by semitones under the harmony | harmonic |
| cadential-64-pedal | a long dominant pedal under i6/4 that must resolve | harmonic |
| chorale | block homophonic hymn rhythm | rhythmic |
| rock-kit | rock kit with backbeat and tom fills | rhythmic |
| double-kick | 16th or 32nd kick drum | rhythmic |
| toccata-16th | continuous 16th figuration on keys or organ | rhythmic |
| long-build | most of the cue is one rise | form |
| climax-late | the peak sits in the last third | form |
| come-down | a real descent after the peak | form |
| loop-body | the loop holds the main arc | form |
| intro-outro | intro before the loop, ending after it | form |
| passacaglia | variations over a repeating bass | form |
| theme-and-variations | one theme, each section a variation | form |
| theme-restatements | the same theme stated again and again, growing | form |
| toccata-section | a virtuosic figuration section inside the cue | form |
| two-halves | two contrasting halves (e.g. symphonic then metal) | form |
| drop | a sudden change of texture and weight at one bar | form |
| verse-like-abab | alternating A and B themes like verse and chorus | form |
