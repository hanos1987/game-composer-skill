# Anti-sameness protocol

Every cue must sound like itself. The catalog remembers what came before, so you can choose against it.

Contents: 1 Why · 2 The axes · 3 The procedure · 4 plan.json and entry.json · 5 Reading check output ·
6 Linked cues · 7 Hidden sameness · 8 Tag vocabulary

## 1. Why

Cues written from similar prompts come out alike. Run `python3 tools/catalog.py stats` for your catalog's
numbers (with no earlier cues there are none yet, and the common defaults below are your guide). The usual
pattern when nothing steers: C minor, tempos of 54-60 bpm, 4/4, the "start from one held note, add a layer every
8 bars, 12-bar fff climax, come down" form, organ and choir, a heartbeat that grows into full drums, a Neapolitan
or diminished-seventh climax, melodies in half and quarter notes only.

The opposite failure is just as real. Taking the least-used value on every axis at once (12/8 gallop, Dorian,
pure orchestra with no modern percussion or synth, a brass fanfare call) can pass every check and still sound
like early-90s fantasy-RTS MIDI. Contrast is chosen inside the director's taste (SKILL.md section 3A-B), never
from the emptiest corner of the catalog.

## 2. The axes

The 8 big axes (the check counts how many differ) plus 4 more. For each, the question to ask and the range of
answers.

| Axis | Ask | Range of answers |
|---|---|---|
| Key and mode | What center, what color? | 12 tonics x major, minor, the church modes, harmonic/melodic minor modes, octatonic, whole-tone, pentatonic, modal mixture; key changes inside the cue |
| Tempo | What pace does the moment need? | 40-200 bpm; half-time and double-time feels; tempo pushes and pulls; metric modulation |
| Meter | What gait? | 2/4, 3/4, 4/4, 6/8, 9/8, 12/8, 5/4, 5/8, 7/8, 7/4, 11/8, mixed or changing meters, polymeter |
| Palette | Which families? | Orchestra, chamber, solo plus pad, choir, organ, piano, rock or metal band, synths, world instruments, SNES 8 voices, hybrids; what is left out matters as much |
| Lead color | Who sings the tune? | Any instrument or voice; a new lead per section; two leads in dialogue |
| Harmony | What harmonic language? | Functional major/minor, modal vamps, pedal-based, chromatic mediants, quartal, octatonic, whole-tone, polychords, line clichés, ground basses (theory.md) |
| Shape | What does energy do over time? | long-build-climax-fall, arch, terraced, flat-loop, two-wave, front-loaded, fade-in, pulse-ostinato, stinger, rondo-return, ebb-and-flow, sudden-drop, spiral |
| Figures | What rhythmic engine? | Half/quarter only, ostinato 8ths, 3+3+2, gallop, chug, march, waltz, swing, shuffle, breakbeat, taiko ensemble, arpeggio 16ths, tremolo pulse, rubato |
| Form | How is it built? | Loop body, intro+loop+outro, AABA, rondo, variations, passacaglia, verse-chorus, phases, through-composed |
| Motif | What interval cell? | The first 4-8 intervals; avoid the defaults (up a fifth from the tonic, a stepwise minor descent) |
| Register | Where does the weight sit? | Low, mid, high, wide, or hollow (high and low with an empty middle) |
| Rhythm profile | How busy are the lines? | Measured from the MIDI: note lengths, off-beat share, triplets |

## 3. The procedure

1. **Read.** `python3 tools/catalog.py stats` from the toolkit root. Note the OVERUSED values, the
   "never used yet" lists and the director notes. With an empty catalog nothing is overused and everything
   is "never used": go straight to step 2.
2. **Open the recipe** for the cue's function in `cue-recipes.md`. It gives the ranges that work for that
   moment: tempo band, meters, engines, harmonic options, palettes, shapes.
3. **Choose per axis, taste first**: within the recipe's range and the director's liked space, move away from the
   catalog on the axes where it is stuck (the OVERUSED lines): if it is mostly slow, go fast where the
   function allows; if mostly 4/4, try another meter; if mostly C minor, another key or mode; if mostly organ
   and choir, a hybrid, band or synth palette. Leave the other axes in the liked space. Never take the
   least-used value on every axis at once: unused corners are often unused because they don't fit.
4. **Keep it musical and current.** Contrast is a means. A choice that fights the game moment, the director's taste or
   the style sentence is wrong even if it is new. Fill the taste-fit table (SKILL.md 3A) and the era check
   (3B) in SPEC.md, one line per axis saying why that value serves the moment.
5. **Plan check.** Write `<cue>/plan.json` (section 4) and run `python3 tools/catalog.py check <cue>/plan.json`.
   PASS (exit 0) means go. On REVISE or FAIL, change the shared axes the output names, starting with the
   heaviest (key, tempo, palette), and check again.
6. **Compose** (SKILL.md steps 4-6).
7. **Signature check.** Fill `<cue>/entry.json` from what you actually wrote (it can differ from the plan), run
   `python3 tools/catalog.py check <cue>/entry.json --midi <cue>/<name>.mid`. The measured palette, register,
   rhythm and energy shape count now. If it drifted close to an old cue, revise the score (re-orchestrate,
   change the engine, move the register), not the entry.
8. **Record.** `python3 tools/catalog.py add <cue>/entry.json` measures the MIDI, writes CATALOG.json and
   regenerates CATALOG.md.

## 4. plan.json and entry.json

Same format; the plan is written before composing, the entry after. Free-text fields help the next composer;
tag fields are what the check compares. Every field is optional except `id` and `title`, but the check can only
compare what you fill in.

```json
{
  "id": "glass-orchard",
  "title": "The Glass Orchard",
  "dir": "cues/glass-orchard",
  "midi": "cues/glass-orchard/glass_orchard.mid",
  "date": "2026-11-18",
  "relation": {"type": "original", "of": null},
  "described": {
    "function": "puzzle-calm",
    "format": "snes-8voice",
    "emotion": "curious, cool, quietly satisfying",
    "tonic": "A", "mode": "lydian", "key_text": "A Lydian, turning to F# minor in the B section",
    "tempo_bpm": 104, "tempo_text": "104 steady",
    "meter": "7/8", "meters": ["7/8", "4/4"],
    "form": "Intro 2 bars, A 8 bars, B 8 bars, A' 8 bars; loop A-B-A'; 4-bar ending stinger",
    "form_tags": ["intro-outro", "loop-body", "aaba"],
    "harmonic_language": "Lydian vamp over an A pedal, chromatic-mediant shift to F major at the B section",
    "harmonic_tags": ["lydian-lift", "pedal-point", "chromatic-mediant"],
    "signature_rhythms": "2+2+3 eighths in plucks; marimba answers on the 3",
    "rhythm_tags": ["odd-meter-7", "ostinato-8th"],
    "lead_colors": ["marimba", "flute"],
    "lead_tracks": ["V1 Marimba"],
    "palette": "SNES: marimba, pizzicato, flute, soft pad, glass bell, kick and shaker on the noise voice",
    "palette_tags": ["snes-8voice", "mallets", "chamber"],
    "families": {"mallets-bells": 0.35, "strings": 0.25, "flutes": 0.2, "synth-pad": 0.1, "drums": 0.1},
    "motif": {"notes": "E F# B A G# E", "intervals": [2, 5, -2, -1, -4], "text": "rising fourth hook on the #4"},
    "dynamic_shape": "flat loop with a lift in B; no climax",
    "shape_tag": "flat-loop",
    "register": "mid-high, no sub",
    "register_tag": "high",
    "loop": {"start_bar": 3, "end_bar": 27}
  }
}
```

`families` in a plan is your intended share per GM family (the families list is in section 8). The MIDI
measurement replaces it later. `lead_tracks` are track names in your MIDI.

## 5. Reading check output

- **Sameness** is 0-1 per catalog cue: a weighted mean over key (2), tempo (2), palette (2), harmony (1.5),
  shape (1.5), meter, lead, rhythm, figures, form, motif (1 each) and register (0.5).
- **Shared axes** are the features that score 0.8 or more against that cue. Change those first.
- **Differing big axes** is how many of key, tempo, meter, palette, lead, harmony, shape and figures score
  under 0.5. You need at least 4 against every unrelated cue, or 3 when `function` is battle, mid-boss, boss,
  boss-p1, boss-p2, final-battle or chase (strong genre expectations; `--min-differing N` overrides).
- **Verdict:** FAIL at 0.70 or more, or fewer than 3 differing big axes. REVISE at 0.55 or more, or fewer than
  the 4 (or 3) above. Otherwise PASS. Declared relatives are listed but don't count.
- **OVERUSED** lines name your values that many earlier families already use ("C minor: 6 of 10 families").
  Avoid them unless the brief needs them; if it does, say why in SPEC.md.
- The tool counts family trees, not files, so arrangements and revisions don't inflate the counts.

## 6. Linked cues

The director may want a cue tied to another: a leitmotif, a variation, a new arrangement, a revision.

| Relation | Keep | Change |
|---|---|---|
| leitmotif | the motif's interval cell and rhythm (or one of them) | everything else: key, tempo, meter, palette, harmony, shape |
| variation | the motif and part of the harmony | at least two of key, meter, tempo, palette, and the shape |
| arrangement | notes, form and harmony | format and palette (orchestral to SNES, organ to metal) |
| revision | the piece | only what the director's note asks for |

Set `"relation": {"type": "leitmotif", "of": "<catalog id>"}` in plan.json. The check then lists that cue's
family separately and judges the new cue against everything else.

## 7. Hidden sameness

The check can't see everything. Watch for:
- **Copied skeletons.** Cues started from the same score.py (an example's or an earlier cue's) end up with one
  track layout, one program-change plan and almost the same section bars. Reuse helpers, not structure.
- **Same build route.** Adding one family every 8 bars, bottom up, is the default. See form-orchestration.md.
- **Same climax device.** Neapolitan plus everything at fff. Choose another (theory.md, form-orchestration.md).
- **Same opening.** A single held note from silence is the default opening. Open with rhythm, a melody alone,
  a chord already in motion, or a hit.
- **Same ending.** A lone low note fading out after a ritardando. End on a stinger, mid-phrase, in major, on
  an unresolved chord, or loop with no ending.
- **Same title flavor.** Thrones, crowns, ashes, the dark. A new title helps a new cue.

## 8. Tag vocabulary

Use these in the tag fields so the check can match them. Add a new tag only when none fits, in the same
kebab-case style. The devices library in cue-recipes.md explains each device.

- **function** (one per recipe in cue-recipes.md): battle, mid-boss, boss-p1, boss-p2, final-battle, chase,
  stealth, exploration, dungeon, town, shop, puzzle-calm, puzzle-hard, puzzle-timed, level-complete, victory,
  defeat, lament, reveal, title, credits, stinger
- **format:** orchestral-gm, hybrid-gm, snes-8voice, gm-8ch, organ-gm, hybrid-metal-gm, band-gm,
  synth-gm, chamber-gm
- **shape_tag:** long-build-climax-fall, arch, terraced, flat-loop, two-wave, front-loaded, fade-in,
  pulse-ostinato, stinger, rondo-return, ebb-and-flow, sudden-drop, spiral
- **register_tag:** low, mid, high, wide, hollow
- **palette_tags:** orchestra, chamber, strings-only, choir, organ, piano, mallets, rock-band, metal-band,
  synth, synth-pad, world-perc, world-melodic, snes-8voice, gm-8ch, solo-and-pad
- **families** (from GM programs, measured): keys, mallets-bells, organ, guitar, bass, strings, harp, timpani,
  choir, orch-hit, brass, reeds, flutes, synth-lead, synth-pad, synth-fx, world, percussion, sfx, drums
- **harmonic_tags, rhythm_tags, form_tags:** the tag names in cue-recipes.md Part 2: groups A-E, plus group G
  for the older tags the check also matches. Melodic and texture devices (groups C and D) can go in any of
  the three lists where they define the cue.
