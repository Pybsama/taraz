#!/usr/bin/env python3
"""Independent witness for hungarian.m (assignment
problem, Hungarian / Kuhn-Munkres potentials form:
8x8 synthetic instance, optimum 66, against edge
greedy and row greedy, row/column-minimum lower
bounds, the dual-potential optimality certificate,
two rectangular blocks, leading-submatrix sizes
k = 3..8, a C(1,1) theta sweep and a forbidden
matched-pair sweep).

assign.m solves a 4x4 assignment as an LP only;
no other sample runs the Hungarian algorithm, its
dual potentials, or the rectangular case.

The matrix is parsed out of hungarian.m and
cross-checked against the constant below, so script
and witness cannot silently disagree about the data.
Everything else is recomputed independently:

  * every optimum (main, both rectangular blocks,
    every submatrix size, every theta, every
    forbidden pair) by brute force over all
    injective assignments, with the count of optimal
    assignments; the main optimum is unique and the
    cheapest forbidden-pair re-solve is the
    second-best assignment cost;
  * the same optima cross-checked against SciPy's
    linear_sum_assignment, an independent published
    implementation;
  * the printed dual potentials verified as a
    certificate from first principles, not by
    trusting the algorithm: u(i) + v(j) <= C(i, j)
    on all 64 cells, equality on the 8 matched
    pairs, sum(u) + sum(v) = 66 = brute-force OPT;
  * greedy totals rebuilt by sorting the edge list
    (edge greedy) and by per-row argmin (row greedy);
  * 400 seeded random instances (n = 2..8,
    m = n..n+3, costs 1..50): brute force, SciPy and
    a Python replica of the potentials algorithm
    agree on the optimum, the replica's potentials
    pass the same certificate check (dual feasible,
    tight on matched pairs, sum = OPT), both greedy
    totals are >= OPT and the row-minimum bound
    never exceeds OPT.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate
counts as one check.  Prints PASS n/n.
"""
import itertools
import os
import random
import re
import subprocess
import sys
from fractions import Fraction as Fr

from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "hungarian.m"),
           encoding="utf-8").read()

C = [[11, 23, 5, 39, 22, 22, 20, 5],
     [8, 38, 38, 5, 24, 21, 16, 21],
     [12, 35, 5, 31, 11, 3, 25, 33],
     [23, 19, 27, 15, 21, 34, 18, 17],
     [20, 19, 33, 32, 33, 39, 8, 10],
     [14, 7, 19, 34, 28, 40, 40, 15],
     [40, 7, 6, 17, 31, 8, 3, 4],
     [34, 28, 24, 12, 40, 15, 3, 11]]
THETAS = [1, 5, 11, 12, 13, 20, 40]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
m_ = re.search(r"^C = \[(.*?)\];", SRC, re.M | re.S)
parsed = [[int(x) for x in row.split()]
          for row in m_.group(1).split(";")]
check(parsed == C, "C in .m disagrees")
check(re.search(r"^n = 8;", SRC, re.M) is not None,
      "n in .m disagrees")


# --- independent building blocks --------------------
def brute(Cm):
    """(OPT, one optimal assignment 1-based, count of
    optimal assignments) over all injective maps."""
    n, m = len(Cm), len(Cm[0])
    best, ba, cnt = None, None, 0
    for perm in itertools.permutations(range(m), n):
        val = sum(Cm[i][perm[i]] for i in range(n))
        if best is None or val < best:
            best, ba, cnt = val, perm, 1
        elif val == best:
            cnt += 1
    return best, [j + 1 for j in ba], cnt


def scipy_opt(Cm):
    rows, cols = linear_sum_assignment(Cm)
    return int(sum(Cm[i][j] for i, j in zip(rows, cols)))


def hungarian_replica(Cm):
    """The script's potentials algorithm, replicated
    to predict assignment, potentials and rounds;
    its output is then certified independently."""
    n, m = len(Cm), len(Cm[0])
    u = [0] * (n + 1)
    v = [0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)
    rounds = 0
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (m + 1)
        used = [False] * (m + 1)
        while True:
            rounds += 1
            used[j0] = True
            i0 = p[j0]
            delta, j1 = float("inf"), 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = Cm[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    A = [0] * n
    for j in range(1, m + 1):
        if p[j]:
            A[p[j] - 1] = j
    return A, -v[0], u[1:], v[1:], rounds


def certificate(Cm, A, u, v, opt, label):
    """Dual certificate from first principles."""
    n, m = len(Cm), len(Cm[0])
    check(sorted(A) == sorted(set(A)) and len(A) == n
          and all(1 <= a <= m for a in A),
          f"{label}: assignment not injective")
    check(sum(Cm[i][A[i] - 1] for i in range(n)) == opt,
          f"{label}: assignment cost != OPT")
    check(all(u[i] + v[j] <= Cm[i][j]
              for i in range(n) for j in range(m)),
          f"{label}: dual infeasible cell")
    check(all(u[i] + v[A[i] - 1] == Cm[i][A[i] - 1]
              for i in range(n)),
          f"{label}: matched pair not tight")
    check(sum(u) + sum(v) == opt,
          f"{label}: dual sum != OPT")


def edge_greedy(Cm):
    n, m = len(Cm), len(Cm[0])
    edges = sorted((Cm[i][j], i, j)
                   for i in range(n) for j in range(m))
    A, usedW, usedT, total = [0] * n, set(), set(), 0
    for val, i, j in edges:
        if i not in usedW and j not in usedT:
            usedW.add(i)
            usedT.add(j)
            A[i] = j + 1
            total += val
    return A, total


def row_greedy(Cm):
    n, m = len(Cm), len(Cm[0])
    A, usedT, total = [0] * n, set(), 0
    for i in range(n):
        j = min((j for j in range(m) if j not in usedT),
                key=lambda j: (Cm[i][j], j))
        usedT.add(j)
        A[i] = j + 1
        total += Cm[i][j]
    return A, total


def bounds(Cm):
    n, m = len(Cm), len(Cm[0])
    rsum = sum(min(row) for row in Cm)
    csum = sum(min(Cm[i][j] for i in range(n))
               for j in range(m))
    return rsum, csum, max(rsum, csum)


# --- main instance ----------------------------------
rowMinSum, colMinSum, lb = bounds(C)
edgeA, edgeTotal = edge_greedy(C)
rowA, rowTotal = row_greedy(C)
optA, opt, u, v, rounds = hungarian_replica(C)
bopt, boptA, bcnt = brute(C)
check(bopt == opt, f"brute OPT {bopt} != {opt}")
check(scipy_opt(C) == opt, "SciPy OPT disagrees")
check(bcnt == 1, f"optimum not unique: {bcnt} optima")
check(boptA == optA, "brute assignment disagrees")
certificate(C, optA, u, v, opt, "main")
check(lb < opt, "LB should be strict on main")
check(edgeTotal > opt and rowTotal > edgeTotal,
      "greedy order unexpected on main")
minRed = min(C[i][j] - u[i] - v[j]
             for i in range(8) for j in range(8))
zeroRed = sum(1 for i in range(8) for j in range(8)
              if C[i][j] - u[i] - v[j] == 0)
check(minRed == 0 and zeroRed >= 8,
      "reduced-cost summary unexpected")

expected = [8, 8]
for row in C:
    expected += row
expected += [rowMinSum, colMinSum, lb]
expected += edgeA + [edgeTotal,
                     Fr(100 * (edgeTotal - opt), opt)]
expected += rowA + [rowTotal,
                    Fr(100 * (rowTotal - opt), opt)]
expected += optA
expected += [C[i][optA[i] - 1] for i in range(8)]
expected += [opt] + u + v
expected += [sum(u) + sum(v), minRed, zeroRed, rounds,
             Fr(lb, opt)]

# --- rectangular blocks -----------------------------
rect_rows = []
for label, Cm in (("5x8", C[:5]),
                  ("5tasks", [[C[i][j] for i in range(8)]
                              for j in range(5)])):
    A, total, uu, vv, rr = hungarian_replica(Cm)
    b, bA, bc = brute(Cm)
    check(b == total, f"{label}: brute OPT disagrees")
    check(scipy_opt(Cm) == total,
          f"{label}: SciPy OPT disagrees")
    check(bc == 1 and bA == A,
          f"{label}: optimum not the unique brute one")
    certificate(Cm, A, uu, vv, total, label)
    rect_rows.append((label, A, total))
    expected += A + [total]

# --- size block -------------------------------------
size_rows = []
for k in range(3, 9):
    Ck = [row[:k] for row in C[:k]]
    A, total, uu, vv, rr = hungarian_replica(Ck)
    b, bA, bc = brute(Ck)
    check(b == total and scipy_opt(Ck) == total,
          f"k={k}: exact OPT disagrees")
    certificate(Ck, A, uu, vv, total, f"k={k}")
    klb = bounds(Ck)[2]
    check(klb <= total, f"k={k}: LB above OPT")
    size_rows.append((k, A, total, klb))
    expected += [k] + A + [total, klb]
check(size_rows[-1][2] == opt,
      "k=8 row disagrees with main instance")

# --- theta block ------------------------------------
theta_rows = []
for theta in THETAS:
    D = [row[:] for row in C]
    D[0][0] = theta
    A, total, uu, vv, rr = hungarian_replica(D)
    b, bA, bc = brute(D)
    check(b == total and scipy_opt(D) == total,
          f"theta={theta}: exact OPT disagrees")
    certificate(D, A, uu, vv, total, f"theta={theta}")
    flag = 1 if A[0] == 1 else 0
    theta_rows.append((theta, A, total, flag, bc))
    expected += [theta] + A + [total, flag]
check([r[2] for r in theta_rows]
      == [56, 60, 66, 67, 67, 67, 67],
      "theta totals not 56/60/66 then 67 plateau")
check(theta_rows[3][4] == 2,
      "theta=12 should have exactly two optima")
check(all(r[3] == 1 for r in theta_rows[:3])
      and all(r[3] == 0 for r in theta_rows[3:]),
      "worker 1 should drop task 1 from theta=12 on")

# --- forbidden-pair block ---------------------------
forbid_rows = []
for i in range(8):
    D = [row[:] for row in C]
    D[i][optA[i] - 1] = 10000
    A, total, uu, vv, rr = hungarian_replica(D)
    b, bA, bc = brute(D)
    check(b == total and scipy_opt(D) == total,
          f"forbid row {i + 1}: exact OPT disagrees")
    check(total > opt,
          f"forbid row {i + 1}: not above OPT")
    forbid_rows.append((i + 1, optA[i], total,
                        total - opt))
    expected += [i + 1, optA[i], total, total - opt]
second_best = min(r[2] for r in forbid_rows)
# Second-best by direct enumeration: cheapest
# assignment different from the unique optimum.
alt = min(sum(C[i][perm[i]] for i in range(8))
          for perm in itertools.permutations(range(8))
          if [j + 1 for j in perm] != optA)
check(alt == second_best,
      "forbidden sweep misses the second best")

# --- seeded random instances ------------------------
rng = random.Random(20261226)
worst_edge = Fr(0)
worst_row = Fr(0)
for trial in range(400):
    n = rng.randint(2, 8)
    m = n + rng.randint(0, 3)
    Cm = [[rng.randint(1, 50) for _ in range(m)]
          for _ in range(n)]
    A, total, uu, vv, rr = hungarian_replica(Cm)
    b, bA, bc = brute(Cm)
    check(b == total,
          f"random {trial}: brute OPT disagrees")
    check(scipy_opt(Cm) == total,
          f"random {trial}: SciPy OPT disagrees")
    certificate(Cm, A, uu, vv, total,
                f"random {trial}")
    eA, eT = edge_greedy(Cm)
    rA, rT = row_greedy(Cm)
    check(eT >= total and rT >= total,
          f"random {trial}: greedy beats OPT")
    check(sum(min(row) for row in Cm) <= total,
          f"random {trial}: row bound above OPT")
    check(rr >= n,
          f"random {trial}: fewer rounds than workers")
    worst_edge = max(worst_edge, Fr(eT, total))
    worst_row = max(worst_row, Fr(rT, total))

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "hungarian.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    if want == 0:
        check(abs(got) <= 1e-9,
              f"value {i}: printed {got}, expected 0")
    elif want.is_integer():
        check(got == want,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (brute "
      "force over all injective assignments for the "
      "main, rectangular, size, theta and forbidden "
      "blocks with optimal counts, SciPy "
      "linear_sum_assignment cross-checks, dual "
      "certificate verified from first principles, "
      "sorted-edge and per-row greedy rebuilds, 400 "
      "seeded random instances n=2..8, m=n..n+3 with "
      "brute/SciPy/replica agreement and certificate "
      "checks; integers exact, other values rel. "
      "tol. 1e-6).")

print(f"main: rowMin {rowMinSum} colMin {colMinSum} "
      f"LB {lb} OPT {opt} unique, assign {optA}, "
      f"matched {[C[i][optA[i] - 1] for i in range(8)]}, "
      f"u {u}, v {v}, zero reduced {zeroRed}, "
      f"rounds {rounds}, LB/OPT {float(Fr(lb, opt)):.6f}.")
print(f"edge greedy {edgeA} total {edgeTotal} excess "
      f"{float(Fr(100 * (edgeTotal - opt), opt)):.6f}%; "
      f"row greedy {rowA} total {rowTotal} excess "
      f"{float(Fr(100 * (rowTotal - opt), opt)):.6f}%.")
for label, A, total in rect_rows:
    print(f"rect {label}: assign {A} total {total}.")
for k, A, total, klb in size_rows:
    print(f"k={k}: assign {A} OPT {total} LB {klb}.")
for theta, A, total, flag, bc in theta_rows:
    print(f"theta={theta}: assign {A} OPT {total} "
          f"worker1task1 {flag} optima {bc}.")
for i, j, total, gap in forbid_rows:
    print(f"forbid ({i},{j}): OPT {total} gap {gap}.")
print(f"second best {second_best} (gap "
      f"{second_best - opt}).")
print(f"random 400: worst edge-greedy ratio "
      f"{float(worst_edge):.6f}, worst row-greedy "
      f"ratio {float(worst_row):.6f}; no disagreement.")
