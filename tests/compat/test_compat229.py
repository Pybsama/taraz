#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for the cdf/pdf family inventory
(Plan-2 step 229, Lane 1).

Inventory finding: of the 52 probed names, 48 already
existed as core builtins in mr.py (binocdf included --
the step-224 backlog item said "binomcdf", not a
MATLAB name); missing were binostat and
weibpdf/weibcdf/weibinv (MathWorks spells the Weibull
family wbl*, also present; weib* are aliases with the
same contract).  This guard pins the four new names
against scipy.stats (binom; weibull_min with c=b,
scale=a -- scipy's shape/scale order is the reverse
of MATLAB's scale/shape) and spot-checks that the
pre-existing family still answers to scipy, 'upper'
included.
"""
import unittest

import numpy as np
from scipy import stats

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def arr(v):
    return np.asarray(v, dtype=float)


class TestBinostat229(unittest.TestCase):
    def test_documented_values(self):
        e = env("[m, v] = binostat(10, 0.3);"
                "m1 = binostat(10, 0.3);")
        mean, var = stats.binom.stats(10, 0.3)
        self.assertAlmostEqual(arr(e["m"])[0, 0], mean,
                               places=12)
        self.assertAlmostEqual(arr(e["v"])[0, 0], var,
                               places=12)
        self.assertAlmostEqual(arr(e["m1"])[0, 0], mean,
                               places=12)

    def test_broadcasting(self):
        e = env("[m, v] = binostat([10; 20], "
                "[0.1 0.5]);")
        n = np.array([[10.0], [20.0]])
        p = np.array([[0.1, 0.5]])
        mean, var = stats.binom.stats(n, p)
        np.testing.assert_allclose(arr(e["m"]), mean,
                                   rtol=1e-12)
        np.testing.assert_allclose(arr(e["v"]), var,
                                   rtol=1e-12)

    def test_edges(self):
        e = env("[m, v] = binostat([0 10 10], "
                "[0.5 0 1]);")
        np.testing.assert_allclose(arr(e["m"]),
                                   [[0, 0, 10]])
        np.testing.assert_allclose(arr(e["v"]),
                                   [[0, 0, 0]])

    def test_invalid_and_nan_give_nan(self):
        e = env("[m, v] = binostat("
                "[-1 2.5 10 10 NaN], "
                "[0.5 0.5 -0.1 1.1 0.5]);")
        self.assertTrue(np.all(np.isnan(arr(e["m"]))))
        self.assertTrue(np.all(np.isnan(arr(e["v"]))))

    def test_wrong_arg_count_errors(self):
        for src in ("m = binostat(10);",
                    "m = binostat(10, 0.5, 1);"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestWeib229(unittest.TestCase):
    def test_pdf_cdf_against_scipy(self):
        e = env("x = [0.1 0.5 1 1.5 3 10];"
                "f = weibpdf(x, 3, 2);"
                "F = weibcdf(x, 3, 2);")
        x = np.array([0.1, 0.5, 1, 1.5, 3, 10])
        np.testing.assert_allclose(
            arr(e["f"]).ravel(),
            stats.weibull_min.pdf(x, 2, scale=3),
            rtol=1e-12)
        np.testing.assert_allclose(
            arr(e["F"]).ravel(),
            stats.weibull_min.cdf(x, 2, scale=3),
            rtol=1e-12)

    def test_upper_tail(self):
        e = env("u = weibcdf([0 1.5 3], 3, 2, "
                "'upper');"
                "F = weibcdf([0 1.5 3], 3, 2);")
        x = np.array([0, 1.5, 3.0])
        np.testing.assert_allclose(
            arr(e["u"]).ravel(),
            stats.weibull_min.sf(x, 2, scale=3),
            rtol=1e-12)
        np.testing.assert_allclose(
            arr(e["u"]) + arr(e["F"]), 1, rtol=1e-12)

    def test_inv_against_scipy_and_edges(self):
        e = env("p = [0 0.1 0.5 0.9 0.999 1];"
                "x = weibinv(p, 3, 2);")
        p = np.array([0, 0.1, 0.5, 0.9, 0.999])
        got = arr(e["x"]).ravel()
        np.testing.assert_allclose(
            got[:5],
            stats.weibull_min.ppf(p, 2, scale=3),
            rtol=1e-12)
        self.assertEqual(got[0], 0.0)
        self.assertTrue(np.isinf(got[5]))

    def test_inv_cdf_roundtrip(self):
        e = env("p = [0.01 0.25 0.5 0.75 0.99];"
                "q = weibcdf(weibinv(p, 1.7, 0.8), "
                "1.7, 0.8);")
        np.testing.assert_allclose(
            arr(e["q"]).ravel(),
            [0.01, 0.25, 0.5, 0.75, 0.99], rtol=1e-12)

    def test_broadcasting_parameters(self):
        e = env("F = weibcdf([1; 2], [1 3], 2);"
                "f = weibpdf(1, [1; 3], [0.5 2]);")
        x = np.array([[1.0], [2.0]])
        a = np.array([[1.0, 3.0]])
        np.testing.assert_allclose(
            arr(e["F"]),
            stats.weibull_min.cdf(x, 2, scale=a),
            rtol=1e-12)
        np.testing.assert_allclose(
            arr(e["f"]),
            stats.weibull_min.pdf(
                1, np.array([[0.5, 2.0]]),
                scale=np.array([[1.0], [3.0]])),
            rtol=1e-12)

    def test_support_and_zero_shape_cases(self):
        e = env("f = weibpdf([-1 0 0 0], 2, "
                "[2 0.5 1 2]);"
                "F = weibcdf([-1 0], 2, 2);"
                "u = weibcdf([-1 0], 2, 2, 'upper');")
        got = arr(e["f"]).ravel()
        self.assertEqual(got[0], 0.0)
        self.assertTrue(np.isinf(got[1]))   # b < 1
        self.assertEqual(got[2], 0.5)       # b = 1: 1/a
        self.assertEqual(got[3], 0.0)       # b > 1
        np.testing.assert_allclose(arr(e["F"]), [[0, 0]])
        np.testing.assert_allclose(arr(e["u"]), [[1, 1]])

    def test_invalid_and_nan_give_nan(self):
        e = env("f = weibpdf([1 1 1 NaN], "
                "[0 -1 2 2], [2 2 0 2]);"
                "x = weibinv([-0.1 1.1 NaN 0.5], "
                "2, [2 2 2 -1]);")
        self.assertTrue(np.all(np.isnan(arr(e["f"]))))
        self.assertTrue(np.all(np.isnan(arr(e["x"]))))

    def test_errors(self):
        for src in ("y = weibpdf(1, 2);",
                    "y = weibcdf(1, 2, 2, 'lower');",
                    "y = weibinv(0.5, 2, 2, 'upper');",
                    "y = weibcdf([1 2], [1 2 3], 2);"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestExistingFamily229(unittest.TestCase):
    """The 48 pre-existing names: spot values vs scipy,
    so the inventory claim is witnessed, not grepped."""

    def test_binocdf_upper_and_inv(self):
        e = env("F = binocdf(5, 10, 0.5);"
                "u = binocdf(5, 10, 0.5, 'upper');"
                "k = binoinv(0.623046875, 10, 0.5);"
                "f = binopdf(5, 10, 0.5);")
        self.assertAlmostEqual(
            arr(e["F"])[0, 0],
            stats.binom.cdf(5, 10, 0.5), places=12)
        self.assertAlmostEqual(
            arr(e["u"])[0, 0],
            stats.binom.sf(5, 10, 0.5), places=12)
        self.assertEqual(arr(e["k"])[0, 0], 5)
        self.assertAlmostEqual(
            arr(e["f"])[0, 0],
            stats.binom.pmf(5, 10, 0.5), places=12)

    def test_wbl_canonical_names_agree(self):
        e = env("a = wblcdf(1.5, 3, 2);"
                "b = weibcdf(1.5, 3, 2);"
                "c = wblpdf(1.5, 3, 2);"
                "d = weibpdf(1.5, 3, 2);")
        self.assertAlmostEqual(arr(e["a"])[0, 0],
                               arr(e["b"])[0, 0],
                               places=15)
        self.assertAlmostEqual(arr(e["c"])[0, 0],
                               arr(e["d"])[0, 0],
                               places=15)

    def test_family_spot_values(self):
        e = env("a = normcdf(1.96);"
                "b = tcdf(2, 10, 'upper');"
                "c = chi2inv(0.95, 5);"
                "d = poisscdf(3, 2);"
                "g = gamcdf(2, 3, 2);"
                "h = hygecdf(2, 20, 5, 4);"
                "i = nbincdf(3, 5, 0.4);"
                "j = evinv(0.5, 0, 1);"
                "k = raylcdf(1, 2);"
                "l = lognpdf(1, 0, 1);")
        # MATLAB ev* is the minima Gumbel: gumbel_l, not _r
        checks = [
            ("a", stats.norm.cdf(1.96)),
            ("b", stats.t.sf(2, 10)),
            ("c", stats.chi2.ppf(0.95, 5)),
            ("d", stats.poisson.cdf(3, 2)),
            ("g", stats.gamma.cdf(2, 3, scale=2)),
            ("h", stats.hypergeom.cdf(2, 20, 5, 4)),
            ("i", stats.nbinom.cdf(3, 5, 0.4)),
            ("j", stats.gumbel_l.ppf(0.5)),
            ("k", stats.rayleigh.cdf(1, scale=2)),
            ("l", stats.lognorm.pdf(1, 1)),
        ]
        for key, want in checks:
            self.assertAlmostEqual(
                arr(e[key])[0, 0], want, places=10,
                msg=key)


if __name__ == "__main__":
    unittest.main()
