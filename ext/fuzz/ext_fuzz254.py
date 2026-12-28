"""Plan-2 step 254 (Lane 2): GRAPH family differential fuzz.

Inventory: Taraz has no graph/digraph object; the family is
adjacency-matrix based (shortestpath/conncomp/centrality/
minspantree/toposort/maxflow in core and ext_phase192/193/255,
hits/katzCentrality/harmonicCentrality, bridges/
articulationpoints/biconnectedcomponents, secondmst/
maxspantree/boruvka, daglongestpath/isdag/reachability,
floydwarshall/kshortestpaths/astarpath, graphcolor, maxflow2,
mstkruskal, dijkstra/floyd/mst in core).  Thirty documented
MathWorks graph names were undefined; this module registers
them in the family's adjacency convention (A(i,j) ~= 0 is an
edge i->j of weight A(i,j); graph/digraph build the adjacency
matrix itself, so degree(graph(s,t,w)) and
distances(digraph(s,t,w)) compose).  An ext_fuzz module
cannot override an existing name (loader raises; only
ext_compat* may), so defects in existing functions are
catalogued below for the coordinator.

Witness: fuzz254_scratch.py, seeded differential fuzz
(seeds 254254/2718/42) against scipy.sparse.csgraph
(dijkstra/bellman_ford/floyd_warshall/connected_components/
minimum_spanning_tree/maximum_flow), brute-force enumeration
(simple paths, spanning trees, bridge/articulation removal,
betweenness by definition, DAG longest path), NumPy
eigensolvers / linear systems (eigenvector, HITS, Katz,
PageRank), and the documented MathWorks contract
(centrality/distances/graph pages read 2026-12-24).
Before this module: 132 mismatches / 8,928 cases (44 per
seed), every one in classes D1-D9 below.  Exact (0
mismatches): shortestpath 360 + negative-cycle 90,
dijkstra 240, floyd 240, floydwarshall 240, conncomp
weak/strong 600, minspantree/mst/mstkruskal/boruvka/
maxspantree 300 each, secondmst 107 (brute force),
toposort 240 + cycle 120, isdag 240 + cycle 120,
reachability 240, daglongestpath 240 + s-t 240,
centrality degree/closeness/in/out/betweenness/
eigenvector/pagerank 1,188, hits 356, katz 178,
harmonic 356, maxflow/maxflow2 600 (value, feasible F,
min-cut capacity), bridges/articulationpoints/
biconnectedcomponents 720 (removal brute force),
kshortestpaths 180 (brute simple paths), astarpath
consistent/inconsistent random heuristics 298,
graphcolor 180.

Defect classes (minimal repro, expected, actual):
D1. Thirty documented names undefined (90/90 probes):
    graph, digraph, distances, degree, indegree,
    outdegree, neighbors, successors, predecessors,
    bfsearch, dfsearch, numnodes, numedges, adjacency,
    incidence, laplacian, subgraph, condensation,
    nearest, allpaths, addedge, rmedge, addnode, rmnode,
    findedge, inedges, outedges, mincut, cyclebasis,
    isisomorphic.  FIXED HERE (adjacency forms, fuzzed
    in sec_new_functions/sec_new_extra of the scratch).
D2. centrality degree ignores undirected self-loops
    (ext_phase192: diagonal zeroed before counting):
    centrality([1 1 0;1 0 1;0 1 0],'degree') gives
    [1;2;1]; MathWorks: "A self-loop counts as two
    edges" -> [3;2;1].  Directed form is correct
    ([4;4;2]).  3/6 probes (the undirected half).
D3. centrality kinds/options missing (ext_phase192):
    'indegree', 'outdegree', 'hubs', 'authorities'
    (documented types) all error "unknown kind"
    (12/12); name-values 'Importance' (degree/
    eigenvector/pagerank/hubs), 'Cost' (closeness/
    betweenness), 'FollowProbability' (pagerank)
    error as unknown options -- Taraz spells them
    Weights/Damping.  Catalogue.
D4. MST zero/negative weights (mr.py ie_mst,
    ext_phase193 minspantree, ext_phase256 mstkruskal):
    W=[0 0 5;0 0 1;5 1 0] (zero edge 1-2) gives
    minspantree/mst total 6, expected 1 (scipy MST and
    mstkruskal/boruvka agree: 1).  W=[0 -4 5;-4 0 1;
    5 1 0] errors "negative weight" in minspantree/
    mst/mstkruskal, expected total -3 (boruvka/
    maxspantree/secondmst accept negative weights;
    MathWorks graph weights may be zero/negative).
    6/12 + 9/15 probes.  Catalogue (core/phase files).
D5. floyd negative self-loop silently ignored (mr.py
    ie_floyd: diagonal forced to 0): floyd([-2 1;1 0])
    returns D=[0 1;1 0]; a negative self-loop is a
    negative cycle and must error (floydwarshall and
    shortestpath both error).  3/6 probes.  Catalogue.
D6. astarpath suboptimal under admissible inconsistent
    heuristic (ext_phase339: closed nodes never
    reopened), contradicting its help ("with admissible
    h the path is optimal"): W=[0 1 3 inf;inf 0 1 12;
    inf inf 0 10;inf inf inf 0], h=[12 11 0 0] (admissible)
    gives dist 13 via [1 3 4], expected 12 via [1 2 3 4].
    3/3 targeted probes.  Catalogue.
D7. daglongestpath rejects zero diagonal
    (ext_phase338: any finite diagonal is a "self-loop
    cycle"): daglongestpath([0 3;inf 0]) errors;
    zero diagonal is the standard adjacency convention
    (shortestpath/floydwarshall examples use it) and
    only a nonzero diagonal is a self-loop.  3/3.
    Catalogue.
D8. toposort rejects negative entries (ext_phase193
    _adj): toposort([0 -1;0 0]) errors "negative
    weight"; under the MathWorks adjacency reading a
    nonzero entry is an edge (weight -1), and isdag/
    reachability/bridges/graphcolor already read it
    that way.  3/3.  Catalogue.
D9. Convention split across the family (catalogue,
    coordinator decides): Inf entry is an edge in
    toposort/isdag/reachability/graphcolor, an error
    in conncomp/centrality/hits/bridges, "no edge" in
    shortestpath/floydwarshall/minspantree; negative
    entry is an edge in isdag/reachability/bridges/
    graphcolor, an error in toposort/conncomp/
    centrality.  Same matrix, three readings.
"""
import heapq
from collections import deque


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]

    # ---------------------------------------------------------- helpers
    def adj(name, v):
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: ماتریس مجاورت باید عددی باشد، نه رشته")
        try:
            A = H["as_array"](v)
        except EvalError:
            raise EvalError(f"{name}: ماتریس مجاورت باید عددی باشد") from None
        if not isinstance(A, np.ndarray) or A.ndim != 2 \
                or A.shape[0] != A.shape[1] or A.shape[0] == 0:
            raise EvalError(f"{name}: ماتریس مجاورت باید مربعی و ناتهی باشد")
        if np.iscomplexobj(A):
            if np.any(A.imag != 0):
                raise EvalError(f"{name}: وزن‌ها باید حقیقی باشند")
            A = A.real
        A = np.asarray(A, dtype=float)
        if not np.all(np.isfinite(A)):
            raise EvalError(f"{name}: وزن‌ها باید متناهی باشند؛ "
                            "نبود یال یعنی 0")
        return A

    def node(name, v, n, what="گره"):
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: {what} باید شمارهٔ گره باشد")
        x = float(H["scalar"](v))
        if not np.isfinite(x) or x != int(x) or not 1 <= x <= n:
            raise EvalError(f"{name}: {what} باید عدد صحیح میان 1 و {n} باشد")
        return int(x) - 1

    def node_vec(name, v, n, what="گره‌ها"):
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: {what} باید بردار شمارهٔ گره باشد")
        a = np.asarray(H["as_array"](v), dtype=float).ravel()
        if a.size == 0 or np.any(~np.isfinite(a)) \
                or np.any(a != np.floor(a)) \
                or np.any(a < 1) or np.any(a > n):
            raise EvalError(f"{name}: {what} باید عددهای صحیح میان 1 و {n} باشند")
        return [int(x) - 1 for x in a]

    def opts(name, rest, allowed):
        return H["name_value"](name, list(rest), allowed)

    def flag(name, o, key, default=False):
        if key not in o:
            return default
        t = H["text_of"](o[key])
        if t is not None:
            if t.strip().lower() in ("true", "on", "yes"):
                return True
            if t.strip().lower() in ("false", "off", "no"):
                return False
            raise EvalError(f"{name}: {key} باید true یا false باشد")
        return float(H["scalar"](o[key])) != 0

    def succ(A):
        n = len(A)
        return [[j for j in range(n) if A[i, j] != 0] for i in range(n)]

    def und(A):
        M = (A != 0) | (A.T != 0)
        np.fill_diagonal(M, False)
        return M

    def col(vals):
        return np.array(vals, dtype=float).reshape(-1, 1)

    def row(vals):
        return np.array([vals], dtype=float)

    def num(x):
        return np.array([[float(x)]])

    # ---------------------------------------------------------- distances
    def all_pairs(A, method):
        n = len(A)
        mask = A != 0
        np.fill_diagonal(mask, False)
        has_neg = bool(np.any(A[mask] < 0))
        if method == "positive" and has_neg:
            raise EvalError("distances: روش 'positive' وزن منفی نمی‌پذیرد؛ "
                            "'mixed' را به کار ببر")
        if method == "unweighted":
            adjl = succ(np.where(mask, 1.0, 0.0))
            D = np.full((n, n), np.inf)
            for s in range(n):
                D[s, s] = 0.0
                dq = deque([s])
                while dq:
                    u = dq.popleft()
                    for v in adjl[u]:
                        if not np.isfinite(D[s, v]):
                            D[s, v] = D[s, u] + 1
                            dq.append(v)
            return D
        if has_neg:  # mixed / auto with negatives: Floyd-Warshall
            D = np.where(mask, A, np.inf)
            np.fill_diagonal(D, np.minimum(np.diag(A), 0.0))
            for k in range(n):
                D = np.minimum(D, D[:, [k]] + D[[k], :])
            if np.any(np.diag(D) < -1e-9):
                raise EvalError("distances: چرخهٔ منفی هست و فاصله "
                                "تعریف نمی‌شود")
            np.fill_diagonal(D, 0.0)
            return D
        # Dijkstra from every source
        adjl = [[(j, A[i, j]) for j in range(n) if mask[i, j]]
                for i in range(n)]
        D = np.full((n, n), np.inf)
        for s in range(n):
            D[s, s] = 0.0
            pq = [(0.0, s)]
            done = [False] * n
            while pq:
                d, u = heapq.heappop(pq)
                if done[u]:
                    continue
                done[u] = True
                for v, w in adjl[u]:
                    if d + w < D[s, v]:
                        D[s, v] = d + w
                        heapq.heappush(pq, (D[s, v], v))
        return D

    def distances(it, a):
        if len(a) < 1:
            raise EvalError("distances: distances(A) یا distances(A,s) "
                            "یا distances(A,s,t)")
        A = adj("distances", a[0])
        n = len(A)
        rest = list(a[1:])
        method = "auto"
        # trailing 'Method', value pair (MathWorks form)
        if len(rest) >= 2 and H["text_of"](rest[-2]) is not None \
                and H["text_of"](rest[-2]).strip().lower() == "method":
            t = H["text_of"](rest[-1])
            if t is None or t.strip().lower() not in (
                    "auto", "unweighted", "positive", "mixed"):
                raise EvalError("distances: Method یکی از 'auto' و "
                                "'unweighted' و 'positive' و 'mixed' است")
            method = t.strip().lower()
            rest = rest[:-2]
        if len(rest) > 2:
            raise EvalError("distances: حداکثر مبدأ s و مقصد t داده می‌شود")
        D = all_pairs(A, method)
        if not rest:
            return D
        s = node_vec("distances", rest[0], n, "مبدأ s")
        if len(rest) == 1:
            return D[s, :] if len(s) > 1 else D[s[0], :].reshape(1, -1)
        t = node_vec("distances", rest[1], n, "مقصد t")
        return D[np.ix_(s, t)]

    def nearest(it, a):
        if len(a) != 3:
            raise EvalError("nearest سه ورودی می‌خواهد: "
                            "[nodes, dist] = nearest(A, s, d)")
        A = adj("nearest", a[0])
        n = len(A)
        s = node("nearest", a[1], n, "مبدأ s")
        d = float(H["scalar"](a[2]))
        if not np.isfinite(d) or d < 0:
            raise EvalError("nearest: d باید نامنفی و متناهی باشد")
        D = all_pairs(A, "auto")[s]
        hits = sorted((D[j], j) for j in range(n)
                      if j != s and D[j] <= d)
        return multi_out(it, [col([j + 1 for _, j in hits]),
                              col([dist for dist, _ in hits])])

    # ---------------------------------------------------------- degree etc
    def degree(it, a):
        if len(a) not in (1, 2):
            raise EvalError("degree: degree(A) یا degree(A, node)")
        A = adj("degree", a[0])
        n = len(A)
        M = und(A)
        deg = M.sum(axis=1).astype(float) \
            + 2.0 * (np.diag(A) != 0)
        if len(a) == 2:
            v = node("degree", a[1], n)
            return num(deg[v])
        return deg.reshape(-1, 1)

    def _indeg(it, a, which):
        name = "indegree" if which == "in" else "outdegree"
        if len(a) not in (1, 2):
            raise EvalError(f"{name}: {name}(A) یا {name}(A, node)")
        A = adj(name, a[0])
        n = len(A)
        mask = A != 0
        deg = (mask.sum(axis=0) if which == "in"
               else mask.sum(axis=1)).astype(float)
        if len(a) == 2:
            v = node(name, a[1], n)
            return num(deg[v])
        return deg.reshape(-1, 1)

    def indegree(it, a):
        return _indeg(it, a, "in")

    def outdegree(it, a):
        return _indeg(it, a, "out")

    def neighbors(it, a):
        if len(a) != 2:
            raise EvalError("neighbors دو ورودی می‌خواهد: neighbors(A, node)")
        A = adj("neighbors", a[0])
        v = node("neighbors", a[1], len(A))
        M = und(A)
        return col([j + 1 for j in range(len(A)) if M[v, j]])

    def successors(it, a):
        if len(a) != 2:
            raise EvalError("successors دو ورودی می‌خواهد: successors(A, node)")
        A = adj("successors", a[0])
        v = node("successors", a[1], len(A))
        return col([j + 1 for j in range(len(A)) if A[v, j] != 0])

    def predecessors(it, a):
        if len(a) != 2:
            raise EvalError("predecessors دو ورودی می‌خواهد: "
                            "predecessors(A, node)")
        A = adj("predecessors", a[0])
        v = node("predecessors", a[1], len(A))
        return col([j + 1 for j in range(len(A)) if A[j, v] != 0])

    def numnodes(it, a):
        if len(a) != 1:
            raise EvalError("numnodes یک ورودی می‌خواهد: numnodes(A)")
        return num(len(adj("numnodes", a[0])))

    def numedges(it, a):
        if len(a) < 1:
            raise EvalError("numedges: numedges(A) با گزینهٔ 'Directed'")
        A = adj("numedges", a[0])
        o = opts("numedges", a[1:], ["Directed"])
        symmetric = np.array_equal(A != 0, (A != 0).T)
        directed = flag("numedges", o, "Directed", not symmetric)
        if directed:
            return num(np.count_nonzero(A))
        M = und(A)
        return num(M.sum() // 2 + int(np.count_nonzero(np.diag(A))))

    def adjacency(it, a):
        if len(a) not in (1, 2):
            raise EvalError("adjacency: adjacency(A) یا "
                            "adjacency(A,'weighted')")
        A = adj("adjacency", a[0])
        if len(a) == 2:
            t = H["text_of"](a[1])
            if t is None or t.strip().lower() != "weighted":
                raise EvalError("adjacency: گزینهٔ دوم فقط 'weighted' است")
            return A.copy()
        return (A != 0).astype(float)

    def incidence(it, a):
        if len(a) != 1:
            raise EvalError("incidence یک ورودی می‌خواهد: incidence(A)")
        A = adj("incidence", a[0])
        n = len(A)
        mask = A != 0
        if np.array_equal(mask, mask.T):
            edges = [(i, j) for i in range(n) for j in range(i, n)
                     if mask[i, j]]
            B = np.zeros((n, len(edges)))
            for e, (i, j) in enumerate(edges):
                if i == j:
                    B[i, e] = 2.0
                else:
                    B[i, e] = B[j, e] = 1.0
            return B
        edges = [(i, j) for i in range(n) for j in range(n) if mask[i, j]]
        B = np.zeros((n, len(edges)))
        for e, (i, j) in enumerate(edges):
            if i != j:
                B[i, e] = -1.0
                B[j, e] = 1.0
        return B

    def laplacian(it, a):
        if len(a) != 1:
            raise EvalError("laplacian یک ورودی می‌خواهد: laplacian(A)")
        A = adj("laplacian", a[0])
        if not np.allclose(A, A.T, rtol=1e-9, atol=1e-12):
            raise EvalError("laplacian: A باید متقارن باشد (گراف بی‌جهت)")
        W = A.copy()
        np.fill_diagonal(W, 0.0)
        return np.diag(W.sum(axis=1)) - W

    def subgraph(it, a):
        if len(a) != 2:
            raise EvalError("subgraph دو ورودی می‌خواهد: subgraph(A, nodes)")
        A = adj("subgraph", a[0])
        nodes = node_vec("subgraph", a[1], len(A))
        return A[np.ix_(nodes, nodes)].copy()

    # ---------------------------------------------------------- traversal
    def bfsearch(it, a):
        if len(a) < 2:
            raise EvalError("bfsearch: bfsearch(A, s) با گزینهٔ 'Restart'")
        A = adj("bfsearch", a[0])
        n = len(A)
        s = node("bfsearch", a[1], n, "مبدأ s")
        o = opts("bfsearch", a[2:], ["Restart"])
        restart = flag("bfsearch", o, "Restart", False)
        adjl = succ(A)
        seen = [False] * n
        order = []
        starts = [s] + ([i for i in range(n) if i != s] if restart else [])
        for start in starts:
            if seen[start]:
                continue
            seen[start] = True
            dq = deque([start])
            while dq:
                u = dq.popleft()
                order.append(u)
                for v in adjl[u]:
                    if not seen[v]:
                        seen[v] = True
                        dq.append(v)
        return col([v + 1 for v in order])

    def dfsearch(it, a):
        if len(a) < 2:
            raise EvalError("dfsearch: dfsearch(A, s) با گزینهٔ 'Restart'")
        A = adj("dfsearch", a[0])
        n = len(A)
        s = node("dfsearch", a[1], n, "مبدأ s")
        o = opts("dfsearch", a[2:], ["Restart"])
        restart = flag("dfsearch", o, "Restart", False)
        adjl = succ(A)
        seen = [False] * n
        order = []
        starts = [s] + ([i for i in range(n) if i != s] if restart else [])
        for start in starts:
            if seen[start]:
                continue
            stack = [(start, 0)]
            seen[start] = True
            order.append(start)
            while stack:
                u, idx = stack[-1]
                if idx < len(adjl[u]):
                    stack[-1] = (u, idx + 1)
                    v = adjl[u][idx]
                    if not seen[v]:
                        seen[v] = True
                        order.append(v)
                        stack.append((v, 0))
                else:
                    stack.pop()
        return col([v + 1 for v in order])

    def allpaths(it, a):
        if len(a) < 3:
            raise EvalError("allpaths: allpaths(A, s, t) با گزینهٔ "
                            "'MaxNumPaths'")
        A = adj("allpaths", a[0])
        n = len(A)
        s = node("allpaths", a[1], n, "مبدأ s")
        t = node("allpaths", a[2], n, "مقصد t")
        o = opts("allpaths", a[3:], ["MaxNumPaths"])
        cap = None
        if "MaxNumPaths" in o:
            cap = float(H["scalar"](o["MaxNumPaths"]))
            if cap != int(cap) or cap < 1:
                raise EvalError("allpaths: MaxNumPaths عدد صحیح مثبت است")
            cap = int(cap)
        adjl = succ(A)
        paths = []

        def dfs(u, path, seen):
            if cap is not None and len(paths) >= cap:
                return
            if u == t and len(path) > 1:
                paths.append(list(path))
                return
            for v in adjl[u]:
                if v not in seen:
                    seen.add(v)
                    path.append(v)
                    dfs(v, path, seen)
                    path.pop()
                    seen.discard(v)

        import sys
        old = sys.getrecursionlimit()
        sys.setrecursionlimit(max(old, 4 * n + 100))
        try:
            dfs(s, [s], {s})
        finally:
            sys.setrecursionlimit(old)
        cells = [[row([v + 1 for v in p])] for p in paths]
        return multi_out(it, [CellArray(cells), num(len(paths))])

    # ---------------------------------------------------------- structure
    def condensation(it, a):
        if len(a) != 1:
            raise EvalError("condensation یک ورودی می‌خواهد: "
                            "[C, bins, sizes] = condensation(A)")
        A = adj("condensation", a[0])
        n = len(A)
        adjl = succ(A)
        # Kosaraju
        radj = [[] for _ in range(n)]
        for u in range(n):
            for v in adjl[u]:
                radj[v].append(u)
        seen = [False] * n
        order = []
        for s in range(n):
            if seen[s]:
                continue
            stack = [(s, 0)]
            seen[s] = True
            while stack:
                u, idx = stack[-1]
                if idx < len(adjl[u]):
                    stack[-1] = (u, idx + 1)
                    v = adjl[u][idx]
                    if not seen[v]:
                        seen[v] = True
                        stack.append((v, 0))
                else:
                    order.append(u)
                    stack.pop()
        bins = [0] * n
        comp = 0
        for s in reversed(order):
            if bins[s]:
                continue
            comp += 1
            dq = deque([s])
            bins[s] = comp
            while dq:
                u = dq.popleft()
                for v in radj[u]:
                    if not bins[v]:
                        bins[v] = comp
                        dq.append(v)
        remap, nxt = {}, 0
        for i in range(n):
            if bins[i] not in remap:
                nxt += 1
                remap[bins[i]] = nxt
            bins[i] = remap[bins[i]]
        C = np.zeros((nxt, nxt))
        for u in range(n):
            for v in adjl[u]:
                if bins[u] != bins[v]:
                    C[bins[u] - 1, bins[v] - 1] = 1.0
        sizes = [bins.count(k) for k in range(1, nxt + 1)]
        return multi_out(it, [C, row(bins), row(sizes)])

    def mincut(it, a):
        if len(a) != 3:
            raise EvalError("mincut سه ورودی می‌خواهد: "
                            "[mf, cs, ct] = mincut(A, s, t)")
        A = adj("mincut", a[0])
        n = len(A)
        if np.any(A < 0):
            raise EvalError("mincut: ظرفیت منفی نمی‌شود")
        s = node("mincut", a[1], n, "مبدأ s")
        t = node("mincut", a[2], n, "مقصد t")
        if s == t:
            raise EvalError("mincut: مبدأ و مقصد یکی نمی‌شود")
        # undirected capacities: each unordered pair one capacity
        cap = np.maximum(A, A.T)
        np.fill_diagonal(cap, 0.0)
        res = cap.copy()
        while True:
            parent = [-1] * n
            parent[s] = s
            dq = deque([s])
            while dq and parent[t] < 0:
                u = dq.popleft()
                for v in range(n):
                    if parent[v] < 0 and res[u, v] > 1e-12:
                        parent[v] = u
                        dq.append(v)
            if parent[t] < 0:
                break
            bottleneck = np.inf
            v = t
            while v != s:
                bottleneck = min(bottleneck, res[parent[v], v])
                v = parent[v]
            v = t
            while v != s:
                res[parent[v], v] -= bottleneck
                res[v, parent[v]] += bottleneck
                v = parent[v]
        seen = [False] * n
        seen[s] = True
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for v in range(n):
                if not seen[v] and res[u, v] > 1e-12:
                    seen[v] = True
                    dq.append(v)
        cs = [i + 1 for i in range(n) if seen[i]]
        ct = [i + 1 for i in range(n) if not seen[i]]
        mf = sum(cap[i, j] for i in range(n) if seen[i]
                 for j in range(n) if not seen[j])
        return multi_out(it, [num(mf), row(cs), row(ct)])

    def cyclebasis(it, a):
        if len(a) != 1:
            raise EvalError("cyclebasis یک ورودی می‌خواهد: cyclebasis(A)")
        A = adj("cyclebasis", a[0])
        n = len(A)
        M = und(A)
        adjl = [[j for j in range(n) if M[i, j]] for i in range(n)]
        parent = [-1] * n
        depth = [0] * n
        tree_edges = set()
        for s in range(n):
            if parent[s] != -1:
                continue
            parent[s] = s
            stack = [s]
            while stack:
                u = stack.pop()
                for v in adjl[u]:
                    if parent[v] == -1:
                        parent[v] = u
                        depth[v] = depth[u] + 1
                        tree_edges.add((min(u, v), max(u, v)))
                        stack.append(v)
        cycles = []
        for i in range(n):
            for j in range(i + 1, n):
                if M[i, j] and (i, j) not in tree_edges:
                    # tree path i..j via LCA on parent pointers
                    up_i, up_j = [], []
                    x, y = i, j
                    while depth[x] > depth[y]:
                        up_i.append(x)
                        x = parent[x]
                    while depth[y] > depth[x]:
                        up_j.append(y)
                        y = parent[y]
                    while x != y:
                        up_i.append(x)
                        up_j.append(y)
                        x, y = parent[x], parent[y]
                    cyc = up_i + [x] + list(reversed(up_j))
                    cycles.append(cyc)
        cells = [[row([v + 1 for v in c])] for c in cycles]
        info = StructArray(
            ["NumCycles", "NumNodes", "NumEdges"],
            [[{"NumCycles": num(len(cycles)), "NumNodes": num(n),
               "NumEdges": num(int(M.sum() // 2))}]])
        return multi_out(it, [CellArray(cells), info])

    def isisomorphic(it, a):
        if len(a) != 2:
            raise EvalError("isisomorphic دو ورودی می‌خواهد: "
                            "isisomorphic(A, B)")
        A = adj("isisomorphic", a[0])
        B = adj("isisomorphic", a[1])
        if len(A) != len(B):
            return H["logical_scalar"](False)
        n = len(A)
        PA, PB = A != 0, B != 0
        if PA.sum() != PB.sum():
            return H["logical_scalar"](False)
        sig_a = sorted(zip(PA.sum(axis=1).tolist(),
                           PA.sum(axis=0).tolist(),
                           np.diag(PA).tolist()))
        sig_b = sorted(zip(PB.sum(axis=1).tolist(),
                           PB.sum(axis=0).tolist(),
                           np.diag(PB).tolist()))
        if sig_a != sig_b:
            return H["logical_scalar"](False)
        order = sorted(range(n),
                       key=lambda i: -(PA[i].sum() + PA[:, i].sum()))
        mapping = [-1] * n
        used = [False] * n

        def consistent(u, v):
            if PA[u, u] != PB[v, v]:
                return False
            for w in range(n):
                if mapping[w] >= 0:
                    if PA[u, w] != PB[v, mapping[w]]:
                        return False
                    if PA[w, u] != PB[mapping[w], v]:
                        return False
            return True

        def dfs(k):
            if k == n:
                return True
            u = order[k]
            for v in range(n):
                if not used[v] and PA[u].sum() == PB[v].sum() \
                        and PA[:, u].sum() == PB[:, v].sum() \
                        and consistent(u, v):
                    mapping[u] = v
                    used[v] = True
                    if dfs(k + 1):
                        return True
                    mapping[u] = -1
                    used[v] = False
            return False

        return H["logical_scalar"](dfs(0))

    # ---------------------------------------------------------- builders
    def _edge_lists(name, a, directed):
        """graph/digraph forms -> adjacency matrix."""
        if len(a) == 1 or (len(a) == 2 and H["text_of"](a[1]) is not None):
            A = adj(name, a[0])
            if len(a) == 2:
                t = H["text_of"](a[1]).strip().lower()
                if t not in ("omitselfloops", "omit-self-loops"):
                    raise EvalError(f"{name}: گزینهٔ '{t}' شناخته نیست")
                np.fill_diagonal(A, 0.0)
            if not directed and not np.allclose(
                    A, A.T, rtol=1e-9, atol=1e-12):
                raise EvalError(f"{name}: ماتریس مجاورت گراف بی‌جهت "
                                "باید متقارن باشد")
            return A
        if not 2 <= len(a) <= 4:
            raise EvalError(f"{name}: {name}(A) یا {name}(s, t) یا "
                            f"{name}(s, t, w) یا {name}(s, t, w, n)")
        s_raw = np.asarray(H["as_array"](a[0]), dtype=float).ravel()
        t_raw = np.asarray(H["as_array"](a[1]), dtype=float).ravel()
        if s_raw.size == 0 or s_raw.size != t_raw.size \
                or np.any(s_raw != np.floor(s_raw)) \
                or np.any(t_raw != np.floor(t_raw)) \
                or np.any(s_raw < 1) or np.any(t_raw < 1):
            raise EvalError(f"{name}: s و t بردارهای هم‌اندازهٔ شمارهٔ "
                            "گرهٔ مثبت‌اند")
        if len(a) >= 3 and H["text_of"](a[2]) is None:
            w = np.asarray(H["as_array"](a[2]), dtype=float).ravel()
            if w.size == 1:
                w = np.full(s_raw.size, w[0])
            if w.size != s_raw.size or not np.all(np.isfinite(w)):
                raise EvalError(f"{name}: w وزن هر یال است (اسکالر یا "
                                "هم‌اندازهٔ s)")
        else:
            w = np.ones(s_raw.size)
        n = int(max(s_raw.max(), t_raw.max()))
        if len(a) == 4:
            n_given = float(H["scalar"](a[3]))
            if n_given != int(n_given) or n_given < n:
                raise EvalError(f"{name}: n شمار گره‌هاست و از بزرگ‌ترین "
                                "شمارهٔ یال کمتر نمی‌شود")
            n = int(n_given)
        A = np.zeros((n, n))
        for u, v, wt in zip(s_raw, t_raw, w):
            u, v = int(u) - 1, int(v) - 1
            A[u, v] += wt
            if not directed and u != v:
                A[v, u] += wt
        return A

    def graph(it, a):
        return _edge_lists("graph", a, directed=False)

    def digraph(it, a):
        return _edge_lists("digraph", a, directed=True)

    # ---------------------------------------------------------- mutators
    def addedge(it, a):
        if len(a) not in (3, 4):
            raise EvalError("addedge: addedge(A, s, t) یا addedge(A, s, t, w)")
        A = adj("addedge", a[0]).copy()
        n = len(A)
        ss = node_vec("addedge", a[1], n, "سرهای s")
        ts = node_vec("addedge", a[2], n, "سرهای t")
        if len(ss) != len(ts):
            raise EvalError("addedge: s و t هم‌اندازه‌اند")
        if len(a) == 4:
            w = np.asarray(H["as_array"](a[3]), dtype=float).ravel()
            if w.size == 1:
                w = np.full(len(ss), w[0])
            if w.size != len(ss) or not np.all(np.isfinite(w)):
                raise EvalError("addedge: w اسکالر یا هم‌اندازهٔ s است")
        else:
            w = np.ones(len(ss))
        for u, v, wt in zip(ss, ts, w):
            A[u, v] = wt
            A[v, u] = wt
        return A

    def rmedge(it, a):
        if len(a) != 3:
            raise EvalError("rmedge سه ورودی می‌خواهد: rmedge(A, s, t)")
        A = adj("rmedge", a[0]).copy()
        n = len(A)
        ss = node_vec("rmedge", a[1], n, "سرهای s")
        ts = node_vec("rmedge", a[2], n, "سرهای t")
        if len(ss) != len(ts):
            raise EvalError("rmedge: s و t هم‌اندازه‌اند")
        for u, v in zip(ss, ts):
            A[u, v] = 0.0
            A[v, u] = 0.0
        return A

    def addnode(it, a):
        if len(a) not in (1, 2):
            raise EvalError("addnode: addnode(A) یا addnode(A, n)")
        A = adj("addnode", a[0])
        k = 1
        if len(a) == 2:
            k = float(H["scalar"](a[1]))
            if k != int(k) or k < 1:
                raise EvalError("addnode: n شمار گره‌های تازه و مثبت است")
            k = int(k)
        B = np.zeros((len(A) + k, len(A) + k))
        B[:len(A), :len(A)] = A
        return B

    def rmnode(it, a):
        if len(a) != 2:
            raise EvalError("rmnode دو ورودی می‌خواهد: rmnode(A, nodes)")
        A = adj("rmnode", a[0])
        drop = set(node_vec("rmnode", a[1], len(A)))
        keep = [i for i in range(len(A)) if i not in drop]
        if not keep:
            raise EvalError("rmnode: همهٔ گره‌ها حذف نمی‌شوند")
        return A[np.ix_(keep, keep)].copy()

    def findedge(it, a):
        if len(a) != 3:
            raise EvalError("findedge سه ورودی می‌خواهد: findedge(A, s, t)")
        A = adj("findedge", a[0])
        s = node("findedge", a[1], len(A), "مبدأ s")
        t = node("findedge", a[2], len(A), "مقصد t")
        return num(A[s, t])

    def inedges(it, a):
        if len(a) != 2:
            raise EvalError("inedges دو ورودی می‌خواهد: inedges(A, node)")
        A = adj("inedges", a[0])
        v = node("inedges", a[1], len(A))
        rows = [[u + 1, v + 1] for u in range(len(A)) if A[u, v] != 0]
        return np.array(rows, dtype=float) if rows else np.empty((0, 2))

    def outedges(it, a):
        if len(a) != 2:
            raise EvalError("outedges دو ورودی می‌خواهد: outedges(A, node)")
        A = adj("outedges", a[0])
        v = node("outedges", a[1], len(A))
        rows = [[v + 1, u + 1] for u in range(len(A)) if A[v, u] != 0]
        return np.array(rows, dtype=float) if rows else np.empty((0, 2))

    cat = "گراف و بهینه‌سازی"
    conv = ("در تراز گراف همان ماتریس مجاورت A است: A(i,j) ناصفر یعنی "
            "یال i به j با آن وزن و 0 یعنی یالی نیست. ")
    return {
        "graph": (graph,
                  "A = graph(s, t, w, n) یا graph(A)\n" + conv +
                  "graph ماتریس مجاورت گراف بی‌جهت را از فهرست یال‌ها "
                  "(s,t) با وزن‌های w (پیش‌فرض 1) و n گره می‌سازد؛ "
                  "یال‌های موازی جمع می‌شوند. graph(A) ماتریس متقارن "
                  "را وارسی و همان را برمی‌گرداند.\n"
                  "مثال: A = graph([1 2],[2 3],[5 7])",
                  (-1, 1), cat),
        "digraph": (digraph,
                    "A = digraph(s, t, w, n) یا digraph(A)\n" + conv +
                    "digraph ماتریس مجاورت گراف جهت‌دار را از فهرست "
                    "کمان‌ها (s,t) با وزن‌های w (پیش‌فرض 1) و n گره "
                    "می‌سازد؛ کمان‌های موازی جمع می‌شوند.\n"
                    "مثال: A = digraph([1 2],[2 3],[5 7])",
                    (-1, 1), cat),
        "distances": (distances,
                      "d = distances(A) یا distances(A,s) یا "
                      "distances(A,s,t) با 'Method'\n" + conv +
                      "فاصلهٔ کوتاه‌ترین مسیر همهٔ جفت‌ها (Inf یعنی "
                      "دسترس‌ناپذیر). Method یکی از 'auto' (پیش‌فرض)، "
                      "'unweighted' (شمار گام)، 'positive' (دایکسترا؛ "
                      "وزن منفی خطاست) و 'mixed' (بلمن–فورد/فلوید؛ "
                      "چرخهٔ منفی خطاست) است.\n"
                      "مثال: d = distances([0 2 9; 2 0 1; 9 1 0])",
                      (-1, 1), cat),
        "nearest": (nearest,
                    "[nodes, dist] = nearest(A, s, d)\n" + conv +
                    "گره‌هایی (جز s) که فاصله‌شان از s حداکثر d است، "
                    "به ترتیب فاصلهٔ صعودی؛ dist فاصلهٔ هر یک است.\n"
                    "مثال: nodes = nearest([0 1 9; 1 0 1; 9 1 0],1,2)",
                    (3, 2), cat),
        "degree": (degree,
                   "deg = degree(A) یا degree(A, node)\n" + conv +
                   "درجهٔ هر گره در خوانش بی‌جهت؛ حلقهٔ خودی دو تا "
                   "شمرده می‌شود. خروجی ستونی است.\n"
                   "مثال: deg = degree([0 1 0; 1 0 1; 0 1 0])",
                   (-1, 1), cat),
        "indegree": (indegree,
                     "deg = indegree(A) یا indegree(A, node)\n" + conv +
                     "درجهٔ ورودی هر گره (حلقهٔ خودی یک ورودی است).\n"
                     "مثال: deg = indegree([0 1; 0 0])",
                     (-1, 1), cat),
        "outdegree": (outdegree,
                      "deg = outdegree(A) یا outdegree(A, node)\n" + conv +
                      "درجهٔ خروجی هر گره (حلقهٔ خودی یک خروجی است).\n"
                      "مثال: deg = outdegree([0 1; 0 0])",
                      (-1, 1), cat),
        "neighbors": (neighbors,
                      "nb = neighbors(A, node)\n" + conv +
                      "همسایه‌های بی‌جهت گره، ستونی و صعودی.\n"
                      "مثال: nb = neighbors([0 1 0; 1 0 1; 0 1 0],2)",
                      (2, 1), cat),
        "successors": (successors,
                       "nb = successors(A, node)\n" + conv +
                       "جانشین‌های جهت‌دار گره (سر کمان‌های خروجی)، "
                       "ستونی و صعودی.\n"
                       "مثال: nb = successors([0 1 1; 0 0 1; 0 0 0],1)",
                       (2, 1), cat),
        "predecessors": (predecessors,
                         "nb = predecessors(A, node)\n" + conv +
                         "پیشین‌های جهت‌دار گره (سر کمان‌های ورودی)، "
                         "ستونی و صعودی.\n"
                         "مثال: nb = predecessors([0 1 1; 0 0 1; 0 0 0],3)",
                         (2, 1), cat),
        "bfsearch": (bfsearch,
                     "order = bfsearch(A, s) با گزینهٔ 'Restart'\n" + conv +
                     "پیمایش سطحی از s روی کمان‌های جهت‌دار (همسایه‌ها "
                     "به ترتیب صعودی)؛ 'Restart',true پس از اتمام، از "
                     "کوچک‌ترین گرهٔ ندیده ادامه می‌دهد. خروجی ستونی است.\n"
                     "مثال: order = bfsearch([0 1 1; 0 0 1; 0 0 0],1)",
                     (-1, 1), cat),
        "dfsearch": (dfsearch,
                     "order = dfsearch(A, s) با گزینهٔ 'Restart'\n" + conv +
                     "پیمایش عمقی پیش‌ترتیب از s روی کمان‌های جهت‌دار "
                     "(همسایه‌ها به ترتیب صعودی)؛ 'Restart',true از "
                     "گره‌های ندیده ادامه می‌دهد. خروجی ستونی است.\n"
                     "مثال: order = dfsearch([0 1 1; 0 0 1; 0 0 0],1)",
                     (-1, 1), cat),
        "numnodes": (numnodes,
                     "n = numnodes(A)\n" + conv + "شمار گره‌ها.\n"
                     "مثال: n = numnodes(eye(4))",
                     (1, 1), cat),
        "numedges": (numedges,
                     "m = numedges(A) با گزینهٔ 'Directed'\n" + conv +
                     "شمار یال‌ها: برای A متقارن شمار بی‌جهت (حلقهٔ "
                     "خودی یک یال) و برای نامتقارن شمار کمان‌ها؛ "
                     "'Directed',true/false خوانش را صریح می‌کند.\n"
                     "مثال: m = numedges([0 1 0; 1 0 1; 0 1 0])",
                     (-1, 1), cat),
        "adjacency": (adjacency,
                      "B = adjacency(A) یا adjacency(A,'weighted')\n" + conv +
                      "ماتریس مجاورت بی‌وزن (1 در جای یال)؛ با "
                      "'weighted' خود وزن‌ها برمی‌گردد.\n"
                      "مثال: B = adjacency([0 5; 0 0])",
                      (-1, 1), cat),
        "incidence": (incidence,
                      "B = incidence(A)\n" + conv +
                      "ماتریس وقوع: برای A متقارن هر ستون یک یال "
                      "بی‌جهت با 1 در دو سرش (حلقهٔ خودی 2) و برای "
                      "نامتقارن هر ستون یک کمان با ‎-1 در مبدأ و 1 در "
                      "مقصد است.\n"
                      "مثال: B = incidence([0 1 0; 1 0 1; 0 1 0])",
                      (1, 1), cat),
        "laplacian": (laplacian,
                      "L = laplacian(A)\n" + conv +
                      "لاپلاسی گراف بی‌جهت وزن‌دار: L = D - A با D "
                      "قطریِ مجموع وزن یال‌های هر گره (قطر A نادیده "
                      "گرفته می‌شود)؛ A باید متقارن باشد.\n"
                      "مثال: L = laplacian([0 1 0; 1 0 1; 0 1 0])",
                      (1, 1), cat),
        "subgraph": (subgraph,
                     "B = subgraph(A, nodes)\n" + conv +
                     "زیرگراف القایی روی گره‌های داده‌شده (زیرماتریس "
                     "متناظر، به همان ترتیب).\n"
                     "مثال: B = subgraph([0 1 9; 1 0 1; 9 1 0],[1 3])",
                     (2, 1), cat),
        "condensation": (condensation,
                         "[C, bins, sizes] = condensation(A)\n" + conv +
                         "چگالش مؤلفه‌های قویاً همبند: C مجاورت DAG "
                         "مؤلفه‌ها، bins(i) شمارهٔ مؤلفهٔ گرهٔ i و sizes "
                         "اندازهٔ هر مؤلفه است.\n"
                         "مثال: [C,bins] = condensation([0 1 0; 1 0 1; 0 0 0])",
                         (1, 3), cat),
        "allpaths": (allpaths,
                     "[paths, count] = allpaths(A, s, t) با گزینهٔ "
                     "'MaxNumPaths'\n" + conv +
                     "همهٔ مسیرهای سادهٔ s تا t در سلولی از بردار "
                     "گره‌ها؛ 'MaxNumPaths',k شمار را می‌بُرد.\n"
                     "مثال: paths = allpaths([0 1 1; 0 0 1; 0 0 0],1,3)",
                     (-1, 2), cat),
        "mincut": (mincut,
                   "[mf, cs, ct] = mincut(A, s, t)\n" + conv +
                   "برش کمینهٔ s-t گراف بی‌جهت با ظرفیت‌های A و "
                   "جریان بیشینهٔ متناظر mf؛ cs سمت s و ct سمت t "
                   "برش است و ظرفیت یال‌های میانشان mf است.\n"
                   "مثال: [mf,cs,ct] = mincut([0 3 2; 3 0 2; 2 2 0],1,3)",
                   (3, 3), cat),
        "cyclebasis": (cyclebasis,
                       "[cycles, info] = cyclebasis(A)\n" + conv +
                       "پایهٔ چرخهٔ بنیادی گراف بی‌جهت: هر یال غیر "
                       "درختی یک چرخه می‌دهد؛ شمارشان m-n+مؤلفه‌هاست "
                       "و هر چرخه فهرست گره‌هایش است.\n"
                       "مثال: cycles = cyclebasis([0 1 1; 1 0 1; 1 1 0])",
                       (1, 2), cat),
        "isisomorphic": (isisomorphic,
                         "tf = isisomorphic(A, B)\n" + conv +
                         "آیا دو گراف (الگوی ناصفر A و B) یکریخت‌اند؟ "
                         "وزن‌ها در یکریختی شمرده نمی‌شوند.\n"
                         "مثال: tf = isisomorphic([0 1 0; 1 0 1; 0 1 0],"
                         "[0 0 1; 0 0 1; 1 1 0])",
                         (2, 1), cat),
        "addedge": (addedge,
                    "B = addedge(A, s, t, w)\n" + conv +
                    "یال بی‌جهت s-t با وزن w (پیش‌فرض 1) را می‌افزاید "
                    "یا بازنویسی می‌کند؛ s و t و w می‌توانند بردار باشند.\n"
                    "مثال: B = addedge(zeros(3),1,3,7)",
                    (-1, 1), cat),
        "rmedge": (rmedge,
                   "B = rmedge(A, s, t)\n" + conv +
                   "یال بی‌جهت s-t را حذف می‌کند؛ s و t می‌توانند "
                   "بردار باشند.\n"
                   "مثال: B = rmedge([0 1; 1 0],1,2)",
                   (3, 1), cat),
        "addnode": (addnode,
                    "B = addnode(A, n)\n" + conv +
                    "n گرهٔ تنها به گراف می‌افزاید (پیش‌فرض 1).\n"
                    "مثال: B = addnode([0 1; 1 0],2)",
                    (-1, 1), cat),
        "rmnode": (rmnode,
                   "B = rmnode(A, nodes)\n" + conv +
                   "گره‌های داده‌شده و یال‌هایشان را حذف می‌کند؛ "
                   "شمارهٔ گره‌های باقی‌مانده فشرده می‌شود.\n"
                   "مثال: B = rmnode([0 1 9; 1 0 1; 9 1 0],2)",
                   (2, 1), cat),
        "findedge": (findedge,
                     "w = findedge(A, s, t)\n" + conv +
                     "وزن کمان s به t؛ 0 یعنی کمانی نیست. (در متلب "
                     "شمارهٔ یال برمی‌گردد؛ در تراز وزن یال است.)\n"
                     "مثال: w = findedge([0 5; 0 0],1,2)",
                     (3, 1), cat),
        "inedges": (inedges,
                    "E = inedges(A, node)\n" + conv +
                    "کمان‌های ورودی گره به صورت سطرهای [مبدأ مقصد].\n"
                    "مثال: E = inedges([0 1 1; 0 0 1; 0 0 0],3)",
                    (2, 1), cat),
        "outedges": (outedges,
                     "E = outedges(A, node)\n" + conv +
                     "کمان‌های خروجی گره به صورت سطرهای [مبدأ مقصد].\n"
                     "مثال: E = outedges([0 1 1; 0 0 1; 0 0 0],1)",
                     (2, 1), cat),
    }
