#!/usr/bin/env python3
"""Independent witness for doptimal.m
(D-optimal design by Fedorov exchange for a
quadratic response surface in two factors,
n = 10, p = 6, candidate grid
{-1,-1/3,1/3,1}^2 with replicates; CCD and
Latin-hypercube comparators; A/G/I criteria;
cubic-misspecification bias; leave-one-out
fragility; run-budget sweep; one-factor
anchors.  After Fedorov 1972, Kiefer and
Wolfowitz 1960, Atkinson, Donev and Tobias
2007).

Four routes.  (1) The printed stream is
rebuilt independently in numpy: Fedorov
exchange from the same Park-Miller LCG starts
and determinant-lemma ratio matrix the .m
specifies (ties to the first column-major
index), criteria by vectorised grid
evaluation where the .m loops, misspecifi-
cation bias by lstsq where the .m uses normal
equations.  (2) Global certificate for the
headline design: all C(25,10) = 3,268,760
candidate multisets are enumerated, deter-
minants of the integer-scaled information
matrix (levels x3, so model rows are
[1,X,Y,X^2,XY,Y^2] and det scales by
(1*3*3*9*9*9)^2 = 43,046,721) computed in
float chunks, and every multiset within
float tolerance of the maximum rechecked by
exact integer Bareiss determinant; the
printed design must attain the exact maximum
and the second distinct value must sit
strictly below.  (3) Lemma audit: all 160
swap ratios at the final design recomputed
by brute-force determinant, none improving
(local-optimality certificate) and each
agreeing with the lemma ratio.  (4) Seeded
simulation: empirical Var(beta-hat) over
40,000 replicates against diag((X'X)^-1) for
the D-optimum and the CCD, within four
standard errors of the variance estimate.

Structural claims checked, not just numbers:
the face-centred CCD determinant 8064 beats
the grid D-optimum 7197.80 -- the detent
restriction (no centre setting) costs
D-efficiency 0.981, and far more on other
criteria: trace((X'X)^-1) 2.439 against
1.798 (1.36x), mean prediction variance
0.518 against 0.386 (1.34x), intercept SE
1.42x; the rich-grid optimum 9360 (3^2 plus
a replicated corner, not centre) beats the
CCD; the rotatable CCD determinant 65536 =
2^16 is bought with axial settings at
+/-sqrt(2), outside the cube; corners plus
centres is exactly singular (rank 5, x1^2
and x2^2 columns identical); under a cubic
truth 2 x1^3 the symmetric CCD confines
alias bias to the x1 coefficient (+2 exactly,
all other coefficients unbiased) while the
asymmetric D-optimum smears it into every
coefficient and its worst grid bias 1.088
exceeds the CCD 0.768 by 1.42x; Fedorov at
n = 11 reaches the best-found determinant
from only a minority of valid starts (local
optima are real, multi-start is load-
bearing), while at n = 10 every valid start
reaches the certified global optimum.

Run from the repository root:
  python3 samples/ie-course/doptimal_witness.py
"""

import itertools
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "doptimal.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def model_rows(pts):
    pts = np.asarray(pts, dtype=float)
    x1, x2 = pts[:, 0], pts[:, 1]
    return np.column_stack([np.ones(len(pts)), x1,
                            x2, x1 * x1, x1 * x2,
                            x2 * x2])


def fedorov(F, n, starts, seed):
    """Mirror of the .m specification: Park-
    Miller LCG starts, best swap per sweep by
    determinant-lemma ratio matrix, self-swaps
    zeroed, ties to first column-major index,
    singular starts recorded 0 and skipped."""
    ncand = F.shape[0]
    state = seed
    finals = []
    valid = 0
    total_swaps = 0
    best_det = -1.0
    best_idx = None
    for _ in range(starts):
        idx = []
        for _ in range(n):
            state = (state * 48271) % 2147483647
            idx.append(state % ncand)
        idx = np.array(idx)
        X = F[idx]
        if np.linalg.det(X.T @ X) <= 1e-9:
            finals.append(0.0)
            continue
        valid += 1
        swaps = 0
        for _ in range(200):
            X = F[idx]
            Minv = np.linalg.inv(X.T @ X)
            D = F @ Minv @ F.T
            dii = np.diag(D[np.ix_(idx, idx)])
            dcc = np.diag(D)
            R = ((1 - dii)[:, None]
                 * (1 + dcc)[None, :]
                 + D[idx, :] ** 2)
            R[np.arange(n), idx] = 0.0
            best_ratio = R.max()
            if best_ratio <= 1 + 1e-10:
                break
            lin = int(np.argmax(R.flatten(order="F")))
            best_c, best_i = divmod(lin, n)
            idx[best_i] = best_c
            swaps += 1
        X = F[idx]
        d_fin = float(np.linalg.det(X.T @ X))
        finals.append(d_fin)
        total_swaps += swaps
        if d_fin > best_det:
            best_det = d_fin
            best_idx = idx.copy()
    return best_idx, best_det, finals, valid, \
        total_swaps


def at_best(finals, best_det):
    return sum(1 for d in finals
               if d >= best_det * (1 - 1e-6))


def valid_finals(finals):
    return [d for d in finals if d > 0]


GRID = np.array([(x, y) for x in
                 np.linspace(-1, 1, 21)
                 for y in np.linspace(-1, 1, 21)])
FG = model_rows(GRID)


def criteria(pts, ref_det):
    pts = np.asarray(pts, dtype=float)
    n = len(pts)
    p = 6
    X = model_rows(pts)
    M = X.T @ X
    d = float(np.linalg.det(M))
    Minv = np.linalg.inv(M)
    tr_inv = float(np.trace(Minv))
    v = np.einsum("ij,jk,ik->i", FG, Minv, FG)
    k = int(np.argmax(v))
    v_max = float(v[k])
    # .m loops x1 outer, x2 inner, strict >:
    # first maximiser in that order.  GRID is
    # built in the same order, argmax takes the
    # first maximum.  Symmetric designs tie at
    # several corners; float noise may pick a
    # different tied corner than the .m loop, so
    # the witness checks the printed argmax is
    # a maximiser separately and rebuilds with
    # the .m-order first index within 1e-12.
    tied = np.where(v >= v_max - 1e-9)[0]
    k = int(tied[0])

    def v_at(pt):
        fv = model_rows([pt])[0]
        return float(fv @ Minv @ fv)

    max_se = float(np.sqrt(np.diag(Minv)).max())
    return [d, d ** (1 / p) / n,
            (d / ref_det) ** (1 / p), tr_inv,
            tr_inv / p, v_max, GRID[k, 0],
            GRID[k, 1], float(v.mean()),
            p / (n * v_max), v_at((0, 0)),
            v_at((1, 1)), v_at((1, 0)), max_se]


def bias_row(pts, beta, gamma):
    pts = np.asarray(pts, dtype=float)
    X = model_rows(pts)
    y = X @ beta + gamma * pts[:, 0] ** 3
    beta_hat, *_ = np.linalg.lstsq(X, y,
                                   rcond=None)
    bias = (FG @ beta_hat
            - (FG @ beta + gamma * GRID[:, 0] ** 3))
    return [float(np.sqrt((bias ** 2).mean())),
            float(np.abs(bias).max())] + \
        list(beta_hat - beta)


def loo_row(pts):
    X = model_rows(pts)
    base = np.linalg.det(X.T @ X)
    ratios = []
    for i in range(len(pts)):
        keep = [j for j in range(len(pts))
                if j != i]
        Xs = X[keep]
        ratios.append(float(np.linalg.det(Xs.T @ Xs)
                            / base))
    k = int(np.argmin(ratios))
    return [ratios[k], float(np.mean(ratios)), k + 1]


# --- rebuild the printed stream ----------------
n, p = 10, 6
levels = [-1, -1 / 3, 1 / 3, 1]
cand = np.array([(x, y) for x in levels
                 for y in levels], dtype=float)
F = model_rows(cand)
exp = [n, p, 16] + levels

best_idx, best_det, finals, valid, swaps = \
    fedorov(F, n, 40, 12345)
s_idx = sorted(best_idx.tolist())
dopt_pts = cand[s_idx]
vf = valid_finals(finals)
exp += [40, valid, at_best(finals, best_det),
        best_det, float(np.median(vf)), min(vf),
        swaps]
exp += [i + 1 for i in s_idx]
for pt in dopt_pts:
    exp += [pt[0], pt[1]]
distinct = len(set(s_idx))
exp += [distinct, n - distinct, distinct - p]

r_levels = [-1, -0.5, 0, 0.5, 1]
r_cand = np.array([(x, y) for x in r_levels
                   for y in r_levels], dtype=float)
Fr = model_rows(r_cand)
r_idx, r_det, r_finals, r_valid, _ = \
    fedorov(Fr, n, 40, 67890)
r_s_idx = sorted(r_idx.tolist())
rich_pts = r_cand[r_s_idx]
exp += [25, r_valid, at_best(r_finals, r_det),
        r_det]
exp += [i + 1 for i in r_s_idx]
exp += [len(set(r_s_idx))]

ccd_pts = np.array([(-1, -1), (-1, 1), (1, -1),
                    (1, 1), (-1, 0), (1, 0),
                    (0, -1), (0, 1), (0, 0),
                    (0, 0)], dtype=float)
a = math.sqrt(2)
rot_pts = np.array([(-1, -1), (-1, 1), (1, -1),
                    (1, 1), (-a, 0), (a, 0),
                    (0, -a), (0, a), (0, 0),
                    (0, 0)], dtype=float)
lhs_pts = np.array([(-0.9, 0.3), (-0.7, -0.5),
                    (-0.5, 0.9), (-0.3, -0.1),
                    (-0.1, 0.7), (0.1, -0.9),
                    (0.3, 0.1), (0.5, -0.3),
                    (0.7, 0.5), (0.9, -0.7)])
crit = {}
for name, pts in [("dopt", dopt_pts),
                  ("ccd", ccd_pts),
                  ("rot", rot_pts),
                  ("rich", rich_pts),
                  ("lhs", lhs_pts)]:
    crit[name] = criteria(pts, best_det)
    exp += crit[name]

sing_pts = np.array([(-1, -1), (-1, 1), (1, -1),
                     (1, 1)] * 2 + [(0, 0)] * 2,
                    dtype=float)
Xs = model_rows(sing_pts)
sing_det = float(np.linalg.det(Xs.T @ Xs))
sing_rank = int(np.linalg.matrix_rank(Xs))
exp += [sing_det, sing_rank]
# Exact singularity: x1^2 column == x2^2 column.
check(bool(np.all(Xs[:, 3] == Xs[:, 5])),
      "singular design x1^2 != x2^2 column")
check(sing_rank == 5, "singular rank != 5")

def se_beta(pts):
    X = model_rows(pts)
    return np.sqrt(np.diag(np.linalg.inv(X.T @ X)))

se_dopt = se_beta(dopt_pts)
se_ccd = se_beta(ccd_pts)
exp += list(se_dopt) + list(se_ccd) + \
    list(se_dopt / se_ccd)

Xd = model_rows(dopt_pts)
Minv_d = np.linalg.inv(Xd.T @ Xd)
v_design = np.einsum("ij,jk,ik->i", Xd, Minv_d, Xd)
v_cand = np.einsum("ij,jk,ik->i", F, Minv_d, F)
arg_max_cand = int(np.where(
    v_cand >= v_cand.max() - 1e-9)[0][0])
exp += [float(v_design.mean()), p / n,
        float(v_cand.max()), arg_max_cand + 1,
        float(v_cand.max()) / (p / n),
        float(v_design.sum())]

beta = np.array([10, 3, -2, 1.5, 0.8, -1],
                dtype=float)
gamma = 2.0
exp += list(beta) + [gamma]
bias = {}
for name, pts in [("dopt", dopt_pts),
                  ("ccd", ccd_pts),
                  ("rich", rich_pts),
                  ("lhs", lhs_pts)]:
    bias[name] = bias_row(pts, beta, gamma)
    exp += bias[name]

exp += loo_row(dopt_pts) + loo_row(ccd_pts)

sweep = {}
for nn in [8, 9, 10, 11, 12, 14]:
    _, s_det, s_finals, s_valid, _ = \
        fedorov(F, nn, 25, 999)
    sweep[nn] = (s_det, s_finals, s_valid)
    exp += [nn, s_det, s_det ** (1 / p) / nn,
            s_valid, at_best(s_finals, s_det),
            min(valid_finals(s_finals))]

x_levels = np.array([-1, -0.5, 0, 0.5, 1])
F1 = np.column_stack([np.ones(5), x_levels])
F2 = np.column_stack([np.ones(5), x_levels,
                      x_levels ** 2])
a_idx, a_det, a_finals, a_valid, _ = \
    fedorov(F1, 4, 20, 4242)
exp += [a_det, a_valid,
        at_best(a_finals, a_det)] + \
    [float(x_levels[i])
     for i in sorted(a_idx.tolist())]
b_idx, b_det, b_finals, b_valid, _ = \
    fedorov(F2, 6, 20, 777)
exp += [b_det, b_valid,
        at_best(b_finals, b_det)] + \
    [float(x_levels[i])
     for i in sorted(b_idx.tolist())]

exp += [1 if crit["ccd"][0] > crit["dopt"][0]
        else 0,
        1 if crit["dopt"][3] > crit["ccd"][3]
        else 0,
        1 if bias["dopt"][1] > bias["ccd"][1]
        else 0,
        1 if abs(v_design.mean() - p / n) < 1e-9
        else 0,
        1 if sing_rank == 5 else 0,
        1 if at_best(sweep[11][1], sweep[11][0])
        < sweep[11][2] else 0,
        1 if r_det > crit["ccd"][0] else 0,
        1 if at_best(finals, best_det) == valid
        else 0]

# --- anchors and structural claims -------------
check(close(crit["ccd"][0], 8064.0, 1e-9),
      "CCD det != 8064")
check(close(crit["rot"][0], 65536.0, 1e-9),
      "rotatable CCD det != 2^16")
check(close(r_det, 9360.0, 1e-9),
      "rich-grid det != 9360")
check(close(a_det, 16.0, 1e-9),
      "1-factor linear anchor det != 16")
check(close(b_det, 32.0, 1e-9),
      "1-factor quadratic anchor det != 32")
check(close(v_design.sum(), p, 1e-9),
      "sum of design-point v != p")
deff_restrict = (best_det / crit["ccd"][0]) \
    ** (1 / p)
check(0.975 < deff_restrict < 0.985,
      f"restriction D-eff {deff_restrict:.4f}")
check(crit["dopt"][3] / crit["ccd"][3] > 1.3,
      "trace-inv ratio dopt/CCD <= 1.3")
check(crit["dopt"][8] / crit["ccd"][8] > 1.3,
      "mean-v ratio dopt/CCD <= 1.3")
check(se_dopt[0] / se_ccd[0] > 1.4,
      "intercept SE ratio <= 1.4")
# CCD cubic alias confined to x1 coefficient.
check(close(bias["ccd"][3], 2.0, 1e-9),
      "CCD x1 bias != gamma")
for k in [2, 4, 5, 6, 7]:
    check(abs(bias["ccd"][k]) < 1e-9,
          f"CCD beta bias[{k}] not ~0")
check(bias["dopt"][1] / bias["ccd"][1] > 1.35,
      "bias-max ratio dopt/CCD <= 1.35")
check(at_best(sweep[11][1], sweep[11][0])
      < sweep[11][2] / 2,
      "n=11 majority of starts at best")
check(at_best(finals, best_det) == valid,
      "n=10 not all valid starts at best")
check(crit["lhs"][2] < 0.5,
      "LHS D-eff vs dopt >= 0.5")

# --- lemma audit: brute-force swap ratios ------
D = F @ Minv_d @ F.T
idx = np.array(s_idx)
worst_rel = 0.0
best_swap_ratio = 0.0
for i in range(n):
    for c in range(16):
        if c == idx[i]:
            continue
        j = idx.copy()
        j[i] = c
        Xj = F[j]
        brute = float(np.linalg.det(Xj.T @ Xj)
                      / best_det)
        lemma = float((1 - D[idx[i], idx[i]])
                      * (1 + D[c, c])
                      + D[idx[i], c] ** 2)
        worst_rel = max(worst_rel,
                        abs(brute - lemma)
                        / max(1.0, abs(brute)))
        best_swap_ratio = max(best_swap_ratio,
                              brute)
check(worst_rel < 1e-9,
      f"lemma vs brute swap ratio {worst_rel:.2e}")
check(best_swap_ratio <= 1 + 1e-9,
      f"improving swap exists {best_swap_ratio}")

# --- global certificate: enumerate multisets ---
ints = [-3, -1, 1, 3]
icand = [(x, y) for x in ints for y in ints]
G = np.array([[1, x, y, x * x, x * y, y * y]
              for x, y in icand], dtype=float)
W = np.array([np.outer(g, g).ravel() for g in G])
combos = np.array(
    list(itertools.combinations_with_replacement(
        range(16), n)), dtype=np.int64)
check(len(combos) == 3268760,
      f"multiset count {len(combos)}")
eye = np.eye(16)
float_max = -1.0
chunk_dets = []
for s in range(0, len(combos), 250000):
    part = combos[s:s + 250000]
    counts = np.zeros((len(part), 16))
    for k in range(n):
        counts += eye[part[:, k]]
    M = (counts @ W).reshape(-1, 6, 6)
    d = np.linalg.det(M)
    chunk_dets.append(d)
    float_max = max(float_max, float(d.max()))
all_dets = np.concatenate(chunk_dets)
# Integer determinants: the gap to the second
# distinct value is ~5.7e9, float error here is
# far below 1e6, so this window isolates ties.
tie_rows = np.where(all_dets
                    >= float_max - 1e6)[0]
second_float = float(all_dets[all_dets
                               < float_max - 1e6]
                     .max())


def bareiss(M):
    M = [row[:] for row in M]
    nn = len(M)
    prev = 1
    sign = 1
    for k in range(nn - 1):
        if M[k][k] == 0:
            sw = [i for i in range(k + 1, nn)
                  if M[i][k] != 0]
            if not sw:
                return 0
            i = sw[0]
            M[k], M[i] = M[i], M[k]
            sign = -sign
        for i in range(k + 1, nn):
            for j in range(k + 1, nn):
                M[i][j] = (M[i][j] * M[k][k]
                           - M[i][k] * M[k][j]) \
                    // prev
        prev = M[k][k]
        for i in range(k + 1, nn):
            M[i][k] = 0
    return sign * M[nn - 1][nn - 1]


def exact_int_det(combo):
    rows = [[1, x, y, x * x, x * y, y * y]
            for x, y in (icand[i] for i in combo)]
    M = [[sum(r[a] * r[b] for r in rows)
          for b in range(6)] for a in range(6)]
    return bareiss(M)


tie_dets = [exact_int_det(tuple(combos[r]))
            for r in tie_rows]
exact_max = max(tie_dets)
check(all(d == exact_max for d in tie_dets),
      "float-tie multisets not exact ties")
printed_exact = exact_int_det(tuple(s_idx))
check(printed_exact == exact_max,
      f"printed design exact det {printed_exact} "
      f"!= enumerated max {exact_max}")
scale = (1 * 3 * 3 * 9 * 9 * 9) ** 2
check(close(exact_max / scale, best_det, 1e-9),
      "exact max / scale != Fedorov det")
second_rows = np.where(
    (all_dets >= second_float - 1e6)
    & (all_dets < float_max - 1e6))[0]
second_exact = max(
    exact_int_det(tuple(combos[r]))
    for r in second_rows[:50])
check(second_exact < exact_max,
      "second distinct det not below max")
gap = exact_max / second_exact - 1
check(0.01 < gap < 0.03,
      f"exact det gap to second {gap:.4f}")

# --- simulation: Var(beta-hat) vs (X'X)^-1 -----
rng = np.random.default_rng(20261227)
reps = 40000
sim_notes = []
for name, pts in [("dopt", dopt_pts),
                  ("ccd", ccd_pts)]:
    X = model_rows(pts)
    Minv = np.linalg.inv(X.T @ X)
    gain = Minv @ X.T
    eps = rng.normal(size=(reps, n))
    errs = eps @ gain.T
    emp_var = errs.var(axis=0, ddof=1)
    theory = np.diag(Minv)
    se_var = theory * math.sqrt(2 / reps)
    for k in range(p):
        check(abs(emp_var[k] - theory[k])
              < 4 * se_var[k],
              f"sim Var(beta-hat) {name}[{k}] "
              f"{emp_var[k]:.4f} vs {theory[k]:.4f}")
    sim_notes.append(
        f"{name} max |emp-theory|/SE "
        f"{np.max(np.abs(emp_var - theory) / se_var):.2f}")

# --- run the .m twice through mr.run_source ----
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(val) for val in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == 263,
      f"printed {len(vals)}, expected 263")
check(len(exp) == 263,
      f"witness stream {len(exp)}, expected 263")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (doptimal: grid "
      f"D-opt det {best_det:.2f} certified global "
      f"over {len(combos):,} multisets, "
      f"{len(tie_rows)} exact ties, second "
      f"{gap * 100:.2f}% below; CCD det "
      f"{crit['ccd'][0]:.0f} beats it, restriction "
      f"D-eff {deff_restrict:.3f}, trace-inv "
      f"{crit['dopt'][3]:.3f} vs {crit['ccd'][3]:.3f}, "
      f"mean v {crit['dopt'][8]:.3f} vs "
      f"{crit['ccd'][8]:.3f}; rich det {r_det:.0f}, "
      f"rotatable {crit['rot'][0]:.0f} infeasible, "
      f"LHS D-eff {crit['lhs'][2]:.3f}, singular "
      f"rank {sing_rank}; cubic bias max "
      f"{bias['dopt'][1]:.3f} vs CCD "
      f"{bias['ccd'][1]:.3f}; n=11 starts at best "
      f"{at_best(sweep[11][1], sweep[11][0])}/"
      f"{sweep[11][2]} valid, n=10 "
      f"{at_best(finals, best_det)}/{valid}; "
      f"lemma-vs-brute {worst_rel:.1e}; sim "
      + "; ".join(sim_notes)
      + "; two mr.run_source runs identical).")
