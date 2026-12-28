#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 330 guard: control systems family.

Witness: fuzz330_scratch.py -- seeds 330330/2718/42 vs
scipy.signal references and closed-form documented MathWorks
contracts; 3469 mismatches / 36465 elements before
ext_fuzz330, 3122 / 36465 after (the nine missing documented
names added there, 347 elements).  The catalogued core
defects D1-D13 in fuzz330-fa.md were closed at step 333 by
ext_compat333; the pins below are plain tests now.  Four
catalogue claims were rejected against documented contracts
and corrected here: D1 numerator of G+H is [3 4] (the pin
said [1 4 3]), D6 Pm is -51.83 (factor phase -231.83 at the
gain crossover; the pin's 12.3 would imply a stable loop,
Routh says unstable), D10 pade of a delay-free system is
the system itself, D11 PeakTime is finite, D7 bandwidth(-6) is the
literal 10^(-6/20) drop (sqrt(10^0.6-1), not sqrt(3)),
D12 gensig
square starts at 0.
"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


class TestControlGreen330(unittest.TestCase):
    # ---------------------------------------------------- new names
    def test_new_filt(self):
        e = env("G=filt([1 2],[1 0.5],0.1); [n,d]=tfdata(G,'v');"
                "x=dcgain(G); t=G.Ts;")
        np.testing.assert_array_equal(e['n'], [[1, 2]])
        np.testing.assert_array_equal(e['d'], [[1, 0.5]])
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]), 2.0)
        # shorter numerator pads with trailing zeros in z
        e = env("G=filt([1],[1 0.5 0.25],0.1); [n,d]=tfdata(G,'v');")
        np.testing.assert_array_equal(e['n'], [[1, 0, 0]])
        with self.assertRaises(mr.EvalError):
            env("G=filt([1],[1],-0.1);")

    def test_new_get_gain_crossover(self):
        x = val("x=getGainCrossover(tf(10,[1 1]));")
        self.assertAlmostEqual(x[0, 0], math.sqrt(99), places=6)
        x = val("x=getGainCrossover(tf(10,[1 1]),2);")
        self.assertAlmostEqual(x[0, 0], math.sqrt(24), places=6)
        x = val("x=getGainCrossover(tf(0.5,[1 1]));")
        self.assertEqual(x.size, 0)

    def test_new_rss_drss(self):
        for src, ts in [("G=rss(3,2,1);", 0.0),
                        ("G=drss(3,2,1);", 1.0)]:
            e = env(src + "o=order(G); t=G.Ts;")
            self.assertEqual(float(np.asarray(e['o']).ravel()[0]), 3)
            self.assertEqual(float(np.asarray(e['t']).ravel()[0]), ts)
            A = np.asarray(e['G'].data[0][0]['A'], float)
            ev = np.linalg.eigvals(A)
            if ts == 0:
                self.assertTrue(np.all(np.real(ev) < 0))
            else:
                self.assertTrue(np.all(np.abs(ev) < 1))
        with self.assertRaises(mr.EvalError):
            env("G=rss(0);")

    def test_new_prescale_normcov(self):
        e = env("G=ss([-100 0;0 -0.01],[1;1],[1 1],0);"
                "Gs=prescale(G); x=dcgain(G); y=dcgain(Gs);")
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               float(np.asarray(e['y']).ravel()[0]),
                               places=7)
        e = env("[n,h]=normcov(ss(-1,1,1,0),1);")
        self.assertAlmostEqual(float(np.asarray(e['n']).ravel()[0]),
                               math.sqrt(0.5), places=9)
        self.assertAlmostEqual(float(np.asarray(e['h']).ravel()[0]),
                               math.sqrt(0.5), places=9)
        # feedthrough adds D W D' to the covariance norm only
        e = env("[n,h]=normcov(ss(-1,1,1,2),1);")
        self.assertAlmostEqual(float(np.asarray(e['n']).ravel()[0]),
                               math.sqrt(4.5), places=9)
        self.assertAlmostEqual(float(np.asarray(e['h']).ravel()[0]),
                               math.sqrt(0.5), places=9)
        with self.assertRaises(mr.EvalError):
            env("[n,h]=normcov(ss(-1,1,1,0),-1);")

    def test_new_options(self):
        e = env("o=c2dOptions('Method','tustin',"
                "'PrewarpFrequency',2); x=o.PrewarpFrequency;")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 2)
        e = env("o=stepDataOptions('StepAmplitude',2,"
                "'InputOffset',1); x=o.StepAmplitude;"
                "y=o.InputOffset;")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 2)
        self.assertEqual(float(np.asarray(e['y']).ravel()[0]), 1)
        e = env("o=impulseDataOptions('InputOffset',1);"
                "x=o.InputOffset;")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 1)
        for bad in ("o=c2dOptions('Method','nosuch');",
                    "o=stepDataOptions('Nosuch',1);"):
            with self.assertRaises(mr.EvalError):
                env(bad)

    # ------------------------------------------------- clean families
    def test_clean_construct_interconnect(self):
        e = env("G=tf([1],[1 1]); H=tf([1],[1 2]);"
                "T=feedback(G,H); [n,d]=tfdata(T,'v'); x=dcgain(T);")
        np.testing.assert_array_equal(e['n'], [[1, 2]])
        np.testing.assert_array_equal(e['d'], [[1, 3, 3]])
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               2 / 3, places=12)
        e = env("G=zpk([-1],[-2 -3],5); x=dcgain(G); p=pole(G);")
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               5 / 6, places=12)
        np.testing.assert_array_equal(
            np.sort(np.asarray(e['p'], float).ravel()), [-3, -2])
        e = env("G=minreal(tf([1 1],[1 2 1])); [n,d]=tfdata(G,'v');")
        np.testing.assert_array_equal(e['n'], [[1]])
        np.testing.assert_array_equal(e['d'], [[1, 1]])

    def test_clean_time_freq(self):
        e = env("G=tf([1],[1 1]); [y,t]=step(G,0:0.5:2);")
        np.testing.assert_allclose(
            np.asarray(e['y'], float).ravel(),
            1 - np.exp(-np.arange(0, 2.01, 0.5)), atol=1e-9)
        e = env("G=tf([1],[1 1]); [mag,phase,w]=bode(G,[0.1 1 10]);")
        np.testing.assert_allclose(
            np.asarray(e['phase'], float).ravel(),
            -np.degrees(np.arctan([0.1, 1, 10])), atol=1e-9)
        e = env("[Gm,Pm,Wcg,Wcp]=margin(tf(1,[1 1 0]));")
        self.assertAlmostEqual(float(np.asarray(e['Pm']).ravel()[0]),
                               51.8273, places=3)
        e = env("G=tf([1],[1 1]); Gd=c2d(G,0.1,'zoh');"
                "x=dcgain(Gd);")
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               1.0, places=9)

    def test_clean_design_pid(self):
        e = env("[K,S,e]=lqr([-1],[1],1,1);")
        self.assertAlmostEqual(float(np.asarray(e['K']).ravel()[0]),
                               math.sqrt(2) - 1, places=9)
        e = env("K=place([-1 0;0 -2],[1;1],[-3 -4]);")
        np.testing.assert_allclose(e['K'], [[6, -2]], atol=1e-12)
        e = env("C=pid(1,2,3,10); [kp,ki,kd,tf_]=piddata(C);"
                "[n,d]=tfdata(C,'v');")
        np.testing.assert_array_equal(e['n'], [[13, 21, 2]])
        np.testing.assert_array_equal(e['d'], [[10, 1, 0]])
        e = env("C=pidstd(2,0.5,0.1); [n,d]=tfdata(C,'v');")
        np.testing.assert_allclose(e['n'], [[0.22, 2.04, 4]],
                                   atol=1e-12)


class TestControlDefects330(unittest.TestCase):
    """D1-D13 in fuzz330-fa.md; each asserts documented behaviour."""

    def test_d1_operators_and_forms(self):
        e = env("G=tf([1],[1 1]); H=tf([2],[1 2]); T=G+H;"
                "[n,d]=tfdata(T,'v');")
        np.testing.assert_array_equal(e['n'], [[3, 4]])
        e = env("s=tf('s'); G=1/(s+1); x=dcgain(G);")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 1)
        e = env("G=tf([1 0 0],[1 1]); x=isproper(G);")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 0)

    def test_d2_mimo(self):
        e = env("G=ss([-1 0;0 -2],[1 0;0 1],[1 0;0 1],"
                "[0 0;0 0]); x=dcgain(G); [ny,nu]=size(G);")
        np.testing.assert_allclose(e['x'], np.diag([1, 0.5]))
        self.assertEqual(float(np.asarray(e['ny']).ravel()[0]), 2)

    def test_d3_discrete_time(self):
        e = env("G=tf([0.5],[1 -0.5],0.5); [y,t]=step(G,0:0.5:2);")
        np.testing.assert_allclose(
            np.asarray(e['y'], float).ravel(),
            [0, 0.5, 0.75, 0.875, 0.9375], atol=1e-12)

    def test_d4_time_forms(self):
        e = env("G=tf([1],[1 1]); [y,t]=step(G,2);")
        self.assertAlmostEqual(
            float(np.asarray(e['t'], float).ravel()[-1]), 2.0)
        e = env("G=ss(-1,1,1,0); [y,t,x]=step(G,0:0.5:2);")
        np.testing.assert_allclose(
            np.asarray(e['x'], float).ravel(),
            1 - np.exp(-np.arange(0, 2.01, 0.5)), atol=1e-9)

    def test_d5_discrete_freq(self):
        e = env("G=tf([0.5],[1 -0.5],0.5);"
                "[mag,phase,w]=bode(G,0.1);")
        z = np.exp(0.05j)
        self.assertAlmostEqual(
            float(np.asarray(e['mag']).ravel()[0]),
            abs(0.5 / (z - 0.5)), places=9)

    def test_d6_phase_wrap(self):
        e = env("[Gm,Pm,Wcg,Wcp]=margin(tf([1],[1 1 1 1]));")
        self.assertAlmostEqual(float(np.asarray(e['Pm']).ravel()[0]),
                               -51.8273, delta=0.01)
        e = env("[mag,phase,w]=bode(tf([1],[1 4 6 4 1]),[0.1 10]);")
        self.assertLess(float(np.asarray(e['phase']).ravel()[-1]),
                        -300)

    def test_d7_freq_args(self):
        x = val("x=bandwidth(tf([1],[1 1]),-6);")
        self.assertAlmostEqual(x[0, 0], math.sqrt(10 ** 0.6 - 1), places=6)
        x = val("x=evalfr(tf([1],[1 1]),inf);")
        self.assertEqual(x[0, 0], 0)

    def test_d8_sys_form_design(self):
        e = env("[K,S,e]=lqr(ss(-1,1,1,0),1,1);")
        self.assertAlmostEqual(float(np.asarray(e['K']).ravel()[0]),
                               math.sqrt(2) - 1, places=9)
        e = env("[kest,L,P]=kalman(ss(-1,1,1,0),1,1);")
        self.assertAlmostEqual(float(np.asarray(e['L']).ravel()[0]),
                               math.sqrt(2) - 1, places=9)

    def test_d9_pid_discrete_pidtune(self):
        e = env("C=pid(1,2,0,0,0.1); x=C.Ts;")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 0.1)
        e = env("C=pidtune(tf([1],[1 2 1]),'PID');"
                "[kp,ki,kd,tf_]=piddata(C);")
        self.assertNotEqual(float(np.asarray(e['kd']).ravel()[0]), 0)

    def test_d10_pade_sys_options(self):
        e = env("P=pade(tf([1],[1 1]),2); [n,d]=tfdata(P,'v');")
        np.testing.assert_array_equal(e['n'], [[1]])
        e = env("P=pade(tf([1],[1 1],'InputDelay',1),2);"
                "[n,d]=tfdata(P,'v'); x=totaldelay(P);")
        np.testing.assert_array_equal(e['n'], [[1, -6, 12]])
        np.testing.assert_array_equal(e['d'], [[1, 7, 18, 12]])
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 0)
        e = env("G=tf([1],[1 1]);"
                "Gd=c2d(G,0.1,c2dOptions('Method','tustin'));"
                "[n,d]=tfdata(Gd,'v');")
        np.testing.assert_allclose(
            e['n'], [[0.0476190476, 0.0476190476]], atol=1e-8)

    def test_d11_stepinfo(self):
        e = env("s=stepinfo(tf([1],[1 1])); x=s.PeakTime;"
                "y=s.Peak; z=s.Overshoot;")
        self.assertTrue(np.isfinite(
            float(np.asarray(e['x']).ravel()[0])))
        self.assertLessEqual(float(np.asarray(e['y']).ravel()[0]), 1)
        self.assertEqual(float(np.asarray(e['z']).ravel()[0]), 0)
        e = env("s=stepinfo([0 0.5 0.9 1],0:1:3,1); x=s.Peak;")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 1)

    def test_d12_gensig(self):
        e = env("[u,t]=gensig('square',4,10,0.3);")
        self.assertEqual(float(np.asarray(e['u']).ravel()[0]), 0)
        u = np.asarray(e['u'], float).ravel()
        self.assertTrue(set(np.unique(u)) <= {0.0, 1.0})
        e = env("[u,t]=gensig('pulse',4,10,0.1);")
        u = np.asarray(e['u'], float).ravel()
        self.assertEqual(int(np.sum(u != 0)), 3)

    def test_d13_invalid(self):
        with self.assertRaises(mr.EvalError):
            env("x=pole(1);")


if __name__ == '__main__':
    unittest.main()
