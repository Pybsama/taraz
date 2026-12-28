#!/usr/bin/env python3
"""Independent witness for ahp.m (Analytic Hierarchy
Process, Saaty: four suppliers under cost, quality,
delivery and service).

The five pairwise matrices are parsed out of ahp.m and
cross-checked against the constants below, so script and
witness cannot silently disagree about the judgments.
Everything else is recomputed independently from the
specification in the .m header, with NumPy
eigendecomposition:

  * eigenvector (Perron) and geometric-mean priorities
    of all five matrices, lambda_max, CI and CR with
    Saaty's RI(4) = 0.90;
  * certificates per matrix: reciprocity, unit diagonal,
    every entry on Saaty's 1..9 scale or its reciprocal,
    Perron vector strictly positive with A w =
    lambda_max w to residual 1e-10, lambda_max >= n,
    weights summing to 1, and the geometric mean verified
    as the logarithmic-least-squares solution through its
    normal equations (log g centred equals the row means
    of log A centred);
  * a perfectly consistent matrix built from a known
    weight vector must return that vector by both
    methods with lambda_max = n and CR = 0 -- the anchor
    that both priority methods are implemented as
    claimed;
  * the quality matrix is the one matrix above Saaty's
    CR <= 0.10 line (0.1135), the other four below it;
    the most inconsistent judgment is re-derived by
    exhaustive scan of all six pairs, the single-judgment
    revision (a(3,4): 1 -> 2) is rebuilt and its CR,
    scores, ranking and margin recomputed: CR falls to
    0.0382, the winner survives, suppliers 1 and 3 swap,
    the margin falls from 0.0291 to 0.0103;
  * synthesis scores and rankings by both methods,
    column sums of the local priority matrices, scores
    summing to 1;
  * sensitivity thresholds twice over: closed-form tie
    solving (as in the .m) and a brute-force scan of the
    moved weight t over [0, 1] in steps of 1e-4 for each
    criterion, confirming the winner on each side of
    every claimed threshold and that no flip hides
    between thresholds; the headline cost threshold
    (0.2772 -> 0.3653, supplier 2 takes over) is also
    refined by bisection on the score difference;
  * rank reversal by brute force: each supplier removed
    in turn, submatrix priorities recomputed from
    scratch; removing the worst supplier (3) flips the
    winner from 4 to 1, recorded from the numbers.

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
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "ahp.m"), encoding="utf-8").read()

RI4 = 0.90  # Saaty random index, n = 4

# Expected judgments, cross-checked against ahp.m.
CRIT = [[1, 1/2, 2, 3], [2, 1, 3, 4],
        [1/2, 1/3, 1, 2], [1/3, 1/4, 1/2, 1]]
COST = [[1, 1/2, 2, 1/2], [2, 1, 5, 3],
        [1/2, 1/5, 1, 1/5], [2, 1/3, 5, 1]]
QUAL = [[1, 2, 1/2, 3], [1/2, 1, 1/3, 1],
        [2, 3, 1, 1], [1/3, 1, 1, 1]]
DELIV = [[1, 1/2, 2, 1/3], [2, 1, 3, 1/2],
         [1/2, 1/3, 1, 1/7], [3, 2, 7, 1]]
SERV = [[1, 2, 2, 1/2], [1/2, 1, 2, 1/3],
        [1/2, 1/2, 1, 1/3], [2, 3, 3, 1]]
MATRICES = [np.array(m, dtype=float)
            for m in (CRIT, COST, QUAL, DELIV, SERV)]
NAMES = ["criteria", "cost", "quality", "delivery",
         "service"]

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
def parse_matrix(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    rows = []
    for row in m.group(1).split(";"):
        rows.append([float(Fraction(x)) for x in row.split()])
    return np.array(rows)


for var, want in zip(["C", "A1", "A2", "A3", "A4"], MATRICES):
    check(np.array_equal(parse_matrix(var), want),
          f"matrix {var} in .m disagrees")

# --- priorities, recomputed -------------------------------
def priorities(A):
    """Perron eigenvector and geometric-mean priorities,
    lambda_max, CI, CR (RI by size: 3 -> 0.58, 4 -> 0.90)."""
    n = len(A)
    vals, vecs = np.linalg.eig(A)
    ix = int(np.argmax(vals.real))
    lam = float(vals[ix].real)
    w = np.abs(vecs[:, ix].real)
    w = w / w.sum()
    g = np.prod(A, axis=1) ** (1.0 / n)
    g = g / g.sum()
    ci = (lam - n) / (n - 1)
    ri = {3: 0.58, 4: RI4}[n]
    return w, g, lam, ci, ci / ri


stats = [priorities(A) for A in MATRICES]
wc, gc = stats[0][0], stats[0][1]
P = np.column_stack([stats[k][0] for k in range(1, 5)])
Pg = np.column_stack([stats[k][1] for k in range(1, 5)])
scores = P @ wc
scoresg = Pg @ gc
ranking = list(np.argsort(-scores) + 1)
rankingg = list(np.argsort(-scoresg) + 1)

# Certificates per matrix.
saaty = {float(k) for k in range(1, 10)} | {1.0 / k
                                            for k in range(1, 10)}
for name, A, (w, g, lam, ci, cr) in zip(NAMES, MATRICES, stats):
    check(np.allclose(A * A.T, 1.0, atol=1e-12),
          f"{name}: not reciprocal")
    check(np.allclose(np.diag(A), 1.0),
          f"{name}: diagonal not 1")
    check(all(any(close(a, s, 1e-12) for s in saaty)
              for a in A.ravel()),
          f"{name}: entry off Saaty scale")
    check(bool(np.all(w > 0)), f"{name}: Perron vector not positive")
    check(np.max(np.abs(A @ w - lam * w)) < 1e-10,
          f"{name}: A w != lambda_max w")
    check(lam >= 4 - 1e-12, f"{name}: lambda_max below n")
    check(close(w.sum(), 1.0, 1e-12)
          and close(g.sum(), 1.0, 1e-12),
          f"{name}: priorities do not sum to 1")
    # Geometric mean = logarithmic least squares: centred
    # log g equals centred row means of log A.
    logg = np.log(g)
    rowmeans = np.log(A).mean(axis=1)
    check(np.max(np.abs((logg - logg.mean())
                        - (rowmeans - rowmeans.mean()))) < 1e-12,
          f"{name}: geometric mean fails LLS normal equations")
    check(close(ci, (lam - 4) / 3, 1e-12)
          and close(cr, ci / RI4, 1e-12),
          f"{name}: CI/CR arithmetic")

# Consistent-matrix anchor: both methods exact, CR = 0.
w_true = np.array([0.5, 0.25, 0.15, 0.10])
A_cons = w_true[:, None] / w_true[None, :]
w_c, g_c, lam_c, ci_c, cr_c = priorities(A_cons)
check(np.max(np.abs(w_c - w_true)) < 1e-12,
      "consistent matrix: eigenvector does not recover w")
check(np.max(np.abs(g_c - w_true)) < 1e-12,
      "consistent matrix: geometric mean does not recover w")
check(abs(lam_c - 4) < 1e-12 and abs(cr_c) < 1e-12,
      "consistent matrix: lambda_max != n or CR != 0")

# Consistency verdicts: quality alone above the 0.10 line.
crs = [s[4] for s in stats]
check(crs[2] > 0.10, "quality CR not above 0.10")
check(all(crs[k] <= 0.10 for k in (0, 1, 3, 4)),
      "a matrix besides quality is above CR 0.10")
check(sum(1 for c in crs if c > 0.10) == 1,
      "not exactly one matrix above CR 0.10")
check(close(crs[2], 0.113539, 1e-5),
      f"quality CR {crs[2]:.6f} != 0.113539")
# Method drift grows with inconsistency: largest
# eigenvector/geometric-mean gap is the quality matrix.
gaps = [float(np.max(np.abs(s[0] - s[1]))) for s in stats]
check(int(np.argmax(gaps)) == 2,
      "largest method gap is not the quality matrix")

# --- synthesis ---------------------------------------------
check(np.allclose(P.sum(axis=0), 1.0, atol=1e-12),
      "local priority columns do not sum to 1")
check(close(scores.sum(), 1.0, 1e-12)
      and close(scoresg.sum(), 1.0, 1e-12),
      "scores do not sum to 1")
check(ranking == [4, 2, 1, 3],
      f"eigenvector ranking {ranking} != [4, 2, 1, 3]")
check(rankingg == ranking,
      "geometric-mean ranking differs from eigenvector")
margin = float(np.sort(scores)[-1] - np.sort(scores)[-2])
marging = float(np.sort(scoresg)[-1] - np.sort(scoresg)[-2])
check(close(margin, 0.029094, 1e-5),
      f"margin {margin:.6f} != 0.029094")

# --- sensitivity: closed form + brute-force scan ----------
top = ranking[0] - 1
sens = []  # per criterion (w_c, t_up, ch_up, t_down, ch_down)
for c in range(4):
    def ab(i, c=c):
        b = (scores[i] - wc[c] * P[i, c]) / (1 - wc[c])
        return P[i, c] - b, b
    a_top, b_top = ab(top)
    t_up, ch_up, t_down, ch_down = -1.0, 0, -1.0, 0
    for i in range(4):
        if i == top:
            continue
        a_i, b_i = ab(i)
        t_tie = (b_i - b_top) / (a_top - a_i)
        if wc[c] < t_tie <= 1 and (ch_up == 0 or t_tie < t_up):
            t_up, ch_up = t_tie, i + 1
        if 0 <= t_tie < wc[c] and (ch_down == 0
                                   or t_tie > t_down):
            t_down, ch_down = t_tie, i + 1
    sens.append((wc[c], t_up, ch_up, t_down, ch_down))

    # Brute force: winner at every t on a 1e-4 grid.
    def winner_at(t, c=c):
        w_t = wc * (1 - t) / (1 - wc[c])
        w_t[c] = t
        return int(np.argmax(P @ w_t)) + 1
    grid = np.arange(0.0, 1.0 + 1e-9, 1e-4)
    winners = [winner_at(t) for t in grid]
    # Winner at the current weight is the ranking winner.
    check(winner_at(wc[c]) == top + 1,
          f"criterion {c + 1}: winner at current weight wrong")
    # Every grid point strictly between the thresholds
    # keeps the winner; beyond a threshold the named
    # challenger (or another, further out) leads.
    lo = t_down if ch_down else -1.0
    hi = t_up if ch_up else 2.0
    inside = [winners[k] for k, t in enumerate(grid)
              if lo + 2e-4 < t < hi - 2e-4]
    check(all(w == top + 1 for w in inside),
          f"criterion {c + 1}: winner flips inside thresholds")
    if ch_up:
        check(winner_at(min(1.0, t_up + 2e-4)) == ch_up,
              f"criterion {c + 1}: challenger above t_up wrong")
        check(winner_at(t_up - 2e-4) == top + 1,
              f"criterion {c + 1}: winner below t_up wrong")
    if ch_down:
        check(winner_at(max(0.0, t_down - 2e-4)) == ch_down,
              f"criterion {c + 1}: challenger below t_down wrong")
        check(winner_at(t_down + 2e-4) == top + 1,
              f"criterion {c + 1}: winner above t_down wrong")
    if not ch_up:
        check(winners[-1] == top + 1,
              f"criterion {c + 1}: winner at t=1 despite no t_up")
    if not ch_down:
        check(winners[0] == top + 1,
              f"criterion {c + 1}: winner at t=0 despite no t_down")

# Headline thresholds, recorded from the numbers.
check(close(sens[0][1], 0.365322, 1e-5) and sens[0][2] == 2,
      "cost flip threshold/challenger wrong")
check(close(sens[1][1], 0.614148, 1e-5) and sens[1][2] == 3,
      "quality flip threshold/challenger wrong")
check(close(sens[2][3], 0.046639, 1e-5) and sens[2][4] == 2,
      "delivery flip threshold/challenger wrong")
check(sens[3][2] == 0 and sens[3][4] == 0,
      "service weight can dethrone the winner somewhere")

# Bisection refinement of the cost threshold: root of
# score_2(t) - score_4(t) with other weights rescaled.
def cost_diff(t):
    w_t = wc * (1 - t) / (1 - wc[0])
    w_t[0] = t
    s_t = P @ w_t
    return s_t[1] - s_t[3]
lo_b, hi_b = wc[0], 0.9
check(cost_diff(lo_b) < 0 < cost_diff(hi_b),
      "cost bisection bracket does not straddle the tie")
for _ in range(80):
    mid = 0.5 * (lo_b + hi_b)
    if cost_diff(mid) < 0:
        lo_b = mid
    else:
        hi_b = mid
check(abs(0.5 * (lo_b + hi_b) - sens[0][1]) < 1e-9,
      "bisected cost threshold disagrees with closed form")

# --- most inconsistent judgment + revision -----------------
wq = stats[2][0]
devs = [(abs(math.log(QUAL[i][j] * wq[j] / wq[i])), i, j)
        for i in range(4) for j in range(i + 1, 4)]
dev, bi, bj = max(devs)
check((bi, bj) == (2, 3),
      f"most inconsistent pair {(bi + 1, bj + 1)} != (3, 4)")
check(close(QUAL[bi][bj], 1.0) and close(wq[bi] / wq[bj],
                                         1.995658, 1e-5),
      "stated/implied quality judgment wrong")
qual_r = np.array(QUAL, dtype=float)
qual_r[bi, bj] = 2.0
qual_r[bj, bi] = 0.5
w_qr, _, lam_qr, ci_qr, cr_qr = priorities(qual_r)
P_r = P.copy()
P_r[:, 1] = w_qr
scores_r = P_r @ wc
ranking_r = list(np.argsort(-scores_r) + 1)
margin_r = float(np.sort(scores_r)[-1] - np.sort(scores_r)[-2])
check(cr_qr <= 0.10 and close(cr_qr, 0.038200, 1e-5),
      f"revised quality CR {cr_qr:.6f}")
check(ranking_r == [4, 2, 3, 1],
      f"revised ranking {ranking_r} != [4, 2, 3, 1]")
check(close(margin_r, 0.010328, 1e-5) and margin_r < margin / 2,
      f"revised margin {margin_r:.6f}")

# --- rank reversal: remove each supplier -------------------
removals = []
for r in range(4):
    idx = [i for i in range(4) if i != r]
    P_rm = np.column_stack([
        priorities(MATRICES[k][np.ix_(idx, idx)])[0]
        for k in range(1, 5)])
    s_rm = P_rm @ wc
    removals.append((idx, s_rm, idx[int(np.argmax(s_rm))] + 1))
    check(close(s_rm.sum(), 1.0, 1e-12),
          f"removing {r + 1}: scores do not sum to 1")
check(removals[2][2] == 1,
      "removing worst supplier 3 does not flip winner to 1")
check(removals[0][2] == 4 and removals[1][2] == 4,
      "removing supplier 1 or 2 changes the winner")
check(removals[3][2] == 2,
      "removing winner 4 does not crown runner-up 2")
check(int(np.argmin(scores)) + 1 == 3,
      "supplier 3 is not the worst (removal premise)")

# --- expected printed stream, rebuilt from the rules -------
expected = [4, 4]
for A in MATRICES:
    expected += list(A.ravel())
for w, g, lam, ci, cr in stats:
    expected += list(w) + list(g)
    expected += [float(np.max(np.abs(w - g))), lam, ci, cr]
expected += list(P.ravel()) + list(Pg.ravel())
expected += list(scores) + list(scoresg)
expected += [float(np.max(np.abs(scores - scoresg)))]
expected += ranking + rankingg + [margin, marging]
for row in sens:
    expected += list(row)
expected += [bi + 1, bj + 1, QUAL[bi][bj], wq[bi] / wq[bj], dev]
expected += [2.0] + list(w_qr) + [lam_qr, ci_qr, cr_qr]
expected += list(scores_r) + ranking_r + [margin_r]
for idx, s_rm, win in removals:
    expected += list(s_rm) + [win]

out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "ahp.m")],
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
      f"the independent recomputation (five matrices parsed "
      f"from ahp.m and cross-checked, eigenvector and "
      f"geometric-mean priorities, lambda_max/CI/CR with "
      f"RI(4) = 0.90, synthesis by both methods, closed-form "
      f"sensitivity thresholds, most-inconsistent judgment "
      f"and its revision, four supplier removals; integers "
      f"exact, other values rel. tol. 1e-6), plus "
      f"certificates: reciprocity, Saaty scale, Perron "
      f"residual A w = lambda_max w < 1e-10 and geometric-"
      f"mean LLS normal equations on all five matrices; "
      f"consistent-matrix anchor exact by both methods "
      f"(CR = 0); sensitivity thresholds confirmed by "
      f"brute-force scan of t over [0, 1] at 1e-4 steps per "
      f"criterion and the cost threshold by 80-step "
      f"bisection; rank reversal recomputed from submatrices.")
print(f"Criteria weights (eigenvector) "
      f"{[round(float(x), 4) for x in wc]} "
      f"(cost, quality, delivery, service); CRs "
      f"{[round(float(c), 4) for c in crs]} -- quality "
      f"alone above Saaty's 0.10 line. Largest "
      f"eigenvector/geometric-mean priority gap per matrix "
      f"{[round(g, 4) for g in gaps]}, largest in the "
      f"inconsistent quality matrix.")
print(f"Scores {[round(float(x), 4) for x in scores]} "
      f"(geometric mean {[round(float(x), 4) for x in scoresg]}), "
      f"ranking {ranking} by both methods, margin "
      f"{margin:.4f}. Sensitivity: cost weight "
      f"{wc[0]:.4f} -> {sens[0][1]:.4f} hands the win to "
      f"supplier 2; quality -> {sens[1][1]:.4f} to supplier "
      f"3; delivery -> {sens[2][3]:.4f} to supplier 2; no "
      f"service weight in [0, 1] dethrones supplier 4.")
print(f"Most inconsistent judgment: quality a(3,4) stated "
      f"1, implied {wq[bi] / wq[bj]:.4f}; revising it to 2 "
      f"drops quality CR {crs[2]:.4f} -> {cr_qr:.4f}, keeps "
      f"supplier 4 first but swaps 1 and 3 "
      f"(ranking {ranking_r}) and cuts the margin "
      f"{margin:.4f} -> {margin_r:.4f}. Rank reversal: "
      f"removing worst supplier 3 flips the winner 4 -> 1 "
      f"(scores {dict(zip([i + 1 for i in removals[2][0]], [round(float(x), 4) for x in removals[2][1]]))}); "
      f"removing 1 or 2 keeps 4, removing 4 crowns 2.")
