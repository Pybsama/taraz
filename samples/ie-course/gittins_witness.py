#!/usr/bin/env python3
"""Independent witness for gittins.m (Gittins index
for Bernoulli bandits with Beta priors, exploration
against a known arm, and the index policy's honest
failures: deadline, wrong discount rate, switching
costs).

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once and
compared with a recomputation that shares no code
with the script:

  * The script computes each index by Dinkelbach
    iteration on the optimal-stopping ratio.  Here
    the index is the retirement price: bisection on
    lambda, where the retirement excess
    E_lambda = max(0, (1-gamma)(p-lambda)
    + gamma E[E_lambda(next)]) is solved by value
    iteration (warm-started across bisection steps,
    on a deeper grid than the script's), and the
    index is the lambda at which E_lambda(0,0) = 0.
  * The stopping boundary and the discounted pulls
    come from that retirement excess and its
    occupation equation, solved by value iteration
    from zero, not by backward sweeps.
  * Still-exploring probabilities are exact
    enumeration over count states with a dict
    distribution; finite-horizon values are exact
    memoised recursion over (successes, failures,
    pulls remaining), for both the finite-horizon
    optimum and the index policy.
  * Policy values under a misspecified discount
    are sparse linear solves (I - gamma P) V = r
    on the count triangle; switching-cost values
    are policy iteration with sparse linear solves
    over (successes, failures, arm pulled last),
    initialised at the index policy, whose value is
    the first evaluation.  The script uses value
    iteration on square grids for both.
  * The oracle value is the closed-form integral
    E[max(p, pK)] / (1 - gamma) for p uniform;
    the crossover discount is a Brent root of the
    retirement-bisection index minus pK.
  * Identities are asserted, not assumed: the
    exploration bonus shrinks as the prior
    concentrates at the same mean, the index
    ranking reverses the mean ranking against the
    known arm, one failure from Beta(1,1) ends
    exploration, the T = 1 deadline loss is exactly
    pK - 0.5, the myopic policy under gamma = 0.85
    is worth exactly the greedy value, and at zero
    switching cost the index policy is optimal.

Integers, tabulated inputs and booleans are compared
exactly, other values to 1e-6 relative (the script
prints %.10g and truncates its grids at discount
tail 1e-9).
"""
import math
import os
import sys
from functools import lru_cache

import numpy as np
from scipy import optimize, sparse
from scipy.sparse import linalg as spla

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

GAMMA = 0.85
PK = 0.6
ARMS = [(1, 1), (3, 3), (5, 5), (25, 25),
        (2, 8), (8, 2), (2, 1), (1, 2)]
KS = [1, 2, 3, 5, 10, 15]
GAMS = [0, 0.5, 0.65, 0.8, 0.85, 0.9]
TS = [1, 2, 3, 4, 5, 8, 10, 20]
MIS = [(0.9, 0.5), (0.85, 0.5), (0.9, 0.85), (0, 0.85)]
CS = [0, 0.1, 0.2, 0.3, 0.4, 0.5]

_cache = {}


def pmat(a, b, n):
    i = np.arange(n)[:, None]
    j = np.arange(n)[None, :]
    return (a + i) / (a + b + i + j)


def expnext(M, p):
    return p * np.vstack([M[1:], M[-1:]]) \
        + (1 - p) * np.hstack([M[:, 1:], M[:, -1:]])


def depth(g):
    return int(math.ceil(math.log(1e-11) / math.log(g))) + 2


def gittins(a, b, g):
    """Retirement-price bisection; value iteration."""
    key = (a, b, round(g, 12))
    if key in _cache:
        return _cache[key]
    if g == 0:
        return a / (a + b)
    n = depth(g) + 2
    p = pmat(a, b, n)
    lo, hi = a / (a + b), 1.0
    E = np.zeros((n, n))
    for _ in range(32):
        lam = (lo + hi) / 2
        for _ in range(2000):
            En = np.maximum(0.0, (1 - g) * (p - lam)
                            + g * expnext(E, p))
            if np.max(np.abs(En - E)) < 1e-11:
                E = En
                break
            E = En
        if E[0, 0] > 0:
            lo = lam
        else:
            hi = lam
    nu = (lo + hi) / 2
    _cache[key] = nu
    return nu


def excess(g, lam):
    """Retirement excess E, discounted pulls B and
    stopping region for Beta(1,1), by value
    iteration from zero on a deep grid."""
    if g == 0:
        n = 202
        p = pmat(1, 1, n)
        E = np.maximum(p - lam, 0.0)
        return E, (E > 0).astype(float), E > 0, p
    n = depth(g) + 2
    p = pmat(1, 1, n)
    E = np.zeros((n, n))
    for _ in range(3000):
        En = np.maximum(0.0, (1 - g) * (p - lam)
                        + g * expnext(E, p))
        if np.max(np.abs(En - E)) < 1e-13:
            E = En
            break
        E = En
    cont = E > 0
    B = np.zeros((n, n))
    for _ in range(3000):
        Bn = cont * (1.0 + g * expnext(B, p))
        if np.max(np.abs(Bn - B)) < 1e-13:
            B = Bn
            break
        B = Bn
    return E, B, cont, p


def polvalue_sparse(ghat, gtrue):
    """Value of the ghat-index policy under gtrue,
    by sparse linear solve on the count triangle."""
    _, _, conthat, _ = excess(ghat, PK)
    retire = PK / (1 - gtrue)
    N = 120
    states = [(i, j) for i in range(N + 1)
              for j in range(N + 1 - i)]
    idx = {s: k for k, s in enumerate(states)}
    rows, cols, data = [], [], []
    rhs = np.zeros(len(states))
    for (i, j), k in idx.items():
        p = (1 + i) / (2 + i + j)
        rows.append(k)
        cols.append(k)
        data.append(1.0)
        if conthat[i, j]:
            rhs[k] = p
            for (ni, nj), pr in (((i + 1, j), p),
                                 ((i, j + 1), 1 - p)):
                if (ni, nj) in idx:
                    rows.append(k)
                    cols.append(idx[(ni, nj)])
                    data.append(-gtrue * pr)
                else:
                    rhs[k] += gtrue * pr * retire
        else:
            rhs[k] = retire
    A = sparse.csc_matrix((data, (rows, cols)),
                          shape=(len(states),) * 2)
    V = spla.spsolve(A, rhs)
    return V[idx[(0, 0)]]


def switchvals_policy_iteration(c, cont):
    """Optimal and index-policy values with switching
    cost c, by policy iteration with sparse solves
    over (successes, failures, last arm)."""
    g = GAMMA
    retire = PK / (1 - g)
    N = 105
    counts = [(i, j) for i in range(N + 1)
              for j in range(N + 1 - i)]
    states = [(i, j, last) for (i, j) in counts
              for last in (0, 1)]      # 0 unknown, 1 known
    idx = {s: k for k, s in enumerate(states)}

    def action_terms(i, j, last, act):
        """Reward and (next state, prob) list; a next
        state of None is the truncated boundary, worth
        the retirement value."""
        p = (1 + i) / (2 + i + j)
        if act == 0:
            r = p - (c if last == 1 else 0.0)
            nxt = [((i + 1, j, 0), p), ((i, j + 1, 0), 1 - p)]
        else:
            r = PK - (c if last == 0 else 0.0)
            nxt = [((i, j, 1), 1.0)]
        return r, [(s if s in idx else None, pr)
                   for s, pr in nxt]

    def evaluate(policy):
        rows, cols, data = [], [], []
        rhs = np.zeros(len(states))
        for s, k in idx.items():
            r, nxt = action_terms(*s, policy[k])
            rhs[k] = r
            rows.append(k)
            cols.append(k)
            data.append(1.0)
            for ns, pr in nxt:
                if ns is None:
                    rhs[k] += g * pr * retire
                else:
                    rows.append(k)
                    cols.append(idx[ns])
                    data.append(-g * pr)
        A = sparse.csc_matrix((data, (rows, cols)),
                              shape=(len(states),) * 2)
        return spla.spsolve(A, rhs)

    def start_value(V):
        p = 0.5
        pull_u = p + g * (p * V[idx[(1, 0, 0)]]
                          + (1 - p) * V[idx[(0, 1, 0)]])
        return max(pull_u, PK + g * V[idx[(0, 0, 1)]])

    # Index policy: explore while the retirement
    # excess is positive, whatever was pulled last.
    policy = np.array([0 if cont[i, j] else 1
                       for (i, j, last) in states])
    V = evaluate(policy)
    vindex = start_value(V)
    if cont[0, 0]:
        p = 0.5
        vindex = p + g * (p * V[idx[(1, 0, 0)]]
                          + (1 - p) * V[idx[(0, 1, 0)]])
    for _ in range(100):
        improved = policy.copy()
        for s, k in idx.items():
            best_act, best_val = policy[k], -np.inf
            for act in (0, 1):
                r, nxt = action_terms(*s, act)
                val = r + g * sum(
                    pr * (retire if ns is None
                          else V[idx[ns]])
                    for ns, pr in nxt)
                if val > best_val + 1e-12:
                    best_act, best_val = act, val
            improved[k] = best_act
        if np.array_equal(improved, policy):
            break
        policy = improved
        V = evaluate(policy)
    return start_value(V), vindex


def main():
    with open(os.path.join(HERE, "gittins.m")) as fh:
        source = fh.read()
    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take(expected, exact=False):
        nonlocal cursor, checks
        value = printed[cursor]
        cursor += 1
        checks += 1
        if exact:
            assert value == expected, (cursor, value, expected)
        else:
            tol = 1e-6 * max(1.0, abs(expected))
            assert abs(value - expected) <= tol, \
                (cursor, value, expected)

    def take_row(row, exact_cols=()):
        for k, v in enumerate(row):
            take(v, exact=(k in exact_cols))

    nu11 = gittins(1, 1, GAMMA)
    take_row([GAMMA, PK, 0.5, nu11, nu11 - 0.5,
              nu11 - PK], exact_cols=(0, 1, 2))

    arm_nu = {}
    for a, b in ARMS:
        nu = gittins(a, b, GAMMA)
        arm_nu[(a, b)] = nu
        take_row([a, b, a / (a + b), nu, nu - a / (a + b)],
                 exact_cols=(0, 1))
    # Same mean, more concentration, smaller bonus;
    # ranking reversal against the known arm.
    assert arm_nu[(1, 1)] > arm_nu[(3, 3)] \
        > arm_nu[(5, 5)] > arm_nu[(25, 25)] > 0.5
    assert arm_nu[(1, 1)] > PK > arm_nu[(5, 5)]
    assert arm_nu[(2, 1)] > PK > arm_nu[(1, 2)]

    E, B, cont, p = excess(GAMMA, PK)
    vopt = (PK + E[0, 0]) / (1 - GAMMA)
    vgreedy = PK / (1 - GAMMA)
    voracle = (PK * PK + (1 - PK * PK) / 2) / (1 - GAMMA)
    take_row([vopt, vgreedy, voracle, vopt - vgreedy,
              vopt / vgreedy - 1,
              (vopt - vgreedy) / (voracle - vgreedy),
              B[0, 0], E[0, 0]])
    assert vgreedy < vopt < voracle

    bound = []
    for i in range(8):
        maxfail = max(j for j in range(60) if E[i, j] > 0)
        bound.append(maxfail)
        take_row([i, maxfail, E[i, maxfail],
                  E[i, maxfail + 1]], exact_cols=(0, 1))
    assert bound[0] == 0      # one failure ends it

    # Still exploring: exact dict enumeration.
    dist = {(0, 0): 1.0}
    still = {}
    for k in range(1, 16):
        nd = {}
        for (i, j), pr in dist.items():
            if not cont[i, j]:
                continue
            pp = (1 + i) / (2 + i + j)
            nd[(i + 1, j)] = nd.get((i + 1, j), 0.0) \
                + pr * pp
            nd[(i, j + 1)] = nd.get((i, j + 1), 0.0) \
                + pr * (1 - pp)
        dist = nd
        still[k] = sum(pr for (i, j), pr in dist.items()
                       if cont[i, j])
    for k in KS:
        take_row([k, still[k], 1 - still[k]],
                 exact_cols=(0,))

    gam_nu = []
    for g in GAMS:
        nu = gittins(1, 1, g)
        gam_nu.append(nu)
        take_row([g, nu, nu - 0.5, nu - PK],
                 exact_cols=(0,))
    assert gam_nu == sorted(gam_nu)

    gstar = optimize.brentq(
        lambda g: gittins(1, 1, g) - PK, 0.01, 0.9,
        xtol=1e-10)
    take_row([gstar, gittins(1, 1, gstar)])

    # Finite horizon: exact memoised recursion.
    @lru_cache(maxsize=None)
    def fh_opt(i, j, t):
        if t == 0:
            return 0.0
        pp = (1 + i) / (2 + i + j)
        pull_u = pp + pp * fh_opt(i + 1, j, t - 1) \
            + (1 - pp) * fh_opt(i, j + 1, t - 1)
        return max(pull_u, PK + fh_opt(i, j, t - 1))

    @lru_cache(maxsize=None)
    def fh_index(i, j, t):
        if t == 0:
            return 0.0
        pp = (1 + i) / (2 + i + j)
        if cont[i, j]:
            return pp + pp * fh_index(i + 1, j, t - 1) \
                + (1 - pp) * fh_index(i, j + 1, t - 1)
        return PK + fh_index(i, j, t - 1)

    fh_rows = []
    for T in TS:
        vo, vi = fh_opt(0, 0, T), fh_index(0, 0, T)
        fh_rows.append((vo, vi))
        take_row([T, vo, vi, vo - vi, (vo - vi) / vo],
                 exact_cols=(0,))
    assert abs((fh_rows[0][0] - fh_rows[0][1])
               - (PK - 0.5)) < 1e-12

    mis_rows = []
    for ghat, gtrue in MIS:
        vpol = polvalue_sparse(ghat, gtrue)
        Et, _, _, _ = excess(gtrue, PK)
        vopt_t = (PK + Et[0, 0]) / (1 - gtrue)
        mis_rows.append((vpol, vopt_t))
        take_row([ghat, gtrue, vpol, vopt_t,
                  vopt_t - vpol,
                  (vopt_t - vpol) / vopt_t],
                 exact_cols=(0, 1))
    assert abs(mis_rows[3][0] - vgreedy) < 1e-9

    sw_rows = []
    for c in CS:
        vo, vi = switchvals_policy_iteration(c, cont)
        sw_rows.append((vo, vi))
        take_row([c, vo, vi, vo - vi, (vo - vi) / vo],
                 exact_cols=(0,))
    assert abs(sw_rows[0][0] - sw_rows[0][1]) < 1e-7
    assert abs(sw_rows[0][0] - vopt) < 1e-6

    expected_bools = [
        nu11 > PK,
        arm_nu[(5, 5)] < PK,
        arm_nu[(25, 25)] < arm_nu[(5, 5)],
        arm_nu[(5, 5)] < arm_nu[(1, 1)],
        vopt > vgreedy,
        vopt < voracle,
        bound[0] == 0,
        fh_rows[0][0] - fh_rows[0][1] > 0.09,
        (mis_rows[0][1] - mis_rows[0][0])
        / mis_rows[0][1] > 0.05,
        sw_rows[5][0] - sw_rows[5][1] > 0.07,
    ]
    for expected in expected_bools:
        take(1.0 if expected else 0.0, exact=True)

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against retirement-price "
          f"bisection with value iteration (script: "
          f"Dinkelbach on the stopping ratio), exact "
          f"recursion for finite horizon and occupation, "
          f"sparse linear solves for misspecified-"
          f"discount policies and policy iteration for "
          f"switching costs; index Beta(1,1) {nu11:.6f} "
          f"(bonus {nu11 - 0.5:.6f}) vs Beta(5,5) "
          f"{arm_nu[(5, 5)]:.6f} at the same mean 0.5, "
          f"known arm {PK}; optimal value {vopt:.6f} vs "
          f"greedy {vgreedy:.6f} vs oracle "
          f"{voracle:.6f} (gain "
          f"{100 * (vopt / vgreedy - 1):.4f}%, "
          f"{100 * (vopt - vgreedy) / (voracle - vgreedy):.4f}% "
          f"of the oracle gap); boundary failures "
          f"tolerated {bound}; crossover discount "
          f"{gstar:.6f}; deadline loss T=1 "
          f"{fh_rows[0][0] - fh_rows[0][1]:.6f}, T=3 "
          f"{fh_rows[2][0] - fh_rows[2][1]:.6f}; "
          f"misspecified (0.9 assumed, 0.5 true) loss "
          f"{100 * (mis_rows[0][1] - mis_rows[0][0]) / mis_rows[0][1]:.4f}%; "
          f"switching loss c=0.5 "
          f"{sw_rows[5][0] - sw_rows[5][1]:.6f} "
          f"({100 * (sw_rows[5][0] - sw_rows[5][1]) / sw_rows[5][0]:.4f}%); "
          f"inputs and booleans exact, other values "
          f"rel. tol. 1e-6).")


if __name__ == "__main__":
    main()
