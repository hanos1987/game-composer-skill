#!/usr/bin/env python3
# The "sound driver" of the SNES model in tools/snes: MIDI + song config -> per-voice schedule.
#
# What it does: reads an 8-voice MIDI (track 0 = conductor, tracks 1..8 = voices V1..V8, each
# monophonic) and a song config (<piece>/snes_song.json), matches every note to an instrument
# (channel 10 by drum key, other channels by the track's current program), and turns the notes
# into what an SPC700 driver would write to the S-DSP: key-on with pitch, volume, EON and
# envelope (ADSR, or a GAIN mode from the key-on); the release at note-off (hardware key-off,
# a soft GAIN release, or nothing); an early key-off just before the voice's next key-on;
# legato pitch changes (CC68) without a new key-on; vibrato and pitch bend (range from RPN 0)
# as pitch-register writes; and volume slides: every CC7/CC11 change on a sounding voice's
# channel becomes a VOL L/R write. Channel state (CC7, CC11, CC0 bank, bend, bend range) comes
# from every track's events on the channel, so drum hits on channel 10 from any track share
# it; instruments can be matched by bank as well as program. It checks the voice count,
# overlapping notes, the pitch range and unknown instruments, and reports what it did.
# render.py and test_snes.py import it.
#
# How to run: python3 tools/snes/driver.py MIDI --song SONG.json   (prints the schedule summary)

import argparse
import heapq
import json
import math
import os
import sys
from bisect import bisect_left
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import midifile  # noqa: E402
from dsp import (SAMPLE_RATE, VOICES, KeyOn, GAIN_DIRECT, GAIN_EXP_DEC, GAIN_LINEAR_DEC,  # noqa: E402
                 GAIN_LINEAR_INC, GAIN_BENT_INC)

DRUM_CH = 9
P_MAX = 0x3FFF
MIN_KOFF_AFTER_KON = 32     # an early key-off never comes sooner than this after its own key-on
LEGATO_TICKS = 2            # a legato note must start within this many ticks of the previous end
VIB_FADE_S = 0.15           # vibrato fade-in time
VIB_AFTER_OFF_S = 4.0       # vibrato writes stop this long after the note-off (the voice is silent by then)
CC_DEFAULTS = {7: 100, 10: 64}
BEND_CENTRE = 8192          # 14-bit pitch bend, no bend
# Channel state before any event: CC7, CC11, CC0 bank, pitch bend, bend range (semitones).
CH_DEFAULTS = {'cc7': 100, 'cc11': 127, 'bank': 0, 'bend': BEND_CENTRE, 'range': 2.0}
# gain_on modes -> the GAIN register mode dsp.py runs.
GAIN_ON_MODES = {'direct': GAIN_DIRECT, 'linear_dec': GAIN_LINEAR_DEC, 'exp_dec': GAIN_EXP_DEC,
                 'linear_inc': GAIN_LINEAR_INC, 'bent_inc': GAIN_BENT_INC}


class DriverError(ValueError):
    """The MIDI can't be played on 8 S-DSP voices as configured. args[0] lists every problem."""


@dataclass
class MidiNote:
    """One note of a voice track, in ticks and samples, with the controller state at its start.

    cc7, cc11, bank, bend and brange (bend range in semitones) are the note's channel state;
    cc10 and legato_cc are the track's own latest values. pos = (on tick, track index, event
    position in the track) says where the note-on sits among the channel's events.
    """
    on_tick: int
    off_tick: int
    on: int          # sample
    off: int         # sample
    ch: int
    key: int
    vel: int
    prog: int
    cc7: int
    cc10: int
    legato_cc: int
    cc11: int = 127
    bank: int = 0
    bend: int = BEND_CENTRE
    brange: float = 2.0
    pos: tuple = (0, 0, 0)


def to_sample(midi, tick):
    """Tick -> output sample index at 32000 Hz (via the tempo map)."""
    return round(midi.tick_to_s(tick) * SAMPLE_RATE)


def track_events(track):
    """A track's events in file order as midifile.Event objects, pitch bends included.

    midifile drops pitch-bend messages, so the raw chunk is read again with the same rules
    (running status, meta and sysex events) and bends are added as kind 'bend' with d1 = the
    14-bit value (0..16383, centre 8192). Every other event must equal midifile's own parse.
    """
    body = track.chunk[8:]
    events = []
    pos = tick = 0
    running = None
    while pos < len(body):
        delta, pos = midifile._read_vlq(body, pos)
        tick += delta
        status = body[pos]
        if status & 0x80:
            pos += 1
            if status < 0xF0:
                running = status
        else:
            if running is None:
                raise ValueError('running status used before any status byte')
            status = running
        if status == 0xFF:
            mtype = body[pos]
            length, pos = midifile._read_vlq(body, pos + 1)
            events.append(midifile.Event(tick, 'meta', meta=mtype, data=body[pos:pos + length]))
            pos += length
            running = None
            if mtype == 0x2F:
                break
        elif status in (0xF0, 0xF7):
            length, pos = midifile._read_vlq(body, pos)
            pos += length
            running = None
        elif status >= 0xF0:
            pos += {0xF1: 1, 0xF2: 2, 0xF3: 1}.get(status, 0)
            running = None
        else:
            hi, ch = status & 0xF0, status & 0x0F
            nd = 1 if hi in (0xC0, 0xD0) else 2
            d1 = body[pos]
            d2 = body[pos + 1] if nd == 2 else 0
            pos += nd
            if hi == 0x90 and d2 > 0:
                events.append(midifile.Event(tick, 'note_on', ch, d1, d2))
            elif hi == 0x90 or hi == 0x80:
                events.append(midifile.Event(tick, 'note_off', ch, d1, d2))
            elif hi == 0xB0:
                events.append(midifile.Event(tick, 'cc', ch, d1, d2))
            elif hi == 0xC0:
                events.append(midifile.Event(tick, 'program', ch, d1))
            elif hi == 0xE0:
                events.append(midifile.Event(tick, 'bend', ch, d1 | (d2 << 7)))
    if [e for e in events if e.kind != 'bend'] != track.events:
        raise ValueError(f'track {track.index}: event re-parse differs from midifile')
    return events


class ChannelState:
    """Controller state of the 16 MIDI channels over time, from every track's events.

    Kinds: 'cc7', 'cc11', 'bank' (CC0), 'bend' (14-bit) and 'range' (the bend range in
    semitones, set through RPN 0: CC101 = 0 and CC100 = 0, then CC6 = semitones and CC38 =
    cents). Each change is kept as (tick, track, position in track, value), sorted in that
    order. A note-on sees the changes at earlier ticks, and at its own tick those of other
    tracks and those before it in its own track; the rest come later (see `at`).
    """

    def __init__(self, track_evs):
        """Collect the changes. track_evs: list of (track index, events from track_events)."""
        merged = []
        for ti, evs in track_evs:
            for seq, e in enumerate(evs):
                if e.kind in ('cc', 'bend'):
                    merged.append((e.tick, ti, seq, e))
        merged.sort(key=lambda m: m[:3])
        self.lists = {}
        rpn_msb, rpn_lsb = [127] * 16, [127] * 16
        semis, cents = [2] * 16, [0] * 16

        def add(ch, kind, tick, ti, seq, value):
            """Append one change to a channel's list for a kind."""
            self.lists.setdefault((ch, kind), []).append((tick, ti, seq, value))
        # Walk all events in order; RPN selection is channel state too.
        for tick, ti, seq, e in merged:
            ch = e.ch
            if e.kind == 'bend':
                add(ch, 'bend', tick, ti, seq, e.d1)
            elif e.d1 in (7, 11, 0):
                add(ch, {7: 'cc7', 11: 'cc11', 0: 'bank'}[e.d1], tick, ti, seq, e.d2)
            elif e.d1 == 101:
                rpn_msb[ch] = e.d2
            elif e.d1 == 100:
                rpn_lsb[ch] = e.d2
            elif e.d1 in (6, 38) and rpn_msb[ch] == 0 and rpn_lsb[ch] == 0:
                if e.d1 == 6:
                    semis[ch] = e.d2
                else:
                    cents[ch] = e.d2
                add(ch, 'range', tick, ti, seq, semis[ch] + cents[ch] / 100)
        self.ticks = {key: [c[0] for c in lst] for key, lst in self.lists.items()}

    def at(self, ch, kind, pos):
        """State of one kind on a channel at a note-on, and the changes after it.

        pos = (tick, track, position in track). Returns (value, iterator over the later changes
        as (tick, track, position, value), in order).
        """
        tick, track, seq = pos
        lst = self.lists.get((ch, kind), [])
        i = bisect_left(self.ticks.get((ch, kind), []), tick)
        val = lst[i - 1][3] if i else CH_DEFAULTS[kind]
        same = []
        j = i
        while j < len(lst) and lst[j][0] == tick:
            if lst[j][1] != track or lst[j][2] < seq:
                val = lst[j][3]
            else:
                same.append(lst[j])
            j += 1
        return val, _chain(same, lst, j)


def _chain(first, lst, j):
    """Yield the items of `first`, then lst[j:], without copying the list."""
    yield from first
    for k in range(j, len(lst)):
        yield lst[k]


def track_notes(midi, track, legato_cc, events, chs):
    """Pair a track's note-ons and note-offs (first in, first out per channel and key) into MidiNotes.

    Each note carries the track's program on its channel and the latest CC10 and legato CC
    values of the track at the note-on (events in file order, so a CC or program change sent at
    the same tick before the note-on counts), and its channel's CC7, CC11, bank, bend and bend
    range from chs (a ChannelState). events: the track's events from track_events.
    """
    prog = [0] * 16
    cc = dict(CC_DEFAULTS)
    cc.setdefault(legato_cc, 0)
    open_notes = {}
    notes = []
    last_tick = track.events[-1].tick if track.events else 0

    def make(on_tick, off_tick, ch, key, vel, p, c10, cl, seq):
        """A MidiNote with its channel state looked up at the note-on."""
        pos = (on_tick, track.index, seq)
        st = {k: chs.at(ch, k, pos)[0] for k in CH_DEFAULTS}
        return MidiNote(on_tick, off_tick, to_sample(midi, on_tick), to_sample(midi, off_tick),
                        ch, key, vel, p, st['cc7'], c10, cl, st['cc11'], st['bank'], st['bend'],
                        st['range'], pos)
    for seq, e in enumerate(events):
        if e.kind == 'program':
            prog[e.ch] = e.d1
        elif e.kind == 'cc':
            cc[e.d1] = e.d2
        elif e.kind == 'note_on':
            open_notes.setdefault((e.ch, e.d1), []).append(
                (e.tick, e.d2, prog[e.ch], cc[10], cc[legato_cc], seq))
        elif e.kind == 'note_off':
            starts = open_notes.get((e.ch, e.d1))
            if starts:
                on_tick, vel, p, c10, cl, seq0 = starts.pop(0)
                notes.append(make(on_tick, e.tick, e.ch, e.d1, vel, p, c10, cl, seq0))
    # Notes never switched off end at the track's last event.
    for (ch, key), starts in open_notes.items():
        for on_tick, vel, p, c10, cl, seq0 in starts:
            notes.append(make(on_tick, last_tick, ch, key, vel, p, c10, cl, seq0))
    notes.sort(key=lambda n: (n.on_tick, n.key))
    return notes


def find_instrument(instruments, note):
    """The instrument a note plays: channel 10 by drum key, other channels by program. None if none matches.

    A match with "bank" only matches notes whose channel bank (CC0) is that bank, and wins over
    matches without one (the most specific match); otherwise the first match in the list wins.
    """
    best = None
    for inst in instruments:
        m = inst['match']
        if 'bank' in m and m['bank'] != note.bank:
            continue
        if note.ch == DRUM_CH:
            ok = 'drum' in m and note.key in m['drum']
        else:
            ok = 'prog' in m and m['prog'] == note.prog
        if ok:
            if 'bank' in m:
                return inst
            if best is None:
                best = inst
    return best


def base_pitch(inst, sample, note):
    """Pitch register value P (float, before rounding) for a note on an instrument.

    Tonal samples (f0 known): P = 4096 * rate/32000 * f_target/f0 with f_target the equal-tempered
    frequency of the note (A4 = 440 Hz), so the measured f0 tunes the note. Others:
    P = 4096 * rate/32000 * 2^((note - root)/12). Drums play the instrument's `note` (or
    note_map[key]) instead of the MIDI key. Pitch bend is applied on top (bend_factor).
    """
    key = note.key
    if note.ch == DRUM_CH:
        if 'note_map' in inst:
            key = inst['note_map'][str(note.key)]
        elif 'note' in inst:
            key = inst['note']
    ratio = sample['rate'] / SAMPLE_RATE
    if sample.get('f0'):
        f_target = 440.0 * 2 ** ((key - 69) / 12)
        return 4096 * ratio * f_target / sample['f0']
    return 4096 * ratio * 2 ** ((key - sample['root']) / 12)


def bend_factor(bend, brange):
    """Pitch ratio of a 14-bit bend value with a range in semitones: 2^(((bend-8192)/8192) * range/12)."""
    return 2 ** (((bend - BEND_CENTRE) / BEND_CENTRE) * brange / 12)


def volumes(inst, drv, vel, cc7, cc11, cc10):
    """VOL_L, VOL_R: VOL = vol * vol_scale * (vel/127)^vel_curve * CC7/127 * (CC11/127)^expr_curve, then the pan law."""
    vol = inst['vol'] * drv.get('vol_scale', 1.0) * (vel / 127) ** drv.get('vel_curve', 1.0) * cc7 / 127
    vol = round(vol * (cc11 / 127) ** drv.get('expr_curve', 1.0))
    p = cc10 / 127
    vl = round(vol * min(1.0, 2 * (1 - p)))
    vr = round(vol * min(1.0, 2 * p))
    return max(0, min(127, vl)), max(0, min(127, vr))


def vol_changes(midi, chs, note, kon, end):
    """Volume slides: (sample, cc7, cc11) at every CC7/CC11 change on the note's channel after its
    key-on and before `end` (the voice's next key-on). Changes sent at the key-on tick after the
    note-on land on the key-on sample.
    """
    c7, later7 = chs.at(note.ch, 'cc7', note.pos)
    c11, later11 = chs.at(note.ch, 'cc11', note.pos)
    tagged = heapq.merge(((c[:3], 7, c[3]) for c in later7), ((c[:3], 11, c[3]) for c in later11))
    out = []
    for (tick, _, _), num, val in tagged:
        t = to_sample(midi, tick)
        if t >= end:
            break
        if num == 7:
            c7 = val
        else:
            c11 = val
        out.append((max(t, kon), c7, c11))
    return out


def bend_changes(midi, chs, note, stop):
    """Pitch bend on a note: (factor at the note-on, [(sample, factor)] at each later bend or
    bend-range change on its channel before `stop`)."""
    b, itb = chs.at(note.ch, 'bend', note.pos)
    r, itr = chs.at(note.ch, 'range', note.pos)
    f_start = bend_factor(b, r)
    tagged = heapq.merge(((c[:3], 0, c[3]) for c in itb), ((c[:3], 1, c[3]) for c in itr))
    out = []
    for (tick, _, _), kind, val in tagged:
        t = to_sample(midi, tick)
        if t >= stop:
            break
        if kind == 0:
            b = val
        else:
            r = val
        out.append((max(t, note.on), bend_factor(b, r)))
    return f_start, out


def pitch_writes(inst, p0, start, stop, tick_samples, f_start=1.0, bends=()):
    """Pitch-register writes for one note with base P p0 (unbent), from sample `start` up to `stop`.

    Vibrato: from delay_s after the start the pitch swings as a sine of rate_hz and +-cents,
    faded in over 0.15 s, recomputed every tick_samples samples. Pitch bend: f_start is the bend
    ratio at the start, bends the (sample, ratio) changes after it. At each vibrato tick and
    each bend change P = round(p0 * bend ratio * 2^(vibrato cents/1200)), the vibrato holding
    its last tick's value between ticks. Returns sorted (sample, P) pairs, only where P changes
    (the start's own value, round(p0 * f_start), is written by the key-on or legato change).
    """
    vib = inst.get('vibrato')
    items = []
    if vib:
        t = start
        while t < stop:
            el = (t - start) / SAMPLE_RATE - vib['delay_s']
            if el >= 0:
                fade = min(1.0, el / VIB_FADE_S)
                items.append((t, 1, len(items),
                              vib['cents'] * fade * math.sin(2 * math.pi * vib['rate_hz'] * el)))
            t += tick_samples
    # Bends sort before a vibrato tick at the same sample; ties keep their order.
    items += [(t, 0, i, f) for i, (t, f) in enumerate(bends)]
    items.sort(key=lambda it: it[:3])
    f, cents = f_start, 0.0
    last = round(p0 * f)
    out = []
    for i, (t, kind, _, val) in enumerate(items):
        if kind == 0:
            f = val
        else:
            cents = val
        if i + 1 < len(items) and items[i + 1][0] == t:
            continue        # one write per sample, after every change at it
        p = round(p0 * f * 2 ** (cents / 1200))
        if p != last:
            out.append((t, p))
            last = p
    return out


def gain_on(inst):
    """The GAIN mode a voice starts in when its instrument has "adsr": null: (mode, rate or value), or None."""
    g = inst.get('gain_on')
    if not g:
        return None
    mode = GAIN_ON_MODES[g['mode']]
    return (mode, int(g['value']) if mode == GAIN_DIRECT else int(g['rate']))


def release_event(inst, t):
    """What happens at a note-off: ('koff') hardware release, ('gain', mode, rate) soft release, or None."""
    if inst.get('ignore_off'):
        return None
    rel = inst.get('release')
    if rel:
        mode = GAIN_EXP_DEC if rel['mode'] == 'exp' else GAIN_LINEAR_DEC
        return (t, 'gain', (mode, int(rel['rate'])))
    return (t, 'koff', None)


@dataclass
class Schedule:
    """The driver's output: per-voice KeyOn lists, noise rate writes, length and the report."""
    keyons: list          # 8 lists of dsp.KeyOn
    noise_changes: list   # (sample, rate) FLG noise-rate writes
    n_samples: int
    last_off_s: float
    report: dict


def build(midi_path, song, bank, seconds=None):
    """Turn a MIDI file into a Schedule for dsp.render, per SPEC.md "Driver".

    song: the parsed snes_song.json; bank: dict sample name -> bank.json sample entry.
    seconds: render only this many seconds (default last note-off + tail_s).
    Raises DriverError listing every problem found.
    """
    midi = midifile.parse(midi_path)
    drv = song['driver']
    legato_cc = drv.get('legato_cc', 68)
    early = drv.get('early_koff_samples', 256)
    tick_samples = drv.get('tick_samples', 64)
    errors = []

    # Voice tracks: 1..8. Track 0 is the conductor and must not play notes.
    if midi.tracks and midi.tracks[0].notes:
        errors.append(f'track 0 (conductor) has {len(midi.tracks[0].notes)} notes')
    voice_tracks = [t for t in midi.tracks[1:] if t.notes]
    if len(voice_tracks) > VOICES or any(t.index > VOICES for t in voice_tracks):
        errors.append(f'{len(voice_tracks)} voice tracks with notes (tracks '
                      f'{[t.index for t in voice_tracks]}); the S-DSP has {VOICES} voices (tracks 1..8)')
        raise DriverError('\n'.join(errors))

    # Every track's events (with pitch bends) and the channel state they make.
    evs = {t.index: track_events(t) for t in midi.tracks}
    chs = ChannelState(sorted(evs.items()))

    keyons = [[] for _ in range(VOICES)]
    noise_changes = []
    stats = []
    all_notes = []
    for t in voice_tracks:
        v = t.index - 1
        notes = track_notes(midi, t, legato_cc, evs[t.index], chs)
        all_notes += notes
        st = {'voice': f'V{v + 1}', 'track': t.name, 'notes': len(notes), 'keyons': 0,
              'early_koffs': 0, 'legato': 0, 'instruments': {}}
        stats.append(st)

        # Overlapping notes on one track can't play on one voice.
        for a, b in zip(notes, notes[1:]):
            if b.on_tick < a.off_tick:
                errors.append(f'V{v + 1} ({t.name}): note {midifile.note_name(b.key)} at tick {b.on_tick} '
                              f'starts before {midifile.note_name(a.key)} (tick {a.on_tick}) ends at tick {a.off_tick}')

        cur = None          # the KeyOn being built
        cur_inst = None
        prev = None         # previous MidiNote on this voice
        pending_off = None  # release event of the last note of cur (applied when cur closes)
        for note in notes:
            inst = find_instrument(song['instruments'], note)
            if inst is None:
                what = (f'drum key {note.key}' if note.ch == DRUM_CH else
                        f'program {note.prog} (bank {note.bank}) on channel {note.ch + 1}')
                errors.append(f'V{v + 1}: no instrument for {what} (note at tick {note.on_tick})')
                continue
            st['instruments'][inst['name']] = st['instruments'].get(inst['name'], 0) + 1
            is_noise = 'noise' in inst
            sample = None
            p_float = None
            p_on = 0
            if not is_noise:
                sample = bank.get(inst['sample'])
                if sample is None:
                    errors.append(f'{inst["name"]}: sample {inst["sample"]!r} is not in the bank')
                    continue
                # Base pitch, then the channel's pitch bend at the note-on.
                p_float = base_pitch(inst, sample, note)
                p_on = round(p_float * bend_factor(note.bend, note.brange))
                if not 1 <= p_on <= P_MAX:
                    errors.append(f'V{v + 1}: {inst["name"]} {midifile.note_name(note.key)} at tick '
                                  f'{note.on_tick} needs P = {p_on} (0x{p_on:X}), '
                                  f'outside 1..0x3FFF')
                    continue
            adsr = tuple(inst['adsr']) if inst.get('adsr') is not None else None
            if adsr is None and (inst.get('gain_on') or {}).get('mode') not in GAIN_ON_MODES:
                errors.append(f'{inst["name"]}: "adsr" is null and "gain_on" has no mode of '
                              f'{sorted(GAIN_ON_MODES)}')
                continue

            legato = (cur is not None and prev is not None and note.legato_cc >= 64
                      and cur_inst is inst and not is_noise
                      and abs(note.on_tick - prev.off_tick) <= LEGATO_TICKS)
            if legato:
                # Same key-on: only the pitch register changes. The previous note's release is dropped.
                cur.pitch.append((note.on, p_on))
                cur._vib.append((note.on, p_float, note))
                st['legato'] += 1
            else:
                if cur is not None:
                    if pending_off:
                        cur.env_events.append(pending_off)
                    keyons[v].append(cur)
                vl, vr = volumes(inst, drv, note.vel, note.cc7, note.cc11, note.cc10)
                cur = KeyOn(voice=v, kon=note.on, end=None, source=None if is_noise else inst['sample'],
                            adsr=adsr, pitch=[(note.on, p_on)],
                            env_events=[], vol_l=vl, vol_r=vr, eon=bool(inst.get('echo')),
                            noise=is_noise, gain=None if adsr else gain_on(inst), inst=inst['name'])
                cur._vib = [] if is_noise else [(note.on, p_float, note)]
                cur._note = note
                cur._offs = []
                cur_inst = inst
                st['keyons'] += 1
                if is_noise:
                    noise_changes.append((note.on, int(inst['noise'])))
            cur._offs.append(note.off)
            pending_off = release_event(inst, note.off)
            prev = note
        if cur is not None:
            if pending_off:
                cur.env_events.append(pending_off)
            keyons[v].append(cur)

    if errors:
        raise DriverError('\n'.join(errors))

    # Length: last note-off + tail (or --seconds).
    last_off_s = max((midi.tick_to_s(n.off_tick) for n in all_notes), default=0.0)
    if seconds is not None:
        n_samples = round(seconds * SAMPLE_RATE)
    else:
        n_samples = round((last_off_s + drv.get('tail_s', 3.0)) * SAMPLE_RATE)

    # Close each key-on: its end, the early key-off before the next one, the vibrato and bend
    # writes, and the volume slides.
    insts = {i['name']: i for i in song['instruments']}
    vol_writes = 0
    for v, ks in enumerate(keyons):
        st = next((s for s in stats if s['voice'] == f'V{v + 1}'), None)
        for i, k in enumerate(ks):
            nxt = ks[i + 1].kon if i + 1 < len(ks) else None
            k.end = nxt if nxt is not None else max(n_samples, k.kon + 1)
            if nxt is not None:
                t_early = max(k.kon + MIN_KOFF_AFTER_KON, nxt - early)
                has_koff = any(kind == 'koff' and t <= t_early for t, kind, _ in k.env_events)
                if t_early < nxt and not has_koff:
                    k.env_events.append((t_early, 'koff', None))
                    st['early_koffs'] += 1
            k.env_events.sort(key=lambda e: e[0])
            # Vibrato and pitch bend per note of the key-on (legato notes restart the vibrato),
            # until the next note or key-on.
            inst = insts[k.inst]
            starts = k._vib
            for j, (s0, p0, nt) in enumerate(starts):
                stop = starts[j + 1][0] if j + 1 < len(starts) else k.end
                stop = min(stop, k._offs[j] + round(VIB_AFTER_OFF_S * SAMPLE_RATE))
                f_start, bends = bend_changes(midi, chs, nt, stop)
                for t, p in pitch_writes(inst, p0, s0, stop, tick_samples, f_start, bends):
                    if not 1 <= p <= P_MAX:
                        errors.append(f'V{v + 1}: vibrato or pitch bend takes P to {p} at sample {t}, '
                                      f'outside 1..0x3FFF')
                    k.pitch.append((t, p))
            k.pitch.sort(key=lambda e: e[0])
            # Volume slides: CC7/CC11 changes on the key-on's channel while it sounds, at the
            # key-on note's velocity and pan.
            n0 = k._note
            for t, c7, c11 in vol_changes(midi, chs, n0, k.kon, k.end):
                k.vol_writes.append((t, *volumes(inst, drv, n0.vel, c7, c11, n0.cc10)))
            vol_writes += len(k.vol_writes)
    if errors:
        raise DriverError('\n'.join(errors))

    report = {
        'voices': stats,
        'keyons': sum(s['keyons'] for s in stats),
        'early_koffs': sum(s['early_koffs'] for s in stats),
        'legato_changes': sum(s['legato'] for s in stats),
        'vol_writes': vol_writes,
        'max_keyed': max_keyed(keyons),
        'max_scheduled': max_scheduled(keyons),
        'n_samples': n_samples,
        'last_note_off_s': round(last_off_s, 4),
        'errors': [],
    }
    return Schedule(keyons, sorted(noise_changes), n_samples, last_off_s, report)


def release_start(k):
    """Sample where a key-on stops being keyed: its first KOFF (or the end of the key-on)."""
    offs = [t for t, kind, _ in k.env_events if kind == 'koff']
    return min(offs + [k.end])


def max_keyed(keyons):
    """Most voices keyed at once (between key-on and key-off)."""
    edges = []
    for ks in keyons:
        for k in ks:
            edges += [(k.kon, 1), (release_start(k), -1)]
    return _sweep(edges)


def max_scheduled(keyons):
    """Most voices that could be sounding at once (from key-on to the voice's next key-on, an upper bound)."""
    edges = []
    for ks in keyons:
        for k in ks:
            edges += [(k.kon, 1), (k.end, -1)]
    return _sweep(edges)


def _sweep(edges):
    """Largest running sum of (time, +1/-1) edges; ends sort before starts at the same time."""
    run = best = 0
    for _, d in sorted(edges, key=lambda e: (e[0], e[1])):
        run += d
        best = max(best, run)
    return best


def load_song(song_path):
    """Read a song config and its bank. Returns (song, bank dict name -> entry, bank directory)."""
    with open(song_path) as f:
        song = json.load(f)
    bank_path = os.path.join(os.path.dirname(os.path.abspath(song_path)), song['bank'])
    with open(bank_path) as f:
        bank_json = json.load(f)
    bank = {s['name']: s for s in bank_json['samples']}
    return song, bank, os.path.dirname(bank_path)


def main():
    """Build the schedule for a MIDI and print the driver report."""
    ap = argparse.ArgumentParser(description='MIDI + song config -> S-DSP voice schedule (report only).')
    ap.add_argument('midi', help='8-voice MIDI file')
    ap.add_argument('--song', required=True, help='song config (snes_song.json)')
    args = ap.parse_args()
    song, bank, _ = load_song(args.song)
    try:
        sch = build(args.midi, song, bank)
    except DriverError as e:
        print('driver errors:\n' + str(e))
        raise SystemExit(1)
    print(json.dumps(sch.report, indent=2))


if __name__ == '__main__':
    main()
