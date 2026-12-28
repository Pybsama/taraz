#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 633 compatibility (5G NR D1-D8).

Witnesses: TS 38.211 DM-RS additional-position tables,
VRB bundle mapping arithmetic, documented MathWorks
examples (PT-RS symbol set and first PT-RS subscript,
Windowing 36/116/18/112, NREPerPRB 156 with PT-RS),
TS 38.214 TBS reference.  Remaining subcases pinned
expectedFailure: arbitrary SampleRate Nfft choice,
CarrierFrequency, SNR-resolved AveragingWindow, and

"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat633(unittest.TestCase):
    # ---------- D1 ----------
    def test_d1_additional_positions(self):
        cases = [
            # (cfg, mapping, alloc, length, pos, want)
            ("nrPDSCHConfig", "A", "[0 14]", 1, 1, [2, 11]),
            ("nrPDSCHConfig", "A", "[0 14]", 1, 2,
             [2, 7, 11]),
            ("nrPDSCHConfig", "A", "[0 14]", 1, 3,
             [2, 5, 8, 11]),
            ("nrPDSCHConfig", "A", "[0 10]", 1, 2, [2, 6, 9]),
            ("nrPDSCHConfig", "A", "[0 8]", 1, 3, [2, 7]),
            ("nrPDSCHConfig", "A", "[0 7]", 1, 3, [2]),
            ("nrPDSCHConfig", "B", "[2 6]", 1, 1, [2, 6]),
            ("nrPUSCHConfig", "B", "[0 14]", 1, 1, [0, 10]),
            ("nrPUSCHConfig", "B", "[0 14]", 1, 2,
             [0, 5, 10]),
            ("nrPUSCHConfig", "B", "[0 11]", 1, 3,
             [0, 3, 6, 9]),
            ("nrPUSCHConfig", "B", "[1 9]", 1, 2, [1, 4, 7]),
            ("nrPDSCHConfig", "A", "[0 14]", 2, 1,
             [2, 3, 10, 11]),
            ("nrPUSCHConfig", "B", "[0 12]", 2, 1,
             [0, 1, 9, 10]),
        ]
        for cfg, mapping, alloc, dlen, pos, want in cases:
            idx = "nrPDSCHIndices" if "PDSCH" in cfg \
                else "nrPUSCHIndices"
            e = env(f"p={cfg}(); p.MappingType='{mapping}';"
                    f" p.SymbolAllocation={alloc};"
                    f" p.DMRS.DMRSLength={dlen};"
                    f" p.DMRS.DMRSAdditionalPosition={pos};"
                    f" [i,f]={idx}(nrCarrierConfig(),p);"
                    f" s=f.DMRSSymbolSet;")
            np.testing.assert_allclose(get(e).ravel(), want,
                                       err_msg=str(cases))
        # Gd drops by one DM-RS symbol worth of REs
        e = env("p=nrPDSCHConfig();"
                " p.DMRS.DMRSAdditionalPosition=1;"
                " [i,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=[f.Gd f.NREPerPRB length(i)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [52 * 144, 144, 52 * 144])
        # DM-RS indices include the additional symbol
        e = env("p=nrPDSCHConfig();"
                " p.DMRS.DMRSAdditionalPosition=1;"
                " i=nrPDSCHDMRSIndices(nrCarrierConfig(),p);"
                " s=length(i);")
        self.assertEqual(get(e).ravel()[0], 52 * 6 * 2)

    # ---------- D2 ----------
    def test_d2_vrb_interleaving(self):
        e = env("p=nrPDSCHConfig(); p.VRBToPRBInterleaving=1;"
                " [i,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=[f.G f.Gd i(1) i(25) f.PRBSet(1:8)];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [52 * 156 * 2, 52 * 156, 1, 313,
             0, 1, 26, 27, 2, 3, 28, 29])
        # bundle size 4: 13 bundles, C=6, bundle1 -> 6
        e = env("p=nrPDSCHConfig(); p.VRBToPRBInterleaving=1;"
                " p.VRBBundleSize=4;"
                " [i,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=f.PRBSet(1:8);")
        np.testing.assert_allclose(
            get(e).ravel(), [0, 1, 2, 3, 24, 25, 26, 27])
        # BWP starting at CRB 1: first bundle has size 1
        e = env("p=nrPDSCHConfig(); p.VRBToPRBInterleaving=1;"
                " p.NStartBWP=1;"
                " [i,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=f.PRBSet(1:4);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 25, 26, 1])

    # ---------- D3 ----------
    def test_d3_reserved_re(self):
        e = env("p=nrPDSCHConfig(); p.ReservedRE=[0 1 624];"
                " [i,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " d=nrPDSCHDMRSIndices(nrCarrierConfig(),p);"
                " s=[f.Gd length(d)];")
        # 624 = subcarrier 0 of symbol 1 (K=624): all three
        # are data REs; DM-RS indices unchanged
        np.testing.assert_allclose(get(e).ravel(),
                                   [52 * 156 - 3, 52 * 6])
        # reserved RE inside a DM-RS CDM group without data
        # removes nothing (documented: ReservedRE does not
        # reserve DM-RS symbol REs)
        e = env("p=nrPDSCHConfig();"
                " p.ReservedRE=2*624;"
                " [i,f]=nrPDSCHIndices(nrCarrierConfig(),p);"
                " s=f.Gd;")
        self.assertEqual(get(e).ravel()[0], 52 * 156)

    # ---------- D4 ----------
    def test_d4_windowing(self):
        # documented MathWorks points
        e = env("c=nrCarrierConfig('SubcarrierSpacing',60);"
                " c.CyclicPrefix='extended';"
                " i=nrOFDMInfo(c); s=[i.Nfft i.Windowing];")
        np.testing.assert_allclose(get(e).ravel(), [1024, 36])
        e = env("i=nrOFDMInfo(150,60,'CyclicPrefix',"
                "'extended'); s=[i.Nfft i.Windowing];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [4096, 116])
        e = env("i=nrOFDMInfo(nrCarrierConfig("
                "'NSizeGrid',25)); s=i.Windowing;")
        self.assertEqual(get(e).ravel()[0], 18)
        # explicit windowing roundtrip, length preserved
        e = env("c=nrCarrierConfig('NSizeGrid',25);"
                " g=repmat([1+2i;0.5-1i],150,14);"
                " [w,i]=nrOFDMModulate(c,g);"
                " h=nrOFDMDemodulate(c,w);"
                " s=[size(w,1) i.Windowing"
                " max(abs(h(:)-g(:)))];")
        v = get(e).ravel()
        self.assertEqual(v[0], 14 * 512 + 512)
        self.assertEqual(v[1], 18)
        self.assertLess(v[2], 1e-9)
        # Windowing=0 keeps the CP-copy property
        e = env("c=nrCarrierConfig('NSizeGrid',25);"
                " g=repmat([1+2i;0.5-1i],150,14);"
                " w=nrOFDMModulate(c,g,'Windowing',0);"
                " s=max(abs(w(1:40)-w(513:552)));")
        self.assertLess(get(e).ravel()[0], 1e-9)

    @unittest.expectedFailure
    def test_d4_arbitrary_sample_rate_pin(self):
        # documented: 106 RB, SampleRate 1e8 ->
        # Nfft 3200, Windowing 112 (gcd-maximising Nfft
        # choice and resampling not implemented)
        e = env("c=nrCarrierConfig('NSizeGrid',106);"
                " i=nrOFDMInfo(c,'SampleRate',1e8);"
                " s=[i.Nfft i.Windowing];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [3200, 112])

    # ---------- D5 ----------
    def test_d5_channel_estimate_options(self):
        e = env("g=ones(12,14);"
                " [h,nv]=nrChannelEstimate(g,g,"
                "'CDMLengths',[2 1]); s=real(h(1,1));")
        self.assertAlmostEqual(get(e).ravel()[0], 1.0)
        # averaging window smooths LS estimates: ref every
        # subcarrier, rx ramp 1..12, window [3 1] at k=2
        # averages 1,2,3 -> 2
        e = env("rx=repmat((1:12)',1,14); g=ones(12,14);"
                " [h,nv,f]=nrChannelEstimate(rx,g,"
                "'AveragingWindow',[3 1]);"
                " s=[real(h(2,1)) f.AveragingWindow];")
        np.testing.assert_allclose(get(e).ravel(), [2, 3, 1])
        # interpolation off: zeros away from references
        e = env("rx=ones(12,14); g=zeros(12,14); g(1,1)=1;"
                " h=nrChannelEstimate(rx,g,"
                "'Interpolation','off');"
                " s=[real(h(1,1)) real(h(2,2))];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0])
        # PRG bundle size: nVar and info per PRG
        e = env("c=nrCarrierConfig('NSizeGrid',8);"
                " rx=ones(96,14); g=ones(96,14);"
                " [h,nv,f]=nrChannelEstimate(c,rx,g,"
                "'PRGBundleSize',2);"
                " s=[size(nv,1) size(f.AveragingWindow,1)];")
        np.testing.assert_allclose(get(e).ravel(), [4, 4])

    @unittest.expectedFailure
    def test_d5_snr_averaging_window_pin(self):
        # documented: 0 in AveragingWindow is resolved
        # from estimated SNR; here it stays 0
        e = env("g=ones(12,14);"
                " [h,nv,f]=nrChannelEstimate(g,g,"
                "'AveragingWindow',[0 5]);"
                " s=f.AveragingWindow(1);")
        self.assertGreater(get(e).ravel()[0], 0)

    # ---------- D6 ----------
    def test_d6_timing_estimate_options(self):
        e = env("c=nrCarrierConfig('NSizeGrid',25);"
                " g=nrResourceGrid(c); g(1,1)=1;"
                " w=nrOFDMModulate(c,g);"
                " s=nrTimingEstimate(c,w,g,"
                "'SampleRate',7680000);")
        self.assertEqual(get(e).ravel()[0], 0)
        # delayed waveform: offset recovered
        e = env("c=nrCarrierConfig('NSizeGrid',25);"
                " g=nrResourceGrid(c); g(1,1)=1; g(50,3)=1;"
                " w=nrOFDMModulate(c,g);"
                " w2=[zeros(37,1); w];"
                " s=nrTimingEstimate(c,w2,g,"
                "'SampleRate',7680000,"
                "'CyclicPrefix','normal');")
        self.assertEqual(get(e).ravel()[0], 37)

    @unittest.expectedFailure
    def test_d6_carrier_frequency_pin(self):
        # TS 38.211 5.4 phase compensation not implemented
        e = env("c=nrCarrierConfig('NSizeGrid',25);"
                " g=nrResourceGrid(c); g(1,1)=1;"
                " w=nrOFDMModulate(c,g);"
                " s=nrTimingEstimate(c,w,g,"
                "'CarrierFrequency',1e9);")
        self.assertEqual(get(e).ravel()[0], 0)

    # ---------- D7 ----------
    def test_d7_ptrs(self):
        # documented example shape: PTRSSymbolSet all but
        # DM-RS symbol, first PT-RS subscript subcarrier 13,
        # NREPerPRB unchanged by PT-RS
        e = env("p=nrPDSCHConfig(); p.EnablePTRS=1;"
                " [i,f,pi]=nrPDSCHIndices(nrCarrierConfig(),"
                "p,'IndexStyle','subscript');"
                " s=[f.Gd f.NREPerPRB size(pi,1) pi(1,1)"
                " f.PTRSSymbolSet];")
        v = get(e).ravel()
        np.testing.assert_allclose(
            v[:4], [52 * 156 - 26 * 13, 156, 26 * 13, 13])
        np.testing.assert_allclose(
            v[4:], [0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
                    13])
        # time density 2 / frequency density 4
        e = env("p=nrPDSCHConfig(); p.EnablePTRS=1;"
                " p.PTRS.TimeDensity=2;"
                " p.PTRS.FrequencyDensity=4;"
                " [i,f,pi]=nrPDSCHIndices(nrCarrierConfig(),"
                "p); s=[f.PTRSSymbolSet length(pi)];")
        np.testing.assert_allclose(
            get(e).ravel(), [0, 4, 6, 8, 10, 12, 6 * 13])
        # config objects and PTRS field defaults
        e = env("p=nrPDSCHConfig(); q=nrPUSCHPTRSConfig();"
                " s=[p.PTRS.TimeDensity"
                " p.PTRS.FrequencyDensity q.TimeDensity];")
        np.testing.assert_allclose(get(e).ravel(), [1, 2, 1])
        # single: float32 values and single class
        e = env("s=nrSymbolModulate([0;1],'QPSK',"
                "'OutputDataType','single');"
                " s=[real(s(1))"
                " double(strcmp(class(s),'single'))];")
        v = get(e).ravel()
        self.assertEqual(v[0],
                         float(np.float32(1 / math.sqrt(2))))
        self.assertEqual(v[1], 1)
        e = env("g=nrResourceGrid(nrCarrierConfig(),"
                "'OutputDataType','single');"
                " s=double(strcmp(class(g),'single'));")
        self.assertEqual(get(e).ravel()[0], 1)

    # ---------- D8 ----------
    def test_d8_tbs_config_syntax(self):
        e = env("s=nrTBS(nrPDSCHConfig(),0.48);")
        # TS 38.214: NRE=156*52, Ninfo=7787.52 -> 7808
        self.assertEqual(get(e).ravel()[0], 7808)
        e = env("p=nrPUSCHConfig(); p.Modulation='16QAM';"
                " p.NumLayers=2; s=nrTBS(p,0.5);"
                " t=nrTBS('16QAM',2,52,162,0.5); s=[s t];")
        v = get(e).ravel()
        self.assertEqual(v[0], v[1])
        # additional DM-RS lowers NREPerPRB to 144
        e = env("p=nrPDSCHConfig();"
                " p.DMRS.DMRSAdditionalPosition=1;"
                " s=nrTBS(p,0.48);"
                " t=nrTBS('QPSK',1,52,144,0.48); s=[s t];")
        v = get(e).ravel()
        self.assertEqual(v[0], v[1])

    def test_delegation_unchanged(self):
        e = env("[i,f]=nrPDSCHIndices(nrCarrierConfig(),"
                "nrPDSCHConfig()); s=[f.Gd f.NREPerPRB];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [52 * 156, 156])


if __name__ == "__main__":
    unittest.main()
