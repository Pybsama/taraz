#!/usr/bin/env python3
"""Independent witness for eoqdisc.m (EOQ with all-units
quantity discounts + continuous-review (Q,r) policy).

Parameters are parsed out of eoqdisc.m and cross-checked
against the constants below.  Every printed number is then
recomputed by routes independent of the .m script:

  * the discount optimum is certified by brute force over
    every integer Q in 1..8000 under the price schedule,
    not by the candidate-set argument the script uses;
  * the normal loss function G(z) is recomputed by direct
    numerical integration of E[(X-z)+] (scipy.integrate.quad)
    as well as by the closed form;
  * the penalty-optimal (Q,z) fixed point is certified by a
    brute-force grid over z (step 0.0005) minimising the
    annual cost at the script's Q, and by checking both
    Hadley-Whitin first-order conditions as residuals;
  * identities: fill rate, annual shortage, savings,
    service level, and TC ordering between the two policies.

The .m script is run through the Taraz CLI (mr.py); every
printed number is compared at 1e-6 relative (%.10g output).
Each comparison and each extra certificate counts as one
check.  Prints PASS n/n.
"""
import os
import re
import subprocess
import sys

import numpy as np
from scipy import integrate, stats

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "eoqdisc.m")).read()

checks = 0
failures = []


def check(name, got, want, tol=1e-6):
    global checks
    checks += 1
    if abs(got - want) > tol * max(1.0, abs(want)):
        failures.append(f"{name}: got {got!r}, want {want!r}")


def check_true(name, cond):
    global checks
    checks += 1
    if not cond:
        failures.append(name)


# --- parameters: parse from the .m, cross-check constants ---
def grab(pat):
    m = re.search(pat, SRC)
    assert m, pat
    return m.group(1)


D = float(grab(r"D = ([\d.]+);"))
S = float(grab(r"S = ([\d.]+);"))
i = float(grab(r"i = ([\d.]+);"))
b = [float(x) for x in grab(r"b = \[([^\]]+)\];").split()]
c = [float(x) for x in grab(r"c = \[([^\]]+)\];").split()]
sig_d = float(grab(r"sig_d = ([\d.]+);"))
L = float(grab(r"L = ([\d.]+);"))
CSL = float(grab(r"CSL = ([\d.]+);"))
p = float(grab(r"\bp = ([\d.]+);"))
check_true("params D,S,i", (D, S, i) == (20000.0, 150.0, 0.20))
check_true("params schedule", b == [0, 1100, 5000] and c == [20, 19.8, 19.6])
check_true("params sig_d,L,CSL,p", (sig_d, L, CSL, p) == (12.0, 7.0, 0.95, 8.0))


def price(Q):
    pr = c[0]
    for bj, cj in zip(b, c):
        if Q >= bj:
            pr = cj
    return pr


def TC(Q):
    pr = price(Q)
    return D * pr + (D / Q) * S + (Q / 2) * i * pr


# --- independent recomputation ---
eoq = [np.sqrt(2 * D * S / (i * cj)) for cj in c]
# brute-force integer grid over the whole schedule
Qs = np.arange(1, 8001, dtype=float)
prices = np.array([price(q) for q in Qs])
tcs = D * prices + (D / Qs) * S + (Qs / 2) * i * prices
q_grid = Qs[np.argmin(tcs)]
# candidate-set optimum (for the exact printed values)
cand = [e for e, bj in zip(eoq, b)
        if bj <= e < (b[b.index(bj) + 1] if b.index(bj) + 1 < len(b) else np.inf)]
cand += [bj for bj in b if bj > 0]
Qstar = min(cand, key=TC)
cstar = price(Qstar)
TCstar = TC(Qstar)
TCnodisc = D * c[0] + (D / eoq[0]) * S + (eoq[0] / 2) * i * c[0]
orders = D / Qstar
cycle_days = 365 / orders

mu_L = (D / 365) * L
sig_L = sig_d * np.sqrt(L)


def loss_closed(z):
    return stats.norm.pdf(z) - z * stats.norm.sf(z)


def loss_quad(z):
    val, _ = integrate.quad(lambda x: (x - z) * stats.norm.pdf(x), z, np.inf)
    return val


z95 = stats.norm.ppf(CSL)
SS95 = z95 * sig_L
r95 = mu_L + SS95
ESC95 = sig_L * loss_closed(z95)
fill95 = 1 - ESC95 / Qstar
short95 = orders * ESC95

# penalty optimum: solve the two FOCs by nested bisection on z
# (independent of the script's fixed-point iteration)
def foc_residual(z):
    esc = sig_L * loss_closed(z)
    q = np.sqrt(2 * D * (S + p * esc) / (i * cstar))
    return stats.norm.sf(z) - q * i * cstar / (p * D), q


lo, hi = -2.0, 5.0
for _ in range(200):
    mid = 0.5 * (lo + hi)
    if foc_residual(mid)[0] > 0:
        lo = mid
    else:
        hi = mid
zopt = 0.5 * (lo + hi)
_, Qjoint = foc_residual(zopt)
ESCopt = sig_L * loss_closed(zopt)
ropt = mu_L + zopt * sig_L


def annual_cost(Q, z):
    esc = sig_L * loss_closed(z)
    return (D * cstar + (D / Q) * S + (Q / 2) * i * cstar
            + z * sig_L * i * cstar + (D / Q) * p * esc)


TCjoint = annual_cost(Qjoint, zopt)
TCserv = annual_cost(Qstar, z95)
CSLopt = stats.norm.cdf(zopt)
fillopt = 1 - ESCopt / Qjoint

expected = [eoq[0], eoq[1], eoq[2], Qstar, cstar, TCstar, TCnodisc,
            TCnodisc - TCstar, orders, cycle_days, mu_L, sig_L,
            z95, SS95, r95, ESC95, fill95, short95, zopt, ropt,
            ESCopt, Qjoint, TCjoint, TCserv, CSLopt, fillopt]
names = ["eoq1", "eoq2", "eoq3", "Qstar", "cstar", "TCstar",
         "TCnodisc", "savings", "orders", "cycle_days", "mu_L",
         "sig_L", "z95", "SS95", "r95", "ESC95", "fill95",
         "short95", "zopt", "ropt", "ESCopt", "Qjoint",
         "TCjoint", "TCserv", "CSLopt", "fillopt"]

# --- run the script through the Taraz CLI ---
root = os.path.dirname(os.path.dirname(HERE))
out = subprocess.run([sys.executable, os.path.join(root, "mr.py"),
                      os.path.join(HERE, "eoqdisc.m")],
                     capture_output=True, text=True, timeout=300)
check_true("taraz CLI exit 0", out.returncode == 0)
printed = [float(x) for x in out.stdout.split()]
check_true("printed count", len(printed) == len(expected))
for name, got, want in zip(names, printed, expected):
    check(name, got, want)

# --- extra certificates ---
check_true("grid argmin within 1 of Qstar", abs(q_grid - Qstar) <= 1)
check_true("TCstar <= grid min + 1", TCstar <= tcs.min() + 1.0)
check("loss G(z95) quad vs closed", loss_quad(z95), loss_closed(z95), 1e-9)
check("loss G(zopt) quad vs closed", loss_quad(zopt), loss_closed(zopt), 1e-9)
check("FOC1 residual", stats.norm.sf(zopt),
      Qjoint * i * cstar / (p * D), 1e-9)
check("FOC2 residual", Qjoint ** 2,
      2 * D * (S + p * ESCopt) / (i * cstar), 1e-9)
# brute-force z grid at Qjoint: script's z must minimise cost
zs = np.arange(-1.0, 4.0001, 0.0005)
costs = np.array([annual_cost(Qjoint, z) for z in zs])
check_true("z grid argmin within step of zopt",
           abs(zs[np.argmin(costs)] - zopt) <= 0.001)
check_true("joint policy cheaper than service policy", TCjoint < TCserv)
check_true("discount saving positive", TCnodisc > TCstar)
check_true("fill rate exceeds CSL", fill95 > CSL and fillopt > CSLopt)
check("orders*cycle_days = 365", orders * cycle_days, 365.0, 1e-12)
check_true("Qstar in middle bracket", b[1] <= Qstar < b[2])

if failures:
    print("FAIL", f"{checks - len(failures)}/{checks}")
    for f in failures:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
