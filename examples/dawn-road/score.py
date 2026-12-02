#!/usr/bin/env python3
# Dawn Road: a small original exploration loop for flute, strings, harp and cello (General MIDI), D major, 96 bpm.
#
# What it does: writes dawn-road.mid next to this file. 21 bars of 4/4 (52.5 s before the reverb tail):
#   bars 1-2    intro (harp, strings, cello; the flute's pickup in bar 2 on A7)
#   bars 3-18   the loop (5.0 s -> 45.0 s): phrase A (bars 3-10, half cadence) and phrase B (bars 11-17,
#               G minor colour in bar 17); bar 18 is an exact copy of bar 2, so the loop ends the way it began
#   bars 19-20  an exact copy of bars 3-4: the render then holds the loop's own head after the loop end, and
#               tools/loopxfade.py crossfades it into the loop's start
#   bar 21      a held D major chord, so a straight play-through still ends
# Conductor markers: "intro", "loop start" (bar 3), "B" (bar 11), "loop end" (bar 19), "ending" (bar 21).
# Expression: CC11 breath swells on every sustained flute, string and cello note; delayed CC1 vibrato on the long
# flute notes; small pitch-bend scoops into four flute notes (RPN 0 sets a 2-semitone bend range first); slight,
# seeded timing and velocity humanization, except in the seam bars (2-4 and their copies 18-20), which stay on
# the grid; legato overlaps where a line changes pitch, also across most barlines. No note sounds across the loop
# start or the loop end (nor into the copied bars), and every bar sets the controllers it uses, so the state at
# the loop end matches the state at the loop start. Same output on every run.
#
# How to run (from the toolkit root): python3 examples/dawn-road/score.py
#             (needs only the standard library and tools/midifile.py)

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import midifile  # noqa: E402

OUT = os.path.join(HERE, 'dawn-road.mid')
TPQ = 480                  # ticks per quarter note
BAR = 4 * TPQ              # 4/4
BPM = 96
SEED = 2026                # humanization seed

# Tracks: name, channel, GM program (0-based), volume CC7, pan CC10, reverb send CC91.
FLUTE = ('Flute', 0, 73, 100, 70, 48)
STRINGS = ('Strings', 1, 48, 84, 50, 56)
HARP = ('Harp', 2, 46, 92, 36, 50)
CELLO = ('Cello', 3, 42, 90, 84, 44)
TRACKS = (FLUTE, STRINGS, HARP, CELLO)

# Chords per bar (1-based; bars 18-20 copy 2-4, bar 21 is the ending): name, root (MIDI, cello octave), chord
# tones as semitones above the root.
MAJ, MIN, DOM7 = (0, 4, 7), (0, 3, 7), (0, 4, 7, 10)
CHORDS = {
    1: ('D', 38, MAJ), 2: ('A7', 45, DOM7),
    3: ('D', 38, MAJ), 4: ('Bm', 47, MIN), 5: ('G', 43, MAJ), 6: ('A', 45, MAJ),
    7: ('D', 38, MAJ), 8: ('Bm', 47, MIN), 9: ('Em', 40, MIN), 10: ('A', 45, MAJ),
    11: ('G', 43, MAJ), 12: ('A', 45, MAJ), 13: ('F#m', 42, MIN), 14: ('Bm', 47, MIN),
    15: ('Em', 40, MIN), 16: ('G', 43, MAJ), 17: ('Gm', 43, MIN),
}

# The flute melody per bar: (pitch name or None for a rest, beats). The motif is the rising pickup E-F#-G into a
# held F#, answered by a stepwise fall; phrase B lifts it to B5 and lands on the borrowed G minor in bar 17.
MELODY = {
    1: [(None, 4)],
    2: [(None, 1), ('E5', 1), ('F#5', 1), ('G5', 1)],
    3: [('F#5', 2), ('E5', 1), ('D5', 1)],
    4: [('D5', 1.5), ('C#5', 0.5), ('B4', 2)],
    5: [('B4', 1), ('D5', 1), ('G5', 1.5), ('F#5', 0.5)],
    6: [('E5', 4)],
    7: [('F#5', 2), ('A5', 1), ('F#5', 1)],
    8: [('B5', 2), ('A5', 1), ('F#5', 1)],
    9: [('G5', 1.5), ('F#5', 0.5), ('E5', 1), ('D5', 1)],
    10: [('E5', 3), (None, 1)],
    11: [('B5', 2), ('A5', 1), ('G5', 1)],
    12: [('A5', 3), ('E5', 1)],
    13: [('F#5', 1.5), ('E5', 0.5), ('C#5', 2)],
    14: [('D5', 4)],
    15: [('E5', 1), ('G5', 1), ('B5', 1.5), ('A5', 0.5)],
    16: [('G5', 2), ('E5', 1), ('B4', 1)],
    17: [('D5', 2), ('Bb4', 2)],
}
SCOOPS = {(6, 0), (12, 0), (14, 0), (17, 1)}   # (bar, note index) that slide up into pitch
COPIES = {18: 2, 19: 3, 20: 4}                 # bar -> the bar it repeats exactly
SEAM_BARS = {2, 3, 4}                           # kept on the grid (they are copied to 18-20)
# Barlines no note may sound across: the loop start (3) and end (19), the barlines into the bars that must stay
# exact copies (2 and 18), and into 5 (bar 4 is copied to bar 20, which is followed by the ending, not by bar 5).
# Elsewhere a part's last note runs LEGATO ticks into the next bar when the pitch changes.
NO_TIE_INTO = {2, 3, 5, 18, 19}
LEGATO = 30
LOOP_START_BAR, LOOP_END_BAR = 3, 19
LAST_BAR = 21
NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def pitch(name):
    """A note name like F#5 or Bb4 as a MIDI number (C4 = 60)."""
    step, rest = NAMES[name[0]], name[1:]
    while rest and rest[0] in '#b':
        step += 1 if rest[0] == '#' else -1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + step


def cc(ch, num, value):
    """A control change event."""
    return bytes([0xB0 | ch, num, max(0, min(127, int(round(value))))])


def note_on(ch, key, vel):
    """A note-on event."""
    return bytes([0x90 | ch, key, max(1, min(127, int(round(vel))))])


def note_off(ch, key):
    """A note-off event (note-on with velocity 0 is avoided on purpose)."""
    return bytes([0x80 | ch, key, 0])


def bend(ch, semitones, bend_range=2.0):
    """A pitch-bend event for an offset in semitones within the RPN 0 range."""
    v = int(round(8192 + semitones / bend_range * 8192))
    v = max(0, min(16383, v))
    return bytes([0xE0 | ch, v & 0x7F, v >> 7])


def swell(ch, start, length, low, peak, end_value, step=40):
    """CC11 breath swell over a note: low at the onset, up to peak at 40% of the note (sine-shaped), easing to
    end_value by its end. Returns (tick, event) pairs relative to the bar."""
    out = []
    top = int(length * 0.4)
    for t in range(0, length, step):
        if t <= top:
            v = low + (peak - low) * math.sin(0.5 * math.pi * t / max(1, top))
        else:
            v = peak + (end_value - peak) * math.sin(0.5 * math.pi * (t - top) / max(1, length - top))
        out.append((start + t, cc(ch, 11, v)))
    return out


def vibrato(ch, start, length, delay=300, ramp=480, depth=48, step=40):
    """Delayed CC1 vibrato: 0 at the onset, rising from start + delay over ramp ticks to depth, back to 0 at the
    note's end. Returns (tick, event) pairs relative to the bar."""
    out = [(start, cc(ch, 1, 0))]
    for t in range(delay, length - 20, step):
        out.append((start + t, cc(ch, 1, depth * min(1.0, (t - delay) / ramp))))
    out.append((start + length - 10, cc(ch, 1, 0)))
    return out


def scoop(ch, start, depth=-0.22, glide=110, step=10):
    """A small pitch-bend scoop: the note starts depth semitones flat (22 cents, inside the 15-30 cent range that
    still reads as breath, not as a slide) and glides up to pitch over glide ticks."""
    out = []
    for t in range(0, glide + 1, step):
        out.append((start + t, bend(ch, depth * (1 - t / glide) ** 2)))
    out.append((start + glide + step, bend(ch, 0.0)))
    return out


def next_note(bar, notes, i):
    """The pitch name that follows note i of a bar's melody (the next bar's first note when i is the last and that
    barline may be crossed), else None."""
    if i + 1 < len(notes):
        return notes[i + 1][0]
    if bar + 1 in NO_TIE_INTO:
        return None
    return MELODY.get(bar + 1, [(None, 4)])[0][0]


def flute_bar(bar, rng):
    """The flute's events for one bar (ticks relative to the bar start)."""
    ch = FLUTE[1]
    out = []
    t = 0
    human = bar not in SEAM_BARS
    notes = MELODY.get(bar, [(None, 4)])
    for i, (name, beats) in enumerate(notes):
        length = int(beats * TPQ)
        if name is not None:
            key = pitch(name)
            jitter = rng.randint(-6, 6) if human and t > 0 else 0
            on = t + jitter
            nxt = next_note(bar, notes, i)
            # Overlap into a different next note (legato); breathe before a rest, a repeat or a closed barline.
            legato = LEGATO if nxt is not None and pitch(nxt) != key else -30
            off = t + length + legato
            span = min(t + length, BAR) - 10 - on            # the controller curves stay inside the note and bar
            vel = 84 + (6 if beats >= 2 else 0) + (rng.randint(-5, 5) if human else 0)
            if beats >= 2:
                out += swell(ch, on, span, 72, 108, 88)
                out += vibrato(ch, on, span)
            else:
                out.append((on, cc(ch, 11, 96)))
            if (bar, i) in SCOOPS:
                out += scoop(ch, on)
            out += [(on, note_on(ch, key, vel)), (off, note_off(ch, key))]
        t += length
    return out


def pad_keys(bar):
    """The string pad's keys for a bar: the chord in close position around middle C."""
    name, root, tones = CHORDS[bar]
    base = root + 12 if root + 12 >= 54 else root + 24
    keys = sorted({base + t for t in tones})
    while keys[-1] > 72:
        keys = sorted(keys[:-1] + [keys[-1] - 12])
    return keys


def strings_bar(bar, rng):
    """The string pad, one swell per bar; keys the next chord drops run LEGATO ticks into it, common tones are
    re-bowed with a short gap."""
    ch = STRINGS[1]
    keys = pad_keys(bar)
    following = set() if bar + 1 in NO_TIE_INTO or bar + 1 not in CHORDS else set(pad_keys(bar + 1))
    vel = 70 + (rng.randint(-4, 4) if bar not in SEAM_BARS else 0)
    out = swell(ch, 0, BAR - 20, 78, 100, 86, step=60)
    for k in keys:
        off = BAR + LEGATO if following and k not in following else BAR - 20
        out += [(0, note_on(ch, k, vel)), (off, note_off(ch, k))]
    return out


def harp_bar(bar, rng):
    """Harp eighths rising and falling through the chord, two octaves from the root."""
    ch = HARP[1]
    name, root, tones = CHORDS[bar]
    r = root + 12 if root < 45 else root
    third = tones[1]
    upper = tones[3] if len(tones) > 3 else 12
    shape = [0, 7, 12, 12 + third, 12 + 7, 12 + upper, 12 + 7, 12 + third]
    out = []
    human = bar not in SEAM_BARS
    for i, step in enumerate(shape):
        on = i * (TPQ // 2) + (rng.randint(-8, 8) if human and i else 0)
        vel = (66 if i % 2 == 0 else 56) + (rng.randint(-4, 4) if human else 0)
        out += [(on, note_on(ch, r + step, vel)), (on + TPQ // 2 - 10, note_off(ch, r + step))]
    return out


def cello_bar(bar, rng):
    """The cello holds the root for the whole bar with a swell (two half notes in phrase B)."""
    ch = CELLO[1]
    name, root, tones = CHORDS[bar]
    halves = 11 <= bar <= 17
    out = []
    spans = [(0, 2 * TPQ), (2 * TPQ, 2 * TPQ)] if halves else [(0, BAR)]
    following = None if bar + 1 in NO_TIE_INTO or bar + 1 not in CHORDS else CHORDS[bar + 1][1]
    for k, (on, length) in enumerate(spans):
        key = root if k == 0 else root + 7 - (12 if root + 7 > 52 else 0)
        last = k == len(spans) - 1
        legato = (following is not None and following != key) if last else True
        off = on + length + (LEGATO if legato else -20)
        vel = 72 + (rng.randint(-4, 4) if bar not in SEAM_BARS else 0)
        out += swell(ch, on, length - 20, 76, 98, 84, step=60)
        out += [(on, note_on(ch, key, vel)), (off, note_off(ch, key))]
    return out


def ending_bar(track):
    """Bar 21: every part holds a D major chord for 1.5 bars while CC11 fades it (the harp rolls its chord)."""
    ch = track[1]
    keys = {FLUTE: ['D5'], STRINGS: ['F#4', 'A4', 'D5'], HARP: ['D3', 'A3', 'D4', 'F#4', 'A4', 'D5'],
            CELLO: ['D2']}[track]
    hold = BAR + 2 * TPQ
    out = [(t, cc(ch, 11, 96 - 56 * t / hold)) for t in range(0, hold, 60)]
    for i, name in enumerate(keys):
        on = i * 40 if track is HARP else 0
        out += [(on, note_on(ch, pitch(name), 74)), (hold, note_off(ch, pitch(name)))]
    return out


def setup_events(track):
    """Name, program, volume, pan, reverb and chorus sends at tick 0 (and the bend range for the flute)."""
    name, ch, prog, vol, pan, rev = track
    ev = [(0, midifile.meta_bytes(0x03, name.encode())), (0, bytes([0xC0 | ch, prog])),
          (0, cc(ch, 7, vol)), (0, cc(ch, 10, pan)), (0, cc(ch, 91, rev)), (0, cc(ch, 93, 0)),
          (0, cc(ch, 11, 100)), (0, cc(ch, 1, 0))]
    # RPN 0 (pitch-bend range) = 2 semitones, then the null RPN so later CC6 changes nothing.
    ev += [(0, cc(ch, 101, 0)), (0, cc(ch, 100, 0)), (0, cc(ch, 6, 2)), (0, cc(ch, 38, 0)),
           (0, cc(ch, 101, 127)), (0, cc(ch, 100, 127)), (0, bend(ch, 0.0))]
    return ev


def conductor():
    """Tempo, meter, key and the section markers."""
    us = int(round(60_000_000 / BPM))
    ev = [(0, midifile.meta_bytes(0x03, b'Dawn Road')),
          (0, midifile.meta_bytes(0x51, us.to_bytes(3, 'big'))),
          (0, midifile.meta_bytes(0x58, bytes([4, 2, 24, 8]))),
          (0, midifile.meta_bytes(0x59, bytes([2, 0])))]       # two sharps, major
    for bar, text in ((1, 'intro'), (LOOP_START_BAR, 'loop start'), (11, 'B'), (LOOP_END_BAR, 'loop end'),
                      (LAST_BAR, 'ending')):
        ev.append(((bar - 1) * BAR, midifile.meta_bytes(0x06, text.encode())))
    return ev


def sort_key(item):
    """Order events at one tick: note-offs first, then controllers and bends, then note-ons."""
    tick, ev = item
    kind = ev[0] & 0xF0 if ev[0] != 0xFF else 0x00
    order = {0x00: 0, 0x80: 1, 0xC0: 2, 0xB0: 3, 0xE0: 4, 0x90: 5}.get(kind, 3)
    return tick, order


def build():
    """Every track's events, bar by bar; copied bars reuse the very same event lists."""
    rng = random.Random(SEED)
    makers = {FLUTE: flute_bar, STRINGS: strings_bar, HARP: harp_bar, CELLO: cello_bar}
    tracks = {t: setup_events(t) for t in TRACKS}
    made = {}
    for bar in range(1, LAST_BAR + 1):
        for track in TRACKS:
            if bar in COPIES:
                events = made[(COPIES[bar], track)]
            elif bar == LAST_BAR:
                events = ending_bar(track)
            else:
                events = makers[track](bar, rng)
            made[(bar, track)] = events
            tracks[track] += [((bar - 1) * BAR + t, ev) for t, ev in events]
    chunks = [midifile.make_track_chunk(conductor())]
    for track in TRACKS:
        chunks.append(midifile.make_track_chunk(sorted(tracks[track], key=sort_key)))
    return chunks


def main():
    """Write dawn-road.mid next to this file."""
    midifile.write_smf(OUT, build(), division=TPQ)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
