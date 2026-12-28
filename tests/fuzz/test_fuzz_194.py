#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 194 guard: accumarray.

Witness: fuzz_194.py, seeded differential fuzz against an
independent reference from the documented MathWorks/Octave
contract -- 1,700 cases per seed (194194/2718/42), mismatches
285/314/311 (910/5,100).  The ordinary contract is exact
(core_1d, core_2d, fun_handles, fillval, sparse, custom: 0
mismatches per seed); every mismatch is a core mr.py defect an
ext module cannot override (the loader raises on a name
collision), classified in ext_fuzz194.py.

TestAccumarrayGreen pins the correct behaviour.
TestCoreDefects194 encodes the correct MATLAB behaviour for
each defect class (red until the coordinator applies the
mr.py patches in ext_fuzz194.py):
  1. row-vector subs is one multi-dimensional subscript.
  2. complex sum crashes (TypeError).
  3. fsum overflow crashes / Inf-Inf errors instead of
     Inf/NaN.
  4. trailing singleton dimensions survive.
  5. empty subs lose their column count.
  6. logical @min/@max class and fill.
  7. cell-returning fun rejected beyond 2-D.
  8. error contract: complex subs/sz, matrix val, column
     sz, char/non-scalar issparse accepted; cell fillval
     crashes.
"""
import unittest

import numpy as np

import mr


def val(src, name="x"):
    return mr.run_source(src).env[name]


class TestAccumarrayGreen(unittest.TestCase):
    def test_core_forms(self):
        x = val("x = accumarray([1;2;4;2;4], 101:105);")
        self.assertTrue(np.array_equal(x, [[101], [206], [0],
                                           [208]]))
        x = val("x = accumarray([1 1 1;2 1 2;2 3 2;2 1 2;"
                "2 3 2], 101:105);")
        self.assertEqual(x.shape, (2, 3, 2))
        x = val("x = accumarray([1;3], [10;30], [1 4]);")
        self.assertTrue(np.array_equal(x, [[10, 0, 30, 0]]))
        x = val("x = accumarray({[1 2 2], [1 1 2]},"
                " [10 20 30]);")
        self.assertTrue(np.array_equal(x, [[10, 0], [20, 30]]))

    def test_fun_fill_sparse(self):
        x = val("x = accumarray([1;1;2], [3;5;7], [], @mean);")
        self.assertTrue(np.array_equal(x, [[4], [7]]))
        x = val("x = accumarray([1;3], [10;30], [3 1], @prod);")
        self.assertTrue(np.array_equal(x, [[10], [0], [30]]))
        x = val("x = accumarray([1;3], [-10;-30], [3 1], @min);")
        self.assertTrue(np.array_equal(x, [[-10], [0], [-30]]))
        x = val("x = accumarray([1;1], [NaN;5], [], @min);")
        self.assertEqual(x[0, 0], 5)
        x = val("x = accumarray([1 2;2 1], [5;6], [], @min, 0,"
                " true);")
        self.assertIsInstance(x, mr.SparseArray)
        self.assertTrue(np.array_equal(x.full(),
                                       [[0, 5], [6, 0]]))
        x = val("x = accumarray([2;1;2], [10;20;30], [],"
                " @(v) v(1));")
        self.assertTrue(np.array_equal(x, [[20], [10]]))
        x = val("x = accumarray([1;3], [10;30], [3 1],"
                " @(v) {v});")
        self.assertIsInstance(x, mr.CellArray)
        self.assertEqual(x.shape, (3, 1))


class TestCoreDefects194(unittest.TestCase):
    def test_1_row_subs(self):
        x = val("x = accumarray([1 2], 10);")
        self.assertTrue(np.array_equal(x, [[0, 10]]))
        with self.assertRaises(mr.EvalError):
            val("x = accumarray([1 2], [10 20]);")

    def test_2_complex_sum(self):
        x = val("x = accumarray([1;1], [1+2i; 3]);")
        self.assertEqual(x[0, 0], 4 + 2j)
        x = val("x = accumarray([1;2], [10;20], [], @(v) true);")
        self.assertEqual(x.dtype, bool)

    def test_3_extreme_sum(self):
        x = val("x = accumarray([1;1], [1e308;1e308]);")
        self.assertEqual(x[0, 0], np.inf)
        x = val("x = accumarray([1;1;1], [Inf;-Inf;1]);")
        self.assertTrue(np.isnan(x[0, 0]))

    def test_4_trailing_singleton(self):
        x = val("x = accumarray([1 1 1;2 2 1], [10;20]);")
        self.assertEqual(x.shape, (2, 2))

    def test_5_empty_subs_columns(self):
        x = val("x = accumarray(zeros(0,2), [], [2 3]);")
        self.assertEqual(x.shape, (2, 3))
        x = val("x = accumarray(zeros(0,3), 1, [2 3 4]);")
        self.assertEqual(x.shape, (2, 3, 4))

    def test_6_logical_min_max(self):
        x = val("x = accumarray([1;3], [true;true], [3 1],"
                " @min);")
        self.assertEqual(x.dtype, bool)
        self.assertTrue(np.array_equal(
            x, [[True], [False], [True]]))
        x = val("x = accumarray([1;3], [true;false], [3 1],"
                " @max);")
        self.assertTrue(np.array_equal(
            x, [[True], [True], [False]]))

    def test_7_cell_nd(self):
        x = val("x = accumarray([1 1 1;2 2 2], [10;20], [],"
                " @(v) {v});")
        self.assertIsInstance(x, mr.CellArray)
        self.assertEqual(x.shape, (2, 2, 2))

    def test_8_error_contract(self):
        for src in ("x = accumarray([1+2i;2], [1;2]);",
                    "x = accumarray([1;2;1;2], [10 30;20 40]);",
                    "x = accumarray([1;2], [1;2], [2;1]);",
                    "x = accumarray([1;2], [1;2], [2+1i 1]);",
                    "x = accumarray([1;2], [1;2], [], [], 0,"
                    " 'yes');",
                    "x = accumarray([1;2], [1;2], [], [], 0,"
                    " [true true]);",
                    "x = accumarray([1;3], [1;3], [3 1], [],"
                    " {99});"):
            with self.assertRaises(mr.EvalError, msg=src):
                val(src)


if __name__ == "__main__":
    unittest.main()
