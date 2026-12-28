#!/usr/bin/env python3
"""Independent witness for survival.m
(Kaplan-Meier, log-rank and Cox
proportional hazards on 60 machines,
30 per supplier, 45 failures and 15
right-censored by 36 months; warranty
value of supplier B; crossing-hazard
failure; after Kaplan-Meier 1958 and
Cox 1972).

Four routes, none sharing the script's
hand-written Newton solver or its
loop algebra.  (1) The printed stream
is rebuilt from the raw data with
numpy counting-process formulas for
Kaplan-Meier/Greenwood/log-log
intervals, RMST as a step integral,
and the log-rank statistic from
hypergeometric moments at each event
time.  (2) Cox coefficients by scipy
BFGS minimisation of the negative
Breslow partial log-likelihood, with
standard errors from the observed
information, against the script's Newton
iterations; Breslow baseline,
profiles, Schoenfeld correlations and
early/late landmark fits likewise.
(3) Seeded simulation from the known
generating law (Weibull shape 1.6,
scale 26, true log hazard ratios
-0.65/0.85/0.45): 6000 machines refit
by Cox must recover the truth, and a
reference-profile Kaplan-Meier curve
must track the true survival; plus a
5000-fold label permutation of the
log-rank statistic.  (4) The crossing-
hazard failure by closed-form Weibull
survival/hazard, quadrature RMST and
brentq crossings, with sign brackets
for every printed break-even.

Run from the repository root:
  python3 samples/ie-course/survival_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate, stats
from scipy.optimize import brentq, minimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "survival.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


T = np.array([10.9, 14, 5.5, 23.1, 18, 30.2, 36, 15.4, 12.8, 26.7, 19.8, 36, 26.3, 10.3, 10.3, 24.6, 36, 8.7, 14.4, 16.1, 20.8, 14.2, 4.2, 27.2, 17.8, 16.4, 30.7, 23.5, 22.3, 2, 36, 36, 14, 5.9, 0.2, 32, 28.1, 6.3, 34.2, 22.1, 31, 10.7, 3.9, 17.9, 36, 33, 20.5, 13, 25.5, 21, 20.6, 33.2, 8.5, 36, 24.6, 19.6, 16.3, 26.9, 13.6, 26], dtype=float)
EV = np.array([1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0], dtype=float)
LOAD = np.array([0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 1, 0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0], dtype=float)
TEMP = np.array([0.39, -1.31, 0.05, -0.77, 0.61, -1.63, -0.73, 0.57, 0.93, -1.73, -0.4, 0.26, -0.49, 1.27, -0.95, 0.28, -0.84, 1.12, -0.02, -0.3, -1.37, 1.35, 0.6, 0.6, 0.91, 0.28, -0.51, -0.64, -0.64, 1.1, -1.17, -0.48, -0.26, 0.18, 0.46, -1, -1.38, 0, 0.97, 0.61, 0.17, -0.25, 0.23, -0.19, 0.65, -0.64, 0.11, -0.09, 0.43, 0.18, 2.04, 1.2, 1.2, -1.63, -0.27, -0.49, 0.43, -1.82, 0.94, 0.85], dtype=float)
GRP = np.array([0.0] * 30 + [1.0] * 30)
X = np.column_stack([GRP, LOAD, TEMP])
N = len(T)
COST, PREMIUM = 4500.0, 600.0
GRID = [0, 6, 12, 18, 24, 30, 36]
ETS = np.sort(np.unique(T[EV == 1]))


def km_row(g, tt):
    s, gsum = 1.0, 0.0
    for ti in ETS[ETS <= tt]:
        risk = np.sum((GRP == g) & (T >= ti))
        d = np.sum((GRP == g) & (T == ti)
                   & (EV == 1))
        if d > 0:
            s *= 1 - d / risk
            gsum += d / (risk * (risk - d))
    se = s * math.sqrt(gsum)
    if s >= 1:
        lo = hi = 1.0
    else:
        theta = math.log(-math.log(s))
        st = math.sqrt(gsum) / abs(math.log(s))
        lo = math.exp(-math.exp(
            theta + 1.959964 * st))
        hi = math.exp(-math.exp(
            theta - 1.959964 * st))
    risk_now = (np.sum(GRP == g) if tt == 0
                else np.sum((GRP == g)
                            & (T >= tt)))
    return [s, se, lo, hi, float(risk_now)]


def km_curve(g):
    s, out = 1.0, []
    for ti in ETS:
        risk = np.sum((GRP == g) & (T >= ti))
        d = np.sum((GRP == g) & (T == ti)
                   & (EV == 1))
        if d > 0:
            s *= 1 - d / risk
        out.append(s)
    return np.array(out)


def km_median(g):
    curve = km_curve(g)
    return float(ETS[np.argmax(curve <= 0.5)])


def rmst(g, tau):
    curve = km_curve(g)
    pts = [0.0] + [float(ti) for ti in ETS
                   if ti <= tau] + [float(tau)]
    svals = [1.0] + [float(curve[i])
                     for i, ti in enumerate(ETS)
                     if ti <= tau]
    return float(np.sum(np.array(svals)
                        * np.diff(pts)))


# --- rebuild the printed stream ---
exp = [N, 30, 30, EV.sum(), N - EV.sum(),
       36, 24, COST, PREMIUM]
kmA, kmB = {}, {}
for g_ in GRID:
    ra, rb = km_row(0, g_), km_row(1, g_)
    kmA[g_], kmB[g_] = ra, rb
    exp += [g_] + ra + rb + [rb[0] - ra[0]]

medA, medB = km_median(0), km_median(1)
rmA, rmB = rmst(0, 36), rmst(1, 36)
exp += [medA, medB, rmA, rmB, rmB - rmA,
        rmst(0, 24), rmst(1, 24)]
for g in (0, 1):
    exp += [np.sum((GRP == g) & (EV == 1)),
            np.sum((GRP == g) & (EV == 0))]
exp += [T[GRP == 0].mean(), T[GRP == 1].mean(),
        EV[GRP == 0].mean(), EV[GRP == 1].mean(),
        T[(GRP == 0) & (EV == 1)].mean(),
        T[(GRP == 1) & (EV == 1)].mean(),
        LOAD[GRP == 0].mean(),
        LOAD[GRP == 1].mean(),
        TEMP[GRP == 0].mean(),
        TEMP[GRP == 1].mean()]


def logrank(grp):
    oA = eA = oB = eB = var = 0.0
    for ti in ETS:
        n_all = np.sum(T >= ti)
        n_a = np.sum((grp == 0) & (T >= ti))
        d = np.sum((T == ti) & (EV == 1))
        d_a = np.sum((grp == 0) & (T == ti)
                     & (EV == 1))
        n_b = n_all - n_a
        oA += d_a
        oB += d - d_a
        eA += d * n_a / n_all
        eB += d * n_b / n_all
        if n_all > 1:
            var += (n_a * n_b * d * (n_all - d)
                    / (n_all ** 2 * (n_all - 1)))
    z = (oA - eA) / math.sqrt(var)
    return oA, eA, oB, eB, var, z


oA, eA, oB, eB, lr_var, lr_z = logrank(GRP)
lr_p = 2 * stats.norm.sf(abs(lr_z))
exp += [oA, eA, oB, eB, lr_var, lr_z,
        lr_z ** 2, lr_p]


def cox_fit(t, ev, x):
    """BFGS with analytic gradient on the
    Breslow partial log-likelihood; SEs
    from the observed information."""
    ets = np.sort(np.unique(t[ev == 1]))

    def nll_grad(b):
        xb = x @ b
        ll = 0.0
        grad = np.zeros(len(b))
        info = np.zeros((len(b), len(b)))
        for ti in ets:
            risk = t >= ti
            w = np.exp(xb[risk])
            xr = x[risk]
            d = np.sum((t == ti) & (ev == 1))
            ll += (xb[(t == ti) & (ev == 1)].sum()
                   - d * math.log(w.sum()))
            s1 = xr.T @ w
            s2 = xr.T @ (xr * w[:, None])
            grad += x[(t == ti)
                      & (ev == 1)].sum(0) \
                - d * s1 / w.sum()
            info += d * (s2 / w.sum()
                         - np.outer(s1, s1)
                         / w.sum() ** 2)
        return -ll, -grad, info

    r = minimize(lambda b: nll_grad(b)[:2],
                 np.zeros(x.shape[1]), jac=True,
                 method="BFGS",
                 options={"gtol": 1e-12})
    _, _, info = nll_grad(r.x)
    se = np.sqrt(np.diag(np.linalg.inv(info)))
    return r.x, se, -r.fun


beta, se, ll = cox_fit(T, EV, X)
ll0 = -sum(np.sum((T == ti) & (EV == 1))
           * math.log(np.sum(T >= ti))
           for ti in ETS)
lr_chi = 2 * (ll - ll0)
lr_p3 = stats.chi2.sf(lr_chi, 3)
exp += list(beta) + list(se) \
    + list(np.exp(beta)) \
    + list(np.exp(beta - 1.959964 * se)) \
    + list(np.exp(beta + 1.959964 * se)) \
    + list(beta / se) \
    + list(2 * stats.norm.sf(abs(beta / se)))
score = X @ beta
conc = comp = 0.0
for i in range(N):
    if EV[i] == 1:
        for j in range(N):
            if T[j] > T[i]:
                comp += 1
                conc += (1.0 if score[i] > score[j]
                         else 0.5 if score[i]
                         == score[j] else 0.0)
exp += [ll, ll0, lr_chi, lr_p3, -2 * ll + 6,
        conc / comp, comp, 10]


def base_haz(tt):
    return float(sum(
        np.sum((T == ti) & (EV == 1))
        / np.exp(score[T >= ti]).sum()
        for ti in ETS if ti <= tt))


for g_ in GRID:
    h0 = base_haz(g_)
    exp += [g_, h0, math.exp(-h0)]

prof_s24 = []
for pg, pl in [(0, 0), (0, 1), (1, 0), (1, 1)]:
    xb = beta[0] * pg + beta[1] * pl
    s12 = math.exp(-base_haz(12) * math.exp(xb))
    s24 = math.exp(-base_haz(24) * math.exp(xb))
    s36 = math.exp(-base_haz(36) * math.exp(xb))
    prof_s24.append(s24)
    med = next(float(ti) for ti in ETS
               if math.exp(-base_haz(ti)
                           * math.exp(xb)) <= 0.5)
    exp += [s12, s24, s36, med,
            100 * (1 - s24), COST * (1 - s24)]

# Schoenfeld correlations.
res, res_t = [], []
for i in range(N):
    if EV[i] == 1:
        w = np.exp(score[T >= T[i]])
        xm = (X[T >= T[i]] * w[:, None]).sum(0) \
            / w.sum()
        res.append(X[i] - xm)
        res_t.append(T[i])
res = np.array(res)
res_t = np.array(res_t)
exp += [float(np.corrcoef(res_t, res[:, k])[0, 1])
        for k in range(3)]

t_e = np.minimum(T, 12)
ev_e = ((EV == 1) & (T <= 12)).astype(float)
b_e, _, _ = cox_fit(t_e, ev_e, X)
exp += [b_e[0], math.exp(b_e[0]), ev_e.sum()]
late = T > 12
b_l, _, _ = cox_fit(T[late] - 12, EV[late],
                    X[late])
exp += [b_l[0], math.exp(b_l[0]),
        EV[late].sum(), float(late.sum())]

# Crossing-hazard failure.
kC, etaC, kD, etaD = 0.65, 55.0, 2.8, 34.0
sC = lambda x: math.exp(-(x / etaC) ** kC)  # noqa: E731
sD = lambda x: math.exp(-(x / etaD) ** kD)  # noqa: E731
hC = lambda x: (kC / etaC) * (x / etaC) ** (kC - 1)  # noqa: E731
hD = lambda x: (kD / etaD) * (x / etaD) ** (kD - 1)  # noqa: E731
exp += [kC, etaC, kD, etaD]
for tt in [6, 12, 18, 24, 30, 36, 48, 60]:
    exp += [tt, sC(tt), sD(tt), hC(tt), hD(tt),
            hD(tt) / hC(tt)]
haz_x = brentq(lambda x: hD(x) - hC(x), 1, 60)
sur_x = brentq(lambda x: sD(x) - sC(x), 20, 40)
exp += [haz_x, sur_x,
        etaC * math.log(2) ** (1 / kC),
        etaD * math.log(2) ** (1 / kD)]
rm = {}
for tau in (24, 36, 60):
    rm[tau] = (integrate.quad(sC, 0, tau)[0],
               integrate.quad(sD, 0, tau)[0])
    exp += list(rm[tau])
exp += [COST * (1 - sC(12)), COST * (1 - sD(12)),
        1 - sC(36), 1 - sD(36),
        sC(36) - sC(60), sD(36) - sD(60),
        rm[36][1] - rm[36][0],
        rm[60][1] - rm[60][0]]

saving = (prof_s24[2] - prof_s24[0]) * COST
h024 = base_haz(24)
be_hr = brentq(lambda hr: (math.exp(-h024 * hr)
                           - prof_s24[0]) * COST
               - PREMIUM, 0.01, 1.0)
exp += [saving, PREMIUM / (prof_s24[2]
                           - prof_s24[0]),
        be_hr, -beta[0] / beta[2]]
for hr in [0.3, 0.5, 0.7, 1.0]:
    sb = math.exp(-h024 * hr)
    exp += [hr, sb, (sb - prof_s24[0]) * COST]

exp += [1.0 if kmA[12][0] > kmA[24][0]
        > kmA[36][0] and kmB[12][0]
        > kmB[24][0] > kmB[36][0] else 0.0,
        1.0 if rmB > rmA and medB > medA else 0.0,
        1.0 if math.exp(beta[0]) < 1
        and math.exp(beta[1]) > 1
        and math.exp(beta[2]) > 1 else 0.0,
        1.0 if lr_p3 < 0.001 else 0.0,
        1.0 if conc / comp > 0.65 else 0.0,
        1.0 if saving > PREMIUM else 0.0,
        1.0 if sD(12) > sC(12)
        and sC(36) > sD(36) else 0.0,
        1.0 if abs(EV[GRP == 0].mean()
                   - EV[GRP == 1].mean()) < 0.05
        and math.exp(beta[0]) < 0.6 else 0.0]

# --- anchors ---
check(close(math.exp(beta[0]), 0.5586, 1e-3),
      "HR_B anchor")
check(lr_p > 0.3 and lr_p3 < 0.001,
      "crude vs adjusted significance")
check(all(abs(c) < 0.1 for c in
          [float(np.corrcoef(res_t, res[:, k])[0, 1])
           for k in range(3)]),
      "Schoenfeld correlations small")
check(hD(6) / hC(6) < 0.2
      and hD(60) / hC(60) > 15,
      "crossing HR range")
check(rm[36][1] > rm[36][0]
      and rm[60][0] > rm[60][1],
      "RMST ranking flips by horizon")
# Break-even sign brackets.
eps = 1e-6
check((math.exp(-h024 * (be_hr - eps))
       - prof_s24[0]) * COST > PREMIUM
      > (math.exp(-h024 * (be_hr + eps))
         - prof_s24[0]) * COST, "be_hr bracket")
check(hD(haz_x - eps) < hC(haz_x - eps)
      and hD(haz_x + eps) > hC(haz_x + eps),
      "hazard crossing bracket")
check(sD(sur_x - eps) > sC(sur_x - eps)
      and sD(sur_x + eps) < sC(sur_x + eps),
      "survival crossing bracket")

# --- permutation log-rank ---
rng = np.random.default_rng(20261228)
risk_mat = (T[None, :] >= ETS[:, None]).astype(float)
ev_mat = ((T[None, :] == ETS[:, None])
          & (EV[None, :] == 1)).astype(float)
n_all = risk_mat.sum(1)
d_all = ev_mat.sum(1)
perm_z = []
for _ in range(5000):
    g0 = (rng.permutation(GRP) == 0).astype(float)
    n_a = risk_mat @ g0
    d_a = ev_mat @ g0
    e_a = np.sum(d_all * n_a / n_all)
    var = np.sum(n_a * (n_all - n_a) * d_all
                 * (n_all - d_all)
                 / (n_all ** 2 * (n_all - 1)))
    perm_z.append((d_a.sum() - e_a)
                  / math.sqrt(var))
perm_p = float(np.mean(np.abs(perm_z)
                       >= abs(lr_z)))
check(abs(perm_p - lr_p) < 0.05,
      f"permutation p {perm_p:.3f} vs "
      f"asymptotic {lr_p:.3f}")

# --- seeded simulation: parameter recovery ---
rng = np.random.default_rng(20261228)
n_sim = 6000
grp_s = rng.binomial(1, 0.5, n_sim).astype(float)
load_s = rng.binomial(1, 0.45, n_sim).astype(float)
temp_s = rng.normal(0, 0.8, n_sim)
x_s = np.column_stack([grp_s, load_s, temp_s])
true_beta = np.array([-0.65, 0.85, 0.45])
u = rng.random(n_sim)
t_true = 26.0 * (-np.log(u)
                 / np.exp(x_s @ true_beta)) \
    ** (1 / 1.6)
c_s = np.minimum(36.0, rng.uniform(20, 50, n_sim))
t_s = np.round(np.minimum(t_true, c_s), 1)
ev_s = (t_true <= c_s).astype(float)
# Fast Breslow partial likelihood via
# suffix sums on time-sorted data.
order = np.argsort(t_s)
ts_s, evs_s, xs_s = t_s[order], ev_s[order], x_s[order]
first_idx = np.searchsorted(ts_s, ts_s, "left")


def nll_fast(b):
    xb = xs_s @ b
    w = np.exp(xb)
    suffix = np.cumsum(w[::-1])[::-1]
    return -float(np.sum(evs_s
                         * (xb - np.log(
                             suffix[first_idx]))))


r_sim = minimize(nll_fast, np.zeros(3),
                 method="BFGS")
h = 1e-5
hess = np.zeros((3, 3))
for i in range(3):
    for j in range(3):
        ei = np.zeros(3); ei[i] = h
        ej = np.zeros(3); ej[j] = h
        hess[i, j] = (nll_fast(r_sim.x + ei + ej)
                      - nll_fast(r_sim.x + ei - ej)
                      - nll_fast(r_sim.x - ei + ej)
                      + nll_fast(r_sim.x - ei - ej)) \
            / (4 * h * h)
se_sim = np.sqrt(np.diag(np.linalg.inv(hess)))
for k in range(3):
    check(abs(r_sim.x[k] - true_beta[k])
          < 4 * se_sim[k],
          f"sim beta[{k}] {r_sim.x[k]:.3f} vs "
          f"true {true_beta[k]} "
          f"(se {se_sim[k]:.3f})")

# Reference-profile Kaplan-Meier vs truth.
n_ref = 6000
u = rng.random(n_ref)
t_ref_true = 26.0 * (-np.log(u)) ** (1 / 1.6)
c_ref = np.minimum(36.0, rng.uniform(20, 50, n_ref))
t_ref = np.minimum(t_ref_true, c_ref)
ev_ref = (t_ref_true <= c_ref).astype(float)
for tt in (12, 24):
    s_km, gsum = 1.0, 0.0
    for ti in np.sort(np.unique(
            t_ref[ev_ref == 1])):
        if ti <= tt:
            risk = np.sum(t_ref >= ti)
            d = np.sum((t_ref == ti)
                       & (ev_ref == 1))
            s_km *= 1 - d / risk
            gsum += d / (risk * (risk - d))
    se_km = s_km * math.sqrt(gsum)
    s_true = math.exp(-(tt / 26.0) ** 1.6)
    check(abs(s_km - s_true) < 4 * se_km + 0.005,
          f"sim KM({tt}) {s_km:.4f} vs true "
          f"{s_true:.4f} (se {se_km:.4f})")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp) == 300,
      f"printed {len(vals)}, expected 300")
for i, want in enumerate(exp):
    check(close(vals[i], float(want), 1e-6),
          f"printed[{i}] {vals[i]} != witness "
          f"{want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (survival: "
      f"KM S24 A {kmA[24][0]:.4f} B "
      f"{kmB[24][0]:.4f} medians {medA:.1f}/"
      f"{medB:.1f} RMST36 {rmA:.2f}/{rmB:.2f}; "
      f"log-rank Z {lr_z:.3f} p {lr_p:.3f} "
      f"(perm {perm_p:.3f}); Cox HR "
      f"{math.exp(beta[0]):.3f}/"
      f"{math.exp(beta[1]):.3f}/"
      f"{math.exp(beta[2]):.3f} LR chi2 "
      f"{lr_chi:.2f} concordance "
      f"{conc/comp:.3f}; warranty saving "
      f"{saving:.0f} vs premium {PREMIUM:.0f}; "
      f"crossing hazards at {haz_x:.2f}, "
      f"survival at {sur_x:.2f}; sim beta "
      f"{np.round(r_sim.x, 3)} vs true "
      f"{true_beta})")
