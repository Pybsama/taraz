#!/usr/bin/env python3
"""Independent witness for shapley.m (cooperative
cost allocation by the Shapley value for a
joint-replenishment / shared-warehouse cost game:
five heterogeneous departments, characteristic
function c(S) = sqrt(2 (K0 + sum_{i in S} k_i)
* sum_{i in S} h_i D_i) from the optimal common
order cycle; Shapley against equal and
proportional-to-demand splits, core test,
marginal-contribution table, fairness axioms,
sensitivity.  After Shapley 1953 and 1971, and
Meca et al., "Inventory games", 2004).

Different route from the .m throughout.  The .m
enumerates subsets with the factorial weights
|S|! (n-|S|-1)! / n!; here the Shapley value is
the average marginal contribution over all 120
arrival permutations, and a seeded Monte Carlo
over 20000 sampled permutations estimates it a
second way.  Coalition costs are rebuilt from
itertools subsets, and the closed form is itself
checked against numerical minimisation of the
annual cost over the cycle length T for every
coalition.  The core verdict is cross-checked
with a least-core linear program (scipy linprog,
HiGHS): the smallest achievable largest excess
over all efficient allocations.

Structural claims checked, not just numbers:
grand cost 4525.70 against 8815.47 stand-alone,
a 48.66% cooperation saving; Shapley
(1077.75, 1431.72, 430.17, 516.29, 1069.77) puts
the largest share on department 2 (31.6%), not
on the largest-demand department 1 (23.8%),
because holding weight and minor setup, not
demand, drive the joint cost; every department
saves 40-61% against stand-alone; Shapley is in
the core with minimum slack 217.47 (tightest
coalition {1,2,4,5}), while the equal split is
blocked by 4 coalitions (worst excess 132.30)
and the proportional split by 8 (worst 713.57,
and department 1 alone pays 17.53 more than
stand-alone); the game is concave (every
marginal contribution falls as the joined
coalition grows, largest increase -8.10), which
is why the Shapley value is in the core; the
least-core optimum still leaves slack 322.21,
so the core is roomy and Shapley is not its
centre; symmetry and dummy axioms hold exactly
on the variant games; raising K0 raises every
share, and quadrupling department 1 demand
raises its share from 23.8% to 46.5%.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog, minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "shapley.m"),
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


# --- parameters parsed from the .m -------------------
check("Shapley" in SRC and "Meca" in SRC,
      "citation missing")
K0 = float(re.search(r"^K0 = ([0-9.]+);", SRC,
                     re.M).group(1))


def parse_vec(name):
    body = re.search(rf"^{name} = \[([0-9. ]+)\];",
                     SRC, re.M).group(1)
    return [float(v) for v in body.split()]


D = parse_vec("D")
KK = parse_vec("k")
H = parse_vec("h")
check(K0 == 500, f"K0 {K0}")
check(D == [4000, 1000, 600, 200, 3000], f"D {D}")
check(KK == [20, 80, 10, 5, 50], f"k {KK}")
check(H == [1, 5, 2, 8, 1.2], f"h {H}")
N = 5
HD = [H[i] * D[i] for i in range(N)]
check(HD == [4000, 5000, 1200, 1600, 3600],
      f"holding weights {HD}")
check(max(range(N), key=lambda i: D[i]) == 0
      and max(range(N), key=lambda i: HD[i]) == 1,
      "largest demand and largest holding weight "
      "should be different departments")


# --- coalition costs from itertools subsets ----------
def make_game(d, kk, h, k0):
    """Characteristic function on frozensets, plus
    the optimal cycle, from first principles."""
    def cost(S):
        if not S:
            return 0.0
        return math.sqrt(2.0 * (k0 + sum(kk[i] for i in S))
                         * sum(h[i] * d[i] for i in S))

    def cycle(S):
        return math.sqrt(2.0 * (k0 + sum(kk[i] for i in S))
                         / sum(h[i] * d[i] for i in S))

    return cost, cycle


cost, cycle = make_game(D, KK, H, K0)
ALL = frozenset(range(N))
GRAND = cost(ALL)
ALONE = [cost(frozenset([i])) for i in range(N)]


def mask_set(mask):
    return frozenset(i for i in range(N) if mask >> i & 1)


# Closed form against numerical minimisation over T
# for every coalition: annual cost (K0+sum k)/T +
# (T/2) sum h D minimised over T > 0.
for mask in range(1, 32):
    S = mask_set(mask)
    setup = K0 + sum(KK[i] for i in S)
    hold = sum(HD[i] for i in S)
    res = minimize_scalar(
        lambda T: setup / T + 0.5 * T * hold,
        bounds=(1e-4, 10.0), method="bounded",
        options={"xatol": 1e-12})
    check(close(res.fun, cost(S), 1e-7),
          f"c(mask {mask}) closed form vs numeric T")
    check(close(res.x, cycle(S), 1e-5),
          f"T(mask {mask}) closed form vs numeric")
    # At the optimum, setup and holding halves meet.
    check(close(setup / cycle(S),
                0.5 * cycle(S) * hold, 1e-9),
          f"setup != holding at T* mask {mask}")
    check(close(setup / cycle(S), cost(S) / 2, 1e-9),
          f"half-cost split mask {mask}")

check(close(GRAND, 4525.704365068492, 1e-9),
      f"grand {GRAND}")
check(close(sum(ALONE), 8815.466816849615, 1e-9),
      f"stand-alone sum {sum(ALONE)}")
saving_frac = (sum(ALONE) - GRAND) / sum(ALONE)
check(0.486 < saving_frac < 0.487,
      f"saving fraction {saving_frac}")
# Superadditivity of savings: every coalition
# costs no more than its members stand-alone, and
# merging two disjoint coalitions never raises cost.
for mask in range(1, 32):
    S = mask_set(mask)
    check(cost(S) <= sum(ALONE[i] for i in S) + 1e-9,
          f"coalition {mask} dearer than stand-alone")
for a in range(32):
    for b in range(32):
        if a & b == 0 and a and b:
            check(cost(mask_set(a | b))
                  <= cost(mask_set(a)) + cost(mask_set(b))
                  + 1e-9,
                  f"merging {a},{b} raises cost")


# --- Shapley by permutation average ------------------
def shapley_perm(c):
    phi = [0.0] * N
    for perm in itertools.permutations(range(N)):
        S = frozenset()
        for i in perm:
            phi[i] += c(S | {i}) - c(S)
            S = S | {i}
    return [p / math.factorial(N) for p in phi]


PHI = shapley_perm(cost)
check(close(sum(PHI), GRAND, 1e-9), "efficiency")
for want, got in zip(
        [1077.7491221720334, 1431.7225806717495,
         430.1730648018012, 516.2931645983396,
         1069.7664328245658], PHI):
    check(close(got, want, 1e-9), f"phi {got} != {want}")
check(max(range(N), key=lambda i: PHI[i]) == 1,
      "largest Shapley share is not department 2")
check(all(PHI[i] < ALONE[i] for i in range(N)),
      "some department pays above stand-alone")
save_frac_i = [1 - PHI[i] / ALONE[i] for i in range(N)]
check(all(0.40 < f < 0.62 for f in save_frac_i),
      f"per-department saving fractions {save_frac_i}")
check(max(range(N), key=lambda i: save_frac_i[i]) == 2,
      "department 3 should save the largest fraction")

# Monte Carlo over sampled arrival permutations.
rng = np.random.default_rng(20261227)
cost_by_mask = [cost(mask_set(m)) for m in range(32)]
samples = np.zeros((20000, N))
for r in range(20000):
    mask = 0
    for i in rng.permutation(N):
        samples[r, i] = (cost_by_mask[mask | (1 << i)]
                         - cost_by_mask[mask])
        mask |= 1 << i
mc_mean = samples.mean(axis=0)
mc_se = samples.std(axis=0, ddof=1) / math.sqrt(20000)
for i in range(N):
    check(abs(mc_mean[i] - PHI[i]) <= 4 * mc_se[i],
          f"MC phi[{i}] {mc_mean[i]} vs {PHI[i]} "
          f"(se {mc_se[i]})")


# --- splits and the core -----------------------------
def core_stats(x, c=cost):
    rows = []
    for mask in range(1, 31):
        S = mask_set(mask)
        rows.append((sum(x[i] for i in S) - c(S), mask))
    n_block = sum(1 for e, _ in rows if e > 1e-9)
    max_excess, worst = max(rows)
    min_slack_size = [
        -max(e for e, m in rows if bin(m).count("1") == s)
        for s in range(1, 5)]
    return n_block, max_excess, worst, min_slack_size


EQ = [GRAND / N] * N
PROP = [GRAND * D[i] / sum(D) for i in range(N)]
cs_eq = core_stats(EQ)
cs_prop = core_stats(PROP)
cs_phi = core_stats(PHI)
check(cs_phi[0] == 0, f"Shapley blocked {cs_phi[0]}")
check(close(-cs_phi[1], 217.47229351804253, 1e-7),
      f"Shapley min slack {-cs_phi[1]}")
check(cs_phi[2] == 27,
      f"tightest coalition mask {cs_phi[2]} != 27 "
      "({1,2,4,5})")
check(cs_eq[0] == 4 and cs_eq[2] == 29,
      f"equal split blocking {cs_eq}")
check(close(cs_eq[1], 132.29744715512152, 1e-7),
      f"equal worst excess {cs_eq[1]}")
check(cs_prop[0] == 8 and cs_prop[2] == 21,
      f"proportional blocking {cs_prop}")
check(close(cs_prop[1], 713.5667731064332, 1e-7),
      f"proportional worst excess {cs_prop[1]}")
check(PROP[0] > ALONE[0],
      "proportional split should overcharge dept 1 "
      "past stand-alone")
check(close(PROP[0] - ALONE[0], 17.53, 1e-3),
      f"dept 1 overcharge {PROP[0] - ALONE[0]}")
# Which coalitions block each naive split, exactly.
block_eq = sorted(m for m in range(1, 31)
                  if sum(EQ[i] for i in mask_set(m))
                  > cost(mask_set(m)) + 1e-9)
block_prop = sorted(m for m in range(1, 31)
                    if sum(PROP[i] for i in mask_set(m))
                    > cost(mask_set(m)) + 1e-9)
check(block_eq == [12, 13, 28, 29],
      f"equal blocking masks {block_eq}")
check(block_prop == [1, 5, 17, 19, 21, 23, 25, 29],
      f"proportional blocking masks {block_prop}")

# Least-core LP: minimise the largest excess over
# all efficient allocations.
rows, rhs = [], []
for mask in range(1, 31):
    S = mask_set(mask)
    rows.append([1.0 if i in S else 0.0 for i in range(N)]
                + [-1.0])
    rhs.append(cost(S))
lc = linprog([0.0] * N + [1.0], A_ub=rows, b_ub=rhs,
             A_eq=[[1.0] * N + [0.0]], b_eq=[GRAND],
             bounds=[(None, None)] * (N + 1),
             method="highs")
check(lc.success, f"least-core LP failed {lc.message}")
check(lc.fun < 0, f"least-core epsilon {lc.fun} >= 0, "
                  "core empty")
check(close(lc.fun, -322.2074959808338, 1e-6),
      f"least-core epsilon {lc.fun}")
check(lc.fun < cs_phi[1],
      "Shapley should not be the least-core centre")
check(close(sum(lc.x[:N]), GRAND, 1e-7),
      "least-core point not efficient")
lc_stats = core_stats(list(lc.x[:N]))
check(close(lc_stats[1], lc.fun, 1e-6),
      "least-core point excess mismatch")

# --- concavity / submodularity certificate -----------
max_inc = -1e18
n_pairs = 0
for i in range(N):
    others = [j for j in range(N) if j != i]
    for r in range(N):
        for S in itertools.combinations(others, r):
            Sf = frozenset(S)
            m1 = cost(Sf | {i}) - cost(Sf)
            for j in others:
                if j not in S:
                    Tf = Sf | {j}
                    m2 = cost(Tf | {i}) - cost(Tf)
                    max_inc = max(max_inc, m2 - m1)
                    n_pairs += 1
check(n_pairs == 5 * 4 * 8, f"marginal pairs {n_pairs}")
check(max_inc < 0, f"game not concave, max increase "
                   f"{max_inc}")
check(close(max_inc, -8.098578253523556, 1e-7),
      f"max marginal increase {max_inc}")

# Marginal table: each row falls from stand-alone
# cost (empty coalition) to the last-joiner cost.
marg_rows = []
for i in range(N):
    others = [j for j in range(N) if j != i]
    row = []
    for m in range(16):
        S = frozenset(others[t] for t in range(4)
                      if m >> t & 1)
        row.append(cost(S | {i}) - cost(S))
    marg_rows.append(row)
    check(close(row[0], ALONE[i], 1e-9),
          f"marginal row {i} does not start at "
          "stand-alone")
    check(close(row[15], GRAND - cost(ALL - {i}), 1e-9),
          f"marginal row {i} last-joiner value")
    check(min(row) == row[15] and max(row) == row[0],
          f"marginal row {i} extremes not at the ends")

# --- axioms on variant games -------------------------
d_sym, k_sym, h_sym = D[:], KK[:], H[:]
d_sym[4], k_sym[4], h_sym[4] = D[2], KK[2], H[2]
cost_sym, _ = make_game(d_sym, k_sym, h_sym, K0)
phi_sym = shapley_perm(cost_sym)
check(close(phi_sym[2], phi_sym[4], 1e-9),
      f"symmetry {phi_sym[2]} vs {phi_sym[4]}")
check(close(sum(phi_sym), cost_sym(ALL), 1e-9),
      "symmetry variant efficiency")

d_dum, k_dum = D[:], KK[:]
d_dum[4] = 0.0
k_dum[4] = 0.0
cost_dum, _ = make_game(d_dum, k_dum, H, K0)
phi_dum = shapley_perm(cost_dum)
check(close(phi_dum[4], 0.0, 1e-12),
      f"dummy phi {phi_dum[4]}")
check(close(cost_dum(ALL), cost(frozenset(range(4))),
            1e-9),
      "dummy grand != four-department grand")
check(close(sum(phi_dum[:4]), cost_dum(ALL), 1e-9),
      "dummy variant efficiency")

# Additivity spot check: phi of the sum of two
# games (K0 = 500 game plus K0 = 0 game, pointwise)
# equals the sum of the two values.
cost_k0free, _ = make_game(D, KK, H, 0.0)
phi_free = shapley_perm(cost_k0free)
phi_sum = shapley_perm(lambda S: cost(S)
                       + cost_k0free(S))
for i in range(N):
    check(close(phi_sum[i], PHI[i] + phi_free[i], 1e-7),
          f"additivity department {i}")

# --- sensitivity sweeps ------------------------------
k0_rows = []
for k0 in (0, 100, 250, 500, 1000, 2000):
    c_v, _ = make_game(D, KK, H, float(k0))
    k0_rows.append((float(k0), c_v(ALL),
                    shapley_perm(c_v)))
check(all(k0_rows[r][1] < k0_rows[r + 1][1]
          for r in range(5)),
      "K0 sweep grand cost not increasing")
for i in range(N):
    check(all(k0_rows[r][2][i] < k0_rows[r + 1][2][i]
              for r in range(5)),
          f"K0 sweep phi[{i}] not increasing")
check(close(k0_rows[3][1], GRAND, 1e-9)
      and all(close(k0_rows[3][2][i], PHI[i], 1e-9)
              for i in range(N)),
      "K0 sweep base row != base game")
# At K0 = 0 cooperation does NOT pay: with no
# major setup to share, forcing a common cycle
# costs more than ordering alone (2254.33 against
# 2175.84).  The shared major setup is the whole
# source of the saving; the crossover is at a
# small K0 (about 2.37 by bisection here).
alone_k0free = sum(
    make_game(D, KK, H, 0.0)[0](frozenset([i]))
    for i in range(N))
check(k0_rows[0][1] > alone_k0free,
      "common cycle should lose at K0 = 0")
check(close(k0_rows[0][1] - alone_k0free, 78.49, 1e-3),
      f"K0=0 common-cycle penalty "
      f"{k0_rows[0][1] - alone_k0free}")


def saving_at(k0):
    c_v, _ = make_game(D, KK, H, k0)
    return (sum(c_v(frozenset([i])) for i in range(N))
            - c_v(ALL))


lo, hi = 0.0, 100.0
for _ in range(60):
    mid = (lo + hi) / 2
    if saving_at(mid) > 0:
        hi = mid
    else:
        lo = mid
check(2.3 < (lo + hi) / 2 < 2.45,
      f"cooperation crossover K0 {(lo + hi) / 2}")
check(saving_at(500.0) > 0.48 * sum(ALONE),
      "base-case saving should exceed 48%")

mult_rows = []
for mult in (0.5, 1, 2, 4):
    d_v = D[:]
    d_v[0] = D[0] * mult
    c_v, _ = make_game(d_v, KK, H, K0)
    p_v = shapley_perm(c_v)
    mult_rows.append((mult, c_v(ALL), p_v[0],
                      p_v[0] / c_v(ALL)))
check(all(mult_rows[r][3] < mult_rows[r + 1][3]
          for r in range(3)),
      "dept 1 share not increasing in its demand")
check(0.46 < mult_rows[3][3] < 0.47,
      f"dept 1 share at 4x demand {mult_rows[3][3]}")
check(close(mult_rows[1][2], PHI[0], 1e-9),
      "demand sweep base row != base phi(1)")

# --- expected printed stream, in .m order ------------
exp = [K0] + D + KK + H + HD
for mask in range(1, 32):
    S = mask_set(mask)
    exp += [mask, len(S), cost(S), cycle(S)]
t_grand = cycle(ALL)
exp += [GRAND, sum(ALONE), sum(ALONE) - GRAND,
        saving_frac, t_grand, 1 / t_grand,
        (K0 + sum(KK)) / t_grand,
        t_grand / 2 * sum(HD)]
exp += [D[i] * t_grand for i in range(N)]
exp += PHI
exp += [PHI[i] / GRAND for i in range(N)]
exp += [ALONE[i] - PHI[i] for i in range(N)]
exp += save_frac_i
exp += EQ + [EQ[i] - PHI[i] for i in range(N)]
exp += [cs_eq[0], cs_eq[1], cs_eq[2]]
exp += PROP + [PROP[i] - PHI[i] for i in range(N)]
exp += [cs_prop[0], cs_prop[1], cs_prop[2]]
exp += [cs_phi[0], cs_phi[1], -cs_phi[1], cs_phi[2]]
exp += cs_phi[3]
for i in range(N):
    exp += marg_rows[i]
exp += PHI  # Shapley-weighted row sums
exp += [0.0, phi_sym[2], phi_sym[4],
        phi_sym[2] - phi_sym[4], cost_sym(ALL),
        phi_dum[4], cost_dum(ALL), 0.0]
for k0, g, p in k0_rows:
    exp += [k0, g] + p
for row in mult_rows:
    exp += list(row)
exp += [0.0, 0.0, 0.0, max_inc, 1.0, 1.0]
check(len(exp) == 369, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 369, f"printed {len(v)}, expected 369")
for i, want in enumerate(exp):
    check(close(v[i], want, 1e-7),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (shapley: grand "
      f"{GRAND:.2f} vs stand-alone sum "
      f"{sum(ALONE):.2f}, saving "
      f"{100 * saving_frac:.2f}%; phi "
      f"{[round(p, 2) for p in PHI]}, largest share "
      f"dept 2 ({100 * PHI[1] / GRAND:.1f}%) not "
      f"largest-demand dept 1 "
      f"({100 * PHI[0] / GRAND:.1f}%); Shapley in "
      f"core, min slack {-cs_phi[1]:.2f} at mask "
      f"{cs_phi[2]}, equal split blocked by "
      f"{cs_eq[0]} coalitions (worst excess "
      f"{cs_eq[1]:.2f}), proportional by "
      f"{cs_prop[0]} (worst {cs_prop[1]:.2f}, dept 1 "
      f"over stand-alone by {PROP[0] - ALONE[0]:.2f}); "
      f"concave game, max marginal increase "
      f"{max_inc:.2f}; least-core epsilon "
      f"{lc.fun:.2f}; symmetry/dummy/additivity "
      f"exact; MC permutation mean within 4 SE; "
      f"permutation-average + numeric-T + least-core "
      f"LP vs .m subset enumeration, two "
      f"mr.run_source runs identical).")
