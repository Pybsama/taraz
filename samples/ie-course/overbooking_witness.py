#!/usr/bin/env python3
"""Independent witness for overbooking.m (airline/hotel
overbooking: booking limit B for capacity C = 100,
fare f = 300, denied-boarding cost d = 800, show-up
probability q = 0.90; exact binomial expected profit,
marginal critical-fractile rule, no-overbooking and
naive ceil(C/q) benchmarks, normal approximation,
beta-binomial (alpha = 45, beta = 5) robustness, and
sensitivity to q and d).

Independent routes, deliberately different from the .m
(which walks the marginal rule to the optimum and
builds the beta-binomial pmf from gammaln):
(1) scipy.stats.binom / betabinom pmfs and a brute-
    force scan of every B in 50..160 for each optimum
    (base, beta-binomial, and every sensitivity row),
    so the marginal-rule optimum is confirmed by
    enumeration, not by the same rule.
(2) Exact rational check at B = C: profit 27000,
    spoilage 10, denied 0 by hand arithmetic.
(3) Seeded Monte Carlo (numpy default_rng(396),
    200,000 flights) at B_star, B_naive and under
    beta-binomial show-ups at B_bb: simulated mean
    profit and denied boardings must sit within
    5 standard errors of the exact values.
(4) Identities: Edenied - Espoil = Bq - C on the
    whole curve; marginal delta equals the differenced
    profit curve; delta changes sign exactly at
    B_star; P(S_B >= C) crosses f/(f+d) there.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import math
import os
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "overbooking.m"),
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


C, f, d, q = 100, 300.0, 800.0, 0.90
alpha, beta = 45.0, 5.0


def bin_stats(B, qq=q, dd=d):
    k = np.arange(B + 1)
    p = stats.binom.pmf(k, B, qq)
    boarded = np.minimum(k, C)
    denied = np.maximum(k - C, 0)
    spoil = np.maximum(C - k, 0)
    return [float((p * (f * boarded - dd * denied)).sum()),
            float((p * denied).sum()),
            float((p * spoil).sum()),
            float(p[k > C].sum()),
            float((p * boarded).sum()),
            float(p.sum())]


def bb_stats(B):
    k = np.arange(B + 1)
    p = stats.betabinom.pmf(k, B, alpha, beta)
    boarded = np.minimum(k, C)
    denied = np.maximum(k - C, 0)
    spoil = np.maximum(C - k, 0)
    return [float((p * (f * boarded - d * denied)).sum()),
            float((p * denied).sum()),
            float((p * spoil).sum()),
            float(p[k > C].sum()),
            float((p * boarded).sum()),
            float(p.sum())]


def brute_opt(qq=q, dd=d):
    Bs = range(50, 161)
    return max(Bs, key=lambda B: bin_stats(B, qq, dd)[0])


# curve and identities
curve = []
chk_pmf = chk_ident = 0.0
for B in range(100, 121):
    st = bin_stats(B)
    curve.append([B, st[0], st[1], st[2], st[3], st[4] / C])
    chk_pmf = max(chk_pmf, abs(st[5] - 1))
    chk_ident = max(chk_ident,
                    abs(st[1] - st[2] - (B * q - C)))
    check(close(st[1] - st[2], B * q - C, 1e-9),
          f"denied-spoil identity B={B}")
check(close(curve[0][1], 27000.0, 1e-12), "B=C profit hand 27000")
check(close(curve[0][3], 10.0, 1e-12), "B=C spoilage hand 10")
check(curve[0][2] == 0.0, "B=C denied hand 0")

# marginal rows and sign change at the optimum
marg = []
chk_marg = 0.0
for i, B in enumerate(range(100, 116)):
    p_ge = 1 - stats.binom.cdf(C - 1, B, q)
    delta = q * (f * (1 - p_ge) - d * p_ge)
    marg.append([B, float(p_ge), float(delta)])
    chk_marg = max(chk_marg,
                   abs(delta - (curve[i + 1][1]
                                - curve[i][1])))
    check(close(delta, curve[i + 1][1] - curve[i][1], 1e-9),
          f"marginal = profit diff B={B}")
crit = f / (f + d)
check(close(crit, 3 / 11, 1e-12), "crit fractile 3/11")

B_star = brute_opt()
profit_star = bin_stats(B_star)[0]
st_star = bin_stats(B_star)
check(B_star == 109, f"brute optimum {B_star}")
check(marg[B_star - 100 - 1][2] > 0 > marg[B_star - 100][2],
      "marginal delta sign change at B_star")
check(marg[B_star - 100 - 1][1] < crit
      < marg[B_star - 100][1],
      "P(S_B>=C) crosses crit at B_star")
check(max(range(100, 121),
          key=lambda B: curve[B - 100][1]) == B_star,
      "curve argmax is B_star")

st_noover = bin_stats(C)
B_naive = math.ceil(C / q)
st_naive = bin_stats(B_naive)
check(B_naive == 112, "naive limit 112")
check(profit_star > st_naive[0] > st_noover[0],
      "optimal > naive > no-overbooking profit")

# normal approximation, recomputed independently
B_norm = C
for B in range(C, 141):
    mu, sd = B * q, math.sqrt(B * q * (1 - q))
    if 1 - stats.norm.cdf((C - 0.5 - mu) / sd) < crit:
        B_norm = B + 1
mu_s, sd_s = B_star * q, math.sqrt(B_star * q * (1 - q))
z_s = (C - mu_s) / sd_s
edenied_norm = sd_s * (stats.norm.pdf(z_s)
                       - z_s * (1 - stats.norm.cdf(z_s)))
profit_norm = f * (mu_s - edenied_norm) - d * edenied_norm
check(B_norm == B_star, "normal-approx limit = exact")
check(abs(profit_norm - profit_star) < 100,
      "normal profit approx within 100 of exact")

# beta-binomial: brute optimum and variance inflation
bb_var_inflation = (alpha + beta + B_star) / (alpha + beta + 1)
check(close(alpha / (alpha + beta), q, 1e-12),
      "beta mean equals q")
B_bb = max(range(50, 161), key=lambda B: bb_stats(B)[0])
st_bb = bb_stats(B_bb)
st_bb_at_star = bb_stats(B_star)
st_bin_at_bb = bin_stats(B_bb)
check(B_bb == 107, f"beta-binomial optimum {B_bb}")
check(B_bb < B_star, "overdispersion lowers the limit")
check(st_bb[0] > st_bb_at_star[0],
      "bb optimum beats binomial limit under bb")
check(st_bb_at_star[1] > st_star[1],
      "more denied under bb at same limit")

# sensitivity by brute force
sens_q = []
for qq in (0.80, 0.85, 0.90, 0.95):
    b_i = brute_opt(qq=qq)
    sens_q.append([qq, b_i, bin_stats(b_i, qq)[0]])
check([r[1] for r in sens_q] == [121, 115, 109, 104],
      "sens q optima")
sens_d = []
for dd in (200.0, 400.0, 800.0, 1600.0, 3200.0):
    b_i = brute_opt(dd=dd)
    sens_d.append([dd, b_i, bin_stats(b_i, dd=dd)[0]])
check([r[1] for r in sens_d] == [112, 110, 109, 108, 107],
      "sens d optima")

# seeded Monte Carlo
rng = np.random.default_rng(396)
N_MC = 200_000
for B, exact, label in ((B_star, st_star, "B_star"),
                        (B_naive, st_naive, "B_naive")):
    S = rng.binomial(B, q, N_MC)
    prof = f * np.minimum(S, C) - d * np.maximum(S - C, 0)
    se = prof.std(ddof=1) / math.sqrt(N_MC)
    check(abs(prof.mean() - exact[0]) < 5 * se,
          f"MC profit {label}: {prof.mean():.1f} vs "
          f"{exact[0]:.1f} (5se {5 * se:.1f})")
    den = np.maximum(S - C, 0)
    se_d = den.std(ddof=1) / math.sqrt(N_MC)
    check(abs(den.mean() - exact[1]) < 5 * se_d,
          f"MC denied {label}")
q_draw = rng.beta(alpha, beta, N_MC)
S = rng.binomial(B_bb, q_draw)
prof = f * np.minimum(S, C) - d * np.maximum(S - C, 0)
se = prof.std(ddof=1) / math.sqrt(N_MC)
check(abs(prof.mean() - st_bb[0]) < 5 * se,
      f"MC bb profit {prof.mean():.1f} vs {st_bb[0]:.1f}")

# --- expected printed stream -----------------------------
def flat(mat):
    return [float(v) for r in mat for v in r]


expected = (
    [C, f, d, q, alpha, beta]
    + flat(curve) + flat(marg)
    + [crit, d / (f + d)]
    + [B_star, profit_star, st_star[1], st_star[2],
       st_star[3], st_star[4] / C]
    + [C, st_noover[0]]
    + [B_naive, st_naive[0], st_naive[1], st_naive[2]]
    + [profit_star - st_noover[0],
       100 * (profit_star - st_noover[0]) / st_noover[0],
       profit_star - st_naive[0]]
    + [B_norm, profit_norm, profit_norm - profit_star]
    + [bb_var_inflation, B_bb, st_bb[0], st_bb_at_star[0],
       st_bb[1], st_bb_at_star[1], st_bin_at_bb[0]]
    + flat(sens_q) + flat(sens_d)
    + [chk_pmf, chk_ident, chk_marg, st_bb[5] - 1])

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for i, (g, w) in enumerate(zip(v, expected)):
    check(close(g, w), f"printed[{i}] {g} != {w}")

print(f"OVERBOOKING: C={C} f={f:.0f} d={d:.0f} q={q} "
      f"B*={B_star} profit {profit_star:.2f} "
      f"(no-over {st_noover[0]:.2f}, naive B={B_naive} "
      f"{st_naive[0]:.2f}), Edenied {st_star[1]:.4f}, "
      f"Espoil {st_star[2]:.4f}, Pdenied {st_star[3]:.4f}, "
      f"load {st_star[4] / C:.4f}; B_norm={B_norm}, "
      f"B_bb={B_bb} profit_bb {st_bb[0]:.2f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
