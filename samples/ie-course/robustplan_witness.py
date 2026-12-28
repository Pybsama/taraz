#!/usr/bin/env python3
"""Independent witness for robustplan.m
(budgeted-uncertainty robust production
planning after Bertsimas and Sim 2004:
nominal LP, Gamma sweep and price of
robustness, safety-factor heuristic,
chance-constrained plans, row-sign
scenario evaluation with overtime
penalties, sensitivity, protection
structure, integrality).

Five routes, none sharing the script's
solvers.  (1) scipy HiGHS linprog for
every LP the script solves with the
Taraz linprog (nominal, robust
counterparts, safety plans, clairvoyant
scenarios, sensitivity re-solves), with
shadow prices re-derived by finite-
difference re-solves.  (2) Closed-form
protection function beta(Gamma) (sum of
the largest deviations), budgeted and
full-worst loads, and the normal-
approximation violation probabilities
and expected overloads.  (3) SLSQP on
the second-order-cone chance
constraints, against the script's
cutting-plane profits.  (4) scipy milp
for the integer robust plan.  (5) Seeded
Monte Carlo of independent uniform
coefficient deviations: exact violation
frequencies and expected overtime
penalty against the script's CLT
approximation, including where the
approximation honestly fails (the box
plan, whose true violation probability
is exactly zero, still gets a positive
normal-approximation overload).

Run from the repository root:
  python3 samples/ie-course/robustplan_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linprog, milp, minimize
from scipy.optimize import LinearConstraint, Bounds
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "robustplan.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


c = np.array([42., 35, 58, 27, 64, 31])
A = np.array([
    [2.0, 1.5, 3.0, 1.0, 3.5, 1.2],
    [1.0, 2.5, 1.5, 0.8, 2.0, 2.2],
    [3.0, 2.0, 4.5, 1.5, 5.0, 2.6],
    [0.5, 0.4, 0.9, 0.3, 1.1, 0.6]])
b = np.array([420., 360, 640, 150])
D = np.array([
    [.25, .15, .30, .10, .35, .20],
    [.20, .30, .15, .10, .25, .35],
    [.10, .20, .25, .15, .30, .10],
    [0, 0, 0, 0, 0, 0]])
Ah = A * D
ub = np.array([90., 80, 60, 120, 50, 90])
pen = np.array([30., 25, 12, 0])
n, m, GCH = 6, 4, 2.0


def nominal(Aa=A, bb=b, cc=c, uu=ub):
    r = linprog(-cc, A_ub=Aa, b_ub=bb,
                bounds=[(0, u) for u in uu],
                method="highs")
    return r.x, -r.fun


def robust(G, Ahh=Ah, bb=b, cc=c, uu=ub):
    N = n + m + m * n
    f = np.zeros(N)
    f[:n] = -cc
    Aub, bub = [], []
    for i in range(m):
        row = np.zeros(N)
        row[:n] = A[i]
        row[n + i] = G
        row[n + m + i * n:n + m + (i + 1) * n] = 1
        Aub.append(row)
        bub.append(bb[i])
    for i in range(m):
        for j in range(n):
            row = np.zeros(N)
            row[j] = Ahh[i, j]
            row[n + i] = -1
            row[n + m + i * n + j] = -1
            Aub.append(row)
            bub.append(0.0)
    bounds = [(0, uu[j]) for j in range(n)] \
        + [(0, None)] * (N - n)
    r = linprog(f, A_ub=np.array(Aub),
                b_ub=np.array(bub), bounds=bounds,
                method="highs")
    return r.x[:n], -r.fun


def protection(dev, G):
    s = np.sort(dev)[::-1]
    k = int(math.floor(G))
    frac = G - k
    out = s[:k].sum()
    if k < len(s):
        out += frac * s[k]
    return out


def budget_viol(x, G=GCH):
    return np.array([
        A[i] @ x + protection(Ah[i] * x, G) - b[i]
        for i in range(m)])


def risk(x, G=GCH):
    """Rows: full load, full viol, viol %,
    beta, budgeted load, sd, P(viol) CLT,
    E[overload] normal approx."""
    R = np.zeros((m, 8))
    for i in range(m):
        load = A[i] @ x
        dev = Ah[i] * x
        full = load + dev.sum()
        beta = protection(dev, G)
        sd = math.sqrt((dev ** 2).sum() / 3)
        if sd > 0:
            al = (b[i] - load) / sd
            pv = 1 - norm.cdf(al)
            eo = sd * norm.pdf(al) \
                - (b[i] - load) * (1 - norm.cdf(al))
        else:
            pv, eo = 0.0, max(load - b[i], 0.0)
        R[i] = [full, full - b[i],
                100 * (full - b[i]) / b[i], beta,
                load + beta, sd, pv, eo]
    return R


def shadow_fd(solve, bb=b):
    """Shadow prices by +1 finite-difference
    re-solves, independent of any duals."""
    base = solve(bb)[1]
    out = []
    for i in range(m):
        b2 = bb.copy()
        b2[i] += 1.0
        out.append(solve(b2)[1] - base)
    return np.array(out)


# --- rebuild the printed stream ---
exp = []
special = {}
loose = set()


def put(v, label=None, tol=None):
    if label is not None:
        special[label] = len(exp)
    if tol is not None:
        loose.add(len(exp))
    exp.append(v)


put(n); put(m); put(GCH); put(int((D > 0).sum()))

xn, pn = nominal()
exp += list(xn)
put(pn)
exp += list(A @ xn)
exp += list(b - A @ xn)
shn = shadow_fd(lambda bb: nominal(bb=bb))
exp += list(shn)

Rn = risk(xn)
for i in range(m):
    exp += list(Rn[i])
put(float(pen @ Rn[:, 7]))

Gs = [0, .5, 1, 1.5, 2, 2.5, 3, 4, 6]
sweep = []
for G in Gs:
    xg, pg = robust(G)
    sweep.append(pg)
    put(G); put(pg)
    put(100 * (pn - pg) / pn)
    put(float(xg.sum()))
    put(math.exp(-G ** 2 / (2 * n)))

x2, p2 = robust(GCH)
exp += list(x2)
put(p2)
exp += list(A @ x2)
beta2 = np.array([protection(Ah[i] * x2, GCH)
                  for i in range(m)])
exp += list(beta2)
exp += list(A @ x2 + beta2)
exp += list(b - A @ x2 - beta2)
R2 = risk(x2)
exp += list(R2[:, 1])
exp += list(R2[:, 5])
exp += list(R2[:, 6])
exp += list(R2[:, 7])
put(float(pen @ R2[:, 7]))
sh2 = shadow_fd(lambda bb: robust(GCH, bb=bb))
exp += list(sh2)
for i in range(m):
    put(None, f"z{i}")
for i in range(m):
    put(None, f"psum{i}")

xb, pb = robust(6)
exp += list(xb)
put(pb)
put(100 * (pn - pb) / pn)

safety = {}
for s in [.05, .10, .15, .20]:
    As = A.copy()
    As[:3] *= (1 + s)
    xs, ps = nominal(As)
    safety[s] = xs
    viol = budget_viol(xs)
    put(s); put(ps); put(float(viol.max()))
    put(1.0 if viol.max() <= 1e-6 else 0.0)
for s in [.10, .15]:
    exp += list(safety[s])
    exp += list(budget_viol(safety[s]))

# chance-constrained by SLSQP on the SOC
sig = Ah / 2


def chance(eps):
    zz = norm.ppf(1 - eps)
    cons = [{"type": "ineq",
             "fun": (lambda i: lambda x:
                     b[i] - A[i] @ x - zz * np.sqrt(
                         np.sum((sig[i] * x) ** 2)))(i)}
            for i in range(m)]
    r = minimize(lambda x: -c @ x, xn,
                 jac=lambda x: -c, constraints=cons,
                 bounds=[(0, u) for u in ub],
                 method="SLSQP",
                 options={"ftol": 1e-12,
                          "maxiter": 500})
    return r.x, -r.fun


xc01 = None
for eps in [.10, .05, .01, .001]:
    xc, pc = chance(eps)
    if eps == .01:
        xc01 = xc
    put(eps)
    put(pc, tol=3e-3)
    put(None, f"maxviol{eps}")
for v in xc01:
    put(float(v), tol=3e-3)
for v in budget_viol(xc01):
    put(float(v), tol=3e-3)
for v in risk(xc01)[:, 6]:
    put(float(v), tol=3e-3)

clair = []
scenA = []
for mask in range(8):
    sgn = np.array([
        2 * ((mask >> i) & 1) - 1 if i < 3 else 1
        for i in range(m)], dtype=float)
    Aa = A + sgn[:, None] * Ah
    scenA.append(Aa)
    _, pcl = nominal(Aa)
    clair.append(pcl)
    put(pcl)
put(float(np.mean(clair)))

x1, _ = robust(1)
x3, _ = robust(3)
for xx in [xn, x1, x2, x3, xb, safety[.15]]:
    nets = [c @ xx - pen @ np.maximum(Aa @ xx - b, 0)
            for Aa in scenA]
    put(float(c @ xx))
    put(float(np.mean(nets)))
    put(float(np.min(nets)))

for i in range(m):
    bb = b.copy()
    bb[i] *= 1.1
    _, pi = robust(GCH, bb=bb)
    put(pi); put(pi - p2)
uu = ub.copy()
uu[3] = 132
_, pd = robust(GCH, uu=uu)
put(pd); put(pd - p2)
for scale in [.5, 1.5, 2]:
    put(robust(GCH, Ahh=scale * Ah)[1])
cc = c.copy()
cc[4] *= 1.1
xcp, pcp = robust(GCH, cc=cc)
put(pcp); put(float(xcp[4]))

for i in range(3):
    exp += list(np.sort(Ah[i] * x2)[::-1])
for i in range(3):
    for G in range(7):
        put(protection(Ah[i] * x2, G))

# integer robust plan by scipy milp
N = n + m + m * n
f = np.zeros(N)
f[:n] = -c
Aub, bub = [], []
for i in range(m):
    row = np.zeros(N)
    row[:n] = A[i]
    row[n + i] = GCH
    row[n + m + i * n:n + m + (i + 1) * n] = 1
    Aub.append(row)
    bub.append(b[i])
for i in range(m):
    for j in range(n):
        row = np.zeros(N)
        row[j] = Ah[i, j]
        row[n + i] = -1
        row[n + m + i * n + j] = -1
        Aub.append(row)
        bub.append(0.0)
integrality = np.zeros(N)
integrality[:n] = 1
r = milp(f, integrality=integrality,
         constraints=LinearConstraint(
             np.array(Aub), -np.inf, np.array(bub)),
         bounds=Bounds(np.zeros(N), np.concatenate(
             [ub, np.full(N - n, np.inf)])))
xi, pi = r.x[:n], -r.fun
exp += list(xi)
put(pi); put(p2 - pi); put(100 * (p2 - pi) / p2)
for xx in [np.floor(x2), np.ceil(x2), np.round(x2)]:
    viol = budget_viol(xx)
    put(float(c @ xx))
    put(float(viol.max()))
    put(1.0 if viol.max() <= 1e-6 else 0.0)

mono = all(sweep[k] <= sweep[k - 1] + 1e-6
           for k in range(1, len(sweep)))
flags = [
    budget_viol(xn).max() <= 1e-6,
    budget_viol(x2).max() <= 1e-6,
    risk(xb)[:, 1].max() <= 1e-6,
    budget_viol(safety[.10]).max() <= 1e-6,
    budget_viol(safety[.15]).max() <= 1e-6,
    budget_viol(np.round(x2)).max() <= 1e-6,
    mono,
    math.exp(-GCH ** 2 / (2 * n)) > R2[:, 6].max(),
]
exp += [1.0 if fl else 0.0 for fl in flags]

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp),
      f"printed {len(vals)}, expected {len(exp)}")
for i, want in enumerate(exp):
    if want is None:
        continue
    # chance profits/x come from a cutting
    # plane against SLSQP here: looser tol
    tol = 3e-3 if i in loose else 1e-6
    check(close(vals[i], float(want), tol),
          f"printed[{i}] {vals[i]} != witness {want}")

# z / psum: only the identity
# Gamma*z_i + sum p_ij = beta_i(x) is
# solver-independent (the split is not)
for i in range(m):
    z = vals[special[f"z{i}"]]
    ps = vals[special[f"psum{i}"]]
    check(z >= -1e-9 and ps >= -1e-9,
          f"row {i} negative z/psum")
    check(close(GCH * z + ps, beta2[i], 1e-6),
          f"row {i} G*z+psum {GCH * z + ps} "
          f"!= beta {beta2[i]}")
for eps in [.10, .05, .01, .001]:
    mv = vals[special[f"maxviol{eps}"]]
    check(abs(mv) <= 1e-6,
          f"chance eps={eps} SOC viol {mv}")

# --- Monte Carlo, independent uniforms ---
rng = np.random.default_rng(20261228)
NS = 200000
eta = rng.uniform(-1, 1, size=(NS, 3, n))
mc = {}
for name, xx in [("nominal", xn), ("G2", x2),
                 ("box", xb)]:
    dev = np.einsum("sij,ij,j->si", eta, Ah[:3], xx)
    load = np.array([A[i] @ xx for i in range(3)]) \
        + dev
    pv = (load > b[:3]).mean(axis=0)
    over = np.maximum(load - b[:3], 0)
    exp_pen = float((over * pen[:3]).sum(axis=1)
                    .mean())
    mc[name] = (pv, exp_pen)

# nominal: binding rows violate with
# probability one half by symmetry
for i in range(3):
    check(abs(mc["nominal"][0][i] - 0.5) < 0.01,
          f"MC nominal Pviol row {i} "
          f"{mc['nominal'][0][i]:.4f}")
# G2: CLT approximation against exact MC
for i in range(3):
    check(abs(mc["G2"][0][i] - R2[i, 6]) < 0.01,
          f"MC G2 Pviol row {i} "
          f"{mc['G2'][0][i]:.4f} vs CLT "
          f"{R2[i, 6]:.4f}")
    check(mc["G2"][0][i]
          < math.exp(-GCH ** 2 / (2 * n)),
          f"Bertsimas bound violated row {i}")
# box: bounded support, true probability
# is exactly zero; the normal approx
# still prints a positive overload
check(float(mc["box"][0].max()) == 0.0,
      "box plan violated in MC")
Rb = risk(xb)
check(float(pen @ Rb[:, 7]) > 0,
      "box normal-approx penalty not positive")
# expected overtime penalty, approx vs MC
check(abs(mc["nominal"][1]
          - float(pen @ Rn[:, 7])) < 60,
      f"MC nominal exp penalty "
      f"{mc['nominal'][1]:.1f} vs approx "
      f"{float(pen @ Rn[:, 7]):.1f}")
check(mc["G2"][1] < float(pen @ R2[:, 7]),
      "G2 approx penalty should overstate MC")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (robustplan: "
      f"nominal {pn:.0f} violates full-worst "
      f"by {Rn[0, 1]:.0f}/{Rn[1, 1]:.0f}/"
      f"{Rn[2, 1]:.0f}, Pviol 0.5 on binding "
      f"rows; Gamma=2 profit {p2:.0f} "
      f"(price {100 * (pn - p2) / pn:.1f}%), "
      f"CLT Pviol {R2[0, 6]:.3f}/"
      f"{R2[1, 6]:.3f}/{R2[2, 6]:.3f} vs MC "
      f"{mc['G2'][0][0]:.3f}/{mc['G2'][0][1]:.3f}/"
      f"{mc['G2'][0][2]:.3f}; box {pb:.0f} "
      f"(price {100 * (pn - pb) / pn:.1f}%); "
      f"safety10 infeasible by "
      f"{budget_viol(safety[.10]).max():.1f}, "
      f"safety15 feasible at "
      f"{c @ safety[.15]:.0f}; chance 1% "
      f"{chance(.01)[1]:.0f}; integer {pi:.0f}; "
      f"{len(vals)} printed numbers)")
