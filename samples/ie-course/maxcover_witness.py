#!/usr/bin/env python3
"""Independent witness for maxcover.m (maximal covering
location problem, Church and ReVelle 1974: place p = 3
stations at 10 candidate sites so the demand of 14
nodes within response radius R = 4 km is maximised,
against standalone top-p, greedy add, greedy + steepest
1-swap, multi-start swap and the exact p-median set
scored on coverage, with fleet-size (p = 1..8, ending
in the location set covering answer), radius, backup-
coverage pricing and leave-one-node-out robustness
blocks).

The instance (cust, cand, p, R) is parsed out of
maxcover.m and cross-checked against the constants
below, so script and witness cannot silently disagree
about the data.  Everything else is recomputed
independently from the specification in the .m header,
by different means where the script had a choice:

  * coverage decided by exact integer squared
    distances against the exact rational R^2 (the
    script compares floating-point Euclidean distances
    against R);
  * exact optima by itertools.combinations over site
    sets (the script enumerates 2^m subset masks),
    with optimal-set counts and lexicographically
    smallest optima;
  * independent mixed-integer formulations solved by
    SciPy/HiGHS milp: the MCLP at every fleet size
    p = 1..8 (binary site variables y, binary covered
    variables z, z(i) <= sum of y over sites covering
    i, sum y = p), the LSCP as a set-covering MILP
    (minimise sum y subject to every node covered),
    the radius-4.5 MCLP, and the lambda = 0.75 backup
    objective with a second indicator b(i) <=
    (sum of y covering i)/2;
  * heuristics rebuilt from the specification, with
    certificates: the optimum is unique, greedy beats
    its submodular guarantee fraction 1 - (1 - 1/p)^p
    yet stays strictly below the optimum, the 1-swap
    end point is certified pairwise locally optimal
    (every single exchange checked) and still below
    the optimum, some multi-start run reaches the
    optimum, the standalone set wastes demand on
    overlap, the exact p-median set coincides with the
    covering optimum on this instance while the exact
    p-centre set does not, coverage is monotone in p
    and in R with nonincreasing fleet marginals on
    this instance, the main optimum carries zero backup
    demand while the standalone set is the exact
    backup maximiser, and the lambda = 0.5 tie between
    the covering optimum and the backup set is counted
    exactly.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction as Fr

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "maxcover.m"),
           encoding="utf-8").read()

CUST = [(13, 0, 60), (0, 3, 80), (7, 7, 60), (8, 13, 20),
        (2, 3, 100), (11, 7, 100), (0, 10, 60),
        (2, 5, 100), (11, 1, 80), (13, 3, 20),
        (6, 5, 100), (10, 1, 60), (4, 5, 100),
        (13, 13, 100)]
CAND = [(0, 11), (1, 4), (12, 6), (11, 5), (13, 9),
        (5, 3), (8, 9), (5, 1), (10, 0), (8, 8)]
P_MAIN = 3
R_MAIN = Fr(4)
N = len(CUST)
M = len(CAND)
DEM = [c[2] for c in CUST]
TOTAL = sum(DEM)
RADII = [Fr(5, 2), Fr(3), Fr(7, 2), Fr(4), Fr(9, 2),
         Fr(5), Fr(6)]
LAMBDAS = [Fr(0), Fr(1, 4), Fr(1, 2), Fr(3, 4), Fr(1)]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
def parse_matrix(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC,
                  re.M | re.S)
    rows = []
    for row in m.group(1).split(";"):
        vals = row.split()
        if vals:
            rows.append(tuple(int(v) for v in vals))
    return rows


check(parse_matrix("cust") == CUST,
      "cust in .m disagrees")
check(parse_matrix("cand") == CAND,
      "cand in .m disagrees")
check(int(re.search(r"^p = ([0-9]+);", SRC, re.M)
          .group(1)) == P_MAIN, "p in .m disagrees")
check(Fr(re.search(r"^R = ([0-9.]+);", SRC, re.M)
         .group(1)) == R_MAIN, "R in .m disagrees")

# --- exact geometry ---------------------------------
# Squared distances are integers; coverage at radius R
# is D2 <= R^2 with R exact rational, no floating point.
D2 = [[(CUST[i][0] - CAND[j][0]) ** 2
       + (CUST[i][1] - CAND[j][1]) ** 2
       for j in range(M)] for i in range(N)]
DIST = [[math.sqrt(D2[i][j]) for j in range(M)]
        for i in range(N)]


def cover_matrix(radius):
    r2 = radius * radius
    return [[1 if D2[i][j] <= r2 else 0
             for j in range(M)] for i in range(N)]


COVER = cover_matrix(R_MAIN)


def hits_of(cover, site_set):
    return [sum(cover[i][j] for j in site_set)
            for i in range(N)]


def covered(cover, dem, site_set):
    return sum(dem[i] for i in range(N)
               if any(cover[i][j] for j in site_set))


def backup_of(cover, dem, site_set):
    h = hits_of(cover, site_set)
    return sum(dem[i] for i in range(N) if h[i] >= 2)


def exact_cover(cover, dem, pp):
    """(best covered, lexicographically smallest optimal
    set, number of optimal sets) by combinations."""
    best = -1
    arg = None
    cnt = 0
    for s in itertools.combinations(range(M), pp):
        v = covered(cover, dem, s)
        if v > best:
            best, arg, cnt = v, s, 1
        elif v == best:
            cnt += 1
    return best, arg, cnt


def greedy(cover, dem, pp, start=()):
    """Greedy add; returns (set, trace of (site, gain,
    cumulative) for the steps taken here)."""
    site_set = list(start)
    cur = covered(cover, dem, site_set)
    trace = []
    while len(site_set) < pp:
        j = max((j for j in range(M) if j not in site_set),
                key=lambda j: (
                    covered(cover, dem, site_set + [j]), -j))
        new = covered(cover, dem, site_set + [j])
        trace.append((j, new - cur, new))
        site_set.append(j)
        cur = new
    return tuple(sorted(site_set)), trace


def swap_improve(cover, dem, site_set):
    """Steepest 1-swap descent, ties to the first pair
    in out-ascending, in-ascending order."""
    site_set = tuple(sorted(site_set))
    steps = 0
    while True:
        cur = covered(cover, dem, site_set)
        best_v, best_set = cur, None
        for a in site_set:
            for b in range(M):
                if b in site_set:
                    continue
                trial = tuple(sorted(
                    [x for x in site_set if x != a] + [b]))
                v = covered(cover, dem, trial)
                if v > best_v:
                    best_v, best_set = v, trial
        if best_set is None:
            return site_set, steps
        site_set, steps = best_set, steps + 1


def stats(cover, dem, site_set):
    h = hits_of(cover, site_set)
    covd = sum(dem[i] for i in range(N) if h[i] >= 1)
    once = sum(dem[i] for i in range(N) if h[i] == 1)
    backup = sum(dem[i] for i in range(N) if h[i] >= 2)
    nearest = [min(DIST[i][j] for j in site_set)
               for i in range(N)]
    wmean = sum(dem[i] * nearest[i]
                for i in range(N)) / sum(dem)
    return (covd, once, backup, wmean, max(nearest),
            sum(1 for i in range(N) if h[i] == 0))


opt_cov, opt_set, opt_cnt = exact_cover(COVER, DEM, P_MAIN)
check(opt_cnt == 1, f"optimum not unique: {opt_cnt} sets")
check(all(any(COVER[i][j] for j in range(M))
          for i in range(N)),
      "some node uncoverable by every candidate")

standalone = [covered(COVER, DEM, (j,)) for j in range(M)]
standalone_set = tuple(sorted(
    sorted(range(M), key=lambda j: (-standalone[j], j))
    [:P_MAIN]))
greedy_set, greedy_trace = greedy(COVER, DEM, P_MAIN)
swap_set, swap_steps = swap_improve(COVER, DEM, greedy_set)

multi = []
for s in range(M):
    g_set, _ = greedy(COVER, DEM, P_MAIN, start=(s,))
    end_set, steps = swap_improve(COVER, DEM, g_set)
    multi.append((end_set, covered(COVER, DEM, end_set),
                  steps))
best_multi_cov = max(v for _, v, _ in multi)
best_multi_set = min(s for s, v, _ in multi
                     if v == best_multi_cov)
best_multi_steps = next(st for s, v, st in multi
                        if s == best_multi_set
                        and v == best_multi_cov)

median_set = min(
    itertools.combinations(range(M), P_MAIN),
    key=lambda s: (sum(DEM[i] * min(DIST[i][j] for j in s)
                       for i in range(N)), s))
centre_set = min(
    itertools.combinations(range(M), P_MAIN),
    key=lambda s: (max(min(DIST[i][j] for j in s)
                       for i in range(N)), s))

policy_sets = [standalone_set, greedy_set, swap_set,
               best_multi_set, median_set, opt_set]
policy_steps = [0, 0, swap_steps, best_multi_steps, 0, 0]
policy_cov = [covered(COVER, DEM, s) for s in policy_sets]

# certificates on the policies
check(policy_cov[0] < policy_cov[1] < policy_cov[2]
      < opt_cov,
      "standalone/greedy/swap/optimum order unexpected")
check(policy_cov[3] == opt_cov,
      "multi-start does not reach the optimum")
check(any(v == opt_cov for _, v, _ in multi),
      "no multi-start run reaches the optimum")
check(all(v <= opt_cov for _, v, _ in multi),
      "a multi-start run beats the optimum")
frac = 1 - (1 - Fr(1, P_MAIN)) ** P_MAIN
check(Fr(policy_cov[1]) >= frac * opt_cov,
      "greedy below its submodular guarantee")
check(Fr(policy_cov[1], opt_cov) > frac,
      "greedy not strictly above the guarantee floor")
# swap end point and optimum are pairwise locally optimal
for label, s in (("swap", swap_set), ("optimum", opt_set)):
    cur = covered(COVER, DEM, s)
    for a in s:
        for b in range(M):
            if b not in s:
                trial = tuple(sorted(
                    [x for x in s if x != a] + [b]))
                check(covered(COVER, DEM, trial) <= cur,
                      f"{label} set improved by swap "
                      f"{a + 1}->{b + 1}")
check(sum(standalone[j] for j in standalone_set)
      > policy_cov[0],
      "standalone set has no overlap waste")
check(median_set == opt_set,
      "p-median set no longer coincides with optimum")
check(centre_set != opt_set
      and covered(COVER, DEM, centre_set) < opt_cov,
      "p-centre set unexpectedly matches the optimum")
check(backup_of(COVER, DEM, opt_set) == 0,
      "optimum carries backup demand")
max_backup = max(backup_of(COVER, DEM, s)
                 for s in itertools.combinations(
                     range(M), P_MAIN))
check(backup_of(COVER, DEM, standalone_set) == max_backup,
      "standalone set is not the backup maximiser")

# --- independent MILP formulations (SciPy/HiGHS) ----
def milp_mclp(cover, pp):
    """Max covered demand: y site, z covered binaries."""
    c_obj = np.concatenate([np.zeros(M),
                            -np.array(DEM, dtype=float)])
    rows, lb, ub = [], [], []
    for i in range(N):  # z(i) - sum_{j covers i} y(j) <= 0
        row = np.zeros(M + N)
        row[M + i] = 1.0
        for j in range(M):
            if cover[i][j]:
                row[j] = -1.0
        rows.append(row)
        lb.append(-np.inf)
        ub.append(0.0)
    row = np.zeros(M + N)  # sum y = pp
    row[:M] = 1.0
    rows.append(row)
    lb.append(float(pp))
    ub.append(float(pp))
    res = milp(c_obj, integrality=np.ones(M + N),
               bounds=Bounds(np.zeros(M + N),
                             np.ones(M + N)),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lb),
                   np.array(ub)))
    check(res.success, f"MCLP MILP p={pp} failed")
    return -res.fun, tuple(j for j in range(M)
                            if res.x[j] > 0.5)


milp_cov, milp_set = milp_mclp(COVER, P_MAIN)
check(abs(milp_cov - opt_cov) < 1e-6,
      f"MILP optimum {milp_cov} != brute {opt_cov}")
check(milp_set == opt_set,
      f"MILP set {milp_set} != brute {opt_set}")

# LSCP as set-covering MILP: min sum y, every node hit
rows = []
for i in range(N):
    row = np.zeros(M)
    for j in range(M):
        if COVER[i][j]:
            row[j] = -1.0
    rows.append(row)
res = milp(np.ones(M), integrality=np.ones(M),
           bounds=Bounds(np.zeros(M), np.ones(M)),
           constraints=LinearConstraint(
               np.array(rows), np.full(N, -np.inf),
               np.full(N, -1.0)))
check(res.success, "LSCP MILP failed")
lscp_milp_p = round(res.fun)

# lambda backup MILP at lambda = 0.75
lam = Fr(3, 4)
c_obj = np.concatenate([np.zeros(M),
                        -np.array(DEM, dtype=float),
                        -float(lam)
                        * np.array(DEM, dtype=float)])
rows, lb, ub = [], [], []
for i in range(N):
    row = np.zeros(M + 2 * N)
    row[M + i] = 1.0
    for j in range(M):
        if COVER[i][j]:
            row[j] = -1.0
    rows.append(row)
    lb.append(-np.inf)
    ub.append(0.0)
    row = np.zeros(M + 2 * N)
    row[M + N + i] = 2.0
    for j in range(M):
        if COVER[i][j]:
            row[j] = -1.0
    rows.append(row)
    lb.append(-np.inf)
    ub.append(0.0)
row = np.zeros(M + 2 * N)
row[:M] = 1.0
rows.append(row)
lb.append(float(P_MAIN))
ub.append(float(P_MAIN))
res = milp(c_obj, integrality=np.ones(M + 2 * N),
           bounds=Bounds(np.zeros(M + 2 * N),
                         np.ones(M + 2 * N)),
           constraints=LinearConstraint(
               np.array(rows), np.array(lb), np.array(ub)))
check(res.success, "backup MILP failed")
backup_milp_obj = -res.fun
backup_milp_set = tuple(j for j in range(M)
                        if res.x[j] > 0.5)

# --- expected printed values ------------------------
expected = [N, M, P_MAIN, float(R_MAIN), TOTAL,
            TOTAL / N, min(DEM), max(DEM),
            covered(COVER, DEM, tuple(range(M))),
            sum(1 for i in range(N)
                if any(COVER[i][j] for j in range(M)))]
expected += [c[0] for c in CUST]
expected += [c[1] for c in CUST]
expected += DEM
expected += [c[0] for c in CAND]
expected += [c[1] for c in CAND]
for i in range(N):
    expected += COVER[i]
expected += standalone
expected += [min(DIST[i]) for i in range(N)]

for site, gain, cum in greedy_trace:
    expected += [site + 1, gain, cum]

for pid in range(6):
    s = policy_sets[pid]
    covd, once, backup, wmean, maxnear, n_unc = stats(
        COVER, DEM, s)
    check(covd == policy_cov[pid],
          f"policy {pid + 1} stats disagree")
    check(once + backup == covd,
          f"policy {pid + 1} once+backup != covered")
    expected += [pid + 1]
    expected += [j + 1 for j in s]
    expected += [covd, TOTAL - covd,
                 100 * covd / TOTAL,
                 opt_cov - covd,
                 100 * (opt_cov - covd) / opt_cov,
                 once, backup, wmean, maxnear, n_unc,
                 policy_steps[pid]]

expected += [float(frac), float(frac * opt_cov),
             policy_cov[1] / opt_cov]

for s in range(M):
    end_set, v, _ = multi[s]
    expected += [s + 1] + [j + 1 for j in end_set] + [v]

# fleet-size block, with MILP cross-check at every p
fleet = []
prev = 0
for pp in range(1, 9):
    c_exact, s_exact, cnt = exact_cover(COVER, DEM, pp)
    g_set, _ = greedy(COVER, DEM, pp)
    g_cov = covered(COVER, DEM, g_set)
    m_cov, _ = milp_mclp(COVER, pp)
    check(abs(m_cov - c_exact) < 1e-6,
          f"fleet p={pp} MILP {m_cov} != brute {c_exact}")
    fleet.append((pp, c_exact, s_exact, cnt, g_cov))
    expected += [pp, c_exact, 100 * c_exact / TOTAL,
                 c_exact - prev, g_cov,
                 100 * (c_exact - g_cov) / c_exact, cnt]
    expected += [j + 1 for j in s_exact]
    expected += [0] * (8 - pp)
    prev = c_exact
check(all(fleet[i][1] <= fleet[i + 1][1]
          for i in range(7)),
      "fleet coverage not monotone in p")
marginals = [fleet[0][1]] + [fleet[i + 1][1] - fleet[i][1]
                             for i in range(7)]
check(all(marginals[i] >= marginals[i + 1]
          for i in range(7)),
      "fleet marginals not nonincreasing on instance")
check(all(fleet[pp - 1][4] < fleet[pp - 1][1]
          for pp in range(2, 7)),
      "greedy should trail exact for p = 2..6")
check(fleet[0][4] == fleet[0][1]
      and fleet[6][4] == fleet[6][1]
      and fleet[7][4] == fleet[7][1],
      "greedy should match exact at p = 1, 7, 8")

lscp = next(f for f in fleet if f[1] == TOTAL)
check(lscp[0] == lscp_milp_p,
      f"LSCP fleet {lscp[0]} != MILP {lscp_milp_p}")
check(all(f[1] < TOTAL for f in fleet if f[0] < lscp[0]),
      "smaller fleet already covers everything")
expected += [lscp[0], lscp[3]]
expected += [j + 1 for j in lscp[2]]
expected += [lscp[1]]

# radius block
radius_rows = []
for radius in RADII:
    cov_r = cover_matrix(radius)
    c_exact, s_exact, cnt = exact_cover(cov_r, DEM, P_MAIN)
    g_set, _ = greedy(cov_r, DEM, P_MAIN)
    g_cov = covered(cov_r, DEM, g_set)
    radius_rows.append((radius, c_exact, s_exact, cnt,
                        g_cov))
    expected += [float(radius), c_exact]
    expected += [j + 1 for j in s_exact]
    expected += [cnt, g_cov,
                 100 * (c_exact - g_cov) / c_exact]
check(all(radius_rows[i][1] <= radius_rows[i + 1][1]
          for i in range(len(RADII) - 1)),
      "exact coverage not monotone in radius")
m_cov, _ = milp_mclp(cover_matrix(Fr(9, 2)), P_MAIN)
check(abs(m_cov - radius_rows[4][1]) < 1e-6,
      "radius 4.5 MILP disagrees with brute force")

# backup block
backup_rows = []
for lam_v in LAMBDAS:
    vals = [(covered(COVER, DEM, s)
             + lam_v * backup_of(COVER, DEM, s), s)
            for s in itertools.combinations(range(M),
                                            P_MAIN)]
    obj = max(v for v, _ in vals)
    arg = min(s for v, s in vals if v == obj)
    cnt = sum(1 for v, _ in vals if v == obj)
    backup_rows.append((lam_v, obj, arg, cnt))
    expected += [float(lam_v), float(obj)]
    expected += [j + 1 for j in arg]
    expected += [covered(COVER, DEM, arg),
                 backup_of(COVER, DEM, arg)]
check(backup_rows[2][3] == 2,
      "lambda = 0.5 should tie exactly two sets")
check(abs(backup_milp_obj - float(backup_rows[3][1]))
      < 1e-6,
      "lambda 0.75 MILP objective disagrees")
check(backup_milp_set == backup_rows[3][2],
      "lambda 0.75 MILP set disagrees")
check(backup_rows[0][2] == opt_set
      and backup_rows[4][2] == standalone_set,
      "backup block endpoints unexpected")

# robustness block
keep = 0
loo_rows = []
for i in range(N):
    dem2 = DEM[:]
    dem2[i] = 0
    c_exact, s_exact, _ = exact_cover(COVER, dem2, P_MAIN)
    same = 1 if s_exact == opt_set else 0
    keep += same
    loo_rows.append((i, c_exact, s_exact, same))
    expected += [i + 1, c_exact]
    expected += [j + 1 for j in s_exact]
    expected += [same]
expected += [keep]
check(0 < keep < N,
      "leave-one-out should keep the set sometimes "
      "and flip it sometimes")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "maxcover.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    if float(want).is_integer():
        check(got == want,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (exact "
      "integer squared-distance coverage, combinations "
      "brute force with optimal-set counts, independent "
      "SciPy/HiGHS MILP formulations for the MCLP at "
      "every fleet size, the LSCP set cover, radius 4.5 "
      "and the lambda backup objective, heuristic "
      "rebuilds, uniqueness / submodular-bound / "
      "pairwise-local-optimality / overlap / monotonicity "
      "certificates; integers exact, other values rel. "
      "tol. 1e-6).")
print(f"MCLP optimum {opt_cov} of {TOTAL} "
      f"({100 * opt_cov / TOTAL:.6f}%) at sites "
      f"{tuple(j + 1 for j in opt_set)}, unique; "
      f"uncovered {TOTAL - opt_cov}.")
names = ["standalone top-p", "greedy add",
         "greedy + 1-swap", "multi-start swap",
         "exact p-median set"]
for i, name in enumerate(names):
    print(f"{name}: sites "
          f"{tuple(j + 1 for j in policy_sets[i])}, "
          f"covered {policy_cov[i]}, shortfall "
          f"{opt_cov - policy_cov[i]} "
          f"({100 * (opt_cov - policy_cov[i]) / opt_cov:.6f}%).")
print(f"greedy guarantee fraction {float(frac):.6f}, "
      f"floor {float(frac * opt_cov):.6f}, greedy ratio "
      f"{policy_cov[1] / opt_cov:.6f}.")
for pp, c_exact, s_exact, cnt, g_cov in fleet:
    print(f"fleet p={pp}: exact {c_exact} "
          f"({100 * c_exact / TOTAL:.4f}%), greedy "
          f"{g_cov}, optimal sets {cnt}, lex smallest "
          f"{tuple(j + 1 for j in s_exact)}.")
print(f"LSCP: {lscp[0]} stations for full coverage, "
      f"{lscp[3]} optimal sets, lex smallest "
      f"{tuple(j + 1 for j in lscp[2])}.")
for radius, c_exact, s_exact, cnt, g_cov in radius_rows:
    print(f"R={float(radius):g}: exact {c_exact} at "
          f"{tuple(j + 1 for j in s_exact)} "
          f"({cnt} optimal), greedy {g_cov}.")
for lam_v, obj, arg, cnt in backup_rows:
    print(f"lambda={float(lam_v):g}: objective "
          f"{float(obj):g} at "
          f"{tuple(j + 1 for j in arg)}, covered "
          f"{covered(COVER, DEM, arg)}, backup "
          f"{backup_of(COVER, DEM, arg)}, "
          f"{cnt} optimal set(s).")
print(f"leave-one-out: main set kept under {keep} of "
      f"{N} node deletions; flips at nodes "
      f"{[i + 1 for i, _, _, same in loo_rows if not same]}.")
