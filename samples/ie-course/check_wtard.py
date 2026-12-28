#!/usr/bin/env python3
"""Independent checker for wtard.m (1||sum w_j T_j).

The processing times, weights, due dates, n and the ATC
parameter k are parsed out of wtard.m itself and cross-checked
against the constants below, so the script and this checker
cannot silently disagree about the instance. Everything else
is recomputed independently from the specification in the .m
header:

* the slot lower bounds s(k) (cumulative sums of the sorted
  processing times) and the positional lower bound, solved
  here as an assignment problem with the Hungarian algorithm
  (scipy.optimize.linear_sum_assignment) -- the .m script uses
  subset DP instead;
* the three dispatching rules EDD, WSPT and ATC (k = 2, ties
  by smaller job id), each rebuilt from its rule;
* every printed sequence, validated from scratch: it must be
  a permutation of the jobs, and its printed completion times,
  tardinesses, weighted tardiness, tardy count, maximum
  tardiness and sum of completion times must follow from the
  raw data alone.

The decisive witness is exact and formulated differently from
the .m search: the optimum is found by forward dynamic
programming over job subsets (appending one job at a time to a
set already scheduled first), which also counts the optimal
sequences. The .m backward DP (last job of each set, ties by
smaller job id) is additionally replicated from its
specification to check the printed optimal sequence itself.
The .m script is run through Taraz (mr.run_source). Counts,
ids, times and costs are integers and are compared exactly;
gap percentages to 1e-6 relative (the script prints %.10g).
"""
import math
import os
import re
import sys

from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against what wtard.m
# declares. P/W/D[j]: processing time (hours), weight and due
# date (hours) of job j+1.
P = [5, 4, 3, 2, 5, 9, 3, 10, 7, 8]
W = [5, 3, 3, 9, 7, 3, 7, 6, 6, 10]
D = [32, 25, 16, 41, 21, 28, 18, 41, 27, 19]
N = 10
K_ATC = 2


def parse_m_data(source):
    """Extract p/w/d/n/k_atc from the .m source."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def row(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [int(float(v)) for v in body.split()]

    def scalar(name):
        return int(re.search(rf"\b{name}\s*=\s*(\d+)\s*;",
                             code).group(1))

    return row("p"), row("w"), row("d"), scalar("n"), \
        scalar("k_atc")


def evaluate(seq):
    """(completion, tardiness, cost, n_tardy, max_tard, sum_c)
    for a 0-based sequence, from the raw data alone."""
    comp, tard = [], []
    t = 0
    for j in seq:
        t += P[j]
        comp.append(t)
        tard.append(max(0, t - D[j]))
    cost = sum(W[j] * tard[i] for i, j in enumerate(seq))
    return (comp, tard, cost,
            sum(1 for x in tard if x > 0), max(tard), sum(comp))


def edd():
    return sorted(range(N), key=lambda j: (D[j], j))


def wspt():
    return sorted(range(N), key=lambda j: (-W[j] / P[j], j))


def atc():
    rem = list(range(N))
    t = 0
    seq = []
    while rem:
        pbar = sum(P[j] for j in rem) / len(rem)

        def index(j):
            slack = max(D[j] - P[j] - t, 0)
            return (W[j] / P[j]) * math.exp(
                -slack / (K_ATC * pbar))

        pick = max(rem, key=lambda j: (index(j), -j))
        seq.append(pick)
        t += P[pick]
        rem.remove(pick)
    return seq


def positional_lb(slots):
    """Hungarian assignment of jobs to slot lower bounds."""
    cost = [[W[j] * max(0, slots[k] - D[j]) for k in range(N)]
            for j in range(N)]
    rows, cols = linear_sum_assignment(cost)
    return sum(cost[j][k] for j, k in zip(rows, cols))


def exact_forward():
    """Forward subset DP: (optimum, number of optimal
    sequences). Appending job j to a set S scheduled first
    completes it at sum_{i in S} p(i) + p(j)."""
    nmask = 1 << N
    sump = [0] * nmask
    for mask in range(1, nmask):
        bit = mask & -mask
        sump[mask] = sump[mask ^ bit] + P[bit.bit_length() - 1]
    inf = float("inf")
    dp = [inf] * nmask
    cnt = [0] * nmask
    dp[0], cnt[0] = 0, 1
    for mask in range(nmask):
        if dp[mask] == inf:
            continue
        for j in range(N):
            if not mask >> j & 1:
                nm = mask | (1 << j)
                v = dp[mask] + W[j] * max(0, sump[nm] - D[j])
                if v < dp[nm]:
                    dp[nm], cnt[nm] = v, cnt[mask]
                elif v == dp[nm]:
                    cnt[nm] += cnt[mask]
    return dp[-1], cnt[-1]


def exact_backward_seq():
    """Replicate the .m backward DP (last job of each set,
    ties by smaller job id); returns the 0-based sequence."""
    nmask = 1 << N
    sump = [0] * nmask
    for mask in range(1, nmask):
        bit = mask & -mask
        sump[mask] = sump[mask ^ bit] + P[bit.bit_length() - 1]
    dp = [float("inf")] * nmask
    choice = [-1] * nmask
    dp[0] = 0
    for mask in range(1, nmask):
        for j in range(N):
            if mask >> j & 1:
                v = dp[mask ^ (1 << j)] + \
                    W[j] * max(0, sump[mask] - D[j])
                if v < dp[mask]:
                    dp[mask], choice[mask] = v, j
    seq = []
    mask = nmask - 1
    while mask:
        j = choice[mask]
        seq.append(j)
        mask ^= 1 << j
    return seq[::-1]


def result_rows(label, seq):
    comp, tard, cost, n_tardy, max_tard, sum_c = evaluate(seq)
    rows = [(f"{label} job at position {i + 1}", seq[i] + 1,
             True) for i in range(N)]
    rows += [(f"{label} completion at position {i + 1} (h)",
              comp[i], True) for i in range(N)]
    rows += [(f"{label} tardiness at position {i + 1} (h)",
              tard[i], True) for i in range(N)]
    rows += [(f"{label} weighted tardiness", cost, True),
             (f"{label} tardy jobs", n_tardy, True),
             (f"{label} max tardiness (h)", max_tard, True),
             (f"{label} sum of completion times (h)", sum_c,
              True)]
    return rows, cost


def validate_printed(label, printed, at):
    """The printed block itself, from scratch: permutation,
    then completion/tardiness/cost following from raw data."""
    seq = [int(v) - 1 for v in printed[at:at + N]]
    assert sorted(seq) == list(range(N)), (label, seq)
    comp, tard, cost, n_tardy, max_tard, sum_c = evaluate(seq)
    assert [int(v) for v in printed[at + N:at + 2 * N]] == comp, \
        label
    assert [int(v) for v in
            printed[at + 2 * N:at + 3 * N]] == tard, label
    tail = [int(v) for v in printed[at + 3 * N:at + 3 * N + 4]]
    assert tail == [cost, n_tardy, max_tard, sum_c], \
        (label, tail)
    return cost


def main():
    with open(os.path.join(HERE, "wtard.m"),
              encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (P, W, D, N, K_ATC), \
        "wtard.m data differs from the checker's constants"

    total_p = sum(P)
    slots = []
    acc = 0
    for x in sorted(P):
        acc += x
        slots.append(acc)
    lb = positional_lb(slots)
    seqs = [("EDD", edd()), ("WSPT", wspt()), ("ATC", atc()),
            ("exact", exact_backward_seq())]
    opt, opt_count = exact_forward()
    assert evaluate(seqs[3][1])[2] == opt
    assert lb <= opt

    expected = [
        ("jobs", N, True),
        ("total processing time (h)", total_p, True),
        ("ATC parameter k", K_ATC, True),
    ]
    expected += [(f"slot lower bound s({i + 1}) (h)", slots[i],
                  True) for i in range(N)]
    expected += [("positional lower bound", lb, True)]
    costs = {}
    for label, seq in seqs:
        rows, cost = result_rows(label, seq)
        expected += rows
        costs[label] = cost
    for label in ("EDD", "WSPT", "ATC"):
        expected += [
            (f"{label} gap over optimum", costs[label] - opt,
             True),
            (f"{label} gap over optimum (%)",
             100 * (costs[label] / opt - 1), False),
        ]
    expected += [
        ("optimum excess over lower bound", opt - lb, True),
        ("optimum excess over lower bound (%)",
         100 * (opt / lb - 1), False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))

    # The four printed sequences themselves, validated from
    # scratch (permutation, times and costs from raw data).
    at = 3 + N + 1
    for label, _ in seqs:
        validate_printed(label, printed, at)
        at += 3 * N + 4

    print(f"{'#':>3}  {'quantity':<48} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<48} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS: {len(expected)}/{len(expected)} printed "
          f"values match the independent recomputation "
          f"(independent slots, Hungarian lower bound, EDD/"
          f"WSPT/ATC rebuilt from their rules, printed "
          f"sequences validated as permutations with times "
          f"and costs from raw data; counts/ids/times/costs "
          f"exact, gap percentages rel. tol. 1e-6).")
    print(f"Exact optimum: {opt} by forward subset DP over "
          f"2^{N} = {2 ** N} job subsets, attained by "
          f"{opt_count} sequences. Positional lower bound "
          f"{lb} by Hungarian assignment (optimum "
          f"{opt - lb} = {100 * (opt / lb - 1):.4g}% above "
          f"it). EDD {costs['EDD']} "
          f"(gap {costs['EDD'] - opt}), WSPT {costs['WSPT']} "
          f"(gap {costs['WSPT'] - opt}), ATC {costs['ATC']} "
          f"(gap {costs['ATC'] - opt}).")


if __name__ == "__main__":
    main()
