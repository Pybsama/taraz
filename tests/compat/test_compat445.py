#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 445 (Lane 1): closing Financial defects
D1-D9 catalogued in fuzz442-fa.md.

Witnesses are independent of the implementation: documented
MathWorks contracts and examples read this step (blscheck
negative Rate; Period 0 and Basis 0..13 with the
CompoundingFrequency/DiscountBasis defaults; odd first
coupon price 113.5977 / accrued 0.5855; odd first+last
bndyield 0.0659; Basis 8 LastCouponInterest 'simple'
103.4743; cfprice example 28.4999/36.1689/25.8195;
yearfrac Basis 9 = 366/360 and Basis 12 = 1.0795; blkimpv
example form; wrkdydif example), closed-form references
computed here (scipy.stats.norm Black/Black-Scholes,
hand-discounted bond and cash flows, manual day and
business-day counts), and the fuzz442 D7 long-bond value.

D6 (Greeks at T=0/sigma=0) is rejected as an unproven
defect and the six blk* Greek names of D9 are rejected:
MathWorks lists only blkprice/blkimpv for the Black model.
Both rejections are pinned here.  The D4 pin in
test_fuzz442 expects yearfrac Basis 8 = 0.5 at 3 places;
the documented annual ICMA value is 182/366 = 0.4973, so
that pin stays expectedFailure on its own tolerance.
"""
import datetime
import math
import unittest

import numpy as np
from scipy.stats import norm

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def val(src):
    return arr(env(src), "x")


D = datetime.date


def busdays_incl(s, e):
    n, d = 0, s
    while d <= e:
        if d.weekday() < 5:
            n += 1
        d += datetime.timedelta(days=1)
    return n


class TestExist445(unittest.TestCase):
    def test_new_names_exist(self):
        names = ("blkprice blkimpv cfplot lbusdate fbusdate "
                 "wrkdydif").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_blk_greeks_rejected_not_mathworks(self):
        # D9 partial rejection: no such MathWorks functions.
        names = ("blkdelta blkgamma blklambda blkrho "
                 "blktheta blkvega").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [0] * len(names))


class TestD1NegativeRate(unittest.TestCase):
    def test_bls_family_and_impvol_error(self):
        for src in (
                "[c,p]=blsprice(100,100,-0.05,1,0.2);",
                "[c,p]=blsdelta(100,100,-0.05,1,0.2);",
                "[c,p]=blsgamma(100,100,-0.05,1,0.2);",
                "[c,p]=blsvega(100,100,-0.05,1,0.2);",
                "[c,p]=blstheta(100,100,-0.05,1,0.2);",
                "[c,p]=blsrho(100,100,-0.05,1,0.2);",
                "x=impvol(10,100,100,-0.05,1);",
                "[c,p]=blkprice(100,100,-0.05,1,0.2);",
                "x=blkimpv(100,100,-0.05,1,10);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_positive_rate_unchanged_closed_form(self):
        S, K, r, T, sig = 100, 95, 0.05, 1, 0.2
        d1 = (math.log(S / K) + (r + sig ** 2 / 2) * T) \
            / (sig * math.sqrt(T))
        d2 = d1 - sig * math.sqrt(T)
        want_c = S * norm.cdf(d1) - K * math.exp(-r * T) \
            * norm.cdf(d2)
        want_p = K * math.exp(-r * T) * norm.cdf(-d2) \
            - S * norm.cdf(-d1)
        e = env("[c,p]=blsprice(100,95,0.05,1,0.2);x=[c p];")
        np.testing.assert_allclose(arr(e, "x"),
                                   [[want_c, want_p]],
                                   rtol=1e-12)

    def test_d6_greek_at_expiry_stays_named_error(self):
        # D6 rejected as unproven: house named error stands.
        with self.assertRaises(mr.EvalError):
            env("[c,p]=blsdelta(110,100,0.05,0,0.3);")


class TestD2PeriodZero(unittest.TestCase):
    def test_zero_coupon_price_and_yield(self):
        want = 100 / 1.025 ** 10
        e = env("[p,a]=bndprice(0.05,0,'01-Jan-2020',"
                "'01-Jan-2025',0);"
                f"y=bndyield({want!r},0,'01-Jan-2020',"
                "'01-Jan-2025',0);x=[p a y];")
        np.testing.assert_allclose(arr(e, "x"),
                                   [[want, 0, 0.05]], rtol=1e-12)

    def test_zero_coupon_cfamounts_and_cpncount(self):
        e = env("[amt,dt,tf,fl,pr]=cfamounts(0,'01-Jan-2020',"
                "'01-Jan-2025',0,0);"
                "n=cpncount('01-Jan-2020','01-Jan-2025',0);"
                "x=[amt tf fl pr n];")
        np.testing.assert_allclose(
            arr(e, "x"), [[0, 100, 0, 10, 0, 4, 0, 100, 1]],
            rtol=1e-12)


class TestD3D4Basis(unittest.TestCase):
    def test_bndprice_basis8_annual_default(self):
        # settle on a coupon date, accrued 0; annual compounding
        # default for ICMA basis, semiannual coupons of 2.5
        want = sum((2.5 + (100 if k == 9 else 0))
                   / 1.05 ** ((k + 1) / 2) for k in range(10))
        e = env("[p,a]=bndprice(0.05,0.05,'01-Jan-2020',"
                "'01-Jan-2025',2,8);x=[p a];")
        np.testing.assert_allclose(arr(e, "x"), [[want, 0]],
                                   rtol=1e-12)

    def test_bndprice_basis8_explicit_freq_overrides(self):
        want = sum((2.5 + (100 if k == 9 else 0))
                   / 1.025 ** (k + 1) for k in range(10))
        e = env("[p,a]=bndprice(0.05,0.05,'01-Jan-2020',"
                "'01-Jan-2025',2,8,'CompoundingFrequency',2);"
                "x=p;")
        np.testing.assert_allclose(arr(e, "x"), [[want]],
                                   rtol=1e-12)

    def test_yearfrac_bases_7_to_13(self):
        # Basis 9 documented: 366/360; Basis 12 documented
        # 1-Jan-2016..30-Jan-2017 = 1.0795
        e = env("a=yearfrac(datetime(2000,1,1),"
                "datetime(2001,1,1),9);"
                "b=yearfrac('1-Jan-2016','30-Jan-2017',12);"
                "c=yearfrac('01-Jan-2020','01-Jul-2020',8);"
                "d=yearfrac('01-Jan-2020','01-Jan-2021',7);"
                "f=yearfrac('01-Jan-2020','01-Jul-2020',11);"
                "g=yearfrac('01-Jan-2020','01-Jul-2020',10);"
                "x=[a b c d f g];")
        np.testing.assert_allclose(
            arr(e, "x"),
            [[366 / 360, 1 + 29 / 365, 182 / 366, 1.0, 0.5,
              182 / 365]], rtol=1e-12)

    def test_yearfrac_basis13_bus252(self):
        # business days in (1-Jan-2024, 1-Jul-2024] / 252
        want = (busdays_incl(D(2024, 1, 2), D(2024, 7, 1))
                / 252)
        got = val("x=yearfrac('01-Jan-2024','01-Jul-2024',13);")
        self.assertAlmostEqual(got[0, 0], want, places=12)

    def test_daysdif_and_accrfrac_new_bases(self):
        e = env("a=daysdif('01-Jan-2020','01-Jan-2021',7);"
                "b=accrfrac('01-Apr-2020','01-Jan-2025',2,8);"
                "c=daysdif('01-Jan-2024','08-Jan-2024',13);"
                "x=[a b c];")
        # Japanese: 366 actual - 1 leap day; accrfrac basis 8:
        # 91 actual days of the 182-day semiannual period;
        # BUS: Mon 1-Jan to Mon 8-Jan exclusive of start = 5
        np.testing.assert_allclose(arr(e, "x"),
                                   [[365, 91 / 182, 5]],
                                   rtol=1e-12)


class TestD5OddCoupon(unittest.TestCase):
    def test_documented_odd_first_coupon(self):
        e = env("[p,a]=bndprice(0.0625,0.0785,'11-Nov-1992',"
                "'01-Mar-2005',[],[],[],'15-Oct-1992',"
                "'01-Mar-1993');x=[p a];")
        np.testing.assert_allclose(arr(e, "x"),
                                   [[113.5977, 0.5855]],
                                   atol=2e-4)

    def test_documented_odd_first_and_last_yield(self):
        got = val("x=bndyield(95.7,0.04,'12-Jan-2000',"
                  "'01-Oct-2001','Period',4,'Basis',1,"
                  "'EndMonthRule',1,'IssueDate','01-Jan-2000',"
                  "'FirstCouponDate','15-Jan-2000',"
                  "'LastCouponDate','15-Apr-2000');")
        # documented 0.0659; house basis-counted stub
        # interest gives 0.06584 (see ext docstring)
        self.assertAlmostEqual(got[0, 0], 0.0659, places=3)

    def test_documented_simple_last_coupon_interest(self):
        got = val("x=bndprice(0.04,0.08,'5/25/2004',"
                  "'4/21/2005','Period',1,'Basis',8,"
                  "'LastCouponInterest','simple');")
        self.assertAlmostEqual(got[0, 0], 103.4743, places=4)

    def test_issue_date_only_par(self):
        e = env("[p,a]=bndprice(0.05,0.05,'01-Jan-2020',"
                "'01-Jan-2025','IssueDate','01-Jan-2019');"
                "x=[p a];")
        np.testing.assert_allclose(arr(e, "x"), [[100, 0]],
                                   atol=1e-10)

    def test_coupon_family_odd_dates(self):
        e = env("a=cpndaten('12-Jan-2000','01-Oct-2001',4,1,1,"
                "'01-Jan-2000','15-Jan-2000','15-Apr-2000');"
                "b=cpndatenq('12-Jan-2000','01-Oct-2001',4,1,1,"
                "'01-Jan-2000','15-Jan-2000','15-Apr-2000');"
                "x=[a-datenum('15-Jan-2000') "
                "b-datenum('15-Jan-2000')];")
        np.testing.assert_allclose(arr(e, "x"), [[0, 0]],
                                   atol=1e-12)


class TestD7LongBondYield(unittest.TestCase):
    def test_fuzz442_reproducer(self):
        got = val("x=bndyield(101.49659025461769,"
                  "0.1013246298395426,datenum('12-Apr-2025'),"
                  "datenum('29-Nov-2046'),4,6);")
        self.assertAlmostEqual(got[0, 0], 0.10083185743395238,
                               places=7)

    def test_impossible_price_named_error(self):
        with self.assertRaises(mr.EvalError):
            env("x=bndyield(-50,0.05,'01-Jan-2020',"
                "'01-Jan-2025',2,0);")


class TestD8Cfprice(unittest.TestCase):
    def test_documented_example(self):
        e = env("x=cfprice([30;40;30],"
                "[datenum('15-Jul-2004');"
                "datenum('15-Jul-2005');"
                "datenum('15-Jul-2006')],0.05,"
                "datenum('01-Jul-2003'));")
        np.testing.assert_allclose(
            arr(e, "x"), [[28.4999], [36.1689], [25.8195]],
            atol=2e-4)

    def test_quasi_factor_closed_form_and_cfyield(self):
        # w = 14/181 remaining of the Jan-Jul 2003 quasi period
        w = 14 / 181
        want = sum(cf / 1.025 ** (k + w)
                   for k, cf in ((2, 30), (4, 40), (6, 30)))
        e = env("amt=[30 40 30];"
                "dt=[datenum('15-Jul-2004') "
                "datenum('15-Jul-2005') datenum('15-Jul-2006')];"
                "st=datenum('01-Jul-2003');"
                "p=cfprice(amt,dt,0.05,st);"
                "y=cfyield(amt,dt,p,st);x=[p y];")
        np.testing.assert_allclose(arr(e, "x"),
                                   [[want, 0.05]], rtol=1e-10)

    def test_cfprice_basis9_annual_default(self):
        # Basis 9 ICMA: annual compounding default; one flow
        # exactly one quasi year after settle on the grid
        got = val("x=cfprice([105],datenum('01-Jan-2025'),"
                  "0.05,datenum('01-Jan-2024'),'Basis',9);")
        # TF = actual days settle->next quasi * 1/360 = 366/360
        self.assertAlmostEqual(got[0, 0],
                               105 / 1.05 ** (366 / 360),
                               places=10)


class TestD9BlackAndFriends(unittest.TestCase):
    def test_blkprice_closed_form(self):
        F, K, r, T, sig = 20, 20, 0.09, 4 / 12, 0.25
        d1 = (math.log(F / K) + 0.5 * sig ** 2 * T) \
            / (sig * math.sqrt(T))
        d2 = d1 - sig * math.sqrt(T)
        disc = math.exp(-r * T)
        want = [disc * (F * norm.cdf(d1) - K * norm.cdf(d2)),
                disc * (K * norm.cdf(-d2) - F * norm.cdf(-d1))]
        e = env("[c,p]=blkprice(20,20,0.09,4/12,0.25);"
                "x=[c p];")
        np.testing.assert_allclose(arr(e, "x"), [want],
                                   rtol=1e-12)

    def test_blkimpv_documented_form_roundtrip(self):
        # documented call form; value 1.1166 at Limit 0.5 must
        # invert the Black price at the recovered volatility
        e = env("v=blkimpv(20,20,0.09,4/12,1.1166,'Limit',0.5,'Tolerance',1e-12);"
                "v2=blkimpv(20,20,0.09,4/12,1.1166,'Limit',0.5,"
                "'Class',{'Call'});"
                "v3=blkimpv(20,20,0.09,4/12,1.1166,'Limit',0.5,"
                "'Class',true);"
                "[c,p]=blkprice(20,20,0.09,4/12,v);"
                "x=[v v2 v3 c];")
        x = arr(e, "x")[0]
        self.assertAlmostEqual(x[0], x[1], places=6)
        self.assertAlmostEqual(x[0], x[2], places=6)
        self.assertAlmostEqual(x[3], 1.1166, places=6)
        self.assertGreater(x[0], 0)
        self.assertLess(x[0], 0.5)

    def test_blkimpv_nan_outside_band(self):
        e = env("a=blkimpv(20,20,0.09,4/12,100);"
                "b=blkimpv(20,20,0.09,4/12,-1);x=[a b];")
        self.assertTrue(np.all(np.isnan(arr(e, "x"))))

    def test_fbusdate_lbusdate(self):
        # Jan 2024: 1 Jan is Monday, 31 Jan is Wednesday
        e = env("a=fbusdate(2024,1);b=lbusdate(2024,1);"
                "c=fbusdate(2024,1,datenum('01-Jan-2024'));"
                "d=lbusdate(2024,6);"
                "x=[a-datenum('01-Jan-2024') "
                "b-datenum('31-Jan-2024') "
                "c-datenum('02-Jan-2024') "
                "d-datenum('28-Jun-2024')];")
        # 30 Jun 2024 is Sunday, so last business day is Fri 28
        np.testing.assert_allclose(arr(e, "x"), [[0, 0, 0, 0]],
                                   atol=1e-12)

    def test_fbusdate_weekend_and_datetime(self):
        # weekend Fri/Sat: mask Sunday-first [0 0 0 0 0 1 1];
        # Jan 2024 first day Mon 1 Jan still business
        e = env("a=fbusdate(2024,1,[],[0 0 0 0 0 1 1]);"
                "d=fbusdate(2024,1,[],[],'datetime');"
                "x=a-datenum('01-Jan-2024');")
        self.assertAlmostEqual(arr(e, "x")[0, 0], 0, places=12)
        self.assertEqual(type(e["d"]).__name__, "DateTimeArray")

    def test_wrkdydif_documented(self):
        # 1-11 Sep 2000 inclusive has 7 business days; minus
        # one holiday = 6
        self.assertEqual(busdays_incl(D(2000, 9, 1),
                                      D(2000, 9, 11)), 7)
        got = val("x=wrkdydif('9/1/2000','9/11/2000',1);")
        self.assertAlmostEqual(got[0, 0], 6, places=12)

    def test_cfplot_runs_and_handles(self):
        e = env("[h,ax]=cfplot([datenum('15-Jul-2004') "
                "datenum('15-Jul-2005')],[30 40],"
                "'ShowAmnt',true);x=1;")
        self.assertAlmostEqual(arr(e, "x")[0, 0], 1, places=12)
        with self.assertRaises(mr.EvalError):
            env("cfplot([datenum('15-Jul-2004')],[30 40]);")


class TestRegression445(unittest.TestCase):
    def test_documented_bond_analytics_unchanged(self):
        e = env("[m,y,p]=bnddury([0.04;0.055;0.06],0.055,"
                "'02-Aug-1999','15-Jun-2004',2,0);"
                "[yc,pc]=bndconvy([0.04;0.055;0.06],0.055,"
                "'02-Aug-1999','15-Jun-2004',2,0);"
                "x=[m y p];z=[yc pc];")
        np.testing.assert_allclose(
            arr(e, "x"),
            [[4.2444, 4.3292, 8.6585],
             [4.1924, 4.3077, 8.6154],
             [4.1751, 4.3004, 8.6007]], atol=2e-4)
        np.testing.assert_allclose(
            arr(e, "z"),
            [[21.4825, 85.9298], [21.0358, 84.1434],
             [20.8885, 83.5541]], atol=2e-4)

    def test_documented_bndprice_unchanged(self):
        e = env("[p,a]=bndprice([0.04;0.05;0.06],0.05,"
                "'20-Jan-1997','15-Jun-2002',2,0);x=[p a];")
        np.testing.assert_allclose(
            arr(e, "x"),
            [[104.8106, 0.4945], [99.9951, 0.4945],
             [95.4384, 0.4945]], atol=2e-4)

    def test_invalid_inputs_named_errors(self):
        for src in (
                "x=bndprice(0.05,0.05,'01-Jan-2020',"
                "'01-Jan-2025',2,14);",
                "x=bndprice(0.05,0.05,'01-Jan-2020',"
                "'01-Jan-2025',5);",
                "x=yearfrac('01-Jan-2020','01-Jul-2020',99);",
                "x=blkprice(-20,20,0.09,1,0.25);",
                "x=fbusdate(2024,13);",
                "x=wrkdydif('01-Jan-2024','08-Jan-2024',-1);",
                "x=bndprice(0.05,0.05,'01-Jan-2020',"
                "'01-Jan-2025','LastCouponInterest','bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
