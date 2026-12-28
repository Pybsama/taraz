#!/usr/bin/env python3
"""Independent witness for lagrangian.m (Lagrangian
relaxation and subgradient optimisation for the
generalised assignment problem).

Independence: the subgradient method and the repair
heuristic are re-implemented here in pure Python
from the algorithm specification in the .m header
(reduced-cost assignment, ties to smallest machine;
Held-Wolfe-Crowder step, pi = 2 halving after 15
iterations without a new best bound; repair moves
chosen by smallest cost increase per unit freed,
ties by cost increase, job, target).  The exact
optimum and the LP-relaxation bound are recomputed
with SciPy/HiGHS (milp / linprog), a solver stack
the .m script's own intlinprog/linprog calls are
checked against, and every printed assignment is
certified feasible with cost equal to the claimed
value rather than required to match a particular
solver's choice among optima.  The LP matrix X is
certified entrywise in [0, 1] with column sums 1,
loads within capacity, and objective equal to the
HiGHS LP bound.  The Geoffrion claim is checked
numerically: best Lagrangian bound <= LP bound
<= integer optimum, with LP bound - best LB < 0.02.

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once from
the stream and compared with an independently
computed value (integers exact, the rest abs./rel.
tol. 1e-6; the script prints %.10g) or certified
as above where the quantity is not unique.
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

C_DATA = [[31, 16, 50, 57, 31, 39, 22, 55, 51, 30, 46, 25],
          [23, 17, 45, 49, 28, 37, 25, 50, 48, 34, 41, 25],
          [32, 19, 50, 55, 30, 42, 24, 52, 51, 36, 50, 23],
          [23, 10, 35, 40, 23, 32, 19, 34, 30, 25, 34, 19]]
A_DATA = [[11, 7, 15, 15, 4, 6, 6, 6, 10, 8, 9, 6],
          [15, 12, 11, 5, 5, 14, 7, 14, 13, 4, 9, 10],
          [9, 5, 12, 7, 8, 9, 7, 9, 14, 9, 12, 15],
          [6, 7, 10, 6, 12, 12, 12, 15, 9, 15, 15, 14]]
B_DATA = [43, 39, 48, 49]
M, N, N_ITER = 4, 12, 80


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [[int(v) for v in row.split()]
                for row in body.split(";")]

    def vector(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [int(v) for v in body.split()]

    assert matrix("C") == C_DATA
    assert matrix("A") == A_DATA
    assert vector("b") == B_DATA


def loads_of(assign, b_len=M):
    loads = [0] * b_len
    for j, i in enumerate(assign):
        loads[i] += A_DATA[i][j]
    return loads


def cost_of(assign):
    return sum(C_DATA[i][j] for j, i in enumerate(assign))


def repair(assign, b):
    rep = list(assign)
    for _ in range(100):
        loads = loads_of(rep)
        if all(loads[i] <= b[i] + 1e-9 for i in range(M)):
            return rep, cost_of(rep)
        best = None
        for i in range(M):
            if loads[i] <= b[i] + 1e-9:
                continue
            for j in range(N):
                if rep[j] != i:
                    continue
                for k in range(M):
                    if k == i:
                        continue
                    if loads[k] + A_DATA[k][j] <= b[k] + 1e-9:
                        delta = C_DATA[k][j] - C_DATA[i][j]
                        ratio = delta / A_DATA[i][j]
                        cand = (ratio, delta, j, k)
                        if best is None or _move_less(
                                cand, best):
                            best = cand
        if best is None:
            return None, -1
        rep[best[2]] = best[3]
    return None, -1


def _move_less(cand, best):
    if cand[0] < best[0] - 1e-12:
        return True
    if abs(cand[0] - best[0]) > 1e-12:
        return False
    if cand[1] < best[1] - 1e-12:
        return True
    if abs(cand[1] - best[1]) > 1e-12:
        return False
    return (cand[2], cand[3]) < (best[2], best[3])


def lagrangian_run(b):
    lam = [0.0] * M
    pi = 2.0
    best_lb = -math.inf
    best_lam = [0.0] * M
    best_iter = 0
    ub = math.inf
    best_assign = None
    last_improve = 0
    since = 0
    trace = []
    for it in range(1, N_ITER + 1):
        assign = []
        bound = -sum(lam[i] * b[i] for i in range(M))
        for j in range(N):
            vals = [C_DATA[i][j] + lam[i] * A_DATA[i][j]
                    for i in range(M)]
            best_i = 0
            for i in range(1, M):
                if vals[i] < vals[best_i] - 1e-12:
                    best_i = i
            assign.append(best_i)
            bound += vals[best_i]
        loads = loads_of(assign)
        g = [loads[i] - b[i] for i in range(M)]
        if bound > best_lb + 1e-9:
            best_lb = bound
            best_lam = list(lam)
            best_iter = it
            since = 0
        else:
            since += 1
        rep, rep_cost = repair(assign, b)
        if rep is not None and rep_cost < ub - 1e-12:
            ub = rep_cost
            best_assign = rep
            last_improve = it
        if since >= 15:
            pi /= 2
            since = 0
        step = pi * (ub - bound) / sum(v * v for v in g)
        trace.append({
            "lam": list(lam), "L": bound, "loads": loads,
            "g": g, "best_lb": best_lb, "rep": rep_cost,
            "ub": ub, "pi": pi, "step": step,
        })
        lam = [max(0.0, lam[i] + step * g[i])
               for i in range(M)]
    return {
        "best_lb": best_lb, "ub": ub,
        "best_assign": best_assign, "best_lam": best_lam,
        "best_iter": best_iter,
        "last_improve": last_improve, "trace": trace,
    }


def gap_constraints(b):
    a_eq = np.zeros((N, M * N))
    for j in range(N):
        for i in range(M):
            a_eq[j, i * N + j] = 1
    a_ub = np.zeros((M, M * N))
    for i in range(M):
        a_ub[i, i * N:(i + 1) * N] = A_DATA[i]
    return a_eq, a_ub


def exact_optimum(b):
    a_eq, a_ub = gap_constraints(b)
    c = np.array(C_DATA, dtype=float).flatten()
    res = milp(c, integrality=np.ones(M * N),
               bounds=Bounds(0, 1),
               constraints=[
                   LinearConstraint(a_eq, 1, 1),
                   LinearConstraint(a_ub, -np.inf, b)])
    assert res.success, res.message
    return res.fun


def lp_bound(b):
    a_eq, a_ub = gap_constraints(b)
    c = np.array(C_DATA, dtype=float).flatten()
    res = linprog(c, A_ub=a_ub, b_ub=b, A_eq=a_eq,
                  b_eq=np.ones(N), bounds=(0, 1),
                  method="highs")
    assert res.success, res.message
    return res.fun


def main():
    with open(os.path.join(HERE, "lagrangian.m")) as fh:
        source = fh.read()
    parse_m_data(source)
    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take():
        nonlocal cursor
        value = printed[cursor]
        cursor += 1
        return value

    def exact(got, want):
        nonlocal checks
        checks += 1
        assert got == want, (got, want, cursor)

    def close(got, want):
        nonlocal checks
        checks += 1
        assert abs(got - want) <= 1e-6 + 1e-6 * abs(want), \
            (got, want, cursor)

    def certify(cond, what):
        nonlocal checks
        checks += 1
        assert cond, (what, cursor)

    def take_assignment(b, want_cost):
        assign = []
        for _ in range(N):
            value = take()
            certify(value == int(value)
                    and 1 <= value <= M, "assignment range")
            assign.append(int(value) - 1)
        loads = loads_of(assign)
        assert all(loads[i] <= b[i] + 1e-9
                   for i in range(M)), "assignment feasible"
        assert abs(cost_of(assign) - want_cost) < 1e-9, \
            ("assignment cost", cost_of(assign), want_cost)
        return assign

    run = lagrangian_run(B_DATA)
    opt = exact_optimum(B_DATA)
    lp = lp_bound(B_DATA)

    exact(take(), M)
    exact(take(), N)
    for i in range(M):
        for j in range(N):
            exact(take(), C_DATA[i][j])
    for i in range(M):
        for j in range(N):
            exact(take(), A_DATA[i][j])
    for i in range(M):
        exact(take(), B_DATA[i])
    exact(take(), sum(B_DATA))
    for i in range(M):
        exact(take(), run["trace"][0]["loads"][i])
    close(take(), run["trace"][0]["L"])
    exact(take(), N_ITER)
    for row in run["trace"]:
        for i in range(M):
            close(take(), row["lam"][i])
        close(take(), row["L"])
        for i in range(M):
            exact(take(), row["loads"][i])
        for i in range(M):
            exact(take(), row["g"][i])
        close(take(), row["best_lb"])
        exact(take(), row["rep"])
        exact(take(), row["ub"])
        close(take(), row["pi"])
        close(take(), row["step"])
        # Weak duality at every iteration.
        assert row["L"] <= opt + 1e-9
        assert row["best_lb"] <= opt + 1e-6
        assert opt <= row["ub"] + 1e-6

    close(take(), run["best_lb"])
    for i in range(M):
        close(take(), run["best_lam"][i])
    exact(take(), run["best_iter"])
    exact(take(), run["ub"])
    exact(take(), run["last_improve"])
    best_assign = take_assignment(B_DATA, run["ub"])
    assert best_assign == run["best_assign"]
    best_loads = loads_of(best_assign)
    for i in range(M):
        exact(take(), best_loads[i])
    cost_per = [sum(C_DATA[i][j] for j in range(N)
                    if best_assign[j] == i)
                for i in range(M)]
    for i in range(M):
        exact(take(), cost_per[i])
    close(take(), run["ub"] - run["best_lb"])
    close(take(), 100 * (run["ub"] - run["best_lb"])
          / run["ub"])

    close(take(), opt)
    opt_assign = take_assignment(B_DATA, opt)
    opt_loads = loads_of(opt_assign)
    for i in range(M):
        exact(take(), opt_loads[i])

    close(take(), lp)
    x_rows = []
    for i in range(M):
        row = []
        for j in range(N):
            value = take()
            certify(-1e-9 <= value <= 1 + 1e-9, "LP x range")
            row.append(value)
        x_rows.append(row)
    for j in range(N):
        assert abs(sum(x_rows[i][j] for i in range(M))
                   - 1) < 1e-6, "LP column sum"
    lp_loads = [sum(A_DATA[i][j] * x_rows[i][j]
                    for j in range(N)) for i in range(M)]
    assert all(lp_loads[i] <= B_DATA[i] + 1e-6
               for i in range(M)), "LP loads feasible"
    lp_obj = sum(C_DATA[i][j] * x_rows[i][j]
                 for i in range(M) for j in range(N))
    assert abs(lp_obj - lp) < 1e-6, "LP objective"
    for i in range(M):
        close(take(), lp_loads[i])
    exact(take(), sum(1 for i in range(M) for j in range(N)
                      if 1e-9 < x_rows[i][j] < 1 - 1e-9))
    close(take(), opt - lp)
    close(take(), lp - run["best_lb"])
    assert run["best_lb"] <= lp + 1e-9 <= opt + 1e-9

    scen_b = [[43, 39, 48, 59],
              [math.floor(0.9 * v) for v in B_DATA],
              [43, 39, 48, 0],
              [math.floor(1.2 * v) for v in B_DATA]]
    scen = []
    for b in scen_b:
        s_run = lagrangian_run(b)
        s_opt = exact_optimum(b)
        scen.append((b, s_run, s_opt))
        for i in range(M):
            exact(take(), b[i])
        close(take(), s_run["best_lb"])
        exact(take(), s_run["ub"])
        s_assign = take_assignment(b, s_run["ub"])
        assert s_assign == s_run["best_assign"]
        close(take(), s_opt)
        take_assignment(b, s_opt)
        close(take(), 100 * (s_run["ub"] - s_run["best_lb"])
              / s_run["ub"])
        assert s_run["best_lb"] <= s_opt + 1e-9
        assert s_run["ub"] >= s_opt - 1e-9

    trace = run["trace"]
    flags = [
        abs(trace[0]["L"] - 324) < 1e-9
        and trace[0]["loads"][3] == 127
        and trace[0]["rep"] == 358,
        abs(run["best_lb"] - 352.3944033877687) < 1e-6
        and run["best_iter"] == 53 and run["ub"] == 355
        and run["last_improve"] == 2,
        all(trace[k + 1]["best_lb"]
            >= trace[k]["best_lb"] - 1e-12
            for k in range(N_ITER - 1))
        and all(trace[k + 1]["ub"] <= trace[k]["ub"]
                + 1e-12 for k in range(N_ITER - 1))
        and all(row["best_lb"] <= opt + 1e-9
                for row in trace),
        abs(opt - run["ub"]) < 1e-9
        and all(best_loads[i] <= B_DATA[i]
                for i in range(M))
        and abs(sum(cost_per) - run["ub"]) < 1e-9,
        run["best_lam"][0] == 0 and run["best_lam"][2] == 0
        and run["best_lam"][1] > 0
        and run["best_lam"][3] > 0.5,
        lp > run["best_lb"] and lp - run["best_lb"] < 0.02
        and opt - lp > 2.5,
        [round(s[2]) for s in scen] == [348, 361, 424, 352],
        scen[3][1]["ub"] == round(scen[3][2]) + 1
        and all(s[1]["best_lb"] <= s[2] + 1e-9
                for s in scen)
        and all(s[1]["ub"] >= s[2] - 1e-9 for s in scen),
    ]
    for want in flags:
        exact(take(), 1 if want else 0)
        assert want

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked independently (subgradient "
          f"method and repair heuristic re-implemented "
          f"in pure Python from the specification; "
          f"exact optimum and LP bound by SciPy/HiGHS "
          f"milp/linprog; printed assignments and LP "
          f"matrix certified feasible at the claimed "
          f"cost; weak duality L(lambda) <= optimum "
          f"<= UB asserted at all {N_ITER} iterations; "
          f"integers exact, other values tol. 1e-6).")
    print(f"Lagrangian trace: LB {trace[0]['L']:.6g} -> "
          f"best {run['best_lb']:.6f} at iteration "
          f"{run['best_iter']}, UB {run['ub']} found at "
          f"iteration {run['last_improve']}, certified "
          f"gap {100 * (run['ub'] - run['best_lb']) / run['ub']:.4f}%; "
          f"best lambda "
          f"{[round(v, 6) for v in run['best_lam']]}.")
    print(f"Optimum {opt:.6g} (assignment "
          f"{[i + 1 for i in opt_assign]}); LP bound "
          f"{lp:.6f}, only {lp - run['best_lb']:.6f} "
          f"above the best Lagrangian bound "
          f"(Geoffrion); scenario optima "
          f"{[round(s[2]) for s in scen]} with UBs "
          f"{[s[1]['ub'] for s in scen]}.")


if __name__ == "__main__":
    main()
