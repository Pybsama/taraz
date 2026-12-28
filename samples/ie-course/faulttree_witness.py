#!/usr/bin/env python3
"""Independent witness for faulttree.m (fault-tree analysis
of a redundant cooling system: minimal cut sets, exact
top-event probability, rare-event / Bonferroni bounds,
Birnbaum / criticality / Fussell-Vesely / RAW / RRW
importance, exact upgrade-budget decision vs ratio-greedy,
mission reliability, MTTF, median and B10 life).

Why not reliability.m: that sample allocates parallel
units over series subsystems. Here basic events are shared
(common power, controller, heat exchanger), the tree does
not reduce block by block, and the questions are cut sets,
importance measures and where an upgrade budget buys the
largest exact reduction.

Independent routes, deliberately different from the .m
(which enumerates all 256 basic-event states):
(1) Minimal cut sets DERIVED by boolean minimisation:
    every subset of basic events is tested against the
    structure function and kept iff it fails the system
    and no proper subset does. The derived set must equal
    the nine cut sets hardcoded in the .m.
(2) Exact P(T) by inclusion-exclusion over the derived
    cut sets (2^9 terms), not by state enumeration; the
    rare-event sum S1 and Bonferroni S1 - S2 must bracket
    it.
(3) Monte Carlo: 4,000,000 seeded numpy trials of the
    eight basic events; the top-event frequency must sit
    within five standard errors of the exact value.
(4) Birnbaum importance as the symbolic partial derivative
    (sympy) of the closed-form multilinear polynomial
    P(T)(q); criticality from it; RAW / RRW from the
    closed form at q(i) = 1 and q(i) = 0; Fussell-Vesely
    by inclusion-exclusion over the cut sets containing i.
(5) Upgrade decision replayed with the closed form:
    all 256 subsets, exact optimum vs ratio-greedy, and
    the multilinearity identity gain(i) = B(i) q(i) / 2
    checked against closed-form halving.
(6) Time domain by scipy: MTTF by quad integration of
    R(t) built from cut-set inclusion-exclusion at
    q(i,t) = 1 - exp(-lambda(i) t) (not the .m's Simpson
    rule on the closed form); median and B10 life by
    brentq on the same R(t).

The .m is run twice through mr.run_source; the two printed
streams must be identical and every printed number checked.
Prints PASS n/n.
"""
import itertools
import math
import os
import sys

import numpy as np
import sympy as sp
from scipy.integrate import quad
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "faulttree.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


N = 8
MISSION = 1000.0
BUDGET = 100.0
Q = [0.02, 0.03, 0.005, 0.01, 0.015, 0.008, 0.012, 0.04]
COST = [30, 25, 90, 20, 18, 60, 70, 12]


def top(x):
    """Structure function, x[i] = 1 if basic event i failed
    (0-based: trains (0,3) and (1,4,7), common 2,5,6)."""
    return bool(x[2] or x[5] or x[6]
                or ((x[0] or x[3]) and (x[1] or x[4] or x[7])))


# (1) Derive minimal cut sets by boolean minimisation.
failing = []
for r in range(N + 1):
    for subset in itertools.combinations(range(N), r):
        x = [1 if i in subset else 0 for i in range(N)]
        if top(x):
            failing.append(set(subset))
derived_mcs = [s for s in failing
               if not any(other < s for other in failing)]
# Order as printed by the .m (1-based in the script).
mcs_order = [(3,), (6,), (7,), (1, 2), (1, 5), (1, 8),
             (4, 2), (4, 5), (4, 8)]
check({frozenset(i - 1 for i in c) for c in mcs_order}
      == {frozenset(s) for s in derived_mcs},
      f"derived MCS {derived_mcs} != script MCS")
check(len(derived_mcs) == 9, "MCS count != 9")
check(sum(1 for s in derived_mcs if len(s) == 1) == 3,
      "singleton MCS count != 3")


def p_incl_excl(q, cut_sets):
    """P(union of cut-set events) by inclusion-exclusion."""
    total = 0.0
    for r in range(1, len(cut_sets) + 1):
        for combo in itertools.combinations(cut_sets, r):
            union = set().union(*combo)
            term = math.prod(q[i] for i in union)
            total += term if r % 2 == 1 else -term
    return total


mcs0 = [tuple(i - 1 for i in c) for c in mcs_order]
# (2) Exact P(T), rare-event and Bonferroni bounds.
P = p_incl_excl(Q, mcs0)
mcs_prob = [math.prod(Q[i] for i in c) for c in mcs0]
S1 = sum(mcs_prob)
S2 = sum(math.prod(Q[i] for i in set(a) | set(b))
         for a, b in itertools.combinations(mcs0, 2))
check(S1 >= P >= S1 - S2, "Bonferroni bracket fails")

# Closed form as a sympy polynomial for derivatives.
qs = sp.symbols("q0:8")
train1 = 1 - (1 - qs[0]) * (1 - qs[3])
train2 = 1 - (1 - qs[1]) * (1 - qs[4]) * (1 - qs[7])
p_sym = 1 - (1 - qs[2]) * (1 - qs[5]) * (1 - qs[6]) \
    * (1 - train1 * train2)
p_fun = sp.lambdify(qs, p_sym, "math")
check(close(p_fun(*Q), P, 1e-12), "closed form != incl-excl")

# (3) Monte Carlo.
rng = np.random.default_rng(20261225)
trials = 4_000_000
draws = rng.random((trials, N)) < np.array(Q)
hits = (draws[:, 2] | draws[:, 5] | draws[:, 6]
        | ((draws[:, 0] | draws[:, 3])
           & (draws[:, 1] | draws[:, 4] | draws[:, 7])))
p_mc = float(hits.mean())
se = math.sqrt(P * (1 - P) / trials)
check(abs(p_mc - P) <= 5 * se,
      f"Monte Carlo {p_mc} vs exact {P} (5se={5 * se})")

# (4) Importance measures.
birn, crit, fv, p_fail, p_work = [], [], [], [], []
for i in range(N):
    deriv = sp.diff(p_sym, qs[i])
    b = float(deriv.subs(dict(zip(qs, Q))))
    birn.append(b)
    crit.append(b * Q[i] / P)
    q1 = Q.copy()
    q1[i] = 1.0
    q0 = Q.copy()
    q0[i] = 0.0
    p_fail.append(p_fun(*q1))
    p_work.append(p_fun(*q0))
    containing = [c for c in mcs0 if i in c]
    fv.append(p_incl_excl(Q, containing) / P)
    check(close(b, p_fail[i] - p_work[i], 1e-12),
          f"Birnbaum derivative != conditioned diff, i={i}")


def rank_row(v):
    return [1 + sum(1 for u in v if u > x) for x in v]


# (5) Upgrade decision on the closed form.
gain = []
for i in range(N):
    qq = Q.copy()
    qq[i] = Q[i] / 2
    gain.append(P - p_fun(*qq))
    check(close(gain[i], birn[i] * Q[i] / 2, 1e-12),
          f"multilinear gain identity fails, i={i}")
best_single = max(range(N), key=lambda i: gain[i])
best = None
feasible = 0
for mask in range(256):
    sel = [i for i in range(N) if mask >> i & 1]
    c = sum(COST[i] for i in sel)
    if c <= BUDGET:
        feasible += 1
        qq = [Q[i] / 2 if i in sel else Q[i] for i in range(N)]
        p = p_fun(*qq)
        if best is None or p < best[0]:
            best = (p, sel, c)
p_opt, sel_opt, cost_opt = best
greedy_sel, greedy_cost = [], 0
for i in sorted(range(N), key=lambda i: -gain[i] / COST[i]):
    if greedy_cost + COST[i] <= BUDGET:
        greedy_sel.append(i)
        greedy_cost += COST[i]
qq = [Q[i] / 2 if i in greedy_sel else Q[i] for i in range(N)]
p_greedy = p_fun(*qq)
check(p_greedy > p_opt, "greedy unexpectedly optimal")
check(sel_opt == [0, 6], f"optimum selection {sel_opt}")
check(greedy_sel == [6, 7, 4], f"greedy selection {greedy_sel}")

# (6) Time domain via inclusion-exclusion R(t) + scipy.
lam = [-math.log(1 - q) / MISSION for q in Q]


def r_of_t(t):
    qt = [1 - math.exp(-l * t) for l in lam]
    return 1 - p_incl_excl(qt, mcs0)


times = [250, 500, 1000, 2000, 5000]
r_at = [r_of_t(t) for t in times]
check(close(r_at[2], 1 - P, 1e-12), "R(1000) != 1 - P(T)")
mttf = quad(r_of_t, 0, math.inf, epsabs=1e-9)[0]
median = brentq(lambda t: r_of_t(t) - 0.5, 1, 1e6)
b10 = brentq(lambda t: r_of_t(t) - 0.9, 1, 1e6)

p_half = p_fun(*[q / 2 for q in Q])
p_double = p_fun(*[min(2 * q, 1.0) for q in Q])
q_nc = Q.copy()
for i in (2, 5, 6):
    q_nc[i] = 0.0
p_no_common = p_fun(*q_nc)

# Assemble the expected printed stream, in .m order.
expected = [N, MISSION, BUDGET] + Q + COST
expected += [P, 1 - P, S1, S2, S1 - S2,
             100 * (S1 - P) / P]
expected += [len(mcs_order)]
for c, pr in zip(mcs_order, mcs_prob):
    expected += [c[0], c[1] if len(c) > 1 else 0, len(c), pr,
                 100 * pr / S1]
for i in range(N):
    expected += [p_fail[i], p_work[i], birn[i], crit[i], fv[i],
                 p_fail[i] / P, P / p_work[i]]
expected += rank_row(birn) + rank_row(crit)
expected += gain + [gain[i] / COST[i] for i in range(N)]
q_bs = Q.copy()
q_bs[best_single] /= 2
expected += [best_single + 1, p_fun(*q_bs)]
expected += [1 if i in sel_opt else 0 for i in range(N)]
expected += [cost_opt, p_opt, 1 - p_opt,
             100 * (P - p_opt) / P, feasible]
expected += [1 if i in greedy_sel else 0 for i in range(N)]
expected += [greedy_cost, p_greedy,
             100 * (p_greedy - p_opt) / p_opt]
expected += [l * 1e6 for l in lam]
expected += r_at
expected += [mttf, median, b10]
expected += [p_half, p_double, p_no_common, p_no_common / P]
IDENT_IDX = len(expected)
expected += [0.0] * 5

# Structural checks on the derived answers.
check(rank_row(birn) == [4, 7, 3, 5, 8, 2, 1, 6],
      f"Birnbaum ranks {rank_row(birn)}")
check(rank_row(crit) == [4, 6, 3, 7, 8, 2, 1, 5],
      f"criticality ranks {rank_row(crit)}")
check(birn[6] > birn[5] > birn[2] > birn[0],
      "singleton Birnbaum order")
check(crit[7] > crit[3], "operator climbs under criticality")
check(p_no_common / P < 0.10,
      "common causes own >90% of P(T) when removed")
check(median < mttf, "median >= MTTF")
check(feasible == 49, f"feasible subsets {feasible}")

# Run the .m twice through Taraz and check every number.
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
mttf_idx = IDENT_IDX - 7  # MTTF position in the stream
for idx, (got, want) in enumerate(zip(v, expected)):
    if idx >= IDENT_IDX:
        check(abs(got) < 1e-12, f"identity[{idx}] {got} not ~0")
    elif idx == mttf_idx:
        # Simpson on [0, 250000] h in the .m vs quad to inf.
        check(close(got, want, 2e-6),
              f"MTTF printed {got} != quad {want}")
    else:
        check(close(got, want),
              f"printed[{idx}] {got} != {want}")

print(f"FAULTTREE: P(T)={P:.10f} R={1 - P:.10f}; "
      f"S1={S1:.6f} (+{100 * (S1 - P) / P:.3f}%), "
      f"S1-S2={S1 - S2:.8f}; MC {p_mc:.6f} (se {se:.2e}); "
      f"9 MCS (3 singletons); Birnbaum top HX {birn[6]:.4f}, "
      f"crit HX {crit[6]:.4f} ctrl {crit[5]:.4f} "
      f"power {crit[2]:.4f}; FV HX {fv[6]:.4f}; "
      f"upgrade opt {sorted(i + 1 for i in sel_opt)} "
      f"cost {cost_opt} P {p_opt:.8f} "
      f"(-{100 * (P - p_opt) / P:.2f}%), greedy "
      f"{sorted(i + 1 for i in greedy_sel)} P {p_greedy:.8f}; "
      f"R(5000)={r_at[4]:.6f} MTTF {mttf:.1f}h "
      f"median {median:.1f}h B10 {b10:.1f}h; "
      f"no-common P {p_no_common:.8f} "
      f"({100 * p_no_common / P:.2f}% of P(T))")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
