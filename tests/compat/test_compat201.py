#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for calendar/datetime documented-contract gaps
(Plan-2 step 201, Lane 1).

Reference values are the MathWorks documented examples /
semantics (calmonths, between, dateshift, isbetween pages):
- datetime('2021-01-31') + calmonths(0:2) is
  31-Jan-2021, 28-Feb-2021, 31-Mar-2021 (clamping, and the
  clamp does not stick across the array).
- calmonths(15:17) + caldays(8) + hours(1.2345) converted
  back with calmonths(...) gives the whole months 15 16 17.
- dateshift(datetime(2013,1,1),'end','month',0:4) is
  31-Jan, 28-Feb, 31-Mar, 30-Apr, 31-May 2013, and
  between(t1, that, 'Days') is 30d 58d 89d 119d 150d.
- dateshift start-of-month / dayofweek Monday sequence
  (29-Feb-2020 Saturday -> Mondays 02/09/16-Mar-2020).
- isbetween closed by default; 'open' / 'closedleft' /
  'closedright' exclude/include the bounds as named;
  numeric isbetween([1 3 5 7 9],2,7) = 0 1 1 1 0.
- between default components satisfy t1 + dt == t2.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def ymd(src, var="y"):
    e = env(src + f" yy = year({var}); mm = month({var});"
                  f" dd = day({var});")
    return (e["yy"].tolist(), e["mm"].tolist(),
            e["dd"].tolist())


class TestCalUnits201(unittest.TestCase):
    def test_calmonths_clamping_documented(self):
        yy, mm, dd = ymd(
            "y = datetime('2021-01-31') + calmonths(0:2);")
        self.assertEqual(yy, [[2021.0, 2021.0, 2021.0]])
        self.assertEqual(mm, [[1.0, 2.0, 3.0]])
        self.assertEqual(dd, [[31.0, 28.0, 31.0]])

    def test_calmonths_no_sticky_month_end_by_default(self):
        yy, mm, dd = ymd(
            "y = datetime('2021-02-28') + calmonths(0:2);")
        self.assertEqual(dd, [[28.0, 28.0, 28.0]])
        self.assertEqual(mm, [[2.0, 3.0, 4.0]])

    def test_calmonths_endofmonth_arithmetic_method(self):
        yy, mm, dd = ymd(
            "y = datetime('2021-02-28') + calmonths(0:2,"
            " 'ArithmeticMethod', 'endofmonth');")
        self.assertEqual(dd, [[28.0, 31.0, 30.0]])

    def test_calyears_leap_clamp_and_subtract(self):
        yy, mm, dd = ymd(
            "y = datetime(2024,2,29) + calyears(1);")
        self.assertEqual((yy, mm, dd),
                         ([[2025.0]], [[2.0]], [[28.0]]))
        yy, mm, dd = ymd(
            "y = datetime(2024,3,31) - calmonths(1);")
        self.assertEqual(dd, [[29.0]])  # leap Feb

    def test_calquarters_calweeks_caldays(self):
        yy, mm, dd = ymd(
            "y = datetime(2024,1,15) + calquarters(1)"
            " + calweeks(1) + caldays(1);")
        self.assertEqual((mm, dd), ([[4.0]], [[23.0]]))

    def test_class_and_iscalendarduration(self):
        e = env("c = calmonths(3); k = class(c);"
                " tf = iscalendarduration(c);"
                " tf2 = isduration(c);")
        self.assertEqual(e["k"], "calendarDuration")
        self.assertTrue(bool(e["tf"][0, 0]))
        self.assertFalse(bool(e["tf2"][0, 0]))

    def test_whole_unit_conversion_back(self):
        e = env("x = calmonths(15:17) + caldays(8)"
                " + hours(1.2345); m = calmonths(x);"
                " d = caldays(x); yr = calyears(x);"
                " q = calquarters(calmonths(7));"
                " w = calweeks(caldays(15));")
        self.assertTrue(np.allclose(e["m"], [[15, 16, 17]]))
        self.assertTrue(np.allclose(e["d"], [[8, 8, 8]]))
        self.assertTrue(np.allclose(e["yr"], [[1, 1, 1]]))
        self.assertTrue(np.allclose(e["q"], [[2]]))
        self.assertTrue(np.allclose(e["w"], [[2]]))

    def test_calendar_duration_arithmetic(self):
        e = env("a = calmonths(2) + caldays(3);"
                " b = a - calmonths(1); m = calmonths(b);"
                " d = caldays(b); c = 2 * calweeks(1);"
                " dd = caldays(c); n = -caldays(5);"
                " nd = caldays(n);"
                " eq = (calmonths(12) == calyears(1));"
                " ne = (calmonths(1) == caldays(30));")
        self.assertTrue(np.allclose(e["m"], [[1]]))
        self.assertTrue(np.allclose(e["d"], [[3]]))
        self.assertTrue(np.allclose(e["dd"], [[14]]))
        self.assertTrue(np.allclose(e["nd"], [[-5]]))
        self.assertTrue(bool(e["eq"][0, 0]))
        self.assertFalse(bool(e["ne"][0, 0]))

    def test_calendar_duration_constructor(self):
        e = env("c = calendarDuration(1, 2, 3);"
                " m = calmonths(c); d = caldays(c);"
                " z = calendarDuration(); zm = calmonths(z);")
        self.assertTrue(np.allclose(e["m"], [[14]]))
        self.assertTrue(np.allclose(e["d"], [[3]]))
        self.assertTrue(np.allclose(e["zm"], [[0]]))

    def test_noninteger_calendar_unit_is_error(self):
        env("c = calmonths(1);")  # the function exists
        with self.assertRaises(EvalError):
            env("c = calmonths(1.5);")


class TestDateshift201(unittest.TestCase):
    def test_end_of_month_sequence_documented(self):
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2013,1,1), 'end',"
            " 'month', 0:4);")
        self.assertEqual(dd, [[31.0, 28.0, 31.0, 30.0, 31.0]])
        self.assertEqual(mm, [[1.0, 2.0, 3.0, 4.0, 5.0]])

    def test_start_of_month_and_year_quarter_week(self):
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2014,4,15), 'start',"
            " 'month', 0:2);")
        self.assertEqual(dd, [[1.0, 1.0, 1.0]])
        self.assertEqual(mm, [[4.0, 5.0, 6.0]])
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2024,5,20), 'start',"
            " 'quarter');")
        self.assertEqual((mm, dd), ([[4.0]], [[1.0]]))
        # 2024-05-20 is a Monday; week starts Sunday 19th.
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2024,5,20), 'start',"
            " 'week');")
        self.assertEqual(dd, [[19.0]])
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2024,5,20), 'end',"
            " 'year');")
        self.assertEqual((mm, dd), ([[12.0]], [[31.0]]))

    def test_dayofweek_documented(self):
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2020,2,29), 'dayofweek',"
            " 'Monday', 1:3);")
        self.assertEqual(mm, [[3.0, 3.0, 3.0]])
        self.assertEqual(dd, [[2.0, 9.0, 16.0]])
        # No rule defaults to 'next' (documented; step 357
        # corrected this pin, which expected the previous
        # Sunday): Sat 29-Feb-2020 -> Sun 1-Mar-2020.  The
        # numeric rule 0 above still means the most recent
        # such weekday, today if it matches.
        yy, mm, dd = ymd(
            "y = dateshift(datetime(2020,2,29), 'dayofweek',"
            " 1);")
        self.assertEqual((mm, dd), ([[3.0]], [[1.0]]))

    def test_start_end_day_hour(self):
        e = env("t = datetime(2024,5,20,13,45,30);"
                " a = dateshift(t, 'start', 'day');"
                " b = dateshift(t, 'start', 'hour');"
                " ha = hour(a); hb = hour(b); mb = minute(b);")
        self.assertTrue(np.allclose(e["ha"], [[0]]))
        self.assertTrue(np.allclose(e["hb"], [[13]]))
        self.assertTrue(np.allclose(e["mb"], [[0]]))


class TestBetween201(unittest.TestCase):
    def test_between_days_documented(self):
        e = env("t1 = datetime(2013,1,1);"
                " t2 = dateshift(t1, 'end', 'month', 0:4);"
                " dt = between(t1, t2, 'Days');"
                " d = caldays(dt);")
        self.assertTrue(np.allclose(
            e["d"], [[30, 58, 89, 119, 150]]))

    def test_between_default_round_trip(self):
        e = env("t1 = datetime(2021,1,31,10,0,0);"
                " t2 = datetime(2023,3,15,12,30,0);"
                " dt = between(t1, t2);"
                " back = t1 + dt; ok = (back == t2);"
                " m = calmonths(dt); d = caldays(dt);")
        self.assertTrue(bool(e["ok"][0, 0]))
        # 2y 1mo (31-Jan-2021 + 25mo = 28-Feb-2023 clamped)
        # then 15d and 2.5h of time.
        self.assertTrue(np.allclose(e["m"], [[25]]))
        self.assertTrue(np.allclose(e["d"], [[15]]))

    def test_between_components_and_negative(self):
        e = env("dt = between(datetime(2024,1,1),"
                " datetime(2024,3,20), {'months','days'});"
                " m = calmonths(dt); d = caldays(dt);"
                " dt2 = between(datetime(2024,3,20),"
                " datetime(2024,1,1), {'months','days'});"
                " m2 = calmonths(dt2); d2 = caldays(dt2);")
        self.assertTrue(np.allclose(e["m"], [[2]]))
        self.assertTrue(np.allclose(e["d"], [[19]]))
        self.assertTrue(np.allclose(e["m2"], [[-2]]))
        self.assertTrue(np.allclose(e["d2"], [[-19]]))

    def test_caldiff(self):
        e = env("t = datetime(2024,1,1) + calmonths(0:3);"
                " d = caldiff(t, 'days'); dd = caldays(d);")
        self.assertTrue(np.allclose(e["dd"], [[31, 29, 31]]))


class TestIsbetween201(unittest.TestCase):
    def test_datetime_closed_default_documented(self):
        e = env("tl = datetime(2014,5,16);"
                " tu = datetime(2014,5,23);"
                " t = tl + caldays(2:2:10);"
                " tf = isbetween(t, tl, tu);")
        self.assertEqual(e["tf"].tolist(),
                         [[True, True, True, False, False]])

    def test_interval_types(self):
        e = env("a = 1:7;"
                " o = isbetween(a, 3, 6, 'open');"
                " cl = isbetween(a, 3, 6, 'closedleft');"
                " cr = isbetween(a, 3, 6, 'closedright');"
                " c = isbetween(a, 3, 6);")
        self.assertEqual(e["o"].tolist()[0],
                         [False, False, False, True, True,
                          False, False])
        self.assertEqual(e["cl"].tolist()[0],
                         [False, False, True, True, True,
                          False, False])
        self.assertEqual(e["cr"].tolist()[0],
                         [False, False, False, True, True,
                          True, False])
        self.assertEqual(e["c"].tolist()[0],
                         [False, False, True, True, True,
                          True, False])

    def test_numeric_documented(self):
        e = env("tf = isbetween([1 3 5 7 9], 2, 7);")
        self.assertEqual(e["tf"].tolist(),
                         [[False, True, True, True, False]])


class TestEomdayEtime201(unittest.TestCase):
    def test_eomday(self):
        e = env("d = eomday(2024, 2); d2 = eomday(2023, 2);"
                " d3 = eomday([2024 2024], [1 4]);")
        self.assertTrue(np.allclose(e["d"], [[29]]))
        self.assertTrue(np.allclose(e["d2"], [[28]]))
        self.assertTrue(np.allclose(e["d3"], [[31, 30]]))

    def test_etime(self):
        e = env("s = etime([2024 1 2 0 0 0],"
                " [2024 1 1 0 0 0]);")
        self.assertTrue(np.allclose(e["s"], [[86400]]))


if __name__ == "__main__":
    unittest.main()
