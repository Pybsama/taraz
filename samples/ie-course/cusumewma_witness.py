#!/usr/bin/env python3
"""Independent witness for cusumewma.m (tabular CUSUM
and EWMA control-chart design at ARL0 = 370, ARL
profiles over a shift grid, grid-search optima for a
1-sigma shift, one seeded Phase-II run).

The design constants are parsed out of cusumewma.m and
cross-checked against the constants below, so script
and witness cannot silently disagree about the setup.
The .m script is run through the Taraz CLI (mr.py) and
every printed number is compared against a recomputation
with the same discretisation (m_cusum = 40 bins plus the
exact atom at 0, m_ewma = 41 bins; integers exactly,
other values to 1e-6 relative; the script prints %.10g).
That comparison verifies the Taraz implementation; the
numbers themselves are then certified independently:

  * finer discretisation: every ARL in the shift table
    recomputed with m = 200 (CUSUM) / 201 (EWMA) bins
    must agree with the script values to 1.5% (the
    coarse-grid bias is largest at delta = 0), and the
    fine-grid ARL0 of both designed charts must lie
    within 1.5% of the 370 target;
  * published tables: CUSUM k = 0.5, h = 4 and h = 5
    ARLs at delta = 0, 0.5, 1 against Montgomery,
    Introduction to Statistical Quality Control,
    Table 9.3 (168, 26.6, 8.38 and 465, 38.0, 10.4);
    EWMA lambda = 0.2, L = 2.86 ARLs at delta = 0, 0.5,
    1, 1.5, 2, 3 against the normal-theory row of
    Borror, Montgomery and Runger (1999), Robustness of
    the EWMA control chart to nonnormality, Journal of
    Quality Technology 31(3) (370.5, 36.2, 9.8, 5.2,
    3.6, 2.3). Fine-grid values must match the tables
    to 1%;
  * Monte Carlo of the exact two-sided charts (both
    CUSUM sums tracked, no harmonic approximation;
    fixed seeds): 20000 runs at delta = 0 and 50000 at
    delta = 1 for each designed chart, mean run length
    within four Monte Carlo standard errors of the
    fine-grid ARL. This also certifies the harmonic
    two-sided CUSUM approximation at these parameters;
  * the grid search redone on the fine discretisation
    (h and L re-bisected to ARL0 = 370 at every grid
    point): the optima must be the same grid points
    the script reports, with ARL(1) agreeing to 1%,
    and every grid point's fine ARL0 within 1.5% of
    370, so the constraint ARL0 >= 370 holds up to
    discretisation error;
  * Shewhart ARLs from the geometric closed form via
    the survival function (a different expression from
    the script's), ARL0 = 370.398, and the recorded
    ordering: CUSUM and EWMA both beat Shewhart for
    delta <= 2 and both lose at delta = 3; EWMA beats
    CUSUM at delta = 0.25, 1, 1.5, 2, 3 and loses at
    delta = 0.5 (read from the numbers, not assumed);
  * the Phase-II stream reproduced from the seed
    (Taraz rng(seed) is numpy default_rng(seed), so the
    stream is identical by construction; the chart
    recursions, signal indices and delays are recomputed
    here), with no signal before the shift at sample 50;
  * sanity: transition rows substochastic, ARL
    decreasing in delta and increasing in h and L.

Each comparison and each certificate counts as one
check. Prints PASS n/n.
"""
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "cusumewma.m"), encoding="utf-8").read()

# Expected setup, cross-checked against cusumewma.m.
DELTAS = [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0]
K_CUSUM = 0.5
LAMBDA_EWMA = 0.2
ARL_TARGET = 370.0
M_CUSUM = 40
M_EWMA = 41
K_GRID = [round(0.1 * i, 10) for i in range(1, 11)]
LAMBDA_GRID = [round(0.05 * i, 10) for i in range(1, 11)]
SEED = 20261225
SHIFT_AT = 50
SHIFT_SIZE = 1.0
N_MAX = 200

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- setup parsed from the .m, cross-checked --------------
def parse_vector(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    return [float(x) for x in m.group(1).replace("...", " ").split()]


def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


def parse_grid(name):
    m = re.search(rf"^{name} = ([0-9.]+):([0-9.]+):([0-9.]+);",
                  SRC, re.M)
    lo, step, hi = (float(m.group(i)) for i in (1, 2, 3))
    n = int(round((hi - lo) / step)) + 1
    return [round(lo + step * i, 10) for i in range(n)]


check(parse_vector("deltas") == DELTAS, "delta grid in .m disagrees")
check(parse_scalar("k_cusum") == K_CUSUM, "k in .m disagrees")
check(parse_scalar("lambda_ewma") == LAMBDA_EWMA,
      "lambda in .m disagrees")
check(parse_scalar("arl_target") == ARL_TARGET,
      "ARL target in .m disagrees")
check(parse_scalar("m_cusum") == M_CUSUM, "m_cusum in .m disagrees")
check(parse_scalar("m_ewma") == M_EWMA, "m_ewma in .m disagrees")
check(parse_grid("k_grid") == K_GRID, "k grid in .m disagrees")
check(parse_grid("lambda_grid") == LAMBDA_GRID,
      "lambda grid in .m disagrees")
check(parse_scalar("seed") == SEED, "seed in .m disagrees")
check(parse_scalar("shift_at") == SHIFT_AT,
      "shift sample in .m disagrees")
check(parse_scalar("shift_size") == SHIFT_SIZE,
      "shift size in .m disagrees")
check(parse_scalar("n_max") == N_MAX, "run cap in .m disagrees")


# --- ARL machinery, rebuilt from the specification --------
def cusum_transition(k, h, delta, m):
    w = h / m
    u = np.concatenate([[0.0], (np.arange(m) + 0.5) * w])
    edges = np.arange(m + 1) * w
    q = np.zeros((m + 1, m + 1))
    q[:, 0] = norm.cdf(k - u - delta)
    q[:, 1:] = (norm.cdf(edges[1:][None, :] - u[:, None] + k - delta)
                - norm.cdf(edges[:-1][None, :] - u[:, None]
                           + k - delta))
    return q


def cusum_one_sided(k, h, delta, m):
    q = cusum_transition(k, h, delta, m)
    a = np.linalg.solve(np.eye(m + 1) - q, np.ones(m + 1))
    return a[0]


def siegmund_arl(k, h, delta):
    theta = delta - k
    b = h + 1.166
    return (math.exp(-2 * theta * b) + 2 * theta * b - 1) \
        / (2 * theta ** 2)


def cusum_arl(k, h, delta, m):
    if delta > 0 and (k + delta) * (h + 1.166) > 12:
        up = cusum_one_sided(k, h, delta, m)
        down = siegmund_arl(k, h, -delta)
    elif delta < 0 and (k - delta) * (h + 1.166) > 12:
        up = siegmund_arl(k, h, delta)
        down = cusum_one_sided(k, h, -delta, m)
    else:
        up = cusum_one_sided(k, h, delta, m)
        down = cusum_one_sided(k, h, -delta, m)
    return 1.0 / (1.0 / up + 1.0 / down)


def ewma_transition(lam, limit_l, delta, m):
    big_h = limit_l * math.sqrt(lam / (2 - lam))
    edges = np.linspace(-big_h, big_h, m + 1)
    z = (edges[:-1] + edges[1:]) / 2
    q = (norm.cdf((edges[1:][None, :] - (1 - lam) * z[:, None]) / lam
                  - delta)
         - norm.cdf((edges[:-1][None, :] - (1 - lam) * z[:, None])
                    / lam - delta))
    return q, edges


def ewma_arl(lam, limit_l, delta, m):
    q, edges = ewma_transition(lam, limit_l, delta, m)
    a = np.linalg.solve(np.eye(m) - q, np.ones(m))
    p0 = (norm.cdf(edges[1:] / lam - delta)
          - norm.cdf(edges[:-1] / lam - delta))
    return 1.0 + float(p0 @ a)


def shewhart_arl(delta):
    # Survival-function form, unlike the script's cdf form.
    p = norm.sf(3 - delta) + norm.cdf(-3 - delta)
    return 1.0 / p


def design_h(k, target, m):
    lo, hi = 0.1, 1.0
    while cusum_arl(k, hi, 0.0, m) < target:
        lo, hi = hi, hi * 2
    for _ in range(30):
        mid = (lo + hi) / 2
        if cusum_arl(k, mid, 0.0, m) < target:
            lo = mid
        else:
            hi = mid
    return hi


def design_l(lam, target, m):
    lo, hi = 0.1, 5.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if ewma_arl(lam, mid, 0.0, m) < target:
            lo = mid
        else:
            hi = mid
    return hi


# Transition sanity on the designed charts.
h_star = design_h(K_CUSUM, ARL_TARGET, M_CUSUM)
l_star = design_l(LAMBDA_EWMA, ARL_TARGET, M_EWMA)
h_limit = l_star * math.sqrt(LAMBDA_EWMA / (2 - LAMBDA_EWMA))
for label, q in (("CUSUM", cusum_transition(K_CUSUM, h_star, 0.0,
                                            M_CUSUM)),
                 ("EWMA", ewma_transition(LAMBDA_EWMA, l_star, 0.0,
                                          M_EWMA)[0])):
    check(bool((q >= -1e-15).all()), f"{label} transition negative")
    check(bool((q.sum(axis=1) <= 1 + 1e-12).all()),
          f"{label} transition row above 1")
    check(bool((q.sum(axis=1) > 0).all()),
          f"{label} transition row empty")
    # The starting state (atom 0 for CUSUM, centre bin
    # for EWMA) almost never signals in one step.
    start_row = 0 if label == "CUSUM" else q.shape[0] // 2
    check(q[start_row].sum() > 0.99,
          f"{label} starting row signals too easily")

cusum_arl0 = cusum_arl(K_CUSUM, h_star, 0.0, M_CUSUM)
ewma_arl0 = ewma_arl(LAMBDA_EWMA, l_star, 0.0, M_EWMA)
check(cusum_arl0 >= ARL_TARGET, "designed CUSUM ARL0 below target")
check(ewma_arl0 >= ARL_TARGET, "designed EWMA ARL0 below target")
check(abs(h_star - 4.77) < 0.02,
      f"designed h {h_star:.4f} not near literature 4.77")
check(abs(l_star - 2.86) < 0.01,
      f"designed L {l_star:.4f} not near literature 2.86")
# Monotonicity spot checks.
check(cusum_arl(K_CUSUM, h_star - 0.5, 0.0, M_CUSUM) < cusum_arl0
      < cusum_arl(K_CUSUM, h_star + 0.5, 0.0, M_CUSUM),
      "CUSUM ARL0 not increasing in h")
check(ewma_arl(LAMBDA_EWMA, l_star - 0.2, 0.0, M_EWMA) < ewma_arl0
      < ewma_arl(LAMBDA_EWMA, l_star + 0.2, 0.0, M_EWMA),
      "EWMA ARL0 not increasing in L")

table = [(d,
          cusum_arl(K_CUSUM, h_star, d, M_CUSUM),
          ewma_arl(LAMBDA_EWMA, l_star, d, M_EWMA),
          shewhart_arl(d)) for d in DELTAS]
for col, name in ((1, "CUSUM"), (2, "EWMA"), (3, "Shewhart")):
    check(all(table[i][col] > table[i + 1][col]
              for i in range(len(DELTAS) - 1)),
          f"{name} ARL not decreasing in delta")
check(close(shewhart_arl(0.0), 370.3983473, 1e-7),
      "Shewhart ARL0 is not 370.398")
for d, c_arl, e_arl, s_arl in table:
    if 0 < d <= 2:
        check(c_arl < s_arl and e_arl < s_arl,
              f"CUSUM/EWMA do not beat Shewhart at delta={d}")
check(table[-1][1] > table[-1][3] and table[-1][2] > table[-1][3],
      "CUSUM/EWMA do not lose to Shewhart at delta=3")
ewma_wins = [d for d, c_arl, e_arl, _ in table[1:] if e_arl < c_arl]
check(ewma_wins == [0.25, 1.0, 1.5, 2.0, 3.0],
      f"EWMA-vs-CUSUM ordering changed: {ewma_wins}")

# Reference designs at the script discretisation.
ref_cusum = [(hh, [cusum_arl(K_CUSUM, hh, d, M_CUSUM)
                   for d in (0.0, 0.5, 1.0)]) for hh in (4.0, 5.0)]
ref_ewma = [ewma_arl(LAMBDA_EWMA, 2.86, d, M_EWMA)
            for d in (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)]

# Grid search at the script discretisation.
k_rows = []
for kg in K_GRID:
    hg = design_h(kg, ARL_TARGET, M_CUSUM)
    k_rows.append((kg, hg, cusum_arl(kg, hg, 0.0, M_CUSUM),
                   cusum_arl(kg, hg, 1.0, M_CUSUM)))
best_k = min(k_rows, key=lambda r: r[3])
lam_rows = []
for lg in LAMBDA_GRID:
    big_l = design_l(lg, ARL_TARGET, M_EWMA)
    lam_rows.append((lg, big_l, ewma_arl(lg, big_l, 0.0, M_EWMA),
                     ewma_arl(lg, big_l, 1.0, M_EWMA)))
best_lam = min(lam_rows, key=lambda r: r[3])
check(all(r[2] >= ARL_TARGET for r in k_rows + lam_rows),
      "a grid point violates ARL0 >= 370 at script discretisation")

# --- independent certification: fine discretisation -------
M_CUSUM_FINE = 200
M_EWMA_FINE = 201
fine_table = [(d,
               cusum_arl(K_CUSUM, h_star, d, M_CUSUM_FINE),
               ewma_arl(LAMBDA_EWMA, l_star, d, M_EWMA_FINE))
              for d in DELTAS]
for (d, c_arl, e_arl, _), (_, c_fine, e_fine) in zip(table,
                                                     fine_table):
    check(abs(c_fine - c_arl) <= 0.015 * c_fine,
          f"fine CUSUM ARL at delta={d}: {c_fine:.4f} vs "
          f"script {c_arl:.4f}")
    check(abs(e_fine - e_arl) <= 0.015 * e_fine,
          f"fine EWMA ARL at delta={d}: {e_fine:.4f} vs "
          f"script {e_arl:.4f}")
check(abs(fine_table[0][1] - ARL_TARGET) <= 0.015 * ARL_TARGET,
      "fine CUSUM ARL0 not within 1.5% of 370")
check(abs(fine_table[0][2] - ARL_TARGET) <= 0.015 * ARL_TARGET,
      "fine EWMA ARL0 not within 1.5% of 370")

# Published tables against the fine discretisation.
montgomery = {4.0: [168.0, 26.6, 8.38], 5.0: [465.0, 38.0, 10.4]}
for hh, published in montgomery.items():
    for d, pub in zip((0.0, 0.5, 1.0), published):
        got = cusum_arl(K_CUSUM, hh, d, M_CUSUM_FINE)
        check(abs(got - pub) <= 0.01 * pub,
              f"CUSUM h={hh} delta={d}: fine {got:.3f} vs "
              f"Montgomery Table 9.3 {pub}")
borror = [370.5, 36.2, 9.8, 5.2, 3.6, 2.3]
for d, pub in zip((0.0, 0.5, 1.0, 1.5, 2.0, 3.0), borror):
    got = ewma_arl(LAMBDA_EWMA, 2.86, d, M_EWMA_FINE)
    check(abs(got - pub) <= 0.01 * pub,
          f"EWMA L=2.86 delta={d}: fine {got:.3f} vs "
          f"Borror et al. {pub}")

# --- independent certification: exact two-sided Monte Carlo
def mc_cusum(k, h, delta, n, seed):
    rng = np.random.default_rng(seed)
    cp = np.zeros(n)
    cm = np.zeros(n)
    rl = np.zeros(n, dtype=int)
    active = np.ones(n, dtype=bool)
    t = 0
    while active.any():
        t += 1
        idx = np.where(active)[0]
        x = rng.standard_normal(len(idx)) + delta
        cp[idx] = np.maximum(0.0, cp[idx] + x - k)
        cm[idx] = np.maximum(0.0, cm[idx] - x - k)
        hit = idx[(cp[idx] > h) | (cm[idx] > h)]
        rl[hit] = t
        active[hit] = False
    return rl.mean(), rl.std(ddof=1) / math.sqrt(n)


def mc_ewma(lam, limit_l, delta, n, seed):
    rng = np.random.default_rng(seed)
    big_h = limit_l * math.sqrt(lam / (2 - lam))
    z = np.zeros(n)
    rl = np.zeros(n, dtype=int)
    active = np.ones(n, dtype=bool)
    t = 0
    while active.any():
        t += 1
        idx = np.where(active)[0]
        x = rng.standard_normal(len(idx)) + delta
        z[idx] = (1 - lam) * z[idx] + lam * x
        hit = idx[np.abs(z[idx]) > big_h]
        rl[hit] = t
        active[hit] = False
    return rl.mean(), rl.std(ddof=1) / math.sqrt(n)


mc = {}
for name, fn, args0, fine0, fine1 in (
        ("CUSUM", mc_cusum, (K_CUSUM, h_star),
         fine_table[0][1], fine_table[3][1]),
        ("EWMA", mc_ewma, (LAMBDA_EWMA, l_star),
         fine_table[0][2], fine_table[3][2])):
    mean0, se0 = fn(*args0, 0.0, 20000, 777001)
    mean1, se1 = fn(*args0, 1.0, 50000, 777002)
    mc[name] = (mean0, se0, mean1, se1)
    check(abs(mean0 - fine0) <= 4 * se0,
          f"{name} MC ARL0 {mean0:.2f} vs fine {fine0:.2f} "
          f"(4 SE = {4 * se0:.2f})")
    check(abs(mean1 - fine1) <= 4 * se1,
          f"{name} MC ARL(1) {mean1:.3f} vs fine {fine1:.3f} "
          f"(4 SE = {4 * se1:.3f})")

# --- grid search redone on a finer discretisation ---------
M_GRID_CUSUM = 120
M_GRID_EWMA = 121
fine_k_rows = []
for kg in K_GRID:
    hg = design_h(kg, ARL_TARGET, M_GRID_CUSUM)
    fine_k_rows.append((kg, hg, cusum_arl(kg, hg, 0.0,
                                          M_GRID_CUSUM),
                        cusum_arl(kg, hg, 1.0, M_GRID_CUSUM)))
fine_best_k = min(fine_k_rows, key=lambda r: r[3])
fine_lam_rows = []
for lg in LAMBDA_GRID:
    big_l = design_l(lg, ARL_TARGET, M_GRID_EWMA)
    fine_lam_rows.append((lg, big_l,
                          ewma_arl(lg, big_l, 0.0, M_GRID_EWMA),
                          ewma_arl(lg, big_l, 1.0, M_GRID_EWMA)))
fine_best_lam = min(fine_lam_rows, key=lambda r: r[3])
check(fine_best_k[0] == best_k[0],
      f"fine-grid CUSUM optimum k={fine_best_k[0]} vs "
      f"script {best_k[0]}")
check(fine_best_lam[0] == best_lam[0],
      f"fine-grid EWMA optimum lambda={fine_best_lam[0]} vs "
      f"script {best_lam[0]}")
check(abs(fine_best_k[3] - best_k[3]) <= 0.01 * fine_best_k[3],
      "fine-grid CUSUM optimum ARL(1) disagrees with script")
check(abs(fine_best_lam[3] - best_lam[3]) <= 0.01 * fine_best_lam[3],
      "fine-grid EWMA optimum ARL(1) disagrees with script")
for row in fine_k_rows + fine_lam_rows:
    check(abs(row[2] - ARL_TARGET) <= 0.015 * ARL_TARGET,
          f"fine grid point {row[0]} ARL0 {row[2]:.2f} "
          f"not within 1.5% of 370")
# Optima are interior grid points with worse neighbours.
check(0 < K_GRID.index(best_k[0]) < len(K_GRID) - 1,
      "CUSUM optimum not interior to the k grid")
check(0 < LAMBDA_GRID.index(best_lam[0]) < len(LAMBDA_GRID) - 1,
      "EWMA optimum not interior to the lambda grid")

# --- Phase-II stream, chart logic recomputed --------------
rng = np.random.default_rng(SEED)
x = rng.standard_normal(N_MAX)
x[SHIFT_AT - 1:] += SHIFT_SIZE
cp = cm = z = 0.0
sig = {"cusum": (0, 0.0), "ewma": (0, 0.0), "shewhart": (0, 0.0)}
for i, xi in enumerate(x, start=1):
    cp = max(0.0, cp + xi - K_CUSUM)
    cm = max(0.0, cm - xi - K_CUSUM)
    z = (1 - LAMBDA_EWMA) * z + LAMBDA_EWMA * xi
    if sig["cusum"][0] == 0 and max(cp, cm) > h_star:
        sig["cusum"] = (i, max(cp, cm))
    if sig["ewma"][0] == 0 and abs(z) > h_limit:
        sig["ewma"] = (i, z)
    if sig["shewhart"][0] == 0 and abs(xi) > 3:
        sig["shewhart"] = (i, float(xi))
for name in sig:
    check(sig[name][0] >= SHIFT_AT,
          f"{name} signalled before the shift "
          f"(sample {sig[name][0]})")
    check(sig[name][0] > 0, f"{name} never signalled")

# --- expected printed stream, rebuilt from the rules ------
expected = [ARL_TARGET, K_CUSUM, LAMBDA_EWMA, h_star, cusum_arl0,
            l_star, h_limit, ewma_arl0]
for row in table:
    expected += list(row)
for hh, arls in ref_cusum:
    expected += [hh] + arls
expected += [2.86] + ref_ewma
for row in k_rows:
    expected += list(row)
expected += list(best_k)
for row in lam_rows:
    expected += list(row)
expected += list(best_lam)
expected += [SEED, SHIFT_AT, SHIFT_SIZE, N_MAX,
             float(x[:SHIFT_AT - 1].mean()),
             float(x[SHIFT_AT - 1:SHIFT_AT + 20].mean())]
for name in ("cusum", "ewma", "shewhart"):
    idx, stat = sig[name]
    expected += [idx, idx - SHIFT_AT + 1, stat]

out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "cusumewma.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, expected {len(expected)}")
for pos, (got, want) in enumerate(zip(printed, expected)):
    if float(want).is_integer():
        check(got == want,
              f"value {pos}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {pos}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value matches "
      f"the recomputation at the script discretisation "
      f"(m_cusum={M_CUSUM}, m_ewma={M_EWMA}; integers exact, "
      f"other values rel. tol. 1e-6), plus certificates: "
      f"fine discretisation (m={M_CUSUM_FINE}/{M_EWMA_FINE}) "
      f"agrees with every table ARL to 1.5% and puts both "
      f"designed ARL0 within 1.5% of 370 "
      f"(CUSUM {fine_table[0][1]:.2f}, EWMA "
      f"{fine_table[0][2]:.2f}); published tables matched to "
      f"1% on the fine grid (Montgomery Table 9.3 CUSUM "
      f"k=0.5 h=4/h=5; Borror-Montgomery-Runger 1999 EWMA "
      f"lambda=0.2 L=2.86); exact two-sided Monte Carlo "
      f"(20000 runs at delta=0, 50000 at delta=1) within "
      f"4 SE of the fine ARLs (CUSUM {mc['CUSUM'][0]:.1f}/"
      f"{mc['CUSUM'][2]:.3f}, EWMA {mc['EWMA'][0]:.1f}/"
      f"{mc['EWMA'][2]:.3f}); grid search redone fine "
      f"(m={M_GRID_CUSUM}/{M_GRID_EWMA}) keeps the same "
      f"optima; no Phase-II signal before sample {SHIFT_AT}.")
print(f"Design: CUSUM k={K_CUSUM}, h={h_star:.4f} "
      f"(ARL0 {cusum_arl0:.2f} script / {fine_table[0][1]:.2f} "
      f"fine); EWMA lambda={LAMBDA_EWMA}, L={l_star:.4f}, "
      f"H={h_limit:.4f} (ARL0 {ewma_arl0:.2f} script / "
      f"{fine_table[0][2]:.2f} fine); Shewhart 3-sigma "
      f"ARL0 {shewhart_arl(0.0):.3f}.")
print("ARL table (delta, CUSUM, EWMA, Shewhart): "
      + "; ".join(f"{d:g}: {c:.3f}/{e:.3f}/{s:.3f}"
                  for d, c, e, s in table))
print(f"Grid optima for delta=1 at ARL0>=370: CUSUM "
      f"k={best_k[0]:g}, h={best_k[1]:.4f}, ARL(1)={best_k[3]:.3f} "
      f"(fine {fine_best_k[3]:.3f}); EWMA "
      f"lambda={best_lam[0]:g}, L={best_lam[1]:.4f}, "
      f"ARL(1)={best_lam[3]:.3f} (fine {fine_best_lam[3]:.3f}). "
      f"Standard designs at delta=1: CUSUM "
      f"{table[3][1]:.3f}, EWMA {table[3][2]:.3f}, Shewhart "
      f"{table[3][3]:.3f}.")
print(f"Phase-II run (seed {SEED}, shift {SHIFT_SIZE:g} from "
      f"sample {SHIFT_AT}, pre mean "
      f"{x[:SHIFT_AT - 1].mean():.3f}, samples "
      f"{SHIFT_AT}..{SHIFT_AT + 20} mean "
      f"{x[SHIFT_AT - 1:SHIFT_AT + 20].mean():.3f}): CUSUM "
      f"signals at {sig['cusum'][0]} (delay "
      f"{sig['cusum'][0] - SHIFT_AT + 1}), EWMA at "
      f"{sig['ewma'][0]} (delay {sig['ewma'][0] - SHIFT_AT + 1}), "
      f"Shewhart at {sig['shewhart'][0]} (delay "
      f"{sig['shewhart'][0] - SHIFT_AT + 1}).")
