#!/usr/bin/env python3
"""Independent witness for steinernet.m (Steiner-tree
cable network design: seven buildings, six optional
junction cabinets, candidate duct graph with seeded
terrain factors, activation cost per cabinet used;
exact Dreyfus-Wagner DP in the script, three classical
heuristics, activation sweep, thresholds, break-even,
cabinet-banning values; synthetic seeded instance).

Parameters are parsed out of steinernet.m and
cross-checked against the constants below.  Every
printed value is recomputed or certified by routes
different from the script's:

  * exact optima by a mixed-integer program
    (scipy/HiGHS) with a single-commodity flow
    formulation -- segment binaries, cabinet
    binaries, flow from building 1 supplying every
    other building, flow only on built segments,
    segments incident to a cabinet only if it is
    activated -- where the script runs subset DP;
  * the printed optimal and heuristic trees are
    certified directly: every edge is a candidate
    segment, the buildings are connected, the
    printed cost equals the tree's true cost
    (segments plus activation), and the optimal
    tree's cost equals the ILP optimum, so it is
    optimal regardless of tie-breaking;
  * cabinet counts in sweep / threshold rows are
    certified against the minimum and maximum
    cabinet count over all ILP optima at that F
    (secondary objectives under a cost cap), and
    the threshold rows are certified as first on
    the grid by those count ranges;
  * the break-even is certified by ILP minima of
    segment cost over exactly-zero-cabinet and
    exactly-one-cabinet trees, and by ILP optima
    just below and just above Fstar;
  * an LP relaxation of the same formulation
    bounds the optimum from below;
  * heuristics are also recomputed here with the
    script's stated tie rules and matched edge
    for edge;
  * the seeded instance is regenerated from the
    Park-Miller recurrence stated in the header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint
from scipy.optimize import milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "steinernet.m"),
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


NT = int(scalar("nt"))
NS = int(scalar("ns"))
KNEAR = int(scalar("knear"))
F0 = scalar("F")
SEED = int(scalar("seed"))
check((NT, NS, KNEAR, F0, SEED)
      == (7, 6, 3, 10.0, 20261266),
      "header constants drifted")
N = NT + NS

# --- regenerate the seeded instance --------------
state = SEED


def draw():
    global state
    state = (48271 * state) % 2147483647
    return state / 2147483647


xy = []
for i in range(N):
    u1, u2 = draw(), draw()
    if i < NT:
        xy.append((math.floor(101 * u1),
                   math.floor(81 * u2)))
    else:
        xy.append((20 + math.floor(61 * u1),
                   15 + math.floor(51 * u2)))
length = [[math.hypot(xy[i][0] - xy[j][0],
                      xy[i][1] - xy[j][1])
           for j in range(N)] for i in range(N)]
adj = [[False] * N for _ in range(N)]
for i in range(N):
    taken = {i}
    for _ in range(KNEAR):
        bj = min((length[i][j], j) for j in range(N)
                 if j not in taken)[1]
        taken.add(bj)
        adj[i][bj] = adj[bj][i] = True
in_t = {0}
while len(in_t) < N:
    _, bi, bj = min((length[i][j], i, j)
                    for i in in_t for j in range(N)
                    if j not in in_t)
    adj[bi][bj] = adj[bj][bi] = True
    in_t.add(bj)
EDGES = [(i, j) for i in range(N)
         for j in range(i + 1, N) if adj[i][j]]
M = len(EDGES)
FACTOR = []
ECOST = []
for (i, j) in EDGES:
    f = 0.55 + 1.5 * draw()
    FACTOR.append(f)
    ECOST.append(length[i][j] * f)
EIDX = {e: k for k, e in enumerate(EDGES)}

# --- ILP: flow formulation -----------------------
# Variables: x_e (M), y_v (NS cabinets),
# flow on each directed arc (2M).
NV = M + NS + 2 * M


def solve_ilp(F, banned=None, count_eq=None,
              cost_cap=None, objective="total",
              relax=False):
    """Return (objective value, cabinet count in
    solution) or (None, None) if infeasible.
    objective: 'total' (segments + F*cabinets),
    'cable' (segments only), 'mincount',
    'maxcount' (cabinet count, under cost_cap)."""
    c = np.zeros(NV)
    if objective == "total":
        c[:M] = ECOST
        c[M:M + NS] = F
    elif objective == "cable":
        c[:M] = ECOST
    elif objective == "mincount":
        c[M:M + NS] = 1.0
    elif objective == "maxcount":
        c[M:M + NS] = -1.0
    rows, lo, hi = [], [], []

    def add(coefs, l_, h_):
        row = np.zeros(NV)
        for idx, val in coefs:
            row[idx] += val
        rows.append(row)
        lo.append(l_)
        hi.append(h_)

    # Flow balance: root supplies NT-1, other
    # buildings demand 1, cabinets transship.
    for v in range(N):
        coefs = []
        for e, (i, j) in enumerate(EDGES):
            if i == v:
                coefs.append((M + NS + 2 * e, 1.0))
                coefs.append((M + NS + 2 * e + 1, -1.0))
            if j == v:
                coefs.append((M + NS + 2 * e + 1, 1.0))
                coefs.append((M + NS + 2 * e, -1.0))
        demand = (NT - 1) if v == 0 else (
            -1 if v < NT else 0)
        add(coefs, demand, demand)
    # Flow only on built segments.
    for e in range(M):
        for d_ in range(2):
            add([(M + NS + 2 * e + d_, 1.0),
                 (e, -(NT - 1))], -np.inf, 0.0)
    # Segment incident to a cabinet needs it on.
    for e, (i, j) in enumerate(EDGES):
        for v in (i, j):
            if v >= NT:
                add([(e, 1.0), (M + v - NT, -1.0)],
                    -np.inf, 0.0)
    if banned is not None:
        add([(M + banned - NT, 1.0)], 0.0, 0.0)
    if count_eq is not None:
        add([(M + k, 1.0) for k in range(NS)],
            count_eq, count_eq)
    if cost_cap is not None:
        add([(e, ECOST[e]) for e in range(M)]
            + [(M + k, F) for k in range(NS)],
            -np.inf, cost_cap)
    integrality = np.zeros(NV)
    if not relax:
        integrality[:M + NS] = 1
    upper = np.full(NV, np.inf)
    upper[:M + NS] = 1.0
    upper[M + NS:] = NT - 1
    res = milp(c, integrality=integrality,
               bounds=Bounds(np.zeros(NV), upper),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)))
    if not res.success:
        return None, None
    count = int(round(sum(res.x[M:M + NS])))
    return float(res.fun), count


def opt_and_count_range(F, banned=None):
    opt, _ = solve_ilp(F, banned=banned)
    if opt is None:
        return None, None, None
    cap = opt + 1e-6
    mn, _ = solve_ilp(F, banned=banned, cost_cap=cap,
                      objective="mincount")
    mx, _ = solve_ilp(F, banned=banned, cost_cap=cap,
                      objective="maxcount")
    return opt, int(round(mn)), int(round(-mx))


OPT, OPT_MINC, OPT_MAXC = opt_and_count_range(F0)
check(OPT is not None, "ILP base infeasible")
LP_BOUND, _ = solve_ilp(F0, relax=True)
check(LP_BOUND <= OPT + 1e-6,
      f"LP bound {LP_BOUND} above optimum {OPT}")

# --- heuristics recomputed with stated tie rules -
def floyd(F):
    INF = 1e100
    W = [[INF] * N for _ in range(N)]
    nxt = [[None] * N for _ in range(N)]
    for i in range(N):
        W[i][i] = 0.0
        nxt[i][i] = i
    for e, (i, j) in enumerate(EDGES):
        W[i][j] = ECOST[e] + (F if j >= NT else 0)
        nxt[i][j] = j
        W[j][i] = ECOST[e] + (F if i >= NT else 0)
        nxt[j][i] = i
    for k in range(N):
        for i in range(N):
            for j in range(N):
                if W[i][k] + W[k][j] < W[i][j]:
                    W[i][j] = W[i][k] + W[k][j]
                    nxt[i][j] = nxt[i][k]
    return W, nxt


def add_path(tree, nxt, a, b):
    cur = a
    while cur != b:
        nx = nxt[cur][b]
        tree.add(tuple(sorted((cur, nx))))
        cur = nx


def prune(tree):
    tree = set(tree)
    changed = True
    while changed:
        changed = False
        deg = [0] * N
        for i, j in tree:
            deg[i] += 1
            deg[j] += 1
        for e in list(tree):
            for v in e:
                if v >= NT and deg[v] == 1:
                    tree.discard(e)
                    changed = True
    return tree


def tree_cost(tree, F):
    nodes = set()
    for i, j in tree:
        nodes.add(i)
        nodes.add(j)
    return (sum(ECOST[EIDX[e]] for e in tree)
            + F * len([v for v in nodes if v >= NT]))


W0, NXT0 = floyd(F0)
# H1 metric MST.
in_t = {0}
h1 = set()
while len(in_t) < NT:
    _, bi, bj = min((W0[i][j], i, j) for i in in_t
                    for j in range(NT) if j not in in_t)
    add_path(h1, NXT0, bi, bj)
    in_t.add(bj)
H1 = prune(h1)
# H2 all-node MST on segment costs.
emat = {}
for e, (i, j) in enumerate(EDGES):
    emat[(i, j)] = emat[(j, i)] = ECOST[e]
in_t = {0}
h2 = set()
while len(in_t) < N:
    _, bi, bj = min((emat[(i, j)], i, j) for i in in_t
                    for j in range(N)
                    if j not in in_t and (i, j) in emat)
    h2.add(tuple(sorted((bi, bj))))
    in_t.add(bj)
H2 = prune(h2)
# H3 shortest-path heuristic from building 0.
tree_nodes = {0}
done = {0}
h3 = set()
while len(done) < NT:
    _, bt, bv = min((W0[t][v], t, v)
                    for t in range(NT) if t not in done
                    for v in tree_nodes)
    before = set(h3)
    add_path(h3, NXT0, bt, bv)
    for i, j in h3:
        tree_nodes.add(i)
        tree_nodes.add(j)
    tree_nodes.add(bt)
    done.add(bt)
H3 = prune(h3)
HEUR = [H1, H2, H3]

# --- sweep, thresholds, break-even, bans ---------
GRID = list(range(0, 82, 2))
grid_opt = {}
grid_range = {}
for Fv in GRID:
    o, mn, mx = opt_and_count_range(float(Fv))
    grid_opt[Fv] = o
    grid_range[Fv] = (mn, mx)
C0_ILP, _ = solve_ilp(0.0, count_eq=0,
                      objective="cable")
CABLE1_ILP, _ = solve_ilp(0.0, count_eq=1,
                          objective="cable")
FSTAR = C0_ILP - CABLE1_ILP
below, below_mn, below_mx = opt_and_count_range(
    FSTAR - 0.01)
above, above_mn, above_mx = opt_and_count_range(
    FSTAR + 0.01)
check(below < C0_ILP - 1e-9 and below_mn >= 1,
      "below Fstar a cabinet should pay")
check(abs(above - C0_ILP) <= 1e-6
      and above_mx == 0,
      "above Fstar no cabinet should pay")
# Cabinet-count crossovers cited in the note:
# min segment cost over exactly-k-cabinet trees.
CABLE = {}
for kk in range(4):
    CABLE[kk], _ = solve_ilp(0.0, count_eq=kk,
                             objective="cable")
check(abs(CABLE[0] - C0_ILP) <= 1e-6
      and abs(CABLE[1] - CABLE1_ILP) <= 1e-6,
      "exactly-k cable minima inconsistent")
# 3 -> 2 cabinets at F = cable2 - cable3;
# 2 -> 1 at F = cable1 - cable2.
CROSS32 = CABLE[2] - CABLE[3]
CROSS21 = CABLE[1] - CABLE[2]
for cross, hi_count in ((CROSS32, 3), (CROSS21, 2)):
    _, mn_b, _ = opt_and_count_range(cross - 0.01)
    _, _, mx_a = opt_and_count_range(cross + 0.01)
    check(mn_b >= hi_count and mx_a <= hi_count - 1,
          f"crossover {cross} count step wrong")
BAN = {}
for s in range(NT, N):
    BAN[s], _, _ = opt_and_count_range(F0, banned=s)

# --- run the .m under Taraz and compare ----------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "steinernet.m")],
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
    want = float(want)
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"{label}: printed {got}, expected {want}")
    return got


# Header and instance.
take(NT, "nt")
take(NS, "ns")
take(N, "n")
take(KNEAR, "knear")
take(F0, "F")
take(SEED, "seed")
for i in range(N):
    take(xy[i][0], f"node {i + 1} x")
    take(xy[i][1], f"node {i + 1} y")
    take(1 if i < NT else 0, f"node {i + 1} flag")
take(M, "segment count")
for e, (i, j) in enumerate(EDGES):
    take(i + 1, f"segment {e} i")
    take(j + 1, f"segment {e} j")
    take(length[i][j], f"segment {e} length")
    take(FACTOR[e], f"segment {e} factor")
    take(ECOST[e], f"segment {e} cost")


def read_tree(label):
    """Read count lines + edges; return tree as
    0-based sorted edge list, certifying that
    edges are candidate segments, sorted, and
    connect every building."""
    global pos
    ne = int(round(printed[pos])) \
        if pos < len(printed) else -1
    pos += 1
    ncab = int(round(printed[pos])) \
        if pos < len(printed) else -1
    pos += 1
    tree = []
    for _ in range(max(ne, 0)):
        i = int(round(printed[pos])) - 1
        j = int(round(printed[pos + 1])) - 1
        pos += 2
        tree.append((i, j))
    check(tree == sorted(tree)
          and len(set(tree)) == len(tree),
          f"{label}: edges not sorted/unique")
    check(all(e in EIDX for e in tree),
          f"{label}: edge not a candidate segment")
    nodes = set()
    for i, j in tree:
        nodes.add(i)
        nodes.add(j)
    cabs = sorted(v for v in nodes if v >= NT)
    check(ncab == len(cabs),
          f"{label}: cabinet count {ncab} "
          f"!= {len(cabs)}")
    # Connectivity of buildings.
    reach = {0}
    frontier = [0]
    while frontier:
        v = frontier.pop()
        for i, j in tree:
            w = j if i == v else i if j == v else None
            if w is not None and w not in reach:
                reach.add(w)
                frontier.append(w)
    check(all(t in reach for t in range(NT)),
          f"{label}: buildings not connected")
    check(len(tree) == len(nodes) - 1,
          f"{label}: not a tree "
          f"({len(tree)} edges, {len(nodes)} nodes)")
    return tree, cabs


# Optimum block.
opt_printed = take(OPT, "optimum cost")
seg_printed = printed[pos]
pos += 1
act_printed = printed[pos]
pos += 1
opt_tree, opt_cabs = read_tree("optimum")
check(abs(act_printed - F0 * len(opt_cabs))
      <= 1e-9 + 1e-6 * act_printed,
      "optimum activation cost != F * cabinets")
check(abs(tree_cost(set(opt_tree), F0) - OPT)
      <= 1e-6 * OPT,
      "printed optimal tree cost != ILP optimum")
check(abs(seg_printed
          - sum(ECOST[EIDX[e]] for e in opt_tree))
      <= 1e-6 * OPT,
      "optimum segment cost != tree segment sum")
check(OPT_MINC <= len(opt_cabs) <= OPT_MAXC,
      "optimum cabinet count outside ILP range")
for v in opt_cabs:
    take(v + 1, "cabinet used")

# Heuristic blocks.
heur_costs = []
for h, tree_want in enumerate(HEUR, start=1):
    want_cost = tree_cost(tree_want, F0)
    heur_costs.append(want_cost)
    take(want_cost, f"H{h} cost")
    take(100 * (want_cost - OPT) / OPT, f"H{h} gap %")
    tree, cabs = read_tree(f"H{h}")
    check(set(tree) == set(tree_want),
          f"H{h}: printed tree != recomputed tree")
    check(abs(tree_cost(set(tree), F0) - want_cost)
          <= 1e-6 * want_cost,
          f"H{h}: printed tree true cost mismatch")

# Cabinet-free comparator.
take(C0_ILP, "C0")
take(0, "cabinets at F=10000")
take(C0_ILP - OPT, "saving vs C0")
take(100 * (C0_ILP - OPT) / C0_ILP, "saving % vs C0")

# F sweep rows.
for Fv in [0, 10, 20, 30, 40, 50, 60, 70]:
    take(Fv, f"sweep F={Fv}")
    take(grid_opt[Fv], f"sweep F={Fv} cost")
    ne = printed[pos]
    pos += 1
    ncab = printed[pos]
    pos += 1
    mn, mx = grid_range[Fv]
    check(mn <= ncab <= mx,
          f"sweep F={Fv}: cabinets {ncab} "
          f"outside ILP range [{mn},{mx}]")
    check(ne >= NT - 1,
          f"sweep F={Fv}: too few edges {ne}")
    take(grid_opt[Fv] - Fv * ncab,
         f"sweep F={Fv} segment cost")

# Thresholds: certify first-on-grid by ILP count
# ranges, and printed values against ILP optima.
first0 = next(Fv for Fv in GRID
              if grid_range[Fv][1] == 0)
first1 = next(Fv for Fv in GRID
              if grid_range[Fv][1] <= 1)
take(first0, "first F with no cabinet")
take(grid_opt[first0], "cost at first no-cabinet F")
take(grid_opt[first0 - 2], "cost one grid step below")
prev_cabs = printed[pos]
pos += 1
mn, mx = grid_range[first0 - 2]
check(mn <= prev_cabs <= mx and mn >= 1,
      "cabinets below no-cabinet threshold")
take(first1, "first F with at most one cabinet")
take(grid_opt[first1], "cost at first <=1 F")
take(grid_opt[first1 - 2], "cost one grid step below")
prev_cabs = printed[pos]
pos += 1
mn, mx = grid_range[first1 - 2]
check(mn <= prev_cabs <= mx and mn >= 2,
      "cabinets below <=1 threshold")

# Break-even.
take(FSTAR, "Fstar")
take(C0_ILP, "break-even C0")
take(CABLE1_ILP, "break-even cable1")

# Cabinet bans.
for s in range(NT, N):
    take(s + 1, f"ban node {s + 1}")
    if BAN[s] is None:
        take(-1, f"ban {s + 1} infeasible")
        take(-1, f"ban {s + 1} increase")
        take(-1, f"ban {s + 1} increase %")
    else:
        take(BAN[s], f"ban {s + 1} cost")
        take(BAN[s] - OPT, f"ban {s + 1} increase")
        take(100 * (BAN[s] - OPT) / OPT,
             f"ban {s + 1} increase %")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum {OPT:.4f} at F={F0:g} "
      f"(cabinets {opt_cabs and [v + 1 for v in opt_cabs]}); "
      f"LP bound {LP_BOUND:.4f} "
      f"(gap {OPT - LP_BOUND:.4f}); "
      f"C0 {C0_ILP:.4f}, cable1 {CABLE1_ILP:.4f}, "
      f"Fstar {FSTAR:.4f}.")
print(f"cable by cabinet count "
      f"{[round(CABLE[kk], 4) for kk in range(4)]}; "
      f"crossovers 3->2 at {CROSS32:.4f}, "
      f"2->1 at {CROSS21:.4f}.")
for h, c in enumerate(heur_costs, start=1):
    print(f"H{h} {c:.4f} "
          f"(gap {100 * (c - OPT) / OPT:.2f}%).")
for Fv in [0, 10, 20, 30, 40, 50, 60, 70]:
    print(f"F {Fv}: optimum {grid_opt[Fv]:.4f}, "
          f"cabinets in [{grid_range[Fv][0]},"
          f"{grid_range[Fv][1]}].")
for s in range(NT, N):
    print(f"ban cabinet {s + 1}: "
          + ("infeasible" if BAN[s] is None else
             f"{BAN[s]:.4f} "
             f"(+{100 * (BAN[s] - OPT) / OPT:.2f}%)")
          + ".")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
