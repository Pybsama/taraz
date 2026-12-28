#!/usr/bin/env python3
"""Independent witness for eoqshort.m (EOQ with planned
shortages / full backordering, reorder point, cost
curve, sensitivity, backorder-cap and fill-rate
constrained policies, EPQ with shortages at finite
production rate, integer rounding).

Everything is recomputed independently from the
specification in the .m header; the instance parameters
are parsed out of eoqshort.m and cross-checked against
constants below.

Independent routes, deliberately different from the .m
(which uses closed-form optima throughout):
(1) Numerical optimisation. Every optimum the .m gets
    from a formula -- base (Q, S), each sensitivity row,
    the EPQ (Q, S) -- is re-found here by Nelder-Mead
    minimisation of the annual-cost function from a
    generic start, the no-shortage EOQ/EPQ by bounded
    1-D minimisation, the cost-curve rows by 1-D
    minimisation over S at fixed Q, and the two
    constrained policies by SLSQP under their stated
    constraints (S <= 150; fill rate >= 0.90). The
    closed forms must land on the numerical optima.
(2) Trajectory integration. The inventory level over
    one cycle is sampled densely (200,001 points) for
    both the base policy (level falls at rate D from
    Imax to -S) and the EPQ policy (climbs at P - D
    during the production run, then falls at D), and
    average on-hand inventory / average backorder are
    trapezoid integrals of the positive / negative
    parts -- no triangular-area formula is used. These
    must match the printed averages and, times h / p,
    the printed holding / shortage costs.
(3) Exhaustive grid search over (Q, S) on a 2-unit
    grid: the grid argmin must sit within two grid
    steps of the optimum and no grid point may beat it.
(4) Structural identities the .m never prints as such:
    ordering cost = holding + shortage at both optima,
    fill rate = p/(h+p), cost ratio to no-shortage EOQ
    = sqrt(p/(h+p)), cost-curve ratio = (m + 1/m)/2,
    monotonicity of the p-sensitivity table, both
    constraints binding with positive penalty.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy.optimize import minimize, minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "eoqshort.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

D, K, H, P_RATE = 18000.0, 120.0, 3.6, 14.4
L_DAYS, P_PROD = 10.0, 60000.0
S_CAP, FILL_TARGET = 150.0, 0.90
MULT = [0.5, 0.7, 0.85, 1.0, 1.15, 1.3, 1.6, 2.0]
P_GRID = [1.8, 3.6, 7.2, 14.4, 28.8, 57.6, 144.0]
H_GRID = [1.8, 3.6, 7.2]
D_GRID = [9000.0, 18000.0, 36000.0]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=2e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -----------------------
def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


for name, want in (("D", D), ("K", K), ("h", H),
                   ("p", P_RATE), ("L", L_DAYS),
                   ("P", P_PROD), ("S_cap", S_CAP),
                   ("fill_target", FILL_TARGET)):
    check(parse_scalar(name) == want, f"{name} in .m")


# --- (1) numerical optimisation --------------------------
def cost(q, s, d=D, k=K, h=H, p=P_RATE):
    return k * d / q + h * (q - s) ** 2 / (2 * q) \
        + p * s ** 2 / (2 * q)


def opt_numeric(d=D, k=K, h=H, p=P_RATE):
    r = minimize(lambda x: cost(x[0], x[1], d, k, h, p),
                 [900.0, 300.0], method="Nelder-Mead",
                 options={"xatol": 1e-10, "fatol": 1e-12,
                          "maxiter": 20000})
    assert r.success
    return float(r.x[0]), float(r.x[1]), float(r.fun)


Q, S, TOTAL = opt_numeric()
IMAX = Q - S
AVG_INV = IMAX ** 2 / (2 * Q)
AVG_BACK = S ** 2 / (2 * Q)

r0 = minimize_scalar(lambda q: cost(q, 0.0),
                     bounds=(100.0, 5000.0),
                     method="bounded",
                     options={"xatol": 1e-12})
Q0, TOTAL0 = float(r0.x), float(r0.fun)

# constrained policies by SLSQP under stated constraints
rc = minimize(lambda x: cost(x[0], x[1]), [1100.0, 140.0],
              method="SLSQP",
              bounds=[(10.0, None), (0.0, None)],
              constraints=[{"type": "ineq",
                            "fun": lambda x: S_CAP - x[1]}],
              options={"ftol": 1e-14, "maxiter": 1000})
QC, SC, CC = float(rc.x[0]), float(rc.x[1]), float(rc.fun)
rf = minimize(lambda x: cost(x[0], x[1]), [1100.0, 100.0],
              method="SLSQP",
              bounds=[(10.0, None), (0.0, None)],
              constraints=[{"type": "ineq",
                            "fun": lambda x:
                            (x[0] - x[1]) / x[0]
                            - FILL_TARGET}],
              options={"ftol": 1e-14, "maxiter": 1000})
QF, SF, CF = float(rf.x[0]), float(rf.x[1]), float(rf.fun)

# EPQ: Imax = Q*(1-rho) - S, areas scaled by 1/(1-rho)
RHO = D / P_PROD


def cost_epq(q, s):
    imax = q * (1 - RHO) - s
    return K * D / q + (H * imax ** 2 + P_RATE * s ** 2) \
        / (2 * q * (1 - RHO))


re_ = minimize(lambda x: cost_epq(x[0], x[1]),
               [1200.0, 300.0], method="Nelder-Mead",
               options={"xatol": 1e-10, "fatol": 1e-12,
                        "maxiter": 20000})
assert re_.success
QE, SE, TOTAL_E = float(re_.x[0]), float(re_.x[1]), \
    float(re_.fun)
IE = QE * (1 - RHO) - SE
AVG_INV_E = IE ** 2 / (2 * QE * (1 - RHO))
AVG_BACK_E = SE ** 2 / (2 * QE * (1 - RHO))
re0 = minimize_scalar(lambda q: cost_epq(q, 0.0),
                      bounds=(100.0, 8000.0),
                      method="bounded",
                      options={"xatol": 1e-12})
QE0, TOTAL_E0 = float(re0.x), float(re0.fun)

# --- (2) trajectory integration --------------------------
def trajectory_averages(level, t):
    pos = np.maximum(level, 0.0)
    neg = np.maximum(-level, 0.0)
    span = t[-1] - t[0]
    return (float(np.trapz(pos, t) / span),
            float(np.trapz(neg, t) / span))


t_base = np.linspace(0.0, Q / D, 200001)
avg_inv_int, avg_back_int = trajectory_averages(
    IMAX - D * t_base, t_base)
check(close(avg_inv_int, AVG_INV, 1e-7),
      "base avg inventory: integral vs printed formula")
check(close(avg_back_int, AVG_BACK, 1e-7),
      "base avg backorder: integral vs printed formula")
check(close(H * avg_inv_int + P_RATE * avg_back_int
            + K * D / Q, TOTAL, 1e-7),
      "base total cost from integrated trajectory")

t_epq = np.linspace(0.0, QE / D, 200001)
t_prod = QE / P_PROD
level_epq = np.where(t_epq <= t_prod,
                     -SE + (P_PROD - D) * t_epq,
                     IE - D * (t_epq - t_prod))
avg_inv_e_int, avg_back_e_int = trajectory_averages(
    level_epq, t_epq)
check(close(avg_inv_e_int, AVG_INV_E, 1e-7),
      "EPQ avg inventory: integral vs printed formula")
check(close(avg_back_e_int, AVG_BACK_E, 1e-7),
      "EPQ avg backorder: integral vs printed formula")
check(close(H * avg_inv_e_int + P_RATE * avg_back_e_int
            + K * D / QE, TOTAL_E, 1e-7),
      "EPQ total cost from integrated trajectory")
check(close(float(level_epq.max()), IE, 1e-6),
      "EPQ trajectory peak != Imax")
check(close(float(level_epq.min()), -SE, 1e-9),
      "EPQ trajectory trough != -S")

# --- (3) exhaustive grid search --------------------------
q_grid = np.arange(600.0, 2000.1, 2.0)
s_grid = np.arange(0.0, 600.1, 2.0)
qq, ss = np.meshgrid(q_grid, s_grid)
grid_cost = K * D / qq + H * (qq - ss) ** 2 / (2 * qq) \
    + P_RATE * ss ** 2 / (2 * qq)
gi = int(np.argmin(grid_cost))
gq, gs = float(qq.flat[gi]), float(ss.flat[gi])
check(abs(gq - Q) <= 4.0 and abs(gs - S) <= 4.0,
      f"grid argmin ({gq}, {gs}) not at optimum")
check(float(grid_cost.min()) >= TOTAL - 1e-9,
      "grid point beats the optimum")
check(float(grid_cost.min()) <= TOTAL + 1.0,
      "grid minimum far above optimum cost")

# --- (4) structural identities ---------------------------
check(close(K * D / Q, H * AVG_INV + P_RATE * AVG_BACK,
            1e-7),
      "base: ordering != holding + shortage")
check(close(K * D / QE,
            H * AVG_INV_E + P_RATE * AVG_BACK_E, 1e-7),
      "EPQ: ordering != holding + shortage")
check(close(IMAX / Q, P_RATE / (H + P_RATE), 1e-7),
      "fill rate != p/(h+p)")
check(close(TOTAL / TOTAL0,
            np.sqrt(P_RATE / (H + P_RATE)), 1e-7),
      "cost ratio != sqrt(p/(h+p))")
check(close(H * AVG_INV / (P_RATE * AVG_BACK),
            P_RATE / H, 1e-7),
      "holding/shortage cost ratio != p/h")
check(TOTAL < TOTAL0, "planned shortages not cheaper")
check(TOTAL_E < TOTAL, "EPQ not cheaper than EOQ-short")
check(QE > Q and SE < S, "EPQ lot/backorder pattern")
check(close(SC, S_CAP, 1e-7), "backorder cap not binding")
check(close((QF - SF) / QF, FILL_TARGET, 1e-7),
      "fill-rate constraint not binding")
check(CC > TOTAL and CF > TOTAL,
      "constrained policies must cost more")
check(L_DAYS < Q / D * 365, "lead time not < cycle")
r_point = D / 365 * L_DAYS - S
check(0.0 < r_point < IMAX, "reorder point outside range")

# sensitivity rows, each re-optimised numerically
p_rows = []
for pv in P_GRID:
    qv, sv, cv = opt_numeric(p=pv)
    p_rows.append((pv, qv, sv, qv - sv, (qv - sv) / qv, cv))
for a, b in zip(p_rows, p_rows[1:]):
    check(b[1] < a[1] and b[2] < a[2] and b[5] > a[5]
          and b[4] > a[4],
          f"p-sensitivity monotonicity {a[0]}->{b[0]}")
check(close(p_rows[-1][1], Q0, 0.02),
      "p=144 lot not approaching plain EOQ")
h_rows = []
for hv in H_GRID:
    qv, sv, cv = opt_numeric(h=hv)
    h_rows.append((hv, qv, sv, cv, (qv - sv) / qv))
d_rows = []
for dv in D_GRID:
    qv, sv, cv = opt_numeric(d=dv)
    d_rows.append((dv, qv, sv, cv))
check(close(d_rows[2][1] / d_rows[0][1], 2.0, 1e-7),
      "Q not scaling as sqrt(D) over 4x demand")
check(close(d_rows[2][3] / d_rows[0][3], 2.0, 1e-7),
      "cost not scaling as sqrt(D) over 4x demand")

# cost curve: S re-optimised by 1-D minimisation
curve_rows = []
for m in MULT:
    qm = m * Q
    rm = minimize_scalar(lambda s: cost(qm, s),
                         bounds=(0.0, qm),
                         method="bounded",
                         options={"xatol": 1e-12})
    curve_rows.append((m, qm, float(rm.x), float(rm.fun),
                       float(rm.fun) / TOTAL))
    check(close(float(rm.fun) / TOTAL, (m + 1 / m) / 2,
                1e-7),
          f"curve ratio at m={m} != (m+1/m)/2")
check(min(r[4] for r in curve_rows) >= 1.0 - 1e-9,
      "curve dips below optimum")

# --- expected printed stream, in .m order ----------------
d_day = D / 365
expected = [D, K, H, P_RATE, L_DAYS, P_PROD, S_CAP,
            FILL_TARGET]
expected += [Q, S, IMAX, Q / D * 365, IMAX / D * 365,
             S / D * 365, D / Q, IMAX / Q, AVG_INV,
             AVG_BACK, AVG_INV - AVG_BACK, K * D / Q,
             H * AVG_INV, P_RATE * AVG_BACK, TOTAL]
expected += [Q0, Q0 / D * 365, D / Q0, K * D / Q0, TOTAL0,
             TOTAL0 - TOTAL,
             100 * (TOTAL0 - TOTAL) / TOTAL0]
expected += [d_day, d_day * L_DAYS, r_point, r_point / d_day]
for row in curve_rows:
    expected += list(row)
for row in p_rows:
    expected += list(row)
for row in h_rows:
    expected += list(row)
for row in d_rows:
    expected += list(row)
expected += [QC, SC, QC - SC, CC, CC - TOTAL,
             100 * (CC - TOTAL) / TOTAL, (QC - SC) / QC]
expected += [QF, SF, QF - SF, CF, CF - TOTAL,
             100 * (CF - TOTAL) / TOTAL, (QF - SF) / QF]
expected += [RHO, QE, SE, IE, QE / D * 365, QE / P_PROD * 365,
             D / QE, AVG_INV_E, AVG_BACK_E, K * D / QE,
             H * AVG_INV_E, P_RATE * AVG_BACK_E, TOTAL_E]
expected += [QE0, TOTAL_E0, TOTAL_E0 - TOTAL_E,
             100 * (TOTAL_E0 - TOTAL_E) / TOTAL_E0]
qr, sr = round(Q), round(S)
expected += [qr, sr, cost(qr, sr), cost(qr, sr) - TOTAL]
check(0.0 <= cost(qr, sr) - TOTAL < 0.01,
      "integer rounding penalty not negligible")

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for i, (got, want) in enumerate(zip(v, expected)):
    check(close(got, want),
          f"value {i}: printed {got} != expected {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print("  " + f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value "
      f"checked (all optima re-found by scipy numerical "
      f"optimisation -- Nelder-Mead, bounded 1-D, SLSQP "
      f"for the two constrained policies -- average "
      f"inventory/backorder by dense trajectory "
      f"integration for both EOQ and EPQ cycles, "
      f"exhaustive 2-unit grid search over (Q,S), "
      f"structural identities, two mr.run_source runs "
      f"identical).")
print(f"Base: Q {Q:.4f}, S {S:.4f}, Imax {IMAX:.4f}, "
      f"cycle {Q / D * 365:.4f} d, fill {IMAX / Q:.4f}, "
      f"cost {TOTAL:.4f} vs no-shortage EOQ Q {Q0:.4f} "
      f"cost {TOTAL0:.4f} (saving "
      f"{100 * (TOTAL0 - TOTAL) / TOTAL0:.4f}%).")
print(f"Reorder point r {r_point:.4f} at L {L_DAYS:.0f} d; "
      f"cap S<={S_CAP:.0f}: Q {QC:.4f} cost {CC:.4f}; "
      f"fill>={FILL_TARGET}: Q {QF:.4f} S {SF:.4f} "
      f"cost {CF:.4f}.")
print(f"EPQ: rho {RHO:.4f}, Q {QE:.4f}, S {SE:.4f}, "
      f"Imax {IE:.4f}, cost {TOTAL_E:.4f} vs no-shortage "
      f"EPQ cost {TOTAL_E0:.4f} (saving "
      f"{100 * (TOTAL_E0 - TOTAL_E) / TOTAL_E0:.4f}%).")
print(f"Grid argmin ({gq:.0f}, {gs:.0f}) cost "
      f"{float(grid_cost.min()):.4f}; trajectory "
      f"averages base ({avg_inv_int:.4f}, "
      f"{avg_back_int:.4f}), EPQ ({avg_inv_e_int:.4f}, "
      f"{avg_back_e_int:.4f}).")
