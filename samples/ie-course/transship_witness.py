#!/usr/bin/env python3
"""Independent witness for transship.m (transshipment
as a minimum-cost flow: two plants with production
costs/capacities, three interlinked hubs, four
customers, capacitated arcs, direct fallback arcs;
solved in the .m from scratch by successive shortest
augmenting paths with Bellman-Ford on the residual
network; plus an uncapacitated lower bound, a +20%
demand surge, each hub closed in turn, and +10
capacity sensitivity on every non-demand arc).

Independent routes, deliberately different from the .m:
(1) Every scenario is re-solved as a linear program
    with scipy.optimize.linprog (HiGHS): arc flows are
    variables, node balances are equality constraints.
    The .m's printed base flow is NOT required to equal
    HiGHS's flow (the optimum is not unique here -- the
    two solvers return different optimal flows); it is
    required to be feasible (capacities, conservation,
    exact receipts) and to cost exactly the HiGHS
    optimum, which proves it optimal.
(2) Optimality certificate on the printed flow itself:
    its residual network is checked for a negative-cost
    directed cycle by Bellman-Ford from a super-source;
    absence of one is the textbook optimality condition
    for a feasible flow.
(3) The uncapacitated lower bound is recomputed with
    Dijkstra (scipy.sparse.csgraph.shortest_path); the
    .m uses Bellman-Ford.
(4) Capacity shadow prices from the HiGHS duals (upper
    -bound marginals) must match the .m's finite-
    difference +10 expansion savings per unit on every
    non-demand arc -- two different sensitivity routes.
(5) The augmentation staircase is checked as a
    staircase: amounts sum to total demand, the
    amount-weighted unit costs sum to the base cost,
    and unit costs are nondecreasing (the SSAP
    invariant), starting at the cheapest customer's
    lower-bound unit cost.

Parameters are parsed out of transship.m and cross-
checked against constants below. The .m is run twice
through mr.run_source; the two printed streams must be
identical and every printed number is checked.
Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "transship.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

NN = 11
U = np.array([1, 1, 2, 2, 2, 3, 3, 3, 4, 5, 6,
              4, 4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6,
              2, 2, 3, 3, 7, 8, 9, 10])
V = np.array([2, 3, 4, 5, 6, 4, 5, 6, 5, 6, 5,
              7, 8, 9, 10, 7, 8, 9, 10, 7, 8, 9, 10,
              7, 8, 9, 10, 11, 11, 11, 11])
CAP = np.array([420, 380, 260, 200, 180, 200, 240, 230,
                90, 90, 60,
                120, 160, 140, 120, 170, 140, 170, 150,
                140, 160, 140, 110,
                120, 120, 120, 120, 150, 180, 170, 140],
               float)
COST = np.array([18, 22, 3, 5, 8, 7, 4, 3, 2, 2, 3,
                 4, 7, 11, 14, 6, 4, 6, 9, 10, 7, 4, 5,
                 16, 18, 17, 15, 0, 0, 0, 0], float)
DEMAND = np.array([150, 180, 170, 140], float)
NA = len(U)
D = DEMAND.sum()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked ----
def parse_block(name):
    body = re.search(rf"^{name} = \[(.*?)\];", SRC,
                     re.M | re.S).group(1)
    return [float(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]


for name, const in [("U", U), ("V", V), ("CAP", CAP),
                    ("COST", COST), ("demand", DEMAND)]:
    check(np.allclose(parse_block(name), const),
          f"{name} in .m")
check(NA == 31, "arc count != 31")
check(close(D, 640), "total demand != 640")
check(np.allclose(CAP[27:], DEMAND),
      "demand-arc capacities != demand")
check(CAP[0] + CAP[1] > D, "plant capacity <= demand")


# --- HiGHS LP route ------------------------------------
def solve_lp(cap, target):
    """Min-cost flow as an LP; returns (cost, flow,
    upper-bound marginals)."""
    a_eq = np.zeros((NN, NA))
    for k in range(NA):
        a_eq[U[k] - 1, k] -= 1
        a_eq[V[k] - 1, k] += 1
    b_eq = np.zeros(NN)
    b_eq[0] = -target
    b_eq[NN - 1] = target
    r = linprog(COST, A_eq=a_eq, b_eq=b_eq,
                bounds=[(0, c) for c in cap],
                method="highs")
    check(r.success, f"HiGHS failed: {r.message}")
    return float(r.fun), r.x, np.asarray(r.upper.marginals)


base_cost, lp_flow, upper_marg = solve_lp(CAP, D)

cap_surge = CAP.copy()
cap_surge[27:] *= 1.2
surge_cost, surge_flow, _ = solve_lp(cap_surge, D * 1.2)

close_cost = []
close_flow = []
for h in range(3):
    cap_c = CAP.copy()
    cap_c[(U == 4 + h) | (V == 4 + h)] = 0
    c, f, _ = solve_lp(cap_c, D)
    close_cost.append(c)
    close_flow.append(f)
close_cost = np.array(close_cost)

savings = np.zeros(27)
for k in range(27):
    cap_e = CAP.copy()
    cap_e[k] += 10
    c, _, _ = solve_lp(cap_e, D)
    savings[k] = base_cost - c
best_arc = int(np.argmax(savings)) + 1
best_saving = float(savings.max())
cap_e50 = CAP.copy()
cap_e50[best_arc - 1] += 50
cost_e50, _, _ = solve_lp(cap_e50, D)
saving50 = base_cost - cost_e50

# shadow prices vs finite-difference savings
for k in range(27):
    check(close(savings[k] / 10, -upper_marg[k], 1e-9),
          f"arc {k+1} saving/unit {savings[k]/10} != "
          f"shadow price {-upper_marg[k]}")
check(best_saving > 0, "no arc expansion saves anything")
check(saving50 / 50 < best_saving / 10,
      "no diminishing return on best arc +50")

# --- uncapacitated lower bound by Dijkstra -------------
graph = csr_matrix((COST, (U - 1, V - 1)),
                   shape=(NN, NN))
dist = shortest_path(graph, method="D", indices=0)
lb_unit = dist[6:10]
lb_total = float(lb_unit @ DEMAND)
check(lb_total < base_cost, "lower bound not below optimum")

# --- run the .m twice through mr.run_source ------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
pos = 0


def take(label, expected, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, expected, tol),
          f"{label}: printed {got}, expected {expected}")
    return got


def take_row(label, vec, tol=1e-7):
    return [take(f"{label}[{i+1}]", float(vec[i]), tol)
            for i in range(len(vec))]


take("nn", NN)
take("na", NA)
take("total_demand", D)
take_row("U", U)
take_row("V", V)
take_row("CAP", CAP)
take_row("COST", COST)
take_row("demand", DEMAND)
take("base_cost", base_cost)
take("base_avg", base_cost / D)

# augmentation staircase: properties, not exact values
naug = int(v[pos]); pos += 1
check(1 <= naug <= 40, f"naug {naug} implausible")
aug_amt = np.array(v[pos:pos + naug]); pos += naug
aug_unit = np.array(v[pos:pos + naug]); pos += naug
checks += 4
if not close(aug_amt.sum(), D, 1e-9):
    failures.append("augmentation amounts do not sum to D")
if not close(float(aug_amt @ aug_unit), base_cost, 1e-9):
    failures.append("staircase weighted sum != base cost")
if not bool((np.diff(aug_unit) >= -1e-9).all()):
    failures.append("augmentation unit costs decrease")
if not close(aug_unit[0], lb_unit.min(), 1e-9):
    failures.append("first augmentation not at cheapest "
                    "lower-bound unit cost")

flow = np.array(v[pos:pos + NA]); pos += NA
# The printed flow is checked by feasibility + cost
# below, not against HiGHS's flow (non-unique optimum).
for k in range(NA):
    check(-1e-9 <= flow[k] <= CAP[k] + 1e-9,
          f"arc {k+1} flow {flow[k]} outside [0, cap]")
balance = np.zeros(NN)
for k in range(NA):
    balance[U[k] - 1] -= flow[k]
    balance[V[k] - 1] += flow[k]
expected_bal = np.zeros(NN)
expected_bal[0] = -D
expected_bal[NN - 1] = D
for i in range(NN):
    check(close(balance[i], expected_bal[i], 1e-9),
          f"node {i+1} balance {balance[i]}")
check(close(float(flow @ COST), base_cost, 1e-9),
      "printed flow cost != HiGHS optimum")
check(bool(np.allclose(flow, np.round(flow))),
      "printed flow not integral")

# residual negative-cycle optimality certificate
res = []  # (u, v, cost) 0-indexed
for k in range(NA):
    if flow[k] < CAP[k] - 1e-9:
        res.append((U[k] - 1, V[k] - 1, COST[k]))
    if flow[k] > 1e-9:
        res.append((V[k] - 1, U[k] - 1, -COST[k]))
dist_bf = np.zeros(NN)  # super-source at distance 0
neg_cycle = False
for it in range(NN):
    updated = False
    for (a, b, c) in res:
        if dist_bf[a] + c < dist_bf[b] - 1e-12:
            dist_bf[b] = dist_bf[a] + c
            updated = True
            if it == NN - 1:
                neg_cycle = True
    if not updated:
        break
check(not neg_cycle,
      "negative residual cycle: printed flow not optimal")

sat_ids = [k + 1 for k in range(NA)
           if flow[k] >= CAP[k] - 1e-9]
take("nsat", len(sat_ids))
take_row("sat_ids", sat_ids)
take_row("production", flow[:2])
hub_inflow = [flow[V == 4 + h].sum() for h in range(3)]
take_row("hub_inflow", hub_inflow)
take_row("receipts", flow[27:])
check(bool(np.allclose(flow[27:], DEMAND)),
      "receipts != demand")
take("direct_total", flow[23:27].sum())
take("hubhub_total", flow[8:11].sum())
prod_cost = float(COST[:2] @ flow[:2])
take("prod_cost", prod_cost)
take("trans_cost", base_cost - prod_cost)

take("lb_total", lb_total)
take_row("lb_unit", lb_unit)
take("lb_gap", base_cost - lb_total)
take("lb_gap_pct", 100 * (base_cost - lb_total) / base_cost)

take("surge_cost", surge_cost)
take("surge_delta", surge_cost - base_cost)
take("surge_pct", 100 * (surge_cost - base_cost) / base_cost)
take("surge_avg", surge_cost / (D * 1.2))

for h in range(3):
    take(f"close{h+1}_cost", close_cost[h])
    take(f"close{h+1}_delta", close_cost[h] - base_cost)
    take(f"close{h+1}_pct",
         100 * (close_cost[h] - base_cost) / base_cost)

take_row("savings", savings)
take("best_arc", best_arc)
take("best_saving", best_saving)
take("best_saving_per_unit", best_saving / 10)
take("saving50", saving50)
take("saving50_per_unit", saving50 / 50)
check(pos == len(v),
      f"consumed {pos} of {len(v)} printed values")

# witness-only context for the note
check(close(surge_flow[:2].sum(), D * 1.2, 1e-9),
      "surge production != surge demand")
direct_close = [float(f[23:27].sum()) for f in close_flow]
direct_surge = float(surge_flow[23:27].sum())

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from transship.m; base, surge, "
      f"three hub closures and 27 capacity expansions "
      f"re-solved as LPs by HiGHS; printed flow feasible "
      f"and costing exactly the LP optimum; no negative "
      f"residual cycle; Dijkstra lower bound; HiGHS "
      f"capacity shadow prices matching the +10 savings; "
      f"augmentation staircase properties; two "
      f"mr.run_source runs identical).")
print(f"Base: cost {base_cost:.0f} for {D:.0f} units, avg "
      f"{base_cost/D:.4f}/unit, {naug} augmentations, "
      f"production P1 {flow[0]:.0f} P2 {flow[1]:.0f}, hub "
      f"inflow {hub_inflow}, direct {flow[23:27].sum():.0f}, "
      f"hub-hub {flow[8:11].sum():.0f}, saturated arcs "
      f"{sat_ids}.")
print(f"Staircase amounts {aug_amt.tolist()} at unit costs "
      f"{aug_unit.tolist()}.")
print(f"Lower bound {lb_total:.0f} (unit {lb_unit.tolist()}), "
      f"gap {base_cost-lb_total:.0f} "
      f"({100*(base_cost-lb_total)/base_cost:.3f}%).")
print(f"Surge +20%: cost {surge_cost:.0f} "
      f"(+{surge_cost-base_cost:.0f}, avg "
      f"{surge_cost/(D*1.2):.4f}), direct flow "
      f"{direct_surge:.0f}, production "
      f"{surge_flow[:2].tolist()}.")
print(f"Hub closures: costs {close_cost.tolist()}, deltas "
      f"{(close_cost-base_cost).tolist()}, direct flow "
      f"{direct_close}.")
print(f"Expansion +10 savings (nonzero): "
      f"{[(int(k+1), float(savings[k])) for k in range(27) if savings[k] > 0]}; "
      f"best arc {best_arc} saving {best_saving:.0f} "
      f"({best_saving/10:.2f}/unit), +50 saving "
      f"{saving50:.0f} ({saving50/50:.2f}/unit).")
print(f"LP optimal flow differs from printed flow on "
      f"{int((np.abs(lp_flow-flow)>1e-9).sum())} arcs "
      f"(non-unique optimum), same cost.")
