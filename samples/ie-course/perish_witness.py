#!/usr/bin/env python3
"""Independent witness for perish.m (perishable
inventory, fixed lifetime m = 3, periodic-review
order-up-to S, FIFO issuing, outdating and lost
sales; Poisson demand mean 4, h = 1, waste cost
theta = 6, shortage penalty pen = 19; optimal S
in the order-up-to class against the
nonperishable counterpart, the cumulative-demand
waste approximation and LIFO issuing; lifetime,
dispersion and theta sweeps).

Parameters are parsed out of perish.m and
cross-checked against the constants below.  Every
printed value is recomputed by a different route
than the script's dense transition matrix, its
leftover-allocation transition construction and
its power iteration:

  * the age-vector chain is rebuilt from tuple
    states by simulating demand consumption
    cohort by cohort (oldest first for FIFO,
    youngest first for LIFO; the script instead
    allocates leftover stock), assembled as a
    scipy sparse matrix, and the stationary law
    is found by sparse linear solve (power
    iteration on the sparse matrix only for the
    largest m = 6 chains);
  * certificates on every evaluation: transition
    rows sum to 1, stationary residual, flow
    balance E[order] = E[D] - E[lost] + E[waste],
    and E[lost] = E[(D-S)^+] read directly off
    the demand pmf;
  * optimality brackets on every grid search
    (base, LIFO, each lifetime, each dispersion
    law, each theta) and the nonperishable
    critical-fractile bracket;
  * the cumulative-demand approximation from an
    m-fold convolution of the demand pmf (the
    script uses a Poisson(m*mu) pmf) and its
    overstatement against exact waste on every
    printed row;
  * seeded Monte Carlo simulation, 4,000
    replicas x 2,500 kept periods after warmup,
    for FIFO and LIFO at the base optimum, m = 2
    at S = 8 and the negative-binomial law at
    its optimum: waste, lost, ending stock and
    cost each within 5 replica standard errors;
  * 30 seeded random instances (m, S, demand
    pmf, issuing rule): sparse-solve stationary
    metrics against dense power iteration.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import itertools
import math
import os
import random
import re
import subprocess
import sys

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, eye
from scipy.sparse.linalg import spsolve
from scipy.stats import binom, nbinom, poisson

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "perish.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def scalar(name):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found")
    return float(m_.group(1))


MU = scalar("mu_d")
M_LIFE = int(scalar("m_life"))
H = scalar("h")
THETA = scalar("theta")
PEN = scalar("pen")
DMAX = int(scalar("dmax"))
check((MU, M_LIFE, H, THETA, PEN, DMAX)
      == (4.0, 3, 1.0, 6.0, 19.0, 20),
      "parameters disagree with constants")


def demand_law(law):
    if law == 1:
        return np.array([4]), np.array([1.0])
    if law == 2:
        d = np.arange(9)
        return d, binom.pmf(d, 8, 0.5)
    if law == 3:
        d = np.arange(DMAX + 1)
        p = poisson.pmf(d, MU)
        return d, p / p.sum()
    if law == 4:
        d = np.arange(81)
        p = nbinom.pmf(d, 2, 1 / 3)
        return d, p / p.sum()
    return np.array([0, 8]), np.array([0.5, 0.5])


DVALS, PROBS = demand_law(3)
MEAN_D = float(DVALS @ PROBS)
VAR_D = float(DVALS**2 @ PROBS - MEAN_D**2)
TAIL = 1 - float(poisson.pmf(DVALS, MU).sum())
check(abs(PROBS.sum() - 1) < 1e-14, "demand pmf mass")
check(TAIL < 1e-8, "discarded Poisson tail below 1e-8")


# --- independent evaluator: tuple states, demand
# consumption, sparse chain, linear solve --------
def evaluate(S, m, dvals, probs, policy=1,
             certify=True):
    """Stationary [waste, lost, ending, order]
    for order-up-to S, lifetime m, policy +1 FIFO
    / -1 LIFO.  Returns (metrics, info)."""
    mean_d = float(dvals @ probs)
    lost_exact = float(np.maximum(dvals - S, 0)
                       @ probs)
    if m == 1:
        waste = float(np.maximum(S - dvals, 0) @ probs)
        metrics = np.array([waste, lost_exact, 0.0,
                            float(S)])
        if certify:
            check(abs(metrics[3] - (mean_d
                  - metrics[1] + metrics[0])) < 1e-12,
                  f"flow balance m=1 S={S}")
        return metrics, {"n": 1, "pi": np.array([1.0]),
                         "order_qty": np.array([float(S)])}
    states = [s for s in itertools.product(
        range(S + 1), repeat=m - 1) if sum(s) <= S]
    n = len(states)
    base = S + 1
    powers = base ** np.arange(m - 1)
    lookup = -np.ones(base ** (m - 1), dtype=int)
    for i, s in enumerate(states):
        lookup[int(np.dot(s, powers))] = i
    cohorts = np.zeros((n, m), dtype=float)
    cohorts[:, :m - 1] = np.array(states, dtype=float)
    cohorts[:, m - 1] = S - cohorts[:, :m - 1].sum(1)
    rows, cols, data = [], [], []
    rew = np.zeros((n, 3))
    consume_order = (range(m) if policy > 0
                     else range(m - 1, -1, -1))
    for d, p in zip(dvals, probs):
        if p < 1e-15:
            continue
        left = cohorts.copy()
        rem = np.full(n, float(d))
        for k in consume_order:
            take = np.minimum(left[:, k], rem)
            left[:, k] -= take
            rem -= take
        ns = left[:, 1:]
        code = (ns @ powers).astype(int)
        ni = lookup[code]
        rows.append(np.arange(n))
        cols.append(ni)
        data.append(np.full(n, p))
        rew[:, 0] += p * left[:, 0]
        rew[:, 1] += p * rem
        rew[:, 2] += p * ns.sum(1)
    P = coo_matrix((np.concatenate(data),
                    (np.concatenate(rows),
                     np.concatenate(cols))),
                   shape=(n, n)).tocsr()
    pi = None
    if n <= 800:
        A = (eye(n, format="lil") - P.T.tolil())
        A[-1, :] = 1.0
        rhs = np.zeros(n)
        rhs[-1] = 1.0
        cand = spsolve(A.tocsr(), rhs)
        if np.all(np.isfinite(cand)) and \
                np.max(np.abs(cand @ P - cand)) < 1e-10:
            pi = cand
    if pi is None:
        # Singular system (periodic chain, e.g.
        # constant demand): lazy power iteration
        # from the empty state, the cycle average.
        pi = np.zeros(n)
        pi[lookup[0]] = 1.0
        for _ in range(20000):
            new = 0.5 * pi + 0.5 * (pi @ P)
            if np.max(np.abs(new - pi)) < 1e-14:
                pi = new
                break
            pi = new
    metrics = np.array([pi @ rew[:, 0], pi @ rew[:, 1],
                        pi @ rew[:, 2],
                        pi @ cohorts[:, m - 1]])
    if certify:
        check(np.max(np.abs(np.asarray(P.sum(1)).ravel()
                            - 1)) < 1e-12,
              f"transition rows S={S} m={m} pol={policy}")
        check(np.max(np.abs(pi @ P - pi)) < 1e-10,
              f"stationary residual S={S} m={m}")
        check(abs(pi.sum() - 1) < 1e-12
              and pi.min() > -1e-12,
              f"stationary law S={S} m={m}")
        check(abs(metrics[3] - (mean_d - metrics[1]
                  + metrics[0])) < 1e-9,
              f"flow balance S={S} m={m} pol={policy}")
        check(abs(metrics[1] - lost_exact) < 1e-12,
              f"lost = E[(D-S)+] S={S} m={m}")
    return metrics, {"n": n, "pi": pi,
                     "order_qty": cohorts[:, m - 1],
                     "P": P, "rew": rew,
                     "cohorts": cohorts}


def cost_of(metrics, theta=THETA):
    return H * metrics[2] + theta * metrics[0] \
        + PEN * metrics[1]


expected = [MU, M_LIFE, H, THETA, PEN, DMAX, MEAN_D,
            VAR_D, math.sqrt(VAR_D),
            math.sqrt(VAR_D) / MEAN_D, PROBS[0], TAIL]

# --- base table and optimum -----------------------
s_grid = list(range(13))
base = {}
for S in s_grid:
    base[S], _ = evaluate(S, M_LIFE, DVALS, PROBS, 1)
base_cost = {S: cost_of(base[S]) for S in s_grid}
for S in s_grid:
    if S >= 2:
        w, lost, end, order = base[S]
        expected += [S, base_cost[S], w, lost, end,
                     order, 1 - lost / MEAN_D,
                     float(PROBS[DVALS > S].sum()),
                     w / order, H * end, THETA * w,
                     PEN * lost]
s_star = min(s_grid, key=lambda S: base_cost[S])
check(base_cost[s_star] <= base_cost[s_star - 1]
      and base_cost[s_star] <= base_cost[s_star + 1],
      "base optimum neighbours")
w, lost, end, order = base[s_star]
expected += [s_star, base_cost[s_star], w, lost,
             1 - lost / MEAN_D, end, order,
             base_cost[s_star - 1],
             base_cost[s_star + 1],
             base_cost[s_star] - base_cost[s_star - 1],
             base_cost[s_star + 1] - base_cost[s_star]]

# --- nonperishable counterpart --------------------
end_np = {S: float(np.maximum(S - DVALS, 0) @ PROBS)
          for S in s_grid}
cost_np = {S: H * end_np[S] + PEN * base[S][1]
           for S in s_grid}
s_np = min(s_grid, key=lambda S: cost_np[S])
cdf = np.cumsum(PROBS)
check(cdf[s_np - 1] < PEN / (PEN + H) <= cdf[s_np],
      "nonperishable fractile bracket")
expected += [s_np, cost_np[s_np], end_np[s_np],
             base[s_np][1], PEN / (PEN + H), cdf[s_np],
             cdf[s_np - 1], s_np - s_star,
             base_cost[s_np], base[s_np][0],
             base_cost[s_np] - base_cost[s_star],
             100 * (base_cost[s_np] / base_cost[s_star]
                    - 1),
             cost_np[s_star],
             base_cost[s_star] - cost_np[s_star]]

# --- cumulative-demand approximation --------------
dm_pmf = PROBS.copy()
for _ in range(M_LIFE - 1):
    dm_pmf = np.convolve(dm_pmf, PROBS)
dm_vals = np.arange(len(dm_pmf))
pois_dm = poisson.pmf(np.arange(61), M_LIFE * MU)
pois_dm = pois_dm / pois_dm.sum()
for S in (5, 7, 8, 10):
    approx_conv = float(np.maximum(S - dm_vals, 0)
                        @ dm_pmf)
    approx = float(np.maximum(S - np.arange(61), 0)
                   @ pois_dm)
    check(abs(approx - approx_conv) < 1e-7,
          f"cumulative approx convolution S={S}")
    check(approx > base[S][0],
          f"cumulative approx overstates S={S}")
    exact_w = base[S][0]
    expected += [S, exact_w, approx, approx / exact_w,
                 100 * (approx / exact_w - 1)]

# --- LIFO -----------------------------------------
lifo = {}
for S in s_grid:
    lifo[S], _ = evaluate(S, M_LIFE, DVALS, PROBS, -1)
lifo_cost = {S: cost_of(lifo[S]) for S in s_grid}
for S in s_grid:
    if 5 <= S <= 10:
        w, lost, end, order = lifo[S]
        expected += [S, lifo_cost[S], w, lost, end,
                     order, 1 - lost / MEAN_D]
s_lifo = min(s_grid, key=lambda S: lifo_cost[S])
check(lifo_cost[s_lifo] <= lifo_cost[s_lifo - 1]
      and lifo_cost[s_lifo] <= lifo_cost[s_lifo + 1],
      "LIFO optimum neighbours")
check(all(abs(lifo[S][1] - base[S][1]) < 1e-12
          for S in s_grid),
      "lost sales identical under FIFO and LIFO")
expected += [s_lifo, lifo_cost[s_lifo],
             lifo[s_lifo][0],
             1 - lifo[s_lifo][1] / MEAN_D,
             lifo_cost[s_star], lifo[s_star][0],
             lifo[s_star][0] / base[s_star][0],
             lifo_cost[s_lifo] - base_cost[s_star],
             100 * (lifo_cost[s_lifo]
                    / base_cost[s_star] - 1)]

# --- lifetime sweep -------------------------------
m_rows = {}
waste8_m1 = None
for m_s in range(1, 7):
    grid = list(range(12)) if m_s <= 5 \
        else list(range(6, 11))
    rows = {}
    for S in grid:
        rows[S], _ = evaluate(S, m_s, DVALS, PROBS, 1)
    costs = {S: cost_of(rows[S]) for S in grid}
    s_best = min(grid, key=lambda S: costs[S])
    check(costs[s_best] <= costs[s_best - 1]
          and costs[s_best] <= costs[s_best + 1],
          f"lifetime m={m_s} optimum neighbours")
    if m_s == 1:
        waste8_m1 = rows[8][0]
        check(abs(rows[8][0] - end_np[8]) < 1e-12,
              "m=1 waste equals E[(S-D)+]")
    m_rows[m_s] = (s_best, costs[s_best], rows[s_best],
                   rows[8][0], costs[8])
    w, lost, end, order = rows[s_best]
    expected += [m_s, s_best, costs[s_best], w, lost,
                 1 - lost / MEAN_D, end, order,
                 w / order, rows[8][0], costs[8],
                 rows[8][0] / waste8_m1]
check(all(m_rows[m][3] > m_rows[m + 1][3]
          for m in range(1, 6)),
      "waste at S=8 strictly decreasing in m")

# --- dispersion sweep -----------------------------
disp_rows = {}
for law in range(1, 6):
    dv, pr = demand_law(law)
    mean_l = float(dv @ pr)
    var_l = float(dv**2 @ pr - mean_l**2)
    check(abs(mean_l - 4) < 1e-6,
          f"dispersion law {law} mean 4")
    rows = {}
    for S in range(15):
        rows[S], _ = evaluate(S, M_LIFE, dv, pr, 1)
    costs = {S: cost_of(rows[S]) for S in range(15)}
    s_best = min(range(15), key=lambda S: costs[S])
    if 0 < s_best < 14:
        check(costs[s_best] <= costs[s_best - 1]
              and costs[s_best] <= costs[s_best + 1],
              f"dispersion law {law} optimum neighbours")
    disp_rows[law] = (s_best, costs[s_best],
                      rows[s_best], rows[7], costs[7])
    w, lost, end, order = rows[s_best]
    expected += [var_l, math.sqrt(var_l) / mean_l,
                 s_best, costs[s_best], w, lost,
                 1 - lost / mean_l, end, order,
                 rows[7][0], costs[7],
                 1 - rows[7][1] / mean_l, rows[7][1]]

# --- theta sweep ----------------------------------
for theta_s in (0, 3, 6, 12, 24, 48):
    costs = {S: cost_of(base[S], theta_s)
             for S in s_grid}
    s_best = min(s_grid, key=lambda S: costs[S])
    check(costs[s_best] <= costs[s_best - 1]
          and costs[s_best] <= costs[s_best + 1],
          f"theta={theta_s} optimum neighbours")
    expected += [theta_s, s_best, costs[s_best],
                 base[s_best][0],
                 1 - base[s_best][1] / MEAN_D]

# --- Monte Carlo ----------------------------------
def simulate(S, m, policy, demand_draws):
    """demand_draws: (T, R) integer array; first
    100 periods warmup.  Returns replica means of
    waste, lost, ending, cost."""
    T, R = demand_draws.shape
    state = np.zeros((R, m - 1))
    acc = np.zeros((R, 4))
    kept = 0
    for t in range(T):
        q = S - state.sum(1)
        cohorts = np.column_stack([state, q])
        left = cohorts.copy()
        rem = demand_draws[t].astype(float).copy()
        order_k = range(m) if policy > 0 \
            else range(m - 1, -1, -1)
        for k in order_k:
            take = np.minimum(left[:, k], rem)
            left[:, k] -= take
            rem -= take
        waste = left[:, 0]
        state = left[:, 1:]
        end = state.sum(1)
        if t >= 100:
            kept += 1
            acc[:, 0] += waste
            acc[:, 1] += rem
            acc[:, 2] += end
            acc[:, 3] += H * end + THETA * waste \
                + PEN * rem
    return acc / kept


rng = np.random.default_rng(20261226)
T_MC, R_MC = 2600, 4000
mc_configs = []
pois_draws = rng.poisson(MU, size=(T_MC, R_MC))
mc_configs.append(("FIFO base S*", s_star, M_LIFE, 1,
                   pois_draws, base[s_star]))
mc_configs.append(("LIFO base S*", s_star, M_LIFE, -1,
                   pois_draws, lifo[s_star]))
m2_metrics, _ = evaluate(8, 2, DVALS, PROBS, 1,
                         certify=False)
mc_configs.append(("FIFO m=2 S=8", 8, 2, 1,
                   pois_draws, m2_metrics))
nb_draws = rng.negative_binomial(2, 1 / 3,
                                 size=(T_MC, R_MC))
mc_configs.append(("FIFO NB optimum",
                   disp_rows[4][0], M_LIFE, 1, nb_draws,
                   disp_rows[4][2]))
for label, S, m, policy, draws, exact in mc_configs:
    replica = simulate(S, m, policy, draws)
    truth = [exact[0], exact[1], exact[2],
             cost_of(exact)]
    for j, name in enumerate(
            ("waste", "lost", "ending", "cost")):
        est = float(replica[:, j].mean())
        se = float(replica[:, j].std(ddof=1)
                   / math.sqrt(R_MC))
        check(abs(est - truth[j]) < 5 * se,
              f"MC {label} {name}: est {est} "
              f"truth {truth[j]} se {se}")

# --- random instances: sparse solve vs dense
# power iteration ----------------------------------
rand = random.Random(20261226)
for trial in range(30):
    m_r = rand.choice([2, 3, 4])
    S_r = rand.randint(2, 10)
    support = rand.randint(5, 9)
    weights = np.array([rand.random() + 0.05
                        for _ in range(support + 1)])
    pr_r = weights / weights.sum()
    dv_r = np.arange(support + 1)
    policy_r = rand.choice([1, -1])
    metrics, info = evaluate(S_r, m_r, dv_r, pr_r,
                             policy_r, certify=False)
    P_dense = info["P"].toarray()
    pi = np.zeros(info["n"])
    pi[0] = 1.0
    for _ in range(20000):
        new = 0.5 * pi + 0.5 * (pi @ P_dense)
        if np.max(np.abs(new - pi)) < 1e-14:
            pi = new
            break
        pi = new
    alt = np.array([pi @ info["rew"][:, 0],
                    pi @ info["rew"][:, 1],
                    pi @ info["rew"][:, 2],
                    pi @ info["cohorts"][:, m_r - 1]])
    for j, name in enumerate(
            ("waste", "lost", "ending", "order")):
        check(abs(metrics[j] - alt[j]) < 1e-9,
              f"random {trial} {name}: solve "
              f"{metrics[j]} power {alt[j]}")

# --- run the .m under Taraz and compare ------------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "perish.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: "
      f"{out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks "
          "failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation "
      "(age-vector chain rebuilt by demand "
      "consumption, sparse linear solve; flow "
      "balance and lost-sales identity on every "
      "evaluation; optimality and fractile "
      "brackets; cumulative-demand "
      "approximation by convolution; seeded "
      "Monte Carlo 4,000x2,500 within 5 SE; "
      "30 random instances solve vs power "
      "iteration; rel. tol. 1e-6).")
print(f"printed values {len(printed)}; S* {s_star} "
      f"cost {base_cost[s_star]:.6f} waste "
      f"{base[s_star][0]:.6f} fill "
      f"{1 - base[s_star][1] / MEAN_D:.6f}; "
      f"nonperishable S {s_np} true cost "
      f"{base_cost[s_np]:.6f}; LIFO optimum "
      f"S {s_lifo} cost {lifo_cost[s_lifo]:.6f}.")
for m_s in range(1, 7):
    s_best, c_best, met, waste8, cost8 = m_rows[m_s]
    print(f"m {m_s}: S* {s_best} cost {c_best:.6f} "
          f"waste {met[0]:.6f} waste@S8 {waste8:.6f}.")
for law in range(1, 6):
    s_best, c_best, met, met7, cost7 = disp_rows[law]
    print(f"dispersion law {law}: S* {s_best} cost "
          f"{c_best:.6f} waste {met[0]:.6f} "
          f"waste@S7 {met7[0]:.6f}.")
