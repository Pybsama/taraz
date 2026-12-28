#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 282 guard: financial cash-flow family.

Witness: fuzz282_scratch.py -- seeds 282282/2718/42 vs
independent closed forms, scipy brentq roots, polynomial irr
roots and the MathWorks R2026b Cash Flows contract; 16,648
mismatches / 19,550 elements before ext_fuzz282, 15,568 after
(the six documented names added there: payadv, payodd, payuni,
deprdv, fvdisc, taxedrr).  Remaining mismatches are the
catalogued defects D1-D12 in fuzz282-fa.md, pinned below;
closed at step 285 (ext_compat285), fuzz rerun 0 / 19,550
after the step-285 harness repair noted in the scratch.  Note amortize/depsoyd element counts in the
fuzz are orientation-only: values match the recursion/formula
(0 / 7,833 value mismatches in a separate ravel check).
"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
import mr  # noqa: E402


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


class TestFinancialGreen282(unittest.TestCase):
    def test_new_documented_names_examples(self):
        # MathWorks documented examples, verbatim.
        self.assertAlmostEqual(
            val("x=payadv(0.1/12,12,1000,0,3);")[0, 0], 85.9389,
            places=4)
        self.assertAlmostEqual(
            val("x=payodd(0.11/12,24,4000,0,36);")[0, 0], 186.7731,
            places=4)
        self.assertAlmostEqual(
            val("x=payuni([-10000 2000 1500 3000 3800 5000],0.08);")
            [0, 0], 429.6296, places=4)
        self.assertEqual(val("x=deprdv(13000,1000,7200);")[0, 0], 4800)
        self.assertAlmostEqual(
            val("x=taxedrr(0.12,0.30);")[0, 0], 0.0840, places=10)
        self.assertAlmostEqual(
            val("x=fvdisc(datetime(2001,2,15),datetime(2001,5,15),"
                "100,0.0575,2);")[0, 0], 101.4420, places=4)

    def test_new_names_closed_forms(self):
        rng = np.random.default_rng(282)
        for _ in range(30):
            r = float(rng.uniform(0, 0.05))
            n = int(rng.integers(2, 121))
            pv = float(rng.uniform(100, 100000))
            fv = float(rng.uniform(0, pv / 2))
            adv = int(rng.integers(0, n))
            ann = (1 - (1 + r) ** -(n - adv)) / r if n > adv else 0
            ref = (pv - fv * (1 + r) ** -n) / (adv + ann)
            got = val(f"x=payadv({r!r},{n},{pv!r},{fv!r},{adv});")[0, 0]
            self.assertAlmostEqual(got, ref, delta=1e-7 * max(1, ref))
            days = int(rng.integers(1, 91))
            base = (pv - fv * (1 + r) ** -n) / ((1 - (1 + r) ** -n) / r)
            ref = base * (1 + r * (days - 30) / 30)
            got = val(f"x=payodd({r!r},{n},{pv!r},{fv!r},{days});")[0, 0]
            self.assertAlmostEqual(got, ref, delta=1e-7 * max(1, ref))
        with self.assertRaises(Exception):
            val("x=payadv(0.01,12,1000,0,1.5);")
        with self.assertRaises(Exception):
            val("x=fvdisc(datetime(2001,2,15),datetime(2001,5,15),"
                "100,0.0575,9);")

    def test_exact_existing_families(self):
        self.assertAlmostEqual(
            val("x=pvfix(0.06/12,60,200,0,0);")[0, 0], 1.0345e4,
            delta=1.0)
        self.assertAlmostEqual(
            val("x=payper(0.1175/12,36,9000,0,0);")[0, 0], 297.8553,
            places=4)
        self.assertAlmostEqual(
            val("x=effrr(0.09,12);")[0, 0], 0.0938, places=4)
        self.assertAlmostEqual(
            val("x=irr([-100000 10000 20000 30000 40000 50000]);")
            [0, 0], 0.1201, places=4)
        self.assertAlmostEqual(
            val("x=pvvar([-10000 2000 1500 3000 3800 5000],0.08);")
            [0, 0], 1715.3862, places=4)
        self.assertEqual(val("x=depstln(13000,1000,10);")[0, 0], 1200)
        self.assertAlmostEqual(
            val("x=xnpv(0.1,[-100 110],[0 365]);")[0, 0], 0.0,
            places=10)


class TestCoreDefects282(unittest.TestCase):
    def test_d1_annuterm_sign_convention(self):
        # MathWorks savings example; Taraz returns -20.04.
        self.assertAlmostEqual(
            val("x=annuterm(0.09/12,200,1500,5000,0);")[0, 0],
            15.6752, places=4)

    def test_d2_annurate_overflow(self):
        # Ordinary mortgage; Taraz raises raw OverflowError.
        self.assertAlmostEqual(
            val("x=annurate(360,1028.61,100000);")[0, 0], 0.01,
            places=6)

    def test_d3_amortize_orientation(self):
        got = val("[a,b,c,d]=amortize(0.01,3,1000);"
                  "x=[size(a) size(b) size(c) size(d)];")
        np.testing.assert_array_equal(
            got, [[1, 3, 1, 3, 1, 3, 1, 1]])

    def test_d4_depfixdb_schedule_and_month(self):
        got = val("x=depfixdb(11000,1500,8,5);")
        np.testing.assert_allclose(
            got, [[2425.1, 1890.4, 1473.7, 1148.8, 895.5]],
            rtol=1e-3)
        val("x=depfixdb(11000,1500,8,5,6);")

    def test_d5_depgendb_signature(self):
        got = val("x=depgendb(10000,1000,5,2);")
        np.testing.assert_allclose(
            got, [[4000, 2400, 1440, 864, 296]], rtol=1e-12)

    def test_d6_depsoyd_orientation(self):
        self.assertEqual(val("x=depsoyd(13000,1000,10);").shape,
                         (1, 10))

    def test_d7_irr_convention_and_nan(self):
        # MathWorks: minimum strictly positive root; NaN if none.
        self.assertAlmostEqual(
            val("x=irr([-1000 6000 -10900 5800]);")[0, 0], 1.0,
            places=9)
        self.assertTrue(math.isnan(val("x=irr([100 100]);")[0, 0]))

    def test_d8_irr_allrates_and_matrix(self):
        got = val("[a,b]=irr([-1000 6000 -10900 5800]);x=b;")
        self.assertEqual(got.shape, (3, 1))
        val("x=irr([-100 60 60; -100 30 90]);")

    def test_d9_mirr_clamp_and_matrix(self):
        self.assertEqual(
            val("x=mirr([-1000 100 100],0.1,0.12);")[0, 0], 0.0)
        val("x=mirr([-100 200; -100 150],0.1,0.12);")

    def test_d10_pvvar_fvvar_cfdates(self):
        val("x=pvvar([-10000 1500 2000],0.09,"
            "[datenum(1987,1,12) datenum(1988,2,14) "
            "datenum(1988,3,3)]);")
        val("x=fvvar([-10000 2500 2000],0.03,"
            "[datenum(2000,1,12) datenum(2001,2,14) "
            "datenum(2001,3,3)]);")

    def test_d11_xirr_basis_and_nan(self):
        val("x=xirr([-100 110],[datenum(2024,1,1) "
            "datenum(2025,1,1)],0.1,100,3);")
        self.assertTrue(math.isnan(
            val("x=xirr([100 100],[0 365]);")[0, 0]))

    def test_d12_invalid_inputs(self):
        for src in ("x=pvfix(0.01,12,100,0,2);",
                    "x=payper(0.01,12.5,1000);",
                    "x=effrr(0.12,2.5);"):
            with self.assertRaises(Exception):
                val(src)
        try:
            val("x=pvfix(-1,12,100);")
            self.fail("pvfix(-1,...) must error cleanly")
        except Exception as e:  # noqa: BLE001
            self.assertNotIn("cannot", str(e))


if __name__ == "__main__":
    unittest.main()
