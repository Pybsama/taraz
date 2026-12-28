#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for timerange / withtol / synchronize
(Plan-2 step 237, Lane 1) -- closes the step-213
flagged timetable gap.

Reference contract is the MathWorks documentation
(timerange / withtol / synchronize pages), from
knowledge of those pages:
- timerange(start,end) is the half-open interval
  [start,end) by default ('openright'); 'closed'
  [start,end], 'open' (start,end) and 'openleft'
  (start,end] are the other interval types.  Bounds
  are datetime/duration scalars or date text.  The
  selector is a timetable row subscript:
  TT(timerange(...),:), stored in a variable first,
  and TT(timerange(...),:) = [] deletes those rows.
- withtol(rowTimes,tol) selects rows whose times are
  within tol (a duration) of any listed time.
- synchronize(TT1,TT2,...) aligns timetables on the
  union of row times filling with missing values by
  default; newTimes may be 'union' / 'intersection' /
  'first' / 'last' / 'regular' (with 'TimeStep' or
  'SampleRate') or an explicit time vector, and the
  fill method 'fillwithmissing' / 'fillwithconstant'
  (with 'Constant') / 'previous' / 'next' / 'nearest'
  / 'linear' / 'spline' / 'pchip' / 'makima'.
  Interpolation outside a timetable's span is missing;
  'previous' carries the last value forward, 'next'
  carries the first value backward, 'nearest' always
  takes the nearest row.  Clashing variable names take
  _1/_2 suffixes here (MATLAB appends the input
  timetable names, which a builtin cannot see).
- The pre-existing Taraz synchronize dialect (phase
  575: 'Method'/'Grid' name-values, (times,X) pairs,
  [TT,info]) keeps working with its old semantics
  (default linear, outside-span missing, regular over
  the overlap); only the ambiguous plain
  synchronize(TT1,TT2) form takes the MATLAB default.

Spline/pchip expected values are computed with scipy
(CubicSpline not-a-knot / PchipInterpolator), the
independent reference; makima is checked against
Taraz's fuzz-verified makima builtin (scipy 1.11 has
no makima).
"""
import math
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def col(table, name):
    return np.asarray(
        table.cols[table.names.index(name)],
        dtype=float).ravel().tolist()


def assert_col(case, table, name, expected):
    got = col(table, name)
    case.assertEqual(len(got), len(expected))
    for g, e in zip(got, expected):
        if e is None:
            case.assertTrue(math.isnan(g), (name, got))
        else:
            case.assertAlmostEqual(g, e, places=9)


HOURLY = ("t = datetime(2015,12,18,8,0,0) + hours(0:4)';"
          "TT = timetable(t, [80;81;82;83;84],"
          "'VariableNames',{'Temp'});")


class TestTimerange237(unittest.TestCase):
    def test_default_openright_and_types(self):
        e = env(HOURLY +
                "A = TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,12,0,0)),:);"
                "B = TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,12,0,0),'closed'),:);"
                "C = TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,12,0,0),'open'),:);"
                "D = TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,12,0,0),'openleft'),:);"
                "E = TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,12,0,0),'openright'),:);")
        # [09,12) = 09,10,11 ; [09,12] adds 12 ;
        # (09,12) = 10,11 ; (09,12] = 10,11,12
        self.assertEqual(col(e["A"], "Temp"), [81, 82, 83])
        self.assertEqual(col(e["B"], "Temp"),
                         [81, 82, 83, 84])
        self.assertEqual(col(e["C"], "Temp"), [82, 83])
        self.assertEqual(col(e["D"], "Temp"), [82, 83, 84])
        self.assertEqual(col(e["E"], "Temp"), [81, 82, 83])
        self.assertTrue(e["A"].is_timetable)
        self.assertEqual(e["A"].height, 3)

    def test_text_bounds_stored_and_var_pick(self):
        e = env(HOURLY +
                "S = timerange('2015-12-18 09:00:00',"
                "'2015-12-18 11:00:00');"
                "A = TT(S,:); B = TT(S,'Temp');")
        self.assertEqual(col(e["A"], "Temp"), [81, 82])
        self.assertEqual(col(e["B"], "Temp"), [81, 82])

    def test_duration_rowtimes(self):
        e = env("TT = timetable(hours([0;1;2;3]),"
                "[10;20;30;40],'VariableNames',{'V'});"
                "A = TT(timerange(hours(1),hours(3)),:);"
                "B = TT(timerange(hours(1),hours(3),"
                "'closed'),:);")
        self.assertEqual(col(e["A"], "V"), [20, 30])
        self.assertEqual(col(e["B"], "V"), [20, 30, 40])

    def test_delete_rows_keeps_timetable(self):
        e = env(HOURLY +
                "TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,11,0,0)),:) = [];")
        self.assertTrue(e["TT"].is_timetable)
        self.assertEqual(col(e["TT"], "Temp"), [80, 83, 84])
        self.assertEqual(e["TT"].height, 3)

    def test_assign_through_selector(self):
        e = env(HOURLY +
                "TT(timerange(datetime(2015,12,18,9,0,0),"
                "datetime(2015,12,18,11,0,0)),'Temp') = 99;")
        self.assertTrue(e["TT"].is_timetable)
        self.assertEqual(col(e["TT"], "Temp"),
                         [80, 99, 99, 83, 84])

    def test_empty_selection(self):
        e = env(HOURLY +
                "A = TT(timerange(datetime(2016,1,1),"
                "datetime(2016,1,2)),:);"
                "B = TT(timerange(datetime(2016,1,2),"
                "datetime(2016,1,1),'closed'),:);")
        self.assertEqual(e["A"].height, 0)
        self.assertEqual(e["B"].height, 0)
        self.assertTrue(e["A"].is_timetable)

    def test_timerange_errors(self):
        for src in (
                # plain table has no row times
                "T = table([1;2]);"
                "A = T(timerange(hours(0),hours(1)),:);",
                # type mismatch: duration range, datetime rows
                HOURLY + "A = TT(timerange(hours(1),"
                "hours(2)),:);",
                # unknown interval type
                "S = timerange(hours(1),hours(2),'half');",
                # non-scalar bound
                "S = timerange(hours([1;2]),hours(3));"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestWithtol237(unittest.TestCase):
    def test_withtol_datetime(self):
        e = env("t = datetime(2015,12,18,8,0,0) + "
                "minutes([0;62;121;180])';"
                "TT = timetable(t,[1;2;3;4],"
                "'VariableNames',{'V'});"
                "A = TT(withtol(datetime(2015,12,18,9,0,0),"
                "minutes(5)),:);"
                "B = TT(withtol([datetime(2015,12,18,8,0,0);"
                "datetime(2015,12,18,11,0,0)],"
                "minutes(1)),:);")
        # 09:02 is within 5 min of 09:00; 08:00/11:00 exact
        self.assertEqual(col(e["A"], "V"), [2])
        self.assertEqual(col(e["B"], "V"), [1, 4])

    def test_withtol_duration_and_stored(self):
        e = env("TT = timetable(seconds([0;10;21;30]),"
                "[1;2;3;4],'VariableNames',{'V'});"
                "S = withtol(seconds(20),seconds(2));"
                "A = TT(S,:);")
        self.assertEqual(col(e["A"], "V"), [3])

    def test_withtol_errors(self):
        for src in (
                "S = withtol(datetime(2015,12,18),"
                "seconds(-5));",
                "S = withtol(datetime(2015,12,18));",
                "S = withtol(datetime(2015,12,18),5);",
                HOURLY + "A = TT(withtol(hours(1),"
                "minutes(5)),:);"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


SYNC = ("TT1 = timetable(datetime(2026,1,1) + days([0;2]),"
        "[0;20],'VariableNames',{'a'});"
        "TT2 = timetable(datetime(2026,1,1) + days([1;3]),"
        "[100;300],'VariableNames',{'b'});")


class TestSynchronize237(unittest.TestCase):
    def test_default_union_fillwithmissing(self):
        e = env(SYNC + "TT = synchronize(TT1,TT2);")
        self.assertTrue(e["TT"].is_timetable)
        self.assertEqual(e["TT"].height, 4)
        assert_col(self, e["TT"], "a", [0, None, 20, None])
        assert_col(self, e["TT"], "b", [None, 100, None, 300])

    def test_intersection_first_last(self):
        e = env("TT1 = timetable(hours([0;1;2]),[0;10;20],"
                "'VariableNames',{'a'});"
                "TT2 = timetable(hours([1;2;3]),"
                "[100;200;300],'VariableNames',{'b'});"
                "I = synchronize(TT1,TT2,'intersection');"
                "F = synchronize(TT1,TT2,'first','linear');"
                "L = synchronize(TT1,TT2,'last','linear');")
        assert_col(self, e["I"], "a", [10, 20])
        assert_col(self, e["I"], "b", [100, 200])
        assert_col(self, e["F"], "a", [0, 10, 20])
        assert_col(self, e["F"], "b", [None, 100, 200])
        assert_col(self, e["L"], "a", [10, 20, None])
        assert_col(self, e["L"], "b", [100, 200, 300])

    def test_newtimes_vector_linear(self):
        e = env(SYNC + "TT = synchronize(TT1,TT2,"
                "datetime(2026,1,1) + days([0.5;1.5;2.5]),"
                "'linear');")
        assert_col(self, e["TT"], "a", [5, 15, None])
        assert_col(self, e["TT"], "b", [None, 150, 250])

    def test_method_third_arg_previous_next_nearest(self):
        e = env(SYNC +
                "P = synchronize(TT1,TT2,'previous');"
                "N = synchronize(TT1,TT2,'next');"
                "R = synchronize(TT1,TT2,'nearest');")
        # previous carries forward past the end, missing
        # before the first row; next mirrors it
        assert_col(self, e["P"], "a", [0, 0, 20, 20])
        assert_col(self, e["P"], "b", [None, 100, 100, 300])
        assert_col(self, e["N"], "a", [0, 20, 20, None])
        assert_col(self, e["N"], "b", [100, 100, 300, 300])
        assert_col(self, e["R"], "a", [0, 0, 20, 20])
        # day 2 is equidistant from b's day 1 and day 3;
        # the earlier row wins, as in retime
        assert_col(self, e["R"], "b", [100, 100, 100, 300])

    def test_regular_timestep_and_samplerate(self):
        e = env(SYNC +
                "TT = synchronize(TT1,TT2,'regular',"
                "'linear','TimeStep',days(1));"
                "TS = synchronize(TT1,TT2,'regular',"
                "'linear','SampleRate',1/86400);")
        self.assertEqual(e["TT"].height, 4)
        assert_col(self, e["TT"], "a", [0, 10, 20, None])
        assert_col(self, e["TT"], "b", [None, 100, 200, 300])
        assert_col(self, e["TS"], "a", [0, 10, 20, None])

    def test_fillwithconstant(self):
        e = env(SYNC +
                "TT = synchronize(TT1,TT2,'union',"
                "'fillwithconstant','Constant',-1);"
                "TD = synchronize(TT1,TT2,"
                "'fillwithconstant');")
        assert_col(self, e["TT"], "a", [0, -1, 20, -1])
        assert_col(self, e["TT"], "b", [-1, 100, -1, 300])
        assert_col(self, e["TD"], "a", [0, 0, 20, 0])

    def test_spline_pchip_makima_vs_scipy(self):
        from scipy.interpolate import (CubicSpline,
                                       PchipInterpolator)
        x = [0.0, 1.0, 2.0, 4.0]
        y = [0.0, 1.0, 0.0, 2.0]
        q = [0.5, 1.5, 3.0]
        # makima reference: Taraz's own makima builtin
        # (ext_fuzz230, fuzz-verified against the
        # documented modified-Akima formula; scipy 1.11
        # has no makima)
        mak = env("v = makima([0 1 2 4],[0 1 0 2],"
                  "[0.5 1.5 3]);")["v"].ravel()
        refs = {
            "spline": CubicSpline(x, y)(q),
            "pchip": PchipInterpolator(x, y)(q),
            "makima": mak,
        }
        for method, expected in refs.items():
            e = env("TT1 = timetable(hours([0;1;2;4]),"
                    "[0;1;0;2],'VariableNames',{'a'});"
                    "TT2 = timetable(hours([0;4]),[5;6],"
                    "'VariableNames',{'b'});"
                    f"TT = synchronize(TT1,TT2,"
                    f"hours([0.5;1.5;3]),'{method}');")
            assert_col(self, e["TT"], "a",
                       [float(v) for v in expected])

    def test_three_timetables_and_clash(self):
        e = env("A = timetable(hours([0;2]),[1;3],"
                "'VariableNames',{'v'});"
                "B = timetable(hours([1;2]),[10;20],"
                "'VariableNames',{'v'});"
                "C = timetable(hours([2]),[99],"
                "'VariableNames',{'w'});"
                "TT = synchronize(A,B,C);")
        self.assertEqual(e["TT"].names, ["v_1", "v_2", "w"])
        assert_col(self, e["TT"], "v_1", [1, None, 3])
        assert_col(self, e["TT"], "v_2", [None, 10, 20])
        assert_col(self, e["TT"], "w", [None, None, 99])

    def test_string_variable_methods(self):
        e = env("TT1 = timetable(hours([0;2]),"
                '["a";"c"],\'VariableNames\',{\'s\'});'
                "TT2 = timetable(hours([1]),[7],"
                "'VariableNames',{'b'});"
                "P = synchronize(TT1,TT2,'previous');"
                "D = synchronize(TT1,TT2);")
        p = e["P"].cols[e["P"].names.index("s")]
        self.assertEqual([r[0] for r in p.data],
                         ["a", "a", "c"])
        d = e["D"].cols[e["D"].names.index("s")]
        self.assertEqual([r[0] for r in d.data],
                         ["a", None, "c"])

    def test_synchronize_errors(self):
        for src in (
                SYNC + "TT = synchronize(TT1);",
                SYNC + "TT = synchronize(TT1,TT2,'bogus');",
                SYNC + "TT = synchronize(TT1,TT2,"
                "'union','bogus');",
                SYNC + "TT = synchronize(TT1,TT2,"
                "'regular','linear');",
                "TT1 = timetable(hours([0;1]),[1;2]);"
                "TT2 = timetable(datetime(2026,1,[1;2]),"
                "[3;4]); TT = synchronize(TT1,TT2);",
                SYNC + "TT = synchronize(TT1,table([1]));",
                SYNC + "TT = synchronize(TT1,TT2,"
                "hours([0;1]));"):
            with self.assertRaises(EvalError, msg=src):
                env(src)

    def test_legacy_dialect_kept(self):
        # phase-575 form: 'Method'/'Grid' name-values,
        # (times,X) pairs, [TT,info]; old semantics
        e = env(SYNC +
                "P = synchronize(TT1,TT2,'Method',"
                "'previous');"
                "[Q,info] = synchronize([0;2],[0;20],"
                "[1;3],[100;300]);")
        assert_col(self, e["P"], "a", [0, 0, 20, None])
        assert_col(self, e["Q"], "Var1_1", [0, 10, 20, None])
        self.assertEqual(float(e["info"].data[0][0]
                               ["rows"][0, 0]), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
