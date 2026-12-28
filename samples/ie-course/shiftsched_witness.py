#!/usr/bin/env python3
"""Independent witness for shiftsched.m (workforce
shift scheduling as minimum-cost set covering).

The instance (hourly demand over 24 hours, fixed cost,
day/evening/night wage rates, split-shift discount,
surge factor) is parsed out of shiftsched.m and
cross-checked against the constants below, so script
and witness cannot silently disagree about the data.
The candidate pattern menu is then rebuilt here from
the documented rule -- continuous shifts of 4, 6, 8,
10 hours and split shifts 4 + 2 off + 4, starting at
even hours, ending by 24:00, wage by start hour --
independently of the .m code, and every printed
number is recomputed from that raw data:

  * the exact integer optimum and the surge optimum
    by SciPy's HiGHS MILP solver (scipy.optimize.milp),
    a different solver from Taraz's intlinprog;
  * the LP relaxation bound (base and surge) by
    HiGHS through scipy.optimize.linprog;
  * the greedy roster by an independent implementation
    of the documented rule (smallest cost per newly
    covered demand-hour, ties by lowest pattern index).

Certificates are also checked on the numbers
shiftsched.m actually printed, not only on the
recomputation. The printed optimal rosters xOpt and
xSurge are NOT required to equal the HiGHS rosters
entry by entry -- a set-covering optimum need not be
unique -- instead each printed entry must be a
nonnegative integer, the printed coverage and slack
must equal A @ xOpt and A @ xOpt - demand for the
independently rebuilt A, every hour must be covered,
and the printed cost must equal both cost . xOpt and
the HiGHS optimum, which together certify optimality
of the printed roster itself. Likewise the printed
xLP must be nonnegative, cover every hour, and cost
exactly the HiGHS LP bound. The greedy roster is
deterministic, so it is compared entry by entry with
the independent greedy. Integers and raw data are
compared exactly, other values to 1e-6 relative (the
script prints %.10g). The .m script is run through
Taraz (mr.run_source).
"""
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            linprog, milp)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against shiftsched.m.
H = 24
FIXED, DAY, EVE, NIGHT = 10.0, 17.0, 18.0, 26.0
SPLIT_DISC, SURGE = 0.85, 1.3
DEMAND = np.array([1, 1, 1, 1, 1, 2, 3, 5, 6, 7, 7, 7,
                   6, 6, 6, 7, 6, 5, 5, 4, 3, 2, 2, 1],
                  dtype=float)


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    code = code.replace("...", " ")
    body = re.search(r"\bdemand\s*=\s*\[(.*?)\];",
                     code, re.S).group(1)
    demand = np.array([float(v) for v in
                       body.replace(";", " ").split()])

    def scalar(name):
        return float(re.search(
            rf"\b{name}\s*=\s*([0-9.]+);", code).group(1))

    return (demand, scalar("fixedCost"), scalar("dayRate"),
            scalar("eveRate"), scalar("nightRate"),
            scalar("splitDisc"), scalar("surgeFactor"))


def build_patterns():
    """Pattern menu from the documented rule.

    Returns (A, cost, start, paid, kind): A is the
    24 x P coverage matrix, kind 0 continuous, 1 split.
    """
    cols, cost, start, paid, kind = [], [], [], [], []
    for s in range(0, 24, 2):
        if s in (22, 0, 2, 4):
            rate = NIGHT
        elif s >= 16:
            rate = EVE
        else:
            rate = DAY
        for length in (4, 6, 8, 10):
            if s + length <= 24:
                col = np.zeros(H)
                col[s:s + length] = 1
                cols.append(col)
                cost.append(FIXED + length * rate)
                start.append(s)
                paid.append(length)
                kind.append(0)
        if s + 10 <= 24:
            col = np.zeros(H)
            col[s:s + 4] = 1
            col[s + 6:s + 10] = 1
            cols.append(col)
            cost.append(FIXED + 8 * rate * SPLIT_DISC)
            start.append(s)
            paid.append(8)
            kind.append(1)
    return (np.array(cols).T, np.array(cost),
            np.array(start, dtype=float),
            np.array(paid, dtype=float),
            np.array(kind, dtype=float))


def solve_ip(a_mat, cost, demand):
    res = milp(cost, integrality=np.ones(len(cost)),
               bounds=Bounds(0, np.inf),
               constraints=LinearConstraint(
                   a_mat, demand, np.inf))
    assert res.success, res.message
    return res.fun, np.round(res.x)


def solve_lp(a_mat, cost, demand):
    res = linprog(cost, A_ub=-a_mat, b_ub=-demand,
                  bounds=(0, None), method="highs")
    assert res.success, res.message
    return res.fun, res.x


def solve_greedy(a_mat, cost, demand):
    """Cheapest cost per newly covered demand-hour."""
    rem = demand.copy()
    x = np.zeros(len(cost))
    while rem.max() > 0:
        gain = np.minimum(a_mat, rem[:, None]).sum(axis=0)
        ratio = np.where(gain > 0,
                         cost / np.maximum(gain, 1e-9),
                         np.inf)
        # np.argmin returns the first (lowest-index)
        # minimiser, the documented tie-break.
        j = int(np.argmin(ratio))
        x[j] += 1
        rem = np.maximum(rem - a_mat[:, j], 0)
    return float(cost @ x), x


def main():
    with open(os.path.join(HERE, "shiftsched.m")) as fh:
        source = fh.read()
    (demand, fixed, day, eve, night, disc,
     surge) = parse_m_data(source)
    assert np.array_equal(demand, DEMAND)
    assert (fixed, day, eve, night, disc, surge) == \
        (FIXED, DAY, EVE, NIGHT, SPLIT_DISC, SURGE)

    a_mat, cost, start, paid, kind = build_patterns()
    p = len(cost)
    demand_hours = DEMAND.sum()
    peak = DEMAND.max()
    peak_hour = int(np.argmax(DEMAND)) + 1

    opt_cost, _ = solve_ip(a_mat, cost, DEMAND)
    lp_bound, _ = solve_lp(a_mat, cost, DEMAND)
    greedy_cost, x_greedy = solve_greedy(a_mat, cost,
                                         DEMAND)
    demand_surge = np.ceil(SURGE * DEMAND)
    surge_cost, _ = solve_ip(a_mat, cost, demand_surge)
    lp_surge, _ = solve_lp(a_mat, cost, demand_surge)
    greedy_surge, _ = solve_greedy(a_mat, cost,
                                   demand_surge)

    # Instance claims the .m header makes: the LP bound
    # is strict (positive integrality gap), greedy is
    # strictly worse than optimal, and the surge costs
    # more than the base day.
    assert lp_bound < opt_cost < greedy_cost
    assert surge_cost > opt_cost
    assert lp_surge <= surge_cost < greedy_surge

    printed = [float(v) for v in run_source(source).output]
    checks = 0

    def check(label, got, want, exact=False):
        nonlocal checks
        checks += 1
        if exact:
            assert got == want, \
                f"{label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"{label}: {got} != {want}"

    pos = 0

    def take(label, want, exact=False):
        nonlocal pos
        check(label, printed[pos], want, exact)
        pos += 1

    # Header scalars, demand, pattern table, peak.
    take("H hours", H, True)
    take("P patterns", p, True)
    take("fixed cost", FIXED, True)
    take("day rate", DAY, True)
    take("evening rate", EVE, True)
    take("night rate", NIGHT, True)
    take("split discount", SPLIT_DISC, True)
    take("surge factor", SURGE, True)
    for i in range(H):
        take(f"demand({i + 1})", DEMAND[i], True)
    for j in range(p):
        take(f"pattern {j + 1} start", start[j], True)
        take(f"pattern {j + 1} paid hours", paid[j], True)
        take(f"pattern {j + 1} kind", kind[j], True)
        take(f"pattern {j + 1} cost", cost[j])
    take("peak demand", peak, True)
    take("peak hour", peak_hour, True)
    take("demand-hours", demand_hours, True)

    # Base optimum: certificate on the printed roster.
    x_opt = np.array(printed[pos:pos + p])
    pos += p
    for j in range(p):
        checks += 1
        assert x_opt[j] >= 0 and \
            x_opt[j] == round(x_opt[j]), \
            f"xOpt({j + 1}) not a nonnegative integer"
    coverage = a_mat @ x_opt
    for i in range(H):
        take(f"coverage({i + 1})", coverage[i], True)
        checks += 1
        assert coverage[i] >= DEMAND[i], \
            f"hour {i + 1} undercovered"
    for i in range(H):
        take(f"slack({i + 1})", coverage[i] - DEMAND[i],
             True)
    check("printed optCost = cost . xOpt",
          printed[pos], float(cost @ x_opt))
    take("optCost = HiGHS optimum", opt_cost)
    take("exitflag", 1, True)
    take("workers", x_opt.sum(), True)
    take("paid hours", float(paid @ x_opt), True)
    take("overstaff hours",
         float((coverage - DEMAND).sum()), True)
    take("utilisation",
         demand_hours / float(paid @ x_opt))
    take("cost per demand-hour", opt_cost / demand_hours)
    # Split shifts really are used in the printed
    # optimum (the discount earns its place).
    assert x_opt[kind == 1].sum() > 0

    # LP relaxation: certificate on the printed xLP.
    x_lp = np.array(printed[pos:pos + p])
    pos += p
    for j in range(p):
        checks += 1
        assert x_lp[j] >= -1e-9, f"xLP({j + 1}) negative"
    lp_cov = a_mat @ x_lp
    for i in range(H):
        checks += 1
        assert lp_cov[i] >= DEMAND[i] - 1e-6, \
            f"LP hour {i + 1} undercovered"
    check("printed lpBound = cost . xLP",
          printed[pos], float(cost @ x_lp))
    take("lpBound = HiGHS LP optimum", lp_bound)
    take("sum xLP", x_lp.sum())
    frac = int(np.sum(np.abs(x_lp - np.round(x_lp))
                      > 1e-6))
    take("fractional entries in xLP", frac, True)
    assert frac > 0
    take("integrality gap", opt_cost - lp_bound)
    take("integrality gap %",
         100 * (opt_cost - lp_bound) / opt_cost)

    # Greedy: deterministic, compared entry by entry.
    for j in range(p):
        take(f"xGreedy({j + 1})", x_greedy[j], True)
    take("greedyCost", greedy_cost)
    take("greedy workers", x_greedy.sum(), True)
    take("greedy slack hours",
         float((a_mat @ x_greedy - DEMAND).sum()), True)
    take("greedy gap", greedy_cost - opt_cost)
    take("greedy gap %",
         100 * (greedy_cost - opt_cost) / opt_cost)

    # Surge what-if: certificate on the printed roster.
    for i in range(H):
        take(f"demandSurge({i + 1})", demand_surge[i],
             True)
    x_surge = np.array(printed[pos:pos + p])
    pos += p
    for j in range(p):
        checks += 1
        assert x_surge[j] >= 0 and \
            x_surge[j] == round(x_surge[j]), \
            f"xSurge({j + 1}) not a nonnegative integer"
    surge_cov = a_mat @ x_surge
    for i in range(H):
        checks += 1
        assert surge_cov[i] >= demand_surge[i], \
            f"surge hour {i + 1} undercovered"
    check("printed surgeCost = cost . xSurge",
          printed[pos], float(cost @ x_surge))
    take("surgeCost = HiGHS optimum", surge_cost)
    take("surge exitflag", 1, True)
    take("surge workers", x_surge.sum(), True)
    take("surge paid hours", float(paid @ x_surge), True)
    take("surge utilisation",
         demand_surge.sum() / float(paid @ x_surge))
    take("surge LP bound", lp_surge)
    take("surge greedy cost", greedy_surge)
    take("surge greedy gap %",
         100 * (greedy_surge - surge_cost) / surge_cost)
    take("cost increase", surge_cost - opt_cost)
    take("cost increase %",
         100 * (surge_cost - opt_cost) / opt_cost)
    take("workers increase",
         x_surge.sum() - x_opt.sum(), True)

    assert pos == len(printed), (pos, len(printed))

    def roster(x):
        return [(int(start[j]), int(paid[j]),
                 "split" if kind[j] else "cont",
                 int(x[j]))
                for j in range(p) if x[j] > 0]

    print(f"PASS {checks}/{checks}: every printed value "
          f"checked ({len(printed)} printed numbers; "
          f"pattern menu rebuilt from the documented "
          f"rule, integer optima and LP bounds by HiGHS "
          f"via SciPy, greedy by an independent "
          f"implementation; printed rosters certified "
          f"integer, covering every hour, and costing "
          f"exactly the HiGHS optimum; integers and raw "
          f"data exact, other values rel. tol. 1e-6).")
    print(f"optimum cost={opt_cost:.10g} workers="
          f"{int(x_opt.sum())} paid hours="
          f"{float(paid @ x_opt):.10g} demand-hours="
          f"{demand_hours:.10g} utilisation="
          f"{demand_hours / float(paid @ x_opt):.10g}.")
    print(f"optimal roster (start, paid, kind, count): "
          f"{roster(x_opt)}")
    print(f"LP bound={lp_bound:.10g} integrality gap="
          f"{opt_cost - lp_bound:.10g} "
          f"({100 * (opt_cost - lp_bound) / opt_cost:.6g}"
          f"%); fractional LP entries={frac}.")
    print(f"greedy cost={greedy_cost:.10g} workers="
          f"{int(x_greedy.sum())} gap="
          f"{100 * (greedy_cost - opt_cost) / opt_cost:.6g}"
          f"%.")
    print(f"surge x{SURGE}: demand-hours="
          f"{demand_surge.sum():.10g} optimum cost="
          f"{surge_cost:.10g} workers="
          f"{int(x_surge.sum())} LP bound="
          f"{lp_surge:.10g} greedy cost="
          f"{greedy_surge:.10g} greedy gap="
          f"{100 * (greedy_surge - surge_cost) / surge_cost:.6g}"
          f"% cost increase="
          f"{100 * (surge_cost - opt_cost) / opt_cost:.6g}%.")


if __name__ == "__main__":
    main()
