#!/usr/bin/env python3
"""Independent witness for fracfact.m (fractional
factorial DOE: 2^(5-1) resolution V with E = ABCD,
effect estimation and Lenth significance on stated
synthetic data; 2^(7-4) resolution-III screening
design, defining relation, word-length pattern, main
-effect alias chains, and a full fold-over clearing
main effects of two-factor interactions).

Independent routes, deliberately different from the .m
(which builds designs by bit arithmetic on run index
and derives aliases by mask XOR loops):
(1) Designs are rebuilt with itertools.product over
    coded levels and generator products; y is parsed
    out of fracfact.m and also regenerated from the
    stated true model (intercept 50, effects A 8 B 5
    C 2 D 0.6 E 4, AB 2.4 AC 0.4 CE 1.6) plus the
    stated noise vector, in exact Fraction arithmetic.
(2) Effects/SS by exact rational contrasts and again
    by numpy least squares on the 16x16 model matrix
    (intercept + 15 terms); the two routes must agree,
    X'X must be 16*I, and SS must partition SST.
(3) Alias structure by set symmetric difference (the
    defining-relation group as frozensets), not masks:
    resolution V chains pair each main with a 4-factor
    term and each 2-factor with a 3-factor term; the
    2^(7-4) defining relation has 16 words with
    word-length pattern A3=7, A4=7, A7=1, resolution
    III, and A = BD = CE = FG (checked by name).
(4) Lenth PSE/ME/SME recomputed with statistics.median
    and scipy.stats.t.ppf; the active set must be
    exactly {A, B, C, E, AB, CE} under both ME and SME.
(5) Fold-over correlations by brute force over all
    main x two-factor column pairs, before (max 1) and
    after the full fold-over (max 0); also every main
    column of the 8-run design must equal one of its
    aliased two-factor columns entry by entry.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import math
import os
import re
import statistics
import sys
from fractions import Fraction as F

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "fracfact.m"),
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


NAMES5 = "ABCDE"
NAMES7 = "ABCDEFG"

# --- part 1 design via itertools.product -----------------
# standard order, A varying fastest: product over the
# reversed factor list, then reverse each tuple back.
X = []
for tup in itertools.product([-1, 1], repeat=4):
    a, b, c, d = tup[::-1]
    X.append([a, b, c, d, a * b * c * d])
check(len(X) == 16, "16 runs")
check(all(row[4] == row[0] * row[1] * row[2] * row[3]
          for row in X), "E = ABCD every run")
check(all(math.prod(row) == 1 for row in X),
      "ABCDE column is +1 (defining relation)")

# y parsed from the .m, and regenerated exactly
body = re.search(r"^y = \[(.*?)\]';", SRC, re.M | re.S).group(1)
y_parsed = [F(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?",
                       body.replace("...", " "))]
true_eff = {"A": F(8), "B": F(5), "C": F(2), "D": F(3, 5),
            "E": F(4), "AB": F(12, 5), "AC": F(2, 5),
            "CE": F(8, 5)}
noise = [F(v) for v in
         ["0.3", "-0.2", "0.1", "-0.4", "0.2", "0.0",
          "-0.3", "0.25", "-0.15", "0.35", "-0.25",
          "0.05", "0.4", "-0.1", "-0.2", "0.15"]]


def col_of(term, design, names):
    idx = [names.index(ch) for ch in term]
    return [math.prod(row[j] for j in idx) for row in design]


y_exact = []
for i, row in enumerate(X):
    v = F(50) + noise[i]
    for term, eff in true_eff.items():
        v += eff / 2 * math.prod(
            row[NAMES5.index(ch)] for ch in term)
    y_exact.append(v)
check(y_parsed == y_exact,
      "y in .m equals stated true model + noise")
y = y_exact

terms = ([NAMES5[j] for j in range(5)]
         + [NAMES5[a] + NAMES5[b]
            for a, b in itertools.combinations(range(5), 2)])
term_masks = [sum(1 << NAMES5.index(ch) for ch in t)
              for t in terms]
check(term_masks == [1, 2, 4, 8, 16, 3, 5, 9, 17, 6, 10,
                     18, 12, 20, 24], "term masks hand")

# alias chains by set symmetric difference with ABCDE
defining5 = frozenset("ABCDE")
alias_terms = []
for t in terms:
    alias = "".join(sorted(set(t) ^ defining5))
    alias_terms.append(alias)
    check(col_of(alias, X, NAMES5) == col_of(t, X, NAMES5),
          f"alias column {alias} equals {t}")
    check(len(alias) == (4 if len(t) == 1 else 3),
          f"resolution V alias order for {t}")
alias_masks = [sum(1 << NAMES5.index(ch) for ch in t)
               for t in alias_terms]
check(len(set(terms) | set(alias_terms)) == 30,
      "15 chains cover 30 of 31 non-identity effects")

# effects: exact contrasts and numpy least squares
effects = []
for t in terms:
    col = col_of(t, X, NAMES5)
    effects.append(sum(F(c) * y[i]
                       for i, c in enumerate(col)) / 8)
SS = [16 * e * e / 4 for e in effects]
mean_y = sum(y) / 16
SST = sum((v - mean_y) ** 2 for v in y)
check(sum(SS) == SST, "SS partition SST exactly")
check(mean_y == F(4001, 80), "mean hand value")

M = np.column_stack(
    [np.ones(16)] + [col_of(t, X, NAMES5) for t in terms])
check(np.array_equal(M.T @ M, 16 * np.eye(16)),
      "X'X = 16 I (orthogonal)")
beta, *_ = np.linalg.lstsq(M, np.array([float(v) for v in y]),
                           rcond=None)
check(close(beta[0], float(mean_y), 1e-12),
      "lstsq intercept = mean")
for t in range(15):
    check(close(2 * beta[t + 1], float(effects[t]), 1e-12),
          f"lstsq effect {terms[t]} vs exact contrast")
check(effects[0] == 8, "A effect exactly 8 (noise cancels)")
check(effects[terms.index("D")] == F(51, 80),
      "D effect hand value 0.6375")

# Lenth
abs_eff = [abs(float(e)) for e in effects]
s0 = 1.5 * statistics.median(abs_eff)
kept = [v for v in abs_eff if v < 2.5 * s0]
PSE = 1.5 * statistics.median(kept)
d_lenth = 15 / 3
ME = stats.t.ppf(0.975, d_lenth) * PSE
gamma_q = (1 + 0.95 ** (1 / 15)) / 2
SME = stats.t.ppf(gamma_q, d_lenth) * PSE
sig_ME = [1 if v > ME else 0 for v in abs_eff]
sig_SME = [1 if v > SME else 0 for v in abs_eff]
active = [terms[t] for t in range(15) if sig_ME[t]]
check(active == ["A", "B", "C", "E", "AB", "CE"],
      f"ME active set {active}")
check(sig_ME == sig_SME, "SME active set equals ME set")
check(close(PSE, 0.290625, 1e-12), "PSE hand value")
check(abs_eff[terms.index("D")] < ME, "D inactive by ME")

coef = [effects[t] / 2 if sig_ME[t] else F(0)
        for t in range(15)]
SS_red = sum(SS[t] for t in range(15) if sig_ME[t])
R2 = SS_red / SST
check(R2 > F(99, 100), "reduced R2 above 0.99")
x_best = [1, 1, 1, 0, 1]
pred = mean_y
for t in range(15):
    s = math.prod(x_best[NAMES5.index(ch)] for ch in terms[t])
    pred += coef[t] * s
check(abs(float(pred - y[15])) < 1,
      "prediction within 1 of observed best run")

# --- part 2: 2^(7-4) by set algebra ----------------------
gen_words_sets = [frozenset(w)
                  for w in ("ABD", "ACE", "BCF", "ABCG")]
gen_masks = [sum(1 << NAMES7.index(ch) for ch in w)
             for w in ("ABD", "ACE", "BCF", "ABCG")]
check(gen_masks == [11, 21, 38, 71], "generator masks hand")
defining = set()
for r in range(5):
    for combo in itertools.combinations(gen_words_sets, r):
        w = frozenset()
        for g in combo:
            w = w ^ g
        defining.add(w)
check(len(defining) == 16, "16 defining words")
from collections import Counter
wlp = Counter(len(w) for w in defining)
check(wlp == Counter({0: 1, 3: 7, 4: 7, 7: 1}),
      f"word-length pattern {dict(wlp)}")
resolution2 = min(len(w) for w in defining if w)
check(resolution2 == 3, "resolution III")
def_masks_sorted = sorted(
    sum(1 << NAMES7.index(ch) for ch in w) for w in defining)
lens_sorted = sorted(len(w) for w in defining)

alias2 = []
for j in range(7):
    main = frozenset(NAMES7[j])
    chain = sorted(
        sum(1 << NAMES7.index(ch) for ch in (main ^ w))
        for w in defining if len(main ^ w) <= 2)
    alias2.append(chain)
    check(len(chain) == 4,
          f"{NAMES7[j]} has 3 two-factor aliases")
check(alias2[0] == [1, 10, 20, 96],
      "A = BD = CE = FG by mask")

X2 = []
for tup in itertools.product([-1, 1], repeat=3):
    a, b, c = tup[::-1]
    X2.append([a, b, c, a * b, a * c, b * c, a * b * c])
for j in range(7):
    for mask in alias2[j]:
        if mask.bit_count() == 2:
            term = "".join(NAMES7[q] for q in range(7)
                           if mask >> q & 1)
            check(col_of(term, X2, NAMES7)
                  == [row[j] for row in X2],
                  f"{NAMES7[j]} column equals {term} column")


def max_corr(design):
    n = len(design)
    best = 0.0
    for a in range(7):
        for b, c in itertools.combinations(range(7), 2):
            acc = sum(row[a] * row[b] * row[c]
                      for row in design)
            best = max(best, abs(acc) / n)
    return best


X_fold = X2 + [[-v for v in row] for row in X2]
mc_before = max_corr(X2)
mc_fold = max_corr(X_fold)
check(mc_before == 1.0, "main/2fi fully aliased before fold")
check(mc_fold == 0.0, "fold-over clears mains of 2fi")
mc_mm = max(abs(sum(row[a] * row[b] for row in X_fold)) / 16
            for a in range(7) for b in range(7) if a != b)
check(mc_mm == 0.0, "fold-over mains mutually orthogonal")

# --- expected printed stream -----------------------------
def flat(mat):
    return [float(v) for r in mat for v in r]


expected = (
    [5, 1, 16, 32, 50.0]
    + flat(X)
    + [float(v) for v in y]
    + term_masks + alias_masks
    + [float(e) for e in effects]
    + [float(s) for s in SS]
    + [float(100 * s / SST) for s in SS]
    + [float(mean_y), float(SST), float(sum(SS)), 0.0]
    + [s0, PSE, d_lenth, ME, SME]
    + sig_ME + sig_SME
    + [sum(sig_ME), sum(sig_SME)]
    + [float(c) for c in coef]
    + [float(R2), float(SST - SS_red), float(pred),
       float(y[15]), float(pred - y[15])]
    + [16, 0]
    + [7, 4, 8, 128, 93.75]
    + gen_masks + def_masks_sorted + lens_sorted
    + [7, 7, 1, 3]
    + flat(alias2)
    + flat(X2)
    + [mc_before, mc_fold, mc_mm]
    + [0, 16, 0])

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

print(f"FRACFACT: 2^(5-1) res V, active "
      f"{'/'.join(active)}, PSE {PSE:.6f}, ME {ME:.4f}, "
      f"SME {SME:.4f}, R2 {float(R2):.6f}, "
      f"pred {float(pred):.4f} vs y16 {float(y[15]):.2f}; "
      f"2^(7-4) res III WLP A3=7 A4=7 A7=1, "
      f"fold-over corr {mc_before:.0f} -> {mc_fold:.0f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
