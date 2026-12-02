#!/usr/bin/env python3
# Tests for tools/paths.py, the one place the tools ask where things are.
#
# What it does: checks the SoundFont lookup order with fake folders (MUSIC_TOOLKIT_SF2 first; FluidR3_GM, then
# GeneralUser GS, then default-GM.sf2 in the system folders; then the toolkit's soundfonts/ folder, any .sf2 last;
# None and a plain message when there is nothing), $HOMEBREW_PREFIX, the work folder, the venv python lookup, and
# same_python() for a venv whose python is a link to the running interpreter (it must not count as the same, or a
# script would never re-run itself under the venv). Only temp folders are used.
#
# How to run (from the toolkit root): python3 -m unittest tools/test_paths.py -v   (or python3 -m pytest tools)

import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import paths  # noqa: E402

ENV_KEYS = ('MUSIC_TOOLKIT_SF2', 'HOMEBREW_PREFIX', 'MUSIC_TOOLKIT_WORK', 'MUSIC_TOOLKIT_PYTHON',
            'MUSIC_TOOLKIT_EAR_PYTHON', 'EAR_PY', 'EAR_MODELS')


def touch(*parts):
    """Make an empty file (and its folders). Returns its path."""
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').close()
    return p


class PathsTestCase(unittest.TestCase):
    """A temp folder with two fake system SoundFont folders and a fake toolkit soundfonts/ folder, and an
    environment without the toolkit's variables."""

    def setUp(self):
        """Temp folders; paths.SF2_DIRS and paths.SF2_LOCAL point into them."""
        self.tmp = tempfile.mkdtemp(prefix='paths_test_')
        self.sys1 = os.path.join(self.tmp, 'usr-share-sounds-sf2')
        self.sys2 = os.path.join(self.tmp, 'usr-share-soundfonts')
        self.local = os.path.join(self.tmp, 'root', 'soundfonts')
        env = {k: v for k, v in os.environ.items() if k not in ENV_KEYS}
        self.patches = [mock.patch.object(paths, 'SF2_DIRS', (self.sys1, self.sys2)),
                        mock.patch.object(paths, 'SF2_LOCAL', self.local),
                        mock.patch.dict(os.environ, env, clear=True)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        """Undo the patches and remove the temp folder."""
        for p in reversed(self.patches):
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)


class SoundFontTests(PathsTestCase):
    """The lookup order of soundfont()."""

    def test_nothing_found(self):
        """No SoundFont anywhere: None, and soundfont_or_exit() stops with the install hints."""
        self.assertIsNone(paths.soundfont())
        with self.assertRaises(SystemExit) as cm:
            paths.soundfont_or_exit()
        self.assertIn('fluid-soundfont-gm', str(cm.exception))
        self.assertIn('MUSIC_TOOLKIT_SF2', str(cm.exception))

    def test_env_first(self):
        """MUSIC_TOOLKIT_SF2 wins over everything, even a FluidR3_GM in a system folder."""
        touch(self.sys1, 'FluidR3_GM.sf2')
        mine = touch(self.tmp, 'mine', 'Custom.sf2')
        os.environ['MUSIC_TOOLKIT_SF2'] = mine
        self.assertEqual(paths.soundfont(), mine)

    def test_name_order_across_folders(self):
        """FluidR3_GM in the second folder beats GeneralUser GS in the first; GeneralUser beats default-GM."""
        touch(self.sys1, 'GeneralUser GS v1.471.sf2')
        touch(self.sys1, 'default-GM.sf2')
        fluid = touch(self.sys2, 'FluidR3_GM.sf2')
        self.assertEqual(paths.soundfont(), fluid)
        os.remove(fluid)
        self.assertEqual(paths.soundfont(), os.path.join(self.sys1, 'GeneralUser GS v1.471.sf2'))

    def test_generaluser_any_case(self):
        """GeneralUser GS is found whatever the case and spelling of the rest of its name."""
        gu = touch(self.sys2, 'generaluser-gs.SF2')
        self.assertEqual(paths.soundfont(), gu)

    def test_system_before_local(self):
        """A system default-GM.sf2 beats a FluidR3_GM in the toolkit's soundfonts/ folder."""
        system = touch(self.sys2, 'default-GM.sf2')
        touch(self.local, 'FluidR3_GM.sf2')
        self.assertEqual(paths.soundfont(), system)

    def test_local_folder(self):
        """With nothing in the system folders, soundfonts/ is used: preferred names first, then any .sf2."""
        other = touch(self.local, 'Another Bank.sf2')
        self.assertEqual(paths.soundfont(), other)
        gu = touch(self.local, 'GeneralUser-GS.sf2')
        self.assertEqual(paths.soundfont(), gu)
        self.assertEqual(paths.soundfont_or_exit(), gu)

    def test_homebrew_prefix(self):
        """$HOMEBREW_PREFIX/share/soundfonts is searched before the fixed folders."""
        brew = os.path.join(self.tmp, 'brew')
        sf = touch(brew, 'share', 'soundfonts', 'FluidR3_GM.sf2')
        touch(self.sys1, 'FluidR3_GM.sf2')
        os.environ['HOMEBREW_PREFIX'] = brew
        self.assertEqual(paths.sf2_dirs()[0], os.path.join(brew, 'share', 'soundfonts'))
        self.assertEqual(paths.soundfont(), sf)

    def test_missing_given_file(self):
        """A --sf2 (or MUSIC_TOOLKIT_SF2) that is not a file stops with its name."""
        with self.assertRaises(SystemExit) as cm:
            paths.soundfont_or_exit(os.path.join(self.tmp, 'nope.sf2'))
        self.assertIn('nope.sf2', str(cm.exception))


class FolderAndPythonTests(PathsTestCase):
    """work_dir(), python() and same_python()."""

    def test_work_dir(self):
        """MUSIC_TOOLKIT_WORK is used and made; sub-folders join inside it."""
        base = os.path.join(self.tmp, 'work')
        os.environ['MUSIC_TOOLKIT_WORK'] = base
        self.assertEqual(paths.work_dir('ear', create=False), os.path.join(base, 'ear'))
        self.assertFalse(os.path.exists(base))
        self.assertTrue(os.path.isdir(paths.work_dir('x')))

    def test_python_env_and_default(self):
        """MUSIC_TOOLKIT_PYTHON names the core python; EAR_PY works for the ear stack; unknown stacks raise."""
        os.environ['MUSIC_TOOLKIT_PYTHON'] = '/somewhere/python'
        os.environ['EAR_PY'] = '/elsewhere/python'
        self.assertEqual(paths.python('core'), '/somewhere/python')
        self.assertEqual(paths.python('ear'), '/elsewhere/python')
        with self.assertRaises(ValueError):
            paths.python('nam')

    @unittest.skipIf(os.name == 'nt', 'symlinks')
    def test_linked_venv_python_is_not_the_same(self):
        """A venv whose bin/python links to this very interpreter is not 'the same python' unless this run is in
        that venv; the interpreter itself is."""
        venv = os.path.join(self.tmp, 'venv')
        os.makedirs(os.path.join(venv, 'bin'))
        touch(venv, 'pyvenv.cfg')
        link = os.path.join(venv, 'bin', 'python')
        try:
            os.symlink(sys.executable, link)
        except OSError:
            self.skipTest('this filesystem has no symlinks')
        self.assertFalse(paths.same_python(link))
        if sys.prefix == sys.base_prefix:
            self.assertTrue(paths.same_python(sys.executable))


if __name__ == '__main__':
    unittest.main()
