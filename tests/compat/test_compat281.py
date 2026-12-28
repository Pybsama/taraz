#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 281 guard: closes fuzz278 defects D1-D4.

Witness: fuzz278_scratch.py (seeds 278278/2718/42) 273 mismatches /
9,093 cases before ext_compat281; D1 unifit CI 216, D2 binofit
vector/noninteger 3+3, D3 mle default/names 3+18, D4 alpha closed
interval 6 + unifit matrix 3.  D5/D6 stay catalogued in
test_fuzz278 (gpfit degenerate parmci, Inf data, gevfit NaN /
statset, gevfit irregular-shape sample).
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


class TestD1UnifitCI(unittest.TestCase):
    def test_doc_example_formula(self):
        # MathWorks example: n=100, alpha=0.01, span 4.7935,
        # half-width 0.2259 = span*(alpha^(-1/n)-1).
        x = np.linspace(0, 1, 100)
        got = val(f"[a,b,c,d]=unifit({lit(x)},0.01);x=[c' d'];")
        t = 0.01 ** (-1 / 100) - 1
        np.testing.assert_allclose(got, [[-t, 0.0, 1.0, 1.0 + t]],
                                   rtol=1e-12)
        rng = np.random.default_rng(281)
        x = rng.uniform(2, 9, 37)
        got = val(f"[a,b,c,d]=unifit({lit(x)},0.05);x=[a b c' d'];")
        span = x.max() - x.min()
        t = 0.05 ** (-1 / 37) - 1
        np.testing.assert_allclose(
            got, [[x.min(), x.max(), x.min() - span * t, x.min(),
                   x.max(), x.max() + span * t]], rtol=1e-12)

    def test_mle_uniform_ci_same_formula(self):
        rng = np.random.default_rng(4)
        x = rng.uniform(1, 6, 50)
        got = val(f"[p,c]=mle({lit(x)},'distribution','uniform',"
                  f"'alpha',0.01);x=[p c(1,:) c(2,:)];")
        span = x.max() - x.min()
        t = 0.01 ** (-1 / 50) - 1
        np.testing.assert_allclose(
            got, [[x.min(), x.max(), x.min() - span * t, x.max(),
                   x.min(), x.max() + span * t]], rtol=1e-12)

    def test_freq_counts_toward_n(self):
        got = val("[a,b,c,d]=unifit([0 1],0.01,[],[50 50]);x=c;")
        t = 0.01 ** (-1 / 100) - 1
        np.testing.assert_allclose(got, [[-t], [0.0]], rtol=1e-12)


class TestD2Binofit(unittest.TestCase):
    def test_vector_pci_k_by_2(self):
        got = val("[a,b]=binofit([3 5],[10 10]);x=b;")
        self.assertEqual(got.shape, (2, 2))
        ref = [[st.beta.ppf(0.025, 3, 8), st.beta.ppf(0.975, 4, 7)],
               [st.beta.ppf(0.025, 5, 6), st.beta.ppf(0.975, 6, 5)]]
        np.testing.assert_allclose(got, ref, rtol=1e-12)
        got = val("[a,b]=binofit([3;5],10);x=[a b];")
        np.testing.assert_allclose(
            got, [[0.3] + ref[0], [0.5] + ref[1]], rtol=1e-12)
        # matrix x: phat keeps shape, pci is numel-by-2 (column-major)
        got = val("[a,b]=binofit([3 5;1 9],10);x=size(b);")
        np.testing.assert_array_equal(got, [[4, 2]])
        got = val("[a,b]=binofit([3 5;1 9],10);x=b(:,1);")
        np.testing.assert_allclose(
            got.ravel(),
            [st.beta.ppf(0.025, 3, 8), st.beta.ppf(0.025, 1, 10),
             st.beta.ppf(0.025, 5, 6), st.beta.ppf(0.025, 9, 2)],
            rtol=1e-12)

    def test_noninteger_r(self):
        got = val("[a,b]=binofit(2.5,10);x=[a b];")
        np.testing.assert_allclose(
            got, [[0.25, st.beta.ppf(0.025, 2.5, 8.5),
                   st.beta.ppf(0.975, 3.5, 7.5)]], rtol=1e-12)
        got = val("[a,b]=binofit([0 10 2.5],10);x=b;")
        self.assertEqual(got[0, 0], 0.0)
        self.assertEqual(got[1, 1], 1.0)
        with self.assertRaises(Exception):
            val("x=binofit(10.5,10);")
        with self.assertRaises(Exception):
            val("x=binofit(-0.5,10);")


class TestD3Mle(unittest.TestCase):
    def test_default_normal(self):
        got = val("x=mle([1 2 3 4]);")
        np.testing.assert_allclose(
            got, [[2.5, np.std([1, 2, 3, 4])]], rtol=1e-12)
        got = val("[p,c]=mle([1 2 3 4],'alpha',0.01);x=p;")
        np.testing.assert_allclose(
            got, [[2.5, np.std([1, 2, 3, 4])]], rtol=1e-12)
        with self.assertRaises(Exception):
            val("x=mle([1 2 3],'start',[0 1]);")

    def test_new_names_delegate_to_fits(self):
        rng = np.random.default_rng(11)
        x = st.gumbel_l.rvs(1, 2, 200, random_state=rng)
        a = val(f"p=mle({lit(x)},'distribution','extreme value');x=p;")
        b = val(f"p=evfit({lit(x)});x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-12)
        x = st.genextreme.rvs(-0.2, loc=3, scale=2, size=300,
                              random_state=rng)
        a = val(f"p=mle({lit(x)},'distribution',"
                f"'generalized extreme value');x=p;")
        b = val(f"p=gevfit({lit(x)});x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-12)
        x = 1 + st.genpareto.rvs(0.2, scale=3, size=200,
                                 random_state=rng)
        a = val(f"p=mle({lit(x)},'distribution',"
                f"'generalized pareto','theta',1);x=p;")
        b = val(f"p=gpfit({lit(x)},0.05,1);x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-12)
        x = rng.negative_binomial(3, 0.2, 400).astype(float)
        a = val(f"[p,c]=mle({lit(x)},'distribution',"
                f"'negative binomial');x=[p c(1,:) c(2,:)];")
        b = val(f"[p,c]=nbinfit({lit(x)});x=[p c(1,:) c(2,:)];")
        np.testing.assert_allclose(a, b, rtol=1e-12)

    def test_logistic_and_tlocationscale_vs_scipy(self):
        rng = np.random.default_rng(13)
        x = st.logistic.rvs(2, 1.5, 400, random_state=rng)
        got = val(f"[p,c]=mle({lit(x)},'distribution','logistic');"
                  f"x=[p c(1,:) c(2,:)];")
        ref = st.logistic.fit(x)
        np.testing.assert_allclose(got[0, :2], ref, rtol=2e-3)
        self.assertTrue(np.all(got[0, 2:4] < got[0, :2])
                        and np.all(got[0, :2] < got[0, 4:6]))
        x = st.t.rvs(5, loc=1, scale=2, size=500, random_state=rng)
        got = val(f"[p,c]=mle({lit(x)},'distribution',"
                  f"'tlocationscale');x=[p c(1,:) c(2,:)];")
        nu, loc, scale = st.t.fit(x)
        np.testing.assert_allclose(got[0, :3], [loc, scale, nu],
                                   rtol=5e-3)
        self.assertTrue(np.all(got[0, 3:6] < got[0, :3])
                        and np.all(got[0, :3] < got[0, 6:9]))
        # documented camelCase spelling, case-insensitive
        got2 = val(f"p=mle({lit(x)},'distribution',"
                   f"'tLocationScale');x=p;")
        np.testing.assert_allclose(got2, got[:, :3], rtol=1e-9)

    def test_new_names_alpha_and_freq(self):
        rng = np.random.default_rng(17)
        x = st.logistic.rvs(0, 1, 100, random_state=rng)
        a = val(f"[p,c]=mle({lit(x)},'distribution','logistic',"
                f"'alpha',0.01);x=c;")
        b = val(f"[p,c]=mle({lit(x)},'distribution','logistic');x=c;")
        self.assertTrue(np.all(a[0] < b[0]) and np.all(a[1] > b[1]))
        vals = np.array([0.0, 1.0, 2.0, 5.0, 8.0])
        freq = np.array([3.0, 1.0, 2.0, 1.0, 4.0])
        a = val(f"p=mle({lit(vals)},'distribution',"
                f"'negative binomial','frequency',{lit(freq)});x=p;")
        b = val(f"p=nbinfit({lit(np.repeat(vals, freq.astype(int)))});"
                f"x=p;")
        np.testing.assert_allclose(a, b, rtol=1e-9)
        with self.assertRaises(Exception):
            val("x=mle([1 2 3],'distribution','rician');")


class TestD4AlphaClosedAndMatrix(unittest.TestCase):
    def test_normfit_alpha_edges(self):
        got = val("[a,b,c,d]=normfit([1 2 3 4],0);x=[a b c' d'];")
        np.testing.assert_allclose(got[0, :2], [2.5, np.std([1, 2, 3, 4],
                                                             ddof=1)])
        self.assertTrue(np.isinf(got[0, 2]) and got[0, 2] < 0)
        self.assertTrue(np.isinf(got[0, 3]) and got[0, 3] > 0)
        self.assertEqual(got[0, 4], 0.0)
        self.assertTrue(np.isinf(got[0, 5]))
        got = val("[a,b,c,d]=normfit([1 2 3 4],1);x=[c' d'];")
        s = np.std([1, 2, 3, 4], ddof=1)
        med = s * math.sqrt(3 / st.chi2.ppf(0.5, 3))
        np.testing.assert_allclose(got, [[2.5, 2.5, med, med]],
                                   rtol=1e-12)
        with self.assertRaises(Exception):
            val("x=normfit([1 2 3],-0.1);")
        with self.assertRaises(Exception):
            val("x=normfit([1 2 3],1.1);")

    def test_unifit_alpha_edges_and_matrix(self):
        got = val("[a,b,c,d]=unifit([1 2 3],0);x=[c' d'];")
        self.assertTrue(np.isinf(got[0, 0]) and got[0, 0] < 0)
        np.testing.assert_allclose(got[0, 1:], [1.0, 3.0, np.inf])
        got = val("[a,b,c,d]=unifit([1 2 3],1);x=[c' d'];")
        np.testing.assert_allclose(got, [[1.0, 1.0, 3.0, 3.0]])
        # matrix: per column, ahat/bhat row, aci/bci 2-by-ncols
        got = val("[a,b,c,d]=unifit([1 2;3 5;2 9]);x=[a b];")
        np.testing.assert_allclose(got, [[1, 2, 3, 9]])
        got = val("[a,b,c,d]=unifit([1 2;3 5;2 9],0.01);x=c;")
        self.assertEqual(got.shape, (2, 2))
        t = 0.01 ** (-1 / 3) - 1
        np.testing.assert_allclose(
            got, [[1 - 2 * t, 2 - 7 * t], [1.0, 2.0]], rtol=1e-12)
        got = val("[a,b,c,d]=unifit([1 2;3 5;2 9],0.01);x=d;")
        np.testing.assert_allclose(
            got, [[3.0, 9.0], [3 + 2 * t, 9 + 7 * t]], rtol=1e-12)
        # NaN dropped per column
        got = val("[a,b]=unifit([1 2;3 NaN;2 9]);x=[a b];")
        np.testing.assert_allclose(got, [[1, 2, 3, 9]])
        with self.assertRaises(Exception):
            val("x=unifit([1 2;1 5;1 9]);")

    def test_binofit_alpha_edges(self):
        got = val("[a,b]=binofit(3,10,0);x=b;")
        np.testing.assert_allclose(got, [[0.0, 1.0]])
        got = val("[a,b]=binofit([0 3 10],10,0);x=b;")
        np.testing.assert_allclose(got, [[0.0, 1.0]] * 3)
        got = val("[a,b]=binofit(3,10,1);x=b;")
        np.testing.assert_allclose(
            got, [[st.beta.ppf(0.5, 3, 8), st.beta.ppf(0.5, 4, 7)]],
            rtol=1e-12)
        with self.assertRaises(Exception):
            val("x=binofit(3,10,1.5);")


class TestExactFormsPreserved(unittest.TestCase):
    def test_scalar_forms_unchanged(self):
        got = val("[a,b]=binofit(30,100,0.01);x=[a b];")
        np.testing.assert_allclose(
            got, [[0.3, st.beta.ppf(0.005, 30, 71),
                   st.beta.ppf(0.995, 31, 70)]], rtol=1e-12)
        rng = np.random.default_rng(19)
        x = rng.normal(2, 3, 80)
        got = val(f"[a,b]=normfit({lit(x)},0.01);x=[a b];")
        np.testing.assert_allclose(
            got, [[x.mean(), x.std(ddof=1)]], rtol=1e-12)
        got = val(f"p=mle({lit(x)},'distribution','normal');x=p;")
        np.testing.assert_allclose(
            got, [[x.mean(), x.std(ddof=0)]], rtol=1e-12)
        got = val(f"p=mle({lit(x)},'pdf',@(v,mu,sg) normpdf(v,mu,sg),"
                  f"'start',[0 1]);x=p;")
        np.testing.assert_allclose(
            got, [[x.mean(), x.std(ddof=0)]], rtol=5e-3)


if __name__ == "__main__":
    unittest.main()
