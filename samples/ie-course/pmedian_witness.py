#!/usr/bin/env python3
"""Independent witness for pmedian.m
(p-median facility location: 18 demand
zones, 12 candidate sites, p = 4 centres
minimising demand-weighted distance;
exact optimum by subset enumeration in
the script, greedy-add / greedy-drop /
1-swap heuristics, p-sweep, eastern
demand-growth sensitivity with exact
change threshold, site-removal and
forced-site sweeps; seeded synthetic
instance, seed 500).

The instance is parsed out of pmedian.m,
cross-checked against the constants
below, and regenerated from seed 500.
Every printed value is recomputed or
certified by routes different from the
script's:

  * optima (p-sweep, eastern growth, site
    removal, forced site) by mixed-integer
    linear programming
    (scipy.optimize.milp, HiGHS): x[j]
    binary, y[i,j] the fraction of zone i
    served by site j, sum_j y[i,j] = 1,
    y[i,j] <= x[j], sum_j x[j] = p,
    minimise sum dem[i] D[i,j] y[i,j] --
    where the script enumerates all 4096
    subsets as bitmask matrices;
  * counts of optimal sets, runner-up,
    near-optimal counts and frequencies,
    and the eastern-growth threshold by
    explicit itertools.combinations
    enumeration; "first" sets are checked
    in mask order as documented, and also
    certified directly (size p, objective
    equal to the MILP optimum);
  * distances, assignments, loads, greedy
    and swap runs recomputed from the
    coordinates with plain loops; the
    swap-trapped greedy set is certified
    by checking every one of its 32 swaps.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9
near zero; the script prints %.10g).  Each
comparison and each certificate counts as
one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import random
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            milp)
from scipy.sparse import lil_matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "pmedian.m"),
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


def vector(name):
    m_ = re.search(rf"^{name} = \[(.*?)\];", SRC,
                   re.M | re.S)
    check(m_ is not None, f"{name} not found")
    return [float(t) for t in
            m_.group(1).replace("...", " ")
            .replace(",", " ").split()]


N = int(scalar("n"))
M = int(scalar("m"))
P = int(scalar("p"))
ZX = vector("zx")
ZY = vector("zy")
DEM = [int(v) for v in vector("dem")]
CX = vector("cx")
CY = vector("cy")
check((N, M, P) == (18, 12, 4), "header drifted")

# Regenerate the seeded instance.
rng = random.Random(500)
check(ZX == [rng.randint(0, 20) for _ in range(N)],
      "zx not seed 500")
check(ZY == [rng.randint(0, 14) for _ in range(N)],
      "zy not seed 500")
check(CX == [rng.randint(0, 20) for _ in range(M)],
      "cx not seed 500")
check(CY == [rng.randint(0, 14) for _ in range(M)],
      "cy not seed 500")
check(DEM == [rng.randint(20, 95) for _ in range(N)],
      "demands not seed 500")
TOTAL = sum(DEM)
DIST = [[math.hypot(ZX[i] - CX[j], ZY[i] - CY[j])
         for j in range(M)] for i in range(N)]
EAST = [i for i in range(N) if ZX[i] >= 14]


def set_obj(members, dem=DEM):
    return sum(dem[i] * min(DIST[i][j] for j in members)
               for i in range(N))


def brute(p, dem=DEM, banned=None, forced=None):
    """(optimum, [optimal sets]) by explicit
    combination enumeration, lexicographic."""
    sites = [j for j in range(M) if j != banned]
    best, sols = None, []
    for s in itertools.combinations(sites, p):
        if forced is not None and forced not in s:
            continue
        o = set_obj(s, dem)
        if best is None or o < best - 1e-9:
            best, sols = o, [s]
        elif abs(o - best) <= 1e-9:
            sols.append(s)
    return best, sols


def mask_first(sols):
    return min(sols,
               key=lambda s: sum(1 << j for j in s))


def milp_optimum(p, dem=DEM, banned=None, forced=None):
    """p-median optimum by MILP (HiGHS):
    x binary, y assignment fractions."""
    nv = M + N * M
    c = np.zeros(nv)
    for i in range(N):
        for j in range(M):
            c[M + i * M + j] = dem[i] * DIST[i][j]
    rows = lil_matrix((N + N * M + 1, nv))
    lo = np.full(N + N * M + 1, -np.inf)
    hi = np.full(N + N * M + 1, np.inf)
    for i in range(N):
        for j in range(M):
            rows[i, M + i * M + j] = 1.0
        lo[i] = hi[i] = 1.0
    r = N
    for i in range(N):
        for j in range(M):
            rows[r, M + i * M + j] = 1.0
            rows[r, j] = -1.0
            hi[r] = 0.0
            r += 1
    for j in range(M):
        rows[r, j] = 1.0
    lo[r] = hi[r] = p
    bounds_hi = np.ones(nv)
    bounds_lo = np.zeros(nv)
    if banned is not None:
        bounds_hi[banned] = 0.0
    if forced is not None:
        bounds_lo[forced] = 1.0
    integrality = np.zeros(nv)
    integrality[:M] = 1
    res = milp(c=c, integrality=integrality,
               bounds=Bounds(bounds_lo, bounds_hi),
               constraints=LinearConstraint(
                   rows.tocsr(), lo, hi))
    check(res.success, f"MILP failed p={p} "
          f"banned={banned} forced={forced}")
    return res.fun


BEST, OPTSOLS = brute(P)
BEST_MILP = milp_optimum(P)
check(abs(BEST - BEST_MILP) <= 1e-6 * BEST,
      "MILP optimum disagrees")
FIRST = mask_first(OPTSOLS)
LB = set_obj(range(M))
check(abs(LB - milp_optimum(M)) <= 1e-6 * LB,
      "MILP all-open bound disagrees")
ALLP = sorted((set_obj(s), s) for s in
              itertools.combinations(range(M), P))
RUNNER = min(o for o, _ in ALLP if o > BEST + 1e-9)
NEAR1 = [s for o, s in ALLP if o <= BEST * 1.01]
NEAR5 = [s for o, s in ALLP if o <= BEST * 1.05]
FREQ5 = [sum(1 for s in NEAR5 if j in s)
         for j in range(M)]


def assign(members):
    out, near = [], []
    for i in range(N):
        j = min(members, key=lambda t: (DIST[i][t], t))
        out.append(j)
        near.append(DIST[i][j])
    return out, near


ASSIGN, NEARD = assign(FIRST)
LOADS = [sum(DEM[i] for i in range(N)
             if ASSIGN[i] == j) for j in range(M)]
ZCOUNT = [sum(1 for i in range(N) if ASSIGN[i] == j)
          for j in range(M)]


def greedy_add():
    chosen, trace = [], []
    while len(chosen) < P:
        j = min((j for j in range(M)
                 if j not in chosen),
                key=lambda j: (set_obj(chosen + [j]), j))
        chosen.append(j)
        trace.append((j, set_obj(chosen)))
    return chosen, trace


def greedy_drop():
    chosen, trace = list(range(M)), []
    while len(chosen) > P:
        j = min(chosen,
                key=lambda j: (set_obj(
                    [x for x in chosen if x != j]), j))
        chosen.remove(j)
        trace.append((j, set_obj(chosen)))
    return chosen, trace


def swap_search(members):
    members = list(members)
    cur, iters = set_obj(members), 0
    while True:
        best = None
        for a in range(len(members)):
            for b in range(M):
                if b in members:
                    continue
                trial = list(members)
                trial[a] = b
                o = set_obj(trial)
                if o < cur - 1e-9 and (best is None
                                       or o < best[0]
                                       - 1e-9):
                    best = (o, a, b)
        if best is None:
            return members, cur, iters
        cur, a, b = best
        members[a] = b
        iters += 1


GREEDY, GTRACE = greedy_add()
GOBJ = set_obj(GREEDY)
SWAPS = [set_obj([x if x != a else b for x in GREEDY])
         for a in GREEDY for b in range(M)
         if b not in GREEDY]
GSET, GSOBJ, GSITER = swap_search(GREEDY)
DROP, DTRACE = greedy_drop()
DOBJ = set_obj(DROP)
NAIVE = list(range(P))
NSET, NOBJ, NITER = swap_search(NAIVE)

# --- run the script ----------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "pmedian.m")],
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
    return got


def take_set(want, width, label):
    """Padded 1-based site set."""
    got = []
    for t in range(width):
        g = take(want[t] + 1 if t < len(want) else 0,
                 f"{label} [{t + 1}]")
        if g:
            got.append(int(g) - 1)
    return got


# Header and instance.
take(N, "n")
take(M, "m")
take(P, "p")
take(TOTAL, "total demand")
take(TOTAL / N, "mean demand")
take(max(DEM), "max demand")
take(min(DEM), "min demand")
for name, vec in (("zx", ZX), ("zy", ZY),
                  ("dem", DEM), ("cx", CX),
                  ("cy", CY)):
    for t, v in enumerate(vec):
        take(v, f"{name} {t + 1}")
for i in range(N):
    for j in range(M):
        take(DIST[i][j], f"D {i + 1},{j + 1}")
nearcand = [min(DIST[i]) for i in range(N)]
nearsite = [DIST[i].index(nearcand[i])
            for i in range(N)]
for i in range(N):
    take(nearcand[i], f"nearest candidate {i + 1}")
for i in range(N):
    take(nearsite[i] + 1, f"nearest site {i + 1}")

# Bound and optimum.
take(LB, "all-open bound")
take(LB / TOTAL, "bound mean")
take(100 * (BEST / LB - 1), "optimum over bound %")
take(sum(nearcand) / N, "mean nearest candidate")
take(max(nearcand), "worst nearest candidate")
take(BEST, "optimum objective")
take(BEST / TOTAL, "optimum mean")
take(sum(NEARD) / N, "mean nearest centre")
take(max(NEARD), "worst zone distance")
take(NEARD.index(max(NEARD)) + 1, "worst zone")
take(len(OPTSOLS), "optimal set count")
gotfirst = take_set(FIRST, 6, "first optimal set")
check(len(gotfirst) == P
      and abs(set_obj(gotfirst) - BEST_MILP)
      <= 1e-6 * BEST,
      "printed optimum not MILP-optimal")
take(RUNNER, "runner-up objective")
take(RUNNER - BEST, "runner-up margin")
take(100 * (RUNNER / BEST - 1), "runner-up margin %")
take(len(NEAR1), "sets within 1%")
take(len(NEAR5), "sets within 5%")
for j in range(M):
    take(FREQ5[j], f"within-5% frequency site {j + 1}")

# Assignment and loads.
for i in range(N):
    take(ASSIGN[i] + 1, f"assignment zone {i + 1}")
for i in range(N):
    take(NEARD[i], f"distance zone {i + 1}")
for i in range(N):
    take(DEM[i] * NEARD[i], f"demand-km zone {i + 1}")
for j in range(M):
    take(LOADS[j], f"load site {j + 1}")
for j in range(M):
    take(ZCOUNT[j], f"zones site {j + 1}")
take(max(LOADS), "largest load")
take(100 * max(LOADS) / TOTAL, "largest load share %")
check(sum(LOADS) == TOTAL, "loads do not sum to total")

# Radius profile.
for r in (2, 3, 4, 5):
    within = [i for i in range(N) if NEARD[i] <= r]
    take(r, f"radius {r}")
    take(len(within), f"r={r} zones")
    take(sum(DEM[i] for i in within), f"r={r} demand")
    take(100 * sum(DEM[i] for i in within) / TOTAL,
         f"r={r} demand %")

# Greedy-add.
for j, o in GTRACE:
    take(j + 1, "greedy-add site")
    take(o, "greedy-add objective")
take_set(sorted(GREEDY), 6, "greedy-add set")
take(GOBJ, "greedy-add final objective")
take(GOBJ - BEST, "greedy-add gap")
take(100 * (GOBJ / BEST - 1), "greedy-add gap %")

# Greedy-add plus swap: the local-optimum trap.
take(len(SWAPS), "swaps evaluated")
take(sum(1 for o in SWAPS if o < GOBJ - 1e-9),
     "improving swaps")
take(min(SWAPS), "best swap objective")
check(all(o > GOBJ for o in SWAPS),
      "greedy set should be swap-trapped")
check(GOBJ > BEST, "greedy set should not be optimal")
take(GSITER, "swap iterations from greedy")
take_set(sorted(GSET), 6, "greedy+swap set")
take(GSOBJ, "greedy+swap objective")
take(100 * (GSOBJ / BEST - 1), "greedy+swap gap %")

# Greedy-drop.
for j, o in DTRACE:
    take(j + 1, "greedy-drop site")
    take(o, "greedy-drop objective")
take_set(sorted(DROP), 6, "greedy-drop set")
take(DOBJ, "greedy-drop objective")
take(DOBJ - BEST, "greedy-drop gap")
take(100 * (DOBJ / BEST - 1), "greedy-drop gap %")
check(abs(DOBJ - BEST) <= 1e-9,
      "greedy-drop should reach the optimum")

# Swap from the naive start.
take(set_obj(NAIVE), "naive start objective")
take(NITER, "swap iterations from naive")
take_set(sorted(NSET), 6, "naive+swap set")
take(NOBJ, "naive+swap objective")
take(100 * (NOBJ / BEST - 1), "naive+swap gap %")

# p-sweep, each optimum also by MILP.
psweep = []
prev = None
for k in range(1, 9):
    kbest, ksols = brute(k)
    kmilp = milp_optimum(k)
    check(abs(kbest - kmilp) <= 1e-6 * kbest,
          f"p={k} MILP disagrees")
    psweep.append((k, kbest))
    take(k, f"p-sweep {k}")
    take(kbest, f"p={k} objective")
    take(kbest / TOTAL, f"p={k} mean")
    take(0 if prev is None else prev - kbest,
         f"p={k} marginal gain")
    take(0 if prev is None
         else 100 * (prev - kbest) / prev,
         f"p={k} marginal %")
    take(len(ksols), f"p={k} optimal count")
    got = take_set(mask_first(ksols), 8, f"p={k} set")
    check(len(got) == k
          and abs(set_obj(got) - kmilp)
          <= 1e-6 * kbest,
          f"p={k} printed set not MILP-optimal")
    prev = kbest

# Eastern demand growth.
eastdem = sum(DEM[i] for i in EAST)
take(len(EAST), "eastern zones")
take(eastdem, "eastern demand")
take(100 * eastdem / TOTAL, "eastern share %")
fsweep = []
for f in (1, 1.25, 1.5, 1.75, 2, 3):
    demf = [DEM[i] * (f if i in EAST else 1)
            for i in range(N)]
    fbest, fsols = brute(P, dem=demf)
    fmilp = milp_optimum(P, dem=demf)
    check(abs(fbest - fmilp) <= 1e-6 * fbest,
          f"f={f} MILP disagrees")
    fset = mask_first(fsols)
    fsweep.append((f, fbest, fset))
    take(f, f"growth f={f}")
    take(fbest, f"f={f} objective")
    take(fbest / (TOTAL + (f - 1) * eastdem),
         f"f={f} mean")
    got = take_set(fset, 6, f"f={f} set")
    check(abs(set_obj(got, demf) - fmilp)
          <= 1e-6 * fbest,
          f"f={f} printed set not MILP-optimal")
    take(1 if list(fset) != list(FIRST) else 0,
         f"f={f} changed flag")

# Exact threshold from the lower envelope.
def parts(members):
    rest = sum(DEM[i] * min(DIST[i][j] for j in members)
               for i in range(N) if i not in EAST)
    east = sum(DEM[i] * min(DIST[i][j] for j in members)
               for i in EAST)
    return rest, east


r0, e0 = parts(FIRST)
fstar, succ = None, None
for s in itertools.combinations(range(M), P):
    rs, es = parts(s)
    if es < e0 - 1e-9:
        f = (rs - r0) / (e0 - es)
        if f > 1 and (fstar is None or f < fstar):
            fstar, succ = f, s
take(fstar, "threshold f*")
take(r0 + fstar * e0, "objective at f*")
take_set(succ, 6, "succeeding set")
take(set_obj(succ), "succeeding set objective at f=1")
# Certify: just below f* the incumbent wins,
# just above it the successor does (MILP).
for f, want in ((fstar - 1e-4, FIRST),
                (fstar + 1e-4, succ)):
    demf = [DEM[i] * (f if i in EAST else 1)
            for i in range(N)]
    check(abs(set_obj(want, demf)
              - milp_optimum(P, dem=demf))
          <= 1e-6 * set_obj(want, demf),
          f"threshold side f={f} not MILP-optimal")

# Site removal, each optimum also by MILP.
removal = []
for j in range(M):
    rbest, rsols = brute(P, banned=j)
    rmilp = milp_optimum(P, banned=j)
    check(abs(rbest - rmilp) <= 1e-6 * rbest,
          f"remove site {j + 1} MILP disagrees")
    removal.append(rbest)
    take(j + 1, f"remove site {j + 1}")
    take(rbest, f"remove {j + 1} objective")
    take(rbest - BEST, f"remove {j + 1} increase")
    take(100 * (rbest / BEST - 1),
         f"remove {j + 1} increase %")
    got = take_set(mask_first(rsols), 6,
                   f"remove {j + 1} set")
    check(j not in got
          and abs(set_obj(got) - rmilp)
          <= 1e-6 * rbest,
          f"remove {j + 1} printed set invalid")

# Forced site, each optimum also by MILP.
forced = []
for j in range(M):
    fbest, _ = brute(P, forced=j)
    fmilp = milp_optimum(P, forced=j)
    check(abs(fbest - fmilp) <= 1e-6 * fbest,
          f"force site {j + 1} MILP disagrees")
    forced.append(fbest)
    take(j + 1, f"force site {j + 1}")
    take(fbest, f"force {j + 1} objective")
    take(100 * (fbest / BEST - 1),
         f"force {j + 1} increase %")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum {BEST:.2f} demand-km at "
      f"{[j + 1 for j in FIRST]} (unique), mean "
      f"{BEST / TOTAL:.4f} km/unit; runner-up "
      f"{RUNNER:.2f} (+{100 * (RUNNER / BEST - 1):.2f}%); "
      f"all-open bound {LB:.2f}.")
print(f"greedy-add {[j + 1 for j in GREEDY]} "
      f"{GOBJ:.2f} (+{100 * (GOBJ / BEST - 1):.2f}%), "
      f"swap-trapped: 0/{len(SWAPS)} improving swaps, "
      f"best swap {min(SWAPS):.2f}; greedy-drop "
      f"{DOBJ:.2f} (optimal); swap from {{1,2,3,4}} "
      f"{NOBJ:.2f} in {NITER} iteration(s).")
print("p-sweep "
      + ", ".join(f"p={k}:{o:.1f}" for k, o in psweep)
      + ".")
print("eastern growth "
      + ", ".join(f"f={f}:{o:.1f}"
                  f"{[j + 1 for j in s]}"
                  for f, o, s in fsweep)
      + f"; threshold f*={fstar:.6f} to "
      f"{[j + 1 for j in succ]}.")
print("site removal increase % "
      + ", ".join(f"{j + 1}:"
                  f"{100 * (o / BEST - 1):.2f}"
                  for j, o in enumerate(removal))
      + ".")
print("forced site increase % "
      + ", ".join(f"{j + 1}:"
                  f"{100 * (o / BEST - 1):.2f}"
                  for j, o in enumerate(forced))
      + ".")
print(f"printed numbers {len(printed)}.")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
