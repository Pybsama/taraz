#!/usr/bin/env python3
"""Independent witness for elsp.m (economic lot
scheduling: 4 products, one machine; independent-cycle
lower bound, common cycle / rotation, basic-period
power-of-two cycles, naive EOQ cycles ignoring the
finite-production-rate correction, four sensitivities).

Independent routes, deliberately different from the .m
(which uses closed-form square roots for every cycle
and enumerates power-of-two exponents k in 0..4):
(1) SciPy route: every cycle length is found by
    numerical minimisation (minimize_scalar, bounded)
    of the cost-per-week function itself -- each
    independent T(i), the common T over [Tmin, 30], and
    the base period B for every exponent vector with
    entries 0..6 and minimum 0 (wider than the .m cap
    of 4, proving the cap does not bind). No square-
    root formula is used anywhere.
(2) Dense grid over the common cycle T in [Tmin, 10]
    at 0.001 steps: the grid minimum must sit at the
    printed T and no grid point may beat it.
(3) Exact piecewise-linear simulation of an explicit
    rotation schedule at the used common cycle: setups
    and runs sequenced 1-2-3-4, idle time last, initial
    stock set so each product's stock reaches zero
    exactly when its run starts. Machine intervals must
    not overlap, busy fraction must equal the printed
    load, stock must never go negative, and simulated
    peak and average stock per product must equal the
    printed d*T*(1-rho) and half of it -- the inventory
    formula is thus checked by integration, not by
    re-deriving it.
(4) Structural identities: lower bound < naive <
    basic-period < common in cost, while naive load
    exceeds basic-period load (the finite-rate
    correction is cheap in cost, dear in load);
    setup/week equals holding/week at the unconstrained
    common and basic optima; basic-period gap under
    6% of the lower bound; doubling setup costs and
    doubling holding costs give identical policy costs
    with cycle lengths in ratio 2; at demand x1.15 the
    common load exceeds 0.99, the naive load exceeds 1
    (infeasible) and the exponents flip to [0 1 2 2];
    at setup times x2 the common cycle is feasibility-
    bound (load exactly 1, T used = Tmin > T*) and the
    basic period is likewise bound (B used = Bmin).

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import math
import os
import sys

from scipy.optimize import minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "elsp.m"),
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


N = 4
D = [400.0, 320.0, 240.0, 180.0]
P = [2000.0, 1600.0, 1200.0, 1200.0]
A = [70.0, 120.0, 180.0, 260.0]
H = [0.25, 0.18, 0.12, 0.08]
S = [0.06, 0.08, 0.10, 0.12]


def opt(f, lo, hi):
    r = minimize_scalar(f, bounds=(lo, hi),
                        method="bounded",
                        options={"xatol": 1e-13})
    return r.x, r.fun


def solve(d, p, a, h, s):
    """All policies by numerical minimisation only."""
    rho = [d[i] / p[i] for i in range(N)]
    g = [h[i] * d[i] * (1 - rho[i]) for i in range(N)]
    rho_tot = sum(rho)

    t_ind, c_ind = [], []
    for i in range(N):
        t, c = opt(lambda T, i=i: a[i] / T + g[i] * T / 2,
                   1e-6, 200.0)
        t_ind.append(t)
        c_ind.append(c)
    lb = sum(c_ind)
    load_ind = rho_tot + sum(s[i] / t_ind[i]
                              for i in range(N))

    tmin = sum(s) / (1 - rho_tot)
    # unconstrained minimiser located numerically on a
    # wide interval, then the feasible one on [tmin, 30]
    t_star, _ = opt(lambda T: sum(a) / T + sum(g) * T / 2,
                    1e-6, 200.0)
    t_used, common_cost = opt(
        lambda T: sum(a) / T + sum(g) * T / 2, tmin, 30.0)
    common_load = rho_tot + sum(s) / t_used

    ranked = []
    for k in itertools.product(range(7), repeat=N):
        if min(k) > 0:
            continue
        mult = [2.0 ** k[i] for i in range(N)]
        num = sum(a[i] / mult[i] for i in range(N))
        den = sum(g[i] * mult[i] for i in range(N))
        bmin = (sum(s[i] / mult[i] for i in range(N))
                / (1 - rho_tot))
        b_star, _ = opt(lambda B: num / B + den * B / 2,
                        1e-6, 200.0)
        b_used, cost = opt(lambda B: num / B + den * B / 2,
                           bmin, 50.0)
        load = rho_tot + sum(
            s[i] / (mult[i] * b_used) for i in range(N))
        ranked.append((cost, list(k), b_star, bmin,
                       b_used, load))
    ranked.sort(key=lambda r: r[0])
    bp, bp_runner = ranked[0], ranked[1]

    t_naive, c_naive = [], []
    for i in range(N):
        # naive cycle: minimise the WRONG cost (no
        # finite-rate correction), charge the true one
        t, _ = opt(lambda T, i=i: a[i] / T
                   + h[i] * d[i] * T / 2, 1e-6, 200.0)
        t_naive.append(t)
        c_naive.append(a[i] / t + g[i] * t / 2)
    naive_cost = sum(c_naive)
    naive_load = rho_tot + sum(s[i] / t_naive[i]
                                for i in range(N))
    return {
        "rho": rho, "g": g, "rho_tot": rho_tot,
        "t_ind": t_ind, "c_ind": c_ind, "lb": lb,
        "load_ind": load_ind, "t_star": t_star,
        "tmin": tmin, "t_used": t_used,
        "common_cost": common_cost,
        "common_load": common_load,
        "bp_cost": bp[0], "bp_k": bp[1],
        "bp_bstar": bp[2], "bp_bmin": bp[3],
        "bp_b": bp[4], "bp_load": bp[5],
        "bp_runner": bp_runner[0],
        "bp_runner_k": bp_runner[1],
        "t_naive": t_naive, "c_naive": c_naive,
        "naive_cost": naive_cost,
        "naive_load": naive_load,
    }


base = solve(D, P, A, H, S)
scen = [solve(D, P, [2 * x for x in A], H, S),
        solve(D, P, A, [2 * x for x in H], S),
        solve([1.15 * x for x in D], P, A, H, S),
        solve(D, P, A, H, [2 * x for x in S])]

rho, g = base["rho"], base["g"]
t_common = [base["t_used"]] * N
t_bp = [base["bp_b"] * 2.0 ** base["bp_k"][i]
        for i in range(N)]


def detail(t_list):
    out = []
    for i in range(N):
        t = t_list[i]
        out += [t, D[i] * t, rho[i] * t,
                D[i] * t * (1 - rho[i]),
                D[i] * t * (1 - rho[i]) / 2,
                A[i] / t, g[i] * t / 2,
                A[i] / t + g[i] * t / 2]
    return out


# --- dense grid over the common cycle -------------------
grid_best_t, grid_best_c = None, math.inf
t = base["tmin"]
while t <= 10.0:
    c = sum(A) / t + sum(g) * t / 2
    if c < grid_best_c:
        grid_best_t, grid_best_c = t, c
    t += 0.001
check(abs(grid_best_t - base["t_used"]) <= 0.0015,
      f"grid argmin {grid_best_t} vs T {base['t_used']}")
check(grid_best_c >= base["common_cost"] - 1e-9,
      "grid point beats the printed common cost")

# --- rotation schedule simulation -----------------------
T = base["t_used"]
intervals = []          # (start, end, kind, product)
prod_start = []
clock = 0.0
for i in range(N):
    intervals.append((clock, clock + S[i], "setup", i))
    clock += S[i]
    prod_start.append(clock)
    run = rho[i] * T
    intervals.append((clock, clock + run, "run", i))
    clock += run
busy = clock
check(busy <= T + 1e-12,
      f"rotation busy {busy} exceeds cycle {T}")
check(close(busy / T, base["common_load"], 1e-9),
      "simulated busy fraction != printed common load")
for a1, a2 in zip(intervals, intervals[1:]):
    check(a1[1] <= a2[0] + 1e-12, "machine intervals overlap")

sim_peak, sim_avg, sim_min = [], [], []
for i in range(N):
    # stock zero at production start; integrate the
    # piecewise-linear stock over one full cycle
    stock = D[i] * prod_start[i]
    points = sorted({0.0, T, prod_start[i],
                     prod_start[i] + rho[i] * T})
    area = 0.0
    peak = stock
    low = stock
    for x0, x1 in zip(points, points[1:]):
        producing = (prod_start[i] <= x0
                     < prod_start[i] + rho[i] * T)
        rate = (P[i] - D[i]) if producing else -D[i]
        end_stock = stock + rate * (x1 - x0)
        area += (stock + end_stock) / 2 * (x1 - x0)
        peak = max(peak, stock, end_stock)
        low = min(low, stock, end_stock)
        stock = end_stock
    sim_peak.append(peak)
    sim_avg.append(area / T)
    sim_min.append(low)
    check(close(stock, D[i] * prod_start[i], 1e-9),
          f"product {i} stock not periodic")
    check(low >= -1e-9, f"product {i} stock negative")
    check(close(peak, D[i] * T * (1 - rho[i]), 1e-9),
          f"product {i} simulated peak {peak}")
    check(close(area / T, D[i] * T * (1 - rho[i]) / 2,
                1e-9),
          f"product {i} simulated average stock")

# --- structural identities ------------------------------
check(base["lb"] < base["naive_cost"] < base["bp_cost"]
      < base["common_cost"],
      "cost ordering LB<naive<basic<common broken")
check(base["naive_load"] > base["bp_load"],
      "naive load should exceed basic-period load")
check(close(sum(A) / T, sum(g) * T / 2, 1e-6),
      "common setup/week != holding/week at optimum")
bp_setup = sum(A[i] / t_bp[i] for i in range(N))
bp_hold = sum(g[i] * t_bp[i] for i in range(N)) / 2
check(close(bp_setup, bp_hold, 1e-6),
      "basic setup/week != holding/week at optimum")
check(100 * (base["bp_cost"] / base["lb"] - 1) < 6.0,
      "basic-period gap not under 6%")
check(base["bp_k"] == [0, 1, 2, 3],
      f"base exponents {base['bp_k']}")
check(base["bp_runner_k"] == [0, 1, 2, 2],
      f"runner-up exponents {base['bp_runner_k']}")
# setup-cost doubling vs holding-cost doubling
check(close(scen[0]["common_cost"], scen[1]["common_cost"],
            1e-9), "A x2 vs h x2 common costs differ")
check(close(scen[0]["bp_cost"], scen[1]["bp_cost"], 1e-9),
      "A x2 vs h x2 basic costs differ")
check(close(scen[0]["t_used"], 2 * scen[1]["t_used"], 1e-6),
      "A x2 cycle not twice h x2 cycle")
# demand surge
check(scen[2]["common_load"] > 0.99,
      "demand x1.15 common load not above 0.99")
check(scen[2]["naive_load"] > 1.0,
      "demand x1.15 naive load should exceed 1")
check(scen[2]["bp_k"] == [0, 1, 2, 2],
      f"demand x1.15 exponents {scen[2]['bp_k']}")
# setup times doubled: feasibility binds both policies
check(scen[3]["tmin"] > scen[3]["t_star"],
      "s x2 common cycle should be feasibility-bound")
check(close(scen[3]["common_load"], 1.0, 1e-6),
      "s x2 common load not exactly 1")
check(close(scen[3]["bp_load"], 1.0, 1e-6),
      "s x2 basic load not exactly 1")
check(scen[3]["bp_b"] > scen[3]["bp_bstar"],
      "s x2 basic B should be bound by Bmin")
check(scen[3]["bp_k"] == [0, 1, 2, 2],
      f"s x2 exponents {scen[3]['bp_k']}")
check(all(sc["bp_cost"] >= sc["lb"] - 1e-9
          and sc["common_cost"] >= sc["bp_cost"] - 1e-9
          for sc in scen),
      "scenario ordering LB<=basic<=common broken")

# --- expected printed stream ----------------------------
expected = ([N] + D + P + A + H + S + rho
            + [base["rho_tot"]])
expected += detail(base["t_ind"])
expected += [base["lb"], base["load_ind"],
             sum(A), sum(g), base["t_star"],
             base["tmin"], base["t_used"],
             1.0 if base["tmin"] > base["t_star"] else 0.0,
             sum(A) / T, sum(g) * T / 2,
             base["common_cost"], base["common_load"],
             1 - base["common_load"],
             base["common_cost"] - base["lb"],
             100 * (base["common_cost"] / base["lb"] - 1)]
expected += detail(t_common)
expected += [float(k) for k in base["bp_k"]]
expected += [base["bp_bstar"], base["bp_bmin"],
             base["bp_b"]] + t_bp
expected += [bp_setup, bp_hold, base["bp_cost"],
             base["bp_load"],
             base["bp_cost"] - base["lb"],
             100 * (base["bp_cost"] / base["lb"] - 1),
             base["bp_runner"]]
expected += [float(k) for k in base["bp_runner_k"]]
expected += [5 ** 4 - 4 ** 4]   # k in 0..4, minimum 0
expected += detail(t_bp)
expected += base["t_naive"] + base["c_naive"]
expected += [base["naive_cost"],
             base["naive_cost"] - base["lb"],
             100 * (base["naive_cost"] / base["lb"] - 1),
             base["naive_load"]]
for sc in scen:
    expected += [sc["rho_tot"], sc["lb"], sc["load_ind"],
                 sc["t_star"], sc["tmin"], sc["t_used"],
                 sc["common_cost"], sc["common_load"],
                 sc["bp_bstar"], sc["bp_bmin"], sc["bp_b"],
                 sc["bp_cost"], sc["bp_load"]]
    expected += [float(k) for k in sc["bp_k"]]
    expected += [sc["bp_runner"], sc["naive_cost"],
                 sc["naive_load"]]
expected += [0.0, 0.0,
             base["bp_cost"] - base["lb"],
             base["common_cost"] - base["bp_cost"],
             1 - base["bp_load"],
             1 - base["common_load"]]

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

print(f"ELSP: rho_tot {base['rho_tot']:.2f}; LB "
      f"{base['lb']:.2f}/wk (load {base['load_ind']:.4f}); "
      f"naive {base['naive_cost']:.2f} "
      f"(+{100*(base['naive_cost']/base['lb']-1):.2f}%, "
      f"load {base['naive_load']:.4f}); basic-period k="
      f"{base['bp_k']} B={base['bp_b']:.4f} cost "
      f"{base['bp_cost']:.2f} "
      f"(+{100*(base['bp_cost']/base['lb']-1):.2f}%, load "
      f"{base['bp_load']:.4f}, runner-up "
      f"{base['bp_runner']:.2f} k={base['bp_runner_k']}); "
      f"common T={T:.4f} (Tmin {base['tmin']:.2f}) cost "
      f"{base['common_cost']:.2f} "
      f"(+{100*(base['common_cost']/base['lb']-1):.2f}%, "
      f"load {base['common_load']:.4f}); rotation sim "
      f"busy {busy:.4f}/{T:.4f} wk, peaks "
      f"{[round(x, 1) for x in sim_peak]}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
