"""Plan-2 step 185 (Lane 1): splitapply / grouptransform /
findgroups -- the documented group workflow was absent from
Taraz entirely (all three names undefined), although
fillmissing / rmmissing / standardizeMissing / ismissing
already existed.  A real split-apply-combine script died at
its first call.

MathWorks semantics implemented (splitapply, grouptransform,
findgroups pages, R2023a), array forms:
- findgroups(A): [G, ID], ID the sorted unique values of A,
  G the group number of each element (same size as A); NaN
  in A gives NaN in G and is absent from ID.
  [G, ID1, ..., IDN] = findgroups(A1, ..., AN): groups are
  unique combinations, ordered by the sorted combination;
  IDk lists the k-th grouping value of each group.
- splitapply(func, X, G): G a vector of positive integers,
  every integer 1..N occurring at least once (documented
  error otherwise); NaN in G omits the corresponding X
  values.  func is applied to each group in group-number
  order and the outputs are concatenated vertically, so a
  scalar per group gives an N-by-1 vector and a row vector
  per group gives one row per group.  X a vector is split
  elementwise keeping its orientation; X a matrix with
  numel(G) rows is split by rows.
  splitapply(func, X1, ..., XN, G): func receives N inputs.
  [Y1, ..., YM] = splitapply(...): func returns M outputs,
  each concatenated the same way.
- grouptransform(A, groupvars, method): groups are unique
  combinations of groupvars rows; the transformation is
  applied to each column vector of A within each group and
  the result is returned in the original row order.
  Methods: 'zscore' (mean 0, sample std 1), 'norm' (divide
  by the 2-norm), 'meancenter', 'rescale' (range [0, 1],
  constant group -> 0 as in normalize 'range'), 'meanfill'
  (missing filled with the group mean), 'linearfill'
  (linear interpolation of nonmissing group data in row
  order, ends extrapolated as in fillmissing 'linear').
  Statistics ignore NaN and NaN stays NaN except for the
  two fill methods.  A function handle receives the group's
  rows of A and returns an array whose first dimension is 1
  (repeated for every row of the group) or equals the group
  size.  'ReplaceValues', false appends the transformed
  columns to A instead of replacing them.  [B, BG] also
  returns the grouping values of each row (a column vector
  for one grouping vector, a cell array of column vectors
  for several).

Rejected by name, never silently approximated: table and
timetable input, the groupbins syntax, cell/string grouping
variables, and non-numeric func outputs.  Rows whose
grouping value is NaN form one group in grouptransform
(the MathWorks page does not state this case; it matches
the groupsummary missing-group default).

Registration: ext_compat* modules are auto-loaded by
mr.py _load_extensions after ext_phase*; no mr.py edit was
needed for these previously-undefined names.

Witness: test_compat185.py -- 17 of 18 guard tests red
before (all undefined-function errors; the remaining test
asserts an error and passed vacuously), 18 green after;
reference values hand-computed from the documented
formulas.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    CAT = "آمار و احتمال"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    def numeric(name, arg, what):
        if type(arg).__name__ in ("TableArray", "TimetableArray"):
            err(name, "جدول و timetable پشتیبانی نمی‌شود؛ "
                      "ستون عددی بده")
        if text_of(arg) is not None or is_handle(arg):
            err(name, f"{what} آرایهٔ عددی است")
        try:
            a = np.asarray(as_array(arg))
        except EvalError:
            raise
        except Exception:
            err(name, f"{what} آرایهٔ عددی است (سلول و رشته "
                      "پشتیبانی نمی‌شود)")
        if a.dtype.kind not in "biufc":
            err(name, f"{what} آرایهٔ عددی است")
        return a

    def group_ids(rows):
        """rows: list of tuples (NaN allowed as its own key).
        Returns (ids array float, sorted unique keys); NaN
        keys are excluded and get NaN id when nan_excluded."""
        uniq = sorted(set(rows),
                      key=lambda t: tuple(
                          (1, 0.0) if v != v else (0, v)
                          for v in t))
        index = {k: i + 1 for i, k in enumerate(uniq)}
        return uniq, index

    # ---------------- findgroups ----------------
    def findgroups(it, a):
        if not a:
            err("findgroups", "[G, ID] = findgroups(A)")
        cols = []
        shape = None
        for arg in a:
            arr = numeric("findgroups", arg, "متغیر گروه‌بندی")
            if shape is None:
                shape = arr.shape
            elif arr.shape != shape:
                err("findgroups", "همهٔ متغیرهای گروه‌بندی "
                                  "هم‌اندازه‌اند")
            cols.append(np.asarray(arr, dtype=float).ravel())
        rows = [tuple(c[i] for c in cols)
                for i in range(cols[0].size)]
        present = [r for r in rows
                   if not any(v != v for v in r)]
        uniq, index = group_ids(present)
        g = np.array([index.get(r, np.nan) for r in rows],
                     dtype=float).reshape(shape)
        outs = [g]
        for k in range(len(cols)):
            outs.append(np.array(
                [[u[k]] for u in uniq], dtype=float)
                if uniq else np.empty((0, 1)))
        return multi_out(it, outs)

    # ---------------- splitapply ----------------
    def splitapply(it, a):
        if len(a) < 3:
            err("splitapply", "Y = splitapply(func, X, G)")
        func = a[0]
        if not is_handle(func):
            err("splitapply", "func دستگیرهٔ تابع است (@mean)")
        g_arr = numeric("splitapply", a[-1], "G")
        g = np.asarray(g_arr, dtype=float).ravel()
        xs = [numeric("splitapply", x, "X") for x in a[1:-1]]
        for x in xs:
            if x.size == g.size and min(x.shape) == 1:
                pass                      # vector, elementwise
            elif x.ndim == 2 and x.shape[0] == g.size:
                pass                      # matrix, by rows
            else:
                err("splitapply",
                    "X یا برداری به طول G است یا ماتریسی با "
                    "numel(G) سطر")
        keep = ~np.isnan(g)
        gv = g[keep]
        if gv.size == 0:
            err("splitapply", "G هیچ گروهی ندارد")
        if np.any(gv < 1) or np.any(gv != np.floor(gv)):
            err("splitapply", "G بردار عددهای صحیح مثبت است")
        n_groups = int(gv.max())
        if set(gv.astype(int)) != set(range(1, n_groups + 1)):
            err("splitapply",
                "برای N گروه، هر عدد صحیح 1 تا N دست‌کم یک "
                "بار در G می‌آید")
        requested = it._nout_stack[-1]
        n_out = max(requested, 1)
        collected = [[] for _ in range(n_out)]
        for grp in range(1, n_groups + 1):
            idx = np.flatnonzero(keep & (g == grp))
            inputs = []
            for x in xs:
                if x.size == g.size and min(x.shape) == 1:
                    part = np.asarray(x).ravel()[idx]
                    inputs.append(part.reshape(
                        (1, -1) if x.shape[0] == 1 else (-1, 1)))
                else:
                    inputs.append(np.asarray(x)[idx, :])
            out = it.call_handle(func, inputs, n_out)
            outs = list(out) if type(out).__name__ == "MultiOut" \
                else [out]
            if len(outs) < n_out:
                err("splitapply", "func خروجی کافی برنگرداند")
            for k in range(n_out):
                o = outs[k]
                if type(o) is not np.ndarray \
                        or o.dtype.kind not in "biufc":
                    err("splitapply",
                        "خروجی func عددی است؛ خروجی سلولی "
                        "پشتیبانی نمی‌شود")
                collected[k].append(np.atleast_2d(o))
        results = []
        for k in range(n_out):
            widths = {o.shape[1] for o in collected[k]}
            if len(widths) != 1:
                err("splitapply",
                    "خروجی func برای همهٔ گروه‌ها هم‌عرض است "
                    "تا عمودی چسبانده شود")
            results.append(np.vstack(collected[k]))
        return multi_out(it, results)

    # ---------------- grouptransform ----------------
    METHODS = ("zscore", "norm", "meancenter", "rescale",
               "meanfill", "linearfill")

    def transform_column(name, method, v):
        v = np.asarray(v, dtype=float)
        out = v.copy()
        ok = ~np.isnan(v)
        if method == "meanfill":
            if ok.any():
                out[~ok] = np.mean(v[ok])
            return out
        if method == "linearfill":
            if ok.sum() == 1:
                out[:] = v[ok][0]
            elif ok.sum() > 1:
                pos = np.arange(v.size)
                out = np.interp(pos, pos[ok], v[ok])
                # fillmissing 'linear' extrapolates the ends
                lo, hi = pos[ok][0], pos[ok][-1]
                if lo > 0:
                    slope = (v[ok][1] - v[ok][0]) / \
                        (pos[ok][1] - lo)
                    out[:lo] = v[ok][0] + slope * (pos[:lo] - lo)
                if hi < v.size - 1:
                    slope = (v[ok][-1] - v[ok][-2]) / \
                        (hi - pos[ok][-2])
                    out[hi + 1:] = v[ok][-1] + slope * \
                        (pos[hi + 1:] - hi)
            return out
        if not ok.any():
            return out
        if method == "meancenter":
            out[ok] = v[ok] - np.mean(v[ok])
        elif method == "zscore":
            sd = np.std(v[ok], ddof=1) if ok.sum() > 1 else 0.0
            out[ok] = (v[ok] - np.mean(v[ok])) / sd \
                if sd > 0 else np.nan
        elif method == "norm":
            nrm = np.sqrt(np.sum(v[ok] ** 2))
            out[ok] = v[ok] / nrm if nrm > 0 else v[ok]
        elif method == "rescale":
            lo, hi = np.min(v[ok]), np.max(v[ok])
            out[ok] = (v[ok] - lo) / (hi - lo) \
                if hi > lo else 0.0
        return out

    def grouptransform(it, a):
        if len(a) < 3:
            err("grouptransform",
                "B = grouptransform(A, groupvars, method)")
        A = numeric("grouptransform", a[0], "A")
        if A.ndim != 2:
            err("grouptransform", "A بردار ستونی یا ماتریس است")
        gv = numeric("grouptransform", a[1], "groupvars")
        if gv.ndim != 2 or gv.size == 0:
            err("grouptransform", "groupvars بردار یا ماتریس است")
        if gv.shape[0] != A.shape[0] and gv.size == A.shape[0]:
            gv = gv.reshape(-1, 1)
        if gv.shape[0] != A.shape[0]:
            err("grouptransform",
                "groupvars به شمار سطرهای A سطر دارد")
        rest = list(a[2:])
        method = rest.pop(0)
        if rest and not is_handle(method) \
                and (text_of(method) is None
                     or text_of(method).lower() not in METHODS):
            err("grouptransform",
                "groupbins پشتیبانی نمی‌شود")
        if rest and text_of(rest[0]) is None \
                and not is_handle(rest[0]):
            err("grouptransform",
                "groupbins پشتیبانی نمی‌شود")
        if rest and text_of(method) is not None \
                and text_of(method).lower() not in METHODS \
                and text_of(rest[0]) is not None \
                and text_of(rest[0]).lower() in METHODS:
            err("grouptransform",
                "groupbins پشتیبانی نمی‌شود")
        replace = True
        while rest:
            key = text_of(rest.pop(0))
            if key is None or not rest:
                err("grouptransform",
                    "گزینه‌ها جفت نام-مقدارند: "
                    "'ReplaceValues', false")
            value = rest.pop(0)
            if key.lower() != "replacevalues":
                err("grouptransform",
                    f"گزینهٔ ناشناخته: '{key}'")
            va = numeric("grouptransform", value, "ReplaceValues")
            if va.size != 1:
                err("grouptransform", "ReplaceValues اسکالر است")
            replace = bool(va.ravel()[0])
        rows = [tuple(float(v) for v in gv[i])
                for i in range(gv.shape[0])]
        # NaN grouping rows form one group (see module note);
        # a canonical key makes them hash together.
        keys = [tuple("nan" if v != v else v for v in r)
                for r in rows]
        groups = {}
        for i, k in enumerate(keys):
            groups.setdefault(k, []).append(i)
        B = np.empty_like(np.asarray(A, dtype=float))
        if is_handle(method):
            for idx in groups.values():
                part = np.asarray(A, dtype=float)[idx, :]
                out = it.call_handle(method, [part], 1)
                if type(out) is not np.ndarray \
                        or out.dtype.kind not in "biufc" \
                        or out.ndim != 2 \
                        or out.shape[1] != A.shape[1] \
                        or out.shape[0] not in (1, len(idx)):
                    err("grouptransform",
                        "دستگیره آرایه‌ای با بُعد نخست 1 یا "
                        "برابر اندازهٔ گروه و هم‌عرض A "
                        "برمی‌گرداند")
                B[idx, :] = np.repeat(out, len(idx), axis=0) \
                    if out.shape[0] == 1 else out
        else:
            m = text_of(method)
            if m is None or m.lower() not in METHODS:
                err("grouptransform",
                    "method یکی از 'zscore' و 'norm' و "
                    "'meancenter' و 'rescale' و 'meanfill' و "
                    "'linearfill' یا دستگیرهٔ تابع است")
            m = m.lower()
            for idx in groups.values():
                for c in range(A.shape[1]):
                    B[idx, c] = transform_column(
                        "grouptransform", m,
                        np.asarray(A, dtype=float)[idx, c])
        result = B if replace else np.hstack(
            [np.asarray(A, dtype=float), B])
        if gv.shape[1] == 1:
            bg = gv.reshape(-1, 1).astype(float)
        else:
            bg = CellArray([[gv[:, [c]].astype(float)]
                            for c in range(gv.shape[1])])
        return multi_out(it, [result, bg])

    return {
        "findgroups": (
            findgroups,
            "[G, ID] = findgroups(A)\n"
            "شمارهٔ گروه هر عنصر و مقادیر یکتای مرتب؛ NaN "
            "گروه NaN می‌گیرد و در ID نیست. با چند متغیر "
            "گروه‌بندی، گروه‌ها ترکیب‌های یکتایند و "
            "[G, ID1, ..., IDN] برمی‌گردد.\n"
            "مثال: [G, ID] = findgroups([20; 10; 20])",
            (-1, -1), CAT),
        "splitapply": (
            splitapply,
            "Y = splitapply(func, X, G)\n"
            "X را به گروه‌های G (عددهای صحیح مثبت، هر عدد "
            "1 تا N دست‌کم یک بار؛ NaN در G حذف می‌شود) "
            "می‌شکند، func را بر هر گروه می‌راند و خروجی‌ها "
            "را عمودی می‌چسباند. چند ورودی "
            "splitapply(func, X1, ..., XN, G) و چند خروجی "
            "[Y1, ..., YM] نیز هست؛ جدول پشتیبانی نمی‌شود.\n"
            "مثال: Y = splitapply(@mean, [1;2;3;4], [1;1;2;2])",
            (-1, -1), CAT),
        "grouptransform": (
            grouptransform,
            "B = grouptransform(A, groupvars, method)\n"
            "تبدیل گروهی ستون‌های A به ترتیب سطرهای اصلی؛ "
            "روش‌ها 'zscore' و 'norm' و 'meancenter' و "
            "'rescale' و 'meanfill' و 'linearfill' یا "
            "دستگیرهٔ تابع (خروجی با بُعد نخست 1 تکرار "
            "می‌شود). 'ReplaceValues', false ستون‌های تبدیل‌شده "
            "را به A می‌افزاید و [B, BG] مقادیر گروه‌بندی هر "
            "سطر را نیز می‌دهد؛ جدول و groupbins پشتیبانی "
            "نمی‌شود.\n"
            "مثال: B = grouptransform([1;2;3;4], [1;1;2;2], "
            "'meancenter')",
            (-1, 2), CAT),
    }
