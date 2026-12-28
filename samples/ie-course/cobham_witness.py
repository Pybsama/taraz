#!/usr/bin/env python3
"""Independent witness for cobham.m
(Cobham nonpreemptive priority M/G/1:
class-wise mean waits, Kleinrock's
conservation law, the c-mu ordering rule,
preemptive-resume comparison, variance
sensitivity and low-class starvation.
After Cobham 1954, Kleinrock 1975,
Smith 1956).

Pure Python, standard library only.
Four routes.  (1) The printed stream is
rebuilt from first principles: rho_k =
lambda_k E[S_k], E[S_k^2] = (1 + Cs_k^2)
E[S_k]^2, W0 = (1/2) sum lambda_k
E[S_k^2], Wq_k = W0 / ((1 - sigma_{k-1})
(1 - sigma_k)) for every sweep and every
one of the six priority permutations
(itertools.permutations).  (2) Certificate
by a different method: a discrete-event
simulation of the nonpreemptive priority
queue (300,000 arrivals, seed 724, gamma
services matched to each class's mean and
Cs^2, 20,000-arrival warmup discarded)
whose simulated mean waits must land
within 4% of Cobham's values.  (3) Closed
anchors: the single-class Pollaczek-
Khinchine / M/M/1 reduction, conservation
sum rho_k Wq_k identical on all six orders
and equal to rho W0 / (1 - rho), the c-mu
sort reproducing the brute-force cheapest
permutation, preemptive class 1 equal to
a standalone M/G/1 with only class 1.
(4) Failure readings: starvation ratio as
rho_1 -> 0.4, no steady state for class 3
at total load 1.2 while classes 1-2 stay
finite, class-3 variance alone pushing
Wq_1 above the headline FCFS wait, exact
(1 + Cs^2) proportionality of Wq.

Run from the repository root:
  python3 samples/ie-course/cobham_witness.py
"""

import collections
import itertools
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "cobham.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


LAM = [0.4, 0.3, 0.2]
MEAN = [0.5, 1.0, 1.5]
CS2 = [0.5, 1.0, 2.0]
H = [10.0, 4.0, 1.0]


def cobham(lam, mean, cs2, order):
    """Cobham waits in original class order
    plus W0, from the definitions."""
    rho = [lam[k] * mean[k] for k in range(3)]
    es2 = [(1 + cs2[k]) * mean[k] ** 2
           for k in range(3)]
    w0 = 0.5 * sum(lam[k] * es2[k]
                   for k in range(3))
    wq = [0.0] * 3
    sig_prev = 0.0
    sig = 0.0
    for k in order:
        sig += rho[k]
        wq[k] = w0 / ((1 - sig_prev) * (1 - sig))
        sig_prev = sig
    return wq, w0


def cost_rate(wq):
    return sum(H[k] * LAM[k] * wq[k]
               for k in range(3))


def conservation(wq):
    return sum(LAM[k] * MEAN[k] * wq[k]
               for k in range(3))


exp = LAM + MEAN + CS2 + H

# --- headline ---
Wq, W0 = cobham(LAM, MEAN, CS2, [0, 1, 2])
rho = [LAM[k] * MEAN[k] for k in range(3)]
rho_tot = sum(rho)
fcfs = W0 / (1 - rho_tot)
sig = 0.0
for k in range(3):
    sig += rho[k]
    contrib = (0.5 * LAM[k] * (1 + CS2[k])
               * MEAN[k] ** 2)
    t = Wq[k] + MEAN[k]
    exp += [rho[k], sig, contrib, Wq[k], t,
            LAM[k] * Wq[k], LAM[k] * t,
            Wq[k] / fcfs]
cons = conservation(Wq)
cost_pri = cost_rate(Wq)
cost_fcfs = sum(H[k] * LAM[k] for k in range(3)) \
    * fcfs
exp += [W0, rho_tot, fcfs, cons,
        rho_tot * W0 / (1 - rho_tot),
        cost_pri, cost_fcfs]

check(close(W0, 1.05, 1e-12), f"W0 {W0} != 1.05")
check(all(close(Wq[k], v, 1e-12) for k, v in
          enumerate([1.3125, 2.625, 10.5])),
      f"headline Wq {Wq}")
check(close(fcfs, 5.25, 1e-12), f"FCFS {fcfs}")
check(close(cons, 4.2, 1e-12),
      f"conservation {cons} != 4.2")
check(close(cost_pri, 10.5, 1e-12)
      and close(cost_fcfs, 28.35, 1e-12),
      f"costs {cost_pri} / {cost_fcfs}")
# class 3 share of W0
share3 = (0.5 * LAM[2] * (1 + CS2[2])
          * MEAN[2] ** 2) / W0
check(close(share3, 0.675 / 1.05, 1e-12)
      and share3 > 0.64,
      f"class-3 W0 share {share3}")

# --- preemptive resume ---
Tpr = []
sig_prev = 0.0
sig = 0.0
w0k = 0.0
for k in range(3):
    sig += rho[k]
    w0k += (0.5 * LAM[k] * (1 + CS2[k])
            * MEAN[k] ** 2)
    t = (MEAN[k] / (1 - sig_prev)
         + w0k / ((1 - sig_prev) * (1 - sig)))
    Tpr.append(t)
    exp += [t, t / (Wq[k] + MEAN[k])]
    sig_prev = sig
check(all(close(Tpr[k], v, 1e-12) for k, v in
          enumerate([0.59375, 2.1875, 13.5])),
      f"preemptive T {Tpr}")
check(Tpr[0] < Wq[0] + MEAN[0]
      and Tpr[1] < Wq[1] + MEAN[1]
      and Tpr[2] > Wq[2] + MEAN[2],
      "preemption helps 1-2, hurts 3")
# anchor: preemptive class 1 is a standalone
# M/G/1 carrying only class 1 (P-K formula)
w0_1 = 0.5 * LAM[0] * (1 + CS2[0]) * MEAN[0] ** 2
check(close(Tpr[0],
            MEAN[0] + w0_1 / (1 - rho[0]), 1e-12),
      "preemptive class 1 = standalone P-K")

# --- all six priority orders ---
perm_costs = {}
for order in itertools.permutations(range(3)):
    wp, _ = cobham(LAM, MEAN, CS2, list(order))
    cp = cost_rate(wp)
    kp = conservation(wp)
    perm_costs[order] = cp
    code = (order[0] + 1) * 100 \
        + (order[1] + 1) * 10 + (order[2] + 1)
    exp += [code, wp[0], wp[1], wp[2], cp, kp]
    check(close(kp, 4.2, 1e-12),
          f"conservation order {order}: {kp}")
best = min(perm_costs, key=perm_costs.get)
worst = max(perm_costs, key=perm_costs.get)
check(best == (0, 1, 2) and worst == (2, 1, 0),
      f"best {best} worst {worst}")
check(close(perm_costs[worst], 57.3, 1e-12)
      and perm_costs[worst] > 5 * perm_costs[best],
      f"worst/best cost {perm_costs[worst]} / "
      f"{perm_costs[best]}")
# c-mu rule: decreasing h_k / E[S_k] must
# reproduce the brute-force best order
cmu = tuple(sorted(range(3),
                   key=lambda k: -H[k] / MEAN[k]))
check(cmu == best,
      f"c-mu order {cmu} != brute best {best}")
check([H[k] / MEAN[k] for k in range(3)]
      == [20.0, 4.0, 1.0 / 1.5],
      "c-mu indices [20, 4, 0.667]")

# --- common Cs^2 sweep ---
common = {}
for c in [0, 0.5, 1, 2, 4, 9]:
    wc, w0c = cobham(LAM, MEAN, [c] * 3, [0, 1, 2])
    common[c] = wc
    exp += [c, w0c, wc[0], wc[1], wc[2]]
check(close(common[9][2] / common[0][2], 10.0,
            1e-12),
      "Wq_3 proportional to (1 + Cs^2): "
      f"{common[0][2]} -> {common[9][2]}")
check(close(common[0][2], 4.25, 1e-12)
      and close(common[1][2], 8.5, 1e-12),
      "deterministic 4.25, exponential 8.5")

# --- class-3 Cs^2 sweep ---
cs3_rows = {}
for c in [0, 1, 2, 4, 9, 19]:
    wc, w0c = cobham(LAM, MEAN,
                     [CS2[0], CS2[1], c], [0, 1, 2])
    contrib3 = (0.5 * LAM[2] * (1 + c)
                * MEAN[2] ** 2)
    cs3_rows[c] = (wc, w0c, contrib3 / w0c)
    exp += [c, w0c, wc[0], wc[2], contrib3 / w0c]
check(cs3_rows[19][0][0] > fcfs,
      f"Cs_3^2=19 pushes Wq_1 "
      f"{cs3_rows[19][0][0]} above FCFS {fcfs}")
check(close(cs3_rows[19][0][0], 6.09375, 1e-12)
      and cs3_rows[19][2] > 0.92,
      f"Wq_1 at Cs_3^2=19 {cs3_rows[19][0][0]}, "
      f"share {cs3_rows[19][2]}")

# --- starvation sweep ---
star = {}
for r1 in [0.2, 0.3, 0.35, 0.38, 0.39, 0.395]:
    lam_s = [r1 / MEAN[0], LAM[1], LAM[2]]
    ws, w0s = cobham(lam_s, MEAN, CS2, [0, 1, 2])
    star[r1] = ws
    exp += [r1, r1 + 0.6, w0s, ws[0], ws[1], ws[2]]
check(star[0.395][2] > 300 * star[0.395][0],
      f"starvation Wq_3 {star[0.395][2]:.1f} vs "
      f"Wq_1 {star[0.395][0]:.3f}")
check(star[0.395][0] < 2.0
      and star[0.395][2] > 700,
      "top class calm, bottom class drowning")

# --- load-scale sweep ---
scale_rows = {}
for s in [0.5, 0.8, 1, 1.1, 1.2, 1.24]:
    lam_s = [LAM[k] * s for k in range(3)]
    ws, w0s = cobham(lam_s, MEAN, CS2, [0, 1, 2])
    scale_rows[s] = ws
    exp += [s, rho_tot * s, w0s, ws[0], ws[2],
            w0s / (1 - rho_tot * s),
            ws[2] / ws[0]]
check(scale_rows[1.24][2] / scale_rows[1.24][0]
      > 200,
      "Wq_3/Wq_1 above 200 at rho=0.992: "
      f"{scale_rows[1.24][2] / scale_rows[1.24][0]:.1f}")
check(close(scale_rows[1][0], Wq[0], 1e-12)
      and close(scale_rows[1][2], Wq[2], 1e-12),
      "scale 1 reproduces headline")

# --- instability case rho_1 = 0.6 ---
lam_i = [0.6 / MEAN[0], LAM[1], LAM[2]]
wi, w0i = cobham(lam_i, MEAN, CS2, [0, 1, 2])
exp += [0.6, 0.9, 1.2, w0i, wi[0], wi[1]]
check(close(w0i, 1.2, 1e-12)
      and close(wi[0], 3.0, 1e-12)
      and close(wi[1], 30.0, 1e-12),
      f"instability W0/Wq1/Wq2 {w0i} {wi[0]} "
      f"{wi[1]}")
check(wi[2] < 0,
      "Cobham denominator negative for class 3 "
      "at total load 1.2: no steady state")

# --- flags ---
exp += [1, 1, 1, 1, 1, 1, 1, 1]

# === anchors by other routes ===
# Single-class reduction: one class alone is
# Pollaczek-Khinchine; with Cs^2 = 1 it is
# M/M/1, Wq = rho / (mu - lambda).
lam1, mu1 = 0.8, 1.0
w0_mm1 = 0.5 * lam1 * 2.0 * (1.0 / mu1) ** 2
check(close(w0_mm1 / (1 - lam1 / mu1),
            (lam1 / mu1) / (mu1 - lam1), 1e-12),
      "M/M/1 anchor Wq = 4")
# FCFS wait from conservation alone: if all
# classes wait equally, sum rho_k Wq = rho Wq
# must equal rho W0 / (1 - rho).
check(close(rho_tot * fcfs,
            rho_tot * W0 / (1 - rho_tot), 1e-12),
      "FCFS consistent with conservation")
# Little's law totals
lq_tot = sum(LAM[k] * Wq[k] for k in range(3))
check(close(lq_tot, 0.525 + 0.7875 + 2.1, 1e-12),
      f"total Lq {lq_tot}")

# === DES certificate ===
# Nonpreemptive priority, gamma services with
# each class's mean and Cs^2 (shape 1/Cs^2,
# scale mean*Cs^2), merged Poisson arrivals.
rng = random.Random(724)
n_arr = 300000
warm = 20000
lam_tot = sum(LAM)
queues = [collections.deque() for _ in range(3)]
wait_sum = [0.0] * 3
wait_n = [0] * 3


def service(k):
    return rng.gammavariate(1.0 / CS2[k],
                            MEAN[k] * CS2[k])


t = 0.0
arrived = 0
in_service = None
completion = float("inf")
next_arr = rng.expovariate(lam_tot)
while arrived < n_arr or in_service is not None \
        or any(queues):
    if in_service is None and any(queues):
        for k in range(3):
            if queues[k]:
                at, idx = queues[k].popleft()
                break
        if idx >= warm:
            wait_sum[k] += t - at
            wait_n[k] += 1
        in_service = k
        completion = t + service(k)
        continue
    if arrived < n_arr and next_arr <= completion:
        t = next_arr
        idx = arrived
        arrived += 1
        u = rng.random() * lam_tot
        k = 0 if u < LAM[0] else (
            1 if u < LAM[0] + LAM[1] else 2)
        if in_service is None and not any(queues):
            if idx >= warm:
                wait_n[k] += 1  # zero wait
            in_service = k
            completion = t + service(k)
        else:
            queues[k].append((t, idx))
        next_arr = (t + rng.expovariate(lam_tot)
                    if arrived < n_arr
                    else float("inf"))
    else:
        t = completion
        in_service = None
        completion = float("inf")
sim_wq = [wait_sum[k] / wait_n[k] for k in range(3)]
for k in range(3):
    rel = abs(sim_wq[k] - Wq[k]) / Wq[k]
    check(rel < 0.04,
          f"DES class {k + 1} mean wait "
          f"{sim_wq[k]:.4f} vs Cobham {Wq[k]} "
          f"(rel {rel:.4f}, n={wait_n[k]})")
check(sim_wq[0] < sim_wq[1] < sim_wq[2],
      f"DES ordering {sim_wq}")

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
check(len(vals) == 237,
      f"printed {len(vals)}, expected 237")
check(len(exp) == 237,
      f"witness stream {len(exp)}, expected 237")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (cobham: "
      f"W0 {W0:.2f}, Wq [{Wq[0]}, {Wq[1]}, "
      f"{Wq[2]:.1f}] vs FCFS {fcfs} all classes, "
      f"conservation sum rho_k Wq_k {cons} on "
      f"all 6 orders, cost rate best {cost_pri} "
      f"(c-mu 123) vs FCFS {cost_fcfs} vs worst "
      f"{perm_costs[worst]} (321); preemptive T "
      f"[{Tpr[0]}, {Tpr[1]}, {Tpr[2]}] vs "
      f"nonpreemptive [{Wq[0] + MEAN[0]}, "
      f"{Wq[1] + MEAN[1]}, {Wq[2] + MEAN[2]}]; "
      f"Cs_3^2=19 alone lifts Wq_1 to "
      f"{cs3_rows[19][0][0]} > FCFS {fcfs}; "
      f"starvation rho_1=0.395: Wq_1 "
      f"{star[0.395][0]:.3f}, Wq_3 "
      f"{star[0.395][2]:.1f}; total load 1.2 "
      f"leaves Wq_1 {wi[0]:.0f}, Wq_2 {wi[1]:.0f} "
      f"finite, class 3 no steady state; DES "
      f"300k arrivals mean waits "
      f"[{sim_wq[0]:.4f}, {sim_wq[1]:.4f}, "
      f"{sim_wq[2]:.4f}] within 4% of Cobham; "
      f"two mr.run_source runs identical).")
