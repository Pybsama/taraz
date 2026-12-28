#!/usr/bin/env python3
"""Independent witness for randlt.m (continuous-review (Q,r)
inventory with a RANDOM lead time: Hadley-Whitin optimum on
lead-time demand Normal(mu_d*E[L], E[L]*sigma_d^2 +
mu_d^2*sigma_L^2), variance decomposition, the heuristic
that drops the lead-time-variance term, EOQ + 95% safety
stock, penalty and sigma_L sensitivities, value of halving
sigma_L vs sigma_d, service-target designs).

Why not plain (Q,r) or Wagner-Whitin: eoqdisc.m Part C
already solves Hadley-Whitin with a deterministic lead
time and lotsize.m already runs Wagner-Whitin against
Silver-Meal / LUC / part-period balancing. The stochastic
lead time is the uncovered case.

Independent routes, deliberately different from the .m:
(1) Every printed number recomputed with SciPy
    (scipy.stats.norm ppf/cdf/pdf). The Hadley-Whitin
    optimum is re-solved by brentq on the scalar fixed
    point Q - sqrt(2D(K + p*ESC(z(Q)))/h) = 0, not by the
    .m fixed-point iteration.
(2) Brute-force grid search over (Q, r) (step 2 in both)
    confirming no grid point beats the optimum and the
    grid argmin sits next to (Q*, r*); plus a Nelder-Mead
    minimisation of the cost surface from the EOQ start.
(3) First-order (KKT) residuals at (Q*, r*) from the
    analytic gradient of the cost function.
(4) Monte Carlo simulation of the actual system (daily
    normal demand truncated at zero, backorders, orders
    triggered when inventory position <= r, lead times
    drawn Normal(10, 3) rounded to whole days, min 1) for
    the optimum and for heuristic A: simulated fill rate
    and annual cost must match the analytic values within
    4 batch-means standard errors (plus a small floor for
    the normal lead-time-demand approximation itself).
(5) Structural identities: lead-time term dominates the
    variance (>90%), heuristic A gap > 50%, heuristic B
    gap positive but small, r and total rise with p and
    with sigma_L, halving sigma_L saves >10x halving
    sigma_d, service-target cost is minimised near the
    cost optimum (alpha = 0.95 cheaper than 0.90 and the
    0.99 design costs more than the optimum).

The .m is run twice through mr.run_source; the two printed
streams must be identical and every printed number is
checked (the iteration count is range-checked instead of
equality-checked, since the witness solves by brentq).
Prints PASS n/n.
"""
import math
import os
import sys

import numpy as np
from scipy.optimize import brentq, minimize
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "randlt.m"), encoding="utf-8").read()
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


D, SIG_D, EL, SIG_L = 10000.0, 12.0, 10.0, 3.0
MU_D = D / 250.0
K, H, P_PEN = 250.0, 4.0, 30.0
MU_LTD = MU_D * EL
VAR_DEM = EL * SIG_D ** 2
VAR_LEAD = MU_D ** 2 * SIG_L ** 2
VAR_LTD = VAR_DEM + VAR_LEAD
SIG_LTD = math.sqrt(VAR_LTD)


def loss(z):
    return norm.pdf(z) - z * norm.sf(z)


def evaluate(q, r, pen=P_PEN, sig=SIG_LTD):
    z = (r - MU_LTD) / sig
    esc = sig * loss(z)
    parts = [(D / q) * K, H * q / 2, H * (r - MU_LTD),
             pen * (D / q) * esc]
    return z, esc, 1 - esc / q, parts, sum(parts)


def optimum(pen=P_PEN, sig=SIG_LTD):
    """Hadley-Whitin via brentq on the Q fixed point."""
    def resid(q):
        z = norm.ppf(1 - q * H / (pen * D))
        return q - math.sqrt(2 * D * (K + pen * sig * loss(z)) / H)
    q = brentq(resid, 1.0, pen * D / H * 0.999, xtol=1e-13)
    z = norm.ppf(1 - q * H / (pen * D))
    r = MU_LTD + z * sig
    _, esc, fill, parts, total = evaluate(q, r, pen, sig)
    return dict(q=q, z=z, r=r, ss=z * sig, esc=esc, fill=fill,
                csl=norm.cdf(z), parts=parts, total=total)


opt = optimum()
expected = [D, MU_D, SIG_D, EL, SIG_L, K, H, P_PEN, MU_LTD,
            VAR_DEM, VAR_LEAD, VAR_LTD, SIG_LTD,
            VAR_LEAD / VAR_LTD]
expected += [opt["q"], opt["z"], opt["r"], opt["ss"], opt["esc"],
             opt["fill"], opt["csl"]] + opt["parts"] + [opt["total"]]
ITER_IDX = len(expected)
expected.append(None)  # iteration count, range-checked

heur_a = optimum(sig=math.sqrt(VAR_DEM))
za, esca, filla, partsa, totala = evaluate(heur_a["q"], heur_a["r"])
expected += [heur_a["q"], heur_a["r"], heur_a["ss"],
             heur_a["total"], za, esca, filla] + partsa + \
            [totala, 100 * (totala / opt["total"] - 1)]

q_eoq = math.sqrt(2 * D * K / H)
r_b = MU_LTD + norm.ppf(0.95) * SIG_LTD
zb, escb, fillb, _, totalb = evaluate(q_eoq, r_b)
expected += [q_eoq, r_b, norm.ppf(0.95) * SIG_LTD, zb, escb,
             fillb, totalb, 100 * (totalb / opt["total"] - 1)]

pen_rows = []
for pen in (10.0, 30.0, 100.0):
    row = optimum(pen=pen)
    pen_rows.append(row)
    expected += [pen, row["q"], row["z"], row["r"], row["esc"],
                 row["fill"], row["total"]]

sl_rows = []
for s_l in (0.0, 1.0, 2.0, 3.0, 4.0):
    v_lead = MU_D ** 2 * s_l ** 2
    sig = math.sqrt(VAR_DEM + v_lead)
    row = optimum(sig=sig)
    sl_rows.append(row)
    expected += [s_l, sig, v_lead / (VAR_DEM + v_lead),
                 row["q"], row["r"], row["total"]]

half_l = optimum(sig=math.sqrt(VAR_DEM + MU_D ** 2 * (SIG_L / 2) ** 2))
half_d = optimum(sig=math.sqrt(EL * (SIG_D / 2) ** 2 + VAR_LEAD))
save_l = opt["total"] - half_l["total"]
save_d = opt["total"] - half_d["total"]
expected += [half_l["total"], save_l, half_d["total"], save_d,
             save_l / save_d]

svc_rows = []
for alpha in (0.90, 0.95, 0.99):
    z = norm.ppf(alpha)
    r = MU_LTD + z * SIG_LTD
    _, esc, fill, _, total = evaluate(opt["q"], r)
    svc_rows.append(total)
    expected += [alpha, z, r, esc, fill, total]

IDENT_IDX = len(expected)
expected += [0.0, 0.0, 0.0]

# (2) Brute-force grid + Nelder-Mead.
qs = np.arange(700.0, 1700.1, 2.0)
rs = np.arange(350.0, 950.1, 2.0)
zgrid = (rs[None, :] - MU_LTD) / SIG_LTD
esc_grid = SIG_LTD * (norm.pdf(zgrid) - zgrid * norm.sf(zgrid))
cost_grid = ((D / qs[:, None]) * K + H * qs[:, None] / 2
             + H * (rs[None, :] - MU_LTD)
             + P_PEN * (D / qs[:, None]) * esc_grid)
gi = np.unravel_index(np.argmin(cost_grid), cost_grid.shape)
grid_q, grid_r, grid_cost = qs[gi[0]], rs[gi[1]], cost_grid[gi]
check(grid_cost >= opt["total"] - 1e-9,
      f"grid point beats optimum: {grid_cost} < {opt['total']}")
check(abs(grid_q - opt["q"]) <= 4 and abs(grid_r - opt["r"]) <= 4,
      f"grid argmin ({grid_q},{grid_r}) far from optimum "
      f"({opt['q']:.1f},{opt['r']:.1f})")
check(grid_cost - opt["total"] < 1.0,
      f"grid min {grid_cost} not within 1 of optimum")

nm = minimize(lambda x: evaluate(x[0], x[1])[4],
              x0=np.array([q_eoq, MU_LTD]), method="Nelder-Mead",
              options=dict(xatol=1e-10, fatol=1e-12,
                           maxiter=5000))
check(close(nm.fun, opt["total"], 1e-8),
      f"Nelder-Mead cost {nm.fun} != optimum {opt['total']}")
check(abs(nm.x[0] - opt["q"]) < 0.01
      and abs(nm.x[1] - opt["r"]) < 0.01,
      f"Nelder-Mead ({nm.x[0]:.3f},{nm.x[1]:.3f}) != optimum")

# (3) Analytic gradient (KKT) residuals at the optimum.
# dC/dr = h - p*(D/Q)*(1-Phi(z)); dC/dQ = -D(K+p ESC)/Q^2 + h/2.
grad_r = H - P_PEN * (D / opt["q"]) * norm.sf(opt["z"])
grad_q = -D * (K + P_PEN * opt["esc"]) / opt["q"] ** 2 + H / 2
check(abs(grad_r) < 1e-9, f"dC/dr residual {grad_r}")
check(abs(grad_q) < 1e-9, f"dC/dQ residual {grad_q}")

# (5) Structural identities.
check(VAR_LEAD / VAR_LTD > 0.90, "lead share not >90%")
check(100 * (totala / opt["total"] - 1) > 50,
      "heuristic A gap not >50%")
check(0 < 100 * (totalb / opt["total"] - 1) < 10,
      "heuristic B gap not small positive")
check(pen_rows[0]["r"] < pen_rows[1]["r"] < pen_rows[2]["r"],
      "r not rising with p")
check(pen_rows[0]["total"] < pen_rows[1]["total"]
      < pen_rows[2]["total"], "total not rising with p")
check(all(sl_rows[i]["total"] < sl_rows[i + 1]["total"]
          for i in range(4)), "total not rising with sigma_L")
check(all(sl_rows[i]["r"] < sl_rows[i + 1]["r"]
          for i in range(4)), "r not rising with sigma_L")
check(save_l > 10 * save_d,
      f"halving sigma_L saving {save_l} not >10x sigma_d {save_d}")
check(svc_rows[1] < svc_rows[0], "alpha .95 not cheaper than .90")
check(svc_rows[2] > opt["total"], "alpha .99 not above optimum")
check(close(heur_a["total"], sl_rows[0]["total"], 1e-9),
      "heuristic A assumed total != sigma_L=0 optimum")

# (4) Monte Carlo simulation of the real system.
def simulate(q, r, days=100000, seed=20261225):
    rng = np.random.default_rng(seed)
    demand = np.maximum(rng.normal(MU_D, SIG_D, days), 0.0)
    leads = np.maximum(np.round(rng.normal(EL, SIG_L, days)), 1)
    arrivals = {}
    on_hand = r + q
    backorder = 0.0
    pipeline = 0.0
    short = np.zeros(days)
    inv = np.zeros(days)
    orders = np.zeros(days)
    lead_i = 0
    for t in range(days):
        arr = arrivals.pop(t, 0.0)
        if arr:
            pipeline -= arr
            fill_bo = min(arr, backorder)
            backorder -= fill_bo
            on_hand += arr - fill_bo
        d = demand[t]
        met = min(on_hand, d)
        on_hand -= met
        short[t] = d - met
        backorder += short[t]
        inv[t] = on_hand
        position = on_hand - backorder + pipeline
        while position <= r:
            lt = int(leads[lead_i % days])
            lead_i += 1
            arrivals[t + lt] = arrivals.get(t + lt, 0.0) + q
            pipeline += q
            position += q
            orders[t] += 1
    years = days / 250.0
    # Batch means (40 batches) for standard errors.
    nb = 40
    bs = days // nb
    batch_cost, batch_fill = [], []
    for b in range(nb):
        sl = slice(b * bs, (b + 1) * bs)
        yrs = bs / 250.0
        batch_cost.append(
            (orders[sl].sum() * K + H * inv[sl].mean() * yrs
             + P_PEN * short[sl].sum()) / yrs)
        batch_fill.append(1 - short[sl].sum()
                          / demand[sl].sum())
    cost = (orders.sum() * K + H * inv.mean() * years
            + P_PEN * short.sum()) / years
    fill = 1 - short.sum() / demand.sum()
    se_cost = np.std(batch_cost, ddof=1) / math.sqrt(nb)
    se_fill = np.std(batch_fill, ddof=1) / math.sqrt(nb)
    return dict(cost=cost, fill=fill, se_cost=se_cost,
                se_fill=se_fill, avg_inv=inv.mean(),
                orders_yr=orders.sum() / years)


sim_opt = simulate(opt["q"], opt["r"])
sim_a = simulate(heur_a["q"], heur_a["r"], seed=20261226)
for name, sim, ana_cost, ana_fill in (
        ("optimum", sim_opt, opt["total"], opt["fill"]),
        ("heuristic A", sim_a, totala, filla)):
    check(abs(sim["cost"] - ana_cost)
          <= 4 * sim["se_cost"] + 0.015 * ana_cost,
          f"sim {name} cost {sim['cost']:.1f} vs analytic "
          f"{ana_cost:.1f} (se {sim['se_cost']:.1f})")
    check(abs(sim["fill"] - ana_fill)
          <= 4 * sim["se_fill"] + 0.001,
          f"sim {name} fill {sim['fill']:.5f} vs analytic "
          f"{ana_fill:.5f} (se {sim['se_fill']:.5f})")
check(sim_a["cost"] > 1.5 * sim_opt["cost"],
      "sim heuristic A not >50% above sim optimum")

# Run the .m twice through Taraz and check every number.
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
    if idx == ITER_IDX:
        check(1 <= got <= 50, f"iteration count {got} out of range")
    elif idx >= IDENT_IDX:
        check(abs(got) < 1e-9, f"identity[{idx}] {got} not ~0")
    else:
        check(close(got, want, 1e-7),
              f"printed[{idx}] {got} != {want}")

print(f"RANDLT: Q* {opt['q']:.2f} r* {opt['r']:.2f} "
      f"ss {opt['ss']:.2f} ESC {opt['esc']:.4f} "
      f"fill {100 * opt['fill']:.4f}% cost {opt['total']:.2f}/yr; "
      f"lead-var share {100 * VAR_LEAD / VAR_LTD:.2f}%; "
      f"heurA true {totala:.2f} "
      f"(+{100 * (totala / opt['total'] - 1):.2f}%) "
      f"heurB {totalb:.2f} "
      f"(+{100 * (totalb / opt['total'] - 1):.2f}%); "
      f"halve sigma_L saves {save_l:.2f}/yr vs sigma_d "
      f"{save_d:.2f}/yr ({save_l / save_d:.2f}x); "
      f"grid ({grid_q:.0f},{grid_r:.0f}) {grid_cost:.2f}; "
      f"sim opt cost {sim_opt['cost']:.0f} fill "
      f"{100 * sim_opt['fill']:.3f}%, sim heurA cost "
      f"{sim_a['cost']:.0f} fill {100 * sim_a['fill']:.3f}%")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
