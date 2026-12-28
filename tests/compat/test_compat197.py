#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for rmmissing / ismissing / standardizeMissing
documented-contract gaps (Plan-2 step 197, Lane 1), flagged
at step 185.

Probing the pre-step code against the MathWorks pages
(rmmissing, ismissing, standardizeMissing) found:
- rmmissing(A, dim) positional dim was an error (only the
  non-documented 'Dimension', dim name-value worked), and
  dim=2 was rejected for string/categorical arrays and
  rmmissing on datetime/duration arrays was an error.
- rmmissing on a cellstr kept '' rows: '' is the standard
  missing value for a cell array of character vectors.
- rmmissing(A, 'MinNumMissing', n) on a vector ignored n
  (row-vector shortcut removed NaN elements anyway), and
  the TF output was always a column vector.
- rmmissing(T, 'DataVariables', vars) was rejected.
- ismissing on a cellstr was an error; ismissing(A,
  indicator) (documented second input) was an error.
- standardizeMissing on a cellstr was an error; on a table
  with mixed indicators {-99, 'N/A'} the numeric sentinel
  was silently not applied; 'DataVariables' was rejected.
- Complex data was silently cast to real by rmmissing and
  standardizeMissing (imaginary part discarded).

Reference values hand-computed from the documented
semantics.  The phase-577 Taraz extensions ('Dimension',
'OutlierMethod', third info output) are pinned, not removed.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


class TestRmmissingDim197(unittest.TestCase):
    def test_positional_dim_rows_and_columns(self):
        e = env("[y, tf] = rmmissing([1 NaN 3; 4 5 6], 2);")
        self.assertTrue(np.allclose(e["y"], [[1, 3], [4, 6]]))
        self.assertEqual(e["tf"].shape, (1, 3))
        self.assertEqual(e["tf"].tolist(), [[False, True, False]])
        e = env("[y, tf] = rmmissing([1 NaN; 4 5; 6 7], 1);")
        self.assertTrue(np.allclose(e["y"], [[4, 5], [6, 7]]))
        self.assertEqual(e["tf"].shape, (3, 1))
        self.assertEqual(e["tf"].tolist(),
                         [[True], [False], [False]])

    def test_dim_with_min_num_missing(self):
        e = env("y = rmmissing([1 NaN 3; 4 NaN NaN], 2,"
                " 'MinNumMissing', 2);")
        self.assertTrue(np.allclose(e["y"],
                                    [[1, 3], [4, np.nan]],
                                    equal_nan=True))
        e = env('y = rmmissing([1 NaN; NaN NaN; 5 6],'
                ' "MinNumMissing", 2);')
        self.assertEqual(e["y"].shape, (2, 2))

    def test_vector_min_num_missing_and_tf_shape(self):
        # Each vector element holds one value, so with
        # MinNumMissing 2 nothing is removed.
        e = env("y = rmmissing([1 NaN 3], 'MinNumMissing', 2);")
        self.assertEqual(e["y"].shape, (1, 3))
        e = env("[y, tf] = rmmissing([1 NaN 3 NaN 5]);")
        self.assertTrue(np.allclose(e["y"], [[1, 3, 5]]))
        self.assertEqual(e["tf"].shape, (1, 5))
        self.assertEqual(e["tf"].tolist(),
                         [[False, True, False, True, False]])
        e = env("[y, tf] = rmmissing([1; NaN; 3]);")
        self.assertEqual(e["tf"].shape, (3, 1))

    def test_explicit_dim_on_vector_is_matrix_semantics(self):
        # dim=1 on a row vector: the single row has a missing
        # value, so the row goes (0x3).  dim=2 removes the
        # missing columns (elements).
        e = env("y = rmmissing([1 NaN 3], 1);")
        self.assertEqual(e["y"].shape, (0, 3))
        e = env("y = rmmissing([1 NaN 3], 2);")
        self.assertTrue(np.allclose(e["y"], [[1, 3]]))
        e = env("y = rmmissing([1; NaN; 3], 2);")
        self.assertEqual(e["y"].shape, (3, 0))

    def test_grid_and_cellstr_dim2(self):
        e = env('y = rmmissing(["a" missing; "b" "c"], 2);')
        self.assertEqual(e["y"].data, [["a"], ["b"]])
        e = env("y = rmmissing({'a',''; 'b','c'}, 2);")
        self.assertEqual(e["y"].data, [["a"], ["b"]])
        e = env("c = categorical({'a','b'; 'c','d'});"
                " c(1,2) = missing; y = rmmissing(c, 2);")
        self.assertEqual(e["y"].data, [["a"], ["c"]])

    def test_cellstr_empty_is_missing(self):
        e = env("[y, tf] = rmmissing({'a'; ''; 'b'});")
        self.assertEqual(e["y"].data, [["a"], ["b"]])
        self.assertEqual(e["tf"].tolist(),
                         [[False], [True], [False]])
        e = env("y = rmmissing({'a','', 'b'});")
        self.assertEqual(e["y"].data, [["a", "b"]])

    def test_datetime_duration_rows(self):
        e = env("d = [datetime(2026,1,1) NaT;"
                " datetime(2026,1,3) datetime(2026,1,4)];"
                " [y, tf] = rmmissing(d);")
        self.assertEqual(e["y"].shape, (1, 2))
        self.assertEqual(e["tf"].tolist(), [[True], [False]])
        e = env("y = rmmissing([hours(1) hours(NaN);"
                " hours(2) hours(3)], 2);")
        self.assertEqual(e["y"].shape, (2, 1))

    def test_complex_preserved(self):
        e = env("y = rmmissing([1+2i 3; NaN 4]);")
        self.assertTrue(np.iscomplexobj(e["y"]))
        self.assertTrue(np.allclose(e["y"], [[1 + 2j, 3]]))

    def test_table_data_variables(self):
        src = ("T = table([1;NaN;3], [4;5;6],"
               " 'VariableNames', {'x','z'}); ")
        # Only z inspected: no missing there, all rows kept.
        e = env(src + "y = rmmissing(T, 'DataVariables', 'z');")
        self.assertEqual(e["y"].height, 3)
        e = env(src + "[y, tf] = rmmissing(T,"
                      " 'DataVariables', {'x'});")
        self.assertEqual(e["y"].height, 2)
        self.assertEqual(e["tf"].tolist(),
                         [[False], [True], [False]])
        e = env(src + "y = rmmissing(T, 'DataVariables', 1,"
                      " 'MinNumMissing', 1);")
        self.assertEqual(e["y"].height, 2)

    def test_table_cellstr_column_empty_counts(self):
        e = env("T = table([1;2;3], {'a';'';'c'});"
                " y = rmmissing(T);")
        self.assertEqual(e["y"].height, 2)
        self.assertTrue(np.allclose(e["y"].cols[0], [[1], [3]]))

    def test_bad_dim_and_option_rejected(self):
        for src in ("y = rmmissing([1 NaN], 0);",
                    "y = rmmissing([1 NaN], 1.5);",
                    "y = rmmissing([1 NaN], 'Bogus', 1);",
                    "y = rmmissing([1 NaN], 2, 'Dimension', 1);"):
            with self.assertRaises(EvalError, msg=src):
                env(src)

    def test_phase577_extensions_pinned(self):
        e = env("y = rmmissing([1 NaN 3; 4 5 6],"
                " 'Dimension', 2);")
        self.assertTrue(np.allclose(e["y"], [[1, 3], [4, 6]]))
        e = env("[y, tf, info] = rmmissing([1;2;3;4;5;100],"
                " 'OutlierMethod', 'median');")
        self.assertTrue(np.allclose(e["y"].ravel(),
                                    [1, 2, 3, 4, 5]))
        self.assertEqual(float(e["info"].data[0][0]
                               ["removedCount"][0, 0]), 1)


class TestIsmissing197(unittest.TestCase):
    def test_cellstr(self):
        e = env("b = ismissing({'a','','b'; 'c','d',''});")
        self.assertEqual(e["b"].tolist(),
                         [[False, True, False],
                          [False, False, True]])
        e = env("b = ismissing({'a', missing});")
        self.assertEqual(e["b"].tolist(), [[False, True]])

    def test_indicator_numeric(self):
        e = env("b = ismissing([1 -99 NaN 2], -99);")
        self.assertEqual(e["b"].tolist(),
                         [[False, True, True, False]])
        e = env("b = ismissing([1 -99 2 999], [-99 999]);")
        self.assertEqual(e["b"].tolist(),
                         [[False, True, False, True]])

    def test_indicator_text(self):
        e = env("b = ismissing({'a','N/A',''}, 'N/A');")
        self.assertEqual(e["b"].tolist(),
                         [[False, True, True]])
        e = env('b = ismissing(["a" "N/A" "" missing], "N/A");')
        self.assertEqual(e["b"].tolist(),
                         [[False, True, False, True]])
        e = env('b = ismissing(["a" ""], "");')
        self.assertEqual(e["b"].tolist(), [[False, True]])

    def test_indicator_datetime_categorical(self):
        e = env("d = [datetime(2026,1,1) datetime(2026,1,2) NaT];"
                " b = ismissing(d, datetime(2026,1,1));")
        self.assertEqual(e["b"].tolist(),
                         [[True, False, True]])
        e = env("c = categorical({'a','b'}); c(2) = missing;"
                " b = ismissing(c, 'a');")
        self.assertEqual(e["b"].tolist(), [[True, True]])

    def test_standard_forms_pinned(self):
        e = env('b = ismissing(["a" missing ""]);')
        self.assertEqual(e["b"].tolist(),
                         [[False, True, False]])
        e = env("b = ismissing([datetime(2026,1,1) NaT]);")
        self.assertEqual(e["b"].tolist(), [[False, True]])
        e = env("b = ismissing([hours(1) hours(NaN)]);")
        self.assertEqual(e["b"].tolist(), [[False, True]])
        e = env("b = ismissing([1 NaN; Inf 2]);")
        self.assertEqual(e["b"].tolist(),
                         [[False, True], [False, False]])
        e = env("b = ismissing(table([1;NaN],"
                " [\"a\";missing]));")
        self.assertEqual(e["b"].tolist(),
                         [[False, False], [True, True]])


class TestStandardizeMissing197(unittest.TestCase):
    def test_cellstr(self):
        e = env("y = standardizeMissing({'a','N/A','b'},"
                " 'N/A'); b = ismissing(y);")
        self.assertEqual(e["y"].data, [["a", "", "b"]])
        self.assertEqual(e["b"].tolist(),
                         [[False, True, False]])
        e = env("y = standardizeMissing({'a','NA','N/A'},"
                " {'NA','N/A'});")
        self.assertEqual(e["y"].data, [["a", "", ""]])

    def test_table_mixed_indicators(self):
        e = env("T = table([1;-99;3], [\"a\";\"N/A\";\"b\"],"
                " 'VariableNames', {'x','s'});"
                " y = standardizeMissing(T, {-99, 'N/A'});")
        self.assertTrue(np.isnan(e["y"].cols[0][1, 0]))
        self.assertEqual(e["y"].cols[1].data,
                         [["a"], [None], ["b"]])

    def test_table_data_variables(self):
        src = ("T = table([-99;1], [-99;2],"
               " 'VariableNames', {'x','z'}); ")
        e = env(src + "y = standardizeMissing(T, -99,"
                      " 'DataVariables', 'x');")
        self.assertTrue(np.isnan(e["y"].cols[0][0, 0]))
        self.assertEqual(e["y"].cols[1][0, 0], -99)
        e = env(src + "y = standardizeMissing(T, -99,"
                      " 'DataVariables', [true false]);")
        self.assertTrue(np.isnan(e["y"].cols[0][0, 0]))
        self.assertEqual(e["y"].cols[1][0, 0], -99)

    def test_complex_and_categorical_pinned(self):
        e = env("y = standardizeMissing([1+2i -99], -99);")
        self.assertTrue(np.iscomplexobj(e["y"]))
        self.assertEqual(e["y"][0, 0], 1 + 2j)
        self.assertTrue(np.isnan(e["y"][0, 1].real))
        e = env("y = standardizeMissing("
                "categorical({'a','b'}), 'a');")
        self.assertEqual(e["y"].data, [[None, "b"]])


if __name__ == "__main__":
    unittest.main()
