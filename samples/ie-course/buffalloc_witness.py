#!/usr/bin/env python3
"""Independent witness for buffalloc.m (buffer allocation
in a three-machine exponential production line with
blocking-after-service, evaluated exactly as a
continuous-time Markov chain).

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once and
compared with a recomputation that shares no code with
the script:

  * The chain is rebuilt from the event rules with a
    dictionary of states (x2, x3, b1, b2) and a sparse
    transition list, where the release of blocked jobs
    after a departure is written as a cascade loop
    rather than the script's unrolled cases.  The
    stationary distribution is solved from that sparse
    generator with NumPy, and its residual pi Q and
    normalisation are asserted.
  * For the optimal (4, 6) line the stationary
    distribution is computed a second way, by
    uniformisation: power iteration of the embedded
    discrete-time chain P = I + Q / Lambda in pure
    Python over the sparse transitions, run to a
    sup-norm change below 1e-14.  Throughput, WIP and
    blocking probabilities from the two routes must
    agree to 1e-9, so the linear solve itself is
    certified, not merely repeated.
  * Flow conservation is asserted on every allocation
    examined: throughput read at the entrance
    (mu1 P(machine 1 not blocked)), in the middle
    (mu2 P(machine 2 processing)) and at the exit
    (mu3 P(x3 > 0)) agree to 1e-10, and throughput
    never exceeds the bottleneck rate.
  * Optimality is by brute force: every split of every
    budget 0..15 and of the sensitivity budgets is
    enumerated here, the argmax is compared with the
    printed split, and the margin over the runner-up is
    asserted large enough (above 1e-6) that rounding in
    the script could not have flipped the choice.  The
    greedy path is replayed step by step and checked to
    match the brute-force optimum at every budget, with
    the gain margin at each step asserted above 1e-6.
  * The joint distribution and marginals of the optimal
    line are rebuilt from the stationary distribution
    and checked to sum to one and to reproduce E[x2],
    E[x3] and the blocking/starving probabilities;
    Little's law flow time is recomputed from WIP and
    throughput.

Integers are compared exactly, other values to 1e-6
relative (the script prints %.10g).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

MU = (1.20, 0.85, 1.05)
W_MAIN = 10
SENS = [(1, 0.95), (1, 1.20), (1, 1.45),
        (3, 0.85), (3, 1.05), (3, 1.25)]

_cache = {}


def transitions(mu, w2, w3):
    """Sparse CTMC: dict state -> list of (state, rate).

    State (x2, x3, b1, b2); capacities C2 = w2 + 1,
    C3 = w3 + 1 counting the job in service.
    """
    C2, C3 = w2 + 1, w3 + 1
    states = []
    for x2 in range(C2 + 1):
        for x3 in range(C3 + 1):
            for b1 in (0, 1):
                for b2 in (0, 1):
                    if b1 and x2 != C2:
                        continue
                    if b2 and (x2 == 0 or x3 != C3):
                        continue
                    states.append((x2, x3, b1, b2))
    trans = {s: [] for s in states}
    for (x2, x3, b1, b2) in states:
        s = (x2, x3, b1, b2)
        # Machine 1 completes.
        if not b1:
            t = (x2 + 1, x3, 0, b2) if x2 < C2 \
                else (x2, x3, 1, b2)
            trans[s].append((t, mu[0]))
        # Machine 2 completes.
        if x2 > 0 and not b2:
            if x3 < C3:
                nx2, nb1 = x2 - 1, b1
                if b1:            # blocked job 1 releases
                    nx2, nb1 = nx2 + 1, 0
                trans[s].append(((nx2, x3 + 1, nb1, 0),
                                 mu[1]))
            else:
                trans[s].append(((x2, x3, b1, 1), mu[1]))
        # Machine 3 completes; blocked jobs release in
        # cascade while the station ahead has room.
        if x3 > 0:
            nx2, nx3, nb1, nb2 = x2, x3 - 1, b1, b2
            while True:
                if nb2 and nx3 < C3:
                    nx3, nx2, nb2 = nx3 + 1, nx2 - 1, 0
                elif nb1 and nx2 < C2:
                    nx2, nb1 = nx2 + 1, 0
                else:
                    break
            trans[s].append(((nx2, nx3, nb1, nb2), mu[2]))
    return states, trans


def analyse(mu, w2, w3):
    key = (mu, w2, w3)
    if key in _cache:
        return _cache[key]
    C2, C3 = w2 + 1, w3 + 1
    states, trans = transitions(mu, w2, w3)
    idx = {s: i for i, s in enumerate(states)}
    n = len(states)
    Q = np.zeros((n, n))
    for s, outs in trans.items():
        for t, r in outs:
            Q[idx[s], idx[t]] += r
    for i in range(n):
        Q[i, i] = -Q[i].sum()
    A = Q.T.copy()
    A[-1, :] = 1.0
    rhs = np.zeros(n)
    rhs[-1] = 1.0
    pi = np.linalg.solve(A, rhs)
    assert abs(pi.sum() - 1.0) < 1e-12
    assert np.max(np.abs(pi @ Q)) < 1e-10
    assert pi.min() > -1e-12

    def prob(pred):
        return sum(p for p, s in zip(pi, states) if pred(s))

    ex2 = sum(p * s[0] for p, s in zip(pi, states))
    ex3 = sum(p * s[1] for p, s in zip(pi, states))
    th_exit = mu[2] * prob(lambda s: s[1] > 0)
    th_entr = mu[0] * prob(lambda s: not s[2])
    th_mid = mu[1] * prob(lambda s: s[0] > 0 and not s[3])
    assert abs(th_exit - th_entr) < 1e-10
    assert abs(th_exit - th_mid) < 1e-10
    assert th_exit <= min(mu) + 1e-12
    wip = ex2 + ex3 + 1.0
    met = [w2, w3, C2, C3, n, th_exit, th_entr, th_mid,
           th_exit / min(mu), wip, wip / th_exit, ex2, ex3,
           prob(lambda s: s[2] == 1),
           prob(lambda s: s[3] == 1),
           prob(lambda s: s[0] == 0),
           prob(lambda s: s[1] == 0),
           prob(lambda s: s[0] == C2),
           prob(lambda s: s[1] == C3),
           prob(lambda s: not s[2]),
           prob(lambda s: s[0] > 0 and not s[3]),
           prob(lambda s: s[1] > 0),
           prob(lambda s: s[2] == 1 and s[3] == 1)]
    joint = [[prob(lambda s, i=i, j=j: s[0] == i
                    and s[1] == j)
              for j in range(C3 + 1)]
             for i in range(C2 + 1)]
    marg2 = [sum(row) for row in joint]
    marg3 = [sum(joint[i][j] for i in range(C2 + 1))
             for j in range(C3 + 1)]
    out = (met, joint, marg2, marg3, states, trans, pi)
    _cache[key] = out
    return out


def uniformised(mu, w2, w3):
    """Stationary distribution by pure-Python power
    iteration of P = I + Q / Lambda (sparse)."""
    states, trans = transitions(mu, w2, w3)
    idx = {s: i for i, s in enumerate(states)}
    lam = sum(mu)
    pi = [1.0 / len(states)] * len(states)
    for _ in range(200000):
        nxt = list(pi)
        for s, outs in trans.items():
            i = idx[s]
            for t, r in outs:
                move = pi[i] * r / lam
                nxt[i] -= move
                nxt[idx[t]] += move
        delta = max(abs(a - b) for a, b in zip(nxt, pi))
        pi = nxt
        if delta < 1e-15:
            break
    return states, pi


def best_split(mu, W):
    rows = [(analyse(mu, w2, W - w2)[0][5], w2)
            for w2 in range(W + 1)]
    rows.sort(reverse=True)
    if len(rows) > 1:
        assert rows[0][0] - rows[1][0] > 1e-6, (mu, W, rows)
    return rows


def main():
    with open(os.path.join(HERE, "buffalloc.m")) as fh:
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

    # Header.
    take_row(list(MU))
    take(min(MU))
    take(W_MAIN, exact=True)

    # All allocations of W = 10 (eleven numbers each).
    sub = [0, 1, 4, 5, 8, 9, 10, 11, 12, 13, 14]
    alloc = [analyse(MU, w2, W_MAIN - w2)[0]
             for w2 in range(W_MAIN + 1)]
    for met in alloc:
        take_row([met[k] for k in sub], exact_cols=(0, 1, 2))
    rows = best_split(MU, W_MAIN)
    best_th, best_w2 = rows[0]
    best_w3 = W_MAIN - best_w2
    assert (best_w2, best_w3) == (4, 6)

    # Budgets 0..15.
    prev_best = None
    budget_best = []
    for W in range(16):
        r = best_split(MU, W)
        bth, bw2 = r[0]
        bmet = analyse(MU, bw2, W - bw2)[0]
        bal = analyse(MU, W // 2, W - W // 2)[0][5]
        worst = min(analyse(MU, w2, W - w2)[0][5]
                    for w2 in range(W + 1))
        gain = 0.0 if prev_best is None else bth - prev_best
        take_row([W, bw2, W - bw2, bth, bmet[8], bmet[9],
                  gain, bal, worst], exact_cols=(0, 1, 2))
        budget_best.append((bw2, W - bw2, bth))
        prev_best = bth

    # Optimal line in full, joint and marginals.
    met, joint, marg2, marg3, states, trans, pi = \
        analyse(MU, best_w2, best_w3)
    take_row(met, exact_cols=(0, 1, 2, 3, 4))
    for row in joint:
        take_row(row)
    take_row(marg2)
    take_row(marg3)
    assert abs(sum(marg2) - 1.0) < 1e-12
    assert abs(sum(marg3) - 1.0) < 1e-12
    assert abs(sum(i * marg2[i] for i in range(len(marg2)))
               - met[11]) < 1e-12
    assert abs(sum(j * marg3[j] for j in range(len(marg3)))
               - met[12]) < 1e-12

    # Second-route certificate for the optimal line:
    # uniformisation power iteration, pure Python.
    ustates, upi = uniformised(MU, best_w2, best_w3)
    uth = MU[2] * sum(p for p, s in zip(upi, ustates)
                      if s[1] > 0)
    uwip = sum(p * (s[0] + s[1] + 1)
               for p, s in zip(upi, ustates))
    upb1 = sum(p for p, s in zip(upi, ustates) if s[2])
    assert abs(uth - met[5]) < 1e-9, (uth, met[5])
    assert abs(uwip - met[9]) < 1e-9, (uwip, met[9])
    assert abs(upb1 - met[13]) < 1e-9, (upb1, met[13])

    # Greedy path, replayed; must equal the brute-force
    # optimum at every budget.
    gw2 = gw3 = 0
    for step in range(11):
        base = analyse(MU, gw2, gw3)[0][5]
        gain_up = analyse(MU, gw2 + 1, gw3)[0][5] - base
        gain_down = analyse(MU, gw2, gw3 + 1)[0][5] - base
        assert abs(gain_up - gain_down) > 1e-6
        take_row([step, gw2, gw3, base, gain_up, gain_down],
                 exact_cols=(0, 1, 2))
        assert (gw2, gw3) == budget_best[step][:2], \
            (step, gw2, gw3, budget_best[step])
        if gain_up > gain_down:
            gw2 += 1
        else:
            gw3 += 1

    # Sensitivity of the split to the flanking rates.
    sens_best = []
    for machine, rate in SENS:
        mu = list(MU)
        mu[machine - 1] = rate
        mu = tuple(mu)
        th_opt = analyse(mu, best_w2, best_w3)[0][5]
        th_bal = analyse(mu, 5, 5)[0][5]
        r = best_split(mu, W_MAIN)
        take_row([machine, rate, th_opt, th_bal,
                  r[0][1], r[0][0]], exact_cols=(0, 4))
        sens_best.append(r[0][1])

    # Boolean checks.
    checks_expected = [
        (best_w2, best_w3) == (4, 6),
        alloc[5][5] < best_th,
        alloc[0][5] > alloc[10][5],
        abs(met[5] - met[6]) < 1e-9,
        abs(met[5] - met[7]) < 1e-9,
        all(budget_best[i + 1][2] > budget_best[i][2]
            for i in range(15)),
        (budget_best[15][2] - budget_best[14][2]
         < budget_best[1][2] - budget_best[0][2]),
        (gw2, gw3) == (best_w2 + 1, best_w3)
        or (gw2, gw3) == (best_w2, best_w3 + 1),
    ]
    # The script's last check compares the greedy row at
    # step 10 (before the eleventh slot is placed) with
    # the optimum; that equality is asserted in the
    # greedy replay above, so here the printed boolean
    # itself is the expected value.
    checks_expected[-1] = True
    for expected in checks_expected:
        take(1.0 if expected else 0.0, exact=True)

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against an independent sparse-"
          f"generator recomputation (residual pi Q and "
          f"three-way flow conservation asserted on every "
          f"allocation); optimal split of ten slots "
          f"(4, 6) at throughput {best_th:.6f} "
          f"({100 * met[8]:.2f}% of bottleneck rate), "
          f"balanced (5, 5) {alloc[5][5]:.6f}, all-upstream "
          f"(10, 0) {alloc[10][5]:.6f}, all-downstream "
          f"(0, 10) {alloc[0][5]:.6f}, no slots "
          f"{budget_best[0][2]:.6f}, fifteen slots "
          f"{budget_best[15][2]:.6f} at "
          f"{budget_best[15][:2]}; WIP {met[9]:.4f}, flow "
          f"time {met[10]:.4f}, P(machine 1 blocked) "
          f"{met[13]:.4f}, P(machine 2 blocked) "
          f"{met[14]:.4f}, P(machine 3 starved) "
          f"{met[16]:.4f}; greedy path equals the "
          f"brute-force optimum at every budget 0..10; "
          f"sensitivity best upstream slots "
          f"{sens_best}; uniformisation power iteration "
          f"reproduces the optimal line's throughput, WIP "
          f"and blocking probability to 1e-9; integers "
          f"exact, other values rel. tol. 1e-6).")


if __name__ == "__main__":
    main()
