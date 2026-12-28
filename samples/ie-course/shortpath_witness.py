#!/usr/bin/env python3
"""Independent witness for shortpath.m
(shortest paths on a 12-node, 31-arc
directed delivery network: Dijkstra,
Floyd-Warshall, arc slacks, time-cost
Pareto frontier, value of time,
sensitivity, scenario regret, deadline
reliability; greedy, negative-arc and
time-dependent failures; after
Dijkstra 1959 and Floyd 1962).

Five routes, none sharing the script's
hand-written solvers.  (1) scipy
sparse-graph dijkstra / floyd_warshall
/ bellman_ford for distances, reverse
distances, all-pairs summaries, banned
arc/node detours and scenario optima;
a Python settled-set Dijkstra only
where the printed object is Dijkstra's
own behaviour (predecessors, settle
order, the negative-arc failure), with
predecessor validity and settle-order
monotonicity checked separately.
(2) Brute-force enumeration of all
simple paths in Python for the
quickest five, Pareto frontier,
value-of-time choices, champions,
budget route and minimax regret.
(3) Linear programming: the shortest-
path primal by scipy linprog, dual
feasibility of the Dijkstra potentials
with complementary slackness on the
fastest route, and supported-Pareto
flags as LP feasibility in the value
of time.  (4) Seeded Monte Carlo of
normal arc times: deadline frequencies
of the fastest and deadline-champion
routes against the normal-approximation
probabilities.  (5) The time-dependent
failure by closed form and continuous
minimisation against the script's grid.

Run from the repository root:
  python3 samples/ie-course/shortpath_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linprog, minimize_scalar
from scipy.sparse.csgraph import (
    bellman_ford, dijkstra, floyd_warshall)
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "shortpath.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


# u, v, time, cost, sd, reliability
A = [(1, 2, 8, 20, 2.0, .99), (1, 3, 11, 12, 1.5, .99),
     (1, 4, 15, 8, 1.0, .995), (2, 3, 4, 9, 1.0, .99),
     (2, 5, 9, 26, 6.0, .94), (2, 6, 14, 15, 2.5, .98),
     (3, 2, 5, 8, 1.2, .99), (3, 5, 7, 18, 3.0, .97),
     (3, 6, 10, 11, 1.8, .985), (3, 7, 16, 9, 1.4, .99),
     (4, 6, 8, 9, 1.2, .99), (4, 7, 12, 7, 1.0, .995),
     (5, 6, 5, 10, 1.5, .985), (5, 8, 10, 28, 7.0, .93),
     (5, 9, 15, 14, 2.2, .98), (6, 5, 6, 9, 1.4, .985),
     (6, 8, 7, 16, 2.4, .975), (6, 9, 11, 10, 1.6, .99),
     (6, 10, 17, 8, 1.2, .995), (7, 9, 8, 8, 1.1, .99),
     (7, 10, 13, 6, 0.9, .995), (8, 9, 4, 9, 1.0, .99),
     (8, 11, 9, 22, 4.5, .95), (8, 12, 18, 16, 2.0, .98),
     (9, 10, 5, 7, 0.8, .995), (9, 11, 7, 12, 1.5, .985),
     (9, 12, 14, 10, 1.4, .99), (10, 9, 6, 6, 0.9, .995),
     (10, 11, 6, 9, 1.0, .99), (10, 12, 11, 7, 1.0, .995),
     (11, 12, 8, 15, 2.0, .98)]
N, M, SRC_N, SINK = 12, len(A), 1, 12
DEADLINE, BUDGET = 52.0, 80.0
W = np.full((N, N), np.inf)
for u, v, t, c, sd, rel in A:
    W[u - 1, v - 1] = t


def settled_dijkstra(Wm, src):
    """Settled-set Dijkstra, smallest-index
    tie-break, strict relaxation: the
    algorithm whose behaviour the script
    prints, re-implemented here."""
    nn = Wm.shape[0]
    dist = np.full(nn, np.inf)
    pred = np.zeros(nn, dtype=int)
    dist[src] = 0.0
    settled = [False] * nn
    order = []
    for _ in range(nn):
        cand = [i for i in range(nn)
                if not settled[i]]
        u = min(cand, key=lambda i: (dist[i], i))
        if np.isinf(dist[u]):
            break
        settled[u] = True
        order.append(u + 1)
        for v in range(nn):
            if (not settled[v]
                    and np.isfinite(Wm[u, v])
                    and dist[u] + Wm[u, v] < dist[v]):
                dist[v] = dist[u] + Wm[u, v]
                pred[v] = u + 1
    return dist, pred, order


dist = dijkstra(W, indices=0)
rdist = dijkstra(W.T, indices=SINK - 1)
_, pred, order = settled_dijkstra(W, 0)
best = dist[SINK - 1]
bpath = [1, 2, 5, 8, 11, 12]

# --- enumerate all simple paths ---
adj = {}
for a in A:
    adj.setdefault(a[0], []).append(a)
paths = []


def dfs(u, seen, path):
    if u == SINK:
        paths.append(list(path))
        return
    for a in adj.get(u, []):
        if a[1] not in seen:
            seen.add(a[1])
            path.append(a)
            dfs(a[1], seen, path)
            path.pop()
            seen.remove(a[1])


dfs(1, {1}, [])


def scen_factor(a, s):
    if s == 1 and (a[0], a[1]) in [(2, 5), (5, 8)]:
        return 2.2
    if s == 2 and a[1] == 11:
        return 2.5
    if s == 3 and a[0] in (4, 7, 10):
        return 1.7
    return 1.0


def stats(p):
    t = sum(a[2] for a in p)
    c = sum(a[3] for a in p)
    sd = math.sqrt(sum(a[4] ** 2 for a in p))
    rel = math.prod(a[5] for a in p)
    pd = float(norm.cdf((DEADLINE - t) / sd))
    scen = [sum(a[2] * scen_factor(a, s) for a in p)
            for s in range(4)]
    return t, c, sd, rel, pd, scen


PST = [stats(p) for p in paths]
by_time = sorted(range(len(paths)),
                 key=lambda i: (PST[i][0], PST[i][1]))
fast = by_time[0]
cheap = min(range(len(paths)),
            key=lambda i: (PST[i][1], PST[i][0]))

# Scenario optima by scipy Dijkstra on
# scaled networks, not by enumeration.
scen_opt = []
for s in range(4):
    Ws = np.full((N, N), np.inf)
    for a in A:
        Ws[a[0] - 1, a[1] - 1] = a[2] * scen_factor(a, s)
    scen_opt.append(float(dijkstra(Ws, indices=0)[SINK - 1]))
regret = [max(PST[i][5][s] - scen_opt[s]
              for s in range(4))
          for i in range(len(paths))]
mm = min(range(len(paths)),
         key=lambda i: (regret[i], PST[i][0], PST[i][1]))

# Pareto frontier and supported flags
# (value-of-time interval nonempty).
par = []
min_cost = math.inf
for i in by_time:
    if PST[i][1] < min_cost:
        par.append((PST[i][0], PST[i][1]))
        min_cost = PST[i][1]


def supported(i):
    lo, hi = 0.0, math.inf
    ti, ci = par[i]
    for tj, cj in par:
        if tj > ti:
            lo = max(lo, (ci - cj) / (tj - ti))
        if tj < ti:
            hi = min(hi, (cj - ci) / (ti - tj))
    return 1.0 if lo <= hi else 0.0


# --- rebuild the printed stream ---
exp = [N, M, SRC_N, SINK, DEADLINE, BUDGET,
       len(paths)]
exp += list(dist)
exp += list(pred)
exp += list(order)
exp += list(rdist)
exp += [dist[k] + rdist[k] - best for k in range(N)]
exp += [len(bpath)] + bpath

F = floyd_warshall(W)
reach = [int(np.isfinite(F[i]).sum()) for i in range(N)]
mean_out = []
for i in range(N):
    vals = [F[i, j] for j in range(N)
            if j != i and np.isfinite(F[i, j])]
    mean_out.append(float(np.mean(vals)) if vals else 0.0)
exp += reach
exp += mean_out
exp += [float(F[np.isfinite(F)].mean()),
        int(np.isinf(F).sum()),
        float(F[np.isfinite(F)].max())]

exp += [dist[a[0] - 1] + a[2] + rdist[a[1] - 1] - best
        for a in A]

for i in by_time[:5]:
    exp += list(PST[i][:5])

exp += [len(par)]
for i in range(len(par)):
    exp += [par[i][0], par[i][1], supported(i)]

for v in [0, 1, 3, 34, 40]:
    i = min(range(len(paths)),
            key=lambda i: (v * PST[i][0] + PST[i][1],
                           PST[i][0], PST[i][1]))
    exp += [v, PST[i][0], PST[i][1]]

for k in range(len(bpath) - 1):
    u, v = bpath[k], bpath[k + 1]
    W2 = W.copy()
    W2[u - 1, v - 1] = np.inf
    det = float(dijkstra(W2, indices=0)[SINK - 1])
    exp += [W[u - 1, v - 1], det - best, det, det - best]

for node in bpath[1:-1]:
    W2 = W.copy()
    W2[node - 1, :] = np.inf
    W2[:, node - 1] = np.inf
    det = float(dijkstra(W2, indices=0)[SINK - 1])
    exp += [node, det, det - best]

for s in range(4):
    exp += [scen_opt[s], PST[fast][5][s],
            PST[cheap][5][s], PST[mm][5][s]]
exp += [regret[mm], PST[mm][0], PST[mm][1]]

rel_i = max(range(len(paths)), key=lambda i: PST[i][3])
dead_i = max(range(len(paths)), key=lambda i: PST[i][4])
sd_i = min(range(len(paths)), key=lambda i: PST[i][2])
exp += [PST[rel_i][3], PST[rel_i][0], PST[rel_i][1]]
exp += [PST[dead_i][4], PST[dead_i][0], PST[dead_i][1]]
exp += [PST[sd_i][2], PST[sd_i][0], PST[sd_i][1]]

bud = min((i for i in range(len(paths))
           if PST[i][1] <= BUDGET),
          key=lambda i: (PST[i][0], PST[i][1]))
exp += [PST[bud][0], PST[bud][1], PST[bud][4]]
exp += [PST[cheap][0], PST[cheap][1]]

# Greedy nearest neighbour.
g_t = g_c = g_h = 0
cur, seen = 1, {1}
while cur != SINK:
    a = min((a for a in adj[cur] if a[1] not in seen),
            key=lambda a: a[2])
    g_t += a[2]
    g_c += a[3]
    g_h += 1
    seen.add(a[1])
    cur = a[1]
exp += [g_t, g_c, g_h, g_t - best,
        100 * (g_t - best) / best]

# Negative-arc network.
NA = [(1, 2, 2), (1, 3, 5), (3, 2, -4), (2, 4, 2),
      (3, 4, 6), (4, 5, 3), (2, 5, 9), (1, 5, 12)]
WN = np.full((5, 5), np.inf)
for u, v, w in NA:
    WN[u - 1, v - 1] = w
ndist, _, _ = settled_dijkstra(WN, 0)
bdist = bellman_ford(WN, indices=0)
exp += list(ndist)
exp += list(bdist)
cycle_sum = -4 + 2 + 3 - 8
# Bellman-Ford nth-pass improvement on
# the cycle variant, simulated here.
cd = [0.0] + [math.inf] * 4
for _ in range(4):
    for u, v, w in NA + [(5, 3, -8)]:
        if cd[u - 1] + w < cd[v - 1]:
            cd[v - 1] = cd[u - 1] + w
cimp = max(cd[v - 1] - (cd[u - 1] + w)
           for u, v, w in NA + [(5, 3, -8)])
exp += [cycle_sum, 1.0 if cimp > 0 else 0.0, cimp]

# Time-dependent travel.
def tt(d):
    return 44 + 18 * math.exp(-((d - 30) / 12) ** 2)


for d in [0, 15, 30, 35, 45, 60]:
    exp += [d, tt(d), d + tt(d)]
exp += [(35 + tt(35)) - (45 + tt(45))]
grid = [35 + 0.25 * k for k in range(101)]
best_dep = min(grid, key=lambda d: d + tt(d))
exp += [best_dep, best_dep + tt(best_dep)]

arc_slack = [dist[a[0] - 1] + a[2]
             + rdist[a[1] - 1] - best for a in A]
exp += [1.0 if np.allclose(F[0], dist) else 0.0,
        1.0 if min(arc_slack) >= 0 else 0.0,
        1.0 if g_t > best else 0.0,
        1.0 if ndist[4] != bdist[4] else 0.0,
        1.0 if 45 + tt(45) < 35 + tt(35) else 0.0]

# --- extra independent checks ---
# Predecessor validity and settle order.
check(sorted(order) == list(range(1, N + 1)),
      "settle order is not a permutation")
check(all(dist[order[k] - 1]
          <= dist[order[k + 1] - 1] + 1e-12
          for k in range(N - 1)),
      "settle order distances decrease")
for k in range(1, N):
    p = int(pred[k])
    check(p >= 1 and np.isfinite(W[p - 1, k])
          and close(dist[p - 1] + W[p - 1, k],
                    dist[k], 1e-9),
          f"predecessor of {k + 1} invalid")
check(len(paths) == 240, f"{len(paths)} paths")

# Shortest-path LP primal and dual.
Aeq = np.zeros((N, M))
for j, a in enumerate(A):
    Aeq[a[0] - 1, j] += 1
    Aeq[a[1] - 1, j] -= 1
beq = np.zeros(N)
beq[0] = 1
beq[SINK - 1] = -1
lp = linprog([a[2] for a in A], A_eq=Aeq, b_eq=beq,
             bounds=(0, None), method="highs")
check(lp.success and close(lp.fun, best, 1e-9),
      f"LP primal {lp.fun} != {best}")
check(all(dist[a[1] - 1] - dist[a[0] - 1]
          <= a[2] + 1e-12 for a in A),
      "dual potentials infeasible")
check(all(close(dist[bpath[k + 1] - 1]
                - dist[bpath[k] - 1],
                W[bpath[k] - 1, bpath[k + 1] - 1],
                1e-12)
          for k in range(len(bpath) - 1)),
      "complementary slackness fails")

# Supported flags as LP feasibility.
for i in range(len(par)):
    ti, ci = par[i]
    Aub = [[ti - tj] for tj, cj in par]
    bub = [cj - ci for tj, cj in par]
    feas = linprog([0.0], A_ub=Aub, b_ub=bub,
                   bounds=(0, None), method="highs")
    check(bool(feas.success) == bool(supported(i)),
          f"pareto {par[i]} supported LP mismatch")

# Monte Carlo deadline frequencies.
rng = np.random.default_rng(20261228)
for idx, label in [(fast, "fastest"),
                   (dead_i, "deadline champion")]:
    mus = np.array([a[2] for a in paths[idx]],
                   dtype=float)
    sds = np.array([a[4] for a in paths[idx]],
                   dtype=float)
    sim = rng.normal(mus, sds,
                     size=(200000, len(mus))).sum(axis=1)
    freq = float(np.mean(sim <= DEADLINE))
    se = math.sqrt(freq * (1 - freq) / len(sim))
    check(abs(freq - PST[idx][4]) < 4 * se + 0.002,
          f"MC {label} {freq:.4f} vs "
          f"{PST[idx][4]:.4f}")

# Continuous time-dependent optimum.
res = minimize_scalar(lambda d: d + tt(d),
                      bounds=(35, 60),
                      method="bounded")
check(abs(res.x - best_dep) <= 0.25,
      f"continuous best departure {res.x:.3f} "
      f"vs grid {best_dep}")
check(res.fun <= best_dep + tt(best_dep) + 1e-9,
      "grid arrival below continuous optimum")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp) == 300,
      f"printed {len(vals)}, expected 300")
for i, want in enumerate(exp):
    check(close(vals[i], float(want), 1e-6),
          f"printed[{i}] {vals[i]} != witness "
          f"{want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (shortpath: "
      f"fastest {PST[fast][0]:.0f} min cost "
      f"{PST[fast][1]:.0f} P52 {PST[fast][4]:.3f}; "
      f"budget route {PST[bud][0]:.0f}/"
      f"{PST[bud][1]:.0f} P52 {PST[bud][4]:.3f}; "
      f"deadline champion {PST[dead_i][0]:.0f}/"
      f"{PST[dead_i][1]:.0f} P52 "
      f"{PST[dead_i][4]:.3f}; pareto {len(par)} "
      f"points, supported "
      f"{int(sum(supported(i) for i in range(len(par))))}; "
      f"minimax regret {regret[mm]:.1f} vs fastest "
      f"regret {regret[fast]:.1f}; greedy {g_t} "
      f"({100 * (g_t - best) / best:.1f}% slow); "
      f"negative-arc Dijkstra {ndist[4]:.0f} vs "
      f"Bellman-Ford {bdist[4]:.0f}, cycle "
      f"{cycle_sum}; waiting saving "
      f"{(35 + tt(35)) - (45 + tt(45)):.2f} min; "
      f"{len(paths)} simple paths)")
