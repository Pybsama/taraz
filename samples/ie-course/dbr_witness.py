#!/usr/bin/env python3
"""Independent witness for dbr.m (Theory of Constraints,
drum-buffer-rope scheduling and throughput accounting;
Goldratt, The Goal).

Independent routes, deliberately not the .m's float code:
(1) Exact rational arithmetic: capacities, utilisations,
    throughput accounting (T, NP, ROI, productivity,
    turns), buffer/rope/shipping times, penetrations,
    the drum schedule, every elevation option, the
    product mix and every sweep point are recomputed
    with fractions.Fraction from the raw scenario data.
    Identities (NP = T - OE, drum minutes = units x CCR
    cycle, used + idle = 450, zone counts = 6) are
    checked as exact Fraction equalities.
(2) Hand cases worked by hand here:
      T/unit = 850 - 510 = 340; CCR capacity
      450/4.5 = 100/day < demand 120, so throughput is
      100, T/day = 34000, NP = 34000 - 18000 = 16000,
      lost throughput 20 x 340 = 6800/day.
      Constraint buffer 225 min = 50 CCR units, rope
      offset 225 min = half a day; quoted lead
      225 + 90 + 180 = 495 min = 1.1 days, WIP by
      Little 100 x 1.1 = 110 units.
      Drum: 190 units x 4.5 = 855 CCR minutes = 1.9
      days; tightest slack 22.5 min (order 2).
      Mix: T/CCR-min P = 360/4.5 = 80, Q = 260/2.6 =
      100, so Q first: Q 90 (234 min) + P 48 (216 min)
      = 450 exactly, T = 40680; ranking by T/unit
      gives P 70 + Q 51, T = 38460, a 2220/day loss.
(3) SciPy optimisation, independent of the .m's greedy
    and enumeration: scipy.optimize.linprog (HiGHS)
    for the fractional mix bound and
    scipy.optimize.milp for the integer mix optimum;
    both must return T = 40680 at P 48, Q 90.  A plain
    Python enumeration of all 71 x 91 mixes agrees.
(4) Discrete-event simulation, exact Fractions,
    independent of the closed forms: six single-server
    stations, departure recursion station by station.
    Push release at the demand rate (every 3.75 min)
    versus rope release at the drum rate (every
    4.5 min, 225 min ahead of the drum).  Both complete
    exactly 100 units in the primed window [450, 900)
    -- the CCR, not the release policy, sets
    throughput -- but push WIP and flow time grow
    without bound while rope flow time is constant at
    236.2 min (225 buffer + 11.2 downstream of release)
    and rope WIP stays near 53 units.  Improving the
    non-constraint cutting station in the same
    simulation changes completions by exactly zero.
(5) Inverse design by bisection, not the .m's closed
    forms: CCR process time for capacity 120
    (3.75 min), CCR overtime minutes for capacity 120
    at 4.5 min/unit (90 min), buffer size at which a
    job with 60 min remaining hits the red boundary
    penetration 2/3 (180 min, a sweep point), and the
    break-even OE (34000, a sweep point).
(6) Structural/decision checks: CCR is station 3 and
    the only station over 100% at demand; buffer zones
    split 2/2/2 with the two red jobs expedited and
    zone boundaries at exactly 1/3 and 2/3 falling in
    yellow and red; all five drum orders on time with
    rope releases starting half a day before the drum;
    elevation ranking E > C > B > D > A by NP, option A
    (non-constraint) delta exactly zero, three options
    meet demand, parallel machine payback 750 days;
    sweeps monotone and passing through the scenario
    point (demand 120 capped at 100, CCR 4.5 -> 100,
    buffer 225 penetration 11/15, OE 18000 -> NP
    16000), throughput flat above demand 100 in the
    demand sweep and flat at demand 120 once the CCR
    process time reaches 3.6 in the process sweep.

The .m is run twice through mr.run_source; streams
must be identical and every printed number checked
against the exact-rational stream. Prints PASS n/n.
"""
import os
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "dbr.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


AVAIL = Fr(450)
DEMAND = Fr(120)
PRICE, TVC = Fr(850), Fr(510)
T_UNIT = PRICE - TVC
OE, INV_I, DAYS = Fr(18000), Fr(420000), Fr(250)
PROC = [Fr("2.0"), Fr("2.5"), Fr("4.5"), Fr("3.0"),
        Fr("2.2"), Fr("1.5")]
CCR = 2
CCR_CAP = AVAIL / PROC[CCR]
THR = min(DEMAND, CCR_CAP)
T_DAY = THR * T_UNIT
NP_DAY = T_DAY - OE
BATCH = 20
UP_LEAD = BATCH * (PROC[0] + PROC[1])
C_BUFFER = Fr(225)
DOWN_LEAD = BATCH * (PROC[3] + PROC[4] + PROC[5])
S_BUFFER = Fr(180)
QUOTED = C_BUFFER + BATCH * PROC[CCR] + S_BUFFER

# (2) Hand cases and headline arithmetic.
check(T_UNIT == 340 and CCR_CAP == 100 and THR == 100,
      "hand T/unit, CCR capacity or throughput wrong")
check(T_DAY == 34000 and NP_DAY == 16000
      and (DEMAND - THR) * T_UNIT == 6800,
      "hand T/day, NP or lost throughput wrong")
check(C_BUFFER / PROC[CCR] == 50 and QUOTED == 495
      and QUOTED / AVAIL == Fr(11, 10)
      and THR * QUOTED / AVAIL == 110,
      "hand buffer units / quoted lead / WIP wrong")
check(UP_LEAD == 90 and DOWN_LEAD == 134
      and C_BUFFER - UP_LEAD == 135
      and S_BUFFER - DOWN_LEAD == 46,
      "hand buffer decomposition wrong")
check(Fr(360) / Fr("4.5") == 80 and Fr(150, 225) == Fr(2, 3),
      "hand T/CCR-min or penetration wrong")
check(NP_DAY * DAYS / INV_I == Fr(200, 21),
      "ROI/year != 200/21")
check(T_DAY / OE == Fr(17, 9)
      and T_DAY * DAYS / INV_I == Fr(425, 21),
      "productivity or inventory turns wrong")

# (6) Structure of the line.
caps = [AVAIL / p for p in PROC]
check(caps == [225, 180, 100, 150, Fr(2250, 11), 300],
      f"station capacities {caps} wrong")
check(max(range(6), key=lambda i: PROC[i]) == CCR,
      "CCR is not station 3")
check([i for i in range(6) if DEMAND > caps[i]] == [CCR],
      "a non-CCR station is over 100% at demand")
check(all(THR < caps[i] for i in range(6) if i != CCR),
      "a non-CCR station binds at drum throughput")
station_rows = []
for i in range(6):
    station_rows += [PROC[i], caps[i], DEMAND / caps[i],
                     THR / caps[i], AVAIL - DEMAND * PROC[i],
                     1 if i == CCR else 0]

summary = [CCR + 1, CCR_CAP, THR, 0, DEMAND - THR, T_DAY, OE,
           NP_DAY, NP_DAY * DAYS, NP_DAY * DAYS / INV_I,
           T_DAY / OE, T_DAY * DAYS / INV_I,
           T_UNIT / PROC[CCR], THR / CCR_CAP, 0,
           (DEMAND - THR) * T_UNIT]
buffers = [BATCH, UP_LEAD, C_BUFFER, C_BUFFER - UP_LEAD,
           C_BUFFER / AVAIL, C_BUFFER / PROC[CCR], C_BUFFER,
           C_BUFFER / AVAIL, DOWN_LEAD, S_BUFFER,
           S_BUFFER - DOWN_LEAD, S_BUFFER / AVAIL,
           S_BUFFER / PROC[CCR], BATCH * PROC[CCR], QUOTED,
           QUOTED / AVAIL, THR * QUOTED / AVAIL]

# Buffer management.
REMAINING = [200, 160, 140, 90, 60, 20]


def zone(pen):
    return 1 if pen < Fr(1, 3) else 2 if pen < Fr(2, 3) else 3


check(zone(Fr(1, 3)) == 2 and zone(Fr(2, 3)) == 3
      and zone(Fr(0)) == 1 and zone(Fr(1)) == 3,
      "zone boundaries wrong")
pens = [1 - Fr(r) / C_BUFFER for r in REMAINING]
zones = [zone(p) for p in pens]
check(zones == [1, 1, 2, 2, 3, 3], f"zones {zones} != 2/2/2")
check(pens[4] == Fr(11, 15), "scenario penetration != 11/15")
buffer_rows = []
for r, p, z in zip(REMAINING, pens, zones):
    buffer_rows += [r, p, z, 1 if z == 3 else 0]
buffer_rows += [zones.count(1), zones.count(2), zones.count(3),
                max(pens), sum(pens) / 6]

# Drum schedule.
UNITS = [30, 45, 25, 50, 40]
DUE = [360, 540, 720, 900, 1080]
drum_rows = []
start = Fr(0)
slacks = []
for u, due in zip(UNITS, DUE):
    ccr_min = u * PROC[CCR]
    finish = start + ccr_min
    slack = due - (finish + S_BUFFER)
    slacks.append(slack)
    drum_rows += [u, ccr_min, start, finish, due, slack,
                  start - C_BUFFER, 1 if slack >= 0 else 0]
    start = finish
check(sum(UNITS) == 190 and start == 855
      and start / AVAIL == Fr(19, 10),
      "drum totals wrong")
check(min(slacks) == Fr(45, 2) and all(s >= 0 for s in slacks),
      "drum slacks wrong / an order is late")
check(drum_rows[6] == -225, "first rope release != -225")
drum_rows += [sum(UNITS), start, start / AVAIL, min(slacks), 0,
              start + S_BUFFER, Fr(-225) / AVAIL]

# Elevation options.
OPTS = [(30000, 0, 450, Fr("4.5"), 150),
        (20000, 200, 450, Fr("3.9"), 150),
        (0, 1200, 570, Fr("4.5"), 150),
        (600000, 6000, 900, Fr("4.5"), 150),
        (20000, 800, 510, Fr("3.9"), 150)]
opt_rows = []
opt_np = []
for inv, extra, avail_o, proc_o, other in OPTS:
    cap_o = Fr(avail_o) / proc_o
    thr_o = min(cap_o, Fr(other), DEMAND)
    t_o = thr_o * T_UNIT
    np_o = t_o - (OE + extra)
    delta = np_o - NP_DAY
    payback = Fr(inv) / delta if inv > 0 and delta > 0 else Fr(0)
    code = 2 if thr_o >= DEMAND else 1 if cap_o <= other else 3
    opt_np.append(np_o)
    opt_rows += [inv, extra, cap_o, thr_o, t_o, np_o, delta,
                 payback, code, thr_o * proc_o / avail_o,
                 1 if thr_o >= DEMAND else 0, DEMAND - thr_o]
check(opt_np[0] == NP_DAY, "non-constraint option moved NP")
check(sorted(range(5), key=lambda o: -opt_np[o]) == [4, 2, 1, 3, 0],
      f"elevation ranking wrong: {[float(x) for x in opt_np]}")
check(opt_rows[3 * 12 + 7] == 750, "parallel payback != 750 d")
check(sum(1 for o in range(5) if opt_rows[o * 12 + 10]) == 3,
      "options meeting demand != 3")
check(opt_rows[4 * 12 + 5] == 22000
      and opt_rows[4 * 12 + 6] == 6000,
      "option E NP/delta wrong")
check(opt_rows[1 * 12 + 3] == Fr(1500, 13),
      "option B throughput != 1500/13")
opt_rows += [5, max(opt_np), max(opt_np) - NP_DAY, 3, 1]

# Product mix: exact, enumeration, SciPy.
MIX = [(900, 540, Fr("4.5"), 70), (650, 390, Fr("2.6"), 90)]
mix_rows = []
for price, tvc, ccr_min, cap_d in MIX:
    t_p = price - tvc
    mix_rows += [price, tvc, t_p, ccr_min, t_p / ccr_min, cap_d,
                 cap_d * ccr_min]
check(mix_rows[4] == 80 and mix_rows[11] == 100,
      "T/CCR-min ranking wrong")
t_p, t_q = Fr(360), Fr(260)
q_g, p_g = 90, int((AVAIL - 90 * MIX[1][2]) / MIX[0][2])
used_g = p_g * MIX[0][2] + q_g * MIX[1][2]
t_g = p_g * t_p + q_g * t_q
p_u, q_u = 70, int((AVAIL - 70 * MIX[0][2]) / MIX[1][2])
used_u = p_u * MIX[0][2] + q_u * MIX[1][2]
t_u = p_u * t_p + q_u * t_q
check((p_g, q_g, used_g, t_g) == (48, 90, 450, 40680),
      "greedy by T/CCR-min wrong")
check((p_u, q_u, t_u) == (70, 51, 38460),
      "greedy by T/unit wrong")
enum_best = max((p * 360 + q * 260, p, q)
                for p in range(71) for q in range(91)
                if Fr("4.5") * p + Fr("2.6") * q <= AVAIL)
check(enum_best == (40680, 48, 90), f"enumeration {enum_best}")
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
lp = linprog(c=[-360, -260], A_ub=[[4.5, 2.6]], b_ub=[450],
             bounds=[(0, 70), (0, 90)], method="highs")
check(lp.success and abs(-lp.fun - 40680) < 1e-6,
      f"SciPy LP bound {-lp.fun if lp.success else lp.message}")
mi = milp(c=[-360, -260], integrality=[1, 1],
          bounds=Bounds([0, 0], [70, 90]),
          constraints=LinearConstraint([[4.5, 2.6]], -1e18, 450))
check(mi.success and abs(-mi.fun - 40680) < 1e-6
      and abs(mi.x[0] - 48) < 1e-6 and abs(mi.x[1] - 90) < 1e-6,
      f"SciPy MILP optimum {mi.x if mi.success else mi.message}")
mix_rows += [q_g, p_g, used_g, AVAIL - used_g, t_g, 70 - p_g, 0]
mix_rows += [p_u, q_u, used_u, AVAIL - used_u, t_u, 0, 90 - q_u]
lp_bound = 90 * t_q + (AVAIL - 90 * MIX[1][2]) / MIX[0][2] * t_p
mix_rows += [t_g - t_u, (t_g - t_u) / t_u, 48, 90, Fr(40680),
             used_g, lp_bound, lp_bound - 40680]
check(t_g - t_u == 2220 and lp_bound == 40680,
      "mix delta or LP bound wrong")

# Sweeps, exact, monotone, through the scenario point.
dem_sweep = []
for d in [80, 100, 110, 120, 140]:
    thr_s = min(Fr(d), CCR_CAP)
    dem_sweep += [thr_s, thr_s * T_UNIT - OE]
check(dem_sweep[6] == 100 and dem_sweep[7] == NP_DAY,
      "demand sweep misses scenario point")
check(dem_sweep[0] < dem_sweep[2] == dem_sweep[4]
      == dem_sweep[6] == dem_sweep[8],
      "demand sweep not capped flat at CCR capacity")
proc_sweep = []
for p in ["5.0", "4.5", "4.0", "3.9", "3.6", "3.0"]:
    cap_s = AVAIL / Fr(p)
    proc_sweep += [cap_s, min(cap_s, DEMAND)]
check(proc_sweep[2] == 100 and proc_sweep[3] == 100,
      "process sweep misses scenario point")
check(all(proc_sweep[2 * i] < proc_sweep[2 * i + 2]
          for i in range(5)), "capacity sweep not increasing")
check(proc_sweep[9] == proc_sweep[11] == DEMAND,
      "throughput sweep not flat at demand from 3.6")
buf_sweep = []
for b in [90, 135, 180, 225, 270, 360]:
    buf_sweep += [1 - Fr(60, b), Fr(b) / PROC[CCR]]
check(buf_sweep[6] == Fr(11, 15) and buf_sweep[7] == 50,
      "buffer sweep misses scenario point")
check(buf_sweep[4] == Fr(2, 3), "buffer 180 not red boundary")
oe_sweep = [T_DAY - o for o in [12000, 18000, 24000, 34000]]
check(oe_sweep == [22000, 16000, 10000, 0], "OE sweep wrong")

# (5) Inverse design by bisection.
def bisect(f, target, lo, hi):
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


proc_need = bisect(lambda p: -450.0 / p, -120.0, 1.0, 10.0)
check(abs(proc_need - 3.75) < 1e-9,
      "bisection CCR process for demand != 3.75")
ot_need = bisect(lambda m: (450.0 + m) / 4.5, 120.0, 0.0, 450.0)
check(abs(ot_need - 90.0) < 1e-9,
      "bisection overtime for demand != 90 min")
buf_need = bisect(lambda b: 1 - 60.0 / b, 2 / 3, 61.0, 1000.0)
check(abs(buf_need - 180.0) < 1e-6,
      "bisection red-boundary buffer != 180")
oe_be = bisect(lambda o: -(34000.0 - o), 0.0, 0.0, 100000.0)
check(abs(oe_be - 34000.0) < 1e-6,
      "bisection break-even OE != 34000")

# (4) Discrete-event simulation, exact Fractions.
def simulate(release, procs, n=2000, drum=None):
    last_dep = [Fr(-10**9)] * len(procs)
    deps = []
    for k in range(n):
        t = release(k)
        for i, p in enumerate(procs):
            t = max(t, last_dep[i])
            if i == CCR and drum is not None:
                # Primed constraint buffer: the CCR follows
                # the drum schedule and cannot start a unit
                # before its drum time, even though rope
                # releases began 225 min earlier and the
                # buffer holds units ready to consume.
                t = max(t, drum(k))
            t = t + p
            last_dep[i] = t
        deps.append(t)
    return deps


push = simulate(lambda k: k * Fr(15, 4), PROC)
rope = simulate(lambda k: k * Fr(9, 2) - C_BUFFER, PROC,
                drum=lambda k: k * Fr(9, 2))
done_push = sum(1 for d in push if AVAIL <= d < 2 * AVAIL)
done_rope = sum(1 for d in rope if AVAIL <= d < 2 * AVAIL)
check(done_push == 100 and done_rope == 100,
      f"sim completions push {done_push} rope {done_rope} != 100")
flow_rope = [rope[k] - (k * Fr(9, 2) - C_BUFFER)
             for k in range(50, 2000)]
check(all(f == Fr(1181, 5) for f in flow_rope),
      "sim rope flow time not constant 236.2")
flow_push_1500 = push[1499] - 1499 * Fr(15, 4)
check(flow_push_1500 > 4 * Fr(1181, 5),
      "sim push flow time does not dwarf rope flow time")
t_probe = Fr(4500)
wip_push = (sum(1 for k in range(2000) if k * Fr(15, 4) <= t_probe)
            - sum(1 for d in push if d <= t_probe))
wip_rope = (sum(1 for k in range(2000)
                if k * Fr(9, 2) - C_BUFFER <= t_probe)
            - sum(1 for d in rope if d <= t_probe))
check(wip_rope <= 60, f"sim rope WIP {wip_rope} not capped")
check(wip_push > 3 * wip_rope,
      f"sim push WIP {wip_push} vs rope {wip_rope}")
# Non-constraint improvement in simulation: cutting 2.0 -> 1.0.
proc_fast_a = [Fr(1)] + PROC[1:]
push_fast = simulate(lambda k: k * Fr(15, 4), proc_fast_a)
done_fast = sum(1 for d in push_fast if AVAIL <= d < 2 * AVAIL)
check(done_fast == done_push,
      "sim non-constraint improvement changed completions")
# Option E in simulation: CCR setup cut 4.5 -> 3.9 plus
# 60 min overtime, so the working day is 510 min and the
# rope releases demand 120 over that day (every 4.25 min).
proc_elev = PROC[:2] + [Fr("3.9")] + PROC[3:]
rope_elev = simulate(lambda k: k * Fr(17, 4) - C_BUFFER, proc_elev,
                     drum=lambda k: k * Fr(17, 4))
done_elev = sum(1 for d in rope_elev if 510 <= d < 1020)
check(done_elev == 120,
      f"sim option-E completions {done_elev} != demand 120")
flow_elev = [rope_elev[k] - (k * Fr(17, 4) - C_BUFFER)
             for k in range(50, 2000)]
check(all(f == Fr(1178, 5) for f in flow_elev),
      "sim option-E flow time not constant 235.6")

# (1) Exact identities.
check(NP_DAY == T_DAY - OE and start == sum(UNITS) * PROC[CCR],
      "identity NP or drum minutes broken")
check(used_g + (AVAIL - used_g) == AVAIL
      and sum(zones.count(z) for z in (1, 2, 3)) == 6,
      "identity mix minutes or zone counts broken")
check(pens[0] + Fr(REMAINING[0]) / C_BUFFER == 1,
      "identity penetration + remaining fraction broken")

expected = [AVAIL, DEMAND, PRICE, TVC, T_UNIT, OE, INV_I, DAYS]
expected += [80, Fr(2, 3), 225, 16000]
expected += station_rows + summary + buffers
expected += buffer_rows + drum_rows + opt_rows + mix_rows
expected += dem_sweep + proc_sweep + buf_sweep + oe_sweep
expected += [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
expected = [float(x) for x in expected]
check(len(expected) == 308,
      f"expected stream {len(expected)} != 308")

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(abs(got - want) <= 1e-9 * max(1.0, abs(want)),
          f"printed[{idx}] {got} != {want}")

print("DBR/TOC: avail 450 min/day demand 120/day price 850 "
      "TVC 510 T/unit 340 OE 18000/day I 420000; stations "
      f"proc {[float(p) for p in PROC]} cap "
      f"{[round(float(c), 1) for c in caps]} CCR station 3 "
      "cap 100/day throughput 100 shortfall 20, T/day 34000 "
      "NP/day 16000 NP/yr 4000000 ROI/yr "
      f"{float(NP_DAY * DAYS / INV_I) * 100:.2f}% productivity "
      f"{float(T_DAY / OE):.4f} turns "
      f"{float(T_DAY * DAYS / INV_I):.2f} lost T 6800/day; "
      "constraint buffer 225 min = 50 units (upstream lead "
      "90 + protection 135), shipping buffer 180 min = 40 "
      "units (downstream 134 + 46), rope offset 225 min, "
      "quoted lead 495 min = 1.1 d, WIP 110; buffer zones "
      "2 green / 2 yellow / 2 red, max penetration "
      f"{float(max(pens)):.4f}; drum 190 units 855 CCR-min "
      "= 1.9 d, min slack 22.5 min, 0 late, first rope "
      "release -225 min; elevation NP/day A 16000 (delta 0) "
      f"B {float(opt_np[1]):.2f} C {float(opt_np[2]):.0f} "
      f"D {float(opt_np[3]):.0f} (payback 750 d) "
      f"E {float(opt_np[4]):.0f} best, delta 6000, payback "
      f"{float(opt_rows[4 * 12 + 7]):.2f} d, 3 options meet "
      "demand; mix T/CCR-min P 80 Q 100, greedy Q90+P48 "
      "T 40680 used 450/450 vs T/unit ranking P70+Q51 "
      "T 38460, delta 2220/day "
      f"({float((t_g - t_u) / t_u) * 100:.2f}%), LP=MILP="
      "enumeration 40680; sim day-2 completions push "
      f"{done_push} rope {done_rope} elevated {done_elev}, "
      f"WIP at 4500 min push {wip_push} rope {wip_rope}, "
      f"rope flow 236.2 min constant, push flow at unit "
      f"1500 {float(flow_push_1500):.1f} min")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
