#!/usr/bin/env python3
"""Independent witness for colgen.m (column generation
for cutting stock, Gilmore-Gomory master problem).

Pure Python standard library only -- no SciPy, no LP
solver -- so every number is checked by enumeration,
exact rational arithmetic, or a certificate:

  * All feasible patterns are enumerated by recursion
    over the five widths (39 patterns).  The pricing
    value printed at every CG iteration must equal
    max pi*a over this complete list, the printed
    pricing pattern must attain it, and the printed
    tie count must equal the number of enumerated
    patterns attaining it.
  * Each restricted master objective is recomputed
    exactly with Fractions by vertex enumeration:
    every subset of at most m columns together with
    an equal-size subset of demand rows is solved
    exactly, and the cheapest feasible vertex is the
    RMP optimum.  The printed dual prices pi are not
    recomputed (they are not unique under degeneracy);
    instead they are certified: pi >= 0, pi*a <= 1
    for every pattern then in the RMP, and pi*d
    equals the exact RMP optimum.
  * The final LP bound is certified the same way over
    ALL 39 patterns (pi*a <= 1 everywhere, pi*d =
    bound) together with the printed primal x, which
    must be feasible with sum(x) = bound.  No LP is
    solved anywhere in this file.
  * The integer optimum is computed by exact dynamic
    programming over the demand-capped state space
    (4*5*10*9*11 = 19800 states, one transition per
    enumerated pattern): the true optimum over all
    patterns, against which the printed restricted
    integer solution, the rounded-up LP solution and
    first-fit decreasing are all judged.
  * First-fit decreasing is re-run piece by piece.

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once from
the stream and either compared with an independently
computed value (integers exact, the rest to 1e-6
relative; the script prints %.10g) or certified as
above where the quantity is not unique (dual prices,
pricing pattern under ties, LP and integer solutions).
"""
import itertools
import math
import os
import re
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

L_DATA = 80
W_DATA = [38, 34, 26, 23, 18]
D_DATA = [3, 4, 9, 8, 10]
M = 5


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    length = int(re.search(r"\bL\s*=\s*(\d+);", code).group(1))

    def vector(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [int(v) for v in body.split()]

    return length, vector("w"), vector("d")


def enumerate_patterns(length, widths):
    """Every nonempty pattern a with w*a <= L, by
    recursion over widths.  Independent of the .m
    odometer and of its DP pricing."""
    out = []

    def rec(i, remaining, current):
        if i == len(widths):
            if any(current):
                out.append(tuple(current))
            return
        for k in range(remaining // widths[i] + 1):
            current.append(k)
            rec(i + 1, remaining - k * widths[i], current)
            current.pop()

    rec(0, length, [])
    return out


def solve_exact(matrix, rhs):
    """Solve a square system over Fractions; None if
    singular."""
    n = len(rhs)
    aug = [[Fraction(matrix[i][j]) for j in range(n)]
           + [Fraction(rhs[i])] for i in range(n)]
    for col in range(n):
        pivot = next((r for r in range(col, n)
                      if aug[r][col] != 0), None)
        if pivot is None:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        aug[col] = [v / scale for v in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [v - factor * u
                          for v, u in zip(aug[r], aug[col])]
    return [aug[i][n] for i in range(n)]


def rmp_optimum_exact(columns, demand):
    """Exact optimum of min sum(x) s.t. A x >= d,
    x >= 0 over the given columns, by vertex
    enumeration: at an optimal vertex the support S
    and a set T of tight demand rows with |T| = |S|
    determine x through a nonsingular subsystem
    A[T,S] x = d[T].  All such systems are tried."""
    m = len(demand)
    best = None
    for k in range(1, m + 1):
        for cols in itertools.combinations(
                range(len(columns)), k):
            for rows in itertools.combinations(range(m), k):
                matrix = [[columns[c][r] for c in cols]
                          for r in rows]
                rhs = [demand[r] for r in rows]
                sol = solve_exact(matrix, rhs)
                if sol is None or any(v < 0 for v in sol):
                    continue
                production = [
                    sum(columns[cols[j]][i] * sol[j]
                        for j in range(k)) for i in range(m)]
                if all(production[i] >= demand[i]
                       for i in range(m)):
                    total = sum(sol)
                    if best is None or total < best:
                        best = total
    assert best is not None
    return best


def integer_optimum_dp(patterns, demand):
    """Exact integer optimum over ALL patterns by DP
    over production states capped at demand."""
    start = tuple([0] * len(demand))
    goal = tuple(demand)
    dist = {start: 0}
    frontier = [start]
    while goal not in dist:
        nxt = []
        for state in frontier:
            for pat in patterns:
                new = tuple(min(demand[i], state[i] + pat[i])
                            for i in range(len(demand)))
                if new not in dist:
                    dist[new] = dist[state] + 1
                    nxt.append(new)
        frontier = nxt
    return dist[goal]


def first_fit_decreasing(length, widths, demand):
    items = []
    for wi, di in zip(widths, demand):
        items += [wi] * di
    loads = []
    for item in sorted(items, reverse=True):
        for b in range(len(loads)):
            if loads[b] + item <= length:
                loads[b] += item
                break
        else:
            loads.append(item)
    return loads


def main():
    with open(os.path.join(HERE, "colgen.m")) as fh:
        source = fh.read()
    length, widths, demand = parse_m_data(source)
    assert (length, widths, demand) == (L_DATA, W_DATA, D_DATA)

    patterns = enumerate_patterns(length, widths)
    assert len(patterns) == 39, len(patterns)
    ip_optimum = integer_optimum_dp(patterns, demand)
    ffd_loads = first_fit_decreasing(length, widths, demand)

    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take():
        nonlocal cursor
        value = printed[cursor]
        cursor += 1
        return value

    def check(label, got, want, exact=False):
        nonlocal checks
        checks += 1
        if exact:
            assert got == want, f"{label}: {got} != {want}"
        else:
            # abs_tol covers %.10g print rounding of the
            # LP solution propagated through production.
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=5e-9), \
                f"{label}: {got} != {want}"

    def certify(label, condition):
        nonlocal checks
        checks += 1
        assert condition, label

    # Header data.
    check("L", take(), length, exact=True)
    check("m", take(), M, exact=True)
    for i in range(M):
        check(f"w({i + 1})", take(), widths[i], exact=True)
    for i in range(M):
        check(f"d({i + 1})", take(), demand[i], exact=True)
    check("total pieces", take(), sum(demand), exact=True)
    total_width = sum(w * d for w, d in zip(widths, demand))
    check("total width", take(), total_width, exact=True)
    check("width bound", take(), total_width / length)
    check("ceil width bound", take(),
          math.ceil(total_width / length - 1e-9), exact=True)

    # Initial single-width patterns, row by row; these
    # seed the column list the trace is checked against.
    columns = []
    for i in range(M):
        row = [take() for _ in range(M)]
        want = [length // widths[i] if j == i else 0
                for j in range(M)]
        for j in range(M):
            check(f"initial pattern row {i + 1} col {j + 1}",
                  row[j], want[j], exact=True)
    columns = [tuple(length // widths[i] if j == i else 0
                     for j in range(M)) for i in range(M)]

    # CG trace.  Columns grow by the printed pricing
    # pattern whenever the printed added flag is 1.
    n_iter = int(take())
    check("iterations", n_iter, 6, exact=True)
    trace_obj = []
    trace_val = []
    trace_tie = []
    final_pi = None
    for it in range(n_iter):
        check(f"iter {it + 1} columns", take(),
              len(columns), exact=True)
        obj_printed = take()
        obj_exact = rmp_optimum_exact(columns, demand)
        check(f"iter {it + 1} RMP objective", obj_printed,
              float(obj_exact))
        trace_obj.append(obj_printed)
        pi = [take() for _ in range(M)]
        # Dual certificate for this RMP: pi >= 0,
        # pi*a <= 1 on its columns, pi*d = objective.
        for i in range(M):
            certify(f"iter {it + 1} pi({i + 1}) >= 0",
                    pi[i] >= -1e-12)
        assert all(sum(pi[i] * col[i] for i in range(M))
                   <= 1 + 1e-9 for col in columns), it
        assert abs(sum(pi[i] * demand[i] for i in range(M))
                   - float(obj_exact)) < 1e-7, it
        final_pi = pi
        # Pricing over the complete pattern list.
        values = [sum(pi[i] * pat[i] for i in range(M))
                  for pat in patterns]
        best = max(values)
        ties = sum(1 for v in values if v >= best - 1e-9)
        val_printed = take()
        check(f"iter {it + 1} pricing value", val_printed,
              best)
        trace_val.append(val_printed)
        check(f"iter {it + 1} reduced cost", take(),
              1.0 - best)
        pat = [take() for _ in range(M)]
        pat_int = tuple(int(round(v)) for v in pat)
        for i in range(M):
            certify(f"iter {it + 1} pattern entry {i + 1} "
                    f"integer", abs(pat[i] - pat_int[i]) < 1e-9)
        assert pat_int in patterns, (it, pat_int)
        assert abs(sum(pi[i] * pat_int[i] for i in range(M))
                   - best) < 1e-7, (it, pat_int, best)
        used = sum(widths[i] * pat_int[i] for i in range(M))
        check(f"iter {it + 1} pattern width", take(), used,
              exact=True)
        check(f"iter {it + 1} pattern waste", take(),
              length - used, exact=True)
        tie_printed = take()
        check(f"iter {it + 1} pricing ties", tie_printed,
              ties, exact=True)
        trace_tie.append(int(tie_printed))
        added = take()
        want_added = 1 if best > 1 + 1e-9 else 0
        check(f"iter {it + 1} added flag", added, want_added,
              exact=True)
        if want_added:
            assert pat_int not in columns, (it, pat_int)
            columns.append(pat_int)

    # The trace the header claims: two stalls, the bound
    # reached one iteration before it is certified.
    assert trace_tie == [1, 3, 2, 1, 1, 6], trace_tie
    assert abs(trace_obj[1] - trace_obj[2]) < 1e-9
    assert abs(trace_obj[4] - trace_obj[5]) < 1e-9
    assert trace_val[4] > 1.05 and trace_val[5] <= 1 + 1e-9

    # Final pattern set.
    n_cols = int(take())
    check("generated patterns", n_cols, len(columns),
          exact=True)
    assert n_cols == 10
    for i in range(M):
        for p in range(n_cols):
            check(f"pattern matrix ({i + 1},{p + 1})", take(),
                  columns[p][i], exact=True)
    for p in range(n_cols):
        check(f"waste pattern {p + 1}", take(),
              length - sum(widths[i] * columns[p][i]
                           for i in range(M)), exact=True)

    def production(x):
        return [sum(columns[p][i] * x[p]
                    for p in range(n_cols))
                for i in range(M)]

    # LP solution: certified, not recomputed (not unique).
    x_lp = [take() for _ in range(n_cols)]
    prod_lp = production(x_lp)
    for p in range(n_cols):
        certify(f"x({p + 1}) >= 0", x_lp[p] >= -1e-12)
    assert all(prod_lp[i] >= demand[i] - 1e-7
               for i in range(M))
    lp_bound = float(rmp_optimum_exact(columns, demand))
    assert abs(sum(x_lp) - lp_bound) < 1e-7
    # Full-LP certificate: final pi prices every one of
    # the 39 patterns at most 1 and pi*d = bound.
    assert all(sum(final_pi[i] * pat[i] for i in range(M))
               <= 1 + 1e-9 for pat in patterns)
    assert abs(sum(final_pi[i] * demand[i] for i in range(M))
               - lp_bound) < 1e-7
    assert abs(lp_bound - 193 / 18) < 1e-12
    for i in range(M):
        check(f"LP production({i + 1})", take(), prod_lp[i])
    for i in range(M):
        check(f"LP surplus({i + 1})", take(),
              prod_lp[i] - demand[i])
    check("LP bound", take(), lp_bound)
    check("ceil LP bound", take(),
          math.ceil(lp_bound - 1e-9), exact=True)
    frac = sum(1 for v in x_lp
               if abs(v - round(v)) > 1e-9)
    check("fractional x entries", take(), frac, exact=True)
    assert frac == 4

    # Naive rounding up of the printed LP solution.
    x_round = [take() for _ in range(n_cols)]
    for p in range(n_cols):
        check(f"rounded x({p + 1})", x_round[p],
              math.ceil(x_lp[p] - 1e-9), exact=True)
    prod_round = production(x_round)
    check("rolls after rounding", take(), sum(x_round),
          exact=True)
    assert sum(x_round) == ip_optimum + 1
    assert all(prod_round[i] >= demand[i] for i in range(M))
    for i in range(M):
        check(f"rounded production({i + 1})", take(),
              prod_round[i], exact=True)
    for i in range(M):
        check(f"rounded surplus({i + 1})", take(),
              prod_round[i] - demand[i], exact=True)

    # Integer solution over generated patterns, judged
    # against the exact DP optimum over all patterns.
    x_ip = [take() for _ in range(n_cols)]
    for p in range(n_cols):
        certify(f"integer x({p + 1})",
                abs(x_ip[p] - round(x_ip[p])) < 1e-9
                and x_ip[p] >= 0)
    prod_ip = production(x_ip)
    assert all(prod_ip[i] >= demand[i] for i in range(M))
    check("integer rolls", take(), ip_optimum, exact=True)
    assert sum(x_ip) == ip_optimum
    assert ip_optimum == math.ceil(lp_bound - 1e-9) == 11
    for i in range(M):
        check(f"integer production({i + 1})", take(),
              prod_ip[i], exact=True)
    for i in range(M):
        check(f"integer surplus({i + 1})", take(),
              prod_ip[i] - demand[i], exact=True)
    waste_ip = (ip_optimum * length
                - sum(widths[i] * prod_ip[i]
                      for i in range(M)))
    check("integer total waste", take(), waste_ip, exact=True)
    check("integrality gap", take(), ip_optimum - lp_bound)
    check("gap percent", take(),
          100 * (ip_optimum - lp_bound) / lp_bound)

    # First-fit decreasing.
    check("FFD bins", take(), len(ffd_loads), exact=True)
    assert len(ffd_loads) == ip_optimum + 1
    for b, load in enumerate(ffd_loads):
        check(f"FFD load {b + 1}", take(), load, exact=True)

    stalls = sum(1 for it in range(1, n_iter)
                 if abs(trace_obj[it] - trace_obj[it - 1])
                 < 1e-9)
    check("stall iterations", take(), stalls, exact=True)
    assert stalls == 2
    check("total patterns", take(), len(patterns), exact=True)
    check("generated share", take(), n_cols / len(patterns))

    flags = [
        1.0 if trace_val[-1] <= 1 + 1e-9 else 0.0,
        1.0 if stalls == 2 else 0.0,
        1.0 if (abs(trace_obj[-2] - lp_bound) < 1e-7
                and trace_val[-2] > 1.05) else 0.0,
        1.0 if ip_optimum == math.ceil(lp_bound - 1e-9)
        else 0.0,
        1.0 if sum(x_round) == ip_optimum + 1 else 0.0,
        1.0 if len(ffd_loads) == ip_optimum + 1 else 0.0,
        1.0 if (max(trace_tie[:-1]) >= 2
                and trace_tie[-1] == 6) else 0.0,
        1.0 if (n_cols == 10 and len(patterns) == 39
                and frac == 4) else 0.0]
    assert flags == [1.0] * 8, flags
    for i in range(8):
        check(f"flag {i + 1}", take(), flags[i], exact=True)

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked independently in pure Python "
          f"(all {len(patterns)} patterns enumerated; "
          f"pricing value, attaining pattern and tie "
          f"count verified against the complete list at "
          f"every iteration; each RMP objective recomputed "
          f"exactly by Fraction vertex enumeration; dual "
          f"prices certified pi >= 0, pi*a <= 1 on the RMP "
          f"columns and pi*d = objective, and at the end "
          f"on all {len(patterns)} patterns, certifying "
          f"the LP bound with the printed primal x; "
          f"integer optimum {ip_optimum} by exact DP over "
          f"the demand-capped state space; FFD re-run "
          f"piece by piece; integers exact, other values "
          f"rel. tol. 1e-6).")
    print(f"CG trace: RMP objectives "
          f"{[round(v, 6) for v in trace_obj]}, pricing "
          f"values {[round(v, 6) for v in trace_val]}, "
          f"tie counts {trace_tie}, {n_cols} patterns "
          f"generated of {len(patterns)} feasible.")
    print(f"LP bound {lp_bound:.10g} (= 193/18), ceiling "
          f"{math.ceil(lp_bound - 1e-9)}, integer optimum "
          f"{ip_optimum} (gap {ip_optimum - lp_bound:.10g}, "
          f"{100 * (ip_optimum - lp_bound) / lp_bound:.6g}%); "
          f"rounding the LP solution up gives "
          f"{int(sum(x_round))} rolls and FFD "
          f"{len(ffd_loads)} bins, both one worse than "
          f"optimal; width bound {total_width / length:.10g}.")
    print(f"Generated patterns {columns}; LP x "
          f"{[round(v, 6) for v in x_lp]}; integer x "
          f"{[int(v) for v in x_ip]} production "
          f"{[int(v) for v in prod_ip]} waste {waste_ip}; "
          f"FFD loads {ffd_loads}.")


if __name__ == "__main__":
    main()
