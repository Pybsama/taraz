#!/usr/bin/env python3
"""Independent witness for niosh.m (Revised NIOSH Lifting
Equation, Waters et al. 1993; DHHS (NIOSH) 94-110).

Independent routes, deliberately not the .m's float code:
(1) Exact rational arithmetic: every multiplier, RWL and
    LI is recomputed with fractions.Fraction (FM/CM table
    entries as exact decimal fractions), so no rounding
    path is shared with the interpreter's doubles.
(2) Hand cases worked by hand here:
      ideal: all multipliers 1, RWL = 23, LI(23 kg) = 1.
      case 2: HM=1/2, VM=1-0.003*50=0.85,
        DM=0.82+4.5/75=0.88, AM=1-0.0032*62.5=0.80,
        FM(1/min,<=1h)=0.94, CM poor=0.90;
        RWL = 23*.5*.85*.88*.8*.94*.9 = 5.8218 kg,
        LI(10 kg) = 1.718...
(3) Inverse design by bisection on LI(H) = 1 over
    H in [25, 63] (monotone), not by the .m's closed
    form 25/HM_needed; the baseline must have NO root
    (LI > 1 even at H = 25, i.e. HM_needed > 1), the
    redesign-geometry root must match the printed H*.
    Largest feasible table frequency found by scanning
    both endpoints, not origin only.
(4) Structural properties of the reference tables and
    the printed sweeps: FM non-increasing in F within
    every duration/V column and non-increasing in
    duration; every multiplier in [0,1]; H/A/F sweeps
    non-increasing; load sweep exactly proportional;
    log-waterfall shares sum to log(RWL/23) and the
    largest single loss is identified.
(5) Decision checks: baseline LI > 1 (redesign needed),
    geometry-only redesign still LI > 1, full redesign
    LI <= 1; origin governs in all three scenarios.

The .m is run twice through mr.run_source; streams must
be identical and every printed number checked against
the exact-rational stream. Prints PASS n/n.
"""
import math
import os
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "niosh.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# Reference FM table (NIOSH 94-110, Table 5), exact
# decimals. Columns: duration <=1h, 1-2h, 2-8h, each
# V<75 then V>=75.
FLIST = [Fr("0.2"), Fr("0.5")] + [Fr(i) for i in range(1, 16)]
FM = [[Fr(x) for x in row.split()] for row in [
    "1.00 1.00 0.95 0.95 0.85 0.85",
    "0.97 0.97 0.92 0.92 0.81 0.81",
    "0.94 0.94 0.88 0.88 0.75 0.75",
    "0.91 0.91 0.84 0.84 0.65 0.65",
    "0.88 0.88 0.79 0.79 0.55 0.55",
    "0.84 0.84 0.72 0.72 0.45 0.45",
    "0.80 0.80 0.60 0.60 0.35 0.35",
    "0.75 0.75 0.50 0.50 0.27 0.27",
    "0.70 0.70 0.42 0.42 0.22 0.22",
    "0.60 0.60 0.35 0.35 0.18 0.18",
    "0.52 0.52 0.30 0.30 0.00 0.15",
    "0.45 0.45 0.26 0.26 0.00 0.13",
    "0.41 0.41 0.00 0.23 0.00 0.00",
    "0.37 0.37 0.00 0.21 0.00 0.00",
    "0.34 0.34 0.00 0.00 0.00 0.00",
    "0.31 0.31 0.00 0.00 0.00 0.00",
    "0.28 0.28 0.00 0.00 0.00 0.00",
]]
CM = {1: (Fr(1), Fr(1)), 2: (Fr("0.95"), Fr(1)),
      3: (Fr("0.90"), Fr("0.90"))}


def mults(H, V, D, A, F, dur, coup):
    """Exact [HM VM DM AM FM CM RWL] as Fractions.
    Inputs may be int/float/str; converted via str so
    62.5 and 0.2 are exact."""
    H, V, D, A, F = (Fr(str(x)) for x in (H, V, D, A, F))
    hm = Fr(1) if H <= 25 else Fr(0) if H > 63 else Fr(25) / H
    vm = Fr(0) if V > 175 else 1 - Fr("0.003") * abs(V - 75)
    dm = Fr(1) if D < 25 else Fr("0.82") + Fr("4.5") / D
    am = Fr(0) if A > 135 else 1 - Fr("0.0032") * A
    col = (dur - 1) * 2 + (1 if V >= 75 else 0)
    fm = FM[FLIST.index(F)][col] if F in FLIST else Fr(0)
    cm = CM[coup][1 if V >= 75 else 0]
    rwl = 23 * hm * vm * dm * am * fm * cm
    return [hm, vm, dm, am, fm, cm, rwl]


# (4) Table structure.
for c in range(6):
    col = [FM[i][c] for i in range(17)]
    check(all(col[i] >= col[i + 1] for i in range(16)),
          f"FM column {c} not non-increasing in F")
    check(all(Fr(0) <= x <= 1 for x in col),
          f"FM column {c} outside [0,1]")
for i in range(17):
    check(FM[i][0] >= FM[i][2] >= FM[i][4],
          f"FM row {i} not non-increasing in duration (V<75)")
    check(FM[i][1] >= FM[i][3] >= FM[i][5],
          f"FM row {i} not non-increasing in duration (V>=75)")

# (2) Hand cases.
h1 = mults(25, 75, 25, 0, "0.2", 1, 1)
check(h1 == [Fr(1)] * 6 + [Fr(23)], f"ideal hand case {h1}")
h2 = mults(50, 25, 75, "62.5", 1, 1, 3)
check(h2[:6] == [Fr(1, 2), Fr("0.85"), Fr("0.88"), Fr("0.80"),
                 Fr("0.94"), Fr("0.90")],
      f"hand case 2 multipliers {h2[:6]}")
check(abs(float(h2[6]) - 5.8218) < 1e-3,
      f"hand case 2 RWL {float(h2[6])} != 5.8218")

# Scenarios.
bo = mults(45, 30, 80, 45, 2, 2, 2)
bd = mults(40, 110, 80, 30, 2, 2, 2)
ro = mults(30, 70, 25, 0, 2, 2, 1)
rd = mults(28, 95, 25, 0, 2, 2, 1)
fo = mults(30, 70, 25, 0, 1, 2, 1)
fd = mults(28, 95, 25, 0, 1, 2, 1)
for name, o, d in [("baseline", bo, bd), ("redesign", ro, rd),
                   ("full", fo, fd)]:
    check(all(Fr(0) <= x <= 1 for x in o[:6] + d[:6]),
          f"{name} multiplier outside [0,1]")
    check(o[6] < d[6], f"{name}: origin does not govern")
bmin, rmin, fmin = bo[6], ro[6], fo[6]
bli, rli, fli = Fr(18) / bmin, Fr(18) / rmin, Fr(15) / fmin
# (5) Decisions.
check(bli > 2, f"baseline LI {float(bli):.3f} not > 2")
check(rli > 1, f"geometry-only LI {float(rli):.3f} not > 1")
check(fli <= 1, f"full redesign LI {float(fli):.3f} not <= 1")
check(bli > rli > fli, "LI not strictly improving")

# Waterfall (float logs of exact multipliers).
logs = [math.log(float(x)) for x in bo[:6]]
check(abs(sum(logs) - math.log(float(bo[6]) / 23)) < 1e-12,
      "waterfall logs do not sum to log(RWL/23)")
worst = min(range(6), key=lambda j: logs[j])
check(worst == 0, f"largest baseline loss is index {worst}, not HM")
share_hm = logs[0] / sum(logs)

# (3) Inverse design by bisection on LI(H), float route.
def li_at_H(H, V, D, A, F, dur, coup, load):
    return load / float(mults(H, V, D, A, F, dur, coup)[6])


check(li_at_H(25, 30, 80, 45, 2, 2, 2, 18) > 1,
      "baseline LI<=1 at H=25: closed-form infeasibility wrong")
hm_need_b = Fr(18) / (23 * bo[1] * bo[2] * bo[3] * bo[4] * bo[5])
check(hm_need_b > 1, "baseline HM_needed not > 1")
lo, hi = 25.0, 63.0
check(li_at_H(lo, 70, 25, 0, 2, 2, 1, 18) < 1
      < li_at_H(hi, 70, 25, 0, 2, 2, 1, 18),
      "redesign LI(H) does not bracket 1")
for _ in range(200):
    mid = (lo + hi) / 2
    if li_at_H(mid, 70, 25, 0, 2, 2, 1, 18) < 1:
        lo = mid
    else:
        hi = mid
h_star_bisect = (lo + hi) / 2
hm_need_r = Fr(18) / (23 * ro[1] * ro[2] * ro[3] * ro[4] * ro[5])
check(abs(h_star_bisect - float(Fr(25) / hm_need_r)) < 1e-9,
      f"bisection H* {h_star_bisect} != closed form "
      f"{float(Fr(25) / hm_need_r)}")
check(25 < h_star_bisect < 30,
      "redesign H* not between 25 and current H=30")
# Largest feasible F, both endpoints, exact.
feasible = [f for f in FLIST
            if min(mults(30, 70, 25, 0, f, 2, 1)[6],
                   mults(28, 95, 25, 0, f, 2, 1)[6]) >= 15]
fmax = max(feasible)
fm_at_fmax = mults(30, 70, 25, 0, fmax, 2, 1)[4]
check(fmax == 2, f"largest feasible F {fmax} != 2")

# Sweeps, exact.
h_sweep = [mults(H, 30, 80, 45, 2, 2, 2)[6]
           for H in range(25, 70, 5)]
a_sweep = [mults(45, 30, 80, A, 2, 2, 2)[6]
           for A in range(0, 151, 15)]
f_sweep = [mults(45, 30, 80, 45, f, 2, 2)[6]
           for f in ["0.2", "0.5", 1, 2, 3, 4, 5, 6, 8, 10]]
load_sweep = [Fr(L) / fmin for L in [10, 12, 14, 15, 16, 18, 20]]
for name, sw in [("H", h_sweep), ("A", a_sweep), ("F", f_sweep)]:
    check(all(sw[i] >= sw[i + 1] for i in range(len(sw) - 1)),
          f"{name} sweep RWL not non-increasing")
check(h_sweep[-1] == 0, "H=65 sweep RWL not 0 (H>63)")
check(a_sweep[-1] == 0, "A=150 sweep RWL not 0 (A>135)")
check(all(load_sweep[i] / load_sweep[3]
          == Fr([10, 12, 14, 15, 16, 18, 20][i], 15)
          for i in range(7)),
      "load sweep LI not exactly proportional to load")

# Boundaries, exact.
bounds = [
    mults(20, 75, 25, 0, "0.2", 1, 1)[0],
    mults(63, 75, 25, 0, "0.2", 1, 1)[0],
    mults(64, 75, 25, 0, "0.2", 1, 1)[0],
    mults(25, 175, 25, 0, "0.2", 1, 1)[1],
    mults(25, 176, 25, 0, "0.2", 1, 1)[1],
    mults(25, 75, 10, 0, "0.2", 1, 1)[2],
    mults(25, 75, 25, 0, "0.2", 1, 1)[2],
    mults(25, 75, 25, 135, "0.2", 1, 1)[3],
    mults(25, 75, 25, 136, "0.2", 1, 1)[3],
    mults(25, 50, 25, 0, 9, 3, 1)[4],
    mults(25, 100, 25, 0, 9, 3, 1)[4],
    mults(25, 50, 25, 0, "0.2", 1, 2)[5],
    mults(25, 100, 25, 0, "0.2", 1, 2)[5],
]
check(bounds == [Fr(1), Fr(25, 63), Fr(0), Fr("0.70"), Fr(0),
                 Fr(1), Fr(1), Fr("0.568"), Fr(0), Fr(0),
                 Fr("0.15"), Fr("0.95"), Fr(1)],
      f"boundary values {bounds}")

# Expected printed stream (139), exact values floated.
expected = [18, 2, 2, 2, 15, 1]
expected += h1 + [Fr(1)]
expected += h2 + [Fr(10) / h2[6]]
for o, d, mn, li in [(bo, bd, bmin, bli), (ro, rd, rmin, rli),
                     (fo, fd, fmin, fli)]:
    expected += o + d + [mn, li]
expected += logs + [sum(logs), math.log(float(bo[6]) / 23)]
expected += [hm_need_b, Fr(25) / hm_need_b, 0,
             hm_need_r, Fr(25) / hm_need_r, 1,
             fmax, fm_at_fmax]
expected += h_sweep + a_sweep + f_sweep + load_sweep
expected += bounds
expected += [Fr(0), Fr(0), Fr(0)]  # identities, exact zero
expected = [float(x) for x in expected]
check(len(expected) == 139, f"expected stream {len(expected)} != 139")

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(abs(got - want) <= 1e-9 * max(1.0, abs(want)),
          f"printed[{idx}] {got} != {want}")

print("NIOSH: baseline RWL_o/d "
      f"{float(bo[6]):.3f}/{float(bd[6]):.3f} kg LI {float(bli):.3f}; "
      f"geometry-only RWL {float(rmin):.3f} LI {float(rli):.3f}; "
      f"full redesign (15 kg, F=1) RWL {float(fmin):.3f} "
      f"LI {float(fli):.3f}; HM share of baseline log-loss "
      f"{share_hm:.1%}; baseline HM_needed {float(hm_need_b):.3f} "
      f"(infeasible), redesign H* {h_star_bisect:.2f} cm; "
      f"largest feasible F {float(fmax):g}/min "
      f"(FM {float(fm_at_fmax):.2f}); hand2 RWL "
      f"{float(h2[6]):.4f} kg LI {float(Fr(10) / h2[6]):.4f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
