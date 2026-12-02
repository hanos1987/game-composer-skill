#!/usr/bin/env python3
# Shared Standard MIDI File (SMF) reader and writer for the audio tools.
#
# What it does: parses type 0 and type 1 MIDI files (running status, meta and sysex
# events) into tracks, notes, a tempo map, markers and program changes; converts ticks
# to seconds; and writes MIDI files made from the original track chunks (solo renders).
# render.py, analyze.py, solo.py and audition.py import it. Standard library only.
#
# How to run: python3 tools/midifile.py FILE.mid   (prints a summary of the file)

import argparse
import bisect
import struct
from dataclasses import dataclass, field

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
DEFAULT_TEMPO = 500000  # microseconds per quarter note (120 bpm), used when a file has none


def note_name(pitch):
    """Return the scientific pitch name of a MIDI note number, e.g. 60 -> C4."""
    return f'{NOTE_NAMES[pitch % 12]}{pitch // 12 - 1}'


def vlq(value):
    """Encode an integer as a MIDI variable-length quantity (bytes)."""
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def meta_bytes(kind, data):
    """Build one meta event: FF kind, length, data."""
    return bytes([0xFF, kind]) + vlq(len(data)) + data


def make_track_chunk(events):
    """Build an MTrk chunk from (tick, raw_event_bytes) pairs.

    Events are sorted by tick (stable), so pass note-offs before note-ons if they share a tick.
    """
    body = b''
    last = 0
    for tick, raw in sorted(events, key=lambda e: e[0]):
        body += vlq(tick - last) + raw
        last = tick
    body += vlq(0) + b'\xff\x2f\x00'
    return b'MTrk' + struct.pack('>I', len(body)) + body


def write_smf(path, chunks, division=480, fmt=1):
    """Write a MIDI file from ready-made MTrk chunks (bytes)."""
    header = b'MThd' + struct.pack('>IHHH', 6, fmt, len(chunks), division)
    with open(path, 'wb') as f:
        f.write(header + b''.join(chunks))


@dataclass
class Event:
    """One parsed MIDI event. kind is note_on, note_off, cc, program or meta."""
    tick: int
    kind: str
    ch: int = 0
    d1: int = 0      # note number, controller number or program number
    d2: int = 0      # velocity or controller value
    meta: int = -1   # meta event type, when kind is meta
    data: bytes = b''


@dataclass
class Note:
    """A sounding note with its start and end in seconds."""
    start_s: float
    end_s: float
    pitch: int
    vel: int
    ch: int
    track: int


@dataclass
class Marker:
    """A text marker (meta 0x06) with its time in seconds."""
    text: str
    tick: int
    time_s: float


@dataclass
class Track:
    """One MTrk chunk. chunk holds the raw bytes of the whole chunk, header included."""
    index: int
    name: str = '(unnamed)'
    chunk: bytes = b''
    events: list = field(default_factory=list)
    ports: list = field(default_factory=list)       # MIDI port numbers from meta 0x21
    channels: list = field(default_factory=list)    # channels that carry notes or programs
    programs: list = field(default_factory=list)    # (time_s, ch, bank from CC0, program)
    notes: list = field(default_factory=list)       # Note objects

    @property
    def has_notes(self):
        """True when the track has at least one note."""
        return len(self.notes) > 0


@dataclass
class Midi:
    """A parsed MIDI file: tracks, tempo map, markers and the division (ticks per quarter)."""
    path: str
    fmt: int
    division: int
    tracks: list
    tempo: list       # (tick, microseconds per quarter note), sorted by tick
    markers: list     # Marker objects, sorted by tick
    _segs: list = field(default_factory=list, repr=False)
    _ticks: list = field(default_factory=list, repr=False)

    def __post_init__(self):
        """Precompute tempo segments: (start tick, start second, microseconds per quarter)."""
        segs = []
        sec = 0.0
        for i, (tick, us) in enumerate(self.tempo):
            if i > 0:
                prev_tick, prev_us = self.tempo[i - 1]
                sec += (tick - prev_tick) * prev_us / self.division / 1e6
            segs.append((tick, sec, us))
        self._segs = segs
        self._ticks = [s[0] for s in segs]

    def tick_to_s(self, tick):
        """Convert a tick to seconds using the tempo map (SMPTE division is fixed-rate)."""
        if self.division & 0x8000:
            fps = -(self.division >> 8)
            tpf = self.division & 0xFF
            return tick / (fps * tpf)
        i = max(bisect.bisect_right(self._ticks, tick) - 1, 0)
        seg_tick, seg_sec, us = self._segs[i]
        return seg_sec + (tick - seg_tick) * us / self.division / 1e6

    @property
    def notes(self):
        """All notes of all tracks, sorted by start time."""
        out = [n for t in self.tracks for n in t.notes]
        return sorted(out, key=lambda n: (n.start_s, n.pitch))

    @property
    def last_note_off_s(self):
        """Time in seconds of the last note-off (0.0 when the file has no notes)."""
        ends = [n.end_s for n in self.notes]
        return max(ends) if ends else 0.0

    @property
    def tempo_bpm(self):
        """Tempo changes as (time_s, bpm) pairs."""
        return [(self.tick_to_s(t), 60000000 / us) for t, us in self.tempo]


def _read_vlq(data, pos):
    """Read a variable-length quantity at pos. Returns (value, new_pos)."""
    value = 0
    while True:
        b = data[pos]
        pos += 1
        value = (value << 7) | (b & 0x7F)
        if not b & 0x80:
            return value, pos


def _parse_track_events(body):
    """Parse the event list of one MTrk body (without the chunk header)."""
    events = []
    pos = 0
    tick = 0
    running = None
    while pos < len(body):
        delta, pos = _read_vlq(body, pos)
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
            length, pos = _read_vlq(body, pos + 1)
            events.append(Event(tick, 'meta', meta=mtype, data=body[pos:pos + length]))
            pos += length
            running = None
            if mtype == 0x2F:
                break
        elif status in (0xF0, 0xF7):
            length, pos = _read_vlq(body, pos)
            pos += length
            running = None
        elif status >= 0xF0:
            # System common and real-time bytes carry 0, 1 or 2 data bytes.
            pos += {0xF1: 1, 0xF2: 2, 0xF3: 1}.get(status, 0)
            running = None
        else:
            hi = status & 0xF0
            ch = status & 0x0F
            nd = 1 if hi in (0xC0, 0xD0) else 2
            d1 = body[pos]
            d2 = body[pos + 1] if nd == 2 else 0
            pos += nd
            if hi == 0x90 and d2 > 0:
                events.append(Event(tick, 'note_on', ch, d1, d2))
            elif hi == 0x90 or hi == 0x80:
                events.append(Event(tick, 'note_off', ch, d1, d2))
            elif hi == 0xB0:
                events.append(Event(tick, 'cc', ch, d1, d2))
            elif hi == 0xC0:
                events.append(Event(tick, 'program', ch, d1))
    return events


def parse_bytes(data, path='<bytes>'):
    """Parse a whole MIDI file held in bytes. Returns a Midi object."""
    if data[:4] != b'MThd':
        raise ValueError(f'{path}: not a MIDI file (no MThd header)')
    hlen = struct.unpack('>I', data[4:8])[0]
    fmt, ntrks, division = struct.unpack('>HHH', data[8:14])
    pos = 8 + hlen
    tracks = []
    while pos + 8 <= len(data):
        cid = data[pos:pos + 4]
        length = struct.unpack('>I', data[pos + 4:pos + 8])[0]
        chunk = data[pos:pos + 8 + length]
        if cid == b'MTrk':
            t = Track(index=len(tracks), chunk=chunk)
            t.events = _parse_track_events(chunk[8:])
            tracks.append(t)
        pos += 8 + length
    if len(tracks) != ntrks:
        print(f'note: {path} header says {ntrks} tracks, found {len(tracks)}')

    # Tempo map from every track, and markers.
    tempo = {0: DEFAULT_TEMPO}
    markers = []
    for t in tracks:
        for e in t.events:
            if e.kind == 'meta' and e.meta == 0x51 and len(e.data) == 3:
                tempo[e.tick] = int.from_bytes(e.data, 'big')
    tempo_list = sorted(tempo.items())
    if division & 0x8000:
        tempo_list = [(0, DEFAULT_TEMPO)]
    midi = Midi(path=path, fmt=fmt, division=division, tracks=tracks,
                tempo=tempo_list, markers=[])
    for t in tracks:
        for e in t.events:
            if e.kind == 'meta' and e.meta == 0x06:
                text = e.data.decode('utf-8', errors='replace')
                markers.append(Marker(text, e.tick, midi.tick_to_s(e.tick)))
    midi.markers = sorted(markers, key=lambda m: m.tick)

    # Notes, programs, names and ports, track by track.
    for t in tracks:
        _fill_track(midi, t)
    return midi


def _fill_track(midi, t):
    """Fill a Track's notes, programs, channels, name and ports from its events."""
    open_notes = {}     # (ch, pitch) -> list of (on tick, velocity), oldest first
    bank = [0] * 16     # last CC0 (bank select) value per channel, as FluidSynth's default 'gm' mode reads it
    chans = set()
    last_tick = t.events[-1].tick if t.events else 0
    for e in t.events:
        if e.kind == 'meta':
            if e.meta == 0x03 and t.name == '(unnamed)':
                t.name = e.data.decode('utf-8', errors='replace')
            elif e.meta == 0x21 and e.data:
                if e.data[0] not in t.ports:
                    t.ports.append(e.data[0])
        elif e.kind == 'note_on':
            open_notes.setdefault((e.ch, e.d1), []).append((e.tick, e.d2))
            chans.add(e.ch)
        elif e.kind == 'note_off':
            chans.add(e.ch)
            starts = open_notes.get((e.ch, e.d1))
            if starts:
                on_tick, vel = starts.pop(0)
                t.notes.append(Note(midi.tick_to_s(on_tick), midi.tick_to_s(e.tick),
                                    e.d1, vel, e.ch, t.index))
        elif e.kind == 'cc':
            if e.d1 == 0:
                bank[e.ch] = e.d2
        elif e.kind == 'program':
            chans.add(e.ch)
            t.programs.append((midi.tick_to_s(e.tick), e.ch, bank[e.ch], e.d1))
    # Notes never switched off end at the last event of the track.
    for (ch, pitch), starts in open_notes.items():
        for on_tick, vel in starts:
            t.notes.append(Note(midi.tick_to_s(on_tick), midi.tick_to_s(last_tick),
                                pitch, vel, ch, t.index))
    t.notes.sort(key=lambda n: (n.start_s, n.pitch))
    t.channels = sorted(chans)


def parse(path):
    """Read and parse a MIDI file from disk. Returns a Midi object."""
    with open(path, 'rb') as f:
        return parse_bytes(f.read(), path)


def write_subset(midi, track_indices, out_path):
    """Write a MIDI file holding only the given tracks, copying their chunk bytes unchanged.

    Track 0 is usually the conductor (tempo and meter); pass [0, k] to keep it with track k.
    """
    chunks = [midi.tracks[i].chunk for i in track_indices]
    fmt = 1 if len(chunks) > 1 else 0
    header = b'MThd' + struct.pack('>IHHH', 6, fmt, len(chunks), midi.division)
    with open(out_path, 'wb') as f:
        f.write(header + b''.join(chunks))
    return out_path


def main():
    """Print a short summary of a MIDI file."""
    ap = argparse.ArgumentParser(description='Print a summary of a Standard MIDI File.')
    ap.add_argument('midi', help='MIDI file to read')
    args = ap.parse_args()
    m = parse(args.midi)
    print(f'{args.midi}: format {m.fmt}, {len(m.tracks)} tracks, division {m.division}')
    for time_s, bpm in m.tempo_bpm:
        print(f'  tempo {bpm:.2f} bpm from {time_s:.3f} s')
    for t in m.tracks:
        pitches = [n.pitch for n in t.notes]
        rng = f'{note_name(min(pitches))}-{note_name(max(pitches))}' if pitches else '-'
        progs = ', '.join(f'{b}:{p}' for _, _, b, p in t.programs[:4]) or '-'
        print(f'  [{t.index}] {t.name}: ch {t.channels}, ports {t.ports or "-"}, '
              f'notes {len(t.notes)} ({rng}), programs {progs}')
    for mk in m.markers:
        print(f'  marker {mk.time_s:8.3f} s  {mk.text}')
    print(f'  last note-off {m.last_note_off_s:.3f} s')


if __name__ == '__main__':
    main()
