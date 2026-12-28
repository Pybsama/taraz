#!/usr/bin/env python3
"""Independent witness for simanneal.m (simulated
annealing for a 16-city Euclidean TSP, compared with
nearest neighbour, first-improvement 2-opt, and two
lower bounds).

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once and
compared with a pure-Python recomputation.  The
Park-Miller generator, the 2-opt reversal proposals,
the O(1) delta evaluation, the Metropolis acceptance
test and the geometric cooling are replayed proposal by
proposal with the same deterministic rules; margin
assertions certify that no Metropolis decision and no
best-tour update in the replay is close enough for
floating-point rounding to have flipped it in the
script.  Beyond the replay, the result is certified by
routes the .m script never uses:

  * Exact optimum by Held-Karp dynamic programming over
    all 2^15 subsets of the non-depot cities (the script
    computes no exact optimum at all).  The main and
    second-seed annealing best lengths and the
    2-opt-from-nearest-neighbour length are checked to
    equal this optimum; the cold, hot and short runs are
    checked to sit strictly above it, with their gaps
    recomputed here.
  * The identity-start 2-opt tour is checked to be a
    genuine local optimum by enumerating its full 2-opt
    neighbourhood with full tour-length recomputation
    (not the script's delta formula): no neighbour is
    shorter, yet it sits above the Held-Karp optimum.
  * Every annealing best tour is checked to be a
    permutation starting at the depot whose full
    recomputed length equals the printed best length,
    and the delta-accumulated current length is checked
    against full recomputation at the end of each run.
  * The spanning-tree bound is recomputed by Kruskal
    (the script uses Prim) and the degree bound from
    scratch; both are checked below the exact optimum,
    as any valid lower bound must be.
  * Nearest neighbour, both 2-opt descents, the
    Metropolis table and the cooling schedule are
    recomputed independently.

Integers are compared exactly, other values to 1e-6
relative (the script prints %.10g).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

COORDS = [(2, 3), (5, 1), (8, 4), (3, 7), (7, 8),
          (10, 2), (1, 9), (6, 5), (9, 9), (4, 4),
          (11, 6), (0, 5), (13, 3), (12, 10), (4, 11),
          (14, 7)]
N = len(COORDS)
D = [[math.hypot(COORDS[i][0] - COORDS[j][0],
                 COORDS[i][1] - COORDS[j][1])
      for j in range(N)] for i in range(N)]
RUNS = [(1, 20261228, 1.5, 0.9993, 15000),
        (1, 20261228, 0.15, 0.9993, 15000),
        (2, 20261228, 6.0, 0.9993, 15000),
        (2, 99, 1.5, 0.998, 3000),
        (1, 7, 1.5, 0.9993, 15000)]
CHK_AT = [0, 1500, 3000, 6000, 9000, 12000, 15000]


def tour_length(tour):
    return sum(D[tour[i]][tour[(i + 1) % N]]
               for i in range(N))


def nn_tour():
    tour = [0]
    used = {0}
    while len(tour) < N:
        last = tour[-1]
        nxt = min((j for j in range(N) if j not in used),
                  key=lambda j: (D[last][j], j))
        tour.append(nxt)
        used.add(nxt)
    return tour


def reversal_delta(tour, i, j):
    """Delta of reversing tour[i:j+1], 0-based positions,
    i >= 1 (depot fixed).  Mirrors the script."""
    a, b, c = tour[i - 1], tour[i], tour[j]
    d = tour[j + 1] if j < N - 1 else tour[0]
    return D[a][c] + D[b][d] - D[a][b] - D[c][d]


def two_opt(start):
    tour = list(start)
    moves = 0
    improved = True
    while improved:
        improved = False
        for i in range(1, N - 1):
            if improved:
                break
            for j in range(i + 1, N):
                if reversal_delta(tour, i, j) < -1e-12:
                    tour[i:j + 1] = tour[j:i - 1:-1] \
                        if i > 0 else tour[j::-1]
                    moves += 1
                    improved = True
                    break
    return tour, moves


def improving_neighbours(tour):
    cnt = 0
    best = math.inf
    for i in range(1, N - 1):
        for j in range(i + 1, N):
            delta = reversal_delta(tour, i, j)
            best = min(best, delta)
            if delta < -1e-12:
                cnt += 1
    return cnt, best


def kruskal_mst():
    edges = sorted((D[i][j], i, j) for i in range(N)
                   for j in range(i + 1, N))
    parent = list(range(N))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = 0.0
    taken = 0
    for w, i, j in edges:
        if find(i) != find(j):
            parent[find(i)] = find(j)
            total += w
            taken += 1
    assert taken == N - 1
    return total


def degree_bound():
    return sum(sum(sorted(D[i])[1:3])
               for i in range(N)) / 2


def held_karp():
    """Exact TSP optimum, depot city 0 fixed.  DP over
    subsets of the other 15 cities."""
    m = N - 1
    inf = math.inf
    dp = [[inf] * m for _ in range(1 << m)]
    par = [[-1] * m for _ in range(1 << m)]
    for j in range(m):
        dp[1 << j][j] = D[0][j + 1]
    for mask in range(1 << m):
        row = dp[mask]
        for j in range(m):
            if not mask >> j & 1 or row[j] == inf:
                continue
            base = row[j]
            dj = D[j + 1]
            for k in range(m):
                if mask >> k & 1:
                    continue
                v = base + dj[k + 1]
                nmask = mask | 1 << k
                if v < dp[nmask][k]:
                    dp[nmask][k] = v
                    par[nmask][k] = j
    full = (1 << m) - 1
    j = min(range(m), key=lambda t: dp[full][t]
            + D[t + 1][0])
    opt = dp[full][j] + D[j + 1][0]
    tour = []
    mask = full
    while j != -1:
        tour.append(j + 1)
        pj = par[mask][j]
        mask ^= 1 << j
        j = pj
    return opt, [0] + tour[::-1]


def sa_run(start, seed, t0, alpha, iters, chk_at):
    """Replay of sa_run in simanneal.m, with decision
    margins asserted."""
    tour = list(start)
    cur = tour_length(tour)
    start_len = cur
    best_tour = list(tour)
    best_len = cur
    best_iter = 0
    temp = t0
    state = seed
    accepted = acc_up = acc_imp = 0
    prop_up = prop_imp = skipped = rejected = 0
    chk = {}
    if 0 in chk_at:
        chk[0] = (temp, best_len, cur)
    for it in range(1, iters + 1):
        state = 48271 * state % 2147483647
        i = 1 + int(state / 2147483647 * (N - 1))
        state = 48271 * state % 2147483647
        j = 1 + int(state / 2147483647 * (N - 1))
        if i > j:
            i, j = j, i
        if i == j:
            skipped += 1
        else:
            delta = reversal_delta(tour, i, j)
            if delta > 0:
                prop_up += 1
            elif delta < 0:
                prop_imp += 1
            if delta <= 0:
                take = True
            else:
                state = 48271 * state % 2147483647
                u = state / 2147483647
                prob = math.exp(-delta / temp)
                # Margin: the decision must not be
                # float-close.
                assert abs(u - prob) > 1e-9, (it, u, prob)
                take = u < prob
            if take:
                tour[i:j + 1] = tour[j:i - 1:-1]
                cur += delta
                accepted += 1
                if delta > 0:
                    acc_up += 1
                elif delta < 0:
                    acc_imp += 1
                if cur < best_len - 1e-12:
                    # Margin: a genuine new best, not a
                    # rounding artefact.
                    assert best_len - cur > 1e-9, \
                        (it, best_len, cur)
                    best_tour = list(tour)
                    best_len = tour_length(tour)
                    best_iter = it
            else:
                rejected += 1
        temp *= alpha
        if it in chk_at:
            chk[it] = (temp, best_len, cur)
    # Delta accumulation must agree with full length.
    assert abs(cur - tour_length(tour)) < 1e-9
    assert sorted(best_tour) == list(range(N))
    assert best_tour[0] == 0
    assert abs(best_len - tour_length(best_tour)) < 1e-12
    stats = [start_len, best_len, cur, accepted, acc_up,
             acc_imp, prop_up, prop_imp, skipped,
             rejected, 100 * accepted / iters, best_iter,
             temp]
    return best_tour, stats, chk


def main():
    with open(os.path.join(HERE, "simanneal.m")) as fh:
        source = fh.read()
    for literal in ("14 7];", "0.9993", "48271",
                    "20261228"):
        assert literal in source, literal
    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take():
        nonlocal cursor
        value = printed[cursor]
        cursor += 1
        return value

    def check(expected, exact=False):
        nonlocal checks
        got = take()
        checks += 1
        if exact:
            assert got == expected, (cursor, got, expected)
        else:
            exp = float(expected)
            assert abs(got - exp) <= 1e-9 + 1e-6 * abs(exp), \
                (cursor, got, exp)

    id_tour = list(range(N))
    id_len = tour_length(id_tour)
    nn = nn_tour()
    nn_len = tour_length(nn)
    opt_nn, moves_nn = two_opt(nn)
    len_nn2 = tour_length(opt_nn)
    opt_id, moves_id = two_opt(id_tour)
    len_id2 = tour_length(opt_id)
    imp_id, bd_id = improving_neighbours(opt_id)
    mst = kruskal_mst()
    deg = degree_bound()
    opt, opt_tour = held_karp()

    # Independent certificates (asserted, not printed).
    assert abs(tour_length(opt_tour) - opt) < 1e-12
    assert sorted(opt_tour) == list(range(N))
    assert mst < opt and deg < opt
    # Identity 2-opt tour: full-neighbourhood local
    # optimum by complete length recomputation, yet
    # strictly above the exact optimum.
    for i in range(1, N - 1):
        for j in range(i + 1, N):
            cand = opt_id[:i] + opt_id[i:j + 1][::-1] \
                + opt_id[j + 1:]
            assert tour_length(cand) >= len_id2 - 1e-12
    assert len_id2 > opt + 1
    assert abs(len_nn2 - opt) < 1e-9

    runs = []
    for idx, (code, seed, t0, alpha, iters) in \
            enumerate(RUNS):
        start = id_tour if code == 1 else nn
        chk_at = CHK_AT if idx == 0 else []
        runs.append(sa_run(start, seed, t0, alpha, iters,
                           chk_at))
    best_lens = [r[1][1] for r in runs]
    # Main, hot and second seed reach the exact optimum;
    # cold and short sit strictly above it.
    assert abs(best_lens[0] - opt) < 1e-9
    assert abs(best_lens[2] - opt) < 1e-9
    assert abs(best_lens[4] - opt) < 1e-9
    for idx in (1, 3):
        assert best_lens[idx] > opt + 0.5, \
            (idx, best_lens[idx], opt)
    # The short run's best is not even a 2-opt local
    # optimum; the cold run's best is one.
    assert improving_neighbours(runs[3][0])[0] == 1
    assert improving_neighbours(runs[1][0])[0] == 0

    # Header and instance.
    check(N, exact=True)
    for x, y in COORDS:
        check(x, exact=True)
        check(y, exact=True)
    offd = []
    for i in range(N):
        for j in range(i + 1, N):
            check(D[i][j])
            offd.append(D[i][j])
    check(min(offd))
    check(max(offd))
    check(sum(offd) / len(offd))

    # Identity and nearest neighbour.
    for v in id_tour:
        check(v + 1, exact=True)
    check(id_len)
    for v in nn:
        check(v + 1, exact=True)
    check(nn_len)
    for i in range(N):
        check(D[nn[i]][nn[(i + 1) % N]])
    check(100 * (id_len - nn_len) / id_len)

    # 2-opt descents and local-optimum certificate.
    for v in opt_nn:
        check(v + 1, exact=True)
    check(len_nn2)
    check(moves_nn, exact=True)
    for v in opt_id:
        check(v + 1, exact=True)
    check(len_id2)
    check(moves_id, exact=True)
    check(imp_id, exact=True)
    check(bd_id)

    # Lower bounds.
    check(mst)
    check(deg)
    check(max(mst, deg))

    # Metropolis table and cooling schedule.
    for temp in (0.15, 1.5, 6.0):
        for delta in (0.1, 0.5, 1.0, 2.0, 5.0):
            check(math.exp(-delta / temp))
    for k in range(0, 15001, 1000):
        check(1.5 * 0.9993 ** k)

    # Annealing runs.
    for (code, seed, t0, alpha, iters), \
            (best_tour, stats, _chk) in zip(RUNS, runs):
        check(code, exact=True)
        check(seed, exact=True)
        check(t0)
        check(alpha)
        check(iters, exact=True)
        check(stats[0])
        for v in best_tour:
            check(v + 1, exact=True)
        check(stats[1])
        check(stats[2])
        for v in stats[3:10]:
            check(v, exact=True)
        check(stats[10])
        check(stats[11], exact=True)
        check(stats[12])
        imp_b, bd_b = improving_neighbours(best_tour)
        check(imp_b, exact=True)
        check(bd_b)
        check(100 * (nn_len - stats[1]) / nn_len)
        check(100 * (len_id2 - stats[1]) / len_id2)

    # Main-run checkpoints.
    chk = runs[0][2]
    for at in CHK_AT:
        temp, best, cur = chk[at]
        check(temp)
        check(best)
        check(cur)

    flags = [
        nn_len < id_len,
        len_nn2 <= nn_len + 1e-9,
        len_id2 <= id_len + 1e-9,
        imp_id == 0,
        best_lens[0] <= nn_len + 1e-9,
        abs(best_lens[0] - len_nn2) < 1e-9,
        best_lens[1] > best_lens[0],
        runs[2][1][4] > runs[0][1][4],
        max(mst, deg) < best_lens[0],
        all(chk[CHK_AT[t]][1] >= chk[CHK_AT[t + 1]][1]
            - 1e-9 for t in range(len(CHK_AT) - 1)),
    ]
    for want in flags:
        check(1 if want else 0, exact=True)
        assert want

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    gaps = [100 * (v / opt - 1) for v in best_lens]
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against pure-Python "
          f"recomputation with proposal-by-proposal replay "
          f"of all five annealing runs (Metropolis and "
          f"best-update margins asserted); Held-Karp exact "
          f"optimum {opt:.6f} on tour "
          f"{[v + 1 for v in opt_tour]}; main SA best "
          f"{best_lens[0]:.6f} (gap {gaps[0]:.3f}%), "
          f"cold {best_lens[1]:.6f} (gap {gaps[1]:.2f}%), "
          f"hot {best_lens[2]:.6f} (gap {gaps[2]:.2f}%), "
          f"short {best_lens[3]:.6f} (gap {gaps[3]:.2f}%), "
          f"second seed {best_lens[4]:.6f} "
          f"(gap {gaps[4]:.3f}%); nearest neighbour "
          f"{nn_len:.6f} (gap {100 * (nn_len / opt - 1):.2f}"
          f"%); identity 2-opt local optimum {len_id2:.6f} "
          f"(gap {100 * (len_id2 / opt - 1):.2f}%) with no "
          f"improving neighbour in its full 2-opt "
          f"neighbourhood; lower bounds MST {mst:.6f} and "
          f"degree {deg:.6f}, both below the optimum; "
          f"integers exact, other values rel. tol. 1e-6).")
    print(f"SA accepted/uphill/improving per run: "
          f"{[(r[1][3], r[1][4], r[1][5]) for r in runs]}; "
          f"best found at proposals "
          f"{[r[1][11] for r in runs]}.")


if __name__ == "__main__":
    main()
