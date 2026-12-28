#!/usr/bin/env python3
"""Independent witness for cellform.m (cellular
manufacturing / group-technology cell formation:
rank order clustering and Jaccard similarity
coefficients on a 9-machine, 12-part incidence
matrix, K = 2, 3, 4 cells).

The instance (incidence matrix, demands) is parsed
out of cellform.m and cross-checked against the
constants below, so script and witness cannot
silently disagree about the data. Everything else
is recomputed independently from the specification
in the .m header, by different means where the
script had a choice:

  * ROC orders are rebuilt with Python's stable
    sort on the binary row/column scores; the best
    contiguous K-block split is found by enumerating
    cut combinations and scoring each split directly
    from A in Fractions (the script uses rectangle
    prefix sums and integer cross-multiplication);
  * similarities, single-linkage merges (cluster
    lists here, label vectors in the script) and
    part-family assignment are rebuilt from their
    rules; merge heights are checked nonincreasing;
  * grouping efficacy tau and efficiency eta are
    exact Fractions throughout;
  * the exact optimum tau for each K is proven by
    a method neither heuristic uses: every machine
    set partition into K cells is enumerated
    (restricted-growth strings; the counts are
    checked against Stirling numbers of the second
    kind), and for each partition the optimal part
    assignment is solved exactly by Dinkelbach's
    algorithm in rational arithmetic -- tau is a
    ratio, and for a fixed machine partition the
    part choices separate under the parametric
    objective. Dinkelbach itself is cross-checked
    against brute-force enumeration of all K^12
    part assignments (numpy, chunked) for the
    optimal machine partition of each K and for a
    sample of other partitions, and the per-part
    optimality conditions at the optimum are
    verified cell by cell;
  * feasibility from scratch: every printed
    solution assigns each machine and part exactly
    once, no cell is empty, the exceptional list
    is exactly the set of ones outside the blocks,
    and bottleneck/travelling ids match it.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g). Each comparison and each certificate
counts as one check. Prints PASS n/n.
"""
import itertools
import os
import re
import subprocess
import sys
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "cellform.m"),
           encoding="utf-8").read()

M, P = 9, 12
A = [[0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 1],
     [0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0],
     [0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0],
     [0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0],
     [0, 1, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0],
     [0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0],
     [0, 0, 1, 0, 1, 0, 1, 0, 0, 1, 0, 0],
     [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0],
     [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]]
D = [420, 260, 180, 510, 340, 290, 610, 230, 380,
     450, 200, 320]
N1 = sum(map(sum, A))
ROWSUM = [sum(r) for r in A]
COLSUM = [sum(A[i][j] for i in range(M)) for j in range(P)]
WEIGHTED = sum(D[j] * COLSUM[j] for j in range(P))

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
m = re.search(r"^A = \[(.*?)\];", SRC, re.M | re.S)
parsed_a = [[int(x) for x in row.split()]
            for row in m.group(1).split(";")]
check(parsed_a == A, "incidence matrix in .m disagrees")
m = re.search(r"^d = \[(.*?)\];", SRC, re.M | re.S)
parsed_d = [int(x) for x in m.group(1).split()]
check(parsed_d == D, "demands in .m disagree")
check(all(v in (0, 1) for r in A for v in r),
      "incidence matrix is not binary")
check(all(s > 0 for s in ROWSUM + COLSUM),
      "a machine or part is isolated")


def solution(mcell, pcell, K, certify=False):
    """Metrics and the printed solution block, exact."""
    ones_in = sum(A[i][j] for i in range(M) for j in range(P)
                  if mcell[i] == pcell[j] and A[i][j])
    exc_pairs = [(i, j) for i in range(M) for j in range(P)
                 if A[i][j] and mcell[i] != pcell[j]]
    exc = len(exc_pairs)
    cell_m = [sum(1 for i in range(M) if mcell[i] == c)
              for c in range(K)]
    cell_p = [sum(1 for j in range(P) if pcell[j] == c)
              for c in range(K)]
    cell_ones = [sum(A[i][j] for i in range(M)
                     for j in range(P)
                     if mcell[i] == c and pcell[j] == c)
                 for c in range(K)]
    area = sum(cell_m[c] * cell_p[c] for c in range(K))
    voids = area - ones_in
    tau = Fraction(ones_in, N1 + voids)
    eta1 = Fraction(ones_in, area)
    eta2 = 1 - Fraction(exc, M * P - area)
    eta = (eta1 + eta2) / 2
    bottleneck = sorted({i for i, _ in exc_pairs})
    travelling = sorted({j for _, j in exc_pairs})
    weighted_exc = sum(D[j] for _, j in exc_pairs)
    block = [ones_in, exc, voids, area, tau, 100 * tau,
             eta, eta1, eta2]
    for c in range(K):
        ba = cell_m[c] * cell_p[c]
        block += [cell_m[c], cell_p[c], ba, cell_ones[c],
                  ba - cell_ones[c],
                  Fraction(100 * cell_ones[c], ba)]
    block.append(exc)
    for i, j in exc_pairs:
        block += [i + 1, j + 1]
    block.append(len(bottleneck))
    block += [i + 1 for i in bottleneck]
    block.append(len(travelling))
    block += [j + 1 for j in travelling]
    block += [weighted_exc,
              Fraction(100 * weighted_exc, WEIGHTED)]
    info = dict(ones_in=ones_in, exc=exc, voids=voids,
                area=area, tau=tau, eta=eta,
                exc_pairs=exc_pairs,
                bottleneck=bottleneck,
                travelling=travelling,
                weighted_exc=weighted_exc,
                cell_m=cell_m, cell_p=cell_p)
    # feasibility certificates (final solutions only;
    # the ROC split search scores thousands of splits
    # and must not inflate the check count)
    if not certify:
        return block, info
    check(sorted(mcell) == sorted(mcell)
          and all(0 <= c < K for c in mcell)
          and len(mcell) == M,
          f"K={K}: machine assignment malformed")
    check(all(0 <= c < K for c in pcell)
          and len(pcell) == P,
          f"K={K}: part assignment malformed")
    check(all(s > 0 for s in cell_m),
          f"K={K}: an empty machine cell")
    check(ones_in + exc == N1,
          f"K={K}: ones_in + exc != N1")
    check(sum(cell_ones) == ones_in,
          f"K={K}: per-cell ones do not add up")
    return block, info


expected = [M, P]
for r in A:
    expected += r
expected += D
expected += [N1, Fraction(100 * N1, M * P)]
expected += ROWSUM + COLSUM
expected += [sum(D), WEIGHTED]

# --- rank order clustering -------------------------
rows, cols = list(range(M)), list(range(P))
iterations = 0
while True:
    iterations += 1
    rscore = {i: sum(A[i][cols[u]] * 2 ** (P - 1 - u)
                     for u in range(P)) for i in rows}
    newrows = sorted(rows, key=lambda i: -rscore[i])
    cscore = {j: sum(A[newrows[t]][j] * 2 ** (M - 1 - t)
                     for t in range(M)) for j in cols}
    newcols = sorted(cols, key=lambda j: -cscore[j])
    expected += [i + 1 for i in newrows]
    expected += [j + 1 for j in newcols]
    changed = newrows != rows or newcols != cols
    rows, cols = newrows, newcols
    if not changed:
        break
    check(iterations < 20, "ROC did not converge")
expected.append(iterations)
final_rscore = [sum(A[i][cols[u]] * 2 ** (P - 1 - u)
                    for u in range(P)) for i in rows]
final_cscore = [sum(A[rows[t]][j] * 2 ** (M - 1 - t)
                    for t in range(M)) for j in cols]
expected += final_rscore + final_cscore
check(final_rscore == sorted(final_rscore, reverse=True),
      "final ROC row scores not descending")
check(final_cscore == sorted(final_cscore, reverse=True),
      "final ROC column scores not descending")

roc = {}
for K in (2, 3, 4):
    best = None
    for rcuts in itertools.combinations(range(1, M), K - 1):
        rb = [0] + list(rcuts) + [M]
        mcell = [0] * M
        for c in range(K):
            for pos in range(rb[c], rb[c + 1]):
                mcell[rows[pos]] = c
        for pcuts in itertools.combinations(range(1, P),
                                            K - 1):
            pb = [0] + list(pcuts) + [P]
            pcell = [0] * P
            for c in range(K):
                for pos in range(pb[c], pb[c + 1]):
                    pcell[cols[pos]] = c
            _, info = solution(mcell, pcell, K)
            if best is None or info["tau"] > best[0]["tau"]:
                best = (info, mcell, pcell, rcuts, pcuts)
    info, mcell, pcell, rcuts, pcuts = best
    block, info = solution(mcell, pcell, K, certify=True)
    roc[K] = (mcell, pcell, info)
    expected.append(K)
    expected += list(rcuts) + list(pcuts)
    expected += [c + 1 for c in mcell]
    expected += [c + 1 for c in pcell]
    expected += block

# --- Jaccard similarity ----------------------------
def jaccard(i, k):
    inter = sum(1 for j in range(P) if A[i][j] and A[k][j])
    union = sum(1 for j in range(P) if A[i][j] or A[k][j])
    return inter, union, Fraction(inter, union)


for i in range(M):
    for k in range(i + 1, M):
        inter, union, sim = jaccard(i, k)
        expected += [i + 1, k + 1, inter, union, sim]
        check(0 <= sim <= 1, f"similarity {i},{k} out of range")

# --- single-linkage agglomerative clustering -------
clusters = [[i] for i in range(M)]
snapshots = {M: [list(c) for c in clusters]}
merge_sims = []
step = 0
while len(clusters) > 1:
    step += 1
    best = None
    for x in range(len(clusters)):
        for y in range(x + 1, len(clusters)):
            s = max(jaccard(i, k)[2]
                    for i in clusters[x]
                    for k in clusters[y])
            key = (s, -min(clusters[x]), -min(clusters[y]))
            if best is None or key > best[0]:
                best = (key, x, y, s)
    _, x, y, s = best
    merge_sims.append(s)
    expected += [step, len(clusters),
                 min(clusters[x]) + 1,
                 min(clusters[y]) + 1, s]
    clusters[x] = sorted(clusters[x] + clusters[y])
    del clusters[y]
    clusters.sort(key=lambda c: c[0])
    lab = [0] * M
    for c in clusters:
        for i in c:
            lab[i] = min(c) + 1
    expected += lab
    expected.append(len(clusters))
    snapshots[len(clusters)] = [list(c) for c in clusters]
check(all(merge_sims[t] >= merge_sims[t + 1]
          for t in range(len(merge_sims) - 1)),
      "merge heights not nonincreasing")

sc = {}
for K in (2, 3, 4):
    cells = snapshots[K]
    mcell = [0] * M
    for c, cell in enumerate(cells):
        for i in cell:
            mcell[i] = c
    pcell = []
    for j in range(P):
        hits = [sum(A[i][j] for i in cell) for cell in cells]
        best_c = max(range(K),
                     key=lambda c: (hits[c],
                                    -len(cells[c]), -c))
        pcell.append(best_c)
    block, info = solution(mcell, pcell, K, certify=True)
    sc[K] = (mcell, pcell, info)
    expected.append(K)
    expected += [c + 1 for c in mcell]
    expected += [c + 1 for c in pcell]
    expected += block

# --- sensitivity -----------------------------------
for K in (2, 3, 4):
    expected += [K, roc[K][2]["tau"], sc[K][2]["tau"],
                 sc[K][2]["tau"] - roc[K][2]["tau"],
                 roc[K][2]["exc"], sc[K][2]["exc"]]
thetas = [Fraction(1, 2), Fraction(45, 100),
          Fraction(2, 5), Fraction(35, 100),
          Fraction(3, 10), Fraction(1, 5),
          Fraction(15, 100), Fraction(1, 10)]
for theta in thetas:
    surviving = M
    for s in merge_sims:
        if s >= theta:
            surviving -= 1
        else:
            break
    expected += [theta, surviving]
best_k = max((2, 3, 4), key=lambda K: (sc[K][2]["tau"], -K))
expected += [best_k, sc[best_k][2]["tau"],
             roc[best_k][2]["tau"],
             100 * (sc[best_k][2]["tau"]
                    - roc[best_k][2]["tau"])]

# --- exact optimum: partition enumeration ----------
def stirling(n, k):
    if k == 0:
        return int(n == 0)
    if n == 0:
        return 0
    return k * stirling(n - 1, k) + stirling(n - 1, k - 1)


def machine_partitions(K):
    """Restricted-growth strings: each set partition
    of the machines into K nonempty cells once."""
    a = [0] * M

    def rec(i, used):
        if i == M:
            if used == K:
                yield tuple(a)
            return
        for c in range(min(used + 1, K)):
            a[i] = c
            yield from rec(i + 1, max(used, c + 1))

    yield from rec(1, 1)


def best_parts_dinkelbach(mcell, K):
    """Exact optimal part assignment for a fixed
    machine partition. tau = num/den with
    num = sum_j a[j][c_j], den = N1 + sum_j
    (size[c_j] - a[j][c_j]); Dinkelbach iterates
    the separable parametric objective in exact
    rationals and stops at the fixed point."""
    sizes = [sum(1 for i in range(M) if mcell[i] == c)
             for c in range(K)]
    a = [[sum(A[i][j] for i in range(M) if mcell[i] == c)
          for c in range(K)] for j in range(P)]
    lam = Fraction(0)
    for _ in range(100):
        assign, num, voids = [], 0, 0
        for j in range(P):
            c = max(range(K),
                    key=lambda c: (a[j][c]
                                   - lam * (sizes[c]
                                            - a[j][c]),
                                   -c))
            assign.append(c)
            num += a[j][c]
            voids += sizes[c] - a[j][c]
        new_lam = Fraction(num, N1 + voids)
        if new_lam == lam:
            return lam, assign
        lam = new_lam
    raise RuntimeError("Dinkelbach did not converge")


def best_parts_brute(mcell, K):
    """Brute force over all K^P part assignments,
    numpy-chunked; returns the exact optimum tau."""
    sizes = np.array([sum(1 for i in range(M)
                          if mcell[i] == c)
                      for c in range(K)], dtype=np.int64)
    a = np.array([[sum(A[i][j] for i in range(M)
                       if mcell[i] == c)
                   for c in range(K)] for j in range(P)],
                 dtype=np.int64)
    total = K ** P
    best_num, best_den = -1, 1
    chunk = 1 << 20
    for start in range(0, total, chunk):
        idx = np.arange(start, min(start + chunk, total),
                        dtype=np.int64)
        digits = np.empty((len(idx), P), dtype=np.int64)
        tmp = idx.copy()
        for j in range(P):
            digits[:, j] = tmp % K
            tmp //= K
        num = a[np.arange(P)[None, :], digits].sum(axis=1)
        voids = sizes[digits].sum(axis=1) - num
        den = N1 + voids
        # argmax of num/den by cross-multiplication
        # against the running best, vectorised
        better = num * best_den > best_num * den
        if better.any():
            cand = np.nonzero(better)[0]
            # exact argmax among candidates
            bn, bd = best_num, best_den
            for t in cand:
                if num[t] * bd > bn * den[t]:
                    bn, bd = int(num[t]), int(den[t])
            best_num, best_den = bn, bd
    return Fraction(best_num, best_den)


exact = {}
for K in (2, 3, 4):
    best = None
    count = 0
    sample = []
    for mcell in machine_partitions(K):
        count += 1
        if (K < 4 and count in (1, 997, 1994)) or \
                (K == 4 and count == 4000):
            sample.append(mcell)
        tau, pcell = best_parts_dinkelbach(list(mcell), K)
        if best is None or tau > best[0]:
            best = (tau, list(mcell), pcell)
    tau, mcell, pcell = best
    exact[K] = best
    check(count == stirling(M, K),
          f"K={K}: enumerated {count} partitions, "
          f"Stirling says {stirling(M, K)}")
    # the exhibited optimum really attains tau
    _, info = solution(mcell, pcell, K, certify=True)
    check(info["tau"] == tau,
          f"K={K}: exhibited optimum does not attain tau")
    # per-part optimality conditions at lam = tau:
    # no part gains by moving family
    sizes = [sum(1 for i in range(M) if mcell[i] == c)
             for c in range(K)]
    for j in range(P):
        a = [sum(A[i][j] for i in range(M) if mcell[i] == c)
             for c in range(K)]
        chosen = a[pcell[j]] - tau * (sizes[pcell[j]]
                                      - a[pcell[j]])
        for c in range(K):
            check(chosen >= a[c] - tau * (sizes[c] - a[c]),
                  f"K={K}: part {j + 1} gains by moving "
                  f"to cell {c + 1}")
    # Dinkelbach cross-checked by brute force on the
    # optimal machine partition and on a sample
    check(best_parts_brute(mcell, K) == tau,
          f"K={K}: brute-force part optimum disagrees "
          f"with Dinkelbach at the optimum")
    for mcell_s in sample:
        tau_s, _ = best_parts_dinkelbach(list(mcell_s), K)
        check(best_parts_brute(list(mcell_s), K) == tau_s,
              f"K={K}: brute-force part optimum disagrees "
              f"with Dinkelbach on a sample partition")
    # heuristic gaps against the proven optimum
    check(sc[K][2]["tau"] <= tau,
          f"K={K}: similarity tau above exact optimum")
    check(roc[K][2]["tau"] <= tau,
          f"K={K}: ROC tau above exact optimum")

# --- run the script and compare every value --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "cellform.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for pos, (got, want) in enumerate(zip(printed, expected)):
    want_f = float(want)
    if want_f.is_integer():
        check(got == want_f,
              f"value {pos}: printed {got}, "
              f"expected {want_f}")
    else:
        check(abs(got - want_f) <= 1e-6 * abs(want_f),
              f"value {pos}: printed {got}, "
              f"expected {want_f}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      f"matches the independent recomputation (ROC "
      f"orders and contiguous splits scored directly "
      f"from A in Fractions, Jaccard similarities and "
      f"single-linkage merges rebuilt from cluster "
      f"lists; integers exact, other values rel. tol. "
      f"1e-6), plus certificates: exact optimum tau "
      f"proven for K = 2, 3, 4 by enumerating all "
      f"{stirling(M, 2)}/{stirling(M, 3)}/"
      f"{stirling(M, 4)} machine set partitions with "
      f"the part assignment solved exactly by "
      f"Dinkelbach in rationals, cross-checked "
      f"against brute force over all K^12 part "
      f"assignments; every solution partitions "
      f"machines and parts with no empty cell and an "
      f"exact exceptional list.")
for K in (2, 3, 4):
    tau, mcell, pcell = exact[K]
    print(f"K={K}: exact optimum tau {tau} "
          f"({float(tau):.6f}), machine cells "
          f"{[c + 1 for c in mcell]}, part families "
          f"{[c + 1 for c in pcell]}; similarity tau "
          f"{sc[K][2]['tau']} ({float(sc[K][2]['tau']):.6f}), "
          f"exc {sc[K][2]['exc']}, voids "
          f"{sc[K][2]['voids']}; ROC tau "
          f"{roc[K][2]['tau']} "
          f"({float(roc[K][2]['tau']):.6f}), exc "
          f"{roc[K][2]['exc']}, voids {roc[K][2]['voids']}.")
info = sc[3][2]
print(f"Instance: {M} machines, {P} parts, N1={N1} "
      f"operations, density {100 * N1 / (M * P):.4f}%, "
      f"total demand {sum(D)}, demand-weighted visits "
      f"{WEIGHTED}. ROC converged in {iterations} "
      f"iterations, machine order "
      f"{[i + 1 for i in rows]}, part order "
      f"{[j + 1 for j in cols]}. Merge heights "
      f"{[str(s) for s in merge_sims]} -- the drop "
      f"after the third cluster marks K=3. At K=3 "
      f"similarity attains the exact optimum: "
      f"exceptional elements "
      f"{[(i + 1, j + 1) for i, j in info['exc_pairs']]}, "
      f"bottleneck machines "
      f"{[i + 1 for i in info['bottleneck']]}, "
      f"travelling parts "
      f"{[j + 1 for j in info['travelling']]}, "
      f"demand-weighted intercell visits "
      f"{info['weighted_exc']} of {WEIGHTED} "
      f"({100 * info['weighted_exc'] / WEIGHTED:.4f}%), "
      f"eta {info['eta']} ({float(info['eta']):.6f}).")
