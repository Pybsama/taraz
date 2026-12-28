#!/usr/bin/env python3
"""Independent witness for parmach.m (parallel-machine
scheduling P||Cmax: n = 12 jobs, m = 3 identical
machines, p = [11 12 15 3 13 12 15 14 13 14 13 6],
against list scheduling in input order, SPT list,
LPT, Multifit by upward first-fit-decreasing capacity
scan, and the exact optimum by branch and bound, with
average / longest-job / counting lower bounds, the
two tight Graham worst cases at m = 3, the list
tight family m = 2..6, a machine-count block and a
job-size sensitivity block).

singlemach.m, atc.m and wtard.m are one machine,
jssp.m is job-shop routes and flowshop.m is machines
in series; none covers identical machines in
parallel, so this workflow is that environment.

The instance is parsed out of parmach.m and
cross-checked against the constants below, so script
and witness cannot silently disagree about the data.
Everything else is recomputed independently from the
specification in the .m header, by different means
where the script had a choice:

  * the main optimum by brute force over all 3^12
    labelled assignments (with the count of optimal
    assignments, the count of unlabelled optimal
    partitions by restricted-growth enumeration, and
    the lexicographically smallest optimal
    assignment), cross-checked by an exact load-pair
    dynamic program for m = 3 (reachable (load1,
    load2) states) on the main instance, both tight
    cases and every theta, and by a subset dynamic
    program (bin-packing decision DP over all 2^n
    subsets, binary-searched capacity) for every
    machine count m = 2..6 -- three exact routes
    against the script's branch and bound, whose node
    counts are separately replicated from its stated
    pruning and symmetry rules;
  * list policies rebuilt on a heap of (load, machine)
    pairs instead of the script's linear scan;
  * Graham's guarantees verified as exact Fractions
    on 400 seeded random instances (m = 2..5,
    n = 5..11, p = 1..20): list <= (2 - 1/m) OPT and
    LPT <= (4/3 - 1/(3m)) OPT on every instance,
    with OPT by an independent exact search and, for
    n <= 9, brute-force cross-check; the counting
    bound and the average bound never exceed OPT,
    and Multifit's packing is always a valid
    assignment of makespan at least OPT;
  * certificates: on the main instance the counting
    bound alone equals OPT (48), so the bound proves
    optimality before any search; Multifit attains
    OPT at every machine count m = 2..6 while LPT
    misses at m = 2..5; the two m = 3 worst cases
    attain Graham's factors exactly (11/9 and 5/3 as
    Fractions); the list family ratio is (2m-1)/m
    at every m = 2..6 with LB = LPT = m; on the
    theta block OPT equals LB from theta = 18 on
    while the LPT excess stays positive throughout.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import heapq
import itertools
import os
import random
import re
import subprocess
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "parmach.m"),
           encoding="utf-8").read()

P = [11, 12, 15, 3, 13, 12, 15, 14, 13, 14, 13, 6]
N = 12
M = 3
THETAS = [9, 12, 15, 18, 21, 24, 30]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
m_ = re.search(r"^p = \[([0-9 ]+)\];", SRC, re.M)
check([int(v) for v in m_.group(1).split()] == P,
      "p in .m disagrees")
check(re.search(r"^n = 12;", SRC, re.M) is not None,
      "n in .m disagrees")
check(re.search(r"^m = 3;", SRC, re.M) is not None,
      "m in .m disagrees")


# --- independent building blocks --------------------
def desc_order(p):
    return sorted(range(len(p)), key=lambda j: (-p[j], j))


def asc_order(p):
    return sorted(range(len(p)), key=lambda j: (p[j], j))


def lower_bounds(p, m):
    lbmean = -(-sum(p) // m)
    ps = sorted(p, reverse=True)
    lbcount = 0
    r = 2
    while (r - 1) * m + 1 <= len(p):
        top = (r - 1) * m + 1
        lbcount = max(lbcount, sum(ps[top - r:top]))
        r += 1
    return lbmean, lbcount, max(lbmean, max(p), lbcount)


def list_sched(order, p, m):
    """Heap route: (load, machine) heap, ties to the
    smallest machine number."""
    heap = [(0, i) for i in range(m)]
    heapq.heapify(heap)
    A = [0] * len(p)
    L = [0] * m
    for j in order:
        load, i = heapq.heappop(heap)
        A[j] = i + 1
        L[i] = load + p[j]
        heapq.heappush(heap, (L[i], i))
    return A, L


def multifit(p, m, lb, hi, fallback):
    """Upward capacity scan, first-fit decreasing."""
    order = desc_order(p)
    for trials, C in enumerate(range(lb, hi + 1), 1):
        bins = []
        A = [0] * len(p)
        for j in order:
            for i in range(len(bins)):
                if bins[i] + p[j] <= C:
                    bins[i] += p[j]
                    A[j] = i + 1
                    break
            else:
                if len(bins) < m:
                    bins.append(p[j])
                    A[j] = len(bins)
                else:
                    break
        else:
            return A, bins + [0] * (m - len(bins)), C, trials
    A, L = fallback
    return A, L, hi, max(0, hi - lb + 1)


def bb_replica(p, m, incA, incVal):
    """The script's branch and bound, replicated from
    its stated rules to verify optimum, assignment
    and node count."""
    order = desc_order(p)
    ps = [p[j] for j in order]
    best = [incVal]
    bestA = [[incA[j] - 1 for j in order]]
    nodes = [0]

    def rec(k, loads, cur):
        nodes[0] += 1
        if k == len(ps):
            if max(loads) < best[0]:
                best[0] = max(loads)
                bestA[0] = cur[:]
            return
        seen = set()
        for i in range(m):
            if loads[i] + ps[k] < best[0] \
                    and loads[i] not in seen:
                seen.add(loads[i])
                loads[i] += ps[k]
                cur.append(i)
                rec(k + 1, loads, cur)
                cur.pop()
                loads[i] -= ps[k]

    rec(0, [0] * m, [])
    A = [0] * len(p)
    for t, j in enumerate(order):
        A[j] = bestA[0][t] + 1
    L = [0] * m
    for j in range(len(p)):
        L[A[j] - 1] += p[j]
    return best[0], A, L, nodes[0]


def brute_opt(p, m):
    """(OPT, labelled optimal count, lexicographically
    smallest optimal assignment) by enumerating all
    m^n assignments."""
    best = None
    cnt = 0
    ba = None
    for a in itertools.product(range(m), repeat=len(p)):
        L = [0] * m
        for x, k in zip(p, a):
            L[k] += x
        c = max(L)
        if best is None or c < best:
            best, cnt, ba = c, 1, a
        elif c == best:
            cnt += 1
    return best, cnt, tuple(k + 1 for k in ba)


def unlabelled_opt_count(p, m, opt):
    """Optimal partitions up to machine relabelling,
    by restricted-growth enumeration."""
    cnt = [0]

    def rec(i, a, L):
        if i == len(p):
            if max(L) == opt:
                cnt[0] += 1
            return
        top = min(m, (max(a) + 2) if a else 1)
        for k in range(top):
            if L[k] + p[i] <= opt:
                L[k] += p[i]
                a.append(k)
                rec(i + 1, a, L)
                a.pop()
                L[k] -= p[i]

    rec(0, [], [0] * m)
    return cnt[0]


def dp3_opt(p):
    """Exact OPT for m = 3 by reachable load pairs."""
    S = sum(p)
    states = {(0, 0)}
    for x in p:
        states = states \
            | {(a + x, b) for a, b in states} \
            | {(a, b + x) for a, b in states}
    return min(max(a, b, S - a - b) for a, b in states)


def subset_dp_opt(p, m):
    """Exact OPT for general m: bin-packing decision
    DP over subsets (dp[mask] = (bins used, room left
    in the open bin), lexicographically best), with
    the capacity binary-searched."""
    n = len(p)

    def feasible(C):
        if max(p) > C:
            return False
        # dp[mask] = (bins, -room) minimised, or None
        dp = [None] * (1 << n)
        dp[0] = (1, -C)
        for mask in range(1 << n):
            cur = dp[mask]
            if cur is None:
                continue
            bins, negroom = cur
            room = -negroom
            for j in range(n):
                if not mask & (1 << j):
                    if p[j] <= room:
                        nxt = (bins, -(room - p[j]))
                    else:
                        nxt = (bins + 1, -(C - p[j]))
                    nm = mask | (1 << j)
                    if dp[nm] is None or nxt < dp[nm]:
                        dp[nm] = nxt
        return dp[(1 << n) - 1][0] <= m

    lo = max(-(-sum(p) // m), max(p))
    hi = max(list_sched(desc_order(p), p, m)[1])
    while lo < hi:
        mid = (lo + hi) // 2
        if feasible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def exact_search(p, m):
    """Exact OPT by plain assignment search with
    symmetry breaking (random-instance route)."""
    ps = sorted(p, reverse=True)
    best = [max(list_sched(desc_order(p), p, m)[1])]

    def rec(k, loads):
        if k == len(ps):
            best[0] = min(best[0], max(loads))
            return
        seen = set()
        for i in range(m):
            if loads[i] + ps[k] < best[0] \
                    and loads[i] not in seen:
                seen.add(loads[i])
                loads[i] += ps[k]
                rec(k + 1, loads)
                loads[i] -= ps[k]

    rec(0, [0] * m)
    return best[0]


# --- main instance ----------------------------------
lbmean, lbcount, lb = lower_bounds(P, M)
lptord = desc_order(P)
listA, listL = list_sched(range(N), P, M)
sptA, sptL = list_sched(asc_order(P), P, M)
lptA, lptL = list_sched(lptord, P, M)
mfA, mfL, mfC, mfTrials = multifit(
    P, M, lb, max(lptL), (lptA, lptL))
opt, optA, optL, nodes = bb_replica(
    P, M, lptA, max(lptL))

brute, bruteCnt, bruteLex = brute_opt(P, M)
check(brute == opt, f"brute OPT {brute} != B&B {opt}")
check(dp3_opt(P) == opt, "load-pair DP disagrees")
check(subset_dp_opt(P, M) == opt, "subset DP disagrees")
unlab = unlabelled_opt_count(P, M, opt)
check(bruteCnt == unlab * 6,
      "labelled count is not 6x unlabelled")
check(lbcount == opt,
      "counting bound should equal OPT on main")
check(max(mfL) == opt, "Multifit should attain OPT")
check(max(lptL) > opt and max(listL) > max(lptL)
      and max(sptL) > max(listL),
      "list/SPT/LPT order unexpected on main")
check(Fr(max(lptL), opt) <= Fr(4, 3) - Fr(1, 3 * M),
      "LPT violates Graham bound on main")
check(Fr(max(listL), opt) <= 2 - Fr(1, M),
      "list violates Graham bound on main")

policies = [(listA, listL), (sptA, sptL), (lptA, lptL),
            (mfA, mfL), (optA, optL)]

expected = [N, M] + P + [sum(P), Fr(sum(P), M), max(P),
                          lbmean, lbcount, lb,
                          2 - Fr(1, M),
                          Fr(4, 3) - Fr(1, 3 * M)]
expected += [j + 1 for j in lptord]
expected += [opt, nodes]
for pid, (A, L) in enumerate(policies, 1):
    cmax = max(L)
    expected += [pid] + A + L + [cmax, Fr(cmax, opt),
                                 Fr(100 * (cmax - opt), opt)]
expected += [mfC, mfTrials]

# --- tight worst cases ------------------------------
tight_rows = []
for q in ([5, 5, 4, 4, 3, 3, 3], [1, 1, 1, 1, 1, 1, 3]):
    _, _, tlb = lower_bounds(q, 3)
    tList = max(list_sched(range(7), q, 3)[1])
    tLptA, tLptL = list_sched(desc_order(q), q, 3)
    tOpt, _, _, _ = bb_replica(q, 3, tLptA, max(tLptL))
    check(brute_opt(q, 3)[0] == tOpt,
          "tight case brute OPT disagrees")
    check(dp3_opt(q) == tOpt, "tight case DP disagrees")
    tight_rows.append((q, tlb, tOpt, tList, max(tLptL)))
q, tlb, tOpt, tList, tLpt = tight_rows[0]
check(Fr(tLpt, tOpt) == Fr(4, 3) - Fr(1, 9) == Fr(11, 9),
      "LPT tight case does not attain 11/9")
expected += [7, 3] + q + [tlb, tOpt, tList, tLpt,
                          Fr(tLpt, tOpt), Fr(4, 3) - Fr(1, 9)]
q, tlb, tOpt, tList, tLpt = tight_rows[1]
check(Fr(tList, tOpt) == 2 - Fr(1, 3) == Fr(5, 3),
      "list tight case does not attain 5/3")
expected += [7, 3] + q + [tlb, tOpt, tList, tLpt,
                          Fr(tList, tOpt), 2 - Fr(1, 3)]

# --- list tight family ------------------------------
for mm in range(2, 7):
    nn = mm * (mm - 1) + 1
    q = [1] * (nn - 1) + [mm]
    _, _, flb = lower_bounds(q, mm)
    fList = max(list_sched(range(nn), q, mm)[1])
    fLpt = max(list_sched(desc_order(q), q, mm)[1])
    check(flb == mm and fLpt == mm,
          f"family m={mm}: LB/LPT not m")
    check(fList == 2 * mm - 1,
          f"family m={mm}: list not 2m-1")
    check(Fr(fList, mm) == 2 - Fr(1, mm),
          f"family m={mm}: ratio not Graham factor")
    expected += [mm, nn, flb, fList, fLpt, Fr(fList, flb)]

# --- machine-count block ----------------------------
m_rows = []
for mm in range(2, 7):
    bmean, bcount, blb = lower_bounds(P, mm)
    bList = max(list_sched(range(N), P, mm)[1])
    bLptA, bLptL = list_sched(lptord, P, mm)
    bMfA, bMfL, bMfC, _ = multifit(
        P, mm, blb, max(bLptL), (bLptA, bLptL))
    bOpt, _, _, bNodes = bb_replica(
        P, mm, bLptA, max(bLptL))
    check(subset_dp_opt(P, mm) == bOpt,
          f"m={mm}: subset DP OPT disagrees")
    check(max(bMfL) == bOpt,
          f"m={mm}: Multifit should attain OPT")
    check(blb <= bOpt <= max(bLptL),
          f"m={mm}: bound order broken")
    m_rows.append((mm, bmean, bcount, blb, bList,
                   max(bLptL), max(bMfL), bOpt, bNodes))
    expected += [mm, bmean, bcount, blb, bList,
                 max(bLptL), max(bMfL), bOpt, bNodes,
                 Fr(max(bLptL), bOpt),
                 Fr(max(bMfL), bOpt)]
check(all(row[5] > row[7] for row in m_rows[:4])
      and m_rows[4][5] == m_rows[4][7],
      "LPT should miss OPT at m=2..5 and hit at m=6")

# --- job-size block ---------------------------------
theta_rows = []
for theta in THETAS:
    q = P[:]
    q[2] = theta
    _, _, slb = lower_bounds(q, M)
    sList = max(list_sched(range(N), q, M)[1])
    sLptA, sLptL = list_sched(desc_order(q), q, M)
    sMfA, sMfL, _, _ = multifit(
        q, M, slb, max(sLptL), (sLptA, sLptL))
    sOpt, _, _, sNodes = bb_replica(
        q, M, sLptA, max(sLptL))
    check(dp3_opt(q) == sOpt,
          f"theta={theta}: load-pair DP disagrees")
    check(slb <= sOpt <= max(sMfL) <= max(sLptL),
          f"theta={theta}: bound order broken")
    theta_rows.append((theta, sum(q), slb, sList,
                       max(sLptL), max(sMfL), sOpt,
                       sNodes))
    expected += [theta, sum(q), slb, sList, max(sLptL),
                 max(sMfL), sOpt, sNodes,
                 Fr(100 * (max(sLptL) - sOpt), sOpt)]
check(all(row[6] == row[2] for row in theta_rows[3:]),
      "OPT should equal LB from theta=18 on")
check(all(row[4] > row[6] for row in theta_rows),
      "LPT excess should stay positive at every theta")
check(theta_rows[2][6] == opt,
      "theta=15 row disagrees with main instance")

# --- Graham bounds on seeded random instances -------
rng = random.Random(20261226)
worst_list = Fr(0)
worst_lpt = Fr(0)
for trial in range(400):
    mm = rng.randint(2, 5)
    nn = rng.randint(5, 11)
    q = [rng.randint(1, 20) for _ in range(nn)]
    o = exact_search(q, mm)
    if nn <= 9:
        check(brute_opt(q, mm)[0] == o,
              f"random {trial}: brute OPT disagrees")
    _, _, rlb = lower_bounds(q, mm)
    rList = max(list_sched(range(nn), q, mm)[1])
    rLptA, rLptL = list_sched(desc_order(q), q, mm)
    rLpt = max(rLptL)
    rMfA, rMfL, _, _ = multifit(
        q, mm, rlb, rLpt, (rLptA, rLptL))
    check(rlb <= o, f"random {trial}: LB above OPT")
    check(Fr(rList, o) <= 2 - Fr(1, mm),
          f"random {trial}: list bound violated")
    check(Fr(rLpt, o) <= Fr(4, 3) - Fr(1, 3 * mm),
          f"random {trial}: LPT bound violated")
    # Multifit packing is a genuine assignment
    loads = [0] * mm
    for j in range(nn):
        loads[rMfA[j] - 1] += q[j]
    check(loads == rMfL and max(loads) >= o,
          f"random {trial}: Multifit packing invalid")
    worst_list = max(worst_list, Fr(rList, o)
                     / (2 - Fr(1, mm)))
    worst_lpt = max(worst_lpt, Fr(rLpt, o)
                    / (Fr(4, 3) - Fr(1, 3 * mm)))

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "parmach.m")],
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
      "force over all 3^12 assignments with optimal "
      "counts, load-pair DP and subset DP exact "
      "cross-checks, heap list scheduling, Multifit "
      "scan rebuild, branch-and-bound node replica, "
      "counting-bound / tight-case / family "
      "certificates, Graham bounds as exact Fractions "
      "on 400 seeded random instances; integers exact, "
      "other values rel. tol. 1e-6).")

names = ["list", "SPT list", "LPT", "Multifit", "exact"]
print(f"main: sum {sum(P)} LBmean {lbmean} LBcount "
      f"{lbcount} LB {lb} OPT {opt} ({bruteCnt} labelled "
      f"/ {unlab} unlabelled optima, lex smallest "
      f"{bruteLex}) nodes {nodes}.")
for name, (A, L) in zip(names, policies):
    print(f"{name}: assign {A} loads {L} Cmax {max(L)} "
          f"ratio {float(Fr(max(L), opt)):.6f} excess "
          f"{float(Fr(100 * (max(L) - opt), opt)):.6f}%.")
print(f"Multifit capacity {mfC} after {mfTrials} trial(s).")
for q, tlb, tOpt, tList, tLpt in tight_rows:
    print(f"tight {q}: LB {tlb} OPT {tOpt} list {tList} "
          f"LPT {tLpt}.")
for row in m_rows:
    print(f"m={row[0]}: LBmean {row[1]} LBcount {row[2]} "
          f"LB {row[3]} list {row[4]} LPT {row[5]} "
          f"Multifit {row[6]} OPT {row[7]} nodes {row[8]} "
          f"LPT ratio {float(Fr(row[5], row[7])):.6f}.")
for row in theta_rows:
    print(f"theta={row[0]}: sum {row[1]} LB {row[2]} "
          f"list {row[3]} LPT {row[4]} Multifit {row[5]} "
          f"OPT {row[6]} nodes {row[7]} LPT excess "
          f"{float(Fr(100 * (row[4] - row[6]), row[6])):.6f}%.")
print(f"random 400: worst list ratio is "
      f"{float(worst_list):.6f} of its Graham factor, "
      f"worst LPT ratio {float(worst_lpt):.6f} of its "
      "factor; no bound violated.")
