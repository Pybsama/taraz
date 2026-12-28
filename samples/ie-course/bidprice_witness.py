#!/usr/bin/env python3
"""Independent witness for bidprice.m (network revenue
management bid-price control: two legs A-B and B-C,
capacity 20 each, products A-B / B-C at fare 200 and
through A-C at 350, T = 60 periods, arrival
probabilities 0.35 / 0.35 / 0.20; exact DP optimum
against FCFS, static deterministic-LP bid prices, and
a protection-level heuristic scanned 0..20).

Independent routes, deliberately different from the .m
(which builds accept-value matrices with acc_mat and
accept masks with repmat grids):
(1) NumPy DP written from the Bellman equation with
    padded/shifted arrays and np.maximum, snapshots
    kept in a Python list; policy values by the same
    frozen-rule recursion re-derived here, forward
    distributions by explicit mass shifting.
(2) scipy.optimize.linprog (HiGHS) for the DLP and
    its leg duals, against Taraz linprog's lambda.
(3) Brute force on a small instance (C = 2, T = 6):
    all 4^6 arrival sequences enumerated with their
    probabilities; FCFS revenue by direct sequence
    simulation, and the optimal value by a memoised
    scalar recursion over (k, x1, x2) written from
    the Bellman equation, both compared with the
    matrix DP run on that instance. This validates
    the recursion itself, not just its arithmetic.
(4) Seeded Monte Carlo (numpy default_rng(400),
    200,000 booking horizons) under all four
    policies: simulated mean revenue (and, for the
    optimal policy, accepted counts per product)
    within 5 standard errors of the exact values.
(5) Structural identities: DLP bound >= optimal >=
    best protection >= FCFS > static bid; protection
    PL = 0 reproduces FCFS and PL = 20 reproduces
    the static-bid value (both reject/accept the
    same requests); symmetry V(x1,x2) = V(x2,x1);
    concavity (marginal seat value non-increasing
    in remaining seats); the pi_1+pi_2 bid-price sum
    is NOT the through displacement cost (max gap
    and disagreement-state count recomputed);
    forward revenue equals backward value.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import math
import os
import sys
from functools import lru_cache

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "bidprice.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


C, T = 20, 60
f = np.array([200.0, 200.0, 350.0])
p = np.array([0.35, 0.35, 0.20])
p0 = 1.0 - p.sum()
A_LEG = np.array([[1, 0, 1], [0, 1, 1]], float)


def shifted(V, fare, j):
    """fare + V(x - a_j), with V(x) where infeasible."""
    out = V.copy()
    if j == 0:
        out[1:, :] = fare + V[:-1, :]
    elif j == 1:
        out[:, 1:] = fare + V[:, :-1]
    else:
        out[1:, 1:] = fare + V[:-1, :-1]
    return out


def dp(ff, pp, CC=C, TT=T):
    Vs = [np.zeros((CC + 1, CC + 1))]
    for _ in range(TT):
        Vp = Vs[-1]
        V = (1 - pp.sum()) * Vp
        for j in range(3):
            V = V + pp[j] * np.maximum(
                Vp, shifted(Vp, ff[j], j))
        Vs.append(V)
    return Vs


def accept_mask(mode, param, j, k, ff, CC, Vs, thr):
    x1 = np.arange(CC + 1)[:, None]
    x2 = np.arange(CC + 1)[None, :]
    feas = [x1 >= 1, x2 >= 1,
            (x1 >= 1) & (x2 >= 1)][j]
    feas = np.broadcast_to(feas, (CC + 1, CC + 1))
    if mode == 1:
        Vp = Vs[k - 1]
        return feas & (shifted(Vp, ff[j], j) >= Vp)
    if mode == 2:
        return feas.copy()
    if mode == 3:
        return feas & (ff[j] >= thr[j])
    if j == 2:
        return feas & (x1 > param) & (x2 > param)
    return feas.copy()


def policy_value(mode, param, ff, pp, CC, TT, Vs, thr):
    V = np.zeros((CC + 1, CC + 1))
    for k in range(1, TT + 1):
        Vn = (1 - pp.sum()) * V
        for j in range(3):
            M = accept_mask(mode, param, j, k, ff, CC,
                            Vs, thr)
            Vn = Vn + pp[j] * np.where(
                M, shifted(V, ff[j], j), V)
        V = Vn
    return V[CC, CC]


def forward(mode, param, ff, pp, CC, TT, Vs, thr):
    dist = np.zeros((CC + 1, CC + 1))
    dist[CC, CC] = 1.0
    acc = np.zeros(3)
    revenue = 0.0
    for t in range(TT):
        k = TT - t
        nd = (1 - pp.sum()) * dist
        for j in range(3):
            M = accept_mask(mode, param, j, k, ff, CC,
                            Vs, thr)
            mass = pp[j] * dist * M
            acc[j] += mass.sum()
            revenue += ff[j] * mass.sum()
            nd = nd + pp[j] * dist * (~M)
            if j == 0:
                nd[:-1, :] += mass[1:, :]
            elif j == 1:
                nd[:, :-1] += mass[:, 1:]
            else:
                nd[:-1, :-1] += mass[1:, 1:]
        dist = nd
    x1 = np.arange(CC + 1)[:, None]
    x2 = np.arange(CC + 1)[None, :]
    return [acc[0], acc[1], acc[2],
            float((x1 * dist).sum()),
            float((x2 * dist).sum()), revenue]


# --- main instance, exact ------------------------------
Vs = dp(f, p)
Vopt = Vs[T][C, C]
pi1_0 = Vopt - Vs[T][C - 1, C]
pi2_0 = Vopt - Vs[T][C, C - 1]
disp0 = Vopt - Vs[T][C - 1, C - 1]
check(close(pi1_0, pi2_0, 1e-12), "initial bid symmetry")
check(pi1_0 + pi2_0 > f[2] > disp0 - 10,
      "through fare vs bid sum / displacement at start")

path = []
for k in (60, 50, 40, 30, 20, 10, 5, 1):
    path.append([k, Vs[k][C, C],
                 Vs[k][C, C] - Vs[k][C - 1, C],
                 Vs[k][C, C] - Vs[k][C, C - 1]])
check(all(path[i][2] >= path[i + 1][2]
          for i in range(len(path) - 1)),
      "bid price non-increasing as departure nears")
check(path[-1][1] == 210.0 and path[-2][1] == 1050.0,
      "hand values V_1=210, V_5=1050 at full capacity")

thr_rows = []
for k in (60, 40, 20, 10):
    Vp = Vs[k - 1]
    xt = next((x for x in range(1, C + 1)
               if f[2] >= Vp[x, x] - Vp[x - 1, x - 1]),
              C + 1)
    xl = next((x for x in range(1, C + 1)
               if f[0] >= Vp[x, C] - Vp[x - 1, C]),
              C + 1)
    thr_rows.append([k, xt, xl])
check(thr_rows[0][1] == C + 1,
      "through never accepted on diagonal at k=60")
check(thr_rows[0][2] == 9,
      "local A-B protected below 9 seats at k=60")

# DLP via HiGHS
res = linprog(-f, A_ub=A_LEG, b_ub=[C, C],
              bounds=[(0, T * p[j]) for j in range(3)],
              method="highs")
y_dlp = res.x
dlp_val = -res.fun
bid_static = -np.array(res.ineqlin.marginals)
thr_static = bid_static @ A_LEG
check(np.allclose(y_dlp, [20, 20, 0], atol=1e-9),
      f"DLP y {y_dlp}")
check(close(dlp_val, 8000.0, 1e-12), "DLP value 8000")
check(np.allclose(bid_static, [200, 200], atol=1e-9),
      f"DLP duals {bid_static}")
check(thr_static[2] > f[2] and thr_static[0] == f[0],
      "static bid rejects through, accepts locals")

val_opt = policy_value(1, 0, f, p, C, T, Vs, thr_static)
val_fcfs = policy_value(2, 0, f, p, C, T, Vs, thr_static)
val_bid = policy_value(3, 0, f, p, C, T, Vs, thr_static)
prot = [policy_value(4, PL, f, p, C, T, Vs, thr_static)
        for PL in range(C + 1)]
best_pl = int(np.argmax(prot))
val_prot = prot[best_pl]
check(close(val_opt, Vopt, 1e-12),
      "optimal policy recursion = DP value")
check(dlp_val >= val_opt >= val_prot >= val_fcfs
      > val_bid,
      "ordering DLP >= opt >= prot >= FCFS > static")
check(best_pl == 10, f"best protection {best_pl}")
check(close(prot[0], val_fcfs, 1e-12), "PL=0 is FCFS")
check(close(prot[C], val_bid, 1e-12),
      "PL=20 is static-bid rule")
check(all(prot[i] < prot[i + 1] for i in range(best_pl))
      and all(prot[i] > prot[i + 1]
              for i in range(best_pl, C)),
      "protection value unimodal in PL")

fwd = [forward(1, 0, f, p, C, T, Vs, thr_static),
       forward(2, 0, f, p, C, T, Vs, thr_static),
       forward(3, 0, f, p, C, T, Vs, thr_static),
       forward(4, best_pl, f, p, C, T, Vs, thr_static)]
vals = [val_opt, val_fcfs, val_bid, val_prot]
for i in range(4):
    check(close(fwd[i][5], vals[i], 1e-9),
          f"forward revenue policy {i + 1}")
    check(close(fwd[i][0] + fwd[i][2] + fwd[i][3], C,
                1e-9), f"leg1 seat balance policy {i + 1}")
    check(close(fwd[i][1] + fwd[i][2] + fwd[i][4], C,
                1e-9), f"leg2 seat balance policy {i + 1}")
check(fwd[2][2] == 0.0, "static bid accepts no through")
check(fwd[0][2] > 0 and fwd[0][0] > fwd[1][0],
      "optimal accepts some through, more locals")

sens_f = []
for f3 in (250.0, 300.0, 350.0, 400.0, 450.0):
    fi = f.copy()
    fi[2] = f3
    Vi = dp(fi, p)
    sens_f.append([f3, Vi[T][C, C],
                   policy_value(2, 0, fi, p, C, T, Vi,
                                thr_static)])
check(all(sens_f[i][1] < sens_f[i + 1][1]
          for i in range(4)),
      "optimal value increasing in through fare")
sens_s = []
for s in (0.7, 0.85, 1.0):
    Vi = dp(f, p * s)
    sens_s.append([s, Vi[T][C, C],
                   policy_value(2, 0, f, p * s, C, T, Vi,
                                thr_static)])
check(all(r[1] > r[2] for r in sens_f + sens_s),
      "optimal beats FCFS in every sensitivity row")

# structural checks, recomputed
chk_bell = chk_sym = chk_gap = 0.0
chk_conc = -1e18
n_disagree = 0
for k in range(1, T + 1):
    Vp, V = Vs[k - 1], Vs[k]
    rhs = p0 * Vp
    for j in range(3):
        rhs = rhs + p[j] * np.maximum(
            Vp, shifted(Vp, f[j], j))
    chk_bell = max(chk_bell, np.abs(V - rhs).max())
    chk_sym = max(chk_sym, np.abs(V - V.T).max())
    pi_sum = (Vp[1:, 1:] - Vp[:-1, 1:]) \
        + (Vp[1:, 1:] - Vp[1:, :-1])
    dcost = Vp[1:, 1:] - Vp[:-1, :-1]
    chk_gap = max(chk_gap, np.abs(pi_sum - dcost).max())
    n_disagree += int(((f[2] >= pi_sum)
                       != (f[2] >= dcost)).sum())
    m1 = V[1:, :] - V[:-1, :]
    m2 = V[:, 1:] - V[:, :-1]
    chk_conc = max(chk_conc, (m1[1:] - m1[:-1]).max(),
                   (m2[:, 1:] - m2[:, :-1]).max())
check(chk_bell < 1e-9, f"Bellman residual {chk_bell}")
check(chk_sym < 1e-9, f"symmetry {chk_sym}")
check(chk_conc <= 1e-9, f"concavity violation {chk_conc}")
check(chk_gap > 1.0 and n_disagree > 0,
      "bid-price sum != displacement cost somewhere")
chk_fwd = max(abs(fwd[i][5] - vals[i]) for i in range(4))

# --- brute force on a small instance -------------------
Cs, Ts = 2, 6
Vs_s = dp(f, p, Cs, Ts)


@lru_cache(maxsize=None)
def v_rec(k, x1, x2):
    if k == 0:
        return 0.0
    v = p0 * v_rec(k - 1, x1, x2)
    if x1 >= 1:
        v += p[0] * max(v_rec(k - 1, x1, x2),
                        f[0] + v_rec(k - 1, x1 - 1, x2))
    else:
        v += p[0] * v_rec(k - 1, x1, x2)
    if x2 >= 1:
        v += p[1] * max(v_rec(k - 1, x1, x2),
                        f[1] + v_rec(k - 1, x1, x2 - 1))
    else:
        v += p[1] * v_rec(k - 1, x1, x2)
    if x1 >= 1 and x2 >= 1:
        v += p[2] * max(v_rec(k - 1, x1, x2),
                        f[2] + v_rec(k - 1, x1 - 1, x2 - 1))
    else:
        v += p[2] * v_rec(k - 1, x1, x2)
    return v


check(close(v_rec(Ts, Cs, Cs), Vs_s[Ts][Cs, Cs], 1e-12),
      "small instance: scalar recursion = matrix DP")
fcfs_enum = 0.0
for seq in itertools.product(range(4), repeat=Ts):
    prob = 1.0
    x1 = x2 = Cs
    rev = 0.0
    for a in seq:
        prob *= (p[a] if a < 3 else p0)
        if a == 0 and x1 >= 1:
            x1 -= 1
            rev += f[0]
        elif a == 1 and x2 >= 1:
            x2 -= 1
            rev += f[1]
        elif a == 2 and x1 >= 1 and x2 >= 1:
            x1 -= 1
            x2 -= 1
            rev += f[2]
    fcfs_enum += prob * rev
check(close(fcfs_enum,
            policy_value(2, 0, f, p, Cs, Ts, Vs_s,
                         thr_static), 1e-12),
      "small instance: sequence enumeration = FCFS value")
check(v_rec(Ts, Cs, Cs) >= fcfs_enum,
      "small instance: optimal >= FCFS")

# --- seeded Monte Carlo, all four policies -------------
rng = np.random.default_rng(400)
N_MC = 200_000
masks = {}
for mode, param in ((1, 0), (2, 0), (3, 0), (4, best_pl)):
    masks[mode] = {
        (j, k): accept_mask(mode, param, j, k, f, C,
                            Vs, thr_static)
        for j in range(3) for k in range(1, T + 1)}
for mode, exact in ((1, val_opt), (2, val_fcfs),
                    (3, val_bid), (4, val_prot)):
    x1 = np.full(N_MC, C)
    x2 = np.full(N_MC, C)
    rev = np.zeros(N_MC)
    acc = np.zeros((N_MC, 3))
    for t in range(T):
        k = T - t
        u = rng.random(N_MC)
        for j in range(3):
            lo = p[:j].sum()
            arrive = (u >= lo) & (u < lo + p[j])
            take = arrive & masks[mode][(j, k)][x1, x2]
            rev += take * f[j]
            acc[:, j] += take
            if j in (0, 2):
                x1 = x1 - take
            if j in (1, 2):
                x2 = x2 - take
    se = rev.std(ddof=1) / math.sqrt(N_MC)
    check(abs(rev.mean() - exact) < 5 * se,
          f"MC revenue mode {mode}: {rev.mean():.1f} vs "
          f"{exact:.1f} (5se {5 * se:.1f})")
    if mode == 1:
        for j in range(3):
            sej = acc[:, j].std(ddof=1) / math.sqrt(N_MC)
            check(abs(acc[:, j].mean() - fwd[0][j])
                  < 5 * sej,
                  f"MC accepted product {j + 1}")

# --- expected printed stream ---------------------------
def flat(mat):
    return [float(v) for r in mat for v in r]


expected = (
    [C, T] + list(f) + list(p) + [p0] + list(T * p)
    + [Vopt, pi1_0, pi2_0, pi1_0 + pi2_0, disp0,
       (pi1_0 + pi2_0) - disp0]
    + flat(path) + flat(thr_rows)
    + list(y_dlp) + [dlp_val] + list(bid_static)
    + list(thr_static)
    + vals
    + [best_pl, val_opt - val_fcfs,
       100 * (val_opt - val_fcfs) / val_fcfs,
       val_opt - val_bid, val_opt - val_prot,
       dlp_val - val_opt]
    + prot + flat(fwd) + flat(sens_f) + flat(sens_s)
    + [chk_bell, chk_sym, chk_conc, chk_gap,
       n_disagree, chk_fwd])

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for i, (g, w) in enumerate(zip(v, expected)):
    check(close(g, w), f"printed[{i}] {g} != {w}")

print(f"BIDPRICE: C={C} T={T} f={list(f)} p={list(p)} "
      f"optimal {val_opt:.2f} FCFS {val_fcfs:.2f} "
      f"static-bid {val_bid:.2f} protection PL={best_pl} "
      f"{val_prot:.2f} DLP bound {dlp_val:.0f}; "
      f"bid prices at start {pi1_0:.2f}/{pi2_0:.2f} "
      f"(sum {pi1_0 + pi2_0:.2f} vs displacement "
      f"{disp0:.2f}, through fare {f[2]:.0f}); "
      f"accepted optimal {[round(x, 3) for x in fwd[0][:3]]} "
      f"vs FCFS {[round(x, 3) for x in fwd[1][:3]]}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
