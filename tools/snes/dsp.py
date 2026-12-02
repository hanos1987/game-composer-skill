#!/usr/bin/env python3
# A model of the SNES sound chip (S-DSP) for tools/snes: 8 voices at 32000 Hz, integer maths.
#
# What it does: plays a per-voice schedule of key-ons (from driver.py) through the S-DSP's
# signal path: the pitch counter and 4-point Gaussian interpolation over decoded BRR samples,
# the noise generator, the ADSR/GAIN envelope run by the global rate counter (a voice can also
# start in a GAIN mode), the voice volume (written at key-on and by volume slides mid-note),
# the mixer (16-bit clamp after every voice), and the echo unit (ring buffer of EDL*2048 bytes,
# 8-tap FIR, feedback). The hardware works one sample at a time; this model gets the same
# numbers with numpy by rendering each key-on as one vector (positions from a cumulative sum of
# the pitch, envelope simulated only at the samples where its rate fires) and running the echo
# in blocks of one delay length. render.py and test_snes.py import it. numpy only.
#
# How to run: python3 tools/snes/dsp.py   (prints the rate table and a short self-check)
#
# Where the behaviour comes from: fullsnes (https://problemkaputt.de/fullsnes.htm), chapters
# "SNES APU DSP BRR Pitch", "ADSR/Gain Envelope", "Echo", and tools/snes/SPEC.md.

from dataclasses import dataclass, field, replace

import numpy as np

from gauss import interpolate_np

SAMPLE_RATE = 32000
VOICES = 8
COUNTER_RANGE = 30720       # the global counter counts down from 30719 to 0 and wraps
KON_DELAY = 5               # samples a voice stays silent after key-on
ENV_MAX = 0x7FF

# Samples between steps for each 5-bit rate, and each rate's phase offset on the global counter.
RATES = [30721, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64,
         48, 40, 32, 24, 20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]
OFFSETS = [1, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536,
           0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 0, 0]

# Envelope modes.
ATTACK, DECAY, SUSTAIN, GAIN, RELEASE = range(5)
MODE_NAMES = ['attack', 'decay', 'sustain', 'gain', 'release']

# GAIN register modes used here: 0 = direct (value*16), 4 linear dec, 5 exp dec, 6 linear inc, 7 bent inc.
GAIN_DIRECT, GAIN_LINEAR_DEC, GAIN_EXP_DEC, GAIN_LINEAR_INC, GAIN_BENT_INC = 0, 4, 5, 6, 7


# ---------------------------------------------------------------------------------------------
# Global counter and rates
# ---------------------------------------------------------------------------------------------

def counter_at(n):
    """Value of the global counter at output sample n: starts at 0, counts down, wraps -1 -> 30719."""
    return (-n) % COUNTER_RANGE


def fires(rate, n):
    """True when rate (0..31) fires at sample n: (counter + OFFSETS[rate]) % RATES[rate] == 0."""
    return (counter_at(n) + OFFSETS[rate]) % RATES[rate] == 0


def next_fire(rate, n):
    """First sample >= n at which rate fires, or None for rate 0 (never fires).

    Every rate period except rate 0's divides 30720, so the counter wrap never shifts the
    pattern: rate r fires exactly at the samples n with n % RATES[r] == OFFSETS[r] % RATES[r].
    """
    if rate == 0:
        return None
    period = RATES[rate]
    return n + (OFFSETS[rate] - n) % period


def fire_times(rate, n0, n1):
    """All samples in [n0, n1) at which rate fires, as an int64 array."""
    first = next_fire(rate, n0)
    if first is None or first >= n1:
        return np.zeros(0, dtype=np.int64)
    return np.arange(first, n1, RATES[rate], dtype=np.int64)


# ---------------------------------------------------------------------------------------------
# Noise
# ---------------------------------------------------------------------------------------------

_NOISE_TABLE = None


def noise_table():
    """The noise output int16(n*2) for each state of the 15-bit LFSR, starting at 0x4000 (32767 states)."""
    global _NOISE_TABLE
    if _NOISE_TABLE is None:
        n = 0x4000
        out = np.empty(32767, dtype=np.int32)
        for k in range(32767):
            out[k] = n
            fb = (n << 13) ^ (n << 14)
            n = (fb & 0x4000) ^ (n >> 1)
        # int16 wrap of n*2 (n is 15 bits, so n*2 fits 16 bits unsigned).
        _NOISE_TABLE = (((out * 2) + 0x8000) & 0xFFFF) - 0x8000
    return _NOISE_TABLE


def noise_signal(n_total, rate_changes):
    """The global noise output for every sample, as int32.

    rate_changes: sorted (sample, rate) pairs (FLG writes); the rate is 0 (stopped) before the
    first one. The LFSR steps at every sample where the noise rate fires; sample n plays the
    state after the steps at samples before n.
    """
    steps = np.zeros(n_total + 1, dtype=np.int32)
    bounds = list(rate_changes) + [(n_total, 0)]
    for (t0, rate), (t1, _) in zip(bounds, bounds[1:]):
        t0, t1 = max(0, t0), min(n_total, t1)
        if t1 > t0:
            steps[fire_times(rate, t0, t1) + 1] += 1
    count = np.cumsum(steps[:n_total])
    return noise_table()[count % 32767]


# ---------------------------------------------------------------------------------------------
# Envelope
# ---------------------------------------------------------------------------------------------

def _env_step(mode, e, adsr, gain):
    """One sample of envelope maths from the stored value e.

    Returns (rate, computed value clamped to 0..0x7FF, next mode). The caller stores the value
    only if the rate fires at this sample; the mode changes either way (hardware behaviour).
    """
    if mode == ATTACK:
        rate = adsr[0] * 2 + 1
        c = e + (0x400 if rate == 31 else 0x20)
    elif mode == DECAY or mode == SUSTAIN:
        c = e - 1
        c -= c >> 8
        rate = adsr[1] * 2 + 16 if mode == DECAY else adsr[3]
    else:   # GAIN
        gmode, gval = gain
        if gmode < 4:
            c, rate = gval * 16, 31
        else:
            rate = gval
            if gmode == GAIN_LINEAR_DEC:
                c = e - 0x20
            elif gmode == GAIN_EXP_DEC:
                c = e - 1
                c -= c >> 8
            elif gmode == GAIN_LINEAR_INC:
                c = e + 0x20
            else:
                c = e + (0x20 if e < 0x600 else 8)
    new_mode = mode
    # Sustain level: checked on the computed value, before the clamp.
    if mode == DECAY and (c >> 8) == adsr[2]:
        new_mode = SUSTAIN
    if c < 0 or c > ENV_MAX:
        c = 0 if c < 0 else ENV_MAX
        if mode == ATTACK:
            new_mode = DECAY
    return rate, c, new_mode


def simulate_envelope(length, t0, adsr, events, gain=None):
    """Envelope value at each of `length` samples starting at absolute sample t0 (the first active sample).

    adsr: (AR, DR, SL, SR), or None to start in GAIN mode with `gain` = (mode, value/rate).
    events: sorted list of (k, kind, arg) with k relative to t0; kind is 'koff' (release),
    'gain' (switch to GAIN mode arg = (mode, rate); ignored once released) or 'mute' (end of a
    one-shot sample: release with env = 0 at once). An event at k applies before sample k.
    The value at sample k is the one the voice multiplies by at k; a step that fires at k is
    seen from k+1. Only the samples where something can change are visited.
    Returns np.int32 array of the envelope.
    """
    env = np.zeros(length, dtype=np.int32)
    mode = ATTACK if adsr is not None else GAIN
    e = 0
    ei = 0
    n = 0
    ne = len(events)
    while n < length:
        # Apply the events due at n.
        while ei < ne and events[ei][0] <= n:
            _, kind, arg = events[ei]
            if kind == 'mute':
                mode, e = RELEASE, 0
            elif kind == 'koff':
                mode = RELEASE
            elif kind == 'gain' and mode != RELEASE:
                mode, gain = GAIN, arg
            ei += 1
        te = min(events[ei][0], length) if ei < ne else length

        if mode == RELEASE:
            # Every sample: env -= 8, floor 0 (closed form up to the next event).
            if e > 0:
                k = te - n
                env[n:te] = np.maximum(e - 8 * np.arange(k, dtype=np.int32), 0)
                e = max(0, e - 8 * k)
            n = te
            continue

        rate, c, new_mode = _env_step(mode, e, adsr, gain)
        if new_mode != mode:
            # A phase change happens on this very sample: step it alone.
            env[n] = e
            if fires(rate, t0 + n):
                e = c
            mode = new_mode
            n += 1
            continue
        if c == e or rate == 0:
            # Nothing changes until the next event.
            env[n:te] = e
            n = te
            continue
        f = next_fire(rate, t0 + n) - t0
        if f >= te:
            env[n:te] = e
            n = te
            continue
        env[n:f + 1] = e
        e = c
        n = f + 1
    return env


# ---------------------------------------------------------------------------------------------
# Samples (sources) and voices
# ---------------------------------------------------------------------------------------------

@dataclass
class Source:
    """A decoded BRR sample ready to play: intro then loop repeated (loop empty = one-shot).

    end_start: for a one-shot, the decoded index of the first sample of its end block (the voice
    is muted with env = 0 as soon as that block reaches the interpolator).
    """
    name: str
    intro: np.ndarray
    loop: np.ndarray
    end_start: int = 0
    ext: np.ndarray = field(default=None, repr=False)

    def __post_init__(self):
        """Build the playback stream: three zeros (the cleared history), intro, one loop pass."""
        pad = np.zeros(3, dtype=np.int32)
        tail = np.zeros(4, dtype=np.int32) if len(self.loop) == 0 else np.zeros(0, dtype=np.int32)
        self.ext = np.concatenate([pad, self.intro.astype(np.int32), self.loop.astype(np.int32), tail])

    @property
    def looped(self):
        """True when the sample loops."""
        return len(self.loop) > 0

    def taps(self, idx):
        """The 4 interpolation taps (oldest first) for stream positions idx (int64 array)."""
        out = []
        base = 3 + len(self.intro)
        lp = len(self.loop)
        for d in range(4):
            j = idx + d
            if lp:
                j = np.where(j < base, j, base + (j - base) % lp)
            else:
                j = np.minimum(j, len(self.ext) - 1)
            out.append(self.ext[j])
        return out


def source_from_brr(name, brr_bytes, loop_block):
    """Make a Source from BRR bytes and its loop block (None = one-shot), decoding like the hardware."""
    import brr
    intro, loop = brr.loop_stream(brr_bytes, loop_block)
    blocks = len(intro) // 16 if loop_block is None else 0
    return Source(name, intro, loop, end_start=max(0, (blocks - 1) * 16))


@dataclass
class KeyOn:
    """One key-on of one voice, as the driver schedules it.

    kon: sample of the key-on; end: sample of the voice's next key-on (or the end of the song).
    source: sample name (None for a noise voice). pitch: sorted (sample, P) register writes,
    the first at kon. env_events: sorted (sample, kind, arg), see simulate_envelope.
    adsr None: the voice starts in GAIN mode `gain` = (mode, rate or value) instead.
    vol_l/vol_r: VOL L/R written at kon; vol_writes: sorted (sample, VOL_L, VOL_R) writes after it
    (volume slides), each holding until the next.
    """
    voice: int
    kon: int
    end: int
    source: str
    adsr: tuple
    pitch: list
    env_events: list
    vol_l: int
    vol_r: int
    eon: bool
    noise: bool = False
    gain: tuple = None
    inst: str = ''
    vol_writes: list = field(default_factory=list)


@dataclass
class EchoParams:
    """Echo and master registers: MVOL L/R, EVOL L/R, EFB, EDL, FIR C0..C7 (signed 8-bit each)."""
    mvol: tuple = (127, 127)
    evol: tuple = (0, 0)
    efb: int = 0
    edl: int = 0
    fir: tuple = (127, 0, 0, 0, 0, 0, 0, 0)


def echo_delay(edl):
    """Echo delay in samples per side: EDL*512 (EDL 0 = 1 sample)."""
    return edl * 512 if edl else 1


def echo_buffer_bytes(edl):
    """Echo buffer size in ARAM bytes: EDL*2048 (EDL 0 = 4 bytes, one stereo frame)."""
    return edl * 2048 if edl else 4


def render_keyon(k, sources, noise_sig):
    """Render one key-on. Returns (start sample, voice output v int32, envelope int32), or None.

    v = (interp * env) >> 11 & ~1, for the samples from kon+5 (after the key-on delay) to the
    last sample with a non-zero envelope. Before kon+5 the voice is silent.
    """
    a = k.kon + KON_DELAY
    length = k.end - a
    if length <= 0:
        return None

    # Pitch counter: P per sample, position before each sample = sum of the P of the samples before.
    src = None if k.noise else sources[k.source]
    idx = ph = None
    events = [(max(0, t - a), kind, arg) for t, kind, arg in k.env_events if t < k.end]
    if src is not None:
        writes = [(max(0, t - a), p) for t, p in k.pitch if t - a < length]
        if not writes or writes[0][0] != 0:
            raise ValueError(f'voice {k.voice + 1} key-on at {k.kon}: no pitch written at key-on')
        times = np.array([t for t, _ in writes] + [length], dtype=np.int64)
        vals = np.array([p for _, p in writes], dtype=np.int64)
        # Several writes clipped to the same sample (during the key-on delay): the last one wins.
        steps = np.repeat(vals, np.diff(times))
        pos = np.empty(length, dtype=np.int64)
        pos[0] = 0
        np.cumsum(steps[:-1], out=pos[1:])
        idx = pos >> 12
        ph = ((pos >> 4) & 0xFF).astype(np.int32)
        if not src.looped:
            # One-shot: mute when the newest tap reaches the end block.
            m = int(np.searchsorted(idx, src.end_start, side='left'))
            if m < length:
                events.append((m, 'mute', None))
                events.sort(key=lambda ev: ev[0])
    env = simulate_envelope(length, a, k.adsr, events, k.gain)
    nz = np.flatnonzero(env)
    if len(nz) == 0:
        return None
    stop = int(nz[-1]) + 1
    env = env[:stop]
    if src is None:
        interp = noise_sig[a:a + stop].astype(np.int32)
    else:
        s0, s1, s2, s3 = src.taps(idx[:stop])
        interp = interpolate_np(s0, s1, s2, s3, ph[:stop])
    v = ((interp * env) >> 11) & ~1
    return a, v.astype(np.int32), env


@dataclass
class VoiceTrack:
    """One voice's full-length output: v (after envelope), volume L/R and EON per sample."""
    v: np.ndarray
    vol_l: np.ndarray
    vol_r: np.ndarray
    eon: np.ndarray
    sounding: list = field(default_factory=list)   # (first, last+1) sample ranges with env > 0
    keyons: int = 0
    peak: int = 0


def render_voice(keyons, n_total, sources, noise_sig):
    """Render all key-ons of one voice into full-length arrays (a VoiceTrack)."""
    v = np.zeros(n_total, dtype=np.int32)
    vol_l = np.zeros(n_total, dtype=np.int32)
    vol_r = np.zeros(n_total, dtype=np.int32)
    eon = np.zeros(n_total, dtype=bool)
    vt = VoiceTrack(v, vol_l, vol_r, eon)
    for k in keyons:
        if k.kon >= n_total:
            continue
        end = min(k.end, n_total)
        # Volume and EON registers are written at key-on and hold until the next one; volume
        # slides rewrite VOL L/R at their samples (piecewise constant, sample-exact).
        if k.vol_writes:
            ws = [w for w in k.vol_writes if k.kon <= w[0] < end]
            times = np.array([k.kon] + [w[0] for w in ws] + [end], dtype=np.int64)
            vol_l[k.kon:end] = np.repeat([k.vol_l] + [w[1] for w in ws], np.diff(times))
            vol_r[k.kon:end] = np.repeat([k.vol_r] + [w[2] for w in ws], np.diff(times))
        else:
            vol_l[k.kon:end] = k.vol_l
            vol_r[k.kon:end] = k.vol_r
        eon[k.kon:end] = k.eon
        vt.keyons += 1
        kk = k if end == k.end else replace(k, end=end)
        r = render_keyon(kk, sources, noise_sig)
        if r is None:
            continue
        a, out, env = r
        v[a:a + len(out)] = out
        nz = np.flatnonzero(env)
        vt.sounding.append((a + int(nz[0]), a + int(nz[-1]) + 1))
    vt.peak = int(np.abs(v).max()) if n_total else 0
    return vt


# ---------------------------------------------------------------------------------------------
# Mixer and echo
# ---------------------------------------------------------------------------------------------

def _clamp_count(x):
    """Clamp an int array to 16 bits in place; return how many values were clamped."""
    n = int(np.count_nonzero((x < -32768) | (x > 32767)))
    if n:
        np.clip(x, -32768, 32767, out=x)
    return n


def mix(voices):
    """Mix voice tracks in order 0..7 into main and echo-input accumulators per side.

    amp = (v * VOL) >> 7 per side; the accumulator is clamped to 16 bits after each voice's add,
    as the hardware does. Only voices with EON go to the echo input.
    Returns (main_l, main_r, ein_l, ein_r, clamps dict).
    """
    n = len(voices[0].v) if voices else 0
    main = [np.zeros(n, dtype=np.int32), np.zeros(n, dtype=np.int32)]
    ein = [np.zeros(n, dtype=np.int32), np.zeros(n, dtype=np.int32)]
    clamps = {'main_l': 0, 'main_r': 0, 'echo_in_l': 0, 'echo_in_r': 0}
    for vt in voices:
        for side, vol, key in ((0, vt.vol_l, 'l'), (1, vt.vol_r, 'r')):
            amp = (vt.v * vol) >> 7
            main[side] += amp
            clamps['main_' + key] += _clamp_count(main[side])
            amp[~vt.eon] = 0
            ein[side] += amp
            clamps['echo_in_' + key] += _clamp_count(ein[side])
    return main[0], main[1], ein[0], ein[1], clamps


def echo(main, ein, p):
    """Run the echo unit and the master volume over whole signals, block by block.

    main, ein: (left, right) int32 arrays. Each sample: read the ring buffer at the current
    position, h = read >> 1 into an 8-tap history, FIR (C0 on the oldest, C7 on the newest; the
    first 7 products summed and wrapped to 16 bits, then C7's added and clamped),
    out = clamp16((main*MVOL >> 7) + (fir*EVOL >> 7)), write clamp16(ein + (fir*EFB >> 7)) & ~1
    back at the same position. A block of D = EDL*512 samples reads only what the block before
    wrote, so it runs block by block; with EFB = 0 the writes don't depend on the reads and the
    whole signal is one block. Returns (out_l int16, out_r int16, clamps).
    """
    d = echo_delay(p.edl)
    c = [int(x) for x in p.fir]
    outs = []
    clamps = {'fir_l': 0, 'fir_r': 0, 'echo_write_l': 0, 'echo_write_r': 0, 'out_l': 0, 'out_r': 0}
    for side, key in ((0, 'l'), (1, 'r')):
        m_sig, e_sig = main[side], ein[side]
        n = len(m_sig)
        out = np.empty(n, dtype=np.int32)
        buf = np.zeros(d, dtype=np.int32)     # the ring buffer, one side (values already & ~1)
        hist = np.zeros(7, dtype=np.int32)    # the 7 previous h values, oldest first
        mvol, evol = int(p.mvol[side]), int(p.evol[side])
        pre = None
        step = d
        if p.efb == 0:
            # No feedback: what is written doesn't depend on the FIR, so every read is known up
            # front (the write of D samples before) and the whole signal is one block.
            w = e_sig.copy()
            clamps['echo_write_' + key] += _clamp_count(w)
            w &= ~1
            pre = np.concatenate([np.zeros(min(d, n), dtype=np.int32), w[:max(0, n - d)]])
            step = max(n, 1)
        for b0 in range(0, n, step):
            b1 = min(n, b0 + step)
            m = b1 - b0
            h = (buf[:m] if pre is None else pre[b0:b1]) >> 1
            hh = np.concatenate([hist, h])
            # FIR: sum of C0..C6 on the 7 older taps, 16-bit wrap, then C7 on the newest, clamp.
            fir = np.zeros(m, dtype=np.int32)
            for i in range(7):
                if c[i]:
                    fir += (c[i] * hh[i:i + m]) >> 6
            fir = ((fir + 0x8000) & 0xFFFF) - 0x8000
            fir += (c[7] * h) >> 6
            clamps['fir_' + key] += _clamp_count(fir)
            # Output: master volume on the dry mix plus echo volume on the FIR result.
            o = ((m_sig[b0:b1] * mvol) >> 7) + ((fir * evol) >> 7)
            clamps['out_' + key] += _clamp_count(o)
            out[b0:b1] = o
            # Feedback into the buffer at the same positions.
            if pre is None:
                w = e_sig[b0:b1] + ((fir * p.efb) >> 7)
                clamps['echo_write_' + key] += _clamp_count(w)
                buf[:m] = w & ~1
            hist = hh[-7:]
        outs.append(out.astype(np.int16))
    return outs[0], outs[1], clamps


def max_sounding(voices, n_total):
    """Most voices with a non-zero envelope at any one sample."""
    diff = np.zeros(n_total + 1, dtype=np.int32)
    for vt in voices:
        for s, e in vt.sounding:
            diff[s] += 1
            diff[e] -= 1
    return int(np.cumsum(diff).max()) if n_total else 0


def render(keyons, n_total, sources, echo_params, noise_changes=(), stems=False):
    """Render a whole schedule: 8 voices -> mixer -> echo -> stereo int16 at 32000 Hz.

    keyons: list (one per voice, 8 entries; may be empty lists) of KeyOn lists.
    Returns a dict: 'out' (n, 2) int16, 'clamps', 'max_sounding', per-voice 'voices' stats, and
    with stems=True 'stems': per voice (n, 2) int16 of that voice alone (dry + its echo).
    """
    if len(keyons) > VOICES:
        raise ValueError(f'{len(keyons)} voices scheduled; the S-DSP has {VOICES}')
    uses_noise = any(k.noise for ks in keyons for k in ks)
    noise_sig = noise_signal(n_total, sorted(noise_changes)) if uses_noise else None
    tracks = [render_voice(ks, n_total, sources, noise_sig) for ks in keyons]
    ml, mr, el, er, clamps = mix(tracks)
    ol, orr, eclamps = echo((ml, mr), (el, er), echo_params)
    clamps.update(eclamps)
    res = {
        'out': np.stack([ol, orr], axis=1),
        'clamps': clamps,
        'clamps_total': int(sum(clamps.values())),
        'max_sounding': max_sounding(tracks, n_total),
        'voices': [{'keyons': vt.keyons, 'peak_v': vt.peak,
                    'sounding_s': round(sum(e - s for s, e in vt.sounding) / SAMPLE_RATE, 3)}
                   for vt in tracks],
    }
    if stems:
        res['stems'] = []
        for vt in tracks:
            sl, sr, sel, ser, _ = mix([vt])
            a, b, _ = echo((sl, sr), (sel, ser), echo_params)
            res['stems'].append(np.stack([a, b], axis=1))
    return res


def main():
    """Print the rate table and run a quick self-check of the counter and the noise generator."""
    print('rate  period  offset  first fires')
    for r in range(32):
        first = [] if r == 0 else [int(x) for x in fire_times(r, 0, 4 * RATES[r] + 1)[:4]]
        print(f'{r:4d} {RATES[r]:7d} {OFFSETS[r]:7d}  {first}')
    nt = noise_table()
    print(f'noise: {len(nt)} states, first {list(nt[:4])}, unique {len(np.unique(nt))}')


if __name__ == '__main__':
    main()
