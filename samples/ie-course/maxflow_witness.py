#!/usr/bin/env python3
"""Independent witness for maxflow.m (maximum s-t
flow and minimum cut: 8 nodes, 15 arcs, optimum 26
against a single widest path and three forward-only
greedy path packings that get stuck at 10/19/21/24,
Edmonds-Karp in 7 augmentations with one reverse-arc
cancellation, DFS Ford-Fulkerson in 14, the unique
internal minimum cut {1,2,3,4,5} at 26 with second
cut 28, per-arc removal and +4 expansion sweeps,
joint and targeted expansion, demand targets and
demand splits, capacity scaling, a node-4 throughput
cap by node splitting, and unit capacities giving 2
arc-disjoint paths).

clsp was the assigned topic but clsp.m already
exists in this set, so this workflow is the absent
one: no other sample runs a residual graph or
prints a cut certificate.

The edge list is parsed out of maxflow.m and
cross-checked against the constant below, so script
and witness cannot silently disagree about the data.
The optimum is never taken from the script's own
algorithm; it is established three independent ways:

  * brute force over all 2^6 = 64 s-t cuts (and
    2^7 for the node-split variant): minimum,
    count of minima, second-cheapest distinct
    value, and the argmin set;
  * SciPy's sparse.csgraph.maximum_flow, an
    independent published implementation, on the
    main instance and every integer variant
    (removal, expansion, joint, targeted, demand
    split, node cap, unit);
  * an LP formulation solved by HiGHS
    (scipy.optimize.linprog): arc-flow variables,
    conservation at intermediate nodes, maximise
    net source outflow.

The printed Edmonds-Karp flow is certified from
first principles: 0 <= flow <= cap on every arc,
conservation at nodes 2..7, value 26, every cut arc
saturated, cut capacity 26 = brute-force minimum.
Packing and augmentation paths are replicated only
to predict the printed counts and bottlenecks (they
are definition-dependent); each packed path is then
checked feasible in the remaining forward capacities
at its step, each full packing is checked stuck (no
forward s-t path remains), each widest step is
checked to attain the true max bottleneck by an
independent maximin computation, and the seventh
Edmonds-Karp path is checked to use the reverse arc
4->2 against flow placed earlier.

300 seeded random networks (n = 4..9, random arc
sets including backward arcs, capacities 1..20):
brute-force minimum cut, SciPy maximum_flow and a
residual-augmentation replica agree on the value,
the replica's residual reachable cut attains that
value, and no forward-only packing beats it.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate
counts as one check.  Prints PASS n/n.
"""
import itertools
import os
import random
import re
import subprocess
import sys
from collections import deque
from fractions import Fraction as Fr

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "maxflow.m"),
           encoding="utf-8").read()

N, SRC_N, SNK = 8, 1, 8
EDGES = [(1, 2, 15), (1, 3, 14), (2, 4, 13),
         (2, 5, 11), (3, 4, 12), (3, 5, 3),
         (4, 6, 10), (4, 7, 3), (5, 6, 4),
         (5, 7, 9), (6, 8, 15), (7, 8, 14),
         (2, 3, 4), (4, 5, 3), (6, 7, 3)]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
m_ = re.search(r"^E = \[(.*?)\];", SRC, re.M | re.S)
parsed = [tuple(int(x) for x in row.split())
          for row in m_.group(1).split(";")]
check(parsed == EDGES, "E in .m disagrees")
check(re.search(r"^N = 8;", SRC, re.M) is not None,
      "N in .m disagrees")


def cap_matrix(edges, n):
    C = [[0] * (n + 1) for _ in range(n + 1)]
    for u, v, c in edges:
        C[u][v] += c
    return C


C0 = cap_matrix(EDGES, N)


# --- independent building blocks --------------------
def cut_bruteforce(C, n, s, t):
    """(min, count, second distinct, argmin sets)
    over every s-t cut, by enumeration."""
    mid = [i for i in range(1, n + 1) if i not in (s, t)]
    vals = []
    for r in range(len(mid) + 1):
        for combo in itertools.combinations(mid, r):
            S = {s} | set(combo)
            cap = sum(C[u][v] for u in S
                      for v in range(1, n + 1)
                      if v not in S)
            vals.append((cap, tuple(sorted(S))))
    vals.sort()
    mn = vals[0][0]
    cnt = sum(1 for c, _ in vals if c == mn)
    second = next((c for c, _ in vals if c > mn), None)
    argmin = [S for c, S in vals if c == mn]
    return mn, cnt, second, argmin, len(vals)


def scipy_flow(C, n, s, t):
    M = np.array([[C[u][v] for v in range(1, n + 1)]
                  for u in range(1, n + 1)])
    return int(maximum_flow(csr_matrix(M),
                            s - 1, t - 1).flow_value)


def lp_flow(edges, n, s, t):
    """Max flow as an LP: arc flows, conservation,
    maximise net source outflow.  HiGHS."""
    m = len(edges)
    c = np.zeros(m)
    for i, (u, v, cap) in enumerate(edges):
        if u == s:
            c[i] = -1.0
        if v == s:
            c[i] = 1.0
    A_eq, b_eq = [], []
    for node in range(1, n + 1):
        if node in (s, t):
            continue
        row = np.zeros(m)
        for i, (u, v, cap) in enumerate(edges):
            if u == node:
                row[i] += 1.0
            if v == node:
                row[i] -= 1.0
        A_eq.append(row)
        b_eq.append(0.0)
    res = linprog(c, A_eq=np.array(A_eq),
                  b_eq=np.array(b_eq),
                  bounds=[(0, cap) for _, _, cap in edges],
                  method="highs")
    check(res.success, "LP max flow failed")
    return -res.fun


def find_path(rem, n, s, t, rule):
    """Replica of the script's path search, only to
    predict printed paths: rule 1 DFS, rule 2 BFS."""
    parent = [0] * (n + 1)
    parent[s] = -1
    if rule == 2:
        q = deque([s])
        while q and parent[t] == 0:
            u = q.popleft()
            for v in range(1, n + 1):
                if parent[v] == 0 and rem[u][v] > 0:
                    parent[v] = u
                    q.append(v)
    else:
        visited = [False] * (n + 1)
        visited[s] = True

        def dfs(u):
            if u == t:
                return True
            for v in range(1, n + 1):
                if not visited[v] and rem[u][v] > 0:
                    visited[v] = True
                    parent[v] = u
                    if dfs(v):
                        return True
            return False

        dfs(s)
    return parent if parent[t] != 0 else None


def find_widest(rem, n, s, t):
    best = [0] * (n + 1)
    parent = [0] * (n + 1)
    used = [False] * (n + 1)
    best[s] = 10 ** 18
    parent[s] = -1
    for _ in range(n):
        u, bu = 0, 0
        for i in range(1, n + 1):
            if not used[i] and best[i] > bu:
                bu, u = best[i], i
        if u == 0:
            break
        used[u] = True
        for v in range(1, n + 1):
            if rem[u][v] > 0:
                cand = min(best[u], rem[u][v])
                if cand > best[v]:
                    best[v] = cand
                    parent[v] = u
    return parent if parent[t] != 0 else None


def widest_bottleneck(rem, n, s, t):
    """Independent maximin value by relaxation."""
    best = {s: 10 ** 18}
    for _ in range(n):
        changed = False
        for u in range(1, n + 1):
            for v in range(1, n + 1):
                if u in best and rem[u][v] > 0:
                    cand = min(best[u], rem[u][v])
                    if cand > best.get(v, 0):
                        best[v] = cand
                        changed = True
        if not changed:
            break
    return best.get(t, 0)


def build_path(parent, s, t):
    path, v = [], t
    while v != -1:
        path.append(v)
        v = parent[v]
    return path[::-1]


def pack(C, n, s, t, rule, label):
    """Forward-only packing replica + feasibility
    and stuckness certificates."""
    rem = [row[:] for row in C]
    total, paths, bots = 0, [], []
    while True:
        if rule == 3:
            check(widest_bottleneck(rem, n, s, t)
                  == (max((min(rem[p[i]][p[i + 1]]
                                for i in range(len(p) - 1))
                           for p in [build_path(
                               find_widest(rem, n, s, t),
                               s, t)]), default=0)
                      if find_widest(rem, n, s, t)
                      else 0),
                  f"{label}: widest step not maximin")
            parent = find_widest(rem, n, s, t)
        else:
            parent = find_path(rem, n, s, t, rule)
        if parent is None:
            break
        path = build_path(parent, s, t)
        bot = min(rem[path[i]][path[i + 1]]
                  for i in range(len(path) - 1))
        check(bot > 0 and path[0] == s and path[-1] == t
              and len(set(path)) == len(path),
              f"{label}: packed path infeasible")
        for i in range(len(path) - 1):
            rem[path[i]][path[i + 1]] -= bot
        paths.append(path)
        bots.append(bot)
        total += bot
    check(find_path(rem, n, s, t, 2) is None,
          f"{label}: packing not stuck at the end")
    return total, paths, bots


def augment(C, n, s, t, rule):
    """Residual augmentation replica; returns value,
    paths, bottlenecks, residual, reverse stats."""
    resid = [row[:] for row in C]
    total, paths, bots = 0, [], []
    rev_cnt, cancel = 0, 0
    while True:
        parent = find_path(resid, n, s, t, rule)
        if parent is None:
            break
        path = build_path(parent, s, t)
        bot = min(resid[path[i]][path[i + 1]]
                  for i in range(len(path) - 1))
        uses_rev = any(C[path[i]][path[i + 1]] == 0
                       for i in range(len(path) - 1))
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            resid[u][v] -= bot
            resid[v][u] += bot
        paths.append(path)
        bots.append(bot)
        total += bot
        if uses_rev:
            rev_cnt += 1
            cancel += bot
    return total, paths, bots, resid, rev_cnt, cancel


def reachable(resid, n, s):
    seen, stack = {s}, [s]
    while stack:
        u = stack.pop()
        for v in range(1, n + 1):
            if v not in seen and resid[u][v] > 0:
                seen.add(v)
                stack.append(v)
    return seen


def variant_opt(edges, n, s, t, label, use_scipy=True):
    """Optimum of a variant by brute-force cut (and
    SciPy where capacities are integral)."""
    C = cap_matrix(edges, n)
    mn, cnt, second, argmin, nvals = cut_bruteforce(
        C, n, s, t)
    if use_scipy:
        check(scipy_flow(C, n, s, t) == mn,
              f"{label}: SciPy != brute min cut")
    return mn


# --- main instance: three independent optima --------
cut_min, cut_cnt, cut_second, argmin, n_cuts = \
    cut_bruteforce(C0, N, SRC_N, SNK)
opt = cut_min
check(opt == 26, f"brute min cut {opt} != 26")
check(cut_cnt == 1 and argmin == [(1, 2, 3, 4, 5)],
      f"min cut not unique internal: {argmin}")
check(cut_second == 28, f"second cut {cut_second}")
check(n_cuts == 64, "cut count != 64")
check(scipy_flow(C0, N, SRC_N, SNK) == opt,
      "SciPy maximum_flow disagrees")
check(abs(lp_flow(EDGES, N, SRC_N, SNK) - opt) < 1e-7,
      "LP optimum disagrees")

src_out = sum(c for u, v, c in EDGES if u == SRC_N)
snk_in = sum(c for u, v, c in EDGES if v == SNK)
ub = min(src_out, snk_in)
tot_cap = sum(c for _, _, c in EDGES)
check((src_out, snk_in, ub, tot_cap) == (29, 29, 29, 133),
      "source/sink bounds unexpected")
check(ub > opt, "bound should be strict")

# --- policies ---------------------------------------
dfs_pack, dfs_paths, dfs_bots = pack(C0, N, 1, 8, 1,
                                     "dfs pack")
bfs_pack, bfs_paths, bfs_bots = pack(C0, N, 1, 8, 2,
                                     "bfs pack")
wid_pack, wid_paths, wid_bots = pack(C0, N, 1, 8, 3,
                                     "widest pack")
single_wid = wid_bots[0]
ek = augment(C0, N, 1, 8, 2)
ff = augment(C0, N, 1, 8, 1)
ek_total, ek_paths, ek_bots, ek_resid, ek_rev, \
    ek_cancel = ek
ff_total, ff_paths, ff_bots, ff_resid, ff_rev, \
    ff_cancel = ff
check(ek_total == opt and ff_total == opt,
      "residual policies miss the optimum")
check((single_wid, dfs_pack, bfs_pack, wid_pack)
      == (10, 19, 21, 24),
      f"packing totals {(single_wid, dfs_pack, bfs_pack, wid_pack)}")
check(bfs_paths == ek_paths[:6]
      and bfs_bots == ek_bots[:6],
      "BFS packing should equal first 6 EK paths")
check(len(ek_paths) == 7 and len(ff_paths) == 14,
      "augmentation counts unexpected")
check(ek_paths[6] == [1, 3, 4, 2, 5, 7, 8]
      and ek_bots[6] == 5,
      "seventh EK path is not the cancellation path")
check(C0[4][2] == 0 and ek_rev == 1 and ek_cancel == 5,
      "EK reverse-arc stats unexpected")
check(ff_rev == 11 and ff_cancel == 19,
      "FF reverse-arc stats unexpected")
check(dfs_paths[0] == [1, 2, 3, 4, 5, 6, 7, 8],
      "DFS packing first path should wander")

pol_flow = [single_wid, dfs_pack, bfs_pack, wid_pack,
            ek_total, ff_total]
pol_cnt = [1, len(dfs_paths), len(bfs_paths),
           len(wid_paths), len(ek_paths), len(ff_paths)]

expected = [N, len(EDGES), SRC_N, SNK]
for u, v, c in EDGES:
    expected += [u, v, c]
expected += [src_out, snk_in, ub, tot_cap]
for p in range(6):
    expected += [p + 1, pol_flow[p], opt - pol_flow[p],
                 Fr(100 * (opt - pol_flow[p]), opt),
                 pol_cnt[p]]

expected += [len(ek_paths)]
cum = 0
for path, bot in zip(ek_paths, ek_bots):
    cum += bot
    padded = path + [0] * (8 - len(path))
    expected += [bot, cum, len(path) - 1] + padded
expected += [ek_rev, ek_cancel]
expected += [len(ff_paths), ff_rev, ff_cancel,
             Fr(ff_total, len(ff_paths))]

# --- printed flow certificate -----------------------
edge_flow = []
sat_cnt = 0
for u, v, c in EDGES:
    fl = c - ek_resid[u][v]
    edge_flow.append(fl)
    check(0 <= fl <= c, f"flow on {u}->{v} infeasible")
    check(fl == int(fl), f"flow on {u}->{v} fractional")
    sat = 1 if fl == c else 0
    sat_cnt += sat
    expected += [u, v, c, fl, c - fl,
                 Fr(100 * fl, c), sat]
expected += [sat_cnt, 0]
node_rows = []
for node in range(1, N + 1):
    inflow = sum(edge_flow[i] for i, (u, v, c)
                 in enumerate(EDGES) if v == node)
    outflow = sum(edge_flow[i] for i, (u, v, c)
                  in enumerate(EDGES) if u == node)
    node_rows.append((node, inflow, outflow))
    if node not in (SRC_N, SNK):
        check(inflow == outflow,
              f"conservation broken at node {node}")
    expected += [node, inflow, outflow, outflow - inflow]
check(node_rows[0][2] == opt and node_rows[-1][1] == opt,
      "flow value at source/sink != optimum")

# --- min cut block ----------------------------------
reach_set = reachable(ek_resid, N, SRC_N)
check(reach_set == {1, 2, 3, 4, 5},
      f"residual reachable set {reach_set}")
reach_vec = [1 if i in reach_set else 0
             for i in range(1, N + 1)]
cut_edges = [(u, v, c) for u, v, c in EDGES
             if u in reach_set and v not in reach_set]
cut_cap = sum(c for _, _, c in cut_edges)
check(cut_cap == opt, "cut capacity != flow value")
for u, v, c in cut_edges:
    i = EDGES.index((u, v, c))
    check(edge_flow[i] == c,
          f"cut arc {u}->{v} not saturated")
expected += reach_vec
expected += [len(reach_set), len(cut_edges), cut_cap,
             opt - cut_cap]
for u, v, c in cut_edges:
    expected += [u, v, c, edge_flow[EDGES.index((u, v, c))]]
layer_cuts = []
for S in ({1}, {1, 2, 3}, {1, 2, 3, 4, 5},
          {1, 2, 3, 4, 5, 6, 7}):
    layer_cuts.append(sum(c for u, v, c in EDGES
                          if u in S and v not in S))
check(layer_cuts == [29, 39, 26, 29],
      f"layer cuts {layer_cuts}")
expected += layer_cuts
expected += [n_cuts, cut_min, cut_cnt, cut_second]

# --- removal and expansion sweeps -------------------
removal_rows = []
for i, (u, v, c) in enumerate(EDGES):
    var = [e for j, e in enumerate(EDGES) if j != i]
    f = variant_opt(var, N, 1, 8, f"remove {u}->{v}")
    removal_rows.append((u, v, c, f, opt - f))
    expected += [u, v, c, f, opt - f]
free_removal = [(u, v) for u, v, c, f, d in removal_rows
                if d == 0]
check(free_removal == [(3, 5), (2, 3), (4, 5), (6, 7)],
      f"free removals {free_removal}")

expansion_rows = []
for i, (u, v, c) in enumerate(EDGES):
    var = [(a, b, cc + (4 if j == i else 0))
           for j, (a, b, cc) in enumerate(EDGES)]
    f = variant_opt(var, N, 1, 8, f"expand {u}->{v}")
    expansion_rows.append((u, v, f, f - opt))
    expected += [u, v, f, f - opt]
gainers = [(u, v, g) for u, v, f, g in expansion_rows
           if g > 0]
check(gainers == [(4, 6, 3), (4, 7, 2), (5, 6, 3),
                  (5, 7, 2)],
      f"expansion gainers {gainers}")
check(all((u, v) in [(a, b) for a, b, _ in cut_edges]
          for u, v, g in gainers),
      "a non-cut arc gained from expansion")

# --- joint and targeted expansion -------------------
joint_rows = []
for code in (1, 2, 3):
    var = []
    for u, v, c in EDGES:
        add = 0
        is_cut = u in reach_set and v not in reach_set
        if code == 1 and is_cut:
            add = 1
        if code == 2 and (u == SRC_N or v == SNK):
            add = 4
        if code == 3 and is_cut:
            add += 1
        if code == 3 and (u == SRC_N or v == SNK):
            add += 1
        var.append((u, v, c + add))
    f = variant_opt(var, N, 1, 8, f"joint {code}")
    joint_rows.append((code, f, f - opt))
    expected += [code, f, f - opt]
check([r[1] for r in joint_rows] == [29, 26, 30],
      f"joint expansion {joint_rows}")

target_rows = []
for delta in range(6):
    row = []
    for arc in ((4, 6), (4, 7)):
        var = [(u, v, c + (delta if (u, v) == arc else 0))
               for u, v, c in EDGES]
        row.append(variant_opt(var, N, 1, 8,
                               f"target {arc}+{delta}"))
    target_rows.append((delta, row[0], row[1]))
    expected += [delta, row[0], row[1]]
check([r[1] for r in target_rows] == [26, 27, 28, 29, 29, 29]
      and [r[2] for r in target_rows]
      == [26, 27, 28, 28, 28, 28],
      f"targeted rows {target_rows}")

# --- demand blocks ----------------------------------
demand_rows = []
for D in (20, 24, 26, 27, 30):
    feas = 1 if D <= opt else 0
    short = max(0, D - opt)
    served = Fr(100 * min(opt, D), D)
    demand_rows.append((D, feas, short, served))
    expected += [D, feas, short, served]

split_rows = []
for d6, d7 in ((10, 10), (13, 13), (14, 14),
               (20, 6), (6, 20)):
    var = [(u, v, d6 if (u, v) == (6, 8)
            else d7 if (u, v) == (7, 8) else c)
           for u, v, c in EDGES]
    f = variant_opt(var, N, 1, 8, f"split {d6},{d7}")
    split_rows.append((d6, d7, f, d6 + d7 - f))
    expected += [d6, d7, f, d6 + d7 - f]
check([r[2] for r in split_rows] == [20, 26, 26, 20, 21],
      f"demand splits {split_rows}")

# --- scaling (brute cut with exact fractions) -------
scale_rows = []
for theta in (Fr(1, 2), Fr(4, 5), Fr(1), Fr(6, 5),
              Fr(3, 2), Fr(2)):
    C = [[theta * C0[u][v] for v in range(N + 1)]
         for u in range(N + 1)]
    mn, cnt, second, argmin_s, nv = cut_bruteforce(
        C, N, 1, 8)
    check(mn == theta * opt and cnt == 1,
          f"scaling theta={theta}: min cut {mn}")
    scale_rows.append((theta, mn))
    expected += [theta, mn, mn / theta]

# --- node-4 throughput cap by splitting -------------
nodecap_rows = []
for K in (8, 10, 12, 14, 16):
    var = []
    for u, v, c in EDGES:
        var.append((9 if u == 4 else u, v, c))
    var.append((4, 9, K))
    f = variant_opt(var, 9, 1, 8, f"nodecap K={K}")
    nodecap_rows.append((K, f, opt - f))
    expected += [K, f, opt - f]
check([r[1] for r in nodecap_rows] == [21, 23, 25, 26, 26],
      f"nodecap rows {nodecap_rows}")

# --- unit capacities --------------------------------
unit_edges = [(u, v, 1) for u, v, c in EDGES]
Cu = cap_matrix(unit_edges, N)
u_min, u_cnt, u_second, u_argmin, u_n = cut_bruteforce(
    Cu, N, 1, 8)
check(scipy_flow(Cu, N, 1, 8) == u_min,
      "unit SciPy disagrees")
u_aug = augment(Cu, N, 1, 8, 2)
check(u_aug[0] == u_min == 2 and u_cnt == 2
      and u_second == 3,
      f"unit block min {u_min} cnt {u_cnt}")
# the two unit augmenting paths are arc-disjoint
used = [(p[i], p[i + 1]) for p in u_aug[1]
        for i in range(len(p) - 1)]
check(len(used) == len(set(used)),
      "unit paths not arc-disjoint")
expected += [u_min, len(u_aug[1]), u_n, u_min, u_cnt,
             u_second,
             sum(1 for u, v, c in EDGES if u == 1),
             sum(1 for u, v, c in EDGES if v == 8)]

# --- seeded random networks -------------------------
rng = random.Random(20261226)
worst_pack_ratio = Fr(1)
for trial in range(300):
    n = rng.randint(4, 9)
    edges = []
    for u in range(1, n + 1):
        for v in range(1, n + 1):
            if u == v or u == n or v == 1:
                continue
            if rng.random() < 0.35:
                edges.append((u, v, rng.randint(1, 20)))
    C = cap_matrix(edges, n)
    mn, cnt, second, argmin_r, nv = cut_bruteforce(
        C, n, 1, n)
    check(scipy_flow(C, n, 1, n) == mn,
          f"random {trial}: SciPy != brute min cut")
    total, paths, bots, resid, rev, cancel = augment(
        C, n, 1, n, 2)
    check(total == mn,
          f"random {trial}: EK {total} != min cut {mn}")
    S = reachable(resid, n, 1)
    check(n not in S
          and sum(C[u][v] for u in S
                  for v in range(1, n + 1)
                  if v not in S) == total,
          f"random {trial}: reachable cut != value")
    for rule in (1, 2, 3):
        rem = [row[:] for row in C]
        p_total = 0
        while True:
            parent = (find_widest(rem, n, 1, n)
                      if rule == 3 else
                      find_path(rem, n, 1, n, rule))
            if parent is None:
                break
            path = build_path(parent, 1, n)
            bot = min(rem[path[i]][path[i + 1]]
                      for i in range(len(path) - 1))
            for i in range(len(path) - 1):
                rem[path[i]][path[i + 1]] -= bot
            p_total += bot
        check(p_total <= mn,
              f"random {trial}: packing beat optimum")
        if mn > 0:
            worst_pack_ratio = min(
                worst_pack_ratio, Fr(p_total, mn))

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "maxflow.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    if want == 0:
        check(abs(got) <= 1e-9,
              f"value {i}: printed {got}, expected 0")
    elif want.is_integer():
        check(got == want,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (brute "
      "force over all 64 s-t cuts for the main, "
      "removal, expansion, joint, targeted, split, "
      "scaling and unit blocks and 128 cuts for the "
      "node-split block, SciPy maximum_flow on every "
      "integer variant, HiGHS LP optimum, flow and "
      "cut certificates from first principles, "
      "packing feasibility/stuckness/maximin checks, "
      "300 seeded random networks n=4..9 with "
      "brute/SciPy/EK agreement; integers exact, "
      "other values rel. tol. 1e-6).")

print(f"main: srcOut {src_out} snkIn {snk_in} UB {ub} "
      f"OPT {opt} unique min cut {argmin[0]} second "
      f"{cut_second}; policies single {single_wid}, "
      f"dfsPack {dfs_pack} ({len(dfs_paths)} paths), "
      f"bfsPack {bfs_pack} ({len(bfs_paths)}), "
      f"widPack {wid_pack} ({len(wid_paths)}), "
      f"EK {ek_total} ({len(ek_paths)} augs, rev "
      f"{ek_rev}/{ek_cancel}), FF {ff_total} "
      f"({len(ff_paths)} augs, rev {ff_rev}/"
      f"{ff_cancel}).")
for p in range(6):
    print(f"policy {p + 1}: flow {pol_flow[p]} "
          f"shortfall {opt - pol_flow[p]} "
          f"({float(Fr(100 * (opt - pol_flow[p]), opt)):.6f}%) "
          f"paths {pol_cnt[p]}.")
cum = 0
for path, bot in zip(ek_paths, ek_bots):
    cum += bot
    print(f"EK aug {path} push {bot} cum {cum}.")
print(f"edge flows {edge_flow}; saturated {sat_cnt}/15.")
print(f"nodes (in,out) {[(r[1], r[2]) for r in node_rows]}.")
print(f"cut edges {cut_edges}; layer cuts {layer_cuts}.")
for r in removal_rows:
    print(f"remove {r[0]}->{r[1]} cap {r[2]}: "
          f"OPT {r[3]} drop {r[4]}.")
for r in expansion_rows:
    print(f"expand {r[0]}->{r[1]} +4: OPT {r[2]} "
          f"gain {r[3]}.")
print(f"joint {joint_rows}; targeted {target_rows}.")
print(f"demand {[(r[0], r[1], r[2], float(r[3])) for r in demand_rows]}; "
      f"splits {split_rows}.")
print(f"scaling {[(str(t), str(f)) for t, f in scale_rows]}; "
      f"nodecap {nodecap_rows}; unit OPT {u_min} "
      f"mincuts {u_cnt} second {u_second}.")
print(f"random 300: worst packing/optimum ratio "
      f"{float(worst_pack_ratio):.6f}; no disagreement.")
