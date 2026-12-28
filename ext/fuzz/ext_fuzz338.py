"""گام ۳۳۸ — همراهان مستندِ گراف که در هسته نبودند (گذر دوم).

شاهد (fuzz338_scratch.py، سه بذر 338338 و 2718 و 42): 94085
عنصر در برابر scipy.sparse.csgraph و بروت‌فورس و قرارداد مستند
MathWorks؛ پیش از این ماژول 37444 ناهمخوانی، پس از آن شمار در
fuzz338-fa.md. خانواده در گام ۲۵۴ فاز شده بود؛ این گذر نام‌ها و
صورت‌های مستندِ پوشش‌نیافته را می‌سنجد.

نام‌های تازه (۶): findnode و ismultigraph و reordernodes و
flipedge و shortestpathtree و simplify — همه در قرارداد مجاورتی
خانواده (A(i,j) ناصفر یعنی یال i به j با آن وزن).

نقص‌های ماندهٔ هسته در fuzz338-fa.md فهرست‌اند (D1..D12).
"""

import heapq
from collections import deque


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]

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
            raise EvalError(f"{name}: وزن‌ها باید متناهی باشند؛ نبود یال یعنی 0")
        return A

    def node(name, v, n, what="گره"):
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: {what} باید شمارهٔ گره باشد")
        x = float(H["scalar"](v))
        if not np.isfinite(x) or x != int(x) or not 1 <= x <= n:
            raise EvalError(
                f"{name}: {what} باید عدد صحیح میان 1 و {n} باشد")
        return int(x) - 1

    def node_vec(name, v, n, what="گره‌ها"):
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: {what} باید بردار شمارهٔ گره باشد")
        a = np.asarray(H["as_array"](v), dtype=float).ravel()
        if a.size == 0 or np.any(~np.isfinite(a)) \
                or np.any(a != np.floor(a)) \
                or np.any(a < 1) or np.any(a > n):
            raise EvalError(
                f"{name}: {what} باید عددهای صحیح میان 1 و {n} باشند")
        return [int(x) - 1 for x in a]

    # ---------------------------------------------------------- findnode
    def findnode(it, a):
        if len(a) != 2:
            raise EvalError("findnode دو ورودی می‌خواهد: findnode(A, ids)")
        A = adj("findnode", a[0])
        n = len(A)
        if H["text_of"](a[1]) is not None:
            raise EvalError(
                "findnode: در قرارداد مجاورتی گره‌ها نام ندارند؛ "
                "شمارهٔ گره بده")
        ids = np.asarray(H["as_array"](a[1]), dtype=float)
        if ids.size == 0 or np.any(~np.isfinite(ids)) \
                or np.any(ids != np.floor(ids)):
            raise EvalError("findnode: ids شماره‌های صحیح گره‌اند")
        # MathWorks: a node that is not found returns 0
        return np.where((ids >= 1) & (ids <= n), ids, 0.0)

    def ismultigraph(it, a):
        if len(a) != 1:
            raise EvalError("ismultigraph یک ورودی می‌خواهد: "
                            "ismultigraph(A)")
        adj("ismultigraph", a[0])
        # an adjacency matrix cannot hold parallel edges (graph()
        # sums them), so the answer is always false here
        return H["logical_scalar"](False)

    def reordernodes(it, a):
        if len(a) != 2:
            raise EvalError("reordernodes دو ورودی می‌خواهد: "
                            "reordernodes(A, order)")
        A = adj("reordernodes", a[0])
        n = len(A)
        order = node_vec("reordernodes", a[1], n, "ترتیب تازه")
        if sorted(order) != list(range(n)):
            raise EvalError("reordernodes: order جایگشت 1 تا n است")
        return A[np.ix_(order, order)].copy()

    def flipedge(it, a):
        if len(a) != 3:
            raise EvalError("flipedge سه ورودی می‌خواهد: "
                            "flipedge(A, s, t)")
        A = adj("flipedge", a[0]).copy()
        n = len(A)
        ss = node_vec("flipedge", a[1], n, "سرهای s")
        ts = node_vec("flipedge", a[2], n, "سرهای t")
        if len(ss) != len(ts):
            raise EvalError("flipedge: s و t هم‌اندازه‌اند")
        for u, v in zip(ss, ts):
            if u == v:
                raise EvalError("flipedge: خودحلقه جهت ندارد")
            if A[u, v] == 0:
                raise EvalError(
                    f"flipedge: یالی از {u + 1} به {v + 1} نیست")
            # a reverse edge, if present, absorbs the flipped
            # weight (parallel edges cannot live in a matrix)
            A[v, u] += A[u, v]
            A[u, v] = 0.0
        return A

    def simplify(it, a):
        if len(a) < 1:
            raise EvalError("simplify: simplify(A) با گزینه‌های "
                            "'keepselfloops' و 'keepmultiedges'")
        A = adj("simplify", a[0]).copy()
        keep_loops = False
        for opt in a[1:]:
            t = H["text_of"](opt)
            if t is None or t.strip().lower() not in (
                    "keepselfloops", "keepmultiedges"):
                raise EvalError(
                    "simplify: گزینه فقط 'keepselfloops' یا "
                    "'keepmultiedges' است")
            if t.strip().lower() == "keepselfloops":
                keep_loops = True
        if not keep_loops:
            np.fill_diagonal(A, 0.0)
        return A

    # ------------------------------------------------- shortestpathtree
    def shortestpathtree(it, a):
        if len(a) < 2:
            raise EvalError(
                "shortestpathtree: [T,d] = shortestpathtree(A, s) "
                "یا shortestpathtree(A, s, t) با 'Method'")
        A = adj("shortestpathtree", a[0])
        n = len(A)
        s = node("shortestpathtree", a[1], n, "مبدأ s")
        rest = list(a[2:])
        method = "auto"
        if len(rest) >= 2 and H["text_of"](rest[-2]) is not None \
                and H["text_of"](rest[-2]).strip().lower() == "method":
            t = H["text_of"](rest[-1])
            if t is None or t.strip().lower() not in (
                    "auto", "unweighted", "positive", "mixed"):
                raise EvalError(
                    "shortestpathtree: Method یکی از 'auto' و "
                    "'unweighted' و 'positive' و 'mixed' است")
            method = t.strip().lower()
            rest = rest[:-2]
        if len(rest) > 1:
            raise EvalError("shortestpathtree: حداکثر یک مقصد t داده می‌شود")
        targets = None
        if rest:
            targets = node_vec("shortestpathtree", rest[0], n, "مقصد t")
        mask = A != 0
        np.fill_diagonal(mask, False)
        has_neg = bool(np.any(A[mask] < 0))
        if method == "positive" and has_neg:
            raise EvalError("shortestpathtree: روش 'positive' وزن منفی "
                            "نمی‌پذیرد؛ 'mixed' را به کار ببر")
        dist = np.full(n, np.inf)
        dist[s] = 0.0
        pred = [-1] * n
        if method == "unweighted":
            dq = deque([s])
            while dq:
                u = dq.popleft()
                for v in range(n):
                    if mask[u, v] and not np.isfinite(dist[v]):
                        dist[v] = dist[u] + 1
                        pred[v] = u
                        dq.append(v)
        elif has_neg:  # mixed/auto: Bellman-Ford
            for _ in range(n - 1):
                changed = False
                for u in range(n):
                    if not np.isfinite(dist[u]):
                        continue
                    for v in range(n):
                        if mask[u, v] and dist[u] + A[u, v] < dist[v] - 1e-12:
                            dist[v] = dist[u] + A[u, v]
                            pred[v] = u
                            changed = True
                if not changed:
                    break
            for u in range(n):
                for v in range(n):
                    if mask[u, v] and np.isfinite(dist[u]) \
                            and dist[u] + A[u, v] < dist[v] - 1e-9:
                        raise EvalError(
                            "shortestpathtree: چرخهٔ منفی دست‌یافتنی "
                            "از مبدأ هست")
        else:
            pq = [(0.0, s)]
            done = [False] * n
            while pq:
                d, u = heapq.heappop(pq)
                if done[u]:
                    continue
                done[u] = True
                for v in range(n):
                    if mask[u, v] and d + A[u, v] < dist[v] - 1e-12:
                        dist[v] = d + A[u, v]
                        pred[v] = u
                        heapq.heappush(pq, (dist[v], v))
        keep = set(range(n))
        if targets is not None:
            keep = set()
            for t in targets:
                u = t
                while u != -1 and u not in keep:
                    keep.add(u)
                    u = pred[u]
            keep.add(s)
        T = np.zeros((n, n))
        for v in range(n):
            if pred[v] >= 0 and v in keep:
                T[pred[v], v] = 1.0 if method == "unweighted" \
                    else A[pred[v], v]
        paths = []
        for v in range(n):
            if not np.isfinite(dist[v]):
                paths.append(np.empty((1, 0)))
                continue
            chain = [v]
            while chain[-1] != s and pred[chain[-1]] >= 0:
                chain.append(pred[chain[-1]])
            paths.append(np.array([x + 1 for x in reversed(chain)],
                                  dtype=float).reshape(1, -1))
        cells = [[p] for p in paths]
        return multi_out(it, [T, dist.reshape(-1, 1),
                              CellArray(cells)])

    cat = "گراف و بهینه‌سازی"
    conv = ("در تراز گراف همان ماتریس مجاورت A است: A(i,j) ناصفر یعنی "
            "یال i به j با آن وزن و 0 یعنی یالی نیست. ")
    return {
        "findnode": (findnode,
                     "idx = findnode(A, ids)\n" + conv +
                     "شمارهٔ گره‌های موجود را برمی‌گرداند و برای گرهٔ "
                     "نبوده 0 می‌دهد (قرارداد MathWorks برای نام "
                     "نیافته).\n"
                     "مثال: idx = findnode([0 1; 1 0],[1 5])",
                     (2, 1), cat),
        "ismultigraph": (ismultigraph,
                         "tf = ismultigraph(A)\n" + conv +
                         "ماتریس مجاورت یال موازی نگه نمی‌دارد (graph "
                         "آن‌ها را جمع می‌کند)، پس پاسخ همیشه false "
                         "است.\n"
                         "مثال: tf = ismultigraph([0 1; 1 0])",
                         (1, 1), cat),
        "reordernodes": (reordernodes,
                         "B = reordernodes(A, order)\n" + conv +
                         "گره‌ها را به ترتیب جایگشت order می‌چیند: "
                         "B = A(order,order).\n"
                         "مثال: B = reordernodes([0 1; 0 0],[2 1])",
                         (2, 1), cat),
        "flipedge": (flipedge,
                     "B = flipedge(A, s, t)\n" + conv +
                     "جهت یال s به t را برمی‌گرداند؛ اگر یال وارونه "
                     "هست، وزن برگشته به آن افزوده می‌شود.\n"
                     "مثال: B = flipedge([0 5; 0 0],1,2)",
                     (3, 1), cat),
        "simplify": (simplify,
                     "B = simplify(A) یا simplify(A,'keepselfloops')\n"
                     + conv +
                     "خودحلقه‌ها را برمی‌دارد (یال موازی در ماتریس "
                     "مجاورت از پیش یکی شده است)؛ با 'keepselfloops' "
                     "خودحلقه‌ها می‌مانند.\n"
                     "مثال: B = simplify([1 2; 2 0])",
                     (-1, 1), cat),
        "shortestpathtree": (shortestpathtree,
                             "[T, d, paths] = shortestpathtree(A, s) یا "
                             "shortestpathtree(A, s, t) با 'Method'\n"
                             + conv +
                             "درخت کوتاه‌ترین مسیرها از s: T ماتریس "
                             "مجاورت وزن‌دار درخت، d فاصلهٔ هر گره "
                             "(ستونی، Inf یعنی دسترس‌ناپذیر) و paths "
                             "سلول مسیر هر گره است. Method یکی از "
                             "'auto' و 'unweighted' و 'positive' و "
                             "'mixed' است.\n"
                             "مثال: [T, d] = shortestpathtree("
                             "[0 1 4; 0 0 1; 0 0 0],1)",
                             (-1, 3), cat),
    }
