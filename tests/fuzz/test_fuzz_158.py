#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for Lane-2 adtest/jbtest fuzz (step 158).

Witness: seeded differential fuzzing of adtest / jbtest
(ext_phase291_adtest.py) against SciPy (scipy.stats.anderson for
norm/expon/gumbel_l, jarque_bera) and the MathWorks contract
(NaN ignored, 'Distribution' families, 'MCTol'/'Asymptotic',
jbtest(x, [], mctol)). 900 cases per seed (seeds 158158 / 2718 /
42) + 37 validation cases = 2737.  Before the fix: 1923
mismatches.  After: 0, and no RuntimeWarning leaks.

Defects fixed in ext_phase291_adtest.py:
1. adtest(x, 'Alpha', a) died: the name-value name was read as a
   positional distribution ('alpha' unsupported).  All 750
   adtest-norm fuzz cases failed this way.
2. adtest 'Distribution' families 'exp'/'ev'/'logn'/'weibull'
   (documented by MathWorks) were rejected; now implemented
   with Stephens multipliers and published critical-value
   tables, p by inverse interpolation on log(alpha).
3. NaN observations errored; MathWorks ignores them in both
   tests (300/300 fuzz cases).
4. Extreme scales: jbtest at 1e80 returned silent NaN stat/p
   with RuntimeWarning leaks (fourth-moment overflow), adtest
   at 1e-300 falsely reported a constant sample (std
   underflow).  Both now compute on scale-normalised data.
5. Documented option forms jbtest(x, [], mctol),
   jbtest(x, alpha, mctol), adtest 'MCTol' and
   'Asymptotic', false were rejected; now accepted and
   validated ('Asymptotic', true with a composite family is a
   deliberate error, per MathWorks).
6. Duplicate Alpha (positional + name-value, or repeated
   name-value) silently overrode; now a deliberate error.
"""
import math
import unittest
import warnings

import numpy as np
from scipy import stats as st

import mr


def run(src):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        e = mr.run_source(src).env
    return {k: float(np.asarray(e[k], dtype=float)[0, 0])
            for k in "hpsc" if k in e}


def lit(x):
    return "[" + ";".join(repr(float(v)) for v in np.ravel(x)) + "]"


class TestSeededAgreement(unittest.TestCase):
    def test_jbtest_vs_scipy(self):
        rng = np.random.default_rng(158158)
        for i in range(40):
            n = int(rng.choice([8, 20, 60, 200]))
            x = [rng.normal(2, 3, n), rng.exponential(2, n),
                 rng.standard_t(5, n), np.round(rng.normal(0, 2, n))][i % 4]
            alpha = float(rng.choice([0.01, 0.05, 0.1]))
            r = run(f"[h,p,s,c] = jbtest({lit(x)}, {alpha});")
            jb, p = st.jarque_bera(x)
            self.assertAlmostEqual(r["s"], jb, places=8)
            self.assertAlmostEqual(r["p"], p, places=9)
            self.assertAlmostEqual(r["c"], -2 * math.log(alpha), places=9)
            self.assertEqual(r["h"], 1.0 if p < alpha else 0.0)

    def test_adtest_norm_alpha_name_value(self):
        # Defect 1: 'Alpha' name-value must not read as a
        # distribution name.
        rng = np.random.default_rng(2718)
        for i in range(30):
            n = int(rng.choice([10, 30, 100]))
            x = rng.normal(0, 1, n) if i % 2 else rng.exponential(1, n)
            r = run(f"[h,p,s,c] = adtest({lit(x)}, 'Alpha', 0.01);")
            ref = st.anderson(x, "norm").statistic \
                * (1 + 0.75 / n + 2.25 / n ** 2)
            self.assertAlmostEqual(r["s"], ref, places=8)
            self.assertAlmostEqual(r["c"], 1.035, places=9)
            self.assertEqual(r["h"], 1.0 if r["p"] < 0.01 else 0.0)

    def test_adtest_distributions_vs_scipy(self):
        rng = np.random.default_rng(42)
        adj = {"exp": lambda n: 1 + 0.6 / n,
               "ev": lambda n: 1 + 0.2 / math.sqrt(n),
               "logn": lambda n: 1 + 0.75 / n + 2.25 / n ** 2,
               "weibull": lambda n: 1 + 0.2 / math.sqrt(n)}
        cv05 = {"exp": 1.325, "ev": 0.736, "logn": 0.752,
                "weibull": 0.736}
        for i in range(48):
            dist = ["exp", "ev", "logn", "weibull"][i % 4]
            n = int(rng.choice([15, 40, 120]))
            if dist == "exp":
                x, ref = rng.exponential(2, n), None
                ref = st.anderson(x, "expon").statistic
            elif dist == "ev":
                x = -rng.gumbel(1, 2, n)
                ref = st.anderson(x, "gumbel_l").statistic
            elif dist == "logn":
                x = rng.lognormal(0.3, 0.7, n)
                ref = st.anderson(np.log(x), "norm").statistic
            else:
                x = rng.weibull(1.6, n) * 2
                ref = st.anderson(np.log(x), "gumbel_l").statistic
            r = run(f"[h,p,s,c] = adtest({lit(x)}, "
                    f"'Distribution', '{dist}');")
            self.assertAlmostEqual(r["s"], ref * adj[dist](n),
                                   places=6)
            self.assertAlmostEqual(r["c"], cv05[dist], places=9)
            self.assertTrue(0.0 < r["p"] < 1.0)
            self.assertEqual(r["h"], 1.0 if r["p"] < 0.05 else 0.0)

    def test_nan_ignored(self):
        rng = np.random.default_rng(158)
        for fn in ("jbtest", "adtest"):
            x = rng.normal(1, 2, 60)
            xh = x.copy()
            xh[[0, 5, 17, 59]] = np.nan
            r = run(f"[h,p,s,c] = {fn}({lit(xh)});")
            clean = run(f"[h,p,s,c] = {fn}({lit(x[~np.isnan(xh)])});")
            self.assertEqual(r, clean)

    def test_extreme_scale(self):
        rng = np.random.default_rng(9)
        x = rng.normal(0.5, 1.5, 50)
        base = run(f"[h,p,s,c] = jbtest({lit(x)});")
        for k in (-300, -100, 80, 300):
            r = run(f"[h,p,s,c] = jbtest({lit(x)} * 1e{k});")
            self.assertAlmostEqual(r["s"], base["s"], places=6)
            self.assertAlmostEqual(r["p"], base["p"], places=6)
        xe = rng.exponential(1.5, 50)
        base = run(f"[h,p,s,c] = adtest({lit(xe)}, "
                   f"'Distribution', 'exp');")
        for k in (-300, 300):
            r = run(f"[h,p,s,c] = adtest({lit(xe)} * 1e{k}, "
                    f"'Distribution', 'exp');")
            self.assertAlmostEqual(r["s"], base["s"], places=6)
        base = run(f"[h,p,s,c] = adtest({lit(x)});")
        r = run(f"[h,p,s,c] = adtest({lit(x)} * 1e-300);")
        self.assertAlmostEqual(r["s"], base["s"], places=6)

    def test_option_forms(self):
        rng = np.random.default_rng(3)
        x = rng.normal(0, 1, 80)
        # jbtest Monte Carlo p vs an independent simulation
        # (finite-sample p differs from the chi-square p).
        r = run(f"[h,p,s,c] = jbtest({lit(x)}, [], 0.01);")
        jb, _ = st.jarque_bera(x)
        sim = np.random.default_rng(999).standard_normal((40000, 80))
        sim -= sim.mean(axis=1, keepdims=True)
        m2 = np.mean(sim ** 2, axis=1)
        stat = 80 / 6.0 * ((np.mean(sim ** 3, axis=1)
                             / m2 ** 1.5) ** 2
                           + (np.mean(sim ** 4, axis=1) / m2 ** 2
                              - 3.0) ** 2 / 4.0)
        self.assertAlmostEqual(r["p"], float(np.mean(stat >= jb)),
                               delta=0.03)
        r = run(f"[h,p,s,c] = jbtest({lit(x)}, 0.01, 0.01);")
        self.assertAlmostEqual(r["c"], -2 * math.log(0.01),
                               places=9)
        xe = rng.exponential(1, 60)
        r = run(f"[h,p,s,c] = adtest({lit(xe)}, 'MCTol', 0.01, "
                f"'Distribution', 'exp', 'Alpha', 0.01);")
        self.assertAlmostEqual(r["c"], 1.934, places=9)
        r = run(f"[h,p,s,c] = adtest({lit(x)}, "
                f"'Asymptotic', false);")
        self.assertTrue(0.0 <= r["p"] <= 1.0)

    def test_exp_zero_is_infinite_statistic(self):
        rng = np.random.default_rng(5)
        x = np.r_[0.0, rng.exponential(1, 30)]
        r = run(f"[h,p,s,c] = adtest({lit(x)}, "
                f"'Distribution', 'exp');")
        self.assertEqual((r["h"], r["p"]), (1.0, 0.0))
        self.assertTrue(math.isinf(r["s"]))


class TestValidation(unittest.TestCase):
    def test_deliberate_errors(self):
        rng = np.random.default_rng(7)
        x = lit(rng.normal(size=30))
        bad = [
            f"jbtest({x}, 0.01, 'Alpha', 0.2)",
            f"jbtest({x}, 'Alpha', 0.01, 'Alpha', 0.2)",
            f"adtest({x}, 'Alpha', 0.01, 'alpha', 0.2)",
            f"adtest({x}, 'Distribution', 'norm', "
            f"'Distribution', 'exp')",
            f"adtest({x}, 'Distribution', 'gamma')",
            f"adtest({x}, 'Distribution', 3)",
            f"adtest({x}, 'Asymptotic', true)",
            f"adtest({x}, 'MCTol', 0)",
            f"adtest({x}, 'MCTol', NaN)",
            f"jbtest({x}, 0.05, 0)",
            f"jbtest({x}, [], -1)",
            f"jbtest({x}, 0)",
            f"jbtest({x}, NaN)",
            f"jbtest({x}, [0.01 0.05])",
            "jbtest([])",
            "jbtest(ones(20, 1))",
            "jbtest([1;2;3;4;5;6;7;Inf;9;10])",
            "jbtest([NaN;NaN;NaN;NaN;NaN;NaN;NaN;NaN;NaN;NaN])",
            "jbtest([1;2;3])",
            "adtest('hello')",
            "jbtest([1+2i;2;3;4;5;6;7;8;9;10])",
            f"adtest({lit(-np.abs(rng.normal(size=20)))}, "
            f"'Distribution', 'exp')",
            f"adtest({lit(np.r_[0.0, rng.exponential(size=19)])}, "
            f"'Distribution', 'logn')",
            f"jbtest({x}, 'Tail', 'right')",
        ]
        for src in bad:
            with self.assertRaises(mr.EvalError, msg=src):
                run("[h,p,s,c] = " + src + ";")


if __name__ == "__main__":
    unittest.main(verbosity=2)
