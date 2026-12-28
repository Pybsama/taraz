#!/usr/bin/env python3
"""Independent witness for bulk.m
(bulk service M/M^B/1 with a threshold
dispatch rule: batch oven capacity B = 8,
Poisson arrivals lam = 2/hr, cycle
Exp(mu = 1) independent of load, start
when the queue reaches K loading
min(q, B); holding 1 per job-hour in
queue, run cost 5 per cycle.  After
Bailey 1954 for bulk service and Yadin
and Naor 1963 for the threshold rule).

Four routes.  (1) The printed stream is
rebuilt with a separately written CTMC:
batch-major state ordering, sparse
generator solved by scipy.sparse, and a
larger queue truncation than the script
in every stable case, so agreement also
certifies the script's truncation.
(2) Discrete-event simulation of the oven
(seeded, batch-means standard errors) for
K = 1, 5, 8 at the base rate, fill-the-
oven at lam = 0.5, and the load-dependent
oven at K = 4, 5: mean queue, cycles/hr
and mean queue wait, none of which uses
the CTMC.  A further simulation at
lam = 6 with load-dependent cycles
measures the queue growth slope directly.
(3) Closed anchors and conservation:
B = 1 is M/M/1 with E[q] = rho^2/(1-rho);
K = B forces mean batch B, cycles lam/B
and P busy lam/(B*mu); cycles times mean
batch equals lam on every base row;
light-traffic fill-the-oven wait tends to
(K-1)/(2*lam); stability limits B*mu and
B*mu/(1+delta*(B-1)).  (4) Policy
certificates: the run-cost staircase is
recomputed as the lower envelope of the
eight cost lines and K* is checked just
below and above every breakpoint; the
arrival break-evens are bracketed by sign
checks; dispatch-immediately loses 45.0%
and fill-the-oven 15.0% at base, K = 1 is
not even the free-cycle waiting optimum,
and under load-dependent cycles the
forecast is 30% low on E[q] while the
policy regret is under 0.01.

Run from the repository root:
  python3 samples/ie-course/bulk_witness.py
"""

import math
import random
import sys
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse import linalg as spla

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "bulk.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


LAM, MU, B, H, CRUN, CAP, DELTA = \
    2.0, 1.0, 8, 1.0, 5.0, 0.15, 0.1


def solve(lam, Bv, K, Q, delta=0.0):
    """Steady state, batch-major ordering:
    state (b, q), b = 0 idle (q < K only),
    b = 1..Bv batch in oven, q waiting.
    Returns Eq, Pbusy, mean batch per
    cycle, P full cycle, cycles/hr, tail."""
    # index map
    idx = {}
    states = []
    for q in range(K):
        idx[(0, q)] = len(states)
        states.append((0, q))
    for b in range(1, Bv + 1):
        for q in range(Q + 1):
            idx[(b, q)] = len(states)
            states.append((b, q))
    N = len(states)
    rows, cols, vals = [], [], []

    def add(i, j, r):
        rows.append(i)
        cols.append(j)
        vals.append(r)

    for (b, q), i in idx.items():
        out = 0.0
        if b == 0:
            if q + 1 >= K:
                nb = min(q + 1, Bv)
                add(i, idx[(nb, q + 1 - nb)], lam)
            else:
                add(i, idx[(0, q + 1)], lam)
            out += lam
        else:
            if q < Q:
                add(i, idx[(b, q + 1)], lam)
                out += lam
            rate = MU / (1 + delta * (b - 1))
            if q >= K:
                nb = min(q, Bv)
                add(i, idx[(nb, q - nb)], rate)
            else:
                add(i, idx[(0, q)], rate)
            out += rate
        add(i, i, -out)
    G = sparse.csr_matrix((vals, (rows, cols)),
                          shape=(N, N))
    A = G.T.tolil()
    A[-1, :] = np.ones(N)
    rhs = np.zeros(N)
    rhs[-1] = 1.0
    pi = spla.spsolve(A.tocsc(), rhs)
    Eq = Pbusy = cyc = thr = full = tail = 0.0
    for (b, q), i in idx.items():
        p = pi[i]
        Eq += p * q
        if b > 0:
            rate = MU / (1 + delta * (b - 1))
            Pbusy += p
            cyc += p * rate
            thr += p * rate * b
            if b == Bv:
                full += p * rate
            if q == Q:
                tail += p
    return (Eq, Pbusy, thr / cyc, full / cyc,
            cyc, tail)


def cost_of(r, c=CRUN):
    return H * r[0] + c * r[4]


# --- rebuild the printed stream ---
exp = [LAM, MU, B, H, CRUN, CAP, DELTA]
base = [solve(LAM, B, K, 120) for K in range(1, 9)]
Eq = [r[0] for r in base]
Cyc = [r[4] for r in base]
Cost = [cost_of(r) for r in base]
Kstar = int(np.argmin(Cost)) + 1
Keqmin = int(np.argmin(Eq)) + 1
for K, r in enumerate(base, 1):
    exp += [K, r[0], r[0] / LAM, r[1], r[2],
            r[3], r[4], Cost[K - 1],
            Cost[K - 1] - Cost[Kstar - 1],
            100 * (Cost[K - 1] - Cost[Kstar - 1])
            / Cost[Kstar - 1]]
rs = base[Kstar - 1]
exp += [Kstar, Cost[Kstar - 1], Cost[0],
        Cost[0] - Cost[Kstar - 1],
        100 * (Cost[0] - Cost[Kstar - 1])
        / Cost[Kstar - 1],
        Cost[7], Cost[7] - Cost[Kstar - 1],
        100 * (Cost[7] - Cost[Kstar - 1])
        / Cost[Kstar - 1],
        rs[0], rs[0] / LAM, rs[2], rs[4], rs[1],
        Keqmin, Eq[Keqmin - 1], Eq[0] / LAM,
        Eq[7] / LAM, rs[0] + LAM / MU,
        rs[0] / LAM + 1 / MU]

check(Kstar == 5 and Keqmin == 2,
      f"Kstar {Kstar} Keqmin {Keqmin}")
check(close(Cost[Kstar - 1], 4.2098, 1e-4)
      and close(Cost[0], 6.1046, 1e-4)
      and close(Cost[7], 4.8418, 1e-4),
      f"base costs {Cost}")
# conservation and K = B anchors
for K, r in enumerate(base, 1):
    check(close(r[4] * r[2], LAM, 1e-9),
          f"throughput K={K}: {r[4] * r[2]}")
    check(close(r[1], r[4] / MU, 1e-9),
          f"Pbusy=cycles/mu K={K}")
check(close(base[7][2], B, 1e-9)
      and close(base[7][4], LAM / B, 1e-9)
      and close(base[7][1], LAM / (B * MU), 1e-9)
      and close(base[7][3], 1.0, 1e-9),
      f"K=B anchors {base[7]}")
check(Eq[1] < Eq[0],
      "K=2 beats K=1 on waiting alone")
# truncation insensitivity of the script Q
r70 = solve(LAM, B, 5, 70)
check(abs(r70[0] - base[4][0]) < 1e-8,
      f"Q=70 vs 120 Eq {r70[0]} {base[4][0]}")


def best_k(c):
    return int(np.argmin([Eq[k] + c * Cyc[k]
                          for k in range(8)])) + 1


for c in [0, 1, 2, 5, 10, 20, 40]:
    bk = best_k(c)
    exp += [c, bk, Eq[bk - 1] + c * Cyc[bk - 1],
            Eq[0] + c * Cyc[0],
            Eq[7] + c * Cyc[7]]
check([best_k(c) for c in [0, 1, 2, 5, 10, 20, 40]]
      == [2, 3, 3, 5, 6, 8, 8],
      "run-cost staircase K*")

# envelope breakpoints from the cost lines
cand = []
for i in range(8):
    for j in range(i + 1, 8):
        if Cyc[i] != Cyc[j]:
            cc = (Eq[j] - Eq[i]) / (Cyc[i] - Cyc[j])
            if cc > 0:
                cand.append(cc)
cand.sort()
breaks = []
prev = best_k(0.0)
for i, cc in enumerate(cand):
    sample = (cc + cand[i + 1]) / 2 \
        if i + 1 < len(cand) else cc + 1
    k_now = best_k(sample)
    if k_now != prev:
        breaks.append((cc, prev, k_now))
        prev = k_now
check(len(breaks) == 6, f"breaks {breaks}")
for cc, kf, kt in breaks:
    exp += [cc, kf, kt]
    check(best_k(cc - 1e-7) == kf
          and best_k(cc + 1e-7) == kt,
          f"breakpoint {cc} {kf}->{kt}")
    check(close(Eq[kf - 1] + cc * Cyc[kf - 1],
                Eq[kt - 1] + cc * Cyc[kt - 1], 1e-9),
          f"lines equal at {cc}")
check(all(breaks[i][2] == breaks[i][1] + 1
          for i in range(6)),
      "staircase climbs one K at a time")

# arrival break-evens, own bisection
lo, hi = 1.0, 2.0
for _ in range(60):
    mid = (lo + hi) / 2
    if solve(mid, B, 1, 80)[0] \
            < solve(mid, B, 2, 80)[0]:
        lo = mid
    else:
        hi = mid
lam_star0 = (lo + hi) / 2
exp += [lam_star0, solve(lam_star0, B, 1, 80)[0]]
check(1.31 < lam_star0 < 1.32,
      f"lamStar0 {lam_star0}")
check(solve(lam_star0 - 0.01, B, 1, 80)[0]
      < solve(lam_star0 - 0.01, B, 2, 80)[0]
      and solve(lam_star0 + 0.01, B, 1, 80)[0]
      > solve(lam_star0 + 0.01, B, 2, 80)[0],
      "lamStar0 sign bracket")

lo, hi = 0.05, 0.5
for _ in range(60):
    mid = (lo + hi) / 2
    cs = [cost_of(solve(mid, B, K, 60))
          for K in range(1, 9)]
    if cs[0] < min(cs[1:]):
        lo = mid
    else:
        hi = mid
lam_star5 = (lo + hi) / 2
exp += [lam_star5,
        cost_of(solve(lam_star5, B, 1, 60))]
check(0.19 < lam_star5 < 0.21,
      f"lamStar5 {lam_star5}")
check(close(exp[-1], 1.0, 1e-6),
      f"cost at lamStar5 {exp[-1]}")

# arrival sweep
lam_rows = {}
for la, Q in [(0.5, 120), (1, 120), (2, 120),
              (3, 140), (4, 160), (5, 190)]:
    rr = [solve(la, B, K, Q) for K in range(1, 9)]
    cs = [cost_of(r) for r in rr]
    bk = int(np.argmin(cs)) + 1
    lam_rows[la] = (rr, cs, bk)
    exp += [la, bk, cs[bk - 1], cs[0], cs[7],
            rr[bk - 1][0], rr[bk - 1][0] / la]
check([lam_rows[la][2]
       for la in [0.5, 1, 2, 3, 4, 5]]
      == [2, 3, 5, 6, 8, 8],
      "arrival sweep K*")
rr05, cs05, _ = lam_rows[0.5]
check(cs05[7] > 2 * cs05[1],
      f"fill-oven collapse lam=.5 {cs05[7]} "
      f"vs {cs05[1]}")
check(close(rr05[7][0] / 0.5, 7.0, 1e-3),
      f"light-traffic wait {rr05[7][0] / 0.5}")

# capacity sweep
b_totals = {}
for Bv in [3, 4, 5, 6, 8, 12]:
    rr = [solve(LAM, Bv, K, 160)
          for K in range(1, Bv + 1)]
    cs = [cost_of(r) for r in rr]
    bk = int(np.argmin(cs)) + 1
    tot = cs[bk - 1] + CAP * Bv
    b_totals[Bv] = tot
    exp += [Bv, bk, rr[bk - 1][0], rr[bk - 1][4],
            cs[bk - 1], tot]
check(min(b_totals, key=b_totals.get) == 5,
      f"capacity optimum {b_totals}")
check(LAM >= 2 * MU, "B<=2 cannot carry lam=2")

# anchors and naive readings
rmm1 = solve(0.5, 1, 1, 100)
naive_wq = LAM / (B * MU * (B * MU - LAM))
rlight = solve(0.5, B, 8, 120)
exp += [rmm1[0], 0.5 ** 2 / (1 - 0.5), naive_wq,
        rs[0] / LAM, (rs[0] / LAM) / naive_wq,
        LAM / B, Cyc[0], Cyc[0] / (LAM / B),
        rlight[0] / 0.5, 7 / (2 * 0.5), B * MU,
        B * MU / (1 + DELTA * (B - 1))]
check(close(rmm1[0], 0.5, 1e-9),
      f"M/M/1 anchor {rmm1[0]}")
check((rs[0] / LAM) / naive_wq > 25,
      "fast-server guess 25x low")
check(Cyc[0] / (LAM / B) > 3.4,
      "fluid cycles guess 3.4x low")

# load-dependent cycles
ld = [solve(LAM, B, K, 120, DELTA)
      for K in range(1, 9)]
ld_cost = [cost_of(r) for r in ld]
for K, r in enumerate(ld, 1):
    exp += [K, r[0], r[4], ld_cost[K - 1]]
k_ld = int(np.argmin(ld_cost)) + 1
ru60 = solve(6, B, 8, 60, DELTA)
ru120 = solve(6, B, 8, 120, DELTA)
growth = 6 - B * MU / (1 + DELTA * (B - 1))
exp += [k_ld, ld_cost[k_ld - 1],
        ld_cost[Kstar - 1],
        ld_cost[Kstar - 1] - ld_cost[k_ld - 1],
        rs[0], ld[Kstar - 1][0],
        ld[Kstar - 1][0] / rs[0],
        Cost[Kstar - 1], ld_cost[Kstar - 1],
        ru60[0], ru120[0], ru120[5], growth]
check(k_ld == 4, f"KstarLD {k_ld}")
check(ld[Kstar - 1][0] / rs[0] > 1.29,
      "forecast E[q] 30% low under load-dep")
check(ld_cost[Kstar - 1] - ld_cost[k_ld - 1] < 0.01,
      "policy regret under load-dep < 0.01")
check(ru120[0] > 2 * ru60[0] and ru120[5] > 0.2,
      f"unstable truncation growth {ru60[0]} "
      f"{ru120[0]} tail {ru120[5]}")
check(close(growth, 6 - 8 / 1.7, 1e-12),
      f"growth rate {growth}")

exp += [1, 1, 1, 1, 1, 1, 1, 1]
check(len(exp) == 306, f"stream length {len(exp)}")

# --- discrete-event simulation ---
def simulate(lam, K, delta, T, seed,
             record_waits=True):
    rng = random.Random(seed)
    t = 0.0
    q = 0
    busy = False
    batch = 0
    next_arr = rng.expovariate(lam)
    next_dep = math.inf
    warm = 0.1 * T
    area = 0.0
    cycles = 0
    waits = []
    queue_times = []
    head = 0
    # batch-means areas: 20 time batches
    nb = 20
    batch_area = [0.0] * nb
    batch_len = (T - warm) / nb
    q_mid = None
    while t < T:
        if next_arr <= next_dep:
            nt, is_arr = next_arr, True
        else:
            nt, is_arr = next_dep, False
        if nt > T:
            nt = T
            is_arr = None
        # accumulate queue area over [t, nt]
        seg_lo = max(t, warm)
        if nt > seg_lo:
            area += q * (nt - seg_lo)
            # split into batches (approx by
            # midpoint batch; segments short)
            bi = int((seg_lo - warm) / batch_len)
            if bi >= nb:
                bi = nb - 1
            batch_area[bi] += q * (nt - seg_lo)
        t = nt
        if q_mid is None and t >= T / 2:
            q_mid = q
        if is_arr is None:
            break
        if is_arr:
            q += 1
            if record_waits:
                queue_times.append(t)
            next_arr = t + rng.expovariate(lam)
            if not busy and q >= K:
                batch = min(q, B)
                if record_waits:
                    for _ in range(batch):
                        waits.append(
                            t - queue_times[head])
                        head += 1
                q -= batch
                busy = True
                rate = MU / (1 + delta
                             * (batch - 1))
                next_dep = t + rng.expovariate(rate)
        else:
            busy = False
            if t >= warm:
                cycles += 1
            next_dep = math.inf
            if q >= K:
                batch = min(q, B)
                if record_waits:
                    for _ in range(batch):
                        waits.append(
                            t - queue_times[head])
                        head += 1
                q -= batch
                busy = True
                rate = MU / (1 + delta
                             * (batch - 1))
                next_dep = t + rng.expovariate(rate)
    span = T - warm
    eq_sim = area / span
    means = [a / batch_len for a in batch_area]
    m = sum(means) / nb
    se = math.sqrt(sum((x - m) ** 2
                       for x in means)
                   / (nb - 1) / nb)
    wq_sim = (sum(waits) / len(waits)
              if waits else float("nan"))
    return eq_sim, se, cycles / span, wq_sim, \
        q, q_mid


sims = {}
for name, lam, K, delta, T, seed, exact in [
        ("base K1", LAM, 1, 0.0, 200000, 7361,
         base[0]),
        ("base K5", LAM, 5, 0.0, 200000, 7362,
         base[4]),
        ("base K8", LAM, 8, 0.0, 200000, 7363,
         base[7]),
        ("fill lam.5", 0.5, 8, 0.0, 200000, 7364,
         rr05[7]),
        ("loaddep K5", LAM, 5, DELTA, 200000,
         7365, ld[4]),
        ("loaddep K4", LAM, 4, DELTA, 200000,
         7366, ld[3])]:
    eq_s, se, cyc_s, wq_s, _, _ = simulate(
        lam, K, delta, T, seed)
    sims[name] = (eq_s, se, cyc_s, wq_s)
    check(abs(eq_s - exact[0])
          < max(4 * se, 0.02 * exact[0]),
          f"DES {name} Eq {eq_s:.4f} +- {se:.4f} "
          f"vs exact {exact[0]:.4f}")
    check(abs(cyc_s - exact[4])
          < 0.015 * exact[4],
          f"DES {name} cycles {cyc_s:.4f} vs "
          f"{exact[4]:.4f}")
    check(abs(wq_s - exact[0] / lam)
          < 0.03 * exact[0] / lam,
          f"DES {name} Wq {wq_s:.4f} vs "
          f"{exact[0] / lam:.4f}")

# unstable load-dependent oven: slope
_, _, _, _, q_end, q_mid = simulate(
    6.0, 8, DELTA, 4000, 7367,
    record_waits=False)
slope = (q_end - q_mid) / 2000
check(abs(slope - growth) < 0.15,
      f"DES unstable slope {slope:.3f} vs "
      f"{growth:.3f}")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == 306,
      f"printed {len(vals)}, expected 306")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness "
          f"{want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (bulk: lam 2 mu 1 "
      f"B 8 c 5, K* {Kstar} cost "
      f"{Cost[Kstar - 1]:.4f} Eq {rs[0]:.4f} "
      f"Wq {rs[0] / LAM:.4f} batch {rs[2]:.3f} "
      f"cycles {rs[4]:.4f}; K1 cost {Cost[0]:.4f} "
      f"loss {100 * (Cost[0] - Cost[4]) / Cost[4]:.1f}%, "
      f"K8 cost {Cost[7]:.4f} loss "
      f"{100 * (Cost[7] - Cost[4]) / Cost[4]:.1f}%, "
      f"free-cycle Eq min at K {Keqmin}; "
      f"staircase breaks "
      f"{[round(b[0], 4) for b in breaks]}; "
      f"lam break-evens {lam_star0:.4f} (c=0) "
      f"{lam_star5:.4f} (c=5); capacity best "
      f"B 5 total {b_totals[5]:.4f}; naive "
      f"fast-server {(rs[0] / LAM) / naive_wq:.1f}x "
      f"low, fluid cycles {Cyc[0] / (LAM / B):.2f}x "
      f"low; load-dep K* {k_ld}, Eq forecast "
      f"{rs[0]:.4f} vs actual {ld[4][0]:.4f}, "
      f"regret {ld_cost[4] - ld_cost[3]:.4f}, "
      f"lam max {B * MU / (1 + DELTA * 7):.4f}, "
      f"unstable Eq Q60 {ru60[0]:.2f} Q120 "
      f"{ru120[0]:.2f}, DES slope {slope:.3f} vs "
      f"{growth:.3f}; DES Eq base K5 "
      f"{sims['base K5'][0]:.4f} vs {rs[0]:.4f}; "
      f"two mr.run_source runs identical).")
