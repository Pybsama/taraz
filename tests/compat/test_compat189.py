#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for discretize / groupsummary (Plan-2 step 189, Lane 1).

MathWorks contract (discretize and groupsummary pages, R2023b):
- discretize(X,edges): bin index per element, [edges(i),
  edges(i+1)) with the last bin closed on the right; outside
  the edges and NaN give NaN. discretize(X,N): N equal-width
  bins between min(X) and max(X). discretize(X,edges,values):
  Y holds values(bin), NaN outside. 'categorical'[,catnames]
  gives an ordinal categorical. [Y,E] also returns the edges.
  'IncludedEdge','right' makes bins (edges(i),edges(i+1)]
  with the first bin closed on the left.
- groupsummary(A,groupvars,method): array form; groups are
  unique row combinations of the grouping vectors, sorted;
  one output row per group, one column per data column per
  method, methods concatenated horizontally in listed order.
  Methods 'sum','mean','median','mode','var','std','min',
  'max','range','nummissing','numunique','nnz','all', a cell
  array of methods, or a function handle (first dimension of
  its output is 1; NaN is NOT omitted for handles, while the
  named methods omit NaN except 'nummissing').
  groupsummary(A,groupvars,groupbins,method) bins grouping
  vectors by edges / number of bins / 'none' first.
  [B,BG,BC] also returns the group combinations (column
  vector for one grouping vector, cell array of column
  vectors for several) and the group counts.
  'IncludeMissingGroups' (default true) treats NaN/missing
  grouping values as a group; 'IncludeEmptyGroups' (default
  false) adds unrepresented combinations.
- groupsummary(T,groupvars[,method[,datavars]]) and
  groupsummary(T,groupvars,groupbins,method[,datavars]):
  table form; output table holds the grouping variables,
  GroupCount, and <method>_<var> columns. No method means
  counts only. datavars selects table variables (array input
  has no datavars argument in the documented syntax).

Before this step Taraz had a phase-194 discretize without
the values form and a groupsummary with a non-MATLAB
signature groupsummary(groups,values[,method]) (so the
documented call groupsummary(A,groupvars,'mean') silently
summarised the wrong argument), no table form, and none of
'mode','nummissing','numunique','nnz','all', handles,
groupbins, or the Include* options. Reference values are
hand-computed / recomputed with plain numpy below, never
Taraz-vs-Taraz.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def val(src, name="y"):
    return np.asarray(env(src)[name], dtype=float)


class Discretize(unittest.TestCase):
    def test_edges_left_default(self):
        y = val("y = discretize([0 0.5 1 1.5 2 2.5 -1 9 NaN],"
                " [0 1 2]);")
        np.testing.assert_allclose(
            y, [[1, 1, 2, 2, 2, np.nan, np.nan, np.nan, np.nan]],
            equal_nan=True)

    def test_included_edge_right(self):
        y = val("y = discretize([0 0.5 1 1.5 2 2.5], [0 1 2],"
                " 'IncludedEdge', 'right');")
        np.testing.assert_allclose(
            y, [[1, 1, 1, 2, 2, np.nan]], equal_nan=True)

    def test_nbins_and_edges_output(self):
        e = env("[y, ed] = discretize([1 2 3 4], 2);")
        np.testing.assert_allclose(np.asarray(e["y"], float),
                                   [[1, 1, 2, 2]])
        np.testing.assert_allclose(np.asarray(e["ed"], float),
                                   [[1, 2.5, 4]])

    def test_values_form(self):
        y = val("y = discretize([0.5 1.5 9], [0 1 2], [10 20]);")
        np.testing.assert_allclose(y, [[10, 20, np.nan]],
                                   equal_nan=True)
        y = val("y = discretize([0 1 2], [0 1 2], [10; 20],"
                " 'IncludedEdge', 'right');")
        np.testing.assert_allclose(y, [[10, 10, 20]])

    def test_values_categorical(self):
        e = env("v = categorical({'lo','hi'});"
                "y = discretize([0.5 1.5 9], [0 1 2], v);")
        self.assertEqual(e["y"].data, [["lo", "hi", None]])
        self.assertEqual(tuple(e["y"].cats), ("hi", "lo"))

    def test_categorical_form_kept(self):
        e = env("y = discretize([0.5 1.5 9], [0 1 2],"
                " 'categorical', {'lo','hi'});")
        self.assertEqual(e["y"].data, [["lo", "hi", None]])
        self.assertTrue(e["y"].ordinal)

    def test_shape_preserved_and_inf_edges(self):
        y = val("y = discretize([0.5; 1.5; Inf], [-Inf 1 Inf]);")
        np.testing.assert_allclose(y, [[1], [2], [2]])

    def test_errors(self):
        for src in ("y = discretize([1 2], [2 1]);",
                    "y = discretize([1 2], [0 1 2], [10]);",
                    "y = discretize([1 2], 0);",
                    "y = discretize([1 2], [0 1],"
                    " 'IncludedEdge', 'middle');"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class GroupsummaryArray(unittest.TestCase):
    def test_mean_documented_order(self):
        # A first, groupvars second: group 1 mean (1+2)/2,
        # group 2 mean (3+4)/2 -- the old signature gave the
        # transpose reading [1;1;2;2] here.
        y = val("y = groupsummary([1;2;3;4], [1;1;2;2], 'mean');")
        np.testing.assert_allclose(y, [[1.5], [3.5]])

    def test_bg_bc_sorted_groups(self):
        e = env("[b,bg,bc] = groupsummary([10;1;20;2],"
                " [2;1;2;1], 'sum');")
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[3], [30]])
        np.testing.assert_allclose(np.asarray(e["bg"], float),
                                   [[1], [2]])
        np.testing.assert_allclose(np.asarray(e["bc"], float),
                                   [[2], [2]])

    def test_matrix_columns_and_multiple_methods(self):
        y = val("y = groupsummary([1 10; 3 20; 5 30], [1;1;2],"
                " {'mean','max'});")
        np.testing.assert_allclose(y, [[2, 15, 3, 20],
                                       [5, 30, 5, 30]])

    def test_all_methods_hand_computed(self):
        # group 1: 1 2 2 NaN ; group 2: 5
        src = ("y = groupsummary([1;2;2;NaN;5], [1;1;1;1;2],"
               " {'sum','mean','median','mode','var','std',"
               "'min','max','range','nummissing','numunique',"
               "'nnz'});")
        g1 = [5, 5 / 3, 2, 2, 1 / 3, np.sqrt(1 / 3), 1, 2, 1,
              1, 2, 3]
        g2 = [5, 5, 5, 5, 0, 0, 5, 5, 0, 0, 1, 1]
        np.testing.assert_allclose(val(src), [g1, g2])

    def test_all_keyword(self):
        y = val("y = groupsummary([1;3], [1;1], 'all');")
        self.assertEqual(y.shape, (1, 12))
        np.testing.assert_allclose(y[0, :3], [4, 2, 2])

    def test_handle_sees_nan_named_method_omits(self):
        y = val("y = groupsummary([1;NaN;3], [1;1;1], @sum);")
        self.assertTrue(np.isnan(y[0, 0]))
        y = val("y = groupsummary([1;NaN;3], [1;1;1], 'sum');")
        np.testing.assert_allclose(y, [[4]])
        y = val("y = groupsummary([1;2;3;4], [1;1;2;2],"
                " @(x) [mean(x) max(x)]);")
        np.testing.assert_allclose(y, [[1.5, 2], [3.5, 4]])

    def test_cell_a_multi_input_handle(self):
        y = val("y = groupsummary({[1;2;3],[10;20;30]},"
                " [1;1;2], @(x,y) sum(x.*y));")
        np.testing.assert_allclose(y, [[50], [90]])

    def test_text_and_categorical_groups(self):
        e = env("[b,bg,bc] = groupsummary([1;2;3;4],"
                " {'b';'a';'b';'a'}, 'mean');")
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[3], [2]])
        self.assertEqual([r[0] for r in e["bg"].data], ["a", "b"])
        e = env("[b,bg] = groupsummary([1;2;3],"
                " categorical({'b';'a';'b'}), 'sum');")
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[2], [4]])
        self.assertEqual([r[0] for r in e["bg"].data], ["a", "b"])

    def test_two_grouping_vectors_bg_cell(self):
        e = env("[b,bg,bc] = groupsummary([10;20;30;40],"
                " {[1;1;2;2], [5;6;5;5]}, 'mean');")
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[10], [20], [35]])
        cells = e["bg"].flat_column_major()
        np.testing.assert_allclose(np.asarray(cells[0], float),
                                   [[1], [1], [2]])
        np.testing.assert_allclose(np.asarray(cells[1], float),
                                   [[5], [6], [5]])
        np.testing.assert_allclose(np.asarray(e["bc"], float),
                                   [[1], [1], [2]])

    def test_matrix_groupvars(self):
        y = val("y = groupsummary([10;20;30], [1 5; 1 6; 2 5],"
                " 'sum');")
        np.testing.assert_allclose(y, [[10], [20], [30]])

    def test_missing_group_default_and_excluded(self):
        e = env("[b,bg,bc] = groupsummary([1;100;3],"
                " [1;NaN;1], 'mean');")
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[2], [100]])
        bg = np.asarray(e["bg"], float)
        self.assertTrue(np.isnan(bg[1, 0]))
        y = val("y = groupsummary([1;100;3], [1;NaN;1], 'mean',"
                " 'IncludeMissingGroups', false);")
        np.testing.assert_allclose(y, [[2]])

    def test_include_empty_groups(self):
        e = env("[b,bg,bc] = groupsummary([10;20;30],"
                " {[1;1;2], [true;true;false]}, 'mean',"
                " 'IncludeEmptyGroups', true);")
        np.testing.assert_allclose(
            np.asarray(e["b"], float),
            [[np.nan], [15], [30], [np.nan]], equal_nan=True)
        np.testing.assert_allclose(np.asarray(e["bc"], float),
                                   [[0], [2], [1], [0]])

    def test_groupbins_edges(self):
        e = env("[b,bg,bc] = groupsummary([10;20;30;40],"
                " [1;3;5;9], [0 4 8], 'mean');")
        # bins [0,4): 10,20 ; [4,8): 30 ; 9 outside -> missing
        np.testing.assert_allclose(np.asarray(e["b"], float),
                                   [[15], [30], [40]])
        self.assertEqual([r[0] for r in e["bg"].data],
                         ["[0, 4)", "[4, 8]", None])
        np.testing.assert_allclose(np.asarray(e["bc"], float),
                                   [[2], [1], [1]])

    def test_groupbins_nbins_and_none_cell(self):
        y = val("y = groupsummary([10;20;30;40], [1;2;3;4], 2,"
                " 'mean');")
        np.testing.assert_allclose(y, [[15], [35]])
        y = val("y = groupsummary([10;20;30],"
                " {[1;1;2], [5;9;5]}, {'none', [0 7 10]},"
                " 'sum');")
        np.testing.assert_allclose(y, [[10], [20], [30]])

    def test_errors(self):
        for src in ("y = groupsummary([1;2], [1;1], 'count');",
                    "y = groupsummary([1;2], [1;1;2], 'mean');",
                    "y = groupsummary([1;2], [1;1]);",
                    "y = groupsummary([1;2], [1;1], 'bogus');",
                    "y = groupsummary([1;2], [1;1], 'mean',"
                    " 'IncludedEdge', 'right');"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class GroupsummaryTable(unittest.TestCase):
    def test_counts_only_and_mean_datavars(self):
        e = env("T = table([1;1;2;2], [10;20;30;50],"
                " [100;200;300;400], 'VariableNames',"
                " {'g','v','w'});"
                "y = groupsummary(T, 'g');")
        t = e["y"]
        self.assertEqual(t.names, ["g", "GroupCount"])
        np.testing.assert_allclose(np.asarray(t.cols[1], float),
                                   [[2], [2]])
        e = env("T = table([1;1;2;2], [10;20;30;50],"
                " [100;200;300;400], 'VariableNames',"
                " {'g','v','w'});"
                "y = groupsummary(T, 'g', 'mean', 'v');")
        t = e["y"]
        self.assertEqual(t.names, ["g", "GroupCount", "mean_v"])
        np.testing.assert_allclose(np.asarray(t.cols[2], float),
                                   [[15], [40]])

    def test_table_default_datavars_and_index_groupvars(self):
        e = env("T = table({'b';'a';'b'}, [1;2;3], [10;20;30],"
                " 'VariableNames', {'g','v','w'});"
                "y = groupsummary(T, 1, {'mean','max'});")
        t = e["y"]
        self.assertEqual(t.names,
                         ["g", "GroupCount", "mean_v", "mean_w",
                          "max_v", "max_w"])
        np.testing.assert_allclose(np.asarray(t.cols[2], float),
                                   [[2], [2]])
        np.testing.assert_allclose(np.asarray(t.cols[5], float),
                                   [[20], [30]])

    def test_table_groupbins_and_handle(self):
        e = env("T = table([1;3;5], [10;20;30],"
                " 'VariableNames', {'g','v'});"
                "y = groupsummary(T, 'g', [0 4 8], 'mean', 'v');")
        t = e["y"]
        self.assertEqual(t.names,
                         ["disc_g", "GroupCount", "mean_v"])
        np.testing.assert_allclose(np.asarray(t.cols[2], float),
                                   [[15], [30]])
        e = env("T = table([1;1;2], [10;20;30],"
                " 'VariableNames', {'g','v'});"
                "y = groupsummary(T, 'g', @sum, 'v');")
        self.assertEqual(e["y"].names,
                         ["g", "GroupCount", "fun1_v"])
        np.testing.assert_allclose(
            np.asarray(e["y"].cols[2], float), [[30], [30]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
