#!/usr/bin/env python3
"""Independent witness for openshop.m
(open-shop scheduling after Gonzalez and
Sahni 1976: two-machine lower bound and
block-orientation construction, dispatch
rules, dominant job, release dates, and
the three-machine breakdown).

Five routes, none sharing the script's
solvers.  (1) Loop enumeration of the
2^n orientation subsets with an explicit
block-schedule simulation, against the
script's vectorised cumsum/cummax form.
(2) Brute force over machine-order pairs
for the six-job prefix, and the lower-
bound certificate for the rest: a
schedule meeting LB is optimal whatever
produced it.  (3) scipy milp for the
three-machine optima and for the release
-date instance, against the script's
intlinprog and order enumeration; the
script's MILP starts are checked for
feasibility directly, since starts are
not unique.  (4) A unit-slot ILP proving
the tight 3x3 instance is preemptively
schedulable in LB = 12 while its
nonpreemptive optimum is 13.  (5) Seeded
random instances: subset construction
against LB, the other-machine dispatch
rule against LB on 10000 instances, the
remaining-work dispatch rule failing on
some of them, and the dense-schedule
bound on three machines.

Run from the repository root:
  python3 samples/ie-course/openshop_witness.py
"""

import itertools
import random
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import milp
from scipy.optimize import LinearConstraint, Bounds

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "openshop.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def block(a, b, S, T):
    n = len(a)
    sA = [0.0] * n
    sB = [0.0] * n
    t = 0.0
    for j in S:
        sA[j] = t
        t += a[j]
    t = 0.0
    for j in T:
        sB[j] = t
        t += b[j]
    t = sum(a[j] for j in S)
    for j in T:
        sA[j] = max(t, sB[j] + b[j])
        t = sA[j] + a[j]
    t = sum(b[j] for j in T)
    for j in S:
        sB[j] = max(t, sA[j] + a[j])
        t = sB[j] + b[j]
    C = max([sA[j] + a[j] for j in range(n)]
            + [sB[j] + b[j] for j in range(n)])
    sumC = sum(max(sA[j] + a[j], sB[j] + b[j])
               for j in range(n))
    return C, sA, sB, sumC


def subset_opt(a, b):
    n = len(a)
    rows = []
    for mask in range(2 ** n):
        S = [j for j in range(n) if mask >> j & 1]
        T = [j for j in range(n)
             if not (mask >> j & 1)]
        C, sA, sB, sumC = block(a, b, S, T)
        rows.append((C, sumC, mask, S, T, sA, sB))
    C = min(r[0] for r in rows)
    nOpt = sum(1 for r in rows if r[0] <= C + 1e-9)
    minSumC = min(r[1] for r in rows)
    minSumC_C = min(r[0] for r in rows
                    if r[1] <= minSumC + 1e-9)
    best = min((r for r in rows
                if r[0] <= C + 1e-9),
               key=lambda r: (r[1], r[2]))
    o = [1.0 if j in best[3] else 0.0
         for j in range(n)]
    return (C, o, best[5], best[6], best[1],
            nOpt, minSumC, minSumC_C)


def LB2(a, b):
    return max(sum(a), sum(b),
               max(x + y for x, y in zip(a, b)))


def sim_orders(a, b, oa, ob, r=None):
    n = len(a)
    r = r or [0.0] * n
    sA = [0.0] * n
    sB = [0.0] * n
    iA = iB = 0
    tA = tB = 0.0
    jf = list(r)
    while iA < n or iB < n:
        if iA < n and iB < n and oa[iA] == ob[iB]:
            j = oa[iA]
            if tA <= tB:
                sA[j] = max(tA, jf[j])
                tA = sA[j] + a[j]
                jf[j] = tA
                iA += 1
            else:
                sB[j] = max(tB, jf[j])
                tB = sB[j] + b[j]
                jf[j] = tB
                iB += 1
        else:
            if iA < n:
                j = oa[iA]
                sA[j] = max(tA, jf[j])
                tA = sA[j] + a[j]
                jf[j] = tA
                iA += 1
            if iB < n:
                j = ob[iB]
                sB[j] = max(tB, jf[j])
                tB = sB[j] + b[j]
                jf[j] = tB
                iB += 1
    return max(tA, tB), sA, sB


def dispatch(P, rule):
    n = len(P)
    m = len(P[0])
    done = [[False] * m for _ in range(n)]
    running = [None] * m
    finish = [0.0] * m
    s = [[0.0] * m for _ in range(n)]
    t = 0.0
    rem = n * m
    while rem > 0:
        for i in range(m):
            if running[i] is not None \
                    and finish[i] <= t + 1e-9:
                done[running[i]][i] = True
                running[i] = None
                rem -= 1
        if rem == 0:
            break
        busy = {running[i] for i in range(m)
                if running[i] is not None}
        for i in range(m):
            if running[i] is None:
                cand = [j for j in range(n)
                        if not done[j][i]
                        and j not in busy]
                if cand:
                    def val(j):
                        remwork = sum(
                            P[j][k] for k in range(m)
                            if not done[j][k])
                        if rule == 1:
                            return remwork
                        if rule == 2:
                            return P[j][i]
                        if rule == 3:
                            return remwork - P[j][i]
                        return -P[j][i]
                    j = max(cand,
                            key=lambda j: (val(j), -j))
                    running[i] = j
                    s[j][i] = t
                    finish[i] = t + P[j][i]
                    busy.add(j)
        t = min(finish[i] for i in range(m)
                if running[i] is not None)
    return t, s


def milp_opt(P, r=None):
    n = len(P)
    m = len(P[0])
    M = sum(sum(row) for row in P) \
        + (max(r) if r else 0)
    pairs = []
    for i in range(m):
        for j in range(n):
            for k in range(j + 1, n):
                pairs.append((j, i, k, i))
    for j in range(n):
        for i in range(m):
            for l in range(i + 1, m):
                pairs.append((j, i, j, l))
    N = n * m + 1 + len(pairs)
    cidx = n * m
    c = np.zeros(N)
    c[cidx] = 1.0
    rows, lo, hi = [], [], []

    def sidx(j, i):
        return j * m + i

    for j in range(n):
        for i in range(m):
            row = np.zeros(N)
            row[cidx] = 1
            row[sidx(j, i)] = -1
            rows.append(row)
            lo.append(P[j][i])
            hi.append(np.inf)
    for bi, (j, i, k, l) in enumerate(pairs):
        bidx = n * m + 1 + bi
        row = np.zeros(N)
        row[sidx(k, l)] = 1
        row[sidx(j, i)] = -1
        row[bidx] = M
        rows.append(row)
        lo.append(P[j][i])
        hi.append(np.inf)
        row = np.zeros(N)
        row[sidx(j, i)] = 1
        row[sidx(k, l)] = -1
        row[bidx] = -M
        rows.append(row)
        lo.append(P[k][l] - M)
        hi.append(np.inf)
    integ = np.zeros(N)
    integ[n * m + 1:] = 1
    lb = np.zeros(N)
    if r:
        for j in range(n):
            for i in range(m):
                lb[sidx(j, i)] = r[j]
    ub = np.full(N, np.inf)
    ub[n * m + 1:] = 1
    ub[cidx] = M
    res = milp(c, integrality=integ,
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)),
               bounds=Bounds(lb, ub))
    return res.fun, res.x[:n * m].reshape(n, m)


# --- rebuild the printed stream ---
exp = []
special = {}


def put(v, label=None):
    if label is not None:
        special[label] = len(exp)
    exp.append(v)


a = [6, 4, 9, 3, 7, 5, 8, 2]
b = [3, 8, 4, 7, 2, 9, 5, 6]
n = 8
put(n)
put(2)
exp += a
exp += b
LB = LB2(a, b)
put(sum(a))
put(sum(b))
put(max(x + y for x, y in zip(a, b)))
put(LB)
C, o, sA, sB, sumC, nOpt, minSumC, \
    minSumC_C = subset_opt(a, b)
put(C)
exp += o
exp += sA
exp += sB
put(sumC)
put(nOpt)
put(minSumC)
put(minSumC_C)
Cn, snA, snB = sim_orders(a, b, list(range(n)),
                          list(range(n)))
put(Cn)
put(100 * (Cn - C) / C)
put(sum(max(snA[j] + a[j], snB[j] + b[j])
        for j in range(n)))
P = [[a[j], b[j]] for j in range(n)]
for rule in range(1, 5):
    Cd, sd = dispatch(P, rule)
    put(Cd)
    put(sum(max(sd[j][0] + a[j], sd[j][1] + b[j])
            for j in range(n)))
for k in range(2, 9):
    ak, bk = a[:k], b[:k]
    put(k)
    put(LB2(ak, bk))
    put(subset_opt(ak, bk)[0])
    put(sim_orders(ak, bk, list(range(k)),
                   list(range(k)))[0])
    put(dispatch([[ak[j], bk[j]]
                  for j in range(k)], 1)[0])
a2 = [16, 3, 2, 4, 2, 3]
b2 = [15, 2, 4, 3, 3, 2]
exp += a2
exp += b2
LB2v = LB2(a2, b2)
C2, o2 = subset_opt(a2, b2)[:2]
put(sum(a2))
put(sum(b2))
put(max(x + y for x, y in zip(a2, b2)))
put(LB2v)
put(C2)
put(C2 - sum(a2))
put(C2 - sum(b2))
exp += o2
for f in [0.6, 0.8, 1, 1.2, 1.4]:
    bf = [x * f for x in b]
    Cf = subset_opt(a, bf)[0]
    put(f)
    put(LB2(a, bf))
    put(Cf)
    put(Cf - sum(a))
    put(Cf - sum(bf))
for t in [0, 10, 20, 30, 40, 50]:
    at = a.copy()
    bt = b.copy()
    at[0] += t
    bt[0] += t
    Ct = subset_opt(at, bt)[0]
    put(t)
    put(LB2(at, bt))
    put(Ct)
    put(2 * Ct - sum(at) - sum(bt))
for x, y in [(2, 2), (5, 5), (10, 3), (3, 10),
             (12, 12)]:
    ar, br = a + [x], b + [y]
    Cr = subset_opt(ar, br)[0]
    put(x)
    put(y)
    put(LB2(ar, br))
    put(Cr)
    put(Cr - C)
rr = [0, 0, 6, 6]
ar2 = [5, 5, 1, 1]
br2 = [1, 1, 5, 5]
exp += rr
exp += ar2
exp += br2
boundR = max(sum(ar2), sum(br2),
             max(rr[j] + ar2[j] + br2[j]
                 for j in range(4)))
bestR = min(sim_orders(ar2, br2, list(oa),
                       list(ob), rr)[0]
            for oa in itertools.permutations(range(4))
            for ob in itertools.permutations(range(4)))
put(boundR)
put(bestR)
put(bestR - boundR)
put(subset_opt(ar2, br2)[0])
famAllLB = 1
for seed in range(1, 9):
    aa = [(seed * 7 + j * 5) % 11 + 1
          for j in range(6)]
    bb = [(seed * 5 + j * 7 + 3) % 10 + 1
          for j in range(6)]
    Cs = subset_opt(aa, bb)[0]
    if Cs > LB2(aa, bb) + 1e-9:
        famAllLB = 0
    put(seed)
    put(LB2(aa, bb))
    put(Cs)
    put(sim_orders(aa, bb, list(range(6)),
                   list(range(6)))[0])
    put(dispatch([[aa[j], bb[j]]
                  for j in range(6)], 1)[0])
P3 = [[8, 3, 1], [3, 6, 3], [1, 3, 8]]
for row in P3:
    exp += row
loads3 = [sum(P3[j][i] for j in range(3))
          for i in range(3)]
tots3 = [sum(row) for row in P3]
exp += loads3
exp += tots3
LB3 = max(max(loads3), max(tots3))
opt3, _ = milp_opt(P3)
put(LB3)
put(opt3)
for rule in range(1, 5):
    put(dispatch(P3, rule)[0])
put(max(loads3) + (2 / 3) * max(tots3))
put(100 * (opt3 - LB3) / LB3)
put(LB3)
for j in range(3):
    for i in range(3):
        put(None, f"s3_{j}_{i}")
P4 = [[9, 16, 5], [10, 14, 14], [12, 7, 15],
      [6, 5, 4]]
for row in P4:
    exp += row
loads4 = [sum(P4[j][i] for j in range(4))
          for i in range(3)]
tots4 = [sum(row) for row in P4]
exp += loads4
exp += tots4
LB4 = max(max(loads4), max(tots4))
put(LB4)
disp4 = [dispatch(P4, rule)[0]
         for rule in range(1, 5)]
exp += disp4
opt4, _ = milp_opt(P4)
put(opt4)
for j in range(4):
    for i in range(3):
        put(None, f"s4_{j}_{i}")
Co = dispatch(P, 3)[0]
exp += [1.0 if abs(C - LB) <= 1e-9 else 0.0,
        1.0 if Cn > C else 0.0,
        1.0 if abs(Co - LB) <= 1e-9 else 0.0,
        float(famAllLB),
        1.0 if bestR > boundR else 0.0,
        1.0 if opt3 > LB3 else 0.0,
        1.0 if abs(opt4 - LB4) <= 1e-6 else 0.0,
        1.0 if disp4[0] > opt4 else 0.0]

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp),
      f"printed {len(vals)}, expected {len(exp)}")
for i, want in enumerate(exp):
    if want is None:
        continue
    check(close(vals[i], float(want)),
          f"printed[{i}] {vals[i]} != witness {want}")


def check_starts(Px, label, opt):
    nn = len(Px)
    mm = len(Px[0])
    s = [[vals[special[f"{label}_{j}_{i}"]]
          for i in range(mm)] for j in range(nn)]
    check(all(s[j][i] >= -1e-9
              for j in range(nn) for i in range(mm)),
          f"{label} negative start")
    check(close(max(s[j][i] + Px[j][i]
                    for j in range(nn)
                    for i in range(mm)), opt, 1e-6),
          f"{label} max finish != optimum {opt}")
    for i in range(mm):
        iv = sorted((s[j][i], s[j][i] + Px[j][i])
                    for j in range(nn))
        check(all(iv[q][1] <= iv[q + 1][0] + 1e-6
                  for q in range(nn - 1)),
              f"{label} machine {i} overlap")
    for j in range(nn):
        iv = sorted((s[j][i], s[j][i] + Px[j][i])
                    for i in range(mm))
        check(all(iv[q][1] <= iv[q + 1][0] + 1e-6
                  for q in range(mm - 1)),
              f"{label} job {j} overlap")


check_starts(P3, "s3", opt3)
check_starts(P4, "s4", opt4)

# main schedule feasibility from printed starts
sAm = vals[31:39]
sBm = vals[39:47]
check(close(max([sAm[j] + a[j] for j in range(n)]
                + [sBm[j] + b[j]
                   for j in range(n)]), LB),
      "main starts do not finish at LB")
for starts, pp in [(sAm, a), (sBm, b)]:
    iv = sorted((starts[j], starts[j] + pp[j])
                for j in range(n))
    check(all(iv[q][1] <= iv[q + 1][0] + 1e-9
              for q in range(n - 1)),
          "main machine overlap")
check(all(sAm[j] + a[j] <= sBm[j] + 1e-9
          or sBm[j] + b[j] <= sAm[j] + 1e-9
          for j in range(n)),
      "main job overlap")

# --- brute force, six-job prefix ---
ak, bk = a[:6], b[:6]
brute6 = min(sim_orders(ak, bk, list(oa),
                        list(ob))[0]
             for oa in itertools.permutations(range(6))
             for ob in itertools.permutations(range(6)))
check(close(brute6, LB2(ak, bk)),
      f"brute prefix6 {brute6} != LB {LB2(ak, bk)}")

# --- release instance by MILP ---
optR, _ = milp_opt([[ar2[j], br2[j]]
                    for j in range(4)], r=rr)
check(close(optR, bestR),
      f"release MILP {optR} != enumeration {bestR}")
check(bestR > boundR,
      "release bound should be unattainable")

# --- preemptive 3x3 by unit-slot ILP ---
T = int(LB3)
N = 3 * 3 * T
rows, lo, hi = [], [], []
for j in range(3):
    for i in range(3):
        row = np.zeros(N)
        for t in range(T):
            row[(j * 3 + i) * T + t] = 1
        rows.append(row)
        lo.append(P3[j][i])
        hi.append(P3[j][i])
for t in range(T):
    for j in range(3):
        row = np.zeros(N)
        for i in range(3):
            row[(j * 3 + i) * T + t] = 1
        rows.append(row)
        lo.append(0)
        hi.append(1)
    for i in range(3):
        row = np.zeros(N)
        for j in range(3):
            row[(j * 3 + i) * T + t] = 1
        rows.append(row)
        lo.append(0)
        hi.append(1)
res = milp(np.zeros(N), integrality=np.ones(N),
           constraints=LinearConstraint(
               np.array(rows), np.array(lo, float),
               np.array(hi, float)),
           bounds=Bounds(np.zeros(N), np.ones(N)))
check(res.success,
      "preemptive slot ILP infeasible at LB")
check(opt3 > LB3, "3x3 optimum should exceed LB")

# --- seeded random instances ---
rng = random.Random(20261228)
bad_subset = 0
for _ in range(300):
    nn = rng.randint(2, 8)
    aa = [rng.randint(1, 20) for _ in range(nn)]
    bb = [rng.randint(1, 20) for _ in range(nn)]
    if subset_opt(aa, bb)[0] > LB2(aa, bb) + 1e-9:
        bad_subset += 1
check(bad_subset == 0,
      f"subset construction missed LB "
      f"{bad_subset}/300")

bad_other = 0
bad_rem = 0
NR = 10000
for _ in range(NR):
    nn = rng.randint(2, 12)
    aa = [rng.randint(1, 30) for _ in range(nn)]
    bb = [rng.randint(1, 30) for _ in range(nn)]
    Px = [[aa[j], bb[j]] for j in range(nn)]
    if dispatch(Px, 3)[0] > LB2(aa, bb) + 1e-9:
        bad_other += 1
    if dispatch(Px, 1)[0] > LB2(aa, bb) + 1e-9:
        bad_rem += 1
check(bad_other == 0,
      f"other-machine dispatch missed LB "
      f"{bad_other}/{NR}")
check(bad_rem > 0,
      "remaining-work dispatch never failed")

bad_dense = 0
for _ in range(2000):
    nn = rng.randint(3, 9)
    Px = [[rng.randint(1, 15) for _ in range(3)]
          for _ in range(nn)]
    loads = [sum(Px[j][i] for j in range(nn))
             for i in range(3)]
    tots = [sum(row) for row in Px]
    bound = max(loads) + (2 / 3) * max(tots)
    if dispatch(Px, 1)[0] > bound + 1e-9:
        bad_dense += 1
check(bad_dense == 0,
      f"dense bound violated {bad_dense}/2000")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (openshop: "
      f"loads {sum(a)}/{sum(b)}, LB {LB}, block "
      f"C {C} sumC {sumC} ({nOpt}/256 subsets "
      f"meet LB), same-order {Cn} "
      f"(+{100 * (Cn - C) / C:.1f}%); dominant "
      f"LB {LB2v} idle {C2 - sum(a2)}/"
      f"{C2 - sum(b2)}; release bound {boundR} "
      f"vs optimum {bestR}; 3x3 LB {LB3} opt "
      f"{opt3:.0f} preemptive {LB3}; four-job "
      f"LB {LB4} opt {opt4:.0f} dispatch "
      f"{disp4}; other-machine dispatch "
      f"{NR - bad_other}/{NR} at LB, remaining "
      f"failed {bad_rem}/{NR}; "
      f"{len(vals)} printed numbers)")
