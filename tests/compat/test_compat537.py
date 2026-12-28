#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 537: closing the D1-D8 catalogue of the
step-534 Audio Toolbox remainder (Lane 1).

Contracts read from the official MathWorks pages before
building (see ext_compat537.py docstring).  D1 and D5 are
closed; D2, D3, D4, D6 and D7 are semi-closed with the
labelled remainders in the module docstring; D8 keeps its
labelled interpretations.  The catalogue name `gate` is
not documented by MathWorks (the documented object is
`noiseGate`), so `gate` was rejected, `noiseGate` built,
and the D4 pin in test_fuzz534 stays.  System objects run
through the documented step(obj,...) form because direct
obj(x) is struct indexing in this interpreter; bare
constructors without parentheses are likewise unavailable
(mr.py whitelist, untouched).  Twenty-eight new names and
eleven overrides, all in ext_compat537.py; mr.py untouched.

Anchors: BS.1770 scaling (+6.0206 LU per doubling, silence
gated out), MDCT perfect reconstruction with a sine
window, dynamics steady states from the documented static
characteristics, A/C weighting gains at 100 Hz
(-19.1/-0.3 dB, IEC 61672), SPL Leq closed form,
calibrateMicrophone closed form, 1 kHz tone loudness
40 phon ~ 1 sone and 60 phon ~ 4 sone, DIN 45692
sharpness closed form, oscillator phase formula.
Seeded fuzz against independent references: MDCT
round-trip, dynamics static gain, oscillator samples,
cepstral 3-D vs SciPy DCT-II, loudness scaling, SPL Leq,
calibration factor.
"""
import math
import os
import tempfile
import unittest

import numpy as np
from scipy.fft import dct
from scipy.io import wavfile

import mr

NEW = ("loudnessMeter integratedLoudness istft mdct "
       "imdct shiftPitch stretchAudio audioDatastore "
       "audioDataAugmenter augment detectSpeech "
       "voiceActivityDetector compressor expander limiter "
       "noiseGate octaveFilter weightingFilter splMeter "
       "acousticLoudness acousticSharpness "
       "acousticFluctuation acousticRoughness "
       "calibrateMicrophone audioDeviceReader "
       "audioDeviceWriter audioOscillator release").split()
REJECTED = ("gate loudnessRange integratedLoudnessMeter "
            "mdct2 shiftpitch stretch pitchShift "
            "audioAugmenter speechDetector vad "
            "dynamicRangeCompressor octaveBandFilter "
            "splmeter acousticLoudnessMeter "
            "deviceReader deviceWriter oscillator").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


class TestCompat537(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_d1_loudness(self):
        e = env(
            "[l,r]=integratedLoudness("
            "0.1*sin(2*pi*1000*(0:7999)'/8000),8000);"
            "[l2,r2]=integratedLoudness("
            "0.2*sin(2*pi*1000*(0:7999)'/8000),8000);"
            "[ls,rs]=integratedLoudness(zeros(8000,1),8000);"
            "m=loudnessMeter('SampleRate',8000);"
            "[mo,st,ig,rg,pk]=step(m,"
            "0.1*sin(2*pi*1000*(0:7999)'/8000));"
            "c=class(m);")
        # doubling amplitude: +20*log10(2) LU exactly
        self.assertAlmostEqual(e["l2"][0, 0] - e["l"][0, 0],
                               20 * math.log10(2), places=9)
        self.assertAlmostEqual(e["r"][0, 0], 0.0, places=9)
        self.assertTrue(np.isinf(e["ls"][0, 0])
                        and e["ls"][0, 0] < 0)
        self.assertAlmostEqual(e["ig"][0, 0], e["l"][0, 0],
                               places=9)
        self.assertAlmostEqual(e["pk"][0, 0], -20.0,
                               delta=0.01)
        self.assertEqual(e["c"], "loudnessMeter")

    def test_d2_transforms(self):
        e = env(
            "w=sin(pi*((0:255)'+0.5)/256);"
            "x=sin(0.1*(1:1024)')+0.3*cos(0.03*(1:1024)');"
            "y=imdct(mdct(x,w),w); d=max(abs(y-x));"
            "y2=stretchAudio(sin(2*pi*440*(0:7999)'/8000),2);"
            "n2=length(y2);"
            "y3=shiftPitch(sin(2*pi*440*(0:7999)'/8000),12);"
            "n3=length(y3);")
        self.assertLess(e["d"][0, 0], 1e-12)
        self.assertEqual(e["n2"][0, 0], 4000)
        self.assertEqual(e["n3"][0, 0], 8000)
        # pitch peak doubles for +12 semitones
        spec = np.abs(np.fft.rfft(
            e["y3"].ravel() * np.hanning(8000)))
        peak = np.argmax(spec) * 8000 / 8000
        self.assertAlmostEqual(peak, 880, delta=30)
        # istft reconstructs an independently built STFT
        rng = np.random.default_rng(7)
        x = rng.standard_normal(1024)
        win = 0.5 - 0.5 * np.cos(
            2 * np.pi * np.arange(256) / 256)
        hop = 128
        frames = [np.fft.rfft(
            x[s:s + 256] * win)
            for s in range(0, 1024 - 256 + 1, hop)]
        spec_m = np.array(frames).T
        lit_c = "[" + ";".join(
            " ".join(f"({v.real!r}+{v.imag!r}*1i)"
                     for v in row) for row in spec_m) + "]"
        e2 = env(
            f"S={lit_c};w={lit(win.reshape(-1, 1))};"
            "x=istft(S,8000,'Window',w,"
            "'OverlapLength',128);")
        got = e2["x"].ravel()
        self.assertLess(np.max(np.abs(
            got[128:896] - x[128:896])), 1e-9)

    def test_d3_datastore_augmenter_vad(self):
        with tempfile.TemporaryDirectory() as td:
            fs = 8000
            t = np.arange(fs) / fs
            wavfile.write(
                os.path.join(td, "a.wav"), fs,
                (0.5 * np.sin(2 * np.pi * 440 * t)
                 * 32767).astype(np.int16))
            wavfile.write(
                os.path.join(td, "b.wav"), fs,
                (0.25 * np.sin(2 * np.pi * 220 * t)
                 * 32767).astype(np.int16))
            e = env(
                f"ads=audioDatastore('{td}');"
                "h1=hasdata(ads);"
                "[d1,i1]=read(ads);"
                "[d2,i2]=read(ads);"
                "h2=hasdata(ads);"
                "reset(ads); h3=hasdata(ads);"
                "all=readall(ads); hh=height(all);"
                "n1=length(d1); mx=max(abs(d1));")
            self.assertEqual(e["h1"][0, 0], 1)
            self.assertEqual(e["h2"][0, 0], 0)
            self.assertEqual(e["h3"][0, 0], 1)
            self.assertEqual(e["hh"][0, 0], 2)
            self.assertEqual(e["n1"][0, 0], fs)
            self.assertAlmostEqual(e["mx"][0, 0], 0.5,
                                   delta=0.01)
        e = env(
            "aug=audioDataAugmenter("
            "'TimeStretchProbability',0,"
            "'PitchShiftProbability',0,"
            "'VolumeControlProbability',1,"
            "'VolumeGainRange',[6 6],"
            "'AddNoiseProbability',0,"
            "'TimeShiftProbability',0);"
            "d=augment(aug,ones(10,1),8000);"
            "x=[zeros(4000,1);"
            "0.5*sin(2*pi*200*(0:3999)'/8000);"
            "zeros(4000,1)];"
            "idx=detectSpeech(x,8000);"
            "[idx0,thr]=detectSpeech(zeros(8000,1),8000);"
            "vad=voiceActivityDetector();"
            "p0=step(vad,zeros(512,1));"
            "p1=step(vad,sin(2*pi*200*(0:511)'/8000));")
        audio = e["d"].cols[0].data[0][0]
        self.assertTrue(np.allclose(
            audio, 10 ** (6 / 20), rtol=1e-9))
        self.assertEqual(e["idx"].shape[0], 1)
        self.assertLessEqual(e["idx"][0, 0], 4001)
        self.assertGreaterEqual(e["idx"][0, 1], 8000)
        self.assertEqual(e["idx0"].size, 0)
        self.assertEqual(e["p0"][0, 0], 0)
        self.assertGreater(e["p1"][0, 0], 0.9)

    def test_d4_dynamics_filters_spl(self):
        e = env(
            "c=compressor('Threshold',-10,'Ratio',5,"
            "'AttackTime',0,'ReleaseTime',0,"
            "'SampleRate',8000);"
            "[yc,gc]=step(c,ones(10,1));"
            "l=limiter('Threshold',-10,'AttackTime',0,"
            "'ReleaseTime',0,'SampleRate',8000);"
            "yl=step(l,ones(10,1));"
            "x=expander('Threshold',-10,'Ratio',2,"
            "'AttackTime',0,'ReleaseTime',0,"
            "'SampleRate',8000);"
            "yx=step(x,0.1*ones(10,1));"
            "g=noiseGate('Threshold',-10,'AttackTime',0,"
            "'ReleaseTime',0,'SampleRate',8000);"
            "yg=step(g,0.01*ones(10,1));"
            "yg2=step(g,ones(10,1));"
            "fa=weightingFilter('A-weighting',48000);"
            "ya=step(fa,sin(2*pi*100*(0:47999)'/48000));"
            "fc=weightingFilter('C-weighting',48000);"
            "ycw=step(fc,sin(2*pi*100*(0:47999)'/48000));"
            "fo=octaveFilter('SampleRate',8000);"
            "yo=step(fo,sin(2*pi*1000*(0:7999)'/8000));"
            "m=splMeter('SampleRate',8000,"
            "'FrequencyWeighting','Z-weighting');"
            "[lt,leq,pk,mx]=step(m,0.001*ones(8000,1));")
        # static characteristics, closed form
        self.assertAlmostEqual(e["yc"][0, 0],
                               10 ** (-8 / 20), places=9)
        self.assertAlmostEqual(e["gc"][0, 0], -8.0,
                               places=9)
        self.assertAlmostEqual(e["yl"][0, 0],
                               10 ** (-10 / 20), places=9)
        self.assertAlmostEqual(e["yx"][0, 0],
                               10 ** (-30 / 20), places=9)
        self.assertLess(e["yg"][0, 0], 1e-6)
        self.assertAlmostEqual(e["yg2"][0, 0], 1.0,
                               places=9)
        # IEC 61672 gains at 100 Hz
        self.assertAlmostEqual(
            20 * math.log10(np.max(np.abs(
                e["ya"].ravel()[40000:]))), -19.1,
            delta=0.3)
        self.assertAlmostEqual(
            20 * math.log10(np.max(np.abs(
                e["ycw"].ravel()[40000:]))), -0.3,
            delta=0.3)
        self.assertGreater(
            np.max(np.abs(e["yo"].ravel()[4000:])), 0.9)
        # Leq of 0.001 Pa DC: 20*log10(0.001/2e-5)
        self.assertAlmostEqual(
            e["leq"].ravel()[-1],
            20 * math.log10(0.001 / 2e-5), places=6)
        self.assertAlmostEqual(
            e["pk"].ravel()[-1],
            20 * math.log10(0.001 / 2e-5), places=6)

    def test_d5_cepstral_3d(self):
        rng = np.random.default_rng(3)
        s = rng.uniform(0, 5, (20, 3, 2))
        src = ("S=zeros(20,3,2);"
               f"S(:,:,1)={lit(s[:, :, 0])};"
               f"S(:,:,2)={lit(s[:, :, 1])};"
               "c=cepstralCoefficients(S); sz=size(c);")
        e = env(src)
        self.assertTrue(np.array_equal(
            e["sz"].ravel(), [3, 13, 2]))
        for ch in range(2):
            want = dct(np.log(np.maximum(
                s[:, :, ch], 1e-12)), type=2, axis=0,
                norm="ortho")[:13].T
            self.assertTrue(np.allclose(
                e["c"][:, :, ch], want, rtol=1e-9,
                atol=1e-9))

    def test_d6_acoustic(self):
        e = env(
            "c=calibrateMicrophone("
            "sin(2*pi*1000*(0:7999)'/8000),8000,94);"
            "l40=acousticLoudness("
            "0.002828427*sin(2*pi*1000*(0:7999)'/8000),"
            "8000,1);"
            "l60=acousticLoudness("
            "0.02828427*sin(2*pi*1000*(0:7999)'/8000),"
            "8000,1);"
            "sh=acousticSharpness(ones(24,1));"
            "t=(0:15999)'/8000;"
            "am4=(1+0.8*cos(2*pi*4*t)).*"
            "sin(2*pi*1000*t)*0.01;"
            "am70=(1+0.8*cos(2*pi*70*t)).*"
            "sin(2*pi*1000*t)*0.01;"
            "pure=0.01*sin(2*pi*1000*t);"
            "f4=acousticFluctuation(am4,8000,1);"
            "f70=acousticFluctuation(am70,8000,1);"
            "r4=acousticRoughness(am4,8000,1);"
            "r70=acousticRoughness(am70,8000,1);"
            "rp=acousticRoughness(pure,8000,1);")
        # closed form: p_rms(94 dB)/rms(unit sine)
        want = 2e-5 * 10 ** (94 / 20) / (1 / math.sqrt(2))
        self.assertAlmostEqual(e["c"][0, 0], want,
                               places=9)
        # 40 phon = 1 sone, 60 phon = 4 sone (semi-closed
        # Bark approximation, labelled tolerance)
        self.assertAlmostEqual(e["l40"][0, 0], 1.0,
                               delta=0.25)
        self.assertAlmostEqual(e["l60"][0, 0], 4.0,
                               delta=1.0)
        # DIN 45692 closed form for flat specific loudness
        z = np.arange(24) + 0.5
        g = np.where(z <= 16, 1.0,
                     0.066 * np.exp(0.171 * z))
        want_sh = 0.11 * np.sum(g * z) / 24
        self.assertAlmostEqual(e["sh"][0, 0], want_sh,
                               places=9)
        self.assertGreater(e["f4"][0, 0], e["f70"][0, 0])
        self.assertGreater(e["r70"][0, 0], e["r4"][0, 0])
        self.assertLess(e["rp"][0, 0], 0.05)

    def test_d7_devices_oscillator(self):
        e = env(
            "osc=audioOscillator('sine',1000,"
            "'SampleRate',8000,'SamplesPerFrame',8);"
            "y=step(osc); z=step(osc);"
            "osc2=audioOscillator('square',1000,"
            "'SampleRate',8000,'SamplesPerFrame',8,"
            "'Amplitude',2,'DCOffset',1);"
            "q=step(osc2);"
            "r=audioDeviceReader('SamplesPerFrame',16,"
            "'NumChannels',1);"
            "[frame,over]=step(r);"
            "w=audioDeviceWriter('SampleRate',8000);"
            "under=step(w,zeros(16,1));"
            "cl=class(osc);")
        want = np.sin(2 * np.pi * 1000
                      * np.arange(16) / 8000)
        self.assertTrue(np.allclose(
            np.vstack([e["y"], e["z"]]).ravel(), want,
            atol=1e-12))
        self.assertTrue(set(np.unique(e["q"]))
                        <= {-1.0, 3.0})
        self.assertEqual(e["frame"].shape, (16, 1))
        self.assertTrue(np.allclose(e["frame"], 0))
        self.assertEqual(e["under"][0, 0], 0)
        self.assertEqual(e["cl"], "audioOscillator")

    def test_invalid_inputs_error(self):
        for src in (
                "a=integratedLoudness(ones(10,1),-8000);",
                "a=mdct(ones(100,1),ones(255,1));",
                "a=stretchAudio(ones(100,1),0);",
                "a=stretchAudio(ones(100,1),2,'Method',"
                "'wsola');",
                "a=shiftPitch(ones(100,1),3,"
                "'PreserveFormants',true);",
                "a=compressor('Ratio',0.5);",
                "a=weightingFilter('B-weighting',8000);",
                "a=audioDatastore('/nonexistent-537');",
                "a=calibrateMicrophone(zeros(100,1),8000,"
                "94);",
                "a=detectSpeech(ones(100,2),8000);",
                "a=gate('Threshold',-10);",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        cases = elements = mismatches = 0

        def count(got, want, tol=1e-9):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            mismatches += int(np.sum(
                ~np.isclose(got, want, rtol=tol,
                            atol=tol)))

        for seed in (537537, 2718, 42):
            rng = np.random.default_rng(seed)

            # MDCT round-trip, 40 draws
            for _i in range(40):
                n = int(rng.integers(4, 33)) * 128
                x = rng.standard_normal((n, 1))
                e = env(
                    f"x={lit(x)};"
                    "w=sin(pi*((0:255)'+0.5)/256);"
                    "y=imdct(mdct(x,w),w);")
                cases += 1
                count(e["y"], x, tol=1e-9)

            # dynamics steady state, 40 draws
            for _i in range(40):
                thr = float(rng.uniform(-30, -3))
                ratio = float(rng.uniform(1, 10))
                level = float(rng.uniform(-40, 0))
                amp = 10 ** (level / 20)
                e = env(
                    f"c=compressor('Threshold',{thr!r},"
                    f"'Ratio',{ratio!r},'AttackTime',0,"
                    "'ReleaseTime',0,'SampleRate',8000);"
                    f"y=step(c,{amp!r}*ones(4,1));"
                    f"x=expander('Threshold',{thr!r},"
                    f"'Ratio',{ratio!r},'AttackTime',0,"
                    "'ReleaseTime',0,'SampleRate',8000);"
                    f"z=step(x,{amp!r}*ones(4,1));")
                cases += 1
                out_c = thr + (level - thr) / ratio \
                    if level > thr else level
                out_x = thr + ratio * (level - thr) \
                    if level < thr else level
                count(e["y"], np.full(
                    (4, 1), 10 ** (out_c / 20)))
                count(e["z"], np.full(
                    (4, 1), max(10 ** (out_x / 20),
                                amp * 1e-6)))

            # oscillator, 30 draws
            for _i in range(30):
                freq = float(rng.uniform(10, 3000))
                amp = float(rng.uniform(0.1, 2))
                e = env(
                    f"osc=audioOscillator('sine',{freq!r},"
                    f"'Amplitude',{amp!r},"
                    "'SampleRate',8000,"
                    "'SamplesPerFrame',64);"
                    "y=step(osc);")
                cases += 1
                count(e["y"].ravel(), amp * np.sin(
                    2 * np.pi * freq * np.arange(64)
                    / 8000), tol=1e-9)

            # cepstral 3-D vs SciPy, 30 draws
            for _i in range(30):
                bands = int(rng.integers(16, 33))
                frames = int(rng.integers(1, 7))
                chans = int(rng.integers(2, 4))
                s = rng.uniform(0, 5,
                                (bands, frames, chans))
                parts = [f"S=zeros({bands},{frames},"
                         f"{chans});"]
                for ch in range(chans):
                    parts.append(
                        f"S(:,:,{ch + 1})="
                        f"{lit(s[:, :, ch])};")
                parts.append("c=cepstralCoefficients(S);")
                e = env("".join(parts))
                cases += 1
                for ch in range(chans):
                    want = dct(np.log(np.maximum(
                        s[:, :, ch], 1e-12)), type=2,
                        axis=0, norm="ortho")[:13].T
                    count(e["c"][:, :, ch], want)

            # loudness scaling + SPL + calibration, 30
            for _i in range(30):
                amp = float(rng.uniform(0.01, 0.5))
                factor = float(rng.uniform(0.5, 4))
                spl = float(rng.uniform(60, 110))
                e = env(
                    f"[l1,r1]=integratedLoudness({amp!r}*"
                    "sin(2*pi*1000*(0:7999)'/8000),8000);"
                    f"[l2,r2]=integratedLoudness("
                    f"{amp * factor!r}*"
                    "sin(2*pi*1000*(0:7999)'/8000),8000);"
                    "m=splMeter('SampleRate',8000,"
                    "'FrequencyWeighting','Z-weighting');"
                    f"[lt,leq,pk,mx]=step(m,{amp!r}*"
                    "ones(8000,1));"
                    f"c=calibrateMicrophone({amp!r}*"
                    "sin(2*pi*1000*(0:7999)'/8000),8000,"
                    f"{spl!r});")
                cases += 1
                count(e["l2"] - e["l1"],
                      [[20 * math.log10(factor)]])
                count(e["leq"].ravel()[-1:],
                      [20 * math.log10(amp / 2e-5)])
                count(e["c"], [[2e-5 * 10 ** (spl / 20)
                                 / (amp / math.sqrt(2))]])

        print(f"fuzz537 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 3 * 170)
        self.assertEqual(mismatches, 0)


if __name__ == "__main__":
    unittest.main()
