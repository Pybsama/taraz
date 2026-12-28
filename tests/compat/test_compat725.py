#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 725 SerDes compatibility (Lane 1).

Addresses D1-D8 of fuzz722-fa.md in ext_compat725.py:
17 documented new names (pulse2stateye, eyeDiagramSI,
eyeContour, eyeHeight, eyeWidth, eyeArea, eyeAmplitude,
eyeLevels, eyeCrossing, eyeCenter, eyeLinearity, com,
vec, upperContour, lowerContour, closedContour, findall;
absence verified against mr.BUILTINS at total 5714
before building) and 22 overrides (the eleven
jitter/timingError functions, pulse2pda, the four
eyeMask constructors, class, isa, isobject, properties,
margin, plot).  Contracts from official MathWorks
SerDes/Mixed-Signal pages: DebounceGain/DebounceHold
hysteresis in [0,1] (band width labelled guess, the
documented equation is an image); histogram thresholds
(Otsu, labelled guess) and SymbolTime inference
(labelled guess); eyeMask Shape polyshape with
documented w1/w2/h and OptimizeTime/TimeUnit defaults
plus step-722 Width/Height/Width2 aliases; pulse2stateye
exact ISI distribution (Hula-Hoop binning labelled
guess); eyeDiagramSI/eyeContour (SER default 0) and the
eye-measurement family on the folded waveform;
pulse2pda E is N-by-2 per the documented upper/lower
example (the step-722 vector pin was a guess and is
removed) with D the documented upper pattern; Plot
draws and findall finds the figure; jitterPeriodic and
jitterSinusoidal return documented [a,f,p],
jitterRandom [RJrms,pdf,binEdges], FutureSymbols
documented default, multi-threshold PAM edges.
7 pins removed from test_fuzz722, 1 remains (D6
serdes.* package, needs mr.py).  Remainders pinned
expectedFailure below.
"""
import math
import random
import unittest

import numpy as np

import mr

NEW = ("pulse2stateye eyeDiagramSI eyeContour eyeHeight "
       "eyeWidth eyeArea eyeAmplitude eyeLevels "
       "eyeCrossing eyeCenter eyeLinearity com vec "
       "upperContour lowerContour closedContour "
       "findall").split()
OVERRIDES = ("timingError timeIntervalError jitterTotal "
             "jitterDutyCycle jitterIntersymbol "
             "jitterDataDependent jitterSinusoidal "
             "jitterPeriodic jitterDeterministic "
             "jitterRandom jitter pulse2pda eyeMask "
             "eyeMaskRectangle eyeMaskDiamond "
             "eyeMaskHexagon class isa isobject "
             "properties margin plot").split()
REJECTED = ("SParameterChannel eyeMaskFromFile "
            "serdesSystem").split()
EYE = ("eye=eyeDiagramSI([-1 -1 -1 1 1 1 -1 -1 -1 "
       "1 1 1],'SymbolTime',3,'SampleInterval',1,"
       "'SymbolThresholds',0); ")


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def lit(v):
    a = np.asarray(v, dtype=float).ravel()
    return "[" + " ".join(repr(float(x)) for x in a) + "]"


class TestCompat725(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 17)
        self.assertEqual(len(OVERRIDES), 22)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 3)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_debounce(self):
        src = ("x=0:7; y=[-1 0.2 -0.2 1 1 -1 -1 1];"
               " [te,tes]=timingError(x,y,'SymbolTime',2,"
               "'SymbolThresholds',0,'DebounceGain',0.9);"
               " s=numel(te);")
        self.assertLess(get(env(src)).ravel()[0], 4)
        # gain 0 keeps nominal crossings (5)
        e = env(src.replace("'DebounceGain',0.9",
                            "'DebounceGain',0"))
        self.assertEqual(get(e).ravel()[0], 5)
        with self.assertRaises(Exception):
            env(src.replace("0.9", "1.5"))
        with self.assertRaises(Exception):
            env("x=0:3; y=[-1 1 -1 1];"
                " [te,tes]=timingError(x,y,'SymbolTime',2,"
                "'DebounceHold',2); s=1;")

    def test_d2_heuristic_defaults(self):
        e = env("J=jitter([0 1 2 3 4 5],[-1 1 -1 1 -1 1]);"
                " s=J.TJrms;")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))
        # histogram threshold on offset levels
        e = env("[te,tes]=timingError([0 1 2 3 4 5],"
                "[0.1 0.9 0.1 0.9 0.1 0.9],"
                "'SymbolTime',2); s=numel(te);")
        self.assertEqual(get(e).ravel()[0], 5)

    def test_d3_eyemask_class_polyshape(self):
        self.assertEqual(
            env("s=class(eyeMaskRectangle(0.2,0.02));")["s"],
            "eyeMask")
        self.assertEqual(
            env("m=eyeMaskHexagon(0.3,0.2,0.02);"
                " s=class(m.Shape);")["s"], "polyshape")
        e = env("m=eyeMaskHexagon(0.3,0.2,0.02);"
                " s=[m.w1 m.w2 m.h m.Width m.Height "
                "m.Width2 isa(m,'eyeMask') isobject(m)];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [0.3, 0.2, 0.02, 0.3, 0.02, 0.2, 1, 1])
        self.assertEqual(
            env("m=eyeMaskDiamond(0.2,0.02);"
                " s=m.OptimizeTime;")["s"], "off")
        self.assertEqual(
            env("m=eyeMaskDiamond(0.2,0.02);"
                " s=m.TimeUnit;")["s"], "UI")
        e = env("m=eyeMaskRectangle(0.2,0.02);"
                " m.Position=[0.1 0]; m.w1=0.4;"
                " s=[m.Position m.Width];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.1, 0, 0.4])
        with self.assertRaises(Exception):
            env("m=eyeMaskRectangle(0.2,0.02);"
                " m.OptimizeTime='Bogus'; s=1;")
        with self.assertRaises(Exception):
            env("m=eyeMaskRectangle(0.2,0.02);"
                " m.Bogus=1; s=1;")
        e = env("p=properties('eyeMask'); s=numel(p);")
        self.assertGreater(get(e).ravel()[0], 8)

    def test_d4_pulse2stateye(self):
        e = env("[S,VH,TH]=pulse2stateye([0;1;0;0],2,2);"
                " s=[sum(sum(S)) size(S,2) TH(1) TH(2)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 2, 0, 0.5])
        e = env("[S,VH,TH,S1]=pulse2stateye("
                "[0;0.8;0.1;0],2,4,2); s=size(S1,3);")
        self.assertEqual(get(e).ravel()[0], 4)
        with self.assertRaises(Exception):
            env("[S,VH,TH]=pulse2stateye([0;1],2,1); s=1;")

    def test_d5_eye_objects_and_metrics(self):
        self.assertEqual(
            env("eye=eyeDiagramSI(); s=class(eye);")["s"],
            "eyeDiagramSI")
        e = env(EYE + "s=[eyeHeight(eye) eyeWidth(eye) "
                "eyeAmplitude(eye) vec(eye)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 3, 2, 0], atol=1e-12)
        e = env(EYE + "c=eyeContour(eye,'SER',1e-3);"
                " s=[c.SER eyeHeight(c)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1e-3, 2])
        e = env(EYE + "L=eyeLevels(eye); s=L(:,1);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-1, 1])
        e = env(EYE + "[t,a]=upperContour(eye);"
                " s=[numel(t) a(1)];")
        np.testing.assert_allclose(get(e).ravel(), [3, 1])
        e = env(EYE + "m=eyeMaskRectangle(0.2,0.02);"
                " s=margin(m,eye);")
        np.testing.assert_allclose(
            get(e).ravel(), [(1 - 0.2) / 2, (2 - 0.02) / 2])
        e = env("eye=eyeDiagramSI();"
                " eye.SymbolTime=4; eye.SampleInterval=1;"
                " s=eye.SymbolTime;")
        self.assertEqual(get(e).ravel()[0], 4)
        with self.assertRaises(Exception):
            env("eye=eyeDiagramSI(); eye.Bogus=1; s=1;")
        with self.assertRaises(Exception):
            env("s=eyeHeight(eyeDiagramSI());")

    def test_d7_pulse2pda_documented_shape(self):
        e = env("[E,TH,D]=pulse2pda([0;1;0;0],2,2);"
                " s=[size(E,1) size(E,2) numel(D) "
                "max(abs(D))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 2, 2, 1])

    def test_d8_plot_signatures_pam(self):
        e = env("J=jitter([0 1 2 3 4 5],[-1 1 -1 1 -1 1],"
                "'SymbolTime',2,'SymbolThresholds',0,"
                "'Plot',1);"
                " s=numel(findall(0,'type','figure'));")
        self.assertGreater(get(e).ravel()[0], 0)
        wave = ("x=0:15; y=[-1 1 -1 1 -1 1 -1 1 "
                "-1 1 -1 1 -1 1 -1 1]; ")
        e = env(wave + "[a,f,p]=jitterPeriodic(x,y,"
                "'SymbolTime',2,'SymbolThresholds',0);"
                " s=[a f p];")
        self.assertTrue(np.all(np.isfinite(get(e))))
        e = env(wave + "[a,f,p]=jitterSinusoidal(x,y,"
                "'SymbolTime',2,'SymbolThresholds',0,"
                "'SJFrequencies',2); s=numel(a);")
        self.assertEqual(get(e).ravel()[0], 2)
        e = env(wave + "[r,pdf,be]=jitterRandom(x,y,"
                "'SymbolTime',2,'SymbolThresholds',0);"
                " s=r;")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))
        # PAM3: two thresholds, 3x3 transition cells
        e = env("x=0:5; y=[-1 0 1 0 -1 0];"
                " [te,tes]=timingError(x,y,'SymbolTime',1,"
                "'SymbolThresholds',[-0.5 0.5]);"
                " s=[size(tes,1) size(tes,2) numel(te)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [3, 3, 5])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (725, 1725, 2725):
            rng = random.Random(seed)
            for case in range(80):
                sps = rng.choice([2, 4, 8])
                nsym = rng.randint(8, 24)
                syms = [rng.choice([-1.0, 1.0])
                        for _ in range(nsym)]
                y = np.repeat(syms, sps)
                x = np.arange(len(y), dtype=float)
                w1, h = rng.uniform(0.05, 0.5), \
                    rng.uniform(0.01, 0.1)
                N = rng.choice([2, 4])
                P = np.array([rng.uniform(-0.2, 1.0)
                              for _ in range(4 * N)])
                P = P * np.exp(-np.arange(4 * N) / N)
                src = (
                    f"x={lit(x)}; y={lit(y)};"
                    f" eye=eyeDiagramSI(y,'SymbolTime',{sps},"
                    f"'SampleInterval',1,"
                    f"'SymbolThresholds',0);"
                    f" [te,tes]=timingError(x,y,"
                    f"'SymbolTime',{sps},"
                    f"'SymbolThresholds',0);"
                    f" J=jitter(x,y,'SymbolTime',{sps},"
                    f"'SymbolThresholds',0);"
                    f" [S,VH,TH]=pulse2stateye("
                    f"{lit(P)}.','{N}',2);"
                    f" m=eyeMaskRectangle({w1!r},{h!r});"
                    f" s=[eyeHeight(eye) eyeAmplitude(eye) "
                    f"sum(sum(S)) m.w1 m.h J.TJpkpk];")
                src = src.replace(f"'{N}'", str(N))
                e = env(src)
                got = get(e).ravel()
                want = np.array([2.0, 2.0, float(N), w1, h,
                                 got[5]])
                elements += len(want)
                if not np.allclose(got, want, atol=1e-9):
                    mismatches += 1
                    if mismatches <= 3:
                        print("mismatch", seed, case, got,
                              want)
                # TJpkpk bounded by symbol time
                elements += 1
                if not got[5] <= sps:
                    mismatches += 1
                cases += 1
        print(f"compat725 cases={cases} "
              f"elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 200)

    # ---- remainders (documented ideal, currently failing) ----
    @unittest.expectedFailure
    def test_r_bare_eyediagramsi(self):
        e = env("eye=eyeDiagramSI; s=eye.SymbolTime;")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_r_bare_eyemask(self):
        e = env("m=eyeMask; s=class(m);")
        self.assertEqual(e["s"], "eyeMask")

    @unittest.expectedFailure
    def test_r_serdes_package(self):
        e = env("c=serdes.CTLE; s=c.Mode;")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_r_sparameterchannel(self):
        self.assertIn("SParameterChannel", mr.BUILTINS)

    @unittest.expectedFailure
    def test_r_eyemaskfromfile(self):
        self.assertIn("eyeMaskFromFile", mr.BUILTINS)

    @unittest.expectedFailure
    def test_r_exact_eyemask_properties(self):
        # documented property list has no Width alias
        e = env("p=properties('eyeMask'); s=p;")
        names = [c for row in e["s"].data for c in row]
        self.assertNotIn("Width", names)

    @unittest.expectedFailure
    def test_r_eye_callable_step(self):
        # documented System-object call eye(data)
        e = env("eye=eyeDiagramSI();"
                " eye([-1 -1 1 1]); s=eyeHeight(eye);")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_r_methods_eyemask(self):
        e = env("s=methods(eyeMaskRectangle(0.2,0.02));")
        self.assertGreater(len(e["s"].data), 0)


if __name__ == "__main__":
    unittest.main()
