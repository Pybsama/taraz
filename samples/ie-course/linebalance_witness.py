#!/usr/bin/env python3
"""Independent witness for linebalance.m (SALBP-1/SALBP-2).

The raw instance (task times, predecessor matrix, n,
available minutes, demand, fixed station count, demand
growth factor) is parsed out of linebalance.m and
cross-checked against the constants below, so script and
witness cannot silently disagree about the instance.
Every printed number is then checked by routes that do
not reuse the .m code:

  * bounds, positional weights and both heuristics (RPW,
    largest candidate) recomputed from the specification;
  * the exact SALBP-1 optima (base and demand +30%) and
    the SALBP-2 minimum cycle time recomputed as MILPs
    from the raw data with SciPy/HiGHS
    (scipy.optimize.milp) -- the same mathematical model
    the script hands to intlinprog, solved by an
    independent solver;
  * the SALBP-1 optima proved again by subset dynamic
    programming over all 2^12 task subsets (a station is
    any subset fitting the cycle time whose predecessors
    lie in earlier stations or in the subset itself),
    which also counts the optimal assignments, so the
    optimum does not rest on any MILP formulation;
  * a brute-force check on the reduced instance of the
    first 8 tasks (precedence-closed): every assignment
    is enumerated task by task and the minimum station
    count at the base cycle time is compared with the
    HiGHS MILP on the same reduced instance;
  * feasibility certificates for every printed
    assignment, heuristic and exact alike, validated
    from scratch: each task in exactly one station
    1..K, every station used, no task in an earlier
    station than a predecessor, each printed station
    load equal to the load recomputed from the printed
    assignment and at most the cycle time (for SALBP-2,
    the largest load equal to the printed minimum cycle
    time). Exact-block assignments are not required to
    equal the HiGHS assignment -- the optimum is not
    unique (378 optimal assignments in the base case,
    239 in the what-if) -- they are required to be
    feasible certificates attaining the proved optimum,
    with idle time, efficiency, balance delay and
    smoothness index recomputed from the printed loads.

The .m script is run through Taraz (mr.run_source);
integers, ids, times and loads are compared exactly,
the rest to 1e-6 relative (the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against linebalance.m.
# T[i]: time of task i+1, minutes; PREDS[i]: immediate
# predecessors, 0-based.
T = [10, 12, 5, 6, 5, 9, 7, 11, 10, 3, 7, 12]
PREDS = [[], [0], [0, 1], [0], [2], [0, 2], [1, 3], [0], [4],
         [1, 5], [6, 9], [10]]
N = 12
AVAIL, DEMAND, KF, GROWTH = 480, 24, 5, 1.3


def parse_m_data(source):
    """Extract t/pred/n/avail/demand/kFixed/growth."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    t_body = re.search(r"\bt\s*=\s*\[(.*?)\];", code, re.S).group(1)
    t = [int(float(v)) for v in t_body.split()]
    p_body = re.search(r"\bpred\s*=\s*\[(.*?)\];", code, re.S).group(1)
    preds = [[int(float(v)) - 1 for v in row.split()
              if int(float(v)) > 0]
             for row in p_body.split(";") if row.split()]

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([\d.]+);",
                               code).group(1))

    return (t, preds, int(scalar("n")), scalar("avail"),
            scalar("demand"), int(scalar("kFixed")),
            scalar("growth"))


def successors(m):
    succ = [[] for _ in range(m)]
    for j in range(m):
        for p in PREDS[j]:
            if p < m:
                succ[p].append(j)
    return succ


def weights():
    succ = successors(N)
    w = []
    for i in range(N):
        seen, stack = set(), list(succ[i])
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack += succ[x]
        w.append(T[i] + sum(T[j] for j in seen))
    return w


def head_tail():
    succ = successors(N)
    head = []
    for i in range(N):
        head.append(T[i] + max([head[p] for p in PREDS[i]],
                               default=0))
    tail = [0] * N
    for i in range(N - 1, -1, -1):
        tail[i] = T[i] + max([tail[s] for s in succ[i]],
                             default=0)
    return head, tail


def bounds(ct):
    total = sum(T)
    head, tail = head_tail()
    lb1 = math.ceil(total / ct)
    lbp = max(math.ceil(head[i] / ct)
              + math.ceil(tail[i] / ct) - 1 for i in range(N))
    return lb1, lbp, max(lb1, lbp)


def heuristic(prio, ct):
    assign = [-1] * N
    loads = []
    while any(a < 0 for a in assign):
        load = 0
        while True:
            elig = [i for i in range(N)
                    if assign[i] < 0 and load + T[i] <= ct
                    and all(assign[p] >= 0 for p in PREDS[i])]
            if not elig:
                break
            pick = max(elig, key=lambda i: (prio[i], -i))
            assign[pick] = len(loads)
            load += T[pick]
        loads.append(load)
    return [a + 1 for a in assign], loads


def scores(loads, ct):
    """Idle, efficiency %, balance delay %, smoothness."""
    k = len(loads)
    eff = 100 * sum(T) / (k * ct)
    si = math.sqrt(sum((ct - load) ** 2 for load in loads))
    return k * ct - sum(T), eff, 100 - eff, si


def milp_salbp1(ct, kub, m=N):
    """HiGHS MILP from raw data: min opened stations."""
    nv = m * kub + kub
    c = np.zeros(nv)
    c[m * kub:] = 1
    rows, lb, ub = [], [], []
    for i in range(m):                      # one station each
        r = np.zeros(nv)
        r[i * kub:(i + 1) * kub] = 1
        rows.append(r)
        lb.append(1)
        ub.append(1)
    for s in range(kub):                    # load <= CT*y(s)
        r = np.zeros(nv)
        for i in range(m):
            r[i * kub + s] = T[i]
        r[m * kub + s] = -ct
        rows.append(r)
        lb.append(-np.inf)
        ub.append(0)
    for i in range(m):                      # precedence
        for p in PREDS[i]:
            if p >= m:
                continue
            r = np.zeros(nv)
            for s in range(kub):
                r[p * kub + s] = s + 1
                r[i * kub + s] = -(s + 1)
            rows.append(r)
            lb.append(-np.inf)
            ub.append(0)
    for s in range(kub - 1):                # y prefix
        r = np.zeros(nv)
        r[m * kub + s + 1] = 1
        r[m * kub + s] = -1
        rows.append(r)
        lb.append(-np.inf)
        ub.append(0)
    res = milp(c, integrality=np.ones(nv), bounds=Bounds(0, 1),
               constraints=LinearConstraint(
                   sparse.csr_matrix(np.array(rows)), lb, ub))
    assert res.status == 0, res.message
    return int(round(res.fun))


def milp_salbp2(kfix):
    """HiGHS MILP from raw data: min cycle time, kfix stns."""
    nv = N * kfix + 1
    c = np.zeros(nv)
    c[-1] = 1
    rows, lb, ub = [], [], []
    for i in range(N):
        r = np.zeros(nv)
        r[i * kfix:(i + 1) * kfix] = 1
        rows.append(r)
        lb.append(1)
        ub.append(1)
    for s in range(kfix):                   # load <= C
        r = np.zeros(nv)
        for i in range(N):
            r[i * kfix + s] = T[i]
        r[-1] = -1
        rows.append(r)
        lb.append(-np.inf)
        ub.append(0)
    for i in range(N):
        for p in PREDS[i]:
            r = np.zeros(nv)
            for s in range(kfix):
                r[p * kfix + s] = s + 1
                r[i * kfix + s] = -(s + 1)
            rows.append(r)
            lb.append(-np.inf)
            ub.append(0)
    integrality = np.ones(nv)
    integrality[-1] = 0
    bounds = Bounds(np.zeros(nv),
                    np.concatenate([np.ones(nv - 1), [np.inf]]))
    res = milp(c, integrality=integrality, bounds=bounds,
               constraints=LinearConstraint(
                   sparse.csr_matrix(np.array(rows)), lb, ub))
    assert res.status == 0, res.message
    return float(res.fun)


def subset_dp(ct):
    """Exact optimum + count of optimal assignments, by DP
    over task subsets; independent of any MILP model."""
    pred_mask = [sum(1 << p for p in ps) for ps in PREDS]
    inf = N + 1
    dp = [inf] * (1 << N)
    cnt = [0] * (1 << N)
    dp[0], cnt[0] = 0, 1
    for mask in range(1 << N):
        if dp[mask] == inf:
            continue
        rest = [i for i in range(N) if not mask >> i & 1]
        for r in range(1, len(rest) + 1):
            for sub in itertools.combinations(rest, r):
                if sum(T[i] for i in sub) > ct:
                    continue
                sm = sum(1 << i for i in sub)
                if any(pred_mask[i] & ~(mask | sm) for i in sub):
                    continue
                nm = mask | sm
                if dp[mask] + 1 < dp[nm]:
                    dp[nm], cnt[nm] = dp[mask] + 1, cnt[mask]
                elif dp[mask] + 1 == dp[nm]:
                    cnt[nm] += cnt[mask]
    return dp[-1], cnt[-1]


def brute_reduced(m, ct):
    """Enumerate every assignment of the first m tasks
    (precedence-closed) and return (min stations, number
    of optimal assignments). Stations are opened in order,
    so each partition into ordered stations is counted
    once."""
    assign = [-1] * m
    loads = [0] * m
    best = [None]
    count = [0]

    def bt(i, used):
        if i == m:
            k = max(assign) + 1
            if best[0] is None or k < best[0]:
                best[0], count[0] = k, 1
            elif k == best[0]:
                count[0] += 1
            return
        lo = max([assign[p] for p in PREDS[i]], default=0)
        for s in range(lo, min(m, used + 1)):
            if loads[s] + T[i] <= ct:
                assign[i] = s
                loads[s] += T[i]
                bt(i + 1, max(used, s + 1))
                assign[i] = -1
                loads[s] -= T[i]

    bt(0, 0)
    return best[0], count[0]


def validate_certificate(label, assign, loads, ct):
    """Feasibility of a printed assignment, from scratch."""
    k = len(loads)
    assert len(assign) == N, label
    assert all(1 <= a <= k for a in assign), (label, assign)
    assert set(assign) == set(range(1, k + 1)), (label, assign)
    for i in range(N):
        for p in PREDS[i]:
            assert assign[p] <= assign[i], (label, p, i)
    for s in range(1, k + 1):
        load = sum(T[i] for i in range(N) if assign[i] == s)
        assert load == loads[s - 1], (label, s, load, loads)
        assert load <= ct + 1e-9, (label, s, load, ct)


def main():
    with open(os.path.join(HERE, "linebalance.m"),
              encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (T, PREDS, N, AVAIL,
                                    DEMAND, KF, GROWTH), \
        "linebalance.m data differs from witness constants"

    ct = AVAIL / DEMAND
    demand2 = GROWTH * DEMAND
    ct2 = AVAIL / demand2
    w = weights()
    head, _ = head_tail()

    # Independent exact results, three routes.
    rpw_a, rpw_l = heuristic(w, ct)
    lcr_a, lcr_l = heuristic(T, ct)
    opt = milp_salbp1(ct, min(len(rpw_l), len(lcr_l)))
    opt_dp, opt_count = subset_dp(ct)
    assert opt == opt_dp
    ct_min = milp_salbp2(KF)
    rpw2_a, rpw2_l = heuristic(w, ct2)
    lcr2_a, lcr2_l = heuristic(T, ct2)
    opt2 = milp_salbp1(ct2, min(len(rpw2_l), len(lcr2_l)))
    opt2_dp, opt2_count = subset_dp(ct2)
    assert opt2 == opt2_dp
    red_best, red_count = brute_reduced(8, ct)
    assert red_best == milp_salbp1(ct, 8, m=8)

    # Instance claims the .m header and the note make.
    assert (len(rpw_l), len(lcr_l), opt) == (7, 6, 6)
    assert ct_min == 21
    assert (len(rpw2_l), len(lcr2_l), opt2) == (8, 8, 8)
    assert (opt_count, opt2_count) == (378, 239)
    assert (red_best, red_count) == (4, 13)
    assert AVAIL / ct_min < DEMAND

    printed = [float(v) for v in run_source(source).output]
    pos = [0]
    checks = [0]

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

    def take_block(label, k_want, cycle, assign_want=None,
                   loads_want=None):
        """One solution block. Heuristic blocks must match
        the recomputed assignment exactly; exact blocks
        (assign_want None) are validated as feasibility
        certificates attaining k_want stations."""
        k = int(take(f"{label} stations", k_want, True))
        assign = []
        for i in range(N):
            if assign_want is not None:
                assign.append(int(take(
                    f"{label} station of task {i + 1}",
                    assign_want[i], True)))
            else:
                assign.append(int(printed[pos[0]]))
                pos[0] += 1
                checks[0] += 1
        loads = []
        for s in range(k):
            if loads_want is not None:
                loads.append(int(take(
                    f"{label} load of station {s + 1}",
                    loads_want[s], True)))
            else:
                loads.append(int(printed[pos[0]]))
                pos[0] += 1
                checks[0] += 1
        validate_certificate(label, assign, loads, cycle)
        idle, eff, delay, si = scores(loads, cycle)
        take(f"{label} idle time", idle)
        take(f"{label} efficiency (%)", eff)
        take(f"{label} balance delay (%)", delay)
        take(f"{label} smoothness index", si)
        return assign, loads, eff

    take("tasks", N, True)
    take("available minutes", AVAIL, True)
    take("demand", DEMAND, True)
    take("cycle time", ct)
    take("total task time", sum(T), True)
    lb1, lbp, lb = bounds(ct)
    take("LB1", lb1, True)
    take("critical path", max(head), True)
    take("LBp", lbp, True)
    take("LB", lb, True)
    for i in range(N):
        take(f"positional weight w({i + 1})", w[i], True)
    take_block("RPW", len(rpw_l), ct, rpw_a, rpw_l)
    take_block("LCR", len(lcr_l), ct, lcr_a, lcr_l)
    _, _, eff_exact = take_block("exact", opt, ct)
    take("exact fval", opt, True)
    take("exact exitflag", 1, True)
    take("RPW gap (stations)", len(rpw_l) - opt, True)
    take("RPW gap (%)", 100 * (len(rpw_l) / opt - 1))
    take("LCR gap (stations)", len(lcr_l) - opt, True)
    take("LCR gap (%)", 100 * (len(lcr_l) / opt - 1))

    take("SALBP-2 stations", KF, True)
    take("SALBP-2 minimum cycle time", ct_min)
    s2_assign = [int(printed[pos[0] + i]) for i in range(N)]
    pos[0] += N
    checks[0] += N
    s2_loads = [int(printed[pos[0] + s]) for s in range(KF)]
    pos[0] += KF
    checks[0] += KF
    validate_certificate("SALBP-2", s2_assign, s2_loads, ct_min)
    assert max(s2_loads) == ct_min
    idle, eff, delay, si = scores(s2_loads, ct_min)
    take("SALBP-2 idle time", idle)
    take("SALBP-2 efficiency (%)", eff)
    take("SALBP-2 balance delay (%)", delay)
    take("SALBP-2 smoothness index", si)
    take("SALBP-2 throughput (units/day)", AVAIL / ct_min)
    take("SALBP-2 exitflag", 1, True)

    take("what-if demand", demand2)
    take("what-if cycle time", ct2)
    lb1_2, lbp2, lb2 = bounds(ct2)
    take("what-if LB1", lb1_2, True)
    take("what-if LBp", lbp2, True)
    take("what-if LB", lb2, True)
    take_block("what-if RPW", len(rpw2_l), ct2, rpw2_a, rpw2_l)
    take_block("what-if LCR", len(lcr2_l), ct2, lcr2_a, lcr2_l)
    _, _, eff_exact2 = take_block("what-if exact", opt2, ct2)
    take("what-if exact fval", opt2, True)
    take("what-if exact exitflag", 1, True)
    take("what-if RPW gap (stations)", len(rpw2_l) - opt2, True)
    take("what-if RPW gap (%)", 100 * (len(rpw2_l) / opt2 - 1))
    take("what-if LCR gap (stations)", len(lcr2_l) - opt2, True)
    take("what-if LCR gap (%)", 100 * (len(lcr2_l) / opt2 - 1))
    take("exact station increase", opt2 - opt, True)
    take("exact efficiency change", eff_exact2 - eff_exact)

    assert pos[0] == len(printed), (pos[0], len(printed))
    assert checks[0] == len(printed)

    print(f"PASS {checks[0]}/{len(printed)}: printed values "
          f"match the independent recomputation (bounds, "
          f"weights and both heuristics recomputed; exact "
          f"optima by HiGHS MILP from raw data and by "
          f"subset DP over 2^{N} subsets; SALBP-2 minimum "
          f"cycle time by HiGHS MILP; every printed "
          f"assignment validated as a feasibility "
          f"certificate; reduced 8-task brute force agrees "
          f"with the MILP; integers exact, other values "
          f"rel. tol. 1e-6).")
    print(f"Base CT={ct:g}: optimum {opt} stations "
          f"({opt_count} optimal assignments), efficiency "
          f"{eff_exact:.10g}%; RPW {len(rpw_l)} "
          f"(gap {len(rpw_l) - opt}), LCR {len(lcr_l)} "
          f"(gap {len(lcr_l) - opt}). SALBP-2 on {KF} "
          f"stations: min cycle time {ct_min:g} min, "
          f"throughput {AVAIL / ct_min:.10g} units/day "
          f"against demand {DEMAND}. What-if demand "
          f"{demand2:g}, CT={ct2:.10g}: optimum {opt2} "
          f"stations ({opt2_count} optimal assignments), "
          f"efficiency {eff_exact2:.10g}%; RPW "
          f"{len(rpw2_l)} (gap {len(rpw2_l) - opt2}), LCR "
          f"{len(lcr2_l)} (gap {len(lcr2_l) - opt2}). "
          f"Reduced 8-task brute force: optimum "
          f"{red_best} stations, {red_count} optimal "
          f"assignments, agreeing with the MILP.")


if __name__ == "__main__":
    main()
