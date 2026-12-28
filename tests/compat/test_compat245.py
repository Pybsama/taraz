#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for rows2vars (Plan-2 step 245, Lane 1).

Reference contract is the MathWorks table.rows2vars page.
rows2vars was entirely undefined in Taraz (every call below
died with "undefined function"), although stack/unstack
(step 209) and the other table reshapes exist:

- T2 = rows2vars(T1) reorients T1 so its rows become
  variables of T2; the output is always a table, even for a
  timetable.  T2's first variable, OriginalVariableNames, is
  a cellstr column holding T1's variable names; the
  remaining variables correspond to T1's rows, named from
  T1's row names / row times, or Var1..VarN when T1 has
  neither.  If the row contents concatenate, the variables
  are arrays; otherwise they are cell arrays.
- 'VariableNamesSource' names the T1 variable (by name,
  index, or one-true logical vector) whose values name
  T2's variables; that variable is not itself reoriented.
- 'DataVariables' (names, indices, or logical vector)
  selects which variables become rows of T2; the rest are
  discarded.  It cannot also name the VariableNamesSource.
- 'VariableNamingRule' is 'modify' (default: names made
  valid identifiers, e.g. the documented timetable row time
  2016-06-09 06:03:00 -> x2016_06_0906_03_00) or 'preserve'
  (original names kept, duplicates still uniquified).

Documented examples used as witness values: the patients
Age/Height/Weight table (5 rows, no row names, then with
LastName row names), the Boston timetable row times, the
VariableNamesSource="LastName" mixed-type table whose
output variables are cell arrays, and DataVariables
selection by name and by position.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def col(v):
    return np.asarray(v, dtype=float).ravel().tolist()


def cells(v):
    return [row[0] for row in v.data]


PATIENTS = ("Age=[38;43;38;40;49];"
            "Height=[71;69;64;67;64];"
            "Weight=[176;163;131;133;119];")


class TestRows2vars245(unittest.TestCase):
    def test_documented_no_rownames(self):
        e = env(PATIENTS +
                "T1=table(Age,Height,Weight);"
                "T2=rows2vars(T1);")
        t = e["T2"]
        self.assertEqual(t.names,
                         ["OriginalVariableNames", "Var1",
                          "Var2", "Var3", "Var4", "Var5"])
        self.assertEqual(cells(t.cols[0]),
                         ["Age", "Height", "Weight"])
        self.assertEqual(col(t.cols[1]), [38, 71, 176])
        self.assertEqual(col(t.cols[5]), [49, 64, 119])
        self.assertFalse(t.is_timetable)

    def test_documented_rownames(self):
        e = env(PATIENTS +
                "LastName={'Smith';'Johnson';'Williams';"
                "'Jones';'Brown'};"
                "T3=table(Age,Height,Weight,"
                "'RowNames',LastName);"
                "T4=rows2vars(T3);")
        t = e["T4"]
        self.assertEqual(t.names,
                         ["OriginalVariableNames", "Smith",
                          "Johnson", "Williams", "Jones",
                          "Brown"])
        self.assertEqual(col(t.cols[2]), [43, 69, 163])

    def test_documented_timetable_rowtimes(self):
        src = ("Boston=timetable("
               "datetime(2016,6,9,6,3,0)+"
               "hours([0;6;12]),[59.5;63;61.7],"
               "[0.1;2.3;3.1],'VariableNames',"
               "{'Temp','WindSpeed'});")
        e = env(src + "T=rows2vars(Boston);"
                "P=rows2vars(Boston,'VariableNamingRule',"
                "'preserve');")
        self.assertEqual(e["T"].names,
                         ["OriginalVariableNames",
                          "x2016_06_0906_03_00",
                          "x2016_06_0912_03_00",
                          "x2016_06_0918_03_00"])
        self.assertEqual(e["P"].names[1],
                         "2016-06-09 06:03:00")
        self.assertFalse(e["T"].is_timetable)
        self.assertEqual(col(e["T"].cols[1]), [59.5, 0.1])

    def test_documented_names_source_mixed_cells(self):
        e = env(PATIENTS +
                "LastName={'Smith';'Johnson'};"
                "Location={'County General Hospital';"
                "'VA Hospital'};"
                "T1=table(Age(1:2),Height(1:2),"
                "LastName,Location,'VariableNames',"
                "{'Age','Height','LastName','Location'});"
                "T2=rows2vars(T1,'VariableNamesSource',"
                "'LastName');")
        t = e["T2"]
        self.assertEqual(t.names,
                         ["OriginalVariableNames", "Smith",
                          "Johnson"])
        self.assertEqual(cells(t.cols[0]),
                         ["Age", "Height", "Location"])
        smith = cells(t.cols[1])
        self.assertEqual(col(smith[0]), [38])
        self.assertEqual(col(smith[1]), [71])
        self.assertEqual(smith[2],
                         "County General Hospital")

    def test_documented_data_variables(self):
        e = env(PATIENTS +
                "Smoker=[true;false;false;false;false];"
                "LastName={'Smith';'Johnson';'Williams';"
                "'Jones';'Brown'};"
                "T1=table(Age,Height,Weight,Smoker,"
                "'RowNames',LastName);"
                "A=rows2vars(T1,'DataVariables',"
                "{'Age','Weight'});"
                "B=rows2vars(T1,'DataVariables',1:2);"
                "C=rows2vars(T1,'DataVariables',"
                "[true false true false]);")
        self.assertEqual(cells(e["A"].cols[0]),
                         ["Age", "Weight"])
        self.assertEqual(col(e["A"].cols[1]), [38, 176])
        self.assertEqual(cells(e["B"].cols[0]),
                         ["Age", "Height"])
        self.assertEqual(cells(e["C"].cols[0]),
                         ["Age", "Weight"])

    def test_names_source_index_logical_numeric(self):
        e = env("T=table([10;20],[1;2],'VariableNames',"
                "{'Val','Id'});"
                "A=rows2vars(T,'VariableNamesSource',2);"
                "B=rows2vars(T,'VariableNamesSource',"
                "[false true],'VariableNamingRule',"
                "'preserve');")
        # numeric source values 1,2 -> "1","2" -> modified
        self.assertEqual(e["A"].names,
                         ["OriginalVariableNames", "x1",
                          "x2"])
        self.assertEqual(e["B"].names,
                         ["OriginalVariableNames", "1",
                          "2"])
        self.assertEqual(cells(e["A"].cols[0]), ["Val"])
        self.assertEqual(col(e["A"].cols[2]), [20])

    def test_homogeneous_kinds_concatenate(self):
        e = env('T=table(["a";"b"],["c";"d"],'
                "'VariableNames',{'X','Y'});"
                "A=rows2vars(T);"
                "U=table([true;false],[false;false],"
                "'VariableNames',{'P','Q'});"
                "B=rows2vars(U);"
                "V=table([1 2;3 4],[5 6;7 8],"
                "'VariableNames',{'M','N'});"
                "C=rows2vars(V);")
        self.assertEqual(cells(e["A"].cols[1]), ["a", "c"])
        self.assertEqual(
            np.asarray(e["B"].cols[1]).ravel().tolist(),
            [True, False])
        self.assertEqual(np.asarray(e["C"].cols[1]).shape,
                         (2, 2))
        self.assertEqual(
            np.asarray(e["C"].cols[1]).tolist(),
            [[1, 2], [5, 6]])

    def test_categorical_and_datetime_vars(self):
        e = env("T=table(categorical({'a';'b'}),"
                "categorical({'b';'a'}),"
                "'VariableNames',{'X','Y'});"
                "A=rows2vars(T);"
                "U=table(datetime(2020,1,[1;2]),"
                "datetime(2020,1,[3;4]),"
                "'VariableNames',{'D1','D2'});"
                "B=rows2vars(U);")
        self.assertEqual(cells(e["A"].cols[1]), ["a", "b"])
        self.assertEqual(len(e["B"].cols[1].data), 2)

    def test_modify_and_duplicate_names(self):
        e = env("T=table([1;2;3],[4;5;6],"
                "'VariableNames',{'A','B'},"
                "'RowNames',{'my row','my row2',"
                "'OriginalVariableNames'});"
                "U=rows2vars(T);"
                "V=table([1;2],{'dup';'dup'},"
                "'VariableNames',{'Val','Id'});"
                "W=rows2vars(V,'VariableNamesSource',"
                "'Id','VariableNamingRule','preserve');")
        self.assertEqual(e["U"].names,
                         ["OriginalVariableNames", "myRow",
                          "myRow2",
                          "OriginalVariableNames_1"])
        self.assertEqual(e["W"].names,
                         ["OriginalVariableNames", "dup",
                          "dup_1"])

    def test_zero_rows(self):
        e = env("T=table(zeros(0,1),zeros(0,1),"
                "'VariableNames',{'A','B'});"
                "U=rows2vars(T);")
        self.assertEqual(e["U"].names,
                         ["OriginalVariableNames"])
        self.assertEqual(cells(e["U"].cols[0]), ["A", "B"])


class TestRejected245(unittest.TestCase):
    def test_rejected_by_name(self):
        for src in (
                "U=rows2vars([1 2;3 4]);",
                "U=rows2vars();",
                "T=table([1;2],'VariableNames',{'A'});"
                "U=rows2vars(T,'Bogus',1);",
                "T=table([1;2],'VariableNames',{'A'});"
                "U=rows2vars(T,'VariableNamesSource',"
                "'Nope');",
                "T=table([1;2],[3;4],'VariableNames',"
                "{'A','B'});"
                "U=rows2vars(T,'VariableNamesSource','A',"
                "'DataVariables',{'A','B'});",
                "T=table([1;2],'VariableNames',{'A'});"
                "U=rows2vars(T,'VariableNamingRule',"
                "'bogus');",
                "T=table([1;2],'VariableNames',{'A'});"
                "U=rows2vars(T,'DataVariables',3);",
                "T=table([1;2],'VariableNames',{'A'});"
                "U=rows2vars(T,'DataVariables',"
                "@(x) true);",
                "T=table([1;2],[3;4],'VariableNames',"
                "{'A','B'});"
                "U=rows2vars(T,'VariableNamesSource',"
                "[true true]);",
                "T=table([1 2;3 4],'VariableNames',{'A'});"
                "U=rows2vars(T,'VariableNamesSource','A');",
                ):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


if __name__ == "__main__":
    unittest.main()
