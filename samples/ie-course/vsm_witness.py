#!/usr/bin/env python3
"""Independent witness for vsm.m (Value Stream Mapping,
current and future state; Rother & Shook, Learning to
See; Little's law).

Independent routes, deliberately not the .m's float
code:
(1) Exact rational arithmetic: takt, effective cycles,
    capacities, utilisations, waits, lead times, PCE,
    RTY, kanban cards, inverse-design values and every
    sweep point are recomputed with fractions.Fraction
    from the raw scenario data, so no rounding path is
    shared with the interpreter's doubles. Identities
    (lead = wait + value-added, PCE + wait share = 1,
    line capacity * bottleneck cycle = available time,
    sum of waits = total wait) are checked as exact
    Fraction equalities, not to a tolerance.
(2) Hand cases worked by hand here:
      effective cycle: (10 + 600/100)/(0.8*0.9)
        = 16/0.72 = 200/9 = 22.222...
      Little: W 100 at 2/min -> 50 min.
      PCE: 60/3600 = 1/60.
      kanban: 100*0.5*1.2/10 = 6 cards exactly.
    Current state by hand: takt 27000/900 = 30 s;
      welding effective cycle (24 + 1800/300)
      /(0.85*0.96) = 30/0.816 = 36.7647 s, capacity
      734.4/day < demand 900, so the line cannot
      keep takt; three stations sit over takt.
      Inventories total 9000, wait 9000/900 = 10
      days, value-added 105 s, lead 270105 s,
      PCE 105/270105 = 0.03887%. At the real output
      rate 734.4/day Little gives 9000/734.4
      = 12.2549 days, longer than the demand-rate
      figure: the map understates lead time while
      the bottleneck starves demand.
    Future state by hand: every effective cycle
      below takt, bottleneck assembly
      (24 + 300/100)/(0.97*0.99) = 27/0.9603,
      capacity exactly 960.3/day; inventories 1650,
      wait 11/6 days, value-added 100 s, lead
      49600 s, PCE 100/49600 = 0.20161%.
(3) Discrete-event capacity simulation, exact
    Fractions, independent of the closed forms:
    parts released every takt into five single-server
    stations whose service times are the effective
    cycles (changeover/uptime/yield already folded
    in, so this tests capacity, not physical flow).
    Departure recursion d = max(release, previous
    departure) + service, station by station, 3000
    parts. In the primed second-day window
    [27000, 54000) the current line must complete
    exactly 734 parts (floor of its 734.4/day
    capacity, short of the 900 demanded) and the
    future line exactly 900 (demand met, departures
    spaced exactly one takt apart, flow time exactly
    the sum of effective cycles because no station
    queues when every service time is below takt).
    Current flow time of part 2000 must dwarf the
    future one: the queue in front of welding grows
    without bound at release rate 1/takt.
(4) Inverse design by bisection, not by the .m's
    closed forms: inventory for PCE 0.25% (future)
    and 0.10% (current) by bisecting PCE(W), and the
    welding changeover ceiling by bisecting
    effective-cycle(CO) = takt; all must match the
    printed values. Kanban card counts are checked
    as the smallest integers whose container total
    covers demand*replenishment*(1+safety), and the
    resulting maxima must equal the future inventory
    caps they are meant to enforce (200 and 450).
(5) Structural/decision checks: current bottleneck
    is welding (station 2), future bottleneck is
    assembly (station 4); current utilisation above
    1 at exactly 3 stations, future below 1 at all
    5; future lead time, inventory and operators
    below current, PCE, capacity and RTY above;
    largest current wait is the 2700-unit buffer
    before welding (3 days) -- inventory piles up
    in front of the bottleneck; sweeps monotone in
    the right direction and passing through the
    scenario point (demand 900 utilisation, total
    inventory 1650 lead/PCE, changeover 8 min and
    batch 100 effective cycles); smaller welding
    batches at unchanged changeover raise the
    effective cycle above takt, so batch cuts
    without SMED break the future state; at demand
    1000 three future stations fall over takt.

The .m is run twice through mr.run_source; streams
must be identical and every printed number checked
against the exact-rational stream. Prints PASS n/n.
"""
import os
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "vsm.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


AVAIL = 27000
DEMAND = 900
TAKT = Fr(AVAIL, DEMAND)
# cycle s, changeover min, batch, uptime, yield, operators
CUR = [(18, 60, 600, "0.90", "0.980", 1),
       (24, 30, 300, "0.85", "0.960", 2),
       (22, 45, 450, "0.92", "0.990", 1),
       (26, 10, 300, "0.95", "0.970", 3),
       (15, 5, 300, "0.98", "0.995", 1)]
FUT = [(18, 20, 200, "0.94", "0.990", 1),
       (21, 8, 100, "0.93", "0.990", 1),
       (20, 15, 150, "0.95", "0.995", 1),
       (24, 5, 100, "0.97", "0.990", 2),
       (17, 2, 100, "0.98", "0.995", 1)]
INV_CUR = [1800, 2700, 1350, 900, 450, 1800]
INV_FUT = [450, 300, 200, 150, 100, 450]


def eff(st):
    ct, co, batch, up, y, _ops = st
    return (ct + Fr(co * 60, batch)) / (Fr(up) * Fr(y))


def station_rows(stations):
    rows = []
    for st in stations:
        e = eff(st)
        rows += [st[0], st[1], st[2], Fr(st[3]), Fr(st[4]),
                 st[5], e, AVAIL / e, e / TAKT]
    return rows


def summary(stations):
    effs = [eff(st) for st in stations]
    va = sum(st[0] for st in stations)
    rty = Fr(1)
    for st in stations:
        rty *= Fr(st[4])
    bidx = max(range(5), key=lambda i: effs[i])
    line_cap = AVAIL / effs[bidx]
    ops = sum(st[5] for st in stations)
    out_rate = min(Fr(DEMAND), line_cap)
    return [va, rty, bidx + 1, effs[bidx], line_cap,
            DEMAND - line_cap,
            sum(1 for e in effs if e > TAKT), ops,
            out_rate, out_rate / ops,
            1 if line_cap >= DEMAND else 0,
            effs[bidx] / TAKT]


def flow(inv, va, out_rate):
    total = sum(inv)
    wait_s = total * TAKT
    lead_s = wait_s + va
    return (list(inv) + [Fr(x, DEMAND) for x in inv]
            + [total, Fr(total, DEMAND), lead_s,
               lead_s / AVAIL, Fr(va, lead_s),
               wait_s / lead_s, total / out_rate])


# (2) Hand cases and headline arithmetic.
check(eff((10, 10, 100, "0.8", "0.9", 1)) == Fr(200, 9),
      "hand effective cycle != 200/9")
check(Fr(100, 2) == 50 and Fr(60, 3600) == Fr(1, 60)
      and 100 * Fr("0.5") * Fr("1.2") / 10 == 6,
      "hand Little/PCE/kanban wrong")
check(TAKT == 30, "takt != 30 s")
eff_cur = [eff(st) for st in CUR]
eff_fut = [eff(st) for st in FUT]
check(eff_cur[1] == Fr(30) / (Fr("0.85") * Fr("0.96")),
      "welding current effective cycle wrong")
sum_cur = summary(CUR)
sum_fut = summary(FUT)
flow_cur = flow(INV_CUR, sum_cur[0], sum_cur[8])
flow_fut = flow(INV_FUT, sum_fut[0], sum_fut[8])
check(sum_cur[4] == Fr(7344, 10),
      f"current line capacity {sum_cur[4]} != 734.4")
check(sum_fut[4] == Fr(9603, 10),
      f"future line capacity {sum_fut[4]} != 960.3")
check(flow_cur[12] == 9000 and flow_cur[13] == 10
      and flow_cur[14] == 270105,
      "current inventory/wait/lead wrong")
check(flow_cur[16] == Fr(105, 270105),
      "current PCE wrong")
check(flow_cur[18] == Fr(9000) / Fr(7344, 10),
      "current actual-rate lead wrong")
check(flow_fut[12] == 1650 and flow_fut[13] == Fr(11, 6)
      and flow_fut[14] == 49600
      and flow_fut[16] == Fr(100, 49600),
      "future inventory/wait/lead/PCE wrong")

# (5) Decisions and structure.
check(sum_cur[2] == 2, "current bottleneck is not welding")
check(sum_fut[2] == 4, "future bottleneck is not assembly")
check(sum_cur[6] == 3 and sum_cur[10] == 0,
      "current over-takt count / demand flag wrong")
check(sum_fut[6] == 0 and sum_fut[10] == 1,
      "future over-takt count / demand flag wrong")
check(all(e > TAKT for e in
          (eff_cur[1], eff_cur[2], eff_cur[3]))
      and eff_cur[0] < TAKT and eff_cur[4] < TAKT,
      "current over-takt stations are not 2,3,4")
check(all(e < TAKT for e in eff_fut),
      "a future station is not below takt")
check(flow_fut[15] < flow_cur[15]
      and flow_fut[12] < flow_cur[12]
      and sum_fut[7] < sum_cur[7],
      "future lead/inventory/operators not below current")
check(flow_fut[16] > flow_cur[16]
      and sum_fut[4] > sum_cur[4]
      and sum_fut[1] > sum_cur[1],
      "future PCE/capacity/RTY not above current")
check(max(range(6), key=lambda j: INV_CUR[j]) == 1
      and flow_cur[7] == 3,
      "largest current buffer is not pre-welding 2700/3d")
check(flow_cur[18] > flow_cur[15],
      "actual-rate lead not above demand-rate lead")
check(sum_cur[8] == sum_cur[4] and sum_fut[8] == DEMAND,
      "output rates wrong (bottleneck vs demand)")
# (1) Exact identities.
for name, fl, sm in [("current", flow_cur, sum_cur),
                     ("future", flow_fut, sum_fut)]:
    check(fl[16] + fl[17] == 1, f"{name} PCE+wait share != 1")
    check(fl[14] == fl[13] * AVAIL + sm[0],
          f"{name} lead != wait + value-added")
    check(sum(fl[6:12]) == fl[13],
          f"{name} waits do not sum to total wait")
    check(sm[4] * sm[3] == AVAIL,
          f"{name} capacity*bottleneck cycle != available")
    check(fl[13] == Fr(fl[12], DEMAND),
          f"{name} Little wait != inventory/demand")

# (3) Discrete-event capacity simulation, exact.
def simulate(effs, n=3000):
    last_dep = [Fr(0)] * 5
    deps = []
    for k in range(n):
        t = k * TAKT
        for i in range(5):
            t = max(t, last_dep[i]) + effs[i]
            last_dep[i] = t
        deps.append(t)
    return deps


dep_cur = simulate(eff_cur)
dep_fut = simulate(eff_fut)
done_cur = sum(1 for d in dep_cur if AVAIL <= d < 2 * AVAIL)
done_fut = sum(1 for d in dep_fut if AVAIL <= d < 2 * AVAIL)
check(done_cur == 734,
      f"sim current completions day 2 = {done_cur} != 734")
check(done_fut == 900,
      f"sim future completions day 2 = {done_fut} != 900")
check(done_cur == int(sum_cur[4]),
      "sim current completions != floor(line capacity)")
flow2000_fut = dep_fut[1999] - 1999 * TAKT
check(flow2000_fut == sum(eff_fut),
      "sim future flow time != sum of effective cycles")
check(all(dep_fut[k + 1] - dep_fut[k] == TAKT
          for k in range(1000, 2000)),
      "sim future departures not spaced one takt apart")
flow2000_cur = dep_cur[1999] - 1999 * TAKT
check(flow2000_cur > 100 * flow2000_fut,
      "sim current queue does not dwarf future flow time")
check(all(dep_cur[k + 1] - dep_cur[k] == eff_cur[1]
          for k in range(1000, 2000)),
      "sim current departures not spaced by bottleneck cycle")

# Kanban loops: smallest covering integer cards.
KB = [(Fr("0.20"), Fr("0.10"), 50, 200),
      (Fr("0.45"), Fr("0.10"), 90, 450)]
kb_rows = []
for repl, safety, container, cap in KB:
    exact = DEMAND * repl * (1 + safety) / container
    cards = -(-exact.numerator // exact.denominator)
    check((cards - 1) * container
          < DEMAND * repl * (1 + safety) <= cards * container,
          "kanban cards not the smallest covering integer")
    check(cards * container == cap,
          "kanban max inventory != future cap")
    kb_rows += [repl, safety, container, exact, cards,
                cards * container, 1]
check(kb_rows[5] == INV_FUT[2] and kb_rows[12] == INV_FUT[5],
      "kanban maxima do not match future inventory caps")

# (4) Inverse design: exact + bisection.
va_cur, va_fut = sum_cur[0], sum_fut[0]
w_2day = (2 * AVAIL - va_fut) / TAKT
w_pce_fut = (va_fut / Fr("0.0025") - va_fut) / TAKT
w_pce_cur = (va_cur / Fr("0.001") - va_cur) / TAKT
check(w_pce_fut == 1330 and w_pce_cur == Fr(6993, 2),
      "inventory for PCE targets wrong")
fw = Fr(FUT[1][3]) * Fr(FUT[1][4])
co_max_min = (TAKT * fw - FUT[1][0]) * FUT[1][2] / 60
check(co_max_min == Fr(2207, 200),
      f"welding changeover ceiling {co_max_min} != 11.035")
eff_990 = Fr(AVAIL, 990)
ct_max_990 = eff_990 * fw - Fr(FUT[1][1] * 60, FUT[1][2])
takt_1000 = Fr(AVAIL, 1000)
over_1000 = sum(1 for e in eff_fut if e > takt_1000)
check(over_1000 == 3, "future stations over takt at 1000 != 3")
check(w_2day > flow_fut[12] > w_pce_fut,
      "future inventory not between 2-day and PCE caps")


def bisect(f, target, lo, hi):
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# PCE(W) decreasing in W: bisect on -PCE.
w_bis = bisect(lambda w: -(va_fut / (w * TAKT + va_fut)),
               -0.0025, 0.0, 10000.0)
check(abs(w_bis - float(w_pce_fut)) < 1e-6,
      "bisection inventory for PCE 0.25% != closed form")
w_bis_cur = bisect(lambda w: -(va_cur / (w * TAKT + va_cur)),
                   -0.001, 0.0, 20000.0)
check(abs(w_bis_cur - float(w_pce_cur)) < 1e-6,
      "bisection inventory for PCE 0.10% != closed form")
co_bis = bisect(
    lambda co: (FUT[1][0] + co * 60 / FUT[1][2])
    / (float(FUT[1][3]) * float(FUT[1][4])),
    float(TAKT), 0.0, 60.0)
check(abs(co_bis - float(co_max_min)) < 1e-9,
      "bisection changeover ceiling != closed form")
lead_bis = bisect(lambda w: float(w * TAKT + va_fut),
                  float(2 * AVAIL), 0.0, 10000.0)
check(abs(lead_bis - float(w_2day)) < 1e-6,
      "bisection inventory for 2-day lead != closed form")

# Sweeps, exact, with monotonicity and scenario points.
dem_sweep = []
for d in [700, 800, 900, 1000, 1100]:
    tk = Fr(AVAIL, d)
    dem_sweep += [tk, sum_fut[3] / tk]
check(all(dem_sweep[2 * i] > dem_sweep[2 * i + 2]
          for i in range(4)), "takt sweep not decreasing")
check(all(dem_sweep[2 * i + 1] < dem_sweep[2 * i + 3]
          for i in range(4)), "utilisation sweep not increasing")
check(dem_sweep[5] == sum_fut[11],
      "demand sweep misses scenario utilisation at 900")
inv_sweep = []
for w in [9000, 6000, 3000, 1650, 1000, 500]:
    lead = w * TAKT + va_fut
    inv_sweep += [lead / AVAIL, Fr(va_fut, lead)]
check(all(inv_sweep[2 * i] > inv_sweep[2 * i + 2]
          for i in range(5)), "inventory lead sweep not decreasing")
check(all(inv_sweep[2 * i + 1] < inv_sweep[2 * i + 3]
          for i in range(5)), "inventory PCE sweep not increasing")
check(inv_sweep[6] == flow_fut[15]
      and inv_sweep[7] == flow_fut[16],
      "inventory sweep misses future point at 1650")
co_sweep = [eff((FUT[1][0], co, FUT[1][2], FUT[1][3],
                 FUT[1][4], 1))
            for co in [30, 20, 10, 8, 5, 0]]
check(all(co_sweep[i] > co_sweep[i + 1] for i in range(5)),
      "changeover sweep not decreasing")
check(co_sweep[3] == eff_fut[1],
      "changeover sweep misses future point at 8 min")
check(co_sweep[0] > TAKT > co_sweep[3],
      "changeover sweep does not cross takt")
batch_sweep = [eff((FUT[1][0], FUT[1][1], b, FUT[1][3],
                    FUT[1][4], 1))
               for b in [300, 200, 100, 50, 25]]
check(all(batch_sweep[i] < batch_sweep[i + 1]
          for i in range(4)), "batch sweep not increasing")
check(batch_sweep[2] == eff_fut[1],
      "batch sweep misses future point at 100")
check(batch_sweep[3] > TAKT and batch_sweep[4] > TAKT,
      "batch 50/25 without SMED should break takt")

# Expected printed stream (245), exact values floated.
expected = [480, 30, 450, AVAIL, DEMAND, TAKT]
expected += [Fr(200, 9), 50, Fr(1, 60), 6]
expected += station_rows(CUR) + sum_cur + flow_cur
expected += station_rows(FUT) + sum_fut + flow_fut
expected += [flow_cur[15] - flow_fut[15],
             1 - flow_fut[15] / flow_cur[15],
             flow_cur[12] - flow_fut[12],
             1 - Fr(flow_fut[12], flow_cur[12]),
             flow_fut[16] / flow_cur[16],
             sum_fut[4] - sum_cur[4],
             sum_fut[4] / sum_cur[4] - 1,
             sum_cur[7] - sum_fut[7],
             sum_fut[1] - sum_cur[1]]
expected += kb_rows
expected += [w_2day, w_2day - flow_fut[12], w_pce_fut,
             flow_fut[12] - w_pce_fut, w_pce_cur,
             flow_cur[12] - w_pce_cur, co_max_min,
             co_max_min - FUT[1][1], ct_max_990, eff_990,
             sum_fut[4] - DEMAND,
             (sum_fut[4] - DEMAND) / DEMAND,
             takt_1000, over_1000]
expected += dem_sweep + inv_sweep + co_sweep + batch_sweep
expected += [va_fut, 1, Fr(0), Fr(0), Fr(0), Fr(0), Fr(0),
             Fr(0), Fr(0), Fr(0), Fr(0), 1, 1]
expected = [float(x) for x in expected]
check(len(expected) == 245,
      f"expected stream {len(expected)} != 245")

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

print("VSM: takt 30 s, demand 900/day; current eff cycles "
      f"{[round(float(e), 2) for e in eff_cur]} bottleneck "
      f"welding cap {float(sum_cur[4]):.1f}/day "
      f"(shortfall {float(sum_cur[5]):.1f}, 3 over takt), "
      f"inventory 9000 wait 10.00 d VA 105 s lead "
      f"{float(flow_cur[15]):.4f} d PCE "
      f"{float(flow_cur[16]) * 100:.4f}% (actual-rate lead "
      f"{float(flow_cur[18]):.4f} d), RTY "
      f"{float(sum_cur[1]) * 100:.2f}%, ops 8, "
      f"{float(sum_cur[9]):.1f} units/op-day; future eff "
      f"{[round(float(e), 2) for e in eff_fut]} bottleneck "
      f"assembly cap {float(sum_fut[4]):.1f}/day "
      f"(headroom {float(sum_fut[4] - DEMAND):.1f} = "
      f"{float((sum_fut[4] - DEMAND) / DEMAND) * 100:.2f}%), "
      f"inventory 1650 wait {float(flow_fut[13]):.4f} d "
      f"VA 100 s lead {float(flow_fut[15]):.4f} d PCE "
      f"{float(flow_fut[16]) * 100:.4f}% "
      f"(x{float(flow_fut[16] / flow_cur[16]):.2f}), RTY "
      f"{float(sum_fut[1]) * 100:.2f}%, ops 6, "
      f"{float(sum_fut[9]):.1f} units/op-day; lead cut "
      f"{float(flow_cur[15] - flow_fut[15]):.4f} d "
      f"({float(1 - flow_fut[15] / flow_cur[15]) * 100:.2f}%), "
      f"inventory cut 7350 "
      f"({float(1 - Fr(1650, 9000)) * 100:.2f}%); kanban "
      f"{float(kb_rows[3]):.2f}->{kb_rows[4]} cards max 200, "
      f"FG {float(kb_rows[10]):.2f}->{kb_rows[11]} cards "
      f"max 450; inverse: W for 2 d lead "
      f"{float(w_2day):.2f} (slack "
      f"{float(w_2day - 1650):.2f}), W for PCE 0.25% "
      f"{float(w_pce_fut):.0f} (extra cut "
      f"{float(1650 - w_pce_fut):.0f}), W for PCE 0.10% "
      f"current {float(w_pce_cur):.1f}, welding CO ceiling "
      f"{float(co_max_min):.3f} min, cycle ceiling for "
      f"990/day {float(ct_max_990):.2f} s; sim day-2 "
      f"completions current {done_cur} future {done_fut}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
