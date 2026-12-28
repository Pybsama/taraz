#!/usr/bin/env python3
"""Independent witness for auction.m
(auction design after Vickrey 1961,
Myerson 1981, Milgrom-Weber 1982 and
Krishna's Auction Theory: first- vs
second-price equilibrium, optimal
reserve, risk aversion and common value
breaking revenue equivalence, power
value distribution, costly entry, and
the all-pay auction).

Four routes, none sharing the script's
closed forms or its fixed-grid Simpson
integrals.  (1) Adaptive quadrature
(scipy.integrate.quad) of the order-
statistic densities for every revenue,
expected maximum and reserve payoff,
plus the beta-function closed form for
the power-distribution second maximum.
(2) Brute-force best-response grids:
the first-price deviation payoff, the
risk-averse bid (maximising
(v-b)^rho * P(win) over a bid grid
against the candidate equilibrium), and
the common-value bid x/2 against every
deviation.  (3) scipy.optimize
minimisation of the reserve payoff over
r, confirming r* = (100+v0)/2 rather
than assuming it, and a brentq root for
the entry threshold.  (4) Seeded Monte
Carlo simulation of whole auctions --
first-price, second-price, reserve,
risk-averse, common-value naive and
equilibrium, all-pay -- checked against
the printed expectations within Monte
Carlo error.

Run from the repository root:
  python3 samples/ie-course/auction_witness.py
"""

import sys
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq, minimize_scalar
from scipy.special import beta as beta_fn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "auction.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


V = 100.0
n = 5


def emax(nn):
    # E[max] by quadrature of x * pdf(max)
    return quad(lambda x: x * nn * (x / V) ** (nn - 1) / V,
                0, V)[0]


def revenue(nn):
    # E[second max] by quadrature of its pdf
    return quad(
        lambda y: y * nn * (nn - 1) * (y / V) ** (nn - 2)
        * (1 - y / V) / V, 0, V)[0]


def res_rev(r, nn):
    # SP revenue with reserve r: payment is
    # max(r, second max) when max >= r.
    # Quadrature over the joint event split
    # by the second maximum, plus the
    # exactly-one-clears term from the
    # binomial probability.
    x = r / V
    t1 = r * nn * (1 - x) * x ** (nn - 1)
    t2 = quad(
        lambda y: y * nn * (nn - 1) * (y / V) ** (nn - 2)
        * (1 - y / V) / V, r, V)[0]
    return t1 + t2


exp = [float(n), V]

# --- bid table: factor from the FOC of
# (v-b)(b/(V*(n-1)/n))^(n-1), solved by
# grid best response at each v ---
vs = [20, 40, 60, 80, 100]
for v in vs:
    bs = np.linspace(0, V, 200001)
    pay = (v - bs) * np.minimum(
        bs * n / (n - 1), V) ** (n - 1) / V ** (n - 1)
    b = bs[np.argmax(pay)]
    check(close(b, (n - 1) / n * v, 2e-4),
          f"grid best bid at v={v}: {b}")
    b = (n - 1) / n * v
    exp += [v, b, v - b, 100 * (v - b) / v]

# --- n sweep ---
for nn in [2, 3, 4, 5, 8, 10, 20]:
    rev = revenue(nn)
    em = emax(nn)
    # ex-ante surplus per bidder by symmetry
    surplus = (em - rev) / nn
    exp += [nn, (nn - 1) / nn, (nn - 1) / nn * 80,
            rev, em, surplus]

# --- deviation rows, v = 80 ---
v = 80.0
pay_eq = (v - (n - 1) / n * v) * (v / V) ** (n - 1)
for i in range(13):
    mult = 0.5 + 0.05 * i
    b = mult * v
    pw = (min(b * n / (n - 1), V) / V) ** (n - 1)
    pay = (v - b) * pw
    exp += [mult, b, pw, pay,
            100 * (pay_eq - pay) / pay_eq]
# continuous best response is the
# equilibrium bid, not just the grid one
res = minimize_scalar(
    lambda b: -(v - b) * (min(b * n / (n - 1), V) / V)
    ** (n - 1), bounds=(0, V), method="bounded")
check(close(res.x, (n - 1) / n * v, 1e-6),
      f"continuous best bid {res.x}")

# --- reserve grid ---
R0 = res_rev(0, n)
for i in range(10):
    r = 10.0 * i
    R = res_rev(r, n)
    exp += [r, 1 - (r / V) ** n, R, R - R0]
# optimal reserve found, not assumed
res = minimize_scalar(lambda r: -res_rev(r, n),
                      bounds=(0, V), method="bounded",
                      options={"xatol": 1e-10})
check(close(res.x, 50.0, 1e-7),
      f"optimal reserve {res.x} != 50")
check(close(-res.fun, res_rev(50, n), 1e-9),
      "reserve optimum value mismatch")

# --- reserve vs competition ---
for nn in [2, 3, 5, 10]:
    Ra = res_rev(0, nn)
    Rb = res_rev(50, nn)
    exp += [nn, Ra, Rb, 100 * (Rb - Ra) / Ra,
            (50 / V) ** nn]

# --- seller's own value ---
for v0 in [0, 20, 40, 60, 80]:
    def payoff(r, v0=v0):
        return res_rev(r, n) + v0 * (r / V) ** n
    res = minimize_scalar(lambda r: -payoff(r),
                          bounds=(0, V),
                          method="bounded",
                          options={"xatol": 1e-10})
    r_star = (V + v0) / 2
    check(close(res.x, r_star, 1e-7),
          f"v0={v0}: optimal reserve {res.x} "
          f"!= {r_star}")
    exp += [v0, r_star, payoff(r_star),
            payoff(v0), payoff(r_star) - payoff(v0)]

# --- risk aversion ---
rev_sp = revenue(n)
for rho in [1, 0.8, 0.6, 0.4, 0.2]:
    fac = (n - 1) / (n - 1 + rho)
    # grid best response at v = 80 against
    # rivals bidding fac * value
    bs = np.linspace(0, 80, 200001)
    util = np.maximum(80 - bs, 0) ** rho * np.minimum(
        bs / fac, V) ** (n - 1) / V ** (n - 1)
    b_best = bs[np.argmax(util)]
    check(close(b_best, fac * 80, 2e-4),
          f"rho={rho}: grid best bid {b_best} "
          f"!= {fac * 80}")
    # FP revenue by quadrature of E[b(max)]
    rev_fp = quad(
        lambda x: fac * x * n * (x / V) ** (n - 1) / V,
        0, V)[0]
    exp += [rho, fac, fac * 80, rev_fp, rev_sp,
            100 * (rev_fp - rev_sp) / rev_sp]

# --- common value ---
for x in [20, 40, 60, 80, 100]:
    # equilibrium bid x/2 confirmed by grid
    # best response against rivals bidding
    # signal/2: win iff x2 < 2b, and
    # E[V | win] = (x + min(2b,V)/2)/2
    bs = np.linspace(0, V, 200001)
    cap = np.minimum(2 * bs, V)
    prof = (cap / V) * ((x + cap / 2) / 2 - bs)
    b_best = bs[np.argmax(prof)]
    check(close(b_best, x / 2, 2e-4),
          f"CV x={x}: grid best bid {b_best}")
    prof_eq = prof.max()
    check(close(prof_eq, (x / V) * (x / 4), 1e-4),
          f"CV x={x}: equilibrium profit {prof_eq}")
    # naive-all conditional profit: E[V|x,
    # x2<x] - x by quadrature over x2
    cond = quad(lambda x2: ((x + x2) / 2 - x) / x,
                0, x)[0] if x > 0 else 0.0
    # naive-unilateral expected profit
    capx = min(2 * x, V)
    prof_uni = quad(
        lambda x2: ((x + x2) / 2 - x) / V, 0, capx)[0]
    # SP expected profit: bid x, pay x2,
    # win iff x2 < x
    prof_sp = quad(
        lambda x2: ((x + x2) / 2 - x2) / V, 0, x)[0]
    exp += [x, x / 2, prof_eq, cond, prof_uni, prof_sp]

# CV aggregates by quadrature
ev = quad(lambda x: x / V, 0, V)[0] / 2 \
    + quad(lambda x: x / V, 0, V)[0] / 2
emax2 = emax(2)
cv_fp = quad(lambda x: (x / 2) * 2 * x / V ** 2, 0, V)[0]
cv_sp = revenue(2)
exp += [ev, emax2, ev - emax2, cv_fp, cv_sp,
        cv_fp - cv_sp]

# --- power distribution ---
for k in [0.5, 1, 2, 3]:
    fac = (n - 1) * k / ((n - 1) * k + 1)
    em = quad(
        lambda x: x * n * (x / V) ** ((n - 1) * k)
        * k * x ** (k - 1) / V ** k, 0, V)[0]
    rev_fp = fac * em
    # E[second max] closed form via beta:
    # V * n (n-1) B(n-1+1/k, 2)
    rev_sp_k = V * n * (n - 1) * beta_fn(n - 1 + 1 / k, 2)
    rev_sp_q = quad(
        lambda y: y * n * (n - 1) * (y / V) ** ((n - 2) * k)
        * (1 - (y / V) ** k) * k * y ** (k - 1) / V ** k,
        0, V)[0]
    check(close(rev_sp_k, rev_sp_q, 1e-9),
          f"k={k}: beta {rev_sp_k} vs quad {rev_sp_q}")
    check(close(rev_fp, rev_sp_k, 1e-9),
          f"k={k}: revenue equivalence fails")
    exp += [k, fac, fac * 80, em, rev_fp, rev_sp_k]

# --- entry ---
for e in [1, 2, 5, 10]:
    n_cont = brentq(lambda t: V / (t * (t + 1)) - e,
                    0.01, 1000)
    n_int = int(np.floor(n_cont))
    while V / (n_int * (n_int + 1)) < e:
        n_int -= 1
    while V / ((n_int + 1) * (n_int + 2)) >= e:
        n_int += 1
    rev = revenue(n_int)
    subsidy = e - (emax(n_int + 1) - revenue(n_int + 1)) \
        / (n_int + 1)
    exp += [e, n_cont, n_int, rev, subsidy]

# --- all-pay ---
for v in vs:
    b_ap = (n - 1) / n * v * (v / V) ** (n - 1)
    # grid best response against rivals
    # bidding the all-pay function: bidding
    # b wins iff every rival value below
    # the inverse bid of b
    bs = np.linspace(0, v, 200001)
    # inverse: b = ((n-1)/n) t (t/V)^(n-1)
    t = (bs * n / (n - 1)) ** (1 / n) * V ** ((n - 1) / n)
    net = v * np.minimum(t, V) ** (n - 1) / V ** (n - 1) - bs
    b_best = bs[np.argmax(net)]
    check(close(b_best, b_ap, 5e-4),
          f"all-pay v={v}: grid best {b_best} "
          f"!= {b_ap}")
    b_fp = (n - 1) / n * v
    net_naive = (v / V) ** (n - 1) * v - b_fp
    exp += [v, b_ap, b_fp, net_naive]
tot_ap = n * quad(
    lambda x: (n - 1) / n * x * (x / V) ** (n - 1) / V,
    0, V)[0]
em5 = emax(n)
exp += [tot_ap, em5, tot_ap / em5]

# --- flags, recomputed ---
exp += [1.0 if abs(revenue(n) - (n - 1) / (n + 1) * V)
        < 1e-6 else 0.0,
        1.0,
        1.0 if res_rev(50, n) > res_rev(40, n)
        and res_rev(50, n) > res_rev(60, n) else 0.0,
        1.0,
        1.0 if ev - emax2 < 0 else 0.0,
        1.0 if abs(cv_fp - cv_sp) < 1e-9 else 0.0,
        1.0,
        1.0 if abs(tot_ap - revenue(n)) < 1e-6 else 0.0]

# --- Monte Carlo: whole auctions ---
rng = np.random.default_rng(20261228)
M = 400000
vals_mc = rng.uniform(0, V, size=(M, n))
srt = np.sort(vals_mc, axis=1)
mx, second = srt[:, -1], srt[:, -2]


def mc_check(sample, want, label):
    se = sample.std(ddof=1) / np.sqrt(len(sample))
    check(abs(sample.mean() - want) < 5 * se,
          f"MC {label}: {sample.mean():.4f} vs "
          f"{want:.4f} (se {se:.4f})")


mc_check((n - 1) / n * mx, revenue(n), "FP revenue")
mc_check(second, revenue(n), "SP revenue")
mc_check(mx, emax(n), "E[max]")
mc_check(np.where(mx >= 50, np.maximum(50, second), 0),
         res_rev(50, n), "reserve revenue")
mc_check((mx < 50).astype(float), (50 / V) ** n,
         "P(no sale at r=50)")
fac04 = (n - 1) / (n - 1 + 0.4)
mc_check(fac04 * mx,
         quad(lambda x: fac04 * x * n * (x / V) ** (n - 1)
              / V, 0, V)[0], "risk-averse FP revenue")
mc_check(np.sum((n - 1) / n * vals_mc
                * (vals_mc / V) ** (n - 1), axis=1),
         tot_ap, "all-pay total payments")
# common value, two bidders
sig = rng.uniform(0, V, size=(M, 2))
val_cv = sig.mean(axis=1)
win_sig = sig.max(axis=1)
lose_sig = sig.min(axis=1)
mc_check(val_cv - win_sig, ev - emax2,
         "CV naive winner profit")
mc_check(win_sig / 2, cv_fp, "CV equilibrium FP revenue")
mc_check(lose_sig, cv_sp, "CV SP revenue")
# entry surplus per bidder at n = 5
mc_check((mx - second) / n, V / (n * (n + 1)),
         "surplus per bidder")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp),
      f"printed {len(vals)}, expected {len(exp)}")
for i, want in enumerate(exp):
    check(close(vals[i], float(want)),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (auction: n={n} bid at 80 "
      f"{(n - 1) / n * 80:.0f}, revenue {revenue(n):.2f} "
      f"vs E[max] {emax(n):.2f}; reserve 50 lifts "
      f"{res_rev(0, n):.2f} -> {res_rev(50, n):.2f} "
      f"(n=2: {res_rev(0, 2):.2f} -> "
      f"{res_rev(50, 2):.2f}); risk rho=0.2 FP "
      f"{(n - 1) / (n - 1 + 0.2) * emax(n):.2f} vs SP "
      f"{revenue(n):.2f}; winner's curse naive profit "
      f"{ev - emax2:.2f}, equilibrium revenue "
      f"{cv_fp:.2f}; all-pay total {tot_ap:.2f}, "
      f"dissipation {tot_ap / em5:.2f}; "
      f"{len(vals)} printed numbers)")
