#!/usr/bin/env python3
"""Independent witness for picking.m (order
picking in a single-block rectangular warehouse:
exact Ratliff-Rosenthal DP against S-shape,
return, midpoint and largest-gap heuristics on
seeded synthetic instances, base L = 20 m aisle
length, a = 3 m spacing, R = 30 per cell).

Parameters are parsed out of picking.m and
cross-checked against the constants below.
Every printed value is recomputed by routes
different from the script's:

  * the optimum by a dict-state DP written
    directly on (parity, connectivity, depot)
    states with a fresh union-find per
    transition -- the script prebuilds an
    80-state transition table and indexes it;
  * the optimum again, on small instances, by
    brute-force permutation TSP over the
    warehouse metric (front/back cross-aisle
    shortest paths), and by Held-Karp subset DP
    on every printed instance with at most 11
    unique stops: 200 seeded random small
    instances plus the worked instance get the
    permutation check;
  * each heuristic by explicit waypoint
    simulation of the route stated in the
    script header -- the script uses closed
    length formulas -- with a certificate per
    route: starts and ends at the depot, every
    segment axis-aligned on an aisle or a cross
    aisle, every pick lying on some segment,
    and length at least the DP optimum;
  * the seeded instances regenerated from the
    Park-Miller recurrence and seed formulas
    stated in the header, duplicates merged.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near
zero; the script prints %.10g).  Each comparison
and each certificate counts as one check.
Prints PASS n/n.
"""
import itertools
import os
import random
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "picking.m"),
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


L0 = scalar("L")
A0 = scalar("a")
R = int(scalar("R"))
check((L0, A0, R) == (20.0, 3.0, 30),
      "parameters disagree with constants")


# --- independent exact DP: dict states, fresh
# union-find per transition ---------------------
def vert_options(depths, L):
    """(cost, pF, pB, connFB, actF, actB) patterns
    of one aisle, enumerated from the segment
    multiplicity argument in the header."""
    k = len(depths)
    if k == 0:
        return [(0, 0, 0, 0, 0, 0), (L, 1, 1, 1, 1, 1),
                (2 * L, 0, 0, 1, 1, 1)]
    opts = [(L, 1, 1, 1, 1, 1)]
    for j in range(k + 1):
        cost = (2 * depths[j - 1] if j >= 1 else 0) \
            + (2 * (L - depths[j]) if j < k else 0)
        opts.append((cost, 0, 0, 0,
                     1 if j >= 1 else 0,
                     1 if j < k else 0))
    opts.append((2 * L, 0, 0, 1, 1, 1))
    return opts


def conn_code(act_f, act_b, same):
    if act_f and act_b:
        return 3 if same else 4
    if act_f:
        return 1
    if act_b:
        return 2
    return 0


def optimal_dp(aisles, L, a):
    aisles = list(aisles)
    while aisles and not aisles[-1]:
        aisles.pop()
    if not aisles:
        return 0.0
    dp = {}
    for cost, pf, pb, cfb, af, ab in \
            vert_options(aisles[0], L):
        conn = conn_code(af, ab, cfb)
        depot = (3 if conn == 3 else 1) if af else 0
        st = (pf, pb, conn, depot)
        dp[st] = min(dp.get(st, 1e100), cost)
    for depths in aisles[1:]:
        opts = vert_options(depths, L)
        ndp = {}
        for (pf, pb, conn, depot), val in dp.items():
            act_fo = conn in (1, 3, 4)
            act_bo = conn in (2, 3, 4)
            for cf in range(3):
                if (pf + cf) % 2:
                    continue
                for cb in range(3):
                    if (pb + cb) % 2:
                        continue
                    for cost, vpf, vpb, cfb, vaf, vab \
                            in opts:
                        par = [0, 1, 2, 3]

                        def find(x):
                            while par[x] != x:
                                par[x] = par[par[x]]
                                x = par[x]
                            return x

                        def union(x, y):
                            rx, ry = find(x), find(y)
                            if rx != ry:
                                par[rx] = ry

                        if conn == 3:
                            union(0, 1)
                        if cf > 0:
                            union(0, 2)
                        if cb > 0:
                            union(1, 3)
                        if cfb:
                            union(2, 3)
                        if act_fo and find(0) not in \
                                (find(2), find(3)):
                            continue
                        if act_bo and find(1) not in \
                                (find(2), find(3)):
                            continue
                        if depot == 0 and cf == 0:
                            continue
                        act_fn = cf > 0 or vaf
                        act_bn = cb > 0 or vab
                        droot = find(1) if depot == 2 \
                            else find(0)
                        in_f = act_fn and find(2) == droot
                        in_b = act_bn and find(3) == droot
                        if not in_f and not in_b:
                            continue
                        ndepot = 3 if (in_f and in_b) \
                            else (1 if in_f else 2)
                        nconn = conn_code(
                            act_fn, act_bn,
                            find(2) == find(3))
                        nst = ((cf + vpf) % 2,
                               (cb + vpb) % 2,
                               nconn, ndepot)
                        nv = val + (cf + cb) * a + cost
                        if nv < ndp.get(nst, 1e100):
                            ndp[nst] = nv
        dp = ndp
    best = 1e100
    for (pf, pb, conn, depot), val in dp.items():
        if pf == 0 and pb == 0 and (conn, depot) \
                in ((1, 1), (2, 2), (3, 3)):
            best = min(best, val)
    return best


# --- metric TSP checks --------------------------
def dist(p, q, L, a):
    if p[0] == q[0]:
        return abs(p[1] - q[1])
    return abs(p[0] - q[0]) * a + min(
        p[1] + q[1], (L - p[1]) + (L - q[1]))


def brute_tsp(picks, L, a):
    if not picks:
        return 0.0
    depot = (0, 0)
    best = 1e100
    for perm in itertools.permutations(picks):
        c = dist(depot, perm[0], L, a) \
            + sum(dist(perm[i], perm[i + 1], L, a)
                  for i in range(len(perm) - 1)) \
            + dist(perm[-1], depot, L, a)
        best = min(best, c)
    return best


def held_karp(picks, L, a):
    n = len(picks)
    if n == 0:
        return 0.0
    depot = (0, 0)
    d0 = [dist(depot, p, L, a) for p in picks]
    d = [[dist(picks[i], picks[j], L, a)
          for j in range(n)] for i in range(n)]
    size = 1 << n
    dp = np.full((size, n), 1e100)
    for j in range(n):
        dp[1 << j, j] = d0[j]
    for mask in range(size):
        for j in range(n):
            cur = dp[mask, j]
            if cur >= 1e99 or not mask & (1 << j):
                continue
            for k in range(n):
                if not mask & (1 << k):
                    nm = mask | (1 << k)
                    if cur + d[j][k] < dp[nm, k]:
                        dp[nm, k] = cur + d[j][k]
    full = size - 1
    return float(min(dp[full, j] + d0[j]
                     for j in range(n)))


# --- heuristics by waypoint simulation ----------
def route_length(pts):
    return sum(abs(pts[i][0] - pts[i + 1][0])
               + abs(pts[i][1] - pts[i + 1][1])
               for i in range(len(pts) - 1))


def certify_route(pts, picks, L, a, opt, label):
    ok = pts[0] == (0, 0) and pts[-1] == (0, 0)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if x1 == x2:
            ok = ok and abs(x1 / a - round(x1 / a)) \
                < 1e-9
        elif y1 == y2:
            ok = ok and y1 in (0, L)
        else:
            ok = False
    for i, dep in picks:
        x = i * a
        hit = any(x1 == x2 == x
                  and min(y1, y2) <= dep <= max(y1, y2)
                  for (x1, y1), (x2, y2)
                  in zip(pts, pts[1:]))
        ok = ok and hit
    length = route_length(pts)
    check(ok and length >= opt - 1e-9,
          f"route certificate {label}: ok={ok} "
          f"len={length} opt={opt}")
    return length


def heuristic_routes(aisles, L, a):
    idx = [i for i, d in enumerate(aisles) if d]
    routes = []
    # S-shape
    pts = [(0, 0)]
    at_front = True
    for i in idx:
        x = i * a
        if at_front:
            pts += [(x, 0), (x, L)]
            at_front = False
        else:
            pts += [(x, L), (x, 0)]
            at_front = True
    if at_front:
        pts.append((0, 0))
    else:
        pts += [(0, L), (0, 0)]
    routes.append(pts)
    # return
    pts = [(0, 0)]
    for i in idx:
        x = i * a
        pts += [(x, 0), (x, max(aisles[i])), (x, 0)]
    pts.append((0, 0))
    routes.append(pts)
    # two-phase split heuristics
    def two_phase(splits):
        front = {i: [d for d in aisles[i]
                     if d <= splits[i]] for i in idx}
        back = {i: [d for d in aisles[i]
                    if d > splits[i]] for i in idx}
        pts = [(0, 0)]
        for i in idx:
            if front[i]:
                x = i * a
                pts += [(x, 0), (x, max(front[i])),
                        (x, 0)]
        bidx = [i for i in idx if back[i]]
        if bidx:
            xr = max(bidx) * a
            pts += [(xr, 0), (xr, L)]
            for i in sorted(bidx, reverse=True):
                x = i * a
                pts += [(x, L), (x, min(back[i])),
                        (x, L)]
            pts += [(0, L), (0, 0)]
        else:
            pts.append((0, 0))
        return pts

    routes.append(two_phase({i: L / 2 for i in idx}))
    splits = {}
    for i in idx:
        bounds = [0] + sorted(aisles[i]) + [L]
        gaps = [bounds[j + 1] - bounds[j]
                for j in range(len(bounds) - 1)]
        j = max(range(len(gaps)), key=lambda j: gaps[j])
        splits[i] = (bounds[j] + bounds[j + 1]) / 2
    routes.append(two_phase(splits))
    return routes


def evaluate_instance(aisles, L, a, label,
                      held_karp_check=True):
    picks = [(i, d) for i, ds in enumerate(aisles)
             for d in ds]
    opt = optimal_dp(aisles, L, a)
    check(opt < 1e99, f"{label}: DP infeasible")
    heur = [certify_route(pts, picks, L, a, opt,
                          f"{label} h{h}")
            for h, pts in enumerate(
                heuristic_routes(aisles, L, a))]
    if held_karp_check and 0 < len(picks) <= 11:
        hk = held_karp(picks, L, a)
        check(abs(hk - opt) < 1e-9,
              f"{label}: Held-Karp {hk} vs DP {opt}")
    return opt, heur, len(picks)


# --- seeded instance regeneration ---------------
def gen_instance(seed, na, npick, L):
    state = seed
    picks = set()
    for _ in range(npick):
        state = (48271 * state) % 2147483647
        aisle = int(state / 2147483647 * na)
        state = (48271 * state) % 2147483647
        depth = int(state / 2147483647 * (L - 1)) + 1
        picks.add((aisle, depth))
    return [sorted(d for i, d in picks if i == j)
            for j in range(na)]


def cell_stats(na, npick, L, a, seed0, label):
    uniq, opt, heur = [], [], []
    for r in range(1, R + 1):
        aisles = gen_instance(seed0 + 7919 * r,
                              na, npick, L)
        o, h, u = evaluate_instance(
            aisles, L, a, f"{label} r{r}")
        uniq.append(u)
        opt.append(o)
        heur.append(h)
    heur = np.array(heur, dtype=float)
    opt = np.array(opt, dtype=float)
    gaps = 100 * (heur / opt[:, None] - 1)
    wins = (heur <= heur.min(axis=1, keepdims=True)
            + 1e-9).sum(axis=0)
    exact = (heur <= opt[:, None] + 1e-9).sum(axis=0)
    stats = [float(np.mean(uniq)), float(np.mean(opt))]
    stats += list(heur.mean(axis=0))
    stats += list(gaps.mean(axis=0))
    stats += list(gaps.max(axis=0))
    stats += list(wins.astype(float))
    stats += list(exact.astype(float))
    return stats


expected = [L0, A0, R]

# --- worked instance ----------------------------
w_aisle = [1, 2, 2, 3, 3, 4, 4, 5]
w_depth = [1, 9, 11, 3, 7, 1, 9, 2]
m_ = re.search(r"w_aisle = \[([0-9 ]+)\];", SRC)
check(m_ is not None and [int(v) for v in
      m_.group(1).split()] == w_aisle,
      "worked aisles disagree with constants")
m_ = re.search(r"w_depth = \[([0-9 ]+)\];", SRC)
check(m_ is not None and [int(v) for v in
      m_.group(1).split()] == w_depth,
      "worked depths disagree with constants")
w_aisles = [sorted(d for i, d in zip(w_aisle, w_depth)
                   if i == j + 1) for j in range(5)]
w_opt, w_heur, _ = evaluate_instance(
    w_aisles, L0, A0, "worked")
w_picks = [(i - 1, d) for i, d in zip(w_aisle, w_depth)]
check(abs(brute_tsp(w_picks, L0, A0) - w_opt) < 1e-9,
      "worked: brute force vs DP")
expected += [5, len(w_aisle)]
for i, d in zip(w_aisle, w_depth):
    expected += [i, d]
expected += [w_opt] + w_heur
expected += [100 * (h / w_opt - 1) for h in w_heur]

# --- regime grid --------------------------------
grid = {}
for na in (4, 8, 12):
    for npick in (5, 10, 20, 40):
        stats = cell_stats(
            na, npick, L0, A0,
            100000 + 1000 * na + 37 * npick,
            f"na{na} n{npick}")
        grid[(na, npick)] = stats
        expected += [na, npick] + stats

# --- geometry sweep -----------------------------
geo = [(10, 3, 10), (10, 3, 20), (40, 3, 10),
       (40, 3, 20), (20, 2, 20), (20, 6, 20)]
geo_stats = {}
for g_l, g_a, g_npick in geo:
    stats = cell_stats(
        8, g_npick, g_l, g_a,
        500000 + 10000 * g_l + 1000 * g_a
        + 37 * g_npick,
        f"L{g_l} a{g_a} n{g_npick}")
    geo_stats[(g_l, g_a, g_npick)] = stats
    expected += [g_l, g_a, 8, g_npick] + stats

# --- random small instances: DP vs brute force --
rng = random.Random(20261226)
for trial in range(200):
    na = rng.randint(1, 5)
    L = rng.choice([10, 20, 30])
    a = rng.choice([2, 3, 4])
    picks = set()
    for _ in range(rng.randint(1, 9)):
        picks.add((rng.randrange(na),
                   rng.randint(1, L - 1)))
    picks = sorted(picks)[:8]
    aisles = [sorted(d for i, d in picks if i == j)
              for j in range(na)]
    opt, heur, _ = evaluate_instance(
        aisles, L, a, f"random{trial}",
        held_karp_check=False)
    check(abs(brute_tsp(picks, L, a) - opt) < 1e-9,
          f"random{trial}: brute {brute_tsp(picks, L, a)}"
          f" vs DP {opt} picks={picks} L={L} a={a}")

# --- run the .m under Taraz and compare ---------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "picking.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: "
      f"{out.stderr[:200]}")
printed = [float(v) for v in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    want = float(want)
    check(abs(got - want) <= 1e-9 + 1e-6 * abs(want),
          f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks "
          "failed")
    for msg in failures[:20]:
        print(" ", msg)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      "matches the independent recomputation "
      "(dict-state DP with fresh union-find vs the "
      "script's transition table; brute-force "
      "permutation TSP on the worked instance and "
      "200 seeded random small instances; "
      "Held-Karp on printed instances with at most "
      "11 stops; heuristics by waypoint simulation "
      "with route certificates; rel. tol. 1e-6).")
print(f"printed values {len(printed)}; worked "
      f"optimal {w_opt:.6f} heuristics "
      + " ".join(f"{h:.6f}" for h in w_heur) + ".")
names = ("S", "return", "midpoint", "largest-gap")
for (na, npick), s in grid.items():
    print(f"na {na} npick {npick}: uniq {s[0]:.2f} "
          f"opt {s[1]:.2f} mean gaps % "
          + " ".join(f"{names[h]} {s[6 + h]:.2f}"
                     for h in range(4))
          + " wins "
          + " ".join(f"{s[14 + h]:.0f}" for h in range(4))
          + " exact "
          + " ".join(f"{s[18 + h]:.0f}" for h in range(4))
          + ".")
for (g_l, g_a, g_npick), s in geo_stats.items():
    print(f"L {g_l} a {g_a} npick {g_npick}: "
          f"uniq {s[0]:.2f} opt {s[1]:.2f} "
          "mean gaps % "
          + " ".join(f"{names[h]} {s[6 + h]:.2f}"
                     for h in range(4)) + ".")
