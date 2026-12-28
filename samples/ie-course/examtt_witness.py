#!/usr/bin/env python3
"""Independent witness for examtt.m (exam
timetabling: 18 exams, 63 conflicts, seat
capacity 500 per slot; exact optimum by
backtracking in the script, six greedy
heuristics, peak-load refinement, capacity /
enrollment / drop-one / added-conflict
sensitivity; synthetic instance).

The instance (enrollments and conflict edge
list) is parsed out of examtt.m and
cross-checked against the constants below.
Every printed value is recomputed or
certified by routes different from the
script's:

  * feasibility and optima by integer linear
    programming (scipy.optimize.milp):
    x[i,c] binary, each exam in one slot, no
    conflicting pair sharing a slot, slot
    loads at most the cap.  Every printed
    "feasible" flag, optimum, sensitivity
    optimum and added-conflict verdict is
    re-decided this way -- in particular the
    k = 4 infeasibility that makes 5 the
    optimum although both printed lower
    bounds read 4, and the peak-load optimum
    by an ILP minimising the peak directly;
  * the clique bound and the heaviest
    independent set by brute-force subset
    enumeration, where the script branches;
    the printed clique / independent set are
    certified as such and of the optimal
    size / weight (ties need not match);
  * every printed colouring is certified
    directly: conflicting exams in distinct
    slots, loads recomputed and within cap;
  * the count of optimal timetables by
    set-partition generation in natural exam
    order (each exam joins an existing
    feasible block or opens a new one),
    where the script counts in degree order
    under its symmetry rule;
  * heuristics re-run from their definitions;
  * search node counts are algorithm-defined,
    so they are recounted by implementing the
    documented placement order, slot order
    and one-empty-slot rule exactly; the
    feasibility verdict each count accompanies
    is certified independently by the ILP.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g) or, for sets
and colourings with ties, certified as
above.  Each comparison and each certificate
counts as one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            milp)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "examtt.m"),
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


def vector(name):
    m_ = re.search(rf"^{name} = \[(.*?)\];", SRC,
                   re.M | re.S)
    check(m_ is not None, f"{name} not found")
    return [float(t) for t in
            m_.group(1).replace("...", " ")
            .replace(",", " ").split()]


N = int(scalar("n"))
CAP = scalar("cap")
ENR = [int(v) for v in vector("enr")]
EU = [int(v) - 1 for v in vector("eu")]
EV = [int(v) - 1 for v in vector("ev")]
check((N, CAP) == (18, 500), "header drifted")
check(ENR == [80, 140, 50, 80, 40, 180, 50, 160,
              110, 110, 110, 170, 120, 80, 70, 120,
              180, 120], "enrollments drifted")
check(len(EU) == len(EV) == 63, "edge count drifted")
EDGES = list(zip(EU, EV))
check(len(set(EDGES)) == 63
      and all(i < j for i, j in EDGES),
      "edges not distinct i<j pairs")
ADJ = [set() for _ in range(N)]
for i, j in EDGES:
    ADJ[i].add(j)
    ADJ[j].add(i)
DEG = [len(a) for a in ADJ]
TOTAL = sum(ENR)

# --- ILP feasibility ---------------------------
_ilp_cache = {}


def ilp_feasible(adj, enr, cap, k):
    """Decide k-slot feasibility by ILP."""
    m = len(enr)
    key = (tuple(tuple(sorted(a)) for a in adj),
           tuple(enr), cap, k)
    if key in _ilp_cache:
        return _ilp_cache[key]
    rows, lo, hi = [], [], []

    def add(coefs, low, high):
        row = np.zeros(m * k)
        for idx, val in coefs:
            row[idx] = val
        rows.append(row)
        lo.append(low)
        hi.append(high)

    for v in range(m):
        add([(v * k + c, 1) for c in range(k)], 1, 1)
    for v in range(m):
        for u in adj[v]:
            if u > v:
                for c in range(k):
                    add([(v * k + c, 1),
                         (u * k + c, 1)],
                        -np.inf, 1)
    for c in range(k):
        add([(v * k + c, enr[v]) for v in range(m)],
            -np.inf, cap)
    res = milp(c=np.zeros(m * k),
               integrality=np.ones(m * k),
               bounds=Bounds(0, 1),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)))
    out = bool(res.success)
    _ilp_cache[key] = out
    return out


def ilp_optimum(adj, enr, cap, start=1):
    k = start
    while not ilp_feasible(adj, enr, cap, k):
        k += 1
    return k


def ilp_peak(adj, enr, k):
    """Minimise the peak slot load over k slots."""
    m = len(enr)
    nvar = m * k + 1  # last variable: peak
    rows, lo, hi = [], [], []

    def add(coefs, low, high):
        row = np.zeros(nvar)
        for idx, val in coefs:
            row[idx] = val
        rows.append(row)
        lo.append(low)
        hi.append(high)

    for v in range(m):
        add([(v * k + c, 1) for c in range(k)], 1, 1)
    for v in range(m):
        for u in adj[v]:
            if u > v:
                for c in range(k):
                    add([(v * k + c, 1),
                         (u * k + c, 1)],
                        -np.inf, 1)
    for c in range(k):
        add([(v * k + c, enr[v]) for v in range(m)]
            + [(m * k, -1)], -np.inf, 0)
    obj = np.zeros(nvar)
    obj[-1] = 1
    integ = np.ones(nvar)
    integ[-1] = 0
    res = milp(c=obj, integrality=integ,
               bounds=Bounds(0, np.inf),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)))
    check(res.success, "peak ILP failed")
    return res.fun


# --- brute-force bounds ------------------------
OMEGA = 0
for r in range(N, 0, -1):
    if any(all(c[j] in ADJ[c[i]]
               for i in range(r)
               for j in range(i + 1, r))
           for c in itertools.combinations(range(N), r)):
        OMEGA = r
        break
MWISW = 0
for mask in range(1 << N):
    members = [i for i in range(N) if mask >> i & 1]
    if all(members[j] not in ADJ[members[i]]
           for i in range(len(members))
           for j in range(i + 1, len(members))):
        MWISW = max(MWISW,
                    sum(ENR[i] for i in members))
SEATLB = math.ceil(TOTAL / CAP)
LB = max(OMEGA, SEATLB)
OPTK = ilp_optimum(ADJ, ENR, CAP, LB)
CHROMATIC = ilp_optimum(ADJ, ENR, TOTAL, OMEGA)
PEAKOPT = ilp_peak(ADJ, ENR, OPTK)

# --- documented backtracking, for node counts --
ORDER = sorted(range(N), key=lambda v: (-DEG[v], v))


def bt_nodes(adj, enr, cap, k, order):
    m = len(enr)
    col = [0] * m
    load = [0] * (k + 1)
    nodes = [0]

    def rec(t):
        nodes[0] += 1
        if t == m:
            return True
        v = order[t]
        tried_empty = False
        for c in range(1, k + 1):
            if load[c] + enr[v] > cap:
                continue
            if load[c] == 0:
                if tried_empty:
                    continue
                tried_empty = True
            if any(col[u] == c and u in adj[v]
                   for u in range(m)):
                continue
            col[v] = c
            load[c] += enr[v]
            if rec(t + 1):
                return True
            col[v] = 0
            load[c] -= enr[v]
        return False

    ok = rec(0)
    return ok, list(col), nodes[0]


# --- timetable count by partition generation ---
def count_partitions(k):
    blocks = []  # [members set, load]
    count = [0]

    def rec(v):
        if v == N:
            if len(blocks) == k:
                count[0] += 1
            return
        for b in blocks:
            if (not (ADJ[v] & b[0])
                    and b[1] + ENR[v] <= CAP):
                b[0].add(v)
                b[1] += ENR[v]
                rec(v + 1)
                b[0].remove(v)
                b[1] -= ENR[v]
        if len(blocks) < k:
            blocks.append([{v}, ENR[v]])
            rec(v + 1)
            blocks.pop()

    rec(0)
    return count[0]


COUNT_OPT = count_partitions(OPTK)
COUNT_BELOW = count_partitions(OPTK - 1)

# --- heuristics from their definitions ---------
def greedy(order):
    col = [0] * N
    load = {}
    for v in order:
        used = {col[u] for u in ADJ[v] if col[u]}
        c = 1
        while c in used or load.get(c, 0) + ENR[v] > CAP:
            c += 1
        col[v] = c
        load[c] = load.get(c, 0) + ENR[v]
    return col


def dsatur():
    col = [0] * N
    load = {}
    for _ in range(N):
        cand = [v for v in range(N) if not col[v]]
        v = max(cand, key=lambda v: (
            len({col[u] for u in ADJ[v] if col[u]}),
            DEG[v], -v))
        used = {col[u] for u in ADJ[v] if col[u]}
        c = 1
        while c in used or load.get(c, 0) + ENR[v] > CAP:
            c += 1
        col[v] = c
        load[c] = load.get(c, 0) + ENR[v]
    return col


HEUR = [greedy(list(range(N))),
        greedy(ORDER),
        greedy(sorted(range(N),
                      key=lambda v: (-ENR[v], v))),
        greedy(sorted(range(N),
                      key=lambda v: (DEG[v], v))),
        greedy(sorted(range(N),
                      key=lambda v: (-DEG[v] / ENR[v], v))),
        dsatur()]

# --- run the script ----------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "examtt.m")],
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
    return got


def take_raw(label):
    global pos
    got = printed[pos] if pos < len(printed) else None
    pos += 1
    check(got is not None, f"{label}: missing")
    return got


def loads_of(col, width=7):
    loads = [0] * width
    for v, c in enumerate(col):
        loads[int(c) - 1] += ENR[v]
    return loads


def certify_colouring(col, cap, label):
    """Conflicts separated, loads within cap."""
    check(all(1 <= c <= 7 for c in col),
          f"{label}: slot out of range {col}")
    check(all(col[i] != col[j] for i, j in EDGES),
          f"{label}: conflicting exams share a slot")
    loads = loads_of(col)
    check(max(loads) <= cap,
          f"{label}: load {max(loads)} over {cap}")
    check(sum(loads) == TOTAL,
          f"{label}: loads sum {sum(loads)}")
    return loads


# Header, instance, derived.
take(N, "n")
take(CAP, "cap")
take(len(EDGES), "edge count")
take(TOTAL, "total enrollment")
for i in range(N):
    take(ENR[i], f"enr {i + 1}")
for i in range(N):
    take(DEG[i], f"deg {i + 1}")
for i in range(N):
    for j in range(N):
        take(1 if j in ADJ[i] else 0,
             f"adj {i + 1},{j + 1}")
take(2 * len(EDGES) / (N * (N - 1)), "density")
take(sum(DEG) / N, "mean degree")
take(max(DEG), "max degree")
take(min(DEG), "min degree")

# Bounds; printed sets certified, ties allowed.
take(OMEGA, "clique size")
clique = [int(take_raw("clique member"))
          for _ in range(6)]
members = [c - 1 for c in clique if c > 0]
check(len(members) == OMEGA,
      f"printed clique size {len(members)}")
check(all(members[j] in ADJ[members[i]]
          for i in range(len(members))
          for j in range(i + 1, len(members))),
      "printed clique is not a clique")
take(SEATLB, "seat bound")
take(LB, "combined bound")
take(MWISW, "heaviest independent set weight")
mwis_size = int(take_raw("mwis size"))
mwis = [int(take_raw("mwis member"))
        for _ in range(8)]
check(mwis_size == len([c for c in mwis if c > 0]),
      "mwis size does not match members")
mmembers = [c - 1 for c in mwis if c > 0]
check(all(mmembers[j] not in ADJ[mmembers[i]]
          for i in range(len(mmembers))
          for j in range(i + 1, len(mmembers))),
      "printed independent set is not independent")
check(sum(ENR[i] for i in mmembers) == MWISW,
      "printed independent set weight mismatch")
check(MWISW > CAP,
      "heaviest independent set should exceed cap")

# No-capacity colouring.
take(CHROMATIC, "chromatic number")
check(not ilp_feasible(ADJ, ENR, TOTAL, CHROMATIC - 1),
      "ILP: chromatic-1 should be infeasible")
_ok, _col, nodes = bt_nodes(ADJ, ENR, 1e9,
                            CHROMATIC, ORDER)
take(nodes, "no-cap search nodes")
col = [take_raw("no-cap colouring") for _ in range(N)]
loads = certify_colouring(col, TOTAL, "no-cap")
check(max(col) == CHROMATIC,
      "no-cap colouring uses wrong slot count")
for i in range(7):
    take(loads[i], f"no-cap load {i + 1}")

# Capacitated optimum: per-k trials, then optimum.
k = LB
while True:
    feas = ilp_feasible(ADJ, ENR, CAP, k)
    _ok, _col, nodes = bt_nodes(ADJ, ENR, CAP, k, ORDER)
    take(k, f"trial k={k}")
    take(1 if feas else 0, f"trial k={k} feasible")
    take(nodes, f"trial k={k} nodes")
    if feas:
        break
    k += 1
check(k == OPTK, "trial loop did not end at optimum")
take(OPTK, "optimum k")
check(OPTK > LB,
      "optimum should exceed both lower bounds")
col = [take_raw("optimum colouring") for _ in range(N)]
loads = certify_colouring(col, CAP, "optimum")
check(max(col) == OPTK, "optimum colouring slot count")
for i in range(7):
    take(loads[i], f"optimum load {i + 1}")
take(max(loads), "optimum peak")
take(sum(x * x for x in loads), "optimum sumsq")
take(TOTAL / (OPTK * CAP), "seat utilisation")
for i in range(7):
    take(CAP - loads[i] if i < OPTK else 0,
         f"slack {i + 1}")

# Peak refinement sweep and optimum.
pstart = math.ceil(TOTAL / OPTK / 10) * 10
for P in range(pstart, int(CAP) + 1, 10):
    feas = ilp_feasible(ADJ, ENR, P, OPTK)
    _ok, _col, nodes = bt_nodes(ADJ, ENR, P, OPTK, ORDER)
    take(P, f"peak cap {P}")
    take(1 if feas else 0, f"peak cap {P} feasible")
    take(nodes, f"peak cap {P} nodes")
take(PEAKOPT, "peak optimum")
col = [take_raw("peak colouring") for _ in range(N)]
loads = certify_colouring(col, PEAKOPT, "peak")
check(max(col) == OPTK, "peak colouring slot count")
check(max(loads) == PEAKOPT, "peak colouring peak")
for i in range(7):
    take(loads[i], f"peak load {i + 1}")
take(sum(x * x for x in loads), "peak sumsq")

# Exact timetable counts.
take(COUNT_OPT, "optimal timetable count")
take(COUNT_BELOW, "below-optimum timetable count")
check(COUNT_BELOW == 0, "count below optimum nonzero")

# Heuristics: exact colourings from definitions.
heur_k = []
for h, hcol in enumerate(HEUR, start=1):
    hk = max(hcol)
    heur_k.append(hk)
    hloads = loads_of(hcol)
    take(hk, f"H{h} slots")
    take(hk - OPTK, f"H{h} gap slots")
    take(100 * (hk - OPTK) / OPTK, f"H{h} gap %")
    take(max(hloads), f"H{h} peak")
    for i in range(N):
        take(hcol[i], f"H{h} colouring {i + 1}")
    for i in range(7):
        take(hloads[i], f"H{h} load {i + 1}")
    certify_colouring(hcol, CAP, f"H{h}")
check(heur_k == [6, 6, 6, 7, 6, 5],
      f"heuristic slots {heur_k}")

# Capacity sweep: ILP optimum each point; peak of
# the found timetable certified against the
# documented search's own colouring.
cap_sweep = []
for cval in (350, 400, 450, 500, 550, 600, 700, 800):
    slb = math.ceil(TOTAL / cval)
    kk = ilp_optimum(ADJ, ENR, cval, max(OMEGA, slb))
    tnodes = 0
    for trial in range(max(OMEGA, slb), kk + 1):
        _ok, ccol, nodes = bt_nodes(
            ADJ, ENR, cval, trial, ORDER)
        tnodes += nodes
    peak = max(loads_of(ccol))
    cap_sweep.append((cval, kk))
    take(cval, f"cap sweep {cval}")
    take(slb, f"cap sweep {cval} seat bound")
    take(kk, f"cap sweep {cval} optimum")
    take(tnodes, f"cap sweep {cval} nodes")
    take(peak, f"cap sweep {cval} peak")
    certify_colouring(ccol, cval, f"cap {cval}")

# Enrollment-growth sweep.
scale_sweep = []
for scale in (0.8, 0.9, 1.0, 1.1, 1.2):
    # Enrollments are multiples of 10 and the
    # scales are tenths, so every product is an
    # exact integer; compute it in rationals to
    # keep float error out of the rounding.
    frac = Fraction(str(scale))
    enr2 = []
    for x in ENR:
        prod = x * frac
        check(prod.denominator == 1,
              f"scale {scale} product not integer")
        enr2.append(int(prod))
    tot2 = sum(enr2)
    slb = math.ceil(tot2 / CAP)
    kk = ilp_optimum(ADJ, enr2, CAP, max(OMEGA, slb))
    scale_sweep.append((scale, kk))
    take(scale, f"scale {scale}")
    take(tot2, f"scale {scale} total")
    take(slb, f"scale {scale} seat bound")
    take(kk, f"scale {scale} optimum")

# Drop-one sweep.
drops = []
for r in range(N):
    keep = [i for i in range(N) if i != r]
    adj2 = [{keep.index(u) for u in ADJ[v] if u != r}
            for v in keep]
    enr2 = [ENR[v] for v in keep]
    kk = ilp_optimum(adj2, enr2, CAP, 1)
    drops.append(kk)
    take(r + 1, f"drop {r + 1}")
    take(kk, f"drop {r + 1} optimum")
    take(1 if kk < OPTK else 0, f"drop {r + 1} flag")

# Added-conflict robustness: every non-edge by ILP.
nonedges = [(i, j)
            for i, j in itertools.combinations(range(N), 2)
            if j not in ADJ[i]]
raising = 0
for i, j in nonedges:
    adj2 = [set(a) for a in ADJ]
    adj2[i].add(j)
    adj2[j].add(i)
    if not ilp_feasible(adj2, ENR, CAP, OPTK):
        raising += 1
take(len(nonedges), "non-edge count")
take(raising, "raising added conflicts")
take(len(nonedges) - raising, "harmless added conflicts")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"bounds clique={OMEGA} seat={SEATLB} "
      f"combined={LB}; chromatic(no cap)="
      f"{CHROMATIC}; optimum k={OPTK} "
      f"(ILP infeasible at {OPTK - 1}); "
      f"peak optimum {PEAKOPT:.0f}; "
      f"canonical optimal timetables "
      f"{COUNT_OPT}; heaviest independent set "
      f"{MWISW} > cap {CAP:.0f}.")
for h, hk in enumerate(heur_k, start=1):
    print(f"H{h} {hk} slots "
          f"(gap {hk - OPTK}, "
          f"{100 * (hk - OPTK) / OPTK:.1f}%).")
print("capacity sweep "
      + ", ".join(f"{c}:{kk}" for c, kk in cap_sweep)
      + ".")
print("enrollment sweep "
      + ", ".join(f"{s}:{kk}" for s, kk in scale_sweep)
      + ".")
print("drop-one optima "
      + ", ".join(f"{r + 1}:{kk}"
                  for r, kk in enumerate(drops))
      + ".")
print(f"added conflicts: {raising} of "
      f"{len(nonedges)} single non-edges raise "
      f"the optimum.")
print(f"printed numbers {len(printed)}.")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
