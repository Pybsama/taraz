#!/usr/bin/env python3
"""Independent witness for bullwhip.m (bullwhip effect in
a four-echelon serial supply chain: order-up-to policy,
p-period moving-average forecast, iid normal demand,
plus an AR(1) row and the information-sharing remedy).

Everything is recomputed independently from the
specification in the .m header; parameters are parsed
out of bullwhip.m and cross-checked against constants
below.

Analytic side, derived here from scratch:
  * one echelon, iid demand: q_t = (1+a) D_t - a D_{t-p},
    a = L/p, so Var(q)/Var(D) = (1+a)^2 + a^2
    = 1 + 2L/p + 2L^2/p^2, the Chen-Drezner-Ryan-
    Simchi-Levi (2000) bound, attained exactly under
    this timing;
  * echelon k: q_k is the filter ((1+a) - a B^p)^k on
    iid demand, coefficients by the binomial closed
    form c_j = C(k,j) (1+a)^(k-j) (-a)^j (the .m builds
    them by repeated convolution instead), exact ratio
    sum_j c_j^2, compared against the naive product of
    single-echelon ratios (1+2a+2a^2)^k;
  * AR(1) demand: exact ratio
    1 + 2a + 2a^2 - 2a(1+a) rho^p;
  * information sharing: ratio stays at the
    single-echelon value at every echelon.

Statistical side: an independent NumPy simulation
(seed 987654321, T = 400000, warmup 1000) of the whole
chain, the (L,p) grid and the AR(1) row. Tolerances are
6 standard errors, with the standard error of a sample
variance ratio derived by the delta method for Gaussian
series: Var(s_X^2) = (2/n) sum_h gamma_X(h)^2,
Var(s_Y^2) = (2/n) sum_h gamma_Y(h)^2,
Cov(s_X^2, s_Y^2) = (2/n) sum_h gamma_XY(h)^2, combined
for R = s_X^2/s_Y^2. For the iid chain the autocovariances
are the filter-coefficient overlaps; for AR(1) they are
summed numerically over lags +-20000. The delta-method
SE at echelon 4 is cross-checked against a 50-batch
batch-means SE from the witness simulation (agreement
within a factor of two required). Mean tolerances use
the long-run variance (filter coefficients sum to 1,
so SE(mean orders) = sigma/sqrt(n) at every echelon);
negative-order fractions are checked against the normal
CDF with a conservative autocorrelation-inflated
binomial SE. 6 SE with ~60 statistical comparisons keeps
the family-wise false-failure probability negligible
while remaining far tighter than the effects measured
(ratios from 1.05 to 37.7, SEs at most ~0.35).

The .m is run twice through mr.run_source; the two
printed streams must be identical (seed reproducibility)
and every printed number is checked. Prints PASS n/n.
"""
import math
import os
import re
import sys

import numpy as np
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "bullwhip.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

MU, SIGMA, T, WARMUP, SEED = 100.0, 20.0, 200000, 1000, 20261225
K, L, P, Z, RHO = 4, 4, 10, 1.65, 0.5
L_GRID = [1, 2, 4, 8]
P_GRID = [5, 10, 20, 40]
RHO_GRID = [-0.9, -0.5, 0.0, 0.5, 0.9]
A = L / P
N = T - WARMUP          # Taraz sample size
T_OWN, SEED_OWN = 400000, 987654321
N_OWN = T_OWN - WARMUP

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
def parse_scalar(name):
    return float(re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
                 .group(1))


for name, want in [("mu", MU), ("sigma", SIGMA), ("T", T),
                   ("warmup", WARMUP), ("seed", SEED),
                   ("K", K), ("L", L), ("p", P), ("z", Z),
                   ("rho", RHO)]:
    check(parse_scalar(name) == want,
          f"{name} in .m disagrees with {want}")
check("L_grid = [1 2 4 8];" in SRC, "L_grid in .m")
check("p_grid = [5 10 20 40];" in SRC, "p_grid in .m")
check("rho_grid = [-0.9 -0.5 0 0.5 0.9];" in SRC,
      "rho_grid in .m")
check(WARMUP >= 25 * K * P, "warmup < 25x filter memory")

SS = Z * SIGMA * math.sqrt(L)
CHEN = 1 + 2 * A + 2 * A ** 2


def chen(a):
    return 1 + 2 * a + 2 * a ** 2


def coeffs(k, a=A):
    """Binomial closed form of ((1+a) - a B^p)^k."""
    return np.array([math.comb(k, j) * (1 + a) ** (k - j)
                     * (-a) ** j for j in range(k + 1)])


def exact_ratio(k, a=A):
    return float(np.sum(coeffs(k, a) ** 2))


def se_ratio_iid(c, n):
    """Delta-method SE of Var(X)/Var(D), X = filter c
    (lags in units of p) on iid demand, sample size n.
    Scale-free: demand variance set to 1."""
    k = len(c) - 1
    gamma = []
    for m in range(-k, k + 1):
        if m >= 0:
            gamma.append(float(np.dot(c[:k + 1 - m], c[m:])))
        else:
            gamma.append(float(np.dot(c[-m:], c[:k + 1 + m])))
    gamma = np.array(gamma)
    R = float(np.sum(c ** 2))
    var_sx = 2.0 / n * float(np.sum(gamma ** 2))
    var_sy = 2.0 / n
    cov = 2.0 / n * R          # sum_h gamma_XY(h)^2 = sum c_j^2
    var_R = R ** 2 * (var_sx / R ** 2 + var_sy - 2 * cov / R)
    return math.sqrt(max(var_R, 0.0))


def se_ratio_ar(rho, a, p, n):
    """Delta-method SE of the order/demand variance ratio
    under AR(1) demand, autocovariances summed over
    lags +-20000 (rho^20000 is zero in double precision
    for |rho| <= 0.9). Demand variance set to 1."""
    H = 20000
    h = np.arange(-H - p, H + p + 1)
    g = rho ** np.abs(h)               # gamma_Y(h)
    gc = g[p:-p]                       # lags -H..H
    g_plus = g[2 * p:]                 # gamma(h+p)
    g_minus = g[:-2 * p]               # gamma(h-p)
    gx = ((1 + a) ** 2 + a ** 2) * gc \
        - a * (1 + a) * (g_minus + g_plus)
    gxy = (1 + a) * gc - a * g_plus
    R = float(gx[H])
    var_sx = 2.0 / n * float(np.sum(gx ** 2))
    var_sy = 2.0 / n * float(np.sum(gc ** 2))
    cov = 2.0 / n * float(np.sum(gxy ** 2))
    var_R = R ** 2 * (var_sx / R ** 2 + var_sy - 2 * cov / R)
    return math.sqrt(max(var_R, 0.0))


def ar_ratio(rho, a=A, p=P):
    return chen(a) - 2 * a * (1 + a) * rho ** p


# --- analytic certificates --------------------------------
check(close(CHEN, 2.12, 1e-12), "Chen ratio != 2.12")
check(close(exact_ratio(1), CHEN, 1e-12),
      "echelon-1 exact != Chen")
for k in range(1, K + 1):
    c = coeffs(k)
    check(close(float(np.sum(c)), 1.0, 1e-12),
          f"echelon {k}: coefficients do not sum to 1")
    check(exact_ratio(k) >= CHEN ** k - 1e-12,
          f"echelon {k}: exact below product of Chen ratios")
    if k >= 2:
        check(exact_ratio(k) > CHEN ** k,
              f"echelon {k}: exact not above naive product")
        check(exact_ratio(k) > exact_ratio(k - 1),
              f"echelon {k}: exact ratio not increasing")
check(close(chen(0.0), 1.0, 1e-15), "L=0 ratio != 1")
check(abs(chen(L / 10 ** 6) - 1.0) < 1e-5,
      "p -> infinity ratio does not tend to 1")
# Grid analytic monotonicity and equal-a invariance.
grid_an = {(Lg, pg): chen(Lg / pg)
           for Lg in L_GRID for pg in P_GRID}
for pg in P_GRID:
    vals = [grid_an[(Lg, pg)] for Lg in L_GRID]
    check(all(vals[i] < vals[i + 1] for i in range(3)),
          f"analytic grid not increasing in L at p={pg}")
for Lg in L_GRID:
    vals = [grid_an[(Lg, pg)] for pg in P_GRID]
    check(all(vals[i] > vals[i + 1] for i in range(3)),
          f"analytic grid not decreasing in p at L={Lg}")
for (l1, p1), (l2, p2) in [((1, 5), (2, 10)), ((2, 5), (4, 10)),
                           ((4, 5), (8, 10)), ((1, 10), (2, 20)),
                           ((2, 10), (4, 20)), ((4, 10), (8, 20))]:
    check(close(grid_an[(l1, p1)], grid_an[(l2, p2)], 1e-12),
          f"equal-a invariance {(l1, p1)} vs {(l2, p2)}")
# AR analytic certificates.
check(close(ar_ratio(0.0), CHEN, 1e-12), "AR rho=0 != Chen")
check(close(ar_ratio(-0.9), ar_ratio(0.9), 1e-12),
      "AR ratio not symmetric in rho sign (p even)")
check(close(ar_ratio(-0.5), ar_ratio(0.5), 1e-12),
      "AR ratio not symmetric at rho=0.5")
check(all(ar_ratio(r) < CHEN for r in RHO_GRID if r != 0),
      "AR correction not downward")
check(abs(ar_ratio(RHO) - CHEN) < 0.002,
      "rho=0.5, p=10 correction not tiny")

# --- independent simulation --------------------------------
def simulate(rng, t):
    D = MU + SIGMA * rng.standard_normal(t)
    chain = []
    prev = D
    for _ in range(K):
        shifted = np.concatenate([np.full(P, MU), prev[:-P]])
        prev = prev + A * (prev - shifted)
        chain.append(prev)
    return D, chain


rng = np.random.default_rng(SEED_OWN)
D_own, chain_own = simulate(rng, T_OWN)
# Seed reproducibility of the witness stream itself.
rng2 = np.random.default_rng(SEED_OWN)
check(np.array_equal(rng2.standard_normal(5),
                     np.random.default_rng(SEED_OWN)
                     .standard_normal(5)),
      "witness RNG not reproducible")
varD_own = np.var(D_own[WARMUP:], ddof=1)
own_ratios = []
for k in range(1, K + 1):
    q = chain_own[k - 1][WARMUP:]
    ratio = np.var(q, ddof=1) / varD_own
    own_ratios.append(ratio)
    se = se_ratio_iid(coeffs(k), N_OWN)
    check(abs(ratio - exact_ratio(k)) <= 6 * se,
          f"own sim echelon {k}: ratio {ratio:.4f} vs exact "
          f"{exact_ratio(k):.4f} (6SE={6 * se:.4f})")
    check(abs(np.mean(q) - MU) <= 6 * SIGMA / math.sqrt(N_OWN),
          f"own sim echelon {k}: mean orders off mu")
# Batch-means cross-check of the delta-method SE, echelon 4.
q4 = chain_own[3][WARMUP:]
d_own = D_own[WARMUP:]
batches = [np.var(q4[i::50], ddof=1) / np.var(d_own[i::50], ddof=1)
           for i in range(50)]
se_batch = float(np.std(batches, ddof=1) / math.sqrt(50))
se_delta = se_ratio_iid(coeffs(4), N_OWN)
check(0.5 <= se_batch / se_delta <= 2.0,
      f"batch SE {se_batch:.4f} vs delta SE {se_delta:.4f}")
# Own grid simulation (common demand path).
own_grid = {}
for Lg in L_GRID:
    for pg in P_GRID:
        ag = Lg / pg
        shifted = np.concatenate([np.full(pg, MU), D_own[:-pg]])
        qg = D_own + ag * (D_own - shifted)
        ratio = np.var(qg[WARMUP:], ddof=1) / varD_own
        own_grid[(Lg, pg)] = ratio
        se = se_ratio_iid(coeffs(1, ag), N_OWN)
        check(abs(ratio - chen(ag)) <= 6 * se,
              f"own grid L={Lg} p={pg}: {ratio:.4f} vs "
              f"{chen(ag):.4f} (6SE={6 * se:.4f})")
for pg in P_GRID:
    vals = [own_grid[(Lg, pg)] for Lg in L_GRID]
    check(all(vals[i] < vals[i + 1] for i in range(3)),
          f"own grid not increasing in L at p={pg}")
for Lg in L_GRID:
    vals = [own_grid[(Lg, pg)] for pg in P_GRID]
    check(all(vals[i] > vals[i + 1] for i in range(3)),
          f"own grid not decreasing in p at L={Lg}")
# Own AR(1) simulation.
e_own = rng.standard_normal(T_OWN)
x_own = lfilter([math.sqrt(1 - RHO ** 2)], [1, -RHO], e_own)
Dar_own = MU + SIGMA * x_own
shifted = np.concatenate([np.full(P, MU), Dar_own[:-P]])
qar_own = Dar_own + A * (Dar_own - shifted)
ratio_ar_own = (np.var(qar_own[WARMUP:], ddof=1)
                / np.var(Dar_own[WARMUP:], ddof=1))
se_ar_own = se_ratio_ar(RHO, A, P, N_OWN)
check(abs(ratio_ar_own - ar_ratio(RHO)) <= 6 * se_ar_own,
      f"own AR ratio {ratio_ar_own:.4f} vs analytic "
      f"{ar_ratio(RHO):.4f} (6SE={6 * se_ar_own:.4f})")

# --- run the .m twice through mr.run_source ----------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ (seed not reproducible)")
v = outs[0]
expected_len = 11 + 3 + 3 + 13 * K + 5 * 16 + 5 + 2 * 5 + 4
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")
pos = 0


def take():
    global pos
    val = v[pos]
    pos += 1
    return val


# Header parameters.
for want, label in [(MU, "mu"), (SIGMA, "sigma"), (T, "T"),
                    (WARMUP, "warmup"), (SEED, "seed"),
                    (K, "K"), (L, "L"), (P, "p"), (A, "a"),
                    (Z, "z"), (SS, "ss")]:
    check(close(take(), want, 1e-9), f"printed {label}")
# Demand statistics.
d_mean, d_var, d_sd = take(), take(), take()
check(abs(d_mean - MU) <= 6 * SIGMA / math.sqrt(N),
      f"demand mean {d_mean}")
check(abs(d_var - SIGMA ** 2)
      <= 6 * SIGMA ** 2 * math.sqrt(2.0 / N),
      f"demand variance {d_var}")
check(close(d_sd ** 2, d_var), "demand sd^2 != variance")
# Explicit policy vs reduced form.
maxdiff, fc_mean, s_mean = take(), take(), take()
check(maxdiff < 1e-6,
      f"explicit vs reduced max diff {maxdiff}")
check(abs(fc_mean - MU) <= 6 * SIGMA / math.sqrt(N),
      f"mean forecast {fc_mean}")
check(close(s_mean, L * fc_mean + SS),
      "mean S != L*mean forecast + ss")
# Per-echelon rows.
printed_ratios = []
prev_var = d_var
for k in range(1, K + 1):
    kk, mean_q, var_q, sd_q = take(), take(), take(), take()
    ratio, incr, exact_p = take(), take(), take()
    chen_p, prod_p, exprod = take(), take(), take()
    negfrac, qmin, qmax = take(), take(), take()
    printed_ratios.append(ratio)
    exact = exact_ratio(k)
    se = se_ratio_iid(coeffs(k), N)
    check(kk == k, f"echelon row id {kk} != {k}")
    check(abs(mean_q - MU) <= 6 * SIGMA / math.sqrt(N),
          f"echelon {k} mean {mean_q}")
    check(close(sd_q ** 2, var_q), f"echelon {k} sd^2 != var")
    check(close(ratio, var_q / d_var),
          f"echelon {k} ratio != var/varD")
    check(close(incr, var_q / prev_var),
          f"echelon {k} incremental ratio identity")
    check(incr > 1.0, f"echelon {k} incremental ratio <= 1")
    check(close(exact_p, exact, 1e-9),
          f"echelon {k} exact {exact_p} != {exact}")
    check(close(chen_p, CHEN, 1e-9), f"echelon {k} Chen value")
    check(close(prod_p, CHEN ** k, 1e-9),
          f"echelon {k} Chen product")
    check(close(exprod, exact / CHEN ** k, 1e-9),
          f"echelon {k} exact/product")
    check(abs(ratio - exact) <= 6 * se,
          f"echelon {k} sim ratio {ratio:.4f} vs exact "
          f"{exact:.4f} (6SE={6 * se:.4f})")
    se_own = se_ratio_iid(coeffs(k), N_OWN)
    check(abs(ratio - own_ratios[k - 1])
          <= 6 * math.hypot(se, se_own),
          f"echelon {k} Taraz vs own sim ratio")
    # Negative-order fraction vs normal CDF, SE inflated
    # by the order autocorrelation (conservative bound).
    sd_exact = SIGMA * math.sqrt(exact)
    f_theory = 0.5 * math.erfc(MU / (sd_exact * math.sqrt(2)))
    c = coeffs(k)
    rho_x = [abs(float(np.dot(c[:k + 1 - m], c[m:]))) / exact
             for m in range(1, k + 1)]
    infl = 1 + 2 * sum(rho_x)
    se_f = math.sqrt(f_theory * (1 - f_theory) / N * infl)
    check(abs(negfrac - f_theory) <= 6 * se_f + 1e-12,
          f"echelon {k} neg fraction {negfrac} vs "
          f"{f_theory} (6SE={6 * se_f:.5f})")
    check(3.0 < (MU - qmin) / sd_exact < 6.5,
          f"echelon {k} min order {qmin} out of band")
    check(3.0 < (qmax - MU) / sd_exact < 6.5,
          f"echelon {k} max order {qmax} out of band")
    prev_var = var_q
check(all(printed_ratios[i] < printed_ratios[i + 1]
          for i in range(K - 1)),
      "printed ratios not increasing upstream")
# Sensitivity grid rows.
printed_grid = {}
for Lg in L_GRID:
    for pg in P_GRID:
        l_p, p_p, a_p, an_p, sim_p = (take(), take(), take(),
                                      take(), take())
        printed_grid[(Lg, pg)] = sim_p
        ag = Lg / pg
        check(l_p == Lg and p_p == pg,
              f"grid row id L={l_p} p={p_p}")
        check(close(a_p, ag, 1e-9), f"grid a L={Lg} p={pg}")
        check(close(an_p, chen(ag), 1e-9),
              f"grid analytic L={Lg} p={pg}")
        se = se_ratio_iid(coeffs(1, ag), N)
        check(abs(sim_p - chen(ag)) <= 6 * se,
              f"grid sim L={Lg} p={pg}: {sim_p:.4f} vs "
              f"{chen(ag):.4f} (6SE={6 * se:.4f})")
        se_own = se_ratio_iid(coeffs(1, ag), N_OWN)
        check(abs(sim_p - own_grid[(Lg, pg)])
              <= 6 * math.hypot(se, se_own),
              f"grid Taraz vs own L={Lg} p={pg}")
for pg in P_GRID:
    vals = [printed_grid[(Lg, pg)] for Lg in L_GRID]
    check(all(vals[i] < vals[i + 1] for i in range(3)),
          f"printed grid not increasing in L at p={pg}")
for Lg in L_GRID:
    vals = [printed_grid[(Lg, pg)] for pg in P_GRID]
    check(all(vals[i] > vals[i + 1] for i in range(3)),
          f"printed grid not decreasing in p at L={Lg}")
# AR(1) row.
rho_p, ar_mean, ar_var = take(), take(), take()
ar_sim, ar_an = take(), take()
check(close(rho_p, RHO, 1e-12), "printed rho")
se_ar_mean = SIGMA * math.sqrt((1 + RHO) / (1 - RHO) / N)
check(abs(ar_mean - MU) <= 6 * se_ar_mean,
      f"AR demand mean {ar_mean}")
se_ar_var = SIGMA ** 2 * math.sqrt(
    2.0 / N * (1 + RHO ** 2) / (1 - RHO ** 2))
check(abs(ar_var - SIGMA ** 2) <= 6 * se_ar_var,
      f"AR demand variance {ar_var}")
check(close(ar_an, ar_ratio(RHO), 1e-9), "AR analytic value")
se_ar = se_ratio_ar(RHO, A, P, N)
check(abs(ar_sim - ar_ratio(RHO)) <= 6 * se_ar,
      f"AR sim ratio {ar_sim:.4f} vs analytic "
      f"{ar_ratio(RHO):.4f} (6SE={6 * se_ar:.4f})")
check(abs(ar_sim - ratio_ar_own)
      <= 6 * math.hypot(se_ar, se_ar_own),
      "AR Taraz vs own sim ratio")
# Analytic rho grid.
for rg in RHO_GRID:
    r_p, an_p = take(), take()
    check(close(r_p, rg, 1e-12), f"rho grid id {r_p}")
    check(close(an_p, ar_ratio(rg), 1e-9),
          f"rho grid analytic rho={rg}")
# Information sharing.
shared_sim, shared_exact = take(), take()
reduction, pct = take(), take()
check(close(shared_sim, printed_ratios[0], 1e-12),
      "shared sim ratio != echelon-1 sim ratio")
check(close(shared_exact, CHEN, 1e-9), "shared exact != Chen")
check(close(reduction, exact_ratio(K) / CHEN, 1e-9),
      "reduction factor identity")
check(close(pct, 100 * (1 - CHEN / exact_ratio(K)), 1e-9),
      "percent reduction identity")
check(shared_exact < exact_ratio(K),
      "sharing does not beat no-sharing at echelon 4")
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)

ses = [se_ratio_iid(coeffs(k), N) for k in range(1, K + 1)]
print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from bullwhip.m; exact echelon "
      f"ratios from the binomial closed form of "
      f"((1+a)-aB^p)^k against the .m convolution; Chen "
      f"single-echelon ratio and its naive product; "
      f"independent NumPy simulation seed {SEED_OWN}, "
      f"T={T_OWN}; statistical tolerances 6 delta-method "
      f"standard errors, batch-means cross-checked; "
      f"explicit order-up-to path vs reduced form; grid "
      f"monotonicity in L and p in analytic, Taraz and own "
      f"simulations; AR(1) exact ratio; information "
      f"sharing; two mr.run_source runs identical).")
print(f"Chain L={L} p={P} a={A} mu={MU:.0f} sigma={SIGMA:.0f} "
      f"T={T} warmup={WARMUP} seed={SEED}: "
      + "; ".join(
          f"echelon {k} sim {printed_ratios[k - 1]:.4f} "
          f"exact {exact_ratio(k):.4f} "
          f"(SE {ses[k - 1]:.4f}) naive-product "
          f"{CHEN ** k:.4f}"
          for k in range(1, K + 1))
      + ".")
print(f"Chen single-echelon {CHEN:.4f}; exact/product at "
      f"echelon 4 = {exact_ratio(K) / CHEN ** K:.4f}; "
      f"information sharing holds the ratio at {CHEN:.4f} "
      f"vs exact {exact_ratio(K):.4f} "
      f"(reduction x{exact_ratio(K) / CHEN:.4f}, "
      f"{100 * (1 - CHEN / exact_ratio(K)):.2f}% variance). "
      f"AR(1) rho={RHO}: sim {ar_sim:.4f} analytic "
      f"{ar_ratio(RHO):.4f} (SE {se_ar:.4f}). "
      f"Grid extremes: L=8,p=5 analytic {chen(8 / 5):.4f} "
      f"sim {printed_grid[(8, 5)]:.4f}; L=1,p=40 analytic "
      f"{chen(1 / 40):.4f} sim {printed_grid[(1, 40)]:.4f}.")
