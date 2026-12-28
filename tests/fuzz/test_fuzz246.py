#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 246 guard: control-system family.

Witness: fuzz_246.py -- 9,102 seeded cases
(seeds 246246/2718/42) vs SciPy + documented MathWorks
contract, 3,300 mismatches before ext_fuzz246.py,
2,925 after ext_fuzz246, 1,879 after ext_compat246 (pidstd/piddata/pidstddata/hasdelay/
totaldelay/hankelsv/get/set/ss2ss/dss registered there;
every remaining mismatch is a defect in mr.py or an
earlier ext module, catalogued D1-D14 in ext_fuzz246.py).
TestControlGreen pins exact behaviour incl. the new
names; TestCoreDefects246 encodes the documented
behaviour per defect class (red until patched)."""
import math
import unittest

import numpy as np
from scipy import linalg, signal

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


class TestControlGreen(unittest.TestCase):
    def test_construction_and_data(self):
        np.testing.assert_allclose(
            val("sys=series(tf(1,[1 1]),tf(2,[1 2]));"
                "x=[sys.Numerator sys.Denominator];"),
            [[2, 1, 3, 2]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=feedback(tf(1,[1 0]),tf(1,[1 1]));"
                "x=[sys.Numerator sys.Denominator];"),
            [[1, 1, 1, 1, 1]], atol=1e-12)
        np.testing.assert_allclose(
            val("[z,p,k]=zpkdata(tf([2 2],[1 3 2]),'v');"
                "x=[sort(z)' sort(p)' k];"),
            [[-1, -2, -1, 2]], atol=1e-12)
        np.testing.assert_allclose(
            val("x=[dcgain(tf(2,[1 1])) order(tf(1,[1 2 1]))"
                " isstable(tf(1,[1 -1]))];"),
            [[2, 2, 0]], atol=1e-12)

    def test_frequency_and_time_continuous(self):
        w = np.array([0.0, 1.0, 10.0])
        h = 1 / (1 + 1j * w)
        np.testing.assert_allclose(
            val("[m,p,ww]=bode(tf(1,[1 1]),[0 1 10]);"
                "x=[m' p'];"),
            [np.r_[np.abs(h), np.degrees(np.angle(h))]],
            atol=1e-12)
        np.testing.assert_allclose(
            val("[y,t]=step(tf(1,[1 1]),[0 1 2]); x=y';"),
            [[0, 1 - np.exp(-1), 1 - np.exp(-2)]], atol=1e-12)
        np.testing.assert_allclose(
            val("[y,t]=lsim(tf(1,[1 1]),[0 1 2],[0 1 2]); x=y';"),
            [[0, np.exp(-1), 1 + np.exp(-2)]], atol=1e-12)
        h = 1 / (np.exp(0.1j) - 0.5)
        np.testing.assert_allclose(
            val("x=[real(freqresp(tf([1],[1 -0.5],0.1),1))"
                " imag(freqresp(tf([1],[1 -0.5],0.1),1))];"),
            [[h.real, h.imag]], atol=1e-12)

    def test_c2d_d2c_minreal_damp(self):
        dn, dd, _ = signal.cont2discrete(([1], [1, 1]), 0.1,
                                         method="zoh")
        np.testing.assert_allclose(
            val("sys=c2d(tf(1,[1 1]),0.1);"
                "x=[sys.Numerator sys.Denominator sys.Ts];"),
            [np.r_[dn.ravel(), dd.ravel(), 0.1]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=minreal(tf([1 1],[1 3 2]));"
                "x=[sys.Numerator sys.Denominator];"),
            [[1, 1, 2]], atol=1e-12)
        np.testing.assert_allclose(
            val("[wn,z,p]=damp(tf(1,[1 2 5])); x=[wn' z'];"),
            [[np.sqrt(5), np.sqrt(5), 1 / np.sqrt(5),
              1 / np.sqrt(5)]], atol=1e-12)

    def test_design_matrix_forms(self):
        A = np.array([[-1.0, 1.0], [0.0, -2.0]])
        B = np.array([[1.0], [1.0]])
        P = linalg.solve_continuous_are(A, B, np.eye(2),
                                        np.array([[1.0]]))
        np.testing.assert_allclose(
            val("x=lqr([-1 1;0 -2],[1;1],eye(2),1);"),
            B.T @ P, atol=1e-10)
        np.testing.assert_allclose(
            val("x=place([-1 1;0 -2],[1;1],[-3 -4]);"),
            [[3, 1]], atol=1e-10)

    def test_new_names_pid_family(self):
        # pidstd(2,4,0.5,10): Kp=2 Ti=4 Td=0.5 N=10 ->
        # Ki=0.5 Kd=1 Tf=0.05; num/den from parallel form
        np.testing.assert_allclose(
            val("sys=pidstd(2,4,0.5,10);"
                "x=[sys.Numerator sys.Denominator];"),
            [[1.1, 2.025, 0.5, 0.05, 1, 0]], atol=1e-12)
        np.testing.assert_allclose(
            val("[a,b,c,d,e]=piddata(pidstd(2,4,0.5,10));"
                "x=[a b c d e];"),
            [[2, 0.5, 1, 0.05, 0]], atol=1e-12)
        np.testing.assert_allclose(
            val("[a,b,c,d,e]=pidstddata(pid(2,0.5,1,0.05));"
                "x=[a b c d e];"),
            [[2, 4, 0.5, 10, 0]], atol=1e-12)
        np.testing.assert_allclose(
            val("[a,b,c,d]=piddata(pid(1,2,3,0.5));"
                "x=[a b c d];"), [[1, 2, 3, 0.5]], atol=1e-12)

    def test_new_names_delay_hankel_get_set(self):
        np.testing.assert_allclose(
            val("x=[hasdelay(tf(1,[1 1]))"
                " totaldelay(tf(1,[1 1]))];"), [[0, 0]],
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=hankelsv(ss(-1,1,1,0));"), [[0.5]],
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=get(tf(1,[1 1],0.1),'Ts');"), [[0.1]],
            atol=1e-12)
        np.testing.assert_allclose(
            val("sys=set(tf(1,[1 1]),'Ts',0.1); x=sys.Ts;"),
            [[0.1]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=ss2ss(ss([-1 1;0 -2],[1;1],[1 0],0),"
                "[1 1;0 1]); x=[sys.A(:)' sys.B' sys.C];"),
            [[-1, 0, 0, -2, 2, 1, 1, -1]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=dss(-2,2,1,0,2);"
                "x=[sys.Numerator sys.Denominator sys.E];"),
            [[1, 1, 1, 2]], atol=1e-12)


class TestCoreDefects246(unittest.TestCase):
    """Documented behaviour; red until mr.py / earlier ext
    modules are patched (D1-D14 in ext_fuzz246.py)."""

    def test_d1_discrete_ignored(self):  # closed step 333
        np.testing.assert_allclose(
            val("[y,t]=step(tf([0.0952],[1 -0.9048],0.1),"
                "[0 0.1 0.2]); x=y';"),
            [[0, 0.0952, 0.0952 * 1.9048]], atol=1e-10)
        h = 1 / (np.exp(1j * np.array([0.0, 0.1])) - 0.5)
        np.testing.assert_allclose(
            val("[m,p,w]=bode(tf([1],[1 -0.5],0.1),[0 1]);"
                "x=[m' p'];"),
            [np.r_[np.abs(h), np.degrees(np.angle(h))]],
            atol=1e-10)
        np.testing.assert_allclose(
            val("[wn,z,p]=damp(tf([1],[1 -0.5],0.1));"
                "x=[wn' z'];"),
            [[np.log(2) / 0.1, 1.0]], atol=1e-10)

    def test_d2_margin_nan_and_data_form(self):
        got = val("[a,b,c,d]=margin(tf(1,[1 1])); x=[a b c d];")
        self.assertTrue(np.isinf(got[0, 0])
                        and np.isinf(got[0, 1])
                        and np.isnan(got[0, 2])
                        and np.isnan(got[0, 3]))
        np.testing.assert_allclose(
            val("[a,b,c,d]=margin(tf(10,[1 3 3 1]));"
                "x=[a b c d];"),
            [[0.8, -7.0326, np.sqrt(3), 1.90829474]],
            atol=1e-6)

    def test_d3_operators(self):  # closed step 333
        np.testing.assert_allclose(
            val("sys=tf(1,[1 1])*tf(2,[1 2]);"
                "x=[sys.Numerator sys.Denominator];"),
            [[2, 1, 3, 2]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=-tf(1,[1 1]); x=sys.Numerator;"),
            [[-1]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=inv(tf([1 2],[1 3 2]));"
                "x=[sys.Numerator sys.Denominator];"),
            [[1, 3, 2, 1, 2]], atol=1e-12)

    def test_d4_stepinfo_lsiminfo_settling(self):  # closed step 333
        np.testing.assert_allclose(
            val("s=stepinfo([0 0.5 0.9 1],[0 1 2 3]);"
                "x=s.SettlingTime;"), [[2.8]], atol=1e-12)
        np.testing.assert_allclose(
            val("s=lsiminfo([0 0.5 0.9 1],[0 1 2 3]);"
                "x=s.SettlingTime;"), [[2.8]], atol=1e-12)
        np.testing.assert_allclose(
            val("s=stepinfo([0 1.2 1],[0 1 2],1);"
                "x=s.Overshoot;"), [[20]], atol=1e-12)

    def test_d5_c2d_prewarp_matched(self):
        np.testing.assert_allclose(
            val("sys=c2d(tf(1,[1 1]),0.1,'matched');"
                "x=[sys.Numerator sys.Denominator];"),
            [[0.5 * (1 - np.exp(-0.1)), 0.5 * (1 - np.exp(-0.1)),
              1, -np.exp(-0.1)]], atol=1e-10)
        c = 1 / np.tan(0.05)
        np.testing.assert_allclose(
            val("sys=c2d(tf(1,[1 1]),0.1,'prewarp',1);"
                "x=[sys.Numerator sys.Denominator];"),
            [[1 / (c + 1), 1 / (c + 1), 1, (1 - c) / (1 + c)]],
            atol=1e-10)

    def test_d6_ctor_forms(self):  # closed step 333
        np.testing.assert_allclose(
            val("s=tf('s'); x=[s.Numerator s.Denominator];"),
            [[1, 0, 1]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=tf([1 0],1);"
                "x=[sys.Numerator sys.Denominator];"),
            [[1, 0, 1]], atol=1e-12)
        np.testing.assert_allclose(
            val("sys=tf(1,[1 1],-1); x=sys.Ts;"), [[-1]],
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=totaldelay(tf(1,[1 1],'InputDelay',2));"),
            [[2]], atol=1e-12)

    def test_d7_overloads_norm_bandwidth_gram(self):
        np.testing.assert_allclose(
            val("x=norm(tf(1,[1 1]),inf);"), [[1]], atol=1e-10)
        np.testing.assert_allclose(
            val("x=norm(tf(1,[1 1]),2);"),
            [[1 / np.sqrt(2)]], atol=1e-10)
        np.testing.assert_allclose(
            val("x=bandwidth(tf(1,[1 1]));"),
            [[math.sqrt(10 ** 0.3 - 1)]], atol=1e-10)
        np.testing.assert_allclose(
            val("x=gram(ss(-1,1,1,0),'c');"), [[0.5]],
            atol=1e-12)

    def test_d8_step_forms_options(self):  # closed step 333
        got = val("[y,t]=step(tf(1,[1 1]),5); x=[t(end) y(end)];")
        np.testing.assert_allclose(
            got, [[5, 1 - np.exp(-5)]], atol=1e-6)
        np.testing.assert_allclose(
            val("[y,t,xs]=step(ss(-1,1,1,0),[0 1]); x=xs';"),
            [[0, 1 - np.exp(-1)]], atol=1e-12)

    def test_d9_design_sys_forms(self):  # closed step 333
        np.testing.assert_allclose(
            val("x=lqr(ss(-1,1,1,0),1,1);"),
            [[np.sqrt(2) - 1]], atol=1e-12)

    def test_d10_gensig(self):
        np.testing.assert_allclose(
            val("[u,t]=gensig('square',2,4,0.5); x=u';"),
            [[0, 0, 1, 1, 0, 0, 1, 1, 0]], atol=1e-12)
        np.testing.assert_allclose(
            val("[u,t]=gensig('pulse',1.7,4,0.25); x=u';"),
            [[1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0,
              0]], atol=1e-12)

    def test_d11_getpeakgain_inf(self):
        got = val("[g,f]=getPeakGain(tf([5 1],[1 1])); x=[g f];")
        self.assertEqual(got[0, 0], 5.0)
        self.assertTrue(np.isinf(got[0, 1]))


if __name__ == "__main__":
    unittest.main()
