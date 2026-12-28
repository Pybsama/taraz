#!/usr/bin/env python3
"""Independent witness for bayesdec.m (Bayesian
decision analysis with sample information: plant size
under demand uncertainty, market-survey signal, EVPI,
EVSI/ENGS, risk profiles, exponential-utility
certainty equivalents, prior and Hurwicz sensitivity).

Independent routes, deliberately different from the .m
(which loops over acts/states/signals and bisects the
certainty-equivalent crossing by hand):
(1) The instance arrays are parsed out of bayesdec.m
    and cross-checked against constants below, and
    against hand values: EMV 153/186/169.5, EPPI
    247.5, EVPI 61.5, EV_sample 209.25, EVSI 23.25.
(2) Every probability-weighted quantity is recomputed
    in exact rational arithmetic (fractions.Fraction)
    and again vectorised with numpy; the two routes
    must agree and every printed number is checked.
(3) Brute force over all 3^3 = 27 signal-to-act
    strategies: the exact expected value of each is
    computed from the joint table; the unique maximum
    must be the survey strategy (large/medium/small)
    at 209.25, and the runner-up gap is recorded. No
    strategy may beat EPPI, and the best constant
    (signal-blind) strategy must equal the prior EMV.
(4) Certainty equivalents by scipy.optimize.brentq on
    the CE difference (the .m bisects), plus the
    limits CE -> mean as R -> infinity and CE strictly
    increasing in R, CE below the mean throughout.
(5) Monte Carlo: 400,000 seeded (state, signal) draws;
    empirical signal frequencies, the empirical
    posterior P(high | favourable), and the survey
    strategy's empirical mean, sd and P(loss) must
    match the printed values within sampling tolerance.
(6) Structural identities: EVPI = min EOL; posterior
    rows sum to 1 and their marginal-weighted average
    returns the prior (law of total probability);
    0 <= EVSI <= EVPI; ENGS = EVSI - cost; the Hurwicz
    switch weights order the criteria acts; the prior
    sensitivity scan switches act exactly once, at the
    grid step containing p_star = 12/37.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import math
import os
import re
import sys
from fractions import Fraction as F

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "bayesdec.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

PRIOR_C = [F(30, 100), F(45, 100), F(25, 100)]
PAY_C = [[120, 160, 180], [40, 220, 300],
         [-80, 180, 450]]
LIK_C = [[F(10, 100), F(30, 100), F(70, 100)],
         [F(30, 100), F(50, 100), F(20, 100)],
         [F(60, 100), F(20, 100), F(10, 100)]]
ALPHA_C, COST_C = F(60, 100), 12

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- instance parsed from the .m -------------------------
def parse_array(name):
    body = re.search(rf"^{name} = \[(.*?)\];", SRC,
                     re.M | re.S).group(1)
    body = body.replace("...", " ")
    return [float(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]


for name, want in [("prior", PRIOR_C),
                   ("payoff",
                    [x for r in PAY_C for x in r]),
                   ("lik",
                    [x for r in LIK_C for x in r])]:
    got = parse_array(name)
    check(len(got) == len(want), f"{name} length in .m")
    for i, (g, w) in enumerate(zip(got, want)):
        check(close(g, float(w), 1e-12),
              f"{name}[{i}] in .m")

# --- exact rational recomputation ------------------------
EMV = [sum(PRIOR_C[s] * PAY_C[a][s] for s in range(3))
       for a in range(3)]
best_act = max(range(3), key=lambda a: EMV[a])
best_state = [max(PAY_C[a][s] for a in range(3))
              for s in range(3)]
EPPI = sum(PRIOR_C[s] * best_state[s] for s in range(3))
EVPI = EPPI - EMV[best_act]
regret = [[best_state[s] - PAY_C[a][s] for s in range(3)]
          for a in range(3)]
EOL = [sum(PRIOR_C[s] * regret[a][s] for s in range(3))
       for a in range(3)]
max_regret = [max(r) for r in regret]
row_min = [min(r) for r in PAY_C]
row_max = [max(r) for r in PAY_C]
laplace = [F(sum(r), 3) for r in PAY_C]
hurwicz = [ALPHA_C * row_max[a]
           + (1 - ALPHA_C) * row_min[a] for a in range(3)]
alpha12 = F(row_min[1] - row_min[0],
            (row_max[0] - row_min[0])
            - (row_max[1] - row_min[1]))
alpha23 = F(row_min[2] - row_min[1],
            (row_max[1] - row_min[1])
            - (row_max[2] - row_min[2]))
joint = [[LIK_C[g][s] * PRIOR_C[s] for s in range(3)]
         for g in range(3)]
marginal = [sum(joint[g]) for g in range(3)]
posterior = [[joint[g][s] / marginal[g]
              for s in range(3)] for g in range(3)]
postEMV = [[sum(posterior[g][s] * PAY_C[a][s]
                for s in range(3)) for a in range(3)]
           for g in range(3)]
best_signal = [max(range(3), key=lambda a: postEMV[g][a])
               for g in range(3)]
EV_sample = sum(marginal[g] * postEMV[g][best_signal[g]]
                for g in range(3))
EVSI = EV_sample - EMV[best_act]
ENGS = EVSI - COST_C
efficiency = 100 * EVSI / EVPI

# hand values
for got, want, lab in [
        (EMV, [F(153), F(186), F(339, 2)], "EMV hand"),
        (EPPI, F(495, 2), "EPPI hand"),
        (EVPI, F(123, 2), "EVPI hand"),
        (EV_sample, F(837, 4), "EV_sample hand"),
        (EVSI, F(93, 4), "EVSI hand"),
        (ENGS, F(45, 4), "ENGS hand"),
        (best_signal, [2, 1, 0], "strategy hand")]:
    check(got == want, lab)

# --- brute force over all 27 strategies ------------------
strat_val = {}
for strat in itertools.product(range(3), repeat=3):
    strat_val[strat] = sum(
        joint[g][s] * PAY_C[strat[g]][s]
        for g in range(3) for s in range(3))
ranked = sorted(strat_val.items(),
                key=lambda kv: kv[1], reverse=True)
check(ranked[0][0] == tuple(best_signal),
      "brute-force argmax is the survey strategy")
check(ranked[0][1] == EV_sample,
      "brute-force max equals EV_sample")
check(ranked[0][1] > ranked[1][1],
      "brute-force maximum is unique")
check(all(v <= EPPI for v in strat_val.values()),
      "no strategy beats EPPI")
const_best = max(strat_val[(a, a, a)] for a in range(3))
check(const_best == EMV[best_act],
      "best signal-blind strategy equals prior EMV")
check(ranked[-1][1] == F(2511, 20),
      "worst strategy value hand check")

# --- risk profiles, exact --------------------------------
def risk(dist):
    mu = sum(p * x for p, x in dist)
    var = sum(p * x * x for p, x in dist) - mu * mu
    pl = sum(p for p, x in dist if x < 0)
    return mu, var, math.sqrt(float(var)), pl


prior_dist = [(PRIOR_C[s], PAY_C[best_act][s])
              for s in range(3)]
survey_dist = [(joint[g][s],
                PAY_C[best_signal[g]][s])
               for g in range(3) for s in range(3)]
risk_p = risk(prior_dist)
risk_s = risk(survey_dist)
check(risk_p[0] == 186 and risk_p[1] == 10164
      and risk_p[3] == 0, "prior risk hand values")
check(risk_s[0] == F(837, 4)
      and risk_s[1] == F(279327, 16)
      and risk_s[3] == F(3, 100),
      "survey risk hand values")

# --- certainty equivalents -------------------------------
def ce(dist, R):
    return -R * math.log(
        sum(float(p) * math.exp(-x / R) for p, x in dist))


R_grid = [100, 200, 400, 1000]
CE_p = [ce(prior_dist, R) for R in R_grid]
CE_s = [ce([(p, x - COST_C) for p, x in survey_dist], R)
        for R in R_grid]
survey_net = [(p, x - COST_C) for p, x in survey_dist]
R_star = brentq(lambda R: ce(survey_net, R)
                - ce(prior_dist, R), 200, 400,
                xtol=1e-12)
check(200 < R_star < 400, "R_star inside bracket")
check(CE_s[0] < CE_p[0] and CE_s[1] < CE_p[1],
      "risk-averse R refuses the survey")
check(CE_s[2] > CE_p[2] and CE_s[3] > CE_p[3],
      "risk-tolerant R accepts the survey")
for i in range(3):
    check(CE_p[i] < CE_p[i + 1], f"CE prior rises {i}")
    check(CE_s[i] < CE_s[i + 1], f"CE survey rises {i}")
check(all(c < 186 for c in CE_p), "CE prior below mean")
check(all(c < float(risk_s[0]) - COST_C for c in CE_s),
      "CE survey below net mean")
check(abs(ce(prior_dist, 10 ** 7) - 186) < 0.01,
      "CE tends to mean as R grows")

# --- sensitivity scan, exact -----------------------------
p_grid = [F(i, 10) for i in range(11)]
scan = [[sum(w * PAY_C[a][s] for s, w in enumerate(
    [F(2, 5) * (1 - p), F(3, 5) * (1 - p), p]))
    for p in p_grid] for a in range(3)]
best_scan = [max(range(3), key=lambda a: scan[a][j]) + 1
             for j in range(11)]
p_star = F(12, 37)
check(best_scan == [2] * 4 + [3] * 7,
      "scan switches act exactly once")
check(p_grid[3] < p_star < p_grid[4],
      "p_star inside the switching grid step")
check(F(25, 100) < p_star,
      "current prior below p_star: medium stands")

# --- numpy vectorised cross-route ------------------------
pay_n = np.array(PAY_C, float)
prior_n = np.array([float(p) for p in PRIOR_C])
lik_n = np.array([[float(x) for x in r] for r in LIK_C])
emv_n = pay_n @ prior_n
joint_n = lik_n * prior_n
post_n = joint_n / joint_n.sum(axis=1, keepdims=True)
postemv_n = post_n @ pay_n.T
for a in range(3):
    check(close(emv_n[a], float(EMV[a]), 1e-12),
          f"numpy EMV[{a}] vs exact")
for g in range(3):
    check(close(joint_n[g].sum(), float(marginal[g]),
                1e-12), f"numpy marginal[{g}] vs exact")
    for s in range(3):
        check(close(post_n[g, s],
                    float(posterior[g][s]), 1e-12),
              f"numpy posterior[{g}][{s}] vs exact")
    for a in range(3):
        check(close(postemv_n[g, a],
                    float(postEMV[g][a]), 1e-12),
              f"numpy postEMV[{g}][{a}] vs exact")

# --- structural identities -------------------------------
check(EVPI == min(EOL), "EVPI equals min EOL")
check(sum(PRIOR_C) == 1 and sum(marginal) == 1,
      "prior and marginal sum to 1")
for g in range(3):
    check(sum(posterior[g]) == 1,
          f"posterior row {g} sums to 1")
for s in range(3):
    check(sum(LIK_C[g][s] for g in range(3)) == 1,
          f"likelihood column {s} sums to 1")
    check(sum(marginal[g] * posterior[g][s]
              for g in range(3)) == PRIOR_C[s],
          f"total probability returns prior[{s}]")
check(0 <= EVSI <= EVPI, "EVSI between 0 and EVPI")
check(ENGS > 0, "ENGS positive: buy under risk neutral")
check(alpha12 == F(2, 5) and alpha23 == F(4, 9),
      "Hurwicz switches hand values")
check(alpha12 < alpha23 < ALPHA_C,
      "alpha past both switches: Hurwicz picks large")
check(row_min.index(max(row_min)) == 0
      and row_max.index(max(row_max)) == 2
      and laplace.index(max(laplace)) == 1
      and hurwicz.index(max(hurwicz)) == 2
      and max_regret.index(min(max_regret)) == 1,
      "criteria acts hand values")
check(risk_s[2] > risk_p[2] and risk_s[3] > risk_p[3],
      "survey raises sd and loss probability")

# --- Monte Carlo -----------------------------------------
rng = np.random.default_rng(388)
N_MC = 400_000
states = rng.choice(3, size=N_MC,
                    p=[float(p) for p in PRIOR_C])
u = rng.random(N_MC)
signals = np.empty(N_MC, dtype=int)
for s in range(3):
    m = states == s
    c1 = float(LIK_C[0][s])
    c2 = c1 + float(LIK_C[1][s])
    signals[m] = np.where(u[m] < c1, 0,
                          np.where(u[m] < c2, 1, 2))
for g in range(3):
    freq = float(np.mean(signals == g))
    se = math.sqrt(float(marginal[g])
                   * (1 - float(marginal[g])) / N_MC)
    check(abs(freq - float(marginal[g])) < 5 * se,
          f"MC signal {g} frequency")
fav = signals == 0
post_emp = float(np.mean(states[fav] == 2))
se = math.sqrt(float(posterior[0][2])
               * (1 - float(posterior[0][2]))
               / int(fav.sum()))
check(abs(post_emp - float(posterior[0][2])) < 5 * se,
      "MC posterior P(high|favourable)")
pay_mc = np.array(
    [PAY_C[best_signal[g]][s]
     for g, s in zip(signals, states)], float)
se_mean = float(risk_s[2]) / math.sqrt(N_MC)
check(abs(pay_mc.mean() - float(risk_s[0])) < 5 * se_mean,
      "MC survey-strategy mean")
check(abs(pay_mc.std() - risk_s[2]) < 0.01 * risk_s[2],
      "MC survey-strategy sd")
pl_emp = float(np.mean(pay_mc < 0))
se_pl = math.sqrt(0.03 * 0.97 / N_MC)
check(abs(pl_emp - 0.03) < 5 * se_pl,
      "MC survey P(loss)")

# --- expected printed stream -----------------------------
def flat(mat):
    return [float(x) for r in mat for x in r]


expected = (
    [3, 3, 3, float(ALPHA_C), COST_C]
    + [float(p) for p in PRIOR_C] + flat(PAY_C)
    + flat(LIK_C)
    + [float(x) for x in EMV]
    + [best_act + 1, float(EMV[best_act]), float(EPPI),
       float(EVPI)]
    + flat(regret) + [float(x) for x in EOL]
    + max_regret + [2]
    + row_min + row_max + [1, 3]
    + [float(x) for x in laplace] + [2]
    + [float(x) for x in hurwicz] + [3]
    + [float(alpha12), float(alpha23)]
    + flat(joint) + [float(x) for x in marginal]
    + flat(posterior) + flat(postEMV)
    + [a + 1 for a in best_signal]
    + [float(postEMV[g][best_signal[g]])
       for g in range(3)]
    + [float(EV_sample), float(EVSI), float(ENGS),
       float(efficiency), float(EVSI), 1]
    + [float(risk_p[0]), float(risk_p[1]), risk_p[2],
       float(risk_p[3])]
    + [float(risk_s[0]), float(risk_s[1]), risk_s[2],
       float(risk_s[3])]
    + [float(risk_s[0]) - COST_C]
    + R_grid + CE_p + CE_s + [R_star]
    + [float(p) for p in p_grid] + flat(scan)
    + best_scan + [float(p_star)]
    + [1, 1, 1, 1, 1, 0])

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

print(f"BAYESDEC: EMV best {float(EMV[best_act]):.2f} "
      f"(medium), EVPI {float(EVPI):.2f}, "
      f"EVSI {float(EVSI):.2f}, ENGS {float(ENGS):.2f}, "
      f"efficiency {float(efficiency):.2f}%, "
      f"strategy L/M/S, R_star {R_star:.2f}, "
      f"p_star {float(p_star):.6f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
