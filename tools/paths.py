#!/usr/bin/env python3
# Where things are: the one place every tool asks for the toolkit root, the Python venvs, the General MIDI
# SoundFont, the work folder and the (optional) ear models. No other tool holds a machine path.
#
# What it does (each lookup reads its environment variable first, then the default):
#   root()            the toolkit root: the folder that holds tools/render.py (found from this file's location)
#   python(stack)     the venv python for a stack: 'core' (numpy, scipy, soundfile) or 'ear' (the optional
#                     listening models). Env MUSIC_TOOLKIT_PYTHON, MUSIC_TOOLKIT_EAR_PYTHON (EAR_PY also works).
#                     Default ROOT/.venv for both; ROOT/.venv-ear wins for the ear stack when it exists.
#   use_venv(stack, needs)  re-runs the running script under python(stack) when this interpreter lacks a module in
#                     needs and that venv exists (so `python3 tools/render.py` works after install.sh)
#   soundfont()       the General MIDI SoundFont, in this order:
#                       1. MUSIC_TOOLKIT_SF2 (a file path)
#                       2. FluidR3_GM.sf2, then GeneralUser GS (any GeneralUser*.sf2), then default-GM.sf2, in the
#                          usual Linux and macOS folders (SF2_DIRS below, plus $HOMEBREW_PREFIX/share/soundfonts)
#                       3. ROOT/soundfonts/ (git-ignored): the same names first, then any other *.sf2
#                     None when nothing is found; soundfont_or_exit() stops with a message that says how to get one.
#   work_dir(*sub)    MUSIC_TOOLKIT_WORK, else <OS temp>/music-toolkit (made on first use)
#   ear_models_dir()  EAR_MODELS, else ROOT/models;  llama_server(): EAR_LLAMA_SERVER, else llama-server on PATH
# Every lookup except soundfont() returns a path even when nothing is installed there yet, so messages can name it.
#
# How to run: imported by the other tools (import paths). `python3 tools/paths.py` prints what it resolves and
# whether each one exists (a quick setup check; exit 1 when a needed one is MISSING); `--soundfont` prints only
# the SoundFont path (exit 1 when none); `--root` prints only the toolkit root.

import argparse
import fnmatch
import importlib.util
import os
import shutil
import sys
import tempfile

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS_DIR)
SF2_NAMES = ('FluidR3_GM.sf2', 'GeneralUser*.sf2', 'default-GM.sf2')   # in order of preference, case ignored
SF2_DIRS = ('/usr/share/sounds/sf2',               # Debian, Ubuntu, WSL (apt install fluid-soundfont-gm)
            '/usr/share/soundfonts',               # Fedora, Arch (fluid-soundfont-gm, soundfont-fluid)
            '/usr/local/share/soundfonts',         # hand installs; Homebrew on Intel Macs
            '/usr/local/share/sounds/sf2',
            '/opt/homebrew/share/soundfonts',      # Homebrew on Apple silicon
            '~/.local/share/soundfonts',
            '~/.local/share/sounds/sf2',
            '~/Library/Audio/Sounds/Banks')        # macOS user sound banks
SF2_LOCAL = os.path.join(ROOT, 'soundfonts')
SF2_HELP = ('no General MIDI SoundFont found. Install one (Debian/Ubuntu: sudo apt install fluid-soundfont-gm; '
            'Fedora: sudo dnf install fluid-soundfont-gm; Arch: sudo pacman -S soundfont-fluid), or download '
            'GeneralUser GS from its official site and put the .sf2 in ' + SF2_LOCAL + ', or set MUSIC_TOOLKIT_SF2 '
            'to a .sf2 file.')
STACK_ENV = {'core': ('MUSIC_TOOLKIT_PYTHON',), 'ear': ('MUSIC_TOOLKIT_EAR_PYTHON', 'EAR_PY')}
STACK_VENV = {'core': ('.venv',), 'ear': ('.venv-ear', '.venv')}
REEXEC_FLAG = 'MUSIC_TOOLKIT_REEXEC'               # set while a script re-runs itself, so it never loops


def _env_path(*names):
    """The first of the environment variables that is set, with ~ and $VARS expanded, else None."""
    for n in names:
        v = os.environ.get(n)
        if v:
            return os.path.expandvars(os.path.expanduser(v))
    return None


def root():
    """The toolkit root: the folder that holds tools/render.py."""
    return ROOT


def tools_dir():
    """The tools folder (this file's folder)."""
    return TOOLS_DIR


def _venv_python(venv):
    """The python of a venv folder (bin/python, or Scripts/python.exe for a native Windows venv)."""
    for rel in (('bin', 'python'), ('Scripts', 'python.exe')):
        p = os.path.join(venv, *rel)
        if os.path.isfile(p):
            return p
    return os.path.join(venv, 'bin', 'python')


def python(stack='core'):
    """The python of the venv for stack 'core' or 'ear' (see the header). When none is installed yet it returns
    ROOT/.venv/bin/python, so a message can name it."""
    if stack not in STACK_ENV:
        raise ValueError(f'unknown python stack {stack!r} (core or ear)')
    env = _env_path(*STACK_ENV[stack])
    if env:
        return env
    for name in STACK_VENV[stack]:
        p = _venv_python(os.path.join(ROOT, name))
        if os.path.isfile(p):
            return p
    return _venv_python(os.path.join(ROOT, '.venv'))


def has_modules(*names):
    """True when the running python can import every named top-level module."""
    for n in names:
        try:
            if importlib.util.find_spec(n) is None:
                return False
        except (ImportError, ValueError):
            return False
    return True


def same_python(path):
    """True when path is the running interpreter. A venv's python is often a link to the system one, so for a python
    inside a venv (its folder holds pyvenv.cfg) the venv decides: the same only when this run is in that venv."""
    venv = os.path.dirname(os.path.dirname(os.path.abspath(path)))
    if os.path.isfile(os.path.join(venv, 'pyvenv.cfg')):
        return os.path.realpath(sys.prefix) == os.path.realpath(venv)
    try:
        return os.path.samefile(path, sys.executable) and sys.prefix == sys.base_prefix
    except OSError:
        return False


def use_venv(stack='core', needs=('numpy', 'scipy')):
    """Re-run the running script under python(stack) when this interpreter cannot import one of needs and that
    venv's python exists. Does nothing when the modules are here, when there is no such venv, when it is this very
    interpreter, when the script is not a .py file (python -c, -m unittest) or when this run already is a re-run."""
    if has_modules(*needs) or os.environ.get(REEXEC_FLAG):
        return
    py = python(stack)
    script = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0] else ''
    if not os.path.isfile(py) or same_python(py) or not script.endswith('.py') or not os.path.isfile(script):
        return
    os.environ[REEXEC_FLAG] = '1'
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(py, [py, script] + sys.argv[1:])


def sf2_dirs():
    """The system folders searched for a SoundFont, in order (~ expanded; $HOMEBREW_PREFIX/share/soundfonts first
    when that variable is set)."""
    dirs = list(SF2_DIRS)
    brew = os.environ.get('HOMEBREW_PREFIX')
    if brew:
        dirs.insert(0, os.path.join(brew, 'share', 'soundfonts'))
    out = []
    for d in dirs:
        d = os.path.expanduser(d)
        if d not in out:
            out.append(d)
    return out


def _match(folder, pattern):
    """Files in folder whose name matches pattern (case ignored), sorted; [] when the folder is missing."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    return [os.path.join(folder, n) for n in names
            if fnmatch.fnmatch(n.lower(), pattern.lower()) and os.path.isfile(os.path.join(folder, n))]


def soundfont():
    """The General MIDI SoundFont (see the header for the order), or None when none is found."""
    env = _env_path('MUSIC_TOOLKIT_SF2')
    if env:
        return os.path.abspath(env)
    for pattern in SF2_NAMES:
        for d in sf2_dirs():
            found = _match(d, pattern)
            if found:
                return found[0]
    for pattern in SF2_NAMES + ('*.sf2',):
        found = _match(SF2_LOCAL, pattern)
        if found:
            return found[0]
    return None


def soundfont_or_exit(path=None):
    """path (or soundfont()) when it is a file; otherwise stop with a message that says how to get one."""
    path = path or soundfont()
    if path and os.path.isfile(path):
        return path
    if path:
        raise SystemExit(f'SoundFont not found: {path}')
    raise SystemExit(SF2_HELP)


def work_dir(*sub, create=True):
    """The folder for big temporary files: MUSIC_TOOLKIT_WORK, else <OS temp>/music-toolkit; sub joins inside it.
    Made when create is true."""
    base = _env_path('MUSIC_TOOLKIT_WORK') or os.path.join(tempfile.gettempdir(), 'music-toolkit')
    p = os.path.abspath(os.path.join(base, *sub))
    if create:
        os.makedirs(p, exist_ok=True)
    return p


def ear_models_dir():
    """The optional ear models (CLAP, AST, the critic's GGUF files): EAR_MODELS, else ROOT/models."""
    return os.path.abspath(_env_path('EAR_MODELS') or os.path.join(ROOT, 'models'))


def llama_server():
    """A llama-server binary for the optional ear critic: EAR_LLAMA_SERVER, else on PATH (None when none)."""
    return _env_path('EAR_LLAMA_SERVER') or shutil.which('llama-server')


def summary():
    """Everything paths.py resolves, as [(name, path or None, needed)] (for the setup check). needed is False for
    the venv pythons (the running python works too when it has the packages), the work folder (made on first use)
    and the optional ear parts."""
    return [('root', root(), True), ('soundfont', soundfont(), True),
            ('fluidsynth', shutil.which('fluidsynth'), True), ('ffmpeg', shutil.which('ffmpeg'), True),
            ('ffprobe', shutil.which('ffprobe'), True), ('python (core venv)', python('core'), False),
            ('python (ear venv)', python('ear'), False), ('work', work_dir(create=False), False),
            ('ear models (optional)', ear_models_dir(), False), ('llama-server (optional)', llama_server(), False)]


def main():
    """Print every resolved location and whether it exists (or only the SoundFont, or only the root)."""
    ap = argparse.ArgumentParser(description='Print where the toolkit finds things.')
    ap.add_argument('--soundfont', action='store_true', help='print only the SoundFont path (exit 1 when none)')
    ap.add_argument('--root', action='store_true', help='print only the toolkit root')
    args = ap.parse_args()
    if args.root:
        print(root())
        return
    if args.soundfont:
        sf = soundfont()
        if not sf or not os.path.isfile(sf):
            print(SF2_HELP if not sf else f'SoundFont not found: {sf}', file=sys.stderr)
            raise SystemExit(1)
        print(sf)
        return
    missing = 0
    for name, p, needed in summary():
        if p and os.path.exists(p):
            mark = 'ok'
        else:
            mark = 'MISSING' if needed else 'not there yet'
            missing += needed
        print(f'{name:24s} {p or "(none found)"}  {mark}')
    if soundfont() is None:
        print('\n' + SF2_HELP)
    if missing:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
