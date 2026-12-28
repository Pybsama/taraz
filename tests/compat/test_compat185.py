#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for splitapply / grouptransform / findgroups
(Plan-2 step 185, Lane 1).

MathWorks contract (splitapply, grouptransform, findgroups
pages, R2023a):
- splitapply(func,X,G): G positive integers, every integer
  1..N occurs at least once (else error); NaN in G omits the
  corresponding X values; func applied per group, outputs
  concatenated vertically (scalar per group -> N-by-1, row
  vector per group -> one row per group).
  splitapply(func,X1,...,XN,G): func gets N arguments.
  [Y1,...,YM] = splitapply(...): func returns M outputs.
- grouptransform(A,groupvars,method): array form; groups are
  unique combinations of groupvars rows; transformed data in
  place of the column vectors of A, original row order.
  Methods 'zscore' (mean 0, sample std 1), 'norm' (2-norm),
  'meancenter', 'rescale' ([0,1]), 'meanfill', 'linearfill',
  or a function handle returning an array whose first
  dimension is 1 (repeated) or the group size.
  'ReplaceValues',false appends transformed columns to A.
  [B,BG] also returns grouping values per row.
- findgroups(A): G group numbers, ID sorted unique values;
  NaN in A -> NaN in G and absent from ID.
  [G,ID1,...,IDN] = findgroups(A1,...,AN).

Before this step all three names were undefined in Taraz
(every documented call died), although fillmissing /
rmmissing / standardizeMissing / ismissing already existed.
Reference values are hand-computed from the documented
formulas, never Taraz-vs-Taraz.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def val(src):
    return np.asarray(env(src)["y"], dtype=float)


class Splitapply(unittest.TestCase):
    def test_scalar_per_group_column(self):
        y = val("y = splitapply(@mean, [1;2;3;4], [1;1;2;2]);")
        np.testing.assert_allclose(y, [[1.5], [3.5]])

    def test_group_order_by_number_not_appearance(self):
        y = val("y = splitapply(@sum, [10;1;20;2], [2;1;2;1]);")
        np.testing.assert_allclose(y, [[3], [30]])

    def test_nan_group_omitted(self):
        y = val("y = splitapply(@sum, [1;100;3;4], [1;NaN;2;2]);")
        np.testing.assert_allclose(y, [[1], [7]])

    def test_missing_group_number_errors(self):
        with self.assertRaises(EvalError):
            env("y = splitapply(@mean, [1;2;3], [1;1;3]);")

    def test_row_vector_output_per_group(self):
        y = val("y = splitapply(@(x) [mean(x) max(x)], "
                "[1;2;3;4], [1;1;2;2]);")
        np.testing.assert_allclose(y, [[1.5, 2], [3.5, 4]])

    def test_matrix_x_split_by_rows(self):
        y = val("y = splitapply(@(x) mean(x,1), "
                "[1 10; 3 20; 5 30], [1;1;2]);")
        np.testing.assert_allclose(y, [[2, 15], [5, 30]])

    def test_multiple_inputs(self):
        y = val("y = splitapply(@(h,w) mean(w./h.^2), "
                "[2;2;1;1], [8;12;3;5], [1;1;2;2]);")
        np.testing.assert_allclose(y, [[2.5], [4]])

    def test_multiple_outputs(self):
        e = env("[a,b] = splitapply(@max, [1;2;3;4], [1;1;2;2]);")
        np.testing.assert_allclose(np.asarray(e["a"], float),
                                   [[2], [4]])
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[2], [2]])


class Grouptransform(unittest.TestCase):
    def test_meancenter_original_order(self):
        y = val("y = grouptransform([10;1;20;2], [2;1;2;1], "
                "'meancenter');")
        np.testing.assert_allclose(y, [[-5], [-0.5], [5], [0.5]])

    def test_zscore_sample_std(self):
        y = val("y = grouptransform([1;3;10;20], [1;1;2;2], "
                "'zscore');")
        s = 1 / np.sqrt(2)
        np.testing.assert_allclose(y, [[-s], [s], [-s], [s]])

    def test_norm_and_rescale(self):
        y = val("y = grouptransform([3;4;0;5], [1;1;2;2], 'norm');")
        np.testing.assert_allclose(y, [[0.6], [0.8], [0], [1]])
        y = val("y = grouptransform([2;6;10;20], [1;1;1;2], "
                "'rescale');")
        np.testing.assert_allclose(y, [[0], [0.5], [1], [0]])

    def test_meanfill_linearfill(self):
        y = val("y = grouptransform([1;NaN;3;100], [1;1;1;2], "
                "'meanfill');")
        np.testing.assert_allclose(y, [[1], [2], [3], [100]])
        y = val("y = grouptransform([1;NaN;5;100], [1;1;1;2], "
                "'linearfill');")
        np.testing.assert_allclose(y, [[1], [3], [5], [100]])

    def test_handle_broadcast_and_full(self):
        y = val("y = grouptransform([1;2;3;4], [1;1;2;2], "
                "@(x) mean(x));")
        np.testing.assert_allclose(y, [[1.5], [1.5], [3.5], [3.5]])
        y = val("y = grouptransform([1;2;3;4], [1;1;2;2], "
                "@(x) x - min(x));")
        np.testing.assert_allclose(y, [[0], [1], [0], [1]])

    def test_matrix_columns_and_replace_values(self):
        y = val("y = grouptransform([1 10; 3 20], [1;1], "
                "'meancenter', 'ReplaceValues', false);")
        np.testing.assert_allclose(
            y, [[1, 10, -1, -5], [3, 20, 1, 5]])

    def test_second_output_grouping_values(self):
        e = env("[b,bg] = grouptransform([1;2;3], [7;7;9], "
                "'meancenter');")
        np.testing.assert_allclose(np.asarray(e["bg"], float),
                                   [[7], [7], [9]])


class Findgroups(unittest.TestCase):
    def test_basic_sorted_id(self):
        e = env("[g,id] = findgroups([20;10;20;30]);")
        np.testing.assert_allclose(np.asarray(e["g"], float),
                                   [[2], [1], [2], [3]])
        np.testing.assert_allclose(np.asarray(e["id"], float),
                                   [[10], [20], [30]])

    def test_nan_group(self):
        e = env("[g,id] = findgroups([10;NaN;10]);")
        g = np.asarray(e["g"], float)
        self.assertEqual(g[0, 0], 1)
        self.assertTrue(np.isnan(g[1, 0]))
        np.testing.assert_allclose(np.asarray(e["id"], float),
                                   [[10]])

    def test_two_grouping_variables(self):
        e = env("[g,a,b] = findgroups([1;1;2], [5;6;5]);")
        np.testing.assert_allclose(np.asarray(e["g"], float),
                                   [[1], [2], [3]])
        np.testing.assert_allclose(np.asarray(e["a"], float),
                                   [[1], [1], [2]])
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[5], [6], [5]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
