#!/usr/bin/env python3
"""Independent witness for mop.m (epsilon-constraint MOP).

The instance (objective vectors cP/cE/cQ, resource
matrix A, capacities b, demand floor, grid size G) is
parsed out of mop.m and cross-checked against the
constants below, so script and witness cannot silently
disagree about the data. Every printed number is then
recomputed from the raw data independently of the .m
script, with SciPy linprog (HiGHS) on matrices built in
this file:

  * the payoff table: each objective optimised alone
    (profit max, emission min, quality max) over
    A x <= b, sum(x) >= demand, x >= 0, all three
    objective values recorded per optimum; utopia and
    the payoff-table nadir from its columns;
  * the epsilon-constraint sweep on the same G-by-G
    grid (max profit s.t. emission <= epsE and
    quality >= epsQ), counting feasible cells, dropping
    duplicate objective vectors, and filtering to the
    non-dominated set among the computed points;
  * the compromise point: smallest normalised Euclidean
    distance to utopia over the frontier.

Certificates are also checked on the numbers mop.m
actually printed, not only on the recomputation: every
printed frontier x must be feasible (resources, demand
floor, nonnegativity, its own epsilon bounds), its
printed objectives must equal C x, no printed frontier
point may dominate another, its printed distance must
equal the recomputed normalised distance, and the
printed compromise must be the argmin of those
distances. The .m script is run through Taraz
(mr.run_source); every printed number is compared,
integers and raw data exactly, the rest to 1e-6
relative (the script prints %.10g).
"""
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against mop.m.
CP = np.array([55, 38, 30, 22], dtype=float)
CE = np.array([9, 4, 6, 1], dtype=float)
CQ = np.array([1, 4, 10, 2], dtype=float)
A_DATA = np.array([[2, 1, 3, 1], [1, 3, 1, 2],
                   [3, 2, 1, 1], [1, 1, 2, 3]], dtype=float)
B_DATA = np.array([120, 100, 110, 90], dtype=float)
N, M, G, DEMAND = 4, 4, 6, 45.0
C = np.vstack([CP, CE, CQ])          # objective rows
SGN = np.array([-1.0, 1.0, -1.0])    # minimise SGN[k]*C[k]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def vector(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return np.array([float(v) for v in
                         body.replace(";", " ").split()])

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return np.array([[float(v) for v in row.split()]
                         for row in body.split(";")
                         if row.split()])

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([0-9.]+);",
                               code).group(1))

    return (vector("cP"), vector("cE"), vector("cQ"),
            matrix("A"), vector("b"),
            scalar("demand"), scalar("G"))


def solve(c, a_ub, b_ub):
    r = linprog(c, A_ub=a_ub, b_ub=b_ub,
                bounds=[(0, None)] * N, method="highs")
    return r


def dominates(p, q):
    """Objective vector p dominates q (profit/quality
    max, emission min), same tolerances as mop.m."""
    at_least = True
    strict = False
    for r in range(3):
        if SGN[r] < 0:
            if p[r] < q[r] - 1e-9:
                at_least = False
            if p[r] > q[r] + 1e-7:
                strict = True
        else:
            if p[r] > q[r] + 1e-9:
                at_least = False
            if p[r] < q[r] - 1e-7:
                strict = True
    return at_least and strict


def main():
    with open(os.path.join(HERE, "mop.m")) as fh:
        source = fh.read()
    cp, ce, cq, a_m, b_m, demand, g = parse_m_data(source)
    assert np.array_equal(cp, CP)
    assert np.array_equal(ce, CE)
    assert np.array_equal(cq, CQ)
    assert np.array_equal(a_m, A_DATA)
    assert np.array_equal(b_m, B_DATA)
    assert demand == DEMAND and g == G

    a_all = np.vstack([A_DATA, -np.ones(N)])
    b_all = np.concatenate([B_DATA, [-DEMAND]])

    # Payoff table from the individual optima.
    pay_x = np.zeros((3, N))
    pay_obj = np.zeros((3, 3))
    for k in range(3):
        r = solve(SGN[k] * C[k], a_all, b_all)
        assert r.success, (k, r.message)
        pay_x[k] = r.x
        pay_obj[k] = C @ r.x
    utopia = np.array([pay_obj[:, 0].max(),
                       pay_obj[:, 1].min(),
                       pay_obj[:, 2].max()])
    nadir = np.array([pay_obj[:, 0].min(),
                      pay_obj[:, 1].max(),
                      pay_obj[:, 2].min()])
    # Instance claims the .m header makes: the objectives
    # conflict, so utopia is attained by no payoff row,
    # and each individual optimum is a distinct plan.
    for k in range(3):
        assert not np.allclose(pay_obj[k], utopia, atol=1e-9)
    assert len({tuple(np.round(pay_x[k], 9))
                for k in range(3)}) == 3

    # Epsilon-constraint sweep over the payoff ranges.
    eps_e = np.array([utopia[1] + i * (nadir[1] - utopia[1])
                      / (G - 1) for i in range(G)])
    eps_q = np.array([nadir[2] + i * (utopia[2] - nadir[2])
                      / (G - 1) for i in range(G)])
    cand_eps, cand_x, cand_obj = [], [], []
    n_feasible = 0
    for e in eps_e:
        for q in eps_q:
            r = solve(-CP,
                      np.vstack([a_all, CE, -CQ]),
                      np.concatenate([b_all, [e, -q]]))
            if not r.success:
                continue
            n_feasible += 1
            obj = C @ r.x
            if any(np.all(np.abs(o - obj) <= 1e-6)
                   for o in cand_obj):
                continue
            cand_eps.append((e, q))
            cand_x.append(r.x)
            cand_obj.append(obj)
    n_unique = len(cand_obj)
    keep = [t for t in range(n_unique)
            if not any(dominates(cand_obj[s], cand_obj[t])
                       for s in range(n_unique) if s != t)]
    front_eps = [cand_eps[t] for t in keep]
    front_x = [cand_x[t] for t in keep]
    front_obj = [cand_obj[t] for t in keep]
    n_front = len(keep)

    # Normalised distance to utopia; compromise = argmin.
    span = np.abs(nadir - utopia)
    dist = np.array([np.linalg.norm((o - utopia) / span)
                     for o in front_obj])
    best = int(np.argmin(dist))
    # The compromise is interior: not an individual
    # optimum of any single objective.
    for k in range(3):
        assert not np.allclose(front_obj[best], pay_obj[k],
                               atol=1e-6)

    expected = []   # (label, value, exact?)

    def add(label, value, exact=False):
        expected.append((label, float(value), exact))

    add("n products", N, True)
    add("m resources", M, True)
    add("G grid", G, True)
    add("demand", DEMAND, True)
    for j in range(N):
        add(f"cP({j + 1})", CP[j], True)
    for j in range(N):
        add(f"cE({j + 1})", CE[j], True)
    for j in range(N):
        add(f"cQ({j + 1})", CQ[j], True)
    for i in range(M):
        for j in range(N):
            add(f"A({i + 1},{j + 1})", A_DATA[i, j], True)
    for i in range(M):
        add(f"b({i + 1})", B_DATA[i], True)
    names = ["profit", "emission", "quality"]
    for k in range(3):
        for j in range(N):
            add(f"payoff {names[k]} x({j + 1})", pay_x[k, j])
        for r in range(3):
            add(f"payoff {names[k]} obj({r + 1})",
                pay_obj[k, r])
    for r in range(3):
        add(f"utopia({r + 1})", utopia[r])
    for r in range(3):
        add(f"nadir({r + 1})", nadir[r])
    for i in range(G):
        add(f"epsE grid({i + 1})", eps_e[i])
    for i in range(G):
        add(f"epsQ grid({i + 1})", eps_q[i])
    add("grid cells", G * G, True)
    add("feasible cells", n_feasible, True)
    add("unique objective vectors", n_unique, True)
    add("non-dominated points", n_front, True)
    for t in range(n_front):
        add(f"frontier {t + 1} epsE", front_eps[t][0])
        add(f"frontier {t + 1} epsQ", front_eps[t][1])
        for j in range(N):
            add(f"frontier {t + 1} x({j + 1})", front_x[t][j])
        for r in range(3):
            add(f"frontier {t + 1} obj({r + 1})",
                front_obj[t][r])
        add(f"frontier {t + 1} distance", dist[t])
    add("compromise index", best + 1, True)
    for j in range(N):
        add(f"compromise x({j + 1})", front_x[best][j])
    for r in range(3):
        add(f"compromise obj({r + 1})", front_obj[best][r])
    add("compromise distance", dist[best])
    for r in range(3):
        add(f"compromise deviation({r + 1})",
            (front_obj[best][r] - utopia[r]) / span[r])
    use = A_DATA @ front_x[best]
    for i in range(M):
        add(f"compromise resource use({i + 1})", use[i])
    for i in range(M):
        add(f"compromise resource slack({i + 1})",
            B_DATA[i] - use[i])
    add("compromise total units", front_x[best].sum())

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), \
        (len(printed), len(expected))

    print(f"{'#':>3}  {'quantity':<34} {'Taraz (.m)':>14} "
          f"{'independent':>14}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<34} {got:>14.10g} "
              f"{want:>14.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    # Certificates on the printed frontier itself: slice
    # it back out of the printed stream (offsets follow
    # the print order documented in mop.m) and verify
    # feasibility, objective consistency, pairwise
    # non-domination, distances and the compromise pick.
    base = 4 + 3 * N + M * N + M + 3 * (N + 3) + 6 + 2 * G + 4
    p_eps, p_x, p_obj, p_dist = [], [], [], []
    for t in range(n_front):
        row = printed[base + 10 * t: base + 10 * t + 10]
        p_eps.append((row[0], row[1]))
        p_x.append(np.array(row[2:2 + N]))
        p_obj.append(np.array(row[2 + N:5 + N]))
        p_dist.append(row[5 + N])
    for t in range(n_front):
        x = p_x[t]
        assert np.all(x >= -1e-9), t
        assert np.all(A_DATA @ x <= B_DATA + 1e-6), t
        assert x.sum() >= DEMAND - 1e-6, t
        assert CE @ x <= p_eps[t][0] + 1e-6, t
        assert CQ @ x >= p_eps[t][1] - 1e-6, t
        assert np.allclose(C @ x, p_obj[t],
                           rtol=1e-6, atol=1e-6), t
        assert math.isclose(
            p_dist[t],
            float(np.linalg.norm((p_obj[t] - utopia) / span)),
            rel_tol=1e-6, abs_tol=1e-9), t
        for s in range(n_front):
            if s != t:
                assert not dominates(p_obj[s], p_obj[t]), \
                    (s, t)
    assert int(np.argmin(p_dist)) == best

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(payoff table, {G}x{G} epsilon-constraint "
          f"sweep, dominance filter and compromise pick "
          f"by SciPy HiGHS from the raw data; printed "
          f"frontier verified feasible, objective-"
          f"consistent and pairwise non-dominated; "
          f"integers and raw data exact, other values "
          f"rel. tol. 1e-6).")
    print(f"payoff rows (profit/emission/quality): "
          f"{np.round(pay_obj, 6).tolist()}; "
          f"utopia={np.round(utopia, 6).tolist()}; "
          f"nadir={np.round(nadir, 6).tolist()}.")
    print(f"grid {G * G} cells, {n_feasible} feasible, "
          f"{n_unique} unique, {n_front} non-dominated.")
    for t in range(n_front):
        print(f"frontier {t + 1}: eps=({front_eps[t][0]:.10g},"
              f" {front_eps[t][1]:.10g}) "
              f"x={np.round(front_x[t], 6).tolist()} "
              f"obj={np.round(front_obj[t], 6).tolist()} "
              f"dist={dist[t]:.10g}")
    print(f"compromise #{best + 1}: "
          f"x={np.round(front_x[best], 6).tolist()} "
          f"obj={np.round(front_obj[best], 6).tolist()} "
          f"dist={dist[best]:.10g} "
          f"deviations="
          f"{np.round((front_obj[best] - utopia) / span, 6).tolist()} "
          f"use={np.round(use, 6).tolist()} "
          f"slack={np.round(B_DATA - use, 6).tolist()} "
          f"units={front_x[best].sum():.10g}.")


if __name__ == "__main__":
    main()
