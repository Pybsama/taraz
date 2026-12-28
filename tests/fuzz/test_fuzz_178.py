#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 178 guard: gradient / del2 / trapz / cumtrapz.

Witness: fuzz_178.py, seeded differential fuzz against the
MathWorks contract implemented independently in the harness --
858/1642 mismatches before on seed 178178, 396/1642 after.
462 of the before-mismatches were del2 undefined; del2 is
implemented in ext_fuzz178.py and its classes are 0 after on
seeds 178178 / 2718 / 42 (396 / 386 / 392 total remaining).

The remaining 396 are core mr.py defects an ext module cannot
override.  TestCoreDefects178 encodes the correct MATLAB
behaviour for each class and is RED (6 tests) until the
coordinator fixes mr.py:
  1. gradient nonuniform interior uses NumPy's weighted
     formula, not MATLAB's (F(i+1)-F(i-1))/(x(i+1)-x(i-1))
     (208 fuzz cases).
  2. gradient rejects N-D arrays and >2 outputs (60 cases).
  3. gradient of an empty array returns scalar 0 (4 cases).
  4. trapz/cumtrapz scalar spacing trapz(h,Y) errors (80).
  5. trapz/cumtrapz dim > ndims errors instead of zeros of
     Y's size (4 cases).
  6. trapz drops the integrated dimension of an N-D array
     instead of reducing it to size 1, and trapz([]) is 1x0
     instead of scalar 0 (41 cases).
"""
import unittest
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")


def run(src):
    return mr.run_source(src).env


def arr(src, name="y"):
    return np.asarray(run(src)[name], dtype=complex)


class TestDel2(unittest.TestCase):
    def test_mathworks_anchor(self):
        y = arr("y=4*del2([1 3 6 10 16 18 29]);").real
        np.testing.assert_allclose(
            y, [[1, 1, 1, 2, -4, 9, 22]], rtol=0, atol=1e-12)

    def test_quadratic_matrix_is_one(self):
        y = arr("[a,b]=meshgrid(-4:4,-3:3); "
                "y=del2(a.^2+b.^2);").real
        np.testing.assert_allclose(y, np.ones((7, 9)), atol=1e-12)

    def test_vector_spacing_scalar_and_coords(self):
        # U = x.^2 sampled at x = 0,1,3: U'' = 2, del2 = 2/4
        y = arr("y=del2([0 1 9],[0 1 3]);").real
        np.testing.assert_allclose(y, [[0.5, 0.5, 0.5]],
                                   atol=1e-12)
        y = arr("y=del2([0 1 4 9],1);").real
        np.testing.assert_allclose(y, [[0.5, 0.5, 0.5, 0.5]],
                                   atol=1e-12)

    def test_column_orientation_kept(self):
        y = arr("y=del2([0;1;4;9]);").real
        self.assertEqual(y.shape, (4, 1))
        np.testing.assert_allclose(y, 0.5, atol=1e-12)

    def test_matrix_hx_hy(self):
        # U = x.^2 + 2*y.^2 on hx=1, hy=0.5 grid:
        # del2 = (2 + 4)/4 = 1.5 everywhere
        y = arr("[a,b]=meshgrid(0:3,0:0.5:1.5); "
                "y=del2(a.^2+2*b.^2,1,0.5);").real
        np.testing.assert_allclose(y, 1.5, atol=1e-12)

    def test_nd_divisor_six(self):
        # U = x.^2+y.^2+z.^2: 6*del2 = 2+2+2
        y = arr("[a,b,c]=meshgrid(0:2,0:2,0:2); "
                "y=del2(a.^2+b.^2+c.^2);").real
        self.assertEqual(y.shape, (3, 3, 3))
        np.testing.assert_allclose(y, 1.0, atol=1e-12)

    def test_complex_and_nan_propagate(self):
        y = arr("y=del2([0 1i 4i]);")
        np.testing.assert_allclose(y, [[0.5j, 0.5j, 0.5j]],
                                   atol=1e-12)
        y = arr("y=del2([1 NaN 3 4]);").real
        self.assertTrue(np.isnan(y).all())

    def test_edge_extrapolation(self):
        # second diffs of [0 0 1 3]: interior 1, 1 -> edges 1, 1
        y = arr("y=4*del2([0 0 1 3]);").real
        np.testing.assert_allclose(y, [[1, 1, 1, 1]], atol=1e-12)
        # cubic: second diffs 6, 12 -> edges 0, 18
        y = arr("y=4*del2([0 1 8 27]);").real
        np.testing.assert_allclose(y, [[0, 6, 12, 18]],
                                   atol=1e-12)

    def test_errors(self):
        for src in ["y=del2();", "y=del2(5);", "y=del2([]);",
                    "y=del2([1 2]);", "y=del2([1 2;3 4]);",
                    "y=del2([1 2 3],0);",
                    "y=del2([1 2 3],[0 0 1]);",
                    "y=del2([1 2 3],[0 1]);",
                    "y=del2([1 2 3;4 5 6],[0 1 2]);",
                    "y=del2([1 2 3;4 5 6],1,1,1);",
                    "y=del2('abc');", "y=del2([1 2 3],Inf);"]:
            with self.assertRaises(mr.EvalError, msg=src):
                run(src)


class TestFamilyGreen(unittest.TestCase):
    """Behaviour already correct before this step; pinned so a
    core fix for the red classes cannot regress it."""

    def test_gradient_uniform(self):
        y = arr("y=gradient([1 4 9 16]);").real
        np.testing.assert_allclose(y, [[3, 4, 6, 7]], atol=1e-12)
        env = run("[y,z]=gradient([1 2 3;4 5 6]);")
        np.testing.assert_allclose(np.asarray(env["y"]), 1)
        np.testing.assert_allclose(np.asarray(env["z"]), 3)

    def test_trapz_cumtrapz_basic(self):
        self.assertEqual(arr("y=trapz([1 2 3]);").real[0, 0], 4)
        y = arr("y=cumtrapz([0 1 3],[1 2 4]);").real
        np.testing.assert_allclose(y, [[0, 1.5, 7.5]])
        y = arr("y=trapz([1 2;3 4],2);").real
        np.testing.assert_allclose(y, [[1.5], [3.5]])


class TestCoreDefects178(unittest.TestCase):
    """RED until mr.py is fixed; each test is one defect class
    with its minimal repro (see module docstring for counts)."""

    def test_gradient_nonuniform_interior(self):
        # MATLAB: (8-0)/(3-0) = 8/3; Taraz (np.gradient): 11/6
        y = arr("y=gradient([0 1 8],[0 1 3]);").real
        np.testing.assert_allclose(y, [[1, 8 / 3, 3.5]],
                                   rtol=1e-12)

    def test_gradient_nd(self):
        env = run("[y,z,w]=gradient(ones(2,2,2));")
        for name in "yzw":
            self.assertEqual(np.asarray(env[name]).shape,
                             (2, 2, 2))
            np.testing.assert_allclose(
                np.asarray(env[name], dtype=float), 0)

    def test_gradient_empty(self):
        self.assertEqual(arr("y=gradient([]);").shape, (0, 0))
        self.assertEqual(
            arr("y=gradient(zeros(0,3));").shape, (0, 3))

    def test_trapz_scalar_spacing(self):
        self.assertEqual(arr("y=trapz(2,[1 2 3]);").real[0, 0],
                         8)
        y = arr("y=cumtrapz(2,[1 2 3]);").real
        np.testing.assert_allclose(y, [[0, 3, 8]])

    def test_trapz_dim_beyond_ndims(self):
        y = arr("y=trapz([1 2;3 4],3);").real
        np.testing.assert_allclose(y, np.zeros((2, 2)))
        y = arr("y=cumtrapz([1 2;3 4],3);").real
        np.testing.assert_allclose(y, np.zeros((2, 2)))

    def test_trapz_nd_shape_and_empty(self):
        y = arr("y=trapz(ones(2,3,4));").real
        self.assertEqual(y.shape, (1, 3, 4))
        np.testing.assert_allclose(y, 1)
        y = arr("y=trapz([]);").real
        self.assertEqual(y.shape, (1, 1))
        self.assertEqual(y[0, 0], 0)


if __name__ == "__main__":
    unittest.main()
