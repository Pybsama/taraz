#!/usr/bin/env python3
"""Independent witness for mrp.m (multi-level MRP lot sizing).

The instance data (MPS, BOM usage matrix, on-hand, safety
stock, lead times, FOQ lot multiples, setup/holding costs,
scheduled receipts, POQ period) are parsed out of mrp.m and
cross-checked against the constants below, so the script and
this witness cannot silently disagree about the instance.
Everything printed is then recomputed independently:

* low-level codes, cumulative lead times and explosion
  coefficients by memoised recursion over the BOM parents
  (the .m script uses a single forward pass);
* the three MRP plans (LFL, FOQ, POQ with P = 3) item by item
  in low-level-code order, with the FOQ rounding done in exact
  integer arithmetic and the POQ cover quantity derived by
  simulating the future balance from safety stock and taking
  its worst shortfall (the .m script takes the largest prefix
  excess of gross over scheduled receipts);
* pegging of the shared component E, all setup/holding costs,
  the LFL-baseline savings and the best-policy choice. The end item A is lot-for-lot
under every rule (FOQ lot multiple 1, exempt from POQ).

On top of matching every printed value, the printed record of
the chosen policy is validated from scratch, using only the
printed numbers and the raw data: the inventory balance
equation in every item-week, net requirements from gross /
previous PAB / scheduled receipts, the lot-sizing rule from
the printed net and gross rows, gross requirements of every
component exploded from the printed parent releases (and the
end item's gross equal to the MPS), planned releases equal to
planned receipts shifted by the lead time, PAB never below
safety stock, and the action list equal to the nonzero
release cells in release-week then item order with receipt
week = release week + lead time. Quantities, counts, weeks
and ids are integers and are compared exactly; costs, shares
and percentages to 1e-9 relative (the script prints %.10g).
The .m script is run through Taraz (mr.run_source).
"""
import math
import os
import re
import sys
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against mrp.m. Items
# 0..5 are A..F; weeks 0..9 are weeks 1..10.
N_ITEMS = 6
HORIZON = 10
POQ_P = 3
MPS = [0, 0, 0, 0, 0, 20, 0, 30, 0, 25]
USAGE = [[0, 2, 1, 0, 0, 0],
         [0, 0, 0, 3, 2, 0],
         [0, 0, 0, 0, 2, 4],
         [0, 0, 0, 0, 0, 0],
         [0, 0, 0, 0, 0, 0],
         [0, 0, 0, 0, 0, 0]]
ONHAND = [5, 10, 4, 50, 30, 20]
SAFETY = [0, 5, 0, 10, 10, 0]
LEAD = [1, 2, 1, 2, 1, 2]
LOT = [1, 20, 40, 150, 120, 50]
SETUP = [200, 250, 200, 300, 250, 250]
HOLD = [2.0, 1.0, 0.8, 0.2, 0.3, 0.15]
SCHED = [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
         [0, 0, 20, 0, 0, 0, 0, 0, 0, 0],
         [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
         [0, 40, 0, 0, 0, 0, 0, 0, 0, 0],
         [0, 0, 50, 0, 0, 0, 0, 0, 0, 0],
         [0, 30, 0, 0, 0, 0, 0, 0, 0, 0]]
NAMES = "ABCDEF"


def parse_m_data(source):
    """Extract every input datum from the .m source."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return int(re.search(rf"\b{name}\s*=\s*(\d+)\s*;",
                             code).group(1))

    def row(name, cast):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [cast(v) for v in body.split()]

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [[int(float(v)) for v in part.split()]
                for part in body.split(";") if part.split()]

    return (scalar("n_items"), scalar("horizon"),
            scalar("poq_p"), row("mps", int), matrix("usage"),
            row("onhand", int), row("safety", int),
            row("lead", int), row("lot", int),
            row("setup_cost", int), row("hold_cost", float),
            matrix("sched"))


def parents(i):
    return [p for p in range(N_ITEMS) if USAGE[p][i] > 0]


@lru_cache(maxsize=None)
def llc(i):
    ps = parents(i)
    return 0 if not ps else 1 + max(llc(p) for p in ps)


@lru_cache(maxsize=None)
def cum_lead(i):
    ps = parents(i)
    return LEAD[i] + (max(cum_lead(p) for p in ps) if ps else 0)


@lru_cache(maxsize=None)
def coeff(i):
    if i == 0:
        return 1
    return sum(coeff(p) * USAGE[p][i] for p in parents(i))


def plan(policy):
    """One MRP plan. Returns dict of item-by-week tables
    (gross, net, rec, rel, pab), the pegging matrix and the
    expedited quantity. Items are planned in low-level-code
    order, so a shared component sees all its parents first."""
    gross = [[0] * HORIZON for _ in range(N_ITEMS)]
    gross[0] = MPS[:]
    net = [[0] * HORIZON for _ in range(N_ITEMS)]
    rec = [[0] * HORIZON for _ in range(N_ITEMS)]
    rel = [[0] * HORIZON for _ in range(N_ITEMS)]
    pab = [[0] * HORIZON for _ in range(N_ITEMS)]
    peg = [[0] * N_ITEMS for _ in range(N_ITEMS)]
    expedited = 0
    for i in sorted(range(N_ITEMS), key=lambda j: (llc(j), j)):
        prev = ONHAND[i]
        for t in range(HORIZON):
            avail = prev + SCHED[i][t]
            need = gross[i][t] + SAFETY[i] - avail
            if need > 0:
                net[i][t] = need
                if policy == 1 or (policy == 3 and i == 0):
                    rec[i][t] = need
                elif policy == 2:
                    rec[i][t] = -(-need // LOT[i]) * LOT[i]
                else:
                    # Balance from safety stock over the cover
                    # window; the worst shortfall below safety
                    # is the extra quantity to order now.
                    balance = SAFETY[i]
                    worst = SAFETY[i]
                    for u in range(t + 1,
                                   min(HORIZON, t + POQ_P)):
                        balance += SCHED[i][u] - gross[i][u]
                        worst = min(worst, balance)
                    rec[i][t] = need + max(0, SAFETY[i] - worst)
            pab[i][t] = avail + rec[i][t] - gross[i][t]
            prev = pab[i][t]
            if rec[i][t] > 0:
                r = t - LEAD[i]
                if r >= 0:
                    rel[i][r] += rec[i][t]
                else:
                    expedited += rec[i][t]
        for comp in range(N_ITEMS):
            if USAGE[i][comp] > 0:
                for t in range(HORIZON):
                    qty = rel[i][t] * USAGE[i][comp]
                    gross[comp][t] += qty
                    peg[i][comp] += qty
    return {"gross": gross, "net": net, "rec": rec, "rel": rel,
            "pab": pab, "peg": peg, "expedited": expedited}


def policy_rows(policy, pl):
    """Expected printed rows for one policy, plus its total
    cost. Each row is (label, value, exact)."""
    rows = [(f"policy {policy} id", policy, True)]
    tot_orders = tot_setup = tot_hold = 0
    min_margin = None
    end_inv = 0
    pab_sum = 0
    for i in range(N_ITEMS):
        orders = sum(1 for t in range(HORIZON)
                      if pl["rec"][i][t] > 0)
        item_setup = orders * SETUP[i]
        item_hold = HOLD[i] * sum(pl["pab"][i])
        tag = f"policy {policy} item {NAMES[i]}"
        rows += [
            (f"{tag} planned orders", orders, True),
            (f"{tag} total gross", sum(pl["gross"][i]), True),
            (f"{tag} total net", sum(pl["net"][i]), True),
            (f"{tag} total planned receipts",
             sum(pl["rec"][i]), True),
            (f"{tag} total planned releases",
             sum(pl["rel"][i]), True),
            (f"{tag} ending PAB", pl["pab"][i][-1], True),
            (f"{tag} average PAB",
             sum(pl["pab"][i]) / HORIZON, False),
            (f"{tag} setup cost", item_setup, True),
            (f"{tag} holding cost", item_hold, False),
            (f"{tag} total cost", item_setup + item_hold, False),
        ]
        tot_orders += orders
        tot_setup += item_setup
        tot_hold += item_hold
        end_inv += pl["pab"][i][-1]
        pab_sum += sum(pl["pab"][i])
        margin = min(pl["pab"][i][t] - SAFETY[i]
                     for t in range(HORIZON))
        min_margin = margin if min_margin is None \
            else min(min_margin, margin)
    total = tot_setup + tot_hold
    peg_b, peg_c = pl["peg"][1][4], pl["peg"][2][4]
    rows += [
        (f"policy {policy} total planned orders",
         tot_orders, True),
        (f"policy {policy} total setup cost", tot_setup, True),
        (f"policy {policy} total holding cost", tot_hold, False),
        (f"policy {policy} total cost", total, False),
        (f"policy {policy} expedited quantity",
         pl["expedited"], True),
        (f"policy {policy} min PAB - safety", min_margin, True),
        (f"policy {policy} total ending inventory",
         end_inv, True),
        (f"policy {policy} average total PAB",
         pab_sum / HORIZON, False),
        (f"policy {policy} cost per MPS unit",
         total / sum(MPS), False),
        (f"policy {policy} E pegged from B", peg_b, True),
        (f"policy {policy} E pegged from C", peg_c, True),
        (f"policy {policy} E pegged total", peg_b + peg_c, True),
        (f"policy {policy} E B share (%)",
         100 * peg_b / (peg_b + peg_c), False),
    ]
    return rows, total


def validate_printed_record(printed, at, policy):
    """Validate the printed chosen-policy record from scratch.
    `at` is the index of the chosen policy id; returns the
    number of invariant checks performed. Uses only printed
    numbers plus the raw data, not the recomputed plan."""
    assert int(printed[at]) == policy
    at += 1
    tables = {}
    for name in ("gross", "net", "sched", "rec", "rel", "pab"):
        tables[name] = [[int(printed[at + i * HORIZON + t])
                         for t in range(HORIZON)]
                        for i in range(N_ITEMS)]
        at += N_ITEMS * HORIZON
    checks = 0
    gross, net = tables["gross"], tables["net"]
    sched, rec = tables["sched"], tables["rec"]
    rel, pab = tables["rel"], tables["pab"]
    assert sched == SCHED
    checks += 1
    # End-item gross is the MPS; component gross explodes from
    # the printed parent releases through the BOM.
    assert gross[0] == MPS
    checks += 1
    for comp in range(1, N_ITEMS):
        for t in range(HORIZON):
            want = sum(rel[p][t] * USAGE[p][comp]
                       for p in parents(comp))
            assert gross[comp][t] == want, (comp, t)
            checks += 1
    for i in range(N_ITEMS):
        prev = ONHAND[i]
        for t in range(HORIZON):
            # Net requirement and inventory balance.
            assert net[i][t] == max(
                0, gross[i][t] + SAFETY[i] - prev - sched[i][t]), \
                (i, t, "net")
            assert pab[i][t] == prev + sched[i][t] + rec[i][t] \
                - gross[i][t], (i, t, "balance")
            assert pab[i][t] >= SAFETY[i], (i, t, "safety")
            checks += 3
            # Lot-sizing rule from the printed net/gross rows.
            if net[i][t] == 0:
                assert rec[i][t] == 0, (i, t, "lot")
            elif policy == 1 or (policy == 3 and i == 0):
                assert rec[i][t] == net[i][t], (i, t, "lot")
            elif policy == 2:
                assert rec[i][t] % LOT[i] == 0
                assert net[i][t] <= rec[i][t] \
                    < net[i][t] + LOT[i], (i, t, "lot")
            else:
                balance = SAFETY[i]
                worst = SAFETY[i]
                for u in range(t + 1, min(HORIZON, t + POQ_P)):
                    balance += sched[i][u] - gross[i][u]
                    worst = min(worst, balance)
                assert rec[i][t] == net[i][t] \
                    + max(0, SAFETY[i] - worst), (i, t, "lot")
            checks += 1
            prev = pab[i][t]
        # Releases are receipts shifted by the lead time, with
        # nothing released before week 1.
        for t in range(HORIZON):
            want = rec[i][t + LEAD[i]] \
                if t + LEAD[i] < HORIZON else 0
            assert rel[i][t] == want, (i, t, "offset")
            checks += 1
        assert all(rec[i][t] == 0 for t in range(LEAD[i])), \
            (i, "expedited")
        checks += 1
    # Action list: nonzero release cells, release-week then
    # item order, receipt week = release week + lead time.
    n_actions = int(printed[at])
    at += 1
    actions = []
    for _ in range(n_actions):
        actions.append(tuple(int(printed[at + k])
                             for k in range(4)))
        at += 4
    want_actions = [(i + 1, t + 1, t + 1 + LEAD[i], rel[i][t])
                    for t in range(HORIZON)
                    for i in range(N_ITEMS) if rel[i][t] > 0]
    assert actions == want_actions, (actions, want_actions)
    checks += 1 + len(actions)
    assert int(printed[at]) == min(a[1] for a in actions)
    assert int(printed[at + 1]) == max(a[2] for a in actions)
    checks += 2
    return checks, actions


def main():
    with open(os.path.join(HERE, "mrp.m"), encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (
        N_ITEMS, HORIZON, POQ_P, MPS, USAGE, ONHAND, SAFETY,
        LEAD, LOT, SETUP, HOLD, SCHED), \
        "mrp.m data differs from the witness constants"

    cum_lt = max(cum_lead(i) for i in range(N_ITEMS))
    first_mps = next(t + 1 for t in range(HORIZON) if MPS[t] > 0)
    expected = [
        ("items", N_ITEMS, True),
        ("horizon (weeks)", HORIZON, True),
        ("POQ period P (weeks)", POQ_P, True),
        ("total MPS quantity", sum(MPS), True),
    ]
    expected += [(f"MPS week {t + 1}", MPS[t], True)
                 for t in range(HORIZON)]
    for p in range(N_ITEMS):
        for c in range(N_ITEMS):
            if USAGE[p][c] > 0:
                expected += [
                    (f"BOM edge {NAMES[p]}->{NAMES[c]} parent",
                     p + 1, True),
                    (f"BOM edge {NAMES[p]}->{NAMES[c]} component",
                     c + 1, True),
                    (f"BOM edge {NAMES[p]}->{NAMES[c]} qty per",
                     USAGE[p][c], True),
                ]
    expected += [(f"explosion coefficient {NAMES[i]}",
                  coeff(i), True) for i in range(N_ITEMS)]
    for i in range(N_ITEMS):
        tag = f"item {NAMES[i]}"
        expected += [
            (f"{tag} low-level code", llc(i), True),
            (f"{tag} cumulative lead time", cum_lead(i), True),
            (f"{tag} on-hand", ONHAND[i], True),
            (f"{tag} safety stock", SAFETY[i], True),
            (f"{tag} lead time (weeks)", LEAD[i], True),
            (f"{tag} FOQ lot multiple", LOT[i], True),
            (f"{tag} setup cost", SETUP[i], True),
            (f"{tag} holding cost", HOLD[i], False),
            (f"{tag} total scheduled receipts",
             sum(SCHED[i]), True),
        ]
    expected += [
        ("cumulative lead time (weeks)", cum_lt, True),
        ("first MPS week", first_mps, True),
        ("first MPS slack over cum. lead + 1",
         first_mps - (cum_lt + 1), True),
    ]

    plans = {policy: plan(policy) for policy in (1, 2, 3)}
    totals = {}
    for policy in (1, 2, 3):
        rows, totals[policy] = policy_rows(policy, plans[policy])
        expected += rows
    best = min(totals, key=lambda p: (totals[p], p))
    runner = min(totals[p] for p in totals if p != best)
    expected += [
        ("FOQ saving over LFL", totals[1] - totals[2], False),
        ("FOQ saving over LFL (%)",
         100 * (1 - totals[2] / totals[1]), False),
        ("POQ saving over LFL", totals[1] - totals[3], False),
        ("POQ saving over LFL (%)",
         100 * (1 - totals[3] / totals[1]), False),
        ("best policy", best, True),
        ("best total cost", totals[best], False),
        ("runner-up total cost", runner, False),
        ("runner-up margin over best", runner - totals[best],
         False),
        ("runner-up margin over best (%)",
         100 * (runner / totals[best] - 1), False),
        ("chosen policy", best, True),
    ]
    pl = plans[best]
    for name in ("gross", "net"):
        expected += [(f"chosen {name} {NAMES[i]} week {t + 1}",
                      pl[name][i][t], True)
                     for i in range(N_ITEMS)
                     for t in range(HORIZON)]
    expected += [(f"chosen sched {NAMES[i]} week {t + 1}",
                  SCHED[i][t], True)
                 for i in range(N_ITEMS) for t in range(HORIZON)]
    for name in ("rec", "rel", "pab"):
        expected += [(f"chosen {name} {NAMES[i]} week {t + 1}",
                      pl[name][i][t], True)
                     for i in range(N_ITEMS)
                     for t in range(HORIZON)]
    actions = [(i + 1, t + 1, t + 1 + LEAD[i], pl["rel"][i][t])
               for t in range(HORIZON) for i in range(N_ITEMS)
               if pl["rel"][i][t] > 0]
    expected.append(("action list orders", len(actions), True))
    for item, rel_wk, rec_wk, qty in actions:
        tag = f"action item {NAMES[item - 1]} release {rel_wk}"
        expected += [(f"{tag} item", item, True),
                     (f"{tag} release week", rel_wk, True),
                     (f"{tag} receipt week", rec_wk, True),
                     (f"{tag} quantity", qty, True)]
    expected += [
        ("first release week", min(a[1] for a in actions), True),
        ("last receipt week", max(a[2] for a in actions), True),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), \
        (len(printed), len(expected))
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-9,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    # The printed chosen record, validated from scratch. Its
    # policy id sits just before the six record matrices.
    record_at = len(expected) - (1 + 6 * N_ITEMS * HORIZON
                                 + 1 + 4 * len(actions) + 2)
    invariant_checks, printed_actions = validate_printed_record(
        printed, record_at, best)
    assert printed_actions == actions

    names = {1: "LFL", 2: "FOQ", 3: "POQ"}
    print(f"{'policy':<6} {'orders':>6} {'setup':>9} "
          f"{'holding':>9} {'total':>10} {'vs LFL':>9}")
    for policy in (1, 2, 3):
        orders = sum(1 for i in range(N_ITEMS)
                     for t in range(HORIZON)
                     if plans[policy]["rec"][i][t] > 0)
        setup = sum(SETUP[i] for i in range(N_ITEMS)
                    for t in range(HORIZON)
                    if plans[policy]["rec"][i][t] > 0)
        holding = sum(HOLD[i] * sum(plans[policy]["pab"][i])
                      for i in range(N_ITEMS))
        print(f"{names[policy]:<6} {orders:>6} {setup:>9.10g} "
              f"{holding:>9.10g} {totals[policy]:>10.10g} "
              f"{totals[1] - totals[policy]:>9.10g}")
    print("Chosen action list (item, release week, receipt "
          "week, quantity):")
    for item, rel_wk, rec_wk, qty in actions:
        print(f"  {NAMES[item - 1]}  release {rel_wk:>2}  "
              f"receipt {rec_wk:>2}  qty {qty}")
    print(f"PASS: {len(expected)}/{len(expected)} printed "
          f"values match the independent recomputation "
          f"(recursive LLC/cumulative-lead/coefficients, three "
          f"MRP plans rebuilt in low-level-code order, integer "
          f"FOQ rounding, POQ cover by future-balance shortfall; "
          f"quantities/counts/weeks exact, costs/shares rel. "
          f"tol. 1e-9), plus {invariant_checks} invariant "
          f"checks on the printed chosen record (balance, net, "
          f"lot rule, BOM explosion, lead-time offset, safety "
          f"stock, action list).")
    print(f"Best policy {best} ({names[best]}) total "
          f"{totals[best]:.10g} vs LFL {totals[1]:.10g} "
          f"(saving {totals[1] - totals[best]:.10g} = "
          f"{100 * (1 - totals[best] / totals[1]):.4g}%) and "
          f"runner-up {runner:.10g}; cumulative lead time "
          f"{cum_lt} weeks, first MPS week {first_mps}, "
          f"expedited quantity 0 under all three policies, "
          f"PAB >= safety stock in every item-week.")


if __name__ == "__main__":
    main()
