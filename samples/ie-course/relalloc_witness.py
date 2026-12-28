#!/usr/bin/env python3
"""Independent witness for relalloc.m (reliability
redundancy allocation with component choice: five
series subsystems, three component types and 1..3
parallel units per subsystem, budget and weight limits).

The instance (r, c, w, B, W) is parsed out of relalloc.m
and cross-checked against the constants below. Everything
else is recomputed independently from the specification
in the .m header:

  * exact optimum by full itertools enumeration of all
    9^5 = 59049 designs, with NO partial-sum pruning --
    the .m prunes, so agreement also certifies the
    pruning; feasible count, uniqueness of the optimum
    and the second-best feasible reliability come from
    the same pass;
  * a second, structurally different exact method: dynamic
    programming over (cost, weight) states maximising
    log-reliability stage by stage, which must land on
    the same optimal reliability;
  * subsystem reliability at the optimum by the binomial
    closed form sum_{j>=1} C(k,j) r^j (1-r)^(k-j),
    checked against 1 - (1-r)^k;
  * uniform, both greedies (marginal log-gain per unit
    cost / per normalised resource use, add scanned
    before upgrade) and best-improvement local search
    from each, reimplemented from the stated rules;
    certificates that each local-search endpoint admits
    no improving single-subsystem re-choice and each
    greedy endpoint admits no feasible greedy move;
  * bottleneck add-one / drop-one marginal readings;
  * budget and weight frontiers and the three price
    shocks, each re-solved by full enumeration;
    monotonicity of both frontiers, the flat weight
    segment W = 52..57, and that every shock changes
    the optimal design and lowers its reliability.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g). Each comparison and each certificate counts as
one check. Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "relalloc.m"), encoding="utf-8").read()

# Expected instance, cross-checked against relalloc.m.
R_EXP = [[0.74, 0.85, 0.92], [0.77, 0.84, 0.97],
         [0.66, 0.79, 0.88], [0.69, 0.78, 0.83],
         [0.81, 0.93, 0.97]]
C_EXP = [[4, 6, 14], [3, 9, 14], [3, 8, 15],
         [5, 9, 14], [3, 9, 11]]
W_EXP = [[5, 3, 4], [4, 6, 3], [5, 6, 2],
         [7, 6, 3], [6, 4, 5]]
B_EXP, W_EXP_LIM = 87, 52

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
    body = m.group(1).replace("...", " ")
    return [[float(x) for x in row.split()]
            for row in body.split(";")]


def parse_scalar(name):
    return float(re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
                 .group(1))


r = parse_matrix("r")
c = [[int(x) for x in row] for row in parse_matrix("c")]
w = [[int(x) for x in row] for row in parse_matrix("w")]
B = int(parse_scalar("B"))
W = int(parse_scalar("W"))
check(r == R_EXP, "r in .m disagrees")
check(c == C_EXP, "c in .m disagrees")
check(w == W_EXP, "w in .m disagrees")
check(B == B_EXP and W == W_EXP_LIM, "B/W in .m disagree")

# Instance sanity certificates.
for i in range(5):
    check(all(0 < r[i][t] < 1 for t in range(3)),
          f"subsystem {i + 1}: r outside (0,1)")
    check(r[i][0] < r[i][1] < r[i][2],
          f"subsystem {i + 1}: r not increasing in type")
    check(c[i][0] < c[i][1] < c[i][2],
          f"subsystem {i + 1}: c not increasing in type")
    check(all(w[i][t] > 0 for t in range(3)),
          f"subsystem {i + 1}: nonpositive weight")

OPTS = [(t, k) for t in range(3) for k in range(1, 4)]


def ev(combo, cc=c):
    """(system reliability, cost, weight) of a design,
    combo = list of (type, count) 0-based types."""
    R = 1.0
    cost = 0
    wt = 0
    for i, (t, k) in enumerate(combo):
        R *= 1 - (1 - r[i][t]) ** k
        cost += cc[i][t] * k
        wt += w[i][t] * k
    return R, cost, wt


def solve(Bb, Ww, cc=c):
    """Full enumeration, no pruning. Returns (best_R,
    best_combo, feasible, second_R, opt_count)."""
    best_R, best, feas, second, count = 0.0, None, 0, 0.0, 0
    for combo in itertools.product(OPTS, repeat=5):
        R, cost, wt = ev(combo, cc)
        if cost <= Bb and wt <= Ww:
            feas += 1
            if R > best_R + 1e-15:
                second = max(second, best_R)
                best_R, best, count = R, combo, 1
            elif R > best_R - 1e-15:
                count += 1
            elif R > second:
                second = R
    return best_R, list(best), feas, second, count


def solve_dp(Bb, Ww):
    """Independent exact method: DP over (cost, weight)
    maximising log-reliability, one subsystem per stage."""
    neg = -1e18
    dp = [[neg] * (Ww + 1) for _ in range(Bb + 1)]
    dp[0][0] = 0.0
    for i in range(5):
        ndp = [[neg] * (Ww + 1) for _ in range(Bb + 1)]
        for cost in range(Bb + 1):
            for wt in range(Ww + 1):
                if dp[cost][wt] == neg:
                    continue
                for t, k in OPTS:
                    c2 = cost + c[i][t] * k
                    w2 = wt + w[i][t] * k
                    if c2 <= Bb and w2 <= Ww:
                        val = dp[cost][wt] + math.log(
                            1 - (1 - r[i][t]) ** k)
                        if val > ndp[c2][w2]:
                            ndp[c2][w2] = val
        dp = ndp
    return math.exp(max(max(row) for row in dp))


opt_R, opt, feas, second_R, opt_count = solve(B, W)
_, opt_cost, opt_wt = ev(opt)
check(close(opt_R, 0.9188254510, 1e-9), f"opt R {opt_R}")
check(opt == [(1, 2), (0, 3), (2, 2), (0, 3), (1, 2)],
      f"opt design {opt}")
check(feas == 25964, f"feasible {feas} != 25964")
check(opt_count == 1, "optimum not unique")
check(close(second_R, 0.9176439443, 1e-9),
      f"second best {second_R}")
check({t for t, k in opt} == {0, 1, 2},
      "optimum does not use all three types")
check(opt_cost == 84 and opt_wt == 51, "opt cost/weight")
check(B - opt_cost == 3 and W - opt_wt == 1,
      "optimum slacks not 3 and 1")
check(close(solve_dp(B, W), opt_R, 1e-12),
      "DP optimum disagrees with enumeration")

# Binomial closed form for subsystem reliabilities.
sub_R = []
for i, (t, k) in enumerate(opt):
    binom = sum(math.comb(k, j) * r[i][t] ** j
                * (1 - r[i][t]) ** (k - j)
                for j in range(1, k + 1))
    closed = 1 - (1 - r[i][t]) ** k
    check(close(binom, closed, 1e-12),
          f"subsystem {i + 1}: binomial != closed form")
    sub_R.append(closed)
check(close(math.prod(sub_R), opt_R, 1e-12),
      "product of subsystem R != system R")
weak_id = int(min(range(5), key=lambda i: sub_R[i])) + 1
check(weak_id == 4 and close(sub_R[3], 0.970209, 1e-9),
      "weakest subsystem is not 4 at 0.970209")

# --- methods ------------------------------------------------
def greedy(mode):
    combo = [(0, 1)] * 5
    steps = 0
    while True:
        cur_R, cur_c, cur_w = ev(combo)
        best = None
        for i in range(5):
            t, k = combo[i]
            cands = []
            if k < 3:
                cands.append((t, k + 1))
            if t < 2:
                cands.append((t + 1, k))
            for cand in cands:
                nc = list(combo)
                nc[i] = cand
                R2, c2, w2 = ev(nc)
                if c2 <= B and w2 <= W and R2 > cur_R:
                    gain = math.log(R2) - math.log(cur_R)
                    if mode == 1:
                        score = gain / (c2 - cur_c)
                    else:
                        score = gain / ((c2 - cur_c) / B
                                        + (w2 - cur_w) / W)
                    if best is None or score > best[0]:
                        best = (score, nc)
        if best is None:
            return combo, steps
        combo = best[1]
        steps += 1


def local(start):
    combo = list(start)
    moves = 0
    while True:
        cur_R, _, _ = ev(combo)
        best_R, best = cur_R, combo
        for i in range(5):
            for cand in OPTS:
                nc = list(combo)
                nc[i] = cand
                R2, c2, w2 = ev(nc)
                if c2 <= B and w2 <= W and R2 > best_R + 1e-15:
                    best_R, best = R2, nc
        if best == combo:
            return combo, moves
        combo = best
        moves += 1


methods = []
uni = [(1, 2)] * 5
methods.append((uni, 0))
g1, s1 = greedy(1)
g2, s2 = greedy(2)
methods.append((g1, s1))
methods.append((g2, s2))
for start in (uni, g1, g2):
    methods.append(local(start))

m_R = [ev(combo)[0] for combo, _ in methods]
check(close(m_R[0], 0.8621595885, 1e-9), "uniform R")
check(close(m_R[1], 0.8470913621, 1e-9), "greedy-cost R")
check(close(m_R[2], 0.8956579185, 1e-9), "greedy-norm R")
check(m_R[1] < m_R[0] < m_R[2] < opt_R,
      "method ordering greedy-cost < uniform < greedy-norm"
      " < optimum broken")
check(methods[3][0] == opt and methods[3][1] == 3,
      "local from uniform does not reach optimum in 3")
check(close(m_R[4], second_R, 1e-12),
      "local from greedy-cost not at second-best design")
check(close(m_R[5], 0.9131729440, 1e-9),
      "local from greedy-norm R")
check(all(ev(combo)[1] <= B and ev(combo)[2] <= W
          for combo, _ in methods),
      "a method design is infeasible")

# Endpoint certificates.
for idx in (3, 4, 5):
    combo = methods[idx][0]
    cur_R, _, _ = ev(combo)
    improving = 0
    for i in range(5):
        for cand in OPTS:
            nc = list(combo)
            nc[i] = cand
            R2, c2, w2 = ev(nc)
            if c2 <= B and w2 <= W and R2 > cur_R + 1e-15:
                improving += 1
    check(improving == 0,
          f"method {idx + 1} endpoint has improving move")
for idx in (1, 2):
    combo = methods[idx][0]
    cur_R, _, _ = ev(combo)
    feasible_moves = 0
    for i in range(5):
        t, k = combo[i]
        cands = ([(t, k + 1)] if k < 3 else []) + \
                ([(t + 1, k)] if t < 2 else [])
        for cand in cands:
            nc = list(combo)
            nc[i] = cand
            R2, c2, w2 = ev(nc)
            if c2 <= B and w2 <= W and R2 > cur_R:
                feasible_moves += 1
    check(feasible_moves == 0,
          f"greedy method {idx + 1} stopped early")

# --- bottleneck ---------------------------------------------
bottle = []
for i, (t, k) in enumerate(opt):
    add = list(opt)
    add[i] = (t, k + 1)
    add_R, add_c, add_w = ev(add)
    drop = list(opt)
    drop[i] = (t, k - 1)
    drop_R = ev(drop)[0] if k > 1 else 0.0
    bottle.append((add_R, add_c - opt_cost,
                   add_w - opt_wt, drop_R))
best_gain_id = int(max(range(5),
                       key=lambda i: bottle[i][0])) + 1
check(best_gain_id == 4, "largest add-one gain not at 4")
check(bottle[3][2] > W - opt_wt,
      "add-one at subsystem 4 fits the weight limit")
check(opt[3][1] == 3, "subsystem 4 not at count cap")
check(all(bottle[i][3] < opt_R < bottle[i][0]
          for i in range(5)),
      "drop/add readings do not straddle the optimum")

# --- sensitivity --------------------------------------------
b_rows = []
for Bb in (67, 77, 87, 97, 107):
    sR, scombo, sfeas, _, _ = solve(Bb, W)
    b_rows.append((Bb, sR, scombo, sfeas))
check(all(b_rows[i][1] < b_rows[i + 1][1] for i in range(4)),
      "budget frontier not strictly increasing")
check(close(b_rows[4][1], 0.9552863331, 1e-9),
      "B=107 optimum R")
w_rows = []
for Ww in (42, 47, 52, 57, 62):
    sR, scombo, sfeas, _, _ = solve(B, Ww)
    w_rows.append((Ww, sR, scombo, sfeas))
check(all(w_rows[i][1] <= w_rows[i + 1][1] + 1e-15
          for i in range(4)),
      "weight frontier decreasing")
check(close(w_rows[2][1], w_rows[3][1], 1e-15)
      and w_rows[2][2] == w_rows[3][2],
      "weight frontier not flat over W = 52..57")
check(close(w_rows[4][1], 0.9351100801, 1e-9),
      "W=62 optimum R")

shocks = []
shock_cc = [
    [[c[i][0], c[i][1], math.ceil(c[i][2] * 1.5)]
     for i in range(5)],
    [[c[i][0], c[i][1] + 3, c[i][2]] for i in range(5)],
    [[c[i][0] * 2, c[i][1], c[i][2]] for i in range(5)],
]
for sid, cc in enumerate(shock_cc, start=1):
    sR, scombo, sfeas, _, _ = solve(B, W, cc)
    shocks.append((sid, sR, scombo, sfeas, cc))
    check(scombo != opt, f"shock {sid} keeps optimal design")
    check(sR < opt_R, f"shock {sid} does not lower R")
check(close(shocks[0][1], 0.8967926601, 1e-9),
      "premium-shock optimum R")
check(close(shocks[1][1], 0.9004620319, 1e-9),
      "mid-shock optimum R")
check(close(shocks[2][1], 0.8923156793, 1e-9),
      "cheap-shock optimum R")

# --- expected printed stream, rebuilt from the rules -------
def types_counts(combo):
    return [t + 1 for t, k in combo], [k for t, k in combo]


base_R, base_c, base_w = ev([(0, 1)] * 5)
expected = [5, 3, 3, B, W]
for mat in (r, c, w):
    for row in mat:
        expected += list(row)
expected += [base_R, base_c, base_w, 9 ** 5, feas, opt_R]
ot, ok = types_counts(opt)
expected += ot + ok
expected += [opt_cost, opt_wt, B - opt_cost, W - opt_wt,
             1 - opt_R]
expected += sub_R
expected += [weak_id, sub_R[weak_id - 1], second_R,
             100 * ((1 - second_R) / (1 - opt_R) - 1),
             opt_count]
for mid, (combo, steps) in enumerate(methods, start=1):
    R2, c2, w2 = ev(combo)
    mt, mk = types_counts(combo)
    expected += [mid] + mt + mk + \
        [R2, c2, w2, 100 * ((1 - R2) / (1 - opt_R) - 1),
         steps]
for row in bottle:
    expected += list(row)
expected += [best_gain_id]
for Bb, sR, scombo, sfeas in b_rows:
    _, c2, w2 = ev(scombo)
    st, sk = types_counts(scombo)
    expected += [Bb, sR] + st + sk + [c2, w2, sfeas]
for Ww, sR, scombo, sfeas in w_rows:
    _, c2, w2 = ev(scombo)
    st, sk = types_counts(scombo)
    expected += [Ww, sR] + st + sk + [c2, w2, sfeas]
for sid, sR, scombo, sfeas, cc in shocks:
    _, c2, w2 = ev(scombo, cc)
    st, sk = types_counts(scombo)
    expected += [sid, sR] + st + sk + [c2, w2, sfeas]

out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "relalloc.m")],
    capture_output=True, text=True, timeout=600)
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
      f"the independent recomputation (instance parsed from "
      f"relalloc.m and cross-checked; exact optimum by full "
      f"itertools enumeration of all 59049 designs without "
      f"the .m pruning, plus a (cost, weight) DP over "
      f"log-reliability landing on the same optimum; "
      f"binomial closed form for subsystem reliabilities; "
      f"uniform, two greedies and three local searches "
      f"reimplemented from the stated rules with endpoint "
      f"certificates; bottleneck marginals; budget/weight "
      f"frontiers and three price shocks each re-solved by "
      f"full enumeration; integers exact, other values "
      f"rel. tol. 1e-6).")
print(f"Optimum types {[t + 1 for t, k in opt]} counts "
      f"{[k for t, k in opt]} (all three types used), "
      f"R = {opt_R:.10f}, cost {opt_cost}/{B}, weight "
      f"{opt_wt}/{W}, unique among {feas} feasible of "
      f"59049; second best {second_R:.10f} "
      f"(unreliability +{100 * ((1 - second_R) / (1 - opt_R) - 1):.2f}%).")
print(f"Methods R: uniform {m_R[0]:.6f}, greedy-cost "
      f"{m_R[1]:.6f} ({s1} steps, below uniform), "
      f"greedy-normalised {m_R[2]:.6f} ({s2} steps); "
      f"local from uniform reaches the optimum in "
      f"{methods[3][1]} moves, from greedy-cost stops at "
      f"the second-best design {m_R[4]:.6f}, from "
      f"greedy-normalised at {m_R[5]:.6f}.")
print(f"Bottleneck: subsystem 4 (cheap x3) weakest at "
      f"{sub_R[3]:.6f} and largest add-one gain "
      f"({bottle[3][0]:.6f}), but at the count cap and "
      f"its next unit (+{bottle[3][1]} cost, "
      f"+{bottle[3][2]} weight) breaks the weight limit. "
      f"Budget frontier R "
      f"{[round(row[1], 6) for row in b_rows]} for "
      f"B = 67..107; weight frontier "
      f"{[round(row[1], 6) for row in w_rows]} for "
      f"W = 42..62 (flat 52..57); price shocks R "
      f"{[round(s[1], 6) for s in shocks]}, each with a "
      f"different optimal design.")
