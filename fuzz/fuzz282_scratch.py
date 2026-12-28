#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 282 Lane 2: MATLAB financial (cash-flow) family fuzz.

Reference: independent closed forms (annuity factor, capital
recovery, depreciation schedules), scipy brentq roots for
annurate/irr/xirr, polynomial roots for irr AllRates/convention,
and the MathWorks documented contract (R2026b Cash Flows pages:
annurate, annuterm, payadv, payodd, payper, payuni, amortize,
depfixdb, depgendb, deprdv, depsoyd, depstln, pvfix, pvvar,
fvdisc, fvfix, fvvar, effrr, irr, mirr, nomrr, taxedrr, xirr).
pv/fv/pmt/rate/nper/depfix/depdecl/prcpmt/intenv are NOT
MathWorks names (Excel/Octave); the MathWorks equivalents are
pvfix/fvfix/payper/annurate/annuterm/depfixdb/depgendb and
amortize's Principal/Interest outputs.  npv/xnpv are Taraz's own
(Excel-style) names, checked against their stated contract.
Step 285 harness repair: amortize concat [a b c d] (rows
cannot stack vertically with scalar Payment) and xirr brentq
bracket widened to 1e7 (roots 124/842 were outside (-0.9999,100)
and read as NaN).  Counts are per compared element; a wrong output shape counts
every element of that output as mismatched.
"""
import math
from datetime import date, timedelta

import numpy as np
from scipy import optimize

import mr

SEEDS = [282282, 2718, 42]
fails = []
counts = {}


def lit(a):
    a = np.atleast_1d(np.asarray(a, dtype=float)).ravel()
    return "[" + " ".join(repr(float(v)) for v in a) + "]"


def call(src, var="x"):
    try:
        return np.asarray(mr.run_source(src).env[var], dtype=float), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def bump(section, n, bad, seed, detail=""):
    c = counts.setdefault(section, [0, 0])
    c[0] += n
    c[1] += bad
    if bad and detail and len(fails) < 400:
        fails.append((seed, section, detail))


def check(seed, section, src, ref, rtol=1e-9, atol=1e-7, var="x"):
    ref = np.asarray(ref, dtype=float)
    got, err = call(src, var)
    if err is not None:
        bump(section, ref.size, ref.size, seed,
             f"{src[:130]} -> ERROR {err[:130]} ref={ref.ravel()[:6]}")
        return None
    if got.shape != ref.shape:
        bump(section, ref.size, ref.size, seed,
             f"{src[:130]} shape {got.shape} != {ref.shape}")
        return got
    bad = ~(np.abs(got - ref) <= atol + rtol * np.abs(ref))
    bad = bad & ~(np.isnan(got) & np.isnan(ref))
    n = int(bad.sum())
    bump(section, ref.size, n, seed,
         f"{src[:110]} got={got.ravel()[:6]} ref={ref.ravel()[:6]}"
         if n else "")
    return got


def check_err(seed, section, src, clean=True):
    """Expect a clean (EvalError-style) error, not a raw leak."""
    got, err = call(src)
    if err is None:
        bump(section, 1, 1, seed, f"{src} -> {got} expected error")
    elif clean and ("cannot" in err or "division" in err
                    or "ZeroDivision" in err or "Overflow" in err):
        bump(section, 1, 1, seed, f"{src} -> raw leak {err[:100]}")
    else:
        bump(section, 1, 0, seed)


# ---------- independent references ----------
def ann(r, n):
    return n if r == 0 else (1 - (1 + r) ** -n) / r


def pvfix_ref(r, n, pmt, fv, due):
    return pmt * ann(r, n) * (1 + r * due) + fv * (1 + r) ** -n


def fvfix_ref(r, n, pmt, pv, due):
    s = n if r == 0 else ((1 + r) ** n - 1) / r
    return pmt * s * (1 + r * due) + pv * (1 + r) ** n


def payper_ref(r, n, pv, fv, due):
    return (pv - fv * (1 + r) ** -n) / (ann(r, n) * (1 + r * due))


def annuterm_ref(r, pmt, pv, fv, due):
    if r == 0:
        return (fv - pv) / pmt
    a = pmt * (1 + r * due)
    return math.log((fv * r + a) / (pv * r + a)) / math.log(1 + r)


def irr_roots(cf):
    """All real rates > -1 with NPV=0, via polynomial in 1/(1+r)."""
    cf = np.asarray(cf, float)
    while len(cf) > 1 and cf[-1] == 0:
        cf = cf[:-1]
    if len(cf) < 2:
        return []
    roots = np.roots(cf[::-1])
    out = []
    for z in roots:
        if abs(z.imag) < 1e-8 and z.real > 0:
            out.append(1 / z.real - 1)
    return sorted(out)


def irr_ref(cf):
    rs = irr_roots(cf)
    pos = [r for r in rs if r > 1e-12]
    if pos:
        return min(pos)
    nonpos = [r for r in rs if r <= 1e-12]
    if nonpos:
        return max(nonpos)
    return float("nan")


def yearfrac_isda(d1, d2):
    """Actual/actual (ISDA): split at year boundaries."""
    if d2 < d1:
        return -yearfrac_isda(d2, d1)
    total, cur = 0.0, d1
    while cur < d2:
        nxt = date(cur.year + 1, 1, 1)
        seg = min(nxt, d2)
        diy = 366 if (cur.year % 4 == 0 and
                      (cur.year % 100 != 0 or cur.year % 400 == 0)) else 365
        total += (seg - cur).days / diy
        cur = seg
    return total


def frac_basis(d1, d2, basis):
    days = (d2 - d1).days
    if basis == 0:
        return yearfrac_isda(d1, d2)
    if basis == 2:
        return days / 360
    if basis == 3:
        return days / 365
    # 30/360 family (1 SIA, 4 PSA, 5 ISDA, 6 European)
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    if basis in (5, 6):
        dd1, dd2 = min(dd1, 30), min(dd2, 30)
    else:
        if dd1 == 31:
            dd1 = 30
        if dd2 == 31 and dd1 >= 30:
            dd2 = 30
    return ((y2 - y1) * 360 + (m2 - m1) * 30 + (dd2 - dd1)) / 360


def depfixdb_ref(cost, salv, life, period, month=12):
    rate = 1 - (salv / cost) ** (1 / life) if cost > 0 else 0.0
    out, accum = [], 0.0
    for k in range(period):
        if k == 0:
            d = cost * rate * month / 12
        elif k == life and month < 12:
            d = (cost - accum) * rate * (12 - month) / 12
        else:
            d = (cost - accum) * rate
        out.append(d)
        accum += d
    return out


def depgendb_ref(cost, salv, life, factor):
    out, book = [], cost
    for k in range(life):
        if k == life - 1:
            d = book - salv
        else:
            d = min(book * factor / life, book - salv)
        out.append(d)
        book -= d
    return out


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---- annuity family ----
    for i in range(120):
        r = float(rng.choice([0.0, rng.uniform(-0.02, 0.05),
                              rng.uniform(0, 0.2)]))
        n = int(rng.integers(1, 361))
        pmt = float(rng.uniform(10, 5000))
        pv = float(rng.uniform(0, 200000))
        fv = float(rng.uniform(0, 50000))
        due = int(rng.integers(0, 2))
        check(seed, "pvfix",
              f"x=pvfix({r!r},{n},{pmt!r},{fv!r},{due});",
              [[pvfix_ref(r, n, pmt, fv, due)]])
        check(seed, "fvfix",
              f"x=fvfix({r!r},{n},{pmt!r},{pv!r},{due});",
              [[fvfix_ref(r, n, pmt, pv, due)]])
        check(seed, "payper",
              f"x=payper({r!r},{n},{pv!r},{fv!r},{due});",
              [[payper_ref(r, n, pv, fv, due)]])
        # annurate: generate from a true rate
        rt = float(rng.uniform(-0.01, 0.08))
        pmt_t = payper_ref(rt, n, pv, fv, due)
        if pmt_t > 0:
            check(seed, "annurate",
                  f"x=annurate({n},{pmt_t!r},{pv!r},{fv!r},{due});",
                  [[rt]], rtol=1e-7, atol=1e-9)
        # annuterm, MathWorks savings convention + loan sign
        if i % 2 == 0:
            fv2 = pv + float(rng.uniform(100, 100000))
            check(seed, "annuterm",
                  f"x=annuterm({r!r},{pmt!r},{pv!r},{fv2!r},{due});",
                  [[annuterm_ref(r, pmt, pv, fv2, due)]])
        else:
            pmt_l = -payper_ref(abs(r) + 0.001, n, pv, fv, due)
            try:
                ref_t = annuterm_ref(abs(r) + 0.001, pmt_l, pv, fv, due)
            except (ValueError, ZeroDivisionError):
                ref_t = float("nan")
            if math.isfinite(ref_t):
                check(seed, "annuterm",
                      f"x=annuterm({abs(r) + 0.001!r},{pmt_l!r},{pv!r},"
                      f"{fv!r},{due});", [[ref_t]])
        if i % 4 == 0:
            nn = int(rng.integers(1, 61))
            pay = payper_ref(r, nn, pv, fv, due)
            bal, prin, intr, bals = pv, [], [], []
            for k in range(nn):
                it = 0.0 if (due and k == 0) else bal * r
                pr = pay - it
                bal -= pr
                prin.append(pr); intr.append(it); bals.append(bal)
            src = (f"[a,b,c,d]=amortize({r!r},{nn},{pv!r},{fv!r},"
                   f"{due});x=[a b c d];")
            # documented: Principal/Interest/Balance are 1-by-N rows
            check(seed, "amortize", src,
                  [prin + intr + bals + [pay]], rtol=1e-9, atol=1e-6)
            got, err = call(
                f"[a,b,c,d]=amortize({r!r},{nn},{pv!r},{fv!r},{due});"
                "x=[size(a) size(b) size(c) size(d)];")
            ref = np.array([[1, nn, 1, nn, 1, nn, 1, 1]], float)
            if err is not None or got is None or got.shape != ref.shape \
                    or not np.array_equal(got, ref):
                bump("amortize-shape", 1, 1, seed,
                     f"amortize shapes {None if got is None else got}"
                     f" err={err}")
            else:
                bump("amortize-shape", 1, 0, seed)

    # ---- rates ----
    for i in range(60):
        nom = float(rng.uniform(-0.2, 0.5))
        m = int(rng.choice([1, 2, 4, 12, 26, 52, 365]))
        check(seed, "effrr", f"x=effrr({nom!r},{m});",
              [[(1 + nom / m) ** m - 1]])
        eff = float(rng.uniform(-0.5, 1.0))
        check(seed, "nomrr", f"x=nomrr({eff!r},{m});",
              [[m * ((1 + eff) ** (1 / m) - 1)]])
        tax = float(rng.uniform(0, 0.6))
        check(seed, "taxedrr", f"x=taxedrr({nom!r},{tax!r});",
              [[nom * (1 - tax)]])

    # ---- cash flows ----
    for i in range(80):
        k = int(rng.integers(2, 13))
        cf = rng.uniform(-5000, 5000, k)
        if i % 2 == 0:  # conventional
            cf[0] = -abs(cf[0]) - 100
            cf[1:] = np.abs(cf[1:])
        check(seed, "irr", f"x=irr({lit(cf)});", [[irr_ref(cf)]],
              rtol=1e-7, atol=1e-9)
        if i % 4 == 0:
            check(seed, "irr-allrates",
                  f"[a,b]=irr({lit(cf)});x=b';",
                  [sorted(irr_roots(cf), reverse=True)]
                  if False else [[r] for r in irr_roots(cf)],
                  rtol=1e-7, atol=1e-9)
        fin, rein = rng.uniform(0, 0.2, 2)
        t = np.arange(k)
        pos, neg = cf > 0, cf < 0
        if pos.any() and neg.any() and k > 1:
            fvv = np.sum(cf[pos] * (1 + rein) ** (k - 1 - t[pos]))
            pvv = np.sum(cf[neg] / (1 + fin) ** t[neg])
            ref = max(0.0, (fvv / abs(pvv)) ** (1 / (k - 1)) - 1)
            check(seed, "mirr",
                  f"x=mirr({lit(cf)},{fin!r},{rein!r});", [[ref]])
        r = float(rng.uniform(-0.05, 0.3))
        check(seed, "pvvar", f"x=pvvar({lit(cf)},{r!r});",
              [[float(np.sum(cf / (1 + r) ** t))]])
        check(seed, "fvvar", f"x=fvvar({lit(cf)},{r!r});",
              [[float(np.sum(cf * (1 + r) ** (k - 1 - t)))]])
        check(seed, "npv", f"x=npv({r!r},{lit(cf)});",
              [[float(np.sum(cf / (1 + r) ** t))]])
        if i % 4 == 0:  # CFDates forms
            d0 = date(2020, 1, 1) + timedelta(days=int(rng.integers(0, 700)))
            ds = [d0]
            for _ in range(k - 1):
                ds.append(ds[-1] + timedelta(days=int(rng.integers(20, 400))))
            dn = [d.toordinal() + 366 for d in ds]  # datenum offset
            yrs = np.array([yearfrac_isda(ds[0], d) for d in ds])
            check(seed, "pvvar-dates",
                  f"x=pvvar({lit(cf)},{r!r},{lit(dn)});",
                  [[float(np.sum(cf / (1 + r) ** yrs))]])
            yrs_f = np.array([yearfrac_isda(d, ds[-1]) for d in ds])
            check(seed, "fvvar-dates",
                  f"x=fvvar({lit(cf)},{r!r},{lit(dn)});",
                  [[float(np.sum(cf * (1 + r) ** yrs_f))]])
            # xnpv: Taraz contract actual/365 to first date
            yrs365 = np.array([(d - ds[0]).days / 365 for d in ds])
            check(seed, "xnpv", f"x=xnpv({r!r},{lit(cf)},{lit(dn)});",
                  [[float(np.sum(cf / (1 + r) ** yrs365))]])
            # xirr: MathWorks default Basis 0 actual/actual
            cf2 = cf.copy()
            cf2[0] = -abs(cf2[0]) - 100
            cf2[1:] = np.abs(cf2[1:]) + 10
            f = lambda rr: np.sum(cf2 / (1 + rr) ** yrs)  # noqa: E731
            try:
                ref = optimize.brentq(f, -0.9999, 1e7)
            except ValueError:
                ref = float("nan")
            check(seed, "xirr", f"x=xirr({lit(cf2)},{lit(dn)});",
                  [[ref]], rtol=1e-7, atol=1e-9)

    # matrix-column forms (documented irr/mirr/pvvar)
    for i in range(20):
        k = int(rng.integers(3, 9))
        cols = []
        for _ in range(3):
            c = rng.uniform(100, 5000, k)
            c[0] = -rng.uniform(1000, 9000)
            cols.append(c)
        mat = np.column_stack(cols)
        msrc = "[" + ";".join(
            " ".join(repr(float(v)) for v in row) for row in mat) + "]"
        check(seed, "irr-matrix", f"x=irr({msrc});",
              [[irr_ref(c) for c in cols]], rtol=1e-7, atol=1e-9)
        fin, rein = 0.09, 0.12
        refs = []
        for c in cols:
            t = np.arange(k)
            fvv = np.sum(c[c > 0] * (1 + rein) ** (k - 1 - t[c > 0]))
            pvv = np.sum(c[c < 0] / (1 + fin) ** t[c < 0])
            refs.append(max(0.0, (fvv / abs(pvv)) ** (1 / (k - 1)) - 1))
        check(seed, "mirr-matrix", f"x=mirr({msrc},0.09,0.12);", [refs])
        rates = [0.05, 0.1, 0.15]
        refs = [float(np.sum(c / (1 + rr) ** np.arange(k)))
                for c, rr in zip(cols, rates)]
        check(seed, "pvvar-matrix",
              f"x=pvvar({msrc},{lit(rates)});", [refs])

    # ---- depreciation ----
    for i in range(60):
        cost = float(rng.uniform(1000, 100000))
        salv = float(rng.uniform(0, cost * 0.9))
        life = int(rng.integers(1, 21))
        period = int(rng.integers(1, life + 1))
        check(seed, "depfixdb",
              f"x=depfixdb({cost!r},{salv!r},{life},{period});",
              [depfixdb_ref(cost, salv, life, period)])
        month = int(rng.integers(1, 13))
        check(seed, "depfixdb-month",
              f"x=depfixdb({cost!r},{salv!r},{life},{period},{month});",
              [depfixdb_ref(cost, salv, life, period, month)])
        factor = float(rng.choice([1.0, 1.5, 2.0, 2.5]))
        check(seed, "depgendb",
              f"x=depgendb({cost!r},{salv!r},{life},{factor!r});",
              [depgendb_ref(cost, salv, life, factor)])
        syd = [(cost - salv) * (life - k) / (life * (life + 1) / 2)
               for k in range(life)]
        check(seed, "depsoyd", f"x=depsoyd({cost!r},{salv!r},{life});",
              [syd])
        check(seed, "depstln", f"x=depstln({cost!r},{salv!r},{life});",
              [[(cost - salv) / life]])
        accum = float(rng.uniform(0, cost - salv))
        check(seed, "deprdv",
              f"x=deprdv({cost!r},{salv!r},{accum!r});",
              [[cost - salv - accum]])

    # ---- new documented names ----
    for i in range(60):
        r = float(rng.choice([0.0, rng.uniform(0, 0.05)]))
        n = int(rng.integers(2, 121))
        pv = float(rng.uniform(100, 100000))
        fv = float(rng.uniform(0, pv * 0.5))
        adv = int(rng.integers(0, n))
        ref = (pv - fv * (1 + r) ** -n) / (adv + ann(r, n - adv)) \
            if n > adv else (pv - fv) / adv
        check(seed, "payadv",
              f"x=payadv({r!r},{n},{pv!r},{fv!r},{adv});", [[ref]])
        days = int(rng.integers(1, 91))
        ref = payper_ref(r, n, pv, fv, 0) * (1 + r * (days - 30) / 30)
        check(seed, "payodd",
              f"x=payodd({r!r},{n},{pv!r},{fv!r},{days});", [[ref]])
        k = int(rng.integers(2, 13))
        cf = rng.uniform(-5000, 5000, k)
        rr = float(rng.choice([0.0, rng.uniform(-0.05, 0.3)]))
        npvv = float(np.sum(cf / (1 + rr) ** np.arange(k)))
        ref = npvv / (k - 1) if rr == 0 else \
            npvv * rr * (1 + rr) ** (k - 1) / ((1 + rr) ** (k - 1) - 1)
        check(seed, "payuni", f"x=payuni({lit(cf)},{rr!r});", [[ref]])
        d1 = date(2019, 1, 1) + timedelta(days=int(rng.integers(0, 2000)))
        d2 = d1 + timedelta(days=int(rng.integers(10, 700)))
        price = float(rng.uniform(50, 150))
        disc = float(rng.uniform(0, 0.1))
        basis = int(rng.integers(0, 7))
        ref = price / (1 - disc * frac_basis(d1, d2, basis))
        check(seed, "fvdisc",
              f"x=fvdisc(datenum({d1.year},{d1.month},{d1.day}),"
              f"datenum({d2.year},{d2.month},{d2.day}),{price!r},"
              f"{disc!r},{basis});", [[ref]])

    # ---- documented edge / invalid behaviour ----
    edge = [
        ("x=irr([100 100]);", [[float("nan")]]),
        ("x=irr([-100 -50]);", [[float("nan")]]),
        ("x=irr([-100 200 -150]);", [[float("nan")]]),
        ("x=mirr([-1000 100 100],0.1,0.12);", [[0.0]]),
        ("x=xirr([100 100],[0 365]);", [[float("nan")]]),
    ]
    for src, ref in edge:
        check(seed, "edge-nan-zero", src, ref)
    for src in ["x=pvfix(0.01,12,100,0,2);", "x=payper(0.01,12,1000,0,2);",
                "x=fvfix(0.01,12,100,0,-1);", "x=pvfix(-1,12,100);",
                "x=payper(0.01,12.5,1000);", "x=effrr(0.12,2.5);",
                "x=payadv(0.01,12,1000,0,1.5);",
                "x=payodd(0.01,12,1000,0,36.5);",
                "x=amortize(0.01,12.5,1000);"]:
        check_err(seed, "edge-invalid", src)

tot = sum(c[0] for c in counts.values())
bad = sum(c[1] for c in counts.values())
for name in sorted(counts):
    n, b = counts[name]
    print(f"{name:18s} {b:6d} / {n}")
print(f"TOTAL {bad} / {tot}")
for seed, section, detail in fails[:60]:
    print(seed, section, detail)
