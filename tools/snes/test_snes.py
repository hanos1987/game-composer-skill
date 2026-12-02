#!/usr/bin/env python3
# Unit tests for the S-DSP model, the Gaussian table and the driver in tools/snes.
#
# What it does: checks the Gaussian table's known properties; the echo buffer size for every
# EDL and that an impulse through an EON voice comes back exactly EDL*512 samples later (and
# again at twice that, at about half the level, with feedback); ADSR attack and release timing;
# that P = 0x1000 plays a sample at its own rate and a tonal sample tuned by its f0 plays A4
# within 1 cent of 440 Hz; that the driver rejects a 9-voice MIDI, overlapping notes, unknown
# instruments and out-of-range pitches; legato and early key-off scheduling; volume slides
# (a CC11 ramp becomes VOL writes at the right samples and values, with expr_curve 2); pitch
# bend with a 12-semitone RPN range lands within 1 cent at +4 and -1 semitones; bank-specific
# instrument matching; a GAIN linear-increase start reaching 0x7E0 after 63 rate-4 steps;
# master.py accepting --lra 50 with a 2 s fade; and, when the env var SNES_MIDI names a song
# MIDI, that it plays on at most 8 voices (song config from SNES_SONG, or snes_song.json next
# to the MIDI). The tests build their own tiny BRR samples with brr.encode and their own MIDIs
# in a temp dir, so they need no bank.
#
# How to run (from the repo root): python3 -m unittest discover -s tools/snes -p 'test_*.py' -v

import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import brr  # noqa: E402
import driver  # noqa: E402
import dsp  # noqa: E402
import gauss  # noqa: E402
import midifile  # noqa: E402

PPQ = 480
TEMPO_US = 500000   # 120 bpm: one tick = 1/960 s = 33.33 samples


# ---------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------

def write_midi(path, tracks, cc=None, bends=None):
    """Write a type 1 MIDI: a conductor track and one track per list of notes.

    tracks: list of lists of (on_tick, off_tick, ch, key, vel, prog). A program change is sent
    before each note-on. cc: optional {track number (1-based): [(tick, ch, controller, value)]}.
    bends: optional {track number: [(tick, ch, 14-bit value)]}, sent after the CCs at a tick.
    """
    chunks = [midifile.make_track_chunk([(0, midifile.meta_bytes(0x51, TEMPO_US.to_bytes(3, 'big')))])]
    for ti, notes in enumerate(tracks, start=1):
        ev = []
        for tick, ch, num, val in (cc or {}).get(ti, []):
            ev.append((tick, bytes([0xB0 | ch, num, val])))
        for tick, ch, val in (bends or {}).get(ti, []):
            ev.append((tick, bytes([0xE0 | ch, val & 0x7F, val >> 7])))
        for on, off, ch, key, vel, prog in notes:
            ev.append((on, bytes([0xC0 | ch, prog])))
            ev.append((on, bytes([0x90 | ch, key, vel])))
            ev.append((off, bytes([0x80 | ch, key, 0])))
        # Stable sort by tick keeps CCs before programs before notes; put note-offs first at a tick.
        ev.sort(key=lambda e: (e[0], 0 if e[1][0] & 0xF0 == 0x80 else 1))
        chunks.append(midifile.make_track_chunk(ev))
    midifile.write_smf(path, chunks, division=PPQ)


def sine_cycles(period, cycles, amp=12000):
    """A sine of exactly `period` samples per cycle, `cycles` cycles long, as int16-range ints."""
    n = np.arange(period * cycles)
    return np.round(amp * np.sin(2 * np.pi * n / period)).astype(np.int64)


def looped_source(name, period=64, cycles=8, pre_cycles=2):
    """A looped sine Source: pre_cycles cycles before the loop, then a loop of `cycles` cycles."""
    pcm = sine_cycles(period, pre_cycles + cycles)
    data = brr.encode(pcm, loop_start=period * pre_cycles)
    return dsp.source_from_brr(name, data, period * pre_cycles // 16), data


def impulse_source():
    """A one-shot Source that is one loud sample (index 20) in 64 samples of silence."""
    pcm = np.zeros(64, dtype=np.int64)
    pcm[20] = 20000
    return dsp.source_from_brr('imp', brr.encode(pcm), None)


def keyon(source, kon=0, end=10 ** 6, p=0x1000, adsr=(15, 0, 7, 0), events=(), eon=True, vol=127):
    """A KeyOn for tests: one key-on at `kon`, fixed pitch, full volume both sides."""
    return dsp.KeyOn(voice=0, kon=kon, end=end, source=source, adsr=adsr, pitch=[(kon, p)],
                     env_events=list(events), vol_l=vol, vol_r=vol, eon=eon)


def song_config(instruments, bank='bank/bank.json'):
    """A minimal song config dict around a list of instruments."""
    return {'bank': bank,
            'dsp': {'mvol': [127, 127], 'evol': [0, 0], 'efb': 0, 'edl': 1,
                    'fir': [127, 0, 0, 0, 0, 0, 0, 0], 'esa_page': 0},
            'driver': {'early_koff_samples': 256, 'vel_curve': 1.0, 'vol_scale': 1.0,
                       'tick_samples': 64, 'legato_cc': 68, 'tail_s': 0.5},
            'instruments': instruments}


def frequency(x, rate=dsp.SAMPLE_RATE):
    """Frequency of a periodic signal from its rising zero crossings (linear interpolation)."""
    x = x.astype(np.float64)
    i = np.flatnonzero((x[:-1] < 0) & (x[1:] >= 0))
    t = i + (-x[i]) / (x[i + 1] - x[i])
    return (len(t) - 1) / ((t[-1] - t[0]) / rate)


def reference_echo(main, ein, p, side):
    """The echo unit one sample at a time, straight from SPEC.md (slow; for checking dsp.echo)."""
    d = dsp.echo_delay(p.edl)
    buf = [0] * d
    hist = [0] * 8
    out = []
    pos = 0

    def clamp(x):
        """Clamp to signed 16 bits."""
        return max(-32768, min(32767, x))
    for n in range(len(main)):
        hist = hist[1:] + [buf[pos] >> 1]
        fir = sum((p.fir[i] * hist[i]) >> 6 for i in range(7))
        fir = ((fir + 0x8000) & 0xFFFF) - 0x8000
        fir = clamp(fir + ((p.fir[7] * hist[7]) >> 6))
        out.append(clamp(((int(main[n]) * p.mvol[side]) >> 7) + ((fir * p.evol[side]) >> 7)))
        buf[pos] = clamp(int(ein[n]) + ((fir * p.efb) >> 7)) & ~1
        pos = (pos + 1) % d
    return out


def reference_envelope(length, t0, adsr, events, gain=None):
    """The envelope one sample at a time (every sample computed, stored when the rate fires)."""
    mode = dsp.ATTACK if adsr else dsp.GAIN
    e = 0
    out = []
    evs = list(events)
    for k in range(length):
        for ev in [ev for ev in evs if ev[0] == k]:
            if ev[1] == 'mute':
                mode, e = dsp.RELEASE, 0
            elif ev[1] == 'koff':
                mode = dsp.RELEASE
            elif mode != dsp.RELEASE:
                mode, gain = dsp.GAIN, ev[2]
        out.append(e)
        if mode == dsp.RELEASE:
            e = max(0, e - 8)
            continue
        rate, c, mode2 = dsp._env_step(mode, e, adsr, gain)
        if dsp.fires(rate, t0 + k):
            e = c
        mode = mode2
    return out


def reference_voice(k, src):
    """One key-on rendered one sample at a time: pitch counter, Gaussian, envelope (reference)."""
    a = k.kon + dsp.KON_DELAY
    length = k.end - a
    ext = list(src.ext)
    base = 3 + len(src.intro)
    lp = len(src.loop)
    env = reference_envelope(length, a, k.adsr, [(max(0, t - a), kind, arg) for t, kind, arg in k.env_events])
    writes = dict((max(0, t - a), p) for t, p in k.pitch)
    pos = 0
    pitch = None
    out = []
    for n in range(length):
        pitch = writes.get(n, pitch)
        i = pos >> 12
        taps = [ext[j if j < base else base + (j - base) % lp] for j in range(i, i + 4)]
        s = gauss.interpolate(*taps, (pos >> 4) & 0xFF)
        out.append(((s * env[n]) >> 11) & ~1)
        pos += pitch
    return out


INST_TONE = {'name': 'TONE', 'match': {'prog': 0}, 'sample': 'tone', 'adsr': [15, 0, 7, 0],
             'release': None, 'vol': 100, 'echo': False}
BANK_TONE = {'tone': {'name': 'tone', 'rate': 16000, 'f0': 250.0, 'root': 60, 'loop_block': 8}}


# ---------------------------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------------------------

class TestGauss(unittest.TestCase):
    """The 512-entry hardware Gaussian table."""

    def test_table(self):
        """512 entries, 16 leading zeros, last 1305, monotonic, per-phase tap sums 2040..2052."""
        g = gauss.GAUSS
        self.assertEqual(len(g), 512)
        self.assertEqual(len(gauss.GAUSS_NP), 512)
        self.assertEqual(g[:16], (0,) * 16)
        self.assertNotEqual(g[16], 0)
        self.assertEqual(g[-1], 1305)
        self.assertTrue(all(a <= b for a, b in zip(g, g[1:])))
        sums = gauss.phase_sums()
        self.assertGreaterEqual(int(sums.min()), 2040)
        self.assertLessEqual(int(sums.max()), 2052)

    def test_vector_matches_scalar(self):
        """The numpy interpolation gives the same integers as the one-sample version."""
        rng = np.random.default_rng(1)
        s = rng.integers(-32768, 32768, size=(4, 2000))
        s[:, :50] = -32768      # overflow cases
        s[:, 50:100] = 32766
        ph = rng.integers(0, 256, size=2000)
        vec = gauss.interpolate_np(s[0], s[1], s[2], s[3], ph)
        ref = [gauss.interpolate(int(s[0, i]), int(s[1, i]), int(s[2, i]), int(s[3, i]), int(ph[i]))
               for i in range(2000)]
        self.assertEqual(vec.tolist(), ref)


class TestEcho(unittest.TestCase):
    """Echo buffer size and delay."""

    def test_buffer_bytes(self):
        """EDL*2048 bytes for EDL 1..15, 4 bytes at EDL 0."""
        self.assertEqual(dsp.echo_buffer_bytes(0), 4)
        for edl in range(1, 16):
            self.assertEqual(dsp.echo_buffer_bytes(edl), edl * 2048)
            self.assertEqual(dsp.echo_delay(edl), edl * 512)

    def test_matches_per_sample_reference(self):
        """The block-wise echo gives the same integers as a plain one-sample-at-a-time loop."""
        rng = np.random.default_rng(7)
        for edl, efb, n in ((0, 0, 300), (0, 90, 300), (1, 0, 2000), (1, 100, 2000), (2, -70, 3000)):
            main = [rng.integers(-30000, 30000, n).astype(np.int32) for _ in range(2)]
            ein = [rng.integers(-30000, 30000, n).astype(np.int32) for _ in range(2)]
            p = dsp.EchoParams(mvol=(100, -90), evol=(80, 70), efb=efb, edl=edl,
                               fir=(-10, 30, 60, 90, 90, 60, 30, 127))
            ol, orr, _ = dsp.echo(main, ein, p)
            for side, got in ((0, ol), (1, orr)):
                self.assertEqual(got.tolist(), reference_echo(main[side], ein[side], p, side), (edl, efb))

    def _render_impulse(self, edl, efb, repeats=2):
        """Render the impulse sample on an EON voice; return the left output as int64."""
        src = impulse_source()
        d = dsp.echo_delay(edl)
        n = (repeats + 1) * d + 400
        ep = dsp.EchoParams(mvol=(127, 127), evol=(127, 127), efb=efb, edl=edl,
                            fir=(0, 0, 0, 0, 0, 0, 0, 127))
        res = dsp.render([[keyon('imp', end=n)]], n, {'imp': src}, ep)
        return res['out'][:, 0].astype(np.int64), d

    def test_impulse_delay(self):
        """The echo of an impulse comes back exactly EDL*512 samples after the dry impulse, EDL 1..5."""
        for edl in range(1, 6):
            out, d = self._render_impulse(edl, efb=0)
            i_dry = int(np.argmax(np.abs(out[:d])))
            self.assertGreater(abs(out[i_dry]), 5000)
            i_echo = d + int(np.argmax(np.abs(out[d:2 * d])))
            self.assertEqual(i_echo - i_dry, d, f'EDL {edl}')
            # Nothing in between, and no second repeat without feedback.
            self.assertFalse(np.any(out[i_dry + 8:i_echo - 8]))
            self.assertFalse(np.any(out[i_echo + 8:]))
            # Same level, scaled by about 127/128: h = read >> 1, then C7 >> 6 (x 127/64), EVOL vs MVOL equal.
            ratio = out[i_echo] / out[i_dry]
            self.assertAlmostEqual(ratio, 127 / 128, delta=0.01)

    def test_feedback_repeat(self):
        """With EFB=64 the second repeat is at 2*D with about half the level of the first."""
        out, d = self._render_impulse(3, efb=64, repeats=3)
        i_dry = int(np.argmax(np.abs(out[:d])))
        p1 = out[i_dry + d]
        p2 = out[i_dry + 2 * d]
        self.assertEqual(int(np.argmax(np.abs(out[d + d // 2:2 * d + d // 2]))) + d + d // 2, i_dry + 2 * d)
        self.assertAlmostEqual(p2 / p1, 0.5, delta=0.05)


class TestEnvelope(unittest.TestCase):
    """ADSR and release timing."""

    def test_attack_15(self):
        """AR 15 reaches 0x7FF within 2 samples of the voice starting."""
        env = dsp.simulate_envelope(16, 0, (15, 0, 7, 0), [])
        self.assertEqual(env[0], 0)
        self.assertIn(0x7FF, env[:3].tolist())
        self.assertEqual(int(env[2]), 0x7FF)

    def test_attack_slow(self):
        """AR 0 (rate 1) steps +0x20 every 2048 samples: 63 steps to 0x7E0 (about 4 s), then decay."""
        env = dsp.simulate_envelope(70 * 2048, 0, (0, 0, 7, 0), [])
        top = int(np.argmax(env >= 0x7E0))
        self.assertTrue(62 * 2048 < top <= 63 * 2048 + 1, top)

    def test_release_256(self):
        """Release falls from 0x7FF to 0 in 256 samples (8 per sample)."""
        # GAIN linear increase to the top, then key-off.
        env = dsp.simulate_envelope(1000, 0, None, [(200, 'koff', None)], gain=(dsp.GAIN_LINEAR_INC, 31))
        self.assertEqual(int(env[199]), 0x7FF)
        self.assertEqual(int(env[200]), 0x7FF)
        self.assertEqual(int(env[200 + 255]), 7)
        self.assertEqual(int(env[200 + 256]), 0)

    def test_rate_counter(self):
        """Rates fire on their period, with the published offsets; rate 0 never fires."""
        self.assertIsNone(dsp.next_fire(0, 0))
        self.assertFalse(any(dsp.fires(0, n) for n in range(40000)))
        for r in (1, 2, 3, 17, 30, 31):
            t = [n for n in range(3 * 2048) if dsp.fires(r, n)]
            self.assertEqual(np.diff(t).tolist(), [dsp.RATES[r]] * (len(t) - 1))
            self.assertEqual(dsp.fire_times(r, 0, 3 * 2048).tolist(), t)

    def test_matches_per_sample_reference(self):
        """The event-skipping envelope equals a plain per-sample simulation, for many settings."""
        rng = np.random.default_rng(3)
        for trial in range(40):
            adsr = tuple(int(x) for x in (rng.integers(0, 16), rng.integers(0, 8), rng.integers(0, 8),
                                          rng.integers(0, 32)))
            t0 = int(rng.integers(0, 40000))
            n = 6000
            evs = []
            if trial % 3 == 0:
                evs.append((int(rng.integers(100, 4000)), 'gain', (int(rng.choice([4, 5, 6, 7])),
                                                                   int(rng.integers(1, 32)))))
            if trial % 2 == 0:
                evs.append((int(rng.integers(3000, 5900)), 'koff', None))
            evs.sort(key=lambda e: e[0])
            got = dsp.simulate_envelope(n, t0, adsr, evs).tolist()
            self.assertEqual(got, reference_envelope(n, t0, adsr, evs), (adsr, t0, evs))
        # GAIN-only starts (direct and bent increase).
        for gain in ((0, 0x50), (7, 28), (5, 31)):
            got = dsp.simulate_envelope(3000, 123, None, [(2500, 'koff', None)], gain=gain).tolist()
            self.assertEqual(got, reference_envelope(3000, 123, None, [(2500, 'koff', None)], gain))

    def test_voice_envelope(self):
        """Through a voice: silent for the 5-sample key-on delay, then full level, then the release."""
        src, _ = looped_source('s')
        k = keyon('s', end=4000, events=[(2000, 'koff', None)])
        a, v, env = dsp.render_keyon(k, {'s': src}, None)
        self.assertEqual(a, dsp.KON_DELAY)
        self.assertEqual(int(env[2]), 0x7FF)
        self.assertEqual(len(env), 2000 - a + 256)


class TestPitch(unittest.TestCase):
    """Pitch register and tuning."""

    def test_unity_pitch(self):
        """P = 0x1000 plays one stored sample per output sample: the 512-sample loop repeats every 512 samples."""
        src, _ = looped_source('s', period=64, cycles=8)
        n = 32000
        res = dsp.render([[keyon('s', end=n, eon=False)]], n, {'s': src}, dsp.EchoParams())
        x = res['out'][:, 0].astype(np.int64)
        steady = x[2000:2000 + 512 * 20]
        self.assertTrue(np.array_equal(steady[512:], steady[:-512]))
        self.assertAlmostEqual(frequency(x[2000:]), 500.0, delta=0.05)

    def test_voice_matches_reference(self):
        """A key-on with pitch changes renders the same integers as the per-sample reference."""
        src, _ = looped_source('s', period=48, cycles=4)
        writes = [(100, 0x0E37)] + [(100 + 64 * j, 0x0E37 + 37 * ((j % 7) - 3)) for j in range(1, 60)]
        k = dsp.KeyOn(voice=0, kon=100, end=6000, source='s', adsr=(9, 4, 3, 21), pitch=writes,
                      env_events=[(4100, 'gain', (5, 24)), (5200, 'koff', None)], vol_l=127, vol_r=127,
                      eon=False)
        a, v, _ = dsp.render_keyon(k, {'s': src}, None)
        ref = reference_voice(k, src)
        self.assertEqual(v.tolist(), ref[:len(v)])
        self.assertFalse(any(ref[len(v):]))

    def test_a4_within_1_cent(self):
        """A tonal sample (one cycle = 64 samples, rate 16000, f0 250) at A4 renders within 1 cent of 440 Hz."""
        src, data = looped_source('tone', period=64)
        with tempfile.TemporaryDirectory() as tmp:
            mid = os.path.join(tmp, 'a4.mid')
            write_midi(mid, [[(0, 2 * PPQ, 0, 69, 127, 0)]])
            sch = driver.build(mid, song_config([INST_TONE]), BANK_TONE)
        res = dsp.render(sch.keyons, sch.n_samples, {'tone': src}, dsp.EchoParams())
        x = res['out'][:, 0].astype(np.int64)
        f = frequency(x[3200:28000])
        cents = 1200 * np.log2(f / 440.0)
        self.assertLess(abs(cents), 1.0, f'{f:.3f} Hz, {cents:+.3f} cents')
        p = sch.keyons[0][0].pitch[0][1]
        self.assertEqual(p, round(4096 * 16000 / 32000 * 440 / 250))


class TestDriver(unittest.TestCase):
    """Driver checks and scheduling."""

    def setUp(self):
        """A temp dir for MIDIs."""
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        """Remove the temp dir."""
        self.tmp.cleanup()

    def mid(self, tracks, cc=None, bends=None):
        """Write a test MIDI and return its path."""
        p = os.path.join(self.tmp.name, 't.mid')
        write_midi(p, tracks, cc, bends)
        return p

    def test_nine_voices_rejected(self):
        """A MIDI with 9 voice tracks is an error."""
        tracks = [[(0, PPQ, 0, 60 + i, 100, 0)] for i in range(9)]
        with self.assertRaises(driver.DriverError) as cm:
            driver.build(self.mid(tracks), song_config([INST_TONE]), BANK_TONE)
        self.assertIn('9 voice tracks', str(cm.exception))

    def test_eight_voices_ok(self):
        """8 voice tracks all at once is fine: 8 keyed and 8 sounding at most."""
        tracks = [[(0, PPQ, 0, 60 + i, 100, 0)] for i in range(8)]
        sch = driver.build(self.mid(tracks), song_config([INST_TONE]), BANK_TONE)
        self.assertEqual(sch.report['max_keyed'], 8)
        src, _ = looped_source('tone')
        res = dsp.render(sch.keyons, sch.n_samples, {'tone': src}, dsp.EchoParams())
        self.assertEqual(res['max_sounding'], 8)

    def test_overlap_rejected(self):
        """Two overlapping notes on one track are an error."""
        tracks = [[(0, PPQ, 0, 60, 100, 0), (PPQ // 2, 2 * PPQ, 0, 64, 100, 0)]]
        with self.assertRaises(driver.DriverError) as cm:
            driver.build(self.mid(tracks), song_config([INST_TONE]), BANK_TONE)
        self.assertIn('starts before', str(cm.exception))

    def test_unknown_instrument_and_range(self):
        """An unmatched program and a pitch above 0x3FFF are both errors."""
        tracks = [[(0, PPQ, 0, 60, 100, 5)], [(0, PPQ, 0, 127, 100, 0)]]
        with self.assertRaises(driver.DriverError) as cm:
            driver.build(self.mid(tracks), song_config([INST_TONE]), BANK_TONE)
        msg = str(cm.exception)
        self.assertIn('no instrument for program 5', msg)
        self.assertIn('outside 1..0x3FFF', msg)

    def test_early_koff_and_release(self):
        """Back-to-back notes: KOFF 256 samples before the next KON; a soft release becomes a GAIN write."""
        inst = dict(INST_TONE, release={'mode': 'exp', 'rate': 20})
        tracks = [[(0, PPQ - 1, 0, 60, 100, 0), (PPQ, 2 * PPQ, 0, 62, 100, 0)]]
        sch = driver.build(self.mid(tracks), song_config([inst]), BANK_TONE)
        k1, k2 = sch.keyons[0]
        self.assertEqual(k2.kon, 16000)
        kinds = [(t, kind) for t, kind, _ in k1.env_events]
        self.assertIn((16000 - 256, 'koff'), kinds)
        self.assertIn((driver.to_sample(midifile.parse(self.mid(tracks)), PPQ - 1), 'gain'), kinds)
        self.assertEqual(sch.report['early_koffs'], 1)

    def test_legato(self):
        """With CC68 >= 64, a note that starts where the last one ended only changes the pitch."""
        tracks = [[(0, PPQ - 1, 0, 60, 100, 0), (PPQ, 2 * PPQ - 1, 0, 64, 100, 0),
                   (2 * PPQ + 240, 3 * PPQ, 0, 67, 100, 0)]]
        sch = driver.build(self.mid(tracks, cc={1: [(0, 0, 68, 127)]}), song_config([INST_TONE]), BANK_TONE)
        ks = sch.keyons[0]
        self.assertEqual(len(ks), 2)            # the third note is not within 2 ticks: new key-on
        self.assertEqual(len(ks[0].pitch), 2)
        self.assertEqual(ks[0].pitch[1][0], 16000)
        self.assertEqual(sch.report['legato_changes'], 1)

    def test_vibrato_writes(self):
        """Vibrato rewrites P every tick_samples samples after its delay, within +-cents."""
        inst = dict(INST_TONE, vibrato={'delay_s': 0.1, 'rate_hz': 5.0, 'cents': 20})
        sch = driver.build(self.mid([[(0, 2 * PPQ, 0, 69, 100, 0)]]), song_config([inst]), BANK_TONE)
        k = sch.keyons[0][0]
        p0 = k.pitch[0][1]
        times = [t for t, _ in k.pitch[1:]]
        self.assertGreaterEqual(times[0], 3200)
        self.assertTrue(all(t % 64 == 0 for t in times))
        cents = [1200 * np.log2(p / p0) for _, p in k.pitch[1:]]
        self.assertLess(max(abs(c) for c in cents), 21)
        self.assertGreater(max(cents), 15)

    def test_volume_slide(self):
        """A CC11 ramp (and a CC7 change) during a note become VOL L/R writes at their samples."""
        song = song_config([INST_TONE])
        song['driver']['expr_curve'] = 2.0
        ramp = [(0, 0, 11, 127), (120, 0, 11, 100), (240, 0, 11, 80), (360, 0, 11, 60),
                (480, 0, 7, 90), (600, 0, 11, 30)]
        mid = self.mid([[(0, 2 * PPQ, 0, 69, 100, 0)]], cc={1: ramp})
        sch = driver.build(mid, song, BANK_TONE)
        k = sch.keyons[0][0]

        def vol(cc7, cc11):
            """Expected VOL L/R (pan 64) from the SPEC formula, vel 100, vel_curve 1, expr_curve 2."""
            v = round(100 * (100 / 127) * cc7 / 127 * (cc11 / 127) ** 2)
            return round(v * min(1.0, 2 * (1 - 64 / 127))), round(v * min(1.0, 2 * 64 / 127))
        # At key-on (CC11 127) the volume is the same as without expression.
        self.assertEqual((k.vol_l, k.vol_r), driver.volumes(INST_TONE, song['driver'], 100, 100, 127, 64))
        self.assertEqual((k.vol_l, k.vol_r), vol(100, 127))
        want = []
        c7, c11 = 100, 127
        for tick, _, num, val in ramp[1:]:
            if num == 7:
                c7 = val
            else:
                c11 = val
            want.append((round(tick / 960 * 32000), *vol(c7, c11)))
        self.assertEqual(k.vol_writes, want)
        self.assertEqual(sch.report['vol_writes'], len(want))
        # The DSP holds each value from its sample on (sample-exact), and the pitch is untouched.
        src, _ = looped_source('tone')
        vt = dsp.render_voice(sch.keyons[0], sch.n_samples, {'tone': src}, None)
        for (t, vl, vr), (t_prev, pl, pr) in zip(want, [(k.kon, k.vol_l, k.vol_r)] + want):
            self.assertEqual((int(vt.vol_l[t - 1]), int(vt.vol_r[t - 1])), (pl, pr))
            self.assertEqual((int(vt.vol_l[t]), int(vt.vol_r[t])), (vl, vr))
        self.assertEqual(len(k.pitch), 1)

    def test_pitch_bend_12_semitones(self):
        """Bend range 12 via RPN 0: +4 semitones then -1 semitone, each within 1 cent of the target."""
        rpn = [(0, 0, 101, 0), (0, 0, 100, 0), (0, 0, 6, 12), (0, 0, 38, 0)]
        up, down = round(8192 + 8192 * 4 / 12), round(8192 - 8192 * 1 / 12)
        mid = self.mid([[(0, 4 * PPQ, 0, 69, 127, 0)]], cc={1: rpn},
                       bends={1: [(0, 0, up), (2 * PPQ, 0, down)]})
        sch = driver.build(mid, song_config([INST_TONE]), BANK_TONE)
        k = sch.keyons[0][0]
        p0 = 4096 * 16000 / 32000 * 440 / 250
        self.assertEqual(k.pitch, [(0, round(p0 * 2 ** ((up - 8192) / 8192))),
                                   (32000, round(p0 * 2 ** (-(8192 - down) / 8192)))])
        src, _ = looped_source('tone', period=64)
        res = dsp.render(sch.keyons, sch.n_samples, {'tone': src}, dsp.EchoParams())
        x = res['out'][:, 0].astype(np.int64)
        for seg, semis in ((x[3200:30000], 4), (x[35200:62000], -1)):
            f = frequency(seg)
            cents = 1200 * np.log2(f / (440.0 * 2 ** (semis / 12)))
            self.assertLess(abs(cents), 1.0, f'{semis:+d} semitones: {f:.3f} Hz, {cents:+.3f} cents')

    def test_bank_match(self):
        """A match with "bank" only takes that bank, and beats a bank-less match of the same program."""
        any_bank = dict(INST_TONE, name='ANY')
        bank8 = dict(INST_TONE, name='B8', match={'prog': 0, 'bank': 8})
        only8 = dict(INST_TONE, name='ONLY8', match={'prog': 5, 'bank': 8})
        song = song_config([any_bank, bank8, only8])
        cc = {1: [(0, 0, 0, 8)], 2: [(0, 1, 0, 0)], 3: [(0, 2, 0, 8)]}
        tracks = [[(0, PPQ, 0, 60, 100, 0)], [(0, PPQ, 1, 60, 100, 0)], [(0, PPQ, 2, 60, 100, 5)]]
        sch = driver.build(self.mid(tracks, cc=cc), song, BANK_TONE)
        self.assertEqual([ks[0].inst for ks in sch.keyons[:3]], ['B8', 'ANY', 'ONLY8'])
        # Program 5 on bank 0 has no instrument.
        cc[3] = [(0, 2, 0, 0)]
        with self.assertRaises(driver.DriverError) as cm:
            driver.build(self.mid(tracks, cc=cc), song, BANK_TONE)
        self.assertIn('no instrument for program 5 (bank 0)', str(cm.exception))

    def test_gain_on_linear_increase(self):
        """"adsr": null with gain_on linear_inc rate 4: env 0x7E0 after 63 rate-4 steps, then 0x7FF."""
        inst = dict(INST_TONE, adsr=None, gain_on={'mode': 'linear_inc', 'rate': 4})
        sch = driver.build(self.mid([[(0, 5 * PPQ, 0, 60, 100, 0)]]), song_config([inst]), BANK_TONE)
        k = sch.keyons[0][0]
        self.assertIsNone(k.adsr)
        self.assertEqual(k.gain, (dsp.GAIN_LINEAR_INC, 4))
        src, _ = looped_source('tone')
        a, _, env = dsp.render_keyon(k, {'tone': src}, None)
        fires = dsp.fire_times(4, a, a + 70 * 1024) - a
        self.assertTrue(np.all(np.diff(fires) == 1024))
        # A step at sample f is seen from f + 1.
        self.assertEqual(int(env[fires[0]]), 0)
        self.assertEqual(int(env[fires[0] + 1]), 0x20)
        self.assertEqual(int(env[fires[62]]), 0x7C0)
        self.assertEqual(int(env[fires[62] + 1]), 0x7E0)
        self.assertEqual(int(np.argmax(env >= 0x7E0)), fires[62] + 1)
        self.assertEqual(int(env[fires[63] + 1]), 0x7FF)

    def test_song_midi_voices(self):
        """The song MIDI in env var SNES_MIDI plays on at most 8 voices at once."""
        mid = os.environ.get('SNES_MIDI')
        if not mid:
            self.skipTest('SNES_MIDI not set')
        song_path = os.environ.get('SNES_SONG') or os.path.join(os.path.dirname(os.path.abspath(mid)),
                                                              'snes_song.json')
        song, bank, _ = driver.load_song(song_path)
        sch = driver.build(mid, song, bank)
        self.assertLessEqual(sch.report['max_keyed'], 8)
        self.assertLessEqual(sch.report['max_scheduled'], 8)
        self.assertLessEqual(len([ks for ks in sch.keyons if ks]), 8)


class TestMaster(unittest.TestCase):
    """master.py options."""

    def test_lra_and_fade(self):
        """--lra 50 and --fade 2 are accepted and used; --lra outside 1..50 is refused."""
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'master.py')
        with tempfile.TemporaryDirectory() as tmp:
            # 8 s of a 220 Hz tone that steps between two levels, 32 kHz stereo int16.
            n = 8 * 32000
            t = np.arange(n) / 32000
            amp = np.where((t // 2) % 2 == 0, 6000, 1500)
            x = np.round(amp * np.sin(2 * np.pi * 220 * t)).astype('<i2')
            src = os.path.join(tmp, 't_32k.wav')
            with wave.open(src, 'wb') as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(32000)
                w.writeframes(np.stack([x, x], axis=1).tobytes())
            out = os.path.join(tmp, 'm')
            r = subprocess.run([sys.executable, script, src, '--out', out, '--lra', '50', '--fade', '2'],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out + '_master.json') as f:
                log = json.load(f)
            self.assertEqual(log['params']['lra'], 50)
            self.assertEqual(log['fade_samples'], 2 * 48000)
            self.assertIn('LRA=50:', log['commands'][0][-4])
            self.assertEqual(log['loudnorm_pass2']['normalization_type'], 'linear')
            r = subprocess.run([sys.executable, script, src, '--out', out, '--lra', '60'],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)


if __name__ == '__main__':
    unittest.main()
