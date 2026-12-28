#!/usr/bin/env python3
"""Independent witness for reliability.m (redundancy allocation).

The instance (unit reliabilities, costs, weights, budget,
weight limit) is parsed out of reliability.m and cross-checked
against the constants below, so script and witness cannot
silently disagree about the data. Everything else is recomputed
here from the definitions in the .m header, written
independently of the .m code:

  * the exact optimum, the feasible-allocation count and the
    second-best feasible reliability come from a brute-force
    enumeration of all 4^5 = 1024 allocations with
    itertools.product (which also counts how many optimal
    allocations exist), cross-checked against a scipy
    mixed-integer program: with binary variables x(i,k) =
    "subsystem i carries at least k units", log-reliability is
    linear in x, so scipy.optimize.milp must return the same
    optimal log-reliability;
  * the three greedy marginal-gain rules and the best-
    improvement add/swap local search are rebuilt from their
    textbook definitions in the header;
  * both sensitivity frontiers are re-solved by brute force.

The instance claims are asserted, not assumed: the optimum is
unique, the weight limit binds exactly at the optimum while
the budget has slack, cost-greedy is worse than equal
allocation, weight-greedy and normalised-greedy land on the
same allocation, local search reaches the optimum from the
cost-greedy start in two moves but is trapped from the
weight-greedy start (at the second-best allocation) and from
equal allocation (zero improving moves), and relaxing the
weight limit buys far more reliability than relaxing the
budget. The .m script is run through Taraz (mr.run_source);
integers are compared exactly, other values to 1e-6 relative
(the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against reliability.m.
R_UNIT = [0.92, 0.79, 0.80, 0.93, 0.94]
COST = [19, 14, 7, 9, 5]
WEIGHT = [4, 4, 2, 13, 6]
BUDGET = 138
WLIMIT = 58
KMAX = 4
NAMES = ["equal k=2", "greedy log/cost", "greedy log/weight",
         "greedy log/normalised", "local from greedy-cost",
         "local from greedy-weight", "local from equal"]
W_LIMITS = [43, 48, 53, 58, 63, 68]
B_LIMITS = [108, 118, 128, 138, 148]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def vec(name):
        return [float(v) for v in re.search(
            rf"\b{name}\s*=\s*\[([0-9. ]+)\];", code).group(1).split()]

    def scalar(name):
        return int(re.search(rf"\b{name}\s*=\s*([0-9]+);",
                             code).group(1))

    return vec("r"), vec("c"), vec("w"), scalar("B"), scalar("W")


def sys_rel(r, k):
    return math.prod(1 - (1 - r[i]) ** k[i] for i in range(len(r)))


def alloc_sum(v, k):
    return sum(v[i] * k[i] for i in range(len(v)))


def brute_force(r, c, w, budget, wlimit):
    """Exact optimum by enumerating every allocation.
    Returns (best R, best k, feasible count, optimal count,
    second-best R). Ties keep the lexicographically first k,
    matching itertools.product order."""
    best_R, best_k, feas, nopt, second_R = 0.0, None, 0, 0, 0.0
    for k in itertools.product(range(1, KMAX + 1), repeat=len(r)):
        if alloc_sum(c, k) <= budget and alloc_sum(w, k) <= wlimit:
            feas += 1
            rel = sys_rel(r, k)
            if rel > best_R + 1e-12:
                second_R = max(second_R, best_R)
                best_R, best_k, nopt = rel, k, 1
            elif abs(rel - best_R) <= 1e-12:
                nopt += 1
            elif rel > second_R:
                second_R = rel
    return best_R, best_k, feas, nopt, second_R


def milp_optimum(r, c, w, budget, wlimit):
    """Same optimum via scipy MILP on log-reliability with
    incremental binary variables x(i,k), k = 2..4 meaning
    subsystem i carries at least k units. Returns exp of the
    optimal log-reliability."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    import numpy as np

    n = len(r)
    # Variable index for (i, k), k = 2..KMAX.
    idx = {(i, k): i * (KMAX - 1) + (k - 2)
           for i in range(n) for k in range(2, KMAX + 1)}
    m = len(idx)
    # Maximise sum of log gains; milp minimises.
    obj = np.zeros(m)
    for (i, k), j in idx.items():
        obj[j] = -(math.log(1 - (1 - r[i]) ** k)
                   - math.log(1 - (1 - r[i]) ** (k - 1)))
    base_log = sum(math.log(r[i]) for i in range(n))
    rows, lo, hi = [], [], []
    # Budget and weight: base k=1 plus one unit per x(i,k).
    for v, limit in ((c, budget), (w, wlimit)):
        row = np.zeros(m)
        for (i, k), j in idx.items():
            row[j] = v[i]
        rows.append(row)
        lo.append(-np.inf)
        hi.append(limit - sum(v))
    # Nesting: x(i,k) <= x(i,k-1) for k = 3..KMAX.
    for i in range(n):
        for k in range(3, KMAX + 1):
            row = np.zeros(m)
            row[idx[(i, k)]] = 1
            row[idx[(i, k - 1)]] = -1
            rows.append(row)
            lo.append(-np.inf)
            hi.append(0)
    res = milp(obj, integrality=np.ones(m),
               bounds=Bounds(np.zeros(m), np.ones(m)),
               constraints=LinearConstraint(np.array(rows), lo, hi))
    assert res.success, res.message
    return math.exp(base_log - res.fun)


def greedy(r, c, w, budget, wlimit, mode):
    """Marginal log-reliability greedy per the header:
    mode 1 per cost, 2 per weight, 3 per normalised use."""
    k = [1] * len(r)
    steps = 0
    while True:
        cost, wt = alloc_sum(c, k), alloc_sum(w, k)
        cand = None
        for i in range(len(r)):
            if k[i] < KMAX and cost + c[i] <= budget \
                    and wt + w[i] <= wlimit:
                gain = (math.log(1 - (1 - r[i]) ** (k[i] + 1))
                        - math.log(1 - (1 - r[i]) ** k[i]))
                denom = (c[i], w[i],
                         c[i] / budget + w[i] / wlimit)[mode - 1]
                score = gain / denom
                if cand is None or score > cand[0]:
                    cand = (score, i)
        if cand is None:
            return tuple(k), steps
        k[cand[1]] += 1
        steps += 1


def local_search(r, c, w, budget, wlimit, k0):
    """Best-improvement add/swap search per the header:
    additions scanned before swaps, ids increasing, strict
    improvement only."""
    k = list(k0)
    moves = 0
    while True:
        cur_R = sys_rel(r, k)
        cost, wt = alloc_sum(c, k), alloc_sum(w, k)
        best_R, best_k = cur_R, None
        for j in range(len(r)):
            if k[j] < KMAX and cost + c[j] <= budget \
                    and wt + w[j] <= wlimit:
                k2 = list(k)
                k2[j] += 1
                rel = sys_rel(r, k2)
                if rel > best_R + 1e-15:
                    best_R, best_k = rel, k2
        for i in range(len(r)):
            if k[i] > 1:
                for j in range(len(r)):
                    if j != i and k[j] < KMAX:
                        k2 = list(k)
                        k2[i] -= 1
                        k2[j] += 1
                        if alloc_sum(c, k2) <= budget \
                                and alloc_sum(w, k2) <= wlimit:
                            rel = sys_rel(r, k2)
                            if rel > best_R + 1e-15:
                                best_R, best_k = rel, k2
        if best_k is None:
            return tuple(k), moves
        k, moves = best_k, moves + 1


def main():
    with open(os.path.join(HERE, "reliability.m")) as fh:
        source = fh.read()
    r, c, w, budget, wlimit = parse_m_data(source)
    assert r == R_UNIT and c == [float(v) for v in COST] \
        and w == [float(v) for v in WEIGHT] \
        and budget == BUDGET and wlimit == WLIMIT, (r, c, w, budget, wlimit)
    c = [int(v) for v in c]
    w = [int(v) for v in w]
    n = len(r)

    # Exact optimum three ways: brute force, scipy MILP, and
    # the all-cap reliability as an infeasible upper bound.
    opt_R, opt_k, feas, nopt, second_R = brute_force(
        r, c, w, budget, wlimit)
    milp_R = milp_optimum(r, c, w, budget, wlimit)
    assert math.isclose(opt_R, milp_R, rel_tol=1e-9), (opt_R, milp_R)
    assert nopt == 1, nopt
    opt_cost, opt_wt = alloc_sum(c, opt_k), alloc_sum(w, opt_k)
    assert opt_wt == wlimit and opt_cost < budget, (opt_cost, opt_wt)

    base_k, cap_k = (1,) * n, (KMAX,) * n
    allocs = [(2,) * n]
    steps = [0]
    for mode in (1, 2, 3):
        gk, gsteps = greedy(r, c, w, budget, wlimit, mode)
        allocs.append(gk)
        steps.append(gsteps)
    for start in (1, 2, 0):  # methods 2, 3, 1 (0-based starts)
        lk, lmoves = local_search(r, c, w, budget, wlimit,
                                  allocs[start])
        allocs.append(lk)
        steps.append(lmoves)
    method_R = [sys_rel(r, k) for k in allocs]

    # The instance claims: separation of the methods.
    assert method_R[1] < method_R[0] < opt_R, method_R  # cost-greedy < equal
    assert allocs[2] == allocs[3] and method_R[2] < opt_R
    assert allocs[4] == opt_k and steps[4] == 2, (allocs[4], steps[4])
    assert math.isclose(method_R[5], second_R, rel_tol=1e-12)
    assert allocs[6] == allocs[0] and steps[6] == 0
    assert all(alloc_sum(c, k) <= budget
               and alloc_sum(w, k) <= wlimit for k in allocs)

    stage_R = [1 - (1 - r[i]) ** opt_k[i] for i in range(n)]
    weak_id = min(range(n), key=lambda i: (stage_R[i], i))

    w_rows = [brute_force(r, c, w, budget, wl) for wl in W_LIMITS]
    b_rows = [brute_force(r, c, w, bl, wlimit) for bl in B_LIMITS]
    # Weight relaxation buys far more than budget relaxation.
    assert w_rows[4][0] > b_rows[4][0] > opt_R, (w_rows[4], b_rows[4])
    assert math.isclose(w_rows[3][0], opt_R, rel_tol=1e-12)
    assert math.isclose(b_rows[3][0], opt_R, rel_tol=1e-12)

    def unrel_gap(rel):
        return 100 * ((1 - rel) / (1 - opt_R) - 1)

    expected = [("number of subsystems n", n, True),
                ("unit cap kmax", KMAX, True),
                ("budget B", budget, True),
                ("weight limit W", wlimit, True)]
    expected += [(f"r({i + 1})", r[i], False) for i in range(n)]
    expected += [(f"c({i + 1})", c[i], True) for i in range(n)]
    expected += [(f"w({i + 1})", w[i], True) for i in range(n)]
    expected += [
        ("baseline reliability", sys_rel(r, base_k), False),
        ("baseline cost", alloc_sum(c, base_k), True),
        ("baseline weight", alloc_sum(w, base_k), True),
        ("all-cap reliability", sys_rel(r, cap_k), False),
        ("all-cap cost", alloc_sum(c, cap_k), True),
        ("all-cap weight", alloc_sum(w, cap_k), True),
        ("total allocations 4^5", KMAX ** n, True),
        ("feasible allocations", feas, True),
        ("optimal reliability (brute force + MILP)", opt_R, False),
    ]
    expected += [(f"optimal k({i + 1})", opt_k[i], True)
                 for i in range(n)]
    expected += [
        ("optimal cost", opt_cost, True),
        ("optimal weight", opt_wt, True),
        ("budget slack", budget - opt_cost, True),
        ("weight slack", wlimit - opt_wt, True),
        ("optimal unreliability", 1 - opt_R, False),
    ]
    expected += [(f"subsystem {i + 1} reliability at optimum",
                  stage_R[i], False) for i in range(n)]
    expected += [
        ("weakest subsystem id", weak_id + 1, True),
        ("weakest subsystem reliability", stage_R[weak_id], False),
        ("second-best feasible reliability", second_R, False),
        ("second-best unreliability gap (%)",
         unrel_gap(second_R), False),
    ]
    for idx, (name, k, rel, st) in enumerate(
            zip(NAMES, allocs, method_R, steps), start=1):
        expected.append((f"{name} method id", idx, True))
        expected += [(f"{name} k({i + 1})", k[i], True)
                     for i in range(n)]
        expected += [
            (f"{name} reliability", rel, False),
            (f"{name} cost", alloc_sum(c, k), True),
            (f"{name} weight", alloc_sum(w, k), True),
            (f"{name} unreliability gap (%)", unrel_gap(rel), False),
            (f"{name} steps/moves", st, True),
        ]
    best_id = max(range(7), key=lambda i: (method_R[i], -i))
    worst_id = min(range(7), key=lambda i: (method_R[i], i))
    expected += [
        ("best method id", best_id + 1, True),
        ("best method reliability", method_R[best_id], False),
        ("worst method id", worst_id + 1, True),
        ("worst method reliability", method_R[worst_id], False),
    ]
    for wl, (sR, sk, sfeas, _, _) in zip(W_LIMITS, w_rows):
        expected += [(f"W={wl} limit", wl, True),
                     (f"W={wl} optimal reliability", sR, False)]
        expected += [(f"W={wl} optimal k({i + 1})", sk[i], True)
                     for i in range(n)]
        expected += [(f"W={wl} optimal cost", alloc_sum(c, sk), True),
                     (f"W={wl} optimal weight", alloc_sum(w, sk), True),
                     (f"W={wl} feasible count", sfeas, True)]
    for bl, (sR, sk, sfeas, _, _) in zip(B_LIMITS, b_rows):
        expected += [(f"B={bl} limit", bl, True),
                     (f"B={bl} optimal reliability", sR, False)]
        expected += [(f"B={bl} optimal k({i + 1})", sk[i], True)
                     for i in range(n)]
        expected += [(f"B={bl} optimal cost", alloc_sum(c, sk), True),
                     (f"B={bl} optimal weight", alloc_sum(w, sk), True),
                     (f"B={bl} feasible count", sfeas, True)]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed), len(expected))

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
          f"(optimum by brute force over all 4^5 = {KMAX ** n} "
          f"allocations, {feas} feasible, {nopt} optimal, "
          f"cross-checked by scipy MILP on log-reliability; "
          f"greedy rules and local search rebuilt from "
          f"definitions; integers exact, other values "
          f"rel. tol. 1e-6).")
    gaps = ", ".join(
        f"{NAMES[i]} R={method_R[i]:.10g} k={list(allocs[i])} "
        f"(unreliability +{unrel_gap(method_R[i]):.4g}%)"
        for i in range(7))
    print(f"Optimum R={opt_R:.10g} k={list(opt_k)} cost "
          f"{opt_cost}/{budget} weight {opt_wt}/{wlimit}; "
          f"methods: {gaps}.")
    print("Weight frontier: " + ", ".join(
        f"W={wl} R={row[0]:.10g} k={list(row[1])}"
        for wl, row in zip(W_LIMITS, w_rows)) + ".")
    print("Budget frontier: " + ", ".join(
        f"B={bl} R={row[0]:.10g} k={list(row[1])}"
        for bl, row in zip(B_LIMITS, b_rows)) + ".")


if __name__ == "__main__":
    main()
