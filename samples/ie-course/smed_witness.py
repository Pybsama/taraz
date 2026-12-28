#!/usr/bin/env python3
"""Independent witness for smed.m (SMED changeover
reduction on a press: 12 timed tasks, internal /
external separation, then EPQ lot sizing with finite
production rate, capacity-feasible minimum lot,
target-lot setup-cost inversion, and investment
appraisal).

Different route from the .m throughout.  The .m
uses the closed-form EPQ optimum
Q* = sqrt(2DA/(h(1-rho))); here the optimum is
re-found three independent ways: brute force over
every integer lot 1..40000, scipy minimize_scalar
on the annual-cost function, and the first-order
condition (setup cost/year = holding cost/year at
the optimum).  NPV is a direct discounted sum, not
the annuity formula; IRR and the setup cost that
would make the weekly lot optimal are brentq roots,
not closed forms.  Task sums, stage sums, policies
and every sweep are re-derived from the raw data
with separate code.

Structural claims checked, not just numbers:
downtime falls 71% but labour only ~49.7% (external
work is still work); the daily lot is capacity-
infeasible before SMED (Qmin = 500 > 480) and
feasible after (Qmin = 145) yet costs ~926% above
optimum; the EOQ lot (finite rate ignored) loses
~34% at rho = 0.8 and ~135% at rho = 0.95; keeping
the old lot after SMED forfeits ~18% against
resizing; a weekly lot would need internal setup
of ~0.53 minutes and a daily lot is impossible at
any internal time because required A (3.456) is
below the fixed-plus-external-labour floor (78);
the investment case collapses at cDown = 0
(NPV < 0) and only turns positive once a press
hour is worth a few hundred.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy.optimize import brentq, minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "smed.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

BI = [28, 32, 22, 18, 30, 38, 26, 16, 34, 20, 12, 24]
AI = [0, 9, 12, 10, 14, 11, 7, 5, 13, 6, 0, 0]
AE = [28, 0, 0, 0, 0, 0, 0, 0, 0, 0, 12, 24]
EXT = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1]
D, P, HLD = 120000.0, 150000.0, 18.0
DAYS, H = 250.0, 6000.0
CDOWN, CLAB, FIXED = 900.0, 45.0, 30.0
INVEST, LIFE, DISC, QTARGET = 60000.0, 5, 0.10, 2400.0

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked ----
check("SYNTHETIC DATA" in SRC, "synthetic label missing")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    return [float(x) for x in m.group(1).split()]


for name, want in [("bI", BI), ("aI", AI), ("aE", AE),
                   ("extFlag", EXT)]:
    got = parse_vec(name)
    check(got == [float(x) for x in want],
          f"{name} in .m {got} != {want}")
for name, want in [("D", D), ("p", P), ("h", HLD),
                   ("days", DAYS), ("H", H),
                   ("cDown", CDOWN), ("cLab", CLAB),
                   ("fixed", FIXED), ("invest", INVEST),
                   ("life", LIFE), ("disc", DISC),
                   ("Qtarget", QTARGET)]:
    got = float(re.search(rf"^{name} = ([0-9.]+);",
                          SRC, re.M).group(1))
    check(got == want, f"{name} in .m {got} != {want}")

# --- independent machinery ----------------------------
sum_bi, sum_ai, sum_ae = sum(BI), sum(AI), sum(AE)
stage1 = sum_bi - sum(BI[i] for i in range(12) if EXT[i])
lab_before, lab_after = sum_bi, sum_ai + sum_ae
check((sum_bi, stage1, sum_ai, sum_ae) == (300, 236, 87, 64),
      "stage sums")
# Externalised tasks: fully out of internal, minutes kept.
for i in range(12):
    if EXT[i]:
        check(AI[i] == 0 and AE[i] == BI[i],
              f"task {i} externalisation")
    else:
        check(AE[i] == 0 and AI[i] < BI[i],
              f"task {i} streamlining")

rho = D / P
prod_hours, slack = H * rho, H * (1 - rho)
daily = D / DAYS


def setup_cost(s_min, lab_min, c_down):
    return FIXED + CLAB * lab_min / 60 + c_down * s_min / 60


def annual(q, a, d=D, h=HLD, r=rho):
    return (d / q) * a + h * (1 - r) * q / 2


def q_star(a, d=D, h=HLD, r=rho):
    return np.sqrt(2 * d * a / (h * (1 - r)))


states = []
for s_min, lab_min in [(sum_bi, lab_before),
                       (sum_ai, lab_after)]:
    a = setup_cost(s_min, lab_min, CDOWN)
    q = q_star(a)
    su = D / q
    sc, hc = su * a, HLD * (1 - rho) * q / 2
    states.append(dict(s=s_min, lab=lab_min, a=a, q=q,
                       su=su, sc=sc, hc=hc, tot=sc + hc,
                       cycle=q / daily,
                       imax=q * (1 - rho),
                       iavg=q * (1 - rho) / 2,
                       flow=q * (1 - rho) / 2 / daily,
                       sh=su * s_min / 60,
                       util=(prod_hours + su * s_min / 60)
                       / H * 100,
                       qmin=D * (s_min / 60) / slack))
    # First-order condition: the two cost halves match.
    check(close(sc, hc, 1e-12), "setup != holding at Q*")
    # Independent optimum 1: integer brute force.
    qs = np.arange(1, 40001, dtype=float)
    costs = (D / qs) * a + HLD * (1 - rho) * qs / 2
    q_int = float(qs[int(np.argmin(costs))])
    check(abs(q_int - q) <= 1.0,
          f"brute-force lot {q_int} vs Q* {q}")
    check(costs.min() >= sc + hc - 1e-6,
          "integer lot beats continuous optimum")
    # Independent optimum 2: scipy scalar minimisation.
    res = minimize_scalar(lambda x: annual(x, a),
                          bounds=(1, 100000),
                          method="bounded",
                          options={"xatol": 1e-9})
    check(abs(res.x - q) < 1e-3,
          f"minimize_scalar {res.x} vs Q* {q}")
    check(close(res.fun, sc + hc, 1e-9),
          "minimize_scalar cost != optimum")

tot0, tot1 = states[0]["tot"], states[1]["tot"]
a0, a1 = states[0]["a"], states[1]["a"]

# Structural claims.
check(close((1 - sum_ai / sum_bi) * 100, 71.0, 1e-12),
      "downtime reduction != 71%")
check(49 < (1 - lab_after / lab_before) * 100 < 50,
      "labour reduction outside (49,50)%")
check(close(states[1]["q"] / states[0]["q"],
            np.sqrt(a1 / a0), 1e-12),
      "lot ratio != sqrt(A ratio)")
check(close(states[0]["qmin"], 500, 1e-12) and daily < 500,
      "daily lot feasible before SMED")
check(close(states[1]["qmin"], 145, 1e-12) and daily >= 145,
      "daily lot infeasible after SMED")

pol_qs = [states[0]["q"], np.sqrt(2 * D * a1 / HLD),
          QTARGET, daily]
pols = []
for q in pol_qs:
    su = D / q
    sc, hc = su * a1, HLD * (1 - rho) * q / 2
    pols.append(dict(q=q, su=su, sc=sc, hc=hc,
                     tot=sc + hc,
                     pen=((sc + hc) / tot1 - 1) * 100,
                     sh=su * sum_ai / 60))
check(18 < pols[0]["pen"] < 18.5,
      f"keep-old-lot penalty {pols[0]['pen']}")
check(34 < pols[1]["pen"] < 34.5,
      f"EOQ-lot penalty {pols[1]['pen']}")
check(116 < pols[2]["pen"] < 117.5,
      f"weekly-lot penalty {pols[2]['pen']}")
check(pols[3]["pen"] > 900,
      f"daily-lot penalty {pols[3]['pen']}")
check(all(p["sh"] <= slack for p in pols),
      "a post-SMED policy breaks capacity")
# Daily lot before SMED would break capacity outright.
check((D / daily) * sum_bi / 60 > slack,
      "daily lot fits capacity before SMED")

# Required setup cost by root-finding, not closed form.
a_req_w = brentq(lambda a: q_star(a) - QTARGET,
                 1e-9, 1e6, xtol=1e-12)
a_floor = FIXED + CLAB * sum_ae / 60
s_req_w = brentq(
    lambda s: setup_cost(s, s + sum_ae, CDOWN) - a_req_w,
    -10, 1000, xtol=1e-12)
a_req_d = brentq(lambda a: q_star(a) - daily,
                 1e-9, 1e6, xtol=1e-12)
check(0 < s_req_w < 1, f"weekly needs {s_req_w} min")
check(a_req_d < a_floor,
      "daily lot possible above the A floor")

# Investment: direct discounted sum and brentq IRR.
saving = tot0 - tot1
npv = -INVEST + sum(saving / (1 + DISC) ** t
                    for t in range(1, LIFE + 1))
ann = sum(1 / (1 + DISC) ** t for t in range(1, LIFE + 1))
irr = brentq(lambda r: -INVEST + sum(
    saving / (1 + r) ** t for t in range(1, LIFE + 1)),
    1e-9, 2.0, xtol=1e-14)
check(npv > 0 and INVEST / saving < LIFE,
      "base investment case should pay")

cd_rows = []
for cd in (0.0, 300.0, 900.0, 1800.0):
    aa0 = setup_cost(sum_bi, lab_before, cd)
    aa1 = setup_cost(sum_ai, lab_after, cd)
    t0 = annual(q_star(aa0), aa0)
    t1 = annual(q_star(aa1), aa1)
    cd_rows.append((cd, aa0, aa1, t0, t1, t0 - t1,
                    -INVEST + (t0 - t1) * ann))
check(cd_rows[0][6] < 0, "NPV at cDown=0 not negative")
check(cd_rows[1][6] > 0, "NPV at cDown=300 not positive")
# Break-even press-hour value sits between 0 and 300.
cd_be = brentq(
    lambda cd: -INVEST + (annual(
        q_star(setup_cost(sum_bi, lab_before, cd)),
        setup_cost(sum_bi, lab_before, cd))
        - annual(q_star(setup_cost(sum_ai, lab_after, cd)),
                 setup_cost(sum_ai, lab_after, cd))) * ann,
    0, 300, xtol=1e-10)
check(200 < cd_be < 300, f"break-even cDown {cd_be}")

scale_rows = [(s, q_star(a1, d=D * s),
               annual(q_star(a1, d=D * s), a1, d=D * s))
              for s in (0.5, 1.0, 2.0)]
h_rows = [(h, q_star(a1, h=h),
           annual(q_star(a1, h=h), a1, h=h))
          for h in (6.0, 18.0, 54.0)]
rho_rows = []
for r in (0.5, 0.8, 0.95):
    q = q_star(a1, r=r)
    t = annual(q, a1, r=r)
    qe = np.sqrt(2 * D * a1 / HLD)
    rho_rows.append((r, q, t,
                     (annual(qe, a1, r=r) / t - 1) * 100))
check(rho_rows[2][3] > 130,
      f"EOQ penalty at rho=0.95 {rho_rows[2][3]}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 210, f"printed {len(v)}, expected 210")
pos = 0


def take(want, label, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, want, tol),
          f"{label}: printed {got} != witness {want}")


take(12, "nTasks")
for i in range(12):
    take(BI[i], f"bI{i}")
    take(AI[i], f"aI{i}")
    take(AE[i], f"aE{i}")
    take(EXT[i], f"ext{i}")
take(sum_bi, "internal before")
take(stage1, "internal after stage 1")
take(sum_ai, "internal after")
take(sum_ae, "external after")
take(lab_before, "labour before")
take(lab_after, "labour after")
take((1 - sum_ai / sum_bi) * 100, "downtime reduction %")
take((1 - lab_after / lab_before) * 100,
     "labour reduction %")
for want, label in [(D, "D"), (P, "p"), (HLD, "h"),
                    (DAYS, "days"), (H, "H"),
                    (CDOWN, "cDown"), (CLAB, "cLab"),
                    (FIXED, "fixed"), (INVEST, "invest"),
                    (LIFE, "life"), (DISC, "disc"),
                    (QTARGET, "Qtarget"), (rho, "rho"),
                    (prod_hours, "production hours"),
                    (slack, "slack hours"),
                    (daily, "daily demand")]:
    take(want, label)
for s, st in enumerate(states):
    take(st["s"], f"state{s} setup min")
    take(st["lab"], f"state{s} labour min")
    take(st["a"], f"state{s} A")
    take(st["q"], f"state{s} Q*")
    take(st["su"], f"state{s} setups")
    take(st["sc"], f"state{s} setup cost")
    take(st["hc"], f"state{s} holding cost")
    take(st["tot"], f"state{s} total")
    take(st["cycle"], f"state{s} cycle days")
    take(st["imax"], f"state{s} Imax")
    take(st["iavg"], f"state{s} Iavg")
    take(st["flow"], f"state{s} flow days")
    take(st["sh"], f"state{s} setup hours")
    take(st["util"], f"state{s} utilisation")
    take(st["qmin"], f"state{s} Qmin")
    take(1 if daily >= st["qmin"] else 0,
         f"state{s} daily feasible")
for k, pol in enumerate(pols):
    take(pol["q"], f"policy{k} Q")
    take(pol["su"], f"policy{k} setups")
    take(pol["sc"], f"policy{k} setup cost")
    take(pol["hc"], f"policy{k} holding cost")
    take(pol["tot"], f"policy{k} total")
    take(pol["pen"], f"policy{k} penalty %")
    take(pol["sh"], f"policy{k} setup hours")
    take(1 if pol["sh"] <= slack else 0,
         f"policy{k} feasible")
take(a_req_w, "A required weekly")
take(a_floor, "A floor")
take(s_req_w, "internal minutes required weekly")
take(a_req_d, "A required daily")
take(1 if a_req_d >= a_floor else 0, "daily possible flag")
take(saving, "annual saving")
take(INVEST / saving, "payback")
take(ann, "annuity factor")
take(npv, "NPV")
take(irr * 100, "IRR %")
for cd, aa0, aa1, t0, t1, sv, nv in cd_rows:
    take(cd, "sweep cDown")
    take(aa0, f"sweep A0 cDown={cd}")
    take(aa1, f"sweep A1 cDown={cd}")
    take(t0, f"sweep total0 cDown={cd}")
    take(t1, f"sweep total1 cDown={cd}")
    take(sv, f"sweep saving cDown={cd}")
    take(nv, f"sweep NPV cDown={cd}")
for s, q, t in scale_rows:
    take(s, "sweep scale")
    take(q, f"sweep Q scale={s}")
    take(t, f"sweep total scale={s}")
for h, q, t in h_rows:
    take(h, "sweep h")
    take(q, f"sweep Q h={h}")
    take(t, f"sweep total h={h}")
for r, q, t, pen in rho_rows:
    take(r, "sweep rho")
    take(q, f"sweep Q rho={r}")
    take(t, f"sweep total rho={r}")
    take(pen, f"sweep EOQ penalty rho={r}")
take(0.0, "residual total before", tol=1e-6)
take(0.0, "residual total after", tol=1e-6)
take(0.0, "residual setups*Q before", tol=1e-6)
take(0.0, "residual setups*Q after", tol=1e-6)
take(0.0, "residual Little", tol=1e-6)
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (smed: downtime "
      f"{sum_bi}->{stage1}->{sum_ai} min (-71%), labour "
      f"{lab_before}->{lab_after} min, A {a0:.0f}->"
      f"{a1:.2f}, Q* {states[0]['q']:.0f}->"
      f"{states[1]['q']:.0f}, total {tot0:.0f}->"
      f"{tot1:.0f}/yr, saving {saving:.0f}/yr, NPV "
      f"{npv:.0f}, IRR {irr * 100:.2f}%, break-even "
      f"cDown {cd_be:.0f}/h, EOQ-lot penalty "
      f"{pols[1]['pen']:.1f}%, keep-old-lot penalty "
      f"{pols[0]['pen']:.1f}%, weekly lot needs "
      f"{s_req_w:.2f} internal min, daily lot "
      f"impossible below A floor {a_floor:.0f}; integer "
      f"brute force + minimize_scalar + brentq vs .m "
      f"closed forms, two mr.run_source runs identical).")
