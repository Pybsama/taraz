#!/usr/bin/env python3
"""Independent witness for benders.m (Benders
decomposition for plant opening and distribution).

Pure Python standard library only -- no SciPy, no LP
or MILP solver -- so every number is checked by
enumeration, exact rational arithmetic, or a
certificate:

  * Shipment costs are recomputed exactly by integer
    min-cost flow (successive shortest paths on the
    source -> plant -> customer -> sink network),
    an algorithm the .m script never uses (it calls
    linprog).  All data are integers, so the flow
    optimum is an integer and is compared exactly.
  * Every Benders iteration is certified, not
    replayed: the printed alpha/beta must be dual
    feasible (alpha, beta >= 0 and
    alpha(j) - beta(i) <= C(i, j)) with dual
    objective equal to the min-cost-flow shipment
    cost at that y, which proves both optimal; each
    optimality cut is checked to underestimate the
    true shipment cost at ALL 32 plant combinations
    (where feasible); and the master optimum LB is
    recomputed by brute force over all 32 y with
    eta = max(0, largest cut right-hand side), the
    printed y being required to attain it.  LB <=
    true optimum <= UB is checked at every iteration
    against the enumerated optimum.
  * The full enumeration, greedy drop heuristic and
    the three scenarios are re-run from scratch with
    min-cost-flow pricing (greedy closures are
    required to be best-saving at each step, ties
    allowed).
  * The LP-relaxation bound is recomputed with an
    exact rational (Fraction) two-phase simplex
    written in this file, and the printed fractional
    y is priced by the same simplex.

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once from
the stream and compared with an independently
computed value (integers exact, the rest to 1e-6
relative; the script prints %.10g) or certified as
above where the quantity is not unique (dual
solutions, shipment matrix, LP-relaxation y).
"""
import heapq
import os
import re
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

FIXED_DATA = [750, 1000, 950, 850, 1050]
CAP_DATA = [107, 115, 169, 136, 107]
D_DATA = [57, 55, 27, 56, 48, 37, 33, 25]
C_DATA = [[10, 7, 9, 5, 10, 6, 3, 6],
          [6, 9, 10, 11, 4, 7, 7, 8],
          [8, 10, 5, 8, 9, 3, 4, 2],
          [11, 13, 5, 7, 13, 6, 6, 5],
          [7, 9, 12, 13, 3, 9, 9, 10]]
N, M = 5, 8


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def vector(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [int(v) for v in body.split()]

    body = re.search(r"\bC\s*=\s*\[(.*?)\];", code, re.S).group(1)
    matrix = [[int(v) for v in row.split()]
              for row in body.split(";")]
    return vector("fixed"), vector("cap"), vector("d"), matrix


def ship_cost_flow(y, demand):
    """Exact shipment cost at open set y by integer
    min-cost flow; None if capacity is short.
    Nodes: 0 source, 1..N plants, N+1..N+M customers,
    N+M+1 sink.  Successive shortest augmenting paths
    (Dijkstra with potentials; all costs integers)."""
    total = sum(demand)
    if sum(CAP_DATA[i] for i in range(N) if y[i]) < total:
        return None
    nv = N + M + 2
    graph = [[] for _ in range(nv)]  # [to, cap, cost, rev]

    def add(u, v, cap, cost):
        graph[u].append([v, cap, cost, len(graph[v])])
        graph[v].append([u, 0, -cost, len(graph[u]) - 1])

    for i in range(N):
        if y[i]:
            add(0, 1 + i, CAP_DATA[i], 0)
            for j in range(M):
                add(1 + i, 1 + N + j, total, C_DATA[i][j])
    for j in range(M):
        add(1 + N + j, nv - 1, demand[j], 0)
    flow = cost = 0
    potential = [0] * nv
    while flow < total:
        dist = [None] * nv
        prev = [None] * nv
        dist[0] = 0
        heap = [(0, 0)]
        while heap:
            du, u = heapq.heappop(heap)
            if dist[u] is not None and du > dist[u]:
                continue
            for k, e in enumerate(graph[u]):
                if e[1] > 0:
                    nd = du + e[2] + potential[u] - potential[e[0]]
                    if dist[e[0]] is None or nd < dist[e[0]]:
                        dist[e[0]] = nd
                        prev[e[0]] = (u, k)
                        heapq.heappush(heap, (nd, e[0]))
        assert dist[nv - 1] is not None
        for v in range(nv):
            if dist[v] is not None:
                potential[v] += dist[v]
        push = total - flow
        v = nv - 1
        while v != 0:
            u, k = prev[v]
            push = min(push, graph[u][k][1])
            v = u
        v = nv - 1
        while v != 0:
            u, k = prev[v]
            e = graph[u][k]
            e[1] -= push
            graph[v][e[3]][1] += push
            cost += push * e[2]
            v = u
        flow += push
    return cost


def enumerate_sets(fixed, demand, ban=-1):
    """All feasible open sets priced by min-cost flow,
    sorted by total cost."""
    rows = []
    for mask in range(2 ** N):
        y = tuple((mask >> i) & 1 for i in range(N))
        if ban >= 0 and y[ban]:
            continue
        ship = ship_cost_flow(y, demand)
        if ship is None:
            continue
        rows.append((sum(fixed[i] for i in range(N) if y[i])
                     + ship, y, ship))
    rows.sort(key=lambda r: r[0])
    return rows


def simplex_min(cost, rows):
    """Exact min cost.v subject to rows, v >= 0.
    Each row is (coeffs, sense, rhs) with sense in
    '>=', '<=', rhs >= 0.  Two-phase tableau simplex
    over Fractions with Bland's rule; returns the
    exact optimum as a Fraction."""
    n = len(cost)
    # Columns: structural, then one slack/surplus per
    # row, then artificials for '>=' rows.
    nslack = len(rows)
    art_rows = [r for r, (_, sense, _) in enumerate(rows)
                if sense == ">="]
    nart = len(art_rows)
    width = n + nslack + nart
    tableau = []
    basis = []
    for r, (coeffs, sense, rhs) in enumerate(rows):
        row = [Fraction(0)] * width
        for k, v in enumerate(coeffs):
            row[k] = Fraction(v)
        if sense == "<=":
            row[n + r] = Fraction(1)
            basis.append(n + r)
        else:
            row[n + r] = Fraction(-1)
            acol = n + nslack + art_rows.index(r)
            row[acol] = Fraction(1)
            basis.append(acol)
        tableau.append(row + [Fraction(rhs)])
    art_cols = set(range(n + nslack, width))

    def pivot(enter, leave_row):
        piv = tableau[leave_row][enter]
        tableau[leave_row] = [v / piv for v in tableau[leave_row]]
        for r in range(len(tableau)):
            if r != leave_row and tableau[r][enter] != 0:
                factor = tableau[r][enter]
                tableau[r] = [a - factor * b for a, b
                              in zip(tableau[r],
                                     tableau[leave_row])]
        basis[leave_row] = enter

    def run(objective, forbidden):
        # objective: cost per column; reduced costs are
        # recomputed from the basis each iteration.
        for _ in range(10000):
            enter = None
            for k in range(width):
                if k in basis or k in forbidden:
                    continue
                rc = objective[k] - sum(
                    objective[basis[r]] * tableau[r][k]
                    for r in range(len(tableau)))
                if rc < 0:
                    enter = k
                    break  # Bland: smallest index
            if enter is None:
                return sum(objective[basis[r]]
                           * tableau[r][width]
                           for r in range(len(tableau)))
            leave = None
            best_ratio = None
            for r in range(len(tableau)):
                if tableau[r][enter] > 0:
                    ratio = tableau[r][width] / tableau[r][enter]
                    if (best_ratio is None or ratio < best_ratio
                            or (ratio == best_ratio
                                and basis[r] < basis[leave])):
                        best_ratio = ratio
                        leave = r
            assert leave is not None, "unbounded"
            pivot(enter, leave)
        raise AssertionError("simplex did not converge")

    if nart:
        phase1 = [Fraction(1) if k in art_cols else Fraction(0)
                  for k in range(width)]
        assert run(phase1, set()) == 0, "infeasible"
        # Drive any artificial still basic (at zero)
        # out of the basis before phase 2.
        for r in range(len(tableau)):
            if basis[r] in art_cols:
                for k in range(width):
                    if k not in art_cols and tableau[r][k] != 0:
                        pivot(k, r)
                        break
    objective = [Fraction(cost[k]) if k < n else Fraction(0)
                 for k in range(width)]
    return run(objective, art_cols)


def lp_relaxation():
    """Exact LP-relaxation optimum of the full model:
    variables x row-major then y."""
    cost = [C_DATA[i][j] for i in range(N) for j in range(M)] \
        + FIXED_DATA
    rows = []
    for j in range(M):
        coeffs = [0] * (N * M + N)
        for i in range(N):
            coeffs[i * M + j] = 1
        rows.append((coeffs, ">=", D_DATA[j]))
    for i in range(N):
        coeffs = [0] * (N * M + N)
        for j in range(M):
            coeffs[i * M + j] = 1
        coeffs[N * M + i] = -CAP_DATA[i]
        rows.append((coeffs, "<=", 0))
    for i in range(N):
        coeffs = [0] * (N * M + N)
        coeffs[N * M + i] = 1
        rows.append((coeffs, "<=", 1))
    return simplex_min(cost, rows)


def shipment_lp_fractional(y):
    """Exact shipment LP cost with fractional plant
    capacities cap(i)*y(i).  y comes from the printed
    stream (%.10g, so rounded); each entry is
    recovered as the rational with denominator at
    most 10^6 nearest the printed value (here exactly
    48/115 and 7/68), without which the rounded y
    would be a hair infeasible."""
    cost = [C_DATA[i][j] for i in range(N) for j in range(M)]
    rows = []
    for j in range(M):
        coeffs = [0] * (N * M)
        for i in range(N):
            coeffs[i * M + j] = 1
        rows.append((coeffs, ">=", D_DATA[j]))
    for i in range(N):
        coeffs = [0] * (N * M)
        for j in range(M):
            coeffs[i * M + j] = 1
        rows.append((coeffs, "<=",
                     Fraction(CAP_DATA[i]) * Fraction(y[i])
                     .limit_denominator(10 ** 6)))
    return simplex_min(cost, rows)


def main():
    with open(os.path.join(HERE, "benders.m")) as fh:
        source = fh.read()
    fixed, cap, demand, matrix = parse_m_data(source)
    assert (fixed, cap, demand, matrix) == \
        (FIXED_DATA, CAP_DATA, D_DATA, C_DATA)

    enum_rows = enumerate_sets(FIXED_DATA, D_DATA)
    optimum = enum_rows[0][0]
    # True shipment cost of every combination (None
    # where infeasible), for cut-validity checks.
    true_ship = {}
    for mask in range(2 ** N):
        y = tuple((mask >> i) & 1 for i in range(N))
        true_ship[y] = ship_cost_flow(y, D_DATA)

    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take(count=1):
        nonlocal cursor, checks
        vals = printed[cursor:cursor + count]
        assert len(vals) == count
        cursor += count
        checks += count
        return vals[0] if count == 1 else vals

    def close(got, want, tol=1e-6):
        assert abs(got - want) <= tol * max(1.0, abs(want)), \
            (got, want)

    def exact(got, want):
        assert got == want, (got, want)

    exact(take(), N)
    exact(take(), M)
    for want in FIXED_DATA:
        exact(take(), want)
    for want in CAP_DATA:
        exact(take(), want)
    for want in D_DATA:
        exact(take(), want)
    exact(take(), sum(D_DATA))
    exact(take(), sum(CAP_DATA))
    for i in range(N):
        for j in range(M):
            exact(take(), C_DATA[i][j])

    n_iter = int(take())
    cuts = []        # (const, coeffs) optimality cuts
    feas_cut = False
    incumbent = None
    trace_lb = []
    distinct = []
    for it in range(n_iter):
        y = tuple(int(v) for v in take(N))
        assert all(v in (0, 1) for v in y)
        if y not in distinct:
            distinct.append(y)
        eta = take()
        lb = take()
        opened = take()
        ship = take()
        tot = take()
        ub = take()
        gap = take()
        under = take()
        alpha = take(M)
        beta = take(N)
        const = take()
        coeff = take(N)
        cut = int(take())
        exact(opened, sum(CAP_DATA[i] for i in range(N) if y[i]))
        # Master optimum by brute force over all y,
        # with the cuts generated before this iteration.
        def master_obj(yy):
            if feas_cut and sum(CAP_DATA[i] for i in range(N)
                                if yy[i]) < sum(D_DATA):
                return None
            eta_min = 0.0
            for c0, cf in cuts:
                eta_min = max(eta_min, c0 - sum(
                    cf[i] for i in range(N) if yy[i]))
            return (sum(FIXED_DATA[i] for i in range(N) if yy[i])
                    + eta_min, eta_min)
        candidates = [master_obj(tuple((mask >> i) & 1
                                       for i in range(N)))
                      for mask in range(2 ** N)]
        candidates = [c for c in candidates if c is not None]
        close(lb, min(c[0] for c in candidates))
        mine = master_obj(y)
        assert mine is not None
        close(lb, mine[0])
        close(eta, mine[1])
        close(lb, sum(FIXED_DATA[i] for i in range(N) if y[i])
              + eta)
        assert lb <= optimum + 1e-6
        trace_lb.append(lb)
        if true_ship[y] is None:
            # Infeasible iteration: sentinel values,
            # zero duals, feasibility cut added.
            exact(ship, -1)
            exact(tot, -1)
            exact(gap, -1)
            exact(under, -1)
            if incumbent is None:
                exact(ub, -1)
            else:
                exact(ub, incumbent)
            assert all(v == 0 for v in alpha + beta)
            exact(const, 0)
            assert all(v == 0 for v in coeff)
            exact(cut, 1)
            assert opened < sum(D_DATA)
            feas_cut = True
            continue
        exact(ship, true_ship[y])
        exact(tot, sum(FIXED_DATA[i] for i in range(N) if y[i])
              + ship)
        incumbent = tot if incumbent is None \
            else min(incumbent, tot)
        exact(ub, incumbent)
        assert optimum <= ub
        close(gap, ub - lb)
        close(under, ship - eta)
        # Dual certificate for the shipment cost.
        assert all(v >= -1e-9 for v in alpha + beta)
        for i in range(N):
            for j in range(M):
                assert alpha[j] - beta[i] \
                    <= C_DATA[i][j] + 1e-9
        close(const, sum(D_DATA[j] * alpha[j]
                         for j in range(M)))
        for i in range(N):
            close(coeff[i], CAP_DATA[i] * beta[i])
        close(const - sum(coeff[i] for i in range(N) if y[i]),
              ship)
        # The cut underestimates shipment cost at every
        # feasible combination.
        for yy, s in true_ship.items():
            if s is not None:
                assert const - sum(coeff[i] for i in range(N)
                                   if yy[i]) <= s + 1e-6
        if it == n_iter - 1:
            exact(cut, 0)
            close(gap, 0)
        else:
            exact(cut, 2)
            assert gap > 1e-6
            cuts.append((const, coeff))

    n_feas = int(take())
    n_opt = int(take())
    exact(n_feas, 1)
    exact(n_opt, n_iter - 2)
    exact(take(), len(distinct))
    best_y = tuple(int(v) for v in take(N))
    exact(take(), sum(FIXED_DATA[i] for i in range(N)
                      if best_y[i]))
    exact(take(), true_ship[best_y])
    exact(take(), optimum)
    assert sum(FIXED_DATA[i] for i in range(N) if best_y[i]) \
        + true_ship[best_y] == optimum
    x_rows = [take(M) for _ in range(N)]
    for i in range(N):
        assert all(v >= -1e-9 for v in x_rows[i])
        assert sum(x_rows[i]) <= CAP_DATA[i] * best_y[i] + 1e-6
    for j in range(M):
        assert sum(x_rows[i][j] for i in range(N)) \
            >= D_DATA[j] - 1e-6
    close(sum(C_DATA[i][j] * x_rows[i][j]
              for i in range(N) for j in range(M)),
          true_ship[best_y])
    loads = take(N)
    for i in range(N):
        close(loads[i], sum(x_rows[i]))
    ratios = take(N)
    for i in range(N):
        close(ratios[i], loads[i] / CAP_DATA[i])
    final_alpha = take(M)
    final_beta = take(N)
    assert all(v >= -1e-9 for v in final_alpha + final_beta)
    for i in range(N):
        for j in range(M):
            assert final_alpha[j] - final_beta[i] \
                <= C_DATA[i][j] + 1e-9
    close(sum(D_DATA[j] * final_alpha[j] for j in range(M))
          - sum(CAP_DATA[i] * best_y[i] * final_beta[i]
                for i in range(N)), true_ship[best_y])

    # Enumeration block.
    exact(take(), 2 ** N)
    exact(take(), len(enum_rows))
    exact(take(), enum_rows[0][0])
    enum_y = tuple(int(v) for v in take(N))
    exact(take(), true_ship[enum_y])
    assert sum(FIXED_DATA[i] for i in range(N) if enum_y[i]) \
        + true_ship[enum_y] == enum_rows[0][0]
    exact(take(), enum_rows[1][0])
    second_y = tuple(int(v) for v in take(N))
    assert sum(FIXED_DATA[i] for i in range(N) if second_y[i]) \
        + true_ship[second_y] == enum_rows[1][0]
    exact(take(), enum_rows[-1][0])
    worst_y = tuple(int(v) for v in take(N))
    assert sum(FIXED_DATA[i] for i in range(N) if worst_y[i]) \
        + true_ship[worst_y] == enum_rows[-1][0]
    all_open = tuple([1] * N)
    exact(take(), sum(FIXED_DATA) + true_ship[all_open])
    exact(take(), true_ship[all_open])

    # LP relaxation block: exact rational simplex.
    lp_bound = take()
    y_lp = take(N)
    fixed_lp = take()
    ship_lp = take()
    lp_gap = take()
    lp_gap_pct = take()
    exact_lp = lp_relaxation()
    close(lp_bound, float(exact_lp))
    assert all(-1e-9 <= v <= 1 + 1e-9 for v in y_lp)
    close(fixed_lp, sum(FIXED_DATA[i] * y_lp[i]
                        for i in range(N)))
    close(ship_lp, float(shipment_lp_fractional(y_lp)),
          tol=1e-5)
    close(lp_bound, fixed_lp + ship_lp)
    close(lp_gap, optimum - lp_bound)
    close(lp_gap_pct, 100 * lp_gap / optimum)

    # Greedy drop block, re-run with flow pricing;
    # each printed closure must be best-saving.
    exact(take(), sum(FIXED_DATA) + true_ship[all_open])
    g_steps = int(take())
    g_y = list(all_open)
    g_tot = sum(FIXED_DATA) + true_ship[all_open]
    for _ in range(g_steps):
        closed = int(take())
        after = take()
        options = []
        for i in range(N):
            if g_y[i]:
                trial = list(g_y)
                trial[i] = 0
                s = ship_cost_flow(tuple(trial), D_DATA)
                if s is not None:
                    options.append(
                        (sum(FIXED_DATA[k] for k in range(N)
                             if trial[k]) + s, i))
        best_after = min(o[0] for o in options)
        assert best_after < g_tot
        exact(after, best_after)
        assert (after, closed - 1) in options
        g_y[closed - 1] = 0
        g_tot = after
    # No further profitable closure exists.
    for i in range(N):
        if g_y[i]:
            trial = list(g_y)
            trial[i] = 0
            s = ship_cost_flow(tuple(trial), D_DATA)
            if s is not None:
                assert sum(FIXED_DATA[k] for k in range(N)
                           if trial[k]) + s >= g_tot
    greedy_y = tuple(int(v) for v in take(N))
    exact(greedy_y, tuple(g_y))
    exact(take(), g_tot)
    exact(take(), g_tot - optimum)

    # Scenario blocks.
    scenarios = [
        (FIXED_DATA, [-(-115 * dv // 100) for dv in D_DATA], -1),
        (FIXED_DATA, D_DATA, 2),
        ([f * 13 // 10 for f in FIXED_DATA], D_DATA, -1),
    ]
    scenario_best_y = []
    for fixed_s, demand_s, ban in scenarios:
        rows = enumerate_sets(fixed_s, demand_s, ban)
        exact(take(), len(rows))
        exact(take(), rows[0][0])
        y_s = tuple(int(v) for v in take(N))
        ship_s = take()
        exact(ship_s, ship_cost_flow(y_s, demand_s))
        assert sum(fixed_s[i] for i in range(N) if y_s[i]) \
            + ship_s == rows[0][0]
        exact(take(), rows[1][0])
        scenario_best_y.append(y_s)

    # Flags, recomputed from verified quantities.
    flags = [
        n_iter == 7 and n_feas == 1 and n_opt == 5,
        abs(trace_lb[-1] - optimum) < 1e-9
        and optimum == 4335 and best_y == (1, 1, 1, 0, 0),
        all(trace_lb[k + 1] >= trace_lb[k] - 1e-9
            for k in range(len(trace_lb) - 1))
        and len(distinct) == 6,
        enum_rows[0][0] == optimum and len(enum_rows) == 15
        and enum_rows[1][0] == 4396,
        g_tot == optimum and g_steps == 2,
        lp_bound < optimum - 300
        and sum(1 for v in y_lp if 1e-9 < v < 1 - 1e-9) == 2,
        scenario_best_y[0] == (1, 0, 1, 1, 0)
        and scenario_best_y[1] == (1, 1, 0, 1, 0)
        and scenario_best_y[2] == best_y,
        all(loads[i] <= CAP_DATA[i] * best_y[i] + 1e-9
            for i in range(N))
        and all(sum(x_rows[i][j] for i in range(N))
                >= D_DATA[j] - 1e-9 for j in range(M))
        and abs(loads[0] - CAP_DATA[0]) < 1e-9,
    ]
    for want in flags:
        exact(take(), 1 if want else 0)
        assert want

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked independently in pure Python "
          f"(shipment costs by exact integer min-cost "
          f"flow; each dual pair certified feasible "
          f"with objective equal to the flow cost; "
          f"every optimality cut verified against all "
          f"32 plant combinations; master lower bounds "
          f"recomputed by brute force over all 32 y "
          f"with the cuts generated so far; optimum "
          f"{optimum} by enumeration of the "
          f"{len(enum_rows)} feasible combinations; "
          f"LP-relaxation bound {float(exact_lp):.10g} "
          f"(= {exact_lp}) by exact rational simplex; "
          f"greedy drop and three scenarios re-run; "
          f"integers exact, other values rel. tol. 1e-6).")
    print(f"Benders trace: LB "
          f"{[round(v, 6) for v in trace_lb]}, "
          f"{n_iter} iterations, {n_feas} feasibility + "
          f"{n_opt} optimality cuts, {len(distinct)} "
          f"distinct y of 32 proposed.")
    print(f"Optimum {optimum} at y {best_y} (fixed "
          f"{sum(FIXED_DATA[i] for i in range(N) if best_y[i])}, "
          f"shipment {true_ship[best_y]}); runner-up "
          f"{enum_rows[1][0]}; LP relaxation "
          f"{float(exact_lp):.6f} "
          f"({100 * (optimum - float(exact_lp)) / optimum:.4f}% "
          f"below optimum); greedy drop also {g_tot}.")


if __name__ == "__main__":
    main()
