#!/usr/bin/env python3
"""Independent witness for lotstream.m (lot streaming /
transfer batches on a two-machine flow shop: lot
Q = 1200, per-unit times p1 = 2, p2 = 3 min, setups
s1 = 30, s2 = 45, makespan worth c_time = 2/min,
each transfer c_move = 100; no streaming T = 6030,
streaming infimum LB = 3645, cost optimum at
n = 7 sublots, geometric variable sublots with ratio
p2/p1 beating consistent ones, three-machine and
sensitivity blocks).

The course set had kanban/CONWIP caps, drum-buffer-
rope, lot sizing and flow-shop sequencing, but no
lot streaming; this workflow is the absent one.

Parameters are parsed out of lotstream.m and cross-
checked against the constants below.  The recurrence
is the model definition; everything derived from it
is established independently of the script's own
arithmetic:

  * consistent-sublot makespan by the critical-path
    (longest-path) formula over the sublot/machine
    DAG, T = max(sb + pb*Q, max_k sa + pa*k*x +
    pb*(n-k+1)*x), against the script's recurrence
    table and its closed form max(sb, sa+pa*Q/n)+pb*Q;
  * mean flow time by the arithmetic series of
    sublot completions when the bottleneck is
    downstream (machine 2 never idles once started);
  * variable-sublot optimum by SciPy SLSQP on the
    recurrence alone, both bottleneck directions,
    against the script's geometric construction with
    ratio p2/p1 (Trietsch);
  * exact integer-partition dynamic program on a
    scaled lot (Q = 60, n = 3, 4, 5, both directions):
    the integer optimum bounds the fluid geometric
    optimum from above and nearly touches it;
  * three-machine makespans by DAG longest path;
  * cost optima and LB-approach counts by brute scan
    in Python, plus the marginal condition at n_star;
  * 300 seeded random instances: closed form equals
    recurrence, T decreasing and convex in n,
    geometric no worse than consistent, LB a true
    lower bound, SLSQP agrees with geometric on a
    subsample.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (relative tolerance
1e-6, absolute 1e-9 near zero; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import math
import os
import random
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "lotstream.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
PARAMS = {}
for name in ("Q", "p1", "p2", "s1", "s2", "c_time",
             "c_move"):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found in lotstream.m")
    PARAMS[name] = float(m_.group(1))
check(PARAMS == {"Q": 1200.0, "p1": 2.0, "p2": 3.0,
                 "s1": 30.0, "s2": 45.0, "c_time": 2.0,
                 "c_move": 100.0},
      f"parameters in lotstream.m disagree: {PARAMS}")
Q, P1, P2, S1, S2, CT, CM = (PARAMS[k] for k in
                             ("Q", "p1", "p2", "s1", "s2",
                              "c_time", "c_move"))


# --- model definitions, independently coded ---------
def sim(xs, p, s):
    """Flow-shop recurrence, m machines; returns
    (makespan, unit-weighted mean completion)."""
    c = list(s)
    acc = 0.0
    for x in xs:
        prev = 0.0
        for i in range(len(p)):
            c[i] = max(c[i], prev) + p[i] * x
            prev = c[i]
        acc += x * c[-1]
    return c[-1], acc / sum(xs)


def dag_makespan(xs, p, s):
    """Longest path through the (sublot, machine) DAG:
    node (k, i) has weight p[i]*xs[k], entered from
    (k-1, i) and (k, i-1), source offsets s[i]."""
    m, n = len(p), len(xs)
    dist = [[0.0] * m for _ in range(n)]
    for k in range(n):
        for i in range(m):
            start = s[i] if k == 0 else dist[k - 1][i]
            if i > 0:
                start = max(start, dist[k][i - 1])
            dist[k][i] = start + p[i] * xs[k]
    return dist[n - 1][m - 1]


def t_cons_path(Q, pa, pb, sa, sb, n):
    """Consistent makespan by critical path: the
    binding path either waits for machine 2's setup
    or crosses from machine 1 at some sublot k."""
    x = Q / n
    return max([sb + pb * Q] +
               [sa + pa * k * x + pb * (n - k + 1) * x
                for k in range(1, n + 1)])


def t_cons_closed(Q, pa, pb, sa, sb, n):
    return max(sb, sa + pa * Q / n) + pb * Q


def geom_xs(Q, pa, pb, n):
    r = pb / pa
    x1 = Q * (r - 1) / (r ** n - 1)
    return [x1 * r ** k for k in range(n)]


def cost_scan(Q, pa, pb, sa, sb, ct, cm, n_max):
    best = None
    for n in range(1, n_max + 1):
        t = t_cons_path(Q, pa, pb, sa, sb, n) \
            if n <= 60 else t_cons_closed(Q, pa, pb, sa, sb, n)
        c = ct * t + cm * n
        if best is None or c < best[2]:
            best = (n, t, c)
    return best


RHO = P2 / P1
LB = max(S1, S2) + P2 * Q
T1 = t_cons_path(Q, P1, P2, S1, S2, 1)
check(T1 == 6030.0 and LB == 3645.0,
      f"T1 {T1}, LB {LB}")
# closed form == critical path on every table n and
# on the whole scan range
for n in list(range(1, 241)):
    check(abs(t_cons_closed(Q, P1, P2, S1, S2, n)
              - t_cons_path(Q, P1, P2, S1, S2, n)) < 1e-9,
          f"closed form != critical path at n={n}")

N_STAR, T_STAR, COST_STAR = cost_scan(Q, P1, P2, S1, S2,
                                      CT, CM, 240)
# marginal condition: one more sublot saves less than
# a transfer costs, one fewer saves more
save_next = T_STAR - t_cons_closed(Q, P1, P2, S1, S2,
                                   N_STAR + 1)
save_prev = t_cons_closed(Q, P1, P2, S1, S2, N_STAR - 1) \
    - T_STAR
check(CT * save_next < CM < CT * save_prev,
      f"marginal condition fails at n_star={N_STAR}: "
      f"{CT * save_next}, {CM}, {CT * save_prev}")

expected = [Q, P1, P2, S1, S2, CT, CM, RHO, P1 * Q,
            P2 * Q, LB, T1, T1 / LB]

# --- consistent table: critical path + series ------
cons_rows = []
for n in (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 24, 30,
          40, 60, 120):
    x = Q / n
    T = t_cons_path(Q, P1, P2, S1, S2, n)
    # machine 2 continuous after start: completions
    # form an arithmetic series
    start2 = max(S2, S1 + P1 * x)
    c2 = [start2 + P2 * x * k for k in range(1, n + 1)]
    mf = sum(c2) / n
    t_rec, mf_rec = sim([x] * n, [P1, P2], [S1, S2])
    check(abs(T - t_rec) < 1e-9 and abs(mf - mf_rec) < 1e-9,
          f"n={n}: path/series ({T}, {mf}) != recurrence "
          f"({t_rec}, {mf_rec})")
    check(T > LB, f"n={n}: T at or below the infimum")
    cost = CT * T + CM * n
    cons_rows.append((n, x, T, mf, cost))
    expected += [n, x, T, 100 * (1 - T / T1),
                 T - S2 - P2 * Q, mf, Q * mf / T,
                 P2 * Q / T, cost,
                 100 * (cost / COST_STAR - 1)]
check(all(cons_rows[i][2] > cons_rows[i + 1][2]
          for i in range(len(cons_rows) - 1)),
      "consistent makespan should fall as n grows")
check(cons_rows[0][3] == T1,
      "mean flow at n=1 should equal the makespan")

# --- cost-optimum certificate -----------------------
n_5 = next(n for n in range(1, 1201)
           if t_cons_closed(Q, P1, P2, S1, S2, n) <= 1.05 * LB)
n_1 = next(n for n in range(1, 1201)
           if t_cons_closed(Q, P1, P2, S1, S2, n) <= 1.01 * LB)
expected += [N_STAR, Q / N_STAR, T_STAR, COST_STAR,
             save_next, CT * save_next, n_5, n_1]

# --- variable sublots: SLSQP against geometric ------
var_rows = {}
for pa, pb, sa, sb, tag in ((P1, P2, S1, S2, "down"),
                            (P2, P1, S1, S2, "up")):
    r = pb / pa
    for n in (2, 3, 4, 5, 6, 8, 10):
        xs = geom_xs(Q, pa, pb, n)
        check(abs(sum(xs) - Q) < 1e-9,
              f"{tag} n={n}: geometric sizes do not sum to Q")
        T, mf = sim(xs, [pa, pb], [sa, sb])
        check(abs(T - dag_makespan(xs, [pa, pb], [sa, sb]))
              < 1e-9, f"{tag} n={n}: DAG != recurrence")
        tc = t_cons_path(Q, pa, pb, sa, sb, n)
        cons = {"type": "eq", "fun": lambda v: v.sum() - Q}
        res = minimize(
            lambda v: sim(list(v), [pa, pb], [sa, sb])[0],
            np.array(xs), method="SLSQP",
            bounds=[(1e-6, None)] * n, constraints=cons,
            options={"ftol": 1e-12, "maxiter": 1000})
        check(res.success, f"{tag} n={n}: SLSQP failed")
        check(abs(res.fun - T) < 1e-6 * T,
              f"{tag} n={n}: SLSQP optimum {res.fun} != "
              f"geometric {T}")
        check(T < tc, f"{tag} n={n}: variable not better "
                      "than consistent")
        var_rows[(tag, n)] = (xs, T, tc, mf)
        expected += [n, r, xs[0], xs[-1], T, tc,
                     100 * (1 - T / tc), mf]
# symmetry: swapping the machines mirrors the optimum
for n in (2, 3, 4, 5, 6, 8, 10):
    check(abs(var_rows[("down", n)][1]
              - var_rows[("up", n)][1]) < 1e-9,
          f"n={n}: downstream/upstream optima differ")

# --- exact integer-partition DP, scaled lot ---------
def integer_optimum(Qi, pa, pb, sa, sb, n):
    """Min makespan over integer sublot sizes summing
    to Qi in exactly n positive parts.  DP state
    (sublots used, units allocated) -> min C2; C1 is
    determined by units allocated."""
    INF = float("inf")
    dp = {0: sb}
    for k in range(n):
        ndp = {}
        for u, c2 in dp.items():
            for x in range(1, Qi - u - (n - k - 1) + 1):
                c1 = sa + pa * (u + x)
                nc2 = max(c2, c1) + pb * x
                if nc2 < ndp.get(u + x, INF):
                    ndp[u + x] = nc2
        dp = ndp
    return dp[Qi]


for pa, pb, sa, sb, tag in ((P1, P2, S1, S2, "down"),
                            (P2, P1, S1, S2, "up")):
    for n in (3, 4, 5):
        t_int = integer_optimum(60, pa, pb, sa, sb, n)
        xs = geom_xs(60, pa, pb, n)
        t_fluid, _ = sim(xs, [pa, pb], [sa, sb])
        check(t_int >= t_fluid - 1e-9,
              f"{tag} n={n}: integer optimum {t_int} beats "
              f"fluid bound {t_fluid}")
        check(t_int - t_fluid < max(pa, pb),
              f"{tag} n={n}: integer/fluid gap "
              f"{t_int - t_fluid} too large")
        t_cons_int = sim([60 / n] * n, [pa, pb], [sa, sb])[0]
        check(t_int <= t_cons_int + 1e-9,
              f"{tag} n={n}: integer variable worse than "
              "consistent")

# --- three machines: DAG longest path ---------------
p3, s3 = [2.0, 3.0, 2.5], [30.0, 45.0, 20.0]
t3_rows = []
for n in (1, 2, 4, 6, 10, 20, 60):
    x = Q / n
    T = dag_makespan([x] * n, p3, s3)
    t_rec, mf = sim([x] * n, p3, s3)
    check(abs(T - t_rec) < 1e-9,
          f"3-machine n={n}: DAG {T} != recurrence {t_rec}")
    lb3 = max(s3[i] + p3[i] * Q for i in range(3))
    check(T > lb3, f"3-machine n={n}: T below work bound")
    t3_rows.append((n, x, T, mf))
t3_1 = t3_rows[0][2]
for n, x, T, mf in t3_rows:
    expected += [n, x, T, 100 * (1 - T / t3_1), mf,
                 Q * mf / T]
check(all(t3_rows[i][2] > t3_rows[i + 1][2]
          for i in range(len(t3_rows) - 1)),
      "3-machine makespan should fall as n grows")

# --- transfer-cost sensitivity ----------------------
cm_rows = []
for cm in (10, 25, 50, 100, 200, 400, 800):
    nn, tt, cc = cost_scan(Q, P1, P2, S1, S2, CT, cm, 1200)
    cm_rows.append((cm, nn, tt, cc))
    expected += [cm, nn, Q / nn, tt, cc]
check(all(cm_rows[i][1] >= cm_rows[i + 1][1]
          for i in range(len(cm_rows) - 1)),
      "n_star should not rise as transfers get dearer")
check(cm_rows[3][1] == N_STAR,
      "c_move=100 row should reproduce the base optimum")

# --- bottleneck-ratio sensitivity at n = 6 -----------
ratio_rows = []
for pb in (2.2, 2.5, 3.0, 3.5, 4.0):
    r = pb / P1
    xs = geom_xs(Q, P1, pb, 6)
    tv, _ = sim(xs, [P1, pb], [S1, S2])
    tc = t_cons_path(Q, P1, pb, S1, S2, 6)
    t1b = t_cons_path(Q, P1, pb, S1, S2, 1)
    res = minimize(
        lambda v: sim(list(v), [P1, pb], [S1, S2])[0],
        np.array(xs), method="SLSQP",
        bounds=[(1e-6, None)] * 6,
        constraints={"type": "eq",
                     "fun": lambda v: v.sum() - Q},
        options={"ftol": 1e-12, "maxiter": 1000})
    check(abs(res.fun - tv) < 1e-6 * tv,
          f"p2={pb}: SLSQP {res.fun} != geometric {tv}")
    ratio_rows.append((pb, r, t1b, tc, tv))
    expected += [pb, r, t1b, tc, tv, 100 * (1 - tv / tc),
                 max(S1, S2) + pb * Q]

# --- seeded random instances -------------------------
rng = random.Random(20261226)
for t in range(300):
    Qt = rng.uniform(100, 5000)
    pa = rng.uniform(0.5, 5)
    pb = pa * rng.uniform(1.05, 2.5)   # downstream bottle.
    sa = rng.uniform(0, 120)
    sb = rng.uniform(0, 120)
    n = rng.randint(1, 40)
    x = Qt / n
    t_path = t_cons_path(Qt, pa, pb, sa, sb, n)
    t_rec, mf = sim([x] * n, [pa, pb], [sa, sb])
    check(abs(t_path - t_rec) < 1e-7 * t_rec,
          f"random {t}: critical path != recurrence")
    check(abs(t_cons_closed(Qt, pa, pb, sa, sb, n)
              - t_rec) < 1e-7 * t_rec,
          f"random {t}: closed form != recurrence")
    lb_t = max(sa, sb) + pb * Qt
    check(t_rec >= lb_t - 1e-9,
          f"random {t}: T below infimum")
    t_next = t_cons_closed(Qt, pa, pb, sa, sb, n + 1)
    check(t_next <= t_rec + 1e-9,
          f"random {t}: T increasing in n")
    if sa + pa * Qt / n > sb:
        check(t_next < t_rec and t_rec > lb_t,
              f"random {t}: T should strictly fall "
              "before the setup floor binds")
    if n >= 2:
        t_prev = t_cons_closed(Qt, pa, pb, sa, sb, n - 1)
        check(t_prev - t_rec >= t_rec - t_next - 1e-9,
              f"random {t}: T not convex in n")
    xs = geom_xs(Qt, pa, pb, max(n, 2))
    t_var, _ = sim(xs, [pa, pb], [sa, sb])
    t_con = t_cons_path(Qt, pa, pb, sa, sb, max(n, 2))
    check(t_var <= t_con + 1e-9,
          f"random {t}: geometric worse than consistent")
    check(mf <= t_rec + 1e-9,
          f"random {t}: mean flow above makespan")
    if t % 30 == 0:
        nn = max(n, 2)
        res = minimize(
            lambda v: sim(list(v), [pa, pb], [sa, sb])[0],
            np.array(xs), method="SLSQP",
            bounds=[(1e-6, None)] * nn,
            constraints={"type": "eq",
                         "fun": lambda v: v.sum() - Qt},
            options={"ftol": 1e-12, "maxiter": 1000})
        check(res.fun >= t_var - 1e-6 * t_var,
              f"random {t}: SLSQP beat geometric "
              f"({res.fun} < {t_var})")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "lotstream.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    if abs(want) < 1e-6:
        check(abs(got - want) <= 1e-9,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (critical-"
      "path consistent makespans, arithmetic-series "
      "mean flow, SciPy SLSQP variable-sublot optima "
      "against the geometric ratio-p2/p1 construction "
      "in both bottleneck directions, exact integer-"
      "partition DP on a scaled lot, DAG longest path "
      "for three machines, brute cost scans with the "
      "marginal condition, 300 seeded random instances; "
      "rel. tol. 1e-6).")

print(f"base: T(1) {T1:.6f}, LB {LB:.6f}, T(1)/LB "
      f"{T1 / LB:.6f}, n_star {N_STAR}, T_star "
      f"{T_STAR:.6f}, cost_star {COST_STAR:.6f}, "
      f"n within 5% of LB {n_5}, within 1% {n_1}.")
for n, x, T, mf, cost in cons_rows:
    print(f"cons n {n}: x {x:.6f} T {T:.6f} saving "
          f"{100 * (1 - T / T1):.6f}% idle2 "
          f"{T - S2 - P2 * Q:.6f} flow {mf:.6f} WIP "
          f"{Q * mf / T:.6f} util2 {P2 * Q / T:.6f} "
          f"cost {cost:.6f}.")
for tag in ("down", "up"):
    for n in (2, 3, 4, 5, 6, 8, 10):
        xs, T, tc, mf = var_rows[(tag, n)]
        print(f"var {tag} n {n}: x1 {xs[0]:.6f} xn "
              f"{xs[-1]:.6f} T {T:.6f} cons {tc:.6f} "
              f"improve {100 * (1 - T / tc):.6f}% flow "
              f"{mf:.6f}.")
for n, x, T, mf in t3_rows:
    print(f"3mach n {n}: x {x:.6f} T {T:.6f} saving "
          f"{100 * (1 - T / t3_1):.6f}% flow {mf:.6f} "
          f"WIP {Q * mf / T:.6f}.")
for cm, nn, tt, cc in cm_rows:
    print(f"c_move {cm}: n_star {nn} x {Q / nn:.6f} "
          f"T {tt:.6f} cost {cc:.6f}.")
for pb, r, t1b, tc, tv in ratio_rows:
    print(f"p2 {pb}: rho {r:.6f} T(1) {t1b:.6f} cons6 "
          f"{tc:.6f} var6 {tv:.6f} improve "
          f"{100 * (1 - tv / tc):.6f}%.")
