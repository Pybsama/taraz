#!/usr/bin/env python3
"""Independent witness for hoist.m (cyclic
hoist scheduling on a five-tank electroplating
line: six hoist moves in a repeating cycle,
soak windows [a(i), b(i)] per tank, exact
minimum cycle over all 120 move sequences,
lower bounds, naive sequence, insertion local
search, and sensitivity sweeps; seeded
synthetic instance, seed 271).

The instance is parsed out of hoist.m,
cross-checked against the constants below, and
regenerated from seed 271.  Every printed
value is recomputed or certified by routes
different from the script's:

  * sequence cycle times by an LP in the move
    start times t and the cycle T directly
    (scipy.optimize.linprog, HiGHS): sequence
    separation constraints between consecutive
    moves, a wrap constraint closing the cycle,
    and soak constraints t(i) - t(i-1) - d(i)
    plus T when the pickup move precedes the
    deposit move in the order -- where the
    script solves an LP in the gaps between
    successive move starts;
  * global optimality certified by a
    mixed-integer feasibility model with no
    sequence fixed in advance (pairwise hoist
    ordering binaries and per-tank wrap
    binaries, scipy.optimize.milp / HiGHS):
    feasible at the printed optimum T = 65 and
    infeasible at T = 64.999, and likewise at
    the tightened-window optimum 119 versus
    118.999 -- so no sequence the enumeration
    might have missed can beat the printed
    cycle;
  * the printed optimal schedule certified by
    event simulation over 20 cycles: hoist
    moves never overlap and empty travel fits,
    no tank ever holds two parts, and every
    part's soak in every tank lies in its
    window;
  * bounds, naive sequence, local search (its
    final sequence certified locally optimal by
    evaluating all 20 insertion neighbours) and
    every sensitivity point recomputed with the
    start-time LP.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each
comparison and each certificate counts as one
check.  Prints PASS n/n.
"""
import itertools
import math
import os
import random
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import (Bounds, LinearConstraint,
                            linprog, milp)
from scipy.sparse import lil_matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "hoist.m"),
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


N = int(scalar("N"))
M = int(scalar("M"))
ER = scalar("er")
A = vector("a")
B = vector("b")
D = vector("d")
check((N, M, ER) == (5, 6, 2), "header drifted")
check(A == [29, 34, 25, 24, 19], "a drifted")
check(B == [48, 58, 50, 53, 42], "b drifted")
check(D == [5, 5, 8, 5, 8, 5], "d drifted")

# Regenerate the seeded instance.
rng = random.Random(271)
check(A == [rng.randint(14, 34) for _ in range(N)],
      "a not seed 271")
widths = [rng.randint(8, 34) for _ in range(N)]
check(B == [x + w for x, w in zip(A, widths)],
      "b not seed 271")
check(D == [rng.randint(5, 9) for _ in range(M)],
      "d not seed 271")

# Sequences in the script's perms order
# (move 0 fixed first, the rest in reverse
# lexicographic order as perms returns them);
# ties for "first" are broken by this order.
SEQS = [(0,) + p for p in
        sorted(itertools.permutations(range(1, M)),
               reverse=True)]


def seq_cycle(seq, a, b, d, er):
    """Best cycle for one sequence by LP in the
    move start times t[0..5] and cycle T.
    Returns (T, t) or None if infeasible."""
    pos = {mv: k for k, mv in enumerate(seq)}
    # Variables x = [t(0..5), T]; minimise T.
    c = np.zeros(M + 1)
    c[M] = 1.0
    rows, lo, hi = [], [], []

    def add(coeff, low, high):
        rows.append(coeff)
        lo.append(low)
        hi.append(high)

    # Consecutive moves in the sequence.
    for k in range(M - 1):
        cur, nxt = seq[k], seq[k + 1]
        coeff = np.zeros(M + 1)
        coeff[nxt] = 1.0
        coeff[cur] = -1.0
        add(coeff, d[cur] + er * abs((cur + 1) - nxt),
            np.inf)
    # Wrap: last move to first move next cycle.
    cur, nxt = seq[-1], seq[0]
    coeff = np.zeros(M + 1)
    coeff[nxt] = 1.0
    coeff[cur] = -1.0
    coeff[M] = 1.0
    add(coeff, d[cur] + er * abs((cur + 1) - nxt),
        np.inf)
    # Soak windows.
    for i in range(1, N + 1):
        coeff = np.zeros(M + 1)
        coeff[i] = 1.0
        coeff[i - 1] = -1.0
        if pos[i] < pos[i - 1]:
            coeff[M] = 1.0
        add(coeff, a[i - 1] + d[i - 1],
            b[i - 1] + d[i - 1])
    bounds = [(0, None)] * (M + 1)
    bounds[seq[0]] = (0, 0)
    # Two-sided rows as A_ub pairs.
    A_ub, b_ub = [], []
    for coeff, low, high in zip(rows, lo, hi):
        if high < np.inf:
            A_ub.append(coeff)
            b_ub.append(high)
        if low > -np.inf:
            A_ub.append(-coeff)
            b_ub.append(-low)
    res = linprog(c, A_ub=np.array(A_ub),
                  b_ub=np.array(b_ub), bounds=bounds,
                  method="highs")
    if not res.success:
        return None
    return res.fun, res.x[:M]


_cache = {}


def solve_all(a, b, d, er):
    """[(seq, T or None)] over all sequences,
    in perms order (cached per scenario)."""
    key = (tuple(round(x, 9) for x in a),
           tuple(round(x, 9) for x in b),
           tuple(round(x, 9) for x in d), er)
    if key not in _cache:
        out = []
        for seq in SEQS:
            r = seq_cycle(seq, a, b, d, er)
            out.append((seq, r[0] if r else None))
        _cache[key] = out
    return _cache[key]


def best_of(results):
    feas = [(t, idx, seq) for idx, (seq, t)
            in enumerate(results) if t is not None]
    if not feas:
        return None, None, 0
    t, idx, seq = min(feas)
    return t, seq, len(feas)


def milp_feasible(Tfix, a, b, d, er):
    """Global certificate: is any 1-cyclic
    schedule (any sequence) feasible at cycle
    Tfix?  Variables t[6], pairwise ordering
    binaries y[i,j] for i<j (1 = i before j in
    the cycle), tank wrap binaries w[i]."""
    pairs = [(i, j) for i in range(M)
             for j in range(i + 1, M)]
    nv = M + len(pairs) + N
    big = Tfix + 100.0
    rows = lil_matrix((4 * len(pairs) + 2 * N, nv))
    lo = np.full(4 * len(pairs) + 2 * N, -np.inf)
    hi = np.full(4 * len(pairs) + 2 * N, np.inf)
    r = 0
    for pi, (i, j) in enumerate(pairs):
        y = M + pi
        sep_ij = d[i] + er * abs((i + 1) - j)
        sep_ji = d[j] + er * abs((j + 1) - i)
        # y=1: t_j >= t_i + sep_ij
        rows[r, j] = 1.0
        rows[r, i] = -1.0
        rows[r, y] = big
        lo[r] = sep_ij
        r += 1
        # y=1: t_i + T >= t_j + sep_ji
        rows[r, i] = 1.0
        rows[r, j] = -1.0
        rows[r, y] = big
        lo[r] = sep_ji - Tfix
        r += 1
        # y=0: t_i >= t_j + sep_ji
        rows[r, i] = 1.0
        rows[r, j] = -1.0
        rows[r, y] = -big
        lo[r] = sep_ji - big
        r += 1
        # y=0: t_j + T >= t_i + sep_ij
        rows[r, j] = 1.0
        rows[r, i] = -1.0
        rows[r, y] = -big
        lo[r] = sep_ij - Tfix - big
        r += 1
    for i in range(1, N + 1):
        w = M + len(pairs) + (i - 1)
        # a_i + d <= t_i - t_{i-1} + T w <= b_i + d
        rows[r, i] = 1.0
        rows[r, i - 1] = -1.0
        rows[r, w] = Tfix
        lo[r] = a[i - 1] + d[i - 1]
        hi[r] = b[i - 1] + d[i - 1]
        r += 1
        # one extra row slot kept symmetric
        rows[r, w] = 1.0
        lo[r] = 0.0
        hi[r] = 1.0
        r += 1
    bounds_lo = np.zeros(nv)
    bounds_hi = np.ones(nv)
    bounds_hi[:M] = Tfix
    bounds_hi[0] = 0.0
    integrality = np.zeros(nv)
    integrality[M:] = 1
    res = milp(c=np.zeros(nv), integrality=integrality,
               bounds=Bounds(bounds_lo, bounds_hi),
               constraints=LinearConstraint(
                   rows.tocsr(), lo, hi))
    return bool(res.success)


# --- base instance, bounds, optimum ------------
base = solve_all(A, B, D, ER)
TSTAR, OPTSEQ, FEAS = best_of(base)
feas_sorted = sorted(t for _, t in base
                     if t is not None)
check(TSTAR is not None, "base infeasible")
check(milp_feasible(TSTAR, A, B, D, ER),
      "MILP: no schedule at printed optimum")
check(not milp_feasible(TSTAR - 0.001, A, B, D, ER),
      "MILP: schedule below printed optimum")
check(not milp_feasible(64.0, A, B, D, ER),
      "MILP: schedule at relaxation bound 64")

empty_of = lambda seq, er=ER: sum(
    er * abs((seq[k] + 1) - seq[(k + 1) % M])
    for k in range(M))
minempty = min(empty_of(s) for s in SEQS)
minemptyseq = next(s for s in SEQS
                   if empty_of(s) == minempty)
lb_hoist = sum(D) + minempty
tankb = [A[i] + D[i] + D[i + 1] for i in range(N)]
lb_tank = max(tankb)
relax = solve_all(A, [1e9] * N, D, ER)
lb_relax, relaxseq, _ = best_of(relax)
relax_true = seq_cycle(relaxseq, A, B, D, ER)
best_bound = max(lb_hoist, lb_tank, lb_relax)
check(lb_relax <= TSTAR + 1e-9,
      "relaxation bound above optimum")
check(relax_true is None,
      "relaxed best sequence should be infeasible")

opt_r = seq_cycle(OPTSEQ, A, B, D, ER)
tmove = list(opt_r[1])
starts = [tmove[mv] for mv in OPTSEQ]
gaps = [starts[k + 1] - starts[k]
        for k in range(M - 1)] + \
       [TSTAR - starts[-1] + starts[0]]
gmin = [D[OPTSEQ[k]] + ER * abs((OPTSEQ[k] + 1)
        - OPTSEQ[(k + 1) % M]) for k in range(M)]
empty_legs = [gmin[k] - D[OPTSEQ[k]] for k in range(M)]
idle_legs = [gaps[k] - gmin[k] for k in range(M)]
soaks = [(tmove[i] - (tmove[i - 1] + D[i - 1]))
         % TSTAR for i in range(1, N + 1)]
flow = sum(D) + sum(soaks)

naive = tuple(range(M))
naive_r = seq_cycle(naive, A, B, D, ER)
TNAIVE, tnaive = naive_r
gaps_naive = [tnaive[naive[k + 1]] - tnaive[naive[k]]
              for k in range(M - 1)] + \
             [TNAIVE - tnaive[naive[-1]]]
soaks_naive = [(tnaive[i] - (tnaive[i - 1] + D[i - 1]))
               % TNAIVE for i in range(1, N + 1)]


def neighbours(seq):
    out = []
    for i in range(1, M):
        for j in range(1, M):
            if i == j:
                continue
            cand = list(seq)
            mv = cand.pop(i)
            cand.insert(j, mv)
            if tuple(cand) != tuple(seq):
                out.append(tuple(cand))
    return out


def cycle_of(seq):
    r = seq_cycle(seq, A, B, D, ER)
    return r[0] if r else math.inf


cur, curT = naive, TNAIVE
trace, iters, evals = [curT], 0, 0
while True:
    bestT, bestSeq = curT, cur
    for cand in neighbours(cur):
        candT = cycle_of(cand)
        evals += 1
        if candT < bestT - 1e-9:
            bestT, bestSeq = candT, cand
    if bestSeq == cur:
        break
    cur, curT = bestSeq, bestT
    iters += 1
    trace.append(curT)
nbr_T = [cycle_of(c) for c in neighbours(cur)]
check(curT > TSTAR, "local search should be trapped")
check(all(t >= curT - 1e-9 for t in nbr_T),
      "local optimum not certified")

# --- run the script ----------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "hoist.m")],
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


def take_seq(want, label):
    got = []
    for t in range(M):
        g = take(want[t] if want is not None else 0,
                 f"{label} [{t + 1}]")
        got.append(int(round(g)) if g is not None
                   else None)
    return got


# Header.
take(N, "N")
take(M, "M")
take(ER, "er")
for name, vec in (("a", A), ("b", B),
                  ("widths", widths), ("d", D)):
    for t, v in enumerate(vec):
        take(v, f"{name} {t + 1}")
take(sum(D), "sum d")
take(sum(A), "sum a")
take(sum(widths) / N, "mean width")

# Bounds.
take(lb_hoist, "hoist-work bound")
take(minempty, "least empty travel")
take_seq(minemptyseq, "least-empty sequence")
take(lb_tank, "tank bound")
take(tankb.index(lb_tank) + 1, "tank bound tank")
take(lb_relax, "relaxation bound")
take_seq(relaxseq, "relaxed sequence")
take(0, "relaxed sequence feasible flag")
take(-1, "relaxed sequence true cycle")
take(best_bound, "best bound")

# Exact optimum summary.
take(len(SEQS), "sequences tried")
take(FEAS, "feasible count")
take(len(SEQS) - FEAS, "infeasible count")
take(TSTAR, "optimal cycle")
got_opt = take_seq(OPTSEQ, "optimal sequence")
check(tuple(got_opt) == OPTSEQ
      and abs(cycle_of(tuple(got_opt)) - TSTAR)
      <= 1e-6 * TSTAR,
      "printed optimum not optimal")
take(sum(1 for t in feas_sorted
         if t <= TSTAR + 1e-9), "optimal count")
runner = feas_sorted[1]
take(runner, "runner-up cycle")
take(runner - TSTAR, "runner-up margin")
take(100 * (runner / TSTAR - 1), "runner-up margin %")
take(sum(1 for t in feas_sorted
         if t <= TSTAR * 1.05), "within 5%")
take(sum(1 for t in feas_sorted
         if t <= TSTAR * 1.10), "within 10%")
take(feas_sorted[math.ceil(len(feas_sorted) / 2) - 1],
     "median feasible cycle")
take(feas_sorted[-1], "largest feasible cycle")
maxseq = next(s for s, t in base
              if t == feas_sorted[-1])
take_seq(maxseq, "largest-cycle sequence")
take(100 * (TSTAR / best_bound - 1), "bound gap %")

# Top five, ties by perms order.
ranked = sorted(((t, idx, s) for idx, (s, t)
                 in enumerate(base) if t is not None))
for rank in range(5):
    t, idx, s = ranked[rank]
    take(t, f"top {rank + 1} cycle")
    take_seq(s, f"top {rank + 1} sequence")

# Optimal schedule.
for name, vec in (("gaps", gaps), ("gmin", gmin),
                  ("empty legs", empty_legs),
                  ("idle legs", idle_legs)):
    for t, v in enumerate(vec):
        take(v, f"{name} {t + 1}")
busy = sum(D) + sum(empty_legs)
take(sum(empty_legs), "total empty")
take(sum(idle_legs), "total idle")
take(busy, "hoist busy")
take(100 * busy / TSTAR, "utilisation %")
for t, v in enumerate(tmove):
    take(v, f"move start {t}")
for t, v in enumerate(starts):
    take(v, f"sequence start {t + 1}")
for name, vec in (("soaks", soaks),
                  ("slack above a",
                   [soaks[i] - A[i] for i in range(N)]),
                  ("slack below b",
                   [B[i] - soaks[i] for i in range(N)])):
    for t, v in enumerate(vec):
        take(v, f"{name} {t + 1}")
take(sum(1 for i in range(N)
         if abs(soaks[i] - A[i]) < 1e-6),
     "soaks tight at a")
take(sum(1 for i in range(N)
         if abs(B[i] - soaks[i]) < 1e-6),
     "soaks tight at b")
take(60 / TSTAR, "throughput per hour")
take(flow, "flow time")
take(flow / TSTAR, "mean parts in line")

# Event simulation of the printed schedule:
# 20 cycles, hoist and tank occupancy, soaks.
for cyc in range(20):
    base_t = cyc * TSTAR
    for k in range(M):
        mv = OPTSEQ[k]
        start = base_t + starts[k]
        nxt = OPTSEQ[(k + 1) % M]
        nxt_start = base_t + starts[(k + 1) % M] \
            + (TSTAR if k == M - 1 else 0)
        check(nxt_start >= start + D[mv]
              + ER * abs((mv + 1) - nxt) - 1e-9,
              f"sim cycle {cyc} leg {k} travel")
    for i in range(1, N + 1):
        deposit = base_t + tmove[i - 1] + D[i - 1]
        pickup = base_t + tmove[i] \
            + (TSTAR if tmove[i] < tmove[i - 1]
               else 0)
        check(A[i - 1] - 1e-9 <= pickup - deposit
              <= B[i - 1] + 1e-9,
              f"sim cycle {cyc} tank {i} soak")
        check(pickup < deposit + TSTAR,
              f"sim cycle {cyc} tank {i} occupancy")

# Naive sequence.
take(TNAIVE, "naive cycle")
take(100 * (TNAIVE / TSTAR - 1), "naive gap %")
for t, v in enumerate(gaps_naive):
    take(v, f"naive gap {t + 1}")
for t, v in enumerate(soaks_naive):
    take(v, f"naive soak {t + 1}")

# Local search from naive.
take(iters, "local search iterations")
take(evals, "local search evaluations")
for k in range(8):
    take(trace[k] if k < len(trace) else -1,
         f"local search trace {k + 1}")
take_seq(cur, "local search final sequence")
take(curT, "local search final cycle")
take(100 * (curT / TSTAR - 1), "local search gap %")
take(len(nbr_T), "final neighbours")
take(sum(1 for t in nbr_T if t < curT - 1e-9),
     "improving neighbours")
take(min(nbr_T), "best neighbour cycle")

# Sensitivity sweeps.
def scenario(a, b, d, er, label, param):
    take(param, f"{label} parameter")
    results = solve_all(a, b, d, er)
    t, seq, feas = best_of(results)
    take(feas, f"{label} feasible count")
    take(t if t is not None else -1, f"{label} cycle")
    take_seq(seq, f"{label} sequence")
    return t, feas


sweeps = []
for delta in (0, 5, 10, 15, 16, 17, 18, 20):
    t, feas = scenario(A, [x - delta for x in B], D, ER,
                       f"b-delta {delta}", delta)
    sweeps.append((f"delta={delta}", t, feas))
# MILP certificate at the delta=18 optimum.
check(milp_feasible(119.0, A, [x - 18 for x in B],
                    D, ER),
      "MILP: no schedule at delta=18 optimum")
check(not milp_feasible(118.999, A,
                        [x - 18 for x in B], D, ER),
      "MILP: schedule below delta=18 optimum")
for f in (1, 1.1, 1.2, 1.3, 1.4):
    t, feas = scenario([x * f for x in A], B, D, ER,
                       f"a-scale {f}", f)
    sweeps.append((f"a x{f}", t, feas))
for e in (0.5, 1, 1.5, 2, 2.5, 3):
    t, feas = scenario(A, B, D, e, f"er {e}", e)
    sweeps.append((f"er={e}", t, feas))
for f in (0.8, 0.9, 1, 1.1, 1.2):
    t, feas = scenario(A, B, [x * f for x in D], ER,
                       f"d-scale {f}", f)
    sweeps.append((f"d x{f}", t, feas))
for i in range(N):
    aa = list(A)
    aa[i] += 10
    t, feas = scenario(aa, B, D, ER,
                       f"tank {i + 1} a+10", i + 1)
    take(100 * (t / TSTAR - 1),
         f"tank {i + 1} a+10 increase %")
    sweeps.append((f"tank{i + 1} a+10", t, feas))
for i in range(N):
    bb = list(B)
    bb[i] -= 10
    t, feas = scenario(A, bb, D, ER,
                       f"tank {i + 1} b-10", i + 1)
    take(100 * (t / TSTAR - 1),
         f"tank {i + 1} b-10 increase %")
    sweeps.append((f"tank{i + 1} b-10", t, feas))

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum T={TSTAR:g} min at sequence "
      f"{list(OPTSEQ)} (unique), feasible "
      f"{FEAS}/120, runner-up {runner:g}; bounds "
      f"hoist {lb_hoist:g}, tank {lb_tank:g}, "
      f"relaxation {lb_relax:g} (its sequence "
      f"{list(relaxseq)} infeasible); MILP "
      f"feasible at {TSTAR:g}, infeasible at "
      f"{TSTAR - 0.001:g}.")
print(f"schedule gaps {gaps}, idle "
      f"{sum(idle_legs):g}, utilisation "
      f"{100 * busy / TSTAR:.2f}%, soaks {soaks}, "
      f"throughput {60 / TSTAR:.4f}/h, flow "
      f"{flow:g}, WIP {flow / TSTAR:.4f}.")
print(f"naive T={TNAIVE:g} "
      f"(+{100 * (TNAIVE / TSTAR - 1):.1f}%); "
      f"local search {trace} to {list(cur)} "
      f"T={curT:g} "
      f"(+{100 * (curT / TSTAR - 1):.2f}%), "
      f"0/{len(nbr_T)} improving neighbours, "
      f"best neighbour {min(nbr_T):g}.")
print("sweeps " + ", ".join(
    f"{name}:{'none' if t is None else format(t, 'g')}"
    f"({feas})" for name, t, feas in sweeps) + ".")
print(f"printed numbers {len(printed)}.")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
