#!/usr/bin/env python3
"""Independent witness for naorqueue.m (observable
M/M/1 queue admission and tolls after Naor,
Operations Research 17(5), 895-900, 1969:
potential arrivals lam, service mu, reward R,
waiting cost c per hour; customers who see the
queue join up to an equilibrium cap Ke, the
planner's cap Ks is lower, a toll interval
implements Ks, a revenue-maximising operator
chooses a still lower cap Kr, and both are
compared with the unobservable queue).

Different route from the .m throughout.  The .m
uses closed forms: Ke = floor(mu R/c), truncated
geometric pi_n, the closed-form mean L(K), and
golden-section optimisation of the unobservable
join probability.  Here Ke is found by scanning
the joining benefit R - c(n + 1)/mu over n;
stationary distributions at the three caps come
from solving the birth-death balance equations
as a linear system (generator with the
normalisation row), and every cap quantity --
balk probability, throughput, mean number,
welfare -- from explicit enumeration of states
0..K with recurrence weights, L summed as
sum n pi_n, never the closed form.  Social and
revenue caps are global argmaxima over an
enumeration of caps 0..400, so the .m search to
200 is checked for truncation.  The unobservable
queue is a truncated birth-death enumeration
(states 0..800) at birth rate lam q; its
equilibrium qe is a brentq root of the joining
benefit (or the boundary qe = 1 when the benefit
there is positive) and the planner q is a brentq
root of the first-order condition, the derivative
taken by complex step on the enumerated welfare.
Two further independent checks: flow balance
lam(1 - pi_K) = mu(1 - pi_0) from the linear
solve, and a seeded continuous-time simulation
of the birth-death process (80 replications,
5000 h each after 500 h warm-up) under the
equilibrium cap, the social midpoint toll, the
revenue toll, and both unobservable join
probabilities, whose time-average number,
throughput, balk fraction, welfare rate and
revenue rate must match the enumerated values
within five standard errors across replications.

Structural claims checked, not just numbers:
Ks < Ke and Kr < Ks at the base parameters,
Ks < Ke and Kr <= Ks in every sensitivity row
(they tie at lam = 14); marginal welfare
S(K) - S(K - 1) is positive up to Ks and
negative from Ks + 1 to 200, so the social cap
is the unique crossing; top-toll revenue rises
to Kr and falls after it; balk probability falls
and throughput and L rise with the cap; the
midpoint toll makes joining strictly profitable
at n = Ks - 1 and strictly unprofitable at
n = Ks, with the interval ends exactly the
indifference tolls; welfare orders as social >
revenue-max > unobservable planner > observable
equilibrium > unobservable equilibrium, so
visibility helps the planner and helps the
equilibrium separately, yet admission control
without visibility still beats visibility without
control; the unobservable implementing toll leaves
zero customer surplus while the observable
midpoint toll leaves positive surplus; Ks falls
as lam or c rises and rises as R or mu rises.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import os
import sys

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "naorqueue.m"),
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
    return abs(a - b) <= tol + 1e-8 * abs(b)


BASE = dict(lam=9.0, mu=10.0, R=29.0, c=20.0)


def variant(**kw):
    g = dict(BASE)
    g.update(kw)
    return g


# --- enumeration primitives ------------------------
def enum_caps(g, kmax=400):
    """Cap quantities for K = 0..kmax by explicit
    state enumeration: recurrence weights
    w_n = w_{n-1} lam/mu, cumulative sums give
    pi_K and L(K) = sum n pi_n for every cap."""
    w = np.empty(kmax + 1)
    w[0] = 1.0
    for n in range(1, kmax + 1):
        w[n] = w[n - 1] * g["lam"] / g["mu"]
    s0 = np.cumsum(w)
    s1 = np.cumsum(w * np.arange(kmax + 1))
    balk = w / s0
    balk[0] = 1.0
    leff = g["lam"] * (1 - balk)
    leff[0] = 0.0
    mean_l = s1 / s0
    mean_l[0] = 0.0
    welfare = g["R"] * leff - g["c"] * mean_l
    return balk, leff, mean_l, welfare


def cap_stats(g, k):
    balk, leff, mean_l, welfare = enum_caps(g, k)
    return balk[k], leff[k], mean_l[k], welfare[k]


def pi_solve(g, k):
    """Stationary distribution at cap k from the
    balance equations as a linear system."""
    if k == 0:
        return np.array([1.0])
    q = np.zeros((k + 1, k + 1))
    for n in range(k + 1):
        if n < k:
            q[n, n + 1] = g["lam"]
        if n > 0:
            q[n, n - 1] = g["mu"]
        q[n, n] = -q[n].sum()
    a = q.T.copy()
    a[-1, :] = 1.0
    rhs = np.zeros(k + 1)
    rhs[-1] = 1.0
    return np.linalg.solve(a, rhs)


def ke_scan(g):
    """Equilibrium cap by scanning the joining
    benefit over the number seen on arrival."""
    ke = 0
    n = 0
    while g["R"] - g["c"] * (n + 1) / g["mu"] >= 0:
        ke = n + 1
        n += 1
    return ke


def optima(g):
    ke = ke_scan(g)
    balk, leff, mean_l, welfare = enum_caps(g)
    ks = int(np.argmax(welfare))
    top_rev = np.array([(g["R"] - g["c"] * k / g["mu"])
                        * leff[k]
                        for k in range(len(leff))])
    kr = int(np.argmax(top_rev[1:ke + 1])) + 1 \
        if ke >= 1 else 0
    return ke, ks, kr


# --- unobservable queue by enumeration -------------
def unobs(q, g):
    """Join probability q: truncated birth-death
    enumeration, states 0..800, birth rate lam q.
    q may be complex (complex-step derivative)."""
    if q == 0:
        return 0.0, 1.0 / g["mu"], 0.0, 0.0
    ratio = g["lam"] * q / g["mu"]
    w = np.empty(801, dtype=complex)
    w[0] = 1.0
    for n in range(1, 801):
        w[n] = w[n - 1] * ratio
    pi = w / w.sum()
    mean_l = np.sum(np.arange(801) * pi)
    leff = g["lam"] * q
    w_soj = mean_l / leff
    welfare = g["R"] * leff - g["c"] * mean_l
    return leff, w_soj, mean_l, welfare


def unobs_welfare(q, g):
    return unobs(q, g)[3]


g = BASE
ke, ks, kr = optima(g)
balk, leff, mean_l, welfare = enum_caps(g)
pi_e = pi_solve(g, ke)
pi_s = pi_solve(g, ks)
pi_r = pi_solve(g, kr)
# Enumeration vs linear solve must agree.
for k, pi in ((ke, pi_e), (ks, pi_s), (kr, pi_r)):
    w = np.array([(g["lam"] / g["mu"]) ** n
                  for n in range(k + 1)])
    check(np.max(np.abs(pi - w / w.sum())) < 1e-12,
          f"linear-solve pi at cap {k} vs enumeration")
    check(abs(leff[k] - g["mu"] * (1 - pi[0])) < 1e-10,
          f"flow balance at cap {k}")

# --- expected printed stream -----------------------
exp = []


def add(v, tol=1e-6):
    exp.append((float(np.real(v)), tol))


w_e = mean_l[ke] / leff[ke]
lq_e = mean_l[ke] - (1 - pi_e[0])
for v in (g["lam"], g["mu"], g["R"], g["c"],
          g["lam"] / g["mu"], g["mu"] * g["R"] / g["c"],
          ke, 1 / g["mu"], balk[ke], 1 - balk[ke],
          leff[ke], mean_l[ke], lq_e, w_e,
          lq_e / leff[ke], g["R"] * leff[ke],
          g["c"] * mean_l[ke], welfare[ke],
          g["R"] - g["c"] * w_e, g["lam"] * balk[ke],
          pi_e[0]):
    add(v)

w_s = mean_l[ks] / leff[ks]
toll_lo = g["R"] - g["c"] * (ks + 1) / g["mu"]
toll_hi = g["R"] - g["c"] * ks / g["mu"]
toll_mid = (toll_lo + toll_hi) / 2
for v in (ks, balk[ks], leff[ks], mean_l[ks], w_s,
          g["R"] * leff[ks], g["c"] * mean_l[ks],
          welfare[ks], welfare[ks] - welfare[ke],
          100 * (welfare[ks] / welfare[ke] - 1),
          100 * (welfare[ks] - welfare[ke])
          / welfare[ks],
          toll_lo, toll_hi, toll_mid,
          toll_mid * leff[ks],
          welfare[ks] - toll_mid * leff[ks],
          toll_hi * leff[ks],
          welfare[ks] - toll_hi * leff[ks]):
    add(v)

toll_r = g["R"] - g["c"] * kr / g["mu"]
rev_r = toll_r * leff[kr]
for v in (kr, toll_r, balk[kr], leff[kr],
          mean_l[kr], mean_l[kr] / leff[kr], rev_r,
          welfare[kr], welfare[kr] - rev_r,
          100 * (1 - welfare[kr] / welfare[ks]),
          100 * (rev_r / (toll_mid * leff[ks]) - 1)):
    add(v)


def benefit_unobs(q):
    return g["R"] - g["c"] * unobs(q, g)[1].real


if g["R"] - g["c"] / g["mu"] <= 0:
    qe = 0.0
elif benefit_unobs(1.0) >= 0:
    qe = 1.0
else:
    qe = brentq(benefit_unobs, 0, 1, xtol=1e-13)


def deriv_unobs(q):
    h = 1e-7
    return unobs_welfare(q + 1j * h, g).imag / h


qs = brentq(deriv_unobs, 1e-9, 0.999, xtol=1e-13)
leff_ue, w_ue, l_ue, welf_ue = unobs(qe, g)
leff_us, w_us, l_us, welf_us = unobs(qs, g)
toll_us = g["R"] - g["c"] * w_us
for v in (qe, leff_ue, w_ue, l_ue, welf_ue):
    add(v)
add(qs, 2e-6)
for v in (leff_us, w_us, l_us, welf_us, toll_us,
          toll_us * leff_us,
          welf_us - toll_us * leff_us,
          welfare[ks] - welf_us,
          100 * (welfare[ks] / welf_us - 1)):
    add(v, 5e-5)
add(welfare[ke] - welf_ue)
add(100 * (welfare[ke] / welf_ue - 1))

for k in range(15):
    delta = welfare[k] - welfare[k - 1] if k else 0.0
    for v in (k, balk[k], leff[k], mean_l[k],
              welfare[k], delta,
              (g["R"] - g["c"] * k / g["mu"]) * leff[k]):
        add(v)

for n in range(15):
    add(n)
    add(pi_s[n] if n <= ks else 0.0)
    add(pi_e[n] if n <= ke else 0.0)
    add(g["R"] - g["c"] * (n + 1) / g["mu"])

sens_tables = [
    ("lam", [5, 7, 9, 11, 14]),
    ("R", [12, 20, 29, 40]),
    ("c", [5, 10, 20, 40]),
    ("mu", [8, 10, 12, 15]),
]
sens_rows = {}
for key, vals in sens_tables:
    sens_rows[key] = []
    for val in vals:
        gv = variant(**{key: float(val)})
        ke2, ks2, kr2 = optima(gv)
        _, _, _, welf2 = enum_caps(gv)
        sens_rows[key].append((val, ke2, ks2, kr2,
                               welf2[ke2], welf2[ks2]))
        for v in (val, ke2, ks2, kr2, welf2[ke2],
                  welf2[ks2]):
            add(v)

top_rev = np.array([(g["R"] - g["c"] * k / g["mu"])
                    * leff[k] for k in range(15)])
for v in (abs(leff[ke] - g["mu"] * (1 - pi_e[0])),
          abs(leff[ks] - g["mu"] * (1 - pi_s[0])),
          welfare[ks] - welfare[ks - 1],
          welfare[ks + 1] - welfare[ks],
          rev_r - top_rev[kr - 1],
          rev_r - top_rev[kr + 1],
          abs(welf_us - toll_us * leff_us),
          g["R"] - toll_mid - g["c"] * ks / g["mu"],
          g["R"] - toll_mid
          - g["c"] * (ks + 1) / g["mu"],
          1.0 if ks < ke else 0.0,
          1.0 if kr < ks else 0.0,
          1.0 if welfare[ks] > welfare[kr]
          > welfare[ke] else 0.0):
    add(v, 1e-7)

check(len(exp) == 346, f"expected stream {len(exp)}")

# --- structural claims -----------------------------
check(ks < ke and kr < ks, "cap ordering at base")
for key, rows in sens_rows.items():
    check(all(r[2] < r[1] and r[3] <= r[2]
              for r in rows),
          f"cap ordering in {key} sensitivity")
delta = np.diff(welfare[:201])
check(all(delta[k - 1] > 0 for k in range(1, ks + 1)),
      "marginal welfare not positive up to Ks")
check(all(delta[k - 1] < 0
          for k in range(ks + 1, 201)),
      "marginal welfare not negative after Ks")
check(all(top_rev[k] < top_rev[k + 1]
          for k in range(1, kr)),
      "top-toll revenue not rising to Kr")
check(all(top_rev[k] > top_rev[k + 1]
          for k in range(kr, 14)),
      "top-toll revenue not falling after Kr")
check(all(balk[k] > balk[k + 1] for k in range(1, 14)),
      "balk probability not falling in cap")
check(all(leff[k] < leff[k + 1] for k in range(14)),
      "throughput not rising in cap")
check(all(mean_l[k] < mean_l[k + 1]
          for k in range(14)),
      "mean number not rising in cap")
check(g["R"] - toll_mid - g["c"] * ks / g["mu"] > 0
      > g["R"] - toll_mid - g["c"] * (ks + 1) / g["mu"],
      "midpoint toll does not implement Ks")
check(abs(g["R"] - toll_hi - g["c"] * ks / g["mu"])
      < 1e-12
      and abs(g["R"] - toll_lo
              - g["c"] * (ks + 1) / g["mu"]) < 1e-12,
      "toll interval ends not indifference tolls")
check(welfare[ks] > welfare[kr] > welf_us.real
      > welfare[ke] > welf_ue.real,
      "welfare ordering social>rev>unobs>eq")
check(abs(welf_us - toll_us * leff_us) < 1e-9,
      "unobservable toll surplus not zero")
check(welfare[ks] - toll_mid * leff[ks] > 0,
      "observable midpoint surplus not positive")
check(qs < qe, "planner q not below equilibrium q")
ks_lam = [r[2] for r in sens_rows["lam"]]
ks_r = [r[2] for r in sens_rows["R"]]
ks_c = [r[2] for r in sens_rows["c"]]
ks_mu = [r[2] for r in sens_rows["mu"]]
check(all(a >= b for a, b in zip(ks_lam, ks_lam[1:])),
      "Ks not non-increasing in lam")
check(all(a <= b for a, b in zip(ks_r, ks_r[1:])),
      "Ks not non-decreasing in R")
check(all(a >= b for a, b in zip(ks_c, ks_c[1:])),
      "Ks not non-increasing in c")
check(all(a <= b for a, b in zip(ks_mu, ks_mu[1:])),
      "Ks not non-decreasing in mu")

# --- seeded continuous-time simulation -------------
def simulate(policies, reps=80, horizon=5000.0,
             warmup=500.0, seed=20261227):
    """Birth-death simulation, vectorised over
    replications x policies.  Each policy is
    (birth rate, cap, toll); arrivals finding the
    cap present balk.  Returns per-policy arrays of
    per-replication (Lbar, throughput, balk
    fraction, welfare rate, revenue rate)."""
    rng = np.random.default_rng(seed)
    npol = len(policies)
    birth = np.repeat([p[0] for p in policies], reps)
    cap = np.repeat([p[1] for p in policies], reps)
    toll = np.repeat([p[2] for p in policies], reps)
    m = npol * reps
    n = np.zeros(m, dtype=np.int64)
    clock = np.zeros(m)
    int_l = np.zeros(m)
    joins = np.zeros(m)
    balks = np.zeros(m)
    arrivals = np.zeros(m)
    span = horizon - warmup
    while np.any(clock < horizon):
        active = clock < horizon
        rate = birth + g["mu"] * (n > 0)
        dt = rng.exponential(1.0 / rate)
        seg = np.minimum(clock + dt, horizon) \
            - np.maximum(clock, warmup)
        int_l += np.where(active,
                          n * np.maximum(seg, 0), 0)
        clock = clock + dt
        in_window = active & (clock > warmup) \
            & (clock <= horizon)
        arrival = rng.random(m) < birth / rate
        join = arrival & (n < cap)
        balk_ev = arrival & (n >= cap)
        depart = (~arrival) & (n > 0)
        joins += in_window & join
        balks += in_window & balk_ev
        arrivals += in_window & arrival
        n = n + join - depart
    lbar = int_l / span
    thr = joins / span
    balk_frac = np.where(arrivals > 0,
                         balks / np.maximum(arrivals, 1),
                         0)
    welf = g["R"] * thr - g["c"] * lbar
    rev = toll * thr
    out = []
    for i in range(npol):
        sl = slice(i * reps, (i + 1) * reps)
        out.append((lbar[sl], thr[sl], balk_frac[sl],
                    welf[sl], rev[sl]))
    return out


def sim_check(sim_vals, expected, label):
    mean = float(np.mean(sim_vals))
    se = float(np.std(sim_vals, ddof=1)
               / np.sqrt(len(sim_vals)))
    check(abs(mean - expected) <= 5 * se + 1e-12,
          f"sim {label} {mean} vs {expected} "
          f"(5se {5 * se})")


obs_policies = [(g["lam"], ke, 0.0),
                (g["lam"], ks, toll_mid),
                (g["lam"], kr, toll_r)]
obs_expected = [(mean_l[ke], leff[ke], balk[ke],
                 welfare[ke], 0.0),
                (mean_l[ks], leff[ks], balk[ks],
                 welfare[ks], toll_mid * leff[ks]),
                (mean_l[kr], leff[kr], balk[kr],
                 welfare[kr], rev_r)]
for sim, expected, label in zip(
        simulate(obs_policies), obs_expected,
        ("equilibrium", "social toll", "revenue toll")):
    for vals, want, metric in zip(
            sim, expected,
            ("L", "throughput", "balk", "welfare",
             "revenue")):
        sim_check(vals, want, f"{label} {metric}")

unobs_policies = [(g["lam"] * qe, 10 ** 9, 0.0),
                  (g["lam"] * qs, 10 ** 9, toll_us.real)]
unobs_expected = [(l_ue.real, leff_ue.real,
                   welf_ue.real, 0.0),
                  (l_us.real, leff_us.real,
                   welf_us.real,
                   (toll_us * leff_us).real)]
for sim, expected, label in zip(
        simulate(unobs_policies, seed=20261228),
        unobs_expected,
        ("unobservable eq", "unobservable planner")):
    for vals, want, metric in zip(
            (sim[0], sim[1], sim[3], sim[4]), expected,
            ("L", "throughput", "welfare", "revenue")):
        sim_check(vals, want, f"{label} {metric}")

# --- run the .m twice through mr.run_source --------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 346, f"printed {len(v)}, expected 346")
for i, (want, tol) in enumerate(exp):
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (naorqueue: lam "
      f"{g['lam']:g}/h, mu {g['mu']:g}/h, R {g['R']:g}, "
      f"c {g['c']:g}/h; equilibrium cap Ke {ke} "
      f"(balk {balk[ke]:.4f}, throughput "
      f"{leff[ke]:.4f}/h, L {mean_l[ke]:.4f}, "
      f"welfare {welfare[ke]:.4f}/h) vs social cap "
      f"Ks {ks} (balk {balk[ks]:.4f}, throughput "
      f"{leff[ks]:.4f}/h, L {mean_l[ks]:.4f}, "
      f"welfare {welfare[ks]:.4f}/h, gain "
      f"{100 * (welfare[ks] / welfare[ke] - 1):.2f}%); "
      f"implementing toll ({toll_lo:g}, {toll_hi:g}], "
      f"midpoint {toll_mid:g} revenue "
      f"{toll_mid * leff[ks]:.4f}/h; revenue-max cap "
      f"Kr {kr} toll {toll_r:g} revenue {rev_r:.4f}/h "
      f"welfare {welfare[kr]:.4f}/h; unobservable "
      f"qe {qe:g} welfare {welf_ue.real:.4f}/h, "
      f"planner q {qs:.6f} welfare "
      f"{welf_us.real:.4f}/h toll {toll_us.real:.4f}; "
      f"balance-equation linear solve + state "
      f"enumeration to cap 400 + FOC-root planner q "
      f"+ seeded birth-death simulation (80 reps x "
      f"5000 h, 5 policies) vs .m closed forms, "
      f"two mr.run_source runs identical, "
      f"346 printed numbers).")
