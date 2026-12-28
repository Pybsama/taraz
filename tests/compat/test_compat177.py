#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for movfun (Plan-2 step 177, Lane 1).

MathWorks contract (movfun page), the scope implemented here:
- B = movfun(func, A, k): applies func to a sliding window of
  length k over A, along the first nonsingleton dimension.
  func must return a scalar for each window.  An odd k centres
  the window on the current element; an even k centres it on
  the current and previous elements (as movmean).
- B = movfun(func, A, [kb kf]): window reaches kb elements
  backward and kf forward from the current element.
- B = movfun(func, A, k, dim): operates along dimension dim.
- 'Endpoints': 'shrink' (default; window shrinks at the ends),
  'discard' (only full windows; output shortened along dim),
  'fill' (pad with NaN), or a numeric scalar fill value.
- 'includenan' (default): NaN values stay in the window passed
  to func.  'omitnan': NaN values are removed from the window
  before func is applied.
- 'SamplePoints' exists in MATLAB but is out of scope here and
  must be rejected by name, never silently misread (the same
  decision the mov* siblings already made).

Deliberate decisions where the page is silent: the window
keeps the orientation of the slice of A it came from (row
window for a row vector, column window along dim=1); with
'omitnan' an all-NaN window calls func on an empty vector, so
@mean gives NaN and @sum gives 0, matching movmean/movsum;
a nonscalar func result is an error; logical results stay
logical, numeric results are double (complex if any result is
complex).

Before this step movfun was undefined in Taraz while every
mov* sibling (movmean/movsum/movmedian/...) existed.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def val(src):
    return env(src)["y"]


class TestMovfun177(unittest.TestCase):
    def test_mean_k3_matches_movmean_and_numpy(self):
        x = [4, 8, 6, -1, -2, -3, -1, 3, 4, 5]
        y = val("y = movfun(@mean, [4 8 6 -1 -2 -3 -1 3 4 5], 3);")
        # independent witness: plain NumPy sliding windows,
        # shrink at the ends
        ref = [np.mean(x[max(0, i - 1):i + 2]) for i in range(len(x))]
        self.assertTrue(np.allclose(y, [ref]))
        e = env("a = movfun(@mean, [4 8 6 -1 -2 -3 -1 3 4 5], 3);"
                "b = movmean([4 8 6 -1 -2 -3 -1 3 4 5], 3);")
        self.assertTrue(np.allclose(e["a"], e["b"]))

    def test_custom_anonymous_and_range(self):
        y = val("y = movfun(@(x) max(x) - min(x), [1 5 2 8], 3);")
        # windows [1 5],[1 5 2],[5 2 8],[2 8] -> ranges 4,4,6,6
        self.assertTrue(np.allclose(y, [[4, 4, 6, 6]]))

    def test_even_k_centres_on_current_and_previous(self):
        y = val("y = movfun(@sum, [1 2 3 4 5], 4);")
        # kb=2, kf=1: [1 2],[1 2 3],[1..4],[2..5],[3 4 5]
        self.assertTrue(np.allclose(y, [[3, 6, 10, 14, 12]]))
        e = env("a = movfun(@mean, [1 2 3 4 5], 4);"
                "b = movmean([1 2 3 4 5], 4);")
        self.assertTrue(np.allclose(e["a"], e["b"]))

    def test_kb_kf_pair(self):
        y = val("y = movfun(@sum, [1 2 3 4], [1 0]);")
        self.assertTrue(np.allclose(y, [[1, 3, 5, 7]]))
        y = val("y = movfun(@sum, [1 2 3 4], [0 2]);")
        self.assertTrue(np.allclose(y, [[6, 9, 7, 4]]))

    def test_column_vector_and_matrix_dim_default(self):
        y = val("y = movfun(@sum, [1; 2; 3; 4], 3);")
        self.assertTrue(np.allclose(y, [[3], [6], [9], [7]]))
        # matrix: first nonsingleton dim is 1 (down columns)
        y = val("y = movfun(@sum, [1 10; 2 20; 3 30], 3);")
        self.assertTrue(np.allclose(y, [[3, 30], [6, 60], [5, 50]]))

    def test_dim_argument(self):
        y = val("y = movfun(@sum, [1 10 100; 2 20 200], 3, 2);")
        self.assertTrue(np.allclose(y, [[11, 111, 110],
                                         [22, 222, 220]]))
        # dim beyond ndims: window of one along a singleton dim
        y = val("y = movfun(@(x) x + 1, [1 2], 3, 3);")
        self.assertTrue(np.allclose(y, [[2, 3]]))

    def test_endpoints_discard(self):
        y = val("y = movfun(@mean, [1 2 3 4], 3,"
                " 'Endpoints', 'discard');")
        self.assertTrue(np.allclose(y, [[2, 3]]))
        y = val("y = movfun(@sum, [1 2 3], [2 1],"
                " 'Endpoints', 'discard');")
        self.assertEqual(y.shape, (1, 0))

    def test_endpoints_fill_nan_and_numeric(self):
        y = val("y = movfun(@(x) sum(isnan(x)), [1 2 3], 3,"
                " 'Endpoints', 'fill');")
        self.assertTrue(np.allclose(y, [[1, 0, 1]]))
        y = val("y = movfun(@sum, [1 2 3], 3,"
                " 'Endpoints', 100);")
        self.assertTrue(np.allclose(y, [[103, 6, 105]]))
        # explicit shrink equals the default
        e = env("a = movfun(@sum, [1 2 3], 3);"
                "b = movfun(@sum, [1 2 3], 3,"
                " 'Endpoints', 'shrink');")
        self.assertTrue(np.allclose(e["a"], e["b"]))

    def test_includenan_default_and_omitnan(self):
        y = val("y = movfun(@mean, [1 NaN 3], 3);")
        self.assertTrue(np.all(np.isnan(y)))
        y = val("y = movfun(@mean, [1 NaN 3], 3, 'omitnan');")
        self.assertTrue(np.allclose(y, [[1, 2, 3]]))
        y = val("y = movfun(@mean, [1 NaN 3], 3, 'includenan');")
        self.assertTrue(np.all(np.isnan(y)))
        # omitnan all-NaN window: func sees an empty vector
        y = val("y = movfun(@sum, [NaN NaN], 3, 'omitnan');")
        self.assertTrue(np.allclose(y, [[0, 0]]))
        y = val("y = movfun(@mean, [NaN NaN], 3, 'omitnan');")
        self.assertTrue(np.all(np.isnan(y)))

    def test_window_orientation_is_slice_orientation(self):
        # deliberate decision, see module docstring
        y = val("y = movfun(@(x) size(x, 1), [1 2 3], 3);")
        self.assertTrue(np.allclose(y, [[1, 1, 1]]))
        y = val("y = movfun(@(x) size(x, 1), [1; 2; 3], 3);")
        self.assertTrue(np.allclose(y, [[2], [3], [2]]))

    def test_complex_and_logical_results(self):
        y = val("y = movfun(@(x) sum(x) * 1i, [1 2 3], 3);")
        self.assertTrue(np.allclose(y, [[3j, 6j, 5j]]))
        y = val("y = movfun(@(x) any(x > 2), [1 5 2], 3);")
        self.assertEqual(y.dtype, bool)
        self.assertTrue(np.array_equal(
            y, np.array([[True, True, True]])))

    def test_scalar_and_empty_input(self):
        y = val("y = movfun(@(x) x * 2, 21, 3);")
        self.assertTrue(np.allclose(y, [[42]]))
        y = val("y = movfun(@mean, [], 3);")
        self.assertEqual(y.size, 0)

    def test_errors(self):
        bad = [
            "y = movfun(@mean, [1 2 3]);",               # no k
            "y = movfun(@mean, [1 2 3], 0);",            # k < 1
            "y = movfun(@mean, [1 2 3], 2.5);",          # non-integer
            "y = movfun(@mean, [1 2 3], [1 -1]);",       # negative kf
            "y = movfun(@mean, [1 2 3], [1 1 1]);",      # bad pair
            "y = movfun(3, [1 2 3], 3);",                # not a handle
            "y = movfun(@(x) [x x], [1 2 3], 3);",       # nonscalar
            "y = movfun(@mean, [1 2 3], 3, 0);",         # dim < 1
            "y = movfun(@mean, [1 2 3], 3, 'bogus');",   # unknown opt
            "y = movfun(@mean, [1 2 3], 3,"
            " 'Endpoints', 'bogus');",
            "y = movfun(@mean, [1 2 3], 3, 'Endpoints');",
            "y = movfun(@mean, [1 2 3], 3,"
            " 'SamplePoints', [1 2 3]);",
            "y = movfun(@mean, 'abc', 3);",              # char A
        ]
        for src in bad:
            with self.assertRaises(EvalError, msg=src):
                env(src)

    def test_siblings_still_work(self):
        e = env("a = movmean([1 2 3 4], 3);"
                "b = movmedian([1 5 2 8], 3);"
                "c = movsum([1 2 3 4], [1 0]);")
        self.assertTrue(np.allclose(e["a"], [[1.5, 2, 3, 3.5]]))
        self.assertTrue(np.allclose(e["b"], [[3, 2, 5, 5]]))
        self.assertTrue(np.allclose(e["c"], [[1, 3, 5, 7]]))


if __name__ == "__main__":
    unittest.main()
