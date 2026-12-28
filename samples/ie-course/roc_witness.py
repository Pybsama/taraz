#!/usr/bin/env python3
"""Independent witness for roc.m (group-technology cell
formation: King 1980 rank order clustering vs McAuley
1972 single-linkage clustering, Jaccard similarity;
grouping efficacy Kumar & Chandrasekharan 1990, grouping
efficiency Chandrasekharan & Rajagopalan 1986).

Independent routes, deliberately not the .m's code paths:
(1) Provenance: the synthetic incidence matrix is
    regenerated from the documented generator (planted
    3 cells, p_in = 0.88, p_out = 0.04, NumPy
    default_rng seed 20261231, row/column shuffles from
    the same generator) and must equal the matrix
    printed by the .m, cell by cell. The planted
    assignment's own EE/voids are recomputed.
(2) ROC by binary-tuple sort keys (lexicographic row /
    column patterns) instead of the .m's integer binary
    weights; best contiguous cuts by direct EE/voids
    counting over all cut quadruples instead of the .m's
    prefix-sum identity.
(3) SLC partition by agglomerative max-similarity
    cluster merging and, separately, by
    scipy.cluster.hierarchy single linkage, instead of
    the .m's Kruskal-form union-find. The printed merge
    pairs are recomputed from the sorted pair list.
(4) Exact optimum: minimum EE + voids over ALL
    assignments of the 10 machines and 14 parts to 3
    nonempty cells, by mixed-integer programming
    (scipy.optimize.milp / HiGHS; z_ijk = 1 iff machine
    i and part j share cell k, linearised against the
    assignment variables). Both heuristics and the
    reversed-start ROC are measured against this proven
    optimum.
(5) Hand case Bh (4x5), ROC worked by hand:
      Bh rows: 01011 / 10100 / 01100 / 10011.
      Pass 1 row weights (16,8,4,2,1): r1=11, r2=20,
        r3=12, r4=19  -> rows [2 4 3 1].
      Column weights in that row order (8,4,2,1):
        c1=12, c2=3, c3=10, c4=5, c5=5
        -> cols [1 3 4 5 2] (c4/c5 tie, smaller id).
      Pass 2 row weights in that column order:
        r2=24, r4=22, r3=9, r1=7 -> rows unchanged;
        column weights unchanged. Converged, 2 passes.
(6) Structural identities on the printed values:
    assignments partition machines/parts into 3 nonempty
    cells with the printed counts; EE + inside = N1;
    voids + inside = area; tau/eta recomputed from the
    printed EE, voids, area; similarity matrix symmetric
    with unit diagonal; merge similarities
    nonincreasing; every part sits in a cell attaining
    the maximum needed-machine count under the printed
    SLC machine assignment.

The .m is run twice through mr.run_source; streams must
be identical and every printed number checked.
Prints PASS n/n.
"""
import itertools
import os
import sys

import numpy as np
from scipy import sparse
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.spatial.distance import squareform

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "roc.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


M, N, K, Q = 10, 14, 3, 0.5

# (1) Regenerate the synthetic matrix from the spec.
rng = np.random.default_rng(20261231)
mc = [0] * 4 + [1] * 3 + [2] * 3
pc = [0] * 5 + [1] * 4 + [2] * 5
A = np.zeros((M, N), dtype=int)
for i in range(M):
    for j in range(N):
        p = 0.88 if mc[i] == pc[j] else 0.04
        A[i, j] = 1 if rng.random() < p else 0
rp = rng.permutation(M)
cp = rng.permutation(N)
B = A[rp][:, cp]
planted_ma = [mc[old] for old in rp]
planted_pa = [pc[old] for old in cp]
N1 = int(B.sum())


def metrics(ma, pa):
    ee = sum(int(B[i, j]) for i in range(M) for j in range(N)
             if ma[i] != pa[j])
    vd = sum(int(1 - B[i, j]) for i in range(M) for j in range(N)
             if ma[i] == pa[j])
    inside = N1 - ee
    area = inside + vd
    tau = (N1 - ee) / (N1 + vd)
    eta1 = inside / area
    eta2 = 1 - ee / (M * N - area)
    return [ee, vd, ee + vd, inside, area, tau, eta1, eta2,
            Q * eta1 + (1 - Q) * eta2]


planted_met = metrics(planted_ma, planted_pa)
check(planted_met[0] == 3 and planted_met[1] == 3,
      f"planted EE/voids {planted_met[:2]} != [3, 3]")

# (2) ROC by lexicographic tuple keys; cuts by counting.
def roc(mat, cols0):
    m, n = mat.shape
    rows = list(range(m))
    cols = list(cols0)
    passes = 0
    while True:
        passes += 1
        new_rows = sorted(
            rows,
            key=lambda i: (tuple(mat[i, c] for c in cols), -i),
            reverse=True)
        new_cols = sorted(
            cols,
            key=lambda j: (tuple(mat[r, j] for r in new_rows), -j),
            reverse=True)
        done = (new_rows == rows and new_cols == cols)
        rows, cols = new_rows, new_cols
        if done:
            return passes, rows, cols


def roc_run(cols0):
    passes, rows, cols = roc(B, cols0)
    R = B[rows][:, cols]
    best = None
    for r1, r2, c1, c2 in itertools.product(
            range(1, M - 1), range(2, M),
            range(1, N - 1), range(2, N)):
        if r2 <= r1 or c2 <= c1:
            continue
        rb = [0, r1, r2, M]
        cb = [0, c1, c2, N]
        ee = vd = 0
        for a in range(M):
            ka = 0 if a < r1 else (1 if a < r2 else 2)
            for b in range(N):
                kb = 0 if b < c1 else (1 if b < c2 else 2)
                if ka == kb and R[a, b] == 0:
                    vd += 1
                elif ka != kb and R[a, b] == 1:
                    ee += 1
        if best is None or ee + vd < best[0]:
            best = (ee + vd, r1, r2, c1, c2)
    _, r1, r2, c1, c2 = best
    ma = [0] * M
    pa = [0] * N
    for a, i in enumerate(rows):
        ma[i] = 0 if a < r1 else (1 if a < r2 else 2)
    for b, j in enumerate(cols):
        pa[j] = 0 if b < c1 else (1 if b < c2 else 2)
    return passes, rows, cols, R, (r1, r2, c1, c2), ma, pa


roc_main = roc_run(list(range(N)))
roc_rev = roc_run(list(range(N - 1, -1, -1)))

# Hand case (5): literal hand-derived expectations.
Bh = np.array([[0, 1, 0, 1, 1],
               [1, 0, 1, 0, 0],
               [0, 1, 1, 0, 0],
               [1, 0, 0, 1, 1]])
h_passes, h_rows, h_cols = roc(Bh, list(range(5)))
check(h_passes == 2, f"hand passes {h_passes} != 2")
check([r + 1 for r in h_rows] == [2, 4, 3, 1],
      f"hand row order {[r + 1 for r in h_rows]} != [2 4 3 1]")
check([c + 1 for c in h_cols] == [1, 3, 4, 5, 2],
      f"hand col order {[c + 1 for c in h_cols]} != [1 3 4 5 2]")
h_rw = [sum(int(Bh[h_rows[a], h_cols[b]]) * 2 ** (4 - b)
            for b in range(5)) for a in range(4)]
h_cw = [sum(int(Bh[h_rows[a], h_cols[b]]) * 2 ** (3 - a)
            for a in range(4)) for b in range(5)]
check(h_rw == [24, 22, 9, 7], f"hand row weights {h_rw}")
check(h_cw == [12, 10, 5, 5, 3], f"hand col weights {h_cw}")

# (3) SLC: similarities, Kruskal merge list (printed),
# partition by agglomerative merging and by scipy linkage.
S = np.zeros((M, M))
for i in range(M):
    for j in range(M):
        a = int(((B[i] == 1) & (B[j] == 1)).sum())
        b = int(((B[i] == 1) & (B[j] == 0)).sum())
        c = int(((B[i] == 0) & (B[j] == 1)).sum())
        S[i, j] = a / (a + b + c) if a + b + c else 0.0

pairs = sorted(((S[i, j], i, j)
                for i in range(M) for j in range(i + 1, M)),
               key=lambda t: (-t[0], t[1], t[2]))
parent = list(range(M))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


merges = []
ncomp = M
for s, i, j in pairs:
    if ncomp <= K:
        break
    if find(i) != find(j):
        parent[find(i)] = find(j)
        ncomp -= 1
        merges.append((i, j, s))
check(len(merges) == M - K, f"{len(merges)} merges != {M - K}")

# Agglomerative single linkage, independent of Kruskal.
clusters = [[i] for i in range(M)]
while len(clusters) > K:
    cand = []
    for x in range(len(clusters)):
        for y in range(x + 1, len(clusters)):
            s = max(S[i, j] for i in clusters[x]
                    for j in clusters[y])
            cand.append((s, min(clusters[x]), min(clusters[y]),
                         x, y))
    cand.sort(key=lambda t: (-t[0], t[1], t[2]))
    _, _, _, x, y = cand[0]
    clusters[x] = clusters[x] + clusters[y]
    del clusters[y]
agg_partition = sorted(sorted(c) for c in clusters)

# scipy single linkage on distance 1 - S.
Z = linkage(squareform(1.0 - S, checks=False), method="single")
lab = fcluster(Z, t=K, criterion="maxclust")
scipy_partition = sorted(
    sorted(i for i in range(M) if lab[i] == k)
    for k in sorted(set(lab)))

kruskal_partition = sorted(
    sorted(i for i in range(M) if find(i) == r)
    for r in sorted(set(find(i) for i in range(M))))
check(agg_partition == kruskal_partition,
      f"agglomerative {agg_partition} != Kruskal "
      f"{kruskal_partition}")
check(scipy_partition == kruskal_partition,
      f"scipy linkage {scipy_partition} != Kruskal "
      f"{kruskal_partition}")

slc_ma = [0] * M
for k, cell in enumerate(kruskal_partition):
    for i in cell:
        slc_ma[i] = k
slc_pa = []
for j in range(N):
    cnt = [sum(int(B[i, j]) for i in range(M) if slc_ma[i] == k)
           for k in range(K)]
    slc_pa.append(int(np.argmax(cnt)))

# (4) Exact optimum by MILP.
nx, ny, nz = M * K, N * K, M * N * K
nv = nx + ny + nz
cvec = np.zeros(nv)
for i in range(M):
    for j in range(N):
        for k in range(K):
            cvec[nx + ny + (i * N + j) * K + k] = 1 - 2 * B[i, j]
rows_c, lb, ub = [], [], []


def add(coefs, lo, hi):
    r = np.zeros(nv)
    for idx, v in coefs:
        r[idx] += v
    rows_c.append(r)
    lb.append(lo)
    ub.append(hi)


for i in range(M):
    add([(i * K + k, 1) for k in range(K)], 1, 1)
for j in range(N):
    add([(nx + j * K + k, 1) for k in range(K)], 1, 1)
for k in range(K):
    add([(i * K + k, 1) for i in range(M)], 1, M)
    add([(nx + j * K + k, 1) for j in range(N)], 1, N)
for i in range(M):
    for j in range(N):
        for k in range(K):
            z = nx + ny + (i * N + j) * K + k
            add([(z, 1), (i * K + k, -1)], -np.inf, 0)
            add([(z, 1), (nx + j * K + k, -1)], -np.inf, 0)
            add([(z, 1), (i * K + k, -1),
                 (nx + j * K + k, -1)], -1, np.inf)
res = milp(cvec, integrality=np.ones(nv), bounds=Bounds(0, 1),
           constraints=LinearConstraint(
               sparse.csr_matrix(np.array(rows_c)), lb, ub))
check(res.status == 0, f"MILP status {res.status}: {res.message}")
opt_misfit = int(round(N1 + res.fun))
roc_met = metrics(roc_main[5], roc_main[6])
rev_met = metrics(roc_rev[5], roc_rev[6])
slc_met = metrics(slc_ma, slc_pa)
check(slc_met[2] == opt_misfit,
      f"SLC misfit {slc_met[2]} != optimum {opt_misfit}")
check(rev_met[2] == opt_misfit,
      f"reversed ROC misfit {rev_met[2]} != optimum {opt_misfit}")
check(roc_met[2] > opt_misfit,
      f"ROC main misfit {roc_met[2]} not above optimum "
      f"{opt_misfit}")
check(planted_met[2] == opt_misfit,
      f"planted misfit {planted_met[2]} != optimum {opt_misfit}")

# Build the full expected printed stream.
expected = [M, N, K, Q]
expected += [int(B[i, j]) for i in range(M) for j in range(N)]
expected += [int(B[i].sum()) for i in range(M)]
expected += [int(B[:, j].sum()) for j in range(N)]
expected += [N1]
expected += [int(Bh[i, j]) for i in range(4) for j in range(5)]
expected += [h_passes]
expected += [r + 1 for r in h_rows]
expected += [c + 1 for c in h_cols]
expected += h_rw + h_cw
expected += [int(Bh[h_rows[a], h_cols[b]])
             for a in range(4) for b in range(5)]


def roc_block(run, met, full):
    passes, rows, cols, R, cuts, ma, pa = run
    out = [passes] + [r + 1 for r in rows] + [c + 1 for c in cols]
    if full:
        out += [int(R[a, b]) for a in range(M) for b in range(N)]
    out += list(cuts)
    out += [x + 1 for x in ma] + [x + 1 for x in pa]
    out += met
    if full:
        out += [ma.count(k) for k in range(K)]
        out += [pa.count(k) for k in range(K)]
    return out


expected += roc_block(roc_main, roc_met, full=True)
expected += [float(S[i, j]) for i in range(M) for j in range(M)]
for i, j, s in merges:
    expected += [i + 1, j + 1, float(s)]
expected += [x + 1 for x in slc_ma] + [x + 1 for x in slc_pa]
expected += slc_met
expected += [slc_ma.count(k) for k in range(K)]
expected += [slc_pa.count(k) for k in range(K)]
expected += roc_block(roc_rev, rev_met, full=False)
expected += [0.25 * roc_met[6] + 0.75 * roc_met[7],
             0.75 * roc_met[6] + 0.25 * roc_met[7],
             0.25 * slc_met[6] + 0.75 * slc_met[7],
             0.75 * slc_met[6] + 0.25 * slc_met[7]]
check(len(expected) == 662,
      f"expected stream length {len(expected)} != 662")

# Run the .m twice; compare every printed number.
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(abs(got - want) <= 1e-9 * max(1.0, abs(want)),
          f"printed[{idx}] {got} != {want}")

# (6) Structural identities on the printed values.
# Offsets: params 0..3, B 4..143, sums 144..168, hand
# 169..227, ROC 228..435, SLC 436..595, reversed ROC
# 596..657, q-sensitivity 658..661.
def printed_metrics(base):
    return v[base:base + 9]


for name, base in [("ROC", 228 + 193), ("SLC", 436 + 145),
                   ("ROC-rev", 596 + 53)]:
    ee, vd, misfit, inside, area, tau, eta1, eta2, eta = \
        printed_metrics(base)
    check(abs(ee + inside - N1) < 1e-9,
          f"{name}: EE + inside != N1")
    check(abs(vd + inside - area) < 1e-9,
          f"{name}: voids + inside != area")
    check(abs(misfit - (ee + vd)) < 1e-9,
          f"{name}: misfit != EE + voids")
    check(abs(tau - (N1 - ee) / (N1 + vd)) < 1e-9,
          f"{name}: tau identity")
    check(abs(eta1 - inside / area) < 1e-9,
          f"{name}: eta1 identity")
    check(abs(eta2 - (1 - ee / (M * N - area))) < 1e-9,
          f"{name}: eta2 identity")
    check(abs(eta - (Q * eta1 + (1 - Q) * eta2)) < 1e-9,
          f"{name}: eta identity")

for name, ma_base, cnt_base in [("ROC", 228 + 169, 228 + 202),
                                ("SLC", 436 + 121, 436 + 154)]:
    ma_p = [int(x) for x in v[ma_base:ma_base + M]]
    pa_p = [int(x) for x in v[ma_base + M:ma_base + M + N]]
    mc_p = [int(x) for x in v[cnt_base:cnt_base + K]]
    pc_p = [int(x) for x in v[cnt_base + K:cnt_base + 2 * K]]
    check(sorted(set(ma_p)) == [1, 2, 3],
          f"{name}: machine cells not 1..3 nonempty")
    check(sorted(set(pa_p)) == [1, 2, 3],
          f"{name}: part cells not 1..3 nonempty")
    check(mc_p == [ma_p.count(k) for k in (1, 2, 3)],
          f"{name}: printed machine counts")
    check(pc_p == [pa_p.count(k) for k in (1, 2, 3)],
          f"{name}: printed part counts")

s_printed = np.array(v[436:436 + M * M]).reshape(M, M)
check(np.allclose(s_printed, s_printed.T, atol=1e-9),
      "printed similarity not symmetric")
check(np.allclose(np.diag(s_printed), 1.0, atol=1e-9),
      "printed similarity diagonal != 1")
merge_sims = [v[436 + 100 + 3 * t + 2] for t in range(M - K)]
check(all(merge_sims[t] >= merge_sims[t + 1] - 1e-12
          for t in range(len(merge_sims) - 1)),
      "merge similarities not nonincreasing")
slc_ma_p = [int(x) for x in v[436 + 121:436 + 121 + M]]
slc_pa_p = [int(x) for x in v[436 + 131:436 + 131 + N]]
for j in range(N):
    cnt = [sum(int(B[i, j]) for i in range(M)
               if slc_ma_p[i] == k) for k in (1, 2, 3)]
    check(cnt[slc_pa_p[j] - 1] == max(cnt),
          f"part {j + 1} not in a max-count cell")

print(f"ROC: 10 machines x 14 parts, N1={N1}, K=3; "
      f"ROC main passes={roc_main[0]} EE={roc_met[0]} "
      f"voids={roc_met[1]} misfit={roc_met[2]} "
      f"tau={roc_met[5]:.4f} eta={roc_met[8]:.4f}; "
      f"SLC EE={slc_met[0]} voids={slc_met[1]} "
      f"misfit={slc_met[2]} tau={slc_met[5]:.4f} "
      f"eta={slc_met[8]:.4f}; "
      f"ROC reversed-start misfit={rev_met[2]} "
      f"tau={rev_met[5]:.4f}; "
      f"exact optimum misfit={opt_misfit} (MILP/HiGHS); "
      f"planted misfit={planted_met[2]}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
