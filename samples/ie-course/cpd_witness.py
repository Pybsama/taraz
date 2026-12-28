#!/usr/bin/env python3
"""Independent witness for cpd.m (compound-Poisson
lead-time demand and exact safety stock: orders
Poisson(lam=2) per lead time, geometric order
size p=0.1 mean 10, Q=50; exact reorder points
for cycle service level and fill rate against
the normal approximation, expected shortage,
annual cost, lambda and size-CV sweeps).

qr.m sets the reorder point from a normal
lead-time demand; nowhere did the set compute
the exact lumpy-demand distribution.  This
workflow is the absent counterpart.

Parameters are parsed out of cpd.m and cross-
checked against the constants below.  Every
printed value is recomputed by a different
route than the script's Panjer recursion:

  * the compound-Poisson pmf by direct
    enumeration: Poisson weights (scipy) times
    n-fold convolutions of the order-size pmf
    (numpy convolve, no FFT, no recursion);
  * size moments by direct series summation,
    compound moments from the pmf itself
    against the lam E[X^k] identities;
  * quantiles and fill-rate reorder points by
    brute-force scan of the enumerated CDF /
    expected-shortage curve, with bracket
    certificates CDF(r-1) < alpha <= CDF(r) and
    ESC(r) <= allowed < ESC(r-1);
  * normal quantiles / loss function from
    scipy.stats.norm (the script uses Taraz
    norminv/normpdf/normcdf and bisection);
  * ESC difference identity ESC(r)-ESC(r+1)
    = P(D>r) for r = 0..120, cost optimality
    against both neighbours and the marginal
    threshold bracket;
  * Monte Carlo, 2,000,000 seeded draws of the
    compound sum, for P(D=0), mean, CSL at the
    exact and normal 95% points and ESC at the
    fill-rate points, each within 5 standard
    errors;
  * 60 seeded random (lam, p) instances: Panjer
    recursion (reimplemented here) against the
    convolution enumeration -- pmf, 95%
    quantile, ESC -- so the recursion itself is
    certified, not assumed.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import math
import os
import random
import re
import subprocess
import sys

import numpy as np
from scipy.stats import norm, poisson

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "cpd.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def scalar(name):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found")
    return float(m_.group(1))


LAM = scalar("lam")
P = scalar("p_size")
Q = scalar("Q")
LEAD = scalar("lead_wk")
H = scalar("h")
B = scalar("b")
NTR = int(scalar("N"))
check((LAM, P, Q, LEAD, H, B, NTR)
      == (2.0, 0.1, 50.0, 2.0, 3.0, 15.0, 400),
      "parameters disagree with constants")


# --- independent route: convolution enumeration ----
def geom_f(p, n):
    f = np.zeros(n + 1)
    k = np.arange(1, n + 1)
    f[1:] = (1 - p) ** (k - 1) * p
    return f


def compound_pmf(lam, f, n):
    """P(D=m), m=0..n, as sum over order counts of
    Poisson weight times n-fold size convolution,
    truncated to support n at every step."""
    g = np.zeros(n + 1)
    conv = np.zeros(n + 1)
    conv[0] = 1.0
    n_max = int(lam + 14 * math.sqrt(lam) + 40)
    for cnt in range(n_max + 1):
        w = poisson.pmf(cnt, lam)
        if w > 0:
            g += w * conv
        conv = np.convolve(conv, f)[:n + 1]
    return g


def panjer(lam, f, n):
    g = np.zeros(n + 1)
    g[0] = math.exp(-lam * (1 - f[0]))
    for m in range(1, n + 1):
        k = np.arange(1, m + 1)
        g[m] = lam / m * np.sum(k * f[k] * g[m - k])
    return g


def esc(g, r):
    idx = np.arange(len(g))
    return float(np.sum(np.maximum(idx - r, 0) * g))


def quantile(cdf, alpha):
    return int(np.argmax(cdf >= alpha))


def loss_z(z):
    return float(norm.pdf(z) - z * (1 - norm.cdf(z)))


# size moments by direct series summation
ks = np.arange(1, 4001)
fk = (1 - P) ** (ks - 1) * P
mean_x = float(np.sum(ks * fk))
ex2 = float(np.sum(ks**2 * fk))
ex3 = float(np.sum(ks**3 * fk))
var_x = ex2 - mean_x**2
check(abs(mean_x - 10) < 1e-9, "mean size series")
check(abs(var_x - 90) < 1e-8, "var size series")
check(abs(ex3 - 5410) < 1e-6, "E[X^3] series")

mu = LAM * mean_x
var_d = LAM * ex2
sd_d = math.sqrt(var_d)
skew_d = LAM * ex3 / var_d**1.5
d_ann = mu * 52 / LEAD

g = compound_pmf(LAM, geom_f(P, NTR), NTR)
cdf = np.cumsum(g)
idx = np.arange(NTR + 1)
check(abs(g.sum() - 1) < 1e-9, "pmf mass")
check(abs(np.sum(idx * g) - mu) < 1e-8,
      "pmf mean vs lam E[X]")
check(abs(np.sum((idx - mu)**2 * g) - var_d) < 1e-6,
      "pmf variance vs lam E[X^2]")
check(abs(np.sum((idx - mu)**3 * g)
          - LAM * ex3) < 1e-4,
      "pmf third moment vs lam E[X^3]")
check(abs(g[0] - math.exp(-LAM)) < 1e-12,
      "P(D=0) = exp(-lam)")
for r in range(121):
    check(abs(esc(g, r) - esc(g, r + 1)
              - (1 - cdf[r])) < 1e-10,
          f"ESC difference identity r={r}")

expected = []
expected += [LAM, P, mean_x, var_x,
             math.sqrt(var_x) / mean_x, mu, var_d,
             sd_d, sd_d / mu, skew_d, Q, LEAD,
             d_ann, H, B]
expected += [g[0], quantile(cdf, 0.5), cdf[int(mu)],
             1 - cdf[60], 1 - cdf[100], g.sum(), NTR]

r95_exact = r95_normal = None
for alpha in (0.90, 0.95, 0.99):
    r_ex = quantile(cdf, alpha)
    check(cdf[r_ex - 1] < alpha <= cdf[r_ex],
          f"CSL bracket alpha={alpha}")
    z = float(norm.ppf(alpha))
    r_nc = mu + z * sd_d
    r_no = math.ceil(r_nc)
    if alpha == 0.95:
        r95_exact, r95_normal = r_ex, r_no
    expected += [alpha, r_ex, cdf[r_ex], cdf[r_ex - 1],
                 r_ex - mu, r_nc, r_no, cdf[r_no],
                 r_no - mu, r_ex - r_no, esc(g, r_ex),
                 esc(g, r_no),
                 sd_d * loss_z((r_no - mu) / sd_d)]

for beta in (0.95, 0.98, 0.99):
    allow = (1 - beta) * Q
    r_ex = next(r for r in range(400)
                if esc(g, r) <= allow)
    check(esc(g, r_ex) <= allow < esc(g, r_ex - 1),
          f"fill bracket beta={beta}")
    # normal z by brute scan + refine (not the
    # script's bisection on the same equation:
    # scan a fine grid for the sign change)
    grid = np.linspace(-2, 6, 80001)
    vals = sd_d * (norm.pdf(grid)
                   - grid * (1 - norm.cdf(grid)))
    z_no = float(grid[np.argmax(vals <= allow)])
    for _ in range(50):  # Newton, d/dz sd L(z)
        step = ((sd_d * loss_z(z_no) - allow)
                / (-sd_d * (1 - float(norm.cdf(z_no)))))
        z_no -= step
        if abs(step) < 1e-14:
            break
    check(abs(sd_d * loss_z(z_no) - allow) < 1e-9,
          f"normal-loss inversion beta={beta}")
    r_nc = mu + z_no * sd_d
    r_no = math.ceil(r_nc)
    expected += [beta, allow, r_ex, esc(g, r_ex),
                 1 - esc(g, r_ex) / Q, z_no, r_nc,
                 r_no, esc(g, r_no),
                 1 - esc(g, r_no) / Q,
                 sd_d * loss_z((r_no - mu) / sd_d),
                 r_ex - r_no]

for r in (20, 40, 53, 58, 66, 84):
    e_ex, e_no = esc(g, r), sd_d * loss_z((r - mu) / sd_d)
    expected += [r, e_ex, e_no, e_ex / e_no]

cycles = d_ann / Q
cost = lambda r: (H * (r - mu + Q / 2)
                  + cycles * B * esc(g, r))
c_exact, c_normal = cost(r95_exact), cost(r95_normal)
r_opt = min(range(201), key=cost)
check(cost(r_opt) <= cost(r_opt - 1)
      and cost(r_opt) <= cost(r_opt + 1),
      "cost optimum neighbours")
thr = H * Q / (d_ann * B)
check(1 - cdf[r_opt] <= thr < 1 - cdf[r_opt - 1],
      "marginal threshold bracket")
expected += [cycles, c_exact, c_normal,
             c_normal - c_exact,
             100 * (c_normal / c_exact - 1), r_opt,
             cost(r_opt), cdf[r_opt],
             1 - esc(g, r_opt) / Q, esc(g, r_opt),
             1 - cdf[r_opt], thr]

z95 = float(norm.ppf(0.95))
sweep_rows = []
for lam_s in (0.5, 1, 2, 4, 8, 16, 32):
    mu_s = lam_s * mean_x
    sd_s = math.sqrt(lam_s * ex2)
    skew_s = lam_s * ex3 / (lam_s * ex2)**1.5
    n_s = math.ceil(mu_s + 7 * sd_s)
    g_s = compound_pmf(lam_s, geom_f(P, n_s), n_s)
    cdf_s = np.cumsum(g_s)
    r_ex = quantile(cdf_s, 0.95)
    r_no = math.ceil(mu_s + z95 * sd_s)
    check(cdf_s[r_ex - 1] < 0.95 <= cdf_s[r_ex],
          f"sweep bracket lam={lam_s}")
    sweep_rows.append((lam_s, r_ex, r_no, cdf_s[r_no]))
    expected += [lam_s, mu_s, sd_s / mu_s, skew_s,
                 r_ex, r_no, r_ex - r_no, cdf_s[r_no],
                 100 * (0.95 - cdf_s[r_no]),
                 0.95 - float(norm.pdf(z95)) * skew_s
                 * (z95**2 - 1) / 6]
check(sweep_rows[-1][3] > sweep_rows[2][3],
      "normal CSL recovers toward 0.95 as lam grows")
check(all(row[3] < 0.95 for row in sweep_rows),
      "normal point undershoots at every lam")

laws = []
f1 = np.zeros(NTR + 1); f1[10] = 1.0
f2 = np.zeros(NTR + 1); f2[5] = 0.5; f2[15] = 0.5
f3 = geom_f(P, NTR)
f4 = np.zeros(NTR + 1); f4[1] = 0.9; f4[91] = 0.1
for f_l in (f1, f2, f3, f4):
    m1 = float(np.sum(idx * f_l))
    m2 = float(np.sum(idx**2 * f_l))
    m3 = float(np.sum(idx**3 * f_l))
    check(abs(m1 - 10) < 1e-9, "size law mean 10")
    sd_l = math.sqrt(LAM * m2)
    skew_l = LAM * m3 / (LAM * m2)**1.5
    g_l = compound_pmf(LAM, f_l, NTR)
    cdf_l = np.cumsum(g_l)
    r_ex = quantile(cdf_l, 0.95)
    r_no = math.ceil(mu + z95 * sd_l)
    laws.append((math.sqrt(m2 - m1**2) / m1,
                 r_ex, r_no, cdf_l[r_no]))
    expected += [math.sqrt(m2 - m1**2) / m1, sd_l,
                 skew_l, r_ex, r_no, r_ex - r_no,
                 cdf_l[r_no]]

# --- Monte Carlo cross-check -----------------------
rng = np.random.default_rng(20261226)
n_draw = 2_000_000
counts = rng.poisson(LAM, n_draw)
sizes = rng.geometric(P, int(counts.sum()))
draws = np.zeros(n_draw, dtype=np.int64)
np.add.at(draws, np.repeat(np.arange(n_draw), counts),
          sizes)
for label, est, truth in [
        ("MC P(D=0)", np.mean(draws == 0), g[0]),
        ("MC mean", np.mean(draws), mu),
        ("MC CSL@53", np.mean(draws <= 53), cdf[53]),
        ("MC CSL@58", np.mean(draws <= 58), cdf[58]),
        ("MC ESC@45", np.mean(np.maximum(draws - 45, 0)),
         esc(g, 45)),
        ("MC ESC@55", np.mean(np.maximum(draws - 55, 0)),
         esc(g, 55))]:
    if "ESC" in label or "mean" in label:
        sample = (np.maximum(draws - 45, 0)
                  if label.endswith("45") else
                  np.maximum(draws - 55, 0)
                  if label.endswith("55") else draws)
        se = float(np.std(sample, ddof=1)
                   / math.sqrt(n_draw))
    else:
        se = math.sqrt(truth * (1 - truth) / n_draw)
    check(abs(est - truth) < 5 * se,
          f"{label}: est {est} truth {truth} se {se}")

# --- random instances: Panjer vs enumeration -------
rand = random.Random(20261226)
for trial in range(60):
    lam_r = rand.uniform(0.3, 20)
    p_r = rand.uniform(0.05, 0.8)
    mu_r, sd_r = lam_r / p_r, math.sqrt(
        lam_r * (2 - p_r) / p_r**2)
    n_r = int(math.ceil(mu_r + 9 * sd_r)) + 10
    f_r = geom_f(p_r, n_r)
    g_conv = compound_pmf(lam_r, f_r, n_r)
    g_panj = panjer(lam_r, f_r, n_r)
    check(np.max(np.abs(g_conv - g_panj)) < 1e-10,
          f"random {trial} pmf Panjer vs convolution")
    check(quantile(np.cumsum(g_conv), 0.95)
          == quantile(np.cumsum(g_panj), 0.95),
          f"random {trial} q95")
    r_r = quantile(np.cumsum(g_conv), 0.95)
    check(abs(esc(g_conv, r_r) - esc(g_panj, r_r))
          < 1e-9, f"random {trial} ESC")

# --- run the .m under Taraz and compare ------------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "cpd.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks "
          "failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation "
      "(compound pmf by Poisson-weighted convolution "
      "enumeration, not Panjer; moments by series "
      "summation and from the pmf; quantile/fill "
      "brackets; scipy normal loss; ESC difference "
      "identity; 2,000,000-draw seeded Monte Carlo "
      "within 5 SE; 60 random instances Panjer vs "
      "convolution; rel. tol. 1e-6).")
print(f"printed values {len(printed)}; exact r95 "
      f"{r95_exact} CSL {cdf[r95_exact]:.6f}, normal "
      f"r95 {r95_normal} CSL {cdf[r95_normal]:.6f}.")
for lam_s, r_ex, r_no, csl_no in sweep_rows:
    print(f"sweep lam {lam_s}: r95 exact {r_ex} "
          f"normal {r_no} CSL@normal {csl_no:.6f}.")
for cv, r_ex, r_no, csl_no in laws:
    print(f"size CV {cv:.4f}: r95 exact {r_ex} "
          f"normal {r_no} CSL@normal {csl_no:.6f}.")
