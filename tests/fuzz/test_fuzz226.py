#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 226 guard: special functions.

Witness: fuzz_226.py, seeded differential fuzz against
SciPy (mpmath for complex polygamma) plus the documented
MathWorks contract where the two differ -- 4,743 cases on
each of seeds 226226/2718/42, mismatches 348/343/370
(1,061/14,229).  No name in the family is absent, so
ext_fuzz226.py registers nothing; every mismatch is a
defect in mr.py that an ext module cannot override (the
loader raises on a name collision), classified in
ext_fuzz226.py.  The bulk of the family is exact: gamma/
gammaln/beta/betaln real, gammainc/gammaincinv and
betainc/betaincinv both tails, erf family, airy, legendre
all normalizations, ellipke/ellipj, expint, factorial/
nchoosek, shapes and the error contract (0 mismatches).

TestSpecialGreen pins the correct behaviour that already
holds.  TestCoreDefects226 encodes the correct MATLAB
behaviour per defect class (red until the coordinator
patches mr.py):
  1. erfinv/erfcinv out-of-domain NaN (raw TypeError now).
  2. Complex gammaln/beta/betaln values (TypeError now).
  3. Polygamma at complex z incl. k=0 (TypeError now).
  4. besselh(nu,Z) default kind 1 (EvalError now).
  5. bessely negative order (EvalError now).
  6. Scaled Bessel at z=0; besseli(1,Inf) (NaN+NaNi now).
  7. gammainc scaledlower at large a, small x (NaN now).
  8. Real NaN stays real: psi(-1) (NaN+NaNi now).
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return env(src)[var]


class TestSpecialGreen(unittest.TestCase):
    def test_gamma_beta(self):
        self.assertAlmostEqual(val("x=gamma(1.5);")[0, 0],
                               0.8862269254527579, places=12)
        self.assertAlmostEqual(val("x=gamma(-0.5);")[0, 0],
                               -3.5449077018110318, places=12)
        self.assertEqual(val("x=gamma(0);")[0, 0], math.inf)
        self.assertAlmostEqual(val("x=gammaln(-0.5);")[0, 0],
                               1.2655121234846454, places=12)
        self.assertAlmostEqual(val("x=beta(1.5,2.5);")[0, 0],
                               0.19634954084936207, places=12)
        self.assertAlmostEqual(
            val("x=gamma(1+2i);")[0, 0],
            0.1519040026700362 + 0.019804880161566224j,
            places=12)

    def test_incomplete(self):
        self.assertAlmostEqual(
            val("x=gammainc(1.5,2.5);")[0, 0],
            0.30001416412137236, places=12)
        self.assertAlmostEqual(
            val("x=gammainc(1.5,2.5,'upper');")[0, 0],
            0.6999858358786276, places=12)
        self.assertAlmostEqual(
            val("x=gammaincinv(0.3,2.5);")[0, 0],
            1.4999540663799533, places=9)
        self.assertAlmostEqual(
            val("x=betainc(0.4,2,3);")[0, 0], 0.5248,
            places=12)
        self.assertAlmostEqual(
            val("x=betainc(0.4,2,3,'upper');")[0, 0],
            0.4752, places=12)
        self.assertAlmostEqual(
            val("x=betaincinv(0.4,2,3,'upper');")[0, 0],
            0.4445000020837675, places=9)

    def test_erf_psi(self):
        self.assertAlmostEqual(val("x=erf(1.5);")[0, 0],
                               0.9661051464753108, places=12)
        self.assertAlmostEqual(val("x=erfinv(0.5);")[0, 0],
                               0.4769362762044699, places=12)
        self.assertEqual(val("x=erfinv(1);")[0, 0], math.inf)
        self.assertEqual(val("x=erfcinv(2);")[0, 0], -math.inf)
        self.assertAlmostEqual(val("x=psi(1.5);")[0, 0],
                               0.03648997397857652, places=12)
        self.assertAlmostEqual(val("x=psi(1,1.5);")[0, 0],
                               0.9348022005446793, places=12)
        self.assertAlmostEqual(
            val("x=psi(1+1i);")[0, 0],
            0.09465032062247698 + 1.0766740474685812j,
            places=12)

    def test_bessel_airy_legendre(self):
        self.assertAlmostEqual(val("x=besselj(1,2);")[0, 0],
                               0.5767248077568734, places=12)
        self.assertAlmostEqual(
            val("x=besselh(1,1,2);")[0, 0],
            0.5767248077568734 - 0.1070324315409375j,
            places=12)
        self.assertAlmostEqual(val("x=besseli(1,2,1);")[0, 0],
                               0.21526928924893866, places=12)
        self.assertAlmostEqual(val("x=airy(2,1.5);")[0, 0],
                               1.8789415037478943, places=12)
        got = val("x=legendre(2,0.5);")[:, 0]
        np.testing.assert_allclose(
            got, [-0.125, -1.299038105676658, 2.25],
            rtol=0, atol=1e-12)
        got = val("x=legendre(3,0.5,'sch');")[:, 0]
        np.testing.assert_allclose(
            got, [-0.4375, 0.1325825214724775,
                  0.7261843774138905, 0.5134898869596325],
            rtol=0, atol=1e-7)

    def test_elliptic_expint_comb(self):
        e = env("[K,E]=ellipke(0.5);")
        self.assertAlmostEqual(e["K"][0, 0],
                               1.8540746773013719, places=12)
        self.assertAlmostEqual(e["E"][0, 0],
                               1.3506438810476755, places=12)
        e = env("[sn,cn,dn]=ellipj(0.7,0.5);")
        self.assertAlmostEqual(e["sn"][0, 0],
                               0.6243400853753144, places=7)
        self.assertAlmostEqual(
            val("x=expint(-1);")[0, 0],
            -1.8951178163559368 - 3.141592653589793j,
            places=12)
        self.assertEqual(val("x=factorial(20);")[0, 0],
                         2.43290200817664e18)
        self.assertEqual(val("x=nchoosek(10,3);")[0, 0], 120.0)
        got = val("x=nchoosek([1 2 3 4],2);")
        self.assertEqual(got.shape, (6, 2))

    def test_shapes_and_errors(self):
        self.assertEqual(val("x=beta([1;2],[3 4]);").shape,
                         (2, 2))
        self.assertEqual(val("x=erf([]);").shape, (0, 0))
        for src in ("x=betainc(1.5,2,3);",
                    "x=gammainc(1,-2);",
                    "x=legendre(2,1.5);",
                    "x=ellipke(2);",
                    "x=factorial(0.5);",
                    "x=nchoosek(5,7);",
                    "x=gamma('a');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestCoreDefects226(unittest.TestCase):
    def test_erfinv_erfcinv_out_of_domain_nan(self):
        for src in ("x=erfinv(2);", "x=erfinv(-2);",
                    "x=erfinv(Inf);", "x=erfcinv(-1);",
                    "x=erfcinv(3);", "x=erfcinv(Inf);"):
            got = val(src)
            self.assertTrue(np.isnan(got[0, 0]), src)
            self.assertFalse(np.iscomplexobj(got), src)

    def test_complex_gammaln_beta_betaln(self):
        self.assertAlmostEqual(
            val("x=gammaln(1+1i);")[0, 0],
            -0.6509231993018592 - 0.30164032046753286j,
            places=12)
        self.assertAlmostEqual(val("x=beta(1+1i,2);")[0, 0],
                               0.1 - 0.3j, places=12)
        self.assertAlmostEqual(
            val("x=betaln(1+1i,2);")[0, 0],
            -1.1512925464970234 - 1.2490457723982542j,
            places=12)

    def test_polygamma_complex(self):
        self.assertAlmostEqual(
            val("x=psi(1,1+1i);")[0, 0],
            0.4630000966227638 - 0.7942335427593189j,
            places=12)
        self.assertAlmostEqual(
            val("x=psi(0,1+1i);")[0, 0],
            0.09465032062247698 + 1.0766740474685812j,
            places=12)

    def test_besselh_default_kind(self):
        self.assertAlmostEqual(
            val("x=besselh(1,2);")[0, 0],
            0.5767248077568734 - 0.1070324315409375j,
            places=12)

    def test_bessely_negative_order(self):
        self.assertAlmostEqual(val("x=bessely(-1.5,2);")[0, 0],
                               -0.49129377868716273, places=12)
        self.assertAlmostEqual(val("x=bessely(-2,1);")[0, 0],
                               -1.6506826068162548, places=12)

    def test_scaled_bessel_zero_and_inf(self):
        self.assertEqual(val("x=bessely(1,0,1);")[0, 0],
                         -math.inf)
        self.assertEqual(val("x=besselj(-0.5,0,1);")[0, 0],
                         math.inf)
        self.assertEqual(val("x=besseli(-0.5,0,1);")[0, 0],
                         math.inf)
        self.assertEqual(val("x=besseli(1,Inf);")[0, 0],
                         math.inf)
        got = val("x=besselj(1,Inf);")
        self.assertTrue(np.isnan(got[0, 0]))
        self.assertFalse(np.iscomplexobj(got))

    def test_gammainc_scaledlower_extreme(self):
        self.assertAlmostEqual(
            val("x=gammainc(0.001,100,'scaledlower');")[0, 0],
            1.0000099010871684, places=12)

    def test_real_nan_stays_real(self):
        got = val("x=psi(-1);")
        self.assertTrue(np.isnan(got[0, 0]))
        self.assertFalse(np.iscomplexobj(got))


if __name__ == "__main__":
    unittest.main()
