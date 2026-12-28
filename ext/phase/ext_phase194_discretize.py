"""Phase 194: discretize (binning, MATLAB semantics, incl. the
'categorical' form returning an ordinal categorical array) and
groupsummary (per-group statistics over numeric or text groups)."""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]

    METHODS = ("mean", "sum", "min", "max", "median", "std", "var",
               "count", "range")

    def discretize(it, a):
        if len(a) < 2:
            raise EvalError("discretize: discretize(x, edges) یا "
                            "discretize(x, nbins)")
        raw_x = np.asarray(H["as_array"](a[0]))
        if np.iscomplexobj(raw_x):
            raise EvalError("discretize: x باید حقیقی باشد")
        x = raw_x.astype(float)
        rest = list(a[2:])
        incl = "left"
        categorical = False
        catnames_arg = None
        i = 0
        while i < len(rest):
            t = H["text_of"](rest[i])
            key = t.strip().lower() if t is not None else None
            if key == "categorical":
                if categorical:
                    raise EvalError(
                        "discretize: 'categorical' دوبار آمده است")
                categorical = True
                i += 1
                # optional catnames follow, unless the next token
                # is the IncludedEdge option
                if i < len(rest):
                    nxt = H["text_of"](rest[i])
                    if nxt is None or \
                            nxt.strip().lower() != "includededge":
                        catnames_arg = rest[i]
                        i += 1
            elif key == "includededge":
                if i + 1 >= len(rest):
                    raise EvalError(
                        "discretize: IncludedEdge مقدار می‌خواهد: "
                        "'left' یا 'right'")
                t = H["text_of"](rest[i + 1])
                if t is None or t.strip().lower() not in ("left",
                                                          "right"):
                    raise EvalError("discretize: IncludedEdge یکی از "
                                    "'left' و 'right' است")
                incl = t.strip().lower()
                i += 2
            else:
                raise EvalError(
                    "discretize: گزینهٔ ناشناخته؛ صورت‌ها "
                    "discretize(x, edges)، discretize(x, nbins)، "
                    "discretize(x, edges, 'categorical'[, catnames]) "
                    "و 'IncludedEdge', 'left'/'right' است")
        raw_second = np.asarray(H["as_array"](a[1]))
        if np.iscomplexobj(raw_second):
            raise EvalError("discretize: لبه‌ها و شمار بازه‌ها "
                            "باید حقیقی باشند")
        second = raw_second.astype(float)
        if second.size == 1:
            nb = H["scalar"](a[1])
            if not np.isfinite(nb) or nb < 1 or nb != int(nb):
                raise EvalError("discretize: شمار بازه‌ها عدد صحیح "
                                "مثبت است")
            finite = x[np.isfinite(x)]
            if finite.size == 0:
                raise EvalError("discretize: x هیچ مقدار متناهی ندارد")
            lo, hi = finite.min(), finite.max()
            if lo == hi:
                edges = np.array([lo - 0.5, hi + 0.5]) if nb == 1 \
                    else np.linspace(lo - 0.5, hi + 0.5, int(nb) + 1)
            else:
                edges = np.linspace(lo, hi, int(nb) + 1)
        else:
            edges = second.ravel()
            if edges.size < 2:
                raise EvalError("discretize: دست‌کم دو لبه لازم است")
            if np.isnan(edges).any():
                raise EvalError("discretize: لبهٔ NaN نمی‌شود")
            with np.errstate(invalid="ignore"):
                increasing = bool(np.all(np.diff(edges) > 0))
            if not increasing:
                raise EvalError("discretize: لبه‌ها باید صعودیِ اکید "
                                "باشند")
        bins = np.full(x.shape, np.nan)
        flat_x, flat_b = x.ravel(), bins.ravel()
        for k, v in enumerate(flat_x):
            # Only NaN is unbinnable: +/-Inf bins when an edge is
            # +/-Inf (MATLAB), and falls outside finite edges below.
            if np.isnan(v):
                continue
            if incl == "left":
                # [e_i, e_{i+1}); the last edge itself joins the last bin
                if edges[0] <= v < edges[-1]:
                    flat_b[k] = np.searchsorted(edges, v,
                                                side="right")
                elif v == edges[-1]:
                    flat_b[k] = len(edges) - 1
            else:
                # (e_i, e_{i+1}]; the first edge joins the first bin
                if edges[0] < v <= edges[-1]:
                    flat_b[k] = np.searchsorted(edges, v, side="left")
                elif v == edges[0]:
                    flat_b[k] = 1
        if categorical:
            nb = len(edges) - 1
            if catnames_arg is None:
                def _lab(v):
                    if np.isinf(v):
                        return "Inf" if v > 0 else "-Inf"
                    return f"{float(v):.15g}"
                cats = []
                for j in range(nb):
                    lo, hi = _lab(edges[j]), _lab(edges[j + 1])
                    if incl == "left":
                        cats.append(f"[{lo}, {hi}]" if j == nb - 1
                                    else f"[{lo}, {hi})")
                    else:
                        cats.append(f"[{lo}, {hi}]" if j == 0
                                    else f"({lo}, {hi}]")
            else:
                if isinstance(catnames_arg,
                              (H["CellArray"], H["StringArray"])):
                    items = catnames_arg.flat_column_major()
                    cats = [H["text_of"](v) for v in items]
                elif isinstance(catnames_arg, str):
                    cats = [catnames_arg]
                else:
                    cats = [None]
                cats = [c.strip() if isinstance(c, str) else c
                        for c in cats]
                if len(cats) != nb or any(
                        not isinstance(c, str) or not c
                        for c in cats):
                    raise EvalError(
                        f"discretize: catnames باید {nb} نام ردهٔ "
                        "غیرخالی باشد، یکی برای هر بازه: "
                        "{'low','high'}")
            if len(set(cats)) != len(cats):
                raise EvalError(
                    "discretize: نام رده‌ها باید یکتا باشند")
            rows = [[None if np.isnan(bins[r, c])
                     else cats[int(bins[r, c]) - 1]
                     for c in range(bins.shape[1])]
                    for r in range(bins.shape[0])]
            return H["multi_out"](it, [
                H["CategoricalArray"](rows, cats, True),
                edges.reshape(1, -1).astype(float)])
        return H["multi_out"](it, [
            bins, edges.reshape(1, -1).astype(float)])

    def _group_keys(g):
        """-> (list of hashable keys, display values list or None).
        Numeric: vector or NxK matrix.  Text: cellstr / string array."""
        t = None
        if isinstance(g, H["CellArray"]):
            items = g.flat_column_major()
            if all(H["text_of"](v) is not None for v in items):
                t = [H["text_of"](v) for v in items]
        elif isinstance(g, H["StringArray"]):
            t = g.flat_column_major()
        if t is not None:
            if any(v is None for v in t):
                raise EvalError("groupsummary: برچسب گروه گمشده "
                                "(missing) نمی‌شود")
            return [(v,) for v in t], True
        G = np.asarray(H["as_array"](g), dtype=float)
        if G.ndim == 1:
            G = G.reshape(-1, 1)
        if G.size == 0:
            raise EvalError("groupsummary: گروه‌ها خالی‌اند")
        # a row vector is one observation per column only when it is
        # the sole grouping and values decide; caller reshapes first
        return [tuple(row) for row in G], False

    def _stat(name, col):
        col = col[np.isfinite(col)]
        if col.size == 0:
            return np.nan
        if name == "mean":
            return col.mean()
        if name == "sum":
            return col.sum()
        if name == "min":
            return col.min()
        if name == "max":
            return col.max()
        if name == "median":
            return np.median(col)
        if name == "std":
            return col.std(ddof=1) if col.size > 1 else 0.0
        if name == "var":
            return col.var(ddof=1) if col.size > 1 else 0.0
        if name == "count":
            return float(col.size)
        return col.max() - col.min()      # range

    def groupsummary(it, a):
        if len(a) < 2:
            raise EvalError("groupsummary: groupsummary(groups, values"
                            "[, method])")
        values = np.asarray(H["as_array"](a[1]), dtype=float)
        if values.ndim == 1:
            values = values.reshape(-1, 1)
        if values.shape[0] == 1 and values.shape[1] > 1:
            values = values.T             # row vector of observations
        n = values.shape[0]
        g = a[0]
        # numeric row-vector groups matching n observations -> column
        if not isinstance(g, (H["CellArray"], H["StringArray"])):
            G = np.asarray(H["as_array"](g), dtype=float)
            if G.ndim == 2 and G.shape[0] == 1 and G.shape[1] == n \
                    and n > 1:
                g = G.T
            elif G.ndim == 2 and G.shape[0] not in (n,) and \
                    G.size == n:
                g = G.reshape(n, 1)
        keys, is_text = _group_keys(g)
        if len(keys) != n:
            raise EvalError(
                f"groupsummary: شمار گروه‌ها ({len(keys)}) با شمار "
                f"مشاهده‌ها ({n}) نمی‌خواند")
        method = "mean"
        if len(a) >= 3:
            t = H["text_of"](a[2])
            if t is None or t.strip().lower() not in METHODS:
                raise EvalError(
                    "groupsummary: روش یکی از " + " و ".join(METHODS)
                    + " است")
            method = t.strip().lower()
        if len(a) > 3:
            raise EvalError("groupsummary: ورودی اضافی داده شد")
        if any(any(isinstance(v, float) and np.isnan(v) for v in k)
               for k in keys):
            raise EvalError("groupsummary: برچسب گروه NaN نمی‌شود")
        uniq = sorted(set(keys))
        summary = np.zeros((len(uniq), values.shape[1]))
        counts = np.zeros(len(uniq))
        for r, key in enumerate(uniq):
            rows = [i for i, k in enumerate(keys) if k == key]
            counts[r] = len(rows)
            for c in range(values.shape[1]):
                summary[r, c] = _stat(method, values[rows, c])
        if is_text:
            ugroups = H["CellArray"]([[k[0]] for k in uniq])
        else:
            ugroups = np.array([list(k) for k in uniq], dtype=float)
        return H["multi_out"](it, [
            summary, ugroups, counts.reshape(-1, 1)])

    cat = "آمار و احتمال"
    return {
        "discretize": (discretize,
            "[bins, edges] = discretize(x, edges)  یا  discretize(x, nbins, 'IncludedEdge', 'right')\n"
            "هر عنصر x را در بازهٔ [edges(i), edges(i+1)) می‌نشاند و شمارهٔ بازه را می‌دهد؛ لبهٔ آخر در بازهٔ آخر می‌نشیند و بیرون از بازه‌ها و NaN مقدار NaN می‌گیرند؛ Inf و ‎-Inf‎ با لبهٔ هم‌نام در بازهٔ کناری می‌نشینند، چنان‌که در متلب. با nbins لبه‌ها هم‌پهنا میان کمینه و بیشینهٔ x ساخته و برگردانده می‌شوند. 'IncludedEdge','right' بازه‌ها را (edges(i), edges(i+1)] می‌کند. شکل bins همان شکل x است. صورت discretize(x, edges, 'categorical'[, catnames]) به‌جای شماره، آرایهٔ categorical ترتیبی (ordinal) با یک رده برای هر بازه می‌دهد؛ بی catnames نام رده‌ها برچسب بازه‌ای [lo, hi) است و بیرون‌بازه و NaN مقدار <undefined> می‌گیرند.\n"
            "مثال: bins = discretize([0.5 1.5 2.5 9], [0 1 2 3])",
            (-1, 2), cat),
        "groupsummary": (groupsummary,
            "[summary, ugroups, counts] = groupsummary(groups, values, method)\n"
            "آمارهٔ هر گروه: groups برچسب هر مشاهده (عدد، ماتریس چندستونی برای گروه‌بندی چندکلیده، یا cellstr) و values ماتریس مشاهده×متغیر. method یکی از 'mean' (پیش‌فرض) و 'sum' و 'min' و 'max' و 'median' و 'std' و 'var' و 'count' و 'range' است؛ NaN در values نادیده گرفته می‌شود. ugroups گروه‌های یکتا به ترتیب مرتب و counts شمار هر گروه است؛ سطرهای summary هم‌ردیف ugroups‌اند.\n"
            "مثال: [s, g, n] = groupsummary([1 1 2 2], [10 20 30 50], 'mean')",
            (-1, 3), cat),
    }
