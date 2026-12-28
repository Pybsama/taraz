#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 278 guard: MLE distribution-fitting family.

Witness: fuzz278_scratch.py -- seeds 278278/2718/42 vs scipy.stats
fit + analytic exact CIs + MathWorks contract; 487 mismatches /
8,677 cases before ext_fuzz278, 273 / 9,093 after (nbinfit parmci
elements only become countable once the name exists), all remaining
in the catalogued classes of fuzz278-fa.md.
TestFittingGreen pins exact behaviour and the two names added;
TestCoreDefects278 encodes the catalogued mr.py defects.
D1-D4 were closed at step 281 (ext_compat281, guard
test_compat281) and their pins are plain tests now; D5/D6 remain
expectedFailure.
"""
import math
import unittest

import numpy as np
from scipy import optimize, special, stats as st

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


def lit(a):
    return "[" + " ".join(repr(float(v)) for v in np.ravel(a)) + "]"


class TestFittingGreen(unittest.TestCase):
    def test_exact_families(self):
        rng = np.random.default_rng(278)
        x = rng.normal(2, 3, 80)
        got = val(f"[a,b,c,d]=normfit({lit(x)},0.01);x=[a b c' d'];")
        n, mu, s = len(x), x.mean(), x.std(ddof=1)
        t = st.t.ppf(0.995, n - 1)
        ref = [mu, s, mu - t * s / math.sqrt(n), mu + t * s / math.sqrt(n),
               s * math.sqrt((n - 1) / st.chi2.ppf(0.995, n - 1)),
               s * math.sqrt((n - 1) / st.chi2.ppf(0.005, n - 1))]
        np.testing.assert_allclose(got, [ref], rtol=1e-9)
        x = rng.exponential(3, 60)
        got = val(f"[a,b]=expfit({lit(x)});x=[a b'];")
        tot = x.sum()
        np.testing.assert_allclose(
            got, [[x.mean(), 2 * tot / st.chi2.ppf(0.975, 120),
                   2 * tot / st.chi2.ppf(0.025, 120)]], rtol=1e-9)
        x = rng.poisson(7, 50).astype(float)
        got = val(f"[a,b]=poissfit({lit(x)});x=[a b'];")
        tot = x.sum()
        np.testing.assert_allclose(
            got, [[x.mean(), st.chi2.ppf(0.025, 2 * tot) / 100,
                   st.chi2.ppf(0.975, 2 * (tot + 1)) / 100]], rtol=1e-9)
        got = val("[a,b]=binofit(30,100,0.01);x=[a b];")
        np.testing.assert_allclose(
            got, [[0.3, st.beta.ppf(0.005, 30, 71),
                   st.beta.ppf(0.995, 31, 70)]], rtol=1e-9)
        x = rng.uniform(1, 6, 40)
        got = val(f"[a,b,c,d]=unifit({lit(x)});x=[a b];")
        np.testing.assert_allclose(got, [[x.min(), x.max()]], rtol=1e-12)

    def test_scipy_mle_families(self):
        rng = np.random.default_rng(7)
        x = rng.gamma(3, 2, 200)
        r = st.gamma.fit(x, floc=0)
        np.testing.assert_allclose(
            val(f"p=gamfit({lit(x)});x=p;"), [[r[0], r[2]]], rtol=2e-3)
        x = rng.beta(2, 5, 200)
        r = st.beta.fit(x, floc=0, fscale=1)
        np.testing.assert_allclose(
            val(f"p=betafit({lit(x)});x=p;"), [[r[0], r[1]]], rtol=2e-3)
        x = 4 * rng.weibull(1.8, 200)
        r = st.weibull_min.fit(x, floc=0)
        np.testing.assert_allclose(
            val(f"p=wblfit({lit(x)});x=p;"), [[r[2], r[0]]], rtol=2e-3)
        x = st.gumbel_l.rvs(1, 2, 200, random_state=rng)
        np.testing.assert_allclose(
            val(f"p=evfit({lit(x)});x=p;"), [list(st.gumbel_l.fit(x))],
            rtol=2e-3)
        x = 1 + st.genpareto.rvs(0.2, scale=3, size=200, random_state=rng)
        r = st.genpareto.fit(x, floc=1)
        np.testing.assert_allclose(
            val(f"p=gpfit({lit(x)},0.05,1);x=p;"), [[r[0], r[2]]],
            rtol=5e-3, atol=2e-4)
        # mle named + custom
        x = rng.normal(1, 2, 150)
        np.testing.assert_allclose(
            val(f"p=mle({lit(x)},'distribution','normal');x=p;"),
            [[x.mean(), x.std(ddof=0)]], rtol=1e-9)
        np.testing.assert_allclose(
            val(f"p=mle({lit(x)},'pdf',@(v,mu,sg) normpdf(v,mu,sg),"
                f"'start',[0 1]);x=p;"),
            [[x.mean(), x.std(ddof=0)]], rtol=5e-3)

    def test_nbinfit(self):
        rng = np.random.default_rng(3)
        x = rng.negative_binomial(3, 0.2, 400).astype(float)
        got = val(f"[p,c]=nbinfit({lit(x)});x=p;")
        ci = val(f"[p,c]=nbinfit({lit(x)});x=c;")
        m = x.mean()
        score = lambda r: float(np.mean(special.digamma(r + x)
                                        - special.digamma(r))
                                + math.log(r / (r + m)))
        r = optimize.brentq(score, 1e-8, 1e6)
        np.testing.assert_allclose(got, [[r, r / (r + m)]], rtol=1e-9)
        self.assertEqual(ci.shape, (2, 2))
        self.assertTrue(np.all(ci[0] < got[0]) and np.all(got[0] < ci[1]))
        # alpha narrows/widens, options accepted
        ci99 = val(f"[p,c]=nbinfit({lit(x)},0.01);x=c;")
        self.assertTrue(np.all(ci99[0] < ci[0])
                        and np.all(ci99[1] > ci[1]))
        # variance <= mean: no MLE, must error (MathWorks note)
        with self.assertRaises(Exception):
            val("x=nbinfit([1 1 1 2 1]);")
        with self.assertRaises(Exception):
            val("x=nbinfit([1 2.5 3 9]);")

    def test_weibfit_alias(self):
        rng = np.random.default_rng(5)
        x = 4 * rng.weibull(1.8, 200)
        a = val(f"[p,c]=weibfit({lit(x)});x=p;")
        b = val(f"[p,c]=wblfit({lit(x)});x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-9)
        cens = (x > np.quantile(x, 0.8)).astype(float)
        xc = np.minimum(x, np.quantile(x, 0.8))
        a = val(f"[p,c]=weibfit({lit(xc)},0.05,{lit(cens)});x=p;")
        b = val(f"[p,c]=wblfit({lit(xc)},0.05,{lit(cens)});x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-9)

    def test_censoring_and_freq(self):
        rng = np.random.default_rng(9)
        x = rng.exponential(3, 120)
        thr = np.quantile(x, 0.7)
        c = (x > thr).astype(float)
        xc = np.minimum(x, thr)
        # exponential censored MLE is total / failures, exact
        got = val(f"a=expfit({lit(xc)},0.05,{lit(c)});x=a;")
        self.assertAlmostEqual(float(got[0, 0]),
                               xc.sum() / np.sum(c == 0), places=9)
        vals = rng.gamma(3, 2, 15)
        freq = rng.integers(1, 5, 15).astype(float)
        a = val(f"p=gamfit({lit(vals)},0.05,[],{lit(freq)});x=p;")
        b = val(f"p=gamfit({lit(np.repeat(vals, freq.astype(int)))});x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-8)


class TestCoreDefects278(unittest.TestCase):
    def test_d1_unifit_ci_formula(self):
        # MathWorks doc example: n=100, alpha=0.01, span 4.7935,
        # half-width 0.2259 = span*(alpha^(-1/n)-1); Taraz uses
        # (alpha/2)^(-1/(n-1))-1 and is ~17% wider there.
        x = np.linspace(0, 1, 100)
        got = val(f"[a,b,c,d]=unifit({lit(x)},0.01);x=c;")
        self.assertAlmostEqual(float(got[0, 0]),
                               -(0.01 ** (-1 / 100) - 1), places=9)

    def test_d2_binofit_vector_pci_shape(self):
        # MathWorks: pci is k-by-2; Taraz returns 1x2x2.
        got = val("[a,b]=binofit([3 5],[10 10]);x=size(b);")
        np.testing.assert_array_equal(got, [[2, 2]])

    def test_d2_binofit_noninteger_r(self):
        # MathWorks: elements of r can be noninteger.
        self.assertAlmostEqual(float(val("x=binofit(2.5,10);")[0, 0]),
                               0.25)

    def test_d3_mle_default_and_names(self):
        # MathWorks: mle(x) defaults to normal; 'distribution'
        # accepts extreme value / generalized pareto / logistic /
        # negative binomial / tlocationscale etc.
        got = val("x=mle([1 2 3 4]);")
        np.testing.assert_allclose(got, [[2.5, np.std([1, 2, 3, 4])]])
        val("x=mle([1 2 3 4 5],'distribution','extreme value');")

    def test_d4_alpha_closed_and_unifit_matrix(self):
        # MathWorks: alpha in [0,1] (normfit/unifit/binofit);
        # unifit accepts a matrix, per column.
        val("x=normfit([1 2 3],0);")
        got = val("[a,b]=unifit([1 2;3 5;2 9]);x=a;")
        np.testing.assert_allclose(got, [[1, 2]])

    @unittest.expectedFailure
    def test_d5_gpfit_degenerate_ci_and_inf(self):
        # gpfit parmci collapses onto parmhat (singular Hessian,
        # se clipped to 0); Inf data silently gives Inf parmhat.
        got = val("[p,c]=gpfit([0.1 0.5 1 2]);x=c;")
        p = val("[p,c]=gpfit([0.1 0.5 1 2]);x=p;")
        self.assertTrue(np.all(got[0] < p[0]) and np.all(p[0] < got[1]))
        with self.assertRaises(Exception):
            val("x=normfit([1 2 Inf]);")

    @unittest.expectedFailure
    def test_d6_gevfit_nan_and_statset(self):
        # Other *fit functions drop NaN; gevfit errors.  statset
        # (options struct for the fit family) is undefined.
        val("x=gevfit([1 2 3 4 5 NaN]);")
        val("x=statset('normfit');")


if __name__ == "__main__":
    unittest.main()
