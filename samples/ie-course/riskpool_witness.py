#!/usr/bin/env python3
"""Independent witness for riskpool.m (inventory risk
pooling / square-root law: N = 9 identical sites,
lead-time demand mu = 100, sigma = 30, service 0.95,
holding h = 2, centralisation fixed cost f = 300;
decentralised safety stock 444.110479, pooled at
rho = 0 exactly one third of it, saving halved at
rho = 0.15625, down to 10 percent at rho = 0.78625,
fixed-cost break-even at rho_star = 0.368391).

The course set had single-site safety stock, (s,S),
transshipment, two-echelon stock and joint
replenishment, but no risk pooling; this workflow is
the absent one.

Parameters are parsed out of riskpool.m and cross-
checked against the constants below.  Nothing is
taken from the script's own algebra; every block is
established independently:

  * pooled variance from an explicitly built
    covariance matrix (ones-sum), for identical and
    unequal sites, against the script's closed forms;
  * exact rational checks with Fraction: ratio^2 at
    every swept rho, rho_half = 5/32, rho_10 =
    629/800, effective site counts 441/91 and 15/7,
    feasibility floor -1/8 with pooled variance
    exactly zero there;
  * z and the normal loss L(z) from SciPy
    (norm.ppf/pdf/cdf), L(z) also by numerical
    quadrature of E[(Z-z)+];
  * rho_star by bisection on the net-benefit function
    and by a sign-change scan, against the script's
    closed form; smallest covering N by brute scan;
  * Monte Carlo with fixed seed, 400000 draws, common-
    factor construction: pooled and per-site cycle
    service at rho in {0, 0.25, 0.5}, expected
    shortage against sigma_eff*L(z), unequal-variance
    pooled service, and the common-lead-time factor
    model (exact first two moments) at sigma_L = 2, 3;
    each within 4 Monte Carlo standard errors;
  * 300 seeded random instances: covariance-matrix
    variance equals the equicorrelation formula, ratio
    in [0, 1], ratio increasing in rho, ratio at
    rho = 0 exactly 1/sqrt(N), ratio at N = 100000
    within 1e-3 of sqrt(rho), unequal-site ratio at
    rho = 0 no better than 1/sqrt(N) with equality
    only for equal sigmas.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (relative tolerance
1e-6, absolute 1e-9 near zero; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import math
import os
import random
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy.integrate import quad
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "riskpool.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
PARAMS = {}
for name in ("N", "mu", "sigma", "service", "h_hold",
             "f_cent"):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found in riskpool.m")
    PARAMS[name] = float(m_.group(1))
check(PARAMS == {"N": 9.0, "mu": 100.0, "sigma": 30.0,
                 "service": 0.95, "h_hold": 2.0,
                 "f_cent": 300.0},
      f"parameters in riskpool.m disagree: {PARAMS}")
N = int(PARAMS["N"])
MU, SG, SVC, HH, FC = (PARAMS[k] for k in
                       ("mu", "sigma", "service",
                        "h_hold", "f_cent"))
Z = float(norm.ppf(SVC))
check(abs(float(norm.cdf(Z)) - SVC) < 1e-12,
      "norm.ppf/norm.cdf round trip fails")


def pool_var_cov(sigmas, rho):
    """Variance of the sum from the explicit covariance
    matrix: diag sigma_i^2, off-diag rho*sigma_i*sigma_j."""
    s = np.asarray(sigmas, dtype=float)
    cov = rho * np.outer(s, s)
    np.fill_diagonal(cov, s ** 2)
    return float(cov.sum())


def ratio_ident(n, rho):
    return math.sqrt((1 + (n - 1) * rho) / n)


def loss(z):
    return float(norm.pdf(z) - z * norm.sf(z))


# loss by quadrature, independently of the closed form
for z in (0.0, 0.8416212335729143, Z, 2.5758293035489004):
    val, _ = quad(lambda t: (t - z) * norm.pdf(t), z,
                  np.inf, epsabs=1e-13)
    check(abs(val - loss(z)) < 1e-10,
          f"L({z}): quadrature {val} != closed {loss(z)}")

SS_SITE = Z * SG
SS_DEC = N * SS_SITE
SS_POOL0 = Z * math.sqrt(pool_var_cov([SG] * N, 0.0))
check(abs(SS_POOL0 / SS_DEC - 1 / 3) < 1e-15,
      "square-root law at N=9 should give ratio 1/3")
check(Fraction(1, 9) == Fraction(1, 3) ** 2,
      "rational square-root law check")

expected = [N, MU, SG, SVC, Z, HH, FC, SS_SITE, SS_DEC,
            N * MU, N * (MU + SS_SITE), SS_POOL0,
            SS_POOL0 / SS_DEC,
            100 * (1 - SS_POOL0 / SS_DEC),
            HH * (SS_DEC - SS_POOL0), -1 / (N - 1)]

# --- site-count sweep at rho = 0 --------------------
ns_rows = []
for n in (1, 2, 4, 9, 16, 25, 36, 64, 100):
    dec = n * Z * SG
    pool = Z * math.sqrt(pool_var_cov([SG] * n, 0.0))
    check(abs(pool / dec - 1 / math.sqrt(n)) < 1e-14,
          f"n={n}: ratio != 1/sqrt(n)")
    check(abs(pool - Z * SG * math.sqrt(n)) < 1e-9 * pool,
          f"n={n}: pooled SS != z*sigma*sqrt(n)")
    ns_rows.append((n, dec, pool))
    expected += [n, dec, pool, pool / dec,
                 100 * (1 - pool / dec), HH * (dec - pool),
                 pool / n, SS_SITE]
check(all(ns_rows[i][2] / ns_rows[i][0]
          > ns_rows[i + 1][2] / ns_rows[i + 1][0]
          for i in range(len(ns_rows) - 1)),
      "pooled SS per site should fall as n grows")

# --- correlation sweep at N = 9 ---------------------
rho_rows = []
for rho in (-0.125, -0.1, -0.05, 0.0, 0.1, 0.15625,
            0.25, 0.5, 0.78625, 0.9, 1.0):
    var = pool_var_cov([SG] * N, rho)
    sp = math.sqrt(max(var, 0.0))
    pool = Z * sp
    net = HH * (SS_DEC - pool) - FC
    # exact rational ratio^2 = (1 + 8 rho)/9
    r2 = (1 + 8 * Fraction(rho).limit_denominator(10 ** 6)) / 9
    check(abs((pool / SS_DEC) ** 2 - float(r2)) < 1e-12,
          f"rho={rho}: ratio^2 != exact {r2}")
    rho_rows.append((rho, sp, pool, net))
    expected += [rho, sp, pool, pool / SS_DEC,
                 100 * (1 - pool / SS_DEC),
                 HH * (SS_DEC - pool), net,
                 1.0 if net > 0 else 0.0]
check(pool_var_cov([SG] * N, -1 / 8) == 0.0,
      "pooled variance at rho_min = -1/8 should be 0")
check(abs(rho_rows[5][2] / SS_DEC - 0.5) < 1e-15,
      "rho=0.15625 should halve the stock exactly")
check(abs(rho_rows[8][2] / SS_DEC - 0.9) < 1e-12,
      "rho=0.78625 should leave exactly 10% saving")
check(all(rho_rows[i][2] < rho_rows[i + 1][2]
          for i in range(len(rho_rows) - 1)),
      "pooled SS should rise with rho")

# --- service sweep at rho = 0.25 --------------------
sp25 = math.sqrt(pool_var_cov([SG] * N, 0.25))
svc_rows = []
for a in (0.8, 0.9, 0.95, 0.975, 0.99, 0.995):
    za = float(norm.ppf(a))
    dec = N * za * SG
    pool = za * sp25
    lz = loss(za)
    es_dec = N * SG * lz
    es_pool = sp25 * lz
    check(abs(pool / dec - ratio_ident(N, 0.25)) < 1e-14,
          f"alpha={a}: ratio should be z-free")
    svc_rows.append((a, za, dec, pool, lz))
    expected += [a, za, dec, pool, pool / dec, lz,
                 es_dec, es_pool, dec + es_dec,
                 pool + es_pool]

# --- unequal variances ------------------------------
cases = ([10.0, 20.0, 30.0, 40.0, 50.0, 60.0],
         [100.0, 10.0, 10.0, 10.0, 10.0, 10.0])
check(Fraction(210 ** 2, 9100) == Fraction(441, 91),
      "case 1 effective count rational")
check(Fraction(150 ** 2, 10500) == Fraction(15, 7),
      "case 2 effective count rational")
uneq_rows = []
for sigs in cases:
    s1 = sum(sigs)
    s2 = sum(s * s for s in sigs)
    expected += [s1, s2, s1 ** 2 / s2]
    check(s1 ** 2 / s2 < len(sigs),
          "effective count should be below site count")
for ci, sigs in enumerate(cases, start=1):
    s1 = sum(sigs)
    dec = Z * s1
    for rho in (0.0, 0.25, 0.5, 1.0):
        sp = math.sqrt(pool_var_cov(sigs, rho))
        pool = Z * sp
        if rho == 0.0:
            check(pool / dec > 1 / math.sqrt(len(sigs)),
                  f"case {ci}: heterogeneity should erode "
                  "the square-root law")
        if rho == 1.0:
            check(abs(pool - dec) < 1e-9 * dec,
                  f"case {ci}: rho=1 should save nothing")
        uneq_rows.append((ci, rho, sp, dec, pool))
        expected += [ci, rho, sp, dec, pool, pool / dec,
                     100 * (1 - pool / dec),
                     HH * (dec - pool)]

# --- lead-time pooling, deterministic L -------------
MU_D, SG_D = 20.0, 10.0
lt_rows = []
for L in (1, 4, 9, 16, 25):
    slt = SG_D * math.sqrt(L)
    dec = N * Z * slt
    pool = Z * math.sqrt(pool_var_cov([slt] * N, 0.25))
    check(abs(pool / dec - ratio_ident(N, 0.25)) < 1e-14,
          f"L={L}: ratio should be lead-time-free")
    lt_rows.append((L, slt, dec, pool))
    expected += [L, slt, dec, pool, pool / dec,
                 100 * (1 - pool / dec), HH * (dec - pool)]

# --- common random lead time ------------------------
clt_rows = []
for sl in (0.0, 1.0, 2.0, 3.0):
    var_site = 9 * SG_D ** 2 + MU_D ** 2 * sl ** 2
    rho_eff = MU_D ** 2 * sl ** 2 / var_site
    # covariance construction: common component fully
    # correlated, daily component independent
    cov = np.full((N, N), MU_D ** 2 * sl ** 2)
    np.fill_diagonal(cov, var_site)
    pool = Z * math.sqrt(float(cov.sum()))
    dec = N * Z * math.sqrt(var_site)
    check(abs(pool / dec - ratio_ident(N, rho_eff)) < 1e-14,
          f"sigma_L={sl}: ratio != R(N, rho_eff)")
    clt_rows.append((sl, var_site, rho_eff, dec, pool))
    expected += [sl, var_site, math.sqrt(var_site),
                 rho_eff, dec, pool, pool / dec,
                 100 * (1 - pool / dec)]
check(abs(clt_rows[3][2] - 0.8) < 1e-15,
      "sigma_L=3 should give rho_eff = 0.8 exactly")

# --- thresholds -------------------------------------
rho_half = (0.25 * N - 1) / (N - 1)
rho_10 = (0.81 * N - 1) / (N - 1)
check(Fraction(rho_half).limit_denominator(10 ** 6)
      == Fraction(5, 32), "rho_half should be 5/32")
check(Fraction(rho_10).limit_denominator(10 ** 6)
      == Fraction(629, 800), "rho_10 should be 629/800")
check(abs(ratio_ident(N, rho_half) - 0.5) < 1e-15
      and abs(ratio_ident(N, rho_10) - 0.9) < 1e-12,
      "threshold ratios should be 0.5 and 0.9")


def net_benefit(rho):
    pool = Z * math.sqrt(pool_var_cov([SG] * N, rho))
    return HH * (SS_DEC - pool) - FC


# rho_star by bisection, not the script's closed form
lo, hi = 0.0, 1.0
check(net_benefit(lo) > 0 > net_benefit(hi),
      "net benefit should change sign on [0, 1]")
for _ in range(200):
    mid = 0.5 * (lo + hi)
    if net_benefit(mid) > 0:
        lo = mid
    else:
        hi = mid
rho_star = 0.5 * (lo + hi)
check(abs(net_benefit(rho_star)) < 1e-6,
      "bisection root should zero the net benefit")
# sign-change scan agrees: centralise below, not above
grid = [i / 1000 for i in range(0, 1001)]
signs = [net_benefit(r) > 0 for r in grid]
flips = [grid[i] for i in range(1, len(grid))
         if signs[i] != signs[i - 1]]
check(len(flips) == 1 and abs(flips[0] - rho_star) < 0.002,
      f"net-benefit sign flips at {flips}, root {rho_star}")

n_min = next(n for n in range(1, 201)
             if HH * Z * SG * (n - math.sqrt(n)) >= FC)
check(HH * Z * SG * (n_min - 1 - math.sqrt(n_min - 1)) < FC,
      "n_min - 1 should not cover the fixed cost")
expected += [rho_half, rho_10, rho_star,
             HH * (SS_DEC - Z * math.sqrt(
                 pool_var_cov([SG] * N, rho_star))),
             net_benefit(0.0), -FC, n_min,
             HH * Z * SG * (n_min - math.sqrt(n_min)),
             HH * Z * SG * (n_min - 1
                            - math.sqrt(n_min - 1))]
for n in (4, 9, 16, 25, 100):
    rh = (0.25 * n - 1) / (n - 1)
    r10 = (0.81 * n - 1) / (n - 1)
    check(abs(ratio_ident(n, rh) - 0.5) < 1e-12
          and abs(ratio_ident(n, r10) - 0.9) < 1e-12,
          f"n={n}: threshold ratios off")
    expected += [n, rh, r10]
check(abs((0.25 * 100 - 1) / 99 - 0.25) < 0.01
      and abs((0.81 * 100 - 1) / 99 - 0.81) < 0.01,
      "thresholds should approach 0.25 and 0.81")
for rho in (0.01, 0.09, 0.25, 0.5, 0.81):
    check(abs(ratio_ident(100000, rho) - math.sqrt(rho))
          < 1e-3, f"rho={rho}: large-N limit != sqrt(rho)")
    expected += [rho, math.sqrt(rho),
                 100 * (1 - math.sqrt(rho))]

# --- Monte Carlo, fixed seed ------------------------
rng_np = np.random.default_rng(20261226)
M = 400000


def mc_check(estimate, truth, se, label):
    check(abs(estimate - truth) <= 4 * se,
          f"{label}: MC {estimate:.6f} vs {truth:.6f} "
          f"(4se = {4 * se:.6f})")


for rho in (0.0, 0.25, 0.5):
    # common-factor construction, exact equicorrelation
    common = rng_np.standard_normal(M)
    idio = rng_np.standard_normal((M, N))
    dem = MU + SG * (math.sqrt(rho) * common[:, None]
                     + math.sqrt(1 - rho) * idio)
    total = dem.sum(axis=1)
    sp = math.sqrt(pool_var_cov([SG] * N, rho))
    level = N * MU + Z * sp
    p_hat = float((total <= level).mean())
    mc_check(p_hat, SVC, math.sqrt(SVC * (1 - SVC) / M),
             f"rho={rho} pooled service")
    p_site = float((dem[:, 0] <= MU + SS_SITE).mean())
    mc_check(p_site, SVC, math.sqrt(SVC * (1 - SVC) / M),
             f"rho={rho} per-site service")
    short = np.maximum(total - level, 0.0)
    mc_check(float(short.mean()), sp * loss(Z),
             float(short.std(ddof=1)) / math.sqrt(M),
             f"rho={rho} pooled expected shortage")
    short_dec = np.maximum(dem - (MU + SS_SITE), 0.0) \
        .sum(axis=1)
    mc_check(float(short_dec.mean()), N * SG * loss(Z),
             float(short_dec.std(ddof=1)) / math.sqrt(M),
             f"rho={rho} decentralised expected shortage")
    mc_check(float(total.std(ddof=1)), sp,
             sp / math.sqrt(2 * M),
             f"rho={rho} pooled sigma")

# unequal variances, rho = 0.25
sigs = np.asarray(cases[0])
common = rng_np.standard_normal(M)
idio = rng_np.standard_normal((M, len(sigs)))
dem = 100.0 + sigs * (0.5 * common[:, None]
                      + math.sqrt(0.75) * idio)
total = dem.sum(axis=1)
sp_u = math.sqrt(pool_var_cov(cases[0], 0.25))
p_hat = float((total <= 600.0 + Z * sp_u).mean())
mc_check(p_hat, SVC, math.sqrt(SVC * (1 - SVC) / M),
         "unequal-variance pooled service")

# common lead time factor model: D_i = mu_d*E[L]
# + mu_d*sigma_L*Z0 + sigma_d*sqrt(E[L])*Zi has exactly
# the variance/covariance of the printed block
for sl in (2.0, 3.0):
    common = rng_np.standard_normal(M)
    idio = rng_np.standard_normal((M, N))
    dem = (MU_D * 9 + MU_D * sl * common[:, None]
           + SG_D * 3.0 * idio)
    total = dem.sum(axis=1)
    var_site = 9 * SG_D ** 2 + MU_D ** 2 * sl ** 2
    rho_eff = MU_D ** 2 * sl ** 2 / var_site
    sp_c = math.sqrt(pool_var_cov(
        [math.sqrt(var_site)] * N, rho_eff))
    p_hat = float((total <= N * MU_D * 9 + Z * sp_c).mean())
    mc_check(p_hat, SVC, math.sqrt(SVC * (1 - SVC) / M),
             f"sigma_L={sl} pooled service")
    mc_check(float(total.std(ddof=1)), sp_c,
             sp_c / math.sqrt(2 * M),
             f"sigma_L={sl} pooled sigma")

# --- seeded random instances -------------------------
rng = random.Random(20261226)
for t in range(300):
    n = rng.randint(2, 60)
    sg = rng.uniform(1, 200)
    rho = rng.uniform(-1 / (n - 1), 1.0)
    var_cov = pool_var_cov([sg] * n, rho)
    var_form = sg ** 2 * (n + n * (n - 1) * rho)
    check(abs(var_cov - var_form) < 1e-9 * max(var_form, 1),
          f"random {t}: covariance sum != formula")
    r = ratio_ident(n, rho)
    check(0 <= r <= 1 + 1e-12,
          f"random {t}: ratio outside [0, 1]")
    check(abs(ratio_ident(n, 0.0) - 1 / math.sqrt(n)) < 1e-15,
          f"random {t}: rho=0 ratio != 1/sqrt(n)")
    rho2 = min(1.0, rho + 0.05)
    check(ratio_ident(n, rho2) >= r - 1e-15,
          f"random {t}: ratio not increasing in rho")
    if rho > 0:
        check(abs(ratio_ident(100000, rho)
                  - math.sqrt(rho)) < 1e-3,
              f"random {t}: large-N limit != sqrt(rho)")
    sigs_r = [rng.uniform(1, 200) for _ in range(n)]
    s1 = sum(sigs_r)
    s2 = sum(s * s for s in sigs_r)
    check(math.sqrt(s2) / s1 >= 1 / math.sqrt(n) - 1e-15,
          f"random {t}: unequal ratio beats square-root law")
    check(s1 ** 2 / s2 <= n + 1e-9,
          f"random {t}: effective count above n")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "riskpool.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    if abs(want) < 1e-6:
        check(abs(got - want) <= 1e-9,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (explicit "
      "covariance-matrix pooled variances, exact Fraction "
      "ratio/threshold/effective-count checks, SciPy "
      "quantiles and loss with quadrature cross-check, "
      "bisection break-even rho with sign-change scan, "
      "400000-draw seeded Monte Carlo service/shortage/"
      "sigma at rho in {0, 0.25, 0.5} plus unequal and "
      "common-lead-time factor models within 4 standard "
      "errors, 300 seeded random instances; rel. tol. "
      "1e-6).")

print(f"base: z {Z:.6f}, SS_dec {SS_DEC:.6f}, "
      f"SS_pool(rho=0) {SS_POOL0:.6f}, ratio "
      f"{SS_POOL0 / SS_DEC:.6f}, holding saving "
      f"{HH * (SS_DEC - SS_POOL0):.6f}, rho_half "
      f"{rho_half:.6f}, rho_10 {rho_10:.6f}, rho_star "
      f"{rho_star:.6f}, n_min {n_min}.")
for n, dec, pool in ns_rows:
    print(f"nsweep n {n}: dec {dec:.6f} pool {pool:.6f} "
          f"ratio {pool / dec:.6f} saving "
          f"{100 * (1 - pool / dec):.6f}%.")
for rho, sp, pool, net in rho_rows:
    print(f"rho {rho}: pool_sigma {sp:.6f} pool "
          f"{pool:.6f} ratio {pool / SS_DEC:.6f} saving "
          f"{100 * (1 - pool / SS_DEC):.6f}% net "
          f"{net:.6f}.")
for a, za, dec, pool, lz in svc_rows:
    print(f"alpha {a}: z {za:.6f} dec {dec:.6f} pool "
          f"{pool:.6f} L(z) {lz:.6f} Eshort_dec "
          f"{N * SG * lz:.6f} Eshort_pool "
          f"{sp25 * lz:.6f}.")
for ci, rho, sp, dec, pool in uneq_rows:
    print(f"uneq case {ci} rho {rho}: pool_sigma "
          f"{sp:.6f} dec {dec:.6f} pool {pool:.6f} ratio "
          f"{pool / dec:.6f}.")
for L, slt, dec, pool in lt_rows:
    print(f"L {L}: sigma_LT {slt:.6f} dec {dec:.6f} "
          f"pool {pool:.6f} ratio {pool / dec:.6f}.")
for sl, var_site, rho_eff, dec, pool in clt_rows:
    print(f"sigma_L {sl}: var {var_site:.6f} rho_eff "
          f"{rho_eff:.6f} dec {dec:.6f} pool {pool:.6f} "
          f"ratio {pool / dec:.6f}.")
