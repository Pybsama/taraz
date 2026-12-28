#!/usr/bin/env python3
"""Independent checker for aggregate.m (aggregate-planning workflow).

Nothing here transliterates the .m loops:

* Level workforce comes from the cumulative-demand closed form
  W = max_t ceil((cumD_t - I0) / (prod * t)), not a feasibility scan.
* Chase cost is a closed form over the demand-implied workforce path
  (inventory is identically zero, so no simulation is needed).
* The mixed base workforce is re-searched over 1..200 workers (the
  .m searches 60..120), so the .m search range is itself checked.
* The decisive witness is exact: the full planning model -- integer
  workforce each month, hire/fire, regular production up to 20*W,
  overtime up to 25% of regular capacity, inventory balance, no
  stockouts -- is solved to proven optimality as a MILP with
  scipy.optimize.milp (HiGHS branch-and-bound). Every heuristic plan
  the .m prints must cost at least the MILP optimum, and the mixed
  plan's optimality gap is reported.

The .m script is run through Taraz (mr.run_source) and every printed
value is compared: exact for counts/workforces/inventories, 1e-6
relative for costs and percentages (the script prints %.10g).
"""
import math
import os
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Raw inputs, copied from aggregate.m (data only).
D = [1600, 1400, 1800, 2200, 2000, 1600]   # monthly demand, units
PROD = 20          # units per worker per month, regular time
W0, I0 = 80, 0     # initial workforce, initial inventory
WAGE, HIRE, FIRE = 2000, 800, 1200
HOLD, OT_COST, OT_FRAC = 20, 130, 0.25
T = len(D)

LABELS = [
    "total demand",
    "average monthly demand",
    "chase cost",
    "chase hires",
    "chase fires",
    "level workforce",
    "level cost",
    "level peak inventory",
    "level ending inventory",
    "mixed base workforce",
    "mixed cost",
    "mixed overtime units",
    "mixed peak inventory",
    "mixed ending inventory",
    "mixed saving vs chase (%)",
    "mixed saving vs level (%)",
    "mixed cost per unit of demand",
]
EXACT = {0, 3, 4, 5, 7, 8, 9, 11, 12, 13}  # 0-based rows, exact match


def plan_cost(workforce, use_overtime):
    """Cost one workforce path; None if it ever stocks out.

    Written as a fold over months with numpy cumulative sums for the
    inventory path when overtime is off; overtime months are resolved
    sequentially because overtime depends on the stock position.
    """
    workforce = np.asarray(workforce, dtype=float)
    changes = np.diff(np.concatenate(([W0], workforce)))
    hires = float(changes[changes > 0].sum())
    fires = float(-changes[changes < 0].sum())
    cost = WAGE * workforce.sum() + HIRE * hires + FIRE * fires
    regular = PROD * workforce
    if not use_overtime:
        inventory = I0 + np.cumsum(regular) - np.cumsum(D)
        if (inventory < 0).any():
            return None
        cost += HOLD * inventory.sum()
        return cost, hires, fires, 0.0, float(inventory.max()), \
            float(inventory[-1])
    inventory, ot_total, peak = float(I0), 0.0, 0.0
    for t in range(T):
        shortfall = D[t] - inventory - regular[t]
        ot = min(OT_FRAC * regular[t], shortfall) if shortfall > 0 else 0.0
        ot_total += ot
        inventory += regular[t] + ot - D[t]
        if inventory < 0:
            return None
        peak = max(peak, inventory)
        cost += OT_COST * ot + HOLD * inventory
    return cost, hires, fires, ot_total, peak, inventory


def independent():
    total = sum(D)

    # Chase: workforce = D/PROD each month, inventory identically 0.
    chase = plan_cost([d / PROD for d in D], use_overtime=False)
    assert chase is not None and chase[4] == 0 and chase[5] == 0

    # Level: cumulative-demand closed form for the smallest constant
    # workforce that never stocks out on regular time alone.
    cum = np.cumsum(D)
    level_w = int(max(math.ceil((cum[t] - I0) / (PROD * (t + 1)))
                      for t in range(T)))
    level = plan_cost([level_w] * T, use_overtime=False)
    assert level is not None
    assert plan_cost([level_w - 1] * T, use_overtime=False) is None

    # Mixed: cheapest constant base workforce + overtime, searched
    # over 1..200 (wider than the .m range 60..120).
    mixed_w, mixed = min(
        ((w, plan_cost([w] * T, use_overtime=True))
         for w in range(1, 201)
         if plan_cost([w] * T, use_overtime=True) is not None),
        key=lambda pair: pair[1][0])

    return [
        total, total / T,
        chase[0], chase[1], chase[2],
        level_w, level[0], level[4], level[5],
        mixed_w, mixed[0], mixed[3], mixed[4], mixed[5],
        100.0 * (chase[0] - mixed[0]) / chase[0],
        100.0 * (level[0] - mixed[0]) / level[0],
        mixed[0] / total,
    ], chase[0], level[0], mixed[0]


def milp_optimum():
    """Exact optimum of the full model, integer workforce per month.

    Variables per month: [W, hire, fire, q_regular, q_overtime, inv].
    Production may idle below capacity; overtime is capped at 25% of
    regular capacity; inventory balance forbids stockouts.
    """
    n = 6 * T
    c = np.zeros(n)
    integrality = np.zeros(n)
    ub = np.full(n, np.inf)
    for t in range(T):
        c[6 * t:6 * t + 6] = [WAGE, HIRE, FIRE, 0, OT_COST, HOLD]
        integrality[6 * t] = 1
        ub[6 * t] = 200
    rows, lo, hi = [], [], []

    def add(coefs, lower, upper):
        row = np.zeros(n)
        for idx, val in coefs:
            row[idx] = val
        rows.append(row)
        lo.append(lower)
        hi.append(upper)

    for t in range(T):
        w, h, f, qr, qo, inv = (6 * t + i for i in range(6))
        if t == 0:
            add([(w, 1), (h, -1), (f, 1)], W0, W0)
            add([(inv, 1), (qr, -1), (qo, -1)], I0 - D[t], I0 - D[t])
        else:
            add([(w, 1), (h, -1), (f, 1), (6 * (t - 1), -1)], 0, 0)
            add([(inv, 1), (6 * (t - 1) + 5, -1), (qr, -1), (qo, -1)],
                -D[t], -D[t])
        add([(qr, 1), (w, -PROD)], -np.inf, 0)
        add([(qo, 1), (w, -OT_FRAC * PROD)], -np.inf, 0)
    result = milp(c, integrality=integrality,
                  bounds=Bounds(np.zeros(n), ub),
                  constraints=LinearConstraint(np.array(rows), lo, hi))
    assert result.status == 0, result.message  # HiGHS: optimal
    workforce = [round(result.x[6 * t]) for t in range(T)]
    return result.fun, workforce


def main():
    expected, chase_cost, level_cost, mixed_cost = independent()
    with open(os.path.join(HERE, "aggregate.m"), encoding="utf-8") as fh:
        printed = [float(v) for v in run_source(fh.read()).output]
    assert len(printed) == len(expected), (len(printed), len(expected))

    print(f"{'#':>2}  {'quantity':<36} {'Taraz (.m)':>16} "
          f"{'independent':>16}")
    for i, (label, got, want) in enumerate(zip(LABELS, printed, expected)):
        print(f"{i + 1:>2}  {label:<36} {got:>16.10g} {want:>16.10g}")
        if i in EXACT:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} vs {want}"

    optimum, opt_workforce = milp_optimum()
    for name, cost in [("chase", chase_cost), ("level", level_cost),
                       ("mixed", mixed_cost)]:
        assert cost >= optimum - 1e-6, (name, cost, optimum)
    gap_pct = 100.0 * (mixed_cost - optimum) / optimum
    print(f"Exact MILP optimum (HiGHS): {optimum:.10g} with workforce "
          f"path {opt_workforce}; mixed plan gap {gap_pct:.4f}% above "
          f"optimum, chase {100.0 * (chase_cost - optimum) / optimum:.4f}%, "
          f"level {100.0 * (level_cost - optimum) / optimum:.4f}%.")
    assert gap_pct < 1.0
    print(f"PASS: {len(expected)}/{len(expected)} printed values match the "
          f"independent recomputation (rel. tol. 1e-6, counts exact); "
          f"all three plans >= exact MILP optimum.")


if __name__ == "__main__":
    main()
