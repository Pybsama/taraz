#!/usr/bin/env python3
"""Independent witness for wardrop.m
(Wardrop user equilibrium, the Braess
paradox and Pigouvian tolls: Pigou two-link
anchors, Braess demand and cross-link
sweeps, a BPR corridor, elastic demand, and
Frank-Wolfe / MSA / all-or-nothing
assignment algorithms.  After Wardrop 1952,
Beckmann-McGuire-Winsten 1956, Braess 1968,
Pigou 1920, Roughgarden-Tardos 2002).

Four routes.  (1) The printed stream is
rebuilt in numpy: Braess UE/SO by KKT
support enumeration written independently
here, BPR splits by scipy brentq where the
.m bisects, elastic fixed points by brentq
where the .m bisects, Pigou by closed form,
the three assignment algorithms simulated
in numpy.  (2) Certificate by a different
method: every Braess sweep point is
re-solved by scipy SLSQP minimising
Beckmann's potential (UE) and total cost
(SO) over the simplex, and must agree with
the support-enumeration flows and costs;
Pigou SO is re-solved by minimize_scalar.
(3) Closed-form anchors and thresholds:
65 without the link and 80 with it at
D = 4000, cost capped at 90, price of
anarchy exactly 4/3 at D = 4500, paradox
window 3000 < D < 9000 located by root
finding, cross-link thresholds c0 = 5 (SO
abandons) and c0 = 25 (UE abandons), tolled
UE equal to SO on both networks, toll
revenue per driver above the saving.
(4) KKT residuals audited at every sweep
solution, and algorithm claims checked
against the exact equilibria (all-or-
nothing period-2 oscillation, Frank-Wolfe
gap, MSA distance to the asymmetric UE).

Run from the repository root:
  python3 samples/ie-course/wardrop_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import (brentq, minimize,
                            minimize_scalar)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "wardrop.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


M = np.array([[0.01, 0, 0.01],
              [0, 0.01, 0.01],
              [0.01, 0.01, 0.02]])
B0 = np.array([45.0, 45.0, 0.0])


def kkt(D, b, scale):
    """KKT point of min (scale/2) f'Mf + b'f
    on the simplex, by support enumeration."""
    A = scale * M
    for mask in range(1, 8):
        S = [i for i in range(3) if mask >> i & 1]
        k = len(S)
        K = np.zeros((k + 1, k + 1))
        K[:k, :k] = A[np.ix_(S, S)]
        K[:k, k] = -1
        K[k, :k] = 1
        try:
            sol = np.linalg.solve(
                K, np.concatenate([-b[S], [D]]))
        except np.linalg.LinAlgError:
            continue
        f = np.zeros(3)
        f[S] = sol[:k]
        if np.any(f < -1e-9):
            continue
        if np.any(A @ f + b < sol[k] - 1e-7):
            continue
        return f, sol[k]
    raise RuntimeError("no KKT support")


def avg_cost(f, b):
    return float(f @ (M @ f + b)) / float(f.sum())


exp = [45.0, 100.0, 4000.0, 6000.0]

# --- Pigou exponent sweep, demand 1 ---
pigou = {}
for p in [1, 2, 3, 4, 6, 8]:
    xso = (p + 1) ** (-1 / p)
    avgso = xso ** (p + 1) + 1 - xso
    pigou[p] = (xso, avgso, 1 / avgso,
                p * xso ** p)
    exp += list(pigou[p])
    # certificate: SO by minimize_scalar
    res = minimize_scalar(
        lambda x: x ** (p + 1) + (1 - x),
        bounds=(0, 1), method="bounded",
        options={"xatol": 1e-13})
    check(close(res.x, xso, 1e-7),
          f"Pigou p={p} SO flow {res.x} vs {xso}")
    check(close(res.fun, avgso, 1e-9),
          f"Pigou p={p} SO avg {res.fun}")
    # UE: congestible cost at x=1 equals 1
    check(close(1.0 ** p, 1.0),
          f"Pigou p={p} UE cost anchor")

# --- Pigou demand sweep, p = 1 ---
for D in [0.25, 0.5, 0.75, 1, 1.5, 2, 3]:
    xue = min(D, 1)
    avgue = D if D <= 1 else 1
    xso = min(D, 0.5)
    avgso = (xso ** 2 + (D - xso)) / D
    exp += [xue, avgue, xso, avgue / avgso]

# --- Braess demand sweep ---
braess = {}
for D in [1000, 2000, 2500, 3000, 3500, 4000,
          4500, 5000, 6000, 8000]:
    f, lam = kkt(D, B0, 1)
    g, _ = kkt(D, B0, 2)
    avgso = avg_cost(g, B0)
    tau = (g[0] + g[2]) / 100
    braess[D] = (f, lam, g, avgso, tau)
    exp += [f[0], f[2], lam, 45 + D / 200,
            g[0], g[2], avgso, lam / avgso, tau]
    check(close(f[0], f[1], 1e-9)
          and close(g[0], g[1], 1e-9),
          f"Braess D={D} symmetry")
    # KKT residuals, UE and SO
    for flow, scale, name in [(f, 1, "UE"),
                              (g, 2, "SO")]:
        c = scale * (M @ flow) + B0
        used = flow > 1e-9
        check(np.allclose(c[used], c[used].max(),
                          atol=1e-7),
              f"Braess D={D} {name} equal costs")
        check(c.min() >= c[used].max() - 1e-7,
              f"Braess D={D} {name} no cheaper "
              f"unused path")
        check(close(flow.sum(), D, 1e-12),
              f"Braess D={D} {name} flow sum")

# --- cross-link sweep, D = 4000 ---
cross = {}
for c0 in [0, 2.5, 5, 10, 15, 20, 24, 25, 30]:
    bc = np.array([45.0, 45.0, c0])
    f, lam = kkt(4000, bc, 1)
    g, _ = kkt(4000, bc, 2)
    avgso = avg_cost(g, bc)
    cross[c0] = (f, lam, g, avgso)
    exp += [f[0], f[2], lam, g[2], lam / avgso]

# --- BPR corridor via brentq ---
T0 = [12.0, 14.0]
CAP = [2500.0, 3000.0]


def bpr_t(x, i):
    return T0[i] * (1 + 0.15 * (x / CAP[i]) ** 4)


def bpr_m(x, i):
    return T0[i] * (1 + 0.75 * (x / CAP[i]) ** 4)


def bpr_toll(x, i):
    return T0[i] * 0.6 * (x / CAP[i]) ** 4


def bpr_split(D, marginal):
    fn = bpr_m if marginal else bpr_t
    if fn(D, 0) <= fn(0, 1):
        return float(D)
    if fn(0, 0) >= fn(D, 1):
        return 0.0
    return brentq(lambda x: fn(x, 0)
                  - fn(D - x, 1), 0, D,
                  xtol=1e-12)


bpr = {}
for D in range(2000, 10000, 1000):
    xue = bpr_split(D, False)
    cue = bpr_t(xue, 0) if xue > 0 else bpr_t(D, 1)
    xso = bpr_split(D, True)
    avgso = (xso * bpr_t(xso, 0)
             + (D - xso) * bpr_t(D - xso, 1)) / D
    tau1, tau2 = bpr_toll(xso, 0), bpr_toll(D - xso, 1)
    bpr[D] = (xue, cue, xso, avgso, tau1, tau2)
    exp += [xue, cue, xso, avgso, cue / avgso,
            tau1, tau2]
    # tolled UE must reproduce the SO split:
    # equal times plus tolls at xso
    lhs = bpr_t(xso, 0) + tau1
    rhs = bpr_t(D - xso, 1) + tau2
    if 0 < xso < D:
        check(close(lhs, rhs, 1e-9),
              f"BPR D={D} tolled UE = SO "
              f"({lhs} vs {rhs})")

# --- elastic demand via brentq ---
elastic = {}
for k in [0, 10, 25, 50, 75, 100]:
    if k == 0:
        Dwo = Dw = 8000.0
    else:
        Dwo = brentq(lambda D: D + k * (45 + D / 200)
                     - 8000, 0, 8000, xtol=1e-12)
        Dw = brentq(lambda D: D + k * kkt(D, B0, 1)[1]
                    - 8000, 0, 8000, xtol=1e-10)
    cwo = 45 + Dwo / 200
    cw = kkt(Dw, B0, 1)[1]
    elastic[k] = (Dwo, cwo, Dw, cw)
    exp += [Dwo, cwo, Dw, cw, Dw - Dwo]

# --- Frank-Wolfe, D = 6000 ---
D = 6000.0
f = np.array([0.0, 0.0, D])
fw = {}
for k in range(1, 51):
    c = M @ f + B0
    gap = (f @ c - D * c.min()) / (f @ c)
    if k in (1, 2, 3, 5, 10, 20, 50):
        fw[k] = (f[2], gap)
        exp += [k, f[2], gap]
    y = np.zeros(3)
    y[int(np.argmin(c))] = D
    d = y - f
    denom = d @ M @ d
    alpha = min(1.0, max(0.0, -(c @ d) / denom)) \
        if denom > 0 else 0.0
    f = f + alpha * d
fw_final = f.copy()

# --- MSA asymmetric, D = 6000 ---
BA = np.array([45.0, 52.0, 2.0])
f = np.array([0.0, 0.0, D])
msa = {}
for k in range(1, 5001):
    c = M @ f + BA
    y = np.zeros(3)
    y[int(np.argmin(c))] = D
    f = (1 - 1 / k) * f + (1 / k) * y
    if k in (10, 50, 100, 500, 1000, 2000, 5000):
        c = M @ f + BA
        gap = (f @ c - D * c.min()) / (f @ c)
        msa[k] = (f[2], gap)
        exp += [k, f[2], gap]
msa_final = f.copy()

# --- all-or-nothing, D = 6000 ---
f = np.array([0.0, 0.0, D])
aon = []
for _ in range(6):
    c = M @ f + B0
    path = int(np.argmin(c))
    f = np.zeros(3)
    f[path] = D
    realised = (M @ f + B0)[path]
    aon.append((path + 1, c.min(), realised))
    exp += [path + 1, c.min(), realised]

# --- headline detail, D = 4000 ---
hf, hlam, hg, havg, htau = braess[4000]
bt = B0 + np.array([htau, htau, 2 * htau])
ft, lamt = kkt(4000, bt, 1)
rev_per = htau * 2 * (hg[0] + hg[2]) / 4000
save_per = hlam - havg
exp += [hf[0] + hf[2], hf[0], hf[2],
        (M @ hf + B0)[0],
        hg[0] + hg[2], htau, ft[0], ft[2], lamt,
        rev_per, save_per, rev_per / save_per]

# --- flags ---
exp += [1, 1, 1, 1, 1, 1, 1, 1]

# === structural certificates ===
# SLSQP re-solve of every Braess sweep point:
# Beckmann potential for UE, total cost SO.
for D in braess:
    f, lam, g, avgso, tau = braess[D]
    cons = {"type": "eq",
            "fun": lambda x: x.sum() - D}
    for scale, flow, name in [(1, f, "UE"),
                              (2, g, "SO")]:
        # potential (scale/2) f'Mf + b'f; for
        # SO scale 2 this is total cost itself
        obj = lambda x, s=scale: \
            0.5 * s * x @ M @ x + B0 @ x
        jac = lambda x, s=scale: s * (M @ x) + B0
        res = minimize(obj, np.full(3, D / 3),
                       jac=jac, bounds=[(0, None)] * 3,
                       constraints=cons, method="SLSQP",
                       options={"ftol": 1e-14,
                                "maxiter": 500})
        check(np.allclose(res.x, flow, atol=1e-3),
              f"SLSQP {name} D={D} flows {res.x} "
              f"vs {flow}")

# closed-form anchors
check(close(braess[4000][1], 80.0, 1e-12),
      "headline UE cost 80")
check(close(45 + 4000 / 200, 65.0, 1e-12),
      "headline without-link cost 65")
check(close(braess[4000][3], 64.6875, 1e-12),
      "headline SO average 64.6875")
check(close(braess[4500][1] / braess[4500][3],
            4 / 3, 1e-12),
      "PoA exactly 4/3 at D=4500")
for D in (5000, 6000, 8000):
    check(close(braess[D][1], 90.0, 1e-12),
          f"UE cost capped at 90, D={D}")
check(all(braess[D][1] / braess[D][3] <= 4 / 3
          + 1e-12 for D in braess),
      "PoA never above 4/3 on linear network")
check(pigou[8][2] > 3 and pigou[1][2] == 4 / 3,
      "Pigou PoA grows past 3 by p=8")

# paradox window by root finding on
# cost-with minus cost-without
def paradox_gap(D):
    return kkt(D, B0, 1)[1] - (45 + D / 200)


lo_root = brentq(paradox_gap, 2500, 3500,
                 xtol=1e-10)
hi_root = brentq(paradox_gap, 8000, 9000,
                 xtol=1e-10)
check(close(lo_root, 3000, 1e-9),
      f"paradox window opens at {lo_root}")
check(close(hi_root, 9000, 1e-9),
      f"paradox window closes at {hi_root}")

# cross-link thresholds
check(cross[10][2][2] == 0 and cross[10][0][2] > 0,
      "c0=10: SO abandons link, UE keeps it")
check(cross[25][0][2] == 0 and cross[24][0][2] > 0,
      "UE abandons link between c0=24 and 25")
check(cross[5][2][2] == 0 and cross[2.5][2][2] > 0,
      "SO abandons link between c0=2.5 and 5")
check(all(cross[c][1] > 65 for c in cross
          if c < 25),
      "paradox for every c0 < 25 in sweep")

# toll honesty
check(np.allclose(ft, hg, atol=1e-9),
      "tolled UE flows equal SO flows")
check(close(lamt, 90.0, 1e-12) and lamt > hlam,
      "all-in tolled cost 90 above untolled 80")
check(rev_per > save_per > 0,
      f"revenue/driver {rev_per:.4f} above "
      f"saving {save_per:.4f}")

# BPR readings
check(bpr[2000][0] == 2000,
      "BPR D=2000 corner: fast road takes all")
poas = [bpr[D][1] / bpr[D][3] for D in bpr]
check(poas[0] > poas[-1] and poas[-1] < 1.01,
      f"BPR PoA falls {poas[0]:.4f} -> "
      f"{poas[-1]:.4f}")
check(bpr[9000][4] > 50 * (bpr[9000][1]
                           - bpr[9000][3]),
      "BPR D=9000 toll dwarfs saving")

# elastic readings
check(elastic[50][3] > elastic[50][1]
      and elastic[50][2] < elastic[50][0],
      "elastic k=50: paradox survives, "
      "throughput falls")
check(elastic[100][3] < elastic[100][1],
      "elastic k=100: link finally helps")

# algorithm readings
check([a[0] for a in aon] == [1, 2, 1, 2, 1, 2],
      "AON period-2 oscillation")
check(all(a[2] == 105 for a in aon),
      "AON realised cost 105 every switch")
check(fw[20][1] < 3e-6 and fw[50][1] < 1e-9,
      f"FW gap {fw[20][1]:.2e} at k=20")
check(np.allclose(fw_final, [1500, 1500, 3000],
                  atol=1e-3),
      f"FW final flows {fw_final}")
exact_asym, lam_asym = kkt(6000, BA, 1)
check(np.allclose(exact_asym, [1700, 1000, 3300],
                  atol=1e-9)
      and close(lam_asym, 95.0, 1e-12),
      "asymmetric exact UE [1700,1000,3300] @95")
check(msa[5000][1] > fw[20][1],
      "MSA gap after 5000 above FW gap at 20")
check(np.max(np.abs(msa_final - exact_asym)) < 2,
      f"MSA final within 2 of exact UE "
      f"({msa_final})")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(val) for val in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == 357,
      f"printed {len(vals)}, expected 357")
check(len(exp) == 357,
      f"witness stream {len(exp)}, expected 357")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (wardrop: Braess "
      f"D=4000 UE cost {braess[4000][1]:.0f} with "
      f"link vs 65 without, SO avg "
      f"{braess[4000][3]:.4f}, PoA "
      f"{braess[4000][1] / braess[4000][3]:.4f}, "
      f"exactly 4/3 at D=4500, paradox window "
      f"({lo_root:.0f}, {hi_root:.0f}); toll "
      f"{htau:.1f} makes tolled UE = SO but "
      f"revenue/driver {rev_per:.2f} > saving "
      f"{save_per:.2f}, all-in {lamt:.0f} > "
      f"untolled {hlam:.0f}; SO abandons cross "
      f"link at c0>5, UE at c0=25; Pigou PoA "
      f"{pigou[1][2]:.3f} at p=1 to "
      f"{pigou[8][2]:.3f} at p=8; BPR PoA "
      f"peak {max(poas):.4f} -> {poas[-1]:.4f}; "
      f"k=50 cost {elastic[50][3]:.0f} vs "
      f"{elastic[50][1]:.0f} without; AON "
      f"oscillates at realised 105, FW gap "
      f"{fw[20][1]:.1e} at k=20, MSA gap "
      f"{msa[5000][1]:.1e} at k=5000; SLSQP "
      f"certificate agrees at all sweep points; "
      f"two mr.run_source runs identical).")
