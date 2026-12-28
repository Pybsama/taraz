#!/usr/bin/env python3
"""Independent witness for mpsatp.m (master production
schedule with available-to-promise: LFL/FOQ/POQ lot-sizing
of the MPS from forecast + booked orders, projected
available balance, APICS discrete ATP and cumulative ATP,
sequential order promising against discrete buckets,
demand/planning time fences, rough-cut capacity check).

Why not MRP or plain lot-sizing: mrp.m explodes a given MPS
through a bill of material and lotsize.m costs lot rules on
one item; neither builds the MPS from forecast/orders nor
promises customer orders against ATP.

Independent routes, deliberately different from the .m:
(1) Every printed number recomputed in pure Python from the
    textbook definitions: demand inside the demand time
    fence is booked orders only, outside it is
    max(forecast, orders); PAB recursion with safety stock;
    discrete ATP bucket = MPS receipt minus booked orders
    until the week before the next receipt (first bucket
    also carries on-hand); cumulative ATP recursion.
(2) Bucket conservation and the cumulative-ATP trap checked
    as identities: sum of discrete buckets equals
    OH + sum(MPS) - sum(CO); cumulative ATP in week 1
    exceeds bucket 1 by exactly week 2 booked orders.
(3) Order promising replayed with a dict of buckets and an
    explicit consumption order (due bucket, then earlier
    nearest-first, split at most one week late, otherwise
    reject whole); buckets never go negative and promised
    plus remaining equals initial ATP.
(4) Feasibility verdicts re-derived: POQ is the cheapest
    policy on inventory cost but overloads capacity, FOQ is
    the cheapest feasible of the three; FOQ lots 250/300
    are cheaper still and infeasible, so the cost frontier
    is capacity-bound, not inventory-bound.
(5) Structural checks: PAB never below safety stock under
    any policy, verdict pattern of the six requests and
    the three fence changes, utilisation peak below 1 for
    the chosen MPS.

The .m is run twice through mr.run_source; the two printed
streams must be identical and every printed number checked.
Prints PASS n/n.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "mpsatp.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


T = 10
F = [80, 90, 100, 110, 120, 130, 120, 110, 100, 90]
CO = [95, 85, 70, 60, 45, 30, 15, 5, 0, 0]
OH, SS, DTF, PTF = 60, 20, 2, 5
SETUP, HOLD = 500.0, 1.2
FOQ_LOT, POQ_P = 200, 3
RUN_H, SETUP_H, CAP = 0.8, 8.0, 180.0

# Demand: inside DTF booked orders only, outside max(F, CO).
D = [CO[t] if t < DTF else max(F[t], CO[t]) for t in range(T)]


def plan(rule, param=1):
    """MPS/PAB by walking weeks with an inventory ledger."""
    mps, pab, stock = [], [], OH
    for t in range(T):
        shortfall = D[t] + SS - stock
        if shortfall <= 0:
            qty = 0
        elif rule == "LFL":
            qty = shortfall
        elif rule == "FOQ":
            qty = math.ceil(shortfall / param) * param
        else:  # POQ covers param weeks of demand
            qty = max(shortfall,
                      sum(D[t:t + param]) + SS - stock)
        stock = stock + qty - D[t]
        mps.append(qty)
        pab.append(stock)
    return mps, pab


def loads(mps):
    return [RUN_H * q + (SETUP_H if q > 0 else 0.0) for q in mps]


def policy_row(rule, param=1):
    mps, pab = plan(rule, param)
    setups = sum(1 for q in mps if q > 0)
    ld = loads(mps)
    return dict(mps=mps, pab=pab, setups=setups,
                sum_pab=sum(pab), setup_cost=setups * SETUP,
                hold_cost=HOLD * sum(pab),
                total=setups * SETUP + HOLD * sum(pab),
                peak=max(ld), tot_load=sum(ld),
                over=sum(1 for x in ld if x > CAP),
                excess=sum(max(0.0, x - CAP) for x in ld),
                ending=pab[-1], load=ld)


policies = [policy_row("LFL"), policy_row("FOQ", FOQ_LOT),
            policy_row("POQ", POQ_P)]
chosen = policies[1]

# Discrete ATP buckets keyed by receipt week (APICS).
receipt_weeks = [t for t in range(T) if chosen["mps"][t] > 0]
buckets = {}
for i, t in enumerate(receipt_weeks):
    end = receipt_weeks[i + 1] if i + 1 < len(receipt_weeks) else T
    buckets[t] = chosen["mps"][t] - sum(CO[t:end])
if 0 in buckets:
    buckets[0] += OH
else:
    buckets[0] = OH - sum(CO[:receipt_weeks[0]])
atp = [buckets.get(t, 0) for t in range(T)]

cum, run = [], OH
for t in range(T):
    run += chosen["mps"][t] - CO[t]
    cum.append(run)

expected = [T, OH, SS, DTF, PTF, SETUP, HOLD, FOQ_LOT, POQ_P,
            RUN_H, SETUP_H, CAP]
expected += F + CO + D
for pol in policies:
    expected += pol["mps"] + pol["pab"]
    expected += [pol["setups"], pol["sum_pab"],
                 pol["setup_cost"], pol["hold_cost"],
                 pol["total"], pol["peak"], pol["tot_load"],
                 pol["over"], pol["excess"], pol["ending"]]
expected += chosen["load"]
expected += [x / CAP for x in chosen["load"]]
expected += atp + cum

# Order promising replay on a dict of remaining buckets.
requests = [(50, 2), (40, 2), (100, 5), (200, 7), (300, 8),
            (60, 7)]  # (qty, due week 1-based)
rem = dict(buckets)
verdicts, promised = [], 0
for qty, due1 in requests:
    due = due1 - 1
    avail = sum(v for t, v in rem.items() if t <= due)
    short = qty - min(qty, avail)
    late_qty, late_week, verdict = 0, 0, 1
    on_time = min(qty, avail)
    if short > 0:
        future = [t for t in sorted(rem)
                  if t > due and rem[t] > 0]
        fw = future[0] if future else None
        late_week = fw + 1 if fw is not None else 0
        if fw is not None and fw - due <= 1 and rem[fw] >= short:
            verdict, late_qty = 2, short
        else:
            verdict, on_time = 0, 0
    if verdict > 0:
        need = on_time
        for t in [due] + list(range(due - 1, -1, -1)):
            take = min(need, rem.get(t, 0))
            if t in rem:
                rem[t] -= take
            need -= take
        check(need == 0, f"promising consumption short {need}")
        if late_qty:
            rem[late_week - 1] -= late_qty
        promised += qty
    verdicts.append(verdict)
    expected += [qty, due1, avail, on_time, late_qty, late_week,
                 verdict, sum(rem.values())]
rem_row = [rem.get(t, 0) for t in range(T)]
expected += rem_row

# Time-fence change requests.
changes = [(1, 50), (4, 50), (9, 100)]
chg_verdicts = []
for week, delta in changes:
    t = week - 1
    zone = 1 if week <= DTF else (2 if week <= PTF else 3)
    before = chosen["load"][t]
    after = before + delta * RUN_H
    added = 0.0
    if chosen["mps"][t] == 0:
        after += SETUP_H
        added = SETUP
    if zone == 1:
        verdict = 0
    elif zone == 2:
        verdict = 2 if after <= CAP else 0
    else:
        verdict = 1 if after <= CAP else 2
    chg_verdicts.append(verdict)
    expected += [week, delta, zone, before, after, CAP - before,
                 added, verdict]

# FOQ lot-size sensitivity.
sens = []
for lot in (100, 150, 200, 250, 300):
    row = policy_row("FOQ", lot)
    sens.append(row)
    expected += [lot, row["setups"], row["total"], row["peak"],
                 row["over"], row["ending"]]

IDENT_IDX = len(expected)
expected += [0.0] * 5

# (2) Conservation and the cumulative-ATP trap.
check(sum(atp) == OH + sum(chosen["mps"]) - sum(CO),
      "discrete ATP conservation")
check(cum[-1] == sum(atp), "cumulative end != discrete sum")
check(cum[0] - atp[0] == CO[1],
      f"cum week1 excess {cum[0] - atp[0]} != week2 orders {CO[1]}")
check(D[:DTF] == CO[:DTF] and D[DTF] == max(F[DTF], CO[DTF]),
      "demand time fence demand rule")

# (4) Feasibility frontier.
check(policies[2]["total"] < policies[1]["total"]
      < policies[0]["total"], "policy cost order POQ<FOQ<LFL")
check(policies[2]["over"] > 0 and policies[1]["over"] == 0
      and policies[0]["over"] == 0,
      "POQ infeasible, FOQ/LFL feasible")
check(sens[3]["total"] < sens[2]["total"] and sens[3]["over"] > 0,
      "lot 250 cheaper but infeasible")
check(sens[4]["total"] < sens[2]["total"] and sens[4]["over"] > 0,
      "lot 300 cheaper but infeasible")
check(max(chosen["load"]) / CAP < 1.0, "chosen peak util >= 1")

# (5) Structural checks.
for name, pol in zip(("LFL", "FOQ", "POQ"), policies):
    check(min(pol["pab"]) >= SS, f"{name} PAB below safety stock")
check(verdicts == [1, 2, 1, 1, 0, 1],
      f"promising verdicts {verdicts}")
check(chg_verdicts == [0, 2, 1],
      f"fence verdicts {chg_verdicts}")
check(all(v >= 0 for v in rem.values()), "negative ATP bucket")
check(promised + sum(rem.values()) == sum(atp),
      "promised + remaining != initial ATP")
check(sum(chosen["mps"]) - sum(D) == chosen["ending"] - OH,
      "MPS/demand/ending balance")

# Run the .m twice through Taraz and check every number.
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
    if idx >= IDENT_IDX:
        check(abs(got) < 1e-9, f"identity[{idx}] {got} not ~0")
    else:
        check(close(got, want),
              f"printed[{idx}] {got} != {want}")

print(f"MPSATP: demand {sum(D)} over {T}wk; LFL cost "
      f"{policies[0]['total']:.0f} peak {policies[0]['peak']:.0f}h; "
      f"FOQ200 cost {policies[1]['total']:.0f} peak "
      f"{policies[1]['peak']:.0f}h ({100 * policies[1]['peak'] / CAP:.1f}% util) "
      f"MPS {chosen['mps']}; POQ cost {policies[2]['total']:.0f} "
      f"but peak {policies[2]['peak']:.0f}h, {policies[2]['over']} "
      f"overload wk, {policies[2]['excess']:.0f} excess h; "
      f"discrete ATP {atp} sum {sum(atp)}, cumATP end {cum[-1]}; "
      f"promising verdicts {verdicts}, promised {promised}, "
      f"remaining {sum(rem.values())} {rem_row}; "
      f"fence verdicts {chg_verdicts}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
