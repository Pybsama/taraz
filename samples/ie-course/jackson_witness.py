#!/usr/bin/env python3
"""Independent witness for jackson.m (open Jackson
network, 4 stations, M/M/c per station, routing with
feedback, bottleneck server-addition what-if, demand
stability boundary).

The data are parsed out of jackson.m and cross-checked
against the constants below.  Every printed number is
then recomputed from scratch, by routes independent of
the .m script:

  * traffic equations lambda = gamma + P^T lambda by
    numpy linear solve, with the residual, flow
    conservation (total exit flow = Gamma) and visit
    ratios checked as identities;
  * Erlang C by the textbook factorial formula
    (math.factorial), whereas the .m script builds the
    terms iteratively; the c = 1 stations must also
    reduce to the M/M/1 closed forms L = rho/(1-rho),
    Pw = rho, and every station must satisfy
    L - Lq = a (mean busy servers) and Little's law
    L = lambda*W, Lq = lambda*Wq;
  * the what-if optimum re-enumerated k = 0..3 extra
    servers at the bottleneck and one extra server at
    each station: the optimum must be interior
    (0 < k < 3), marginal waiting savings must
    decrease in k, and the bottleneck must be the best
    single-server placement;
  * the stability boundary s* = min_i c_i mu_i/lambda_i
    must equal 1/rho_max, put rho = 1 exactly at the
    saturating station and rho < 1 at the rest;
  * a seeded discrete-event simulation of the whole
    network (Poisson external arrivals, exponential
    service, c servers per station, probabilistic
    routing with the same feedback) estimates the
    time-average number in system, overall and per
    station, by batch means; the product-form means
    must lie within max(4 batch-means standard errors,
    5% relative) of the simulated means.  This checks
    Jackson's theorem itself, not just the algebra.

The .m script is run through Taraz (mr.run_source);
every printed number is compared to 1e-6 relative (the
script prints %.10g).  Each comparison and each extra
certificate counts as one check.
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

GAMMA = [6.0, 0.0, 1.0, 0.0]
MU = [9.0, 4.0, 4.0, 6.5]
C = [1, 2, 2, 1]
P = [[0, 0.7, 0.2, 0], [0, 0, 0.6, 0.3],
     [0, 0.25, 0, 0.55], [0, 0, 0.15, 0]]
H = 30.0
CS = 45.0
N = 4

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
    assert m, f"{name} not found in jackson.m"
    return [float(v) for v in
            m.group(1).replace(";", " ")
            .replace("...", " ").split()]


def parse_scalar(source, name):
    m = re.search(rf"^{name} = ([0-9.]+);", source, re.M)
    assert m, f"{name} not found in jackson.m"
    return float(m.group(1))


def mmc(lam, mu, c):
    """M/M/c steady state, textbook factorial Erlang C.
    Returns rho, Pw, Lq, L, Wq, W (numpy arrays)."""
    lam = np.asarray(lam, float)
    mu = np.asarray(mu, float)
    c = np.asarray(c, float)
    a = lam / mu
    rho = a / c
    pw = np.empty(N)
    for i in range(N):
        ci = int(c[i])
        head = sum(a[i] ** j / math.factorial(j)
                   for j in range(ci))
        tail = (a[i] ** ci / math.factorial(ci)
                * ci / (ci - a[i]))
        pw[i] = tail / (head + tail)
    lq = pw * rho / (1 - rho)
    ell = lq + a
    return rho, pw, lq, ell, lq / lam, ell / lam


def simulate(seed=20261225, warmup=2000.0, horizon=40000.0,
             batches=20):
    """Seeded DES of the network.  Returns per-station
    batch-means estimates (mean, standard error) of the
    time-average number at each station, and the same
    for the network total (batch totals, so the SE
    carries the cross-station correlation)."""
    rng = np.random.default_rng(seed)
    gamma = np.array(GAMMA)
    mu = np.array(MU)
    p = np.array(P, float)
    cum = np.cumsum(p, axis=1)
    n_in = np.zeros(N, dtype=int)     # in system
    busy = np.zeros(N, dtype=int)
    events = []                       # (time, seq, kind, st)
    seq = 0

    def push(t, kind, st):
        nonlocal seq
        heapq.heappush(events, (t, seq, kind, st))
        seq += 1

    for i in range(N):
        if gamma[i] > 0:
            push(rng.exponential(1.0 / gamma[i]), 0, i)
    batch_len = horizon / batches
    area = np.zeros((batches, N))
    t_prev = 0.0

    def advance(t):
        # Integrate n_in over [t_prev, t], splitting at
        # the warmup end and at batch boundaries.
        nonlocal t_prev
        while t_prev < t:
            if t_prev < warmup:
                nxt = min(t, warmup)
            else:
                b = int((t_prev - warmup) / batch_len)
                nxt = min(t, warmup + (b + 1) * batch_len)
                area[b] += n_in * (nxt - t_prev)
            t_prev = nxt

    def arrive(t, i):
        n_in[i] += 1
        if busy[i] < C[i]:
            busy[i] += 1
            push(t + rng.exponential(1.0 / mu[i]), 1, i)

    t_end = warmup + horizon
    while events:
        t, _, kind, i = heapq.heappop(events)
        if t > t_end:
            break
        advance(t)
        if kind == 0:                 # external arrival
            push(t + rng.exponential(1.0 / gamma[i]), 0, i)
            arrive(t, i)
        else:                         # service completion
            n_in[i] -= 1
            busy[i] -= 1
            u = rng.random()
            j = int(np.searchsorted(cum[i], u))
            if j < N and u < cum[i, -1]:
                arrive(t, j)
            if n_in[i] > busy[i]:     # start queued job
                busy[i] += 1
                push(t + rng.exponential(1.0 / mu[i]), 1, i)
    advance(t_end)
    per_batch = area / batch_len      # batch time-averages
    means = per_batch.mean(axis=0)
    ses = per_batch.std(axis=0, ddof=1) / math.sqrt(batches)
    tot_batch = per_batch.sum(axis=1)
    tot_mean = tot_batch.mean()
    tot_se = tot_batch.std(ddof=1) / math.sqrt(batches)
    return means, ses, tot_mean, tot_se


def main():
    with open(os.path.join(HERE, "jackson.m")) as fh:
        source = fh.read()
    check(parse_vec(source, "gamma") == GAMMA, "gamma")
    check(parse_vec(source, "mu") == MU, "mu")
    check(parse_vec(source, "c") == [float(v) for v in C],
          "c")
    check(parse_vec(source, "P") ==
          [float(v) for row in P for v in row], "P")
    check(parse_scalar(source, "h") == H, "h")
    check(parse_scalar(source, "cs") == CS, "cs")
    # Genuine feedback and a multi-server station exist.
    check(P[2][1] > 0 and P[3][2] > 0, "no feedback arcs")
    check(max(C) >= 2, "no multi-server station")

    gamma = np.array(GAMMA)
    mu = np.array(MU)
    c = np.array(C, float)
    p = np.array(P, float)
    exit_prob = 1.0 - p.sum(axis=1)
    gamma_tot = gamma.sum()
    lam = np.linalg.solve(np.eye(N) - p.T, gamma)
    # Traffic-equation residual and flow conservation.
    resid = lam - gamma - p.T @ lam
    check(np.abs(resid).max() < 1e-12,
          f"traffic residual {resid}")
    close((lam * exit_prob).sum(), gamma_tot,
          "exit flow != Gamma", tol=1e-12)
    check(all(lam[i] > gamma[i] for i in range(N)
              if gamma[i] == 0),
          "feedback must feed stations 2 and 4")
    visit = lam / gamma_tot
    exit_flow = lam * exit_prob

    rho, pw, lq, ell, wq, w = mmc(lam, mu, c)
    check((rho < 1).all(), f"unstable: rho={rho}")
    a = lam / mu
    for i in range(N):
        close(ell[i] - lq[i], a[i],
              f"L-Lq != a at {i}", tol=1e-12)
        close(lam[i] * w[i], ell[i],
              f"Little L at {i}", tol=1e-12)
        close(lam[i] * wq[i], lq[i],
              f"Little Lq at {i}", tol=1e-12)
        check(0 < pw[i] < 1, f"Pw out of (0,1) at {i}")
        if C[i] == 1:      # M/M/1 closed-form reduction
            close(pw[i], rho[i], f"Pw!=rho M/M/1 {i}",
                  tol=1e-12)
            close(ell[i], rho[i] / (1 - rho[i]),
                  f"L M/M/1 {i}", tol=1e-12)
    ltot, lqtot = ell.sum(), lq.sum()
    wsys, wqsys = ltot / gamma_tot, lqtot / gamma_tot
    bottleneck = int(np.argmax(rho))
    rank = list(np.argsort(-rho))
    check(all(rho[rank[r]] >= rho[rank[r + 1]]
              for r in range(N - 1)), "ranking not sorted")

    expected = [*GAMMA, *MU, *[float(v) for v in C],
                *[float(v) for row in P for v in row],
                *exit_prob, H, CS,
                gamma_tot, *lam, *visit, *exit_flow,
                exit_flow.sum()]
    for i in range(N):
        expected += [rho[i], pw[i], lq[i], ell[i],
                     wq[i], w[i]]
    expected += [ltot, lqtot, wsys, wqsys,
                 bottleneck + 1, rho[bottleneck],
                 *[r + 1 for r in rank],
                 *[rho[r] for r in rank]]

    # What-if: k extra servers at the bottleneck.
    tot_k, ltot_k = [], []
    for k in range(4):
        ck = c.copy()
        ck[bottleneck] += k
        rho_k, _, _, ell_k, _, _ = mmc(lam, mu, ck)
        ltot_k.append(ell_k.sum())
        tot_k.append(H * ltot_k[-1] + CS * k)
        expected += [k, ck[bottleneck], rho_k[bottleneck],
                     ltot_k[-1], ltot_k[-1] / gamma_tot,
                     H * ltot_k[-1], CS * k, tot_k[-1]]
    k_opt = int(np.argmin(tot_k))
    check(0 < k_opt < 3, f"optimum not interior: {k_opt}")
    savings = [H * (ltot_k[k] - ltot_k[k + 1])
               for k in range(3)]
    check(all(savings[k] > savings[k + 1]
              for k in range(2)),
          f"marginal savings not decreasing {savings}")
    check(savings[k_opt - 1] > CS > savings[k_opt],
          "optimum not where marginal saving crosses cs")
    expected += [k_opt, tot_k[k_opt], tot_k[0] - tot_k[k_opt],
                 H * (ltot_k[0] - ltot_k[k_opt]), CS * k_opt]

    # Contrast: one extra server at each station.
    net_one = []
    for i in range(N):
        ci = c.copy()
        ci[i] += 1
        _, _, _, ell_i, _, _ = mmc(lam, mu, ci)
        net_one.append(H * (ltot - ell_i.sum()) - CS)
        expected += [ell_i.sum(), net_one[-1]]
    check(int(np.argmax(net_one)) == bottleneck,
          "bottleneck is not the best single placement")
    close(net_one[bottleneck], tot_k[0] - tot_k[1],
          "one-at-bottleneck net != k=1 saving", tol=1e-9)

    # Stability boundary under uniform demand scaling.
    s_sat = c * mu / lam
    s_star = s_sat.min()
    sat = int(np.argmin(s_sat))
    close(s_star, 1.0 / rho.max(), "s* != 1/rho_max",
          tol=1e-12)
    check(sat == bottleneck,
          "saturating station != bottleneck")
    rho_star = s_star * rho
    close(rho_star[sat], 1.0, "rho at s* != 1", tol=1e-12)
    check(all(rho_star[i] < 1 for i in range(N) if i != sat),
          "another station also saturates at s*")
    expected += [*s_sat, s_star, sat + 1,
                 *(s_star * lam), *rho_star,
                 s_star * gamma_tot]

    printed = [float(v) for v in run_source(source).output]
    check(len(printed) == len(expected),
          f"printed {len(printed)} values, "
          f"expected {len(expected)}")
    for idx, (got, want) in enumerate(zip(printed,
                                          expected)):
        close(got, want, f"printed value {idx}")

    # Discrete-event simulation cross-check (seeded).
    sim_l, sim_se, sim_tot, sim_tot_se = simulate()
    for i in range(N):
        tol = max(4 * sim_se[i], 0.05 * ell[i])
        check(abs(sim_l[i] - ell[i]) <= tol,
              f"DES L[{i}] {sim_l[i]:.4f} vs product-form "
              f"{ell[i]:.4f} (tol {tol:.4f})")
    tol_tot = max(4 * sim_tot_se, 0.05 * ltot)
    check(abs(sim_tot - ltot) <= tol_tot,
          f"DES Ltot {sim_tot:.4f} vs {ltot:.4f} "
          f"(tol {tol_tot:.4f})")

    print(f"PASS {CHECKS}/{CHECKS}: {len(expected)} printed "
          f"values match the independent recomputation "
          f"(numpy traffic solve, factorial Erlang C, "
          f"Little/flow identities, M/M/1 reduction); "
          f"what-if optimum interior and bottleneck best "
          f"placement certified; s* = 1/rho_max certified; "
          f"seeded DES (warmup 2000 h + 40000 h, 20 "
          f"batches) agrees with the product form.")
    print(f"lambda={np.round(lam, 6).tolist()}, "
          f"rho={np.round(rho, 6).tolist()}, "
          f"bottleneck station {bottleneck + 1} "
          f"rho={rho[bottleneck]:.6f}; Ltot={ltot:.6f}, "
          f"Wsys={wsys:.6f} h; add k*={k_opt} server(s) at "
          f"bottleneck: waiting saving "
          f"{H * (ltot_k[0] - ltot_k[k_opt]):.4f}/h vs cost "
          f"{CS * k_opt:.4f}/h, net "
          f"{tot_k[0] - tot_k[k_opt]:.4f}/h; saturation "
          f"s*={s_star:.6f} at station {sat + 1}.")
    print(f"DES L per station "
          f"{np.round(sim_l, 4).tolist()} vs product-form "
          f"{np.round(ell, 4).tolist()}; DES Ltot "
          f"{sim_tot:.4f} (SE {sim_tot_se:.4f}) vs "
          f"{ltot:.4f}, rel. diff "
          f"{abs(sim_tot - ltot) / ltot:.2%}.")


if __name__ == "__main__":
    main()
