#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for table/timetable set operations and table join
(Plan-2 step 205, Lane 1).

Reference values are the MathWorks documented examples /
semantics (intersect, union, setxor, ismember, join pages):
- intersect of the documented 5x3 tables (numeric /
  categorical / logical) is the 3 common rows
  (1,A,false), (3,C,false), (5,E,false), ia = [1;3;5],
  ib = [1;2;3].
- union/setxor of the documented smoker tables: row names
  are ignored for equality (Betty in A equals Smith in B,
  the A row and its name are kept), variables are matched
  by name even when B lists them in a different order
  (Smoker, Height, Age), C is sorted by the variables in
  A's order.
- ismember(A,B) on tables gives a logical column and
  Locb the lowest matching row index in B, 0 if none.
- join(Tleft,Tright) documented Employee/Department/
  Manager example: left row order is kept, Manager is
  Mary/Mona/Mary/Mona/Mary, iright = [1;2;1;2;1]; the
  FavoriteFood example gives Calories
  [110;140;367;160;140] with left row names kept; the
  'Keys','Var2' example suffixes the nonkey clash as
  Var1_Tleft / Var1_Tright, 'KeepOneCopy','Var1' keeps
  only the left copy, 'LeftKeys',1,'RightKeys',2 gives
  iright = [5;3;1;2;4], and 'Keys','Row' joins on row
  names.  Timetables join on row times.
- A missing value (NaN) never matches, as in the core
  numeric set operations: a NaN row is in no intersection
  and both copies survive a union.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def numcol(table, i):
    return np.asarray(table.cols[i], dtype=float).tolist()


SMOKER_A = ("A = table([true;true;false],[27;52;31],"
            "[74;68;64],'VariableNames',"
            "{'Smoker','Age','Height'},'RowNames',"
            "{'Ted','Fred','Betty'});")
# B lists Height before Age; Smith (false, Height 64,
# Age 31) is Betty's row under another name.
SMOKER_B = ("B = table([false;true],[64;68],[31;47],"
            "'VariableNames',{'Smoker','Height','Age'},"
            "'RowNames',{'Smith','Cheng'});")


class TestTableSetOps205(unittest.TestCase):
    def test_intersect_documented_categorical(self):
        e = env("A = table((1:5)',"
                "categorical({'A';'B';'C';'D';'E'}),"
                "logical([0;1;0;1;0]));"
                "B = table((1:2:10)',"
                "categorical({'A';'C';'E';'G';'I'}),"
                "logical(zeros(5,1)));"
                "[C,ia,ib] = intersect(A,B);")
        self.assertEqual(e["C"].height, 3)
        self.assertEqual(numcol(e["C"], 0),
                         [[1.0], [3.0], [5.0]])
        self.assertEqual(e["C"].cols[1].data,
                         [["A"], ["C"], ["E"]])
        self.assertEqual(numcol(e["C"], 2),
                         [[0.0], [0.0], [0.0]])
        self.assertTrue(np.allclose(e["ia"], [[1], [3], [5]]))
        self.assertTrue(np.allclose(e["ib"], [[1], [2], [3]]))

    def test_intersect_sorted_vs_stable(self):
        e = env("A = table([3;1;2]); B = table([2;3]);"
                "[C,ia,ib] = intersect(A,B);"
                "[Cs,ias,ibs] = intersect(A,B,'stable');")
        self.assertEqual(numcol(e["C"], 0), [[2.0], [3.0]])
        self.assertTrue(np.allclose(e["ia"], [[3], [1]]))
        self.assertTrue(np.allclose(e["ib"], [[1], [2]]))
        self.assertEqual(numcol(e["Cs"], 0), [[3.0], [2.0]])
        self.assertTrue(np.allclose(e["ias"], [[1], [3]]))
        self.assertTrue(np.allclose(e["ibs"], [[2], [1]]))

    def test_union_documented_smoker(self):
        e = env(SMOKER_A + SMOKER_B +
                "[C,ia,ib] = union(A,B);")
        # sorted by Smoker, Age, Height; Betty's row kept
        # from A, Cheng appended from B
        self.assertEqual(e["C"].names,
                         ["Smoker", "Age", "Height"])
        self.assertEqual(e["C"].rownames,
                         ["Betty", "Ted", "Cheng", "Fred"])
        self.assertEqual(numcol(e["C"], 1),
                         [[31.0], [27.0], [47.0], [52.0]])
        self.assertEqual(numcol(e["C"], 2),
                         [[64.0], [74.0], [68.0], [68.0]])
        self.assertTrue(np.allclose(e["ia"], [[3], [1], [2]]))
        self.assertTrue(np.allclose(e["ib"], [[2]]))

    def test_union_stable_and_string_flag(self):
        e = env('A = table([3;1;3]); B = table([2;1]);'
                '[C,ia,ib] = union(A,B,"stable");')
        self.assertEqual(numcol(e["C"], 0),
                         [[3.0], [1.0], [2.0]])
        self.assertTrue(np.allclose(e["ia"], [[1], [2]]))
        self.assertTrue(np.allclose(e["ib"], [[1]]))

    def test_setdiff(self):
        e = env("A = table([3;1;2;1]); B = table([2;4]);"
                "[C,ia] = setdiff(A,B);"
                "[Cs,ias] = setdiff(A,B,'stable');")
        self.assertEqual(numcol(e["C"], 0), [[1.0], [3.0]])
        self.assertTrue(np.allclose(e["ia"], [[2], [1]]))
        self.assertEqual(numcol(e["Cs"], 0), [[3.0], [1.0]])
        self.assertTrue(np.allclose(e["ias"], [[1], [2]]))

    def test_setxor_documented_smoker(self):
        e = env(SMOKER_A + SMOKER_B +
                "[C,ia,ib] = setxor(A,B);")
        # Betty/Smith is the intersection and drops out
        self.assertEqual(e["C"].rownames,
                         ["Ted", "Cheng", "Fred"])
        self.assertEqual(numcol(e["C"], 1),
                         [[27.0], [47.0], [52.0]])
        self.assertTrue(np.allclose(e["ia"], [[1], [2]]))
        self.assertTrue(np.allclose(e["ib"], [[2]]))

    def test_ismember_table_lowest_locb(self):
        e = env("A = table([2;1;3],[20;10;30]);"
                "B = table([1;2;2],[10;20;20]);"
                "[Lia,Locb] = ismember(A,B);")
        self.assertEqual(e["Lia"].tolist(),
                         [[True], [True], [False]])
        self.assertTrue(np.allclose(e["Locb"], [[2], [1], [0]]))

    def test_missing_row_never_matches(self):
        e = env("A = table([1;NaN]); B = table([NaN;1]);"
                "C = intersect(A,B); U = union(A,B);"
                "[Lia,Locb] = ismember(A,B);"
                "D = setdiff(A,B);")
        self.assertEqual(numcol(e["C"], 0), [[1.0]])
        self.assertEqual(e["U"].height, 3)  # 1, NaN, NaN
        self.assertEqual(e["Lia"].tolist(), [[True], [False]])
        self.assertTrue(np.allclose(e["Locb"], [[2], [0]]))
        self.assertEqual(e["D"].height, 1)
        self.assertTrue(np.isnan(e["D"].cols[0][0, 0]))

    def test_timetable_row_times_count(self):
        e = env("A = timetable(hours([1;2]),[10;20],"
                "'VariableNames',{'V'});"
                "B = timetable(hours([2;3]),[20;30],"
                "'VariableNames',{'V'});"
                "C = intersect(A,B); U = union(A,B);"
                "[Lia,Locb] = ismember(A,B);")
        self.assertTrue(e["C"].is_timetable)
        self.assertEqual(e["C"].height, 1)
        self.assertEqual(numcol(e["C"], 0), [[20.0]])
        self.assertEqual(e["U"].height, 3)
        self.assertEqual(numcol(e["U"], 0),
                         [[10.0], [20.0], [30.0]])
        self.assertEqual(e["Lia"].tolist(), [[False], [True]])
        self.assertTrue(np.allclose(e["Locb"], [[0], [1]]))
        # same value at a different time is a different row
        e = env("A = timetable(hours([1;2]),[10;10],"
                "'VariableNames',{'V'});"
                "B = timetable(hours(2),10,"
                "'VariableNames',{'V'});"
                "[Lia,Locb] = ismember(A,B);")
        self.assertEqual(e["Lia"].tolist(), [[False], [True]])

    def test_set_op_errors(self):
        with self.assertRaises(EvalError):  # legacy: documented no
            env("A = table([1;2]); B = table([2;3]);"
                "C = intersect(A,B,'legacy');")
        with self.assertRaises(EvalError):  # variable mismatch
            env("A = table([1;2],'VariableNames',{'X'});"
                "B = table([2;3],'VariableNames',{'Y'});"
                "C = union(A,B);")
        with self.assertRaises(EvalError):  # table vs timetable
            env("A = table([1;2]);"
                "B = timetable(hours([1;2]),[1;2]);"
                "C = intersect(A,B);")
        with self.assertRaises(EvalError):  # unknown flag
            env("A = table([1;2]); B = table([2;3]);"
                "C = setdiff(A,B,'bogus');")
        with self.assertRaises(EvalError):  # ismember legacy
            env("A = table([1;2]); B = table([2;3]);"
                "L = ismember(A,B,'legacy');")

    def test_numeric_and_string_delegation_unchanged(self):
        e = env("[C,ia,ib] = intersect([3 1 2 1],[2 3]);"
                "[L,loc] = ismember([1 2],[2 2]);"
                "s = join([\"a\" \"b\"],'-');"
                "U = union([3 1],[2 1]);")
        self.assertTrue(np.allclose(e["C"], [[2, 3]]))
        self.assertTrue(np.allclose(e["ia"], [[3], [1]]))
        self.assertEqual(e["L"].tolist(), [[False, True]])
        self.assertTrue(np.allclose(e["loc"], [[0, 1]]))
        self.assertEqual(e["s"].data, [["a-b"]])
        self.assertTrue(np.allclose(e["U"], [[1, 2, 3]]))


class TestTableJoin205(unittest.TestCase):
    def test_join_documented_employee(self):
        e = env("Tleft = table({'Janice';'Jonas';'Javier';"
                "'Jerry';'Julie'},[1;2;1;2;1],"
                "'VariableNames',{'Employee','Department'});"
                "Tright = table([1;2],{'Mary';'Mona'},"
                "'VariableNames',{'Department','Manager'});"
                "[T,iright] = join(Tleft,Tright);")
        self.assertEqual(e["T"].names,
                         ["Employee", "Department", "Manager"])
        self.assertEqual(e["T"].cols[2].data,
                         [["Mary"], ["Mona"], ["Mary"],
                          ["Mona"], ["Mary"]])
        self.assertTrue(np.allclose(
            e["iright"], [[1], [2], [1], [2], [1]]))

    def test_join_documented_favorite_food(self):
        e = env("Tleft = table([5;12;23;2;6],"
                "{'cereal';'pizza';'salmon';'cookies';"
                "'pizza'},'VariableNames',"
                "{'Age','FavoriteFood'},'RowNames',"
                "{'Amy','Bobby','Holly','Harry','Sally'});"
                "Tright = table({'cereal';'cookies';"
                "'pizza';'salmon';'cake'},"
                "[110;160;140;367;243],"
                "{'B';'D';'B-';'A';'C-'},'VariableNames',"
                "{'FavoriteFood','Calories',"
                "'NutritionGrade'});"
                "T = join(Tleft,Tright);")
        self.assertEqual(e["T"].names,
                         ["Age", "FavoriteFood", "Calories",
                          "NutritionGrade"])
        self.assertEqual(numcol(e["T"], 2),
                         [[110.0], [140.0], [367.0],
                          [160.0], [140.0]])
        self.assertEqual(e["T"].rownames,
                         ["Amy", "Bobby", "Holly", "Harry",
                          "Sally"])

    def test_join_keys_suffix_and_keep_one_copy(self):
        base = ("Tleft = table([10;4;2;3;7],[5;4;9;6;1],"
                "[10;3;8;8;4]);"
                "Tright = table([6;1;1;6;8],[5;4;9;6;1]);")
        e = env(base + "T = join(Tleft,Tright,'Keys','Var2');")
        self.assertEqual(e["T"].names,
                         ["Var1_Tleft", "Var2", "Var3",
                          "Var1_Tright"])
        self.assertEqual(numcol(e["T"], 3),
                         [[6.0], [1.0], [1.0], [6.0], [8.0]])
        base2 = ("Tleft = table([10;4;2;3;7],[5;4;9;6;1]);"
                 "Tright = table([6;1;1;6;8],[5;4;9;6;1],"
                 "[10;3;8;8;4]);")
        e = env(base2 + "T = join(Tleft,Tright,'Keys','Var2',"
                "'KeepOneCopy','Var1');")
        self.assertEqual(e["T"].names, ["Var1", "Var2", "Var3"])
        self.assertEqual(numcol(e["T"], 0),
                         [[10.0], [4.0], [2.0], [3.0], [7.0]])
        self.assertEqual(numcol(e["T"], 2),
                         [[10.0], [3.0], [8.0], [8.0], [4.0]])

    def test_join_left_right_keys_iright(self):
        e = env("Tleft = table([10;4;2;3;7],[5;4;9;6;1],"
                "[10;3;8;8;4]);"
                "Tright = table([6;1;1;6;8],[2;3;4;7;10]);"
                "[T,iright] = join(Tleft,Tright,"
                "'LeftKeys',1,'RightKeys',2);")
        self.assertEqual(e["T"].names,
                         ["Var1_Tleft", "Var2", "Var3",
                          "Var1_Tright"])
        self.assertEqual(numcol(e["T"], 3),
                         [[8.0], [1.0], [6.0], [1.0], [6.0]])
        self.assertTrue(np.allclose(
            e["iright"], [[5], [3], [1], [2], [4]]))

    def test_join_keys_row_names(self):
        e = env("Tleft = table({'M';'M';'F';'F';'F'},"
                "[38;43;38;40;49],'VariableNames',"
                "{'Gender','Age'},'RowNames',{'Smith',"
                "'Johnson','Williams','Jones','Brown'});"
                "Tright = table([64;69;67;71;64],"
                "'VariableNames',{'Height'},'RowNames',"
                "{'Brown','Johnson','Jones','Smith',"
                "'Williams'});"
                "T = join(Tleft,Tright,'Keys','Row');")
        self.assertEqual(e["T"].names,
                         ["Gender", "Age", "Height"])
        self.assertEqual(numcol(e["T"], 2),
                         [[71.0], [69.0], [64.0], [67.0],
                          [64.0]])
        self.assertEqual(e["T"].rownames,
                         ["Smith", "Johnson", "Williams",
                          "Jones", "Brown"])

    def test_join_timetable_row_times(self):
        e = env("Tleft = timetable(hours((1:5)'),"
                "[0.8;0.9;0.1;0.7;0.9],[0;1;1.5;2;2.3],"
                "'VariableNames',{'Traffic','Noise'});"
                "Tright = timetable(hours((1:5)'),"
                "[0.88;0.86;0.91;0.9;0.86],"
                "'VariableNames',{'Distance'});"
                "T = join(Tleft,Tright);")
        self.assertTrue(e["T"].is_timetable)
        self.assertEqual(e["T"].names,
                         ["Traffic", "Noise", "Distance"])
        self.assertTrue(np.allclose(
            e["T"].cols[2],
            [[0.88], [0.86], [0.91], [0.9], [0.86]]))

    def test_join_left_right_variables(self):
        e = env("Tleft = table([1;2],[10;20],[100;200],"
                "'VariableNames',{'ID','A','B'});"
                "Tright = table([2;1],[2000;1000],[9;8],"
                "'VariableNames',{'ID','C','D'});"
                "T = join(Tleft,Tright,"
                "'LeftVariables',{'ID','B'},"
                "'RightVariables','C');")
        self.assertEqual(e["T"].names, ["ID", "B", "C"])
        self.assertEqual(numcol(e["T"], 1), [[100.0], [200.0]])
        self.assertEqual(numcol(e["T"], 2),
                         [[1000.0], [2000.0]])

    def test_join_errors(self):
        with self.assertRaises(EvalError):  # left key not in right
            env("L = table([1;3],'VariableNames',{'ID'});"
                "R = table([1;2],[10;20],'VariableNames',"
                "{'ID','V'}); T = join(L,R);")
        with self.assertRaises(EvalError):  # duplicate right key
            env("L = table([1;2],'VariableNames',{'ID'});"
                "R = table([1;1],[10;20],'VariableNames',"
                "{'ID','V'}); T = join(L,R);")
        with self.assertRaises(EvalError):  # no common variable
            env("L = table([1;2],'VariableNames',{'A'});"
                "R = table([1;2],'VariableNames',{'B'});"
                "T = join(L,R);")


if __name__ == "__main__":
    unittest.main(verbosity=2)
