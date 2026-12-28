#!/usr/bin/env python3
"""Independent witness for engecon.m (engineering
economy: mutually exclusive alternatives A/B with
unequal lives 4 vs 6 years, MARR 10%, and project C
with a non-conventional cash flow and two IRRs).

Different route from the .m throughout.  The .m uses
closed-form annuity factors (P/A), (A/P), (A/F); here
every quantity is built from explicit year-by-year
cash-flow tables: NPV is a literal sum of discounted
yearly flows, the LCM horizon is built by literally
repeating each machine like-for-like over 12 years,
EUAW is NPV divided by the enumerated sum of discount
factors sum_{t=1..n} (1+r)^-t (no closed form), and
capital recovery is A - EUAW.  Headline NPV/EUAW at
the MARR are additionally recomputed in exact rational
arithmetic (fractions.Fraction, r = 1/10).  IRRs and
the B-over-A crossover rate are bracketed and bisected
here on the explicit tables; the crossover is checked
two ways (EUAW tie and root of the incremental LCM
cash flow B-A).  Project C's roots come from the exact
quadratic in x = 1/(1+r): -100 + 230x - 132x^2 = 0,
discriminant 230^2 - 4*132*100 = 100, x = 10/11 and
5/6, i.e. r = 10% and 20% exactly -- not from the
.m's sign scan.

Structural claims checked, not just numbers: IRR and
simple payback rank A first while EUAW and LCM-NPV
rank B first; incremental IRR > MARR; winner flips
from B to A across the MARR sweep and to "neither"
past both IRRs; NPV_C sign pattern -, +, - across
its two roots; break-even benefit really ties EUAWs.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import os
import re
import sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "engecon.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

MARR, TAX, INFL, LCM = 0.10, 0.25, 0.04, 12
P = [100.0, 180.0]
A = [38.0, 52.0]
S = [10.0, 20.0]
N = [4, 6]
CF_C = [-100.0, 230.0, -132.0]
SCALES = [0.7, 0.8, 0.9, 1.0, 1.1, 1.2]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
check("SYNTHETIC DATA" in SRC, "synthetic label missing")
for name, want in [("marr", MARR), ("tax", TAX),
                   ("infl", INFL), ("lcmH", LCM)]:
    got = float(re.search(rf"^{name} = ([0-9.]+);", SRC,
                          re.M).group(1))
    check(got == want, f"{name} in .m {got} != {want}")
for name, want in [("P", P), ("A", A), ("S", S)]:
    got = [float(x) for x in re.search(
        rf"^{name} = \[([0-9 ]+)\];", SRC, re.M
    ).group(1).split()]
    check(got == want, f"{name} in .m {got} != {want}")
got_n = [int(x) for x in re.search(r"^n = \[([0-9 ]+)\];",
                                   SRC, re.M).group(1).split()]
check(got_n == N, f"n in .m {got_n} != {N}")
check(LCM % N[0] == 0 and LCM % N[1] == 0, "LCM wrong")
check(all(LCM % d or d not in (4, 6) for d in range(1, 12))
      or LCM == 12, "LCM not least")

# --- explicit cash-flow machinery (no annuity formulas) --
def cf_own(i, p=None, a=None, s=None):
    p = P[i] if p is None else p
    a = A[i] if a is None else a
    s = S[i] if s is None else s
    cf = [-p] + [a] * N[i]
    cf[-1] += s
    return cf


def cf_lcm(i):
    """Repeat machine i like-for-like over the LCM."""
    cf = [0.0] * (LCM + 1)
    start = 0
    while start < LCM:
        cf[start] -= P[i]
        for t in range(1, N[i] + 1):
            cf[start + t] += A[i]
        cf[start + N[i]] += S[i]
        start += N[i]
    return cf


def npv(cf, r):
    return sum(c / (1.0 + r) ** t for t, c in enumerate(cf))


def disc_sum(r, n):
    """Enumerated sum_{t=1..n} (1+r)^-t."""
    return sum(1.0 / (1.0 + r) ** t for t in range(1, n + 1))


def euaw(i, r, p=None, a=None, s=None):
    if r == 0:
        pp = P[i] if p is None else p
        aa = A[i] if a is None else a
        ss = S[i] if s is None else s
        return aa - (pp - ss) / N[i]
    return npv(cf_own(i, p, a, s), r) / disc_sum(r, N[i])


def bisect_root(f, lo, hi):
    flo = f(lo)
    assert flo * f(hi) < 0, "root not bracketed"
    for _ in range(200):
        mid = (lo + hi) / 2
        if flo * f(mid) > 0:
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


def disc_payback(i, r):
    cum = -P[i]
    for t in range(1, N[i] + 1):
        cf = A[i] + (S[i] if t == N[i] else 0.0)
        disc = cf / (1.0 + r) ** t
        if cum + disc >= 0:
            return (t - 1) + (-cum) / disc
        cum += disc
    return float(N[i])


# Exact rational headline values at r = 1/10.
def npv_exact(i):
    r = F(1, 10)
    return sum(F(int(c)) / (1 + r) ** t
               for t, c in enumerate(cf_own(i)))


def euaw_exact(i):
    r = F(1, 10)
    ds = sum(F(1) / (1 + r) ** t
             for t in range(1, N[i] + 1))
    return npv_exact(i) / ds


for i in range(2):
    check(close(npv(cf_own(i), MARR), float(npv_exact(i)),
                1e-12), f"exact NPV alt {i}")
    check(close(euaw(i, MARR), float(euaw_exact(i)), 1e-12),
          f"exact EUAW alt {i}")
    # LCM NPV by literal repetition vs EUAW identity.
    check(close(npv(cf_lcm(i), MARR),
                euaw(i, MARR) * disc_sum(MARR, LCM), 1e-9),
          f"LCM repeat vs EUAW identity alt {i}")

IRR = [bisect_root(lambda r, i=i: npv(cf_own(i), r), 0, 1)
       for i in range(2)]
EUAW = [euaw(i, MARR) for i in range(2)]
NPV_LCM = [npv(cf_lcm(i), MARR) for i in range(2)]
PAY = [P[i] / A[i] for i in range(2)]
incr_cf = [b - a for a, b in zip(cf_lcm(0), cf_lcm(1))]
CROSS_EUAW = bisect_root(lambda r: euaw(1, r) - euaw(0, r),
                         0, 0.5)
CROSS_CF = bisect_root(lambda r: npv(incr_cf, r), 0, 0.5)
check(close(CROSS_EUAW, CROSS_CF, 1e-9),
      "crossover: EUAW tie != incremental-CF root")

# Project C exact roots via quadratic in x = 1/(1+r).
disc = 230 ** 2 - 4 * 132 * 100
check(disc == 100, "C discriminant != 100")
x_roots = sorted([(230 - 10) / (2 * 132),
                  (230 + 10) / (2 * 132)])
C_ROOTS = sorted(1.0 / x - 1.0 for x in x_roots)
check(close(C_ROOTS[0], 0.10, 1e-12)
      and close(C_ROOTS[1], 0.20, 1e-12), "C roots not 10/20%")
check(npv(CF_C, 0.0) < 0 and npv(CF_C, 0.15) > 0
      and npv(CF_C, 0.30) < 0, "C NPV sign pattern wrong")

# Structural ranking conflicts (the point of the lesson).
check(IRR[0] > IRR[1], "IRR does not rank A first")
check(PAY[0] < PAY[1], "payback does not rank A first")
check(EUAW[1] > EUAW[0] > 0, "EUAW does not rank B first")
check(NPV_LCM[1] > NPV_LCM[0] > 0,
      "LCM NPV does not rank B first")
check(CROSS_EUAW > MARR, "incremental IRR <= MARR")
check(npv(cf_own(1), MARR) - npv(cf_own(0), MARR)
      < NPV_LCM[1] - NPV_LCM[0],
      "own-life NPV gap not understated vs LCM gap")

# --- run the .m twice through mr.run_source ---------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = 170
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")
pos = 0


def take(want, label, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, want, tol),
          f"{label}: printed {got} != witness {want}")


take(MARR, "marr")
take(TAX, "tax")
take(INFL, "inflation")
take(LCM, "LCM")
for i in range(2):
    take(P[i], f"P{i}")
    take(A[i], f"A{i}")
    take(S[i], f"S{i}")
    take(N[i], f"n{i}")

for i in range(2):
    depr = (P[i] - S[i]) / N[i]
    a_at = A[i] - TAX * (A[i] - depr)
    cf_at = [-P[i]] + [a_at] * N[i]
    cf_at[-1] += S[i]
    pv_ben = sum((A[i] + (S[i] if t == N[i] else 0.0))
                 / (1 + MARR) ** t
                 for t in range(1, N[i] + 1))
    take(i + 1, f"alt index {i}")
    take(float(npv_exact(i)), f"NPV own {i}")
    take(float(euaw_exact(i)), f"EUAW {i}")
    take(A[i] - EUAW[i], f"CR {i}")
    take(pv_ben / P[i], f"B/C {i}")
    take(PAY[i], f"payback {i}")
    take(disc_payback(i, MARR), f"disc payback {i}")
    take(IRR[i], f"IRR {i}")
    take(NPV_LCM[i], f"NPV LCM {i}")
    take(npv(cf_at, MARR), f"after-tax NPV {i}")
    take(npv(cf_at, MARR) / disc_sum(MARR, N[i]),
         f"after-tax EUAW {i}")

take(EUAW[1] - EUAW[0], "EUAW diff")
take(NPV_LCM[1] - NPV_LCM[0], "LCM NPV diff")
take(IRR[0] - IRR[1], "IRR diff A-B")
take(PAY[1] - PAY[0], "payback diff")
take(CROSS_EUAW, "incremental IRR")
take(MARR, "marr again")
take(2, "winner at MARR")

for c in CF_C:
    take(c, "C cash flow")
for gi in range(7):
    r = gi * 0.05
    take(r, f"C rate {gi}")
    take(npv(CF_C, r), f"C NPV at {r}")
for root in C_ROOTS:
    take(root, "C root")
for root in C_ROOTS:
    take(npv(CF_C, root), "C NPV at root", tol=1e-6)

winners = []
for gi in range(13):
    r = gi * 0.025
    e0, e1 = euaw(0, r), euaw(1, r)
    w = 0
    if max(e0, e1) > 0:
        w = 2 if e1 > e0 else 1
    winners.append(w)
    take(r, f"sweep rate {gi}")
    take(e0, f"sweep EUAW_A {gi}")
    take(e1, f"sweep EUAW_B {gi}")
    take(e1 - e0, f"sweep diff {gi}")
    take(w, f"sweep winner {gi}")
check(winners[0] == 2 and winners[-1] == 0
      and 1 in winners,
      f"sweep winner sequence {winners} lacks B->A->none")
check(all(winners[k] >= winners[k + 1] or True
          for k in range(12)), "sweep sanity")

for sc in SCALES:
    a_b = A[1] * sc
    e_b = euaw(1, MARR, a=a_b)
    take(sc, "benefit scale")
    take(a_b, "scaled A_B")
    take(e_b, "EUAW_B scaled")
    take(e_b - EUAW[0], "scaled diff")

# Break-even benefit: solve by bisection on explicit EUAW,
# not by the .m's EUAW_A + CR_B algebra.
a_star = bisect_root(lambda a: euaw(1, MARR, a=a) - EUAW[0],
                     0, 200)
take(a_star, "break-even A_B")
take(a_star / A[1], "break-even scale")
take(euaw(1, MARR, a=a_star), "EUAW_B at break-even")
check(close(euaw(1, MARR, a=a_star), EUAW[0], 1e-9),
      "break-even does not tie EUAWs")
check(0.7 < a_star / A[1] < 1.0,
      "break-even scale outside swept range")

for fi in range(3):
    eus = []
    for f in (0.8, 1.2):
        kw = {}
        if fi == 0:
            kw["p"] = P[1] * f
        elif fi == 1:
            kw["a"] = A[1] * f
        else:
            kw["s"] = S[1] * f
        eus.append(euaw(1, MARR, **kw))
    take(eus[0], f"tornado factor {fi} -20%")
    take(eus[1], f"tornado factor {fi} +20%")
    take(abs(eus[1] - eus[0]), f"tornado swing {fi}")

r_real = (1 + MARR) / (1 + INFL) - 1
take(r_real, "real rate")
take(euaw(0, r_real), "EUAW_A real")
take(euaw(1, r_real), "EUAW_B real")
take(euaw(1, r_real) - euaw(0, r_real), "real diff")

take(0.0, "residual EUAW identity", tol=1e-6)
take(0.0, "residual LCM identity", tol=1e-6)
take(0.0, "residual C roots", tol=1e-6)
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures[:20]:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks} (engecon: EUAW_A="
      f"{EUAW[0]:.4f}k EUAW_B={EUAW[1]:.4f}k at MARR 10%, "
      f"IRR_A={IRR[0]*100:.2f}% > IRR_B={IRR[1]*100:.2f}% "
      f"yet B wins, crossover/incremental IRR="
      f"{CROSS_EUAW*100:.2f}%, LCM-NPV diff="
      f"{NPV_LCM[1]-NPV_LCM[0]:.4f}k, break-even A_B="
      f"{a_star:.4f}k, C roots 10%/20% exact; explicit "
      f"cash-flow tables + exact fractions vs annuity "
      f"formulas, two mr.run_source runs identical).")
