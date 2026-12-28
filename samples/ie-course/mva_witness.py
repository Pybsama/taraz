#!/usr/bin/env python3
"""Independent witness for mva.m (closed queueing
network, Mean Value Analysis: 3 single-server
load-independent stations + 1 delay station,
population sweep N = 1..40, asymptotic/balanced-job
bounds, profit-optimal population, bottleneck
upgrade what-if).

The data are parsed out of mva.m and cross-checked
against the constants below.  Every printed number
is then recomputed by a route independent of the
.m script's MVA recursion: exact Gordon-Newell
normalisation-constant convolution (Buzen's
algorithm).  Station i contributes the factor
f_i(k) = D_i^k (single server) or D_i^k/k! (delay
station) for k jobs present; G(N) is the convolution
of the four factor sequences, throughput is
X(N) = G(N-1)/G(N) (reference station 1 has visit
ratio 1), and each mean queue length L_i(N) comes
from the exact marginal distribution
P_i(k) = f_i(k)*G_{-i}(N-k)/G(N), with G_{-i} the
convolution of the other three stations.  Residence
times follow as R_i(N) = L_i(N)/X(N).  No MVA
recursion and no arrival theorem are used anywhere
in the recomputation, including for the upgraded
network, which is re-convolved from scratch.

Extra certificates: visit ratios satisfy V = V*P
with V(1) = 1; the delay station holds the largest
demand yet is not the bottleneck; X(N) is strictly
increasing and concave, stays below Xmax = 1/Db and
inside the printed lower/upper bounds at every N;
sum_i L_i(N) = N and sum_i R_i(N) = N/X(N) at every
N; the upper bounds cross exactly at the knee; the
profit optimum is interior with a marginal sign
change and concave profit; the upgrade keeps the
same bottleneck and nets a positive gain.

Finally a seeded discrete-event simulation of the
closed network at the optimal population (fixed
population, exponential service per visit,
probabilistic routing, infinite-server delay)
estimates throughput and per-station mean numbers
by batch means; the Buzen values must lie within
max(4 batch-means standard errors, 5% relative).

The .m script is run through Taraz (mr.run_source);
every printed number is compared to 1e-6 relative
(the script prints %.10g).  Each comparison and
each extra certificate counts as one check.
"""
import heapq
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

P = [[0, 0.8, 0.2, 0], [0, 0, 1, 0],
     [0, 0, 0, 1], [1, 0, 0, 0]]
S = [0.12, 0.20, 0.09, 0.45]
IS_DELAY = [0, 0, 0, 1]
PVAL = 80.0
H = 12.0
CU = 30.0
UP_FACTOR = 0.8
NMAX = 40
NST = 4

CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    assert cond, msg


def close(got, want, msg, tol=1e-6):
    check(abs(got - want) <= tol * max(1.0, abs(want)),
          f"{msg}: {got} vs {want}")


def parse_vec(source, name):
    m = re.search(rf"^{name} = \[([^\]]*)\];", source,
                  re.M)
    assert m, f"{name} not found in mva.m"
    return [float(v) for v in
            m.group(1).replace(";", " ")
            .replace("...", " ").split()]


def parse_scalar(source, name):
    m = re.search(rf"^{name} = ([0-9.]+);", source, re.M)
    assert m, f"{name} not found in mva.m"
    return float(m.group(1))


def buzen(demand, nmax):
    """Exact Gordon-Newell convolution.

    Returns X[1..nmax], L[n][i], R[n][i] (1-indexed by
    population in dicts keyed by N).  Throughput
    X(N) = G(N-1)/G(N); L_i(N) from the exact
    marginal distribution; R_i(N) = L_i(N)/X(N)."""
    factors = []
    for i in range(NST):
        f = np.empty(nmax + 1)
        for k in range(nmax + 1):
            f[k] = demand[i] ** k
            if IS_DELAY[i]:
                f[k] /= math.factorial(k)
        factors.append(f)

    def convolve(idxs):
        g = np.zeros(nmax + 1)
        g[0] = 1.0
        for i in idxs:
            g = np.convolve(g, factors[i])[:nmax + 1]
        return g

    g_all = convolve(range(NST))
    g_excl = [convolve([j for j in range(NST) if j != i])
              for i in range(NST)]
    xs, ls, rs = {}, {}, {}
    for n in range(1, nmax + 1):
        x = g_all[n - 1] / g_all[n]
        xs[n] = x
        ell = np.empty(NST)
        for i in range(NST):
            ks = np.arange(n + 1)
            probs = (factors[i][:n + 1]
                     * g_excl[i][n::-1] / g_all[n])
            ell[i] = float(ks @ probs)
        ls[n] = ell
        rs[n] = ell / x
    return xs, ls, rs


def simulate(n_pop, seed=20261225, warmup=2000.0,
             horizon=40000.0, batches=20):
    """Seeded DES of the closed network at fixed
    population n_pop.  Returns batch-means estimates
    (mean, SE) of throughput (delay-station departures
    per hour = completed cycles) and of the mean
    number at each station."""
    rng = np.random.default_rng(seed)
    p = np.array(P, float)
    cum = np.cumsum(p, axis=1)
    n_in = np.zeros(NST, dtype=int)
    busy = np.zeros(NST, dtype=int)   # queueing stations
    events = []                       # (time, seq, station)
    seq = 0

    def push(t, st):
        nonlocal seq
        heapq.heappush(events, (t, seq, st))
        seq += 1

    def arrive(t, i):
        n_in[i] += 1
        if IS_DELAY[i]:
            push(t + rng.exponential(S[i]), i)
        elif busy[i] < 1:
            busy[i] = 1
            push(t + rng.exponential(S[i]), i)

    # All pallets start at the delay station; the
    # warmup discards the transient.
    for _ in range(n_pop):
        arrive(0.0, 3)
    batch_len = horizon / batches
    area = np.zeros((batches, NST))
    cycles = np.zeros(batches)
    t_prev = 0.0

    def advance(t):
        nonlocal t_prev
        while t_prev < t:
            if t_prev < warmup:
                nxt = min(t, warmup)
            else:
                b = int((t_prev - warmup) / batch_len)
                nxt = min(t, warmup + (b + 1) * batch_len)
                area[b] += n_in * (nxt - t_prev)
            t_prev = nxt

    t_end = warmup + horizon
    while events:
        t, _, i = heapq.heappop(events)
        if t > t_end:
            break
        advance(t)
        n_in[i] -= 1
        if IS_DELAY[i]:
            if t >= warmup:
                b = int((t - warmup) / batch_len)
                if b < batches:
                    cycles[b] += 1
        else:
            busy[i] = 0
            if n_in[i] > 0:           # start queued job
                busy[i] = 1
                push(t + rng.exponential(S[i]), i)
        u = rng.random()
        j = int(np.searchsorted(cum[i], u))
        arrive(t, j)
    advance(t_end)
    check(int(n_in.sum()) == n_pop,
          "DES population not conserved")
    per_batch = area / batch_len
    means = per_batch.mean(axis=0)
    ses = per_batch.std(axis=0, ddof=1) / math.sqrt(batches)
    rate = cycles / batch_len
    return (rate.mean(),
            rate.std(ddof=1) / math.sqrt(batches),
            means, ses)


def main():
    with open(os.path.join(HERE, "mva.m")) as fh:
        source = fh.read()
    check(parse_vec(source, "P") ==
          [float(v) for row in P for v in row], "P")
    check(parse_vec(source, "S") == S, "S")
    check(parse_vec(source, "isDelay") ==
          [float(v) for v in IS_DELAY], "isDelay")
    check(parse_scalar(source, "pval") == PVAL, "pval")
    check(parse_scalar(source, "h") == H, "h")
    check(parse_scalar(source, "cu") == CU, "cu")
    check(parse_scalar(source, "upFactor") == UP_FACTOR,
          "upFactor")
    check(parse_scalar(source, "Nmax") == NMAX, "Nmax")
    check(sum(IS_DELAY) == 1, "exactly one delay station")

    # Visit ratios: V = V*P, V(1) = 1, solved directly.
    p = np.array(P, float)
    a = np.eye(NST) - p.T
    a[0, :] = [1, 0, 0, 0]
    v = np.linalg.solve(a, [1.0, 0, 0, 0])
    check(np.abs(v @ p - v).max() < 1e-12,
          f"V != V*P: {v @ p - v}")
    close(v[0], 1.0, "V(1) != 1", tol=1e-12)
    demand = v * np.array(S)
    sum_d = demand.sum()
    queueing = [i for i in range(NST) if not IS_DELAY[i]]
    bottleneck = max(queueing, key=lambda i: demand[i])
    d_b = demand[bottleneck]
    check(all(demand[i] < d_b for i in queueing
              if i != bottleneck),
          "bottleneck demand not unique")
    check(demand[3] > d_b,
          "delay demand should exceed Db (trap check)")
    x_max = 1.0 / d_b
    n_star = sum_d / d_b
    knee = math.ceil(n_star)

    xs, ls, rs = buzen(demand, NMAX)
    profit = {n: PVAL * xs[n] - H * n
              for n in range(1, NMAX + 1)}
    n_opt = max(profit, key=profit.get)

    expected = [*[float(x) for row in P for x in row],
                *S, *[float(x) for x in IS_DELAY],
                PVAL, H, CU, UP_FACTOR, float(NMAX),
                *v, *demand, sum_d, d_b, bottleneck + 1,
                x_max, n_star, float(knee)]
    for n in range(1, NMAX + 1):
        x_lo = n / (sum_d + (n - 1) * d_b)
        x_hi = min(n / sum_d, x_max)
        expected += [float(n), xs[n], rs[n].sum(),
                     *rs[n], *ls[n], xs[n] * d_b,
                     x_lo, x_hi, profit[n]]
        # Certificates at every population.
        check(x_lo <= xs[n] <= x_hi,
              f"X({n}) outside bounds")
        check(xs[n] < x_max, f"X({n}) >= Xmax")
        close(ls[n].sum(), float(n), f"sum L != N at {n}",
              tol=1e-9)
        close(rs[n].sum(), n / xs[n],
              f"sum R != N/X at {n}", tol=1e-9)
        close(rs[n][3], demand[3],
              f"delay residence != D4 at {n}", tol=1e-9)
        check(xs[n] * d_b < 1, f"Ub >= 1 at {n}")
        if n > 1:
            check(xs[n] > xs[n - 1],
                  f"X not increasing at {n}")
        if n > 2:
            check(xs[n] - xs[n - 1]
                  < xs[n - 1] - xs[n - 2],
                  f"X not concave at {n}")
    # Knee: upper bounds cross between knee-1 and knee.
    check((knee - 1) / sum_d < x_max <= knee / sum_d,
          "upper bounds do not cross at the knee")
    check(1 < knee < n_opt < NMAX,
          f"knee/optimum ordering: {knee}, {n_opt}")
    # Optimum: interior, marginal sign change, concave.
    check(profit[n_opt] - profit[n_opt - 1] > 0,
          "marginal profit into optimum not positive")
    check(profit[n_opt + 1] - profit[n_opt] < 0,
          "marginal profit past optimum not negative")
    for n in range(2, NMAX):
        check(profit[n + 1] - profit[n]
              < profit[n] - profit[n - 1],
              f"profit not concave at {n}")

    expected += [xs[knee], rs[knee].sum(),
                 ls[knee][bottleneck], xs[knee] * d_b,
                 profit[knee],
                 float(n_opt), xs[n_opt], rs[n_opt].sum(),
                 profit[n_opt], ls[n_opt][bottleneck],
                 xs[n_opt] * d_b,
                 profit[n_opt] - profit[n_opt - 1],
                 profit[n_opt + 1] - profit[n_opt],
                 xs[NMAX], xs[NMAX] / x_max,
                 rs[NMAX].sum(), ls[NMAX][bottleneck],
                 profit[NMAX]]

    # Upgrade: re-convolve the modified network.
    demand_up = demand.copy()
    demand_up[bottleneck] *= UP_FACTOR
    check(max(queueing, key=lambda i: demand_up[i])
          == bottleneck,
          "upgrade moves the bottleneck")
    xs_up, ls_up, rs_up = buzen(demand_up, n_opt)
    gross_up = PVAL * xs_up[n_opt] - H * n_opt
    check(gross_up - CU - profit[n_opt] > 0,
          "upgrade net gain not positive")
    expected += [demand_up[bottleneck], xs_up[n_opt],
                 rs_up[n_opt].sum(), gross_up,
                 gross_up - CU,
                 gross_up - CU - profit[n_opt]]

    printed = [float(x) for x in run_source(source).output]
    check(len(printed) == len(expected),
          f"printed {len(printed)} values, "
          f"expected {len(expected)}")
    for idx, (got, want) in enumerate(zip(printed,
                                          expected)):
        close(got, want, f"printed value {idx}")

    # Discrete-event simulation at the optimal N.
    sim_x, sim_x_se, sim_l, sim_l_se = simulate(n_opt)
    tol_x = max(4 * sim_x_se, 0.05 * xs[n_opt])
    check(abs(sim_x - xs[n_opt]) <= tol_x,
          f"DES X {sim_x:.4f} vs Buzen {xs[n_opt]:.4f} "
          f"(tol {tol_x:.4f})")
    for i in range(NST):
        tol = max(4 * sim_l_se[i], 0.05 * ls[n_opt][i])
        check(abs(sim_l[i] - ls[n_opt][i]) <= tol,
              f"DES L[{i}] {sim_l[i]:.4f} vs Buzen "
              f"{ls[n_opt][i]:.4f} (tol {tol:.4f})")

    print(f"PASS {CHECKS}/{CHECKS}: {len(expected)} printed "
          f"values match the independent recomputation "
          f"(Buzen/Gordon-Newell convolution, exact "
          f"marginals; no MVA recursion); bounds bracket "
          f"X(N) at all N=1..{NMAX}, X increasing and "
          f"concave below Xmax, knee crossing, interior "
          f"profit optimum with marginal sign change and "
          f"positive upgrade gain certified; seeded DES "
          f"at N={n_opt} (warmup 2000 h + 40000 h, 20 "
          f"batches) agrees with the convolution.")
    print(f"D={np.round(demand, 6).tolist()}, bottleneck "
          f"station {bottleneck + 1} Db={d_b:.6f} h, "
          f"Xmax={x_max:.6f}/h, Nstar={n_star:.6f}, "
          f"knee N={knee} X={xs[knee]:.6f}/h "
          f"Ub={xs[knee] * d_b:.6f}; optimal N={n_opt} "
          f"X={xs[n_opt]:.6f}/h Rtot={rs[n_opt].sum():.6f} h "
          f"profit={profit[n_opt]:.6f}/h "
          f"L={np.round(ls[n_opt], 6).tolist()}; "
          f"X(40)={xs[NMAX]:.6f}/h "
          f"({xs[NMAX] / x_max:.4%} of Xmax), "
          f"profit(40)={profit[NMAX]:.6f}/h; upgrade "
          f"X={xs_up[n_opt]:.6f}/h net gain "
          f"{gross_up - CU - profit[n_opt]:.6f}/h.")
    print(f"DES at N={n_opt}: X {sim_x:.4f} "
          f"(SE {sim_x_se:.4f}) vs Buzen "
          f"{xs[n_opt]:.4f}, rel. diff "
          f"{abs(sim_x - xs[n_opt]) / xs[n_opt]:.2%}; "
          f"L {np.round(sim_l, 4).tolist()} vs Buzen "
          f"{np.round(ls[n_opt], 4).tolist()}.")


if __name__ == "__main__":
    main()
