#!/usr/bin/env python3
"""Independent witness for vrp.m (capacitated vehicle
routing: parallel Clarke-Wright savings against sequential
nearest neighbour, three lower bounds, and an exact
sub-instance).

The instance (depot and customer coordinates, demands,
vehicle capacity, sub-instance size) is parsed out of vrp.m
and cross-checked against the constants below, so script
and witness cannot silently disagree about the data. Every
printed number is then recomputed from that raw data by
independent implementations of the documented rules:

  * the savings table in processing order (decreasing
    s(i,j) = d(0,i) + d(0,j) - d(i,j), ties by i then j),
    the parallel Clarke-Wright merges with their
    same-route / interior / capacity rejection
    classification and accepted-merge trace, and the
    sequential nearest-neighbour construction;
  * the radial, minimum-spanning-tree and degree lower
    bounds (the MST weight is also cross-checked against
    SciPy's minimum_spanning_tree, a different code path
    from the Prim implementation here);
  * the exact optimum of the 8-customer sub-instance by
    set-partitioning MILP (SciPy HiGHS): one binary
    variable per capacity-feasible subset, costed by its
    optimal TSP tour over all permutations -- a different
    exact method from the subset DP in vrp.m.

Beyond the sub-instance, the same set-partitioning MILP is
solved for the full 14-customer instance (every
capacity-feasible subset, optimal tour cost by
permutation), giving the proven full optimum that vrp.m
itself does not print; the Clarke-Wright and
nearest-neighbour gaps against it are reported, so the
heuristic quality on the full instance is a measured
number, not only a bound gap.

Certificates are also checked on the numbers vrp.m
actually printed: each printed route block must serve
every customer exactly once with load at most cap, and
its printed loads and distances must equal the values
recomputed from the printed customer order; the printed
optimal subsets must partition the sub-instance customers,
fit cap, and have optimal-tour costs summing to the
printed exact optimum. Integers and raw data are compared
exactly, other values to 1e-6 relative (the script prints
%.10g). The .m script is run through Taraz (mr.run_source).
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse.csgraph import minimum_spanning_tree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against vrp.m.
N, CAP, SUB_M = 14, 65, 8
XY = [(0, 0), (14, 10), (22, 6), (18, 16), (8, 20),
      (26, -8), (16, -16), (6, -22), (-12, -14), (-22, -6),
      (-16, 8), (-8, 18), (-24, 16), (30, 14), (10, -8)]
DEM = [0, 16, 14, 18, 12, 20, 15, 13, 17, 14, 19, 11, 16,
       12, 15]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    body = re.search(r"\bxy\s*=\s*\[(.*?)\];", code, re.S).group(1)
    xy = [tuple(float(v) for v in row.split())
          for row in body.split(";") if row.split()]
    body = re.search(r"\bdem\s*=\s*\[(.*?)\];", code, re.S).group(1)
    dem = [float(v) for v in body.split()]

    def scalar(name):
        return float(re.search(
            rf"\b{name}\s*=\s*([0-9.]+);", code).group(1))

    return xy, dem, scalar("n"), scalar("cap"), scalar("subM")


def dist_matrix(xy):
    # Same formula as vrp.m: sqrt(dx*dx + dy*dy).
    return [[math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)
             for b in xy] for a in xy]


def route_dist(route, d):
    total = d[0][route[0]]
    for a, b in zip(route, route[1:]):
        total += d[a][b]
    return total + d[route[-1]][0]


def route_load(route):
    return sum(DEM[c] for c in route)


def clarke_wright(cust, d):
    """Parallel savings; returns (routes sorted by smallest
    customer, savings in processing order, accepted trace,
    (accepted, same, interior, capacity) counts)."""
    sav = sorted(
        ((i, j, d[0][i] + d[0][j] - d[i][j])
         for i, j in itertools.combinations(cust, 2)),
        key=lambda t: (-t[2], t[0], t[1]))
    routes = [[c] for c in cust]
    trace = []
    rej_same = rej_int = rej_cap = 0
    for i, j, s in sav:
        ri = next(r for r in routes if i in r)
        rj = next(r for r in routes if j in r)
        if ri is rj:
            rej_same += 1
        elif i not in (ri[0], ri[-1]) or j not in (rj[0], rj[-1]):
            rej_int += 1
        elif route_load(ri) + route_load(rj) > CAP:
            rej_cap += 1
        else:
            a = ri if ri[-1] == i else ri[::-1]
            b = rj if rj[0] == j else rj[::-1]
            routes.remove(ri)
            routes.remove(rj)
            routes.append(a + b)
            trace.append((i, j, s, route_load(a + b)))
    routes.sort(key=min)
    return routes, sav, trace, (len(trace), rej_same,
                                 rej_int, rej_cap)


def nearest_neighbour(cust, d):
    unvisited = list(cust)
    routes = []
    while unvisited:
        route, load, cur = [], 0, 0
        while True:
            cand = [c for c in unvisited
                    if load + DEM[c] <= CAP]
            if not cand:
                break
            c = min(cand, key=lambda c: (d[cur][c], c))
            route.append(c)
            load += DEM[c]
            unvisited.remove(c)
            cur = c
        routes.append(route)
    return routes


def prim(d):
    """MST by Prim from the depot, ties by smaller node id
    (strict comparisons while scanning in id order).
    Returns (weight, parent per customer, edge per customer)."""
    n = len(d) - 1
    in_tree = [False] * (n + 1)
    best = [math.inf] * (n + 1)
    parent = [0] * (n + 1)
    best[0] = 0.0
    weight = 0.0
    for _ in range(n + 1):
        u = min((v for v in range(n + 1) if not in_tree[v]),
                key=lambda v: (best[v], v))
        in_tree[u] = True
        weight += best[u]
        for v in range(n + 1):
            if not in_tree[v] and d[u][v] < best[v]:
                best[v] = d[u][v]
                parent[v] = u
    return weight, parent[1:], best[1:]


def optimal_tour_cost(subset, d):
    return min(route_dist(list(p), d)
               for p in itertools.permutations(subset))


def exact_optimum(cust, d):
    """Set-partitioning MILP over capacity-feasible subsets,
    each costed by its optimal TSP tour. Returns (optimum,
    feasible subset count, chosen subsets)."""
    subsets = [s for r in range(1, len(cust) + 1)
               for s in itertools.combinations(cust, r)
               if route_load(list(s)) <= CAP]
    costs = np.array([optimal_tour_cost(list(s), d)
                      for s in subsets])
    a_mat = np.zeros((len(cust), len(subsets)))
    for j, s in enumerate(subsets):
        for c in s:
            a_mat[cust.index(c), j] = 1
    res = milp(costs, integrality=np.ones(len(subsets)),
               bounds=Bounds(0, 1),
               constraints=LinearConstraint(a_mat, 1, 1))
    assert res.success, res.message
    chosen = [subsets[j] for j in range(len(subsets))
              if res.x[j] > 0.5]
    return float(res.fun), len(subsets), chosen


def main():
    with open(os.path.join(HERE, "vrp.m")) as fh:
        source = fh.read()
    xy, dem, n_m, cap_m, sub_m = parse_m_data(source)
    assert xy == [(float(a), float(b)) for a, b in XY]
    assert dem == [float(v) for v in DEM]
    assert (n_m, cap_m, sub_m) == (N, CAP, SUB_M)

    d = dist_matrix(XY)
    total_dem = sum(DEM)
    veh_lb = math.ceil(total_dem / CAP)
    cust = list(range(1, N + 1))
    sub_cust = list(range(1, SUB_M + 1))

    cw, sav, trace, counts = clarke_wright(cust, d)
    cw_total = sum(route_dist(r, d) for r in cw)
    nn = nearest_neighbour(cust, d)
    nn_total = sum(route_dist(r, d) for r in nn)

    rad_num = sum(DEM[i] * d[0][i] for i in cust)
    radial = 2 * rad_num / CAP
    mst_weight, mst_parent, mst_edge = prim(d)
    scipy_mst = float(minimum_spanning_tree(np.array(d)).sum())
    assert math.isclose(mst_weight, scipy_mst, rel_tol=1e-9)
    two_small = [sorted(d[i][j] for j in range(N + 1) if j != i)[:2]
                 for i in cust]
    depot_part = sorted(d[0][1:])[:2 * veh_lb]
    degree_bound = (sum(sum(t) for t in two_small)
                    + sum(depot_part)) / 2
    best_bound = max(radial, mst_weight, degree_bound)

    sub_cw, _, _, _ = clarke_wright(sub_cust, d)
    sub_cw_total = sum(route_dist(r, d) for r in sub_cw)
    sub_nn = nearest_neighbour(sub_cust, d)
    sub_nn_total = sum(route_dist(r, d) for r in sub_nn)
    sub_exact, sub_feasible, _ = exact_optimum(sub_cust, d)
    full_exact, full_feasible, full_chosen = exact_optimum(cust, d)

    # Instance claims the .m header and guide make.
    assert len(cw) == veh_lb == len(nn)
    assert cw_total < nn_total
    assert degree_bound == best_bound > mst_weight > radial
    assert best_bound < full_exact < cw_total < nn_total
    assert math.isclose(sub_cw_total, sub_exact, rel_tol=1e-9)
    assert sub_exact < sub_nn_total
    assert sum(counts) == len(sav)

    printed = [float(v) for v in run_source(source).output]
    checks = 0

    def check(label, got, want, exact=False):
        nonlocal checks
        checks += 1
        if exact:
            assert got == want, f"{label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"{label}: {got} != {want}"

    pos = 0

    def take(label, want, exact=False):
        nonlocal pos
        check(label, printed[pos], want, exact)
        pos += 1

    def take_routes(label, want_routes, want_cust):
        """Printed route block: length, ids, load, distance
        per route. Compared with the independent routes and
        certified on its own: every customer exactly once,
        loads within cap, printed load/distance recomputed
        from the printed order."""
        nonlocal pos, checks
        seen = []
        for r, want in enumerate(want_routes):
            length = int(printed[pos])
            pos += 1
            check(f"{label} route {r + 1} length",
                  length, len(want), True)
            ids = [int(v) for v in printed[pos:pos + length]]
            pos += length
            for k, c in enumerate(ids):
                check(f"{label} route {r + 1} customer {k + 1}",
                      c, want[k], True)
            seen += ids
            load = route_load(ids)
            take(f"{label} route {r + 1} load", load, True)
            checks += 1
            assert load <= CAP, \
                f"{label} route {r + 1} load {load} > cap"
            take(f"{label} route {r + 1} distance",
                 route_dist(ids, d))
        checks += 1
        assert sorted(seen) == want_cust, \
            f"{label}: served {sorted(seen)} != {want_cust}"

    # Header scalars, raw data, distance matrix.
    take("n customers", N, True)
    take("capacity", CAP, True)
    take("total demand", total_dem, True)
    take("vehicle lower bound", veh_lb, True)
    take("sub-instance size", SUB_M, True)
    for i, (a, b) in enumerate(XY):
        take(f"xy({i}) x", a, True)
        take(f"xy({i}) y", b, True)
    for i in range(N + 1):
        take(f"dem({i})", DEM[i], True)
    for i in range(N + 1):
        for j in range(i + 1, N + 1):
            take(f"D({i},{j})", d[i][j])
    for i in cust:
        take(f"depot distance {i}", d[0][i])

    # Savings table and Clarke-Wright.
    take("savings pairs", len(sav), True)
    for k, (i, j, s) in enumerate(sav):
        take(f"savings {k + 1} i", i, True)
        take(f"savings {k + 1} j", j, True)
        take(f"savings {k + 1} s", s)
    take("merges accepted", counts[0], True)
    take("rejected same-route", counts[1], True)
    take("rejected interior", counts[2], True)
    take("rejected capacity", counts[3], True)
    for k, (i, j, s, load) in enumerate(trace):
        take(f"merge {k + 1} i", i, True)
        take(f"merge {k + 1} j", j, True)
        take(f"merge {k + 1} s", s)
        take(f"merge {k + 1} load after", load, True)
    take("CW route count", len(cw), True)
    take_routes("CW", cw, cust)
    take("CW total", cw_total)
    take("CW utilisation", total_dem / (len(cw) * CAP))
    take("CW longest route",
         max(route_dist(r, d) for r in cw))
    take("CW largest load", max(route_load(r) for r in cw), True)

    # Nearest neighbour.
    take("NN route count", len(nn), True)
    take_routes("NN", nn, cust)
    take("NN total", nn_total)
    take("NN gap over CW", nn_total - cw_total)
    take("NN gap over CW %",
         100 * (nn_total - cw_total) / cw_total)
    take("NN utilisation", total_dem / (len(nn) * CAP))
    take("NN largest load", max(route_load(r) for r in nn), True)

    # Lower bounds.
    take("radial numerator", rad_num)
    take("radial bound", radial)
    take("MST weight", mst_weight)
    for i in cust:
        take(f"MST parent of {i}", mst_parent[i - 1], True)
    for i in cust:
        take(f"MST edge into {i}", mst_edge[i - 1])
    for i in cust:
        take(f"customer {i} smallest incident",
             two_small[i - 1][0])
        take(f"customer {i} second smallest incident",
             two_small[i - 1][1])
    for k, v in enumerate(depot_part):
        take(f"depot smallest distance {k + 1}", v)
    take("degree bound", degree_bound)
    take("best bound", best_bound)
    take("CW gap over best bound", cw_total - best_bound)
    take("CW gap over best bound %",
         100 * (cw_total - best_bound) / best_bound)
    take("NN gap over best bound %",
         100 * (nn_total - best_bound) / best_bound)

    # Exact sub-instance.
    sub_dem = sum(DEM[i] for i in sub_cust)
    take("sub total demand", sub_dem, True)
    take("sub vehicle lower bound",
         math.ceil(sub_dem / CAP), True)
    take("sub CW route count", len(sub_cw), True)
    take_routes("sub CW", sub_cw, sub_cust)
    take("sub CW total", sub_cw_total)
    take("sub NN route count", len(sub_nn), True)
    take_routes("sub NN", sub_nn, sub_cust)
    take("sub NN total", sub_nn_total)
    take("feasible subsets", sub_feasible, True)
    take("DP masks", 2 ** SUB_M, True)
    printed_exact = printed[pos]
    take("exact optimum = HiGHS set-partition optimum",
         sub_exact)
    opt_count = int(printed[pos])
    pos += 1
    checks += 1
    assert opt_count >= math.ceil(sub_dem / CAP)
    seen = []
    subset_cost_sum = 0.0
    for r in range(opt_count):
        length = int(printed[pos])
        pos += 1
        ids = [int(v) for v in printed[pos:pos + length]]
        pos += length
        seen += ids
        checks += 1
        assert route_load(ids) <= CAP, \
            f"optimal subset {r + 1} over capacity"
        subset_cost_sum += optimal_tour_cost(ids, d)
    checks += 1
    assert sorted(seen) == sub_cust, \
        f"optimal subsets cover {sorted(seen)}"
    check("optimal subsets tour-cost sum = printed optimum",
          subset_cost_sum, printed_exact)
    take("sub CW gap over exact %",
         100 * (sub_cw_total - sub_exact) / sub_exact)
    take("sub NN gap over exact %",
         100 * (sub_nn_total - sub_exact) / sub_exact)

    # Feasibility summary.
    for label, routes in (("CW", cw), ("NN", nn)):
        served = [c for r in routes for c in r]
        take(f"{label} served", len(served), True)
        take(f"{label} distinct served",
             len(set(served)), True)
        take(f"{label} capacity violations",
             sum(route_load(r) > CAP for r in routes), True)

    assert pos == len(printed), (pos, len(printed))

    print(f"PASS {checks}/{checks}: every printed value "
          f"checked ({len(printed)} printed numbers; savings "
          f"order, merges and rejection counts, both "
          f"constructions, radial/MST/degree bounds and the "
          f"exact sub-instance recomputed independently -- "
          f"MST weight also by SciPy, exact optima by HiGHS "
          f"set-partitioning MILP over optimal-tour-costed "
          f"feasible subsets; printed routes certified "
          f"each-customer-once and within capacity; integers "
          f"and raw data exact, other values rel. tol. 1e-6).")
    print(f"CW total={cw_total:.10g} routes={len(cw)} "
          f"(vehicle lower bound {veh_lb}) loads="
          f"{[route_load(r) for r in cw]} routes={cw}.")
    print(f"NN total={nn_total:.10g} routes={len(nn)} gap "
          f"over CW={100 * (nn_total - cw_total) / cw_total:.6g}"
          f"% routes={nn}.")
    print(f"bounds: radial={radial:.10g} MST={mst_weight:.10g} "
          f"degree={degree_bound:.10g} best={best_bound:.10g}; "
          f"CW {100 * (cw_total - best_bound) / best_bound:.6g}% "
          f"above best bound.")
    print(f"sub-instance {SUB_M} customers: exact="
          f"{sub_exact:.10g} CW={sub_cw_total:.10g} "
          f"NN={sub_nn_total:.10g} NN gap="
          f"{100 * (sub_nn_total - sub_exact) / sub_exact:.6g}%.")
    print(f"full exact optimum (witness only, HiGHS "
          f"set-partition over {full_feasible} feasible "
          f"subsets)={full_exact:.10g} subsets={full_chosen}; "
          f"CW gap={100 * (cw_total - full_exact) / full_exact:.6g}"
          f"% NN gap="
          f"{100 * (nn_total - full_exact) / full_exact:.6g}%.")


if __name__ == "__main__":
    main()
