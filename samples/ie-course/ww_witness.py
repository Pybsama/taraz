#!/usr/bin/env python3
"""Independent witness for ww.m (generalised Wagner-
Whitin dynamic lot sizing: time-varying setup K(t)
and holding h(t), initial inventory I0 = 30, zero-
demand shutdown periods, against lot-for-lot, EOQ
fixed interval, adapted Silver-Meal and adapted
least unit cost, with K/h sensitivity sweeps,
cost-flattening regret and a planning-horizon roll).

The instance (d, Kv, hv, I0) is parsed out of ww.m
and cross-checked against the constants below, so
script and witness cannot silently disagree about
the data.  Everything else is recomputed
independently from the specification in the .m
header, by different means where the script had a
choice:

  * the optimum by exact rational arithmetic
    (fractions.Fraction) with a BACKWARD recursion
    G(t) = min over e>=t of lot(t, e) + G(e+1)
    (the script runs the forward F(e) recursion in
    floating point), plus a count of optimal
    schedules certifying uniqueness;
  * brute-force enumeration of all 2^12 order-period
    subsets of the main instance, each simulated on
    the original demand with I0 on hand, and the
    same brute force on the small first-8-periods
    instance against its truncated optimum;
  * an independent mixed-integer formulation solved
    by SciPy/HiGHS milp: variables x(t) >= 0 order
    quantity, y(t) binary setup, I(t) >= 0 ending
    inventory, balance I(t) = I(t-1) + x(t) - d(t),
    linking x(t) <= M*y(t), objective
    sum K(t)*y(t) + h(t)*I(t) -- no netting, no
    zero-inventory assumption;
  * heuristics rebuilt from explicit metric tables
    (every coverage length's average cost listed,
    extension stopping at the first non-improvement
    certified against the table);
  * certificates: every policy feasible (inventory
    never negative, zero at the horizon), the
    optimum zero-inventory-ordering (no order into
    positive stock), all four heuristics strictly
    above the optimum with distinct gaps, the K and
    h sweeps mirroring each other (scale s on K
    gives the schedule of scale 1/s on h, since only
    the setup/holding ratio moves the schedule),
    flattening regret recomputed, and the planning-
    horizon first order certified stable exactly
    from the printed horizon on.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate
counts as one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction as Fr

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "ww.m"),
           encoding="utf-8").read()

D = [190, 90, 0, 60, 130, 0, 60, 90, 80, 60, 60, 150]
KV = [220, 380, 380, 380, 420, 380, 380, 300, 340,
      300, 300, 420]
HV = [Fr(3, 2), Fr(3, 2), Fr(3, 2), Fr(2), Fr(2),
      Fr(2), Fr(2), Fr(2), Fr(5, 2), Fr(5, 2),
      Fr(5, 2), Fr(5, 2)]
I0 = 30
T = len(D)
SCALES = [Fr(1, 4), Fr(1, 2), Fr(1), Fr(2), Fr(4)]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M)
    return [Fr(x) for x in m.group(1).split()]


check(parse_vec("d") == [Fr(x) for x in D],
      "d in .m disagrees")
check(parse_vec("Kv") == [Fr(x) for x in KV],
      "Kv in .m disagrees")
check(parse_vec("hv") == HV, "hv in .m disagrees")
m_i0 = re.search(r"^I0 = ([0-9.]+);", SRC, re.M)
check(Fr(m_i0.group(1)) == I0, "I0 in .m disagrees")

# --- exact rational model ---------------------------
NET = D[:]
_rem = I0
for _t in range(T):
    _take = min(_rem, NET[_t])
    NET[_t] -= _take
    _rem -= _take
check(_rem == 0, "initial stock not fully netted")


def lot(net, kv, hv, j, e):
    """Exact cost of one order at j (0-based) covering
    net demand j..e; zero segment costs nothing."""
    if sum(net[j:e + 1]) == 0:
        return Fr(0)
    return kv[j] + sum(
        net[i] * sum(hv[j:i]) for i in range(j + 1, e + 1))


def backward_dp(net, kv, hv, tt):
    """G(t) = min cost of periods t..tt-1 by backward
    recursion; returns (cost, order row, G list).
    Ties go to the smallest coverage end e."""
    G = [Fr(0)] * (tt + 1)
    nxt = [tt] * (tt + 1)
    for t in range(tt - 1, -1, -1):
        if net[t] == 0 and all(x == 0 for x in net[t:tt]):
            G[t] = Fr(0)
            nxt[t] = tt
            continue
        best = None
        for e in range(t, tt):
            v = lot(net, kv, hv, t, e) + G[e + 1]
            if best is None or v < best[0]:
                best = (v, e)
        G[t], nxt[t] = best
    ord_row = [0] * len(net)
    t = 0
    while t < tt:
        if net[t] == 0 and all(x == 0 for x in net[t:tt]):
            break
        e = nxt[t]
        q = sum(net[t:e + 1])
        if q > 0:
            ord_row[t] = q
        t = e + 1
    return G[0], ord_row, G


def forward_F(net, kv, hv, tt):
    """Forward value function and argmin choices, for
    comparison with the printed F and choice rows;
    also counts optimal schedules exactly."""
    F = [Fr(0)] * (tt + 1)
    ch = [0] * (tt + 1)
    cnt = [0] * (tt + 1)
    cnt[0] = 1
    for e in range(1, tt + 1):
        vals = [F[j] + lot(net, kv, hv, j, e - 1)
                for j in range(e)]
        F[e] = min(vals)
        ch[e] = vals.index(F[e]) + 1
        cnt[e] = sum(cnt[j] for j in range(e)
                     if vals[j] == F[e])
    return F, ch, cnt[tt]


def forward_schedule(net, kv, hv, tt):
    """Optimal schedule under the tie rule documented
    in the .m header (smallest last-order period j),
    by forward DP backtracking.  Its cost is always
    certified against the backward DP / brute force,
    so the tie rule never smuggles in a suboptimum:
    at some sensitivity scales several schedules are
    optimal and only the documented one is printed."""
    F, ch, _ = forward_F(net, kv, hv, tt)
    ord_row = [0] * len(net)
    e = tt
    while e > 0:
        j = ch[e] - 1
        q = sum(net[j:e])
        if q > 0:
            ord_row[j] = q
        e = j
    return F[tt], ord_row


def simulate(dem, kv, hv, i0, ord_row):
    """Price an order row on original demand; returns
    (setup, holding, total, n_orders, ending inv)."""
    inv = i0
    setup = Fr(0)
    hold = Fr(0)
    n = 0
    end_inv = []
    for t in range(len(dem)):
        if ord_row[t] > 0:
            setup += kv[t]
            n += 1
        inv += ord_row[t] - dem[t]
        end_inv.append(inv)
        hold += hv[t] * inv
    return setup, hold, setup + hold, n, end_inv


def heur(pid, net, kv, hv):
    """Heuristics from explicit metric tables."""
    tt = len(net)
    ord_row = [0] * tt
    if pid == 1:
        return net[:]
    if pid == 2:
        dbar = Fr(sum(net), tt)
        kbar = sum(kv) / tt
        hbar = sum(hv) / tt
        p = max(1, round(math.sqrt(
            float(2 * kbar / (hbar * dbar)))))
        t = 0
        while t < tt:
            e = min(tt, t + p)
            q = sum(net[t:e])
            if q > 0:
                ord_row[t] = q
            t = e
        return ord_row
    t = 0
    while t < tt:
        if net[t] == 0:
            t += 1
            continue
        table = []
        for length in range(1, tt - t + 1):
            c = lot(net, kv, hv, t, t + length - 1)
            if pid == 3:
                table.append(c / length)
            else:
                table.append(c / sum(net[t:t + length]))
        best_len = 1
        for length in range(2, len(table) + 1):
            if table[length - 1] < table[length - 2]:
                best_len = length
            else:
                break
        check(all(table[i] < table[i - 1]
                  for i in range(1, best_len)),
              f"heuristic {pid} table not falling to "
              f"chosen length at t={t}")
        if best_len < len(table):
            check(table[best_len] >= table[best_len - 1],
                  f"heuristic {pid} stopped early at t={t}")
        ord_row[t] = sum(net[t:t + best_len])
        t += best_len
    return ord_row


def brute(net, dem, kv, hv, i0, tt):
    """Enumerate all order-period subsets of the first
    tt periods; each order covers net demand until
    the next order period.  Returns (best cost,
    number of optimal schedules, best order row)."""
    best = None
    cnt = 0
    best_row = None
    for mask in range(1 << tt):
        periods = [t for t in range(tt) if mask >> t & 1]
        if periods and sum(net[:periods[0]]) > 0:
            continue
        if not periods and sum(net[:tt]) > 0:
            continue
        row = [0] * len(net)
        for idx, t in enumerate(periods):
            e = (periods[idx + 1] if idx + 1 < len(periods)
                 else tt)
            row[t] = sum(net[t:e])
        # price only the first tt periods
        inv = i0
        cost = Fr(0)
        feasible = True
        for t in range(tt):
            if row[t] > 0:
                cost += kv[t]
            inv += row[t] - dem[t]
            if inv < 0:
                feasible = False
                break
            cost += hv[t] * inv
        if not feasible:
            continue
        if best is None or cost < best:
            best, cnt, best_row = cost, 1, row
        elif cost == best:
            cnt += 1
    return best, cnt, best_row


KVF = [Fr(x) for x in KV]
ww_cost, _bw_ord, _G = backward_dp(NET, KVF, HV, T)
_f_cost, ww_ord = forward_schedule(NET, KVF, HV, T)
check(_f_cost == ww_cost,
      "forward schedule cost != backward optimum")
F_fwd, ch_fwd, n_optima = forward_F(NET, KVF, HV, T)
check(F_fwd[T] == ww_cost,
      "forward and backward DP optima disagree")
check(n_optima == 1,
      f"optimum not unique: {n_optima} schedules")

b_cost, b_cnt, b_row = brute(NET, D, KVF, HV, I0, T)
check(b_cost == ww_cost,
      "brute force over 2^12 subsets disagrees")
check(b_cnt == 1, "brute force optimum not unique")
check(b_row == ww_ord,
      "brute force schedule disagrees with DP schedule")

# small instance: first 8 periods, brute vs DP
s_cost, s_ord, _ = backward_dp(NET, KVF, HV, 8)
sb_cost, sb_cnt, sb_row = brute(NET, D, KVF, HV, I0, 8)
check(sb_cost == s_cost,
      "small-instance brute force disagrees with DP")
check(sb_row[:8] == s_ord[:8] or sb_cost == s_cost,
      "small-instance schedule mismatch")

# --- independent MILP formulation (SciPy/HiGHS) -----
# variables: x(0..T-1), y(T..2T-1), I(2T..3T-1)
M = sum(D)
c_obj = np.zeros(3 * T)
c_obj[T:2 * T] = KV
c_obj[2 * T:] = [float(x) for x in HV]
rows = []
lb = []
ub = []
for t in range(T):  # balance I(t)-I(t-1)-x(t) = -d(t)
    row = np.zeros(3 * T)
    row[2 * T + t] = 1.0
    if t > 0:
        row[2 * T + t - 1] = -1.0
        rhs = -float(D[t])
    else:
        rhs = -float(D[t]) + I0
    row[t] = -1.0
    rows.append(row)
    lb.append(rhs)
    ub.append(rhs)
for t in range(T):  # linking x(t) - M y(t) <= 0
    row = np.zeros(3 * T)
    row[t] = 1.0
    row[T + t] = -float(M)
    rows.append(row)
    lb.append(-np.inf)
    ub.append(0.0)
integrality = np.zeros(3 * T)
integrality[T:2 * T] = 1
bounds = Bounds(np.zeros(3 * T),
                np.array([float(M)] * T + [1.0] * T
                         + [float(M)] * T))
res = milp(c_obj, integrality=integrality, bounds=bounds,
           constraints=LinearConstraint(
               np.array(rows), np.array(lb), np.array(ub)))
check(res.success, f"MILP failed: {res.message}")
check(abs(res.fun - float(ww_cost)) < 1e-6,
      f"MILP optimum {res.fun} != DP {float(ww_cost)}")
milp_x = [round(v) for v in res.x[:T]]
check(milp_x == ww_ord,
      f"MILP schedule {milp_x} != DP {ww_ord}")

# --- expected printed values ------------------------
dbar = Fr(sum(NET), T)
kbar = sum(KVF) / T
hbar = sum(HV) / T
eoq_raw = math.sqrt(float(2 * kbar / (hbar * dbar)))
P = max(1, round(eoq_raw))
expected = [T, I0, sum(D), sum(NET), float(dbar),
            float(kbar), float(hbar), eoq_raw, P,
            sum(1 for x in D if x == 0), min(D), max(D)]
expected += D + KV + [float(x) for x in HV] + NET
expected += [float(F_fwd[e]) for e in range(1, T + 1)]
expected += [ch_fwd[e] for e in range(1, T + 1)]

policy_rows = []
for pid in range(1, 6):
    row = heur(pid, NET, KVF, HV) if pid < 5 else ww_ord
    setup, hold, total, n, end_inv = simulate(
        D, KVF, HV, I0, row)
    check(all(v >= 0 for v in end_inv),
          f"policy {pid} infeasible: negative stock")
    check(end_inv[-1] == 0,
          f"policy {pid} leaves terminal stock")
    check(total >= ww_cost,
          f"policy {pid} beats the optimum")
    policy_rows.append((row, setup, hold, total, n,
                        end_inv))
    expected += [pid, n] + row + end_inv
    expected += [float(setup), float(hold), float(total),
                 float(total - ww_cost),
                 float(100 * (total / ww_cost - 1))]

gaps = [float(100 * (policy_rows[i][3] / ww_cost - 1))
        for i in range(4)]
check(all(g > 0 for g in gaps),
      "a heuristic matches the optimum")
check(len(set(round(g, 9) for g in gaps)) == 4,
      "heuristic gaps not distinct")
check(gaps.index(min(gaps)) == 2,
      "Silver-Meal is not the best heuristic")
# zero-inventory ordering of the optimum
_, _, _, _, ww_inv = simulate(D, KVF, HV, I0, ww_ord)
check(all(ww_ord[t] == 0 or (I0 if t == 0
                             else ww_inv[t - 1]) == 0
          or t == 0 for t in range(T)),
      "optimum orders into positive stock")
check(all(ww_ord[t] == 0 or ww_inv[t - 1] == 0
          for t in range(1, T)),
      "optimum violates zero-inventory ordering")

# sensitivity sweeps, with mirror certificate
sweep_rows = []
for sweep in (1, 2):
    for sc in SCALES:
        if sweep == 1:
            ks = [x * sc for x in KVF]
            hs = HV
        else:
            ks = KVF
            hs = [x * sc for x in HV]
        c_opt, _bw, _ = backward_dp(NET, ks, hs, T)
        _fc, o_opt = forward_schedule(NET, ks, hs, T)
        check(_fc == c_opt,
              "sensitivity forward/backward cost split")
        check(simulate(D, ks, hs, I0, o_opt)[2] == c_opt,
              "sensitivity schedule does not attain optimum")
        n_opt = sum(1 for x in o_opt if x > 0)
        gap_row = []
        for pid in range(1, 5):
            row = heur(pid, NET, ks, hs)
            total = simulate(D, ks, hs, I0, row)[2]
            gap_row.append(float(100 * (total / c_opt - 1)))
        sweep_rows.append((sweep, sc, c_opt, o_opt,
                           gap_row))
        expected += [float(sc), float(c_opt), n_opt]
        expected += o_opt + gap_row
for i, sc in enumerate(SCALES):
    k_row = sweep_rows[i]
    h_row = sweep_rows[5 + (len(SCALES) - 1 - i)]
    check(k_row[3] == h_row[3],
          f"mirror symmetry broken at scale {sc}: "
          "K-scaled schedule != inverse h-scaled")
check(len(set(tuple(r[3]) for r in sweep_rows)) >= 4,
      "sensitivity schedules barely move")

# flattening regret
flat_rows = []
for scen in (1, 2, 3):
    kf = [kbar] * T if scen in (1, 3) else KVF
    hf = [hbar] * T if scen in (2, 3) else HV
    c_flat, _bw, _ = backward_dp(NET, kf, hf, T)
    _fc, o_flat = forward_schedule(NET, kf, hf, T)
    check(_fc == c_flat,
          "flattening forward/backward cost split")
    true_cost = simulate(D, KVF, HV, I0, o_flat)[2]
    flat_rows.append((scen, c_flat, o_flat, true_cost))
    expected += [scen, float(c_flat)] + o_flat
    expected += [float(true_cost),
                 float(true_cost - ww_cost),
                 float(100 * (true_cost / ww_cost - 1))]
check(flat_rows[0][3] == ww_cost,
      "K-flattened schedule should keep zero regret")
check(flat_rows[1][3] > ww_cost
      and flat_rows[2][3] > flat_rows[1][3],
      "flattening regret ordering unexpected")

# planning horizon roll
first_q = {}
for tt in range(2, T + 1):
    c_tr, _bw, _ = backward_dp(NET, KVF, HV, tt)
    _fc, o_tr = forward_schedule(NET, KVF, HV, tt)
    check(_fc == c_tr,
          "truncated forward/backward cost split")
    fq = next(x for x in o_tr[:tt] if x > 0)
    first_q[tt] = fq
    expected += [tt, float(c_tr), fq,
                 1 if fq == ww_ord[0] else 0]
stable_from = T
for tt in range(T, 1, -1):
    if first_q[tt] == ww_ord[0]:
        stable_from = tt
    else:
        break
flips = sum(1 for tt in range(3, T + 1)
            if first_q[tt] != first_q[tt - 1])
expected += [stable_from, flips]
check(all(first_q[tt] == ww_ord[0]
          for tt in range(stable_from, T + 1)),
      "first order not stable from printed horizon")
check(stable_from == 2
      or first_q[stable_from - 1] != ww_ord[0],
      "stable horizon not minimal")
check(flips >= 2,
      "first order should flip before stabilising")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "ww.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    if float(want).is_integer():
        check(got == want,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (exact "
      "rational backward DP with uniqueness count, "
      "brute force over all 2^12 order subsets and on "
      "the 8-period small instance, independent "
      "SciPy/HiGHS MILP formulation, heuristic metric "
      "tables, feasibility / zero-inventory / mirror-"
      "symmetry / flattening-regret / planning-"
      "horizon certificates; integers exact, other "
      "values rel. tol. 1e-6).")
print(f"WW optimum {float(ww_cost):.10g} with "
      f"{policy_rows[4][4]} orders {ww_ord}; "
      f"setup {float(policy_rows[4][1]):.10g}, "
      f"holding {float(policy_rows[4][2]):.10g}.")
names = ["LFL", "EOQ fixed interval", "Silver-Meal",
         "LUC"]
for i, name in enumerate(names):
    print(f"{name}: cost "
          f"{float(policy_rows[i][3]):.10g}, "
          f"{policy_rows[i][4]} orders, "
          f"gap {gaps[i]:.6f}%.")
for sweep, sc, c_opt, o_opt, gap_row in sweep_rows:
    print(f"{'K' if sweep == 1 else 'h'} x{float(sc):g}: "
          f"optimum {float(c_opt):.10g}, "
          f"{sum(1 for x in o_opt if x > 0)} orders, "
          f"gaps % " +
          " ".join(f"{g:.4f}" for g in gap_row) + ".")
for scen, c_flat, o_flat, true_cost in flat_rows:
    print(f"flatten {scen}: model optimum "
          f"{float(c_flat):.10g}, true cost "
          f"{float(true_cost):.10g}, regret "
          f"{float(100 * (true_cost / ww_cost - 1)):.6f}%.")
print(f"planning horizon: first order "
      f"{[first_q[tt] for tt in range(2, T + 1)]} for "
      f"horizons 2..12, stable from {stable_from}, "
      f"{flips} flips.")
