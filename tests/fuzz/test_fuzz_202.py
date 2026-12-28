#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 202 guard: polynomial family.

Witness: fuzz_202.py, seeded differential fuzz, NumPy values +
documented MathWorks contract, residue by reconstruction
identity -- 1,698/1,693/1,695 cases (seeds 202202/2718/42),
mismatches 375/358/392 (1,125/5,086).  The ordinary contract
is exact (polyval, polyder degree>=1, polyint, conv within
length, deconv, poly, roots, polyfit low degree, residue
forward/inverse all 0 mismatches on every seed); every
mismatch is a core mr.py defect an ext module cannot override
(the loader raises on a name collision), classified in
ext_fuzz202.py.

TestPolyGreen pins the correct behaviour.  TestCoreDefects202
encodes the correct MATLAB behaviour per defect class (red
until the coordinator applies the mr.py patches):
  1. polyder of a constant is 0.
  2. polyder(a,b) derivative of the product.
  3. [q,d] = polyder(a,b) derivative of the quotient.
  4. conv 'valid' with length(v) > length(u) is empty.
  5. conv(u,[],'same'/'valid') is zeros the size of u.
  6. deconv propagates NaN/Inf.
  7. roots of the zero polynomial is the empty column.
  8. residue fourth output e; inverse residue(r,p,k,e).
  9. residue([],[],k) is b=k, a=[1].
 10. polyfit Inf/complex degree is an EvalError, not a crash.
"""
import unittest

import numpy as np

import mr


def val(src, name="x"):
    return mr.run_source(src).env[name]


class TestPolyGreen(unittest.TestCase):
    def test_core_values(self):
        x = val("x = polyval([1 0 -2], [0 1 2;3 4 5]);")
        self.assertTrue(np.allclose(
            x, [[-2, -1, 2], [7, 14, 23]]))
        x = val("x = polyder([3 0 -2 0 1 5]);")
        self.assertTrue(np.allclose(x, [[15, 0, -6, 0, 1]]))
        x = val("x = polyint([3 0 -2], 7);")
        self.assertTrue(np.allclose(x, [[1, 0, -2, 7]]))
        x = val("x = conv([1 0 1], [2 7]);")
        self.assertTrue(np.allclose(x, [[2, 7, 2, 7]]))
        x = val("x = conv([-1 2 3 -2 0 1 2], [2 4 -1 1], 'same');")
        self.assertTrue(np.allclose(x, [[15, 5, -9, 7, 6, 7, -1]]))
        env = mr.run_source(
            "[q, r] = deconv([2 7 4 9], [1 0 1]);").env
        self.assertTrue(np.allclose(env["q"], [[2, 7]]))
        self.assertTrue(np.allclose(env["r"], [[0, 0, 2, 2]]))
        env = mr.run_source("[q, r] = deconv([1 2], [1 2 3]);").env
        self.assertTrue(np.allclose(env["q"], [[0]]))
        self.assertTrue(np.allclose(env["r"], [[1, 2]]))
        x = val("x = poly([1+2i 1-2i 3]);")
        self.assertFalse(np.iscomplexobj(x))
        self.assertTrue(np.allclose(x, [[1, -5, 11, -15]]))
        self.assertTrue(np.allclose(val("x = poly([]);"), [[1]]))
        x = val("x = roots([0 0 1 0 -1]);")
        self.assertEqual(x.shape, (2, 1))
        self.assertTrue(np.allclose(sorted(x.ravel()), [-1, 1]))
        self.assertEqual(val("x = roots([5]);").shape, (0, 1))
        x = val("x = polyfit([0 1 2 3], [1 3 7 13], 2);")
        self.assertTrue(np.allclose(x, [[1, 1, 1]]))
        env = mr.run_source(
            "[r, p, k] = residue([1 0], [1 3 2]);").env
        self.assertTrue(np.allclose(env["r"], [[-1], [2]]))
        self.assertTrue(np.allclose(env["p"], [[-1], [-2]]))
        self.assertEqual(env["k"].shape, (0, 0))
        env = mr.run_source(
            "[b, a] = residue([-1;2], [-1;-2], []);").env
        self.assertTrue(np.allclose(env["b"], [[1, 0]]))
        self.assertTrue(np.allclose(env["a"], [[1, 3, 2]]))


class TestCoreDefects202(unittest.TestCase):
    def test_1_polyder_const(self):
        for src in ("x = polyder([5]);", "x = polyder([0]);"):
            x = val(src)
            self.assertEqual(x.shape, (1, 1), src)
            self.assertEqual(x[0, 0], 0)

    def test_2_polyder_product(self):
        x = val("x = polyder([1 3 5], [2 4 6]);")
        self.assertTrue(np.allclose(x, [[8, 30, 56, 38]]))
        x = val("x = polyder([5], [1 2]);")
        self.assertTrue(np.allclose(x, [[5]]))

    def test_3_polyder_quotient(self):
        env = mr.run_source(
            "[q, d] = polyder([1 3 5], [2 4 6]);").env
        self.assertTrue(np.allclose(env["q"], [[-2, -8, -2]]))
        self.assertTrue(np.allclose(env["d"],
                                    [[4, 16, 40, 48, 36]]))

    def test_4_conv_valid_longer(self):
        self.assertEqual(
            val("x = conv([1 2], [1 2 3 4], 'valid');").shape,
            (1, 0))
        self.assertEqual(
            val("x = conv(2, [1;2;3], 'valid');").shape, (0, 1))

    def test_5_conv_empty_v(self):
        for shape in ("same", "valid"):
            x = val(f"x = conv([1 2], [], '{shape}');")
            self.assertEqual(x.shape, (1, 2), shape)
            self.assertTrue(np.allclose(x, [[0, 0]]))

    def test_6_deconv_nan_inf(self):
        env = mr.run_source("[q, r] = deconv([1 NaN], [1 1]);").env
        self.assertEqual(env["q"].shape, (1, 1))
        self.assertEqual(env["q"][0, 0], 1)
        self.assertEqual(env["r"][0, 0], 0)
        self.assertTrue(np.isnan(env["r"][0, 1]))

    def test_7_roots_zero(self):
        self.assertEqual(val("x = roots([0 0]);").shape, (0, 1))
        self.assertEqual(val("x = roots([0]);").shape, (0, 1))

    def test_8_residue_e(self):
        env = mr.run_source(
            "[r, p, k, e] = residue([1 1 1], [1 -5 8 -4]);").env
        self.assertTrue(np.allclose(env["r"], [[-2], [7], [3]]))
        self.assertTrue(np.allclose(env["p"], [[2], [2], [1]]))
        self.assertTrue(np.allclose(env["e"], [[1], [2], [1]]))
        env = mr.run_source(
            "[b, a] = residue([-2;7;3], [2;2;1], [], "
            "[1;2;1]);").env
        self.assertTrue(np.allclose(env["b"], [[1, 1, 1]]))
        self.assertTrue(np.allclose(env["a"], [[1, -5, 8, -4]]))

    def test_9_residue_inverse_empty(self):
        env = mr.run_source("[b, a] = residue([], [], [3]);").env
        self.assertTrue(np.allclose(env["b"], [[3]]))
        self.assertTrue(np.allclose(env["a"], [[1]]))

    def test_10_polyfit_degree_crash(self):
        for src in ("x = polyfit([1 2 3], [2 4 6], Inf);",
                    "x = polyfit([1 2 3], [2 4 6], 1+1i);",
                    "x = polyfit([1 2 3], [2 4 6], NaN);"):
            with self.assertRaises(mr.EvalError, msg=src):
                val(src)


if __name__ == "__main__":
    unittest.main()
