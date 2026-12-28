#!/usr/bin/env python3
"""Independent witness for setcoverloc.m
(location set covering: 16 demand zones,
12 candidate ambulance-station sites,
response standard 5 km; exact optimum by
subset enumeration in the script, packing
lower bound, two greedy heuristics,
secondary backup/distance criteria among
the optima, maximal-covering contrast,
backup-coverage variant, standard and
site-removal sensitivity; synthetic
instance).

The instance (coordinates and demands) is
parsed out of setcoverloc.m and
cross-checked against the constants below.
Every printed value is recomputed or
certified by routes different from the
script's:

  * optima (primary, backup variant,
    standard sweep, site removal) by
    integer linear programming
    (scipy.optimize.milp): x[j] binary,
    minimise sum x subject to every zone
    covered at least its required number
    of times -- where the script enumerates
    all 4096 subsets as one matrix product;
  * counts of optimal sets, site
    frequencies, maximal-covering values
    per p and the packing bound by explicit
    itertools.combinations enumeration,
    where the script uses bitmask matrices;
    "first" sets are checked in mask order
    as documented, and also certified
    directly (feasible, of optimal size);
  * distances, coverage, greedy runs and
    nearest-station statistics recomputed
    from the coordinates with plain loops.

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
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            milp)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "setcoverloc.m"),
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
S = scalar("S")
ZX = vector("zx")
ZY = vector("zy")
DEM = [int(v) for v in vector("dem")]
CX = vector("cx")
CY = vector("cy")
check((N, M, S) == (16, 12, 5), "header drifted")
check(ZX == [2, 2, 2, 6, 6, 6, 10, 10, 10, 14,
             14, 14, 18, 18, 18, 12], "zx drifted")
check(ZY == [2, 7, 12, 3, 8, 13, 2, 7, 12, 3,
             8, 13, 2, 7, 12, 5], "zy drifted")
check(DEM == [42, 35, 28, 55, 70, 40, 48, 85,
              62, 38, 66, 45, 30, 52, 36, 58],
      "demands drifted")
check(CX == [3, 3, 7, 7, 11, 11, 15, 15, 18, 5,
             13, 9], "cx drifted")
check(CY == [4, 10, 5, 11, 4, 10, 5, 11, 7, 13,
             13, 8], "cy drifted")
TOTAL = sum(DEM)
DIST = [[math.hypot(ZX[i] - CX[j], ZY[i] - CY[j])
         for j in range(M)] for i in range(N)]


def coverage(std):
    return [[1 if DIST[i][j] <= std else 0
             for j in range(M)] for i in range(N)]


A = coverage(S)
COV = [[j for j in range(M) if A[i][j]]
       for i in range(N)]


def ilp_optimum(amat, req, banned=None):
    """Min stations covering zone i >= req[i]
    times, by ILP; None when infeasible."""
    rows, lo, hi = [], [], []
    for i in range(N):
        rows.append([float(amat[i][j])
                     for j in range(M)])
        lo.append(req[i])
        hi.append(np.inf)
    bounds_hi = [1.0] * M
    if banned is not None:
        bounds_hi[banned] = 0.0
    res = milp(c=np.ones(M),
               integrality=np.ones(M),
               bounds=Bounds(0, bounds_hi),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)))
    if not res.success:
        return None
    return int(round(res.fun))


def all_optima(amat, req, banned=None):
    """(optimum, [optimal sets]) by explicit
    combination enumeration, smallest size
    first; sets in lexicographic order."""
    sites = [j for j in range(M) if j != banned]
    for k in range(len(sites) + 1):
        sols = []
        for s in itertools.combinations(sites, k):
            if all(sum(amat[i][j] for j in s)
                   >= req[i] for i in range(N)):
                sols.append(s)
        if sols:
            return k, sols
    return None, []


def mask_first(sols):
    """First set in mask order (bit j = site j),
    as the script documents."""
    return min(sols,
               key=lambda s: sum(1 << j for j in s))


def cov_counts(s):
    return [sum(1 for j in s if A[i][j])
            for i in range(N)]


def near_stats(s):
    near = [min(DIST[i][j] for j in s)
            for i in range(N)]
    return (sum(near) / N,
            sum(DEM[i] * near[i]
                for i in range(N)) / TOTAL,
            max(near))


OPT_ILP = ilp_optimum(A, [1] * N)
OPT, OPTSOLS = all_optima(A, [1] * N)
check(OPT == OPT_ILP, "ILP optimum disagrees")
FIRST = mask_first(OPTSOLS)
FREQ = [sum(1 for s in OPTSOLS if j in s)
        for j in range(M)]
ESSENTIAL = [j for j in range(M)
             if FREQ[j] == len(OPTSOLS)]

# Packing bound by combination enumeration.
PACKLB, PACKS = 0, []
for r in range(N, 0, -1):
    packs = [s for s in
             itertools.combinations(range(N), r)
             if all(not (set(COV[s[a]])
                         & set(COV[s[b]]))
                    for a in range(r)
                    for b in range(a + 1, r))]
    if packs:
        PACKLB, PACKS = r, packs
        break
PACKFIRST = mask_first(PACKS)

# Maximal covering per p.
PSWEEP = []
for p in range(1, 7):
    bestz = bestd = -1
    bestset = None
    for s in itertools.combinations(range(M), p):
        cc = cov_counts(s)
        zd = sum(1 for c in cc if c >= 1)
        dd = sum(DEM[i] for i in range(N)
                 if cc[i] >= 1)
        if zd > bestz:
            bestz = zd
        if dd > bestd or (dd == bestd and
                          sum(1 << j for j in s)
                          < sum(1 << j
                                for j in bestset)):
            bestd, bestset = dd, s
    PSWEEP.append((p, bestz, bestd, bestset))


def greedy(by_demand):
    uncovered = set(range(N))
    chosen = []
    while uncovered:
        def gain(j):
            return sum((DEM[i] if by_demand else 1)
                       for i in uncovered
                       if A[i][j])
        gj = max(range(M), key=lambda j: (gain(j), -j))
        chosen.append(gj)
        uncovered = {i for i in uncovered
                     if not A[i][gj]}
    return chosen


GREEDY = [greedy(False), greedy(True)]

# --- run the script ----------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "setcoverloc.m")],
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
    """Padded 1-based site/zone set."""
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
take(S, "S")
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
for i in range(N):
    for j in range(M):
        take(A[i][j], f"A {i + 1},{j + 1}")
zoneopts = [len(COV[i]) for i in range(N)]
sitezones = [sum(A[i][j] for i in range(N))
             for j in range(M)]
sitedem = [sum(DEM[i] for i in range(N) if A[i][j])
           for j in range(M)]
for i in range(N):
    take(zoneopts[i], f"zone options {i + 1}")
for j in range(M):
    take(sitezones[j], f"site zones {j + 1}")
for j in range(M):
    take(sitedem[j], f"site demand {j + 1}")
take(sum(sitezones) / (N * M), "coverage density")
take(sum(zoneopts) / N, "mean options")
sole = [i for i in range(N) if zoneopts[i] == 1]
take(len(sole), "sole-cover zones")
take_set(sole, 4, "sole zones")
take_set([COV[i][0] for i in sole], 4, "sole sites")

# Bounds.
countlb = math.ceil(N / max(sitezones))
demlb = math.ceil(TOTAL / max(sitedem))
take(countlb, "counting bound")
take(demlb, "demand counting bound")
take(PACKLB, "packing bound")
gotpack = take_set(PACKFIRST, 8, "first packing")
check(all(not (set(COV[gotpack[a]])
               & set(COV[gotpack[b]]))
          for a in range(len(gotpack))
          for b in range(a + 1, len(gotpack))),
      "printed packing shares a covering site")
take(len(PACKS), "largest packing count")
take(max(countlb, demlb, PACKLB), "combined bound")
check(PACKLB == OPT,
      "packing bound should certify the optimum")
check(countlb < OPT,
      "counting bound should fall short")

# Optimum.
take(OPT, "optimum stations")
take(len(OPTSOLS), "optimal set count")
gotfirst = take_set(FIRST, 8, "first optimal set")
check(all(c >= 1 for c in cov_counts(gotfirst)),
      "printed optimum leaves a zone uncovered")
for j in range(M):
    take(FREQ[j], f"frequency site {j + 1}")
take_set(ESSENTIAL, 6, "essential sites")
take(len(ESSENTIAL), "essential count")

# First optimum detail.
cc = cov_counts(FIRST)
for i in range(N):
    take(cc[i], f"coverage count zone {i + 1}")
take(sum(1 for c in cc if c >= 2), "double zones")
take(sum(DEM[i] for i in range(N) if cc[i] >= 2),
     "double demand")
avgd, wavgd, worstd = near_stats(FIRST)
take(avgd, "mean nearest distance")
take(wavgd, "weighted nearest distance")
take(worstd, "worst nearest distance")

# Secondary criteria among optima.
back = {}
for s in OPTSOLS:
    ccs = cov_counts(s)
    back[s] = (sum(DEM[i] for i in range(N)
                   if ccs[i] >= 2),
               sum(1 for c in ccs if c >= 2))
bestback = max(v[0] for v in back.values())
backset = mask_first([s for s in OPTSOLS
                      if back[s][0] == bestback])
take(bestback, "max backup demand")
take_set(backset, 8, "max-backup set")
take(back[backset][1], "max-backup double zones")
wstats = {s: near_stats(s)[1] for s in OPTSOLS}
bestw = min(wstats.values())
wset = mask_first([s for s in OPTSOLS
                   if abs(wstats[s] - bestw) < 1e-12])
take(bestw, "min weighted distance")
take_set(wset, 8, "min-distance set")
take(back[wset][0], "min-distance backup demand")
check(backset != wset,
      "secondary optima should differ")

# Maximal-covering contrast.
for p, bestz, bestd, bestset in PSWEEP:
    take(p, f"p={p}")
    take(bestz, f"p={p} max zones")
    take(bestd, f"p={p} max demand")
    take(100 * bestd / TOTAL, f"p={p} demand %")
    take_set(bestset, 6, f"p={p} demand set")

# Greedy heuristics.
for g, chosen in enumerate(GREEDY, start=1):
    take(len(chosen), f"G{g} stations")
    take(len(chosen) - OPT, f"G{g} gap")
    take(100 * (len(chosen) - OPT) / OPT, f"G{g} gap %")
    take_set(chosen, 8, f"G{g} chosen")
    check(all(c >= 1 for c in cov_counts(chosen)),
          f"G{g} leaves a zone uncovered")

# Backup-coverage variant.
backup_sweep = []
for thr in (50, 60, 70):
    req = [2 if DEM[i] >= thr else 1
           for i in range(N)]
    bopt_ilp = ilp_optimum(A, req)
    bopt, bsols = all_optima(A, req)
    check(bopt == bopt_ilp,
          f"backup thr={thr} ILP disagrees")
    backup_sweep.append((thr, bopt))
    take(thr, f"backup thr {thr}")
    take(sum(1 for d in DEM if d >= thr),
         f"backup thr {thr} double zones")
    take(bopt, f"backup thr {thr} optimum")
    take(len(bsols), f"backup thr {thr} count")
    got = take_set(mask_first(bsols), 8,
                   f"backup thr {thr} set")
    check(all(cov_counts(got)[i] >= req[i]
              for i in range(N)),
          f"backup thr {thr} set violates req")

# Standard sweep.
std_sweep = []
for std in (4, 4.5, 5, 5.5, 6):
    amat = coverage(std)
    req = [1] * N
    sopt_ilp = ilp_optimum(amat, req)
    sopt, ssols = all_optima(amat, req)
    check(sopt == sopt_ilp,
          f"S={std} ILP disagrees")
    std_sweep.append((std, sopt))
    take(std, f"S sweep {std}")
    take(sum(1 for i in range(N)
             if not any(amat[i])),
         f"S={std} uncovered zones")
    take(1 if sopt is not None else 0,
         f"S={std} feasible")
    take(sopt or 0, f"S={std} optimum")
    take(len(ssols), f"S={std} optimal count")

# Site-removal sweep.
drop_sweep = []
for j in range(M):
    ropt_ilp = ilp_optimum(A, [1] * N, banned=j)
    ropt, _ = all_optima(A, [1] * N, banned=j)
    check(ropt == ropt_ilp,
          f"drop site {j + 1} ILP disagrees")
    drop_sweep.append(ropt)
    take(j + 1, f"drop site {j + 1}")
    take(1 if ropt is not None else 0,
         f"drop {j + 1} feasible")
    take(ropt or 0, f"drop {j + 1} optimum")
    take(ropt - OPT if ropt is not None else -1,
         f"drop {j + 1} increase")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum {OPT} stations, {len(OPTSOLS)} "
      f"optimal sets, first "
      f"{[j + 1 for j in FIRST]}; packing bound "
      f"{PACKLB} certifies it, counting bound "
      f"{countlb}; essential sites "
      f"{[j + 1 for j in ESSENTIAL]}.")
print(f"greedy G1 {len(GREEDY[0])} stations "
      f"{[j + 1 for j in GREEDY[0]]}, G2 "
      f"{len(GREEDY[1])} "
      f"{[j + 1 for j in GREEDY[1]]} "
      f"(gap {len(GREEDY[0]) - OPT}).")
print("maximal covering "
      + ", ".join(f"p={p}:{bestz} zones/"
                  f"{bestd} demand"
                  for p, bestz, bestd, _ in PSWEEP)
      + ".")
print(f"secondary: max backup demand {bestback} "
      f"at {[j + 1 for j in backset]}; min "
      f"weighted distance {bestw:.6f} at "
      f"{[j + 1 for j in wset]} (backup "
      f"{back[wset][0]}).")
print("backup sweep "
      + ", ".join(f"thr={t}:{k}"
                  for t, k in backup_sweep) + ".")
print("standard sweep "
      + ", ".join(f"S={s}:{k if k else 'infeasible'}"
                  for s, k in std_sweep) + ".")
print("site removal "
      + ", ".join(f"{j + 1}:"
                  f"{k if k else 'infeasible'}"
                  for j, k in enumerate(drop_sweep))
      + ".")
print(f"printed numbers {len(printed)}.")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
