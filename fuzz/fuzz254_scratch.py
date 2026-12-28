#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 254 Lane 2 scratch: GRAPH family differential fuzz.

References: scipy.sparse.csgraph (dijkstra/bellman_ford/floyd_warshall/
connected_components/minimum_spanning_tree/maximum_flow), brute-force
enumeration (paths, bridges, articulation, betweenness by definition,
dag longest path), numpy eigensolvers (eigenvector/hits/katz/pagerank
linear system), and the documented MathWorks graph contract for forms
that Taraz's adjacency-matrix family should mirror (distances/degree/
neighbors/bfsearch/dfsearch/... existence, self-loop degree = 2,
negative MST weights, centrality 'hubs'/'authorities').

Taraz conventions differ per function and are respected where the
help text states them (shortestpath/floydwarshall: finite = edge,
Inf = absent; dijkstra/floyd/mst/minspantree: 0 or Inf = absent;
centrality/conncomp: A > 0 edge).  Cross-function inconsistency and
MATLAB-contract gaps are counted in their own sections.
"""
import itertools
import sys
from collections import Counter, defaultdict, deque

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import (bellman_ford, connected_components,
                                  dijkstra as sp_dijkstra,
                                  floyd_warshall, maximum_flow,
                                  minimum_spanning_tree)

import mr

SEEDS = [254254, 2718, 42]
stats = defaultdict(lambda: [0, 0])
examples = defaultdict(list)


class It:
    def __init__(self, nout):
        self._nout_stack = [nout]


def call(name, args, nout=1):
    return mr.BUILTINS[name](It(nout), list(args))


def sc(x):
    return np.array([[float(x)]])


def record(section, ok, detail=""):
    stats[section][0] += 1
    if not ok:
        stats[section][1] += 1
        if len(examples[section]) < 3:
            examples[section].append(detail)


def close(a, b, tol=1e-9):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.shape != b.shape:
        return False
    return bool(np.all((np.isinf(a) & np.isinf(b) & (np.sign(a) == np.sign(b)))
                       | (np.abs(a - b) <= tol * np.maximum(1, np.abs(b)))))


def csr_from(W, edge):
    """Explicit CSR from boolean edge mask + weights (keeps 0 edges)."""
    ii, jj = np.nonzero(edge)
    return csr_matrix((W[ii, jj], (ii, jj)), shape=W.shape)


def rand_digraph(rng, n, p, wlo=1, whi=9, integer=True):
    mask = rng.random((n, n)) < p
    np.fill_diagonal(mask, False)
    if integer:
        w = rng.integers(wlo, whi + 1, size=(n, n)).astype(float)
    else:
        w = rng.uniform(wlo, whi, size=(n, n))
    return mask, w


def path_ok(W, edge, path, s, t, dist_t):
    path = [int(x) - 1 for x in np.asarray(path, dtype=float).ravel()]
    if not np.isfinite(dist_t):
        return path == []
    if not path or path[0] != s or path[-1] != t:
        return False
    if len(set(path)) != len(path):
        return False
    tot = 0.0
    for u, v in zip(path, path[1:]):
        if not edge[u, v]:
            return False
        tot += W[u, v]
    return abs(tot - dist_t) <= 1e-9 * max(1, abs(dist_t))


# ---------------------------------------------------------------- sections
def sec_shortestpath(rng):
    for _ in range(120):
        n = int(rng.integers(2, 11))
        kind = rng.integers(0, 4)
        mask, w = rand_digraph(rng, n, rng.uniform(0.15, 0.7))
        if kind == 1:      # zero-weight edges
            w = np.where(rng.random((n, n)) < 0.3, 0.0, w)
        elif kind == 2:    # negative edges, no negative cycle (potentials)
            pot = rng.integers(-5, 6, size=n).astype(float)
            w = w + pot[:, None] - pot[None, :]
        elif kind == 3:    # tiny weights
            w = w * 1e-13
        W = np.where(mask, w, np.inf)
        np.fill_diagonal(W, 0.0)
        s, t = int(rng.integers(n)), int(rng.integers(n))
        ref = sp_dijkstra(csr_from(W, mask), indices=s) if kind != 2 \
            else bellman_ford(csr_from(W, mask), indices=s)
        try:
            dist, path, pred, info = call(
                "shortestpath", [W, sc(s + 1), sc(t + 1)], 4)
            ok = close(dist, ref.reshape(1, -1), 1e-9) and \
                path_ok(W, mask, path, s, t, ref[t])
            # pred validity: pred[v] is a real predecessor on a shortest arc
            pv = np.asarray(pred, dtype=float).ravel()
            for v in range(n):
                if v == s or not np.isfinite(ref[v]):
                    ok = ok and pv[v] == 0
                else:
                    u = int(pv[v]) - 1
                    ok = ok and 0 <= u < n and mask[u, v] and \
                        abs(ref[u] + W[u, v] - ref[v]) < 1e-8
            record("shortestpath", ok,
                   f"n={n} kind={kind} s={s} t={t} dist={dist} ref={ref}")
        except Exception as e:
            record("shortestpath", False, f"n={n} kind={kind} ERR {e}")
    # negative cycle reachable -> error; unreachable -> fine
    for _ in range(30):
        n = int(rng.integers(3, 8))
        W = np.full((n, n), np.inf)
        np.fill_diagonal(W, 0.0)
        W[0, 1] = 1.0
        W[1, 2] = -3.0
        W[2, 1] = 1.0
        try:
            call("shortestpath", [W, sc(1), sc(2)], 2)
            record("shortestpath-negcycle", False, "no error")
        except Exception:
            record("shortestpath-negcycle", True)
    # dijkstra core (0/Inf = absent)
    for _ in range(80):
        n = int(rng.integers(2, 11))
        mask, w = rand_digraph(rng, n, rng.uniform(0.15, 0.7))
        W = np.where(mask, w, 0.0)
        s, t = int(rng.integers(n)), int(rng.integers(n))
        ref = sp_dijkstra(csr_from(W, mask), indices=s)
        try:
            dist, path, pred = call("dijkstra", [W, sc(s + 1), sc(t + 1)], 3)
            record("dijkstra-core",
                   close(dist, ref.reshape(1, -1)) and
                   path_ok(W, mask, path, s, t, ref[t]),
                   f"dist={dist} ref={ref}")
        except Exception as e:
            record("dijkstra-core", False, f"ERR {e}")


def sec_floyd(rng):
    for name, zero_absent in (("floyd", True), ("floydwarshall", False)):
        for _ in range(80):
            n = int(rng.integers(2, 10))
            mask, w = rand_digraph(rng, n, rng.uniform(0.2, 0.8))
            if rng.random() < 0.5:  # negative, no neg cycle
                pot = rng.integers(-5, 6, size=n).astype(float)
                w = w + pot[:, None] - pot[None, :]
            if zero_absent:
                w = np.where(w == 0, 1.0, w)
                W = np.where(mask, w, 0.0)
            else:
                W = np.where(mask, w, np.inf)
            np.fill_diagonal(W, 0.0)
            ref = floyd_warshall(csr_from(np.where(mask, w, 0), mask))
            try:
                out = call(name, [W], 3 if name == "floydwarshall" else 2)
                D, nxt = out[0], out[1]
                ok = close(D, ref)
                # nxt validity: following nxt reaches j with cost D[i,j]
                nxt = np.asarray(nxt, dtype=float)
                for i in range(n):
                    for j in range(n):
                        if i == j or not np.isfinite(ref[i, j]):
                            continue
                        cur, tot, steps = i, 0.0, 0
                        while cur != j and steps <= n:
                            hop = int(nxt[cur, j]) - 1
                            if hop < 0 or not mask[cur, hop]:
                                ok = False
                                break
                            tot += w[cur, hop]
                            cur = hop
                            steps += 1
                        ok = ok and cur == j and \
                            abs(tot - ref[i, j]) < 1e-8
                record(name, ok, f"D={D} ref={ref}")
            except Exception as e:
                record(name, False, f"ERR {e}")
    # negative self-loop is a negative cycle in both conventions
    for name, W in (("floyd", np.array([[-2.0, 1], [1, 0]])),
                    ("floydwarshall", np.array([[-2.0, 1], [np.inf, 0]]))):
        try:
            call(name, [W], 2)
            record("floyd-neg-selfloop", False, f"{name} no error")
        except Exception:
            record("floyd-neg-selfloop", True)


def sec_conncomp(rng):
    for _ in range(100):
        n = int(rng.integers(1, 13))
        mask, w = rand_digraph(rng, n, rng.uniform(0.05, 0.6))
        if rng.random() < 0.3:  # self-loops
            d = rng.random(n) < 0.5
            mask[np.arange(n), np.arange(n)] |= d
        A = np.where(mask, w, 0.0)
        for typ, directed in (("weak", False), ("strong", True)):
            ncomp, labels = connected_components(
                csr_from(A, mask), directed=directed,
                connection="strong" if directed else "weak")
            try:
                bins, sizes = call("conncomp", [A, "Type", typ], 2)
                bins = np.asarray(bins, dtype=float).ravel()
                same = all((bins[i] == bins[j]) == (labels[i] == labels[j])
                           for i in range(n) for j in range(n))
                ok = same and sorted(np.asarray(sizes).ravel().tolist()) == \
                    sorted(Counter(labels.tolist()).values())
                record(f"conncomp-{typ}", ok, f"bins={bins} ref={labels}")
            except Exception as e:
                record(f"conncomp-{typ}", False, f"ERR {e}")


def mst_ref_total(n, edges):
    """edges: list (u,v,w) undirected. Returns (total, ncomp) via scipy."""
    if edges:
        ii = [e[0] for e in edges] + [e[1] for e in edges]
        jj = [e[1] for e in edges] + [e[0] for e in edges]
        ww = [e[2] for e in edges] * 2
        T = minimum_spanning_tree(csr_matrix((ww, (ii, jj)), shape=(n, n)))
        total = float(T.sum())
        ncomp, _ = connected_components(
            csr_matrix((np.ones(len(ii)), (ii, jj)), shape=(n, n)),
            directed=False)
    else:
        total, ncomp = 0.0, n
    return total, int(ncomp)


def sec_mst(rng):
    for _ in range(100):
        n = int(rng.integers(2, 12))
        mask = np.triu(rng.random((n, n)) < rng.uniform(0.2, 0.8), 1)
        w = rng.integers(1, 20, size=(n, n)).astype(float)
        edges = [(i, j, float(w[i, j])) for i in range(n)
                 for j in range(i + 1, n) if mask[i, j]]
        total_ref, ncomp_ref = mst_ref_total(n, edges)
        # minspantree / mst: 0 = absent
        A = np.zeros((n, n))
        for i, j, wt in edges:
            A[i, j] = A[j, i] = wt
        for name in ("minspantree", "mst"):
            try:
                T, total = call(name, [A], 2)
                T = np.asarray(T, dtype=float)
                ok = abs(float(np.asarray(total).ravel()[0]) - total_ref) < 1e-9 \
                    and abs(T.sum() / 2 - total_ref) < 1e-9
                record(name, ok, f"total={total} ref={total_ref}")
            except Exception as e:
                record(name, False, f"ERR {e}")
        # mstkruskal / boruvka: finite = edge, Inf absent
        W = np.full((n, n), np.inf)
        np.fill_diagonal(W, 0.0)
        for i, j, wt in edges:
            W[i, j] = W[j, i] = wt
        for name in ("mstkruskal", "boruvka"):
            try:
                T, total = call(name, [W], 2)
                record(name, abs(float(np.asarray(total).ravel()[0])
                                 - total_ref) < 1e-9,
                       f"total={total} ref={total_ref}")
            except Exception as e:
                record(name, False, f"ERR {e}")
        # maxspantree vs brute/scipy on negated weights
        neg_total, _ = mst_ref_total(n, [(i, j, -wt) for i, j, wt in edges])
        try:
            T, total = call("maxspantree", [W], 2)
            record("maxspantree",
                   abs(float(np.asarray(total).ravel()[0]) + neg_total) < 1e-9,
                   f"total={total} ref={-neg_total}")
        except Exception as e:
            record("maxspantree", False, f"ERR {e}")
        # secondmst vs brute force spanning trees (small n only)
        if n <= 8 and ncomp_ref == 1 and len(edges) >= n:
            trees = []
            for combo in itertools.combinations(edges, n - 1):
                parent = list(range(n))

                def find(x):
                    while parent[x] != x:
                        parent[x] = parent[parent[x]]
                        x = parent[x]
                    return x
                okk = True
                for u, v, wt in combo:
                    if find(u) == find(v):
                        okk = False
                        break
                    parent[find(u)] = find(v)
                if okk:
                    trees.append((sum(c[2] for c in combo),
                                  frozenset((c[0], c[1]) for c in combo)))
            trees.sort()
            if len(trees) >= 2:
                # second-best = cheapest tree with different edge set
                ref2 = next(tot for tot, es in trees if es != trees[0][1])
                try:
                    T, total = call("secondmst", [W], 2)
                    record("secondmst",
                           abs(float(np.asarray(total).ravel()[0])
                               - ref2) < 1e-9,
                           f"total={total} ref={ref2}")
                except Exception as e:
                    record("secondmst", False, f"ERR {e}")
    # zero-weight and negative-weight edges: MATLAB graph weights may be
    # zero/negative; scipy MST handles both.  Family consistency probe.
    Wz = np.array([[0.0, 0.0, 5.0], [0.0, 0.0, 1.0], [5.0, 1.0, 0.0]])
    # edges 1-2 (0), 2-3 (1), 1-3 (5): MST total 1 if zero edge exists
    for name in ("minspantree", "mst", "mstkruskal", "boruvka"):
        try:
            T, total = call(name, [Wz], 2)
            record("mst-zero-edge",
                   abs(float(np.asarray(total).ravel()[0]) - 1.0) < 1e-9,
                   f"{name} total={total} expected 1 (zero edge 1-2)")
        except Exception as e:
            record("mst-zero-edge", False, f"{name} ERR {e}")
    Wn = np.array([[0.0, -4.0, 5.0], [-4.0, 0.0, 1.0], [5.0, 1.0, 0.0]])
    for name in ("minspantree", "mst", "mstkruskal", "boruvka",
                 "maxspantree"):
        try:
            T, total = call(name, [Wn], 2)
            exp = 6.0 if name == "maxspantree" else -3.0
            record("mst-negative-edge",
                   abs(float(np.asarray(total).ravel()[0]) - exp) < 1e-9,
                   f"{name} total={total} expected {exp}")
        except Exception as e:
            record("mst-negative-edge", False, f"{name} ERR {e}")


def sec_toposort_dag(rng):
    for _ in range(80):
        n = int(rng.integers(2, 12))
        perm = rng.permutation(n)
        mask = np.zeros((n, n), dtype=bool)
        for a in range(n):
            for b in range(a + 1, n):
                if rng.random() < 0.35:
                    mask[perm[a], perm[b]] = True
        A = mask.astype(float)
        try:
            order, levels = call("toposort", [A], 2)
            order = [int(x) - 1 for x in np.asarray(order).ravel()]
            pos = {v: i for i, v in enumerate(order)}
            ok = sorted(order) == list(range(n)) and all(
                pos[i] < pos[j] for i in range(n) for j in range(n)
                if mask[i, j])
            # levels: longest path (nodes) ending at each, in order seq
            lev = [1] * n
            for v in order:
                for u in range(n):
                    if mask[u, v]:
                        lev[v] = max(lev[v], lev[u] + 1)
            ok = ok and close(levels, np.array([[lev[v] for v in order]]))
            record("toposort", ok, f"order={order}")
        except Exception as e:
            record("toposort", False, f"ERR {e}")
        # isdag + reachability on same DAG and on a cyclic variant
        try:
            tf, cyc = call("isdag", [A], 2)
            record("isdag", bool(np.asarray(tf).ravel()[0]) is True or
                   np.asarray(tf).ravel()[0] == True, f"tf={tf}")  # noqa
        except Exception as e:
            record("isdag", False, f"ERR {e}")
        try:
            R, info = call("reachability", [A], 2)
            ref = floyd_warshall(csr_from(A, mask), unweighted=True)
            record("reachability",
                   np.array_equal(np.asarray(R, dtype=bool),
                                  np.isfinite(ref)),
                   "reach mismatch")
        except Exception as e:
            record("reachability", False, f"ERR {e}")
    for _ in range(40):  # cyclic: toposort errors, isdag false + real cycle
        n = int(rng.integers(3, 9))
        mask, w = rand_digraph(rng, n, 0.4)
        cyc_nodes = list(rng.permutation(n)[:3])
        for a, b in zip(cyc_nodes, cyc_nodes[1:] + cyc_nodes[:1]):
            mask[a, b] = True
        A = mask.astype(float)
        try:
            call("toposort", [A], 1)
            record("toposort-cycle", False, "no error")
        except Exception:
            record("toposort-cycle", True)
        try:
            tf, cyc = call("isdag", [A], 2)
            cyc = [int(x) - 1 for x in np.asarray(cyc, dtype=float).ravel()]
            ok = not bool(np.asarray(tf).ravel()[0]) and len(cyc) >= 2 \
                and cyc[0] == cyc[-1] and all(
                    mask[u, v] for u, v in zip(cyc, cyc[1:]))
            record("isdag-cycle", ok, f"tf={tf} cyc={cyc}")
        except Exception as e:
            record("isdag-cycle", False, f"ERR {e}")
    # daglongestpath vs brute-force all simple paths
    for _ in range(80):
        n = int(rng.integers(2, 9))
        perm = rng.permutation(n)
        mask = np.zeros((n, n), dtype=bool)
        for a in range(n):
            for b in range(a + 1, n):
                if rng.random() < 0.45:
                    mask[perm[a], perm[b]] = True
        w = rng.integers(-4, 10, size=(n, n)).astype(float)
        W = np.where(mask, w, np.inf)
        np.fill_diagonal(W, np.inf)
        best = 0.0  # single node
        best_st = {}
        for s in range(n):
            stack = [(s, 0.0, (s,))]
            while stack:
                u, tot, path = stack.pop()
                best = max(best, tot)
                if (s, u) not in best_st or tot > best_st[(s, u)]:
                    best_st[(s, u)] = tot
                for v in range(n):
                    if mask[u, v] and v not in path:
                        stack.append((v, tot + w[u, v], path + (v,)))
        try:
            dist, path, info = call("daglongestpath", [W], 3)
            p = [int(x) - 1 for x in np.asarray(path).ravel()]
            tot = sum(w[u, v] for u, v in zip(p, p[1:]))
            record("daglongestpath",
                   abs(float(np.asarray(dist).ravel()[0]) - best) < 1e-9
                   and abs(tot - best) < 1e-9,
                   f"dist={dist} ref={best} path={p}")
        except Exception as e:
            record("daglongestpath", False, f"ERR {e}")
        s, t = int(rng.integers(n)), int(rng.integers(n))
        try:
            dist, path, info = call(
                "daglongestpath", [W, sc(s + 1), sc(t + 1)], 3)
            ok = (s, t) in best_st and abs(
                float(np.asarray(dist).ravel()[0]) - best_st[(s, t)]) < 1e-9
            record("daglongestpath-st", ok, f"s={s} t={t} dist={dist}")
        except Exception as e:
            record("daglongestpath-st", (s, t) not in best_st,
                   f"s={s} t={t} ERR {e} reachable={(s, t) in best_st}")


def betweenness_ref(adj, directed):
    """By definition: sum_{s!=v!=t} sigma_st(v)/sigma_st, MATLAB norm."""
    n = len(adj)
    cb = np.zeros(n)
    for s in range(n):
        # BFS/Dijkstra counting shortest paths (weighted)
        dist = [np.inf] * n
        sigma = [0.0] * n
        dist[s] = 0.0
        sigma[s] = 1.0
        order = sorted(range(n), key=lambda x: 0)  # placeholder
        # Dijkstra with counting, processing in dist order
        import heapq
        pq = [(0.0, s)]
        done = [False] * n
        seq = []
        while pq:
            d, u = heapq.heappop(pq)
            if done[u]:
                continue
            done[u] = True
            seq.append(u)
            for v, wt in adj[u]:
                if d + wt < dist[v] - 1e-12:
                    dist[v] = d + wt
                    sigma[v] = sigma[u]
                    heapq.heappush(pq, (dist[v], v))
                elif abs(d + wt - dist[v]) <= 1e-12 and not done[v]:
                    sigma[v] += sigma[u]
        for t in range(n):
            if t == s or not np.isfinite(dist[t]):
                continue
            # count shortest s->t paths through v via DAG of tight arcs
            for v in range(n):
                if v in (s, t):
                    continue
                # paths s->v (sigma) * paths v->t along tight arcs
                # count v->t shortest continuations by DP from t back
                pass
            # DP: ways[u] = # shortest paths u->t following tight arcs
            ways = [0.0] * n
            ways[t] = 1.0
            for u in sorted(range(n), key=lambda x: -dist[x]
                            if np.isfinite(dist[x]) else 0):
                if u == t or not np.isfinite(dist[u]):
                    continue
                for v, wt in adj[u]:
                    if abs(dist[u] + wt - dist[v]) <= 1e-12 and \
                            dist[v] <= dist[t] + 1e-12:
                        ways[u] += ways[v]
            if sigma[t] > 0:
                for v in range(n):
                    if v not in (s, t) and np.isfinite(dist[v]):
                        cb[v] += sigma[v] * ways[v] / sigma[t] \
                            if abs(dist[v]) <= dist[t] + 1e-12 else 0.0
    if n > 2:
        norm = (n - 1) * (n - 2)
        cb = cb / norm if directed else cb / norm
        # undirected: ordered pairs counted, MATLAB norm (n-1)(n-2)/2
        # over unordered pairs == ordered sum / ((n-1)(n-2))
    return cb


def sec_centrality(rng):
    for _ in range(60):
        n = int(rng.integers(3, 10))
        directed = bool(rng.random() < 0.5)
        mask, w = rand_digraph(rng, n, rng.uniform(0.25, 0.7))
        if not directed:
            mask = mask | mask.T
            w = np.maximum(w, w.T)
        A = np.where(mask, w, 0.0)
        opts = ["Directed", "true"] if directed else []
        # degree
        if directed:
            ref = mask.sum(axis=1) + mask.sum(axis=0)
        else:
            ref = mask.sum(axis=1)
        try:
            got = call("centrality", [A, "degree"] + opts, 1)
            record("centrality-degree", close(got, ref.reshape(-1, 1)),
                   f"got={np.asarray(got).ravel()} ref={ref}")
        except Exception as e:
            record("centrality-degree", False, f"ERR {e}")
        # closeness family (weighted)
        for kind, M in (("closeness", A), ("outcloseness", A),
                        ("incloseness", A.T)):
            if kind != "closeness" and not directed:
                continue
            D = sp_dijkstra(csr_from(M, M > 0))
            ref = np.zeros(n)
            for s in range(n):
                reach = [D[s, j] for j in range(n)
                         if j != s and np.isfinite(D[s, j])]
                if reach:
                    ref[s] = (len(reach) / (n - 1)) * (len(reach)
                                                       / sum(reach))
            try:
                got = call("centrality", [A, kind] + opts, 1)
                record(f"centrality-{kind}",
                       close(got, ref.reshape(-1, 1), 1e-8),
                       f"got={np.asarray(got).ravel()} ref={ref}")
            except Exception as e:
                record(f"centrality-{kind}", False, f"ERR {e}")
        # betweenness
        adj = [[(j, A[i, j]) for j in range(n) if mask[i, j]]
               for i in range(n)]
        if not directed:
            adj = [[(j, A[i, j]) for j in range(n) if mask[i, j]]
                   for i in range(n)]
        ref = betweenness_ref(adj, directed)
        try:
            got = call("centrality", [A, "betweenness"] + opts, 1)
            record("centrality-betweenness",
                   close(got, ref.reshape(-1, 1), 1e-8),
                   f"got={np.asarray(got).ravel()} ref={ref}")
        except Exception as e:
            record("centrality-betweenness", False, f"ERR {e}")
        # eigenvector (connected-ish only: dominant eig simple)
        M = A.T if directed else A
        vals, vecs = np.linalg.eig(M)
        k = int(np.argmax(vals.real))
        if abs(vals[k].imag) < 1e-10 and vals[k].real > 0 and \
                np.sum(np.abs(vals - vals[k]) < 1e-8) == 1:
            ref = np.abs(vecs[:, k].real)
            ref = ref / np.linalg.norm(ref)
            try:
                got = call("centrality", [A, "eigenvector"] + opts, 1)
                record("centrality-eigenvector",
                       close(np.abs(np.asarray(got, dtype=float)),
                             ref.reshape(-1, 1), 1e-6),
                       f"got={np.asarray(got).ravel()} ref={ref}")
            except Exception as e:
                record("centrality-eigenvector", False, f"ERR {e}")
        # pagerank vs linear solve (dangling spread evenly)
        d = 0.85
        Mm = A.copy()
        out = Mm.sum(axis=1)
        P = np.where(out[:, None] > 0,
                     Mm / np.maximum(out, 1e-300)[:, None], 1.0 / n)
        ref = np.linalg.solve(np.eye(n) - d * P.T,
                              (1 - d) / n * np.ones(n))
        try:
            got = call("centrality", [A, "pagerank"] + opts, 1)
            record("centrality-pagerank",
                   close(got, ref.reshape(-1, 1), 1e-8),
                   f"got={np.asarray(got).ravel()} ref={ref}")
        except Exception as e:
            record("centrality-pagerank", False, f"ERR {e}")
    # self-loop degree: MATLAB counts a self-loop twice
    A = np.array([[1.0, 1, 0], [1, 0, 1], [0, 1, 0]])
    for opts, label, exp in (([], "undirected", [3, 2, 1]),
                             (["Directed", "true"], "directed",
                              [4, 4, 2])):
        try:
            got = np.asarray(call("centrality", [A, "degree"] + opts, 1),
                             dtype=float).ravel()
            record("centrality-degree-selfloop",
                   close(got, exp),
                   f"{label} got={got} expected {exp}")
        except Exception as e:
            record("centrality-degree-selfloop", False, f"{label} ERR {e}")
    # MATLAB kinds 'hubs' / 'authorities'
    A = np.array([[0.0, 1, 1], [0, 0, 1], [0, 0, 0]])
    for kind in ("hubs", "authorities", "indegree", "outdegree"):
        try:
            got = call("centrality", [A, kind, "Directed", "true"], 1)
            record("centrality-hubs-authorities", True, "")
        except Exception as e:
            record("centrality-hubs-authorities", False,
                   f"{kind} ERR {e}")


def sec_hits_katz_harmonic(rng):
    for _ in range(60):
        n = int(rng.integers(3, 10))
        mask, w = rand_digraph(rng, n, rng.uniform(0.25, 0.7))
        if not mask.any():
            continue
        A = np.where(mask, w, 0.0)
        # hits vs eig of A A' / A' A
        for which, M in (("hub", A @ A.T), ("auth", A.T @ A)):
            vals, vecs = np.linalg.eig(M)
            k = int(np.argmax(vals.real))
            if np.sum(np.abs(vals - vals[k]) < 1e-8) > 1:
                continue
            ref = np.abs(vecs[:, k].real)
            ref /= np.linalg.norm(ref)
            try:
                hub, auth, info = call("hits", [A], 3)
                got = hub if which == "hub" else auth
                record("hits", close(np.abs(np.asarray(got, dtype=float)),
                                     ref.reshape(-1, 1), 1e-6),
                       f"{which} got={np.asarray(got).ravel()} ref={ref}")
            except Exception as e:
                record("hits", False, f"ERR {e}")
        # katz
        rho = float(np.max(np.abs(np.linalg.eigvals(A)))) if n else 0.0
        alpha = 0.5 / (rho + 1.0)
        ref = np.linalg.solve(np.eye(n) - alpha * A.T, np.ones(n))
        try:
            got = call("katzCentrality", [A, "Alpha", sc(alpha)], 1)
            record("katz", close(got, ref.reshape(-1, 1), 1e-8),
                   f"got={np.asarray(got).ravel()} ref={ref}")
        except Exception as e:
            record("katz", False, f"ERR {e}")
        # harmonic out/in unweighted
        for direction, M in (("out", A), ("in", A.T)):
            D = sp_dijkstra(csr_from(M, M > 0), unweighted=True)
            ref = np.array([sum(1.0 / D[s, j] for j in range(n)
                                if j != s and np.isfinite(D[s, j]))
                            / (n - 1) for s in range(n)])
            try:
                got = call("harmonicCentrality",
                           [A, "Direction", direction], 1)
                record("harmonic", close(got, ref.reshape(-1, 1), 1e-9),
                       f"{direction} got={np.asarray(got).ravel()} ref={ref}")
            except Exception as e:
                record("harmonic", False, f"ERR {e}")


def sec_maxflow(rng):
    for _ in range(100):
        n = int(rng.integers(3, 11))
        mask, w = rand_digraph(rng, n, rng.uniform(0.2, 0.7), 1, 20)
        C = np.where(mask, w, 0.0)
        s, t = rng.choice(n, size=2, replace=False)
        s, t = int(s), int(t)
        ref = maximum_flow(csr_matrix(C.astype(int)), s, t).flow_value
        for name in ("maxflow", "maxflow2"):
            try:
                out = call(name, [C, sc(s + 1), sc(t + 1)], 4)
                flow, F, cs, ct = out[0], np.asarray(out[1], dtype=float), \
                    out[2], out[3]
                ok = abs(float(np.asarray(flow).ravel()[0]) - ref) < 1e-9
                ok = ok and np.all(F >= -1e-9) and np.all(F <= C + 1e-9)
                bal = F.sum(axis=1) - F.sum(axis=0)
                ok = ok and all(abs(bal[i]) < 1e-8 for i in range(n)
                                if i not in (s, t))
                cs_set = {int(x) - 1 for x in np.asarray(cs).ravel()}
                cut_cap = sum(C[i, j] for i in cs_set for j in range(n)
                              if j not in cs_set)
                ok = ok and abs(cut_cap - ref) < 1e-8 and s in cs_set \
                    and t not in cs_set
                record(name, ok, f"flow={flow} ref={ref} cut={cut_cap}")
            except Exception as e:
                record(name, False, f"ERR {e}")


def sec_bridges(rng):
    for _ in range(80):
        n = int(rng.integers(2, 11))
        mask = np.triu(rng.random((n, n)) < rng.uniform(0.15, 0.6), 1)
        mask = mask | mask.T
        A = mask.astype(float)

        def ncomp(m, nodes=None):
            nodes = list(range(n)) if nodes is None else nodes
            seen, c = set(), 0
            for s in nodes:
                if s in seen:
                    continue
                c += 1
                dq = deque([s])
                seen.add(s)
                while dq:
                    u = dq.popleft()
                    for v in nodes:
                        if m[u, v] and v not in seen:
                            seen.add(v)
                            dq.append(v)
            return c
        base = ncomp(mask)
        ref_br = set()
        for i in range(n):
            for j in range(i + 1, n):
                if mask[i, j]:
                    m2 = mask.copy()
                    m2[i, j] = m2[j, i] = False
                    if ncomp(m2) > base:
                        ref_br.add((i, j))
        ref_art = {v for v in range(n)
                   if ncomp(mask, [x for x in range(n) if x != v]) > base}
        try:
            E, info = call("bridges", [A], 2)
            E = np.asarray(E, dtype=float)
            got = {(int(r[0]) - 1, int(r[1]) - 1)
                   for r in E.reshape(-1, 2)} if E.size else set()
            record("bridges", got == ref_br, f"got={got} ref={ref_br}")
        except Exception as e:
            record("bridges", False, f"ERR {e}")
        try:
            v = call("articulationpoints", [A], 1)
            got = {int(x) - 1 for x in np.asarray(v).ravel()}
            record("articulationpoints", got == ref_art,
                   f"got={got} ref={ref_art}")
        except Exception as e:
            record("articulationpoints", False, f"ERR {e}")
        # biconnected: every edge in exactly one comp; comps share <=1 node
        try:
            comp, info = call("biconnectedcomponents", [A], 2)
            cells = comp.data if hasattr(comp, "data") else comp
            sets = []
            for c in cells:
                arr = c[0] if isinstance(c, (list, tuple)) else c
                sets.append({int(x) - 1
                             for x in np.asarray(arr, dtype=float).ravel()})
            edges = [(i, j) for i in range(n) for j in range(i + 1, n)
                     if mask[i, j]]
            ok = all(sum(1 for st in sets if i in st and j in st) == 1
                     for i, j in edges)
            ok = ok and all(len(a & b) <= 1
                            for a, b in itertools.combinations(sets, 2))
            ok = ok and set().union(*sets) == set(range(n)) if sets else ok
            record("biconnectedcomponents", bool(ok),
                   f"sets={sets} edges={edges}")
        except Exception as e:
            record("biconnectedcomponents", False, f"ERR {e}")


def sec_kshortest_astar_color(rng):
    for _ in range(60):
        n = int(rng.integers(4, 9))
        mask, w = rand_digraph(rng, n, rng.uniform(0.3, 0.7))
        W = np.where(mask, w, np.inf)
        np.fill_diagonal(W, 0.0)
        s, t = rng.choice(n, size=2, replace=False)
        s, t = int(s), int(t)
        # brute simple paths
        paths = []
        stack = [(s, (s,), 0.0)]
        while stack:
            u, p, tot = stack.pop()
            if u == t and len(p) > 1:
                paths.append((tot, p))
                continue
            for v in range(n):
                if mask[u, v] and v not in p:
                    stack.append((v, p + (v,), tot + w[u, v]))
        paths.sort()
        K = int(rng.integers(1, 6))
        try:
            cells, costs, info = call(
                "kshortestpaths", [W, sc(s + 1), sc(t + 1), sc(K)], 3)
            got = sorted(np.asarray(costs, dtype=float).ravel().tolist())
            ref = sorted(p[0] for p in paths[:K])
            record("kshortestpaths",
                   len(got) == len(ref) and close(got, ref),
                   f"got={got} ref={ref}")
        except Exception as e:
            record("kshortestpaths", not paths,
                   f"ERR {e} npaths={len(paths)}")
        # astar with admissible heuristic: exact dist-to-t scaled,
        # consistent (0.9x) and inconsistent (random fraction) variants
        D = sp_dijkstra(csr_from(W, mask))
        if np.isfinite(D[s, t]):
            h_exact = np.where(np.isfinite(D[:, t]), D[:, t], 0.0)
            for label, h in (("consistent", 0.9 * h_exact),
                             ("inconsistent",
                              h_exact * rng.uniform(0, 1, size=n))):
                h = h.copy()
                h[t] = 0.0
                try:
                    dist, path, info = call(
                        "astarpath", [W, sc(s + 1), sc(t + 1),
                                      h.reshape(1, -1)], 3)
                    record(f"astar-{label}",
                           abs(float(np.asarray(dist).ravel()[0])
                               - D[s, t]) < 1e-9,
                           f"dist={dist} ref={D[s, t]}")
                except Exception as e:
                    record(f"astar-{label}", False, f"ERR {e}")
    for _ in range(60):
        n = int(rng.integers(2, 13))
        mask = np.triu(rng.random((n, n)) < rng.uniform(0.1, 0.7), 1)
        mask = mask | mask.T
        A = mask.astype(float)
        try:
            colors, ncolors, order, classes = call("graphcolor", [A], 4)
            colors = np.asarray(colors).ravel()
            ok = all(colors[i] != colors[j] for i in range(n)
                     for j in range(n) if mask[i, j])
            ok = ok and int(np.asarray(ncolors).ravel()[0]) == colors.max()
            record("graphcolor", bool(ok), f"colors={colors}")
        except Exception as e:
            record("graphcolor", False, f"ERR {e}")


def sec_targeted(rng):
    # astar admissible but inconsistent heuristic (own help promises
    # optimality for admissible h): optimal 1-2-3-4 = 12, closed-set
    # skip returns 13 via 1-3-4.
    W = np.array([[0, 1, 3, np.inf], [np.inf, 0, 1, 12],
                  [np.inf, np.inf, 0, 10], [np.inf, np.inf, np.inf, 0]],
                 dtype=float)
    try:
        dist, path, info = call(
            "astarpath", [W, sc(1), sc(4),
                          np.array([[12.0, 11, 0, 0]])], 3)
        record("astar-inconsistent-targeted",
               abs(float(np.asarray(dist).ravel()[0]) - 12.0) < 1e-9,
               f"dist={dist} path={path} expected 12")
    except Exception as e:
        record("astar-inconsistent-targeted", False, f"ERR {e}")
    # daglongestpath with standard zero diagonal
    try:
        dist, path, info = call(
            "daglongestpath", [np.array([[0.0, 3], [np.inf, 0]])], 3)
        record("daglongestpath-diag0",
               abs(float(np.asarray(dist).ravel()[0]) - 3.0) < 1e-9,
               f"dist={dist}")
    except Exception as e:
        record("daglongestpath-diag0", False, f"ERR {e}")
    # toposort negative entry = edge under MATLAB adjacency reading
    try:
        order, levels = call("toposort", [np.array([[0.0, -1], [0, 0]])], 2)
        record("toposort-negative-entry",
               list(np.asarray(order).ravel()) == [1.0, 2.0],
               f"order={order}")
    except Exception as e:
        record("toposort-negative-entry", False, f"ERR {e}")


def sec_missing_forms(rng):
    """MATLAB graph family names: existence probe (adjacency forms)."""
    A = np.array([[0.0, 1, 0], [1, 0, 1], [0, 1, 0]])
    probes = {
        "graph": [np.array([[1.0, 2]]), np.array([[2.0, 3]])],
        "digraph": [np.array([[1.0, 2]]), np.array([[2.0, 3]])],
        "distances": [A],
        "degree": [A],
        "indegree": [A],
        "outdegree": [A],
        "neighbors": [A, sc(2)],
        "successors": [A, sc(2)],
        "predecessors": [A, sc(2)],
        "bfsearch": [A, sc(1)],
        "dfsearch": [A, sc(1)],
        "numnodes": [A],
        "numedges": [A],
        "adjacency": [A],
        "incidence": [A],
        "laplacian": [A],
        "subgraph": [A, np.array([[1.0, 3]])],
        "condensation": [A],
        "nearest": [A, sc(1), sc(1)],
        "allpaths": [A, sc(1), sc(3)],
        "addedge": [A, sc(1), sc(3)],
        "rmedge": [A, sc(1), sc(2)],
        "addnode": [A, sc(1)],
        "rmnode": [A, sc(2)],
        "findedge": [A, sc(1), sc(2)],
        "inedges": [A, sc(2)],
        "outedges": [A, sc(2)],
        "mincut": [A, sc(1), sc(3)],
        "cyclebasis": [A],
        "isisomorphic": [A, A],
    }
    for name, args in probes.items():
        if name not in mr.BUILTINS:
            record("missing-names", False, f"{name} undefined")
            continue
        try:
            call(name, args, 1)
            record("missing-names", True)
        except Exception as e:
            record("missing-names", False, f"{name} ERR {e}")


def sec_new_functions(rng):
    """Fuzz the ext_fuzz254 additions once registered (skipped if absent
    -- the missing-names section already counts them)."""
    if "distances" not in mr.BUILTINS:
        return
    for _ in range(100):
        n = int(rng.integers(2, 11))
        mask, w = rand_digraph(rng, n, rng.uniform(0.15, 0.7))
        if rng.random() < 0.3:  # negative edges, no negative cycle
            pot = rng.integers(-5, 6, size=n).astype(float)
            w = w + pot[:, None] - pot[None, :]
            w = np.where(w == 0, 1.0, w)
        W = np.where(mask, w, 0.0)
        ref = floyd_warshall(csr_from(W, mask))
        try:
            got = call("distances", [W], 1)
            record("distances", close(got, ref), f"got={got} ref={ref}")
        except Exception as e:
            record("distances", False, f"ERR {e}")
        s = int(rng.integers(n))
        try:
            got = call("distances", [W, sc(s + 1)], 1)
            record("distances-s", close(got, ref[s].reshape(1, -1)),
                   f"got={got} ref={ref[s]}")
        except Exception as e:
            record("distances-s", False, f"ERR {e}")
        try:
            got = call("distances", [W, "Method", "unweighted"], 1)
            refu = floyd_warshall(csr_from(W, mask), unweighted=True)
            record("distances-unweighted", close(got, refu),
                   "unweighted mismatch")
        except Exception as e:
            record("distances-unweighted", False, f"ERR {e}")
    for _ in range(100):
        n = int(rng.integers(2, 12))
        mask = np.triu(rng.random((n, n)) < rng.uniform(0.1, 0.7), 1)
        mask = mask | mask.T
        loops = rng.random(n) < 0.3
        A = mask.astype(float)
        A[np.arange(n), np.arange(n)] = loops.astype(float)
        ref_deg = mask.sum(axis=1) + 2 * loops
        try:
            got = call("degree", [A], 1)
            record("degree", close(got, ref_deg.reshape(-1, 1)),
                   f"got={np.asarray(got).ravel()} ref={ref_deg}")
        except Exception as e:
            record("degree", False, f"ERR {e}")
        try:
            got = call("numnodes", [A], 1)
            record("numnodes",
                   float(np.asarray(got).ravel()[0]) == n, f"got={got}")
        except Exception as e:
            record("numnodes", False, f"ERR {e}")
        try:
            got = call("numedges", [A], 1)
            ref_e = int(mask.sum() // 2 + loops.sum())
            record("numedges",
                   float(np.asarray(got).ravel()[0]) == ref_e,
                   f"got={got} ref={ref_e}")
        except Exception as e:
            record("numedges", False, f"ERR {e}")
        v = int(rng.integers(n))
        try:
            got = call("neighbors", [A, sc(v + 1)], 1)
            ref_nb = sorted(np.nonzero(mask[v])[0] + 1)
            record("neighbors",
                   sorted(np.asarray(got, dtype=float).ravel().tolist())
                   == [float(x) for x in ref_nb],
                   f"got={got} ref={ref_nb}")
        except Exception as e:
            record("neighbors", False, f"ERR {e}")
        # laplacian: L = D - A (self-loops excluded from both)
        try:
            got = call("laplacian", [A], 1)
            Au = mask.astype(float)
            ref_L = np.diag(Au.sum(axis=1)) - Au
            record("laplacian", close(got, ref_L), "laplacian mismatch")
        except Exception as e:
            record("laplacian", False, f"ERR {e}")
        # subgraph
        nodes = sorted(rng.choice(n, size=max(1, n // 2),
                                   replace=False).tolist())
        try:
            got = call("subgraph",
                       [A, np.array([[x + 1 for x in nodes]], dtype=float)],
                       1)
            record("subgraph", close(got, A[np.ix_(nodes, nodes)]),
                   "subgraph mismatch")
        except Exception as e:
            record("subgraph", False, f"ERR {e}")
    for _ in range(100):
        n = int(rng.integers(2, 12))
        mask, w = rand_digraph(rng, n, rng.uniform(0.15, 0.7))
        A = np.where(mask, w, 0.0)
        try:
            got = call("indegree", [A], 1)
            record("indegree",
                   close(got, mask.sum(axis=0).reshape(-1, 1)),
                   "indegree mismatch")
        except Exception as e:
            record("indegree", False, f"ERR {e}")
        try:
            got = call("outdegree", [A], 1)
            record("outdegree",
                   close(got, mask.sum(axis=1).reshape(-1, 1)),
                   "outdegree mismatch")
        except Exception as e:
            record("outdegree", False, f"ERR {e}")
        v = int(rng.integers(n))
        for name, refset in (
                ("successors", sorted(np.nonzero(mask[v])[0] + 1)),
                ("predecessors", sorted(np.nonzero(mask[:, v])[0] + 1))):
            try:
                got = call(name, [A, sc(v + 1)], 1)
                record(name,
                       sorted(np.asarray(got, dtype=float).ravel()
                              .tolist()) == [float(x) for x in refset],
                       f"got={got} ref={refset}")
            except Exception as e:
                record(name, False, f"ERR {e}")
        # bfsearch/dfsearch: valid traversal orders of reachable set
        s = int(rng.integers(n))
        reach = {s}
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for j in range(n):
                if mask[u, j] and j not in reach:
                    reach.add(j)
                    dq.append(j)
        for name in ("bfsearch", "dfsearch"):
            try:
                got = [int(x) - 1 for x in
                       np.asarray(call(name, [A, sc(s + 1)], 1),
                                  dtype=float).ravel()]
                ok = got[0] == s and set(got) == reach \
                    and len(got) == len(reach)
                if name == "bfsearch":
                    D = sp_dijkstra(csr_from(A, mask), indices=s,
                                    unweighted=True)
                    ok = ok and all(D[got[i]] <= D[got[i + 1]]
                                    for i in range(len(got) - 1))
                record(name, ok, f"got={got} reach={reach}")
            except Exception as e:
                record(name, False, f"ERR {e}")
        # condensation: SCC DAG adjacency
        try:
            C, bins = call("condensation", [A], 2)
            ncomp, labels = connected_components(
                csr_from(A, mask), directed=True, connection="strong")
            C = np.asarray(C, dtype=float)
            bins = np.asarray(bins, dtype=float).ravel()
            ok = C.shape == (ncomp, ncomp)
            same = all((bins[i] == bins[j]) == (labels[i] == labels[j])
                       for i in range(n) for j in range(n))
            ok = ok and same
            if ok:
                for i in range(n):
                    for j in range(n):
                        if mask[i, j] and bins[i] != bins[j]:
                            ok = ok and C[int(bins[i]) - 1,
                                          int(bins[j]) - 1] != 0
                ok = ok and np.all(np.diag(C) == 0)
                # acyclic
                ok = ok and bool(np.asarray(
                    call("isdag", [C], 1)).ravel()[0])
            record("condensation", bool(ok), f"C={C} bins={bins}")
        except Exception as e:
            record("condensation", False, f"ERR {e}")
        # nearest within d (weighted, finite = edge convention of
        # distances: use W with Inf absent)
        W = np.where(mask, w, 0.0)
        d = float(rng.uniform(0, 15))
        D = sp_dijkstra(csr_from(W, mask), indices=s)
        ref_near = sorted(j + 1 for j in range(n)
                          if j != s and D[j] <= d)
        try:
            got = call("nearest", [W, sc(s + 1), sc(d)], 1)
            record("nearest",
                   sorted(np.asarray(got, dtype=float).ravel().tolist())
                   == [float(x) for x in ref_near],
                   f"got={got} ref={ref_near} d={d}")
        except Exception as e:
            record("nearest", False, f"ERR {e}")
    # allpaths vs brute
    for _ in range(40):
        n = int(rng.integers(3, 8))
        mask, w = rand_digraph(rng, n, 0.45)
        A = mask.astype(float)
        s, t = rng.choice(n, size=2, replace=False)
        s, t = int(s), int(t)
        ref = set()
        stack = [(s, (s,))]
        while stack:
            u, p = stack.pop()
            if u == t and len(p) > 1:
                ref.add(p)
                continue
            for v in range(n):
                if mask[u, v] and v not in p:
                    stack.append((v, p + (v,)))
        try:
            cells = call("allpaths", [A, sc(s + 1), sc(t + 1)], 1)
            cell_list = cells.data if hasattr(cells, "data") else cells
            got = set()
            for c in cell_list:
                arr = c[0] if isinstance(c, (list, tuple)) else c
                got.add(tuple(int(x) - 1 for x in
                              np.asarray(arr, dtype=float).ravel()))
            record("allpaths", got == ref, f"got={got} ref={ref}")
        except Exception as e:
            record("allpaths", False, f"ERR {e}")


def sec_new_extra(rng):
    if "mincut" not in mr.BUILTINS:
        return
    for _ in range(60):
        n = int(rng.integers(3, 10))
        mask = np.triu(rng.random((n, n)) < rng.uniform(0.2, 0.7), 1)
        w = rng.integers(1, 15, size=(n, n)).astype(float)
        A = np.where(mask, w, 0.0)
        A = A + A.T
        s, t = rng.choice(n, size=2, replace=False)
        s, t = int(s), int(t)
        ref = maximum_flow(csr_matrix(A.astype(int)), s, t).flow_value
        try:
            mf, cs, ct = call("mincut", [A, sc(s + 1), sc(t + 1)], 3)
            cs_set = {int(x) - 1 for x in np.asarray(cs).ravel()}
            cut = sum(A[i, j] for i in cs_set for j in range(n)
                      if j not in cs_set)
            record("mincut",
                   abs(float(np.asarray(mf).ravel()[0]) - ref) < 1e-9
                   and abs(cut - ref) < 1e-9 and s in cs_set
                   and t not in cs_set,
                   f"mf={mf} ref={ref} cut={cut}")
        except Exception as e:
            record("mincut", False, f"ERR {e}")
        # cyclebasis: count = m - n + components, each a real cycle
        try:
            cells = call("cyclebasis", [A], 1)
            cell_list = cells.data if hasattr(cells, "data") else cells
            cycles = []
            for c in cell_list:
                arr = c[0] if isinstance(c, (list, tuple)) else c
                cycles.append([int(x) - 1 for x in
                               np.asarray(arr, dtype=float).ravel()])
            m = int(mask.sum())
            ncomp, _ = connected_components(csr_from(A, A > 0),
                                            directed=False)
            ok = len(cycles) == m - n + int(ncomp)
            for cyc in cycles:
                ok = ok and len(cyc) >= 3 and len(set(cyc)) == len(cyc) \
                    and all(A[u, v] > 0 for u, v in
                            zip(cyc, cyc[1:] + cyc[:1]))
            record("cyclebasis", bool(ok),
                   f"ncyc={len(cycles)} m={m} n={n} ncomp={ncomp}")
        except Exception as e:
            record("cyclebasis", False, f"ERR {e}")
        # isisomorphic vs brute permutations (small)
        if n <= 7:
            perm = rng.permutation(n)
            B = A[np.ix_(perm, perm)]
            if rng.random() < 0.5 and n >= 3:
                B = B.copy()
                B[0, 1] = B[1, 0] = 0.0 if B[0, 1] else 3.0
            ref_iso = any(
                np.array_equal((A > 0), (B[np.ix_(p, p)] > 0))
                for p in itertools.permutations(range(n)))
            try:
                got = call("isisomorphic", [A, B], 1)
                record("isisomorphic",
                       bool(np.asarray(got).ravel()[0]) == ref_iso,
                       f"got={got} ref={ref_iso}")
            except Exception as e:
                record("isisomorphic", False, f"ERR {e}")
    # graph/digraph builders + mutators (matrix forms)
    for _ in range(60):
        n = int(rng.integers(3, 10))
        m = int(rng.integers(1, 2 * n))
        s = rng.integers(1, n + 1, size=m)
        t = rng.integers(1, n + 1, size=m)
        w = rng.integers(1, 9, size=m).astype(float)
        ref = np.zeros((n, n))
        for a, b, wt in zip(s, t, w):
            ref[a - 1, b - 1] += wt
            if a != b:
                ref[b - 1, a - 1] += wt
        try:
            got = call("graph", [s.reshape(1, -1).astype(float),
                                 t.reshape(1, -1).astype(float),
                                 w.reshape(1, -1), sc(n)], 1)
            record("graph-builder", close(got, ref), "graph builder")
        except Exception as e:
            record("graph-builder", False, f"ERR {e}")
        refd = np.zeros((n, n))
        for a, b, wt in zip(s, t, w):
            refd[a - 1, b - 1] += wt
        try:
            got = call("digraph", [s.reshape(1, -1).astype(float),
                                   t.reshape(1, -1).astype(float),
                                   w.reshape(1, -1), sc(n)], 1)
            record("digraph-builder", close(got, refd), "digraph builder")
        except Exception as e:
            record("digraph-builder", False, f"ERR {e}")
        A = ref.copy()
        u, v = rng.choice(n, size=2, replace=False)
        u, v = int(u), int(v)
        try:
            got = np.asarray(call("addedge", [A, sc(u + 1), sc(v + 1),
                                              sc(7)], 1), dtype=float)
            ok = got[u, v] == 7 and got[v, u] == 7
            got2 = np.asarray(call("rmedge", [got, sc(u + 1), sc(v + 1)],
                                   1), dtype=float)
            ok = ok and got2[u, v] == 0 and got2[v, u] == 0
            got3 = np.asarray(call("addnode", [A, sc(2)], 1), dtype=float)
            ok = ok and got3.shape == (n + 2, n + 2) \
                and close(got3[:n, :n], A)
            got4 = np.asarray(call("rmnode", [A, sc(u + 1)], 1),
                              dtype=float)
            keep = [i for i in range(n) if i != u]
            ok = ok and close(got4, A[np.ix_(keep, keep)])
            fe = call("findedge", [A, sc(u + 1), sc(v + 1)], 1)
            ok = ok and float(np.asarray(fe).ravel()[0]) == A[u, v]
            record("mutators", bool(ok), "mutator mismatch")
        except Exception as e:
            record("mutators", False, f"ERR {e}")


SECTIONS = [sec_shortestpath, sec_floyd, sec_conncomp, sec_mst,
            sec_toposort_dag, sec_centrality, sec_hits_katz_harmonic,
            sec_maxflow, sec_bridges, sec_kshortest_astar_color, sec_targeted,
            sec_missing_forms, sec_new_functions, sec_new_extra]


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        before = {k: tuple(v) for k, v in stats.items()}
        for fn in SECTIONS:
            fn(rng)
        tot = sum(v[0] for v in stats.values()) - \
            sum(v[0] for v in before.values())
        bad = sum(v[1] for v in stats.values()) - \
            sum(v[1] for v in before.values())
        print(f"seed {seed}: {bad}/{tot} mismatches")
    print()
    total = sum(v[0] for v in stats.values())
    bad = sum(v[1] for v in stats.values())
    for k in sorted(stats):
        c, m = stats[k]
        print(f"{k:32s} {m:5d}/{c}")
        for ex in examples[k]:
            print(f"    e.g. {ex}")
    print(f"\nTOTAL {bad}/{total}")


if __name__ == "__main__":
    main()
