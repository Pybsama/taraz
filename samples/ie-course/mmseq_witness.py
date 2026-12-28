#!/usr/bin/env python3
"""Independent witness for mmseq.m (mixed-model
assembly-line sequencing: dem = [6 3 2] units of three
models in one 11-position cycle, part usage
usage = [2 1 0; 0 1 2; 1 0 1], deviation
D = sum_k sum_j (X(j,k) - k*r(j))^2 from the
constant-rate part-consumption ideal, against naive
batching, model levelling (goal chasing on the
identity), Toyota goal chasing on parts, steepest
pairwise-swap descent from each of those three, and
the exact optimum, with demand-mix, horizon-scale and
part-usage sensitivity blocks).

linebalance.m assigns tasks to stations and kanban.m
sizes pull cards; neither sequences the models, so
this workflow is the ordering question instead.

The instance (dem, usage) is parsed out of mmseq.m and
cross-checked against the constants below, so script
and witness cannot silently disagree about the data.
Everything else is recomputed independently from the
specification in the .m header, by different means
where the script had a choice:

  * every deviation decision is made in exact integer
    arithmetic: with usage scaled by L to integers,
    (L*T)^2 * D is the integer
    sum_k sum_j (T*X'(j,k) - k*tot'(j))^2, and the
    goal-chasing one-step score scales the same way,
    where the script compares floating-point
    deviations; model-count deviation is exact
    Fraction arithmetic;
  * exact optima for the main instance, every demand
    mix and every theta by exhaustive enumeration of
    the distinct sequences (the script uses dynamic
    programming over count states), with optimal-
    sequence counts, lexicographically smallest optima
    and the exact second-best gap on the main
    instance; the horizon-scale optima (T up to 44,
    too many sequences to enumerate) by an independent
    exact-Fraction recursion over count states;
  * heuristics rebuilt from the specification, with
    certificates: the optimum is unique, goal chasing
    is a pairwise-swap local optimum (every one of its
    position exchanges checked in exact integers) yet
    strictly above the optimum, model levelling beats
    part goal chasing on part deviation on the main
    instance while losing on model-count deviation the
    other way round, swap descent from model levelling
    reaches the optimum and from batching does not,
    batching is more than twenty times the optimum,
    across the eight demand mixes goal chasing beats
    model levelling in exactly half and its excess
    over the optimum ranges from under 2 percent to
    over 70 percent, on the scale block the levelled
    deviations and the optimum grow exactly linearly
    in s with constant largest deviation while
    batching's largest deviation grows linearly and
    its D superlinearly, and on the sensitivity block
    the first goal-chasing pick flips from model 2 to
    model 1 exactly at theta = 1/4 (the two one-step
    scores are affine in theta and cross there, in
    exact Fractions), goal chasing is optimal from
    theta = 1.5 on the grid and beats model levelling
    at theta = 3 and 4;
  * policy statistics additionally recomputed with
    NumPy cumulative sums, a third route to the same
    numbers.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction as Fr
from functools import lru_cache

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "mmseq.m"),
           encoding="utf-8").read()

DEM = (6, 3, 2)
USAGE = ((Fr(2), Fr(1), Fr(0)),
         (Fr(0), Fr(1), Fr(2)),
         (Fr(1), Fr(0), Fr(1)))
EYE = tuple(tuple(Fr(1) if i == j else Fr(0)
                  for i in range(3)) for j in range(3))
MIXES = [(8, 2, 1), (7, 2, 2), (6, 3, 2), (5, 3, 3),
         (4, 4, 3), (3, 4, 4), (2, 4, 5), (4, 3, 4)]
THETAS = [Fr(0), Fr(1, 8), Fr(1, 4), Fr(1, 2), Fr(1),
          Fr(3, 2), Fr(2), Fr(5, 2), Fr(3), Fr(4)]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
m = re.search(r"^dem = \[([0-9 ]+)\];", SRC, re.M)
check(tuple(int(v) for v in m.group(1).split()) == DEM,
      "dem in .m disagrees")
m = re.search(r"^usage = \[(.*?)\];", SRC, re.M | re.S)
rows = [tuple(Fr(int(v)) for v in row.split())
        for row in m.group(1).split(";") if row.split()]
check(tuple(rows) == USAGE, "usage in .m disagrees")


# --- exact deviation arithmetic ---------------------
def scaled_usage(U):
    """(integer usage L*U, L) clearing denominators."""
    L = 1
    for row in U:
        for v in row:
            L = L * v.denominator // math.gcd(
                L, v.denominator)
    return [[int(L * U[j][i]) for i in range(3)]
            for j in range(3)], L


def dev_int(seq, dem, U):
    """(L*T)^2 * D as an exact integer, plus the
    largest absolute deviation as an exact Fraction."""
    Ui, L = scaled_usage(U)
    T = sum(dem)
    tot = [sum(Ui[j][i] * dem[i] for i in range(3))
           for j in range(3)]
    X = [0, 0, 0]
    total = 0
    worst = 0
    for k, i in enumerate(seq, 1):
        for j in range(3):
            X[j] += Ui[j][i]
            e = T * X[j] - k * tot[j]
            total += e * e
            worst = max(worst, abs(e))
    return total, Fr(worst, L * T), L


def dev(seq, dem, U):
    """Exact D as a Fraction."""
    total, _, L = dev_int(seq, dem, U)
    T = sum(dem)
    return Fr(total, (L * T) ** 2)


def maxdev(seq, dem, U):
    return dev_int(seq, dem, U)[1]


def model_dev(seq, dem):
    T = sum(dem)
    cnt = [0, 0, 0]
    total = Fr(0)
    for k, i in enumerate(seq, 1):
        cnt[i] += 1
        for m_ in range(3):
            total += (cnt[m_] - Fr(k * dem[m_], T)) ** 2
    return total


def goal_chasing(dem, U):
    """Goal chasing rebuilt on exact integer scaled
    scores; returns (sequence, [one-step score as
    Fraction], [cumulative D as Fraction]).  Ties to
    the smallest model index."""
    Ui, L = scaled_usage(U)
    T = sum(dem)
    tot = [sum(Ui[j][i] * dem[i] for i in range(3))
           for j in range(3)]
    owed = list(dem)
    X = [0, 0, 0]
    seq, scores, cum = [], [], []
    run = Fr(0)
    for k in range(1, T + 1):
        cand = []
        for i in range(3):
            if owed[i] > 0:
                s = sum((k * tot[j]
                         - T * (X[j] + Ui[j][i])) ** 2
                        for j in range(3))
                cand.append((s, i))
        s, i = min(cand)
        seq.append(i)
        score = Fr(s, (L * T) ** 2)
        scores.append(score)
        run += score
        cum.append(run)
        owed[i] -= 1
        for j in range(3):
            X[j] += Ui[j][i]
    return tuple(seq), scores, cum


def batch(dem):
    return tuple(i for i in range(3)
                 for _ in range(dem[i]))


def swap_descent(seq, dem, U):
    """Steepest pairwise-swap descent on exact integer
    deviation; ties to the first pair in
    position-ascending order."""
    seq = list(seq)
    cur = dev_int(seq, dem, U)[0]
    steps = 0
    while True:
        best_v, best_seq = cur, None
        for a in range(len(seq)):
            for b in range(a + 1, len(seq)):
                if seq[a] == seq[b]:
                    continue
                trial = seq[:]
                trial[a], trial[b] = trial[b], trial[a]
                v = dev_int(trial, dem, U)[0]
                if v < best_v:
                    best_v, best_seq = v, trial
        if best_seq is None:
            return tuple(seq), steps
        seq, cur, steps = best_seq, best_v, steps + 1


def all_sequences(dem):
    """Every distinct sequence, generated recursively
    in lexicographic order."""
    out = []

    def rec(owed, cur):
        if sum(owed) == 0:
            out.append(tuple(cur))
            return
        for i in range(3):
            if owed[i] > 0:
                owed[i] -= 1
                cur.append(i)
                rec(owed, cur)
                cur.pop()
                owed[i] += 1

    rec(list(dem), [])
    return out


def exact_brute(dem, U):
    """(optimal D, count, lexicographically smallest
    optimal sequence, second-best D) by enumeration,
    decisions on exact integers."""
    vals = [(dev_int(s, dem, U)[0], s)
            for s in all_sequences(dem)]
    best = min(v for v, _ in vals)
    arg = min(s for v, s in vals if v == best)
    cnt = sum(1 for v, _ in vals if v == best)
    second = min((v for v, _ in vals if v > best),
                 default=None)
    T = sum(dem)
    _, L = scaled_usage(U)
    scale = (L * T) ** 2
    return (Fr(best, scale), cnt, arg,
            None if second is None
            else Fr(second, scale))


def exact_dp(dem, U):
    """(optimal D, count, lexicographically smallest
    optimal sequence) by exact-Fraction recursion over
    count states -- the independent route for the
    horizon-scale block, where enumeration is
    infeasible."""
    T = sum(dem)
    tot = [sum(U[j][i] * dem[i] for i in range(3))
           for j in range(3)]
    r = [t / T for t in tot]

    @lru_cache(maxsize=None)
    def solve(a, b, c):
        k = a + b + c
        if k == T:
            return Fr(0), 1, ()
        cnt = (a, b, c)
        X = [sum(U[j][i] * cnt[i] for i in range(3))
             for j in range(3)]
        best = None
        for i in range(3):
            if cnt[i] < dem[i]:
                stage = sum(
                    (X[j] + U[j][i] - (k + 1) * r[j]) ** 2
                    for j in range(3))
                nc = list(cnt)
                nc[i] += 1
                sub_d, sub_c, sub_s = solve(*nc)
                v = stage + sub_d
                if best is None or v < best[0]:
                    best = (v, sub_c, (i,) + sub_s)
                elif v == best[0]:
                    best = (v, best[1] + sub_c,
                            min(best[2], (i,) + sub_s))
        return best

    return solve(0, 0, 0)


# --- main instance ----------------------------------
T = sum(DEM)
tot = [sum(USAGE[j][i] * DEM[i] for i in range(3))
       for j in range(3)]
rates = [t / T for t in tot]
nseq = math.factorial(T)
for d in DEM:
    nseq //= math.factorial(d)
optD, optCnt, optSeq, secondD = exact_brute(DEM, USAGE)
gcSeq, gcScore, gcCum = goal_chasing(DEM, USAGE)
modelSeq, _, _ = goal_chasing(DEM, EYE)
batchSeq = batch(DEM)
check(len(all_sequences(DEM)) == nseq == 4620,
      "sequence count is not 4620")
check(optCnt == 1, f"optimum not unique: {optCnt}")
check(secondD > optD,
      "no exact gap to the second-best sequence")
# the DP route and the enumeration route agree
dpD, dpCnt, dpSeq = exact_dp(DEM, USAGE)
check((dpD, dpCnt, dpSeq) == (optD, optCnt, optSeq),
      "exact DP disagrees with enumeration on main")

policy_seqs = []
policy_steps = []
for start in (batchSeq, modelSeq, gcSeq):
    policy_seqs.append(start)
    policy_steps.append(0)
for start in (gcSeq, modelSeq, batchSeq):
    end, steps = swap_descent(start, DEM, USAGE)
    policy_seqs.append(end)
    policy_steps.append(steps)
policy_seqs.append(optSeq)
policy_steps.append(0)
policy_D = [dev(s, DEM, USAGE) for s in policy_seqs]

# certificates on the policies, exact
check(policy_D[0] > 20 * optD,
      "batching is not more than 20x the optimum")
check(optD < policy_D[1] < policy_D[2] < policy_D[0],
      "optimum/model/goal-chasing/batch order unexpected")
check(policy_seqs[3] == gcSeq and policy_steps[3] == 0,
      "goal chasing should be swap-locally optimal")
gc_int = dev_int(gcSeq, DEM, USAGE)[0]
for a in range(T):
    for b in range(a + 1, T):
        if gcSeq[a] != gcSeq[b]:
            trial = list(gcSeq)
            trial[a], trial[b] = trial[b], trial[a]
            check(dev_int(trial, DEM, USAGE)[0] >= gc_int,
                  f"goal chasing improved by swap {a},{b}")
check(policy_seqs[4] == optSeq,
      "swap descent from model levelling misses optimum")
check(policy_D[5] > optD,
      "swap descent from batching should miss optimum")
check(model_dev(modelSeq, DEM)
      < model_dev(optSeq, DEM)
      < model_dev(gcSeq, DEM)
      < model_dev(batchSeq, DEM),
      "model-deviation order unexpected")
check(maxdev(modelSeq, DEM, USAGE)
      == maxdev(optSeq, DEM, USAGE)
      < maxdev(gcSeq, DEM, USAGE)
      < maxdev(batchSeq, DEM, USAGE),
      "largest-deviation order unexpected")
check(gcCum[-1] == policy_D[2],
      "goal-chasing trace does not sum to its D")

# NumPy third route to the policy statistics
U_np = np.array([[float(USAGE[j][i]) for i in range(3)]
                 for j in range(3)])
r_np = U_np @ np.array(DEM, dtype=float) / T
for pid, seq in enumerate(policy_seqs):
    cols = U_np[:, list(seq)]
    X = np.cumsum(cols, axis=1)
    ideal = np.outer(r_np, np.arange(1, T + 1))
    d_np = float(np.sum((X - ideal) ** 2))
    check(abs(d_np - float(policy_D[pid])) < 1e-9,
          f"policy {pid + 1} NumPy D disagrees")
    check(abs(float(np.max(np.abs(X - ideal)))
              - float(maxdev(seq, DEM, USAGE))) < 1e-9,
          f"policy {pid + 1} NumPy maxdev disagrees")

# --- expected printed values ------------------------
expected = [3, 3, T]
expected += list(DEM)
expected += [USAGE[j][i] for j in range(3)
             for i in range(3)]
expected += tot
expected += rates
expected += [nseq, optD, optCnt]
for k in range(T):
    expected += [k + 1, gcSeq[k] + 1, gcScore[k],
                 gcCum[k]]
for pid in range(7):
    seq = policy_seqs[pid]
    D = policy_D[pid]
    expected += [pid + 1]
    expected += [i + 1 for i in seq]
    expected += [D, D - optD, 100 * (D - optD) / optD,
                 maxdev(seq, DEM, USAGE),
                 model_dev(seq, DEM), policy_steps[pid]]

# demand-mix block, optima by enumeration
mix_rows = []
for dem in MIXES:
    oD, oCnt, oSeq, _ = exact_brute(dem, USAGE)
    gSeq, _, _ = goal_chasing(dem, USAGE)
    mSeq, _, _ = goal_chasing(dem, EYE)
    gD = dev(gSeq, dem, USAGE)
    mD = dev(mSeq, dem, USAGE)
    bD = dev(batch(dem), dem, USAGE)
    mix_rows.append((dem, oD, oCnt, oSeq, gSeq, gD,
                     mD, bD))
    expected += list(dem)
    expected += [oD, oCnt, gD, 100 * (gD - oD) / oD,
                 mD, bD]
    expected += [i + 1 for i in gSeq]
    expected += [i + 1 for i in oSeq]
gc_wins = sum(1 for row in mix_rows if row[5] < row[6])
check(gc_wins == 4,
      f"goal chasing wins {gc_wins} of 8 mixes, not 4")
excesses = [100 * (row[5] - row[1]) / row[1]
            for row in mix_rows]
check(min(excesses) < 2,
      "smallest mix excess should be under 2 percent")
check(max(excesses) > 70,
      "largest mix excess should exceed 70 percent")
check(all(row[7] > 10 * row[1] for row in mix_rows),
      "batching should exceed 10x optimum at every mix")
check(mix_rows[2][1] == optD and mix_rows[2][4] == gcSeq,
      "main mix row disagrees with the main instance")

# horizon-scale block, optima by exact-Fraction DP
scale_rows = []
for s in range(1, 5):
    dem = tuple(s * d for d in DEM)
    oD, oCnt, oSeq = exact_dp(dem, USAGE)
    gSeq, _, _ = goal_chasing(dem, USAGE)
    mSeq, _, _ = goal_chasing(dem, EYE)
    bSeq = batch(dem)
    gD = dev(gSeq, dem, USAGE)
    mD = dev(mSeq, dem, USAGE)
    bD = dev(bSeq, dem, USAGE)
    scale_rows.append((s, dem, oD, oCnt, gSeq, gD, mD,
                       bD, maxdev(gSeq, dem, USAGE),
                       maxdev(bSeq, dem, USAGE)))
    expected += [s, sum(dem), oD, oCnt, gD,
                 100 * (gD - oD) / oD, mD, bD,
                 maxdev(gSeq, dem, USAGE),
                 maxdev(bSeq, dem, USAGE), bD / oD]
base = scale_rows[0]
for row in scale_rows:
    s = row[0]
    check(row[2] == s * base[2],
          f"scale s={s} optimum not exactly linear")
    check(row[5] == s * base[5] and row[6] == s * base[6],
          f"scale s={s} levelled D not exactly linear")
    check(row[8] == base[8],
          f"scale s={s} goal-chasing maxdev moved")
    check(row[9] == s * base[9],
          f"scale s={s} batching maxdev not linear")
    check(row[4] == gcSeq * s,
          f"scale s={s} goal chasing does not repeat")
check(scale_rows[3][7] / scale_rows[3][2]
      > 10 * (base[7] / base[2]),
      "batching/optimum ratio should grow over 10x by s=4")

# sensitivity block: usage(1,3) = theta
theta_rows = []
for theta in THETAS:
    U2 = ((USAGE[0][0], USAGE[0][1], theta),
          USAGE[1], USAGE[2])
    oD, oCnt, oSeq, _ = exact_brute(DEM, U2)
    gSeq, _, _ = goal_chasing(DEM, U2)
    gD = dev(gSeq, DEM, U2)
    mD = dev(modelSeq, DEM, U2)
    theta_rows.append((theta, gSeq, gD, mD, oD, oCnt,
                       oSeq))
    expected += [theta, gSeq[0] + 1, gD,
                 100 * (gD - oD) / oD, mD, oD, oCnt]
    expected += [i + 1 for i in gSeq]
    expected += [i + 1 for i in oSeq]
# exact crossover: the one-step scores of models 1 and
# 2 at position 1 are affine in theta and cross at 1/4
def first_score(theta, i):
    U2 = ((USAGE[0][0], USAGE[0][1], theta),
          USAGE[1], USAGE[2])
    tot2 = [sum(U2[j][m_] * DEM[m_] for m_ in range(3))
            for j in range(3)]
    return sum((Fr(tot2[j], T) - U2[j][i]) ** 2
               for j in range(3))


check(first_score(Fr(1, 4), 0) == first_score(Fr(1, 4), 1),
      "first-pick scores do not tie at theta = 1/4")
check(first_score(Fr(0), 1) < first_score(Fr(0), 0),
      "model 2 should win the first pick at theta = 0")
check(first_score(Fr(1, 2), 0) < first_score(Fr(1, 2), 1),
      "model 1 should win the first pick at theta = 1/2")
check(all(first_score(th, 2) > first_score(th, 0)
          and first_score(th, 2) > first_score(th, 1)
          for th in THETAS),
      "model 3 should never win the first pick on the grid")
check([row[1][0] for row in theta_rows]
      == [1, 1, 0, 0, 0, 0, 0, 0, 0, 0],
      "first pick does not flip between theta 1/8 and 1/4")
check(theta_rows[0][2] > theta_rows[0][3],
      "goal chasing should lose to model levelling at 0")
check(all(row[2] == row[4] for row in theta_rows[5:]),
      "goal chasing should be optimal from theta 1.5 on")
check(all(row[2] < row[3] for row in theta_rows[8:]),
      "goal chasing should beat model levelling at 3, 4")
check(theta_rows[2][5] == 4,
      "theta = 1/4 should have four optimal sequences")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "mmseq.m")],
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
        # a computed zero excess prints as ~1e-14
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
      "matches the independent recomputation (exact "
      "integer scaled-deviation decisions, exhaustive "
      "enumeration of all distinct sequences for the "
      "main, demand-mix and theta optima with counts "
      "and lexicographically smallest optima, "
      "exact-Fraction DP for the horizon-scale optima, "
      "heuristic rebuilds, NumPy cumulative-sum policy "
      "statistics, uniqueness / swap-local-optimality / "
      "mix-win / exact-linearity / theta = 1/4 "
      "crossover certificates; integers exact, other "
      "values rel. tol. 1e-6).")


def show(seq):
    return "".join(str(i + 1) for i in seq)


print(f"optimum {show(optSeq)} D {float(optD):.6f} "
      f"unique, second-best {float(secondD):.6f}; "
      f"totals {[int(t) for t in tot]}, rates "
      f"{[round(float(r), 6) for r in rates]}.")
names = ["batching", "model levelling", "goal chasing",
         "goal chasing + swap", "model + swap",
         "batching + swap", "exact optimum"]
for pid, name in enumerate(names):
    seq, D = policy_seqs[pid], policy_D[pid]
    print(f"{name}: {show(seq)} D {float(D):.6f} "
          f"excess {float(100 * (D - optD) / optD):.6f}% "
          f"maxdev {float(maxdev(seq, DEM, USAGE)):.6f} "
          f"modeldev {float(model_dev(seq, DEM)):.6f} "
          f"swaps {policy_steps[pid]}.")
for dem, oD, oCnt, oSeq, gSeq, gD, mD, bD in mix_rows:
    print(f"mix {dem}: optimum {show(oSeq)} "
          f"{float(oD):.6f} ({oCnt} optimal), goal "
          f"chasing {show(gSeq)} {float(gD):.6f} "
          f"({float(100 * (gD - oD) / oD):.4f}%), model "
          f"{float(mD):.6f}, batch {float(bD):.6f}.")
for s, dem, oD, oCnt, gSeq, gD, mD, bD, gMax, bMax \
        in scale_rows:
    print(f"scale s={s} T={sum(dem)}: optimum "
          f"{float(oD):.6f} ({oCnt} optimal), goal "
          f"chasing {float(gD):.6f}, model "
          f"{float(mD):.6f}, batch {float(bD):.6f} "
          f"({float(bD / oD):.4f}x optimum), maxdev "
          f"goal {float(gMax):.6f} batch "
          f"{float(bMax):.6f}.")
for theta, gSeq, gD, mD, oD, oCnt, oSeq in theta_rows:
    print(f"theta={float(theta):g}: goal chasing "
          f"{show(gSeq)} {float(gD):.6f} "
          f"({float(100 * (gD - oD) / oD):.4f}%), model "
          f"{float(mD):.6f}, optimum {show(oSeq)} "
          f"{float(oD):.6f} ({oCnt} optimal).")
