#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 638 LTE Toolbox computational core.

24 documented names, all absent at lane start (builtin
5058): lteDLResourceGridSize, lteOFDMInfo,
lteOFDMModulate, lteOFDMDemodulate, lteSCFDMAInfo,
lteSCFDMAModulate, lteSCFDMADemodulate, ltePSS, lteSSS,
lteCellRS, lteCellRSIndices, ltePSSIndices,
lteSSSIndices, ltePRBS, lteSymbolModulate,
lteSymbolDemodulate, lteCRCEncode, lteCRCDecode,
lteConvolutionalEncode, lteConvolutionalDecode,
lteRateMatchConvolutional, lteRateRecoverConvolutional,
lteDLPrecode, lteTransmitDiversityDecode.  Contracts
from official MathWorks pages and TS 36.211/36.212.
Seeded fuzz (three seeds) against independent references
written separately here: explicit per-modulation nested
constellation formulas, integer polynomial-division CRC,
circular-convolution tail-biting encoder, matrix-form
sub-block interleaver, Zadoff-Chu and m-sequence
constructions, analytic OFDM/SC-FDMA roundtrips and
field durations, CRS position/sequence formulas, and
synthetic known-channel OSFBC witnesses.  Twelve
undocumented or uncertain names rejected
(lteTransmitDiversityPrecode among them; transmit
diversity precoding lives in lteDLPrecode).
Deviations D1-D8 in fuzz638-fa.md; step 641 closed
or corrected the pins below (see compat641-fa.md).
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("lteDLResourceGridSize lteOFDMInfo "
         "lteOFDMModulate lteOFDMDemodulate "
         "lteSCFDMAInfo lteSCFDMAModulate "
         "lteSCFDMADemodulate ltePSS lteSSS lteCellRS "
         "lteCellRSIndices ltePSSIndices lteSSSIndices "
         "ltePRBS lteSymbolModulate lteSymbolDemodulate "
         "lteCRCEncode lteCRCDecode "
         "lteConvolutionalEncode lteConvolutionalDecode "
         "lteRateMatchConvolutional "
         "lteRateRecoverConvolutional lteDLPrecode "
         "lteTransmitDiversityDecode").split()
REJECTED = ("lteTransmitDiversityPrecode lteScramble "
            "lteDescramble ltePrecode lteOFDM lteGoldSeq "
            "lteZadoffChuSeq lteMCSInfo lteCellRSInfo "
            "ltePSSSeq lteRateMatch lteConvEncode").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def clit(x):
    x = np.atleast_2d(np.asarray(x, dtype=complex))
    rows = []
    for row in x:
        rows.append(" ".join(
            f"({v.real!r}{v.imag:+.17g}i)" for v in row))
    return "[" + ";".join(rows) + "]"


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def cget(e, key="s"):
    return np.asarray(e[key], dtype=complex)


# ----- independent references -----
def ref_constellation(mod):
    """TS 36.211 7.1 explicit nested formulas."""
    qm = {"BPSK": 1, "QPSK": 2, "16QAM": 4, "64QAM": 6,
          "256QAM": 8, "1024QAM": 10}[mod]
    pts = []
    for code in range(2 ** qm):
        b = [(code >> (qm - 1 - j)) & 1
             for j in range(qm)]
        t = [1 - 2 * x for x in b]
        if mod == "BPSK":
            pts.append(t[0] * (1 + 1j) / math.sqrt(2))
        elif mod == "QPSK":
            pts.append((t[0] + 1j * t[1]) / math.sqrt(2))
        elif mod == "16QAM":
            pts.append((t[0] * (2 - t[2])
                        + 1j * t[1] * (2 - t[3]))
                       / math.sqrt(10))
        elif mod == "64QAM":
            pts.append((t[0] * (4 - t[2] * (2 - t[4]))
                        + 1j * t[1] * (4 - t[3]
                                       * (2 - t[5])))
                       / math.sqrt(42))
        elif mod == "256QAM":
            pts.append(
                (t[0] * (8 - t[2] * (4 - t[4]
                                     * (2 - t[6])))
                 + 1j * t[1] * (8 - t[3] * (4 - t[5]
                                            * (2 - t[7]))))
                / math.sqrt(170))
        else:
            pts.append(
                (t[0] * (16 - t[2] * (8 - t[4] * (4 - t[6]
                                                  * (2 - t[8]))))
                 + 1j * t[1] * (16 - t[3] * (8 - t[5]
                                              * (4 - t[7]
                                                 * (2 - t[9])))))
                / math.sqrt(682))
    return np.array(pts)


CRC_INT = {"24A": (24, 0x1864CFB), "24B": (24, 0x1800063),
           "16": (16, 0x11021), "8": (8, 0x19B)}


def ref_crc_parity(bits, poly):
    """Integer polynomial long division."""
    deg, g = CRC_INT[poly]
    reg = 0
    for b in list(bits) + [0] * deg:
        reg = (reg << 1) | int(b)
        if reg >> deg:
            reg ^= g
    return np.array([(reg >> (deg - 1 - i)) & 1
                     for i in range(deg)], dtype=float)


def ref_conv_encode(bits):
    """Circular convolution with each generator."""
    k = len(bits)
    out = []
    for g in (0o133, 0o171, 0o165):
        taps = np.array([(g >> (6 - j)) & 1
                         for j in range(7)], dtype=float)
        ext = np.concatenate([bits[-6:], bits, bits[:6]])
        conv = np.convolve(ext, taps) % 2
        # conv index: output for input i sits at i+6
        out.append(conv[6:6 + k])
    return np.concatenate(out)


PERM = [0, 16, 8, 24, 4, 20, 12, 28, 2, 18, 10, 26, 6,
        22, 14, 30, 1, 17, 9, 25, 5, 21, 13, 29, 3, 19,
        11, 27, 7, 23, 15, 31]


def ref_rate_buffer(d):
    """Buffer positions (stream, index) or -1 dummy,
    built with matrix reshape/permute operations."""
    r = math.ceil(d / 32)
    nd = r * 32 - d
    streams = []
    for s in range(3):
        vals = np.concatenate(
            [np.full(nd, -1),
             s * 100000 + np.arange(d)]).reshape(r, 32)
        streams.append(vals[:, PERM].ravel(order="F"))
    w = list(streams[0])
    for i in range(len(streams[1])):
        w.append(streams[1][i])
        w.append(streams[2][i])
    return w


def ref_prbs(cinit, count):
    x1 = [0] * (1600 + count + 31)
    x2 = [0] * (1600 + count + 31)
    x1[0] = 1
    for i in range(31):
        x2[i] = (cinit >> i) & 1
    for n in range(1600 + count):
        x1[n + 31] = x1[n + 3] ^ x1[n]
        x2[n + 31] = x2[n + 3] ^ x2[n + 2] ^ x2[n + 1] \
            ^ x2[n]
    return np.array([x1[1600 + i] ^ x2[1600 + i]
                     for i in range(count)], dtype=float)


class TestFuzz638(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        # lteOFDMInfo documented example: 50 RB normal CP
        e = env("i=lteOFDMInfo(struct('NDLRB',50,"
                "'CyclicPrefix','Normal')); "
                "s=[i.SamplingRate i.Nfft i.Windowing "
                "i.CyclicPrefixLengths i.NSCPRB];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [15360000, 1024, 6, 80, 72, 72, 72, 72, 72,
             72, 80, 72, 72, 72, 72, 72, 72, 12])
        # lteSCFDMAInfo documented example: 50 RB
        e = env("i=lteSCFDMAInfo(struct('NULRB',50)); "
                "s=[i.SamplingRate i.Nfft];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [15360000, 1024])
        # Resource grid size: 9 RB normal/extended
        e = env("s=[lteDLResourceGridSize(struct("
                "'NDLRB',9,'CyclicPrefix','Normal',"
                "'CellRefP',1)) "
                "lteDLResourceGridSize(struct('NDLRB',9,"
                "'CyclicPrefix','Extended',"
                "'CellRefP',2))];")
        np.testing.assert_allclose(
            get(e).ravel(), [108, 14, 1, 108, 12, 2])
        # ltePRBS documented examples
        e = env("s=ltePRBS(162,4).';")
        np.testing.assert_array_equal(get(e).ravel(),
                                      [1, 0, 1, 1])
        e = env("s=ltePRBS(162,4,'signed').';")
        np.testing.assert_array_equal(get(e).ravel(),
                                      [-1, 1, -1, -1])
        e = env("s=ltePRBS(0,5).';")
        np.testing.assert_array_equal(get(e).ravel(),
                                      [0, 0, 0, 0, 0])
        # CRC masked example: err = mask without mask,
        # 0 with it
        e = env("[b1,e1]=lteCRCDecode(lteCRCEncode"
                "(ones(100,1),'24A',8),'24A'); "
                "[b2,e2]=lteCRCDecode(lteCRCEncode"
                "(ones(100,1),'24A',8),'24A',8); "
                "s=[length(b1) e1 e2];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [100, 8, 0])
        # Symbol demodulate documented hard example
        e = env("s=lteSymbolDemodulate("
                "[0.7-0.7i;-0.7+0.7i],'QPSK','Hard').';")
        np.testing.assert_array_equal(get(e).ravel(),
                                      [0, 1, 1, 0])
        # PSS/SSS indices, 6 RB subframe 0: 62 REs,
        # PSS symbol 7 (rows 6..67), SSS symbol 6
        e = env("e=struct('NDLRB',6,'NCellID',1,"
                "'NSubframe',0,'DuplexMode','FDD'); "
                "p=ltePSSIndices(e); q=lteSSSIndices(e); "
                "s=[length(p) p(1) p(end) q(1) q(end)];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [62, 6 + 6 * 72, 67 + 6 * 72,
             6 + 5 * 72, 67 + 5 * 72])
        # PSS indices empty outside subframes 0/5
        e = env("e=struct('NDLRB',9,'NCellID',1,"
                "'NSubframe',1); "
                "s=length(ltePSSIndices(e));")
        np.testing.assert_allclose(get(e).ravel(), [0])
        # CellRS counts: 6 RB, port 0 -> 48, port 2 -> 24
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'CellRefP',4); "
                "s=[length(lteCellRS(e,0)) "
                "length(lteCellRS(e,2)) "
                "length(lteCellRSIndices(e))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [48, 24, 144])
        # OFDM waveform length: 6 RB one subframe
        e = env("e=struct('NDLRB',6,'CellRefP',2); "
                "[w,i]=lteOFDMModulate(e,ones(72,14,2)); "
                "s=[size(w) i.SamplingRate i.Nfft];")
        np.testing.assert_allclose(
            get(e).ravel(), [1920, 2, 1920000, 128])

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-8):
            nonlocal cases, elements, mismatches
            got = np.asarray(got, dtype=complex).ravel()
            want = np.asarray(want, dtype=complex).ravel()
            cases += 1
            elements += max(len(got), len(want))
            if len(got) != len(want) or not np.allclose(
                    got, want, atol=tol, rtol=1e-7):
                mismatches += 1
                print("MISMATCH case", cases, "got",
                      got[:4], "want", want[:4],
                      "tol", tol)

        mods = ["BPSK", "QPSK", "16QAM", "64QAM",
                "256QAM", "1024QAM"]
        qm_of = {"BPSK": 1, "QPSK": 2, "16QAM": 4,
                 "64QAM": 6, "256QAM": 8, "1024QAM": 10}
        for seed in (638638, 2718, 42):
            rng = np.random.default_rng(seed)
            # --- symbol modulation / demodulation ---
            for mod in mods:
                qm = qm_of[mod]
                pts = ref_constellation(mod)
                check([np.mean(np.abs(pts) ** 2)], [1.0])
                codes = rng.integers(0, len(pts), 24)
                bits = np.array(
                    [[(c >> (qm - 1 - j)) & 1
                      for j in range(qm)] for c in codes],
                    dtype=float).ravel()
                e = env("s=lteSymbolModulate("
                        f"{lit(bits.reshape(-1, 1))},"
                        f"'{mod}');")
                check(cget(e).ravel(), pts[codes])
                levels = np.unique(np.round(pts.real, 12))
                spacing = np.min(np.diff(levels)) \
                    if len(levels) > 1 else 2.0
                noisy = pts[codes] + 0.08 * spacing * (
                    rng.standard_normal(len(codes))
                    + 1j * rng.standard_normal(len(codes)))
                e = env("s=lteSymbolDemodulate("
                        f"{clit(noisy.reshape(-1, 1))},"
                        f"'{mod}','Hard');")
                check(get(e).ravel(), bits)
                e = env("s=lteSymbolDemodulate("
                        f"{clit(pts[codes].reshape(-1, 1))},"
                        f"'{mod}','Soft');")
                # soft sign: positive = bit 1
                check(np.sign(get(e).ravel()), 2 * bits - 1)
            # documented soft magnitudes BPSK / QPSK
            e = env("s=lteSymbolDemodulate("
                    "lteSymbolModulate([0;1],'BPSK'),"
                    "'BPSK','Soft').';")
            check(get(e).ravel(), [-1, 1])
            e = env("s=lteSymbolDemodulate("
                    "lteSymbolModulate([0;1],'QPSK'),"
                    "'QPSK','Soft').';")
            check(get(e).ravel(),
                  [-1 / math.sqrt(2), 1 / math.sqrt(2)])
            # --- CRC vs integer-division reference ---
            for poly in ("8", "16", "24A", "24B"):
                deg = CRC_INT[poly][0]
                for mask in (0, int(rng.integers(0, 256))):
                    bits = rng.integers(0, 2, 57) \
                        .astype(float)
                    e = env("s=lteCRCEncode("
                            f"{lit(bits.reshape(-1, 1))},"
                            f"'{poly}',{mask}).';")
                    par = ref_crc_parity(bits, poly)
                    maskbits = np.array(
                        [(mask >> (deg - 1 - i)) & 1
                         for i in range(deg)], dtype=float)
                    check(get(e).ravel(),
                          np.concatenate(
                              [bits, (par.astype(int)
                               ^ maskbits.astype(int))]))
                    # single-bit error -> nonzero err
                    bad = np.concatenate(
                        [bits, (par.astype(int)
                               ^ maskbits.astype(int))])
                    bad[3] = 1 - bad[3]
                    e = env("[b,er]=lteCRCDecode("
                            f"{lit(bad.reshape(-1, 1))},"
                            f"'{poly}',{mask}); "
                            "s=[b.' er];")
                    got = get(e).ravel()
                    check(got[:-1], bad[:-deg])
                    check([got[-1] != 0], [1])
            # filler bits preserved, treated as 0
            e = env("s=lteCRCEncode([-1;-1;1;0;1],'8').';")
            check(get(e).ravel(),
                  np.concatenate(
                      [[-1, -1, 1, 0, 1],
                       ref_crc_parity([0, 0, 1, 0, 1],
                                      "8")]))
            # --- convolutional code ---
            for k in (12, 40, 61):
                bits = rng.integers(0, 2, k).astype(float)
                e = env("s=lteConvolutionalEncode("
                        f"{lit(bits.reshape(-1, 1))}).';")
                coded = get(e).ravel()
                check(coded, ref_conv_encode(bits))
                soft = (2 * coded - 1) * 2.0 \
                    + 0.4 * rng.standard_normal(len(coded))
                e = env("s=lteConvolutionalDecode("
                        f"{lit(soft.reshape(-1, 1))}).';")
                check(get(e).ravel(), bits)
            # --- rate matching / recovery ---
            for d, outlen in ((10, 20), (32, 96), (45, 60),
                              (45, 200), (100, 137)):
                coded = rng.integers(0, 2, 3 * d) \
                    .astype(float)
                e = env("s=lteRateMatchConvolutional("
                        f"{lit(coded.reshape(-1, 1))},"
                        f"{outlen}).';")
                w = ref_rate_buffer(d)
                seq = []
                i = 0
                while len(seq) < outlen:
                    v = w[i % len(w)]
                    if v >= 0:
                        seq.append(
                            coded[(v // 100000) * d
                                  + v % 100000])
                    i += 1
                check(get(e).ravel(), seq)
                # recovery of soft values: repetitions sum,
                # punctured positions stay 0
                soft = rng.standard_normal(outlen)
                e = env("s=lteRateRecoverConvolutional("
                        f"{lit(soft.reshape(-1, 1))},"
                        f"{3 * d}).';")
                acc = np.zeros(3 * d)
                taken = 0
                i = 0
                while taken < outlen:
                    v = w[i % len(w)]
                    if v >= 0:
                        acc[(v // 100000) * d
                            + v % 100000] += soft[taken]
                        taken += 1
                    i += 1
                check(get(e).ravel(), acc, tol=1e-9)
            # --- PRBS vs recurrence, subsequence, signed ---
            for cinit in (0, 1, 162,
                          int(rng.integers(0, 2 ** 20))):
                e = env(f"s=ltePRBS({cinit},200).';")
                check(get(e).ravel(),
                      ref_prbs(cinit, 200))
                e = env(f"s=ltePRBS({cinit},[50 30]).';")
                check(get(e).ravel(),
                      ref_prbs(cinit, 80)[50:])
                e = env(f"[s,c]=ltePRBS({cinit},10,"
                        "'signed'); s=[s.' c];")
                check(get(e).ravel(),
                      np.concatenate(
                          [1 - 2 * ref_prbs(cinit, 10),
                           [cinit]]))
            # --- PSS / SSS ---
            for ncellid in (0, 1, 2, 167, 503,
                            int(rng.integers(0, 504))):
                u = (25, 29, 34)[ncellid % 3]
                n = np.arange(62)
                want = np.exp(
                    -1j * np.pi * u
                    * np.where(n <= 30, n * (n + 1),
                               (n + 1) * (n + 2)) / 63)
                e = env("s=ltePSS(struct('NCellID',"
                        f"{ncellid})).';")
                check(cget(e).ravel(), want)
                check(np.abs(cget(e).ravel()), np.ones(62))
                for sf in (0, 5):
                    e = env("s=lteSSS(struct('NCellID',"
                            f"{ncellid},'NSubframe',{sf}"
                            ")).';")
                    d = cget(e).ravel()
                    check(np.abs(d), np.ones(62))
                    check(d.imag, np.zeros(62))
            # SSS subframe 0 vs 5 share no identical
            # sequence for a generic cell (frame timing)
            e = env("a=lteSSS(struct('NCellID',10,"
                    "'NSubframe',0)); "
                    "b=lteSSS(struct('NCellID',10,"
                    "'NSubframe',5)); s=sum(a==b);")
            check([get(e).ravel()[0] < 62], [1])
            # --- Cell RS positions and symbols ---
            for nrb, ncellid, port in (
                    (6, 0, 0), (6, 10, 1), (15, 100, 2),
                    (25, 503, 3),
                    (int(rng.choice([6, 15, 25, 50])),
                     int(rng.integers(0, 504)),
                     int(rng.integers(0, 4)))):
                e = env("e=struct('NDLRB',"
                        f"{nrb},'NCellID',{ncellid},"
                        "'CellRefP',4,'NSubframe',3); "
                        f"s=lteCellRSIndices(e,{port},"
                        "'sub');")
                sub = get(e)
                # analytic positions
                vshift = ncellid % 6
                want_rows = []
                for slot in (0, 1):
                    ns = 6 + slot
                    if port == 0:
                        spots = [(0, 0), (4, 3)]
                    elif port == 1:
                        spots = [(0, 3), (4, 0)]
                    elif port == 2:
                        spots = [(1, 3 * (ns % 2))]
                    else:
                        spots = [(1, 3 + 3 * (ns % 2))]
                    for l, v in spots:
                        for m in range(2 * nrb):
                            want_rows.append(
                                [6 * m + (v + vshift) % 6 + 1,
                                 slot * 7 + l + 1])
                check(sub[:, :2].ravel(),
                      np.array(want_rows).ravel())
                # symbols from cinit formula + PRBS ref
                e = env("e=struct('NDLRB',"
                        f"{nrb},'NCellID',{ncellid},"
                        "'CellRefP',4,'NSubframe',3); "
                        f"s=lteCellRS(e,{port}).';")
                want_sym = []
                for slot in (0, 1):
                    ns = 6 + slot
                    if port == 0:
                        ls = [0, 4]
                    elif port == 1:
                        ls = [0, 4]
                    else:
                        ls = [1]
                    for l in ls:
                        cinit = (1024 * (7 * (ns + 1) + l + 1)
                                 * (2 * ncellid + 1)
                                 + 2 * ncellid + 1)
                        c = ref_prbs(cinit, 440)
                        for m in range(2 * nrb):
                            mm = m + 110 - nrb
                            want_sym.append(
                                ((1 - 2 * c[2 * mm])
                                 + 1j * (1 - 2 * c[2 * mm + 1]))
                                / math.sqrt(2))
                check(cget(e).ravel(), want_sym)
                check(np.abs(cget(e).ravel()),
                      np.ones(len(want_sym)))
            # --- OFDM / SC-FDMA info and roundtrips ---
            for nrb, nfft, sr, wind in (
                    (6, 128, 1920000, 4), (15, 256, 3840000, 6),
                    (25, 512, 7680000, 4),
                    (50, 1024, 15360000, 6),
                    (75, 2048, 30720000, 8),
                    (100, 2048, 30720000, 8)):
                e = env("i=lteOFDMInfo(struct('NDLRB',"
                        f"{nrb})); s=[i.Nfft i.SamplingRate "
                        "i.Windowing sum(i.CyclicPrefixLengths)"
                        "];")
                check(get(e).ravel(),
                      [nfft, sr, wind,
                       sum([160] + [144] * 6 + [160]
                           + [144] * 6) * nfft // 2048])
            for nrb, cp, per in ((6, "Normal", 14),
                                 (15, "Normal", 14),
                                 (6, "Extended", 12),
                                 (25, "Extended", 12)):
                grid = rng.standard_normal((12 * nrb, per)) \
                    + 1j * rng.standard_normal(
                        (12 * nrb, per))
                for wind in (0, None):
                    wtxt = f",'Windowing',{wind}" \
                        if wind is not None else ""
                    e = env("e=struct('NDLRB',"
                            f"{nrb},'CyclicPrefix','{cp}'"
                            f"{wtxt}); "
                            "[w,i]=lteOFDMModulate(e,"
                            f"{clit(grid)}); "
                            "g=lteOFDMDemodulate(e,w); "
                            "s=[length(w); g(:)];")
                    got = cget(e).ravel()
                    nfft = 1
                    while nfft < 12 * nrb / 0.85:
                        nfft *= 2
                    check(got[:1],
                          [per * nfft
                           + (sum([160] + [144] * 6 + [160]
                                  + [144] * 6)
                              if cp == "Normal"
                              else 512 * 12)
                           * nfft // 2048])
                    check(got[1:], grid.ravel(order="F"),
                          tol=1e-9)
                # SC-FDMA roundtrip (default windowing)
                e = env("u=struct('NULRB',"
                        f"{nrb},'CyclicPrefixUL','{cp}'); "
                        "[w,i]=lteSCFDMAModulate(u,"
                        f"{clit(grid)}); "
                        "g=lteSCFDMADemodulate(u,w); "
                        "s=[length(w); g(:)];")
                got = cget(e).ravel()
                check(got[1:], grid.ravel(order="F"),
                      tol=1e-9)
            # CP copy property, windowing off, 6 RB:
            # first symbol CP (10) equals its FFT tail
            grid = rng.standard_normal((72, 14)) \
                + 1j * rng.standard_normal((72, 14))
            e = env("e=struct('NDLRB',6,'Windowing',0); "
                    f"w=lteOFDMModulate(e,{clit(grid)}); "
                    "s=w.';")
            wave = cget(e).ravel()
            check(wave[:10], wave[128:138], tol=1e-12)
            # --- DL precoding ---
            layers = rng.standard_normal((9, 2)) \
                + 1j * rng.standard_normal((9, 2))
            e = env("s=lteDLPrecode("
                    f"{clit(layers)},2,'TxDiversity',0);")
            out = cget(e)
            want = np.empty((18, 2), dtype=complex)
            want[0::2, 0] = layers[:, 0]
            want[1::2, 0] = layers[:, 1]
            want[0::2, 1] = -np.conj(layers[:, 1])
            want[1::2, 1] = np.conj(layers[:, 0])
            check(out.ravel(order="F"),
                  (want / math.sqrt(2)).ravel(order="F"))
            # power preservation per pair
            check(np.sum(np.abs(out) ** 2, axis=1)
                  .reshape(-1, 2).sum(axis=1),
                  np.sum(np.abs(layers) ** 2, axis=1))
            for pmi, w1 in enumerate([1, -1, 1j, -1j]):
                x = rng.standard_normal((7, 1)) \
                    + 1j * rng.standard_normal((7, 1))
                e = env("s=lteDLPrecode("
                        f"{clit(x)},2,'SpatialMux',{pmi});")
                check(cget(e).ravel(order="F"),
                      np.hstack([x, w1 * x]).ravel(
                          order="F") / math.sqrt(2))
            e = env("s=lteDLPrecode("
                    f"{clit(layers[:, :1])},1,'Port0',0);")
            check(cget(e).ravel(), layers[:, 0])
            # --- OSFBC decode, known channel, 2 Rx ---
            npair = 12
            x = rng.standard_normal(2 * npair) \
                + 1j * rng.standard_normal(2 * npair)
            lay = x.reshape(npair, 2)
            y = np.empty((2 * npair, 2), dtype=complex)
            y[0::2, 0] = lay[:, 0]
            y[1::2, 0] = lay[:, 1]
            y[0::2, 1] = -np.conj(lay[:, 1])
            y[1::2, 1] = np.conj(lay[:, 0])
            y /= math.sqrt(2)
            h = rng.standard_normal((npair, 2, 2)) \
                + 1j * rng.standard_normal((npair, 2, 2))
            hfull = np.repeat(h, 2, axis=0)  # (M,NRx,P)
            rx = np.einsum("mp,mrp->mr", y, hfull)
            hlit = "cat(3," + ",".join(
                clit(hfull[:, :, p]) for p in range(2)) + ")"
            e = env("[o,c]=lteTransmitDiversityDecode("
                    f"{clit(rx)},{hlit}); s=o.';")
            check(cget(e).ravel(), x, tol=1e-9)
            e = env("[o,c]=lteTransmitDiversityDecode("
                    f"{clit(rx)},{hlit}); s=c.';")
            check(get(e).ravel(),
                  np.repeat(
                      np.sum(np.abs(h) ** 2,
                              axis=(1, 2)) / 2, 2))
        print(f"fuzz638 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    def test_d1_mbsfn_subcarrier_spacing(self):
        # Extended CP, 7.5 kHz: 10 MHz -> Nfft 2048,
        # CP lengths 512 x6 (documented table)
        e = env("i=lteOFDMInfo(struct('NDLRB',50,"
                "'CyclicPrefix','Extended',"
                "'SubcarrierSpacing',7.5)); "
                "s=[i.Nfft i.CyclicPrefixLengths];")
        np.testing.assert_allclose(
            get(e).ravel(), [2048] + [512] * 6)

    def test_d2_tdd_sync_indices(self):
        # TDD PSS in third symbol of subframe 1
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'NSubframe',1,'DuplexMode','TDD'); "
                "s=length(ltePSSIndices(e));")
        self.assertEqual(get(e).ravel()[0], 62)

    def test_d3_custom_nfft(self):
        # 15 MHz custom FFT 1536 -> 23.04 MHz sampling
        e = env("i=lteOFDMInfo(struct('NDLRB',75),1536); "
                "s=i.SamplingRate;")
        self.assertEqual(get(e).ravel()[0], 23040000)

    def test_d4_soft_demod_scaling(self):
        # documented 16QAM soft magnitudes at the
        # outer point: sign bits 3/sqrt(10), magnitude
        # bits 1/sqrt(10) (pin index corrected, step 641)
        e = env("s=lteSymbolDemodulate("
                "(3+3i)/sqrt(10),'16QAM','Soft');")
        self.assertAlmostEqual(abs(get(e).ravel()[0]),
                               3 / math.sqrt(10), places=9)
        self.assertAlmostEqual(abs(get(e).ravel()[2]),
                               1 / math.sqrt(10), places=9)

    def test_d5_short_convolutional_input(self):
        e = env("s=length(lteConvolutionalEncode"
                "([1;0;1;1]));")
        self.assertEqual(get(e).ravel()[0], 12)

    def test_d6_spatialmux_four_antennas(self):
        # documented lteDLPrecode example value
        e = env("o=lteDLPrecode(eye(3),4,'SpatialMux',1);"
                " s=real(o(1,1));")
        self.assertAlmostEqual(get(e).ravel()[0],
                               0.2887, places=3)

    def test_d7_sub_index_antenna_column(self):
        # antenna column is port + base; default 1based
        # port 2 -> 3 (pin corrected, step 641)
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'CellRefP',4); "
                "i=lteCellRSIndices(e,2,'sub'); s=i(1,3);")
        self.assertEqual(get(e).ravel()[0], 3)

    def test_d8_pss_indices_default_port0(self):
        # default indices are port 0 oriented
        # (pin corrected, step 641)
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'CellRefP',2,'NSubframe',0); "
                "s=length(ltePSSIndices(e));")
        self.assertEqual(get(e).ravel()[0], 62)


if __name__ == "__main__":
    unittest.main()
