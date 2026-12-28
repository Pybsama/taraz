#!/usr/bin/env python3
"""Independent witness for eoqspace.m (multi-item EOQ
under a warehouse-space constraint: five items, one
store of capacity W; unconstrained EOQ lower bound,
Lagrange-multiplier optimum, naive proportional
scale-down, case-pack rounding with greedy repair,
five sensitivities).

Independent routes, deliberately different from the .m
(which bisects on the multiplier lambda and evaluates
closed-form square roots):
(1) SciPy SLSQP route: the constrained problem is
    handed to scipy.optimize.minimize as a five-variable
    nonlinear program -- minimise sum D*S/Q + h*Q/2
    subject to w.Q <= W, Q > 0 -- for the base case and
    every sensitivity scenario. No Lagrange formula is
    used; the SLSQP optimum must match the printed Q
    and cost, and its constraint must be active exactly
    when the printed binding flag says so.
(2) Multiplier by brentq on the space equation (a
    different root finder from the .m bisection), plus
    KKT residuals at the printed solution: stationarity
    -D*S/Q^2 + h/2 + lambda*w = 0 per item, primal
    feasibility, complementary slackness.
(3) Shadow price by finite differences: re-solve the
    SLSQP program at W +/- 0.01 and check the centred
    difference of optimal cost against -lambda.
(4) Exact pack optimum by dynamic programming over
    pack counts (space discretised to 0.05 m^3 units,
    in which every pack volume w*pack is integral):
    the greedy pack policy printed by the .m must sit
    within 0.05% of this exact optimum, and no pack
    vector may beat the continuous optimum.
(5) Structural identities: cost ordering unconstrained
    < constrained < pack-greedy < proportional <
    round-down, while round-nearest and round-up are
    cheaper than the constrained optimum yet infeasible;
    items 1, 3, 5 share w/h = 0.0025 and so share one
    cut ratio Q/Q0, item 4 (largest w/h) is cut deepest
    and item 2 next; at W = 40 and at doubled holding
    cost the constraint stops binding (lambda = 0,
    penalty 0); doubling order costs raises lambda and
    the penalty; a tighter store raises both too.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import math
import os
import sys

import numpy as np
from scipy.optimize import brentq, minimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "eoqspace.m"),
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


N = 5
D = np.array([12000.0, 8000.0, 20000.0, 5000.0, 30000.0])
S = np.array([80.0, 120.0, 60.0, 150.0, 40.0])
H = np.array([2.0, 3.5, 1.2, 5.0, 0.8])
W_VEC = np.array([0.005, 0.012, 0.003, 0.025, 0.002])
PACK = np.array([50.0, 25.0, 100.0, 10.0, 200.0])
W_CAP = 25.0


def cost(d, s, h, q):
    return float(np.sum(d * s / q + h * q / 2))


def solve_slsqp(d, s, h, w, cap):
    """Constrained EOQ as a raw nonlinear program."""
    q0 = np.sqrt(2 * d * s / h)
    start = q0 * min(1.0, 0.9 * cap / float(w @ q0))
    r = minimize(
        lambda q: np.sum(d * s / q + h * q / 2),
        start,
        jac=lambda q: -d * s / q ** 2 + h / 2,
        bounds=[(1.0, None)] * N,
        constraints=[{
            "type": "ineq",
            "fun": lambda q: cap - w @ q,
            "jac": lambda q: -w,
        }],
        method="SLSQP",
        options={"ftol": 1e-12, "maxiter": 500},
    )
    assert r.success, r.message
    return r.x, float(r.fun)


def solve_lambda(d, s, h, w, cap):
    """Multiplier by brentq; returns (lam, Q, binding,
    bisection iterations the .m would report)."""
    q0 = np.sqrt(2 * d * s / h)
    if float(w @ q0) <= cap:
        return 0.0, q0, 0, 0
    lam = brentq(
        lambda l: float(w @ np.sqrt(2 * d * s
                                    / (h + 2 * l * w)))
        - cap,
        0.0, 1e7, xtol=1e-14, rtol=1e-14)
    q = np.sqrt(2 * d * s / (h + 2 * lam * w))
    # .m iteration count: doublings of hi from 1 until
    # space(hi) <= cap, plus 100 bisection steps
    hi, doublings = 1.0, 0
    while float(w @ np.sqrt(2 * d * s
                            / (h + 2 * hi * w))) > cap:
        hi *= 2.0
        doublings += 1
    return lam, q, 1, doublings + 100


lam, Q, binding, iters = solve_lambda(D, S, H, W_VEC,
                                      W_CAP)
Q0 = np.sqrt(2 * D * S / H)
space0, cost0 = float(W_VEC @ Q0), cost(D, S, H, Q0)
space_c, cost_c = float(W_VEC @ Q), cost(D, S, H, Q)
scale = W_CAP / space0
Q_prop = scale * Q0
cost_prop = cost(D, S, H, Q_prop)
Q_down = np.floor(Q / PACK) * PACK
Q_near = np.round(Q / PACK) * PACK
Q_up = np.ceil(Q / PACK) * PACK

# greedy pack repair, replicated to know the added count
Q_greedy = Q_down.copy()
added = 0
while True:
    best_i, best_c = -1, cost(D, S, H, Q_greedy)
    for i in range(N):
        cand = Q_greedy.copy()
        cand[i] += PACK[i]
        if float(W_VEC @ cand) <= W_CAP:
            c = cost(D, S, H, cand)
            if c < best_c:
                best_i, best_c = i, c
    if best_i < 0:
        break
    Q_greedy[best_i] += PACK[best_i]
    added += 1
cost_greedy = cost(D, S, H, Q_greedy)

scenarios = [(D, S, H, 20.0), (D, S, H, 40.0),
             (D, 2 * S, H, W_CAP), (D, S, 2 * H, W_CAP),
             (1.2 * D, S, H, W_CAP)]
scen = []
for d, s, h, cap in scenarios:
    l_i, q_i, b_i, _ = solve_lambda(d, s, h, W_VEC, cap)
    q0_i = np.sqrt(2 * d * s / h)
    scen.append({
        "cap": cap, "lam": l_i, "q": q_i, "binding": b_i,
        "space": float(W_VEC @ q_i),
        "cost": cost(d, s, h, q_i),
        "cost0": cost(d, s, h, q0_i),
    })

# --- route 1: SLSQP nonlinear program -------------------
q_slsqp, c_slsqp = solve_slsqp(D, S, H, W_VEC, W_CAP)
for i in range(N):
    check(close(q_slsqp[i], Q[i], 1e-6),
          f"SLSQP Q[{i}] {q_slsqp[i]} vs {Q[i]}")
check(close(c_slsqp, cost_c, 1e-9),
      f"SLSQP cost {c_slsqp} vs {cost_c}")
check(abs(float(W_VEC @ q_slsqp) - W_CAP) < 1e-6,
      "SLSQP constraint not active at base case")
for idx, (d, s, h, cap) in enumerate(scenarios):
    q_i, c_i = solve_slsqp(d, s, h, W_VEC, cap)
    check(close(c_i, scen[idx]["cost"], 1e-9),
          f"scenario {idx} SLSQP cost {c_i} vs "
          f"{scen[idx]['cost']}")
    for i in range(N):
        check(close(q_i[i], scen[idx]["q"][i], 1e-6),
              f"scenario {idx} SLSQP Q[{i}]")
    active = abs(float(W_VEC @ q_i) - cap) < 1e-6
    check(active == bool(scen[idx]["binding"]),
          f"scenario {idx} SLSQP active={active} but "
          f"binding={scen[idx]['binding']}")

# --- route 2: KKT residuals -----------------------------
for i in range(N):
    resid = (-D[i] * S[i] / Q[i] ** 2 + H[i] / 2
             + lam * W_VEC[i])
    check(abs(resid) < 1e-9,
          f"KKT stationarity item {i}: {resid}")
check(space_c <= W_CAP + 1e-9, "primal infeasible")
check(abs(lam * (space_c - W_CAP)) < 1e-7,
      "complementary slackness broken")
check(lam > 0 and binding == 1, "base case should bind")

# --- route 3: shadow price by finite differences --------
_, c_plus = solve_slsqp(D, S, H, W_VEC, W_CAP + 0.01)
_, c_minus = solve_slsqp(D, S, H, W_VEC, W_CAP - 0.01)
fd = (c_plus - c_minus) / 0.02
check(close(fd, -lam, 1e-3),
      f"finite-difference dCost/dW {fd} vs -lambda {-lam}")

# --- route 4: exact pack optimum by DP ------------------
unit = 0.05
cap_units = int(round(W_CAP / unit))
pack_units = np.round(W_VEC * PACK / unit).astype(int)
check(np.allclose(pack_units * unit, W_VEC * PACK),
      "pack volumes not integral in 0.05 units")
INF = float("inf")
dp = np.full(cap_units + 1, INF)
dp[0] = 0.0
parents = []
for i in range(N):
    ndp = np.full(cap_units + 1, INF)
    par = np.full(cap_units + 1, -1)
    k = 1
    while k * pack_units[i] <= cap_units:
        q = k * PACK[i]
        c = D[i] * S[i] / q + H[i] * q / 2
        sh = k * pack_units[i]
        cand = dp[:cap_units + 1 - sh] + c
        better = cand < ndp[sh:]
        ndp[sh:] = np.where(better, cand, ndp[sh:])
        par[sh:] = np.where(better, k, par[sh:])
        k += 1
    dp, parents = ndp, parents + [par]
s_best = int(np.argmin(dp))
dp_cost = float(dp[s_best])
ks = []
s_rem = s_best
for i in reversed(range(N)):
    k = int(parents[i][s_rem])
    ks.append(k)
    s_rem -= k * pack_units[i]
Q_dp = np.array(ks[::-1], dtype=float) * PACK
check(float(W_VEC @ Q_dp) <= W_CAP + 1e-9,
      "DP pack vector infeasible")
check(close(cost(D, S, H, Q_dp), dp_cost, 1e-9),
      "DP cost does not match its own vector")
check(dp_cost >= cost_c - 1e-9,
      "pack optimum beats continuous optimum")
check(cost_greedy >= dp_cost - 1e-9,
      "greedy beats exact pack optimum")
check(100 * (cost_greedy / dp_cost - 1) < 0.05,
      "greedy pack gap over exact optimum not < 0.05%")
check(float(W_VEC @ Q_greedy) <= W_CAP + 1e-9,
      "greedy pack policy infeasible")

# --- route 5: structural identities ---------------------
check(cost0 < cost_c < cost_greedy < cost_prop
      < cost(D, S, H, Q_down),
      "cost ordering unc<con<greedy<prop<down broken")
check(cost(D, S, H, Q_near) < cost_c
      and float(W_VEC @ Q_near) > W_CAP,
      "round-nearest should be cheaper yet infeasible")
check(cost(D, S, H, Q_up) < cost_c
      and float(W_VEC @ Q_up) > W_CAP,
      "round-up should be cheaper yet infeasible")
check(float(W_VEC @ Q_down) <= W_CAP,
      "round-down should be feasible")
ratio = Q / Q0
check(close(ratio[0], ratio[2], 1e-12)
      and close(ratio[0], ratio[4], 1e-12),
      "items 1,3,5 (equal w/h) should share cut ratio")
check(ratio[3] < ratio[1] < ratio[0],
      "cut depth order item4 < item2 < items 1,3,5 broken")
check(all(close(W_VEC[i] / H[i], 0.0025, 1e-12)
          for i in (0, 2, 4)),
      "w/h of items 1,3,5 not 0.0025")
# unconstrained ordering equals holding per item
for i in range(N):
    check(close(D[i] * S[i] / Q0[i], H[i] * Q0[i] / 2,
                1e-12),
          f"unconstrained item {i} ordering != holding")
check(scen[1]["lam"] == 0 and scen[1]["binding"] == 0,
      "W=40 should not bind")
check(scen[3]["lam"] == 0 and scen[3]["binding"] == 0,
      "doubled holding cost should not bind")
check(scen[0]["lam"] > lam and scen[2]["lam"] > lam,
      "tighter store / doubled S should raise lambda")
pen = [100 * (sc["cost"] / sc["cost0"] - 1) for sc in scen]
check(pen[0] > 100 * (cost_c / cost0 - 1) > pen[4] - 4,
      "penalty ordering across scenarios broken")
check(added == 2, f"greedy added {added} packs, want 2")

# --- expected printed stream ----------------------------
def detail(q):
    out = []
    for i in range(N):
        out += [q[i], D[i] / q[i], 365 * q[i] / D[i],
                q[i] / 2, W_VEC[i] * q[i],
                D[i] * S[i] / q[i], H[i] * q[i] / 2,
                D[i] * S[i] / q[i] + H[i] * q[i] / 2]
    out += [float(W_VEC @ q),
            float(np.sum(D * S / q)),
            float(np.sum(H * q / 2)),
            cost(D, S, H, q)]
    return out


def round_block(q):
    return (list(q) + [float(W_VEC @ q), cost(D, S, H, q),
                       1.0 if float(W_VEC @ q) <= W_CAP
                       else 0.0])


expected = [float(N), W_CAP]
expected += list(D) + list(S) + list(H) + list(W_VEC)
expected += list(PACK)
expected += detail(Q0)
expected += [lam, float(binding), float(iters),
             cost_c - cost0, 100 * (cost_c / cost0 - 1),
             space0 - space_c]
expected += detail(Q)
expected += list(ratio)
expected += list(H + 2 * lam * W_VEC)
expected += detail(Q_prop)
expected += [scale]
expected += detail(Q_greedy)
expected += round_block(Q_down)
expected += round_block(Q_near)
expected += round_block(Q_up)
expected += [float(added)]
for sc in scen:
    expected += [sc["cap"], sc["lam"], float(sc["binding"]),
                 sc["space"], sc["cost"], sc["cost0"],
                 100 * (sc["cost"] / sc["cost0"] - 1)]
    expected += list(sc["q"])
expected += [space_c - W_CAP,
             cost_c - float(np.sum(D * S / Q))
             - float(np.sum(H * Q / 2)),
             lam * (space_c - W_CAP),
             cost_greedy - cost_c,
             100 * (cost_greedy / cost_c - 1),
             cost_prop - cost_c,
             100 * (cost_prop / cost_c - 1)]

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(close(got, want),
          f"printed[{idx}] {got} != {want}")

print(f"EOQSPACE: unc space {space0:.2f} m3 cost "
      f"{cost0:.2f} (infeasible at W={W_CAP:.0f}); "
      f"lambda {lam:.2f}/m3/yr, Q "
      f"{[round(float(x), 1) for x in Q]}, cost "
      f"{cost_c:.2f} (+{100*(cost_c/cost0-1):.2f}%); "
      f"proportional {cost_prop:.2f} "
      f"(+{100*(cost_prop/cost_c-1):.2f}% over opt); "
      f"pack greedy {cost_greedy:.2f} at "
      f"{float(W_VEC @ Q_greedy):.1f} m3 vs exact pack DP "
      f"{dp_cost:.2f} Q {[int(x) for x in Q_dp]}; "
      f"shadow-price FD {fd:.2f} vs -lambda {-lam:.2f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
