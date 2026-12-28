#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 353 guard: finance Basis contract D1-D4 of
fuzz350-fa.md, verified against the MathWorks documented
contract (yearfrac/bndprice/bndyield/discrate pages and the
Basis page) and independent closed forms recomputed here.

Kept conventions pinned explicitly: Basis 7-13 is a named
error (as in accrfrac); bndprice Period 0 and the
IssueDate/FirstCouponDate/LastCouponDate/StartDate options
are named errors; discrate/prdisc/cfprice/cfyield keep the
ext_cf109 day-count conventions for Basis 0-5 and gain
Basis 6 (30E/360, as in fvdisc).  yearfrac Basis 0 is the
documented MathWorks formula (actual days / days in the
year after StartDate), not the ISDA split of the fuzz350
reference.
"""
import calendar
import datetime
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


def dn(d):
    return d.toordinal() + 366


def days360_us(d1, d2):
    a, b = d1.day, d2.day
    if a == 31:
        a = 30
    if b == 31 and a >= 30:
        b = 30
    return (d2.year - d1.year) * 360 \
        + (d2.month - d1.month) * 30 + b - a


def days360_eu(d1, d2):
    a, b = min(d1.day, 30), min(d2.day, 30)
    return (d2.year - d1.year) * 360 \
        + (d2.month - d1.month) * 30 + b - a


class TestYearfrac353(unittest.TestCase):
    def test_d1_basis_mapping(self):
        # catalogue witness: 181 actual days in 2023
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31),0);")[0, 0], 181 / 365,
            places=12)
        for basis in (1, 4, 5, 6):
            self.assertAlmostEqual(
                val(f"x=yearfrac(datenum(2023,1,31),"
                    f"datenum(2023,7,31),{basis});")[0, 0], 0.5,
                places=12)
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31),2);")[0, 0], 181 / 360,
            places=12)
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31),3);")[0, 0], 181 / 365,
            places=12)
        # default Basis is 0 actual/actual
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,31),"
                "datenum(2023,7,31));")[0, 0], 181 / 365,
            places=12)

    def test_basis0_documented_formula(self):
        # documented examples: denominator is the year after
        # StartDate, even when the period itself is non-leap
        self.assertAlmostEqual(
            val("x=yearfrac('14-Mar-2003','14-Sep-2003',0);"
                )[0, 0], 184 / 366, places=12)
        self.assertAlmostEqual(
            val("x=yearfrac('14-Mar-2001','14-Sep-2001',0);"
                )[0, 0], 184 / 365, places=12)
        self.assertAlmostEqual(
            val("x=yearfrac('31-Jul-2015','30-Sep-2015',0);"
                )[0, 0], 61 / 366, places=12)
        # multi-year: numerator all days, same denominator
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2006,11,30),"
                "datenum(2008,11,30),0);")[0, 0], 731 / 365,
            places=12)
        # negative when EndDate is earlier
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,7,31),"
                "datenum(2023,1,31),0);")[0, 0],
            -181 / 366, places=12)

    def test_basis_30_360_rules(self):
        # SIA February rule: start last day of Feb -> 30th
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,2,28),"
                "datenum(2023,8,31),1);")[0, 0],
            (6 * 30 + 0) / 360, places=12)
        # both last day of February: second -> 30th
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,2,28),"
                "datenum(2024,2,29),1);")[0, 0], 1.0, places=12)
        # ISDA keeps end 31st when start is before the 30th;
        # European caps both at 30
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,15),"
                "datenum(2023,7,31),5);")[0, 0],
            (180 + 16) / 360, places=12)
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,1,15),"
                "datenum(2023,7,31),6);")[0, 0],
            (180 + 15) / 360, places=12)
        # negative 30/360 negates the swapped span
        self.assertAlmostEqual(
            val("x=yearfrac(datenum(2023,7,31),"
                "datenum(2023,1,31),1);")[0, 0], -0.5, places=12)

    def test_vector_and_matrix_dates(self):
        got = val("x=yearfrac([datenum(2023,1,31);"
                  "datenum(2024,1,1)],"
                  "[datenum(2023,7,31);datenum(2024,7,1)],[0;1]);")
        np.testing.assert_allclose(
            got.ravel(), [181 / 365, 0.5], rtol=1e-12)
        # scalar broadcast over a matrix of bases
        got = val("x=yearfrac(datenum(2023,1,31),"
                  "datenum(2023,7,31),[0 1;2 6]);")
        np.testing.assert_allclose(
            got, [[181 / 365, 0.5], [181 / 360, 0.5]],
            rtol=1e-12)
        # datetime vector
        got = val("x=yearfrac(datetime(2023,1,31),"
                  "[datetime(2023,7,31) datetime(2024,1,31)],3);")
        np.testing.assert_allclose(
            got.ravel(), [181 / 365, 365 / 365], rtol=1e-12)

    def test_yearfrac_errors(self):
        for src in (
                "x=yearfrac(datenum(2023,1,1),"
                "datenum(2024,1,1),99);",
                "x=yearfrac(datenum(2023,1,1),"
                "datenum(2024,1,1),1.5);",
                "x=yearfrac([datenum(2023,1,1);"
                "datenum(2023,2,1)],[datenum(2024,1,1);"
                "datenum(2024,2,1);datenum(2024,3,1)],0);",
                "x=yearfrac('not-a-date',datenum(2024,1,1),0);",
        ):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestBndprice353(unittest.TestCase):
    SETTLE = "datenum(1997,1,20)"
    MATURITY = "datenum(2002,6,15)"

    def dirty0(self, yld):
        # documented example recomputed: prev coupon
        # 15-Dec-1996, next 15-Jun-1997, accrued fraction
        # 36/182 actual/actual, 11 future coupons of 2.5
        w = 1 - 36 / 182
        return sum(2.5 / (1 + yld / 2) ** (k + w)
                   for k in range(11)) \
            + 100 / (1 + yld / 2) ** (10 + w)

    def test_d2_documented_example(self):
        e = env(f"[a,b]=bndprice(0.04,0.05,{self.SETTLE},"
                f"{self.MATURITY},2,0);")
        self.assertAlmostEqual(float(np.asarray(e["a"])[0, 0]),
                               104.8106, places=4)
        self.assertAlmostEqual(float(np.asarray(e["b"])[0, 0]),
                               0.4945, places=4)
        self.assertAlmostEqual(float(np.asarray(e["b"])[0, 0]),
                               2.5 * 36 / 182, places=12)
        self.assertAlmostEqual(
            float(np.asarray(e["a"])[0, 0]),
            self.dirty0(0.04) - 2.5 * 36 / 182, places=10)

    def test_d2_accrued_basis_discount_actual(self):
        prev = datetime.date(1996, 12, 15)
        settle = datetime.date(1997, 1, 20)
        fracs = {
            1: days360_us(prev, settle) / 180,
            4: days360_us(prev, settle) / 180,
            5: days360_eu(prev, settle) / 180,
            6: days360_eu(prev, settle) / 180,
            2: 36 * 2 / 360,
            3: 36 * 2 / 365,
        }
        for basis, frac in fracs.items():
            e = env(f"[a,b]=bndprice(0.04,0.05,{self.SETTLE},"
                    f"{self.MATURITY},2,{basis});")
            # accrued follows Basis; dirty price (discounting)
            # is the actual/actual one for every SIA basis
            self.assertAlmostEqual(
                float(np.asarray(e["b"])[0, 0]), 2.5 * frac,
                places=12, msg=f"basis {basis}")
            self.assertAlmostEqual(
                float(np.asarray(e["a"])[0, 0])
                + float(np.asarray(e["b"])[0, 0]),
                self.dirty0(0.04), places=10,
                msg=f"basis {basis}")

    def test_d3_vector_yield_and_namevalue(self):
        e = env(f"[a,b]=bndprice([0.04;0.05;0.06],0.05,"
                f"{self.SETTLE},{self.MATURITY},2,0);")
        np.testing.assert_allclose(
            np.asarray(e["a"], dtype=float).ravel(),
            [104.8106, 99.9951, 95.4384], atol=5e-5)
        np.testing.assert_allclose(
            np.asarray(e["b"], dtype=float).ravel(),
            [0.4945] * 3, atol=5e-5)
        self.assertAlmostEqual(
            val(f"x=bndprice(0.04,0.05,{self.SETTLE},"
                f"{self.MATURITY},'Period',2,'Basis',0);")[0, 0],
            104.8106, places=4)
        # text dates, row-vector yield still column output
        got = val("[a,b]=bndprice([0.04 0.06],0.05,"
                  "'20-Jan-1997','15-Jun-2002',2,0);", var="a")
        self.assertEqual(got.shape, (2, 1))
        np.testing.assert_allclose(
            got.ravel(), [104.8106, 95.4384], atol=5e-5)
        # vector coupon/settle/basis broadcast per bond
        e = env("[a,b]=bndprice(0.04,[0.05;0.05],"
                "[datenum(1997,1,20);datenum(1997,6,15)],"
                "datenum(2002,6,15),2,[0;1]);")
        self.assertAlmostEqual(float(np.asarray(e["a"])[0, 0]),
                               104.8106, places=4)
        self.assertAlmostEqual(float(np.asarray(e["b"])[1, 0]),
                               0.0, places=12)

    def test_bndyield_vector_namevalue_roundtrip(self):
        got = val(f"x=bndyield([95;100;105],0.05,{self.SETTLE},"
                  f"{self.MATURITY},2,0);")
        self.assertEqual(got.shape, (3, 1))
        for price, y in zip((95, 100, 105), got.ravel()):
            back = val(f"x=bndprice({y!r},0.05,{self.SETTLE},"
                       f"{self.MATURITY},'Period',2,'Basis',0);")
            self.assertAlmostEqual(back[0, 0], price, places=8)
        # documented prices invert to the documented yields
        got = val(f"x=bndyield([104.8106;99.9951;95.4384],0.05,"
                  f"{self.SETTLE},{self.MATURITY},"
                  "'Period',2,'Basis',0);")
        np.testing.assert_allclose(got.ravel(),
                                   [0.04, 0.05, 0.06], atol=1e-5)
        # every Basis round-trips
        for basis in range(7):
            p = val(f"x=bndprice(0.043,0.05,{self.SETTLE},"
                    f"{self.MATURITY},2,{basis});")[0, 0]
            y = val(f"x=bndyield({p!r},0.05,{self.SETTLE},"
                    f"{self.MATURITY},2,{basis});")[0, 0]
            self.assertAlmostEqual(y, 0.043, places=9,
                                   msg=f"basis {basis}")

    def test_coupon_date_and_periods(self):
        # settle on a coupon date: accrued 0, par-style price
        e = env("[a,b]=bndprice(0.04,0.05,'15-Jun-1997',"
                "'15-Jun-2002',2,0);")
        self.assertAlmostEqual(float(np.asarray(e["a"])[0, 0]),
                               104.4913, places=4)
        self.assertEqual(float(np.asarray(e["b"])[0, 0]), 0.0)
        # quarterly: 20 coupons of 1.25, w from actual days
        settle = datetime.date(1997, 1, 20)
        prev = datetime.date(1996, 12, 15)
        nxt = datetime.date(1997, 3, 15)
        w = 1 - (settle - prev).days / (nxt - prev).days
        dirty = sum(1.25 / 1.02 ** ((k + w) / 2)
                    for k in range(22)) \
            + 100 / 1.02 ** ((21 + w) / 2)
        e = env(f"[a,b]=bndprice(0.04,0.05,{self.SETTLE},"
                f"{self.MATURITY},4,0);")
        self.assertAlmostEqual(
            float(np.asarray(e["a"])[0, 0])
            + float(np.asarray(e["b"])[0, 0]), dirty, places=9)
        # Face scales price and accrued
        e = env(f"[a,b]=bndprice(0.04,0.05,{self.SETTLE},"
                f"{self.MATURITY},'Face',1000);")
        self.assertAlmostEqual(float(np.asarray(e["a"])[0, 0]),
                               1048.106, places=3)
        self.assertAlmostEqual(float(np.asarray(e["b"])[0, 0]),
                               4.945, places=3)

    def test_discount_basis_and_frequency(self):
        # DiscountBasis 1 discounts on the 30/360 fraction
        prev = datetime.date(1996, 12, 15)
        settle = datetime.date(1997, 1, 20)
        w = 1 - days360_us(prev, settle) / 180
        dirty = sum(2.5 / 1.02 ** (k + w) for k in range(11)) \
            + 100 / 1.02 ** (10 + w)
        e = env(f"[a,b]=bndprice(0.04,0.05,{self.SETTLE},"
                f"{self.MATURITY},2,0,'DiscountBasis',1);")
        self.assertAlmostEqual(
            float(np.asarray(e["a"])[0, 0])
            + float(np.asarray(e["b"])[0, 0]), dirty, places=10)
        # annual compounding: exponent halves
        w0 = 1 - 36 / 182
        dirty = sum(2.5 / 1.04 ** ((k + w0) / 2)
                    for k in range(11)) \
            + 100 / 1.04 ** ((10 + w0) / 2)
        e = env(f"[a,b]=bndprice(0.04,0.05,{self.SETTLE},"
                f"{self.MATURITY},2,0,"
                "'CompoundingFrequency',1);")
        self.assertAlmostEqual(
            float(np.asarray(e["a"])[0, 0])
            + float(np.asarray(e["b"])[0, 0]), dirty, places=10)

    def test_bond_errors(self):
        for src in (
                # settle not before maturity
                "x=bndprice(0.04,0.05,datenum(2024,1,1),"
                "datenum(2023,1,1),2,0);",
                "x=bndprice(0.04,0.05,datenum(2023,1,1),"
                "datenum(2024,1,1),5,0);",
                "x=bndprice(0.04,0.05,datenum(2023,1,1),"
                "datenum(2024,1,1),'Bogus',1);",
                "x=bndprice([0.04;0.05],[0.05;0.05;0.05],"
                "datenum(2023,1,1),datenum(2024,1,1),2,0);",
                "x=bndyield(-50,0.05,datenum(2023,1,1),"
                "datenum(2024,1,1),2,0);",
        ):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestBasis6Discount353(unittest.TestCase):
    def test_d4_discrate_prdisc(self):
        self.assertAlmostEqual(
            val("x=discrate(datenum(2023,1,1),"
                "datenum(2023,7,1),100,98,6);")[0, 0], 0.04,
            places=12)
        self.assertAlmostEqual(
            val("x=prdisc(datenum(2023,1,1),"
                "datenum(2023,7,1),100,0.04,6);")[0, 0], 98.0,
            places=12)
        # 30E caps the 31st: Jan31..Jul31 is exactly half
        self.assertAlmostEqual(
            val("x=discrate(datenum(2023,1,31),"
                "datenum(2023,7,31),100,98,6);")[0, 0], 0.04,
            places=12)
        # vector broadcast, inverse pair
        got = val("x=prdisc(datenum(2023,1,1),"
                  "datenum(2023,7,1),[100;200],0.04,6);")
        np.testing.assert_allclose(got.ravel(), [98, 196],
                                   rtol=1e-12)
        # other bases unchanged (documented discrate example)
        self.assertAlmostEqual(
            val("x=discrate(datetime(2000,1,12),"
                "datetime(2000,6,25),100,97.74,0);")[0, 0],
            0.0226 / (165 / 366), places=12)

    def test_d4_cfprice_cfyield(self):
        # Jan31..Jul31 30E fraction 0.5, semiannual compounding
        want = 105 / 1.025
        self.assertAlmostEqual(
            val("x=cfprice([105],datenum(2023,7,31),0.05,"
                "datenum(2023,1,31),'Basis',6);")[0, 0], want,
            places=10)
        self.assertAlmostEqual(
            val(f"x=cfyield([105],datenum(2023,7,31),{want!r},"
                "datenum(2023,1,31),'Basis',6);")[0, 0], 0.05,
            places=9)
        # multi-flow closed form, NaN padding
        settle = datetime.date(2023, 1, 31)
        flows = [(5, datetime.date(2023, 7, 31)),
                 (105, datetime.date(2024, 1, 31))]
        want = sum(cf / 1.025 ** (2 * days360_eu(settle, d)
                                  / 360) for cf, d in flows)
        got = val("x=cfprice([5 nan 105],"
                  "[datenum(2023,7,31) nan datenum(2024,1,31)],"
                  "0.05,datenum(2023,1,31),'Basis',6);")
        self.assertAlmostEqual(got[0, 0], want, places=10)
        # Basis 9 supported since step 445 (was named error)
        got9 = val("x=cfprice([105],datenum(2023,7,31),0.05,"
                   "datenum(2023,1,31),'Basis',9);")
        self.assertTrue(0 < got9[0, 0] < 105)
        with self.assertRaises(mr.EvalError):
            env("x=discrate(datenum(2023,7,1),"
                "datenum(2023,1,1),100,98,6);")


if __name__ == "__main__":
    unittest.main()
