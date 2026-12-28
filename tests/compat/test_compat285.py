#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 285 guard: closes fuzz282 finance defects D1-D12.

Witness: fuzz282_scratch.py seeds 282282/2718/42, 15,568
mismatches / 19,550 before ext_compat285, 0 / 19,550 after
(step-285 harness repair: amortize row concat, xirr brentq
bracket).  Catalogue fuzz282-fa.md.
"""
import math
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


class TestFinance285(unittest.TestCase):
    def test_d1_annuterm_savings(self):
        self.assertAlmostEqual(
            val("x=annuterm(0.09/12,200,1500,5000,0);")[0, 0],
            15.6752, places=4)

    def test_d2_annurate_mortgage(self):
        self.assertAlmostEqual(
            val("x=annurate(360,1028.61,100000);")[0, 0],
            0.01, places=6)

    def test_d3_amortize_rows(self):
        got = val("[a,b,c,d]=amortize(0.01,3,1000);"
                  "x=[size(a) size(b) size(c) size(d)];")
        np.testing.assert_array_equal(got, [[1, 3, 1, 3, 1, 3, 1, 1]])

    def test_d4_depfixdb(self):
        np.testing.assert_allclose(
            val("x=depfixdb(11000,1500,8,5);"),
            [[2425.1, 1890.4, 1473.7, 1148.8, 895.5]], rtol=1e-3)
        self.assertEqual(
            val("x=depfixdb(11000,1500,8,5,6);").shape, (1, 5))

    def test_d5_depgendb(self):
        np.testing.assert_allclose(
            val("x=depgendb(10000,1000,5,2);"),
            [[4000, 2400, 1440, 864, 296]], rtol=1e-12)

    def test_d6_depsoyd_row(self):
        self.assertEqual(val("x=depsoyd(13000,1000,10);").shape,
                         (1, 10))

    def test_d7_irr_convention_nan(self):
        self.assertAlmostEqual(
            val("x=irr([-1000 6000 -10900 5800]);")[0, 0], 1.0,
            places=9)
        self.assertTrue(math.isnan(val("x=irr([100 100]);")[0, 0]))

    def test_d8_irr_allrates_matrix(self):
        got = val("[a,b]=irr([-1000 6000 -10900 5800]);x=b;")
        self.assertEqual(got.shape, (3, 1))
        self.assertEqual(
            val("x=irr([-100 60 60; -100 30 90]);").shape, (1, 3))

    def test_d9_mirr_clamp_matrix(self):
        self.assertEqual(
            val("x=mirr([-1000 100 100],0.1,0.12);")[0, 0], 0.0)
        self.assertEqual(
            val("x=mirr([-100 200; -100 150],0.1,0.12);").shape,
            (1, 2))

    def test_d10_pvvar_fvvar_dates(self):
        val("x=pvvar([-10000 1500 2000],0.09,"
            "[datenum(1987,1,12) datenum(1988,2,14) "
            "datenum(1988,3,3)]);")
        val("x=fvvar([-10000 2500 2000],0.03,"
            "[datenum(2000,1,12) datenum(2001,2,14) "
            "datenum(2001,3,3)]);")

    def test_d11_xirr_basis_nan(self):
        val("x=xirr([-100 110],[datenum(2024,1,1) "
            "datenum(2025,1,1)],0.1,100,3);")
        self.assertTrue(math.isnan(
            val("x=xirr([100 100],[0 365]);")[0, 0]))

    def test_d12_invalid_clean(self):
        for src in ("x=pvfix(0.01,12,100,0,2);",
                    "x=payper(0.01,12.5,1000);",
                    "x=effrr(0.12,2.5);",
                    "x=pvfix(-1,12,100);"):
            with self.assertRaises(Exception) as cm:
                val(src)
            self.assertNotIn("cannot", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
