#!/usr/bin/env python3
# Tests for tools/harmony_audit.py (bar-by-bar harmonic audit of a MIDI score).
#
# What it does: builds tiny MIDI files in a temp dir and checks the audit's facts: a clean I-IV-V-I in
# C major (no clash flags, all diatonic, backbone yes); a Neapolitan sixth -> V -> i in C minor (bII6, one
# chromatic change); a German sixth (Ger+6); a doubled melody where one copy adds a turn (DOUBLING-CLASH);
# a melody holding Db over a C bass for a bar (EXPOSED-CLASH); B and Bb in two lines on one beat
# (CROSS-RELATION); a low C2-Eb2 third (LOW-MUD); four unrelated chromatic chords (SURPRISE-BUDGET,
# ODD-PROGRESSION); 6/8 sliced in dotted quarters; plus chord naming, drum and SFX filtering, the key
# estimate and a strong-beat non-chord tone. Standard library only.
#
# How to run (from the repo root): python3 -m unittest tools/test_harmony_audit.py -v

import os
import sys
import tempfile
import unittest

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import harmony_audit as ha  # noqa: E402
import midifile  # noqa: E402

DIV = 480
C2, EB2 = 36, 39
NOTE = {'C': 0, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'Ab': 8, 'A': 9,
        'Bb': 10, 'B': 11, 'C#': 1}


def p(name):
    """MIDI pitch of a name such as 'Eb4' (C4 = 60)."""
    return NOTE[name[:-1]] + 12 * (int(name[-1]) + 1)


def write_midi(path, tracks, sig=(4, 2)):
    """Write a type 1 MIDI file. tracks: (name, channel, program, [(beat, dur, pitch name or number)]).

    Beats are quarter notes; sig is the FF 58 numerator and power-of-two denominator.
    """
    conductor = [(0, midifile.meta_bytes(0x58, bytes([sig[0], sig[1], 24, 8]))),
                 (0, midifile.meta_bytes(0x51, (500000).to_bytes(3, 'big')))]
    chunks = [midifile.make_track_chunk(conductor)]
    for name, ch, prog, notes in tracks:
        head = [(0, midifile.meta_bytes(0x03, name.encode())), (0, bytes([0xC0 | ch, prog]))]
        offs, ons = [], []
        for beat, dur, pitch in notes:
            pitch = p(pitch) if isinstance(pitch, str) else pitch
            on, off = round(beat * DIV), round((beat + dur) * DIV)
            ons.append((on, bytes([0x90 | ch, pitch, 90])))
            offs.append((off, bytes([0x80 | ch, pitch, 0])))
        chunks.append(midifile.make_track_chunk(head + offs + ons))
    midifile.write_smf(path, chunks, DIV)


def bars_of(chords, length=4):
    """Notes for one chord per bar: [(beat, dur, pitch)] from a list of pitch-name lists."""
    return [(i * length, length, n) for i, ch in enumerate(chords) for n in ch]


def types(res):
    """The set of flag types raised."""
    return {f['type'] for f in res['flags']}


def bar_slices(res, bar):
    """Slices of one bar."""
    return [s for s in res['slices'] if s['bar'] == bar]


class HarmonyAuditTest(unittest.TestCase):
    """End-to-end checks on tiny scores."""

    def setUp(self):
        """Make a temp dir for the MIDI files."""
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        """Remove the temp dir."""
        self.tmp.cleanup()

    def run_audit(self, tracks, key=None, sig=(4, 2), **kw):
        """Write tracks to a MIDI file and audit it."""
        path = os.path.join(self.tmp.name, 'test.mid')
        write_midi(path, tracks, sig)
        return ha.audit(path, key, **kw)

    def test_clean_cadence(self):
        """I-IV-V-I in C major: right chords and numerals, all diatonic, no clashes, backbone yes."""
        res = self.run_audit([
            ('Bass', 0, 32, bars_of([['C3'], ['F2'], ['G2'], ['C3']])),
            ('Chords', 1, 48, bars_of([['C4', 'E4', 'G4'], ['C4', 'F4', 'A4'], ['B3', 'D4', 'G4'],
                                       ['C4', 'E4', 'G4']])),
            ('Melody', 2, 73, bars_of([['E5'], ['F5'], ['D5'], ['C5']])),
        ], 'C:major')
        key = res['key']
        firsts = [bar_slices(res, b)[0] for b in (1, 2, 3, 4)]
        self.assertEqual([ha.chord_name(s['chord'], key) for s in firsts], ['C', 'F', 'G', 'C'])
        self.assertEqual([s['roman'] for s in firsts], ['I', 'IV', 'V', 'I'])
        self.assertTrue(all(s['diatonic'] for s in res['slices']))
        self.assertEqual(len(res['slices']), 16)
        clash = {'EXPOSED-CLASH', 'DOUBLING-CLASH', 'UNRESOLVED-NCT', 'CROSS-RELATION', 'LOW-MUD'}
        self.assertFalse(types(res) & clash, res['flags'])
        self.assertEqual(len(res['phrases']), 1)
        self.assertTrue(res['phrases'][0]['backbone'])
        self.assertEqual(res['phrases'][0]['chromatic_changes'], 0)
        self.assertEqual(res['phrases'][0]['chords'], ['C', 'F', 'G', 'C'])
        self.assertEqual(res['mel_names'], ['Bass', 'Melody'])
        self.assertEqual([ha.Key.note(key, s['melody_pitches'][0]) for s in firsts], ['E5', 'F5', 'D5', 'C5'])

    def test_key_estimate(self):
        """With no --key the Krumhansl-Kessler estimate finds C major for a C major cadence."""
        res = self.run_audit([
            ('Bass', 0, 32, bars_of([['C3'], ['F2'], ['G2'], ['C3']])),
            ('Chords', 1, 48, bars_of([['C4', 'E4', 'G4'], ['C4', 'F4', 'A4'], ['B3', 'D4', 'G4'],
                                       ['C4', 'E4', 'G4']])),
        ])
        self.assertEqual(res['key'].name, 'C major')
        self.assertTrue(res['key'].source.startswith('estimated'))

    def test_neapolitan_sixth(self):
        """i - bII6 - V - i in C minor: Db/F reads bII6 and counts as one chromatic change."""
        res = self.run_audit([
            ('Bass', 0, 32, bars_of([['C3'], ['F3'], ['G2'], ['C3']])),
            ('Chords', 1, 48, bars_of([['C4', 'Eb4', 'G4'], ['F4', 'Ab4', 'Db5'], ['G3', 'B3', 'D4'],
                                       ['C4', 'Eb4', 'G4']])),
        ], 'C:minor')
        key = res['key']
        b2 = bar_slices(res, 2)[0]
        self.assertEqual(ha.chord_name(b2['chord'], key), 'Db/F')
        self.assertEqual(b2['roman'], 'bII6')
        self.assertFalse(b2['diatonic'])
        self.assertEqual(bar_slices(res, 3)[0]['roman'], 'V')
        self.assertTrue(bar_slices(res, 3)[0]['diatonic'])
        self.assertEqual(bar_slices(res, 4)[0]['roman'], 'i')
        self.assertEqual(res['phrases'][0]['chromatic_changes'], 1)
        self.assertNotIn('SURPRISE-BUDGET', types(res))
        self.assertNotIn('ODD-PROGRESSION', types(res))

    def test_german_sixth(self):
        """Ab C Eb F# over Ab in C minor reads Ger+6 (chord name Ab7)."""
        res = self.run_audit([
            ('Bass', 0, 32, bars_of([['C3'], ['Ab2'], ['G2'], ['C3']])),
            ('Chords', 1, 48, bars_of([['C4', 'Eb4', 'G4'], ['C4', 'Eb4', 'F#4'], ['B3', 'D4', 'G4'],
                                       ['C4', 'Eb4', 'G4']])),
        ], 'C:minor')
        b2 = bar_slices(res, 2)[0]
        self.assertEqual(b2['roman'], 'Ger+6')
        self.assertEqual(ha.chord_name(b2['chord'], res['key']), 'Ab7')
        self.assertFalse(b2['diatonic'])

    def test_doubling_clash(self):
        """Horns and trumpets double the tune in octaves; the trumpets add a turn in bar 3."""
        plain = [(0, 2, 'C4'), (2, 2, 'E4'), (4, 2, 'G4'), (6, 2, 'F4'), (8, 4, 'E4'), (12, 4, 'C4')]
        turned = [(0, 2, 'C5'), (2, 2, 'E5'), (4, 2, 'G5'), (6, 2, 'F5'),
                  (8, 1, 'E5'), (9, 0.5, 'F5'), (9.5, 0.5, 'E5'), (10, 1, 'D5'), (11, 1, 'E5'),
                  (12, 4, 'C5')]
        res = self.run_audit([('Horns', 0, 60, plain), ('Trumpets', 1, 56, turned)], 'C:major')
        dbl = [f for f in res['flags'] if f['type'] == 'DOUBLING-CLASH']
        self.assertTrue(dbl)
        self.assertTrue(all(f['bar'] == 3 for f in dbl), dbl)
        self.assertEqual(dbl[0]['tracks'], ['Horns', 'Trumpets'])
        self.assertIn(('Horns', 'Trumpets'), res['doubling_pairs'])
        self.assertEqual({tuple(f['notes']) for f in dbl}, {('F5', 'E4'), ('D5', 'E4')})

    def test_no_doubling_without_turn(self):
        """The same two lines in strict octaves raise no doubling clash."""
        plain = [(0, 2, 'C4'), (2, 2, 'E4'), (4, 2, 'G4'), (6, 2, 'F4'), (8, 4, 'E4'), (12, 4, 'C4')]
        up = [(b, d, n[:-1] + '5') for b, d, n in plain]
        res = self.run_audit([('Horns', 0, 60, plain), ('Trumpets', 1, 56, up)], 'C:major')
        self.assertNotIn('DOUBLING-CLASH', types(res))

    def test_exposed_clash(self):
        """A melody Db5 held for a bar over a C3 bass is an exposed clash (a minor 2nd two octaves up)."""
        res = self.run_audit([('Bass', 0, 32, [(0, 4, 'C3')]), ('Melody', 1, 73, [(0, 4, 'Db5')])], 'C:minor')
        ex = [f for f in res['flags'] if f['type'] == 'EXPOSED-CLASH']
        self.assertEqual(len(ex), 1)
        self.assertEqual(ex[0]['tracks'], ['Bass', 'Melody'])
        self.assertEqual((ex[0]['bar'], ex[0]['beat']), (1, 1.0))
        self.assertIn('minor 2nd + 2 octaves', ex[0]['reason'])

    def test_passing_clash_resolves(self):
        """A melody Db5 that steps down to C5 within the beat is not an exposed clash."""
        res = self.run_audit([('Bass', 0, 32, [(0, 4, 'C3')]),
                              ('Melody', 1, 73, [(0, 0.5, 'Db5'), (0.5, 3.5, 'C5')])], 'C:minor')
        self.assertNotIn('EXPOSED-CLASH', types(res))

    def test_cross_relation(self):
        """B4 in one line and Bb3 in another on the same beat."""
        res = self.run_audit([('Soprano', 0, 52, [(0, 1, 'B4')]), ('Alto', 1, 52, [(0, 1, 'Bb3')])], 'C:major')
        cr = [f for f in res['flags'] if f['type'] == 'CROSS-RELATION']
        self.assertEqual(len(cr), 1)
        self.assertEqual(cr[0]['tracks'], ['Alto', 'Soprano'])
        self.assertEqual(sorted(cr[0]['notes']), ['B4', 'Bb3'])

    def test_chromatic_line_is_not_cross_relation(self):
        """One line moving B -> Bb while another holds Bb is the same line moving chromatically."""
        res = self.run_audit([('Soprano', 0, 52, [(0, 1, 'B4'), (1, 1, 'Bb4')]),
                              ('Alto', 1, 52, [(1, 1, 'Bb3')])], 'C:major')
        self.assertNotIn('CROSS-RELATION', types(res))

    def test_low_mud(self):
        """C2 and Eb2 together: a minor third far below C3."""
        res = self.run_audit([('Low', 0, 32, [(0, 4, C2), (0, 4, EB2)])], 'C:minor')
        mud = [f for f in res['flags'] if f['type'] == 'LOW-MUD']
        self.assertEqual(len(mud), 4)          # one per beat slice
        self.assertEqual(mud[0]['notes'], ['C2', 'Eb2'])
        self.assertIn('minor 3rd', mud[0]['reason'])

    def test_low_mud_not_above_limit(self):
        """C3 and Eb3 sit at the minor-third limit and do not flag; an octave never flags."""
        res = self.run_audit([('Low', 0, 32, [(0, 4, 'C3'), (0, 4, 'Eb3'), (4, 4, 'C1'), (4, 4, 'C2')])],
                             'C:minor')
        self.assertNotIn('LOW-MUD', types(res))

    def test_surprise_budget_and_odd_progression(self):
        """Eb - A - Db - Gm in C major: four chromatic changes in one phrase, Eb to A a tritone."""
        res = self.run_audit([
            ('Bass', 0, 32, bars_of([['Eb3'], ['A2'], ['Db3'], ['G2']])),
            ('Chords', 1, 48, bars_of([['Eb4', 'G4', 'Bb4'], ['A3', 'C#4', 'E4'], ['Db4', 'F4', 'Ab4'],
                                       ['G3', 'Bb3', 'D4']])),
        ], 'C:major')
        ph = res['phrases'][0]
        self.assertEqual(ph['chromatic_changes'], 4)
        self.assertIn('SURPRISE-BUDGET', ph['flags'])
        self.assertIn('ODD-PROGRESSION', ph['flags'])
        odd = [f for f in res['flags'] if f['type'] == 'ODD-PROGRESSION']
        self.assertIn('tritone', odd[0]['reason'])
        self.assertEqual(odd[0]['bar'], 2)
        self.assertFalse(any(s['diatonic'] for s in res['slices']))
        self.assertEqual([s['roman'] for s in res['slices'][::4]], ['chromatic', 'V/ii', 'bII', 'chromatic'])

    def test_six_eight_slices(self):
        """6/8 slices in dotted quarters: two per bar, 720 ticks each at 480 per quarter."""
        res = self.run_audit([('Chords', 0, 48, bars_of([['C4', 'E4', 'G4'], ['C4', 'E4', 'G4']], 3))],
                             'C:major', sig=(6, 3))
        self.assertEqual([(s['bar'], s['beat']) for s in res['slices']], [(1, 1), (1, 2), (2, 1), (2, 2)])
        self.assertTrue(all(s['end'] - s['start'] == 720 for s in res['slices']))
        self.assertEqual(res['bars'][0].beats, 2)

    def test_half_and_bar_grid(self):
        """--grid half gives two slices per 4/4 bar on beats 1 and 3; --grid bar one."""
        tracks = [('Chords', 0, 48, bars_of([['C4', 'E4', 'G4'], ['C4', 'F4', 'A4']]))]
        res = self.run_audit(tracks, 'C:major', grid_mode='half')
        self.assertEqual([(s['bar'], s['beat']) for s in res['slices']], [(1, 1), (1, 3), (2, 1), (2, 3)])
        res = self.run_audit(tracks, 'C:major', grid_mode='bar')
        self.assertEqual(len(res['slices']), 2)

    def test_drums_and_sfx_left_out(self):
        """Channel index 9, program 116 (taiko) and --exclude tracks are not pitched material."""
        res = self.run_audit([
            ('Chords', 0, 48, bars_of([['C4', 'E4', 'G4']])),
            ('Kit', 9, 0, [(0, 1, 37), (1, 1, 38)]),
            ('Taiko', 2, 116, [(0, 4, 'Db4')]),
            ('Glass', 3, 92, [(0, 4, 'Db5')]),
        ], 'C:major', exclude=['glass'])
        self.assertEqual([ln['name'] for ln in res['lines']], ['Chords'])
        self.assertEqual(res['left_out']['drums'], {'Kit'})
        self.assertEqual(res['left_out']['sfx'], {'Taiko (116)'})
        self.assertEqual(res['left_out']['excluded'], {'Glass'})
        self.assertEqual(ha.chord_name(res['slices'][0]['chord'], res['key']), 'C')

    def test_unresolved_nct(self):
        """A melody F5 held from beat 1 for two beats over C major is unresolved; a passing D5 is not."""
        chords = ('Chords', 1, 48, [(0, 8, 'C4'), (0, 8, 'E4'), (0, 8, 'G4')])
        bass = ('Bass', 0, 32, [(0, 8, 'C3')])
        res = self.run_audit([bass, chords, ('Melody', 2, 73, [(0, 2, 'F5'), (2, 2, 'E5'),
                                                                 (4, 0.5, 'D5'), (4.5, 3.5, 'C5')])],
                             'C:major')
        nct = [f for f in res['flags'] if f['type'] == 'UNRESOLVED-NCT']
        self.assertEqual([(f['bar'], f['notes'][0]) for f in nct], [(1, 'F5')])


class ChordNameTest(unittest.TestCase):
    """Template matching and names on hand-made pitch-class weights."""

    def name(self, pcs, bass, key='C:minor'):
        """Chord name for equal weights on pcs (names) with the given bass name."""
        k = ha.parse_key(key)
        w = [0.0] * 12
        for n in pcs:
            w[NOTE[n]] += 1.0
        return ha.chord_name(ha.match_chord(w, NOTE[bass], k), k)

    def test_names(self):
        """Fm7, G7, Bdim7, C5, Db/F and an unknown set."""
        self.assertEqual(self.name(['F', 'Ab', 'C', 'Eb'], 'F'), 'Fm7')
        self.assertEqual(self.name(['G', 'B', 'D', 'F'], 'G'), 'G7')
        self.assertEqual(self.name(['B', 'D', 'F', 'Ab'], 'B'), 'Bdim7')
        self.assertEqual(self.name(['C', 'G'], 'C'), 'C5')
        self.assertEqual(self.name(['F', 'Ab', 'Db'], 'F'), 'Db/F')
        self.assertTrue(self.name(['C', 'Db', 'D', 'Eb', 'E', 'F'], 'C').startswith('?{'))

    def test_romans(self):
        """viio7 and V7/V in C minor."""
        k = ha.parse_key('C:minor')

        def roman(pcs, bass):
            """Roman numeral for equal weights on pcs."""
            w = [0.0] * 12
            for n in pcs:
                w[NOTE[n]] += 1.0
            return ha.analyse_roman(ha.match_chord(w, NOTE[bass], k), k)[0]
        self.assertEqual(roman(['B', 'D', 'F', 'Ab'], 'B'), 'viio7')
        self.assertEqual(roman(['D', 'F#', 'A', 'C'], 'D'), 'V7/V')
        self.assertEqual(roman(['F', 'Ab', 'C', 'Eb'], 'F'), 'iv7')
        self.assertEqual(roman(['Ab', 'C', 'Eb'], 'Ab'), 'bVI')

    def test_key_spelling(self):
        """C minor spells pitch classes with flats for b2/b3/b6/b7 and F# for #4."""
        k = ha.parse_key('C:minor')
        self.assertEqual([k.spell(pc) for pc in range(12)],
                         ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'])
        self.assertEqual(k.note(61), 'Db4')
        self.assertEqual(ha.parse_key('Eb:major').name, 'Eb major')


if __name__ == '__main__':
    unittest.main()
