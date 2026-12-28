#!/usr/bin/env python3
"""Independent witness for crossdock.m (cross-dock
strip-door assignment: eight inbound trailers,
five strip doors, four fixed stack doors, seeded
flows and capacities, reefer restriction, fixed
door-opening charge; exact subset DP in the
script, three classical heuristics, travel-by-
door-count envelope, break-even opening charge,
door bans, capacity scaling, restriction values;
synthetic seeded instance).

Parameters are parsed out of crossdock.m and
cross-checked against the constants below.  Every
printed value is recomputed or certified by
routes different from the script's:

  * exact optima by a mixed-integer program
    (scipy/HiGHS): assignment binaries x[a,d],
    door binaries y[d], each trailer to exactly
    one door, x[a,d] <= y[d], a counted door
    takes at least one trailer, capacity and
    reefer limits as rows -- where the script
    runs subset DP over trailers;
  * travel(k) by the same MILP with the door
    count fixed at k and travel-only objective,
    so the F sweep, the smallest/largest optimal
    door counts and the break-even charge are
    certified from MILP values, and the totals
    just below/at/above the break-even are also
    solved directly as MILPs at those charges;
  * the printed optimal and heuristic
    assignments are certified directly: every
    trailer assigned, capacity and reefer limits
    kept, printed loads/travel/opening equal the
    assignment's true values, and the optimal
    assignment's cost equals the MILP optimum,
    so it is optimal regardless of tie-breaking;
  * capacity-scale door counts are certified
    against the minimum and maximum door count
    over all MILP optima at that scale
    (secondary objectives under a cost cap);
  * an LP relaxation of the same formulation
    bounds the optimum from below;
  * heuristics are also recomputed here with the
    script's stated tie rules and matched
    assignment for assignment;
  * the seeded instance is regenerated from the
    Park-Miller recurrence stated in the header.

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

import numpy as np
from scipy.optimize import Bounds, LinearConstraint
from scipy.optimize import milp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "crossdock.m"),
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


NT = int(scalar("nt"))
ND = int(scalar("nd"))
NO = int(scalar("no"))
F0 = scalar("F")
SEED = int(scalar("seed"))
W = scalar("W")
check((NT, ND, NO, F0, SEED, W)
      == (8, 5, 4, 200.0, 20261994, 40.0),
      "header constants drifted")
XIN = [0, 20, 40, 60, 80]
XOUT = [10, 35, 60, 85]
check("xin = [0 20 40 60 80];" in SRC, "xin drifted")
check("xout = [10 35 60 85];" in SRC, "xout drifted")
REEFER_T = {2, 6}
REEFER_D = {1, 3}

# --- regenerate the seeded instance --------------
state = SEED


def draw():
    global state
    state = (48271 * state) % 2147483647
    return state / 2147483647


FLOW = []
for a in range(NT):
    row = []
    for _b in range(NO):
        u = draw()
        row.append(0 if u < 0.30 else
                   4 + math.floor(13 * (u - 0.30) / 0.70))
    if sum(row) < 15:
        row[a % NO] += 12
    FLOW.append(row)
CAP = [72 + math.floor(31 * draw()) for _ in range(ND)]
VOL = [sum(r) for r in FLOW]
CENT = [sum(FLOW[a][b] * XOUT[b] for b in range(NO))
        / VOL[a] for a in range(NT)]
C = [[sum(FLOW[a][b] * (W + abs(XIN[d] - XOUT[b]))
          for b in range(NO)) for d in range(ND)]
     for a in range(NT)]

# --- MILP ----------------------------------------
# Variables: x[a,d] (NT*ND), y[d] (ND).
NV = NT * ND + ND


def xi(a, d):
    return a * ND + d


def solve_milp(F=F0, banned=None, capscale=1.0,
               use_reefer=True, use_cap=True,
               count_eq=None, cost_cap=None,
               objective="total", relax=False):
    """Return objective value, or None if
    infeasible.  objective: 'total' (travel +
    F*doors), 'travel', 'mincount', 'maxcount'
    (door count, under cost_cap)."""
    c = np.zeros(NV)
    if objective == "total":
        for a in range(NT):
            for d in range(ND):
                c[xi(a, d)] = C[a][d]
        c[NT * ND:] = F
    elif objective == "travel":
        for a in range(NT):
            for d in range(ND):
                c[xi(a, d)] = C[a][d]
    elif objective == "mincount":
        c[NT * ND:] = 1.0
    elif objective == "maxcount":
        c[NT * ND:] = -1.0
    rows, lo, hi = [], [], []

    def add(coefs, l_, h_):
        row = np.zeros(NV)
        for idx, val in coefs:
            row[idx] += val
        rows.append(row)
        lo.append(l_)
        hi.append(h_)

    for a in range(NT):
        add([(xi(a, d), 1.0) for d in range(ND)],
            1.0, 1.0)
    for a in range(NT):
        for d in range(ND):
            add([(xi(a, d), 1.0),
                 (NT * ND + d, -1.0)], -np.inf, 0.0)
            if use_reefer and a in REEFER_T \
                    and d not in REEFER_D:
                add([(xi(a, d), 1.0)], 0.0, 0.0)
    for d in range(ND):
        # A counted door takes at least one trailer.
        add([(xi(a, d), 1.0) for a in range(NT)]
            + [(NT * ND + d, -1.0)], 0.0, np.inf)
        if use_cap:
            add([(xi(a, d), float(VOL[a]))
                 for a in range(NT)],
                -np.inf, capscale * CAP[d])
    if banned is not None:
        add([(NT * ND + banned, 1.0)], 0.0, 0.0)
    if count_eq is not None:
        add([(NT * ND + d, 1.0) for d in range(ND)],
            count_eq, count_eq)
    if cost_cap is not None:
        add([(xi(a, d), C[a][d]) for a in range(NT)
             for d in range(ND)]
            + [(NT * ND + d, F) for d in range(ND)],
            -np.inf, cost_cap)
    integrality = np.zeros(NV) if relax else np.ones(NV)
    res = milp(c, integrality=integrality,
               bounds=Bounds(np.zeros(NV), np.ones(NV)),
               constraints=LinearConstraint(
                   np.array(rows), np.array(lo),
                   np.array(hi)))
    if res.x is None:
        return None
    return float(res.fun)


OPT = solve_milp()
check(OPT is not None, "base MILP infeasible")
LP_BOUND = solve_milp(relax=True)
check(LP_BOUND is not None and LP_BOUND <= OPT + 1e-6,
      "LP bound above MILP optimum")
TRAVELK = {k: solve_milp(count_eq=k,
                         objective="travel")
           for k in range(1, ND + 1)}


def envelope(Fv):
    vals = {k: TRAVELK[k] + Fv * k
            for k in range(1, ND + 1)
            if TRAVELK[k] is not None}
    tot = min(vals.values())
    ks = [k for k, v in vals.items()
          if abs(v - tot) <= 1e-9]
    return tot, min(ks), max(ks)


def price(asn):
    travel = sum(C[a][asn[a]] for a in range(NT))
    used = len(set(asn))
    load = [0] * ND
    for a in range(NT):
        load[asn[a]] += VOL[a]
    return travel + F0 * used, travel, used, load


def feas(asn):
    if any(d < 0 or d >= ND for d in asn):
        return False
    if any(a in REEFER_T and asn[a] not in REEFER_D
           for a in range(NT)):
        return False
    load = [0] * ND
    for a in range(NT):
        load[asn[a]] += VOL[a]
    return all(load[d] <= CAP[d] for d in range(ND))


# --- heuristics recomputed -----------------------
def greedy(order, mode):
    asn = [-1] * NT
    load = [0] * ND
    used = [False] * ND
    for a in order:
        cand = []
        for d in range(ND):
            if a in REEFER_T and d not in REEFER_D:
                continue
            if load[d] + VOL[a] > CAP[d]:
                continue
            key = (C[a][d] + (0 if used[d] else F0)
                   if mode == 1
                   else abs(XIN[d] - CENT[a]))
            cand.append((key, d))
        if not cand:
            return asn
        d = min(cand)[1]
        asn[a] = d
        load[d] += VOL[a]
        used[d] = True
    return asn


H1 = greedy(sorted(range(NT),
                   key=lambda a: (-VOL[a], a)), 1)
H2 = greedy(list(range(NT)), 2)
H3 = list(H1)
while True:
    cur = price(H3)[0]
    best = (cur, None)
    for a in range(NT):
        for d in range(ND):
            cand = list(H3)
            cand[a] = d
            if feas(cand) and price(cand)[0] < best[0]:
                best = (price(cand)[0], cand)
    for a in range(NT):
        for b in range(a + 1, NT):
            cand = list(H3)
            cand[a], cand[b] = cand[b], cand[a]
            if feas(cand) and price(cand)[0] < best[0]:
                best = (price(cand)[0], cand)
    if best[1] is None:
        break
    H3 = best[1]
HEUR = [H1, H2, H3]

BAN = {d: solve_milp(banned=d) for d in range(ND)}
SCALES = [0.8, 0.9, 1.0, 1.1, 1.25]
SCALE_OPT = {s: solve_milp(capscale=s) for s in SCALES}
SCALE_RANGE = {}
for s in SCALES:
    mn = solve_milp(capscale=s, objective="mincount",
                    cost_cap=SCALE_OPT[s] + 1e-6)
    mx = solve_milp(capscale=s, objective="maxcount",
                    cost_cap=SCALE_OPT[s] + 1e-6)
    SCALE_RANGE[s] = (round(mn), round(-mx))
NO_REEFER = solve_milp(use_reefer=False)
NO_CAP = solve_milp(use_cap=False)

# --- run the script ------------------------------
proc = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "crossdock.m")],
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


def take_assign(label):
    """Read NT assignment lines; certify the
    assignment directly; return it 0-based."""
    global pos
    asn = []
    for _a in range(NT):
        asn.append(int(round(printed[pos])) - 1
                   if pos < len(printed) else -1)
        pos += 1
    check(feas(asn),
          f"{label}: assignment infeasible {asn}")
    return asn


def take_block(label, want_asn=None):
    """total, travel, opening, used, [gap %],
    assignment, loads -- gap only for heuristics
    (want_asn given)."""
    global pos
    tot_p = printed[pos] if pos < len(printed) else -1
    pos += 1
    travel_p = printed[pos]
    pos += 1
    opening_p = printed[pos]
    pos += 1
    used_p = printed[pos]
    pos += 1
    if want_asn is not None:
        take(100 * (price(want_asn)[0] - OPT) / OPT,
             f"{label} gap %")
    asn = take_assign(label)
    tot, travel, used, load = price(asn)
    check(abs(tot_p - tot) <= 1e-9 + 1e-6 * tot,
          f"{label}: printed total {tot_p} != "
          f"assignment cost {tot}")
    check(abs(travel_p - travel)
          <= 1e-9 + 1e-6 * travel,
          f"{label}: printed travel mismatch")
    check(abs(opening_p - F0 * used) <= 1e-9,
          f"{label}: printed opening mismatch")
    check(used_p == used,
          f"{label}: printed doors {used_p} != {used}")
    for d in range(ND):
        take(load[d], f"{label} load door {d + 1}")
    if want_asn is not None:
        check(asn == want_asn,
              f"{label}: printed assignment != "
              f"recomputed {want_asn}")
    return asn, tot


# Header and instance.
for want, label in [(NT, "nt"), (ND, "nd"), (NO, "no"),
                    (F0, "F"), (SEED, "seed"),
                    (W, "W")]:
    take(want, label)
for d in range(ND):
    take(XIN[d], f"xin {d + 1}")
for b in range(NO):
    take(XOUT[b], f"xout {b + 1}")
for a in range(NT):
    take(VOL[a], f"trailer {a + 1} volume")
    take(1 if a in REEFER_T else 0,
         f"trailer {a + 1} reefer")
    for b in range(NO):
        take(FLOW[a][b], f"flow {a + 1},{b + 1}")
    take(CENT[a], f"trailer {a + 1} centroid")
for d in range(ND):
    take(CAP[d], f"door {d + 1} capacity")
    take(1 if d in REEFER_D else 0,
         f"door {d + 1} reefer plug")
take(sum(VOL), "total volume")
take(sum(CAP), "total capacity")
for a in range(NT):
    for d in range(ND):
        take(C[a][d], f"c {a + 1},{d + 1}")

# Optimum: printed assignment must attain the
# MILP optimum.
_opt_asn, opt_tot = take_block("optimum")
check(abs(opt_tot - OPT) <= 1e-6 * OPT,
      f"printed optimum {opt_tot} != MILP {OPT}")
KBASE = len(set(_opt_asn))

# Heuristics.
heur_costs = []
for h, want_asn in enumerate(HEUR, start=1):
    _asn, tot = take_block(f"H{h}", want_asn)
    heur_costs.append(tot)

# travel(k).
for k in range(1, ND + 1):
    take(k, f"k={k}")
    if TRAVELK[k] is None:
        take(-1, f"travel({k}) infeasible")
        take(-1, f"total k={k} infeasible")
    else:
        take(TRAVELK[k], f"travel({k})")
        take(TRAVELK[k] + F0 * k, f"total k={k}")

# F sweep from the MILP envelope; totals also
# solved directly at two sweep charges.
for Fv in [0, 50, 100, 150, 160, 200, 300, 400]:
    tot, kmin, kmax = envelope(Fv)
    take(Fv, f"sweep F={Fv}")
    take(tot, f"sweep F={Fv} total")
    take(kmin, f"sweep F={Fv} kmin")
    take(kmax, f"sweep F={Fv} kmax")
for Fv in [0, 400]:
    direct = solve_milp(F=float(Fv))
    check(abs(direct - envelope(Fv)[0])
          <= 1e-6 * direct,
          f"direct MILP at F={Fv} != envelope")

# Break-even.
FSTAR = TRAVELK[KBASE] - TRAVELK[KBASE + 1]
take(FSTAR, "Fstar")
take(TRAVELK[KBASE], "travel(kbase)")
take(TRAVELK[KBASE + 1], "travel(kbase+1)")
for df in (-1, 0, 1):
    tot, kmin, kmax = envelope(FSTAR + df)
    take(tot, f"total at Fstar{df:+d}")
    take(kmin, f"kmin at Fstar{df:+d}")
    take(kmax, f"kmax at Fstar{df:+d}")
    direct = solve_milp(F=float(FSTAR + df))
    check(abs(direct - tot) <= 1e-6 * direct,
          f"direct MILP at Fstar{df:+d} != envelope")

# Door bans.
for d in range(ND):
    take(d + 1, f"ban door {d + 1}")
    if BAN[d] is None:
        take(-1, f"ban {d + 1} infeasible")
        take(-1, f"ban {d + 1} increase")
        take(-1, f"ban {d + 1} increase %")
    else:
        take(BAN[d], f"ban {d + 1} total")
        take(BAN[d] - OPT, f"ban {d + 1} increase")
        take(100 * (BAN[d] - OPT) / OPT,
             f"ban {d + 1} increase %")

# Capacity scaling.
for s in SCALES:
    take(s, f"capscale {s}")
    take(SCALE_OPT[s], f"capscale {s} total")
    used_p = printed[pos] if pos < len(printed) else -1
    pos += 1
    mn, mx = SCALE_RANGE[s]
    check(mn <= used_p <= mx,
          f"capscale {s}: doors {used_p} outside "
          f"MILP range [{mn},{mx}]")
    take(SCALE_OPT[s] - F0 * used_p,
         f"capscale {s} travel")

# Restriction values.
take(NO_REEFER, "no-reefer total")
take(OPT - NO_REEFER, "reefer restriction cost")
take(NO_CAP, "no-capacity total")
take(OPT - NO_CAP, "capacity cost")

check(pos == len(printed),
      f"printed {len(printed)} numbers, "
      f"consumed {pos}")

print(f"optimum {OPT:.4f} at F={F0:g} "
      f"(doors {[d + 1 for d in sorted(set(_opt_asn))]}); "
      f"LP bound {LP_BOUND:.4f} "
      f"(gap {OPT - LP_BOUND:.4f}, "
      f"{100 * (OPT - LP_BOUND) / OPT:.2f}%).")
print("travel(k) "
      f"{[TRAVELK[k] for k in range(1, ND + 1)]}; "
      f"Fstar {FSTAR:.4f}.")
for h, cst in enumerate(heur_costs, start=1):
    print(f"H{h} {cst:.4f} "
          f"(gap {100 * (cst - OPT) / OPT:.2f}%).")
for d in range(ND):
    print(f"ban door {d + 1}: "
          + ("infeasible" if BAN[d] is None else
             f"{BAN[d]:.4f} "
             f"(+{100 * (BAN[d] - OPT) / OPT:.2f}%)")
          + ".")
print(f"reefer restriction costs "
      f"{OPT - NO_REEFER:.4f}; capacity costs "
      f"{OPT - NO_CAP:.4f}.")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
