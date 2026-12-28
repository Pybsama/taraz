#!/usr/bin/env python3
"""Independent witness for pshare.m
(processor sharing in the M/G/1 queue:
conditional mean response E[T(x)] =
x / (1 - rho), equal slowdown, insensi-
tivity to the service distribution beyond
its mean, geometric number in system,
against FCFS Pollaczek-Khinchine, plus
the round-robin switching-overhead
failure.  After Kleinrock 1976, Coffman-
Muntz-Trotter 1970, Harchol-Balter 2013).

Pure Python, standard library only.
Four routes.  (1) The printed stream is
rebuilt from first principles: two-point
size moments, rho, Wq FCFS, conditional
curves, Cs^2 and load sweeps, round-robin
overhead ceil(x/q) delta, geometric law.
(2) Certificate by a different method:
an event-driven processor-sharing simu-
lation (each of n jobs present drains at
rate 1/n; next event is the sooner of the
next arrival and the soonest completion
at the current sharing rate).  Three
service laws with the same mean 0.8 --
the two-point law of the script, deter-
ministic, exponential -- 500,000 arrivals
each, seeds 728/729/730, 20,000 warmup
discarded: simulated class responses and
overall mean responses must land within
5% of x/(1-rho) and 4, which is the
insensitivity claim tested, not assumed.
(3) Closed anchors: crossover x* solves
x/(1-rho) = Wq + x exactly; geometric
mean/variance/tails by direct summation
to n = 5000; Cs^2 = 1 ties the PS and
FCFS means; slowdown equality; Little's
law on both disciplines.  (4) Failure
readings: slowdown 100 at rho = 0.99 with
large-job response 300; deterministic
service makes FCFS mean 2.4 beat PS 4;
round-robin overhead drives effective
load past 1 for fine quanta (brute-force
scan of q) although nominal rho = 0.8,
with negative approximate response at
q = 0.01.

Run from the repository root:
  python3 samples/ie-course/pshare_witness.py
"""

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "pshare.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


LAM = 1.0
P = [0.8, 0.2]
X = [0.25, 3.0]
ES = sum(P[k] * X[k] for k in range(2))
ES2 = sum(P[k] * X[k] ** 2 for k in range(2))
RHO = LAM * ES
CS2 = ES2 / ES ** 2 - 1
WQF = LAM * ES2 / (2 * (1 - RHO))
TPS = [X[k] / (1 - RHO) for k in range(2)]
TFC = [WQF + X[k] for k in range(2)]
MEAN_PS = ES / (1 - RHO)
MEAN_FC = WQF + ES
XSTAR = WQF * (1 - RHO) / RHO

exp = [LAM] + P + X
for k in range(2):
    exp += [P[k], X[k], LAM * P[k] * X[k],
            TPS[k], TFC[k], TPS[k] / X[k],
            TFC[k] / X[k], LAM * P[k] * TPS[k]]
exp += [ES, ES2, CS2, RHO, WQF, MEAN_PS,
        MEAN_FC, LAM * MEAN_PS, LAM * MEAN_FC,
        XSTAR]

check(close(ES, 0.8, 1e-12)
      and close(ES2, 1.85, 1e-12)
      and close(CS2, 1.890625, 1e-12)
      and close(RHO, 0.8, 1e-12)
      and close(WQF, 4.625, 1e-12),
      f"moments ES {ES} ES2 {ES2} Cs2 {CS2} "
      f"rho {RHO} WqF {WQF}")
check(close(TPS[0], 1.25, 1e-12)
      and close(TPS[1], 15.0, 1e-12)
      and close(TFC[0], 4.875, 1e-12)
      and close(TFC[1], 7.625, 1e-12),
      f"headline TPS {TPS} TFC {TFC}")
check(close(TPS[0] / X[0], TPS[1] / X[1], 1e-12)
      and close(TPS[0] / X[0], 5.0, 1e-12)
      and close(TFC[0] / X[0], 19.5, 1e-12),
      "equal PS slowdown 5, FCFS small 19.5")
check(close(MEAN_PS, 4.0, 1e-12)
      and close(MEAN_FC, 5.425, 1e-12),
      f"means PS {MEAN_PS} FCFS {MEAN_FC}")
# anchor: crossover really solves the equality
check(close(XSTAR / (1 - RHO), WQF + XSTAR,
            1e-12)
      and close(XSTAR, 1.15625, 1e-12),
      f"crossover {XSTAR}")
# anchor: mean PS response is the size-mixture
# of conditional responses; Little both sides
check(close(sum(P[k] * TPS[k] for k in range(2)),
            MEAN_PS, 1e-12)
      and close(sum(P[k] * TFC[k] for k in range(2)),
                MEAN_FC, 1e-12),
      "mixture means")

# --- conditional-response curve ---
curve = {}
for xx in [0.01, 0.05, 0.1, 0.25, 0.5, 1, 2,
           3, 5, 10]:
    tps = xx / (1 - RHO)
    tfc = WQF + xx
    curve[xx] = (tps, tfc)
    exp += [xx, tps, tfc, tfc / tps, tfc / xx]
check(curve[0.01][1] / curve[0.01][0] > 90,
      f"tiny job FCFS/PS "
      f"{curve[0.01][1] / curve[0.01][0]:.1f}")
check(all(curve[xx][0] < curve[xx][1]
          for xx in curve if xx < XSTAR)
      and all(curve[xx][0] > curve[xx][1]
              for xx in curve if xx > XSTAR),
      "PS wins below x*, FCFS above")

# --- insensitivity sweep ---
insens = {}
for c in [0, 0.5, 1, 2, 4, 9]:
    es2 = (1 + c) * ES ** 2
    wq = LAM * es2 / (2 * (1 - RHO))
    insens[c] = wq + ES
    exp += [c, es2, wq, wq + X[0], wq + X[1],
            wq + ES, X[0] / (1 - RHO)]
check(close(insens[0], 2.4, 1e-12)
      and insens[0] < MEAN_PS,
      f"deterministic FCFS mean {insens[0]} "
      f"beats PS {MEAN_PS}")
check(close(insens[1], MEAN_PS, 1e-12),
      "Cs^2 = 1 ties PS and FCFS means at 4")
check(close(insens[9], 16.8, 1e-12)
      and insens[9] > 4 * MEAN_PS,
      f"Cs^2 = 9 FCFS mean {insens[9]}")

# --- load sweep ---
load = {}
for r in [0.2, 0.5, 0.8, 0.9, 0.95, 0.99]:
    lam_r = r / ES
    wq = lam_r * ES2 / (2 * (1 - r))
    load[r] = (1 / (1 - r), X[1] / (1 - r))
    exp += [r, lam_r, 1 / (1 - r),
            X[0] / (1 - r), X[1] / (1 - r),
            wq, wq + X[0]]
check(close(load[0.99][0], 100.0, 1e-9)
      and close(load[0.99][1], 300.0, 1e-9),
      f"rho=0.99 slowdown {load[0.99][0]}, "
      f"large T {load[0.99][1]}")
check(close(load[0.8][0], 5.0, 1e-12),
      "load sweep reproduces headline at 0.8")

# --- round robin overhead ---
DELTA = 0.01
rr = {}
for q in [1, 0.5, 0.25, 0.1, 0.05, 0.01]:
    oh = [math.ceil(X[k] / q) * DELTA
          for k in range(2)]
    eoh = sum(P[k] * oh[k] for k in range(2))
    rho_eff = LAM * (ES + eoh)
    t_approx = (X[0] + oh[0]) / (1 - rho_eff)
    rr[q] = (eoh, rho_eff, t_approx)
    exp += [q, oh[0], oh[1], eoh, rho_eff,
            t_approx]
check(close(rr[0.01][0], 0.8, 1e-12)
      and close(rr[0.01][1], 1.6, 1e-12)
      and rr[0.01][2] < 0,
      f"q=0.01 overhead {rr[0.01][0]}, "
      f"rho_eff {rr[0.01][1]}, approx T "
      f"{rr[0.01][2]:.3f} (diverges)")
check(close(rr[0.05][2], 7.5, 1e-12)
      and rr[0.05][2] > 5 * TPS[0],
      f"q=0.05 approx T small {rr[0.05][2]} "
      f"vs ideal {TPS[0]}")
check(rr[1][1] < 0.82 and rr[1][2] < 1.45,
      f"q=1 rho_eff {rr[1][1]:.3f}, T "
      f"{rr[1][2]:.3f}")
# brute-force: largest quantum grid point
# (0.001 steps) whose overhead still
# destabilises; must sit near q = 0.04
bad = []
for qi in range(1, 2001):
    q = qi * 0.001
    eoh = sum(P[k] * math.ceil(X[k] / q) * DELTA
              for k in range(2))
    if LAM * (ES + eoh) >= 1:
        bad.append(q)
check(bad and 0.03 < max(bad) < 0.05,
      f"RR unstable for q up to {max(bad)} "
      f"despite nominal rho {RHO}")

# --- number in system ---
cdf = 0.0
for n in range(16):
    pn = (1 - RHO) * RHO ** n
    cdf += pn
    exp += [n, pn, cdf]
exp += [RHO ** 10, RHO ** 20, RHO / (1 - RHO),
        RHO / (1 - RHO) ** 2]
# anchors by direct summation to n = 5000
tot = sum((1 - RHO) * RHO ** n
          for n in range(5001))
mean_n = sum(n * (1 - RHO) * RHO ** n
             for n in range(5001))
var_n = sum(n * n * (1 - RHO) * RHO ** n
            for n in range(5001)) - mean_n ** 2
tail10 = sum((1 - RHO) * RHO ** n
             for n in range(10, 5001))
check(close(tot, 1.0, 1e-9)
      and close(mean_n, 4.0, 1e-9)
      and close(var_n, 20.0, 1e-8)
      and close(tail10, RHO ** 10, 1e-9),
      f"geometric sums: total {tot}, mean "
      f"{mean_n}, var {var_n}, tail10 {tail10}")
check(close(mean_n, LAM * MEAN_PS, 1e-9),
      "E[N] = lambda E[T] under PS (Little)")

# --- flags ---
exp += [1] * 8

# === DES certificate: processor sharing ===
# Jobs present drain simultaneously at rate
# 1/n each.  State: list of [remaining,
# arrival_time, class, index].


def simulate_ps(seed, size_fn, n_arr=500000,
                warm=20000):
    rng = random.Random(seed)
    jobs = []
    t = 0.0
    arrived = 0
    next_arr = rng.expovariate(LAM)
    resp_sum = [0.0, 0.0]
    resp_n = [0, 0]
    tot_sum = 0.0
    tot_n = 0
    while arrived < n_arr or jobs:
        if jobs:
            n = len(jobs)
            soonest = min(j[0] for j in jobs)
            t_done = t + soonest * n
        else:
            t_done = float("inf")
        if arrived < n_arr and next_arr <= t_done:
            dt = next_arr - t
            if jobs:
                share = dt / len(jobs)
                for j in jobs:
                    j[0] -= share
            t = next_arr
            size, cls = size_fn(rng)
            jobs.append([size, t, cls, arrived])
            arrived += 1
            next_arr = (t + rng.expovariate(LAM)
                        if arrived < n_arr
                        else float("inf"))
        else:
            # share is the soonest remaining
            # service itself, not (t_done - t)/n:
            # at large t the latter rounds to
            # zero for a nearly-finished job and
            # the loop never removes it.
            share = soonest
            t = t_done
            staying = []
            for j in jobs:
                j[0] -= share
                if j[0] <= 1e-12:
                    if j[3] >= warm:
                        resp = t - j[1]
                        tot_sum += resp
                        tot_n += 1
                        if j[2] >= 0:
                            resp_sum[j[2]] += resp
                            resp_n[j[2]] += 1
                else:
                    staying.append(j)
            jobs = staying
    cls_mean = [resp_sum[k] / resp_n[k]
                if resp_n[k] else None
                for k in range(2)]
    return cls_mean, tot_sum / tot_n, resp_n


def two_point(rng):
    return (X[0], 0) if rng.random() < P[0] \
        else (X[1], 1)


sim_cls, sim_mean, sim_n = simulate_ps(728,
                                       two_point)
for k in range(2):
    rel = abs(sim_cls[k] - TPS[k]) / TPS[k]
    check(rel < 0.05,
          f"DES PS class {k} mean response "
          f"{sim_cls[k]:.4f} vs {TPS[k]} "
          f"(rel {rel:.4f}, n={sim_n[k]})")
check(abs(sim_mean - MEAN_PS) / MEAN_PS < 0.05,
      f"DES PS mean {sim_mean:.4f} vs {MEAN_PS}")
check(abs(sim_cls[0] / X[0]
          - sim_cls[1] / X[1]) / 5.0 < 0.05,
      f"DES equal slowdown: "
      f"{sim_cls[0] / X[0]:.3f} vs "
      f"{sim_cls[1] / X[1]:.3f}")

# insensitivity by simulation: same mean
# 0.8, deterministic and exponential laws
_, sim_det, _ = simulate_ps(
    729, lambda rng: (ES, -1))
_, sim_exp, _ = simulate_ps(
    730, lambda rng: (rng.expovariate(1 / ES),
                      -1))
check(abs(sim_det - MEAN_PS) / MEAN_PS < 0.05,
      f"DES deterministic-service PS mean "
      f"{sim_det:.4f} vs {MEAN_PS}")
check(abs(sim_exp - MEAN_PS) / MEAN_PS < 0.05,
      f"DES exponential-service PS mean "
      f"{sim_exp:.4f} vs {MEAN_PS}")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(val)
                 for val in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == 261,
      f"printed {len(vals)}, expected 261")
check(len(exp) == 261,
      f"witness stream {len(exp)}, expected 261")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (pshare: "
      f"rho {RHO}, PS T small {TPS[0]} / large "
      f"{TPS[1]:.0f} at equal slowdown 5 vs FCFS "
      f"{TFC[0]} / {TFC[1]} (slowdowns 19.5 / "
      f"{TFC[1] / X[1]:.2f}), crossover x* "
      f"{XSTAR}, mean T PS {MEAN_PS:.0f} vs FCFS "
      f"{MEAN_FC}; Cs^2 sweep leaves PS fixed "
      f"while FCFS mean runs {insens[0]}.."
      f"{insens[9]} (tie at Cs^2=1, FCFS wins "
      f"below); rho=0.99 slowdown "
      f"{load[0.99][0]:.0f}, large T "
      f"{load[0.99][1]:.0f}; round robin delta="
      f"{DELTA}: q=0.05 approx T small "
      f"{rr[0.05][2]} (6x ideal), q=0.01 "
      f"rho_eff {rr[0.01][1]} no steady state, "
      f"unstable for q up to {max(bad)}; DES PS "
      f"500k arrivals class means "
      f"[{sim_cls[0]:.4f}, {sim_cls[1]:.4f}] vs "
      f"[{TPS[0]}, {TPS[1]:.0f}], overall "
      f"{sim_mean:.4f}, deterministic "
      f"{sim_det:.4f} and exponential "
      f"{sim_exp:.4f} service both vs mean "
      f"{MEAN_PS:.0f} (insensitivity); two "
      f"mr.run_source runs identical).")
