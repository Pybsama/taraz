#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 453 (Lane 1): Audio defects D1-D5 of
fuzz450-fa.md.

D1 extract(aFE,x) dispatch (string extract untouched),
D2 handle mutation (unassigned setExtractorParameters,
alias, a.mfcc=true refreshing FeatureVectorLength),
D3 bare audioFeatureExtractor, D4 gtcc / audioDelta /
designAuditoryFilterBank, D5 zerocrossrate(timetable).
References are independent numpy formulas from the
documented MathWorks contract: audioDelta causal slope
with delay floor(W/2) and factor 2, mel filter-bank
centers from 2595*log10(1+f/700), gtcc log-energy
log(sum((x.*Window).^2)), shortTimeEnergy sum(xbw.^2,1),
and the documented 43-column extract example mapping.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat453(unittest.TestCase):
    def test_d1_extract_mfcc_and_string_regression(self):
        e = env("a=audioFeatureExtractor('SampleRate',16000,"
                "'mfcc',true);"
                "f=extract(a,sin(2*pi*440*(0:7999)'/16000));"
                "s=extract('banana','a');"
                "v=[size(f) numel(s) all(isfinite(f(:)))];")
        # window 1024, overlap 512, hop 512: 14 frames
        np.testing.assert_allclose(arr(e, "v"),
                                   [[14, 13, 3, 1]])

    def test_d1_extract_documented_43(self):
        e = env("fs=16000;x=sin(2*pi*220*(0:15999)'/fs);"
                "a=audioFeatureExtractor('SampleRate',fs,"
                "'Window',hamming(round(0.03*fs),'periodic'),"
                "'OverlapLength',round(0.02*fs),'mfcc',true,"
                "'mfccDelta',true,'mfccDeltaDelta',true,"
                "'pitch',true,'spectralCentroid',true,"
                "'zerocrossrate',true,"
                "'shortTimeEnergy',true);"
                "f=extract(a,x);idx=info(a);"
                "v=[size(f,2) idx.mfcc(1) idx.mfccDeltaDelta(end)"
                " idx.spectralCentroid idx.pitch"
                " idx.zerocrossrate idx.shortTimeEnergy"
                " median(f(:,idx.pitch))"
                " median(f(:,idx.spectralCentroid))];")
        v = arr(e, "v")[0]
        np.testing.assert_allclose(
            v[:7], [43, 1, 39, 40, 41, 42, 43])
        self.assertAlmostEqual(v[7], 220, delta=7)
        self.assertAlmostEqual(v[8], 220, delta=30)

    def test_d1_extract_all_features_and_ste(self):
        feats = ("linearSpectrum melSpectrum barkSpectrum "
                 "erbSpectrum mfcc mfccDelta mfccDeltaDelta "
                 "gtcc gtccDelta gtccDeltaDelta "
                 "spectralCentroid spectralCrest "
                 "spectralDecrease spectralEntropy "
                 "spectralFlatness spectralFlux "
                 "spectralKurtosis spectralRolloffPoint "
                 "spectralSkewness spectralSlope "
                 "spectralSpread pitch harmonicRatio "
                 "zerocrossrate shortTimeEnergy").split()
        src = ("a=audioFeatureExtractor("
               + ",".join(f"'{f}',true" for f in feats)
               + ");f=extract(a,sin(2*pi*440*(0:8191)'"
                 "/44100));"
                 "v=[size(f) a.FeatureVectorLength"
                 " all(isfinite(f(:)))];")
        e = env(src)
        np.testing.assert_allclose(arr(e, "v"),
                                   [[15, 713, 713, 1]])
        # shortTimeEnergy = sum(xbw.^2,1), exact
        e = env("a=audioFeatureExtractor('Window',ones(4,1),"
                "'OverlapLength',0,'shortTimeEnergy',true);"
                "f=extract(a,[1;-1;1;-1;2;2;2;2]);v=f';")
        np.testing.assert_allclose(arr(e, "v"), [[4, 16]])

    def test_d1_extract_multichannel_and_empty(self):
        e = env("a=audioFeatureExtractor('SampleRate',16000,"
                "'mfcc',true);"
                "x=[sin(2*pi*440*(0:7999)'/16000) "
                "cos(2*pi*220*(0:7999)'/16000)];"
                "f=extract(a,x);g=extract(a,[1;2;3]);"
                "v=[size(f) size(g)];")
        np.testing.assert_allclose(arr(e, "v"),
                                   [[14, 13, 2, 0, 13]])

    def test_d2_handle_mutation_and_alias(self):
        e = env("a=audioFeatureExtractor('pitch',true);"
                "setExtractorParameters(a,'pitch',"
                "'Method','SRH');[i,p]=info(a);"
                "b=a;a.mfcc=true;"
                "v=[strcmp(p.pitch.Method,'SRH')"
                " a.FeatureVectorLength b.mfcc"
                " b.FeatureVectorLength];")
        np.testing.assert_allclose(arr(e, "v"),
                                   [[1, 14, 1, 14]])

    def test_d2_property_assignment_refreshes(self):
        e = env("a=audioFeatureExtractor('linearSpectrum',"
                "true);a.OverlapLength=256;"
                "a.Window=hamming(512,'periodic');"
                "v=[a.FeatureVectorLength numel(a.Window)];"
                "a.mfcc=true;w=a.FeatureVectorLength;"
                "s.x=1;t=s;t.x=9;u=[s.x t.x];")
        np.testing.assert_allclose(arr(e, "v"), [[257, 512]])
        np.testing.assert_allclose(arr(e, "w"), [[270]])
        # plain structs keep copy-on-write value semantics
        np.testing.assert_allclose(arr(e, "u"), [[1, 9]])

    def test_d3_bare_constructor(self):
        e = env("a=audioFeatureExtractor;"
                "v=[a.SampleRate a.OverlapLength"
                " a.FeatureVectorLength numel(a.Window)];")
        np.testing.assert_allclose(arr(e, "v"),
                                   [[44100, 512, 0, 1024]])

    def test_d4_exist(self):
        e = env("v=[exist('gtcc') exist('audioDelta') "
                "exist('designAuditoryFilterBank')];")
        np.testing.assert_allclose(arr(e, "v"), [[5, 5, 5]])

    def test_d4_audio_delta_reference_and_streaming(self):
        # independent documented formula: causal, delay
        # floor(W/2), twice the book least-squares slope,
        # zero initial state
        x = np.arange(1.0, 11.0)
        w, m = 5, 2
        k = np.arange(-m, m + 1, dtype=float)
        padded = np.concatenate([np.zeros(w - 1), x])
        ref = np.array([
            2.0 * float(k @ padded[n:n + w])
            / float(k @ k) for n in range(len(x))])
        e = env("x=(1:10)';d=audioDelta(x,5);"
                "[d1,z]=audioDelta(x(1:4),5);"
                "d2=audioDelta(x(5:10),5,z);"
                "v=[max(abs(d-[" + " ".join(
                    repr(v) for v in ref) + "]'))"
                " max(abs([d1;d2]-d)) size(z,1) z(end)];")
        np.testing.assert_allclose(arr(e, "v"),
                                   [[0, 0, 4, 4]], atol=1e-12)
        # ramp steady state is twice the slope
        self.assertAlmostEqual(ref[-1], 2.0)

    def test_d4_design_filter_bank(self):
        e = env("[fb,cf,bw]=designAuditoryFilterBank(44100);"
                "v=[size(fb) numel(cf) numel(bw) cf(1) cf(end)"
                " all(bw>0)];"
                "[fb2,cf2]=designAuditoryFilterBank(16000,"
                "'FrequencyScale','erb');"
                "w=[size(fb2) cf2(1) cf2(end)];"
                "[fb3]=designAuditoryFilterBank(16000,"
                "'OneSided',false,'FFTLength',512);"
                "u=size(fb3);")
        v = arr(e, "v")[0]
        np.testing.assert_allclose(v[:4], [32, 513, 32, 32])
        mel = lambda f: 2595 * np.log10(1 + f / 700)
        inv = lambda mm: 700 * (10 ** (mm / 2595) - 1)
        edges = inv(np.linspace(mel(0), mel(22050), 34))
        self.assertAlmostEqual(v[4], edges[1], places=9)
        self.assertAlmostEqual(v[5], edges[-2], places=9)
        self.assertEqual(v[6], 1)
        # erb bands: ceil(hz2erb(8000)-hz2erb(0)) = 34
        hz2erb = lambda f: 21.4 * np.log10(1 + 0.00437 * f)
        self.assertEqual(
            int(np.ceil(hz2erb(8000) - hz2erb(0))), 34)
        w = arr(e, "w")[0]
        np.testing.assert_allclose(w[:2], [34, 513])
        self.assertTrue(0 < w[2] < w[3] < 8000)
        np.testing.assert_allclose(arr(e, "u"), [[32, 512]])

    def test_d4_gtcc_shape_and_log_energy(self):
        e = env("fs=16000;x=sin(2*pi*440*(0:15999)'/fs);"
                "[c,d,dd,loc]=gtcc(x,fs);"
                "c2=gtcc(x,fs,'LogEnergy','ignore',"
                "'NumCoeffs',5);"
                "v=[size(c) size(d) size(dd) loc(1) loc(end)"
                " size(c2) c(1,1)];")
        v = arr(e, "v")[0]
        # window 480, overlap 320, hop 160: 98 frames;
        # 13 coeffs + appended log-energy
        np.testing.assert_allclose(
            v[:9], [98, 14, 98, 14, 98, 14, 480, 16000, 98])
        self.assertEqual(v[9], 5)
        # independent log-energy of the first frame
        x = np.sin(2 * np.pi * 440 * np.arange(16000) / 16000)
        win = 0.54 - 0.46 * np.cos(
            2 * np.pi * np.arange(480) / 480)
        ref = np.log(np.sum((x[:480] * win) ** 2))
        self.assertAlmostEqual(v[-1], ref, places=10)

    def test_d5_timetable_zerocrossrate(self):
        e = env("TT=timetable(seconds((0:3)'),"
                "[1;-1;1;-1],[1;1;-1;-1]);"
                "[r,c,idx]=zerocrossrate(TT);"
                "x=[1;-1;1;-1;1;-1;1;-1;1;-1];"
                "a=zerocrossrate(x);"
                "v=[r c a sum(idx(:))];")
        np.testing.assert_allclose(
            arr(e, "v"), [[0.875, 0.375, 4, 2, 0.95, 6]])

    def test_invalid_inputs(self):
        for src in (
                "a=audioFeatureExtractor();"
                "a.FeatureVectorLength=3;",
                "a=audioFeatureExtractor();a.NoSuch=1;",
                "a=audioFeatureExtractor();a.mfcc=2;",
                "a=audioFeatureExtractor();"
                "a.OverlapLength=1024;",
                "a=audioFeatureExtractor();a.SampleRate=-1;",
                "d=audioDelta([1;2;3],4);",
                "d=audioDelta([1;2;3],5,zeros(3,1));",
                "c=gtcc(ones(100,1),16000);",
                "c=gtcc(sin(2*pi*440*(0:7999)'/16000),16000,"
                "'NumCoeffs',100);",
                "fb=designAuditoryFilterBank(-16000);",
                "fb=designAuditoryFilterBank(16000,"
                "'FrequencyScale','bogus');",
                "fb=designAuditoryFilterBank(16000,"
                "'FrequencyRange',[0 9000]);",
                "TT=timetable(seconds((0:3)'),[1;-1;1;-1]);"
                "r=zerocrossrate(TT,'Method','bogus');",
                "T=table([1;-1]);r=zerocrossrate(T);",
                "a=audioFeatureExtractor('mfcc',true);"
                "f=extract(a,'text');",
                "a=audioFeatureExtractor('mfcc',true);"
                "f=extract(a,ones(4096,1),'UseParallel',"
                "true);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
