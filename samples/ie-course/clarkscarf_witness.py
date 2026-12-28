#!/usr/bin/env python3
"""Independent witness for clarkscarf.m (Clark-Scarf
echelon base-stock optimisation of a 3-stage serial
inventory system: retailer, warehouse, plant;
Poisson demand, deterministic lead times,
backordering, linear holding and penalty).

Different route from the .m throughout.  The .m
builds E[(y - D)+] tables by the recurrence
A(y + 1) - A(y) = P(D <= y) from a hand-rolled pmf;
here every expectation is a direct scipy Poisson
sum on a wider grid.  The .m finds the optimum by
the Clark-Scarf induced-penalty recursion; here the
optimum is also re-found by brute-force search over
all echelon level triples (s1, s2, s3) in a wide box,
costed by the nested expectation directly, and its
uniqueness and margin are checked.  Expected
on-hand, backorders and in-stock probability are
recomputed by an explicit triple sum over the three
demand increments, and the whole analytic model is
cross-checked against a seeded physical simulation
of the serial system (arrivals, echelon ordering
limited by upstream on-hand, demand, end-of-period
costs) for the optimal, local and decoupled
policies, tolerance 2.5% on cost.

Structural claims checked, not just numbers: optimal
echelon levels (16, 27, 38) with equal buffers 11
and 11 and cost 33.866 per period; the Gj tables are
discrete-convex; local installation base-stock set
stage by stage (echelon levels 14, 35, 58) costs
84.2% more while holding 28.0 units against 8.21;
decoupled echelon quantiles (14, 27, 41) cost 6.25%
more; no upstream buffer (16, 16, 16) costs 12.4x
the optimum with expected backorders 14.0; the
cheapest one-unit neighbour of the optimum is
S1 - 1 at only +0.021, so the downstream level is
nearly flat while S3 - 1 costs +0.437; in the plant
lead-time sweep S1 and S2 never move and S3 rises by
exactly 6 per extra period with diminishing cost
increments; penalty, demand and holding sweeps move
the levels monotonically.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import math
import os
import re
import sys

import numpy as np
from scipy.stats import poisson

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "clarkscarf.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

MU, L, H, P = 5.0, [1, 2, 2], [4.0, 2.5, 1.0], 30.0
E = [H[0] - H[1], H[1] - H[2], H[2]]
YS = np.arange(-60, 121)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -------------------
check("Clark and Scarf" in SRC and "1960" in SRC,
      "Clark-Scarf citation missing")
for name, want in [("mu", MU), ("L1", L[0]),
                   ("L2", L[1]), ("L3", L[2]),
                   ("h1", H[0]), ("h2", H[1]),
                   ("h3", H[2]), ("p", P)]:
    got = float(re.search(rf"^{name} = ([0-9.]+);",
                          SRC, re.M).group(1))
    check(got == want, f"{name} in .m {got} != {want}")


# --- independent machinery: direct scipy sums --------
def pmf(mean):
    d = np.arange(0, int(mean + 14 * np.sqrt(mean) + 30))
    return d, poisson.pmf(d, mean)


def look(tab, x):
    return tab[np.clip(np.asarray(x) - YS[0], 0,
                       len(YS) - 1)]


def tables(mu=MU, lead=L, ech=E, pen=P):
    lam = [lead[0] + 1, lead[0] + lead[1] + 1,
           sum(lead) + 1]
    dists = [pmf(mu * lam[0]), pmf(mu * lam[1]),
             pmf(mu * lam[2]), pmf(mu * lead[1]),
             pmf(mu * lead[2])]
    (da, pa), (db, pb), (dc, pc), (d2, p2), (d3, p3) \
        = dists
    g1 = np.array([np.sum(pa * (ech[0]
                                 * np.maximum(y - da, 0)
                                 + pen
                                 * np.maximum(da - y, 0)))
                   for y in YS])
    g1s = np.minimum.accumulate(g1)
    ech2 = np.array([ech[1] * np.sum(
        pb * np.maximum(y - db, 0)) for y in YS])
    g2 = ech2 + np.array([np.sum(p2 * look(g1s, y - d2))
                          for y in YS])
    g2s = np.minimum.accumulate(g2)
    ech3 = np.array([ech[2] * np.sum(
        pc * np.maximum(y - dc, 0)) for y in YS])
    g3 = ech3 + np.array([np.sum(p3 * look(g2s, y - d3))
                          for y in YS])
    return dict(lam=lam, dists=dists, g1=g1, g2=g2,
                g3=g3, ech2=ech2, ech3=ech3)


def solve(mu=MU, lead=L, ech=E, pen=P):
    t = tables(mu, lead, ech, pen)
    s = [int(YS[np.argmin(t[k])])
         for k in ("g1", "g2", "g3")]
    return s, float(t["g3"].min()), t


def cost(levels, t):
    (da, pa), (db, pb), (dc, pc), (d2, p2), (d3, p3) \
        = t["dists"]
    y2 = np.minimum(levels[1], levels[2] - d3)
    inner = look(t["ech2"], y2) + np.array([
        np.sum(p2 * look(t["g1"],
                         np.minimum(levels[0], yy - d2)))
        for yy in y2])
    return float(look(t["ech3"], levels[2])
                 + np.sum(p3 * inner))


def metrics(levels, t):
    """Triple sum over d3, d2, dA, no table recurrences."""
    (da, pa), (db, pb), (dc, pc), (d2, p2), (d3, p3) \
        = t["dists"]
    ech = np.zeros(3)
    bo = inst = 0.0
    ech[2] = np.sum(pc * np.maximum(levels[2] - dc, 0))
    for dd3, pp3 in zip(d3, p3):
        y2 = min(levels[1], levels[2] - dd3)
        ech[1] += pp3 * np.sum(pb
                               * np.maximum(y2 - db, 0))
        for dd2, pp2 in zip(d2, p2):
            y1 = min(levels[0], y2 - dd2)
            net = y1 - da
            w = pp3 * pp2
            ech[0] += w * np.sum(pa * np.maximum(net, 0))
            bo += w * np.sum(pa * np.maximum(-net, 0))
            inst += w * np.sum(pa * (net >= 0))
    return ech, bo, inst


def quant(mean, q):
    s = 0
    while poisson.cdf(s, mean) < q:
        s += 1
    return s


S, OPT, T = solve()
check(S == [16, 27, 38], f"optimal levels {S}")
check(close(OPT, 33.8657491853, 1e-9),
      f"optimal cost {OPT}")
check(S[1] - S[0] == 11 and S[2] - S[1] == 11,
      "buffers not both 11")
for k in ("g1", "g2", "g3"):
    # Convexity on the relevant range; far-negative
    # grid points are clamp artefacts of the table.
    d2v = np.diff(T[k], 2)
    sel = (YS[1:-1] >= 0) & (YS[1:-1] <= 70)
    check(np.min(d2v[sel]) >= -1e-9,
          f"{k} not discrete-convex on 0..70")
check(close(cost(S, T), OPT, 1e-10),
      "C(S) != G3(S3)")

# Brute-force search over all level triples in a box.
(da, pa), (db, pb), (dc, pc), (d2, p2), (d3, p3) \
    = T["dists"]
y2r = np.arange(-20, 71)
s1r = np.arange(0, 41)
f2 = np.zeros((len(y2r), len(s1r)))
for i, yy in enumerate(y2r):
    vals = look(T["g1"],
                np.minimum(s1r[None, :],
                           (yy - d2)[:, None]))
    f2[i] = look(T["ech2"], yy) + p2 @ vals
best, second, argbest = 1e18, 1e18, None
for s3 in range(20, 61):
    e3v = float(look(T["ech3"], s3))
    for s2 in range(5, s3 + 1):
        yy = np.clip(np.minimum(s2, s3 - d3) - y2r[0],
                     0, len(y2r) - 1)
        costs = e3v + p3 @ f2[yy, :]
        s1 = int(np.argmin(costs[:s2 + 1]))
        c = float(costs[s1])
        if c < best:
            second, best, argbest = best, c, (s1, s2, s3)
        elif c < second:
            second = c
check(argbest == tuple(S),
      f"brute-force optimum {argbest} != {tuple(S)}")
check(close(best, OPT, 1e-10), "brute-force cost")
check(second - best > 0.01,
      f"optimum margin {second - best}")

ech, bo, inst = metrics(S, T)
phys = np.array([ech[0], ech[1] - ech[0],
                 ech[2] - ech[1]])
comp = [E[0] * ech[0], E[1] * ech[1], E[2] * ech[2],
        P * bo]
check(close(sum(comp), OPT, 1e-10), "cost split sum")
check(all(x > 0 for x in phys), "physical on-hand <= 0")
check(0.90 < inst < 0.91, f"in-stock {inst}")
check(0.28 < bo < 0.29, f"backorders {bo}")

# Benchmarks.
loc = [quant(MU * (L[i] + 1), P / (P + H[i]))
       for i in range(3)]
check(loc == [14, 21, 23], f"local levels {loc}")
bench_levels = [
    list(np.cumsum(loc)),
    [quant(MU * T["lam"][i], P / (P + H[i]))
     for i in range(3)],
    [S[0], S[0], S[0]],
]
check(bench_levels[0] == [14, 35, 58], "local echelon")
check(bench_levels[1] == [14, 27, 41], "decoupled")
bench = []
for lv in bench_levels:
    c = cost(lv, T)
    be, bb, bi = metrics(lv, T)
    bench.append((lv, c, bb, bi, be[2]))
check(0.84 < bench[0][1] / OPT - 1 < 0.845,
      f"local gap {bench[0][1] / OPT - 1}")
check(bench[0][4] > 3.4 * ech[2],
      "local stock not >3.4x optimal")
check(bench[0][2] < bo,
      "local backorders not below optimal")
check(0.06 < bench[1][1] / OPT - 1 < 0.065,
      f"decoupled gap {bench[1][1] / OPT - 1}")
check(bench_levels[1][1] == S[1]
      and bench_levels[1][0] == S[0] - 2
      and bench_levels[1][2] == S[2] + 3,
      "decoupled level pattern")
check(bench[2][1] / OPT > 12,
      f"no-buffer multiple {bench[2][1] / OPT}")
check(14.0 < bench[2][2] < 14.01,
      f"no-buffer backorders {bench[2][2]}")

# Neighbourhood certificate.
neigh = []
for j in range(3):
    for delta in (-1, 1):
        lv = list(S)
        lv[j] += delta
        neigh.append(cost(lv, T))
check(all(c > OPT for c in neigh),
      "a neighbour beats the optimum")
check(int(np.argmin(neigh)) == 0,
      "cheapest neighbour is not S1 - 1")
check(0.02 < min(neigh) - OPT < 0.022,
      f"min neighbour gap {min(neigh) - OPT}")
check(0.43 < neigh[4] - OPT < 0.44,
      f"S3 - 1 gap {neigh[4] - OPT}")

# Sweeps.
p_rows = []
for pen in (10, 20, 30, 60, 120):
    s, c, _ = solve(pen=pen)
    p_rows.append((pen, s, c))
check(all(p_rows[k][1][j] <= p_rows[k + 1][1][j]
          for k in range(4) for j in range(3)),
      "penalty sweep levels not monotone")
check(all(p_rows[k][2] < p_rows[k + 1][2]
          for k in range(4)),
      "penalty sweep cost not increasing")
l3_rows = []
for l3 in (1, 2, 3, 4):
    s, c, _ = solve(lead=[L[0], L[1], l3])
    l3_rows.append((l3, s, c))
check(all(r[1][0] == 16 and r[1][1] == 27
          for r in l3_rows),
      "L3 sweep moves S1 or S2")
check([r[1][2] for r in l3_rows] == [32, 38, 44, 50],
      "L3 sweep S3 not +6 per period")
inc = [l3_rows[k + 1][2] - l3_rows[k][2]
       for k in range(3)]
check(all(inc[k] > inc[k + 1] > 0 for k in range(2)),
      f"L3 cost increments {inc}")
mu_rows = []
for mu in (3, 5, 7):
    s, c, _ = solve(mu=mu)
    mu_rows.append((mu, s, c))
check(all(mu_rows[k][1][j] < mu_rows[k + 1][1][j]
          for k in range(2) for j in range(3)),
      "mu sweep levels not increasing")
hm_rows = []
for mult in (0.5, 1, 2):
    s, c, _ = solve(ech=[e * mult for e in E])
    hm_rows.append((mult, s, c))
check(all(hm_rows[k][1][j] >= hm_rows[k + 1][1][j]
          for k in range(2) for j in range(3)),
      "holding sweep levels not monotone")

# Physical simulation cross-check (seeded).
def simulate(levels, periods=300000, seed=20261227):
    rng = np.random.default_rng(seed)
    dem = rng.poisson(MU, periods)
    net1 = oh2 = oh3 = 0
    q1, q2, q3 = [0] * L[0], [0] * L[1], [0] * L[2]
    tot = bo_s = inst_s = 0.0
    oh = np.zeros(3)
    cnt = 0
    for t in range(periods):
        net1 += q1.pop(0)
        q1.append(0)
        oh2 += q2.pop(0)
        q2.append(0)
        oh3 += q3.pop(0)
        q3.append(0)
        ech1 = net1 + sum(q1)
        ech2 = ech1 + oh2 + sum(q2)
        ech3 = ech2 + oh3 + sum(q3)
        q3[-1] += max(0, levels[2] - ech3)
        ship2 = min(oh3, max(0, levels[1] - ech2))
        oh3 -= ship2
        q2[-1] += ship2
        ship1 = min(oh2, max(0, levels[0] - ech1))
        oh2 -= ship1
        q1[-1] += ship1
        net1 -= int(dem[t])
        if t >= 5000:
            o1, b = max(net1, 0), max(-net1, 0)
            tot += H[0] * o1 + H[1] * oh2 + H[2] * oh3 \
                + P * b
            oh += [o1, oh2, oh3]
            bo_s += b
            inst_s += net1 >= 0
            cnt += 1
    return tot / cnt, oh / cnt, bo_s / cnt, inst_s / cnt


sim_opt = simulate(S)
check(close(sim_opt[0], OPT, 0.025),
      f"sim cost {sim_opt[0]} vs analytic {OPT}")
check(np.all(np.abs(sim_opt[1] - phys)
             <= 0.06 * np.maximum(1.0, phys)),
      f"sim on-hand {sim_opt[1]} vs {phys}")
check(abs(sim_opt[2] - bo) <= 0.03,
      f"sim backorders {sim_opt[2]} vs {bo}")
check(abs(sim_opt[3] - inst) <= 0.01,
      f"sim in-stock {sim_opt[3]} vs {inst}")
sim_loc = simulate(bench_levels[0])
check(close(sim_loc[0], bench[0][1], 0.025),
      f"sim local cost {sim_loc[0]} vs {bench[0][1]}")
sim_dec = simulate(bench_levels[1])
check(close(sim_dec[0], bench[1][1], 0.025),
      f"sim decoupled cost {sim_dec[0]} vs {bench[1][1]}")

# --- expected printed stream, in .m order ------------
exp = [MU, L[0], L[1], L[2], H[0], H[1], H[2],
       E[0], E[1], E[2], P]
exp += T["lam"]
exp += [S[0], S[1], S[2], S[1] - S[0], S[2] - S[1],
        OPT, float(T["g1"].min()),
        float(T["g2"].min()), OPT]
exp += list(ech) + list(phys) + [bo, inst] + comp
exp += loc
for lv, c, bb, bi, tot_oh in bench:
    exp += lv + [c, c - OPT, c / OPT - 1, bb, bi,
                 tot_oh]
exp += neigh + [min(neigh) - OPT]
for pen, s, c in p_rows:
    exp += [pen] + s + [c]
for l3, s, c in l3_rows:
    exp += [l3] + s + [c, s[2] - s[1]]
for mu, s, c in mu_rows:
    exp += [mu] + s + [c]
for mult, s, c in hm_rows:
    exp += [mult] + s + [c]
dmax_big = math.ceil(30 + 7 * math.sqrt(30) + 5)
exp += [0.0, 0.0, 1.0,
        float(poisson.sf(dmax_big, 30))]
check(len(exp) == 155, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 155, f"printed {len(v)}, expected 155")
for i, want in enumerate(exp):
    tol = 1e-9 if i >= 151 else 1e-7
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (clarkscarf: optimal "
      f"echelon levels {tuple(S)}, buffers "
      f"{S[1] - S[0]}/{S[2] - S[1]}, cost {OPT:.3f}/"
      f"period, brute-force triple search agrees "
      f"(margin {second - best:.3f}), physical sim "
      f"{sim_opt[0]:.3f} vs analytic {OPT:.3f}, "
      f"on-hand {np.round(phys, 2)} total "
      f"{ech[2]:.2f}, backorders {bo:.3f}, in-stock "
      f"{inst:.3f}; local base-stock {bench[0][1]:.2f} "
      f"(+{100 * (bench[0][1] / OPT - 1):.1f}%, stock "
      f"{bench[0][4]:.1f}), decoupled "
      f"{bench[1][1]:.2f} "
      f"(+{100 * (bench[1][1] / OPT - 1):.2f}%), no "
      f"upstream buffer {bench[2][1]:.1f} "
      f"({bench[2][1] / OPT:.1f}x); cheapest neighbour "
      f"S1-1 +{min(neigh) - OPT:.3f}, S3-1 "
      f"+{neigh[4] - OPT:.3f}; L3 sweep S3 "
      f"{[r[1][2] for r in l3_rows]} with S1/S2 fixed; "
      f"scipy direct sums + brute force + seeded "
      f"simulation vs .m recursion, two mr.run_source "
      f"runs identical).")
