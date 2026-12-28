#!/usr/bin/env python3
"""Independent checker for flowshop.m (permutation flow shop).

Pure Python, no third-party packages. The processing-time matrix
is parsed out of flowshop.m itself and cross-checked against the
constants below, so the script and this checker cannot silently
disagree about the instance. Everything else is recomputed
independently from the specification in the .m header:

* the machine loads and the machine-based lower bound LB(k),
* Johnson's rule on machines 1 and 4, the CDS heuristic for
  k = 1, 2, 3, and the NEH heuristic (decreasing total processing
  time, cheapest insertion, earliest position on ties),
* the printed NEH Gantt schedule, validated from scratch: the
  sequence is a permutation of the eight jobs, every start equals
  max(previous job's finish on that machine, same job's finish on
  the previous machine), every finish minus start equals the
  processing time, and the idle and flow times follow.

The decisive witness is exact: the optimum makespan is found by
brute force over all 8! = 40320 permutations, and the heuristic
gaps are measured against it (the .m script itself only knows the
lower bound). The .m script is run through Taraz (mr.run_source).
Counts, ids and times are integers and are compared exactly; the
gap percentages and the mean flow time to 1e-6 relative (the
script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against what flowshop.m
# declares. P[j][k]: job j+1 on machine k+1, minutes.
P = [[4, 14, 11, 8],
     [13, 12, 12, 11],
     [6, 7, 16, 4],
     [11, 7, 7, 10],
     [7, 13, 10, 15],
     [18, 7, 11, 16],
     [15, 17, 5, 5],
     [15, 11, 14, 17]]
N = 8
M = 4


def parse_m_data(source):
    """Extract P/n/m from the .m source."""
    code = "\n".join(line.split("%")[0] for line in source.splitlines())
    body = re.search(r"\bP\s*=\s*\[(.*?)\];", code, re.S).group(1)
    p = [[int(float(v)) for v in row.split()]
         for row in body.split(";") if row.split()]

    def scalar(name):
        return int(re.search(rf"\b{name}\s*=\s*(\d+)\s*;", code).group(1))

    return p, scalar("n"), scalar("m")


def schedule(seq):
    """(starts, finishes) per position and machine, 0-based jobs."""
    starts = [[0] * M for _ in seq]
    finishes = [[0] * M for _ in seq]
    for i, job in enumerate(seq):
        for k in range(M):
            ready_machine = finishes[i - 1][k] if i else 0
            ready_job = finishes[i][k - 1] if k else 0
            starts[i][k] = max(ready_machine, ready_job)
            finishes[i][k] = starts[i][k] + P[job][k]
    return starts, finishes


def makespan(seq):
    return schedule(seq)[1][-1][-1] if seq else 0


def johnson(a, b):
    """Johnson's rule; ties by smaller job id in both groups."""
    left = sorted((j for j in range(N) if a[j] <= b[j]),
                  key=lambda j: (a[j], j))
    right = sorted((j for j in range(N) if a[j] > b[j]),
                   key=lambda j: (-b[j], j))
    return left + right


def cds():
    """[(k, sequence, makespan)] for k = 1..M-1, 0-based jobs."""
    out = []
    for k in range(1, M):
        a = [sum(P[j][:k]) for j in range(N)]
        b = [sum(P[j][M - k:]) for j in range(N)]
        seq = johnson(a, b)
        out.append((k, seq, makespan(seq)))
    return out


def neh():
    """(initial order, final sequence, makespan), 0-based jobs."""
    order = sorted(range(N), key=lambda j: (-sum(P[j]), j))
    seq = []
    for job in order:
        best_pos, best_ms = 0, None
        for pos in range(len(seq) + 1):
            cand_ms = makespan(seq[:pos] + [job] + seq[pos:])
            if best_ms is None or cand_ms < best_ms:
                best_pos, best_ms = pos, cand_ms
        seq = seq[:best_pos] + [job] + seq[best_pos:]
    return order, seq, makespan(seq)


def exact_optimum():
    """Brute force over all N! permutations."""
    best_ms, best_seqs = None, []
    for perm in itertools.permutations(range(N)):
        ms = makespan(list(perm))
        if best_ms is None or ms < best_ms:
            best_ms, best_seqs = ms, [perm]
        elif ms == best_ms:
            best_seqs.append(perm)
    return best_ms, best_seqs


def seq_rows(label, seq):
    return [(f"{label} position {i + 1}", job + 1, True)
            for i, job in enumerate(seq)]


def main():
    with open(os.path.join(HERE, "flowshop.m"), encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (P, N, M), \
        "flowshop.m data differs from the checker's cross-check constants"

    loads = [sum(P[j][k] for j in range(N)) for k in range(M)]
    lb_k = [min(sum(P[j][:k]) for j in range(N)) + loads[k]
            + min(sum(P[j][k + 1:]) for j in range(N))
            for k in range(M)]
    lb = max(lb_k)

    john_seq = johnson([P[j][0] for j in range(N)],
                       [P[j][M - 1] for j in range(N)])
    john_ms = makespan(john_seq)
    cds_rows = cds()
    best_k, cds_seq, cds_ms = min(cds_rows, key=lambda r: (r[2], r[0]))
    neh_order, neh_seq, neh_ms = neh()
    starts, finishes = schedule(neh_seq)
    idle = [neh_ms - loads[k] for k in range(M)]
    flow = [finishes[i][M - 1] for i in range(N)]

    def gap(ms):
        return 100 * (ms / lb - 1)

    expected = [
        ("jobs", N, True),
        ("machines", M, True),
        ("total processing time (min)", sum(loads), True),
    ]
    expected += [(f"machine {k + 1} load (min)", loads[k], True)
                 for k in range(M)]
    expected += [(f"lower bound LB({k + 1}) (min)", lb_k[k], True)
                 for k in range(M)]
    expected.append(("lower bound LB (min)", lb, True))
    expected += seq_rows("Johnson sequence", john_seq)
    expected += [
        ("Johnson makespan (min)", john_ms, True),
        ("Johnson gap over LB (%)", gap(john_ms), False),
    ]
    for k, seq, ms in cds_rows:
        expected.append((f"CDS k", k, True))
        expected += seq_rows(f"CDS k={k} sequence", seq)
        expected.append((f"CDS k={k} makespan (min)", ms, True))
    expected.append(("best CDS k", best_k, True))
    expected.append(("best CDS makespan (min)", cds_ms, True))
    expected += seq_rows("best CDS sequence", cds_seq)
    expected.append(("CDS gap over LB (%)", gap(cds_ms), False))
    expected += seq_rows("NEH initial order", neh_order)
    expected += seq_rows("NEH sequence", neh_seq)
    expected += [
        ("NEH makespan (min)", neh_ms, True),
        ("NEH gap over LB (%)", gap(neh_ms), False),
        ("best heuristic makespan (min)", min(cds_ms, neh_ms), True),
        ("best heuristic (1=CDS, 2=NEH)", 2 if neh_ms <= cds_ms else 1,
         True),
    ]
    for k in range(M):
        expected.append((f"Gantt machine id", k + 1, True))
        for i in range(N):
            expected += [
                (f"Gantt machine {k + 1} position {i + 1} job",
                 neh_seq[i] + 1, True),
                (f"Gantt machine {k + 1} position {i + 1} start (min)",
                 starts[i][k], True),
                (f"Gantt machine {k + 1} position {i + 1} finish (min)",
                 finishes[i][k], True),
            ]
    expected += [(f"machine {k + 1} idle time (min)", idle[k], True)
                 for k in range(M)]
    expected.append(("total idle time (min)", sum(idle), True))
    expected += [(f"flow time of job {neh_seq[i] + 1} (min)", flow[i],
                  True) for i in range(N)]
    expected += [
        ("total flow time (min)", sum(flow), True),
        ("mean flow time (min)", sum(flow) / N, False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed), len(expected))

    # The printed Gantt schedule itself, validated from scratch:
    # permutation, precedence, machine capacity, processing times.
    gantt_at = len(expected) - (M * (1 + 3 * N) + M + 1 + N + 2)
    printed_seq = None
    for k in range(M):
        base = gantt_at + k * (1 + 3 * N)
        assert printed[base] == k + 1
        jobs = [int(printed[base + 1 + 3 * i]) for i in range(N)]
        if printed_seq is None:
            printed_seq = jobs
        assert jobs == printed_seq, "sequence differs between machines"
        assert sorted(jobs) == list(range(1, N + 1)), jobs
        for i in range(N):
            start = printed[base + 2 + 3 * i]
            finish = printed[base + 3 + 3 * i]
            assert finish - start == P[jobs[i] - 1][k], (k, i)
            if i:
                assert start >= printed[base + 3 + 3 * (i - 1)], (k, i)
            if k:
                prev_finish = printed[base - (1 + 3 * N) + 3 + 3 * i]
                assert start >= prev_finish, (k, i)
            assert start == max(
                printed[base + 3 + 3 * (i - 1)] if i else 0,
                printed[base - (1 + 3 * N) + 3 + 3 * i] if k else 0), \
                (k, i, start)

    print(f"{'#':>3}  {'quantity':<48} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<48} {got:>12.10g} {want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    # Exact optimum by brute force; heuristic gaps against it.
    opt_ms, opt_seqs = exact_optimum()
    assert lb <= opt_ms <= min(john_ms, cds_ms, neh_ms)
    print(f"PASS: {len(expected)}/{len(expected)} printed values match "
          f"the independent recomputation (independent Johnson/CDS/NEH, "
          f"printed Gantt schedule validated feasible; counts/ids/times "
          f"exact, gaps/mean rel. tol. 1e-6).")
    print(f"Exact optimum: {opt_ms} min over all {math.factorial(N)} "
          f"permutations, attained by {len(opt_seqs)} sequence(s): "
          f"{[[j + 1 for j in s] for s in opt_seqs]}. Lower bound "
          f"{lb} min. Johnson {john_ms} min "
          f"(gap {100 * (john_ms / opt_ms - 1):.4g}% over optimum), "
          f"CDS {cds_ms} min (gap {100 * (cds_ms / opt_ms - 1):.4g}%), "
          f"NEH {neh_ms} min (gap {100 * (neh_ms / opt_ms - 1):.4g}%).")


if __name__ == "__main__":
    main()
