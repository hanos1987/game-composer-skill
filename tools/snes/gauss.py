#!/usr/bin/env python3
# The S-DSP 4-point Gaussian interpolation table and the interpolation itself, for tools/snes.
#
# What it does: holds the 512-entry hardware table the S-DSP uses to interpolate between BRR
# samples (GAUSS as a tuple and as a numpy int32 array) and applies it, one sample at a time or
# vectorized over numpy arrays, with the hardware's integer order of operations (the 16-bit wrap
# after the third tap, the clamp after the fourth, the low bit cleared). dsp.py and test_snes.py
# import it. numpy only.
#
# Where the table comes from: fullsnes by Martin Korth (https://problemkaputt.de/fullsnes.htm),
# chapter "SNES APU DSP BRR Pitch", section "4-Point Gaussian Interpolation", which lists the
# 512 hardware values in hex (entries 000h..0FFh then 100h..1FFh). They were copied as data;
# no emulator code was used. The interpolation below is the 16-bit form of the same formula
# (samples stored doubled, so SAR 11 instead of SAR 10 followed by SAR 1).
#
# How to run: python3 tools/snes/gauss.py   (checks the table and prints its properties)

import numpy as np

# The hardware table, 512 entries, read row by row (16 per row).
GAUSS = (
       0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,
       1,    1,    1,    1,    1,    1,    1,    1,    1,    1,    1,    2,    2,    2,    2,    2,
       2,    2,    3,    3,    3,    3,    3,    4,    4,    4,    4,    4,    5,    5,    5,    5,
       6,    6,    6,    6,    7,    7,    7,    8,    8,    8,    9,    9,    9,   10,   10,   10,
      11,   11,   11,   12,   12,   13,   13,   14,   14,   15,   15,   15,   16,   16,   17,   17,
      18,   19,   19,   20,   20,   21,   21,   22,   23,   23,   24,   24,   25,   26,   27,   27,
      28,   29,   29,   30,   31,   32,   32,   33,   34,   35,   36,   36,   37,   38,   39,   40,
      41,   42,   43,   44,   45,   46,   47,   48,   49,   50,   51,   52,   53,   54,   55,   56,
      58,   59,   60,   61,   62,   64,   65,   66,   67,   69,   70,   71,   73,   74,   76,   77,
      78,   80,   81,   83,   84,   86,   87,   89,   90,   92,   94,   95,   97,   99,  100,  102,
     104,  106,  107,  109,  111,  113,  115,  117,  118,  120,  122,  124,  126,  128,  130,  132,
     134,  137,  139,  141,  143,  145,  147,  150,  152,  154,  156,  159,  161,  163,  166,  168,
     171,  173,  175,  178,  180,  183,  186,  188,  191,  193,  196,  199,  201,  204,  207,  210,
     212,  215,  218,  221,  224,  227,  230,  233,  236,  239,  242,  245,  248,  251,  254,  257,
     260,  263,  267,  270,  273,  276,  280,  283,  286,  290,  293,  297,  300,  304,  307,  311,
     314,  318,  321,  325,  328,  332,  336,  339,  343,  347,  351,  354,  358,  362,  366,  370,
     374,  378,  381,  385,  389,  393,  397,  401,  405,  410,  414,  418,  422,  426,  430,  434,
     439,  443,  447,  451,  456,  460,  464,  469,  473,  477,  482,  486,  491,  495,  499,  504,
     508,  513,  517,  522,  527,  531,  536,  540,  545,  550,  554,  559,  563,  568,  573,  577,
     582,  587,  592,  596,  601,  606,  611,  615,  620,  625,  630,  635,  640,  644,  649,  654,
     659,  664,  669,  674,  678,  683,  688,  693,  698,  703,  708,  713,  718,  723,  728,  732,
     737,  742,  747,  752,  757,  762,  767,  772,  777,  782,  787,  792,  797,  802,  806,  811,
     816,  821,  826,  831,  836,  841,  846,  851,  855,  860,  865,  870,  875,  880,  884,  889,
     894,  899,  904,  908,  913,  918,  923,  927,  932,  937,  941,  946,  951,  955,  960,  965,
     969,  974,  978,  983,  988,  992,  997, 1001, 1005, 1010, 1014, 1019, 1023, 1027, 1032, 1036,
    1040, 1045, 1049, 1053, 1057, 1061, 1066, 1070, 1074, 1078, 1082, 1086, 1090, 1094, 1098, 1102,
    1106, 1109, 1113, 1117, 1121, 1125, 1128, 1132, 1136, 1139, 1143, 1146, 1150, 1153, 1157, 1160,
    1164, 1167, 1170, 1174, 1177, 1180, 1183, 1186, 1190, 1193, 1196, 1199, 1202, 1205, 1207, 1210,
    1213, 1216, 1219, 1221, 1224, 1227, 1229, 1232, 1234, 1237, 1239, 1241, 1244, 1246, 1248, 1251,
    1253, 1255, 1257, 1259, 1261, 1263, 1265, 1267, 1269, 1270, 1272, 1274, 1275, 1277, 1279, 1280,
    1282, 1283, 1284, 1286, 1287, 1288, 1290, 1291, 1292, 1293, 1294, 1295, 1296, 1297, 1297, 1298,
    1299, 1300, 1300, 1301, 1302, 1302, 1303, 1303, 1303, 1304, 1304, 1304, 1304, 1304, 1305, 1305,
)

GAUSS_NP = np.array(GAUSS, dtype=np.int32)


def _wrap16(v):
    """Wrap an int (or int array) to signed 16 bits, two's complement."""
    return ((v + 0x8000) & 0xFFFF) - 0x8000


def interpolate(s0, s1, s2, s3, ph):
    """Interpolate one output sample from 4 consecutive samples s0 (oldest) .. s3 at phase ph (0..255).

    Same integer steps as the hardware: three taps, 16-bit wrap, fourth tap, clamp to 16 bits,
    low bit cleared. Samples are the stored 16-bit (doubled 15-bit) BRR output.
    """
    out = (GAUSS[255 - ph] * s0) >> 11
    out += (GAUSS[511 - ph] * s1) >> 11
    out += (GAUSS[256 + ph] * s2) >> 11
    out = _wrap16(out)
    out += (GAUSS[ph] * s3) >> 11
    out = max(-32768, min(32767, out))
    return out & ~1


def interpolate_np(s0, s1, s2, s3, ph):
    """Vectorized interpolate(): arrays of samples (any int type) and phases -> int32 array."""
    g = GAUSS_NP
    out = (g[255 - ph] * s0.astype(np.int32)) >> 11
    out += (g[511 - ph] * s1.astype(np.int32)) >> 11
    out += (g[256 + ph] * s2.astype(np.int32)) >> 11
    out = _wrap16(out)
    out += (g[ph] * s3.astype(np.int32)) >> 11
    np.clip(out, -32768, 32767, out=out)
    return out & ~1


def phase_sums():
    """Sum of the 4 taps used at each phase 0..255 (the hardware's are 2047..2049, ideally 2048)."""
    ph = np.arange(256)
    g = GAUSS_NP
    return g[255 - ph] + g[511 - ph] + g[256 + ph] + g[ph]


def main():
    """Check the table's known properties and print them."""
    sums = phase_sums()
    lead = next(i for i, v in enumerate(GAUSS) if v)
    mono = all(a <= b for a, b in zip(GAUSS, GAUSS[1:]))
    print(f'GAUSS: {len(GAUSS)} entries, {lead} leading zeros, last {GAUSS[-1]} (0x{GAUSS[-1]:X}), '
          f'monotonic {mono}, per-phase tap sums {sums.min()}..{sums.max()}')


if __name__ == '__main__':
    main()
