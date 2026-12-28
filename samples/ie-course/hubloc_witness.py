#!/usr/bin/env python3
"""Independent witness for hubloc.m (multiple-
allocation p-hub median: choose p of 12 nodes
as hubs, every OD flow rides collection to a
first hub, a discounted inter-hub leg and
distribution from a second hub, each OD pair
routed independently; direct-shipping
baseline, p / alpha / collection-rate sweeps,
fixed-fee endogenous p, four heuristics and
two break-evens; synthetic seeded instance).

Parameters are parsed out of hubloc.m and
cross-checked against the constants below.
Every printed value is recomputed by routes
different from the script's:

  * hub-set costs by a min-plus decomposition
    with NumPy -- first M(i,b) = min over a of
    chi*d(i,a) + alpha*d(a,b), then
    route(i,j) = min over b of M(i,b) +
    delta*d(b,j) -- the script takes the min
    over ordered hub pairs (a,b) directly as
    12x12 matrices;
  * optimal hub sets by itertools.combinations
    over node tuples -- the script enumerates
    bitmasks into precomputed subset tables;
    ties broken the same stated way (cheapest,
    then smaller bitmask);
  * the alpha break-even curve by re-solving
    the p = 3 optimum from scratch at every
    grid alpha -- the script evaluates all 101
    grid alphas at once as a min over route
    lines base + alpha*d(a,b);
  * the printed base routing certified
    directly: per-OD cheapest hub pair found
    by explicit loops, component costs summing
    to the optimum, first/second-hub flows
    each summing to the total flow;
  * the four heuristics resimulated from their
    stated rules;
  * the seeded instance regenerated from the
    Park-Miller recurrence stated in the
    header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each
comparison and each certificate counts as one
check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "hubloc.m"),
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


N = int(scalar("n"))
P = int(scalar("p"))
ALPHA = scalar("alpha")
CHI = scalar("chi")
DELTA = scalar("delta")
SEED = int(scalar("seed"))
check((N, P, ALPHA, CHI, DELTA, SEED)
      == (12, 3, 0.4, 1.0, 1.0, 20261256),
      "parameters disagree with constants")

# --- regenerate the seeded instance ------------
state = SEED


def draw():
    global state
    state = (48271 * state) % 2147483647
    return state / 2147483647


xy = [(100 * draw(), 100 * draw()) for _ in range(N)]
W = np.zeros((N, N))
for i in range(N):
    for j in range(N):
        if i != j:
            W[i, j] = 1 + math.floor(20 * draw())
D = np.array([[math.hypot(xy[i][0] - xy[j][0],
                          xy[i][1] - xy[j][1])
               for j in range(N)] for i in range(N)])
outflow = W.sum(axis=1)
inflow = W.sum(axis=0)
totflow = float(W.sum())
direct = float((W * D).sum())


def hub_cost(H, alpha=ALPHA, chi=CHI, delta=DELTA):
    """Min-plus decomposition: collapse the
    first hub, then the second."""
    H = list(H)
    A = chi * D[:, H]                 # (i, a)
    inter = alpha * D[np.ix_(H, H)]   # (a, b)
    dist = delta * D[H, :]            # (b, j)
    M = (A[:, :, None] + inter[None, :, :]).min(axis=1)
    R = (M[:, :, None] + dist[None, :, :]).min(axis=1)
    return float((W * R).sum())


def best_hubs(pp, alpha=ALPHA, chi=CHI, delta=DELTA):
    """(cost, hub tuple 0-based) over all
    combinations; ties to the smaller bitmask."""
    best = None
    for H in itertools.combinations(range(N), pp):
        mask = sum(1 << h for h in H)
        key = (hub_cost(H, alpha, chi, delta), mask)
        if best is None or key < best[0]:
            best = (key, H)
    return best[0][0], best[1]


opt_cost, hubs = best_hubs(P)

# --- base routing detail by explicit loops -----
coll = inter_c = distr = 0.0
same_pairs = 0
same_flow = 0.0
first_flow = [0.0] * P
second_flow = [0.0] * P
for i in range(N):
    for j in range(N):
        if i == j:
            continue
        besta = bestb = 0
        bestv = math.inf
        for ai, a in enumerate(hubs):
            for bi, b in enumerate(hubs):
                v = (CHI * D[i, a] + ALPHA * D[a, b]
                     + DELTA * D[b, j])
                if v < bestv:
                    bestv, besta, bestb = v, ai, bi
        a, b = hubs[besta], hubs[bestb]
        coll += W[i, j] * CHI * D[i, a]
        inter_c += W[i, j] * ALPHA * D[a, b]
        distr += W[i, j] * DELTA * D[b, j]
        first_flow[besta] += W[i, j]
        second_flow[bestb] += W[i, j]
        if besta == bestb:
            same_pairs += 1
            same_flow += W[i, j]
check(abs(coll + inter_c + distr - opt_cost)
      <= 1e-6 * opt_cost,
      "components do not sum to the optimum")
check(sum(first_flow) == totflow
      and sum(second_flow) == totflow,
      "hub flows do not sum to total flow")
check(same_pairs <= N * (N - 1)
      and same_flow <= totflow, "same-hub bounds")

# --- sweeps ------------------------------------
p_rows = []
pcost = {}
phubs = {}
prev = direct
for pp in range(1, 7):
    c, H = best_hubs(pp)
    pcost[pp], phubs[pp] = c, H
    p_rows.append((pp, c, 100 * (1 - c / direct),
                   prev - c, H))
    prev = c
check(all(pcost[pp] > pcost[pp + 1]
          for pp in range(1, 6)),
      "p sweep not strictly decreasing")
check(pcost[P] == opt_cost and phubs[P] == hubs,
      "p sweep disagrees with base optimum")

alpha_rows = []
for av in (0, 0.2, 0.4, 0.6, 0.8, 1):
    c, H = best_hubs(P, alpha=av)
    alpha_rows.append((av, c, H))
check(all(alpha_rows[k][1] < alpha_rows[k + 1][1]
          for k in range(5)),
      "alpha sweep not strictly increasing")

chi_rows = []
for sv in (0.6, 0.8, 1, 1.2):
    c, H = best_hubs(P, chi=sv, delta=sv)
    chi_rows.append((sv, c, H))


def endogenous(F):
    """(best p, total incl. fixed) in 1..6,
    ties to fewer hubs."""
    bp = min(range(1, 7),
             key=lambda pp: (pcost[pp] + F * pp, pp))
    return bp, pcost[bp] + F * bp


fee_rows = []
for F in (0, 2000, 4000, 6000, 8000, 12000, 20000):
    bp, btot = endogenous(F)
    fee_rows.append((F, bp, btot, pcost[bp],
                     phubs[bp]))

# --- heuristics resimulated --------------------
def greedy():
    H = []
    for _ in range(P):
        cand = [(hub_cost(sorted(H + [c])), c)
                for c in range(N) if c not in H]
        H.append(min(cand)[1])
    return tuple(sorted(H))


tot = outflow + inflow
top = tuple(sorted(sorted(range(N),
                          key=lambda i: (-tot[i], i))[:P]))


def swap(H):
    H = list(H)
    cur = hub_cost(H)
    swaps = 0
    while True:
        best = (cur, None, None)
        for oi in range(P):
            for c in range(N):
                if c in H:
                    continue
                trial = sorted(H[:oi] + H[oi + 1:] + [c])
                cst = hub_cost(trial)
                if cst < best[0] - 1e-9:
                    best = (cst, oi, c)
        if best[1] is None:
            return cur, swaps, tuple(sorted(H))
        H[best[1]] = best[2]
        H.sort()
        cur = best[0]
        swaps += 1


gset = greedy()
heuristics = []
for name, H, swaps in (
        ("greedy", gset, 0),
        ("top-flow", top, 0),
        ("swap-top", swap(top)[2], swap(top)[1]),
        ("swap-greedy", swap(gset)[2], swap(gset)[1])):
    c = hub_cost(H)
    check(c >= opt_cost - 1e-9,
          f"{name} beats the optimum")
    heuristics.append((name, c,
                       100 * (c / opt_cost - 1),
                       swaps, H))

# --- break-evens -------------------------------
curve = [best_hubs(P, alpha=k / 100)[0]
         for k in range(101)]
check(all(curve[k] <= curve[k + 1] + 1e-9
          for k in range(100)),
      "alpha curve not non-decreasing")
last = max(k for k in range(101)
           if curve[k] <= direct)
alpha_break = [last / 100, curve[last],
               (last + 1) / 100, curve[last + 1]]
check(curve[last] <= direct < curve[last + 1],
      "alpha break does not straddle direct")

fee_break = None
prev = None
F = 0
while F <= 40000:
    bp, btot = endogenous(F)
    if bp < 3:
        fee_break = [F, btot, bp,
                     prev[0], prev[1], prev[2]]
        break
    prev = (F, btot, bp)
    F += 1000
check(fee_break is not None, "no fixed-fee break")

# --- run the .m under Taraz and compare --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "hubloc.m")],
    capture_output=True, text=True, timeout=900)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: "
      f"{out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) \
        else float("nan")
    pos += 1
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"{label}: printed {got}, expected {want}")
    return got


def take_hubs(H, label):
    for h in H:
        take(h + 1, f"{label} hub")


for want in (N, P, ALPHA, CHI, DELTA, SEED):
    take(float(want), "header")
for i in range(N):
    take(xy[i][0], f"node {i + 1} x")
    take(xy[i][1], f"node {i + 1} y")
    take(outflow[i], f"node {i + 1} outflow")
    take(inflow[i], f"node {i + 1} inflow")
    take(outflow[i] + inflow[i], f"node {i + 1} total")
take(totflow, "total flow")
take(direct, "direct cost")
take(direct / totflow, "direct per unit")

take(opt_cost, "optimal cost")
take(100 * (1 - opt_cost / direct), "saving pct")
take(coll, "collection cost")
take(inter_c, "inter-hub cost")
take(distr, "distribution cost")
take(same_pairs, "same-hub pairs")
take(same_flow, "same-hub flow")
take_hubs(hubs, "base")
for t in range(P):
    take(first_flow[t], f"hub {t} first flow")
    take(second_flow[t], f"hub {t} second flow")

for pp, c, sav, marg, H in p_rows:
    take(pp, f"p sweep {pp} p")
    take(c, f"p sweep {pp} cost")
    take(sav, f"p sweep {pp} saving")
    take(marg, f"p sweep {pp} marginal")
    take_hubs(H, f"p sweep {pp}")

for av, c, H in alpha_rows:
    take(av, f"alpha {av}")
    take(c, f"alpha {av} cost")
    take_hubs(H, f"alpha {av}")

for sv, c, H in chi_rows:
    take(sv, f"chi {sv}")
    take(c, f"chi {sv} cost")
    take_hubs(H, f"chi {sv}")

for F, bp, btot, transp, H in fee_rows:
    take(F, f"fee {F}")
    take(bp, f"fee {F} best p")
    take(btot, f"fee {F} total")
    take(transp, f"fee {F} transport")
    take_hubs(H, f"fee {F}")

for name, c, gap, swaps, H in heuristics:
    take(c, f"{name} cost")
    take(gap, f"{name} gap")
    take(swaps, f"{name} swaps")
    take_hubs(H, name)

for j, want in enumerate(alpha_break):
    take(want, f"alpha break value {j}")
for j, want in enumerate(fee_break):
    take(want, f"fee break value {j}")
check(pos == len(printed),
      f"consumed {pos} of {len(printed)} values")

if failures:
    print(f"FAIL: {len(failures)} of {checks} "
          f"checks failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed "
      f"value matches the independent "
      f"recomputation (min-plus hub-set pricing "
      f"vs direct hub-pair minima, combinations "
      f"vs bitmask subset tables, alpha curve "
      f"re-solved at all 101 grid points vs the "
      f"script's min-over-lines evaluation, "
      f"base routing certified per OD pair with "
      f"components summing to the optimum, "
      f"heuristics resimulated; rel. tol. 1e-6).")
print(f"printed values {len(printed)}; direct "
      f"{direct:.2f}, p={P} optimum "
      f"{opt_cost:.2f} "
      f"({100 * (1 - opt_cost / direct):.2f}% "
      f"saving) at hubs "
      f"{','.join(str(h + 1) for h in hubs)}.")
print(f"components collection {coll:.2f}, "
      f"inter-hub {inter_c:.2f}, distribution "
      f"{distr:.2f}; same-hub {same_pairs}/132 "
      f"pairs, {same_flow:.0f}/{totflow:.0f} flow.")
for pp, c, sav, marg, H in p_rows:
    print(f"p={pp}: {c:.2f} ({sav:.2f}% vs "
          f"direct, marginal {marg:.2f}) hubs "
          f"{','.join(str(h + 1) for h in H)}.")
for av, c, H in alpha_rows:
    print(f"alpha {av:g}: {c:.2f} hubs "
          f"{','.join(str(h + 1) for h in H)}.")
for F, bp, btot, transp, H in fee_rows:
    print(f"F {F:g}: p={bp} total {btot:.2f} "
          f"(transport {transp:.2f}).")
for name, c, gap, swaps, H in heuristics:
    print(f"{name}: {c:.2f} (+{gap:.2f}%) hubs "
          f"{','.join(str(h + 1) for h in H)} "
          f"swaps {swaps}.")
print(f"alpha break: hub <= direct up to "
      f"{alpha_break[0]:g} ({alpha_break[1]:.2f}), "
      f"above at {alpha_break[2]:g} "
      f"({alpha_break[3]:.2f}) vs direct "
      f"{direct:.2f}.")
print(f"fee break: p<3 from F={fee_break[0]:g} "
      f"(p={fee_break[2]:.0f}, {fee_break[1]:.2f}); "
      f"at F={fee_break[3]:g} p={fee_break[5]:.0f} "
      f"({fee_break[4]:.2f}).")
