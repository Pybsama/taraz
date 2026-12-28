#!/usr/bin/env python3
"""Independent witness for fmea.m (design FMEA of a
warehouse AGV: RPN vs a cardinal expected-loss
model, corrective-action portfolio under a budget
chosen by exact optimum, two greedies, and a
severity-gated optimum).

Different route from the .m throughout.  The .m
solves the knapsack by dynamic programming over
integer costs; here every portfolio (main, gated,
budget sweep, catastrophe-multiplier sweep) is
re-found by brute-force enumeration of all 4096
subsets, and uniqueness of each optimum is
checked.  Ranks come from scipy rankdata,
Spearman/Kendall from scipy.stats, RPN
attainability from a set comprehension over all
1000 (S,O,D) triples, greedies from sorted order.
Total expected loss is also checked by seeded
Monte Carlo simulation of fleet-years (binomial
occurrences thinned by escape probability).

Structural claims checked, not just numbers: the
RPN >= 100 threshold flags 11 of 12 modes yet
misses the only S = 10 mode; only 120 of 1000 RPN
values are attainable; 50 of 200 S >= 9 rating
combinations fall below the threshold; equal RPNs
hide expected losses differing by 1.5x; the
RPN-greedy portfolio forgoes ~22% of the optimum
benefit and benefit/cost greedy ~2.3%; the
severity gate (S >= 9 mandatory, cost 160 of the
200 budget) forgoes 91,750 of benefit, the
quantified price of the gate; the thermal-runaway
action enters the unconstrained optimum only when
the catastrophe multiplier reaches 20 (not at 10);
no action claims a severity change.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "fmea.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

SEV = [10, 9, 9, 9, 8, 8, 7, 7, 6, 6, 5, 4]
OCC = [2, 3, 4, 2, 3, 5, 4, 3, 6, 6, 7, 8]
DET = [3, 4, 6, 7, 5, 4, 6, 8, 5, 3, 4, 5]
ACT = [35, 30, 70, 25, 55, 70, 35, 18, 65, 30, 25, 45]
NOCC = [1, 2, 3, 2, 2, 3, 3, 3, 4, 4, 5, 6]
NDET = [2, 3, 3, 3, 4, 3, 4, 3, 3, 2, 3, 3]
POCC = [1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2,
        3e-2, 0.1, 0.2]
ESC = [0.001, 0.01, 0.05, 0.10, 0.20, 0.35, 0.50,
       0.70, 0.85, 0.95]
SEVC = [100, 300, 1000, 3000, 8000, 20000, 50000,
        120000, 300000, 1000000]
N, FLEET, BUDGET, THR, GATE = 12, 5000, 200, 100, 9

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- data parsed from the .m, cross-checked ----------
check("SYNTHETIC DATA" in SRC, "synthetic label missing")
check("newSev" not in SRC,
      "an action claims a severity change")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    return [float(x) for x in
            m.group(1).replace("...", " ").split()]


for name, want in [("sev", SEV), ("occ", OCC),
                   ("det", DET), ("actCost", ACT),
                   ("newOcc", NOCC), ("newDet", NDET),
                   ("occProb", POCC),
                   ("escapeProb", ESC),
                   ("sevCost", SEVC)]:
    got = parse_vec(name)
    check(got == [float(x) for x in want],
          f"{name} in .m {got} != {want}")
for name, want in [("nModes", N), ("fleet", FLEET),
                   ("budget", BUDGET),
                   ("threshold", THR),
                   ("sevGate", GATE)]:
    got = float(re.search(rf"^{name} = ([0-9.]+);",
                          SRC, re.M).group(1))
    check(got == want, f"{name} in .m {got} != {want}")

# --- independent machinery ---------------------------
check(all(POCC[i] < POCC[i + 1] for i in range(9)),
      "occProb map not increasing")
check(all(ESC[i] < ESC[i + 1] for i in range(9)),
      "escapeProb map not increasing")
check(all(SEVC[i] < SEVC[i + 1] for i in range(9)),
      "sevCost map not increasing")

rpn = [SEV[i] * OCC[i] * DET[i] for i in range(N)]
el = [FLEET * POCC[OCC[i] - 1] * ESC[DET[i] - 1]
      * SEVC[SEV[i] - 1] for i in range(N)]
new_rpn = [SEV[i] * NOCC[i] * NDET[i] for i in range(N)]
new_el = [FLEET * POCC[NOCC[i] - 1] * ESC[NDET[i] - 1]
          * SEVC[SEV[i] - 1] for i in range(N)]
ben = [el[i] - new_el[i] for i in range(N)]
bcr = [ben[i] / (ACT[i] * 1000) for i in range(N)]
mand = [1 if SEV[i] >= GATE else 0 for i in range(N)]
total_el = sum(el)
mand_cost = sum(mand[i] * ACT[i] for i in range(N))

check(all(b > 0 for b in ben), "a benefit is not positive")
check(all(new_rpn[i] < rpn[i] for i in range(N)),
      "an action does not reduce RPN")
check(all(NOCC[i] <= OCC[i] and NDET[i] <= DET[i]
          for i in range(N)),
      "an action worsens O or D")

# The threshold trap.
flagged = [i for i in range(N) if rpn[i] >= THR]
check(len(flagged) == 11, f"flagged {len(flagged)} != 11")
check([i for i in range(N) if i not in flagged] == [0],
      "the unflagged mode is not the thermal runaway")
check(SEV[0] == 10 and rpn[0] == 60,
      "thermal runaway is not S=10, RPN=60")
check(sum(mand) == 4 and mand_cost == 160,
      "mandatory set/cost")

# Equal RPN, unequal expected loss.
by_rpn = {}
for i in range(N):
    by_rpn.setdefault(rpn[i], []).append(i)
tie_pairs = [v for v in by_rpn.values() if len(v) > 1]
check(sorted(rpn[v[0]] for v in tie_pairs)
      == [108, 160, 168], f"RPN ties {tie_pairs}")
ratios = [max(el[i] for i in v) / min(el[i] for i in v)
          for v in tie_pairs]
check(close(max(ratios), 1.5),
      f"max EL ratio at equal RPN {max(ratios)}")

# Ranks and correlations via scipy (1 = worst).
rank_r = stats.rankdata([-x for x in rpn])
rank_e = stats.rankdata([-x for x in el])
spear = stats.spearmanr(rpn, el).statistic
kend = stats.kendalltau(rpn, el).statistic
check(0.79 < spear < 0.81, f"Spearman {spear}")
check(0.65 < kend < 0.67, f"Kendall {kend}")

# RPN attainability over all rating triples.
triples = [(s, o, d) for s in range(1, 11)
           for o in range(1, 11) for d in range(1, 11)]
attain = len({s * o * d for s, o, d in triples})
sge9 = [(s, o, d) for s, o, d in triples if s >= GATE]
sge9_below = sum(1 for s, o, d in sge9
                 if s * o * d < THR)
rpn60 = sum(1 for s, o, d in triples if s * o * d == 60)
rpn_ge = sum(1 for s, o, d in triples
             if s * o * d >= THR)
check((attain, sge9_below, len(sge9), rpn60, rpn_ge)
      == (120, 50, 200, 24, 513),
      f"attainability {(attain, sge9_below, len(sge9), rpn60, rpn_ge)}")

# Portfolios by brute-force subset enumeration.
ALL_SUBSETS = [idx for r in range(N + 1)
               for idx in itertools.combinations(
                   range(N), r)]


def brute_opt(benefit, budget, forced=()):
    best, best_idx, n_best = -1.0, None, 0
    for idx in ALL_SUBSETS:
        if not set(forced) <= set(idx):
            continue
        if sum(ACT[i] for i in idx) > budget:
            continue
        val = sum(benefit[i] for i in idx)
        if val > best + 1e-9:
            best, best_idx, n_best = val, idx, 1
        elif abs(val - best) <= 1e-9:
            n_best += 1
    return best, best_idx, n_best


def greedy(crit, budget):
    sel, spent = [], 0
    for i in sorted(range(N), key=lambda i: (-crit[i], i)):
        if spent + ACT[i] <= budget:
            sel.append(i)
            spent += ACT[i]
    return tuple(sorted(sel))


mand_idx = tuple(i for i in range(N) if mand[i])
opt_ben, opt_idx, opt_n = brute_opt(ben, BUDGET)
gate_ben, gate_idx, gate_n = brute_opt(ben, BUDGET,
                                       forced=mand_idx)
gbcr_idx = greedy(bcr, BUDGET)
grpn_idx = greedy(rpn, BUDGET)
portfolios = []
for idx in (opt_idx, gbcr_idx, grpn_idx, gate_idx):
    portfolios.append((sum(ACT[i] for i in idx),
                       sum(ben[i] for i in idx), idx))
check(opt_n == 1 and gate_n == 1,
      f"optimum not unique ({opt_n}, {gate_n})")
check(close(opt_ben, 319750) and portfolios[0][0] == 200,
      f"optimum {opt_ben} cost {portfolios[0][0]}")
check(close(portfolios[1][1], 312250),
      f"greedy BCR {portfolios[1][1]}")
check(close(portfolios[2][1], 248500),
      f"greedy RPN {portfolios[2][1]}")
check(close(gate_ben, 228000),
      f"gated optimum {gate_ben}")
check(close(opt_ben - gate_ben, 91750),
      "price of the severity gate")
check(0 not in opt_idx and 0 in gate_idx,
      "thermal action should be gated-in, optimum-out")
check(0.21 < (opt_ben - portfolios[2][1]) / opt_ben < 0.23,
      "RPN-greedy forgone share")
check(0.02 < (opt_ben - portfolios[1][1]) / opt_ben < 0.03,
      "BCR-greedy forgone share")

# Budget sweep by brute force.
budget_rows = []
for bk in (100, 150, 200, 250, 300, 350):
    ob, _, on = brute_opt(ben, bk)
    feas = mand_cost <= bk
    gb = brute_opt(ben, bk, forced=mand_idx)[0] \
        if feas else 0.0
    budget_rows.append((bk, ob, 1.0 if feas else 0.0, gb))
    check(on == 1, f"budget {bk} optimum not unique")
check([r[2] for r in budget_rows]
      == [0.0, 0.0, 1.0, 1.0, 1.0, 1.0],
      "gated feasibility across budgets")
check(all(budget_rows[k][1] <= budget_rows[k + 1][1]
          for k in range(5)),
      "optimum benefit not monotone in budget")

# Catastrophe-multiplier sweep by brute force.
lambda_rows = []
for lam in (1, 2, 5, 10, 20):
    bl = [ben[i] * lam if mand[i] else ben[i]
          for i in range(N)]
    ob, oi, on = brute_opt(bl, BUDGET)
    gb = brute_opt(bl, BUDGET, forced=mand_idx)[0]
    lambda_rows.append((lam, ob,
                        1.0 if 0 in oi else 0.0,
                        gb, ob - gb))
    check(on == 1, f"lambda {lam} optimum not unique")
check([r[2] for r in lambda_rows] == [0, 0, 0, 0, 1],
      "thermal action entry across lambda")

# Rating shifts.
def shifted_total(do, dd):
    return sum(FLEET
               * POCC[min(10, max(1, OCC[i] + do)) - 1]
               * ESC[min(10, max(1, DET[i] + dd)) - 1]
               * SEVC[SEV[i] - 1] for i in range(N))


shifts = [shifted_total(1, 0), shifted_total(-1, 0),
          shifted_total(0, -1), shifted_total(0, 1)]
check(shifts[0] > 3 * total_el and shifts[1] < total_el,
      "occurrence shift magnitudes")

# Monte Carlo fleet-years vs analytic total EL.
rng = np.random.default_rng(20261227)
reps = 200000
sim_total = np.zeros(reps)
for i in range(N):
    occurs = rng.binomial(FLEET, POCC[OCC[i] - 1], reps)
    escapes = rng.binomial(occurs, ESC[DET[i] - 1])
    sim_total += escapes * SEVC[SEV[i] - 1]
mc_mean = float(np.mean(sim_total))
check(close(mc_mean, total_el, 0.01),
      f"MC total EL {mc_mean} vs analytic {total_el}")

# --- expected printed stream, in .m order ------------
exp = [N, FLEET, BUDGET, THR, GATE]
for r in range(10):
    exp += [POCC[r], ESC[r], SEVC[r]]
for i in range(N):
    exp += [SEV[i], OCC[i], DET[i], rpn[i],
            POCC[OCC[i] - 1], ESC[DET[i] - 1],
            SEVC[SEV[i] - 1], el[i], rank_r[i],
            rank_e[i], mand[i], ACT[i], NOCC[i],
            NDET[i], new_rpn[i], new_el[i], ben[i],
            bcr[i]]
exp += [total_el, sum(ACT), sum(ben), len(flagged),
        sum(mand), mand_cost, max(rpn), min(rpn),
        spear, kend, attain, sge9_below, len(sge9),
        rpn60, rpn_ge]
for cost, benefit, idx in portfolios:
    exp += [cost, benefit, total_el - benefit]
    exp += [1.0 if i in idx else 0.0 for i in range(N)]
exp += [portfolios[0][1] - portfolios[1][1],
        portfolios[0][1] - portfolios[2][1],
        portfolios[0][1] - portfolios[3][1],
        portfolios[3][1] / portfolios[0][1]]
for row in budget_rows:
    exp += list(row)
for row in lambda_rows:
    exp += list(row)
for fl in (1000, 5000, 20000):
    exp += [fl, total_el * fl / FLEET]
exp += shifts
exp += [0.0, 0.0, 0.0, 0.0]
check(len(exp) == 393, f"expected stream {len(exp)} != 393")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 393, f"printed {len(v)}, expected 393")
for i, want in enumerate(exp):
    tol = 1e-6 if i >= 389 else 1e-7
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (fmea: 12 modes, "
      f"total EL {total_el:.0f}/yr on {FLEET} "
      f"vehicle-years (MC {mc_mean:.0f}), threshold "
      f"{THR} flags {len(flagged)}/12 yet misses the "
      f"S=10 thermal runaway (RPN {rpn[0]}), "
      f"attainable RPN {attain}/1000, S>=9 below "
      f"threshold {sge9_below}/{len(sge9)}, Spearman "
      f"{spear:.3f} Kendall {kend:.3f}, budget "
      f"{BUDGET}k optimum benefit {opt_ben:.0f} "
      f"(unique, brute force) vs BCR-greedy "
      f"{portfolios[1][1]:.0f} vs RPN-greedy "
      f"{portfolios[2][1]:.0f} vs severity-gated "
      f"{gate_ben:.0f} (gate price "
      f"{opt_ben - gate_ben:.0f}), thermal action "
      f"enters unconstrained optimum only at lambda "
      f"20; brute-force subsets + scipy ranks/"
      f"correlations + Monte Carlo vs .m DP, two "
      f"mr.run_source runs identical).")
