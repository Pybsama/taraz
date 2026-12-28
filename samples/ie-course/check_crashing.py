#!/usr/bin/env python3
"""Independent checker for crashing.m (project-crashing workflow).

Nothing here transliterates the .m mixed-radix enumeration:

* Project duration of a crash plan is recomputed from the set of
  source-to-sink paths (duration = longest path), enumerated by DFS
  over the precedence graph -- no forward pass.
* Slacks come from path lengths: an activity's total float is the
  normal duration minus the longest path through that activity.
* The decisive witness is exact: minimum added cost for each target
  duration, and the direct+indirect optimum, are solved as MILPs
  (integer crash weeks, continuous start times) with
  scipy.optimize.milp (HiGHS branch-and-bound) to proven optimality.
  The path-based brute force over all 2916 combinations must agree
  with the MILP optima, and the printed 21-week crash plan and the
  overall optimum must be unique.

The .m script is run through Taraz (mr.run_source) and every printed
value is compared: exact for durations/slacks/plans, 1e-6 relative
for costs (the script prints %.10g).
"""
import itertools
import math
import os
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Raw inputs, copied from crashing.m (data only). Activities A..H.
ND = [6, 5, 7, 4, 5, 6, 4, 3]                 # normal durations
CD = [4, 3, 5, 2, 3, 4, 3, 2]                 # crash durations
NC = [1000, 800, 1200, 900, 1100, 1500, 700, 600]
CC = [1600, 1600, 1600, 1900, 1800, 2000, 1300, 1050]
PRED = [[], [0], [0], [1], [2], [3, 4], [4], [5, 6]]
INDIRECT = 400
TARGETS = [24, 21, 18]
N = len(ND)
SLOPE = [(CC[i] - NC[i]) / (ND[i] - CD[i]) for i in range(N)]
MAXCRASH = [ND[i] - CD[i] for i in range(N)]

LABELS = (
    ["normal duration"]
    + [f"slack of {c}" for c in "ABCDEFGH"]
    + ["normal direct cost", "minimum duration",
       "added cost T<=24", "direct cost T<=24",
       "added cost T<=21", "direct cost T<=21",
       "added cost T<=18", "direct cost T<=18"]
    + [f"crash weeks of {c} at T=21" for c in "ABCDEFGH"]
    + ["average added cost per week saved (full crash)",
       "optimal duration (direct+indirect)",
       "added cost at optimal duration",
       "minimum total cost (direct+indirect)",
       "total cost at normal duration",
       "saving of optimum vs normal",
       "total cost at full crash"]
)
EXACT = set(range(0, 11)) | set(range(17, 25)) | {26}


def all_paths():
    succ = [[] for _ in range(N)]
    for i, ps in enumerate(PRED):
        for p in ps:
            succ[p].append(i)
    paths = []

    def dfs(node, trail):
        if not succ[node]:
            paths.append(tuple(trail))
            return
        for nxt in succ[node]:
            dfs(nxt, trail + [nxt])

    for i in range(N):
        if not PRED[i]:
            dfs(i, [i])
    return paths


PATHS = all_paths()


def duration(x):
    """Longest source-to-sink path under crash plan x."""
    return max(sum(ND[i] - x[i] for i in path) for path in PATHS)


def brute_force():
    """Exact optima by enumerating every crash combination."""
    best = {t: (math.inf, None, 0) for t in TARGETS}  # cost, plan, ties
    min_t, opt = math.inf, (math.inf, None, None, 0)
    for x in itertools.product(*(range(m + 1) for m in MAXCRASH)):
        t = duration(x)
        added = sum(SLOPE[i] * x[i] for i in range(N))
        min_t = min(min_t, t)
        for target in TARGETS:
            if t <= target:
                cost, plan, ties = best[target]
                if added < cost:
                    best[target] = (added, x, 1)
                elif added == cost:
                    best[target] = (cost, plan, ties + 1)
        total = sum(NC) + added + INDIRECT * t
        if total < opt[0]:
            opt = (total, t, added, 1)
        elif total == opt[0]:
            opt = (opt[0], opt[1], opt[2], opt[3] + 1)
    return best, min_t, opt


def milp_optimum(target=None):
    """Exact optimum via HiGHS. Variables: start s_i, crash x_i, T.

    With a target: minimise added cost s.t. T <= target. Without:
    minimise added cost + INDIRECT*T (the overall optimum).
    """
    n = 2 * N + 1
    c = np.zeros(n)
    c[N:2 * N] = SLOPE
    if target is None:
        c[2 * N] = INDIRECT
    integrality = np.zeros(n)
    integrality[N:2 * N] = 1
    ub = np.full(n, np.inf)
    ub[N:2 * N] = MAXCRASH
    if target is not None:
        ub[2 * N] = target
    rows, lo, hi = [], [], []

    def add(coefs, lower):
        row = np.zeros(n)
        for idx, val in coefs:
            row[idx] = val
        rows.append(row)
        lo.append(lower)
        hi.append(np.inf)

    for i in range(N):
        for p in PRED[i]:  # s_i >= s_p + ND_p - x_p
            add([(i, 1), (p, -1), (N + p, 1)], ND[p])
        add([(2 * N, 1), (i, -1), (N + i, 1)], ND[i])  # T >= s_i+ND_i-x_i
    result = milp(c, integrality=integrality,
                  bounds=Bounds(np.zeros(n), ub),
                  constraints=LinearConstraint(np.array(rows), lo, hi))
    assert result.status == 0, result.message  # HiGHS: optimal
    return result.fun, [round(v) for v in result.x[N:2 * N]], result.x[2 * N]


def independent():
    normal_t = duration([0] * N)
    # Total float = normal duration - longest path through the activity.
    slack = [normal_t - max(sum(ND[i] for i in path)
                             for path in PATHS if a in path)
             for a in range(N)]
    best, min_t, opt = brute_force()
    assert best[21][2] == 1, "21-week crash plan is not unique"
    assert opt[3] == 1, "overall optimum is not unique"

    # MILP witness: every brute-force optimum must equal HiGHS.
    for target in TARGETS:
        fun, _, _ = milp_optimum(target)
        assert math.isclose(fun, best[target][0], rel_tol=1e-9), \
            (target, fun, best[target][0])
    fun, _, milp_t = milp_optimum()
    assert math.isclose(fun + sum(NC), opt[0], rel_tol=1e-9)
    assert math.isclose(milp_t, opt[1], abs_tol=1e-6)

    normal_direct = sum(NC)
    values = [normal_t, *slack, normal_direct, min_t]
    for target in TARGETS:
        values += [best[target][0], normal_direct + best[target][0]]
    values += list(best[21][1])
    values += [best[18][0] / (normal_t - min_t),
               opt[1], opt[2], opt[0],
               normal_direct + INDIRECT * normal_t,
               normal_direct + INDIRECT * normal_t - opt[0],
               normal_direct + best[18][0] + INDIRECT * min_t]
    return values


def main():
    expected = independent()
    assert len(expected) == len(LABELS), (len(expected), len(LABELS))
    with open(os.path.join(HERE, "crashing.m"), encoding="utf-8") as fh:
        printed = [float(v) for v in run_source(fh.read()).output]
    assert len(printed) == len(expected), (len(printed), len(expected))

    print(f"{'#':>2}  {'quantity':<44} {'Taraz (.m)':>16} "
          f"{'independent':>16}")
    for i, (label, got, want) in enumerate(zip(LABELS, printed, expected)):
        print(f"{i + 1:>2}  {label:<44} {got:>16.10g} {want:>16.10g}")
        if i in EXACT:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} vs {want}"
    print(f"PASS: {len(expected)}/{len(expected)} printed values match the "
          f"independent recomputation (path enumeration + exact MILP/"
          f"HiGHS optima for T<=24/21/18 and direct+indirect; "
          f"rel. tol. 1e-6, durations/slacks/plan exact).")


if __name__ == "__main__":
    main()
