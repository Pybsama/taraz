#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 393 guard: elementary-math defects D1-D5 of
fuzz390-fa.md (1377/53667 elements mismatched before), closed
in ext_compat393.py.  Witnesses are the documented MathWorks
contracts catalogued there:

- D1 round(x,n,'significant'|'decimals') three-input form;
  significant needs a positive integer n, ties away from zero.
- D2 eps/realmax/realmin/flintmax 'single' (and 'double')
  forms, single-precision values.
- D3 round/abs/mod on text raise EvalError, no raw leak.
- D4 tand(270) = -Inf (tand(90) = Inf), pole sign follows
  the exact sine sign at every odd multiple of 90.
- D5 eps(0) is the smallest denormal 5e-324.
No new builtin names (3052 before and after).
"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return env(src)[var]


class TestRound393(unittest.TestCase):
    def test_d1_catalogue_examples(self):
        self.assertEqual(
            val("x=round(123.456,2,'significant');")[0, 0], 120.0)
        self.assertAlmostEqual(
            val("x=round(123.456,2,'decimals');")[0, 0], 123.46)

    def test_d1_significant_values(self):
        e = env("x=round([123.456 -123.456 0.00123456 0 "
                "999 125 0.125],2,'significant');")
        np.testing.assert_allclose(
            e["x"].ravel(),
            [120.0, -120.0, 0.0012, 0.0, 1000.0, 130.0, 0.13],
            rtol=1e-12)
        self.assertEqual(
            val("x=round(123456,3,'significant');")[0, 0],
            123000.0)
        self.assertEqual(
            val("x=round(9.99,1,'significant');")[0, 0], 10.0)
        e = env("x=round([inf -inf nan],2,'significant');")
        self.assertEqual(e["x"][0, 0], math.inf)
        self.assertEqual(e["x"][0, 1], -math.inf)
        self.assertTrue(math.isnan(e["x"][0, 2]))

    def test_d1_decimals_values(self):
        self.assertEqual(
            val("x=round(12345,-2,'decimals');")[0, 0], 12300.0)
        e = env("x=round([1.005 2.5 -2.5],0,'decimals');")
        np.testing.assert_allclose(e["x"].ravel(),
                                   [1.0, 3.0, -3.0])
        e = env("x=round(1.234+2.345i,2,'decimals');")
        self.assertAlmostEqual(e["x"][0, 0].real, 1.23)
        self.assertAlmostEqual(e["x"][0, 0].imag, 2.35)
        e = env("x=round(123.4+0.001234i,2,'significant');")
        self.assertAlmostEqual(e["x"][0, 0].real, 120.0)
        self.assertAlmostEqual(e["x"][0, 0].imag, 0.0012)

    def test_d1_invalid(self):
        for src in ("x=round(1.234,2,'bogus');",
                    "x=round(1.234,0,'significant');",
                    "x=round(1.234,-1,'significant');",
                    "x=round(1.234,1.5,'significant');",
                    "x=round(1.234,1.5,'decimals');",
                    "x=round(1.234,2,3);",
                    "x=round(1.234,2,'decimals',4);",
                    "x=round('a',2,'decimals');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d1_two_input_unchanged(self):
        e = env("x=round([1.5 -1.5 2.5 123.456],0);"
                "y=round(123.456,2);")
        np.testing.assert_allclose(e["x"].ravel(),
                                   [2.0, -2.0, 3.0, 123.0])
        self.assertAlmostEqual(e["y"][0, 0], 123.46)


class TestSingleConstants393(unittest.TestCase):
    def test_d2_single_values(self):
        cases = (("eps", 2.0 ** -23),
                 ("realmax", float(np.finfo(np.float32).max)),
                 ("realmin", float(np.finfo(np.float32).tiny)),
                 ("flintmax", 16777216.0))
        for name, want in cases:
            v = val(f"x={name}('single');")
            self.assertEqual(v.dtype, np.float32, name)
            self.assertEqual(float(v[0, 0]), want, name)

    def test_d2_double_and_bare_unchanged(self):
        cases = (("eps", 2.0 ** -52),
                 ("realmax", float(np.finfo(float).max)),
                 ("realmin", float(np.finfo(float).tiny)),
                 ("flintmax", 2.0 ** 53))
        for name, want in cases:
            for src in (f"x={name}('double');", f"x={name}();",
                        f"x={name};"):
                v = val(src)
                self.assertEqual(v.dtype, np.float64, src)
                self.assertEqual(float(v[0, 0]), want, src)

    def test_d2_invalid(self):
        for src in ("x=eps('bogus');", "x=realmax('bogus');",
                    "x=realmin(1);", "x=flintmax(1);",
                    "x=eps(1,2);", "x=realmax('single','x');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d5_eps_zero_and_spacing(self):
        e = env("x=eps([0 0.5 1 2 -1]);")
        self.assertEqual(e["x"].ravel().tolist(),
                         [5e-324, 2 ** -53, 2 ** -52, 2 ** -51,
                          2 ** -52])
        self.assertEqual(val("x=eps(0);")[0, 0], 5e-324)
        v = val("x=eps(single([0 1]));")
        self.assertEqual(v.dtype, np.float32)
        self.assertEqual(float(v[0, 0]),
                         float(np.nextafter(np.float32(0),
                                            np.float32(1))))
        self.assertEqual(float(v[0, 1]), 2.0 ** -23)


class TestRawLeaks393(unittest.TestCase):
    def test_d3_text_inputs(self):
        for src in ("x=round('a');", "x=abs('a');",
                    "x=mod('a',2);", "x=mod(5,'a');",
                    "x=abs(\"a\");", "x=round(\"a\");"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d3_numeric_unchanged(self):
        e = env("x=abs([-2 3]); y=mod([-5 5],3);"
                "z=round([1.4 1.5]);")
        np.testing.assert_allclose(e["x"].ravel(), [2.0, 3.0])
        np.testing.assert_allclose(e["y"].ravel(), [1.0, 2.0])
        np.testing.assert_allclose(e["z"].ravel(), [1.0, 2.0])
        self.assertEqual(val("x=abs(3+4i);")[0, 0], 5.0)


class TestTand393(unittest.TestCase):
    def test_d4_pole_signs(self):
        e = env("x=tand([90 270 -90 -270 450 630]);")
        self.assertEqual(e["x"].ravel().tolist(),
                         [math.inf, -math.inf, -math.inf,
                          math.inf, math.inf, -math.inf])

    def test_d4_exact_and_random_unchanged(self):
        e = env("x=tand([0 45 180 360]); y=tand(30);")
        np.testing.assert_allclose(e["x"].ravel(),
                                   [0.0, 1.0, 0.0, 0.0],
                                   atol=1e-15)
        self.assertAlmostEqual(e["y"][0, 0],
                               math.tan(math.radians(30)),
                               places=12)
        self.assertEqual(val("x=cotd(180);")[0, 0], -math.inf)


class TestArity393(unittest.TestCase):
    def test_builtin_count(self):
        self.assertEqual(len(mr.BUILTINS), 3054)


if __name__ == "__main__":
    unittest.main()
