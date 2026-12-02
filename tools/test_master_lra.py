#!/usr/bin/env python3
# Tests for tools/master_lra.py, the raised-LRA wrapper around render.py.
#
# What it does: checks the --lra range and the int/float form it passes on, the default render path (render.py next
# to master_lra.py) and a bad --render path, the render JSON path worked out from --out, that the JSON is stamped only
# when render.py wrote it during the run, and a whole run through a stand-in render.py in a temp folder (it records
# the TARGET_LRA and argv it was given, writes a JSON and exits 2): the target is set, every other argument passes
# through, the JSON gets lra_target and wrapper, and the exit status is render.py's. No audio tools are needed.
#
# How to run (from the toolkit root): python3 -m unittest discover -s tools -p test_master_lra.py

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import master_lra  # noqa: E402

FAKE_RENDER = '''
import json, os, sys
TARGET_LRA = 20


def main():
    out = sys.argv[sys.argv.index('--out') + 1]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seen.json'), 'w') as f:
        json.dump({'lra': TARGET_LRA, 'argv': sys.argv[1:]}, f)
    with open(out + '_render.json', 'w') as f:
        json.dump({'params': {'gain': 0.4}}, f)
    raise SystemExit(2)
'''


class MasterLraTests(unittest.TestCase):
    """The wrapper's argument handling, JSON stamping and a run through a stand-in render.py."""

    def setUp(self):
        """A temp folder with a stand-in render.py."""
        self.tmp = tempfile.mkdtemp(prefix='master_lra_test_')
        self.fake = os.path.join(self.tmp, 'render.py')
        with open(self.fake, 'w') as f:
            f.write(FAKE_RENDER)
        self.saved = (list(sys.argv), list(sys.path), sys.modules.get('render'))

    def tearDown(self):
        """Put sys.argv, sys.path and sys.modules['render'] back and remove the temp folder."""
        sys.argv[:], sys.path[:] = self.saved[0], self.saved[1]
        if self.saved[2] is None:
            sys.modules.pop('render', None)
        else:
            sys.modules['render'] = self.saved[2]
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_default_render_is_the_sibling(self):
        """Without --render the wrapper uses render.py in its own folder."""
        self.assertEqual(master_lra.DEFAULT_RENDER, os.path.join(TOOLS, 'render.py'))
        lra, path, rest = master_lra.split_args(['song.mid', '--out', 'o/x'])
        self.assertEqual((lra, path, rest), (20, os.path.join(TOOLS, 'render.py'), ['song.mid', '--out', 'o/x']))

    def test_lra_range_and_form(self):
        """A whole --lra goes on as an int, a fraction as a float; outside 1..50 or a missing --render stops."""
        self.assertEqual(master_lra.split_args(['--lra', '30', '--render', self.fake])[0], 30)
        self.assertIsInstance(master_lra.split_args(['--lra', '30', '--render', self.fake])[0], int)
        self.assertEqual(master_lra.split_args(['--lra', '24.5', '--render', self.fake])[0], 24.5)
        for bad in (['--lra', '0.5'], ['--lra', '60'], ['--render', os.path.join(self.tmp, 'none.py')]):
            with self.assertRaises(SystemExit):
                master_lra.split_args(bad + (['--render', self.fake] if '--render' not in bad else []))

    def test_render_json_path(self):
        """OUTDIR/basename_render.json from --out, None without it."""
        self.assertEqual(master_lra.render_json_path(['m.mid', '--out', os.path.join(self.tmp, 'cue')]),
                         os.path.join(self.tmp, 'cue_render.json'))
        self.assertIsNone(master_lra.render_json_path(['m.mid']))

    def test_stamp_only_a_fresh_json(self):
        """A JSON older than the run is left alone; a fresh one gets lra_target and wrapper."""
        path = os.path.join(self.tmp, 'x_render.json')
        with open(path, 'w') as f:
            json.dump({'params': {}}, f)
        with contextlib.redirect_stdout(io.StringIO()):
            master_lra.stamp_json(path, 30, time.time() + 60)
            with open(path) as f:
                self.assertEqual(json.load(f), {'params': {}})
            master_lra.stamp_json(path, 30, time.time() - 60)
        with open(path) as f:
            self.assertEqual(json.load(f)['params'], {'lra_target': 30, 'wrapper': 'tools/master_lra.py'})

    def test_run_through_a_stand_in_render(self):
        """The stand-in sees the raised target and the passed-through args; its JSON is stamped; status 2 comes back."""
        out = os.path.join(self.tmp, 'cue')
        with contextlib.redirect_stdout(io.StringIO()):
            status = master_lra.main(['--lra', '32', '--render', self.fake, 'song.mid', '--out', out, '--gain', '0.4'])
        self.assertEqual(status, 2)
        with open(os.path.join(self.tmp, 'seen.json')) as f:
            seen = json.load(f)
        self.assertEqual(seen, {'lra': 32, 'argv': ['song.mid', '--out', out, '--gain', '0.4']})
        with open(out + '_render.json') as f:
            self.assertEqual(json.load(f)['params'], {'gain': 0.4, 'lra_target': 32, 'wrapper': 'tools/master_lra.py'})


if __name__ == '__main__':
    unittest.main()
