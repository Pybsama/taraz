#!/usr/bin/env python3
"""Independent witness for conwip.m (CONWIP pull
control of a five-station line: fixed WIP cap w,
throughput and cycle time against the Hopp &
Spearman best-case / practical-worst-case /
worst-case bounds, critical WIP W0 = rb * T0,
cost-optimal cap under WIP holding cost plus a
throughput-shortfall penalty, and a push (open
M/M/1 tandem) comparison.  After Spearman,
Woodruff & Hopp 1990 and Hopp & Spearman,
Factory Physics, 2008).

Different route from the .m throughout.  The .m
runs mean value analysis (MVA); here the closed
network is solved by Gordon-Newell normalisation
(Buzen convolution): TH(w) = G(w-1)/G(w) and the
station mean numbers come from the marginal
distributions te_i^k G_{-i}(w-k)/G(w).  A seeded
discrete-event simulation of the capped line at
w = 6 and w = 8 then estimates throughput a
second way, from simulated completions alone.
The bounds, the cost optimum and the push line
are rebuilt from their definitions, and the
structural claims are checked, not just numbers:
all three bounds and the exact curve coincide at
w = 1; PWC <= TH <= best at every cap; TH rises
with strictly falling marginal gains towards rb
without reaching it; the balanced line's exact
throughput equals its own PWC curve; the cost
optimum w* = 6 sits above W0 = 3.75 yet still
short of demand 0.70 (TH = 0.641), because the
last units of throughput cost more in WIP than
the shortfall penalty, while cap 8 is the first
to meet demand; push at release rate 0.70 holds
11.28 jobs on average against CONWIP's fixed 8
at the same throughput, and push WIP explodes
towards the bottleneck rate while the cap
cannot.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import heapq
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "conwip.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -------------------
check("CONWIP" in SRC and "Hopp" in SRC
      and "Spearman" in SRC, "citation missing")
TE = [float(v) for v in re.search(
    r"^te = \[([0-9. ]+)\];", SRC, re.M).group(1).split()]
DEMAND = float(re.search(r"^demand = ([0-9.]+);",
                         SRC, re.M).group(1))
HOLD = float(re.search(r"^holdCost = ([0-9.]+);",
                       SRC, re.M).group(1))
PEN = float(re.search(r"^penalty = ([0-9.]+);",
                      SRC, re.M).group(1))
check(TE == [0.8, 1.0, 0.6, 1.2, 0.9], f"te {TE}")
check((DEMAND, HOLD, PEN) == (0.7, 2.0, 50.0),
      f"demand/hold/penalty {DEMAND} {HOLD} {PEN}")
N = 5
WMAX = 20
T0 = sum(TE)
TEB = max(TE)
IDX_B = TE.index(TEB)
RB = 1.0 / TEB
W0 = RB * T0
check(close(T0, 4.5) and close(RB, 5 / 6)
      and close(W0, 3.75) and IDX_B == 3,
      f"T0 {T0} rb {RB} W0 {W0} bottleneck {IDX_B}")
check(DEMAND < RB, "demand must sit below rb")


# --- closed network by Gordon-Newell / Buzen ---------
def norm_const(te, wmax, skip=None):
    """G(w) for w = 0..wmax by convolution over the
    stations (optionally skipping one)."""
    g = [0.0] * (wmax + 1)
    g[0] = 1.0
    for i, t in enumerate(te):
        if i == skip:
            continue
        for w in range(1, wmax + 1):
            g[w] += t * g[w - 1]
    return g


def closed_curve(te, wmax):
    """TH(w), CT(w) for w = 1..wmax from
    TH(w) = G(w-1)/G(w), CT = w/TH (Little)."""
    g = norm_const(te, wmax)
    th = [g[w - 1] / g[w] for w in range(1, wmax + 1)]
    ct = [(w + 1) / th[w] for w in range(wmax)]
    return th, ct


def station_means(te, w):
    """Mean number and residence time per station
    at cap w, from the marginal distribution
    P(n_i = k) = te_i^k G_{-i}(w-k) / G(w)."""
    g = norm_const(te, w)
    th = g[w - 1] / g[w]
    q, r = [], []
    for i in range(len(te)):
        gi = norm_const(te, w, skip=i)
        qi = sum(k * te[i] ** k * gi[w - k]
                 for k in range(1, w + 1)) / g[w]
        q.append(qi)
        r.append(qi / th)
    return q, r


TH, CT = closed_curve(TE, WMAX)
check(close(TH[0], 1 / T0, 1e-12),
      f"TH(1) {TH[0]} != 1/T0")
check(all(TH[w] < TH[w + 1] for w in range(WMAX - 1)),
      "TH not strictly increasing")
gains = [TH[0]] + [TH[w] - TH[w - 1]
                   for w in range(1, WMAX)]
check(all(gains[w] > gains[w + 1]
          for w in range(WMAX - 1)),
      "marginal TH gains not strictly falling")
check(all(TH[w] < RB for w in range(WMAX)),
      "TH reached rb at a finite cap")
check(TH[-1] > 0.98 * RB,
      f"TH(20) {TH[-1]} should approach rb {RB}")
for w in range(1, WMAX + 1):
    check(close(w, TH[w - 1] * CT[w - 1], 1e-12),
          f"Little fails at w={w}")


# --- Hopp-Spearman bounds -----------------------------
def bounds(w, t0=T0, rb=RB, w0=W0):
    return (min(w / t0, rb), max(t0, w / rb),
            w * rb / (w0 + w - 1), (w0 + w - 1) / rb,
            1.0 / t0, w * t0)


b1 = bounds(1)
check(all(close(x, TH[0], 1e-12)
          for x in (b1[0], b1[2], b1[4])),
      f"bounds do not coincide at w=1: {b1}")
check(all(close(x, T0, 1e-12)
          for x in (b1[1], b1[3], b1[5])),
      "CT bounds do not coincide at w=1")
for w in range(1, WMAX + 1):
    thb, ctb, thp, ctp, thw, ctw = bounds(w)
    check(thp - 1e-12 <= TH[w - 1] <= thb + 1e-12,
          f"TH({w}) outside [PWC, best]")
    check(ctb - 1e-12 <= CT[w - 1] <= ctp + 1e-12,
          f"CT({w}) outside [best, PWC]")
    check(TH[w - 1] >= thw and CT[w - 1] <= ctw,
          f"worst case violated at w={w}")
    check(close(w, thb * ctb, 1e-12)
          and close(w, thp * ctp, 1e-12)
          and close(w, thw * ctw, 1e-12),
          f"a bound breaks Little at w={w}")
# Best case kink: TH_best reaches rb exactly once
# w passes W0 = 3.75, i.e. from cap 4 on.
check(bounds(3)[0] < RB and close(bounds(4)[0], RB),
      "best-case kink not at ceil(W0) = 4")
check(close(bounds(4)[2], 4 * RB / 6.75),
      "PWC at w=4")


# --- discrete-event simulation, seeded ----------------
def simulate_th(te, w, seed, n_events=300000):
    """Closed tandem line, w jobs circulating,
    exponential service; throughput from counted
    departures at the last station after warm-up."""
    rng = np.random.default_rng(seed)
    n = [0] * N
    n[0] = w
    heap = [(rng.exponential(te[0]), 0)]
    t = 0.0
    departures = 0
    t_warm = None
    dep_warm = 0
    for ev in range(n_events):
        t, i = heapq.heappop(heap)
        n[i] -= 1
        j = (i + 1) % N
        if i == N - 1:
            departures += 1
        if n[i] > 0:
            heapq.heappush(
                heap, (t + rng.exponential(te[i]), i))
        if n[j] == 0:
            heapq.heappush(
                heap, (t + rng.exponential(te[j]), j))
        n[j] += 1
        if ev == n_events // 10:
            t_warm, dep_warm = t, departures
    return (departures - dep_warm) / (t - t_warm)


for w, seed in ((6, 20261227), (8, 20261228)):
    th_sim = simulate_th(TE, w, seed)
    check(abs(th_sim - TH[w - 1]) < 0.01,
          f"simulated TH({w}) {th_sim} vs exact "
          f"{TH[w - 1]}")


# --- cost optimum -------------------------------------
def hourly_cost(w, hold=HOLD, pen=PEN, th=None):
    th = TH[w - 1] if th is None else th
    return hold * w + pen * max(0.0, DEMAND - th)


COSTS = [hourly_cost(w) for w in range(1, WMAX + 1)]
W_STAR = COSTS.index(min(COSTS)) + 1
W_DEM = next(w for w in range(1, WMAX + 1)
             if TH[w - 1] >= DEMAND)
check(W_STAR == 6, f"w* {W_STAR} != 6")
check(W_DEM == 8, f"demand cap {W_DEM} != 8")
check(W_STAR > W0, "optimum should sit above W0")
check(TH[W_STAR - 1] < DEMAND,
      "optimum should still fall short of demand")
check(close(TH[W_STAR - 1], 0.6411, 1e-3)
      and close(COSTS[W_STAR - 1], 14.943, 1e-3),
      f"optimum TH {TH[W_STAR-1]} cost "
      f"{COSTS[W_STAR-1]}")
check(COSTS[W_STAR - 2] > COSTS[W_STAR - 1]
      < COSTS[W_STAR], "optimum neighbours not dearer")
# Marginal test at the optimum: the gain of the
# sixth job pays, the seventh does not.
check(PEN * gains[5] > HOLD > PEN * gains[6],
      f"marginal test {PEN*gains[5]} {HOLD} "
      f"{PEN*gains[6]}")

# Station detail: bottleneck carries the most WIP
# and the highest utilisation at every cap shown.
DETAIL = {}
for w in (4, 6, 8):
    q, r = station_means(TE, w)
    DETAIL[w] = (q, r)
    check(close(sum(q), w, 1e-9),
          f"station means sum {sum(q)} != cap {w}")
    check(close(sum(r), CT[w - 1], 1e-9),
          f"residences sum != CT({w})")
    check(max(range(N), key=lambda i: q[i]) == IDX_B,
          f"bottleneck not the fullest at w={w}")
    check(all(close(q[i], TH[w - 1] * r[i], 1e-9)
              for i in range(N)),
          f"station Little fails at w={w}")
    check(all(TH[w - 1] * TE[i] < 1 for i in range(N)),
          f"a utilisation reached 1 at w={w}")
check(close(TH[7] * TEB, 0.8427, 1e-3),
      f"bottleneck utilisation at cap 8 "
      f"{TH[7]*TEB}")


# --- push (open M/M/1 tandem) -------------------------
LAMS = [0.5, 0.6, 0.7, 0.75, 0.8]
push = []
for lam in LAMS:
    ct_i = [TE[i] / (1 - lam * TE[i]) for i in range(N)]
    ct = sum(ct_i)
    wip = lam * ct
    cost = HOLD * wip + PEN * max(0.0, DEMAND - lam)
    push.append((lam, ct, wip, lam * TEB, cost, ct_i))
    check(close(wip, lam * ct, 1e-12),
          f"push Little fails at lambda {lam}")
check(all(push[r][2] < push[r + 1][2]
          for r in range(4)), "push WIP not exploding")
check(push[4][2] > 4 * push[0][2],
      "push WIP should more than quadruple "
      "0.5 -> 0.8")
lam7 = push[2]
check(close(lam7[2], 11.283, 1e-3)
      and close(lam7[1], 16.118, 1e-3),
      f"push at demand: WIP {lam7[2]} CT {lam7[1]}")
# Same throughput, less WIP and cycle time capped.
check(lam7[2] > W_DEM and lam7[1] > CT[W_DEM - 1],
      "CONWIP should beat push on WIP and CT")
check(close(lam7[2] / W_DEM, 1.410, 1e-3),
      f"WIP ratio {lam7[2]/W_DEM}")
# Push cost at demand exceeds even the demand cap.
check(lam7[4] > COSTS[W_DEM - 1] > COSTS[W_STAR - 1],
      "cost ordering push > cap8 > optimum broken")


# --- sensitivity, balanced, improved ------------------
SENS = [(1, 50), (2, 50), (4, 50), (2, 20),
        (2, 100), (0.5, 50)]
sens_rows = []
for hold, pen in SENS:
    cs = [hourly_cost(w, hold, pen)
          for w in range(1, WMAX + 1)]
    ws = cs.index(min(cs)) + 1
    sens_rows.append((hold, pen, ws, cs[ws - 1],
                      TH[ws - 1]))
check([r[2] for r in sens_rows] == [8, 6, 3, 3, 8, 8],
      f"sensitivity optima {[r[2] for r in sens_rows]}")
# Cheaper WIP or dearer shortfall never lowers w*.
check(sens_rows[0][2] >= sens_rows[1][2]
      >= sens_rows[2][2], "holding-cost monotonicity")
check(sens_rows[4][2] >= sens_rows[1][2]
      >= sens_rows[3][2], "penalty monotonicity")
# No optimum exceeds the demand cap: past it the
# penalty is zero and holding only grows.
check(all(r[2] <= W_DEM for r in sens_rows),
      "an optimum passed the demand cap")

TE_BAL = [0.9] * N
TH_BAL, CT_BAL = closed_curve(TE_BAL, 12)
RB_BAL, W0_BAL = 1 / 0.9, 4.5 / 0.9
check(close(W0_BAL, 5.0), f"balanced W0 {W0_BAL}")
for w in range(1, 13):
    pwc = w * RB_BAL / (W0_BAL + w - 1)
    check(close(TH_BAL[w - 1], pwc, 1e-12),
          f"balanced TH({w}) != its PWC")
check(TH_BAL[5] > TH[5],
      "balanced line should beat the unbalanced "
      "one at cap 6 (same T0)")

TE_IMP = TE[:]
TE_IMP[3] = 1.0
TH_IMP, CT_IMP = closed_curve(TE_IMP, WMAX)
T0_IMP, RB_IMP = sum(TE_IMP), 1.0
W0_IMP = RB_IMP * T0_IMP
cs_imp = [hourly_cost(w, th=TH_IMP[w - 1])
          for w in range(1, WMAX + 1)]
W_IMP = cs_imp.index(min(cs_imp)) + 1
check(close(T0_IMP, 4.3) and close(W0_IMP, 4.3),
      f"improved T0 {T0_IMP} W0 {W0_IMP}")
check(TH_IMP[5] > TH[5] and TH_IMP[7] > DEMAND,
      "bottleneck improvement should lift TH")
check(W_IMP <= W_STAR,
      "improved line should need no larger cap")
check(cs_imp[W_IMP - 1] < COSTS[W_STAR - 1],
      "improved optimum should cost less")


# --- expected printed stream, in .m order -------------
exp = TE + [1 / t for t in TE] + [DEMAND, HOLD, PEN]
exp += [T0, RB, IDX_B + 1, TEB, W0, math.ceil(W0),
        DEMAND / RB, RB - DEMAND]
exp += [DEMAND * t for t in TE]
for w in range(1, WMAX + 1):
    thb, ctb, thp, ctp, thw, ctw = bounds(w)
    exp += [w, TH[w - 1], CT[w - 1], thb, ctb, thp,
            ctp, thw, ctw, TH[w - 1] / RB,
            gains[w - 1], COSTS[w - 1],
            max(0.0, DEMAND - TH[w - 1])]
for w in (4, 6, 8):
    q, r = DETAIL[w]
    exp += [w, TH[w - 1], CT[w - 1]] + q + r
    exp += [TH[w - 1] * t for t in TE]
short_star = max(0.0, DEMAND - TH[W_STAR - 1])
exp += [W_STAR, TH[W_STAR - 1], CT[W_STAR - 1],
        COSTS[W_STAR - 1], HOLD * W_STAR,
        PEN * short_star, short_star, W_DEM,
        TH[W_DEM - 1], CT[W_DEM - 1],
        COSTS[W_DEM - 1],
        COSTS[W_DEM - 1] - COSTS[W_STAR - 1],
        W_STAR / W0, TH[W_STAR - 1] / DEMAND]
for lam, ct, wip, rho_b, cost, _ in push:
    exp += [lam, ct, wip, rho_b, cost]
exp += [0.7 * t for t in TE]
exp += lam7[5]
exp += [0.7 * c for c in lam7[5]]
exp += [lam7[2] - W_DEM, lam7[1] - CT[W_DEM - 1],
        lam7[2] / W_DEM, lam7[1] / CT[W_DEM - 1],
        lam7[4] - COSTS[W_DEM - 1],
        TH[W_DEM - 1] - DEMAND]
for row in sens_rows:
    exp += list(row)
exp += [4.5, RB_BAL, W0_BAL]
for w in range(12):
    exp += [TH_BAL[w], CT_BAL[w]]
exp += [T0_IMP, RB_IMP, W0_IMP, TH_IMP[5], CT_IMP[5],
        TH_IMP[7], CT_IMP[7], W_IMP, cs_imp[W_IMP - 1]]
exp += [0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0]
check(len(exp) == 474, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 474, f"printed {len(v)}, expected 474")
for i, want in enumerate(exp):
    check(close(v[i], want, 1e-7),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (conwip: T0 {T0}, "
      f"rb {RB:.4f}/h at station {IDX_B+1}, critical "
      f"WIP W0 {W0}; exact TH between PWC and best "
      f"case at every cap 1..{WMAX}, all bounds "
      f"coincide at w=1, marginal gains strictly "
      f"falling; cost optimum w* {W_STAR} "
      f"(TH {TH[W_STAR-1]:.4f}/h, CT "
      f"{CT[W_STAR-1]:.2f} h, cost "
      f"{COSTS[W_STAR-1]:.2f}/h) still short of "
      f"demand {DEMAND}, first demand-meeting cap "
      f"{W_DEM} (TH {TH[W_DEM-1]:.4f}/h, cost "
      f"{COSTS[W_DEM-1]:.2f}/h); push at release "
      f"{DEMAND}/h holds WIP {lam7[2]:.2f} and CT "
      f"{lam7[1]:.2f} h against CONWIP cap {W_DEM} "
      f"(WIP ratio {lam7[2]/W_DEM:.2f}), push WIP "
      f"{push[4][2]:.1f} at lambda 0.8; balanced "
      f"line TH equals its PWC exactly; "
      f"Gordon-Newell normalisation + seeded "
      f"discrete-event simulation vs .m MVA, two "
      f"mr.run_source runs identical).")
