#!/usr/bin/env python3
"""Independent witness for priority.m (multi-class M/G/1
priority queue, K = 4 classes: Cobham 1954 nonpreemptive
priority, Pollaczek-Khinchine FCFS, preemptive-resume,
Kleinrock conservation law, c-mu rule).

Independent routes, deliberately not the .m's code paths:
(1) Closed forms recomputed with NumPy cumulative sums
    (vectorised sigma / W0_k) instead of the .m's scalar
    loops; every printed number compared.
(2) Best priority order by itertools.permutations and,
    separately, by sorting on the c-mu index; the two
    must agree, and the brute-force optimum must be the
    printed order.
(3) The alpha where class-4 Wq = 50 by
    scipy.optimize.brentq instead of the .m's bisection.
(4) Hand case in exact fractions (fractions.Fraction):
    lam = [3/10, 1/5], E[S] = [1, 2], cv = [1, 1];
    rho = [3/10, 2/5], E[S^2] = [2, 8],
    W0 = (1/2)(3/5 + 8/5) = 11/10,
    Wq_1 = (11/10)/(7/10) = 11/7,
    Wq_2 = (11/10)/((7/10)(3/10)) = 110/21.
(5) Seeded discrete-event simulation of BOTH disciplines
    as a second, formula-free check: Poisson arrivals,
    gamma service times matching each class mean and cv
    (shape = 1/cv^2, scale = E[S]*cv^2), 600,000
    arrivals, NumPy default_rng seed 20261225, the same
    arrival/service stream for both disciplines (common
    random numbers), first 5% of arrivals discarded as
    warm-up. Simulated mean response per class must lie
    within 4 batch-means standard errors (40 batches) of
    the closed form. The simulation is the honest
    remainder: it checks the formulas, it does not
    replace them, and its tolerance is statistical, not
    exact.
(6) Structural identities on the printed values:
    conservation LHS = RHS; Little L = lam*T per class;
    nonpreemptive Wq strictly increasing in class;
    preemptive T_1 < nonpreemptive T_1 while
    preemptive T_4 > nonpreemptive T_4; FCFS Wq between
    class-3 and class-4 nonpreemptive Wq; best-order
    cost below given-order and FCFS cost; what-if Wq_4
    increasing in alpha; alpha_max * rho = 1.

The .m is run twice through mr.run_source; streams must
be identical and every printed number checked.
Prints PASS n/n.
"""
import itertools
import os
import sys
from collections import deque
from fractions import Fraction

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import mr  # noqa: E402

checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        print(f"FAIL: {msg}")
        sys.exit(1)


# ---- independent closed forms (NumPy, vectorised) ----
lam = np.array([0.24, 0.20, 0.16, 0.08])
ms = np.array([0.8, 1.2, 1.5, 2.0])
cv = np.array([0.5, 1.0, 1.5, 2.0])
cost = np.array([4.0, 9.0, 3.0, 6.0])
K = 4
rho = lam * ms
rhot = rho.sum()
es2 = (1 + cv ** 2) * ms ** 2
W0 = 0.5 * np.sum(lam * es2)
sigma = np.cumsum(rho)
sigma_prev = np.concatenate([[0.0], sigma[:-1]])


def wq_order(order, alpha=1.0):
    """Nonpreemptive Wq by class for a priority order."""
    out = np.empty(K)
    sp = 0.0
    for k in order:
        out[k] = alpha * W0 / ((1 - sp) * (1 - sp - alpha * rho[k]))
        sp += alpha * rho[k]
    return out


Wq = W0 / ((1 - sigma_prev) * (1 - sigma))
T = Wq + ms
Lq = lam * Wq
L = lam * T
Wqf = W0 / (1 - rhot)
W0k = np.cumsum(0.5 * lam * es2)
Tp = ms / (1 - sigma_prev) + W0k / ((1 - sigma_prev) * (1 - sigma))


def cost_rate(order):
    w = wq_order(order)
    return float(np.sum(cost * lam * (w + ms)))


perms = list(itertools.permutations(range(K)))
best = min(perms, key=cost_rate)
cmu_order = tuple(np.argsort(-(cost / ms)))
check(best == cmu_order, f"brute best {best} != c-mu order {cmu_order}")
cost_given = cost_rate((0, 1, 2, 3))
cost_best = cost_rate(best)
cost_fcfs = float(np.sum(cost * lam * (Wqf + ms)))
Wq_swap = wq_order((1, 0, 2, 3))
cost_swap = cost_rate((1, 0, 2, 3))

alpha_star = brentq(lambda a: wq_order((0, 1, 2, 3), a)[3] - 50.0,
                    1.0, 1.0 / rhot - 1e-9, xtol=1e-14)

# ---- hand case, exact fractions ----
hW0 = Fraction(11, 10)
hWq = [Fraction(11, 7), Fraction(110, 21)]
check(hW0 / (1 - Fraction(3, 10)) == hWq[0], "hand Wq1 fraction")
check(hW0 / ((1 - Fraction(3, 10)) * (1 - Fraction(7, 10))) == hWq[1],
      "hand Wq2 fraction")

expected = []
expected += [K] + list(lam) + list(ms) + list(cv) + list(cost)
expected += list(rho) + [rhot] + list(es2) + [W0] + list(sigma)
expected += list(Wq) + list(T) + list(Lq) + list(L)
expected += [L.sum(), L.sum() / lam.sum(),
             float(np.sum(rho * Wq)), rhot * W0 / (1 - rhot)]
expected += [Wqf] + list(Wqf + ms) + [float(np.sum(lam * (Wqf + ms)))]
expected += list(Tp) + list(Tp - ms) + [float(np.sum(lam * Tp))]
expected += list(cost / ms) + [cost_given]
expected += [k + 1 for k in best] + [cost_best,
                                     100 * (cost_given - cost_best) / cost_given,
                                     cost_fcfs]
for al in (1.05, 1.10, 1.15):
    expected += [al, al * rhot] + list(wq_order((0, 1, 2, 3), al))
expected += [1 / rhot, alpha_star, wq_order((0, 1, 2, 3), alpha_star)[3]]
expected += list(Wq_swap) + [cost_swap]
expected += [0.3, 0.2, 1.0, 2.0, 0.3, 0.4, float(hW0),
             float(hWq[0]), float(hWq[1]),
             float(hWq[0]) + 1.0, float(hWq[1]) + 2.0]
expected = [float(x) for x in expected]

# ---- run the .m twice through Taraz ----
with open(os.path.join(HERE, "priority.m")) as fh:
    SRC = fh.read()
outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(abs(got - want) <= 1e-9 * max(1.0, abs(want)),
          f"printed[{idx}] {got} != {want}")

# ---- structural identities on printed values ----
# Offsets: params 0..16, rho block 17..30, NP 31..50,
# FCFS 51..56, preemptive 57..65, c-mu 66..77,
# what-if 78..95, alpha 96..98, swap 99..103, hand 104..114.
check(abs(v[49] - v[50]) <= 1e-9 * v[50], "conservation LHS != RHS")
for k in range(K):
    check(abs(v[43 + k] - lam[k] * v[35 + k]) <= 1e-9 * v[43 + k],
          f"Little L class {k + 1}")
check(all(v[31 + k] < v[32 + k] for k in range(K - 1)),
      "NP Wq not increasing in class")
check(v[57] < v[35], "preemptive T1 not below NP T1")
check(v[60] > v[38], "preemptive T4 not above NP T4")
check(v[33] < v[51] < v[34], "FCFS Wq not between class 3 and 4 NP Wq")
check(v[75] < v[70] < v[77], "cost order best < given < FCFS violated")
check(v[83] < v[89] < v[95], "what-if Wq4 not increasing in alpha")
check(abs(v[96] * rhot - 1.0) <= 1e-9, "alpha_max * rho != 1")
check(abs(v[98] - 50.0) <= 1e-6, "Wq4 at alpha_star != 50")
check([int(x) for x in v[71:75]] == [k + 1 for k in cmu_order],
      "printed best order != c-mu order")

# ---- seeded discrete-event simulation, both disciplines ----
rng = np.random.default_rng(20261225)
N = 600_000
arr = np.cumsum(rng.exponential(1.0 / lam.sum(), N))
cls = rng.choice(K, N, p=lam / lam.sum())
svc = rng.gamma(1.0 / cv[cls] ** 2, ms[cls] * cv[cls] ** 2)
warm = N // 20


def simulate(preempt):
    queues = [deque() for _ in range(K)]
    resp = [[] for _ in range(K)]
    i = 0
    cur = None          # [class, arrival, idx]
    cur_end = np.inf
    while i < N or cur is not None or any(queues):
        next_arr = arr[i] if i < N else np.inf
        if cur is not None and cur_end <= next_arr:
            t = cur_end
            k, a, idx = cur
            if idx >= warm:
                resp[k].append(t - a)
            cur = None
            for kk in range(K):
                if queues[kk]:
                    a2, rem2, idx2 = queues[kk].popleft()
                    cur = [kk, a2, idx2]
                    cur_end = t + rem2
                    break
        elif i < N:
            t = next_arr
            k = int(cls[i])
            idx = i
            i += 1
            if cur is None:
                cur = [k, t, idx]
                cur_end = t + svc[idx]
            elif preempt and k < cur[0]:
                queues[cur[0]].appendleft((cur[1], cur_end - t, cur[2]))
                cur = [k, t, idx]
                cur_end = t + svc[idx]
            else:
                queues[k].append((t, svc[idx], idx))
        else:
            break
    return resp


for preempt, theory, name in ((False, T, "nonpreemptive"),
                              (True, Tp, "preemptive")):
    resp = simulate(preempt)
    for k in range(K):
        x = np.array(resp[k])
        batches = np.array([b.mean() for b in np.array_split(x, 40)])
        se = batches.std(ddof=1) / np.sqrt(40)
        dev = abs(x.mean() - theory[k])
        print(f"DES {name} class {k + 1}: sim T={x.mean():.4f} "
              f"theory={theory[k]:.4f} dev={dev:.4f} "
              f"batch-SE={se:.4f} n={len(x)}")
        check(dev <= 4 * se,
              f"DES {name} class {k + 1}: dev {dev:.4f} > 4*SE {4*se:.4f}")

print(f"PASS {checks}/{checks}")
