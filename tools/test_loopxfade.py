#!/usr/bin/env python3
# Tests for tools/loopxfade.py, the seamless-loop crossfade and seam check.
#
# What it does: builds synthetic signals and checks the loop they make. A sine that runs on past the loop end
# (the main method: the wrap continues the rendered audio, the head is plain loop again after the crossfade, and
# alike sides keep their level only with the correlation scaling); unrelated noise (plain equal power keeps the
# RMS); a render with too little tail (the overlap fallback, X s shorter); a level jump at the wrap (FAIL, and exit
# 1 with --strict); loop points read from the markers of a MIDI built with tools/midifile.py through a tempo change;
# and a whole CLI run on a 24-bit stereo WAV (rate, channels and format kept, 20 s seam-check clip, JSON report).
#
# How to run (from the toolkit root): python3 -m unittest tools/test_loopxfade.py -v   (or python3 -m pytest tools)

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import loopxfade as lx  # noqa: E402
import midifile  # noqa: E402

RATE = 48000


def sine(seconds, freq=440.0, amp=0.5, channels=2):
    """A stereo sine of whole samples (the same in every channel)."""
    t = np.arange(int(round(seconds * RATE))) / RATE
    x = amp * np.sin(2 * np.pi * freq * t)
    return np.repeat(x[:, None], channels, axis=1)


def noise(seconds, amp=0.2, seed=1):
    """Stereo white noise, the same every run."""
    rng = np.random.default_rng(seed)
    return amp * rng.standard_normal((int(round(seconds * RATE)), 2))


class MainMethodTests(unittest.TestCase):
    """Enough audio after the loop end: the rendered tail is crossfaded into the head."""

    def test_sine_wrap_continues_the_render(self):
        """The loop's first sample is the sample after the loop end, the head is plain loop after X s, and a sine
        whose loop holds whole periods (alike sides, r = 1) comes out unchanged."""
        audio = sine(20)
        loop, info = lx.make_loop(audio, RATE, 2.0, 12.0, 3.5)
        s0, s1, x = 2 * RATE, 12 * RATE, int(3.5 * RATE)
        self.assertEqual(info['method'], 'tail')
        self.assertEqual(info['loop_samples'], s1 - s0)
        self.assertEqual(info['shortened_s'], 0.0)
        np.testing.assert_allclose(loop[0], audio[s1], atol=1e-12)
        np.testing.assert_allclose(loop[x:], audio[s0 + x:s1], atol=0)
        self.assertAlmostEqual(info['correlation'], 1.0, places=6)
        np.testing.assert_allclose(loop, audio[s0:s1], atol=1e-9)
        check = lx.seam_check(loop, RATE)
        self.assertEqual(check['verdict'], 'PASS', check)
        self.assertLess(abs(check['rms_delta_db']), 0.01)

    def test_alike_sides_swell_without_compensation(self):
        """Plain sin + cos on alike sides swells the first 2 s by about 2.3 dB, so the seam check fails."""
        audio = sine(20)
        loop, info = lx.make_loop(audio, RATE, 2.0, 12.0, 3.5, compensate=False)
        self.assertEqual(info['correlation'], 0.0)
        check = lx.seam_check(loop, RATE)
        self.assertGreater(check['rms_delta_db'], 2.0)
        self.assertEqual(check['verdict'], 'FAIL')

    def test_fade_curves(self):
        """r = 0: plain sin/cos (powers add to 1); r = 1: the gains add to 1; both start at (0, 1)."""
        g_in, g_out = lx.fade_curves(1000, 0.0)
        np.testing.assert_allclose(g_in ** 2 + g_out ** 2, 1.0, atol=1e-12)
        self.assertEqual((g_in[0], g_out[0]), (0.0, 1.0))
        g_in, g_out = lx.fade_curves(1000, 1.0)
        np.testing.assert_allclose(g_in + g_out, 1.0, atol=1e-12)
        self.assertEqual((g_in[0], g_out[0]), (0.0, 1.0))
        self.assertGreater(g_in[-1], 0.99)

    def test_unrelated_noise_keeps_its_level(self):
        """Two unrelated noises (r near 0) crossfade with steady power: the head's RMS matches the body's."""
        audio = np.concatenate([noise(12, seed=1), noise(8, seed=2)])
        loop, info = lx.make_loop(audio, RATE, 1.0, 12.0, 3.5)
        self.assertLess(info['correlation'], 0.02)
        head = lx.rms_db(loop[:int(3.5 * RATE)])
        body = lx.rms_db(loop[int(4 * RATE):])
        self.assertLess(abs(head - body), 0.2)
        self.assertEqual(lx.seam_check(loop, RATE)['verdict'], 'PASS')


class FallbackTests(unittest.TestCase):
    """Too little audio after the loop end: the loop's own tail is overlapped onto its head."""

    def test_short_tail_overlap(self):
        """1 s after the loop end with a 3.5 s crossfade: method overlap, X s shorter, wrap continuous."""
        audio = sine(13, freq=220.0)
        loop, info = lx.make_loop(audio, RATE, 2.0, 12.0, 3.5)
        s0, s1, x = 2 * RATE, 12 * RATE, int(3.5 * RATE)
        self.assertEqual(info['method'], 'overlap')
        self.assertAlmostEqual(info['shortened_s'], 3.5)
        self.assertEqual(info['loop_samples'], s1 - s0 - x)
        np.testing.assert_allclose(loop[0], audio[s1 - x], atol=1e-12)
        np.testing.assert_allclose(loop[-1], audio[s1 - x - 1], atol=0)
        self.assertEqual(lx.seam_check(loop, RATE)['verdict'], 'PASS')

    def test_too_short_for_fallback(self):
        """A loop no longer than two crossfades with no tail is refused."""
        audio = sine(7)
        with self.assertRaises(ValueError):
            lx.make_loop(audio, RATE, 0.5, 7.0, 3.5)

    def test_outside_the_audio(self):
        """Loop points past the end of the audio are refused."""
        with self.assertRaises(ValueError):
            lx.make_loop(sine(5), RATE, 1.0, 6.0, 1.0)


class SeamCheckTests(unittest.TestCase):
    """The pass/fail rules."""

    def test_level_jump_fails(self):
        """Loud before the wrap, 6 dB quieter after it: the RMS difference fails."""
        loop = np.concatenate([sine(5, amp=0.25), sine(5, amp=0.5)])
        check = lx.seam_check(loop, RATE)
        self.assertAlmostEqual(check['rms_delta_db'], 20 * np.log10(0.25 / 0.5), places=1)
        self.assertFalse(check['rms_ok'])
        self.assertEqual(check['verdict'], 'FAIL')

    def test_click_fails(self):
        """A jump of 0.5 at the wrap is far above the loop's own steps."""
        loop = sine(4, freq=100.0, amp=0.3)
        loop[-1] = loop[0] + 0.5
        check = lx.seam_check(loop, RATE)
        self.assertFalse(check['step_ok'])
        self.assertEqual(check['verdict'], 'FAIL')


class MarkerTests(unittest.TestCase):
    """Loop points from a MIDI's "loop start" / "loop end" markers."""

    def setUp(self):
        """A temp folder."""
        self.tmp = tempfile.mkdtemp(prefix='loopxfade_test_')

    def tearDown(self):
        """Remove the temp folder."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_mid(self, markers):
        """A two-track MIDI at 480 ticks per quarter: 120 bpm, 60 bpm from tick 1920, the given markers on the
        conductor track and one long note on track 1. Returns its path."""
        tempo = lambda us: midifile.meta_bytes(0x51, us.to_bytes(3, 'big'))  # noqa: E731
        conductor = [(0, tempo(500000)), (1920, tempo(1000000))]
        conductor += [(tick, midifile.meta_bytes(0x06, text.encode())) for tick, text in markers]
        notes = [(0, bytes([0x90, 60, 90])), (3840, bytes([0x80, 60, 0]))]
        path = os.path.join(self.tmp, 'cue.mid')
        midifile.write_smf(path, [midifile.make_track_chunk(conductor), midifile.make_track_chunk(notes)])
        return path

    def test_markers_through_tempo_change(self):
        """Loop start at tick 960 (1.0 s at 120 bpm), loop end at tick 2880 (2.0 s + 2 beats at 60 bpm = 4.0 s)."""
        path = self.write_mid([(960, 'Loop Start (A)'), (2880, 'loop end')])
        start, end = lx.loop_points_from_midi(path)
        self.assertAlmostEqual(start, 1.0)
        self.assertAlmostEqual(end, 4.0)

    def test_missing_markers(self):
        """Without a loop end marker it stops with a message naming the markers it found."""
        path = self.write_mid([(960, 'loop start'), (1200, 'bridge')])
        with self.assertRaises(SystemExit) as cm:
            lx.loop_points_from_midi(path)
        self.assertIn('bridge', str(cm.exception))


@unittest.skipUnless(lx.soundfile is not None, 'needs the soundfile package')
class CliTests(unittest.TestCase):
    """A whole run on a 24-bit stereo WAV with the loop points from a MIDI."""

    def setUp(self):
        """A temp folder with a 24-bit WAV (30 s of sine) and a MIDI with loop markers at 2 s and 24 s."""
        self.tmp = tempfile.mkdtemp(prefix='loopxfade_cli_')
        self.wav = os.path.join(self.tmp, 'cue.wav')
        lx.soundfile.write(self.wav, sine(30, freq=250.0, amp=0.4), RATE, subtype='PCM_24')
        tempo = midifile.meta_bytes(0x51, (500000).to_bytes(3, 'big'))
        cond = [(0, tempo), (1920, midifile.meta_bytes(0x06, b'loop start')),
                (23040, midifile.meta_bytes(0x06, b'loop end'))]
        self.mid = os.path.join(self.tmp, 'cue.mid')
        midifile.write_smf(self.mid, [midifile.make_track_chunk(cond)])

    def tearDown(self):
        """Remove the temp folder."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_main(self, argv):
        """Run loopxfade.main(argv); returns (exit code, stdout)."""
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out):
            try:
                lx.main(argv)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
        return code, out.getvalue()

    def test_cli_json(self):
        """The loop is 22 s, 24-bit stereo at 48 kHz; the seam clip is 20 s; the JSON says PASS."""
        out_wav = os.path.join(self.tmp, 'loop', 'cue-loop.wav')
        seam = os.path.join(self.tmp, 'cue-seam.wav')
        code, text = self.run_main([self.wav, '--mid', self.mid, '--out', out_wav, '--seam-check', seam,
                                    '--json', '--strict'])
        self.assertEqual(code, 0, text)
        rep = json.loads(text)
        self.assertEqual((rep['start_s'], rep['end_s'], rep['loop_samples']), (2.0, 24.0, 22 * RATE))
        self.assertEqual((rep['method'], rep['verdict'], rep['format']), ('tail', 'PASS', 'PCM_24'))
        info = lx.soundfile.info(out_wav)
        self.assertEqual((info.samplerate, info.channels, info.subtype, info.frames), (RATE, 2, 'PCM_24', 22 * RATE))
        self.assertEqual(lx.soundfile.info(seam).frames, 20 * RATE)

    def test_cli_strict_fail(self):
        """A loop whose end is much quieter than its start fails, and --strict exits 1."""
        x = sine(30, freq=250.0, amp=0.4)
        x[int(20 * RATE):] *= 0.2
        lx.soundfile.write(self.wav, x, RATE, subtype='PCM_24')
        code, text = self.run_main([self.wav, '--start', '2', '--end', '24', '--xfade', '1',
                                    '--out', os.path.join(self.tmp, 'l.wav'), '--strict'])
        self.assertEqual(code, 1)
        self.assertIn('seam check: FAIL', text)

    def test_needs_loop_points(self):
        """Neither --mid nor --start/--end is a usage error."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code, _ = self.run_main([self.wav, '--out', os.path.join(self.tmp, 'l.wav')])
        self.assertEqual(code, 2)


if __name__ == '__main__':
    unittest.main()
