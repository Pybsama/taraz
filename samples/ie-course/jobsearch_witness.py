#!/usr/bin/env python3
"""Independent witness for jobsearch.m
(McCall job search after McCall 1970 and
Mortensen 1970: reservation wage, naive
threshold losses, patience/arrival/
benefit sensitivity, distribution-shape
misspecification, finite horizon, and
job destruction).

Four routes, none sharing the script's
closed forms or its bisection.  (1)
Value iteration of the Bellman operator
itself, with adaptive quadrature
(scipy.integrate.quad) for
E[max(W(w), U)] at every step, until
the contraction settles -- the
reservation wage falls out of U, it is
not solved for.  (2) brentq on the
integral equation r = b + C*E[(w-r)+]
with the expectation itself a quad
integral, for every sweep row
(uniform, exponential, separation).
(3) Threshold policy values from quad
integrals of S(t) = E[w 1{w>t}] and
F(t), plus scipy.optimize minimisation
over t confirming the optimum sits at
r rather than assuming it.  (4) Seeded
Monte Carlo simulation of whole search
spells -- optimal, accept-first,
above-mean, both misspecifications,
exponential world, and the finite-
horizon deadline schedule -- checked
against the printed expectations within
Monte Carlo error.

Run from the repository root:
  python3 samples/ie-course/jobsearch_witness.py
"""

import sys
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq, minimize_scalar

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "jobsearch.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


beta, lam, b, A = 0.95, 0.5, 40.0, 100.0


# --- quadrature primitives, no closed
# forms: pdfs only ---
def pdf_unif(w, cap):
    return 1.0 / cap if 0.0 <= w <= cap else 0.0


def pdf_exp(w, mu):
    return np.exp(-w / mu) / mu if w >= 0 else 0.0


def tail_gain_unif(r, cap):
    # E[(w-r)+] by quadrature
    if r >= cap:
        return 0.0
    return quad(lambda w: (w - r) / cap, r, cap)[0]


def tail_gain_exp(r, mu):
    return quad(lambda w: (w - r) * pdf_exp(w, mu),
                r, np.inf)[0]


def res_unif(bb, ll, bv, cap):
    C = bb * ll / (1 - bb)
    return brentq(
        lambda r: bv + C * tail_gain_unif(r, cap) - r,
        0.0, cap, xtol=1e-13)


def res_exp(bb, ll, bv, mu):
    C = bb * ll / (1 - bb)
    return brentq(
        lambda r: bv + C * tail_gain_exp(r, mu) - r,
        0.0, 40 * mu, xtol=1e-13)


def res_sep(bb, ll, bv, cap, d):
    C = bb * ll / (1 - bb * (1 - d))
    return brentq(
        lambda r: bv + C * tail_gain_unif(r, cap) - r,
        0.0, cap, xtol=1e-13)


def pol_unif(t, bb, ll, bv, cap):
    # S(t), F(t) by quadrature
    if t >= cap:
        S, F = 0.0, 1.0
    else:
        S = quad(lambda w: w / cap, t, cap)[0]
        F = quad(lambda w: 1.0 / cap, 0, t)[0]
    return ((bv + bb * ll / (1 - bb) * S)
            / (1 - bb * (1 - ll + ll * F)))


def pol_exp(t, bb, ll, bv, mu):
    S = quad(lambda w: w * pdf_exp(w, mu), t, np.inf)[0]
    F = quad(lambda w: pdf_exp(w, mu), 0, t)[0]
    return ((bv + bb * ll / (1 - bb) * S)
            / (1 - bb * (1 - ll + ll * F)))


def surv_unif(t, cap):
    if t >= cap:
        return 0.0
    return quad(lambda w: 1.0 / cap, t, cap)[0]


def surv_exp(t, mu):
    return quad(lambda w: pdf_exp(w, mu), t, np.inf)[0]


def eacc_unif(t, cap):
    S = quad(lambda w: w / cap, t, cap)[0]
    return S / surv_unif(t, cap)


def eacc_exp(t, mu):
    S = quad(lambda w: w * pdf_exp(w, mu), t, np.inf)[0]
    return S / surv_exp(t, mu)


# --- route 1: value iteration of the
# Bellman operator, quadrature inside ---
U_vi = 0.0
for _ in range(3000):
    emax = quad(
        lambda w: max(w / (1 - beta), U_vi) / A,
        0, A)[0]
    U_new = b + beta * ((1 - lam) * U_vi
                        + lam * emax)
    if abs(U_new - U_vi) < 1e-13:
        U_vi = U_new
        break
    U_vi = U_new
r_vi = (1 - beta) * U_vi

r = res_unif(beta, lam, b, A)
U = r / (1 - beta)
check(close(r_vi, r, 1e-9),
      f"value iteration r {r_vi} != brentq {r}")
check(close(U_vi, U, 1e-9),
      f"value iteration U {U_vi} != {U}")
# threshold optimum found, not assumed
res = minimize_scalar(
    lambda t: -pol_unif(t, beta, lam, b, A),
    bounds=(0, A), method="bounded",
    options={"xatol": 1e-10})
check(close(res.x, r, 1e-6),
      f"optimal threshold {res.x} != r {r}")
check(close(-res.fun, U, 1e-9),
      "optimal threshold value != U")

exp = [beta, lam, b, A]

# --- headline ---
pacc = surv_unif(r, A)
haz = lam * pacc
exp += [r, U, pacc, haz, 1 / haz,
        eacc_unif(r, A),
        np.log(0.5) / np.log(1 - haz),
        (1 - haz) ** 10, (1 - haz) ** 20,
        b / (1 - beta * (1 - haz))]

# --- threshold sweep ---
for i in range(20):
    t = 5.0 * i
    V = pol_unif(t, beta, lam, b, A)
    hz = lam * surv_unif(t, A)
    exp += [t, V, 100 * (U - V) / U, hz,
            1 / hz, eacc_unif(t, A)]

# --- parameter sweeps ---
for bb in [0.8, 0.9, 0.95, 0.98, 0.99, 0.995]:
    rr = res_unif(bb, lam, b, A)
    hz = lam * surv_unif(rr, A)
    exp += [bb, rr, rr / (1 - bb), hz, 1 / hz,
            eacc_unif(rr, A)]
for ll in [0.05, 0.1, 0.25, 0.5, 0.75, 1.0]:
    rr = res_unif(beta, ll, b, A)
    hz = ll * surv_unif(rr, A)
    exp += [ll, rr, rr / (1 - beta), hz, 1 / hz,
            eacc_unif(rr, A)]
for bv in [0, 20, 40, 60, 80, 90]:
    rr = res_unif(beta, lam, float(bv), A)
    hz = lam * surv_unif(rr, A)
    exp += [float(bv), rr, rr / (1 - beta), hz,
            1 / hz, eacc_unif(rr, A)]

# --- distribution shape ---
for mu in [25.0, 50.0, 75.0, 100.0]:
    re = res_exp(beta, lam, b, mu)
    hze = lam * surv_exp(re, mu)
    ru = res_unif(beta, lam, b, 2 * mu)
    hzu = lam * surv_unif(ru, 2 * mu)
    exp += [mu, re, re / (1 - beta), 1 / hze,
            eacc_exp(re, mu), ru, ru / (1 - beta),
            1 / hzu, eacc_unif(ru, 2 * mu)]

# --- finite horizon DP, quadrature ---
Uvals = [0.0]
for k in range(1, 201):
    rk = (1 - beta) * Uvals[k - 1]
    emax = quad(lambda w: max(w, rk) / A, 0, A)[0]
    Uvals.append(b + beta * (1 - lam) * Uvals[k - 1]
                 + beta * lam * emax / (1 - beta))
for k in [1, 2, 3, 4, 5, 7, 10, 15, 20, 30, 50,
          100, 200]:
    rk = (1 - beta) * Uvals[k - 1]
    exp += [float(k), rk, Uvals[k],
            surv_unif(rk, A)]
check(close(Uvals[200], U, 1e-9),
      "finite-horizon U_200 != stationary U")

# --- job destruction ---
for d in [0.0, 0.01, 0.02, 0.05, 0.1, 0.2]:
    rr = res_sep(beta, lam, b, A, d)
    hz = lam * surv_unif(rr, A)
    exp += [d, rr, rr / (1 - beta), hz, 1 / hz,
            eacc_unif(rr, A),
            1 / (1 - beta * (1 - d))]
# separation confirmed by value iteration
# on the joint (U, W) system at delta=0.05
d = 0.05
U_s = 0.0
for _ in range(3000):
    emax = quad(
        lambda w: max(
            (w + beta * d * U_s)
            / (1 - beta * (1 - d)), U_s) / A,
        0, A)[0]
    U_new = b + beta * ((1 - lam) * U_s
                        + lam * emax)
    if abs(U_new - U_s) < 1e-13:
        U_s = U_new
        break
    U_s = U_new
check(close((1 - beta) * U_s,
            res_sep(beta, lam, b, A, d), 1e-9),
      "separation value iteration mismatch")

# --- misspecification ---
mu = 50.0
rU = r
rE = res_exp(beta, lam, b, mu)
UE = rE / (1 - beta)
rows = [
    (rU, pol_unif(rU, beta, lam, b, A), U,
     lam * surv_unif(rU, A)),
    (rE, pol_exp(rE, beta, lam, b, mu), UE,
     lam * surv_exp(rE, mu)),
    (rU, pol_exp(rU, beta, lam, b, mu), UE,
     lam * surv_exp(rU, mu)),
    (rE, pol_unif(rE, beta, lam, b, A), U,
     lam * surv_unif(rE, A)),
]
for r_used, V_true, V_opt, hz in rows:
    exp += [r_used, V_true, V_opt,
            100 * (V_opt - V_true) / V_opt, hz,
            1 - (1 - hz) ** 52]
check(rE > A, "exponential r should exceed A")
check(close(pol_unif(rE, beta, lam, b, A),
            b / (1 - beta), 1e-12),
      "never-accept value != b/(1-beta)")

# --- naive rules ---
for t in [0.0, 40.0, 50.0, 90.0]:
    V = pol_unif(t, beta, lam, b, A)
    hz = lam * surv_unif(t, A)
    exp += [t, V, 100 * (U - V) / U, 1 / hz,
            eacc_unif(t, A)]

# --- flags, recomputed ---
exp += [
    1.0 if abs(pol_unif(r, beta, lam, b, A) - U)
    < 1e-6 * U else 0.0,
    1.0 if b < r < A else 0.0,
    1.0 if pol_unif(70, beta, lam, b, A)
    > pol_unif(60, beta, lam, b, A)
    and pol_unif(70, beta, lam, b, A)
    > pol_unif(80, beta, lam, b, A) else 0.0,
    1.0 if res_unif(beta, lam, 90.0, A)
    > res_unif(beta, lam, 0.0, A) else 0.0,
    1.0 if abs((1 - beta) * Uvals[199] - r)
    < 1e-4 else 0.0,
    1.0 if rE > A else 0.0,
    1.0 if res_sep(beta, lam, b, A, 0.2)
    < res_sep(beta, lam, b, A, 0.0) else 0.0,
    1.0 if res_unif(beta, 1.0, b, A)
    > res_unif(beta, 0.1, b, A) else 0.0,
]

# --- Monte Carlo: whole search spells ---
rng = np.random.default_rng(20261228)
M = 200000


def simulate(threshold, dist="unif", mu_=50.0,
             horizon=None):
    """Returns duration (periods incl. the
    accepting one, horizon+1 if never),
    accepted wage (nan if never), and
    discounted payoff.  threshold is a
    scalar, or a list indexed by periods
    remaining for the finite horizon."""
    payoff = np.zeros(M)
    duration = np.full(M, -1)
    accepted = np.full(M, np.nan)
    active = np.ones(M, dtype=bool)
    t = 0
    cap = horizon if horizon else 500
    while active.any() and t < cap:
        payoff[active] += (beta ** t) * b
        idx = np.where(active)[0]
        arrives = rng.random(len(idx)) < lam
        if dist == "unif":
            wages = rng.uniform(0, A, len(idx))
        else:
            wages = rng.exponential(mu_, len(idx))
        if horizon and isinstance(threshold, list):
            thr = threshold[horizon - t]
        else:
            thr = threshold
        take = arrives & (wages >= thr)
        hit = idx[take]
        payoff[hit] += (beta ** (t + 1)
                        * wages[take] / (1 - beta))
        duration[hit] = t + 1
        accepted[hit] = wages[take]
        active[hit] = False
        t += 1
    duration[duration < 0] = cap + 1
    return duration, accepted, payoff


def mc_check(sample, want, label):
    sample = np.asarray(sample, dtype=float)
    sample = sample[~np.isnan(sample)]
    se = sample.std(ddof=1) / np.sqrt(len(sample))
    check(abs(sample.mean() - want) < 5 * se + 1e-9,
          f"MC {label}: {sample.mean():.4f} vs "
          f"{want:.4f} (se {se:.4f})")


dur, acc, pay = simulate(r)
mc_check(dur, 1 / haz, "optimal duration")
mc_check(acc, eacc_unif(r, A), "optimal wage")
mc_check(pay, U, "optimal payoff")
mc_check((dur > 10).astype(float),
         (1 - haz) ** 10, "P(searching after 10)")

dur, acc, pay = simulate(0.0)
mc_check(dur, 1 / lam, "accept-first duration")
mc_check(acc, A / 2, "accept-first wage")
mc_check(pay, pol_unif(0, beta, lam, b, A),
         "accept-first payoff")

dur, acc, pay = simulate(50.0)
mc_check(pay, pol_unif(50, beta, lam, b, A),
         "above-mean payoff")
mc_check(dur, 4.0, "above-mean duration")

# exponential world, its own optimum and
# the uniform-assumed threshold
dur, acc, pay = simulate(rE, dist="exp")
mc_check(pay, UE, "exp-world optimal payoff")
mc_check(dur, 1 / (lam * surv_exp(rE, mu)),
         "exp-world duration")
dur, acc, pay = simulate(rU, dist="exp")
mc_check(pay, pol_exp(rU, beta, lam, b, mu),
         "uniform-assumed in exp world")

# exponential-assumed in uniform world:
# never accepts, payoff is benefits only
dur, acc, pay = simulate(rE, horizon=52)
check(np.isnan(acc).all(),
      "exp-assumed threshold accepted in "
      "uniform world")
mc_check(pay, b * (1 - beta ** 52) / (1 - beta),
         "never-accept 52-period payoff")

# finite horizon k=20, deadline schedule
sched = [0.0] * 21
for kk in range(1, 21):
    sched[kk] = (1 - beta) * Uvals[kk - 1]
dur, acc, pay = simulate(sched, horizon=20)
mc_check(pay, Uvals[20], "finite-horizon payoff")
p_never = 1.0
for kk in range(20, 0, -1):
    p_never *= 1 - lam * surv_unif(sched[kk], A)
mc_check((dur > 20).astype(float), p_never,
         "finite-horizon never-accept prob")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp),
      f"printed {len(vals)}, expected {len(exp)}")
for i, want in enumerate(exp):
    check(close(vals[i], float(want)),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (jobsearch: "
      f"r={r:.2f} U={U:.2f} duration={1 / haz:.2f} "
      f"E[accepted]={eacc_unif(r, A):.2f}; "
      f"accept-first {pol_unif(0, beta, lam, b, A):.2f} "
      f"({100 * (U - pol_unif(0, beta, lam, b, A)) / U:.2f}% loss), "
      f"above-mean {pol_unif(50, beta, lam, b, A):.2f}; "
      f"exp r={rE:.2f} > A={A:.0f} so exp-assumed in "
      f"uniform world never accepts, value "
      f"{b / (1 - beta):.2f} "
      f"({100 * (U - b / (1 - beta)) / U:.2f}% loss), "
      f"reverse loss "
      f"{100 * (UE - pol_exp(rU, beta, lam, b, mu)) / UE:.2f}%; "
      f"finite-horizon r_1=0 r_10="
      f"{(1 - beta) * Uvals[9]:.2f} r_20="
      f"{(1 - beta) * Uvals[19]:.2f}; "
      f"separation delta=0.2 r="
      f"{res_sep(beta, lam, b, A, 0.2):.2f}; "
      f"{len(vals)} printed numbers)")
