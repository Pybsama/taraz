#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for the groupbins argument (Plan-2 step 241, Lane 1).

Reference contract is the MathWorks documentation.  There is
no standalone groupbins function in MATLAB: groupbins is the
binning-scheme argument of groupsummary / groupcounts /
grouptransform / groupfilter (and kin), specified as "none",
a vector of bin edges, a positive integer number of equally
spaced bins, a time length / time-unit name (datetime and
duration grouping variables), or a cell array of schemes, one
per grouping variable.  Bins are [edges(i), edges(i+1)) with
the last bin closed on the right; 'IncludedEdge','right'
makes them (edges(i), edges(i+1)] with the first bin closed.
groupsummary already took the argument (step 189); this guard
covers the three functions that still rejected it by name:

- [B,BG,BP] = groupcounts(A[,groupbins][,Name,Value]) and
  G = groupcounts(T,groupvars[,groupbins][,Name,Value]):
  counts, sorted groups (ordinal categorical bin labels when
  binned, disc_<var> in a table), percentages in [0,100];
  'IncludeMissingGroups' (default true: NaN / outside-bin is
  a group), 'IncludeEmptyGroups' (default false: empty bins
  and unrepresented combinations are suppressed).
  Documented example: ItemsSold binned by [0 4 8 12 16] gives
  [4,8) 3 30%, [8,12) 4 40%, [12,16] 3 30% (the empty
  [0,4) bin suppressed).
- B = grouptransform(A,groupvars,groupbins,method[,...]):
  the step-185 methods applied within bins; [B,BG] returns
  the per-row bin labels.  NaN / outside-bin rows form one
  group, as NaN grouping rows already did.
- groupfilter(T,groupvars,groupbins,method[,datavars]) and
  [B,BG] = groupfilter(A,groupvars,groupbins,method): rows
  kept by the per-bin method; NaN / outside-bin rows belong
  to no group and are dropped, as missing rows already were.

Time-unit / datetime / duration binning and a standalone
groupbins(...) call are rejected by name (the latter is not
a MATLAB function; discretize(x,edges,'categorical') is the
documented way to bin a vector into a grouping variable).
"""
import math
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def col(v):
    return np.asarray(v, dtype=float).ravel().tolist()


def labels(v):
    return [row[0] for row in v.data]


class TestGroupcountsBins241(unittest.TestCase):
    def test_edges_array(self):
        e = env("[B,BG,BP] = groupcounts([1;2;3;4],"
                "[0 2.5 5]);")
        self.assertEqual(col(e["B"]), [2, 2])
        self.assertEqual(labels(e["BG"]),
                         ["[0, 2.5)", "[2.5, 5]"])
        self.assertEqual(col(e["BP"]), [50, 50])
        self.assertTrue(e["BG"].ordinal)

    def test_documented_table_example(self):
        # MathWorks groupcounts page: ItemsSold =
        # [14 13 8 5 10 16 8 6 7 11]', edges [0 4 8 12 16]
        e = env("TT = table([14;13;8;5;10;16;8;6;7;11],"
                "'VariableNames',{'ItemsSold'});"
                "G = groupcounts(TT,'ItemsSold',"
                "[0 4 8 12 16]);")
        g = e["G"]
        self.assertEqual(g.names, ["disc_ItemsSold",
                                   "GroupCount", "Percent"])
        self.assertEqual(labels(g.cols[0]),
                         ["[4, 8)", "[8, 12)", "[12, 16]"])
        self.assertEqual(col(g.cols[1]), [3, 4, 3])
        self.assertEqual(col(g.cols[2]), [30, 40, 30])

    def test_nbins_and_none_and_included_edge(self):
        e = env("[B,BG] = groupcounts([1;2;3;4],2);"
                "[C,CG] = groupcounts([2;1;2],'none');"
                "[D,DG] = groupcounts([0;2.5;5],[0 2.5 5],"
                "'IncludedEdge','right');")
        # 2 equal bins over [1,4]: [1,2.5) {1,2}, [2.5,4] {3,4}
        self.assertEqual(col(e["B"]), [2, 2])
        self.assertEqual(labels(e["BG"]),
                         ["[1, 2.5)", "[2.5, 4]"])
        self.assertEqual(col(e["C"]), [1, 2])
        self.assertEqual(col(e["CG"]), [1, 2])
        # right-inclusive: [0,2.5] {0,2.5}, (2.5,5] {5}
        self.assertEqual(col(e["D"]), [2, 1])
        self.assertEqual(labels(e["DG"]),
                         ["[0, 2.5]", "(2.5, 5]"])

    def test_empty_and_missing_groups(self):
        e = env("[B,BG] = groupcounts([1;9;NaN],[0 2 4]);"
                "[C,CG] = groupcounts([1;9;NaN],[0 2 4],"
                "'IncludeEmptyGroups',true);"
                "[D,DG] = groupcounts([1;9;NaN],[0 2 4],"
                "'IncludeMissingGroups',false);")
        # default: empty [2,4] suppressed, outside/NaN one
        # missing group last
        self.assertEqual(col(e["B"]), [1, 2])
        self.assertEqual(labels(e["BG"]), ["[0, 2)", None])
        self.assertEqual(col(e["C"]), [1, 0, 2])
        self.assertEqual(labels(e["CG"]),
                         ["[0, 2)", "[2, 4]", None])
        self.assertEqual(col(e["D"]), [1])
        self.assertEqual(labels(e["DG"]), ["[0, 2)"])

    def test_cell_bins_two_vars(self):
        e = env("[B,BG,BP] = groupcounts("
                "{[1;1;2;2],[10;20;10;20]},"
                "{'none',[0 15 25]});")
        # groups sorted: (1,[0,15)) (1,[15,25])
        # (2,[0,15)) (2,[15,25]), one each
        self.assertEqual(col(e["B"]), [1, 1, 1, 1])
        self.assertEqual(col(e["BP"]), [25, 25, 25, 25])
        bg = e["BG"].data[0]
        self.assertEqual(col(bg[0]), [1, 1, 2, 2])
        self.assertEqual(labels(bg[1]),
                         ["[0, 15)", "[15, 25]",
                          "[0, 15)", "[15, 25]"])

    def test_plain_forms_unchanged(self):
        e = env("[B,BG,BP] = groupcounts([1 1 2 2 3 5 3 3"
                " 1 4]');"
                "[C,CG] = groupcounts({'b','a','b'});"
                "[D,DG] = groupcounts([1;NaN;1]);"
                "T = table([1;1;2],'VariableNames',{'V'});"
                "G = groupcounts(T,'V');")
        # documented example counts
        self.assertEqual(col(e["B"]), [3, 2, 3, 1, 1])
        self.assertEqual(col(e["BG"]), [1, 2, 3, 4, 5])
        self.assertEqual(col(e["BP"]),
                         [30, 20, 30, 10, 10])
        self.assertEqual(col(e["C"]), [1, 2])
        self.assertEqual(labels(e["CG"]), ["a", "b"])
        self.assertEqual(col(e["D"]), [2, 1])
        self.assertTrue(math.isnan(col(e["DG"])[1]))
        g = e["G"]
        self.assertEqual(g.names,
                         ["V", "GroupCount", "Percent"])
        self.assertEqual(col(g.cols[1]), [2, 1])


class TestGrouptransformBins241(unittest.TestCase):
    def test_edges_meancenter(self):
        e = env("[B,BG] = grouptransform([10;20;30;40],"
                "[1;2;3;4],[0 2.5 5],'meancenter');")
        self.assertEqual(col(e["B"]), [-5, 5, -5, 5])
        self.assertEqual(labels(e["BG"]),
                         ["[0, 2.5)", "[0, 2.5)",
                          "[2.5, 5]", "[2.5, 5]"])

    def test_nbins_handle_and_replace(self):
        e = env("B = grouptransform([10;20;30;40],"
                "[1;2;3;4],2,@(x) x - min(x));"
                "C = grouptransform([10;20;30;40],"
                "[1;2;3;4],'none','meancenter',"
                "'ReplaceValues',false);")
        self.assertEqual(col(e["B"]), [0, 10, 0, 10])
        # 'none': each value its own group, centred to 0
        self.assertEqual(np.asarray(e["C"]).tolist(),
                         [[10, 0], [20, 0], [30, 0],
                          [40, 0]])

    def test_outside_bin_one_group(self):
        e = env("[B,BG] = grouptransform([10;20;60],"
                "[1;9;NaN],[0 2],'meancenter');")
        # bin [0,2] alone; outside+NaN one group centred
        self.assertEqual(col(e["B"]), [0, -20, 20])
        self.assertEqual(labels(e["BG"]),
                         ["[0, 2]", None, None])

    def test_plain_unchanged(self):
        e = env("[B,BG] = grouptransform([10;20;30;40],"
                "[1;1;2;2],'meancenter');")
        self.assertEqual(col(e["B"]), [-5, 5, -5, 5])
        self.assertEqual(col(e["BG"]), [1, 1, 2, 2])


class TestGroupfilterBins241(unittest.TestCase):
    def test_array_edges(self):
        e = env("[B,BG] = groupfilter([10;20;30;40],"
                "[1;2;3;4],[0 2.5 5],"
                "@(x) mean(x) > 15);")
        # both bins pass (means 15? no: 15 not > 15;
        # second bin mean 35 passes)
        self.assertEqual(col(e["B"]), [30, 40])
        self.assertEqual(labels(e["BG"]),
                         ["[2.5, 5]", "[2.5, 5]"])

    def test_table_edges_datavars(self):
        e = env("T = table([1;2;3;4],[10;20;30;40],"
                "'VariableNames',{'Age','Val'});"
                "G = groupfilter(T,'Age',[0 2.5 5],"
                "@(x) numel(x) > 1,'Val');")
        self.assertEqual(col(e["G"].cols[1]),
                         [10, 20, 30, 40])

    def test_outside_bin_dropped(self):
        e = env("[B,BG] = groupfilter([10;20;30],"
                "[1;9;1.5],[0 2],@(x) true);")
        self.assertEqual(col(e["B"]), [10, 30])

    def test_plain_unchanged(self):
        e = env("[B,BG] = groupfilter([10;20;30;40],"
                "[1;1;2;2],@(x) mean(x) > 15);")
        # group 1 mean 15 does not pass; group 2 does
        self.assertEqual(col(e["B"]), [30, 40])
        self.assertEqual(col(e["BG"]), [2, 2])


class TestRejected241(unittest.TestCase):
    def test_rejected_by_name(self):
        for src in (
                # standalone groupbins is not a MATLAB
                # function
                "B = groupbins([1;2;3],[0 2 4]);",
                # time-unit bins: datetime grouping only,
                # not implemented here
                "[B,BG] = groupcounts([1;2],'month');",
                "B = grouptransform([1;2],[1;2],'year',"
                "'meancenter');",
                # IncludedEdge without groupbins
                "[B,BG] = groupcounts([1;2],"
                "'IncludedEdge','right');",
                # non-increasing edges / bad nbins
                "[B,BG] = groupcounts([1;2],[2 0]);",
                "[B,BG] = groupcounts([1;2],0);",
                "[B,BG] = groupcounts([1;2],1.5);",
                # cell bins not matching grouping vars
                "[B,BG] = groupcounts([1;2],"
                "{[0 2],[0 2]});",
                # bins on text grouping variable
                "[B,BG] = groupcounts({'a';'b'},[0 1 2]);",
                # unknown option
                "[B,BG] = groupcounts([1;2],[0 2],"
                "'Bogus',true);"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


if __name__ == "__main__":
    unittest.main()
