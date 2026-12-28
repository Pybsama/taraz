#!/usr/bin/env python3
"""Independent witness for twostage.m (two-stage
stochastic programming for capacity planning with
recourse: integer shared capacity installed before
demand is known, then per scenario produce in
house, outsource up to a cap, or short at a
penalty; RP against EV/EEV/VSS and WS/EVPI after
Birge and Louveaux, Introduction to Stochastic
Programming, 2011, ch. 1-2).

Different route from the .m throughout.  The .m
solves the recourse LP by a marginal-tier greedy
rule and binary-searches integer K on the convex
cost difference; here every optimum
(RP, EV, WS per scenario, and every sensitivity
configuration) is re-solved as an extensive-form
mixed-integer program with scipy.optimize.milp
(HiGHS), K integer and all recourse variables
explicit, and the LP relaxation with K continuous
bounds RP from below.  Scenario allocations at K*
come from per-scenario linprog solves, the full
expected-cost curve on K = 0..350 is rebuilt from
LP recourse values for the convexity certificate,
and a seeded Monte Carlo over scenario draws
checks the expected cost and the sampled optimum.

Structural claims checked, not just numbers:
K* = 220 with RP = 18046.25; planning on mean
demand installs K = 211 and loses VSS = 54
(0.30% of RP), while perfect information would
save EVPI = 2167.5 (12.0% of RP), so the mean
plan is nearly right but uncertainty itself is
expensive; at K* only the highest scenario
shorts, product A bears all of it (zA = 80,
zB = 0) because B's shortage saving tier (185)
outranks A's (120), fill rates are 94.2% and
100%; wait-and-see capacity equals total scenario
demand in every scenario; expected cost is convex
in K with last-unit saving 6 and next-unit extra
3; reversing the demand pairing at unchanged
marginals saves 1312.5 (negative correlation is
worth capacity); sweeps move K monotonically.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            linprog, milp)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "twostage.m"),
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
check("Birge and Louveaux" in SRC, "citation missing")
scal = {}
for name in ("cK", "cP1", "cP2", "cO1", "cO2",
             "cS1", "cS2", "Y1", "Y2"):
    scal[name] = float(re.search(
        rf"^{name} = ([0-9.]+);", SRC, re.M).group(1))
check([scal[k] for k in ("cK", "cP1", "cP2", "cO1",
                         "cO2", "cS1", "cS2", "Y1",
                         "Y2")]
      == [30, 40, 55, 95, 130, 160, 240, 30, 20],
      "scalar parameters differ")


def parse_vec(name):
    body = re.search(rf"^{name} = \[([0-9. ]+)\];",
                     SRC, re.M).group(1)
    return np.array([float(v) for v in body.split()])


PR = parse_vec("pr")
DA = parse_vec("DA")
DB = parse_vec("DB")
check(len(PR) == len(DA) == len(DB) == 5, "scenario count")
check(close(PR.sum(), 1.0, 1e-12), "probabilities sum")
MEAN = np.array([PR @ DA, PR @ DB])
check(close(MEAN[0], 138.5) and close(MEAN[1], 72.75),
      f"mean demands {MEAN}")

BASE = dict(cK=30.0, cP=np.array([40.0, 55.0]),
            cO=np.array([95.0, 130.0]),
            cS=np.array([160.0, 240.0]),
            Y=np.array([30.0, 20.0]))


# --- extensive-form MILP, K integer ------------------
def solve_milp(dem, pr, par=BASE, k_fixed=None,
               k_integer=True):
    """dem: (n_scen, 2) demands.  Variables: K, then
    per scenario x1 x2 y1 y2 z1 z2."""
    n = len(pr)
    nv = 1 + 6 * n
    c = np.zeros(nv)
    c[0] = par["cK"]
    for s in range(n):
        b = 1 + 6 * s
        c[b:b + 2] = pr[s] * par["cP"]
        c[b + 2:b + 4] = pr[s] * par["cO"]
        c[b + 4:b + 6] = pr[s] * par["cS"]
    rows, lo, hi = [], [], []
    for s in range(n):
        row = np.zeros(nv)
        row[0] = -1.0
        row[1 + 6 * s] = 1.0
        row[2 + 6 * s] = 1.0
        rows.append(row)
        lo.append(-np.inf)
        hi.append(0.0)
        for i in range(2):
            row = np.zeros(nv)
            b = 1 + 6 * s + i
            row[b] = 1.0
            row[b + 2] = 1.0
            row[b + 4] = 1.0
            rows.append(row)
            lo.append(dem[s, i])
            hi.append(dem[s, i])
    ub = np.full(nv, np.inf)
    ub[0] = 1000.0
    for s in range(n):
        ub[3 + 6 * s] = par["Y"][0]
        ub[4 + 6 * s] = par["Y"][1]
    lb = np.zeros(nv)
    if k_fixed is not None:
        lb[0] = ub[0] = float(k_fixed)
    integ = np.zeros(nv)
    if k_integer:
        integ[0] = 1
    res = milp(c, integrality=integ,
               bounds=Bounds(lb, ub),
               constraints=LinearConstraint(
                   np.array(rows), lo, hi))
    assert res.success, res.message
    return res


DEM = np.column_stack([DA, DB])
rp_res = solve_milp(DEM, PR)
KSTAR = int(round(rp_res.x[0]))
RP = float(rp_res.fun)
check(KSTAR == 220, f"K* {KSTAR}")
check(close(RP, 18046.25, 1e-9), f"RP {RP}")

lp_res = solve_milp(DEM, PR, k_integer=False)
check(lp_res.fun <= RP + 1e-6, "LP bound above RP")
check(RP - lp_res.fun < 1e-6,
      f"integrality gap {RP - lp_res.fun}")
check(close(lp_res.x[0], KSTAR, 1e-6),
      "continuous optimum K differs")

# --- per-scenario LP recourse at K* ------------------
def recourse_lp(K, dem, par=BASE):
    """Variables x1 x2 y1 y2 z1 z2, HiGHS linprog."""
    c = np.concatenate([par["cP"], par["cO"], par["cS"]])
    a_ub = np.array([[1, 1, 0, 0, 0, 0]], dtype=float)
    a_eq = np.array([[1, 0, 1, 0, 1, 0],
                     [0, 1, 0, 1, 0, 1]], dtype=float)
    bounds = [(0, None), (0, None),
              (0, par["Y"][0]), (0, par["Y"][1]),
              (0, None), (0, None)]
    res = linprog(c, A_ub=a_ub, b_ub=[K], A_eq=a_eq,
                  b_eq=dem, bounds=bounds,
                  method="highs")
    assert res.success, res.message
    x, y, z = res.x[:2], res.x[2:4], res.x[4:6]
    return dict(cost=float(res.fun), x=x, y=y, z=z,
                prod=float(par["cP"] @ x),
                out=float(par["cO"] @ y),
                short=float(par["cS"] @ z))


detail = [recourse_lp(KSTAR, DEM[s]) for s in range(5)]
scen_tot = np.array([BASE["cK"] * KSTAR + d["cost"]
                     for d in detail])
exp_rec = float(PR @ [d["cost"] for d in detail])
exp_prod = float(PR @ [d["prod"] for d in detail])
exp_out = float(PR @ [d["out"] for d in detail])
exp_short = float(PR @ [d["short"] for d in detail])
check(close(BASE["cK"] * KSTAR + exp_rec, RP, 1e-9),
      "component sum != RP")
check(close(exp_prod + exp_out + exp_short, exp_rec,
            1e-9), "recourse split != recourse")
exp_z = np.array([PR @ [d["z"][i] for d in detail]
                  for i in range(2)])
check(close(exp_z[0], 8.0) and close(exp_z[1], 0.0),
      f"expected shortages {exp_z}")
check(detail[4]["z"][0] == 80 and detail[4]["z"][1] == 0,
      "scenario 5 shortage not all on A")
check(all(detail[s]["z"].sum() == 0 for s in range(4)),
      "shortage below the top scenario")
fill = 1 - exp_z / MEAN
check(0.94 < fill[0] < 0.943 and fill[1] == 1.0,
      f"fill rates {fill}")
p_short = float(PR[[d["z"].sum() > 0 for d in detail]]
                .sum())
check(close(p_short, 0.10), f"P(shortage) {p_short}")
order = np.argsort(-scen_tot)
mass, acc = 0.0, 0.0
for s in order:
    take = min(PR[s], 0.10 - mass)
    acc += take * scen_tot[s]
    mass += take
cvar = acc / 0.10
check(close(cvar, scen_tot.max(), 1e-9),
      "CVaR90 is not the top scenario cost")

# --- EV, EEV, VSS, WS, EVPI --------------------------
ev_res = solve_milp(MEAN[None, :], np.array([1.0]))
KEV = int(round(ev_res.x[0]))
EV = float(ev_res.fun)
EEV = float(solve_milp(DEM, PR, k_fixed=KEV).fun)
check(KEV == 211, f"K_EV {KEV}")
check(close(EV, 15885.0, 1e-9), f"EV {EV}")
check(close(EEV - RP, 54.0, 1e-9), f"VSS {EEV - RP}")
ws_k, WS = [], 0.0
for s in range(5):
    r = solve_milp(DEM[s:s + 1], np.array([1.0]))
    ws_k.append(int(round(r.x[0])))
    WS += PR[s] * float(r.fun)
check(ws_k == [int(v) for v in DA + DB],
      f"WS capacities {ws_k} != total demands")
check(close(RP - WS, 2167.5, 1e-9), f"EVPI {RP - WS}")
check(WS <= RP <= EEV, "WS <= RP <= EEV violated")
check(0.0029 < (EEV - RP) / RP < 0.0031, "VSS share")
check(0.119 < (RP - WS) / RP < 0.121, "EVPI share")

# --- cost curve, benchmarks, convexity ---------------
curve = np.array([
    BASE["cK"] * K + float(PR @ [
        recourse_lp(K, DEM[s])["cost"] for s in range(5)])
    for K in range(351)])
check(int(np.argmin(curve)) == KSTAR, "curve argmin")
check(close(curve[KSTAR], RP, 1e-9), "curve RP")
second = np.diff(curve, 2)
check(second.min() >= -1e-9,
      f"not convex, min second diff {second.min()}")
check(close(curve[KSTAR - 1] - RP, 6.0, 1e-9),
      "last-unit saving")
check(close(curve[KSTAR + 1] - RP, 3.0, 1e-9),
      "next-unit extra")
bench_k = [0, 150, 200, 240, 270, 350]
bench = [float(curve[k]) for k in bench_k]
check(all(b > RP for b in bench), "benchmark beats RP")
check(bench[0] / RP > 1.9, "no-build multiple")

# --- sensitivity configurations, each a fresh MILP ---
def variant(**kw):
    par = dict(BASE)
    par.update(kw)
    return par


ck_rows = []
for ck in (10, 20, 30, 45, 70):
    r = solve_milp(DEM, PR, variant(cK=float(ck)))
    ck_rows.append((ck, int(round(r.x[0])),
                    float(r.fun)))
check([r[1] for r in ck_rows] == [300, 270, 220, 210,
                                  165],
      f"cK sweep K {[r[1] for r in ck_rows]}")
check(all(ck_rows[i][2] < ck_rows[i + 1][2]
          for i in range(4)), "cK sweep cost monotone")

pen_rows = []
for mult in (0.5, 1, 1.5, 2):
    r = solve_milp(DEM, PR,
                   variant(cS=BASE["cS"] * mult))
    pen_rows.append((mult, int(round(r.x[0])),
                     float(r.fun)))
check(all(pen_rows[i][1] <= pen_rows[i + 1][1]
          for i in range(3)), "penalty sweep K monotone")
# At multiplier 0.5 penalties undercut outsourcing:
# the LP recourse at that optimum outsources nothing.
r05 = recourse_lp(pen_rows[0][1], DEM[4],
                  variant(cS=BASE["cS"] * 0.5))
check(r05["y"].sum() == 0 and r05["z"].sum() > 0,
      "flipped cost order still outsources")

spread_rows = []
for f in (0, 0.5, 1, 1.5):
    dem_f = MEAN + f * (DEM - MEAN)
    check(np.allclose(PR @ dem_f, MEAN),
          f"spread {f} not mean-preserving")
    r = solve_milp(dem_f, PR)
    spread_rows.append((f, int(round(r.x[0])),
                        float(r.fun)))
check(close(spread_rows[0][2], EV, 1e-9),
      "zero spread != EV problem")
check(all(spread_rows[i][1] <= spread_rows[i + 1][1]
          for i in range(3)), "spread sweep K monotone")
check(all(spread_rows[i][2] < spread_rows[i + 1][2]
          for i in range(3)),
      "spread sweep cost not increasing")

y_rows = []
for mult in (0, 0.5, 1, 2):
    r = solve_milp(DEM, PR, variant(Y=BASE["Y"] * mult))
    y_rows.append((mult, int(round(r.x[0])),
                   float(r.fun)))
check(all(y_rows[i][2] > y_rows[i + 1][2]
          for i in range(3)),
      "outsourcing cap sweep cost not decreasing")
check(all(y_rows[i][1] >= y_rows[i + 1][1]
          for i in range(3)), "cap sweep K monotone")

dem_neg = np.column_stack([DA, DB[::-1]])
check(np.allclose(np.sort(dem_neg[:, 1]), np.sort(DB)),
      "reversed pairing changed B marginal")
r_neg = solve_milp(dem_neg, PR)
neg_k, neg_c = int(round(r_neg.x[0])), float(r_neg.fun)
check(close(RP - neg_c, 1312.5, 1e-9),
      f"negative-correlation saving {RP - neg_c}")
check(neg_k < KSTAR, "negative correlation K not lower")

pr_shift = np.array([0.10, 0.25, 0.30, 0.20, 0.15])
r_shift = solve_milp(DEM, pr_shift)
shift_k = int(round(r_shift.x[0]))
shift_c = float(r_shift.fun)
check(shift_k > KSTAR and shift_c > RP,
      "probability shift did not raise K and cost")

# --- Monte Carlo over scenario draws -----------------
rng = np.random.default_rng(20261227)
draws = rng.choice(5, size=200000, p=PR)
mc_mean = float(scen_tot[draws].mean())
mc_se = float(scen_tot[draws].std(ddof=1)
              / np.sqrt(len(draws)))
check(abs(mc_mean - RP) <= 4 * mc_se,
      f"MC mean {mc_mean} vs RP {RP} (se {mc_se})")
grid_k = np.arange(150, 301, 5)
grid_cost = np.array([
    BASE["cK"] * K + np.array([
        recourse_lp(K, DEM[s])["cost"]
        for s in range(5)])[draws].mean()
    for K in grid_k])
mc_k = int(grid_k[int(np.argmin(grid_cost))])
check(abs(mc_k - KSTAR) <= 15,
      f"sampled optimum {mc_k} vs {KSTAR}")

# --- expected printed stream, in .m order ------------
exp = [30, 40, 55, 95, 130, 160, 240, 30, 20]
exp += list(PR) + list(DA) + list(DB)
exp += [MEAN[0], MEAN[1], MEAN.sum()]
exp += [KSTAR, RP, BASE["cK"] * KSTAR, exp_rec,
        exp_prod, exp_out, exp_short]
for s in range(5):
    d = detail[s]
    exp += [scen_tot[s], d["x"][0], d["x"][1],
            d["y"][0], d["y"][1], d["z"][0], d["z"][1]]
exp += [exp_z[0], exp_z[1], fill[0], fill[1], p_short,
        float(scen_tot.max()), cvar]
exp += [KEV, EV, EEV, EEV - RP, (EEV - RP) / RP,
        WS, RP - WS, (RP - WS) / RP]
exp += ws_k
for k, b in zip(bench_k, bench):
    exp += [k, b, b - RP, b / RP - 1]
exp += [curve[KSTAR - 1], curve[KSTAR + 1],
        curve[KSTAR - 1] - RP, curve[KSTAR + 1] - RP,
        float(second.min()), 1.0]
for rows in (ck_rows, pen_rows, spread_rows, y_rows):
    for row in rows:
        exp += list(row)
exp += [neg_k, neg_c, RP - neg_c, shift_k, shift_c]
exp += [0.0, 0.0, 0.0, 1.0, 1.0]
check(len(exp) == 180, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 180, f"printed {len(v)}, expected 180")
for i, want in enumerate(exp):
    tol = 1e-9 if i >= 175 else 1e-7
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (twostage: K*={KSTAR}, "
      f"RP={RP:.2f}, LP relaxation gap "
      f"{RP - lp_res.fun:.2g}; mean-demand plan "
      f"K={KEV}, VSS={EEV - RP:.2f} "
      f"({100 * (EEV - RP) / RP:.2f}% of RP), "
      f"EVPI={RP - WS:.2f} "
      f"({100 * (RP - WS) / RP:.1f}% of RP), WS "
      f"capacities {ws_k}; only top scenario shorts, "
      f"all on A (zA=80, zB=0), fill "
      f"{fill[0]:.3f}/{fill[1]:.3f}, CVaR90="
      f"{cvar:.0f}; convex cost curve, last unit "
      f"saves {curve[KSTAR - 1] - RP:.0f}, next costs "
      f"{curve[KSTAR + 1] - RP:.0f}; negative "
      f"correlation saves {RP - neg_c:.2f} at "
      f"K={neg_k}; MC mean {mc_mean:.1f} vs RP "
      f"{RP:.1f}, sampled optimum {mc_k}; extensive-"
      f"form MILP + LP recourse vs .m tier greedy + "
      f"convex binary search, two mr.run_source runs "
      f"identical).")
