#!/usr/bin/env python3
"""Independent witness for polling.m (cyclic
polling system: one server visiting N queues,
exhaustive against gated service, switchover
times, exact mean waiting, stability rho < 1,
dedicated M/M/1 comparison, sensitivity over
load / switchover / queue count / variability,
asymmetric pseudo-conservation law, design
limits for a waiting-time target.  After
Fuhrmann and Cooper 1985 and Boxma and
Groenendijk 1987).

Exact formulas under test.  Symmetric queues
(per-queue rate lam, service mean b, second
moment b2, switchover mean s, second moment
s2, total load rho = N lam b < 1):
  E[W_exh]   = [N lam b2/2 + (N-1) s/2]/(1-rho)
               + s2/(2 s),
  E[W_gated] = [N lam b2/2 + (N-1+2 rho) s/2]
               /(1-rho) + s2/(2 s),
gated minus exhaustive = rho s/(1-rho) exactly.
Derivation (work conservation, the route to
the Boxma-Groenendijk pseudo-conservation
law): mean total work E[U] = rho E[W]
+ N lam b2/2; rate conservation on U^2 gives
E[U 1_switching] = (1-rho) E[U] - N lam b2/2;
and E[U 1_switching] is also computable from
the work present at the end of a visit (queue
just served empty under exhaustive, holding
only arrivals during its visit under gated;
every other queue holding arrivals since its
visit ended / its gate closed), which yields
the two formulas.  The asymmetric weighted
sum sum_i rho_i E[W_i] is recomputed here by
direct cyclic traversal of segment durations,
a different implementation from the .m prefix
sums, and gated adds S sum_i rho_i^2/(1-rho).

Three routes.  (1) The printed stream is
rebuilt from independent NumPy/Python formulas
(design limits by closed-form inversion, where
the .m bisects).  (2) Seeded discrete-event
simulation with batch-means standard errors:
the symmetric base case (exhaustive and gated,
common random numbers, about 600000 recorded
customers each), a stressed symmetric case
(N = 3, rho = 0.8, s = 0.5), and the
asymmetric example (weighted sum against the
pseudo-conservation law, per-queue means
reported).  Customers are recorded by arrival
in a window after warm-up and the server runs
past the window to drain them, so no recorded
wait is censored.  (3) Analytic anchors:
N = 1 exhaustive is the M/G/1 vacation formula,
s = 0 is work-conserving, rho -> 0 gives
N s/2, and the symmetric formulas reproduce
the asymmetric pseudo-conservation machinery.

Structural claims checked, not just numbers:
base E[W] exhaustive 7.0, gated 8.5 (21.4%
above), dedicated M/M/1 0.136 with five
servers against polling's one (ratios 51x and
62x); mean cycle 12.5, visit 1.5, intervisit
11.  Waiting explodes as rho -> 1 (59.5
exhaustive at rho = 0.95 against 3.25 at
rho = 0.2) while dedicated waiting stays under
0.24; at s = 0 both disciplines give 1.5 and
waiting grows linearly in s (23.5 at s = 4);
at fixed total load, splitting into more
queues hurts polling (2.0 at N = 1 to 25.75 at
N = 20) while dedicated waiting falls.
Service variability moves exhaustive waiting
6.25 -> 9.25 as CV goes 0 -> 2, switchover
variability 7.0 -> 9.0 as its CV goes 0 -> 2:
at the base case the switchover, not service
variability, is the larger term.  Design
target 10 minutes: largest deterministic
switchover 1.545 exhaustive, 1.214 gated;
largest queue count at rho = 0.6, s = 1 is
N = 7 (9.5; N = 8 gives 10.75); largest load
rho = 0.714 exhaustive, 0.652 gated.
Asymmetric example: weighted sum 2.308
exhaustive, 3.192 gated; simulation shows the
gate is not uniformly worse per queue there
(the lightest queue waits less under gated,
the heaviest much more), while the weighted
sum is worse, as the law requires.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import math
import os
import re
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "polling.m"),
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
check("Fuhrmann" in SRC and "Boxma" in SRC,
      "citation missing")


def parse_scalar(name):
    return float(re.search(rf"^{name} = ([0-9.]+);",
                           SRC, re.M).group(1))


N = int(parse_scalar("N"))
LAM = parse_scalar("lam")
B = parse_scalar("b")
B2 = parse_scalar("b2")
S = parse_scalar("s")
S2 = parse_scalar("s2")
TARGET = parse_scalar("Wtarget")
check((N, LAM, B, B2, S, S2) == (5, 0.12, 1.0, 2.0,
                                 1.0, 1.0), "base params")
check(TARGET == 10.0, "target")


# --- independent exact formulas ----------------------
def ew_exh(n, lam, rho, b2, s, s2):
    resid = s2 / (2 * s) if s > 0 else 0.0
    return (n * lam * b2 / 2 + (n - 1) * s / 2) \
        / (1 - rho) + resid


def ew_gat(n, lam, rho, b2, s, s2):
    resid = s2 / (2 * s) if s > 0 else 0.0
    return (n * lam * b2 / 2
            + (n - 1 + 2 * rho) * s / 2) / (1 - rho) \
        + resid


def ew_ded(lam, b, b2):
    return lam * b2 / (2 * (1 - lam * b))


def pcl(lam_v, b_v, s_v, gated):
    """Pseudo-conservation weighted sum and
    U_i^+ by direct cyclic traversal: the mean
    time from the end of visit j to the end of
    visit i is walked segment by segment
    (switchover after j, visit j+1, ...)."""
    lam_v = np.asarray(lam_v, float)
    b_v = np.asarray(b_v, float)
    s_v = np.asarray(s_v, float)
    n = len(lam_v)
    rho_v = lam_v * b_v
    rho = rho_v.sum()
    s_tot = s_v.sum()
    cyc = s_tot / (1 - rho)
    visit = rho_v * cyc
    uplus = np.zeros(n)
    for i in range(n):
        for j in range(n):
            if j == i:
                continue
            d = 0.0
            k = j
            while True:
                d += s_v[k]
                k = (k + 1) % n
                d += visit[k]
                if k == i:
                    break
            uplus[i] += rho_v[j] * d
    weighted = (rho * np.sum(lam_v * 2 * b_v ** 2)
                / (2 * (1 - rho))
                + np.sum(s_v * uplus) / s_tot
                + rho * np.sum(s_v ** 2) / (2 * s_tot))
    if gated:
        weighted += s_tot * np.sum(rho_v ** 2) / (1 - rho)
    return float(weighted), uplus


rho_i = LAM * B
rho = N * rho_i
cyc = N * S / (1 - rho)
ew_e = ew_exh(N, LAM, rho, B2, S, S2)
ew_g = ew_gat(N, LAM, rho, B2, S, S2)
ew_d = ew_ded(LAM, B, B2)
check(close(ew_e, 7.0, 1e-12), f"base exh {ew_e}")
check(close(ew_g, 8.5, 1e-12), f"base gated {ew_g}")
check(close(ew_g - ew_e, rho * S / (1 - rho), 1e-12),
      "gated-exhaustive gap rho s/(1-rho)")
check(ew_d < 0.14 and ew_e / ew_d > 50,
      f"dedicated gap {ew_e / ew_d}")
check(close(cyc, 12.5, 1e-12), "cycle")
# Analytic anchors.
check(close(ew_exh(1, 0.6, 0.6, B2, S, S2),
            0.6 * B2 / (2 * 0.4) + 0.5, 1e-12),
      "N=1 vacation anchor")
check(close(ew_exh(N, LAM, rho, B2, 0.0, 0.0),
            ew_gat(N, LAM, rho, B2, 0.0, 0.0), 1e-12),
      "s=0 disciplines coincide")
check(close(ew_exh(N, 0.0, 0.0, B2, S, S2), N * S / 2,
            1e-12), "rho->0 residual cycle")
check(close(ew_gat(N, 0.0, 0.0, B2, S, S2), N * S / 2,
            1e-12), "rho->0 gated")
# Symmetric formulas against PCL machinery.
w_sym_e, _ = pcl([LAM] * N, [B] * N, [S] * N, False)
w_sym_g, _ = pcl([LAM] * N, [B] * N, [S] * N, True)
check(close(w_sym_e, rho * ew_e, 1e-12),
      f"PCL symmetric exh {w_sym_e} vs {rho * ew_e}")
check(close(w_sym_g, rho * ew_g, 1e-12),
      "PCL symmetric gated")

# Sweeps, recomputed.
load_rows = []
for r in (0.2, 0.4, 0.6, 0.8, 0.9, 0.95):
    l = r / (N * B)
    load_rows.append((r, l, N * S / (1 - r),
                      ew_exh(N, l, r, B2, S, S2),
                      ew_gat(N, l, r, B2, S, S2),
                      ew_ded(l, B, B2)))
check(all(load_rows[i][3] < load_rows[i + 1][3]
          for i in range(5)), "load monotone")
check(load_rows[5][3] > 18 * load_rows[0][3],
      "waiting explosion rho 0.2 -> 0.95")
check(all(row[5] < 0.24 for row in load_rows),
      "dedicated waiting stays small: its load "
      "per server is rho/N, polling's is rho")
check(all(close(row[4] - row[3], row[0] * S / (1 - row[0]),
                1e-12) for row in load_rows),
      "gated gap grows with load")
switch_rows = []
for sv in (0.0, 0.25, 0.5, 1.0, 2.0, 4.0):
    switch_rows.append(
        (sv, N * sv / (1 - rho),
         ew_exh(N, LAM, rho, B2, sv, sv * sv),
         ew_gat(N, LAM, rho, B2, sv, sv * sv)))
check(close(switch_rows[0][2], 1.5, 1e-12)
      and close(switch_rows[0][2], switch_rows[0][3],
                1e-12), "s=0 waiting 1.5 both")
# Linear in s (deterministic): equal steps.
steps = [switch_rows[i + 1][2] - switch_rows[i][2]
         for i in range(5)]
check(close(steps[0] / 0.25, steps[4] / 2.0, 1e-12),
      f"waiting linear in s, slope {steps[0]/0.25}")
n_rows = []
for nn in (1, 2, 4, 5, 8, 10, 20):
    l = rho / (nn * B)
    n_rows.append((nn, l, nn * S / (1 - rho),
                   ew_exh(nn, l, rho, B2, S, S2),
                   ew_gat(nn, l, rho, B2, S, S2),
                   ew_ded(l, B, B2)))
check(all(n_rows[i][3] < n_rows[i + 1][3]
          for i in range(6)),
      "more queues at fixed total load: polling "
      "waiting rises (more switchovers per cycle)")
check(all(n_rows[i][5] > n_rows[i + 1][5]
          for i in range(6)),
      "dedicated waiting falls with N (load per "
      "dedicated server falls)")
svc_rows = []
for cv in (0.0, 0.5, 1.0, 1.5, 2.0):
    bb2 = (1 + cv * cv) * B * B
    svc_rows.append((cv, bb2,
                     ew_exh(N, LAM, rho, bb2, S, S2),
                     ew_gat(N, LAM, rho, bb2, S, S2)))
check(close(svc_rows[0][2], 6.25, 1e-12),
      "deterministic service still waits 6.25: "
      "switchover dominates at base")
swcv_rows = []
for cv in (0.0, 0.5, 1.0, 2.0):
    ss2 = (1 + cv * cv) * S * S
    swcv_rows.append((cv, ss2,
                      ew_exh(N, LAM, rho, B2, S, ss2),
                      ew_gat(N, LAM, rho, B2, S, ss2)))

# Asymmetric example.
lam_a = [0.3, 0.1, 0.05]
b_a = [1.0, 2.0, 1.0]
s_a = [0.5, 1.0, 1.5]
rho_a = np.array(lam_a) * np.array(b_a)
pcl_e, uplus = pcl(lam_a, b_a, s_a, False)
pcl_g, _ = pcl(lam_a, b_a, s_a, True)
check(close(pcl_e, 2.308333333333, 1e-9),
      f"asym PCL exh {pcl_e}")
check(close(pcl_g - pcl_e,
            sum(s_a) * np.sum(rho_a ** 2)
            / (1 - rho_a.sum()), 1e-12),
      "asym gated PCL increment")
work_term = float(np.sum(np.array(lam_a)
                         * 2 * np.array(b_a) ** 2) / 2)

# Design limits by closed-form inversion.
# E[W](s) deterministic = A + K s.
a_term = N * LAM * B2 / (2 * (1 - rho))
k_exh = (N - 1) / (2 * (1 - rho)) + 0.5
k_gat = (N - 1 + 2 * rho) / (2 * (1 - rho)) + 0.5
s_max_e = (TARGET - a_term) / k_exh
s_max_g = (TARGET - a_term) / k_gat
check(close(s_max_e, 1.545454545455, 1e-9),
      f"s max exh {s_max_e}")
check(close(s_max_g, 1.214285714286, 1e-9),
      f"s max gated {s_max_g}")
n_max = max(nn for nn in range(1, 51)
            if ew_exh(nn, rho / (nn * B), rho, B2,
                      S, S2) <= TARGET)
check(n_max == 7, f"N max {n_max}")
# E[W](rho) = (alpha rho + beta)/(1-rho) + s/2.
alpha = B2 / (2 * B)
beta = (N - 1) * S / 2
tprime = TARGET - S / 2
rho_max_e = (tprime - beta) / (alpha + tprime)
rho_max_g = (tprime - beta) / (alpha + S + tprime)
check(close(rho_max_e, 5 / 7, 1e-12),
      f"rho max exh {rho_max_e}")
check(close(rho_max_g, 15 / 23, 1e-12),
      f"rho max gated {rho_max_g}")
check(rho_max_g < rho_max_e < 1,
      "design load limits below stability limit")

# --- discrete-event simulation -----------------------
def des(lam_v, b_v, s_v, gated, t_rec, warm, nb, seed):
    """Exponential service, deterministic
    switchovers.  Returns (batch sums, batch
    counts, mean cycle at queue 0).  Recorded
    customers arrive in [warm, warm+t_rec);
    the server runs 20000 past the window to
    drain them, so no recorded wait is
    censored."""
    rng = np.random.default_rng(seed)
    n = len(lam_v)
    t_end = warm + t_rec
    t_sim = t_end + 20000.0
    arr, serv = [], []
    for i in range(n):
        cnt = int(lam_v[i] * t_sim * 1.15) + 1000
        arr.append(np.cumsum(
            rng.exponential(1.0 / lam_v[i], cnt)).tolist())
        serv.append(rng.exponential(b_v[i], cnt).tolist())
    width = t_rec / nb
    sums = [[0.0] * n for _ in range(nb)]
    counts = [[0] * n for _ in range(nb)]
    ptr = [0] * n
    queues = [deque() for _ in range(n)]
    poll0 = []
    t = 0.0
    i = 0
    while t < t_sim:
        if i == 0 and warm <= t < t_end:
            poll0.append(t)
        a = arr[i]
        q = queues[i]
        p = ptr[i]
        while p < len(a) and a[p] <= t:
            q.append(p)
            p += 1
        ptr[i] = p
        sv = serv[i]
        if gated:
            for _ in range(len(q)):
                idx = q.popleft()
                at = a[idx]
                if warm <= at < t_end:
                    bt = int((at - warm) / width)
                    sums[bt][i] += t - at
                    counts[bt][i] += 1
                t += sv[idx]
        else:
            while q:
                idx = q.popleft()
                at = a[idx]
                if warm <= at < t_end:
                    bt = int((at - warm) / width)
                    sums[bt][i] += t - at
                    counts[bt][i] += 1
                t += sv[idx]
                p = ptr[i]
                while p < len(a) and a[p] <= t:
                    q.append(p)
                    p += 1
                ptr[i] = p
        t += s_v[i]
        i = (i + 1) % n
    cycles = np.diff(poll0)
    return np.array(sums), np.array(counts), cycles


def batch_stats(batch_means):
    m = float(np.mean(batch_means))
    se = float(np.std(batch_means, ddof=1)
               / math.sqrt(len(batch_means)))
    return m, se


sim_notes = []
# A: symmetric base, common random numbers.
for gated, formula, label in ((False, ew_e, "exh"),
                              (True, ew_g, "gated")):
    sums, counts, cycles = des(
        [LAM] * N, [B] * N, [S] * N, gated,
        t_rec=1000000.0, warm=20000.0, nb=50,
        seed=20261227)
    check(counts.sum() > 0.95 * N * LAM * 1000000,
          f"DES base {label} recorded {counts.sum()}")
    pooled = sums.sum(axis=1) / counts.sum(axis=1)
    m, se = batch_stats(pooled)
    check(abs(m - formula) <= 4 * se + 0.01,
          f"DES base {label}: sim {m:.4f} vs formula "
          f"{formula:.4f} (se {se:.4f})")
    sim_notes.append(f"base {label} sim {m:.3f}"
                     f"+-{se:.3f} vs {formula:.3f}")
    for qi in range(N):
        mq, seq = batch_stats(sums[:, qi] / counts[:, qi])
        check(abs(mq - formula) <= 4 * seq + 0.01,
              f"DES base {label} queue {qi}: {mq:.4f} "
              f"vs {formula:.4f} (se {seq:.4f})")
    if not gated:
        # Batch means over 50 sequential groups of
        # cycles (successive cycles are correlated,
        # so a fixed tolerance would be dishonest).
        groups = np.array_split(cycles, 50)
        m_cyc, se_cyc = batch_stats(
            np.array([g.mean() for g in groups]))
        check(abs(m_cyc - cyc) <= 4 * se_cyc + 0.01,
              f"DES mean cycle {m_cyc:.4f} vs {cyc} "
              f"(se {se_cyc:.4f})")
        sim_notes.append(f"cycle sim {m_cyc:.3f}"
                         f"+-{se_cyc:.3f} vs {cyc}")
# B: stressed symmetric N=3, rho=0.8, s=0.5.
lam_b = 0.8 / 3
for gated in (False, True):
    formula = (ew_gat(3, lam_b, 0.8, 2.0, 0.5, 0.25)
               if gated else
               ew_exh(3, lam_b, 0.8, 2.0, 0.5, 0.25))
    sums, counts, _ = des([lam_b] * 3, [1.0] * 3,
                          [0.5] * 3, gated,
                          t_rec=600000.0, warm=20000.0,
                          nb=40, seed=4242)
    m, se = batch_stats(sums.sum(axis=1)
                        / counts.sum(axis=1))
    check(abs(m - formula) <= 4 * se + 0.01,
          f"DES stressed gated={gated}: sim {m:.4f} "
          f"vs {formula:.4f} (se {se:.4f})")
    sim_notes.append(f"stressed gated={gated} sim "
                     f"{m:.3f}+-{se:.3f} vs {formula:.3f}")
# C: asymmetric, weighted sum against the law.
asym_means = {}
for gated, formula in ((False, pcl_e), (True, pcl_g)):
    sums, counts, _ = des(lam_a, b_a, s_a, gated,
                          t_rec=800000.0, warm=20000.0,
                          nb=40, seed=777)
    per_q_batch = sums / counts
    weighted_batch = per_q_batch @ rho_a
    m, se = batch_stats(weighted_batch)
    check(abs(m - formula) <= 4 * se + 0.01,
          f"DES asym gated={gated} weighted: sim "
          f"{m:.4f} vs PCL {formula:.4f} (se {se:.4f})")
    asym_means[gated] = per_q_batch.mean(axis=0)
    sim_notes.append(
        f"asym gated={gated} weighted sim {m:.3f}"
        f"+-{se:.3f} vs {formula:.3f}, per-queue "
        + "/".join(f"{v:.2f}" for v in asym_means[gated]))
check(asym_means[True][0] > asym_means[False][0] + 1.0,
      "asym heaviest queue waits much more gated")
check(asym_means[True][2] < asym_means[False][2],
      "asym lightest queue waits less gated "
      "(gate not uniformly worse per queue; "
      "weighted sum still worse)")

# --- expected printed stream, in .m order ------------
exp = [N, LAM, B, B2, S, S2,
       rho_i, rho, N * S, cyc, rho_i * cyc,
       (1 - rho_i) * cyc, rho, 1 - rho, N * LAM,
       1 - rho, 1 / (N * B),
       ew_e, ew_g, ew_g - ew_e,
       100 * (ew_g - ew_e) / ew_e, ew_d,
       ew_e / ew_d, ew_g / ew_d,
       LAM * ew_e, LAM * ew_g, LAM * ew_d,
       ew_e + B, ew_g + B, ew_d + B]
for row in load_rows:
    exp += list(row)
for row in switch_rows:
    exp += list(row)
for row in n_rows:
    exp += list(row)
for row in svc_rows:
    exp += list(row)
for row in swcv_rows:
    exp += list(row)
exp += [3] + list(rho_a) + [rho_a.sum(), sum(s_a),
                            sum(s_a) / (1 - rho_a.sum())]
exp += list(rho_a * sum(s_a) / (1 - rho_a.sum()))
exp += list(uplus)
exp += [pcl_e, pcl_g, pcl_g - pcl_e,
        pcl_e + work_term, pcl_g + work_term]
exp += [TARGET, s_max_e, s_max_g,
        ew_exh(N, LAM, rho, B2, s_max_e, s_max_e ** 2),
        ew_gat(N, LAM, rho, B2, s_max_g, s_max_g ** 2),
        n_max,
        ew_exh(n_max, rho / (n_max * B), rho, B2, S, S2),
        ew_exh(n_max + 1, rho / ((n_max + 1) * B), rho,
               B2, S, S2),
        rho_max_e, rho_max_g,
        rho_max_e / (N * B), rho_max_g / (N * B)]
exp += [1.0, 1.0, 0.0, 0.0,
        rho * ew_e - w_sym_e, rho * ew_g - w_sym_g,
        0.0, 0.0, 0.0, 1.0, 1.0]
check(len(exp) == 209, f"expected stream {len(exp)}")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 209, f"printed {len(v)}, expected 209")
for i, want in enumerate(exp):
    check(close(v[i], want, 1e-6),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (polling: base "
      f"E[W] exhaustive {ew_e:.2f}, gated {ew_g:.2f} "
      f"(+{100*(ew_g-ew_e)/ew_e:.1f}%), dedicated "
      f"M/M/1 {ew_d:.3f} with {N} servers vs 1 "
      f"(ratios {ew_e/ew_d:.1f}x/{ew_g/ew_d:.1f}x), "
      f"cycle {cyc:.1f}; load rho 0.2->0.95 "
      f"exhaustive {load_rows[0][3]:.2f}->"
      f"{load_rows[5][3]:.2f}, s 0->4 "
      f"{switch_rows[0][2]:.2f}->"
      f"{switch_rows[5][2]:.2f}, N 1->20 at fixed "
      f"rho {n_rows[0][3]:.2f}->"
      f"{n_rows[6][3]:.2f}; design target "
      f"{TARGET:.0f}: s<={s_max_e:.3f} exh / "
      f"{s_max_g:.3f} gated, N<={n_max}, "
      f"rho<={rho_max_e:.3f} exh / "
      f"{rho_max_g:.3f} gated; asymmetric PCL "
      f"{pcl_e:.3f} exh / {pcl_g:.3f} gated; DES "
      + "; ".join(sim_notes)
      + "; two mr.run_source runs identical).")
