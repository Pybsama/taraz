#!/usr/bin/env python3
"""Independent witness for mmck.m (finite-capacity
M/M/c/K queue: blocking, effective arrival rate,
L/Lq/W/Wq, utilisation, cost-optimal (c, K) under
server + waiting + lost-customer costs).

Independent routes, deliberately not the .m's code paths:
(1) Stationary law from the birth-death BALANCE
    EQUATIONS solved as a linear system: build the
    generator Q (birth rate lam for n < K, death rate
    min(n, c)*mu), solve pi Q = 0 with sum(pi) = 1 by
    replacing the last equation (numpy.linalg.solve).
    The .m instead uses the weight recurrence
    w_n = w_{n-1} a / min(n, c); no weight, no closed
    form and no (1 - rho) denominator appears here.
    Every printed number (base, distribution, sweeps,
    grid optimum, best per c, both sensitivity tables,
    rho = 1 case, loss case, hand case) is recomputed
    this way and compared. Balance residual
    max|pi Q| for the base design is checked too.
(2) Erlang-B recursion B_0 = 1,
    B_n = a B_{n-1} / (n + a B_{n-1}) as a third route
    to the pure-loss (K = c) blocking probability.
(3) Hand case M/M/1/2 (lam = 2, mu = 3) in exact
    fractions: p = [9/19, 6/19, 4/19], pK = 4/19,
    lam_eff = 30/19, L = 14/19, Lq = 4/19, W = 7/15,
    Wq = 2/15, utilisation = 10/19.
(4) Seeded discrete-event simulation of the base
    design (c = 3, K = 9) as a formula-free check:
    Poisson arrivals, exponential service, FCFS,
    arrival finding K present is lost; 600,000
    arrivals, NumPy default_rng seed 20261225, first
    5% discarded as warm-up. Simulated blocking share,
    mean Wq and W of admitted customers and server
    utilisation must lie within 4 batch-means standard
    errors (40 batches) of the balance-equation values.
    Statistical tolerance, not exact: it checks the
    formulas, it does not replace them.
(5) Structural identities on the printed values:
    distribution sums to 1 and is strictly increasing
    (every weight ratio a/min(n,c) > 1 here);
    L = Lq + busy servers; W = Wq + 1/mu; Little
    L = lam_eff W; utilisation = busy/c < 1 despite
    offered rho > 1; K sweep: pK strictly decreasing,
    Lq strictly increasing, cost U-shaped with interior
    minimum; c sweep at fixed K: pK strictly
    decreasing; grid optimum interior (buffer strictly
    inside 0..25), cheaper than base, and the best
    per-c row; sensitivity directions (dearer waiting
    buys a 5th server, dearer losses buy buffer,
    cheaper servers buy a 5th server, +10% arrivals
    move the optimum to 5 servers).

The .m is run twice through mr.run_source; streams must
be identical and every printed number checked.
Prints PASS n/n.
"""
import heapq
import os
import sys
from fractions import Fraction

import numpy as np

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


LAM, MU, C0, K0 = 20.0, 6.0, 3, 9
CS, CW, CLOST = 40.0, 15.0, 25.0

_cache = {}


def stationary(lam, mu, c, K):
    """pi from pi Q = 0, sum(pi) = 1, by linear solve."""
    key = (lam, mu, c, K)
    if key in _cache:
        return _cache[key]
    Q = np.zeros((K + 1, K + 1))
    for n in range(K + 1):
        if n < K:
            Q[n, n + 1] = lam
        if n > 0:
            Q[n, n - 1] = min(n, c) * mu
        Q[n, n] = -Q[n].sum()
    A = Q.T.copy()
    A[-1, :] = 1.0
    b = np.zeros(K + 1)
    b[-1] = 1.0
    pi = np.linalg.solve(A, b)
    _cache[key] = (pi, Q)
    return pi, Q


def metrics(lam, mu, c, K):
    pi, _ = stationary(lam, mu, c, K)
    n = np.arange(K + 1)
    pK = pi[K]
    L = float(n @ pi)
    Lq = float(np.maximum(0, n - c) @ pi)
    pwait = float(pi[c:K].sum()) if K > c else 0.0
    return pK, L, Lq, pwait, float(pi[0])


def cost_of(lam, c, K, cs=CS, cw=CW, cl=CLOST):
    pK, _, Lq, _, _ = metrics(lam, MU, c, K)
    return cs * c + cw * Lq + cl * lam * pK


def optimise(lam, cs=CS, cw=CW, cl=CLOST):
    best = None
    for c in range(2, 7):
        for buf in range(0, 26):
            K = c + buf
            val = cost_of(lam, c, K, cs, cw, cl)
            if best is None or val < best[0]:
                best = (val, c, K)
    return best  # cost, c, K


# ---- expected stream, all from balance equations ----
expected = [LAM, MU, C0, K0, CS, CW, CLOST]
pK, L, Lq, pwait, pempty = metrics(LAM, MU, C0, K0)
lameff = LAM * (1 - pK)
expected += [LAM / MU, LAM / (MU * C0), pK, lameff, LAM * pK,
             L, Lq, L / lameff, Lq / lameff, lameff / MU,
             lameff / (C0 * MU), pwait, pempty]
pi_base, Q_base = stationary(LAM, MU, C0, K0)
expected += list(pi_base)
basecost = cost_of(LAM, C0, K0)
expected += [CS * C0, CW * Lq, CLOST * LAM * pK, basecost]
for K in range(3, 16):
    pk, _, lq, _, _ = metrics(LAM, MU, C0, K)
    expected += [K, pk, lq, cost_of(LAM, C0, K)]
for c in range(2, 7):
    pk, _, lq, _, _ = metrics(LAM, MU, c, K0)
    expected += [c, pk, lq, LAM * (1 - pk) / (c * MU),
                 cost_of(LAM, c, K0)]
bcost, bc, bK = optimise(LAM)
pk, _, lq, _, _ = metrics(LAM, MU, bc, bK)
expected += [bc, bK, bK - bc, bcost, pk, lq, LAM * (1 - pk),
             LAM * (1 - pk) / (bc * MU), lq / (LAM * (1 - pk)),
             100 * (basecost - bcost) / basecost]
for c in range(2, 7):
    rows = [(cost_of(LAM, c, c + buf), c + buf) for buf in range(26)]
    val, K = min(rows)
    expected += [c, K, val]
for scs, scw, scl in [(40, 7.5, 25), (40, 30, 25), (40, 15, 12.5),
                      (40, 15, 50), (30, 15, 25), (60, 15, 25)]:
    val, c, K = optimise(LAM, scs, scw, scl)
    expected += [scs, scw, scl, c, K, val]
for f in (0.8, 0.9, 1.1, 1.2):
    lamf = f * LAM
    pk, _, lq, _, _ = metrics(lamf, MU, C0, K0)
    val, c, K = optimise(lamf)
    expected += [f, pk, cost_of(lamf, C0, K0), c, K, val]
pk, ll, lq, _, _ = metrics(18.0, MU, 3, 8)
expected += [18, pk, 18 * (1 - pk), ll, lq,
             lq / (18 * (1 - pk)), 18 * (1 - pk) / (3 * MU)]
pk, ll, lq, _, _ = metrics(LAM, MU, 3, 3)
expected += [pk, LAM * (1 - pk), ll, LAM * (1 - pk) / (3 * MU)]
pk, ll, lq, _, _ = metrics(2.0, 3.0, 1, 2)
expected += [2, 3, pk, 2 * (1 - pk), ll, lq,
             ll / (2 * (1 - pk)), lq / (2 * (1 - pk)),
             2 * (1 - pk) / 3]
expected = [float(x) for x in expected]

# balance residual + Erlang B + exact hand case
check(np.max(np.abs(pi_base @ Q_base)) < 1e-10,
      "base pi does not satisfy pi Q = 0")
check(abs(pi_base.sum() - 1.0) < 1e-12, "base pi does not sum to 1")
a = LAM / MU
B = 1.0
for n in range(1, 4):
    B = a * B / (n + a * B)
check(abs(B - expected[203]) < 1e-12,
      f"Erlang B {B} != loss-case pK {expected[203]}")
check(Fraction(4, 19) == Fraction(4, 9) / (1 + Fraction(2, 3)
                                           + Fraction(4, 9)),
      "hand pK fraction")
for got, frac in [(expected[209], Fraction(4, 19)),
                  (expected[210], Fraction(30, 19)),
                  (expected[211], Fraction(14, 19)),
                  (expected[212], Fraction(4, 19)),
                  (expected[213], Fraction(7, 15)),
                  (expected[214], Fraction(2, 15)),
                  (expected[215], Fraction(10, 19))]:
    check(abs(got - float(frac)) < 1e-12,
          f"hand value {got} != {frac}")

# ---- run the .m twice through Taraz ----
with open(os.path.join(HERE, "mmck.m")) as fh:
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
# Offsets: params 0..6, base 7..19, dist 20..29,
# costs 30..33, K sweep 34..85, c sweep 86..110,
# optimum 111..120, best-per-c 121..135,
# cost sens 136..171, arrival sens 172..195,
# rho=1 196..202, loss 203..206, hand 207..215.
check(abs(sum(v[20:30]) - 1.0) <= 1e-9, "distribution does not sum to 1")
check(all(v[20 + i] < v[21 + i] for i in range(9)),
      "distribution not strictly increasing")
check(abs(v[12] - (v[13] + v[16])) <= 1e-9 * v[12], "L != Lq + busy")
check(abs(v[14] - (v[15] + 1.0 / MU)) <= 1e-9, "W != Wq + 1/mu")
check(abs(v[12] - v[10] * v[14]) <= 1e-9 * v[12], "Little L != lam_eff W")
check(v[8] > 1.0 and v[17] < 1.0,
      "offered rho > 1 must coexist with utilisation < 1")
check(abs(v[17] - v[16] / C0) <= 1e-9, "utilisation != busy/c")
check(abs(v[9] + v[18] + sum(v[20:23]) - 1.0) <= 1e-9,
      "blocked + wait + served-at-once != 1")
ks_pk = [v[34 + 4 * i + 1] for i in range(13)]
ks_lq = [v[34 + 4 * i + 2] for i in range(13)]
ks_cost = [v[34 + 4 * i + 3] for i in range(13)]
check(all(ks_pk[i] > ks_pk[i + 1] for i in range(12)),
      "K sweep pK not strictly decreasing")
check(all(ks_lq[i] < ks_lq[i + 1] for i in range(12)),
      "K sweep Lq not strictly increasing")
imin = int(np.argmin(ks_cost))
check(0 < imin < 12, "K sweep cost minimum not interior")
cs_pk = [v[86 + 5 * i + 1] for i in range(5)]
check(all(cs_pk[i] > cs_pk[i + 1] for i in range(4)),
      "c sweep pK not strictly decreasing")
check(0 < v[113] < 25, "optimal buffer not interior to grid")
check(v[114] < v[33], "optimal cost not below base cost")
per_c = [v[121 + 3 * i + 2] for i in range(5)]
check(abs(min(per_c) - v[114]) <= 1e-9 * v[114],
      "grid optimum is not the best per-c row")
# sensitivity directions: rows of 6 from 136
sens = [v[136 + 6 * i:136 + 6 * i + 6] for i in range(6)]
check(sens[1][3] == 5, "doubled waiting cost should buy 5th server")
check(sens[3][3] == 4 and sens[3][4] > v[112],
      "doubled lost cost should buy buffer, not servers")
check(sens[4][3] == 5, "cheaper servers should buy 5th server")
arr = [v[172 + 6 * i:172 + 6 * i + 6] for i in range(4)]
check(arr[0][1] < arr[1][1] < v[9] < arr[2][1] < arr[3][1],
      "base blocking not increasing in arrival factor")
check(arr[2][3] == 5 and arr[3][3] == 5,
      "+10%/+20% arrivals should move optimum to 5 servers")
check(all(row[5] <= row[2] for row in arr),
      "re-optimised cost above base-design cost")

# ---- seeded discrete-event simulation, base design ----
rng = np.random.default_rng(20261225)
N = 600_000
arr_t = np.cumsum(rng.exponential(1.0 / LAM, N))
svc = rng.exponential(1.0 / MU, N)
warm = N // 20
blocked = np.zeros(N, dtype=bool)
wq = np.full(N, np.nan)
w = np.full(N, np.nan)
busy_svc = np.zeros(N)
in_system = []          # heap of departure times
server_free = [0.0] * C0
heapq.heapify(server_free)
for i in range(N):
    t = arr_t[i]
    while in_system and in_system[0] <= t:
        heapq.heappop(in_system)
    if len(in_system) >= K0:
        blocked[i] = True
        continue
    free = heapq.heappop(server_free)
    start = max(t, free)
    dep = start + svc[i]
    heapq.heappush(server_free, dep)
    heapq.heappush(in_system, dep)
    wq[i] = start - t
    w[i] = dep - t
    busy_svc[i] = svc[i]

theory = {"blocking": v[9], "Wq": v[15], "W": v[14],
          "utilisation": v[17]}
idx = np.arange(warm, N)
batches = np.array_split(idx, 40)
for name in theory:
    vals = []
    for b in batches:
        adm = b[~blocked[b]]
        if name == "blocking":
            vals.append(blocked[b].mean())
        elif name == "Wq":
            vals.append(wq[adm].mean())
        elif name == "W":
            vals.append(w[adm].mean())
        else:
            span = arr_t[b[-1]] - arr_t[b[0]]
            vals.append(busy_svc[b].sum() / (C0 * span))
    vals = np.array(vals)
    est = vals.mean()
    se = vals.std(ddof=1) / np.sqrt(40)
    dev = abs(est - theory[name])
    print(f"DES {name}: sim={est:.6f} theory={theory[name]:.6f} "
          f"dev={dev:.6f} batch-SE={se:.6f}")
    check(dev <= 4 * se,
          f"DES {name}: dev {dev:.6f} > 4*SE {4 * se:.6f}")

print(f"PASS {checks}/{checks}")
