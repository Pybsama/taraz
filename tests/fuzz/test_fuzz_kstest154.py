#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for Lane-2 KS-test fuzz (step 154).

Witness: seeded differential fuzzing of kstest / kstest2
(ext_phase217_kstest.py) against SciPy (scipy.stats.kstest
method='exact', ks_2samp, kstwo) and the MathWorks contract
(Tail 'larger'/'smaller', name-value pairs in any order, CDF
table covering the sample range). 1270 cases per seed
(seeds 154154 / 777 / 42) + 29 validation cases = 3839.
Before the fix: 1102 mismatches (one-sided kstest 997,
option order 90, validation 15; two-sided, table and kstest2
numerics already agreed everywhere). After: 0, and no
RuntimeWarning leaks.

Defects fixed in ext_phase217_kstest.py:
1. kstest rejected Tail 'larger'/'smaller' outright, though
   MathWorks defines both (statistic max[S-F] / max[F-S]).
   Now implemented with exact one-sided p/cv from ksone,
   matching scipy alternative='greater'/'less'.
2. Name-value order was fixed: 'CDF' had to come first, so
   kstest(x,'Alpha',0.01,'CDF',...) errored. Pairs now parse
   in any order, case-insensitively, duplicates rejected;
   distribution aliases Normal/Exponential/Uniform/
   Lognormal accepted beside norm/exp/unif/lognorm.
3. Non-finite distribution parameters (mu=NaN, sigma=Inf,
   ...) silently returned NaN p/ksstat with h=0. Now a
   deliberate EvalError.
4. CDF table with NaN/Inf entries or duplicate x values
   silently produced NaN or arbitrary statistics, and a
   sample outside the table range was extrapolated to
   F=0/1 (MathWorks requires x inside the table range).
   All are now deliberate errors; complex tables too.
5. exp/weibull CDFs leaked RuntimeWarnings for far-negative
   or huge sample values (overflow inside np.where's dead
   branch). Evaluation is now warning-free.
"""
import unittest
import warnings

import numpy as np
from scipy import special, stats

import mr


def run(src):
    return mr.run_source(src).env


def vec(x):
    return "[" + ";".join(repr(float(v)) for v in x) + "]"


class TestSeededAgreement(unittest.TestCase):
    def test_kstest_all_tails_subset(self):
        rng = np.random.default_rng(154154)
        dists = [
            ("norm", (0.5, 2.0),
             lambda x: special.ndtr((x - 0.5) / 2.0)),
            ("exp", (3.0,),
             lambda x: np.where(x < 0, 0,
                                1 - np.exp(-np.maximum(x, 0) / 3))),
            ("unif", (-1.0, 4.0),
             lambda x: np.clip((x + 1) / 5, 0, 1)),
            ("lognorm", (0.2, 0.7),
             lambda x: np.where(
                 x <= 0, 0,
                 special.ndtr((np.log(np.maximum(x, 1e-300))
                               - 0.2) / 0.7))),
            ("weibull", (2.0, 1.5),
             lambda x: np.where(
                 x < 0, 0,
                 1 - np.exp(-(np.maximum(x, 0) / 2) ** 1.5))),
        ]
        for i in range(60):
            name, params, cdf = dists[i % len(dists)]
            n = int(rng.choice([1, 3, 8, 30, 80]))
            x = rng.normal(0, 2, n)
            tail = ["unequal", "larger", "smaller"][i % 3]
            alt = {"unequal": "two-sided", "larger": "greater",
                   "smaller": "less"}[tail]
            alpha = float(rng.choice([0.01, 0.05, 0.3]))
            ref = stats.kstest(x, cdf, alternative=alt,
                               method="exact")
            args = ", ".join(repr(v) for v in params)
            e = run(f"[h,p,k,c]=kstest({vec(x)},'CDF','{name}',"
                    f"{args},'Alpha',{alpha!r},'Tail','{tail}');")
            self.assertAlmostEqual(float(e["p"][0, 0]),
                                   float(ref.pvalue), places=9)
            self.assertAlmostEqual(float(e["k"][0, 0]),
                                   float(ref.statistic), places=9)
            self.assertEqual(bool(e["h"][0, 0]),
                             bool(ref.pvalue <= alpha))

    def test_kstest2_subset(self):
        rng = np.random.default_rng(777)
        for i in range(40):
            n = int(rng.choice([1, 5, 25, 60]))
            m = int(rng.choice([2, 10, 40]))
            x = np.round(rng.normal(0, 1, n), 0) if i % 3 == 0 \
                else rng.normal(0, 1, n)
            y = rng.normal(0.4, 1.5, m)
            tail = ["unequal", "larger", "smaller"][i % 3]
            alt = {"unequal": "two-sided", "larger": "greater",
                   "smaller": "less"}[tail]
            # documented MATLAB kstest2 p is asymptotic
            # (step 242); statistic still from SciPy
            ref = stats.ks_2samp(x, y, alternative=alt,
                                 method="auto")
            ne = len(x) * len(y) / (len(x) + len(y))
            lam = (np.sqrt(ne) + 0.12
                   + 0.11 / np.sqrt(ne)) * ref.statistic
            if tail == "unequal":
                j = np.arange(1, 102)
                p_ref = float(2 * np.sum(
                    (-1) ** (j - 1)
                    * np.exp(-2 * lam ** 2 * j ** 2)))
                p_ref = min(max(p_ref, 0.0), 1.0)
            else:
                p_ref = min(1.0, float(np.exp(-2 * lam ** 2)))
            e = run(f"[h,p,k]=kstest2({vec(x)},{vec(y)},"
                    f"'Tail','{tail}');")
            self.assertAlmostEqual(float(e["p"][0, 0]),
                                   p_ref, places=9)
            self.assertAlmostEqual(float(e["k"][0, 0]),
                                   float(ref.statistic), places=9)


class TestDefectRepros(unittest.TestCase):
    def test_one_sided_hand_values(self):
        # n=1, x=0.5 vs Uniform(0,1): D+ = 1-0.5, D- = 0.5-0,
        # exact one-sided p = 1-D = 0.5, cv(0.05) = 0.95.
        for tail in ("larger", "smaller"):
            e = run(f"[h,p,k,c]=kstest(0.5,'CDF','unif',0,1,"
                    f"'Tail','{tail}');")
            self.assertAlmostEqual(float(e["k"][0, 0]), 0.5)
            self.assertAlmostEqual(float(e["p"][0, 0]), 0.5)
            self.assertAlmostEqual(float(e["c"][0, 0]), 0.95)

    def test_option_order_and_aliases(self):
        e = run("[h,p,k,c]=kstest([-1;0;1],'Alpha',0.01,"
                "'CDF','Normal',0,1);")
        ref = stats.kstest([-1, 0, 1], "norm", method="exact")
        self.assertAlmostEqual(float(e["p"][0, 0]),
                               float(ref.pvalue), places=9)
        e = run("[h,p,k,c]=kstest([0.1;0.4;0.9],'TAIL',"
                "'UNEQUAL','CDF','Uniform',0,1);")
        self.assertAlmostEqual(float(e["k"][0, 0]), 4 / 15)

    def test_validation_errors(self):
        bad = [
            "[h,p,k,c]=kstest([0.1;0.2],'CDF','norm',nan,1);",
            "[h,p,k,c]=kstest([0.1;0.2],'CDF','norm',0,inf);",
            "[h,p,k,c]=kstest([0.1;0.2],'CDF','exp',inf);",
            "[h,p,k,c]=kstest([0.1;0.2],'CDF','unif',0,inf);",
            "[h,p,k,c]=kstest([0.1;0.2],'CDF','weibull',1,nan);",
            "[h,p,k,c]=kstest([0.1;0.2],'CDF',[0 nan;1 1]);",
            "[h,p,k,c]=kstest([0.1;0.2],'CDF',[0 0;0 0.5;1 1]);",
            "[h,p,k,c]=kstest([10;20],'CDF',[-1 0;1 1]);",
            "[h,p,k,c]=kstest([-10;-20],'CDF',[-1 0;1 1]);",
            "[h,p,k,c]=kstest([0.5;1.5],'Alpha',0.05,"
            "'Alpha',0.1);",
        ]
        for src in bad:
            with self.assertRaises(mr.EvalError, msg=src):
                run(src)

    def test_no_runtime_warnings(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)
            run("[h,p,k,c]=kstest([-1e8;0;1e8],'CDF','exp',1);")
            run("[h,p,k,c]=kstest([-1e8;0;1e8],'CDF',"
                "'weibull',1,3);")


if __name__ == "__main__":
    unittest.main()
