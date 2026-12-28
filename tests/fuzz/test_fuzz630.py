#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 630 5G Toolbox computational core.

24 documented names, all absent at lane start (builtin
5008): nrCarrierConfig, nrPDSCHConfig, nrPUSCHConfig,
nrSymbolModulate, nrSymbolDemodulate, nrCRCEncode,
nrCRCDecode, nrLayerMap, nrLayerDemap, nrPRBS,
nrResourceGrid, nrOFDMModulate, nrOFDMDemodulate,
nrOFDMInfo, nrPDSCHIndices, nrPDSCHDMRSIndices,
nrPUSCHIndices, nrPUSCHDMRSIndices, nrChannelEstimate,
nrTimingEstimate, nrEqualizeMMSE, nrTBS, nrDLSCHInfo,
nrULSCHInfo.  Contracts from official MathWorks pages and
TS 38.211/38.212/38.214.  Seeded fuzz (three seeds)
against independent references written separately here:
TS constellation tables, polynomial long division for
CRC, Gold-sequence recurrence, analytic OFDM/CP formulas,
set-construction RE indices, known-channel estimation,
analytic MMSE, TS TBS/SCH formulas.  Twelve undocumented
names rejected (nrNoiseEstimate among them: no such
documented function).  Deviations D1-D8 in fuzz630-fa.md,
pinned expectedFailure.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("nrCarrierConfig nrPDSCHConfig nrPUSCHConfig "
         "nrSymbolModulate nrSymbolDemodulate nrCRCEncode "
         "nrCRCDecode nrLayerMap nrLayerDemap nrPRBS "
         "nrResourceGrid nrOFDMModulate nrOFDMDemodulate "
         "nrOFDMInfo nrPDSCHIndices nrPDSCHDMRSIndices "
         "nrPUSCHIndices nrPUSCHDMRSIndices "
         "nrChannelEstimate nrTimingEstimate "
         "nrEqualizeMMSE nrTBS nrDLSCHInfo "
         "nrULSCHInfo").split()
REJECTED = ("nrNoiseEstimate nrSymbolMod nrCRC "
            "nrLayerMapping nrOFDM nrPDSCHIndex "
            "nrDMRSIndices nrChannelEst nrTimingEst "
            "nrEqualize nrTBSize nrDLSCHInformation").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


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
    """TS 38.211 5.1 tables, built by Gray PAM levels."""
    qm = {"BPSK": 1, "pi/2-BPSK": 1, "QPSK": 2, "16QAM": 4,
          "64QAM": 6, "256QAM": 8, "1024QAM": 10}[mod]
    if qm == 1:
        return np.array([1 + 1j, -1 - 1j]) / math.sqrt(2)
    k = qm // 2
    # PAM levels in Gray-code order of the axis bits:
    # level magnitude pattern from the spec tables
    levels = {}
    for code in range(2 ** k):
        bits = [(code >> (k - 1 - j)) & 1 for j in range(k)]
        sign = 1 - 2 * bits[0]
        mag = 2 ** k - 1
        for j in range(1, k):
            mag -= (1 - 2 * bits[j]) * 2 ** (k - j)
        # mag now in {1,3,...}; check via spec recursion
        val = 1 - 2 * bits[-1]
        for j in range(k - 2, -1, -1):
            val = (1 - 2 * bits[j]) * (2 ** (k - 1 - j) - val)
        levels[code] = val
    norm = math.sqrt(2 * (2 ** qm - 1) / 3)
    pts = np.empty(2 ** qm, dtype=complex)
    for code in range(2 ** qm):
        bits = [(code >> (qm - 1 - j)) & 1 for j in range(qm)]
        ci = sum(bits[2 * j] << (k - 1 - j) for j in range(k))
        cq = sum(bits[2 * j + 1] << (k - 1 - j)
                 for j in range(k))
        pts[code] = (levels[ci] + 1j * levels[cq]) / norm
    return pts


CRC_POLY = {
    "6": [1, 1, 0, 0, 0, 0, 1],
    "11": [1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    "16": [1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    "24A": [1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 0, 0,
            1, 1, 1, 1, 1, 0, 1, 1],
    "24B": [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
            0, 0, 0, 1, 1, 0, 0, 0, 1, 1],
    "24C": [1, 1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0,
            1, 0, 0, 0, 1, 0, 1, 1, 1],
}


def ref_crc_parity(bits, poly):
    """Polynomial long division, independent of LFSR."""
    L = len(poly) - 1
    work = list(bits) + [0] * L
    for i in range(len(bits)):
        if work[i]:
            for j in range(L + 1):
                work[i + j] ^= poly[j]
    return work[len(bits):]


def ref_prbs(cinit, count):
    x1 = [1] + [0] * 30
    x2 = [(cinit >> i) & 1 for i in range(31)]
    out = []
    # advance 1600 then emit
    for step in range(1600 + count):
        if step >= 1600:
            out.append(x1[0] ^ x2[0])
        x1 = x1[1:] + [x1[3] ^ x1[0]]
        x2 = x2[1:] + [x2[3] ^ x2[2] ^ x2[1] ^ x2[0]]
    return np.array(out, dtype=float)


TBS_TABLE = [
    24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 120,
    128, 136, 144, 152, 160, 168, 176, 184, 192, 208, 224,
    240, 256, 272, 288, 304, 320, 336, 352, 368, 384, 408,
    432, 456, 480, 504, 528, 552, 576, 608, 640, 672, 704,
    736, 768, 808, 848, 888, 928, 984, 1032, 1064, 1128,
    1160, 1192, 1224, 1256, 1288, 1320, 1352, 1416, 1480,
    1544, 1608, 1672, 1736, 1800, 1864, 1928, 2024, 2088,
    2152, 2216, 2280, 2408, 2472, 2536, 2600, 2664, 2728,
    2792, 2856, 2976, 3104, 3240, 3368, 3496, 3624, 3752,
    3824]


def ref_tbs(qm, layers, nprb, nre, tcr, xoh=0, scaling=1):
    n_re = min(156, nre - xoh) * nprb
    if n_re <= 0 or tcr <= 0:
        return 0
    n_info = n_re * tcr * qm * layers * scaling
    if n_info <= 3824:
        n = max(3, math.floor(math.log2(n_info)) - 6)
        np_ = max(24, (2 ** n) * math.floor(n_info / 2 ** n))
        return min(t for t in TBS_TABLE if t >= np_)
    n = math.floor(math.log2(n_info - 24)) - 5
    np_ = max(3840, (2 ** n) * round((n_info - 24) / 2 ** n))
    if tcr <= 0.25:
        c = math.ceil((np_ + 24) / 3816)
        return 8 * c * math.ceil((np_ + 24) / (8 * c)) - 24
    if np_ > 8424:
        c = math.ceil((np_ + 24) / 8424)
        return 8 * c * math.ceil((np_ + 24) / (8 * c)) - 24
    return 8 * math.ceil((np_ + 24) / 8) - 24


def ref_sch(A, R):
    crc, L = ("24A", 24) if A > 3824 else ("16", 16)
    bgn = 2 if (A <= 292 or (A <= 3824 and R <= 0.67)
                or R <= 0.25) else 1
    B = A + L
    kcb = 8448 if bgn == 1 else 3840
    if B <= kcb:
        C, Bp, lcb = 1, B, 0
    else:
        C = math.ceil(B / (kcb - 24))
        Bp, lcb = B + 24 * C, 24
    Kp = math.ceil(Bp / C)
    kb = 22 if bgn == 1 else (10 if B > 640 else
                              9 if B > 560 else
                              8 if B > 192 else 6)
    zall = sorted([2, 4, 8, 16, 32, 64, 128, 256]
                  + [3, 6, 12, 24, 48, 96, 192, 384]
                  + [5, 10, 20, 40, 80, 160, 320]
                  + [7, 14, 28, 56, 112, 224]
                  + [9, 18, 36, 72, 144, 288]
                  + [11, 22, 44, 88, 176, 352]
                  + [13, 26, 52, 104, 208]
                  + [15, 30, 60, 120, 240])
    Zc = min(z for z in zall if kb * z >= Kp)
    K = (22 if bgn == 1 else 10) * Zc
    N = (66 if bgn == 1 else 50) * Zc
    return [L, bgn, C, lcb, K - Kp, Zc, K, N]


class TestFuzz630(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        # nrCarrierConfig / nrPDSCHConfig / nrPUSCHConfig
        # defaults (documented: 52 RB, 15 kHz; QPSK, 1 layer,
        # 52 PRB, 14 symbols, DM-RS type 1 single symbol)
        e = env("c=nrCarrierConfig(); s=[c.NSizeGrid "
                "c.SubcarrierSpacing c.SymbolsPerSlot "
                "c.SlotsPerSubframe c.SlotsPerFrame];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [52, 15, 14, 1, 10])
        e = env("p=nrPDSCHConfig(); s=[p.NumLayers "
                "p.SymbolAllocation p.PRBSet(1) p.PRBSet(52) "
                "p.DMRS.DMRSConfigurationType "
                "p.DMRS.DMRSLength p.NumCodewords];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0, 14, 0, 51, 1, 1, 1])
        e = env("p=nrPUSCHConfig(); s=[p.NumLayers "
                "p.TransformPrecoding p.SymbolAllocation];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 0, 0, 14])
        # nrOFDMInfo documented example (25 RB, 15 kHz)
        e = env("i=nrOFDMInfo(nrCarrierConfig('NSizeGrid',"
                "25)); s=[i.Nfft i.SampleRate "
                "i.CyclicPrefixLengths i.SymbolLengths];")
        v = get(e).ravel()
        self.assertEqual(v[0], 512)
        self.assertEqual(v[1], 7680000)
        np.testing.assert_allclose(
            v[2:16], [40] + [36] * 6 + [40] + [36] * 6)
        np.testing.assert_allclose(
            v[16:30], [552] + [548] * 6 + [552] + [548] * 6)
        # nrOFDMModulate documented extended-CP example
        e = env("c=nrCarrierConfig('SubcarrierSpacing',60);"
                " g=nrResourceGrid(c);"
                " [w,i]=nrOFDMModulate(g,60,0,"
                "'CyclicPrefix','extended');"
                " s=[i.Nfft i.SampleRate "
                "i.CyclicPrefixLengths(1) i.SymbolLengths(1) "
                "i.SymbolsPerSlot i.SlotsPerSubframe "
                "i.SlotsPerFrame];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [1024, 61440000, 256, 1280, 12, 4, 40])
        # nrPDSCHIndices documented example verbatim
        e = env("carrier=nrCarrierConfig();"
                " carrier.NCellID=42; carrier.NSlot=10;"
                " pdsch=nrPDSCHConfig();"
                " pdsch.Modulation='16QAM'; pdsch.RNTI=1005;"
                " pdsch.NSizeBWP=25; pdsch.NStartBWP=10;"
                " pdsch.PRBSet=0:24;"
                " [ind,info]=nrPDSCHIndices(carrier,pdsch,"
                "'IndexStyle','subscript',"
                "'IndexOrientation','bwp');"
                " s=[size(ind) info.G info.Gd info.NREPerPRB "
                "info.DMRSSymbolSet ind(1,:) ind(2,:)];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [3900, 3, 15600, 3900, 156, 2, 1, 1, 1, 2, 1, 1])
        # nrDLSCHInfo / nrULSCHInfo documented example
        for fn in ("nrDLSCHInfo", "nrULSCHInfo"):
            e = env(f"i={fn}(8456,517/1024); s=[i.L i.BGN "
                    "i.C i.Lcb i.F i.Zc i.K i.N];")
            np.testing.assert_allclose(
                get(e).ravel(),
                [24, 1, 2, 24, 312, 208, 4576, 13728])
        # nrCRCDecode documented mask example
        e = env("b=nrCRCEncode(ones(100,1),'24C',12);"
                " [d,e1]=nrCRCDecode(b,'24C');"
                " [d2,e2]=nrCRCDecode(b,'24C',e1); s=[e1 e2];")
        np.testing.assert_allclose(get(e).ravel(), [12, 0])
        # nrLayerMap / nrLayerDemap documented examples
        e = env("s=size(nrLayerMap(ones(40,1),4));")
        np.testing.assert_allclose(get(e).ravel(), [10, 4])
        e = env("c=nrLayerDemap(nrLayerMap(ones(20,1),4));"
                " s=[length(c{1}) real(sum(c{1}))];")
        np.testing.assert_allclose(get(e).ravel(), [20, 20])
        # nrTBS external worked example (TS 38.214 recipe):
        # 20 PRB, NREPerPRB 132, 16QAM, 2 layers, R=658/1024
        e = env("s=nrTBS('16QAM',2,20,132,658/1024);")
        self.assertEqual(get(e).ravel()[0], 13576)
        # nrPRBS documented example length
        e = env("s=length(nrPRBS(9,1000));")
        self.assertEqual(get(e).ravel()[0], 1000)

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
                print("MISMATCH case", cases, "got", got[:4],
                      "want", want[:4], "tol", tol)

        mods = ["BPSK", "pi/2-BPSK", "QPSK", "16QAM",
                "64QAM", "256QAM", "1024QAM"]
        qm_of = {"BPSK": 1, "pi/2-BPSK": 1, "QPSK": 2,
                 "16QAM": 4, "64QAM": 6, "256QAM": 8,
                 "1024QAM": 10}
        for seed in (630630, 2718, 42):
            rng = np.random.default_rng(seed)
            # --- modulation / demodulation ---
            for mod in mods:
                qm = qm_of[mod]
                bits = rng.integers(0, 2, size=qm * 40)
                e = env(f"s=nrSymbolModulate("
                        f"{lit(bits.reshape(-1, 1))},'{mod}');")
                pts = ref_constellation(mod)
                codes = bits.reshape(-1, qm).dot(
                    2 ** np.arange(qm - 1, -1, -1))
                want = pts[codes]
                if mod == "pi/2-BPSK":
                    want = want * np.exp(
                        1j * math.pi / 2
                        * (np.arange(len(want)) % 2))
                check(cget(e), want, 1e-12)
                # hard demod roundtrip with small noise
                noisy = want + 0.01 * (
                    rng.standard_normal(len(want))
                    + 1j * rng.standard_normal(len(want)))
                e = env(f"s=nrSymbolDemodulate("
                        f"{clit(noisy.reshape(-1, 1))},'{mod}',"
                        f"0.01,'DecisionType','hard');")
                check(get(e), bits)
                # soft LLR vs brute-force exact
                nvar = 0.05
                y = want[:8] + math.sqrt(nvar / 2) * (
                    rng.standard_normal(8)
                    + 1j * rng.standard_normal(8))
                e = env(f"s=nrSymbolDemodulate("
                        f"{clit(y.reshape(-1, 1))},'{mod}',"
                        f"{nvar});")
                yy = y.copy()
                if mod == "pi/2-BPSK":
                    yy = yy * np.exp(-1j * math.pi / 2
                                     * (np.arange(8) % 2))
                d2 = np.abs(yy[:, None] - pts[None, :]) ** 2
                bitmat = np.array(
                    [[(c >> (qm - 1 - j)) & 1
                      for j in range(qm)]
                     for c in range(len(pts))])
                llr = np.empty((8, qm))
                for j in range(qm):
                    for bit in (0, 1):
                        sel = d2[:, bitmat[:, j] == bit] / nvar
                        m = sel.min(axis=1)
                        lse = -m + np.log(np.exp(
                            -(sel - m[:, None])).sum(axis=1))
                        llr[:, j] = lse if bit == 0 \
                            else llr[:, j] - lse
                check(get(e), llr, 1e-9)
            # --- CRC all polynomials, masks, columns ---
            for poly, pbits in CRC_POLY.items():
                L = len(pbits) - 1
                data = rng.integers(0, 2, size=(57, 3))
                mask = int(rng.integers(0, 2 ** L))
                e = env(f"s=nrCRCEncode({lit(data)},'{poly}',"
                        f"{mask});")
                want = np.vstack([
                    data,
                    np.array([ref_crc_parity(
                        list(data[:, c]), pbits)
                        for c in range(3)]).T
                    ^ np.array([(mask >> (L - 1 - i)) & 1
                                for i in range(L)]
                               ).reshape(-1, 1)])
                check(get(e), want)
                e = env(f"[b,er]=nrCRCDecode({lit(want)},"
                        f"'{poly}',{mask}); s=[b; er];")
                check(get(e), np.vstack([data,
                                         np.zeros((1, 3))]))
            # --- PRBS ---
            for cinit in (0, 1, 9, int(rng.integers(0, 2**31))):
                e = env(f"s=nrPRBS({cinit},300);")
                check(get(e), ref_prbs(cinit, 300))
            e = env("s=nrPRBS(9,[100 50]);")
            check(get(e), ref_prbs(9, 150)[100:])
            # --- layer map/demap ---
            for nl in range(1, 9):
                per = {1: [1], 2: [2], 3: [3], 4: [4],
                       5: [2, 3], 6: [3, 3], 7: [3, 4],
                       8: [4, 4]}[nl]
                m = int(rng.integers(2, 9))
                cws = [rng.standard_normal(m * lc)
                       + 1j * rng.standard_normal(m * lc)
                       for lc in per]
                if len(cws) == 1:
                    src = clit(cws[0].reshape(-1, 1))
                else:
                    src = "{" + ",".join(
                        clit(c.reshape(-1, 1)) for c in cws) \
                        + "}"
                e = env(f"s=nrLayerMap({src},{nl});")
                want = np.column_stack([
                    cw[j::lc] for cw, lc in zip(cws, per)
                    for j in range(lc)])
                check(cget(e), want, 1e-12)
                e = env(f"c=nrLayerDemap({clit(want)});"
                        + "".join(
                            f"s{i}=c{{{i + 1}}};" for i in
                            range(len(cws)))
                        + "s=[" + ";".join(
                            f"s{i}" for i in range(len(cws)))
                        + "];")
                check(cget(e), np.concatenate(cws), 1e-12)
            # --- OFDM info / modulate / demodulate ---
            for scs, nrb, cp in [(15, 25, "normal"),
                                 (30, 51, "normal"),
                                 (60, 24, "extended"),
                                 (120, 32, "normal")]:
                mu = int(round(math.log2(scs / 15)))
                nfft = 128
                while 12 * nrb / nfft > 0.85:
                    nfft *= 2
                sps = 12 if cp == "extended" else 14
                nsym = sps * 2 ** mu
                if cp == "extended":
                    cps = [nfft // 4] * nsym
                else:
                    cps = [nfft * 144 // 2048
                            + (nfft * 16 // 2048
                               if l in (0, 7 * 2 ** mu)
                               else 0) for l in range(nsym)]
                e = env(f"c=nrCarrierConfig("
                        f"'SubcarrierSpacing',{scs},"
                        f"'NSizeGrid',{nrb},"
                        f"'CyclicPrefix','{cp}');"
                        f" i=nrOFDMInfo(c);"
                        f" s=[i.Nfft i.SampleRate "
                        f"i.CyclicPrefixLengths];")
                check(get(e), [nfft, nfft * scs * 1000] + cps)
                K = 12 * nrb
                grid = (rng.standard_normal((K, sps))
                        + 1j * rng.standard_normal((K, sps)))
                e = env(f"c=nrCarrierConfig("
                        f"'SubcarrierSpacing',{scs},"
                        f"'NSizeGrid',{nrb},"
                        f"'CyclicPrefix','{cp}');"
                        f" g={clit(grid)};"
                        f" w=nrOFDMModulate(c,g);"
                        f" g2=nrOFDMDemodulate(c,w);"
                        f" s=[length(w); max(abs(g2(:)-g(:)))];")
                slot_cps = cps[:sps]
                check(get(e), [sum(slot_cps) + sps * nfft, 0],
                      1e-9)
                # CP is a copy of the symbol tail (with
                # Windowing=0; step 633 D4 default
                # windowing overlaps boundaries): first
                # symbol CP vs its last CP samples
                e = env(f"c=nrCarrierConfig("
                        f"'SubcarrierSpacing',{scs},"
                        f"'NSizeGrid',{nrb},"
                        f"'CyclicPrefix','{cp}');"
                        f" g={clit(grid)};"
                        f" w=nrOFDMModulate(c,g,"
                        f"'Windowing',0);"
                        f" cp={slot_cps[0]}; nf={nfft};"
                        f" s=max(abs(w(1:cp)-"
                        f"w(nf+1:nf+cp)));")
                check(get(e), [0], 1e-9)
            # --- PDSCH/PUSCH indices vs set construction ---
            for kind, cfgname in (("PDSCH", "nrPDSCHConfig"),
                                  ("PUSCH", "nrPUSCHConfig")):
                for trial in range(4):
                    nrb = int(rng.integers(4, 30))
                    prb = sorted(rng.choice(
                        nrb, size=int(rng.integers(1, nrb)),
                        replace=False).tolist())
                    sym_start = int(rng.integers(0, 3))
                    sym_len = int(rng.integers(4, 15
                                               - sym_start))
                    mapping = rng.choice(["A", "B"])
                    dtype = int(rng.integers(1, 3))
                    dlen = int(rng.integers(1, 3))
                    ngroups = 2 if dtype == 1 else 3
                    cdm_wo = int(rng.integers(1, ngroups + 1))
                    nl = int(rng.integers(1, 5))
                    mod = rng.choice(["QPSK", "16QAM",
                                      "64QAM"])
                    src = (
                        f"c=nrCarrierConfig('NSizeGrid',{nrb});"
                        f" p={cfgname}();"
                        f" p.PRBSet={lit(np.array(prb))};"
                        f" p.SymbolAllocation=[{sym_start} "
                        f"{sym_len}];"
                        f" p.MappingType='{mapping}';"
                        f" p.NumLayers={nl};"
                        f" p.Modulation='{mod}';"
                        f" p.DMRS.DMRSConfigurationType={dtype};"
                        f" p.DMRS.DMRSLength={dlen};"
                        f" p.DMRS.NumCDMGroupsWithoutData="
                        f"{cdm_wo};"
                        f" [ind,f]=nr{kind}Indices(c,p);"
                        f" dind=nr{kind}DMRSIndices(c,p);"
                        f" s=[f.G; f.Gd; f.NREPerPRB; "
                        f"length(ind); length(dind)];"
                        f" t=sort(ind(:,1)); u=sort(dind(:,1));")
                    e = env(src)
                    first = 2 if mapping == "A" else sym_start
                    dmrs_syms = [first + i for i in range(dlen)
                                 if sym_start <= first + i
                                 < sym_start + sym_len]
                    groups = ([[0, 2, 4, 6, 8, 10],
                               [1, 3, 5, 7, 9, 11]]
                              if dtype == 1 else
                              [[0, 1, 6, 7], [2, 3, 8, 9],
                               [4, 5, 10, 11]])
                    excluded = set()
                    for g in groups[:cdm_wo]:
                        excluded.update(g)
                    K = 12 * nrb
                    want_ind = sorted(
                        12 * r + k + sym * K + 1
                        for sym in range(sym_start,
                                         sym_start + sym_len)
                        for r in prb for k in range(12)
                        if not (sym in dmrs_syms
                                and k in excluded))
                    if dtype == 1:
                        ks = [2 * i for i in range(6)]
                    else:
                        ks = [0, 1, 6, 7]
                    want_dind = sorted(
                        12 * r + k + sym * K + 1
                        for sym in dmrs_syms for r in prb
                        for k in ks)
                    qm = qm_of[mod]
                    gd = len(want_ind)
                    check(get(e), [gd * qm * nl, gd,
                                   gd // len(prb), gd,
                                   len(want_dind)])
                    check(get(e, "t"), want_ind)
                    check(get(e, "u"), want_dind)
            # --- channel estimate: known linear channel ---
            K, L = 48, 14
            kk, ll = np.meshgrid(np.arange(K), np.arange(L),
                                 indexing="ij")
            # complex-linear channel: linear interpolation
            # of LS estimates is exact
            h_true = (0.8 + 0.004 * kk - 0.01 * ll) \
                + 1j * (0.1 + 0.002 * kk + 0.005 * ll)
            ref = np.zeros((K, L), dtype=complex)
            ref[::4, ::7] = np.exp(
                1j * rng.uniform(0, 2 * math.pi,
                                 ref[::4, ::7].shape))
            ref[0, :] = np.where(ref[0, :] == 0, 1, ref[0, :])
            ref[-1, :] = np.where(ref[-1, :] == 0, 1,
                                  ref[-1, :])
            ref[:, 0] = np.where(ref[:, 0] == 0, 1, ref[:, 0])
            ref[:, -1] = np.where(ref[:, -1] == 0, 1,
                                  ref[:, -1])
            rx = h_true * ref
            # data REs carry unknown symbols; estimator must
            # use only ref REs
            rx = np.where(ref != 0, rx,
                          rng.standard_normal((K, L))
                          + 1j * rng.standard_normal((K, L)))
            e = env(f"[h,nv]=nrChannelEstimate({clit(rx)},"
                    f"{clit(ref)}); s=h; t=nv;")
            check(cget(e), h_true, 1e-10)
            check(get(e, "t"), [0], 1e-10)
            # flat channel: exact
            h_flat = 0.6 - 0.3j
            rx2 = np.where(ref != 0, h_flat * ref, 0)
            e = env(f"[h,nv]=nrChannelEstimate({clit(rx2)},"
                    f"{clit(ref)}); s=h;")
            check(cget(e), np.full((K, L), h_flat), 1e-12)
            # --- timing estimate: known delay ---
            nrb = 25
            K = 12 * nrb
            grid = np.zeros((K, 14), dtype=complex)
            grid[::6, 2] = np.exp(1j * rng.uniform(
                0, 2 * math.pi, len(grid[::6, 2])))
            delay = int(rng.integers(0, 200))
            e = env(f"c=nrCarrierConfig('NSizeGrid',{nrb});"
                    f" g={clit(grid)};"
                    f" w=nrOFDMModulate(c,g);"
                    f" wr=[zeros({delay},1); w; zeros(50,1)];"
                    f" s=nrTimingEstimate(c,wr,g);")
            check(get(e), [delay])
            # --- MMSE equalization vs analytic solve ---
            nre, R, P = 30, 3, 2
            rx = (rng.standard_normal((nre, R))
                  + 1j * rng.standard_normal((nre, R)))
            hest = (rng.standard_normal((nre, R, P))
                    + 1j * rng.standard_normal((nre, R, P)))
            nvar = 0.07
            # pass hest plane by plane via 3-D literal build
            src = (f"rx={clit(rx)};"
                   f" h=cat(3,{clit(hest[:, :, 0])},"
                   f"{clit(hest[:, :, 1])});"
                   f" [eq,csi]=nrEqualizeMMSE(rx,h,{nvar});"
                   f" s=eq; t=csi;")
            e = env(src)
            want = np.empty((nre, P), dtype=complex)
            for i in range(nre):
                Hm = hest[i]
                want[i] = np.linalg.solve(
                    Hm.conj().T @ Hm + nvar * np.eye(P),
                    Hm.conj().T @ rx[i])
            check(cget(e), want, 1e-10)
            check(get(e, "t") > 0, np.ones((nre, P)))
            # --- TBS / SCH info ---
            for trial in range(12):
                mod = rng.choice(["pi/2-BPSK", "QPSK",
                                  "16QAM", "64QAM", "256QAM"])
                nl = int(rng.integers(1, 9))
                nprb = int(rng.integers(0, 200))
                nre = int(rng.integers(0, 170))
                tcr = float(rng.uniform(0.05, 0.95))
                xoh = int(rng.choice([0, 6, 12, 18]))
                per = {1: [1], 2: [2], 3: [3], 4: [4],
                       5: [2, 3], 6: [3, 3], 7: [3, 4],
                       8: [4, 4]}[nl]
                e = env(f"s=nrTBS('{mod}',{nl},{nprb},{nre},"
                        f"{tcr!r},{xoh});")
                want = [ref_tbs(qm_of[mod], lc, nprb, nre,
                                tcr, xoh) for lc in per]
                check(get(e), want)
            for trial in range(12):
                A = int(rng.integers(24, 200000))
                R = float(rng.uniform(0.05, 0.95))
                fn = rng.choice(["nrDLSCHInfo",
                                 "nrULSCHInfo"])
                e = env(f"i={fn}({A},{R!r}); s=[i.L i.BGN "
                        "i.C i.Lcb i.F i.Zc i.K i.N];")
                check(get(e), ref_sch(A, R))
        print(f"fuzz630 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    def test_d1_dmrs_additional_position(self):
        e = env("p=nrPDSCHConfig();"
                " p.DMRS.DMRSAdditionalPosition=1;"
                " [ind,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=f.DMRSSymbolSet;")
        np.testing.assert_allclose(get(e).ravel(), [2, 11])

    def test_d2_vrb_interleaving(self):
        e = env("p=nrPDSCHConfig();"
                " p.VRBToPRBInterleaving=1;"
                " [ind,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=[f.G ind(1) ind(25)];")
        # bundle 0 maps to bundle 0 (first index stays 1);
        # VRB bundle 1 maps to PRB bundle 13, so index 25
        # is subcarrier 26*12+1 = 313 (step 633 D2)
        self.assertEqual(get(e).ravel()[0], 52 * 156 * 2)
        self.assertEqual(get(e).ravel()[1], 1)
        self.assertEqual(get(e).ravel()[2], 313)

    def test_d3_reserved_re(self):
        e = env("p=nrPDSCHConfig(); p.ReservedRE=0;"
                " [ind,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=f.Gd;")
        self.assertEqual(get(e).ravel()[0], 52 * 156 - 1)

    def test_d4_windowing(self):
        # documented: SCS 60 extended, default grid
        e = env("c=nrCarrierConfig('SubcarrierSpacing',60);"
                " g=nrResourceGrid(c);"
                " [w,i]=nrOFDMModulate(g,60,0,"
                "'CyclicPrefix','extended'); s=i.Windowing;")
        self.assertEqual(get(e).ravel()[0], 36)

    def test_d5_channel_estimate_cdm_lengths(self):
        e = env("g=ones(12,14);"
                " [h,nv]=nrChannelEstimate(g,g,"
                "'CDMLengths',[2 1]); s=real(h(1,1));")
        self.assertAlmostEqual(get(e).ravel()[0], 1.0)

    def test_d6_timing_estimate_options(self):
        e = env("c=nrCarrierConfig('NSizeGrid',25);"
                " g=nrResourceGrid(c); g(1,1)=1;"
                " w=nrOFDMModulate(c,g);"
                " s=nrTimingEstimate(c,w,g,"
                "'SampleRate',7680000);")
        self.assertEqual(get(e).ravel()[0], 0)

    def test_d7_ptrs(self):
        e = env("p=nrPDSCHConfig(); p.EnablePTRS=1;"
                " [ind,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=length(f.PTRSSymbolSet);")
        self.assertGreater(get(e).ravel()[0], 0)

    def test_d8_tbs_config_syntax(self):
        e = env("s=nrTBS(nrPDSCHConfig(),0.48);")
        want = ref_tbs(2, 1, 52, 156, 0.48)
        self.assertEqual(get(e).ravel()[0], want)


if __name__ == "__main__":
    unittest.main()
