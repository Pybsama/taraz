#!/usr/bin/env python3
"""Independent witness for battarb.m (industrial
battery dispatch: price arbitrage plus peak
shaving under a contracted grid capacity chosen
from a 10 kW-block menu, exact DP over hour and
SOC grid, greedy and no-battery baselines,
capacity/efficiency/power/degradation/demand-
charge sweeps, inverse capacity for a saving
target, degradation threshold, capital payback;
synthetic seeded instance).

Parameters are parsed out of battarb.m and
cross-checked against the constants below.
Every printed value is recomputed by routes
different from the script's:

  * operating costs by forward recursion over
    (hour, SOC) in exact integer arithmetic --
    costs scaled by 1000*p*q for eta = p/q, so
    every transition cost is an integer and the
    optimum is an exact Fraction -- where the
    script runs a backward vectorised DP in
    floating point;
  * the printed optimal trajectory is certified
    directly: SOC dynamics, bounds, power limit,
    grid-import formula, contracted cap and
    cyclic terminal SOC hold hour by hour, and
    its exact operating cost equals the exact
    optimum, so the printed policy is optimal
    regardless of tie-breaking;
  * every printed contracted cap is certified
    as an exact argmin over the cap menu (ties
    allowed), not merely matched;
  * a continuous LP relaxation (scipy/HiGHS:
    continuous SOC, charge, discharge and cap)
    bounds the DP total from below;
  * the seeded instance regenerated from the
    Park-Miller recurrence stated in the header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each
comparison and each certificate counts as one
check.  Prints PASS n/n.
"""
import functools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "battarb.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def scalar(name):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found")
    return float(m_.group(1))


T = int(scalar("T"))
E0 = int(scalar("E"))
PW0 = int(scalar("Pw"))
ETA0 = Fraction(scalar("eta")).limit_denominator(100)
W0_MILLI = int(round(1000 * scalar("w")))
D0 = Fraction(scalar("D")).limit_denominator(100)
DELTA = int(scalar("delta"))
SEED = int(scalar("seed"))
check((T, E0, PW0, ETA0, W0_MILLI, D0, DELTA, SEED)
      == (24, 400, 100, Fraction(9, 10), 15,
          Fraction(3, 5), 20, 20261226),
      "parameters disagree with constants")

# --- regenerate the seeded instance ------------
state = SEED
L, PM = [], []
for t in range(1, T + 1):
    if t <= 6:
        bl, bp = 180, 40
    elif t <= 10:
        bl, bp = 340, 85
    elif t <= 16:
        bl, bp = 400, 55
    elif t <= 21:
        bl, bp = 540, 140
    else:
        bl, bp = 280, 70
    state = (48271 * state) % 2147483647
    L.append(bl + (61 * state) // 2147483647 - 30)
    state = (48271 * state) % 2147483647
    PM.append(bp + (21 * state) // 2147483647 - 10)
PEAK = max(L)
CAPS = [PEAK - 10 * k for k in range(11)]
BASE_ECOST = Fraction(sum(p * l for p, l in zip(PM, L)),
                      1000)
BASE_TOTAL = BASE_ECOST + D0 * PEAK

# --- exact operating cost by forward recursion -
# Transition cost scaled by 1000*p*q (eta = p/q,
# price = milli/1000, w = w_milli/1000) is an
# integer; the optimum below is exact.
_cache = {}


def op_cost(E, Pw, eta, w_milli, cap):
    """Exact Fraction operating cost, or None."""
    key = (E, Pw, eta, w_milli, cap)
    if key in _cache:
        return _cache[key]
    p, q = eta.numerator, eta.denominator
    S = E // DELTA
    step = Pw // DELTA
    s0 = S // 2
    INF = None

    # per (t, ds): scaled integer cost or None
    trans = []
    for t in range(T):
        row = {}
        for ds in range(-step, step + 1):
            d = ds * DELTA
            if ds > 0:
                g = L[t] + Fraction(d, 1) / eta
                c = (PM[t] * (p * q * L[t] + d * q * q)
                     + p * q * w_milli * d)
            elif ds < 0:
                g = L[t] + d * eta
                c = (PM[t] * (p * q * L[t] + d * p * p)
                     - p * q * w_milli * d)
            else:
                g = Fraction(L[t])
                c = PM[t] * p * q * L[t]
            row[ds] = c if 0 <= g <= cap else INF
        trans.append(row)

    @functools.lru_cache(maxsize=None)
    def f(t, s):
        if t == T:
            return 0 if s == s0 else INF
        best = INF
        for ds in range(-step, step + 1):
            ns = s + ds
            if 0 <= ns <= S and trans[t][ds] is not INF:
                rest = f(t + 1, ns)
                if rest is not INF:
                    val = trans[t][ds] + rest
                    if best is INF or val < best:
                        best = val
        return best

    scaled = f(0, s0)
    out = (None if scaled is INF
           else Fraction(scaled, 1000 * p * q))
    _cache[key] = out
    return out


def best_over_caps(E, Pw, eta, w_milli, D):
    """(total, argmin caps, {cap: op or None})."""
    ops = {cap: op_cost(E, Pw, eta, w_milli, cap)
           for cap in CAPS}
    totals = {cap: op + D * cap
              for cap, op in ops.items() if op is not None}
    total = min(totals.values())
    return total, {c for c, v in totals.items()
                   if v == total}, ops


BEST_TOTAL, BEST_CAPS, BASE_OPS = best_over_caps(
    E0, PW0, ETA0, W0_MILLI, D0)
SAVING = BASE_TOTAL - BEST_TOTAL

# --- greedy rule, exact ------------------------
soc0 = (E0 // DELTA // 2) * DELTA
soc = soc0
g_op = Fraction(0)
g_peak = Fraction(0)
g_thr = 0
for t in range(T):
    if t >= T - 3:
        d = max(-PW0, min(PW0, soc0 - soc))
    elif PM[t] <= 60:
        d = min(PW0, E0 - soc)
    elif PM[t] >= 110:
        d = -min(PW0, soc)
    else:
        d = 0
    if d > 0:
        g = L[t] + Fraction(d, 1) / ETA0
    elif d < 0:
        g = L[t] + d * ETA0
    else:
        g = Fraction(L[t])
    g_op += Fraction(PM[t], 1000) * g \
        + Fraction(W0_MILLI, 1000) * abs(d)
    g_peak = max(g_peak, g)
    g_thr += abs(d)
    soc += d
G_TOTAL = g_op + D0 * g_peak

# --- LP relaxation lower bound (HiGHS) ---------
lp_gap = None
try:
    import numpy as np
    from scipy.optimize import linprog
    n = 3 * T + (T + 1) + 1
    cvec = np.zeros(n)
    cvec[:T] = [p / 1000 for p in PM]
    cvec[T:2 * T] = float(Fraction(W0_MILLI, 1000) * ETA0)
    cvec[2 * T:3 * T] = float(
        Fraction(W0_MILLI, 1000) / ETA0)
    cvec[-1] = float(D0)
    aeq, beq = [], []
    for t in range(T):
        r = np.zeros(n)
        r[t] = 1; r[T + t] = -1; r[2 * T + t] = 1
        aeq.append(r); beq.append(L[t])
        r = np.zeros(n)
        r[3 * T + t + 1] = 1; r[3 * T + t] = -1
        r[T + t] = -float(ETA0)
        r[2 * T + t] = 1 / float(ETA0)
        aeq.append(r); beq.append(0)
    aub, bub = [], []
    for t in range(T):
        r = np.zeros(n)
        r[t] = 1; r[-1] = -1
        aub.append(r); bub.append(0)
    bounds = ([(0, None)] * T
              + [(0, PW0 / float(ETA0))] * T
              + [(0, PW0 * float(ETA0))] * T
              + [(0, E0)] * (T + 1) + [(0, None)])
    bounds[3 * T] = (soc0, soc0)
    bounds[3 * T + T] = (soc0, soc0)
    res = linprog(cvec, A_ub=aub, b_ub=bub,
                  A_eq=aeq, b_eq=beq, bounds=bounds,
                  method="highs")
    check(res.success, "LP relaxation failed")
    if res.success:
        lp_gap = float(BEST_TOTAL) - res.fun
        check(res.fun <= float(BEST_TOTAL) + 1e-6,
              f"LP bound {res.fun} above DP total")
        check(lp_gap < 5,
              f"LP gap {lp_gap} unexpectedly large")
        check(max(min(res.x[T + t], res.x[2 * T + t])
                  for t in range(T)) <= 1e-6,
              "LP charges and discharges at once")
except ImportError:
    check(False, "scipy unavailable for LP bound")

# --- run the .m under Taraz and compare --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "battarb.m")],
    capture_output=True, text=True, timeout=900)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: "
      f"{out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) \
        else float("nan")
    pos += 1
    want = float(want)
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"{label}: printed {got}, expected {want}")
    return got


def take_cap(argmin_caps, label):
    global pos
    got = printed[pos] if pos < len(printed) \
        else float("nan")
    pos += 1
    check(any(abs(got - c) <= 1e-9
              for c in argmin_caps),
          f"{label}: printed cap {got} not in "
          f"exact argmin {sorted(argmin_caps)}")
    return got


for want, lab in [(T, "T"), (E0, "E"), (PW0, "Pw"),
                  (ETA0, "eta"),
                  (Fraction(W0_MILLI, 1000), "w"),
                  (D0, "D"), (DELTA, "delta"),
                  (SEED, "seed")]:
    take(want, f"header {lab}")
for t in range(T):
    take(L[t], f"load hour {t + 1}")
    take(PM[t], f"price hour {t + 1}")

take(sum(L), "baseline energy kWh")
take(BASE_ECOST, "baseline energy cost")
take(PEAK, "baseline peak")
take(D0 * PEAK, "baseline demand charge")
take(BASE_TOTAL, "baseline total")

take(g_op, "greedy operating cost")
take(g_peak, "greedy peak")
take(D0 * g_peak, "greedy demand charge")
take(G_TOTAL, "greedy total")
take(g_thr, "greedy throughput")
take(soc, "greedy final SOC")
take(BASE_TOTAL - G_TOTAL, "greedy saving")
take(100 * (BASE_TOTAL - G_TOTAL) / BASE_TOTAL,
     "greedy saving percent")

for cap in CAPS:
    take(cap, f"menu cap {cap}")
    op = BASE_OPS[cap]
    if op is None:
        take(-1, f"menu cap {cap} infeasible op")
        take(-1, f"menu cap {cap} infeasible total")
    else:
        take(op, f"menu cap {cap} operating cost")
        take(op + D0 * cap, f"menu cap {cap} total")

opt_cap = take_cap(BEST_CAPS, "optimal")
take(BASE_OPS[int(round(opt_cap))],
     "optimal operating cost")
take(D0 * opt_cap, "optimal demand charge")
take(BEST_TOTAL, "optimal total")
take(SAVING, "optimal saving")
take(100 * SAVING / BASE_TOTAL, "saving percent")
# trajectory-derived values checked after the
# trajectory block is read
derived_pos = pos
pos += 7

traj = []
for t in range(T):
    row = printed[pos:pos + 3]
    pos += 3
    traj.append(row)
# certify the printed trajectory exactly
s = soc0
thr = 0
charge_grid = Fraction(0)
dis_delivered = Fraction(0)
dis_stored = 0
min_soc = max_soc = soc0
traj_op = Fraction(0)
for t in range(T):
    psoc, pd, pg = traj[t]
    check(abs(psoc - s) <= 1e-9,
          f"traj hour {t + 1} SOC {psoc} != {s}")
    d = int(round(pd))
    check(abs(pd - d) <= 1e-9 and d % DELTA == 0
          and abs(d) <= PW0,
          f"traj hour {t + 1} step {pd} off grid/power")
    check(0 <= s + d <= E0,
          f"traj hour {t + 1} SOC out of bounds")
    if d > 0:
        g = L[t] + Fraction(d, 1) / ETA0
        charge_grid += Fraction(d, 1) / ETA0
    elif d < 0:
        g = L[t] + d * ETA0
        dis_delivered += -d * ETA0
        dis_stored += -d
    else:
        g = Fraction(L[t])
    check(abs(pg - float(g)) <= 1e-9 + 1e-6 * float(g),
          f"traj hour {t + 1} grid {pg} != {float(g)}")
    check(0 <= g <= opt_cap,
          f"traj hour {t + 1} grid over cap")
    traj_op += Fraction(PM[t], 1000) * g \
        + Fraction(W0_MILLI, 1000) * abs(d)
    thr += abs(d)
    s += d
    min_soc = min(min_soc, s)
    max_soc = max(max_soc, s)
check(s == soc0, f"traj terminal SOC {s} != {soc0}")
check(traj_op == BASE_OPS[int(round(opt_cap))],
      "traj operating cost != exact optimum")
saved = pos
pos = derived_pos
take(thr, "optimal throughput")
take(charge_grid, "grid charge kWh")
take(dis_delivered, "delivered discharge kWh")
take(Fraction(dis_stored, E0), "equivalent cycles")
take(min_soc, "min SOC")
take(max_soc, "max SOC")
take(s, "final SOC")
pos = saved

cap_rows = []
for Ev in (0, 100, 200, 300, 400, 600, 800):
    take(Ev, f"capacity {Ev}")
    if Ev == 0:
        tot, argmin = BASE_TOTAL, {PEAK}
    else:
        tot, argmin, _ = best_over_caps(
            Ev, PW0, ETA0, W0_MILLI, D0)
    take(tot, f"capacity {Ev} total")
    capv = take_cap(argmin, f"capacity {Ev}")
    take(BASE_TOTAL - tot, f"capacity {Ev} saving")
    take(100 * (BASE_TOTAL - tot) / BASE_TOTAL,
         f"capacity {Ev} saving percent")
    cap_rows.append((Ev, tot, capv))

eta_rows = []
for eta in (Fraction(4, 5), Fraction(17, 20),
            Fraction(9, 10), Fraction(19, 20),
            Fraction(1)):
    take(eta, f"eta {eta}")
    tot, argmin, _ = best_over_caps(
        E0, PW0, eta, W0_MILLI, D0)
    take(tot, f"eta {eta} total")
    capv = take_cap(argmin, f"eta {eta}")
    take(BASE_TOTAL - tot, f"eta {eta} saving")
    eta_rows.append((eta, tot, capv))

pw_rows = []
for Pwv in (40, 80, 100, 120, 160):
    take(Pwv, f"power {Pwv}")
    tot, argmin, _ = best_over_caps(
        E0, Pwv, ETA0, W0_MILLI, D0)
    take(tot, f"power {Pwv} total")
    capv = take_cap(argmin, f"power {Pwv}")
    take(BASE_TOTAL - tot, f"power {Pwv} saving")
    pw_rows.append((Pwv, tot, capv))

w_rows = []
for k in range(11):
    wm = 10 * k
    take(Fraction(wm, 1000), f"w {wm}")
    tot, argmin, _ = best_over_caps(
        E0, PW0, ETA0, wm, D0)
    take(tot, f"w {wm} total")
    capv = take_cap(argmin, f"w {wm}")
    take(BASE_TOTAL - tot, f"w {wm} saving")
    w_rows.append((wm, tot, capv,
                   BASE_TOTAL - tot))

d_rows = []
for Dv in (Fraction(0), Fraction(3, 10),
           Fraction(3, 5), Fraction(6, 5)):
    take(Dv, f"D {Dv}")
    btot = BASE_ECOST + Dv * PEAK
    take(btot, f"D {Dv} baseline total")
    tot, argmin, _ = best_over_caps(
        E0, PW0, ETA0, W0_MILLI, Dv)
    take(tot, f"D {Dv} total")
    capv = take_cap(argmin, f"D {Dv}")
    take(btot - tot, f"D {Dv} saving")
    d_rows.append((Dv, btot, tot, capv))

# inverse capacity
inv_savings = []
for Ev in range(300, 401, 20):
    tot, _, _ = best_over_caps(
        Ev, PW0, ETA0, W0_MILLI, D0)
    inv_savings.append((Ev, BASE_TOTAL - tot))
e_star = next(Ev for Ev, sav in inv_savings
              if sav >= 50)
sav_star = dict(inv_savings)[e_star]
sav_below = dict(inv_savings)[e_star - 20]
take(50, "inverse target")
take(e_star, "inverse E star")
take(sav_star, "inverse saving at star")
take(sav_below, "inverse saving below")
check(sav_below < 50 <= sav_star,
      "inverse capacity does not bracket target")

# degradation threshold
w_star = next(wm for wm, _, _, sav in w_rows
              if sav <= Fraction(1, 1000))
w_sav = {wm: sav for wm, _, _, sav in w_rows}
take(Fraction(w_star, 1000), "w threshold")
take(w_sav[w_star], "w threshold saving")
take(w_sav[w_star - 10], "w threshold saving below")
check(w_sav[w_star] <= Fraction(1, 1000)
      < w_sav[w_star - 10],
      "w threshold does not bracket zero saving")

# capital payback
take(250, "assumed capex per kWh")
take(Fraction(250 * E0, 1) / SAVING, "payback days")
take(Fraction(250 * E0, 365) / SAVING,
     "payback years")
take(SAVING * 1825 / E0, "max capex per kWh 5yr")

check(pos == len(printed),
      f"consumed {pos} of {len(printed)} values")
check(BEST_TOTAL < G_TOTAL < BASE_TOTAL,
      "ordering optimal < greedy < baseline fails")
check(BASE_OPS[CAPS[-1]] is None,
      "smallest menu cap unexpectedly feasible")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks "
          "failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation "
      "(exact integer-scaled forward recursion, "
      "optima as Fractions, vs the script's "
      "backward vectorised float DP; printed "
      "trajectory certified hour by hour and its "
      "exact cost equals the optimum; every "
      "printed cap certified an exact argmin; "
      f"continuous LP lower bound gap {lp_gap:.3f}; "
      "rel. tol. 1e-6).")
print(f"printed values {len(printed)}; load peak "
      f"{PEAK} kW, energy {sum(L)} kWh, baseline "
      f"{float(BASE_TOTAL):.2f}/day, greedy "
      f"{float(G_TOTAL):.2f} (peak "
      f"{float(g_peak):.1f}), optimal "
      f"{float(BEST_TOTAL):.2f} at cap "
      f"{opt_cap:g} kW, saving {float(SAVING):.2f} "
      f"({float(100 * SAVING / BASE_TOTAL):.2f}%), "
      f"throughput {thr} kWh, cycles "
      f"{dis_stored / E0:.2f}.")
print("traj ds " + " ".join(
    str(int(round(r[1]))) for r in traj) + ".")
for cap in CAPS:
    op = BASE_OPS[cap]
    print(f"cap {cap}: " + ("infeasible" if op is None
          else f"op {float(op):.3f} total "
               f"{float(op + D0 * cap):.3f}") + ".")
for Ev, tot, capv in cap_rows:
    print(f"E {Ev}: total {float(tot):.2f} cap "
          f"{capv:g} saving "
          f"{float(BASE_TOTAL - tot):.2f} "
          f"({float(100 * (BASE_TOTAL - tot) / BASE_TOTAL):.2f}%).")
for eta, tot, capv in eta_rows:
    print(f"eta {float(eta):g}: total "
          f"{float(tot):.2f} cap {capv:g} saving "
          f"{float(BASE_TOTAL - tot):.2f}.")
for Pwv, tot, capv in pw_rows:
    print(f"Pw {Pwv}: total {float(tot):.2f} cap "
          f"{capv:g} saving "
          f"{float(BASE_TOTAL - tot):.2f}.")
for wm, tot, capv, sav in w_rows:
    print(f"w {wm / 1000:g}: total {float(tot):.2f} "
          f"cap {capv:g} saving {float(sav):.3f}.")
for Dv, btot, tot, capv in d_rows:
    print(f"D {float(Dv):g}: baseline "
          f"{float(btot):.2f} total {float(tot):.2f} "
          f"cap {capv:g} saving "
          f"{float(btot - tot):.2f}.")
print(f"inverse: smallest E on 300:20:400 saving "
      f">= 50 is {e_star} kWh (saving "
      f"{float(sav_star):.2f}; below "
      f"{float(sav_below):.2f}); w threshold "
      f"{w_star / 1000:g} (saving "
      f"{float(w_sav[w_star]):.3f}; below "
      f"{float(w_sav[w_star - 10]):.3f}); payback "
      f"at 250/kWh "
      f"{float(Fraction(250 * E0, 1) / SAVING):.0f} "
      f"days, max 5yr capex "
      f"{float(SAVING * 1825 / E0):.2f}/kWh; LP "
      f"bound gap {lp_gap:.3f}.")
