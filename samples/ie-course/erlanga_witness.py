#!/usr/bin/env python3
"""Independent witness for erlanga.m (Erlang A queue
M/M/c+M: abandonment probability, P(wait), mean queue,
service level SL(20 s), cost-optimal staffing under
agent + waiting + abandonment costs, patience and cost
sensitivity, Erlang A against Erlang C and Erlang B).

Independent routes, deliberately not the .m's code paths:
(1) Stationary law from LOG-weights: log w_n built by
    cumulative sums of log(lam/d_n), normalised by
    logsumexp, truncated when the log-weight falls 40
    below its maximum past the queue (a tail bound).
    The .m multiplies raw weights and stops at
    w < 1e-17 of the running sum; no raw weight and no
    shared stopping rule appears here. Every printed
    number (base, distribution, sweep, optimum, rules,
    both sensitivity tables, A/C/B comparison, limits,
    hand case) is recomputed this way and compared.
    The balance residual max|pi Q| on interior states
    of the base design is checked too.
(2) SL(20 s) from the tagged-customer generator
    exponentiated with scipy.linalg.expm; the .m
    uniformises the same chain and sums Poisson
    weights instead.
(3) Erlang C from its defining sum with terms
    exp(k log a - gammaln(k+1)); Erlang B from the
    Poisson identity B(a,c) = P(Pois(a)=c)/P(Pois(a)<=c)
    (scipy.stats), not the .m's recursions.
(4) Limiting cases as known-answer checks: theta =
    0.06 (mean patience 1000 min) must sit close to
    Erlang C at c = 22 (P(wait) within 0.01, Lq within
    0.3); theta = 6000 (mean patience 0.6 s) must sit
    close to Erlang B (Pab within 0.002 of B(20,22)).
    Hand case M/M/1+M, lam = mu = theta = 1, is exactly
    Poisson(1): Pab = Lq = e^-1, P(wait) = busy =
    1 - e^-1, L = 1.
(5) Seeded discrete-event simulation of the base
    design (c = 22): Poisson arrivals, exponential
    service, exponential patience while queued, FCFS;
    400,000 arrivals, NumPy default_rng seed 20261225,
    first 5% discarded as warm-up. Simulated Pab,
    P(wait), Lq (= lam * mean queue time, Little) and
    SL(20 s) must lie within 4 batch-means standard
    errors (40 batches) of the stationary values.
    Statistical tolerance, not exact.
(6) Structural identities on the printed values:
    distribution plus tail sums to 1 with mode at
    n = 19 and n = 20 tied; flow served + abandoned =
    lam; ASA = Lq/lam; busy = L - Lq; sweep Pab,
    P(wait), Lq strictly decreasing and SL strictly
    increasing in c, cost U-shaped with interior
    minimum at c = 25; staffing rules c = 24 (SL) and
    c = 25 (Pab); patience sensitivity Pab increasing
    and Lq decreasing in theta with optimal staffing
    non-decreasing (24, 25, 25, 26, 26); cost
    sensitivity directions; Erlang A strictly inside
    Erlang C on P(wait), Lq and SL at c = 21, 22, 25,
    and Pab below Erlang B blocking there.

The .m is run twice through mr.run_source; streams must
be identical and every printed number checked.
Prints PASS n/n.
"""
import heapq
import math
import os
import sys
from collections import deque

import numpy as np
from scipy.linalg import expm
from scipy.special import gammaln, logsumexp
from scipy.stats import poisson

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


LAM, MU, THETA, C0 = 300.0, 15.0, 6.0, 22
CS, CW, CAB = 25.0, 30.0, 15.0
TSL = 20.0 / 3600.0

_cache = {}


def stationary(lam, mu, c, theta):
    """pi from log-weights + logsumexp normalisation."""
    key = (lam, mu, c, theta)
    if key in _cache:
        return _cache[key]
    lw = [0.0]
    n = 0
    while True:
        n += 1
        dn = n * mu if n <= c else c * mu + (n - c) * theta
        lw.append(lw[-1] + math.log(lam / dn))
        if n > c + 30 and lw[-1] < max(lw) - 40.0:
            break
    lw = np.array(lw)
    pi = np.exp(lw - logsumexp(lw))
    _cache[key] = pi
    return pi


def metrics(lam, mu, c, theta):
    pi = stationary(lam, mu, c, theta)
    n = np.arange(len(pi))
    L = float(n @ pi)
    Lq = float(np.maximum(0, n - c) @ pi)
    pwait = float(pi[c:].sum())
    pab = theta * Lq / lam
    return pab, pwait, L, Lq, float(pi[0]), L - Lq


def sl_of(lam, mu, c, theta, t=TSL):
    """SL(t) via expm of the tagged-customer generator."""
    pi = stationary(lam, mu, c, theta)
    N = len(pi) - 1
    M = N - c + 1               # positions 1..M, 0 = served
    Q = np.zeros((M + 2, M + 2))  # last state = abandoned
    for m in range(1, M + 1):
        adv = c * mu + (m - 1) * theta
        Q[m, m - 1] += adv
        Q[m, M + 1] += theta
        Q[m, m] = -(adv + theta)
    init = np.zeros(M + 2)
    init[0] = pi[:c].sum()
    init[1:M + 1] = pi[c:]
    return float((init @ expm(Q * t))[0])


def cost_of(c, theta=THETA, cs=CS, cw=CW, cab=CAB):
    pab, _, _, Lq, _, _ = metrics(LAM, MU, c, theta)
    return cs * c + cw * Lq + cab * LAM * pab


def optimise(theta=THETA, cs=CS, cw=CW, cab=CAB):
    rows = [(cost_of(c, theta, cs, cw, cab), c)
            for c in range(18, 29)]
    return min(rows)            # cost, c


def erlangc(a, c):
    k = np.arange(c + 1)
    terms = np.exp(k * math.log(a) - gammaln(k + 1))
    T = terms[c] / (1.0 - a / c)
    return float(T / (terms[:c].sum() + T))


def erlangb(a, c):
    return float(poisson.pmf(c, a) / poisson.cdf(c, a))


# ---- expected stream, all from the routes above ----
expected = [LAM, MU, THETA, C0, CS, CW, CAB, 20.0]
pab, pwait, L, Lq, p0, busy = metrics(LAM, MU, C0, THETA)
a = LAM / MU
expected += [a, a / C0, pab, pwait, 1 - pwait, pab / pwait,
             L, Lq, 3600 * Lq / LAM, busy, busy / C0,
             LAM * (1 - pab), LAM * pab,
             sl_of(LAM, MU, C0, THETA), p0]
pi_base = stationary(LAM, MU, C0, THETA)
expected += list(pi_base[:33]) + [float(pi_base[33:].sum())]
basecost = cost_of(C0)
expected += [CS * C0, CW * Lq, CAB * LAM * pab, basecost]
sweep = {}
for c in range(18, 29):
    pb, pw, _, lq, _, _ = metrics(LAM, MU, c, THETA)
    sweep[c] = (pb, pw, lq, sl_of(LAM, MU, c, THETA))
    expected += [c, pb, pw, lq, sweep[c][3], cost_of(c)]
bcost, bc = optimise()
pb, pw, lq, slv = sweep[bc]
expected += [bc, bcost, pb, pw, lq, slv,
             100 * (basecost - bcost) / basecost]
csl = min(c for c in range(18, 29) if sweep[c][3] >= 0.80)
cab1 = min(c for c in range(18, 29) if sweep[c][0] <= 0.01)
expected += [csl, sweep[csl][3], sweep[csl - 1][3],
             cab1, sweep[cab1][0], sweep[cab1 - 1][0]]
for th in (1.5, 3.0, 6.0, 12.0, 24.0):
    pb, pw, _, lq, _, _ = metrics(LAM, MU, C0, th)
    val, c = optimise(theta=th)
    expected += [th, 60.0 / th, pb, pw, lq,
                 sl_of(LAM, MU, C0, th), cost_of(C0, theta=th),
                 c, val]
for scs, scw, sca in [(25, 15, 15), (25, 60, 15), (25, 30, 7.5),
                      (25, 30, 30), (20, 30, 15), (35, 30, 15)]:
    val, c = optimise(cs=scs, cw=scw, cab=sca)
    expected += [scs, scw, sca, c, val]
for c in (21, 22, 25):
    pb, pw, lq, slv = sweep[c]
    pwc = erlangc(a, c)
    rho = a / c
    expected += [c, pb, pw, lq, slv, pwc, pwc * rho / (1 - rho),
                 1 - pwc * math.exp(-(c * MU - LAM) * TSL),
                 erlangb(a, c)]
for th in (0.06, 6000.0):
    pb, pw, _, lq, _, _ = metrics(LAM, MU, C0, th)
    expected += [pb, pw, lq]
pb, pw, ll, lq, _, bb = metrics(1.0, 1.0, 1, 1.0)
expected += [pb, pw, ll, lq, bb]
expected = [float(x) for x in expected]

# balance residual on interior states + known answers
N = len(pi_base) - 1
resid = 0.0
for n in range(N):
    dn = n * MU if n <= C0 else C0 * MU + (n - C0) * THETA
    flow = pi_base[n] * (LAM + dn)
    dn1 = ((n + 1) * MU if n + 1 <= C0
           else C0 * MU + (n + 1 - C0) * THETA)
    inflow = pi_base[n + 1] * dn1
    if n > 0:
        inflow += pi_base[n - 1] * LAM
    resid = max(resid, abs(flow - inflow))
check(resid < 1e-9, f"balance residual {resid}")
check(abs(pi_base.sum() - 1.0) < 1e-12, "pi does not sum to 1")
pwc22 = erlangc(a, 22)
lq_c22 = pwc22 * (a / 22) / (1 - a / 22)
check(abs(expected[243] - pwc22) < 0.01,
      "theta=0.06 P(wait) not near Erlang C")
check(abs(expected[244] - lq_c22) < 0.3,
      "theta=0.06 Lq not near Erlang C")
check(abs(expected[245] - erlangb(a, 22)) < 0.002,
      "theta=6000 Pab not near Erlang B")
e1 = math.exp(-1.0)
for got, want in [(expected[248], e1), (expected[249], 1 - e1),
                  (expected[250], 1.0), (expected[251], e1),
                  (expected[252], 1 - e1)]:
    check(abs(got - want) < 1e-12, f"hand value {got} != {want}")

# ---- run the .m twice through Taraz ----
with open(os.path.join(HERE, "erlanga.m")) as fh:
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
# Offsets: params 0..7, base 8..22, dist 23..55,
# tail 56, costs 57..60, sweep 61..126, optimum
# 127..133, rules 134..139, theta sens 140..184,
# cost sens 185..214, A/C/B 215..241, limits
# 242..247, hand 248..252.
check(abs(sum(v[23:56]) + v[56] - 1.0) <= 1e-9,
      "distribution plus tail does not sum to 1")
check(abs(v[23 + 19] - v[23 + 20]) <= 1e-12,
      "mode tie p19 = p20 broken")
check(v[23 + 19] >= max(v[23:56]) - 1e-12, "p19 is not the mode")
check(abs(v[19] + v[20] - LAM) <= 1e-9 * LAM,
      "served + abandoned != lam")
check(abs(v[16] - 3600 * v[15] / LAM) <= 1e-9 * v[16],
      "ASA != Lq/lam")
check(abs(v[17] - (v[14] - v[15])) <= 1e-9 * v[17],
      "busy != L - Lq")
check(abs(v[11] * v[13] - v[10]) <= 1e-9, "Pab != P(wait)*Pab|wait")
sw = [v[61 + 6 * i:61 + 6 * i + 6] for i in range(11)]
for j, name in [(1, "Pab"), (2, "P(wait)"), (3, "Lq")]:
    check(all(sw[i][j] > sw[i + 1][j] for i in range(10)),
          f"sweep {name} not strictly decreasing")
check(all(sw[i][4] < sw[i + 1][4] for i in range(10)),
      "sweep SL not strictly increasing")
costs = [row[5] for row in sw]
check(int(np.argmin(costs)) == 7, "sweep cost minimum not at c=25")
check(v[127] == 25 and 18 < v[127] < 28, "optimum not interior c=25")
check(v[128] < v[60] and v[133] > 0, "optimum not cheaper than base")
check(v[134] == 24 and v[135] >= 0.80 > v[136],
      "SL staffing rule wrong")
check(v[137] == 25 and v[138] <= 0.01 < v[139],
      "Pab staffing rule wrong")
th_rows = [v[140 + 9 * i:140 + 9 * i + 9] for i in range(5)]
check(all(th_rows[i][2] < th_rows[i + 1][2] for i in range(4)),
      "Pab not increasing in theta")
check(all(th_rows[i][4] > th_rows[i + 1][4] for i in range(4)),
      "Lq not decreasing in theta")
check([row[7] for row in th_rows] == [24, 25, 25, 26, 26],
      "optimal staffing over theta != 24,25,25,26,26")
cs_rows = [v[185 + 5 * i:185 + 5 * i + 5] for i in range(6)]
check([row[3] for row in cs_rows] == [25, 26, 24, 26, 26, 24],
      "cost-sensitivity optima wrong")
for i in range(3):
    row = v[215 + 9 * i:215 + 9 * i + 9]
    check(row[2] < row[5], "A P(wait) not below C Pw")
    check(row[3] < row[6], "A Lq not below C Lq")
    check(row[4] > row[7], "A SL not above C SL")
    check(row[1] < row[8], "A Pab not below B blocking")

# ---- seeded discrete-event simulation, base design ----
rng = np.random.default_rng(20261225)
NARR = 400_000
arr_t = np.cumsum(rng.exponential(1.0 / LAM, NARR))
svc = rng.exponential(1.0 / MU, NARR)
patience = rng.exponential(1.0 / THETA, NARR)
warm = NARR // 20
waited = np.zeros(NARR, dtype=bool)
abandoned = np.zeros(NARR, dtype=bool)
qtime = np.zeros(NARR)
answered20 = np.zeros(NARR, dtype=bool)
server_free = [0.0] * C0
heapq.heapify(server_free)
queue = deque()


def advance(t):
    while queue and server_free[0] <= t:
        free = heapq.heappop(server_free)
        idx, arr, deadline = queue.popleft()
        if deadline <= free:
            abandoned[idx] = True
            qtime[idx] = deadline - arr
            heapq.heappush(server_free, free)
        else:
            qtime[idx] = free - arr
            answered20[idx] = qtime[idx] <= TSL
            heapq.heappush(server_free, free + svc[idx])


for i in range(NARR):
    t = arr_t[i]
    advance(t)
    if not queue and server_free[0] <= t:
        heapq.heappop(server_free)
        heapq.heappush(server_free, t + svc[i])
        answered20[i] = True
    else:
        waited[i] = True
        queue.append((i, t, t + patience[i]))
advance(float("inf"))

theory = {"Pab": v[10], "P(wait)": v[11], "Lq": v[15],
          "SL(20s)": v[21]}
idx = np.arange(warm, NARR)
batches = np.array_split(idx, 40)
for name in theory:
    vals = []
    for b in batches:
        if name == "Pab":
            vals.append(abandoned[b].mean())
        elif name == "P(wait)":
            vals.append(waited[b].mean())
        elif name == "Lq":
            vals.append(LAM * qtime[b].mean())
        else:
            vals.append(answered20[b].mean())
    vals = np.array(vals)
    est = vals.mean()
    se = vals.std(ddof=1) / np.sqrt(40)
    dev = abs(est - theory[name])
    print(f"DES {name}: sim={est:.6f} theory={theory[name]:.6f} "
          f"dev={dev:.6f} batch-SE={se:.6f}")
    check(dev <= 4 * se,
          f"DES {name}: dev {dev:.6f} > 4*SE {4 * se:.6f}")

print(f"PASS {checks}/{checks}")
