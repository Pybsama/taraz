#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 350 Lane 2: financial family differential fuzz.

Reference: independent closed forms (annuity factor, capital
recovery, depreciation schedules, SIA day-count/bond formulas,
portfolio variance, Sharpe/drawdown definitions), scipy brentq
roots for annurate/xirr/bndyield, polynomial roots for irr, and
the documented MathWorks Financial Toolbox contract (R2026b
pages for cfamounts/cftimes/accrfrac/yearfrac/maxdrawdown/
sharpe/portvar and the Cash Flows family).

Names in the lane brief that are NOT MathWorks names and are not
invented (precedent fuzz282): fv/pv/pmt/nper/rate (Excel;
equivalents fvfix/pvfix/payper/annuterm/annurate),
deprdb/deprsl/deprsoyd (equivalents depfixdb/depstln/depsoyd),
sortino (File Exchange only).  npv is Taraz's own Excel-style
name, checked against its stated contract.  Missing documented
names implemented in ext_fuzz350.py: accrfrac, daysact, days360,
sharpe, maxdrawdown, portvar, portstd (sqrt companion of
portvar), cfamounts, cftimes, cfdates.

3 seeds, element-counted like fuzz346: a shape error or an
EvalError on a valid call counts every reference element as
mismatched; a structurally invalid call is 1 element and must
raise EvalError (a raw Python leak counts as mismatch).
"""
import calendar
import math
import os
import sys
from datetime import date, timedelta

import numpy as np
from scipy import optimize

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mr  # noqa: E402

SEEDS = [350350, 2718, 42]
results = {}
fails = []


def sec(name, elems, mism, detail=""):
    e, m = results.get(name, (0, 0))
    results[name] = (e + elems, m + mism)
    if mism and detail and len(fails) < 300:
        fails.append(f"{name}: {detail}")


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join(repr(float(v)) for v in r)
                          for r in a) + "]"


def run(src):
    return mr.run_source(src).env


def cmp(name, src, ref, var="x", rtol=1e-8, atol=1e-8):
    ref = np.asarray(ref, dtype=float)
    if ref.ndim == 1:
        ref = ref.reshape(1, -1)
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception as e:  # noqa: BLE001
        sec(name, ref.size, ref.size,
            f"{src[:100]} -> {type(e).__name__}: {e}"[:200])
        return None
    if got.shape != ref.shape:
        sec(name, ref.size, ref.size,
            f"{src[:100]} shape {got.shape} != {ref.shape}")
        return got
    bad = ~np.isclose(got, ref, rtol=rtol, atol=atol, equal_nan=True)
    sec(name, ref.size, int(bad.sum()),
        f"{src[:100]} got={got.ravel()[:5]} ref={ref.ravel()[:5]}"
        if bad.any() else "")
    return got


def expect_err(name, src):
    try:
        run(src)
        sec(name, 1, 1, f"{src[:100]} -> no error")
    except mr.EvalError:
        sec(name, 1, 0)
    except Exception as e:  # noqa: BLE001
        sec(name, 1, 1, f"{src[:100]} raw leak {type(e).__name__}: {e}"[:200])


# ---------------- independent references ----------------
def ann(r, n):
    return float(n) if r == 0 else (1 - (1 + r) ** -n) / r


def pvfix_ref(r, n, pmt, fv, due):
    return pmt * ann(r, n) * (1 + r * due) + fv * (1 + r) ** -n


def fvfix_ref(r, n, pmt, pv, due):
    s = float(n) if r == 0 else ((1 + r) ** n - 1) / r
    return pmt * s * (1 + r * due) + pv * (1 + r) ** n


def payper_ref(r, n, pv, fv, due):
    return (pv - fv * (1 + r) ** -n) / (ann(r, n) * (1 + r * due))


def annuterm_ref(r, pmt, pv, fv, due):
    if r == 0:
        return (fv - pv) / pmt
    a = pmt * (1 + r * due)
    return math.log((fv * r + a) / (pv * r + a)) / math.log(1 + r)


def irr_roots(cf):
    cf = np.asarray(cf, float)
    while len(cf) > 1 and cf[-1] == 0:
        cf = cf[:-1]
    if len(cf) < 2:
        return []
    out = []
    for z in np.roots(cf[::-1]):
        if abs(z.imag) < 1e-8 and z.real > 0:
            out.append(1 / z.real - 1)
    return sorted(out)


def irr_ref(cf):
    rs = irr_roots(cf)
    pos = [r for r in rs if r > 1e-12]
    if pos:
        return min(pos)
    return max(rs) if rs else float("nan")


def dn(d):
    """MATLAB datenum."""
    return d.toordinal() + 366


def add_months(d, months, eom=False):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    last = calendar.monthrange(y, m)[1]
    day = last if eom else min(d.day, last)
    return date(y, m, day)


def coupon_schedule(settle, maturity, period, eom_rule=0):
    """(prev_coupon, [future coupon dates incl maturity])."""
    if period == 0:
        return settle, [maturity]
    step = 12 // period
    eom = bool(eom_rule) and maturity.day == \
        calendar.monthrange(maturity.year, maturity.month)[1] \
        and calendar.monthrange(maturity.year, maturity.month)[1] <= 30
    dates = [maturity]
    while dates[-1] > settle:
        dates.append(add_months(dates[-1], -step, eom))
    prev = dates[-1]
    future = sorted(d for d in dates if d > settle)
    return prev, future


def days360_us(d1, d2):
    a, b = d1.day, d2.day
    if a == 31:
        a = 30
    if b == 31 and a >= 30:
        b = 30
    return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 + b - a


def days360_eu(d1, d2):
    a, b = min(d1.day, 30), min(d2.day, 30)
    return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 + b - a


def yearfrac_ref(d1, d2, basis):
    if d2 < d1:
        return -yearfrac_ref(d2, d1, basis)
    if basis == 0:  # actual/actual ISDA
        total, cur = 0.0, d1
        while cur < d2:
            seg = min(date(cur.year + 1, 1, 1), d2)
            total += (seg - cur).days / \
                (366 if calendar.isleap(cur.year) else 365)
            cur = seg
        return total
    if basis == 1:  # 30/360 SIA (US)
        return days360_us(d1, d2) / 360
    if basis == 2:
        return (d2 - d1).days / 360
    if basis == 3:
        return (d2 - d1).days / 365
    if basis == 4:  # 30/360 PSA/BMA: US rule away from Feb-end
        return days360_us(d1, d2) / 360
    if basis in (5, 6):  # 30/360 ISDA / European: 30E/360
        return days360_eu(d1, d2) / 360
    raise ValueError(basis)


def accrfrac_ref(settle, maturity, period, basis, eom_rule=0):
    if period == 0:
        return 0.0
    prev, future = coupon_schedule(settle, maturity, period, eom_rule)
    nxt = future[0]
    if basis == 0:
        return (settle - prev).days / (nxt - prev).days
    if basis in (1, 4):
        return days360_us(prev, settle) / (360 / period)
    if basis in (5, 6):
        return days360_eu(prev, settle) / (360 / period)
    if basis == 2:
        return (settle - prev).days * period / 360
    if basis == 3:
        return (settle - prev).days * period / 365
    raise ValueError(basis)


def tfactors_ref(settle, maturity, period, eom_rule=0):
    """SIA time factors (semiannual units) of future cash flows."""
    if period == 0:
        future = [maturity]
    else:
        _, future = coupon_schedule(settle, maturity, period, eom_rule)
    # SIA pseudo-coupon schedule anchored at each cash-flow
    # date: TF = semiannual steps to that date minus the
    # accrued fraction of the pseudo period containing settle
    # (documented cfamounts example: 0.2404/0.7403/1.2404).
    out = []
    for d in future:
        semi = [d]
        while semi[-1] > settle:
            semi.append(add_months(semi[-1], -6))
        prev_semi = semi[-1]
        next_semi = add_months(prev_semi, 6)
        frac = (settle - prev_semi).days / (next_semi - prev_semi).days
        out.append((len(semi) - 1) - frac)
    return out


def bond_ref(yld, coupon, settle, maturity, period, basis):
    """Clean price + accrued.  SIA bases discount on the
    actual/actual basis by default (DiscountBasis default 0),
    so w = 1 - accrfrac(basis 0); Basis sets accrued only."""
    prev, future = coupon_schedule(settle, maturity, period)
    frac = accrfrac_ref(settle, maturity, period, basis)
    w = 1 - accrfrac_ref(settle, maturity, period, 0)
    c = 100 * coupon / period
    dirty = sum(c / (1 + yld / period) ** (k + w)
                for k in range(len(future))) \
        + 100 / (1 + yld / period) ** (len(future) - 1 + w)
    accrued = c * frac
    return dirty - accrued, accrued


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---------------- annuity family (fv/pv/pmt/nper/rate equivs)
    for _ in range(30):
        r = float(rng.uniform(0, 0.03))
        n = int(rng.integers(1, 361))
        pmt = float(rng.uniform(10, 5000))
        fv = float(rng.uniform(0, 20000))
        pv = float(rng.uniform(100, 100000))
        due = int(rng.integers(0, 2))
        cmp("pvfix", f"x=pvfix({r},{n},{pmt},{fv},{due});",
            [[pvfix_ref(r, n, pmt, fv, due)]])
        cmp("fvfix", f"x=fvfix({r},{n},{pmt},{pv},{due});",
            [[fvfix_ref(r, n, pmt, pv, due)]])
        cmp("payper", f"x=payper({r},{n},{pv},{fv},{due});",
            [[payper_ref(r, n, pv, fv, due)]])
        pay = payper_ref(r, n, pv, fv, due)
        if r > 1e-4:
            cmp("annurate", f"x=annurate({n},{pay},{pv},{fv},{due});",
                [[r]], rtol=1e-7, atol=1e-10)
        # annuterm: savings convention, fv is target
        target = fvfix_ref(r, n, pmt, pv, due)
        cmp("annuterm",
            f"x=annuterm({r},{pmt},{pv},{target},{due});",
            [[annuterm_ref(r, pmt, pv, target, due)]],
            rtol=1e-7, atol=1e-9)
    cmp("pvfix", "x=pvfix(0,12,100,0,0);", [[1200.0]])
    cmp("annurate", "x=annurate(360,1028.61,100000);",
        [[0.01]], rtol=1e-5, atol=1e-7)

    # amortize rows
    for _ in range(8):
        r = float(rng.uniform(0.001, 0.02))
        n = int(rng.integers(2, 61))
        pv = float(rng.uniform(1000, 50000))
        due = int(rng.integers(0, 2))
        pay = payper_ref(r, n, pv, 0, due)
        bal, prin, intr, bals = pv, [], [], []
        for k in range(n):
            i_k = 0.0 if (due and k == 0) else bal * r
            prin.append(pay - i_k)
            intr.append(i_k)
            bal -= pay - i_k
            bals.append(bal)
        src = f"[a,b,c,d]=amortize({r},{n},{pv},0,{due});"
        cmp("amortize", src, [prin], var="a")
        cmp("amortize", src, [intr], var="b")
        cmp("amortize", src, [bals], var="c", atol=1e-6)
        cmp("amortize", src, [[pay]], var="d")

    # effrr / nomrr
    for _ in range(20):
        nom = float(rng.uniform(0, 0.3))
        m = int(rng.choice([1, 2, 4, 12, 52, 365]))
        eff = (1 + nom / m) ** m - 1
        cmp("effrr", f"x=effrr({nom},{m});", [[eff]])
        cmp("nomrr", f"x=nomrr({eff},{m});", [[nom]])

    # ---------------- irr / mirr / npv / pvvar / fvvar / xirr
    for _ in range(25):
        k = int(rng.integers(3, 13))
        cf = np.concatenate([[-rng.uniform(500, 5000)],
                             rng.uniform(-500, 3000, k - 1)])
        cmp("irr", f"x=irr({fmt(cf)});", [[irr_ref(cf)]],
            rtol=1e-7, atol=1e-9)
        r = float(rng.uniform(0, 0.2))
        t = np.arange(k)
        # Taraz npv contract (fuzz282): first flow at time 0
        cmp("npv", f"x=npv({r},{fmt(cf)});",
            [[float(np.sum(cf / (1 + r) ** t))]])
        cmp("pvvar", f"x=pvvar({fmt(cf)},{r});",
            [[float(np.sum(cf / (1 + r) ** t))]])
        cmp("fvvar", f"x=fvvar({fmt(cf)},{r});",
            [[float(np.sum(cf * (1 + r) ** (k - 1 - t)))]])
        fin, rein = rng.uniform(0, 0.15, 2)
        pos, neg = cf > 0, cf < 0
        fvv = float(np.sum(cf[pos] * (1 + rein) ** (k - 1 - t[pos])))
        pvv = float(np.sum(cf[neg] / (1 + fin) ** t[neg]))
        mirr = max(0.0, (fvv / abs(pvv)) ** (1 / (k - 1)) - 1) \
            if fvv > 0 else 0.0
        cmp("mirr", f"x=mirr({fmt(cf)},{fin},{rein});", [[mirr]])
    cmp("irr", "x=irr([-1000 6000 -10900 5800]);", [[1.0]])
    cmp("irr", "x=irr([100 100]);", [[float("nan")]])
    # irr AllRates + matrix columns
    cf = np.array([-1000.0, 6000, -10900, 5800])
    cmp("irr-allrates", "[a,b]=irr([-1000 6000 -10900 5800]);",
        np.array(irr_roots(cf)).reshape(-1, 1), var="b")
    M = np.column_stack([[-1000, 500, 600], [-2000, 100, 2500]])
    cmp("irr-matrix", f"x=irr({fmt(M)});",
        [[irr_ref(M[:, 0]), irr_ref(M[:, 1])]])
    # xirr actual/actual default + basis 3
    for _ in range(10):
        base = date(2020, 1, 1) + timedelta(days=int(rng.integers(0, 700)))
        gaps = np.sort(rng.integers(0, 900, 5))
        dates = [base + timedelta(days=int(g)) for g in gaps]
        cf = np.concatenate([[-10000.0], rng.uniform(1000, 6000, 4)])
        dns = fmt([dn(d) for d in dates])
        for basis in (0, 3):
            yrs = np.array([yearfrac_ref(dates[0], d, basis)
                            for d in dates])
            f = lambda r: float(np.sum(cf / (1 + r) ** yrs))  # noqa: E731
            try:
                root = optimize.brentq(f, -0.99, 100)
            except ValueError:
                continue
            cmp("xirr",
                f"x=xirr({fmt(cf)},{dns},0.1,100,{basis});",
                [[root]], rtol=1e-7, atol=1e-9)

    # ---------------- depreciation (deprdb/sl/soyd equivs)
    for _ in range(15):
        cost = float(rng.uniform(1000, 100000))
        salv = float(rng.uniform(0, cost * 0.5))
        life = int(rng.integers(2, 16))
        cmp("depstln", f"x=depstln({cost},{salv},{life});",
            [[(cost - salv) / life]])
        syd = life * (life + 1) / 2
        cmp("depsoyd", f"x=depsoyd({cost},{salv},{life});",
            [[(cost - salv) * (life - k) / syd for k in range(life)]])
        cmp("deprdv", f"x=deprdv({cost},{salv},{cost * 0.3});",
            [[cost - salv - cost * 0.3]])
        # depfixdb with Period and Month
        period = int(rng.integers(1, life + 2))
        month = int(rng.integers(1, 13))
        rate = 1 - (salv / cost) ** (1 / life) if salv > 0 else 1.0
        rows, accum = [], 0.0
        for k in range(period):
            if k == 0:
                d = cost * rate * month / 12
            elif k == life and month < 12:
                d = (cost - accum) * rate * (12 - month) / 12
            else:
                d = (cost - accum) * rate
            rows.append(d)
            accum += d
        cmp("depfixdb",
            f"x=depfixdb({cost},{salv},{life},{period},{month});",
            [rows])
        factor = float(rng.uniform(1, 3))
        rows, book = [], cost
        for k in range(life):
            d = book - salv if k == life - 1 else \
                min(book * factor / life, book - salv)
            rows.append(d)
            book -= d
        cmp("depgendb", f"x=depgendb({cost},{salv},{life},{factor});",
            [rows])

    # ---------------- yearfrac / daysact / days360
    for _ in range(25):
        d1 = date(2019, 1, 1) + timedelta(days=int(rng.integers(0, 2000)))
        d2 = d1 + timedelta(days=int(rng.integers(-400, 1500)))
        for basis in range(7):
            cmp(f"yearfrac{basis}",
                f"x=yearfrac({dn(d1)},{dn(d2)},{basis});",
                [[yearfrac_ref(d1, d2, basis)]])
        cmp("daysact", f"x=daysact({dn(d1)},{dn(d2)});",
            [[float((d2 - d1).days)]])
        cmp("days360", f"x=days360({dn(d1)},{dn(d2)});",
            [[float(days360_us(d1, d2))]])
        cmp("days360", f"x=days360({dn(d1)},{dn(d2)},1);",
            [[float(days360_eu(d1, d2))]])
    # vector daysact/days360
    ds1 = [date(2023, 1, 31), date(2023, 2, 28), date(2024, 2, 29)]
    ds2 = [date(2023, 7, 31), date(2024, 2, 29), date(2025, 2, 28)]
    cmp("daysact-vec",
        f"x=daysact({fmt([dn(d) for d in ds1])},"
        f"{fmt([dn(d) for d in ds2])});",
        [[float((b - a).days) for a, b in zip(ds1, ds2)]])
    cmp("days360-vec",
        f"x=days360({fmt([dn(d) for d in ds1])},"
        f"{fmt([dn(d) for d in ds2])});",
        [[float(days360_us(a, b)) for a, b in zip(ds1, ds2)]])

    # ---------------- accrfrac (missing documented)
    for _ in range(20):
        settle = date(2021, 1, 1) + timedelta(
            days=int(rng.integers(0, 1000)))
        period = int(rng.choice([1, 2, 4, 12]))
        maturity = add_months(settle, int(rng.integers(7, 120)))
        for basis in range(7):
            cmp("accrfrac",
                f"x=accrfrac({dn(settle)},{dn(maturity)},"
                f"{period},{basis});",
                [[accrfrac_ref(settle, maturity, period, basis)]])
    cmp("accrfrac", "x=accrfrac(datenum(1993,11,1),"
        "datenum(1994,12,15),4,1);", [[46 / 90]])
    cmp("accrfrac", "x=accrfrac(datenum(1993,11,1),"
        "datenum(1995,6,15),2,0);", [[139 / 183]])

    # ---------------- bndprice / bndyield / cfprice / cfyield
    for _ in range(15):
        settle = date(2022, 1, 15) + timedelta(
            days=int(rng.integers(0, 600)))
        maturity = add_months(date(settle.year, settle.month, 15),
                              int(rng.integers(13, 121)))
        coupon = float(rng.uniform(0, 0.09))
        yld = float(rng.uniform(0.001, 0.09))
        for basis in range(7):
            price, accrued = bond_ref(yld, coupon, settle, maturity,
                                      2, basis)
            src = (f"[a,b]=bndprice({yld},{coupon},{dn(settle)},"
                   f"{dn(maturity)},2,{basis});")
            cmp(f"bndprice{basis}", src, [[price]], var="a",
                rtol=1e-9, atol=1e-9)
            cmp(f"bndaccrued{basis}", src, [[accrued]], var="b",
                rtol=1e-9, atol=1e-9)
            cmp(f"bndyield{basis}",
                f"x=bndyield({price},{coupon},{dn(settle)},"
                f"{dn(maturity)},2,{basis});",
                [[yld]], rtol=1e-7, atol=1e-9)
    # documented vector Yield + name-value form
    cmp("bndprice-vec",
        "[a,b]=bndprice([0.04;0.05;0.06],0.05,"
        "datenum(1997,1,20),datenum(2002,6,15),2,0);",
        [[104.8106], [99.9951], [95.4384]], var="a",
        rtol=0, atol=5e-5)
    cmp("bndprice-vec",
        "[a,b]=bndprice([0.04;0.05;0.06],0.05,"
        "datenum(1997,1,20),datenum(2002,6,15),2,0);",
        [[0.4945], [0.4945], [0.4945]], var="b",
        rtol=0, atol=5e-5)
    cmp("bndprice-namevalue",
        "x=bndprice(0.04,0.05,datenum(1997,1,20),"
        "datenum(2002,6,15),'Period',2,'Basis',0);",
        [[104.8106]], rtol=0, atol=5e-5)
    cmp("bndprice-doc",
        "[a,b]=bndprice(0.04,0.05,datenum(1997,6,15),"
        "datenum(2002,6,15),2,0);", [[104.4913]], var="a",
        rtol=0, atol=5e-5)
    # cfprice/cfyield: semiannual aligned cash flows, SIA TFactors
    for _ in range(10):
        settle = date(2023, 3, 15) + timedelta(
            days=int(rng.integers(0, 150)))
        maturity = date(2028, 9, 15)
        _, future = coupon_schedule(settle, maturity, 2)
        amounts = np.full(len(future), 2.5)
        amounts[-1] += 100
        # cfprice(amounts,dates,Yield,Settle): discount exponent
        # is CompoundingFrequency * yearfrac(Settle,date,Basis)
        yrs = np.array([yearfrac_ref(settle, d, 0) for d in future])
        yld = float(rng.uniform(0.01, 0.08))
        price = float(np.sum(amounts / (1 + yld / 2) ** (2 * yrs)))
        cmp("cfprice",
            f"x=cfprice({fmt(amounts)},{fmt([dn(d) for d in future])},"
            f"{yld},{dn(settle)});", [[price]], rtol=1e-9)
        cmp("cfyield",
            f"x=cfyield({fmt(amounts)},{fmt([dn(d) for d in future])},"
            f"{price},{dn(settle)});", [[yld]],
            rtol=1e-7, atol=1e-9)
    # discrate / prdisc / fvdisc closed forms
    for _ in range(10):
        settle = date(2023, 1, 1) + timedelta(
            days=int(rng.integers(0, 500)))
        maturity = settle + timedelta(days=int(rng.integers(30, 700)))
        basis = int(rng.integers(0, 7))
        yf = yearfrac_ref(settle, maturity, basis)
        price = float(rng.uniform(90, 99.9))
        disc = (100 - price) / 100 / yf
        cmp("discrate",
            f"x=discrate({dn(settle)},{dn(maturity)},100,{price},"
            f"{basis});", [[disc]])
        cmp("prdisc",
            f"x=prdisc({dn(settle)},{dn(maturity)},100,{disc},"
            f"{basis});", [[100 * (1 - disc * yf)]])
        cmp("fvdisc",
            f"x=fvdisc({dn(settle)},{dn(maturity)},{price},{disc},"
            f"{basis});", [[price / (1 - disc * yf)]])

    # ---------------- sharpe / maxdrawdown / portvar / portstd
    for _ in range(12):
        nobs, nass = 60, 3
        R = rng.normal(0.001, 0.02, (nobs, nass))
        cash = rng.normal(0.0002, 0.0005, nobs)
        excess = R - cash[:, None]
        ref = excess.mean(0) / excess.std(0, ddof=1)
        cmp("sharpe", f"x=sharpe({fmt(R)},{fmt(cash.reshape(-1, 1))});",
            [ref])
        cmp("sharpe", f"x=sharpe({fmt(R)},0.0003);",
            [(R - 0.0003).mean(0) / R.std(0, ddof=1)])
        P = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, (nobs, nass)),
                                   axis=0))
        for form in ("return", "arithmetic", "geometric"):
            dd_ref, idx_ref = [], []
            for j in range(nass):
                p = P[:, j]
                peak = np.maximum.accumulate(p)
                if form == "return":
                    dd = (peak - p) / peak
                elif form == "arithmetic":
                    dd = peak - p
                else:
                    dd = np.log(peak) - np.log(p)
                k = int(np.argmax(dd))
                dd_ref.append(dd[k])
                if dd[k] == 0:
                    idx_ref.append([np.nan, np.nan])
                else:
                    idx_ref.append([int(np.argmax(p[:k + 1])) + 1, k + 1])
            src = f"[a,b]=maxdrawdown({fmt(P)},'{form}');"
            cmp(f"maxdrawdown-{form}", src, [dd_ref], var="a")
            cmp(f"maxdrawdown-{form}", src,
                np.array(idx_ref, dtype=float).T, var="b")
        cmp("maxdrawdown-default", f"x=maxdrawdown({fmt(P)});",
            [[max((np.maximum.accumulate(P[:, j]) - P[:, j])
                  / np.maximum.accumulate(P[:, j])) for j in range(3)]])
        # portvar / portstd
        mu = rng.normal(0.01, 0.02, nass)
        A = rng.normal(0, 0.02, (nass, nass))
        cov = A @ A.T
        W = rng.uniform(0, 1, (4, nass))
        W = W / W.sum(1, keepdims=True)
        var_ref = np.einsum("ij,jk,ik->i", W, cov, W)
        cmp("portvar",
            f"x=portvar({fmt(mu)},{fmt(cov)},{fmt(W)});",
            var_ref.reshape(-1, 1))
        cmp("portstd",
            f"x=portstd({fmt(mu)},{fmt(cov)},{fmt(W)});",
            np.sqrt(var_ref).reshape(-1, 1))
        w_eq = np.ones(nass) / nass
        cmp("portvar-eq", f"x=portvar({fmt(mu)},{fmt(cov)});",
            [[float(w_eq @ cov @ w_eq)]])

    # ---------------- cfamounts / cftimes / cfdates (missing)
    for _ in range(12):
        settle = date(2022, 2, 15) + timedelta(
            days=int(rng.integers(0, 500)))
        period = int(rng.choice([1, 2, 4]))
        maturity = add_months(date(settle.year, settle.month, 15),
                              int(rng.integers(13, 97)))
        coupon = float(rng.uniform(0.005, 0.09))
        basis = int(rng.integers(0, 7))
        _, future = coupon_schedule(settle, maturity, period)
        frac = accrfrac_ref(settle, maturity, period, basis)
        c = 100 * coupon / period
        amounts = [-c * frac] + [c] * (len(future) - 1) + [c + 100]
        dates = [dn(settle)] + [dn(d) for d in future]
        tf = [0.0] + tfactors_ref(settle, maturity, period)
        flags = [0] + [3] * (len(future) - 1) + [4]
        prin = [0] * len(future) + [100]
        src = (f"[a,b,c,d,e]=cfamounts({coupon},{dn(settle)},"
               f"{dn(maturity)},{period},{basis});")
        cmp("cfamounts", src, [amounts], var="a")
        cmp("cfamounts-dates", src, [dates], var="b")
        cmp("cfamounts-tf", src, [tf], var="c")
        cmp("cfamounts-flags", src, [flags], var="d")
        cmp("cfamounts-prin", src, [prin], var="e")
        cmp("cftimes",
            f"x=cftimes({dn(settle)},{dn(maturity)},{period},{basis});",
            [tfactors_ref(settle, maturity, period)])
        cmp("cfdates",
            f"x=cfdates({dn(settle)},{dn(maturity)},{period},{basis});",
            [dates])
    # documented cfamounts example (two bonds, NaN padding)
    src = ("[a,b,c,d]=cfamounts([0.06;0.05],datenum(1993,11,1),"
           "[datenum(1994,12,15);datenum(1995,6,15)],[4;2],[1;0]);")
    cmp("cfamounts-doc", src,
        [[-0.7667, 1.5, 1.5, 1.5, 1.5, 101.5],
         [-1.8989, 2.5, 2.5, 2.5, 102.5, np.nan]],
        var="a", rtol=0, atol=5e-5)
    cmp("cfamounts-doc", src,
        [[0, 0.2404, 0.7403, 1.2404, 1.7403, 2.2404],
         [0, 0.2404, 1.2404, 2.2404, 3.2404, np.nan]],
        var="c", rtol=0, atol=5e-5)
    cmp("cftimes-doc",
        "x=cftimes(datenum(1997,3,15),datenum(1999,9,1),2);",
        [[0.9239, 1.9239, 2.9239, 3.9239, 4.9239]],
        rtol=0, atol=5e-5)

    # ---------------- invalid inputs must EvalError
    for src in [
            "x=pvfix(0.01,12.5,100);",
            "x=payper(0.01,12,1000,0,2);",
            "x=effrr(0.12,2.5);",
            "x=irr('abc');",
            "x=yearfrac(datenum(2023,1,1),datenum(2024,1,1),99);",
            "x=daysact(datenum(2023,1,1));",
            "x=days360(datenum(2023,1,1),datenum(2024,1,1),7);",
            "x=accrfrac(datenum(2024,1,1),datenum(2023,1,1),2,0);",
            "x=accrfrac(datenum(2023,1,1),datenum(2024,1,1),5,0);",
            "x=accrfrac(datenum(2023,1,1),datenum(2024,1,1),2,99);",
            "x=sharpe([0.01;0.02],[0.001;0.002;0.003]);",
            "x=maxdrawdown([100;90;95],'bogus');",
            "x=maxdrawdown([-100;-90],'geometric');",
            "x=portvar([0.01 0.02],eye(3),[0.5 0.5]);",
            "x=portvar([0.01 0.02],[1 0;0 1],[0.5 0.5 0.5]);",
            "x=cfamounts(0.05,datenum(2024,1,1),datenum(2023,1,1));",
            "x=cftimes(datenum(2024,1,1),datenum(2023,1,1));",
            "x=cfdates(datenum(2023,1,1),datenum(2024,1,1),5);",
            "x=bndprice(0.04,0.05,datenum(2024,1,1),"
            "datenum(2023,1,1),2,0);",
            "x=depfixdb(1000,100,0);",
    ]:
        expect_err("invalid", src)

tot_e = sum(e for e, _ in results.values())
tot_m = sum(m for _, m in results.values())
for name in sorted(results):
    e, m = results[name]
    print(f"{name:28s} {e:7d} {m:7d}")
print(f"{'TOTAL':28s} {tot_e:7d} {tot_m:7d}")
if "--fails" in sys.argv:
    for f in fails:
        print("FAIL", f)
