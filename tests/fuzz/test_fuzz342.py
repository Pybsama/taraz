#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 342 guard: probability-distribution family, second pass.

Witness: fuzz342_scratch.py -- seeds 342342/2718/42 vs scipy.stats
and the documented MathWorks contract; 4869 mismatches / 5682
elements before ext_fuzz342, 102 / 5682 after (36 missing documented
names added there, 4767 elements).  The remaining 102 were catalogued as defect D1
(fit name-value forms); step 345 rejected that claim on the
MathWorks documentation -- the *fit functions are positional
only and name-value Alpha/Censoring/Frequency belongs to mle
and fitdist -- so the pin below now asserts the rejection.
"""
import os
import sys
import unittest

import numpy as np
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


class TestDistGreen342(unittest.TestCase):
    def test_new_families_pdf_cdf_inv(self):
        cases = [
            ("ricepdf([0.5 1 2],2,1)", st.rice(2, scale=1).pdf(
                [0.5, 1, 2])),
            ("nakagamicdf([0.5 1 2],2,3)",
             st.nakagami(2, scale=np.sqrt(3)).cdf([0.5, 1, 2])),
            ("logisticinv([0.1 0.5 0.9],0,1.5)",
             st.logistic(0, 1.5).ppf([0.1, 0.5, 0.9])),
            ("tlocationscalecdf([0 1],0,1,5,'upper')",
             st.t(5).sf([0, 1])),
        ]
        for expr, ref in cases:
            np.testing.assert_allclose(val(f"x={expr};"),
                                       np.asarray(ref).reshape(1, -1),
                                       rtol=1e-9)

    def test_new_families_stat_nan_contract(self):
        e = env("[x,y]=tlocationscalestat(0,1,[0.5 5]);"
                "[u,v]=logisticstat(2,3);")
        self.assertTrue(np.isnan(e["x"][0, 0]))
        self.assertAlmostEqual(float(e["x"][0, 1]), 0.0)
        self.assertAlmostEqual(float(e["y"][0, 1]), 5 / 3)
        self.assertAlmostEqual(float(e["v"][0, 0]),
                               np.pi ** 2 * 9 / 3)
        # invalid parameter -> NaN, not an error
        self.assertTrue(np.isnan(val("x=ricepdf(1,-1,1);")[0, 0]))
        self.assertTrue(np.isnan(val("x=logisticinv(1.5,0,1);")[0, 0]))

    def test_generic_forms(self):
        np.testing.assert_allclose(
            val("x=pdf('Normal',[0 1],0,1);"),
            [st.norm.pdf([0, 1])], rtol=1e-10)
        np.testing.assert_allclose(
            val("x=cdf('Binomial',3,10,0.5,'upper');"),
            [[st.binom(10, 0.5).sf(3)]], rtol=1e-10)
        np.testing.assert_allclose(
            val("x=icdf('Rician',0.5,2,1);"),
            [[st.rice(2, scale=1).ppf(0.5)]], rtol=1e-9)
        r1 = val("rng(11); x=random('Poisson',3,2,3);")
        r2 = val("rng(11); x=random('Poisson',3,2,3);")
        self.assertEqual(r1.shape, (2, 3))
        np.testing.assert_array_equal(r1, r2)
        with self.assertRaises(mr.EvalError):
            env("x=pdf('Bogus',0,1);")
        with self.assertRaises(mr.EvalError):
            env("x=pdf('Normal',0);")

    def test_like_fit_rnd_misc(self):
        # logistic avar is analytic Fisher
        e = env("[x,y]=logisticlike([0.5 1.7],[-1 0 1 2]);")
        np.testing.assert_allclose(
            e["y"], np.diag([3 * 1.7 ** 2 / 4,
                             9 * 1.7 ** 2 / ((np.pi ** 2 + 3) * 4)]),
            rtol=1e-9)
        data = st.rice(2, scale=1).rvs(500, random_state=7)
        src = "x=ricefit([" + " ".join(repr(v) for v in data) + "]);"
        np.testing.assert_allclose(val(src), [[2.0, 1.0]], rtol=0.15)
        r = val("rng(3); x=chi2rnd(5,2,3);")
        self.assertEqual(r.shape, (2, 3))
        self.assertTrue(np.all(r >= 0))
        e = env("[x,y]=mnstat(10,[0.2 0.3 0.5]);"
                "p=geofit([0 1 2 0 3]);")
        np.testing.assert_allclose(e["x"], [[2, 3, 5]])
        np.testing.assert_allclose(e["y"], [[1.6, 2.1, 2.5]])
        self.assertAlmostEqual(float(np.asarray(e["p"]).ravel()[0]),
                               1 / 2.2)
        with self.assertRaises(mr.EvalError):
            env("x=mnstat(10,[0.5 0.6]);")
        with self.assertRaises(mr.EvalError):
            env("x=chi2rnd(5,-1,2);")


class TestDistDefects342(unittest.TestCase):
    """D1 in fuzz342-fa.md, rejected step 345: MathWorks
    documents the *fit functions positionally only
    (normfit(x,alpha,censoring,freq,options)); name-value
    Alpha/Censoring/Frequency is mle/fitdist's contract."""

    def test_d1_fit_name_value_rejected(self):
        for expr in ("normfit([1 2 3 4 5],'Alpha',0.1)",
                     "normfit([1 2 3 4],'Censoring',[0 0 0 1])",
                     "wblfit([1 2 3 4],'Frequency',[1 2 1 1])"):
            with self.assertRaises(mr.EvalError, msg=expr):
                env(f"x={expr};")
        # the same quantities, documented positional form
        e = env("[x,y,z]=normfit([1 2 3 4 5],0.1);")
        self.assertAlmostEqual(float(np.asarray(e["x"]).ravel()[0]),
                               3.0)
        e = env("x=mle([1 2 3 4],'Censoring',[0 0 0 1]);")
        self.assertEqual(np.asarray(e["x"]).size, 2)


if __name__ == "__main__":
    unittest.main()
