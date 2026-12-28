#!/usr/bin/env python3
"""Independent witness for slotting.m (warehouse
slotting: 12 SKUs to 12 forward pick slots, dedicated
storage, cost K(i,j) = 2*d(j)*(f(i) + wr*T(i)/C(j))
weighted metres/day, fit constraint C(j) >= V(i),
wr = 5).

Different route from the .m throughout.  The .m
solves the assignment exactly with its own Hungarian
(potentials) implementation; here the optimum is
solved three independent ways: scipy
linear_sum_assignment, a HiGHS MILP (scipy.optimize
.milp, binary x_ij, row/column sums = 1), and brute
force over all 8! permutations of the SKUs 5..12 /
slots 5..12 sub-instance (validating the exact-solver
route itself).  Heuristics (popularity, COI, cube,
throughput; swap local search; cheapest-pair greedy;
current layout) and every sensitivity scenario are
re-derived here from the raw data with separate code.

Structural claims checked, not just numbers: COI and
popularity gaps in (8%, 9%); swap search reaches the
optimum from both but stalls >1% above it from cube
and throughput starts; cheapest-pair greedy strands
exactly one SKU (SKU 2, V=1.79, left with slot 11,
C=1.74); COI greedy is infeasible under capacities
x0.9 while an exact optimum exists there; current
layout gap in (39%, 41%); relaxation LB below optimum.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import itertools
import os
import re
import sys

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            linear_sum_assignment, milp)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "slotting.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

N, WR = 12, 5.0
F = [125, 120, 110, 105, 80, 75, 50, 48, 44, 38, 30, 28]
V = [0.57, 1.79, 2.28, 0.97, 2.06, 1.68, 1.61, 0.81,
     2.63, 0.92, 1.10, 1.21]
T = [5.13, 11.23, 11.95, 6.48, 8.53, 11.12, 3.05, 10.90,
     9.21, 10.72, 1.89, 4.17]
D = [5, 7, 9, 20, 23, 28, 32, 35, 42, 45, 55, 62]
C = [2.49, 1.11, 1.31, 2.07, 2.66, 1.55, 3.56, 1.10,
     2.61, 3.40, 1.74, 2.86]
CUR = [6, 1, 12, 11, 9, 7, 4, 8, 5, 3, 2, 10]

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
check("SYNTHETIC DATA" in SRC, "synthetic label missing")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    body = m.group(1).replace("...", " ")
    return [float(x) for x in body.split()]


check(float(re.search(r"^n = ([0-9.]+);", SRC, re.M)
            .group(1)) == N, "n in .m")
check(float(re.search(r"^wr = ([0-9.]+);", SRC, re.M)
            .group(1)) == WR, "wr in .m")
for name, want in [("f", F), ("V", V), ("T", T),
                   ("d", D), ("C", C), ("cur", CUR)]:
    got = parse_vec(name)
    check(got == [float(x) for x in want],
          f"{name} in .m {got} != {want}")
check(sorted(CUR) == list(range(1, 13)), "cur not a perm")
check(all(C[CUR[i] - 1] >= V[i] for i in range(N)),
      "current layout infeasible")

# --- independent machinery --------------------------------
BIG = 1e12


def kmat(f, d, c, wr, use_fit=True):
    K = np.full((N, N), BIG)
    for i in range(N):
        for j in range(N):
            if not use_fit or c[j] >= V[i]:
                K[i, j] = 2 * d[j] * (f[i] + wr * T[i] / c[j])
    return K


def solve(K):
    r, col = linear_sum_assignment(K)
    return [int(x) for x in col], float(K[r, col].sum())


def cost(a, K):
    return float(sum(K[i, a[i]] for i in range(N)))


K = kmat(F, D, C, WR)
opt_a, opt = solve(K)
check(opt < BIG / 2, "base instance infeasible")
check(all(C[opt_a[i]] >= V[i] for i in range(N)),
      "optimum violates fit")
check(sorted(opt_a) == list(range(N)), "opt not a perm")

# Exact route 2: HiGHS MILP.
Aeq = np.zeros((2 * N, N * N))
for i in range(N):
    Aeq[i, i * N:(i + 1) * N] = 1
for j in range(N):
    Aeq[N + j, j::N] = 1
res = milp(K.flatten(), integrality=np.ones(N * N),
           bounds=Bounds(0, 1),
           constraints=LinearConstraint(Aeq, 1, 1))
check(res.success, "MILP failed")
check(close(res.fun, opt, 1e-9),
      f"MILP {res.fun} != LSA {opt}")
milp_a = [int(np.argmax(res.x[i * N:(i + 1) * N]))
          for i in range(N)]
check(close(cost(milp_a, K), opt, 1e-9),
      "MILP assignment cost != optimum")

# Exact route 3: brute force on SKUs 5..12, slots 5..12.
sub = K[4:, 4:]
brute = min(sum(sub[a, p[a]] for a in range(8))
            for p in itertools.permutations(range(8)))
r8, c8 = linear_sum_assignment(sub)
check(brute < BIG / 2, "sub-instance infeasible")
check(close(brute, float(sub[r8, c8].sum()), 1e-12),
      "brute force != LSA on sub-instance")

pick = sum(2 * D[opt_a[i]] * F[i] for i in range(N))
rest = sum(2 * D[opt_a[i]] * WR * T[i] / C[opt_a[i]]
           for i in range(N))
trips = sum(T[i] / C[opt_a[i]] for i in range(N))
wasted = sum(C[opt_a[i]] - V[i] for i in range(N))
check(close(pick + rest, opt, 1e-12), "pick+rest != opt")


def greedy(order, d, c):
    used, a = set(), [None] * N
    for i in order:
        cand = [j for j in range(N)
                if j not in used and c[j] >= V[i]]
        if not cand:
            return None
        j = min(cand, key=lambda j: d[j])
        a[i] = j
        used.add(j)
    return a


def swap_improve(a, Km, c):
    a = a[:]
    nsw = 0
    while True:
        best = (0.0, None)
        for i in range(N):
            for k in range(i + 1, N):
                if c[a[k]] >= V[i] and c[a[i]] >= V[k]:
                    delta = (Km[i, a[k]] + Km[k, a[i]]
                             - Km[i, a[i]] - Km[k, a[k]])
                    if delta < best[0] - 1e-9:
                        best = (delta, (i, k))
        if best[1] is None:
            return a, nsw
        i, k = best[1]
        a[i], a[k] = a[k], a[i]
        nsw += 1


orders = [sorted(range(N), key=lambda i: -F[i]),
          sorted(range(N), key=lambda i: V[i] / F[i]),
          sorted(range(N), key=lambda i: -V[i]),
          sorted(range(N), key=lambda i: -T[i])]
heur = [greedy(o, D, C) for o in orders]
check(all(h is not None for h in heur),
      "a base heuristic is infeasible")
heur_cost = [cost(h, K) for h in heur]
swaps = [swap_improve(h, K, C) for h in heur]
swap_cost = [cost(s[0], K) for s in swaps]

# Structural claims.
gaps = [(hc / opt - 1) * 100 for hc in heur_cost]
check(8 < gaps[0] < 9, f"popularity gap {gaps[0]}")
check(8 < gaps[1] < 9, f"COI gap {gaps[1]}")
check(close(swap_cost[0], opt, 1e-9),
      "swap from popularity != optimum")
check(close(swap_cost[1], opt, 1e-9),
      "swap from COI != optimum")
check((swap_cost[2] / opt - 1) * 100 > 1,
      "swap from cube not stalled >1%")
check((swap_cost[3] / opt - 1) * 100 > 1,
      "swap from throughput not stalled >1%")
# Swap-local optimality of the stalled solutions.
for s in (swaps[2][0], swaps[3][0]):
    improving = any(
        C[s[k]] >= V[i] and C[s[i]] >= V[k]
        and K[i, s[k]] + K[k, s[i]]
        < K[i, s[i]] + K[k, s[k]] - 1e-9
        for i in range(N) for k in range(i + 1, N))
    check(not improving, "stalled swap not local-optimal")

# Cheapest-pair greedy strands SKU 2 with slot 11.
rows, cols, done = set(range(N)), set(range(N)), 0
while rows:
    cand = [(K[i, j], i, j) for i in rows for j in cols
            if C[j] >= V[i]]
    if not cand:
        break
    _, i, j = min(cand)
    rows.remove(i)
    cols.remove(j)
    done += 1
check(done == 11 and rows == {1} and cols == {10},
      f"greedy-pair stuck state done={done} "
      f"rows={rows} cols={cols}")
check(V[1] > C[10], "stranded pair actually fits")

cur_cost = cost([x - 1 for x in CUR], K)
check(39 < (cur_cost / opt - 1) * 100 < 41,
      "current layout gap outside (39,41)%")

lb_a, lb = solve(kmat(F, D, C, WR, use_fit=False))
check(lb < opt, "relaxation LB not below optimum")
check(any(C[lb_a[i]] < V[i] for i in range(N)),
      "LB solution feasible, fit never binds")

# Sensitivity, re-solved exactly here.
wr_rows = []
for wr in (0.0, 2.5, 5.0, 10.0):
    Kw = kmat(F, D, C, wr)
    aw, ow = solve(Kw)
    coi_a = greedy(orders[1], D, C)
    wr_rows.append((wr, ow,
                    sum(1 for i in range(N)
                        if aw[i] != opt_a[i]),
                    (cost(coi_a, Kw) / ow - 1) * 100))

scen_rows = []
for code in range(1, 6):
    f2, d2, c2 = list(F), list(D), list(C)
    if code == 1:
        f2 = [F[i] * 1.5 if i < 4 else F[i]
              for i in range(N)]
    elif code == 2:
        c2 = [x * 1.25 for x in C]
    elif code == 3:
        c2 = [x * 0.9 for x in C]
    elif code == 4:
        d2 = [x * 0.6 + 4 for x in D]
    elif code == 5:
        f2 = [sum(F) / N] * N
    Ks = kmat(f2, d2, c2, WR)
    a_s, o_s = solve(Ks)
    check(o_s < BIG / 2, f"scenario {code} infeasible")
    coi_a = greedy(orders[1], d2, c2)
    gap = -1.0 if coi_a is None else \
        (cost(coi_a, Ks) / o_s - 1) * 100
    scen_rows.append((code, o_s,
                      sum(1 for i in range(N)
                          if a_s[i] != opt_a[i]), gap))
check(scen_rows[2][3] == -1.0,
      "COI feasible under C x0.9, trap claim wrong")

# --- run the .m twice through mr.run_source ---------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 207, f"printed {len(v)}, expected 207")
pos = 0


def take(want, label, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, want, tol),
          f"{label}: printed {got} != witness {want}")


take(N, "n")
take(WR, "wr")
for i in range(N):
    take(F[i], f"f{i}")
    take(V[i], f"V{i}")
    take(T[i], f"T{i}")
    take(V[i] / F[i], f"COI{i}")
for j in range(N):
    take(D[j], f"d{j}")
    take(C[j], f"C{j}")
take(opt, "optimum")
take(pick, "pick part")
take(rest, "restock part")
take(trips, "restock trips")
take(wasted, "wasted cube")
take(sum(V), "sum V")
take(sum(C), "sum C")
for i in range(N):
    take(opt_a[i] + 1, f"opt slot sku{i}")
    take(K[i, opt_a[i]], f"opt cost sku{i}")
for h in range(4):
    take(heur_cost[h], f"heur{h} cost")
    take(gaps[h], f"heur{h} gap")
for h in range(4):
    take(swap_cost[h], f"swap{h} cost")
    take((swap_cost[h] / opt - 1) * 100, f"swap{h} gap")
    take(swaps[h][1], f"swap{h} count")
for i in range(N):
    take(heur[1][i] + 1, f"COI slot sku{i}")
for i in range(N):
    take(swaps[1][0][i] + 1, f"swap-COI slot sku{i}")
take(0, "greedy-pair feasible flag")
take(done, "greedy-pair completed")
take(cur_cost, "current cost")
take((cur_cost / opt - 1) * 100, "current gap")
for i in range(N):
    take(CUR[i], f"current slot sku{i}")
take(lb, "relaxation LB")
take((opt / lb - 1) * 100, "opt gap over LB")
for wr, ow, changed, gap in wr_rows:
    take(wr, "sweep wr")
    take(ow, f"sweep opt wr={wr}")
    take(changed, f"sweep changed wr={wr}")
    take(gap, f"sweep COI gap wr={wr}")
for code, o_s, changed, gap in scen_rows:
    take(code, "scenario code")
    take(o_s, f"scenario {code} opt")
    take(changed, f"scenario {code} changed")
    take(gap, f"scenario {code} COI gap")
take(0.0, "residual pick+rest", tol=1e-6)
take(max(V[i] - C[opt_a[i]] for i in range(N)),
     "max fit violation")
take(sum(x + 1 for x in opt_a), "sum slots")
take(sum((x + 1) ** 2 for x in opt_a), "sum sq slots")
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (slotting: optimum "
      f"{opt:.2f} weighted m/day, slots "
      f"{[x + 1 for x in opt_a]}, pick {pick:.0f} + "
      f"restock {rest:.0f}, popularity gap {gaps[0]:.2f}%, "
      f"COI gap {gaps[1]:.2f}%, swap stalls "
      f"{(swap_cost[2]/opt-1)*100:.2f}%/"
      f"{(swap_cost[3]/opt-1)*100:.2f}% from cube/"
      f"throughput, greedy-pair strands SKU2 at 11/12, "
      f"current layout gap {(cur_cost/opt-1)*100:.2f}%, "
      f"LB {lb:.2f}; LSA + HiGHS MILP + 8! brute force "
      f"vs .m Hungarian, two mr.run_source runs "
      f"identical).")
