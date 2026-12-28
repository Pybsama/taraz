#!/usr/bin/env python3
"""Independent witness for vrp2opt.m (CVRP: Clarke-Wright
savings construction + intra-route 2-opt improvement).

The instance (coordinates, demands, capacity, sub-instance
customer list) is parsed out of vrp2opt.m and cross-checked
against the constants below, so script and witness cannot
silently disagree about the data.  Everything else is
recomputed independently from the specification in the .m
header:

  * savings pairs in processing order, the merge trace with
    its four-way classification, the construction routes and
    the first-improvement 2-opt routes with reversal counts
    are rebuilt here from their rules;
  * the MST lower bound is recomputed with scipy's
    minimum_spanning_tree, not the Prim loop of the .m;
    radial and degree bounds from their formulas;
  * the nine-customer sub-instance is solved to proven
    optimality by brute force: every set partition of the
    nine customers into capacity-feasible blocks, every
    customer order inside each block.  The construction and
    2-opt gaps against that optimum are exact;
  * certificates beyond the printed values: every final
    route is checked against every segment reversal (none
    may improve), and every single relocate or swap of a
    customer between final routes is examined (the count of
    improving moves is reported; 2-opt alone cannot make
    such moves, so this prices what is left on the table);
  * feasibility from scratch: printed routes partition the
    customers exactly once and respect capacity.

The .m script is run through the Taraz CLI (mr.py); every
printed number is compared (integers exactly, distances and
percents to 1e-6 relative, the script prints %.10g).  Each
comparison and each certificate counts as one check.
Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy.sparse.csgraph import minimum_spanning_tree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "vrp2opt.m"), encoding="utf-8").read()

# Expected raw data, cross-checked against vrp2opt.m.
XY = [(0, 0), (-3, -19), (-18, -2), (17, -26), (-29, -11),
      (-11, 0), (-17, -12), (0, 20), (20, 16), (5, -22),
      (7, 28), (-16, -25), (4, -28), (17, -13), (-9, 28)]
DEM = [0, 8, 17, 12, 16, 17, 14, 17, 13, 10, 20, 16, 20, 17, 8]
N = 14
CAP = 60
SUB = [4, 5, 6, 7, 8, 10, 11, 12, 14]

checks = 0
failures = []


def check(name, got, want, exact=False):
    global checks
    checks += 1
    if exact:
        ok = got == want
    else:
        ok = abs(got - want) <= 1e-6 * max(1.0, abs(want))
    if not ok:
        failures.append(f"{name}: got {got!r}, want {want!r}")


def check_true(name, cond):
    global checks
    checks += 1
    if not cond:
        failures.append(name)


# --- parse the .m instance, cross-check constants ----------
code = "\n".join(line.split("%")[0] for line in SRC.splitlines())


def grab(pat):
    m = re.search(pat, code, re.S)
    assert m, pat
    return m.group(1)


xy_body = grab(r"\bxy\s*=\s*\[(.*?)\];")
xy_parsed = [tuple(int(float(v)) for v in row.split())
             for row in xy_body.split(";") if row.split()]
dem_parsed = [int(float(v))
              for v in grab(r"\bdem\s*=\s*\[(.*?)\];").split()]
n_parsed = int(grab(r"\bn\s*=\s*(\d+)\s*;"))
cap_parsed = int(grab(r"\bcap\s*=\s*(\d+)\s*;"))
sub_parsed = [int(float(v)) for v in
              grab(r"\bsub_cust\s*=\s*\[(.*?)\];").split()]
assert xy_parsed == XY, xy_parsed
assert dem_parsed == DEM, dem_parsed
assert (n_parsed, cap_parsed, sub_parsed) == (N, CAP, SUB)

D = [[math.hypot(XY[i][0] - XY[j][0], XY[i][1] - XY[j][1])
      for j in range(N + 1)] for i in range(N + 1)]


def route_dist(route):
    return (D[0][route[0]]
            + sum(D[route[k]][route[k + 1]]
                  for k in range(len(route) - 1))
            + D[route[-1]][0])


def route_load(route):
    return sum(DEM[c] for c in route)


def total_dist(routes):
    return sum(route_dist(r) for r in routes)


def cw_solve(cust):
    """Parallel Clarke-Wright per the .m header.  Returns
    (routes sorted by smallest id, savings pairs in order,
    merge trace, (accepted, same, interior, capacity))."""
    routes = [[c] for c in cust]
    pairs = sorted(
        ((-(D[0][i] + D[0][j] - D[i][j]), i, j)
         for i, j in itertools.combinations(cust, 2)))
    sav = [(i, j, -negs) for negs, i, j in pairs]
    trace = []
    rej = [0, 0, 0]  # same-route, interior, capacity
    for i, j, s in sav:
        ri = next(r for r in routes if i in r)
        rj = next(r for r in routes if j in r)
        if ri is rj:
            rej[0] += 1
        elif not (ri[0] == i or ri[-1] == i) or \
                not (rj[0] == j or rj[-1] == j):
            rej[1] += 1
        elif route_load(ri) + route_load(rj) > CAP:
            rej[2] += 1
        else:
            a = ri if ri[-1] == i else ri[::-1]
            b = rj if rj[0] == j else rj[::-1]
            routes.remove(ri)
            routes.remove(rj)
            routes.append(a + b)
            trace.append((i, j, s, route_load(a + b)))
    routes.sort(key=min)
    return routes, sav, trace, (len(trace), *rej)


def two_opt_route(route):
    """First-improvement 2-opt per the .m header."""
    route = list(route)
    reversals = 0
    improved = True
    while improved:
        improved = False
        cur = route_dist(route)
        for a in range(len(route) - 1):
            for b in range(a + 1, len(route)):
                cand = route[:a] + route[a:b + 1][::-1] \
                    + route[b + 1:]
                if route_dist(cand) < cur - 1e-9:
                    route = cand
                    reversals += 1
                    improved = True
                    break
            if improved:
                break
    return route, reversals


def two_opt_all(routes):
    out, revs = [], []
    for r in routes:
        nr, k = two_opt_route(r)
        out.append(nr)
        revs.append(k)
    return out, revs


def bounds(cust):
    """Radial, MST (scipy), degree bound for a customer set."""
    total_dem = sum(DEM[c] for c in cust)
    veh = math.ceil(total_dem / CAP)
    radial = 2 * sum(DEM[c] * D[0][c] for c in cust) / CAP
    nodes = [0] + list(cust)
    sub = np.array([[D[i][j] for j in nodes] for i in nodes])
    mst = float(minimum_spanning_tree(sub).sum())
    deg = sum(sum(sorted(D[c][j] for j in nodes if j != c)[:2])
              for c in cust)
    deg += sum(sorted(D[0][c] for c in cust)[:2 * veh])
    return radial, mst, deg / 2


def brute_optimum(cust):
    """Exact optimum by enumerating every set partition into
    capacity-feasible blocks and every order inside a block.
    Returns (optimum, optimal routes, partitions examined)."""
    best = [math.inf, None]
    examined = [0]

    def rec(rem, blocks):
        if not rem:
            examined[0] += 1
            tot, routes = 0.0, []
            for blk in blocks:
                order = min(itertools.permutations(blk),
                            key=lambda p: route_dist(list(p)))
                tot += route_dist(list(order))
                routes.append(list(order))
            if tot < best[0]:
                best[0], best[1] = tot, routes
            return
        first = rem[0]
        for k in range(len(rem)):
            for rest in itertools.combinations(rem[1:], k):
                blk = (first,) + rest
                if route_load(list(blk)) <= CAP:
                    rec([c for c in rem if c not in blk],
                        blocks + [blk])

    rec(list(cust), [])
    return best[0], best[1], examined[0]


# --- recompute everything -----------------------------------
total_dem = sum(DEM)
veh_lb = math.ceil(total_dem / CAP)
cw_routes, sav, trace, counts = cw_solve(list(range(1, N + 1)))
cw_total = total_dist(cw_routes)
opt_routes, revs = two_opt_all(cw_routes)
opt_total = total_dist(opt_routes)
radial, mst, degree = bounds(list(range(1, N + 1)))
best_bound = max(radial, mst, degree)

sub_dem = sum(DEM[c] for c in SUB)
sub_cw, _, _, _ = cw_solve(SUB)
sub_cw_total = total_dist(sub_cw)
sub_opt, sub_revs = two_opt_all(sub_cw)
sub_opt_total = total_dist(sub_opt)
sub_exact, sub_exact_routes, partitions = brute_optimum(SUB)
sub_radial, sub_mst, sub_degree = bounds(SUB)
sub_best_bound = max(sub_radial, sub_mst, sub_degree)


def route_block(routes, rev_counts=None):
    rows = []
    for idx, r in enumerate(routes):
        if rev_counts is not None:
            rows.append((f"route {idx + 1} reversals",
                         rev_counts[idx], True))
        rows.append((f"route {idx + 1} length", len(r), True))
        rows += [(f"route {idx + 1} customer {k + 1}", c, True)
                 for k, c in enumerate(r)]
        rows.append((f"route {idx + 1} load",
                     route_load(r), True))
        rows.append((f"route {idx + 1} distance",
                     route_dist(r), False))
    return rows


expected = [
    ("n", N, True), ("cap", CAP, True),
    ("total demand", total_dem, True),
    ("vehicle lower bound", veh_lb, True),
    ("sub-instance size", len(SUB), True),
]
for i, (x, y) in enumerate(XY):
    expected += [(f"xy({i}) x", x, True), (f"xy({i}) y", y, True)]
expected += [(f"dem({i})", DEM[i], True) for i in range(N + 1)]
for i in range(N + 1):
    for j in range(i + 1, N + 1):
        expected.append((f"D({i},{j})", D[i][j], False))
expected.append(("savings pairs", len(sav), True))
for k, (i, j, s) in enumerate(sav):
    expected += [(f"pair {k + 1} i", i, True),
                 (f"pair {k + 1} j", j, True),
                 (f"pair {k + 1} saving", s, False)]
expected += [("merges accepted", counts[0], True),
             ("rejected same-route", counts[1], True),
             ("rejected interior", counts[2], True),
             ("rejected capacity", counts[3], True)]
for k, (i, j, s, load) in enumerate(trace):
    expected += [(f"merge {k + 1} i", i, True),
                 (f"merge {k + 1} j", j, True),
                 (f"merge {k + 1} saving", s, False),
                 (f"merge {k + 1} load after", load, True)]
expected.append(("construction routes", len(cw_routes), True))
expected += [("construction " + name, v, e)
             for name, v, e in route_block(cw_routes)]
expected.append(("construction total", cw_total, False))
expected += [("2-opt " + name, v, e)
             for name, v, e in route_block(opt_routes, revs)]
expected += [
    ("2-opt total", opt_total, False),
    ("2-opt improvement", cw_total - opt_total, False),
    ("2-opt improvement (%)",
     100 * (cw_total - opt_total) / cw_total, False),
    ("total reversals", sum(revs), True),
    ("radial bound", radial, False),
    ("MST bound", mst, False),
    ("degree bound", degree, False),
    ("best bound", best_bound, False),
    ("construction gap over best bound (%)",
     100 * (cw_total - best_bound) / best_bound, False),
    ("2-opt gap over best bound (%)",
     100 * (opt_total - best_bound) / best_bound, False),
]
expected += [(f"sub customer {k + 1}", c, True)
             for k, c in enumerate(SUB)]
expected += [("sub total demand", sub_dem, True),
             ("sub vehicle lower bound",
              math.ceil(sub_dem / CAP), True),
             ("sub construction routes", len(sub_cw), True)]
expected += [("sub construction " + name, v, e)
             for name, v, e in route_block(sub_cw)]
expected.append(("sub construction total", sub_cw_total, False))
expected += [("sub 2-opt " + name, v, e)
             for name, v, e in route_block(sub_opt, sub_revs)]
expected += [
    ("sub 2-opt total", sub_opt_total, False),
    ("sub improvement", sub_cw_total - sub_opt_total, False),
    ("sub improvement (%)",
     100 * (sub_cw_total - sub_opt_total) / sub_cw_total, False),
    ("sub total reversals", sum(sub_revs), True),
    ("construction served", N, True),
    ("construction distinct", N, True),
    ("construction capacity violations", 0, True),
    ("2-opt served", N, True),
    ("2-opt distinct", N, True),
    ("2-opt capacity violations", 0, True),
]

# --- run the .m through Taraz and compare -------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "vrp2opt.m")],
    capture_output=True, text=True, timeout=600)
assert proc.returncode == 0, proc.stderr[-2000:]
printed = [float(v) for v in proc.stdout.split()]
check_true(f"printed count {len(printed)} == {len(expected)}",
           len(printed) == len(expected))
for (name, want, exact), got in zip(expected, printed):
    check(name, got, want, exact=exact)

# --- certificates -------------------------------------------
# Feasibility from scratch, both phases and the sub-instance.
for label, routes, cust in (
        ("construction", cw_routes, range(1, N + 1)),
        ("2-opt", opt_routes, range(1, N + 1)),
        ("sub 2-opt", sub_opt, SUB)):
    flat = [c for r in routes for c in r]
    check_true(f"{label} partitions its customers",
               sorted(flat) == sorted(cust))
    check_true(f"{label} respects capacity",
               all(route_load(r) <= CAP for r in routes))
# Every final route is 2-opt optimal: no segment reversal
# improves it.  Count the reversals examined.
rev_examined = 0
rev_improving = 0
for r in opt_routes + sub_opt:
    base = route_dist(r)
    for a in range(len(r) - 1):
        for b in range(a + 1, len(r)):
            rev_examined += 1
            cand = r[:a] + r[a:b + 1][::-1] + r[b + 1:]
            if route_dist(cand) < base - 1e-9:
                rev_improving += 1
check_true(f"no improving reversal among {rev_examined} "
           f"examined", rev_improving == 0)
# What intra-route 2-opt cannot reach: single relocate and
# swap moves between the final full-instance routes.
moves_examined = 0
best_gain = 0.0
for a in range(len(opt_routes)):
    for i, c in enumerate(opt_routes[a]):
        for b in range(len(opt_routes)):
            if a == b or route_load(opt_routes[b]) + DEM[c] > CAP:
                continue
            for pos in range(len(opt_routes[b]) + 1):
                moves_examined += 1
                nr = [list(r) for r in opt_routes]
                nr[a].pop(i)
                nr[b].insert(pos, c)
                nr = [r for r in nr if r]
                best_gain = max(best_gain,
                                opt_total - total_dist(nr))
for a, b in itertools.combinations(range(len(opt_routes)), 2):
    for i, ca in enumerate(opt_routes[a]):
        for j, cb in enumerate(opt_routes[b]):
            nr = [list(r) for r in opt_routes]
            nr[a][i], nr[b][j] = cb, ca
            if any(route_load(r) > CAP for r in nr):
                continue
            moves_examined += 1
            best_gain = max(best_gain, opt_total - total_dist(nr))
check_true(f"best relocate/swap gain {best_gain:.6g} over "
           f"{moves_examined} moves is not positive",
           best_gain <= 1e-9)
# Bound sanity against the exact sub-instance optimum, and
# the exact gaps themselves.
check_true("sub best bound <= sub exact optimum",
           sub_best_bound <= sub_exact + 1e-9)
check_true("sub exact optimum <= sub 2-opt total",
           sub_exact <= sub_opt_total + 1e-9)
check_true("sub 2-opt total <= sub construction total",
           sub_opt_total <= sub_cw_total + 1e-9)
check_true("full best bound <= 2-opt total <= construction",
           best_bound <= opt_total <= cw_total)

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value matches "
      f"the independent recomputation (savings order, merge "
      f"trace, construction and 2-opt routes rebuilt from "
      f"their rules; MST bound via scipy; integers exact, "
      f"distances rel. tol. 1e-6), plus certificates: "
      f"{rev_examined} segment reversals examined on the "
      f"final routes, none improving; {moves_examined} "
      f"relocate/swap moves between final routes examined, "
      f"best gain {best_gain:.6g}.")
print(f"Instance: n={N}, cap={CAP}, total demand {total_dem}, "
      f"vehicle lower bound {veh_lb}. Construction "
      f"{len(cw_routes)} routes, total {cw_total:.6f}; 2-opt "
      f"total {opt_total:.6f} after {sum(revs)} reversals "
      f"(improvement {cw_total - opt_total:.6f} = "
      f"{100 * (cw_total - opt_total) / cw_total:.4f}%). "
      f"Bounds: radial {radial:.6f}, MST {mst:.6f}, degree "
      f"{degree:.6f}; 2-opt gap over best bound "
      f"{100 * (opt_total - best_bound) / best_bound:.4f}%.")
print(f"Sub-instance {SUB}: construction {sub_cw_total:.6f}, "
      f"2-opt {sub_opt_total:.6f} after {sum(sub_revs)} "
      f"reversals; exact optimum {sub_exact:.6f} by brute "
      f"force over {partitions} capacity-feasible partitions "
      f"(routes {sub_exact_routes}); exact gaps: construction "
      f"{100 * (sub_cw_total / sub_exact - 1):.4f}%, 2-opt "
      f"{100 * (sub_opt_total / sub_exact - 1):.4f}%.")
