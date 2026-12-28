#!/usr/bin/env python3
"""Independent witness for flexchain.m (process
flexibility and the long chain: four plants,
four products, binary demand, flexibility graph
chosen before demand, sales allocated after.
After Jordan and Graves, Management Science
41(4), 577-594 (1995)).

Different route from the .m throughout.  The .m
computes scenario sales by the min-cut formula
(minimum over plant subsets of excluded
capacity plus reachable demand).  Here scenario
sales come from the primal transportation LP
solved directly with scipy.optimize.linprog
(HiGHS): flow variables on graph edges, plant
capacity and product demand constraints.  Two
further independent checks: every one of the
2^16 = 65536 flexibility graphs is enumerated
(best expected sales by edge count, and the
global profit optimum at the base link cost),
with the frontier example graphs re-verified by
LP; and a seeded simulation of demand draws
estimates expected sales of the dedicated,
chain and full structures a second way.

Structural claims checked, not just numbers:
base expected sales 28 / 34 / 35 / 35.5 for
dedicated / pairs / chain / full, so the chain
with 8 edges captures 93.33% of the
full-flexibility gain and pairs with the same
8 edges only 80% (rewiring, not edge count);
the chain is optimal among ALL 8-edge graphs
(72 optima) and attains the global profit
optimum over all 65536 graphs at margin 100,
link cost 40 (profit 3180, 72 graphs); 12 edges
already reach the full-flexibility sales level;
chain equals full in 12 of 16 scenarios and
trails by exactly 2 in the four scenarios with
two cyclically adjacent high demands; the
winning named structure moves full -> chain ->
dedicated as link cost rises, with break-evens
6.25 (chain vs full) and 175 (chain vs
dedicated); flexibility gain grows with demand
spread while chain capture falls from 100% to
80%; correlation kills the gain (zero at
rho = 1, dedicated sales constant); in the
asymmetric case the chain captures 97.5% but
is NOT optimal among 8-edge graphs (best 37.0
against chain 36.875), and chain ordering
matters by 0.25 between best and worst of the
24 permutations, the identity ordering being
among the 12 best.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import itertools
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "flexchain.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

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
check("Jordan" in SRC and "Graves" in SRC
      and "577-594" in SRC, "citation missing")


def param(name):
    return float(re.search(
        rf"^{name} = ([0-9.]+);", SRC, re.M).group(1))


CAP_EACH = param("capEach")
MEAN_EACH = param("meanEach")
SPREAD = param("spread")
MARGIN = param("margin")
LINK = param("linkCost")
check((CAP_EACH, MEAN_EACH, SPREAD, MARGIN, LINK)
      == (10.0, 10.0, 6.0, 100.0, 40.0),
      f"params {CAP_EACH} {MEAN_EACH} {SPREAD} "
      f"{MARGIN} {LINK}")
EDGES = [4, 8, 8, 16]
BITS = list(itertools.product([0, 1], repeat=4))


def adj_of(edges):
    a = np.zeros((4, 4))
    for i, j in edges:
        a[i, j] = 1
    return a


DED = [(i, i) for i in range(4)]
STRUCTS = [adj_of(DED),
           adj_of(DED + [(0, 1), (1, 0), (2, 3),
                         (3, 2)]),
           adj_of(DED + [(0, 1), (1, 2), (2, 3),
                         (3, 0)]),
           np.ones((4, 4))]
for s, a in enumerate(STRUCTS):
    check(int(a.sum()) == EDGES[s],
          f"structure {s} edge count {a.sum()}")


# --- scenario sales by primal transportation LP ------
_lp_cache = {}


def lp_sales(adj, cap, dem):
    key = (adj.tobytes(), tuple(cap), tuple(dem))
    if key in _lp_cache:
        return _lp_cache[key]
    # Variables x[i, j] flattened; maximise flow on
    # graph edges, disallowed flows bounded to 0.
    c = -adj.reshape(-1)
    a_ub = np.zeros((8, 16))
    for i in range(4):
        a_ub[i, i * 4:(i + 1) * 4] = 1
    for j in range(4):
        a_ub[4 + j, j::4] = 1
    bounds = [(0, None) if adj[i, j] else (0, 0)
              for i in range(4) for j in range(4)]
    res = linprog(c, A_ub=a_ub,
                  b_ub=np.concatenate([cap, dem]),
                  bounds=bounds, method="highs")
    check(res.success, f"LP failed {res.message}")
    val = float(-res.fun)
    _lp_cache[key] = val
    return val


def scenario_sales(adj, cap, means, spread):
    return np.array([
        lp_sales(adj, cap,
                 [means[j] + spread * (2 * b[j] - 1)
                  for j in range(4)])
        for b in BITS])


def expected(adj, cap, means, spread, rho=0.0):
    scen = scenario_sales(adj, cap, means, spread)
    prob = np.full(16, (1 - rho) / 16)
    prob[0] += rho / 2
    prob[15] += rho / 2
    return float(prob @ scen), scen


def capture(sales, ded, full):
    return 100 * (sales - ded) / (full - ded) \
        if full > ded else 0.0


CAP = [CAP_EACH] * 4
MEANS = [MEAN_EACH] * 4
base = [expected(a, CAP, MEANS, SPREAD)
        for a in STRUCTS]
base_sales = [b[0] for b in base]
check(all(close(x, y, 1e-9) for x, y in
          zip(base_sales, [28, 34, 35, 35.5])),
      f"base sales {base_sales}")
check(close(capture(base_sales[2], base_sales[0],
                    base_sales[3]), 93.3333333, 1e-6)
      and close(capture(base_sales[1], base_sales[0],
                        base_sales[3]), 80.0, 1e-9),
      "capture chain/pairs")
# Scenario-level structure: chain = full except
# the four two-adjacent-high scenarios, gap 2.
ded_sc, chain_sc, full_sc = base[0][1], base[2][1], \
    base[3][1]
check(np.all(chain_sc <= full_sc + 1e-9)
      and np.all(ded_sc <= chain_sc + 1e-9),
      "scenario ordering ded <= chain <= full")
gap = full_sc - chain_sc
check(int((gap < 1e-9).sum()) == 12
      and close(gap.max(), 2.0, 1e-9)
      and all(close(gap[s], 2.0, 1e-9)
              for s in range(16) if gap[s] > 1e-9),
      f"chain-full scenario gaps {gap}")
adj_high = [s for s, b in enumerate(BITS)
            if sum(b) == 2 and any(
                b[j] and b[(j + 1) % 4]
                for j in range(4))]
check(all(gap[s] > 1 for s in adj_high)
      and len(adj_high) == 4,
      "gap scenarios are adjacent-high pairs")

# --- enumeration of all 65536 graphs -----------------
# Min-cut evaluation (the .m formula) is used only
# to scan all graphs; frontier examples are then
# re-verified by the LP route above.


def enum_graphs(cap, means, spread, edge_counts=None):
    bits = np.array([[1 if (s >> j) & 1 else 0
                      for j in range(4)]
                     for s in range(16)], float)
    dem = np.array(means) + spread * (2 * bits - 1)
    dem_sum = np.zeros((16, 16))
    cap_comp = np.zeros(16)
    for mask in range(16):
        js = [j for j in range(4) if mask >> j & 1]
        if js:
            dem_sum[:, mask] = dem[:, js].sum(axis=1)
        cap_comp[mask] = sum(cap[i] for i in range(4)
                             if i not in js)
    frontier = {}
    best_profit = (-1e18, 0)
    for g in range(65536):
        k = bin(g).count("1")
        if edge_counts is not None \
                and k not in edge_counts:
            continue
        row_mask = [(g >> (i * 4)) & 15
                    for i in range(4)]
        neigh = [0] * 16
        for a in range(1, 16):
            lsb = a & -a
            i = lsb.bit_length() - 1
            neigh[a] = neigh[a ^ lsb] | row_mask[i]
        sales = float((cap_comp[None, :]
                       + dem_sum[:, neigh])
                      .min(axis=1).mean())
        if k not in frontier \
                or sales > frontier[k][0] + 1e-9:
            frontier[k] = (sales, 1, g)
        elif abs(sales - frontier[k][0]) < 1e-9:
            frontier[k] = (sales, frontier[k][1] + 1,
                           frontier[k][2])
        profit = MARGIN * sales - LINK * k
        if profit > best_profit[0] + 1e-9:
            best_profit = (profit, 1)
        elif abs(profit - best_profit[0]) < 1e-9:
            best_profit = (profit, best_profit[1] + 1)
    return frontier, best_profit


frontier, best_profit = enum_graphs(CAP, MEANS, SPREAD)
exp_frontier = [0, 7, 14, 21, 28, 29.5, 31, 32.75,
                35, 35.125, 35.25, 35.375, 35.5,
                35.5, 35.5, 35.5, 35.5]
exp_counts = [1, 16, 72, 96, 24, 288, 936, 576, 72,
              672, 1440, 1008, 204, 240, 96, 16, 1]
for k in range(17):
    check(close(frontier[k][0], exp_frontier[k], 1e-9)
          and frontier[k][1] == exp_counts[k],
          f"frontier k={k}: {frontier[k]}")
    # LP re-verification of the example graph.
    g = frontier[k][2]
    adj = np.array([[1.0 if (g >> (i * 4 + j)) & 1
                     else 0.0 for j in range(4)]
                    for i in range(4)])
    lp_val, _ = expected(adj, CAP, MEANS, SPREAD)
    check(close(lp_val, frontier[k][0], 1e-9),
          f"frontier k={k} LP {lp_val} vs "
          f"enumeration {frontier[k][0]}")
check(close(frontier[8][0], base_sales[2], 1e-9),
      "chain not optimal among 8-edge graphs")
check(close(best_profit[0], 3180.0, 1e-9)
      and best_profit[1] == 72,
      f"global profit optimum {best_profit}")
check(close(MARGIN * base_sales[2] - LINK * 8,
            best_profit[0], 1e-9),
      "chain does not attain global profit optimum")
check(close(frontier[12][0], base_sales[3], 1e-9),
      "12 edges should reach full-flexibility sales")

# --- sensitivities -----------------------------------
link_list = [0, 5, 10, 20, 40, 80, 160, 200]
link_rows = []
for f in link_list:
    profits = [MARGIN * base_sales[s] - f * EDGES[s]
               for s in range(4)]
    link_rows.append((f, profits,
                      int(np.argmax(profits)) + 1))
check([r[2] for r in link_rows]
      == [4, 4, 3, 3, 3, 3, 3, 1],
      f"link-cost winners {[r[2] for r in link_rows]}")
breakevens = [MARGIN * (base_sales[2] - base_sales[0]) / 4,
              MARGIN * (base_sales[4 - 1]
                        - base_sales[2]) / 8,
              MARGIN * (base_sales[1] - base_sales[0]) / 4,
              MARGIN * (base_sales[3] - base_sales[0]) / 12]
check(all(close(x, y, 1e-9) for x, y in
          zip(breakevens, [175, 6.25, 150, 62.5])),
      f"break-evens {breakevens}")

spread_rows = []
for s_spread in (0, 2, 4, 6, 8, 10):
    sales = [expected(a, CAP, MEANS, s_spread)[0]
             for a in STRUCTS]
    spread_rows.append((s_spread, sales))
check(all(close(r[1][3] - r[1][0], g, 1e-9)
          for r, g in zip(spread_rows,
                          [0, 2.5, 5, 7.5, 10, 12.5])),
      "flexibility gain by spread")
check(all(close(capture(r[1][2], r[1][0], r[1][3]), c,
                1e-6)
          for r, c in zip(spread_rows,
                          [0, 100, 100, 93.3333333,
                           85, 80])),
      "chain capture by spread")

rho_rows = []
for rho in (0, 0.25, 0.5, 0.75, 0.9, 1):
    sales = [expected(a, CAP, MEANS, SPREAD, rho)[0]
             for a in STRUCTS]
    rho_rows.append((rho, sales))
check(all(close(r[1][0], 28.0, 1e-9)
          for r in rho_rows),
      "dedicated sales should not move with rho")
check(all(rho_rows[i][1][2] > rho_rows[i + 1][1][2]
          for i in range(5)),
      "chain sales not falling in rho")
check(close(rho_rows[-1][1][3] - rho_rows[-1][1][0],
            0.0, 1e-9),
      "flexibility gain should vanish at rho=1")

cap_rows = []
for c in (7, 8, 9, 10, 11, 12, 13):
    sales = [expected(a, [c] * 4, MEANS, SPREAD)[0]
             for a in STRUCTS]
    cap_rows.append((c, sales))
check(all(cap_rows[i][1][2] < cap_rows[i + 1][1][2]
          for i in range(6)),
      "chain sales not rising in capacity")
check(all(close(capture(r[1][2], r[1][0], r[1][3]), c,
                1e-6)
          for r, c in zip(cap_rows,
                          [90.4761905, 100, 96.2962963,
                           93.3333333, 100, 100, 100])),
      "chain capture by capacity")

# --- asymmetric case and chain orderings -------------
CAP_A = [14.0, 8, 12, 6]
MEANS_A = [13.0, 7, 11, 9]
SPREAD_A = 4.0
sales_a = [expected(a, CAP_A, MEANS_A, SPREAD_A)[0]
           for a in STRUCTS]
check(all(close(x, y, 1e-9) for x, y in
          zip(sales_a, [32, 35, 36.875, 37])),
      f"asymmetric sales {sales_a}")
check(close(capture(sales_a[2], sales_a[0],
                    sales_a[3]), 97.5, 1e-9),
      "asymmetric chain capture")
frontier_a, _ = enum_graphs(CAP_A, MEANS_A, SPREAD_A,
                            edge_counts={8})
check(close(frontier_a[8][0], 37.0, 1e-9)
      and frontier_a[8][1] == 44
      and frontier_a[8][0] > sales_a[2],
      f"asymmetric best 8-edge {frontier_a[8]} "
      f"vs chain {sales_a[2]}")
perm_vals = []
for p in itertools.permutations(range(4)):
    adj = np.zeros((4, 4))
    for i in range(4):
        adj[i, p[i]] = 1
        adj[i, p[(i + 1) % 4]] = 1
    perm_vals.append(
        (expected(adj, CAP_A, MEANS_A, SPREAD_A)[0],
         tuple(x + 1 for x in p)))
best_perm = max(v for v, _ in perm_vals)
worst_perm = min(v for v, _ in perm_vals)
mean_perm = sum(v for v, _ in perm_vals) / 24
n_at_best = sum(1 for v, _ in perm_vals
                if abs(v - best_perm) < 1e-9)
first_best = [p for v, p in perm_vals
              if abs(v - best_perm) < 1e-9][0]
first_worst = [p for v, p in perm_vals
               if abs(v - worst_perm) < 1e-9][0]
check(close(best_perm, 36.875, 1e-9)
      and close(worst_perm, 36.625, 1e-9)
      and close(mean_perm, 36.7916667, 1e-6)
      and n_at_best == 12,
      f"perm best/worst/mean {best_perm} "
      f"{worst_perm} {mean_perm} n {n_at_best}")
check(first_best == (1, 2, 3, 4)
      and first_worst == (2, 4, 1, 3),
      f"first best/worst perm {first_best} "
      f"{first_worst}")
check(close(dict((p, v) for v, p in perm_vals)
            [(1, 2, 3, 4)], best_perm, 1e-9),
      "identity ordering should be among the best")

# --- seeded simulation of demand draws ---------------
rng = np.random.default_rng(20261227)
n_draws = 400000
draw_bits = rng.integers(0, 2, size=(n_draws, 4))
dem_draws = MEAN_EACH + SPREAD * (2 * draw_bits - 1)


def sim_sales(adj):
    sales = np.full(n_draws, 1e100)
    for mask in range(16):
        plants = [i for i in range(4) if mask >> i & 1]
        neigh = [j for j in range(4)
                 if any(adj[i, j] for i in plants)]
        f = CAP_EACH * (4 - len(plants)) \
            + (dem_draws[:, neigh].sum(axis=1)
               if neigh else 0.0)
        sales = np.minimum(sales, f)
    return sales


for s in (0, 2, 3):
    sales = sim_sales(STRUCTS[s])
    batches = sales.reshape(40, -1).mean(axis=1)
    est = float(sales.mean())
    se = float(batches.std(ddof=1) / np.sqrt(40))
    check(abs(est - base_sales[s]) < 5 * se + 1e-9,
          f"sim structure {s}: {est} vs exact "
          f"{base_sales[s]} (se {se})")

# --- expected printed stream, in .m order -------------
total_mean = 4 * MEAN_EACH
total_cap = 4 * CAP_EACH
exp = [4, CAP_EACH, MEAN_EACH, MEAN_EACH - SPREAD,
       MEAN_EACH + SPREAD, SPREAD, 16, MARGIN, LINK,
       total_cap, total_mean, 1 / 16]
for s in range(4):
    exp += [EDGES[s], base_sales[s],
            total_mean - base_sales[s],
            base_sales[s] / total_mean,
            total_cap - base_sales[s],
            capture(base_sales[s], base_sales[0],
                    base_sales[3]),
            MARGIN * base_sales[s] - LINK * EDGES[s]]
for sc, b in enumerate(BITS):
    exp += [sum(b),
            sum(MEAN_EACH + SPREAD * (2 * b[j] - 1)
                for j in range(4)),
            1 / 16, ded_sc[sc], chain_sc[sc],
            full_sc[sc]]
exp += [base_sales[1] - base_sales[0],
        base_sales[2] - base_sales[1],
        base_sales[3] - base_sales[2],
        (base_sales[2] - base_sales[0]) / 4,
        (base_sales[3] - base_sales[2]) / 8] \
    + breakevens
for f, profits, best_idx in link_rows:
    exp += [f] + profits + [max(profits), best_idx]
for s_spread, sales in spread_rows:
    exp += [s_spread] + sales + [
        capture(sales[2], sales[0], sales[3])]
for rho, sales in rho_rows:
    exp += [rho] + sales + [
        capture(sales[2], sales[0], sales[3])]
for c, sales in cap_rows:
    exp += [c] + sales + [
        capture(sales[2], sales[0], sales[3])]
exp += CAP_A + MEANS_A + [SPREAD_A, sum(CAP_A),
                          sum(MEANS_A)]
for s in range(4):
    exp += [EDGES[s], sales_a[s],
            sales_a[s] / sum(MEANS_A),
            capture(sales_a[s], sales_a[0],
                    sales_a[3]),
            MARGIN * sales_a[s] - LINK * EDGES[s]]
exp += [24, best_perm, worst_perm, mean_perm,
        n_at_best] + list(first_best) \
    + list(first_worst) \
    + [best_perm - worst_perm,
       100 * (best_perm - worst_perm) / worst_perm]
exp += [0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0,
        1.0, 1.0]
check(len(exp) == 371, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 371, f"printed {len(v)}, expected 371")
for i, want in enumerate(exp):
    check(close(v[i], want, 1e-7),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (flexchain: 4 plants, "
      f"4 products, capacity/mean {CAP_EACH:g}, "
      f"spread {SPREAD:g}, margin {MARGIN:g}, link "
      f"{LINK:g}; expected sales dedicated "
      f"{base_sales[0]:g}, pairs {base_sales[1]:g}, "
      f"chain {base_sales[2]:g}, full "
      f"{base_sales[3]:g}; chain capture "
      f"{capture(base_sales[2], base_sales[0], base_sales[3]):.2f}% "
      f"with 8 edges vs pairs "
      f"{capture(base_sales[1], base_sales[0], base_sales[3]):g}%; "
      f"chain optimal among all 8-edge graphs "
      f"({frontier[8][1]} optima) and attains global "
      f"profit optimum {best_profit[0]:g} over all "
      f"65536 graphs ({best_profit[1]} graphs); "
      f"break-evens chain/full {breakevens[1]:g}, "
      f"chain/dedicated {breakevens[0]:g}; asymmetric "
      f"chain {sales_a[2]:g} capture "
      f"{capture(sales_a[2], sales_a[0], sales_a[3]):g}% "
      f"but best 8-edge {frontier_a[8][0]:g}; perm "
      f"best {best_perm:g} worst {worst_perm:g}; "
      f"primal LP + full graph enumeration + seeded "
      f"simulation vs .m min-cut, two mr.run_source "
      f"runs identical, 371 printed numbers).")
