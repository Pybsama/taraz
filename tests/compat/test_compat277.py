#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 277 guard (Lane 1): closes fuzz274 defects D1 and D2.

D1: gevpdf/gevcdf/gevrnd take MathWorks order (k, sigma, mu);
gevinv keeps its documented (p, k, mu, sigma); gevfit parmhat is
[k, sigma, mu].
D2: invalid distribution parameters give NaN elementwise (valid
elements of the same call still compute), never EvalError, across
pdf/cdf/inv/rnd.  Witness: fuzz274_scratch.py (441/12783 before:
gevpdf 60 + gevcdf 60 + invalid-param 27 per seed) and scipy.stats.
"""
import math
import unittest

import numpy as np
from scipy import stats as st

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


def lit(a):
    return "[" + " ".join(repr(float(v)) for v in np.ravel(a)) + "]"


class TestD1GevOrder(unittest.TestCase):
    def test_gevpdf_cdf_mathworks_order(self):
        # gevpdf(0,0,1,0): k=0, sigma=1, mu=0 -> exp(-1)
        self.assertAlmostEqual(float(val("x=gevpdf(0,0,1,0);")[0, 0]),
                               math.exp(-1), places=14)
        rng = np.random.default_rng(277)
        x = rng.normal(5, 3, 40)
        k = rng.uniform(-0.4, 0.4, 40)
        sg = rng.uniform(0.3, 3, 40)
        mu = rng.normal(0, 2, 40)
        np.testing.assert_allclose(
            val(f"x=gevpdf({lit(x)},{lit(k)},{lit(sg)},{lit(mu)});"),
            [st.genextreme.pdf(x, -k, loc=mu, scale=sg)], rtol=1e-10)
        np.testing.assert_allclose(
            val(f"x=gevcdf({lit(x)},{lit(k)},{lit(sg)},{lit(mu)});"),
            [st.genextreme.cdf(x, -k, loc=mu, scale=sg)], rtol=1e-10)
        np.testing.assert_allclose(
            val(f"x=gevcdf({lit(x)},{lit(k)},{lit(sg)},{lit(mu)},"
                "'upper');"),
            [st.genextreme.sf(x, -k, loc=mu, scale=sg)], rtol=1e-9)

    def test_gevinv_order_unchanged(self):
        p = np.linspace(0.01, 0.99, 25)
        np.testing.assert_allclose(
            val(f"x=gevinv({lit(p)},0.2,5,2);"),
            [st.genextreme.ppf(p, -0.2, loc=5, scale=2)], rtol=1e-10)
        # round trip through the fixed cdf
        self.assertAlmostEqual(
            float(val("x=gevcdf(gevinv(0.9,0.3,1,2),0.3,2,1);")[0, 0]),
            0.9, places=12)

    def test_gevrnd_mathworks_order_and_gevfit_recovery(self):
        # k=0.2, sigma=2, mu=5: support x > mu-sigma/k = -5, mean
        # mu + sigma*(Gamma(1-k)-1)/k
        e = mr.run_source(
            "rng(277); x=gevrnd(0.2,2,5,20000,1);"
            "p=gevfit(x);").env
        draws = np.asarray(e["x"], dtype=float).ravel()
        self.assertTrue(np.all(draws > -5))
        mean_ref = 5 + 2 * (math.gamma(0.8) - 1) / 0.2
        self.assertAlmostEqual(float(draws.mean()), mean_ref, delta=0.08)
        parmhat = np.asarray(e["p"], dtype=float).ravel()
        # parmhat order is [k, sigma, mu]
        self.assertTrue(np.all(
            np.abs(parmhat - [0.2, 2.0, 5.0]) <= [0.04, 0.12, 0.12]),
            parmhat)


class TestD2InvalidParamNaN(unittest.TestCase):
    def test_fuzz274_27_probes(self):
        bad = [
            "normpdf(0,0,-1)", "normpdf(0,0,0)", "normcdf(0,0,-1)",
            "norminv(-0.1)", "norminv(1.1)", "norminv(0.5,0,-1)",
            "betapdf(0.5,-1,2)", "betainv(1.5,2,2)", "gampdf(1,-1,1)",
            "exppdf(1,-1)", "chi2pdf(1,-2)", "tpdf(0,-1)",
            "binopdf(1,10,1.5)", "binopdf(1,-3,0.5)", "poisspdf(1,-1)",
            "unifpdf(0.5,1,0)", "unifinv(1.2,0,1)", "wblpdf(1,-1,1)",
            "raylpdf(1,-1)", "geopdf(1,0)", "geopdf(1,1.5)",
            "hygepdf(1,10,20,3)", "lognpdf(1,0,-1)", "evpdf(0,0,-1)",
            "fpdf(1,-1,2)", "nbinpdf(1,-1,0.5)", "unidpdf(1,0)",
        ]
        self.assertEqual(len(bad), 27)
        for call in bad:
            with self.subTest(call=call):
                self.assertTrue(np.isnan(val(f"x={call};")[0, 0]))

    def test_mixed_valid_invalid_pdf_cdf(self):
        # (call, reference for the valid first element)
        cases = [
            ("normpdf([0 0],0,[1 -1])", st.norm.pdf(0)),
            ("normcdf([0 0],0,[1 0],'upper')", 0.5),
            ("lognpdf([1 1],0,[1 -1])", st.lognorm.pdf(1, 1)),
            ("evpdf([0 0],0,[1 -1])", st.gumbel_l.pdf(0)),
            ("gevpdf([5 5],0.2,[2 -2],5)",
             st.genextreme.pdf(5, -0.2, loc=5, scale=2)),
            ("gppdf([1 1],0.2,[2 -2],0)",
             st.genpareto.pdf(1, 0.2, scale=2)),
            ("betapdf([0.5 0.5],[2 -1],2)", st.beta.pdf(0.5, 2, 2)),
            ("betacdf([0.5 0.5],2,[2 0])", 0.5),
            ("gampdf([1 1],[2 -1],1)", st.gamma.pdf(1, 2)),
            ("exppdf([1 1],[2 -1])", st.expon.pdf(1, scale=2)),
            ("chi2pdf([2 2],[4 -4])", st.chi2.pdf(2, 4)),
            ("tpdf([0 0],[5 -5])", st.t.pdf(0, 5)),
            ("fpdf([1 1],[5 -5],10)", st.f.pdf(1, 5, 10)),
            ("wblpdf([1 1],[2 -2],1.5)",
             st.weibull_min.pdf(1, 1.5, scale=2)),
            ("weibpdf([1 1],[2 -2],1.5)",
             st.weibull_min.pdf(1, 1.5, scale=2)),
            ("raylpdf([1 1],[2 -2])", st.rayleigh.pdf(1, scale=2)),
            ("unifpdf([0.5 0.5],0,[1 0])", 1.0),
            ("binopdf([1 1],10,[0.5 1.5])", st.binom.pmf(1, 10, 0.5)),
            ("binopdf([1 1],[10 -3],0.5)", st.binom.pmf(1, 10, 0.5)),
            ("poisspdf([1 1],[2 -1])", st.poisson.pmf(1, 2)),
            ("geopdf([1 1],[0.5 0])", 0.25),
            ("nbinpdf([1 1],[5 -5],0.5)", st.nbinom.pmf(1, 5, 0.5)),
            ("hygepdf([1 1],20,[5 25],4)",
             st.hypergeom.pmf(1, 20, 5, 4)),
            ("unidpdf([1 1],[6 0])", 1 / 6),
            ("nctpdf([0 0],[5 -5],1)", st.nct.pdf(0, 5, 1)),
            ("ncx2pdf([2 2],4,[2 -2])", st.ncx2.pdf(2, 4, 2)),
            ("ncfpdf([1 1],5,10,[2 -2])", st.ncf.pdf(1, 5, 10, 2)),
        ]
        for call, ref in cases:
            with self.subTest(call=call):
                got = val(f"x={call};").ravel()
                self.assertAlmostEqual(got[0], ref, places=12)
                self.assertTrue(np.isnan(got[1]))

    def test_mixed_valid_invalid_inv(self):
        got = val("x=norminv([-0.1 0.5 1.1]);").ravel()
        self.assertTrue(np.isnan(got[0]) and np.isnan(got[2]))
        self.assertEqual(got[1], 0.0)
        cases = [
            ("betainv([0.5 1.5],2,2)", 0.5),
            ("gaminv([0.5 0.5],[2 -2],1)", st.gamma.ppf(0.5, 2)),
            ("expinv([0.5 -0.5],2)", 2 * math.log(2)),
            ("chi2inv([0.5 0.5],[4 0])", st.chi2.ppf(0.5, 4)),
            ("tinv([0.5 1.5],5)", 0.0),
            ("finv([0.5 0.5],5,[10 -10])", st.f.ppf(0.5, 5, 10)),
            ("wblinv([0.5 0.5],[2 -2],1.5)",
             st.weibull_min.ppf(0.5, 1.5, scale=2)),
            ("raylinv([0.5 1.5],2)", 2 * math.sqrt(2 * math.log(2))),
            ("unifinv([0.5 1.2],0,1)", 0.5),
            ("binoinv([0.5 1.5],10,0.5)", st.binom.ppf(0.5, 10, 0.5)),
            ("poissinv([0.5 0.5],[2 -2])", st.poisson.ppf(0.5, 2)),
            ("geoinv([0.5 0.5],[0.5 0])", 0.0),
            ("nbininv([0.5 0.5],[5 -5],0.5)",
             st.nbinom.ppf(0.5, 5, 0.5)),
            ("hygeinv([0.5 0.5],20,5,[4 25])",
             st.hypergeom.ppf(0.5, 20, 5, 4)),
            ("unidinv([0.5 0.5],[6 0])", 3.0),
            ("logninv([0.5 0.5],0,[1 -1])", 1.0),
            ("evinv([0.5 0.5],0,[1 -1])", st.gumbel_l.ppf(0.5)),
            ("gevinv([0.5 0.5],0.2,5,[2 -2])",
             st.genextreme.ppf(0.5, -0.2, loc=5, scale=2)),
            ("gpinv([0.5 0.5],0.2,[2 -2],0)",
             st.genpareto.ppf(0.5, 0.2, scale=2)),
            ("nctinv([0.5 0.5],[5 -5],1)", st.nct.ppf(0.5, 5, 1)),
            ("ncx2inv([0.5 0.5],4,[2 -2])", st.ncx2.ppf(0.5, 4, 2)),
            ("ncfinv([0.5 0.5],5,10,[2 -2])", st.ncf.ppf(0.5, 5, 10, 2)),
        ]
        for call, ref in cases:
            with self.subTest(call=call):
                got = val(f"x={call};").ravel()
                self.assertAlmostEqual(got[0], ref, places=10)
                self.assertTrue(np.isnan(got[1]))

    def test_rnd_invalid_nan(self):
        # scalar invalid params with a size: whole output NaN
        for call in ("normrnd(0,-1,2,3)", "betarnd(-1,2,2,2)",
                     "binornd(10,1.5,1,4)", "gevrnd(0.2,-2,5,2,2)",
                     "trnd(-1,2,2)", "unifrnd(1,0,3,1)",
                     "hygernd(10,20,3,1,3)", "unidrnd(0,2,2)"):
            with self.subTest(call=call):
                got = val(f"rng(1);x={call};")
                self.assertTrue(np.all(np.isnan(got)))
        self.assertEqual(val("rng(1);x=normrnd(0,-1,2,3);").shape,
                         (2, 3))
        # array params: valid elements drawn, invalid NaN
        got = val("rng(1);x=normrnd([0 0],[1 -1]);").ravel()
        self.assertTrue(np.isfinite(got[0]) and np.isnan(got[1]))
        got = val("rng(1);x=gevrnd([0.2 0.2],[2 -2],[5 5]);").ravel()
        self.assertTrue(np.isfinite(got[0]) and np.isnan(got[1]))
        got = val("rng(1);x=binornd([10 10],[0.5 1.5]);").ravel()
        self.assertTrue(np.isfinite(got[0]) and np.isnan(got[1]))

    def test_valid_calls_unchanged(self):
        # defaults and exact valid values survive the override layer
        self.assertAlmostEqual(float(val("x=normpdf(0);")[0, 0]),
                               1 / math.sqrt(2 * math.pi), places=14)
        self.assertAlmostEqual(float(val("x=norminv(0.975);")[0, 0]),
                               float(st.norm.ppf(0.975)), places=12)
        a = val("rng(42);x=normrnd(0,1,1,5);")
        b = val("rng(42);x=normrnd(0,1,1,5);")
        np.testing.assert_array_equal(a, b)
        # arity / type errors still error, they are not parameters
        with self.assertRaises(mr.EvalError):
            mr.run_source("x=betapdf(0.5,2);")
        with self.assertRaises(mr.EvalError):
            mr.run_source("x=normcdf(0,0,1,'bogus');")


if __name__ == "__main__":
    unittest.main()
