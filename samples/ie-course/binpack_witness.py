#!/usr/bin/env python3
"""Independent witness for binpack.m (one-dimensional bin
packing: first fit, first fit decreasing, best fit
decreasing, volume bound L1, Martello-Toth bound L2).

The instance (sizes, capacity) is parsed out of binpack.m
and cross-checked against the constants below, so script
and witness cannot silently disagree about the data.
Everything else is recomputed independently from the
specification in the .m header:

  * the decreasing order, the three heuristic packings
    bin by bin, waste and fill, and the feasibility
    summaries are rebuilt here from their rules;
  * L1, the counting bound and L2(alpha) for every alpha
    are recomputed from their formulas, and the argument
    behind L2 is checked item by item for the attaining
    alpha: no N1 or N2 item shares a bin with another
    N1/N2 item or (for N1) with an N3 item;
  * the full 28-item instance is solved to proven
    optimality twice, by unrelated methods: exhaustive
    branch and bound on the decision problem (items in
    decreasing order, bins distinguished only by load --
    a 15-bin packing is exhibited and the 14-bin search
    tree is exhausted), and an assignment ILP solved by
    scipy's milp (HiGHS).  Both must agree, so the
    heuristic gaps against the optimum are exact;
  * feasibility from scratch: each printed packing
    partitions the items exactly once and respects
    capacity.

The .m script is run through the Taraz CLI (mr.py); every
printed number is compared (integers exactly, percents to
1e-6 relative, the script prints %.10g).  Each comparison
and each certificate counts as one check.  Prints
PASS n/n.
"""
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "binpack.m"), encoding="utf-8").read()

# Expected raw data, cross-checked against binpack.m.
SIZES = [35, 63, 49, 74, 29, 78, 82, 42, 85, 30, 63, 72,
         19, 45, 42, 45, 37, 68, 29, 33, 39, 50, 75, 58,
         31, 26, 35, 50]
CAP = 100
N = len(SIZES)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked -----------
m = re.search(r"^s = \[(.*?)\];", SRC, re.M | re.S)
parsed = [int(x) for x in m.group(1).replace("...", " ").split()]
check(parsed == SIZES, f"sizes in .m {parsed} != witness {SIZES}")
m = re.search(r"^cap = (\d+);", SRC, re.M)
check(int(m.group(1)) == CAP, "capacity in .m disagrees")

s = SIZES
total = sum(s)
big = sum(1 for x in s if x > CAP / 2)
desc_order = sorted(range(N), key=lambda i: (-s[i], i))


def pack(order, mode):
    """mode 'ff': earliest bin with room; 'bf': smallest
    leftover after placement, ties by earliest bin."""
    bins, loads = [], []
    for i in order:
        choice = -1
        if mode == "ff":
            for b in range(len(bins)):
                if loads[b] + s[i] <= CAP:
                    choice = b
                    break
        else:
            best_left = None
            for b in range(len(bins)):
                left = CAP - loads[b] - s[i]
                if left >= 0 and (best_left is None
                                  or left < best_left):
                    best_left, choice = left, b
        if choice < 0:
            bins.append([i])
            loads.append(s[i])
        else:
            bins[choice].append(i)
            loads[choice] += s[i]
    return bins, loads


ff_bins, ff_loads = pack(list(range(N)), "ff")
ffd_bins, ffd_loads = pack(desc_order, "ff")
bfd_bins, bfd_loads = pack(desc_order, "bf")
heuristics = [("FF", ff_bins, ff_loads),
              ("FFD", ffd_bins, ffd_loads),
              ("BFD", bfd_bins, bfd_loads)]

# Certificates: each packing is a genuine partition.
for name, bins, loads in heuristics:
    flat = [i for b in bins for i in b]
    check(sorted(flat) == list(range(N)),
          f"{name} packing is not a partition of the items")
    check(all(load <= CAP for load in loads),
          f"{name} packing exceeds capacity")
    check(loads == [sum(s[i] for i in b) for b in bins],
          f"{name} loads do not match bin contents")
# On this instance the two decreasing rules coincide bin
# for bin; recorded as a finding, checked, not assumed.
check(ffd_bins == bfd_bins,
      "FFD and BFD packings differ on this instance")

# --- bounds ------------------------------------------------
l1 = math.ceil(total / CAP)
alphas = sorted({x for x in s if x <= CAP / 2})
l2_rows = []
for alpha in alphas:
    n1 = [x for x in s if x > CAP - alpha]
    n2 = [x for x in s if CAP - alpha >= x > CAP / 2]
    n3 = [x for x in s if CAP / 2 >= x >= alpha]
    residual = len(n2) * CAP - sum(n2)
    extra = max(0, math.ceil((sum(n3) - residual) / CAP))
    l2_rows.append((alpha, len(n1), len(n2), len(n3),
                    sum(n3), residual, extra,
                    len(n1) + len(n2) + extra))
l2 = max(row[7] for row in l2_rows)
l2_alpha = next(row[0] for row in l2_rows if row[7] == l2)
best_bound = max(l1, big, l2)

# The L2 argument, verified item by item at the attaining
# alpha: N1/N2 items pairwise exclude each other, and no
# N3 item fits beside an N1 item.
alpha = l2_alpha
n1 = [x for x in s if x > CAP - alpha]
n2 = [x for x in s if CAP - alpha >= x > CAP / 2]
n3 = [x for x in s if CAP / 2 >= x >= alpha]
big_items = n1 + n2
for x in range(len(big_items)):
    for y in range(len(big_items)):
        if x != y:
            check(big_items[x] + big_items[y] > CAP,
                  f"L2: {big_items[x]} and {big_items[y]} "
                  f"could share a bin")
for a in n1:
    for b in n3:
        check(a + b > CAP,
              f"L2: N1 item {a} could take N3 item {b}")
check(len(n1) + len(n2) + len(n3) <= N,
      "L2 classes overlap or exceed the item set")

# --- exact optimum, method 1: branch and bound ------------
def solve_decision(k):
    """Exhaustive DFS: can the items pack into k bins?
    Items in decreasing order; at each step bins with
    equal load are tried once (symmetry), and an empty
    bin is tried at most once.  Returns (feasible, bins,
    nodes visited)."""
    bins = [[] for _ in range(k)]
    loads = [0] * k
    nodes = [0]

    def dfs(t):
        nodes[0] += 1
        if t == N:
            return True
        i = desc_order[t]
        seen_loads = set()
        for b in range(k):
            if loads[b] + s[i] <= CAP and loads[b] not in seen_loads:
                seen_loads.add(loads[b])
                bins[b].append(i)
                loads[b] += s[i]
                if dfs(t + 1):
                    return True
                bins[b].pop()
                loads[b] -= s[i]
                if loads[b] == 0:
                    break
        return False

    return dfs(0), bins, nodes[0]


optimum = best_bound
while True:
    feasible, opt_bins, opt_nodes = solve_decision(optimum)
    if feasible:
        break
    optimum += 1
check(sorted(i for b in opt_bins for i in b) == list(range(N)),
      "exhibited optimal packing is not a partition")
check(all(sum(s[i] for i in b) <= CAP for b in opt_bins),
      "exhibited optimal packing exceeds capacity")
# One bin fewer is impossible: the whole search tree is
# exhausted (this is the optimality proof, with the node
# count reported below).
below_feasible, _, below_nodes = solve_decision(optimum - 1)
check(not below_feasible,
      f"{optimum - 1} bins unexpectedly feasible")
check(optimum == l2, "optimum does not meet the L2 bound")

# --- exact optimum, method 2: assignment ILP --------------
B = len(ffd_bins)          # 16 candidate bins suffice
nvar = N * B + B
cost = np.zeros(nvar)
cost[N * B:] = 1.0         # minimise bins opened
rows, lo, hi = [], [], []
for i in range(N):         # each item in exactly one bin
    r = np.zeros(nvar)
    r[i * B:(i + 1) * B] = 1.0
    rows.append(r)
    lo.append(1.0)
    hi.append(1.0)
for b in range(B):         # load only in an opened bin
    r = np.zeros(nvar)
    for i in range(N):
        r[i * B + b] = s[i]
    r[N * B + b] = -CAP
    rows.append(r)
    lo.append(-np.inf)
    hi.append(0.0)
res = milp(cost, integrality=np.ones(nvar),
           bounds=Bounds(0, 1),
           constraints=LinearConstraint(
               sparse.csr_array(np.array(rows)), lo, hi))
check(res.success, f"ILP failed: {res.message}")
check(round(res.fun) == optimum,
      f"ILP optimum {res.fun} != branch-and-bound {optimum}")

# --- expected printed stream, rebuilt from the rules ------
expected = [N, CAP] + s + [total, min(s), max(s), big]
expected += [i + 1 for i in desc_order]
expected += [s[i] for i in desc_order]
for name, bins, loads in heuristics:
    nb = len(bins)
    expected += [nb, nb * CAP - total, 100 * total / (nb * CAP)]
    for b, load in zip(bins, loads):
        expected += [len(b)] + [i + 1 for i in b] + [load,
                                                     CAP - load]
    expected += [N, N, 0]  # served, distinct, cap violations
expected += [l1, big, len(alphas)]
for row in l2_rows:
    expected += list(row)
expected += [l2, l2_alpha, best_bound]
for name, bins, loads in heuristics:
    expected += [len(bins) - best_bound,
                 100 * (len(bins) / best_bound - 1)]

out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "binpack.m")],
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

opt_loads = [sum(s[i] for i in b) for b in opt_bins]
print(f"PASS {checks}/{checks}: every printed value matches "
      f"the independent recomputation (decreasing order, "
      f"FF/FFD/BFD packings rebuilt bin by bin, L1 and "
      f"L2(alpha) for all {len(alphas)} alphas; integers "
      f"exact, percents rel. tol. 1e-6), plus certificates: "
      f"each packing partitions the {N} items within "
      f"capacity; the L2 exclusion argument verified item "
      f"by item at alpha={l2_alpha}; exact optimum "
      f"{optimum} proven two ways (branch and bound: "
      f"{optimum}-bin packing exhibited, {optimum - 1}-bin "
      f"tree exhausted in {below_nodes} nodes; assignment "
      f"ILP via scipy milp agrees).")
print(f"Instance: n={N}, cap={CAP}, total size {total}, "
      f"sizes {min(s)}..{max(s)}, {big} items above cap/2. "
      f"FF {len(ff_bins)} bins (waste {len(ff_bins) * CAP - total}, "
      f"fill {100 * total / (len(ff_bins) * CAP):.4f}%), "
      f"FFD {len(ffd_bins)} bins, BFD {len(bfd_bins)} bins "
      f"(identical packings; waste "
      f"{len(ffd_bins) * CAP - total}, fill "
      f"{100 * total / (len(ffd_bins) * CAP):.4f}%). "
      f"Bounds: L1 {l1}, counting {big}, L2 {l2} "
      f"(first at alpha={l2_alpha}); best bound {best_bound}.")
print(f"Exact optimum {optimum} bins, loads {opt_loads}, "
      f"waste {optimum * CAP - total}, fill "
      f"{100 * total / (optimum * CAP):.4f}%. Exact gaps: "
      f"FF {100 * (len(ff_bins) / optimum - 1):.4f}%, "
      f"FFD/BFD {100 * (len(ffd_bins) / optimum - 1):.4f}% "
      f"(one bin over optimum, and over the L2 bound, so "
      f"the bound gap printed by the script is the exact "
      f"gap).")
