#!/usr/bin/env python3
"""Independent checker for vrptw.m (vehicle routing, time windows).

The raw data (coordinates, demands, windows, service times,
capacity) is parsed out of vrptw.m itself and cross-checked against
the constants below, so the script and this checker cannot silently
disagree about the instance. Everything else is recomputed
independently:

* The Clarke-Wright savings stage and the best-improvement local
  search (2-opt, relocate, swap) are rebuilt from the algorithm
  specification in the .m header, and the routes printed by the .m
  script are themselves validated from scratch: every customer
  served exactly once, route loads within capacity, service starts
  inside the windows and consistent with travel at 1 km/min plus
  waiting, return to the depot by minute 480, and printed route
  distances equal to the Euclidean length of the printed order.
* The decisive witness is exact, twice over. (1) Enumeration: for
  every customer subset the cheapest feasible route is found by
  trying all visit orders, then a set-partition dynamic program
  over subsets gives the cheapest cover by any number of routes.
  (2) A vehicle-indexed MILP (binary arc variables per vehicle,
  service-start and cumulative-load variables, HiGHS via
  scipy.optimize.milp) is solved to proven optimality with at most
  three vehicles. The two optima must agree, and the heuristic
  gaps are measured against them.

The .m script is run through Taraz (mr.run_source). Counts, ids and
loads are compared exactly; distances and times to 1e-6 relative
(the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against what vrptw.m declares.
# Row 0 is the depot; customers are 1..9. Times in minutes.
XY = [(0, 0), (12, 6), (18, -4), (8, -14), (-10, 12), (-16, 2),
      (-8, -12), (4, 18), (22, 12), (-20, -10)]
DEM = [0, 14, 12, 16, 10, 18, 12, 8, 10, 14]
READY = [0, 30, 60, 0, 90, 0, 120, 150, 180, 60]
DUE = [480, 150, 200, 120, 240, 160, 300, 330, 360, 220]
SERV = [0] + [10] * 9
CAP = 50
NVEH = 3
N = 9


def parse_m_data(source):
    """Extract xy/dem/ready/due/serv/cap/nveh/n from the .m source."""
    code = "\n".join(line.split("%")[0] for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];", code, re.S).group(1)
        return [[float(v) for v in row.split()]
                for row in body.split(";") if row.split()]

    def scalar(name):
        return int(re.search(rf"\b{name}\s*=\s*(\d+)\s*;", code).group(1))

    xy = [tuple(int(v) for v in row) for row in matrix("xy")]
    dem = [int(v) for v in matrix("dem")[0]]
    ready = [int(v) for v in matrix("ready")[0]]
    due = [int(v) for v in matrix("due")[0]]
    serv = [int(v) for v in matrix("serv")[0]]
    return xy, dem, ready, due, serv, scalar("cap"), scalar("nveh"), \
        scalar("n")


def dist(i, j):
    """Euclidean distance; i, j are customer ids, 0 is the depot."""
    dx = XY[i][0] - XY[j][0]
    dy = XY[i][1] - XY[j][1]
    return math.sqrt(dx * dx + dy * dy)


def eval_route(route):
    """(feasible, distance, load, return, wait, starts) of a route."""
    load = sum(DEM[i] for i in route)
    t = wait = total = 0.0
    prev = 0
    starts = []
    feasible = load <= CAP
    for i in route:
        leg = dist(prev, i)
        total += leg
        t += leg
        if t > DUE[i]:
            feasible = False
        if t < READY[i]:
            wait += READY[i] - t
            t = READY[i]
        starts.append(t)
        t += SERV[i]
        prev = i
    total += dist(prev, 0)
    ret = t + dist(prev, 0)
    if ret > DUE[0]:
        feasible = False
    return feasible, total, load, ret, wait, starts


def total_dist(routes):
    return sum(eval_route(r)[1] for r in routes if r)


def clarke_wright():
    """Savings merges, decreasing s(i,j), ties by smaller i, then j."""
    routes = [[i] for i in range(1, N + 1)]
    savings = sorted(
        ((dist(i, 0) + dist(0, j) - dist(i, j), i, j)
         for i in range(1, N + 1) for j in range(1, N + 1) if i != j),
        key=lambda z: (-z[0], z[1], z[2]))
    merges = rej_cap = rej_win = 0
    for _, i, j in savings:
        ri = next(r for r, route in enumerate(routes) if i in route)
        rj = next(r for r, route in enumerate(routes) if j in route)
        if ri == rj or routes[ri][-1] != i or routes[rj][0] != j:
            continue
        merged = routes[ri] + routes[rj]
        if sum(DEM[c] for c in merged) > CAP:
            rej_cap += 1
        elif eval_route(merged)[0]:
            routes[ri] = merged
            del routes[rj]
            merges += 1
        else:
            rej_win += 1
    return routes, merges, rej_cap, rej_win


def local_search(routes):
    """Best improvement over 2-opt, relocate, swap, in that order."""
    routes = [list(r) for r in routes]
    moves = 0
    while True:
        cur = total_dist(routes)
        best = None  # (total, routes); first best move wins ties

        def consider(candidate):
            nonlocal best
            t = total_dist(candidate)
            if t < cur - 1e-9 and (best is None or t < best[0]):
                best = (t, candidate)

        for a, r in enumerate(routes):                    # 2-opt
            for i in range(len(r)):
                for j in range(i + 1, len(r)):
                    cand = r[:i] + r[i:j + 1][::-1] + r[j + 1:]
                    if eval_route(cand)[0]:
                        nr = [list(x) for x in routes]
                        nr[a] = cand
                        consider(nr)
        for a in range(len(routes)):                      # relocate
            for i, cust in enumerate(routes[a]):
                rest = routes[a][:i] + routes[a][i + 1:]
                if rest and not eval_route(rest)[0]:
                    continue
                for b in range(len(routes)):
                    if b == a:
                        continue
                    for pos in range(len(routes[b]) + 1):
                        cand = routes[b][:pos] + [cust] + routes[b][pos:]
                        if eval_route(cand)[0]:
                            nr = [list(x) for x in routes]
                            nr[a], nr[b] = rest, cand
                            consider(nr)
        for a in range(len(routes)):                      # swap
            for b in range(a + 1, len(routes)):
                for i in range(len(routes[a])):
                    for j in range(len(routes[b])):
                        ca, cb = list(routes[a]), list(routes[b])
                        ca[i], cb[j] = cb[j], ca[i]
                        if eval_route(ca)[0] and eval_route(cb)[0]:
                            nr = [list(x) for x in routes]
                            nr[a], nr[b] = ca, cb
                            consider(nr)
        if best is None:
            return routes, moves
        routes = [r for r in best[1] if r]
        moves += 1


def exact_by_enumeration():
    """Cheapest feasible route per subset + set-partition DP."""
    best = {}
    for mask in range(1, 1 << N):
        members = [i + 1 for i in range(N) if mask >> i & 1]
        if sum(DEM[i] for i in members) > CAP:
            continue
        for perm in itertools.permutations(members):
            feas, d, *_ = eval_route(list(perm))
            if feas and (mask not in best or d < best[mask][0]):
                best[mask] = (d, perm)
    dp = {0: (0.0, 0, None)}  # mask -> (cost, routes, (prev, subset))
    for mask in range(1 << N):
        if mask not in dp:
            continue
        rem = [i for i in range(N) if not mask >> i & 1]
        if not rem:
            continue
        first, others = rem[0], rem[1:]
        for s in range(1 << len(others)):
            sub = 1 << first
            for j, o in enumerate(others):
                if s >> j & 1:
                    sub |= 1 << o
            if sub in best:
                nm, nc = mask | sub, dp[mask][0] + best[sub][0]
                if nm not in dp or nc < dp[nm][0]:
                    dp[nm] = (nc, dp[mask][1] + 1, (mask, sub))
    full = (1 << N) - 1
    routes, mask = [], full
    while mask:
        prev, sub = dp[mask][2]
        routes.append(list(best[sub][1]))
        mask = prev
    return dp[full][0], routes[::-1], len(best)


def exact_by_milp():
    """Vehicle-indexed MILP (HiGHS): arcs x[i,j,k], starts t, loads u.

    Nodes 0 = depot start, 1..9 customers, 10 = depot end; an empty
    vehicle drives the arc 0 -> 10. Time and cumulative-load big-M
    constraints order the visits on each route.
    """
    end = N + 1
    arcs = [(i, j, k) for k in range(NVEH)
            for i in range(N + 1) for j in range(1, N + 2) if i != j]
    x = {a: idx for idx, a in enumerate(arcs)}
    t0 = len(arcs)
    u0 = t0 + N + 2
    n_vars = u0 + N + 1
    c = np.zeros(n_vars)
    for (i, j, k), idx in x.items():
        c[idx] = dist(i, 0 if j == end else j)
    rows, lo, hi = [], [], []

    def add(coefs, lower, upper):
        row = np.zeros(n_vars)
        for j, v in coefs:
            row[j] += v
        rows.append(row)
        lo.append(lower)
        hi.append(upper)

    for i in range(1, N + 1):  # each customer entered and left once
        add([(x[a], 1) for a in arcs if a[1] == i], 1, 1)
        add([(x[a], 1) for a in arcs if a[0] == i], 1, 1)
    for k in range(NVEH):      # depot out/in and flow conservation
        add([(x[a], 1) for a in arcs if a[0] == 0 and a[2] == k], 1, 1)
        add([(x[a], 1) for a in arcs if a[1] == end and a[2] == k], 1, 1)
        for i in range(1, N + 1):
            add([(x[a], 1) for a in arcs if a[1] == i and a[2] == k]
                + [(x[a], -1) for a in arcs if a[0] == i and a[2] == k],
                0, 0)
    big_m = DUE[0] + max(dist(i, j) for i in range(N + 1)
                         for j in range(N + 1))
    for (i, j, k), idx in x.items():
        if j == end:           # return to depot by minute 480
            add([(t0 + end, 1), (t0 + i, -1), (idx, -big_m)],
                dist(i, 0) + SERV[i] - big_m, np.inf)
        else:                  # start j after serving i and driving
            add([(t0 + j, 1), (t0 + i, -1), (idx, -big_m)],
                dist(i, j) + SERV[i] - big_m, np.inf)
            add([(u0 + j, 1), (u0 + i, -1), (idx, -CAP)],
                DEM[j] - CAP, np.inf)   # cumulative load grows
    lb = np.zeros(n_vars)
    ub = np.ones(n_vars)
    for i in range(N + 2):     # service-start windows (end = return)
        lb[t0 + i] = READY[0] if i == end else READY[i]
        ub[t0 + i] = DUE[0] if i == end else DUE[i]
    for i in range(N + 1):     # cumulative load bounds
        lb[u0 + i] = DEM[i]
        ub[u0 + i] = CAP
    result = milp(c, integrality=np.concatenate(
        [np.ones(len(arcs)), np.zeros(n_vars - len(arcs))]),
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(np.array(rows), lo, hi))
    assert result.status == 0, result.message  # HiGHS: optimal
    routes = []
    for k in range(NVEH):
        route, node = [], 0
        while True:
            nxt = next(j for (i, j, kk), idx in x.items()
                       if i == node and kk == k and result.x[idx] > 0.5)
            if nxt == end:
                break
            route.append(nxt)
            node = nxt
        if route:
            routes.append(route)
    return result.fun, routes


def validate_printed_routes(printed_routes, label):
    """Feasibility of the printed routes, checked from scratch."""
    served = [i for r in printed_routes for i in r]
    assert sorted(served) == list(range(1, N + 1)), \
        f"{label}: customers served {sorted(served)}"
    for r in printed_routes:
        feas, d, load, ret, _, starts = eval_route(r)
        assert feas, f"{label}: route {r} infeasible"
        assert load <= CAP and ret <= DUE[0], (label, r)
        for i, s in zip(r, starts):
            assert READY[i] <= s <= DUE[i], (label, i, s)
    return total_dist(printed_routes)


def route_block(routes, stage):
    """Expected (label, value, exact) rows for one printed stage."""
    rows = []
    for r, route in enumerate(routes, 1):
        _, d, load, ret, _, starts = eval_route(route)
        rows.append((f"{stage} route {r} length", len(route), True))
        rows += [(f"{stage} route {r} customer {k + 1}", cust, True)
                 for k, cust in enumerate(route)]
        rows.append((f"{stage} route {r} load", load, True))
        rows.append((f"{stage} route {r} distance (km)", d, False))
        rows.append((f"{stage} route {r} return time (min)", ret, False))
        rows += [(f"{stage} route {r} service start at {cust} (min)",
                  s, False) for cust, s in zip(route, starts)]
    return rows


def main():
    with open(os.path.join(HERE, "vrptw.m"), encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (XY, DEM, READY, DUE, SERV, CAP,
                                    NVEH, N), \
        "vrptw.m data differs from the checker's cross-check constants"

    cw_routes, merges, rej_cap, rej_win = clarke_wright()
    cw_total = total_dist(cw_routes)
    ls_routes, moves = local_search(cw_routes)
    ls_total = total_dist(ls_routes)
    improvement = 100 * (cw_total - ls_total) / cw_total
    total_dem = sum(DEM)

    summary = [eval_route(r) for r in ls_routes]
    expected = [
        ("customers", N, True),
        ("vehicles available", NVEH, True),
        ("vehicle capacity", CAP, True),
        ("total demand", total_dem, True),
        ("capacity lower bound on vehicles",
         math.ceil(total_dem / CAP), True),
        ("savings routes", len(cw_routes), True),
        ("savings total distance (km)", cw_total, False),
        ("merges accepted", merges, True),
        ("candidate merges rejected, capacity", rej_cap, True),
        ("candidate merges rejected, time windows", rej_win, True),
    ]
    expected += route_block(cw_routes, "savings")
    expected += [
        ("local-search moves applied", moves, True),
        ("local-search routes", len(ls_routes), True),
        ("local-search total distance (km)", ls_total, False),
        ("improvement over savings (%)", improvement, False),
    ]
    expected += route_block(ls_routes, "local-search")
    expected += [
        ("customers served", sum(len(r) for r in ls_routes), True),
        ("time-window violations", 0, True),
        ("capacity violations", 0, True),
        ("largest route load", max(s[2] for s in summary), True),
        ("latest return time (min)", max(s[3] for s in summary), False),
        ("total waiting time (min)", sum(s[4] for s in summary), False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed), len(expected))

    # The printed routes themselves must be feasible solutions.
    def printed_routes_at(offset, count):
        routes = []
        for _ in range(count):
            length = int(printed[offset])
            routes.append([int(v) for v in
                           printed[offset + 1:offset + 1 + length]])
            offset += 1 + 2 * length + 3
        return routes

    cw_printed = printed_routes_at(10, len(cw_routes))
    ls_offset = 10 + sum(2 * len(r) + 4 for r in cw_routes) + 4
    ls_printed = printed_routes_at(ls_offset, len(ls_routes))
    assert abs(validate_printed_routes(cw_printed, "printed savings")
               - printed[6]) < 1e-6
    assert abs(validate_printed_routes(ls_printed, "printed local search")
               - ls_total) < 1e-6

    print(f"{'#':>3}  {'quantity':<48} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<48} {got:>12.10g} {want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    # Exact optimum, by enumeration and by MILP; they must agree.
    opt_enum, opt_routes, n_subsets = exact_by_enumeration()
    opt_milp, milp_routes = exact_by_milp()
    assert math.isclose(opt_enum, opt_milp, rel_tol=1e-9), \
        (opt_enum, opt_milp)
    for routes, label in [(opt_routes, "enumeration optimum"),
                          (milp_routes, "MILP optimum")]:
        assert len(routes) <= NVEH, (label, routes)
        assert abs(validate_printed_routes(routes, label)
                   - opt_enum) < 1e-6, label
    cw_gap = 100 * (cw_total / opt_enum - 1)
    ls_gap = 100 * (ls_total / opt_enum - 1)

    print(f"PASS: {len(expected)}/{len(expected)} printed values match "
          f"the independent recomputation (independent savings + local "
          f"search, printed routes validated feasible; counts/ids/loads "
          f"exact, distances/times rel. tol. 1e-6).")
    print(f"Exact optimum: {opt_enum:.10g} km with {len(opt_routes)} "
          f"vehicles (subset enumeration over {n_subsets} feasible "
          f"subsets, agreed by vehicle-indexed MILP/HiGHS). Savings: "
          f"{cw_total:.10g} km, gap {cw_gap:.4g}%; after local search: "
          f"{ls_total:.10g} km, gap {ls_gap:.4g}%.")
    print(f"One optimal solution: {opt_routes}; MILP routes: "
          f"{milp_routes}.")


if __name__ == "__main__":
    main()
