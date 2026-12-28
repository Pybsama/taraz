#!/usr/bin/env python3
"""Independent witness for bandit.m
(multi-armed bandit: exact finite-
horizon Bayes DP for a known arm vs a
Beta-Bernoulli unknown arm, finite-
horizon index, Lai-Robbins and Auer
regret bounds, seeded policy
simulation, greedy lock-in, and prior
misspecification).

Four routes, none sharing the script's
layer-by-layer DP loops or its
bisection.  (1) Memoised recursion on
(n, s, f) for the Bellman equation,
with scipy.optimize.brentq for every
index.  (2) Posterior probabilities by
adaptive quadrature of the Beta pdf
(scipy.integrate.quad), and KL
divergences through
scipy.special.rel_entr.  (3) The
misspecification values by a separate
recursion that first reads the Bayes
policy off the belief recursion and
then prices it under the true theta;
greedy lock-in by enumerating the
first two pulls and by long-horizon
Monte Carlo of the greedy rule.
(4) The simulation twice: exact
replication of the Park-Miller stream
and policy rules in Python, and an
independent vectorised numpy Monte
Carlo (20000 replications, different
generator) whose mean pseudo-regrets
must agree with the script's 200-
replication means within combined
Monte Carlo error, with the policy
ordering preserved.

Run from the repository root:
  python3 samples/ie-course/bandit_witness.py
"""

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import gammaln, rel_entr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "bandit.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


p0, a0, b0 = 0.5, 1.0, 1.0
Nmain, Nidx, Tsim, Rsim, seed = 20, 12, 300, 200, 1234567
p = [0.3, 0.5, 0.6]


# --- route 1: memoised recursion ---
def dp(N, pp, aa, bb, s0=0, f0=0):
    """Returns (V, Qunk-Qknown, Qunk,
    Qknown) at the start state."""

    @lru_cache(maxsize=None)
    def V(n, s, f):
        if n == 0:
            return 0.0
        mu = (aa + s) / (aa + bb + s + f)
        qk = pp + V(n - 1, s, f)
        qu = (mu + mu * V(n - 1, s + 1, f)
              + (1 - mu) * V(n - 1, s, f + 1))
        return max(qk, qu)

    mu = (aa + s0) / (aa + bb + s0 + f0)
    qk = pp + V(N - 1, s0, f0)
    qu = (mu + mu * V(N - 1, s0 + 1, f0)
          + (1 - mu) * V(N - 1, s0, f0 + 1))
    return V(N, s0, f0), qu - qk, qu, qk


def indexfun(N, aa, bb, s0=0, f0=0):
    return brentq(
        lambda pp: dp(N, pp, aa, bb, s0, f0)[1],
        0.0, 1.0, xtol=1e-12)


def post_prob(aa, bb):
    # P(theta > p0) by quadrature of pdf
    lognorm = (gammaln(aa + bb) - gammaln(aa)
               - gammaln(bb))
    val = quad(
        lambda th: np.exp(lognorm
                          + (aa - 1) * np.log(th)
                          + (bb - 1) * np.log(1 - th)),
        p0, 1.0)[0]
    return val


def klbern(pp, qq):
    return float(rel_entr(pp, qq)
                 + rel_entr(1 - pp, 1 - qq))


exp = [p0, a0, b0, float(Nmain), float(Nidx),
       float(Tsim), float(Rsim), float(seed),
       p[0], p[1], p[2]]

# --- headline ---
V, qdiff, qu, qk = dp(Nmain, p0, a0, b0)
idx_main = indexfun(Nmain, a0, b0)
exp += [V, V - Nmain * p0, qu, qk, qdiff,
        idx_main, a0 / (a0 + b0),
        post_prob(a0, b0)]
check(V > Nmain * p0, "exploration gain not positive")
check(idx_main > p0, "index not above p0")
# myopic rule would be indifferent (mu=p0);
# the DP is not: option value is real
check(qdiff > 0.1, "Qdiff implausibly small")

# --- horizon sweep ---
for N in [1, 2, 3, 5, 7, 10, 15, 20, 30, 50]:
    v = dp(N, p0, a0, b0)[0]
    exp += [float(N), v, v - N * p0,
            indexfun(N, a0, b0)]
check(close(dp(1, p0, a0, b0)[0], p0, 1e-12),
      "N=1 value != p0")
check(close(indexfun(1, a0, b0), 0.5, 1e-9),
      "N=1 index != prior mean")

# --- index grid ---
for s in range(5):
    for f in range(5):
        exp += [float(s), float(f),
                indexfun(Nidx, a0, b0, s, f),
                (a0 + s) / (a0 + b0 + s + f),
                post_prob(a0 + s, b0 + f)]
# index exceeds posterior mean everywhere
# on the grid: option value, not myopia
for s in range(5):
    for f in range(5):
        check(indexfun(Nidx, a0, b0, s, f)
              > (a0 + s) / (a0 + b0 + s + f),
              f"index <= mean at {(s, f)}")

# --- p0 sweep ---
for i in range(1, 10):
    pp = 0.1 * i
    v, qd, _, _ = dp(Nmain, pp, a0, b0)
    exp += [pp, v, v - Nmain * pp, qd]

# --- prior sweep ---
for aa, bb in [(1, 1), (2, 2), (5, 5),
               (9, 1), (1, 9), (2, 5)]:
    v = dp(Nmain, p0, float(aa), float(bb))[0]
    exp += [float(aa), float(bb), aa / (aa + bb),
            v, v - Nmain * p0,
            indexfun(Nmain, float(aa), float(bb)),
            post_prob(float(aa), float(bb))]
check(close(dp(Nmain, p0, 1.0, 9.0)[0],
            Nmain * p0, 1e-12),
      "pessimistic prior explores")
check(close(dp(Nmain, p0, 2.0, 5.0)[0],
            Nmain * p0, 1e-12),
      "Beta(2,5) prior explores")

# --- Lai-Robbins vs pstar = 0.7 ---
pstar = 0.7
for pi_ in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.65]:
    d = pstar - pi_
    k = klbern(pi_, pstar)
    exp += [pi_, d, k, d / k,
            d / k * np.log(10000)]

# --- UCB bound vs Lai-Robbins ---
coeff = sum((p[2] - p[i]) / klbern(p[i], p[2])
            for i in range(2))
invsum = sum(1.0 / (p[2] - p[i]) for i in range(2))
gapsum = sum(p[2] - p[i] for i in range(2))


def auer(T):
    return (8 * np.log(T) * invsum
            + (1 + np.pi ** 2 / 3) * gapsum)


for T in [100, 300, 1000, 3000, 10000, 30000]:
    exp += [float(T), auer(T), auer(T) / T,
            coeff * np.log(T),
            auer(T) / (coeff * np.log(T))]
check(auer(300) > 300 * (p[2] - p[0]),
      "Auer bound at T=300 should be vacuous")

# --- route 4a: exact LCG replication ---
def simulate_lcg():
    """Exact replication: replication r
    has Park-Miller seed 1234567+r,
    shared across policies; three draws
    u1,u2,u3 every period."""
    rows = []
    for pol in range(1, 6):
        regs = []
        rewsum = 0.0
        bestfracsum = 0.0
        lockcount = 0
        for r in range(Rsim):
            x = seed + r

            def draw():
                nonlocal x
                x = (48271 * x) % 2147483647
                return x / 2147483647

            n = [0, 0, 0]
            ssum = [0.0, 0.0, 0.0]
            rew = 0.0
            reg = 0.0
            for t in range(1, Tsim + 1):
                u1, u2, u3 = draw(), draw(), draw()
                if t <= 3:
                    arm = t - 1
                elif pol == 1:
                    arm = int(3 * u2)
                elif pol == 5:
                    vals = [ssum[i] / n[i]
                            + np.sqrt(2 * np.log(t)
                                      / n[i])
                            for i in range(3)]
                    arm = int(np.argmax(vals))
                else:
                    eps = {2: 0.0, 3: 0.1, 4: 0.3}[pol]
                    if eps > 0 and u1 < eps:
                        arm = int(3 * u2)
                    else:
                        arm = int(np.argmax(
                            [ssum[i] / n[i]
                             for i in range(3)]))
                reward = 1.0 if u3 < p[arm] else 0.0
                n[arm] += 1
                ssum[arm] += reward
                rew += reward
                reg += p[2] - p[arm]
            regs.append(reg)
            rewsum += rew
            bestfracsum += n[2] / Tsim
            if int(np.argmax(n)) != 2:
                lockcount += 1
        mreg = sum(regs) / Rsim
        var = sum((v - mreg) ** 2 for v in regs)
        se = np.sqrt(var / (Rsim - 1) / Rsim)
        rows.append([float(pol), mreg, se,
                     rewsum / Rsim,
                     bestfracsum / Rsim,
                     lockcount / Rsim])
    return rows


sim_rows = simulate_lcg()
for row in sim_rows:
    exp += row

# --- route 4b: independent numpy MC ---
rng = np.random.default_rng(20261228)
Rmc = 20000
mc_means = {}
for pol in range(1, 6):
    n = np.zeros((Rmc, 3))
    ssum = np.zeros((Rmc, 3))
    reg = np.zeros(Rmc)
    parr = np.array(p)
    for t in range(1, Tsim + 1):
        if t <= 3:
            arm = np.full(Rmc, t - 1)
        elif pol == 1:
            arm = rng.integers(0, 3, Rmc)
        elif pol == 5:
            vals = ssum / n + np.sqrt(2 * np.log(t) / n)
            arm = np.argmax(vals, axis=1)
        else:
            eps = {2: 0.0, 3: 0.1, 4: 0.3}[pol]
            greedy = np.argmax(ssum / n, axis=1)
            if eps > 0:
                explore = rng.random(Rmc) < eps
                arm = np.where(
                    explore,
                    rng.integers(0, 3, Rmc), greedy)
            else:
                arm = greedy
        reward = (rng.random(Rmc)
                  < parr[arm]).astype(float)
        rows_idx = np.arange(Rmc)
        n[rows_idx, arm] += 1
        ssum[rows_idx, arm] += reward
        reg += p[2] - parr[arm]
    mc_means[pol] = (reg.mean(),
                     reg.std(ddof=1) / np.sqrt(Rmc))
    m_script, se_script = sim_rows[pol - 1][1], \
        sim_rows[pol - 1][2]
    comb = np.sqrt(se_script ** 2
                   + mc_means[pol][1] ** 2)
    check(abs(m_script - mc_means[pol][0])
          < 5 * comb + 1e-9,
          f"MC policy {pol}: script {m_script:.3f} "
          f"vs numpy {mc_means[pol][0]:.3f}")
check(mc_means[3][0] < mc_means[5][0]
      < mc_means[2][0] < mc_means[1][0],
      "MC ordering eps01<ucb<greedy<random fails")
check(mc_means[3][0] < mc_means[4][0],
      "MC eps01 should beat eps03")

# --- greedy lock-in: enumeration + MC ---
lock_rows = [(0.3, 0.5), (0.45, 0.55), (0.6, 0.7),
             (0.2, 0.8), (0.5, 0.6), (0.4, 0.9)]
for p1, p2 in lock_rows:
    # enumerate first two pulls; with
    # ties to arm 1, the never-retry
    # event is exactly arm2 failure:
    # arm2's mean 0 and arm1's mean
    # never negative, every continuation
    lock = 0.0
    for r1 in (0, 1):
        for r2 in (0, 1):
            prob = ((p1 if r1 else 1 - p1)
                    * (p2 if r2 else 1 - p2))
            if r2 == 0:
                lock += prob
    d = p2 - p1
    exp += [p1, p2, d, lock, lock * d,
            1000 * lock * d]
# long-horizon greedy MC at (0.45, 0.55):
# fraction never pulling arm 2 again
# after the initial pair, T = 2000
Rlock = 20000
r1 = (rng.random(Rlock) < 0.45).astype(float)
r2 = (rng.random(Rlock) < 0.55).astype(float)
n1 = np.ones(Rlock)
s1 = r1.copy()
n2 = np.ones(Rlock)
s2 = r2.copy()
ever2 = np.zeros(Rlock, dtype=bool)
for t in range(2000):
    pull2 = (s2 / n2) > (s1 / n1)
    ever2 |= pull2
    rew = np.where(
        pull2,
        (rng.random(Rlock) < 0.55).astype(float),
        (rng.random(Rlock) < 0.45).astype(float))
    s2 += np.where(pull2, rew, 0.0)
    n2 += pull2
    s1 += np.where(pull2, 0.0, rew)
    n1 += ~pull2
lock_mc = float(np.mean(~ever2))
# never-again is exactly the arm2-
# first-failure event (prob 1-p2 =
# 0.45): if arm2 succeeds first its
# mean 1 >= arm1's, so it is pulled
# again at once
se_lock = np.sqrt(lock_mc * (1 - lock_mc) / Rlock)
check(abs(lock_mc - 0.45) < 5 * se_lock,
      f"lock-in MC {lock_mc:.4f} vs "
      f"{0.45:.4f}")

# --- route 3: misspecification ---
def misspec(N, pp, aa, bb, th):
    @lru_cache(maxsize=None)
    def V(n, s, f):
        if n == 0:
            return 0.0
        mu = (aa + s) / (aa + bb + s + f)
        return max(pp + V(n - 1, s, f),
                   mu + mu * V(n - 1, s + 1, f)
                   + (1 - mu) * V(n - 1, s, f + 1))

    @lru_cache(maxsize=None)
    def W(n, s, f):
        if n == 0:
            return 0.0
        mu = (aa + s) / (aa + bb + s + f)
        qk = pp + V(n - 1, s, f)
        qu = (mu + mu * V(n - 1, s + 1, f)
              + (1 - mu) * V(n - 1, s, f + 1))
        if qu > qk:
            return (th + th * W(n - 1, s + 1, f)
                    + (1 - th) * W(n - 1, s, f + 1))
        return pp + W(n - 1, s, f)

    return W(N, 0, 0)


miss_rows = [(9, 1, 0.3), (1, 9, 0.8), (1, 1, 0.3),
             (1, 1, 0.8), (5, 5, 0.3), (2, 5, 0.8),
             (9, 1, 0.8), (1, 9, 0.3)]
miss_vals = {}
for aa, bb, th in miss_rows:
    W = misspec(30, p0, float(aa), float(bb), th)
    miss_vals[(aa, bb, th)] = W
    oracle = 30 * max(p0, th)
    exp += [float(aa), float(bb), th, W, oracle,
            oracle - W, W - 30 * p0]
check(miss_vals[(9, 1, 0.3)] < 30 * p0,
      "confident wrong prior should lose "
      "to known-only")
check(close(miss_vals[(1, 9, 0.8)], 30 * p0, 1e-12),
      "pessimistic prior should never explore")

# --- eps floor vs bounds ---
meangap = ((p[2] - p[0]) + (p[2] - p[1]) + 0) / 3
for T in [300, 1000, 3000, 10000, 30000, 100000]:
    exp += [float(T), 0.1 * T * meangap,
            auer(T), coeff * np.log(T)]

# --- flags, recomputed ---
exp += [
    1.0 if V > Nmain * p0 and qdiff > 0 else 0.0,
    1.0 if abs(indexfun(1, a0, b0) - 0.5) < 1e-6
    and indexfun(50, a0, b0)
    > indexfun(Nmain, a0, b0) else 0.0,
    1.0 if indexfun(Nidx, a0, b0, 4, 0)
    > indexfun(Nidx, a0, b0, 0, 0)
    > indexfun(Nidx, a0, b0, 0, 4) else 0.0,
    1.0 if abs(dp(Nmain, p0, 1.0, 9.0)[0]
               - Nmain * p0) < 1e-12
    and indexfun(Nmain, 1.0, 9.0) < p0 else 0.0,
    1.0 if miss_vals[(9, 1, 0.3)] < 30 * p0
    and miss_vals[(1, 9, 0.8)] == 30 * p0 else 0.0,
    1.0 if (1 - 0.55) > 0.4
    and (1 - 0.55) * 0.1 > 0.04 else 0.0,
    1.0 if 6 < coeff < 7 else 0.0,
    1.0 if indexfun(50, a0, b0) > idx_main > p0
    else 0.0,
]

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp),
      f"printed {len(vals)}, expected {len(exp)}")
for i, want in enumerate(exp):
    check(close(vals[i], float(want)),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (bandit: "
      f"V20={V:.4f} gain={V - 10:.4f} "
      f"index20={idx_main:.4f} "
      f"index50={indexfun(50, a0, b0):.4f}; "
      f"LR coeff={coeff:.4f} Auer300="
      f"{auer(300):.2f} (vacuous); sim "
      f"pseudo-regret random="
      f"{sim_rows[0][1]:.3f} greedy="
      f"{sim_rows[1][1]:.3f} eps01="
      f"{sim_rows[2][1]:.3f} eps03="
      f"{sim_rows[3][1]:.3f} ucb="
      f"{sim_rows[4][1]:.3f}, numpy MC "
      f"eps01={mc_means[3][0]:.3f} ucb="
      f"{mc_means[5][0]:.3f} greedy="
      f"{mc_means[2][0]:.3f}; greedy lock-in "
      f"(0.45,0.55) {0.45:.4f} MC "
      f"{lock_mc:.4f}; misspec Beta(9,1)/"
      f"theta=0.3 W={miss_vals[(9, 1, 0.3)]:.4f} "
      f"vs known-only 15, Beta(1,9)/"
      f"theta=0.8 W={miss_vals[(1, 9, 0.8)]:.4f} "
      f"vs oracle 24; {len(vals)} printed "
      f"numbers)")
