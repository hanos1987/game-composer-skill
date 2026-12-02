#!/usr/bin/env python3
# Unit tests for the BRR codec (brr.py) and, optionally, a built sample bank.
#
# What it does: checks the decoder against hand-worked values of the hardware formula (every
# filter, the shift 13..15 rule, clamp and 16-bit wrap), the encoder round trip on a sine and
# on noise, the encode speed, block flags, and that looped samples replay identically on every
# pass; the bank builder's sample options (bank select and drum kit in the one-note MIDI,
# skip_s with its 5 ms fade-in, all recorded in the bank entry; the build needs FluidSynth and
# FluidR3_GM, else it is skipped). When the env var SNES_BANK points at a bank.json, every
# sample in it is re-decoded and must meet the SNR floor of its mode and replay its loop
# identically.
#
# How to run (from the repo root):
#   python3 -m unittest tools/snes/test_brr.py -v
#   SNES_BANK=cues/<cue>-16bit/bank/bank.json python3 -m unittest tools/snes/test_brr.py -v

import json
import os
import shutil
import sys
import tempfile
import time
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brr  # noqa: E402
import bank as bankmod  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import midifile  # noqa: E402
import paths  # noqa: E402

SF2 = paths.soundfont()

# SNR floors (dB) for samples in a built bank, by mode. Noisy sounds (cymbals) code worst.
SNR_FLOOR_DB = {'tonal': 20.0, 'tail': 18.0, 'oneshot': 20.0}


def block(shift, filt, nibbles):
    """Build one block's header and data bytes from a shift, a filter and 16 signed nibbles."""
    nb = [n & 0x0F for n in nibbles] + [0] * (16 - len(nibbles))
    data = bytes(nb[i] << 4 | nb[i + 1] for i in range(0, 16, 2))
    return (shift << 4) | (filt << 2), data


def first_sample(shift, filt, nibble, p1=0, p2=0):
    """Decode a block and return its first sample, for a given history."""
    header, data = block(shift, filt, [nibble])
    return brr.decode_block(header, data, p1, p2)[0][0]


class TestDecodeVectors(unittest.TestCase):
    """Known values worked by hand from the published S-DSP decode formula."""

    def test_filter0_range(self):
        """Shift 12 filter 0: nibble 7 -> 28672, nibble -8 -> -32768; shift 0 halves and floors."""
        self.assertEqual(first_sample(12, 0, 7), 28672)
        self.assertEqual(first_sample(12, 0, -8), -32768)
        self.assertEqual(first_sample(0, 0, 1), 0)        # (1 << 0) >> 1 = 0
        self.assertEqual(first_sample(0, 0, -1), -2)      # (-1 >> 1) = -1, stored doubled
        self.assertEqual(first_sample(4, 0, 3), 48)       # (3 << 4) >> 1 = 24 -> 48

    def test_shift_13_and_up(self):
        """Shifts 13..15 give 0 for non-negative nibbles and -2048 (stored -4096) for negative."""
        for shift in (13, 14, 15):
            self.assertEqual(first_sample(shift, 0, 7), 0)
            self.assertEqual(first_sample(shift, 0, -1), -4096)

    def test_filters(self):
        """Filters 1..3 with nibble 0 and history p1 = 1000, p2 = 500."""
        self.assertEqual(first_sample(0, 1, 0, 1000, 500), 936)     # 500 - 32 = 468
        self.assertEqual(first_sample(0, 2, 0, 1000, 500), 1436)    # 1000-250+15-47 = 718
        self.assertEqual(first_sample(0, 3, 0, 1000, 500), 1388)    # 1000-250-102+46 = 694

    def test_negative_history_floors(self):
        """Arithmetic shifts floor towards minus infinity on negative history."""
        # Filter 1, p1 = -1001: (-1001 >> 1) = -501, (1001 >> 5) = 31 -> -470 -> -940.
        self.assertEqual(first_sample(0, 1, 0, -1001, 0), -940)

    def test_wrap_and_clamp(self):
        """Doubling wraps at 16 bits; values past 16 bits clamp first."""
        # 14336 + 16383 - 1024 = 29695 -> 59390 wraps to -6146.
        self.assertEqual(first_sample(12, 1, 7, 32766, 0), -6146)
        # 14336 + 32000 + 16000 - 1000 - 1500 = 59836 -> clamp 32767 -> 65534 wraps to -2.
        self.assertEqual(first_sample(12, 2, 7, 32000, -32000), -2)

    def test_history_carries_and_order(self):
        """High nibble first, and each sample becomes the next one's p1."""
        header, data = block(12, 0, [1, -1, 2])
        out, p1, p2 = brr.decode_block(header, data, 0, 0)
        self.assertEqual(out[:3], [4096, -4096, 8192])
        self.assertEqual((p1, p2), (out[15], out[14]))

    def test_decode_stops_at_end_flag(self):
        """decode() reads up to the end-flag block and ignores what follows."""
        h, d = block(12, 0, [1] * 16)
        raw = bytes([h | 1]) + d + bytes([h]) + d
        self.assertEqual(len(brr.decode(raw)), 16)


class TestRoundTrip(unittest.TestCase):
    """Encoder round trips."""

    def test_sine_1khz(self):
        """A 1 kHz sine at -3 dBFS (32 kHz) round-trips with SNR >= 30 dB."""
        t = np.arange(32000) / 32000.0
        x = np.round(32767 * 10 ** (-3 / 20) * np.sin(2 * np.pi * 1000 * t))
        dec = brr.decode(brr.encode(x))
        self.assertEqual(len(dec), len(x))
        self.assertGreaterEqual(brr.snr_db(x, dec), 30.0)

    def test_noise(self):
        """White noise round-trips sensibly: SNR well above zero, no wraps (bounded error)."""
        rng = np.random.default_rng(7)
        x = np.clip(np.round(rng.normal(0, 6000, 8000)), -32768, 32767)
        dec = brr.decode(brr.encode(x))
        self.assertGreaterEqual(brr.snr_db(x, dec), 15.0)
        self.assertLess(np.max(np.abs(dec.astype(np.float64) - x)), 12000)

    def test_full_scale_square(self):
        """Full-scale edges never wrap: the decode stays close to the input."""
        x = np.tile(np.r_[np.full(40, 32767), np.full(40, -32768)], 50)
        dec = brr.decode(brr.encode(x))
        self.assertGreaterEqual(brr.snr_db(x, dec), 15.0)

    def test_silence_and_padding(self):
        """Silence encodes exactly; length pads with zeros to a multiple of 16."""
        dec = brr.decode(brr.encode(np.zeros(100)))
        self.assertEqual(len(dec), 112)
        self.assertFalse(np.any(dec))

    def test_encode_speed(self):
        """40k samples encode in well under 20 s."""
        rng = np.random.default_rng(3)
        x = np.cumsum(rng.normal(0, 300, 40000))
        x = np.round(20000 * x / np.max(np.abs(x)))
        t0 = time.time()
        brr.encode(x)
        self.assertLess(time.time() - t0, 20.0)

    def test_snr_helper(self):
        """snr_db is inf for identical arrays and about 20 dB for a tenth-amplitude error."""
        x = np.sin(np.arange(1000) * 0.1) * 1000
        self.assertEqual(brr.snr_db(x, x), float('inf'))
        self.assertAlmostEqual(brr.snr_db(x, x * 0.9), 20.0, places=6)


class TestLoops(unittest.TestCase):
    """Looped samples."""

    def setUp(self):
        """A two-partial tone (64-sample period), 4096 samples, looped from sample 1024."""
        n = np.arange(4096)
        self.x = np.round(12000 * np.sin(2 * np.pi * n / 64)
                          + 6000 * np.sin(2 * np.pi * n / 32 + 1))
        self.ls = 1024
        self.data = brr.encode(self.x, loop_start=self.ls)

    def test_flags_and_filter0(self):
        """End and loop flags on the last block only; blocks 0 and loop start use filter 0."""
        headers = self.data[::9]
        self.assertEqual(headers[-1] & 3, 3)
        self.assertTrue(all(h & 3 == 0 for h in headers[:-1]))
        self.assertEqual(headers[0] & 0x0C, 0)
        self.assertEqual(headers[self.ls // 16] & 0x0C, 0)

    def test_passes_identical(self):
        """Loop passes 1, 2 and 3 decode identically (decode_stream and loop_stream agree)."""
        lb = self.ls // 16
        L = len(self.x) - self.ls
        s = brr.decode_stream(self.data, lb, self.ls + 3 * L)
        self.assertEqual(len(s), self.ls + 3 * L)
        p1 = s[self.ls:self.ls + L]
        p2 = s[self.ls + L:self.ls + 2 * L]
        p3 = s[self.ls + 2 * L:]
        self.assertTrue(np.array_equal(p2, p3))
        self.assertTrue(np.array_equal(p1, p2))
        intro, loop = brr.loop_stream(self.data, lb)
        self.assertEqual(len(intro), self.ls)
        self.assertTrue(np.array_equal(loop, p2))
        self.assertTrue(np.array_equal(intro, s[:self.ls]))

    def test_unlooped_stream_stops(self):
        """With loop_block None the stream stops at the end block."""
        s = brr.decode_stream(self.data, None, 100000)
        self.assertEqual(len(s), len(self.x))

    def test_history_dependent_loop(self):
        """A loop whose start block uses a filter still plays like the hardware (history kept)."""
        h0, d0 = block(8, 0, [3, -2, 1, 0, 5, -5, 2, 2, 1, 0, -1, 4, 3, 2, 1, 0])
        h1, d1 = block(8, 1, [1, 0, -1, 2, 0, 0, 1, -2, 3, 0, 0, 1, -1, 0, 2, 1])
        raw = bytes([h0]) + d0 + bytes([h1 | 3]) + d1
        s = brr.decode_stream(raw, 1, 16 + 16 * 5)
        # Slow reference: decode pass by pass with the carried history.
        ref, p1, p2 = brr.decode_block(h0, d0, 0, 0)
        for _ in range(5):
            out, p1, p2 = brr.decode_block(h1 | 3, d1, p1, p2)
            ref += out
        self.assertEqual(list(s), ref)

    def test_loop_start_must_be_block_aligned(self):
        """encode refuses a loop start that is not a multiple of 16."""
        with self.assertRaises(ValueError):
            brr.encode(self.x, loop_start=1000)


class TestBankOptions(unittest.TestCase):
    """bank_spec sample options: bank, kit, skip_s."""

    def test_one_note_midi_bank_and_kit(self):
        """`bank` sends CC0 before the program change; `kit` sends a channel-10 program change before the drum."""
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'a.mid')
            bankmod.write_one_note_midi(p, {'prog': 80, 'bank': 8, 'notes': [48], 'vel': 100, 'render_s': 1.0})
            ev = [(e.kind, e.ch, e.d1, e.d2) for e in midifile.parse(p).tracks[0].events if e.kind != 'meta']
            self.assertEqual(ev[:3], [('cc', 0, 0, 8), ('program', 0, 80, 0), ('note_on', 0, 48, 100)])
            bankmod.write_one_note_midi(p, {'drum': 59, 'kit': 48, 'vel': 120, 'render_s': 1.0})
            ev = [(e.kind, e.ch, e.d1, e.d2) for e in midifile.parse(p).tracks[0].events if e.kind != 'meta']
            self.assertEqual(ev[:2], [('program', 9, 48, 0), ('note_on', 9, 59, 120)])
            bankmod.write_one_note_midi(p, {'prog': 80, 'notes': [48], 'vel': 100, 'render_s': 1.0})
            ev = [e.kind for e in midifile.parse(p).tracks[0].events if e.kind != 'meta']
            self.assertEqual(ev[:2], ['program', 'note_on'])

    def test_skip_start(self):
        """skip_s drops the first skip_s seconds, then fades in over 5 ms (from 0 to full)."""
        x = np.ones(48000)
        y = bankmod.skip_start(x, 48000, 0.25)
        self.assertEqual(len(y), 48000 - 12000)
        nf = 240
        self.assertEqual(y[0], 0.0)
        self.assertTrue(np.all(np.diff(y[:nf + 1]) > 0))
        self.assertTrue(np.all(y[nf:] == 1.0))
        with self.assertRaises(ValueError):
            bankmod.skip_start(x, 48000, 1.5)

    @unittest.skipUnless(shutil.which('fluidsynth') and SF2 and os.path.exists(SF2), 'needs fluidsynth and a GM SoundFont')
    def test_build_records_options(self):
        """A real build records bank, kit and skip_s in the bank entry (the skipped tonal sample still finds its f0)."""
        spec = {'sf2': SF2, 'render_rate': 48000, 'peak_dbfs': -1.0}
        with tempfile.TemporaryDirectory() as tmp:
            s = {'name': 'sub', 'prog': 80, 'bank': 8, 'notes': [48], 'vel': 100, 'render_s': 1.5,
                 'mode': 'tonal', 'spc': 32, 'loop_cycles': 4, 'preloop_s': 0.05, 'xfade': 16, 'skip_s': 0.2}
            e = bankmod.build_sample(s, spec, tmp, tmp)['entry']
            self.assertEqual((e['bank'], e['kit'], e['skip_s']), (8, None, 0.2))
            self.assertIsNotNone(e['f0'])
            d = {'name': 'cym', 'drum': 59, 'kit': 48, 'vel': 120, 'render_s': 1.0, 'mode': 'oneshot',
                 'rate': 12000, 'length_s': 0.3, 'fade_s': 0.05}
            e = bankmod.build_sample(d, spec, tmp, tmp)['entry']
            self.assertEqual((e['bank'], e['kit'], e['skip_s']), (None, 48, None))
            self.assertEqual(e['source'], '48:59')


@unittest.skipUnless(os.environ.get('SNES_BANK'), 'set SNES_BANK=path/to/bank.json to check a bank')
class TestBank(unittest.TestCase):
    """Every sample of a built bank (SNES_BANK) meets its SNR floor and loops cleanly."""

    def test_bank(self):
        """Re-decode each .brr, check size, loop passes, peak, and the SNR floor of its mode."""
        path = os.environ['SNES_BANK']
        with open(path) as f:
            bank = json.load(f)
        folder = os.path.dirname(os.path.abspath(path))
        self.assertTrue(bank['samples'])
        for e in bank['samples']:
            with self.subTest(sample=e['name']):
                with open(os.path.join(folder, e['file']), 'rb') as f:
                    data = f.read()
                self.assertEqual(len(data), e['bytes'])
                self.assertEqual(len(data) // 9, e['blocks'])
                floor = SNR_FLOOR_DB.get(e.get('mode'), 18.0)
                self.assertGreaterEqual(e['snr_db'], floor)
                dec = brr.decode(data)
                self.assertGreater(np.max(np.abs(dec.astype(np.int32))), 8000)   # not silent
                if e['loop_block'] is not None:
                    intro, loop = brr.loop_stream(data, e['loop_block'])        # raises if not
                    self.assertEqual(len(loop), e['loop_samples'])
                else:
                    # One-shots end in silence.
                    self.assertLess(abs(int(dec[-1])), 64)
        self.assertLessEqual(bank['aram']['sample_end'], bank['aram']['echo_addr'])


if __name__ == '__main__':
    unittest.main()
