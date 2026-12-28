#!/usr/bin/env python3
"""Independent witness for milkrun.m (milk-run
design: exact set partition of 8 suppliers into
cyclic collection routes, each route at its
optimal frequency f = max(sqrt(H/(2(F+cT))),
D/Q), against direct shipping and the single
route, plus a timetable-menu variant and
sensitivity sweeps; synthetic seeded instance).

Parameters are parsed out of milkrun.m and
cross-checked against the constants below.
Every printed value is recomputed by routes
different from the script's:

  * subset tour lengths by brute-force
    permutation TSP -- the script runs
    Held-Karp DP over subsets;
  * the optimal partition by enumerating all
    4140 set partitions of 8 suppliers -- the
    script runs subset DP; the printed routes
    are additionally certified directly: they
    partition the supplier set, each printed
    tour/frequency/cost/load matches an
    independent recomputation for that member
    set, loads respect capacity, and the total
    equals the brute-force optimum;
  * optimal frequencies by scipy
    minimize_scalar on the route cost over a
    bracket, checked against the closed form
    the script uses, for every subset at base
    parameters;
  * the seeded instance regenerated from the
    Park-Miller recurrence stated in the
    header.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each
comparison and each certificate counts as one
check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys

from scipy.optimize import minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "milkrun.m"),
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


N = int(scalar("n"))
F0 = scalar("F")
C0 = scalar("c")
Q0 = scalar("Q")
SEED = int(scalar("seed"))
check((N, F0, C0, Q0, SEED)
      == (8, 80.0, 1.2, 14.0, 20261226),
      "parameters disagree with constants")
MENU = [1 / 5, 1 / 3, 1 / 2, 2 / 3, 1, 3 / 2, 2, 3]

# --- regenerate the seeded instance ------------
state = SEED
xs, ys, ds, hs = [], [], [], []
for _ in range(N):
    state = (48271 * state) % 2147483647
    ang = 2 * math.pi * state / 2147483647
    state = (48271 * state) % 2147483647
    rad = 10 + 30 * state / 2147483647
    state = (48271 * state) % 2147483647
    ds.append(1 + 3 * state / 2147483647)
    state = (48271 * state) % 2147483647
    hs.append(10 + 15 * state / 2147483647)
    xs.append(rad * math.cos(ang))
    ys.append(rad * math.sin(ang))


def dist(i, j):
    xi, yi = (0.0, 0.0) if i < 0 else (xs[i], ys[i])
    xj, yj = (0.0, 0.0) if j < 0 else (xs[j], ys[j])
    return math.hypot(xi - xj, yi - yj)


# --- subset tours by brute-force permutations --
TOUR = {}
for mask in range(1, 1 << N):
    members = [i for i in range(N) if mask >> i & 1]
    TOUR[mask] = min(
        dist(-1, p[0])
        + sum(dist(p[k], p[k + 1])
              for k in range(len(p) - 1))
        + dist(p[-1], -1)
        for p in itertools.permutations(members))
check(len(TOUR) == 255, "subset tour count")


def aggregates(mask):
    members = [i for i in range(N) if mask >> i & 1]
    return (sum(ds[i] for i in members),
            sum(hs[i] * ds[i] for i in members))


def route(mask, F, c, Q, hscale=1.0, menu=False):
    """(cost, f, tour, load, bound) closed form."""
    D, H = aggregates(mask)
    H *= hscale
    K = F + c * TOUR[mask]
    fmin = D / Q
    if menu:
        f = min((m for m in MENU if m >= fmin - 1e-12),
                key=lambda m: m * K + H / (2 * m))
    else:
        f = max(math.sqrt(H / (2 * K)), fmin)
    return (f * K + H / (2 * f), f, TOUR[mask],
            D / f, 1 if abs(f - fmin) <= 1e-9
            * max(1.0, fmin) else 0)


# frequencies by numerical minimisation, every
# subset at base parameters
for mask in range(1, 1 << N):
    D, H = aggregates(mask)
    K = F0 + C0 * TOUR[mask]
    fmin = D / Q0
    res = minimize_scalar(
        lambda f: f * K + H / (2 * f),
        bounds=(fmin, max(10.0, 4 * fmin)),
        method="bounded",
        options={"xatol": 1e-12})
    cost, f, _, load, _ = route(mask, F0, C0, Q0)
    check(abs(res.fun - cost) <= 1e-6 * cost,
          f"subset {mask}: scipy cost {res.fun} "
          f"vs closed form {cost}")
    check(load <= Q0 + 1e-9,
          f"subset {mask}: load {load} over Q")


def all_partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in all_partitions(rest):
        for k in range(len(part)):
            yield (part[:k] + [[first] + part[k]]
                   + part[k + 1:])
        yield [[first]] + part


PARTITIONS = list(all_partitions(list(range(N))))
check(len(PARTITIONS) == 4140,
      f"Bell(8) partitions {len(PARTITIONS)}")


def mask_of(members):
    return sum(1 << i for i in members)


def optimum(F, c, Q, hscale=1.0, menu=False):
    """(total, route count) by brute-force
    enumeration of every set partition."""
    sub_cost = {mask: route(mask, F, c, Q, hscale,
                             menu)[0]
                for mask in TOUR}
    best = min(
        (sum(sub_cost[mask_of(s)] for s in part),
         len(part)) for part in PARTITIONS)
    return best


def direct_total(F, c, Q, hscale=1.0):
    return sum(route(1 << i, F, c, Q, hscale)[0]
               for i in range(N))


FULL = (1 << N) - 1

# --- expected printed sequence -----------------
# Fixed blocks as a flat list; the two partition
# blocks are verified by cursor with route
# certificates, since route order is the DP's.
expected = [N, F0, C0, Q0, SEED]
for i in range(N):
    expected += [xs[i], ys[i], ds[i], hs[i]]

dir_routes = [route(1 << i, F0, C0, Q0)
              for i in range(N)]
expected += [sum(r[0] for r in dir_routes),
             sum(r[1] for r in dir_routes),
             sum(r[1] * r[2] for r in dir_routes),
             sum(ds[i] / (2 * dir_routes[i][1])
                 for i in range(N))]
for r in dir_routes:
    expected += [r[1], r[0]]

single = route(FULL, F0, C0, Q0)
expected += [single[2], single[1], single[0],
             single[3], single[4], single[1],
             single[1] * single[2],
             sum(ds) / (2 * single[1])]

opt_total, opt_nr = optimum(F0, C0, Q0)
menu_total, menu_nr = optimum(F0, C0, Q0, menu=True)

sweeps = []
for qv in (8, 10, 12, 14, 16, 18, 24):
    sweeps.append((qv, F0, C0, qv, 1.0))
for mult in (0.25, 0.5, 1, 2, 4):
    sweeps.append((mult, F0 * mult, C0, Q0, 1.0))
for mult in (0.25, 0.5, 1, 2, 4):
    sweeps.append((mult, F0, C0, Q0, mult))
for mult in (0.25, 0.5, 1, 2, 4):
    sweeps.append((mult, F0, C0 * mult, Q0, 1.0))
sweep_rows = []
for param, F, c, Q, hscale in sweeps:
    tot, nr = optimum(F, c, Q, hscale)
    sweep_rows.append(
        [param, tot, nr,
         route(FULL, F, c, Q, hscale)[0],
         direct_total(F, c, Q, hscale)])

# capacity break-even on the same grid
qstar = -1
prev = None
break_rows = None
qv = 8.0
while qv <= 28.0 + 1e-9:
    tot, nr = optimum(F0, C0, qv)
    s = route(FULL, F0, C0, qv)[0]
    if nr == 1:
        qstar = qv
        break_rows = [qstar, tot, s, prev[0], prev[1]]
        break
    prev = (tot, s)
    qv += 0.25
check(qstar > 0, "no one-route break-even found")

# --- run the .m under Taraz and compare --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "milkrun.m")],
    capture_output=True, text=True, timeout=900)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: "
      f"{out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
pos = 0


def take(want, label):
    global pos
    got = printed[pos] if pos < len(printed) \
        else float("nan")
    pos += 1
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"{label}: printed {got}, expected {want}")
    return got


for i, want in enumerate(expected):
    take(float(want), f"fixed value {i}")

# optimal partition block, with certificates
nr = int(round(take(opt_nr, "optimal route count")))
take(opt_total, "optimal total")
# trips / km / stock verified after routes read
agg_pos = pos
pos += 3
seen = []
trips = km = stock = 0.0
route_rows = []
for k in range(nr):
    size = int(round(printed[pos]))
    pos += 1
    members = [int(round(printed[pos + j])) - 1
               for j in range(size)]
    pos += size
    seen += members
    mask = mask_of(members)
    rc = route(mask, F0, C0, Q0)
    take(rc[2], f"route {k} tour")
    take(rc[1], f"route {k} f")
    take(rc[0], f"route {k} cost")
    take(rc[3], f"route {k} load")
    take(rc[4], f"route {k} bound flag")
    check(rc[3] <= Q0 + 1e-9,
          f"route {k} load over capacity")
    trips += rc[1]
    km += rc[1] * rc[2]
    stock += aggregates(mask)[0] / (2 * rc[1])
    route_rows.append((members, rc))
check(sorted(seen) == list(range(N)),
      f"optimal routes do not partition: {seen}")
saved = pos
pos = agg_pos
take(trips, "optimal trips/day")
take(km, "optimal km/day")
take(stock, "optimal mean stock")
pos = saved

# timetable-menu block, with certificates
mnr = int(round(take(menu_nr, "menu route count")))
take(menu_total, "menu total")
take(100 * (menu_total / opt_total - 1),
     "menu penalty percent")
seen = []
menu_rows = []
for k in range(mnr):
    size = int(round(printed[pos]))
    pos += 1
    members = [int(round(printed[pos + j])) - 1
               for j in range(size)]
    pos += size
    seen += members
    mask = mask_of(members)
    rc = route(mask, F0, C0, Q0, menu=True)
    take(rc[1], f"menu route {k} f")
    take(rc[0], f"menu route {k} cost")
    check(any(abs(rc[1] - m) < 1e-12 for m in MENU),
          f"menu route {k} f not on menu")
    check(rc[3] <= Q0 + 1e-9,
          f"menu route {k} load over capacity")
    menu_rows.append((members, rc))
check(sorted(seen) == list(range(N)),
      f"menu routes do not partition: {seen}")
check(menu_total >= opt_total - 1e-9,
      "menu beats continuous optimum")

for r, row in enumerate(sweep_rows):
    for j, want in enumerate(row):
        take(float(want), f"sweep row {r} value {j}")
for j, want in enumerate(break_rows):
    take(float(want), f"break-even value {j}")
check(pos == len(printed),
      f"consumed {pos} of {len(printed)} values")

# decision certificates at base parameters
check(opt_total < single[0] < sum(r[0]
                                  for r in dir_routes),
      "ordering optimal < single < direct fails")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks "
          "failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation "
      "(brute-force permutation TSP for all 255 "
      "subsets vs Held-Karp; all 4140 set "
      "partitions vs subset DP, printed routes "
      "certified as a partition with loads within "
      "capacity; frequencies by scipy "
      "minimize_scalar for every subset vs the "
      "closed form; rel. tol. 1e-6).")
print(f"printed values {len(printed)}; direct "
      f"{sum(r[0] for r in dir_routes):.2f}/day, "
      f"single route {single[0]:.2f} (tour "
      f"{single[2]:.1f} km, f {single[1]:.3f}, "
      f"load {single[3]:.2f}), optimal "
      f"{opt_total:.2f} in {opt_nr} routes, menu "
      f"{menu_total:.2f} "
      f"(+{100 * (menu_total / opt_total - 1):.2f}%), "
      f"one-route break-even Q* = {qstar:g}.")
for members, rc in route_rows:
    print("route " + ",".join(str(i + 1)
                               for i in members)
          + f": tour {rc[2]:.1f} km f {rc[1]:.3f} "
          f"cost {rc[0]:.2f} load {rc[3]:.2f} "
          f"bound {rc[4]}.")
labels = (["Q"] * 7 + ["F x"] * 5 + ["h x"] * 5
          + ["c x"] * 5)
for lab, row in zip(labels, sweep_rows):
    print(f"{lab} {row[0]:g}: optimal {row[1]:.2f} "
          f"({row[2]:.0f} routes) single {row[3]:.2f} "
          f"direct {row[4]:.2f}.")
