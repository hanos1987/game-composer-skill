#!/usr/bin/env python3
# Unit tests for the cue catalog (tools/catalog.py).
#
# What it does: builds tiny MIDI files in a temp dir with midifile's writer (a C natural-minor
# melody with chords, an A major one, a 7/8 file at 90 bpm, a two-port file with programs, bank
# select and a drum note on channel 9 from a non-drum track, a crescendo that peaks in bar 6) and
# checks what measure reads from them; then checks sameness of a cue with itself, check on a
# plan-only candidate, check exit codes 0 / 1 / 2 on constructed catalogs, the lower REVISE bar
# for battle-type functions and --min-differing, family-root counting with revisions, stats on a
# 3-cue catalog, md (one table row per cue, director notes section), the note command and that
# unknown top-level keys survive a rewrite; stats, check and note on a copy of the shipped empty CATALOG.json
# template (and on a catalog file that does not exist yet). Only temp catalogs are used.
#
# How to run (from the toolkit root): python3 -m unittest tools/test_catalog.py -v

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

TOOLS = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(os.path.dirname(TOOLS), 'CATALOG.json')   # the shipped empty catalog
sys.path.insert(0, TOOLS)
import catalog  # noqa: E402
import midifile  # noqa: E402

DIV = 480


def note(ch, pitch, start, dur, vel=100):
    """Note-on and note-off events (tick, bytes) for one note; start and dur in beats."""
    on = int(round(start * DIV))
    off = int(round((start + dur) * DIV))
    return [(on, bytes([0x90 | ch, pitch, vel])), (off, bytes([0x80 | ch, pitch, 0]))]


def track(events, name=None, port=None):
    """An MTrk chunk from (tick, bytes) events; note-offs sort before note-ons on the same tick."""
    pre = []
    if name:
        pre.append((0, midifile.meta_bytes(0x03, name.encode())))
    if port is not None:
        pre.append((0, midifile.meta_bytes(0x21, bytes([port]))))

    def order(e):
        """Sort key: tick, then meta, controls, note-offs, note-ons."""
        tick, raw = e
        hi = raw[0] & 0xF0
        rank = 0 if raw[0] == 0xFF else 1 if hi in (0xB0, 0xC0) else 2 if hi == 0x80 else 3
        return (tick, rank)
    return midifile.make_track_chunk(pre + sorted(events, key=order))


def conductor(bpm=120, ts=None):
    """A conductor track with one tempo and an optional time signature (n, d)."""
    us = int(round(60000000 / bpm))
    ev = [(0, midifile.meta_bytes(0x51, us.to_bytes(3, 'big')))]
    if ts:
        n, d = ts
        ev.append((0, midifile.meta_bytes(0x58, bytes([n, d.bit_length() - 1, 24, 8]))))
    return track(ev, name='conductor')


def program(ch, prog, bank=None, tick=0):
    """Bank select (optional) and program change events on a channel."""
    ev = []
    if bank is not None:
        ev.append((tick, bytes([0xB0 | ch, 0, bank])))
    ev.append((tick, bytes([0xC0 | ch, prog])))
    return ev


def write(path, chunks):
    """Write a type 1 MIDI file."""
    midifile.write_smf(path, chunks, division=DIV, fmt=1)
    return path


def run(argv, with_err=False):
    """Run catalog.main with argv, capturing stdout (and stderr).

    Returns (exit code, stdout), or (exit code, stdout, stderr) when with_err is set. A
    SystemExit from argument parsing counts as its exit code.
    """
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = catalog.main(argv)
        except SystemExit as e:
            code = e.code
    return (code, out.getvalue(), err.getvalue()) if with_err else (code, out.getvalue())


def plan(cid, **described):
    """A plan-only entry (described fields, no MIDI)."""
    return {'id': cid, 'title': cid.title(), 'described': described}


BASE = dict(tonic='C', mode='minor', tempo_bpm=60, meter='4/4',
            families={'strings': 0.6, 'brass': 0.4}, lead_colors=['horn'],
            harmonic_tags=['neapolitan'], rhythm_tags=['heartbeat'], form_tags=['long-build'],
            shape_tag='arch', motif={'intervals': [7, 1, -9, 1]})


class MeasureTests(unittest.TestCase):
    """What measure reads from small constructed MIDI files."""

    @classmethod
    def setUpClass(cls):
        """Make a temp dir for the MIDI files."""
        cls.tmp = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        """Remove the temp dir."""
        shutil.rmtree(cls.tmp)

    def path(self, name):
        """A file path inside the temp dir."""
        return os.path.join(self.tmp, name)

    def test_c_minor(self):
        """A C natural-minor melody over i-iv-v-i chords reads as C minor."""
        mel = []
        scale = [60, 62, 63, 65, 67, 68, 70, 72, 70, 68, 67, 65, 63, 62, 60, 60]
        for i, p in enumerate(scale):
            mel += note(0, p + 12, i, 1)
        chords = []
        for bar, ch in enumerate([[48, 51, 55], [53, 56, 60], [55, 58, 62], [48, 51, 55]]):
            for p in ch:
                chords += note(1, p, bar * 4, 4)
        f = write(self.path('cmin.mid'), [conductor(), track(program(0, 73) + mel, 'Flute'),
                                          track(program(1, 48) + chords, 'Strings')])
        m = catalog.measure(f)
        self.assertEqual((m['key_estimate']['tonic'], m['key_estimate']['mode']), ('C', 'minor'))
        self.assertEqual(m['out_of_scale_share'], 0.0)
        self.assertEqual(m['bars'], 4)
        self.assertEqual(m['degree_hist'][0], max(m['degree_hist']))

    def test_a_major(self):
        """An A major melody over I-IV-V-I chords reads as A major."""
        mel = []
        scale = [69, 71, 73, 74, 76, 78, 80, 81, 80, 78, 76, 74, 73, 71, 69, 69]
        for i, p in enumerate(scale):
            mel += note(0, p, i, 1)
        chords = []
        for bar, ch in enumerate([[57, 61, 64], [50, 54, 57], [52, 56, 59], [57, 61, 64]]):
            for p in ch:
                chords += note(1, p, bar * 4, 4)
        f = write(self.path('amaj.mid'), [conductor(), track(mel, 'Piano'),
                                          track(chords, 'Piano LH')])
        m = catalog.measure(f)
        self.assertEqual((m['key_estimate']['tonic'], m['key_estimate']['mode']), ('A', 'major'))

    def test_tempo_and_seven_eight(self):
        """Tempo 90 and a 7/8 time signature give tempo_main 90, meter 7/8 and the right bars."""
        ev = []
        for i in range(21):              # 3 bars of 7 eighths
            ev += note(0, 60 + i % 5, i * 0.5, 0.5)
        f = write(self.path('seven.mid'), [conductor(90, (7, 8)), track(ev, 'Lead')])
        m = catalog.measure(f)
        self.assertEqual(m['tempo_main'], 90.0)
        self.assertEqual(m['meter_main'], '7/8')
        self.assertEqual(m['time_signatures'], [[1, '7/8']])
        self.assertEqual(m['meters'], ['7/8'])
        self.assertEqual(m['bars'], 3)
        self.assertAlmostEqual(m['duration_s'], 10.5 * 60 / 90, places=2)

    def test_programs_banks_ports_drums(self):
        """Programs and banks map per (port, channel); a channel-9 note on any track is drums."""
        t1 = track(program(0, 48) + note(0, 60, 0, 4) + note(0, 64, 4, 4), 'Strings', port=0)
        t2 = track(program(0, 56, bank=8) + note(0, 67, 0, 4) + note(0, 72, 4, 4), 'Brass',
                   port=1)
        # Flute track also carries a drum hit on channel 9.
        t3 = track(program(1, 73) + note(1, 79, 0, 8) + note(9, 36, 2, 0.25), 'Flute', port=0)
        # A program change for port 1 channel 2 in its own track sets the next track's sound.
        t4 = track(program(2, 40, tick=0), 'setup', port=1)
        t5 = track(note(2, 76, 0, 8), 'Violin', port=1)
        f = write(self.path('ports.mid'), [conductor(), t1, t2, t3, t4, t5])
        m = catalog.measure(f)
        self.assertEqual(m['ports'], [0, 1])
        self.assertEqual(m['channels_used'], 5)
        self.assertEqual(m['lines'], 5)
        self.assertEqual(set(m['families']), {'strings', 'brass', 'flutes', 'drums'})
        progs = {(p['bank'], p['program'], p['family']) for p in m['programs']}
        self.assertIn((8, 56, 'brass'), progs)
        self.assertIn((0, 48, 'strings'), progs)
        self.assertIn((0, 40, 'strings'), progs)
        self.assertIn((0, 73, 'flutes'), progs)
        drum = [p for p in m['programs'] if p['family'] == 'drums']
        self.assertEqual(len(drum), 1)
        self.assertTrue(drum[0]['name'].startswith('Drum kit'))
        self.assertGreater(m['drum_onsets_per_bar'], 0)

    def test_crescendo_peak(self):
        """A file whose velocity rises to bar 6 and falls after peaks at bar 6 with build_rho 1."""
        vels = [20, 35, 50, 70, 90, 127, 60, 30]
        ev = []
        for bar, v in enumerate(vels):
            for p in (48, 55, 60):
                ev += note(0, p, bar * 4, 4, v)
        f = write(self.path('cresc.mid'), [conductor(), track(ev, 'Pad')])
        m = catalog.measure(f)
        self.assertEqual(m['bars'], 8)
        self.assertEqual(m['peak_bar'], 6)
        self.assertEqual(m['build_rho'], 1.0)
        self.assertEqual(m['energy_db_per_bar'][5], 0.0)
        self.assertEqual(len(m['energy_shape16']), 16)
        self.assertEqual(max(m['energy_shape16']), 1.0)

    def test_lead_by_name_and_heuristic(self):
        """--lead picks the named track; without it the busy high monophonic line is chosen."""
        mel = []
        for i in range(32):
            mel += note(0, 72 + (i % 4), i * 0.5, 0.5)
        pad = []
        for bar in range(4):
            for p in (48, 52, 55):
                pad += note(1, p, bar * 4, 4)
        f = write(self.path('lead.mid'), [conductor(), track(program(0, 60) + mel, 'Horn'),
                                          track(program(1, 89) + pad, 'Pad')])
        m = catalog.measure(f)
        self.assertEqual(m['lead']['tracks'], ['Horn'])
        self.assertEqual(m['lead']['family'], 'brass')
        self.assertEqual(m['lead']['notes'], 32)
        m2 = catalog.measure(f, ['pad'])
        self.assertEqual(m2['lead']['tracks'], ['Pad'])


class SimilarityTests(unittest.TestCase):
    """Sameness scores, verdicts, family roots, stats, md and notes on temp catalogs."""

    def setUp(self):
        """Make a temp dir and a catalog path inside it."""
        self.tmp = tempfile.mkdtemp()
        self.cat = os.path.join(self.tmp, 'CATALOG.json')

    def tearDown(self):
        """Remove the temp dir."""
        shutil.rmtree(self.tmp)

    def write_catalog(self, cues, **extra):
        """Write a catalog JSON with the given cues and extra top-level keys."""
        data = {'version': 1, 'updated': '2026-01-01', 'cues': cues}
        data.update(extra)
        with open(self.cat, 'w', encoding='utf-8') as f:
            json.dump(data, f)

    def write_json(self, name, obj):
        """Write obj as JSON into the temp dir and return the path."""
        p = os.path.join(self.tmp, name)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(obj, f)
        return p

    def test_self_sameness_is_one(self):
        """A cue compared with itself scores 1.0 on every feature."""
        cue = plan('a', **BASE)
        tmp = tempfile.mkdtemp()
        try:
            ev = []
            for i in range(32):
                ev += note(0, 60 + (i * 3) % 12, i * 0.5, 0.5, 40 + i * 2)
            f = write(os.path.join(tmp, 'x.mid'), [conductor(), track(ev, 'Lead')])
            cue['measured'] = catalog.measure(f)
        finally:
            shutil.rmtree(tmp)
        s = catalog.sameness(cue, cue)
        self.assertEqual(s['score'], 1.0)
        self.assertEqual(set(s['features_used']), set(catalog.WEIGHTS))
        self.assertEqual(s['differing_big'], 0)

    def test_key_and_tempo_scores(self):
        """Relative keys score 0.5, parallel keys 0.6, double time half credit."""
        self.assertEqual(catalog.key_score((0, 'minor'), (3, 'major')), 0.5)
        self.assertEqual(catalog.key_score((0, 'minor'), (0, 'major')), 0.6)
        self.assertEqual(catalog.key_score((2, 'dorian'), (0, 'major')), 0.5)
        self.assertEqual(catalog.key_score((0, 'minor'), (2, 'minor')), 0.25)
        self.assertAlmostEqual(catalog.tempo_score(60, 120), 0.5)
        self.assertEqual(catalog.mode_family('harmonic minor'), 'minor')

    def test_plan_only_check(self):
        """check works on a plan with no MIDI and says so."""
        self.write_catalog([plan('a', **BASE)])
        cand = self.write_json('cand.json', plan('new', tonic='E', mode='lydian', tempo_bpm=150,
                                                 meter='7/8', families={'synth-lead': 1.0},
                                                 lead_colors=['square'], harmonic_tags=['quartal'],
                                                 rhythm_tags=['gallop'], form_tags=['rondo'],
                                                 shape_tag='stinger',
                                                 motif={'intervals': [-5, -5, 12]}))
        code, out = run(['--catalog', self.cat, 'check', cand])
        self.assertEqual(code, 0)
        self.assertIn('plan only', out)
        self.assertIn('verdict: PASS', out)

    def test_check_exit_codes(self):
        """Identical: FAIL (2); 3 big axes differ at 0.57: REVISE (1); all differ: PASS (0)."""
        self.write_catalog([plan('a', **BASE)])
        same = self.write_json('same.json', plan('b', **BASE))
        code, out = run(['--catalog', self.cat, 'check', same])
        self.assertEqual(code, 2, out)
        half = dict(BASE, tonic='F#', mode='major', tempo_bpm=160, families={'synth-lead': 1.0})
        code, out = run(['--catalog', self.cat, 'check', self.write_json('half.json',
                                                                          plan('c', **half))])
        self.assertEqual(code, 1, out)
        far = dict(tonic='F#', mode='major', tempo_bpm=160, meter='7/8',
                   families={'synth-lead': 1.0}, lead_colors=['square'],
                   harmonic_tags=['quartal'], rhythm_tags=['gallop'], form_tags=['rondo'],
                   shape_tag='stinger', motif={'intervals': [-5, -5, 12, 0]})
        code, out = run(['--catalog', self.cat, 'check', self.write_json('far.json',
                                                                         plan('d', **far))])
        self.assertEqual(code, 0, out)
        # --exclude leaves the only similar cue out, so the identical plan passes.
        code, out = run(['--catalog', self.cat, 'check', same, '--exclude', 'a'])
        self.assertEqual(code, 0, out)

    def test_battle_type_revise_rule(self):
        """Battle-type functions escape REVISE with 3 big axes differing; FAIL rules still hold."""
        self.write_catalog([plan('a', **BASE)])
        # Key, tempo and palette differ (3 big axes); form and motif differ too, so sameness
        # stays under the REVISE line.
        three = dict(BASE, tonic='F#', mode='major', tempo_bpm=160, families={'synth-lead': 1.0},
                     form_tags=['rondo'], motif={'intervals': [-5, -5, 12, 0]})
        s = catalog.sameness(plan('x', **three), plan('a', **BASE))
        self.assertEqual(s['differing_big'], 3)
        self.assertLess(s['score'], catalog.REVISE_SAMENESS)
        battle = self.write_json('battle.json', plan('b', function='battle', **three))
        report = os.path.join(self.tmp, 'report.json')
        code, out = run(['--catalog', self.cat, 'check', battle, '--json', report])
        self.assertEqual(code, 0, out)
        self.assertIn('verdict: PASS', out)
        self.assertIn('REVISE at 0.55 or fewer than 3 (lowered from 4 for battle-type function '
                      'battle)', out)
        with open(report, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['revise_min_differing'], 3)
        # The same cue as exploration music keeps the bar at 4.
        explore = self.write_json('explore.json', plan('e', function='exploration', **three))
        code, out = run(['--catalog', self.cat, 'check', explore])
        self.assertEqual(code, 1, out)
        self.assertIn('REVISE at 0.55 or fewer than 4\n', out)
        # --min-differing overrides the battle-type rule.
        code, out = run(['--catalog', self.cat, 'check', battle, '--min-differing', '4',
                         '--json', report])
        self.assertEqual(code, 1, out)
        self.assertIn('fewer than 4 (set by --min-differing)', out)
        with open(report, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['revise_min_differing'], 4)
        # Only 2 big axes differing is still FAIL for a battle cue, though sameness is under 0.70.
        two = dict(three, families=BASE['families'])
        s = catalog.sameness(plan('x', **two), plan('a', **BASE))
        self.assertEqual(s['differing_big'], 2)
        self.assertLess(s['score'], catalog.FAIL_SAMENESS)
        code, out = run(['--catalog', self.cat, 'check',
                         self.write_json('two.json', plan('t', function='battle', **two))])
        self.assertEqual(code, 2, out)

    def test_family_roots_ignore_revisions(self):
        """Revisions and arrangements share their root: they count once and never fail check."""
        cues = [plan('a', **BASE),
                dict(plan('a2', **BASE), relation={'type': 'revision', 'of': 'a'}),
                dict(plan('a3', **BASE), relation={'type': 'arrangement', 'of': 'a2'}),
                plan('b', **dict(BASE, tonic='D', mode='major'))]
        r = catalog.roots(cues)
        self.assertEqual(r['a3'], 'a')
        use, nroots = catalog.usage(cues)
        self.assertEqual(nroots, 2)
        self.assertEqual(len(use[('key', 'C minor')]), 1)
        self.assertEqual(len(use[('tempo band', '60-79')]), 2)
        # Cycles do not hang.
        loop = [dict(plan('x', **BASE), relation={'of': 'y'}),
                dict(plan('y', **BASE), relation={'of': 'x'})]
        self.assertEqual(len(set(catalog.roots(loop).values())), 1)
        self.write_catalog(cues[:3])
        cand = self.write_json('rev.json', dict(plan('a4', **BASE),
                                                relation={'type': 'revision', 'of': 'a3'}))
        code, out = run(['--catalog', self.cat, 'check', cand])
        self.assertEqual(code, 0, out)
        self.assertIn('relatives', out)
        self.assertIn('1.000 a:', out)

    def test_stats_three_cues(self):
        """stats on 3 cues: counts, pairs and never-used lists."""
        cues = [plan('a', **BASE),
                dict(plan('a2', **BASE), relation={'type': 'revision', 'of': 'a'}),
                plan('b', **dict(BASE, tonic='D', mode='major', tempo_bpm=140, meter='3/4'))]
        self.write_catalog(cues)
        out_json = os.path.join(self.tmp, 'stats.json')
        code, out = run(['--catalog', self.cat, 'stats', '--json', out_json])
        self.assertEqual(code, 0)
        with open(out_json, encoding='utf-8') as f:
            st = json.load(f)
        self.assertEqual(st['cues'], 3)
        self.assertEqual(st['roots'], 2)
        self.assertEqual(st['pairs']['unrelated'], 2)
        self.assertEqual(st['pairs']['related'], 1)
        self.assertEqual(st['pairs']['related_mean'], 1.0)
        self.assertEqual(st['distributions']['key'], {'C minor': 1, 'D major': 1})
        self.assertNotIn('C minor', st['never_used']['keys'])
        self.assertIn('A minor', st['never_used']['keys'])
        self.assertEqual(len(st['never_used']['keys']), 22)
        self.assertIn('7/8', st['never_used']['meters'])
        self.assertNotIn('arch', st['never_used']['shape_tags'])
        self.assertIn('unrelated pairs: 2', out)

    def test_md_rows_and_notes(self):
        """md writes one table row per cue; note appends and keeps unknown top-level keys."""
        self.write_catalog([plan('a', **BASE), plan('b', **dict(BASE, tonic='D'))],
                           extra_key={'keep': 'me'})
        code, out = run(['--catalog', self.cat, 'md'])
        self.assertEqual(code, 0)
        md_file = os.path.join(self.tmp, 'CATALOG.md')
        with open(md_file, encoding='utf-8') as f:
            md = f.read()
        first, second = md.splitlines()[:2]
        self.assertEqual(first, '# Cue catalog')
        self.assertTrue(second.startswith('Generated by tools/catalog.py'))
        self.assertIn('| a | A |', md)
        self.assertIn('| b | B |', md)
        rows = [ln for ln in md.splitlines() if ln.startswith('| a |') or ln.startswith('| b |')]
        self.assertEqual(len(rows), 2)

        run(['--catalog', self.cat, 'note', 'Too slow again.', '--cue', 'a',
             '--takeaway', 'pick a faster tempo', '--date', '2026-11-01'])
        run(['--catalog', self.cat, 'note', 'Love the horn.', '--date', '2026-11-10'])
        with open(self.cat, encoding='utf-8') as f:
            data = json.load(f)
        self.assertEqual(data['extra_key'], {'keep': 'me'})
        self.assertEqual(len(data['director_notes']), 2)
        self.assertEqual(data['director_notes'][0]['cue'], 'a')
        with open(md_file, encoding='utf-8') as f:
            md = f.read()
        sec = md.index('## What the director has said (director notes)')
        self.assertLess(sec, md.index('## How alike they are'))
        self.assertLess(md.index('Love the horn.'), md.index('Too slow again.'))
        self.assertIn('2026-11-01, a: "Too slow again." → pick a faster tempo', md)

        # refresh and add keep unknown keys and the notes; check prints them under Remember.
        run(['--catalog', self.cat, 'refresh'])
        ev = []
        for i in range(8):
            ev += note(0, 64 + i, i, 1)
        f = write(os.path.join(self.tmp, 'c.mid'), [conductor(), track(ev, 'Lead')])
        entry = self.write_json('c.json', dict(plan('c', **dict(BASE, tonic='E')), midi=f,
                                               custom_field=[1, 2]))
        code, out = run(['--catalog', self.cat, 'add', entry])
        self.assertEqual(code, 0, out)
        with open(self.cat, encoding='utf-8') as f:
            data = json.load(f)
        self.assertEqual(data['extra_key'], {'keep': 'me'})
        self.assertEqual(len(data['director_notes']), 2)
        self.assertEqual([c['id'] for c in data['cues']], ['a', 'b', 'c'])
        self.assertEqual(data['cues'][2]['custom_field'], [1, 2])
        self.assertEqual(list(data)[:4], ['version', 'updated', 'director_notes', 'cues'])
        code, out = run(['--catalog', self.cat, 'check', entry])
        self.assertIn('Remember:', out)
        self.assertLess(out.index('Love the horn.'), out.index('Too slow again.'))

    def test_add_measures_midi_and_replaces(self):
        """add measures an entry's MIDI and replaces a cue with the same id."""
        ev = []
        for i in range(16):
            ev += note(0, 60 + i % 7, i, 1)
        f = write(os.path.join(self.tmp, 'x.mid'), [conductor(100), track(ev, 'Lead')])
        e = self.write_json('e.json', {'id': 'x', 'title': 'X', 'midi': f})
        run(['--catalog', self.cat, 'add', e])
        run(['--catalog', self.cat, 'add', self.write_json('e2.json', {'id': 'x', 'title': 'X2',
                                                                      'midi': f})])
        with open(self.cat, encoding='utf-8') as fh:
            data = json.load(fh)
        self.assertEqual(len(data['cues']), 1)
        self.assertEqual(data['cues'][0]['title'], 'X2')
        self.assertEqual(data['cues'][0]['measured']['tempo_main'], 100.0)
        # A .mid candidate that is a catalog cue's file is that cue and skips itself.
        code, out = run(['--catalog', self.cat, 'check', f])
        self.assertEqual(code, 0, out)
        self.assertIn('candidate x', out)


class EmptyCatalogTests(unittest.TestCase):
    """A new toolkit starts from an empty catalog: stats, check and note all work on it."""

    def setUp(self):
        """A temp copy of the shipped template (or the same empty catalog when the template is not there)."""
        self.tmp = tempfile.mkdtemp()
        self.cat = os.path.join(self.tmp, 'CATALOG.json')
        if os.path.isfile(TEMPLATE):
            shutil.copy(TEMPLATE, self.cat)
        else:
            with open(self.cat, 'w', encoding='utf-8') as f:
                json.dump({'version': 1, 'updated': None, 'director_notes': [], 'cues': []}, f)

    def tearDown(self):
        """Remove the temp dir."""
        shutil.rmtree(self.tmp)

    @unittest.skipUnless(os.path.isfile(TEMPLATE), 'the CATALOG.json template is not beside tools/')
    def test_template_is_empty(self):
        """The shipped template has the four top-level keys and no notes or cues."""
        with open(TEMPLATE, encoding='utf-8') as f:
            data = json.load(f)
        self.assertEqual(list(data), ['version', 'updated', 'director_notes', 'cues'])
        self.assertEqual((data['version'], data['director_notes'], data['cues']), (1, [], []))

    def test_stats_check_note(self):
        """stats prints 0 cues, check of a plan and of a MIDI passes with nothing to compare, note adds one note."""
        code, out = run(['--catalog', self.cat, 'stats'])
        self.assertEqual(code, 0, out)
        self.assertIn('0 cues', out)
        p = os.path.join(self.tmp, 'plan.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(plan('first', **BASE), f)
        code, out = run(['--catalog', self.cat, 'check', p])
        self.assertEqual(code, 0, out)
        mid = write(os.path.join(self.tmp, 'first.mid'), [
            conductor(100, (4, 4)),
            track(program(0, 48) + [e for i, k in enumerate((60, 63, 67, 72)) for e in note(0, k, i, 1)],
                  name='Strings')])
        code, out = run(['--catalog', self.cat, 'check', mid])
        self.assertEqual(code, 0, out)
        code, out = run(['--catalog', self.cat, 'note', 'Warmer strings, please', '--takeaway', 'softer attack'])
        self.assertEqual(code, 0, out)
        with open(self.cat, encoding='utf-8') as f:
            data = json.load(f)
        self.assertEqual([n['note'] for n in data['director_notes']], ['Warmer strings, please'])
        self.assertEqual(data['cues'], [])
        with open(os.path.join(self.tmp, 'CATALOG.md'), encoding='utf-8') as f:
            self.assertIn('Warmer strings, please', f.read())

    def test_missing_catalog_file(self):
        """A catalog path that does not exist yet reads as empty."""
        code, out = run(['--catalog', os.path.join(self.tmp, 'none', 'CATALOG.json'), 'stats'])
        self.assertEqual(code, 0, out)
        self.assertIn('0 cues', out)


class ErrorTests(unittest.TestCase):
    """Plans whose MIDI is not written yet, and input errors (always exit 3, one line)."""

    def setUp(self):
        """Make a temp dir with a one-cue catalog."""
        self.tmp = tempfile.mkdtemp()
        self.cat = os.path.join(self.tmp, 'CATALOG.json')
        with open(self.cat, 'w', encoding='utf-8') as f:
            json.dump({'version': 1, 'cues': [plan('a', **BASE)]}, f)

    def tearDown(self):
        """Remove the temp dir."""
        shutil.rmtree(self.tmp)

    def path(self, name, text=None):
        """A path in the temp dir, written with text when given."""
        p = os.path.join(self.tmp, name)
        if text is not None:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        return p

    def assert_error(self, argv):
        """argv exits 3 with a one-line message on stderr and no traceback. Returns stderr."""
        code, out, err = run(['--catalog', self.cat] + argv, with_err=True)
        self.assertEqual(code, catalog.ERROR_EXIT, out + err)
        lines = [ln for ln in err.splitlines() if ln.startswith('error:')]
        self.assertEqual(len(lines), 1, err)
        self.assertNotIn('Traceback', err)
        return err

    def test_plan_with_unwritten_midi(self):
        """A plan naming a MIDI that does not exist yet is checked as a plan, not an error."""
        far = dict(tonic='F#', mode='major', tempo_bpm=160, meter='7/8',
                   families={'synth-lead': 1.0}, lead_colors=['square'],
                   harmonic_tags=['quartal'], rhythm_tags=['gallop'], form_tags=['rondo'],
                   shape_tag='stinger')
        p = self.path('plan.json', json.dumps(dict(plan('n', **far),
                                                   midi='not-yet/n_cue.mid')))
        code, out = run(['--catalog', self.cat, 'check', p])
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[0], 'midi not written yet (not-yet/n_cue.mid); '
                                              'comparing the described fields only')
        self.assertIn('plan only', out)

    def test_input_errors_exit_3(self):
        """Missing files, bad JSON, unknown ids, add without MIDI and bad arguments exit 3."""
        good = self.path('good.json', json.dumps(plan('g', **BASE)))
        self.assert_error(['check', good, '--midi', self.path('missing.mid')])
        self.assert_error(['check', self.path('nope.json')])
        self.assert_error(['check', self.path('nope.mid')])
        self.assert_error(['check', self.path('bad.json', '{"id": ')])
        self.assert_error(['check', good, '--exclude', 'zzz'])
        self.assert_error(['check', good, '--min-differing', '2'])
        self.assert_error(['check', good, '--min-differing', '9'])
        self.assert_error(['check', good, '--min-differing', 'four'])
        self.assert_error(['measure', self.path('nope.mid')])
        self.assert_error(['add', good])
        self.assert_error(['add', self.path('nomidi.json', json.dumps(
            dict(plan('h', **BASE), midi='missing/h.mid')))])
        self.assert_error(['add', self.path('noid.json', '{"title": "x"}')])
        self.assert_error(['note', 'hello', '--cue', 'zzz'])
        self.assert_error(['note', 'hello', '--date', '17/11/2026'])
        self.assert_error(['frobnicate'])
        self.assert_error(['check'])
        bad_cat = self.path('badcat.json', 'not json')
        code, out, err = run(['--catalog', bad_cat, 'stats'], with_err=True)
        self.assertEqual(code, catalog.ERROR_EXIT)
        # The failed adds and notes wrote nothing.
        with open(self.cat, encoding='utf-8') as f:
            data = json.load(f)
        self.assertEqual([c['id'] for c in data['cues']], ['a'])
        self.assertNotIn('director_notes', data)
        self.assertFalse(os.path.exists(self.path('CATALOG.md')))


if __name__ == '__main__':
    unittest.main()
