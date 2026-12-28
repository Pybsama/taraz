#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 354 guard: datetime/calendar + duration family.

Witness: fuzz354_scratch.py -- seeds 354354/2718/42 vs Python
datetime/calendar arithmetic, closed forms and the documented
MathWorks contract; 1125 mismatches / 3870 elements before
ext_fuzz354, 642 / 3870 after (11 missing documented names
added there, 483 elements).  Step 357 (ext_compat357) closed
D1..D8 against the documented MathWorks contract; the pins
below are green.  Two catalogue claims were rejected there:
D5 eomdate(StartDate,Months) is Excel EOMONTH (documented
MATLAB forms are eomdate(Date) and eomdate(Year,Month)) and
D6 split(duration,...) is undocumented (split is for
calendarDuration; duration components are hms).
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    v = env(src)[var]
    if isinstance(v, (mr.DateTimeArray, mr.DurationArray)):
        return np.array(v.data, dtype=float)
    return np.asarray(v, dtype=float)


class TestDatetimeGreen354(unittest.TestCase):
    def test_excel_family(self):
        self.assertEqual(
            val("x=exceltime(datetime(2023,1,31));")[0, 0], 44957)
        self.assertEqual(
            val("x=exceltime([datetime(1900,1,1) "
                "datetime(1900,2,28) datetime(1900,3,1)]);").ravel()
            .tolist(), [1.0, 59.0, 61.0])
        self.assertEqual(
            val("x=exceltime(datetime(2023,1,31),'1904');")[0, 0],
            44957 - 1462)
        self.assertEqual(
            val("x=yyyymmdd(datetime(2024,2,29));")[0, 0], 20240229)
        self.assertEqual(
            val("x=m2xdate(datenum(2023,1,31));")[0, 0], 44957)
        self.assertEqual(val("x=x2mdate(44957);")[0, 0], 738917)
        self.assertEqual(
            val("x=x2mdate(44957,0,'datetime');")[0, 0], 738917)
        with self.assertRaises(mr.EvalError):
            env("x=exceltime(5);")
        with self.assertRaises(mr.EvalError):
            env("x=exceltime(datetime(2023,1,1),'1905');")
        with self.assertRaises(mr.EvalError):
            env("x=x2mdate([1 2],7);")

    def test_addtodate_months(self):
        self.assertEqual(
            val("x=addtodate(datenum(2023,1,31),1,'month');")[0, 0],
            val("x=datenum(2023,2,28);")[0, 0])
        self.assertEqual(
            val("x=addtodate(datenum(2023,1,31),37,'hour');")[0, 0],
            738917 + 37 / 24)
        self.assertEqual(
            val("x=months(datenum(2023,1,31),"
                "datenum(2023,3,15));")[0, 0], 1)
        self.assertEqual(
            val("x=months(datetime(2023,3,15),"
                "datetime(2023,1,31));")[0, 0], -1)
        with self.assertRaises(mr.EvalError):
            env("x=addtodate(datenum(2023,1,1),1,'bogus');")
        with self.assertRaises(mr.EvalError):
            env("x=months(5,'x');")

    def test_weekdate_weeknum(self):
        # last Friday of Jan 2023 = 27-Jan; 3rd Monday = 16-Jan
        self.assertEqual(
            val("x=lweekdate(6,2023,1);")[0, 0],
            val("x=datenum(2023,1,27);")[0, 0])
        self.assertEqual(
            val("x=nweekdate(3,2,2023,1);")[0, 0],
            val("x=datenum(2023,1,16);")[0, 0])
        self.assertEqual(
            val("x=weeknum(datenum(2023,12,31));")[0, 0], 53)
        self.assertEqual(
            val("x=weeknum(datenum(2023,1,31));")[0, 0], 5)
        with self.assertRaises(mr.EvalError):
            env("x=lweekdate(8,2023,1);")
        with self.assertRaises(mr.EvalError):
            env("x=nweekdate(0,6,2023,1);")

    def test_isregular_time(self):
        self.assertTrue(
            val("x=isregular(datetime(2023,1,1)+days([0 1 2 3]));")
            [0, 0])
        self.assertFalse(
            val("x=isregular(datetime(2023,1,1)+days([0 1 3]));")
            [0, 0])
        self.assertTrue(
            val("x=isregular(datetime(2023,1,31)+calmonths(0:3),"
                "'months');")[0, 0])
        self.assertFalse(
            val("x=isregular(datetime(2023,1,31)+calmonths(0:3),"
                "'time');")[0, 0])
        e = env("[a,b]=isregular(minutes([0 15 30 45]));")
        self.assertTrue(np.asarray(e["a"]).ravel()[0])
        self.assertAlmostEqual(e["b"].data[0][0], 15 / 1440)
        e = env("[a,b]=isregular(datetime(2023,1,15)"
                "+calmonths(0:2:4),'months');")
        self.assertEqual(e["b"].data[0][0], (2, 0, 0.0))
        self.assertAlmostEqual(
            val("x=hours(time(calendarDuration(0,0,0,2,30,0)));")
            [0, 0], 2.5)
        with self.assertRaises(mr.EvalError):
            env("x=isregular([1 2 3]);")
        with self.assertRaises(mr.EvalError):
            env("x=time(days(1));")

    def test_existing_family_spot(self):
        self.assertEqual(
            val("x=posixtime(datetime(1970,1,2));")[0, 0], 86400)
        self.assertEqual(
            val("x=juliandate(datetime(2000,1,1,12,0,0));")[0, 0],
            2451545)
        self.assertEqual(
            val("x=week(datetime(2023,12,31));")[0, 0], 53)
        self.assertEqual(
            val("x=eomday(2024,2);")[0, 0], 29)
        e = env("x=between(datetime(2023,1,31),"
                "datetime(2023,3,15));")
        self.assertEqual(e["x"].data[0][0], (1, 15, 0.0))


class TestDatetimeDefects354(unittest.TestCase):
    def test_d1_datenum_datevec_vector_rollover(self):
        # documented: component arrays, m-by-3/6 matrix, rollover
        np.testing.assert_array_equal(
            val("x=datenum([2023 2024],[1 2],[31 29]);").ravel(),
            [738917, 739311])
        self.assertEqual(
            val("x=datenum(2023,13,1);")[0, 0],
            val("x=datenum(2024,1,1);")[0, 0])
        self.assertEqual(
            val("x=datevec([738917;739282]);").shape, (2, 6))

    def test_d2_datetime_convertfrom_timezone(self):
        self.assertEqual(
            val("x=datetime(0,'ConvertFrom','posixtime');")[0, 0],
            719529)
        self.assertTrue(
            val("x=isdst(datetime(2023,7,1,"
                "'TimeZone','America/New_York'));")[0, 0])

    def test_d3_datestr_codes(self):
        self.assertEqual(
            env("x=datestr(datenum(2023,1,31),23);")["x"],
            "01/31/2023")
        self.assertEqual(
            env("x=datestr(datenum(2023,1,31,12,30,15),14);")["x"],
            "12:30:15 PM")

    def test_d4_component_names_second_weekday(self):
        self.assertEqual(
            env("x=month(datetime(2023,1,31),'name');")["x"]
            .data[0][0], "January")
        self.assertEqual(
            val("x=second(datetime(2023,1,1,0,0,1.5));")[0, 0], 1.5)
        self.assertEqual(
            val("x=weekday(datenum(2023,1,1));")[0, 0], 1)

    def test_d5_eomdate_signature(self):
        # documented contract, not the catalogue's Excel form:
        # eomdate(Date) and eomdate(Year,Month[,outputType])
        self.assertEqual(
            val("x=eomdate(datenum(2023,1,15));")[0, 0],
            val("x=datenum(2023,1,31);")[0, 0])
        self.assertEqual(val("x=eomdate(2001,2);")[0, 0], 730910)
        with self.assertRaises(mr.EvalError):
            # Month must be 1..12; there is no Months offset
            env("x=eomdate(datenum(2023,1,15),0);")

    def test_d6_duration_format_split(self):
        self.assertEqual(
            val("x=seconds(duration(1,30,0,'Format','hh:mm:ss'));")
            [0, 0], 5400)
        e = env("[a,b,c]=split(calendarDuration(1,2,3,4,5,6),"
                "{'years','months','days'});")
        self.assertEqual(np.asarray(e["c"]).ravel()[0], 3)
        # split(duration,...) is undocumented; hms is the form
        with self.assertRaises(mr.EvalError):
            env("[a,b,c]=split(duration(1,2,3),"
                "{'hours','minutes','seconds'});")

    def test_d7_dateshift_dayofweek(self):
        self.assertEqual(
            val("x=dateshift(datetime(2023,1,15),'dayofweek',2,"
                "'next');")[0, 0],
            val("x=datenum(2023,1,16);")[0, 0])

    def test_d8_juliandate_modified(self):
        self.assertEqual(
            val("x=juliandate(datetime(2023,1,31),"
                "'modifiedjuliandate');")[0, 0], 59975)


if __name__ == "__main__":
    unittest.main()
