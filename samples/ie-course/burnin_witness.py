#!/usr/bin/env python3
"""Independent witness for burnin.m (optimal
burn-in screening of a mixed population:
defective fraction p with hazard ld, good units
with hazard lg << ld; screening duration t,
warranty W, cost per shipped unit; after Kuo
and Kuo, Proc. IEEE 71(11), 1257-1266, 1983).

Different route from the .m throughout.  The .m
uses closed forms: S(t) = p exp(-ld t) +
(1 - p) exp(-lg t), E[min(T, t)] in closed form,
an analytic derivative C'(t) = [N'(t) + C(t)
f(t)] / S(t), golden-section optimisation,
bisection on that derivative for the break-even
thresholds, and algebraic break-even test
prices.  Here nothing is closed-form: the only
primitive is the lifetime density
f(u) = p ld exp(-ld u) + (1 - p) lg exp(-lg u),
and every quantity is a panel Gauss-Legendre
integral of it -- S(t) = 1 - int_0^t f, the
warranty-window mass G(t) = int_t^(t+W) f,
E[min(T, t)] = int_0^t u f(u) du + t S(t), the
defective survivors p - int_0^t p ld exp(-ld u)
du, the mean residual life by geometric-panel
Gauss-Legendre integration of s f(t + s) over
s in [0, 4e6].  Optima are brentq roots of the
first-order condition, the derivative taken by
complex step on the integral cost, with the
t* = 0 boundary decided by that derivative at
0; thresholds
are brentq roots of that same complex-step
derivative; the median residual life is a brentq
root of the integral survival; break-even test
prices are brentq roots of test cost minus
C(t*), the imperfect test built by enumerating
the type-by-test-outcome table.  Two further
independent checks: integer-grid enumeration of
C on 0..1000, and a seeded simulation of 600000
units (type, then exponential lifetime) whose
empirical survival, escape share, warranty
failure rate, mean chamber time and cost per
shipped unit must match the integral values
within five standard errors.

Structural claims checked, not just numbers:
hazard, escape share and warranty failure
probability all fall strictly with t while the
failure probability stays above the good-unit
floor; C'(t) changes sign exactly once on a
grid, so the optimum is unique; t* rises with
the defective fraction and the field cost and
falls with the chamber rate, crossing to exactly
0 past the thresholds (cf = 100, cb = 0.16 rows);
t* is non-monotone in the defective rate ld,
peaking at ld = 0.004 (defectives that fail too
slowly are not worth waiting for, defectives
that fail fast are caught quickly); t* barely
moves with the warranty length (under 12 h from
W = 500 to W = 8000) because a defective almost
surely fails inside even the shortest warranty;
the escape share at the optimum stays in a
narrow band as p varies sixfold; an imperfect
bench test at price 3 beats optimal burn-in
while its break-even price is below the perfect
test's; planning t* at the wrong p costs at
most about 1.7 percent regret over the table.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import os
import sys

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "burnin.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol + 1e-8 * abs(b)


# --- integral primitives ---------------------------
GX, GW = np.polynomial.legendre.leggauss(16)


def integ(f, a, b, panel):
    """Panel Gauss-Legendre integral of f on [a, b];
    a, b may be complex (complex-step derivative)."""
    width = b - a
    if width == 0:
        return 0.0 * width
    n = max(1, int(np.ceil(abs(width) / panel)))
    edges = a + width * np.arange(n + 1) / n
    lo = edges[:-1]
    hi = edges[1:]
    mid = (lo + hi) / 2
    half = (hi - lo) / 2
    u = mid[:, None] + half[:, None] * GX[None, :]
    return np.sum(half[:, None] * GW[None, :] * f(u))


BASE = dict(p=0.06, ld=0.008, lg=0.00001, W=3000.0,
            cm=50.0, cb=0.02, cs=8.0, cf=400.0)


def density(u, g):
    return (g["p"] * g["ld"] * np.exp(-g["ld"] * u)
            + (1 - g["p"]) * g["lg"]
            * np.exp(-g["lg"] * u))


def surv(t, g):
    return 1 - integ(lambda u: density(u, g), 0, t, 50)


def post(t, g):
    caught = integ(
        lambda u: g["p"] * g["ld"]
        * np.exp(-g["ld"] * u), 0, t, 50)
    return (g["p"] - caught) / surv(t, g)


def field(t, g):
    gmass = integ(lambda u: density(u, g),
                  t, t + g["W"], 100)
    return gmass / surv(t, g)


def emin(t, g):
    return (integ(lambda u: u * density(u, g),
                  0, t, 50)
            + t * surv(t, g))


def hazard(t, g):
    return density(t, g) / surv(t, g)


def cost(t, g):
    s = surv(t, g)
    gmass = integ(lambda u: density(u, g),
                  t, t + g["W"], 100)
    return (g["cm"] + g["cb"] * emin(t, g)
            + g["cs"] * (1 - s)
            + g["cf"] * gmass) / s


def deriv(t, g):
    """Complex-step derivative of the integral cost."""
    h = 1e-7
    return cost(t + 1j * h, g).imag / h


def opt(g):
    if deriv(0.0, g) >= 0:
        return 0.0
    hi = 2000.0
    while deriv(hi, g) < 0:
        hi *= 2
    return brentq(lambda t: deriv(t, g), 0, hi,
                  xtol=1e-11)


def variant(**kw):
    g = dict(BASE)
    g.update(kw)
    return g


# --- expected printed stream -----------------------
exp = []


def add(v, tol=1e-6):
    exp.append((float(np.real(v)), tol))


g = BASE
c0 = cost(0.0, g)
for v in (g["p"], g["ld"], g["lg"], g["W"], g["cm"],
          g["cb"], g["cs"], g["cf"], 1 / g["ld"],
          1 / g["lg"]):
    add(v)
add(hazard(0.0, g))
add(surv(0.0, g))
add(post(0.0, g))
add(field(0.0, g))
add(g["cf"] * field(0.0, g))
add(c0)

t_star = opt(g)
c_star = cost(t_star, g)
s_star = surv(t_star, g)
post_star = post(t_star, g)
f_star = field(t_star, g)
emin_star = emin(t_star, g)
_edges = np.concatenate([[0.0],
                         np.geomspace(0.5, 4e6, 300)])
_lo, _hi = _edges[:-1], _edges[1:]
_mid, _half = (_lo + _hi) / 2, (_hi - _lo) / 2
_s = _mid[:, None] + _half[:, None] * GX[None, :]
mean_resid = (np.sum(_half[:, None] * GW[None, :]
                     * _s * density(t_star + _s, g))
              / s_star)
median_resid = brentq(
    lambda m: surv(t_star + m, g) - s_star / 2,
    0, 400000, xtol=1e-8)
f_good = integ(lambda u: g["lg"]
               * np.exp(-g["lg"] * u), 0, g["W"], 100)
caught_def = integ(lambda u: g["p"] * g["ld"]
                   * np.exp(-g["ld"] * u),
                   0, t_star, 50)
scrap_good = integ(lambda u: (1 - g["p"]) * g["lg"]
                   * np.exp(-g["lg"] * u),
                   0, t_star, 50)
add(t_star, 5e-4)
add(t_star / 24, 5e-4)
add(c_star)
add(c0 - c_star)
add(100 * (c0 - c_star) / c0)
add(s_star)
add(post_star)
add(f_star)
add(emin_star, 5e-5)
add(hazard(t_star, g))
add(mean_resid, 1e-3)
add(median_resid, 1e-3)
add(1000 / s_star)
add(1000 * emin_star / s_star, 0.05)
add(1000 * f_star)
add(1000 * post_star)
add(1000 * caught_def)
add(1000 * scrap_good)
add(1000 * scrap_good / s_star)
add(1000 * (1 - s_star))
add(100 * (1 - s_star))
add(f_good)

comp = [g["cm"] / s_star,
        g["cb"] * emin_star / s_star,
        g["cs"] * (1 - s_star) / s_star,
        g["cf"] * f_star]
for v in comp:
    add(v)
add(sum(comp))
for v in comp:
    add(100 * v / c_star)

for t in (0, 24, 48, 96, 168, 336, 500, 1000):
    add(t)
    add(surv(t, g))
    add(post(t, g))
    add(field(t, g))
    add(cost(t, g))
    add(100 * (cost(t, g) / c_star - 1))

shift_rows = []
for t in (240, 248, 256, 264, 272):
    ct = cost(t, g)
    shift_rows.append((t, ct))
    add(t)
    add(ct)
    add(ct - c_star)
    add(100 * (ct / c_star - 1))
best_shift = min(shift_rows, key=lambda r: r[1])
add(best_shift[0])
add(100 * (best_shift[1] / c_star - 1))

sens_tables = [
    ("p", [0.01, 0.02, 0.03, 0.06, 0.09, 0.12]),
    ("cf", [100, 150, 250, 400, 800]),
    ("cb", [0.005, 0.01, 0.02, 0.04, 0.08, 0.16]),
    ("ld", [0.002, 0.004, 0.008, 0.016, 0.032]),
    ("W", [500, 1000, 3000, 8000]),
]
sens_t = {}
for key, vals in sens_tables:
    sens_t[key] = []
    for val in vals:
        gv = variant(**{key: val})
        tt = opt(gv)
        sens_t[key].append(tt)
        add(val)
        add(tt, 5e-4)
        add(cost(tt, gv))
        add(cost(0.0, gv))
        add(100 * (1 - cost(tt, gv) / cost(0.0, gv)))

cf_be = brentq(lambda x: deriv(0.0, variant(cf=x)),
               1, 400, xtol=1e-10)
cb_be = brentq(lambda x: deriv(0.0, variant(cb=x)),
               0.02, 1, xtol=1e-12)
p_be = brentq(lambda x: deriv(0.0, variant(p=x)),
              0.0001, 0.06, xtol=1e-12)
add(cf_be, 1e-4)
add(cb_be, 1e-7)
add(p_be, 1e-8)
add(deriv(0.0, g), 1e-7)


def perf_cost(ci):
    return (g["cm"] + ci) / (1 - g["p"]) \
        + g["cf"] * f_good


ci_be_perf = brentq(lambda ci: perf_cost(ci) - c_star,
                    -100, 100, xtol=1e-12)
add(ci_be_perf)
add(perf_cost(3))
add(100 * (1 - perf_cost(3) / c_star))

sens_rate, spec_rate = 0.90, 0.98
# Enumerate the type-by-test-outcome table.
cells = [(g["p"], 1 - sens_rate, "def"),
         (g["p"], sens_rate, "def"),
         (1 - g["p"], spec_rate, "good"),
         (1 - g["p"], 1 - spec_rate, "good")]
ship_imp = cells[0][0] * cells[0][1] \
    + cells[2][0] * cells[2][1]
post_imp = cells[0][0] * cells[0][1] / ship_imp
f_def_w = integ(lambda u: g["ld"]
                * np.exp(-g["ld"] * u), 0, g["W"], 100)
f_imp = (cells[0][0] * cells[0][1] * f_def_w
         + cells[2][0] * cells[2][1] * f_good) \
    / ship_imp


def imp_cost(ci):
    return ((g["cm"] + ci
             + g["cs"] * (1 - ship_imp)) / ship_imp
            + g["cf"] * f_imp)


ci_be_imp = brentq(lambda ci: imp_cost(ci) - c_star,
                   -100, 100, xtol=1e-12)
add(sens_rate)
add(spec_rate)
add(ship_imp)
add(post_imp)
add(f_imp)
add(imp_cost(3))
add(ci_be_imp)

rob_rows = []
for pa in (0.02, 0.04, 0.06, 0.09, 0.12):
    gv = variant(p=pa)
    tt = opt(gv)
    c_plan = cost(t_star, gv)
    c_re = cost(tt, gv)
    rob_rows.append((pa, c_plan, c_re, tt))
    add(pa)
    add(c_plan)
    add(c_re)
    add(100 * (c_plan / c_re - 1), 1e-5)
    add(tt, 5e-4)

demand = 40
starts_day = demand / s_star
occupancy = starts_day * emin_star / 24
sockets = int(np.ceil(occupancy / 0.85))
add(demand)
add(starts_day)
add(occupancy, 5e-4)
add(sockets)
add(100 * occupancy / sockets, 1e-4)
add(starts_day * emin_star, 5e-3)

deriv_cd = abs((cost(t_star + 0.01, g)
                - cost(t_star - 0.01, g)) / 0.02)
grid_costs = [cost(float(t), g) for t in range(1001)]
grid_best = int(np.argmin(grid_costs))
add(deriv_cd, 1e-7)
add(grid_best)
add(abs(grid_best - t_star), 5e-4)
add(sum(comp) - c_star, 1e-7)
add(perf_cost(ci_be_perf) - c_star, 1e-7)
add(imp_cost(ci_be_imp) - c_star, 1e-7)
add(deriv(0.0, variant(cf=cf_be)), 1e-7)
add(deriv(0.0, variant(cb=cb_be)), 1e-7)
add(deriv(0.0, variant(p=p_be)), 1e-7)
add(1.0 if hazard(0.0, g) > hazard(t_star, g)
    > g["lg"] else 0.0)
add(1.0 if post_star < g["p"] else 0.0)
add(1.0 if f_star > f_good else 0.0)

check(len(exp) == 304, f"expected stream {len(exp)}")

# --- structural claims -----------------------------
ts = np.arange(0, 1001, 25.0)
haz = [hazard(t, g) for t in ts]
pst = [post(t, g) for t in ts]
fld = [field(t, g) for t in ts]
check(all(a > b for a, b in zip(haz, haz[1:])),
      "hazard not strictly falling")
check(all(a > b for a, b in zip(pst, pst[1:])),
      "escape share not strictly falling")
check(all(a > b for a, b in zip(fld, fld[1:])),
      "warranty failure not strictly falling")
check(all(v > f_good for v in fld),
      "warranty failure at/below good-unit floor")
signs = [deriv(t, g) > 0 for t in ts]
check(sum(a != b for a, b in zip(signs, signs[1:]))
      == 1, "C' sign changes not exactly once")
check(abs(grid_best - t_star) <= 1,
      "grid argmin far from FOC t*")
check(all(a <= b for a, b in zip(sens_t["p"],
                                 sens_t["p"][1:])),
      "t* not non-decreasing in p")
check(all(a <= b for a, b in zip(sens_t["cf"],
                                 sens_t["cf"][1:])),
      "t* not non-decreasing in cf")
check(all(a >= b for a, b in zip(sens_t["cb"],
                                 sens_t["cb"][1:])),
      "t* not non-increasing in cb")
check(sens_t["cf"][0] == 0 and sens_t["cb"][-1] == 0,
      "past-threshold rows not exactly t*=0")
check(sens_t["ld"][1] == max(sens_t["ld"]),
      "t* in ld not peaking at ld=0.004")
check(max(sens_t["W"]) - min(sens_t["W"]) < 12,
      "t* moves too much with W")
post_at_opt = [post(opt(variant(p=pa)),
                    variant(p=pa))
               for pa in (0.01, 0.02, 0.03, 0.06,
                          0.09, 0.12)]
check(max(post_at_opt) - min(post_at_opt) < 0.002,
      f"escape share at optimum band "
      f"{min(post_at_opt):.5f}..{max(post_at_opt):.5f}")
check(imp_cost(3) < c_star,
      "imperfect test at 3 does not beat burn-in")
check(ci_be_imp < ci_be_perf,
      "imperfect break-even not below perfect")
check(max(100 * (r[1] / r[2] - 1)
          for r in rob_rows) < 1.8,
      "robustness regret above 1.8%")
check(cf_be < g["cf"] and cb_be > g["cb"]
      and p_be < g["p"],
      "thresholds on wrong side of base")

# --- seeded simulation -----------------------------
rng = np.random.default_rng(20261227)
n = 600000
defective = rng.random(n) < g["p"]
life = np.where(defective,
                rng.exponential(1 / g["ld"], n),
                rng.exponential(1 / g["lg"], n))
ship = life > t_star
emp_s = ship.mean()
se_s = np.sqrt(emp_s * (1 - emp_s) / n)
check(abs(emp_s - s_star) < 5 * se_s,
      f"sim S {emp_s} vs {s_star}")
emp_post = defective[ship].mean()
se_post = np.sqrt(emp_post * (1 - emp_post)
                  / ship.sum())
check(abs(emp_post - post_star) < 5 * se_post,
      f"sim post {emp_post} vs {post_star}")
emp_f = (life[ship] <= t_star + g["W"]).mean()
se_f = np.sqrt(emp_f * (1 - emp_f) / ship.sum())
check(abs(emp_f - f_star) < 5 * se_f,
      f"sim F {emp_f} vs {f_star}")
chamber = np.minimum(life, t_star)
emp_emin = chamber.mean()
se_emin = chamber.std(ddof=1) / np.sqrt(n)
check(abs(emp_emin - emin_star) < 5 * se_emin,
      f"sim Emin {emp_emin} vs {emin_star}")
unit_cost = (g["cm"] + g["cb"] * chamber
             + g["cs"] * (~ship)
             + g["cf"] * (ship
                          & (life <= t_star + g["W"])))
emp_c = unit_cost.sum() / ship.sum()
# Delta-method SE for the ratio total/shipped.
resid = unit_cost - emp_c * ship
se_c = resid.std(ddof=1) / np.sqrt(n) / emp_s
check(abs(emp_c - c_star) < 5 * se_c,
      f"sim C {emp_c} vs {c_star}")
sim_grid = []
for t in (0, 48, 96, 168, 257, 336, 500):
    sh = life > t
    uc = (g["cm"] + g["cb"] * np.minimum(life, t)
          + g["cs"] * (~sh)
          + g["cf"] * (sh & (life <= t + g["W"])))
    sim_grid.append(uc.sum() / sh.sum())
check(int(np.argmin(sim_grid)) == 4,
      f"sim grid argmin {sim_grid}")

# --- run the .m twice through mr.run_source --------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 304, f"printed {len(v)}, expected 304")
for i, (want, tol) in enumerate(exp):
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (burnin: p {g['p']:g}, "
      f"ld {g['ld']:g}/h, lg {g['lg']:g}/h, "
      f"W {g['W']:g} h, cm {g['cm']:g}, "
      f"cb {g['cb']:g}/h, cs {g['cs']:g}, "
      f"cf {g['cf']:g}; t* {t_star:.2f} h "
      f"({t_star / 24:.2f} d), C(t*) {c_star:.4f} "
      f"vs C(0) {c0:.4f}, saving "
      f"{100 * (c0 - c_star) / c0:.2f}%; "
      f"S(t*) {s_star:.5f}, escape share "
      f"{post_star:.5f} from {g['p']:g}, warranty "
      f"failure {f_star:.5f} from "
      f"{field(0.0, g):.5f} (floor {f_good:.5f}); "
      f"break-evens cf {cf_be:.2f}, cb {cb_be:.5f}, "
      f"p {p_be:.5f}; imperfect test at 3 costs "
      f"{imp_cost(3):.4f} (break-even "
      f"{ci_be_imp:.4f}, perfect {ci_be_perf:.4f}); "
      f"panel Gauss-Legendre density integrals + "
      f"FOC-root optima + complex-step derivative "
      f"thresholds + grid enumeration + seeded "
      f"simulation of {n} vs .m closed forms, "
      f"two mr.run_source runs identical, "
      f"304 printed numbers).")
