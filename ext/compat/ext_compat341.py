"""Plan-2 step 341 (Lane 1): graph defects D1-D13 from
fuzz338-fa.md (21519 mismatches / 94085 elements after
ext_fuzz338).  Every form already exact delegates to the
captured original; witnesses are scipy.sparse.csgraph, brute
force and the documented MathWorks contracts, checked in
test_compat341.py.

D1  centrality: 'indegree'/'outdegree'/'hubs'/'authorities'
    kinds (hubs/authorities are the singular vectors, sum 1),
    'Importance'/'Cost' edge vectors in findedge order,
    'FollowProbability'/'Tolerance'/'MaxIterations', and the
    undirected degree self-loop counts twice.  Legacy
    'Weights'/'Damping'/'Directed' stay.
D2  degree/indegree/outdegree take a node vector, column out.
D3  conncomp 'OutputForm','cell' (row cell of node rows).
D4  shortestpath(A,s,t,'Method',...) is the documented form:
    [path,d,edgepath], adjacency reading (0 = no edge),
    Method auto/unweighted/positive/mixed.  The plain legacy
    [dist,path,pred,info] weight-matrix form delegates.
D5  bfsearch/dfsearch event flags: single node event gives a
    node column, single edge event gives [s t] rows plus edge
    indices, several/'allevents' gives the Event/Node/Edge/
    EdgeIndex table.  'Restart' composes.
D6  graph(A,'upper'/'lower') mirrors the named triangle.
D7  findedge returns the edge INDEX (0 = none), vectorised,
    plus findedge(A) / findedge(A,idx) endpoint forms;
    rmedge(A,edgeID) removes by index.  Edge order: symmetric
    mask reads undirected (upper triangle incl. diagonal,
    row-major), otherwise directed row-major -- the order
    digraph itself sorts by (source, then target).
D8  subgraph(A,logicalMask).
D9  nearest(A,s,d,'Method',...).
D10 minspantree(A,'Type','forest'|'tree',...) is the
    documented form: [T,pred] (pred row, 0 = root / not in
    tree), 'Method','sparse'|'dense', 'Root',r; negative
    weights are real edges there.  Plain [T,total,...]
    delegates (0/Inf = no edge in both).
D11 toposort 'Order','stable'|'unstable'; a negative entry is
    an edge like any nonzero entry.
D12 [tf,p]=isisomorphic(A,B); the documented permutation
    name is isomorphism(A,B) -> p (column, [] if none) with
    [p,edgeperm] -- that is the one new builtin name.  The
    catalogue put the permutation on isisomorphic; MathWorks
    documents it on isomorphism, so both are served.
D13 floyd negative self-loop is a negative cycle (error);
    daglongestpath zero diagonal is no self-loop.  REJECTED:
    the minspantree zero-edge claim -- in the adjacency
    contract (MathWorks graph(A) and Taraz alike, and the
    scratch's own minspantree-total section vs scipy) 0 is
    no edge, so [0 0 5;0 0 1;5 1 0] totals 6, not 1.

Invalid input raises EvalError, never a raw Python error.
"""

import heapq
from collections import deque


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def delegate(name, it, a):
        return ORIG[name](it, list(a))

    def nout(it):
        return it._nout_stack[-1] if getattr(
            it, "_nout_stack", None) else 1

    # ---------- value helpers ----------
    def arr(v):
        if text_of(v) is not None:
            return None
        try:
            a = H["as_array"](v)
        except EvalError:
            return None
        return a if isinstance(a, np.ndarray) else None

    def text(v):
        t = text_of(v)
        return t if isinstance(t, str) else None

    def adj(name, v, allow_negative=True, allow_inf=False):
        a = arr(v)
        if a is None or a.ndim != 2 or a.shape[0] != a.shape[1] \
                or a.shape[0] == 0:
            err(name, "ماتریس مجاورت مربعی و ناتهی می‌خواهد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, "وزن‌ها باید حقیقی باشند")
            a = a.real
        a = np.asarray(a, dtype=float)
        if np.any(np.isnan(a)):
            err(name, "وزن NaN نمی‌شود")
        if not allow_inf and not np.all(np.isfinite(a)):
            err(name, "وزن‌ها باید متناهی باشند؛ نبود یال یعنی 0")
        if not allow_negative and np.any(a < 0):
            err(name, "وزن منفی در مجاورت نمی‌شود")
        return a

    def node_list(name, v, n, what="گره‌ها"):
        a = arr(v)
        if a is None or np.iscomplexobj(a) or a.size == 0:
            err(name, f"{what} بردار شمارهٔ گره است")
        a = np.asarray(a, dtype=float)
        if np.any(~np.isfinite(a)) or np.any(a != np.floor(a)) \
                or np.any(a < 1) or np.any(a > n):
            err(name, f"{what} عددهای صحیح میان 1 و {n}‌اند")
        return a

    def node1(name, v, n, what="گره"):
        a = node_list(name, v, n, what)
        if a.size != 1:
            err(name, f"{what} یک شمارهٔ گره است")
        return int(a.ravel()[0]) - 1

    def scalar_num(name, v, what):
        a = arr(v)
        if a is None or a.size != 1 or np.iscomplexobj(a):
            err(name, f"{what} عدد اسکالر است")
        return float(np.real(a.ravel()[0]))

    def flag_val(name, v, key):
        t = text(v)
        if t is not None:
            if t.strip().lower() in ("true", "on", "yes"):
                return True
            if t.strip().lower() in ("false", "off", "no"):
                return False
            err(name, f"{key} باید true یا false باشد")
        return scalar_num(name, v, key) != 0

    def col(vals):
        return np.array(vals, dtype=float).reshape(-1, 1)

    def num(x):
        return np.array([[float(x)]])

    # ---------- edge enumeration (findedge order) ----------
    def is_symmetric_mask(A):
        M = A != 0
        return bool(np.array_equal(M, M.T))

    def edge_list(A, directed=None):
        """[(i,j)] 0-based.  Undirected reading: upper triangle
        incl. diagonal, row-major.  Directed: row-major."""
        n = len(A)
        if directed is None:
            directed = not is_symmetric_mask(A)
        if directed:
            return [(i, j) for i in range(n) for j in range(n)
                    if A[i, j] != 0]
        return [(i, j) for i in range(n) for j in range(i, n)
                if A[i, j] != 0 or A[j, i] != 0]

    def edge_index_map(A, directed=None):
        edges = edge_list(A, directed)
        if directed is None:
            directed = not is_symmetric_mask(A)
        idx = {}
        for k, (i, j) in enumerate(edges):
            idx[(i, j)] = k + 1
            if not directed:
                idx[(j, i)] = k + 1
        return edges, idx

    # ---------- shortest paths on adjacency reading ----------
    def method_of(name, rest):
        """Pop a trailing 'Method',value pair; return
        (method or None, remaining args)."""
        if len(rest) >= 2 and text(rest[-2]) is not None \
                and text(rest[-2]).strip().lower() == "method":
            t = text(rest[-1])
            if t is None:
                err(name, "Method رشته است")
            m = t.strip().lower()
            m = {"dijkstra": "positive",
                 "bellman": "mixed"}.get(m, m)
            if m not in ("auto", "unweighted", "positive",
                         "mixed"):
                err(name, "Method یکی از 'auto' و 'unweighted' "
                          "و 'positive' و 'mixed' است")
            return m, list(rest[:-2])
        return None, list(rest)

    def sssp(name, A, s, method):
        """Distances + predecessors from s; A(i,j)~=0 is an
        edge of weight A(i,j) (self-loops kept for the
        negative-cycle check)."""
        n = len(A)
        mask = A != 0
        has_neg = bool(np.any(A[mask] < 0))
        if method == "positive" and has_neg:
            err(name, "روش 'positive' وزن منفی نمی‌پذیرد؛ "
                      "'mixed' را به کار ببر")
        dist = np.full(n, np.inf)
        pred = [-1] * n
        dist[s] = 0.0
        if method == "unweighted":
            dq = deque([s])
            while dq:
                u = dq.popleft()
                for v in range(n):
                    if u != v and mask[u, v] \
                            and not np.isfinite(dist[v]):
                        dist[v] = dist[u] + 1
                        pred[v] = u
                        dq.append(v)
        elif has_neg:  # mixed / auto with negatives
            for _ in range(n - 1):
                changed = False
                for u in range(n):
                    if not np.isfinite(dist[u]):
                        continue
                    for v in range(n):
                        if mask[u, v] and dist[u] + A[u, v] \
                                < dist[v] - 1e-12:
                            dist[v] = dist[u] + A[u, v]
                            pred[v] = u
                            changed = True
                if not changed:
                    break
            for u in range(n):
                for v in range(n):
                    if mask[u, v] and np.isfinite(dist[u]) \
                            and dist[u] + A[u, v] < dist[v] - 1e-9:
                        err(name, "چرخهٔ منفی دست‌یافتنی از مبدأ "
                                  "هست و کوتاه‌ترین مسیر "
                                  "تعریف نمی‌شود")
        else:
            pq = [(0.0, s)]
            done = [False] * n
            while pq:
                d, u = heapq.heappop(pq)
                if done[u]:
                    continue
                done[u] = True
                for v in range(n):
                    if u != v and mask[u, v] \
                            and d + A[u, v] < dist[v] - 1e-12:
                        dist[v] = d + A[u, v]
                        pred[v] = u
                        heapq.heappush(pq, (dist[v], v))
        return dist, pred

    # ---------- D1: centrality ----------
    CENT_NEW_OPTS = ("importance", "cost", "followprobability",
                     "tolerance", "maxiterations")
    CENT_NEW_KINDS = ("indegree", "outdegree", "hubs",
                      "authorities")

    def _edge_weights(name, A, vec, directed, what):
        """Importance/Cost vector -> (W matrix of per-edge
        values on the edge mask, is_node_vector).  Documented
        length is the edge count in findedge order; a scalar
        broadcasts; an n-vector is read as node weights
        (Taraz extension, scratch338 form)."""
        n = len(A)
        a = arr(vec)
        if a is None or np.iscomplexobj(a) or a.size == 0:
            err(name, f"{what} بردار وزن یال‌هاست")
        a = np.asarray(a, dtype=float).ravel()
        if np.any(~np.isfinite(a)):
            err(name, f"{what} باید متناهی باشد")
        edges = edge_list(A, directed)
        if a.size == 1:
            a = np.full(len(edges), a[0])
        if a.size == len(edges):
            W = np.zeros((n, n))
            for (i, j), w in zip(edges, a):
                W[i, j] = w
                if not directed:
                    W[j, i] = w
            return W, False
        if a.size == n:
            return a, True
        err(name, f"{what} برداری به طول شمار یال‌ها "
                  f"({len(edges)}) است")

    def centrality_fn(it, a):
        name = "centrality"
        if len(a) < 2 or text(a[1]) is None:
            return delegate(name, it, a)
        kind = text(a[1]).strip().lower()
        opt_names = []
        for i in range(2, len(a) - 1, 2):
            t = text(a[i])
            opt_names.append(t.strip().lower() if t else None)
        has_new = kind in CENT_NEW_KINDS or any(
            o in CENT_NEW_OPTS for o in opt_names)
        if not has_new:
            if kind == "degree":
                # only the undirected self-loop form is wrong
                A = arr(a[0])
                directed_opt = any(
                    o == "directed" for o in opt_names)
                if A is not None and A.ndim == 2 \
                        and A.shape[0] == A.shape[1] \
                        and np.any(np.diag(np.asarray(
                            A, dtype=float)) != 0) \
                        and not directed_opt:
                    pass  # fall through to the fixed form
                else:
                    return delegate(name, it, a)
            else:
                return delegate(name, it, a)
        A = adj(name, a[0], allow_negative=False)
        n = len(A)
        opts = H["name_value"](name, list(a[2:]), [
            "Directed", "Damping", "Weights", "Importance",
            "Cost", "FollowProbability", "Tolerance",
            "MaxIterations"])
        directed = flag_val(name, opts["Directed"], "Directed") \
            if "Directed" in opts else False
        use_weights = flag_val(name, opts["Weights"], "Weights") \
            if "Weights" in opts else True
        kinds = ("degree", "indegree", "outdegree", "closeness",
                 "incloseness", "outcloseness", "betweenness",
                 "eigenvector", "pagerank", "hubs",
                 "authorities")
        if kind not in kinds:
            err(name, f"گونهٔ '{kind}' شناخته نیست")
        if "Cost" in opts and kind not in (
                "closeness", "incloseness", "outcloseness",
                "betweenness"):
            err(name, "'Cost' فقط برای closeness و "
                      "betweenness است")
        if "Importance" in opts and kind in (
                "closeness", "incloseness", "outcloseness",
                "betweenness"):
            err(name, "'Importance' برای این گونه نیست؛ "
                      "'Cost' را به کار ببر")
        if "FollowProbability" in opts and kind != "pagerank":
            err(name, "'FollowProbability' فقط برای pagerank "
                      "است")
        tol = scalar_num(name, opts["Tolerance"], "Tolerance") \
            if "Tolerance" in opts else 1e-6
        if tol <= 0:
            err(name, "Tolerance مثبت است")
        maxit = scalar_num(name, opts["MaxIterations"],
                           "MaxIterations") \
            if "MaxIterations" in opts else 10000
        if maxit < 1 or maxit != int(maxit):
            err(name, "MaxIterations عدد صحیح مثبت است")
        maxit = int(maxit)
        dir_kind = kind in ("indegree", "outdegree", "hubs",
                            "authorities")
        eff_directed = directed or dir_kind
        imp = None
        imp_node = False
        if "Importance" in opts:
            imp, imp_node = _edge_weights(
                name, A, opts["Importance"], eff_directed,
                "Importance")
            vals = imp if imp_node else imp[A != 0]
            if np.any(vals < 0):
                err(name, "Importance نامنفی است")
        cost = None
        cost_node = False
        if "Cost" in opts:
            cost, cost_node = _edge_weights(
                name, A, opts["Cost"], eff_directed, "Cost")
            vals = cost if cost_node else cost[A != 0]
            if np.any(vals < 0) or (kind == "betweenness"
                                    and np.any(vals == 0)):
                err(name, "Cost نامنفی است (برای betweenness "
                          "مثبت)")

        def weighted_adj():
            """Adjacency carrying Importance (or legacy
            weights) for eigenvector/pagerank/hubs."""
            if imp is not None:
                if imp_node:
                    return (A != 0) * imp[None, :]
                return imp.copy()
            return A.copy() if use_weights \
                else (A != 0).astype(float)

        if kind in ("degree", "indegree", "outdegree"):
            if imp is not None and not imp_node:
                W = imp
                if kind == "degree" and not directed:
                    out = W.sum(axis=1) + np.diag(W)
                elif kind == "indegree":
                    out = W.sum(axis=0)
                elif kind == "outdegree":
                    out = W.sum(axis=1)
                else:  # degree, directed reading
                    out = W.sum(axis=1) + W.sum(axis=0)
            else:
                M = A != 0
                if kind == "indegree":
                    out = M.sum(axis=0).astype(float)
                elif kind == "outdegree":
                    out = M.sum(axis=1).astype(float)
                elif directed:
                    out = (M.sum(axis=1)
                           + M.sum(axis=0)).astype(float)
                else:
                    U = M | M.T
                    np.fill_diagonal(U, False)
                    out = U.sum(axis=1).astype(float) \
                        + 2.0 * np.diag(M)
                if imp_node:
                    out = out * imp
            return col(out)

        if kind in ("hubs", "authorities"):
            W = weighted_adj()
            if not np.any(W):
                return col(np.full(n, 1.0 / n))
            # principal singular vectors; sum normalised to 1
            try:
                U, S, Vt = np.linalg.svd(W)
            except np.linalg.LinAlgError:
                err(name, "تجزیهٔ مقدار تکین همگرا نشد")
            v = np.abs(U[:, 0]) if kind == "hubs" \
                else np.abs(Vt[0, :])
            if v.sum() == 0:
                return col(np.full(n, 1.0 / n))
            return col(v / v.sum())

        if kind == "pagerank":
            d = None
            if "FollowProbability" in opts:
                d = scalar_num(name, opts["FollowProbability"],
                               "FollowProbability")
            if "Damping" in opts:
                d2 = scalar_num(name, opts["Damping"], "Damping")
                if d is not None and abs(d - d2) > 1e-12:
                    err(name, "'FollowProbability' و 'Damping' "
                              "ناسازگارند")
                d = d2
            if d is None:
                d = 0.85
            if not 0 < d < 1:
                err(name, "FollowProbability میان 0 و 1 است")
            W = weighted_adj()
            M = W if directed else np.maximum(W, W.T)
            np.fill_diagonal(M, 0.0)
            out_deg = M.sum(axis=1)
            P = np.where(out_deg[:, None] > 0,
                         M / np.maximum(out_deg, 1e-300)[:, None],
                         1.0 / n)
            x = np.ones(n) / n
            for _ in range(maxit):
                y = (1 - d) / n + d * (P.T @ x)
                if np.linalg.norm(y - x, 1) < min(tol, 1e-14) \
                        or np.linalg.norm(y - x, 1) < 1e-14:
                    x = y
                    break
                x = y
            return col(x)

        if kind == "eigenvector":
            W = weighted_adj()
            M = W.T if directed else np.maximum(W, W.T)
            np.fill_diagonal(M, 0.0)
            if not M.any():
                err(name, "گراف بی‌یال مرکزیت بردارویژه ندارد")
            x = np.ones(n) / np.sqrt(n)
            for _ in range(maxit):
                y = M @ x + x
                y = y / np.linalg.norm(y)
                if np.linalg.norm(y - x) < 1e-13:
                    x = y
                    break
                x = y
            return col(np.abs(x))

        # closeness / betweenness with Cost (or legacy weights)
        if cost is not None:
            if cost_node:
                C = np.where(A != 0, cost[None, :], 0.0)
            else:
                C = cost.copy()
                C[A == 0] = 0.0
        else:
            C = A.copy() if use_weights \
                else (A != 0).astype(float)
        if kind in ("closeness", "incloseness", "outcloseness"):
            Cm = C.T if kind == "incloseness" else C
            if not directed and kind == "closeness":
                # undirected reading: an edge either way, cost
                # of the present direction (min if both)
                both = np.where((Cm != 0) & (Cm.T != 0),
                                np.minimum(Cm, Cm.T),
                                np.maximum(Cm, Cm.T))
                Cm = both
            out = np.zeros(n)
            for s in range(n):
                dist, _ = sssp(name, Cm, s, "positive")
                reach = [dist[i] for i in range(n)
                         if i != s and np.isfinite(dist[i])]
                if reach and sum(reach) > 0 and n > 1:
                    out[s] = (len(reach) / (n - 1)) * \
                        (len(reach) / sum(reach))
            return col(out)

        # betweenness, Brandes weighted
        adjl = [[] for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j and A[i, j] != 0 and C[i, j] > 0:
                    adjl[i].append((j, C[i, j]))
                    if not directed and A[j, i] == 0:
                        adjl[j].append((i, C[i, j]))
        cb = [0.0] * n
        for s in range(n):
            stack, pred = [], [[] for _ in range(n)]
            sigma = [0.0] * n
            sigma[s] = 1.0
            dist = [float("inf")] * n
            dist[s] = 0.0
            pq = [(0.0, s)]
            while pq:
                dcur, u = heapq.heappop(pq)
                if dcur > dist[u]:
                    continue
                stack.append(u)
                for w, wt in adjl[u]:
                    nd = dcur + wt
                    if nd < dist[w] - 1e-12:
                        dist[w] = nd
                        heapq.heappush(pq, (nd, w))
                        sigma[w] = sigma[u]
                        pred[w] = [u]
                    elif abs(nd - dist[w]) <= 1e-12:
                        sigma[w] += sigma[u]
                        pred[w].append(u)
            delta = [0.0] * n
            while stack:
                w = stack.pop()
                for u in pred[w]:
                    if sigma[w] > 0:
                        delta[u] += (sigma[u] / sigma[w]) \
                            * (1 + delta[w])
                if w != s:
                    cb[w] += delta[w]
        if n > 2:
            norm = (n - 1) * (n - 2)
            cb = [c / norm for c in cb]
        return col(cb)

    # ---------- D2: degree family node vector ----------
    def _degree_fn(name, which):
        def fn(it, a):
            if len(a) == 2:
                v = arr(a[1])
                if v is not None and v.size > 1:
                    A = adj(name, a[0])
                    n = len(A)
                    nodes = node_list(name, a[1], n)
                    M = A != 0
                    if which == "in":
                        deg = M.sum(axis=0).astype(float)
                    elif which == "out":
                        deg = M.sum(axis=1).astype(float)
                    else:
                        U = M | M.T
                        np.fill_diagonal(U, False)
                        deg = U.sum(axis=1).astype(float) \
                            + 2.0 * np.diag(M)
                    return col([deg[int(x) - 1]
                                for x in nodes.ravel()])
            return delegate(name, it, a)
        return fn

    # ---------- D3: conncomp OutputForm ----------
    def conncomp_fn(it, a):
        name = "conncomp"
        has_form = any(text(x) is not None
                       and text(x).strip().lower() == "outputform"
                       for x in a[1:])
        if not has_form:
            return delegate(name, it, a)
        if len(a) < 1:
            err(name, "conncomp(A) می‌خواهد")
        A = adj(name, a[0], allow_negative=False)
        opts = H["name_value"](name, list(a[1:]),
                               ["Type", "Directed", "OutputForm"])
        typ = opts.get("Type", "weak")
        if not isinstance(typ, str) \
                or typ.strip().lower() not in ("weak", "strong"):
            err(name, "Type یکی از 'weak' و 'strong' است")
        typ = typ.strip().lower()
        form = opts.get("OutputForm", "vector")
        if not isinstance(form, str) \
                or form.strip().lower() not in ("vector", "cell"):
            err(name, "OutputForm یکی از 'vector' و 'cell' است")
        form = form.strip().lower()
        n = len(A)
        M = A != 0
        if typ == "weak":
            succ = [[j for j in range(n)
                     if j != i and (M[i, j] or M[j, i])]
                    for i in range(n)]
            bins = [0] * n
            comp = 0
            for s in range(n):
                if bins[s]:
                    continue
                comp += 1
                dq = deque([s])
                bins[s] = comp
                while dq:
                    u = dq.popleft()
                    for w in succ[u]:
                        if not bins[w]:
                            bins[w] = comp
                            dq.append(w)
        else:
            succ = [[j for j in range(n) if j != i and M[i, j]]
                    for i in range(n)]
            radj = [[] for _ in range(n)]
            for u in range(n):
                for w in succ[u]:
                    radj[w].append(u)
            seen = [False] * n
            order = []
            for s in range(n):
                if seen[s]:
                    continue
                stack = [(s, 0)]
                seen[s] = True
                while stack:
                    u, idx = stack[-1]
                    if idx < len(succ[u]):
                        stack[-1] = (u, idx + 1)
                        w = succ[u][idx]
                        if not seen[w]:
                            seen[w] = True
                            stack.append((w, 0))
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
                    for w in radj[u]:
                        if not bins[w]:
                            bins[w] = comp
                            dq.append(w)
            remap, nxt = {}, 0
            for i in range(n):
                if bins[i] not in remap:
                    nxt += 1
                    remap[bins[i]] = nxt
                bins[i] = remap[bins[i]]
            comp = nxt
        sizes = [bins.count(k) for k in range(1, comp + 1)]
        if form == "cell":
            cells = [np.array([[i + 1 for i in range(n)
                                 if bins[i] == k]], dtype=float)
                     for k in range(1, comp + 1)]
            first = CellArray([cells])
        else:
            first = np.array([bins], dtype=float)
        return multi_out(it, [first,
                              np.array([sizes], dtype=float)])

    # ---------- D4: shortestpath Method form ----------
    def shortestpath_fn(it, a):
        name = "shortestpath"
        method, rest = method_of(name, list(a[1:])) \
            if len(a) >= 2 else (None, [])
        if method is None:
            return delegate(name, it, a)
        if len(rest) != 2:
            err(name, "shortestpath(A,s,t,'Method',...) "
                      "می‌خواهد")
        A = adj(name, a[0])
        n = len(A)
        s = node1(name, rest[0], n, "مبدأ s")
        t = node1(name, rest[1], n, "مقصد t")
        dist, pred = sssp(name, A, s, method)
        if np.isfinite(dist[t]):
            seq = [t]
            while seq[-1] != s:
                seq.append(pred[seq[-1]])
            seq.reverse()
            path = np.array([[x + 1 for x in seq]], dtype=float)
            _, idx = edge_index_map(A)
            epath = np.array(
                [[idx[(seq[k], seq[k + 1])]
                  for k in range(len(seq) - 1)]], dtype=float) \
                if len(seq) > 1 else np.empty((1, 0))
        else:
            path = np.empty((1, 0))
            epath = np.empty((1, 0))
        return multi_out(it, [path, num(dist[t]), epath])

    # ---------- D5: bfsearch / dfsearch events ----------
    EVENTS = ("startnode", "discovernode", "finishnode",
              "edgetonew", "edgetodiscovered", "edgetofinished",
              "allevents")

    def _search_fn(name, breadth):
        def fn(it, a):
            if len(a) < 2:
                return delegate(name, it, a)
            rest = list(a[2:])
            events = None
            if rest and text(rest[0]) is not None \
                    and text(rest[0]).strip().lower() in EVENTS:
                events = [text(rest[0]).strip().lower()]
                rest = rest[1:]
            elif rest and isinstance(rest[0], CellArray):
                ev = []
                ok = True
                for row in rest[0].data:
                    for cell in row:
                        t = text(cell)
                        if t is None or t.strip().lower() \
                                not in EVENTS:
                            ok = False
                        else:
                            ev.append(t.strip().lower())
                if ok and ev:
                    events = ev
                    rest = rest[1:]
            if events is None:
                return delegate(name, it, a)
            A = adj(name, a[0])
            n = len(A)
            s = node1(name, a[1], n, "مبدأ s")
            opts = H["name_value"](name, rest, ["Restart"])
            restart = flag_val(name, opts["Restart"],
                               "Restart") \
                if "Restart" in opts else False
            succ = [[j for j in range(n) if A[i, j] != 0]
                    for i in range(n)]
            _, eidx = edge_index_map(A)
            log = []  # (event, node or None, (u,v) or None)
            state = [0] * n  # 0 new, 1 discovered, 2 finished

            def classify(u, v):
                if state[v] == 0:
                    return "edgetonew"
                if state[v] == 1:
                    return "edgetodiscovered"
                return "edgetofinished"

            starts = [s] + ([i for i in range(n) if i != s]
                            if restart else [])
            if breadth:
                for start in starts:
                    if state[start]:
                        continue
                    log.append(("startnode", start, None))
                    state[start] = 1
                    log.append(("discovernode", start, None))
                    dq = deque([start])
                    while dq:
                        u = dq.popleft()
                        for v in succ[u]:
                            log.append((classify(u, v), None,
                                        (u, v)))
                            if state[v] == 0:
                                state[v] = 1
                                log.append(("discovernode", v,
                                            None))
                                dq.append(v)
                        state[u] = 2
                        log.append(("finishnode", u, None))
            else:
                import sys
                old = sys.getrecursionlimit()
                sys.setrecursionlimit(max(old, 4 * n + 100))
                try:
                    def dfs(u):
                        state[u] = 1
                        log.append(("discovernode", u, None))
                        for v in succ[u]:
                            log.append((classify(u, v), None,
                                        (u, v)))
                            if state[v] == 0:
                                dfs(v)
                        state[u] = 2
                        log.append(("finishnode", u, None))
                    for start in starts:
                        if state[start]:
                            continue
                        log.append(("startnode", start, None))
                        dfs(start)
                finally:
                    sys.setrecursionlimit(old)
            want = set(events)
            if "allevents" in want:
                want = set(EVENTS) - {"allevents"}
            rows = [r for r in log if r[0] in want]
            if len(events) == 1 and events[0] != "allevents":
                ev = events[0]
                if ev.startswith("edge"):
                    mat = np.array(
                        [[u + 1, v + 1] for _, _, (u, v)
                         in [(r[0], r[1], r[2]) for r in rows]],
                        dtype=float) if rows \
                        else np.empty((0, 2))
                    eids = col([eidx[(u, v)]
                                for _, _, (u, v) in rows])
                    return multi_out(it, [mat, eids])
                return col([node + 1 for _, node, _ in rows])
            ev_col = CellArray([[r[0]] for r in rows])
            node_col = col([r[1] + 1 if r[1] is not None
                            else np.nan for r in rows])
            edge_col = np.array(
                [[r[2][0] + 1, r[2][1] + 1] if r[2]
                 else [np.nan, np.nan] for r in rows],
                dtype=float) if rows else np.empty((0, 2))
            idx_col = col([eidx[r[2]] if r[2] else np.nan
                           for r in rows])
            return TableArray(
                ["Event", "Node", "Edge", "EdgeIndex"],
                [ev_col, node_col, edge_col, idx_col])
        return fn

    # ---------- D6: graph upper/lower ----------
    def graph_fn(it, a):
        name = "graph"
        if len(a) >= 2 and text(a[1]) is not None \
                and text(a[1]).strip().lower() in ("upper",
                                                   "lower"):
            A = adj(name, a[0])
            tri = np.triu(A) if text(a[1]).strip().lower() \
                == "upper" else np.tril(A)
            B = tri + tri.T - np.diag(np.diag(tri))
            for opt in a[2:]:
                t = text(opt)
                if t is None or t.strip().lower() not in (
                        "omitselfloops", "omit-self-loops"):
                    err(name, f"گزینهٔ '{t}' شناخته نیست")
                np.fill_diagonal(B, 0.0)
            return B
        return delegate(name, it, a)

    # ---------- D7: findedge index / rmedge by id ----------
    def findedge_fn(it, a):
        name = "findedge"
        if len(a) not in (1, 2, 3):
            err(name, "findedge(A) یا findedge(A,idx) یا "
                      "findedge(A,s,t) می‌خواهد")
        A = adj(name, a[0])
        n = len(A)
        edges, idx = edge_index_map(A)
        if len(a) == 1:
            return multi_out(it, [
                col([i + 1 for i, _ in edges]),
                col([j + 1 for _, j in edges])])
        if len(a) == 2:
            ids = node_list(name, a[1], max(len(edges), 1),
                            "شمارهٔ یال")
            if np.any(ids > len(edges)):
                err(name, "شمارهٔ یال بیرون از بازه است")
            sel = [edges[int(x) - 1] for x in ids.ravel()]
            return multi_out(it, [
                col([i + 1 for i, _ in sel]),
                col([j + 1 for _, j in sel])])
        ss = node_list(name, a[1], n, "سرهای s")
        ts = node_list(name, a[2], n, "سرهای t")
        if ss.size == 1 and ts.size > 1:
            ss = np.full(ts.shape, ss.ravel()[0])
        if ts.size == 1 and ss.size > 1:
            ts = np.full(ss.shape, ts.ravel()[0])
        if ss.shape != ts.shape:
            err(name, "s و t هم‌اندازه‌اند")
        out = np.zeros(ss.shape)
        for pos in np.ndindex(ss.shape):
            out[pos] = idx.get((int(ss[pos]) - 1,
                                int(ts[pos]) - 1), 0)
        return out

    def rmedge_fn(it, a):
        name = "rmedge"
        if len(a) == 2:
            A = adj(name, a[0]).copy()
            edges, _ = edge_index_map(A)
            ids = node_list(name, a[1], max(len(edges), 1),
                            "شمارهٔ یال")
            if np.any(ids > len(edges)):
                err(name, "شمارهٔ یال بیرون از بازه است")
            directed = not is_symmetric_mask(A)
            for x in ids.ravel():
                i, j = edges[int(x) - 1]
                A[i, j] = 0.0
                if not directed:
                    A[j, i] = 0.0
            return A
        return delegate(name, it, a)

    # ---------- D8: subgraph logical mask ----------
    def subgraph_fn(it, a):
        name = "subgraph"
        if len(a) == 2:
            v = a[1] if isinstance(a[1], np.ndarray) else None
            if v is not None and v.dtype == bool:
                A = adj(name, a[0])
                mask = v.ravel()
                if mask.size != len(A):
                    err(name, "ماسک منطقی به طول شمار گره‌هاست")
                keep = [i for i in range(len(A)) if mask[i]]
                return A[np.ix_(keep, keep)].copy() \
                    if keep else np.empty((0, 0))
        return delegate(name, it, a)

    # ---------- D9: nearest Method ----------
    def nearest_fn(it, a):
        name = "nearest"
        method, rest = method_of(name, list(a[1:])) \
            if len(a) >= 2 else (None, [])
        if method is None:
            return delegate(name, it, a)
        if len(rest) != 2:
            err(name, "nearest(A,s,d,'Method',...) می‌خواهد")
        A = adj(name, a[0])
        n = len(A)
        s = node1(name, rest[0], n, "مبدأ s")
        d = scalar_num(name, rest[1], "d")
        if not np.isfinite(d) or d < 0:
            err(name, "d باید نامنفی و متناهی باشد")
        dist, _ = sssp(name, A, s, method)
        hits = sorted((dist[j], j) for j in range(n)
                      if j != s and dist[j] <= d)
        return multi_out(it, [col([j + 1 for _, j in hits]),
                              col([x for x, _ in hits])])

    # ---------- D10: minspantree documented form ----------
    def minspantree_fn(it, a):
        name = "minspantree"
        if len(a) == 1:
            return delegate(name, it, a)
        A = adj(name, a[0], allow_inf=True)
        n = len(A)
        opts = H["name_value"](name, list(a[1:]),
                               ["Type", "Method", "Root"])
        typ = opts.get("Type", "tree")
        if not isinstance(typ, str) \
                or typ.strip().lower() not in ("tree", "forest"):
            err(name, "Type یکی از 'tree' و 'forest' است")
        typ = typ.strip().lower()
        meth = opts.get("Method", "dense")
        if not isinstance(meth, str) \
                or meth.strip().lower() not in ("sparse",
                                                "dense"):
            err(name, "Method یکی از 'sparse' و 'dense' است")
        meth = meth.strip().lower()
        root = node1(name, opts["Root"], n, "Root") \
            if "Root" in opts else 0
        # undirected edge weights: 0/Inf absent, negative real
        W = {}
        for i in range(n):
            for j in range(i + 1, n):
                cand = [A[i, j], A[j, i]]
                cand = [x for x in cand
                        if np.isfinite(x) and x != 0]
                if not cand:
                    continue
                if len(cand) == 2 and abs(cand[0] - cand[1]) \
                        > 1e-12:
                    err(name, "مجاورت بی‌جهت باید متقارن باشد؛ "
                              f"A({i+1},{j+1}) و "
                              f"A({j+1},{i+1}) نابرابرند")
                W[(i, j)] = cand[0]
        adjl = [[] for _ in range(n)]
        for (i, j), w in W.items():
            adjl[i].append((w, j))
            adjl[j].append((w, i))
        chosen = []  # (i,j,w)
        if meth == "sparse":  # Kruskal
            parent = list(range(n))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            for (i, j), w in sorted(W.items(),
                                    key=lambda kv: (kv[1],
                                                    kv[0])):
                if find(i) != find(j):
                    parent[find(i)] = find(j)
                    chosen.append((i, j, w))
        else:  # Prim, dense
            in_tree = [False] * n
            roots = [root] + [i for i in range(n) if i != root]
            for r in roots:
                if in_tree[r]:
                    continue
                in_tree[r] = True
                pq = [(w, r, j) for w, j in adjl[r]]
                heapq.heapify(pq)
                while pq:
                    w, u, v = heapq.heappop(pq)
                    if in_tree[v]:
                        continue
                    in_tree[v] = True
                    chosen.append((u, v, w))
                    for w2, j in adjl[v]:
                        if not in_tree[j]:
                            heapq.heappush(pq, (w2, v, j))
        if typ == "tree":
            # keep only the root's tree
            tree_adj = [[] for _ in range(n)]
            for i, j, w in chosen:
                tree_adj[i].append(j)
                tree_adj[j].append(i)
            keep = {root}
            dq = deque([root])
            while dq:
                u = dq.popleft()
                for v in tree_adj[u]:
                    if v not in keep:
                        keep.add(v)
                        dq.append(v)
            chosen = [e for e in chosen
                      if e[0] in keep and e[1] in keep]
        T = np.zeros((n, n))
        tree_adj = [[] for _ in range(n)]
        for i, j, w in chosen:
            T[i, j] = T[j, i] = w
            tree_adj[i].append(j)
            tree_adj[j].append(i)
        pred = [0] * n
        seen = [False] * n
        roots = [root] + [i for i in range(n) if i != root]
        for r in roots:
            if seen[r]:
                continue
            if typ == "tree" and r != root:
                continue
            seen[r] = True
            dq = deque([r])
            while dq:
                u = dq.popleft()
                for v in sorted(tree_adj[u]):
                    if not seen[v]:
                        seen[v] = True
                        pred[v] = u + 1
                        dq.append(v)
        return multi_out(it, [T, np.array([pred], dtype=float)])

    # ---------- D11: toposort Order / negative edge ----------
    def toposort_fn(it, a):
        name = "toposort"
        has_order = any(text(x) is not None
                        and text(x).strip().lower() == "order"
                        for x in a[1:])
        A0 = arr(a[0]) if a else None
        has_neg = A0 is not None and A0.ndim == 2 \
            and not np.iscomplexobj(A0) \
            and bool(np.any(np.asarray(A0, dtype=float) < 0))
        if not has_order and not has_neg:
            return delegate(name, it, a)
        A = adj(name, a[0], allow_inf=True)
        n = len(A)
        opts = H["name_value"](name, list(a[1:]), ["Order"])
        order_kind = opts.get("Order", "stable")
        if not isinstance(order_kind, str) \
                or order_kind.strip().lower() not in (
                    "stable", "unstable"):
            err(name, "Order یکی از 'stable' و 'unstable' است")
        order_kind = order_kind.strip().lower()
        if np.any(np.diag(A) != 0) and np.any(
                np.isfinite(np.diag(A)) & (np.diag(A) != 0)):
            err(name, "حلقهٔ خودی (قطر ناصفر) چرخه است")
        succ = [[j for j in range(n)
                 if j != i and A[i, j] != 0
                 and np.isfinite(A[i, j])]
                for i in range(n)]
        # Inf entry: legacy reading is an edge (phase 193)
        succ = [[j for j in range(n)
                 if j != i and (A[i, j] != 0)]
                for i in range(n)]
        indeg = [0] * n
        for i in range(n):
            for j in succ[i]:
                indeg[j] += 1
        level = [1] * n
        if order_kind == "stable":
            ready = [i for i in range(n) if indeg[i] == 0]
            heapq.heapify(ready)
            order = []
            while ready:
                u = heapq.heappop(ready)
                order.append(u)
                for v in succ[u]:
                    level[v] = max(level[v], level[u] + 1)
                    indeg[v] -= 1
                    if indeg[v] == 0:
                        heapq.heappush(ready, v)
        else:
            # DFS postorder, reversed
            state = [0] * n
            post = []

            def dfs(u):
                state[u] = 1
                for v in succ[u]:
                    if state[v] == 0:
                        dfs(v)
                state[u] = 2
                post.append(u)
            import sys
            old = sys.getrecursionlimit()
            sys.setrecursionlimit(max(old, 4 * n + 100))
            try:
                for s in range(n):
                    if state[s] == 0:
                        dfs(s)
            finally:
                sys.setrecursionlimit(old)
            order = post[::-1]
            pos = {node: k for k, node in enumerate(order)}
            if any(pos[i] > pos[j] for i in range(n)
                   for j in succ[i]):
                order = []  # cycle: fall through to error
            else:
                for u in order:
                    for v in succ[u]:
                        level[v] = max(level[v], level[u] + 1)
        if len(order) < n:
            stuck = [i + 1 for i in range(n) if indeg[i] > 0] \
                if order_kind == "stable" else \
                [i + 1 for i in range(n)]
            err(name, "گراف چرخه دارد و ترتیب توپولوژیک "
                      f"ندارد؛ گره‌های گرفتار: {stuck}")
        return multi_out(it, [
            np.array([[o + 1 for o in order]], dtype=float),
            np.array([[level[o] for o in order]], dtype=float)])

    # ---------- D12: isisomorphic perm / isomorphism ----------
    def _iso_mapping(name, A, B):
        """mapping[u in A] = v in B, or None.  Mask reading,
        as the legacy isisomorphic."""
        if len(A) != len(B):
            return None
        n = len(A)
        PA, PB = A != 0, B != 0
        if PA.sum() != PB.sum():
            return None
        sig_a = sorted(zip(PA.sum(axis=1).tolist(),
                           PA.sum(axis=0).tolist(),
                           np.diag(PA).tolist()))
        sig_b = sorted(zip(PB.sum(axis=1).tolist(),
                           PB.sum(axis=0).tolist(),
                           np.diag(PB).tolist()))
        if sig_a != sig_b:
            return None
        order = sorted(range(n),
                       key=lambda i: -(PA[i].sum()
                                       + PA[:, i].sum()))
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

        return mapping if dfs(0) else None

    def isisomorphic_fn(it, a):
        name = "isisomorphic"
        if nout(it) < 2:
            return delegate(name, it, a)
        if len(a) != 2:
            err(name, "isisomorphic(A,B) می‌خواهد")
        A = adj(name, a[0])
        B = adj(name, a[1])
        mapping = _iso_mapping(name, A, B)
        tf = H["logical_scalar"](mapping is not None)
        p = col([v + 1 for v in mapping]) \
            if mapping is not None else np.empty((0, 0))
        return multi_out(it, [tf, p])

    def isomorphism_fn(it, a):
        name = "isomorphism"
        if len(a) != 2:
            err(name, "isomorphism(A,B) می‌خواهد")
        A = adj(name, a[0])
        B = adj(name, a[1])
        mapping = _iso_mapping(name, A, B)
        if mapping is None:
            return multi_out(it, [np.empty((0, 0)),
                                  np.empty((0, 0))])
        p = col([v + 1 for v in mapping])
        edges_a, _ = edge_index_map(A)
        _, idx_b = edge_index_map(B)
        eperm = col([idx_b[(mapping[i], mapping[j])]
                     for i, j in edges_a])
        return multi_out(it, [p, eperm])

    # ---------- D13: floyd / daglongestpath diagonal ----------
    def floyd_fn(it, a):
        name = "floyd"
        if len(a) == 1:
            A = arr(a[0])
            if A is not None and A.ndim == 2 \
                    and A.shape[0] == A.shape[1] \
                    and not np.iscomplexobj(A):
                d = np.diag(np.asarray(A, dtype=float))
                if np.any(d < 0):
                    err(name, "چرخهٔ منفی هست (خودحلقهٔ منفی)؛ "
                              "کوتاه‌ترین مسیر کران ندارد")
        return delegate(name, it, a)

    def daglongestpath_fn(it, a):
        name = "daglongestpath"
        if len(a) in (1, 3):
            A = arr(a[0])
            if A is not None and A.ndim == 2 \
                    and A.shape[0] == A.shape[1] \
                    and not np.iscomplexobj(A):
                A = np.asarray(A, dtype=float)
                if np.any(np.diag(A) == 0):
                    B = A.copy()
                    d = np.diag(B).copy()
                    d[d == 0] = np.inf
                    np.fill_diagonal(B, d)
                    return delegate(name, it, [B] + list(a[1:]))
        return delegate(name, it, a)

    # ---------- registration ----------
    def entry(name, fn, note=None, arity=None):
        help_text = HELP.get(name, name)
        if note:
            help_text = help_text + "\n" + note
        return (fn, help_text,
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "گراف و بهینه‌سازی"))

    return {
        "centrality": entry(
            "centrality", centrality_fn,
            "گونه‌های 'indegree' و 'outdegree' و 'hubs' و "
            "'authorities' نیز هست (جمع hubs/authorities یک "
            "است)؛ گزینه‌های مستند 'Importance' و 'Cost' "
            "بردار وزن یال‌ها به ترتیب findedge و "
            "'FollowProbability' برای pagerank نیز هست. "
            "خودحلقه در degree بی‌جهت دو شمرده می‌شود."),
        "degree": entry(
            "degree", _degree_fn("degree", "deg"),
            "بردار گره نیز می‌پذیرد: degree(A,[1 3]) ستونی "
            "برمی‌گردد."),
        "indegree": entry(
            "indegree", _degree_fn("indegree", "in"),
            "بردار گره نیز می‌پذیرد و ستونی برمی‌گردد."),
        "outdegree": entry(
            "outdegree", _degree_fn("outdegree", "out"),
            "بردار گره نیز می‌پذیرد و ستونی برمی‌گردد."),
        "conncomp": entry(
            "conncomp", conncomp_fn,
            "'OutputForm','cell' سلول مؤلفه‌ها را می‌دهد: "
            "bins{j} شمارهٔ گره‌های مؤلفهٔ j است."),
        "shortestpath": entry(
            "shortestpath", shortestpath_fn,
            "صورت مستند [path,d,edgepath] = "
            "shortestpath(A,s,t,'Method','unweighted') نیز "
            "هست؛ Method یکی از 'auto' و 'unweighted' و "
            "'positive' و 'mixed' و در این صورت 0 یعنی یالی "
            "نیست. صورت بی‌Method همان [dist,path,pred,info] "
            "قدیمی است."),
        "bfsearch": entry(
            "bfsearch", _search_fn("bfsearch", True),
            "پرچم رویداد نیز هست: bfsearch(A,s,'edgetonew') "
            "یال‌ها و bfsearch(A,s,'discovernode') گره‌ها و "
            "'allevents' جدول رویدادها را می‌دهد؛ خروجی دوم "
            "صورت یالی شمارهٔ یال‌هاست.",
            arity=(-1, 2)),
        "dfsearch": entry(
            "dfsearch", _search_fn("dfsearch", False),
            "پرچم رویداد نیز هست: dfsearch(A,s,'finishnode') "
            "و 'edgetonew' و 'allevents'؛ خروجی دوم صورت "
            "یالی شمارهٔ یال‌هاست.",
            arity=(-1, 2)),
        "graph": entry(
            "graph", graph_fn,
            "graph(A,'upper') و graph(A,'lower') مثلث نام‌برده "
            "را آینه می‌کند و ماتریس متقارن کامل می‌دهد."),
        "findedge": entry(
            "findedge", findedge_fn,
            "شمارهٔ یال برمی‌گردد (0 یعنی یالی نیست)، نه وزن: "
            "idx=findedge(A,s,t) و برداری هم می‌شود؛ "
            "[s,t]=findedge(A) سرهای همهٔ یال‌ها و "
            "[s,t]=findedge(A,idx) سرهای یال idx است. ترتیب "
            "یال‌ها سطری است (بی‌جهت: مثلث بالا با قطر).",
            arity=(-1, 2)),
        "rmedge": entry(
            "rmedge", rmedge_fn,
            "rmedge(A,edgeID) یال را با شماره‌اش حذف می‌کند؛ "
            "rmedge(A,s,t) نیز هست.",
            arity=(-1, 1)),
        "subgraph": entry(
            "subgraph", subgraph_fn,
            "ماسک منطقی نیز می‌پذیرد: "
            "subgraph(A,[true false true])."),
        "nearest": entry(
            "nearest", nearest_fn,
            "'Method' نیز هست: nearest(A,s,d,'Method',"
            "'unweighted')."),
        "minspantree": entry(
            "minspantree", minspantree_fn,
            "صورت مستند [T,pred] = minspantree(A,'Type',"
            "'forest') نیز هست؛ 'Type' یکی از 'tree' و "
            "'forest' و 'Method' یکی از 'sparse' و 'dense' و "
            "'Root' ریشه است و pred سطری با 0 برای ریشه. "
            "صورت بی‌گزینه همان [T,total,edges,info] قدیمی "
            "است و 0 یعنی یالی نیست."),
        "toposort": entry(
            "toposort", toposort_fn,
            "'Order','stable' یا 'unstable' نیز هست و درایهٔ "
            "منفی هم یال است، مثل هر درایهٔ ناصفر.",
            arity=(-1, 2)),
        "isisomorphic": entry(
            "isisomorphic", isisomorphic_fn,
            "[tf,p]=isisomorphic(A,B) جایگشت گره را هم "
            "می‌دهد؛ نام مستند جایگشت isomorphism است.",
            arity=(-1, 2)),
        "isomorphism": (
            isomorphism_fn,
            "p = isomorphism(A,B)\n"
            "جایگشت هم‌ریختی دو گراف مجاورتی: ستونی p که "
            "reordernodes(B,p) همان ساختار A را دارد؛ اگر "
            "هم‌ریختی نیست [] است. [p,edgeperm] جایگشت "
            "یال‌ها را هم می‌دهد.\n"
            "مثال: p = isomorphism([0 1; 1 0],[0 1; 1 0])",
            (-1, 2), "گراف و بهینه‌سازی"),
        "floyd": entry(
            "floyd", floyd_fn,
            "خودحلقهٔ منفی چرخهٔ منفی است و خطا می‌دهد."),
        "daglongestpath": entry(
            "daglongestpath", daglongestpath_fn,
            "قطر صفر خودحلقه نیست و نادیده گرفته می‌شود."),
    }
