#!/usr/bin/env python3
"""Independent witness for gomory.m (Gomory fractional
cutting planes for a pure integer production plan).

Pure Python standard library only.  The .m script is
run through Taraz (mr.run_source); every printed
number is consumed exactly once and compared with an
exact rational (Fraction) recomputation.  Beyond
replaying the dictionary algorithm in exact
arithmetic, the witness certifies the result by
routes the .m script never uses:

  * Brute force over the whole bound box gives the
    integer optimum, second-best value, feasible
    count and number of optima, for the main instance
    and every scenario.
  * Each stage bound is recomputed as an LP optimum
    by exact vertex enumeration: every cut is
    translated back to an affine inequality in the
    original x variables (slacks and cut slacks are
    affine in x), all triples of active constraints
    are solved exactly, and the best feasible vertex
    must equal the printed bound.  The printed stage
    x must be feasible for the original rows plus all
    cuts so far and attain that bound.
  * Each cut is checked valid on every feasible
    integer point (surplus >= 0, exact) and separating
    at its stage vertex: every nonbasic variable,
    evaluated through its affine form at that vertex,
    is exactly 0 while f0 > 0, so the cut's left side
    is 0 < f0 there.
  * The rounding corners, the alternative row rule
    and the four scenarios are recomputed exactly and
    their optima confirmed by enumeration.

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

C = [8, 13, 14]
A = [[3, 1, 5], [1, 3, 5], [2, 4, 2], [3, 2, 4]]
B = [30, 41, 39, 51]
N, M = 3, 4
SCEN = [(C, [36, 41, 39, 51]), (C, [30, 41, 47, 51]),
        ([8, 17, 14], B), (C, [30, 35, 39, 51])]


def gomory(c, b, rule=1, max_cuts=40):
    """Exact dictionary Gomory algorithm, same pivot
    and row rules as gomory.m.  Variable ids are
    1-based: 1..3 products, 4..7 slacks, 8+ cut
    slacks.  Returns a list of stage dicts."""
    basis = list(range(N + 1, N + M + 1))
    non = list(range(1, N + 1))
    rhs = [F(v) for v in b]
    abar = [[F(A[i][j]) for j in range(N)] for i in range(M)]
    r = [F(v) for v in c]
    z0 = F(0)

    def pivot(i, j):
        nonlocal z0
        piv = abar[i][j]
        new_rhs = rhs[i] / piv
        new_row = [abar[i][k] / piv for k in range(N)]
        new_row[j] = 1 / piv
        for ii in range(len(basis)):
            if ii != i and abar[ii][j] != 0:
                f = abar[ii][j]
                rhs[ii] -= f * new_rhs
                for k in range(N):
                    if k != j:
                        abar[ii][k] -= f * new_row[k]
                abar[ii][j] = -f / piv
        if r[j] != 0:
            f = r[j]
            z0 += f * new_rhs
            for k in range(N):
                if k != j:
                    r[k] -= f * new_row[k]
            r[j] = -f / piv
        rhs[i] = new_rhs
        abar[i] = new_row
        basis[i], non[j] = non[j], basis[i]

    while True:  # primal simplex
        cand = [(r[j], -non[j], j) for j in range(N) if r[j] > 0]
        if not cand:
            break
        j = max(cand)[2]
        cand = [(rhs[i] / abar[i][j], basis[i], i)
                for i in range(len(basis)) if abar[i][j] > 0]
        pivot(min(cand)[2], j)

    stages = []
    while True:
        x = [F(0)] * N
        for i, v in enumerate(basis):
            if v <= N:
                x[v - 1] = rhs[i]
        frac = [(rhs[i] % 1, basis[i], i)
                for i in range(len(basis)) if rhs[i] % 1 != 0]
        stage = {
            "bound": z0, "x": x, "basis": list(basis),
            "frac_cnt": len(frac),
            "frac_sum": sum(min(f, 1 - f) for f, _, _ in frac),
            "cut_var": 0, "f0": F(0), "non": [0] * N,
            "fj": [F(0)] * N,
        }
        stages.append(stage)
        if not frac:
            return stages
        assert len(stages) <= max_cuts
        if rule == 1:
            _, _, i = max((f * (1 - f), -v, i) for f, v, i in frac)
        else:
            _, _, i = min((v, f, i) for f, v, i in frac)
        f0 = rhs[i] % 1
        fj = [abar[i][j] % 1 for j in range(N)]
        stage.update(cut_var=basis[i], f0=f0,
                     non=list(non), fj=fj)
        basis.append(N + M + len(stages))
        rhs.append(-f0)
        abar.append([-v for v in fj])
        while True:  # dual simplex
            cand = [(rhs[i], basis[i], i)
                    for i in range(len(basis)) if rhs[i] < 0]
            if not cand:
                break
            i = min(cand)[2]
            cand = [(abs(r[j] / abar[i][j]), non[j], j)
                    for j in range(N) if abar[i][j] < 0]
            pivot(i, min(cand)[2])


def ub_of(b):
    return [min(b[i] // A[i][j] for i in range(M))
            for j in range(N)]


def brute(c, b):
    ub = ub_of(b)
    pts = [x for x in itertools.product(
        *[range(u + 1) for u in ub])
        if all(sum(A[i][j] * x[j] for j in range(N)) <= b[i]
               for i in range(M))]
    vals = sorted((sum(c[j] * x[j] for j in range(N)), x)
                  for x in pts)
    best = vals[-1][0]
    second = max(v for v, _ in vals if v < best)
    return {
        "ub": ub, "pts": pts, "feas": len(pts),
        "best": best, "best_x": vals[-1][1],
        "second": second,
        "opt_cnt": sum(1 for v, _ in vals if v == best),
    }


def affine_forms(stages, b):
    """Affine form (coeffs, const) in x for every
    variable id, cut slacks in creation order."""
    forms = {}
    for j in range(N):
        coeff = [F(0)] * N
        coeff[j] = F(1)
        forms[j + 1] = (coeff, F(0))
    for i in range(M):
        forms[N + 1 + i] = ([F(-A[i][j]) for j in range(N)],
                            F(b[i]))
    for k, st in enumerate(stages[:-1]):
        coeff = [F(0)] * N
        const = -st["f0"]
        for j in range(N):
            cj, kj = forms[st["non"][j]]
            for t in range(N):
                coeff[t] += st["fj"][j] * cj[t]
            const += st["fj"][j] * kj
        forms[N + M + 1 + k] = (coeff, const)
    return forms


def eval_form(form, x):
    coeff, const = form
    return const + sum(coeff[j] * x[j] for j in range(N))


def solve3(rows, rhs):
    """Exact 3x3 solve, or None if singular."""
    mat = [list(rows[i]) + [rhs[i]] for i in range(N)]
    for col in range(N):
        piv = next((i for i in range(col, N)
                    if mat[i][col] != 0), None)
        if piv is None:
            return None
        mat[col], mat[piv] = mat[piv], mat[col]
        for i in range(N):
            if i != col and mat[i][col] != 0:
                f = mat[i][col] / mat[col][col]
                for k in range(col, N + 1):
                    mat[i][k] -= f * mat[col][k]
    return [mat[i][N] / mat[i][i] for i in range(N)]


def lp_bound_by_vertices(c, b, stages, upto):
    """LP optimum with the first `upto` cuts, by exact
    vertex enumeration in the original x space."""
    forms = affine_forms(stages, b)
    cons = []
    for j in range(N):
        coeff = [F(0)] * N
        coeff[j] = F(-1)
        cons.append((coeff, F(0)))
    for i in range(M):
        cons.append(([F(A[i][j]) for j in range(N)], F(b[i])))
    for k in range(upto):
        coeff, const = forms[N + M + 1 + k]
        cons.append(([-v for v in coeff], const))
    best = None
    for idx in itertools.combinations(range(len(cons)), N):
        x = solve3([cons[i][0] for i in idx],
                   [cons[i][1] for i in idx])
        if x is None:
            continue
        if all(sum(a[j] * x[j] for j in range(N)) <= rhs
               for a, rhs in cons):
            val = sum(c[j] * x[j] for j in range(N))
            if best is None or val > best:
                best = val
    return best


def cut_surplus(st, forms, x):
    return sum(st["fj"][j] * eval_form(forms[st["non"][j]], x)
               for j in range(N)) - st["f0"]


def main():
    with open(os.path.join(HERE, "gomory.m")) as fh:
        source = fh.read()
    for literal in ("c = [8 13 14];", "b = [30 41 39 51];",
                    "A = [3 1 5;"):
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

    stages = gomory(C, B, rule=1)
    n_cuts = len(stages) - 1
    lp_bound = stages[0]["bound"]
    final_x = stages[-1]["x"]
    final_obj = stages[-1]["bound"]
    enum = brute(C, B)
    forms = affine_forms(stages, B)

    # Independent certificates (asserted, not printed).
    assert enum["best"] == final_obj
    assert all(v.denominator == 1 for v in final_x)
    for t, st in enumerate(stages):
        bound = lp_bound_by_vertices(C, B, stages, t)
        assert bound == st["bound"], (t, bound, st["bound"])
        assert all(sum(A[i][j] * st["x"][j] for j in range(N))
                   <= B[i] for i in range(M))
        assert sum(C[j] * st["x"][j] for j in range(N)) \
            == st["bound"]
        for k in range(t):
            assert cut_surplus(stages[k], forms, st["x"]) >= 0
    min_surplus = []
    opt_surplus = []
    for st in stages[:-1]:
        vals = [cut_surplus(st, forms, [F(v) for v in x])
                for x in enum["pts"]]
        assert min(vals) >= 0  # cut valid on all integer pts
        min_surplus.append(min(vals))
        opt_surplus.append(cut_surplus(st, forms, final_x))
        # Separation: nonbasic variables vanish at the
        # stage vertex, f0 > 0.
        assert st["f0"] > 0
        for j in range(N):
            assert eval_form(forms[st["non"][j]], st["x"]) == 0
    assert all(stages[t]["bound"] > stages[t + 1]["bound"]
               for t in range(n_cuts))

    # Header and data.
    check(N, exact=True)
    check(M, exact=True)
    for v in C:
        check(v, exact=True)
    for row in A:
        for v in row:
            check(v, exact=True)
    for v in B:
        check(v, exact=True)
    for v in enum["ub"]:
        check(v, exact=True)
    grid = 1
    for u in enum["ub"]:
        grid *= u + 1
    check(grid, exact=True)

    # Stage trace.
    check(len(stages), exact=True)
    for st in stages:
        check(st["bound"])
        for v in st["x"]:
            check(v)
        for i in range(M):
            check(B[i] - sum(A[i][j] * st["x"][j]
                             for j in range(N)))
        check(len(st["basis"]), exact=True)
        for v in st["basis"]:
            check(v, exact=True)
        check(st["frac_cnt"], exact=True)
        check(st["frac_sum"])
        check(st["cut_var"], exact=True)
        check(st["f0"])
        for v in st["non"]:
            check(v, exact=True)
        for v in st["fj"]:
            check(v)

    # Final plan and gap accounting.
    check(final_obj, exact=True)
    for v in final_x:
        check(v, exact=True)
    for i in range(M):
        check(B[i] - sum(A[i][j] * final_x[j]
                         for j in range(N)), exact=True)
    check(n_cuts, exact=True)
    check(lp_bound)
    gap = lp_bound - final_obj
    check(gap)
    check(100 * gap / final_obj)
    for t in range(n_cuts):
        check(stages[t]["bound"] - stages[t + 1]["bound"])
    for st in stages:
        check(100 * (lp_bound - st["bound"]) / gap)
    for k in range(n_cuts):
        check(min_surplus[k])
        check(opt_surplus[k])

    # Enumeration check.
    check(enum["feas"], exact=True)
    check(enum["best"], exact=True)
    for v in enum["best_x"]:
        check(v, exact=True)
    check(enum["second"], exact=True)
    check(enum["opt_cnt"], exact=True)

    # Rounding corners of the LP vertex.
    lp_x = stages[0]["x"]
    corners = []
    for mask in range(8):
        x = []
        for j in range(N):
            lo = lp_x[j].numerator // lp_x[j].denominator
            x.append(lo + 1 if (mask >> j) & 1 else lo)
        feas = all(sum(A[i][j] * x[j] for j in range(N)) <= B[i]
                   for i in range(M))
        corners.append((sum(C[j] * x[j] for j in range(N)),
                        feas, x))
    for val, feas, _ in corners:
        check(val, exact=True)
        check(1 if feas else 0, exact=True)
    best_corner = max(c for c in corners if c[1])
    check(best_corner[0], exact=True)
    for v in best_corner[2]:
        check(v, exact=True)
    check(corners[0][0], exact=True)
    check(1 if corners[0][1] else 0, exact=True)

    # Alternative row rule.
    alt = gomory(C, B, rule=2)
    assert alt[-1]["bound"] == final_obj == enum["best"]
    check(len(alt), exact=True)
    for st in alt:
        check(st["bound"])
    check(len(alt) - 1, exact=True)
    check(alt[-1]["bound"], exact=True)
    for v in alt[-1]["x"]:
        check(v, exact=True)
    check(len(alt) - 1 - n_cuts, exact=True)
    check(F(len(alt) - 1, n_cuts))

    # Scenarios.
    scen_ok = []
    for c, b in SCEN:
        run = gomory(c, b, rule=1)
        en = brute(c, b)
        assert run[-1]["bound"] == en["best"]
        assert lp_bound_by_vertices(c, b, run, 0) \
            == run[0]["bound"]
        scen_ok.append(run[-1]["bound"] == en["best"])
        check(len(run), exact=True)
        for st in run:
            check(st["bound"])
        check(run[0]["bound"])
        check(run[-1]["bound"], exact=True)
        for v in run[-1]["x"]:
            check(v, exact=True)
        check(len(run) - 1, exact=True)
        check(100 * (run[0]["bound"] - run[-1]["bound"])
              / run[-1]["bound"])
        check(en["best"], exact=True)
        check(en["feas"], exact=True)

    flags = [
        all(stages[t]["bound"] > stages[t + 1]["bound"]
            for t in range(n_cuts)),
        all(v.denominator == 1 for v in final_x),
        enum["best"] == final_obj,
        all(v >= 0 for v in min_surplus),
        len(alt) - 1 > n_cuts,
        lp_bound > final_obj,
        best_corner[0] <= final_obj,
        all(scen_ok),
    ]
    for want in flags:
        check(1 if want else 0, exact=True)
        assert want

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against exact rational "
          f"recomputation; each stage bound certified by "
          f"exact LP vertex enumeration with the cuts "
          f"translated to x-space; each of the {n_cuts} "
          f"cuts verified valid on all {enum['feas']} "
          f"feasible integer points and separating at "
          f"its stage vertex; optimum {final_obj} at "
          f"{[int(v) for v in final_x]} by brute force "
          f"(second best {enum['second']}); LP bound "
          f"{float(lp_bound):.10g} (= {lp_bound}); "
          f"alternative row rule {len(alt) - 1} cuts vs "
          f"{n_cuts}; four scenarios re-run and "
          f"enumeration-checked; integers exact, other "
          f"values rel. tol. 1e-6).")
    print(f"Bounds: {[round(float(st['bound']), 6) for st in stages]}")
    print(f"Gap {float(gap):.6f} "
          f"({float(100 * gap / final_obj):.4f}% of optimum); "
          f"best rounding corner {best_corner[0]}, "
          f"floor corner {corners[0][0]}; min cut surplus "
          f"{[str(v) for v in min_surplus]}.")


if __name__ == "__main__":
    main()
