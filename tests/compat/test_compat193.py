#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for unique TreatMissingAsDistinct remainder (Plan-2
step 193, Lane 1), closing the flag left by step 165.

The numeric core was already closed in mr.py at step 186
(NaN distinct by default, collapsed with
TreatMissingAsDistinct=false, rows/stable/sorted/first/last).
Probing against the MathWorks unique page (R2026b) found the
documented remainder still red:
- 'legacy' with TreatMissingAsDistinct is documented as not
  supported, but was silently accepted.
- Option flags as string scalars ("stable", "rows",
  "TreatMissingAsDistinct") were rejected; the page writes
  every flag in double quotes.
- unique(T) on a table/timetable (unique rows, sorted; row
  names ignored; timetable row times counted and output
  sorted by them) raised "does not work on tables".  With
  TreatMissingAsDistinct=false rows are duplicates when the
  missing values sit in the same columns and the nonmissing
  values match (page, TreatMissingAsDistinct section).
- unique(A,'rows') on string/datetime/duration/categorical
  arrays was rejected; only cell arrays are documented as
  unsupported for 'rows'.

Reference values hand-computed from the documented semantics.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


class TestAlreadyClosedCore193(unittest.TestCase):
    """Step-186 core: pinned so the wrapper cannot regress it."""

    def test_nan_distinct_default_collapsed_false(self):
        e = env("[C, ia, ic] = unique([5 8 NaN NaN]);")
        self.assertEqual(e["C"].shape, (1, 4))
        e = env("[C, ia, ic] = unique([5 8 NaN NaN],"
                " TreatMissingAsDistinct=false);")
        self.assertEqual(e["C"].shape, (1, 3))
        self.assertTrue(np.allclose(e["C"][0, :2], [5, 8]))
        self.assertTrue(np.isnan(e["C"][0, 2]))
        self.assertTrue(np.allclose(e["ia"], [[1], [2], [3]]))
        self.assertTrue(np.allclose(e["ic"], [[1], [2], [3], [3]]))

    def test_rows_missing_same_columns(self):
        e = env("[C, ia, ic] = unique([1 NaN; 2 NaN; 1 NaN],"
                " 'rows', TreatMissingAsDistinct=false);")
        self.assertEqual(e["C"].shape, (2, 2))
        self.assertTrue(np.allclose(e["ia"], [[1], [2]]))
        self.assertTrue(np.allclose(e["ic"], [[1], [2], [1]]))
        e = env("[C, ia, ic] = unique([1 NaN; 1 NaN], 'rows');")
        self.assertEqual(e["C"].shape, (2, 2))  # distinct default


class TestLegacyAndStringOptions193(unittest.TestCase):
    def test_legacy_with_treat_missing_rejected(self):
        for src in ("unique([NaN NaN 1], 'legacy',"
                    " TreatMissingAsDistinct=true);",
                    "unique([NaN NaN 1], 'legacy',"
                    " TreatMissingAsDistinct=false);",
                    "unique([NaN NaN 1],"
                    " 'TreatMissingAsDistinct', false,"
                    " 'legacy');"):
            with self.assertRaises(EvalError, msg=src):
                env(src)

    def test_string_scalar_options(self):
        e = env('C = unique([9 2 9 5], "stable");')
        self.assertTrue(np.allclose(e["C"], [[9, 2, 5]]))
        e = env('[C, ia, ic] = unique([1 2; 1 2; 3 4], "rows",'
                ' "last");')
        self.assertTrue(np.allclose(e["C"], [[1, 2], [3, 4]]))
        self.assertTrue(np.allclose(e["ia"], [[2], [3]]))
        e = env('C = unique([NaN 1 NaN],'
                ' "TreatMissingAsDistinct", false);')
        self.assertEqual(e["C"].shape, (1, 2))
        e = env('s = ["b" missing "a" missing];'
                ' [C, ia, ic] = unique(s, "stable",'
                ' TreatMissingAsDistinct=false);')
        self.assertEqual(e["C"].data, [["b", None, "a"]])
        self.assertTrue(np.allclose(e["ic"], [[1], [2], [3], [2]]))


class TestGridRows193(unittest.TestCase):
    def test_string_rows(self):
        e = env('A = ["b" "x"; "a" "y"; "b" "x"];'
                ' [C, ia, ic] = unique(A, "rows");')
        self.assertEqual(e["C"].data, [["a", "y"], ["b", "x"]])
        self.assertTrue(np.allclose(e["ia"], [[2], [1]]))
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))

    def test_string_rows_missing(self):
        e = env('A = ["a" missing; "a" missing; "b" "c"];'
                ' [C, ia, ic] = unique(A, \'rows\','
                ' TreatMissingAsDistinct=false);')
        self.assertEqual(e["C"].data, [["a", None], ["b", "c"]])
        self.assertTrue(np.allclose(e["ic"], [[1], [1], [2]]))
        e = env('A = ["a" missing; "a" missing];'
                ' C = unique(A, \'rows\');')
        self.assertEqual(e["C"].shape, (2, 2))  # distinct default
        e = env('A = ["b" missing; "a" "c"; "b" missing];'
                ' [C, ia, ic] = unique(A, \'rows\', \'stable\','
                ' TreatMissingAsDistinct=false);')
        self.assertEqual(e["C"].data, [["b", None], ["a", "c"]])
        self.assertTrue(np.allclose(e["ia"], [[1], [2]]))

    def test_datetime_rows_nat(self):
        e = env("A = [datetime(2026,1,2) NaT;"
                " datetime(2026,1,1) NaT;"
                " datetime(2026,1,2) NaT];"
                " [C, ia, ic] = unique(A, 'rows',"
                " TreatMissingAsDistinct=false);")
        self.assertEqual(e["C"].shape, (2, 2))
        self.assertTrue(np.allclose(e["ia"], [[2], [1]]))
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))
        self.assertTrue(np.isnan(e["C"].data[0][1]))
        e = env("A = [datetime(2026,1,1) NaT;"
                " datetime(2026,1,1) NaT];"
                " C = unique(A, 'rows');")
        self.assertEqual(e["C"].shape, (2, 2))

    def test_categorical_rows_undefined(self):
        e = env("A = categorical({'b','x'; 'a','y'; 'b','x'});"
                " [C, ia, ic] = unique(A, 'rows');")
        self.assertEqual(e["C"].data, [["a", "y"], ["b", "x"]])
        self.assertTrue(np.allclose(e["ic"], [[2], [1], [2]]))
        e = env("A = categorical({'b','x'; 'b','x'});"
                " A(1,2) = missing; A(2,2) = missing;"
                " [C, ia, ic] = unique(A, 'rows',"
                " TreatMissingAsDistinct=false);")
        self.assertEqual(e["C"].data, [["b", None]])
        self.assertTrue(np.allclose(e["ic"], [[1], [1]]))

    def test_duration_rows(self):
        e = env("A = [hours(2) hours(NaN); hours(1) hours(3);"
                " hours(2) hours(NaN)];"
                " [C, ia, ic] = unique(A, 'rows', 'stable',"
                " TreatMissingAsDistinct=false);")
        self.assertEqual(e["C"].shape, (2, 2))
        self.assertTrue(np.allclose(e["ia"], [[1], [2]]))
        self.assertTrue(np.allclose(e["ic"], [[1], [2], [1]]))


class TestTableUnique193(unittest.TestCase):
    def test_table_sorted_unique_rows(self):
        e = env("T = table([2;1;2;1], [20;10;20;30]);"
                " [C, ia, ic] = unique(T);")
        self.assertEqual(e["C"].names, e["T"].names)
        self.assertTrue(np.allclose(e["C"].cols[0],
                                    [[1], [1], [2]]))
        self.assertTrue(np.allclose(e["C"].cols[1],
                                    [[10], [30], [20]]))
        self.assertTrue(np.allclose(e["ia"], [[2], [4], [1]]))
        self.assertTrue(np.allclose(e["ic"], [[3], [1], [3], [2]]))

    def test_table_stable_last_rows_flag(self):
        e = env("T = table([2;1;2], [20;10;20]);"
                " [C, ia, ic] = unique(T, 'stable', 'last');")
        self.assertTrue(np.allclose(e["C"].cols[0], [[2], [1]]))
        self.assertTrue(np.allclose(e["ia"], [[3], [2]]))
        e = env("T = table([2;1;2]); C = unique(T, 'rows');")
        self.assertTrue(np.allclose(e["C"].cols[0], [[1], [2]]))

    def test_table_missing_distinct_and_collapsed(self):
        src = ("T = table([1;1;2], [NaN;NaN;3]);"
               " [C, ia, ic] = unique(T%s);")
        e = env(src % "")
        self.assertEqual(e["C"].height, 3)  # NaN rows distinct
        e = env(src % ", TreatMissingAsDistinct=false")
        self.assertEqual(e["C"].height, 2)
        self.assertTrue(np.allclose(e["ia"], [[1], [3]]))
        self.assertTrue(np.allclose(e["ic"], [[1], [1], [2]]))
        # missing in different columns: not duplicates
        e = env("T = table([1;NaN], [NaN;1]);"
                " C = unique(T, TreatMissingAsDistinct=false);")
        self.assertEqual(e["C"].height, 2)

    def test_table_mixed_types_missing(self):
        e = env('T = table(["b";"a";"b"], [1;2;1]);'
                ' [C, ia, ic] = unique(T);')
        self.assertEqual(e["C"].cols[0].data, [["a"], ["b"]])
        self.assertTrue(np.allclose(e["C"].cols[1], [[2], [1]]))
        e = env('T = table(["a";"a"], [missing;missing]);'
                ' C = unique(T, TreatMissingAsDistinct=false);')
        # second variable is string <missing> in both rows
        self.assertEqual(e["C"].height, 1)

    def test_table_row_names_ignored(self):
        e = env("T = table([1;1], 'RowNames', {'x','y'});"
                " [C, ia, ic] = unique(T);")
        self.assertEqual(e["C"].height, 1)
        self.assertTrue(np.allclose(e["ic"], [[1], [1]]))

    def test_table_legacy_rejected(self):
        with self.assertRaises(EvalError):
            env("T = table([1;1]); C = unique(T, 'legacy');")

    def test_timetable_row_times_counted(self):
        e = env("TT = timetable(datetime(2026,1,[1;2;2]),"
                " [10;10;10]);"
                " [C, ia, ic] = unique(TT);")
        # same value at two distinct times: two unique rows,
        # output sorted by row time
        self.assertEqual(e["C"].height, 2)
        self.assertTrue(np.allclose(e["ia"], [[1], [2]]))
        self.assertTrue(np.allclose(e["ic"], [[1], [2], [2]]))
        self.assertTrue(e["C"].is_timetable)


if __name__ == "__main__":
    unittest.main()
