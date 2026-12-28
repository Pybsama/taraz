#!/usr/bin/env python3
"""Independent witness for kalman.m (Kalman
filter for demand-level tracking: scalar
local-level model, steady state and EWMA
equivalence, transient gain, signal-to-noise
sweep, worked drifting series, EWMA alpha
mismatch, missing observations, forecast
horizons, lead-time demand variance and
safety stock, sensor design, local-linear-
trend repair.  After Kalman 1960, Muth 1960,
Harvey 1989 ch. 3, Snyder 1979).

Model under test.  x_t = x_{t-1} + w_t,
Var(w) = Q; y_t = x_t + v_t, Var(v) = R;
q = Q/R.  Step: Pp = P + Q, S = Pp + R,
K = Pp/S, P = (1-K) Pp.  Steady state
Pp^2 - Q Pp - Q R = 0, P_filt = K R,
q = K^2/(1-K), so steady Kalman is EWMA
with alpha = K.  EWMA at alpha a has steady
error variance ((1-a)^2 Q + a^2 R) /
(1 - (1-a)^2).  Lead-time demand over L
days has variance L^2 P_filt + Q sum k^2
+ L R.  Trend model: A = [[1,1],[0,1]],
H = [1,0], Q = diag(1, 0.01), R = 100.

Three routes.  (1) The printed stream is
rebuilt independently: steady Pp by scipy
brentq on the Riccati equation and by
fixed-point iteration where the .m uses the
quadratic formula; transient and series by
a generic matrix Kalman filter where the
.m uses scalar algebra; lead-time variance
by explicit covariance construction over
[level error, process noises, observation
noises] where the .m sums k^2; sensor R
required by the closed form K = Q/(Q+P*),
R = P*/K where the .m bisects; trend
steady state by scipy solve_discrete_are
where the .m iterates the Riccati recursion
500 steps.  (2) Seeded simulation with
batch-means standard errors, bands stated
before the numbers: scalar steady filter
filtered MSE, innovation variance, EWMA
MSE at alpha 0.05 and 0.4, and naive level
MSE each within four batch SE of theory;
trend steady filter level MSE, slope MSE
and innovation variance likewise.
(3) Analytic anchors: P_filt = K R,
q = K^2/(1-K), K = 0.5 exactly at q = 0.5,
K = (sqrt(5)-1)/2 at q = 1, grid-optimal
alpha on K, alpha = 1 EWMA MSE = R.

Structural claims checked, not just numbers:
base K = 0.181, P_filt = 18.10 against
naive level MSE 100 (5.52x); gain within
1e-4 of steady state in 20 steps;
alpha = 0.05 costs 2.19x optimal MSE and
alpha = 0.02 costs 5.42x, while the optimum
is flat (alpha 0.25 only 1.07x); on the
drifting series the scalar filter's
innovations are systematically positive
(21 of 24, mean standardised innovation
above 0.3) and its RMSE 6.04 is worse than
naive 5.94, while the trend filter recovers
slope 1.05/day and RMSE 4.25; ignoring
level uncertainty understates lead-time
demand sd by 1.86x at L = 8, so 95% safety
stock is 86.6 not 46.6; cutting P_filt to
10 needs R = 35, a near-tripling of sensor
precision; ten missed days raise the return
gain from 0.181 to 0.383.

Run from the repository root:
  python3 samples/ie-course/kalman_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.linalg import solve_discrete_are
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "kalman.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


Q, R = 4.0, 100.0
q = Q / R

# Steady Pp by brentq and by fixed point,
# two routes against the .m quadratic.
Pp = brentq(lambda p: p * p - Q * p - Q * R,
            0.0, 1e6, xtol=1e-14)
p_fp = R
for _ in range(10000):
    pp_fp = p_fp + Q
    p_fp = pp_fp * R / (pp_fp + R)
check(close(p_fp + Q, Pp, 1e-9),
      "fixed-point Pp vs brentq Pp")
Kss = Pp / (Pp + R)
Pf = Pp - Q
S = Pp + R


def steady_pp(qq, rr):
    return brentq(lambda p: p * p - qq * p - qq * rr,
                  0.0, 1e7, xtol=1e-13)


def ewma_mse(a):
    return ((1 - a) ** 2 * Q + a * a * R) / (1 - (1 - a) ** 2)


# --- rebuild the printed stream ----------------
exp = [Q, R, q, math.sqrt(Q), math.sqrt(R)]
exp += [Pp, Kss, Pf, S, math.sqrt(S), Pf / R,
        Kss * Kss / (1 - Kss), R / Pf,
        (Q + 2 * R) / S]

# Transient and series via a generic matrix
# Kalman filter (1x1 state), a different code
# path from the .m scalar algebra.
A1 = np.array([[1.0]])
H1 = np.array([[1.0]])
Q1 = np.array([[Q]])
R1 = np.array([[R]])


def kf_step(x, P, yobs):
    x_pred = A1 @ x
    Pp_m = A1 @ P @ A1.T + Q1
    S_m = H1 @ Pp_m @ H1.T + R1
    K_m = Pp_m @ H1.T / S_m[0, 0]
    innov = yobs - float((H1 @ x_pred)[0])
    x_f = x_pred + K_m.flatten() * innov
    P_f = Pp_m - K_m @ H1 @ Pp_m
    return x_pred, Pp_m, S_m, K_m, innov, x_f, P_f


P_m = np.array([[R]])
transient_K = []
for t in range(1, 13):
    _, Pp_m, _, K_m, _, _, P_m = kf_step(
        np.array([100.0]), P_m, 100.0)
    transient_K.append(float(K_m[0, 0]))
    exp += [t, Pp_m[0, 0], K_m[0, 0], P_m[0, 0]]

P_m = np.array([[R]])
n4 = n6 = 0
k_last = 0.0
for t in range(1, 301):
    _, _, _, K_m, _, _, P_m = kf_step(
        np.array([100.0]), P_m, 100.0)
    k_last = float(K_m[0, 0])
    if n4 == 0 and abs(k_last - Kss) < 1e-4:
        n4 = t
    if n6 == 0 and abs(k_last - Kss) < 1e-6:
        n6 = t
exp += [n4, n6, abs(k_last - Kss)]

q_K = []
for qq in [0.001, 0.01, 0.05, 0.1, 0.5, 1, 2, 10]:
    pp = steady_pp(qq, 1.0)
    k = pp / (pp + 1)
    q_K.append(k)
    exp += [qq, k, pp, pp - qq, pp + 1]

y = [102, 97, 105, 99, 108, 104, 101, 110, 106,
     112, 108, 115, 111, 118, 113, 120, 116, 122,
     117, 124, 119, 126, 121, 128]
x_m = np.array([100.0])
P_m = np.array([[R]])
innovs, std_innovs = [], []
for yt in y:
    x_pred, Pp_m, S_m, K_m, innov, x_m, P_m = \
        kf_step(x_m, P_m, float(yt))
    innovs.append(innov)
    std_innovs.append(innov / math.sqrt(S_m[0, 0]))
    exp += [yt, x_pred[0], innov,
            innov / math.sqrt(S_m[0, 0]), x_m[0]]
rmse = math.sqrt(np.mean(np.square(innovs)))
mae = float(np.mean(np.abs(innovs)))
n_pos = sum(1 for v in innovs if v > 0)
exp += [rmse, mae, float(np.mean(innovs)),
        float(np.mean(std_innovs)), n_pos,
        x_m[0], P_m[0, 0]]

naive_err = [y[0] - 100] + [y[i] - y[i - 1]
                            for i in range(1, 24)]
rmse_naive = math.sqrt(np.mean(np.square(naive_err)))
exp += [rmse_naive]
xh, se_e = 100.0, 0.0
for yt in y:
    se_e += (yt - xh) ** 2
    xh += Kss * (yt - xh)
rmse_ewma = math.sqrt(se_e / 24)
exp += [rmse_ewma, xh]

alpha_rows = []
for a in [0.02, 0.05, 0.1, Kss, 0.25, 0.4, 0.6, 1.0]:
    mse = ewma_mse(a)
    alpha_rows.append((a, mse))
    exp += [a, mse, mse / Pf]

grid = [(ai / 1000, ewma_mse(ai / 1000))
        for ai in range(1, 1000)]
best_a, best_mse = min(grid, key=lambda t: t[1])
exp += [best_a, best_mse, best_a - Kss]

gap_K = []
for g in [0, 1, 2, 3, 5, 10]:
    pp = Pf + (g + 1) * Q
    k = pp / (pp + R)
    gap_K.append(k)
    exp += [g, pp, k, pp + R]

for h in [1, 2, 4, 8, 12]:
    v = Pf + h * Q
    exp += [h, v, math.sqrt(v),
            1.959963984540054 * math.sqrt(v)]

z95 = 1.6448536269514722
ltd_rows = []
for L in [1, 2, 4, 8]:
    # Covariance construction: LTD error =
    # L*e_level + sum_k (L-k+1) w_{t+k}
    # + sum_k v_{t+k}; build the coefficient
    # vector and diagonal covariance directly.
    coef = [float(L)] + [float(L - k + 1)
                         for k in range(1, L + 1)] \
        + [1.0] * L
    var_diag = [Pf] + [Q] * L + [R] * L
    v = float(np.sum(np.square(coef)
                     * np.array(var_diag)))
    ltd_rows.append((L, v))
    exp += [L, v, math.sqrt(v), z95 * math.sqrt(v),
            math.sqrt(L * R), math.sqrt(v / (L * R))]

for rr in [25, 50, 100, 200, 400]:
    pp = steady_pp(Q, float(rr))
    exp += [rr, pp / (pp + rr), pp - Q, pp + rr]

# Sensor design closed form against bisection.
p_target = 10.0
k_req = Q / (Q + p_target)
r_req = p_target / k_req
exp += [p_target, k_req, r_req,
        steady_pp(Q, r_req) - Q]

# Trend steady state by DARE: X = A X A' -
# A X H' (R + H X H')^-1 H X A' + Q is the
# predicted covariance; solve_discrete_are
# with transposed arguments gives exactly it.
At = np.array([[1.0, 1.0], [0.0, 1.0]])
Ht = np.array([[1.0, 0.0]])
Qt = np.diag([1.0, 0.01])
Pp_t = solve_discrete_are(At.T, Ht.T, Qt,
                          np.array([[R]]))
S_t = float((Ht @ Pp_t @ Ht.T)[0, 0]) + R
K_t = (Pp_t @ Ht.T).flatten() / S_t
Pf_t = Pp_t - np.outer(K_t, Ht @ Pp_t)
exp += [Pp_t[0, 0], Pp_t[0, 1], Pp_t[1, 1],
        K_t[0], K_t[1], Pf_t[0, 0], Pf_t[0, 1],
        Pf_t[1, 1], S_t]

state = np.array([100.0, 0.0])
P_t2 = np.diag([100.0, 1.0])
innovs_t = []
for yt in y:
    Pp2 = At @ P_t2 @ At.T + Qt
    S2 = float((Ht @ Pp2 @ Ht.T)[0, 0]) + R
    K2 = Pp2 @ Ht.T / S2
    pred = At @ state
    innov = yt - pred[0]
    innovs_t.append(innov)
    state = pred + K2.flatten() * innov
    P_t2 = Pp2 - K2 @ Ht @ Pp2
rmse_t = math.sqrt(np.mean(np.square(innovs_t)))
exp += [state[0], state[1], P_t2[0, 0], P_t2[1, 1],
        rmse_t, float(np.mean(np.abs(innovs_t))),
        state[0] + state[1], state[0] + 4 * state[1]]

# Residuals and flags.  Trend Riccati residual
# recomputed from the DARE solution.
Pp_t_next = At @ Pf_t @ At.T + Qt
d_max = float(np.max(np.abs(Pp_t_next - Pp_t)))
exp += [Pp * Pp - Q * Pp - Q * R,
        int(0 < Kss < 1),
        int(all(q_K[i] > q_K[i - 1]
                for i in range(1, 8))),
        int(abs(best_a - Kss) < 0.002),
        int(Pf < R),
        d_max,
        int(all(v > L * R for L, v in ltd_rows)),
        int(all(gap_K[i] > gap_K[i - 1]
                for i in range(1, 6)))]

check(len(exp) == 379, f"expected stream {len(exp)}")

# --- structural claims -------------------------
check(close(Kss, 0.1809975124, 1e-9), "base K")
check(close(Pf, Kss * R, 1e-12), "Pf = K R")
check(close(Kss * Kss / (1 - Kss), q, 1e-12),
      "q = K^2/(1-K)")
check(close(R / Pf, 5.524937811, 1e-8),
      "naive level MSE ratio")
check(n4 <= 20 and n6 > n4,
      f"gain convergence n4={n4} n6={n6}")
check(close(q_K[4], 0.5, 1e-12), "K=0.5 at q=0.5")
check(close(q_K[5], (math.sqrt(5) - 1) / 2, 1e-12),
      "K golden at q=1")
check(alpha_rows[1][1] / Pf > 2,
      "alpha 0.05 costs >2x")
check(alpha_rows[0][1] / Pf > 5,
      "alpha 0.02 costs >5x")
check(alpha_rows[4][1] / Pf < 1.1,
      "alpha 0.25 near-flat optimum")
check(close(alpha_rows[7][1], R, 1e-12),
      "alpha=1 MSE = R")
check(close(ewma_mse(Kss), Pf, 1e-12),
      "EWMA at Kss MSE = Pf (Muth)")
check(n_pos >= 20, f"positive innovations {n_pos}/24")
check(float(np.mean(std_innovs)) > 0.3,
      "mean standardised innovation positive")
check(rmse > rmse_naive,
      f"scalar RMSE {rmse:.2f} worse than naive "
      f"{rmse_naive:.2f} under drift")
check(rmse_t < 0.8 * rmse,
      f"trend RMSE {rmse_t:.2f} vs scalar {rmse:.2f}")
check(1.0 < state[1] < 1.1,
      f"recovered slope {state[1]:.3f}")
check(math.sqrt(ltd_rows[3][1] / (8 * R)) > 1.8,
      "L=8 LTD sd ratio > 1.8")
check(close(r_req, 35.0, 1e-12), "R required = 35")
check(gap_K[5] > 2 * gap_K[0],
      "10 missed days more than double gain")
check(d_max < 1e-9, f"DARE residual {d_max}")

# --- seeded simulation -------------------------
def batch_se(vals, batches=50):
    v = np.asarray(vals, dtype=float)
    bs = len(v) // batches
    bm = v[:batches * bs].reshape(batches, bs).mean(1)
    return bm.std(ddof=1) / math.sqrt(batches)


sim_notes = []

# Scalar model, steady gain: filtered MSE,
# innovation variance, EWMA mismatch, naive.
rng = np.random.default_rng(19)
n = 400000
w = rng.normal(0, math.sqrt(Q), n)
v = rng.normal(0, math.sqrt(R), n)
x_true = 100 + np.cumsum(w)
y_sim = x_true + v
x_hat = 100.0
xh_05 = 100.0
xh_40 = 100.0
err_f = np.empty(n)
innov_sim = np.empty(n)
err_05 = np.empty(n)
err_40 = np.empty(n)
err_naive = y_sim - x_true
for t in range(n):
    innov_sim[t] = y_sim[t] - x_hat
    x_hat += Kss * innov_sim[t]
    xh_05 += 0.05 * (y_sim[t] - xh_05)
    xh_40 += 0.4 * (y_sim[t] - xh_40)
    err_f[t] = x_hat - x_true[t]
    err_05[t] = xh_05 - x_true[t]
    err_40[t] = xh_40 - x_true[t]
burn = 2000
for name, errs, theory in [
        ("filtered MSE", err_f, Pf),
        ("innovation var", innov_sim, S),
        ("EWMA a=0.05 MSE", err_05, ewma_mse(0.05)),
        ("EWMA a=0.4 MSE", err_40, ewma_mse(0.4)),
        ("naive level MSE", err_naive, R)]:
    sq = errs[burn:] ** 2
    est, se = sq.mean(), batch_se(sq)
    check(abs(est - theory) < 4 * se,
          f"sim {name} {est:.2f} vs theory "
          f"{theory:.2f} (se {se:.2f})")
    sim_notes.append(f"{name} {est:.1f}±{se:.1f} "
                     f"vs {theory:.1f}")

# Trend model, steady gains: level/slope MSE,
# innovation variance.
rng = np.random.default_rng(23)
n = 200000
w_lev = rng.normal(0, 1.0, n)
w_slo = rng.normal(0, 0.1, n)
v = rng.normal(0, math.sqrt(R), n)
lev, slo = 100.0, 0.5
h_lev, h_slo = 100.0, 0.5
err_lev = np.empty(n)
err_slo = np.empty(n)
innov_t = np.empty(n)
k1, k2 = float(K_t[0]), float(K_t[1])
for t in range(n):
    lev = lev + slo + w_lev[t]
    slo = slo + w_slo[t]
    yobs = lev + v[t]
    p_lev = h_lev + h_slo
    innov_t[t] = yobs - p_lev
    h_lev = p_lev + k1 * innov_t[t]
    h_slo = h_slo + k2 * innov_t[t]
    err_lev[t] = h_lev - lev
    err_slo[t] = h_slo - slo
for name, errs, theory in [
        ("trend level MSE", err_lev, Pf_t[0, 0]),
        ("trend slope MSE", err_slo, Pf_t[1, 1]),
        ("trend innovation var", innov_t, S_t)]:
    sq = errs[burn:] ** 2
    est, se = sq.mean(), batch_se(sq)
    check(abs(est - theory) < 4 * se,
          f"sim {name} {est:.3f} vs theory "
          f"{theory:.3f} (se {se:.3f})")
    sim_notes.append(f"{name} {est:.2f}±{se:.2f} "
                     f"vs {theory:.2f}")

# --- run the .m twice through mr.run_source ----
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(val) for val in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == 379,
      f"printed {len(vals)}, expected 379")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (kalman: base "
      f"K {Kss:.4f}, P_filt {Pf:.2f} vs naive MSE "
      f"{R:.0f} ({R/Pf:.2f}x), S {S:.1f}; gain to "
      f"1e-4 in {n4} steps; alpha 0.05 MSE "
      f"{alpha_rows[1][1]:.1f} ({alpha_rows[1][1]/Pf:.2f}x "
      f"optimal), alpha 0.25 {alpha_rows[4][1]/Pf:.2f}x; "
      f"drifting series scalar RMSE {rmse:.2f} vs naive "
      f"{rmse_naive:.2f}, {n_pos}/24 innovations "
      f"positive, trend RMSE {rmse_t:.2f} slope "
      f"{state[1]:.3f}; LTD L=8 sd "
      f"{math.sqrt(ltd_rows[3][1]):.1f} vs naive "
      f"{math.sqrt(8*R):.1f}, safety stock "
      f"{z95*math.sqrt(ltd_rows[3][1]):.1f}; R for "
      f"P_filt=10 is {r_req:.0f}; gap-10 return gain "
      f"{gap_K[5]:.3f}; sim "
      + "; ".join(sim_notes)
      + "; two mr.run_source runs identical).")
