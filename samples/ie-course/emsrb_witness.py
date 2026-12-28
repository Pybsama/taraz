#!/usr/bin/env python3
"""Independent witness for emsrb.m (airline revenue
management: EMSR-b seat protection after Belobaba, with
virtual nesting, against EMSR-a and no protection).

The instance (fares, means, standard deviations,
capacity) is parsed out of emsrb.m and cross-checked
against the constants below, so script and witness
cannot silently disagree about the data. Everything
else is recomputed independently from the specification
in the .m header, with scipy.stats.norm:

  * EMSR-b aggregation (mean, standard deviation,
    demand-weighted fare), fare ratios and protection
    levels, and EMSR-a pairwise protections;
  * the defining condition of every EMSR-b protection,
    P(D_bar > y(j)) = f(j+1) / f_bar, checked through
    the survival function rather than the quantile;
  * Littlewood's two-class rule as an exact special
    case: y(1) must equal the two-class protection, and
    a brute-force search over every integer protection
    for the two-class subproblem (classes 1 and 2 alone
    on a scarce 30-seat aircraft, mean demand 37, so
    protection actually binds) must peak within one
    seat of the rounded Littlewood level;
  * expected accepted seats, revenue and load under
    EMSR-b, EMSR-a and first-come-first-served, by
    propagating the remaining-seats distribution with
    an explicit (remaining x demand) transition table --
    a different construction from the .m slice updates;
  * a Monte Carlo simulation of the same booking
    process (fixed seed, 200000 flights, demand sampled
    as rounded/clipped normals, which is the same
    discretisation) whose mean revenue and load must
    agree with the exact propagation within four Monte
    Carlo standard errors;
  * both sensitivity tables (capacity, demand scale);
  * sanity: protections monotone, booking limits nested
    decreasing with b(1) = cap, demand pmfs and the
    remaining-seats distribution normalised at every
    step, expected accepted no more than expected
    demand, revenue and load identities, and the
    EMSR-a/EMSR-b ordering on this instance recorded
    from the numbers (a below b for j = 2, 3, 4, above
    for j = 5), not assumed as a theorem.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g). Each comparison and each certificate counts as
one check. Prints PASS n/n.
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
SRC = open(os.path.join(HERE, "emsrb.m"), encoding="utf-8").read()

# Expected raw data, cross-checked against emsrb.m.
FARES = np.array([1200, 900, 650, 450, 300, 180], dtype=float)
MU = np.array([15, 22, 30, 40, 50, 65], dtype=float)
SIGMA = np.array([5, 7, 9, 11, 13, 16], dtype=float)
CAP = 200
K = len(FARES)
CAPS = [170, 185, 200, 215, 230]
SCALES = [0.8, 0.9, 1.0, 1.1, 1.2]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- instance parsed from the .m, cross-checked -----------
def parse_vector(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    return [float(x) for x in m.group(1).replace("...", " ").split()]


check(parse_vector("f") == list(FARES), "fares in .m disagree")
check(parse_vector("mu") == list(MU), "means in .m disagree")
check(parse_vector("sigma") == list(SIGMA),
      "standard deviations in .m disagree")
m = re.search(r"^cap = (\d+);", SRC, re.M)
check(int(m.group(1)) == CAP, "capacity in .m disagrees")
check(parse_vector("caps") == [float(c) for c in CAPS],
      "capacity list in .m disagrees")
check(parse_vector("scales") == SCALES,
      "scale list in .m disagrees")

check(all(FARES[i] > FARES[i + 1] for i in range(K - 1)),
      "fares not strictly decreasing")
check(all(MU > 0) and all(SIGMA > 0),
      "means/standard deviations not positive")


# --- EMSR protections, recomputed -------------------------
def protections(f, mu, sigma):
    """Real-valued EMSR-b and EMSR-a protections plus the
    EMSR-b aggregation quantities, j = 1..K-1."""
    k = len(f)
    yb = np.zeros(k - 1)
    ya = np.zeros(k - 1)
    agg_mu = np.zeros(k - 1)
    agg_sigma = np.zeros(k - 1)
    f_bar = np.zeros(k - 1)
    for j in range(k - 1):
        agg_mu[j] = mu[:j + 1].sum()
        agg_sigma[j] = math.sqrt((sigma[:j + 1] ** 2).sum())
        f_bar[j] = (mu[:j + 1] * f[:j + 1]).sum() / agg_mu[j]
        yb[j] = norm.ppf(1 - f[j + 1] / f_bar[j],
                         agg_mu[j], agg_sigma[j])
        ya[j] = sum(norm.ppf(1 - f[j + 1] / f[i], mu[i], sigma[i])
                    for i in range(j + 1))
    return yb, ya, agg_mu, agg_sigma, f_bar


def integerize(y, cap):
    out, running = [], 0
    for v in y:
        v = min(max(math.ceil(v), 0), cap)
        running = max(running, v)
        out.append(running)
    return np.array(out, dtype=int)


yb, ya, agg_mu, agg_sigma, f_bar = protections(FARES, MU, SIGMA)
yb_int = integerize(yb, CAP)
ya_int = integerize(ya, CAP)
booking = np.array([CAP] + [CAP - yb_int[k - 1]
                            for k in range(1, K)])

# Defining condition, through the survival function.
for j in range(K - 1):
    check(close(norm.sf(yb[j], agg_mu[j], agg_sigma[j]),
                FARES[j + 1] / f_bar[j], 1e-9),
          f"EMSR-b condition fails at j={j + 1}")
    check(FARES[j + 1] < f_bar[j] <= FARES[0],
          f"weighted fare out of range at j={j + 1}")
# Littlewood exact case: j = 1 is the two-class rule.
littlewood = norm.ppf(1 - FARES[1] / FARES[0], MU[0], SIGMA[0])
check(close(yb[0], littlewood, 1e-12),
      "y(1) is not the Littlewood protection")
check(close(ya[0], littlewood, 1e-12),
      "EMSR-a y(1) is not the Littlewood protection")
check(close(norm.sf(littlewood, MU[0], SIGMA[0]),
            FARES[1] / FARES[0], 1e-12),
      "Littlewood condition P(D1 > y) = f2/f1 fails")
# Monotonicity and nesting.
check(all(yb[j] < yb[j + 1] for j in range(K - 2)),
      "EMSR-b protections not increasing")
check(all(yb_int[j] <= yb_int[j + 1] for j in range(K - 2)),
      "integer protections not nondecreasing")
check(booking[0] == CAP, "booking limit of class 1 is not cap")
check(all(booking[k] > booking[k + 1] for k in range(K - 1)),
      "booking limits not nested decreasing")
check(all(booking[k] == CAP - yb_int[k - 1] for k in range(1, K)),
      "booking limits are not cap minus protection")
# EMSR-a against EMSR-b on this instance: recorded from
# the numbers, in both directions.
check(all(ya[j] < yb[j] for j in (1, 2, 3)),
      "EMSR-a not below EMSR-b for j = 2, 3, 4")
check(ya[4] > yb[4], "EMSR-a not above EMSR-b for j = 5")


# --- expected outcome by explicit transition table --------
def demand_pmf(mu, sigma, cap):
    d = np.arange(cap + 1)
    pmf = norm.cdf(d + 0.5, mu, sigma) - norm.cdf(d - 0.5, mu, sigma)
    pmf[0] = norm.cdf(0.5, mu, sigma)
    pmf[cap] = 1 - norm.cdf(cap - 0.5, mu, sigma)
    return pmf


def expected_outcome(f, mu, sigma, cap, y_int):
    """Propagate P(remaining = r), classes booking low to
    high, through the full (r, d) table: class k accepts
    min(d, max(0, r - floor)), floor = y_int[k-1]."""
    k = len(f)
    p = np.zeros(cap + 1)
    p[cap] = 1.0
    acc = np.zeros(k)
    r_grid = np.arange(cap + 1)
    for cls in range(k - 1, -1, -1):
        floor_y = 0 if cls == 0 else int(y_int[cls - 1])
        pmf = demand_pmf(mu[cls], sigma[cls], cap)
        check(close(pmf.sum(), 1.0, 1e-12),
              f"demand pmf of class {cls + 1} not normalised")
        check(close(p.sum(), 1.0, 1e-12),
              f"remaining distribution not normalised "
              f"before class {cls + 1}")
        allowance = np.maximum(0, r_grid - floor_y)
        accepted = np.minimum(r_grid[None, :], allowance[:, None])
        # accepted[r, d]; expectation over r and d.
        acc[cls] = float(p @ accepted @ pmf)
        check(acc[cls] <= float(r_grid @ pmf) + 1e-9,
              f"expected accepted above expected demand, "
              f"class {cls + 1}")
        r_next = r_grid[:, None] - accepted
        pn = np.zeros(cap + 1)
        np.add.at(pn, r_next.ravel(),
                  (p[:, None] * pmf[None, :]).ravel())
        p = pn
    check(close(p.sum(), 1.0, 1e-12),
          "final remaining distribution not normalised")
    rev = float(f @ acc)
    load = cap - float(r_grid @ p)
    check(close(acc.sum(), load, 1e-9),
          "expected accepted does not sum to expected load")
    return acc, rev, load


acc_b, rev_b, load_b = expected_outcome(FARES, MU, SIGMA, CAP, yb_int)
acc_a, rev_a, load_a = expected_outcome(FARES, MU, SIGMA, CAP, ya_int)
acc_0, rev_0, load_0 = expected_outcome(
    FARES, MU, SIGMA, CAP, np.zeros(K - 1, dtype=int))
check(rev_b > rev_0, "EMSR-b does not beat no protection")
check(rev_b > rev_a, "EMSR-b does not beat EMSR-a here")
check(load_0 > load_b,
      "no protection does not fill more seats than EMSR-b")
check(all(acc_b[k] <= MU[k] + 1 for k in range(K)),
      "expected accepted implausibly above mean demand")

# Two-class brute force: classes 1 and 2 alone on a
# scarce 30-seat aircraft (mean demand 37; on the full
# 200 seats protection would never bind), every integer
# protection tried; the revenue peak must sit within
# one seat of the rounded Littlewood level.
CAP2 = 30
rev_by_y = []
for y in range(CAP2 + 1):
    _, rev_y, _ = expected_outcome(FARES[:2], MU[:2], SIGMA[:2],
                                   CAP2, np.array([y]))
    rev_by_y.append(rev_y)
best_y = int(np.argmax(rev_by_y))
check(abs(best_y - math.ceil(littlewood)) <= 1,
      f"two-class brute-force optimum y={best_y}, Littlewood "
      f"ceil {math.ceil(littlewood)}")
check(rev_by_y[best_y] >= rev_by_y[0],
      "two-class protection does not beat no protection")

# --- Monte Carlo cross-check of the exact propagation -----
rng = np.random.default_rng(20261225)
n_sim = 200_000
remaining = np.full(n_sim, CAP, dtype=float)
sim_rev = np.zeros(n_sim)
for cls in range(K - 1, -1, -1):
    floor_y = 0 if cls == 0 else int(yb_int[cls - 1])
    demand = np.clip(np.round(rng.normal(MU[cls], SIGMA[cls],
                                         n_sim)), 0, CAP)
    accepted = np.minimum(demand,
                          np.maximum(0, remaining - floor_y))
    sim_rev += FARES[cls] * accepted
    remaining -= accepted
sim_load = CAP - remaining
se_rev = sim_rev.std(ddof=1) / math.sqrt(n_sim)
se_load = sim_load.std(ddof=1) / math.sqrt(n_sim)
check(abs(sim_rev.mean() - rev_b) <= 4 * se_rev,
      f"Monte Carlo revenue {sim_rev.mean():.2f} vs exact "
      f"{rev_b:.2f} (4 SE = {4 * se_rev:.2f})")
check(abs(sim_load.mean() - load_b) <= 4 * se_load,
      f"Monte Carlo load {sim_load.mean():.3f} vs exact "
      f"{load_b:.3f} (4 SE = {4 * se_load:.3f})")

# --- sensitivity tables ------------------------------------
cap_rows = []
for cap_c in CAPS:
    y_int_c = integerize(yb, cap_c)
    _, rev_c, load_c = expected_outcome(FARES, MU, SIGMA,
                                        cap_c, y_int_c)
    cap_rows.append((cap_c, cap_c - y_int_c[K - 2], rev_c,
                     load_c, 100 * load_c / cap_c))
check(all(cap_rows[i][2] < cap_rows[i + 1][2]
          for i in range(len(CAPS) - 1)),
      "expected revenue not increasing in capacity")
check(all(cap_rows[i][1] < cap_rows[i + 1][1]
          for i in range(len(CAPS) - 1)),
      "lowest booking limit not increasing in capacity")

scale_rows = []
for scale in SCALES:
    mu_s, sigma_s = scale * MU, scale * SIGMA
    yb_s, _, _, _, _ = protections(FARES, mu_s, sigma_s)
    y_int_s = integerize(yb_s, CAP)
    _, rev_s, load_s = expected_outcome(FARES, mu_s, sigma_s,
                                        CAP, y_int_s)
    scale_rows.append((scale, yb_s, CAP - y_int_s[K - 2],
                       rev_s, load_s))
check(all(scale_rows[i][3] < scale_rows[i + 1][3]
          for i in range(len(SCALES) - 1)),
      "expected revenue not increasing in demand scale")
check(all(scale_rows[i][1][K - 2] < scale_rows[i + 1][1][K - 2]
          for i in range(len(SCALES) - 1)),
      "deepest protection not increasing in demand scale")
check(scale_rows[-1][1][K - 2] > CAP
      and scale_rows[-1][2] == 0,
      "scale 1.2 clamp does not shut class K out")

# --- expected printed stream, rebuilt from the rules ------
expected = [K, CAP] + list(FARES) + list(MU) + list(SIGMA)
expected += [MU.sum(), math.sqrt((SIGMA ** 2).sum())]
for j in range(K - 1):
    expected += [agg_mu[j], agg_sigma[j], f_bar[j],
                 FARES[j + 1] / f_bar[j],
                 1 - FARES[j + 1] / f_bar[j],
                 yb[j], yb_int[j], ya[j], ya_int[j]]
expected += list(booking)
expected += list(acc_b)
expected += list(FARES * acc_b)
expected += [rev_b, load_b, 100 * load_b / CAP, CAP - load_b]
expected += [rev_a, load_a, rev_0, load_0]
expected += [rev_b - rev_0, 100 * (rev_b / rev_0 - 1), rev_b - rev_a]
for row in cap_rows:
    expected += list(row)
for scale, yb_s, b_last, rev_s, load_s in scale_rows:
    expected += [scale] + list(yb_s) + [b_last, rev_s, load_s]

out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "emsrb.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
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
      f"the independent recomputation (EMSR-b aggregation "
      f"and protections, EMSR-a, booking limits, expected "
      f"accepted/revenue/load by explicit transition table, "
      f"both sensitivity tables; integers exact, other "
      f"values rel. tol. 1e-6), plus certificates: the "
      f"EMSR-b condition P(D_bar > y) = f(j+1)/f_bar via "
      f"the survival function at every j; Littlewood "
      f"two-class case exact (y(1) = {littlewood:.4f}, "
      f"brute-force integer optimum y = {best_y} over all "
      f"{CAP2 + 1} protections on {CAP2} seats); "
      f"Monte Carlo ({n_sim} "
      f"flights, seed 20261225) revenue "
      f"{sim_rev.mean():.2f} vs exact {rev_b:.2f} within "
      f"4 SE = {4 * se_rev:.2f}, load {sim_load.mean():.3f} "
      f"vs {load_b:.3f} within 4 SE = {4 * se_load:.3f}; "
      f"protections monotone, booking limits nested, pmfs "
      f"normalised at every step.")
print(f"Instance: {K} classes, fares "
      f"{[int(x) for x in FARES]}, mean demands "
      f"{[int(x) for x in MU]} (total {MU.sum():.0f}) "
      f"against cap {CAP}. EMSR-b protections (real) "
      f"{[round(float(y), 3) for y in yb]}, whole seats "
      f"{list(yb_int)}; booking limits {list(booking)}. "
      f"EMSR-a protections {[round(float(y), 3) for y in ya]} "
      f"(below EMSR-b for j = 2, 3, 4, above for j = 5).")
print(f"Expected outcome: EMSR-b revenue {rev_b:.2f}, load "
      f"{load_b:.3f} ({100 * load_b / CAP:.4f}%), accepted "
      f"{[round(float(a), 3) for a in acc_b]}; EMSR-a "
      f"revenue {rev_a:.2f}, load {load_a:.3f}; no "
      f"protection revenue {rev_0:.2f}, load {load_0:.3f}. "
      f"Protection is worth {rev_b - rev_0:.2f} "
      f"({100 * (rev_b / rev_0 - 1):.4f}%) over first come "
      f"first served while flying "
      f"{load_0 - load_b:.3f} fewer expected passengers; "
      f"EMSR-b beats EMSR-a by only {rev_b - rev_a:.2f} "
      f"on this instance.")
print(f"Sensitivity: capacity "
      f"{[(r[0], round(r[2], 2)) for r in cap_rows]}; "
      f"demand scale "
      f"{[(r[0], round(r[3], 2), int(r[2])) for r in scale_rows]} "
      f"(scale, revenue, lowest booking limit; at scale "
      f"1.2 raw y(5) = {scale_rows[-1][1][K - 2]:.3f} > cap "
      f"and class {K} is shut out).")
