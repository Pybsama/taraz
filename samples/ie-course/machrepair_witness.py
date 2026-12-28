#!/usr/bin/env python3
"""Independent witness for machrepair.m (machine
repair with spare machines: N = 40 operating
positions, finite-source failures, c repairmen
and S spare machines as substitute levers priced
per hour; exact joint optimum over the 12x13
grid, four heuristics, three sensitivity sweeps
re-solved exactly; synthetic instance).

Parameters are parsed out of machrepair.m and
cross-checked against the constants below.  Every
printed value is recomputed or certified by
routes different from the script's:

  * steady states by solving the global balance
    equations pQ = 0, sum(p) = 1 as a dense
    linear system (numpy), where the script uses
    the detailed-balance weight recurrence; each
    distribution used for a printed optimum,
    heuristic or sensitivity point is certified:
    probabilities sum to 1, none is negative,
    the balance residual max|pQ| is at round-off
    level, and the throughput identity
    mu*E[busy] = lam*(N - E[(K-S)+]) holds --
    repairs per hour equal failures per hour;
  * the joint optimum, second best, heuristics
    and every sensitivity optimum by exhaustive
    scan of costs built from those linear-system
    steady states (downtime-price and spare-price
    sweeps reuse the base E[(K-S)+] grid, which
    those prices do not move; the failure-rate
    sweep recomputes every steady state);
  * the H4 Erlang-C leg in exact rational
    arithmetic (a = 4 exactly, fractions), and
    the H4 Poisson leg from scipy's Poisson
    survival function via
    E[(X-S)+] = a*P(X>=S) - S*P(X>S),
    where the script sums a truncated pmf.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import math
import os
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "machrepair.m"),
           encoding="utf-8").read()

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def scalar(name):
    m_ = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    check(m_ is not None, f"{name} not found")
    return float(m_.group(1))


N = int(scalar("N"))
LAM = scalar("lam")
MU = scalar("mu")
WAGE = scalar("wage")
SPARE = scalar("spare")
DOWN = scalar("down")
CMAX = int(scalar("cmax"))
SMAX = int(scalar("smax"))
CBASE = int(scalar("cbase"))
check((N, LAM, MU, WAGE, SPARE, DOWN, CMAX, SMAX,
       CBASE)
      == (40, 0.05, 0.5, 35, 50, 150, 12, 12, 4),
      "header constants drifted")
A_LOAD = N * LAM / MU

# --- steady state by global balance --------------
_cache = {}


def steady(lam, c, S):
    """Solve pQ = 0, sum p = 1 directly.
    Returns (p, ed, eu, eb)."""
    key = (lam, c, S)
    if key in _cache:
        return _cache[key]
    M = N + S
    Q = np.zeros((M + 1, M + 1))
    for k in range(M + 1):
        if k < M:
            Q[k, k + 1] = lam * min(N, M - k)
        if k > 0:
            Q[k, k - 1] = min(k, c) * MU
        Q[k, k] = -Q[k].sum()
    A = Q.T.copy()
    A[-1, :] = 1.0
    b = np.zeros(M + 1)
    b[-1] = 1.0
    p = np.linalg.solve(A, b)
    ks = np.arange(M + 1)
    ed = float(ks @ p)
    eu = float(np.maximum(ks - S, 0) @ p)
    eb = float(np.minimum(ks, c) @ p)
    out = (p, Q, ed, eu, eb)
    _cache[key] = out
    return out


def certify(lam, c, S, label):
    p, Q, ed, eu, eb = steady(lam, c, S)
    check(abs(p.sum() - 1) <= 1e-9,
          f"{label}: probabilities sum {p.sum()}")
    check(p.min() >= -1e-12,
          f"{label}: negative probability {p.min()}")
    resid = float(np.abs(p @ Q).max())
    check(resid <= 1e-9,
          f"{label}: balance residual {resid}")
    check(abs(MU * eb - lam * (N - eu)) <= 1e-9,
          f"{label}: throughput identity "
          f"{MU * eb} vs {lam * (N - eu)}")
    return p, ed, eu, eb


def cost(lam, c, S, wage=WAGE, spare=SPARE,
         down=DOWN):
    _p, _Q, _ed, eu, _eb = steady(lam, c, S)
    return wage * c + spare * S + down * eu


def eu_of(lam, c, S):
    return steady(lam, c, S)[3]


# Base grid from linear-system steady states.
GRID = {(c, S): cost(LAM, c, S)
        for c in range(1, CMAX + 1)
        for S in range(SMAX + 1)}
ranked = sorted(GRID.items(), key=lambda kv: kv[1])
(OPTC, OPTS), OPTV = ranked[0]
(SECC, SECS), SECV = ranked[1]
check(len({round(v, 9) for v in GRID.values()})
      == len(GRID), "grid costs not all distinct")

# --- heuristics ----------------------------------
H1C = min(range(1, CMAX + 1),
          key=lambda c: GRID[c, 0])
H2S = min(range(SMAX + 1),
          key=lambda S: GRID[CBASE, S])
path = [(CBASE, 0)]
cc, cS = CBASE, 0
while True:
    changed = False
    bc = min(range(1, CMAX + 1),
             key=lambda c: GRID[c, cS])
    if bc != cc:
        cc, changed = bc, True
        path.append((cc, cS))
    bS = min(range(SMAX + 1),
             key=lambda S: GRID[cc, S])
    if bS != cS:
        cS, changed = bS, True
        path.append((cc, cS))
    if not changed:
        break

# H4 Erlang-C leg, exact rationals (a = 4).
a_frac = Fraction(N) * Fraction(5, 100) \
    / Fraction(1, 2)
check(a_frac == 4, f"offered load {a_frac} != 4")
h4c_best = None
for c in range(int(a_frac) + 1, CMAX + 1):
    ssum = sum(a_frac ** k
               / math.factorial(k)
               for k in range(c))
    tail = (a_frac ** c / math.factorial(c)) \
        / (1 - a_frac / c)
    erlangc = tail / (ssum + tail)
    rho = a_frac / c
    Lval = a_frac + erlangc * rho / (1 - rho)
    approx = WAGE * c + DOWN * float(Lval)
    if h4c_best is None or approx < h4c_best[1]:
        h4c_best = (c, approx, float(erlangc),
                    float(Lval))
H4C, H4C_APPROX, H4_ERLANG, H4_L = h4c_best

# H4 Poisson leg via scipy survival function.
h4S_best = None
for S in range(SMAX + 1):
    excess = A_LOAD * stats.poisson.sf(S - 1, A_LOAD) \
        - S * stats.poisson.sf(S, A_LOAD)
    approx = SPARE * S + DOWN * excess
    if h4S_best is None or approx < h4S_best[1]:
        h4S_best = (S, approx, excess)
H4S, H4S_APPROX, H4_EXCESS = h4S_best

HEUR = [(H1C, 0), (CBASE, H2S), (cc, cS),
        (H4C, H4S)]

# --- sensitivity sweeps --------------------------
def best_grid(lam, wage, spare, down):
    best = None
    for c in range(1, CMAX + 1):
        for S in range(SMAX + 1):
            v = wage * c + spare * S \
                + down * eu_of(lam, c, S)
            if best is None or v < best[2]:
                best = (c, S, v, eu_of(lam, c, S))
    return best


DOWN_SWEEP = [(d,) + best_grid(LAM, WAGE, SPARE, d)
              for d in (50, 75, 100, 125, 150,
                        200, 250, 300)]
LAM_SWEEP = [(l,) + best_grid(l, WAGE, SPARE, DOWN)
             for l in (0.02, 0.03, 0.04, 0.05,
                       0.06, 0.08, 0.10)]
SPARE_SWEEP = [(s,) + best_grid(LAM, WAGE, s, DOWN)
               for s in (10, 25, 40, 50, 70,
                         100, 150)]

# --- run the script ------------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "machrepair.m")],
    capture_output=True, text=True, cwd=ROOT)
check(proc.returncode == 0,
      f"taraz exit {proc.returncode}: "
      f"{proc.stderr[-500:]}")
printed = [float(tok) for tok in proc.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) else None
    pos += 1
    ok = got is not None and abs(got - want) \
        <= 1e-9 + 1e-6 * abs(want)
    check(ok, f"{label}: printed {got}, want {want}")


# Header and derived.
for want, label in [(N, "N"), (LAM, "lam"),
                    (MU, "mu"), (WAGE, "wage"),
                    (SPARE, "spare"), (DOWN, "down"),
                    (CMAX, "cmax"), (SMAX, "smax"),
                    (CBASE, "cbase"),
                    (A_LOAD, "offered load"),
                    (1 / LAM, "MTBF"),
                    (1 / MU, "MTTR")]:
    take(want, label)

# Full grid.
for c in range(1, CMAX + 1):
    for S in range(SMAX + 1):
        take(GRID[c, S], f"grid c={c} S={S}")

# Optimum block, certified distribution.
p, ed, eu, eb = certify(LAM, OPTC, OPTS, "optimum")
take(OPTC, "optimum c")
take(OPTS, "optimum S")
take(OPTV, "optimum total")
take(WAGE * OPTC, "optimum wage part")
take(SPARE * OPTS, "optimum spare part")
take(DOWN * eu, "optimum downtime part")
take(ed, "optimum E[K]")
take(eu, "optimum E[(K-S)+]")
take(eb, "optimum E[busy]")
take(eb / OPTC, "optimum utilisation")
take(1 - eu / N, "optimum filled fraction")
take(float(p[:OPTS + 1].sum()), "optimum P(K<=S)")
take(float(p[0]), "optimum P(K=0)")
take(MU * eb, "optimum repair throughput")
take(LAM * (N - eu), "optimum failure throughput")
take(SECV, "second-best cost")
take(SECC, "second-best c")
take(SECS, "second-best S")
take(SECV - OPTV, "margin over second best")
check(OPTV < SECV, "optimum not below second best")
check(0 < OPTC < CMAX and 0 < OPTS < SMAX,
      "optimum not interior to grid")

# Approximation diagnostics.
take(H4C, "H4 c")
take(H4C_APPROX, "H4 M/M/c approx cost")
take(H4_ERLANG, "H4 Erlang C")
take(H4_L, "H4 L")
take(H4S, "H4 S")
take(H4S_APPROX, "H4 Poisson approx cost")
take(H4_EXCESS, "H4 Poisson excess")

# Heuristics, each certified.
heur_costs = []
for h, (hc, hS) in enumerate(HEUR, start=1):
    _p, hed, heu, _heb = certify(
        LAM, hc, hS, f"H{h}")
    hv = GRID[hc, hS]
    heur_costs.append(hv)
    take(hc, f"H{h} c")
    take(hS, f"H{h} S")
    take(hv, f"H{h} total")
    take(100 * (hv - OPTV) / OPTV, f"H{h} gap %")
    take(hed, f"H{h} E[K]")
    take(heu, f"H{h} E[(K-S)+]")
check(heur_costs[2] == OPTV,
      "coordinate descent did not reach optimum")
check(all(heur_costs[h] > OPTV
          for h in (0, 1, 3)),
      "H1/H2/H4 should all miss the optimum")

# Coordinate path.
take(len(path), "coordinate path length")
for i, (pc, pS) in enumerate(path):
    take(pc, f"path {i + 1} c")
    take(pS, f"path {i + 1} S")
    take(GRID[pc, pS], f"path {i + 1} cost")
check(path[-1] == (OPTC, OPTS),
      "coordinate path does not end at optimum")

# Sensitivity sweeps; certify each optimum point.
for sweep, lam_of in ((DOWN_SWEEP, lambda v: LAM),
                      (LAM_SWEEP, lambda v: v),
                      (SPARE_SWEEP, lambda v: LAM)):
    for val, bc, bS, bv, beu in sweep:
        certify(lam_of(val), bc, bS,
                f"sweep {val} optimum")
        take(val, f"sweep parameter {val}")
        take(bc, f"sweep {val} c")
        take(bS, f"sweep {val} S")
        take(bv, f"sweep {val} cost")
        take(beu, f"sweep {val} E[(K-S)+]")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum c={OPTC} S={OPTS} cost {OPTV:.4f} "
      f"(wage {WAGE * OPTC:.0f} + spare "
      f"{SPARE * OPTS:.0f} + downtime "
      f"{DOWN * eu:.4f}); E[K]={ed:.4f} "
      f"E[(K-S)+]={eu:.4f} E[busy]={eb:.4f} "
      f"util={eb / OPTC:.4f} filled="
      f"{1 - eu / N:.6f} P(K<=S)="
      f"{float(p[:OPTS + 1].sum()):.4f}; "
      f"second best ({SECC},{SECS}) {SECV:.4f} "
      f"margin {SECV - OPTV:.4f}.")
for h, ((hc, hS), hv) in enumerate(
        zip(HEUR, heur_costs), start=1):
    print(f"H{h} ({hc},{hS}) {hv:.4f} "
          f"(gap {100 * (hv - OPTV) / OPTV:.2f}%).")
print(f"H4 approx: M/M/c c={H4C} cost "
      f"{H4C_APPROX:.4f} ErlangC={H4_ERLANG:.4f} "
      f"L={H4_L:.4f}; Poisson S={H4S} cost "
      f"{H4S_APPROX:.4f} excess={H4_EXCESS:.4f}.")
print("coordinate path "
      + " -> ".join(f"({pc},{pS}):"
                    f"{GRID[pc, pS]:.2f}"
                    for pc, pS in path) + ".")
print("downtime sweep "
      + ", ".join(f"{d}:({bc},{bS})/{bv:.2f}"
                  for d, bc, bS, bv, _e
                  in DOWN_SWEEP) + ".")
print("failure-rate sweep "
      + ", ".join(f"{l}:({bc},{bS})/{bv:.2f}"
                  for l, bc, bS, bv, _e
                  in LAM_SWEEP) + ".")
print("spare-price sweep "
      + ", ".join(f"{s}:({bc},{bS})/{bv:.2f}"
                  for s, bc, bS, bv, _e
                  in SPARE_SWEEP) + ".")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
