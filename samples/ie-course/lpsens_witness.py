#!/usr/bin/env python3
"""Independent witness for lpsens.m (LP sensitivity).

The instance (profit vector c, resource matrix A,
availabilities b, market prices p) is parsed out of
lpsens.m and cross-checked against the constants below,
so script and witness cannot silently disagree about
the data. Everything else is recomputed here from the
definitions in the .m header, by routes independent of
Taraz's lpsens builtin (which uses auxiliary LPs):

  * the optimum by scipy.optimize.linprog (HiGHS);
  * shadow prices three ways that must agree: HiGHS
    inequality marginals, the dual LP solved directly
    (min b'y s.t. A'y >= c, y >= 0), and c_B B^-1 from
    the optimal basis;
  * allowable b- and c-ranges by the textbook basis
    ratio tests on that basis (B = columns of [A | I]
    for the positive products and positive slacks;
    nondegeneracy is asserted, so the basis is the
    unique optimal basis and basis ranges are exact,
    not one arbitrary choice among degenerate bases);
  * every what-if by a fresh HiGHS re-solve.

Endpoint behaviour is also asserted parametrically: at
each finite b-range endpoint the re-solved optimum
still equals the shadow-price prediction, and just
past an upper endpoint the marginal profit per extra
unit drops strictly below the shadow price (the basis
really does change there). The .m script is run
through Taraz (mr.run_source); every printed number is
compared, integers exactly, the rest to 1e-6 relative
(the script prints %.10g; infinities must match sign).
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

# Expected raw data, cross-checked against lpsens.m.
C = np.array([50.0, 40.0, 35.0, 25.0])
A = np.array([[2, 1, 3, 1], [1, 3, 1, 2],
              [3, 2, 1, 1], [1, 1, 2, 3]], dtype=float)
B = np.array([120.0, 100.0, 110.0, 90.0])
P = np.array([5.0, 5.0, 12.0, 1.0])
RES = ["labour", "machine", "raw material", "warehouse"]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def col(name):
        body = re.search(rf"\b{name}\s*=\s*\[([0-9; ]+)\];",
                         code).group(1)
        return np.array([float(v) for v in
                         body.replace(";", " ").split()])

    body = re.search(r"\bA\s*=\s*\[([0-9; ]+)\];",
                     code).group(1)
    rows = [[float(v) for v in row.split()]
            for row in body.split(";")]
    return col("c"), np.array(rows), col("b"), col("p")


def solve(c, b):
    """max c'x s.t. A x <= b, x >= 0, via HiGHS."""
    res = linprog(-c, A_ub=A, b_ub=b,
                  bounds=[(0, None)] * len(c), method="highs")
    assert res.success, res.message
    return res


def basis_ranges(c, b, x, slack):
    """Textbook ratio tests on the optimal basis.

    Standard form variables z = (x, s), E z = b with
    E = [A | I], extended costs (c, 0). The basis is
    the positive products plus positive slacks.
    Returns (shadow, reduced, b_ranges, c_ranges).
    """
    n, m = len(c), len(b)
    E = np.hstack([A, np.eye(m)])
    c_ext = np.concatenate([c, np.zeros(m)])
    basis = [j for j in range(n) if x[j] > 1e-9] + \
            [n + i for i in range(m) if slack[i] > 1e-9]
    assert len(basis) == m, basis
    Binv = np.linalg.inv(E[:, basis])
    x_B = Binv @ b
    # Nondegeneracy: every basic variable strictly
    # positive, so this basis is forced.
    assert np.all(x_B > 1e-9), x_B
    shadow = c_ext[basis] @ Binv
    rc_ext = c_ext - shadow @ E
    nonbasic = [k for k in range(n + m) if k not in basis]
    # Strict complementarity: nonbasic reduced costs
    # strictly negative (maximisation), so the optimal
    # basis and shadow prices are unique.
    assert np.all(rc_ext[nonbasic] < -1e-9), rc_ext
    reduced = rc_ext[:n].copy()
    reduced[np.abs(reduced) < 1e-12] = 0.0

    # b-ranges: x_B + delta * Binv[:, i] >= 0.
    b_ranges = np.zeros((m, 2))
    for i in range(m):
        lo, hi = -math.inf, math.inf
        for r in range(m):
            d = Binv[r, i]
            if d > 1e-12:
                lo = max(lo, -x_B[r] / d)
            elif d < -1e-12:
                hi = min(hi, -x_B[r] / d)
        b_ranges[i] = [b[i] + lo, b[i] + hi]

    # c-ranges: current x stays optimal while every
    # nonbasic reduced cost stays <= 0.
    c_ranges = np.zeros((n, 2))
    for j in range(n):
        if j not in basis:
            # rc_j + delta <= 0, no lower bound.
            c_ranges[j] = [-math.inf, c[j] - rc_ext[j]]
            continue
        r = basis.index(j)
        # y(delta) = shadow + delta * Binv[r, :], so
        # rc_k(delta) = rc_k - delta * (Binv[r,:] @ E[:,k])
        # must stay <= 0 for every nonbasic k.
        lo, hi = -math.inf, math.inf
        for k in nonbasic:
            g = Binv[r, :] @ E[:, k]
            if g > 1e-12:        # delta >= rc_k / g
                lo = max(lo, rc_ext[k] / g)
            elif g < -1e-12:     # delta <= rc_k / g
                hi = min(hi, rc_ext[k] / g)
        c_ranges[j] = [c[j] + lo, c[j] + hi]
    return shadow, reduced, b_ranges, c_ranges


def main():
    with open(os.path.join(HERE, "lpsens.m")) as fh:
        source = fh.read()
    c_m, A_m, b_m, p_m = parse_m_data(source)
    assert np.array_equal(c_m, C) and np.array_equal(A_m, A)
    assert np.array_equal(b_m, B) and np.array_equal(p_m, P)
    c, b, p = C, B, P
    n, m = len(c), len(b)

    res = solve(c, b)
    x, fval = res.x, float(c @ res.x)
    slack = b - A @ x
    shadow, reduced, b_ranges, c_ranges = \
        basis_ranges(c, b, x, slack)

    # Shadow prices by two further independent routes.
    # HiGHS marginals are for min -c'x, hence the sign.
    assert np.allclose(shadow, -res.ineqlin.marginals,
                       atol=1e-9), (shadow, res.ineqlin.marginals)
    dual = linprog(b, A_ub=-A.T, b_ub=-c,
                   bounds=[(0, None)] * m, method="highs")
    assert dual.success
    assert np.allclose(shadow, dual.x, atol=1e-9)
    assert math.isclose(float(b @ dual.x), fval, rel_tol=1e-9)
    # Instance claims: three binding resources, warehouse
    # slack, product 4 excluded with a real shortfall.
    assert np.allclose(slack[:3], 0, atol=1e-9)
    assert slack[3] > 1 and x[3] == 0 and reduced[3] < -0.29
    assert shadow[3] == 0 and np.all(shadow[:3] > 0)

    # Parametric endpoint checks: prediction holds AT
    # each finite endpoint, marginal value drops past
    # each finite upper endpoint.
    for i in range(m):
        for end in b_ranges[i]:
            if math.isfinite(end):
                bb = b.copy()
                bb[i] = end
                f_end = float(c @ solve(c, bb).x)
                assert math.isclose(
                    f_end, fval + shadow[i] * (end - b[i]),
                    rel_tol=1e-7, abs_tol=1e-7), (i, end)
        hi = b_ranges[i, 1]
        if math.isfinite(hi) and shadow[i] > 0:
            bb = b.copy()
            bb[i] = hi + 1.0
            gain = float(c @ solve(c, bb).x) - \
                (fval + shadow[i] * (hi - b[i]))
            assert gain < shadow[i] - 1e-6, (i, gain)

    expected = []   # (label, value, exact?)

    def add(label, value, exact=False):
        expected.append((label, float(value), exact))

    add("n products", n, True)
    add("m resources", m, True)
    for j in range(n):
        add(f"c({j + 1})", c[j], True)
    for i in range(m):
        for j in range(n):
            add(f"A({i + 1},{j + 1})", A[i, j], True)
    for i in range(m):
        add(f"b({i + 1}) {RES[i]}", b[i], True)
    for j in range(n):
        add(f"optimal x({j + 1})", x[j])
    add("optimal profit", fval)
    for i in range(m):
        add(f"slack {RES[i]}", slack[i])
    for i in range(m):
        add(f"utilisation % {RES[i]}",
            100 * (A[i] @ x) / b[i])
    for i in range(m):
        add(f"shadow price {RES[i]}", shadow[i])
    add("sum b*shadow (dual objective)", b @ shadow)
    add("strong-duality gap", b @ shadow - fval)
    for i in range(m):
        add(f"shadow*slack {RES[i]}", shadow[i] * slack[i])
    for i in range(m):
        add(f"b-range low {RES[i]}", b_ranges[i, 0])
        add(f"b-range high {RES[i]}", b_ranges[i, 1])
        add(f"allowable decrease {RES[i]}",
            b[i] - b_ranges[i, 0])
        add(f"allowable increase {RES[i]}",
            b_ranges[i, 1] - b[i])
    for j in range(n):
        add(f"reduced cost product {j + 1}", reduced[j])
        add(f"c-range low product {j + 1}", c_ranges[j, 0])
        add(f"c-range high product {j + 1}", c_ranges[j, 1])
        add(f"c allowable decrease product {j + 1}",
            c[j] - c_ranges[j, 0])
        add(f"c allowable increase product {j + 1}",
            c_ranges[j, 1] - c[j])
    for i in range(m):
        add(f"market price {RES[i]}", p[i], True)
        add(f"shadow - price {RES[i]}", shadow[i] - p[i])
        add(f"buy flag {RES[i]}", shadow[i] > p[i], True)

    def what_if_b(label, i, delta):
        bb = b.copy()
        bb[i] += delta
        x_new = solve(c, bb).x
        f_new = float(c @ x_new)
        pred = fval + delta * shadow[i]
        add(f"{label} delta", delta, True)
        add(f"{label} predicted profit", pred)
        for j in range(n):
            add(f"{label} re-solved x({j + 1})", x_new[j])
        add(f"{label} re-solved profit", f_new)
        add(f"{label} actual gain", f_new - fval)
        add(f"{label} predicted gain", delta * shadow[i])
        add(f"{label} prediction error", f_new - pred)
        return f_new, pred

    # (2) inside the range: prediction exact.
    f2, pred2 = what_if_b("labour +10", 0, 10)
    assert 10 < b_ranges[0, 1] - b[0]
    assert math.isclose(f2, pred2, rel_tol=1e-9)
    # (3) beyond the range: prediction overshoots.
    f3, pred3 = what_if_b("raw material +100", 2, 100)
    assert 100 > b_ranges[2, 1] - b[2]
    assert f3 < pred3 - 100

    # (4) product 4 profit past its c-range top.
    c_new = c.copy()
    c_new[3] = 26.0
    assert c_new[3] > c_ranges[3, 1]
    x4 = solve(c_new, b).x
    assert x4[3] > 0
    add("product 4 new profit coeff", 26, True)
    add("product 4 c-range high", c_ranges[3, 1])
    for j in range(n):
        add(f"c4=26 re-solved x({j + 1})", x4[j])
    add("c4=26 profit at new c", c_new @ x4)
    add("c4=26 mix priced at old c", c @ x4)
    add("c4=26 gain over old optimum", c_new @ x4 - fval)

    # (5) 100% rule simultaneous change.
    delta5 = np.array([6.0, -10.0, 20.0, 0.0])
    frac5 = np.array([
        delta5[0] / (b_ranges[0, 1] - b[0]),
        -delta5[1] / (b[1] - b_ranges[1, 0]),
        delta5[2] / (b_ranges[2, 1] - b[2])])
    assert frac5.sum() < 1
    x5 = solve(c, b + delta5).x
    f5 = float(c @ x5)
    pred5 = fval + float(delta5 @ shadow)
    assert math.isclose(f5, pred5, rel_tol=1e-9)
    for i in range(m):
        add(f"100% rule delta {RES[i]}", delta5[i], True)
    for i in range(3):
        add(f"100% rule fraction {RES[i]}", frac5[i])
    add("100% rule fraction sum", frac5.sum())
    add("100% rule predicted profit", pred5)
    for j in range(n):
        add(f"100% rule re-solved x({j + 1})", x5[j])
    add("100% rule re-solved profit", f5)
    add("100% rule prediction error", f5 - pred5)

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), \
        (len(printed), len(expected))

    print(f"{'#':>3}  {'quantity':<42} {'Taraz (.m)':>14} "
          f"{'independent':>14}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<42} {got:>14.10g} "
              f"{want:>14.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(optimum and what-ifs by HiGHS re-solve; shadow "
          f"prices by HiGHS marginals, direct dual LP and "
          f"c_B B^-1, all agreeing; b/c ranges by textbook "
          f"basis ratio tests on the asserted-nondegenerate "
          f"optimal basis, endpoints verified parametrically; "
          f"integers exact, other values rel. tol. 1e-6).")
    print(f"Optimum x={np.round(x, 6).tolist()} "
          f"profit={fval:.10g}; shadow="
          f"{np.round(shadow, 6).tolist()}; "
          f"reduced={np.round(reduced, 6).tolist()}.")
    print("b-ranges: " + "; ".join(
        f"{RES[i]} [{b_ranges[i, 0]:.10g}, "
        f"{b_ranges[i, 1]:.10g}]" for i in range(m)) + ".")
    print("c-ranges: " + "; ".join(
        f"product {j + 1} [{c_ranges[j, 0]:.10g}, "
        f"{c_ranges[j, 1]:.10g}]" for j in range(n)) + ".")


if __name__ == "__main__":
    main()
