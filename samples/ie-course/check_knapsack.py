#!/usr/bin/env python3
"""Independent checker for knapsack.m (0/1 capital budgeting).

The instance (costs, NPVs, budget) is parsed out of
knapsack.m and cross-checked against the constants below,
so script and checker cannot silently disagree about the
data. Everything else is recomputed here from the
definitions in the .m header, written independently of
the .m code:

  * the exact optimum at every capacity is obtained by
    brute force over all 2^12 = 4096 subsets (which also
    counts how many optimal subsets exist at the base
    budget), and cross-checked against a top-down
    memoised recursion that also yields the printed
    optimal selection under the header's tie rule
    (prefer not taking) and the sweep's used-budget and
    project-count columns;
  * the LP bound is rebuilt as the fractional knapsack
    in decreasing ratio order, identifying the break item;
  * the three greedy rules and the best-improvement
    add / 1-swap local search are rebuilt from their
    textbook definitions.

The instance claims are asserted, not assumed: the three
greedy NPVs are pairwise distinct and all strictly below
the optimum, ratio greedy is the best of them, one swap
closes its whole gap, and the LP bound sits strictly
above the optimum. The .m script is run through Taraz
(mr.run_source); integers are compared exactly, other
values to 1e-6 relative (the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against knapsack.m.
W = [12, 7, 11, 8, 15, 6, 9, 14, 5, 10, 13, 4]
V = [30, 18, 27, 19, 36, 14, 22, 31, 11, 24, 29, 9]
C = 40
NAMES = ["lightest first", "largest NPV first",
         "best ratio first", "ratio + 1-swap local search"]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    w = [int(v) for v in re.search(r"\bw\s*=\s*\[([0-9 ]+)\];",
                                   code).group(1).split()]
    v = [int(v) for v in re.search(r"\bv\s*=\s*\[([0-9 ]+)\];",
                                   code).group(1).split()]
    c = int(re.search(r"\bC\s*=\s*([0-9]+);", code).group(1))
    return w, v, c


def brute_force(cap):
    """Exact optimum by enumerating every subset.
    Returns (best NPV, number of optimal subsets)."""
    best, count = -1, 0
    for r in range(len(W) + 1):
        for s in itertools.combinations(range(len(W)), r):
            if sum(W[i] for i in s) <= cap:
                val = sum(V[i] for i in s)
                if val > best:
                    best, count = val, 1
                elif val == best:
                    count += 1
    return best, count


def dp_selection(cap):
    """Top-down memoised recursion under the header's tie
    rule (take only on strict gain). Returns (best NPV,
    selection flags, used budget)."""
    @lru_cache(maxsize=None)
    def best(i, c):
        if i == 0:
            return 0
        skip = best(i - 1, c)
        if W[i - 1] <= c:
            return max(skip, V[i - 1] + best(i - 1, c - W[i - 1]))
        return skip

    sel = [0] * len(W)
    c = cap
    for i in range(len(W), 0, -1):
        if best(i, c) > best(i - 1, c):
            sel[i - 1] = 1
            c -= W[i - 1]
    return best(len(W), cap), sel, sum(
        W[i] for i in range(len(W)) if sel[i])


def fractional(cap):
    """LP relaxation: decreasing ratio, ties to smallest
    id; returns (bound, break item id 1-based, fraction,
    budget used)."""
    order = sorted(range(len(W)),
                   key=lambda i: (-V[i] / W[i], i))
    bound, used, break_id, break_frac = 0.0, 0, 0, 0.0
    for i in order:
        if used + W[i] <= cap:
            used += W[i]
            bound += V[i]
        elif used < cap:
            break_id, break_frac = i + 1, (cap - used) / W[i]
            bound += break_frac * V[i]
            used = cap
    return bound, break_id, break_frac, used


def greedy(cap, key):
    order = sorted(range(len(W)), key=lambda i: (-key(i), i))
    sel, used = [0] * len(W), 0
    for i in order:
        if used + W[i] <= cap:
            sel[i] = 1
            used += W[i]
    return sel


def local_search(cap, sel):
    """Best-improvement add / 1-swap search per the header:
    additions scanned before swaps, first best move wins."""
    sel = list(sel)
    moves = 0
    while True:
        used = sum(W[i] for i in range(len(W)) if sel[i])
        candidates = []
        for j in range(len(W)):
            if not sel[j] and used + W[j] <= cap:
                candidates.append((V[j], 0, j + 1))
        for i in range(len(W)):
            if sel[i]:
                for j in range(len(W)):
                    if not sel[j] and used - W[i] + W[j] <= cap:
                        candidates.append((V[j] - V[i], i + 1, j + 1))
        gain, out_id, in_id = max(
            candidates, key=lambda t: t[0], default=(0, 0, 0))
        # max() keeps the first maximal candidate, matching
        # the header's scan order (additions, then swaps by
        # outgoing then incoming id).
        if gain <= 0:
            return sel, moves
        if out_id:
            sel[out_id - 1] = 0
        sel[in_id - 1] = 1
        moves += 1


def sel_value(sel):
    return sum(V[i] for i in range(len(W)) if sel[i])


def sel_weight(sel):
    return sum(W[i] for i in range(len(W)) if sel[i])


def main():
    with open(os.path.join(HERE, "knapsack.m")) as fh:
        source = fh.read()
    w, v, c = parse_m_data(source)
    assert (w, v, c) == (W, V, C), (w, v, c)
    n = len(W)

    # Exact optimum two ways at the base budget.
    bf_opt, bf_count = brute_force(C)
    opt, opt_sel, opt_weight = dp_selection(C)
    assert opt == bf_opt, (opt, bf_opt)
    assert sel_value(opt_sel) == opt and opt_weight <= C
    lp_bound, break_id, break_frac, lp_used = fractional(C)
    assert lp_bound > opt, (lp_bound, opt)

    keys = [lambda i: -W[i], lambda i: V[i],
            lambda i: V[i] / W[i]]
    sels = [greedy(C, k) for k in keys]
    improved, moves = local_search(C, sels[2])
    sels.append(improved)
    values = [sel_value(s) for s in sels]

    # The instance claims: greedy separation, one swap
    # closing the ratio gap exactly.
    assert len(set(values[:3])) == 3, values
    assert all(val < opt for val in values[:3]), values
    assert values[2] == max(values[:3]), values
    assert values[3] == opt and moves == 1, (values, moves)

    caps = list(range(20, 71, 5))
    sweep = []
    prev_opt = None
    for cap in caps:
        cap_bf, _ = brute_force(cap)
        cap_opt, cap_sel, cap_weight = dp_selection(cap)
        assert cap_opt == cap_bf, (cap, cap_opt, cap_bf)
        gval = sel_value(greedy(cap, keys[2]))
        marginal = 0 if prev_opt is None else cap_opt - prev_opt
        sweep.append((cap, cap_opt, cap_weight, sum(cap_sel),
                      gval, 100 * (1 - gval / cap_opt), marginal))
        prev_opt = cap_opt
    shadow_plus = brute_force(C + 1)[0] - opt
    shadow_minus = opt - brute_force(C - 1)[0]

    expected = [("number of projects n", n, True),
                ("budget C", C, True)]
    expected += [(f"cost w({i + 1})", W[i], True)
                 for i in range(n)]
    expected += [(f"NPV v({i + 1})", V[i], True)
                 for i in range(n)]
    expected += [(f"ratio v({i + 1})/w({i + 1})",
                  V[i] / W[i], False) for i in range(n)]
    expected += [
        ("total cost", sum(W), True),
        ("total NPV", sum(V), True),
        ("DP table size (n+1)*(C+1)", (n + 1) * (C + 1), True),
        ("DP transition count n*(C+1)", n * (C + 1), True),
        ("2^n subsets", 2 ** n, True),
        ("optimal NPV (brute force)", bf_opt, True),
        ("optimal used budget", opt_weight, True),
        ("optimal slack", C - opt_weight, True),
    ]
    expected += [(f"optimal flag project {i + 1}",
                  opt_sel[i], True) for i in range(n)]
    expected += [
        ("projects chosen at optimum", sum(opt_sel), True),
        ("LP (fractional) bound", lp_bound, False),
        ("LP gap above optimum (%)",
         100 * (lp_bound / opt - 1), False),
        ("break item id", break_id, True),
        ("break item fraction taken", break_frac, False),
        ("LP budget used", lp_used, True),
    ]
    for idx, (name, sel, val) in enumerate(
            zip(NAMES, sels, values), start=1):
        expected.append((f"{name} method id", idx, True))
        expected += [(f"{name} flag project {i + 1}",
                      sel[i], True) for i in range(n)]
        expected += [
            (f"{name} NPV", val, True),
            (f"{name} used budget", sel_weight(sel), True),
            (f"{name} slack", C - sel_weight(sel), True),
            (f"{name} gap below optimum", opt - val, True),
            (f"{name} gap below optimum (%)",
             100 * (1 - val / opt), False),
            (f"{name} local-search moves",
             moves if idx == 4 else 0, True),
        ]
    best_id = max(range(3), key=lambda k: (values[k], -k))
    worst_id = min(range(3), key=lambda k: (values[k], k))
    mean_val = sum(values[:3]) / 3
    expected += [
        ("best greedy id", best_id + 1, True),
        ("best greedy NPV", values[best_id], True),
        ("best greedy gap (%)",
         100 * (1 - values[best_id] / opt), False),
        ("worst greedy id", worst_id + 1, True),
        ("worst greedy NPV", values[worst_id], True),
        ("worst greedy gap (%)",
         100 * (1 - values[worst_id] / opt), False),
        ("mean greedy NPV", mean_val, False),
        ("mean greedy gap (%)",
         100 * (1 - mean_val / opt), False),
    ]
    for cap, cap_opt, cap_weight, count, gval, gap, marg in sweep:
        expected += [
            (f"sweep capacity {cap}", cap, True),
            (f"sweep optimum at {cap} (brute force)",
             cap_opt, True),
            (f"sweep used budget at {cap}", cap_weight, True),
            (f"sweep projects chosen at {cap}", count, True),
            (f"sweep ratio-greedy NPV at {cap}", gval, True),
            (f"sweep ratio-greedy gap at {cap} (%)", gap, False),
            (f"sweep marginal NPV at {cap}", marg, True),
        ]
    expected += [
        ("shadow price opt(C+1)-opt(C)", shadow_plus, True),
        ("shadow price opt(C)-opt(C-1)", shadow_minus, True),
    ]

    printed = [float(x) for x in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))

    # Printed selections checked for internal coherence:
    # 0/1 flags, feasible, NPV as printed beside them.
    flag_blocks = [(printed[46:58], opt)]
    for idx in range(4):
        at = 64 + idx * 19
        flag_blocks.append((printed[at + 1:at + 13],
                            values[idx]))
    for flags, val in flag_blocks:
        assert set(flags) <= {0.0, 1.0}, flags
        assert sum(W[i] for i in range(n) if flags[i]) <= C
        assert sum(V[i] for i in range(n) if flags[i]) == val

    print(f"{'#':>3}  {'quantity':<46} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<46} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(optimum by brute force over all 2^12 = 4096 "
          f"subsets at every swept capacity, selection from "
          f"a memoised recursion under the tie rule, LP "
          f"bound and greedy/local-search rules rebuilt "
          f"from definitions; integers exact, other values "
          f"rel. tol. 1e-6).")
    gaps = ", ".join(
        f"{NAMES[i]} {values[i]} "
        f"(-{100 * (1 - values[i] / opt):.4g}%)"
        for i in range(4))
    print(f"Optimum {opt} (projects "
          f"{[i + 1 for i in range(n) if opt_sel[i]]}, "
          f"{bf_count} optimal subset(s) among 4096); "
          f"LP bound {lp_bound:.10g} "
          f"(+{100 * (lp_bound / opt - 1):.4g}% above "
          f"optimum, break item {break_id} fraction "
          f"{break_frac:.10g}); methods: {gaps}.")
    print("Capacity sweep optima: " + ", ".join(
        f"{row[0]}->{row[1]}" for row in sweep) +
        f"; shadow prices +{shadow_plus}/-{shadow_minus} "
        f"per unit budget at C={C}.")


if __name__ == "__main__":
    main()
