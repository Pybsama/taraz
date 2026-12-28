#!/usr/bin/env python3
"""Independent checker for tsp.m (travelling salesman problem).

The instance (city coordinates) is parsed out of tsp.m and
cross-checked against the constants below, so script and
checker cannot silently disagree about the data. Everything
else is recomputed here from the definitions in the .m
header, written independently of the .m code:

  * the exact optimum is obtained by brute force over all
    9! = 362880 tours with the depot fixed first (which also
    counts how many optimal tours exist), and cross-checked
    against a Held-Karp dynamic program that also yields the
    printed optimal tour under the header's tie rules and
    the relaxation-attempt count;
  * the MST weight is obtained by Kruskal's algorithm (the
    .m uses Prim), while the printed Prim parents are
    recomputed from the header's Prim specification;
  * nearest neighbour (all ten starts), cheapest insertion
    and first-improvement 2-opt are rebuilt from their
    textbook definitions;
  * the eight-city subproblem optimum is confirmed by brute
    force over all 7! = 5040 tours.

The instance claims are asserted, not assumed: all six
methods are strictly worse than the optimum, the three
construction lengths are pairwise distinct, cheapest
insertion beats every nearest-neighbour start, 2-opt
strictly improves each construction tour yet its best
result is still not optimal, and the MST weight is a valid
lower bound. The .m script is run through Taraz
(mr.run_source); integers are compared exactly, other
values to 1e-6 relative (the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against tsp.m.
X = [0, 50, 33, 8, 26, 55, 10, 12, 17, 36]
Y = [0, 39, 41, 54, 14, 48, 3, 43, 23, 54]
NAMES = ["NN depot", "best NN", "cheapest insertion",
         "2-opt(NN depot)", "2-opt(best NN)",
         "2-opt(insertion)"]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    x = [int(v) for v in re.search(r"\bx\s*=\s*\[([0-9 ]+)\];",
                                   code).group(1).split()]
    y = [int(v) for v in re.search(r"\by\s*=\s*\[([0-9 ]+)\];",
                                   code).group(1).split()]
    return x, y


def dist_matrix(x, y):
    return [[math.hypot(x[i] - x[j], y[i] - y[j])
             for j in range(len(x))] for i in range(len(x))]


def tour_length(D, t):
    return sum(D[t[i]][t[(i + 1) % len(t)]]
               for i in range(len(t)))


def brute_force(D):
    """Exact optimum by enumerating every tour with the
    depot (city 0) fixed first. Returns (best length,
    number of optimal tours, tours enumerated)."""
    n = len(D)
    best, count, total = math.inf, 0, 0
    for perm in itertools.permutations(range(1, n)):
        total += 1
        length = tour_length(D, (0,) + perm)
        if length < best - 1e-9:
            best, count = length, 1
        elif abs(length - best) <= 1e-9:
            count += 1
    return best, count, total


def held_karp(D):
    """Held-Karp DP under the header's scan/tie rules.
    Returns (optimum, one optimal tour, relaxations)."""
    n = len(D)
    dp = [[math.inf] * n for _ in range(1 << n)]
    par = [[0] * n for _ in range(1 << n)]
    dp[1][0] = 0.0
    relaxations = 0
    for mask in range(1 << n):
        if not mask & 1:
            continue
        for j in range(n):
            if dp[mask][j] == math.inf:
                continue
            for k in range(1, n):
                if not mask >> k & 1:
                    relaxations += 1
                    val = dp[mask][j] + D[j][k]
                    if val < dp[mask | 1 << k][k]:
                        dp[mask | 1 << k][k] = val
                        par[mask | 1 << k][k] = j
    full = (1 << n) - 1
    last = min(range(1, n), key=lambda j: (dp[full][j]
                                           + D[j][0], j))
    opt = dp[full][last] + D[last][0]
    tour, mask, j = [0] * n, full, last
    for pos in range(n - 1, 0, -1):
        tour[pos] = j
        j, mask = par[mask][j], mask ^ (1 << tour[pos])
    return opt, tour, relaxations


def kruskal_weight(D):
    n = len(D)
    edges = sorted((D[i][j], i, j)
                   for i in range(n) for j in range(i + 1, n))
    root = list(range(n))

    def find(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a

    weight, taken = 0.0, 0
    for w, i, j in edges:
        if find(i) != find(j):
            root[find(i)] = find(j)
            weight += w
            taken += 1
    assert taken == n - 1
    return weight


def prim_parents(D):
    """Prim from the depot per the header specification:
    add the outside city with the smallest connecting edge,
    ties to the smallest id; strict distance updates."""
    n = len(D)
    in_tree = [False] * n
    dist = [math.inf] * n
    parent = [0] * n
    dist[0] = 0.0
    for _ in range(n):
        u = min((j for j in range(n) if not in_tree[j]),
                key=lambda j: (dist[j], j))
        in_tree[u] = True
        for v in range(n):
            if not in_tree[v] and D[u][v] < dist[v]:
                dist[v] = D[u][v]
                parent[v] = u
    return parent


def nn_tour(D, start):
    n = len(D)
    route, unvisited = [start], set(range(n)) - {start}
    while unvisited:
        nxt = min(unvisited,
                  key=lambda j: (D[route[-1]][j], j))
        route.append(nxt)
        unvisited.remove(nxt)
    k = route.index(0)
    return route[k:] + route[:k]


def cheapest_insertion(D):
    n = len(D)
    first = min(range(1, n), key=lambda j: (D[0][j], j))
    tour = [0, first]
    unvisited = set(range(n)) - {0, first}
    while unvisited:
        delta, city, pos = min(
            (D[tour[p]][j] + D[j][tour[(p + 1) % len(tour)]]
             - D[tour[p]][tour[(p + 1) % len(tour)]], j, p)
            for j in unvisited for p in range(len(tour)))
        tour.insert(pos + 1, city)
        unvisited.remove(city)
    return tour


def two_opt(D, tour):
    """First-improvement 2-opt per the header: passes of
    increasing segment start/end, reversal applied at once
    and the same pass continued, until a clean pass."""
    t = list(tour)
    n = len(t)
    reversals = 0
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b, c, d = t[i - 1], t[i], t[j], t[(j + 1) % n]
                if D[a][c] + D[b][d] < D[a][b] + D[c][d] - 1e-12:
                    t[i:j + 1] = reversed(t[i:j + 1])
                    reversals += 1
                    improved = True
    return t, reversals


def main():
    with open(os.path.join(HERE, "tsp.m")) as fh:
        source = fh.read()
    x, y = parse_m_data(source)
    assert (x, y) == (X, Y), (x, y)
    n = len(x)
    D = dist_matrix(x, y)

    # Exact optimum three ways: brute force, Held-Karp, and
    # the MST lower bound must not exceed either.
    bf_opt, bf_count, bf_total = brute_force(D)
    opt, opt_tour, relaxations = held_karp(D)
    assert math.isclose(opt, bf_opt, rel_tol=1e-12), (opt, bf_opt)
    assert math.isclose(tour_length(D, opt_tour), opt,
                        rel_tol=1e-12)
    mst = kruskal_weight(D)
    parent = prim_parents(D)
    assert mst <= opt + 1e-12, (mst, opt)
    assert math.isclose(
        sum(D[parent[j]][j] for j in range(1, n)), mst,
        rel_tol=1e-12)

    nn_tours = [nn_tour(D, s) for s in range(n)]
    nn_lens = [tour_length(D, t) for t in nn_tours]
    best_start = min(range(n), key=lambda s: (nn_lens[s], s))
    constructions = [nn_tours[0], nn_tours[best_start],
                     cheapest_insertion(D)]
    tours, reversals = list(constructions), [0, 0, 0]
    for t in constructions:
        t2, rev = two_opt(D, t)
        tours.append(t2)
        reversals.append(rev)
    lengths = [tour_length(D, t) for t in tours]

    # The instance claims: separation of all six methods.
    assert all(v > opt for v in lengths), lengths
    assert len(set(lengths[:3])) == 3, lengths
    assert lengths[2] < min(nn_lens), (lengths[2], nn_lens)
    assert all(lengths[3 + k] < lengths[k] for k in range(3))
    assert all(rev > 0 for rev in reversals[3:]), reversals

    # Eight-city subproblem, brute-force confirmed.
    D8 = [row[:8] for row in D[:8]]
    bf8, bf8_count, bf8_total = brute_force(D8)
    opt8, tour8, _ = held_karp(D8)
    assert math.isclose(opt8, bf8, rel_tol=1e-12)
    nn8 = nn_tour(D8, 0)
    nn8_len = tour_length(D8, nn8)
    t2_8, rev8 = two_opt(D8, nn8)
    t2_8_len = tour_length(D8, t2_8)

    edges = [D[i][j] for i in range(n) for j in range(i + 1, n)]
    legs = [D[opt_tour[i]][opt_tour[(i + 1) % n]]
            for i in range(n)]
    expected = [("number of cities n", n, True)]
    expected += [(f"x({i + 1})", x[i], True) for i in range(n)]
    expected += [(f"y({i + 1})", y[i], True) for i in range(n)]
    k = 0
    for i in range(n):
        for j in range(i + 1, n):
            expected.append((f"D({i + 1},{j + 1})",
                             edges[k], False))
            k += 1
    expected += [
        ("minimum off-diagonal distance", min(edges), False),
        ("maximum off-diagonal distance", max(edges), False),
        ("mean off-diagonal distance",
         sum(edges) / len(edges), False),
        ("MST weight (Kruskal)", mst, False),
    ]
    expected += [(f"Prim parent of city {j + 1}",
                  parent[j] + 1, True) for j in range(1, n)]
    expected += [(f"MST edge into city {j + 1}",
                  D[parent[j]][j], False) for j in range(1, n)]
    expected += [
        ("MST bound gap below optimum (%)",
         100 * (1 - mst / opt), False),
        ("2^n subsets", 2 ** n, True),
        ("Held-Karp table size n*2^n", n * 2 ** n, True),
        ("Held-Karp relaxation attempts", relaxations, True),
        ("optimal tour length (brute force)", bf_opt, False),
    ]
    expected += [(f"optimal tour position {i + 1}",
                  opt_tour[i] + 1, True) for i in range(n)]
    expected += [(f"optimal leg {i + 1}", legs[i], False)
                 for i in range(n)]
    expected += [
        ("longest optimal leg", max(legs), False),
        ("mean optimal leg", opt / n, False),
    ]
    expected += [(f"NN length from start {s + 1}",
                  nn_lens[s], False) for s in range(n)]
    expected += [
        ("best NN start", best_start + 1, True),
        ("best NN length", nn_lens[best_start], False),
    ]
    for idx, (name, tour, length, rev) in enumerate(
            zip(NAMES, tours, lengths, reversals), start=1):
        expected.append((f"{name} method id", idx, True))
        expected += [(f"{name} tour position {i + 1}",
                      tour[i] + 1, True) for i in range(n)]
        expected += [
            (f"{name} length", length, False),
            (f"{name} gap over optimum", length - opt, False),
            (f"{name} gap over optimum (%)",
             100 * (length / opt - 1), False),
            (f"{name} 2-opt reversals", rev, True),
        ]
    best_id = min(range(6), key=lambda k: (lengths[k], k))
    worst_id = max(range(6), key=lambda k: (lengths[k], -k))
    mean_len = sum(lengths) / 6
    expected += [
        ("best method id", best_id + 1, True),
        ("best method length", lengths[best_id], False),
        ("best method gap (%)",
         100 * (lengths[best_id] / opt - 1), False),
        ("worst method id", worst_id + 1, True),
        ("worst method length", lengths[worst_id], False),
        ("worst method gap (%)",
         100 * (lengths[worst_id] / opt - 1), False),
        ("mean method length", mean_len, False),
        ("mean method gap (%)",
         100 * (mean_len / opt - 1), False),
        ("subproblem size", 8, True),
        ("subproblem optimum (brute force)", bf8, False),
    ]
    expected += [(f"subproblem optimal tour position {i + 1}",
                  tour8[i] + 1, True) for i in range(8)]
    expected += [
        ("subproblem NN length", nn8_len, False),
        ("subproblem NN gap (%)",
         100 * (nn8_len / opt8 - 1), False),
        ("subproblem 2-opt length", t2_8_len, False),
        ("subproblem 2-opt gap (%)",
         100 * (t2_8_len / opt8 - 1), False),
        ("subproblem 2-opt reversals", rev8, True),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))

    # Printed tours checked for internal coherence: each is
    # a permutation of 1..n beginning at the depot.
    tour_blocks = [printed[93:103]]
    for idx in range(6):
        at = 127 + idx * 15
        tour_blocks.append(printed[at + 1:at + 11])
    for block in tour_blocks:
        assert sorted(block) == list(range(1, n + 1)), block
        assert block[0] == 1, block

    print(f"{'#':>3}  {'quantity':<46} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<46} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(optimum by brute force over all 9! = {bf_total} "
          f"tours, Held-Karp tour and relaxation count from "
          f"the DP, MST weight by Kruskal against the .m "
          f"Prim, heuristics rebuilt from definitions, "
          f"eight-city optimum by brute force over 7! = "
          f"{bf8_total} tours; integers exact, other values "
          f"rel. tol. 1e-6).")
    gaps = ", ".join(
        f"{NAMES[i]} {lengths[i]:.10g} "
        f"(+{100 * (lengths[i] / opt - 1):.4g}%)"
        for i in range(6))
    print(f"Optimum {opt:.10g} (tour "
          f"{[c + 1 for c in opt_tour]}, {bf_count} optimal "
          f"tour(s) among {bf_total}); MST bound {mst:.10g} "
          f"({100 * (1 - mst / opt):.4g}% below optimum); "
          f"methods: {gaps}.")
    print(f"Subproblem (8 cities): optimum {opt8:.10g} "
          f"({bf8_count} optimal tour(s) among {bf8_total}), "
          f"NN {nn8_len:.10g} "
          f"(+{100 * (nn8_len / opt8 - 1):.4g}%), 2-opt "
          f"{t2_8_len:.10g} "
          f"(+{100 * (t2_8_len / opt8 - 1):.4g}%, "
          f"{rev8} reversals).")


if __name__ == "__main__":
    main()
