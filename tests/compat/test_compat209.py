#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for stack / unstack / rowfun / varfun
(Plan-2 step 209, Lane 1).

Reference values are the MathWorks documented examples /
semantics (table.stack, table.unstack, table.rowfun,
table.varfun pages):
- stack interleaves per row; default data name is the
  concatenation Test1_Test2_Test3 and the categorical
  indicator Test1_Test2_Test3_Indicator; constant
  variables replicate; [S,iu] index vector.
- unstack of the documented Storm/Town/Snowfall table:
  groups in first-appearance order (3,1,4,2), indicator
  variables in category order (Boston, Natick, Worcester).
  Default aggregation is sum for numeric data (so a
  missing group/indicator combination fills with
  sum([]) = 0) and unique for nonnumeric data (empty
  fills the type's missing value); 'AggregationFunction'
  @mean on a timetable groups by row times.
- rowfun(@plus,A,'OutputVariableNames','Sum') documented
  values; 'SeparateInputs',false with @bounds and two
  outputs; 'OutputFormat' uniform/cell; grouping adds
  the grouping variables and GroupCount, groups sorted.
- varfun(@round,A) names round_Var1/round_Var2;
  varfun(@mean,A,'OutputFormat','uniform') is the row
  vector [-0.188 0.162]; grouped varfun adds GroupCount;
  anonymous functions prefix Fun_.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def numcol(table, i):
    return np.asarray(table.cols[i], dtype=float).tolist()


class TestStack209(unittest.TestCase):
    def test_stack_documented_defaults(self):
        e = env("U = table([93;57;87;89],[89;77;92;86],"
                "[95;62;89;91],'VariableNames',"
                "{'Test1','Test2','Test3'});"
                "S = stack(U,1:3);")
        self.assertEqual(e["S"].names,
                         ["Test1_Test2_Test3_Indicator",
                          "Test1_Test2_Test3"])
        self.assertEqual(e["S"].height, 12)
        self.assertEqual(numcol(e["S"], 1),
                         [[93.0], [89.0], [95.0], [57.0],
                          [77.0], [62.0], [87.0], [92.0],
                          [89.0], [89.0], [86.0], [91.0]])
        ind = e["S"].cols[0]
        self.assertEqual(ind.cats,
                         ("Test1", "Test2", "Test3"))
        self.assertEqual([r[0] for r in ind.data[:4]],
                         ["Test1", "Test2", "Test3", "Test1"])

    def test_stack_constants_names_and_iu(self):
        e = env("U = table({'M';'F';'F';'M'},[45;32;34;40],"
                "[64;68;67;71],[176;163;131;180],"
                "'VariableNames',{'Gender','Age','Height',"
                "'Weight'});"
                "[S,iu] = stack(U,{'Height','Weight'},"
                "'NewDataVariableName','Size',"
                "'IndexVariableName','Dimension');")
        self.assertEqual(e["S"].names,
                         ["Gender", "Age", "Dimension", "Size"])
        self.assertEqual(numcol(e["S"], 3),
                         [[64.0], [176.0], [68.0], [163.0],
                          [67.0], [131.0], [71.0], [180.0]])
        self.assertEqual(numcol(e["S"], 1),
                         [[45.0], [45.0], [32.0], [32.0],
                          [34.0], [34.0], [40.0], [40.0]])
        self.assertTrue(np.allclose(
            e["iu"], [[1], [1], [2], [2], [3], [3], [4], [4]]))

    def test_stack_constant_variables_excludes(self):
        e = env("U = table([1;2],[10;20],[100;200],[7;8],"
                "'VariableNames',{'Id','A','B','Drop'});"
                "S = stack(U,{'A','B'},'ConstantVariables',"
                "'Id','NewDataVariableName','V',"
                "'IndexVariableName','K');")
        self.assertEqual(e["S"].names, ["Id", "K", "V"])
        self.assertEqual(numcol(e["S"], 2),
                         [[10.0], [100.0], [20.0], [200.0]])

    def test_stack_timetable_rowtimes_replicate(self):
        e = env("U = timetable(hours([1;2]),[20;5],[18;9],"
                "'VariableNames',{'Natick','Boston'});"
                "S = stack(U,{'Natick','Boston'},"
                "'NewDataVariableName','Snowfall',"
                "'IndexVariableName','Town');")
        self.assertTrue(e["S"].is_timetable)
        self.assertEqual(e["S"].names, ["Town", "Snowfall"])
        self.assertEqual(numcol(e["S"], 1),
                         [[20.0], [18.0], [5.0], [9.0]])
        self.assertEqual([r[0] for r in e["S"].rowtimes.data],
                         [1 / 24, 1 / 24, 2 / 24, 2 / 24])

    def test_stack_multiple_groups(self):
        e = env("U = table([1;2],[10;20],[100;200],"
                "[1000;2000],'VariableNames',"
                "{'A1','A2','B1','B2'});"
                "S = stack(U,{{'A1','A2'},{'B1','B2'}},"
                "'NewDataVariableName',{'A','B'},"
                "'IndexVariableName','K');")
        self.assertEqual(e["S"].names, ["K", "A", "B"])
        self.assertEqual(numcol(e["S"], 1),
                         [[1.0], [10.0], [2.0], [20.0]])
        self.assertEqual(numcol(e["S"], 2),
                         [[100.0], [1000.0], [200.0],
                          [2000.0]])

    def test_stack_errors(self):
        with self.assertRaises(EvalError):  # unknown variable
            env("U = table([1;2]); S = stack(U,'Nope');")
        with self.assertRaises(EvalError):  # mixed kinds
            env("U = table([1;2],{'a';'b'},'VariableNames',"
                "{'A','B'}); S = stack(U,{'A','B'});")
        with self.assertRaises(EvalError):  # name clash
            env("U = table([1;2],[3;4],[5;6],'VariableNames',"
                "{'A','B','V'}); S = stack(U,{'A','B'},"
                "'NewDataVariableName','V');")
        with self.assertRaises(EvalError):  # not a table
            env("S = stack([1 2],1);")
        with self.assertRaises(EvalError):  # unknown option
            env("U = table([1;2],[3;4]);"
                "S = stack(U,1:2,'Bogus',1);")


class TestUnstack209(unittest.TestCase):
    def test_unstack_documented_storm(self):
        e = env("Storm = [3;3;1;3;1;1;4;2;4;2;4;2];"
                "Town = categorical({'Natick';'Worcester';"
                "'Natick';'Boston';'Boston';'Worcester';"
                "'Boston';'Natick';'Worcester';'Worcester';"
                "'Natick';'Boston'});"
                "Snowfall = [0;3;5;5;9;10;12;13;15;16;17;21];"
                "S = table(Storm,Town,Snowfall);"
                "[U,is] = unstack(S,'Snowfall','Town');")
        self.assertEqual(e["U"].names,
                         ["Storm", "Boston", "Natick",
                          "Worcester"])
        self.assertEqual(numcol(e["U"], 0),
                         [[3.0], [1.0], [4.0], [2.0]])
        self.assertEqual(numcol(e["U"], 1),
                         [[5.0], [9.0], [12.0], [21.0]])
        self.assertEqual(numcol(e["U"], 2),
                         [[0.0], [5.0], [17.0], [13.0]])
        self.assertEqual(numcol(e["U"], 3),
                         [[3.0], [10.0], [15.0], [16.0]])
        self.assertTrue(np.allclose(e["is"], [[1], [3], [7],
                                              [8]]))

    def test_stack_unstack_roundtrip(self):
        e = env("U = table([1;2],[10;20],[100;200],"
                "'VariableNames',{'Id','A','B'});"
                "S = stack(U,{'A','B'},"
                "'NewDataVariableName','V',"
                "'IndexVariableName','K');"
                "W = unstack(S,'V','K');")
        self.assertEqual(e["W"].names, ["Id", "A", "B"])
        self.assertEqual(numcol(e["W"], 1), [[10.0], [20.0]])
        self.assertEqual(numcol(e["W"], 2), [[100.0], [200.0]])

    def test_unstack_default_sum_and_missing_fill(self):
        # duplicate (group, indicator) sums by default;
        # a missing combination fills sum([]) = 0
        e = env("S = table([1;1;1;2],{'a';'a';'b';'a'},"
                "[10;5;7;3],'VariableNames',"
                "{'G','K','V'});"
                "U = unstack(S,'V','K');")
        self.assertEqual(e["U"].names, ["G", "a", "b"])
        self.assertEqual(numcol(e["U"], 1), [[15.0], [3.0]])
        self.assertEqual(numcol(e["U"], 2), [[7.0], [0.0]])

    def test_unstack_aggregation_mean_timetable(self):
        e = env("S = timetable(hours([1;1;1;2;2]),"
                "categorical({'S1';'S2';'S1';'S1';'S2'}),"
                "[60;20;64;66;26],'VariableNames',"
                "{'Stock','Price'});"
                "[U,is] = unstack(S,'Price','Stock',"
                "'AggregationFunction',@mean);")
        self.assertTrue(e["U"].is_timetable)
        self.assertEqual(e["U"].names, ["S1", "S2"])
        self.assertEqual(numcol(e["U"], 0), [[62.0], [66.0]])
        self.assertEqual(numcol(e["U"], 1), [[20.0], [26.0]])
        self.assertTrue(np.allclose(e["is"], [[1], [4]]))

    def test_unstack_grouping_and_constant_variables(self):
        e = env("S = table([1;1;2;2],{'x';'y';'x';'y'},"
                "[10;20;30;40],{'p';'p';'q';'q'},[9;9;9;9],"
                "'VariableNames',{'G','K','V','C','Drop'});"
                "U = unstack(S,'V','K','GroupingVariables',"
                "'G','ConstantVariables','C');")
        self.assertEqual(e["U"].names, ["G", "C", "x", "y"])
        self.assertEqual(e["U"].cols[1].data, [["p"], ["q"]])
        self.assertEqual(numcol(e["U"], 2), [[10.0], [30.0]])
        self.assertEqual(numcol(e["U"], 3), [[20.0], [40.0]])

    def test_unstack_numeric_indicator_names(self):
        e = env("S = table([1;1;2;2],[100;200;100;200],"
                "[1;2;3;4],'VariableNames',{'G','K','V'});"
                "U = unstack(S,'V','K');")
        self.assertEqual(e["U"].names, ["G", "x100", "x200"])
        self.assertEqual(numcol(e["U"], 1), [[1.0], [3.0]])
        self.assertEqual(numcol(e["U"], 2), [[2.0], [4.0]])

    def test_unstack_multiple_data_vars(self):
        e = env("S = table([1;1;2;2],{'a';'b';'a';'b'},"
                "[10;20;30;40],[1;2;3;4],'VariableNames',"
                "{'G','K','A','B'});"
                "U = unstack(S,{'A','B'},'K');")
        self.assertEqual(e["U"].names,
                         ["G", "A_a", "A_b", "B_a", "B_b"])
        self.assertEqual(numcol(e["U"], 1), [[10.0], [30.0]])
        self.assertEqual(numcol(e["U"], 4), [[2.0], [4.0]])

    def test_unstack_nonnumeric_unique_and_fill(self):
        e = env("S = table([1;1;2],{'a';'b';'a'},"
                "{'p';'q';'r'},'VariableNames',"
                "{'G','K','V'});"
                "U = unstack(S,'V','K');")
        self.assertEqual(e["U"].names, ["G", "a", "b"])
        self.assertEqual(e["U"].cols[1].data, [["p"], ["r"]])
        self.assertEqual(e["U"].cols[2].data[0], ["q"])
        self.assertIn(e["U"].cols[2].data[1][0], ("", None))

    def test_unstack_errors(self):
        with self.assertRaises(EvalError):  # ivar is a data var
            env("S = table([1;2],[3;4],'VariableNames',"
                "{'A','B'}); U = unstack(S,'A','A');")
        with self.assertRaises(EvalError):  # unknown ivar
            env("S = table([1;2],[3;4]);"
                "U = unstack(S,'Var1','Nope');")
        with self.assertRaises(EvalError):  # agg not a handle
            env("S = table([1;1],{'a';'b'},[3;4],"
                "'VariableNames',{'G','K','V'});"
                "U = unstack(S,'V','K',"
                "'AggregationFunction','mean');")
        with self.assertRaises(EvalError):  # not a table
            env("U = unstack([1 2],1,2);")


class TestRowfun209(unittest.TestCase):
    def test_rowfun_documented_plus(self):
        e = env("A = table([9;10;2;10;7],[1;3;6;10;10],"
                "'VariableNames',{'X','Y'});"
                "B = rowfun(@plus,A,"
                "'OutputVariableNames','Sum');"
                "D = rowfun(@plus,A);")
        self.assertEqual(e["B"].names, ["Sum"])
        self.assertEqual(numcol(e["B"], 0),
                         [[10.0], [13.0], [8.0], [20.0],
                          [17.0]])
        self.assertEqual(e["D"].names, ["Var1"])

    def test_rowfun_separate_inputs_false_bounds(self):
        e = env("A = table([90;87],[87;85],[93;83],"
                "'VariableNames',{'T1','T2','T3'});"
                "B = rowfun(@bounds,A,'InputVariables',"
                "{'T1','T2','T3'},'OutputVariableNames',"
                "{'TestMin','TestMax'},'SeparateInputs',"
                "false);")
        self.assertEqual(e["B"].names, ["TestMin", "TestMax"])
        self.assertEqual(numcol(e["B"], 0), [[87.0], [83.0]])
        self.assertEqual(numcol(e["B"], 1), [[93.0], [87.0]])

    def test_rowfun_uniform_and_cell(self):
        e = env("A = table([1;2],[10;20],'VariableNames',"
                "{'X','Y'});"
                "u = rowfun(@(x,y) x+y,A,"
                "'OutputFormat','uniform');"
                "c = rowfun(@(x,y) [x y],A,"
                "'OutputFormat','cell');")
        self.assertTrue(np.allclose(e["u"], [[11], [22]]))
        self.assertEqual(e["c"].shape, (2, 1))
        self.assertTrue(np.allclose(e["c"].data[0][0],
                                    [[1, 10]]))
        self.assertTrue(np.allclose(e["c"].data[1][0],
                                    [[2, 20]]))

    def test_rowfun_grouping(self):
        e = env("A = table(categorical({'XYZ';'ABC';'XYZ';"
                "'ABC'}),[90;75;78;91],'VariableNames',"
                "{'School','Score'});"
                "B = rowfun(@mean,A,'InputVariables',"
                "'Score','GroupingVariables','School',"
                "'OutputVariableNames','MeanScore');")
        self.assertEqual(e["B"].names,
                         ["School", "GroupCount", "MeanScore"])
        self.assertEqual([r[0] for r in e["B"].cols[0].data],
                         ["ABC", "XYZ"])
        self.assertEqual(numcol(e["B"], 1), [[2.0], [2.0]])
        self.assertEqual(numcol(e["B"], 2), [[83.0], [84.0]])

    def test_rowfun_extract_cell_contents(self):
        e = env("A = table({[1 2];[3 4]},'VariableNames',"
                "{'V'});"
                "B = rowfun(@sum,A,'ExtractCellContents',"
                "true,'OutputVariableNames','S');"
                "C = rowfun(@(v) numel(v),A,"
                "'OutputVariableNames','N');")
        self.assertEqual(numcol(e["B"], 0), [[3.0], [7.0]])
        self.assertEqual(numcol(e["C"], 0), [[1.0], [1.0]])

    def test_rowfun_errors(self):
        with self.assertRaises(EvalError):  # bad format
            env("A = table([1;2]);"
                "B = rowfun(@(x) x,A,'OutputFormat','bogus');")
        with self.assertRaises(EvalError):  # uniform nonscalar
            env("A = table([1;2]);"
                "u = rowfun(@(x) [x x],A,"
                "'OutputFormat','uniform');")
        with self.assertRaises(EvalError):  # names vs NumOutputs
            env("A = table([1;2],[3;4]);"
                "B = rowfun(@bounds,A,'SeparateInputs',"
                "false,'NumOutputs',2,"
                "'OutputVariableNames','Only');")
        with self.assertRaises(EvalError):  # not a handle
            env("A = table([1;2]); B = rowfun('mean',A);")


class TestVarfun209(unittest.TestCase):
    def test_varfun_documented_round_and_mean(self):
        e = env("A = table([10.71;-2.05;-0.35;-0.82;1.57],"
                "[9.23;3.12;-1.18;0.23;16.41]);"
                "B = varfun(@round,A);"
                "C = table([0.71;-2.05;-0.35;-0.82;1.57],"
                "[0.23;0.12;-0.18;0.23;0.41]);"
                "M = varfun(@mean,C);"
                "u = varfun(@mean,C,'OutputFormat',"
                "'uniform');")
        self.assertEqual(e["B"].names,
                         ["round_Var1", "round_Var2"])
        self.assertEqual(numcol(e["B"], 0),
                         [[11.0], [-2.0], [0.0], [-1.0],
                          [2.0]])
        self.assertEqual(e["M"].names,
                         ["mean_Var1", "mean_Var2"])
        self.assertAlmostEqual(e["M"].cols[0][0, 0], -0.188)
        self.assertAlmostEqual(e["M"].cols[1][0, 0], 0.162)
        self.assertTrue(np.allclose(e["u"], [[-0.188, 0.162]]))

    def test_varfun_input_and_grouping(self):
        e = env("A = table(categorical({'XYZ';'ABC';'XYZ';"
                "'ABC'}),[90;75;78;91],[87;80;75;94],"
                "'VariableNames',{'School','Test1',"
                "'Test2'});"
                "B = varfun(@mean,A,'InputVariables',"
                "{'Test1','Test2'},'GroupingVariables',"
                "'School');")
        self.assertEqual(e["B"].names,
                         ["School", "GroupCount", "mean_Test1",
                          "mean_Test2"])
        self.assertEqual([r[0] for r in e["B"].cols[0].data],
                         ["ABC", "XYZ"])
        self.assertEqual(numcol(e["B"], 1), [[2.0], [2.0]])
        self.assertEqual(numcol(e["B"], 2), [[83.0], [84.0]])
        self.assertEqual(numcol(e["B"], 3), [[87.0], [81.0]])

    def test_varfun_cell_and_anonymous_prefix(self):
        e = env("A = table([1;2;3],[10;20;30],"
                "'VariableNames',{'X','Y'});"
                "c = varfun(@(x) x(x>1),A,'OutputFormat',"
                "'cell');"
                "B = varfun(@(x) mean(x),A);")
        self.assertEqual(e["c"].shape, (1, 2))
        self.assertTrue(np.allclose(e["c"].data[0][0],
                                    [[2], [3]]))
        self.assertTrue(np.allclose(e["c"].data[0][1],
                                    [[10], [20], [30]]))
        self.assertEqual(e["B"].names, ["Fun_X", "Fun_Y"])

    def test_varfun_errors(self):
        with self.assertRaises(EvalError):  # differing rows
            env("A = table([1;2;3],[10;20;30]);"
                "B = varfun(@(x) x(x>1),A);")
        with self.assertRaises(EvalError):  # bad format
            env("A = table([1;2]);"
                "B = varfun(@mean,A,'OutputFormat','bogus');")
        with self.assertRaises(EvalError):  # unknown input var
            env("A = table([1;2]);"
                "B = varfun(@mean,A,'InputVariables',"
                "'Nope');")
        with self.assertRaises(EvalError):  # not a table
            env("B = varfun(@mean,[1 2]);")


if __name__ == "__main__":
    unittest.main(verbosity=2)
