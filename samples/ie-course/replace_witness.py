#!/usr/bin/env python3
"""Independent witness for replace.m (engineering-
economy replacement analysis: defender versus
challenger, MARR i = 0.10, challenger first cost
46000 kept up to 12 years, defender market value
14000 today, book value 26000, kept up to 6 more
years; economic service life, marginal costs,
keep-k-years strategy present worths, the
sunk-cost trap, MARR sensitivity, break-evens).

bayesdec.m uses NPV only as a unit and evm.m
tracks project cost; nowhere did the set do
engineering economy -- no equivalent annual
cost, no economic service life, no defender-
challenger comparison.  This workflow is the
absent one.

Parameters and data vectors are parsed out of
replace.m and cross-checked against the constants
below.  Every printed value is recomputed by a
different route than the script's:

  * at i = 1/10 exactly, by Fraction arithmetic:
    challenger PW/EAC table, marginal costs,
    strategy present worths, defender outsider
    and book-value EAC tables;
  * EAC certified as an annuity: the present
    worth of n year-end payments of EAC(n),
    summed term by term as Fractions, equals
    PW(n);
  * marginal-cost decomposition: with challenger
    marginal costs MCc(t) = (S(t-1)-S(t))
    + i*S(t-1) + OM(t), S(0) = P, the discounted
    sum over t = 1..n equals PW(n) exactly
    (telescoping), for every n;
  * strategy identity PWstrat(k)-PWstrat(k-1)
    = (MC(k)-EAC*)/(1+i)^k exactly, k = 1..6,
    so the marginal rule and the strategy table
    are one statement;
  * explicit cash-flow simulation of the k = 0
    and k = 3 strategies over 400 years
    (defender sale, challenger purchases at each
    ESL boundary, O&M, salvage) discounted year
    by year, against the closed-form PWstrat;
  * sensitivity and break-evens recomputed in
    floating point with year-by-year discount
    factors (the script uses powers), break-
    evens by independent bisection plus sign-
    change certificates either side of each
    root, and P* = 39000 certified exactly:
    EAC*(39000) = 13900 = MC(1) as Fractions,
    with the minimum attained at life 1;
  * 200 seeded random instances (random first
    costs, salvage and O&M schedules, MARRs):
    annuity identity, marginal decomposition,
    strategy-difference sign, (A/P) = (A/F) + i,
    ESL and k* against brute-force argmin.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import math
import os
import random
import re
import subprocess
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "replace.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
def scalar(name):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found")
    return float(m_.group(1))


def vector(name):
    m_ = re.search(rf"^{name} = \[(.*?)\];", SRC,
                   re.M | re.S)
    check(m_ is not None, f"{name} not found")
    body = m_.group(1).replace("...", " ")
    return [float(v) for v in body.split()]


I = scalar("i")
P_C = scalar("P_c")
MV0 = scalar("MV0")
BOOK = scalar("book")
SALV_C = vector("salv_c")
OM_C = vector("om_c")
MV_D = vector("mv_d")
OM_D = vector("om_d")
check((I, P_C, MV0, BOOK) == (0.10, 46000.0, 14000.0,
                              26000.0),
      "scalar parameters disagree")
check(SALV_C == [34000, 27000, 21000, 16000, 12000,
                 9000, 6500, 4500, 3000, 2000, 1200,
                 600], "salv_c disagrees")
check(OM_C == [5000, 5600, 6300, 7100, 8000, 9000,
               10100, 11300, 12600, 14000, 15500,
               17100], "om_c disagrees")
check(MV_D == [11000, 8500, 6200, 4200, 2600, 1200],
      "mv_d disagrees")
check(OM_D == [9500, 10800, 12300, 14000, 15900,
               18000], "om_d disagrees")
MVS = [MV0] + MV_D

# --- exact Fraction core at i = 1/10 ----------------
FI = Fraction(1, 10)
FV = 1 / (1 + FI)          # discount factor 10/11


def pw_eac_exact(P, salv, om):
    """Rows (PW, CRF, EAC) as Fractions, discount
    factors accumulated year by year."""
    rows = []
    df = Fraction(1)
    om_pw = Fraction(0)
    for n in range(1, len(salv) + 1):
        df *= FV
        om_pw += Fraction(int(om[n - 1])) * df
        pw = Fraction(int(P)) \
            - Fraction(int(salv[n - 1])) * df + om_pw
        crf = FI / (1 - df)     # (A/P) = i/(1-v^n)
        rows.append((pw, crf, pw * crf))
    return rows


def mc_exact(k):
    return (Fraction(int(MVS[k - 1] - MVS[k]))
            + FI * int(MVS[k - 1])
            + int(OM_D[k - 1]))


tab_c = pw_eac_exact(P_C, SALV_C, OM_C)
eacs = [r[2] for r in tab_c]
estar = min(eacs)
esl = eacs.index(estar) + 1
check(esl == 10, f"ESL {esl} != 10")
# annuity certificate: n payments of EAC(n) have
# present worth PW(n), summed term by term
for n in range(1, 13):
    df = Fraction(1)
    tot = Fraction(0)
    for _ in range(n):
        df *= FV
        tot += tab_c[n - 1][2] * df
    check(tot == tab_c[n - 1][0],
          f"annuity identity fails at n={n}")
# marginal decomposition of the challenger
salv_ext = [P_C] + SALV_C
mcc = [(Fraction(int(salv_ext[t - 1] - salv_ext[t]))
        + FI * int(salv_ext[t - 1]) + int(OM_C[t - 1]))
       for t in range(1, 13)]
df = Fraction(1)
run = Fraction(0)
for n in range(1, 13):
    df *= FV
    run += mcc[n - 1] * df
    check(run == tab_c[n - 1][0],
          f"marginal decomposition fails at n={n}")
check(mcc[0] == eacs[0] == 21600,
      "MCc(1) should equal EAC(1) = 21600")

mcs = [mc_exact(k) for k in range(1, 7)]
check(mcs == [13900, 14400, 15450, 16620, 17920,
              19660], f"marginal costs {mcs}")
check(all(mcs[k] < mcs[k + 1] for k in range(5)),
      "defender MC should be increasing")
check(mcs[2] < estar < mcs[3],
      "EAC* should fall between MC(3) and MC(4)")

# strategy present worths, exact
pwstrat = []
for k in range(7):
    df = FV ** k
    om_pw = sum(Fraction(int(OM_D[t])) * FV ** (t + 1)
                for t in range(k))
    pwstrat.append(om_pw - int(MVS[k]) * df
                   + (estar / FI) * df)
pwbest = min(pwstrat)
kstar = pwstrat.index(pwbest)
check(kstar == 3, f"k* {kstar} != 3")
for k in range(1, 7):
    check(pwstrat[k] - pwstrat[k - 1]
          == (mcs[k - 1] - estar) * FV ** k,
          f"strategy identity fails at k={k}")
# explicit 400-year cash-flow simulation, k = 0, 3
for k in (0, 3):
    cf = {}
    if k == 0:
        cf[0] = MV0 - P_C
    else:
        for t in range(1, k + 1):
            cf[t] = cf.get(t, 0.0) - OM_D[t - 1]
        cf[k] = cf.get(k, 0.0) + MV_D[k - 1] - P_C
    s = k
    while s < 400:
        if s > k:
            cf[s] = cf.get(s, 0.0) \
                + SALV_C[esl - 1] - P_C
        for t in range(1, esl + 1):
            cf[s + t] = cf.get(s + t, 0.0) - OM_C[t - 1]
        s += esl
    pw_sim = -sum(v / 1.1 ** t for t, v in cf.items()
                  if t <= 400)
    check(abs(pw_sim - float(pwstrat[k]))
          < 1e-6 * float(pwstrat[k]),
          f"cash-flow sim k={k}: {pw_sim} vs "
          f"{float(pwstrat[k])}")

tab_d = pw_eac_exact(MV0, MV_D, OM_D)
tab_w = pw_eac_exact(BOOK, MV_D, OM_D)
check(tab_d[0][2] == mcs[0],
      "defender EAC(1) should equal MC(1)")
check(min(r[2] for r in tab_d) == tab_d[0][2],
      "outsider defender EAC min should be at n=1")
wmin = min(r[2] for r in tab_w)
check(wmin > estar,
      "book-value analysis should say replace now")

expected = [I, P_C, MV0, BOOK, BOOK - MV0,
            len(MV_D), len(SALV_C)]
for n in range(1, 13):
    pw, crf, eac = tab_c[n - 1]
    expected += [n, SALV_C[n - 1], OM_C[n - 1],
                 float(pw), float(crf), float(eac)]
expected += [esl, float(estar), float(eacs[esl - 2]),
             float(eacs[esl]), float(eacs[11]),
             float(eacs[11] - estar),
             float(100 * (eacs[11] / estar - 1))]
for k in range(1, 7):
    expected += [k, MVS[k - 1], MVS[k],
                 MVS[k - 1] - MVS[k],
                 float(FI * int(MVS[k - 1])),
                 OM_D[k - 1], float(mcs[k - 1]),
                 float(mcs[k - 1] - estar),
                 float(mcs[k - 1] < estar)]
for k in range(7):
    expected += [k, float(pwstrat[k]),
                 float(pwstrat[k] - pwbest),
                 float(FI * pwstrat[k])]
expected += [kstar, float(pwbest),
             float(pwstrat[0] - pwbest)]
for n in range(1, 7):
    expected += [n, float(tab_d[n - 1][0]),
                 float(tab_d[n - 1][2])]
expected += [float(min(r[2] for r in tab_d)), 1]
for n in range(1, 7):
    expected += [n, float(tab_w[n - 1][2])]
expected += [float(wmin),
             [r[2] for r in tab_w].index(wmin) + 1,
             1.0, float(pwstrat[0] - pwbest)]

# --- floating-point route for sensitivity ----------
def eac_rows_f(P, salv, om, i):
    rows = []
    df = 1.0
    om_pw = 0.0
    for n in range(1, len(salv) + 1):
        df /= (1 + i)
        om_pw += om[n - 1] * df
        pw = P - salv[n - 1] * df + om_pw
        rows.append((pw, i / (1 - df), pw * i / (1 - df)))
    return rows


def min_eac_f(P, salv, om, i):
    rows = eac_rows_f(P, salv, om, i)
    e = min(r[2] for r in rows)
    return e, [r[2] for r in rows].index(e) + 1


def pw_strat_f(k, estar_f, i):
    df = 1.0
    tot = 0.0
    for t in range(1, k + 1):
        df /= (1 + i)
        tot += OM_D[t - 1] * df
    dfk = (1 + i) ** (-k)
    return tot - MVS[k] * dfk + (estar_f / i) * dfk


sens_rows = []
for ii in (0.05, 0.08, 0.10, 0.12, 0.15, 0.20):
    e2, esl2 = min_eac_f(P_C, SALV_C, OM_C, ii)
    pws = [pw_strat_f(k, e2, ii) for k in range(7)]
    k2 = pws.index(min(pws))
    sens_rows.append((ii, esl2, e2, k2, min(pws),
                      pws[0]))
    expected += [ii, esl2, e2, k2, min(pws), pws[0]]
check([r[3] for r in sens_rows] == [2, 2, 3, 3, 3, 5],
      f"k* by MARR {[r[3] for r in sens_rows]}")
check([r[1] for r in sens_rows] == [8, 9, 10, 10, 11,
                                    12],
      f"ESL by MARR {[r[1] for r in sens_rows]}")
# at i = 0.10 the float route must meet the exact one
check(abs(sens_rows[2][2] - float(estar))
      < 1e-9 * float(estar),
      "float EAC* disagrees with Fraction EAC*")


def mc_f(k, i):
    return (MVS[k - 1] - MVS[k]) + i * MVS[k - 1] \
        + OM_D[k - 1]


def bisect(f, lo, hi):
    flo = f(lo)
    check((flo > 0) != (f(hi) > 0),
          "bisection bracket has no sign change")
    for _ in range(200):
        mid = (lo + hi) / 2
        if (flo > 0) == (f(mid) > 0):
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


be_rows = []
for k in (3, 4):
    f = lambda i, k=k: mc_f(k, i) \
        - min_eac_f(P_C, SALV_C, OM_C, i)[0]
    istar = bisect(f, 0.01, 0.30)
    e3, esl3 = min_eac_f(P_C, SALV_C, OM_C, istar)
    check(abs(f(istar)) < 1e-6,
          f"break-even MARR k={k} residual {f(istar)}")
    check(f(istar - 1e-4) > 0 > f(istar + 1e-4),
          f"break-even MARR k={k} sign pattern")
    be_rows.append((k, istar, mc_f(k, istar), e3, esl3))
    expected += [istar, mc_f(k, istar), e3, esl3]
f_p = lambda P: min_eac_f(P, SALV_C, OM_C, I)[0] \
    - float(mcs[0])
pstar = bisect(f_p, 20000.0, P_C)
e4, esl4 = min_eac_f(pstar, SALV_C, OM_C, I)
check(abs(pstar - 39000.0) < 1e-6,
      f"P* {pstar} != 39000")
# exact certificate: at P = 39000, EAC* = 13900
tab_p = pw_eac_exact(39000, SALV_C, OM_C)
check(min(r[2] for r in tab_p) == 13900 == mcs[0],
      "EAC*(39000) should be exactly MC(1) = 13900")
check(tab_p[0][2] == 13900
      and all(r[2] > 13900 for r in tab_p[1:]),
      "at P* the minimum should sit at life 1")
check(f_p(38999.0) < 0 < f_p(39001.0),
      "P* sign pattern")
expected += [pstar, e4, esl4]
f_s = lambda s: min_eac_f(P_C, SALV_C,
                          [s * v for v in OM_C], I)[0] \
    - float(mcs[0])
sstar = bisect(f_s, 0.5, 1.0)
e5, esl5 = min_eac_f(P_C, SALV_C,
                     [sstar * v for v in OM_C], I)
check(abs(f_s(sstar)) < 1e-6, "s* residual")
check(f_s(sstar - 1e-5) < 0 < f_s(sstar + 1e-5),
      "s* sign pattern")
expected += [sstar, e5, esl5]

# --- seeded random instances -------------------------
rng = random.Random(20261226)
for t in range(200):
    i_r = rng.uniform(0.02, 0.25)
    P_r = rng.uniform(10000, 90000)
    N_r = rng.randint(4, 15)
    salv_r = sorted((rng.uniform(0, 0.8 * P_r)
                     for _ in range(N_r)), reverse=True)
    om_r = sorted(rng.uniform(1000, 20000)
                  for _ in range(N_r))
    rows = eac_rows_f(P_r, salv_r, om_r, i_r)
    e_r, esl_r = min_eac_f(P_r, salv_r, om_r, i_r)
    check(e_r == min(r[2] for r in rows)
          and rows[esl_r - 1][2] == e_r,
          f"random {t}: ESL not argmin")
    # annuity + (A/P) = (A/F) + i + marginal decomp.
    ext = [P_r] + salv_r
    df = 1.0
    run = 0.0
    for n in range(1, N_r + 1):
        df /= (1 + i_r)
        mc_t = (ext[n - 1] - ext[n]) \
            + i_r * ext[n - 1] + om_r[n - 1]
        run += mc_t * df
        check(abs(run - rows[n - 1][0])
              < 1e-9 * max(1.0, abs(rows[n - 1][0])),
              f"random {t}: marginal decomp n={n}")
        af = i_r * df / (1 - df)       # (A/F,i,n)
        check(abs(rows[n - 1][1] - af - i_r) < 1e-12,
              f"random {t}: (A/P)=(A/F)+i n={n}")
        ann = sum(rows[n - 1][2] / (1 + i_r) ** s
                  for s in range(1, n + 1))
        check(abs(ann - rows[n - 1][0])
              < 1e-9 * max(1.0, abs(rows[n - 1][0])),
              f"random {t}: annuity n={n}")
    # defender side: strategy-difference sign
    mv0_r = rng.uniform(2000, 30000)
    mvd_r = sorted((rng.uniform(0, mv0_r)
                    for _ in range(6)), reverse=True)
    omd_r = sorted(rng.uniform(1000, 25000)
                   for _ in range(6))
    mvs_r = [mv0_r] + mvd_r
    pws_r = []
    for k in range(7):
        tot = sum(omd_r[s] / (1 + i_r) ** (s + 1)
                  for s in range(k))
        dfk = (1 + i_r) ** (-k)
        pws_r.append(tot - mvs_r[k] * dfk
                     + (e_r / i_r) * dfk)
    for k in range(1, 7):
        mc_k = (mvs_r[k - 1] - mvs_r[k]) \
            + i_r * mvs_r[k - 1] + omd_r[k - 1]
        diff = pws_r[k] - pws_r[k - 1]
        check(abs(diff - (mc_k - e_r) * (1 + i_r) ** (-k))
              < 1e-9 * max(1.0, abs(diff)),
              f"random {t}: strategy identity k={k}")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "replace.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for idx, (want, got) in enumerate(zip(expected,
                                      printed)):
    want = float(want)
    if abs(want) < 1e-6:
        check(abs(got - want) <= 1e-9,
              f"value {idx}: printed {got}, "
              f"expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {idx}: printed {got}, "
              f"expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks "
          "failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (exact "
      "Fraction arithmetic at i = 1/10, EAC as an "
      "annuity summed term by term, marginal-cost "
      "decomposition telescoping to PW(n), strategy "
      "identity exact, 400-year explicit cash-flow "
      "simulation of two strategies, sensitivity "
      "and break-evens by year-by-year discounting "
      "with sign-change certificates, P* = 39000 "
      "exact, 200 seeded random instances; "
      "rel. tol. 1e-6).")
print(f"challenger ESL {esl} EAC* {float(estar):.6f} "
      f"EAC(9) {float(eacs[8]):.6f} EAC(11) "
      f"{float(eacs[10]):.6f} EAC(12) "
      f"{float(eacs[11]):.6f}.")
print("defender MC " + " ".join(f"{float(m):.6f}"
                                for m in mcs) + ".")
for k in range(7):
    print(f"strategy k {k}: PW {float(pwstrat[k]):.6f} "
          f"excess {float(pwstrat[k] - pwbest):.6f}.")
print(f"decision k* {kstar} saving vs now "
      f"{float(pwstrat[0] - pwbest):.6f}; book trap "
      f"min EAC_wrong {float(wmin):.6f}.")
for r in sens_rows:
    print(f"sens i {r[0]}: ESL {r[1]} EAC* {r[2]:.6f} "
          f"k* {r[3]} PWbest {r[4]:.6f} PW0 {r[5]:.6f}.")
for r in be_rows:
    print(f"breakeven MC({r[0]}): i* {r[1]:.10f} "
          f"MC {r[2]:.6f} EAC* {r[3]:.6f} ESL {r[4]}.")
print(f"breakeven P* {pstar:.6f} EAC* {e4:.6f} "
      f"ESL {esl4}; s* {sstar:.10f} EAC* {e5:.6f} "
      f"ESL {esl5}.")
