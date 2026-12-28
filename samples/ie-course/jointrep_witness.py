#!/usr/bin/env python3
"""Independent witness for jointrep.m (joint replenishment
problem: independent EOQ vs common cycle vs exact
integer-ratio / nested policy vs power-of-two ratios,
relaxed lower bound, major-setup sensitivity, weekly
rounding, super-cycle summary).

Everything is recomputed independently from the
specification in the .m header; the instance parameters
are parsed out of jointrep.m and cross-checked against
constants below.

Independent routes, deliberately different from the .m
(which uses closed-form best-T for each ratio vector,
a vectorised exhaustive search over k in 1..8, and
golden section for the relaxed bound):
(1) Wider exhaustive search. The integer-ratio optimum
    is re-found by brute force over k in 1..16
    (16^5 = 1,048,576 vectors, numpy), for the base
    case and every sensitivity row, so the .m bound
    kmax = 8 is proved non-binding and no ratio vector
    anywhere beats the printed optimum. The
    power-of-two optimum is re-found by itertools
    enumeration of {1,2,4,8}^5.
(2) Numerical optimisation. Independent EOQ cycles,
    the common cycle and the best base period at the
    optimal ratios are re-found by bounded 1-D
    minimisation of the annual-cost functions (no
    square-root formula); the relaxed lower bound is
    re-found by SLSQP over (T, k_1..k_5) with real
    k >= 1, a different formulation from the .m
    golden section on the piecewise relaxed cost.
(3) Trajectory simulation. Over one super-cycle
    (lcm(k) base periods) each item's sawtooth
    inventory Q_i - D_i * (t mod k_i*T) is sampled at
    600,001 points and trapezoid-integrated; setup
    epochs are counted directly. The annualised
    simulated cost must match the printed optimum,
    with no triangular-area formula used.
(4) Structural identities: annual setup cost equals
    annual holding cost at the optimum; lower bound
    <= integer-ratio <= common cycle <= independent;
    power-of-two >= integer-ratio; sensitivity cost
    and saving percent strictly increasing in the
    major setup while every optimal ratio is
    componentwise non-increasing; weekly rounding
    penalty positive but under 1 percent.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import minimize, minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "jointrep.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

S_MAJ = 60.0
D = np.array([30000.0, 12000.0, 3000.0, 800.0, 200.0])
H = np.array([2.0, 4.0, 6.0, 12.0, 20.0])
S_MIN = np.array([15.0, 20.0, 25.0, 30.0, 35.0])
N = 5
KMAX = 8
MULTS = [0.25, 0.5, 1.0, 2.0, 4.0]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=2e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -----------------------
def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


def parse_vector(name):
    m = re.search(rf"^{name} = \[([0-9. ]+)\];", SRC, re.M)
    return [float(x) for x in m.group(1).split()]


check(parse_scalar("S") == S_MAJ, "S in .m")
check(parse_vector("D") == list(D), "D in .m")
check(parse_vector("h") == list(H), "h in .m")
check(parse_vector("s") == list(S_MIN), "s in .m")
check(parse_scalar("n") == N, "n in .m")
check(parse_scalar("kmax") == KMAX, "kmax in .m")


# --- cost functions, from the specification --------------
def ratio_cost(T, k, s_maj=S_MAJ):
    k = np.asarray(k, dtype=float)
    return s_maj / T + float(np.sum(S_MIN / (k * T)
                                    + H * D * k * T / 2))


def best_T_numeric(k, s_maj=S_MAJ):
    r = minimize_scalar(lambda T: ratio_cost(T, k, s_maj),
                        bounds=(1e-4, 2.0), method="bounded",
                        options={"xatol": 1e-14})
    assert r.success
    return float(r.x), float(r.fun)


def brute_integer_ratio(s_maj, kmax_wide=16):
    """Exhaustive over k in 1..kmax_wide, vectorised."""
    combos = kmax_wide ** N
    codes = np.arange(combos)
    A = np.full(combos, float(s_maj))
    B = np.zeros(combos)
    for i in range(N):
        ki = (codes // kmax_wide ** i) % kmax_wide + 1
        A = A + S_MIN[i] / ki
        B = B + H[i] * D[i] * ki
    C = np.sqrt(2 * A * B)
    idx = int(np.argmin(C))
    k = [int((idx // kmax_wide ** i) % kmax_wide) + 1
         for i in range(N)]
    T = math.sqrt(2 * A[idx] / B[idx])
    return k, T, float(C[idx])


# --- (1) independent EOQ and common cycle, numerically ---
ind_rows = []
ind_cost = 0.0
ind_orders = 0.0
for i in range(N):
    r = minimize_scalar(
        lambda T, i=i: (S_MAJ + S_MIN[i]) / T
        + H[i] * D[i] * T / 2,
        bounds=(1e-4, 2.0), method="bounded",
        options={"xatol": 1e-14})
    Ti, ci = float(r.x), float(r.fun)
    ind_rows.append((Ti * 365, D[i] * Ti, ci))
    ind_cost += ci
    ind_orders += 1 / Ti

Tcc, cc = best_T_numeric([1] * N)

# --- (2) integer-ratio optimum, wider brute force --------
kbest, Tbest, cbest = brute_integer_ratio(S_MAJ)
check(max(kbest) < KMAX,
      f"optimal k {kbest} touches .m bound kmax={KMAX}")
T_num, c_num = best_T_numeric(kbest)
check(close(T_num, Tbest, 1e-9) and close(c_num, cbest, 1e-9),
      "numeric best T at optimal k disagrees with brute")

major_yr = S_MAJ / Tbest
minor_yr = float(np.sum(S_MIN / (np.array(kbest) * Tbest)))
hold_yr = float(np.sum(H * D * np.array(kbest) * Tbest / 2))
check(close(major_yr + minor_yr, hold_yr, 1e-12),
      "setup cost != holding cost at optimum")
check(cbest <= cc <= ind_cost,
      "ordering integer <= common <= independent violated")

item_rows = []
for i in range(N):
    cyc = kbest[i] * Tbest
    Qi = D[i] * cyc
    item_rows.append((kbest[i], cyc * 365, Qi, 1 / cyc,
                      Qi / 2, S_MIN[i] / cyc + H[i] * Qi / 2))

# --- (3) relaxed lower bound by SLSQP over (T, k real) --
def relaxed_obj(x):
    T, k = x[0], x[1:]
    return S_MAJ / T + float(np.sum(S_MIN / (k * T)
                                    + H * D * k * T / 2))


r = minimize(relaxed_obj,
             x0=np.array([Tbest] + [float(k) for k in kbest]),
             method="SLSQP",
             bounds=[(1e-4, 2.0)] + [(1.0, None)] * N,
             options={"ftol": 1e-14, "maxiter": 1000})
assert r.success
# SLSQP locates the bound; the printed digits are then
# pinned by bounded 1-D minimisation of the piecewise
# relaxed cost (min over real k >= 1 taken analytically
# per item), and the two must agree.
def relaxed_piecewise(T):
    tot = S_MAJ / T
    for i in range(N):
        kreal = math.sqrt(2 * S_MIN[i] / (H[i] * D[i])) / T
        if kreal >= 1:
            tot += math.sqrt(2 * S_MIN[i] * H[i] * D[i])
        else:
            tot += S_MIN[i] / T + H[i] * D[i] * T / 2
    return tot


rb = minimize_scalar(relaxed_piecewise, bounds=(1e-4, 2.0),
                     method="bounded",
                     options={"xatol": 1e-15})
Tlb, clb = float(rb.x), float(rb.fun)
check(close(clb, float(r.fun), 1e-9),
      "SLSQP bound disagrees with 1-D relaxed bound")
k_relaxed = [max(1.0, math.sqrt(2 * S_MIN[i] / (H[i] * D[i]))
                 / Tlb) for i in range(N)]
for i in range(N):
    check(close(k_relaxed[i], float(r.x[1 + i]), 1e-4),
          f"SLSQP relaxed k[{i}] disagrees")
check(clb <= cbest, "lower bound above integer optimum")
check(0 < 100 * (cbest - clb) / clb < 1.0,
      "integrality gap not in (0, 1)%")

# --- power-of-two by itertools enumeration ---------------
pot_best = None
for k in itertools.product([1, 2, 4, 8], repeat=N):
    A = S_MAJ + sum(S_MIN[i] / k[i] for i in range(N))
    B = sum(H[i] * D[i] * k[i] for i in range(N))
    c = math.sqrt(2 * A * B)
    if pot_best is None or c < pot_best[2]:
        pot_best = (list(k), math.sqrt(2 * A / B), c)
kpot, Tpot, cpot = pot_best
check(cpot >= cbest, "power-of-two beats integer-ratio")

# --- sensitivity rows, each re-solved by wide brute ------
sens_rows = []
for mult in MULTS:
    Sm = S_MAJ * mult
    km, Tm, cm = brute_integer_ratio(Sm)
    indm = 0.0
    for i in range(N):
        ri = minimize_scalar(
            lambda T, i=i, Sm=Sm: (Sm + S_MIN[i]) / T
            + H[i] * D[i] * T / 2,
            bounds=(1e-4, 2.0), method="bounded",
            options={"xatol": 1e-14})
        indm += float(ri.fun)
    _, ccm = best_T_numeric([1] * N, Sm)
    sens_rows.append((mult, Sm, km, Tm, cm, indm, ccm))
    check(cm <= ccm <= indm,
          f"sensitivity mult {mult}: cost ordering violated")
for a, b in zip(sens_rows, sens_rows[1:]):
    check(b[4] > a[4], "sensitivity cost not increasing")
    check(100 * (b[5] - b[4]) / b[5]
          > 100 * (a[5] - a[4]) / a[5],
          "sensitivity saving % not increasing")
    check(all(kb <= ka for ka, kb in zip(a[2], b[2])),
          "optimal ratios not componentwise non-increasing")

# --- weekly rounding --------------------------------------
weeks = round(Tbest * 365 / 7)
Tround = weeks * 7 / 365
cround = ratio_cost(Tround, kbest)
check(0 < 100 * (cround - cbest) / cbest < 1.0,
      "weekly rounding penalty not in (0, 1)%")

# --- super-cycle ------------------------------------------
L = 1
for k in kbest:
    L = L * k // math.gcd(L, k)
orders_super = [L // k for k in kbest]
minor_super = sum(orders_super)
epochs = sum(1 for e in range(L)
             if any(e % k == 0 for k in kbest))

# --- (4) sawtooth simulation over one super-cycle -------
horizon = L * Tbest
t = np.linspace(0, horizon, 600001)
hold_sim = 0.0
for i in range(N):
    cyc = kbest[i] * Tbest
    inv = D[i] * cyc - D[i] * np.mod(t, cyc)
    hold_sim += H[i] * float(np.trapz(inv, t))
setup_sim = epochs * S_MAJ + sum(
    orders_super[i] * S_MIN[i] for i in range(N))
cost_sim = (setup_sim + hold_sim) / horizon
check(close(cost_sim, cbest, 1e-5),
      f"simulated annual cost {cost_sim} != {cbest}")

# --- expected printed stream, in .m order ----------------
expected = [N, S_MAJ] + list(D) + list(H) + list(S_MIN) \
    + [KMAX]
for row in ind_rows:
    expected += list(row)
expected += [ind_cost, ind_orders]
expected += [Tcc * 365, cc, 1 / Tcc, ind_cost - cc,
             100 * (ind_cost - cc) / ind_cost]
expected += [KMAX ** N] + list(kbest) + [
    Tbest * 365, cbest, ind_cost - cbest,
    100 * (ind_cost - cbest) / ind_cost, cc - cbest,
    100 * (cc - cbest) / cc, major_yr, minor_yr, hold_yr]
for row in item_rows:
    expected += list(row)
expected += [Tlb * 365, clb, cbest - clb,
             100 * (cbest - clb) / clb] + k_relaxed
expected += [4 ** N] + list(kpot) + [
    Tpot * 365, cpot, cpot - cbest,
    100 * (cpot - cbest) / cbest]
for mult, Sm, km, Tm, cm, indm, ccm in sens_rows:
    expected += [mult, Sm] + list(km) + [
        Tm * 365, cm, indm, ccm,
        100 * (indm - cm) / indm]
expected += [weeks, Tround * 365, cround, cround - cbest,
             100 * (cround - cbest) / cbest]
expected += [L, L * Tbest * 365] + orders_super \
    + [minor_super, epochs]

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for i, (got, want) in enumerate(zip(v, expected)):
    check(close(got, want),
          f"value {i}: printed {got} != expected {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print("  " + f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value "
      f"checked (integer-ratio optimum re-found by "
      f"brute force over k in 1..16, 1,048,576 vectors, "
      f"base case and all sensitivity rows; independent "
      f"EOQ, common cycle and best base period by scipy "
      f"bounded 1-D minimisation; relaxed lower bound "
      f"by SLSQP over (T, real k); power-of-two by "
      f"itertools enumeration; annual cost by sawtooth "
      f"trajectory simulation over one super-cycle, "
      f"600,001 points; structural identities; two "
      f"mr.run_source runs identical).")
print(f"Integer-ratio k {kbest}, T {Tbest * 365:.4f} d, "
      f"cost {cbest:.4f} vs independent {ind_cost:.4f} "
      f"(saving {100 * (ind_cost - cbest) / ind_cost:.4f}%) "
      f"and common cycle {cc:.4f} "
      f"(saving {100 * (cc - cbest) / cc:.4f}%).")
print(f"Lower bound {clb:.4f} (gap "
      f"{100 * (cbest - clb) / clb:.4f}%); power-of-two "
      f"k {kpot} cost {cpot:.4f} (penalty "
      f"{100 * (cpot - cbest) / cbest:.4f}%); weekly "
      f"rounding {weeks} wk cost {cround:.4f} (penalty "
      f"{100 * (cround - cbest) / cbest:.4f}%).")
print(f"Simulated annual cost {cost_sim:.4f} over "
      f"super-cycle {L} base periods "
      f"({L * Tbest * 365:.4f} d, {epochs} epochs, "
      f"{minor_super} minor setups).")
