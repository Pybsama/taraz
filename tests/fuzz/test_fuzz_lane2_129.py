#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for Lane-2 filter-design fuzz (step 129).

Witness: fuzz_lane2_129.py, seeded differential fuzzing of
butter2 / cheby1 / freqz2 (ext_phase218_filters.py) against
independent SciPy recomputation. Before the fix: 2875 cases,
13 mismatches on each of seeds 129129 / 777 / 42, in two defect
classes (7 + 6 below). After the fix: 2875 cases, 0 mismatches
on all three seeds. Semantic differences counted separately,
not mismatches: analog [b,a] leading-zero padding of b (house
convention, core butter identical), magdb -6000 dB floor at
exact zeros vs MATLAB -Inf, z/p ordering. Tolerance artifacts
excluded with reasons recorded in the fuzz script: phase branch
cut (-pi vs +pi), ss2tf / (xI-A)^-1 ill-conditioning at extreme
scales with (A,B,C,D) bit-identical to SciPy.

Defects fixed in ext_phase218_filters.py:
1. freqz2 contradictory argument combinations were silently
   reinterpreted instead of rejected: freqz2(b,a,4,1000,2000)
   returned a 1-point response at f=2000 (n and fs discarded);
   freqz2(b,a,4,[0 1]) discarded n; 'whole' without n (or after
   a w vector) was ignored. MATLAB freqz rejects all of these.
2. Extreme designs leaked raw SciPy OverflowError instead of a
   deliberate Persian EvalError: butter2(100,0.999),
   butter2(2,1e308,'s'), cheby1(2,1e308,0.5) -- in [b,a],
   [z,p,k] and [A,B,C,D] forms alike.
"""
import unittest

import numpy as np
from scipy import signal

import mr


def env(src):
    return mr.run_source(src).env


class TestFilterAgreement(unittest.TestCase):
    """Fixed-seed regression subset: Taraz vs SciPy, must stay green."""

    def test_design_subset(self):
        rng = np.random.default_rng(129)
        for _ in range(12):
            n = int(rng.integers(1, 9))
            wn = float(rng.uniform(0.05, 0.95))
            rp = float(rng.uniform(0.1, 3))
            e = env(f"[b, a] = butter2({n}, {wn:.17g});"
                    f"[c, d] = cheby1({n}, {rp:.17g}, {wn:.17g});"
                    f"[z, p, k] = butter2({n}, {wn:.17g}, 'high');")
            b_e, a_e = signal.butter(n, wn)
            c_e, d_e = signal.cheby1(n, rp, wn)
            z_e, p_e, k_e = signal.butter(n, wn, btype="highpass",
                                          output="zpk")
            np.testing.assert_allclose(e["b"], [b_e], rtol=1e-10)
            np.testing.assert_allclose(e["a"], [a_e], rtol=1e-10)
            np.testing.assert_allclose(e["c"], [c_e], rtol=1e-10)
            np.testing.assert_allclose(e["d"], [d_e], rtol=1e-10)
            np.testing.assert_allclose(
                np.sort_complex(np.asarray(e["z"]).ravel()),
                np.sort_complex(z_e), atol=1e-10)
            np.testing.assert_allclose(
                np.sort_complex(np.asarray(e["p"]).ravel()),
                np.sort_complex(p_e), atol=1e-10)
            np.testing.assert_allclose(e["k"], [[k_e]], rtol=1e-10)

    def test_freqz2_forms(self):
        b, a = [0.2, 0.3, 0.2], [1.0, -0.5, 0.25]
        for src, kw in [
                ("[h, w] = freqz2([0.2 0.3 0.2], [1 -0.5 0.25], 64);",
                 dict(worN=64)),
                ("[h, w] = freqz2([0.2 0.3 0.2], [1 -0.5 0.25],"
                 " 64, 'whole');", dict(worN=64, whole=True)),
                ("[h, w] = freqz2([0.2 0.3 0.2], [1 -0.5 0.25],"
                 " 64, 'whole', 8000);",
                 dict(worN=64, whole=True, fs=8000)),
                ("[h, w] = freqz2([0.2 0.3 0.2], [1 -0.5 0.25],"
                 " [0 1000 4000], 8000);",
                 dict(worN=[0, 1000, 4000], fs=8000))]:
            e = env(src)
            w_e, h_e = signal.freqz(b, a, **kw)
            np.testing.assert_allclose(
                np.asarray(e["h"]).ravel(), h_e, rtol=1e-10, atol=1e-12)
            np.testing.assert_allclose(
                np.asarray(e["w"]).ravel(), w_e, rtol=1e-12, atol=1e-12)


class TestDefects(unittest.TestCase):
    def test_freqz2_contradictory_args_rejected(self):
        for src in ["[h,w]=freqz2([1],1,4,1000,2000);",
                    "[h,w]=freqz2([1],1,4,[0 1]);",
                    "[h,w]=freqz2([1],1,4,1000,[0 1]);",
                    "[h,w]=freqz2([1],1,[0 1],'whole');",
                    "[h,w]=freqz2([1],1,[0 1],1000,'whole');",
                    "[h,w]=freqz2([1],1,'whole',4);",
                    "[h,w]=freqz2([1],1,'whole');"]:
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_extreme_design_overflow_is_eval_error(self):
        for src in ["[b,a]=butter2(100,0.999);",
                    "[b,a]=butter2(2,1e308,'s');",
                    "[b,a]=cheby1(2,1e308,0.5);",
                    "[b,a]=cheby1(100,10,0.999);",
                    "[z,p,k]=butter2(100,0.999);",
                    "[A,B,C,D]=butter2(2,1e308,'s');"]:
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
