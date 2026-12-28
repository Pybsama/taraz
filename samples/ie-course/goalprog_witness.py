#!/usr/bin/env python3
"""Independent witness for goalprog.m (goal programming
for a four-product plant: four conflicting targets --
profit, emissions, quality, units -- over hard resource
limits and a contracted minimum output; individual
optima, weighted/Archimedean GP, weight scenarios,
lexicographic/preemptive GP under three priority
orders, emissions-target and profit-weight sweeps).

Everything is recomputed independently from the
specification in the .m header; parameters are parsed
out of goalprog.m and cross-checked against constants
below.

Independent formulation, deliberately different from
the .m: the .m carries a deviation PAIR (dMinus, dPlus)
per goal with an equality goal constraint; this witness
uses ONE penalised slack s(i) per goal in inequality
form -- s(i) >= target - goal for "at least" goals,
s(i) >= goal - target for emissions, s >= 0 -- solved
by scipy.optimize.linprog (HiGHS).  Lexicographic
stages cap the slack s(i) itself, where the .m caps a
deviation variable.

Every printed plan is checked by certificate, not by
vertex equality: the printed x must be feasible (hard
resources, contracted units, x >= 0), its printed goal
values must equal G x, its printed percent deviations
must follow from those goals, and its achievement
(sum of weight x percent deviation) must equal the
independent LP optimum -- so an alternate optimum
cannot pass unnoticed and a suboptimal plan cannot
pass at all.  Individual optima are checked the same
way against direct single-objective LPs.  Lexicographic
final plans must attain every stage optimum of their
order.  Structural claims are also checked: no
individual optimum meets all four targets, the base
weighted plan meets exactly three, green- and
quality-heavy weights leave the base plan's achievement
structure unchanged in goal values, and the
profit-weight sweep flips plan between weight 10 and 11.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "goalprog.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

A = np.array([[2, 3, 4, 1], [4, 2, 1, 3],
              [3, 2, 3, 2]], float)
B = np.array([240, 230, 210], float)
G = np.array([[30, 24, 18, 11], [9, 5, 2, 1],
              [2, 5, 9, 7], [1, 1, 1, 1]], float)
TARGETS = np.array([2200, 380, 520, 88], float)
WEIGHTS = np.array([5, 3, 2, 1], float)
DEMAND = 80.0
SENSE = [1, -1, 1, 1]          # +1 at-least, -1 at-most
W_SCEN = [[1, 1, 1, 1], [20, 3, 2, 1],
          [5, 15, 2, 1], [5, 3, 15, 1]]
LEX_ORDERS = [[1, 2, 3, 4], [2, 3, 1, 4], [3, 1, 2, 4]]
EMIS_TARGETS = [260, 300, 340, 380, 400, 420, 460]
PROFIT_WEIGHTS = [1, 3, 5, 8, 10, 11, 14, 20]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
def parse_matrix(name):
    body = re.search(rf"^{name} = \[([0-9. ;]+)\];", SRC,
                     re.M).group(1)
    return [[float(v) for v in row.split()]
            for row in body.split(";")]


def parse_array(name):
    return parse_matrix(name)[0]


check(parse_matrix("A") == A.tolist(), "A in .m disagrees")
check(parse_matrix("G") == G.tolist(), "G in .m disagrees")
check(parse_array("targets") == TARGETS.tolist(),
      "targets in .m disagrees")
check(parse_array("weights") == WEIGHTS.tolist(),
      "weights in .m disagrees")
check(parse_matrix("wScen") ==
      [[float(v) for v in r] for r in W_SCEN],
      "wScen in .m disagrees")
check(parse_matrix("lexOrders") ==
      [[float(v) for v in r] for r in LEX_ORDERS],
      "lexOrders in .m disagrees")
check(parse_array("emisTargets") ==
      [float(v) for v in EMIS_TARGETS],
      "emisTargets in .m disagrees")
check(parse_array("profitWeights") ==
      [float(v) for v in PROFIT_WEIGHTS],
      "profitWeights in .m disagrees")
check(float(re.search(r"^demand = ([0-9.]+);", SRC,
                      re.M).group(1)) == DEMAND,
      "demand in .m disagrees")

# --- independent model: one penalised slack per goal -----
# Variables y = [x(4), s(4)].  Hard: A x <= B,
# -sum(x) <= -DEMAND.  Goal slacks: at-least goals
# -G(i)x - s(i) <= -t(i); at-most G(i)x - s(i) <= t(i).
AHARD = np.vstack([A, -np.ones(4)])
BHARD = np.append(B, -DEMAND)


def gp_lp(weights, targets):
    """Weighted GP optimum achievement, slack form."""
    f = np.zeros(8)
    f[4:] = np.asarray(weights, float) * 100.0 / targets
    rows = [np.hstack([AHARD, np.zeros((4, 4))])]
    rhs = [BHARD]
    grow = np.zeros((4, 8))
    grhs = np.zeros(4)
    for i in range(4):
        if SENSE[i] > 0:
            grow[i, :4] = -G[i]
            grhs[i] = -targets[i]
        else:
            grow[i, :4] = G[i]
            grhs[i] = targets[i]
        grow[i, 4 + i] = -1.0
    rows.append(grow)
    rhs.append(grhs)
    r = linprog(f, A_ub=np.vstack(rows),
                b_ub=np.concatenate(rhs),
                bounds=[(0, None)] * 8, method="highs")
    assert r.status == 0, r.message
    return r


def pct_dev(goals, targets):
    out = []
    for i in range(4):
        if SENSE[i] > 0:
            dev = max(0.0, targets[i] - goals[i])
        else:
            dev = max(0.0, goals[i] - targets[i])
        out.append(100.0 * dev / targets[i])
    return np.array(out)


def check_plan(x, goals_p, label, targets=TARGETS):
    """Feasibility + printed goals == G x.  Returns goals."""
    x = np.asarray(x, float)
    check(np.all(x >= -1e-9), f"{label}: negative x {x}")
    check(np.all(A @ x <= B + 1e-7),
          f"{label}: resource violation {A @ x - B}")
    check(x.sum() >= DEMAND - 1e-7,
          f"{label}: units {x.sum()} below contract")
    goals = G @ x
    for k in range(4):
        check(close(goals_p[k], goals[k]),
              f"{label}: printed goal {k} {goals_p[k]} "
              f"!= {goals[k]}")
    return goals


def check_pct(goals, pct_p, label, targets=TARGETS):
    pct = pct_dev(goals, targets)
    for k in range(4):
        check(close(pct_p[k], pct[k], 1e-6),
              f"{label}: printed pctDev {k} {pct_p[k]} "
              f"!= {pct[k]}")
    return pct


# Individual optima, direct single-objective LPs.
IND = []
for i in range(4):
    c = -G[i] if SENSE[i] > 0 else G[i]
    r = linprog(c, A_ub=AHARD, b_ub=BHARD,
                bounds=[(0, None)] * 4, method="highs")
    assert r.status == 0, r.message
    IND.append(r)
    check(np.any(pct_dev(G @ r.x, TARGETS) > 1e-9),
          f"individual optimum {i} meets all targets, "
          f"targets would not conflict")

BASE = gp_lp(WEIGHTS, TARGETS)
SCEN = [gp_lp(w, TARGETS) for w in W_SCEN]
EMIS_SWEEP = []
for te in EMIS_TARGETS:
    t = TARGETS.copy()
    t[1] = te
    EMIS_SWEEP.append((t, gp_lp(WEIGHTS, t)))
PW_SWEEP = []
for w1 in PROFIT_WEIGHTS:
    w = WEIGHTS.copy()
    w[0] = w1
    PW_SWEEP.append((w, gp_lp(w, TARGETS)))


def lex_stages(order):
    """Stage percent optima, slack-form sequential LP."""
    rows = [np.hstack([AHARD, np.zeros((4, 4))])]
    rhs = [BHARD]
    grow = np.zeros((4, 8))
    grhs = np.zeros(4)
    for i in range(4):
        if SENSE[i] > 0:
            grow[i, :4] = -G[i]
            grhs[i] = -TARGETS[i]
        else:
            grow[i, :4] = G[i]
            grhs[i] = TARGETS[i]
        grow[i, 4 + i] = -1.0
    rows.append(grow)
    rhs.append(grhs)
    stage_pct = []
    for gi in order:
        i = gi - 1
        f = np.zeros(8)
        f[4 + i] = 100.0 / TARGETS[i]
        r = linprog(f, A_ub=np.vstack(rows),
                    b_ub=np.concatenate(rhs),
                    bounds=[(0, None)] * 8, method="highs")
        assert r.status == 0, r.message
        stage_pct.append(float(r.fun))
        cap = np.zeros((1, 8))
        cap[0, 4 + i] = 1.0
        rows.append(cap)
        rhs.append(np.array([r.x[4 + i] + 1e-7]))
    return stage_pct


LEX = [lex_stages(o) for o in LEX_ORDERS]

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (9 + 4 * 13 + 28 + 4 * 17 + 3 * 20
                + 7 * 10 + 8 * 10 + 5)
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")
pos = 0


def take():
    global pos
    val = v[pos]
    pos += 1
    return val


def take_n(n):
    return [take() for _ in range(n)]


check(take() == DEMAND, "printed demand")
check(take_n(4) == TARGETS.tolist(), "printed targets")
check(take_n(4) == WEIGHTS.tolist(), "printed weights")

# (1) Individual optima.
for i in range(4):
    flag = take()
    x = take_n(4)
    goals_p = take_n(4)
    pct_p = take_n(4)
    check(flag == 1, f"individual {i} exitflag {flag}")
    goals = check_plan(x, goals_p, f"individual {i}")
    check_pct(goals, pct_p, f"individual {i}")
    # Certificate: printed goal i attains the LP optimum.
    check(close(goals[i], float(G[i] @ IND[i].x), 1e-6),
          f"individual {i}: goal {goals[i]} != optimum "
          f"{float(G[i] @ IND[i].x)}")

# (2) Weighted base plan.
flag, ach = take(), take()
x = take_n(4)
goals_p = take_n(4)
dminus = take_n(4)
dplus = take_n(4)
pct_p = take_n(4)
use_p = take_n(3)
slack_p = take_n(3)
check(flag == 1, f"base exitflag {flag}")
goals = check_plan(x, goals_p, "base")
pct = check_pct(goals, pct_p, "base")
check(close(ach, float(BASE.fun), 1e-6),
      f"base achievement {ach} != optimum {BASE.fun}")
check(close(ach, float(WEIGHTS @ pct), 1e-6),
      "base achievement != sum w*pctDev of printed plan")
for k in range(4):
    check(close(goals[k] + dminus[k] - dplus[k],
                TARGETS[k], 1e-6),
          f"base goal equation {k} violated")
    check(dminus[k] >= -1e-9 and dplus[k] >= -1e-9,
          f"base deviation {k} negative")
    check(min(dminus[k], dplus[k]) <= 1e-7,
          f"base deviations {k} both positive")
for i in range(3):
    check(close(use_p[i], float(A[i] @ np.array(x))),
          f"base resource use {i}")
    check(close(slack_p[i], B[i] - use_p[i]),
          f"base resource slack {i}")
met_base = int(np.sum(pct < 1e-9))
check(met_base == 3, f"base meets {met_base} goals, want 3")

# (3) Weight scenarios.
scen_goals = []
for s in range(4):
    w_p = take_n(4)
    ach = take()
    x = take_n(4)
    goals_p = take_n(4)
    pct_p = take_n(4)
    check(w_p == [float(u) for u in W_SCEN[s]],
          f"scenario {s} printed weights")
    goals = check_plan(x, goals_p, f"scenario {s}")
    pct = check_pct(goals, pct_p, f"scenario {s}")
    check(close(ach, float(SCEN[s].fun), 1e-6),
          f"scenario {s} achievement {ach} != optimum "
          f"{SCEN[s].fun}")
    check(close(ach, float(np.array(W_SCEN[s]) @ pct),
                1e-6),
          f"scenario {s} achievement != w.pctDev")
    scen_goals.append(goals)
# Green- and quality-heavy weights: same goal values as
# base (only profit short, emissions exactly at target).
for s in (2, 3):
    check(np.allclose(scen_goals[s], goals, atol=1e-6),
          f"scenario {s} goal values moved from base")

# (4) Lexicographic orders.
lex_final_pct = []
for o in range(3):
    stage_p = []
    for stage in range(4):
        gi = take()
        sp = take()
        check(gi == LEX_ORDERS[o][stage],
              f"lex {o} stage {stage} goal {gi}")
        check(close(sp, LEX[o][stage], 1e-6),
              f"lex {o} stage {stage} pct {sp} != "
              f"independent {LEX[o][stage]}")
        stage_p.append(sp)
    x = take_n(4)
    goals_p = take_n(4)
    pct_p = take_n(4)
    goals_l = check_plan(x, goals_p, f"lex {o}")
    pct_l = check_pct(goals_l, pct_p, f"lex {o}")
    for stage in range(4):
        gi = LEX_ORDERS[o][stage] - 1
        check(close(pct_l[gi], LEX[o][stage], 1e-5),
              f"lex {o} final pct goal {gi + 1} "
              f"{pct_l[gi]} != stage optimum "
              f"{LEX[o][stage]}")
    lex_final_pct.append(pct_l)
# Priority order matters: the three final deviation
# vectors are pairwise different.
for o1 in range(3):
    for o2 in range(o1 + 1, 3):
        check(not np.allclose(lex_final_pct[o1],
                              lex_final_pct[o2], atol=1e-6),
              f"lex orders {o1} and {o2} coincide")

# (5a) Emissions-target sweep.
emis_ach = []
for s, te in enumerate(EMIS_TARGETS):
    t_p, ach = take(), take()
    x = take_n(4)
    goals_p = take_n(4)
    check(t_p == te, f"emis sweep {s} printed target")
    t = TARGETS.copy()
    t[1] = te
    goals_s = check_plan(x, goals_p, f"emis sweep {te}",
                         targets=t)
    pct_s = pct_dev(goals_s, t)
    check(close(ach, float(EMIS_SWEEP[s][1].fun), 1e-6),
          f"emis sweep {te} achievement {ach} != optimum "
          f"{EMIS_SWEEP[s][1].fun}")
    check(close(ach, float(WEIGHTS @ pct_s), 1e-6),
          f"emis sweep {te} achievement != w.pctDev")
    emis_ach.append(ach)
check(all(emis_ach[i] >= emis_ach[i + 1] - 1e-9
          for i in range(len(emis_ach) - 1)),
      "loosening emissions target raised achievement")

# (5b) Profit-weight sweep.
pw_goals = []
for s, w1 in enumerate(PROFIT_WEIGHTS):
    w_p, ach = take(), take()
    x = take_n(4)
    goals_p = take_n(4)
    check(w_p == w1, f"profit-weight sweep {s} weight")
    goals_s = check_plan(x, goals_p, f"pw sweep {w1}")
    pct_s = pct_dev(goals_s, TARGETS)
    w = WEIGHTS.copy()
    w[0] = w1
    check(close(ach, float(PW_SWEEP[s][1].fun), 1e-6),
          f"pw sweep {w1} achievement {ach} != optimum "
          f"{PW_SWEEP[s][1].fun}")
    check(close(ach, float(w @ pct_s), 1e-6),
          f"pw sweep {w1} achievement != w.pctDev")
    pw_goals.append(goals_s)
# Plan is constant up to weight 10 and flips at 11.
for s in range(5):
    check(np.allclose(pw_goals[s], pw_goals[0], atol=1e-6),
          f"pw sweep plan moved at weight "
          f"{PROFIT_WEIGHTS[s]}")
check(not np.allclose(pw_goals[5], pw_goals[0], atol=1e-6),
      "pw sweep plan did not flip at weight 11")
check(pw_goals[5][0] > pw_goals[0][0],
      "flipped plan does not earn more profit")

# (6) Certificates.
comp, resid, viol, met, pct_sum = (take(), take(), take(),
                                   take(), take())
check(abs(comp) <= 1e-7, f"complementarity {comp}")
check(abs(resid) <= 1e-7, f"goal-equation residual {resid}")
check(viol <= 1e-7, f"hard violation {viol}")
check(met == met_base, f"printed goals met {met}")
check(close(pct_sum, float(pct.sum()), 1e-6),
      "printed unweighted pct sum")
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from goalprog.m; independent "
      f"scipy HiGHS in one-slack inequality form against "
      f"the .m deviation-pair equality form; every plan "
      f"certified feasible and attaining the independent "
      f"optimum achievement; lexicographic stage optima "
      f"and final plans verified; two mr.run_source runs "
      f"identical).")
print(f"Individual optima goal values: "
      + "; ".join(
          "[" + ", ".join(f"{u:.1f}" for u in G @ IND[i].x)
          + "]" for i in range(4))
      + " (profit, emissions, quality, units).")
print(f"Weighted base w=[5 3 2 1]: achievement "
      f"{float(BASE.fun):.4f}, goals "
      f"[{', '.join(f'{u:.1f}' for u in goals)}] vs targets "
      f"[2200, 380, 520, 88] -- only profit short, by "
      f"{pct[0]:.2f}%.")
for o in range(3):
    print(f"Lexicographic order {LEX_ORDERS[o]}: stage pct "
          f"[{', '.join(f'{u:.2f}' for u in LEX[o])}], final "
          f"pctDev [{', '.join(f'{u:.2f}' for u in lex_final_pct[o])}].")
print(f"Emissions-target sweep achievement: "
      + ", ".join(f"{te}:{a:.2f}" for te, a
                  in zip(EMIS_TARGETS, emis_ach))
      + ". Profit-weight sweep: plan constant to w1=10, "
      f"flips at 11 (profit {pw_goals[0][0]:.1f} -> "
      f"{pw_goals[5][0]:.1f}, emissions "
      f"{pw_goals[0][1]:.1f} -> {pw_goals[5][1]:.1f}).")
