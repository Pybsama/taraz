#!/usr/bin/env python3
"""Independent witness for apptsched.m (outpatient
appointment scheduling: Bailey-Welch against
individual-block fixed interval, first-slot
overbooking k = 1, 2, 3, and a variable-interval
dome family; exact expected waiting, doctor idle
time and overtime from the Lindley recursion;
interval and overbooking optimised on
cw*sum E[W] + ci*E[idle] + co*E[overtime].
After Bailey 1952 and Welch and Bailey 1952).

Three routes.  (1) The printed stream is rebuilt
from an independent NumPy implementation of the
same discretised Lindley recursion (h = 0.5 grid,
centred gamma bins from scipy.stats), including
the grid searches, the ratio and CV sweeps and
the bisection breakevens.  (2) The five headline
schedules are recomputed on a fine grid
(h = 0.05) with FFT convolution
(scipy.signal.fftconvolve), a different
convolution and a tenfold finer grid: components
must agree with the .m within 0.6 minutes and
cost within 1.0.  (3) A seeded Monte Carlo of
200000 sessions (gamma service times, exact
Lindley recursion per session, no discretisation)
checks total waiting, idle and overtime for the
individual-block, Bailey-Welch, optimal-fixed and
optimal-dome schedules within 4 standard errors.
Analytic anchors: Bailey-Welch E[W(2)] = mu;
individual-block E[W(2)] = E[max(0, S - 15)]
= mu exp(-1) for exponential service; the idle
identity E[idle] = E[completion] - N mu.

Structural claims checked, not just numbers:
at base weights (1, 8, 12) and CV = 1 the
optimal fixed schedule is k = 2, d = 14.25
(cost about 1254.5), Bailey-Welch at d = 15
costs about 1265.3 (under 1% above optimal),
individual-block about 1400.5 (about 11% above
optimal) and k = 3 at d = 15 (about 1258.6)
already beats Bailey-Welch; the best interval
lengthens with k (13.25, 14.25, 15.5 for
k = 1, 2, 3) and best k = 3 nearly ties best
k = 2.  The
dome family (delta = 0.45, mean interval 14)
beats the fixed optimum by about 0.9%, and
negative delta (shorter middle intervals) is
worse than delta = 0, so longer middle
intervals are what helps.  Bailey-Welch trades
about 74 extra patient-minutes of waiting for
about 12.7 fewer idle and 9.0 fewer overtime
minutes against individual-block; it wins once
ci/cw passes about 2.83 (co = 1.5 ci).  The
optimal first-slot count switches 1 -> 2 at
ci/cw about 0.82 and 2 -> 3 at about 8.32, so
at the base ratio 8 the clinic is just short
of triple-booking the first slot.  As CV rises
0.25 -> 1.5 the optimal k rises 1 -> 3; at
CV = 0.75 Bailey-Welch itself is the grid
optimum, while at CV = 0.25 it loses even to
individual-block (402.7 against 359.1): with
little service variability the second patient
booked at time 0 is insurance against a risk
that is not there.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import math
import os
import re
import sys

import numpy as np
from scipy import stats
from scipy.signal import fftconvolve

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "apptsched.m"),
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
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -------------------
check("Bailey" in SRC and "Welch" in SRC,
      "citation missing")


def parse_scalar(name):
    return float(re.search(rf"^{name} = ([0-9.]+);",
                           SRC, re.M).group(1))


N = int(parse_scalar("N"))
MU = parse_scalar("mu")
T = parse_scalar("T")
CW = parse_scalar("cw")
CI = parse_scalar("ci")
CO = parse_scalar("co")
H = parse_scalar("h")
WMAX = parse_scalar("WMAX")
SMAX = parse_scalar("SMAX")
check((N, MU, T) == (20, 15.0, 300.0), "N/mu/T")
check((CW, CI, CO) == (1.0, 8.0, 12.0), "weights")
check((H, WMAX, SMAX) == (0.5, 360.0, 300.0), "grid")


# --- independent discretised Lindley recursion --------
def grids(h):
    wg = np.arange(0, WMAX + h / 2, h)
    sg = np.arange(0, SMAX + h / 2, h)
    xg = np.arange(len(wg) + len(sg) - 1) * h
    return wg, sg, xg


def service_pmf(cv, h, sg):
    alpha = 1.0 / cv ** 2
    scale = MU / alpha
    lo = np.maximum(sg - h / 2, 0.0)
    hi = sg + h / 2
    p = (stats.gamma.cdf(hi, alpha, scale=scale)
         - stats.gamma.cdf(lo, alpha, scale=scale))
    p[-1] += 1.0 - stats.gamma.cdf(hi[-1], alpha,
                                   scale=scale)
    return p / p.sum()


def evaluate(appts, p, h, wg, xg, use_fft=False):
    """Returns dict with total waiting, idle,
    overtime, expected completion, largest folded
    tail mass, final mass, waiting profile and
    P(W > 30) profile."""
    w = np.zeros_like(wg)
    w[0] = 1.0
    waits = np.zeros(N)
    p30 = np.zeros(N)
    idle = 0.0
    tail = 0.0
    over = comp = 0.0
    for i in range(N):
        waits[i] = w @ wg
        p30[i] = w[wg > 30].sum()
        if use_fft:
            x = fftconvolve(w, p)[:len(xg)]
        else:
            x = np.convolve(w, p)
        if i < N - 1:
            gap = appts[i + 1] - appts[i]
            idle += x @ np.maximum(0.0, gap - xg)
            s = int(math.floor(gap / h))
            frac = gap / h - s
            w2 = np.zeros_like(wg)
            w2[0] = x[:s + 1].sum()
            src = x[s + 1:s + len(wg)]
            w2[:len(src)] += frac * src
            w2[1:len(src) + 1] += (1 - frac) * src
            folded = x[s + len(wg):].sum()
            tail = max(tail, folded)
            w2[-1] += folded
            w = w2
        else:
            over = x @ np.maximum(0.0, appts[-1] + xg - T)
            comp = appts[-1] + x @ xg
    return {"wait": float(waits.sum()), "idle": float(idle),
            "over": float(over), "comp": float(comp),
            "tail": float(tail), "mass": float(w.sum()),
            "waits": waits, "p30": p30}


def sched_k(k, d):
    return np.concatenate([np.zeros(k),
                           np.arange(1, N - k + 1) * d])


def sched_dome(k, d, delta):
    m = N - k
    f = 1 + delta * np.sin(np.pi * np.arange(m) / (m - 1))
    f = f / f.mean()
    return np.concatenate([np.zeros(k), np.cumsum(d * f)])


def cost_of(r, cw=CW, ci=CI, co=CO):
    return cw * r["wait"] + ci * r["idle"] + co * r["over"]


wg, sg, xg = grids(H)
p_base = service_pmf(1.0, H, sg)
disc_mean = float(p_base @ sg)
disc_sd = float(np.sqrt(p_base @ (sg - disc_mean) ** 2))
check(abs(disc_mean - MU) < 0.001,
      f"discretised mean {disc_mean}")
check(abs(disc_sd - MU) < 0.01,
      f"discretised sd {disc_sd} (exponential: = mu)")

# Fixed-interval grid, reused below.
DS = [10 + 0.25 * j for j in range(57)]
grid = {}
for k in (1, 2, 3):
    for d in DS:
        grid[(k, d)] = evaluate(sched_k(k, d), p_base,
                                H, wg, xg)
best_k = {}
for k in (1, 2, 3):
    d_star = min(DS, key=lambda d: cost_of(grid[(k, d)]))
    best_k[k] = (d_star, grid[(k, d_star)])
opt_k = min((1, 2, 3), key=lambda k: cost_of(best_k[k][1]))
opt_d = best_k[opt_k][0]
check(opt_k == 2 and opt_d == 14.25,
      f"optimal fixed k={opt_k} d={opt_d}")
check(best_k[1][0] < best_k[2][0] < best_k[3][0],
      "more first-slot overbooking should lengthen "
      "the optimal interval (13.25, 14.25, 15.5): "
      "the early backlog is paid back with wider "
      "spacing later")
check(cost_of(best_k[3][1]) - cost_of(best_k[2][1]) < 2,
      "best k = 3 should nearly tie best k = 2 at "
      "the base ratio")

# Dome search at k = 2.
DELTAS = [-0.3, -0.15, 0.0, 0.15, 0.3, 0.45, 0.6]
dome_table = []
for delta in DELTAS:
    cand = [(cost_of(evaluate(sched_dome(2, d, delta),
                              p_base, H, wg, xg)), d)
            for d in [12 + 0.5 * j for j in range(11)]]
    bc, bd = min(cand)
    dome_table.append((delta, bd, bc))
dome_delta, dome_d, dome_cost = min(dome_table,
                                    key=lambda t: t[2])
check(dome_delta == 0.45 and dome_d == 14.0,
      f"dome optimum delta={dome_delta} d={dome_d}")
check(dome_table[0][2] > dome_table[2][2]
      > dome_table[5][2],
      "negative delta should lose to delta = 0, "
      "which loses to the dome optimum")
check(all(dome_table[j][2] > dome_table[j + 1][2]
          for j in range(5)),
      "dome cost should fall as delta rises to 0.45")
check(dome_table[6][2] > dome_table[5][2],
      "delta = 0.6 should overshoot")

# Five headline rows.
rows_spec = [(1, 15.0, 0.0), (2, 15.0, 0.0),
             (3, 15.0, 0.0), (opt_k, opt_d, 0.0),
             (2, dome_d, dome_delta)]
rows = []
for k, d, delta in rows_spec:
    appts = (sched_dome(k, d, delta) if delta != 0.0
             else sched_k(k, d))
    rows.append(evaluate(appts, p_base, H, wg, xg))
ib, bw, k3, opt, dome = rows
costs = [cost_of(r) for r in rows]
check(costs[4] < costs[3] < costs[2] < costs[1]
      < costs[0],
      f"cost ordering dome<opt<k3d15<BW<IB {costs}")
check(costs[1] / costs[3] - 1 < 0.01,
      f"Bailey-Welch within 1% of optimal: "
      f"{costs[1] / costs[3] - 1:.4f}")
check(0.10 < costs[0] / costs[3] - 1 < 0.13,
      f"individual-block premium {costs[0]/costs[3]-1:.4f}")
check(0.005 < 1 - costs[4] / costs[3] < 0.015,
      f"dome gain {1 - costs[4]/costs[3]:.4f}")
# The Bailey-Welch trade against individual-block.
check(70 < bw["wait"] - ib["wait"] < 78,
      f"extra waiting {bw['wait'] - ib['wait']}")
check(11 < ib["idle"] - bw["idle"] < 14,
      f"idle saved {ib['idle'] - bw['idle']}")
check(8 < ib["over"] - bw["over"] < 10,
      f"overtime saved {ib['over'] - bw['over']}")
# Analytic anchors.
check(abs(bw["waits"][1] - disc_mean) < 1e-9,
      "Bailey-Welch second patient waits one service")
check(abs(ib["waits"][1] - MU * math.exp(-1)) < 0.01,
      f"IB E[W(2)] {ib['waits'][1]} vs mu/e "
      f"{MU * math.exp(-1)}")
check(all(np.diff(ib["waits"]) > 0),
      "IB waiting profile not increasing")
check(all(np.diff(bw["waits"]) > 0),
      "BW waiting profile not increasing")
check(bw["waits"][0] == 0 and ib["waits"][0] == 0,
      "first patient waits")
check(0.50 < bw["p30"][-1] < 0.55,
      f"BW last patient P(W>30) {bw['p30'][-1]}")
check(abs(bw["idle"] - (bw["comp"] - N * disc_mean))
      < 0.01, "idle identity")
check(bw["tail"] < 1e-4, f"folded tail {bw['tail']}")
check(abs(bw["mass"] - 1) < 1e-9, "mass conservation")

# --- fine grid (h = 0.05, FFT convolution) -----------
wg_f, sg_f, xg_f = grids(0.05)
p_fine = service_pmf(1.0, 0.05, sg_f)
fine_rows = []
for (k, d, delta), r in zip(rows_spec, rows):
    appts = (sched_dome(k, d, delta) if delta != 0.0
             else sched_k(k, d))
    rf = evaluate(appts, p_fine, 0.05, wg_f, xg_f,
                  use_fft=True)
    fine_rows.append(rf)
    for key in ("wait", "idle", "over"):
        check(abs(rf[key] - r[key]) < 0.6,
              f"fine grid {key} k={k} d={d}: "
              f"{rf[key]} vs .m grid {r[key]}")
    check(abs(cost_of(rf) - cost_of(r)) < 1.0,
          f"fine grid cost k={k} d={d}")
fine_costs = [cost_of(r) for r in fine_rows]
check(fine_costs[4] < fine_costs[3] < fine_costs[1]
      < fine_costs[0],
      f"fine-grid ordering {fine_costs}")

# --- seeded Monte Carlo, no discretisation -----------
rng = np.random.default_rng(20261227)
NSIM = 200000
services = rng.gamma(shape=1.0, scale=MU,
                     size=(NSIM, N))
mc = {}
for name, (k, d, delta) in zip(
        ("ib", "bw", "opt", "dome"),
        (rows_spec[0], rows_spec[1], rows_spec[3],
         rows_spec[4])):
    appts = (sched_dome(k, d, delta) if delta != 0.0
             else sched_k(k, d))
    w = np.zeros(NSIM)
    tot_wait = np.zeros(NSIM)
    idle = np.zeros(NSIM)
    for i in range(N):
        tot_wait += w
        x = w + services[:, i]
        if i < N - 1:
            gap = appts[i + 1] - appts[i]
            idle += np.maximum(0.0, gap - x)
            w = np.maximum(0.0, x - gap)
        else:
            over = np.maximum(0.0, appts[-1] + x - T)
    mc[name] = (tot_wait, idle, over)
for name, r in zip(("ib", "bw", "opt", "dome"),
                   (ib, bw, opt, dome)):
    for arr, key in zip(mc[name], ("wait", "idle", "over")):
        mean = float(arr.mean())
        se = float(arr.std(ddof=1) / math.sqrt(NSIM))
        check(abs(mean - r[key]) <= 4 * se + 0.05,
              f"MC {name} {key}: {mean:.3f} vs grid "
              f"{r[key]:.3f} (se {se:.3f})")
mc_costs = {name: float((a + 8 * b + 12 * c).mean())
            for name, (a, b, c) in mc.items()}
check(mc_costs["dome"] < mc_costs["opt"]
      < mc_costs["bw"] < mc_costs["ib"],
      f"MC cost ordering {mc_costs}")

# --- ratio sensitivity and breakevens ----------------
def best_at_ratio(rr, k=None):
    cand = [(grid[(kk, d)]["wait"]
             + rr * grid[(kk, d)]["idle"]
             + 1.5 * rr * grid[(kk, d)]["over"], kk, d)
            for kk in ((k,) if k else (1, 2, 3))
            for d in DS]
    return min(cand)


ratio_rows = []
for rr in (0.5, 1, 2, 4, 8, 16, 32):
    bc, bk, bd = best_at_ratio(rr)
    ratio_rows.append((rr, bk, bd, grid[(bk, bd)], bc))
check([r[1] for r in ratio_rows] == [1, 2, 2, 2, 2, 3, 3],
      f"optimal k by ratio {[r[1] for r in ratio_rows]}")
check(all(ratio_rows[j][2] > ratio_rows[j + 1][2]
          for j in range(6)),
      "optimal interval should fall as doctor time "
      "gets dearer")
check(ratio_rows[4][1] == opt_k
      and ratio_rows[4][2] == opt_d,
      "ratio 8 row should reproduce the base optimum")

d_w = bw["wait"] - ib["wait"]
d_i = bw["idle"] - ib["idle"]
d_o = bw["over"] - ib["over"]
r_bw_ib = -d_w / (d_i + 1.5 * d_o)
check(2.7 < r_bw_ib < 2.95, f"BW/IB breakeven {r_bw_ib}")


def k_switch(k):
    lo, hi = 0.05, 40.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if (best_at_ratio(mid, k)[0]
                < best_at_ratio(mid, k + 1)[0]):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


r12 = k_switch(1)
r23 = k_switch(2)
check(0.75 < r12 < 0.9, f"k 1->2 switch {r12}")
check(8.0 < r23 < 8.7, f"k 2->3 switch {r23}")
check(best_at_ratio(r12 - 0.05, 1)[0]
      < best_at_ratio(r12 - 0.05, 2)[0]
      and best_at_ratio(r12 + 0.05, 1)[0]
      > best_at_ratio(r12 + 0.05, 2)[0],
      "k 1->2 switch sign check")
check(best_at_ratio(r23 - 0.1, 2)[0]
      < best_at_ratio(r23 - 0.1, 3)[0]
      and best_at_ratio(r23 + 0.1, 2)[0]
      > best_at_ratio(r23 + 0.1, 3)[0],
      "k 2->3 switch sign check")
# Base ratio 8 sits just below the 2 -> 3 switch.
check(8 < r23 < 8.5, "base ratio near triple-book switch")

# --- CV sensitivity ----------------------------------
cv_rows = []
for cv in (0.25, 0.5, 0.75, 1.0, 1.5):
    p = service_pmf(cv, H, sg)
    dm = float(p @ sg)
    cand = []
    for k in (1, 2, 3):
        for d in [12.5 + 0.5 * j for j in range(11)]:
            r = evaluate(sched_k(k, d), p, H, wg, xg)
            cand.append((cost_of(r), k, d))
    bc, bk, bd = min(cand)
    bw_c = cost_of(evaluate(sched_k(2, 15), p, H, wg, xg))
    ib_c = cost_of(evaluate(sched_k(1, 15), p, H, wg, xg))
    cv_rows.append((cv, bk, bd, bc, bw_c, ib_c, dm))
check([r[1] for r in cv_rows] == [1, 2, 2, 2, 3],
      f"optimal k by CV {[r[1] for r in cv_rows]}")
check(all(cv_rows[j][3] < cv_rows[j + 1][3]
          for j in range(4)),
      "optimal cost should rise with CV")
check(cv_rows[0][4] > cv_rows[0][5]
      and all(r[4] < r[5] for r in cv_rows[1:]),
      "Bailey-Welch loses to individual-block at "
      "CV = 0.25 (little variability to insure "
      "against) and wins from CV = 0.5 up")
check(abs(cv_rows[2][3] - cv_rows[2][4]) < 1e-9,
      "at CV = 0.75 Bailey-Welch is the grid optimum")
check(cv_rows[0][4] / cv_rows[0][3] - 1 > 0.1,
      "at CV = 0.25 Bailey-Welch overbooks: "
      f"{cv_rows[0][4]/cv_rows[0][3]-1:.3f} above optimal")

# --- convergence rows --------------------------------
conv_rows = []
for hh in (1.0, 0.5, 0.25):
    wg_h, sg_h, xg_h = grids(hh)
    p_h = service_pmf(1.0, hh, sg_h)
    r = evaluate(sched_k(2, 15), p_h, hh, wg_h, xg_h)
    conv_rows.append((hh, r))
check(abs(conv_rows[0][1]["wait"]
          - conv_rows[2][1]["wait"]) < 0.2,
      "h = 1 to h = 0.25 waiting drift")
check(abs(cost_of(conv_rows[1][1])
          - cost_of(conv_rows[2][1])) < 0.05,
      "h = 0.5 cost within 0.05 of h = 0.25 for BW")

# --- expected printed stream, in .m order ------------
exp = [N, MU, T, CW, CI, CO, H, WMAX, SMAX,
       disc_mean, disc_sd]
for (k, d, delta), r in zip(rows_spec, rows):
    exp += [k, d, delta, r["wait"], r["wait"] / N,
            r["idle"], r["over"], r["comp"], cost_of(r)]
for idx in (0, 1, 3, 4):
    exp += list(rows[idx]["waits"])
exp += list(bw["p30"])
for k in (1, 2, 3):
    d_star, r = best_k[k]
    exp += [k, d_star, r["wait"], r["idle"], r["over"],
            cost_of(r)]
exp += [cost_of(grid[(opt_k, opt_d - 0.25)]),
        cost_of(grid[(opt_k, opt_d + 0.25)])]
for delta, bd, bc in dome_table:
    exp += [delta, bd, bc]
for rr, bk, bd, r, bc in ratio_rows:
    exp += [rr, bk, bd, r["wait"], r["idle"], r["over"], bc]
exp += [r_bw_ib, r12, r23]
for row in cv_rows:
    exp += list(row)
for hh, r in conv_rows:
    exp += [hh, r["wait"], r["idle"], r["over"], cost_of(r)]
exp += [bw["tail"], disc_mean - MU,
        bw["idle"] - (bw["comp"] - N * disc_mean),
        bw["mass"] - 1, 1.0, bw["waits"][1] - disc_mean,
        1.0, 1.0]
check(len(exp) == 307, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 307, f"printed {len(v)}, expected 307")
for i, want in enumerate(exp):
    check(close(v[i], want, 1e-6),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (apptsched: optimal "
      f"fixed k={opt_k} d={opt_d} cost {costs[3]:.1f}, "
      f"Bailey-Welch {costs[1]:.1f} "
      f"({100*(costs[1]/costs[3]-1):.2f}% above "
      f"optimal), individual-block {costs[0]:.1f} "
      f"({100*(costs[0]/costs[3]-1):.1f}% above), "
      f"k=3 d=15 {costs[2]:.1f}, dome delta="
      f"{dome_delta} d={dome_d} {costs[4]:.1f} "
      f"({100*(1-costs[4]/costs[3]):.2f}% below fixed "
      f"optimum); BW trades +{d_w:.1f} waiting "
      f"minutes for {d_i:.1f} idle and {d_o:.1f} "
      f"overtime, breakeven ci/cw={r_bw_ib:.2f}; "
      f"optimal k switches 1->2 at {r12:.2f}, "
      f"2->3 at {r23:.2f}; CV 0.25->1.5 optimal k "
      f"{[r[1] for r in cv_rows]}, BW exactly "
      f"optimal at CV=0.75; fine grid h=0.05 FFT "
      f"and {NSIM} seeded Monte Carlo sessions "
      f"agree; two mr.run_source runs identical).")
