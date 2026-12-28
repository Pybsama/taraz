#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for the unique ic/legacy contract (Plan-2 step 161).

MathWorks' unique page (R2026b) documents ia and ic as column
vectors, always: the worked example [C,ia,ic] = unique([9 2 9 5])
gives C 1x3, ia 3x1 = [2;4;1] and ic 4x1 = [3;1;3;2].  For a
matrix or array A(:) = C(ic), so ic is the column-major mapping
flattened into a column, whatever A's shape or orientation --
row vector, matrix, N-D array, cellstr, char, string, datetime
or categorical alike; empty inputs give 0x1 index columns.

The documented 'legacy' flag preserves the R2012b-and-earlier
behaviour: ia and ic are row vectors and ia holds the last
occurrence -- unique([9 9 1],'legacy') gives C = [1 9],
ia = [3 2], ic = [2 2 1].  'legacy' combined with both a
setOrder and an occurrence is not supported, and neither are
categorical, datetime or duration inputs under 'legacy'.

Before this step Taraz reshaped ic to A's shape (1x4 for the
documented row example, 2x2 for a 2x2 matrix, 0x0/0x3 for
empties) and rejected 'legacy' as an unknown option -- the
deviation flagged at step 157.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


class TestUniqueIc161(unittest.TestCase):
    def test_documented_row_example(self):
        e = env("[C, ia, ic] = unique([9 2 9 5]);")
        self.assertTrue(np.allclose(e["C"], [[2, 5, 9]]))
        self.assertTrue(np.allclose(e["ia"], [[2], [4], [1]]))
        self.assertEqual(e["ic"].shape, (4, 1))
        self.assertTrue(np.allclose(e["ic"], [[3], [1], [3], [2]]))

    def test_column_and_scalar_input(self):
        e = env("[C, ia, ic] = unique([9; 2; 9; 5]);")
        self.assertTrue(np.allclose(e["ic"], [[3], [1], [3], [2]]))
        e = env("[C, ia, ic] = unique(7);")
        self.assertTrue(np.allclose(e["ia"], [[1]]))
        self.assertTrue(np.allclose(e["ic"], [[1]]))

    def test_matrix_ic_is_column_major_column(self):
        e = env("A = [3 1; 1 3]; [C, ia, ic] = unique(A);"
                " B = C(ic);")
        self.assertTrue(np.allclose(e["C"], [[1], [3]]))
        self.assertEqual(e["ic"].shape, (4, 1))
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [1], [2]]))
        # documented identity for a matrix: A(:) = C(ic)
        self.assertTrue(np.allclose(e["B"], [[3], [1], [1], [3]]))

    def test_nd_ic_is_column(self):
        e = env("A = cat(3, [2 1], [1 2]); [C, ia, ic] = unique(A);")
        self.assertTrue(np.allclose(e["C"], [[1], [2]]))
        self.assertEqual(e["ic"].shape, (4, 1))
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [1], [2]]))

    def test_cellstr_char_string_ic_column(self):
        e = env("[C, ia, ic] = unique({'b', 'a'; 'b', 'c'});")
        self.assertEqual(e["ic"].shape, (4, 1))
        self.assertTrue(np.allclose(e["ic"], [[2], [2], [1], [3]]))
        e = env("[C, ia, ic] = unique('banana');")
        self.assertEqual(e["C"], "abn")
        self.assertTrue(np.allclose(
            e["ic"], [[2], [1], [3], [1], [3], [1]]))
        e = env('[C, ia, ic] = unique(["b" "a" "b"]);')
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))

    def test_datetime_categorical_logical_ic_column(self):
        e = env("[C, ia, ic] = unique(datetime(2026,1,[1 1 2]));")
        self.assertTrue(np.allclose(e["ic"], [[1], [1], [2]]))
        e = env("[C, ia, ic] = unique(categorical({'b','a','b'}));")
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))
        e = env("[C, ia, ic] = unique(logical([1 0 1]));")
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))

    def test_stable_last_nan_rows_ic_column(self):
        e = env("[C, ia, ic] = unique([9 2 9 5], 'stable', 'last');")
        self.assertTrue(np.allclose(e["C"], [[9, 2, 5]]))
        self.assertTrue(np.allclose(e["ia"], [[3], [2], [4]]))
        self.assertTrue(np.allclose(e["ic"], [[1], [2], [1], [3]]))
        e = env("[C, ia, ic] = unique([5 5 0/0 0/0]);")
        self.assertTrue(np.allclose(e["ic"], [[1], [1], [2], [3]]))
        e = env("[C, ia, ic] = unique([3 4; 1 2; 3 4], 'rows');")
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))

    def test_empty_ic_ia_are_empty_columns(self):
        for src in ("[C, ia, ic] = unique([]);",
                    "[C, ia, ic] = unique(zeros(1, 0));",
                    "[C, ia, ic] = unique(zeros(0, 3));",
                    "[C, ia, ic] = unique(zeros(0, 3), 'rows');"):
            e = env(src)
            self.assertEqual(e["ia"].shape, (0, 1), src)
            self.assertEqual(e["ic"].shape, (0, 1), src)

    def test_legacy_documented_example(self):
        e = env("[C, ia, ic] = unique([9 9 1], 'legacy');")
        self.assertTrue(np.allclose(e["C"], [[1, 9]]))
        self.assertEqual(e["ia"].shape, (1, 2))
        self.assertTrue(np.allclose(e["ia"], [[3, 2]]))
        self.assertEqual(e["ic"].shape, (1, 3))
        self.assertTrue(np.allclose(e["ic"], [[2, 2, 1]]))

    def test_legacy_matrix_and_rows(self):
        e = env("[C, ia, ic] = unique([3 1; 1 3], 'legacy');")
        self.assertTrue(np.allclose(e["C"], [[1], [3]]))
        self.assertTrue(np.allclose(e["ia"], [[3, 4]]))
        self.assertTrue(np.allclose(e["ic"], [[2, 1, 1, 2]]))
        e = env("[C, ia, ic] = unique([3 4; 1 2; 3 4],"
                " 'rows', 'legacy');")
        self.assertTrue(np.allclose(e["C"], [[1, 2], [3, 4]]))
        self.assertTrue(np.allclose(e["ia"], [[2, 3]]))
        self.assertTrue(np.allclose(e["ic"], [[2, 1, 2]]))

    def test_legacy_explicit_occurrence_or_order(self):
        e = env("[C, ia, ic] = unique([9 9 1], 'first', 'legacy');")
        self.assertTrue(np.allclose(e["ia"], [[3, 1]]))
        self.assertTrue(np.allclose(e["ic"], [[2, 2, 1]]))
        e = env("[C, ia, ic] = unique([9 9 1], 'stable', 'legacy');")
        self.assertTrue(np.allclose(e["C"], [[9, 1]]))
        self.assertTrue(np.allclose(e["ia"], [[2, 3]]))
        self.assertTrue(np.allclose(e["ic"], [[1, 1, 2]]))

    def test_legacy_rejections(self):
        for src in ("[C, ia, ic] = unique([9 9 1], 'stable',"
                    " 'last', 'legacy');",
                    "[C, ia, ic] = unique([9 9 1], 'legacy',"
                    " 'legacy');",
                    "[C, ia, ic] = unique("
                    "datetime(2026,1,[1 1 2]), 'legacy');",
                    "[C, ia, ic] = unique("
                    "categorical({'b','a','b'}), 'legacy');",
                    "[C, ia, ic] = unique(hours([1 1 2]),"
                    " 'legacy');"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


if __name__ == "__main__":
    unittest.main()
