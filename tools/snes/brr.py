#!/usr/bin/env python3
# BRR (bit rate reduction) codec for the SNES S-DSP model in tools/snes.
#
# What it does: decodes BRR blocks bit-exactly the way the S-DSP does (shift, 4 prediction
# filters, clamp, 15-bit store), decodes whole samples and looped streams (history carries
# across the loop wrap, as on the hardware), and encodes int16 PCM into BRR with a closed-loop
# search: every block tries all shift/filter pairs against the real decoder state and keeps the
# one with the least squared error. bank.py, dsp.py and test_brr.py import it. numpy only.
#
# How to run: python3 tools/snes/brr.py FILE.brr [--loop BLOCK]   (prints a summary of the file)
#
# Block layout: 9 bytes = header + 8 data bytes (16 nibbles, high nibble first).
# Header bits: 7-4 shift (range), 3-2 filter, 1 loop, 0 end.

import argparse

import numpy as np

BLOCK_BYTES = 9
BLOCK_SAMPLES = 16
MAX_SHIFT = 12      # shifts 13..15 are degenerate on the hardware; the encoder never uses them

# Every (shift, filter) pair the encoder tries, as flat arrays, and the 16 nibble values.
_SHIFTS = np.repeat(np.arange(MAX_SHIFT + 1, dtype=np.int64), 4)
_FILTERS = np.tile(np.arange(4, dtype=np.int64), MAX_SHIFT + 1)
_NIBBLES = np.arange(-8, 8, dtype=np.int64)
# The nibble part of the decode, (nibble << shift) >> 1, for every pair and nibble: (52, 16).
_BASE = (_NIBBLES[None, :] << _SHIFTS[:, None]) >> 1


def _clamp16(v):
    """Clamp an int to the signed 16-bit range."""
    return -32768 if v < -32768 else 32767 if v > 32767 else v


def _wrap16(v):
    """Wrap an int to signed 16 bits (two's complement)."""
    return ((v + 32768) & 0xFFFF) - 32768


def decode_block(header, data8, p1, p2):
    """Decode one 9-byte block's 16 samples, bit-exact to the S-DSP.

    header is the header byte, data8 the 8 data bytes; p1 is the previous output sample and p2
    the one before it (stored 16-bit form). Returns (list of 16 ints, new p1, new p2).
    """
    shift = header >> 4
    f = header & 0x0C
    out = []
    for byte in data8:
        for nib in (byte >> 4, byte & 0x0F):
            # Signed 4-bit nibble, scaled by the shift.
            s = nib - 16 if nib >= 8 else nib
            s = (s << shift) >> 1
            if shift >= 13:
                s = -2048 if s < 0 else 0
            # Prediction filter from the last two outputs.
            if f >= 8:
                s += p1
                s -= p2 >> 1
                if f == 8:
                    s += (p2 >> 1) >> 4
                    s += (p1 * -3) >> 6
                else:
                    s += (p1 * -13) >> 7
                    s += ((p2 >> 1) * 3) >> 4
            elif f:
                s += p1 >> 1
                s += (-p1) >> 5
            # Clamp, then store as 15 bits doubled (with the hardware's 16-bit wrap).
            s = _wrap16(_clamp16(s) * 2)
            out.append(s)
            p2, p1 = p1, s
    return out, p1, p2


def _blocks(brr):
    """Split BRR bytes into a list of (header, data8) pairs, up to and including the end block."""
    if len(brr) % BLOCK_BYTES:
        raise ValueError(f'BRR length {len(brr)} is not a multiple of {BLOCK_BYTES}')
    blocks = []
    for i in range(0, len(brr), BLOCK_BYTES):
        header = brr[i]
        blocks.append((header, brr[i + 1:i + BLOCK_BYTES]))
        if header & 1:
            break
    return blocks


def _decode_range(blocks, start, p1, p2):
    """Decode blocks[start:] from history (p1, p2). Returns (list of ints, p1, p2)."""
    out = []
    for header, data in blocks[start:]:
        samples, p1, p2 = decode_block(header, data, p1, p2)
        out.extend(samples)
    return out, p1, p2


def decode(brr):
    """Decode a BRR sample once, blocks 0 up to the end-flag block. Returns np.int16 array."""
    out, _, _ = _decode_range(_blocks(brr), 0, 0, 0)
    return np.array(out, dtype=np.int16)


def _passes(brr, loop_block, max_passes):
    """Decode the part before the loop and the loop passes, like the hardware plays them.

    Returns (pre, passes, repeat_from): pre is the samples before loop_block (list), passes a
    list of loop passes (lists), and repeat_from the index of the pass that the last pass
    repeats (the loop's entry history came back), or None if max_passes ran out first.
    """
    blocks = _blocks(brr)
    if not 0 <= loop_block < len(blocks):
        raise ValueError(f'loop block {loop_block} outside the sample ({len(blocks)} blocks)')
    pre, p1, p2 = _decode_range(blocks[:loop_block], 0, 0, 0)
    passes = []
    seen = {}       # entry history (p1, p2) -> pass index
    for _ in range(max_passes):
        # A pass's output depends only on the history it enters with.
        if (p1, p2) in seen:
            return pre, passes, seen[(p1, p2)]
        seen[(p1, p2)] = len(passes)
        out, p1, p2 = _decode_range(blocks, loop_block, p1, p2)
        passes.append(out)
    return pre, passes, None


def decode_stream(brr, loop_block, n):
    """Decode n samples the way the hardware plays the sample. Returns np.int16 array.

    At the end block the voice jumps to loop_block, keeping the filter history. With
    loop_block None it stops at the end block (the result is then shorter than n).
    """
    if loop_block is None:
        return decode(brr)[:n]
    pre, passes, repeat_from = _passes(brr, loop_block, max_passes=64)
    out = list(pre)
    # Play passes in order until n samples, or until the passes start to repeat.
    for p in passes:
        if len(out) >= n:
            break
        out.extend(p)
    if len(out) < n:
        if repeat_from is None:
            # History never settled in 64 passes: keep decoding the slow way.
            blocks = _blocks(brr)
            p1, p2 = out[-1], out[-2]
            while len(out) < n:
                more, p1, p2 = _decode_range(blocks, loop_block, p1, p2)
                out.extend(more)
        else:
            # The passes cycle from repeat_from onward: tile that cycle.
            cycle = np.array([s for p in passes[repeat_from:] for s in p], dtype=np.int16)
            head = np.array(out, dtype=np.int16)
            reps = -(-(n - len(head)) // len(cycle))
            return np.concatenate([head, np.tile(cycle, reps)])[:n]
    return np.array(out[:n], dtype=np.int16)


def loop_stream(brr, loop_block):
    """Decode a looped sample as (intro, loop) int16 arrays: the stream is intro, then loop forever.

    Checks that loop passes 2 and 3 are identical and raises ValueError if not (the encoder
    forces filter 0 on the loop-start block, so its samples always pass). When pass 1 already
    equals pass 2, intro is just the blocks before the loop. With loop_block None, returns
    (decode(brr), empty array).
    """
    if loop_block is None:
        return decode(brr), np.zeros(0, dtype=np.int16)
    pre, passes, _ = _passes(brr, loop_block, max_passes=3)
    while len(passes) < 3:
        # The history repeated early: the passes so far are all the same pass.
        passes.append(passes[-1])
    if passes[1] != passes[2]:
        raise ValueError(f'loop passes 2 and 3 differ (loop block {loop_block}); '
                         'the loop-start block needs filter 0')
    intro = pre if passes[0] == passes[1] else pre + passes[0]
    return np.array(intro, dtype=np.int16), np.array(passes[1], dtype=np.int16)


def _filter_terms(f, p1, p2):
    """Prediction term of each filter (array f) for histories p1, p2 (int64 arrays)."""
    h = p2 >> 1
    t1 = (p1 >> 1) + ((-p1) >> 5)
    t2 = p1 - h + (h >> 4) + ((p1 * -3) >> 6)
    t3 = p1 - h + ((p1 * -13) >> 7) + ((h * 3) >> 4)
    return np.where(f == 0, 0, np.where(f == 1, t1, np.where(f == 2, t2, t3)))


def _encode_block(x, p1, p2, force_filter0):
    """Find the best shift/filter/nibbles for one block of 16 target samples x (int64).

    Tries every pair against the real decoder state (p1, p2); each sample takes the nibble
    whose decode is closest, never one whose decode would wrap. Returns
    (header without flags, data bytes, decoded samples, p1, p2).
    """
    n_pairs = len(_SHIFTS)
    q1 = np.full(n_pairs, p1, dtype=np.int64)
    q2 = np.full(n_pairs, p2, dtype=np.int64)
    sse = np.zeros(n_pairs, dtype=np.float64)
    nibs = np.zeros((n_pairs, BLOCK_SAMPLES), dtype=np.int64)
    outs = np.zeros((n_pairs, BLOCK_SAMPLES), dtype=np.int64)
    rows = np.arange(n_pairs)
    big = np.float64(1e18)
    for i in range(BLOCK_SAMPLES):
        # Candidate pre-store values for all pairs and all nibbles: (52, 16).
        s = _BASE + _filter_terms(_FILTERS, q1, q2)[:, None]
        # Values outside -16384..16383 would clamp or wrap when doubled: not allowed.
        ok = (s >= -16384) & (s <= 16383)
        err = (s * 2 - x[i]).astype(np.float64) ** 2
        err = np.where(ok, err, big)
        k = np.argmin(err, axis=1)
        chosen = s[rows, k] * 2
        # A pair with no valid nibble at all collects the huge error and drops out.
        sse += err[rows, k]
        nibs[:, i] = _NIBBLES[k]
        outs[:, i] = chosen
        q2 = q1
        q1 = chosen
    if force_filter0:
        sse = np.where(_FILTERS == 0, sse, np.inf)
    best = int(np.argmin(sse))
    shift, filt = int(_SHIFTS[best]), int(_FILTERS[best])
    nb = nibs[best] & 0x0F
    data = bytes(int(nb[j] << 4 | nb[j + 1]) for j in range(0, BLOCK_SAMPLES, 2))
    dec = outs[best]
    return (shift << 4) | (filt << 2), data, dec, int(dec[-1]), int(dec[-2])


def encode(pcm, loop_start=None):
    """Encode int16-range PCM into BRR bytes with a closed-loop shift/filter search.

    pcm is padded with zeros to a multiple of 16. loop_start (a multiple of 16, or None) marks
    the loop: its block and block 0 are forced to filter 0 so every loop pass decodes the
    same. The last block gets the end flag, plus the loop flag when looped.
    """
    x = np.clip(np.round(np.asarray(pcm, dtype=np.float64)), -32768, 32767).astype(np.int64)
    if len(x) == 0:
        x = np.zeros(BLOCK_SAMPLES, dtype=np.int64)
    pad = (-len(x)) % BLOCK_SAMPLES
    x = np.concatenate([x, np.zeros(pad, dtype=np.int64)])
    n_blocks = len(x) // BLOCK_SAMPLES
    loop_block = None
    if loop_start is not None:
        if loop_start % BLOCK_SAMPLES or not 0 <= loop_start < len(x):
            raise ValueError(f'loop_start {loop_start} must be a multiple of 16 inside the sample')
        loop_block = loop_start // BLOCK_SAMPLES
    out = bytearray()
    p1 = p2 = 0
    for b in range(n_blocks):
        target = x[b * BLOCK_SAMPLES:(b + 1) * BLOCK_SAMPLES]
        header, data, _, p1, p2 = _encode_block(target, p1, p2, b == 0 or b == loop_block)
        # Flags on the last block: end, and loop when the sample loops.
        if b == n_blocks - 1:
            header |= 1
            if loop_block is not None:
                header |= 2
        out.append(header)
        out += data
    return bytes(out)


def snr_db(ref, test):
    """Signal-to-noise ratio of test against ref in dB (over the shorter length; inf if equal)."""
    n = min(len(ref), len(test))
    r = np.asarray(ref[:n], dtype=np.float64)
    e = r - np.asarray(test[:n], dtype=np.float64)
    noise = float(np.sum(e * e))
    signal = float(np.sum(r * r))
    if noise == 0.0:
        return float('inf')
    if signal == 0.0:
        return float('-inf')
    return 10.0 * np.log10(signal / noise)


def main():
    """Print a short summary of a BRR file: blocks, flags, filters used and decoded peak."""
    ap = argparse.ArgumentParser(description='Print a summary of a raw BRR sample file.')
    ap.add_argument('brr', help='raw BRR file (9-byte blocks)')
    ap.add_argument('--loop', type=int, default=None, help='loop block, to check loop passes')
    args = ap.parse_args()
    with open(args.brr, 'rb') as f:
        data = f.read()
    blocks = _blocks(data)
    filters = [0, 0, 0, 0]
    for header, _ in blocks:
        filters[(header >> 2) & 3] += 1
    pcm = decode(data)
    last = blocks[-1][0]
    print(f'{args.brr}: {len(blocks)} blocks, {len(pcm)} samples, end flag {last & 1}, '
          f'loop flag {(last >> 1) & 1}')
    print(f'  filters used: {filters}, peak {int(np.max(np.abs(pcm.astype(np.int32))))}')
    if args.loop is not None:
        intro, loop = loop_stream(data, args.loop)
        print(f'  loop: intro {len(intro)} samples, loop {len(loop)} samples, passes 2 and 3 match')


if __name__ == '__main__':
    main()
