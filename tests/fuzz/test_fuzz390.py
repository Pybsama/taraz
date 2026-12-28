import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 390 elementary-math fuzz (first pass).

fuzz390_elementary.py: 1,848 cases, 53,667 elements, three seeds
(390390, 2718, 42) vs NumPy/math/sieve references and the MathWorks
contract; 1,692 mismatched before, 1,377 after adding the one
missing documented name spacing (builtins 3051 -> 3052). Remaining
catalogue D1-D5 in fuzz390-fa.md was pinned here as expectedFailure
until step 393 closed all five in ext_compat393.py (fuzz re-run
0/53667); the pins below are now plain assertions.
"""
import math
import unittest

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestSpacing390(unittest.TestCase):
    def test_values(self):
        e = env("x=spacing([0 0.5 1 2 -1]);")
        self.assertEqual(e["x"].ravel().tolist(),
                         [5e-324, 2 ** -53, 2 ** -52, 2 ** -51,
                          2 ** -52])
        self.assertEqual(val("x=exist('spacing');")[0, 0], 5)

    def test_invalid(self):
        for src in ("x=spacing('a');", "x=spacing(1,2);",
                    "x=spacing();"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_family_spot(self):
        self.assertEqual(
            val("x=sind([0 30 90 180]);").ravel().tolist(),
            [0.0, 0.5, 1.0, 0.0])
        self.assertEqual(val("x=mod(-5,3);")[0, 0], 1.0)
        self.assertTrue(math.isnan(val("x=rem(5,0);")[0, 0]))
        e = env("[g,c,d]=gcd(30,18);")
        self.assertEqual(30 * e["c"][0, 0] + 18 * e["d"][0, 0],
                         e["g"][0, 0])
        self.assertAlmostEqual(val("x=hypot(3,4);")[0, 0], 5.0)


class TestDefects390(unittest.TestCase):
    def test_d1_round_significant_decimals(self):
        self.assertEqual(
            val("x=round(123.456,2,'significant');")[0, 0], 120.0)
        self.assertAlmostEqual(
            val("x=round(123.456,2,'decimals');")[0, 0], 123.46)

    def test_d2_single_constants(self):
        self.assertAlmostEqual(val("x=eps('single');")[0, 0],
                               2 ** -23)
        self.assertAlmostEqual(val("x=flintmax('single');")[0, 0],
                               16777216.0)

    def test_d3_raw_leaks(self):
        for src in ("x=round('a');", "x=abs('a');",
                    "x=mod('a',2);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_d4_tand_270(self):
        self.assertEqual(val("x=tand(270);")[0, 0], -math.inf)

    def test_d5_eps_zero(self):
        self.assertEqual(val("x=eps(0);")[0, 0], 5e-324)


if __name__ == "__main__":
    unittest.main()
