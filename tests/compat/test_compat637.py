#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 637 compatibility (WLAN D1-D8).

Witnesses: documented MathWorks config defaults
(VHT GroupID 63 / PartialAID 275 / APEPLength 1024,
HT RecommendSmoothing 1, EHT-MU GuardInterval 3.2 /
EHTLTFType 4), IEEE 802.11 tone plans (VHT160
-250..250 with documented pilots, HE/EHT RU plans),
L-STF/L-LTF lengths at CBW40 (320, documented) and
wider, exact BPSK LLR arithmetic, BCC terminated-tail
and sliding-traceback roundtrips, windowed-OFDM exact
demodulation, synthetic known CFO/delay at CBW40/80,
HE SU field durations, L-SIG duration-length formula,
HT-SIG layout with independent CRC-8 recomputation.
Remaining subcases pinned expectedFailure: EHT-SU
object shape, MathWorks positional DataIndices,
per-antenna CSD, WindowLength beyond CP, EHT field
indices.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def cget(e, key="s"):
    return np.asarray(e[key], dtype=complex)


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def clit(x):
    x = np.atleast_2d(np.asarray(x, dtype=complex))
    return "[" + ";".join(
        " ".join(f"({v.real!r}{v.imag:+.17g}i)"
                 for v in row) for row in x) + "]"


class TestCompat637(unittest.TestCase):
    # ---------- D1 ----------
    def test_d1_config_properties(self):
        e = env("c=wlanHTConfig('NumExtensionStreams',2,"
                "'AggregatedMPDU',1,"
                "'RecommendSmoothing',0,"
                "'SpatialMapping','Custom');"
                " s=[c.NumExtensionStreams "
                "c.AggregatedMPDU c.RecommendSmoothing "
                "double(strcmp(c.SpatialMapping,"
                "'Custom')) isempty(c.SpatialMappingMatrix)"
                " isempty(c.CyclicShifts)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 1, 0, 1, 1, 1])
        # documented VHT defaults
        e = env("c=wlanVHTConfig(); s=[c.NumUsers "
                "c.APEPLength c.GroupID c.PartialAID "
                "c.PSDULength];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1024, 63, 275, 1024])
        e = env("c=wlanVHTConfig('APEPLength',500);"
                " s=[c.APEPLength c.PSDULength];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [500, 500])
        e = env("c=wlanHESUConfig('ExtendedRange',1,"
                "'Upper106ToneRU',1);"
                " s=[c.ExtendedRange c.Upper106ToneRU];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])
        # EHT defaults aligned to wlanEHTMUConfig
        e = env("c=wlanEHTSUConfig();"
                " s=[c.GuardInterval c.EHTLTFType];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [3.2, 4])
        e = env("c=wlanNonHTConfig();"
                " s=double(strcmp(c.Modulation,'OFDM'));")
        self.assertEqual(get(e).ravel()[0], 1)
        with self.assertRaises(Exception):
            env("c=wlanHTConfig('NumExtensionStreams',4);"
                " s=1;")
        with self.assertRaises(Exception):
            env("c=wlanHTConfig('SpatialMapping','Bogus');"
                " s=1;")

    # ---------- D2 ----------
    def test_d2_tone_plans(self):
        cases = [
            # cfg, fft, tones, data, pilots, first, last
            ("wlanVHTConfig('ChannelBandwidth','CBW80')",
             256, 242, 234, 8, -122, 122),
            ("wlanVHTConfig('ChannelBandwidth','CBW160')",
             512, 484, 468, 16, -250, 250),
            ("wlanHESUConfig()", 256, 242, 234, 8,
             -122, 122),
            ("wlanHESUConfig('ChannelBandwidth','CBW40')",
             512, 484, 468, 16, -244, 244),
            ("wlanHESUConfig('ChannelBandwidth','CBW80')",
             1024, 996, 980, 16, -500, 500),
            ("wlanHESUConfig('ChannelBandwidth',"
             "'CBW160')", 2048, 1992, 1960, 32,
             -1012, 1012),
            ("wlanEHTSUConfig('ChannelBandwidth',"
             "'CBW80')", 1024, 996, 980, 16, -500, 500),
        ]
        for cfg, fft, tones, data, pilots, lo, hi in cases:
            e = env(f"i=wlanOFDMInfo({cfg});"
                    " s=[i.FFTLength i.NumTones "
                    "length(i.DataIndices) "
                    "length(i.PilotIndices) "
                    "i.OccupiedToneIndices(1) "
                    "i.OccupiedToneIndices(end) "
                    "i.ActiveFrequencyIndices(1) "
                    "i.ActiveFFTIndices(1) "
                    "i.SampleRate];")
            np.testing.assert_allclose(
                get(e).ravel(),
                [fft, tones, data, pilots, lo, hi, lo,
                 lo % fft + 1,
                 # sample rate = channel bandwidth;
                 # HE/EHT FFT is 4x the legacy size
                 fft * 312500 / (4 if "HESU" in cfg
                                 or "EHTSU" in cfg
                                 else 1)],
                err_msg=cfg)
        # documented VHT160 pilots
        e = env("i=wlanOFDMInfo(wlanVHTConfig("
                "'ChannelBandwidth','CBW160'));"
                " s=i.PilotIndices';")
        np.testing.assert_allclose(
            get(e).ravel(),
            [-231, -203, -167, -139, -117, -89, -53,
             -25, 25, 53, 89, 117, 139, 167, 203, 231])
        # HE40 / HE80 pilots
        e = env("i=wlanOFDMInfo(wlanHESUConfig("
                "'ChannelBandwidth','CBW40'));"
                " s=i.PilotIndices';")
        np.testing.assert_allclose(
            get(e).ravel(),
            [-238, -212, -170, -144, -104, -78, -36,
             -10, 10, 36, 78, 104, 144, 170, 212, 238])
        e = env("i=wlanOFDMInfo(wlanHESUConfig("
                "'ChannelBandwidth','CBW80'));"
                " s=[i.PilotIndices' i.CPLength];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [-468, -400, -334, -266, -220, -152, -86,
             -18, 18, 86, 152, 220, 266, 334, 400, 468,
             64])

    # ---------- D3 ----------
    def test_d3_legacy_preamble_wide(self):
        for cbw, n in ((20, 160), (40, 320), (80, 640),
                       (160, 1280)):
            kind = "wlanHTConfig" if cbw <= 40 \
                else "wlanVHTConfig"
            e = env(f"c={kind}('ChannelBandwidth',"
                    f"'CBW{cbw}');"
                    " s=[length(wlanLSTF(c)) "
                    "length(wlanLLTF(c))];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [n, n])
        # CBW40 structure: STF period 32, LTF two
        # identical symbols after 64-sample GI
        e = env("c=wlanHTConfig('ChannelBandwidth',"
                "'CBW40'); s=[wlanLSTF(c); wlanLLTF(c)];")
        wave = cget(e).ravel()
        stf, ltf = wave[:320], wave[320:]
        np.testing.assert_allclose(stf[32:], stf[:-32],
                                   atol=1e-12)
        np.testing.assert_allclose(ltf[64:192],
                                   ltf[192:320],
                                   atol=1e-12)
        np.testing.assert_allclose(ltf[:64], ltf[256:320],
                                   atol=1e-12)
        # spectrum: legacy tones duplicated around the
        # two 20 MHz subchannel centers (-32, +32)
        spec = np.fft.fft(ltf[64:192]) / math.sqrt(128)
        tones = np.arange(-64, 64)
        nz = set(tones[np.abs(spec[tones % 128]) > 1e-9])
        want = {c + k for c in (-32, 32)
                for k in range(-26, 27) if k}
        self.assertEqual(nz, want)
        # oversampling: length scales, original samples
        # preserved on the stride
        e = env("c=wlanNonHTConfig();"
                " a=wlanLLTF(c);"
                " b=wlanLLTF(c,'OversamplingFactor',2);"
                " s=[length(b) max(abs(b(1:2:end)-a))];")
        got = get(e).ravel()
        self.assertEqual(got[0], 320)
        self.assertLess(got[1], 1e-12)

    # ---------- D4 ----------
    def test_d4_normalization_factor(self):
        # BPSK y=1, noiseVar=1: exact LLR=-4
        e = env("s=[wlanSymbolDemodulate(1,'BPSK',1) "
                "wlanSymbolDemodulate(1,'BPSK',1,"
                "'NormalizationFactor',2) "
                "wlanSymbolDemodulate(1,'BPSK',1,"
                "'NormalizationFactor',0.5)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-4, -2, -8])
        # hard decision unaffected
        e = env("s=wlanSymbolDemodulate(1,'BPSK',1,"
                "'DecisionType','hard',"
                "'NormalizationFactor',2);")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ---------- D5 ----------
    def test_d5_bcc_contract(self):
        rng = np.random.default_rng(637)
        # numeric rate, hard decode, multi-column
        bits = rng.integers(0, 2, (40, 2)).astype(float)
        e = env(f"s=wlanBCCEncode({lit(bits)},3/4);")
        coded = get(e)
        self.assertEqual(coded.shape, (54, 2))
        e = env(f"s=wlanBCCDecode({lit(coded)},'3/4',"
                "'hard',30);")
        np.testing.assert_allclose(get(e), bits)
        # decType/tDepth in either order, soft
        soft = (1 - 2 * coded) * 3
        e = env(f"s=wlanBCCDecode({lit(soft)},3/4,30,"
                "'soft');")
        np.testing.assert_allclose(get(e), bits)
        # terminated: six zero tail bits appended before
        # encoding decode back to zeros, forced end state
        data = rng.integers(0, 2, 50).astype(float)
        framed = np.concatenate([data, np.zeros(6)])
        e = env("b=wlanBCCEncode("
                f"{lit(framed.reshape(-1, 1))},'1/2');"
                " s=wlanBCCDecode(1-2*b,'1/2',30,"
                "'TerminationMethod','Terminated');")
        np.testing.assert_allclose(get(e).ravel(), framed)
        # sliding traceback depth actually used: depth 10
        # on a long noisy stream still recovers the data
        data = rng.integers(0, 2, 400).astype(float)
        e = env(f"b=wlanBCCEncode({lit(data.reshape(-1, 1))},"
                "'1/2'); s=b;")
        coded = get(e).ravel()
        soft = (1 - 2 * coded) * 3 \
            + 0.3 * rng.standard_normal(len(coded))
        e = env(f"s=wlanBCCDecode({lit(soft.reshape(-1, 1))},"
                "'1/2',10);")
        np.testing.assert_allclose(get(e).ravel(), data)

    # ---------- D6 ----------
    def test_d6_windowing_multiantenna(self):
        rng = np.random.default_rng(6376)
        grid = rng.standard_normal((52, 3)) \
            + 1j * rng.standard_normal((52, 3))
        e = env("c=wlanNonHTConfig();"
                f"w=wlanOFDMModulate({clit(grid)},c,"
                "'WindowLength',8);"
                " g=wlanOFDMDemodulate(w,c,"
                "'WindowLength',8); s=[length(w); g(:)];")
        got = cget(e).ravel()
        self.assertEqual(got[0], 240)
        np.testing.assert_allclose(
            got[1:], grid.ravel(order="F"), atol=1e-12)
        # raised-cosine fade-in at the packet head
        e = env("c=wlanNonHTConfig();"
                f"g={clit(grid)};"
                " a=wlanOFDMModulate(g,c);"
                " b=wlanOFDMModulate(g,c,"
                "'WindowLength',16);"
                " s=[abs(a(1)) abs(b(1))];")
        rect, win = get(e).ravel()
        self.assertLess(win, 0.01 * rect)
        # multi-antenna 3-D grid -> Ns-by-Nt wave -> grid
        e = env("c=wlanNonHTConfig();"
                " g=zeros(52,2,2); g(:,:,1)=ones(52,2);"
                " g(:,:,2)=2*ones(52,2);"
                " w=wlanOFDMModulate(g,c,"
                "'WindowLength',8);"
                " h=wlanOFDMDemodulate(w,c,"
                "'WindowLength',8);"
                " s=[size(w) size(h) real(h(1,1,1)) "
                "real(h(1,1,2))];")
        np.testing.assert_allclose(
            get(e).ravel(), [160, 2, 52, 2, 2, 1, 2])

    # ---------- D7 ----------
    def test_d7_receivers_wide(self):
        for cbw, kind in ((40, "wlanHTConfig"),
                          (80, "wlanVHTConfig")):
            scale = cbw // 20
            e = env(f"c={kind}('ChannelBandwidth',"
                    f"'CBW{cbw}');"
                    " s=[wlanLSTF(c); wlanLLTF(c)];")
            pre = cget(e).ravel()
            delay = 37 * scale
            rx = np.concatenate(
                [np.zeros(delay, dtype=complex), pre])
            e = env(f"c={kind}('ChannelBandwidth',"
                    f"'CBW{cbw}');"
                    " s=[wlanSymbolTimingEstimate("
                    f"{clit(rx.reshape(-1, 1))},c) "
                    "wlanPacketDetect("
                    f"{clit(rx.reshape(-1, 1))},"
                    f"'CBW{cbw}')];")
            got = get(e).ravel()
            self.assertAlmostEqual(got[0], delay,
                                   delta=0.5)
            self.assertLessEqual(abs(got[1] - delay - 1),
                                 16 * scale)
            cfo = 12345.0
            n = np.arange(len(pre))
            rx_cfo = pre * np.exp(
                2j * np.pi * cfo * n / (cbw * 1e6))
            e = env("s=[wlanCoarseCFOEstimate("
                    f"{clit(rx_cfo.reshape(-1, 1))},"
                    f"'CBW{cbw}') "
                    "wlanFineCFOEstimate("
                    f"{clit(rx_cfo.reshape(-1, 1))},"
                    f"'CBW{cbw}',0)];")
            np.testing.assert_allclose(
                get(e).ravel(), [cfo, cfo], atol=1.0)
        # channel estimate at CBW40: identity channel
        # gives 1 on legacy tones, 0 elsewhere
        e = env("c=wlanHTConfig('ChannelBandwidth',"
                "'CBW40'); h=wlanLTFChannelEstimate("
                "wlanLLTF(c),c);"
                " s=[length(h) max(abs(h)) "
                "sum(abs(h)>0.5)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [114, 1, 104],
                                   atol=1e-9)

    # ---------- D8 ----------
    def test_d8_field_indices_and_sig(self):
        # HE SU default: 2x HE-LTF + 0.8 GI = 7.2 us,
        # 71 data symbols of 13.6 us (8208 LDPC bits /
        # 117 N_DBPS)
        e = env("f=wlanFieldIndices(wlanHESUConfig());"
                " s=[f.LSTF f.LLTF f.LSIG f.RLSIG "
                "f.HESIGA f.HESTF f.HELTF f.HEData];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [1, 160, 161, 320, 321, 400, 401, 480,
             481, 640, 641, 720, 721, 864, 865, 20176])
        e = env("s=wlanFieldIndices(wlanHESUConfig(),"
                "'HE-SIG-A');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [481, 640])
        # oversampling scales indices
        e = env("f=wlanFieldIndices(wlanNonHTConfig(),"
                "'OversamplingFactor',2); s=f.LSIG;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [641, 800])
        # LDPC data field no longer errors (HT)
        e = env("c=wlanHTConfig('ChannelCoding','LDPC');"
                " f=wlanFieldIndices(c); s=f.HTData;")
        # bits 16+8192, N_DBPS 26 -> 316 symbols of 80
        np.testing.assert_allclose(get(e).ravel(),
                                   [721, 721 + 316 * 80 - 1])
        # L-SIG for HT: duration 1300 us ->
        # length ceil(1280/4)*3-3 = 957, rate 6 Mb/s
        e = env("s=wlanLSIG(wlanHTConfig())';")
        bits = get(e).ravel().astype(int)
        self.assertEqual(len(bits), 24)
        np.testing.assert_array_equal(bits[:5],
                                      [1, 1, 0, 1, 0])
        length = sum(int(b) << j
                     for j, b in enumerate(bits[5:17]))
        self.assertEqual(length, 957)
        self.assertEqual(sum(bits[:18]) % 2, 0)
        # HT-SIG smoothing/aggregation/extension from
        # properties; CRC-8 recomputed independently
        e = env("c=wlanHTConfig('MCS',7,"
                "'ChannelBandwidth','CBW40',"
                "'PSDULength',500,'AggregatedMPDU',1,"
                "'RecommendSmoothing',0,"
                "'NumExtensionStreams',2,"
                "'SpatialMapping','Custom');"
                " s=wlanHTSIG(c)';")
        bits = get(e).ravel().astype(int)
        self.assertEqual(len(bits), 48)
        self.assertEqual(bits[24], 0)   # smoothing
        self.assertEqual(bits[27], 1)   # aggregation
        self.assertEqual(bits[32] + 2 * bits[33], 2)
        reg = 0xFF
        for b in bits[:34]:
            fb = ((reg >> 7) & 1) ^ int(b)
            reg = ((reg << 1) & 0xFF) \
                ^ (0x07 if fb else 0)
        crc = reg ^ 0xFF
        want = [(crc >> (7 - j)) & 1 for j in range(8)]
        np.testing.assert_array_equal(bits[34:42], want)
        np.testing.assert_array_equal(bits[42:], [0] * 6)

    # ---------- remaining pins ----------
    @unittest.expectedFailure
    def test_pin_d1_ehtsu_object_shape(self):
        # MathWorks has wlanEHTMUConfig with User cell,
        # not wlanEHTSUConfig
        e = env("c=wlanEHTSUConfig();"
                " s=c.User{1}.APEPLength;")
        self.assertEqual(get(e).ravel()[0], 1024)

    @unittest.expectedFailure
    def test_pin_d2_dataindices_positional(self):
        # MathWorks DataIndices are positions 1..NumTones
        e = env("i=wlanOFDMInfo(wlanVHTConfig("
                "'ChannelBandwidth','CBW160'));"
                " s=i.DataIndices(1);")
        self.assertEqual(get(e).ravel()[0], 1)

    @unittest.expectedFailure
    def test_pin_d3_antenna_csd(self):
        e = env("c=wlanHTConfig('ChannelBandwidth',"
                "'CBW40','NumTransmitAntennas',2);"
                " w=wlanLSTF(c);"
                " s=max(abs(w(:,1)-w(:,2)));")
        self.assertGreater(get(e).ravel()[0], 0)

    @unittest.expectedFailure
    def test_pin_d6_window_beyond_cp(self):
        e = env("c=wlanNonHTConfig();"
                " s=length(wlanOFDMModulate(ones(52,1),c,"
                "'WindowLength',32));")
        self.assertEqual(get(e).ravel()[0], 80)

    @unittest.expectedFailure
    def test_pin_d8_eht_field_indices(self):
        e = env("f=wlanFieldIndices(wlanEHTSUConfig());"
                " s=f.LSTF;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 160])


if __name__ == "__main__":
    unittest.main()
