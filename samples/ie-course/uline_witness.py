#!/usr/bin/env python3
"""Independent witness for uline.m (U-shaped assembly
line balancing, ULBP-1, against the straight line:
12 tasks, cycle time 10 minutes from 480 available
minutes and demand 48/day, four station-oriented
heuristics -- straight/U crossed with RPW/LCR -- and
a cycle-time sensitivity sweep 8..12).

The instance (task times, precedence matrix) is
parsed out of uline.m and cross-checked against the
constants below, so script and witness cannot
silently disagree about the data.  Everything else
is recomputed independently from the specification
in the .m header, by different means where the
script had a choice:

  * positional weights by depth-first transitive
    closure (the script runs Warshall), head/tail
    longest chains by memoised recursion (the script
    sweeps in topological order);
  * the four heuristics rebuilt from their rules
    with set-based eligibility;
  * feasibility of every solution certified from
    scratch: each task in exactly one station, side
    in {front, back} (front only on the straight
    line), station load front+back <= C, and flow
    positions -- front of station k is position k,
    back of station k is position 2K-k+1 -- respect
    every precedence arc;
  * exact optima, by methods no heuristic uses.  For
    the U-line the optimum at every swept cycle time
    equals the work-content lower bound
    LB1 = ceil(sum(t)/C): the bound is arithmetic and
    the certified feasible U-RPW solution meets it,
    which together prove optimality.  For the
    straight line the exact optimum at every swept
    cycle time is computed by subset dynamic
    programming over task masks (dp[mask] = fewest
    stations scheduling exactly the tasks of mask,
    transitions adding one precedence-feasible
    station load at a time), and the DP value at the
    full mask is checked against the heuristic counts
    (never below them, and the gap is reported).
    The same two certificates pin the minimum cycle
    times: 5 U-stations need C >= 10 and 4 need
    C >= 13 (integer station loads under a total of
    50), both attained; 5 straight stations need
    C >= 11 by the DP at C = 10 and 11 plus
    monotonicity in C.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate
counts as one check.  Prints PASS n/n.
"""
import math
import os
import re
import subprocess
import sys
from fractions import Fraction
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "uline.m"),
           encoding="utf-8").read()

N = 12
AVAIL, DEMAND = 480, 48
C0 = AVAIL // DEMAND
T = [3, 2, 4, 2, 2, 6, 4, 4, 6, 3, 7, 7]
# immediate predecessors, 0-based
PREDS = [[], [], [0, 1], [], [], [2], [3, 4], [0, 2],
         [2, 4, 5, 7], [4], [1, 4, 5, 7], [6, 8]]
SUCCS = [[] for _ in range(N)]
for i in range(N):
    for p in PREDS[i]:
        SUCCS[p].append(i)
P = [[1 if p in PREDS[j] else 0 for j in range(N)]
     for p in range(N)]
TOTAL = sum(T)
SWEEP = [8, 9, 10, 11, 12]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
m = re.search(r"^t = \[(.*?)\];", SRC, re.M)
check([int(x) for x in m.group(1).split()] == T,
      "task times in .m disagree")
m = re.search(r"^P = \[(.*?)\];", SRC, re.M | re.S)
parsed_p = [[int(x) for x in row.split()]
            for row in m.group(1).split(";")]
check(parsed_p == P, "precedence matrix in .m disagrees")
check(all(P[i][j] == 0 for i in range(N)
          for j in range(i + 1)),
      "precedence matrix not strictly upper triangular")
check(all(0 < t <= min(SWEEP) for t in T),
      "a task time exceeds the smallest cycle time")

# --- weights and longest chains, independently -----
def closure(adj, i):
    seen, stack = set(), list(adj[i])
    while stack:
        j = stack.pop()
        if j not in seen:
            seen.add(j)
            stack += adj[j]
    return seen


W = [T[i] + sum(T[j] for j in closure(SUCCS, i))
     for i in range(N)]
RW = [T[i] + sum(T[j] for j in closure(PREDS, i))
      for i in range(N)]


@lru_cache(maxsize=None)
def head(i):
    return T[i] + max([head(p) for p in PREDS[i]],
                      default=0)


@lru_cache(maxsize=None)
def tail(i):
    return T[i] + max([tail(s) for s in SUCCS[i]],
                      default=0)


HEAD = [head(i) for i in range(N)]
TAIL = [tail(i) for i in range(N)]
CP = max(HEAD)
check(CP == max(TAIL), "head/tail critical paths differ")
# the critical chain itself, exhibited
chain, i = [], HEAD.index(CP)
while True:
    chain.append(i)
    nxt = [p for p in PREDS[i]
           if HEAD[p] == HEAD[i] - T[i]]
    if not nxt:
        break
    i = nxt[0]
chain.reverse()
check(sum(T[i] for i in chain) == CP,
      "exhibited critical chain does not sum to CP")


def lb1(C):
    return -(-TOTAL // C)


def lb(C):
    return max(lb1(C), -(-CP // C))


# --- heuristics rebuilt from their rules -----------
def balance(C, mode, rule):
    """mode 1 straight, 2 U-line; rule 1 RPW, 2 LCR.
    Returns (K, station, side), 1-based stations,
    side 1 front / 2 back."""
    station = [0] * N
    side = [0] * N
    assigned = set()
    K = 0
    while len(assigned) < N:
        K += 1
        load = 0
        while True:
            best = None  # (score, -i, -side, i, side)
            for i in range(N):
                if i in assigned or load + T[i] > C:
                    continue
                if all(p in assigned and side[p] == 1
                       for p in PREDS[i]):
                    score = W[i] if rule == 1 else T[i]
                    cand = (score, -i, -1, i, 1)
                    if best is None or cand > best:
                        best = cand
                if mode == 2 and all(
                        s in assigned and side[s] == 2
                        for s in SUCCS[i]):
                    score = RW[i] if rule == 1 else T[i]
                    cand = (score, -i, -2, i, 2)
                    if best is None or cand > best:
                        best = cand
            if best is None:
                break
            _, _, _, i, sd = best
            station[i], side[i] = K, sd
            assigned.add(i)
            load += T[i]
        check(load > 0, f"empty station opened at C={C}")
    return K, station, side


def certify(K, station, side, C, mode, label):
    """Feasibility from scratch, flow positions and
    all; returns the solution-block metrics."""
    check(all(1 <= station[i] <= K for i in range(N)),
          f"{label}: a task is unassigned or out of range")
    check(all(side[i] in (1, 2) for i in range(N)),
          f"{label}: a side is not front/back")
    if mode == 1:
        check(all(side[i] == 1 for i in range(N)),
              f"{label}: straight line uses a back side")
    check(set(station) == set(range(1, K + 1)),
          f"{label}: an empty station in 1..K")
    front = [sum(T[i] for i in range(N)
                 if station[i] == s and side[i] == 1)
             for s in range(1, K + 1)]
    back = [sum(T[i] for i in range(N)
                if station[i] == s and side[i] == 2)
            for s in range(1, K + 1)]
    for s in range(K):
        check(front[s] + back[s] <= C,
              f"{label}: station {s + 1} overloaded")
    def pos(i):
        return station[i] if side[i] == 1 \
            else 2 * K - station[i] + 1
    for i in range(N):
        for p in PREDS[i]:
            check(pos(p) <= pos(i),
                  f"{label}: precedence {p + 1}->{i + 1} "
                  f"violated in flow order")
    idle = K * C - TOTAL
    eff = Fraction(100 * TOTAL, K * C)
    smooth = math.sqrt(sum((C - front[s] - back[s]) ** 2
                           for s in range(K)))
    crossover = sum(1 for s in range(K)
                    if front[s] > 0 and back[s] > 0)
    purefront = sum(1 for s in range(K)
                    if front[s] > 0 and back[s] == 0)
    pureback = sum(1 for s in range(K)
                   if back[s] > 0 and front[s] == 0)
    check(crossover + purefront + pureback == K,
          f"{label}: station types do not add up")
    return dict(front=front, back=back, idle=idle,
                eff=eff, smooth=smooth,
                crossover=crossover,
                purefront=purefront, pureback=pureback,
                nfront=sum(1 for i in range(N)
                           if side[i] == 1),
                nback=sum(1 for i in range(N)
                          if side[i] == 2))


def solution_block(K, station, side, info):
    block = [K] + station + side
    for s in range(K):
        block += [info["front"][s], info["back"][s],
                  info["front"][s] + info["back"][s]]
    block += [info["idle"], info["eff"], 100 - info["eff"],
              info["smooth"], info["crossover"],
              info["purefront"], info["pureback"]]
    return block


# --- exact straight-line optimum by subset DP ------
def straight_exact(C):
    """Fewest straight-line stations at cycle time C,
    by DP over task masks: dp[mask] = fewest stations
    scheduling exactly mask; a transition adds one
    station whose tasks fit C and whose predecessors
    lie in mask or in the station itself."""
    full = (1 << N) - 1
    load = [0] * (1 << N)
    predmask = [0] * N
    for i in range(N):
        for p in PREDS[i]:
            predmask[i] |= 1 << p
    for mask in range(1, 1 << N):
        lsb = mask & -mask
        i = lsb.bit_length() - 1
        load[mask] = load[mask ^ lsb] + T[i]
    INF = 10 ** 9
    dp = [INF] * (1 << N)
    dp[0] = 0
    for mask in range(1 << N):
        if dp[mask] == INF:
            continue
        rest = full ^ mask
        sub = rest
        while sub:
            if load[sub] <= C:
                ok = True
                mm = sub
                while mm:
                    lsb = mm & -mm
                    i = lsb.bit_length() - 1
                    if predmask[i] & ~mask & ~sub:
                        ok = False
                        break
                    mm ^= lsb
                if ok and dp[mask] + 1 < dp[mask | sub]:
                    dp[mask | sub] = dp[mask] + 1
            sub = (sub - 1) & rest
    return dp[full]


# --- expected printed values -----------------------
expected = [N, AVAIL, DEMAND, C0, TOTAL, lb1(C0), CP,
            -(-CP // C0), lb(C0), max(T)]
expected += T
for row in P:
    expected += row
expected += W + RW + HEAD + TAIL

MODES_RULES = [(1, 1), (1, 2), (2, 1), (2, 2)]
NAMES = ["straight RPW", "straight LCR",
         "U RPW", "U LCR"]
main = {}
for (mode, rule), name in zip(MODES_RULES, NAMES):
    K, station, side = balance(C0, mode, rule)
    info = certify(K, station, side, C0, mode,
                   f"{name} at C={C0}")
    main[name] = (K, station, side, info)
    expected += solution_block(K, station, side, info)

sweep_rows = {}
for C in SWEEP:
    ks = []
    for (mode, rule), name in zip(MODES_RULES, NAMES):
        K, station, side = balance(C, mode, rule)
        info = certify(K, station, side, C, mode,
                       f"{name} at C={C}")
        ks.append(K)
        sweep_rows.setdefault(C, {})[name] = (K, info)
    expected += [C, lb1(C), lb(C)] + ks
    expected += [Fraction(100 * TOTAL, ks[0] * C),
                 Fraction(100 * TOTAL, ks[2] * C),
                 ks[0] * C - TOTAL, ks[2] * C - TOTAL]

sK, _, _, sInfo = main["straight RPW"]
uK, _, _, uInfo = main["U RPW"]
expected += [sK - uK, sInfo["idle"] - uInfo["idle"],
             uInfo["eff"] - sInfo["eff"],
             Fraction(100 * (sK - uK), sK),
             uInfo["crossover"], uInfo["nfront"],
             uInfo["nback"]]

# --- exact optima certificates ---------------------
exact = {}
for C in SWEEP:
    # U-line: LB1 bound met by the certified U-RPW
    # solution, hence optimal.
    check(sweep_rows[C]["U RPW"][0] == lb1(C),
          f"C={C}: U RPW does not meet LB1, so the "
          f"bound certificate fails")
    check(lb(C) == lb1(C),
          f"C={C}: critical-path bound exceeds LB1")
    u_exact = lb1(C)
    s_exact = straight_exact(C)
    exact[C] = (s_exact, u_exact)
    for name in NAMES:
        check(sweep_rows[C][name][0] >=
              (s_exact if name.startswith("straight")
               else u_exact),
              f"C={C}: {name} beats the exact optimum")
    check(s_exact >= u_exact,
          f"C={C}: straight optimum below U optimum")
# minimum cycle times (integer station loads, total
# 50): 4 U-stations need C >= 13 and attain it;
# 5 straight stations need C >= 11 by DP at 10/11.
K13, st13, sd13 = balance(13, 2, 1)
certify(K13, st13, sd13, 13, 2, "U RPW at C=13")
check(K13 == 4, "U RPW at C=13 does not reach 4 stations")
check(exact[10][0] == 6 and exact[11][0] == 5,
      "straight DP does not pin 5 stations to C >= 11")
check(main["U RPW"][0] == lb(C0),
      "U RPW at C=10 is not certified optimal by LB")

# --- run the script and compare every value --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "uline.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for pos, (got, want) in enumerate(zip(printed, expected)):
    want_f = float(want)
    if want_f.is_integer():
        check(got == want_f,
              f"value {pos}: printed {got}, "
              f"expected {want_f}")
    else:
        check(abs(got - want_f) <= 1e-6 * abs(want_f),
              f"value {pos}: printed {got}, "
              f"expected {want_f}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      f"matches the independent recomputation (weights "
      f"by DFS closure, longest chains by memoised "
      f"recursion, heuristics rebuilt with set-based "
      f"eligibility; integers exact, other values rel. "
      f"tol. 1e-6), plus certificates: every solution "
      f"feasible from scratch in flow-position order; "
      f"U-line optimum proven at every swept cycle time "
      f"by the work-content bound LB1 met by a "
      f"certified feasible solution; straight-line "
      f"optimum proven by subset DP over all 2^{N} "
      f"task masks.")
print(f"Instance: {N} tasks, total {TOTAL} min, "
      f"C={C0} min (avail {AVAIL}, demand {DEMAND}/day), "
      f"LB1={lb1(C0)}, critical path {CP} min via tasks "
      f"{[i + 1 for i in chain]}, LB={lb(C0)}.")
for name in NAMES:
    K, station, side, info = main[name]
    print(f"{name}: K={K}, station={station}, "
          f"side={side}, loads="
          f"{[info['front'][s] + info['back'][s] for s in range(K)]}, "
          f"idle={info['idle']}, eff={float(info['eff']):.4f}%, "
          f"smoothness={info['smooth']:.6f}, crossover="
          f"{info['crossover']}, pure front="
          f"{info['purefront']}, pure back="
          f"{info['pureback']}.")
for C in SWEEP:
    s_exact, u_exact = exact[C]
    ks = [sweep_rows[C][name][0] for name in NAMES]
    print(f"C={C}: LB={lb(C)}, heuristic K straight "
          f"RPW/LCR={ks[0]}/{ks[1]}, U RPW/LCR="
          f"{ks[2]}/{ks[3]}; exact straight={s_exact}, "
          f"exact U={u_exact}; eff straight RPW="
          f"{100 * TOTAL / (ks[0] * C):.4f}%, U RPW="
          f"{100 * TOTAL / (ks[2] * C):.4f}%.")
print(f"At C={C0} the fold saves {sK - uK} station "
      f"({100 * (sK - uK) / sK:.4f}% of operators), "
      f"{sInfo['idle'] - uInfo['idle']} idle minutes per "
      f"cycle, efficiency {float(sInfo['eff']):.4f}% -> "
      f"{float(uInfo['eff']):.4f}%. Minimum cycle times: "
      f"5 U-stations C=10, 4 U-stations C=13, "
      f"5 straight stations C=11, 6 straight C=10.")
