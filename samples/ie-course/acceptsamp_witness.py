#!/usr/bin/env python3
"""Independent witness for acceptsamp.m (acceptance sampling).

The instance (p1, alpha, p2, beta, N, p0, ci, cd) is parsed
out of acceptsamp.m and cross-checked against the constants
below.  Everything else is recomputed here with SciPy, not
with the .m script's pmf recurrences:

  * every acceptance probability is scipy.stats.binom.cdf
    (Poisson and hypergeometric rows use poisson.cdf and
    hypergeom.cdf);
  * minimality of the design is proved by brute force: no
    (n, c) with n below the printed n and any c in 0..n
    meets both risks, and the printed plan is the unique
    feasible c at its n;
  * the cheapest feasible plan is found by an exhaustive
    scan of the whole rectangle n <= 500, c <= 40 with
    vectorised binom.cdf, counting the feasible pairs;
  * AOQL is checked two ways: the same 0.0001 grid by
    vectorised binom.cdf, and a continuous maximisation
    (scipy.optimize.minimize_scalar) that must land within
    one grid step of the printed maximiser.

The instance claims are asserted, not assumed: the achieved
producer risk is about half of alpha (integer-c
discreteness), c-1 breaks the producer bound and c+1 breaks
the consumer bound, n-1 with the same c breaks the consumer
bound, the Poisson approximation reports the consumer risk
above beta while the exact binomial passes, the finite-lot
hypergeometric probability is stricter at p2, and the
cheapest feasible plan samples far more than the minimum-n
plan yet costs less per lot at p0 because it rarely pays
for 100% screening.  The .m script is run through Taraz
(mr.run_source); integers are compared exactly, other
values to 1e-6 relative (the script prints %.10g).
"""
import os
import re
import sys

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.stats import binom, hypergeom, poisson

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

P1, ALPHA, P2, BETA = 0.01, 0.05, 0.06, 0.10
N_LOT, P0, CI, CD = 2000, 0.02, 2, 50
PGRID = [0, 0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]
P2S = [0.04, 0.05, 0.06, 0.08, 0.10]
ALPHAS = [0.01, 0.025, 0.05, 0.10]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([0-9.]+);",
                               code).group(1))

    return tuple(scalar(k) for k in
                 ("p1", "alpha", "p2", "beta", "N", "p0", "ci", "cd"))


def pa(c, n, p):
    return float(binom.cdf(c, n, p))


def design_brute(p1, alpha, p2, beta):
    """Smallest n with a feasible c, scanning every c."""
    n = 1
    while True:
        feas = [c for c in range(n + 1)
                if pa(c, n, p1) >= 1 - alpha
                and pa(c, n, p2) <= beta]
        if feas:
            return n, feas
        n += 1


def aoq(p, c, n):
    return p * pa(c, n, p) * (N_LOT - n) / N_LOT


def ati(p, c, n):
    return n + (1 - pa(c, n, p)) * (N_LOT - n)


def lot_cost(c, n):
    return CI * ati(P0, c, n) + CD * N_LOT * aoq(P0, c, n)


def main():
    with open(os.path.join(HERE, "acceptsamp.m")) as fh:
        source = fh.read()
    assert parse_m_data(source) == (P1, ALPHA, P2, BETA,
                                    N_LOT, P0, CI, CD)

    # Minimum-n design, with minimality proved by exhaustion
    # (design_brute checks every c at every smaller n).
    n, feas_c = design_brute(P1, ALPHA, P2, BETA)
    assert len(feas_c) == 1, feas_c
    c = feas_c[0]
    pa1, pa2 = pa(c, n, P1), pa(c, n, P2)
    assert pa1 >= 1 - ALPHA and pa2 <= BETA
    # Discreteness: achieved producer risk about half of alpha.
    assert 1 - pa1 < 0.6 * ALPHA, 1 - pa1
    # Neighbours each break exactly one side.
    assert pa(c - 1, n, P1) < 1 - ALPHA <= pa(c - 1, n, P2) + 1
    assert pa(c + 1, n, P2) > BETA
    assert pa(c, n - 1, P2) > BETA and pa(c, n - 1, P1) >= 1 - ALPHA

    # AOQL: grid by vectorised cdf, continuous optimum nearby.
    grid = np.arange(0, 2001) * 0.0001
    aoq_grid = grid * binom.cdf(c, n, grid) * (N_LOT - n) / N_LOT
    j = int(np.argmax(aoq_grid))
    p_star, aoql = float(grid[j]), float(aoq_grid[j])
    cont = minimize_scalar(lambda p: -aoq(p, c, n),
                           bounds=(0.0, 0.2), method="bounded",
                           options={"xatol": 1e-10})
    assert abs(cont.x - p_star) <= 0.0001, (cont.x, p_star)
    assert -cont.fun >= aoql

    # Approximations: Poisson breaks the consumer bound on
    # paper; hypergeometric is stricter than binomial at p2.
    pois1 = float(poisson.cdf(c, n * P1))
    pois2 = float(poisson.cdf(c, n * P2))
    assert pois2 > BETA >= pa2, (pois2, pa2)
    hyp1 = float(hypergeom.cdf(c, N_LOT, round(P1 * N_LOT), n))
    hyp2 = float(hypergeom.cdf(c, N_LOT, round(P2 * N_LOT), n))
    assert hyp2 < pa2 and hyp1 > pa1, (hyp1, pa1, hyp2, pa2)

    # Cheapest feasible plan: exhaustive vectorised scan.
    ns = np.arange(1, 501)[:, None]
    cs = np.arange(0, 41)[None, :]
    feasible = (binom.cdf(cs, ns, P1) >= 1 - ALPHA) & \
               (binom.cdf(cs, ns, P2) <= BETA)
    feas_count = int(feasible.sum())
    pa0_grid = binom.cdf(cs, ns, P0)
    ati_grid = ns + (1 - pa0_grid) * (N_LOT - ns)
    aoq_grid0 = P0 * pa0_grid * (N_LOT - ns) / N_LOT
    cost_grid = np.where(feasible,
                         CI * ati_grid + CD * N_LOT * aoq_grid0,
                         np.inf)
    bi, bj = np.unravel_index(int(np.argmin(cost_grid)),
                              cost_grid.shape)
    best_n, best_c = int(ns[bi, 0]), int(cs[0, bj])
    best_cost = float(cost_grid[bi, bj])
    assert np.isfinite(best_cost)
    # Unique cheapest plan, strictly inside the rectangle.
    assert int((cost_grid == best_cost).sum()) == 1
    assert best_n < 500 and best_c < 40
    assert best_n > n and best_c > c
    min_cost = lot_cost(c, n)
    assert best_cost < min_cost
    assert ati(P0, best_c, best_n) < ati(P0, c, n)

    expected = [("p1 (AQL)", P1, False), ("alpha", ALPHA, False),
                ("p2 (LTPD)", P2, False), ("beta", BETA, False),
                ("lot size N", N_LOT, True), ("p0", P0, False),
                ("inspection cost ci", CI, True),
                ("defective cost cd", CD, True),
                ("minimum-n plan n", n, True),
                ("minimum-n plan c", c, True),
                ("Pa(p1)", pa1, False),
                ("achieved producer risk", 1 - pa1, False),
                ("Pa(p2)", pa2, False),
                ("producer slack", pa1 - (1 - ALPHA), False),
                ("consumer slack", BETA - pa2, False),
                ("(n,c-1) Pa(p1)", pa(c - 1, n, P1), False),
                ("(n,c-1) Pa(p2)", pa(c - 1, n, P2), False),
                ("(n,c+1) Pa(p1)", pa(c + 1, n, P1), False),
                ("(n,c+1) Pa(p2)", pa(c + 1, n, P2), False),
                ("(n-1,c) Pa(p1)", pa(c, n - 1, P1), False),
                ("(n-1,c) Pa(p2)", pa(c, n - 1, P2), False)]
    for p in PGRID:
        expected += [(f"OC row p={p}", p, False),
                     (f"Pa({p})", pa(c, n, p), False),
                     (f"AOQ({p})", aoq(p, c, n), False),
                     (f"ATI({p})", ati(p, c, n), False)]
    expected += [("AOQL maximiser p_star (grid)", p_star, False),
                 ("AOQL", aoql, False),
                 ("Poisson Pa(p1)", pois1, False),
                 ("Poisson Pa(p2)", pois2, False),
                 ("Poisson error at p1", pois1 - pa1, False),
                 ("Poisson error at p2", pois2 - pa2, False),
                 ("hypergeometric Pa(p1)", hyp1, False),
                 ("hypergeometric Pa(p2)", hyp2, False),
                 ("feasible (n,c) in cost rectangle",
                  feas_count, True),
                 ("cheapest plan n", best_n, True),
                 ("cheapest plan c", best_c, True),
                 ("cheapest Pa(p0)", pa(best_c, best_n, P0), False),
                 ("cheapest ATI(p0)", ati(P0, best_c, best_n), False),
                 ("cheapest AOQ(p0)", aoq(P0, best_c, best_n), False),
                 ("cheapest cost per lot", best_cost, False),
                 ("minimum-n Pa(p0)", pa(c, n, P0), False),
                 ("minimum-n ATI(p0)", ati(P0, c, n), False),
                 ("minimum-n AOQ(p0)", aoq(P0, c, n), False),
                 ("minimum-n cost per lot", min_cost, False),
                 ("saving per lot", min_cost - best_cost, False),
                 ("saving (%)",
                  100 * (min_cost - best_cost) / min_cost, False)]
    for p2v in P2S:
        sn, sfeas = design_brute(P1, ALPHA, p2v, BETA)
        sc = sfeas[0]
        expected += [(f"p2={p2v} sensitivity p2", p2v, False),
                     (f"p2={p2v} n", sn, True),
                     (f"p2={p2v} c", sc, True),
                     (f"p2={p2v} Pa(p1)", pa(sc, sn, P1), False),
                     (f"p2={p2v} Pa(p2)", pa(sc, sn, p2v), False)]
    for av in ALPHAS:
        sn, sfeas = design_brute(P1, av, P2, BETA)
        sc = sfeas[0]
        expected += [(f"alpha={av} sensitivity alpha", av, False),
                     (f"alpha={av} n", sn, True),
                     (f"alpha={av} c", sc, True),
                     (f"alpha={av} Pa(p1)", pa(sc, sn, P1), False),
                     (f"alpha={av} Pa(p2)", pa(sc, sn, P2), False)]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed), len(expected))

    print(f"{'#':>3}  {'quantity':<42} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<42} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert abs(got - want) <= 1e-6 * max(1.0, abs(want)), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed values "
          f"match the independent SciPy recomputation (binom / "
          f"poisson / hypergeom cdf; minimum-n minimality by "
          f"exhaustion over every smaller n and c; cheapest plan "
          f"by exhaustive scan of {feas_count} feasible pairs in "
          f"n<=500, c<=40; AOQL grid maximiser within one step "
          f"of the continuous optimum p={cont.x:.6g}; integers "
          f"exact, other values rel. tol. 1e-6).")
    print(f"Minimum-n plan n={n} c={c}: Pa(p1)={pa1:.10g} "
          f"(producer risk {1 - pa1:.4g} vs alpha {ALPHA}), "
          f"Pa(p2)={pa2:.10g} (beta {BETA}); AOQL={aoql:.10g} "
          f"at p={p_star:.4g}; Poisson Pa(p2)={pois2:.10g} "
          f"wrongly exceeds beta; hypergeometric Pa(p2)="
          f"{hyp2:.10g}.")
    print(f"Cheapest feasible plan n={best_n} c={best_c}: cost "
          f"{best_cost:.10g}/lot vs minimum-n {min_cost:.10g}/lot "
          f"at p0={P0} (saving "
          f"{100 * (min_cost - best_cost) / min_cost:.4g}%), "
          f"ATI {ati(P0, best_c, best_n):.10g} vs "
          f"{ati(P0, c, n):.10g}.")


if __name__ == "__main__":
    main()
