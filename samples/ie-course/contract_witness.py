#!/usr/bin/env python3
"""Independent witness for contract.m (supply-chain
contract coordination and double marginalisation:
wholesale-only vs buyback vs revenue-sharing vs
two-part tariff, after Pasternack, Marketing
Science 4(2), 166-176 (1985), and Cachon,
Handbooks in OR/MS 11, 229-339 (2003)).

Different route from the .m throughout.  The .m
uses closed forms: critical fractiles for order
quantities, the quadratic Stackelberg maximiser
for the wholesale price, the coordinating
parameter formulas w = p - (p - b)(p - c)/(p - v)
and w = phi * c, and exact uniform moments of a
piecewise-linear profit stream.  Here every
expectation is a Gauss-Legendre numerical
integral of the profit primitives
(sales = min(Q, D), leftover = max(Q - D, 0))
split at the kink D = Q; every optimum (integrated
quantity, retailer best response, supplier
Stackelberg price, coordinating wholesale price
for a given buyback price) is found by bisection
on a central-difference derivative of those
integrals, never by a fractile formula.  Two
further independent checks: grid enumeration
(order quantity, wholesale price, buyback price)
and a seeded simulation of 600000 demand draws.

Structural claims checked, not just numbers:
wholesale-only efficiency is exactly 75% at
L = 0 for every cost and salvage in the tables
(double marginalisation destroys a quarter of
the chain profit) and is lower still, 70.48%,
when demand is uniform on [50, 150] with the
same mean (a guaranteed base demand is where
the second marginalisation bites hardest in
this range); the retailer share
under buyback is linear in b; participation
bounds the retailer share to [25%, 50%] and the
Nash split is 37.5%; every coordinating buyback
and revenue-sharing contract splits profit
state by state in the same proportion (pointwise
on a demand grid), so all of them share the
integrated coefficient of variation and loss
probability, while the two-part tariff shifts
profit by a constant instead; the wholesale-only
supplier bears zero risk while its retailer has
the highest coefficient of variation and loss
probability in the risk table.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "contract.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol + 1e-9 * abs(b)


P, C, V, L, H = 100.0, 30.0, 10.0, 0.0, 200.0

# --- numerical integration of profit primitives ----
GL_X, GL_W = np.polynomial.legendre.leggauss(80)


def expect(f, q, l=L, h=H):
    """E[f(D)] for D uniform on [l, h], f a function
    of the demand array, integrated by
    Gauss-Legendre on [l, q] and [q, h] separately
    (the kink of min/max at D = q)."""
    total = 0.0
    for a, b in ((l, q), (q, h)):
        if b - a <= 0:
            continue
        d = 0.5 * (b - a) * GL_X + 0.5 * (a + b)
        total += 0.5 * (b - a) * float(
            np.dot(GL_W, f(d)))
    return total / (h - l)


def moments(f, q, l=L, h=H):
    mn = expect(f, q, l, h)
    var = expect(lambda d: (f(d) - mn) ** 2, q, l, h)
    return mn, np.sqrt(max(var, 0.0))


def ploss(f, q, l=L, h=H):
    """P(f(D) < 0) by bisection on the root; profit
    streams here are nondecreasing in D (verified
    on a grid in the structural checks)."""
    if f(np.array([l]))[0] >= 0:
        return 0.0
    if f(np.array([h]))[0] < 0:
        return 1.0
    lo, hi = l, h
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(np.array([mid]))[0] < 0:
            lo = mid
        else:
            hi = mid
    return (0.5 * (lo + hi) - l) / (h - l)


def sales_left(q, d):
    return np.minimum(q, d), np.maximum(q - d, 0.0)


def f_integrated(q, p=P, c=C, v=V):
    def f(d):
        s, left = sales_left(q, d)
        return p * s + v * left - c * q
    return f


def f_ret_wholesale(w, q, p=P, v=V):
    def f(d):
        s, left = sales_left(q, d)
        return p * s + v * left - w * q
    return f


def f_sup_wholesale(w, q, c=C):
    return lambda d: np.full_like(d, (w - c) * q)


def f_ret_buyback(w, b, q, p=P):
    def f(d):
        s, left = sales_left(q, d)
        return p * s + b * left - w * q
    return f


def f_sup_buyback(w, b, q, c=C, v=V):
    def f(d):
        s, left = sales_left(q, d)
        return (w - c) * q - (b - v) * left
    return f


def f_ret_rev(phi, w, q, p=P, v=V):
    def f(d):
        s, left = sales_left(q, d)
        return phi * (p * s + v * left) - w * q
    return f


def f_sup_rev(phi, w, q, p=P, c=C, v=V):
    def f(d):
        s, left = sales_left(q, d)
        return (1 - phi) * (p * s + v * left) \
            + (w - c) * q
    return f


def maximise(f, lo, hi):
    """Maximise a concave scalar f by bisection on
    its central-difference derivative."""
    h = 1e-3 * (hi - lo)
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        deriv = (f(mid + h) - f(mid - h)) / (2 * h)
        if deriv > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def best_response(profit_of_q, l=L, h=H):
    return maximise(profit_of_q, l, h)


def retailer_br_wholesale(w, p=P, v=V, l=L, h=H):
    return best_response(
        lambda q: expect(f_ret_wholesale(w, q, p, v),
                         q, l, h), l, h)


def retailer_br_buyback(w, b, p=P, l=L, h=H):
    return best_response(
        lambda q: expect(f_ret_buyback(w, b, q, p),
                         q, l, h), l, h)


def retailer_br_rev(phi, w, p=P, v=V, l=L, h=H):
    return best_response(
        lambda q: expect(f_ret_rev(phi, w, q, p, v),
                         q, l, h), l, h)


def integrated_optimum(p=P, c=C, v=V, l=L, h=H):
    q = best_response(
        lambda qq: expect(f_integrated(qq, p, c, v),
                          qq, l, h), l, h)
    return q, expect(f_integrated(q, p, c, v), q, l, h)


def wholesale_optimum(p=P, c=C, v=V, l=L, h=H):
    def sup_profit(w):
        q = retailer_br_wholesale(w, p, v, l, h)
        return (w - c) * q
    w = maximise(sup_profit, c, p)
    q = retailer_br_wholesale(w, p, v, l, h)
    return w, q


def coordinating_w_buyback(b, q_target, p=P, l=L, h=H):
    """Wholesale price at which the retailer's
    buyback best response equals q_target, by
    bisection (best response falls as w rises)."""
    lo, hi = 0.0, p
    for _ in range(55):
        mid = 0.5 * (lo + hi)
        if retailer_br_buyback(mid, b, p, l, h) \
                > q_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- base quantities by the witness route -----------
q_i, profit_i = integrated_optimum()
e_sales_i = expect(lambda d: np.minimum(q_i, d), q_i)
e_left_i = expect(lambda d: np.maximum(q_i - d, 0.0),
                  q_i)
e_short_i = expect(lambda d: np.maximum(d - q_i, 0.0),
                   q_i)
w_star, q_w = wholesale_optimum()
sup_w = expect(f_sup_wholesale(w_star, q_w), q_w)
ret_w = expect(f_ret_wholesale(w_star, q_w), q_w)
total_w = sup_w + ret_w
gain = profit_i - total_w
nash_ret = ret_w + gain / 2
nash_sup = sup_w + gain / 2
nash_share = nash_ret / profit_i
share_min = ret_w / profit_i
share_max = 1 - sup_w / profit_i

# --- structural checks ------------------------------
check(close(q_i, 1400 / 9, 1e-4),
      f"integrated Q {q_i}")
check(close(profit_i, 49000 / 9, 1e-4),
      f"integrated profit {profit_i}")
check(close(w_star, 65.0, 1e-3), f"w* {w_star}")
check(close(q_w, 700 / 9, 1e-3), f"Qw {q_w}")
check(close(total_w / profit_i, 0.75, 1e-9),
      f"wholesale efficiency {total_w / profit_i}")
check(close(share_min, 0.25, 1e-9)
      and close(share_max, 0.50, 1e-9),
      f"feasible shares {share_min} {share_max}")
check(close(nash_share, 0.375, 1e-9),
      f"Nash share {nash_share}")

# Grid enumeration: integrated Q, wholesale w.
q_grid = np.arange(0.0, 200.01, 0.5)
grid_profit = [expect(f_integrated(q), q)
               for q in q_grid]
check(abs(q_grid[int(np.argmax(grid_profit))] - q_i)
      <= 0.5, "Q grid argmax")
w_grid = np.arange(30.0, 100.01, 0.5)
grid_sup = []
for w in w_grid:
    q = retailer_br_wholesale(w)
    grid_sup.append((w - C) * q)
check(abs(w_grid[int(np.argmax(grid_sup))] - 65.0)
      <= 0.5, "w grid argmax")

# Buyback family: coordinating w by bisection,
# share linear in b, participation interval.
b_grid = [10, 28, 46, 55, 64, 73, 82, 91]
buy_rows = []
for b in b_grid:
    w = coordinating_w_buyback(b, q_i)
    ret = expect(f_ret_buyback(w, b, q_i), q_i)
    sup = expect(f_sup_buyback(w, b, q_i), q_i)
    buy_rows.append((b, w, ret, sup))
    check(close(ret + sup, profit_i, 1e-6),
          f"buyback b={b} profit sum")
    check(close(ret / profit_i, (P - b) / (P - V),
                1e-7),
          f"buyback b={b} share linear")
shares = [r[2] / profit_i for r in buy_rows]
check(all(shares[i] > shares[i + 1]
          for i in range(len(shares) - 1)),
      "buyback share falls in b")
both_ir = [r[0] for r in buy_rows
           if r[2] >= ret_w - 1e-9
           and r[3] >= sup_w - 1e-9]
check(both_ir == [55, 64, 73],
      f"buyback both-participate b {both_ir}")

# Revenue sharing coordinates at w = phi * c and
# nowhere else nearby: best response at that w is
# the integrated quantity, and moving w by 1
# moves the best response away.
for phi in (0.25, 0.375, 0.5, 0.75, 1.0):
    q_br = retailer_br_rev(phi, phi * C)
    check(close(q_br, q_i, 1e-3),
          f"revshare phi={phi} coordinates")
    q_off = retailer_br_rev(phi, phi * C + 1.0)
    check(q_off < q_i - 1.0,
          f"revshare phi={phi} w+1 under-orders")

# Pointwise proportional split: buyback and
# revenue-sharing retailer profit equals the
# retailer share times integrated profit at every
# demand; two-part tariff differs by a constant.
d_grid = np.linspace(0.0, 200.0, 4001)
int_stream = f_integrated(q_i)(d_grid)
for b, w, ret, sup in buy_rows:
    share = ret / profit_i
    stream = f_ret_buyback(w, b, q_i)(d_grid)
    check(np.max(np.abs(stream - share * int_stream))
          < 1e-6, f"buyback b={b} pointwise split")
for phi in (0.25, 0.5, 0.75):
    stream = f_ret_rev(phi, phi * C, q_i)(d_grid)
    check(np.max(np.abs(stream - phi * int_stream))
          < 1e-6, f"revshare phi={phi} pointwise split")
fee = profit_i / 2
stream = int_stream - fee
check(np.max(np.abs((stream + fee) - int_stream))
      < 1e-9, "two-part tariff constant shift")
check(np.max(np.abs(stream - 0.5 * int_stream)) > 100,
      "two-part tariff is not proportional")

# Risk streams are nondecreasing in demand (the
# ploss bisection assumption) and the wholesale
# supplier stream is constant.
b_nash = P - (P - V) * nash_share
w_nash = coordinating_w_buyback(b_nash, q_i)
risk_streams = [
    f_integrated(q_i),
    f_ret_wholesale(w_star, q_w),
    f_sup_wholesale(w_star, q_w),
    f_ret_buyback(buy_rows[3][1], 55, q_i),
    f_sup_buyback(buy_rows[3][1], 55, q_i),
    f_ret_rev(0.5, 0.5 * C, q_i),
    f_sup_rev(0.5, 0.5 * C, q_i),
    f_ret_buyback(w_nash, b_nash, q_i),
    f_sup_buyback(w_nash, b_nash, q_i),
]
risk_q = [q_i, q_w, q_w, q_i, q_i, q_i, q_i, q_i, q_i]
for i, f in enumerate(risk_streams):
    vals = f(d_grid)
    check(np.all(np.diff(vals) >= -1e-9),
          f"risk stream {i} nondecreasing")
risk_rows = []
for f, q in zip(risk_streams, risk_q):
    mn, sd = moments(f, q)
    risk_rows.append((mn, sd, sd / mn, ploss(f, q)))
check(risk_rows[2][1] < 1e-9,
      "wholesale supplier bears no risk")
check(risk_rows[1][2] == max(r[2] for r in risk_rows),
      "wholesale retailer highest CV")
check(risk_rows[1][3] == max(r[3] for r in risk_rows),
      "wholesale retailer highest loss probability")
for i in (3, 4, 5, 6, 7, 8):
    check(close(risk_rows[i][2], risk_rows[0][2], 1e-9),
          f"risk stream {i} CV equals integrated")
    check(close(risk_rows[i][3], risk_rows[0][3], 1e-9),
          f"risk stream {i} ploss equals integrated")

# Seeded simulation cross-check of means, stds and
# loss probabilities for five streams.
rng = np.random.default_rng(20261227)
n_sim = 600000
d_sim = rng.uniform(L, H, n_sim)
sim_idx = [0, 1, 3, 4, 5]
for i in sim_idx:
    vals = risk_streams[i](d_sim)
    mn, sd, cv, pl = risk_rows[i]
    se_mean = sd / np.sqrt(n_sim)
    check(abs(vals.mean() - mn) < 5 * se_mean,
          f"sim stream {i} mean {vals.mean()} vs {mn}")
    se_sd = sd / np.sqrt(2 * n_sim) * 2
    check(abs(vals.std() - sd) < 5 * se_sd,
          f"sim stream {i} std {vals.std()} vs {sd}")
    se_pl = np.sqrt(pl * (1 - pl) / n_sim)
    check(abs(float(np.mean(vals < 0)) - pl)
          < 5 * se_pl,
          f"sim stream {i} ploss")

# --- expected printed stream ------------------------
# (value, tolerance) pairs; optimised quantities
# carry a looser tolerance than integrated ones.
exp = []


def add(value, tol=1e-6):
    exp.append((float(value), tol))


mean_d = 0.5 * (L + H)
add(P); add(C); add(V); add(L); add(H); add(mean_d)
add((P - C) / (P - V))
add(q_i, 1e-3)
add(e_sales_i); add(e_left_i); add(e_short_i)
add(e_sales_i / mean_d)
add(P * e_sales_i + V * e_left_i)
add(C * q_i, 1e-3)
add(profit_i)
add(P - C)

e_sales_w = expect(lambda d: np.minimum(q_w, d), q_w)
e_left_w = expect(lambda d: np.maximum(q_w - d, 0.0),
                  q_w)
e_short_w = expect(lambda d: np.maximum(d - q_w, 0.0),
                   q_w)
add(w_star, 1e-3); add(q_w, 1e-3)
add(e_sales_w, 1e-3); add(e_left_w, 1e-3)
add(e_short_w, 1e-3)
add(sup_w, 1e-2); add(ret_w, 1e-3); add(total_w, 1e-2)
add(100 * total_w / profit_i, 1e-4)
add(gain, 1e-2)
add(100 * gain / profit_i, 1e-4)
add(100 * q_w / q_i, 1e-3)
add(100 * sup_w / total_w, 1e-3)
add(100 * ret_w / total_w, 1e-3)

for w in (35, 45, 55, 65, 75, 85, 95):
    q = retailer_br_wholesale(w)
    sup = expect(f_sup_wholesale(w, q), q)
    ret = expect(f_ret_wholesale(w, q), q)
    add(w); add(q, 1e-3); add(sup, 1e-2)
    add(ret, 1e-3); add(sup + ret, 1e-2)

for b, w, ret, sup in buy_rows:
    add(b); add(w, 1e-3); add(ret, 1e-2); add(sup, 1e-2)
    add(100 * ret / profit_i, 1e-3)
    add(1.0 if ret >= ret_w - 1e-6 else 0.0)
    add(1.0 if sup >= sup_w - 1e-6 else 0.0)

for phi in (0.25, 0.375, 0.5, 0.75, 1.0):
    w = phi * C
    ret = expect(f_ret_rev(phi, w, q_i), q_i)
    sup = expect(f_sup_rev(phi, w, q_i), q_i)
    add(phi); add(w); add(ret); add(sup)
    add(100 * ret / profit_i)

for fee in (0.0, profit_i / 4, profit_i / 2,
            3 * profit_i / 4):
    add(fee); add(C); add(profit_i - fee); add(fee)
    add(100 * (profit_i - fee) / profit_i)

b_at_min = P - (P - V) * share_min
w_at_min = coordinating_w_buyback(b_at_min, q_i)
sup_at_min = expect(f_sup_buyback(w_at_min, b_at_min,
                                  q_i), q_i)
add(gain, 1e-2); add(nash_ret, 1e-2); add(nash_sup, 1e-2)
add(100 * nash_share, 1e-4)
add(b_nash, 1e-4); add(w_nash, 1e-3)
add(nash_share, 1e-6); add(nash_sup, 1e-2)
add(100 * share_min, 1e-4); add(100 * share_max, 1e-4)
add(b_at_min, 1e-4); add(w_at_min, 1e-3)
add(sup_at_min, 1e-2); add(share_max * profit_i)

for mn, sd, cv, pl in risk_rows:
    add(mn, 1e-2); add(sd, 1e-3); add(cv, 1e-6)
    add(pl, 1e-9)

for a in (50, 70, 85, 100):
    l2, h2 = 100 - a, 100 + a
    q2, profit2 = integrated_optimum(l=l2, h=h2)
    w2, q_w2 = wholesale_optimum(l=l2, h=h2)
    total2 = expect(f_integrated(q_w2), q_w2, l2, h2)
    add(a); add(q2, 1e-3); add(profit2)
    add(w2, 1e-3); add(q_w2, 1e-3)
    add(100 * total2 / profit2, 1e-4)
    if a == 50:
        eff_a50 = 100 * total2 / profit2

for c2 in (10, 20, 30, 40, 50):
    q2, profit2 = integrated_optimum(c=c2)
    w2, q_w2 = wholesale_optimum(c=c2)
    total2 = expect(f_integrated(q_w2, c=c2), q_w2)
    add(c2); add((P - c2) / (P - V)); add(q2, 1e-3)
    add(profit2); add(w2, 1e-3)
    add(100 * total2 / profit2, 1e-4)
    check(close(100 * total2 / profit2, 75.0, 1e-6),
          f"c={c2} efficiency exactly 75")

for v2 in (0, 10, 20):
    q2, profit2 = integrated_optimum(v=v2)
    w2, q_w2 = wholesale_optimum(v=v2)
    total2 = expect(f_integrated(q_w2, v=v2), q_w2)
    add(v2); add((P - C) / (P - v2)); add(q2, 1e-3)
    add(profit2)
    add(100 * total2 / profit2, 1e-4)
    check(close(100 * total2 / profit2, 75.0, 1e-6),
          f"v={v2} efficiency exactly 75")

check(eff_a50 < 75.0,
      f"half-width 50 efficiency {eff_a50} below 75")

# Residuals and flags, recomputed by the witness
# route (each must be ~0 or the stated flag).
max_q_dev = max(
    abs(retailer_br_buyback(w, b) - q_i)
    for b, w, ret, sup in buy_rows)
add(max_q_dev, 1e-3)
add(max(abs(ret + sup - profit_i)
        for b, w, ret, sup in buy_rows), 1e-6)
rev_dev = 0.0
for phi in (0.25, 0.375, 0.5, 0.75, 1.0):
    ret = expect(f_ret_rev(phi, phi * C, q_i), q_i)
    sup = expect(f_sup_rev(phi, phi * C, q_i), q_i)
    rev_dev = max(rev_dev, abs(ret + sup - profit_i))
add(rev_dev, 1e-6)
add(abs(100 * total_w / profit_i - 75), 1e-4)
add(1.0)
add(abs(nash_ret + nash_sup - profit_i), 1e-9)
add(1.0)
add(abs(risk_rows[3][1] - risk_rows[0][1] / 2), 1e-6)
add(abs(risk_rows[5][1] - risk_rows[3][1]), 1e-6)
add(abs(risk_rows[0][3] - risk_rows[3][3]), 1e-9)

check(len(exp) == 295, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ---------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 295, f"printed {len(v)}, expected 295")
for i, (want, tol) in enumerate(exp):
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (contract: p {P:g}, "
      f"c {C:g}, v {V:g}, demand U[{L:g},{H:g}]; "
      f"integrated Q {q_i:.4f} profit {profit_i:.2f}; "
      f"wholesale-only w* {w_star:.4f} Q {q_w:.4f} "
      f"chain {total_w:.2f} efficiency "
      f"{100 * total_w / profit_i:.2f}%, supplier "
      f"{sup_w:.2f} retailer {ret_w:.2f}; buyback, "
      f"revenue-sharing and two-part tariff all "
      f"coordinate, feasible retailer share "
      f"[{100 * share_min:.2f}%, {100 * share_max:.2f}%], "
      f"Nash share {100 * nash_share:.2f}% at b "
      f"{b_nash:.2f} w {w_nash:.2f}; pointwise "
      f"proportional split, common CV "
      f"{risk_rows[0][2]:.4f} and loss probability "
      f"{risk_rows[0][3]:.4f}; Gauss-Legendre "
      f"integration + derivative-bisection optima + "
      f"grid enumeration + seeded simulation vs .m "
      f"closed forms, two mr.run_source runs "
      f"identical, 295 printed numbers).")
