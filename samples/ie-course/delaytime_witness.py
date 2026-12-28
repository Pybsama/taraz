#!/usr/bin/env python3
"""Independent witness for delaytime.m (Christer
delay-time inspection: five seeded defect classes,
Poisson arrivals, Weibull latent delay, one shared
perfect-inspection interval; exact optimum, five
heuristics, break-even inspection price, sweeps,
flatness interval, seeded Monte Carlo).

Independence: the script prices intervals with the
closed-form incomplete-gamma A(T) = integral F and
bisects D(T) = Ci.  Here A(T) is recomputed by
adaptive quadrature (scipy.integrate.quad) of the
delay CDF itself, optima are roots of the
quadrature D(T) - Ci by Brent's method, and the
optimum is additionally certified by direct
minimisation of the quadrature cost rate
(minimize_scalar, bounded) and by derivative sign
change.  Break-evens are certified from the limit
D(T) -> Ci_max evaluated by quadrature at large T
and by showing C(T) exceeds the no-inspection rate
on a grid when Ci > Ci_max.  Heuristics are rebuilt
from their stated definitions (exponential model
solved by quadrature too).  The seeded instance and
the Monte Carlo stream are regenerated from the
Park-Miller recurrence stated in the header; the
Monte Carlo mean is also checked against the
analytic rate within five printed standard errors.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near zero;
the script prints %.10g).  Each comparison and each
certificate counts as one check.  Prints PASS n/n.
"""
import math
import os
import subprocess
import sys

from scipy.integrate import quad
from scipy.optimize import brentq, minimize_scalar
from scipy.special import gamma

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b):
    return abs(a - b) <= 1e-9 + 1e-6 * abs(b)


# --- seeded instance, regenerated ----------------
NC, CI, SEED = 5, 3000.0, 20261227
state = SEED
lam, mdel, ksh, Cp, Cf = [], [], [], [], []
for _ in range(NC):
    draws = []
    for _ in range(5):
        state = (48271 * state) % 2147483647
        draws.append(state / 2147483647)
    lam.append(0.002 + 0.018 * draws[0])
    mdel.append(20 + 100 * draws[1])
    ksh.append(1.2 + 1.8 * draws[2])
    Cp.append(200 + 600 * draws[3])
    Cf.append(4000 + 16000 * draws[4])
eta = [mdel[i] / gamma(1 + 1 / ksh[i]) for i in range(NC)]


# --- quadrature model ----------------------------
def F_of(T, m, k):
    e = m / gamma(1 + 1 / k)
    return 1 - math.exp(-(T / e) ** k)


def A_of(T, m, k):
    """integral_0^T F(s) ds by adaptive quadrature."""
    val, _ = quad(lambda s: F_of(s, m, k), 0, T,
                  epsabs=1e-12, epsrel=1e-12, limit=200)
    return val


def C_of(T, ci, la, md, ks, cp, cf):
    return ci / T + sum(
        la[i] * cp[i]
        + la[i] * (cf[i] - cp[i]) * A_of(T, md[i], ks[i]) / T
        for i in range(len(la)))


def D_of(T, la, md, ks, cp, cf):
    return sum(
        la[i] * (cf[i] - cp[i])
        * (T * F_of(T, md[i], ks[i]) - A_of(T, md[i], ks[i]))
        for i in range(len(la)))


def solve_T(ci, la, md, ks, cp, cf):
    # Expanding bracket: quadrature of A(T) at huge T
    # loses D(T) = T F - A to cancellation, so never
    # evaluate far beyond the root.
    hi = 1.0
    while D_of(hi, la, md, ks, cp, cf) < ci:
        hi *= 2
    return brentq(lambda T: D_of(T, la, md, ks, cp, cf) - ci,
                  1e-9, hi, xtol=1e-11, rtol=1e-13)


# --- run the script ------------------------------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "delaytime.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0, "script exit code")
vals = [float(x) for x in out.stdout.split()]
pos = 0


def expect(value, label):
    global pos
    got = vals[pos] if pos < len(vals) else float("nan")
    pos += 1
    check(close(got, value), f"{label}: printed {got} vs {value}")
    return got


expect(NC, "nc")
expect(CI, "Ci")
expect(SEED, "seed")
for i in range(NC):
    expect(lam[i], f"lam[{i}]")
    expect(mdel[i], f"m[{i}]")
    expect(ksh[i], f"k[{i}]")
    expect(eta[i], f"eta[{i}]")
    expect(Cp[i], f"Cp[{i}]")
    expect(Cf[i], f"Cf[{i}]")
    expect(lam[i] * Cf[i], f"lam*Cf[{i}]")
    expect(lam[i] * (Cf[i] - Cp[i]) * mdel[i], f"contrib[{i}]")

lam_tot = sum(lam)
c_noinsp = sum(lam[i] * Cf[i] for i in range(NC))
ci_max = sum(lam[i] * (Cf[i] - Cp[i]) * mdel[i] for i in range(NC))
expect(lam_tot, "sum lam")
expect(c_noinsp, "no-inspection rate")
expect(sum(lam[i] * Cp[i] for i in range(NC)), "sum lam Cp")
expect(ci_max, "Ci_max")
expect(CI / ci_max, "Ci/Ci_max")
expect(sum(lam[i] * mdel[i] for i in range(NC)) / lam_tot,
       "weighted mean delay")

for T in [7, 14, 21, 30, 45, 60, 90, 180]:
    expect(T, f"grid T={T}")
    expect(C_of(T, CI, lam, mdel, ksh, Cp, Cf), f"C({T})")
    expect(D_of(T, lam, mdel, ksh, Cp, Cf), f"D({T})")

Ts = solve_T(CI, lam, mdel, ksh, Cp, Cf)
Cs = C_of(Ts, CI, lam, mdel, ksh, Cp, Cf)
A_star = [A_of(Ts, mdel[i], ksh[i]) for i in range(NC)]
fail_yr = sum(365.25 * lam[i] * A_star[i] / Ts for i in range(NC))
det_yr = sum(365.25 * lam[i] * (Ts - A_star[i]) / Ts
             for i in range(NC))
prev_day = sum(lam[i] * (Ts - A_star[i]) / Ts * Cp[i]
               for i in range(NC))
break_day = sum(lam[i] * A_star[i] / Ts * Cf[i] for i in range(NC))
expect(Ts, "T*")
expect(Cs, "C(T*)")
expect(c_noinsp - Cs, "saving per day")
expect(100 * (1 - Cs / c_noinsp), "saving percent")
expect(D_of(Ts, lam, mdel, ksh, Cp, Cf), "D(T*)")
expect(D_of(Ts, lam, mdel, ksh, Cp, Cf) - CI, "D(T*)-Ci")
expect(365.25 / Ts, "inspections per year")
expect(365.25 * lam_tot, "defects per year")
expect(fail_yr, "failures per year")
expect(det_yr, "detections per year")
expect(100 * fail_yr / (365.25 * lam_tot), "failure share")
expect(CI / Ts, "inspection cost per day")
expect(prev_day, "preventive cost per day")
expect(break_day, "breakdown cost per day")
expect(365.25 * Cs, "annual cost at T*")
expect(365.25 * c_noinsp, "annual cost never inspecting")

excl = Cs - CI / Ts
for i in range(NC):
    class_day = (lam[i] * Cp[i]
                 + lam[i] * (Cf[i] - Cp[i]) * A_star[i] / Ts)
    expect(365.25 * lam[i] * A_star[i] / Ts, f"fail/yr[{i}]")
    expect(365.25 * lam[i] * (Ts - A_star[i]) / Ts, f"det/yr[{i}]")
    expect(class_day, f"class cost/day[{i}]")
    expect(100 * class_day / excl, f"class share[{i}]")

# --- heuristics from their definitions -----------
contrib = [lam[i] * (Cf[i] - Cp[i]) * mdel[i] for i in range(NC)]
dom = max(range(NC), key=lambda i: contrib[i])
Th = [7.0, 30.0,
      solve_T(CI, lam, mdel, [1.0] * NC, Cp, Cf),
      solve_T(CI, [lam[dom]], [mdel[dom]], [ksh[dom]],
              [Cp[dom]], [Cf[dom]]),
      math.sqrt(2 * CI / sum(lam[i] * (Cf[i] - Cp[i]) / mdel[i]
                             for i in range(NC)))]
for j, t_h in enumerate(Th):
    c_h = C_of(t_h, CI, lam, mdel, ksh, Cp, Cf)
    expect(t_h, f"H{j+1} T")
    expect(c_h, f"H{j+1} C")
    expect(c_h - Cs, f"H{j+1} gap")
    expect(100 * (c_h / Cs - 1), f"H{j+1} gap percent")
    check(c_h >= Cs - 1e-9, f"H{j+1} no better than optimum")

expect(CI / ci_max, "arrival-scale break-even")
expect((CI + sum(lam[i] * Cp[i] * mdel[i] for i in range(NC)))
       / sum(lam[i] * Cf[i] * mdel[i] for i in range(NC)),
       "breakdown-scale break-even")

for ci in [500, 1000, 2000, 3000, 6000, 12000, 24000, 40000]:
    t_i = solve_T(ci, lam, mdel, ksh, Cp, Cf)
    c_i = C_of(t_i, ci, lam, mdel, ksh, Cp, Cf)
    expect(ci, f"Ci sweep {ci}")
    expect(t_i, f"T*(Ci={ci})")
    expect(c_i, f"C*(Ci={ci})")
    expect(100 * (1 - c_i / c_noinsp), f"saving(Ci={ci})")

for s in [0.25, 0.5, 1, 2, 4]:
    la = [s * x for x in lam]
    t_i = solve_T(CI, la, mdel, ksh, Cp, Cf)
    c_i = C_of(t_i, CI, la, mdel, ksh, Cp, Cf)
    expect(s, f"arrival scale {s}")
    expect(t_i, f"T*(lam x{s})")
    expect(c_i, f"C*(lam x{s})")
    expect(s * c_noinsp, f"no-insp(lam x{s})")
    expect(100 * (1 - c_i / (s * c_noinsp)), f"saving(lam x{s})")

for s in [0.5, 0.75, 1, 1.5, 2]:
    ks = [s * x for x in ksh]
    t_i = solve_T(CI, lam, mdel, ks, Cp, Cf)
    c_i = C_of(t_i, CI, lam, mdel, ks, Cp, Cf)
    expect(s, f"shape scale {s}")
    expect(t_i, f"T*(k x{s})")
    expect(c_i, f"C*(k x{s})")
    expect(100 * (1 - c_i / c_noinsp), f"saving(k x{s})")
    expect(ci_max, f"Ci_max invariant(k x{s})")

for s in [0.5, 1, 2]:
    cf = [s * x for x in Cf]
    t_i = solve_T(CI, lam, mdel, ksh, Cp, cf)
    c_i = C_of(t_i, CI, lam, mdel, ksh, Cp, cf)
    expect(s, f"breakdown scale {s}")
    expect(t_i, f"T*(Cf x{s})")
    expect(c_i, f"C*(Cf x{s})")
    expect(s * c_noinsp, f"no-insp(Cf x{s})")
    expect(100 * (1 - c_i / (s * c_noinsp)), f"saving(Cf x{s})")

c08 = C_of(0.8 * Ts, CI, lam, mdel, ksh, Cp, Cf)
c125 = C_of(1.25 * Ts, CI, lam, mdel, ksh, Cp, Cf)
expect(c08, "C(0.8 T*)")
expect(100 * (c08 / Cs - 1), "penalty 0.8 T*")
expect(c125, "C(1.25 T*)")
expect(100 * (c125 / Cs - 1), "penalty 1.25 T*")
target = 1.01 * Cs
t_lo = brentq(lambda T: C_of(T, CI, lam, mdel, ksh, Cp, Cf) - target,
              0.01 * Ts, Ts, xtol=1e-11)
t_hi = brentq(lambda T: C_of(T, CI, lam, mdel, ksh, Cp, Cf) - target,
              Ts, 100 * Ts, xtol=1e-11)
expect(t_lo, "within-1% T_lo")
expect(t_hi, "within-1% T_hi")
expect(t_hi / t_lo, "within-1% ratio")

# --- Monte Carlo: exact stream replication -------
nint = 10000
tot_cost = tot_cost2 = 0.0
tot_fail = tot_det = 0
for _ in range(nint):
    cost = CI
    for i in range(NC):
        lim = math.exp(-lam[i] * Ts)
        cnt, pr = 0, 1.0
        while pr > lim:
            state = (48271 * state) % 2147483647
            pr *= state / 2147483647
            cnt += 1
        for _ in range(cnt - 1):
            state = (48271 * state) % 2147483647
            left = Ts * (1 - state / 2147483647)
            state = (48271 * state) % 2147483647
            u = state / 2147483647
            delay = eta[i] * (-math.log(1 - u)) ** (1 / ksh[i])
            if delay < left:
                cost += Cf[i]
                tot_fail += 1
            else:
                cost += Cp[i]
                tot_det += 1
    tot_cost += cost
    tot_cost2 += cost ** 2
mean_cost = tot_cost / nint
var_cost = tot_cost2 / nint - mean_cost ** 2
mc_rate = mean_cost / Ts
mc_se = math.sqrt(var_cost / nint) / Ts
expect(nint, "MC intervals")
expect(mc_rate, "MC cost per day")
expect(mc_se, "MC standard error")
expect(365.25 * tot_fail / (nint * Ts), "MC failures per year")
expect(365.25 * tot_det / (nint * Ts), "MC detections per year")
check(pos == len(vals), f"printed count {len(vals)} vs consumed {pos}")

# --- certificates --------------------------------
# Direct minimisation of the quadrature cost rate
# agrees with the D(T) = Ci root.
res = minimize_scalar(
    lambda T: C_of(T, CI, lam, mdel, ksh, Cp, Cf),
    bounds=(1, 500), method="bounded",
    options={"xatol": 1e-8})
check(abs(res.x - Ts) < 1e-4, "minimize_scalar T* agrees")
check(close(res.fun, Cs), "minimize_scalar C* agrees")
# Derivative sign: C falling before T*, rising after.
check(D_of(0.5 * Ts, lam, mdel, ksh, Cp, Cf) < CI,
      "D < Ci before T*")
check(D_of(2 * Ts, lam, mdel, ksh, Cp, Cf) > CI,
      "D > Ci after T*")
# D is increasing on the grid (unique root).
d_grid = [D_of(T, lam, mdel, ksh, Cp, Cf)
          for T in [1, 3, 7, 14, 30, 60, 120, 365]]
check(all(d_grid[i] < d_grid[i + 1]
          for i in range(len(d_grid) - 1)), "D increasing")
# D(T) -> Ci_max: at T = 5000 days quadrature D is
# within 0.1 percent of the claimed break-even.
check(abs(D_of(5000, lam, mdel, ksh, Cp, Cf) / ci_max - 1) < 1e-3,
      "D limit is Ci_max")
# Above Ci_max inspection never pays: at Ci = 50000
# every grid interval costs more than never inspecting.
check(all(C_of(T, 50000, lam, mdel, ksh, Cp, Cf) > c_noinsp
          for T in [7, 14, 30, 60, 120, 365, 1000]),
      "Ci > Ci_max never pays")
# Just below Ci_max it still pays, barely.
t_near = solve_T(0.99 * ci_max, lam, mdel, ksh, Cp, Cf)
check(C_of(t_near, 0.99 * ci_max, lam, mdel, ksh, Cp, Cf)
      < c_noinsp, "Ci just below Ci_max still pays")
# Monte Carlo agrees with the analytic rate.
check(abs(mc_rate - Cs) < 5 * mc_se,
      "MC within 5 SE of analytic C(T*)")
check(abs(365.25 * tot_fail / (nint * Ts) - fail_yr)
      < 5 * math.sqrt(fail_yr * 365.25 / (nint * Ts)),
      "MC failures within 5 sigma of analytic")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
