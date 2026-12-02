# game-composer skill

The agent skill that drives the toolkit. It tells the agent how to turn a request ("a 90-second looping
exploration cue for a misty forest level") into a brief, a note-for-note spec, a Python score that writes General
MIDI, and a rendered, mastered, checked cue with a loop file that wraps cleanly.

| File | What it holds |
|---|---|
| `SKILL.md` | The method, in order: find the toolkit, brief, taste and era check, catalog check, compose, verify, render, measure, loop, deliver |
| `references/interpretation.md` | Turning feelings, scenes and references into musical choices |
| `references/anti-sameness.md` | Keeping each cue different from the last; `plan.json` and `entry.json` templates; tag vocabulary |
| `references/cue-recipes.md` | Parameter ranges per cue type (battle, boss, stealth, town, lament, stinger...) and a devices library |
| `references/theory.md` | Harmony, modes, chromatic devices, modulation, counterpoint, odd meters |
| `references/form-orchestration.md` | Form for games, builds and climaxes, orchestration, motif development |
| `references/instruments.md` | Ranges, idioms, GM programs and how FluidSynth responds to each controller, synths, SNES voices |
| `references/flow-and-builds.md` | Legato, CC11 phrasing, the breath-and-bow rule, transitions, energy maps, loop seams and loop output |
| `references/engineering.md` | Render commands, the synth and sound-design layer in GM, measuring, the loop crossfade, sub-agent prompts, README template |

Install: `./install.sh` in the toolkit root links this folder into `~/.claude/skills/game-composer` (Claude Code)
and `~/.agents/skills/game-composer` (Antigravity and other agents that read the same SKILL.md format). By hand:
`ln -s "$PWD" ~/.claude/skills/game-composer` from inside this folder.

The skill finds the toolkit through `$MUSIC_TOOLKIT`, then `~/.config/music-toolkit/root`, then the folders
above the current one. Run `python3 tools/paths.py` from the toolkit root to see which soundfont it will use.
