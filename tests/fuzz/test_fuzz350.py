#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 350 guard: financial family.

Witness: fuzz350_scratch.py -- seeds 350350/2718/42 vs closed
forms, scipy brentq roots, polynomial irr roots and the
documented MathWorks contract; 6661 mismatches / 11461 elements
before ext_fuzz350, 1346 / 11461 after (10 missing documented
names added there, 5315 elements).  Remaining mismatches were
the catalogued core defects D1..D4 in fuzz350-fa.md, closed
in step 353 (ext_compat353.py); the D1..D4 asserts below now
run as ordinary tests.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


class TestFinanceGreen350(unittest.TestCase):
    def test_accrfrac_days(self):
        # documented cfamounts accrued fractions
        self.assertAlmostEqual(
            val("x=accrfrac(datenum(1993,11,1),"
                "datenum(1994,12,15),4,1);")[0, 0], 46 / 90, places=12)
        self.assertAlmostEqual(
            val("x=accrfrac(datenum(1993,11,1),"
                "datenum(1995,6,15),2,0);")[0, 0], 139 / 183, places=12)
        self.assertEqual(
            val("x=daysact(datenum(2023,1,31),"
                "datenum(2023,7,31));")[0, 0], 181)
        self.assertEqual(
            val("x=days360(datenum(2023,1,31),"
                "datenum(2023,7,31));")[0, 0], 180)
        self.assertEqual(
            val("x=days360(datenum(2023,1,29),"
                "datenum(2023,7,31),1);")[0, 0], 181)
        with self.assertRaises(mr.EvalError):
            env("x=accrfrac(datenum(2024,1,1),datenum(2023,1,1),2,0);")
        with self.assertRaises(mr.EvalError):
            env("x=days360(datenum(2023,1,1),datenum(2024,1,1),7);")

    def test_sharpe_maxdrawdown(self):
        rng = np.random.default_rng(7)
        R = rng.normal(0.001, 0.02, (60, 3))
        cash = rng.normal(0.0002, 0.0005, 60)
        fmt = lambda a: "[" + ";".join(  # noqa: E731
            " ".join(repr(float(v)) for v in r)
            for r in np.atleast_2d(a)) + "]"
        got = val(f"x=sharpe({fmt(R)},{fmt(cash.reshape(-1, 1))});")
        excess = R - cash[:, None]
        np.testing.assert_allclose(
            got.ravel(), excess.mean(0) / excess.std(0, ddof=1),
            rtol=1e-12)
        e = env("[a,b]=maxdrawdown([100;120;90;110;60]);")
        self.assertAlmostEqual(float(np.asarray(e["a"]).ravel()[0]),
                               0.5, places=12)
        np.testing.assert_array_equal(np.asarray(e["b"]).ravel(),
                                      [2, 5])
        e = env("[a,b]=maxdrawdown([100;110;120]);")
        self.assertEqual(float(np.asarray(e["a"]).ravel()[0]), 0)
        self.assertTrue(np.all(np.isnan(np.asarray(e["b"]))))
        self.assertAlmostEqual(
            val("x=maxdrawdown([100;120;90],'arithmetic');")[0, 0],
            30.0, places=12)
        self.assertAlmostEqual(
            val("x=maxdrawdown([100;120;90],'geometric');")[0, 0],
            np.log(120 / 90), places=12)
        with self.assertRaises(mr.EvalError):
            env("x=maxdrawdown([100;90],'bogus');")

    def test_portvar_portstd(self):
        mu = np.array([0.01, 0.02, 0.015])
        cov = np.array([[0.04, 0.01, 0.0], [0.01, 0.09, 0.02],
                        [0.0, 0.02, 0.0225]])
        W = np.array([[0.5, 0.3, 0.2], [0.1, 0.1, 0.8]])
        fmt = lambda a: "[" + ";".join(  # noqa: E731
            " ".join(repr(float(v)) for v in r)
            for r in np.atleast_2d(a)) + "]"
        var = np.einsum("ij,jk,ik->i", W, cov, W)
        np.testing.assert_allclose(
            val(f"x=portvar({fmt(mu)},{fmt(cov)},{fmt(W)});").ravel(),
            var, rtol=1e-12)
        np.testing.assert_allclose(
            val(f"x=portstd({fmt(mu)},{fmt(cov)},{fmt(W)});").ravel(),
            np.sqrt(var), rtol=1e-12)
        w = np.ones(3) / 3
        self.assertAlmostEqual(
            val(f"x=portvar({fmt(mu)},{fmt(cov)});")[0, 0],
            float(w @ cov @ w), places=15)
        with self.assertRaises(mr.EvalError):
            env("x=portvar([0.01 0.02],eye(3),[0.5 0.5]);")

    def test_cfamounts_cftimes_cfdates(self):
        # documented two-bond example
        e = env("[a,b,c,d,e]=cfamounts([0.06;0.05],"
                "datenum(1993,11,1),"
                "[datenum(1994,12,15);datenum(1995,6,15)],[4;2],[1;0]);")
        np.testing.assert_allclose(
            np.asarray(e["a"], dtype=float),
            [[-0.7667, 1.5, 1.5, 1.5, 1.5, 101.5],
             [-1.8989, 2.5, 2.5, 2.5, 102.5, np.nan]],
            atol=5e-5, equal_nan=True)
        np.testing.assert_allclose(
            np.asarray(e["c"], dtype=float),
            [[0, 0.2404, 0.7403, 1.2404, 1.7403, 2.2404],
             [0, 0.2404, 1.2404, 2.2404, 3.2404, np.nan]],
            atol=5e-5, equal_nan=True)
        np.testing.assert_allclose(
            np.asarray(e["d"], dtype=float),
            [[0, 3, 3, 3, 3, 4], [0, 3, 3, 3, 4, np.nan]],
            equal_nan=True)
        np.testing.assert_allclose(
            val("x=cftimes(datenum(1997,3,15),"
                "datenum(1999,9,1),2);").ravel(),
            [0.9239, 1.9239, 2.9239, 3.9239, 4.9239], atol=5e-5)
        dates = val("x=cfdates(datenum(1993,11,1),"
                    "datenum(1995,6,15),2,0);").ravel()
        self.assertEqual(dates[0], 728234)  # 01-Nov-1993
        self.assertEqual(dates[-1], 728825)  # 15-Jun-1995
        with self.assertRaises(mr.EvalError):
            env("x=cfamounts(0.05,datenum(2024,1,1),"
                "datenum(2023,1,1));")


class TestFinanceDefects350(unittest.TestCase):
    """D1..D4 in fuzz350-fa.md, closed step 353."""

    def test_d1_yearfrac_basis(self):
        # basis 0 = actual/actual, 1 = 30/360 SIA
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31),0);")[0, 0], 181 / 365, places=12)
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31),1);")[0, 0], 0.5, places=12)
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31),4);")[0, 0], 0.5, places=12)

    def test_d2_bndprice_basis(self):
        # documented example: accrued actual/actual 36/182*2.5
        e = env("[a,b]=bndprice(0.04,0.05,datenum(1997,1,20),"
                "datenum(2002,6,15),2,0);")
        self.assertAlmostEqual(float(np.asarray(e["a"]).ravel()[0]),
                               104.8106, places=4)
        self.assertAlmostEqual(float(np.asarray(e["b"]).ravel()[0]),
                               0.4945, places=4)

    def test_d3_bndprice_vector_namevalue(self):
        got = val("[a,b]=bndprice([0.04;0.05;0.06],0.05,"
                  "datenum(1997,1,20),datenum(2002,6,15),2,0);",
                  var="a")
        np.testing.assert_allclose(
            got.ravel(), [104.8106, 99.9951, 95.4384], atol=5e-5)
        self.assertAlmostEqual(
            val("x=bndprice(0.04,0.05,datenum(1997,1,20),"
                "datenum(2002,6,15),'Period',2,'Basis',0);")[0, 0],
            104.8106, places=4)

    def test_d4_basis6_discount_family(self):
        # Basis 6 = 30/360 European, documented for discrate
        got = val("x=discrate(datenum(2023,1,1),"
                  "datenum(2023,7,1),100,98,6);")[0, 0]
        self.assertAlmostEqual(got, 0.02 / 0.5, places=12)


if __name__ == "__main__":
    unittest.main()
