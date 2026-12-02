# soundfonts/

Put a General MIDI SoundFont (`.sf2`) here when your system has none in the usual folders, for example
GeneralUser GS from its author's site. Files here are ignored by git.

The tools look for a SoundFont in this order (see `tools/paths.py`): the file named by `MUSIC_TOOLKIT_SF2`;
`FluidR3_GM.sf2`, then `GeneralUser*.sf2`, then `default-GM.sf2` in the system folders (`/usr/share/sounds/sf2`,
`/usr/share/soundfonts`, Homebrew's `share/soundfonts`, `~/Library/Audio/Sounds/Banks`, ...); then this folder,
the same names first and then any other `.sf2`. `python3 tools/paths.py --soundfont` prints the one it found.
