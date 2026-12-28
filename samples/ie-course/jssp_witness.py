#!/usr/bin/env python3
"""Independent witness for jssp.m (job-shop scheduling, 4x3).

The routes, processing times and due dates are parsed out of
jssp.m and cross-checked against the constants below, so
script and witness cannot silently disagree about the data.
Everything else is recomputed here from first principles,
independently of the .m code, by three separate routes:

  * brute force over all 24^3 = 13824 triples of machine
    orders, each decoded by Kahn topological longest path
    (the .m uses vectorised Bellman-Ford sweeps instead):
    cyclic triples are counted infeasible, the optimum and
    the set of optimal triples come from this enumeration;
  * a disjunctive MILP (start-time variables, one binary
    per pair of operations sharing a machine, big-M =
    total processing time) solved by scipy.optimize.milp
    (HiGHS), for both the base instance and the what-if;
  * dispatching rules re-simulated as non-delay schedules
    (SPT/LPT/MWKR/MOR/EDD/FIFO, ties by smallest job index).

The reported optimal schedule is checked for feasibility
directly: job precedence respected, no two operations
overlap on a machine, machine orders consistent with the
start times, and starts equal to the earliest-start decode
of those orders. Operation slack is recomputed by a
backward pass against deadline = Cmax.

The instance claims are asserted, not assumed: the lower
bound max(longest job 21, busiest machine load 23) = 23 is
not attainable, the optimum is 26 (13.0% above the bound)
with exactly 2 optimal order triples out of 1860 feasible
(13.45%) of 13824; LPT and MWKR both attain the optimum,
MOR and FIFO are one hour off (+3.85%), SPT is +11.54% and
EDD +38.46% on makespan, yet the makespan-optimal schedule
has the worst total tardiness of all seven schedules (20 h
against SPT's 9 h) -- minimising Cmax is not minimising
lateness; 7 of the 12 operations are critical (zero slack);
and lengthening the critical operation job 1 on machine 3
from 9 h to 11 h raises the optimum by the full 2 h to 28,
with MWKR still optimal. The .m script is run through
Taraz (mr.run_source); integers are compared exactly, other
values to 1e-6 relative (the script prints %.10g).
"""
import collections
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

ROUTE = np.array([[1, 3, 2], [3, 1, 2], [3, 2, 1], [2, 1, 3]])
P = np.array([[3, 9, 6], [4, 3, 2], [8, 9, 4], [2, 3, 2]],
             dtype=float)
DUE = np.array([20, 14, 26, 18], dtype=float)
RULES = ["SPT", "LPT", "MWKR", "MOR", "EDD", "FIFO"]
J, M = 4, 3


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];", code,
                         re.S).group(1)
        return np.array([[float(v) for v in row.split()]
                         for row in body.split(";") if row.split()])

    def vector(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];", code,
                         re.S).group(1)
        return np.array([float(v) for v in body.split()])

    return matrix("route"), matrix("P"), vector("due")


def arcs(orders):
    """Predecessor lists of the disjunctive graph.

    orders[m] is the job order on machine m (0-based jobs).
    Operations are (job, k), k = position in the route.
    """
    pos = {(j, int(ROUTE[j, k]) - 1): k
           for j in range(J) for k in range(M)}
    preds = {(j, k): [] for j in range(J) for k in range(M)}
    for j in range(J):
        for k in range(1, M):
            preds[(j, k)].append((j, k - 1))
    for m in range(M):
        for i in range(1, J):
            preds[(orders[m][i], pos[(orders[m][i], m)])].append(
                (orders[m][i - 1], pos[(orders[m][i - 1], m)]))
    return preds


def decode(orders, proc):
    """Earliest starts by Kahn topological longest path.

    Returns (makespan, start dict), or (None, None) if the
    machine orders are cyclic.
    """
    preds = arcs(orders)
    succ = {n: [] for n in preds}
    indeg = {n: len(preds[n]) for n in preds}
    for n, ps in preds.items():
        for p in ps:
            succ[p].append(n)
    start = {n: 0.0 for n in preds}
    queue = collections.deque(n for n in preds if indeg[n] == 0)
    seen = 0
    while queue:
        n = queue.popleft()
        seen += 1
        fin = start[n] + proc[n]
        for s in succ[n]:
            start[s] = max(start[s], fin)
            indeg[s] -= 1
            if indeg[s] == 0:
                queue.append(s)
    if seen < len(preds):
        return None, None
    return max(start[n] + proc[n] for n in preds), start


def brute_force(proc):
    """Enumerate all machine-order triples."""
    best, feasible, optimal = math.inf, 0, []
    for orders in itertools.product(
            itertools.permutations(range(J)), repeat=M):
        cmax, _ = decode(orders, proc)
        if cmax is None:
            continue
        feasible += 1
        if cmax < best:
            best, optimal = cmax, [orders]
        elif cmax == best:
            optimal.append(orders)
    return best, feasible, optimal


def milp_optimum(proc):
    """Disjunctive MILP optimum via HiGHS (scipy.optimize.milp)."""
    ops = [(j, k) for j in range(J) for k in range(M)]
    idx = {o: i for i, o in enumerate(ops)}
    pairs = []
    for m in range(M):
        on_m = [(j, int(np.where(ROUTE[j] == m + 1)[0][0]))
                for j in range(J)]
        pairs += list(itertools.combinations(on_m, 2))
    n, horizon = len(ops), float(proc.sum())
    n_var = n + 1 + len(pairs)
    cmax_var = n
    c = np.zeros(n_var)
    c[cmax_var] = 1.0
    integrality = np.zeros(n_var)
    integrality[n + 1:] = 1
    bounds = Bounds(np.zeros(n_var),
                    np.array([horizon] * (n + 1)
                             + [1.0] * len(pairs)))
    rows, lo, hi = [], [], []

    def add(coefs, lower):
        row = np.zeros(n_var)
        for i, v in coefs:
            row[i] = v
        rows.append(row)
        lo.append(lower)
        hi.append(np.inf)

    for j in range(J):  # job precedence
        for k in range(M - 1):
            add([(idx[(j, k + 1)], 1), (idx[(j, k)], -1)],
                proc[j, k])
    for pi, (a, b) in enumerate(pairs):  # disjunctive pairs
        y = n + 1 + pi
        # y = 1: a before b; y = 0: b before a.
        add([(idx[b], 1), (idx[a], -1), (y, -horizon)],
            proc[a] - horizon)
        add([(idx[a], 1), (idx[b], -1), (y, horizon)], proc[b])
    for j in range(J):  # makespan covers every job
        add([(cmax_var, 1), (idx[(j, M - 1)], -1)], proc[j, M - 1])
    res = milp(c, integrality=integrality, bounds=bounds,
               constraints=LinearConstraint(np.array(rows), lo, hi))
    assert res.success, res.message
    return float(res.fun)


def dispatch(rule, proc):
    """Non-delay dispatching simulation; returns (Cmax, comp)."""
    nxt = [0] * J
    job_ready = [0.0] * J
    mach_busy = [0.0] * M
    start = {}
    t, scheduled = 0.0, 0
    while scheduled < J * M:
        cand = [j for j in range(J)
                if nxt[j] < M and job_ready[j] <= t
                and mach_busy[int(ROUTE[j, nxt[j]]) - 1] <= t]
        if not cand:
            t = min(max(job_ready[j],
                        mach_busy[int(ROUTE[j, nxt[j]]) - 1])
                    for j in range(J) if nxt[j] < M
                    if max(job_ready[j],
                           mach_busy[int(ROUTE[j, nxt[j]]) - 1]) > t)
            continue
        by_machine = {}
        for j in cand:
            by_machine.setdefault(int(ROUTE[j, nxt[j]]) - 1,
                                  []).append(j)
        for m, js in by_machine.items():
            def key(j):
                k = nxt[j]
                return {"SPT": (proc[j, k], j),
                        "LPT": (-proc[j, k], j),
                        "MWKR": (-proc[j, k:].sum(), j),
                        "MOR": (-(M - k), j),
                        "EDD": (DUE[j], j),
                        "FIFO": (job_ready[j], j)}[rule]
            j = min(js, key=key)
            k = nxt[j]
            start[(j, k)] = t
            job_ready[j] = t + proc[j, k]
            mach_busy[m] = t + proc[j, k]
            nxt[j] += 1
            scheduled += 1
    comp = np.array([start[(j, M - 1)] + proc[j, M - 1]
                     for j in range(J)])
    return float(comp.max()), comp


def check_feasible(orders, start, proc):
    """Precedence, no machine overlap, orders match starts."""
    for j in range(J):
        for k in range(M - 1):
            assert start[(j, k + 1)] >= start[(j, k)] + proc[j, k]
    for m in range(M):
        ops = sorted(((start[(j, int(np.where(ROUTE[j] == m + 1)[0][0]))],
                       j) for j in range(J)))
        assert [j for _, j in ops] == list(orders[m])
        for (s1, j1), (s2, _j2) in zip(ops, ops[1:]):
            k1 = int(np.where(ROUTE[j1] == m + 1)[0][0])
            assert s2 >= s1 + proc[j1, k1]


def slack_times(orders, start, proc, cmax):
    """Total slack per operation, backward pass."""
    preds = arcs(orders)
    succ = {n: [] for n in preds}
    for n, ps in preds.items():
        for p in ps:
            succ[p].append(n)
    latest = {n: cmax - proc[n] for n in preds}
    for _ in range(J * M):
        for n in latest:
            for s in succ[n]:
                latest[n] = min(latest[n], latest[s] - proc[n])
    return np.array([[latest[(j, k)] - start[(j, k)]
                      for k in range(M)] for j in range(J)])


def main():
    with open(os.path.join(HERE, "jssp.m")) as fh:
        source = fh.read()
    route_m, p_m, due_m = parse_m_data(source)
    assert np.array_equal(route_m, ROUTE)
    assert np.array_equal(p_m, P) and np.array_equal(due_m, DUE)
    for j in range(J):  # every route visits each machine once
        assert sorted(ROUTE[j]) == [1, 2, 3]

    loads = np.array([sum(P[j, int(np.where(ROUTE[j] == m + 1)[0][0])]
                          for j in range(J)) for m in range(M)])
    lb_job = float(P.sum(axis=1).max())
    lb_mach = float(loads.max())
    lb = max(lb_job, lb_mach)

    best, n_feas, optimal = brute_force(P)
    assert math.isclose(milp_optimum(P), best, abs_tol=1e-6)
    # Lexicographically smallest optimal orders (as in the .m).
    best_orders = min(optimal)
    cmax_dec, start = decode(best_orders, P)
    assert cmax_dec == best
    check_feasible(best_orders, start, P)
    starts = np.array([[start[(j, k)] for k in range(M)]
                       for j in range(J)])
    comp_best = starts[:, M - 1] + P[:, M - 1]
    tard_best = np.maximum(comp_best - DUE, 0)
    slack = slack_times(best_orders, start, P, best)
    n_critical = int((slack == 0).sum())

    rule_rows = []
    for rule in RULES:
        cmax_r, comp_r = dispatch(rule, P)
        rule_rows.append((rule, cmax_r, comp_r,
                          float(np.maximum(comp_r - DUE, 0).sum()),
                          float(comp_r.mean())))

    # What-if: job 1 operation 2 (machine 3), 9 h -> 11 h.
    p2 = P.copy()
    p2[0, 1] = 11
    best2, n_feas2, optimal2 = brute_force(p2)
    assert math.isclose(milp_optimum(p2), best2, abs_tol=1e-6)
    assert n_feas2 == n_feas  # feasibility ignores durations
    cmax_mwkr2, _ = dispatch("MWKR", p2)

    # The instance claims.
    assert (lb_job, lb_mach, lb) == (21, 23, 23)
    assert best == 26 and n_feas == 1860 and len(optimal) == 2
    assert [r[1] for r in rule_rows] == [29, 26, 26, 27, 36, 27]
    assert [r[3] for r in rule_rows] == [9, 20, 20, 12, 10, 12]
    assert tard_best.sum() == 20
    assert tard_best.sum() == max(r[3] for r in rule_rows)
    assert n_critical == 7
    assert slack[0, 1] == 0  # the what-if operation is critical
    assert best2 == 28 and len(optimal2) == 2
    assert cmax_mwkr2 == best2

    expected = [("jobs", J, True), ("machines", M, True)]
    for j in range(J):
        for k in range(M):
            expected.append((f"job {j + 1} route[{k + 1}]",
                             int(ROUTE[j, k]), True))
        for k in range(M):
            expected.append((f"job {j + 1} p[{k + 1}]",
                             float(P[j, k]), True))
        expected += [(f"job {j + 1} due", float(DUE[j]), True),
                     (f"job {j + 1} total work",
                      float(P[j].sum()), True)]
    for m in range(M):
        expected.append((f"machine {m + 1} load",
                         float(loads[m]), True))
    expected += [("job lower bound", lb_job, True),
                 ("machine lower bound", lb_mach, True),
                 ("lower bound", lb, True)]
    for i, (rule, cmax_r, comp_r, tard_r, flow_r) in \
            enumerate(rule_rows):
        expected += [(f"{rule} index", i + 1, True),
                     (f"{rule} makespan", cmax_r, True),
                     (f"{rule} gap %",
                      100 * (cmax_r - best) / best, False),
                     (f"{rule} total tardiness", tard_r, True),
                     (f"{rule} mean flow", flow_r, False)]
        for j in range(J):
            expected.append((f"{rule} completion job {j + 1}",
                             float(comp_r[j]), True))
    expected += [
        ("order triples examined", 24 ** 3, True),
        ("feasible triples", n_feas, True),
        ("feasible %", 100 * n_feas / 24 ** 3, False),
        ("optimal triples", len(optimal), True),
        ("optimal makespan", best, True),
        ("optimum above LB %", 100 * (best - lb) / lb, False),
    ]
    for m in range(M):
        for i in range(J):
            expected.append((f"machine {m + 1} order[{i + 1}]",
                             int(best_orders[m][i]) + 1, True))
    for j in range(J):
        for k in range(M):
            expected.append((f"start job {j + 1} op {k + 1}",
                             float(starts[j, k]), True))
    for j in range(J):
        expected.append((f"completion job {j + 1}",
                         float(comp_best[j]), True))
    for j in range(J):
        expected.append((f"tardiness job {j + 1}",
                         float(tard_best[j]), True))
    expected += [("total tardiness", float(tard_best.sum()), True),
                 ("mean flow", float(comp_best.mean()), False)]
    for m in range(M):
        expected.append((f"machine {m + 1} idle",
                         float(best - loads[m]), True))
    for m in range(M):
        expected.append((f"machine {m + 1} utilisation",
                         float(loads[m] / best), False))
    for j in range(J):
        for k in range(M):
            expected.append((f"slack job {j + 1} op {k + 1}",
                             float(slack[j, k]), True))
    expected += [
        ("critical operations", n_critical, True),
        ("what-if old p", float(P[0, 1]), True),
        ("what-if new p", float(p2[0, 1]), True),
        ("what-if optimal makespan", best2, True),
        ("what-if increase", best2 - best, True),
        ("what-if increase %", 100 * (best2 - best) / best, False),
        ("what-if MWKR makespan", cmax_mwkr2, True),
        ("what-if MWKR gap %",
         100 * (cmax_mwkr2 - best2) / best2, False),
        ("what-if optimal triples", len(optimal2), True),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                           len(expected))
    print(f"{'#':>3}  {'quantity':<38} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<38} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    gaps = ", ".join(f"{r[0]} {100 * (r[1] - best) / best:.2f}%"
                     for r in rule_rows)
    print(f"PASS {len(expected)}/{len(expected)}: printed values "
          f"match the independent recomputation (optimum by "
          f"brute-force Kahn decode of all 13824 machine-order "
          f"triples and by disjunctive MILP/HiGHS, base and "
          f"what-if; reported schedule checked feasible: "
          f"precedence, no machine overlap, orders consistent "
          f"with starts; integers exact, other values rel. "
          f"tol. 1e-6).")
    print(f"Optimum Cmax {best:.6g} h (LB {lb:.6g}, "
          f"{100 * (best - lb) / lb:.2f}% above), "
          f"{n_feas}/13824 feasible triples, {len(optimal)} "
          f"optimal; orders " +
          "; ".join("M%d: %s" % (m + 1, "-".join(
              str(j + 1) for j in best_orders[m]))
              for m in range(M)) +
          f"; rule gaps {gaps}; total tardiness at the "
          f"makespan optimum {tard_best.sum():.6g} h (worst of "
          f"the seven schedules, SPT best at 9 h); "
          f"{n_critical}/12 operations critical; what-if "
          f"9->11 h on the critical operation raises the "
          f"optimum to {best2:.6g} h, MWKR still optimal.")


if __name__ == "__main__":
    main()
