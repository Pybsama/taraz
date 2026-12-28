#!/usr/bin/env python3
"""Independent checker for lotsize.m (dynamic lot-sizing).

The instance (demand row d, setup K, holding h) is parsed out
of lotsize.m and cross-checked against the constants below, so
script and checker cannot silently disagree about the data.
Everything else is recomputed here from the textbook
definitions in the .m header, written independently of the .m
code: the heuristics are rebuilt as coverage-length searches
over explicit cost tables, and the Wagner-Whitin optimum is
obtained three ways that must agree --

  1. a forward dynamic program over last-order periods,
  2. brute force over all 2^11 = 2048 subsets of periods
     2..12 taken as extra order periods (period 1 always
     orders; each order covers demand until the next order),
     which also counts how many distinct optimal schedules
     exist, and
  3. the same brute force under the two sensitivity cases
     (setup doubled, holding doubled).

The instance claims are asserted, not assumed: all six
heuristics cost strictly more than the optimum, no two of the
six agree, and both sensitivity optima use a different order
schedule from the base optimum. The .m script is run through
Taraz (mr.run_source); integers are compared exactly, other
values to 1e-6 relative (the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against lotsize.m.
DEMAND = [140, 190, 85, 75, 100, 175, 60, 125, 60, 75, 190, 60]
K0, H0 = 300, 1.5
NAMES = ["LFL", "EOQ", "POQ", "Silver-Meal", "LUC", "PPB",
         "Wagner-Whitin"]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    d = [int(v) for v in re.search(r"\bd\s*=\s*\[([0-9 ]+)\];",
                                   code).group(1).split()]
    k = float(re.search(r"\bK\s*=\s*([0-9.]+);", code).group(1))
    h = float(re.search(r"\bh\s*=\s*([0-9.]+);", code).group(1))
    return d, k, h


def cover_cost(d, t, length, k, h):
    """Cost of one order in period t (0-based) covering the
    next `length` periods: setup plus holding of each later
    period's demand for the periods it waits."""
    return k + h * sum(i * d[t + i] for i in range(length))


def extend_plan(d, k, h, criterion):
    """Greedy coverage extension: from each order period take
    the length minimising the criterion table entry reached by
    extending while the criterion strictly falls (Silver-Meal:
    cost per period; LUC: cost per unit)."""
    plan = [0] * len(d)
    t = 0
    while t < len(d):
        table = [criterion(d, t, length, k, h)
                 for length in range(1, len(d) - t + 1)]
        length = 1
        while (length < len(table)
               and table[length] < table[length - 1]):
            length += 1
        plan[t] = sum(d[t:t + length])
        t += length
    return plan


def ppb_plan(d, k, h):
    """Part-period balancing: coverage whose holding cost is
    closest to the setup cost, shorter on ties, searching up
    to and including the first length whose holding cost
    exceeds the setup cost."""
    plan = [0] * len(d)
    t = 0
    while t < len(d):
        best_len, best_diff = 1, k
        for length in range(2, len(d) - t + 1):
            hold = cover_cost(d, t, length, 0, h)
            if abs(hold - k) < best_diff:
                best_len, best_diff = length, abs(hold - k)
            if hold > k:
                break
        plan[t] = sum(d[t:t + best_len])
        t += best_len
    return plan


def ww_dp(d, k, h):
    """Wagner-Whitin by forward DP; returns (plan, F, choice)
    with F[t] the minimum cost of the first t periods and
    choice[t] the 1-based last order period attaining it
    (smallest such period on ties)."""
    n = len(d)
    F = [0.0] * (n + 1)
    choice = [0] * (n + 1)
    for t in range(1, n + 1):
        cands = [(F[j - 1] + cover_cost(d, j - 1, t - j + 1, k, h), j)
                 for j in range(1, t + 1)]
        F[t], choice[t] = min(cands)
    plan = [0] * n
    t = n
    while t > 0:
        j = choice[t]
        plan[j - 1] = sum(d[j - 1:t])
        t = j - 1
    return plan, F, choice


def brute_force(d, k, h):
    """Exact optimum by enumerating all 2^(n-1) order-period
    subsets (period 1 always orders). Returns (best cost,
    number of optimal subsets, one optimal plan)."""
    n = len(d)
    best, count, best_plan = math.inf, 0, None
    for r in range(n):
        for extra in itertools.combinations(range(1, n), r):
            starts = (0,) + extra
            plan = [0] * n
            total = 0.0
            for idx, s in enumerate(starts):
                end = starts[idx + 1] if idx + 1 < len(starts) else n
                plan[s] = sum(d[s:end])
                total += cover_cost(d, s, end - s, k, h)
            if total < best - 1e-9:
                best, count, best_plan = total, 1, plan
            elif abs(total - best) <= 1e-9:
                count += 1
    return best, count, best_plan


def plans(d, k, h):
    """The seven order plans in id order, from definitions."""
    n = len(d)
    dbar = sum(d) / n
    q_eoq = math.sqrt(2 * dbar * k / h)
    q_round = round(q_eoq)
    poq_p = round(q_eoq / dbar)

    eoq = [0] * n
    inv = 0
    for t in range(n):
        if inv < d[t]:
            eoq[t] = math.ceil((d[t] - inv) / q_round) * q_round
            inv += eoq[t]
        inv -= d[t]

    poq = [0] * n
    inv = 0
    for t in range(n):
        if inv < d[t]:
            poq[t] = sum(d[t:min(n, t + poq_p)]) - inv
            inv += poq[t]
        inv -= d[t]

    silver_meal = extend_plan(
        d, k, h,
        lambda d, t, length, k, h:
            cover_cost(d, t, length, k, h) / length)
    luc = extend_plan(
        d, k, h,
        lambda d, t, length, k, h:
            cover_cost(d, t, length, k, h) / sum(d[t:t + length]))
    ww, _, _ = ww_dp(d, k, h)
    return [list(d), eoq, poq, silver_meal, luc,
            ppb_plan(d, k, h), ww]


def simulate(d, plan, k, h):
    inv, setups, hold_units, end_inv = 0, 0, 0, []
    for t in range(len(d)):
        setups += plan[t] > 0
        inv += plan[t] - d[t]
        assert inv >= 0, "shortage in a recomputed plan"
        end_inv.append(inv)
        hold_units += inv
    return {
        "setups": setups, "end_inv": end_inv,
        "hold_units": hold_units,
        "setup_cost": setups * k, "holding_cost": h * hold_units,
        "cost": setups * k + h * hold_units,
    }


def main():
    with open(os.path.join(HERE, "lotsize.m")) as fh:
        source = fh.read()
    d, k0, h0 = parse_m_data(source)
    assert (d, k0, h0) == (DEMAND, K0, H0), (d, k0, h0)
    n = len(d)
    dbar = sum(d) / n
    q_eoq = math.sqrt(2 * dbar * k0 / h0)

    base = plans(d, k0, h0)
    sims = [simulate(d, p, k0, h0) for p in base]
    costs = [s["cost"] for s in sims]
    optimum = costs[6]
    _, F, choice = ww_dp(d, k0, h0)

    # The instance claims: separation of all six heuristics.
    assert all(c > optimum for c in costs[:6]), costs
    assert len(set(costs[:6])) == 6, costs

    # Brute-force witness, base and both sensitivity cases.
    bf_cost, bf_count, bf_plan = brute_force(d, k0, h0)
    assert bf_cost == optimum, (bf_cost, optimum)
    assert bf_plan == base[6], (bf_plan, base[6])

    expected = [
        ("horizon T", n, True),
        ("total demand", sum(d), True),
        ("average demand", dbar, False),
        ("minimum demand", min(d), True),
        ("maximum demand", max(d), True),
        ("setup cost K", k0, True),
        ("holding cost h", h0, False),
        ("economic part-period K/h", k0 / h0, False),
        ("EOQ lot size", q_eoq, False),
        ("EOQ lot size rounded Q", round(q_eoq), True),
        ("POQ interval P", round(q_eoq / dbar), True),
    ]
    cum = 0
    for t in range(n):
        expected.append((f"demand d({t + 1})", d[t], True))
    for t in range(n):
        cum += d[t]
        expected.append((f"cumulative demand to {t + 1}", cum, True))
    for t in range(n):
        expected.append((f"Wagner-Whitin F({t + 1})", F[t + 1],
                         False))
    for t in range(n):
        expected.append((f"argmin last order for F({t + 1})",
                         choice[t + 1], True))
    for idx, (name, plan, sim) in enumerate(
            zip(NAMES, base, sims), start=1):
        expected.append((f"{name} policy id", idx, True))
        expected.append((f"{name} number of orders",
                         sim["setups"], True))
        for t in range(n):
            expected.append((f"{name} order period {t + 1}",
                             plan[t], True))
        for t in range(n):
            expected.append((f"{name} ending inv period {t + 1}",
                             sim["end_inv"][t], True))
        expected += [
            (f"{name} total ordered", sum(plan), True),
            (f"{name} ending inventory", sim["end_inv"][-1], True),
            (f"{name} average ending inventory",
             sim["hold_units"] / n, False),
            (f"{name} maximum ending inventory",
             max(sim["end_inv"]), True),
            (f"{name} holding unit-periods",
             sim["hold_units"], True),
            (f"{name} setup cost", sim["setup_cost"], False),
            (f"{name} holding cost", sim["holding_cost"], False),
            (f"{name} total cost", sim["cost"], False),
        ]
    for idx, name in enumerate(NAMES):
        expected.append((f"{name} gap over optimum",
                         costs[idx] - optimum, False))
    for idx, name in enumerate(NAMES):
        expected.append((f"{name} gap over optimum (%)",
                         100 * (costs[idx] / optimum - 1), False))

    heur = costs[:6]
    best_id = heur.index(min(heur)) + 1
    worst_id = heur.index(max(heur)) + 1
    mean_heur = sum(heur) / 6
    expected += [
        ("best heuristic id", best_id, True),
        ("best heuristic total cost", costs[best_id - 1], False),
        ("best heuristic gap (%)",
         100 * (costs[best_id - 1] / optimum - 1), False),
        ("worst heuristic id", worst_id, True),
        ("worst heuristic total cost", costs[worst_id - 1], False),
        ("worst heuristic gap (%)",
         100 * (costs[worst_id - 1] / optimum - 1), False),
        ("mean heuristic total cost", mean_heur, False),
        ("mean heuristic gap (%)",
         100 * (mean_heur / optimum - 1), False),
    ]

    sens_summary = []
    for label, ks, hs in (("setup doubled", 2 * k0, h0),
                          ("holding doubled", k0, 2 * h0)):
        s_plans = plans(d, ks, hs)
        s_sims = [simulate(d, p, ks, hs) for p in s_plans]
        s_costs = [s["cost"] for s in s_sims]
        s_bf, s_count, s_bf_plan = brute_force(d, ks, hs)
        assert s_bf == s_costs[6], (label, s_bf, s_costs[6])
        assert s_bf_plan == s_plans[6], label
        assert s_plans[6] != base[6], \
            f"{label}: optimum schedule did not move"
        sens_summary.append((label, s_costs[6], s_count,
                             s_sims[6]["setups"]))
        expected += [
            (f"{label}: setup cost", ks, False),
            (f"{label}: holding cost", hs, False),
        ]
        for idx, name in enumerate(NAMES):
            expected.append((f"{label}: {name} total cost",
                             s_costs[idx], False))
        for idx, name in enumerate(NAMES):
            expected.append(
                (f"{label}: {name} gap (%)",
                 100 * (s_costs[idx] / s_costs[6] - 1), False))
        expected.append((f"{label}: Wagner-Whitin orders",
                         s_sims[6]["setups"], True))
        for t in range(n):
            expected.append(
                (f"{label}: Wagner-Whitin order period {t + 1}",
                 s_plans[6][t], True))
        expected += [
            (f"{label}: Wagner-Whitin holding unit-periods",
             s_sims[6]["hold_units"], True),
            (f"{label}: optimum change vs base (%)",
             100 * (s_costs[6] / optimum - 1), False),
        ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))

    # Printed blocks checked for internal coherence: each
    # policy's ending inventory is its cumulative orders minus
    # cumulative demand, and its cost splits as printed.
    block0 = 11 + 4 * n
    block_len = 2 + 2 * n + 8
    for idx in range(7):
        at = block0 + idx * block_len
        orders = printed[at + 2:at + 2 + n]
        end_inv = printed[at + 2 + n:at + 2 + 2 * n]
        run = 0
        for t in range(n):
            run += orders[t] - d[t]
            assert run == end_inv[t] >= 0, (NAMES[idx], t)
        assert math.isclose(printed[at + 2 + 2 * n + 5]
                            + printed[at + 2 + 2 * n + 6],
                            printed[at + 2 + 2 * n + 7],
                            rel_tol=1e-9), NAMES[idx]

    print(f"{'#':>3}  {'quantity':<52} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<52} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS: {len(expected)}/{len(expected)} printed "
          f"values match the independent recomputation "
          f"(heuristics rebuilt from textbook definitions, "
          f"Wagner-Whitin DP confirmed by brute force over all "
          f"2^11 = 2048 order-period subsets, printed blocks "
          f"checked for internal coherence; integers exact, "
          f"other values rel. tol. 1e-6).")
    gaps = ", ".join(
        f"{NAMES[i]} {costs[i]:.10g} "
        f"(+{100 * (costs[i] / optimum - 1):.4g}%)"
        for i in range(6))
    print(f"Wagner-Whitin optimum {optimum:.10g} "
          f"({sims[6]['setups']} orders, brute-force optimum "
          f"{bf_cost:.10g}, {bf_count} optimal schedule(s) among "
          f"2048 subsets); heuristics: {gaps}.")
    for label, s_opt, s_count, s_setups in sens_summary:
        print(f"Sensitivity {label}: optimum {s_opt:.10g} "
              f"({s_setups} orders, {s_count} optimal "
              f"schedule(s) by brute force).")


if __name__ == "__main__":
    main()
