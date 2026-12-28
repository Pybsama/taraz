#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sort/sortrows 'ComparisonMethod' + complex ordering
(Plan-2 step 169, Lane 1).

MathWorks contract (sort and sortrows pages, R2022a):
- 'ComparisonMethod' name-value: 'auto' (default) sorts real
  input by real(A) and complex input by abs(A); 'real' sorts by
  real(A) with imag(A) breaking ties; 'abs' sorts by abs(A)
  with angle(A) in (-pi, pi] breaking ties.  For real input
  under 'abs', magnitude decides and angle (0 or pi) breaks
  ties, so -3 follows 2 and +1 precedes -1.
- Complex sort therefore orders by magnitude, then phase:
  sort([1+2i 2+1i 0+1i]) = [0+1i, 2+1i, 1+2i] (equal
  magnitudes sqrt(5), angles 0.4636 < 1.1071).  'descend'
  reverses both keys while exact equals stay stable.
- sortrows direction as a cell array must hold exactly one
  entry per column being sorted on; a lone cell entry does
  not broadcast (a plain 'descend' character vector does).

Before this step sort/sortrows rejected 'ComparisonMethod'
outright, complex values silently sorted by real part alone
(float() discarding the imaginary part), and a one-entry
direction cell broadcast over every column.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


class TestComparisonMethod169(unittest.TestCase):
    def test_sort_complex_auto_magnitude_then_angle(self):
        e = env("y = sort([1+2i 2+1i 0+1i]);")
        self.assertTrue(np.allclose(
            e["y"], [[1j, 2 + 1j, 1 + 2j]]))

    def test_sort_complex_descend_reverses_angle_tie(self):
        e = env("[y, i] = sort([1+2i 2+1i 0+1i], 'descend');")
        self.assertTrue(np.allclose(
            e["y"], [[1 + 2j, 2 + 1j, 1j]]))
        self.assertTrue(np.allclose(e["i"], [[1, 2, 3]]))

    def test_sort_real_method_real_then_imag(self):
        e = env("y = sort([2+5i 2-1i 1+9i],"
                " 'ComparisonMethod', 'real');")
        self.assertTrue(np.allclose(
            e["y"], [[1 + 9j, 2 - 1j, 2 + 5j]]))

    def test_sort_abs_method_on_real_input(self):
        e = env("y = sort([-3 2 -1 1],"
                " 'ComparisonMethod', 'abs');")
        self.assertTrue(np.allclose(e["y"], [[1, -1, 2, -3]]))

    def test_sort_abs_explicit_equals_auto_complex(self):
        e = env("y = sort([1+2i 2+1i 0+1i],"
                " 'ComparisonMethod', 'abs');")
        self.assertTrue(np.allclose(
            e["y"], [[1j, 2 + 1j, 1 + 2j]]))

    def test_sortrows_comparison_real(self):
        e = env("[y, i] = sortrows([2+1i 1; 1+2i 2; 2-1i 3],"
                " 'ComparisonMethod', 'real');")
        self.assertTrue(np.allclose(e["i"], [[2], [3], [1]]))

    def test_sortrows_abs_on_real_column(self):
        e = env("[y, i] = sortrows([-3 1; 2 2; -1 3], 1,"
                " 'ComparisonMethod', 'abs');")
        self.assertTrue(np.allclose(e["i"], [[3], [2], [1]]))

    def test_sortrows_complex_default_angle_tie(self):
        e = env("[y, i] = sortrows([1+2i 1; 2+1i 2; 0+1i 3]);")
        self.assertTrue(np.allclose(e["i"], [[3], [2], [1]]))

    def test_missing_placement_with_complex_nan(self):
        e = env("y = sort([NaN+1i 1 0],"
                " 'MissingPlacement', 'first');")
        self.assertTrue(np.isnan(e["y"][0, 0].real))
        self.assertTrue(np.allclose(e["y"][0, 1:], [[0, 1]]))

    def test_direction_cell_count_must_match(self):
        with self.assertRaises(EvalError):
            env("y = sortrows([1 2; 3 4], [1 2], {'descend'});")
        with self.assertRaises(EvalError):
            env("y = sortrows([1 2; 3 4], {'descend'});")

    def test_invalid_comparison_method_errors(self):
        with self.assertRaises(EvalError):
            env("y = sort([3 1], 'ComparisonMethod', 'bogus');")
        with self.assertRaises(EvalError):
            env("y = sortrows([3 1; 1 2],"
                " 'ComparisonMethod', 'bogus');")
        with self.assertRaises(EvalError):
            env("y = sort([3 1], 'ComparisonMethod');")

    def test_plain_sort_and_direction_unchanged(self):
        e = env("[y, i] = sortrows([2 5; 1 9; 2 3], [1 -2]);"
                " z = sort([3 NaN 1], 'descend');")
        self.assertTrue(np.allclose(e["i"], [[2], [1], [3]]))
        self.assertTrue(np.isnan(e["z"][0, 0]))
        self.assertTrue(np.allclose(e["z"][0, 1:], [[3, 1]]))


if __name__ == "__main__":
    unittest.main()
