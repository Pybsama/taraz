"""Plan-2 step 174 (Lane 2): randsample / datasample -- random
sampling with and without replacement, uniform and weighted.
Both names were absent from Taraz entirely (every documented
call died with "undefined function"), beside randperm/randi/
bootstrp.  Semantics follow the MathWorks contract (pages read
2026-12-24):

- y = randsample(n, k): k unique integers from 1..n, k-by-1,
  without replacement.  randsample(population, k): k values from
  the vector population (numeric incl. complex/logical, char,
  string, categorical), without replacement; numeric/logical
  output is k-by-1, char output a row char vector, string and
  categorical keep the population orientation.  A scalar numeric
  first argument is always the n form, as in MATLAB.
- randsample(..., replacement, w): replacement logical; weights
  w (nonnegative, finite, at least one positive, length n or
  length(population)) are supported only with replacement=true,
  P(i) = w(i)/sum(w); zero-weight entries are never drawn.
- [y, idx] = datasample(data, k[, dim], 'Replace', tf,
  'Weights', w): with replacement by default, along the first
  nonsingleton dimension by default.  data may be numeric
  (incl. N-D, complex, logical, sparse), char, string,
  categorical, cell or table (dim=1 rows, dim=2 variables).
  y keeps data's shape with the sampled dimension replaced by
  k (vector orientation preserved); idx is a k-by-1 column with
  y == data(idx) / data(idx,:) / data(:,idx).  Weighted
  sampling without replacement uses Efraimidis-Spirakis keys
  u^(1/w), whose ordering distribution is the successive
  probability-proportional-to-weight draw MATLAB documents
  (Wong-Easton).  NaN observations are sampled like any value.
- Draws come from the interpreter stream, so rng(seed) makes
  both functions reproducible, as in MATLAB.
- k, n and dim must be positive integers; k above the sampled
  size without replacement, bad weights, unknown or duplicate
  name-value pairs and a non-logical 'Replace' are deliberate
  errors, never silent coercions.

Deliberate decisions where MathWorks is silent: idx is always a
k-by-1 column; k=0 errors (k is documented a positive integer);
zero-weight entries are never selected, so k above the
positive-weight count without replacement errors; the
RandStream first-argument form is unsupported (Taraz has no
RandStream class); multi-row char results error (Taraz char is
a single row, as elsewhere).

Witness: fuzz_174.py, seeded differential fuzz against the
MathWorks contract and probability theory (invariants,
deterministic forced/permutation oracles, 5-sigma frequency
checks): 2845/2884 mismatches before (both functions
undefined; the 39 error-contract cases passed trivially),
0/2884 after on seed 174174 and on independent replay seeds
2718 and 42 (8652 cases total).
Guard: test_fuzz_174.py.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    SparseArray = H["SparseArray"]

    def err(fname, msg):
        raise EvalError(f"{fname}: {msg}")

    # ---------------- validation helpers --------------------
    def pos_int(fname, v, what):
        if text_of(v) is not None or type(v) is not np.ndarray \
                or v.size != 1 or v.dtype == bool \
                or np.iscomplexobj(v):
            err(fname, f"{what} عدد صحیح مثبت است")
        x = float(v.ravel()[0])
        if not np.isfinite(x) or x < 1 or x != int(x):
            err(fname, f"{what} عدد صحیح مثبت است")
        return int(x)

    def logical_scalar(fname, v, what):
        if type(v) is np.ndarray and v.dtype == bool and v.size == 1:
            return bool(v.ravel()[0])
        err(fname, f"{what} منطقی است: true یا false")

    def weights_of(fname, v, n):
        if text_of(v) is not None or type(v) is not np.ndarray \
                or np.iscomplexobj(v) or min(v.shape) != 1 \
                or v.size != n:
            err(fname, f"وزن‌ها برداری به طول {n} است")
        w = v.ravel().astype(float)
        if np.any(~np.isfinite(w)) or np.any(w < 0) \
                or not np.any(w > 0):
            err(fname, "وزن‌ها نامنفی و متناهی‌اند و دست‌کم یکی "
                       "مثبت است")
        return w

    # ---------------- the draw ------------------------------
    def draw(it, fname, n, k, replace, w):
        """0-based indices of k draws from n entries."""
        rng = it._rng
        if replace:
            if w is None:
                return rng.integers(0, n, size=k)
            cdf = np.cumsum(w)
            cdf = cdf / cdf[-1]
            idx = np.searchsorted(cdf, rng.random(k), side="right")
            return np.minimum(idx, n - 1)
        if k > n:
            err(fname, f"k={k} از اندازهٔ نمونه‌برداری {n} بزرگ‌تر "
                       "است و جایگذاری نیست")
        if w is None:
            return rng.choice(n, size=k, replace=False)
        npos = int(np.sum(w > 0))
        if k > npos:
            err(fname, f"k={k} از شمار وزن‌های مثبت {npos} بزرگ‌تر "
                       "است؛ وزن صفر هرگز برگزیده نمی‌شود")
        # Efraimidis-Spirakis: order by u^(1/w) descending
        wn = w / w.max()
        with np.errstate(divide="ignore", invalid="ignore"):
            keys = np.where(w > 0,
                            np.exp(np.log(rng.random(n)) / wn),
                            -1.0)
        return np.argsort(-keys, kind="stable")[:k]

    def grid_rows(v):
        return [list(row) for row in v.data]

    def take_grid(v, idx, dim):
        rows = grid_rows(v)
        if dim == 1:
            out = [rows[i] for i in idx]
        else:
            out = [[row[i] for i in idx] for row in rows]
        if isinstance(v, CategoricalArray):
            return CategoricalArray(out, v.cats, v.ordinal)
        if isinstance(v, StringArray):
            return StringArray(out)
        return CellArray(out)

    # ---------------- randsample ----------------------------
    def randsample(it, a):
        fname = "randsample"
        if len(a) < 2 or len(a) > 4:
            err(fname, "y = randsample(n, k) یا "
                       "randsample(population, k, replacement, w)")
        k = pos_int(fname, a[1], "k")
        replace = False
        if len(a) >= 3:
            replace = logical_scalar(fname, a[2], "replacement")
        pop = a[0]
        kind = None
        if isinstance(pop, str):
            kind, n = "char", len(pop)
            if n == 0:
                err(fname, "population ناتهی است")
        elif isinstance(pop, (StringArray, CategoricalArray)):
            if min(pop.shape) != 1 or pop.size == 0:
                err(fname, "population بردار است")
            kind, n = "grid", pop.size
        elif type(pop) is np.ndarray:
            if pop.size == 1 and pop.dtype != bool \
                    and not np.iscomplexobj(pop):
                kind = "n"
                n = pos_int(fname, pop, "n")
            elif pop.size == 0 or min(pop.shape) != 1:
                err(fname, "population بردار ناتهی است؛ اسکالر "
                           "عددی صورت n است")
            else:
                kind, n = "numeric", pop.size
        else:
            err(fname, "population بردار عددی، منطقی، char، string "
                       "یا categorical است")
        w = None
        if len(a) == 4:
            if not replace:
                err(fname, "وزن فقط با جایگذاری (replacement=true) "
                           "پشتیبانی می‌شود")
            w = weights_of(fname, a[3], n)
        idx = draw(it, fname, n, k, replace, w)
        if kind == "n":
            return (idx + 1).astype(float).reshape(k, 1)
        if kind == "char":
            return "".join(pop[i] for i in idx)
        if kind == "grid":
            dim = 1 if pop.shape[1] == 1 else 2
            return take_grid(pop, idx, dim)
        flat = pop.ravel(order="F") if pop.shape[1] == 1 \
            else pop.ravel()
        return flat[idx].reshape(k, 1)

    # ---------------- datasample ----------------------------
    def datasample(it, a):
        fname = "datasample"
        if len(a) < 2:
            err(fname, "[y, idx] = datasample(data, k, dim, "
                       "'Replace', tf, 'Weights', w)")
        data = a[0]
        k = pos_int(fname, a[1], "k")
        rest = list(a[2:])
        dim = None
        if rest and text_of(rest[0]) is None:
            dim = pos_int(fname, rest[0], "dim")
            rest = rest[1:]
        replace, w_raw, seen = True, None, set()
        if len(rest) % 2:
            err(fname, "گزینه‌ها جفت نام-مقدارند: 'Replace', false")
        for i in range(0, len(rest), 2):
            name = text_of(rest[i])
            if name is None or name.strip().lower() not in (
                    "replace", "weights"):
                err(fname, "گزینهٔ شناخته‌شده 'Replace' و "
                           "'Weights' است")
            name = name.strip().lower()
            if name in seen:
                err(fname, f"گزینهٔ '{name}' دوبار داده شده است")
            seen.add(name)
            if name == "replace":
                replace = logical_scalar(fname, rest[i + 1],
                                         "'Replace'")
            else:
                w_raw = rest[i + 1]

        # shape along each dimension, by data kind
        if isinstance(data, TableArray):
            kind = "table"
            shape = (data.height, data.width)
        elif isinstance(data, str):
            kind = "char"
            shape = (1, len(data))
        elif isinstance(data, (StringArray, CategoricalArray,
                               CellArray)):
            kind = "grid"
            shape = data.shape
        elif isinstance(data, SparseArray):
            kind = "sparse"
            shape = data.mat.shape
        elif type(data) is np.ndarray:
            kind = "numeric"
            shape = data.shape
        else:
            err(fname, "data عددی، char، string، categorical، "
                       "cell یا table است")
        if dim is None:
            dim = next((i + 1 for i, s in enumerate(shape) if s > 1),
                       1)
        if kind in ("grid", "table", "sparse") and dim > 2:
            err(fname, "dim برای این نوع داده 1 یا 2 است")
        n = shape[dim - 1] if dim <= len(shape) else 1
        if n == 0:
            err(fname, "data در بعد نمونه‌برداری تهی است")
        w = weights_of(fname, w_raw, n) \
            if w_raw is not None else None
        idx = draw(it, fname, n, k, replace, w)

        if kind == "numeric":
            arr = data
            if dim > arr.ndim:
                arr = arr.reshape(arr.shape
                                  + (1,) * (dim - arr.ndim))
            y = np.take(arr, idx, axis=dim - 1)
        elif kind == "sparse":
            sub = data.mat[idx, :] if dim == 1 else data.mat[:, idx]
            y = SparseArray(sub.toarray())
        elif kind == "char":
            if dim == 2:
                y = "".join(data[i] for i in idx)
            elif k == 1:
                y = data
            else:
                err(fname, "نتیجهٔ char چندسطر در تراز پشتیبانی "
                           "نمی‌شود؛ dim=2 را برگزین")
        elif kind == "grid":
            y = take_grid(data, idx, dim)
        else:  # table
            if dim == 1:
                cols = []
                for col in data.cols:
                    if type(col) is np.ndarray:
                        cols.append(col[idx, ...]
                                    if col.ndim > 1 else col[idx])
                    elif isinstance(col, (StringArray,
                                          CategoricalArray,
                                          CellArray)):
                        cols.append(take_grid(col, idx, 1))
                    else:
                        cols.append(col)
                rownames = [data.rownames[i] for i in idx] \
                    if data.rownames else None
                rowtimes = take_grid(data.rowtimes, idx, 1) \
                    if data.rowtimes is not None else None
                y = TableArray(data.names, cols, rownames,
                               rowtimes, data.time_name)
            else:
                y = TableArray([data.names[i] for i in idx],
                               [data.cols[i] for i in idx],
                               data.rownames, data.rowtimes,
                               data.time_name)
        return multi_out(it, [y, (idx + 1).astype(float)
                              .reshape(k, 1)])

    cat = "آمار و احتمال"
    return {
        "randsample": (randsample,
                       "y = randsample(n, k) یا randsample("
                       "population, k, replacement, w)\n"
                       "k مقدار تصادفی یکنواخت از 1 تا n یا از "
                       "بردار population برمی‌گزیند؛ پیش‌فرض "
                       "بی‌جایگذاری است و replacement=true "
                       "جایگذاری را می‌گشاید. وزن w (نامنفی، "
                       "هم‌طول population) فقط با جایگذاری "
                       "می‌آید و احتمال گزینش هر عضو متناسب با "
                       "وزنش است؛ عضو وزن‌صفر هرگز برگزیده "
                       "نمی‌شود. خروجی عددی k×1 است و char "
                       "سطر char. با rng(seed) بازتولیدپذیر است.\n"
                       "مثال: rng(7); y = randsample(10, 3)",
                       (-1, 1), cat),
        "datasample": (datasample,
                       "[y, idx] = datasample(data, k, dim, "
                       "'Replace', tf, 'Weights', w)\n"
                       "k مشاهده از data برمی‌گزیند؛ پیش‌فرض با "
                       "جایگذاری و در نخستین بعد ناتکی (ماتریس: "
                       "سطرها) است و dim بعد را صریح می‌کند. "
                       "'Replace',false گزینش بی‌جایگذاری و "
                       "'Weights' احتمال متناسب با وزن می‌دهد، "
                       "حتی بی‌جایگذاری. idx ستون شاخص‌هاست و "
                       "y همان data(idx,:) یا data(:,idx) است. "
                       "data عددی (حتی Nبعدی و sparse)، char، "
                       "string، categorical، cell یا table "
                       "است و NaN چون هر مقدار دیگری نمونه "
                       "می‌شود. با rng(seed) بازتولیدپذیر است.\n"
                       "مثال: rng(7); [y, idx] = datasample("
                       "[10 20 30 40], 2, 'Replace', false)",
                       (-1, 2), cat),
    }
