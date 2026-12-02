#!/usr/bin/env bash
# install.sh: set up the music toolkit and its agent skill on Linux or macOS (WSL counts as Linux).
#
# What it does, in order (every step is safe to repeat):
#   1. checks for python3 (3.9 or newer), fluidsynth, ffmpeg and ffprobe, and prints how to install what is
#      missing with apt, dnf, pacman or Homebrew. It never runs sudo or a package manager itself.
#   2. looks for a General MIDI SoundFont the way tools/paths.py does (MUSIC_TOOLKIT_SF2, FluidR3_GM or GeneralUser
#      GS in the usual folders, then soundfonts/ here) and says how to get one when there is none. It downloads
#      nothing.
#   3. makes .venv in the toolkit folder and installs requirements.txt into it (--no-venv skips this)
#   4. writes the toolkit's path to ~/.config/music-toolkit/root, so the skill finds the tools from any folder
#   5. links skill/game-composer into ~/.claude/skills/game-composer (Claude Code) and
#      ~/.agents/skills/game-composer (Antigravity); --copy copies it instead
# A skill folder or link that is already there and is not this toolkit's is left alone, unless --force, which
# first moves it aside to <name>.bak-<date>-<time>. --uninstall removes only what this script made: links to this
# toolkit's skill, copies it made (they hold a .music-toolkit-install file naming this toolkit) and the config
# file when it names this toolkit. The toolkit folder and its .venv stay.
# Everything goes under $HOME, so HOME=/some/test/folder ./install.sh installs into a test home.
#
# How to run: ./install.sh [--claude] [--antigravity] [--copy] [--force] [--no-venv] [--dry-run] [--uninstall]
#   --claude        only ~/.claude/skills (Claude Code)        --antigravity  only ~/.agents/skills (Antigravity)
#                   (neither: both)
#   --copy          copy the skill instead of linking it (run install.sh again after you edit the skill)
#   --force         move an existing skill folder or link that is not this toolkit's aside, then install
#   --no-venv       skip .venv; use your own python with the packages from requirements.txt
#   --dry-run       print what it would do and change nothing
#   --uninstall     remove this toolkit's skill links or copies and its config file
#   PYTHON=/path/to/python3 ./install.sh   uses that python to make the venv

set -eu
if (set -o pipefail) 2>/dev/null; then set -o pipefail; fi

ROOT="$(cd "$(dirname "$0")" && pwd -P)"
SKILL_NAME=game-composer
SKILL_SRC="$ROOT/skill/$SKILL_NAME"
MARK_FILE=.music-toolkit-install
CONFIG_DIR="$HOME/.config/music-toolkit"
CONFIG_FILE="$CONFIG_DIR/root"
VENV_DIR="$ROOT/.venv"
PY="${PYTHON:-python3}"

want_claude=0 want_agents=0 copy=0 force=0 venv=1 dry=0 uninstall=0
missing=""      # what the toolkit still needs, for the summary
refused=0       # a skill target was left alone

usage() {
    sed -n '2,/^$/p' "$0" | sed -e 's/^# \{0,1\}//' -e '/^set -eu$/d'
}

while [ $# -gt 0 ]; do
    case "$1" in
        --claude) want_claude=1 ;;
        --antigravity) want_agents=1 ;;
        --copy) copy=1 ;;
        --force) force=1 ;;
        --no-venv) venv=0 ;;
        --dry-run) dry=1 ;;
        --uninstall) uninstall=1 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "install.sh: unknown option $1 (see ./install.sh --help)" >&2; exit 2 ;;
    esac
    shift
done
if [ "$want_claude" = 0 ] && [ "$want_agents" = 0 ]; then
    want_claude=1
    want_agents=1
fi

say() { printf '%s\n' "$*"; }

# Run a command, or only print it with --dry-run.
run() {
    if [ "$dry" = 1 ]; then
        say "  [dry-run] $*"
    else
        "$@"
    fi
}

# Run a shell function, or with --dry-run print what it would do ($1: what it does, the rest: the command).
run_as() {
    local what="$1"
    shift
    if [ "$dry" = 1 ]; then
        say "  [dry-run] $what"
    else
        "$@"
    fi
}

# The package manager on this machine: apt, dnf, pacman, brew or none.
package_manager() {
    if command -v apt-get >/dev/null 2>&1; then echo apt
    elif command -v dnf >/dev/null 2>&1; then echo dnf
    elif command -v pacman >/dev/null 2>&1; then echo pacman
    elif command -v brew >/dev/null 2>&1; then echo brew
    else echo none
    fi
}

# Print the install command for the missing pieces ($@: python fluidsynth ffmpeg soundfont venv).
install_hint() {
    local pm pkgs="" item
    pm="$(package_manager)"
    for item in "$@"; do
        case "$pm:$item" in
            apt:python) pkgs="$pkgs python3 python3-venv" ;;
            apt:venv) pkgs="$pkgs python3-venv" ;;
            apt:fluidsynth) pkgs="$pkgs fluidsynth" ;;
            apt:ffmpeg) pkgs="$pkgs ffmpeg" ;;
            apt:soundfont) pkgs="$pkgs fluid-soundfont-gm" ;;
            dnf:python) pkgs="$pkgs python3" ;;
            dnf:fluidsynth) pkgs="$pkgs fluidsynth" ;;
            dnf:ffmpeg) pkgs="$pkgs ffmpeg-free" ;;
            dnf:soundfont) pkgs="$pkgs fluid-soundfont-gm" ;;
            pacman:python) pkgs="$pkgs python" ;;
            pacman:fluidsynth) pkgs="$pkgs fluidsynth" ;;
            pacman:ffmpeg) pkgs="$pkgs ffmpeg" ;;
            pacman:soundfont) pkgs="$pkgs soundfont-fluid" ;;
            brew:python) pkgs="$pkgs python" ;;
            brew:fluidsynth) pkgs="$pkgs fluid-synth" ;;
            brew:ffmpeg) pkgs="$pkgs ffmpeg" ;;
        esac
    done
    case "$pm" in
        apt) [ -n "$pkgs" ] && say "  install with:  sudo apt install$pkgs" ;;
        dnf) [ -n "$pkgs" ] && say "  install with:  sudo dnf install$pkgs   (ffmpeg-free, or ffmpeg from RPM Fusion)" ;;
        pacman) [ -n "$pkgs" ] && say "  install with:  sudo pacman -S$pkgs" ;;
        brew) [ -n "$pkgs" ] && say "  install with:  brew install$pkgs" ;;
        none) say "  install them with your system's package manager (Python 3.9+, FluidSynth, ffmpeg)" ;;
    esac
    return 0
}

soundfont_hint() {
    say "  No General MIDI SoundFont found. Either:"
    case "$(package_manager)" in
        apt) say "    sudo apt install fluid-soundfont-gm      (FluidR3_GM, MIT licence)" ;;
        dnf) say "    sudo dnf install fluid-soundfont-gm      (FluidR3_GM, MIT licence)" ;;
        pacman) say "    sudo pacman -S soundfont-fluid           (FluidR3_GM, MIT licence)" ;;
    esac
    say "    or download GeneralUser GS from its author's site (https://schristiancollins.com/generaluser.php)"
    say "    and put the .sf2 in $ROOT/soundfonts/"
    say "    or set MUSIC_TOOLKIT_SF2 to any General MIDI .sf2 file."
}

is_our_link() {
    [ -L "$1" ] && [ "$(readlink "$1")" = "$SKILL_SRC" ]
}

is_our_copy() {
    [ -d "$1" ] && [ ! -L "$1" ] && [ -f "$1/$MARK_FILE" ] && [ "$(cat "$1/$MARK_FILE")" = "$ROOT" ]
}

write_mark() {
    printf '%s\n' "$ROOT" > "$1/$MARK_FILE"
}

write_config() {
    mkdir -p "$CONFIG_DIR"
    printf '%s\n' "$ROOT" > "$CONFIG_FILE"
}

# Install the skill at target $1 (label $2).
install_skill() {
    local t="$1" label="$2" bak
    if [ "$copy" = 0 ] && is_our_link "$t"; then
        say "skill ($label): $t already links to this toolkit"
        return 0
    fi
    if [ -e "$t" ] || [ -L "$t" ]; then
        if is_our_link "$t" || is_our_copy "$t"; then
            say "skill ($label): replacing this toolkit's earlier install at $t"
            run rm -rf "${t:?}"
        elif [ "$force" = 1 ]; then
            bak="$t.bak-$(date +%Y%m%d-%H%M%S)"
            say "skill ($label): moving the existing $t aside to $bak (--force)"
            run mv "$t" "$bak"
        else
            say "skill ($label): $t already exists and is not this toolkit's; left alone (--force moves it aside" \
                "to $t.bak-<date>-<time> first)" >&2
            refused=1
            return 0
        fi
    fi
    run mkdir -p "$(dirname "$t")"
    if [ "$copy" = 1 ]; then
        run cp -R "$SKILL_SRC" "$t"
        run_as "write $ROOT into $t/$MARK_FILE" write_mark "$t"
        say "skill ($label): copied to $t"
    else
        run ln -s "$SKILL_SRC" "$t"
        say "skill ($label): $t -> $SKILL_SRC"
    fi
}

# Remove this toolkit's skill install at target $1 (label $2).
uninstall_skill() {
    local t="$1" label="$2"
    if is_our_link "$t" || is_our_copy "$t"; then
        run rm -rf "${t:?}"
        if [ "$dry" = 1 ]; then say "skill ($label): would remove $t"; else say "skill ($label): removed $t"; fi
    elif [ -e "$t" ] || [ -L "$t" ]; then
        say "skill ($label): $t is not this toolkit's; left alone"
    else
        say "skill ($label): nothing at $t"
    fi
}

if [ "$dry" = 1 ]; then
    say "dry run: nothing will be changed"
fi
say "toolkit: $ROOT"
say "home:    $HOME"

if [ ! -f "$SKILL_SRC/SKILL.md" ]; then
    say "install.sh: $SKILL_SRC/SKILL.md is missing; run install.sh from a complete copy of the toolkit" >&2
    exit 1
fi

# --uninstall: only our links, copies and config file.
if [ "$uninstall" = 1 ]; then
    if [ "$want_claude" = 1 ]; then uninstall_skill "$HOME/.claude/skills/$SKILL_NAME" "Claude Code"; fi
    if [ "$want_agents" = 1 ]; then uninstall_skill "$HOME/.agents/skills/$SKILL_NAME" "Antigravity"; fi
    still=""
    for t in "$HOME/.claude/skills/$SKILL_NAME" "$HOME/.agents/skills/$SKILL_NAME"; do
        if [ "$dry" = 0 ] && { is_our_link "$t" || is_our_copy "$t"; }; then still="$t"; fi
    done
    if [ -n "$still" ]; then
        say "config: kept $CONFIG_FILE ($still still uses this toolkit)"
    elif [ -f "$CONFIG_FILE" ] && [ "$(cat "$CONFIG_FILE")" = "$ROOT" ]; then
        run rm -f "$CONFIG_FILE"
        if [ "$dry" = 0 ]; then rmdir "$CONFIG_DIR" 2>/dev/null || true; fi
        if [ "$dry" = 1 ]; then say "config: would remove $CONFIG_FILE"; else say "config: removed $CONFIG_FILE"; fi
    elif [ -f "$CONFIG_FILE" ]; then
        say "config: $CONFIG_FILE names another toolkit; left alone"
    else
        say "config: nothing at $CONFIG_FILE"
    fi
    say "The toolkit folder and its .venv are left as they are; delete the folder to remove them."
    exit 0
fi

# 1. Python, FluidSynth, ffmpeg.
say ""
say "== checking what the tools need"
py_ok=0
if command -v "$PY" >/dev/null 2>&1 && "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'; then
    py_ok=1
    say "python:     $(command -v "$PY") ($("$PY" -c 'import platform; print(platform.python_version())'))"
else
    say "python:     MISSING ($PY 3.9 or newer)"
    missing="$missing python"
fi
for tool in fluidsynth ffmpeg ffprobe; do
    if command -v "$tool" >/dev/null 2>&1; then
        say "$(printf '%-11s %s' "$tool:" "$(command -v "$tool")")"
    else
        say "$(printf '%-11s %s' "$tool:" MISSING)"
        case "$tool" in
            ffprobe) case "$missing" in *ffmpeg*) ;; *) missing="$missing ffmpeg" ;; esac ;;
            *) missing="$missing $tool" ;;
        esac
    fi
done
if [ -n "$missing" ]; then
    # shellcheck disable=SC2086
    install_hint $missing
fi

# 2. The SoundFont, found by the same rules as tools/paths.py.
sf2=""
if [ "$py_ok" = 1 ]; then
    if sf2="$("$PY" "$ROOT/tools/paths.py" --soundfont 2>/dev/null)"; then
        say "soundfont:  $sf2"
    else
        sf2=""
        say "soundfont:  MISSING"
        soundfont_hint
        missing="$missing soundfont"
    fi
else
    say "soundfont:  not checked (needs python)"
fi

# 3. The venv.
say ""
if [ "$venv" = 1 ] && [ "$py_ok" = 1 ]; then
    say "== python packages in $VENV_DIR"
    if [ -x "$VENV_DIR/bin/python" ]; then
        say "venv: $VENV_DIR already there, reusing it"
    elif ! run "$PY" -m venv "$VENV_DIR"; then
        say "install.sh: could not make the venv with $PY -m venv" >&2
        install_hint venv
        exit 1
    fi
    run "$VENV_DIR/bin/python" -m pip install --disable-pip-version-check -r "$ROOT/requirements.txt"
    run "$VENV_DIR/bin/python" -c 'import numpy, scipy, soundfile; print("venv: numpy", numpy.__version__, "scipy", scipy.__version__, "soundfile", soundfile.__version__)'
elif [ "$venv" = 0 ]; then
    say "== python packages: --no-venv, using $PY"
    if [ "$py_ok" = 1 ] && "$PY" -c 'import numpy, scipy, soundfile' 2>/dev/null; then
        say "packages: numpy, scipy and soundfile import fine"
    else
        say "packages: $PY lacks numpy, scipy or soundfile; install requirements.txt into it:"
        say "  $PY -m pip install -r $ROOT/requirements.txt"
        missing="$missing python-packages"
    fi
fi

# 4. Where the toolkit is.
say ""
say "== config"
if [ -f "$CONFIG_FILE" ] && [ "$(cat "$CONFIG_FILE")" = "$ROOT" ]; then
    say "config: $CONFIG_FILE already names this toolkit"
else
    if [ -f "$CONFIG_FILE" ]; then
        say "config: $CONFIG_FILE named $(cat "$CONFIG_FILE"); now this toolkit"
    fi
    run_as "write $ROOT into $CONFIG_FILE" write_config
    say "config: $CONFIG_FILE -> $ROOT"
fi

# 5. The skill.
say ""
say "== skill"
if [ "$want_claude" = 1 ]; then install_skill "$HOME/.claude/skills/$SKILL_NAME" "Claude Code"; fi
if [ "$want_agents" = 1 ]; then install_skill "$HOME/.agents/skills/$SKILL_NAME" "Antigravity"; fi

say ""
if [ -n "$missing" ] || [ "$refused" = 1 ]; then
    [ -n "$missing" ] && say "NOT READY: still missing:$missing (see the hints above), then run ./install.sh again."
    [ "$refused" = 1 ] && say "NOT READY: a skill folder was left alone (see above)."
    exit 1
fi
if [ "$dry" = 1 ]; then
    say "dry run done: nothing was changed."
else
    say "Ready. Check it with:  ./scripts/smoke_test.sh"
fi
