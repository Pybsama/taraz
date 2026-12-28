#!/usr/bin/env python3
"""Independent witness for orsched.m (operating
-room scheduling: partition 10 elective cases
into at most 4 rooms, 2 equipped and 2 standard,
sequence each room, against fixed opening fee,
weighted waiting, target-start tardiness and
overtime past the session; four list-scheduling
heuristics, sensitivity sweeps and two
break-evens; synthetic seeded instance).

Parameters are parsed out of orsched.m and
cross-checked against the constants below.
Every printed value is recomputed by routes
different from the script's:

  * the sequencing cost of every one of the
    1023 case subsets by brute-force enumeration
    of every ordered sequence (depth-first over
    all prefixes, cost accumulated case by
    case) -- the script runs a dp(mask, last)
    recurrence;
  * the optimal room partition by enumerating
    every set partition of 10 cases into at
    most 4 blocks (43947 partitions) and
    pricing each block from the brute-force
    sequencing costs -- the script runs a
    partition DP over masks with (rooms,
    equipped) layers; ties broken the same
    stated way (cheapest, then fewer rooms,
    then fewer equipped rooms);
  * the printed base rooms certified directly:
    they partition the case set, equipped-
    needing cases sit only in rooms flagged
    equipped, the equipped-room count matches,
    and each printed sequence's makespan,
    overtime and cost match an independent
    recomputation, with the total equal to the
    brute-force optimum;
  * the four heuristics resimulated from their
    stated rules and compared sequence by
    sequence;
  * the seeded instance regenerated from the
    Park-Miller recurrence stated in the
    header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each
comparison and each certificate counts as one
check.  Prints PASS n/n.
"""
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "orsched.m"),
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


N = int(scalar("n"))
KMAX = int(scalar("Kmax"))
EMAX = int(scalar("Emax"))
TURN = scalar("turn")
CW = scalar("cw")
CT = scalar("ct")
FX = scalar("fx")
OT = scalar("ot")
L0 = scalar("L")
SEED = int(scalar("seed"))
check((N, KMAX, EMAX, TURN, CW, CT, FX, OT, L0,
       SEED)
      == (10, 4, 2, 20.0, 0.5, 3.0, 1600.0, 10.0,
          480.0, 20261244),
      "parameters disagree with constants")

# --- regenerate the seeded instance ------------
state = SEED
p, w, tgt, eq = [], [], [], []
for _ in range(N):
    state = (48271 * state) % 2147483647
    p.append(45 + 15 * math.floor(
        12 * state / 2147483647))
    state = (48271 * state) % 2147483647
    w.append(1 + math.floor(5 * state / 2147483647))
    state = (48271 * state) % 2147483647
    tgt.append(30 * math.floor(
        11 * state / 2147483647))
    state = (48271 * state) % 2147483647
    eq.append(1 if state / 2147483647 < 0.35 else 0)

NMASK = 1 << N
pop = [bin(m).count("1") for m in range(NMASK)]
psum = [sum(p[i] for i in range(N) if m >> i & 1)
        for m in range(NMASK)]
need = [any(eq[i] for i in range(N) if m >> i & 1)
        for m in range(NMASK)]
makespan = [0 if m == 0 else psum[m]
            + TURN * (pop[m] - 1)
            for m in range(NMASK)]

# --- subset sequencing by brute-force orderings -
# Depth-first over every ordered prefix; the
# start time and accumulated waiting+tardiness
# cost are carried along the path, and every
# mask records the cheapest complete ordering
# seen for it.  No DP recurrence is used.
seqcost = [math.inf] * NMASK
seqcost[0] = 0.0
prefixes = 0


def dfs(mask, start, cost):
    global prefixes
    prefixes += 1
    if cost < seqcost[mask]:
        seqcost[mask] = cost
    for i in range(N):
        if not mask >> i & 1:
            c = CW * w[i] * start + CT * max(
                start - tgt[i], 0)
            dfs(mask | (1 << i),
                start + p[i] + TURN, cost + c)


dfs(0, 0.0, 0.0)
check(all(math.isfinite(seqcost[m])
          for m in range(NMASK)),
      "some subset sequencing cost missing")
check(prefixes == sum(
    math.perm(N, k) for k in range(N + 1)),
    f"ordered prefixes {prefixes}")


def room_cost(mask, cwm=1.0, fx=FX, ot=OT, Lv=L0):
    return (cwm * seqcost[mask] + fx
            + ot * max(makespan[mask] - Lv, 0))


# --- every set partition into at most 4 blocks --
PARTITIONS = []


def gen_partitions(i, blocks):
    if i == N:
        PARTITIONS.append(tuple(blocks))
        return
    for b in range(len(blocks)):
        blocks[b] |= 1 << i
        gen_partitions(i + 1, blocks)
        blocks[b] ^= 1 << i
    if len(blocks) < KMAX:
        blocks.append(1 << i)
        gen_partitions(i + 1, blocks)
        blocks.pop()


gen_partitions(0, [])
check(len(PARTITIONS) == 43947,
      f"partitions into <=4 blocks "
      f"{len(PARTITIONS)}")


def optimum(kcap=KMAX, cwm=1.0, fx=FX, ot=OT,
            Lv=L0):
    """(total, rooms, equipped) by enumeration;
    ties: fewer rooms, then fewer equipped."""
    best = None
    for blocks in PARTITIONS:
        k = len(blocks)
        if k > kcap:
            continue
        needy = sum(1 for m in blocks if need[m])
        if needy > EMAX:
            continue
        # equipped rooms opened: at least the
        # needy blocks, at most the pool, and
        # standard rooms opened at most 2
        e = max(needy, k - 2)
        if e > EMAX:
            continue
        total = sum(room_cost(m, cwm, fx, ot, Lv)
                    for m in blocks)
        key = (total, k, e)
        if best is None or key < best:
            best = key
    return best


def eval_seq(seq, fx=FX, ot=OT, Lv=L0):
    """(cost, makespan, overtime min, weighted
    waiting, tardiness) of one room sequence."""
    start = 0.0
    wwait = 0.0
    tard = 0.0
    for i in seq:
        wwait += w[i] * start
        tard += max(start - tgt[i], 0)
        start += p[i] + TURN
    ms = start - TURN
    otmin = max(ms - Lv, 0)
    return (fx + CW * wwait + CT * tard
            + ot * otmin, ms, otmin, wwait, tard)


# --- heuristics resimulated from their rules ----
def heuristic(order, resequence=False):
    seqs = [[], [], [], []]
    avail = [0.0] * 4
    for i in order:
        rooms = [0, 1] if eq[i] else [0, 1, 2, 3]
        r = min(rooms, key=lambda rr: (avail[rr], rr))
        seqs[r].append(i)
        avail[r] += p[i] + TURN
    if resequence:
        seqs = [sorted(s, key=lambda i: (p[i] / w[i],
                                         i))
                if len(s) > 1 else s for s in seqs]
    opened = [s for s in seqs if s]
    total = sum(eval_seq(s)[0] for s in opened)
    return total, opened


idx = list(range(N))
HEURISTICS = [
    ("FCFS", heuristic(sorted(
        idx, key=lambda i: (tgt[i], i)))),
    ("LPT+WSPT", heuristic(sorted(
        idx, key=lambda i: (-p[i], i)), True)),
    ("urgency", heuristic(sorted(
        idx, key=lambda i: (-w[i], tgt[i], i)))),
    ("SPT", heuristic(sorted(
        idx, key=lambda i: (p[i], i)))),
]

opt_total, opt_k, opt_e = optimum()

# --- sweeps and break-evens by enumeration ------
sweep_rows = []
for kcap in (1, 2, 3, 4):
    tot, k, e = optimum(kcap=kcap)
    sweep_rows.append([kcap, tot, k, e])
for mult in (0.25, 0.5, 1, 2, 4):
    tot, k, e = optimum(ot=OT * mult)
    sweep_rows.append([mult, tot, k, e])
for mult in (0.25, 0.5, 1, 2, 4):
    tot, k, e = optimum(cwm=mult)
    sweep_rows.append([mult, tot, k, e])
for mult in (0.25, 0.5, 1, 2, 4):
    tot, k, e = optimum(fx=FX * mult)
    sweep_rows.append([mult, tot, k, e])
for Lv in (360, 420, 480, 540):
    tot, k, e = optimum(Lv=Lv)
    sweep_rows.append([Lv, tot, k, e])

fx_break = None
prev = None
fxv = 400
while fxv <= 3200:
    tot, k, e = optimum(fx=fxv)
    if k < 4:
        fx_break = [fxv, tot, k,
                    prev[0], prev[1], prev[2]]
        break
    prev = (fxv, tot, k)
    fxv += 100
check(fx_break is not None, "no fixed-fee break")

ot_break = None
prev = None
otv = 0
while otv <= 40:
    tot, k, e = optimum(ot=otv)
    if k == 4:
        ot_break = [otv, tot, k,
                    prev[0], prev[1], prev[2]]
        break
    prev = (otv, tot, k)
    otv += 2
check(ot_break is not None, "no overtime break")

# --- run the .m under Taraz and compare ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "orsched.m")],
    capture_output=True, text=True, timeout=900)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: "
      f"{out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) \
        else float("nan")
    pos += 1
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"{label}: printed {got}, expected {want}")
    return got


for want in (N, KMAX, EMAX, TURN, CW, CT, FX, OT,
             L0, SEED):
    take(float(want), "header")
for i in range(N):
    take(p[i], f"case {i + 1} p")
    take(w[i], f"case {i + 1} w")
    take(tgt[i], f"case {i + 1} tgt")
    take(eq[i], f"case {i + 1} eq")

# base optimum block, with room certificates;
# aggregates verified after the rooms are read
nr = int(round(take(opt_k, "rooms opened")))
ne = int(round(take(opt_e, "equipped opened")))
take(opt_total, "optimal total")
agg_pos = pos
pos += 6
seen = []
eq_rooms = 0
agg = [0.0] * 6
room_rows = []
for r in range(nr):
    eqflag = int(round(printed[pos]))
    pos += 1
    check(eqflag in (0, 1), f"room {r} eq flag")
    eq_rooms += eqflag
    size = int(round(printed[pos]))
    pos += 1
    seq = [int(round(printed[pos + j])) - 1
           for j in range(size)]
    pos += size
    seen += seq
    if eqflag == 0:
        check(not any(eq[i] for i in seq),
              f"room {r}: equipped case in "
              f"standard room")
    ev = eval_seq(seq)
    take(ev[1], f"room {r} makespan")
    take(ev[2], f"room {r} overtime min")
    take(ev[0], f"room {r} cost")
    mask = sum(1 << i for i in seq)
    check(abs(CW * ev[3] + CT * ev[4]
              - seqcost[mask]) <= 1e-6,
          f"room {r}: sequence not optimal for "
          f"its set (brute-force sequencing)")
    agg[0] += FX
    agg[1] += CW * ev[3] + CT * ev[4]
    agg[2] += OT * ev[2]
    agg[3] += ev[2]
    agg[4] += ev[3]
    agg[5] += ev[4]
    room_rows.append((eqflag, seq, ev))
check(sorted(seen) == idx,
      f"optimal rooms do not partition: {seen}")
check(eq_rooms == ne,
      f"equipped rooms {eq_rooms} != {ne}")
check(ne <= EMAX and nr - ne <= 2,
      "room pool exceeded")
saved = pos
pos = agg_pos
for j, want in enumerate(agg):
    take(want, f"base aggregate {j}")
pos = saved

# heuristic blocks, sequence-exact
heur_rows = []
for name, (total, opened) in HEURISTICS:
    take(total, f"{name} total")
    take(100 * (total / opt_total - 1),
         f"{name} gap percent")
    take(len(opened), f"{name} rooms opened")
    for s in opened:
        size = int(round(printed[pos]))
        pos += 1
        check(size == len(s),
              f"{name} room size {size}")
        seq = [int(round(printed[pos + j])) - 1
               for j in range(size)]
        pos += size
        check(seq == s,
              f"{name} sequence {seq} != {s}")
        ev = eval_seq(s)
        take(ev[1], f"{name} makespan")
        take(ev[0], f"{name} room cost")
    check(total >= opt_total - 1e-9,
          f"{name} beats the optimum")
    heur_rows.append((name, total, len(opened)))

for r, row in enumerate(sweep_rows):
    for j, want in enumerate(row):
        take(float(want), f"sweep row {r} value {j}")
for j, want in enumerate(fx_break):
    take(float(want), f"fixed break value {j}")
for j, want in enumerate(ot_break):
    take(float(want), f"overtime break value {j}")
check(pos == len(printed),
      f"consumed {pos} of {len(printed)} values")

if failures:
    print(f"FAIL: {len(failures)} of {checks} "
          f"checks failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed "
      f"value matches the independent "
      f"recomputation (brute-force ordering of "
      f"all {prefixes} case prefixes for the "
      f"sequencing cost of all 1023 subsets vs "
      f"dp(mask,last); all 43947 set partitions "
      f"into <=4 rooms vs the partition DP, "
      f"printed rooms certified as a partition "
      f"with equipped cases only in equipped "
      f"rooms and each sequence optimal for its "
      f"set; heuristics resimulated "
      f"sequence-exact; rel. tol. 1e-6).")
print(f"printed values {len(printed)}; optimum "
      f"{opt_total:.2f} opening {opt_k} rooms "
      f"({opt_e} equipped) of 4.")
for eqflag, seq, ev in room_rows:
    print(("equipped " if eqflag else "standard ")
          + "room " + ",".join(str(i + 1)
                               for i in seq)
          + f": makespan {ev[1]:.0f} overtime "
          f"{ev[2]:.0f} cost {ev[0]:.2f}.")
for name, total, opened in heur_rows:
    print(f"{name}: {total:.2f} "
          f"(+{100 * (total / opt_total - 1):.2f}%) "
          f"opening {opened} rooms.")
labels = (["K cap"] * 4 + ["ot x"] * 5
          + ["weight x"] * 5 + ["fx x"] * 5
          + ["L"] * 4)
for lab, row in zip(labels, sweep_rows):
    print(f"{lab} {row[0]:g}: optimal {row[1]:.2f} "
          f"({row[2]:.0f} rooms, {row[3]:.0f} "
          f"equipped).")
print(f"fixed-fee break: 4 rooms below "
      f"{fx_break[0]:g} (at {fx_break[3]:g}: "
      f"{fx_break[4]:.2f}, {fx_break[5]:.0f} "
      f"rooms), {fx_break[2]:.0f} rooms at "
      f"{fx_break[0]:g} ({fx_break[1]:.2f}).")
print(f"overtime break: 4 rooms from "
      f"{ot_break[0]:g}/min ({ot_break[1]:.2f}); "
      f"at {ot_break[3]:g}/min "
      f"{ot_break[5]:.0f} rooms "
      f"({ot_break[4]:.2f}).")
