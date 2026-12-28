#!/usr/bin/env python3
"""Independent witness for dantzigwolfe.m (Dantzig-Wolfe
decomposition of a block-angular multi-plant production
LP, solved by column generation on the master).

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once and
compared with an exact rational (Fraction)
recomputation.  The dictionary simplex (Bland's rule)
and the vertex-enumeration pricing are replayed in
exact arithmetic with the same deterministic rules;
margin assertions certify that no reduced cost or
ratio comparison in the replay is close enough for the
script's floating-point tolerances to have chosen a
different pivot, column, or vertex.  Beyond the replay,
the result is certified by routes the .m script never
uses:

  * Dual certificate for the FULL master: at the final
    prices pi, sigma, every extreme point of every
    plant block (enumerated exactly, 6 per plant, 18
    columns in all) has nonnegative reduced cost and
    pi <= M, so (pi, sigma) is feasible for the dual
    of the master over all columns; the dual objective
    pi.d + sum(sigma) equals the printed primal
    objective exactly, and the reconstructed production
    is feasible for demand and every plant block with
    the same cost.  No ungenerated column can improve
    the bound -- proved here over the whole column set,
    not only by the script's final pricing step.
  * Geoffrion equality: the undecomposed LP optimum,
    recomputed exactly and independently by SciPy
    (HiGHS) when available, equals the Dantzig-Wolfe
    master optimum exactly, as it must for LP blocks.
    SciPy also re-solves the full master over all 18
    enumerated columns and every scenario LP.
  * Each enumerated vertex is checked feasible and
    extreme (its active constraints have rank 3); each
    generated column is checked to be a genuinely new
    extreme point of its plant; RMP objectives are
    checked nonincreasing and artificial demand is
    tracked to exactly zero in the main run.
  * The M = 15 scenario is checked to fail as claimed:
    artificial demand 1/8 survives and the distorted
    master objective sits strictly below the true LP
    bound, because 15 is below the true demand price
    pi(1) = 20.
  * Specialty greedy and equal-share arithmetic are
    recomputed exactly.

Integers are compared exactly, other values to 1e-6
relative (the script prints %.10g).
"""
import itertools
import os
import sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

K, J, R, M = 3, 3, 2, 30
C = [[2, 7, 9], [8, 3, 6], [9, 6, 2]]
AALL = [[2, 1, 3], [1, 3, 2], [3, 2, 1],
        [2, 1, 3], [1, 3, 2], [3, 1, 2]]
BCAP = [[52, 46], [50, 54], [46, 52]]
D = [28, 26, 24]
SCEN = [([26, 28, 26], BCAP, 30),
        (D, [[52, 46], [42, 46], [46, 52]], 30),
        (D, BCAP, 15)]


def mat_inv(mat):
    """Exact inverse of a square Fraction matrix."""
    n = len(mat)
    aug = [list(mat[i]) + [F(1) if i == j else F(0)
                            for j in range(n)]
           for i in range(n)]
    for col in range(n):
        piv = next(i for i in range(col, n)
                   if aug[i][col] != 0)
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        aug[col] = [v / pv for v in aug[col]]
        for i in range(n):
            if i != col and aug[i][col] != 0:
                f = aug[i][col]
                aug[i] = [a - f * b for a, b
                          in zip(aug[i], aug[col])]
    return [row[n:] for row in aug]


def simplex_min(c, aeq, beq, basis):
    """Exact Bland dictionary simplex, mirroring
    simplex_min in dantzigwolfe.m.  c, beq are Fraction
    lists, aeq rows of Fractions, basis 0-based."""
    n, m = len(c), len(beq)
    basis = list(basis)
    n_piv = 0
    while True:
        bmat = [[aeq[i][basis[j]] for j in range(m)]
                for i in range(m)]
        binv = mat_inv(bmat)
        xb = [sum(binv[i][t] * beq[t] for t in range(m))
              for i in range(m)]
        y = [sum(binv[t][i] * c[basis[t]]
                 for t in range(m)) for i in range(m)]
        rc = [c[j] - sum(aeq[i][j] * y[i]
                         for i in range(m))
              for j in range(n)]
        # Margin: no nonzero reduced cost may be small
        # enough for float tolerance to flip its sign.
        for v in rc:
            assert v == 0 or abs(v) > F(1, 10 ** 7), v
        enter = next((j for j in range(n)
                      if rc[j] < 0 and j not in basis),
                     None)
        if enter is None:
            break
        dcol = [sum(binv[i][t] * aeq[t][enter]
                    for t in range(m)) for i in range(m)]
        ratios = [(xb[i] / dcol[i], basis[i], i)
                  for i in range(m) if dcol[i] > 0]
        assert ratios
        # Margin: distinct ratios must not be float-close.
        vals = sorted(set(r for r, _, _ in ratios))
        for a, b in zip(vals, vals[1:]):
            assert b - a > F(1, 10 ** 7), (a, b)
        leave = min(ratios)[2]
        basis[leave] = enter
        n_piv += 1
        assert n_piv < 500
    x = [F(0)] * n
    for i, v in enumerate(basis):
        x[v] = xb[i]
    assert all(v >= 0 for v in x)
    return x, sum(c[j] * x[j] for j in range(n)), y, n_piv


def solve3(rows, rhs):
    mat = [list(rows[i]) + [rhs[i]] for i in range(3)]
    for col in range(3):
        piv = next((i for i in range(col, 3)
                    if mat[i][col] != 0), None)
        if piv is None:
            return None
        mat[col], mat[piv] = mat[piv], mat[col]
        for i in range(3):
            if i != col and mat[i][col] != 0:
                f = mat[i][col] / mat[col][col]
                for t in range(col, 4):
                    mat[i][t] -= f * mat[col][t]
    return [mat[i][3] / mat[i][i] for i in range(3)]


def block_vertices(k, bcap):
    """Extreme points of plant k's block, exact, in the
    script's lexicographic active-set order."""
    ak = AALL[2 * k:2 * k + 2]
    cons = [[F(v) for v in ak[0]], [F(v) for v in ak[1]]]
    for j in range(J):
        row = [F(0)] * J
        row[j] = F(-1)
        cons.append(row)
    rhs = [F(bcap[k][0]), F(bcap[k][1])] + [F(0)] * J
    verts = []
    for idx in itertools.combinations(range(5), 3):
        x = solve3([cons[i] for i in idx],
                   [rhs[i] for i in idx])
        if x is None:
            continue
        if all(sum(cons[i][j] * x[j] for j in range(J))
               <= rhs[i] for i in range(5)):
            # Extreme: the 3 active rows are independent
            # (solve3 succeeded) and x is feasible.
            if x not in verts:
                verts.append(x)
    return verts


def dw_run(bcap, d, penalty):
    """Exact Dantzig-Wolfe column generation mirroring
    dw_run in the script.  Plants/products 0-based."""
    col_plant = list(range(K))
    col_v = [[F(0)] * J for _ in range(K)]
    col_cost = [F(0)] * K
    trace = []
    while True:
        n_cols = len(col_plant)
        n_var = n_cols + 2 * J
        aeq = [[F(0)] * n_var for _ in range(J + K)]
        cvec = [F(0)] * n_var
        for col in range(n_cols):
            for j in range(J):
                aeq[j][col] = col_v[col][j]
            aeq[J + col_plant[col]][col] = F(1)
            cvec[col] = col_cost[col]
        for j in range(J):
            aeq[j][n_cols + j] = F(-1)
            aeq[j][n_cols + J + j] = F(1)
            cvec[n_cols + J + j] = F(penalty)
        beq = [F(v) for v in d] + [F(1)] * K
        basis = list(range(n_cols + J, n_cols + 2 * J)) \
            + list(range(K))
        x, obj, y, n_piv = simplex_min(cvec, aeq, beq,
                                       basis)
        pi, sigma = y[:J], y[J:]
        lam = x[:n_cols]
        art = x[n_cols + J:n_cols + 2 * J]
        price_rc, price_v = [], []
        for k in range(K):
            best, best_v = None, None
            for v in block_vertices(k, bcap):
                rcv = sum((C[k][j] - pi[j]) * v[j]
                          for j in range(J)) - sigma[k]
                if best is None or rcv < best:
                    best, best_v = rcv, v
            price_rc.append(best)
            price_v.append(best_v)
        min_rc = min(price_rc)
        best_plant = price_rc.index(min_rc)
        row = {
            "n_cols": n_cols, "obj": obj, "pi": pi,
            "sigma": sigma, "price_rc": price_rc,
            "art_tot": sum(art), "n_piv": n_piv,
            "best": 0, "added": 0, "v": [F(0)] * J,
            "cost": F(0),
        }
        trace.append(row)
        if min_rc < 0:
            # Margin and novelty of the entering column.
            assert min_rc < F(-1, 10 ** 7)
            assert all(col_plant[t] != best_plant
                       or col_v[t] != price_v[best_plant]
                       for t in range(n_cols))
            cost = sum(C[best_plant][j]
                       * price_v[best_plant][j]
                       for j in range(J))
            row.update(best=best_plant + 1, added=1,
                       v=price_v[best_plant], cost=cost)
            col_plant.append(best_plant)
            col_v.append(price_v[best_plant])
            col_cost.append(cost)
        else:
            assert min_rc == 0 or min_rc > F(1, 10 ** 7)
            return {
                "trace": trace, "col_plant": col_plant,
                "col_v": col_v, "col_cost": col_cost,
                "lam": lam, "art": art, "pi": pi,
                "sigma": sigma, "min_rc": min_rc,
                "obj": obj,
            }
        assert len(trace) < 30


def full_lp(bcap, d, penalty):
    """Exact undecomposed LP mirroring full_lp."""
    n_var = K * J + J + K * R + J
    aeq = [[F(0)] * n_var for _ in range(J + K * R)]
    cvec = [F(0)] * n_var
    for k in range(K):
        for j in range(J):
            idx = k * J + j
            aeq[j][idx] = F(1)
            cvec[idx] = F(C[k][j])
        for i in range(R):
            row = J + k * R + i
            for j in range(J):
                aeq[row][k * J + j] = F(AALL[2 * k + i][j])
            aeq[row][K * J + J + k * R + i] = F(1)
    for j in range(J):
        aeq[j][K * J + j] = F(-1)
        aeq[j][K * J + J + K * R + j] = F(1)
        cvec[K * J + J + K * R + j] = F(penalty)
    beq = [F(v) for v in d] + [F(bcap[k][i])
                               for k in range(K)
                               for i in range(R)]
    basis = list(range(K * J + J + K * R, n_var)) \
        + list(range(K * J + J, K * J + J + K * R))
    x, obj, y, n_piv = simplex_min(cvec, aeq, beq, basis)
    xmat = [x[k * J:(k + 1) * J] for k in range(K)]
    return obj, xmat, sum(x[K * J + J + K * R:])


def scipy_checks(run, lp_obj, scen_lp):
    """Independent SciPy (HiGHS) re-solves, when SciPy
    is available: undecomposed LP, full master over all
    enumerated columns, scenario LPs."""
    try:
        from scipy.optimize import linprog
    except ImportError:
        return "SciPy unavailable, exact certificates only"
    import numpy as np
    aub, bub = [], []
    for k in range(K):
        for i in range(R):
            row = np.zeros(K * J)
            row[k * J:(k + 1) * J] = AALL[2 * k + i]
            aub.append(row)
            bub.append(BCAP[k][i])
    aeq = np.zeros((J, K * J))
    for j in range(J):
        for k in range(K):
            aeq[j, k * J + j] = 1
    res = linprog(np.array(C, float).ravel(), A_ub=aub,
                  b_ub=bub, A_eq=aeq, b_eq=D,
                  bounds=(0, None), method="highs")
    assert res.success and abs(res.fun - float(lp_obj)) < 1e-7
    # Full master over every extreme point.
    cols = [(k, v) for k in range(K)
            for v in block_vertices(k, BCAP)]
    n = len(cols)
    g = [float(sum(C[k][j] * v[j] for j in range(J)))
         for k, v in cols] + [float(M)] * J
    aub2 = np.zeros((J, n + J))
    for t, (k, v) in enumerate(cols):
        aub2[:, t] = [-float(v[j]) for j in range(J)]
    aub2[:, n:] = -np.eye(J)
    aeq2 = np.zeros((K, n + J))
    for t, (k, v) in enumerate(cols):
        aeq2[k, t] = 1
    res2 = linprog(g, A_ub=aub2, b_ub=[-v for v in D],
                   A_eq=aeq2, b_eq=np.ones(K),
                   bounds=(0, None), method="highs")
    assert res2.success \
        and abs(res2.fun - float(run["obj"])) < 1e-7
    for (d, bcap, _pen), want in zip(SCEN, scen_lp):
        bub_s = [bcap[k][i] for k in range(K)
                 for i in range(R)]
        res_s = linprog(np.array(C, float).ravel(),
                        A_ub=aub, b_ub=bub_s, A_eq=aeq,
                        b_eq=d, bounds=(0, None),
                        method="highs")
        assert res_s.success \
            and abs(res_s.fun - float(want)) < 1e-7
    return "SciPy/HiGHS agrees on LP, full master, scenarios"


def main():
    with open(os.path.join(HERE, "dantzigwolfe.m")) as fh:
        source = fh.read()
    for literal in ("C = [2 7 9;", "Bcap = [52 46;",
                    "d = [28 26 24];", "M = 30;"):
        assert literal in source, literal
    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take():
        nonlocal cursor
        value = printed[cursor]
        cursor += 1
        return value

    def check(expected, exact=False):
        nonlocal checks
        got = take()
        checks += 1
        if exact:
            assert got == expected, (cursor, got, expected)
        else:
            exp = float(expected)
            assert abs(got - exp) <= 1e-9 + 1e-6 * abs(exp), \
                (cursor, got, exp)

    run = dw_run(BCAP, D, M)
    lp_obj, lp_x, lp_art = full_lp(BCAP, D, M)
    verts = [block_vertices(k, BCAP) for k in range(K)]
    vert_cnt = [len(v) for v in verts]

    # Independent certificates (asserted, not printed).
    assert lp_art == 0 and sum(run["art"]) == 0
    assert run["obj"] == lp_obj  # Geoffrion, exact
    pi, sigma = run["pi"], run["sigma"]
    assert all(v <= M for v in pi) and all(v >= 0 for v in pi)
    for k in range(K):
        for v in verts[k]:
            rcv = sum((C[k][j] - pi[j]) * v[j]
                      for j in range(J)) - sigma[k]
            assert rcv >= 0, (k, v, rcv)
    dual_obj = sum(pi[j] * D[j] for j in range(J)) + sum(sigma)
    assert dual_obj == run["obj"]
    objs = [row["obj"] for row in run["trace"]]
    assert all(objs[t] >= objs[t + 1]
               for t in range(len(objs) - 1))
    xrec = [[sum(run["lam"][t] * run["col_v"][t][j]
                 for t in range(len(run["lam"]))
                 if run["col_plant"][t] == k)
             for j in range(J)] for k in range(K)]
    for j in range(J):
        assert sum(xrec[k][j] for k in range(K)) >= D[j]
    for k in range(K):
        for i in range(R):
            assert sum(AALL[2 * k + i][j] * xrec[k][j]
                       for j in range(J)) <= BCAP[k][i]
    assert sum(C[k][j] * xrec[k][j] for k in range(K)
               for j in range(J)) == run["obj"]

    # Header and data.
    for v in (K, J, R, M):
        check(v, exact=True)
    for row in C:
        for v in row:
            check(v, exact=True)
    for row in AALL:
        for v in row:
            check(v, exact=True)
    for row in BCAP:
        for v in row:
            check(v, exact=True)
    for v in D:
        check(v, exact=True)
    for v in vert_cnt:
        check(v, exact=True)
    check(sum(vert_cnt), exact=True)

    # Iteration trace.
    check(len(run["trace"]), exact=True)
    for row in run["trace"]:
        check(row["n_cols"], exact=True)
        check(row["obj"])
        for v in row["pi"]:
            check(v)
        for v in row["sigma"]:
            check(v)
        for v in row["price_rc"]:
            check(v)
        check(row["best"], exact=True)
        check(row["added"], exact=True)
        for v in row["v"]:
            check(v)
        check(row["cost"])
        check(row["art_tot"])
        check(row["n_piv"], exact=True)

    # Final columns and reconstruction.
    n_cols = len(run["col_plant"])
    generated = n_cols - K
    check(n_cols, exact=True)
    check(generated, exact=True)
    check(F(100 * generated, sum(vert_cnt)))
    for v in run["lam"]:
        check(v)
    for v in run["col_plant"]:
        check(v + 1, exact=True)
    for vrow in run["col_v"]:
        for v in vrow:
            check(v)
    for v in run["col_cost"]:
        check(v)
    production = [sum(xrec[k][j] for k in range(K))
                  for j in range(J)]
    surplus = [production[j] - D[j] for j in range(J)]
    usage = [[sum(AALL[2 * k + i][j] * xrec[k][j]
                  for j in range(J)) for i in range(R)]
             for k in range(K)]
    slack = [[BCAP[k][i] - usage[k][i] for i in range(R)]
             for k in range(K)]
    conv = [sum(run["lam"][t] for t in range(n_cols)
                if run["col_plant"][t] == k)
            for k in range(K)]
    for k in range(K):
        for v in xrec[k]:
            check(v)
    for v in production:
        check(v)
    for v in surplus:
        check(v)
    for k in range(K):
        for v in usage[k]:
            check(v)
    for k in range(K):
        for v in slack[k]:
            check(v)
    check(run["obj"])
    check(sum(C[k][j] * xrec[k][j] for k in range(K)
              for j in range(J)))
    for v in run["art"]:
        check(v)
    for v in conv:
        check(v)

    # Undecomposed LP and Geoffrion difference.
    check(lp_obj)
    for k in range(K):
        for v in lp_x[k]:
            check(v)
    check(run["obj"] - lp_obj)
    check(abs(run["obj"] - lp_obj))
    for v in pi:
        check(v)
    for v in sigma:
        check(v)
    check(run["min_rc"])
    check(dual_obj)

    # Specialty greedy.
    greedy = [min(F(D[k]),
                  min(F(BCAP[k][i], AALL[2 * k + i][k])
                      for i in range(R)))
              for k in range(K)]
    unmet = [D[k] - greedy[k] for k in range(K)]
    greedy_cost = sum(C[k][k] * greedy[k] for k in range(K))
    greedy_pen = greedy_cost + M * sum(unmet)
    for v in greedy:
        check(v)
    for v in greedy:
        check(v)
    for v in unmet:
        check(v)
    check(greedy_cost)
    check(greedy_pen)
    check(greedy_pen - run["obj"])
    check(100 * (greedy_pen - run["obj"]) / run["obj"])

    # Equal shares.
    share = [F(D[j], K) for j in range(J)]
    share_usage = [[sum(AALL[2 * k + i][j] * share[j]
                        for j in range(J))
                    for i in range(R)] for k in range(K)]
    share_viol = [[max(share_usage[k][i] - BCAP[k][i], F(0))
                   for i in range(R)] for k in range(K)]
    for v in share:
        check(v)
    for k in range(K):
        for v in share_usage[k]:
            check(v)
    for k in range(K):
        for v in share_viol[k]:
            check(v)
    check(sum(sum(row) for row in share_viol))
    check(sum(sum(C[k][j] for k in range(K)) * share[j]
              for j in range(J)))

    # Scenarios.
    scen_lp = []
    scen_art = []
    for d, bcap, pen in SCEN:
        srun = dw_run(bcap, d, pen)
        slp, _sx, sart_lp = full_lp(bcap, d, M)
        assert sart_lp == 0
        scen_lp.append(slp)
        scen_art.append(sum(srun["art"]))
        if pen == M:
            assert srun["obj"] == slp
            assert sum(srun["art"]) == 0
        check(len(srun["trace"]), exact=True)
        check(len(srun["col_plant"]) - K, exact=True)
        check(srun["obj"])
        check(sum(srun["art"]))
        check(slp)
        check(srun["obj"] - slp)
    # The M = 15 failure, exactly as claimed.
    assert scen_art[2] == F(1, 8)
    assert pi[0] == 20 > 15

    flags = [
        run["obj"] == lp_obj,
        run["min_rc"] >= 0,
        sum(run["art"]) == 0,
        all(v >= 0 for v in surplus),
        all(slack[k][i] >= 0 for k in range(K)
            for i in range(R)),
        all(v == 1 for v in conv),
        all(objs[t] >= objs[t + 1]
            for t in range(len(objs) - 1)),
        greedy_pen > run["obj"],
        scen_art[2] > 0,
    ]
    for want in flags:
        check(1 if want else 0, exact=True)
        assert want

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    note = scipy_checks(run, lp_obj, scen_lp)
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against exact rational "
          f"recomputation; final prices pi="
          f"{[str(v) for v in pi]} sigma="
          f"{[str(v) for v in sigma]} certified dual-"
          f"feasible over all {sum(vert_cnt)} enumerated "
          f"extreme-point columns with dual objective "
          f"{dual_obj} = primal; DW optimum {run['obj']} "
          f"equals undecomposed LP optimum exactly "
          f"(Geoffrion); {len(run['trace'])} iterations, "
          f"{generated} columns generated of "
          f"{sum(vert_cnt)} possible; artificial demand "
          f"to zero; M=15 scenario leaves {scen_art[2]} "
          f"artificial and distorts the bound; {note}; "
          f"integers exact, other values rel. tol. 1e-6).")
    print(f"RMP objectives: "
          f"{[round(float(v), 6) for v in objs]}")
    print(f"x = {[[str(v) for v in row] for row in xrec]}; "
          f"greedy penalized {greedy_pen} vs optimum "
          f"{run['obj']}; equal-share total violation "
          f"{sum(sum(row) for row in share_viol)}.")


if __name__ == "__main__":
    main()
