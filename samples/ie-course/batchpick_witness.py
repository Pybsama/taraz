#!/usr/bin/env python3
"""Independent witness for batchpick.m (warehouse
order batching: twelve orders, six aisles, return
routing, tote capacity and a fixed charge per
batch; exact set-partition DP in the script, four
heuristics, capacity and fixed-charge sweeps
re-solved exactly; synthetic seeded instance).

Parameters are parsed out of batchpick.m and
cross-checked against the constants below.  Every
printed value is recomputed or certified by routes
different from the script's:

  * exact optima for the base case and for every
    sensitivity point (eleven capacities, five
    fixed charges) by brute-force enumeration of
    set partitions: recursively take the lowest
    uncovered order and try every feasible batch
    containing it, no memoisation -- where the
    script runs a vectorised DP over masks;
  * the base optimum again by a set-partitioning
    MILP (scipy/HiGHS): one binary variable per
    feasible subset, one equality row per order;
    the LP relaxation of that MILP bounds the
    optimum from below;
  * the printed optimal and heuristic batches are
    certified directly: they partition the orders,
    respect capacity, and their recomputed loads
    and costs (from the regenerated raw picks,
    exact integer arithmetic) equal the printed
    values, and the optimal batches' cost equals
    both the brute-force and the MILP optimum, so
    they are optimal regardless of tie-breaking;
  * heuristics are also recomputed here with the
    script's stated tie and neighbour rules and
    matched batch for batch;
  * the seeded instance is regenerated from the
    Park-Miller recurrence stated in the header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy.optimize import Bounds, LinearConstraint
from scipy.optimize import milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "batchpick.m"),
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


N = int(scalar("n"))
NA = int(scalar("na"))
ASP = int(scalar("asp"))
L = int(scalar("L"))
F = int(scalar("F"))
CAP = int(scalar("cap"))
SEED = int(scalar("seed"))
check((N, NA, ASP, L, F, CAP, SEED)
      == (12, 6, 3, 40, 30, 30, 20262163),
      "header constants drifted")

# --- regenerate the seeded instance --------------
state = SEED


def draw():
    global state
    state = (48271 * state) % 2147483647
    return state / 2147483647


Q, NPICK, D = [], [], []
for _i in range(N):
    Q.append(4 + 2 * math.floor(5 * draw()))
    NPICK.append(2 + math.floor(3 * draw()))
    d = [0] * NA
    for _k in range(NPICK[-1]):
        aisle = math.floor(NA * draw())
        depth = 4 + 4 * math.floor(10 * draw())
        d[aisle] = max(d[aisle], depth)
    D.append(d)


def batch_travel(members):
    """Return-routing travel, exact integer."""
    dmax = [max(D[i][a] for i in members)
            for a in range(NA)]
    amax = max(a + 1 for a in range(NA)
               if dmax[a] > 0)
    return 2 * ASP * (amax - 1) + 2 * sum(dmax)


def batch_cost(members, f=F):
    return f + batch_travel(members)


def price(batches, f=F):
    return sum(batch_cost(b, f) for b in batches)


SINGLE = [batch_cost([i]) for i in range(N)]
TOTQ = sum(Q)
MINBATCH = -(-TOTQ // CAP)
SINGTOT = sum(SINGLE)
ALLINONE = batch_cost(list(range(N)))
LOWERB = MINBATCH * F + batch_travel(list(range(N)))

# --- brute-force optimum -------------------------
# Subset loads/costs by mask, for the enumeration
# below (the enumeration itself uses no DP table).
SUBLOAD = [0] * (1 << N)
SUBCOST = [0] * (1 << N)
for _mask in range(1, 1 << N):
    _low = _mask & -_mask
    _i = _low.bit_length() - 1
    _rest = _mask ^ _low
    SUBLOAD[_mask] = SUBLOAD[_rest] + Q[_i]
    _members = [j for j in range(N) if _mask >> j & 1]
    SUBCOST[_mask] = batch_travel(_members)


def brute_opt(cap, f=F):
    """Enumerate set partitions outright: lowest
    uncovered order, every feasible batch holding
    it, no memoisation.  Returns (cost, batches)."""
    best = [None, None]

    def rec(mask, cost, nb):
        if best[0] is not None and cost >= best[0]:
            return
        if mask == 0:
            best[0] = cost
            best[1] = nb
            return
        low = mask & -mask
        sub = mask
        while sub:
            if sub & low and SUBLOAD[sub] <= cap:
                rec(mask ^ sub,
                    cost + SUBCOST[sub] + f, nb + 1)
            sub = (sub - 1) & mask

    rec((1 << N) - 1, 0, 0)
    return best[0], best[1]


OPT, OPTNB = brute_opt(CAP)
CAP_SWEEP = [(c,) + brute_opt(c)
             for c in range(16, 37, 2)]
F_SWEEP = [(f,) + brute_opt(CAP, f)
           for f in range(0, 61, 15)]

# --- set-partitioning MILP and LP bound ----------
cols = []
for r in range(1, N + 1):
    for batch in itertools.combinations(range(N), r):
        if sum(Q[j] for j in batch) <= CAP:
            cols.append(batch)
A = np.zeros((N, len(cols)))
for k, batch in enumerate(cols):
    for i in batch:
        A[i, k] = 1.0
cvec = np.array([batch_cost(b) for b in cols],
                dtype=float)
cons = LinearConstraint(A, np.ones(N), np.ones(N))
res = milp(cvec, integrality=np.ones(len(cols)),
           bounds=Bounds(0, 1), constraints=cons)
check(res.success, f"MILP failed: {res.message}")
MILP_OPT = res.fun
res_lp = milp(cvec, integrality=np.zeros(len(cols)),
              bounds=Bounds(0, 1), constraints=cons)
check(res_lp.success, f"LP failed: {res_lp.message}")
LP_BOUND = res_lp.fun
check(abs(MILP_OPT - OPT) <= 1e-6 * OPT,
      f"MILP {MILP_OPT} != brute force {OPT}")
check(LP_BOUND <= OPT + 1e-9,
      f"LP bound {LP_BOUND} above optimum {OPT}")

# --- heuristics, stated rules --------------------
def canon(batches):
    return sorted((sorted(b) for b in batches if b),
                  key=lambda b: b[0])


def h_firstfit():
    batches, loads = [], []
    for i in range(N):
        for k in range(len(batches)):
            if loads[k] + Q[i] <= CAP:
                batches[k].append(i)
                loads[k] += Q[i]
                break
        else:
            batches.append([i])
            loads.append(Q[i])
    return canon(batches)


def h_savings():
    pairs = []
    for i, j in itertools.combinations(range(N), 2):
        if Q[i] + Q[j] <= CAP:
            s = SINGLE[i] + SINGLE[j] \
                - batch_cost([i, j])
            pairs.append((-s, i, j))
    pairs.sort()
    asg = list(range(N))
    loads = list(Q)
    for _negs, i, j in pairs:
        bi, bj = asg[i], asg[j]
        if bi != bj and loads[bi] + loads[bj] <= CAP:
            asg = [bi if x == bj else x for x in asg]
            loads[bi] += loads[bj]
            loads[bj] = 0
    batches = {}
    for i, b in enumerate(asg):
        batches.setdefault(b, []).append(i)
    return canon(batches.values())


def h_seedgrow():
    unassigned = set(range(N))
    batches = []
    while unassigned:
        seed = max(unassigned,
                   key=lambda i: (SINGLE[i], -i))
        batch = [seed]
        unassigned.remove(seed)
        while True:
            cur = batch_cost(batch)
            load = sum(Q[i] for i in batch)
            cand = []
            for j in unassigned:
                if load + Q[j] <= CAP:
                    sav = SINGLE[j] - (
                        batch_cost(batch + [j]) - cur)
                    cand.append((-sav, j))
            if not cand:
                break
            cand.sort()
            if -cand[0][0] <= 0:
                break
            batch.append(cand[0][1])
            unassigned.remove(cand[0][1])
        batches.append(batch)
    return canon(batches)


def h_localsearch(start):
    batches = canon(start)
    cur = price(batches)
    while True:
        nb = len(batches)
        loads = [sum(Q[i] for i in b) for b in batches]
        best, best_batches = cur, None
        # Relocate, (batch, order, target) order.
        for bi in range(nb):
            for i in batches[bi]:
                for bj in range(nb + 1):
                    if bj == bi:
                        continue
                    if bj < nb and loads[bj] + Q[i] > CAP:
                        continue
                    cand = [list(b) for b in batches]
                    cand[bi].remove(i)
                    if bj < nb:
                        cand[bj].append(i)
                    else:
                        cand.append([i])
                    cand = canon(cand)
                    v = price(cand)
                    if v < best:
                        best, best_batches = v, cand
        # Swap, (batch pair, order, order) order.
        for bi, bj in itertools.combinations(
                range(nb), 2):
            for i in batches[bi]:
                for j in batches[bj]:
                    if loads[bi] - Q[i] + Q[j] > CAP:
                        continue
                    if loads[bj] - Q[j] + Q[i] > CAP:
                        continue
                    cand = [list(b) for b in batches]
                    cand[bi].remove(i)
                    cand[bi].append(j)
                    cand[bj].remove(j)
                    cand[bj].append(i)
                    cand = canon(cand)
                    v = price(cand)
                    if v < best:
                        best, best_batches = v, cand
        if best_batches is None:
            return batches
        batches, cur = best_batches, best


HEUR = [h_firstfit(), h_savings(), h_seedgrow()]
HEUR.append(h_localsearch(HEUR[1]))
HEUR_COSTS = [price(b) for b in HEUR]

# --- run the script ------------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "batchpick.m")],
    capture_output=True, text=True, cwd=ROOT)
check(proc.returncode == 0,
      f"taraz exit {proc.returncode}: "
      f"{proc.stderr[-500:]}")
printed = [float(tok) for tok in proc.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) else None
    pos += 1
    ok = got is not None and abs(got - want) \
        <= 1e-9 + 1e-6 * abs(want)
    check(ok, f"{label}: printed {got}, want {want}")


def take_batches(label, want_batches):
    """Batch count, then per batch count, members,
    load, cost; certify the partition, capacity
    and canonical order, match the recomputed
    batches exactly."""
    global pos
    nb = int(round(printed[pos])) \
        if pos < len(printed) else -1
    pos += 1
    if want_batches is not None:
        check(nb == len(want_batches),
              f"{label}: printed {nb} batches, "
              f"want {len(want_batches)}")
    batches = []
    for b in range(nb):
        cnt = int(round(printed[pos])) \
            if pos < len(printed) else -1
        pos += 1
        members = []
        for _k in range(cnt):
            members.append(int(round(printed[pos])) - 1
                           if pos < len(printed)
                           else -1)
            pos += 1
        batches.append(members)
        take(sum(Q[i] for i in members),
             f"{label} batch {b + 1} load")
        take(batch_cost(members),
             f"{label} batch {b + 1} cost")
        check(sum(Q[i] for i in members) <= CAP,
              f"{label} batch {b + 1} over capacity")
        check(members == sorted(members),
              f"{label} batch {b + 1} not ascending")
    flat = [i for b in batches for i in b]
    check(sorted(flat) == list(range(N)),
          f"{label}: batches do not partition "
          f"orders: {batches}")
    check(batches == canon(batches),
          f"{label}: batches not canonical")
    if want_batches is not None:
        check(batches == want_batches,
              f"{label}: printed batches {batches} "
              f"!= recomputed {want_batches}")
    return batches


# Header and instance.
for want, label in [(N, "n"), (NA, "na"),
                    (ASP, "asp"), (L, "L"), (F, "F"),
                    (CAP, "cap"), (SEED, "seed")]:
    take(want, label)
for i in range(N):
    take(Q[i], f"order {i + 1} q")
    take(NPICK[i], f"order {i + 1} pick count")
    for a in range(NA):
        take(D[i][a], f"order {i + 1} aisle {a + 1}")
    take(SINGLE[i], f"order {i + 1} singleton cost")

# Summary.
take(TOTQ, "total size")
take(MINBATCH, "capacity batch bound")
take(SINGTOT, "singleton total")
take(ALLINONE, "all-in-one cost")
take(LOWERB, "lower bound")
check(LOWERB <= OPT, "lower bound above optimum")
check(TOTQ > CAP, "all-in-one should be infeasible")

# Optimum block.
take(OPT, "optimum total")
take(OPT - OPTNB * F, "optimum travel")
take(OPTNB * F, "optimum fixed")
opt_batches = take_batches("optimum", None)
check(len(opt_batches) == OPTNB,
      "printed optimum batch count != brute force")
check(price(opt_batches) == OPT,
      "printed optimum batches do not price "
      "to the brute-force optimum")
check(abs(price(opt_batches) - MILP_OPT)
      <= 1e-6 * OPT,
      "printed optimum batches do not price "
      "to the MILP optimum")
take(SINGTOT - OPT, "saving against singletons")
take(float(Fraction(100 * (SINGTOT - OPT), SINGTOT)),
     "saving % against singletons")

# Heuristics.
for h, batches in enumerate(HEUR, start=1):
    take(HEUR_COSTS[h - 1], f"H{h} total")
    take(float(Fraction(
        100 * (HEUR_COSTS[h - 1] - OPT), OPT)),
        f"H{h} gap %")
    take_batches(f"H{h}", batches)

# Capacity sweep.
prev = None
for cval, tot, nb in CAP_SWEEP:
    take(cval, f"sweep cap {cval}")
    take(tot, f"sweep cap {cval} optimum")
    take(nb, f"sweep cap {cval} batches")
    take(0 if prev is None else prev - tot,
         f"sweep cap {cval} saving")
    prev = tot

# Fixed-charge sweep.
for fval, tot, nb in F_SWEEP:
    take(fval, f"sweep F {fval}")
    take(tot, f"sweep F {fval} optimum")
    take(nb, f"sweep F {fval} batches")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum {OPT} in {OPTNB} batches "
      f"{[[i + 1 for i in b] for b in opt_batches]}; "
      f"singletons {SINGTOT} "
      f"(saving {SINGTOT - OPT}, "
      f"{100 * (SINGTOT - OPT) / SINGTOT:.2f}%); "
      f"MILP {MILP_OPT:.4f}, LP bound "
      f"{LP_BOUND:.4f} (gap {OPT - LP_BOUND:.4f}, "
      f"{100 * (OPT - LP_BOUND) / OPT:.2f}%), "
      f"combinatorial LB {LOWERB}.")
for h, cst in enumerate(HEUR_COSTS, start=1):
    print(f"H{h} {cst} "
          f"(gap {100 * (cst - OPT) / OPT:.2f}%).")
print("capacity sweep "
      + ", ".join(f"{c}:{t}/{nb}"
                  for c, t, nb in CAP_SWEEP) + ".")
print("fixed-charge sweep "
      + ", ".join(f"{f}:{t}/{nb}"
                  for f, t, nb in F_SWEEP) + ".")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
