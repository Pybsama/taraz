#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 501 Phased Array defect closures (Lane 1).

Closes D7 (sensorsig, spsmooth, az2broadside, broadside2az,
arrayfactor, iaadoa, gccphat built; iaadoa scan/iteration
defaults and gccphat R scaling are undocumented guesses, see
compat501-fa.md).  Half-closes D1 (digitalFilter object,
phasedelay third struct output and no-output plot; struct
fields inferred from the freqz family, object struct-backed),
D4 (forward-backward covariance S + J*conj(S)*J is documented
and the documented correlated-source aictest/mdltest examples
reproduce 1 -> 2 with 'fb' through sensorsig; the fb cost
penalty variant stays unverified), D6 (quantization ties away
from zero per the documented MATLAB round convention; MVDR
magnitude preservation inferred) and D8 (indefinite
cov/R/ncov/scov rejected; singular positive-semidefinite
matrices still accepted although some pages say
positive-definite).  D2 (DOA order/spec orientation), D3
(MUSIC spectrum scale) and D5 (ESPRIT RowWeighting scheme)
stay pinned in test_fuzz498.py: no documented rule exists.
"""
import unittest

import numpy as np

import mr

NEW = ("digitalFilter sensorsig spsmooth az2broadside "
       "broadside2az arrayfactor iaadoa gccphat").split()
OVERRIDDEN = ("steervec cbfweights mvdrweights lcmvweights "
              "sensorcov musicdoa espritdoa rootmusicdoa "
              "phasedelay class isa").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=complex)


class TestCompat501(unittest.TestCase):
    def test_exist_new_and_overridden(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW + OVERRIDDEN))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0]
             for i in range(len(NEW + OVERRIDDEN))],
            [5] * len(NEW + OVERRIDDEN))

    def test_d1_digital_filter_and_phasedelay(self):
        e = env("d=digitalFilter([1 0.5],[1 -0.2]);"
                "c=class(d);t=isa(d,'digitalFilter');"
                "f=isa(d,'double');num=d.Numerator;"
                "[phi,w,s]=phasedelay(d,8);"
                "[phi2,w2]=phasedelay([1 0.5],[1 -0.2],8);"
                "d2=digitalFilter([1 1],1,'SampleRate',8000);"
                "[phi3,fr]=phasedelay(d2,4);"
                "[phi4,w4,s4]=phasedelay([1 1],1,[0 0.5 1]);")
        self.assertEqual(e["c"], "digitalFilter")
        self.assertTrue(bool(np.asarray(e["t"]).ravel()[0]))
        self.assertFalse(bool(np.asarray(e["f"]).ravel()[0]))
        np.testing.assert_allclose(np.real(arr(e, "num")),
                                   [[1, 0.5]])
        np.testing.assert_allclose(arr(e, "phi"),
                                   arr(e, "phi2"))
        self.assertEqual(arr(e, "phi").shape, (8, 1))
        # SampleRate on the object gives Hz frequencies
        np.testing.assert_allclose(
            np.real(arr(e, "fr")).ravel(),
            [0, 1000, 2000, 3000])
        np.testing.assert_allclose(
            np.real(arr(e, "w4")).ravel(), [0, 0.5, 1])
        s = e["s"].data[0][0]
        self.assertEqual(s["plot"], "phasedelay")
        self.assertEqual(s["yunits"], "samples")
        # no-output form plots instead of returning phi
        r = mr.run_source("phasedelay([1 1],1,8);")
        self.assertTrue(any("Phase Delay" in line
                            for line in r.output))
        # phasedelay(b,w) is not a documented syntax: the
        # second argument is the denominator a
        e2 = env("[phi,w]=phasedelay([1 1],[1 0.5],4);"
                 "[phi2,w2]=phasedelay([1 1],[],4);")
        self.assertEqual(arr(e2, "phi").shape, (4, 1))
        np.testing.assert_allclose(
            np.real(arr(e2, "phi2")), 0.5 * np.ones((4, 1)))

    def test_d4_fb_documented_examples(self):
        # MathWorks aictest/mdltest examples, reproduced
        # through sensorsig; MATLAB's RNG stream differs, so
        # the documented outcomes (not samples) are pinned
        # at a fixed Taraz seed
        e = env("rng(42);pos=(0:9)*0.5;"
                "x=sensorsig(pos,300,[0 -25],db2pow(-5));"
                "a=aictest(x);m=mdltest(x);"
                "rng(42);"
                "y=sensorsig(pos,300,[0 10],db2pow(-10),"
                "[1 .5]'*[1 .5]);"
                "a1=aictest(y);a2=aictest(y,'fb');"
                "m1=mdltest(y);m2=mdltest(y,'fb');")
        for k, want in (("a", 2), ("m", 2), ("a1", 1),
                        ("a2", 2), ("m1", 1), ("m2", 2)):
            self.assertEqual(arr(e, k)[0, 0], want, k)

    def test_d6_quantization_tie(self):
        e = env("sv=steervec([0 0.25],30,2);x=angle(sv(2));"
                "sv2=steervec([0 -0.25],30,2);"
                "x2=angle(sv2(2));"
                "w=mvdrweights([0 0.5],30,eye(2),2);"
                "w0=mvdrweights([0 0.5],30,eye(2));")
        self.assertAlmostEqual(
            float(np.real(arr(e, "x"))[0, 0]), np.pi / 2)
        self.assertAlmostEqual(
            float(np.real(arr(e, "x2"))[0, 0]), -np.pi / 2)
        # quantized MVDR weights keep their magnitudes
        np.testing.assert_allclose(np.abs(arr(e, "w")),
                                   np.abs(arr(e, "w0")))

    def test_d7_sensorsig(self):
        # documented URA example: abs(rt) diagonal
        e = env("rng(7);pos=[0 0 0.5 0.5;0 0.5 0 0.5];"
                "[x,rt,r]=sensorsig(pos,100,[30 60;10 20],"
                "db2pow([-9 -10 -10 -11]));"
                "rng(7);x2=sensorsig(pos,100,[30 60;10 20],"
                "db2pow([-9 -10 -10 -11]));d=max(abs(x-x2));")
        self.assertEqual(arr(e, "x").shape, (100, 4))
        np.testing.assert_allclose(
            np.round(np.abs(np.diag(arr(e, "rt"))), 4),
            [2.1259, 2.1000, 2.1000, 2.0794], atol=5e-5)
        self.assertEqual(float(np.real(arr(e, "d"))[0, 0]), 0)
        # sample covariance tracks the theoretical one
        np.testing.assert_allclose(
            np.diag(arr(e, "r")), np.diag(arr(e, "rt")),
            rtol=0.35)

    def test_d7_spsmooth_documented_example(self):
        e = env("pos=(0:9)*0.5;ac=[1 1/5];"
                "R=sensorcov(pos,[0 -25],db2pow(-5),ac'*ac);"
                "RSM=spsmooth(R,2);d=rootmusicdoa(RSM,2);"
                "RFB=spsmooth(R,2,'fb');")
        self.assertEqual(arr(e, "RSM").shape, (9, 9))
        np.testing.assert_allclose(
            np.sort(np.real(arr(e, "d"))), [[-25, 0]],
            atol=1e-6)
        self.assertEqual(arr(e, "RFB").shape, (9, 9))

    def test_d7_broadside_conversions(self):
        # documented examples
        e = env("a=az2broadside(45);b=az2broadside(45,45);"
                "c=broadside2az(45);d=broadside2az(45,20);"
                "v=az2broadside([0 30 60],[10 20 30]);"
                "back=broadside2az(v,[10 20 30]);")
        self.assertAlmostEqual(arr(e, "a")[0, 0], 45)
        self.assertAlmostEqual(arr(e, "b")[0, 0], 30)
        self.assertAlmostEqual(arr(e, "c")[0, 0], 45)
        self.assertAlmostEqual(arr(e, "d")[0, 0], 48.8063,
                               places=4)
        np.testing.assert_allclose(
            np.real(arr(e, "back")), [[0, 30, 60]],
            atol=1e-9)

    def test_d7_arrayfactor(self):
        e = env("pos=(0:7)*0.4;ang=-90:90;"
                "w=steervec(pos,[-30 0 30]);"
                "af=arrayfactor(pos,ang,w);"
                "[mx,ix]=max(abs(af),[],2);"
                "af0=arrayfactor(pos,ang);")
        self.assertEqual(arr(e, "af").shape, (3, 181))
        # steered patterns peak at their steering angles
        np.testing.assert_allclose(
            np.real(arr(e, "ix")).ravel() - 91,
            [-30, 0, 30])
        self.assertEqual(arr(e, "af0").shape, (1, 181))

    def test_d7_iaadoa(self):
        e = env("rng(1);pos=(0:19)*0.5;"
                "x=sensorsig(pos,1,[0 -25 45 60],0);"
                "[a,spec,azs,els]=iaadoa(x,pos,"
                "'NumSignals',4);")
        self.assertEqual(arr(e, "a").shape, (2, 4))
        np.testing.assert_allclose(
            np.sort(np.real(arr(e, "a"))[0]),
            [-25, 0, 45, 60], atol=1)
        np.testing.assert_allclose(
            np.real(arr(e, "a"))[1], np.zeros(4))
        self.assertEqual(arr(e, "spec").shape, (1, 181))
        self.assertEqual(arr(e, "azs").shape, (1, 181))

    def test_d7_gccphat(self):
        # documented delay patterns
        e = env("rng(2);ref=randn(200,1);"
                "s1=[zeros(5,1);ref(1:end-5)];"
                "s2=[zeros(25,1);ref(1:end-25)];"
                "tau=gccphat([s1 s2],ref);"
                "a=[ref(7:end);zeros(6,1)];"
                "b=[zeros(10,1);ref(1:end-10)];"
                "tau2=gccphat([ref a b]);"
                "[t3,R,lag]=gccphat(s1,ref,1000);")
        np.testing.assert_allclose(
            np.real(arr(e, "tau")), [[5, 25]])
        np.testing.assert_allclose(
            np.real(arr(e, "tau2")),
            [[0, -6, 10, 6, 0, 16, -10, -16, 0]])
        self.assertAlmostEqual(arr(e, "t3")[0, 0], 0.005)
        self.assertEqual(arr(e, "R").shape, (399, 1))
        self.assertEqual(arr(e, "lag").shape, (399, 1))

    def test_d8_indefinite_rejected(self):
        for src in (
                "a=musicdoa(diag([1 1 -1 1]),1);",
                "a=espritdoa(diag([1 1 -1 1]),1);",
                "a=rootmusicdoa(diag([1 1 -1 1]),1);",
                "w=mvdrweights([0 0.5],30,diag([1 -1]));",
                "w=lcmvweights([1;1],1,diag([1 -1]));",
                "R=spsmooth(diag([1 1 -1 1]),2);",
                "x=sensorcov([0 0.5],30,diag([1 -1]));",
                "x=sensorcov([0 0.5],[30 60],0,"
                "diag([1 -1]));",
                "x=sensorsig([0 0.5],10,30,diag([1 -1]));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)
        # singular positive-semidefinite stays accepted:
        # exact covariance and rank-1 scov from the examples
        e = env("R=sensorcov((0:9)*0.5,[0 -25],0,"
                "[1 .5]'*[1 .5]);d=musicdoa(R,1);")
        self.assertEqual(arr(e, "d").shape, (1, 1))

    def test_invalid_new_names(self):
        for src in (
                "x=sensorsig([0 0.5],0,30);",
                "x=sensorsig([0 0.5],10,30,-1);",
                "R=spsmooth(eye(4),4);",
                "R=spsmooth(eye(4),2,'xx');",
                "b=az2broadside(200);",
                "b=az2broadside(45,100);",
                "a=arrayfactor([0 0.5],30,ones(3,1));",
                "a=iaadoa(ones(5,4),[0 0.5 1 1.5],"
                "'NumSignals',4);",
                "a=iaadoa(ones(5,4),[0 0.5 1 1.5],"
                "'Tolerance',2);",
                "t=gccphat(ones(10,2),ones(9,1));",
                "t=gccphat(ones(10,1),ones(10,1),-1);",
                "d=digitalFilter([1 0.5],1,'SampleRate',-1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_help_examples(self):
        for name in NEW + OVERRIDDEN:
            help_text = mr.BUILTIN_HELP.get(name, "")
            examples = [line.split("مثال:", 1)[1].strip()
                        for line in help_text.splitlines()
                        if "مثال:" in line]
            self.assertTrue(examples, name)
            env(examples[0])


if __name__ == "__main__":
    unittest.main()
