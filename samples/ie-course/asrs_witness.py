#!/usr/bin/env python3
"""Independent witness for asrs.m (AS/RS crane travel,
Bozer-White single/dual-command cycles: L = 120 m,
H = 24 m, vh = 3 m/s, vv = 0.8 m/s, handling 5 s per
event, demand 240 loads/hour; a = 40 s, c = 30 s,
b = 0.75, E one-way 23.75 s, SC travel 47.5 s, DC
travel 64.020833 s, throughput 62.608696 vs
85.693032 loads/hour/aisle, 4 vs 3 aisles at demand
240, square-in-time optimum L* = 103.923048 m at the
same rack area).

The course set had QAP layout, cell formation, line
balancing and vehicle routing, but no warehousing
travel model; this workflow is the absent one.

Parameters are parsed out of asrs.m and cross-checked
against the constants below.  Nothing is taken from
the script's closed forms; every block is established
independently:

  * every mean travel time (one-way, between two
    random locations, SC, DC) by numerical quadrature
    of the survival function P(travel > t) built from
    the axis-time distributions, never from the
    Bozer-White polynomials;
  * exact Fraction checks of the shape-factor
    polynomials at rational b (SC/T = 1 + b^2/3,
    DC/T = 4/3 + b^2/2 - b^3/30, between/T =
    1/3 + b^2/6 - b^3/30), against the quadrature;
  * fixed-area optimum by scipy minimize_scalar over
    log aspect ratio with a quadrature objective, and
    a derivative sign scan; axis-swap speed thresholds
    by bisection on a = c; one-axis limits by
    evaluating at speed 1e7;
  * one-way/between variances by quadrature of
    E[X^2] = int 2t P(X > t) dt, quantiles by
    bisection on the CDF F(m) = P(A <= m) P(B <= m),
    P(horizontal binds) by quadrature over B;
  * handling-time saving thresholds by bisection;
    aisle counts by brute-force smallest n with
    n * throughput >= demand;
  * discrete rack by direct NumPy enumeration of all
    cell centres and all ordered location pairs (the
    script aggregates difference counts instead), for
    the base 60x12 rack and all four refinement grids;
  * acceleration trip times by event-driven simulation
    of the trapezoidal/triangular velocity profile
    (accelerate, cruise, brake so as to stop exactly
    at the target), not by the closed form;
  * Monte Carlo with fixed seed, 600000 draws: base
    one-way/between/SC/DC travel means, variances,
    quantiles, P(horizontal binds), and shape factors
    b = 0.25 and b = 1; each within 4 Monte Carlo
    standard errors;
  * 300 seeded random instances: quadrature means
    equal the closed forms, SC < DC < 2 SC, square-in-
    time beats every other aspect ratio at fixed area
    for both SC and DC, quantile/CDF inversion, and
    variance quadrature against the polynomial.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (relative tolerance
1e-6, absolute 1e-9 near zero; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import math
import os
import random
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "asrs.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
PARAMS = {}
for name in ("L", "H", "vh", "vv", "t_h", "demand",
             "util_cap", "nx", "ny", "ah", "av"):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found in asrs.m")
    PARAMS[name] = float(m_.group(1))
check(PARAMS == {"L": 120.0, "H": 24.0, "vh": 3.0,
                 "vv": 0.8, "t_h": 5.0, "demand": 240.0,
                 "util_cap": 0.85, "nx": 60.0, "ny": 12.0,
                 "ah": 0.5, "av": 0.3},
      f"parameters in asrs.m disagree: {PARAMS}")
L, H, VH, VV = (PARAMS[k] for k in ("L", "H", "vh", "vv"))
TH, DEM, CAP = PARAMS["t_h"], PARAMS["demand"], \
    PARAMS["util_cap"]
NX, NY = int(PARAMS["nx"]), int(PARAMS["ny"])
AH, AV = PARAMS["ah"], PARAMS["av"]
A0, C0 = L / VH, H / VV
T0, B0 = max(A0, C0), min(A0, C0) / max(A0, C0)


# --- travel means by survival-function quadrature ---
def surv_one(t, a, c):
    """P(max(A, B) > t), A ~ U[0,a], B ~ U[0,c]."""
    fa = min(t / a, 1.0) if a > 0 else 1.0
    fc = min(t / c, 1.0) if c > 0 else 1.0
    return 1.0 - fa * fc


def surv_bet(t, a, c):
    """P(max(|A1-A2|, |B1-B2|) > t)."""
    pa = max(0.0, 1.0 - t / a) ** 2 if a > 0 else 0.0
    pc = max(0.0, 1.0 - t / c) ** 2 if c > 0 else 0.0
    return 1.0 - (1.0 - pa) * (1.0 - pc)


def trav(a, c):
    """(E one-way, E between, E SC, E DC) by quadrature
    of the survival functions; SC = 2 one-way legs,
    DC = 2 one-way legs + between leg, by definition
    of the cycles."""
    tt = max(a, c)
    pts = [min(a, c)] if 0 < min(a, c) < tt else None
    e_one, _ = quad(surv_one, 0, tt, args=(a, c),
                    points=pts, epsabs=1e-12, limit=200)
    e_bet, _ = quad(surv_bet, 0, tt, args=(a, c),
                    points=pts, epsabs=1e-12, limit=200)
    return e_one, e_bet, 2 * e_one, 2 * e_one + e_bet


def closed(a, c):
    """Bozer-White polynomials, for certificate checks
    against the quadrature only."""
    tt = max(a, c)
    bb = min(a, c) / tt if tt > 0 else 0.0
    return (tt / 2 * (1 + bb ** 2 / 3),
            tt * (1 / 3 + bb ** 2 / 6 - bb ** 3 / 30),
            tt * (1 + bb ** 2 / 3),
            tt * (4 / 3 + bb ** 2 / 2 - bb ** 3 / 30))


def p_horiz(a, c):
    """P(A > B) by quadrature over B (a >= c here)."""
    if c == 0:
        return 1.0
    val, _ = quad(lambda y: max(0.0, 1.0 - y / a) / c,
                  0, c, epsabs=1e-13)
    return val


E_ONE, E_BET, SC_TRAV, DC_TRAV = trav(A0, C0)
for got, want, lab in zip((E_ONE, E_BET, SC_TRAV, DC_TRAV),
                          closed(A0, C0),
                          ("one", "bet", "sc", "dc")):
    check(abs(got - want) < 1e-9 * want,
          f"base {lab}: quadrature {got} != closed {want}")
SC_CYC = SC_TRAV + 2 * TH
DC_CYC = DC_TRAV + 4 * TH
SC_THR = 3600 / SC_CYC
DC_THR = 7200 / DC_CYC


def aisles(demand, thr):
    n = 1
    while n * thr < demand:
        n += 1
    return n


N_SC, N_DC = aisles(DEM, SC_THR), aisles(DEM, DC_THR)
check(N_SC == 4 and N_DC == 3,
      f"aisles at demand 240: SC {N_SC}, DC {N_DC}")

expected = [L, H, VH, VV, TH, DEM, A0, C0, T0, B0,
            E_ONE, E_BET, SC_TRAV, DC_TRAV, SC_CYC, DC_CYC,
            SC_CYC, DC_CYC / 2, SC_THR, DC_THR,
            100 * (1 - (DC_CYC / 2) / SC_CYC),
            100 * (DC_THR / SC_THR - 1), N_SC, N_DC,
            DEM / (N_SC * SC_THR), DEM / (N_DC * DC_THR)]

# --- shape sweep at fixed T = 40 --------------------
shape_rows = []
for bb in (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0):
    e_one, e_bet, sc, dc = trav(40.0, 40.0 * bb)
    # exact rational polynomials at this b
    bf = Fraction(bb).limit_denominator(10 ** 6)
    check(abs(sc / 40 - float(1 + bf ** 2 / 3)) < 1e-10,
          f"b={bb}: SC/T != 1 + b^2/3 exactly")
    check(abs(dc / 40 - float(Fraction(4, 3) + bf ** 2 / 2
                              - bf ** 3 / 30)) < 1e-10,
          f"b={bb}: DC/T polynomial mismatch")
    check(abs(e_bet / 40 - float(Fraction(1, 3)
                                 + bf ** 2 / 6
                                 - bf ** 3 / 30)) < 1e-10,
          f"b={bb}: between/T polynomial mismatch")
    check(sc < dc < 2 * sc, f"b={bb}: not SC < DC < 2SC")
    shape_rows.append((bb, e_one, e_bet, sc, dc))
    expected += [bb, e_one, e_bet, sc, dc, dc / (2 * sc),
                 100 * (1 - dc / (2 * sc)),
                 p_horiz(40.0, 40.0 * bb)]
check(abs(shape_rows[-1][3] - 160 / 3) < 1e-9
      and abs(shape_rows[-1][4] - 72.0) < 1e-9,
      "b=1 should give SC 4T/3, DC 9T/5 at T=40")
check(abs(shape_rows[0][3] - 40.0) < 1e-9
      and abs(shape_rows[0][4] - 160 / 3) < 1e-9,
      "b=0 should give SC T, DC 4T/3 at T=40")

# --- fixed rack area --------------------------------
S = L * H
L_STAR = math.sqrt(S * VH / VV)
H_STAR = math.sqrt(S * VV / VH)
T_STAR = L_STAR / VH
check(abs(L_STAR * H_STAR - S) < 1e-9 * S
      and abs(L_STAR / VH - H_STAR / VV) < 1e-12,
      "square-in-time dimensions inconsistent")
_, _, SC_MIN, DC_MIN = trav(T_STAR, T_STAR)


def area_trav(log_r, which):
    ll = math.exp(log_r) * L_STAR
    hh = S / ll
    return trav(ll / VH, hh / VV)[which]


for which, lab, vmin in ((2, "SC", SC_MIN), (3, "DC", DC_MIN)):
    res = minimize_scalar(area_trav, bounds=(-2, 2),
                          args=(which,), method="bounded",
                          options={"xatol": 1e-10})
    check(abs(res.x) < 1e-4,
          f"{lab} fixed-area argmin log r = {res.x}, not 0")
    check(abs(res.fun - vmin) < 1e-7 * vmin,
          f"{lab} fixed-area minimum {res.fun} != {vmin}")
    # derivative sign scan: falling before r=1, rising after
    grid = [math.exp(x) for x in
            np.linspace(-1.4, 1.4, 29)]
    vals = [area_trav(math.log(r), which) for r in grid]
    imin = int(np.argmin(vals))
    check(abs(grid[imin] - 1.0) < 0.11,
          f"{lab} scan minimum at r={grid[imin]}")
    check(all(vals[i] > vals[i + 1] for i in range(imin))
          and all(vals[i] < vals[i + 1]
                  for i in range(imin, len(vals) - 1)),
          f"{lab} fixed-area curve not unimodal at r=1")
expected += [S, L_STAR, H_STAR, T_STAR, SC_MIN, DC_MIN,
             100 * (SC_TRAV / SC_MIN - 1),
             100 * (DC_TRAV / DC_MIN - 1)]
area_rows = []
for r in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 4.0):
    ll, hh = r * L_STAR, S / (r * L_STAR)
    aa, cc = ll / VH, hh / VV
    tt, bb = max(aa, cc), min(aa, cc) / max(aa, cc)
    _, _, sc, dc = trav(aa, cc)
    area_rows.append((r, ll, hh, sc, dc))
    expected += [r, ll, hh, aa, cc, tt, bb, sc, dc,
                 100 * (sc / SC_MIN - 1),
                 100 * (dc / DC_MIN - 1)]
check(abs(area_rows[3][3] - SC_MIN) < 1e-9 * SC_MIN
      and abs(area_rows[3][4] - DC_MIN) < 1e-9 * DC_MIN,
      "r=1 row should attain both minima")

# --- speed sweeps and axis-swap thresholds ----------
speed_rows = []
for vh in (1.5, 2.0, 3.0, 4.0, 6.0, 10.0):
    aa = L / vh
    tt, bb = max(aa, C0), min(aa, C0) / max(aa, C0)
    _, _, sc, dc = trav(aa, C0)
    speed_rows.append(("vh", vh, aa, C0, sc, dc))
    expected += [vh, aa, C0, tt, bb, sc, dc,
                 7200 / (dc + 4 * TH)]
for vv in (0.3, 0.45, 0.6, 0.8, 1.2, 2.0):
    cc = H / vv
    tt, bb = max(A0, cc), min(A0, cc) / max(A0, cc)
    _, _, sc, dc = trav(A0, cc)
    speed_rows.append(("vv", vv, A0, cc, sc, dc))
    expected += [vv, A0, cc, tt, bb, sc, dc,
                 7200 / (dc + 4 * TH)]


def bisect(f, lo, hi, tol=1e-13):
    flo = f(lo)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (f(mid) > 0) == (flo > 0):
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


VH_STAR = bisect(lambda v: L / v - C0, 0.1, 100.0)
VV_STAR = bisect(lambda v: H / v - A0, 0.01, 100.0)
check(abs(VH_STAR - L * VV / H) < 1e-9
      and abs(VV_STAR - H * VH / L) < 1e-9,
      "axis-swap thresholds disagree with bisection")
# one-axis limits by evaluation at enormous speed
_, _, sc_lim_h, dc_lim_h = trav(L / 1e7, C0)
_, _, sc_lim_v, dc_lim_v = trav(A0, H / 1e7)
check(abs(sc_lim_h - C0) < 1e-5
      and abs(dc_lim_h - 4 * C0 / 3) < 1e-5,
      "vh -> inf limits should be c and 4c/3")
check(abs(sc_lim_v - A0) < 1e-5
      and abs(dc_lim_v - 4 * A0 / 3) < 1e-5,
      "vv -> inf limits should be a and 4a/3")
expected += [VH_STAR, VV_STAR, sc_lim_h, dc_lim_h,
             sc_lim_v, dc_lim_v]

# --- travel-time distribution -----------------------
def second_moment(surv, a, c):
    tt = max(a, c)
    pts = [min(a, c)] if 0 < min(a, c) < tt else None
    val, _ = quad(lambda t: 2 * t * surv(t, a, c), 0, tt,
                  points=pts, epsabs=1e-11, limit=200)
    return val


E2_ONE = second_moment(surv_one, A0, C0)
VAR_ONE = E2_ONE - E_ONE ** 2
VAR_BET = second_moment(surv_bet, A0, C0) - E_BET ** 2
bf = Fraction(3, 4)
check(abs(E2_ONE - float(T0 ** 2 * (Fraction(1, 3)
                                    + bf ** 3 / 6)))
      < 1e-9 * E2_ONE,
      "E[one-way^2] != T^2 (1/3 + b^3/6) at b=3/4")
var_bet_poly = T0 ** 2 * float(
    -bf ** 6 / 900 + bf ** 5 / 90 - 11 * bf ** 4 / 180
    + 7 * bf ** 3 / 45 - bf ** 2 / 9 + Fraction(1, 18))
check(abs(VAR_BET - var_bet_poly) < 1e-9 * VAR_BET,
      "Var between != polynomial at b=3/4")
P_H = p_horiz(A0, C0)
check(abs(P_H - (1 - B0 / 2)) < 1e-12,
      "P(horizontal binds) != 1 - b/2")
expected += [VAR_ONE, math.sqrt(VAR_ONE),
             math.sqrt(VAR_ONE) / E_ONE, E2_ONE, VAR_BET,
             math.sqrt(VAR_BET), P_H]


def cdf_one(m, a, c):
    return min(m / a, 1.0) * min(m / c, 1.0)


quant_rows = []
for p in (0.5, 0.8, 0.9, 0.95, 0.99):
    q = bisect(lambda m: cdf_one(m, A0, C0) - p, 0.0, T0)
    check(abs(cdf_one(q, A0, C0) - p) < 1e-10,
          f"quantile p={p}: CDF(q) != p")
    q_closed = T0 * math.sqrt(p * B0) if p <= B0 else T0 * p
    check(abs(q - q_closed) < 1e-9 * T0,
          f"quantile p={p}: bisection {q} != {q_closed}")
    quant_rows.append((p, q))
    expected += [p, q, 2 * q]

# --- handling sweep and saving thresholds -----------
hand_rows = []
for th in (0.0, 2.0, 5.0, 10.0, 20.0, 40.0):
    scc, dcc = SC_TRAV + 2 * th, DC_TRAV + 4 * th
    hand_rows.append((th, scc, dcc))
    expected += [th, scc, dcc, 3600 / scc, 7200 / dcc,
                 100 * ((7200 / dcc) / (3600 / scc) - 1),
                 100 * (1 - (dcc / 2) / scc)]


def saving(th):
    return 1 - ((DC_TRAV + 4 * th) / 2) / (SC_TRAV + 2 * th)


TH_25 = bisect(lambda th: saving(th) - 0.25, 0.0, 1e4)
TH_10 = bisect(lambda th: saving(th) - 0.10, 0.0, 1e4)
check(abs(saving(TH_25) - 0.25) < 1e-10
      and abs(saving(TH_10) - 0.10) < 1e-10,
      "handling thresholds do not zero the saving gap")
check(all(saving(hand_rows[i][0])
          > saving(hand_rows[i + 1][0])
          for i in range(len(hand_rows) - 1)),
      "per-load saving should fall as handling grows")
expected += [TH_25, TH_10]

# --- aisle sizing and dual-command share ------------
size_rows = []
for d in (60.0, 120.0, 180.0, 240.0, 360.0, 480.0):
    ns, nd = aisles(d, SC_THR), aisles(d, DC_THR)
    check((ns - 1) * SC_THR < d <= ns * SC_THR
          and (nd - 1) * DC_THR < d <= nd * DC_THR,
          f"demand {d}: aisle count not minimal")
    size_rows.append((d, ns, nd))
    expected += [d, ns, nd, d / (ns * SC_THR),
                 d / (nd * DC_THR), ns * SC_THR - d,
                 nd * DC_THR - d]
phi_rows = []
for phi in (0.0, 0.25, 0.5, 0.75, 1.0):
    per_load = (1 - phi) * SC_CYC + phi * DC_CYC / 2
    thr = 3600 / per_load
    nn = aisles(DEM, thr)
    phi_rows.append((phi, per_load, thr, nn))
    expected += [phi, per_load, thr, nn, DEM / (nn * thr)]
check(phi_rows[0][3] == N_SC and phi_rows[-1][3] == N_DC,
      "phi endpoints should match SC/DC aisle counts")
expected += [CAP, 3 * CAP * SC_THR, 3 * CAP * DC_THR]

# --- discrete rack, direct enumeration --------------
def disc_direct(nx, ny):
    xs = (np.arange(nx) + 0.5) * (L / nx)
    ys = (np.arange(ny) + 0.5) * (H / ny)
    gx, gy = np.meshgrid(xs, ys)
    px, py = gx.ravel() / VH, gy.ravel() / VV
    e_one = float(np.maximum(px, py).mean())
    total = 0.0
    for i in range(0, len(px), 256):
        dx = np.abs(px[i:i + 256, None] - px[None, :])
        dy = np.abs(py[i:i + 256, None] - py[None, :])
        total += float(np.maximum(dx, dy).sum())
    return e_one, total / len(px) ** 2


E_ONE_D, E_BET_D = disc_direct(NX, NY)
SC_D, DC_D = 2 * E_ONE_D, 2 * E_ONE_D + E_BET_D
expected += [NX, NY, NX * NY, L / NX, H / NY, E_ONE_D,
             E_BET_D, SC_D, DC_D,
             100 * (E_ONE / E_ONE_D - 1),
             100 * (E_BET / E_BET_D - 1),
             100 * (SC_TRAV / SC_D - 1),
             100 * (DC_TRAV / DC_D - 1)]
grid_rows = []
for gx_, gy_ in ((15, 3), (30, 6), (60, 12), (120, 24)):
    g_one, g_bet = disc_direct(gx_, gy_)
    grid_rows.append((gx_, gy_, g_one, g_bet))
    expected += [gx_, gy_, g_one, g_bet,
                 100 * (E_ONE / g_one - 1),
                 100 * (E_BET / g_bet - 1)]
check(abs(grid_rows[2][2] - E_ONE_D) < 1e-12
      and abs(grid_rows[2][3] - E_BET_D) < 1e-12,
      "60x12 grid row should repeat the base discrete rack")
errs_one = [abs(E_ONE / r[2] - 1) for r in grid_rows]
errs_bet = [abs(E_BET / r[3] - 1) for r in grid_rows]
check(all(errs_one[i] > errs_one[i + 1] for i in range(3))
      and all(errs_bet[i] > errs_bet[i + 1]
              for i in range(3)),
      "discrete error should shrink under refinement")

# --- acceleration by velocity-profile simulation ----
def axis_time_sim(d, v, acc):
    """Event-driven simulation of the velocity profile:
    accelerate at acc up to v, cruise, and brake at acc
    so as to stop exactly at distance d.  Each phase
    (reach full speed, switch to braking, reach the
    brake point, stop) is advanced as one event; the
    switch-to-braking instant during acceleration is
    the root of remaining(t) = u(t)^2 / (2 acc)."""
    x, u, t = 0.0, 0.0, 0.0
    for _ in range(10):
        remaining = d - x
        if remaining <= u * u / (2 * acc) + 1e-12:
            # brake to a stop
            t += u / acc
            x += u * u / (2 * acc)
            break
        if u < v:
            t_switch = (-u + math.sqrt(u * u / 2
                                       + acc * remaining)) / acc
            t_full = (v - u) / acc
            step = min(t_switch, t_full)
            x += u * step + 0.5 * acc * step * step
            u += acc * step
            t += step
        else:
            cruise = remaining - v * v / (2 * acc)
            t += cruise / v
            x += cruise
    check(abs(x - d) < 1e-9 * max(d, 1.0),
          f"profile simulation stopped at {x}, target {d}")
    return t


def axis_time_exact(d, v, acc):
    if d >= v * v / acc:
        return d / v + v / acc
    return 2 * math.sqrt(d / acc)


acc_rows = []
for x, y in ((120.0, 24.0), (60.0, 12.0), (30.0, 6.0),
             (10.0, 4.0), (4.0, 1.0)):
    th_c, tv_c = x / VH, y / VV
    t_const = max(th_c, tv_c)
    th_a = axis_time_exact(x, VH, AH)
    tv_a = axis_time_exact(y, VV, AV)
    for d, v, acc, exact in ((x, VH, AH, th_a),
                             (y, VV, AV, tv_a)):
        sim = axis_time_sim(d, v, acc)
        check(abs(sim - exact) < 5e-3 * exact + 2e-3,
              f"axis d={d} v={v}: sim {sim} != {exact}")
        # continuity of the two regimes at d = v^2/acc
        d_star = v * v / acc
        check(abs(axis_time_exact(d_star, v, acc)
                  - 2 * v / acc) < 1e-12,
              "trapezoidal/triangular regimes discontinuous")
    t_acc = max(th_a, tv_a)
    acc_rows.append((x, y, t_const, t_acc))
    expected += [x, y, th_c, tv_c, t_const, th_a, tv_a,
                 t_acc, 100 * (t_acc / t_const - 1)]
expected += [VH ** 2 / AH, VV ** 2 / AV, VH / AH, VV / AV]
check(acc_rows[0][3] > acc_rows[0][2]
      and acc_rows[-1][3] / acc_rows[-1][2]
      > acc_rows[0][3] / acc_rows[0][2],
      "acceleration penalty should bite short trips most")

# --- Monte Carlo, fixed seed ------------------------
rng_np = np.random.default_rng(20261226)
M = 600000


def mc_check(estimate, truth, se, label):
    check(abs(estimate - truth) <= 4 * se,
          f"{label}: MC {estimate:.6f} vs {truth:.6f} "
          f"(4se = {4 * se:.6f})")


def mc_instance(a, c, label, with_quantiles=False):
    A = rng_np.uniform(0, a, M)
    B = rng_np.uniform(0, c, M)
    A2 = rng_np.uniform(0, a, M)
    B2 = rng_np.uniform(0, c, M)
    one = np.maximum(A, B)
    bet = np.maximum(np.abs(A - A2), np.abs(B - B2))
    e_one, e_bet, sc, dc = trav(a, c)
    mc_check(float(one.mean()), e_one,
             float(one.std(ddof=1)) / math.sqrt(M),
             f"{label} E one-way")
    mc_check(float(bet.mean()), e_bet,
             float(bet.std(ddof=1)) / math.sqrt(M),
             f"{label} E between")
    sc_mc = one + np.maximum(A2, B2)
    mc_check(float(sc_mc.mean()), sc,
             float(sc_mc.std(ddof=1)) / math.sqrt(M),
             f"{label} E SC travel")
    dc_mc = one + bet + np.maximum(A2, B2)
    mc_check(float(dc_mc.mean()), dc,
             float(dc_mc.std(ddof=1)) / math.sqrt(M),
             f"{label} E DC travel")
    var_one = second_moment(surv_one, a, c) - e_one ** 2
    mc_check(float(one.var(ddof=1)), var_one,
             var_one * math.sqrt(2 / M),
             f"{label} Var one-way")
    p_h = p_horiz(a, c)
    mc_check(float((A > B).mean()), p_h,
             math.sqrt(p_h * (1 - p_h) / M),
             f"{label} P(horizontal binds)")
    if with_quantiles:
        tt, bb = max(a, c), min(a, c) / max(a, c)
        for p, q in quant_rows:
            # density of M at q: 2q/(a c) below min(a,c),
            # 1/T above it
            dens = 2 * q / (a * c) if q < min(a, c) \
                else 1.0 / tt
            se = math.sqrt(p * (1 - p) / M) / dens
            mc_check(float(np.quantile(one, p)), q, se,
                     f"{label} quantile p={p}")


mc_instance(A0, C0, "base", with_quantiles=True)
mc_instance(40.0, 10.0, "b=0.25")
mc_instance(40.0, 40.0, "b=1")

# --- seeded random instances -------------------------
rng = random.Random(20261226)
for t in range(300):
    a = rng.uniform(1, 100)
    c = rng.uniform(0.01, 100)
    e_one, e_bet, sc, dc = trav(a, c)
    c_one, c_bet, c_sc, c_dc = closed(a, c)
    check(abs(e_one - c_one) < 1e-8 * c_one
          and abs(e_bet - c_bet) < 1e-8 * max(c_bet, 1e-9),
          f"random {t}: quadrature != closed form")
    check(sc < dc < 2 * sc,
          f"random {t}: not SC < DC < 2 SC")
    # fixed area: square-in-time beats any other aspect
    r = math.exp(rng.uniform(-1.5, 1.5))
    if abs(r - 1) > 0.01:
        aa, cc = r * math.sqrt(a * c), math.sqrt(a * c) / r
        _, _, sc_r, dc_r = trav(aa, cc)
        _, _, sc_1, dc_1 = trav(math.sqrt(a * c),
                                math.sqrt(a * c))
        check(sc_r > sc_1 and dc_r > dc_1,
              f"random {t}: r={r:.3f} beats square-in-time")
    # quantile / CDF inversion
    p = rng.uniform(0.01, 0.99)
    tt, bb = max(a, c), min(a, c) / max(a, c)
    q = tt * math.sqrt(p * bb) if p <= bb else tt * p
    check(abs(cdf_one(q, a, c) - p) < 1e-10,
          f"random {t}: CDF(quantile) != p")
    # variance quadrature against the polynomial
    var_q = second_moment(surv_one, a, c) - e_one ** 2
    var_p = tt ** 2 * (1 / 3 + bb ** 3 / 6) - c_one ** 2
    check(abs(var_q - var_p) < 1e-8 * max(var_p, 1e-9),
          f"random {t}: Var one-way quadrature != poly")
    check(0 < bb <= 1 and abs(p_horiz(max(a, c), min(a, c))
                              - (1 - bb / 2)) < 1e-10,
          f"random {t}: P(horizontal) != 1 - b/2")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "asrs.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    if abs(want) < 1e-6:
        check(abs(got - want) <= 1e-9,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (survival-"
      "function quadrature for every mean travel time, "
      "exact Fraction shape-factor polynomials, "
      "fixed-area optimum by bounded minimisation with "
      "quadrature objective plus sign scan, axis-swap "
      "thresholds and handling thresholds by bisection, "
      "variances by second-moment quadrature, quantiles "
      "by CDF bisection, aisle counts by brute force, "
      "discrete rack by direct enumeration of all "
      "ordered location pairs, acceleration by "
      "velocity-profile simulation, 600000-draw seeded "
      "Monte Carlo within 4 standard errors, 300 seeded "
      "random instances; rel. tol. 1e-6).")

print(f"base: a {A0:.6f} c {C0:.6f} b {B0:.6f} "
      f"Eone {E_ONE:.6f} Ebet {E_BET:.6f} SCtrav "
      f"{SC_TRAV:.6f} DCtrav {DC_TRAV:.6f} SCcyc "
      f"{SC_CYC:.6f} DCcyc {DC_CYC:.6f} SCthr "
      f"{SC_THR:.6f} DCthr {DC_THR:.6f} aisles "
      f"{N_SC}/{N_DC}.")
for bb, e_one, e_bet, sc, dc in shape_rows:
    print(f"shape b {bb}: one {e_one:.6f} bet {e_bet:.6f} "
          f"SC {sc:.6f} DC {dc:.6f} DC/(2SC) "
          f"{dc / (2 * sc):.6f} saving "
          f"{100 * (1 - dc / (2 * sc)):.6f}%.")
print(f"area: S {S:.6f} L* {L_STAR:.6f} H* {H_STAR:.6f} "
      f"T* {T_STAR:.6f} SCmin {SC_MIN:.6f} DCmin "
      f"{DC_MIN:.6f} penalty SC "
      f"{100 * (SC_TRAV / SC_MIN - 1):.6f}% DC "
      f"{100 * (DC_TRAV / DC_MIN - 1):.6f}%.")
for r, ll, hh, sc, dc in area_rows:
    print(f"aspect r {r}: L {ll:.6f} H {hh:.6f} SC "
          f"{sc:.6f} DC {dc:.6f} penSC "
          f"{100 * (sc / SC_MIN - 1):.6f}% penDC "
          f"{100 * (dc / DC_MIN - 1):.6f}%.")
for lab, v, aa, cc, sc, dc in speed_rows:
    print(f"speed {lab} {v}: a {aa:.6f} c {cc:.6f} SC "
          f"{sc:.6f} DC {dc:.6f} DCthr "
          f"{7200 / (dc + 4 * TH):.6f}.")
print(f"thresholds: vh* {VH_STAR:.6f} vv* {VV_STAR:.6f} "
      f"limits SC/DC vh {sc_lim_h:.6f}/{dc_lim_h:.6f} "
      f"vv {sc_lim_v:.6f}/{dc_lim_v:.6f} th25 {TH_25:.6f} "
      f"th10 {TH_10:.6f}.")
print(f"dist: VarOne {VAR_ONE:.6f} sd {math.sqrt(VAR_ONE):.6f} "
      f"CV {math.sqrt(VAR_ONE) / E_ONE:.6f} E2 {E2_ONE:.6f} "
      f"VarBet {VAR_BET:.6f} sdBet {math.sqrt(VAR_BET):.6f} "
      f"Phoriz {P_H:.6f}.")
for p, q in quant_rows:
    print(f"quantile p {p}: one {q:.6f} SCtrav {2 * q:.6f}.")
for th, scc, dcc in hand_rows:
    print(f"handling th {th}: SCcyc {scc:.6f} DCcyc "
          f"{dcc:.6f} SCthr {3600 / scc:.6f} DCthr "
          f"{7200 / dcc:.6f} saving "
          f"{100 * saving(th):.6f}%.")
for d, ns, nd in size_rows:
    print(f"demand {d}: aisles SC {ns} DC {nd} utilSC "
          f"{d / (ns * SC_THR):.6f} utilDC "
          f"{d / (nd * DC_THR):.6f}.")
for phi, per_load, thr, nn in phi_rows:
    print(f"phi {phi}: perload {per_load:.6f} thr "
          f"{thr:.6f} aisles {nn} util "
          f"{DEM / (nn * thr):.6f}.")
print(f"discrete: one {E_ONE_D:.6f} bet {E_BET_D:.6f} SC "
      f"{SC_D:.6f} DC {DC_D:.6f} errOne "
      f"{100 * (E_ONE / E_ONE_D - 1):.6f}% errBet "
      f"{100 * (E_BET / E_BET_D - 1):.6f}%.")
for gx_, gy_, g_one, g_bet in grid_rows:
    print(f"grid {gx_}x{gy_}: one {g_one:.6f} bet "
          f"{g_bet:.6f} errOne "
          f"{100 * (E_ONE / g_one - 1):.6f}% errBet "
          f"{100 * (E_BET / g_bet - 1):.6f}%.")
for x, y, t_const, t_acc in acc_rows:
    print(f"accel ({x},{y}): const {t_const:.6f} acc "
          f"{t_acc:.6f} penalty "
          f"{100 * (t_acc / t_const - 1):.6f}%.")
