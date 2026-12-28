#!/usr/bin/env python3
"""Independent witness for econchart.m (economic
design of an X-bar chart after Duncan, JASA 51,
228-242, 1956: n, h and k chosen together to
minimise expected cost per hour of sampling,
false alarms, search/repair and running out of
control; conventional 3-sigma and one-choice-fixed
designs as benchmarks).

Different route from the .m throughout.  The .m
evaluates alpha and beta from normcdf, tau and
the expected false-alarm count from closed forms,
and searches a grid vectorised over k.  Here:
alpha and power at the optimum and the
conventional design are Gauss-Legendre quadratures
of the normal density over the signal region; tau
is a quadrature of the conditional density of the
shift position inside its sampling interval; the
expected false-alarm count is the truncated series
sum_j exp(-lambda j h) of in-control sample
probabilities.  Those three checks validate the
closed forms, which are then used (with Phi from
scipy.special.ndtr, not the interpreter's normcdf)
for an independent enumeration of the same design
grid, reproducing every printed design.  Two
further independent checks: bounded continuous
optimisation over (h, k) for every n (multi-start
L-BFGS-B), whose optimum must sit beside the grid
design with a negligible cost gap, for the base
case, the constrained benchmarks and every
sensitivity row; and a seeded renewal-cycle
simulation (200,000 cycles: exponential shift
time, binomial false alarms over the in-control
samples, geometric detection delay, repair time)
for the optimum and the conventional design,
whose cost rate must match the analytic L within
five standard errors (batch-means).

Structural claims checked, not just numbers:
k* well below 3 with alpha* more than ten times
the conventional alpha and ARL0 in the tens, not
370, while power* exceeds conventional power;
benchmark ordering optimum < n = 5 fixed <
k = 3 fixed < h = 1 fixed < conventional, all far
below the no-chart limit M; the k, h and n tables
each minimise L at the optimum coordinate;
sensitivity: L rises with lambda, M and a4 and
falls with delta, h* shrinks as lambda or M
rises, n* shrinks and k* grows as delta rises,
k* grows as false alarms get dearer.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import os
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.special import ndtr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "econchart.m"),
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
    return abs(a - b) <= tol + 1e-8 * abs(b)


BASE = dict(lam=0.02, delta=1.5, M=200.0, a1=5.0,
            a2=1.0, a3=100.0, a4=50.0, D=1.0)


def variant(**kw):
    g = dict(BASE)
    g.update(kw)
    return g


# --- independent primitives ------------------------
GL_X, GL_W = np.polynomial.legendre.leggauss(200)


def phi_quad(lo, hi):
    """Integral of the standard normal density over
    [lo, hi] by Gauss-Legendre quadrature."""
    x = 0.5 * (hi - lo) * GL_X + 0.5 * (hi + lo)
    dens = np.exp(-0.5 * x * x) / np.sqrt(2 * np.pi)
    return 0.5 * (hi - lo) * float(GL_W @ dens)


def alpha_power_quad(n, k, g):
    """alpha and power as density integrals over the
    signal region |Z| > k, Z ~ N(0,1) in control and
    Z ~ N(delta sqrt(n), 1) after the shift."""
    alpha = phi_quad(k, k + 12) + phi_quad(-k - 12, -k)
    mu = g["delta"] * np.sqrt(n)
    power = phi_quad(k - mu, k - mu + 12) \
        + phi_quad(-k - mu - 12, -k - mu)
    return alpha, power


def tau_quad(h, g):
    """E[position of the shift in its interval |
    shift in interval] by quadrature of the
    truncated exponential density."""
    lam = g["lam"]
    u = 0.5 * h * GL_X + 0.5 * h
    dens = lam * np.exp(-lam * u) \
        / (1 - np.exp(-lam * h))
    return 0.5 * h * float(GL_W @ (u * dens))


def fa_series(alpha, h, g):
    """Expected false alarms per cycle: alpha times
    sum_{j>=1} P(shift after sample j)."""
    j = np.arange(1, 200000)
    terms = np.exp(-g["lam"] * j * h)
    return alpha * float(terms[terms > 1e-16].sum())


def metrics(n, h, k, g):
    alpha = 2 * ndtr(-k)
    beta = ndtr(k - g["delta"] * np.sqrt(n)) \
        - ndtr(-k - g["delta"] * np.sqrt(n))
    power = 1 - beta
    lh = g["lam"] * h
    tau = (1 - (1 + lh) * np.exp(-lh)) \
        / (g["lam"] * (1 - np.exp(-lh)))
    s = h / power - tau + g["D"]
    et = 1 / g["lam"] + s
    fa = alpha * np.exp(-lh) / (1 - np.exp(-lh))
    samp = (g["a1"] + g["a2"] * n) / h
    pen = g["M"] * s / et
    fix = (g["a3"] + g["a4"] * fa) / et
    return dict(alpha=alpha, beta=beta, power=power,
                tau=tau, s=s, et=et, fa=fa, samp=samp,
                pen=pen, fix=fix, L=samp + pen + fix)


def loss(n, h, k, g):
    return metrics(n, h, k, g)["L"]


# Quadrature / series validation of closed forms.
for (n, h, k) in [(6, 2.4, 2.2), (5, 1.0, 3.0),
                  (9, 2.6, 3.0), (3, 2.1, 2.55)]:
    m = metrics(n, h, k, BASE)
    aq, pq = alpha_power_quad(n, k, BASE)
    check(abs(aq - m["alpha"]) < 1e-10,
          f"alpha quadrature at {(n, h, k)}")
    check(abs(pq - m["power"]) < 1e-10,
          f"power quadrature at {(n, h, k)}")
    check(abs(tau_quad(h, BASE) - m["tau"]) < 1e-10,
          f"tau quadrature at h={h}")
    check(abs(fa_series(m["alpha"], h, BASE)
              - m["fa"]) < 1e-10,
          f"false-alarm series at h={h}")


# --- independent grid enumeration ------------------
def opt_grid(g, n_fix=None, h_fix=None, k_fix=None):
    ks = np.array([k_fix]) if k_fix else \
        np.arange(1.0, 3.501, 0.05)
    alpha = 2 * ndtr(-ks)
    best = (np.inf, None, None, None)
    for n in ([n_fix] if n_fix else range(1, 21)):
        beta = ndtr(ks - g["delta"] * np.sqrt(n)) \
            - ndtr(-ks - g["delta"] * np.sqrt(n))
        for h in ([h_fix] if h_fix else
                  np.arange(0.2, 6.01, 0.1)):
            lh = g["lam"] * h
            tau = (1 - (1 + lh) * np.exp(-lh)) \
                / (g["lam"] * (1 - np.exp(-lh)))
            s = h / (1 - beta) - tau + g["D"]
            fa = alpha * np.exp(-lh) \
                / (1 - np.exp(-lh))
            lv = (g["a1"] + g["a2"] * n) / h \
                + (g["M"] * s + g["a3"]
                   + g["a4"] * fa) / (1 / g["lam"] + s)
            i = int(np.argmin(lv))
            if lv[i] < best[0]:
                best = (float(lv[i]), n, round(float(h), 10),
                        round(float(ks[i]), 10))
    return best  # L, n, h, k


def opt_cont(g, n_fix=None, h_fix=None, k_fix=None):
    """Bounded continuous optimum over the free
    coordinates, multi-start, every n if free."""
    best = (np.inf, None, None, None)
    for n in ([n_fix] if n_fix else range(1, 21)):
        if h_fix and k_fix:
            cand = [(loss(n, h_fix, k_fix, g), n,
                     h_fix, k_fix)]
        elif k_fix:
            cand = []
            for h0 in (0.5, 1.5, 3.0):
                r = minimize(
                    lambda x: loss(n, x[0], k_fix, g),
                    [h0], method="L-BFGS-B",
                    bounds=[(0.05, 10.0)])
                cand.append((float(r.fun), n,
                             float(r.x[0]), k_fix))
        elif h_fix:
            cand = []
            for k0 in (1.5, 2.2, 3.0):
                r = minimize(
                    lambda x: loss(n, h_fix, x[0], g),
                    [k0], method="L-BFGS-B",
                    bounds=[(0.5, 4.5)])
                cand.append((float(r.fun), n, h_fix,
                             float(r.x[0])))
        else:
            cand = []
            for h0, k0 in [(1.0, 3.0), (2.4, 2.2),
                           (4.0, 1.8)]:
                r = minimize(
                    lambda x: loss(n, x[0], x[1], g),
                    [h0, k0], method="L-BFGS-B",
                    bounds=[(0.05, 10.0), (0.5, 4.5)])
                cand.append((float(r.fun), n,
                             float(r.x[0]),
                             float(r.x[1])))
        for c in cand:
            if c[0] < best[0]:
                best = c
    return best  # L, n, h, k


def check_design(grid, cont, label):
    check(grid[1] == cont[1],
          f"{label}: grid n {grid[1]} vs cont {cont[1]}")
    check(abs(grid[2] - cont[2]) <= 0.06,
          f"{label}: grid h {grid[2]} vs cont {cont[2]}")
    check(abs(grid[3] - cont[3]) <= 0.06,
          f"{label}: grid k {grid[3]} vs cont {cont[3]}")
    check(0 <= grid[0] - cont[0] < 0.01,
          f"{label}: grid-cont cost gap "
          f"{grid[0] - cont[0]}")


g = BASE
opt = opt_grid(g)
check_design(opt, opt_cont(g), "base optimum")
l_star, n_star, h_star, k_star = opt
met = metrics(n_star, h_star, k_star, g)

bench_grid = [(loss(5, 1, 3, g), 5, 1.0, 3.0),
              opt_grid(g, k_fix=3.0),
              opt_grid(g, n_fix=5),
              opt_grid(g, h_fix=1.0)]
check_design(bench_grid[1], opt_cont(g, k_fix=3.0),
             "k=3 benchmark")
check_design(bench_grid[2], opt_cont(g, n_fix=5),
             "n=5 benchmark")
check_design(bench_grid[3], opt_cont(g, h_fix=1.0),
             "h=1 benchmark")

sens_blocks = [("lam", [0.005, 0.01, 0.02, 0.04]),
               ("delta", [0.75, 1.0, 1.5, 2.5]),
               ("M", [50.0, 100.0, 200.0, 400.0]),
               ("a4", [10.0, 50.0, 200.0, 500.0])]
sens_rows = {}
for key, vals in sens_blocks:
    rows = []
    for val in vals:
        g2 = variant(**{key: val})
        gd = opt_grid(g2)
        check_design(gd, opt_cont(g2),
                     f"sensitivity {key}={val}")
        rows.append((val, gd))
    sens_rows[key] = rows

# --- expected printed stream -----------------------
exp = []


def add(v, tol=1e-6):
    exp.append((float(v), tol))


for v in (g["lam"], g["delta"], g["M"], g["a1"],
          g["a2"], g["a3"], g["a4"], g["D"],
          1 / g["lam"]):
    add(v)

add(n_star)
add(h_star)
add(k_star)
add(l_star)
add(met["alpha"])
add(met["beta"])
add(met["power"])
add(1 / met["alpha"])
add(1 / met["power"])
add(met["tau"])
add(met["s"])
add(met["et"])
add(met["fa"])
add(met["samp"])
add(met["pen"])
add(met["fix"])
add(g["M"] * met["s"] + g["a3"] + g["a4"] * met["fa"])
add(met["et"] / h_star)
add(k_star / np.sqrt(n_star))
add(met["s"] - g["D"])

for bl, bn, bh, bk in bench_grid:
    add(bn)
    add(bh)
    add(bk)
    add(bl)
    add(bl - l_star)
    add(100 * (bl / l_star - 1))
    add(metrics(bn, bh, bk, g)["power"])
add(g["M"])
add(g["M"] - l_star)
add(100 * (g["M"] / l_star - 1))

k_table = []
for k in np.arange(1.5, 3.501, 0.25):
    km = metrics(n_star, h_star, float(k), g)
    k_table.append((float(k), km))
    add(k)
    add(km["alpha"])
    add(1 / km["alpha"])
    add(km["power"])
    add(km["L"])

h_table = []
for h in (0.5, 1.0, 1.5, 2.0, 2.4, 3.0, 4.0, 6.0):
    hm = metrics(n_star, h, k_star, g)
    h_table.append((h, hm))
    add(h)
    add(hm["tau"])
    add(hm["s"])
    add(hm["L"])

n_table = []
for n in range(1, 13):
    nm = metrics(n, h_star, k_star, g)
    n_table.append((n, nm))
    add(n)
    add(nm["beta"])
    add(nm["power"])
    add(nm["L"])
    add(nm["samp"])

for key, vals in sens_blocks:
    for val, (sl, sn, sh, sk) in sens_rows[key]:
        add(val)
        add(sn)
        add(sh)
        add(sk)
        add(sl)
        add(2 * ndtr(-sk))

for v in (loss(n_star - 1, h_star, k_star, g) - l_star,
          loss(n_star + 1, h_star, k_star, g) - l_star,
          loss(n_star, h_star - 0.1, k_star, g) - l_star,
          loss(n_star, h_star + 0.1, k_star, g) - l_star,
          loss(n_star, h_star, k_star - 0.05, g)
          - l_star,
          loss(n_star, h_star, k_star + 0.05, g)
          - l_star):
    add(v)
    check(v > 0, "neighbour not worse than optimum")

conv = metrics(5, 1, 3, g)


def monotone(vals, rising):
    return all(x < y for x, y in zip(vals, vals[1:])) \
        if rising else \
        all(x > y for x, y in zip(vals, vals[1:]))


sens_l = {key: [gd[0] for _, gd in rows]
          for key, rows in sens_rows.items()}
flags = (k_star < 3, l_star < bench_grid[0][0],
         l_star < bench_grid[1][0],
         met["alpha"] > conv["alpha"],
         met["power"] > conv["power"],
         monotone(sens_l["lam"], True),
         monotone(sens_l["delta"], False),
         monotone(sens_l["M"], True),
         monotone(sens_l["a4"], True))
for v in flags:
    add(1.0 if v else 0.0)
    check(v, "structural flag false")

check(len(exp) == 308, f"expected stream {len(exp)}")

# --- structural claims -----------------------------
check(k_star < 2.5, "k* not well below 3")
check(met["alpha"] > 10 * conv["alpha"],
      "alpha* not >10x conventional")
check(20 < 1 / met["alpha"] < 60,
      "ARL0* not in the tens")
check(met["power"] > conv["power"],
      "power* not above conventional")
check(l_star < bench_grid[2][0] < bench_grid[1][0]
      < bench_grid[3][0] < bench_grid[0][0]
      < g["M"] / 5,
      "benchmark ordering broken")
check(abs(k_table[int(np.argmin([m["L"] for _, m
                                 in k_table]))][0]
          - k_star) <= 0.25,
      "k table minimum not beside k*")
check(h_table[int(np.argmin([m["L"] for _, m
                             in h_table]))][0]
      == h_star, "h table minimum not at h*")
check(n_table[int(np.argmin([m["L"] for _, m
                             in n_table]))][0]
      == n_star, "n table minimum not at n*")
check(monotone([m["alpha"] for _, m in k_table],
               False), "k table alpha not falling")
check(monotone([m["power"] for _, m in k_table],
               False), "k table power not falling")
check(monotone([m["power"] for _, m in n_table],
               True), "n table power not rising")
sens_h = {key: [gd[2] for _, gd in rows]
          for key, rows in sens_rows.items()}
sens_n = {key: [gd[1] for _, gd in rows]
          for key, rows in sens_rows.items()}
sens_k = {key: [gd[3] for _, gd in rows]
          for key, rows in sens_rows.items()}
check(monotone(sens_h["lam"], False),
      "h* not shrinking in lambda")
check(monotone(sens_h["M"], False),
      "h* not shrinking in M")
check(monotone(sens_n["delta"], False),
      "n* not shrinking in delta")
check(monotone(sens_k["delta"], True),
      "k* not growing in delta")
check(monotone(sens_k["a4"], True),
      "k* not growing in a4")

# --- seeded renewal-cycle simulation ---------------
rng = np.random.default_rng(20261227)
n_sim = 200_000


def sim_cost_rate(n, h, k, label):
    m = metrics(n, h, k, g)
    shift = rng.exponential(1 / g["lam"], n_sim)
    in_ctrl_samples = np.floor(shift / h).astype(int)
    false_alarms = rng.binomial(in_ctrl_samples,
                                m["alpha"])
    detect_samples = rng.geometric(m["power"], n_sim)
    first_after = np.ceil(shift / h) * h
    signal = first_after + (detect_samples - 1) * h
    restore = signal + g["D"]
    cycle_len = restore
    cycle_cost = (g["a1"] + g["a2"] * n) / h \
        * cycle_len + g["a4"] * false_alarms \
        + g["a3"] + g["M"] * (restore - shift)
    # Batch-means SE for the ratio estimator.
    nb = 50
    per = n_sim // nb
    rates = np.array([
        cycle_cost[i * per:(i + 1) * per].sum()
        / cycle_len[i * per:(i + 1) * per].sum()
        for i in range(nb)])
    rate = float(cycle_cost.sum() / cycle_len.sum())
    se = float(rates.std(ddof=1) / np.sqrt(nb))
    check(abs(rate - m["L"]) <= 5 * se,
          f"sim {label} rate {rate} vs {m['L']} "
          f"(5se {5 * se})")
    # Cycle-length and false-alarm means too.
    for vals, want, lab in (
            (cycle_len, m["et"], "cycle length"),
            (false_alarms, m["fa"], "false alarms"),
            (restore - shift, m["s"], "out-of-control")):
        mean = float(vals.mean())
        vse = float(vals.std(ddof=1) / np.sqrt(n_sim))
        check(abs(mean - want) <= 5 * vse,
              f"sim {label} {lab} {mean} vs {want}")
    return rate


sim_opt = sim_cost_rate(n_star, h_star, k_star,
                        "optimum")
sim_conv = sim_cost_rate(5, 1.0, 3.0, "conventional")

# --- run the .m twice through mr.run_source --------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 308, f"printed {len(v)}, expected 308")
for i, (want, tol) in enumerate(exp):
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (econchart: lambda "
      f"{g['lam']:g}, delta {g['delta']:g}, M "
      f"{g['M']:g}, a1 {g['a1']:g}, a2 {g['a2']:g}, "
      f"a3 {g['a3']:g}, a4 {g['a4']:g}, D {g['D']:g}; "
      f"optimum n* {n_star}, h* {h_star:g}, k* "
      f"{k_star:g}, L* {l_star:.4f}/hr, alpha "
      f"{met['alpha']:.4f} (ARL0 "
      f"{1 / met['alpha']:.2f}), power "
      f"{met['power']:.4f}, E[T] {met['et']:.4f} hr; "
      f"conventional (5,1,3) L {bench_grid[0][0]:.4f}, "
      f"k=3 design {bench_grid[1][1:]} L "
      f"{bench_grid[1][0]:.4f}, n=5 design L "
      f"{bench_grid[2][0]:.4f}, h=1 design L "
      f"{bench_grid[3][0]:.4f}, no chart {g['M']:g}; "
      f"quadrature alpha/power/tau + false-alarm "
      f"series + independent grid enumeration + "
      f"bounded continuous optimisation (base, "
      f"benchmarks, 16 sensitivity rows) + seeded "
      f"renewal simulation (200k cycles, optimum "
      f"{sim_opt:.4f} and conventional {sim_conv:.4f} "
      f"vs analytic), two mr.run_source runs "
      f"identical, 308 printed numbers).")
