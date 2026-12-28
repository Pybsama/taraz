#!/usr/bin/env python3
"""Independent witness for kanban.m (CONWIP / kanban
WIP-cap sizing for a four-station serial line: exact
throughput and cycle time against the card count W,
smallest W meeting demand, push-line comparison, and a
seeded simulation inside the .m).

Everything is recomputed independently from the
specification in the .m header; parameters are parsed
out of kanban.m and cross-checked against constants
below.

Exact side, by a different route from the .m: the .m
sweeps populations with the Mean Value Analysis
recursion R(i) = tau(i)*(1 + L(i)); here the closed
network is solved by Gordon-Newell convolution.  With
single-server stations and visit ratio 1 everywhere,
the normalising constant is
    G(W) = sum_{n1+...+n4=W} prod_i tau(i)^n_i,
computed as the coefficient of x^W in
prod_i 1/(1 - tau(i) x) by polynomial convolution.
Throughput X(W) = G(W-1)/G(W), cycle time W/X(W), and
mean station populations
    L(i) = [sum_n n tau(i)^n G_{-i}(W-n)] / G(W)
with G_{-i} the convolution over the other stations.
Agreement with the MVA table to 1e-9 relative certifies
both implementations of the product form.

Push side: open tandem M/M/1 (Jackson), mean WIP
sum(rho/(1-rho)), mean cycle time sum(tau/(1-rho)),
rho = lam*tau, checked at the printed arrival rates
and at lam = X(W*) for the equal-throughput head to
head.  Asymptotic bounds, knee, monotonicity and
concavity of X(W), and Little's-law residuals are
checked over the whole table.

Simulation side: an independent event-calendar
discrete-event simulation (heap of station-completion
events, FIFO queues, card released on exit) at
W in {W*-1, W*, 2*W*}, seed 987654321, 20000 warmup
plus 200000 measured card cycle times per W.  The .m
simulates by the exact block departure recursion
instead; both are checked against the exact X(W) with
6-standard-error tolerances, the standard error from
50-batch batch means of the witness cycle times
(delta method through X = W/mean CT), scaled by
sqrt(n_witness/n_m) for the .m runs.  Cycle-time
standard deviations must agree within 5%.

The .m is run twice through mr.run_source; the two
printed streams must be identical (seed reproducibility)
and every printed number is checked.  Prints PASS n/n.
"""
import heapq
import math
import os
import re
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "kanban.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

TAU = np.array([0.10, 0.16, 0.12, 0.09])
M = 4
LAM_D, WMAX, SEED = 5.5, 30, 20261225
NBLOCKS, WARMBLOCKS = 5000, 500
FRACS = [0.8, 0.9, 0.95, 0.99]
LAM_GRID = [4.0, 5.0, 5.5, 6.0, 6.2]
SUM_TAU = float(np.sum(TAU))
TAU_B = float(np.max(TAU))
B_IDX = int(np.argmax(TAU))          # 0-based: station 2
XMAX = 1.0 / TAU_B
SEED_OWN = 987654321
WARM_OWN, N_OWN = 20000, 200000

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
tau_m = [float(x) for x in re.search(
    r"^tau = \[([0-9. ]+)\];", SRC, re.M).group(1).split()]
check(tau_m == list(TAU), f"tau in .m {tau_m} != {list(TAU)}")


def parse_scalar(name):
    return float(re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
                 .group(1))


for name, want in [("M", M), ("lamD", LAM_D), ("Wmax", WMAX),
                   ("seed", SEED), ("nblocks", NBLOCKS),
                   ("warmblocks", WARMBLOCKS)]:
    check(parse_scalar(name) == want,
          f"{name} in .m disagrees with {want}")
check("fracs = [0.8 0.9 0.95 0.99];" in SRC, "fracs in .m")
check("lamGrid = [4 5 5.5 6 6.2];" in SRC, "lamGrid in .m")
check(LAM_D < XMAX, "demand not below bottleneck rate")
check(WARMBLOCKS * 10 == NBLOCKS, "warmup not 10% of blocks")

# --- Gordon-Newell convolution (independent of MVA) ------
def normalising(stations, wmax):
    """G(0..wmax) for the given station indices."""
    g = np.zeros(wmax + 1)
    g[0] = 1.0
    for i in stations:
        g = np.convolve(g, TAU[i] ** np.arange(wmax + 1))[:wmax + 1]
    return g


G = normalising(range(M), WMAX)
X_EX = {W: G[W - 1] / G[W] for W in range(1, WMAX + 1)}
CT_EX = {W: W / X_EX[W] for W in range(1, WMAX + 1)}


def mean_numbers(W):
    out = []
    for i in range(M):
        g_rest = normalising([j for j in range(M) if j != i], W)
        n = np.arange(W + 1)
        out.append(float(np.sum(n * TAU[i] ** n
                                * g_rest[W - n]) / G[W]))
    return np.array(out)


L_EX = {W: mean_numbers(W) for W in range(1, WMAX + 1)}

# Analytic certificates on the exact curve.
check(close(X_EX[1], 1.0 / SUM_TAU, 1e-12), "X(1) != 1/sum(tau)")
check(close(CT_EX[1], SUM_TAU, 1e-12), "CT(1) != sum(tau)")
for W in range(1, WMAX + 1):
    check(X_EX[W] < XMAX, f"X({W}) not below Xmax")
    check(CT_EX[W] >= SUM_TAU, f"CT({W}) below raw process time")
    check(close(float(np.sum(L_EX[W])), W, 1e-9),
          f"sum L({W}) != W")
    upper = min(W / SUM_TAU, XMAX)
    lower = W / (SUM_TAU + (W - 1) * TAU_B)
    check(lower <= X_EX[W] <= upper,
          f"asymptotic bounds violated at W={W}")
    if W > 1:
        check(X_EX[W] > X_EX[W - 1], f"X not increasing at {W}")
        check(CT_EX[W] > CT_EX[W - 1], f"CT not increasing at {W}")
        check(L_EX[W][B_IDX] > L_EX[W - 1][B_IDX],
              f"bottleneck population not increasing at {W}")
marg = [X_EX[1]] + [X_EX[W] - X_EX[W - 1]
                    for W in range(2, WMAX + 1)]
check(all(marg[i] > marg[i + 1] for i in range(WMAX - 1)),
      "marginal throughput not decreasing (X not concave)")
check(X_EX[WMAX] / XMAX > 0.999,
      "X(Wmax) not within 0.1% of Xmax")

WSTAR = min(W for W in range(1, WMAX + 1) if X_EX[W] >= LAM_D)
check(X_EX[WSTAR - 1] < LAM_D <= X_EX[WSTAR],
      "W* does not bracket demand")
TARGET_W = {}
for f in FRACS:
    TARGET_W[f] = min(W for W in range(1, WMAX + 1)
                      if X_EX[W] >= f * XMAX)


def push(lam):
    rho = lam * TAU
    return (float(np.sum(rho / (1 - rho))),
            float(np.sum(TAU / (1 - rho))))


# --- independent event-calendar DES ----------------------
def des(W, rng):
    """Closed line, W cards, FIFO single servers.
    Returns measured card cycle times."""
    total = WARM_OWN + N_OWN
    # Pre-drawn exponential service times per station;
    # each station starts at most total + W services.
    svc = [rng.exponential(TAU[i], size=total + W + 5)
           for i in range(M)]
    ptr = [0] * M
    busy = [False] * M
    queues = [deque() for _ in range(M)]
    release = [0.0] * W
    events = []
    seq = 0

    def start(i, card, t):
        nonlocal seq
        busy[i] = True
        heapq.heappush(events, (t + svc[i][ptr[i]], seq, i, card))
        ptr[i] += 1
        seq += 1

    def arrive(i, card, t):
        if busy[i]:
            queues[i].append(card)
        else:
            start(i, card, t)

    for card in range(W):
        arrive(0, card, 0.0)
    cts = []
    done = 0
    while done < total:
        t, _, i, card = heapq.heappop(events)
        if queues[i]:
            start(i, queues[i].popleft(), t)
        else:
            busy[i] = False
        if i < M - 1:
            arrive(i + 1, card, t)
        else:
            done += 1
            if done > WARM_OWN:
                cts.append(t - release[card])
            release[card] = t
            arrive(0, card, t)
    return np.array(cts)


rng_own = np.random.default_rng(SEED_OWN)
des_stats = {}
for W in (WSTAR - 1, WSTAR, 2 * WSTAR):
    ct = des(W, rng_own)
    check(len(ct) == N_OWN, f"DES W={W}: {len(ct)} cycle times")
    mean_ct = float(np.mean(ct))
    x_des = W / mean_ct
    batches = ct.reshape(50, N_OWN // 50).mean(axis=1)
    se_mean = float(np.std(batches, ddof=1) / math.sqrt(50))
    se_x = x_des * se_mean / mean_ct
    des_stats[W] = (mean_ct, float(np.std(ct, ddof=1)),
                    x_des, se_mean, se_x)
    check(abs(x_des - X_EX[W]) <= 6 * se_x,
          f"DES W={W}: X {x_des:.5f} vs exact {X_EX[W]:.5f} "
          f"(6SE={6 * se_x:.5f})")
    check(abs(mean_ct - CT_EX[W]) <= 6 * se_mean,
          f"DES W={W}: CT {mean_ct:.5f} vs exact "
          f"{CT_EX[W]:.5f} (6SE={6 * se_mean:.5f})")

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ (seed not reproducible)")
v = outs[0]
expected_len = 18 + 7 * WMAX + 6 + 5 * len(FRACS) + 6 * M \
    + 6 + 5 * len(LAM_GRID) + 7 + 7 * 3 + 2
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")
pos = 0


def take():
    global pos
    val = v[pos]
    pos += 1
    return val


# Header parameters.
check(take() == M, "printed M")
for i in range(M):
    check(close(take(), TAU[i], 1e-12), f"printed tau({i + 1})")
for i in range(M):
    check(close(take(), 1.0 / TAU[i]), f"printed mu({i + 1})")
for want, label in [(SUM_TAU, "sumTau"), (TAU_B, "tauB"),
                    (B_IDX + 1, "bIdx"), (XMAX, "Xmax"),
                    (LAM_D, "lamD"), (WMAX, "Wmax"),
                    (SEED, "seed"), (NBLOCKS, "nblocks"),
                    (WARMBLOCKS, "warmblocks")]:
    check(close(take(), want, 1e-12), f"printed {label}")
# Throughput / cycle-time table against convolution.
printed_X = {}
for W in range(1, WMAX + 1):
    w_p, x_p, ct_p = take(), take(), take()
    frac_p, ub_p, marg_p, lb_p = take(), take(), take(), take()
    printed_X[W] = x_p
    check(w_p == W, f"table row id {w_p} != {W}")
    check(close(x_p, X_EX[W]), f"X({W}) {x_p} vs conv {X_EX[W]}")
    check(close(ct_p, CT_EX[W]), f"CT({W}) vs convolution")
    check(close(frac_p, X_EX[W] / XMAX), f"X/Xmax at W={W}")
    check(close(ub_p, X_EX[W] * TAU_B), f"Ub at W={W}")
    check(close(marg_p, marg[W - 1]), f"marginal at W={W}")
    check(close(lb_p, L_EX[W][B_IDX]),
          f"bottleneck L at W={W}: {lb_p} vs {L_EX[W][B_IDX]}")
    # %.10g print rounding alone gives ~1e-9 here.
    check(abs(W - x_p * ct_p) < 2e-8, f"Little residual W={W}")
# Sizing at demand.
wstar_p, xstar_p, ctstar_p = take(), take(), take()
xprev_p, short_p, excess_p = take(), take(), take()
check(wstar_p == WSTAR, f"W* {wstar_p} != {WSTAR}")
check(close(xstar_p, X_EX[WSTAR]), "X(W*) value")
check(close(ctstar_p, CT_EX[WSTAR]), "CT(W*) value")
check(close(xprev_p, X_EX[WSTAR - 1]), "X(W*-1) value")
check(close(short_p, LAM_D - X_EX[WSTAR - 1]), "shortfall value")
check(short_p > 0, "no shortfall below W*")
check(close(excess_p, X_EX[WSTAR] - LAM_D), "excess value")
check(excess_p >= 0, "negative excess at W*")
# Sizing against fractions of Xmax.
for f in FRACS:
    f_p, target_p, wt_p, x_p, ct_p = (take(), take(), take(),
                                      take(), take())
    check(close(f_p, f, 1e-12), f"target fraction {f_p}")
    check(close(target_p, f * XMAX), f"target value f={f}")
    check(wt_p == TARGET_W[f],
          f"W for {f:.0%} of Xmax: {wt_p} != {TARGET_W[f]}")
    check(close(x_p, X_EX[TARGET_W[f]]), f"X at target f={f}")
    check(close(ct_p, CT_EX[TARGET_W[f]]), f"CT at target f={f}")
    check(X_EX[TARGET_W[f] - 1] < f * XMAX <= X_EX[TARGET_W[f]],
          f"target f={f} not bracketed")
# Station detail at W*.
for i in range(M):
    i_p, tau_p, mu_p = take(), take(), take()
    r_p, l_p, u_p = take(), take(), take()
    check(i_p == i + 1, f"station row id {i_p}")
    check(close(tau_p, TAU[i], 1e-12), f"station tau {i + 1}")
    check(close(mu_p, 1.0 / TAU[i]), f"station mu {i + 1}")
    check(close(l_p, L_EX[WSTAR][i]),
          f"L({i + 1}) at W*: {l_p} vs conv {L_EX[WSTAR][i]}")
    check(close(r_p, L_EX[WSTAR][i] / X_EX[WSTAR]),
          f"R({i + 1}) at W*")
    check(close(u_p, X_EX[WSTAR] * TAU[i]), f"U({i + 1}) at W*")
    check(u_p < 1.0, f"station {i + 1} saturated at W*")
check(L_EX[WSTAR][B_IDX] == max(L_EX[WSTAR]),
      "bottleneck does not hold the most cards at W*")
# Knee and bounds.
knee_p, ceil_p, upper_p = take(), take(), take()
lower_p, viol_u, viol_l = take(), take(), take()
knee = SUM_TAU / TAU_B
check(close(knee_p, knee, 1e-12), "knee value")
check(ceil_p == math.ceil(knee), "ceil(knee) value")
check(close(upper_p, min(WSTAR / SUM_TAU, XMAX)),
      "upper bound at W*")
check(close(lower_p,
            WSTAR / (SUM_TAU + (WSTAR - 1) * TAU_B)),
      "lower bound at W*")
check(lower_p <= X_EX[WSTAR] <= upper_p,
      "bounds do not bracket X(W*)")
check(viol_u <= 1e-12, f"upper-bound violation {viol_u}")
check(viol_l <= 1e-12, f"lower-bound violation {viol_l}")
# Push table.
printed_push = {}
for lam in LAM_GRID:
    lam_p, rho_p, wip_p, ct_p, ratio_p = (take(), take(), take(),
                                          take(), take())
    wip, ct = push(lam)
    printed_push[lam] = (wip_p, ct_p)
    check(close(lam_p, lam, 1e-12), f"push row id {lam_p}")
    check(close(rho_p, lam * TAU_B, 1e-12), f"push rho lam={lam}")
    check(rho_p < 1.0, f"push unstable at lam={lam}")
    check(close(wip_p, wip), f"push WIP lam={lam}")
    check(close(ct_p, ct), f"push CT lam={lam}")
    check(close(ratio_p, lam), f"push Little lam={lam}")
check(printed_push[6.2][0] > 10 * printed_push[5.5][0],
      "push WIP does not blow up toward Xmax")
check(printed_push[LAM_D][0] > WSTAR,
      "push WIP at demand not above CONWIP cap")
# Head to head at equal throughput.
lam_p, wip_p, ct_p = take(), take(), take()
w_p, ct_c_p, save_wip, save_ct = take(), take(), take(), take()
wip_h, ct_h = push(X_EX[WSTAR])
check(close(lam_p, X_EX[WSTAR]), "head-to-head lam != X(W*)")
check(close(wip_p, wip_h), "head-to-head push WIP")
check(close(ct_p, ct_h), "head-to-head push CT")
check(w_p == WSTAR, "head-to-head CONWIP W")
check(close(ct_c_p, CT_EX[WSTAR]), "head-to-head CONWIP CT")
check(close(save_wip, 100 * (1 - WSTAR / wip_h)),
      "WIP saving percent")
check(close(save_ct, 100 * (1 - CT_EX[WSTAR] / ct_h)),
      "CT saving percent")
check(save_wip > 0 and save_ct > 0,
      "cap does not save WIP/CT at equal throughput")
check(close(save_wip, save_ct),
      "WIP and CT savings differ (Little at equal X)")
# Simulation rows against exact values and witness DES.
printed_sim = {}
for W in (WSTAR - 1, WSTAR, 2 * WSTAR):
    w_p, n_p, meanct_p, sdct_p = take(), take(), take(), take()
    xsim_p, xex_p, relerr_p = take(), take(), take()
    printed_sim[W] = (meanct_p, sdct_p, xsim_p, relerr_p)
    n_m = NBLOCKS * W - W - WARMBLOCKS * W
    check(w_p == W, f"sim row id {w_p} != {W}")
    check(n_p == n_m, f"sim measured count W={W}: {n_p} != {n_m}")
    check(close(xsim_p, W / meanct_p), f"sim Little W={W}")
    check(close(xex_p, X_EX[W]), f"sim exact X W={W}")
    check(close(relerr_p, 100 * (xsim_p - X_EX[W]) / X_EX[W],
                1e-6),
          f"sim rel error W={W}")
    mean_own, sd_own, x_own, se_mean_own, se_x_own = des_stats[W]
    scale = math.sqrt(N_OWN / n_m)
    check(abs(xsim_p - X_EX[W]) <= 6 * se_x_own * scale,
          f".m sim W={W}: X {xsim_p:.5f} vs exact "
          f"{X_EX[W]:.5f} (6SE={6 * se_x_own * scale:.5f})")
    check(abs(meanct_p - CT_EX[W]) <= 6 * se_mean_own * scale,
          f".m sim W={W}: CT {meanct_p:.5f} vs exact "
          f"{CT_EX[W]:.5f}")
    check(abs(xsim_p - x_own)
          <= 6 * se_x_own * math.hypot(1.0, scale),
          f".m sim vs DES W={W}")
    check(abs(sdct_p - sd_own) <= 0.05 * sd_own,
          f"sim CT sd W={W}: {sdct_p:.4f} vs DES {sd_own:.4f}")
# Little residuals.
max_little_p, sum_l_p = take(), take()
check(max_little_p < 1e-9, f"max Little residual {max_little_p}")
check(sum_l_p < 1e-9, f"|sum L - W*| {sum_l_p}")
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from kanban.m; exact X(W), CT(W) "
      f"and L(i) by Gordon-Newell convolution against the "
      f".m MVA recursion; asymptotic bounds, knee, "
      f"monotonicity and concavity over W=1..{WMAX}; "
      f"sizing bracketed at demand and at 80/90/95/99% of "
      f"Xmax; push tandem M/M/1 and equal-throughput head "
      f"to head; independent event-calendar DES seed "
      f"{SEED_OWN}, {N_OWN} measured cycle times per W, "
      f"6 batch-means standard errors; .m block-recursion "
      f"simulation against exact and DES; two "
      f"mr.run_source runs identical).")
print(f"Line tau={list(TAU)} sum={SUM_TAU:.2f}h bottleneck "
      f"station {B_IDX + 1} Xmax={XMAX:.2f}/h demand "
      f"{LAM_D}/h: W*={WSTAR} cards, X(W*)="
      f"{X_EX[WSTAR]:.4f}/h CT={CT_EX[WSTAR]:.4f}h; "
      f"W*-1 gives X={X_EX[WSTAR - 1]:.4f}/h (shortfall "
      f"{LAM_D - X_EX[WSTAR - 1]:.4f}/h); knee="
      f"{SUM_TAU / TAU_B:.4f}. Targets: "
      + "; ".join(f"{f:.0%} of Xmax needs W={TARGET_W[f]} "
                  f"(X={X_EX[TARGET_W[f]]:.4f}, "
                  f"CT={CT_EX[TARGET_W[f]]:.4f}h)"
                  for f in FRACS) + ".")
print(f"Push at demand {LAM_D}/h: WIP="
      f"{push(LAM_D)[0]:.4f} CT={push(LAM_D)[1]:.4f}h; push "
      f"at X(W*)={X_EX[WSTAR]:.4f}/h: WIP={wip_h:.4f} "
      f"CT={ct_h:.4f}h vs CONWIP W={WSTAR} "
      f"CT={CT_EX[WSTAR]:.4f}h (saving "
      f"{100 * (1 - WSTAR / wip_h):.2f}% both); push WIP "
      f"at 6.2/h = {push(6.2)[0]:.2f}. Station populations "
      f"at W*: " + ", ".join(f"L{i + 1}={L_EX[WSTAR][i]:.4f}"
                             for i in range(M)) + ".")
for W in (WSTAR - 1, WSTAR, 2 * WSTAR):
    meanct_p, sdct_p, xsim_p, relerr_p = printed_sim[W]
    _, _, x_own, _, se_x_own = des_stats[W]
    print(f"Sim W={W}: .m X={xsim_p:.4f} ({relerr_p:+.3f}% "
          f"vs exact {X_EX[W]:.4f}), mean CT={meanct_p:.4f}h "
          f"sd={sdct_p:.4f}h; witness DES X={x_own:.4f} "
          f"(SE {se_x_own:.4f}).")
