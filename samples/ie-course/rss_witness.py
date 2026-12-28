#!/usr/bin/env python3
"""Independent witness for rss.m (periodic-review (R,s,S)
inventory, normal weekly demand, lead time L = 3 weeks:
order-up-to design at cycle service alpha, review and
service sweeps, cost-optimal safety factor, fill-rate
target, (R,s,S) skip-order approximation, sensitivities).
lotsize.m already covers Silver-Meal / least unit cost /
part-period balancing against Wagner-Whitin, so this is
the fallback workflow; ssinv.m is Poisson, zero lead.

Independent routes, deliberately different from the .m:
(1) Every printed number recomputed with SciPy
    (scipy.stats.norm ppf/cdf/pdf) from the model
    definitions, not by transcribing .m formulas line by
    line: protection interval P = R + L, S = mu*P +
    z*sigma*sqrt(P), ESC from the normal loss function,
    fill = 1 - ESC/(mu*R), average ending inventory
    ss + mu*(R-1)/2, annual cost split.
(2) Cost-optimal z re-found on a ten-times finer grid
    (step 0.0001) and by scipy.optimize.minimize_scalar;
    the .m grid optimum (step 0.001) must sit within one
    grid step of both, at no lower cost.
(3) Fill-rate target z re-solved with brentq on the loss
    equation (the .m bisects); achieved fill must equal
    the 0.995 target.
(4) Monte Carlo simulation of the actual system (weekly
    normal demand truncated at zero, backorders, pipeline
    of L weeks, review every R weeks) for the base (R,S)
    design and the (R,s,S) variants delta = 50, 100, 125:
    simulated fill rate, average ending inventory, orders
    per year and annual cost must match the analytic /
    approximate values within simulation tolerance for
    delta <= 100, and at delta = 125 the approximation
    must be shown optimistic (simulated cost above the
    approximated cost), which is the stated validity
    boundary of the skip-order approximation.
(5) Structural identities: review-sweep cost is minimised
    at R = 4, service-sweep cost is U-shaped with minimum
    at alpha = 0.98, cost-optimal alpha falls as R grows,
    fill-target z exceeds the alpha = 0.95 z while its
    cost is lower, sensitivities move S and cost in the
    signed directions the model requires.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import math
import os
import sys

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "rss.m"), encoding="utf-8").read()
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


MU, SIG, L, R_BASE = 100.0, 25.0, 3.0, 2.0
K, H, P_PEN, ALPHA = 250.0, 0.30, 25.0, 0.95


def loss(z):
    return float(norm.pdf(z) - z * (1.0 - norm.cdf(z)))


def design(R, alpha, mu=MU, sigma=SIG, lead=L, k=K, h=H,
           pen=P_PEN):
    """Full base-design row, in the .m print order."""
    prot = R + lead
    sig_p = sigma * math.sqrt(prot)
    z = float(norm.ppf(alpha))
    s_level = mu * prot + z * sig_p
    ss = z * sig_p
    esc = sig_p * loss(z)
    fill = 1.0 - esc / (mu * R)
    avg_inv = ss + mu * (R - 1) / 2
    orders = 52.0 / R
    ord_c, hold_c = k * orders, h * 52 * avg_inv
    short_c = pen * esc * orders
    return [prot, mu * prot, sig_p, z, s_level, ss, esc,
            fill, avg_inv, orders, mu * R, ord_c, hold_c,
            short_c, ord_c + hold_c + short_c]


def cost_at_z(R, z):
    sig_p = SIG * math.sqrt(R + L)
    esc = sig_p * loss(z)
    avg_inv = z * sig_p + MU * (R - 1) / 2
    return (K * 52 / R + H * 52 * avg_inv
            + P_PEN * esc * 52 / R)


base = design(R_BASE, ALPHA)
expected = [MU, SIG, L, R_BASE, K, H, P_PEN, ALPHA] + base

RS = [1.0, 2.0, 3.0, 4.0, 6.0]
sweep_costs = []
for R in RS:
    d = design(R, ALPHA)
    sweep_costs.append(d[14])
    expected += [R, d[0], d[4], d[5], d[6], d[7], d[8],
                 d[14]]

service_costs = []
for alpha in [0.90, 0.95, 0.98, 0.99]:
    d = design(R_BASE, alpha)
    service_costs.append(d[14])
    expected += [alpha, d[3], d[4], d[6], d[7], d[14]]

opt_rows = []
for R in RS:
    grid = [(cost_at_z(R, zi / 1000), zi / 1000)
            for zi in range(-500, 4001)]
    c_opt, z_opt = min(grid)
    prot = R + L
    s_opt = MU * prot + z_opt * SIG * math.sqrt(prot)
    opt_rows.append((R, z_opt, c_opt))
    expected += [R, z_opt, float(norm.cdf(z_opt)), s_opt,
                 c_opt]
    # route 2: finer grid + continuous minimiser
    fine = min((cost_at_z(R, zi / 10000), zi / 10000)
               for zi in range(-5000, 40001, 5))
    check(abs(fine[1] - z_opt) <= 0.0015,
          f"R={R} fine-grid z {fine[1]} vs {z_opt}")
    check(fine[0] <= c_opt + 1e-9,
          f"R={R} fine cost above grid cost")
    res = minimize_scalar(lambda z: cost_at_z(R, z),
                          bounds=(-0.5, 4.0),
                          method="bounded",
                          options={"xatol": 1e-12})
    check(abs(res.x - z_opt) <= 0.0015,
          f"R={R} continuous z {res.x} vs {z_opt}")
    check(res.fun <= c_opt + 1e-9,
          f"R={R} continuous cost above grid cost")
best_R, _, best_cost = min(opt_rows, key=lambda r: r[2])
expected += [best_R, best_cost,
             100 * (1 - best_cost / base[14])]

# route 3: fill-rate target by brentq
target = 0.995
sig_p = SIG * math.sqrt(R_BASE + L)
esc_goal = (1 - target) * MU * R_BASE
z_fill = brentq(lambda z: sig_p * loss(z) - esc_goal,
                -2.0, 6.0, xtol=1e-14)
esc_fill = sig_p * loss(z_fill)
s_fill = MU * (R_BASE + L) + z_fill * sig_p
avg_fill = z_fill * sig_p + MU * (R_BASE - 1) / 2
cost_fill = (K * 52 / R_BASE + H * 52 * avg_fill
             + P_PEN * esc_fill * 52 / R_BASE)
expected += [target, z_fill, s_fill, esc_fill,
             1 - esc_fill / (MU * R_BASE), cost_fill,
             100 * (cost_fill / base[14] - 1)]
check(close(1 - esc_fill / (MU * R_BASE), target, 1e-12),
      "fill target not achieved")

# (R,s,S) approximation rows
rss_rows = {}
for delta in [0.0, 25.0, 50.0, 75.0, 100.0, 125.0]:
    s_level = base[4] - delta
    q = 1.0 - float(norm.cdf(
        (delta - MU * R_BASE) / (SIG * math.sqrt(R_BASE))))
    cycle = R_BASE / q
    p_eff = L + cycle
    sig_eff = SIG * math.sqrt(p_eff)
    z_eff = (base[4] - MU * p_eff) / sig_eff
    esc = sig_eff * loss(z_eff)
    fill = 1 - esc / (MU * cycle)
    avg_inv = base[4] - MU * L - MU * (cycle + 1) / 2
    total = (K * 52 / cycle + H * 52 * avg_inv
             + P_PEN * esc * 52 / cycle)
    rss_rows[delta] = dict(q=q, orders=52 / cycle,
                           fill=fill, avg_inv=avg_inv,
                           total=total)
    expected += [delta, s_level, q, 52 / cycle, p_eff,
                 z_eff, esc, fill, avg_inv, total]

sens = [design(R_BASE, ALPHA, sigma=1.5 * SIG),
        design(R_BASE, ALPHA, lead=5.0),
        design(R_BASE, ALPHA, k=2 * K),
        design(R_BASE, ALPHA, pen=2 * P_PEN)]
for i, d in enumerate(sens, start=1):
    expected += [float(i), d[4], d[5], d[6], d[7], d[14]]

expected += [base[4] - base[1] - base[5],
             base[7] + base[6] / (MU * R_BASE) - 1,
             base[14] - base[11] - base[12] - base[13]]

# route 5: structural identities
check(RS[int(np.argmin(sweep_costs))] == 4.0,
      "review sweep minimum not at R=4")
check(service_costs[2] < service_costs[1]
      < service_costs[0] and service_costs[2]
      < service_costs[3],
      "service sweep not U-shaped with min at 0.98")
check(all(opt_rows[i][1] > opt_rows[i + 1][1]
          for i in range(len(opt_rows) - 1)),
      "cost-optimal z does not fall as R grows")
check(best_R == 4.0, "best R is not 4")
check(z_fill > base[3] and cost_fill < base[14],
      "fill-target design should raise z yet cost less")
check(sens[0][4] > base[4] and sens[0][14] > base[14],
      "sigma x1.5 should raise S and cost")
check(sens[1][4] > base[4] and sens[1][14] > base[14],
      "L=5 should raise S and cost")
check(close(sens[2][14] - base[14], K * 52 / R_BASE),
      "K x2 cost increase is not the extra ordering cost")
check(sens[3][14] > base[14],
      "p x2 should raise cost at fixed alpha")

# route 4: Monte Carlo simulation of the real system
def simulate(s_level, s_trigger=None, weeks=20000,
             paths=1000, seed=11):
    rng = np.random.default_rng(seed)
    lead = int(L)
    net = np.full(paths, s_level - MU * L)
    pipe = [np.zeros(paths) for _ in range(lead)]
    orders = short = dem = inv = 0.0
    n = 0
    for t in range(weeks):
        net = net + pipe.pop(0)
        pipe.append(np.zeros(paths))
        if t % int(R_BASE) == 0:
            ip = net + sum(pipe)
            if s_trigger is None:
                qty = np.maximum(s_level - ip, 0.0)
            else:
                qty = np.where(
                    ip <= s_trigger,
                    np.maximum(s_level - ip, 0.0), 0.0)
            pipe[lead - 1] = pipe[lead - 1] + qty
            if t >= 2000:
                orders += float((qty > 0).sum())
        d = np.maximum(0.0, rng.normal(MU, SIG, paths))
        filled = np.minimum(np.maximum(net, 0.0), d)
        net = net - d
        if t >= 2000:
            n += 1
            dem += float(d.sum())
            short += float((d - filled).sum())
            inv += float(np.maximum(net, 0.0).sum())
    years = n * paths / 52
    avg_inv = inv / (n * paths)
    return dict(orders=orders / years,
                fill=1 - short / dem,
                avg_inv=avg_inv,
                cost=K * orders / years + H * 52 * avg_inv
                + P_PEN * short / years)


sim_base = simulate(base[4])
check(abs(sim_base["fill"] - base[7]) < 0.0015,
      f"sim fill {sim_base['fill']} vs analytic {base[7]}")
check(abs(sim_base["avg_inv"] - base[8]) < 3.0,
      f"sim avg inv {sim_base['avg_inv']} vs {base[8]}")
check(abs(sim_base["orders"] - base[9]) < 0.05,
      f"sim orders {sim_base['orders']} vs {base[9]}")
check(abs(sim_base["cost"] / base[14] - 1) < 0.025,
      f"sim cost {sim_base['cost']} vs {base[14]}")
sim_rss = {}
for delta in [50.0, 100.0, 125.0]:
    sim = simulate(base[4], base[4] - delta)
    sim_rss[delta] = sim
    approx = rss_rows[delta]
    if delta <= 100.0:
        check(abs(sim["fill"] - approx["fill"]) < 0.0015,
              f"delta {delta} sim fill {sim['fill']} "
              f"vs approx {approx['fill']}")
        check(abs(sim["avg_inv"] - approx["avg_inv"]) < 3.0,
              f"delta {delta} sim avg inv {sim['avg_inv']} "
              f"vs approx {approx['avg_inv']}")
        check(abs(sim["orders"] - approx["orders"]) < 0.15,
              f"delta {delta} sim orders {sim['orders']} "
              f"vs approx {approx['orders']}")
        check(abs(sim["cost"] / approx["total"] - 1) < 0.025,
              f"delta {delta} sim cost {sim['cost']} "
              f"vs approx {approx['total']}")
    else:
        # stated validity boundary: approximation optimistic
        check(sim["cost"] > approx["total"],
              f"delta {delta} approx not optimistic: sim "
              f"{sim['cost']} vs approx {approx['total']}")
        check(sim["fill"] < approx["fill"],
              f"delta {delta} sim fill not below approx")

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

print(f"RSS: base R=2 L=3 alpha=0.95 S {base[4]:.2f} "
      f"ss {base[5]:.2f} ESC {base[6]:.3f} "
      f"fill {100 * base[7]:.3f}% cost {base[14]:.2f}/yr; "
      f"best R {best_R:.0f} cost {best_cost:.2f} "
      f"({100 * (1 - best_cost / base[14]):.2f}% saving); "
      f"fill-target z {z_fill:.3f} S {s_fill:.2f} "
      f"cost {cost_fill:.2f}; sim base fill "
      f"{100 * sim_base['fill']:.3f}% avg inv "
      f"{sim_base['avg_inv']:.1f} cost {sim_base['cost']:.0f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
