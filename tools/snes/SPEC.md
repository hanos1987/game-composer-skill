# tools/snes — S-DSP style renderer: engineering spec

A small Python model of the SNES sound chip (S-DSP, driven by an SPC700 sound driver) that plays an 8-track MIDI
with a bank of real BRR samples. numpy + scipy + the standard library; fluidsynth and ffmpeg as external programs.
Integer maths wherever the hardware is integer. Hardware behaviour below follows the public S-DSP documentation
(fullsnes, https://problemkaputt.de/fullsnes.htm, "SNES APU DSP" chapters).

## Files and owners

| File | What |
|------|------|
| `brr.py` | BRR block decoder (bit-exact), closed-loop encoder, loop-aware stream decoder, SNR helper |
| `bank.py` | builds a sample bank: fluidsynth one-shots -> mono -> resample -> loop -> BRR -> `bank.json` + ARAM map |
| `gauss.py` | the 512-entry S-DSP Gaussian interpolation table |
| `dsp.py` | the S-DSP model: 8 voices, pitch counter, Gaussian interpolation, ADSR/GAIN, noise, mixer, echo/FIR |
| `driver.py` | the "sound driver": MIDI + song config -> per-voice key-on/key-off/pitch/volume schedule |
| `render.py` | CLI: MIDI + song.json + bank -> 32 kHz int16 stereo WAV + JSON report (+ optional per-voice stems) |
| `master.py` | CLI: 32 kHz WAV -> 48 kHz, -14 LUFS, <= -1 dBTP master WAV (24-bit), 320 kbps MP3, waveform PNG |
| `test_brr.py`, `test_snes.py` | unittest proofs (BRR round trip, voice count, echo buffer size and delay, envelopes, pitch) |

Run everything from the repo root. All CLIs use argparse and print what they do.

## BRR (brr.py)

Block = 9 bytes: header + 8 data bytes = 16 samples (high nibble first). Header bits: 7-4 shift (range), 3-2 filter,
1 loop, 0 end. Decoder, per nibble (p1 = previous output sample, p2 = the one before, both in the stored 16-bit
form; this is the hardware algorithm as published):

```
s = signed 4-bit nibble (-8..7)
s = (s << shift) >> 1
if shift >= 13: s = -2048 if s < 0 else 0
f = header & 0x0C
if f >= 8:
    s += p1; s -= (p2 >> 1)
    if f == 8:  s += (p2 >> 1) >> 4; s += (p1 * -3) >> 6        # filter 2
    else:       s += (p1 * -13) >> 7; s += ((p2 >> 1) * 3) >> 4  # filter 3
elif f:                                                          # filter 1
    s += p1 >> 1; s += (-p1) >> 5
s = clamp(s, -32768, 32767)
s = int16 wrap of (s * 2)          # the stored/output sample
```

`>>` is an arithmetic (floor) shift. API:
- `decode_block(header, data8, p1, p2) -> (list of 16 ints, p1, p2)`
- `decode(brr) -> np.int16 array` (blocks 0 .. the block with the end flag)
- `decode_stream(brr, loop_block, n) -> np.int16 array of n samples`: plays like the hardware: at the end block, jump
  to `loop_block` keeping p1/p2 (history carries across the wrap). `loop_block=None`: stops at the end block (returns
  the shorter array).
- `encode(pcm, loop_start=None) -> bytes`: pcm is int16-range; padded with zeros to a multiple of 16. Closed loop:
  each block tries every shift 0..12 and filter 0..3 against the real decoder state and keeps the least squared
  error (never pick a nibble whose decode wraps). Block 0 and the loop-start block are forced to filter 0, so loops
  decode the same on every pass. End flag on the last block; loop flag on the last block when looped.
  `loop_start` must be a multiple of 16. Must encode 40k samples in under ~20 s.
- `snr_db(ref, test)`.

## Sample bank (bank.py)

`python3 tools/snes/bank.py SPEC.json --out DIR`. Spec format: `<piece>/bank_spec.json`. Per sample:
1. Render with fluidsynth (`-ni -q -r 48000 -g 0.5`, reverb and chorus off, float or 16-bit) a one-note MIDI:
   program `prog` (or channel 10 key `drum`), all `notes` at once at velocity `vel`, held for `render_s` minus 0.3 s.
   Optional `bank`: CC0 = bank before the program change (e.g. 8:80 sine). Optional `kit`: program change `kit` on
   channel 10 before a drum note (e.g. 48 = orchestra kit).
2. Mono = (L+R)/2. Trim leading silence (first sample above -50 dBFS, back off 2 ms). Optional `skip_s`: then drop
   the first `skip_s` seconds and fade in over 5 ms (raised cosine), for slow attacks (pads, glass), so the loop
   comes from the steady part; `preloop_s` and the tonal f0 window (which ends `skip_s` earlier) count from there.
3. Modes:
   - `tonal`: measure f0 by autocorrelation in the steady part (0.3 s .. render_s - 0.5 s), searching only lags within
     ±3 % of the nominal period of `notes[0]`. Resample to `rate = f0 * spc` (so one cycle is exactly `spc` samples).
     Loop length `L = spc * loop_cycles` (a multiple of 16). Loop start = the multiple of 16 nearest `preloop_s *
     rate`, refined within ±4 blocks to the best waveform match (least squared difference between the `xfade`
     samples before loop end and before loop start). Then crossfade (equal power) the last `xfade` samples of the
     loop into the samples before loop start. Sample ends at loop start + L.
   - `tail`: fixed `rate`; loop start near `preloop_s`, loop length `loop_len` (multiple of 16), same refine and
     crossfade. f0 is not measured.
   - `oneshot`: fixed `rate`, `length_s` long, cosine fade-out over the last `fade_s`, ends in silence (no loop).
4. Peak-normalize to `peak_dbfs` (before encoding), encode BRR, decode back (first pass and two loop passes),
   report SNR and max abs error.
5. Write `DIR/<name>.brr` (raw blocks), `DIR/bank.json` and `DIR/preview/<name>.wav` (decoded, 32 kHz, at root
   pitch, looped samples played for 1.5 s).

`bank.json`: `{"samples": [{"name", "file", "root": notes[0] or 60 for drums, "rate", "f0" (tonal only, else null),
"blocks", "bytes", "loop_block" (or null), "loop_samples", "snr_db", "max_err", "aram_addr", "bank", "kit",
"skip_s" (null when not given)}], "aram": {...},
"total_sample_bytes"}`. ARAM map: page 0/1, driver reserve, sequence reserve, sample directory (4 bytes per sample:
start addr, loop addr), samples packed from `sample_addr`, echo buffer at `0x10000 - edl*2048`. Fail (non-zero exit)
if the samples run into the echo buffer or the whole map passes 65536 bytes. Print the map as a table.

## Gaussian table (gauss.py)

The real 512-entry hardware table (fullsnes lists it; it starts with 16 zeros and ends at 0x519 = 1305). `GAUSS` as
a tuple and a numpy int32 array. Interpolation for 4 consecutive samples s0 (oldest) .. s3 and phase
`ph = (pos >> 4) & 0xFF`:

```
out  = (GAUSS[255 - ph] * s0) >> 11
out += (GAUSS[511 - ph] * s1) >> 11
out += (GAUSS[256 + ph] * s2) >> 11
out  = int16 wrap(out)
out += (GAUSS[ph] * s3) >> 11
out  = clamp16(out) & ~1
```

## S-DSP model (dsp.py)

32000 Hz output, 8 voices, exactly. Vectorize with numpy per note or per block; a full 2:20 song must render in
under 3 minutes on this box.

- **Pitch**: 14-bit register P (0..0x3FFF; 0x1000 = the sample's own rate). Per output sample the position counter
  adds P; sample index = pos >> 12, Gaussian phase = (pos >> 4) & 0xFF, taps = stream[i .. i+3] where the stream
  is three zeros followed by the decoded BRR (`brr.decode_stream`). On key-on the counter and history reset and the
  voice stays silent for 5 samples (hardware KON delay).
- **Noise**: one global 15-bit LFSR, starting at 0x4000, stepped when the noise rate (FLG bits 4-0, same rate table
  as envelopes) fires: `fb = (n << 13) ^ (n << 14); n = (fb & 0x4000) ^ (n >> 1)`. A voice with its NON bit plays
  `int16(n * 2)` instead of its sample (the envelope still applies). Precompute the 32767-step sequence once.
- **Global counter and rates**: counter starts at 0, decrements every sample, wraps from -1 to 30719. A rate r fires
  when `(counter + OFFSETS[r]) % RATES[r] == 0`, with
  `RATES = [30721, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24,
  20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]` and `OFFSETS = [1, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0,
  1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 536, 0, 1040, 0, 0]`. Rate 0 never fires.
- **Envelope** (11-bit, 0..0x7FF), computed every sample, stored only when its rate fires (release: every sample):
  - release (after KOFF, or at the end of a sample with no loop, where env is also set to 0 at once): env -= 8, floor 0.
  - ADSR attack: rate = AR*2+1; env += 0x400 if rate == 31 else 0x20. Past 0x7FF: env = 0x7FF, go to decay.
  - ADSR decay: rate = DR*2 + 16; env -= 1; env -= env >> 8. When (env >> 8) == SL: go to sustain.
  - ADSR sustain: rate = SR; env -= 1; env -= env >> 8.
  - GAIN direct: env = value*16. GAIN linear decrease (mode 4): env -= 0x20. Exp decrease (5): env -= 1; env -=
    env >> 8. Linear increase (6): env += 0x20. Bent increase (7): +0x20 below 0x600, else +8. Clamp 0..0x7FF.
  - KON: env = 0, mode attack.
- **Voice output**: `v = (interp * env) >> 11 & ~1`; per side `amp = (v * VOL) >> 7` (VOL signed 8-bit). VOL L/R
  are per-sample arrays per voice: set at key-on, rewritten by volume-slide writes (piecewise constant).
- **Mixer**: main and echo-input accumulators, per side, add voices 0..7 in order with a 16-bit clamp after each add;
  only voices with EON go to the echo input.
- **Echo**: delay D = EDL*512 samples per side (EDL 0 = 1 sample); buffer bytes = EDL*2048 (EDL 0 = 4). Each sample:
  read the buffer at the current position -> h = read >> 1 -> 8-tap history; FIR with C7 on the newest:
  `fir = sum_{i=0..6} (C_i * h[n-7+i]) >> 6`, int16 wrap, `+= (C7 * h[n]) >> 6`, clamp16.
  `out = clamp16(((mix * MVOL) >> 7) + ((fir * EVOL) >> 7))`;
  write `clamp16(echo_in + ((fir * EFB) >> 7)) & ~1` back at the same position; advance. Since D >= 512 > 8, the
  echo can run block-wise (blocks of D samples) with numpy.
- Count every clamp in the mixer, echo input and output and report them.

## Driver (driver.py)

Input: a MIDI whose tracks 1..8 are voices V1..V8 (track 0 = conductor; more than 8 voice tracks, or two
overlapping notes on one track, is an error). Instrument for a note: channel 9 -> `{"drum": key}` match; else the
track's current program on that channel -> `{"prog": p}` match. A match may also carry `"bank": N`: it then only
matches when the channel's CC0 is N, and it wins over matches without "bank" (most specific first; else the first
in the list). Unknown = error.

**Channel state**: CC7, CC11 (expression), CC0 (bank), pitch bend (14-bit, centre 8192) and the bend range are kept
per MIDI channel from every track's events on it (so drum hits on channel 9 sent by any track use channel 9's
state). Bend range = RPN 0 (CC101 = 0, CC100 = 0, then CC6 = semitones, CC38 = cents), default 2 semitones. A
note-on sees the changes at earlier ticks and, at its own tick, those of other tracks and those before it in its own
track. Program, CC10 (pan) and the legato CC stay the track's own. midifile.py drops pitch bends, so the driver
re-reads each track chunk (checked against midifile's parse).

Song config `<piece>/snes_song.json`: `dsp` (mvol, evol, efb, edl, fir, esa_page), `driver` (early_koff_samples,
vel_curve, `expr_curve` (default 1.0), vol_scale, tick_samples, legato_cc, tail_s), `instruments` (name, match,
sample or `noise` (noise rate), `note` or `note_map` for drums, `adsr` [AR, DR, SL, SR] or null with `gain_on`,
`release` null or {"mode": "exp"|"linear", "rate"}, `ignore_off`, `vol`, `echo`, optional `vibrato` {delay_s,
rate_hz, cents}).

- Times: tick -> seconds (tempo map) -> sample = round(s * 32000).
- Pitch: tonal samples (f0 set): `P = round(4096 * rate/32000 * f_target/f0)`, f_target = 440 * 2^((note-69)/12).
  Others: `P = round(4096 * rate/32000 * 2^((note - root)/12))`; drums play `note` (or `note_map[key]`). P outside
  1..0x3FFF is an error.
- Pitch bend: `P = round(P_base * 2^(((bend-8192)/8192) * range/12) * 2^(vibrato cents/1200))`, written at key-on,
  at each legato change, at every bend or range change on the note's channel while it sounds (same stop as the
  vibrato), and at each vibrato tick (the vibrato holds its last tick's value between ticks; one write per sample,
  only when P changes). Out-of-range P is an error.
- Volume: `VOL = round(vol * vol_scale * (vel/127)^vel_curve * cc7/127 * (cc11/127)^expr_curve)` (CC7, CC11 of the
  note's channel; with CC11 = 127 this is the formula without expression, bit for bit); pan p = CC10/127 of the
  track (latest value); `VOL_L = round(VOL * min(1, 2*(1-p)))`, `VOL_R = round(VOL * min(1, 2*p))`, both clamped
  to 0..127.
- Volume slides: every CC7 or CC11 event on the key-on's channel after its note-on and before the voice's next
  key-on becomes a VOL L/R write at that sample (key-on note's velocity and pan; pitch is untouched). The DSP holds
  each value from its sample on (`KeyOn.vol_writes`).
- GAIN start: `"adsr": null` with `"gain_on": {"mode": "linear_inc"|"bent_inc"|"linear_dec"|"exp_dec"|"direct",
  "rate": r, "value": v}` starts the voice at key-on (env 0) in that GAIN mode (rate r; direct: env = v*16) instead
  of ADSR. Used for the reverse cymbal (linear increase, rate 4: 0x20 per 1024 samples, 0x7E0 after 63 steps).
- Key-off: at the MIDI note-off, instruments with `release` switch the voice to that GAIN mode (soft release, the
  voice stays keyed); instruments with `ignore_off` do nothing; others KOFF (hardware 8 ms release).
- Early key-off: the voice gets a KOFF `early_koff_samples` before its next key-on (never earlier than 32 samples
  after its own key-on), so the hardware release ends before the new KON (no clicks).
- Legato: when the track's CC `legato_cc` is >= 64 at a note's start and the previous note on that voice has the same
  instrument and ended within 2 ticks of this start, there is no KOFF/KON: only the pitch register changes.
- Vibrato: from `delay_s` after key-on, fade in over 0.15 s, sine of `rate_hz` and ±`cents`; the pitch register is
  rewritten every `tick_samples` samples (integer P).
- Report: notes per voice, KON count, early KOFFs, legato changes, volume-slide writes, max voices keyed or sounding
  at once (must be <= 8), any errors.

## Render (render.py)

`python3 tools/snes/render.py MIDI --song SONG.json --out PREFIX [--stems DIR] [--seconds S]`.
Bank path in the song file is relative to the song file. Writes `PREFIX_32k.wav` (int16 stereo 32000 Hz, the raw
DSP output, last note-off + `tail_s`), `PREFIX_render.json` (DSP settings, echo buffer bytes, per-voice stats, clamp
counts, max voices, timing). `--stems DIR` also writes each voice alone (dry+its echo) as 32 kHz WAVs for mixing.

## Master (master.py)

`python3 tools/snes/master.py PREFIX_32k.wav --out PREFIX [--fade 0.5] [--lufs -14] [--tp -1] [--lra 20]`:
1. int16 -> float, resample 32000 -> 48000 with `scipy.signal.resample_poly(x, 3, 2)`.
2. Cosine fade-out over the last `--fade` seconds.
3. Measure integrated LUFS and true peak with ffmpeg (`ebur128=peak=true` or `loudnorm` print). Gain to -14 LUFS.
   If the gained true peak would pass -1.5 dBTP, put ffmpeg `alimiter` (attack 5 ms, release 80 ms, level=false)
   in front so the result lands at <= -1.5 dBTP, then a linear two-pass `loudnorm` (I=-14, TP=-1.5, LRA=`--lra`
   (default 20, 1..50), linear=true). loudnorm falls back to dynamic mode when the measured loudness range is over
   the LRA target, so very wide pieces (25-35 LU) run with `--lra 50`; a dynamic fallback is a failure.
   Re-measure; must be -14.0 ± 0.2 LUFS and <= -1.0 dBTP, else fail.
4. Write `PREFIX.wav` (48 kHz, pcm_s24le), `PREFIX.mp3` (libmp3lame 320k), `PREFIX_waveform.png`
   (`showwavespic=s=1600x400:colors=0x4fc3f7`), and print/return the measurements of the WAV and the MP3
   (LUFS, true peak, LRA, duration, clipped samples).

## Tests

`python3 -m unittest discover -s tools/snes -p 'test_*.py'` must pass in under ~2 minutes.
- `test_brr.py`: known-value decode vectors (e.g. shift 12 filter 0 nibble 7 -> 28672, nibble -8 -> -32768);
  round trip of a 1 kHz sine (-3 dBFS) with SNR >= 30 dB; noise; a looped sample decodes identically on loop passes
  2 and 3; every sample in a built bank meets its SNR floor if a bank path is given by env var `SNES_BANK`.
- `test_snes.py`: Gaussian table (512 entries, 16 leading zeros, last 1305, monotonic, each phase's 4 taps sum to
  2040..2052); echo buffer bytes = EDL*2048 for EDL 1..15 (4 bytes at EDL 0) and an impulse through an EON voice
  with FIR C7=127 (others 0) and EFB=0 comes back exactly EDL*512 samples after the dry impulse, for EDL 1..5; with
  EFB=64 the second repeat is at 2*D with about half the level; ADSR: AR 15 reaches 0x7FF within 2 samples,
  release falls from 0x7FF to 0 in 256 samples; pitch: P = 0x1000 plays at the sample's rate and a 440 Hz tonal
  test sample at A4 renders within 1 cent; voice count: the driver rejects a 9-voice MIDI and a track with
  overlapping notes, and for the song MIDI given in env var `SNES_MIDI` (if set) the max voices sounding at once
  is <= 8; volume slides (a CC11 ramp with expr_curve 2 -> VOL writes at the right samples and values, held
  sample-exactly by the DSP); pitch bend with a 12-semitone RPN range within 1 cent at +4 and -1 semitones; bank-only
  matching and its priority; `gain_on` linear increase rate 4 reaching 0x7E0 after 63 steps; master `--lra 50`
  with `--fade 2` accepted (and `--lra 60` refused). `test_brr.py` also covers the bank's `bank`/`kit` MIDI events
  and `skip_s` (and a real FluidSynth build recording them, when FluidSynth and FluidR3_GM are installed).

## Style

Match `tools/midifile.py`: a header comment (what it does, how to run), a docstring on every function and class,
comments on each block. No commits. Do not touch files outside `tools/snes/` (and the piece's generated outputs).
