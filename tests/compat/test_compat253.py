#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for datetime conversion functions (Plan-2 step 253, Lane 1).

isnat, isdst, tzoffset, posixtime, juliandate, convertTo and
calendar were entirely undefined in Taraz (coordinator verified
missing from mr.BUILTINS, 2730 builtins; re-verified before this
step), although datetime/duration/calendarDuration exist, so
the standard documented conversions died at first call.  Taraz
datetimes are unzoned datenum doubles (NaN is NaT; the
constructor rejects 'TimeZone'), so the MathWorks unzoned
contracts (reference pages, R2026b) are the ones implemented:

- isnat(t): logical, same size, true exactly at NaT.
- isdst(t): false for all elements when TimeZone is empty
  (documented sentence on the isdst page).
- tzoffset(t) / [dt,dst] = tzoffset(t): the offset of an
  unzoned datetime is documented as not defined, so both
  outputs are NaN durations of the same size.
- posixtime(t): seconds since 1970-01-01 00:00 UTC, unzoned
  values treated as UTC.  Documented unzoned example:
  datetime('2016-07-29 10:05:24') + calmonths(1:3) ->
  [1472465124 1475143524 1477735524].
- juliandate(t): days since noon UTC 24-Nov-4714 BCE
  (proleptic Gregorian), unzoned treated as UTC.  Documented
  unzoned example (same three dates) ->
  [2457629.92041667 2457660.92041667 2457690.92041667].
- convertTo(D,dateType): the double-output dateTypes
  'excel' (documented example D = datetime(2019,10:12,1,12,0,0)
  -> [43739.5 43770.5 43800.5], with the documented 1900
  leap-year discontinuity), 'excel1904', 'juliandate',
  'modifiedjuliandate', 'posixtime', 'yyyymmdd' (documented
  20140402 = 2-Apr-2014) and 'datenum'.  The uint64/int64
  dateTypes ('ntp', '.net', 'ntfs', 'tt2000', 'epochtime')
  are rejected by name: Taraz numerics are doubles and
  cannot hold those tick counts exactly.
- calendar: c = calendar(y,m) / calendar(d) / calendar
  returns the 6-by-7 Sunday-first month matrix (zeros
  outside the month); with no output it displays the month
  with a header (documented December 1999 form).

timezones is catalogued rejected, not registered: MATLAB's
446-by-4 IANA table (Name/Area/UTCOffset/DSTOffset, plus the
database version as second output) is data Taraz does not
carry, and the host's zoneinfo list (498 names incl. aliases,
version host-dependent, absent on some installs) is not that
table, so returning it would be invented data.
"""
import datetime as _dt
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def row(v):
    return np.asarray(v, dtype=float).ravel().tolist()


THREE = ("t=datetime('2016-07-29 10:05:24')+calmonths(1:3);")


class TestIsnat253(unittest.TestCase):
    def test_nat_positions_and_shape(self):
        e = env("t=[datetime(2020,1,1) NaT;"
                 "NaT datetime(2020,1,2)]; tf=isnat(t);"
                 "s=isnat(NaT); n=isnat(datetime(2020,1,1));")
        self.assertEqual(e["tf"].dtype, bool)
        self.assertEqual(e["tf"].shape, (2, 2))
        self.assertEqual(e["tf"].tolist(),
                         [[False, True], [True, False]])
        self.assertEqual(e["s"].tolist(), [[True]])
        self.assertEqual(e["n"].tolist(), [[False]])


class TestIsdstTzoffset253(unittest.TestCase):
    def test_isdst_unzoned_all_false(self):
        # documented: false for all elements when TimeZone
        # is empty; every Taraz datetime is unzoned
        e = env("t=datetime(2014,3,7:11); tf=isdst(t);"
                 "n=isdst(NaT);")
        self.assertEqual(e["tf"].dtype, bool)
        self.assertEqual(e["tf"].ravel().tolist(),
                         [False] * 5)
        self.assertEqual(e["n"].tolist(), [[False]])

    def test_tzoffset_unzoned_not_defined(self):
        e = env("t=datetime(2020,1,1:3);"
                 "[dt,dst]=tzoffset(t); s=tzoffset(NaT);"
                 "h=hours(dt);")
        self.assertEqual(e["dt"].shape, (1, 3))
        self.assertEqual(e["dst"].shape, (1, 3))
        self.assertTrue(all(np.isnan(x)
                            for x in row(e["h"])))
        self.assertTrue(all(np.isnan(x) for r in e["dst"].data
                            for x in r))
        self.assertEqual(e["s"].shape, (1, 1))
        self.assertTrue(np.isnan(e["s"].data[0][0]))


class TestPosixtime253(unittest.TestCase):
    def test_documented_unzoned_example(self):
        e = env(THREE + "p=posixtime(t);")
        self.assertEqual(row(e["p"]),
                         [1472465124, 1475143524, 1477735524])

    def test_epoch_fractional_and_nat(self):
        e = env("a=posixtime(datetime(1970,1,1));"
                 "b=posixtime(datetime(1970,1,2,0,0,0));"
                 "c=posixtime(datetime(1969,12,31,12,0,0));"
                 "d=posixtime(datetime(2020,1,1)+seconds(0.5));"
                 "n=posixtime(NaT);")
        self.assertEqual(row(e["a"]), [0])
        self.assertEqual(row(e["b"]), [86400])
        self.assertEqual(row(e["c"]), [-43200])
        # epoch value itself, independent of Taraz internals
        epoch = _dt.datetime(2020, 1, 1,
                             tzinfo=_dt.timezone.utc).timestamp()
        self.assertAlmostEqual(row(e["d"])[0], epoch + 0.5,
                               places=3)
        self.assertTrue(np.isnan(row(e["n"])[0]))


class TestJuliandate253(unittest.TestCase):
    def test_documented_unzoned_example(self):
        e = env(THREE + "jd=juliandate(t);")
        for got, want in zip(row(e["jd"]),
                             [2457629.92041667,
                              2457660.92041667,
                              2457690.92041667]):
            self.assertAlmostEqual(got, want, places=5)

    def test_noon_epoch_and_nat(self):
        # Julian dates begin at noon: 2014-05-01 12:00 UTC
        # is the integer 2456779, midnight is .5 before it
        e = env("a=juliandate(datetime(2014,5,1,12,0,0));"
                 "b=juliandate(datetime(2014,5,1));"
                 "n=juliandate(NaT);")
        self.assertAlmostEqual(row(e["a"])[0], 2456779.0,
                               places=9)
        self.assertAlmostEqual(row(e["b"])[0], 2456778.5,
                               places=9)
        self.assertTrue(np.isnan(row(e["n"])[0]))


class TestConvertTo253(unittest.TestCase):
    def test_documented_excel_example(self):
        e = env("D=datetime(2019,10:12,1,12,0,0);"
                 "X=convertTo(D,'excel');")
        self.assertEqual(row(e["X"]),
                         [43739.5, 43770.5, 43800.5])

    def test_excel_1900_discontinuity(self):
        # documented: Excel wrongly treats 1900 as a leap
        # year; one extra day between 28-Feb and 1-Mar-1900
        e = env("a=convertTo(datetime(1900,1,1),'excel');"
                 "b=convertTo(datetime(1900,2,28),'excel');"
                 "c=convertTo(datetime(1900,3,1),'excel');")
        self.assertEqual(row(e["a"]), [1])
        self.assertEqual(row(e["b"]), [59])
        self.assertEqual(row(e["c"]), [61])

    def test_other_double_types(self):
        e = env("D=datetime(2019,10,1,12,0,0);"
                 "a=convertTo(D,'excel1904');"
                 "b=convertTo(datetime(2014,4,2),'yyyymmdd');"
                 "c=convertTo(D,'datenum'); n=datenum(D);"
                 "p=convertTo(D,'posixtime'); q=posixtime(D);"
                 "j=convertTo(D,'juliandate');"
                 "k=juliandate(D);"
                 "m=convertTo(datetime(1858,11,17),"
                 "'modifiedjuliandate');"
                 "z=convertTo(NaT,'posixtime');"
                 "y=convertTo(NaT,'yyyymmdd');")
        self.assertEqual(row(e["a"]), [43739.5 - 1462])
        self.assertEqual(row(e["b"]), [20140402])
        self.assertEqual(row(e["c"]), row(e["n"]))
        self.assertEqual(row(e["p"]), row(e["q"]))
        self.assertEqual(row(e["j"]), row(e["k"]))
        self.assertEqual(row(e["m"]), [0])
        self.assertTrue(np.isnan(row(e["z"])[0]))
        self.assertTrue(np.isnan(row(e["y"])[0]))


class TestCalendar253(unittest.TestCase):
    def test_december_1999_matrix(self):
        # documented display month; 1-Dec-1999 was Wednesday
        e = env("c=calendar(1999,12);")
        self.assertEqual(e["c"].shape, (6, 7))
        self.assertEqual(e["c"].tolist(), [
            [0, 0, 0, 1, 2, 3, 4],
            [5, 6, 7, 8, 9, 10, 11],
            [12, 13, 14, 15, 16, 17, 18],
            [19, 20, 21, 22, 23, 24, 25],
            [26, 27, 28, 29, 30, 31, 0],
            [0, 0, 0, 0, 0, 0, 0]])

    def test_input_forms_agree(self):
        e = env("a=calendar(2014,5);"
                 "b=calendar(datetime(2014,5,20,13,0,0));"
                 "c=calendar('2014-05-20');"
                 "d=calendar(datenum(2014,5,20));"
                 "f=calendar(2015,2);")
        for k in ("b", "c", "d"):
            self.assertEqual(e[k].tolist(), e["a"].tolist(), k)
        # 1-May-2014 Thursday, 31 days
        self.assertEqual(e["a"].tolist()[0],
                         [0, 0, 0, 0, 1, 2, 3])
        self.assertEqual(e["a"].tolist()[4],
                         [25, 26, 27, 28, 29, 30, 31])
        # Feb-2015 starts Sunday, 28 days: exactly 4 weeks
        self.assertEqual(e["f"].tolist()[0],
                         [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(e["f"].tolist()[3],
                         [22, 23, 24, 25, 26, 27, 28])
        self.assertEqual(e["f"].tolist()[4], [0] * 7)

    def test_display_form_and_current_month(self):
        r = run_source("calendar(1999,12);")
        text = "\n".join(r.output)
        self.assertIn("December 1999", text)
        self.assertIn("Su", text)
        self.assertIn("Sa", text)
        # assignment form displays nothing
        r2 = run_source("c=calendar(1999,12);")
        self.assertEqual(r2.output, [])
        # current month: 6x7, contains today, max = month end
        e = env("c=calendar;")
        today = _dt.date.today()
        vals = [int(x) for x in np.asarray(e["c"]).ravel()]
        self.assertEqual(e["c"].shape, (6, 7))
        self.assertIn(today.day, vals)
        import calendar as _cal
        self.assertEqual(max(vals),
                         _cal.monthrange(today.year,
                                         today.month)[1])


class TestEmptyAndExist253(unittest.TestCase):
    def test_empty_shapes(self):
        e = env("t=datetime(zeros(0,3),1,1);"
                 "a=isnat(t); b=isdst(t);"
                 "[dt,dst]=tzoffset(t); p=posixtime(t);"
                 "j=juliandate(t);"
                 "x=convertTo(t,'excel');"
                 "y=convertTo(t,'yyyymmdd');")
        for k in ("a", "b", "p", "j", "x", "y"):
            self.assertEqual(e[k].shape, (0, 3), k)
        self.assertEqual(e["a"].dtype, bool)
        self.assertEqual(e["b"].dtype, bool)
        self.assertEqual(e["dt"].shape, (0, 3))
        self.assertEqual(e["dst"].shape, (0, 3))

    def test_exist(self):
        for name in ("isnat", "isdst", "tzoffset",
                     "posixtime", "juliandate", "convertTo",
                     "calendar"):
            e = env(f"x=exist('{name}');")
            self.assertEqual(row(e["x"]), [5], name)
        # timezones: catalogued rejected, not registered
        e = env("x=exist('timezones');")
        self.assertEqual(row(e["x"]), [0])


class TestRejected253(unittest.TestCase):
    def test_rejected_by_name(self):
        for src in (
                "x=isnat(738427);",
                "x=isnat('NaT');",
                "x=isnat();",
                "x=isdst(738427);",
                "x=tzoffset(738427);",
                "x=tzoffset(datetime(2020,1,1),1);",
                "x=posixtime(738427);",
                "x=posixtime(hours(3));",
                "x=juliandate('2020-01-01');",
                "x=convertTo(datetime(2020,1,1));",
                "x=convertTo(738427,'excel');",
                "x=convertTo(datetime(2020,1,1),'bogus');",
                "x=convertTo(datetime(2020,1,1),'.net');",
                "x=convertTo(datetime(2020,1,1),'ntp');",
                "x=convertTo(datetime(2020,1,1),'ntfs');",
                "x=convertTo(datetime(2020,1,1),'tt2000');",
                "x=convertTo(datetime(2020,1,1),'epochtime',"
                "'Epoch','2001-01-01');",
                "c=calendar(2014,13);",
                "c=calendar(2014,0);",
                "c=calendar(2014.5,5);",
                "c=calendar(-1,5);",
                "c=calendar(NaT);",
                "c=calendar('not a date');",
                "c=calendar(2014,5,1);",
                "c=calendar([2014 2015],5);",
                ):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


if __name__ == "__main__":
    unittest.main()
