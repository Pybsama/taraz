#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 338 Lane 2 scratch: graph family, second pass.

Seeds 338338/2718/42. Element-wise counting: wrong shape or an
error counts every reference element as a mismatch; invalid
input is 1 element and must raise EvalError (not a raw Python
error, not an undefined name). References: scipy.sparse.csgraph,
brute force, documented MathWorks contract.
"""
import itertools
import numpy as np
from scipy import sparse
from scipy.sparse import csgraph
import mr

SECTIONS = {}


def sec(name, elems, mism):
    e, m = SECTIONS.get(name, (0, 0))
    SECTIONS[name] = (e + elems, m + mism)


def mat(A):
    return "[" + ";".join(" ".join(repr(float(x)) for x in row)
                           for row in np.asarray(A, float)) + "]"


def vec(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def run(src):
    return mr.run_source(src).env


def cmp(name, src, var, ref, tol=1e-9):
    ref = np.asarray(ref, dtype=float)
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception:
        sec(name, ref.size, ref.size)
        return
    if got.shape != ref.shape:
        sec(name, ref.size, ref.size)
        return
    bad = int(np.sum(~((np.abs(got - ref) <= tol)
                       | (np.isinf(got) & np.isinf(ref)
                          & (np.sign(got) == np.sign(ref))))))
    sec(name, ref.size, bad)


def invalid(name, src):
    try:
        run(src)
        sec(name, 1, 1)
    except mr.EvalError as e:
        # undefined name is not a proper validation error
        sec(name, 1, 1 if "تعریف‌نشده" in str(e)
            or "undefined" in str(e).lower() else 0)
    except Exception:
        sec(name, 1, 1)


def rand_digraph(rng, n, p=0.35, wmax=9):
    A = (rng.random((n, n)) < p) * rng.integers(1, wmax + 1, (n, n))
    np.fill_diagonal(A, 0)
    return A.astype(float)


def rand_undirected(rng, n, p=0.4, wmax=9, loops=False):
    A = rand_digraph(rng, n, p, wmax)
    A = np.maximum(A, A.T)
    if loops:
        d = (rng.random(n) < 0.3) * rng.integers(1, 5, n)
        np.fill_diagonal(A, d)
    return A


def partition(labels):
    groups = {}
    for i, c in enumerate(labels):
        groups.setdefault(c, []).append(i)
    return sorted(tuple(v) for v in groups.values())


for seed in (338338, 2718, 42):
    rng = np.random.default_rng(seed)
    for trial in range(30):
        n = int(rng.integers(4, 10))
        A = rand_digraph(rng, n)          # directed, positive
        U = rand_undirected(rng, n, loops=True)
        csr = sparse.csr_matrix(A)

        # ---- distances vs scipy dijkstra / unweighted
        D = csgraph.dijkstra(csr, directed=True)
        cmp("distances", f"x=distances({mat(A)});", "x", D)
        Du = csgraph.shortest_path(csr, method="auto",
                                   unweighted=True)
        cmp("distances-unweighted",
            f"x=distances({mat(A)},'Method','unweighted');", "x", Du)
        s = int(rng.integers(n)) + 1
        cmp("distances-s", f"x=distances({mat(A)},{s});", "x",
            D[s - 1].reshape(1, -1))
        # negative DAG vs bellman_ford
        G = np.triu(rand_digraph(rng, n, 0.4), 1)
        G[G != 0] -= rng.integers(0, 6, int(np.count_nonzero(G)))
        Db = csgraph.bellman_ford(sparse.csr_matrix(G),
                                  directed=True,
                                  indices=list(range(n)))
        cmp("distances-mixed", f"x=distances({mat(G)});", "x", Db)

        # ---- degree family (self-loop counts twice, undirected)
        M = (U != 0)
        deg = (M | M.T).sum(1) - np.diag(M) + 2 * np.diag(M)
        cmp("degree", f"x=degree({mat(U)});", "x", deg.reshape(-1, 1))
        cmp("indegree", f"x=indegree({mat(A)});", "x",
            (A != 0).sum(0).reshape(-1, 1))
        cmp("outdegree", f"x=outdegree({mat(A)});", "x",
            (A != 0).sum(1).reshape(-1, 1))
        cmp("numnodes", f"x=numnodes({mat(A)});", "x", [[n]])
        cmp("numedges-dir", f"x=numedges({mat(A)});", "x",
            [[np.count_nonzero(A)]])
        cmp("adjacency", f"x=adjacency({mat(A)});", "x", (A != 0) * 1.0)
        cmp("adjacency-weighted",
            f"x=adjacency({mat(A)},'weighted');", "x", A)
        W = U.copy(); np.fill_diagonal(W, 0)
        cmp("laplacian", f"x=laplacian({mat(U)});", "x",
            np.diag(W.sum(1)) - W)

        # ---- neighbours / successors / predecessors (sets)
        v = int(rng.integers(n)) + 1
        for name, ref in [
                ("neighbors", [j + 1 for j in range(n)
                               if j != v - 1 and (U[v-1, j] or U[j, v-1])]),
                ("successors", [j + 1 for j in range(n) if A[v-1, j]]),
                ("predecessors", [j + 1 for j in range(n) if A[j, v-1]])]:
            cmp(name, f"x={name}({mat(U if name=='neighbors' else A)},{v});",
                "x", np.array(ref, float).reshape(-1, 1)
                if ref else np.empty((0, 1)))

        # ---- BFS/DFS reachable set + BFS level monotonicity
        for name in ("bfsearch", "dfsearch"):
            try:
                got = np.asarray(run(
                    f"x={name}({mat(A)},{s});")["x"], float).ravel()
                reach = np.isfinite(D[s - 1])
                refset = sorted(np.where(reach)[0] + 1)
                bad = 0 if sorted(got.astype(int)) == refset else n
                if name == "bfsearch" and bad == 0:
                    lv = Du[s - 1][got.astype(int) - 1]
                    bad = int(np.sum(np.diff(lv) < 0))
                sec(name, n, bad)
            except Exception:
                sec(name, n, n)

        # ---- conncomp partitions vs scipy
        for typ, directed in (("weak", False), ("strong", True)):
            _, lab = csgraph.connected_components(
                csr, directed=directed,
                connection="weak" if not directed else "strong")
            try:
                got = np.asarray(run(
                    f"x=conncomp({mat(A)},'Type','{typ}');")["x"],
                    float).ravel()
                bad = 0 if partition(got) == partition(lab) else n
            except Exception:
                bad = n
            sec(f"conncomp-{typ}", n, bad)

        # ---- centrality degree/closeness (documented formulas)
        cmp("centrality-degree",
            f"x=centrality({mat(U)},'degree');", "x",
            deg.reshape(-1, 1))
        Wc = W.copy()
        for i in range(n - 1):
            if not Wc[i, i + 1]:
                Wc[i, i + 1] = Wc[i + 1, i] = 1
        Duu = csgraph.dijkstra(sparse.csr_matrix(Wc), directed=False)
        with np.errstate(divide="ignore", invalid="ignore"):
            clo = np.where(np.isfinite(Duu).sum(1) > 1,
                           (np.isfinite(Duu).sum(1) - 1)
                           / np.nansum(np.where(np.isfinite(Duu),
                                                Duu, 0), 1), 0)
        cmp("centrality-closeness",
            f"x=centrality({mat(Wc)},'closeness');", "x",
            clo.reshape(-1, 1), tol=1e-8)

        # ---- MST total vs scipy (connected undirected)
        Uc = rand_undirected(rng, n, 0.5)
        Uc[range(n - 1), range(1, n)] = np.maximum(
            Uc[range(n - 1), range(1, n)], 1)
        Uc[range(1, n), range(n - 1)] = Uc[range(n - 1), range(1, n)]
        mst = csgraph.minimum_spanning_tree(sparse.csr_matrix(Uc))
        cmp("minspantree-total", f"[T,x]=minspantree({mat(Uc)});",
            "x", [[mst.sum()]])

        # ---- maxflow value vs scipy
        cap = rng.integers(0, 10, (n, n))
        np.fill_diagonal(cap, 0)
        mf = csgraph.maximum_flow(sparse.csr_matrix(cap),
                                  0, n - 1).flow_value
        cmp("maxflow", f"x=maxflow({mat(cap)},1,{n});", "x", [[mf]])
        cmp("mincut", f"x=mincut({mat(np.maximum(cap,cap.T))},1,{n});",
            "x", [[csgraph.maximum_flow(
                sparse.csr_matrix(np.maximum(cap, cap.T).astype(int)),
                0, n - 1).flow_value]])

        # ---- toposort / isdag on a DAG (permuted upper triangular)
        perm = rng.permutation(n)
        dag = np.zeros((n, n))
        dag[np.ix_(perm, perm)] = np.triu(rand_digraph(rng, n, 0.4), 1)
        try:
            got = np.asarray(run(f"x=toposort({mat(dag)});")["x"],
                             float).ravel().astype(int) - 1
            pos = {node: i for i, node in enumerate(got)}
            bad = int(sum(1 for i in range(n) for j in range(n)
                          if dag[i, j] and pos[i] > pos[j]))
            bad += 0 if sorted(got) == list(range(n)) else n
        except Exception:
            bad = n
        sec("toposort", n, bad)
        cmp("isdag", f"x=isdag({mat(dag)});", "x", [[1]])
        cyc = dag.copy()
        for i in range(n - 1):
            cyc[perm[i], perm[i + 1]] = 1
        cyc[perm[-1], perm[0]] = 1
        cmp("isdag-cycle", f"x=isdag({mat(cyc)});", "x", [[0]])

        # ---- nearest / allpaths / cyclebasis / condensation
        dlim = float(rng.integers(1, 15))
        hits = sorted((D[s-1, j], j + 1) for j in range(n)
                      if j != s - 1 and D[s-1, j] <= dlim)
        cmp("nearest", f"[x,d]=nearest({mat(A)},{s},{dlim});", "x",
            np.array([h[1] for h in hits], float).reshape(-1, 1)
            if hits else np.empty((0, 1)))
        t = int(rng.integers(n)) + 1
        if t != s:
            paths = []
            for L in range(1, n):
                for mid in itertools.permutations(
                        [i for i in range(n)
                         if i not in (s - 1, t - 1)], L - 1):
                    p = (s - 1,) + mid + (t - 1,)
                    if all(A[p[k], p[k+1]] for k in range(len(p) - 1)):
                        paths.append(p)
            cmp("allpaths", f"[c,x]=allpaths({mat(A)},{s},{t});",
                "x", [[len(paths)]])
        Mu = (W != 0)
        _, labw = csgraph.connected_components(
            sparse.csr_matrix(Mu), directed=False)
        ncyc = int(Mu.sum() // 2 - n + len(set(labw)))
        try:
            e = run(f"[c,info]=cyclebasis({mat(W)}); x=info.NumCycles;")
            got = float(np.asarray(e["x"], float).ravel()[0])
            sec("cyclebasis", 1, 0 if got == ncyc else 1)
        except Exception:
            sec("cyclebasis", 1, 1)

        # ---- builders / mutators / subgraph / isisomorphic
        es = [(i, j) for i in range(n) for j in range(n) if A[i, j]]
        if es:
            ss = vec([i + 1 for i, _ in es]); tt = vec([j + 1 for _, j in es])
            ww = vec([A[i, j] for i, j in es])
            cmp("digraph-build", f"x=digraph({ss},{tt},{ww},{n});",
                "x", A)
            cmp("graph-build", f"x=graph({ss},{tt},{ww},{n});", "x",
                A + A.T - np.diag(np.diag(A)))
        keep = sorted(rng.choice(n, size=max(2, n - 2),
                                 replace=False))
        cmp("subgraph", f"x=subgraph({mat(A)},{vec([k+1 for k in keep])});",
            "x", A[np.ix_(keep, keep)])
        P = rng.permutation(n)
        cmp("isisomorphic-perm",
            f"x=isisomorphic({mat(A)},{mat(A[np.ix_(P,P)])});",
            "x", [[1]])
        B = A.copy()
        if np.count_nonzero(B) < n * n - n:
            i, j = np.argwhere((B == 0) & ~np.eye(n, dtype=bool))[0]
            B[i, j] = 1
            cmp("isisomorphic-diff",
                f"x=isisomorphic({mat(A)},{mat(B)});", "x", [[0]])
        cmp("addnode", f"x=numnodes(addnode({mat(A)},2));", "x",
            [[n + 2]])
        cmp("rmnode", f"x=rmnode({mat(A)},{n});", "x", A[:n-1, :n-1])
        U2 = U.copy(); U2[0, n-1] = U2[n-1, 0] = 7
        cmp("addedge", f"x=addedge({mat(U)},1,{n},7);", "x", U2)
        U3 = U.copy(); U3[0, n-1] = U3[n-1, 0] = 0
        cmp("rmedge-st", f"x=rmedge({mat(U)},1,{n});", "x", U3)

        # ================= NEW NAMES (ext_fuzz338) =================
        ids = [1, n, n + 5, 0]
        cmp("new-findnode", f"x=findnode({mat(A)},{vec(ids)});", "x",
            [[1, n, 0, 0]])
        cmp("new-ismultigraph", f"x=ismultigraph({mat(A)});", "x", [[0]])
        cmp("new-reordernodes",
            f"x=reordernodes({mat(A)},{vec([p+1 for p in P])});", "x",
            A[np.ix_(P, P)])
        F = A.copy()
        if A[0, n-1]:
            F[n-1, 0] += F[0, n-1]; F[0, n-1] = 0
            cmp("new-flipedge", f"x=flipedge({mat(A)},1,{n});", "x", F)
        else:
            invalid("new-flipedge-invalid",
                    f"x=flipedge({mat(A)},1,{n});")
        cmp("new-simplify", f"x=simplify({mat(U)});", "x", W)
        cmp("new-simplify-keepselfloops",
            f"x=simplify({mat(U)},'keepselfloops');", "x", U)
        # shortestpathtree: distances column + tree achieves them
        cmp("new-sptree-dist", f"[T,x]=shortestpathtree({mat(A)},{s});",
            "x", D[s-1].reshape(-1, 1))
        try:
            T = np.asarray(run(
                f"[T,d]=shortestpathtree({mat(A)},{s});")["T"], float)
            Dt = csgraph.dijkstra(sparse.csr_matrix(T), directed=True,
                                  indices=s - 1)
            bad = int(np.sum(~((np.abs(Dt - D[s-1]) < 1e-9)
                               | (np.isinf(Dt) & np.isinf(D[s-1])))))
            bad += int(np.sum((T != 0) & (A == 0)))  # tree edges real
            sec("new-sptree-tree", n, bad)
        except Exception:
            sec("new-sptree-tree", n, n)

        # ================= DOCUMENTED FORMS (defects?) =================
        cmp("form-degree-vector",
            f"x=degree({mat(U)},{vec([1, n])});", "x",
            np.array([[deg[0]], [deg[n-1]]]))
        cmp("form-indegree-vector",
            f"x=indegree({mat(A)},{vec([1, n])});", "x",
            np.array([[(A != 0).sum(0)[0]], [(A != 0).sum(0)[n-1]]]))
        # conncomp OutputForm cell: sizes of components
        _, lab = csgraph.connected_components(csr, directed=False)
        sizes = sorted(np.bincount(lab).tolist(), reverse=True)
        try:
            e = run(f"x=conncomp({mat(A)},'OutputForm','cell');"
                    " y=numel(x);")
            got = float(np.asarray(e["y"], float).ravel()[0])
            sec("form-conncomp-cell", 1, 0 if got == len(sizes) else 1)
        except Exception:
            sec("form-conncomp-cell", 1, 1)
        cmp("form-centrality-indegree",
            f"x=centrality({mat(A)},'indegree');", "x",
            (A != 0).sum(0).reshape(-1, 1))
        cmp("form-centrality-outdegree",
            f"x=centrality({mat(A)},'outdegree');", "x",
            (A != 0).sum(1).reshape(-1, 1))
        # hubs/authorities: principal singular vectors, L1? MW
        # normalizes so sum = 1? property: direction of A^T A / A A^T
        for kind, Mx in (("hubs", A @ A.T), ("authorities", A.T @ A)):
            try:
                got = np.asarray(run(
                    f"x=centrality({mat(A)},'{kind}');")["x"],
                    float).ravel()
                w, V = np.linalg.eig(Mx)
                ref = np.abs(V[:, np.argmax(w.real)].real)
                bad = 0 if np.allclose(got / max(got.sum(), 1e-12),
                                       ref / max(ref.sum(), 1e-12),
                                       atol=1e-6) else n
            except Exception:
                bad = n
            sec(f"form-centrality-{kind}", n, bad)
        cmp("form-centrality-importance",
            f"x=centrality({mat(W)},'degree','Importance',"
            f"{vec(np.ones(n))});", "x",
            ((W != 0).sum(1)).reshape(-1, 1))
        cmp("form-centrality-followprob",
            f"x=centrality({mat(A)},'pagerank',"
            "'FollowProbability',0.85);", "x",
            np.asarray(run(f"x=centrality({mat(A)},'pagerank');")["x"],
                       float) if True else None, tol=1e-8)
        # shortestpath documented [path,d] + Method name-value
        try:
            e = run(f"[p,d]=shortestpath({mat(A)},{s},{t},"
                    "'Method','unweighted');")
            p = np.asarray(e["p"], float).ravel()
            d = float(np.asarray(e["d"], float).ravel()[0])
            ok = (abs(d - Du[s-1, t-1]) < 1e-9
                  or (np.isinf(d) and np.isinf(Du[s-1, t-1])))
            sec("form-shortestpath-method", 2, 0 if ok else 2)
        except Exception:
            sec("form-shortestpath-method", 2, 2)
        # bfsearch/dfsearch event flags
        for nm, flag in (("bfsearch", "edgetonew"),
                         ("bfsearch", "discovernode"),
                         ("dfsearch", "finishnode"),
                         ("dfsearch", "edgetonew")):
            try:
                got = np.asarray(run(
                    f"x={nm}({mat(A)},{s},'{flag}');")["x"], float)
                sec(f"form-{nm}-events", 1,
                    0 if got.size >= 1 else 1)
            except Exception:
                sec(f"form-{nm}-events", 1, 1)
        # graph upper/lower triangle forms
        cmp("form-graph-upper",
            f"x=graph({mat(np.triu(U))},'upper');", "x", U)
        cmp("form-graph-lower",
            f"x=graph({mat(np.tril(U))},'lower');", "x", U)
        # findedge: documented edge index (0 = none), vector form
        es_sorted = [(i, j) for i in range(n) for j in range(n)
                     if A[i, j]]
        if es_sorted:
            i, j = es_sorted[0]
            cmp("form-findedge-index",
                f"x=findedge({mat(A)},{i+1},{j+1});", "x", [[1]])
        cmp("form-findedge-none",
            f"x=findedge({mat(np.zeros((n,n)))},1,{n});", "x", [[0]])
        # rmedge by edge index
        if es_sorted:
            i, j = es_sorted[0]
            R = U.copy()
            # first undirected edge in row-major upper order
            ue = [(a, b) for a in range(n) for b in range(a, n) if U[a, b]]
            a, b = ue[0]
            R[a, b] = R[b, a] = 0
            cmp("form-rmedge-id", f"x=rmedge({mat(U)},1);", "x", R)
        # subgraph logical mask
        mask = np.zeros(n); mask[keep] = 1
        cmp("form-subgraph-logical",
            f"x=subgraph({mat(A)},logical({vec(mask)}));", "x",
            A[np.ix_(keep, keep)])
        # nearest Method
        hitsu = sorted((Du[s-1, j], j + 1) for j in range(n)
                       if j != s - 1 and Du[s-1, j] <= 2)
        cmp("form-nearest-method",
            f"[x,d]=nearest({mat(A)},{s},2,'Method','unweighted');",
            "x", np.array([h[1] for h in hitsu], float).reshape(-1, 1)
            if hitsu else np.empty((0, 1)))
        # minspantree Type forest + pred second output
        try:
            e = run(f"[T,p]=minspantree({mat(Uc)},'Type','forest');")
            sec("form-minspantree-type", 1, 0)
        except Exception:
            sec("form-minspantree-type", 1, 1)
        # toposort Order stable
        try:
            got = np.asarray(run(
                f"x=toposort({mat(dag)},'Order','stable');")["x"],
                float).ravel().astype(int) - 1
            pos = {node: i for i, node in enumerate(got)}
            bad = int(sum(1 for i in range(n) for j in range(n)
                          if dag[i, j] and pos[i] > pos[j]))
            sec("form-toposort-order", n, bad)
        except Exception:
            sec("form-toposort-order", n, n)
        # isisomorphic node permutation output
        try:
            e = run(f"[tf,p]=isisomorphic({mat(A)},"
                    f"{mat(A[np.ix_(P,P)])});")
            sec("form-isisomorphic-perm", 1, 0)
        except Exception:
            sec("form-isisomorphic-perm", 1, 1)
        # old catalogue rechecks (step 254 D2/D4/D5/D7/D8)
        cmp("old-centrality-selfloop",
            "x=centrality([1 1 0;1 0 1;0 1 0],'degree');", "x",
            [[3], [2], [1]])
        cmp("old-mst-zero", "[T,x]=minspantree([0 0 5;0 0 1;5 1 0]);",
            "x", [[1]])
        invalid("old-floyd-negselfloop", "x=floyd([-2 1;1 0]);")
        cmp("old-daglongestpath-diag",
            "x=daglongestpath([0 3;inf 0]);", "x", [[3]])
        try:
            got = np.asarray(run("x=toposort([0 -1;0 0]);")["x"],
                             float).ravel()
            sec("old-toposort-negative", 2,
                0 if list(got) == [1, 2] else 2)
        except Exception:
            sec("old-toposort-negative", 2, 2)

    # ---- invalid inputs (1 element each)
    for src in [
            "x=distances([0 1;1]);",
            "x=degree([0 1 0;1 0 1]);",
            "x=neighbors([0 1;1 0],5);",
            "x=bfsearch([0 1;0 0],0);",
            "x=conncomp([0 1;0 0],'Type','sideways');",
            "x=centrality([0 1;1 0],'bogus');",
            "x=graph([0 1;0 0]);",               # asymmetric undirected
            "x=digraph([1],[2],[inf]);",
            "x=subgraph([0 1;1 0],[1 3]);",
            "x=nearest([0 1;0 0],1,-1);",
            "x=findnode([0 1;1 0],'zzz');",
            "x=ismultigraph([0 1 0;1 0 1]);",
            "x=reordernodes([0 1;1 0],[1 1]);",
            "x=flipedge([0 0;0 0],1,2);",
            "x=shortestpathtree([0 1;0 0],9);",
            "x=simplify([0 1;1 0],'bogus');",
            "x=laplacian([0 1;0 0]);",
            "x=maxflow([0 -1;0 0],1,2);",
    ]:
        invalid("invalid", src)

tot_e = sum(e for e, _ in SECTIONS.values())
tot_m = sum(m for _, m in SECTIONS.values())
for name in sorted(SECTIONS):
    e, m = SECTIONS[name]
    print(f"{name:32s} {m:6d} / {e}")
print(f"{'TOTAL':32s} {tot_m:6d} / {tot_e}")
