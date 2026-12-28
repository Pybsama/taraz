#!/usr/bin/env python3
"""Independent witness for emsr.m (airline revenue
management, one leg, four fare classes: EMSR-b
protection levels and nested booking limits against
EMSR-a, first-come-first-served, and the exact
dynamic-programming optimum; capacity and cheapest-fare
sensitivity).

Everything is recomputed independently from the
specification in the .m header; parameters are parsed
out of emsr.m and cross-checked against constants
below.

Independent routes, deliberately different from the .m:
(1) EMSR-b / EMSR-a protections from scipy.stats.norm
    first principles, each also verified through its
    defining survival condition P(D_bar > y) = ratio.
(2) Expected revenues by explicit remaining-seats
    transition matrices built entry by entry from the
    discretised demand pmf (the .m propagates with
    survival sums and slice updates instead).
(3) The optimum three ways: a DP that maximises over
    every acceptance count x explicitly (the .m uses
    the marginal-value protection shortcut), with
    concavity of every value function checked; an
    exhaustive tensor evaluation of ALL monotone
    protection triples 0 <= y1 <= y2 <= y3 <= cap
    (302621 triples at cap 120), whose maximum must
    equal the DP value and be attained at the printed
    optimal triple; and the printed optimal outcome,
    whose revenue must equal the DP value.
(4) Seeded Monte Carlo of the booking process
    (200000 flights, cheapest class first) for EMSR-b,
    EMSR-a, FCFS and the DP optimum; simulated revenue
    and load must sit within four standard errors of
    the exact expectations.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import os
import re
import sys

import numpy as np
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "emsr.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

F = np.array([1000., 700., 450., 250.])
MU = np.array([20., 30., 40., 55.])
SIGMA = np.array([7., 10., 13., 17.])
CAP = 120
K = 4
CAPS = [100, 110, 120, 130, 140]
F4S = [150., 200., 250., 300., 350.]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
def parse_array(name):
    body = re.search(rf"^{name} = \[([0-9. ]+)\];", SRC,
                     re.M).group(1)
    return [float(v) for v in body.split()]


check(parse_array("f") == F.tolist(), "f in .m disagrees")
check(parse_array("mu") == MU.tolist(), "mu in .m disagrees")
check(parse_array("sigma") == SIGMA.tolist(),
      "sigma in .m disagrees")
check(parse_array("caps") == [float(c) for c in CAPS],
      "caps in .m disagrees")
check(parse_array("f4s") == F4S, "f4s in .m disagrees")
check(int(re.search(r"^cap = ([0-9]+);", SRC, re.M).group(1))
      == CAP, "cap in .m disagrees")

# --- independent model -----------------------------------
def demand_pmf(mu_k, sigma_k, cap):
    d = np.arange(cap + 1)
    p = norm.cdf(d + 0.5, mu_k, sigma_k) \
        - norm.cdf(d - 0.5, mu_k, sigma_k)
    p[0] = norm.cdf(0.5, mu_k, sigma_k)
    p[cap] = norm.sf(cap - 0.5, mu_k, sigma_k)
    return p


def protections(f, mu, sigma):
    """EMSR-b and EMSR-a real protections + aggregates."""
    yb, ya, agg_mu, agg_sigma, f_bar = [], [], [], [], []
    for j in range(K - 1):
        am = mu[:j + 1].sum()
        asg = float(np.sqrt((sigma[:j + 1] ** 2).sum()))
        fb = float((mu[:j + 1] * f[:j + 1]).sum() / am)
        agg_mu.append(am)
        agg_sigma.append(asg)
        f_bar.append(fb)
        yb.append(float(norm.ppf(1 - f[j + 1] / fb, am, asg)))
        ya.append(float(sum(
            norm.ppf(1 - f[j + 1] / f[i], mu[i], sigma[i])
            for i in range(j + 1))))
    return (np.array(yb), np.array(ya), np.array(agg_mu),
            np.array(agg_sigma), np.array(f_bar))


def integerize(y, cap):
    out, running = [], 0
    for v in y:
        v = min(cap, max(0, int(np.ceil(v))))
        v = max(v, running)
        running = v
        out.append(v)
    return np.array(out)


def transition(mu_k, sigma_k, cap, floor_y):
    """Explicit matrix T[r, r'] and expected-accepted
    vector a[r] for one class booking against a
    protection floor."""
    pmf = demand_pmf(mu_k, sigma_k, cap)
    r = np.arange(cap + 1)[:, None]
    d = np.arange(cap + 1)[None, :]
    take = np.minimum(d, np.maximum(0, r - floor_y))
    rem = r - take
    T = np.zeros((cap + 1, cap + 1))
    np.add.at(T, (np.broadcast_to(r, rem.shape).ravel(),
                  rem.ravel()),
              np.broadcast_to(pmf[None, :], rem.shape).ravel())
    a = (pmf[None, :] * take).sum(axis=1)
    return T, a


def outcome(f, mu, sigma, cap, y_int):
    """Exact expected accepted per class, revenue, load
    by explicit transition matrices, cheapest first."""
    p = np.zeros(cap + 1)
    p[cap] = 1.0
    acc = np.zeros(K)
    for k in range(K - 1, -1, -1):
        floor_y = 0 if k == 0 else int(y_int[k - 1])
        T, a = transition(mu[k], sigma[k], cap, floor_y)
        acc[k] = float(p @ a)
        p = p @ T
    load = cap - float(np.arange(cap + 1) @ p)
    return acc, float(f @ acc), load


def dp_optimum(f, mu, sigma, cap):
    """Exact optimum maximising over every acceptance
    count explicitly. Returns (ystar, value, marginals
    per stage)."""
    G = np.zeros(cap + 1)
    ystar = []
    stage_marginals = []
    for j in range(K):
        if j > 0:
            marg = np.diff(G)
            stage_marginals.append(marg)
            ystar.append(int(np.sum(marg > f[j])))
        pmf = demand_pmf(mu[j], sigma[j], cap)
        Gn = np.zeros(cap + 1)
        for r in range(cap + 1):
            # value of accepting x = 0..r seats, then the
            # demand cap x <= D is applied per demand draw
            vals = f[j] * np.arange(r + 1) + G[r::-1]
            best = np.maximum.accumulate(vals)  # best[x<=m]
            m = np.minimum(np.arange(cap + 1), r)
            Gn[r] = float(pmf @ best[m])
        G = Gn
    return np.array(ystar), float(G[cap]), stage_marginals


yb, ya, agg_mu, agg_sigma, f_bar = protections(F, MU, SIGMA)
yb_int, ya_int = integerize(yb, CAP), integerize(ya, CAP)
booking = CAP - np.concatenate([[0], yb_int])
acc_b, rev_b, load_b = outcome(F, MU, SIGMA, CAP, yb_int)
acc_a, rev_a, load_a = outcome(F, MU, SIGMA, CAP, ya_int)
acc_0, rev_0, load_0 = outcome(F, MU, SIGMA, CAP,
                               np.zeros(K - 1, int))
ystar, dp_value, stage_marginals = dp_optimum(F, MU, SIGMA, CAP)
booking_opt = CAP - np.concatenate([[0], ystar])
acc_opt, rev_opt, load_opt = outcome(F, MU, SIGMA, CAP, ystar)

# defining survival condition of each EMSR-b protection
for j in range(K - 1):
    sf = norm.sf(yb[j], agg_mu[j], agg_sigma[j])
    check(close(sf, F[j + 1] / f_bar[j], 1e-9),
          f"EMSR-b defining condition j={j + 1}")
# EMSR-a and EMSR-b coincide at j = 1 (Littlewood)
check(close(ya[0], yb[0], 1e-12), "j=1 EMSR-a != EMSR-b")
# nesting / monotonicity structure
check(bool(np.all(np.diff(yb_int) >= 0)), "yb_int not monotone")
check(bool(np.all(np.diff(booking) <= 0)),
      "booking limits not nested")
check(bool(np.all(np.diff(ystar) >= 0)), "ystar not monotone")
# concavity: marginals of each DP value function fall
for j, marg in enumerate(stage_marginals):
    check(bool(np.all(np.diff(marg) <= 1e-9)),
          f"DP value function stage {j + 1} not concave")
    check(bool(np.all(marg >= -1e-9)),
          f"DP marginals negative stage {j + 1}")
# DP value equals the optimal triple's exact revenue
check(close(rev_opt, dp_value, 1e-9),
      "optimal outcome revenue != DP value")
# heuristics cannot beat the optimum; gaps are small
check(rev_b <= dp_value + 1e-9, "EMSR-b beats DP optimum")
check(rev_a <= dp_value + 1e-9, "EMSR-a beats DP optimum")
check(100 * (dp_value - rev_b) / dp_value < 0.05,
      "EMSR-b gap to optimal >= 0.05%")
check(100 * (dp_value - rev_a) / dp_value < 0.05,
      "EMSR-a gap to optimal >= 0.05%")
# observed ordering on this instance (checked, not assumed
# in the .m): EMSR-a edges out EMSR-b, both far above FCFS
check(rev_a > rev_b > rev_0, "revenue ordering a > b > FCFS")
check(load_0 > load_b > load_opt, "load ordering FCFS > b > opt")

# --- exhaustive monotone protection triples --------------
# Revenue tensor R[y3, y2, y1] over every floor triple,
# built by tensor contraction of the explicit
# transition matrices; classes book 4, 3, 2, 1.
T = {}
A = {}
for k in range(K):
    for y in range(CAP + 1):
        T[k, y], A[k, y] = transition(MU[k], SIGMA[k], CAP, y)
D4 = np.array([T[3, y][CAP] for y in range(CAP + 1)])
rev4 = F[3] * np.array([A[3, y][CAP] for y in range(CAP + 1)])
T3 = np.array([T[2, y] for y in range(CAP + 1)])
A3 = np.array([A[2, y] for y in range(CAP + 1)])
D32 = np.einsum('yr,zrs->yzs', D4, T3)
rev3 = F[2] * np.einsum('yr,zr->yz', D4, A3)
A2 = np.array([A[1, y] for y in range(CAP + 1)])
rev2 = F[1] * np.einsum('yzs,xs->yzx', D32, A2)
# class-1 expected accepted after class 2 leaves t seats
h = np.array([T[1, y] @ A[0, 0] for y in range(CAP + 1)])
rev1 = F[0] * np.einsum('yzs,xs->yzx', D32, h)
R = rev4[:, None, None] + rev3[:, :, None] + rev2 + rev1
triples = [(y1, y2, y3) for y3 in range(CAP + 1)
           for y2 in range(y3 + 1) for y1 in range(y2 + 1)]
check(len(triples) == 302621,
      f"monotone triple count {len(triples)} != 302621")
best = -1.0
best_triples = []
for (y1, y2, y3) in triples:
    val = R[y3, y2, y1]
    if val > best + 1e-9:
        best, best_triples = val, [(y1, y2, y3)]
    elif val > best - 1e-9:
        best_triples.append((y1, y2, y3))
check(close(best, dp_value, 1e-9),
      "exhaustive triple maximum != DP value")
check(tuple(int(v) for v in ystar) in best_triples,
      "DP optimal triple not an exhaustive argmax")
check(close(R[yb_int[2], yb_int[1], yb_int[0]], rev_b, 1e-9),
      "tensor revenue at EMSR-b triple != exact revenue")
check(close(R[ya_int[2], ya_int[1], ya_int[0]], rev_a, 1e-9),
      "tensor revenue at EMSR-a triple != exact revenue")
check(close(R[0, 0, 0], rev_0, 1e-9),
      "tensor revenue at zero triple != FCFS revenue")

# --- seeded Monte Carlo of the booking process -----------
rng = np.random.default_rng(20261225)
N = 200000
demand = np.clip(np.rint(rng.normal(MU, SIGMA, (N, K))),
                 0, CAP).astype(int)
mc = {}
for name, y in [("EMSR-b", yb_int), ("EMSR-a", ya_int),
                ("FCFS", np.zeros(K - 1, int)),
                ("optimal", ystar)]:
    remaining = np.full(N, CAP)
    revenue = np.zeros(N)
    for k in range(K - 1, -1, -1):
        floor_y = 0 if k == 0 else int(y[k - 1])
        take = np.minimum(demand[:, k],
                          np.maximum(0, remaining - floor_y))
        revenue += F[k] * take
        remaining -= take
    load = CAP - remaining
    mc[name] = (revenue.mean(), revenue.std(ddof=1) / np.sqrt(N),
                load.mean(), load.std(ddof=1) / np.sqrt(N))
for name, exact_rev, exact_load in [
        ("EMSR-b", rev_b, load_b), ("EMSR-a", rev_a, load_a),
        ("FCFS", rev_0, load_0), ("optimal", rev_opt, load_opt)]:
    m_rev, se_rev, m_load, se_load = mc[name]
    check(abs(m_rev - exact_rev) < 4 * se_rev,
          f"MC revenue {name} outside 4 SE")
    check(abs(m_load - exact_load) < 4 * se_load,
          f"MC load {name} outside 4 SE")

# --- sensitivity recomputation ---------------------------
cap_rows = []
for cap_c in CAPS:
    y_c = integerize(yb, cap_c)
    _, rev_c, load_c = outcome(F, MU, SIGMA, cap_c, y_c)
    cap_rows.append((cap_c, cap_c - y_c[K - 2], rev_c, load_c,
                     100 * load_c / cap_c))
fare_rows = []
for f4 in F4S:
    f_s = F.copy()
    f_s[K - 1] = f4
    yb_s, _, _, _, _ = protections(f_s, MU, SIGMA)
    y_s = integerize(yb_s, CAP)
    _, rev_s, load_s = outcome(f_s, MU, SIGMA, CAP, y_s)
    _, rev_0s, _ = outcome(f_s, MU, SIGMA, CAP,
                           np.zeros(K - 1, int))
    fare_rows.append((f4, yb_s, y_s[K - 2], CAP - y_s[K - 2],
                      rev_s, load_s, rev_0s,
                      100 * (rev_s / rev_0s - 1)))
# structural sensitivity claims made in the .m header
check(all(fare_rows[i][1][0] == fare_rows[0][1][0]
          and fare_rows[i][1][1] == fare_rows[0][1][1]
          for i in range(len(F4S))),
      "y(1), y(2) moved with f(4)")
check(all(fare_rows[i][1][2] > fare_rows[i + 1][1][2]
          for i in range(len(F4S) - 1)),
      "y(3) not falling as f(4) rises")
check(all(fare_rows[i][7] > fare_rows[i + 1][7]
          for i in range(len(F4S) - 1)),
      "protection gain not shrinking as f(4) rises")
check(all(cap_rows[i][2] < cap_rows[i + 1][2]
          for i in range(len(CAPS) - 1)),
      "revenue not rising with capacity")

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (2 + 3 * K + 2 + (K - 1) * 9 + K + 2 * K + 4
                + 2 + 2 + 3 + (K - 1) + K + 1 + K + 2 + 4
                + len(CAPS) * 5 + len(F4S) * (1 + (K - 1) + 6))
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")

pos = 0


def take(label, expected, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, expected, tol),
          f"{label}: printed {got}, expected {expected}")


take("K", K)
take("cap", CAP)
for k in range(K):
    take(f"f({k + 1})", F[k])
for k in range(K):
    take(f"mu({k + 1})", MU[k])
for k in range(K):
    take(f"sigma({k + 1})", SIGMA[k])
take("total mean demand", MU.sum())
take("total demand sigma", float(np.sqrt((SIGMA ** 2).sum())))
for j in range(K - 1):
    take(f"agg_mu({j + 1})", agg_mu[j])
    take(f"agg_sigma({j + 1})", agg_sigma[j])
    take(f"f_bar({j + 1})", f_bar[j])
    take(f"fare ratio j={j + 1}", F[j + 1] / f_bar[j])
    take(f"critical prob j={j + 1}", 1 - F[j + 1] / f_bar[j])
    take(f"yb({j + 1})", yb[j])
    take(f"yb_int({j + 1})", yb_int[j])
    take(f"ya({j + 1})", ya[j])
    take(f"ya_int({j + 1})", ya_int[j])
for k in range(K):
    take(f"booking({k + 1})", booking[k])
for k in range(K):
    take(f"acc_b({k + 1})", acc_b[k])
for k in range(K):
    take(f"rev_b class {k + 1}", F[k] * acc_b[k])
take("rev_b", rev_b)
take("load_b", load_b)
take("load factor b", 100 * load_b / CAP)
take("empty b", CAP - load_b)
take("rev_a", rev_a)
take("load_a", load_a)
take("rev_0 FCFS", rev_0)
take("load_0 FCFS", load_0)
take("gain over FCFS money", rev_b - rev_0)
take("gain over FCFS percent", 100 * (rev_b / rev_0 - 1))
take("rev_b - rev_a", rev_b - rev_a)
for j in range(K - 1):
    take(f"ystar({j + 1})", ystar[j])
for k in range(K):
    take(f"booking_opt({k + 1})", booking_opt[k])
take("DP value", dp_value)
for k in range(K):
    take(f"acc_opt({k + 1})", acc_opt[k])
take("rev_opt", rev_opt)
take("load_opt", load_opt)
take("EMSR-b shortfall money", dp_value - rev_b)
take("EMSR-b shortfall percent",
     100 * (dp_value - rev_b) / dp_value)
take("EMSR-a shortfall money", dp_value - rev_a)
take("EMSR-a shortfall percent",
     100 * (dp_value - rev_a) / dp_value)
for (cap_c, limit_k, rev_c, load_c, lf_c) in cap_rows:
    take(f"capacity {cap_c}", cap_c)
    take(f"class-K limit cap {cap_c}", limit_k)
    take(f"revenue cap {cap_c}", rev_c)
    take(f"load cap {cap_c}", load_c)
    take(f"load factor cap {cap_c}", lf_c)
for (f4, yb_s, y3_int, limit_k, rev_s, load_s,
     rev_0s, gain_s) in fare_rows:
    take(f"f4 {f4:g}", f4)
    for j in range(K - 1):
        take(f"yb({j + 1}) at f4={f4:g}", yb_s[j])
    take(f"y3 whole seats f4={f4:g}", y3_int)
    take(f"class-K limit f4={f4:g}", limit_k)
    take(f"revenue f4={f4:g}", rev_s)
    take(f"load f4={f4:g}", load_s)
    take(f"FCFS revenue f4={f4:g}", rev_0s)
    take(f"gain percent f4={f4:g}", gain_s)
check(pos == len(v), f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from emsr.m; EMSR-b/a from "
      f"scipy.stats.norm with defining survival conditions; "
      f"exact revenues by explicit transition matrices; "
      f"optimum by explicit-max DP with concavity checks, "
      f"by exhaustive evaluation of all {len(triples)} "
      f"monotone protection triples, and by the printed "
      f"optimal outcome; seeded Monte Carlo {N} flights "
      f"within 4 SE for all four policies; two "
      f"mr.run_source runs identical).")
print(f"Fares {F.astype(int).tolist()}, mu {MU.astype(int).tolist()}, "
      f"sigma {SIGMA.astype(int).tolist()}, cap {CAP}. "
      f"EMSR-b protections real "
      f"[{', '.join(f'{u:.3f}' for u in yb)}] -> whole "
      f"{yb_int.tolist()}, booking limits {booking.tolist()}; "
      f"EMSR-a whole {ya_int.tolist()}; DP optimal "
      f"{ystar.tolist()}, limits {booking_opt.tolist()}.")
print(f"Expected revenue: DP optimal {dp_value:.2f}, "
      f"EMSR-b {rev_b:.2f} (shortfall "
      f"{100 * (dp_value - rev_b) / dp_value:.4f}%), "
      f"EMSR-a {rev_a:.2f} (shortfall "
      f"{100 * (dp_value - rev_a) / dp_value:.4f}%), "
      f"FCFS {rev_0:.2f} (EMSR-b gain "
      f"{100 * (rev_b / rev_0 - 1):.2f}%). Loads: optimal "
      f"{load_opt:.3f}, EMSR-b {load_b:.3f}, EMSR-a "
      f"{load_a:.3f}, FCFS {load_0:.3f}.")
for name in ["EMSR-b", "EMSR-a", "FCFS", "optimal"]:
    m_rev, se_rev, m_load, se_load = mc[name]
    print(f"MC {name}: revenue {m_rev:.2f} (SE {se_rev:.2f}), "
          f"load {m_load:.3f} (SE {se_load:.3f}).")
print("Capacity sweep (cap: class-4 limit, revenue, load): "
      + "; ".join(f"{c}: {lim}, {rev:.2f}, {load:.3f}"
                  for (c, lim, rev, load, _lf) in cap_rows)
      + ".")
print("Cheapest-fare sweep (f4: y3 whole, class-4 limit, "
      "EMSR-b revenue, FCFS revenue, gain %): "
      + "; ".join(f"{f4:g}: {y3}, {lim}, {rev:.2f}, "
                  f"{rev0:.2f}, {gain:.2f}%"
                  for (f4, _y, y3, lim, rev, _l, rev0, gain)
                  in fare_rows)
      + ".")
