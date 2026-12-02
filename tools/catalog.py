#!/usr/bin/env python3
# A catalog of finished game-music cues, their musical fingerprints and how alike they are.
#
# What it does: keeps CATALOG.json (one entry per finished cue: the composer's own analysis under
# "described", and a fingerprint measured from the cue's MIDI under "measured") and the generated
# CATALOG.md next to it. The fingerprint covers key (Krumhansl-Kessler), tempo map, meters, bars,
# markers and loop points, instrument families and GM programs (per port and channel, bank from
# CC0), register, the lead line's intervals, rhythm (inter-onset intervals, off-beats, triplets),
# drum density and a per-bar energy curve. Two cues are scored for sameness (0..1) over key,
# tempo, meter, palette, lead, register, rhythm, figures, shape, harmony, form and motif, with the
# described value winning over the measured one. "check" scores a new cue (or only a plan for
# one) against the catalog before or after composing: nearest cues, shared axes, overused choices
# and a PASS / REVISE / FAIL verdict (exit code 0 / 1 / 2). A PASS needs sameness under 0.55 with
# every unrelated cue and at least 4 of the 8 big axes differing, or 3 for battle-type functions
# (battle, bosses, final battle, chase), whose genre sets strong expectations. Cues in the same
# family tree (revisions, arrangements, variations of one root) are listed but never count
# against each other. "stats" summarises the whole catalog, "note" keeps the director's notes (what you, the person
# the music is for, said about a cue). A new toolkit starts from the empty CATALOG.json template; every command
# works on it.
#
# How to run: python3 tools/catalog.py measure MIDI [--lead NAME,NAME] [--json OUT]
#             python3 tools/catalog.py refresh
#             python3 tools/catalog.py add ENTRY.json
#             python3 tools/catalog.py check CANDIDATE.json|CANDIDATE.mid [--midi MIDI]
#                     [--exclude ID,ID] [--fail 0.70] [--revise 0.55] [--min-differing N]
#                     [--json OUT]
#             python3 tools/catalog.py stats [--json OUT]
#             python3 tools/catalog.py md
#             python3 tools/catalog.py note "TEXT" [--cue ID] [--takeaway "TEXT"]
#                     [--date YYYY-MM-DD]
#             Every command takes --catalog PATH (default <toolkit root>/CATALOG.json; CATALOG.md sits
#             beside it).

import argparse
import bisect
import datetime
import json
import math
import os
import statistics
import struct
import sys
from collections import Counter
from dataclasses import dataclass

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import midifile  # noqa: E402
import paths  # noqa: E402

REPO = paths.root()        # the toolkit root; cue MIDI paths are stored relative to it

DEFAULT_CATALOG = os.path.join(REPO, 'CATALOG.json')
ERROR_EXIT = 3             # bad path, bad JSON, unknown id (0/1/2 are PASS/REVISE/FAIL)

# Verdict thresholds for check.
FAIL_SAMENESS = 0.70       # sameness at or above this with an unrelated cue: FAIL
REVISE_SAMENESS = 0.55     # sameness at or above this: REVISE
FAIL_MIN_DIFFERING = 3     # fewer big axes differing than this: FAIL
REVISE_MIN_DIFFERING = 4   # fewer big axes differing than this: REVISE
GENRE_REVISE_MIN_DIFFERING = 3  # the same, for battle-type functions (GENRE_FUNCTIONS)
# Battle-type cue functions: the genre sets strong expectations, and forcing such a cue 4 big
# axes away from every other cue pushed it into odd, dated choices.
GENRE_FUNCTIONS = {'battle', 'mid-boss', 'boss', 'boss-p1', 'boss-p2', 'final-battle', 'chase'}
SHARED_AXIS = 0.8          # a feature score at or above this is a "shared axis"
DIFFERING_AXIS = 0.5       # a feature score below this "differs"
NEAREST = 8                # how many nearest cues check prints
REMEMBER = 5               # how many director notes check prints at the end
OVERUSE_MIN = 2            # a value is overused when used by at least max(2, 25% of roots)
OVERUSE_SHARE = 0.25

DRUM_CH = 9
DUR_CAP = 4.0              # beats; the "capped duration"
KEY_CAP = 8.0              # beats; duration cap for the key histogram
MERGE = 1 / 32             # beats; onsets this close count as one
MONO_OVERLAP = 1 / 8       # beats; overlap allowed before two notes of a line count as chords
TRIPLET_TOL = 1 / 48
ENERGY_FLOOR = -60.0
SHAPE_CLIP = -40.0

# Similarity feature weights, and which features are the "big axes".
WEIGHTS = {'key': 2.0, 'tempo': 2.0, 'meter': 1.0, 'palette': 2.0, 'lead': 1.0,
           'register': 0.5, 'rhythm': 1.0, 'figures': 1.0, 'shape': 1.5, 'harmony': 1.5,
           'form': 1.0, 'motif': 1.0}
BIG_AXES = ['key', 'tempo', 'meter', 'palette', 'lead', 'harmony', 'shape', 'figures']

IOI_BUCKETS = ['2+', '1-2', '0.5-1', '0.25-0.5', '<0.25']
INTERVAL_BUCKETS = ['0', '1', '2', '3', '4', '5', '6', '7', '8-11', '12+']

# Krumhansl-Kessler key profiles, index 0 = tonic.
KK_MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KK_MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]

PITCH_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
MAJOR_KEY_NAMES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
MINOR_KEY_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
LETTER_PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

CHURCH_MODES = ['ionian', 'dorian', 'phrygian', 'lydian', 'mixolydian', 'aeolian', 'locrian']
# Semitones from the relative major's tonic up to each diatonic mode's tonic.
MODE_OFFSET = {'major': 0, 'ionian': 0, 'dorian': 2, 'phrygian': 4, 'lydian': 5,
               'mixolydian': 7, 'minor': 9, 'aeolian': 9, 'locrian': 11}
MAJOR_SCALE = [0, 2, 4, 5, 7, 9, 11]
MINOR_SCALE = [0, 2, 3, 5, 7, 8, 10]

DUPLE_METERS = {'2/4', '4/4', '2/2', '4/2'}
TRIPLE_METERS = {'3/4', '3/8', '3/2', '6/8', '9/8', '12/8', '6/4'}
NEVER_METERS = ['2/4', '3/4', '4/4', '5/4', '6/8', '7/8', '9/8', '12/8', '5/8', '7/4', '11/8',
                'mixed']
TEMPO_BANDS = ['<60', '60-79', '80-99', '100-119', '120-139', '140-159', '160+']
SHAPE_TAGS = ['long-build-climax-fall', 'arch', 'terraced', 'flat-loop', 'two-wave',
              'front-loaded', 'fade-in', 'pulse-ostinato', 'stinger', 'rondo-return',
              'ebb-and-flow']
FAMILIES = ['keys', 'mallets-bells', 'organ', 'guitar', 'bass', 'strings', 'harp', 'timpani',
            'choir', 'orch-hit', 'brass', 'reeds', 'flutes', 'synth-lead', 'synth-pad',
            'synth-fx', 'world', 'percussion', 'sfx', 'drums']
SPARK = '▁▂▃▄▅▆▇█'

GM_NAMES = [
    'Acoustic Grand Piano', 'Bright Acoustic Piano', 'Electric Grand Piano', 'Honky-tonk Piano',
    'Electric Piano 1', 'Electric Piano 2', 'Harpsichord', 'Clavinet',
    'Celesta', 'Glockenspiel', 'Music Box', 'Vibraphone', 'Marimba', 'Xylophone',
    'Tubular Bells', 'Dulcimer',
    'Drawbar Organ', 'Percussive Organ', 'Rock Organ', 'Church Organ', 'Reed Organ', 'Accordion',
    'Harmonica', 'Tango Accordion',
    'Acoustic Guitar (nylon)', 'Acoustic Guitar (steel)', 'Electric Guitar (jazz)',
    'Electric Guitar (clean)', 'Electric Guitar (muted)', 'Overdriven Guitar',
    'Distortion Guitar', 'Guitar Harmonics',
    'Acoustic Bass', 'Electric Bass (finger)', 'Electric Bass (pick)', 'Fretless Bass',
    'Slap Bass 1', 'Slap Bass 2', 'Synth Bass 1', 'Synth Bass 2',
    'Violin', 'Viola', 'Cello', 'Contrabass', 'Tremolo Strings', 'Pizzicato Strings',
    'Orchestral Harp', 'Timpani',
    'String Ensemble 1', 'String Ensemble 2', 'Synth Strings 1', 'Synth Strings 2', 'Choir Aahs',
    'Voice Oohs', 'Synth Voice', 'Orchestra Hit',
    'Trumpet', 'Trombone', 'Tuba', 'Muted Trumpet', 'French Horn', 'Brass Section',
    'Synth Brass 1', 'Synth Brass 2',
    'Soprano Sax', 'Alto Sax', 'Tenor Sax', 'Baritone Sax', 'Oboe', 'English Horn', 'Bassoon',
    'Clarinet',
    'Piccolo', 'Flute', 'Recorder', 'Pan Flute', 'Blown Bottle', 'Shakuhachi', 'Whistle',
    'Ocarina',
    'Lead 1 (square)', 'Lead 2 (sawtooth)', 'Lead 3 (calliope)', 'Lead 4 (chiff)',
    'Lead 5 (charang)', 'Lead 6 (voice)', 'Lead 7 (fifths)', 'Lead 8 (bass + lead)',
    'Pad 1 (new age)', 'Pad 2 (warm)', 'Pad 3 (polysynth)', 'Pad 4 (choir)', 'Pad 5 (bowed)',
    'Pad 6 (metallic)', 'Pad 7 (halo)', 'Pad 8 (sweep)',
    'FX 1 (rain)', 'FX 2 (soundtrack)', 'FX 3 (crystal)', 'FX 4 (atmosphere)',
    'FX 5 (brightness)', 'FX 6 (goblins)', 'FX 7 (echoes)', 'FX 8 (sci-fi)',
    'Sitar', 'Banjo', 'Shamisen', 'Koto', 'Kalimba', 'Bagpipe', 'Fiddle', 'Shanai',
    'Tinkle Bell', 'Agogo', 'Steel Drums', 'Woodblock', 'Taiko Drum', 'Melodic Tom',
    'Synth Drum', 'Reverse Cymbal',
    'Guitar Fret Noise', 'Breath Noise', 'Seashore', 'Bird Tweet', 'Telephone Ring',
    'Helicopter', 'Applause', 'Gunshot',
]

# Key orders used when the catalog is written back, so diffs stay small.
ENTRY_ORDER = ['id', 'title', 'dir', 'midi', 'date', 'relation', 'described', 'measured']
DESCRIBED_ORDER = ['function', 'format', 'emotion', 'tonic', 'mode', 'key_text', 'tempo_bpm',
                   'tempo_text', 'meter', 'meters', 'form', 'form_tags', 'harmonic_language',
                   'harmonic_tags', 'signature_rhythms', 'rhythm_tags', 'lead_colors',
                   'lead_tracks', 'palette', 'palette_tags', 'families', 'motif',
                   'dynamic_shape', 'shape_tag', 'register', 'register_tag', 'loop', 'notes']
TOP_ORDER = ['version', 'updated', 'director_notes', 'cues']


class CatalogError(Exception):
    """A problem with the command's input; main prints it on one line and exits 3."""


# ---------------------------------------------------------------------------------------------
# Small maths helpers
# ---------------------------------------------------------------------------------------------

def pearson(a, b):
    """Pearson correlation of two equal-length lists, or None when either is constant."""
    n = len(a)
    if n < 2 or n != len(b):
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va <= 1e-12 or vb <= 1e-12:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def ranks(values):
    """Ranks 1..n of values, ties sharing their average rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def spearman(a, b):
    """Spearman rank correlation, or None when either list is constant."""
    return pearson(ranks(a), ranks(b))


def cosine(a, b):
    """Cosine similarity of two dicts (missing keys = 0) or two lists; None for a zero vector."""
    if isinstance(a, dict):
        keys = set(a) | set(b)
        a = [float(a.get(k, 0) or 0) for k in keys]
        b = [float(b.get(k, 0) or 0) for k in keys]
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return None
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def jaccard(a, b):
    """Jaccard index of two lists as lowercased sets, or None when both are empty or missing."""
    sa = {str(x).strip().lower() for x in (a or [])}
    sb = {str(x).strip().lower() for x in (b or [])}
    if not sa or not sb:
        return None
    return len(sa & sb) / len(sa | sb)


def percentile(values, p):
    """Linear-interpolation percentile (0..100) of a list of numbers."""
    s = sorted(values)
    if not s:
        return None
    k = (len(s) - 1) * p / 100
    lo = math.floor(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def weighted_percentile(pairs, p):
    """The value at share p (0..1) of the total weight, from (value, weight) pairs."""
    pairs = sorted(pairs)
    total = sum(w for _, w in pairs)
    if total <= 0:
        return None
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= p * total - 1e-12:
            return v
    return pairs[-1][0]


def shares(counter, keys):
    """Turn counts into shares (3 decimals) over the given key order."""
    total = sum(counter.get(k, 0) for k in keys)
    return {k: round(counter.get(k, 0) / total, 3) if total else 0.0 for k in keys}


def pitch_name(pitch):
    """Name of a MIDI note with flat spellings except F# and C#, C4 = 60 (e.g. 51 -> Eb3)."""
    return f'{PITCH_NAMES[pitch % 12]}{pitch // 12 - 1}'


def pc_of(name):
    """Pitch class of a note name such as C, F#, Eb, Bb, E♭; None if it cannot be read."""
    if not name:
        return None
    s = str(name).strip()
    letter = s[:1].upper()
    if letter not in LETTER_PC:
        return None
    pc = LETTER_PC[letter]
    for ch in s[1:]:
        if ch in '#♯':
            pc += 1
        elif ch in 'b♭':
            pc -= 1
        else:
            break
    return pc % 12


def key_name(pc, mode):
    """Conventional tonic spelling of a key, e.g. (3, 'minor') -> 'Eb', (6, 'major') -> 'F#'."""
    return (MINOR_KEY_NAMES if mode_family(mode) == 'minor' else MAJOR_KEY_NAMES)[pc % 12]


def mode_family(mode):
    """Map a mode name to its family: minor kinds -> minor, major/ionian -> major, church modes
    to themselves, anything else to its lowercased string."""
    if mode is None:
        return None
    s = str(mode).strip().lower()
    if s in ('major', 'ionian'):
        return 'major'
    if s in CHURCH_MODES and s != 'aeolian':
        return s
    if s == 'aeolian' or 'minor' in s:
        return 'minor'
    if 'major' in s:
        return 'major'
    return s


def tempo_band(bpm):
    """The tempo band label of a bpm value."""
    if bpm is None:
        return None
    if bpm < 60:
        return '<60'
    if bpm >= 160:
        return '160+'
    lo = int(bpm // 20 * 20)
    return f'{lo}-{lo + 19}'


def program_family(program, ch):
    """GM family of a program number; channel index 9 is always drums."""
    if ch == DRUM_CH:
        return 'drums'
    p = program
    if p <= 7:
        return 'keys'
    if p <= 15:
        return 'mallets-bells'
    if p <= 23:
        return 'organ'
    if p <= 31:
        return 'guitar'
    if p <= 39:
        return 'bass'
    if p <= 45 or 48 <= p <= 51:
        return 'strings'
    if p == 46:
        return 'harp'
    if p == 47:
        return 'timpani'
    if p <= 54:
        return 'choir'
    if p == 55:
        return 'orch-hit'
    names = ['brass', 'reeds', 'flutes', 'synth-lead', 'synth-pad', 'synth-fx', 'world',
             'percussion', 'sfx']
    return names[(p - 56) // 8]


def sparkline(values):
    """A 16-character bar sketch of 0..1 values (empty string when there are none)."""
    if not values:
        return ''
    return ''.join(SPARK[max(0, min(7, int(round(v * 7))))] for v in values)


# ---------------------------------------------------------------------------------------------
# Reading the MIDI file
# ---------------------------------------------------------------------------------------------

@dataclass
class N:
    """One note in ticks, with its line (track, port, channel) and the state at its onset."""
    on: int
    off: int
    pitch: int
    vel: int
    track: int
    port: int
    ch: int
    program: int = 0
    bank: int = 0
    cc7: int = 100
    cc11: int = 127

    @property
    def drum(self):
        """True for notes on channel index 9."""
        return self.ch == DRUM_CH

    @property
    def line(self):
        """The line this note belongs to: (track index, port, channel)."""
        return (self.track, self.port, self.ch)


def read_score(path):
    """Parse a MIDI file into notes with program/bank/CC7/CC11 at onset, time signatures and texts.

    Returns (midi, notes, timesigs {tick: (n, d)}, texts {meta type: [(tick, text)]}).
    """
    midi = midifile.parse(path)
    if midi.division & 0x8000:
        raise ValueError(f'{path}: SMPTE time division is not supported')
    notes, timesigs = [], {}
    texts = {0x01: [], 0x06: [], 0x07: []}
    controls = {}   # (port, ch, kind) -> [(tick, seq, value)], kind = 'program' or a CC number
    seq = 0
    for t in midi.tracks:
        port = 0
        open_notes = {}
        last_tick = t.events[-1].tick if t.events else 0
        for e in t.events:
            seq += 1
            if e.kind == 'meta':
                if e.meta == 0x21 and e.data:
                    port = e.data[0]
                elif e.meta == 0x58 and len(e.data) >= 2:
                    timesigs[e.tick] = (e.data[0], 2 ** e.data[1])
                elif e.meta in texts:
                    texts[e.meta].append((e.tick, e.data.decode('utf-8', errors='replace')))
            elif e.kind == 'note_on':
                open_notes.setdefault((e.ch, e.d1), []).append((e.tick, e.d2, port))
            elif e.kind == 'note_off':
                starts = open_notes.get((e.ch, e.d1))
                if starts:
                    on, vel, p = starts.pop(0)
                    notes.append(N(on, e.tick, e.d1, vel, t.index, p, e.ch))
            elif e.kind == 'cc' and e.d1 in (0, 7, 11):
                controls.setdefault((port, e.ch, e.d1), []).append((e.tick, seq, e.d2))
            elif e.kind == 'program':
                controls.setdefault((port, e.ch, 'program'), []).append((e.tick, seq, e.d1))
        for (ch, pitch), starts in open_notes.items():
            for on, vel, p in starts:
                notes.append(N(on, max(on, last_tick), pitch, vel, t.index, p, ch))

    # State on each (port, channel) at each note's onset; a control at the onset tick applies.
    lookup = {}
    for key, evs in controls.items():
        evs.sort()
        lookup[key] = ([ev[0] for ev in evs], [ev[2] for ev in evs])

    def at(port, ch, kind, tick, default):
        """The last value of a control at or before tick on (port, ch), or default."""
        if (port, ch, kind) not in lookup:
            return default
        ticks, vals = lookup[(port, ch, kind)]
        i = bisect.bisect_right(ticks, tick) - 1
        return vals[i] if i >= 0 else default

    for n in notes:
        n.program = at(n.port, n.ch, 'program', n.on, 0)
        n.bank = at(n.port, n.ch, 0, n.on, 0)
        n.cc7 = at(n.port, n.ch, 7, n.on, 100)
        n.cc11 = at(n.port, n.ch, 11, n.on, 127)
    notes.sort(key=lambda n: (n.on, n.pitch, n.track))
    return midi, notes, timesigs, texts


def bar_grid(timesigs, ppq, end_tick):
    """Bars as (start tick, length in ticks, 'n/d') from tick 0 past end_tick.

    A time signature change that falls inside a bar cuts that bar short and starts a new one.
    """
    ts = sorted(timesigs.items())
    if not ts or ts[0][0] != 0:
        ts.insert(0, (0, (4, 4)))
    bars = []
    for i, (tick, (n, d)) in enumerate(ts):
        seg_end = ts[i + 1][0] if i + 1 < len(ts) else None
        length = n * ppq * 4 / d
        t0 = tick
        while (seg_end is None and t0 <= end_tick) or (seg_end is not None and t0 < seg_end):
            cut = length if seg_end is None else min(length, seg_end - t0)
            bars.append((t0, cut, f'{n}/{d}'))
            t0 += length
    return bars


class Grid:
    """Bar lookups on a bar grid: which bar holds a tick, and a tick's position in bars."""

    def __init__(self, bars):
        """Keep the bars and their start ticks."""
        self.bars = bars
        self.starts = [b[0] for b in bars]

    def index(self, tick):
        """0-based index of the bar holding tick."""
        return max(0, bisect.bisect_right(self.starts, tick) - 1)

    def pos(self, tick):
        """1-based bar position: an int on a barline, else bar + fraction (2 decimals)."""
        i = self.index(tick)
        start, length, _ = self.bars[i]
        frac = (tick - start) / length if length else 0
        return i + 1 if abs(frac) < 1e-9 else round(i + 1 + frac, 2)


# ---------------------------------------------------------------------------------------------
# Measuring
# ---------------------------------------------------------------------------------------------

def estimate_key(hist):
    """Best and second-best Krumhansl-Kessler keys of a 12-bin pitch-class histogram.

    Returns a list of (r, tonic pc, mode) sorted best first.
    """
    out = []
    for tonic in range(12):
        rot = [hist[(tonic + i) % 12] for i in range(12)]
        for mode, prof in (('major', KK_MAJOR), ('minor', KK_MINOR)):
            r = pearson(rot, prof)
            out.append((r if r is not None else -1.0, tonic, mode))
    out.sort(key=lambda x: -x[0])
    return out


def monophonic_share(line_notes, ppq):
    """Share of a line's notes that overlap no other note of the line by more than 1/8 beat."""
    ns = sorted(line_notes, key=lambda n: n.on)
    poly = [False] * len(ns)
    tol = MONO_OVERLAP * ppq
    for i, a in enumerate(ns):
        for j in range(i + 1, len(ns)):
            b = ns[j]
            if b.on >= a.off:
                break
            if min(a.off, b.off) - b.on > tol:
                poly[i] = poly[j] = True
    return 1 - sum(poly) / len(ns) if ns else 0.0


def merged_onsets(ticks, ppq):
    """Sorted onsets in beats with onsets within 1/32 beat of the previous kept one merged away."""
    out = []
    for t in sorted(ticks):
        b = t / ppq
        if not out or b - out[-1] >= MERGE - 1e-9:
            out.append(b)
    return out


def ioi_bucket(ioi):
    """Bucket label of an inter-onset interval in beats."""
    if ioi >= 2:
        return '2+'
    if ioi >= 1:
        return '1-2'
    if ioi >= 0.5:
        return '0.5-1'
    if ioi >= 0.25:
        return '0.25-0.5'
    return '<0.25'


def interval_bucket(i):
    """Bucket label of an absolute melodic interval in semitones."""
    i = abs(i)
    if i <= 7:
        return str(i)
    return '8-11' if i <= 11 else '12+'


def find_lead(notes, names, ppq, track_names):
    """Pick the lead notes: tracks named in names (case-insensitive, exact name first, then
    substring), else the heuristic line. Returns (list of notes, list of track names) or None."""
    pitched = [n for n in notes if not n.drum]
    if names:
        chosen = set()
        for want in names:
            w = want.strip().lower()
            exact = {i for i, nm in track_names.items() if nm.lower() == w}
            chosen |= exact or {i for i, nm in track_names.items() if w and w in nm.lower()}
        lead = [n for n in pitched if n.track in chosen]
        if lead:
            tracks = [track_names[i] for i in sorted(chosen) if any(n.track == i for n in lead)]
            return lead, tracks
    by_line = {}
    for n in pitched:
        by_line.setdefault(n.line, []).append(n)
    best, best_score = None, None
    for line, ns in by_line.items():
        if len(ns) < 24:
            continue
        med = statistics.median(n.pitch for n in ns)
        if med < 55 or monophonic_share(ns, ppq) < 0.85:
            continue
        score = len(ns) * (med - 52)
        if best_score is None or score > best_score:
            best, best_score = line, score
    if best is None:
        return None
    return by_line[best], [track_names[best[0]]]


def lead_block(lead_notes, tracks, ppq):
    """The measured lead block: programs, family, median, interval shares."""
    seq = []
    for n in sorted(lead_notes, key=lambda n: (n.on, -n.pitch)):
        if seq and (n.on - seq[-1].on) / ppq < MERGE - 1e-9:
            if n.pitch > seq[-1].pitch:
                seq[-1] = n
            continue
        seq.append(n)
    intervals = [b.pitch - a.pitch for a, b in zip(seq, seq[1:])]
    nonzero = [i for i in intervals if i != 0]
    progs = Counter((n.bank, n.program) for n in seq)
    fams = Counter(program_family(n.program, n.ch) for n in seq)
    return {
        'tracks': tracks,
        'programs': list(dict.fromkeys(GM_NAMES[p] for (_, p), _ in progs.most_common())),
        'family': fams.most_common(1)[0][0],
        'median': pitch_name(int(round(statistics.median(n.pitch for n in seq)))),
        'notes': len(seq),
        'interval_hist': shares(Counter(interval_bucket(i) for i in intervals), INTERVAL_BUCKETS),
        'step_share': round(sum(1 for i in nonzero if abs(i) <= 2) / len(nonzero), 3)
        if nonzero else 0.0,
        'leap_share': round(sum(1 for i in nonzero if abs(i) >= 5) / len(nonzero), 3)
        if nonzero else 0.0,
        'up_share': round(sum(1 for i in nonzero if i > 0) / len(nonzero), 3) if nonzero else 0.0,
    }


def energy_shape16(db, bars):
    """16-point shape of the per-bar energy: clip at -40 dB, average 16 equal bins (fractional bar
    weights, or linear interpolation when there are fewer than 16 bars), normalise to 0..1."""
    v = [max(SHAPE_CLIP, x) for x in db[:bars]]
    if not v:
        return []
    out = []
    if bars < 16:
        for k in range(16):
            x = (k + 0.5) * bars / 16 - 0.5     # in bar-centre units
            if x <= 0:
                out.append(v[0])
            elif x >= bars - 1:
                out.append(v[-1])
            else:
                i = int(math.floor(x))
                out.append(v[i] + (v[i + 1] - v[i]) * (x - i))
    else:
        for k in range(16):
            lo, hi = k * bars / 16, (k + 1) * bars / 16
            acc = wsum = 0.0
            for i in range(int(math.floor(lo)), min(bars, int(math.ceil(hi)))):
                w = min(hi, i + 1) - max(lo, i)
                if w > 0:
                    acc += v[i] * w
                    wsum += w
            out.append(acc / wsum if wsum else v[-1])
    lo, hi = min(out), max(out)
    if hi - lo < 1e-9:
        return [0.5] * 16
    return [round((x - lo) / (hi - lo), 3) for x in out]


def measure(path, lead_names=None, tonic=None, mode=None):
    """Measure the musical fingerprint of a MIDI file. Returns the measured block (a dict).

    lead_names picks the lead tracks by name; tonic and mode (the composer's analysis) set the
    rotation of degree_hist and the scale for out_of_scale_share.
    """
    midi, notes, timesigs, texts = read_score(path)
    ppq = midi.division
    track_names = {t.index: t.name for t in midi.tracks}
    last_off = max((n.off for n in notes), default=0)
    max_tick = max([last_off] + [e.tick for t in midi.tracks for e in t.events[-1:]]
                   + list(timesigs) + [t for t, _ in midi.tempo])
    grid = Grid(bar_grid(timesigs, ppq, max_tick + 1))
    nbars = grid.index(max(last_off - 1, 0)) + 1 if notes else 0
    pitched = [n for n in notes if not n.drum]
    drums = [n for n in notes if n.drum]

    def beats(n):
        """Duration of a note in beats."""
        return (n.off - n.on) / ppq

    m = {'file': os.path.relpath(os.path.abspath(path), REPO) if
         os.path.abspath(path).startswith(REPO + os.sep) else path}
    m['ppq'] = ppq
    m['tracks_with_notes'] = len({n.track for n in notes})
    m['lines'] = len({n.line for n in notes})
    m['ports'] = sorted({n.port for n in notes})
    m['channels_used'] = len({(n.port, n.ch) for n in notes})
    m['notes_total'] = len(notes)
    events = sorted([(n.on, 1) for n in notes] + [(n.off, -1) for n in notes])
    cur = poly = 0
    for _, d in events:
        cur += d
        poly = max(poly, cur)
    m['max_polyphony'] = poly

    # Tempo.
    last_off_s = midi.tick_to_s(last_off)
    m['tempo_map'] = [[grid.pos(t), round(60000000 / us, 2)] for t, us in midi.tempo]
    segs = []
    for i, (t, us) in enumerate(midi.tempo):
        s0 = midi.tick_to_s(t)
        s1 = midi.tick_to_s(midi.tempo[i + 1][0]) if i + 1 < len(midi.tempo) else last_off_s
        s1 = min(s1, last_off_s)
        if s1 > s0:
            segs.append((60000000 / us, s1 - s0))
    bpms = [b for b, _ in segs] or [60000000 / midi.tempo[0][1]]
    m['tempo_main'] = round(weighted_percentile(segs, 0.5) if segs else bpms[0], 2)
    m['tempo_min'] = round(min(bpms), 2)
    m['tempo_max'] = round(max(bpms), 2)

    # Meter and bars.
    ts_list = sorted(timesigs.items()) or [(0, (4, 4))]
    if ts_list[0][0] != 0:
        ts_list.insert(0, (0, (4, 4)))
    m['time_signatures'] = [[grid.pos(t), f'{n}/{d}'] for t, (n, d) in ts_list]
    counts = Counter(b[2] for b in grid.bars[:max(nbars, 1)])
    order = list(dict.fromkeys(b[2] for b in grid.bars[:max(nbars, 1)]))
    m['meter_main'] = max(order, key=lambda s: (counts[s], -order.index(s)))
    m['meters'] = list(dict.fromkeys(s for _, s in m['time_signatures']
                                     if any(b[2] == s for b in grid.bars[:max(nbars, 1)])))
    m['bars'] = nbars
    m['duration_s'] = round(last_off_s, 3)

    # Markers and loop.
    marks = texts[0x06] or texts[0x01] or texts[0x07]
    m['markers'] = [[grid.index(t) + 1, txt] for t, txt in sorted(marks, key=lambda x: x[0])]
    start = next((b for b, txt in m['markers'] if 'loop start' in txt.lower()), None)
    end = next((b for b, txt in m['markers'] if 'loop end' in txt.lower()), None)
    m['loop'] = {'start_bar': start, 'end_bar': end} if start is not None or end is not None \
        else None

    # Key and degrees.
    hist = [0.0] * 12
    for n in pitched:
        hist[n.pitch % 12] += min(beats(n), KEY_CAP)
    total = sum(hist)
    if total > 0:
        keys = estimate_key(hist)
        (r1, t1, m1), (r2, t2, m2) = keys[0], keys[1]
        m['key_estimate'] = {'tonic': key_name(t1, m1), 'mode': m1, 'r': round(r1, 3),
                             'second': f'{key_name(t2, m2)} {m2}', 'second_r': round(r2, 3)}
        tpc = pc_of(tonic) if pc_of(tonic) is not None else t1
        fam = mode_family(mode) if mode else m1
        m['degree_hist'] = [round(hist[(tpc + i) % 12] / total, 3) for i in range(12)]
        if fam in MODE_OFFSET:
            off = MODE_OFFSET[fam]
            scale = {(x - off) % 12 for x in MAJOR_SCALE}
        else:
            scale = set(MINOR_SCALE if m1 == 'minor' else MAJOR_SCALE)
        m['out_of_scale_share'] = round(sum(hist[(tpc + i) % 12] for i in range(12)
                                            if i not in scale) / total, 3)
    else:
        m['key_estimate'] = None
        m['degree_hist'] = None
        m['out_of_scale_share'] = None

    # Families and programs.
    on_c, dur_c = Counter(), Counter()
    pon, pdur, pinfo = Counter(), Counter(), {}
    for n in notes:
        fam = program_family(n.program, n.ch)
        cap = min(beats(n), DUR_CAP)
        on_c[fam] += 1
        dur_c[fam] += cap
        key = ('drums', n.bank, n.program) if n.drum else ('pitched', n.bank, n.program)
        pon[key] += 1
        pdur[key] += cap
        pinfo[key] = fam
    ton, tdur = sum(on_c.values()), sum(dur_c.values())

    def share(on, dur):
        """Half onset share plus half capped-duration share."""
        return 0.5 * (on / ton if ton else 0) + 0.5 * (dur / tdur if tdur else 0)

    fams = {f: round(share(on_c[f], dur_c[f]), 3) for f in on_c}
    m['families'] = dict(sorted(((f, s) for f, s in fams.items() if s >= 0.005),
                                key=lambda x: (-x[1], x[0])))
    progs = []
    for key in pon:
        kind, bank, prog = key
        progs.append({'bank': bank, 'program': prog,
                      'name': f'Drum kit {prog}' if kind == 'drums' else GM_NAMES[prog],
                      'family': pinfo[key], 'share': round(share(pon[key], pdur[key]), 3)})
    m['programs'] = sorted(progs, key=lambda p: (-p['share'], p['bank'], p['program']))

    # Register.
    if pitched:
        pw = [(n.pitch, min(beats(n), DUR_CAP)) for n in pitched]
        if sum(w for _, w in pw) <= 0:
            pw = [(p, 1.0) for p, _ in pw]
        for p, label in ((0.1, 'p10'), (0.5, 'p50'), (0.9, 'p90')):
            v = weighted_percentile(pw, p)
            m[f'pitch_{label}'] = v
            m[f'pitch_{label}_name'] = pitch_name(v)
        m['lowest'] = pitch_name(min(n.pitch for n in pitched))
        m['highest'] = pitch_name(max(n.pitch for n in pitched))
    else:
        for label in ('p10', 'p50', 'p90'):
            m[f'pitch_{label}'] = m[f'pitch_{label}_name'] = None
        m['lowest'] = m['highest'] = None

    # Lead.
    found = find_lead(notes, lead_names, ppq, track_names)
    m['lead'] = lead_block(found[0], found[1], ppq) if found else None

    # Rhythm.
    by_line = {}
    for n in pitched:
        by_line.setdefault(n.line, []).append(n.on)
    iois, onsets = [], []
    for ticks in by_line.values():
        on = merged_onsets(ticks, ppq)
        onsets += on
        iois += [b - a for a, b in zip(on, on[1:])]
    m['ioi_hist'] = shares(Counter(ioi_bucket(x) for x in iois), IOI_BUCKETS)
    m['median_ioi_beats'] = round(statistics.median(iois), 3) if iois else None

    def frac(b):
        """Distance of a beat position from the nearest integer beat."""
        return abs(b - round(b))

    m['offbeat_share'] = round(sum(1 for b in onsets if frac(b) > MERGE + 1e-9) / len(onsets), 3) \
        if onsets else 0.0
    trip = 0
    for b in onsets:
        f = b - math.floor(b)
        near3 = min(abs(f - k / 3) for k in (1, 2)) <= TRIPLET_TOL
        near4 = min(abs(f - k / 4) for k in range(5)) <= TRIPLET_TOL
        trip += near3 and not near4
    m['triplet_share'] = round(trip / len(onsets), 3) if onsets else 0.0
    d_on = merged_onsets([n.on for n in drums], ppq)
    per_bar = Counter(grid.index(int(round(b * ppq))) for b in d_on)
    m['drum_onsets_per_bar'] = round(sum(per_bar.values()) / len(per_bar), 2) if per_bar else 0
    m['drum_ioi_hist'] = shares(Counter(ioi_bucket(b - a) for a, b in zip(d_on, d_on[1:])),
                                IOI_BUCKETS)

    # Energy curve and per-bar activity.
    energy = [0.0] * nbars
    active = [set() for _ in range(nbars)]
    has_notes = [False] * nbars
    for n in notes:
        g = (n.vel / 127) ** 2 * (n.cc11 / 127) ** 2 * (n.cc7 / 127) ** 2
        if n.drum:
            i = grid.index(n.on)
            if i < nbars:
                energy[i] += g * 0.5
                active[i].add(n.line)
                has_notes[i] = True
            continue
        i = grid.index(n.on)
        while i < nbars:
            start, length, _ = grid.bars[i]
            lo, hi = max(n.on, start), min(n.off, start + length)
            if hi > lo or (n.on == n.off and lo == n.on):
                energy[i] += g * max(0, hi - lo) / ppq
                active[i].add(n.line)
                has_notes[i] = True
            if start + length >= n.off:
                break
            i += 1
    emax = max(energy, default=0)
    db = [max(ENERGY_FLOOR, 10 * math.log10(e / emax)) if e > 0 and emax > 0 else ENERGY_FLOOR
          for e in energy]
    m['energy_db_per_bar'] = [round(x, 1) for x in db]
    if nbars and emax > 0:
        peak = energy.index(emax) + 1
        m['peak_bar'] = peak
        m['peak_position'] = round((peak - 0.5) / nbars, 3)
        rho = spearman(list(range(1, peak + 1)), db[:peak]) if peak >= 4 else None
        m['build_rho'] = round(rho, 3) if rho is not None else None
        sounding = [x for x, h in zip(db, has_notes) if h]
        m['dynamic_range_db'] = round(percentile(sounding, 95) - percentile(sounding, 5), 1)
        m['energy_shape16'] = energy_shape16(db, nbars)
    else:
        m['peak_bar'] = m['peak_position'] = m['build_rho'] = None
        m['dynamic_range_db'] = None
        m['energy_shape16'] = []
    m['notes_per_bar_mean'] = round(len(notes) / nbars, 2) if nbars else 0
    m['active_lines_per_bar_mean'] = round(sum(len(a) for a in active) / nbars, 2) if nbars else 0
    return m


# ---------------------------------------------------------------------------------------------
# Feature values of a cue (described wins over measured)
# ---------------------------------------------------------------------------------------------

def parts(cue):
    """The described and measured blocks of a cue (empty dicts when missing)."""
    return cue.get('described') or {}, cue.get('measured') or {}


def cue_key(cue):
    """(tonic pitch class, mode family) of a cue, or None."""
    d, m = parts(cue)
    ke = m.get('key_estimate') or {}
    tonic = d.get('tonic') or ke.get('tonic')
    mode = d.get('mode') or ke.get('mode')
    pc = pc_of(tonic)
    if pc is None or not mode:
        return None
    return pc, mode_family(mode)


def key_label(cue):
    """A key label such as 'C minor' for overuse counts, or None."""
    k = cue_key(cue)
    return f'{key_name(k[0], k[1])} {k[1]}' if k else None


def cue_tempo(cue):
    """Main tempo of a cue in bpm, or None."""
    d, m = parts(cue)
    t = d.get('tempo_bpm')
    if isinstance(t, (int, float)) and t > 0:
        return float(t)
    t = m.get('tempo_main')
    return float(t) if t else None


def cue_meter(cue):
    """(main meter, list of meters) of a cue; (None, []) when unknown."""
    d, m = parts(cue)
    main = d.get('meter') or m.get('meter_main')
    meters = d.get('meters') or (m.get('meters') if not d.get('meter') else None) or \
        ([main] if main else [])
    return (str(main).strip() if main else None), [str(x).strip() for x in meters]


def cue_families(cue):
    """Family shares of a cue (described families win), or None."""
    d, m = parts(cue)
    return d.get('families') or m.get('families') or None


def cue_values(cue):
    """The values of a cue that overuse counting looks at: {category: set of values}."""
    d, _ = parts(cue)
    out = {}
    k = key_label(cue)
    if k:
        out['key'] = {k}
    band = tempo_band(cue_tempo(cue))
    if band:
        out['tempo band'] = {band}
    meter = cue_meter(cue)[0]
    if meter:
        out['meter'] = {meter}
    if d.get('shape_tag'):
        out['shape'] = {d['shape_tag']}
    if d.get('function'):
        out['function'] = {d['function']}
    for cat, field in (('lead color', 'lead_colors'), ('harmonic tag', 'harmonic_tags'),
                       ('rhythm tag', 'rhythm_tags'), ('form tag', 'form_tags')):
        vals = {str(x).strip().lower() for x in (d.get(field) or []) if str(x).strip()}
        if vals:
            out[cat] = vals
    return out


# ---------------------------------------------------------------------------------------------
# Similarity
# ---------------------------------------------------------------------------------------------

def key_score(a, b):
    """Key sameness of two (tonic pc, mode family) pairs."""
    (ta, ma), (tb, mb) = a, b
    if ta == tb and ma == mb:
        return 1.0
    if ta == tb:
        return 0.6
    if ma in MODE_OFFSET and mb in MODE_OFFSET and \
            (ta - MODE_OFFSET[ma]) % 12 == (tb - MODE_OFFSET[mb]) % 12:
        return 0.5
    if ma == mb:
        return 0.25
    return 0.0


def tempo_score(t1, t2):
    """Tempo sameness on a log scale, with half credit for double and half time."""
    def s(x, y):
        """Plain log-distance score."""
        return max(0.0, 1 - abs(math.log(x / y)) / math.log(1.3))
    return max(s(t1, t2), 0.5 * s(t1, t2 * 2), 0.5 * s(t1, t2 / 2))


def meter_score(a, b):
    """Meter sameness of two (main, meters) pairs."""
    (ma, la), (mb, lb) = a, b
    if ma == mb:
        s = 1.0
    elif ma in DUPLE_METERS and mb in DUPLE_METERS:
        s = 0.8
    elif ma in TRIPLE_METERS and mb in TRIPLE_METERS:
        s = 0.5
    else:
        s = 0.0
    if len(la) > 1 or len(lb) > 1:
        s *= 0.8
    return s


def motif_score(a, b):
    """1 - weighted Levenshtein distance / max length of two signed interval lists (first 8)."""
    a, b = list(a)[:8], list(b)[:8]
    n, m = len(a), len(b)
    if not n or not m:
        return None
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = float(i)
    for j in range(m + 1):
        dp[0][j] = float(j)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sub = min(1.0, abs(a[i - 1] - b[j - 1]) / 4)
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + sub)
    return max(0.0, 1 - dp[n][m] / max(n, m))


def feature_scores(a, b):
    """Score every feature both cues have. Returns {feature: score 0..1}."""
    da, ma = parts(a)
    db, mb = parts(b)
    out = {}
    ka, kb = cue_key(a), cue_key(b)
    if ka and kb:
        out['key'] = key_score(ka, kb)
    ta, tb = cue_tempo(a), cue_tempo(b)
    if ta and tb:
        out['tempo'] = tempo_score(ta, tb)
    mta, mtb = cue_meter(a), cue_meter(b)
    if mta[0] and mtb[0]:
        out['meter'] = meter_score(mta, mtb)
    fa, fb = cue_families(a), cue_families(b)
    if fa and fb:
        c = cosine(fa, fb)
        if c is not None:
            out['palette'] = max(0.0, c)
    j = jaccard(da.get('lead_colors'), db.get('lead_colors'))
    if j is not None:
        out['lead'] = j
    elif ma.get('lead') and mb.get('lead'):
        out['lead'] = 1.0 if ma['lead'].get('family') == mb['lead'].get('family') else 0.0
    if ma.get('pitch_p50') is not None and mb.get('pitch_p50') is not None:
        out['register'] = 1 - min(1.0, abs(ma['pitch_p50'] - mb['pitch_p50']) / 12)
    if ma.get('ioi_hist') and mb.get('ioi_hist') and ma.get('offbeat_share') is not None \
            and mb.get('offbeat_share') is not None:
        c = cosine([ma['ioi_hist'].get(k, 0) for k in IOI_BUCKETS],
                   [mb['ioi_hist'].get(k, 0) for k in IOI_BUCKETS])
        if c is not None:
            out['rhythm'] = 0.7 * c + 0.3 * (1 - abs(ma['offbeat_share'] - mb['offbeat_share']))
    j = jaccard(da.get('rhythm_tags'), db.get('rhythm_tags'))
    if j is not None:
        out['figures'] = j
    sa, sb = ma.get('energy_shape16'), mb.get('energy_shape16')
    if sa and sb and len(sa) == len(sb):
        r = pearson(sa, sb)
        out['shape'] = max(0.0, r) if r is not None else (1.0 if sa == sb else 0.0)
    elif da.get('shape_tag') and db.get('shape_tag'):
        out['shape'] = 1.0 if da['shape_tag'] == db['shape_tag'] else 0.0
    tags = jaccard(da.get('harmonic_tags'), db.get('harmonic_tags'))
    deg = None
    if ma.get('degree_hist') and mb.get('degree_hist'):
        c = cosine(ma['degree_hist'], mb['degree_hist'])
        if c is not None:
            deg = max(0.0, (c - 0.7) / 0.3)
    if tags is not None and deg is not None:
        out['harmony'] = 0.6 * tags + 0.4 * deg
    elif tags is not None:
        out['harmony'] = tags
    elif deg is not None:
        out['harmony'] = deg
    j = jaccard(da.get('form_tags'), db.get('form_tags'))
    if j is not None:
        out['form'] = j
    ia = (da.get('motif') or {}).get('intervals')
    ib = (db.get('motif') or {}).get('intervals')
    if ia and ib:
        s = motif_score(ia, ib)
        if s is not None:
            out['motif'] = s
    return {k: round(min(1.0, max(0.0, v)), 3) for k, v in out.items()}


def sameness(a, b):
    """Sameness of two cues: weighted mean of the feature scores, with shared and differing axes."""
    f = feature_scores(a, b)
    wsum = sum(WEIGHTS[k] for k in f)
    score = sum(WEIGHTS[k] * v for k, v in f.items()) / wsum if wsum else 0.0
    return {
        'score': round(score, 3),
        'features': f,
        'features_used': [k for k in WEIGHTS if k in f],
        'shared': [k for k in WEIGHTS if k in f and f[k] >= SHARED_AXIS],
        'differing_big': sum(1 for k in BIG_AXES if k in f and f[k] < DIFFERING_AXIS),
    }


def verdict_for(s, fail=FAIL_SAMENESS, revise=REVISE_SAMENESS,
                revise_min=REVISE_MIN_DIFFERING):
    """PASS, REVISE or FAIL for one sameness result against an unrelated cue.

    revise_min is how many big axes must differ to escape REVISE (see revise_min_for).
    """
    if s['score'] >= fail or s['differing_big'] < FAIL_MIN_DIFFERING:
        return 'FAIL'
    if s['score'] >= revise or s['differing_big'] < revise_min:
        return 'REVISE'
    return 'PASS'


def genre_function(cue):
    """The cue's described function when it is battle-type (in GENRE_FUNCTIONS), else None."""
    d, _ = parts(cue)
    f = str(d.get('function') or '').strip().lower()
    return f if f in GENRE_FUNCTIONS else None


def revise_min_for(cue, override=None):
    """How many big axes must differ for a cue to escape REVISE, and why, as (n, reason).

    An override (check's --min-differing) wins; battle-type functions get
    GENRE_REVISE_MIN_DIFFERING; everything else REVISE_MIN_DIFFERING. reason is '' for the
    plain default.
    """
    if override is not None:
        return override, 'set by --min-differing'
    f = genre_function(cue)
    if f:
        return (GENRE_REVISE_MIN_DIFFERING,
                f'lowered from {REVISE_MIN_DIFFERING} for battle-type function {f}')
    return REVISE_MIN_DIFFERING, ''


# ---------------------------------------------------------------------------------------------
# Family trees and overuse
# ---------------------------------------------------------------------------------------------

def root_of(cue_id, by_id, start_of=None):
    """Follow relation.of links from a cue to its root id.

    In a cycle of links the root is the smallest id in the cycle, so every member agrees.
    start_of overrides the first link (used for a candidate that is not in the catalog yet).
    """
    path = [cue_id]
    nxt = start_of if start_of is not None else \
        ((by_id.get(cue_id) or {}).get('relation') or {}).get('of')
    while nxt and nxt not in path:
        path.append(nxt)
        nxt = ((by_id.get(nxt) or {}).get('relation') or {}).get('of')
    if nxt:
        return min(path[path.index(nxt):])
    return path[-1]


def roots(cues):
    """{cue id: root id} for every cue."""
    by_id = {c['id']: c for c in cues}
    return {c['id']: root_of(c['id'], by_id) for c in cues}


def usage(cues):
    """{(category, value): set of root ids that use it} and the number of roots."""
    rmap = roots(cues)
    use = {}
    for c in cues:
        for cat, vals in cue_values(c).items():
            for v in vals:
                use.setdefault((cat, v), set()).add(rmap[c['id']])
    return use, len(set(rmap.values()))


def overuse_limit(nroots):
    """How many families may use a value before it counts as overused."""
    return max(OVERUSE_MIN, OVERUSE_SHARE * nroots)


def overused(cues):
    """Overused values, most used first: list of (category, value, count, number of roots)."""
    use, nroots = usage(cues)
    lim = overuse_limit(nroots)
    out = [(cat, v, len(r), nroots) for (cat, v), r in use.items() if len(r) >= lim]
    return sorted(out, key=lambda x: (-x[2], x[0], x[1]))


# ---------------------------------------------------------------------------------------------
# Catalog file
# ---------------------------------------------------------------------------------------------

def md_path(catalog_path):
    """The CATALOG.md path that sits beside a catalog .json path."""
    base, ext = os.path.splitext(catalog_path)
    return base + '.md' if ext.lower() == '.json' else catalog_path + '.md'


def load_catalog(path):
    """Read a catalog (an empty one when the file does not exist)."""
    if not os.path.exists(path):
        return {'version': 1, 'updated': today(), 'cues': []}
    cat = read_json(path, 'catalog')
    if not isinstance(cat, dict) or not isinstance(cat.get('cues', []), list):
        raise CatalogError(f'catalog has no "cues" list: {path}')
    cat.setdefault('cues', [])
    for i, c in enumerate(cat['cues']):
        if not isinstance(c, dict) or not c.get('id'):
            raise CatalogError(f'catalog cue number {i + 1} has no id: {path}')
    return cat


def today():
    """Today's date as YYYY-MM-DD."""
    return datetime.date.today().isoformat()


def ordered(d, order):
    """A copy of dict d with the keys in order first, then the others as they were."""
    out = {k: d[k] for k in order if k in d}
    out.update((k, v) for k, v in d.items() if k not in out)
    return out


def tidy_entry(e):
    """An entry with its keys (and its described keys) in the stable order."""
    e = ordered(e, ENTRY_ORDER)
    if isinstance(e.get('described'), dict):
        e['described'] = ordered(e['described'], DESCRIBED_ORDER)
    return e


def save_catalog(cat, path):
    """Write the catalog JSON (indent 2, stable key order, UTF-8) and regenerate the .md."""
    cat = dict(cat)
    cat.setdefault('version', 1)
    cat['updated'] = today()
    cat['cues'] = [tidy_entry(c) for c in cat.get('cues', [])]
    cat = ordered(cat, TOP_ORDER)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(cat, f, indent=2, ensure_ascii=False)
        f.write('\n')
    os.replace(tmp, path)
    write_md(cat, md_path(path))
    return cat


def resolve_midi(rel, catalog_path):
    """Path of a cue's MIDI: relative to the repo root, else to the catalog's folder."""
    if os.path.isabs(rel):
        return rel
    p = os.path.join(REPO, rel)
    if os.path.exists(p):
        return p
    q = os.path.join(os.path.dirname(os.path.abspath(catalog_path)), rel)
    return q if os.path.exists(q) else p


def measure_entry(entry, catalog_path, midi=None):
    """Measure an entry's MIDI (or midi) with its described lead tracks and key; store it.

    Raises CatalogError when the MIDI file does not exist.
    """
    d = entry.get('described') or {}
    path = midi or entry.get('midi')
    if not path:
        return entry
    full = midi if midi else resolve_midi(path, catalog_path)
    if not os.path.isfile(full):
        raise CatalogError(f'{entry.get("id", "entry")}: MIDI file not found: {path}')
    entry['measured'] = measure(full, d.get('lead_tracks'), d.get('tonic'), d.get('mode'))
    return entry


def read_json(path, what):
    """Read a JSON file, turning a missing file or bad JSON into a CatalogError."""
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        raise CatalogError(f'{what} not found: {path}') from None
    except json.JSONDecodeError as e:
        raise CatalogError(f'{what} is not valid JSON: {path} (line {e.lineno}: {e.msg})') \
            from None


# ---------------------------------------------------------------------------------------------
# stats
# ---------------------------------------------------------------------------------------------

def root_tempo_list(cues, rmap):
    """[[root id, tempo]] using the root cue when it is in the catalog, else its first member."""
    by_id = {c['id']: c for c in cues}
    out = []
    for r in dict.fromkeys(rmap[c['id']] for c in cues):
        cue = by_id.get(r) or next(c for c in cues if rmap[c['id']] == r)
        t = cue_tempo(cue)
        out.append([r, round(t, 1) if t else None])
    return out


def by_roots(cues, rmap, fn):
    """Counter of values over roots: each root counts once per distinct value its family uses."""
    seen = {}
    for c in cues:
        for v in fn(c) or []:
            seen.setdefault(v, set()).add(rmap[c['id']])
    return dict(sorted(((v, len(r)) for v, r in seen.items()), key=lambda x: (-x[1], str(x[0]))))


def stats(cues):
    """The sameness summary of a list of cues (a dict)."""
    rmap = roots(cues)
    nroots = len(set(rmap.values()))
    d = lambda c: parts(c)[0]  # noqa: E731

    def lower_list(field):
        """A value function returning a described list field, lowercased."""
        return lambda c: [str(x).strip().lower() for x in (d(c).get(field) or [])]

    def kl(c):
        """Key label as a one-item list."""
        k = key_label(c)
        return [k] if k else []

    st = {'cues': len(cues), 'roots': nroots,
          'functions': by_roots(cues, rmap, lambda c: [d(c)['function']] if d(c).get('function')
                                else [])}
    dist = {
        'key': by_roots(cues, rmap, kl),
        'tempo_band': by_roots(cues, rmap, lambda c: [tempo_band(cue_tempo(c))]
                               if cue_tempo(c) else []),
        'meter': by_roots(cues, rmap, lambda c: [cue_meter(c)[0]] if cue_meter(c)[0] else []),
        'shape_tag': by_roots(cues, rmap, lambda c: [d(c)['shape_tag']] if d(c).get('shape_tag')
                              else []),
        'mode_family': by_roots(cues, rmap, lambda c: [cue_key(c)[1]] if cue_key(c) else []),
        'palette_tags': by_roots(cues, rmap, lower_list('palette_tags')),
        'lead_colors': by_roots(cues, rmap, lower_list('lead_colors')),
        'harmonic_tags': by_roots(cues, rmap, lower_list('harmonic_tags')),
        'rhythm_tags': by_roots(cues, rmap, lower_list('rhythm_tags')),
        'form_tags': by_roots(cues, rmap, lower_list('form_tags')),
    }
    st['distributions'] = dist
    st['root_tempos'] = root_tempo_list(cues, rmap)

    unrel, rel = [], []
    for i in range(len(cues)):
        for j in range(i + 1, len(cues)):
            a, b = cues[i], cues[j]
            s = sameness(a, b)
            row = {'a': a['id'], 'b': b['id'], 'score': s['score'], 'shared': s['shared']}
            (rel if rmap[a['id']] == rmap[b['id']] else unrel).append(row)
    scores = [r['score'] for r in unrel]
    st['pairs'] = {
        'unrelated': len(unrel),
        'mean': round(statistics.mean(scores), 3) if scores else None,
        'median': round(statistics.median(scores), 3) if scores else None,
        'over_revise': sum(1 for x in scores if x >= REVISE_SAMENESS),
        'over_revise_share': round(sum(1 for x in scores if x >= REVISE_SAMENESS) / len(scores), 3)
        if scores else None,
        'over_fail': sum(1 for x in scores if x >= FAIL_SAMENESS),
        'over_fail_share': round(sum(1 for x in scores if x >= FAIL_SAMENESS) / len(scores), 3)
        if scores else None,
        'closest': sorted(unrel, key=lambda r: -r['score'])[:10],
        'related': len(rel),
        'related_mean': round(statistics.mean(r['score'] for r in rel), 3) if rel else None,
    }
    st['overused'] = [{'category': c, 'value': v, 'families': n, 'of': t}
                      for c, v, n, t in overused(cues)]

    used_keys = set()
    used_modes = set()
    for c in cues:
        k = cue_key(c)
        if k:
            used_keys.add(k)
            if k[1] == 'major':
                used_modes.add('ionian')
            elif k[1] == 'minor':
                used_modes.add('aeolian')
            elif k[1] in CHURCH_MODES:
                used_modes.add(k[1])
    meters_used = set()
    for c in cues:
        main, ms = cue_meter(c)
        meters_used |= set(ms) | ({main} if main else set())
        if len(ms) > 1:
            meters_used.add('mixed')
    fam_total = Counter()
    nfam = 0
    for c in cues:
        f = cue_families(c)
        if f:
            nfam += 1
            for k, v in f.items():
                fam_total[k] += float(v or 0)
    st['never_used'] = {
        'keys': [f'{key_name(pc, mo)} {mo}' for mo in ('minor', 'major') for pc in range(12)
                 if (pc, mo) not in used_keys],
        'church_modes': [mo for mo in CHURCH_MODES if mo not in used_modes],
        'meters': [x for x in NEVER_METERS if x not in meters_used],
        'tempo_bands': [b for b in TEMPO_BANDS if b not in dist['tempo_band']],
        'shape_tags': [t for t in SHAPE_TAGS if t not in dist['shape_tag']],
        'families': [f for f in FAMILIES if (fam_total[f] / nfam if nfam else 0) < 0.02],
    }
    return st


def print_stats(st):
    """Print the stats summary in plain words."""
    p = st['pairs']
    print(f'{st["cues"]} cues in {st["roots"]} families (cues sharing a root count once)')
    print('functions (by families): ' + fmt_counts(st['functions']))
    for name, dist in st['distributions'].items():
        print(f'{name.replace("_", " ")}: {fmt_counts(dist, 12)}')
    print('tempo of every family: ' + ', '.join(f'{r} {t}' for r, t in st['root_tempos']))
    print()
    if p['unrelated']:
        print(f'unrelated pairs: {p["unrelated"]}, sameness mean {p["mean"]:.3f}, median '
              f'{p["median"]:.3f}')
        print(f'  at or over {REVISE_SAMENESS:.2f}: {p["over_revise"]} '
              f'({100 * p["over_revise_share"]:.0f}%); at or over {FAIL_SAMENESS:.2f}: '
              f'{p["over_fail"]} ({100 * p["over_fail_share"]:.0f}%)')
        print('  closest unrelated pairs:')
        for r in p['closest']:
            print(f'    {r["score"]:.3f}  {r["a"]} ~ {r["b"]}  shared: '
                  f'{", ".join(r["shared"]) or "-"}')
    else:
        print('unrelated pairs: none')
    if p['related']:
        print(f'related pairs: {p["related"]}, sameness mean {p["related_mean"]:.3f}')
    print()
    print('overused:')
    for o in st['overused'] or []:
        print(f'  {o["category"]} {o["value"]}: {o["families"]} of {o["of"]} families')
    if not st['overused']:
        print('  nothing')
    print('never used yet:')
    for k, v in st['never_used'].items():
        print(f'  {k.replace("_", " ")}: {", ".join(v) or "-"}')


def fmt_counts(d, limit=None):
    """'a 3, b 2' from a {value: count} dict, optionally only the first limit items."""
    items = list(d.items())[:limit] if limit else list(d.items())
    return ', '.join(f'{k} {v}' for k, v in items) or '-'


# ---------------------------------------------------------------------------------------------
# CATALOG.md
# ---------------------------------------------------------------------------------------------

def cell(x):
    """A value made safe for a Markdown table cell."""
    if x is None or x == '' or x == []:
        return '-'
    if isinstance(x, (list, tuple)):
        x = ', '.join(str(v) for v in x)
    return str(x).replace('|', '\\|').replace('\n', ' ')


def key_text(c):
    """Key as the composer wrote it, else tonic and mode."""
    d, m = parts(c)
    if d.get('key_text'):
        return d['key_text']
    k = cue_key(c)
    return f'{key_name(k[0], k[1])} {k[1]}' if k else None


def mmss(seconds):
    """m:ss from seconds."""
    if seconds is None:
        return '-'
    s = int(round(seconds))
    return f'{s // 60}:{s % 60:02d}'


def newest_notes(cat, limit=None):
    """Director notes newest first (later-added first on the same date)."""
    notes = list(enumerate(cat.get('director_notes') or []))
    notes.sort(key=lambda x: (str(x[1].get('date') or ''), x[0]), reverse=True)
    out = [n for _, n in notes]
    return out[:limit] if limit else out


def note_line(n):
    """One director note as plain text: date, cue, the note in quotes, then the takeaway."""
    s = f'{n.get("date") or "?"}'
    if n.get('cue'):
        s += f', {n["cue"]}'
    s += f': "{n.get("note", "")}"'
    if n.get('takeaway'):
        s += f' → {n["takeaway"]}'
    return s


def write_md(cat, path):
    """Generate CATALOG.md from a catalog dict."""
    cues = cat.get('cues', [])
    st = stats(cues)
    p = st['pairs']
    L = ['# Cue catalog',
         'Generated by tools/catalog.py from CATALOG.json. Edit the described fields in '
         'CATALOG.json, then run python3 tools/catalog.py md.', '',
         f'Updated {cat.get("updated") or today()}. {st["cues"]} cues in {st["roots"]} families '
         '(revisions and arrangements share their root).', '']
    L += ['## What the director has said (director notes)', '']
    notes = newest_notes(cat)
    L += [f'- {note_line(n)}' for n in notes] or ['- (none yet)']
    L += ['', '## How alike they are', '']
    if p['unrelated']:
        L.append(f'Across {p["unrelated"]} pairs of unrelated cues the mean sameness is '
                 f'{p["mean"]:.2f} (median {p["median"]:.2f}). {p["over_revise"]} pairs '
                 f'({100 * p["over_revise_share"]:.0f}%) score {REVISE_SAMENESS:.2f} or more '
                 f'and {p["over_fail"]} ({100 * p["over_fail_share"]:.0f}%) score '
                 f'{FAIL_SAMENESS:.2f} or more.')
        if p['related']:
            L.append(f'Related pairs (same family tree) average {p["related_mean"]:.2f}, '
                     'for contrast.')
        if p['closest']:
            r = p['closest'][0]
            L.append(f'The closest unrelated pair is {r["a"]} and {r["b"]} at {r["score"]:.2f} '
                     f'(shared: {", ".join(r["shared"]) or "nothing"}).')
    else:
        L.append('There are no unrelated pairs yet.')
    if st['overused']:
        top = st['overused'][:5]
        L.append('Most overused: ' + '; '.join(f'{o["category"]} {o["value"]} '
                                              f'({o["families"]} of {o["of"]} families)'
                                              for o in top) + '.')
    L += ['', '## Overused (choose something else unless the director asks for a link)', '']
    L += [f'- {o["category"]} {o["value"]}: {o["families"]} of {o["of"]} families'
          for o in st['overused']] or ['- nothing yet']
    L += ['', '## Never used yet', '']
    for k, v in st['never_used'].items():
        L.append(f'- {k.replace("_", " ")}: {", ".join(v) or "-"}')
    L += ['', '## All cues', '',
          '| id | title | relation | function | key | bpm | meter | bars | form tags | '
          'harmonic tags | lead colors | shape |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in cues:
        d, m = parts(c)
        rel = c.get('relation') or {}
        reltxt = rel.get('type') or 'original'
        if rel.get('of'):
            reltxt += f' of {rel["of"]}'
        bpm = d.get('tempo_bpm') or m.get('tempo_main')
        shape = ' '.join(x for x in (d.get('shape_tag'), sparkline(m.get('energy_shape16')))
                         if x)
        L.append('| ' + ' | '.join(cell(x) for x in (
            c['id'], c.get('title'), reltxt, d.get('function'), key_text(c), bpm,
            cue_meter(c)[0], m.get('bars'), d.get('form_tags'), d.get('harmonic_tags'),
            d.get('lead_colors'), shape)) + ' |')
    L += ['', '## Details', '']
    for c in cues:
        d, m = parts(c)
        L.append(f'### {c.get("title", c["id"])} ({c["id"]})')
        L.append('')
        L.append(f'- Function / emotion / format: {cell(d.get("function"))} / '
                 f'{cell(d.get("emotion"))} / {cell(d.get("format"))}')
        loop = d.get('loop') or m.get('loop') or {}
        loop_txt = f'bars {loop.get("start_bar")}-{loop.get("end_bar")}' if loop else '-'
        tempo = d.get('tempo_text') or cue_tempo(c)
        L.append(f'- Key {cell(key_text(c))}; tempo {cell(tempo)}; meter '
                 f'{cell(cue_meter(c)[1] or cue_meter(c)[0])}; {cell(m.get("bars"))} bars; '
                 f'{mmss(m.get("duration_s"))}; loop {loop_txt}')
        L.append(f'- Form: {cell(d.get("form"))} (tags: {cell(d.get("form_tags"))})')
        L.append(f'- Harmonic language: {cell(d.get("harmonic_language"))} '
                 f'(tags: {cell(d.get("harmonic_tags"))})')
        L.append(f'- Signature rhythms: {cell(d.get("signature_rhythms"))} '
                 f'(tags: {cell(d.get("rhythm_tags"))})')
        mo = d.get('motif') or {}
        L.append(f'- Motif: {cell(mo.get("notes"))} (intervals {cell(mo.get("intervals"))})'
                 + (f'. {mo["text"]}' if mo.get('text') else ''))
        L.append(f'- Lead colors: {cell(d.get("lead_colors"))}; palette: {cell(d.get("palette"))}')
        fams = list((m.get('families') or {}).items())[:6]
        L.append('- Measured families: ' + (', '.join(f'{k} {100 * v:.0f}%' for k, v in fams)
                                            or '-'))
        if m.get('pitch_p50') is not None:
            L.append(f'- Register: p10 {m["pitch_p10_name"]}, p50 {m["pitch_p50_name"]}, '
                     f'p90 {m["pitch_p90_name"]}')
        else:
            L.append(f'- Register: {cell(d.get("register"))}')
        if m.get('peak_bar') is not None:
            rho = m.get('build_rho')
            L.append(f'- Dynamic shape: {cell(d.get("dynamic_shape"))}; peak bar {m["peak_bar"]}, '
                     f'build rho {rho if rho is not None else "-"}, dynamic range '
                     f'{m.get("dynamic_range_db")} dB, {sparkline(m.get("energy_shape16"))}')
        else:
            L.append(f'- Dynamic shape: {cell(d.get("dynamic_shape"))}')
        rel = c.get('relation') or {}
        L.append(f'- Relation: {rel.get("type") or "original"}'
                 + (f' of {rel["of"]}' if rel.get('of') else ''))
        L.append('')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L).rstrip() + '\n')


# ---------------------------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------------------------

def dump(obj):
    """Indented JSON text, UTF-8 characters kept."""
    return json.dumps(obj, indent=2, ensure_ascii=False)


def cmd_measure(args):
    """measure: print the measured block of one MIDI file."""
    names = [x.strip() for x in args.lead.split(',')] if args.lead else None
    if not os.path.isfile(args.midi):
        raise CatalogError(f'MIDI file not found: {args.midi}')
    m = measure(args.midi, names)
    print(dump(m))
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            f.write(dump(m) + '\n')
    return 0


def cmd_refresh(args):
    """refresh: re-measure every cue that has a MIDI file and rewrite both files."""
    cat = load_catalog(args.catalog)
    for c in cat['cues']:
        if c.get('midi'):
            measure_entry(c, args.catalog)
            print(f'measured {c["id"]}')
    save_catalog(cat, args.catalog)
    print(f'wrote {args.catalog} and {md_path(args.catalog)}')
    return 0


def cmd_add(args):
    """add: measure one entry, insert it or replace the cue with the same id, write both files."""
    entry = read_json(args.entry, 'entry')
    if not isinstance(entry, dict) or not entry.get('id') or not entry.get('title'):
        raise CatalogError(f'an entry needs an id and a title: {args.entry}')
    if not entry.get('midi'):
        raise CatalogError(f'{entry["id"]}: an entry being added needs its "midi" file '
                           '(use check for a plan)')
    cat = load_catalog(args.catalog)
    measure_entry(entry, args.catalog)
    for i, c in enumerate(cat['cues']):
        if c['id'] == entry['id']:
            merged = dict(c)
            merged.update(entry)
            cat['cues'][i] = merged
            print(f'replaced {entry["id"]}')
            break
    else:
        cat['cues'].append(entry)
        print(f'added {entry["id"]}')
    save_catalog(cat, args.catalog)
    print(f'wrote {args.catalog} and {md_path(args.catalog)}')
    return 0


def load_candidate(args, cat):
    """The candidate cue for check: an entry JSON or a .mid file, measured when it has MIDI."""
    if args.midi and not os.path.isfile(args.midi):
        raise CatalogError(f'--midi file not found: {args.midi}')
    if args.candidate.lower().endswith(('.mid', '.midi')):
        if not os.path.isfile(args.candidate):
            raise CatalogError(f'MIDI file not found: {args.candidate}')
        real = os.path.realpath(args.candidate)
        for c in cat['cues']:
            if c.get('midi') and os.path.realpath(resolve_midi(c['midi'], args.catalog)) == real:
                cand = json.loads(json.dumps(c))
                break
        else:
            stem = os.path.splitext(os.path.basename(args.candidate))[0]
            cand = {'id': stem, 'title': stem}
        return measure_entry(cand, args.catalog, midi=args.midi or args.candidate)
    cand = read_json(args.candidate, 'candidate')
    if not isinstance(cand, dict):
        raise CatalogError(f'candidate is not a JSON object: {args.candidate}')
    cand.setdefault('id', 'candidate')
    cand.setdefault('title', cand['id'])
    if args.midi:
        measure_entry(cand, args.catalog, midi=args.midi)
    elif cand.get('midi'):
        if os.path.isfile(resolve_midi(cand['midi'], args.catalog)):
            measure_entry(cand, args.catalog)
        else:
            # A plan is written before composing, so its MIDI may not exist yet.
            print(f'midi not written yet ({cand["midi"]}); comparing the described fields only')
            cand.pop('measured', None)
    return cand


def cmd_check(args):
    """check: score a candidate against the catalog and print the verdict (exit 0/1/2)."""
    cat = load_catalog(args.catalog)
    cand = load_candidate(args, cat)
    exclude = {x.strip() for x in (args.exclude or '').split(',') if x.strip()}
    unknown = sorted(exclude - {c['id'] for c in cat['cues']})
    if unknown:
        raise CatalogError(f'--exclude names ids not in the catalog: {", ".join(unknown)}')
    others = [c for c in cat['cues'] if c['id'] != cand['id']]
    by_id = {c['id']: c for c in others}
    cand_root = root_of(cand['id'], by_id, (cand.get('relation') or {}).get('of'))
    rmap = roots(others)
    revise_min, revise_why = revise_min_for(cand, args.min_differing)

    rows = []
    for c in others:
        if c['id'] in exclude:
            continue
        s = sameness(cand, c)
        s['id'] = c['id']
        s['title'] = c.get('title')
        s['related'] = rmap[c['id']] == cand_root
        s['verdict'] = None if s['related'] else verdict_for(s, args.fail, args.revise,
                                                             revise_min)
        rows.append(s)
    rows.sort(key=lambda r: -r['score'])
    unrel = [r for r in rows if not r['related']]
    rel = [r for r in rows if r['related']]

    k = key_label(cand)
    t = cue_tempo(cand)
    print(f'candidate {cand["id"]} ({cand.get("title")}): key {k or "-"}, tempo '
          f'{t if t else "-"}, meter {cue_meter(cand)[0] or "-"}'
          + ('' if cand.get('measured') else ' (plan only, no MIDI measured)'))
    print(f'compared with {len(unrel)} unrelated cues; thresholds: FAIL at {args.fail:.2f} or '
          f'fewer than {FAIL_MIN_DIFFERING} big axes differing, REVISE at {args.revise:.2f} or '
          f'fewer than {revise_min}' + (f' ({revise_why})' if revise_why else ''))
    print()
    print(f'nearest {min(NEAREST, len(unrel))} unrelated cues:')
    for r in unrel[:NEAREST]:
        feats = ' '.join(f'{f} {r["features"][f]:.2f}' for f in r['features_used'])
        print(f'  {r["score"]:.3f} {r["verdict"]:<6} {r["id"]}: big axes differing '
              f'{r["differing_big"]}, shared: {", ".join(r["shared"]) or "-"}')
        print(f'         {feats}')
    if not unrel:
        print('  none')
    print()
    print('relatives (same family tree, not counted in the verdict):')
    for r in rel:
        print(f'  {r["score"]:.3f} {r["id"]}: shared: {", ".join(r["shared"]) or "-"}')
    if not rel:
        print('  none')
    print()

    use, nroots = usage(others)
    lim = overuse_limit(nroots)
    warns = []
    for cat_name, vals in cue_values(cand).items():
        for v in sorted(vals):
            n = len(use.get((cat_name, v), ()))
            if n >= lim:
                warns.append((cat_name, v, n))
    print('overuse warnings:')
    for cat_name, v, n in sorted(warns, key=lambda w: -w[2]):
        print(f'  OVERUSED {cat_name} {v}: {n} of {nroots} families')
    if not warns:
        print('  none')
    print()

    order = {'PASS': 0, 'REVISE': 1, 'FAIL': 2}
    worst = max((r['verdict'] for r in unrel), key=lambda v: order[v], default='PASS')
    culprits = [r for r in unrel if r['verdict'] == worst and worst != 'PASS']
    why = ''
    if culprits:
        why = ' (' + '; '.join(f'{r["id"]} {r["score"]:.2f}, {r["differing_big"]} big axes '
                               'differ' for r in culprits[:4]) + ')'
    print(f'verdict: {worst}{why}')

    notes = newest_notes(cat, REMEMBER)
    if notes:
        print()
        print('Remember:')
        for n in notes:
            print(f'  {note_line(n)}')

    if args.json:
        out = {'candidate': cand['id'], 'verdict': worst, 'revise_min_differing': revise_min,
               'nearest': unrel[:NEAREST], 'unrelated': unrel, 'relatives': rel,
               'overused': [{'category': c, 'value': v, 'families': n, 'of': nroots}
                            for c, v, n in warns],
               'remember': notes}
        with open(args.json, 'w', encoding='utf-8') as f:
            f.write(dump(out) + '\n')
    return order[worst]


def cmd_stats(args):
    """stats: print (and optionally write) the sameness summary of the catalog."""
    cat = load_catalog(args.catalog)
    st = stats(cat['cues'])
    print_stats(st)
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            f.write(dump(st) + '\n')
    return 0


def cmd_md(args):
    """md: regenerate CATALOG.md only."""
    cat = load_catalog(args.catalog)
    write_md(cat, md_path(args.catalog))
    print(f'wrote {md_path(args.catalog)}')
    return 0


def cmd_note(args):
    """note: append one director note to the catalog and regenerate the md."""
    cat = load_catalog(args.catalog)
    if args.cue and args.cue not in {c['id'] for c in cat['cues']}:
        raise CatalogError(f'--cue {args.cue} is not in the catalog')
    if args.date:
        try:
            datetime.date.fromisoformat(args.date)
        except ValueError:
            raise CatalogError(f'--date must be YYYY-MM-DD: {args.date}') from None
    note = {'date': args.date or today(), 'cue': args.cue, 'note': args.text,
            'takeaway': args.takeaway}
    cat.setdefault('director_notes', []).append(note)
    save_catalog(cat, args.catalog)
    print(f'noted: {note_line(note)}')
    return 0


def min_differing_arg(text):
    """argparse type for --min-differing: a whole number from FAIL_MIN_DIFFERING to 8."""
    try:
        n = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f'must be a whole number, got {text!r}') from None
    if not FAIL_MIN_DIFFERING <= n <= len(BIG_AXES):
        raise argparse.ArgumentTypeError(f'must be {FAIL_MIN_DIFFERING} to {len(BIG_AXES)}, '
                                         f'got {n}')
    return n


class Parser(argparse.ArgumentParser):
    """An argument parser whose usage errors exit 3, since exit 2 means FAIL in check."""

    def error(self, message):
        """Print the usage line and the problem, then exit with ERROR_EXIT."""
        self.print_usage(sys.stderr)
        print(f'error: {message}', file=sys.stderr)
        sys.exit(ERROR_EXIT)


def main(argv=None):
    """Parse arguments and run one command. Returns the exit code (3 on any input error)."""
    ap = Parser(description='Catalog of finished cues, their fingerprints and '
                                             'how alike they are.')
    ap.add_argument('--catalog', default=DEFAULT_CATALOG,
                    help='catalog JSON (default <repo>/CATALOG.json; the .md sits beside it)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    common = Parser(add_help=False)
    common.add_argument('--catalog', default=argparse.SUPPRESS, help='catalog JSON path')

    p = sub.add_parser('measure', parents=[common], help='print the measured block of a MIDI file')
    p.add_argument('midi')
    p.add_argument('--lead', help='comma-separated lead track names')
    p.add_argument('--json', help='also write the block to this file')
    p.set_defaults(fn=cmd_measure)

    p = sub.add_parser('refresh', parents=[common], help='re-measure every cue, rewrite both files')
    p.set_defaults(fn=cmd_refresh)

    p = sub.add_parser('add', parents=[common], help='add or replace one cue entry')
    p.add_argument('entry', help='entry JSON file')
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser('check', parents=[common], help='score a candidate against the catalog')
    p.add_argument('candidate', help='entry JSON (a plan is fine) or a .mid file')
    p.add_argument('--midi', help='measure this MIDI file for the candidate')
    p.add_argument('--exclude', help='comma-separated cue ids to leave out')
    p.add_argument('--fail', type=float, default=FAIL_SAMENESS)
    p.add_argument('--revise', type=float, default=REVISE_SAMENESS)
    p.add_argument('--min-differing', type=min_differing_arg, metavar='N',
                   help=f'big axes that must differ to escape REVISE, {FAIL_MIN_DIFFERING} to '
                        f'{len(BIG_AXES)} (default {REVISE_MIN_DIFFERING}, or '
                        f'{GENRE_REVISE_MIN_DIFFERING} for battle-type functions)')
    p.add_argument('--json', help='also write the result to this file')
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser('stats', parents=[common], help='sameness summary of the whole catalog')
    p.add_argument('--json', help='also write the summary to this file')
    p.set_defaults(fn=cmd_stats)

    p = sub.add_parser('md', parents=[common], help='regenerate CATALOG.md only')
    p.set_defaults(fn=cmd_md)

    p = sub.add_parser('note', parents=[common], help='add a director note')
    p.add_argument('text', help="the director's words, verbatim")
    p.add_argument('--cue', help='the cue id it is about')
    p.add_argument('--takeaway', help='what it means for the music')
    p.add_argument('--date', help='YYYY-MM-DD (default today)')
    p.set_defaults(fn=cmd_note)

    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except CatalogError as e:
        print(f'error: {e}', file=sys.stderr)
    except OSError as e:
        print(f'error: {e.strerror or e}: {e.filename or ""}'.rstrip(': '), file=sys.stderr)
    except (ValueError, IndexError, KeyError, TypeError, struct.error) as e:
        print(f'error: {type(e).__name__}: {e}', file=sys.stderr)
    return ERROR_EXIT


if __name__ == '__main__':
    sys.exit(main())
