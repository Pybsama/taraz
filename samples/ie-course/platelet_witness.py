#!/usr/bin/env python3
"""Independent witness for platelet.m (step 620).

Recomputes everything from the constants parsed out of
platelet.m, with formulations written independently of
the sample: transitions by oldest-first consumption of
demand through the cohorts (the sample allocates the
leftover to the youngest cohorts), the exact optimum by
backward DP over itertools-enumerated age states, and
the same optimum certified a second way as the value of
the MDP linear program (maximise V_1(x0) subject to
V_t(x) <= immediate cost + expected V_{t+1} for every
state and feasible order, solved with HiGHS through
scipy.optimize.linprog).  Heuristic grids, the LIFO
optimum, the nonperishable relaxation bound (by memoised
recursion), day-1 policy structure, age-value examples
and all fourteen sensitivity scenarios are re-solved
here.  Flow balance (initial + ordered = demand met +
waste + terminal) and the component sum are checked as
identities.  The sample output comes from running mr.py
on platelet.m, or from a file path given as argv[1].
"""
import itertools
import os
import re
import subprocess
import sys
from functools import lru_cache

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "platelet.m")).read()

checks = 0
fails = []


def chk(name, got, want, tol=5e-6):
    global checks
    checks += 1
    if not (abs(float(got) - float(want)) <= tol):
        fails.append(f"{name}: got {got} want {want}")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.S | re.M)
    return [float(x) for x in
            m.group(1).replace("...", " ").replace(",", " ")
            .split()]


PAR0 = parse_vec("par0")          # T m CAP QMAX K c p th h tau
PROBS = np.array(parse_vec("probs"))
X0 = tuple(int(v) for v in parse_vec("x0"))
DVALS = np.arange(9, dtype=float)
assert len(PAR0) == 10 and len(PROBS) == 9


def build(par, dvals, probs, policy):
    """Age states and transitions by consuming demand
    oldest-first (FIFO) or youngest-first (LIFO).
    Arrays are [state, q, scenario]."""
    T, m, CAP, QMAX, K, c, p, theta, h, tau = par
    m, CAP, QMAX = int(m), int(CAP), int(QMAX)
    states = [s for s in itertools.product(
        range(CAP + 1), repeat=m - 1) if sum(s) <= CAP]
    index = {s: i for i, s in enumerate(states)}
    X = np.array(states, dtype=float)
    tot = X.sum(axis=1)
    n, nd = len(states), len(dvals)
    nxt = np.zeros((n, QMAX + 1, nd), dtype=int)
    waste = np.zeros((n, QMAX + 1, nd))
    short = np.zeros((n, QMAX + 1, nd))
    end = np.zeros((n, QMAX + 1, nd))
    for q in range(QMAX + 1):
        cohorts = np.column_stack([X, np.full(n, q)])
        coh_tot = tot + q
        for j, d in enumerate(dvals):
            left = cohorts.copy()
            rem = np.full(n, float(d))
            order = range(m) if policy > 0 else range(m - 1, -1, -1)
            for k in order:
                eaten = np.minimum(left[:, k], rem)
                left[:, k] -= eaten
                rem = rem - eaten
            ns = left[:, 1:]
            for i in range(n):
                key = tuple(int(v) for v in ns[i])
                nxt[i, q, j] = index.get(key, i)
            waste[:, q, j] = left[:, 0]
            short[:, q, j] = np.maximum(d - coh_tot, 0)
            end[:, q, j] = ns.sum(axis=1)
    imm = np.zeros((n, QMAX + 1))
    for q in range(QMAX + 1):
        imm[:, q] = ((K if q > 0 else 0) + c * q
                     + (p * short[:, q, :] + theta * waste[:, q, :]
                        + h * end[:, q, :]) @ probs)
        imm[tot + q > CAP, q] = 1e18
    return states, X, tot, nxt, waste, short, end, imm


def forward(qvmat, par, dvals, probs, tot, nxt, waste,
            short, end, i0):
    T = int(par[0])
    n = len(tot)
    dist = np.zeros(n)
    dist[i0] = 1.0
    met = np.zeros(8)
    for t in range(T):
        qv = qvmat[t]
        met[0] += dist @ qv
        met[1] += dist @ (qv > 0)
        ndist = np.zeros(n)
        for q in range(qvmat.max() + 1):
            mask = qv == q
            if not mask.any():
                continue
            for j in range(len(dvals)):
                met[2] += probs[j] * dist[mask] @ waste[mask, q, j]
                met[3] += probs[j] * dist[mask] @ short[mask, q, j]
                met[4] += probs[j] * dist[mask] @ end[mask, q, j]
                met[5] += probs[j] * dist[mask] @ (short[mask, q, j] > 0)
                np.add.at(ndist, nxt[mask, q, j], dist[mask] * probs[j])
        dist = ndist
    met[6] = dist @ tot
    met[7] = 1 - met[3] / (T * (dvals @ probs))
    return met


def solve_dp(par, dvals, probs, x0, policy=1):
    T, QMAX, tau = int(par[0]), int(par[3]), par[9]
    states, X, tot, nxt, waste, short, end, imm = build(
        par, dvals, probs, policy)
    i0 = states.index(tuple(x0))
    V = -tau * tot.copy()
    pol = np.zeros((T, len(states)), dtype=int)
    for t in range(T - 1, -1, -1):
        Q = np.column_stack(
            [imm[:, q] + V[nxt[:, q, :]] @ probs
             for q in range(QMAX + 1)])
        pol[t] = Q.argmin(axis=1)
        V = Q.min(axis=1)
    met = forward(pol, par, dvals, probs, tot, nxt,
                  waste, short, end, i0)
    comp = [par[4] * met[1], par[5] * met[0], par[6] * met[3],
            par[7] * met[2], par[8] * met[4], -tau * met[6]]
    out = [V[i0], pol[0, i0], met[0], met[1], met[2], met[3],
           met[4], met[5], met[6], met[7]] + comp
    return out, V, pol, states, X, tot, imm, nxt, waste, short, end, i0


def rule_qv(mode, a, b, par, X, tot):
    CAP, QMAX = int(par[2]), int(par[3])
    capq = np.minimum(QMAX, CAP - tot)
    if mode == 1:
        return np.clip(a - tot, 0, capq).astype(int)
    if mode == 2:
        return np.where(tot <= a,
                        np.clip(b - tot, 0, capq), 0).astype(int)
    if mode == 4:
        return np.minimum(a, capq).astype(int)
    return np.clip(a - (tot - X[:, 0]), 0, capq).astype(int)


def eval_rule(mode, a, b, par, probs, X, tot, imm, nxt, i0):
    T, tau = int(par[0]), par[9]
    qv = rule_qv(mode, a, b, par, X, tot)
    V = -tau * tot.copy()
    for _ in range(T):
        Vn = np.zeros(len(tot))
        for q in range(int(qv.max()) + 1):
            mask = qv == q
            if mask.any():
                Vn[mask] = imm[mask, q] + V[nxt[mask, q, :]] @ probs
        V = Vn
    return V[i0]


def np_bound(par, dvals, probs, tot0):
    """Nonperishable relaxation by memoised recursion."""
    T, CAP, QMAX = int(par[0]), int(par[2]), int(par[3])
    K, c, p, tau = par[4], par[5], par[6], par[9]

    @lru_cache(maxsize=None)
    def V(t, s):
        if t == T:
            return -tau * s
        return min(
            (K if q > 0 else 0) + c * q
            + sum(probs[j] * (p * max(dvals[j] - s - q, 0)
                              + V(t + 1, int(max(s + q - dvals[j], 0))))
                  for j in range(len(dvals)))
            for q in range(QMAX + 1) if s + q <= CAP)

    best_q = min(
        range(QMAX + 1),
        key=lambda q: (K if q > 0 else 0) + c * q
        + sum(probs[j] * (p * max(dvals[j] - tot0 - q, 0)
                          + V(1, int(max(tot0 + q - dvals[j], 0))))
              for j in range(len(dvals)))
        if tot0 + q <= CAP else 1e18)
    return V(0, tot0), best_q


def mdp_lp_value(par, dvals, probs, tot, nxt, imm, i0):
    """MDP value LP: maximise V_1(x0) s.t. for every
    (t, x, feasible q): V_t(x) - sum_d pr V_{t+1}(x')
    <= imm(x, q), with V_T(x) = -tau*|x| substituted."""
    T, QMAX, tau = int(par[0]), int(par[3]), par[9]
    n = len(tot)
    rows, cols, vals, rhs = [], [], [], []
    r = 0
    for t in range(T):
        for i in range(n):
            for q in range(QMAX + 1):
                if imm[i, q] >= 1e17:
                    continue
                rows.append(r); cols.append(t * n + i); vals.append(1.0)
                b = imm[i, q]
                if t == T - 1:
                    b += float((-tau * tot[nxt[i, q, :]]) @ probs)
                else:
                    for j in range(len(dvals)):
                        rows.append(r)
                        cols.append((t + 1) * n + nxt[i, q, j])
                        vals.append(-probs[j])
                rhs.append(b)
                r += 1
    A = coo_matrix((vals, (rows, cols)), shape=(r, T * n)).tocsr()
    cvec = np.zeros(T * n)
    cvec[i0] = -1.0
    res = linprog(cvec, A_ub=A, b_ub=np.array(rhs),
                  bounds=(None, None), method="highs")
    assert res.success, res.message
    return -res.fun


def main():
    if len(sys.argv) > 1:
        text = open(sys.argv[1]).read()
    else:
        text = subprocess.run(
            [sys.executable, os.path.join(ROOT, "mr.py"),
             os.path.join(HERE, "platelet.m")],
            capture_output=True, text=True, timeout=3600).stdout
    v = [float(x) for x in text.split()]
    pos = 0

    def take(n):
        nonlocal pos
        out = v[pos:pos + n]
        pos += n
        return out

    def cmp_block(name, want):
        got = take(len(want))
        for i, (g, wn) in enumerate(zip(got, want)):
            chk(f"{name}[{i}]", g, wn)

    T = int(PAR0[0])
    mean_d = DVALS @ PROBS
    var_d = (DVALS ** 2) @ PROBS - mean_d ** 2
    cdf = np.cumsum(PROBS)
    (out, V0, pol, states, X, tot, imm, nxt, waste,
     short, end, i0) = solve_dp(PAR0, DVALS, PROBS, X0)
    optcost = out[0]

    cmp_block("header par", PAR0)
    cmp_block("header x0", list(X0))
    cmp_block("header derived",
              [sum(X0), len(states), len(DVALS), mean_d,
               var_d, np.sqrt(var_d),
               np.sqrt(var_d) / mean_d])
    cmp_block("dvals", DVALS.tolist())
    cmp_block("probs", PROBS.tolist())
    cmp_block("cdf", cdf.tolist())

    cmp_block("optimum", out)
    cmp_block("optimum derived",
              [sum(out[10:16]), out[4] / out[2], out[5] / T,
               out[4] / T, out[7] / T, out[6] / T])
    chk("component sum = optimum", sum(out[10:16]), optcost)
    chk("flow balance initial+ordered = met+waste+terminal",
        sum(X0) + out[2],
        T * mean_d - out[5] + out[4] + out[8], tol=1e-6)
    chk("MDP LP value = DP optimum",
        mdp_lp_value(PAR0, DVALS, PROBS, tot, nxt, imm, i0),
        optcost, tol=1e-4)

    bnd, bndq = np_bound(PAR0, DVALS, PROBS, sum(X0))
    cmp_block("bound", [bnd, optcost - bnd,
                        100 * (optcost - bnd) / optcost, bndq])
    chk("bound below optimum", 1 if bnd < optcost else 0, 1)

    lout = solve_dp(PAR0, DVALS, PROBS, X0, policy=-1)[0]
    cmp_block("LIFO", [lout[0], lout[1], lout[4], lout[5],
                       lout[9], lout[3], lout[2],
                       lout[0] - optcost,
                       100 * (lout[0] - optcost) / optcost,
                       lout[4] / out[4], lout[5] / out[5]])

    for tt in range(13):
        qs = pol[0][tot == tt]
        cmp_block(f"policy tot={tt}",
                  [tt, len(qs), qs.min(), qs.max(),
                   int((qs > 0).sum()), qs.mean()])

    for e in [(6, 0, 0), (0, 6, 0), (0, 0, 6), (3, 2, 1),
              (1, 2, 3), (5, 0, 0), (0, 0, 5), (0, 0, 0)]:
        idx = states.index(e)
        cmp_block(f"age {e}", list(e) + [V0[idx], pol[0, idx]])

    scurve = []
    for S in range(15):
        cc = eval_rule(1, S, 0, PAR0, PROBS, X, tot, imm, nxt, i0)
        scurve.append(cc)
        cmp_block(f"S curve {S}",
                  [S, cc, cc - optcost,
                   100 * (cc - optcost) / optcost])
    bestS = int(np.argmin(scurve))

    pers = []
    bestss = (1e100, 0, 0)
    for s in range(13):
        row = [(eval_rule(2, s, S, PAR0, PROBS, X, tot,
                          imm, nxt, i0), S)
               for S in range(s + 1, 15)]
        rowbest, rowS = min(row)
        pers.append((rowS, rowbest))
        if rowbest < bestss[0]:
            bestss = (rowbest, s, rowS)

    fractile = (PAR0[6] - PAR0[5]) / (PAR0[6] - PAR0[5]
                                       + PAR0[5] + PAR0[7])
    S_cf = next(S for S in range(9) if cdf[S] >= fractile)
    eff = [(eval_rule(5, S, 0, PAR0, PROBS, X, tot, imm, nxt, i0), S)
           for S in range(15)]
    bestSeff = min(eff)[1]

    hspec = [(1, bestS, 0, 0), (2, bestss[1], bestss[2], bestss[2]),
             (1, S_cf, 0, fractile), (4, 4, 0, 0),
             (5, bestSeff, 0, 0)]
    for hh, (mode, a, bpar, bprint) in enumerate(hspec, start=1):
        hcost = eval_rule(mode, a, bpar, PAR0, PROBS, X,
                          tot, imm, nxt, i0)
        qv = rule_qv(mode, a, bpar, PAR0, X, tot)
        met = forward(np.tile(qv, (T, 1)), PAR0, DVALS,
                      PROBS, tot, nxt, waste, short, end, i0)
        cmp_block(f"H{hh}",
                  [hh, a, bprint, hcost, hcost - optcost,
                   100 * (hcost - optcost) / optcost,
                   met[2], met[3], met[7], met[1], met[0], met[6]])
        chk(f"H{hh} cost above optimum",
            1 if hcost > optcost else 0, 1)

    for s in range(13):
        cmp_block(f"best sS s={s}", [s, pers[s][0], pers[s][1]])

    scen_defs = []
    def mod(idx, val):
        p = list(PAR0); p[idx] = val; return p
    scen_defs = [
        (mod(4, 0), DVALS, PROBS, X0),
        (mod(4, 36), DVALS, PROBS, X0),
        (mod(6, 110), DVALS, PROBS, X0),
        (mod(6, 27.5), DVALS, PROBS, X0),
        (mod(7, 20), DVALS, PROBS, X0),
        (mod(1, 3), DVALS, PROBS, (3, 3)),
        (mod(1, 5), DVALS, PROBS, (3, 2, 1, 0)),
        (PAR0, DVALS + 1, PROBS, X0),
        (PAR0, DVALS,
         np.array([.01, .04, .10, .18, .24, .20, .13, .07, .03]), X0),
        (mod(2, 10), DVALS, PROBS, X0),
        (mod(3, 6), DVALS, PROBS, X0),
        (PAR0, DVALS, PROBS, (6, 0, 0)),
        (mod(9, 0), DVALS, PROBS, X0),
        (mod(5, 12), DVALS, PROBS, X0),
    ]
    for scen, (par, dv, pr, xs) in enumerate(scen_defs, start=1):
        sout = solve_dp(par, dv, pr, xs)[0]
        cmp_block(f"scen{scen}",
                  [scen, sout[0], sout[1], sout[4], sout[5],
                   sout[9], sout[3], sout[2], sout[8]])

    chk("all printed values consumed", pos, len(v))
    if fails:
        print("FAIL", len(fails), "of", checks)
        for f_ in fails[:30]:
            print(" ", f_)
        return 1
    print(f"PASS {checks}/{checks}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
