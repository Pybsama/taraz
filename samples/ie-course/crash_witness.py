#!/usr/bin/env python3
"""Independent witness for crash.m (CPM time-cost tradeoff,
10 activities A..J, exact LP optimum per target duration).

The data are parsed out of crash.m and cross-checked
against the constants below.  Every printed number is then
recomputed by routes independent of the .m script:

  * the .m script solves a start-time LP (s, x, T) with
    Taraz linprog and gets slacks from a CPM forward/
    backward pass; here the LP is the path formulation --
    variables x (and T) only, one constraint per
    source-to-sink path, sum_{i in path} (nd_i - x_i)
    <= target -- solved with HiGHS (scipy.optimize.linprog),
    and slacks come from enumerating all paths: slack_i is
    T minus the longest path through activity i;
  * uniqueness of each printed crash plan is certified by
    minimising and maximising every x_i subject to the
    path constraints with the added cost fixed at the LP
    optimum (all ranges must be zero);
  * brute force on a reduced case: the single chain
    A-C-F-H-J, all 216 integer crash combinations
    enumerated, its LP optima at targets 24/21/18 must
    equal the enumerated minima;
  * brute force on the full network too: all 23,328
    integer crash combinations enumerated, duration from
    path lengths; the integer minima at targets
    24/21/18/16 and the integer direct+indirect optimum
    at indirect 450 must equal the LP values, so the LP
    optimum is attained at an integer plan here;
  * feasibility of each printed plan (bounds, every path
    within target, added cost = slope . x), convexity of
    the cost curve (marginal cost non-decreasing as T
    falls), and the critical-set growth 5 -> 7 -> 10.

The .m script is run through Taraz (mr.run_source); every
printed number is compared to 1e-6 relative (the script
prints %.10g).  Each comparison and each extra certificate
counts as one check.
"""
import itertools
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

ND = [6, 5, 7, 4, 4, 5, 5, 5, 3, 3]
CD = [4, 3, 4, 3, 2, 3, 3, 3, 2, 2]
NC = [1200, 900, 1400, 700, 800, 1100, 950, 1300, 850, 600]
CC = [1800, 1300, 2150, 850, 1600, 1800, 1310, 2300, 1070,
      1200]
PRED = [[], [0], [0], [0], [1], [2], [3], [4, 5], [5, 6],
        [7, 8]]
TARGETS = [24, 21, 18, 16]
INDIRECTS = [200, 450, 800]
N = 10

CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    assert cond, msg


def close(got, want, msg, tol=1e-6):
    check(abs(got - want) <= tol * max(1.0, abs(want)),
          f"{msg}: {got} vs {want}")


def parse_vec(source, name):
    m = re.search(rf"^{name} = \[([^\]]*)\];", source,
                  re.M)
    assert m, f"{name} not found in crash.m"
    return [float(v) for v in m.group(1).split()]


def all_paths(pred):
    succ = [[] for _ in pred]
    for j, ps in enumerate(pred):
        for p in ps:
            succ[p].append(j)
    paths = []

    def dfs(node, path):
        if not succ[node]:
            paths.append(tuple(path))
            return
        for nxt in succ[node]:
            dfs(nxt, path + [nxt])

    for i, ps in enumerate(pred):
        if not ps:
            dfs(i, [i])
    return paths


PATHS = all_paths(PRED)
NDA = np.array(ND, float)
SLOPE = (np.array(CC, float) - NC) / (NDA - CD)
MAXCRASH = NDA - CD


def path_matrix(paths, n):
    A = np.zeros((len(paths), n))
    for r, path in enumerate(paths):
        A[r, list(path)] = 1.0
    return A


PM = path_matrix(PATHS, N)
PATH_ND = PM @ NDA          # normal length of each path


def duration_and_slacks(dur):
    """T and slacks from path enumeration only."""
    lengths = PM @ np.asarray(dur, float)
    T = lengths.max()
    slack = np.empty(N)
    for i in range(N):
        through = lengths[PM[:, i] > 0].max()
        slack[i] = T - through
    return T, slack


def lp_target(target, paths=PATHS, nd=NDA, slope=SLOPE,
              maxcrash=MAXCRASH):
    """Path-formulation LP: min slope.x s.t. every path
    fits in target.  Returns (added, x)."""
    n = len(nd)
    pm = path_matrix(paths, n)
    # -pm x <= target - pm nd
    r = linprog(slope, A_ub=-pm, b_ub=target - pm @ nd,
                bounds=[(0, maxcrash[i]) for i in range(n)],
                method="highs")
    assert r.status == 0, f"HiGHS failed: {r.message}"
    return r.fun, r.x


def lp_indirect(indirect):
    """Path LP with T: min slope.x + indirect*T."""
    A = np.hstack([-PM, -np.ones((len(PATHS), 1))])
    c = np.concatenate([SLOPE, [indirect]])
    bounds = [(0, MAXCRASH[i]) for i in range(N)] + [(0, None)]
    r = linprog(c, A_ub=A, b_ub=-PATH_ND, bounds=bounds,
                method="highs")
    assert r.status == 0, f"HiGHS failed: {r.message}"
    return r.x[N], SLOPE @ r.x[:N], r.x[:N]


def main():
    with open(os.path.join(HERE, "crash.m")) as fh:
        source = fh.read()
    for name, want in [("nd", ND), ("cd", CD), ("nc", NC),
                       ("cc", CC), ("targets", TARGETS),
                       ("indirects", INDIRECTS)]:
        got = parse_vec(source, name)
        check(got == [float(v) for v in want],
              f"{name} in crash.m {got} != {want}")
    m = re.search(r"^pred = \[(.*?)\];", source, re.M | re.S)
    rows = [[int(v) for v in row.split()]
            for row in m.group(1).replace(";", "\n").splitlines()
            if row.split()]
    parsed_pred = [[v - 1 for v in row if v > 0] for row in rows]
    check(parsed_pred == PRED, f"pred {parsed_pred} != {PRED}")
    check(len(PATHS) == 4, f"{len(PATHS)} paths, want 4")
    check(sorted(PATH_ND) == [21.0, 23.0, 24.0, 26.0],
          f"normal path lengths {sorted(PATH_ND)}")

    normal_direct = float(sum(NC))
    normal_T, normal_slack = duration_and_slacks(NDA)
    min_T = max(PATH_ND - PM @ MAXCRASH)
    expected = [normal_T, *normal_slack,
                float(sum(normal_slack < 1e-7)),
                normal_direct, min_T, *SLOPE]

    plans = {}
    for target in TARGETS:
        added, x = lp_target(target)
        plans[target] = (added, x)
        _, slack = duration_and_slacks(NDA - x)
        expected += [target, added, normal_direct + added,
                     float(sum(slack < 1e-7)), *x, *slack]
        # Plan feasibility, from paths alone.
        check(all(-1e-9 <= x[i] <= MAXCRASH[i] + 1e-9
                  for i in range(N)),
              f"x out of bounds at target {target}")
        check((PM @ (NDA - x)).max() <= target + 1e-7,
              f"a path exceeds target {target}")
        close(SLOPE @ x, added, f"slope.x at {target}",
              tol=1e-9)
        # Uniqueness: range of each x_i at fixed optimum.
        Aeq = SLOPE.reshape(1, -1)
        for i in range(N):
            c = np.zeros(N)
            c[i] = 1.0
            kw = dict(A_ub=-PM, b_ub=target - PATH_ND,
                      A_eq=Aeq, b_eq=[added],
                      bounds=[(0, MAXCRASH[j])
                              for j in range(N)],
                      method="highs")
            lo = linprog(c, **kw).fun
            hi = -linprog(-c, **kw).fun
            check(hi - lo < 1e-7,
                  f"x[{i}] not unique at target {target}: "
                  f"[{lo}, {hi}]")

    curve = {}
    prev = None
    marginals = []
    for T in range(int(normal_T), 15, -1):
        added, _ = lp_target(T)
        curve[T] = added
        marginal = 0.0 if prev is None else added - prev
        if prev is not None:
            marginals.append(marginal)
        prev = added
        expected += [T, added, marginal]
    check(all(b >= a - 1e-9
              for a, b in zip(marginals, marginals[1:])),
          f"marginal cost not non-decreasing: {marginals}")
    check(curve[26] == 0.0, "curve at normal T not zero")

    indirect_rows = {}
    for ind in INDIRECTS:
        T, added, x = lp_indirect(ind)
        indirect_rows[ind] = (T, added)
        total = normal_direct + added + ind * T
        expected += [ind, T, added, total,
                     normal_direct + ind * normal_T - total]
        # The indirect optimum must sit on the cost curve.
        close(added, curve[int(round(T))],
              f"indirect {ind} off the cost curve", tol=1e-9)

    # --- brute force, reduced case: chain A-C-F-H-J ---
    chain = [0, 2, 5, 7, 9]
    chain_paths = [tuple(range(len(chain)))]
    combos = list(itertools.product(
        *[range(int(MAXCRASH[i]) + 1) for i in chain]))
    check(len(combos) == 216, f"chain combos {len(combos)}")
    for target in (24, 21, 18):
        brute = min(
            sum(SLOPE[chain[k]] * x[k] for k in range(5))
            for x in combos
            if sum(ND[chain[k]] - x[k] for k in range(5))
            <= target)
        lp_added, _ = lp_target(
            target, paths=chain_paths,
            nd=NDA[chain], slope=SLOPE[chain],
            maxcrash=MAXCRASH[chain])
        close(lp_added, brute,
              f"reduced chain LP vs brute at {target}",
              tol=1e-9)

    # --- brute force, full network, integer crash weeks ---
    ranges = [range(int(MAXCRASH[i]) + 1) for i in range(N)]
    total_combos = int(np.prod([len(r) for r in ranges]))
    check(total_combos == 23328,
          f"full combos {total_combos}")
    brute_best = {t: np.inf for t in TARGETS}
    brute_indirect = np.inf
    for x in itertools.product(*ranges):
        xa = np.array(x, float)
        T = (PM @ (NDA - xa)).max()
        added = SLOPE @ xa
        for t in TARGETS:
            if T <= t and added < brute_best[t]:
                brute_best[t] = added
        brute_indirect = min(brute_indirect,
                             added + 450.0 * T)
    for t in TARGETS:
        close(brute_best[t], plans[t][0],
              f"integer brute vs LP at target {t}", tol=1e-9)
    T450, added450 = indirect_rows[450]
    close(brute_indirect, added450 + 450.0 * T450,
          "integer brute vs LP indirect optimum", tol=1e-9)

    # Critical-set growth, named: B,E join at 21 (already
    # critical at 23 on the curve), all ten by 18.
    _, slack21 = duration_and_slacks(NDA - plans[21][1])
    crit21 = {i for i in range(N) if slack21[i] < 1e-7}
    check(crit21 == {0, 1, 2, 4, 5, 7, 9},
          f"critical set at 21: {sorted(crit21)}")
    _, slack18 = duration_and_slacks(NDA - plans[18][1])
    check(all(s < 1e-7 for s in slack18),
          "not all activities critical at 18")

    printed = [float(v) for v in run_source(source).output]
    check(len(printed) == len(expected),
          f"printed {len(printed)} values, "
          f"expected {len(expected)}")
    for idx, (got, want) in enumerate(zip(printed, expected)):
        close(got, want, f"printed value {idx}")

    print(f"PASS {CHECKS}/{CHECKS}: {len(expected)} printed "
          f"values match the independent recomputation "
          f"(path-formulation HiGHS LP, path-enumeration "
          f"slacks); plans at targets {TARGETS} certified "
          f"unique; reduced chain A-C-F-H-J brute force "
          f"(216 combos) and full integer enumeration "
          f"(23,328 combos) agree with the LP optima.")
    print(f"normal T={normal_T:.10g}, min T={min_T:.10g}, "
          f"normal direct={normal_direct:.10g}; added cost "
          + ", ".join(f"T={t}: {plans[t][0]:.10g}"
                      for t in TARGETS)
          + "; marginals 26->16: "
          + ", ".join(f"{v:.10g}" for v in marginals)
          + "; indirect optima "
          + ", ".join(f"{ind}/wk -> T={indirect_rows[ind][0]:.10g}"
                      for ind in INDIRECTS)
          + ".")


if __name__ == "__main__":
    main()
