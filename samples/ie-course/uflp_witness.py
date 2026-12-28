#!/usr/bin/env python3
"""Independent witness for uflp.m (uncapacitated
facility location).

The raw instance (depot and customer coordinates,
fixed opening costs, demands, transport rate, and the
two sensitivity factors) is parsed out of uflp.m and
cross-checked against the constants below, so script
and witness cannot silently disagree about the
instance. Every printed number is then checked by
routes that do not reuse the .m code:

  * the exact optimum is proved by enumerating all
    2^8 - 1 nonempty depot subsets per case (base,
    demand +20%, fixed costs x1.5) with the optimal
    assignment per subset -- each customer to its
    cheapest open depot -- so no solver is trusted
    for the integer optimum the intlinprog call
    claims; the optimum subset is asserted unique
    with a margin, and a proper subset (neither one
    depot nor all eight) in every case;
  * the LP-relaxation bound is recomputed with
    SciPy/HiGHS, and the printed fractional y is
    validated as a certificate: 0 <= y <= 1, and the
    printed per-customer LP transport costs equal
    the cheapest assignment respecting the caps
    x(i, j) <= y(i) (fill depots in cost order), so
    printed fixed part plus transport part is the
    LP optimum, not merely a number near it;
  * the printed exact and heuristic open sets and
    assignments are validated as certificates
    (assignment only to open depots, each customer
    to a cheapest open depot, fixed/transport split
    recomputed), and the greedy-add history and the
    local-search move sequence (add/drop/swap,
    best improvement, the documented scan and tie
    order) are replicated independently from the raw
    data, neighbourhood evaluation count included;
  * benchmarks (sole-open costs, best single depot,
    all-open cost, transport-only bound), per-depot
    loads, gaps and the sensitivity deltas are
    recomputed from the raw data.

The .m script is run through Taraz (mr.run_source);
integers, counts and indices are compared exactly,
the rest to 1e-6 relative (the script prints %.10g).
"""
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against uflp.m.
DEPOT_X = [26, 43, 85, 71, 90, 83, 8, 69]
DEPOT_Y = [35, 19, 27, 71, 66, 14, 5, 89]
FIXED = [20000, 16000, 12000, 16000, 7000, 26000,
         5000, 5000]
CUST_X = [97, 60, 32, 81, 70, 37, 24, 50, 86, 39,
          64, 96, 30, 95, 5, 83, 17, 32, 36, 75]
CUST_Y = [16, 72, 71, 24, 29, 4, 82, 57, 21, 31,
          71, 62, 67, 47, 41, 50, 43, 2, 3, 86]
DEM = [55, 180, 85, 100, 140, 140, 55, 100, 120, 120,
       140, 70, 85, 85, 160, 140, 100, 140, 70, 85]
RATE, GROWTH, FIXED_MULT = 2.0, 1.2, 1.5
ND, NC = len(DEPOT_X), len(CUST_X)
DIST = [[math.hypot(DEPOT_X[i] - CUST_X[j],
                    DEPOT_Y[i] - CUST_Y[j])
         for j in range(NC)] for i in range(ND)]


def parse_m_data(source):
    """Extract the raw instance vectors and scalars."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def vec(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [float(v) for v in body.split()
                if v != "..."]

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([\d.]+);",
                               code).group(1))

    return (vec("depotX"), vec("depotY"), vec("fixed"),
            vec("custX"), vec("custY"), vec("dem"),
            scalar("rate"), scalar("growth"),
            scalar("fixedMult"))


def cost_matrix(dem):
    return [[dem[j] * RATE * DIST[i][j] for j in range(NC)]
            for i in range(ND)]


def eval_set(open_set, C, fixed):
    """Fixed plus cheapest-open assignment; inf if empty.
    Summation order mirrors the .m eval_set."""
    if not open_set:
        return math.inf
    total = 0.0
    for i in range(ND):
        if i in open_set:
            total += fixed[i]
    for j in range(NC):
        total += min(C[i][j] for i in open_set)
    return total


def assign_cheapest(open_set, C):
    """Cheapest open depot per customer (0-based),
    ties to the lowest index."""
    out = []
    for j in range(NC):
        best_i, best_c = None, math.inf
        for i in range(ND):
            if i in open_set and C[i][j] < best_c:
                best_i, best_c = i, C[i][j]
        out.append(best_i)
    return out


def enumerate_optimum(C, fixed):
    """Exact optimum over all nonempty subsets, with
    the margin to the second-best subset."""
    ranked = []
    for mask in range(1, 1 << ND):
        s = {i for i in range(ND) if mask >> i & 1}
        ranked.append((eval_set(s, C, fixed), s))
    ranked.sort(key=lambda t: t[0])
    return ranked[0][0], ranked[0][1], \
        ranked[1][0] - ranked[0][0]


def lp_bound(C, fixed):
    """LP relaxation optimum by HiGHS. Variable order:
    y(0..ND-1), then x(i, j) at ND + i*NC + j."""
    nvar = ND + ND * NC
    f = list(fixed) + [C[i][j] for i in range(ND)
                       for j in range(NC)]
    a_ub, b_ub = [], []
    for i in range(ND):
        for j in range(NC):
            row = np.zeros(nvar)
            row[ND + i * NC + j] = 1.0
            row[i] = -1.0
            a_ub.append(row)
            b_ub.append(0.0)
    a_eq, b_eq = [], []
    for j in range(NC):
        row = np.zeros(nvar)
        for i in range(ND):
            row[ND + i * NC + j] = 1.0
        a_eq.append(row)
        b_eq.append(1.0)
    res = linprog(f, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq,
                  b_eq=b_eq, bounds=[(0, 1)] * nvar,
                  method="highs")
    assert res.status == 0, res.message
    return float(res.fun)


def lp_customer_costs(y_lp, C):
    """Cheapest per-customer transport under the caps
    x(i, j) <= y(i): fill depots in cost order."""
    out = []
    for j in range(NC):
        remaining, cost = 1.0, 0.0
        for i in sorted(range(ND), key=lambda i: C[i][j]):
            take_x = min(y_lp[i], remaining)
            cost += take_x * C[i][j]
            remaining -= take_x
            if remaining <= 0:
                break
        assert remaining <= 1e-9, (j, remaining)
        out.append(cost)
    return out


def greedy(C, fixed):
    """Greedy add, documented scan/tie order. Returns
    (open set, total, [(added, cost after), ...])."""
    open_set, cur, hist = set(), math.inf, []
    while True:
        best_i, best_cost = None, math.inf
        for i in range(ND):
            if i not in open_set:
                cand = eval_set(open_set | {i}, C, fixed)
                if cand < best_cost:
                    best_i, best_cost = i, cand
        if best_i is None or best_cost >= cur - 1e-9:
            break
        open_set.add(best_i)
        cur = best_cost
        hist.append((best_i, cur))
    return open_set, cur, hist


def local_search(open_set, cur, C, fixed):
    """Best-improvement add/drop/swap in the documented
    scan order. Returns (open set, total, moves,
    evaluations); a move is (type, out, in, cost after,
    open count after) with 0-based depots, -1 for none."""
    open_set = set(open_set)
    moves, evals = [], 0
    while True:
        best = (cur, 0, -1, -1)   # cost, type, out, in

        def consider(cand_set, mtype, out_i, in_i):
            nonlocal best, evals
            cand = eval_set(cand_set, C, fixed)
            evals += 1
            if cand < best[0] - 1e-9:
                best = (cand, mtype, out_i, in_i)

        for i in range(ND):                    # adds
            if i not in open_set:
                consider(open_set | {i}, 1, -1, i)
        if len(open_set) > 1:                  # drops
            for i in range(ND):
                if i in open_set:
                    consider(open_set - {i}, 2, i, -1)
        for i in range(ND):                    # swaps
            if i in open_set:
                for k in range(ND):
                    if k not in open_set:
                        consider((open_set - {i}) | {k},
                                 3, i, k)
        if best[1] == 0:
            break
        if best[2] >= 0:
            open_set.discard(best[2])
        if best[3] >= 0:
            open_set.add(best[3])
        cur = best[0]
        moves.append((best[1], best[2], best[3], cur,
                      len(open_set)))
    return open_set, cur, moves, evals


def split(open_set, assign, C, fixed):
    fixed_tot = sum(fixed[i] for i in range(ND)
                    if i in open_set)
    trans_tot = sum(C[assign[j]][j] for j in range(NC))
    return fixed_tot, trans_tot, fixed_tot + trans_tot


def main():
    with open(os.path.join(HERE, "uflp.m"),
              encoding="utf-8") as fh:
        source = fh.read()
    parsed = parse_m_data(source)
    expected = ([float(v) for v in DEPOT_X],
                [float(v) for v in DEPOT_Y],
                [float(v) for v in FIXED],
                [float(v) for v in CUST_X],
                [float(v) for v in CUST_Y],
                [float(v) for v in DEM],
                RATE, GROWTH, FIXED_MULT)
    assert parsed == expected, \
        "uflp.m data differs from witness constants"

    cases = [(list(map(float, DEM)), list(map(float, FIXED))),
             ([GROWTH * d for d in DEM],
              list(map(float, FIXED))),
             (list(map(float, DEM)),
              [FIXED_MULT * f for f in FIXED])]
    # Headline claims the .m header and the note make:
    # (optimum, open depots 1-based, LP bound, greedy
    # total, greedy depots, local-search total, final
    # depots, greedy steps, local-search moves).
    claims = [
        (133350.37193751772, (1, 3, 8), 132718.91208489155,
         135840.71300498978, (2, 3, 4), 133350.37193751772,
         (1, 3, 8), 3, 2),
        (151863.616491093, (1, 3, 5, 7, 8),
         151367.8078841409, 154208.85560598772, (2, 3, 4),
         154208.85560598772, (2, 3, 4), 3, 0),
        (145152.85328592552, (3, 7, 8), 145152.85328592552,
         157840.71300498978, (2, 3, 4), 145152.85328592552,
         (3, 7, 8), 3, 2),
    ]

    solved = []
    for (dem, fixed), claim in zip(cases, claims):
        C = cost_matrix(dem)
        opt, open_set, margin = enumerate_optimum(C, fixed)
        bound = lp_bound(C, fixed)
        g_set, g_tot, g_hist = greedy(C, fixed)
        l_set, l_tot, l_moves, l_evals = local_search(
            g_set, g_tot, C, fixed)
        assert math.isclose(opt, claim[0], rel_tol=1e-9)
        assert tuple(sorted(i + 1 for i in open_set)) \
            == claim[1]
        assert margin > 100, margin   # unique optimum
        assert 1 < len(open_set) < ND  # proper subset
        assert math.isclose(bound, claim[2], rel_tol=1e-9)
        assert bound <= opt + 1e-6
        assert math.isclose(g_tot, claim[3], rel_tol=1e-9)
        assert tuple(sorted(i + 1 for i in g_set)) == claim[4]
        assert math.isclose(l_tot, claim[5], rel_tol=1e-9)
        assert tuple(sorted(i + 1 for i in l_set)) == claim[6]
        assert len(g_hist) == claim[7]
        assert len(l_moves) == claim[8]
        assert g_tot >= opt - 1e-9 and l_tot <= g_tot + 1e-9
        solved.append((C, opt, open_set, bound, g_set,
                       g_tot, g_hist, l_set, l_tot, l_moves,
                       l_evals))

    printed = [float(v) for v in run_source(source).output]
    pos, checks = [0], [0]

    def take(label, want, exact=False):
        got = printed[pos[0]]
        pos[0] += 1
        checks[0] += 1
        if exact:
            assert got == want, \
                f"row {pos[0]} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {pos[0]} {label}: {got} != {want}"
        return got

    def take_raw(label):
        got = printed[pos[0]]
        pos[0] += 1
        checks[0] += 1
        return got

    take("depots", ND, True)
    take("customers", NC, True)
    take("rate", RATE, True)
    take("growth", GROWTH)
    take("fixed multiplier", FIXED_MULT)
    take("variables", ND + ND * NC, True)
    take("linking constraints", ND * NC, True)
    take("assignment constraints", NC, True)
    for i in range(ND):
        take(f"depot {i + 1} x", DEPOT_X[i], True)
        take(f"depot {i + 1} y", DEPOT_Y[i], True)
        take(f"depot {i + 1} fixed", FIXED[i], True)
    for j in range(NC):
        take(f"customer {j + 1} x", CUST_X[j], True)
        take(f"customer {j + 1} y", CUST_Y[j], True)
        take(f"customer {j + 1} demand", DEM[j], True)
    take("total demand", sum(DEM), True)
    take("mean demand", sum(DEM) / NC)

    summaries = []
    for ci, ((dem, fixed), sol) in enumerate(
            zip(cases, solved)):
        (C, opt, open_set, bound, g_set, g_tot, g_hist,
         l_set, l_tot, l_moves, l_evals) = sol
        label = ["base", "demand+20%", "fixedx1.5"][ci]
        total_dem = sum(dem)
        for j in range(NC):
            take(f"{label} dem({j + 1})", dem[j])
        for i in range(ND):
            take(f"{label} fixed({i + 1})", fixed[i])
        take(f"{label} total demand", total_dem)
        take(f"{label} all fixed", sum(fixed))

        sole = [eval_set({i}, C, fixed) for i in range(ND)]
        for i in range(ND):
            take(f"{label} sole-open depot {i + 1}", sole[i])
        best_single = min(range(ND), key=lambda i: sole[i])
        take(f"{label} best single depot",
             best_single + 1, True)
        take(f"{label} best single cost", sole[best_single])
        take(f"{label} all-open cost",
             eval_set(set(range(ND)), C, fixed))
        trans_lb = sum(min(C[i][j] for i in range(ND))
                       for j in range(NC))
        take(f"{label} transport-only bound", trans_lb)
        take(f"{label} bound plus cheapest fixed",
             trans_lb + min(fixed))

        # Exact solution as a certificate.
        y = [int(take_raw(f"{label} y")) for _ in range(ND)]
        assert y == [1 if i in open_set else 0
                     for i in range(ND)], (label, y)
        take(f"{label} open count", len(open_set), True)
        assign = [int(take_raw(f"{label} assignment"))
                  for _ in range(NC)]
        want_assign = [i + 1 for i in
                       assign_cheapest(open_set, C)]
        assert assign == want_assign, (label, assign)
        for j in range(NC):
            take(f"{label} assigned cost customer {j + 1}",
                 C[assign[j] - 1][j])
        for i in range(ND):
            mine = [j for j in range(NC)
                    if assign[j] == i + 1]
            take(f"{label} depot {i + 1} customers",
                 len(mine), True)
            take(f"{label} depot {i + 1} load",
                 sum(dem[j] for j in mine))
            take(f"{label} depot {i + 1} fixed paid",
                 y[i] * fixed[i])
            take(f"{label} depot {i + 1} transport",
                 sum(C[i][j] for j in mine))
        fixed_tot, trans_tot, _ = split(
            open_set, [a - 1 for a in assign], C, fixed)
        take(f"{label} fixed total", fixed_tot)
        take(f"{label} transport total", trans_tot)
        take(f"{label} optimum", opt)
        take(f"{label} intlinprog exitflag", 1, True)
        take(f"{label} optimum per unit demand",
             opt / total_dem)
        take(f"{label} fixed share %",
             100 * fixed_tot / opt)

        # LP relaxation: printed y as a certificate.
        y_lp = [take_raw(f"{label} LP y") for _ in range(ND)]
        assert all(-1e-9 <= v <= 1 + 1e-9 for v in y_lp), \
            (label, y_lp)
        assert sum(y_lp) >= 1 - 1e-9, (label, y_lp)
        lp_cust = lp_customer_costs(y_lp, C)
        for j in range(NC):
            take(f"{label} LP transport customer {j + 1}",
                 lp_cust[j])
        lp_fixed = sum(fixed[i] * y_lp[i] for i in range(ND))
        lp_trans = sum(lp_cust)
        assert math.isclose(lp_fixed + lp_trans, bound,
                            rel_tol=1e-6), \
            (label, lp_fixed + lp_trans, bound)
        take(f"{label} LP fixed part", lp_fixed)
        take(f"{label} LP transport part", lp_trans)
        take(f"{label} LP bound", bound)
        take(f"{label} fractional y count",
             sum(1 for v in y_lp
                 if abs(v - round(v)) > 1e-6), True)
        take(f"{label} integrality gap", opt - bound)
        take(f"{label} integrality gap %",
             100 * (opt / bound - 1))
        take(f"{label} linprog exitflag", 1, True)

        # Greedy add, replicated.
        take(f"{label} greedy steps", len(g_hist), True)
        for k, (added, cost_after) in enumerate(g_hist):
            take(f"{label} greedy step {k + 1} depot",
                 added + 1, True)
            take(f"{label} greedy step {k + 1} open count",
                 k + 1, True)
            take(f"{label} greedy step {k + 1} cost",
                 cost_after)
        y_g = [int(take_raw(f"{label} greedy y"))
               for _ in range(ND)]
        assert y_g == [1 if i in g_set else 0
                       for i in range(ND)], (label, y_g)
        assign_g = [int(take_raw(f"{label} greedy assignment"))
                    for _ in range(NC)]
        assert assign_g == [i + 1 for i in
                            assign_cheapest(g_set, C)], label
        gf, gt, _ = split(g_set, [a - 1 for a in assign_g],
                          C, fixed)
        take(f"{label} greedy fixed total", gf)
        take(f"{label} greedy transport total", gt)
        take(f"{label} greedy total", g_tot)
        take(f"{label} greedy gap", g_tot - opt)
        take(f"{label} greedy gap %", 100 * (g_tot / opt - 1))

        # Local search, replicated.
        take(f"{label} local-search moves", len(l_moves),
             True)
        for mtype, out_i, in_i, cost_after, open_after \
                in l_moves:
            take(f"{label} move type", mtype, True)
            take(f"{label} move depot closed", out_i + 1,
                 True)
            take(f"{label} move depot opened", in_i + 1,
                 True)
            take(f"{label} move cost after", cost_after)
            take(f"{label} move open count after",
                 open_after, True)
        take(f"{label} neighbourhood evaluations", l_evals,
             True)
        y_l = [int(take_raw(f"{label} local-search y"))
               for _ in range(ND)]
        assert y_l == [1 if i in l_set else 0
                       for i in range(ND)], (label, y_l)
        assign_l = [int(take_raw(
            f"{label} local-search assignment"))
            for _ in range(NC)]
        assert assign_l == [i + 1 for i in
                            assign_cheapest(l_set, C)], label
        lf, lt, _ = split(l_set, [a - 1 for a in assign_l],
                          C, fixed)
        take(f"{label} local-search fixed total", lf)
        take(f"{label} local-search transport total", lt)
        take(f"{label} local-search total", l_tot)
        take(f"{label} local-search gap", l_tot - opt)
        take(f"{label} local-search gap %",
             100 * (l_tot / opt - 1))
        take(f"{label} improvement over greedy",
             g_tot - l_tot)
        take(f"{label} improvement over greedy %",
             100 * (g_tot - l_tot) / g_tot)
        summaries.append((opt, len(open_set), bound))

    for a in (1, 2):
        take("sensitivity optimum delta",
             summaries[a][0] - summaries[0][0])
        take("sensitivity open-count delta",
             summaries[a][1] - summaries[0][1], True)
        take("sensitivity LP-bound delta",
             summaries[a][2] - summaries[0][2])

    assert pos[0] == len(printed), (pos[0], len(printed))
    assert checks[0] == len(printed)

    print(f"PASS {checks[0]}/{len(printed)}: printed values "
          f"match the independent recomputation (exact "
          f"optimum by enumeration of all {2 ** ND - 1} "
          f"nonempty depot subsets per case with optimal "
          f"assignment, unique and a proper subset; LP "
          f"bound by HiGHS with the printed fractional y "
          f"validated as a certificate; greedy-add history "
          f"and local-search moves replicated; benchmarks, "
          f"loads, gaps and sensitivity deltas recomputed; "
          f"integers exact, other values rel. tol. 1e-6).")
    for (dem, fixed), sol, claim in zip(cases, solved,
                                        claims):
        (C, opt, open_set, bound, g_set, g_tot, g_hist,
         l_set, l_tot, l_moves, l_evals) = sol
        print(f"open {claim[1]}: optimum {opt:.10g} "
              f"(LP bound {bound:.10g}, integrality gap "
              f"{opt - bound:.10g} = "
              f"{100 * (opt / bound - 1):.10g}%); greedy "
              f"{g_tot:.10g} open {claim[4]} "
              f"(+{100 * (g_tot / opt - 1):.10g}%), local "
              f"search {l_tot:.10g} open {claim[6]} "
              f"(+{100 * (l_tot / opt - 1):.10g}%, "
              f"{len(l_moves)} moves, {l_evals} evaluations).")


if __name__ == "__main__":
    main()
