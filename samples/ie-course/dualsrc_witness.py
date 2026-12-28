#!/usr/bin/env python3
"""Independent witness for dualsrc.m
(dual sourcing: slow order x at cs = 18
before Normal(1000, 300) seasonal demand,
fast expedite at ce = 32 after demand is
seen, price 50, salvage 5; after Fisher
and Raman 1996).

Four routes, none sharing the script's
loss-function algebra.  (1) The printed
stream is rebuilt by numerical quadrature
of the season profit over the demand
density, piecewise in D (below x, between
x and x+Ke, above x+Ke); optima come from
brentq on the textbook derivative and are
cross-checked by a brute-force grid over x
maximising the quadrature profit.
(2) Seeded Monte Carlo seasons for the
base policy, a capped fast lane
(Ke = 200), the fast-down mixture and the
correlated surge: mean profit and surge
fill rate against the analytic values,
batch standard errors.  (3) Closed
anchors: fractile 14/27, classic fractile
32/45, ce = 2*cs - s = 31 at x* = mu,
cs threshold ce - (ce-s)*Phi(-mu/sigma)
at x* = 0, P(D<0), fast-only profit below
the round 18000 by the negative-demand
tail.  (4) Break-even certificates: every
printed threshold is bracketed by sign
checks of its defining equation just
below and above, and the capacity /
expedite-cost / sigma monotonicities are
recomputed, not read off the stream.

Run from the repository root:
  python3 samples/ie-course/dualsrc_witness.py
"""

import math
import random
import sys
from pathlib import Path

import numpy as np
from scipy import integrate, stats
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "dualsrc.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


MU, SIG, P, S, CS, CE = \
    1000.0, 300.0, 50.0, 5.0, 18.0, 32.0
INF = 1e9


def quad_profit(x, ke=INF, m=MU, sg=SIG,
                ce=CE, cs=CS):
    """Season profit by quadrature over D."""
    dist = stats.norm(m, sg)

    def below(d):
        return (P * d - cs * x + S * (x - d)) \
            * dist.pdf(d)

    def middle(d):
        return (P * d - cs * x - ce * (d - x)) \
            * dist.pdf(d)

    def above(d):
        return (P * (x + ke) - cs * x
                - ce * ke) * dist.pdf(d)

    v, _ = integrate.quad(below, -np.inf, x)
    if ke >= INF / 2:
        w, _ = integrate.quad(middle, x, np.inf)
        return v + w
    w, _ = integrate.quad(middle, x, x + ke)
    u, _ = integrate.quad(above, x + ke, np.inf)
    return v + w + u


def quad_exp(x, ke=INF, m=MU, sg=SIG):
    dist = stats.norm(m, sg)
    if ke >= INF / 2:
        v, _ = integrate.quad(
            lambda d: (d - x) * dist.pdf(d),
            x, np.inf)
        return v
    v, _ = integrate.quad(
        lambda d: (d - x) * dist.pdf(d),
        x, x + ke)
    return v + ke * dist.sf(x + ke)


def quad_left(x, m=MU, sg=SIG):
    dist = stats.norm(m, sg)
    v, _ = integrate.quad(
        lambda d: (x - d) * dist.pdf(d),
        -np.inf, x)
    return v


def quad_unfilled(x, ke, m=MU, sg=SIG):
    dist = stats.norm(m, sg)
    if ke >= INF / 2:
        return 0.0
    v, _ = integrate.quad(
        lambda d: (d - x - ke) * dist.pdf(d),
        x + ke, np.inf)
    return v


def deriv(x, ke=INF, m=MU, sg=SIG, ce=CE,
          cs=CS):
    return (P - cs
            - (P - ce) * stats.norm.cdf(
                (x + ke - m) / sg)
            - (ce - S) * stats.norm.cdf(
                (x - m) / sg))


def xopt(ke=INF, m=MU, sg=SIG, ce=CE, cs=CS):
    if deriv(0.0, ke, m, sg, ce, cs) <= 0:
        return 0.0
    return brentq(
        lambda x: deriv(x, ke, m, sg, ce, cs),
        0.0, m + 5 * sg, xtol=1e-12)


def mix_profit(x, q, m2):
    return ((1 - q) * quad_profit(x)
            + q * quad_profit(x, 0.0, m=m2))


def mix_deriv(x, q, m2):
    return ((1 - q) * deriv(x)
            + q * deriv(x, 0.0, m=m2))


def mix_xopt(q, m2):
    return brentq(lambda x: mix_deriv(x, q, m2),
                  0.0, m2 + 5 * SIG, xtol=1e-12)


# --- rebuild the printed stream ---
exp = [MU, SIG, P, S, CS, CE]
frac = (CE - CS) / (CE - S)
xstar = xopt()
prof = quad_profit(xstar)
exp += [frac, stats.norm.ppf(frac), xstar,
        prof, quad_exp(xstar),
        quad_left(xstar), quad_exp(xstar),
        stats.norm.cdf((xstar - MU) / SIG), 1.0,
        P * MU, CS * xstar,
        CE * quad_exp(xstar),
        S * quad_left(xstar), deriv(xstar),
        stats.norm.cdf(-MU / SIG),
        (P - CS) / (P - S)]

grid = []
for gx in range(0, 2001, 200):
    gp = quad_profit(float(gx))
    grid.append((gx, gp))
    exp += [gx, gp, quad_exp(float(gx)),
            quad_left(float(gx)),
            deriv(float(gx)),
            100 * (prof - gp) / prof]

x_slow = xopt(0.0)
slow_prof = quad_profit(x_slow, 0.0)
naive = [(x_slow, 0.0), (0.0, INF), (MU, INF),
         (x_slow, INF), (MU + SIG, INF),
         (MU / 2, INF)]
naive_prof = []
for nx, nke in naive:
    np_ = quad_profit(nx, nke)
    naive_prof.append(np_)
    exp += [nx, np_, prof - np_,
            100 * (prof - np_) / prof,
            quad_exp(nx, nke), quad_left(nx)]

kes = [0, 50, 100, 150, 200, 300, 450, 700,
       1200]
cap_prof = []
for ke in kes:
    kx = xopt(float(ke))
    kp = quad_profit(kx, float(ke))
    cap_prof.append(kp)
    exp += [ke, kx, kp, quad_exp(kx, float(ke)),
            quad_unfilled(kx, float(ke)),
            1 - quad_unfilled(kx, float(ke)) / MU,
            kp - slow_prof]

ces = [20, 24, 28, 32, 36, 40, 45, 49]
ce_x = []
for cj in ces:
    cx = xopt(ce=float(cj))
    ce_x.append(cx)
    cp = quad_profit(cx, ce=float(cj))
    exp += [cj, (cj - CS) / (cj - S), cx, cp,
            quad_profit(0.0, ce=float(cj)),
            cp - slow_prof]

sigs = [50, 100, 200, 300, 450, 600]
sig_gain = []
for sg in sigs:
    sx = xopt(sg=float(sg))
    sp = quad_profit(sx, sg=float(sg))
    ssx = xopt(0.0, sg=float(sg))
    ssp = quad_profit(ssx, 0.0, sg=float(sg))
    sig_gain.append(sp - ssp)
    exp += [sg, sx, sp, ssp, sp - ssp,
            100 * (sp - ssp) / ssp]

# break-evens, each by its own brentq
be_ce_mu = brentq(lambda c: xopt(ce=c) - MU,
                  CS + 0.01, P - 0.01, xtol=1e-12)
be_ke99 = brentq(
    lambda ke: quad_profit(xopt(ke), ke)
    - 0.99 * prof, 0.0, 3000.0, xtol=1e-10)
be_ke999 = brentq(
    lambda ke: quad_profit(xopt(ke), ke)
    - 0.999 * prof, 0.0, 3000.0, xtol=1e-10)


def gain_sigma(sg):
    return (quad_profit(xopt(sg=sg), sg=sg)
            - quad_profit(xopt(0.0, sg=sg), 0.0,
                          sg=sg))


be_sig = brentq(lambda sg: gain_sigma(sg) - 1000,
                10.0, 1500.0, xtol=1e-10)


def gain_ce(c):
    return quad_profit(xopt(ce=c), ce=c) \
        - slow_prof


be_ce500 = brentq(lambda c: gain_ce(c) - 500,
                  CS + 0.01, P - 0.001,
                  xtol=1e-12)
be_ce100 = brentq(lambda c: gain_ce(c) - 100,
                  CS + 0.01, P - 0.001,
                  xtol=1e-12)
be_cs0 = brentq(lambda c: deriv(0.0, cs=c),
                CS, 40.0, xtol=1e-12)


def surge_regret(q):
    rx = mix_xopt(q, 1600.0)
    return mix_profit(rx, q, 1600.0) \
        - mix_profit(xstar, q, 1600.0)


be_q500 = brentq(lambda q: surge_regret(q) - 500,
                 0.01, 0.6, xtol=1e-12)
exp += [be_ce_mu, be_ke99, be_ke999, be_sig,
        be_ce500, be_ce100, be_cs0, be_q500]

down_regret = []
for q in [0.0, 0.1, 0.2, 0.3, 0.5]:
    rx = mix_xopt(q, MU)
    rp = mix_profit(rx, q, MU)
    bp = mix_profit(xstar, q, MU)
    down_regret.append(rp - bp)
    exp += [q, rx, rp, bp, rp - bp]

q = 0.15
rx = mix_xopt(q, 1600.0)
rp = mix_profit(rx, q, 1600.0)
bp = mix_profit(xstar, q, 1600.0)
unf_base = quad_unfilled(xstar, 0.0, m=1600.0)
unf_rob = quad_unfilled(rx, 0.0, m=1600.0)
exp += [q, rx, rp, bp, rp - bp, prof,
        bp - prof, unf_base, 1 - unf_base / 1600,
        unf_rob, 1 - unf_rob / 1600, rx - xstar]

exp += [1, 1, 1, 1, 1, 1, 1, 1]

# --- anchors and certificates ---
check(close(frac, 14 / 27), "fractile 14/27")
check(close((P - CS) / (P - S), 32 / 45),
      "classic fractile 32/45")
check(close(be_ce_mu, 2 * CS - S, 1e-9),
      f"ce at x*=mu {be_ce_mu} != 31")
check(close(be_cs0, CE - (CE - S)
            * stats.norm.cdf(-MU / SIG), 1e-9),
      "cs zero threshold closed form")
check(naive_prof[1] < 18000
      and naive_prof[1] > 17990,
      f"fast-only {naive_prof[1]} tail")
check(abs(deriv(xstar)) < 1e-8,
      "derivative at x*")
check(deriv(xstar - 1) > 0
      and deriv(xstar + 1) < 0,
      "derivative sign change")

# brute-force grid over x, quadrature profit
best_x, best_p = None, -1e18
for gx in range(0, 2001, 5):
    gp = quad_profit(float(gx))
    if gp > best_p:
        best_p, best_x = gp, gx
check(abs(best_x - xstar) <= 5,
      f"grid argmax {best_x} vs x* {xstar}")
check(best_p <= prof + 1e-6,
      "grid profit above analytic optimum")
check(abs(max(grid, key=lambda t: t[1])[0]
          - xstar) <= 200, "coarse grid argmax")

# monotonicities recomputed
check(all(cap_prof[i] >= cap_prof[i - 1]
          for i in range(1, len(cap_prof))),
      "capacity profit monotone")
check(all(ce_x[i] >= ce_x[i - 1]
          for i in range(1, len(ce_x))),
      "x* rises with ce")
check(all(sig_gain[i] >= sig_gain[i - 1]
          for i in range(1, len(sig_gain))),
      "gain rises with sigma")
check(down_regret[-1] > down_regret[1] > 0,
      "down regret grows with q")

# break-even brackets: defining equation
# changes sign across each threshold
check(xopt(ce=be_ce_mu - 0.05) < MU
      < xopt(ce=be_ce_mu + 0.05),
      "ce-mu bracket")
for be, tgt in [(be_ke99, 0.99),
                (be_ke999, 0.999)]:
    check(quad_profit(xopt(be - 1), be - 1)
          < tgt * prof
          < quad_profit(xopt(be + 1), be + 1),
          f"Ke {tgt} bracket")
check(gain_sigma(be_sig - 1) < 1000
      < gain_sigma(be_sig + 1), "sigma bracket")
check(gain_ce(be_ce500 - 0.05) > 500
      > gain_ce(be_ce500 + 0.05), "ce500 bracket")
check(gain_ce(be_ce100 - 0.05) > 100
      > gain_ce(be_ce100 + 0.05), "ce100 bracket")
check(deriv(0.0, cs=be_cs0 - 0.01) > 0
      > deriv(0.0, cs=be_cs0 + 0.01),
      "cs0 bracket")
check(surge_regret(be_q500 - 0.005) < 500
      < surge_regret(be_q500 + 0.005),
      "q500 bracket")

# headline losses, recomputed
check(close(100 * (prof - naive_prof[0])
            / prof, 4.81, 0.01),
      "slow-only loss %")
check(close(100 * (prof - naive_prof[1])
            / prof, 37.44, 0.01),
      "fast-only loss %")
check(prof - naive_prof[2] < 5,
      "mean-order loss under 5")
check(close(1 - unf_base / 1600, 0.6319, 0.001),
      "surge fill at base x")

# --- Monte Carlo seasons ---
rng = random.Random(20261227)


def season(x, ke, m=MU):
    d = rng.gauss(m, SIG)
    exped = min(max(d - x, 0.0), ke)
    served = min(d, x + ke)
    return (P * served - CS * x - CE * exped
            + S * max(x - d, 0.0))


def sim(fn, n=200000, batches=20):
    per = n // batches
    means = []
    for _ in range(batches):
        means.append(sum(fn() for _ in range(per))
                     / per)
    mean = sum(means) / batches
    var = sum((v - mean) ** 2 for v in means) \
        / (batches - 1)
    return mean, math.sqrt(var / batches)


m1, se1 = sim(lambda: season(xstar, INF))
check(abs(m1 - prof) < 4 * se1,
      f"sim base {m1:.1f} vs {prof:.1f} "
      f"(se {se1:.1f})")
kx200 = xopt(200.0)
cap200 = quad_profit(kx200, 200.0)
m2, se2 = sim(lambda: season(kx200, 200.0))
check(abs(m2 - cap200) < 4 * se2,
      f"sim Ke200 {m2:.1f} vs {cap200:.1f} "
      f"(se {se2:.1f})")


def surge_season():
    if rng.random() < 0.15:
        return season(xstar, 0.0, m=1600.0)
    return season(xstar, INF)


m3, se3 = sim(surge_season)
check(abs(m3 - bp) < 4 * se3,
      f"sim surge {m3:.1f} vs {bp:.1f} "
      f"(se {se3:.1f})")


def down_season():
    ke = 0.0 if rng.random() < 0.2 else INF
    return season(xstar, ke)


down_bp = mix_profit(xstar, 0.2, MU)
m4, se4 = sim(down_season)
check(abs(m4 - down_bp) < 4 * se4,
      f"sim down {m4:.1f} vs {down_bp:.1f} "
      f"(se {se4:.1f})")

# surge fill rate by simulation
fills = []
for _ in range(100000):
    d = rng.gauss(1600.0, SIG)
    fills.append(min(d, xstar) / 1600.0)
sim_fill = sum(fills) / len(fills)
check(abs(sim_fill - (1 - unf_base / 1600))
      < 0.005,
      f"sim surge fill {sim_fill:.4f}")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == len(exp) == 324,
      f"printed {len(vals)}, expected 324")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness "
          f"{want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (dualsrc: "
      f"fractile {frac:.4f} x* {xstar:.2f} "
      f"profit {prof:.2f} expedited "
      f"{quad_exp(xstar):.2f} leftover "
      f"{quad_left(xstar):.2f}; slow-only "
      f"x {x_slow:.2f} profit {slow_prof:.2f} "
      f"loss {100 * (prof - slow_prof) / prof:.2f}%, "
      f"fast-only loss "
      f"{100 * (prof - naive_prof[1]) / prof:.2f}%, "
      f"mean loss {prof - naive_prof[2]:.2f}, "
      f"classic+exp loss "
      f"{prof - naive_prof[3]:.2f}; Ke99 "
      f"{be_ke99:.2f} Ke99.9 {be_ke999:.2f}, "
      f"ce at x*=mu {be_ce_mu:.4f}, sigma gain1000 "
      f"{be_sig:.2f}, ce gain500 {be_ce500:.2f} "
      f"gain100 {be_ce100:.2f}, cs0 {be_cs0:.4f}, "
      f"q regret500 {be_q500:.4f}; surge q0.15 "
      f"robust x {rx:.2f} regret {rp - bp:.2f} "
      f"fill {1 - unf_base / 1600:.4f}; "
      f"sim base {m1:.1f} vs {prof:.1f}, "
      f"Ke200 {m2:.1f} vs {cap200:.1f}, "
      f"surge {m3:.1f} vs {bp:.1f}, "
      f"down {m4:.1f} vs {down_bp:.1f}; "
      f"two mr.run_source runs identical).")
