#!/usr/bin/env python3
"""Independent witness for metric.m (METRIC spare-parts
allocation: 3 repairable items, 1 depot, 3 bases,
budget 300000, minimise total expected backorders
under Sherbrooke's approximation; exact optimum of
that objective against marginal analysis and four
other allocation rules).

Independent routes, deliberately different from the .m
(which computes EBO by the finite sum mu - s +
sum_{x<s} (s-x) P(X=x), enumerates per-item stock
vectors capped at 8 per location keeping the best per
unit count, and greedily adds units by per-item gain):
(1) SciPy route: EBO(mu,s) = mu*P(X>=s) - s*P(X>s)
    via scipy.stats.poisson.sf, fill rates via
    poisson.cdf; every printed number recomputed.
(2) Brute-force exact optimum with the per-location
    cap raised to 12 and ALL stock vectors enumerated
    (not just the best per unit count), Pareto-filtered
    and combined exhaustively; the optimum must be
    unique and equal the .m allocation, proving the
    .m cap of 8 does not bind.
(3) Discrete-event simulation of the real system
    (Poisson failures, exponential base/depot repair
    with unlimited servers, deterministic order-and-
    ship time, FIFO depot queue, one-for-one
    replenishment), 30 replications of 30000 days
    after 3000 warm-up, seeds fixed. This measures
    what METRIC approximates: simulated mean total
    base backorders must exceed the METRIC value
    (the approximation understates pipeline variance)
    but stay within 40% of it, with the policy ranking
    exact < marginal < uniform preserved; simulated
    mean depot backorders must match sum of EBO0
    within 5 standard errors (Palm's theorem makes
    the depot side exact, so this isolates the
    approximation error to the base side).
(4) Structural identities: policy EBO ordering
    exact < marginal < largest-gain < uniform <
    bases-only < depot-only; every policy spends at
    most the budget; budget curve non-increasing;
    bases-only fill rate exceeds the exact fill rate
    despite higher EBO (fill rate and expected
    backorders are different objectives); the exact
    allocation accepts a much larger depot delay on
    item 1 than marginal analysis does.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import heapq
import itertools
import math
import os
import random
import statistics
import sys

from scipy.stats import poisson

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "metric.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


I, J, B = 3, 3, 300000
C = [40000, 15000, 8000]
T0 = [30, 20, 12]
R = [0.3, 0.5, 0.7]
TB = [6, 4, 2]
O = [5, 4, 3]
M = [[0.020, 0.015, 0.010],
     [0.050, 0.040, 0.030],
     [0.120, 0.090, 0.070]]


def ebo(mu, s):
    """E[(X-s)+], X ~ Poisson(mu), SciPy sf identity."""
    if s <= 0:
        return float(mu)
    return mu * poisson.sf(s - 1, mu) - s * poisson.sf(s, mu)


def item_detail(i, sv, m=M, t0=T0):
    m0 = sum(m[i]) * (1 - R[i])
    mu0 = m0 * t0[i]
    ebo0 = ebo(mu0, sv[0])
    delay = ebo0 / m0
    mus, ebos, fills = [], [], []
    for j in range(J):
        mu = m[i][j] * (R[i] * TB[i]
                        + (1 - R[i]) * (O[i] + delay))
        mus.append(mu)
        ebos.append(ebo(mu, sv[j + 1]))
        fills.append(poisson.cdf(sv[j + 1] - 1, mu)
                     if sv[j + 1] >= 1 else 0.0)
    return [m0, mu0, ebo0, delay] + mus + ebos + fills


def item_ebo(i, sv, m=M, t0=T0):
    return sum(item_detail(i, sv, m, t0)[7:10])


def eval_total(S, m=M, t0=T0):
    return sum(item_ebo(i, S[i], m, t0) for i in range(I))


def fill_rate(S, m=M, t0=T0):
    num = den = 0.0
    for i in range(I):
        det = item_detail(i, S[i], m, t0)
        for j in range(J):
            num += m[i][j] * det[10 + j]
            den += m[i][j]
    return num / den


def greedy(budget, mode=1, locmask=(1, 1, 1, 1),
           m=M, t0=T0):
    S = [[0] * 4 for _ in range(I)]
    spent = 0
    while True:
        best = None
        for i in range(I):
            if spent + C[i] > budget:
                continue
            base_i = item_ebo(i, S[i], m, t0)
            for loc in range(4):
                if not locmask[loc]:
                    continue
                S[i][loc] += 1
                gain = base_i - item_ebo(i, S[i], m, t0)
                S[i][loc] -= 1
                key = gain / C[i] if mode == 1 else gain
                if best is None or key > best[0]:
                    best = (key, i, loc)
        if best is None:
            break
        _, i, loc = best
        S[i][loc] += 1
        spent += C[i]
    return S, spent, eval_total(S, m, t0)


def uniform(budget):
    S = [[0] * 4 for _ in range(I)]
    spent = 0
    changed = True
    while changed:
        changed = False
        for i in range(I):
            for loc in range(4):
                if spent + C[i] <= budget:
                    S[i][loc] += 1
                    spent += C[i]
                    changed = True
    return S, spent, eval_total(S)


def exact_bruteforce(budget, cap):
    """All per-item vectors, Pareto filter, exhaustive
    combination. Returns (S, spent, ebo, pareto_sizes,
    n_optima)."""
    frontiers = []
    for i in range(I):
        opts = []
        for sv in itertools.product(range(cap + 1),
                                     repeat=4):
            co = C[i] * sum(sv)
            if co <= budget:
                opts.append((co, item_ebo(i, list(sv)), sv))
        opts.sort(key=lambda t: (t[0], t[1]))
        pareto, best = [], math.inf
        for co, e, sv in opts:
            if e < best - 1e-12:
                pareto.append((co, e, sv))
                best = e
        frontiers.append(pareto)
    best_e, best_combo, n_opt = math.inf, None, 0
    for combo in itertools.product(*frontiers):
        co = sum(x[0] for x in combo)
        if co > budget:
            continue
        e = sum(x[1] for x in combo)
        if e < best_e - 1e-9:
            best_e, best_combo, n_opt = e, combo, 1
        elif e <= best_e + 1e-9:
            n_opt += 1
    S = [list(x[2]) for x in best_combo]
    spent = sum(x[0] for x in best_combo)
    return S, spent, best_e, [len(f) for f in frontiers], n_opt


# --- policies -------------------------------------------
S_exact, sp_exact, e_exact, pareto12, n_opt = \
    exact_bruteforce(B, 12)
check(n_opt == 1, f"exact optimum not unique: {n_opt}")
# Pareto sizes at the .m cap of 8, for the printed check
_, _, _, pareto8, _ = exact_bruteforce(B, 8)
S_greedy, sp_greedy, e_greedy = greedy(B)
S_gain, sp_gain, e_gain = greedy(B, mode=2)
S_unif, sp_unif, e_unif = uniform(B)
S_bases, sp_bases, e_bases = greedy(B, locmask=(0, 1, 1, 1))
S_depot, sp_depot, e_depot = greedy(B, locmask=(1, 0, 0, 0))
policies = [(S_exact, sp_exact, e_exact),
            (S_greedy, sp_greedy, e_greedy),
            (S_gain, sp_gain, e_gain),
            (S_unif, sp_unif, e_unif),
            (S_bases, sp_bases, e_bases),
            (S_depot, sp_depot, e_depot)]
ebo_zero = eval_total([[0] * 4 for _ in range(I)])

curve = []
for budget in range(0, 400001, 50000):
    _, sp, e = greedy(budget)
    curve.append([budget, sp, e])

sens_t0, sens_d = [], []
for scale in (0.5, 1.0, 2.0):
    t0 = [x * scale for x in T0]
    S, sp, e = greedy(B, t0=t0)
    sens_t0.append(([scale, sp, e], S))
for scale in (0.8, 1.0, 1.2):
    m = [[x * scale for x in row] for row in M]
    S, sp, e = greedy(B, m=m)
    sens_d.append(([scale, sp, e], S))

# --- structural identities ------------------------------
ebos = [p[2] for p in policies]
check(ebos == sorted(ebos) and len(set(ebos)) == 6,
      f"policy EBO ordering {ebos}")
check(all(p[1] <= B for p in policies),
      "a policy overspends the budget")
check(all(curve[k + 1][2] <= curve[k][2] + 1e-12
          for k in range(len(curve) - 1)),
      "budget curve not non-increasing")
check(fill_rate(S_bases) > fill_rate(S_exact),
      "bases-only fill rate should exceed exact")
det_exact = [item_detail(i, S_exact[i]) for i in range(I)]
det_greedy = [item_detail(i, S_greedy[i]) for i in range(I)]
check(det_exact[0][3] > 3 * det_greedy[0][3],
      "exact item-1 depot delay should dwarf greedy's")
check(max(max(row) for row in S_exact) <= 2,
      "exact stock above 2 somewhere (cap story)")

# --- discrete-event simulation --------------------------
def simulate(S, seed, horizon=30000, warm=3000):
    rng = random.Random(seed)
    oh = [[S[i][j + 1] for j in range(J)] for i in range(I)]
    bo = [[0] * J for _ in range(I)]
    doh = [S[i][0] for i in range(I)]
    queue = [[] for _ in range(I)]
    ev, seq = [], 0

    def push(t, kind, i, j):
        nonlocal seq
        heapq.heappush(ev, (t, seq, kind, i, j))
        seq += 1

    for i in range(I):
        for j in range(J):
            push(rng.expovariate(M[i][j]), "fail", i, j)
    last, area_bo, area_dq = warm, 0.0, 0.0
    tot_bo = tot_dq = 0
    while ev:
        t, _, kind, i, j = heapq.heappop(ev)
        if t > horizon:
            break
        if t > warm:
            dt = t - max(last, warm)
            area_bo += tot_bo * dt
            area_dq += tot_dq * dt
        last = t
        if kind == "fail":
            push(t + rng.expovariate(M[i][j]), "fail", i, j)
            if oh[i][j] > 0:
                oh[i][j] -= 1
            else:
                bo[i][j] += 1
                tot_bo += 1
            if rng.random() < R[i]:
                push(t + rng.expovariate(1 / TB[i]),
                     "base_rep", i, j)
            else:
                push(t + rng.expovariate(1 / T0[i]),
                     "depot_rep", i, j)
                if doh[i] > 0:
                    doh[i] -= 1
                    push(t + O[i], "ship", i, j)
                else:
                    queue[i].append(j)
                    tot_dq += 1
        elif kind in ("base_rep", "ship"):
            if bo[i][j] > 0:
                bo[i][j] -= 1
                tot_bo -= 1
            else:
                oh[i][j] += 1
        else:  # depot_rep
            if queue[i]:
                jj = queue[i].pop(0)
                tot_dq -= 1
                push(t + O[i], "ship", i, jj)
            else:
                doh[i] += 1
    dt = horizon - max(last, warm)
    area_bo += tot_bo * dt
    area_dq += tot_dq * dt
    span = horizon - warm
    return area_bo / span, area_dq / span


sim = {}
for name, S, approx in (("exact", S_exact, e_exact),
                        ("greedy", S_greedy, e_greedy),
                        ("uniform", S_unif, e_unif)):
    vals = [simulate(S, 2026 + k) for k in range(30)]
    bo_vals = [v[0] for v in vals]
    mean_bo = statistics.mean(bo_vals)
    se_bo = statistics.stdev(bo_vals) / math.sqrt(30)
    sim[name] = (mean_bo, se_bo,
                 statistics.mean(v[1] for v in vals))
    check(mean_bo > approx,
          f"sim {name} backorders {mean_bo:.4f} should "
          f"exceed METRIC {approx:.4f}")
    check(mean_bo < 1.4 * approx,
          f"sim {name} backorders {mean_bo:.4f} more "
          f"than 40% above METRIC {approx:.4f}")
check(sim["exact"][0] < sim["greedy"][0]
      < sim["uniform"][0],
      "simulation ranking exact<greedy<uniform broken")
ebo0_sum = sum(det_exact[i][2] for i in range(I))
dq_vals = [simulate(S_exact, 2026 + k)[1] for k in range(30)]
se_dq = statistics.stdev(dq_vals) / math.sqrt(30)
check(abs(statistics.mean(dq_vals) - ebo0_sum) < 5 * se_dq,
      f"sim depot backorders {statistics.mean(dq_vals):.4f}"
      f" vs Palm EBO0 sum {ebo0_sum:.4f} (5se {5*se_dq:.4f})")

# --- expected printed stream ----------------------------
def flat(mat):
    return [float(v) for row in mat for v in row]


chk_ebo = max(abs(ebo(2.3, 4) - sum(
                  (x - 4) * poisson.pmf(x, 2.3)
                  for x in range(5, 81))),
              abs(ebo(0.945, 1) - sum(
                  (x - 1) * poisson.pmf(x, 0.945)
                  for x in range(2, 81))))
chk_curve = max(curve[k + 1][2] - curve[k][2]
                for k in range(len(curve) - 1))

expected = ([I, J, B] + C + T0 + R + TB + O + flat(M)
            + [ebo_zero])
for S, sp, e in policies:
    expected += [sp, e, fill_rate(S)] + flat(S)
for det in det_exact + det_greedy:
    expected += det
expected += flat(curve)
for row, S in sens_t0 + sens_d:
    expected += row + flat(S)
expected += [chk_ebo, e_greedy - e_exact] + pareto8 + [
    max(max(row) for row in S_exact), chk_curve,
    fill_rate(S_exact) - fill_rate(S_greedy)]

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (g, w) in enumerate(zip(v, expected)):
    check(close(g, w), f"printed[{idx}] {g} != {w}")

print(f"METRIC: I={I} J={J} B={B} zero-stock EBO "
      f"{ebo_zero:.4f}; exact {e_exact:.5f} (spent "
      f"{sp_exact}, fill {fill_rate(S_exact):.4f}) vs "
      f"marginal {e_greedy:.5f} vs largest-gain "
      f"{e_gain:.5f} vs uniform {e_unif:.5f} vs "
      f"bases-only {e_bases:.5f} vs depot-only "
      f"{e_depot:.5f}; exact alloc {S_exact}; greedy "
      f"alloc {S_greedy}; sim backorders exact "
      f"{sim['exact'][0]:.4f} greedy {sim['greedy'][0]:.4f} "
      f"uniform {sim['uniform'][0]:.4f} (METRIC "
      f"understates by "
      f"{100*(sim['exact'][0]/e_exact-1):.0f}%/"
      f"{100*(sim['greedy'][0]/e_greedy-1):.0f}%/"
      f"{100*(sim['uniform'][0]/e_unif-1):.0f}%); "
      f"Pareto sizes cap8 {pareto8} cap12 {pareto12}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
