#!/usr/bin/env python3
# Bar-by-bar harmonic audit of a MIDI score: the chords, the key, and the clashes an ear notices.
#
# What it does: reads every pitched note (drums on channel index 9, percussive and SFX programs 112-127
# and --exclude tracks are left out; programs are followed per port and channel over time), cuts legato
# tails of up to 1/8 beat that run into the next note of the same line, and slices the piece per beat
# (dotted quarter in 6/8, 9/8, 12/8), half bar or bar. For each slice it prints the bass, the melody,
# the duration-weighted pitch classes, the best-matching chord ("Fm7", "Db/F", or "?" when no template
# covers 60% of the weight), a roman numeral in the key (bII6, Ger+6, V/V, "chromatic" ...) and
# whether the chord is diatonic. Then it raises flags with bar, beat, tracks, notes and a reason:
# UNRESOLVED-NCT (melody non-chord tone on a strong beat that does not step to a chord tone within a
# beat), EXPOSED-CLASH (melody or bass a semitone / major 7th / minor 9th from another note and not
# resolved within a beat), DOUBLING-CLASH (two lines that double each other in unison or octaves for
# most of a 4-bar window sound a second apart, e.g. one copy ornamented and the other plain),
# CROSS-RELATION, LOW-MUD, PARALLEL (5ths or octaves between bass and melody, informational), and per
# phrase SURPRISE-BUDGET, NO-BACKBONE and ODD-PROGRESSION. A summary counts the flags, lists the 10
# worst moments and the share of diatonic slices. --json writes all of it. The key is given with
# --key or estimated with the Krumhansl-Kessler profiles.
#
# How to run: python3 tools/harmony_audit.py MIDI [--key C:minor] [--melody NAME,NAME] [--bass NAME]
#             [--exclude NAME,NAME] [--grid beat|half|bar] [--bars A-B] [--phrase 4] [--json OUT]
#             [--only-flags]

import argparse
import bisect
import json
import math
import os
import re
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midifile  # noqa: E402

DRUM_CH = 9                 # GM percussion channel (0-based)
SFX_PROGRAMS = range(112, 128)   # percussive and sound-effect programs (taiko 116, reverse cymbal 119)
PAD_PROGRAMS = range(88, 96)     # GM synth pads, never picked as melody by default
MONO_SHARE = 0.85           # a line is mostly monophonic when 85% of its notes overlap no other note
SOUND_FRAC = 1 / 8          # a note counts in a slice, and overlaps count, from 1/8 beat
DOUBLING_FRAC = 1 / 16      # a doubling clash counts from 1/16 beat (ornaments are short)
LEGATO_FRAC = 1 / 8         # legato tails up to 1/8 beat into the next note of a line are cut
LOW_C4 = 60                 # pitches below C4 get extra weight in the pitch-class profile
LOW_WEIGHT = 1.5
OFF_PENALTY = 0.6           # chord score = weight on chord tones - 0.6 x weight off them
BASS_BONUS = 0.05           # share of the slice weight added when the chord root is the bass
MIN_COVER = 0.6             # below this share on chord tones the chord prints as "?"
SIG_SHARE = 0.08            # a pitch class belongs to the slice's set from 8% of its weight
PRESENT_SHARE = 0.03        # a template needs each tone (a perfect 5th may be missing) at 3% of the weight
DOUBLING_SHARE = 0.6        # unison/octave share of shared time that makes two lines a doubling pair
DOUBLING_BARS = 4           # window for the doubling test
DOUBLING_MIN_BEATS = 2.0    # shared sounding time a window needs before it can count as doubling
DOUBLING_MIN_PCS = 3        # ... and the unison/octave stretches must move through 3 pitch classes
DOUBLING_ISLAND_BEATS = 2.0 # a doubling clash needs unison/octaves within 2 beats before and after it
DOUBLING_WEIGHT = 2.0       # doubling clashes rank double: a line disagreeing with its copy is rarely meant
SEVERITY_CAP_BEATS = 4.0    # a clash's length counts up to 4 beats in its severity
KEY_CAP_BEATS = 8.0         # a note adds at most 8 beats to the key estimate

LETTERS = 'CDEFGAB'
NATURAL = [0, 2, 4, 5, 7, 9, 11]           # pitch class of each letter
MAJOR_STEPS = NATURAL                      # the major scale, for numeral accidentals
CHROMATIC_LETTER = [0, 1, 1, 2, 2, 3, 3, 4, 5, 5, 6, 6]   # letter offset of non-scale degrees (b2 b3 #4 b6 b7)
ACCIDENTALS = {-2: 'bb', -1: 'b', 0: '', 1: '#', 2: '##'}
SHARP_NAMES = midifile.NOTE_NAMES
MAJOR_KEY_NAMES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
MINOR_KEY_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'G#', 'A', 'Bb', 'B']

MODES = {
    'major': [0, 2, 4, 5, 7, 9, 11], 'minor': [0, 2, 3, 5, 7, 8, 10],
    'dorian': [0, 2, 3, 5, 7, 9, 10], 'phrygian': [0, 1, 3, 5, 7, 8, 10],
    'lydian': [0, 2, 4, 6, 7, 9, 11], 'mixolydian': [0, 2, 4, 5, 7, 9, 10],
    'locrian': [0, 1, 3, 5, 6, 8, 10], 'harmonic-minor': [0, 2, 3, 5, 7, 8, 11],
}
MODE_ALIASES = {'ionian': 'major', 'aeolian': 'minor', 'harmonic': 'harmonic-minor',
                'harmonicminor': 'harmonic-minor', 'harmonic_minor': 'harmonic-minor'}
MINOR_LIKE = ('minor', 'harmonic-minor')
MODAL = ('dorian', 'phrygian', 'lydian', 'mixolydian', 'locrian')

# Krumhansl-Kessler key profiles, tonic first.
KK_MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KK_MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]

# quality, intervals above the root, chord-name suffix, roman suffix, lowercase numeral
TEMPLATES = [
    ('power', (0, 7), '5', '5', False),
    ('major', (0, 4, 7), '', '', False),
    ('minor', (0, 3, 7), 'm', '', True),
    ('dim', (0, 3, 6), 'dim', 'o', True),
    ('aug', (0, 4, 8), 'aug', '+', False),
    ('sus2', (0, 2, 7), 'sus2', 'sus2', False),
    ('sus4', (0, 5, 7), 'sus4', 'sus4', False),
    ('dom7', (0, 4, 7, 10), '7', '7', False),
    ('maj7', (0, 4, 7, 11), 'maj7', 'maj7', False),
    ('min7', (0, 3, 7, 10), 'm7', '7', True),
    ('hdim7', (0, 3, 6, 10), 'm7b5', 'ø7', True),
    ('dim7', (0, 3, 6, 9), 'dim7', 'o7', True),
    ('minmaj7', (0, 3, 7, 11), 'm(maj7)', '(maj7)', True),
    ('add9', (0, 2, 4, 7), 'add9', 'add9', False),
    ('madd9', (0, 2, 3, 7), 'm(add9)', 'add9', True),
    ('six', (0, 4, 7, 9), '6', 'add6', False),
    ('min6', (0, 3, 7, 9), 'm6', 'add6', True),
    ('dom7b9', (0, 4, 7, 10, 1), '7(b9)', '7(b9)', False),   # beyond the basic list: V7(b9) is common in minor
]
TEMPLATE = {t[0]: t for t in TEMPLATES}
SEVENTHS = ('dom7', 'maj7', 'min7', 'hdim7', 'dim7', 'minmaj7', 'dom7b9')
NO_FIGURE = ('power', 'sus2', 'sus4', 'add9', 'madd9', 'six', 'min6')
MAJORISH = ('major', 'maj7', 'add9', 'six', 'power')
MINORISH = ('minor', 'min7', 'madd9', 'min6', 'power')

# Lowest allowed lower pitch per interval (semitones) before LOW-MUD flags it.
MUD_LIMITS = {1: 52, 2: 51, 3: 48, 4: 46, 5: 45, 6: 47, 7: 34, 8: 41, 9: 41, 10: 41, 11: 41}

FLAG_CODES = {'UNRESOLVED-NCT': 'NCT', 'EXPOSED-CLASH': 'CLASH', 'DOUBLING-CLASH': 'DBL',
              'CROSS-RELATION': 'XREL', 'LOW-MUD': 'MUD', 'PARALLEL': 'PAR',
              'SURPRISE-BUDGET': 'SURP', 'NO-BACKBONE': 'NOBB', 'ODD-PROGRESSION': 'ODD'}
FLAG_ORDER = list(FLAG_CODES)
WORST_RANK = {'EXPOSED-CLASH': 0, 'DOUBLING-CLASH': 0, 'UNRESOLVED-NCT': 1}

SIMPLE_INTERVALS = ['unison', 'minor 2nd', 'major 2nd', 'minor 3rd', 'major 3rd', 'perfect 4th',
                    'tritone', 'perfect 5th', 'minor 6th', 'major 6th', 'minor 7th', 'major 7th']
COMPOUND_INTERVALS = ['octave', 'minor 9th', 'major 9th', 'minor 10th', 'major 10th', '11th',
                      'augmented 11th', '12th', 'minor 13th', 'major 13th', 'minor 14th', 'major 14th']


# ---------------------------------------------------------------------------------------------
# Keys and spelling


@dataclass
class Key:
    """A key: tonic pitch class, mode, the tonic's letter (0 = C) and where it came from."""
    tonic: int
    mode: str
    letter: int
    source: str = 'given'

    @property
    def steps(self):
        """The mode's scale as semitones above the tonic."""
        return MODES[self.mode]

    @property
    def allowed(self):
        """Degrees (semitones above the tonic) that count as diatonic; minor adds raised 6th and 7th."""
        deg = set(self.steps)
        if self.mode in MINOR_LIKE:
            deg |= {9, 11}
        return deg

    def degree(self, pc):
        """Semitones of a pitch class above the tonic."""
        return (pc - self.tonic) % 12

    def letter_offset(self, deg):
        """Letter steps above the tonic letter for a degree: its scale position, or b2/b3/#4/b6/b7."""
        if deg in self.steps:
            return self.steps.index(deg)
        return CHROMATIC_LETTER[deg]

    def letter_of(self, pc):
        """Letter index (0 = C) that this key spells a pitch class with."""
        return (self.letter + self.letter_offset(self.degree(pc))) % 7

    def spell_acc(self, pc):
        """(name, accidental offset) of a pitch class spelled in this key, e.g. (Db, -1)."""
        letter = self.letter_of(pc)
        acc = (pc - NATURAL[letter] + 6) % 12 - 6
        if acc not in ACCIDENTALS:
            return SHARP_NAMES[pc], 0
        return LETTERS[letter] + ACCIDENTALS[acc], acc

    def spell(self, pc):
        """Name of a pitch class in this key, e.g. 1 -> Db in C minor."""
        return self.spell_acc(pc % 12)[0]

    def note(self, pitch):
        """Name and octave of a MIDI pitch in this key, e.g. 61 -> Db4 in C minor."""
        name, acc = self.spell_acc(pitch % 12)
        return f'{name}{(pitch - acc) // 12 - 1}'

    @property
    def name(self):
        """The key as text, e.g. 'C minor'."""
        return f'{LETTERS[self.letter]}{ACCIDENTALS[(self.tonic - NATURAL[self.letter] + 6) % 12 - 6]} {self.mode}'


def parse_key(text):
    """Parse 'C:minor', 'Eb:major', 'F#:dorian' ... into a Key."""
    m = re.fullmatch(r'\s*([A-Ga-g])([#b]{0,2})\s*:\s*([A-Za-z_-]+)\s*', text)
    if not m:
        raise SystemExit(f'--key {text!r}: use TONIC:MODE, e.g. C:minor or Eb:major')
    letter = LETTERS.index(m.group(1).upper())
    acc = m.group(2).count('#') - m.group(2).count('b')
    mode = m.group(3).lower()
    mode = MODE_ALIASES.get(mode, mode)
    if mode not in MODES:
        raise SystemExit(f'--key {text!r}: mode must be one of {", ".join(MODES)}')
    return Key((NATURAL[letter] + acc) % 12, mode, letter, 'given')


def key_from_name(name, mode, source):
    """Build a Key from a conventional tonic name such as 'Eb' or 'F#'."""
    k = parse_key(f'{name}:{mode}')
    k.source = source
    return k


def pearson(a, b):
    """Pearson correlation of two equal-length lists (0.0 when one is flat)."""
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def estimate_key(hist):
    """Rank all 24 major and minor keys against a pitch-class histogram. Returns [(r, Key), ...]."""
    out = []
    for tonic in range(12):
        rot = [hist[(tonic + i) % 12] for i in range(12)]
        out.append((pearson(rot, KK_MAJOR), key_from_name(MAJOR_KEY_NAMES[tonic], 'major', 'estimated')))
        out.append((pearson(rot, KK_MINOR), key_from_name(MINOR_KEY_NAMES[tonic], 'minor', 'estimated')))
    out.sort(key=lambda x: -x[0])
    return out


def interval_name(semis):
    """Plain name of an interval in semitones, e.g. 13 -> minor 9th."""
    s = abs(semis)
    octs, simple = divmod(s, 12)
    if octs == 0:
        return SIMPLE_INTERVALS[simple]
    if octs == 1:
        return COMPOUND_INTERVALS[simple]
    if simple == 0:
        return f'{octs} octaves'
    return f'{SIMPLE_INTERVALS[simple]} + {octs} octaves'


# ---------------------------------------------------------------------------------------------
# Reading the score


@dataclass
class PNote:
    """A pitched note in ticks. end is after the legato trim, raw_end as written."""
    start: int
    end: float
    pitch: int
    vel: int
    line: int
    raw_end: int = 0


@dataclass
class Bar:
    """One bar: number, start and end tick, meter, beat length in ticks and beats per bar."""
    number: int
    start: float
    end: float
    num: int
    den: int
    beat: float
    beats: int


class Seg:
    """A stretch of one voice (melody, bass or a line's strand): start, end, pitch and its note."""
    __slots__ = ('start', 'end', 'pitch', 'note')

    def __init__(self, start, end, pitch, note):
        """Make a segment."""
        self.start, self.end, self.pitch, self.note = start, end, pitch, note


def beat_info(num, den, division):
    """(beat ticks, beats per bar) of a meter; 6/8, 9/8 and 12/8 beat in dotted quarters."""
    unit = division * 4 / den
    if den == 8 and num in (6, 9, 12):
        return unit * 3, num // 3
    return unit, num


def make_bars(sigs, division, end_tick):
    """Bar list from time signatures [(tick, num, den)] up to the bar holding end_tick."""
    sigs = sorted(dict((t, (n, d)) for t, n, d in sigs).items())
    if not sigs or sigs[0][0] > 0:
        sigs.insert(0, (0, (4, 4)))
    ticks = [t for t, _ in sigs]
    bars = []
    tick = 0.0
    while tick < end_tick:
        i = bisect.bisect_right(ticks, tick) - 1
        num, den = sigs[i][1]
        length = num * division * 4 / den
        end = tick + length
        if i + 1 < len(sigs) and sigs[i + 1][0] < end:
            end = sigs[i + 1][0]
        beat, beats = beat_info(num, den, division)
        bars.append(Bar(len(bars) + 1, tick, end, num, den, beat, beats))
        tick = end
    return bars


def match_names(names, lines):
    """Line ids whose track name matches one of names (exact first, else substring, any case).

    Returns (set of ids, names that matched nothing).
    """
    ids, missing = set(), []
    for name in names:
        low = name.strip().lower()
        if not low:
            continue
        hit = {ln['id'] for ln in lines if ln['track_name'].lower() == low}
        if not hit:
            hit = {ln['id'] for ln in lines if low in ln['track_name'].lower()}
        if not hit:
            missing.append(name.strip())
        ids |= hit
    return ids, missing


def read_score(path, exclude):
    """Parse a MIDI file into pitched notes, lines, bars, markers and what was left out.

    exclude is a list of track names. Ports (FF 21), time signatures (FF 58) and program changes are
    read from the raw events, so a line's program is known at every note.
    """
    mid = midifile.parse(path)
    progs = {}          # (port, ch) -> [(tick, program)]
    sigs = []
    raw = []            # (track, port, ch, pitch, on, off, vel)
    for t in mid.tracks:
        port = next((e.data[0] for e in t.events if e.kind == 'meta' and e.meta == 0x21 and e.data), 0)
        open_notes = {}
        last_tick = t.events[-1].tick if t.events else 0
        for e in t.events:
            if e.kind == 'meta':
                if e.meta == 0x21 and e.data:
                    port = e.data[0]
                elif e.meta == 0x58 and len(e.data) >= 2:
                    sigs.append((e.tick, e.data[0], 2 ** e.data[1]))
            elif e.kind == 'program':
                progs.setdefault((port, e.ch), []).append((e.tick, e.d1))
            elif e.kind == 'note_on':
                open_notes.setdefault((port, e.ch, e.d1), []).append((e.tick, e.d2))
            elif e.kind == 'note_off':
                starts = open_notes.get((port, e.ch, e.d1))
                if starts:
                    on, vel = starts.pop(0)
                    raw.append((t.index, port, e.ch, e.d1, on, e.tick, vel))
        for (p, ch, pitch), starts in open_notes.items():
            for on, vel in starts:
                raw.append((t.index, p, ch, pitch, on, last_tick, vel))
    for v in progs.values():
        v.sort(key=lambda x: x[0])

    def program_at(port, ch, tick):
        """Program sounding on (port, ch) at a tick (0 before any program change)."""
        lst = progs.get((port, ch), [])
        i = bisect.bisect_right([x[0] for x in lst], tick) - 1
        return lst[i][1] if i >= 0 else 0

    names = {t.index: t.name for t in mid.tracks}
    excl_ids = set()
    if exclude:
        fake = [{'id': t.index, 'track_name': t.name} for t in mid.tracks]
        excl_ids, missing = match_names(exclude, fake)
        for m in missing:
            print(f'note: --exclude {m!r} matches no track')
    left_out = {'drums': set(), 'sfx': set(), 'excluded': set()}
    line_keys = {}
    notes = []
    for ti, port, ch, pitch, on, off, vel in sorted(raw, key=lambda r: (r[4], r[3])):
        prog = program_at(port, ch, on)
        if ch == DRUM_CH:
            left_out['drums'].add(names[ti])
            continue
        if prog in SFX_PROGRAMS:
            left_out['sfx'].add(f'{names[ti]} ({prog})')
            continue
        if ti in excl_ids:
            left_out['excluded'].add(names[ti])
            continue
        key = (ti, port, ch)
        if key not in line_keys:
            line_keys[key] = {'key': key, 'track': ti, 'port': port, 'ch': ch,
                              'track_name': names[ti], 'program': prog}
        notes.append(PNote(on, max(off, on + 1), pitch, vel, key, max(off, on + 1)))
    lines = [line_keys[k] for k in sorted(line_keys)]
    per_track = {}
    for ln in lines:
        per_track[ln['track']] = per_track.get(ln['track'], 0) + 1
    for i, ln in enumerate(lines):
        ln['id'] = i
        ln['name'] = ln['track_name'] + (f' (port {ln["port"]} ch {ln["ch"]})'
                                         if per_track[ln['track']] > 1 else '')
    idx = {ln['key']: ln['id'] for ln in lines}
    for n in notes:
        n.line = idx[n.line]
    end_tick = max((n.raw_end for n in notes), default=0)
    bars = make_bars(sigs, mid.division, end_tick)
    markers = [(mk.tick, mk.text) for mk in mid.markers]
    return {'path': path, 'division': mid.division, 'notes': notes, 'lines': lines, 'bars': bars,
            'markers': markers, 'left_out': left_out, 'sigs': sigs}


# ---------------------------------------------------------------------------------------------
# Score helpers


class Grid:
    """Bar lookup for ticks: which bar, the beat length there, and bar.beat positions."""

    def __init__(self, bars):
        """Index the bars by start tick."""
        self.bars = bars
        self.starts = [b.start for b in bars]

    def bar_at(self, tick):
        """The bar holding a tick (the last bar for ticks past the end)."""
        i = bisect.bisect_right(self.starts, tick) - 1
        return self.bars[min(max(i, 0), len(self.bars) - 1)]

    def beat(self, tick):
        """Beat length in ticks at a tick."""
        return self.bar_at(tick).beat

    def pos(self, tick):
        """(bar number, beat position from 1) of a tick, the beat rounded to 2 decimals."""
        b = self.bar_at(tick)
        beat = round((tick - b.start) / b.beat + 1, 2)
        if beat >= b.beats + 1 and b.number < len(self.bars):
            return b.number + 1, 1.0     # a few ticks before the next bar line
        return b.number, beat


def fmt_beat(x):
    """A beat position as text: 3 -> '3', 2.5 -> '2.5'."""
    return f'{x:g}' if abs(x - round(x)) > 1e-6 else str(int(round(x)))


def trim_legato(by_line, grid):
    """Cut each note's legato tail where the next note of its line starts up to 1/8 beat before its end."""
    for notes in by_line.values():
        starts = [n.start for n in notes]
        for n in notes:
            lim = grid.beat(n.start) * LEGATO_FRAC
            lo = bisect.bisect_left(starts, n.end - lim)
            hi = bisect.bisect_left(starts, n.end)
            mid = n.start + (n.raw_end - n.start) / 2
            cut = [starts[k] for k in range(lo, hi) if starts[k] > mid]
            if cut:
                n.end = min(cut)


def mostly_mono(notes, grid):
    """True when 85% of a line's notes overlap no other note of the line by more than 1/8 beat."""
    if not notes:
        return False
    hit = [False] * len(notes)
    for i, a in enumerate(notes):
        lim = grid.beat(a.start) * SOUND_FRAC
        for j in range(i + 1, len(notes)):
            b = notes[j]
            if b.start >= a.end:
                break
            if min(a.end, b.end) - b.start > lim:
                hit[i] = hit[j] = True
    return hit.count(False) >= MONO_SHARE * len(notes)


def build_series(notes, pick):
    """One voice through a set of notes: at each moment the 'high', 'low' or 'latest' note.

    Returns a list of Seg, merged where the same note (or the same pitch without a new onset)
    continues.
    """
    if not notes:
        return []
    order = sorted(notes, key=lambda n: n.start)
    points = sorted({n.start for n in notes} | {n.end for n in notes})
    if pick == 'high':
        choose = lambda act: max(act, key=lambda n: (n.pitch, -n.start))  # noqa: E731
    elif pick == 'low':
        choose = lambda act: min(act, key=lambda n: (n.pitch, n.start))  # noqa: E731
    else:
        choose = lambda act: max(act, key=lambda n: (n.start, n.pitch))  # noqa: E731
    segs, active, i = [], [], 0
    for a, b in zip(points, points[1:]):
        while i < len(order) and order[i].start <= a:
            active.append(order[i])
            i += 1
        active = [n for n in active if n.end > a]
        if not active:
            continue
        n = choose(active)
        last = segs[-1] if segs else None
        if last and last.end == a and last.pitch == n.pitch and (last.note is n or n.start < a):
            last.end = b
        else:
            segs.append(Seg(a, b, n.pitch, n))
    return segs


class Series:
    """A voice (list of Seg) with lookups by time."""

    def __init__(self, segs):
        """Index the segments by start."""
        self.segs = segs
        self.starts = [s.start for s in segs]

    def at(self, tick):
        """Index of the segment sounding at a tick, or None."""
        i = bisect.bisect_right(self.starts, tick) - 1
        if i >= 0 and self.segs[i].end > tick:
            return i
        return None

    def within(self, s, e):
        """Segments overlapping the span s..e, in order."""
        i = max(bisect.bisect_right(self.starts, s) - 1, 0)
        out = []
        while i < len(self.segs) and self.segs[i].start < e:
            if self.segs[i].end > s:
                out.append(self.segs[i])
            i += 1
        return out

    def has_pitch(self, pitch, s, e):
        """True when the voice sounds this pitch somewhere in s..e."""
        return any(g.pitch == pitch for g in self.within(s, e))


# ---------------------------------------------------------------------------------------------
# Chords and roman numerals


@dataclass
class Chord:
    """Best chord of a slice. root and quality are None for '?'."""
    root: int
    quality: str
    bass: int
    tones: frozenset
    cover: float
    sig: frozenset

    @property
    def unknown(self):
        """True when no template covered enough of the weight."""
        return self.root is None


def significant(weights):
    """Pitch classes holding at least 8% of the total weight."""
    total = sum(weights)
    return frozenset(p for p in range(12) if total and weights[p] >= SIG_SHARE * total)


def match_chord(weights, bass_pc, key=None):
    """Best template for 12 weighted pitch classes. Returns a Chord or None for silence.

    Score = weight on chord tones - 0.6 x weight off them, plus 5% of the weight when the root is
    the bass; ties go to the chord with fewer tones, then the earlier template. A template only
    competes when every tone but a perfect 5th sounds (3% of the weight), so a 7th chord can't
    win on its root and 5th alone; with no template left the chord is '?'.
    """
    total = sum(weights)
    if total <= 0:
        return None
    best = None
    present = {p for p in range(12) if weights[p] >= PRESENT_SHARE * total}
    for root in range(12):
        for order, (qual, ivs, _, _, _) in enumerate(TEMPLATES):
            if any((root + i) % 12 not in present for i in ivs if i != 7 or qual == 'power'):
                continue
            tones = frozenset((root + i) % 12 for i in ivs)
            on = sum(weights[p] for p in tones)
            score = on - OFF_PENALTY * (total - on)
            if bass_pc == root:
                score += BASS_BONUS * total
            rank = (round(score, 9), -len(ivs), -order)
            if best is None or rank > best[0]:
                best = (rank, root, qual, tones, on / total)
    sig = significant(weights)
    if best is None:
        return Chord(None, None, bass_pc, sig, 0.0, sig)
    _, root, qual, tones, cover = best
    if cover < MIN_COVER:
        return Chord(None, None, bass_pc, sig, cover, sig)
    if qual in ('dim7', 'aug'):
        root = symmetric_root(qual, tones, bass_pc, key)
    return Chord(root, qual, bass_pc, tones, cover, sig)


def symmetric_root(qual, tones, bass_pc, key):
    """Pick the root of a diminished 7th or augmented chord, whose notes are spaced evenly.

    A diminished 7th takes the key's leading tone, else a leading tone of a scale degree, else the
    bass; an augmented chord takes the bass, else a scale degree.
    """
    cands = sorted(tones)
    if key is not None and qual == 'dim7':
        lt = (key.tonic - 1) % 12
        if lt in tones:
            return lt
        for r in cands:
            if key.degree(r + 1) in key.steps:
                return r
    if bass_pc in tones:
        return bass_pc
    if key is not None:
        for r in cands:
            if key.degree(r) in key.steps:
                return r
    return cands[0]


def chord_name(ch, key):
    """Chord as text, e.g. 'Fm7', 'Db/F', or '?{C,Db,F#}' when unknown."""
    if ch is None:
        return '-'
    if ch.unknown:
        return '?{' + ','.join(key.spell(p) for p in sorted(ch.sig, key=lambda p: key.degree(p))) + '}'
    name = key.spell(ch.root) + TEMPLATE[ch.quality][2]
    if ch.bass is not None and ch.bass != ch.root:
        name += '/' + key.spell(ch.bass)
    return name


def chord_id(ch):
    """What makes two slices the same chord: root and quality (inversions merge), or the set for '?'."""
    if ch.unknown:
        return ('?', ch.sig)
    return (ch.root, ch.quality)


def key_numeral(key, deg, lower):
    """Numeral of a degree using the key's own letters (so locrian's b5 is bV, not #IV)."""
    letter = key.letter_offset(deg)
    acc = (deg - MAJOR_STEPS[letter] + 6) % 12 - 6
    base = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII'][letter]
    if lower:
        base = base.lower()
    return {-2: 'bb', -1: 'b', 1: '#', 2: '##'}.get(acc, '') + base


def figure(ch):
    """Inversion figure: 6 / 64 for triads, 65 / 43 / 42 for sevenths, '' in root position."""
    if ch.bass is None or ch.bass == ch.root or ch.quality in NO_FIGURE:
        return ''
    ivs = TEMPLATE[ch.quality][1]
    biv = (ch.bass - ch.root) % 12
    if biv not in ivs:
        return ''
    pos = ivs.index(biv)
    if ch.quality in SEVENTHS:
        return {1: '65', 2: '43', 3: '42'}.get(pos, '')
    return {1: '6', 2: '64'}[pos]


def roman_body(ch, key, deg):
    """Numeral plus quality and inversion, e.g. V7, viio7, bII6, iv65."""
    _, _, _, suffix, lower = TEMPLATE[ch.quality]
    fig = figure(ch)
    if fig and ch.quality in SEVENTHS:
        suffix = {'dom7': '', 'min7': '', 'maj7': 'maj', 'hdim7': 'ø', 'dim7': 'o',
                  'minmaj7': '(maj)', 'dom7b9': '(b9)'}[ch.quality]
    return key_numeral(key, deg, lower) + suffix + fig


def target_numeral(key, deg):
    """Numeral of a secondary target's triad in the key, or None when it can't be tonicized."""
    if deg == 0:
        return None
    steps = MODES['minor'] if key.mode in MINOR_LIKE else key.steps
    if deg not in steps:
        return None
    if key.mode in MINOR_LIKE and deg == 7:
        return 'V'
    i = steps.index(deg)
    third = (steps[(i + 2) % 7] - deg) % 12
    fifth = (steps[(i + 4) % 7] - deg) % 12
    if fifth != 7:
        return None
    return key_numeral(key, deg, third == 3)


def aug_sixth(sig, key):
    """'It+6', 'Fr+6' or 'Ger+6' when the pitch-class set is an augmented sixth on b6, else None."""
    rel = {key.degree(p) for p in sig}
    if not {8, 0, 6} <= rel or not rel <= {8, 0, 6, 2, 3}:
        return None
    if 3 in rel:
        return 'Ger+6'
    if 2 in rel:
        return 'Fr+6'
    return 'It+6'


def analyse_roman(ch, key):
    """(roman label, plain numeral, diatonic) of a chord in a key."""
    if ch is None:
        return '-', '-', True
    allowed = key.allowed
    if ch.unknown:
        dia = all(key.degree(p) in allowed for p in ch.sig)
        a6 = aug_sixth(ch.sig, key)
        return (a6 or '?'), (a6 or '?'), dia and a6 is None
    a6 = aug_sixth(ch.sig, key)
    deg = key.degree(ch.root)
    body = roman_body(ch, key, deg)
    if a6:
        return a6, body, False
    dia = all(key.degree(p) in allowed for p in ch.tones)
    if dia:
        return body, body, True
    if deg == 1 and ch.quality in ('major', 'maj7', 'add9', 'six'):
        return body, body, False
    if ch.quality in ('major', 'dom7', 'dom7b9'):
        tgt = target_numeral(key, (deg + 5) % 12)
        if tgt:
            fig = figure(ch)
            head = 'V' + {'major': '', 'dom7': '' if fig else '7',
                          'dom7b9': '(b9)' if fig else '7(b9)'}[ch.quality]
            return f'{head}{fig}/{tgt}', body, False
    if ch.quality in ('dim', 'dim7', 'hdim7'):
        tgt = target_numeral(key, (deg + 1) % 12)
        if tgt:
            return roman_body(ch, key, 11) + '/' + tgt, body, False
    return 'chromatic', body, False


# ---------------------------------------------------------------------------------------------
# Slices


def make_slices(bars, grid_mode):
    """Slice list: one per beat, half bar or bar. Each is a dict with bar, beat, start, end, beat_ticks."""
    out = []
    for b in bars:
        if grid_mode == 'bar':
            parts = [(0.0, b.end - b.start)]
        elif grid_mode == 'half':
            half = (b.end - b.start) / 2
            parts = [(0.0, half), (half, b.end - b.start)]
        else:
            parts = []
            k = 0
            while b.start + k * b.beat < b.end - 1e-6:
                parts.append((k * b.beat, min((k + 1) * b.beat, b.end - b.start)))
                k += 1
        for a, e in parts:
            out.append({'bar': b.number, 'beat': round(a / b.beat + 1, 3), 'start': b.start + a,
                        'end': b.start + e, 'beat_ticks': b.beat})
    return out


def fill_slices(slices, notes, mel, bass, key):
    """Add sounding notes, pitch-class weights, bass, melody, chord and roman numeral to each slice."""
    order = sorted(notes, key=lambda n: n.start)
    starts = [n.start for n in order]
    for s in slices:
        bt = s['beat_ticks']
        hi = bisect.bisect_left(starts, s['end'])
        sounding = []
        w = [0.0] * 12
        for n in order[:hi]:
            ov = min(n.end, s['end']) - max(n.start, s['start'])
            if ov >= bt * SOUND_FRAC - 1e-9:
                sounding.append(n)
                w[n.pitch % 12] += ov / bt * (LOW_WEIGHT if n.pitch < LOW_C4 else 1.0)
        s['notes'] = sounding
        s['weights'] = w
        bsegs = bass.within(s['start'], s['end'])
        best, best_t = None, 0
        for g in bsegs:
            t = min(g.end, s['end']) - max(g.start, s['start'])
            if t > best_t:
                best, best_t = g.pitch, t
        s['bass_pitch'] = best
        s['melody_pitches'] = []
        for g in mel.within(s['start'], s['end']):
            if min(g.end, s['end']) - max(g.start, s['start']) >= bt * DOUBLING_FRAC - 1e-9:
                if not s['melody_pitches'] or s['melody_pitches'][-1] != g.pitch:
                    s['melody_pitches'].append(g.pitch)
        ch = match_chord(w, best % 12 if best is not None else None, key)
        s['chord'] = ch
        s['roman'], s['numeral'], s['diatonic'] = analyse_roman(ch, key)
        s['flags'] = []


# ---------------------------------------------------------------------------------------------
# Flags


def make_flag(kind, tick, grid, tracks, notes, reason, severity):
    """One flag as a dict."""
    bar, beat = grid.pos(tick)
    return {'type': kind, 'code': FLAG_CODES[kind], 'bar': bar, 'beat': beat, 'tick': tick,
            'tracks': sorted(set(tracks)), 'notes': list(notes), 'reason': reason,
            'severity': round(severity, 3)}


def slice_index(slices, tick):
    """Index of the slice holding a tick."""
    starts = [s['start'] for s in slices]
    return max(bisect.bisect_right(starts, tick) - 1, 0)


def dedupe(flags, slices):
    """Merge flags of one type at one slice about the same pitch classes.

    The most severe instance keeps its reason and notes, the tracks of all of them join, and the
    severity grows by 10% per extra line pair (at most double).
    """
    out = {}
    for f in flags:
        f['slice'] = slice_index(slices, f['tick'])
        k = (f['type'], f['slice'], f.pop('_key'))
        if k in out:
            g = out[k]
            tracks = sorted(set(g['tracks']) | set(f['tracks']))
            pairs = g['_pairs'] + 1
            if f['severity'] > g['severity']:
                out[k] = g = f
            g['tracks'], g['_pairs'] = tracks, pairs
        else:
            f['_pairs'] = 1
            out[k] = f
    res = []
    for f in out.values():
        pairs = f.pop('_pairs')
        if pairs > 1:
            f['reason'] += f' ({pairs} line pairs)'
        f['severity'] = round(f['severity'] * min(2.0, 1 + 0.1 * (pairs - 1)), 3)
        res.append(f)
    return res


def successors(line_notes, n, beat):
    """Notes of n's line that start within 1/4 beat of n's end (its next notes)."""
    return [m for m in line_notes if m is not n and m.start > n.start and abs(m.start - n.end) <= beat / 4]


def flag_unresolved(ctx):
    """UNRESOLVED-NCT: melody non-chord tones on strong beats that don't step to a chord tone in a beat."""
    grid, mel, slices, key, lines = ctx['grid'], ctx['mel'], ctx['slices'], ctx['key'], ctx['lines']
    out = []
    for b in grid.bars:
        points = [b.start]
        if b.beats >= 2 and b.beats % 2 == 0:
            points.append(b.start + b.beats // 2 * b.beat)
        for t in points:
            tol = b.beat / 16
            i = mel.at(t + tol)
            if i is None:
                continue
            seg = mel.segs[i]
            if seg.end - t < b.beat * SOUND_FRAC:
                continue
            ch = slices[slice_index(slices, t)]['chord']
            if ch is None or ch.unknown or seg.pitch % 12 in ch.tones:
                continue
            nxt = None
            for g in mel.segs[i + 1:]:
                if g.pitch != seg.pitch:
                    nxt = g
                    break
            ok = False
            if nxt is not None and nxt.start <= t + b.beat + tol and nxt.start - seg.end <= b.beat / 4:
                ch2 = slices[slice_index(slices, nxt.start + tol)]['chord']
                tones = set(ch.tones) | (set(ch2.tones) if ch2 and not ch2.unknown else set())
                ok = 1 <= abs(nxt.pitch - seg.pitch) <= 2 and nxt.pitch % 12 in tones
            if ok:
                continue
            after = (f'next {key.note(nxt.pitch)} at {fmt_pos(grid, nxt.start)}' if nxt is not None
                     else 'no next note')
            name = chord_name(ch, key)
            reason = (f'melody {key.note(seg.pitch)} on beat {fmt_beat(grid.pos(t)[1])} is not in {name} '
                      f'and does not step to a chord tone within a beat ({after})')
            out.append(make_flag('UNRESOLVED-NCT', t, grid, [lines[seg.note.line]['name']],
                                 [key.note(seg.pitch), name], reason, (seg.end - t) / b.beat))
            out[-1]['_key'] = seg.pitch
    return out


def fmt_pos(grid, tick):
    """bar.beat text of a tick, e.g. '12.2.5'."""
    bar, beat = grid.pos(tick)
    return f'{bar}.{fmt_beat(beat)}'


def distance_factor(semis):
    """How much a clash counts by spread: 1 up to a minor 9th, 0.75 up to two octaves more, then 0.5."""
    return 1.0 if semis <= 13 else (0.75 if semis <= 25 else 0.5)


def flag_exposed(ctx):
    """EXPOSED-CLASH: melody or bass a semitone class from another note, not resolved within a beat."""
    grid, mel, bass, key = ctx['grid'], ctx['mel'], ctx['bass'], ctx['key']
    lines, by_line = ctx['lines'], ctx['by_line']
    notes = sorted(ctx['notes'], key=lambda n: n.start)
    out = []
    for i, a in enumerate(notes):
        for b in notes[i + 1:]:
            if b.start >= a.end:
                break
            if (a.pitch - b.pitch) % 12 not in (1, 11):
                continue
            s, e = max(a.start, b.start), min(a.end, b.end)
            beat = grid.beat(s)
            if e - s < beat * SOUND_FRAC - 1e-9:
                continue
            if a.line == b.line and b.start > a.start + beat / 16 and a.end <= b.start + beat / 2:
                continue
            roles = []
            for n in (a, b):
                if mel.has_pitch(n.pitch, s, e):
                    roles.append('melody')
                elif bass.has_pitch(n.pitch, s, e):
                    roles.append('bass')
                else:
                    roles.append(None)
            if roles == [None, None]:
                continue
            tol = beat / 16
            resolved = False
            if e - s <= beat + tol:
                for n, other in ((a, b), (b, a)):
                    if abs(n.end - e) <= tol:
                        for m in successors(by_line[n.line], n, beat):
                            if 1 <= abs(m.pitch - n.pitch) <= 2 and (m.pitch - other.pitch) % 12 not in (1, 11):
                                resolved = True
            if resolved:
                continue
            lo, hi = sorted((a, b), key=lambda n: n.pitch)
            role = {id(a): roles[0], id(b): roles[1]}
            desc = ' against '.join(f'{key.note(n.pitch)} ({lines[n.line]["name"]}'
                                    + (f', {role[id(n)]})' if role[id(n)] else ')') for n in (hi, lo))
            reason = (f'{desc}: a {interval_name(hi.pitch - lo.pitch)} for {(e - s) / beat:.2f} beats, '
                      f'and neither note steps away within a beat')
            f = make_flag('EXPOSED-CLASH', s, grid, [lines[a.line]['name'], lines[b.line]['name']],
                          [key.note(hi.pitch), key.note(lo.pitch)], reason,
                          min((e - s) / beat, SEVERITY_CAP_BEATS) * distance_factor(hi.pitch - lo.pitch))
            f['_key'] = frozenset((lo.pitch % 12, hi.pitch % 12))
            out.append(f)
    return out


def strands(ctx):
    """Each line's voices for the doubling test: one for a mostly-monophonic line, top and bottom otherwise."""
    out = []
    for ln in ctx['lines']:
        ns = ctx['by_line'][ln['id']]
        if not ns:
            continue
        if ln['mono']:
            out.append((ln['id'], 'line', build_series(ns, 'latest')))
        else:
            out.append((ln['id'], 'top', build_series(ns, 'high')))
            out.append((ln['id'], 'bottom', build_series(ns, 'low')))
    return out


def overlaps(sa, sb):
    """Overlapping stretches of two segment lists: [(start, end, seg_a, seg_b)]."""
    i = j = 0
    out = []
    while i < len(sa) and j < len(sb):
        a, b = sa[i], sb[j]
        s, e = max(a.start, b.start), min(a.end, b.end)
        if e > s:
            out.append((s, e, a, b))
        if a.end < b.end:
            i += 1
        else:
            j += 1
    return out


def doubling_bars(ov, grid):
    """Bars (index -> unison/octave share) where two strands double each other over a 4-bar window.

    A window counts when the strands sound together for 2 beats or more, sit in unison or octaves
    for 60% of that time, and those unison/octave stretches (1/8 beat or longer) cover at least 3
    pitch classes, so a line that moves is doubled, not just a held pedal.
    """
    nb = len(grid.bars)
    shared = [0.0] * nb
    octv = [0.0] * nb
    pcs = [set() for _ in range(nb)]
    for s, e, a, b in ov:
        i = grid.bar_at(s).number - 1
        same = (a.pitch - b.pitch) % 12 == 0
        while s < e and i < nb:
            bar = grid.bars[i]
            cut = min(e, bar.end)
            shared[i] += cut - s
            if same:
                octv[i] += cut - s
                if cut - s >= bar.beat * SOUND_FRAC:
                    pcs[i].add(a.pitch % 12)
            s = cut
            i += 1
    result = {}
    w = min(DOUBLING_BARS, nb)
    for k in range(nb - w + 1):
        sh = sum(shared[k:k + w])
        oc = sum(octv[k:k + w])
        moved = set().union(*pcs[k:k + w])
        if (sh >= DOUBLING_MIN_BEATS * grid.bars[k].beat and oc / sh >= DOUBLING_SHARE
                and len(moved) >= DOUBLING_MIN_PCS):
            for i in range(k, k + w):
                result[i] = max(result.get(i, 0.0), oc / sh)
    return result


def flag_doubling(ctx):
    """DOUBLING-CLASH: two lines that double each other sound a 2nd (or its octaves) apart.

    Doubling pairs are strands of different lines that sit in unison or octaves for 60% of their
    shared time in some 4-bar window (moving through 3 pitch classes or more). Inside such a window
    every stretch of 1/16 beat or more where they sit an interval class 1 or 2 apart, with unison or
    octaves again within 2 beats before and after it, is flagged: an ornament against a plain copy,
    an early or late note, a wrong note in one copy.
    """
    grid, key, lines = ctx['grid'], ctx['key'], ctx['lines']
    st = strands(ctx)
    out = []
    pairs_found = set()
    for x in range(len(st)):
        for y in range(x + 1, len(st)):
            la, _, sa = st[x]
            lb, _, sb = st[y]
            if la == lb:
                continue
            ov = overlaps(sa, sb)
            if not ov:
                continue
            dbl = doubling_bars(ov, grid)
            if not dbl:
                continue
            pairs_found.add(tuple(sorted((lines[la]['name'], lines[lb]['name']))))
            octs = [(s, e) for s, e, a, b in ov
                    if (a.pitch - b.pitch) % 12 == 0 and e - s >= grid.beat(s) * SOUND_FRAC - 1e-9]
            oct_ends = [e for _, e in octs]
            oct_starts = [s for s, _ in octs]
            for s, e, a, b in ov:
                if (a.pitch - b.pitch) % 12 not in (1, 2, 10, 11):
                    continue
                beat = grid.beat(s)
                if e - s < beat * DOUBLING_FRAC - 1e-9:
                    continue
                bi = grid.bar_at(s).number - 1
                if bi not in dbl:
                    continue
                reach, tol = DOUBLING_ISLAND_BEATS * beat, beat / 16
                k = bisect.bisect_right(oct_ends, s + tol) - 1
                before = k >= 0 and oct_ends[k] >= s - reach
                k = bisect.bisect_left(oct_starts, e - tol)
                after = k < len(oct_starts) and oct_starts[k] <= e + reach
                if not (before and after):
                    continue
                mover, holder = (a, b) if a.note.start >= b.note.start else (b, a)
                mline, hline = lines[mover.note.line]['name'], lines[holder.note.line]['name']
                bars_txt = window_text(dbl, bi, grid)
                reason = (f'{mline} {key.note(mover.pitch)} (from {fmt_pos(grid, mover.note.start)}) against '
                          f'{hline} {key.note(holder.pitch)} (from {fmt_pos(grid, holder.note.start)}): a '
                          f'{interval_name(abs(mover.pitch - holder.pitch))} for {(e - s) / beat:.2f} beats '
                          f'between lines that double each other ({dbl[bi] * 100:.0f}% unison/octaves {bars_txt})')
                f = make_flag('DOUBLING-CLASH', s, grid, [mline, hline],
                              [key.note(mover.pitch), key.note(holder.pitch)], reason,
                          min((e - s) / beat, SEVERITY_CAP_BEATS) * DOUBLING_WEIGHT
                          * distance_factor(abs(mover.pitch - holder.pitch)))
                f['_key'] = tuple(sorted((a.pitch, b.pitch)))
                out.append(f)
    ctx['doubling_pairs'] = sorted(pairs_found)
    return out


def window_text(dbl, bi, grid):
    """'in bars A-B' for the run of doubled bars around bar index bi."""
    lo = hi = bi
    while lo - 1 in dbl:
        lo -= 1
    while hi + 1 in dbl:
        hi += 1
    return f'in bars {grid.bars[lo].number}-{grid.bars[hi].number}'


def chromatic_neighbour(line_notes, n, pc, beat):
    """True when n's own line has pitch class pc right before or after n (a chromatic step)."""
    for m in line_notes:
        if m is n or m.pitch % 12 != pc:
            continue
        if abs(m.start - n.end) <= beat / 2 or abs(n.start - m.end) <= beat / 2:
            return True
    return False


def flag_cross(ctx):
    """CROSS-RELATION: a pitch class and its chromatic alteration in two lines within a beat."""
    grid, key, lines, by_line = ctx['grid'], ctx['key'], ctx['lines'], ctx['by_line']
    notes = sorted(ctx['notes'], key=lambda n: n.start)
    out = []
    for i, a in enumerate(notes):
        reach = a.end + grid.beat(a.end)
        for b in notes[i + 1:]:
            if b.start > reach:
                break
            if a.line == b.line or (a.pitch - b.pitch) % 12 not in (1, 11):
                continue
            if key.letter_of(a.pitch % 12) != key.letter_of(b.pitch % 12):
                continue
            beat = grid.beat(b.start)
            gap = b.start - a.end
            if gap > beat:
                continue
            if (chromatic_neighbour(by_line[a.line], a, b.pitch % 12, beat)
                    or chromatic_neighbour(by_line[b.line], b, a.pitch % 12, beat)):
                continue
            when = 'together' if gap < 0 else f'{max(gap, 0) / beat:.2f} beats apart'
            reason = (f'{key.note(a.pitch)} ({lines[a.line]["name"]}) and {key.note(b.pitch)} '
                      f'({lines[b.line]["name"]}) {when}: the same letter altered in two lines')
            f = make_flag('CROSS-RELATION', b.start, grid, [lines[a.line]['name'], lines[b.line]['name']],
                          [key.note(a.pitch), key.note(b.pitch)], reason, 1.0 if gap < 0 else 0.5)
            f['_key'] = frozenset((a.pitch % 12, b.pitch % 12))
            out.append(f)
    return out


def flag_mud(ctx):
    """LOW-MUD: the lowest too-low interval of each slice (semitones 1-11 under their register limits)."""
    grid, key, lines, slices = ctx['grid'], ctx['key'], ctx['lines'], ctx['slices']
    out = []
    for s in slices:
        bt = s['beat_ticks']
        ns = sorted((n for n in s['notes'] if n.pitch < 52), key=lambda n: n.pitch)
        best = None
        for i, lo in enumerate(ns):
            for hi in ns[i + 1:]:
                d = hi.pitch - lo.pitch
                if d < 1 or d > 11 or lo.pitch >= MUD_LIMITS[d]:
                    continue
                ov = min(lo.end, hi.end, s['end']) - max(lo.start, hi.start, s['start'])
                if ov < bt * SOUND_FRAC - 1e-9:
                    continue
                cand = (lo.pitch, d, lo, hi, ov)
                if best is None or cand[:2] < best[:2]:
                    best = cand
        if best:
            _, d, lo, hi, ov = best
            tracks = {lines[n.line]['name'] for n in s['notes'] if n.pitch in (lo.pitch, hi.pitch)}
            reason = (f'{key.note(lo.pitch)} and {key.note(hi.pitch)} ({interval_name(d)}) sound together '
                      f'below {midifile.note_name(MUD_LIMITS[d])}, where that interval turns to mud')
            f = make_flag('LOW-MUD', max(lo.start, hi.start, s['start']), grid, tracks,
                          [key.note(lo.pitch), key.note(hi.pitch)], reason, ov / bt)
            f['_key'] = (lo.pitch, hi.pitch)
            out.append(f)
    return out


def flag_parallel(ctx):
    """PARALLEL: consecutive perfect 5ths or octaves between bass and melody, both moving the same way."""
    grid, key, lines, mel, bass = ctx['grid'], ctx['key'], ctx['lines'], ctx['mel'], ctx['bass']
    out = []
    for i in range(1, len(mel.segs)):
        pm, nm = mel.segs[i - 1], mel.segs[i]
        t = nm.start
        beat = grid.beat(t)
        tol = beat / 8
        if nm.pitch == pm.pitch or t - pm.end > tol:
            continue
        lo = bisect.bisect_left(bass.starts, t - tol)
        for j in range(max(lo, 1), len(bass.segs)):
            nb = bass.segs[j]
            if nb.start > t + tol:
                break
            pb = bass.segs[j - 1]
            if nb.pitch == pb.pitch or nb.start - pb.end > tol:
                continue
            if nm.note is nb.note or pm.note is pb.note:
                continue
            iv1, iv2 = pm.pitch - pb.pitch, nm.pitch - nb.pitch
            if iv1 <= 0 or iv2 <= 0 or iv1 % 12 != iv2 % 12 or iv1 % 12 not in (0, 7):
                continue
            if (nm.pitch - pm.pitch > 0) != (nb.pitch - pb.pitch > 0):
                continue
            what = 'octaves' if iv1 % 12 == 0 else 'fifths'
            reason = (f'parallel {what}: melody {key.note(pm.pitch)}-{key.note(nm.pitch)} over bass '
                      f'{key.note(pb.pitch)}-{key.note(nb.pitch)}')
            f = make_flag('PARALLEL', t, grid, [lines[nm.note.line]['name'], lines[nb.note.line]['name']],
                          [key.note(nm.pitch), key.note(nb.pitch)], reason, 0.1)
            f['_key'] = (nm.pitch, nb.pitch)
            out.append(f)
            break
    return out


# ---------------------------------------------------------------------------------------------
# Phrases


def is_section(text):
    """True when a marker names a section (not only 'loop start' / 'loop end' and the like)."""
    t = re.sub(r'\(.*?\)', '', text)
    t = re.sub(r'\b(loop|start|end|begin|cue|marker)\b', '', t, flags=re.I)
    return bool(re.search(r'[A-Za-z]', t))


def phrase_spans(bars, markers, length, grid):
    """Phrases as (first bar, last bar): every `length` bars from bar 1, restarting at section markers."""
    if not bars:
        return []
    starts_at = {grid.bar_at(t).number for t, txt in markers if is_section(txt)}
    spans = []
    first = 1
    for b in bars[1:]:
        if b.number in starts_at or b.number - first >= length:
            spans.append((first, b.number - 1))
            first = b.number
    spans.append((first, bars[-1].number))
    return spans


def chord_runs(slices, key):
    """Merge consecutive slices with the same chord (silent slices are skipped). Returns run dicts."""
    runs = []
    for i, s in enumerate(slices):
        ch = s['chord']
        if ch is None:
            continue
        cid = chord_id(ch)
        if runs and runs[-1]['id'] == cid:
            runs[-1]['last'] = i
            continue
        name = chord_name(ch, key).split('/')[0] if not ch.unknown else chord_name(ch, key)
        runs.append({'id': cid, 'first': i, 'last': i, 'bar': s['bar'], 'name': name,
                     'roman': s['roman'], 'diatonic': s['diatonic'], 'chord': ch})
    return runs


def is_tonic(run, key):
    """Tonic-function chord: on the tonic, or bVI (minor) / vi (major) as a tonic substitute."""
    ch = run['chord']
    if ch.unknown:
        return False
    deg = key.degree(ch.root)
    if deg == 0:
        return True
    if key.mode in MINOR_LIKE:
        return deg == 8 and ch.quality in MAJORISH
    if key.mode == 'major':
        return deg == 9 and ch.quality in MINORISH
    return False


def is_dominant(run, key):
    """Dominant-function chord: V, V7, viio, viio7 (and viiø7)."""
    ch = run['chord']
    if ch.unknown or run['roman'] in ('It+6', 'Fr+6', 'Ger+6'):
        return False
    deg = key.degree(ch.root)
    return ((deg == 7 and ch.quality in ('major', 'dom7', 'dom7b9'))
            or (deg == 11 and ch.quality in ('dim', 'dim7', 'hdim7')))


def phrase_checks(ctx, spans):
    """Phrase table rows and the phrase flags (SURPRISE-BUDGET, NO-BACKBONE, ODD-PROGRESSION).

    The tritone test skips diminished 7ths (their four notes are a minor 3rd apart, so the root is
    a naming choice) and bII to V, the Neapolitan's own cadence.
    """
    slices, key, grid = ctx['slices'], ctx['key'], ctx['grid']
    runs = chord_runs(slices, key)
    flags = []
    # ODD-PROGRESSION over the whole chord sequence.
    for a, b in zip(runs, runs[1:]):
        ca, cb = a['chord'], b['chord']
        why = None
        neapolitan = (not ca.unknown and key.degree(ca.root) == 1 and not cb.unknown
                      and key.degree(cb.root) == 7)
        if (not ca.unknown and not cb.unknown and (cb.root - ca.root) % 12 == 6
                and 'dim7' not in (ca.quality, cb.quality) and not neapolitan):
            why = f'roots a tritone apart ({key.spell(ca.root)} to {key.spell(cb.root)})'
        elif not a['diatonic'] and not b['diatonic']:
            ta, tb = set(ca.tones), set(cb.tones)
            half = any((x - y) % 12 in (1, 11) for x in ta for y in tb)
            if not ta & tb and not half:
                why = 'two chromatic chords with no common tone and no half-step move'
        if why:
            s = slices[b['first']]
            f = make_flag('ODD-PROGRESSION', s['start'], grid, [], [a['name'], b['name']],
                          f'{a["name"]} ({a["roman"]}) to {b["name"]} ({b["roman"]}): {why}', 0.2)
            f['slice'] = b['first']
            flags.append(f)
    rows = []
    for first, last in spans:
        inside = [r for r in runs if first <= slices[r['last']]['bar'] and slices[r['first']]['bar'] <= last]
        changes = [r for r in inside if slices[r['first']]['bar'] >= first]
        chrom = [r for r in changes if not r['diatonic']]
        if key.mode in MODAL:
            backbone = any(is_tonic(r, key) and k > 0 and not is_tonic(inside[k - 1], key)
                           for k, r in enumerate(inside))
        else:
            backbone = any(is_tonic(r, key) or is_dominant(r, key) for r in inside)
        start_tick = grid.bars[first - 1].start
        pf = []
        if len(chrom) > 1:
            f = make_flag('SURPRISE-BUDGET', start_tick, grid, [], [r['name'] for r in chrom],
                          f'{len(chrom)} changes into non-diatonic chords in bars {first}-{last}: '
                          + ', '.join(f'{r["name"]} ({r["roman"]}) at bar {r["bar"]}' for r in chrom), 0.3)
            pf.append(f)
        if inside and not backbone:
            need = 'a cadence onto the modal tonic' if key.mode in MODAL else 'a tonic or dominant chord'
            f = make_flag('NO-BACKBONE', start_tick, grid, [], [r['name'] for r in inside],
                          f'bars {first}-{last} have no {need}', 0.3)
            pf.append(f)
        for f in pf:
            f['slice'] = slice_index(slices, start_tick)
        odd = [f for f in flags if f['type'] == 'ODD-PROGRESSION' and first <= f['bar'] <= last]
        rows.append({'first': first, 'last': last,
                     'chords': [r['name'] for r in inside], 'romans': [r['roman'] for r in inside],
                     'chromatic_changes': len(chrom), 'backbone': backbone,
                     'flags': [f['type'] for f in pf + odd]})
        flags.extend(pf)
    return rows, flags


# ---------------------------------------------------------------------------------------------
# The whole audit


def audit(path, key_text=None, melody=None, bass=None, exclude=None, grid_mode='beat', phrase=4):
    """Run the whole audit on a MIDI file. Returns a result dict (slices, phrases, flags, summary...)."""
    sc = read_score(path, exclude or [])
    if not sc['notes']:
        raise SystemExit(f'{path}: no pitched notes to audit')
    grid = Grid(sc['bars'])
    lines, notes = sc['lines'], sc['notes']
    by_line = {ln['id']: [] for ln in lines}
    for n in notes:
        by_line[n.line].append(n)
    for ns in by_line.values():
        ns.sort(key=lambda n: (n.start, n.pitch))
    trim_legato(by_line, grid)
    for ln in lines:
        ln['mono'] = mostly_mono(by_line[ln['id']], grid)
        ln['pad'] = ln['program'] in PAD_PROGRAMS

    # Key.
    hist = [0.0] * 12
    for n in notes:
        b = grid.beat(n.start)
        hist[n.pitch % 12] += min((n.raw_end - n.start) / b, KEY_CAP_BEATS)
    ranked = estimate_key(hist)
    if key_text:
        key = parse_key(key_text)
    else:
        key = ranked[0][1]
        key.source = f'estimated, r = {ranked[0][0]:.2f}'
    notes_msg = []

    # Melody and bass.
    if melody:
        mel_ids, missing = match_names(melody, lines)
        notes_msg += [f'--melody {m!r} matches no pitched track' for m in missing]
        mel_how = 'highest sounding pitch among them'
    else:
        mel_ids = {ln['id'] for ln in lines if ln['mono'] and not ln['pad']}
        if not mel_ids:
            mel_ids = {ln['id'] for ln in lines if not ln['pad']} or {ln['id'] for ln in lines}
        mel_how = 'highest sounding pitch among the mostly-monophonic non-pad lines'
    if bass:
        bass_ids, missing = match_names(bass, lines)
        notes_msg += [f'--bass {m!r} matches no pitched track' for m in missing]
        bass_how = 'lowest sounding pitch among them'
    else:
        bass_ids = {ln['id'] for ln in lines}
        bass_how = 'lowest sounding pitch of all pitched lines'
    mel = Series(build_series([n for n in notes if n.line in mel_ids], 'high'))
    bass_s = Series(build_series([n for n in notes if n.line in bass_ids], 'low'))

    slices = make_slices(sc['bars'], grid_mode)
    fill_slices(slices, notes, mel, bass_s, key)
    ctx = {'grid': grid, 'key': key, 'lines': lines, 'notes': notes, 'by_line': by_line,
           'mel': mel, 'bass': bass_s, 'slices': slices}
    flags = []
    for fn in (flag_unresolved, flag_exposed, flag_doubling, flag_cross, flag_mud, flag_parallel):
        flags += dedupe(fn(ctx), slices)
    spans = phrase_spans(sc['bars'], sc['markers'], phrase, grid)
    phrases, pflags = phrase_checks(ctx, spans)
    flags += pflags
    flags.sort(key=lambda f: (f['tick'], FLAG_ORDER.index(f['type'])))
    for f in flags:
        slices[f['slice']]['flags'].append(f['code'])
    return {'file': path, 'key': key, 'key_ranked': ranked, 'grid': grid_mode, 'phrase': phrase,
            'lines': lines, 'mel_names': sorted({lines[i]['name'] for i in mel_ids}), 'mel_how': mel_how,
            'bass_names': sorted({lines[i]['name'] for i in bass_ids}) if bass else [], 'bass_how': bass_how,
            'slices': slices, 'phrases': phrases, 'flags': flags, 'bars': sc['bars'], 'grid_obj': grid,
            'markers': sc['markers'], 'left_out': sc['left_out'], 'notes_msg': notes_msg,
            'doubling_pairs': ctx.get('doubling_pairs', [])}


def select_bars(res, bars_text):
    """Keep slices, phrases and flags inside --bars A-B (all of them when bars_text is None)."""
    last = res['bars'][-1].number
    if bars_text:
        m = re.fullmatch(r'\s*(\d+)\s*(?:-\s*(\d+))?\s*', bars_text)
        if not m:
            raise SystemExit(f'--bars {bars_text!r}: use A-B, e.g. 9-16')
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
    else:
        a, b = 1, last
    slices = [s for s in res['slices'] if a <= s['bar'] <= b]
    phrases = [p for p in res['phrases'] if p['last'] >= a and p['first'] <= b]
    flags = [f for f in res['flags'] if a <= f['bar'] <= b]
    return a, min(b, last), slices, phrases, flags


def summarize(slices, flags):
    """Counts per flag type, the 10 worst moments and the diatonic share of sounding slices."""
    counts = {k: 0 for k in FLAG_ORDER}
    for f in flags:
        counts[f['type']] += 1
    worst = sorted(flags, key=lambda f: (WORST_RANK.get(f['type'], 2), -f['severity'], f['tick']))[:10]
    sounding = [s for s in slices if s['chord'] is not None]
    dia = sum(1 for s in sounding if s['diatonic'])
    return {'counts': counts, 'worst': worst,
            'diatonic_share': dia / len(sounding) if sounding else None,
            'sounding_slices': len(sounding), 'diatonic_slices': dia}


# ---------------------------------------------------------------------------------------------
# Output


def slice_row(s, key):
    """The printable fields of one slice."""
    return {'pos': f'{s["bar"]}.{fmt_beat(s["beat"])}',
            'bass': key.note(s['bass_pitch']) if s['bass_pitch'] is not None else '-',
            'chord': chord_name(s['chord'], key), 'roman': s['roman'],
            'melody': ' '.join(key.note(p) for p in s['melody_pitches']) or '-',
            'flags': ' '.join(dict.fromkeys(s['flags']))}


def print_report(res, a, b, slices, phrases, flags, only_flags):
    """Print the header, bar table, flag list, phrase table and summary."""
    key = res['key']
    grid = res['grid_obj']
    print(f'harmony audit: {res["file"]}')
    best_r, best_k = res['key_ranked'][0]
    if key.source == 'given':
        print(f'key: {key.name} (given; the pitch content alone suggests {best_k.name}, r = {best_r:.2f})')
    else:
        alt_r, alt_k = res['key_ranked'][1]
        print(f'key: {key.name} ({key.source}; next {alt_k.name}, r = {alt_r:.2f})')
    meters = sorted({(bar.num, bar.den) for bar in res['bars']}, key=lambda m: m[0] / m[1])
    unit = {'beat': 'one slice per beat', 'half': 'one slice per half bar', 'bar': 'one slice per bar'}
    print(f'grid: {res["grid"]} ({unit[res["grid"]]}; meter {", ".join(f"{n}/{d}" for n, d in meters)})')
    print(f'melody: {", ".join(res["mel_names"]) or "-"} ({res["mel_how"]})')
    print(f'bass: {", ".join(res["bass_names"]) + " (" if res["bass_names"] else ""}{res["bass_how"]}'
          f'{")" if res["bass_names"] else ""}')
    secs = [f'{txt} at bar {grid.bar_at(t).number}' for t, txt in res['markers'] if is_section(txt)]
    print(f'phrase: {res["phrase"]} bars from bar 1' + (', restarting at section markers: ' + '; '.join(secs)
                                                        if secs else ''))
    lo = res['left_out']
    parts = []
    if lo['drums']:
        parts.append('drums (channel index 9): ' + ', '.join(sorted(lo['drums'])))
    if lo['sfx']:
        parts.append('percussive/SFX programs 112-127: ' + ', '.join(sorted(lo['sfx'])))
    if lo['excluded']:
        parts.append('--exclude: ' + ', '.join(sorted(lo['excluded'])))
    print(f'pitched lines: {len(res["lines"])}' + ('; left out ' + '; '.join(parts) if parts else ''))
    if res['doubling_pairs']:
        print('doubling pairs found: ' + '; '.join(f'{x} + {y}' for x, y in res['doubling_pairs']))
    print(f'bars: {a}-{b} of {res["bars"][-1].number}. Legato tails up to 1/8 beat into the next note of '
          f'the same line are cut first; pitch classes in a slice count from 1/8 beat.')
    for msg in res['notes_msg']:
        print(f'note: {msg}')

    print(f'\n{"bar.beat":<9} {"bass":<5} {"chord":<14} {"roman":<12} {"melody":<22} flags')
    for s in slices:
        if only_flags and not s['flags']:
            continue
        r = slice_row(s, key)
        print(f'{r["pos"]:<9} {r["bass"]:<5} {r["chord"]:<14} {r["roman"]:<12} {r["melody"]:<22} {r["flags"]}')

    print(f'\nflags ({len(flags)})')
    for f in flags:
        tr = ' + '.join(f['tracks'])
        print(f'  {f["bar"]}.{fmt_beat(f["beat"])} {f["type"]}' + (f' [{tr}]' if tr else '') + f': {f["reason"]}')

    print(f'\n{"bars":<8} {"chromatic":>9} {"backbone":>8}  {"flags":<28} chords')
    for p in phrases:
        fl = ' '.join(FLAG_CODES[t] for t in dict.fromkeys(p['flags'])) or '-'
        chords = ' '.join(f'{c}({r})' for c, r in zip(p['chords'], p['romans']))
        print(f'{p["first"]}-{p["last"]:<{8 - len(str(p["first"])) - 1}} {p["chromatic_changes"]:>9} '
              f'{"yes" if p["backbone"] else "no":>8}  {fl:<28} {chords}')

    summ = summarize(slices, flags)
    print('\nsummary')
    for k in FLAG_ORDER:
        print(f'  {k:<16} {summ["counts"][k]:>5}')
    share = summ['diatonic_share']
    print(f'  diatonic slices  {summ["diatonic_slices"]} of {summ["sounding_slices"]}'
          + (f' ({share * 100:.1f}%)' if share is not None else ''))
    print('  worst moments (clashes first, then unresolved non-chord tones, then the rest):')
    for i, f in enumerate(summ['worst'], 1):
        tr = ' + '.join(f['tracks'])
        print(f'  {i:>2}. {f["bar"]}.{fmt_beat(f["beat"])} {f["type"]}' + (f' [{tr}]' if tr else '')
              + f': {f["reason"]}')
    return summ


def to_json(res, a, b, slices, phrases, flags, summ):
    """Everything as JSON-ready data."""
    key = res['key']
    js = []
    for s in slices:
        r = slice_row(s, key)
        ch = s['chord']
        js.append({'bar': s['bar'], 'beat': s['beat'], 'pos': r['pos'], 'start_tick': s['start'],
                   'end_tick': s['end'], 'bass': r['bass'],
                   'melody': [key.note(p) for p in s['melody_pitches']],
                   'pcs': {key.spell(p): round(w, 3) for p, w in enumerate(s['weights']) if w > 0},
                   'chord': r['chord'], 'chord_root': key.spell(ch.root) if ch and not ch.unknown else None,
                   'quality': ch.quality if ch else None, 'cover': round(ch.cover, 3) if ch else None,
                   'roman': s['roman'], 'numeral': s['numeral'], 'diatonic': s['diatonic'],
                   'flags': list(dict.fromkeys(s['flags']))})
    return {'file': res['file'], 'key': key.name, 'key_source': key.source, 'grid': res['grid'],
            'phrase_bars': res['phrase'], 'bars': [a, b], 'melody_tracks': res['mel_names'],
            'melody_rule': res['mel_how'], 'bass_tracks': res['bass_names'], 'bass_rule': res['bass_how'],
            'doubling_pairs': res['doubling_pairs'],
            'slices': js, 'phrases': phrases, 'flags': flags,
            'summary': {'counts': summ['counts'], 'diatonic_share': summ['diatonic_share'],
                        'sounding_slices': summ['sounding_slices'], 'diatonic_slices': summ['diatonic_slices'],
                        'worst': summ['worst']}}


def split_names(text):
    """Comma-separated track names as a list (None stays None)."""
    return [x.strip() for x in text.split(',') if x.strip()] if text else None


def main():
    """Parse arguments, run the audit, print it and write JSON."""
    ap = argparse.ArgumentParser(description='Bar-by-bar harmonic audit of a MIDI score.')
    ap.add_argument('midi', help='MIDI file to audit')
    ap.add_argument('--key', help='TONIC:MODE, e.g. C:minor (default: Krumhansl-Kessler estimate)')
    ap.add_argument('--melody', help='comma-separated melody track names (pooled: highest pitch)')
    ap.add_argument('--bass', help='comma-separated bass track names (default: lowest sounding pitch)')
    ap.add_argument('--exclude', help='comma-separated track names to leave out of the pitched material')
    ap.add_argument('--grid', choices=('beat', 'half', 'bar'), default='beat', help='slice size (default beat)')
    ap.add_argument('--bars', help='only report bars A-B')
    ap.add_argument('--phrase', type=int, default=4, help='phrase length in bars (default 4)')
    ap.add_argument('--json', help='also write slices, phrases, flags and summary to this JSON file')
    ap.add_argument('--only-flags', action='store_true', help='bar table rows with flags only')
    args = ap.parse_args()
    if args.phrase < 1:
        raise SystemExit('--phrase must be at least 1')
    res = audit(args.midi, args.key, split_names(args.melody), split_names(args.bass),
                split_names(args.exclude), args.grid, args.phrase)
    a, b, slices, phrases, flags = select_bars(res, args.bars)
    summ = print_report(res, a, b, slices, phrases, flags, args.only_flags)
    if args.json:
        with open(args.json, 'w') as f:
            json.dump(to_json(res, a, b, slices, phrases, flags, summ), f, indent=2, default=str)
        print(f'\nwrote {args.json}')


if __name__ == '__main__':
    main()
