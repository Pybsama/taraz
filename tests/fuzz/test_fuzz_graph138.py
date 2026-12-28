import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 138 guard: seeded differential fuzz of shortestpath vs SciPy.

Witness: scipy.sparse.csgraph (dijkstra / bellman_ford) on explicit-zero
CSR, plus independent path/pred validation (ties may differ from SciPy;
distances must not, and the returned path must be a real arc chain whose
weights sum to dist[t]).

Defect classes found by this fuzz before the fix (all in
ext_phase255_shortestpath.py):
 1. Relaxation used `d + w < dist[j] - 1e-12`: improvements below 1e-12
    were swallowed, so tiny-weight graphs returned wrong distances
    (e.g. dist 9e-13 instead of 5e-13 below).
 2. Same epsilon in the Bellman-Ford cycle check: reachable negative
    cycles with |total| < 1e-12 went undetected and finite distances
    were returned where SciPy/MathWorks have no shortest path.
 3. A -Inf entry was silently treated as "no arc" (only +Inf means
    that), fabricating Inf distances; now an error like NaN.
"""
import math

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import bellman_ford, dijkstra

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def expect_error(src):
    try:
        run_source(src)
    except EvalError:
        return
    raise AssertionError(f"expected EvalError: {src}")


# --- Regression cases, one per fixed class -------------------------------
# 1. Sub-1e-12 improvement must win: 1->2->3 costs 5e-13, direct 9e-13.
e = env("[dist, path] = shortestpath("
        "[0 5e-13 9e-13; inf 0 0; inf inf 0], 1, 3);")
assert e["dist"].tolist() == [[0.0, 5e-13, 5e-13]]
assert e["path"].tolist() == [[1.0, 2.0, 3.0]]
# 1b. Same through forced Dijkstra.
e = env("[dist, path] = shortestpath("
        "[0 5e-13 9e-13; inf 0 0; inf inf 0], 1, 3, 'dijkstra');")
assert e["dist"].tolist() == [[0.0, 5e-13, 5e-13]]
# 2. Reachable negative cycle of total -5e-13 is still a negative cycle.
expect_error("shortestpath([0 -5e-13; 0 0], 1, 2);")
expect_error("shortestpath([-5e-13], 1, 1);")  # negative self-loop
# 2b. ...but an unreachable one is not an error (SciPy agrees).
e = env("[dist, path] = shortestpath("
        "[0 1 inf inf; inf 0 inf inf; inf inf 0 -5e-13; inf inf 0 0], 1, 2);")
assert e["dist"].tolist()[0][:2] == [0.0, 1.0]
assert math.isinf(e["dist"].tolist()[0][2])
# 3. -Inf weight is an error, never a silent missing arc.
expect_error("shortestpath([0 -inf; inf 0], 1, 2);")
# Boundary shapes the fuzz also covers, pinned explicitly.
e = env("[dist, path, pred] = shortestpath([0 1; 1 0], 1, 1);")
assert e["dist"].tolist() == [[0.0, 1.0]] and e["path"].tolist() == [[1.0]]
e = env("[dist, path] = shortestpath([0], 1, 1);")
assert e["dist"].tolist() == [[0.0]] and e["path"].tolist() == [[1.0]]


# --- Seeded differential fuzz --------------------------------------------
def lit(W):
    rows = []
    for r in W:
        rows.append(" ".join(
            "inf" if math.isinf(x) else repr(float(x)) for x in r))
    return "[" + "; ".join(rows) + "]"


def reference(W, s):
    n = len(W)
    data, row, col = [], [], []
    for i in range(n):
        for j in range(n):
            if math.isfinite(W[i][j]) and not (i == j and W[i][j] == 0):
                data.append(W[i][j]); row.append(i); col.append(j)
    g = csr_matrix((data, (row, col)), shape=(n, n))
    if any(w < 0 for w in data):
        try:
            return bellman_ford(g, indices=s), False
        except Exception:
            return None, True
    return dijkstra(g, indices=s), False


def check(W, s, t, method, tol):
    n = len(W)
    ref, neg_cycle = reference(W, s)
    src = (f"[dist, path, pred, info] = shortestpath({lit(W)}, {s + 1}, "
           f"{t + 1}" + (f", '{method}'" if method else "")
           + "); reach = info.reachable;")
    try:
        e = env(src)
    except EvalError:
        assert neg_cycle, f"unexpected error: {src}"
        return
    assert not neg_cycle, f"negative cycle missed: {src}"
    dist = e["dist"].reshape(-1).astype(float)
    pred = e["pred"].reshape(-1).astype(float)
    path = [int(x) - 1 for x in e["path"].reshape(-1)]
    for j in range(n):
        assert math.isinf(ref[j]) == math.isinf(dist[j]), (src, j, dist, ref)
        if math.isfinite(ref[j]):
            assert abs(dist[j] - ref[j]) <= tol + tol * abs(ref[j]), \
                (src, j, dist, ref)
        if j == s or math.isinf(dist[j]):
            assert pred[j] == 0, (src, j, pred)
        else:
            p = int(pred[j]) - 1
            assert 0 <= p < n and math.isfinite(W[p][j])
            assert abs(dist[p] + W[p][j] - dist[j]) <= \
                1e-9 + 1e-9 * abs(dist[j]), (src, j, pred, dist)
    if math.isinf(dist[t]):
        assert path == [], (src, path)
    else:
        assert path[0] == s and path[-1] == t
        assert len(set(path)) == len(path), (src, path)
        total = sum(W[a][b] for a, b in zip(path, path[1:]))
        assert all(math.isfinite(W[a][b])
                   for a, b in zip(path, path[1:])), (src, path)
        assert abs(total - dist[t]) <= 1e-9 + 1e-9 * abs(dist[t]), \
            (src, path, total, dist[t])
    assert int(e["reach"].reshape(-1)[0]) == \
        int(np.count_nonzero(np.isfinite(ref))), src


def gen(rng, regime):
    n = int(rng.integers(1, 13))
    density = rng.choice([0.15, 0.3, 0.5, 0.8, 1.0])
    W = [[math.inf] * n for _ in range(n)]
    for i in range(n):
        W[i][i] = 0.0
        for j in range(n):
            if i != j and rng.random() < density:
                if regime == "int":
                    w = float(rng.integers(0, 20))
                elif regime == "float":
                    w = round(float(rng.random() * 10), 6)
                elif regime == "zero":
                    w = float(rng.choice([0, 0, 0, 1, 2]))
                elif regime == "tiny":
                    w = float(rng.choice(
                        [0, 1e-13, 5e-13, 9e-13, 2e-12, 1e-9, 1.0]))
                elif regime == "neg":
                    w = float(rng.integers(-5, 15))
                elif regime == "negfloat":
                    w = round(float(rng.random() * 12 - 4), 6)
                else:  # negtiny
                    w = float(rng.choice(
                        [-5e-13, -1e-13, 0, 1e-13, 1.0, -1.0]))
                W[i][j] = w
    if rng.random() < 0.25:  # undirected
        for i in range(n):
            for j in range(i + 1, n):
                W[i][j] = W[j][i] = min(W[i][j], W[j][i])
    if rng.random() < 0.2 and n > 1:  # self-loop, sometimes negative
        i = int(rng.integers(0, n))
        W[i][i] = float(rng.choice([-3, -1, 0.5, 4]))
    if rng.random() < 0.15 and n > 2:  # disconnected tail
        cut = int(rng.integers(1, n))
        for i in range(cut):
            for j in range(cut, n):
                W[i][j] = math.inf
    s = int(rng.integers(0, n))
    t = int(rng.integers(0, n))
    has_neg = any(math.isfinite(W[i][j]) and W[i][j] < 0
                  for i in range(n) for j in range(n))
    method = None
    r = rng.random()
    if r < 0.2:
        method = "bellman"
    elif r < 0.4 and not has_neg:
        method = "dijkstra"
    return W, s, t, method, 1e-12 if "tiny" in regime else 1e-9


cases = 0
for seed in (138001, 138002):
    rng = np.random.default_rng(seed)
    for regime in ("int", "float", "zero", "tiny",
                   "neg", "negfloat", "negtiny"):
        for _ in range(60):
            check(*gen(rng, regime))
            cases += 1

print(f"test_fuzz_graph138: OK ({cases} fuzz cases, 2 seeds, 0 mismatches)")
