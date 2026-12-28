#!/usr/bin/env python3
"""Independent witness for qaplayout.m (QAP facility layout,
CRAFT steepest pairwise exchange, nine deterministic starts).

The instance (flow matrix F, bay coordinates, current
layout) is parsed out of qaplayout.m and cross-checked
against the constants below, so script and witness cannot
silently disagree about the data.  Every printed number is
then recomputed from the raw data by routes independent of
the .m script:

  * layout cost by the matrix form
    0.5 * sum(F * D[p][:, p]) with D built by NumPy
    broadcasting from the coordinates (the .m script sums
    over department pairs i<j in nested loops);
  * the rearrangement lower bound by np.sort pairing;
  * CRAFT re-run per start with the stated tie rule
    (steepest improving swap, first pair in i<j order);
  * certificates that do not depend on the CRAFT path at
    all: each printed final layout must be a permutation
    and pairwise locally optimal (none of its 28 swaps
    improves it), and the best printed cost must equal
    the true QAP optimum found by enumerating all
    8! = 40320 layouts here with itertools.permutations.

The .m script is run through Taraz (mr.run_source); every
printed number is compared, integers and layouts exactly,
the rest to 1e-6 relative (the script prints %.10g).
"""
import itertools
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against qaplayout.m.
F_DATA = np.array(
    [[0, 40, 5, 0, 0, 0, 4, 0],
     [40, 0, 35, 8, 0, 0, 0, 12],
     [5, 35, 0, 30, 6, 0, 3, 0],
     [0, 8, 30, 0, 28, 0, 5, 0],
     [0, 0, 6, 28, 0, 22, 10, 6],
     [0, 0, 0, 0, 22, 0, 20, 0],
     [4, 0, 3, 5, 10, 20, 0, 38],
     [0, 12, 0, 0, 6, 0, 38, 0]], dtype=float)
COORD_DATA = np.array(
    [[0, 0], [10, 0], [20, 0], [30, 0],
     [0, 12], [10, 12], [20, 12], [30, 12]], dtype=float)
CURRENT_DATA = np.array([8, 4, 6, 1, 7, 3, 5, 2], dtype=float)
N = 8


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        rows = [row.replace("...", " ")
                for row in body.split(";")]
        return np.array([[float(v) for v in row.split()]
                         for row in rows if row.split()])

    return matrix("F"), matrix("coord"), matrix("current")[0]


def main():
    with open(os.path.join(HERE, "qaplayout.m")) as fh:
        source = fh.read()
    f_m, coord_m, current_m = parse_m_data(source)
    assert np.array_equal(f_m, F_DATA), "F differs from witness"
    assert np.array_equal(coord_m, COORD_DATA), "coord differs"
    assert np.array_equal(current_m, CURRENT_DATA), \
        "current layout differs"
    assert np.array_equal(F_DATA, F_DATA.T), "F not symmetric"
    assert sorted(CURRENT_DATA.tolist()) == list(range(1, N + 1))

    # Rectilinear distances by broadcasting; cost by the
    # matrix form (each pair counted twice, hence 0.5).
    d = (np.abs(COORD_DATA[:, 0][:, None]
                - COORD_DATA[:, 0][None, :])
         + np.abs(COORD_DATA[:, 1][:, None]
                  - COORD_DATA[:, 1][None, :]))

    def cost(p):
        p = np.asarray(p)
        return 0.5 * float(np.sum(F_DATA * d[np.ix_(p, p)]))

    total_flow = float(np.sum(np.triu(F_DATA, 1)))
    flows_desc = np.sort(np.triu(F_DATA, 1)[
        np.triu_indices(N, 1)])[::-1]
    dists_asc = np.sort(d[np.triu_indices(N, 1)])
    lower_bound = float(flows_desc @ dists_asc)
    min_dist = float(dists_asc[0])

    def craft(p):
        p = list(p)
        cur = cost(p)
        swaps = 0
        while True:
            best = None
            for i in range(N):
                for j in range(i + 1, N):
                    q = p[:]
                    q[i], q[j] = q[j], q[i]
                    c = cost(q)
                    if c < cur - 1e-9 and (best is None
                                           or c < best[0]):
                        best = (c, q)
            if best is None:
                return cur, swaps, p
            cur, p = best
            swaps += 1

    starts = [[int(v) - 1 for v in CURRENT_DATA]]
    starts += [[(i + k) % N for i in range(N)]
               for k in range(N)]
    runs = []
    for st in starts:
        final_cost, swaps, final = craft(st)
        runs.append((cost(st), final_cost, swaps, final))
    best_idx = min(range(len(runs)),
                   key=lambda s: runs[s][1])
    best_cost = runs[best_idx][1]
    best_layout = runs[best_idx][3]
    current_cost, current_craft = runs[0][0], runs[0][1]

    def adjacent_flow(p):
        return float(sum(
            F_DATA[i, j]
            for i in range(N) for j in range(i + 1, N)
            if d[p[i], p[j]] == min_dist))

    adj_current = adjacent_flow(starts[0])
    adj_best = adjacent_flow(best_layout)

    expected = [float(N), total_flow, lower_bound]
    for init_cost, final_cost, swaps, final in runs:
        expected += [init_cost, final_cost, float(swaps)]
        expected += [float(v + 1) for v in final]
    expected += [current_cost, current_craft, best_cost,
                 float(best_idx + 1)]
    expected += [float(v + 1) for v in best_layout]
    expected += [
        100 * (current_cost - best_cost) / current_cost,
        100 * (current_craft - best_cost) / best_cost,
        100 * (best_cost - lower_bound) / lower_bound,
        current_cost / total_flow,
        best_cost / total_flow,
        adj_current,
        adj_best,
        100 * adj_best / total_flow,
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (
        f"printed {len(printed)} values, "
        f"expected {len(expected)}")
    for idx, (got, want) in enumerate(zip(printed, expected)):
        assert abs(got - want) <= 1e-6 * max(1.0, abs(want)), (
            f"value {idx}: printed {got}, witness {want}")

    # Path-independent certificates on the printed layouts.
    pos = 3
    for _ in runs:
        pos += 3
        layout = [int(v) - 1 for v in printed[pos:pos + N]]
        pos += N
        assert sorted(layout) == list(range(N)), layout
        base = cost(layout)
        for i in range(N):
            for j in range(i + 1, N):
                q = layout[:]
                q[i], q[j] = q[j], q[i]
                assert cost(q) >= base - 1e-9, \
                    f"printed layout not locally optimal: {layout}"

    # True optimum by complete enumeration of all 40320
    # layouts (pair-list arithmetic, a third cost route).
    pairs = [(i, j, F_DATA[i, j])
             for i in range(N) for j in range(i + 1, N)
             if F_DATA[i, j] > 0]
    global_cost = None
    n_global = 0
    n_layouts = 0
    for perm in itertools.permutations(range(N)):
        n_layouts += 1
        c = sum(f * d[perm[i], perm[j]] for i, j, f in pairs)
        if global_cost is None or c < global_cost - 1e-9:
            global_cost, n_global = c, 1
        elif abs(c - global_cost) <= 1e-9:
            n_global += 1
    assert n_layouts == 40320, n_layouts
    assert abs(best_cost - global_cost) <= 1e-9, (
        f"best CRAFT {best_cost} != global {global_cost}")
    assert lower_bound <= global_cost + 1e-9
    assert current_craft > global_cost, \
        "current-start CRAFT should stall above the optimum"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(matrix-form cost, np.sort rearrangement bound, "
          f"CRAFT re-run per start; every printed final "
          f"layout certified a permutation and pairwise "
          f"locally optimal; best cost certified globally "
          f"optimal by enumeration of all {n_layouts} "
          f"layouts, {n_global} of them optimal).")
    print(f"totalFlow={total_flow:.10g} trips/day; "
          f"lowerBound={lower_bound:.10g}; "
          f"current={current_cost:.10g}; "
          f"currentStartCRAFT={current_craft:.10g} "
          f"(+{100 * (current_craft - best_cost) / best_cost:.6g}% "
          f"over optimum); best={best_cost:.10g} "
          f"trip-m/day from start {best_idx + 1}, "
          f"layout={[v + 1 for v in best_layout]}; "
          f"saving vs current="
          f"{100 * (current_cost - best_cost) / current_cost:.6g}%; "
          f"best over lower bound="
          f"{100 * (best_cost - lower_bound) / lower_bound:.6g}%; "
          f"mean trip {current_cost / total_flow:.6g} m -> "
          f"{best_cost / total_flow:.6g} m; adjacent flow "
          f"{adj_current:.10g} -> {adj_best:.10g} "
          f"({100 * adj_best / total_flow:.6g}% of total).")
    for s, (init_cost, final_cost, swaps, final) in \
            enumerate(runs, start=1):
        print(f"start {s}: {init_cost:.10g} -> "
              f"{final_cost:.10g} in {swaps} swaps, "
              f"layout={[v + 1 for v in final]}")


if __name__ == "__main__":
    main()
