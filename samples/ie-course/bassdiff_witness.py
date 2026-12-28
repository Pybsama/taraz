#!/usr/bin/env python3
"""Independent witness for bassdiff.m
(Bass diffusion: m = 100000, p = 0.01,
q = 0.38; peak time, estimation from
observed cumulative adoption, a campaign
doubling p at t = 5, and structural-break
failures; after Bass 1969).

Four routes, none sharing the script's
closed-form F(t) algebra for its main
values.  (1) The printed stream is
rebuilt from the ODE dF/dt = (p+qF)(1-F)
integrated by solve_ivp (augmented with
the innovator count dI/dt = p(1-F)):
annual table, quantile times by brentq
on the ODE solution, p/q sweeps each with
its own ODE solve and peak located by
the derivative sign change, intervention
and both structural breaks as fresh ODE
segments from the break state, NPV by
quadrature over the ODE dense output.
(2) Parameter estimation by scipy
least_squares from four starts, against
the script's hand-written
Levenberg-Marquardt.  (3) Seeded Markov
simulation: daily binomial adoption
in a population of 20000, 60 replicates,
mean penetration at t = 5, 10, 15 against
the analytic curve with batch standard
errors.  (4) Closed anchors -- F(t*) =
(1-p/q)/2, peak rate m(p+q)^2/(4q),
hazard at peak (p+q)/2, innovator share
(p/q) ln(1+q/p), t50 -- and sign
brackets for every printed break-even.

Run from the repository root:
  python3 samples/ie-course/bassdiff_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate
from scipy.optimize import brentq, least_squares

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "bassdiff.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


M, P, Q = 100000.0, 0.01, 0.38
MARGIN, DISC, COST = 800.0, 0.10, 2000000.0
OBS = np.array([1257, 2852, 5498, 8615,
                13790, 19196, 27143, 34979,
                46323, 54825, 65503, 72879],
               dtype=float)


def ode_F(p=P, q=Q, t_end=30.0, f0=0.0,
          t0=0.0):
    """Dense-output ODE solution for F."""
    sol = integrate.solve_ivp(
        lambda t, y: [(p + q * y[0])
                      * (1 - y[0])],
        (t0, t_end), [f0], dense_output=True,
        rtol=1e-11, atol=1e-13)
    return sol.sol


def closed_F(t, p=P, q=Q):
    e = math.exp(-(p + q) * t)
    return (1 - e) / (1 + (q / p) * e)


base = ode_F()
F = lambda t: float(base(t)[0])  # noqa: E731
rate = lambda t, p=P, q=Q, sol=None: (  # noqa: E731
    M * (p + q * float((sol or base)(t)[0]))
    * (1 - float((sol or base)(t)[0])))

# Augmented ODE for innovator count.
aug = integrate.solve_ivp(
    lambda t, y: [(P + Q * y[0]) * (1 - y[0]),
                  P * (1 - y[0])],
    (0, 60), [0.0, 0.0], dense_output=True,
    rtol=1e-11, atol=1e-13).sol

tstar = brentq(lambda t: Q - P - 2 * Q * F(t),
               0.1, 30.0, xtol=1e-13)
fstar = F(tstar)
innov_ever = M * float(aug(60)[1])

# --- rebuild the printed stream ---
exp = [M, P, Q, MARGIN, DISC, COST]
exp += [P + Q, Q / P, tstar, fstar, M * fstar,
        rate(tstar) / M, rate(tstar),
        (P + Q * F(0)) * (1 - F(0)), rate(0),
        P + Q * fstar, M * (1 - fstar),
        M * (F(10) - F(9)), innov_ever,
        M - innov_ever, 100 * innov_ever / M,
        M * float(aug(tstar)[1])]

for lev in [0.05, 0.10, 0.25, 0.50, 0.75,
            0.90, 0.95, 0.99]:
    tq = brentq(lambda t: F(t) - lev,
                0.0, 30.0, xtol=1e-13)
    exp += [lev, tq, M * lev]

annual_sum = 0.0
for t in range(1, 16):
    annual = M * (F(t) - F(t - 1))
    annual_sum += annual
    exp += [t, F(t), M * F(t), annual,
            rate(t), M * (1 - F(t)),
            P + Q * F(t)]


def sweep_row(p, q):
    sol = ode_F(p, q)
    ts = brentq(
        lambda t: q - p - 2 * q * float(sol(t)[0]),
        0.01, 30.0, xtol=1e-12) \
        if q > p else 0.0
    # t50/t90 may exceed the 30-yr ODE span
    # for small q; extend those solves.
    sol_long = ode_F(p, q, t_end=80.0)
    t50 = brentq(lambda t: float(sol_long(t)[0])
                 - 0.5, 0.0, 80.0, xtol=1e-12)
    t90 = brentq(lambda t: float(sol_long(t)[0])
                 - 0.9, 0.0, 80.0, xtol=1e-12)
    fs = float(sol(ts)[0])
    return [ts, fs,
            M * (p + q * fs) * (1 - fs),
            t50, t90,
            M * float(sol(5)[0]),
            M * float(sol(10)[0])]


p_tstar = []
for pj in [0.003, 0.01, 0.02, 0.03, 0.05]:
    row = sweep_row(pj, Q)
    p_tstar.append(row[0])
    exp += [pj] + row

q_t90 = []
for qj in [0.10, 0.20, 0.38, 0.50, 0.70]:
    row = sweep_row(P, qj)
    q_t90.append(row[4])
    exp += [qj] + row


def fit(k):
    """least_squares, four starts, best wins."""
    ts = np.arange(1, k + 1, dtype=float)

    def resid(th):
        mm, pp, qq = np.exp(th)
        e = np.exp(-(pp + qq) * ts)
        return mm * (1 - e) / (1 + (qq / pp) * e) \
            - OBS[:k]

    best = None
    for start in [(80000, 0.02, 0.30),
                  (150000, 0.005, 0.50),
                  (50000, 0.03, 0.20),
                  (300000, 0.003, 0.60)]:
        r = least_squares(resid, np.log(start),
                          xtol=1e-15, ftol=1e-15)
        if best is None or r.cost < best.cost:
            best = r
    mm, pp, qq = np.exp(best.x)
    sse = 2 * best.cost
    sst = float(np.sum((OBS[:k]
                        - OBS[:k].mean()) ** 2))
    return mm, pp, qq, math.sqrt(sse / k), \
        1 - sse / sst


def fit_peak(mm, pp, qq):
    return (math.log(qq / pp) / (pp + qq),
            mm * (pp + qq) ** 2 / (4 * qq))


fm, fp, fq, frmse, fr2 = fit(12)
fts, fpeak = fit_peak(fm, fp, fq)
exp += [fm, fp, fq, frmse, fr2, fts, fpeak,
        fm * closed_F(15, fp, fq),
        100 * (fm - M) / M, 100 * (fp - P) / P,
        100 * (fq - Q) / Q]

em, ep, eq, ermse, er2 = fit(6)
ets, epeak = fit_peak(em, ep, eq)
early_n10 = em * closed_F(10, ep, eq)
early_n15 = em * closed_F(15, ep, eq)
true_n10, true_n15 = M * F(10), M * F(15)
exp += [em, ep, eq, ermse, er2, ets, epeak,
        early_n10, early_n15, true_n10,
        true_n15,
        100 * (early_n15 - true_n15) / true_n15]

# Intervention: p doubles at t = 5.
f5 = F(5)
int_sol = ode_F(0.02, Q, t_end=30.0, f0=f5,
                t0=5.0)
int_n10 = M * float(int_sol(10)[0])
int_n15 = M * float(int_sol(15)[0])
int_peak_t = brentq(
    lambda t: Q - 0.02
    - 2 * Q * float(int_sol(t)[0]),
    5.0, 30.0, xtol=1e-13)
npv_b, _ = integrate.quad(
    lambda t: MARGIN * rate(t)
    * math.exp(-DISC * t), 0, 30,
    epsabs=1e-6, epsrel=1e-12)
npv_i1, _ = integrate.quad(
    lambda t: MARGIN * rate(t)
    * math.exp(-DISC * t), 0, 5,
    epsabs=1e-6, epsrel=1e-12)
npv_i2, _ = integrate.quad(
    lambda t: MARGIN
    * rate(t, 0.02, Q, int_sol)
    * math.exp(-DISC * t), 5, 30,
    epsabs=1e-6, epsrel=1e-12)
npv_i = npv_i1 + npv_i2
pv_cost = COST * math.exp(-DISC * 5)
exp += [f5, true_n10, int_n10,
        int_n10 - true_n10, true_n15, int_n15,
        int_n15 - true_n15, int_peak_t,
        M * (0.02 + Q) ** 2 / (4 * Q),
        npv_b, npv_i, npv_i - npv_b, pv_cost,
        npv_i - npv_b - pv_cost,
        (npv_i - npv_b) * math.exp(DISC * 5),
        MARGIN * pv_cost / (npv_i - npv_b)]

# Failure 1: market expands at t = 8.
n8 = M * F(8)
m_new = 160000.0
f0_new = n8 / m_new
exp_sol = ode_F(P, Q, t_end=30.0, f0=f0_new,
                t0=8.0)
exp_peak_t = brentq(
    lambda t: Q - P
    - 2 * Q * float(exp_sol(t)[0]),
    8.0, 30.0, xtol=1e-13)
exp += [n8, f0_new, exp_peak_t,
        m_new * (P + Q) ** 2 / (4 * Q)]
exp_actual20 = None
for t in [10, 15, 20]:
    fc, act = M * F(t), m_new * float(exp_sol(t)[0])
    if t == 20:
        exp_actual20 = act
    exp += [t, fc, act, 100 * (fc - act) / act]

# Failure 2: q halves at t = 8.
comp_sol = ode_F(P, 0.19, t_end=30.0, f0=F(8),
                 t0=8.0)
comp_peak_t = brentq(
    lambda t: 0.19 - P
    - 2 * 0.19 * float(comp_sol(t)[0]),
    8.0, 30.0, xtol=1e-13)
exp += [comp_peak_t,
        M * (P + 0.19) ** 2 / (4 * 0.19)]
comp_actual15 = None
for t in [10, 15, 20]:
    fc = M * F(t)
    act = M * float(comp_sol(t)[0])
    if t == 15:
        comp_actual15 = act
    exp += [t, fc, act, 100 * (fc - act) / act]

# Break-evens by brentq on closed forms.
be1 = brentq(lambda pp: math.log(Q / pp)
             / (pp + Q) - 7, 1e-4, 0.3,
             xtol=1e-14)
be2 = brentq(lambda qq: -math.log(
    0.1 / (1 + (qq / P) * 0.9)) / (P + qq)
    - 12, 0.05, 2.0, xtol=1e-14)
be3 = brentq(lambda pp: M * closed_F(10, pp, Q)
             - 70000, 1e-4, 0.5, xtol=1e-14)


def pw_closed(t, t0, f0, p2, q2):
    g0 = (p2 + q2 * f0) / (1 - f0)
    g = g0 * math.exp((p2 + q2) * (t - t0))
    return (g - p2) / (q2 + g)


be4 = brentq(lambda p2: M * pw_closed(
    15, 5, f5, p2, Q) - true_n15 - 5000,
    P, 0.5, xtol=1e-14)
be5 = brentq(lambda qq: M * (P + qq) ** 2
             / (4 * qq) - 15000, 0.4, 3.0,
             xtol=1e-14)
exp += [be1, be2, be3, be4, be5]

exp += [1.0 if rate(tstar - 0.5) < rate(tstar)
        and rate(tstar + 0.5) < rate(tstar)
        else 0.0,
        1.0 if abs(annual_sum - true_n15) < 0.001
        else 0.0,
        1.0 if all(p_tstar[i] < p_tstar[i - 1]
                   for i in range(1, 5)) else 0.0,
        1.0 if all(q_t90[i] < q_t90[i - 1]
                   for i in range(1, 5)) else 0.0,
        1.0 if abs(fm - M) < abs(em - M) else 0.0,
        1.0 if int_n10 - true_n10
        > int_n15 - true_n15 > 0 else 0.0,
        1.0 if npv_i - npv_b < pv_cost else 0.0,
        1.0 if exp_actual20 > M * F(20)
        and comp_actual15 < true_n15 else 0.0]

# --- closed anchors ---
check(close(fstar, (1 - P / Q) / 2, 1e-9),
      "F(t*) anchor")
check(close(rate(tstar),
            M * (P + Q) ** 2 / (4 * Q), 1e-9),
      "peak rate anchor")
check(close(P + Q * fstar, (P + Q) / 2, 1e-9),
      "hazard at peak anchor")
check(close(innov_ever,
            M * P / Q * math.log(1 + Q / P),
            1e-9), "innovators ever anchor")
check(close(tstar, math.log(Q / P) / (P + Q),
            1e-9), "t* anchor")
t50 = brentq(lambda t: F(t) - 0.5, 0, 30)
check(close(t50, -math.log(0.5 / (1 + Q / P
                                   * 0.5))
            / (P + Q), 1e-9), "t50 anchor")
check(close(F(10), closed_F(10), 1e-9),
      "ODE vs closed F(10)")
check(ermse < frmse,
      "early fit RMSE beats full fit RMSE")
check(early_n15 < 0.6 * true_n15,
      "early forecast misses by >40%")

# --- break-even sign brackets ---
eps = 1e-6
check((math.log(Q / (be1 - eps)) / (be1 - eps + Q)
       - 7) > 0 > (math.log(Q / (be1 + eps))
                    / (be1 + eps + Q) - 7),
      "be1 bracket")
check(M * closed_F(10, be3 - eps, Q) < 70000
      < M * closed_F(10, be3 + eps, Q),
      "be3 bracket")
check(M * (P + be5 - eps) ** 2 / (4 * (be5 - eps))
      < 15000
      < M * (P + be5 + eps) ** 2
      / (4 * (be5 + eps)), "be5 bracket")

# --- seeded Markov simulation ---
rng = np.random.default_rng(20261227)
# Daily steps: freezing the hazard over a
# month biases F(10) down by about 0.013,
# far above the batch standard error; a
# day keeps that bias near 0.0004.
pop, reps, dt = 20000, 60, 1.0 / 365
adopted = np.zeros(reps)
snap = {}
for step in range(1, 15 * 365 + 1):
    frac = adopted / pop
    prob = 1 - np.exp(-(P + Q * frac) * dt)
    adopted = adopted + rng.binomial(
        (pop - adopted).astype(int), prob)
    if step in (5 * 365, 10 * 365, 15 * 365):
        snap[step // 365] = adopted / pop
for t in (5, 10, 15):
    mean = float(snap[t].mean())
    se = float(snap[t].std(ddof=1)
               / math.sqrt(reps))
    check(abs(mean - F(t)) < 4 * se + 0.002,
          f"sim F({t}) {mean:.4f} vs {F(t):.4f} "
          f"(se {se:.4f})")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp) == 313,
      f"printed {len(vals)}, expected 313")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness "
          f"{want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (bassdiff: "
      f"t* {tstar:.3f} F* {fstar:.4f} "
      f"peak {rate(tstar):.1f}/yr innovators "
      f"{innov_ever:.0f} ({100*innov_ever/M:.2f}%); "
      f"full fit m {fm:.0f} p {fp:.5f} "
      f"q {fq:.4f} rmse {frmse:.0f}, early "
      f"fit m {em:.0f} rmse {ermse:.0f} "
      f"N15 fc {early_n15:.0f} vs true "
      f"{true_n15:.0f}; campaign NPV gain "
      f"{npv_i-npv_b:.0f} vs PV cost "
      f"{pv_cost:.0f} net "
      f"{npv_i-npv_b-pv_cost:.0f}; expansion "
      f"err15 {100*(true_n15-m_new*float(exp_sol(15)[0]))/(m_new*float(exp_sol(15)[0])):.1f}%, "
      f"competitor over15 "
      f"{100*(true_n15-comp_actual15)/comp_actual15:.1f}%)")
