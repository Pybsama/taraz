#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 450 Audio Toolbox core fuzz (Lane 2).

Differential fuzz (three seeds 450450, 2718, 42): 690 cases,
34,087 elements vs the documented MathWorks contract
(eleven spectral descriptors in time and frequency domain,
melSpectrogram triangular mel filter bank, harmonicRatio
normalized autocorrelation, zerocrossrate
difference/comparison with the documented 0.95/0.90
examples, pitch five methods against ground-truth f0,
audioFeatureExtractor order/lengths/parameter defaults
including the documented all-features length 713) and
independent numpy references in fuzz_450.py.  34,087
mismatched before (all 18 names absent), 0 after adding the
18 names in ext_fuzz450.py.  shortTimeEnergy is not a
documented standalone MathWorks function and was rejected
(exist stays 0); it exists only as an audioFeatureExtractor
feature.  The extractor object is a struct, so extract
dispatch, handle mutation, and the bare constructor are
catalogued D1-D3 in fuzz450-fa.md, with documented
neighbour names and timetable input D4-D5, all pinned here
as expectedFailure.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


NAMES = ("melSpectrogram pitch harmonicRatio "
         "spectralCentroid spectralCrest spectralDecrease "
         "spectralEntropy spectralFlatness spectralFlux "
         "spectralKurtosis spectralRolloffPoint "
         "spectralSkewness spectralSlope spectralSpread "
         "zerocrossrate audioFeatureExtractor info "
         "setExtractorParameters").split()


class TestNewNames450(unittest.TestCase):
    def test_exist_all_and_rejected_ste(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "z=exist('shortTimeEnergy');"
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))
        # rejected: not a documented standalone function
        self.assertEqual(e["z"][0, 0], 0)

    def test_spectral_freq_domain(self):
        # S = [1;1;2] at f = [0;100;300]:
        # centroid = (0+100+600)/4 = 175
        e = env("S=[1;1;2];f=[0 100 300];"
                "c=spectralCentroid(S,f);"
                "[k,sp,ce]=spectralKurtosis(S,f);"
                "[cr,pk,mn]=spectralCrest(S,f);"
                "fl=spectralFlatness(S,f);"
                "en=spectralEntropy(S,f);"
                "ro=spectralRolloffPoint(S,f,'Threshold',0.5);"
                "de=spectralDecrease(S,f);")
        self.assertAlmostEqual(arr(e, "c")[0, 0], 175.0)
        self.assertAlmostEqual(arr(e, "ce")[0, 0], 175.0)
        var = ((175.0 ** 2) + (75.0 ** 2)
               + 2 * (125.0 ** 2)) / 4
        self.assertAlmostEqual(arr(e, "sp")[0, 0],
                               np.sqrt(var))
        np.testing.assert_allclose(arr(e, "cr"), [[1.5]])
        np.testing.assert_allclose(arr(e, "pk"), [[2.0]])
        np.testing.assert_allclose(arr(e, "mn"), [[4 / 3]])
        self.assertAlmostEqual(
            arr(e, "fl")[0, 0],
            (2 ** (1 / 3)) / (4 / 3), places=12)
        p = np.array([0.25, 0.25, 0.5])
        self.assertAlmostEqual(
            arr(e, "en")[0, 0],
            float(-(p * np.log(p)).sum() / np.log(3)),
            places=12)
        np.testing.assert_allclose(arr(e, "ro"), [[100.0]])
        # ((1-1)/1 + (2-1)/2) / (1+2) = 1/6
        self.assertAlmostEqual(arr(e, "de")[0, 0], 1 / 6)

    def test_spectral_time_and_flux_state(self):
        e = env("fs=8000;x=sin(2*pi*440*(0:7999)'/fs);"
                "c=spectralCentroid(x,fs);"
                "[fl,st]=spectralFlux(x,fs);"
                "fl1=spectralFlux(x,fs,st);"
                "v=[size(c,1) size(st,1) fl(1)];")
        # rectwin 240, overlap 160, hop 80: 98 frames;
        # one-sided bins 121; first flux is zero
        np.testing.assert_allclose(arr(e, "v"),
                                   [[98, 121, 0]])
        self.assertTrue(np.all(np.abs(arr(e, "c") - 440)
                               < 60))

    def test_mel_spectrogram(self):
        e = env("fs=16000;x=sin(2*pi*440*(0:4799)'/fs);"
                "[S,F,T]=melSpectrogram(x,fs);"
                "v=[size(S,1) size(S,2) numel(F) numel(T)];"
                "[~,i]=max(S(:,10));peak=F(i);")
        # 32 bands; window 480 overlap 320 hop 160: 28 frames
        np.testing.assert_allclose(arr(e, "v"),
                                   [[32, 28, 32, 28]])
        self.assertTrue(300 < arr(e, "peak")[0, 0] < 650)

    def test_pitch_methods_and_loc(self):
        for method in ("NCF", "PEF", "CEP", "LHS", "SRH"):
            e = env("fs=16000;t=(0:7999)'/fs;"
                    "x=sin(2*pi*220*t)+0.5*sin(2*pi*440*t);"
                    f"[f0,loc]=pitch(x,fs,'Method','{method}',"
                    "'WindowLength',832,'OverlapLength',672);"
                    "m=median(f0);l1=loc(1);")
            self.assertAlmostEqual(arr(e, "m")[0, 0], 220,
                                   delta=7, msg=method)
            self.assertEqual(arr(e, "l1")[0, 0], 832)

    def test_harmonic_ratio(self):
        e = env("fs=16000;t=(0:15999)'/fs;"
                "tone=sin(2*pi*220*t);"
                "hr=harmonicRatio(tone,fs);"
                "sil=harmonicRatio(zeros(16000,1),fs);"
                "v=[median(hr) max(sil)];")
        self.assertGreater(arr(e, "v")[0, 0], 0.9)
        self.assertEqual(arr(e, "v")[0, 1], 0)

    def test_zerocrossrate_documented(self):
        e = env("x=[1;-1;1;-1;1;-1;1;-1;1;-1];"
                "a=zerocrossrate(x);"
                "b=zerocrossrate(x,'Method','comparison');"
                "c=zerocrossrate(x,'ZeroPositive',true);"
                "d=zerocrossrate(x,'InitialState',1);"
                "[r,cnt,idx]=zerocrossrate(x,"
                "'WindowLength',5,'OverlapLength',0);"
                "v=[a b c d cnt(1) cnt(2) sum(idx(:))];")
        np.testing.assert_allclose(
            arr(e, "v"), [[0.95, 0.90, 0.90, 0.90, 5, 5, 10]])

    def test_afe_info_and_params(self):
        e = env("a=audioFeatureExtractor('SampleRate',16000,"
                "'Window',hamming(480,'periodic'),"
                "'OverlapLength',320,'mfcc',true,"
                "'mfccDelta',true,'mfccDeltaDelta',true,"
                "'pitch',true,'spectralCentroid',true,"
                "'zerocrossrate',true,'shortTimeEnergy',true);"
                "idx=info(a);"
                "v=[idx.mfcc(1) idx.mfccDeltaDelta(end) "
                "idx.spectralCentroid idx.pitch "
                "idx.shortTimeEnergy a.FeatureVectorLength];"
                "a=setExtractorParameters(a,'pitch',"
                "'Method','SRH','Range',[80 300]);"
                "[idx2,p]=info(a);"
                "w=[strcmp(p.pitch.Method,'SRH') p.pitch.Range];"
                "a=setExtractorParameters(a,'pitch');"
                "[idx3,p3]=info(a);"
                "u=[strcmp(p3.pitch.Method,'NCF') "
                "p3.pitch.Range];")
        np.testing.assert_allclose(
            arr(e, "v"), [[1, 39, 40, 41, 43, 43]])
        np.testing.assert_allclose(arr(e, "w"),
                                   [[1, 80, 300]])
        np.testing.assert_allclose(arr(e, "u"),
                                   [[1, 50, 400]])

    def test_afe_all_features_length(self):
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
               + ");idx=info(a);"
                 "v=[a.FeatureVectorLength "
                 "idx.erbSpectrum(end) idx.shortTimeEnergy];")
        e = env(src)
        np.testing.assert_allclose(arr(e, "v"),
                                   [[713, 620, 713]])

    def test_invalid_inputs(self):
        for src in (
                "o=spectralCentroid([1;2;3],-8000);",
                "o=spectralCentroid([1;2;3],8000,"
                "'SpectrumType','bogus');",
                "o=spectralFlux(ones(4,2),[0 100 200 300],"
                "'NormType',3);",
                "o=spectralRolloffPoint(ones(4,2),"
                "[0 100 200 300],'Threshold',1.5);",
                "o=melSpectrogram(ones(1000,1),8000,"
                "'NumBands',0);",
                "o=melSpectrogram(ones(1000,1),8000,"
                "'Window',ones(256,1),'FFTLength',128);",
                "o=pitch(ones(8000,1),16000,'Method','XYZ');",
                "o=pitch(ones(8000,1),16000,"
                "'Range',[400 50]);",
                "o=harmonicRatio(ones(100,1),8000,"
                "'Window',ones(200,1));",
                "o=zerocrossrate([1;-1;1],'Method','bogus');",
                "o=zerocrossrate(ones(10,1),'WindowLength',4,"
                "'OverlapLength',4);",
                "a=audioFeatureExtractor('SampleRate',-1);",
                "a=audioFeatureExtractor('NoSuchProp',1);",
                "a=audioFeatureExtractor('mfcc',2);",
                "a=audioFeatureExtractor();"
                "a=setExtractorParameters(a,'pitch',"
                "'Method','XYZ');",
                "o=info(42);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d1_extract_dispatch(self):
        # D1: extract(aFE,x) is documented, but the existing
        # string extract cannot be overridden by this module.
        e = env("a=audioFeatureExtractor('SampleRate',16000,"
                "'mfcc',true);"
                "x=sin(2*pi*440*(0:7999)'/16000);"
                "f=extract(a,x);v=size(f,2);")
        np.testing.assert_allclose(arr(e, "v"), [[13]])

    def test_d2_handle_mutation(self):
        # D2: aFE is a struct, not a handle object:
        # unassigned setExtractorParameters is lost and
        # FeatureVectorLength goes stale on field assignment.
        e = env("a=audioFeatureExtractor('pitch',true);"
                "setExtractorParameters(a,'pitch',"
                "'Method','SRH');[i,p]=info(a);"
                "a.mfcc=true;"
                "v=[strcmp(p.pitch.Method,'SRH') "
                "a.FeatureVectorLength];")
        np.testing.assert_allclose(arr(e, "v"), [[1, 14]])

    def test_d3_bare_constructor(self):
        # D3: MATLAB audioFeatureExtractor without
        # parentheses; the house parser reads a bare name as
        # a variable.
        e = env("a=audioFeatureExtractor;v=a.SampleRate;")
        np.testing.assert_allclose(arr(e, "v"), [[44100]])

    def test_d4_neighbour_names(self):
        # D4: gtcc, audioDelta and designAuditoryFilterBank
        # are documented neighbours, still absent.
        e = env("v=[exist('gtcc') exist('audioDelta') "
                "exist('designAuditoryFilterBank')];")
        np.testing.assert_allclose(arr(e, "v"), [[5, 5, 5]])

    def test_d5_timetable_zcr(self):
        # D5: zerocrossrate(TT) on a timetable is documented;
        # only numeric input is accepted here.
        e = env("TT=timetable(seconds((0:3)'),"
                "[1;-1;1;-1]);r=zerocrossrate(TT);")
        np.testing.assert_allclose(arr(e, "r"), [[0.875]])


if __name__ == "__main__":
    unittest.main()
