#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 274 guard: distribution family.

Witness: fuzz274_scratch.py -- seeds 274274/2718/42, 4,261 cases
per seed vs scipy.stats + MathWorks contract; 181 mismatches per
seed before ext_fuzz274, 147 after (all D1/D2 below).
TestDistributionsGreen pins exact pdf/cdf/inv behaviour and the 34
names D3 added; TestCoreDefects274 encoded D1/D2 as expectedFailure
until step 277 closed them (ext_compat277), so they are plain tests now.
"""
import math
import unittest

import numpy as np
from scipy import stats as st

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


class TestDistributionsGreen(unittest.TestCase):
    def test_pdf_cdf_inv_exact(self):
        rng = np.random.default_rng(274)
        x = rng.normal(0, 2, 25)
        lit = lambda a: "[" + " ".join(repr(float(v)) for v in a) + "]"
        np.testing.assert_allclose(
            val(f"x=normpdf({lit(x)},1,2);"), [st.norm.pdf(x, 1, 2)],
            rtol=1e-10)
        np.testing.assert_allclose(
            val(f"x=tcdf({lit(x)},7,'upper');"), [st.t.sf(x, 7)],
            rtol=1e-10)
        p = rng.uniform(0.01, 0.99, 25)
        np.testing.assert_allclose(
            val(f"x=gaminv({lit(p)},2.5,1.7);"),
            [st.gamma.ppf(p, 2.5, scale=1.7)], rtol=1e-9)
        np.testing.assert_allclose(
            val(f"x=binoinv({lit(p)},20,0.3);"),
            [st.binom.ppf(p, 20, 0.3)])
        # gevinv documented order (p,k,mu,sigma) is exact
        np.testing.assert_allclose(
            val(f"x=gevinv({lit(p)},0.2,5,2);"),
            [st.genextreme.ppf(p, -0.2, loc=5, scale=2)], rtol=1e-9)

    def test_stat_family(self):
        cases = [
            ("[m,v]=normstat(2,3);x=[m v];", [2, 9]),
            ("[m,v]=betastat(2,5);x=[m v];",
             list(st.beta.stats(2, 5, moments="mv"))),
            ("[m,v]=gamstat(2.5,1.7);x=[m v];",
             list(st.gamma.stats(2.5, scale=1.7, moments="mv"))),
            ("[m,v]=expstat(2);x=[m v];", [2, 4]),
            ("[m,v]=poisstat(3);x=[m v];", [3, 3]),
            ("[m,v]=gevstat(0.2,2,1);x=[m v];",
             list(st.genextreme.stats(-0.2, loc=1, scale=2,
                                      moments="mv"))),
            ("[m,v]=gpstat(0.2,2,1);x=[m v];",
             list(st.genpareto.stats(0.2, loc=1, scale=2,
                                     moments="mv"))),
            ("[m,v]=hygestat(20,5,4);x=[m v];",
             list(st.hypergeom.stats(20, 5, 4, moments="mv"))),
            ("[m,v]=nctstat(10,1.5);x=[m v];",
             list(st.nct.stats(10, 1.5, moments="mv"))),
            ("[m,v]=ncx2stat(4,2);x=[m v];",
             list(st.ncx2.stats(4, 2, moments="mv"))),
            ("[m,v]=ncfstat(3,20,2);x=[m v];",
             list(st.ncf.stats(3, 20, 2, moments="mv"))),
            ("[m,v]=weibstat(2,1.5);x=[m v];",
             list(st.weibull_min.stats(1.5, scale=2, moments="mv"))),
            ("[m,v]=wblstat(2,1.5);x=[m v];",
             list(st.weibull_min.stats(1.5, scale=2, moments="mv"))),
            ("[m,v]=evstat(1,2);x=[m v];",
             list(st.gumbel_l.stats(1, 2, moments="mv"))),
            ("[m,v]=lognstat(0.5,0.8);x=[m v];",
             list(st.lognorm.stats(0.8, scale=math.exp(0.5),
                                   moments="mv"))),
            ("[m,v]=raylstat(2);x=[m v];",
             list(st.rayleigh.stats(scale=2, moments="mv"))),
            ("[m,v]=unifstat(1,4);x=[m v];", [2.5, 0.75]),
            ("[m,v]=unidstat(6);x=[m v];", [3.5, 35 / 12]),
            ("[m,v]=geostat(0.25);x=[m v];", [3, 12]),
            ("[m,v]=nbinstat(5,0.5);x=[m v];", [5, 10]),
            ("[m,v]=chi2stat(7);x=[m v];", [7, 14]),
        ]
        for src, ref in cases:
            np.testing.assert_allclose(val(src), [ref], rtol=1e-10,
                                       err_msg=src)
        # documented fstat/tstat examples: undefined moments are NaN
        got = val("[m,v]=fstat(1:5,1:5);x=[m;v];")
        np.testing.assert_allclose(got[0, 2:], [3, 2, 5 / 3])
        self.assertTrue(np.all(np.isnan(got[0, :2])))
        self.assertTrue(np.all(np.isnan(got[1, :4])))
        self.assertAlmostEqual(got[1, 4], 80 / 9)
        got = val("[m,v]=tstat([1 2 5]);x=[m;v];")
        self.assertTrue(np.isnan(got[0, 0]) and np.isnan(got[1, 0])
                        and np.isnan(got[1, 1]))
        self.assertAlmostEqual(got[1, 2], 5 / 3)
        # invalid parameters: NaN elementwise, valid ones computed
        got = val("[m,v]=betastat([2 -1],2);x=[m;v];")
        self.assertEqual(got[0, 0], 0.5)
        self.assertTrue(np.isnan(got[0, 1]) and np.isnan(got[1, 1]))

    def test_like_family(self):
        data = [0.4, 1.2, 2.0, 0.9]
        lit = "[" + " ".join(map(str, data)) + "]"
        cases = [
            (f"x=normlike([0.5 1.5],{lit});",
             -st.norm(0.5, 1.5).logpdf(data).sum()),
            (f"x=explike(2,{lit});", -st.expon(scale=2).logpdf(data).sum()),
            (f"x=gamlike([2.5 1.7],{lit});",
             -st.gamma(2.5, scale=1.7).logpdf(data).sum()),
            (f"x=betalike([2 5],[0.2 0.4 0.6]);",
             -st.beta(2, 5).logpdf([0.2, 0.4, 0.6]).sum()),
            (f"x=evlike([1 2],{lit});",
             -st.gumbel_l(1, 2).logpdf(data).sum()),
            (f"x=lognlike([0.5 0.8],{lit});",
             -st.lognorm(0.8, scale=math.exp(0.5)).logpdf(data).sum()),
            (f"x=wbllike([2 1.5],{lit});",
             -st.weibull_min(1.5, scale=2).logpdf(data).sum()),
            (f"x=weiblike([2 1.5],{lit});",
             -st.weibull_min(1.5, scale=2).logpdf(data).sum()),
            (f"x=gevlike([0.1 2 1],{lit});",
             -st.genextreme(-0.1, loc=1, scale=2).logpdf(data).sum()),
            ("x=nbinlike([5 0.5],[1 2 3]);",
             -st.nbinom(5, 0.5).logpmf([1, 2, 3]).sum()),
        ]
        for src, ref in cases:
            self.assertAlmostEqual(float(val(src)[0, 0]), ref, places=9,
                                   msg=src)
        # avar: inverse Fisher, exact for norm/exp
        got = val(f"[n,a]=normlike([0.5 1.5],{lit});x=[a(1,1) a(2,2) a(1,2)];")
        np.testing.assert_allclose(got, [[1.5 ** 2 / 4, 1.5 ** 2 / 8, 0]])
        got = val(f"[n,a]=explike(2,{lit});x=a;")
        np.testing.assert_allclose(got, [[1.0]])
        # gev/nbin avar positive definite (quadrature Fisher)
        for src in (f"[n,a]=gevlike([0.1 2 1],{lit});x=a;",
                    "x=nbinlike([5 0.5],[1 2 3]);"
                    "[n,a]=nbinlike([5 0.5],[1 2 3]);x=a;"):
            a = val(src)
            self.assertTrue(np.all(np.linalg.eigvalsh(a) > 0), src)
        # out-of-support data: Inf nll
        self.assertTrue(np.isinf(val("x=explike(2,[-1 1]);")[0, 0]))

    def test_trnd(self):
        a = val("rng(7);x=trnd(5,2,3);")
        b = val("rng(7);x=trnd(5,2,3);")
        np.testing.assert_array_equal(a, b)
        self.assertEqual(a.shape, (2, 3))
        self.assertEqual(val("rng(7);x=trnd(5,[2 3]);").shape, (2, 3))
        big = val("rng(11);x=trnd(5,400,400);")
        self.assertAlmostEqual(float(big.mean()), 0.0, delta=0.02)
        self.assertAlmostEqual(float(big.var()), 5 / 3, delta=0.08)


class TestCoreDefects274(unittest.TestCase):
    def test_d1_gev_pdf_cdf_order(self):
        # MathWorks gevpdf(x,k,sigma,mu); closed step 277
        self.assertAlmostEqual(float(val("x=gevpdf(0,0,1,0);")[0, 0]),
                               math.exp(-1))
        self.assertAlmostEqual(
            float(val("x=gevcdf(1,0.2,2,5);")[0, 0]),
            float(st.genextreme.cdf(1, -0.2, loc=5, scale=2)))

    def test_d2_invalid_param_nan(self):
        # MathWorks returns NaN; closed step 277
        self.assertTrue(np.isnan(val("x=normpdf(0,0,-1);")[0, 0]))
        self.assertTrue(np.isnan(val("x=norminv(1.1);")[0, 0]))
        self.assertTrue(np.isnan(val("x=binopdf(1,10,1.5);")[0, 0]))


if __name__ == "__main__":
    unittest.main()
