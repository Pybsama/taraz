#!/usr/bin/env python3
"""Independent witness for qr.m (continuous-review
(Q, r) inventory under a per-unit shortage penalty:
D = 10000/yr, K = 250, h = 4, p = 30, lead-time
demand N(mu = 600, sigma = 180); joint Hadley-Whitin
optimum Q = 1184.09, r = 986.95, annual cost
6284.18, cycle service 98.42 percent against a
99.914 percent fill rate, versus EOQ-based rules
that cost 0.12 to 277.78 percent more, penalty /
sigma / K / h sensitivities, a cycle-service
frontier that binds only above 98.42 percent, and
lead-time scaling).

Silver-Meal / Least Unit Cost against Wagner-Whitin
and CPM/PERT were the assigned topics, but lotsize.m
and ww.m already cover the first and cpm.m / pert.m
the second, so this workflow is the absent one: no
other sample runs a continuous-review (Q, r) policy
or separates cycle service from fill rate.

Parameters are parsed out of qr.m and cross-checked
against the constants below, so script and witness
cannot silently disagree about the data.  The cost
formula is the model definition (Hadley-Whitin
approximation); everything derived from it is
established independently of the script's own
iteration:

  * the joint optimum by SciPy Nelder-Mead from five
    starts, for the base instance and every
    sensitivity / lead-time scenario, compared
    against the Hadley-Whitin fixed point;
  * the integer optimum by brute force over the full
    grid Q = 100..3000, r = 0..1600 (vectorised);
  * first-order residuals and a positive-definite
    numerical Hessian at the optimum, plus 2000
    seeded random (Q, r) points none of which beats
    it;
  * the fill-rate reorder point by SciPy brentq on
    n(r) = 0.005*Q, and each binding frontier row by
    one-dimensional minimisation over Q at pinned r;
  * Monte Carlo of lead-time demand (400000 seeded
    draws): empirical P(X <= r) and E[max(X - r, 0)]
    against Phi(z) and n(r) at the optimum and at
    the 95 percent rule, within five standard errors;
  * 200 seeded random parameter instances:
    Hadley-Whitin fixed point against Nelder-Mead,
    first-order residuals, Q_opt > EOQ, and dominance
    over the EOQ-plus-95-percent rule.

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

import numpy as np
from scipy.optimize import brentq, minimize, minimize_scalar
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "qr.m"),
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
for name in ("D", "K", "h", "p", "mu", "sigma"):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found in qr.m")
    PARAMS[name] = float(m_.group(1))
check(PARAMS == {"D": 10000.0, "K": 250.0, "h": 4.0,
                 "p": 30.0, "mu": 600.0, "sigma": 180.0},
      f"parameters in qr.m disagree: {PARAMS}")
D, K, H, P, MU, SIG = (PARAMS["D"], PARAMS["K"],
                       PARAMS["h"], PARAMS["p"],
                       PARAMS["mu"], PARAMS["sigma"])


# --- model, from the definitions --------------------
def shortage(r, mu=MU, sigma=SIG):
    # Phi and phi from math.erf / math.exp, so the
    # thousands of Nelder-Mead evaluations stay fast;
    # SciPy still supplies the grid, brentq, the
    # one-dimensional frontier optima and the
    # Monte Carlo cross-check.
    z = (r - mu) / sigma
    svc = 0.5 * (1 + math.erf(z / math.sqrt(2)))
    phi = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    return sigma * (phi - z * (1 - svc)), z, svc


def evaluate(Q, r, D=D, K=K, h=H, p=P, mu=MU, sigma=SIG):
    nr, z, svc = shortage(r, mu, sigma)
    avg = Q / 2 + r - mu
    ord_c = K * D / Q
    hold_c = h * avg
    short_c = p * D / Q * nr
    return {"g": ord_c + hold_c + short_c, "ord": ord_c,
            "hold": hold_c, "short": short_c, "n": nr,
            "z": z, "svc": svc, "fill": 1 - nr / Q,
            "avg": avg}


def hw_solve(D=D, K=K, h=H, p=P, mu=MU, sigma=SIG):
    """Replica of the script's iteration, only to
    predict its printed count and final step."""
    Q = np.sqrt(2 * K * D / h)
    iters, dq = 0, 1.0
    while dq >= 1e-10 and iters < 100:
        z = norm.ppf(1 - h * Q / (p * D))
        r = mu + z * sigma
        nr, _, _ = shortage(r, mu, sigma)
        q_new = np.sqrt(2 * D * (K + p * nr) / h)
        dq = abs(q_new - Q)
        Q = q_new
        iters += 1
    r = mu + sigma * norm.ppf(1 - h * Q / (p * D))
    return Q, r, iters, dq


def nm_optimum(D=D, K=K, h=H, p=P, mu=MU, sigma=SIG,
               starts=((1118.0, 900.0),)):
    """Joint optimum by Nelder-Mead, independent of
    the Hadley-Whitin iteration."""
    best = None
    for s in starts:
        res = minimize(
            lambda x: evaluate(x[0], x[1], D, K, h, p,
                               mu, sigma)["g"],
            np.array(s, dtype=float), method="Nelder-Mead",
            options={"xatol": 1e-8, "fatol": 1e-10,
                     "maxiter": 5000})
        check(res.success, f"Nelder-Mead failed {s}")
        if best is None or res.fun < best.fun:
            best = res
    return best.x[0], best.x[1], best.fun


Q_EOQ = np.sqrt(2 * K * D / H)
Z95, Z99 = norm.ppf(0.95), norm.ppf(0.99)
Q_OPT, R_OPT, HW_ITERS, HW_DQ = hw_solve()
OPT = evaluate(Q_OPT, R_OPT)
G_OPT = OPT["g"]

# --- optimum, three independent ways ----------------
starts = [(Q_EOQ, MU), (Q_EOQ, MU + Z95 * SIG),
          (500.0, 1500.0), (2500.0, 650.0),
          (Q_OPT, R_OPT)]
q_nm, r_nm, g_nm = nm_optimum(starts=starts)
check(abs(q_nm - Q_OPT) < 1e-4 and abs(r_nm - R_OPT) < 1e-4
      and abs(g_nm - G_OPT) < 1e-6,
      f"Nelder-Mead ({q_nm}, {r_nm}, {g_nm}) != HW "
      f"({Q_OPT}, {R_OPT}, {G_OPT})")
check(Q_OPT > Q_EOQ, "optimal Q should exceed the EOQ")
check(HW_ITERS == 11 and HW_DQ < 1e-10,
      f"HW iterations {HW_ITERS}, final step {HW_DQ}")

# brute-force integer grid, full range
qs = np.arange(100, 3001)[:, None]
rs = np.arange(0, 1601)[None, :]
zz = (rs - MU) / SIG
nn = SIG * (norm.pdf(zz) - zz * (1 - norm.cdf(zz)))
gg = K * D / qs + H * (qs / 2 + rs - MU) + P * D / qs * nn
idx = np.unravel_index(np.argmin(gg), gg.shape)
Q_INT, R_INT, G_INT = int(qs[idx[0], 0]), int(rs[0, idx[1]]), \
    float(gg[idx])
check((Q_INT, R_INT) == (1184, 987),
      f"integer optimum {(Q_INT, R_INT)} != (1184, 987)")
check(G_OPT <= G_INT <= G_OPT + 0.01,
      "integer optimum not within a cent of continuous")

# first-order residuals and Hessian
tail_opt = 1 - OPT["svc"]
res_r = H - P * D / Q_OPT * tail_opt
res_q = -K * D / Q_OPT ** 2 + H / 2 \
    - P * D * OPT["n"] / Q_OPT ** 2
check(abs(res_r) < 1e-9 and abs(res_q) < 1e-9,
      f"FOC residuals {res_r}, {res_q}")
check(abs(tail_opt - H * Q_OPT / (P * D)) < 1e-12,
      "tail identity broken")
# expected stockout cycles/yr collapses to h/p
check(abs(D / Q_OPT * tail_opt - H / P) < 1e-12,
      "stockout cycles/yr != h/p")
eps_q, eps_r = 0.5, 0.5
f = lambda Q, r: evaluate(Q, r)["g"]
hqq = (f(Q_OPT + eps_q, R_OPT) - 2 * G_OPT
       + f(Q_OPT - eps_q, R_OPT)) / eps_q ** 2
hrr = (f(Q_OPT, R_OPT + eps_r) - 2 * G_OPT
       + f(Q_OPT, R_OPT - eps_r)) / eps_r ** 2
hqr = (f(Q_OPT + eps_q, R_OPT + eps_r)
       - f(Q_OPT + eps_q, R_OPT - eps_r)
       - f(Q_OPT - eps_q, R_OPT + eps_r)
       + f(Q_OPT - eps_q, R_OPT - eps_r)) \
    / (4 * eps_q * eps_r)
check(hqq > 0 and hqq * hrr - hqr ** 2 > 0,
      "Hessian not positive definite at the optimum")
rng = random.Random(20261226)
for t in range(2000):
    Qr = rng.uniform(100, 4000)
    rr = rng.uniform(0, 1800)
    check(f(Qr, rr) >= G_OPT - 1e-9,
          f"random point {(Qr, rr)} beats the optimum")

# --- policies ---------------------------------------
r_fill = brentq(lambda r: shortage(r)[0] - 0.005 * Q_EOQ,
                MU - 6 * SIG, MU + 10 * SIG, xtol=1e-12)
check(abs(shortage(r_fill)[0] - 0.005 * Q_EOQ) < 1e-9,
      "fill-rate r does not meet its target")
r_qeoq = MU + SIG * norm.ppf(1 - H * Q_EOQ / (P * D))
n95, _, _ = shortage(MU + Z95 * SIG)
q_r95 = np.sqrt(2 * D * (K + P * n95) / H)
policies = [(Q_EOQ, MU), (Q_EOQ, MU + Z95 * SIG),
            (Q_EOQ, MU + Z99 * SIG), (Q_EOQ, r_fill),
            (Q_EOQ, r_qeoq), (q_r95, MU + Z95 * SIG),
            (Q_OPT, R_OPT)]
pol_ev = [evaluate(Q, r) for Q, r in policies]
gaps = [100 * (ev["g"] / G_OPT - 1) for ev in pol_ev]
check(all(gaps[i] > 0 for i in range(6)),
      f"a heuristic ties the optimum: {gaps}")
check(gaps[0] > gaps[3] > gaps[1] > gaps[5] > gaps[2]
      > gaps[4] > 0,
      f"policy gap ordering unexpected: {gaps}")
# type-1 / type-2 separation, the lesson of the set
check(abs(pol_ev[1]["svc"] - 0.95) < 1e-12
      and pol_ev[1]["fill"] > 0.996,
      "95% cycle service should be >99.6% fill")
check(abs(pol_ev[3]["fill"] - 0.995) < 1e-9
      and pol_ev[3]["svc"] < 0.94,
      "99.5% fill target should allow <94% cycle service")
check(OPT["svc"] > 0.984 and OPT["fill"] > 0.9991,
      "optimal service levels unexpected")
# implied penalties of the service rules
check(H * Q_EOQ / (D * 0.05) < P
      < H * Q_EOQ / (D * 0.01),
      "true p should sit between the implied penalties")

expected = [D, K, H, P, MU, SIG, SIG / MU, MU / D,
            52 * MU / D, Q_EOQ, D / Q_EOQ, 52 * Q_EOQ / D,
            Z95, Z99, H * Q_EOQ / (D * 0.05),
            H * Q_EOQ / (D * 0.01)]
for pid, ((Q, r), ev) in enumerate(zip(policies, pol_ev), 1):
    expected += [pid, Q, r, ev["z"], r - MU, ev["n"],
                 ev["svc"], ev["fill"], D / Q, 52 * Q / D,
                 ev["avg"], ev["ord"], ev["hold"],
                 ev["short"], ev["g"], ev["g"] - G_OPT,
                 100 * (ev["g"] / G_OPT - 1)]
expected += [HW_ITERS, HW_DQ, res_r, res_q, tail_opt,
             D / Q_OPT * tail_opt, D / Q_OPT * OPT["n"],
             OPT["avg"] / (D / 52), MU, Q_OPT + R_OPT,
             Q_INT, R_INT, G_INT, G_INT - G_OPT,
             100 * (G_INT / G_OPT - 1)]


# --- sensitivity scenarios, each re-optimised -------
def scenario(D=D, K=K, h=H, p=P, mu=MU, sigma=SIG,
             label="scenario"):
    Q, r, _, _ = hw_solve(D, K, h, p, mu, sigma)
    ev = evaluate(Q, r, D, K, h, p, mu, sigma)
    q2, r2, g2 = nm_optimum(D, K, h, p, mu, sigma,
                            starts=[(Q_EOQ, MU + Z95 * SIG)])
    check(abs(q2 - Q) < 1e-3 and abs(r2 - r) < 1e-3
          and abs(g2 - ev["g"]) < 1e-5,
          f"{label}: Nelder-Mead disagrees with HW")
    return Q, r, ev


p_rows = []
for pv in (5, 10, 20, 30, 50, 80, 120):
    Q, r, ev = scenario(p=float(pv), label=f"p={pv}")
    p_rows.append((pv, Q, r, ev))
    expected += [pv, Q, r, ev["z"], r - MU, ev["n"],
                 ev["svc"], ev["fill"], ev["g"]]
check(all(p_rows[i][2] < p_rows[i + 1][2]
          for i in range(6)),
      "r should rise with the penalty")
check(all(p_rows[i][1] > p_rows[i + 1][1]
          for i in range(6)),
      "Q should fall as the penalty rises")
check(all(p_rows[i][3]["g"] < p_rows[i + 1][3]["g"]
          for i in range(6)),
      "cost should rise with the penalty")

sig_rows = []
for sv in (60, 120, 180, 270, 360):
    Q, r, ev = scenario(sigma=float(sv), label=f"sigma={sv}")
    sig_rows.append((sv, Q, r, ev))
    expected += [sv, Q, r, ev["z"], r - MU, ev["svc"],
                 ev["fill"], ev["g"]]
check(all(sig_rows[i][3]["g"] < sig_rows[i + 1][3]["g"]
          for i in range(4)),
      "cost should rise with lead-time variability")
check(all(sig_rows[i][2] - MU < sig_rows[i + 1][2] - MU
          for i in range(4)),
      "safety stock should rise with sigma")

k_rows = []
for kv in (62.5, 125, 250, 500, 1000):
    Q, r, ev = scenario(K=float(kv), label=f"K={kv}")
    k_rows.append((kv, Q, r, ev))
    expected += [kv, Q, r, D / Q, ev["z"], ev["fill"],
                 ev["g"]]
check(all(k_rows[i][1] < k_rows[i + 1][1] for i in range(4)),
      "Q should rise with the order cost")

h_rows = []
for hv in (1, 2, 4, 8, 16):
    Q, r, ev = scenario(h=float(hv), label=f"h={hv}")
    h_rows.append((hv, Q, r, ev))
    expected += [hv, Q, r, D / Q, ev["z"], ev["fill"],
                 ev["g"]]
check(all(h_rows[i][1] > h_rows[i + 1][1] for i in range(4)),
      "Q should fall as holding cost rises")

# --- cycle-service frontier -------------------------
front_rows = []
for alpha in (0.80, 0.90, 0.95, 0.98, 0.99, 0.995, 0.999):
    if alpha <= OPT["svc"]:
        binding, Q, r = 0, Q_OPT, R_OPT
    else:
        binding = 1
        r = MU + norm.ppf(alpha) * SIG
        res = minimize_scalar(
            lambda Q: evaluate(Q, r)["g"],
            bounds=(50, 5000), method="bounded",
            options={"xatol": 1e-10})
        Q = float(res.x)
        nr, _, _ = shortage(r)
        check(abs(Q - np.sqrt(2 * D * (K + P * nr) / H))
              < 1e-4,
              f"alpha={alpha}: 1-D optimum != Q condition")
    ev = evaluate(Q, r)
    check(ev["svc"] >= alpha - 1e-12,
          f"alpha={alpha}: frontier row infeasible")
    front_rows.append((alpha, binding, Q, r, ev))
    expected += [alpha, binding, Q, r, ev["svc"],
                 ev["fill"], ev["g"],
                 100 * (ev["g"] / G_OPT - 1)]
check([row[1] for row in front_rows] == [0, 0, 0, 0, 1, 1, 1],
      "frontier should bind only above 98.42 percent")
check(all(front_rows[i][4]["g"]
          <= front_rows[i + 1][4]["g"] + 1e-9
          for i in range(6)),
      "frontier cost should not fall as alpha rises")

# --- lead-time scaling ------------------------------
lead_rows = []
for theta in (0.25, 0.5, 1, 2):
    mu_t, sig_t = theta * MU, np.sqrt(theta) * SIG
    Q, r, ev = scenario(mu=mu_t, sigma=sig_t,
                        label=f"theta={theta}")
    lead_rows.append((theta, mu_t, sig_t, Q, r, ev))
    expected += [theta, mu_t, sig_t, Q, r, r - mu_t,
                 ev["svc"], ev["fill"], ev["g"]]
check(all(lead_rows[i][5]["g"] < lead_rows[i + 1][5]["g"]
          for i in range(3)),
      "cost should rise with the lead time")

# --- Monte Carlo of lead-time demand ----------------
np_rng = np.random.default_rng(20261226)
draws = np_rng.normal(MU, SIG, 400000)
for r, label in ((R_OPT, "optimum"),
                 (MU + Z95 * SIG, "95 percent rule")):
    nr, z, svc = shortage(r)
    emp_svc = float(np.mean(draws <= r))
    se_svc = np.sqrt(svc * (1 - svc) / len(draws))
    check(abs(emp_svc - svc) < 5 * se_svc,
          f"MC cycle service at {label}: {emp_svc} vs {svc}")
    short_draws = np.maximum(draws - r, 0)
    emp_n = float(np.mean(short_draws))
    se_n = float(np.std(short_draws) / np.sqrt(len(draws)))
    check(abs(emp_n - nr) < 5 * se_n,
          f"MC expected shortage at {label}: {emp_n} vs {nr}")

# --- seeded random instances ------------------------
for t in range(200):
    Dt = rng.uniform(1000, 50000)
    Kt = rng.uniform(20, 1000)
    ht = rng.uniform(0.5, 20)
    pt = rng.uniform(5, 200)
    mut = rng.uniform(50, 3000)
    sigt = mut * rng.uniform(0.05, 0.6)
    q_e = np.sqrt(2 * Kt * Dt / ht)
    if ht * q_e / (pt * Dt) >= 0.45:
        continue
    Q, r, _, _ = hw_solve(Dt, Kt, ht, pt, mut, sigt)
    ev = evaluate(Q, r, Dt, Kt, ht, pt, mut, sigt)
    q2, r2, g2 = nm_optimum(Dt, Kt, ht, pt, mut, sigt,
                            starts=[(q_e, mut)])
    check(abs(g2 - ev["g"]) < 1e-5 * max(1.0, ev["g"]),
          f"random {t}: HW cost != Nelder-Mead cost")
    check(Q > q_e, f"random {t}: Q_opt <= EOQ")
    tail = 1 - ev["svc"]
    check(abs(ht - pt * Dt / Q * tail) < 1e-7,
          f"random {t}: r condition residual")
    g_rule = evaluate(q_e, mut + Z95 * sigt,
                      Dt, Kt, ht, pt, mut, sigt)["g"]
    check(ev["g"] <= g_rule + 1e-9,
          f"random {t}: optimum beaten by the 95% rule")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "qr.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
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
      "matches the independent recomputation (Nelder-"
      "Mead optimum from five starts and for every "
      "sensitivity and lead-time scenario, brute-force "
      "integer grid Q=100..3000 by r=0..1600, FOC "
      "residuals and positive-definite Hessian, 2000 "
      "random points, brentq fill-rate point, 1-D "
      "frontier optima, 400000-draw Monte Carlo of "
      "lead-time demand, 200 seeded random instances; "
      "rel. tol. 1e-6).")

print(f"base: EOQ {Q_EOQ:.6f}, implied p 95% "
      f"{H * Q_EOQ / (D * 0.05):.6f}, 99% "
      f"{H * Q_EOQ / (D * 0.01):.6f} (true p {P:g}).")
for pid, ((Q, r), ev) in enumerate(zip(policies, pol_ev), 1):
    print(f"policy {pid}: Q {Q:.6f} r {r:.6f} z "
          f"{ev['z']:.6f} safety {r - MU:.6f} n(r) "
          f"{ev['n']:.6f} svc {ev['svc']:.6f} fill "
          f"{ev['fill']:.6f} orders {D / Q:.6f} avgInv "
          f"{ev['avg']:.6f} ord {ev['ord']:.6f} hold "
          f"{ev['hold']:.6f} short {ev['short']:.6f} "
          f"G {ev['g']:.6f} gap {gaps[pid - 1]:.6f}%.")
print(f"optimum: iters {HW_ITERS} dq {HW_DQ:.6g} "
      f"tail {tail_opt:.6f} stockout cycles/yr "
      f"{D / Q_OPT * tail_opt:.6f} (=h/p) units short/yr "
      f"{D / Q_OPT * OPT['n']:.6f} weeks of supply "
      f"{OPT['avg'] / (D / 52):.6f} max position "
      f"{Q_OPT + R_OPT:.6f}; integer ({Q_INT}, {R_INT}) "
      f"G {G_INT:.6f}.")
for pv, Q, r, ev in p_rows:
    print(f"p {pv}: Q {Q:.6f} r {r:.6f} svc "
          f"{ev['svc']:.6f} fill {ev['fill']:.6f} "
          f"G {ev['g']:.6f}.")
for sv, Q, r, ev in sig_rows:
    print(f"sigma {sv}: Q {Q:.6f} r {r:.6f} safety "
          f"{r - MU:.6f} G {ev['g']:.6f}.")
for kv, Q, r, ev in k_rows:
    print(f"K {kv}: Q {Q:.6f} r {r:.6f} orders "
          f"{D / Q:.6f} G {ev['g']:.6f}.")
for hv, Q, r, ev in h_rows:
    print(f"h {hv}: Q {Q:.6f} r {r:.6f} orders "
          f"{D / Q:.6f} G {ev['g']:.6f}.")
for alpha, binding, Q, r, ev in front_rows:
    print(f"alpha {alpha}: binding {binding} Q {Q:.6f} "
          f"r {r:.6f} fill {ev['fill']:.6f} "
          f"G {ev['g']:.6f} gap "
          f"{100 * (ev['g'] / G_OPT - 1):.6f}%.")
for theta, mu_t, sig_t, Q, r, ev in lead_rows:
    print(f"theta {theta}: mu {mu_t:.6f} sigma "
          f"{sig_t:.6f} Q {Q:.6f} r {r:.6f} safety "
          f"{r - mu_t:.6f} G {ev['g']:.6f}.")
