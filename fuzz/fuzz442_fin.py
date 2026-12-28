#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 442 Lane 2: differential fuzz of Financial Toolbox core
(option pricing + bond/fixed-income analytics, closed forms).

Earlier finance passes (fuzz350 cash flows, compat353 Basis,
phase368 Black-Scholes) left these documented names absent
(exist == 0 before this step): blsimpv blslambda binprice
bnddurp bnddury bndconvp bndconvy cfdur cfconv cfport
tbillprice tbillyield tbillrepo tbillval01 tbilldisc2yield
tbillyield2disc disc2rate rate2disc cpncount cpndaten
cpndatep cpndatenq cpndatepq cpndaysn cpndaysp cpnpersz
daysdif.  Brief candidates bndaccrued/cpnfrac/cpndates/
bndconp/bndcony are not MathWorks names (the documented
convexity pair is bndconvp/bndconvy; accrued interest comes
from bndprice/cfamounts; the coupon family is cpncount/
cpndaten(q)/cpndatep(q)/cpndaysn/cpndaysp/cpnpersz) and are
not invented.  Existing blsprice/blsdelta/blsgamma/blsvega/
blstheta/blsrho, bndprice/bndyield, cfprice/cfyield,
cfamounts/cfdates, yearfrac/daysact/days360/accrfrac are
fuzzed as regression surface.  Two existing-name defects are
counted in their sections because ext_fuzz442 cannot override
existing builtins: bndyield leaks a raw ZeroDivisionError on
many long bonds (its grid starts at -freq+1e-9, whose discount
base underflows to zero), and cfprice/cfyield discount by a
calendar-year-split yearfrac instead of the documented
semiannual quasi-coupon time factor (documented cfprice
example 28.4999/36.1689/25.8195).  Other catalogued defects
(negative-rate blscheck, Period 0, Basis 7-13, odd-coupon
date options) are probed separately at the end and pinned
as expectedFailure in test_fuzz442.py, not counted here.

Reference: documented MathWorks contract read in this step
(binprice CRR tree matrices with escrowed discrete dividends
and ExDiv in periods, example matrix exact; blsimpv
Limit/Yield/Tolerance/Class name-values, NaN outside the
no-arbitrage band; blslambda elasticity delta*S/price;
bnddury/bndconvy examples Yield [.04;.055;.06] Coupon .055
Settle 02-Aug-1999 Maturity 15-Jun-2004; cfdur/cfconv
periodic cash flow, examples 8.9709/8.7521 and 90.4493;
cfport mapping example; tbillprice(Rate,Settle,Maturity,
Type) Type 1 MMY/2 BEY/3 discount, tbillyield
[MMYield,BEYield,Discount], tbilldisc2yield [BEYield,
MMYield], tbillyield2disc Type 1/2, tbillrepo break-even,
tbillval01; disc2rate/rate2disc Compounding in
{-1,0,1,2,3,4,6,12,365} with the documented Disc formulas;
coupon-date family (Settle,Maturity,Period,Basis,
EndMonthRule,...) with next strictly after settle and
previous on-or-before; daysdif basis day counts) plus
independent references computed from first principles:
scipy.stats.norm Black-Scholes closed form and Greeks,
recursive Cox-Ross-Rubinstein tree, hand-discounted bond
cash flows (duration/convexity as price derivatives),
T-bill discount/MMY/BEY algebra incl. the >182-day BEY
quadratic, coupon schedules stepped back from maturity.

Pinned conventions (live MATLAB unverified, see
fuzz442-fa.md): bond analytics share the house compat353
semantics (schedule from maturity, accrued by Basis,
discount w by DiscountBasis default 0, CompoundingFrequency
default 2, PerDuration/PerConvexity on that frequency,
Basis 7-13 and odd-coupon options are named errors);
quasi-coupon dates equal actual coupon dates (synchronised
structure); cpndaysn/cpndaysp/cpnpersz count days by Basis
(30/360 bases counted, others actual); disc2rate/rate2disc
date form converts dates through semiannual quasi-coupon
time factors (T = TF/2*F, days for F=365, years for
F=0/-1); tbillprice Type default 1; blsimpv also accepts
the legacy positional (Limit,Yield,Tolerance,Class).

Counting: one element = one compared scalar (or shape
entry); error instead of value mismatches every element;
invalid inputs must raise EvalError with a message other
than "undefined function".  Tolerance 1e-8 relative unless
a section states a looser one.
"""
import calendar
import datetime
import math
from functools import lru_cache

import numpy as np
from scipy.stats import norm

import mr

SEEDS = [442442, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_NAMES = ("blsimpv blslambda binprice bnddurp bnddury "
             "bndconvp bndconvy cfdur cfconv cfport tbillprice "
             "tbillyield tbillrepo tbillval01 tbilldisc2yield "
             "tbillyield2disc disc2rate rate2disc cpncount "
             "cpndaten cpndatep cpndatenq cpndatepq cpndaysn "
             "cpndaysp cpnpersz daysdif").split()


def record(section, oks, label):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 5:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    rows = [" ".join(repr(float(v)) for v in row) for row in a]
    return "[" + ";".join(rows) + "]"


def col(v):
    return lit(np.asarray(v, dtype=float).reshape(-1, 1))


def cmp_arr(section, label, src, var, expected, tol=1e-8):
    exp = np.asarray(expected, dtype=float)
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception:
        record(section, [False] * (exp.size + 2), label)
        return
    oks = [got.shape == exp.shape, got.size == exp.size]
    if got.shape == exp.shape:
        both_nan = np.isnan(got) & np.isnan(exp)
        oks += list((both_nan | (np.abs(got - exp)
                     <= tol * (1 + np.abs(exp)))).ravel())
    else:
        oks += [False] * exp.size
    record(section, oks, label)


def cmp_invalid(section, label, src):
    try:
        run(src)
        record(section, [False], label)
    except mr.EvalError as e:
        record(section, ["تعریف‌نشده" not in str(e)
                         and "undefined" not in str(e).lower()],
               label)
    except Exception:
        record(section, [False], label)


# ---------- independent references ----------

def bs(S, K, r, T, sig, q=0.0):
    S, K, r, T, sig, q = [np.asarray(v, dtype=float)
                          for v in (S, K, r, T, sig, q)]
    d1 = (np.log(S / K) + (r - q + 0.5 * sig ** 2) * T) \
        / (sig * np.sqrt(T))
    d2 = d1 - sig * np.sqrt(T)
    call = S * np.exp(-q * T) * norm.cdf(d1) \
        - K * np.exp(-r * T) * norm.cdf(d2)
    put = K * np.exp(-r * T) * norm.cdf(-d2) \
        - S * np.exp(-q * T) * norm.cdf(-d1)
    return call, put, d1, d2


def datenum(d):
    return float(d.toordinal() + 366)


def add_months(d, months, eom=False):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    last = calendar.monthrange(y, m)[1]
    return datetime.date(y, m, last if eom else min(d.day, last))


def schedule(settle, maturity, period, eom_rule=1):
    step = 12 // period
    last = calendar.monthrange(maturity.year, maturity.month)[1]
    eom = bool(eom_rule) and maturity.day == last and last <= 30
    future = [maturity]
    k = 1
    while True:
        d = add_months(maturity, -k * step, eom)
        if d <= settle:
            return d, list(reversed(future))
        future.append(d)
        k += 1


def days360_us(d1, d2):
    a, b = d1.day, d2.day
    if a == 31:
        a = 30
    if b == 31 and a >= 30:
        b = 30
    return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 \
        + b - a


def days360_eu(d1, d2):
    a, b = min(d1.day, 30), min(d2.day, 30)
    return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 \
        + b - a


def accrfrac_ref(settle, prev, nxt, period, basis):
    if basis == 0:
        return (settle - prev).days / (nxt - prev).days
    if basis in (1, 4):
        return days360_us(prev, settle) / (360 / period)
    if basis in (5, 6):
        return days360_eu(prev, settle) / (360 / period)
    if basis == 2:
        return (settle - prev).days * period / 360
    return (settle - prev).days * period / 365


def bond_ref(yld, coupon, settle, maturity, period=2, basis=0,
             eom=1, face=100.0, freq=2, disc_basis=0):
    prev, future = schedule(settle, maturity, period, eom)
    nxt = future[0]
    frac = accrfrac_ref(settle, prev, nxt, period, basis)
    w = 1 - accrfrac_ref(settle, prev, nxt, period, disc_basis)
    c = face * coupon / period
    cfs = np.array([c] * len(future))
    cfs[-1] += face
    tau = (np.arange(len(future)) + w) / period
    pv = cfs / (1 + yld / freq) ** (freq * tau)
    dirty = pv.sum()
    accrued = c * frac
    year_dur = float((tau * pv).sum() / dirty)
    mod_dur = year_dur / (1 + yld / freq)
    year_conv = float((tau * (tau + 1 / freq) * pv).sum()
                      / dirty / (1 + yld / freq) ** 2)
    return {"clean": dirty - accrued, "accrued": accrued,
            "mod": mod_dur, "year": year_dur,
            "per": freq * year_dur, "yconv": year_conv,
            "pconv": freq ** 2 * year_conv, "prev": prev,
            "future": future}


def tbill_ref(price, dsm):
    mmy = (100 - price) / price * 360 / dsm
    disc = (100 - price) / 100 * 360 / dsm
    if dsm <= 182:
        bey = (100 - price) / price * 365 / dsm
    else:
        # 100/P = (1+b/2)(1+(2*dsm/365-1)*b/2)
        a = (2 * dsm / 365 - 1) / 4
        bq = 0.5 + (2 * dsm / 365 - 1) / 2
        bey = (-bq + math.sqrt(bq ** 2 - 4 * a
                               * (1 - 100 / price))) / (2 * a)
    return mmy, bey, disc


def tbill_price_ref(rate, dsm, typ):
    if typ == 3:
        return 100 * (1 - rate * dsm / 360)
    if typ == 1:
        return 100 / (1 + rate * dsm / 360)
    if dsm <= 182:
        return 100 / (1 + rate * dsm / 365)
    return 100 / ((1 + rate / 2)
                  * (1 + (2 * dsm / 365 - 1) * rate / 2))


def rand_date(rng, y0=1995, y1=2035):
    base = datetime.date(y0, 1, 1).toordinal()
    span = datetime.date(y1, 12, 31).toordinal() - base
    return datetime.date.fromordinal(
        base + int(rng.integers(0, span)))


# ---------- sections ----------

def sec_bls_existing(rng):
    n = 40
    S = rng.uniform(5, 400, n)
    K = S * rng.uniform(0.4, 2.2, n)
    r = rng.uniform(0, 0.15, n)
    T = rng.uniform(0.01, 3, n)
    sig = rng.uniform(0.03, 1.2, n)
    q = rng.uniform(0, 0.06, n)
    call, put, d1, d2 = bs(S, K, r, T, sig, q)
    args = ",".join(col(v) for v in (S, K, r, T, sig, q))
    cmp_arr("bls_existing", "blsprice", f"[c,p]=blsprice({args});",
            "c", call.reshape(-1, 1))
    cmp_arr("bls_existing", "blsprice put",
            f"[c,p]=blsprice({args});", "p", put.reshape(-1, 1))
    pdf = norm.pdf(d1)
    greeks = {
        "blsdelta": (np.exp(-q * T) * norm.cdf(d1),
                     -np.exp(-q * T) * norm.cdf(-d1)),
        "blsgamma": (np.exp(-q * T) * pdf / (S * sig * np.sqrt(T)),) * 2,
        "blsvega": (S * np.exp(-q * T) * pdf * np.sqrt(T),) * 2,
        "blstheta": (
            -S * np.exp(-q * T) * pdf * sig / (2 * np.sqrt(T))
            - r * K * np.exp(-r * T) * norm.cdf(d2)
            + q * S * np.exp(-q * T) * norm.cdf(d1),
            -S * np.exp(-q * T) * pdf * sig / (2 * np.sqrt(T))
            + r * K * np.exp(-r * T) * norm.cdf(-d2)
            - q * S * np.exp(-q * T) * norm.cdf(-d1)),
        "blsrho": (K * T * np.exp(-r * T) * norm.cdf(d2),
                   -K * T * np.exp(-r * T) * norm.cdf(-d2)),
    }
    for name, (gc, gp) in greeks.items():
        cmp_arr("bls_existing", name + " call",
                f"[c,p]={name}({args});", "c", gc.reshape(-1, 1))
        cmp_arr("bls_existing", name + " put",
                f"[c,p]={name}({args});", "p", gp.reshape(-1, 1))
    # documented example + degenerate price cases
    cmp_arr("bls_existing", "doc example",
            "[c,p]=blsprice(100,95,0.1,0.25,0.5);", "c",
            [[13.6952727381466]])
    cmp_arr("bls_existing", "T=0 intrinsic",
            "[c,p]=blsprice(110,100,0.05,0,0.3);x=[c p];", "x",
            [[10.0, 0.0]])
    cmp_arr("bls_existing", "sigma=0 forward intrinsic",
            "[c,p]=blsprice(110,100,0.05,1,0);x=[c p];", "x",
            [[110 - 100 * math.exp(-0.05), 0.0]])


def sec_blsimpv_lambda(rng):
    n = 36
    S = rng.uniform(10, 300, n)
    K = S * rng.uniform(0.6, 1.6, n)
    r = rng.uniform(0, 0.12, n)
    T = rng.uniform(0.05, 2.5, n)
    sig = rng.uniform(0.05, 0.9, n)
    q = rng.uniform(0, 0.05, n)
    call, put, d1, _ = bs(S, K, r, T, sig, q)
    base = ",".join(col(v) for v in (S, K, r, T))
    cmp_arr("blsimpv", "call roundtrip",
            f"x=blsimpv({base},{col(call)},'Yield',{col(q)});",
            "x", sig.reshape(-1, 1), tol=1e-6)
    cmp_arr("blsimpv", "put roundtrip",
            f"x=blsimpv({base},{col(put)},'Yield',{col(q)},"
            f"'Class',false);", "x", sig.reshape(-1, 1), tol=1e-6)
    cmp_arr("blsimpv", "legacy positional",
            f"x=blsimpv({S[0]!r},{K[0]!r},{r[0]!r},{T[0]!r},"
            f"{call[0]!r},10,{q[0]!r},1e-10,{{'call'}});",
            "x", [[sig[0]]], tol=1e-7)
    # outside no-arbitrage band -> NaN; above Limit -> NaN
    cmp_arr("blsimpv", "below intrinsic NaN",
            "x=blsimpv(455,385,0.1,7.420091324200912e-04,67,"
            "'Class',{'Call'},'Limit',100);", "x", [[np.nan]])
    cmp_arr("blsimpv", "above max NaN",
            "x=blsimpv(100,100,0.05,1,101);", "x", [[np.nan]])
    cmp_arr("blsimpv", "limit caps",
            f"x=blsimpv({S[1]!r},{K[1]!r},{r[1]!r},{T[1]!r},"
            f"{call[1]!r},'Yield',{q[1]!r},'Limit',"
            f"{sig[1] / 2!r});", "x", [[np.nan]])
    # lambda
    args = ",".join(col(v) for v in (S, K, r, T, sig, q))
    dc = np.exp(-q * T) * norm.cdf(d1)
    dp = -np.exp(-q * T) * norm.cdf(-d1)
    cmp_arr("blslambda", "call elasticity",
            f"[c,p]=blslambda({args});", "c",
            (dc * S / call).reshape(-1, 1))
    cmp_arr("blslambda", "put elasticity",
            f"[c,p]=blslambda({args});", "p",
            (dp * S / put).reshape(-1, 1))


def sec_binprice(rng):
    # documented example, exact matrices
    A = [[52.0000, 58.1367, 65.0226, 72.7494, 79.3515, 89.0642],
         [0, 46.5642, 52.0336, 58.1706, 62.9882, 70.6980],
         [0, 0, 41.7231, 46.5981, 49.9992, 56.1192],
         [0, 0, 0, 37.4120, 39.6887, 44.5467],
         [0, 0, 0, 0, 31.5044, 35.3606],
         [0, 0, 0, 0, 0, 28.0688]]
    V = [[4.4404, 2.1627, 0.6361, 0, 0, 0],
         [0, 6.8611, 3.7715, 1.3018, 0, 0],
         [0, 0, 10.1591, 6.3785, 2.6645, 0],
         [0, 0, 0, 14.2245, 10.3113, 5.4533],
         [0, 0, 0, 0, 18.4956, 14.6394],
         [0, 0, 0, 0, 0, 21.9312]]
    src = "[a,v]=binprice(52,50,0.1,5/12,1/12,0.4,0,0,2.06,3.5);"
    cmp_arr("binprice", "doc asset tree", src, "a", A, tol=2e-4)
    cmp_arr("binprice", "doc option tree", src, "v", V, tol=2e-4)

    def ref(S, K, r, T, inc, sig, flag, q=0.0, divs=(), exs=()):
        n = max(1, int(round(T / inc)))
        dt = T / n
        u = math.exp(sig * math.sqrt(dt))
        d = 1 / u
        p = (math.exp((r - q) * dt) - d) / (u - d)

        def pvdiv(step):
            return sum(dv * math.exp(-r * (ex - step) * dt)
                       for dv, ex in zip(divs, exs) if step < ex)
        s_star = S - pvdiv(0)

        @lru_cache(maxsize=None)
        def node(step, downs):
            spot = s_star * u ** (step - downs) * d ** downs \
                + pvdiv(step)
            if step == n:
                val = max(spot - K, 0) if flag else max(K - spot, 0)
            else:
                cont = math.exp(-r * dt) * (
                    p * node(step + 1, downs)[1]
                    + (1 - p) * node(step + 1, downs + 1)[1])
                exer = max(spot - K, 0) if flag \
                    else max(K - spot, 0)
                val = max(exer, cont)
            return spot, val
        A = np.zeros((n + 1, n + 1))
        V = np.zeros((n + 1, n + 1))
        for j in range(n + 1):
            for i in range(j + 1):
                A[i, j], V[i, j] = node(j, i)
        return A, V

    for trial in range(10):
        S = float(rng.uniform(20, 200))
        K = S * float(rng.uniform(0.7, 1.4))
        r = float(rng.uniform(0, 0.12))
        T = float(rng.uniform(0.1, 2))
        steps = int(rng.integers(1, 25))
        inc = T / steps * float(rng.uniform(0.8, 1.25))
        sig = float(rng.uniform(0.05, 0.8))
        flag = int(rng.integers(0, 2))
        kind = trial % 3
        if kind == 0:
            src = (f"[a,v]=binprice({S!r},{K!r},{r!r},{T!r},"
                   f"{inc!r},{sig!r},{flag});")
            A, V = ref(S, K, r, T, inc, sig, flag)
        elif kind == 1:
            q = float(rng.uniform(0, 0.08))
            src = (f"[a,v]=binprice({S!r},{K!r},{r!r},{T!r},"
                   f"{inc!r},{sig!r},{flag},{q!r});")
            A, V = ref(S, K, r, T, inc, sig, flag, q=q)
        else:
            divs = [float(rng.uniform(0.5, 4)),
                    float(rng.uniform(0.5, 4))]
            exs = [steps * 0.3, steps * 0.7]
            src = (f"[a,v]=binprice({S!r},{K!r},{r!r},{T!r},"
                   f"{inc!r},{sig!r},{flag},0,"
                   f"{lit(divs)},{lit(exs)});")
            A, V = ref(S, K, r, T, inc, sig, flag,
                       divs=divs, exs=exs)
        cmp_arr("binprice", f"tree {trial} asset", src, "a", A)
        cmp_arr("binprice", f"tree {trial} value", src, "v", V)


def bond_cases(rng, count):
    cases = []
    for _ in range(count):
        settle = rand_date(rng, 1998, 2028)
        years = float(rng.uniform(0.2, 25))
        maturity = settle + datetime.timedelta(
            days=int(years * 365.25))
        period = int(rng.choice([1, 2, 3, 4, 6, 12]))
        basis = int(rng.choice([0, 1, 2, 3, 4, 5, 6]))
        coupon = float(rng.uniform(0, 0.12))
        yld = float(rng.uniform(-0.01, 0.15))
        cases.append((yld, coupon, settle, maturity, period,
                      basis))
    return cases


def sec_bond_existing(rng):
    for i, (yld, coupon, settle, maturity, period, basis) \
            in enumerate(bond_cases(rng, 14)):
        ref = bond_ref(yld, coupon, settle, maturity, period,
                       basis)
        src = (f"[p,a]=bndprice({yld!r},{coupon!r},"
               f"{datenum(settle)!r},{datenum(maturity)!r},"
               f"{period},{basis});x=[p a];")
        cmp_arr("bond_existing", f"bndprice {i}", src, "x",
                [[ref["clean"], ref["accrued"]]])
        src = (f"x=bndyield({ref['clean']!r},{coupon!r},"
               f"{datenum(settle)!r},{datenum(maturity)!r},"
               f"{period},{basis});")
        cmp_arr("bond_existing", f"bndyield {i}", src, "x",
                [[yld]], tol=1e-7)
    # documented witness
    cmp_arr("bond_existing", "doc bndprice",
            "[p,a]=bndprice(0.04,0.05,'20-Jan-1997',"
            "'15-Jun-2002',2,0);x=[p a];", "x",
            [[104.8106, 0.4945]], tol=2e-4)


def sec_bond_analytics(rng):
    # documented examples
    src = ("[m,y,p]=bnddury([0.04;0.055;0.06],0.055,"
           "'02-Aug-1999','15-Jun-2004',2,0);x=[m y p];")
    cmp_arr("bond_analytics", "doc bnddury", src, "x",
            [[4.2444, 4.3292, 8.6585],
             [4.1924, 4.3077, 8.6154],
             [4.1751, 4.3004, 8.6007]], tol=2e-4)
    src = ("[y,p]=bndconvy([0.04;0.055;0.06],0.055,"
           "'02-Aug-1999','15-Jun-2004',2,0);x=[y p];")
    cmp_arr("bond_analytics", "doc bndconvy", src, "x",
            [[21.4825, 85.9298], [21.0358, 84.1434],
             [20.8885, 83.5541]], tol=2e-4)
    src = ("[y,p]=bndconvp([106;100;98],0.055,"
           "'02-Aug-1999','15-Jun-2004',2,0);x=[y p];")
    cmp_arr("bond_analytics", "doc bndconvp", src, "x",
            [[21.4447, 85.7788], [21.0363, 84.1454],
             [20.8951, 83.5803]], tol=2e-4)
    for i, (yld, coupon, settle, maturity, period, basis) \
            in enumerate(bond_cases(rng, 14)):
        ref = bond_ref(yld, coupon, settle, maturity, period,
                       basis)
        common = (f"{coupon!r},{datenum(settle)!r},"
                  f"{datenum(maturity)!r},{period},{basis}")
        cmp_arr("bond_analytics", f"bnddury {i}",
                f"[m,y,p]=bnddury({yld!r},{common});x=[m y p];",
                "x", [[ref["mod"], ref["year"], ref["per"]]])
        cmp_arr("bond_analytics", f"bndconvy {i}",
                f"[y,p]=bndconvy({yld!r},{common});x=[y p];",
                "x", [[ref["yconv"], ref["pconv"]]])
        cmp_arr("bond_analytics", f"bnddurp {i}",
                f"[m,y,p]=bnddurp({ref['clean']!r},{common});"
                f"x=[m y p];", "x",
                [[ref["mod"], ref["year"], ref["per"]]],
                tol=1e-7)
        cmp_arr("bond_analytics", f"bndconvp {i}",
                f"[y,p]=bndconvp({ref['clean']!r},{common});"
                f"x=[y p];", "x",
                [[ref["yconv"], ref["pconv"]]], tol=1e-7)
    # name-value + Face/CompoundingFrequency/DiscountBasis
    settle = datetime.date(2020, 3, 15)
    maturity = datetime.date(2030, 9, 15)
    ref = bond_ref(0.05, 0.04, settle, maturity, 4, 1,
                   face=1000.0, freq=4, disc_basis=1)
    src = ("[m,y,p]=bnddury(0.05,0.04,'15-Mar-2020',"
           "'15-Sep-2030','Period',4,'Basis',1,'Face',1000,"
           "'CompoundingFrequency',4,'DiscountBasis',1);"
           "x=[m y p];")
    cmp_arr("bond_analytics", "name-value dur", src, "x",
            [[ref["mod"], ref["year"], ref["per"]]])


def sec_cf_new(rng):
    cmp_arr("cf_new", "doc cfdur",
            "[d,m]=cfdur([2.5 2.5 2.5 2.5 2.5 2.5 2.5 2.5 2.5 "
            "102.5],0.025);x=[d m];", "x",
            [[8.9709, 8.7521]], tol=2e-4)
    cmp_arr("cf_new", "doc cfconv",
            "x=cfconv([2.5 2.5 2.5 2.5 2.5 2.5 2.5 2.5 2.5 "
            "102.5],0.025);", "x", [[90.4493]], tol=2e-4)
    for trial in range(10):
        nper = int(rng.integers(1, 30))
        cf = rng.uniform(-5, 20, nper)
        cf[-1] += rng.uniform(50, 150)
        y = float(rng.uniform(-0.02, 0.2))
        t = np.arange(1, nper + 1)
        pv = cf / (1 + y) ** t
        dur = float((t * pv).sum() / pv.sum())
        conv = float((t * (t + 1) * pv).sum() / pv.sum()
                     / (1 + y) ** 2)
        cmp_arr("cf_new", f"cfdur {trial}",
                f"[d,m]=cfdur({lit(cf)},{y!r});x=[d m];", "x",
                [[dur, dur / (1 + y)]])
        cmp_arr("cf_new", f"cfconv {trial}",
                f"x=cfconv({lit(cf)},{y!r});", "x", [[conv]])
    # matrix columns + yield vector
    cf = rng.uniform(1, 10, (6, 3))
    cf[-1] += 100
    ys = rng.uniform(0.01, 0.1, 3)
    t = np.arange(1, 7)
    durs = []
    for j in range(3):
        pv = cf[:, j] / (1 + ys[j]) ** t
        durs.append(float((t * pv).sum() / pv.sum()))
    cmp_arr("cf_new", "cfdur matrix",
            f"[d,m]=cfdur({lit(cf)},{lit(ys)});x=d;", "x",
            [durs])
    # cfport documented example (amounts/dates/TF from cfamounts
    # example values, fed directly)
    settle = datenum(datetime.date(1999, 8, 3))
    amt = [[-1.8, 2, 2, 2, 102],
           [-0.6694, 2.5, 2.5, 102.5, np.nan]]
    # dates: bond1 period3 mat15Aug2000, bond2 period2 15Dec2000
    d1 = [settle] + [datenum(d) for d in
                     (datetime.date(1999, 8, 15),
                      datetime.date(1999, 12, 15),
                      datetime.date(2000, 4, 15),
                      datetime.date(2000, 8, 15))]
    d2 = [settle] + [datenum(d) for d in
                     (datetime.date(1999, 12, 15),
                      datetime.date(2000, 6, 15),
                      datetime.date(2000, 12, 15))]
    dates = [d1, d2 + [np.nan]]
    tf = [[0, 0.0663, 0.7322, 1.3989, 2.0663],
          [0, 0.7322, 1.7322, 2.7322, np.nan]]
    src = (f"[b,ad,at,ib]=cfport({lit(amt)},{lit(dates)},"
           f"{lit(tf)});")
    cmp_arr("cf_new", "cfport bond-date", src, "b",
            [[-1.8, 2, 2, 2, 0, 102, 0],
             [-0.6694, 0, 2.5, 0, 2.5, 0, 102.5]])
    all_dates = sorted(set(d1 + d2))
    cmp_arr("cf_new", "cfport all dates", src, "ad",
            np.array(all_dates).reshape(-1, 1))
    cmp_arr("cf_new", "cfport ind", src, "ib",
            [[1, 2, 3, 4, 6],
             [1, 3, 5, 7, np.nan]])
    cmp_arr("cf_new", "cfport all TF", src, "at",
            np.array([0, 0.0663, 0.7322, 1.3989, 1.7322,
                      2.0663, 2.7322]).reshape(-1, 1), tol=1e-9)
    # without TFactors: AllTF = days from first date
    src2 = f"[b,ad,at,ib]=cfport({lit(amt)},{lit(dates)});"
    cmp_arr("cf_new", "cfport TF days", src2, "at",
            np.array([d - all_dates[0]
                      for d in all_dates]).reshape(-1, 1))


def tmfactor_ref(settle, maturity):
    """Semiannual quasi-coupon time factor (SIA actual/actual).

    Quasi-coupon dates step back six months from Maturity; the
    factor is the number of whole semiannual periods from the
    first quasi date after Settle to Maturity plus the actual
    fraction of the quasi period containing Settle that remains
    after Settle.  This reproduces the documented cfprice
    example (Settle 01-Jul-2003, cash flows 15-Jul-2004/05/06,
    Yield 0.05 -> 28.4999, 36.1689, 25.8195 for amounts
    30/40/30 as separate instruments).
    """
    prev, future = schedule(settle, maturity, 2, 1)
    nxt = future[0]
    return (len(future) - 1
            + (nxt - settle).days / (nxt - prev).days)


def sec_cf_existing(rng):
    # cfprice/cfyield: Price = sum CF/(1+Yield/2)^TF with TF the
    # semiannual quasi-coupon time factor above (Basis 0).
    cmp_arr("cf_existing", "doc cfprice",
            "x=cfprice([30;40;30],[datenum('15-Jul-2004');"
            "datenum('15-Jul-2005');datenum('15-Jul-2006')],"
            "0.05,datenum('01-Jul-2003'));",
            "x", [[28.4999], [36.1689], [25.8195]], tol=2e-4)
    for trial in range(8):
        settle = rand_date(rng, 2000, 2025)
        ncf = int(rng.integers(1, 8))
        offs = np.sort(rng.integers(30, 3000, ncf))
        dates = [settle + datetime.timedelta(days=int(o))
                 for o in offs]
        amt = rng.uniform(1, 110, ncf)
        y = float(rng.uniform(0.001, 0.12))
        price = sum(a / (1 + y / 2) ** tmfactor_ref(settle, d)
                    for a, d in zip(amt, dates))
        dnums = [datenum(d) for d in dates]
        cmp_arr("cf_existing", f"cfprice {trial}",
                f"x=cfprice({lit(amt)},{lit(dnums)},{y!r},"
                f"{datenum(settle)!r});", "x", [[price]])
        cmp_arr("cf_existing", f"cfyield {trial}",
                f"x=cfyield({lit(amt)},{lit(dnums)},{price!r},"
                f"{datenum(settle)!r});", "x", [[y]], tol=1e-7)


def sec_tbill(rng):
    # documented examples
    cmp_arr("tbill", "doc tbillyield",
            "[m,b,d]=tbillyield(98.75,'01-Oct-2002',"
            "'31-Mar-2003');x=[m b d];", "x",
            [[0.0252, 0.0255, 0.0249]], tol=2e-4)
    cmp_arr("tbill", "doc tbillprice BEY",
            "x=tbillprice(0.045,'01-Oct-2002','31-Mar-2003',2);",
            "x", [[97.8172]], tol=2e-4)
    cmp_arr("tbill", "doc tbillrepo",
            "x=tbillrepo(0.0149,0.0161,'26-Sep-2002',"
            "'26-Oct-2002','26-Dec-2002');", "x",
            [[0.0167]], tol=2e-4)
    cmp_arr("tbill", "doc tbillval01",
            "[a,b,c]=tbillval01('01-Mar-2003','30-Jun-2003');"
            "x=[a b c];", "x", [[0.0034, 0.0034, 0.0033]],
            tol=2e-4)
    for trial in range(16):
        settle = rand_date(rng, 2000, 2030)
        dsm = int(rng.choice([7, 28, 91, 121, 181, 182, 183,
                              270, 364]))
        maturity = settle + datetime.timedelta(days=dsm)
        rate = float(rng.uniform(0.001, 0.09))
        typ = int(rng.integers(1, 4))
        price = tbill_price_ref(rate, dsm, typ)
        cmp_arr("tbill", f"tbillprice {trial}",
                f"x=tbillprice({rate!r},{datenum(settle)!r},"
                f"{datenum(maturity)!r},{typ});", "x", [[price]])
        mmy, bey, disc = tbill_ref(price, dsm)
        cmp_arr("tbill", f"tbillyield {trial}",
                f"[m,b,d]=tbillyield({price!r},"
                f"{datenum(settle)!r},{datenum(maturity)!r});"
                f"x=[m b d];", "x", [[mmy, bey, disc]])
        cmp_arr("tbill", f"disc2yield {trial}",
                f"[b,m]=tbilldisc2yield({disc!r},"
                f"{datenum(settle)!r},{datenum(maturity)!r});"
                f"x=[b m];", "x", [[bey, mmy]])
        cmp_arr("tbill", f"yield2disc MMY {trial}",
                f"x=tbillyield2disc({mmy!r},"
                f"{datenum(settle)!r},{datenum(maturity)!r},1);",
                "x", [[disc]])
        cmp_arr("tbill", f"yield2disc BEY {trial}",
                f"x=tbillyield2disc({bey!r},"
                f"{datenum(settle)!r},{datenum(maturity)!r},2);",
                "x", [[disc]])
        cmp_arr("tbill", f"val01 {trial}",
                f"[a,b,c]=tbillval01({datenum(settle)!r},"
                f"{datenum(maturity)!r});x=[a b c];", "x",
                [[100 * 1e-4 * dsm / 360,
                  100 * 1e-4 * dsm / 360,
                  100 * 1e-4 * dsm / 365]])
    # repo random
    for trial in range(6):
        purchase = rand_date(rng, 2000, 2030)
        hold = int(rng.integers(1, 60))
        sale = purchase + datetime.timedelta(days=hold)
        maturity = sale + datetime.timedelta(
            days=int(rng.integers(7, 300)))
        repo = float(rng.uniform(0.001, 0.08))
        d0 = float(rng.uniform(0.001, 0.08))
        p_buy = 100 * (1 - d0 * (maturity - purchase).days / 360)
        p_sale = p_buy * (1 + repo * hold / 360)
        d_be = (100 - p_sale) / 100 * 360 \
            / (maturity - sale).days
        cmp_arr("tbill", f"repo {trial}",
                f"x=tbillrepo({repo!r},{d0!r},"
                f"{datenum(purchase)!r},{datenum(sale)!r},"
                f"{datenum(maturity)!r});", "x", [[d_be]])


def sec_disc_rate(rng):
    # documented example
    cmp_arr("disc_rate", "doc rate2disc",
            "x=rate2disc(2,[0.05;0.06;0.065],[1;2;4]);", "x",
            [[0.9756], [0.9426], [0.8799]], tol=2e-4)
    cmp_arr("disc_rate", "doc disc2rate",
            "x=disc2rate(2,[0.9756;0.9426;0.8799],[1;2;4]);",
            "x", [[0.05], [0.06], [0.065]], tol=2e-3)
    for trial in range(14):
        comp = int(rng.choice([-1, 0, 1, 2, 3, 4, 6, 12, 365]))
        npts = int(rng.integers(1, 6))
        rates = rng.uniform(-0.01, 0.12, (npts, 2))
        if comp == 365:
            ends = np.sort(rng.uniform(10, 1500, npts))
            starts = ends * rng.uniform(0, 0.5, npts)
            dt = ends - starts
            disc = (1 + rates / 365) ** (-dt.reshape(-1, 1))
        elif comp == -1:
            ends = np.sort(rng.uniform(0.1, 10, npts))
            starts = ends * rng.uniform(0, 0.5, npts)
            disc = np.exp(-(ends - starts).reshape(-1, 1) * rates)
        elif comp == 0:
            ends = np.sort(rng.uniform(0.1, 10, npts))
            starts = ends * rng.uniform(0, 0.5, npts)
            disc = 1 / (1 + rates * (ends - starts).reshape(-1, 1))
        else:
            ends = np.sort(rng.uniform(0.5, 40, npts))
            starts = ends * rng.uniform(0, 0.5, npts)
            disc = (1 + rates / comp) \
                ** (-(ends - starts).reshape(-1, 1))
        cmp_arr("disc_rate", f"rate2disc {trial}",
                f"x=rate2disc({comp},{lit(rates)},"
                f"{col(ends)},{col(starts)});", "x", disc)
        cmp_arr("disc_rate", f"disc2rate {trial}",
                f"x=disc2rate({comp},{lit(disc)},"
                f"{col(ends)},{col(starts)});", "x", rates,
                tol=1e-7)
    # date form: semiannual quasi-coupon TF, T=TF/2*F
    settle = datetime.date(1997, 4, 15)
    ends_d = [datetime.date(1997, 10, 15),
              datetime.date(1998, 4, 15),
              datetime.date(1999, 4, 15)]
    rates = np.array([0.05, 0.06, 0.065])
    disc = (1 + rates / 2) ** (-np.array([1.0, 2.0, 4.0]))
    src = (f"[x,et,st]=rate2disc(2,{col(rates)},"
           f"{col([datenum(d) for d in ends_d])},[],"
           f"{datenum(settle)!r});")
    cmp_arr("disc_rate", "date form disc", src, "x",
            disc.reshape(-1, 1))
    cmp_arr("disc_rate", "date form end times", src, "et",
            [[1.0], [2.0], [4.0]])
    cmp_arr("disc_rate", "date form start times", src, "st",
            [[0.0], [0.0], [0.0]])


def sec_coupon(rng):
    # documented cpndaten example (EndMonthRule default 1)
    cmp_arr("coupon", "doc cpndaten eom",
            "x=cpndaten('30-May-1997','30-Nov-2002');", "x",
            [[datenum(datetime.date(1997, 5, 31))]])
    cmp_arr("coupon", "doc cpndaten 2",
            "x=cpndaten('10-Dec-1997','10-Jun-2004');", "x",
            [[datenum(datetime.date(1998, 6, 10))]])
    for trial in range(16):
        settle = rand_date(rng, 1998, 2028)
        maturity = settle + datetime.timedelta(
            days=int(rng.uniform(30, 9000)))
        period = int(rng.choice([1, 2, 3, 4, 6, 12]))
        basis = int(rng.choice([0, 1, 2, 3, 4, 5, 6]))
        eom = int(rng.integers(0, 2))
        prev, future = schedule(settle, maturity, period, eom)
        nxt = future[0]
        common = (f"{datenum(settle)!r},{datenum(maturity)!r},"
                  f"{period},{basis},{eom}")
        cmp_arr("coupon", f"cpndaten {trial}",
                f"x=cpndaten({common});", "x",
                [[datenum(nxt)]])
        cmp_arr("coupon", f"cpndatep {trial}",
                f"x=cpndatep({common});", "x",
                [[datenum(prev)]])
        cmp_arr("coupon", f"cpndatenq {trial}",
                f"x=cpndatenq({common});", "x",
                [[datenum(nxt)]])
        cmp_arr("coupon", f"cpndatepq {trial}",
                f"x=cpndatepq({common});", "x",
                [[datenum(prev)]])
        cmp_arr("coupon", f"cpncount {trial}",
                f"x=cpncount({common});", "x",
                [[float(len(future))]])

        def counted(d1, d2):
            if basis in (1, 4):
                return days360_us(d1, d2)
            if basis in (5, 6):
                return days360_eu(d1, d2)
            return (d2 - d1).days
        cmp_arr("coupon", f"cpndaysn {trial}",
                f"x=cpndaysn({common});", "x",
                [[float(counted(settle, nxt))]])
        cmp_arr("coupon", f"cpndaysp {trial}",
                f"x=cpndaysp({common});", "x",
                [[float(counted(prev, settle))]])
        cmp_arr("coupon", f"cpnpersz {trial}",
                f"x=cpnpersz({common});", "x",
                [[float(counted(prev, nxt))]])


def sec_daycount(rng):
    for trial in range(12):
        d1 = rand_date(rng, 1995, 2030)
        d2 = d1 + datetime.timedelta(
            days=int(rng.integers(0, 4000)))
        cmp_arr("daycount", f"daysact {trial}",
                f"x=daysact({datenum(d1)!r},{datenum(d2)!r});",
                "x", [[float((d2 - d1).days)]])
        cmp_arr("daycount", f"days360 us {trial}",
                f"x=days360({datenum(d1)!r},{datenum(d2)!r},0);",
                "x", [[float(days360_us(d1, d2))]])
        cmp_arr("daycount", f"days360 eu {trial}",
                f"x=days360({datenum(d1)!r},{datenum(d2)!r},1);",
                "x", [[float(days360_eu(d1, d2))]])
        for basis, exp in ((0, (d2 - d1).days),
                           (1, days360_us(d1, d2)),
                           (4, days360_us(d1, d2)),
                           (5, days360_eu(d1, d2)),
                           (6, days360_eu(d1, d2)),
                           (2, (d2 - d1).days),
                           (3, (d2 - d1).days)):
            cmp_arr("daycount", f"daysdif {trial} b{basis}",
                    f"x=daysdif({datenum(d1)!r},"
                    f"{datenum(d2)!r},{basis});", "x",
                    [[float(exp)]])
        # yearfrac bases (house documented formulas)
        denom = (add_months(d1, 12) - d1).days
        yf = {0: (d2 - d1).days / denom,
              2: (d2 - d1).days / 360,
              3: (d2 - d1).days / 365}
        for basis, exp in yf.items():
            cmp_arr("daycount", f"yearfrac {trial} b{basis}",
                    f"x=yearfrac({datenum(d1)!r},"
                    f"{datenum(d2)!r},{basis});", "x", [[exp]])
    # leap-year edges
    cmp_arr("daycount", "leap daysact",
            "x=daysact('28-Feb-2024','01-Mar-2024');", "x",
            [[2.0]])
    cmp_arr("daycount", "nonleap daysact",
            "x=daysact('28-Feb-2023','01-Mar-2023');", "x",
            [[1.0]])
    cmp_arr("daycount", "days360 feb us",
            "x=days360('28-Feb-2023','31-Mar-2023',0);", "x",
            [[33.0]])
    cmp_arr("daycount", "days360 feb eu",
            "x=days360('28-Feb-2023','31-Mar-2023',1);", "x",
            [[32.0]])


def sec_invalid(rng):
    bad = [
        "x=blsimpv(-100,100,0.05,1,5);",
        "x=blsimpv(100,100,-0.05,1,5);",
        "x=blsimpv(100,100,0.05,1,5,'Class',{'straddle'});",
        "x=blsimpv(100,100,0.05,1,5,'Limit',-1);",
        "[c,p]=blslambda(100,100,0.05,1,-0.2);",
        "[a,v]=binprice(52,50,0.1,5/12,1/12,0.4,2);",
        "[a,v]=binprice(52,50,0.1,5/12,0,0.4,0);",
        "[a,v]=binprice(52,50,0.1,5/12,1/12,0.4,0,0.02,2,3);",
        "[m,y,p]=bnddury(0.05,0.05,'01-Jan-2025','01-Jan-2020');",
        "[m,y,p]=bnddury(0.05,0.05,'01-Jan-2020','01-Jan-2025',5);",
        "[y,p]=bndconvy(0.05,0.05,'01-Jan-2020','01-Jan-2025',2,99);",
        "[d,m]=cfdur([1 2 3],-1);",
        "x=cfconv([],0.05);",
        "[b,ad]=cfport([1 2],[730000]);",
        "x=tbillprice(0.05,'01-Jan-2025','01-Jan-2024',3);",
        "x=tbillprice(0.05,'01-Jan-2024','01-Jan-2025',4);",
        "[m,b,d]=tbillyield(-5,'01-Jan-2024','01-Jul-2024');",
        "x=tbillyield2disc(0.05,'01-Jan-2024','01-Jul-2024',3);",
        "x=rate2disc(5,0.05,2);",
        "x=disc2rate(2,-0.5,2);",
        "x=disc2rate(2,0.95,0);",
        "x=cpndaten('01-Jan-2025','01-Jan-2020');",
        "x=cpncount('01-Jan-2020','01-Jan-2025',7);",
        "x=daysdif('01-Jan-2020','01-Jan-2025',99);",
        "x=blsprice(-100,100,0.05,1,0.2);",
        "[p,a]=bndprice(0.05,0.05,'01-Jan-2025','01-Jan-2020');",
    ]
    for i, src in enumerate(bad):
        cmp_invalid("invalid", f"invalid {i} {src[:40]}", src)


def defect_probes():
    """Catalogued defects of existing names: printed, not counted."""
    probes = [
        ("D1 blsprice negative rate (blscheck errors)",
         "[c,p]=blsprice(100,100,-0.05,1,0.2);x=c;"),
        ("D2 bndprice Period 0 zero-coupon",
         "[p,a]=bndprice(0.05,0,'01-Jan-2020','01-Jan-2025',0);x=p;"),
        ("D3 bndprice Basis 8 (ICMA)",
         "[p,a]=bndprice(0.05,0.05,'01-Jan-2020','01-Jan-2025',2,8);x=p;"),
        ("D4 yearfrac Basis 8",
         "x=yearfrac('01-Jan-2020','01-Jul-2020',8);"),
        ("D5 bndprice IssueDate option",
         "[p,a]=bndprice(0.05,0.05,'01-Jan-2020','01-Jan-2025',"
         "'IssueDate','01-Jan-2019');x=p;"),
        ("D6 blsdelta T=0",
         "[c,p]=blsdelta(110,100,0.05,0,0.3);x=c;"),
        ("D7 bndyield long bond raw ZeroDivisionError",
         "x=bndyield(101.49659025461769,0.1013246298395426,"
         "datenum('12-Apr-2025'),datenum('29-Nov-2046'),4,6);"),
        ("D8 cfprice documented example",
         "x=cfprice([30;40;30],[datenum('15-Jul-2004');"
         "datenum('15-Jul-2005');datenum('15-Jul-2006')],"
         "0.05,datenum('01-Jul-2003'));"),
    ]
    for label, src in probes:
        try:
            val = run(src)["x"]
            print(f"  probe {label}: value {np.asarray(val).ravel()}")
        except Exception as e:
            print(f"  probe {label}: {type(e).__name__}: {e}")


def seed_cases(seed):
    rng = np.random.default_rng(seed)
    sec_bls_existing(rng)
    sec_blsimpv_lambda(rng)
    sec_binprice(rng)
    sec_bond_existing(rng)
    sec_bond_analytics(rng)
    sec_cf_new(rng)
    sec_cf_existing(rng)
    sec_tbill(rng)
    sec_disc_rate(rng)
    sec_coupon(rng)
    sec_daycount(rng)
    sec_invalid(rng)


def main():
    for seed in SEEDS:
        seed_cases(seed)
    total = sum(v[1] for v in STATS.values())
    bad = sum(v[2] for v in STATS.values())
    cases = sum(v[0] for v in STATS.values())
    print(f"builtins={len(mr.BUILTINS)} cases={cases} "
          f"elements={total} mismatched={bad}")
    for sec in sorted(STATS):
        c, t, b = STATS[sec]
        print(f"  {sec}: cases={c} elements={t} bad={b}")
    for sec, label, b, t in EXAMPLES:
        print(f"  BAD {sec} {label}: {b}/{t}")
    defect_probes()


if __name__ == "__main__":
    main()
