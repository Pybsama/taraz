#!/usr/bin/env python3
"""Independent witness for ration.m (critical-
level inventory rationing for two demand
classes under periodic review, base stock S,
lead time two periods, lost sales; low class
served only while stock exceeds the critical
level c, high class whenever stock is
positive.  After Veinott 1965 / Topkis 1968
and Zipkin 2000 / Axsater 2015).

Different route from the .m throughout.  The .m
uniformises the within-period death process
(Poisson-weighted powers of the embedded chain)
and finds the stationary distribution of the
(x, q) chain by power iteration.  Here the
within-period end-stock distribution and
occupation times come from the matrix
exponential of the death-process generator
(occupation via the augmented block matrix
exponential), and the stationary distribution
is solved directly from the balance equations
as a linear system.  A seeded discrete-event
simulation of the optimal and FCFS policies
then estimates cost and fill rates a second
way, from simulated arrivals alone.

Structural claims checked, not just numbers:
the optimum is interior (S* = 14, c* = 2) with
all four neighbours dearer; at S* the cost in c
is convex with fill1 strictly rising and fill2
strictly falling in c; at c* the cost in S is
U-shaped; FCFS (c = 0) gives both classes the
same fill rate; complete reservation fills no
low demand at all; the flow identities
E[x] + E[q] = S - E[filled], E[end] =
E[x] - E[filled] and E[q] = E[order] hold;
rationing saves about 12.8% against the best
FCFS base stock while raising the high-class
fill rate and lowering the low-class one; the
optimal critical level is nondecreasing in the
penalty ratio (zero at ratio 2) and the optimal
base stock nonincreasing in the holding cost.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked (the power-iteration
count and residual, which belong to the .m's
own algorithm, are checked by range instead).
Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy.linalg import expm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "ration.m"),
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
check("Veinott" in SRC and "Topkis" in SRC
      and "Zipkin" in SRC, "citation missing")


def param(name):
    return float(re.search(
        rf"^{name} = ([0-9.]+);", SRC, re.M).group(1))


LAM1, LAM2 = param("lam1"), param("lam2")
HOLD, PEN1, PEN2 = param("hold"), param("pen1"), \
    param("pen2")
check((LAM1, LAM2, HOLD, PEN1, PEN2)
      == (1.6, 2.4, 2.0, 40.0, 4.0),
      f"params {LAM1} {LAM2} {HOLD} {PEN1} {PEN2}")
S_MIN, S_MAX, C_MAX = 8, 18, 8
LEAD = 2


# --- one policy by generator exponential + balance ---
_cache = {}


def eval_policy(S, c, lam1=LAM1, lam2=LAM2):
    key = (S, c, lam1, lam2)
    if key in _cache:
        return _cache[key]
    n = S + 1
    # Death-process generator over stock s = 0..S.
    G = np.zeros((n, n))
    for s in range(1, n):
        rate = lam1 if s <= c else lam1 + lam2
        G[s, s] = -rate
        G[s, s - 1] = rate
    end_dist = expm(G)          # period length 1
    # Occupation integral via augmented exponential:
    # expm([[G, I], [0, 0]]) top-right block is
    # integral_0^1 expm(G t) dt.
    aug = np.zeros((2 * n, 2 * n))
    aug[:n, :n] = G
    aug[:n, n:] = np.eye(n)
    occ = expm(aug)[:n, n:]
    check(np.allclose(end_dist.sum(axis=1), 1,
                      atol=1e-10),
          f"end rows do not sum to 1 S={S} c={c}")
    check(np.allclose(occ.sum(axis=1), 1, atol=1e-10),
          f"occ rows do not sum to 1 S={S} c={c}")
    el1x = lam1 * occ[:, 0]
    el2x = lam2 * occ[:, :min(c, S) + 1].sum(axis=1)
    eendx = end_dist @ np.arange(n)
    # Period chain on (x, q), x + q <= S.
    states = [(x, q) for x in range(n)
              for q in range(S + 1 - x)]
    idx = {s: i for i, s in enumerate(states)}
    ns = len(states)
    P = np.zeros((ns, ns))
    for i, (x, q) in enumerate(states):
        o = S - x - q
        for e in range(x + 1):
            P[i, idx[(e + q, o)]] += end_dist[x, e]
    check(np.allclose(P.sum(axis=1), 1, atol=1e-10),
          f"P rows do not sum to 1 S={S} c={c}")
    # Stationary distribution from the balance
    # equations, solved directly.
    A = P.T - np.eye(ns)
    A[-1, :] = 1.0
    rhs = np.zeros(ns)
    rhs[-1] = 1.0
    pi = np.linalg.solve(A, rhs)
    check(abs(pi.sum() - 1) < 1e-10
          and pi.min() > -1e-10,
          f"pi not a distribution S={S} c={c}")
    check(np.max(np.abs(pi @ P - pi)) < 1e-10,
          f"balance residual S={S} c={c}")
    px = np.zeros(n)
    eq = 0.0
    for i, (x, q) in enumerate(states):
        px[x] += pi[i]
        eq += q * pi[i]
    lost1 = float(px @ el1x)
    lost2 = float(px @ el2x)
    row = dict(S=S, c=c, lost1=lost1, lost2=lost2,
               end=float(px @ eendx),
               ex=float(px @ np.arange(n)), eq=eq,
               fill1=1 - lost1 / lam1,
               fill2=1 - lost2 / lam2,
               px0=float(px[0]),
               pxlec=float(px[:min(c, S) + 1].sum()))
    row["cost"] = HOLD * row["end"] \
        + PEN1 * lost1 + PEN2 * lost2
    _cache[key] = row
    return row


def cost_of(row, hold=HOLD, pen1=PEN1, pen2=PEN2):
    return hold * row["end"] + pen1 * row["lost1"] \
        + pen2 * row["lost2"]


# --- base grid, optimum, benchmarks ------------------
grid = {(S, c): eval_policy(S, c)
        for S in range(S_MIN, S_MAX + 1)
        for c in range(C_MAX + 1)}
best = min(grid.values(), key=lambda r: r["cost"])
fcfs = min((r for r in grid.values() if r["c"] == 0),
           key=lambda r: r["cost"])
check((best["S"], best["c"]) == (14, 2),
      f"optimum S={best['S']} c={best['c']}")
check(fcfs["S"] == 15, f"FCFS S={fcfs['S']}")
check(close(best["cost"], 9.911, 1e-3)
      and close(fcfs["cost"], 11.370, 1e-3),
      f"costs {best['cost']} {fcfs['cost']}")
saving_pct = 100 * (fcfs["cost"] - best["cost"]) \
    / fcfs["cost"]
check(close(saving_pct, 12.84, 1e-2),
      f"saving {saving_pct}%")
check(close(best["fill1"], 0.9801, 1e-3)
      and close(best["fill2"], 0.8149, 1e-3),
      f"fills {best['fill1']} {best['fill2']}")
# Interior optimum: all four neighbours dearer.
for dS, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    nb = grid[(best["S"] + dS, best["c"] + dc)]
    check(nb["cost"] > best["cost"],
          f"neighbour {(dS, dc)} not dearer")
# c-curve at S*: convex cost, fills monotone.
ccurve = [grid[(best["S"], c)]
          for c in range(C_MAX + 1)]
diffs = [ccurve[i + 1]["cost"] - ccurve[i]["cost"]
         for i in range(C_MAX)]
check(all(diffs[i] < diffs[i + 1]
          for i in range(C_MAX - 1)),
      f"c-curve cost not convex: {diffs}")
check(all(ccurve[i]["fill1"] < ccurve[i + 1]["fill1"]
          for i in range(C_MAX)),
      "fill1 not strictly rising in c")
check(all(ccurve[i]["fill2"] > ccurve[i + 1]["fill2"]
          for i in range(C_MAX)),
      "fill2 not strictly falling in c")
# S-curve at c*: U-shaped.
scurve = [grid[(S, best["c"])]
          for S in range(S_MIN, S_MAX + 1)]
bi = best["S"] - S_MIN
check(all(scurve[i]["cost"] > scurve[i + 1]["cost"]
          for i in range(bi)),
      "S-curve not falling up to S*")
check(all(scurve[i]["cost"] < scurve[i + 1]["cost"]
          for i in range(bi, len(scurve) - 1)),
      "S-curve not rising past S*")
# FCFS: one common fill rate for both classes.
for S in range(S_MIN, S_MAX + 1):
    r = grid[(S, 0)]
    check(abs(r["fill1"] - r["fill2"]) < 1e-10,
          f"FCFS fills differ at S={S}")
check(best["fill1"] > fcfs["fill1"]
      and best["fill2"] < fcfs["fill2"],
      "rationing should trade fill2 for fill1")
# Flow identities at optimum, FCFS, complete.
comp = {S: eval_policy(S, 99)
        for S in range(S_MIN, S_MAX + 1)}
comp_best = min(comp.values(), key=lambda r: r["cost"])
for r in (best, fcfs, comp_best):
    filled = LAM1 + LAM2 - r["lost1"] - r["lost2"]
    check(close(r["ex"] + r["eq"], r["S"] - filled,
                1e-9), f"identity ex+eq {r['S']}")
    check(close(r["end"], r["ex"] - filled, 1e-9),
          f"identity end {r['S']}")
    check(close(r["eq"], r["S"] - r["ex"] - r["eq"],
                1e-9), f"identity eq=order {r['S']}")
check(comp_best["S"] == 8
      and abs(comp_best["fill2"]) < 1e-12
      and close(comp_best["lost2"], LAM2, 1e-9),
      f"complete reservation {comp_best}")
check(comp_best["cost"] > fcfs["cost"]
      > best["cost"], "cost ordering broken")

# --- sensitivities ------------------------------------
pen_rows = []
for p1 in (8, 12, 20, 40, 80, 160):
    b = min(grid.values(),
            key=lambda r: cost_of(r, pen1=p1))
    f = min((r for r in grid.values() if r["c"] == 0),
            key=lambda r: cost_of(r, pen1=p1))
    pen_rows.append((p1, b, f))
check([b["c"] for _, b, _ in pen_rows]
      == [0, 1, 1, 2, 2, 3],
      f"penalty-ratio c* {[b['c'] for _, b, _ in pen_rows]}")
savings = [100 * (cost_of(f, pen1=p1)
                  - cost_of(b, pen1=p1))
           / cost_of(f, pen1=p1)
           for p1, b, f in pen_rows]
check(all(savings[i] <= savings[i + 1] + 1e-9
          for i in range(5)),
      f"saving not rising in ratio {savings}")
check(abs(savings[0]) < 1e-9,
      "ratio 2 should not ration at all")
hold_rows = []
for hh in (0.5, 1, 2, 4, 8):
    b = min(grid.values(),
            key=lambda r: cost_of(r, hold=hh))
    hold_rows.append((hh, b))
check(all(hold_rows[i][1]["S"]
          >= hold_rows[i + 1][1]["S"]
          for i in range(4)),
      "S* not nonincreasing in holding cost")
mix_rows = []
for m1 in (0.8, 1.2, 1.6, 2.0, 2.4):
    m2 = 4 - m1
    rows = [eval_policy(S, c, m1, m2)
            for S in range(10, 18) for c in range(7)]
    b = min(rows, key=lambda r: r["cost"])
    f = min((r for r in rows if r["c"] == 0),
            key=lambda r: r["cost"])
    mix_rows.append((m1, m2, b, f))
    check(b["c"] >= 1 and b["cost"] < f["cost"],
          f"mix {m1}: rationing should pay")
check([b["c"] for _, _, b, _ in mix_rows]
      == [1, 1, 2, 2, 2],
      f"mix c* {[b['c'] for _, _, b, _ in mix_rows]}")
# Base mix inside the mix grid reproduces the optimum.
check(mix_rows[2][2]["S"] == best["S"]
      and mix_rows[2][2]["c"] == best["c"]
      and close(mix_rows[2][2]["cost"], best["cost"],
                1e-9), "mix base row mismatch")


# --- seeded discrete-event simulation -----------------
def simulate(S, c, seed, n_periods=400000):
    """Unit arrivals in random order each period;
    returns cost, fill1, fill2 estimates with
    batch-means standard errors."""
    rng = np.random.default_rng(seed)
    counts = rng.poisson(LAM1 + LAM2, n_periods)
    is_high = rng.random(counts.sum()) \
        < LAM1 / (LAM1 + LAM2)
    x, q = S, 0
    pos = 0
    warm = 2000
    batches = 40
    per = (n_periods - warm) // batches
    b_cost = np.zeros(batches)
    b_l1 = np.zeros(batches)
    b_l2 = np.zeros(batches)
    for t in range(n_periods):
        stock = x
        lost1 = lost2 = 0
        for _ in range(counts[t]):
            if is_high[pos]:
                if stock > 0:
                    stock -= 1
                else:
                    lost1 += 1
            else:
                if stock > c:
                    stock -= 1
                else:
                    lost2 += 1
            pos += 1
        order = S - x - q
        x, q = stock + q, order
        if t >= warm:
            b = min((t - warm) // per, batches - 1)
            b_cost[b] += HOLD * stock \
                + PEN1 * lost1 + PEN2 * lost2
            b_l1[b] += lost1
            b_l2[b] += lost2
    n_obs = batches * per
    est = (b_cost.sum() / n_obs,
           1 - b_l1.sum() / n_obs / LAM1,
           1 - b_l2.sum() / n_obs / LAM2)
    se = (b_cost.std(ddof=1) / np.sqrt(batches) / per,
          b_l1.std(ddof=1) / np.sqrt(batches) / per
          / LAM1,
          b_l2.std(ddof=1) / np.sqrt(batches) / per
          / LAM2)
    return est, se


for row, seed in ((best, 20261227), (fcfs, 20261228)):
    est, se = simulate(row["S"], row["c"], seed)
    exact = (row["cost"], row["fill1"], row["fill2"])
    for name, e, s, want in zip(
            ("cost", "fill1", "fill2"), est, se, exact):
        check(abs(e - want) < 5 * s + 1e-9,
              f"sim {name} S={row['S']} c={row['c']}: "
              f"{e} vs exact {want} (se {s})")


# --- expected printed stream, in .m order -------------
exp = [LAM1, LAM2, LAM1 + LAM2,
       LAM1 / (LAM1 + LAM2), LEAD, HOLD, PEN1, PEN2,
       PEN1 / PEN2, S_MIN, S_MAX, C_MAX, 40, 1e-13]
for S in range(S_MIN, S_MAX + 1):
    for c in range(C_MAX + 1):
        exp.append(grid[(S, c)]["cost"])
for r in ccurve:
    exp += [r["c"], r["cost"], r["lost1"], r["lost2"],
            r["fill1"], r["fill2"], r["end"], r["ex"]]
for r in scurve:
    exp += [r["S"], r["cost"], r["lost1"], r["lost2"],
            r["fill1"], r["fill2"], r["end"]]
filled = LAM1 + LAM2 - best["lost1"] - best["lost2"]
exp += [best["S"], best["c"], best["cost"],
        HOLD * best["end"], PEN1 * best["lost1"],
        PEN2 * best["lost2"], best["lost1"],
        best["lost2"], best["fill1"], best["fill2"],
        best["end"], best["ex"], best["eq"], filled,
        best["S"] - best["ex"] - best["eq"],
        best["px0"], best["pxlec"], None]  # iters
exp += [fcfs["S"], 0, fcfs["cost"], HOLD * fcfs["end"],
        PEN1 * fcfs["lost1"], PEN2 * fcfs["lost2"],
        fcfs["lost1"], fcfs["lost2"], fcfs["fill1"],
        fcfs["fill2"], fcfs["end"], fcfs["ex"],
        fcfs["eq"], fcfs["cost"] - best["cost"],
        saving_pct, best["fill1"] - fcfs["fill1"],
        best["fill2"] - fcfs["fill2"]]
for S in range(S_MIN, S_MAX + 1):
    exp.append(comp[S]["cost"])
exp += [comp_best["S"], comp_best["cost"],
        comp_best["lost1"], comp_best["lost2"],
        comp_best["fill1"], comp_best["fill2"],
        comp_best["end"],
        comp_best["cost"] - best["cost"]]
for p1, b, f in pen_rows:
    bc, fc = cost_of(b, pen1=p1), cost_of(f, pen1=p1)
    exp += [p1, p1 / PEN2, b["S"], b["c"], bc,
            f["S"], fc, 100 * (fc - bc) / fc]
for hh, b in hold_rows:
    exp += [hh, b["S"], b["c"], cost_of(b, hold=hh)]
for m1, m2, b, f in mix_rows:
    exp += [m1, m2, m1 / 4, b["S"], b["c"], b["cost"],
            f["S"], f["cost"],
            100 * (f["cost"] - b["cost"]) / f["cost"],
            b["fill1"], b["fill2"]]
exp += [None, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0,
        comp_best["fill2"]]  # power residual first
check(len(exp) == 449, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 449, f"printed {len(v)}, expected 449")
for i, want in enumerate(exp):
    if want is None:
        continue
    check(close(v[i], want, 1e-7),
          f"printed[{i}] {v[i]} != witness {want}")
iters_idx = 14 + 99 + 72 + 77 + 17
check(1 <= v[iters_idx] <= 500
      and v[iters_idx] == int(v[iters_idx]),
      f"power iterations {v[iters_idx]}")
check(0 <= v[-10] < 1e-12,
      f"power residual {v[-10]}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (ration: lam1 {LAM1}, "
      f"lam2 {LAM2}, L {LEAD}, hold {HOLD}, pen "
      f"{PEN1}/{PEN2}; optimum S* {best['S']}, "
      f"critical level c* {best['c']}, cost "
      f"{best['cost']:.3f}/period, fill1 "
      f"{best['fill1']:.4f}, fill2 {best['fill2']:.4f}; "
      f"FCFS optimum S {fcfs['S']}, cost "
      f"{fcfs['cost']:.3f}, common fill "
      f"{fcfs['fill1']:.4f}, rationing saving "
      f"{saving_pct:.2f}%; complete reservation best "
      f"S {comp_best['S']}, cost "
      f"{comp_best['cost']:.3f}, fill2 0; c* by "
      f"penalty ratio {[b['c'] for _, b, _ in pen_rows]}, "
      f"c* by demand mix "
      f"{[b['c'] for _, _, b, _ in mix_rows]}; "
      f"generator matrix exponential + direct balance "
      f"solve + seeded simulation vs .m uniformisation "
      f"+ power iteration, two mr.run_source runs "
      f"identical, 449 printed numbers).")
