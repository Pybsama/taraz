#!/usr/bin/env python3
"""Independent witness for simout.m (simulation output
analysis on M/M/1, lam = 0.9, mu = 1, rho = 0.9, exact
mean queueing wait Wq = lam/(mu*(mu-lam)) = 9, L =
rho/(1-rho) = 9, Var(single wait) = 99, relaxation
time ~379.74 customers; Welch ensemble 1000 x 10000,
MSER-5 truncation, deletion estimators, one long run
of 220000 with 20000 deleted, batch-means vs naive
i.i.d. intervals, coverage Monte Carlo over 1000
replications, and the same configuration at
rho = 0.5 / 0.8 / 0.9).

sim.m simulates a queue and prints one raw mean;
queue.m / mg1.m / erlangc.m / mmck.m analyse queues
in closed form.  Nowhere did the set analyse
simulation output -- warm-up deletion, intervals from
correlated data, coverage against a known truth.
This workflow is the absent one.

Parameters (including seeds and chunk sizes, which
are part of the design) are parsed out of simout.m
and cross-checked against the constants below.  The
seeded uniform stream is replayed chunk by chunk
exactly as the script draws it (Taraz rand(R,N)
fills column-major, so a flat NumPy draw reshaped
with order='F' reproduces it), and every printed
sample quantity is recomputed from that stream by a
different route than the script's:

  * waits by the reflected-random-walk form in the
    script, but certified against the step-by-step
    Lindley recursion W(i+1) = max(0, W(i)+S(i)-
    A(i+1)) on random ensembles, and against an
    event-by-event queue simulation (arrival and
    departure clocks) on a small case;
  * deletion estimators by direct slicing means
    here, cumulative-sum differences in the script;
  * batch means by 3-D reshape here, cumulative-sum
    batch boundaries in the script; naive variances
    by direct std here, sum-of-squares identity in
    the script;
  * MSER-5 by suffix sums here and in the script,
    certified against the brute-force definition
    (recompute the truncated mean and sum of squares
    for every candidate d) on replications from the
    actual ensemble and on random series;
  * exact steady-state values by Fraction arithmetic
    and by numerical integration of the mixed
    wait distribution (atom 1-rho at 0, exponential
    tail), Little's law as a cross-check;
  * t and z quantiles from scipy;
  * fresh-seed coverage (seed never used by the
    script) for the headline configurations, checked
    against the printed coverages within combined
    binomial error, plus the qualitative certificates
    the workflow claims: naive coverage far below
    nominal in every row, batch coverage above naive
    in every row, half-width falling with run length,
    coverage falling as batches shrink at fixed n;
  * 200 seeded random (lam, mu) instances: exact
    formula identities, and 200 random series: MSER
    suffix formula against brute force, lag-1
    autocorrelation against its definition.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (relative tolerance
1e-6, absolute 1e-9 near zero; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import math
import os
import random
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy import stats
from scipy.integrate import quad

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "simout.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
PARAMS = {}
for name in ("lam", "mu", "conf", "seed_welch",
             "seed_long", "seed_cov", "seed_rho5",
             "seed_rho8", "Rw", "Nw", "chunk_w",
             "Nlong", "warmlong", "Rcov", "chunk_cov"):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found in simout.m")
    PARAMS[name] = float(m_.group(1))
check(PARAMS == {"lam": 0.9, "mu": 1.0, "conf": 0.95,
                 "seed_welch": 536001.0,
                 "seed_long": 536002.0,
                 "seed_cov": 536003.0,
                 "seed_rho5": 536004.0,
                 "seed_rho8": 536005.0, "Rw": 1000.0,
                 "Nw": 10000.0, "chunk_w": 100.0,
                 "Nlong": 220000.0, "warmlong": 20000.0,
                 "Rcov": 1000.0, "chunk_cov": 50.0},
      f"parameters in simout.m disagree: {PARAMS}")
LAM, MU = PARAMS["lam"], PARAMS["mu"]
RW, NW = int(PARAMS["Rw"]), int(PARAMS["Nw"])
CHUNK_W = int(PARAMS["chunk_w"])
NLONG, WARMLONG = int(PARAMS["Nlong"]), \
    int(PARAMS["warmlong"])
RCOV, CHUNK_COV = int(PARAMS["Rcov"]), \
    int(PARAMS["chunk_cov"])
SEED = {k: int(PARAMS["seed_" + k]) for k in
        ("welch", "long", "cov", "rho5", "rho8")}

# --- exact steady state, Fraction + integration -----
lam_f, mu_f = Fraction(9, 10), Fraction(1)
rho_f = lam_f / mu_f
wq_f = lam_f / (mu_f * (mu_f - lam_f))
check(rho_f == Fraction(9, 10) and wq_f == 9
      and 1 / (mu_f - lam_f) == 10
      and rho_f / (1 - rho_f) == 9
      and rho_f ** 2 / (1 - rho_f) == Fraction(81, 10),
      "Fraction steady-state values wrong")
var_f = rho_f * (2 - rho_f) / (mu_f - lam_f) ** 2
check(var_f == 99, f"Var(Wq) Fraction {var_f} != 99")
# mixed distribution: atom 1-rho at 0, else Exp(mu-lam)
rate = MU - LAM
dens = (LAM / MU) * rate  # rho*(mu-lam), t > 0
e1, _ = quad(lambda t: t * dens * math.exp(-rate * t),
             0, np.inf, epsabs=1e-12)
e2, _ = quad(lambda t: t * t * dens * math.exp(-rate * t),
             0, np.inf, epsabs=1e-11)
check(abs(e1 - 9.0) < 1e-9 and abs(e2 - e1 ** 2 - 99.0) < 1e-8,
      f"integrated wait moments {e1}, {e2 - e1 ** 2}")
check(abs(LAM * 10.0 - 9.0) < 1e-12
      and abs(LAM * 9.0 - 8.1) < 1e-12,
      "Little's law cross-check failed")
RHO = LAM / MU
WQ = LAM / (MU * (MU - LAM))
RELAX = 1.0 / (math.sqrt(MU) - math.sqrt(LAM)) ** 2
Z975 = float(stats.norm.ppf(0.975))
expected = [LAM, MU, RHO, WQ, 1.0 / (MU - LAM),
            RHO / (1 - RHO), RHO ** 2 / (1 - RHO),
            float(var_f), math.sqrt(float(var_f)), RELAX,
            PARAMS["conf"], Z975]


# --- stream replay ----------------------------------
def sim_waits(rng, R, N, lam, mu):
    """Waits for R x N from empty.  Draws mimic the
    script's rand(R,N) column-major fill; the wait
    computation is the reflected random walk, here
    certified against the Lindley recursion below."""
    serv = -np.log(rng.random(R * N)
                   .reshape(R, N, order="F")) / mu
    inter = -np.log(rng.random(R * N)
                    .reshape(R, N, order="F")) / lam
    U = serv[:, :-1] - inter[:, 1:]
    X = np.concatenate([np.zeros((R, 1)),
                        np.cumsum(U, axis=1)], axis=1)
    return X - np.minimum.accumulate(np.minimum(X, 0),
                                     axis=1)


def lindley(serv, inter):
    """Step-by-step Lindley recursion, vectorised
    across replications only."""
    R, N = serv.shape
    W = np.zeros((R, N))
    w = np.zeros(R)
    for i in range(1, N):
        w = np.maximum(0.0, w + serv[:, i - 1]
                       - inter[:, i])
        W[:, i] = w
    return W


# certificate: reflected form == Lindley recursion,
# and == event-by-event queue simulation (small case)
rng_cert = np.random.default_rng(20261226)
for trial, (R, N, lam_c) in enumerate(
        [(5, 300, 0.9), (3, 500, 0.5), (8, 200, 0.95)]):
    serv = rng_cert.exponential(1.0, (R, N))
    inter = rng_cert.exponential(1.0 / lam_c, (R, N))
    U = serv[:, :-1] - inter[:, 1:]
    X = np.concatenate([np.zeros((R, 1)),
                        np.cumsum(U, axis=1)], axis=1)
    refl = X - np.minimum.accumulate(np.minimum(X, 0),
                                     axis=1)
    check(np.max(np.abs(refl - lindley(serv, inter)))
          < 1e-10,
          f"trial {trial}: reflected != Lindley")
    # event simulation, first replication
    arr = np.cumsum(inter[0])
    dep = np.zeros(N)
    start = np.zeros(N)
    for i in range(N):
        start[i] = arr[i] if i == 0 else max(arr[i],
                                             dep[i - 1])
        dep[i] = start[i] + serv[0, i]
    check(np.max(np.abs((start - arr) - refl[0])) < 1e-10,
          f"trial {trial}: event sim != reflected")


def mser5(X):
    """MSER-5 truncation (customers) per row, suffix
    sums; search d over 0..H/2."""
    R, N = X.shape
    m = N // 5
    Y = X.reshape(R, m, 5).mean(axis=2)
    P = np.concatenate([np.zeros((R, 1)),
                        np.cumsum(Y, axis=1)], axis=1)
    Q = np.concatenate([np.zeros((R, 1)),
                        np.cumsum(Y ** 2, axis=1)], axis=1)
    dmax = m // 2
    cnt = m - np.arange(dmax + 1)
    ssuf = P[:, m:m + 1] - P[:, :dmax + 1]
    qsuf = Q[:, m:m + 1] - Q[:, :dmax + 1]
    mser = (qsuf - ssuf ** 2 / cnt) / cnt ** 2
    return np.argmin(mser, axis=1) * 5


def mser5_brute(x):
    """MSER-5 by the definition, one series."""
    N = len(x)
    m = N // 5
    Y = x.reshape(m, 5).mean(axis=1)
    best_d, best_v = 0, np.inf
    for d in range(m // 2 + 1):
        seg = Y[d:]
        v = float(np.sum((seg - seg.mean()) ** 2)) \
            / (m - d) ** 2
        if v < best_v:
            best_v, best_d = v, d * 5
    return best_d


def lag1(x):
    x = np.asarray(x, dtype=float)
    xc = x - x.mean()
    return float(np.sum(xc[:-1] * xc[1:])
                 / np.sum(xc ** 2))


# --- Welch ensemble, MSER, deletion ------------------
rng = np.random.default_rng(SEED["welch"])
colsum = np.zeros(NW)
est2 = np.zeros((RW, 6))
est10 = np.zeros((RW, 4))
d2 = np.zeros(RW, dtype=int)
d10 = np.zeros(RW, dtype=int)
del2 = [0, 100, 250, 500, 1000]
del10 = [0, 500, 1000]
first_chunk = None
for r1 in range(0, RW, CHUNK_W):
    W = sim_waits(rng, CHUNK_W, NW, LAM, MU)
    if first_chunk is None:
        first_chunk = W.copy()
    colsum += W.sum(axis=0)
    for j, dl in enumerate(del2):
        est2[r1:r1 + CHUNK_W, j] = \
            W[:, dl:2000].mean(axis=1)
    for j, dl in enumerate(del10):
        est10[r1:r1 + CHUNK_W, j] = \
            W[:, dl:10000].mean(axis=1)
    dd2 = mser5(W[:, :2000])
    dd10 = mser5(W)
    d2[r1:r1 + CHUNK_W] = dd2
    d10[r1:r1 + CHUNK_W] = dd10
    for i in range(CHUNK_W):
        est2[r1 + i, 5] = W[i, dd2[i]:2000].mean()
        est10[r1 + i, 3] = W[i, dd10[i]:10000].mean()
# certificate: MSER suffix formula == brute force on
# replications from the actual ensemble
for i in range(20):
    check(mser5_brute(first_chunk[i, :2000]) == d2[i],
          f"MSER brute H=2000 rep {i}")
    check(mser5_brute(first_chunk[i]) == d10[i],
          f"MSER brute H=10000 rep {i}")
ens = colsum / RW
cumens = np.cumsum(colsum) / RW
expected += [RW, NW]
welch_rows = []
for n in [1, 10, 25, 50, 100, 250, 500, 1000, 2000,
          5000, 10000]:
    lo = max(1, n - 249)
    smooth = float(ens[lo - 1:n].mean())
    cummean = float(cumens[n - 1] / n)
    welch_rows.append((n, float(ens[n - 1]), smooth,
                       cummean))
    expected += [n, ens[n - 1], smooth, cummean,
                 100 * (cummean / WQ - 1)]
check(ens[0] == 0.0 and welch_rows[0][3] == 0.0,
      "first customer must wait 0 from empty")
check(welch_rows[5][2] < WQ < welch_rows[7][2] + 0.5,
      "smoothed ensemble should approach WQ by n=1000")

mser_rows = []
for H, dd in [(2000, d2), (10000, d10)]:
    srt = np.sort(dd)
    row = [H, float(dd.mean()),
           float(srt[math.ceil(0.5 * RW) - 1]),
           float(srt[math.ceil(0.25 * RW) - 1]),
           float(srt[math.ceil(0.75 * RW) - 1]),
           float(srt[0]), float(srt[-1]),
           float(np.mean(dd == 0))]
    mser_rows.append(row)
    expected += row

del_rows = []
for j in range(6):
    dl = del2[j] if j < 5 else float(d2.mean())
    est = est2[:, j]
    row = [2000, dl, float(est.mean()),
           float(est.mean() - WQ),
           100 * (float(est.mean()) / WQ - 1),
           float(np.sqrt(np.mean((est - WQ) ** 2))),
           float(est.std(ddof=1)),
           float(est.std(ddof=1) / math.sqrt(RW))]
    del_rows.append(row)
    expected += row
for j in range(4):
    dl = del10[j] if j < 3 else float(d10.mean())
    est = est10[:, j]
    row = [10000, dl, float(est.mean()),
           float(est.mean() - WQ),
           100 * (float(est.mean()) / WQ - 1),
           float(np.sqrt(np.mean((est - WQ) ** 2))),
           float(est.std(ddof=1)),
           float(est.std(ddof=1) / math.sqrt(RW))]
    del_rows.append(row)
    expected += row
# certificates: deletion cuts the H=2000 bias, MSER-5
# is the worst bias in both horizons, and at H=10000
# the undeleted bias is already within ensemble error
check(abs(del_rows[4][3]) < abs(del_rows[0][3]),
      "deleting 1000 at H=2000 should cut |bias|")
check(abs(del_rows[5][3]) > abs(del_rows[0][3])
      and abs(del_rows[9][3]) > abs(del_rows[6][3]),
      "MSER-5 bias should exceed undeleted bias")
check(abs(del_rows[6][3]) < 2 * del_rows[6][7] + 0.05,
      "H=10000 undeleted bias should be small")

# --- one long run -----------------------------------
rng = np.random.default_rng(SEED["long"])
x = sim_waits(rng, 1, NLONG, LAM, MU)[0, WARMLONG:]
n_long = NLONG - WARMLONG
xmean, xsd = float(x.mean()), float(x.std(ddof=1))
hw_naive = Z975 * xsd / math.sqrt(n_long)
expected += [NLONG, WARMLONG, n_long, xmean, xsd,
             lag1(x), hw_naive, xmean - hw_naive,
             xmean + hw_naive,
             float(abs(xmean - WQ) <= hw_naive)]
check(lag1(x) > 0.98,
      f"lag-1 autocorrelation {lag1(x)} should exceed .98")
check(abs(xmean - WQ) > hw_naive,
      "naive interval should miss WQ on the long run")
long_rows = []
hw_k20 = sig2inf = None
for k in [5, 10, 20, 40, 100, 200]:
    m = n_long // k
    bm = x.reshape(k, m).mean(axis=1)
    bmean, bsd = float(bm.mean()), float(bm.std(ddof=1))
    hw = float(stats.t.ppf(0.975, k - 1)) * bsd \
        / math.sqrt(k)
    if k == 20:
        hw_k20, sig2inf = hw, m * float(bm.var(ddof=1))
    long_rows.append((k, m, bmean, bsd, hw, lag1(bm)))
    expected += [k, m, bmean, bsd, hw, bmean - hw,
                 bmean + hw,
                 float(abs(bmean - WQ) <= hw), lag1(bm)]
    check(abs(bmean - xmean) < 1e-9 * xmean,
          f"k={k}: batch grand mean != sample mean")
ratio_long = hw_k20 / hw_naive
expected += [ratio_long, n_long / ratio_long ** 2,
             sig2inf, math.sqrt(sig2inf)]
check(ratio_long > 10,
      f"half-width ratio {ratio_long} should exceed 10")
for target in [0.9, 0.45, 0.18]:
    n_req = math.ceil((Z975 * math.sqrt(sig2inf)
                       / target) ** 2)
    check(Z975 * math.sqrt(sig2inf / n_req) <= target
          < Z975 * math.sqrt(sig2inf / (n_req - 1)),
          f"n_req for target {target} not minimal")
    expected += [target, n_req]
for nn in [10000, 50000]:
    expected += [nn, Z975 * math.sqrt(sig2inf / nn)]


# --- coverage Monte Carlo ---------------------------
def cov_stats(est, hw, hwn, wq):
    return [float(est.mean()), float(est.mean() - wq),
            float(np.sqrt(np.mean((est - wq) ** 2))),
            float(hw.mean()),
            float(np.mean(np.abs(est - wq) <= hw)),
            float(hwn.mean()),
            float(np.mean(np.abs(est - wq) <= hwn)),
            float(hw.mean() / hwn.mean())]


def config_stats(W, warm, n, k):
    """Per-replication estimate and half-widths by
    direct slicing / 3-D reshape (the script uses
    cumulative-sum boundaries)."""
    X = W[:, warm:warm + n]
    est = X.mean(axis=1)
    hwn = Z975 * X.std(axis=1, ddof=1) / math.sqrt(n)
    bm = X.reshape(len(X), k, n // k).mean(axis=2)
    hw = float(stats.t.ppf(0.975, k - 1)) \
        * bm.std(axis=1, ddof=1) / math.sqrt(k)
    return est, hw, hwn


CFGS = [(1000, 2000, 20), (1000, 10000, 20),
        (1000, 20000, 20), (1000, 50000, 20),
        (1000, 20000, 10), (1000, 20000, 40),
        (1000, 20000, 100), (0, 10000, 20)]
est_c = np.zeros((RCOV, len(CFGS)))
hw_c = np.zeros((RCOV, len(CFGS)))
hwn_c = np.zeros((RCOV, len(CFGS)))
rng = np.random.default_rng(SEED["cov"])
for r1 in range(0, RCOV, CHUNK_COV):
    W = sim_waits(rng, CHUNK_COV, 51000, LAM, MU)
    for c, (warm, n, k) in enumerate(CFGS):
        e, h, hn = config_stats(W, warm, n, k)
        est_c[r1:r1 + CHUNK_COV, c] = e
        hw_c[r1:r1 + CHUNK_COV, c] = h
        hwn_c[r1:r1 + CHUNK_COV, c] = hn
expected += [RCOV, math.sqrt(0.95 * 0.05 / RCOV)]
cov_rows = []
for c, (warm, n, k) in enumerate(CFGS):
    row = [warm, n, k, n // k] + cov_stats(
        est_c[:, c], hw_c[:, c], hwn_c[:, c], WQ)
    cov_rows.append(row)
    expected += row
# qualitative certificates the workflow claims
for c, row in enumerate(cov_rows):
    check(row[10] < 0.15,
          f"config {c}: naive coverage {row[10]} not < .15")
    check(row[8] > row[10] + 0.4,
          f"config {c}: batch coverage not >> naive")
    check(row[11] > 8,
          f"config {c}: half-width ratio {row[11]} not > 8")
check(cov_rows[0][7] > cov_rows[1][7] > cov_rows[2][7]
      > cov_rows[3][7],
      "mean half-width should fall with run length")
check(cov_rows[3][8] > cov_rows[0][8],
      "coverage at n=50000 should exceed n=2000")
check(cov_rows[4][8] > cov_rows[2][8] > cov_rows[5][8]
      > cov_rows[6][8],
      "at fixed n, coverage should fall as batches shrink")
check(abs(cov_rows[7][5]) > abs(cov_rows[1][5]),
      "no warm-up deletion should bias more at n=10000")

# --- trap against utilisation -----------------------
rho_rows = []
for lam2, seed in [(0.5, SEED["rho5"]),
                   (0.8, SEED["rho8"])]:
    wq2 = lam2 / (MU * (MU - lam2))
    est_r = np.zeros(RCOV)
    hw_r = np.zeros(RCOV)
    hwn_r = np.zeros(RCOV)
    rng = np.random.default_rng(seed)
    for r1 in range(0, RCOV, 100):
        W = sim_waits(rng, 100, 11000, lam2, MU)
        e, h, hn = config_stats(W, 1000, 10000, 20)
        est_r[r1:r1 + 100] = e
        hw_r[r1:r1 + 100] = h
        hwn_r[r1:r1 + 100] = hn
    st = cov_stats(est_r, hw_r, hwn_r, wq2)
    row = [lam2, lam2 / MU, wq2, st[0], st[1], st[3],
           st[4], st[5], st[6], st[7]]
    rho_rows.append(row)
    expected += row
st = cov_rows[1]
row9 = [LAM, RHO, WQ, st[4], st[5], st[7], st[8],
        st[9], st[10], st[11]]
rho_rows.append(row9)
expected += row9
check(rho_rows[0][8] > rho_rows[1][8] > rho_rows[2][8],
      "naive coverage should fall as rho rises")
check(rho_rows[0][6] > rho_rows[2][6],
      "batch coverage at rho=.5 should exceed rho=.9")

# --- fresh-seed coverage, never used by the script --
rng = np.random.default_rng(999001)
R_FRESH = 400
fresh = {}
for warm, n, k in [(1000, 10000, 20), (1000, 20000, 100)]:
    est_f = np.zeros(R_FRESH)
    hw_f = np.zeros(R_FRESH)
    hwn_f = np.zeros(R_FRESH)
    # regenerate per configuration from one stream is
    # not needed; each config gets its own fresh draws
    for r1 in range(0, R_FRESH, 50):
        W = sim_waits(rng, 50, warm + n, LAM, MU)
        e, h, hn = config_stats(W, warm, n, k)
        est_f[r1:r1 + 50] = e
        hw_f[r1:r1 + 50] = h
        hwn_f[r1:r1 + 50] = hn
    fresh[(warm, n, k)] = cov_stats(est_f, hw_f, hwn_f, WQ)
for (warm, n, k), printed in [((1000, 10000, 20),
                               cov_rows[1]),
                              ((1000, 20000, 100),
                               cov_rows[6])]:
    f = fresh[(warm, n, k)]
    for idx_f, idx_p, lab in [(4, 8, "batch"),
                              (6, 10, "naive")]:
        p_pool = 0.5 * (f[idx_f] + printed[idx_p])
        se = math.sqrt(p_pool * (1 - p_pool)
                       * (1 / R_FRESH + 1 / RCOV))
        check(abs(f[idx_f] - printed[idx_p]) <= 4 * se,
              f"fresh {lab} coverage {f[idx_f]} vs printed "
              f"{printed[idx_p]} (4se={4 * se:.4f})")
    check(f[6] < 0.2 and f[4] > f[6] + 0.4,
          f"fresh config {(warm, n, k)}: trap absent")

# --- seeded random instances -------------------------
rng_py = random.Random(20261226)
for t in range(200):
    lam_r = rng_py.uniform(0.05, 0.99)
    mu_r = lam_r + rng_py.uniform(0.01, 2.0)
    rho_r = lam_r / mu_r
    wq_r = lam_r / (mu_r * (mu_r - lam_r))
    check(abs(wq_r - rho_r / (mu_r - lam_r))
          < 1e-12 * wq_r
          and abs(lam_r * (wq_r + 1 / mu_r)
                  - rho_r / (1 - rho_r)) < 1e-10,
          f"random {t}: steady-state identities")
    var_r = rho_r * (2 - rho_r) / (mu_r - lam_r) ** 2
    e1_r = rho_r / (mu_r - lam_r)
    check(abs(var_r - (2 * rho_r / (mu_r - lam_r) ** 2
                       - e1_r ** 2)) < 1e-10 * var_r,
          f"random {t}: Var(Wq) identity")
    # MSER suffix formula vs brute force, random series
    series = np.random.default_rng(77000 + t) \
        .normal(0, 1, 500).cumsum()
    check(mser5(series[None, :])[0] == mser5_brute(series),
          f"random {t}: MSER suffix != brute")
    xc = series - series.mean()
    check(abs(lag1(series)
              - float(np.sum(xc[:-1] * xc[1:])
                      / np.sum(xc ** 2))) < 1e-15,
          f"random {t}: lag1 definition")

# --- run the script and compare every value ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "simout.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    if abs(want) < 1e-6:
        check(abs(got - want) <= 1e-9,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation (exact "
      "steady state by Fraction arithmetic and by "
      "integration of the mixed wait distribution, "
      "seeded stream replayed chunk by chunk with "
      "column-major fills, deletion estimators by "
      "direct slicing, batch means by 3-D reshape, "
      "MSER-5 certified against its brute-force "
      "definition, reflected random walk certified "
      "against the Lindley recursion and an event "
      "simulation, fresh-seed coverage within combined "
      "binomial error, 200 seeded random instances; "
      "rel. tol. 1e-6).")

print(f"exact: rho {RHO:.6f} Wq {WQ:.6f} L "
      f"{RHO / (1 - RHO):.6f} Var {float(var_f):.6f} "
      f"relax {RELAX:.6f}.")
for n, e, s, c in welch_rows:
    print(f"welch n {n}: ens {e:.6f} smooth {s:.6f} "
          f"cum {c:.6f} bias% {100 * (c / WQ - 1):.6f}.")
for row in mser_rows:
    print(f"mser H {row[0]}: mean d {row[1]:.6f} median "
          f"{row[2]:.6f} q1 {row[3]:.6f} q3 {row[4]:.6f} "
          f"min {row[5]:.6f} max {row[6]:.6f} frac0 "
          f"{row[7]:.6f}.")
for row in del_rows:
    print(f"del H {row[0]} d {row[1]:.6f}: est "
          f"{row[2]:.6f} bias {row[3]:.6f} bias% "
          f"{row[4]:.6f} rmse {row[5]:.6f} sd {row[6]:.6f} "
          f"se {row[7]:.6f}.")
print(f"long: mean {xmean:.6f} sd {xsd:.6f} lag1 "
      f"{lag1(x):.6f} naive hw {hw_naive:.6f} ratio "
      f"{ratio_long:.6f} ESS {n_long / ratio_long ** 2:.6f} "
      f"sig2inf {sig2inf:.6f}.")
for k, m, bmean, bsd, hw, l1 in long_rows:
    print(f"long k {k} m {m}: mean {bmean:.6f} sdb "
          f"{bsd:.6f} hw {hw:.6f} lag1b {l1:.6f}.")
for row in cov_rows:
    print(f"cov warm {row[0]} n {row[1]} k {row[2]} m "
          f"{row[3]}: est {row[4]:.6f} bias {row[5]:.6f} "
          f"rmse {row[6]:.6f} hw {row[7]:.6f} covb "
          f"{row[8]:.6f} hwn {row[9]:.6f} covn "
          f"{row[10]:.6f} ratio {row[11]:.6f}.")
for row in rho_rows:
    print(f"rho lam {row[0]}: Wq {row[2]:.6f} est "
          f"{row[3]:.6f} bias {row[4]:.6f} hw {row[5]:.6f} "
          f"covb {row[6]:.6f} hwn {row[7]:.6f} covn "
          f"{row[8]:.6f} ratio {row[9]:.6f}.")
for cfg, f in fresh.items():
    print(f"fresh {cfg}: covb {f[4]:.6f} covn {f[6]:.6f} "
          f"hw {f[3]:.6f} hwn {f[5]:.6f}.")
