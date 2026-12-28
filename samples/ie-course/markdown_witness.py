#!/usr/bin/env python3
"""Independent witness for markdown.m
(dynamic pricing / markdown
optimisation: finite-horizon DP over
(time, inventory) with a price ladder
and logistic willingness to pay,
against best-fixed, myopic, linear-
markdown and markdown-only baselines,
with elasticity, ladder, salvage,
demand-misspecification and
nonstationarity analysis).

Routes, none sharing the script's
matrix-layer DP loops.  (1) Memoised
scalar recursion on (t, x) for the
Bellman equation, policy read off as
the first argmax.  (2) Fixed-price
values by enumerating the Binomial
pmf (sales capped at inventory),
cross-checked against the tail-sum
identity through scipy.stats.binom.
(3) The expected trajectory by
forward distribution propagation
under the recursion policy, and a
40000-replication numpy Monte Carlo
of that policy (different generator)
whose revenue, leftover and stockout
must match the exact values within
Monte Carlo error.  (4) Separate
recursions for the markdown-only
problem (state t, x, cap), for
misspecified policies priced under
true demand, and for the
nonstationary oracle; elasticity by
finite differences; the fluid bound
with a numeric concavity check of
the revenue-rate function.

Run from the repository root:
  python3 samples/ie-course/markdown_witness.py
"""

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "markdown.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


T, C, MU, S = 80, 30, 70.0, 15.0
PRICES = tuple(30.0 + 10.0 * k for k in range(10))
K = len(PRICES)


def q(p, mu=MU, s=S):
    return 1.0 / (1.0 + np.exp((p - mu) / s))


# --- route 1: memoised recursion ---
def make_dp(prices=PRICES, mu=MU, s=S, salv=0.0,
            mu_late=None, t_late=0):
    """Returns (V, pol): V(t, x) by scalar
    recursion, pol(t, x) first argmax."""

    def mu_at(t):
        return mu_late if t <= t_late else mu

    @lru_cache(maxsize=None)
    def V(t, x):
        if x == 0:
            return 0.0
        if t == 0:
            return salv * x
        delta = V(t - 1, x) - V(t - 1, x - 1)
        return V(t - 1, x) + max(
            q(p, mu_at(t), s) * (p - delta)
            for p in prices)

    def pol(t, x):
        delta = V(t - 1, x) - V(t - 1, x - 1)
        gains = [q(p, mu_at(t), s) * (p - delta)
                 for p in prices]
        return int(np.argmax(gains))

    return V, pol


def eval_policy(pol, prices=PRICES, mu=MU, s=S,
                mu_late=None, t_late=0):
    """Price a given policy (t, x) -> index
    under true demand, by recursion."""

    @lru_cache(maxsize=None)
    def W(t, x):
        if t == 0 or x == 0:
            return 0.0
        m = mu_late if t <= t_late else mu
        p = prices[pol(t, x)]
        qq = q(p, m, s)
        return (qq * (p + W(t - 1, x - 1))
                + (1 - qq) * W(t - 1, x))

    return W(T, C)


def fixed_value(p, mu=MU, s=S, TT=T, CC=C):
    """Route 2: enumerate Bin(TT, q) pmf,
    sales capped at CC."""
    qq = q(p, mu, s)
    ks = np.arange(TT + 1)
    esales = float(np.sum(np.minimum(ks, CC)
                          * binom.pmf(ks, TT, qq)))
    # tail-sum identity cross-check
    tail = float(np.sum(binom.sf(
        np.arange(CC), TT, qq)))
    check(close(esales, tail, 1e-9),
          f"fixed E[min] enum {esales} vs "
          f"tail {tail}")
    return p * esales, esales, float(
        binom.sf(CC - 1, TT, qq))


exp = [float(T), float(C), MU, S]

# --- price rows; elasticity by finite diff ---
for p in PRICES:
    h = 1e-5
    dqdp = (q(p + h) - q(p - h)) / (2 * h)
    elas_fd = -p / q(p) * dqdp
    elas = p * (1 - q(p)) / S
    check(close(elas, elas_fd, 1e-6),
          f"elasticity at {p}: {elas} vs "
          f"finite-diff {elas_fd}")
    exp += [p, q(p), p * q(p), elas]

# --- headline ---
V, pol = make_dp()
Vopt = V(T, C)
firstp = PRICES[pol(T, C)]
delta0 = V(T, C) - V(T, C - 1)
fixed = [fixed_value(p) for p in PRICES]
fixedV = [f[0] for f in fixed]
best_k = int(np.argmax(fixedV))
myopic_k = int(np.argmax(
    [p * q(p) for p in PRICES]))
check(Vopt > fixedV[best_k] > fixedV[myopic_k],
      "ordering Vopt > best fixed > myopic fails")

# linear precommitted markdown 90/80/70/60
def lin_pol(t, x):
    per = T - t + 1
    return 6 if per <= 20 else 5 if per <= 40 \
        else 4 if per <= 60 else 3


linV = eval_policy(lin_pol)

# --- route 4a: markdown-only recursion ---
@lru_cache(maxsize=None)
def Vmd(t, x, cap):
    if t == 0 or x == 0:
        return 0.0
    return max(
        q(PRICES[j]) * (PRICES[j]
                        + Vmd(t - 1, x - 1, j))
        + (1 - q(PRICES[j])) * Vmd(t - 1, x, cap)
        for j in range(cap + 1))


md_start = Vmd(T, C, K - 1)
check(md_start < Vopt,
      "markdown-only should cost something")
check(md_start > fixedV[best_k],
      "markdown-only should still beat fixed")

# fluid bound + concavity of r(q)
qf = C / T
fluidp = MU + S * np.log((1 - qf) / qf)
fluidV = T * qf * fluidp


def rev_rate(qq):
    return qq * (MU + S * np.log((1 - qq) / qq))


grid = np.linspace(0.01, 0.99, 99)
second = (rev_rate(grid[2:]) - 2 * rev_rate(grid[1:-1])
          + rev_rate(grid[:-2]))
check(bool(np.all(second < 0)),
      "revenue rate not concave on grid")
check(fluidV > Vopt, "fluid bound below DP value")

# --- route 3a: forward distribution ---
prob = np.zeros(C + 1)
prob[C] = 1.0
cumrev = 0.0
traj = {}
for per in range(1, T + 1):
    t = T - per + 1
    pk = np.array([PRICES[pol(t, x)] if x > 0
                   else 0.0 for x in range(C + 1)])
    qk = np.array([q(pk[x]) if x > 0 else 0.0
                   for x in range(C + 1)])
    eprice = float(prob @ pk) / (1 - prob[0])
    esales = float(prob @ qk)
    cumrev += float(prob @ (qk * pk))
    traj[per] = [float(per),
                 float(prob @ np.arange(C + 1)),
                 eprice, esales, cumrev,
                 float(prob[0])]
    new = prob * (1 - qk)
    new[:-1] += prob[1:] * qk[1:]
    prob = new
leftover = float(prob @ np.arange(C + 1))
stockout = float(prob[0])
esales_tot = C - leftover
check(close(cumrev, Vopt, 1e-9),
      f"trajectory cumrev {cumrev} != Vopt {Vopt}")

# --- route 3b: Monte Carlo of the policy ---
rng = np.random.default_rng(20261228)
R = 40000
pol_table = np.zeros((T + 1, C + 1), dtype=int)
for t in range(1, T + 1):
    for x in range(1, C + 1):
        pol_table[t, x] = pol(t, x)
x_mc = np.full(R, C)
rev_mc = np.zeros(R)
price_arr = np.array(PRICES)
for per in range(1, T + 1):
    t = T - per + 1
    pk = price_arr[pol_table[t, x_mc]]
    sale = (rng.random(R) < q(pk)) & (x_mc > 0)
    rev_mc += np.where(sale, pk, 0.0)
    x_mc -= sale
mc_mean = float(rev_mc.mean())
mc_se = float(rev_mc.std(ddof=1) / np.sqrt(R))
check(abs(mc_mean - Vopt) < 5 * mc_se,
      f"MC revenue {mc_mean:.2f} vs Vopt "
      f"{Vopt:.2f} (SE {mc_se:.2f})")
mc_left = float(x_mc.mean())
mc_left_se = float(x_mc.std(ddof=1) / np.sqrt(R))
check(abs(mc_left - leftover) < 5 * mc_left_se,
      f"MC leftover {mc_left:.4f} vs {leftover:.4f}")
mc_stock = float(np.mean(x_mc == 0))
mc_stock_se = np.sqrt(mc_stock * (1 - mc_stock) / R)
check(abs(mc_stock - stockout) < 5 * mc_stock_se,
      f"MC stockout {mc_stock:.4f} vs {stockout:.4f}")

exp += [Vopt, firstp, PRICES[best_k],
        fixedV[best_k], Vopt - fixedV[best_k],
        100 * (Vopt / fixedV[best_k] - 1),
        PRICES[myopic_k], fixedV[myopic_k],
        100 * (Vopt / fixedV[myopic_k] - 1),
        linV, md_start, Vopt - md_start,
        fluidp, fluidV, 100 * (fluidV / Vopt - 1),
        leftover, stockout, esales_tot,
        Vopt / esales_tot, delta0]

# --- policy grid ---
for t in [80, 60, 40, 20, 10, 5, 2, 1]:
    for x in [1, 2, 3, 5, 8, 12, 20, 30]:
        exp += [float(t), float(x),
                PRICES[pol(t, x)], V(t, x),
                V(t, x) - V(t, x - 1)]
# markdown shape: price falls as deadline
# nears at full stock, rises as stock thins
check(PRICES[pol(80, 30)] > PRICES[pol(1, 30)],
      "no markdown in t at x=30")
check(PRICES[pol(80, 1)] > PRICES[pol(80, 30)],
      "price not higher when scarce")

# --- trajectory ---
for per in range(4, T + 1, 4):
    exp += traj[per]

# --- fixed-price rows ---
for k, p in enumerate(PRICES):
    fv, es, ps = fixed[k]
    exp += [p, q(p), fv, es, C - es, ps]

# --- horizon / inventory grid ---
for TT in [20, 40, 60, 80, 100]:
    for CC in [10, 20, 30, 40]:
        Vg, polg = make_dp()
        vv = Vg(TT, CC)
        exp += [float(TT), float(CC), vv,
                vv / CC, PRICES[polg(TT, CC)]]

# --- scale sweep ---
for si in [8.0, 11.0, 15.0, 20.0, 28.0, 40.0]:
    Vs, pols = make_dp(s=si)
    vv = Vs(T, C)
    fv = [fixed_value(p, s=si)[0] for p in PRICES]
    bk = int(np.argmax(fv))
    exp += [si, vv, PRICES[pols(T, C)],
            PRICES[bk], fv[bk],
            100 * (vv / fv[bk] - 1)]

# --- location sweep ---
MUS = [55.0, 62.0, 70.0, 78.0, 85.0]
mu_oracle = {}
for mi in MUS:
    Vm, polm = make_dp(mu=mi)
    vv = Vm(T, C)
    mu_oracle[mi] = vv
    fv = [fixed_value(p, mu=mi)[0] for p in PRICES]
    bfv = max(fv)
    exp += [mi, vv, PRICES[polm(T, C)], bfv,
            100 * (vv / bfv - 1)]

# --- ladder coarseness ---
ladders = [(20.0, (30.0, 50.0, 70.0, 90.0, 110.0)),
           (10.0, PRICES),
           (5.0, tuple(30.0 + 5 * k
                       for k in range(19))),
           (2.0, tuple(30.0 + 2 * k
                       for k in range(46))),
           (1.0, tuple(20.0 + k
                       for k in range(121)))]
lad = []
for step, prc in ladders:
    Vl, poll = make_dp(prices=prc)
    lad.append((step, len(prc), Vl(T, C),
                prc[poll(T, C)]))
for step, kk, vv, fp in lad:
    exp += [step, float(kk), vv, lad[-1][2] - vv, fp]
check(lad[-1][2] > lad[1][2] > lad[0][2],
      "finer ladder should not lose")

# --- salvage sweep ---
for salv in [0.0, 10.0, 20.0, 30.0, 40.0]:
    Vsv, polsv = make_dp(salv=salv)
    exp += [salv, Vsv(T, C),
            PRICES[polsv(T, C)],
            Vsv(T, C) - Vsv(T, C - 1)]

# --- misspecification matrix ---
miss_loss = {}
for ma in MUS:
    _, pola = make_dp(mu=ma)
    for mb in MUS:
        val = eval_policy(pola, mu=mb)
        oracle = mu_oracle[mb]
        miss_loss[(ma, mb)] = oracle - val
        exp += [ma, mb, val, oracle,
                oracle - val,
                100 * (oracle - val) / oracle]
check(close(miss_loss[(70.0, 70.0)], 0.0, 1e-9),
      "diagonal misspec loss not zero")
check(miss_loss[(85.0, 70.0)]
      > miss_loss[(55.0, 70.0)],
      "overestimating mu should hurt more "
      "than underestimating at true 70")

# --- nonstationarity ---
late_loss = {}
for ml in [50.0, 60.0, 85.0, 95.0]:
    val = eval_policy(pol, mu_late=ml, t_late=20)
    Vo, _ = make_dp(mu_late=ml, t_late=20)
    oracle = Vo(T, C)
    late_loss[ml] = oracle - val
    exp += [ml, val, oracle, oracle - val,
            100 * (oracle - val) / oracle]
check(late_loss[50.0] > late_loss[85.0],
      "late demand collapse should hurt more "
      "than late surge")

# --- markdown-only cap rows ---
for k, p in enumerate(PRICES):
    exp += [p, Vmd(T, C, k)]

# --- flags, recomputed ---
exp += [
    1.0 if Vopt > fixedV[best_k]
    > fixedV[myopic_k] else 0.0,
    1.0 if PRICES[pol(80, 30)]
    > PRICES[pol(1, 30)] else 0.0,
    1.0 if PRICES[pol(80, 1)]
    > PRICES[pol(80, 30)] else 0.0,
    1.0 if fixedV[best_k] < md_start < Vopt
    else 0.0,
    1.0 if fluidV > Vopt and leftover < 1
    and stockout > 0.5 else 0.0,
    1.0 if miss_loss[(85.0, 70.0)]
    > miss_loss[(55.0, 70.0)]
    and miss_loss[(70.0, 70.0)] < 1e-9 else 0.0,
    1.0 if late_loss[50.0] > late_loss[85.0]
    and late_loss[50.0] > 50 else 0.0,
    1.0 if lad[-1][2] > lad[1][2] > lad[0][2]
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
print(f"PASS {checks}/{checks} (markdown: "
      f"V={Vopt:.2f} first={firstp:.0f} "
      f"bestfixed={PRICES[best_k]:.0f}/"
      f"{fixedV[best_k]:.2f} uplift="
      f"{100 * (Vopt / fixedV[best_k] - 1):.2f}% "
      f"myopic={PRICES[myopic_k]:.0f}/"
      f"{fixedV[myopic_k]:.2f} linear={linV:.2f} "
      f"md-only={md_start:.2f} cost="
      f"{Vopt - md_start:.2f} fluid={fluidV:.2f} "
      f"leftover={leftover:.3f} stockout="
      f"{stockout:.3f} MC={mc_mean:.2f}+/-"
      f"{mc_se:.2f}; misspec assumed85/true70 "
      f"loss={miss_loss[(85.0, 70.0)]:.2f} "
      f"assumed55/true70 loss="
      f"{miss_loss[(55.0, 70.0)]:.2f}; late "
      f"mu50 loss={late_loss[50.0]:.2f} mu85 "
      f"loss={late_loss[85.0]:.2f}; ladder "
      f"step20={lad[0][2]:.2f} step10="
      f"{lad[1][2]:.2f} step1={lad[-1][2]:.2f}; "
      f"{len(vals)} printed numbers)")
