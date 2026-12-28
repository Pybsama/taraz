#!/usr/bin/env python3
"""Independent witness for berthalloc.m (discrete
berth allocation: eight vessels, three berths
with length limits and quay-crane counts, seeded
arrivals, due times and cost rates; exact
Pareto-frontier DP per berth plus partition DP
in the script, three dispatching heuristics,
fourth-berth and extra-crane pricing, berth
bans, break-even thresholds; synthetic seeded
instance).

Parameters are parsed out of berthalloc.m and
cross-checked against the constants below.  Every
printed value is recomputed or certified by
routes different from the script's:

  * exact optima for every configuration (base,
    fourth berth, one extra crane per berth,
    each berth banned) by brute-force
    enumeration: for each berth and each vessel
    subset every permutation is priced directly,
    and the assignment of vessels to berths is
    enumerated outright -- where the script runs
    frontier DP and a partition DP;
  * the base and fourth-berth optima again by a
    mixed-integer program (scipy/HiGHS):
    assignment binaries x[i,b], start times
    s[i], late times, and pairwise sequencing
    binaries y[i,j] with big-M disjunctive rows
    per berth, length limits as fixed zeros;
  * an LP relaxation of that MILP bounds the
    base optimum from below;
  * the printed optimal and heuristic sequences
    are certified directly: they partition the
    vessels, respect berth lengths, and their
    recomputed starts, completions and waiting /
    handling / tardiness split equal the printed
    values, and the optimal sequence's cost
    equals both the brute-force and the MILP
    optimum, so it is optimal regardless of
    tie-breaking;
  * heuristics are also recomputed here with the
    script's stated tie rules and matched order
    for order and sequence for sequence;
  * the largest Pareto frontier is recomputed
    with an independent dominance implementation
    and matched, certifying the script's slot
    cap did not bind;
  * the seeded instance is regenerated from the
    Park-Miller recurrence stated in the header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint
from scipy.optimize import milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "berthalloc.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def scalar(name):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found")
    return float(m_.group(1))


NV = int(scalar("nv"))
NB = int(scalar("nb"))
RATE = scalar("rate")
SEED = int(scalar("seed"))
check((NV, NB, RATE, SEED) == (8, 3, 25.0, 20262078),
      "header constants drifted")
BLEN = [280, 330, 380]
CRANES = [3, 4, 4]
check("blen = [280 330 380];" in SRC, "blen drifted")
check("cranes = [3 4 4];" in SRC, "cranes drifted")

# --- regenerate the seeded instance --------------
state = SEED


def draw():
    global state
    state = (48271 * state) % 2147483647
    return state / 2147483647


VLEN, MOVES, ARR, DUE, W, PI = [], [], [], [], [], []
for _i in range(NV):
    VLEN.append(160 + 10 * math.floor(21 * draw()))
    MOVES.append(350 + 50 * math.floor(17 * draw()))
    ARR.append(3 * math.floor(13 * draw()))
    w = 400 + 200 * math.floor(9 * draw())
    mult = 1.5 + 0.5 * math.floor(4 * draw())
    slack = 6 + 4 * math.floor(6 * draw())
    W.append(w)
    PI.append(mult * w)
    DUE.append(ARR[-1] + MOVES[-1] / 100 + slack)


def pmat(blen, cranes):
    return [[MOVES[i] / (RATE * cranes[b])
             if VLEN[i] <= blen[b] else None
             for b in range(len(blen))]
            for i in range(NV)]


P = pmat(BLEN, CRANES)


def price_seqs(blen, cranes, seqs):
    """Total, waiting, handling, tardiness and
    per-vessel (berth, start, completion)."""
    p = pmat(blen, cranes)
    wait = hand = tard = 0.0
    info = [None] * NV
    for b, seq in enumerate(seqs):
        t = 0.0
        for i in seq:
            s = max(t, ARR[i])
            c = s + p[i][b]
            wait += W[i] * (s - ARR[i])
            hand += W[i] * p[i][b]
            tard += PI[i] * max(0.0, c - DUE[i])
            info[i] = (b, s, c)
            t = c
    return wait + hand + tard, wait, hand, tard, info


# --- brute-force optimum -------------------------
def brute_opt(blen, cranes):
    """Enumerate every permutation of every
    subset at every berth, then every assignment
    of vessels to berths.  None if infeasible."""
    nb = len(blen)
    p = pmat(blen, cranes)
    best = []
    for b in range(nb):
        bb = [None] * (1 << NV)
        bb[0] = 0.0
        for mask in range(1, 1 << NV):
            idx = [i for i in range(NV) if mask >> i & 1]
            if any(p[i][b] is None for i in idx):
                continue
            bb[mask] = min(
                price_seqs(blen, cranes,
                           [perm] + [()] * (nb - 1))[0]
                if b == 0 else
                _seq_cost(p, b, perm)
                for perm in itertools.permutations(idx))
        best.append(bb)
    opt = None
    for asn in itertools.product(range(nb), repeat=NV):
        masks = [0] * nb
        for i, b in enumerate(asn):
            masks[b] |= 1 << i
        if any(best[b][masks[b]] is None
               for b in range(nb)):
            continue
        tot = sum(best[b][masks[b]] for b in range(nb))
        if opt is None or tot < opt:
            opt = tot
    return opt


def _seq_cost(p, b, seq):
    t = 0.0
    cost = 0.0
    for i in seq:
        s = max(t, ARR[i])
        c = s + p[i][b]
        cost += W[i] * (c - ARR[i]) \
            + PI[i] * max(0.0, c - DUE[i])
        t = c
    return cost


OPT = brute_opt(BLEN, CRANES)
check(OPT is not None, "base brute force infeasible")
OPT4 = brute_opt(BLEN + [330], CRANES + [4])
CRANE_OPT = []
for k in range(NB):
    cq = list(CRANES)
    cq[k] += 1
    CRANE_OPT.append(brute_opt(BLEN, cq))
BAN_OPT = []
for k in range(NB):
    BAN_OPT.append(brute_opt(
        [BLEN[b] for b in range(NB) if b != k],
        [CRANES[b] for b in range(NB) if b != k]))

# --- MILP optimum --------------------------------
def solve_milp(blen, cranes, relax=False):
    nb = len(blen)
    p = pmat(blen, cranes)
    pairs = [(i, j) for i in range(NV)
             for j in range(i + 1, NV)]
    nx = NV * nb
    ns, nl, ny = nx, nx + NV, nx + 2 * NV
    nvar = ny + len(pairs)
    yi = {pr: k for k, pr in enumerate(pairs)}
    big_m = 130.0
    c = np.zeros(nvar)
    for i in range(NV):
        for b in range(nb):
            if p[i][b] is not None:
                c[i * nb + b] = W[i] * p[i][b]
        c[ns + i] = W[i]
        c[nl + i] = PI[i]
    const = -sum(W[i] * ARR[i] for i in range(NV))
    rows, lo, hi = [], [], []

    def add(coefs, l_, h_):
        row = np.zeros(nvar)
        for idx, val in coefs:
            row[idx] += val
        rows.append(row)
        lo.append(l_)
        hi.append(h_)

    for i in range(NV):
        add([(i * nb + b, 1.0) for b in range(nb)],
            1.0, 1.0)
        add([(nl + i, 1.0), (ns + i, -1.0)]
            + [(i * nb + b, -(p[i][b] or 0.0))
               for b in range(nb)],
            -DUE[i], np.inf)
    for (i, j) in pairs:
        for b in range(nb):
            if p[i][b] is None or p[j][b] is None:
                continue
            # s_j >= s_i + p_i - M(3-xi-xj-y)
            add([(ns + j, 1.0), (ns + i, -1.0),
                 (i * nb + b, -big_m),
                 (j * nb + b, -big_m),
                 (ny + yi[(i, j)], -big_m)],
                p[i][b] - 3 * big_m, np.inf)
            # s_i >= s_j + p_j - M(2-xi-xj+y)
            add([(ns + i, 1.0), (ns + j, -1.0),
                 (i * nb + b, -big_m),
                 (j * nb + b, -big_m),
                 (ny + yi[(i, j)], big_m)],
                p[j][b] - 2 * big_m, np.inf)
    lbv = np.zeros(nvar)
    ubv = np.ones(nvar)
    for i in range(NV):
        for b in range(nb):
            if p[i][b] is None:
                ubv[i * nb + b] = 0.0
        lbv[ns + i] = ARR[i]
        ubv[ns + i] = big_m
        ubv[nl + i] = big_m
    integrality = np.zeros(nvar)
    if not relax:
        integrality[:nx] = 1
        integrality[ny:] = 1
    res = milp(c, integrality=integrality,
               bounds=Bounds(lbv, ubv),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)))
    if res.x is None:
        return None
    return float(res.fun) + const


MILP_OPT = solve_milp(BLEN, CRANES)
check(MILP_OPT is not None
      and abs(MILP_OPT - OPT) <= 1e-6 * OPT,
      f"MILP {MILP_OPT} != brute force {OPT}")
MILP_OPT4 = solve_milp(BLEN + [330], CRANES + [4])
check(MILP_OPT4 is not None
      and abs(MILP_OPT4 - OPT4) <= 1e-6 * OPT4,
      f"MILP 4-berth {MILP_OPT4} != brute {OPT4}")
LP_BOUND = solve_milp(BLEN, CRANES, relax=True)
check(LP_BOUND is not None and LP_BOUND <= OPT + 1e-6,
      "LP bound above optimum")

# --- largest Pareto frontier, recomputed ---------
def max_frontier():
    worst = 1
    for b in range(NB):
        front = [[] for _ in range(1 << NV)]
        front[0] = [(0.0, 0.0)]
        for mask in range(1 << NV):
            for (t, c0) in front[mask]:
                for j in range(NV):
                    if mask >> j & 1 or P[j][b] is None:
                        continue
                    s = max(t, ARR[j])
                    comp = s + P[j][b]
                    nc = c0 + W[j] * (comp - ARR[j]) \
                        + PI[j] * max(0.0, comp - DUE[j])
                    nm = mask | (1 << j)
                    if any(t2 <= comp and c2 <= nc
                           for (t2, c2) in front[nm]):
                        continue
                    front[nm] = [
                        e for e in front[nm]
                        if not (comp <= e[0]
                                and nc <= e[1])]
                    front[nm].append((comp, nc))
                    worst = max(worst, len(front[nm]))
    return worst


MAXFRONT = max_frontier()

# --- heuristics recomputed -----------------------
def decode(order, mode):
    avail = [0.0] * NB
    seqs = [[] for _ in range(NB)]
    for i in order:
        cand = []
        for b in range(NB):
            if P[i][b] is None:
                continue
            s = max(avail[b], ARR[i])
            comp = s + P[i][b]
            key = comp if mode == 1 else \
                W[i] * (comp - ARR[i]) \
                + PI[i] * max(0.0, comp - DUE[i])
            cand.append((key, b, comp))
        _key, b, comp = min(cand)
        seqs[b].append(i)
        avail[b] = comp
    return [tuple(s) for s in seqs]


ORDER1 = sorted(range(NV), key=lambda i: (ARR[i], i))
PBAR = [MOVES[i] / (RATE * 4) for i in range(NV)]
PAVG = sum(PBAR) / NV
ATC = [(W[i] / PBAR[i])
       * math.exp(-max(DUE[i] - PBAR[i] - ARR[i], 0.0)
                  / (2 * PAVG))
       for i in range(NV)]
ORDER2 = sorted(range(NV), key=lambda i: (-ATC[i], i))
ORDER3 = list(ORDER2)
while True:
    cur = price_seqs(BLEN, CRANES,
                     decode(ORDER3, 2))[0]
    best = (cur, None)
    for a in range(NV):
        for b in range(a + 1, NV):
            cand = list(ORDER3)
            cand[a], cand[b] = cand[b], cand[a]
            val = price_seqs(BLEN, CRANES,
                             decode(cand, 2))[0]
            if val < best[0]:
                best = (val, cand)
    if best[1] is None:
        break
    ORDER3 = best[1]
HEUR = [(ORDER1, decode(ORDER1, 1)),
        (ORDER2, decode(ORDER2, 2)),
        (ORDER3, decode(ORDER3, 2))]

# --- run the script ------------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "berthalloc.m")],
    capture_output=True, text=True, cwd=ROOT)
check(proc.returncode == 0,
      f"taraz exit {proc.returncode}: "
      f"{proc.stderr[-500:]}")
printed = [float(tok) for tok in proc.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) else None
    pos += 1
    ok = got is not None and abs(got - want) \
        <= 1e-9 + 1e-6 * abs(want)
    check(ok, f"{label}: printed {got}, want {want}")


def take_seqs(label, nb=NB, blen=None):
    """Read count+sequence per berth; certify the
    partition and berth lengths; return seqs."""
    global pos
    blen = BLEN if blen is None else blen
    seqs = []
    for b in range(nb):
        cnt = int(round(printed[pos])) \
            if pos < len(printed) else -1
        pos += 1
        seq = []
        for _k in range(cnt):
            seq.append(int(round(printed[pos])) - 1
                       if pos < len(printed) else -1)
            pos += 1
        seqs.append(tuple(seq))
    flat = [i for seq in seqs for i in seq]
    check(sorted(flat) == list(range(NV)),
          f"{label}: sequences do not partition "
          f"vessels: {seqs}")
    check(all(VLEN[i] <= blen[b]
              for b, seq in enumerate(seqs)
              for i in seq),
          f"{label}: vessel too long for its berth")
    return seqs


def take_block(label, want_order=None,
               want_seqs=None):
    """total, waiting, handling, tardiness,
    [gap % and order for heuristics], sequences.
    The optimum block passes want_order=None and
    is handled by the caller for its extra
    fields, so this is heuristics only."""
    global pos
    tot_p, wait_p, hand_p, tard_p = printed[pos:pos + 4]
    pos += 4
    seqs_want = want_seqs
    tot, wait, hand, tard, _info = price_seqs(
        BLEN, CRANES, seqs_want)
    take(100 * (tot - OPT) / OPT, f"{label} gap %")
    for i in want_order:
        take(i + 1, f"{label} order")
    seqs = take_seqs(label)
    check(seqs == [tuple(s) for s in seqs_want],
          f"{label}: printed sequences {seqs} != "
          f"recomputed {seqs_want}")
    for got, want, nm in [(tot_p, tot, "total"),
                          (wait_p, wait, "waiting"),
                          (hand_p, hand, "handling"),
                          (tard_p, tard, "tardiness")]:
        check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
              f"{label}: printed {nm} {got} != {want}")
    return tot


# Header and instance.
for want, label in [(NV, "nv"), (NB, "nb"),
                    (RATE, "rate"), (SEED, "seed")]:
    take(want, label)
for b in range(NB):
    take(BLEN[b], f"berth {b + 1} length")
    take(CRANES[b], f"berth {b + 1} cranes")
for i in range(NV):
    take(VLEN[i], f"vessel {i + 1} length")
    take(MOVES[i], f"vessel {i + 1} moves")
    take(ARR[i], f"vessel {i + 1} arrival")
    take(DUE[i], f"vessel {i + 1} due")
    take(W[i], f"vessel {i + 1} w")
    take(PI[i], f"vessel {i + 1} pi")
for i in range(NV):
    for b in range(NB):
        take(-1 if P[i][b] is None else P[i][b],
             f"p {i + 1},{b + 1}")

# Optimum block.
otot_p, owait_p, ohand_p, otard_p = printed[pos:pos + 4]
pos += 4
take(MAXFRONT, "largest frontier")
opt_seqs = take_seqs("optimum")
otot, owait, ohand, otard, oinfo = price_seqs(
    BLEN, CRANES, opt_seqs)
for got, want, nm in [(otot_p, otot, "total"),
                      (owait_p, owait, "waiting"),
                      (ohand_p, ohand, "handling"),
                      (otard_p, otard, "tardiness")]:
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"optimum: printed {nm} {got} != {want}")
check(abs(otot - OPT) <= 1e-6 * OPT,
      f"printed optimum {otot} != brute force {OPT}")
check(abs(otot - MILP_OPT) <= 1e-6 * OPT,
      f"printed optimum {otot} != MILP {MILP_OPT}")
for i in range(NV):
    take(oinfo[i][0] + 1, f"vessel {i + 1} berth")
    take(oinfo[i][1], f"vessel {i + 1} start")
    take(oinfo[i][2], f"vessel {i + 1} completion")

# Heuristics.
heur_costs = []
for h, (order, seqs) in enumerate(HEUR, start=1):
    heur_costs.append(take_block(f"H{h}", order, seqs))

# Fourth berth.
take(330, "fourth berth length")
take(4, "fourth berth cranes")
take(OPT4, "fourth berth total")
take(OPT - OPT4, "fourth berth saving")
take(100 * (OPT - OPT4) / OPT, "fourth berth saving %")

# One extra crane per berth.
for k in range(NB):
    take(k + 1, f"crane berth {k + 1}")
    take(CRANE_OPT[k], f"crane {k + 1} total")
    take(OPT - CRANE_OPT[k], f"crane {k + 1} saving")
    take(100 * (OPT - CRANE_OPT[k]) / OPT,
         f"crane {k + 1} saving %")

# Berth bans.
for k in range(NB):
    take(k + 1, f"ban berth {k + 1}")
    if BAN_OPT[k] is None:
        take(-1, f"ban {k + 1} infeasible")
        take(-1, f"ban {k + 1} increase")
        take(-1, f"ban {k + 1} increase %")
    else:
        take(BAN_OPT[k], f"ban {k + 1} total")
        take(BAN_OPT[k] - OPT, f"ban {k + 1} increase")
        take(100 * (BAN_OPT[k] - OPT) / OPT,
             f"ban {k + 1} increase %")

# Break-even thresholds.
take(OPT - OPT4, "berth break-even threshold")
take(OPT, "fourth-berth total plus threshold")
saves = [OPT - CRANE_OPT[k] for k in range(NB)]
take(max(saves), "crane hire threshold")
take(saves.index(max(saves)) + 1,
     "berth where crane pays most")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum {OPT:.4f} (waiting {owait:.4f}, "
      f"handling {ohand:.4f}, tardiness "
      f"{otard:.4f}); sequences "
      f"{[[i + 1 for i in s] for s in opt_seqs]}; "
      f"MILP {MILP_OPT:.4f}, LP bound "
      f"{LP_BOUND:.4f} (gap {OPT - LP_BOUND:.4f}, "
      f"{100 * (OPT - LP_BOUND) / OPT:.2f}%).")
for h, cst in enumerate(heur_costs, start=1):
    print(f"H{h} {cst:.4f} "
          f"(gap {100 * (cst - OPT) / OPT:.2f}%).")
print(f"fourth berth {OPT4:.4f} "
      f"(saving {OPT - OPT4:.4f}, "
      f"{100 * (OPT - OPT4) / OPT:.2f}%); "
      f"crane savings {[round(s, 4) for s in saves]}.")
for k in range(NB):
    print(f"ban berth {k + 1}: "
          + ("infeasible" if BAN_OPT[k] is None else
             f"{BAN_OPT[k]:.4f} "
             f"(+{100 * (BAN_OPT[k] - OPT) / OPT:.2f}%)")
          + ".")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
