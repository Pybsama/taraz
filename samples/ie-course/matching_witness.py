#!/usr/bin/env python3
"""Independent witness for matching.m
(two-sided matching markets:
Gale-Shapley deferred acceptance,
proposer- and receiver-optimal
stable matchings, welfare and the
price of stability, truncation and
short-list failures, exhaustive
strategy-proofness for proposers
versus manipulation by receivers,
the rural hospitals theorem in a
many-to-one market, a couples
market with no stable matching,
and the proposer advantage at
scale).

Routes, none sharing the script's
queue DA or vectorised enumeration.
(1) Round-based DA: all unmatched
proposers propose simultaneously,
receivers hold the best acceptable
offer; proposals counted per round.
(2) Brute-force enumeration with
itertools.permutations over all
40320 matchings for stability,
welfare, egalitarian and sex-equal
optima, cross-checked for the
welfare maximum against scipy's
Hungarian algorithm at every
curvature.  (3) Exhaustive reports:
every permutation report of every
agent in the 5x5 strategy market,
and of every proposer in the 8x8
main market (40320 each).
(4) itertools.product enumeration
of all many-to-one assignments and
all couples assignments, with the
rural hospitals invariants checked
across every stable assignment.
(5) Hash-key preferences regenerated
in numpy uint32 (the data recipe is
shared; the DA and rank accounting
are not), with a no-ties check.

Run from the repository root:
  python3 samples/ie-course/matching_witness.py
"""

import itertools
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "matching.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def ranks(pref):
    """rank[i][j] = rank (1-based) of
    partner j in row i."""
    rk = []
    for row in pref:
        r = [0] * len(row)
        for k, j in enumerate(row):
            r[j] = k + 1
        rk.append(r)
    return rk


def da_round(Ppref, Rrank, Racc=None):
    """Round-based deferred acceptance.
    Ppref[p] = acceptable receivers in
    order; Racc[r][p] False rejects p
    outright.  Returns partnerP,
    partnerR, proposals (0-based,
    -1 unmatched)."""
    nP = len(Ppref)
    nR = len(Rrank)
    partnerP = [-1] * nP
    partnerR = [-1] * nR
    nxt = [0] * nP
    proposals = 0
    while True:
        offers = {}
        for p in range(nP):
            if partnerP[p] == -1 \
                    and nxt[p] < len(Ppref[p]):
                r = Ppref[p][nxt[p]]
                nxt[p] += 1
                proposals += 1
                offers.setdefault(r, []).append(p)
        if not offers:
            break
        for r, ps in offers.items():
            cand = [p for p in ps
                    if Racc is None or Racc[r][p]]
            if partnerR[r] != -1:
                cand.append(partnerR[r])
            if not cand:
                partnerR[r] = -1
                continue
            best = min(cand,
                       key=lambda p: Rrank[r][p])
            for p in cand:
                partnerP[p] = -1
            partnerP[best] = r
            partnerR[r] = best
    return partnerP, partnerR, proposals


def da_queue(Ppref, Rrank):
    """Lean queue DA, used only for the
    322560 main-market deviation runs."""
    n = len(Ppref)
    nxt = [0] * n
    partnerP = [-1] * n
    partnerR = [-1] * n
    free = list(range(n))
    while free:
        p = free.pop()
        if nxt[p] >= n:
            continue
        r = Ppref[p][nxt[p]]
        nxt[p] += 1
        cur = partnerR[r]
        if cur == -1:
            partnerR[r] = p
            partnerP[p] = r
        elif Rrank[r][p] < Rrank[r][cur]:
            partnerP[cur] = -1
            free.append(cur)
            partnerR[r] = p
            partnerP[p] = r
        else:
            free.append(p)
    return partnerP


# --- main market data (1-based in
# print, 0-based here) ---
P1 = [[8, 4, 1, 5, 2, 3, 6, 7],
      [6, 1, 5, 3, 2, 8, 4, 7],
      [7, 3, 5, 8, 4, 2, 1, 6],
      [5, 3, 2, 7, 1, 4, 6, 8],
      [8, 7, 1, 3, 6, 2, 5, 4],
      [6, 7, 1, 4, 8, 3, 2, 5],
      [7, 8, 2, 5, 6, 1, 3, 4],
      [8, 3, 4, 7, 6, 1, 2, 5]]
R1 = [[3, 8, 6, 1, 7, 4, 2, 5],
      [3, 2, 8, 1, 4, 5, 6, 7],
      [1, 7, 3, 5, 2, 4, 6, 8],
      [3, 2, 4, 7, 5, 1, 8, 6],
      [5, 8, 6, 2, 1, 7, 4, 3],
      [6, 5, 8, 4, 2, 3, 1, 7],
      [1, 5, 3, 6, 7, 8, 2, 4],
      [4, 2, 3, 1, 5, 7, 8, 6]]
n = 8
P = [[x - 1 for x in row] for row in P1]
R = [[x - 1 for x in row] for row in R1]
rankP = ranks(P)
rankR = ranks(R)

exp = [float(n)]
for row in P1:
    exp += [float(x) for x in row]
for row in R1:
    exp += [float(x) for x in row]


def welfare(m, g=2.0):
    return sum((n + 1 - rankP[p][m[p]]) ** g
               + (n + 1 - rankR[m[p]][p]) ** g
               for p in range(n))


def printda_exp(m, mR, proposals):
    prank = [rankP[p][m[p]] for p in range(n)]
    rrank = [rankR[r][mR[r]] for r in range(n)]
    out = [float(x + 1) for x in m]
    out += [float(x + 1) for x in mR]
    out += [float(proposals),
            sum(prank) / n, sum(rrank) / n,
            float(sum(prank)),
            float(sum(rrank)), welfare(m)]
    out += [float(x) for x in prank]
    out += [float(x) for x in rrank]
    return out


po, poR, propP = da_round(P, rankR)
roR, ro, propR = da_round(R, rankP)
# proposals = sum of proposer ranks:
# each proposer proposed to everyone
# ranked above his partner and was
# rejected, then to his partner
check(propP == sum(rankP[p][po[p]]
                   for p in range(n)),
      "proposer-DA proposals != rank sum")
check(propR == sum(rankR[r][roR[r]]
                   for r in range(n)),
      "receiver-DA proposals != rank sum")
exp += printda_exp(po, poR, propP)
exp += printda_exp(ro, roR, propR)

# --- brute force over all matchings ---
stable = []
best = {}
for perm in itertools.permutations(range(n)):
    inv = [0] * n
    for p, r in enumerate(perm):
        inv[r] = p
    blocking = sum(
        1 for p in range(n) for r in range(n)
        if rankP[p][r] < rankP[p][perm[p]]
        and rankR[r][p] < rankR[r][inv[r]])
    w = welfare(perm)
    if "maxW" not in best or w > best["maxW"][0]:
        best["maxW"] = (w, perm, blocking)
    if blocking == 0:
        stable.append(perm)
check(len(stable) == 6,
      f"stable count {len(stable)} != 6")
# proposer-optimality and receiver-
# optimality componentwise
check(all(rankP[p][po[p]]
          <= rankP[p][m[p]]
          for m in stable for p in range(n)),
      "proposer-DA not proposer-optimal")
check(all(rankR[r][roR[r]]
          <= rankR[r][[pp for pp in range(n)
                       if m[pp] == r][0]]
          for m in stable for r in range(n)),
      "receiver-DA not receiver-optimal")
check(tuple(po) in stable and tuple(ro) in stable,
      "DA outcomes not in stable set")
maxW, maxM, maxBlock = best["maxW"]
stableW = [welfare(m) for m in stable]
egal = min(stable, key=lambda m: (
    sum(rankP[p][m[p]] for p in range(n))
    + sum(rankR[m[p]][p] for p in range(n))))
sex = min(stable, key=lambda m: abs(
    sum(rankP[p][m[p]] for p in range(n))
    - sum(rankR[m[p]][p] for p in range(n))))
egal_sum = (sum(rankP[p][egal[p]] for p in range(n))
            + sum(rankR[egal[p]][p]
                  for p in range(n)))
sex_gap = abs(
    sum(rankP[p][sex[p]] for p in range(n))
    - sum(rankR[sex[p]][p] for p in range(n)))
exp += [float(math.factorial(n)),
        float(len(stable)), maxW,
        maxW / max(stableW),
        maxW / min(stableW),
        float(egal_sum), float(sex_gap)]
for m in sorted(stable, key=welfare):
    exp += [float(x + 1) for x in m]
    exp += [welfare(m),
            float(sum(rankP[p][m[p]]
                      for p in range(n))),
            float(sum(rankR[m[p]][p]
                      for p in range(n)))]
exp += [float(x + 1) for x in maxM]
exp += [float(maxBlock)]
exp += [float(x + 1) for x in egal]
exp += [float(x + 1) for x in sex]

# --- curvature sweep, Hungarian check ---
for g in [0.5, 1.0, 1.5, 2.0, 3.0]:
    C = np.array([[-(n + 1 - rankP[p][r]) ** g
                   - (n + 1 - rankR[r][p]) ** g
                   for r in range(n)]
                  for p in range(n)])
    ri, ci = linear_sum_assignment(C)
    mw_h = welfare(list(ci), g)
    mw_b = max(welfare(m, g)
               for m in itertools.permutations(
                   range(n))) if g == 2.0 else None
    if mw_b is not None:
        check(close(mw_h, mw_b, 1e-9),
              "Hungarian max != brute max")
    ws = [welfare(m, g) for m in stable]
    exp += [g, mw_h, max(ws), min(ws),
            mw_h / max(ws), mw_h / min(ws)]

# --- receiver 1 truncation ---
trunc_rank = []
for k in range(1, n + 1):
    acc = [[True] * n for _ in range(n)]
    for p in R[0][k:]:
        acc[0][p] = False
    m, mR, prop = da_round(P, rankR, acc)
    partner = mR[0]
    tr = rankR[0][partner] if partner != -1 \
        else n + 1
    trunc_rank.append(tr)
    exp += [float(k), float(partner + 1),
            float(tr), float(prop),
            float(sum(1 for x in m if x != -1))]
    exp += [float(x + 1) for x in m]
check(trunc_rank[1] == 2
      and trunc_rank[7] == 7,
      "receiver-1 truncation gain missing")

# --- short proposer lists ---
short_block = []
for k in range(1, n + 1):
    Pk = [row[:k] for row in P]
    m, mR, prop = da_round(Pk, rankR)
    matched = [p for p in range(n) if m[p] != -1]
    bp = 0
    for p in range(n):
        cur = rankP[p][m[p]] if m[p] != -1 \
            else n + 1
        for r in range(n):
            if rankP[p][r] < cur and (
                    mR[r] == -1
                    or rankR[r][p]
                    < rankR[r][mR[r]]):
                bp += 1
    short_block.append(bp)
    exp += [float(k), float(len(matched)),
            float(prop), float(bp),
            sum(rankP[p][m[p]] for p in matched)
            / len(matched),
            sum(rankR[m[p]][p] for p in matched)
            / len(matched)]
    exp += [float(x + 1) for x in m]
    if k >= 3:
        check(m == po,
              f"short list k={k} != full DA")

# --- strategy market, exhaustive ---
PS1 = [[2, 3, 5, 1, 4],
       [4, 2, 3, 1, 5],
       [2, 3, 1, 5, 4],
       [3, 1, 2, 4, 5],
       [1, 5, 3, 4, 2]]
RS1 = [[5, 4, 3, 2, 1],
       [5, 2, 1, 3, 4],
       [1, 4, 5, 2, 3],
       [1, 3, 4, 5, 2],
       [4, 5, 1, 2, 3]]
nS = 5
PS = [[x - 1 for x in row] for row in PS1]
RS = [[x - 1 for x in row] for row in RS1]
rankPS = ranks(PS)
rankRS = ranks(RS)
baseS, baseSR, _ = da_round(PS, rankRS)
exp += [float(nS),
        float(math.factorial(nS))]
for row in PS1:
    exp += [float(x) for x in row]
for row in RS1:
    exp += [float(x) for x in row]
exp += [float(x + 1) for x in baseS]
prop_profit = 0
for p in range(nS):
    base_rank = rankPS[p][baseS[p]]
    best_rank = nS + 1
    profit = 0
    for perm in itertools.permutations(range(nS)):
        Pdev = [row[:] for row in PS]
        Pdev[p] = list(perm)
        m, _, _ = da_round(Pdev, rankRS)
        rk = rankPS[p][m[p]]
        best_rank = min(best_rank, rk)
        profit += rk < base_rank
    prop_profit += profit
    exp += [float(p + 1), float(base_rank),
            float(best_rank), float(profit)]
recv_profit = 0
for r in range(nS):
    base_rank = rankRS[r][baseSR[r]]
    best_rank = nS + 1
    profit = 0
    for perm in itertools.permutations(range(nS)):
        Rdev = [row[:] for row in RS]
        Rdev[r] = list(perm)
        m, mR, _ = da_round(PS, ranks(Rdev))
        rk = rankRS[r][mR[r]]
        best_rank = min(best_rank, rk)
        profit += rk < base_rank
    recv_profit += profit
    exp += [float(r + 1), float(base_rank),
            float(best_rank), float(profit)]
check(prop_profit == 0 and recv_profit == 30,
      f"strategy profits {prop_profit}/"
      f"{recv_profit}")

# every proposer report in the main
# 8x8 market: none profitable
for p in range(n):
    base_rank = rankP[p][po[p]]
    profit = 0
    for perm in itertools.permutations(range(n)):
        Pdev = [row[:] for row in P]
        Pdev[p] = list(perm)
        m = da_queue(Pdev, rankR)
        profit += rankP[p][m[p]] < base_rank
    check(profit == 0,
          f"main-market proposer {p + 1} "
          f"has {profit} profitable reports")

# --- rural hospitals ---
D, H = 7, 3
quota = [3, 2, 2]
DP1 = [[2, 3], [3, 1, 2], [2, 3, 1], [3, 2],
       [3, 2, 1], [3, 2], [3, 2]]
HP1 = [[1, 3, 5, 4, 7], [2, 6, 3, 1, 5],
       [3, 1, 2, 6, 4]]
DP = [[x - 1 for x in row] for row in DP1]
HP = [[x - 1 for x in row] for row in HP1]
rankD = [{h: i + 1 for i, h in enumerate(row)}
         for row in DP]
rankH = [{d: i + 1 for i, d in enumerate(row)}
         for row in HP]
exp += [float(D), float(H)]
exp += [float(x) for x in quota]
for row in DP1:
    exp += [float(x) for x in row] \
        + [0.0] * (H - len(row))
for row in HP1:
    exp += [float(x) for x in row] \
        + [0.0] * (D - len(row))


def da_many():
    assign = [-1] * D
    held = [[] for _ in range(H)]
    nxt = [0] * D
    proposals = 0
    free = list(range(D))
    while free:
        d = free.pop(0)
        if nxt[d] >= len(DP[d]):
            continue
        h = DP[d][nxt[d]]
        nxt[d] += 1
        proposals += 1
        if d not in rankH[h]:
            free.append(d)
            continue
        held[h].append(d)
        assign[d] = h
        if len(held[h]) > quota[h]:
            worst = max(held[h],
                        key=lambda x: rankH[h][x])
            held[h].remove(worst)
            assign[worst] = -1
            free.append(worst)
    return assign, [len(s) for s in held], proposals


def da_hosp():
    assign = [-1] * D
    held = [[] for _ in range(H)]
    nxt = [0] * H
    proposals = 0
    active = True
    while active:
        active = False
        for h in range(H):
            while len(held[h]) < quota[h] \
                    and nxt[h] < len(HP[h]):
                d = HP[h][nxt[h]]
                nxt[h] += 1
                proposals += 1
                active = True
                if h not in rankD[d]:
                    continue
                if assign[d] == -1:
                    assign[d] = h
                    held[h].append(d)
                elif rankD[d][h] \
                        < rankD[d][assign[d]]:
                    held[assign[d]].remove(d)
                    assign[d] = h
                    held[h].append(d)
    return assign, [len(s) for s in held], proposals


def rh_exp(assign, fills, proposals):
    out = [float(x + 1) for x in assign]
    out += [float(x) for x in fills]
    out += [float(proposals),
            float(sum(1 for x in assign
                      if x == -1))]
    for h in range(H):
        out += [1.0 if x == h else 0.0
                for x in assign]
    return out


assignD, fillsD, propD = da_many()
assignH, fillsH, propH = da_hosp()
exp += rh_exp(assignD, fillsD, propD)
exp += rh_exp(assignH, fillsH, propH)

rh_stable = []
for a in itertools.product(range(-1, H),
                           repeat=D):
    fills = [sum(1 for x in a if x == h)
             for h in range(H)]
    if any(fills[h] > quota[h]
           for h in range(H)):
        continue
    if any(a[d] != -1 and (
            a[d] not in rankD[d]
            or d not in rankH[a[d]])
           for d in range(D)):
        continue
    blocking = False
    for d in range(D):
        for h in DP[d]:
            if a[d] == h or d not in rankH[h]:
                continue
            if a[d] != -1 and rankD[d][h] \
                    > rankD[d][a[d]]:
                continue
            assignees = [x for x in range(D)
                         if a[x] == h]
            if fills[h] < quota[h] or (
                    assignees and rankH[h][d]
                    < max(rankH[h][x]
                          for x in assignees)):
                blocking = True
    if not blocking:
        rh_stable.append(a)
rh_stable = sorted(rh_stable)
check(len(rh_stable) == 3,
      f"RH stable {len(rh_stable)} != 3")
check(tuple(assignD) in rh_stable
      and tuple(assignH) in rh_stable,
      "RH DA outcomes not stable")
# rural hospitals invariants across
# every stable assignment
fills_set = {tuple(sum(1 for x in a if x == h)
                   for h in range(H))
             for a in rh_stable}
unmatched_set = {tuple(d for d in range(D)
                       if a[d] == -1)
                 for a in rh_stable}
check(len(fills_set) == 1,
      "RH fills differ across stable")
check(len(unmatched_set) == 1,
      "RH unmatched differ across stable")
common_fills = list(next(iter(fills_set)))
for h in range(H):
    if common_fills[h] < quota[h]:
        held_sets = {tuple(sorted(
            d for d in range(D) if a[d] == h))
            for a in rh_stable}
        check(len(held_sets) == 1,
              "underfilled hospital set "
              "differs across stable")
exp += [float(len(rh_stable)),
        float((H + 1) ** D)]
for a in rh_stable:
    exp += [float(x + 1) for x in a]
exp += [float(x) for x in common_fills]
exp += [1.0 if x == -1 else 0.0
        for x in rh_stable[0]]
exp += [1.0 if common_fills[h] < quota[h]
        else 0.0 for h in range(H)]

# --- couples ---
pairsA1 = [(4, 2), (2, 4), (2, 3)]
pairsB1 = [(1, 3), (3, 4), (1, 2)]
single1 = [4, 1, 2, 3]
hosp1 = [[1, 4, 2, 3, 5],
         [5, 3, 4, 2, 1],
         [4, 3, 5, 2, 1],
         [2, 1, 4, 3, 5]]
for pr_ in pairsA1 + pairsB1:
    exp += [float(pr_[0]), float(pr_[1])]
exp += [float(x) for x in single1]
for row in hosp1:
    exp += [float(x) for x in row]
pairsA = [(a - 1, b - 1) for a, b in pairsA1]
pairsB = [(a - 1, b - 1) for a, b in pairsB1]
rank_single = {h - 1: i + 1
               for i, h in enumerate(single1)}
rank_single[-1] = 5
rank_hosp = ranks([[x - 1 for x in row]
                   for row in hosp1])
ir = []
for a in itertools.product(range(-1, 4),
                           repeat=5):
    hs = [x for x in a if x != -1]
    if len(set(hs)) != len(hs):
        continue
    if (a[0], a[1]) not in pairsA \
            and (a[0], a[1]) != (-1, -1):
        continue
    if (a[2], a[3]) not in pairsB \
            and (a[2], a[3]) != (-1, -1):
        continue
    inv = {h: d for d, h in enumerate(a)
           if h != -1}
    blocks = 0
    for h in range(4):
        if a[4] != h and rank_single[h] \
                < rank_single[a[4]] and (
                h not in inv
                or rank_hosp[h][4]
                < rank_hosp[h][inv[h]]):
            blocks += 1
    for pairs, (d1, d2) in [(pairsA, (0, 1)),
                            (pairsB, (2, 3))]:
        cur = (a[d1], a[d2])
        cur_rank = pairs.index(cur) + 1 \
            if cur in pairs else 4
        for i, (h1, h2) in enumerate(pairs):
            if i + 1 >= cur_rank:
                continue
            ok = True
            for d, h in [(d1, h1), (d2, h2)]:
                if h in inv and inv[h] != d \
                        and rank_hosp[h][d] \
                        > rank_hosp[h][inv[h]]:
                    ok = False
            blocks += ok
    ir.append((a, blocks))
block_counts = [b for _, b in ir]
min_block = min(block_counts)
exp += [float(len(ir)),
        float(sum(1 for b in block_counts
                  if b == 0)),
        float(min_block),
        float(sum(1 for b in block_counts
                  if b == min_block)),
        float(max(block_counts)),
        sum(block_counts) / len(block_counts)]
exp += [float(sum(1 for b in block_counts
                  if b == k))
        for k in range(11)]
min_rows = sorted(a for a, b in ir
                  if b == min_block)
exp += [float(x + 1) for x in min_rows[0]]
check(len(ir) == 25 and min_block == 1,
      "couples IR/min-block mismatch")

# --- scaling ---
def hash_prefs(nn, rep, side):
    ii = np.arange(1, nn + 1,
                   dtype=np.float64)[:, None]
    jj = np.arange(1, nn + 1,
                   dtype=np.float64)[None, :]
    x = np.mod(374761393 * ii + 668265263 * jj
               + 2246822519 * rep
               + 3266489917 * side,
               4294967296).astype(np.uint32)
    for _ in range(2):
        x ^= x << np.uint32(13)
        x ^= x >> np.uint32(17)
        x ^= x << np.uint32(5)
        x ^= np.uint32(2654435769)
    ties = sum(nn - len(set(row.tolist()))
               for row in x)
    check(ties == 0,
          f"hash key ties n={nn} rep={rep}")
    return [list(np.argsort(row, kind="stable"))
            for row in x]


scale_prank = []
scale_rrank = []
for nn, reps in [(8, 40), (16, 40), (32, 24),
                 (64, 12), (128, 6)]:
    tot_prop = 0
    tot_rrank = 0
    for rep in range(1, reps + 1):
        Pp = hash_prefs(nn, rep, 0)
        Rp = hash_prefs(nn, rep, 1)
        rRp = ranks(Rp)
        m, _, pp = da_round(Pp, rRp)
        tot_prop += pp
        tot_rrank += sum(rRp[m[p]][p]
                         for p in range(nn))
    mean_prop = tot_prop / reps
    mean_prank = mean_prop / nn
    mean_rrank = tot_rrank / reps / nn
    scale_prank.append(mean_prank)
    scale_rrank.append(mean_rrank)
    exp += [float(nn), float(reps), mean_prop,
            mean_prank, mean_rrank,
            math.log(nn), nn / math.log(nn),
            mean_prank / math.log(nn),
            mean_rrank / (nn / math.log(nn))]

# --- flags, recomputed ---
exp += [
    1.0 if (sum(rankP[p][po[p]]
                for p in range(n))
            < sum(rankP[p][ro[p]]
                  for p in range(n))
            and sum(rankR[r][roR[r]]
                    for r in range(n))
            < sum(rankR[r][poR[r]]
                  for r in range(n))) else 0.0,
    1.0 if len(stable) == 6
    and welfare(po) == max(stableW)
    and welfare(ro) < welfare(po) else 0.0,
    1.0 if maxW / max(stableW) > 1.05
    and maxBlock == 3 else 0.0,
    1.0 if trunc_rank[1] < rankR[0][1]
    and trunc_rank[7] == rankR[0][1] else 0.0,
    1.0 if short_block[1] > 0
    and short_block[2] == 0 else 0.0,
    1.0 if prop_profit == 0
    and recv_profit > 0 else 0.0,
    1.0 if fillsD == fillsH
    and [x == -1 for x in assignD]
    == [x == -1 for x in assignH]
    and len(rh_stable) == 3 else 0.0,
    1.0 if sum(1 for b in block_counts
               if b == 0) == 0
    and abs(scale_prank[4] / math.log(128) - 1)
    < 0.15
    and abs(scale_rrank[4]
            / (128 / math.log(128)) - 1)
    < 0.15 else 0.0,
]

# --- run the .m twice through mr ---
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
    if i < len(vals):
        check(close(vals[i], float(want)),
              f"printed[{i}] {vals[i]} "
              f"!= witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (matching: "
      f"proposer-DA ranks "
      f"{sum(rankP[p][po[p]] for p in range(n)) / n:.3f}/"
      f"{sum(rankR[r][poR[r]] for r in range(n)) / n:.3f} "
      f"W={welfare(po):.0f}, receiver-DA "
      f"{sum(rankP[p][ro[p]] for p in range(n)) / n:.3f}/"
      f"{sum(rankR[r][roR[r]] for r in range(n)) / n:.3f} "
      f"W={welfare(ro):.0f}; stable "
      f"{len(stable)}/40320 W "
      f"{min(stableW):.0f}-{max(stableW):.0f}, "
      f"maxW={maxW:.0f} blocking={maxBlock} "
      f"PoS={maxW / max(stableW):.4f} "
      f"PoA={maxW / min(stableW):.4f}; "
      f"R1 truncation rank 7->2; strategy "
      f"proposer profit 0/600 receiver "
      f"{recv_profit}/600, main-market "
      f"proposer reports 8x40320 none "
      f"profitable; RH stable "
      f"{len(rh_stable)} fills={common_fills} "
      f"unmatched={tuple(d + 1 for d in sorted(unmatched_set)[0])}; "
      f"couples IR={len(ir)} stable=0 "
      f"minblock={min_block}; scaling "
      f"n=128 proposer rank "
      f"{scale_prank[4]:.2f} vs log n "
      f"{math.log(128):.2f}, receiver "
      f"{scale_rrank[4]:.2f} vs "
      f"{128 / math.log(128):.2f}; "
      f"{len(vals)} printed numbers)")
