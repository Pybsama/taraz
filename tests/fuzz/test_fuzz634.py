#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 634 WLAN Toolbox computational core.

24 documented names, all absent at lane start (builtin
5032): wlanNonHTConfig, wlanHTConfig, wlanVHTConfig,
wlanHESUConfig, wlanEHTSUConfig, wlanSymbolModulate,
wlanSymbolDemodulate, wlanBCCEncode, wlanBCCDecode,
wlanScramble, wlanOFDMInfo, wlanOFDMModulate,
wlanOFDMDemodulate, wlanFieldIndices, wlanSampleRate,
wlanLSTF, wlanLLTF, wlanLSIG, wlanHTSIG,
wlanPacketDetect, wlanSymbolTimingEstimate,
wlanCoarseCFOEstimate, wlanFineCFOEstimate,
wlanLTFChannelEstimate.  Contracts from official
MathWorks pages and IEEE 802.11.  Seeded fuzz (three
seeds) against independent references written separately
here: Gray-order constellation construction, integer
shift-register BCC with matrix puncturing, scrambler
period/balance/linearity properties, analytic OFDM and
field-duration formulas, L-SIG/HT-SIG layout decoding,
synthetic known delay/CFO/channel receiver witnesses.
Twelve undocumented or uncertain names rejected (wlanSIG
among them).  Deviations D1-D8 in fuzz634-fa.md; all
eight pins removed in step 637 (ext_compat637.py).
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("wlanNonHTConfig wlanHTConfig wlanVHTConfig "
         "wlanHESUConfig wlanEHTSUConfig "
         "wlanSymbolModulate wlanSymbolDemodulate "
         "wlanBCCEncode wlanBCCDecode wlanScramble "
         "wlanOFDMInfo wlanOFDMModulate "
         "wlanOFDMDemodulate wlanFieldIndices "
         "wlanSampleRate wlanLSTF wlanLLTF wlanLSIG "
         "wlanHTSIG wlanPacketDetect "
         "wlanSymbolTimingEstimate wlanCoarseCFOEstimate "
         "wlanFineCFOEstimate "
         "wlanLTFChannelEstimate").split()
REJECTED = ("wlanSIG wlanNoiseEst wlanSymbolMod wlanBCC "
            "wlanOFDM wlanFieldIndex wlanSampleRates "
            "wlanLTF wlanHTDataGen wlanConfig wlanMCSInfo "
            "wlanToneIndices").split()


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
    """802.11 mapping built by ascending Gray-order levels.

    Axis patterns in ascending level order are
    00,01,11,10 (k=2) and 000,001,011,010,110,111,101,100
    (k=3): sign bit first, remaining bits Gray-counted
    from the outermost level inward.  First half of the
    input bits drives I, second half Q."""
    qm = {"BPSK": 1, "QPSK": 2, "16QAM": 4, "64QAM": 6,
          "256QAM": 8, "1024QAM": 10, "4096QAM": 12}[mod]
    if qm == 1:
        return np.array([-1.0, 1.0], dtype=complex)
    k = qm // 2
    axis = {}
    for i in range(2 ** k):
        level = -(2 ** k - 1) + 2 * i
        if i < 2 ** (k - 1):
            sign, rank = 0, i
        else:
            sign, rank = 1, 2 ** k - 1 - i
        gray = rank ^ (rank >> 1)
        code = (sign << (k - 1)) | gray
        axis[code] = level
    norm = math.sqrt(2 * (2 ** qm - 1) / 3)
    pts = np.empty(2 ** qm, dtype=complex)
    for code in range(2 ** qm):
        ci = code >> k
        cq = code & (2 ** k - 1)
        pts[code] = (axis[ci] + 1j * axis[cq]) / norm
    return pts


# Puncturing matrices (rows A/B, columns time) per 802.11
PUNCT_MATRIX = {
    "1/2": [[1], [1]],
    "2/3": [[1, 1], [1, 0]],
    "3/4": [[1, 0, 1], [1, 1, 0]],
    "5/6": [[1, 0, 1, 0, 1], [1, 1, 0, 1, 0]],
}


def ref_bcc_encode(bits, rate):
    """Integer shift register, generators 133/171 octal."""
    state = 0  # previous 6 input bits, newest in bit 5
    pairs = []
    for b in bits:
        reg = (int(b) << 6) | state
        a = bin(reg & 0o133).count("1") % 2
        bb = bin(reg & 0o171).count("1") % 2
        pairs.append((a, bb))
        state = ((int(b) << 5) | (state >> 1)) & 0x3F
    mat = PUNCT_MATRIX[rate]
    period = len(mat[0])
    out = []
    for i, (a, bb) in enumerate(pairs):
        if mat[0][i % period]:
            out.append(a)
        if mat[1][i % period]:
            out.append(bb)
    return np.array(out, dtype=float)


MCS_NDBPS_NONHT = [24, 48, 72, 96, 144, 192, 216, 240]


class TestFuzz634(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        # Config defaults (documented)
        e = env("c=wlanNonHTConfig(); s=[c.MCS "
                "c.PSDULength c.NumTransmitAntennas "
                "double(strcmp(c.ChannelBandwidth,'CBW20'))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1024, 1, 1])
        e = env("c=wlanHTConfig(); s=[c.MCS c.PSDULength "
                "c.NumSpaceTimeStreams "
                "double(strcmp(c.ChannelCoding,'BCC')) "
                "double(strcmp(c.GuardInterval,'Long'))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1024, 1, 1, 1])
        e = env("c=wlanVHTConfig(); s=[c.MCS c.PSDULength "
                "double(strcmp(c.ChannelBandwidth,'CBW80')) "
                "wlanSampleRate(c)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1024, 1, 80e6])
        e = env("c=wlanHESUConfig(); s=[c.MCS c.APEPLength "
                "c.GuardInterval "
                "double(strcmp(c.ChannelCoding,'LDPC')) "
                "wlanSampleRate(c)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1024, 0.8, 1, 20e6])
        e = env("c=wlanEHTSUConfig(); s=[c.MCS "
                "c.APEPLength wlanSampleRate(c)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1024, 20e6])
        # OFDM info: NonHT 64/52, HT40 128/114,
        # VHT80 and HE20 256/242
        for cfg, fft, tones, data, pilots in (
                ("wlanNonHTConfig()", 64, 52, 48, 4),
                ("wlanHTConfig('ChannelBandwidth','CBW40')",
                 128, 114, 108, 6),
                ("wlanVHTConfig()", 256, 242, 234, 8),
                ("wlanHESUConfig()", 256, 242, 234, 8),
                ("wlanHESUConfig('ChannelBandwidth',"
                 "'CBW160')", 2048, 1992, 1960, 32)):
            e = env(f"i=wlanOFDMInfo({cfg}); "
                    "s=[i.FFTLength i.NumTones "
                    "length(i.DataIndices) "
                    "length(i.PilotIndices)];")
            np.testing.assert_allclose(
                get(e).ravel(), [fft, tones, data, pilots])
        e = env("i=wlanOFDMInfo(wlanNonHTConfig()); "
                "s=i.PilotIndices';")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-21, -7, 7, 21])
        # Field indices, NonHT default: 343 data symbols
        # (8214 bits / 24 N_DBPS) of 80 samples
        e = env("f=wlanFieldIndices(wlanNonHTConfig()); "
                "s=[f.LSTF f.LLTF f.LSIG f.NonHTData];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [1, 160, 161, 320, 321, 400, 401, 27840])
        # HT default: 316 data symbols (8214/26)
        e = env("f=wlanFieldIndices(wlanHTConfig()); "
                "s=[f.HTSIG f.HTSTF f.HTLTF f.HTData];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [401, 560, 561, 640, 641, 720, 721, 26000])
        # VHT default CBW80: preamble 3200, 71 data
        # symbols (8214/117) of 320 samples
        e = env("f=wlanFieldIndices(wlanVHTConfig()); "
                "s=[f.LSTF f.VHTSIGB f.VHTData];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 640, 2881, 3200,
                             3201, 25920])
        e = env("s=wlanFieldIndices(wlanNonHTConfig(),"
                "'L-SIG');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [321, 400])
        # L-SIG layout: MCS0 rate 1101, length 1024 LSB
        # first, even parity, six tail zeros
        e = env("s=wlanLSIG(wlanNonHTConfig())';")
        bits = get(e).ravel().astype(int)
        self.assertEqual(len(bits), 24)
        np.testing.assert_array_equal(bits[:5],
                                      [1, 1, 0, 1, 0])
        length = sum(int(b) << j
                     for j, b in enumerate(bits[5:17]))
        self.assertEqual(length, 1024)
        self.assertEqual(sum(bits[:18]) % 2, 0)
        np.testing.assert_array_equal(bits[18:], [0] * 6)
        # HT-SIG layout: MCS, CBW, length, tail
        e = env("c=wlanHTConfig('MCS',7,"
                "'ChannelBandwidth','CBW40',"
                "'PSDULength',500); s=wlanHTSIG(c)';")
        bits = get(e).ravel().astype(int)
        self.assertEqual(len(bits), 48)
        self.assertEqual(
            sum(int(b) << j for j, b in enumerate(bits[:7])),
            7)
        self.assertEqual(bits[7], 1)
        self.assertEqual(
            sum(int(b) << j
                for j, b in enumerate(bits[8:24])), 500)
        np.testing.assert_array_equal(bits[42:], [0] * 6)
        # Preamble lengths
        e = env("c=wlanNonHTConfig(); "
                "s=[length(wlanLSTF(c)) "
                "length(wlanLLTF(c))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [160, 160])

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

        mods = ["BPSK", "QPSK", "16QAM", "64QAM", "256QAM",
                "1024QAM", "4096QAM"]
        qm_of = {"BPSK": 1, "QPSK": 2, "16QAM": 4,
                 "64QAM": 6, "256QAM": 8, "1024QAM": 10,
                 "4096QAM": 12}
        for seed in (634634, 2718, 42):
            rng = np.random.default_rng(seed)
            # --- symbol modulation / demodulation ---
            for mod in mods:
                qm = qm_of[mod]
                pts = ref_constellation(mod)
                # unit average power (BPSK exactly 1)
                check([np.mean(np.abs(pts) ** 2)], [1.0])
                codes = rng.integers(0, len(pts), 24)
                bits = np.array(
                    [[(c >> (qm - 1 - j)) & 1
                      for j in range(qm)] for c in codes],
                    dtype=float).ravel()
                e = env(f"s=wlanSymbolModulate({lit(bits.reshape(-1, 1))},"
                        f"'{mod}');")
                check(cget(e).ravel(), pts[codes])
                # hard roundtrip; noise scaled to the
                # constellation spacing (exact-LLR sign only
                # tracks the bit when noiseVar << spacing^2)
                levels = np.unique(np.round(pts.real, 12))
                spacing = np.min(np.diff(levels)) \
                    if len(levels) > 1 else 2.0
                noisy = pts[codes] + 0.05 * spacing * (
                    rng.standard_normal(len(codes))
                    + 1j * rng.standard_normal(len(codes)))
                e = env("s=wlanSymbolDemodulate("
                        f"{clit(noisy.reshape(-1, 1))},'{mod}',"
                        f"{(0.05 * spacing) ** 2!r},"
                        "'DecisionType','hard');")
                check(get(e).ravel(), bits)
                # soft LLR sign agrees with bits, noiseless
                e = env("s=wlanSymbolDemodulate("
                        f"{clit(pts[codes].reshape(-1, 1))},"
                        f"'{mod}',{(0.05 * spacing) ** 2!r});")
                llr = get(e).ravel()
                check(np.sign(llr), 1 - 2 * bits)
            # --- BCC encode vs integer-register reference,
            #     decode roundtrip with noisy soft input ---
            for rate in ("1/2", "2/3", "3/4", "5/6"):
                period = len(PUNCT_MATRIX[rate][0])
                n = period * int(rng.integers(8, 20))
                bits = rng.integers(0, 2, n).astype(float)
                e = env(f"s=wlanBCCEncode({lit(bits.reshape(-1, 1))},"
                        f"'{rate}');")
                coded = get(e).ravel()
                check(coded, ref_bcc_encode(bits, rate))
                soft = (1 - 2 * coded) * 3.0 \
                    + 0.3 * rng.standard_normal(len(coded))
                e = env(f"s=wlanBCCDecode({lit(soft.reshape(-1, 1))},"
                        f"'{rate}',30);")
                check(get(e).ravel(), bits)
            # --- scrambler properties: period 127, balance,
            #     roundtrip, linearity ---
            init = int(rng.integers(1, 128))
            e = env(f"s=wlanScramble(zeros(254,1),{init});")
            seq = get(e).ravel()
            check(seq[:127], seq[127:])
            check([np.sum(seq[:127])], [64])
            data = rng.integers(0, 2, 200).astype(float)
            e = env(f"s=wlanScramble(wlanScramble("
                    f"{lit(data.reshape(-1, 1))},{init}),{init});")
            check(get(e).ravel(), data)
            other = rng.integers(0, 2, 200).astype(float)
            e = env(
                f"a=wlanScramble({lit(data.reshape(-1, 1))},{init}); "
                f"b=wlanScramble({lit(other.reshape(-1, 1))},{init}); "
                f"c=wlanScramble(zeros(200,1),{init}); "
                "s=mod(a+b,2);")
            check(get(e).ravel(),
                  np.mod(data + other, 2))
            # --- OFDM modulate/demodulate roundtrip and
            #     waveform length (FFT+CP per symbol) ---
            for cfg, fft, tones, cp in (
                    ("wlanNonHTConfig()", 64, 52, 16),
                    ("wlanHTConfig('ChannelBandwidth',"
                     "'CBW40','GuardInterval','Short')",
                     128, 114, 16),
                    ("wlanVHTConfig()", 256, 242, 64),
                    ("wlanHESUConfig()", 256, 242, 16),
                    ("wlanHESUConfig('GuardInterval',3.2)",
                     256, 242, 64)):
                nsym = int(rng.integers(1, 5))
                grid = rng.standard_normal((tones, nsym)) \
                    + 1j * rng.standard_normal((tones, nsym))
                e = env(f"c={cfg}; w=wlanOFDMModulate("
                        f"{clit(grid)},c); "
                        "g=wlanOFDMDemodulate(w,c); "
                        "s=[length(w); g(:)];")
                got = cget(e).ravel()
                check(got[:1], [(fft + cp) * nsym])
                check(got[1:], grid.ravel(order="F"))
            # --- field indices vs analytic durations ---
            for mcs in range(8):
                psdu = int(rng.integers(0, 4096))
                nsym = math.ceil(
                    (16 + 8 * psdu + 6)
                    / MCS_NDBPS_NONHT[mcs])
                e = env(f"c=wlanNonHTConfig('MCS',{mcs},"
                        f"'PSDULength',{psdu}); "
                        "f=wlanFieldIndices(c); "
                        "s=[f.NonHTData wlanSampleRate(c)];")
                check(get(e).ravel(),
                      [401, 400 + 80 * nsym, 20e6])
            for cbw, sr in ((20, 20e6), (40, 40e6),
                            (80, 80e6), (160, 160e6)):
                e = env("c=wlanVHTConfig("
                        f"'ChannelBandwidth','CBW{cbw}'); "
                        "s=wlanSampleRate(c);")
                check(get(e).ravel(), [sr])
            # --- L-SIG decode for random MCS/length ---
            for _ in range(4):
                mcs = int(rng.integers(0, 8))
                psdu = int(rng.integers(0, 4096))
                e = env(f"c=wlanNonHTConfig('MCS',{mcs},"
                        f"'PSDULength',{psdu}); "
                        "s=wlanLSIG(c)';")
                bits = get(e).ravel().astype(int)
                length = sum(int(b) << j for j, b in
                             enumerate(bits[5:17]))
                check([length, sum(bits[:18]) % 2],
                      [psdu, 0])
            # --- preamble structure: L-STF period 16,
            #     L-LTF two identical symbols after GI ---
            e = env("c=wlanNonHTConfig(); "
                    "s=[wlanLSTF(c); wlanLLTF(c)];")
            wave = cget(e).ravel()
            stf, ltf = wave[:160], wave[160:]
            check(stf[16:], stf[:-16])
            check(ltf[32:96], ltf[96:160])
            check(ltf[:32], ltf[128:160])
            # --- receiver witnesses: known delay, CFO,
            #     per-tone channel ---
            delay = int(rng.integers(0, 200))
            cfo = float(rng.uniform(-20000, 20000))
            e = env("c=wlanNonHTConfig(); "
                    "s=[wlanLSTF(c); wlanLLTF(c)];")
            pre = cget(e).ravel()
            rx = np.concatenate(
                [np.zeros(delay, dtype=complex), pre])
            e = env("c=wlanNonHTConfig(); "
                    f"s=wlanSymbolTimingEstimate("
                    f"{clit(rx.reshape(-1, 1))},c);")
            check(get(e).ravel(), [delay], tol=0.5)
            e = env("c=wlanNonHTConfig(); "
                    f"s=wlanPacketDetect({clit(rx.reshape(-1, 1))},c);")
            got = get(e).ravel()[0]
            check([abs(got - (delay + 1)) <= 16], [1])
            n = np.arange(len(pre))
            rx_cfo = pre * np.exp(2j * np.pi * cfo * n
                                  / 20e6)
            e = env("c=wlanNonHTConfig(); "
                    "s=[wlanCoarseCFOEstimate("
                    f"{clit(rx_cfo.reshape(-1, 1))},c) "
                    "wlanFineCFOEstimate("
                    f"{clit(rx_cfo.reshape(-1, 1))},c)];")
            check(get(e).ravel(), [cfo, cfo], tol=1.0)
            # known channel on legacy tones, identity and
            # random per-tone gains through L-LTF spectrum
            tones = np.arange(-26, 27)
            gains = rng.standard_normal(53) \
                + 1j * rng.standard_normal(53)
            gains[26] = 0
            e = env("c=wlanNonHTConfig(); "
                    "s=wlanLLTF(c);")
            lltf = cget(e).ravel()
            spec = np.fft.fft(lltf[32:96]) / 8
            chan_spec = np.zeros(64, dtype=complex)
            chan_spec[tones % 64] = spec[tones % 64] * gains
            sym = 8 * np.fft.ifft(chan_spec)
            rx_ltf = np.concatenate([sym[-32:], sym, sym])
            e = env("c=wlanNonHTConfig(); "
                    "s=wlanLTFChannelEstimate("
                    f"{clit(rx_ltf.reshape(-1, 1))},c);")
            est = cget(e).ravel()
            # occupied order -26..-1,1..26
            want = np.concatenate([gains[:26], gains[27:]])
            check(est, want, tol=1e-8)
        print(f"fuzz634 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)


if __name__ == "__main__":
    unittest.main()
