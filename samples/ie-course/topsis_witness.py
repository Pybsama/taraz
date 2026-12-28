#!/usr/bin/env python3
"""Independent witness for topsis.m (TOPSIS supplier
selection: five suppliers, five criteria -- price and
lead time cost, quality / reliability / service
benefit -- vector normalisation, weighted distances
to ideal and anti-ideal, closeness coefficients and
ranking; a price-weight sensitivity sweep with
bisection rank-reversal thresholds; a linear-max
second normalisation with Spearman/Kendall agreement;
and a leave-one-out rank-reversal check).

Everything is recomputed independently from the
specification in the .m header; the decision matrix,
weights and benefit flags are parsed out of topsis.m
and cross-checked against constants below.

Independent routes, deliberately different from the .m:
(1) Fully vectorised numpy (broadcasting, np.linalg
    .norm along axes, argsort for ranks); the .m uses
    explicit loops and sort. Dominance by broadcasting
    all supplier pairs at once.
(2) Sensitivity thresholds three ways: a brute-force
    fine grid (t = 0..0.80 in steps of 4e-5, winner
    recorded at every point, winner segments read off
    the grid), the witness's own bisection on the
    winner-gap function, and scipy.optimize.brentq.
    All three must agree with the printed thresholds;
    the tie at each threshold and the sign change of
    the gap across it are checked directly.
(3) Rank agreement from scipy.stats (spearmanr,
    kendalltau); the .m uses the textbook formulas.
(4) Witness-only cross-checks the .m does not print:
    the alternative max-normalisation convention
    (r = x/max for cost too, ideal = column min) and
    a plain weighted-sum (SAW) ranking on the
    max-normalised matrix, showing how much of the
    disagreement is convention, not data; closeness
    bounds and unit-norm columns; the winner segments
    over the whole sweep range.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy import optimize, stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "topsis.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

M = N = 5
X = np.array([[420, 88, 14, 96.5, 7.5],
              [365, 82, 21, 94.0, 8.5],
              [510, 95, 10, 98.2, 9.0],
              [390, 90, 17, 92.8, 6.5],
              [455, 85, 12, 97.4, 8.0]], float)
W = np.array([0.30, 0.25, 0.15, 0.20, 0.10])
BEN = np.array([0, 1, 0, 1, 1], bool)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked ----
def parse_block(name):
    body = re.search(rf"^{name} = \[(.*?)\];", SRC,
                     re.M | re.S).group(1)
    return [float(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]


check(np.allclose(np.array(parse_block("X")).reshape(M, N),
                  X), "X in .m")
check(np.allclose(parse_block("w"), W), "w in .m")
check(np.allclose(parse_block("is_benefit"),
                  BEN.astype(float)), "is_benefit in .m")
check(close(W.sum(), 1.0, 1e-12), "weights do not sum to 1")
check(int(BEN.sum()) == 3, "not three benefit criteria")


# --- vectorised TOPSIS, both normalisations ----------
def topsis(Xm, w, mode):
    if mode == 1:                      # vector norm
        R = Xm / np.linalg.norm(Xm, axis=0)
        V = R * w
        ideal = np.where(BEN, V.max(axis=0), V.min(axis=0))
        anti = np.where(BEN, V.min(axis=0), V.max(axis=0))
    else:                              # linear max
        R = np.where(BEN, Xm / Xm.max(axis=0),
                     Xm.min(axis=0) / Xm)
        V = R * w
        ideal, anti = V.max(axis=0), V.min(axis=0)
    dplus = np.linalg.norm(V - ideal, axis=1)
    dminus = np.linalg.norm(V - anti, axis=1)
    return dminus / (dplus + dminus), dplus, dminus, R, V, \
        ideal, anti


def order_rank(C):
    order = np.argsort(-C, kind="stable") + 1
    rank = np.empty(len(C), int)
    rank[order - 1] = np.arange(1, len(C) + 1)
    return order, rank


C, Dplus, Dminus, R, V, ideal, anti = topsis(X, W, 1)
order, rank_of = order_rank(C)
winner = int(order[0])
margin = float(np.sort(C)[-1] - np.sort(C)[-2])
col_norms = np.linalg.norm(X, axis=0)
check(bool((np.abs(np.linalg.norm(R, axis=0) - 1)
            < 1e-12).all()), "R columns not unit norm")
check(bool(((C > 0) & (C < 1)).all()),
      "closeness outside (0,1)")
check(len(set(np.round(C, 9))) == M, "tied closeness values")
# ideal really is componentwise best in the raw data
best_raw = np.where(BEN, X.max(axis=0), X.min(axis=0))
check(np.allclose(ideal, W * best_raw / col_norms),
      "ideal is not the componentwise best supplier row")

# dominance by broadcasting all pairs
Y = np.where(BEN, X, -X)
ge = (Y[None, :, :] >= Y[:, None, :]).all(axis=2)
gt = (Y[None, :, :] > Y[:, None, :]).any(axis=2)
dominated = ((ge & gt) & ~np.eye(M, dtype=bool)).any(axis=1)
check(not dominated.any(),
      "a supplier is Pareto-dominated on this instance")
# cheapest and dearest sanity anchors
check(int(np.argmin(X[:, 0])) + 1 == 2, "cheapest != 2")
check(int(np.argmax(X[:, 0])) + 1 == 3, "dearest != 3")

# --- sensitivity sweep and thresholds -----------------
def weights_at(t):
    w = W.copy()
    w[0] = t
    w[1:] = W[1:] * (1 - t) / (1 - W[0])
    return w


def closeness_at(t):
    return topsis(X, weights_at(t), 1)[0]


def gap(t):
    Ct = closeness_at(t)
    return Ct[winner - 1] - max(
        Ct[i] for i in range(M) if i != winner - 1)


sweep_t = np.arange(0, 0.80 + 1e-9, 0.05)
sweep_C = np.array([closeness_at(t) for t in sweep_t])
sweep_best = np.argmax(sweep_C, axis=1) + 1
check(close(weights_at(0.37).sum(), 1.0, 1e-12),
      "rescaled weights do not sum to 1")
check(np.allclose(weights_at(W[0]), W),
      "weights_at(base) != base weights")

# brute-force fine grid: winner segments over [0, 0.80]
grid = np.linspace(0.0, 0.80, 20001)
grid_best = np.array([int(np.argmax(closeness_at(t))) + 1
                      for t in grid])
segments = []
start = 0
for k in range(1, len(grid) + 1):
    if k == len(grid) or grid_best[k] != grid_best[start]:
        segments.append((int(grid_best[start]),
                         float(grid[start]),
                         float(grid[k - 1])))
        start = k
check([s[0] for s in segments] == [3, 5, 1, 4, 2],
      f"winner segments {[s[0] for s in segments]}")
check(gap(W[0]) > 0, "base winner does not lead at base w")


def bisect_gap(a, b):
    fa = gap(a)
    for _ in range(200):
        mid = (a + b) / 2
        if (gap(mid) > 0) == (fa > 0):
            a, fa = mid, gap(mid)
        else:
            b = mid
    return (a + b) / 2


thr_lo = bisect_gap(0.20, 0.30)
thr_hi = bisect_gap(0.30, 0.45)
for thr, bracket, label in ((thr_lo, (0.20, 0.30), "lo"),
                            (thr_hi, (0.30, 0.45), "hi")):
    root = optimize.brentq(gap, *bracket, xtol=1e-14)
    check(close(thr, root, 1e-9),
          f"threshold {label}: bisection vs brentq")
    check(abs(gap(thr)) < 1e-9,
          f"gap not zero at threshold {label}")
    # grid segment boundary must sit within one grid
    # step (4e-5) plus slack of the bisected threshold
    bounds = [s[2] for s in segments[:-1]]
    check(min(abs(thr - bnd) for bnd in bounds) < 1e-4,
          f"threshold {label} not at a grid segment edge")
check(gap(thr_lo - 0.01) < 0 < gap(thr_lo + 0.01),
      "gap sign change wrong at lo threshold")
check(gap(thr_hi - 0.01) > 0 > gap(thr_hi + 0.01),
      "gap sign change wrong at hi threshold")
C_thr_lo, C_thr_hi = closeness_at(thr_lo), \
    closeness_at(thr_hi)
challenger_lo = int(np.argmax(closeness_at(thr_lo - 0.01))) + 1
challenger_hi = int(np.argmax(closeness_at(thr_hi + 0.01))) + 1
check(close(C_thr_lo[winner - 1],
            C_thr_lo[challenger_lo - 1], 1e-9),
      "winner/challenger not tied at lo threshold")
check(close(C_thr_hi[winner - 1],
            C_thr_hi[challenger_hi - 1], 1e-9),
      "winner/challenger not tied at hi threshold")
stability_width = thr_hi - thr_lo

# --- second normalisation and rank agreement ----------
C2, Dplus2, Dminus2, R2, V2, ideal2, anti2 = \
    topsis(X, W, 2)
order2, rank2_of = order_rank(C2)
check(bool(((R2 > 0) & (R2 <= 1)).all()),
      "max-normalised R2 outside (0,1]")
check(np.allclose(R2.max(axis=0), 1.0),
      "R2 column maxima not 1")
spearman = float(stats.spearmanr(C, C2).statistic)
kendall = float(stats.kendalltau(C, C2).statistic)
pairs = [(i, k) for i in range(M) for k in range(i + 1, M)]
concordant = sum(1 for i, k in pairs
                 if (C[i] - C[k]) * (C2[i] - C2[k]) > 0)
check(concordant + sum(
    1 for i, k in pairs
    if (C[i] - C[k]) * (C2[i] - C2[k]) < 0) == 10,
    "concordant + discordant != 10 pairs")

# witness-only: alternative max convention (x/max for
# cost too, ideal = column min) and weighted sum (SAW)
R_alt = X / X.max(axis=0)
V_alt = R_alt * W
ideal_alt = np.where(BEN, V_alt.max(axis=0),
                     V_alt.min(axis=0))
anti_alt = np.where(BEN, V_alt.min(axis=0),
                    V_alt.max(axis=0))
dp_alt = np.linalg.norm(V_alt - ideal_alt, axis=1)
dm_alt = np.linalg.norm(V_alt - anti_alt, axis=1)
C_alt = dm_alt / (dp_alt + dm_alt)
order_alt, _ = order_rank(C_alt)
saw = R2 @ W
order_saw, _ = order_rank(saw)
check(int(order_alt[0]) == winner,
      "alternative convention changes the winner")
check(int(order_saw[0]) == 3, "SAW winner != 3")

# --- leave-one-out rank reversal -----------------------
removed = int(order[-1])
keep = [i for i in range(1, M + 1) if i != removed]
C_loo = topsis(X[[k - 1 for k in keep]], W, 1)[0]
order_loo_local, _ = order_rank(C_loo)
order_loo = [keep[k - 1] for k in order_loo_local]
reversed_pairs = 0
for a in range(M - 1):
    for b in range(a + 1, M - 1):
        i, k = keep[a] - 1, keep[b] - 1
        if (C[i] - C[k]) * (C_loo[a] - C_loo[b]) < 0:
            reversed_pairs += 1
check(int(order_loo[0]) == winner,
      "leave-one-out changes the winner")

# --- run the .m twice through mr.run_source -----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (2 + 25 + 5 + 5 + 5 + 25 + 25 + 5 + 5
                + 5 + 5 + 5 + 5 + 5 + 5 + 1
                + 17 * 7 + 1 + 1 + 5 + 1 + 1 + 5 + 1
                + 25 + 25 + 5 + 5 + 5 + 5 + 5 + 5 + 5
                + 3 + 1 + 4 + 4 + 4 + 1)
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")

pos = 0


def take(label, expected, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, expected, tol),
          f"{label}: printed {got}, expected {expected}")


def take_matrix(label, A, tol=1e-7):
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            take(f"{label}({i + 1},{j + 1})", A[i, j], tol)


def take_row(label, vec, tol=1e-7):
    for k in range(len(vec)):
        take(f"{label}({k + 1})", vec[k], tol)


take("m", M)
take("n", N)
take_matrix("X", X)
take_row("w", W)
take_row("is_benefit", BEN.astype(float))
take_row("col_norms", col_norms)
take_matrix("R", R)
take_matrix("V", V)
take_row("ideal", ideal)
take_row("anti", anti)
take_row("Dplus", Dplus)
take_row("Dminus", Dminus)
take_row("C", C)
take_row("order", order)
take_row("rank_of", rank_of)
take_row("dominated", dominated.astype(float))
take("margin", margin)
for s in range(len(sweep_t)):
    take(f"sweep t {s}", sweep_t[s])
    take_row(f"sweep C {s}", sweep_C[s])
    take(f"sweep best {s}", sweep_best[s])
take("thr_lo", thr_lo, tol=1e-9)
take("challenger_lo", challenger_lo)
take_row("C_thr_lo", C_thr_lo)
take("thr_hi", thr_hi, tol=1e-9)
take("challenger_hi", challenger_hi)
take_row("C_thr_hi", C_thr_hi)
take("stability_width", stability_width, tol=1e-9)
take_matrix("R2", R2)
take_matrix("V2", V2)
take_row("ideal2", ideal2)
take_row("anti2", anti2)
take_row("Dplus2", Dplus2)
take_row("Dminus2", Dminus2)
take_row("C2", C2)
take_row("order2", order2)
take_row("rank2_of", rank2_of)
take("spearman", spearman)
take("kendall", kendall)
take("concordant", concordant)
take("removed", removed)
take_row("keep", keep)
take_row("C_loo", C_loo)
take_row("order_loo", order_loo)
take("reversed_pairs", reversed_pairs)
check(pos == len(v),
      f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from topsis.m; vectorised "
      f"numpy TOPSIS for both normalisations; dominance "
      f"by pair broadcasting; sensitivity thresholds by "
      f"20001-point brute-force grid, independent "
      f"bisection and scipy brentq; Spearman/Kendall "
      f"from scipy.stats; alternative-convention and "
      f"SAW cross-checks; two mr.run_source runs "
      f"identical).")
print(f"Base (vector norm): order {list(order)}, "
      f"C {np.round(C, 6).tolist()}, winner {winner} "
      f"margin {margin:.6f} over supplier {int(order[1])}; "
      f"D+ {np.round(Dplus, 6).tolist()}, "
      f"D- {np.round(Dminus, 6).tolist()}.")
print(f"Sensitivity: winner segments over price weight "
      f"[0, 0.80]: " + ", ".join(
          f"supplier {s[0]} on [{s[1]:.4f}, {s[2]:.4f}]"
          for s in segments) + ".")
print(f"Thresholds: winner {winner} loses below "
      f"t={thr_lo:.6f} to supplier {challenger_lo} and "
      f"above t={thr_hi:.6f} to supplier {challenger_hi}; "
      f"stability interval [{thr_lo:.6f}, {thr_hi:.6f}] "
      f"width {stability_width:.6f} around base 0.30.")
print(f"Max norm: order {list(order2)}, "
      f"C2 {np.round(C2, 6).tolist()}; Spearman "
      f"{spearman:.4f}, Kendall {kendall:.4f}, "
      f"concordant {concordant}/10 pairs. Alternative "
      f"x/max convention order {list(order_alt)} "
      f"C {np.round(C_alt, 6).tolist()}; SAW order "
      f"{list(order_saw)} scores "
      f"{np.round(saw, 6).tolist()}.")
print(f"Leave-one-out: removed worst supplier {removed}, "
      f"survivor order {order_loo} (base restricted "
      f"{[int(o) for o in order if o != removed]}), "
      f"C_loo {np.round(C_loo, 6).tolist()}, "
      f"reversed pairs {reversed_pairs}.")
