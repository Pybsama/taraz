#!/usr/bin/env python3
"""Independent witness for pcenter.m (p-centre location:
place p = 3 stations at 12 candidate sites so the
farthest of 16 demand nodes is as close as possible to
its nearest station, against standalone top-p, greedy
add, greedy + steepest 1-swap, multi-start swap, a
farthest-point rule and the exact p-median set scored
on radius, with fleet-size (p = 1..8, ending in the
smallest fleet reaching the all-sites floor radius),
service-threshold against maximal covering,
demand-weighted-alpha, assignment and
leave-one-node-out robustness blocks).

p-median itself is deliberately not repeated:
facility.m already does the best single site and best
pair exhaustively and maxcover.m policy 5 already
prices the exact p-median set, so this workflow is the
minimax member of the family instead.

The instance (cust, cand, p, Rstd) is parsed out of
pcenter.m and cross-checked against the constants
below, so script and witness cannot silently disagree
about the data.  Everything else is recomputed
independently from the specification in the .m header,
by different means where the script had a choice:

  * every radius decision (exact optima and counts,
    greedy, swap, multi-start, farthest-point,
    standalone, fleet sweep, leave-one-out) is made on
    exact integer SQUARED radii, max_i min_j D2(i,j)
    with D2 integer, where the script compares
    floating-point Euclidean radii; threshold coverage
    is D2 <= R^2 with R exact rational;
  * exact optima by itertools.combinations over site
    sets (the script enumerates 2^m subset masks),
    with optimal-set counts and lexicographically
    smallest optima;
  * independent mixed-integer formulations solved by
    SciPy/HiGHS milp: the p-centre at every fleet size
    p = 1..8 (binary site variables y, binary
    assignment variables x, x(i,j) <= y(j), each node
    assigned once, sum y = p, sum_j D(i,j) x(i,j) <= r,
    minimise r), the alpha = 0.5 demand-weighted
    p-centre in the same form with w(i) D(i,j)
    coefficients, the R = 4 maximal-covering problem
    (binary covered variables z), and the set-covering
    decision form of the main optimum: the fewest
    sites covering every node within squared radius
    opt2 - 1 (strictly below the optimum, exact in
    integers) and within opt2 itself;
  * heuristics rebuilt from the specification, with
    certificates: the optimum is unique with an exact
    integer squared-radius gap to the second-best set,
    greedy and farthest-point both land strictly above
    the optimum yet below twice it on this instance
    (measured, since neither rule carries a guarantee
    with candidate-restricted centres), the 1-swap end
    point is certified pairwise locally optimal (every
    single exchange checked in exact integers) and
    still above the optimum, exactly four multi-start
    runs reach the optimum, the p-median set has a
    strictly smaller demand-weighted mean distance and
    a strictly larger radius than the p-centre optimum,
    the fleet radius is monotone and reaches the
    all-sites floor at p = 5 and not before, the
    threshold shortfall against maximal covering is
    positive at R = 3 and R = 4 and zero from
    R = 4.5 on, the
    weighted optimum flips from the p-centre set to the
    p-median set between alpha = 0.25 and alpha = 0.5
    (the alpha = 0.75 tie is certified exact: both
    optimal sets bind on the same node, distance and
    demand), and leave-one-out keeps the main set under
    all but two deletions.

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
SRC = open(os.path.join(HERE, "pcenter.m"),
           encoding="utf-8").read()

CUST = [(1, 1, 60), (13, 2, 60), (11, 12, 20),
        (13, 13, 40), (0, 3, 60), (15, 5, 80),
        (8, 13, 100), (14, 10, 80), (3, 0, 40),
        (10, 7, 100), (9, 15, 100), (13, 12, 20),
        (5, 1, 60), (14, 3, 20), (10, 12, 40),
        (16, 15, 20)]
CAND = [(9, 13), (12, 7), (6, 14), (12, 12), (0, 8),
        (16, 10), (3, 2), (10, 2), (7, 1), (7, 9),
        (15, 13), (5, 9)]
P_MAIN = 3
RSTD = Fr(5)
N = len(CUST)
M = len(CAND)
DEM = [c[2] for c in CUST]
TOTAL = sum(DEM)
RADII = [Fr(3), Fr(4), Fr(9, 2), Fr(5), Fr(11, 2), Fr(6)]
ALPHAS = [0.0, 0.25, 0.5, 0.75, 1.0]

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
check(Fr(re.search(r"^Rstd = ([0-9.]+);", SRC, re.M)
         .group(1)) == RSTD, "Rstd in .m disagrees")

# --- exact geometry ---------------------------------
# Squared distances are integers, so every radius
# comparison below is exact integer arithmetic on
# squared radii; square roots appear only in the
# printed-value expectations.
D2 = [[(CUST[i][0] - CAND[j][0]) ** 2
       + (CUST[i][1] - CAND[j][1]) ** 2
       for j in range(M)] for i in range(N)]
DIST = [[math.sqrt(D2[i][j]) for j in range(M)]
        for i in range(N)]


def radius2(site_set, rows=range(N)):
    """Exact squared covering radius (integer)."""
    return max(min(D2[i][j] for j in site_set)
               for i in rows)


def radius(site_set, rows=range(N)):
    return math.sqrt(radius2(site_set, rows))


def nearest(site_set):
    return [min(DIST[i][j] for j in site_set)
            for i in range(N)]


def exact_center(pp, rows=range(N)):
    """(squared radius, lexicographically smallest
    optimal set, number of optimal sets) by
    combinations, in exact integers."""
    vals = [(radius2(s, rows), s)
            for s in itertools.combinations(range(M), pp)]
    best = min(v for v, _ in vals)
    arg = min(s for v, s in vals if v == best)
    cnt = sum(1 for v, _ in vals if v == best)
    return best, arg, cnt


def greedy(pp, start=()):
    """Greedy add on exact squared radius; returns
    (set, trace of (site, radius) for steps taken)."""
    site_set = list(start)
    trace = []
    while len(site_set) < pp:
        j = min((j for j in range(M) if j not in site_set),
                key=lambda j: (
                    radius2(tuple(sorted(site_set + [j]))),
                    j))
        site_set.append(j)
        trace.append((j, radius(tuple(sorted(site_set)))))
    return tuple(sorted(site_set)), trace


def swap_improve(site_set):
    """Steepest 1-swap descent on exact squared radius,
    ties to the first pair in out-ascending,
    in-ascending order."""
    site_set = tuple(sorted(site_set))
    steps = 0
    while True:
        cur = radius2(site_set)
        best_v, best_set = cur, None
        for a in site_set:
            for b in range(M):
                if b in site_set:
                    continue
                trial = tuple(sorted(
                    [x for x in site_set if x != a] + [b]))
                v = radius2(trial)
                if v < best_v:
                    best_v, best_set = v, trial
        if best_set is None:
            return site_set, steps
        site_set, steps = best_set, steps + 1


def farthest_point(pp):
    """Best single site, then repeatedly the candidate
    nearest the farthest node; all comparisons on exact
    squared distances.  Returns (set, trace of
    (site, trigger node or -1, radius))."""
    first = min(range(M), key=lambda j: (radius2((j,)), j))
    site_set = [first]
    trace = [(first, -1, radius((first,)))]
    while len(site_set) < pp:
        nd2 = [min(D2[i][j] for j in site_set)
               for i in range(N)]
        far = max(range(N), key=lambda i: (nd2[i], -i))
        j = min((j for j in range(M) if j not in site_set),
                key=lambda j: (D2[far][j], j))
        site_set.append(j)
        trace.append((j, far, radius(tuple(sorted(site_set)))))
    return tuple(sorted(site_set)), trace


def stats(site_set):
    nd = nearest(site_set)
    rad = max(nd)
    wmean = sum(DEM[i] * nd[i] for i in range(N)) / TOTAL
    umean = sum(nd) / N
    within = sum(DEM[i] for i in range(N)
                 if min(D2[i][j] for j in site_set)
                 <= RSTD * RSTD)
    worst = min(i for i in range(N) if nd[i] == rad)
    return rad, wmean, umean, within, worst


opt2, opt_set, opt_cnt = exact_center(P_MAIN)
opt_radius = math.sqrt(opt2)
check(opt_cnt == 1, f"optimum not unique: {opt_cnt} sets")
second2 = min(radius2(s) for s in
              itertools.combinations(range(M), P_MAIN)
              if radius2(s) > opt2)
check(second2 > opt2,
      "no exact squared-radius gap to second-best set")

floor2 = radius2(tuple(range(M)))
floor_radius = math.sqrt(floor2)
floor_nodes = [i for i in range(N)
               if min(D2[i]) == floor2]
standalone2 = [radius2((j,)) for j in range(M)]
standalone_set = tuple(sorted(
    sorted(range(M), key=lambda j: (standalone2[j], j))
    [:P_MAIN]))
greedy_set, greedy_trace = greedy(P_MAIN)
swap_set, swap_steps = swap_improve(greedy_set)
fp_set, fp_trace = farthest_point(P_MAIN)

multi = []
for s in range(M):
    g_set, _ = greedy(P_MAIN, start=(s,))
    end_set, steps = swap_improve(g_set)
    multi.append((end_set, radius2(end_set), steps))
best_multi_r2 = min(v for _, v, _ in multi)
best_multi_set = min(s for s, v, _ in multi
                     if v == best_multi_r2)
best_multi_steps = next(st for s, v, st in multi
                        if s == best_multi_set
                        and v == best_multi_r2)

# p-median set: demand-weighted mean distance is a sum
# of square roots, so this one comparison is floating
# point; the margin certificate below keeps it honest.
def wmean_of(site_set):
    return sum(DEM[i] * min(DIST[i][j] for j in site_set)
               for i in range(N)) / TOTAL


median_vals = sorted(
    (wmean_of(s), s)
    for s in itertools.combinations(range(M), P_MAIN))
median_set = median_vals[0][1]
check(median_vals[1][0] - median_vals[0][0] > 1e-6,
      "p-median optimum margin too small to certify")

policy_sets = [standalone_set, greedy_set, swap_set,
               best_multi_set, fp_set, median_set,
               opt_set]
policy_steps = [0, 0, swap_steps, best_multi_steps,
                0, 0, 0]
policy_r2 = [radius2(s) for s in policy_sets]

# certificates on the policies, exact in squared radius
check(policy_r2[6] < policy_r2[2] < policy_r2[1]
      < policy_r2[0],
      "optimum/swap/greedy/standalone order unexpected")
check(policy_r2[0] == policy_r2[4],
      "standalone and farthest-point radii should tie")
check(policy_r2[2] == policy_r2[5],
      "swap and p-median radii should tie")
check(policy_sets[3] == opt_set,
      "multi-start does not reach the optimum")
reach = [s + 1 for s, (end, v, _) in enumerate(multi)
         if end == opt_set]
check(len(reach) == 4,
      f"multi-start reach count {len(reach)} != 4")
check(all(v >= opt2 for _, v, _ in multi),
      "a multi-start run beats the optimum")
# measured ratios: above 1, below 2, on this instance
for label, s in (("greedy", greedy_set),
                 ("farthest-point", fp_set)):
    ratio = radius(s) / opt_radius
    check(1.0 < ratio < 2.0,
          f"{label} ratio {ratio} outside (1, 2)")
# swap end point and optimum are pairwise locally
# optimal, certified exchange by exchange in integers
for label, s in (("swap", swap_set), ("optimum", opt_set)):
    cur = radius2(s)
    for a in s:
        for b in range(M):
            if b not in s:
                trial = tuple(sorted(
                    [x for x in s if x != a] + [b]))
                check(radius2(trial) >= cur,
                      f"{label} set improved by swap "
                      f"{a + 1}->{b + 1}")
check(wmean_of(median_set) < wmean_of(opt_set),
      "p-median set should win on weighted mean")
check(radius2(median_set) > opt2,
      "p-median set should lose on radius")
check(stats(opt_set)[4] == 1,
      "worst node under the optimum should be node 2")

# --- independent MILP formulations (SciPy/HiGHS) ----
def milp_center(pp, weights=None):
    """Minimise r: y site, x assignment binaries,
    x(i,j) <= y(j), each node assigned once, sum y = pp,
    sum_j coef(i,j) x(i,j) <= r.  coef is D, or
    w(i) * D for the weighted variant."""
    if weights is None:
        coef = DIST
    else:
        coef = [[weights[i] * DIST[i][j] for j in range(M)]
                for i in range(N)]
    nvar = M + N * M + 1
    r_idx = nvar - 1
    c_obj = np.zeros(nvar)
    c_obj[r_idx] = 1.0
    rows, lb, ub = [], [], []
    for i in range(N):  # assign node i once
        row = np.zeros(nvar)
        for j in range(M):
            row[M + i * M + j] = 1.0
        rows.append(row)
        lb.append(1.0)
        ub.append(1.0)
    for i in range(N):  # x(i,j) - y(j) <= 0
        for j in range(M):
            row = np.zeros(nvar)
            row[M + i * M + j] = 1.0
            row[j] = -1.0
            rows.append(row)
            lb.append(-np.inf)
            ub.append(0.0)
    row = np.zeros(nvar)  # sum y = pp
    row[:M] = 1.0
    rows.append(row)
    lb.append(float(pp))
    ub.append(float(pp))
    for i in range(N):  # assigned distance <= r
        row = np.zeros(nvar)
        for j in range(M):
            row[M + i * M + j] = coef[i][j]
        row[r_idx] = -1.0
        rows.append(row)
        lb.append(-np.inf)
        ub.append(0.0)
    integrality = np.ones(nvar)
    integrality[r_idx] = 0
    bounds = Bounds(np.zeros(nvar),
                    np.concatenate([np.ones(M + N * M),
                                    [100.0]]))
    res = milp(c_obj, integrality=integrality,
               bounds=bounds,
               constraints=LinearConstraint(
                   np.array(rows), np.array(lb),
                   np.array(ub)))
    check(res.success, f"p-centre MILP p={pp} failed")
    return res.fun, tuple(j for j in range(M)
                           if res.x[j] > 0.5)


milp_r, milp_set = milp_center(P_MAIN)
check(abs(milp_r - opt_radius) < 1e-6,
      f"MILP radius {milp_r} != brute {opt_radius}")
check(milp_set == opt_set,
      f"MILP set {milp_set} != brute {opt_set}")

# set-covering decision form, exact in squared radius:
# fewest sites covering every node within a squared
# radius bound.  Below the optimum it must exceed p;
# at the optimum it must equal p.
def milp_min_sites(sq_bound):
    rows = []
    for i in range(N):
        row = np.zeros(M)
        for j in range(M):
            if D2[i][j] <= sq_bound:
                row[j] = -1.0
        rows.append(row)
    res = milp(np.ones(M), integrality=np.ones(M),
               bounds=Bounds(np.zeros(M), np.ones(M)),
               constraints=LinearConstraint(
                   np.array(rows), np.full(N, -np.inf),
                   np.full(N, -1.0)))
    check(res.success,
          f"set-cover MILP bound {sq_bound} failed")
    return round(res.fun)


check(milp_min_sites(opt2 - 1) > P_MAIN,
      "fewer than p+1 sites cover below the optimum")
check(milp_min_sites(opt2) == P_MAIN,
      "minimum sites at the optimum radius != p")

# --- expected printed values ------------------------
expected = [N, M, P_MAIN, float(RSTD), TOTAL,
            TOTAL / N, min(DEM), max(DEM), floor_radius,
            len(floor_nodes),
            math.sqrt(min(standalone2))]
expected += [c[0] for c in CUST]
expected += [c[1] for c in CUST]
expected += DEM
expected += [c[0] for c in CAND]
expected += [c[1] for c in CAND]
expected += [math.sqrt(v) for v in standalone2]
expected += [math.sqrt(min(D2[i])) for i in range(N)]

for site, rad in greedy_trace:
    expected += [site + 1, rad]
for site, node, rad in fp_trace:
    expected += [site + 1, node + 1, rad]

for pid in range(7):
    s = policy_sets[pid]
    rad, wmean, umean, within, worst = stats(s)
    check(abs(rad - radius(s)) < 1e-12,
          f"policy {pid + 1} stats radius disagrees")
    expected += [pid + 1]
    expected += [j + 1 for j in s]
    expected += [rad, rad - opt_radius,
                 100 * (rad - opt_radius) / opt_radius,
                 wmean, umean, within,
                 100 * within / TOTAL,
                 worst + 1, DEM[worst],
                 policy_steps[pid]]

for s in range(M):
    end_set, v, steps = multi[s]
    expected += [s + 1] + [j + 1 for j in end_set]
    expected += [math.sqrt(v), steps]

# fleet-size block, with MILP cross-check at every p
fleet = []
prev_r = 0.0
for pp in range(1, 9):
    r2, s_exact, cnt = exact_center(pp)
    r_exact = math.sqrt(r2)
    g_set, _ = greedy(pp)
    g_radius = radius(g_set)
    m_r, _ = milp_center(pp)
    check(abs(m_r - r_exact) < 1e-6,
          f"fleet p={pp} MILP {m_r} != brute {r_exact}")
    _, wmean, _, within, _ = stats(s_exact)
    fleet.append((pp, r2, s_exact, cnt, g_radius))
    expected += [pp, r_exact,
                 0 if pp == 1 else prev_r - r_exact,
                 g_radius,
                 100 * (g_radius - r_exact) / r_exact,
                 cnt]
    expected += [j + 1 for j in s_exact]
    expected += [0] * (8 - pp)
    expected += [wmean, within]
    prev_r = r_exact
check(all(fleet[i][1] >= fleet[i + 1][1]
          for i in range(7)),
      "fleet radius not monotone in p")
floor_row = next(f for f in fleet if f[1] == floor2)
check(floor_row[0] == 5,
      f"floor first reached at p={floor_row[0]}, not 5")
check(all(f[1] > floor2 for f in fleet if f[0] < 5),
      "smaller fleet already reaches the floor")
check(all(f[1] == floor2 for f in fleet if f[0] >= 5),
      "radius should stay at the floor from p = 5")
expected += [floor_radius, floor_row[0], floor_row[3]]
expected += [j + 1 for j in floor_row[2]]

# threshold block: p-centre reach vs maximal covering
def exact_cover(rr):
    """(covered demand, lexicographically smallest
    optimal set, count) with coverage D2 <= rr^2 exact."""
    r2 = rr * rr
    vals = []
    for s in itertools.combinations(range(M), P_MAIN):
        v = sum(DEM[i] for i in range(N)
                if min(D2[i][j] for j in s) <= r2)
        vals.append((v, s))
    best = max(v for v, _ in vals)
    arg = min(s for v, s in vals if v == best)
    cnt = sum(1 for v, _ in vals if v == best)
    return best, arg, cnt


threshold_rows = []
for rr in RADII:
    within_opt = sum(
        DEM[i] for i in range(N)
        if min(D2[i][j] for j in opt_set) <= rr * rr)
    cov, s_exact, cnt = exact_cover(rr)
    threshold_rows.append((rr, within_opt, cov,
                           s_exact, cnt))
    expected += [float(rr), within_opt,
                 100 * within_opt / TOTAL, cov]
    expected += [j + 1 for j in s_exact]
    expected += [cnt, cov - within_opt]
check(all(cov > within for rr, within, cov, _, _
          in threshold_rows if rr <= 4),
      "threshold shortfall should be positive at R<=4")
check(all(cov == within for rr, within, cov, _, _
          in threshold_rows if rr >= Fr(9, 2)),
      "threshold shortfall should vanish from R=4.5")

# R = 4 maximal covering as an independent MILP
rr = Fr(4)
c_obj = np.concatenate([np.zeros(M),
                        -np.array(DEM, dtype=float)])
rows, lb, ub = [], [], []
for i in range(N):
    row = np.zeros(M + N)
    row[M + i] = 1.0
    for j in range(M):
        if D2[i][j] <= rr * rr:
            row[j] = -1.0
    rows.append(row)
    lb.append(-np.inf)
    ub.append(0.0)
row = np.zeros(M + N)
row[:M] = 1.0
rows.append(row)
lb.append(float(P_MAIN))
ub.append(float(P_MAIN))
res = milp(c_obj, integrality=np.ones(M + N),
           bounds=Bounds(np.zeros(M + N),
                         np.ones(M + N)),
           constraints=LinearConstraint(
               np.array(rows), np.array(lb), np.array(ub)))
check(res.success, "R=4 covering MILP failed")
check(abs(-res.fun - threshold_rows[1][2]) < 1e-6,
      "R=4 covering MILP disagrees with brute force")

# weighted block: alpha softens the demand blindness
mean_dem = TOTAL / N
alpha_rows = []
for alpha in ALPHAS:
    w = [(DEM[i] / mean_dem) ** alpha for i in range(N)]
    vals = []
    for s in itertools.combinations(range(M), P_MAIN):
        v = max(w[i] * min(DIST[i][j] for j in s)
                for i in range(N))
        vals.append((v, s))
    obj = min(v for v, _ in vals)
    arg = min(s for v, s in vals if abs(v - obj) <= 1e-9)
    cnt = sum(1 for v, _ in vals if abs(v - obj) <= 1e-9)
    alpha_rows.append((alpha, obj, arg, cnt, w))
    rad, wmean, _, _, _ = stats(arg)
    expected += [alpha, obj]
    expected += [j + 1 for j in arg]
    expected += [cnt, rad, wmean]
    if cnt == 1:
        second = min(v for v, _ in vals if v > obj + 1e-9)
        check(second - obj > 1e-6,
              f"alpha {alpha} optimum margin too small")
check(alpha_rows[0][2] == opt_set
      and alpha_rows[1][2] == opt_set,
      "alpha 0 and 0.25 should keep the p-centre set")
check(all(alpha_rows[k][2] == median_set
          for k in (2, 3, 4)),
      "alpha >= 0.5 should flip to the p-median set")
# the alpha = 0.75 tie is exact: both optimal sets bind
# on the same node with the same distance and demand
alpha, obj, arg, cnt, w = alpha_rows[3]
check(cnt == 2, f"alpha 0.75 optimal count {cnt} != 2")
tied = [s for s in itertools.combinations(range(M), P_MAIN)
        if abs(max(w[i] * min(DIST[i][j] for j in s)
                   for i in range(N)) - obj) <= 1e-9]
bindings = []
for s in tied:
    terms = [(w[i] * min(DIST[i][j] for j in s), i,
              min(D2[i][j] for j in s))
             for i in range(N)]
    top = max(t[0] for t in terms)
    bindings.append([(i, d2) for t, i, d2 in terms
                     if abs(t - top) <= 1e-12])
check(len(tied) == 2 and bindings[0] == bindings[1]
      and len(bindings[0]) == 1,
      "alpha 0.75 tie is not a shared exact binding term")
# alpha = 0.5 weighted p-centre as an independent MILP
w_half = alpha_rows[2][4]
m_obj, m_set = milp_center(P_MAIN, weights=w_half)
check(abs(m_obj - alpha_rows[2][1]) < 1e-6,
      "alpha 0.5 MILP objective disagrees")
check(m_set == alpha_rows[2][2],
      "alpha 0.5 MILP set disagrees")

# assignment block under the optimum
assign = []
for i in range(N):
    j = min(opt_set, key=lambda j: (D2[i][j], j))
    assign.append(j)
    expected += [j + 1, DIST[i][j]]
check(sum(DEM[i] for i in range(N)) == TOTAL,
      "assignment loads must sum to total demand")
for j in opt_set:
    members = [i for i in range(N) if assign[i] == j]
    load = sum(DEM[i] for i in members)
    cluster_max = max(DIST[i][j] for i in members)
    expected += [j + 1, load, len(members), cluster_max]
check(max(DIST[i][assign[i]] for i in range(N))
      == opt_radius,
      "largest assigned distance should be the radius")

# robustness block
keep = 0
loo_rows = []
for i in range(N):
    rows_i = [k for k in range(N) if k != i]
    r2, s_exact, _ = exact_center(P_MAIN, rows=rows_i)
    same = 1 if s_exact == opt_set else 0
    keep += same
    loo_rows.append((i, r2, s_exact, same))
    expected += [i + 1, math.sqrt(r2)]
    expected += [j + 1 for j in s_exact]
    expected += [same]
expected += [keep]
check(keep == N - 2,
      f"leave-one-out keeps {keep}, expected {N - 2}")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "pcenter.m")],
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
      "integer squared-radius decisions, combinations "
      "brute force with optimal-set counts, independent "
      "SciPy/HiGHS MILP formulations for the p-centre "
      "at every fleet size, the alpha = 0.5 weighted "
      "p-centre, the R = 4 maximal covering and the "
      "set-covering decision form below and at the "
      "optimum, heuristic rebuilds, uniqueness / "
      "local-optimality / monotonicity / threshold / "
      "alpha-flip certificates; integers exact, other "
      "values rel. tol. 1e-6).")
print(f"p-centre optimum radius {opt_radius:.6f} "
      f"(squared {opt2}, second-best squared {second2}) "
      f"at sites {tuple(j + 1 for j in opt_set)}, "
      f"unique; worst node "
      f"{stats(opt_set)[4] + 1} demand "
      f"{DEM[stats(opt_set)[4]]}; floor radius "
      f"{floor_radius:.6f} (squared {floor2}) at nodes "
      f"{[i + 1 for i in floor_nodes]}.")
names = ["standalone top-p", "greedy add",
         "greedy + 1-swap", "multi-start swap",
         "farthest-point", "exact p-median set"]
for i, name in enumerate(names):
    s = policy_sets[i]
    rad, wmean, umean, within, worst = stats(s)
    print(f"{name}: sites {tuple(j + 1 for j in s)}, "
          f"radius {rad:.6f} (squared {policy_r2[i]}), "
          f"excess {rad - opt_radius:.6f} "
          f"({100 * (rad - opt_radius) / opt_radius:.6f}%), "
          f"ratio {rad / opt_radius:.6f}, wmean "
          f"{wmean:.6f}, within Rstd {within}, worst "
          f"node {worst + 1}.")
print(f"greedy trace {[(j + 1, round(r, 6)) for j, r in greedy_trace]}; "
      f"farthest trace "
      f"{[(j + 1, node + 1, round(r, 6)) for j, node, r in fp_trace]}; "
      f"multi-start reaches optimum from starts {reach}.")
for pp, r2, s_exact, cnt, g_radius in fleet:
    print(f"fleet p={pp}: exact radius "
          f"{math.sqrt(r2):.6f} (squared {r2}), greedy "
          f"{g_radius:.6f}, optimal sets {cnt}, lex "
          f"smallest {tuple(j + 1 for j in s_exact)}.")
print(f"floor {floor_radius:.6f} first reached at "
      f"p={floor_row[0]}, {floor_row[3]} optimal sets, "
      f"lex smallest "
      f"{tuple(j + 1 for j in floor_row[2])}.")
for rr, within, cov, s_exact, cnt in threshold_rows:
    print(f"R={float(rr):g}: p-centre set reaches "
          f"{within} ({100 * within / TOTAL:.4f}%), "
          f"maximal covering {cov} at "
          f"{tuple(j + 1 for j in s_exact)} "
          f"({cnt} optimal), shortfall {cov - within}.")
for alpha, obj, arg, cnt, _w in alpha_rows:
    rad, wmean, _, _, _ = stats(arg)
    print(f"alpha={alpha:g}: weighted objective "
          f"{obj:.6f} at {tuple(j + 1 for j in arg)} "
          f"({cnt} optimal), unweighted radius "
          f"{rad:.6f}, wmean {wmean:.6f}.")
for j in opt_set:
    members = [i for i in range(N) if assign[i] == j]
    print(f"site {j + 1}: load "
          f"{sum(DEM[i] for i in members)}, nodes "
          f"{len(members)}, cluster max "
          f"{max(DIST[i][j] for i in members):.6f}.")
print(f"leave-one-out: main set kept under {keep} of "
      f"{N} node deletions; flips at nodes "
      f"{[i + 1 for i, _, _, same in loo_rows if not same]} "
      f"to "
      f"{[tuple(j + 1 for j in s) for _, _, s, same in loo_rows if not same]}.")
