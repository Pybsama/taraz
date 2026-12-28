"""گام ۴۰۶ — نام‌های نبودهٔ خانوادهٔ حل‌گر تکراری و ویژه‌مقدار تنک
(Lane 2).

شاهد (fuzz406_sparse.py، سه بذر 406406 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ حل‌گرهای تکراری و ویژه‌مقدارهای تنک در
برابر scipy.sparse.linalg و NumPy و قرارداد مستند MathWorks؛
ده حل‌گر (pcg و gmres و bicgstab و bicg و cgs و qmr و tfqmr و
lsqr و minres و symmlq) و eigs و svds از پیش بودند و نقص‌هایشان
در fuzz406-fa.md فهرست است و این ماژول نام موجود را override
نمی‌کند. سه نام مستند غایب بودند و همین‌جا ساخته شدند: delsq
و numgrid و dissect.

قراردادها: numgrid('S',n) شبکهٔ n در n مربع است؛ مرز صفر و
درون (n-2)^2 نقطه ستون‌محور از 1 شماره می‌خورد. ناحیه‌های
دیگر مستند ('L' و 'C' و 'B' و 'H' و 'A' و 'N' و 'D') ماسک
دقیقشان این‌جا بازسازی نشد و با خطای روشن رد می‌شوند؛ ماندهٔ
صادقانه در گزارش است. delsq(G) لاپلاسین گسستهٔ پنج‌نقطه‌ای
روی نقاط شماره‌خوردهٔ G است: قطر 4 و همسایهٔ شماره‌خورده
-1، خروجی sparse؛ شماره‌ها باید 1..N هر یک دقیقاً یک بار
باشند. dissect(A) جایگشت برش تو‌در‌تو (nested dissection) از
گراف A+A' است: جداکنندهٔ سطح میانی پیمایش پهنا-نخست بازگشتی،
خروجی بردار سطری جایگشت 1..n (چون amd).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    SparseArray = H["SparseArray"]
    text_of = H["text_of"]
    cat = "جبر خطی"

    def err(msg):
        raise EvalError(msg)

    def as_dense(v, name):
        if isinstance(v, SparseArray):
            return np.asarray(v.full(), dtype=float)
        if isinstance(v, np.ndarray) and v.dtype != object \
                and not np.iscomplexobj(v):
            return np.asarray(v, dtype=float)
        err(f"{name}: ماتریس عددی می‌خواهد")

    def numgrid(it, args):
        if len(args) != 2:
            err("numgrid: دو ورودی می‌خواهد: numgrid(region,n)")
        region = text_of(args[0])
        if region is None or len(region) != 1:
            err("numgrid: region یک حرف باشد")
        n_arr = as_dense(args[1], "numgrid")
        if n_arr.size != 1 or n_arr.ravel()[0] != int(
                n_arr.ravel()[0]) or n_arr.ravel()[0] < 2:
            err("numgrid: n عدد صحیح دست‌کم 2 باشد")
        n = int(n_arr.ravel()[0])
        if region != "S":
            if region in "LCBHAND":
                err(f"numgrid: ناحیهٔ '{region}' هنوز ساخته نشده "
                    "است (فقط 'S')")
            err(f"numgrid: ناحیهٔ ناشناختهٔ '{region}'")
        G = np.zeros((n, n))
        if n > 2:
            G[1:-1, 1:-1] = np.arange(
                1, (n - 2) ** 2 + 1).reshape((n - 2, n - 2),
                                              order="F")
        return G

    def delsq(it, args):
        if len(args) != 1:
            err("delsq: یک ورودی می‌خواهد: delsq(G)")
        G = as_dense(args[0], "delsq")
        if G.ndim != 2 or G.size == 0:
            err("delsq: G ماتریس شبکه باشد")
        if np.any(G < 0) or np.any(G != np.floor(G)):
            err("delsq: درایه‌های G عدد صحیح نامنفی باشند")
        vals = sorted(int(v) for v in G.ravel() if v > 0)
        if not vals or vals != list(range(1, len(vals) + 1)):
            err("delsq: شماره‌های مثبت G باید 1..N هر یک دقیقاً "
                "یک بار باشند")
        from scipy import sparse as _sp
        n = len(vals)
        rows, cols, data = [], [], []
        pos = {}
        for i in range(G.shape[0]):
            for j in range(G.shape[1]):
                if G[i, j] > 0:
                    pos[int(G[i, j])] = (i, j)
        for idx, (i, j) in pos.items():
            rows.append(idx - 1)
            cols.append(idx - 1)
            data.append(4.0)
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ii, jj = i + di, j + dj
                if 0 <= ii < G.shape[0] and 0 <= jj < G.shape[1] \
                        and G[ii, jj] > 0:
                    rows.append(idx - 1)
                    cols.append(int(G[ii, jj]) - 1)
                    data.append(-1.0)
        return SparseArray(_sp.csc_matrix(
            (data, (rows, cols)), shape=(n, n)))

    def dissect(it, args):
        if len(args) != 1:
            err("dissect: یک ورودی می‌خواهد: dissect(A)")
        A = as_dense(args[0], "dissect")
        if A.ndim != 2 or A.shape[0] != A.shape[1] \
                or A.shape[0] == 0:
            err("dissect: A ماتریس مربعی باشد")
        n = A.shape[0]
        adj = [set() for _ in range(n)]
        pat = (A != 0) | (A.T != 0)
        for i in range(n):
            for j in range(n):
                if i != j and pat[i, j]:
                    adj[i].add(j)

        def order(nodes):
            nodes = list(nodes)
            if len(nodes) <= 2:
                return nodes
            node_set = set(nodes)
            start = min(nodes,
                        key=lambda v: len(adj[v] & node_set))
            levels = []
            seen = {start}
            frontier = [start]
            while frontier:
                levels.append(frontier)
                nxt = []
                for v in frontier:
                    for w in sorted(adj[v] & node_set):
                        if w not in seen:
                            seen.add(w)
                            nxt.append(w)
                frontier = nxt
            rest = [v for v in nodes if v not in seen]
            if rest:  # disconnected: order each part, no separator
                return order([v for lv in levels for v in lv]) \
                    + order(rest)
            if len(levels) <= 2:
                return nodes
            half = len(nodes) / 2
            cum = 0
            cut = 1
            for k, lv in enumerate(levels):
                cum += len(lv)
                if cum >= half:
                    cut = k
                    break
            cut = min(max(cut, 1), len(levels) - 2)
            before = [v for lv in levels[:cut] for v in lv]
            sep = levels[cut]
            after = [v for lv in levels[cut + 1:] for v in lv]
            if not before or not after:
                return nodes
            return order(before) + order(after) + list(sep)

        p = order(list(range(n)))
        return np.array([[v + 1 for v in p]], dtype=float)

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("numgrid", numgrid,
        "G = numgrid(region,n)\nشبکهٔ شماره‌خوردهٔ ناحیه؛ در تراز "
        "فعلاً 'S' (مربع): مرز صفر و درون ستون‌محور از 1.\n"
        "مثال: G = numgrid('S',12); D = delsq(G)", (2, 1))
    add("delsq", delsq,
        "D = delsq(G)\nلاپلاسین گسستهٔ پنج‌نقطه‌ای روی نقاط "
        "شماره‌خوردهٔ G؛ قطر 4 و همسایه -1، خروجی sparse.\n"
        "مثال: D = delsq(numgrid('S',50))", (1, 1))
    add("dissect", dissect,
        "p = dissect(A)\nجایگشت برش تو‌در‌تو (nested dissection) "
        "گراف A برای کاهش پرشدگی تجزیه.\n"
        "مثال: D = delsq(numgrid('S',12)); p = dissect(D)", (1, 1))
    return S
