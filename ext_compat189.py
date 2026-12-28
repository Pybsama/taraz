"""Plan-2 step 189 (Lane 1): discretize / groupsummary with the
MathWorks contract (discretize and groupsummary pages, R2023b),
replacing the phase-194 versions.  The old discretize lacked
the values form; the old groupsummary took a non-MATLAB
signature groupsummary(groups, values[, method]), so the
documented groupsummary(A, groupvars, 'mean') silently
summarised the grouping argument, and the table form, the
'mode'/'nummissing'/'numunique'/'nnz'/'all' methods, function
handles, groupbins and the Include* options were all absent.

Implemented:
- discretize(X, edges | N [, values | 'categorical'[, names]]
  [, 'IncludedEdge', 'left'|'right']), [Y, E] returns edges.
  Bins are [e_i, e_{i+1}) (last bin closed) or, with
  'right', (e_i, e_{i+1}] (first bin closed); outside and
  NaN give NaN (numeric values) or <undefined> (categorical).
  values is a numeric or categorical vector with one element
  per bin.
- groupsummary(A, groupvars, [groupbins,] method
  [, name, value]) array form and groupsummary(T, groupvars,
  [groupbins,] [method [, datavars]] [, name, value]) table
  form (datavars exists only for tables in the documented
  syntax).  Methods 'sum','mean','median','mode','var','std'
  (sample, N-1),'min','max','range','nummissing','numunique',
  'nnz','all', a cell/string array of methods, and function
  handles (output first dimension 1; multi-input handles take
  a cell array A, or datavars as a cell array for tables).
  Named methods omit NaN except 'nummissing'; handles see the
  raw group data.  groupbins is an edges vector, a number of
  bins, 'none', or a cell array of those per grouping
  variable.  [B, BG, BC] returns group combinations and
  counts for array input.  'IncludeMissingGroups' (default
  true), 'IncludeEmptyGroups' (default false) and
  'IncludedEdge' (only with groupbins) follow the page.

Rejected by name, never approximated: timetable input,
datetime/duration data and time-unit groupbins, complex
data, pattern/vartype/function-handle variable selectors.
Table datavars default to the nongrouping numeric/logical
variables; a specified non-numeric datavar is an error.

Witness: test_compat189.py -- 20 of 26 guard tests red
before (5 failures + 15 errors; the 6 passing were the
already-working discretize basics and error assertions),
26 green after; reference values hand-computed.
"""
import itertools


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    CAT = "آمار و احتمال"
    METHODS = ("sum", "mean", "median", "mode", "var", "std",
               "min", "max", "range", "nummissing",
               "numunique", "nnz")
    TIME_UNITS = ("second", "minute", "hour", "day", "week",
                  "month", "quarter", "year", "decade",
                  "century", "secondofminute", "minuteofhour",
                  "hourofday", "dayofweek", "dayname",
                  "dayofmonth", "dayofyear", "weekofmonth",
                  "weekofyear", "monthname", "monthofyear",
                  "quarterofyear")
    OPTIONS = ("IncludeMissingGroups", "IncludeEmptyGroups",
               "IncludedEdge")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    def handle_arity(v):
        params = getattr(v, "params", None)
        return len(params) if params is not None else None

    def numeric(name, arg, what):
        if type(arg).__name__ in ("TableArray",):
            err(name, "جدول این‌جا نمی‌آید")
        if text_of(arg) is not None or is_handle(arg) or \
                isinstance(arg, (CellArray, StringArray,
                                  CategoricalArray)):
            err(name, f"{what} آرایهٔ عددی است")
        try:
            a = np.asarray(as_array(arg))
        except EvalError:
            raise
        except Exception:
            err(name, f"{what} آرایهٔ عددی است")
        if a.dtype.kind not in "biuf":
            err(name, f"{what} آرایهٔ عددی حقیقی است؛ مختلط و "
                      "datetime/duration پشتیبانی نمی‌شود")
        return a

    # ---------------- discretize ----------------
    def bin_index(x, edges, incl):
        """float array of bin numbers, NaN outside (phase-194
        semantics, which matched the page)."""
        bins = np.full(x.shape, np.nan)
        flat_x, flat_b = x.ravel(), bins.ravel()
        for k, v in enumerate(flat_x):
            if np.isnan(v):
                continue
            if incl == "left":
                if edges[0] <= v < edges[-1]:
                    flat_b[k] = np.searchsorted(edges, v,
                                                side="right")
                elif v == edges[-1]:
                    flat_b[k] = len(edges) - 1
            else:
                if edges[0] < v <= edges[-1]:
                    flat_b[k] = np.searchsorted(edges, v,
                                                side="left")
                elif v == edges[0]:
                    flat_b[k] = 1
        return bins

    def edge_label(v):
        if np.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return f"{float(v):.15g}"

    def bin_labels(edges, incl):
        nb = len(edges) - 1
        labels = []
        for j in range(nb):
            lo, hi = edge_label(edges[j]), edge_label(edges[j + 1])
            if incl == "left":
                labels.append(f"[{lo}, {hi}]" if j == nb - 1
                              else f"[{lo}, {hi})")
            else:
                labels.append(f"[{lo}, {hi}]" if j == 0
                              else f"({lo}, {hi}]")
        return labels

    def discretize(it, a):
        if len(a) < 2:
            err("discretize", "discretize(X, edges) یا "
                              "discretize(X, N)")
        x = numeric("discretize", a[0], "X").astype(float)
        rest = list(a[2:])
        incl = "left"
        values = None          # numeric vector or categorical
        categorical = False
        catnames = None
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            key = t.strip().lower() if t is not None else None
            if key == "includededge":
                if i + 1 >= len(rest):
                    err("discretize", "IncludedEdge مقدار "
                                      "می‌خواهد: 'left' یا 'right'")
                v = text_of(rest[i + 1])
                if v is None or v.strip().lower() not in (
                        "left", "right"):
                    err("discretize", "IncludedEdge یکی از "
                                      "'left' و 'right' است")
                incl = v.strip().lower()
                i += 2
            elif key == "categorical":
                if categorical or values is not None:
                    err("discretize", "'categorical' و values "
                                      "با هم نمی‌آیند")
                categorical = True
                i += 1
                if i < len(rest):
                    nxt = text_of(rest[i])
                    if nxt is None or \
                            nxt.strip().lower() != "includededge":
                        catnames = rest[i]
                        i += 1
            elif values is None and not categorical and i == 0:
                values = rest[i]
                i += 1
            else:
                err("discretize",
                    "گزینهٔ ناشناخته؛ صورت‌ها discretize(X, "
                    "edges[, values])، discretize(X, N)، "
                    "discretize(X, edges, 'categorical'[, "
                    "catnames]) و 'IncludedEdge', 'left'/'right' "
                    "است")
        second = numeric("discretize", a[1],
                         "لبه‌ها یا شمار بازه‌ها").astype(float)
        if second.size == 1:
            nb = float(second.ravel()[0])
            if not np.isfinite(nb) or nb < 1 or nb != int(nb):
                err("discretize", "شمار بازه‌ها عدد صحیح مثبت است")
            finite = x[np.isfinite(x)]
            if finite.size == 0:
                err("discretize", "X هیچ مقدار متناهی ندارد")
            lo, hi = finite.min(), finite.max()
            if lo == hi:
                edges = np.linspace(lo - 0.5, hi + 0.5,
                                    int(nb) + 1)
            else:
                edges = np.linspace(lo, hi, int(nb) + 1)
        else:
            edges = second.ravel()
            if edges.size < 2:
                err("discretize", "دست‌کم دو لبه لازم است")
            if np.isnan(edges).any():
                err("discretize", "لبهٔ NaN نمی‌شود")
            with np.errstate(invalid="ignore"):
                if not bool(np.all(np.diff(edges) > 0)):
                    err("discretize", "لبه‌ها باید صعودیِ اکید "
                                      "باشند")
        bins = bin_index(x, edges, incl)
        nb = len(edges) - 1
        if categorical:
            if catnames is None:
                cats = bin_labels(edges, incl)
            else:
                if isinstance(catnames,
                              (CellArray, StringArray)):
                    cats = [text_of(v) for v in
                            catnames.flat_column_major()]
                elif isinstance(catnames, str):
                    cats = [catnames]
                else:
                    cats = [None]
                cats = [c.strip() if isinstance(c, str) else c
                        for c in cats]
                if len(cats) != nb or any(
                        not isinstance(c, str) or not c
                        for c in cats):
                    err("discretize",
                        f"catnames باید {nb} نام ردهٔ غیرخالی "
                        "باشد، یکی برای هر بازه")
            if len(set(cats)) != len(cats):
                err("discretize", "نام رده‌ها باید یکتا باشند")
            rows = [[None if np.isnan(bins[r, c])
                     else cats[int(bins[r, c]) - 1]
                     for c in range(bins.shape[1])]
                    for r in range(bins.shape[0])]
            return multi_out(it, [
                CategoricalArray(rows, cats, True),
                edges.reshape(1, -1)])
        if values is not None:
            if isinstance(values, CategoricalArray):
                vals = values.flat_column_major()
                if len(vals) != nb:
                    err("discretize",
                        f"values باید {nb} عنصر داشته باشد، "
                        "یکی برای هر بازه")
                rows = [[None if np.isnan(bins[r, c])
                         else vals[int(bins[r, c]) - 1]
                         for c in range(bins.shape[1])]
                        for r in range(bins.shape[0])]
                return multi_out(it, [
                    CategoricalArray(rows, list(values.cats),
                                     values.ordinal),
                    edges.reshape(1, -1)])
            vals = numeric("discretize", values,
                           "values").astype(float).ravel()
            if vals.size != nb:
                err("discretize",
                    f"values باید {nb} عنصر داشته باشد، یکی "
                    "برای هر بازه")
            out = np.full(x.shape, np.nan)
            ok = ~np.isnan(bins)
            out[ok] = vals[bins[ok].astype(int) - 1]
            return multi_out(it, [out, edges.reshape(1, -1)])
        return multi_out(it, [bins, edges.reshape(1, -1)])

    # ---------------- groupsummary ----------------
    def stat(name, col):
        """Named-method statistic; NaN omitted except
        nummissing (col may be empty for an empty group)."""
        col = np.asarray(col, dtype=float)
        if name == "nummissing":
            return float(np.isnan(col).sum())
        v = col[~np.isnan(col)]
        if name == "numunique":
            return float(len(set(v.tolist())))
        if name == "nnz":
            return float(np.count_nonzero(v))
        if name == "sum":
            return float(v.sum())          # 0 when all missing
        if v.size == 0:
            return np.nan
        if name == "mean":
            return float(v.mean())
        if name == "median":
            return float(np.median(v))
        if name == "mode":
            uniq, counts = np.unique(v, return_counts=True)
            return float(uniq[np.argmax(counts)])
        if name == "var":
            return float(v.var(ddof=1)) if v.size > 1 else 0.0
        if name == "std":
            return float(v.std(ddof=1)) if v.size > 1 else 0.0
        if name == "min":
            return float(v.min())
        if name == "max":
            return float(v.max())
        return float(v.max() - v.min())    # range

    # A grouping variable spec: dict(kind, vals, domain, cats,
    # ordinal, name).  vals holds one key per row (float / str
    # / bool) or None for missing; domain is the full possible
    # value list in sorted order (for empty groups).
    def spec_numeric(vals, logical=False, name=None):
        vals = [None if (isinstance(v, float) and np.isnan(v))
                else v for v in vals]
        if logical:
            domain = [False, True]
        else:
            domain = sorted({v for v in vals if v is not None})
        return {"kind": "logical" if logical else "numeric",
                "vals": vals, "domain": domain, "name": name}

    def spec_text(vals, kind="string", name=None):
        domain = sorted({v for v in vals if v is not None})
        return {"kind": kind, "vals": list(vals),
                "domain": domain, "name": name}

    def spec_categorical(vals, cats, ordinal, name=None):
        return {"kind": "categorical", "vals": list(vals),
                "domain": list(cats), "cats": list(cats),
                "ordinal": ordinal, "name": name}

    def column_values(name, arg, n, what="groupvars"):
        """One grouping vector -> list of n raw values, or
        None if arg is not a single vector of length n."""
        if isinstance(arg, CategoricalArray):
            if arg.shape == (n, 1) or arg.size == n:
                return ("categorical", arg.flat_column_major(),
                        list(arg.cats), arg.ordinal)
            return None
        if isinstance(arg, StringArray):
            if arg.size == n:
                return ("string", arg.flat_column_major(),
                        None, False)
            return None
        if isinstance(arg, CellArray):
            items = arg.flat_column_major()
            if len(items) == n and all(
                    text_of(v) is not None for v in items):
                return ("cellstr",
                        [text_of(v) for v in items], None, False)
            return None
        if text_of(arg) is not None or is_handle(arg):
            return None
        if isinstance(arg, np.ndarray) and \
                arg.dtype.kind == "b" and arg.size == n and \
                min(arg.shape) == 1:
            return ("logical", [bool(v) for v in arg.ravel()],
                    None, False)
        a = numeric(name, arg, what)
        if a.size == n and min(a.shape) == 1:
            if a.dtype.kind == "b":
                return ("logical",
                        [bool(v) for v in a.ravel()], None, False)
            return ("numeric",
                    [float(v) for v in a.ravel()], None, False)
        return None

    def make_spec(parsed, name=None):
        kind, vals, cats, ordinal = parsed
        if kind == "categorical":
            return spec_categorical(vals, cats, ordinal, name)
        if kind in ("string", "cellstr"):
            return spec_text(vals, kind, name)
        return spec_numeric(vals, kind == "logical", name)

    def grouping_specs(arg, n):
        """Array-form groupvars -> list of specs."""
        one = column_values("groupsummary", arg, n)
        if one is not None:
            return [make_spec(one)]
        specs = []
        if isinstance(arg, CellArray):
            for item in arg.flat_column_major():
                parsed = column_values("groupsummary", item, n)
                if parsed is not None:
                    specs.append(make_spec(parsed))
                    continue
                a = numeric("groupsummary", item, "groupvars")
                if a.ndim == 2 and a.shape[0] == n:
                    for c in range(a.shape[1]):
                        specs.append(make_spec(column_values(
                            "groupsummary", a[:, [c]], n)))
                    continue
                err("groupsummary",
                    "هر متغیر گروه‌بندی بردار ستونی به طول "
                    "سطرهای A است")
            if not specs:
                err("groupsummary", "groupvars خالی است")
            return specs
        if isinstance(arg, (StringArray, CategoricalArray)):
            if arg.shape[0] != n:
                err("groupsummary",
                    "groupvars به شمار سطرهای A سطر دارد")
            for c in range(arg.shape[1]):
                col = [arg.data[r][c] for r in range(n)]
                if isinstance(arg, CategoricalArray):
                    specs.append(spec_categorical(
                        col, list(arg.cats), arg.ordinal))
                else:
                    specs.append(spec_text(col, "string"))
            return specs
        a = numeric("groupsummary", arg, "groupvars")
        if a.ndim == 2 and a.shape[0] == n:
            for c in range(a.shape[1]):
                specs.append(make_spec(column_values(
                    "groupsummary", a[:, [c]], n)))
            return specs
        err("groupsummary",
            "groupvars بردار ستونی یا ماتریس یا سلولی از "
            "بردارها به طول سطرهای A است")

    def apply_bins(spec, bins, incl, n):
        """Bin one grouping spec; returns a categorical spec."""
        t = text_of(bins)
        if t is not None:
            key = t.strip().lower()
            if key == "none":
                return spec
            if key in TIME_UNITS:
                err("groupsummary",
                    "groupbins زمانی (واحد وقت) پشتیبانی "
                    "نمی‌شود؛ لبه یا شمار بازه بده")
            err("groupsummary",
                "groupbins یکی از 'none'، بردار لبه‌ها یا "
                "شمار بازه‌هاست")
        if spec["kind"] not in ("numeric", "logical"):
            err("groupsummary",
                "groupbins عددی فقط بر متغیر گروه‌بندی عددی "
                "می‌نشیند")
        a = numeric("groupsummary", bins, "groupbins") \
            .astype(float)
        x = np.array([np.nan if v is None else float(v)
                      for v in spec["vals"]])
        if a.size == 1:
            nb = float(a.ravel()[0])
            if not np.isfinite(nb) or nb < 1 or nb != int(nb):
                err("groupsummary",
                    "شمار بازه‌های groupbins عدد صحیح مثبت است")
            finite = x[np.isfinite(x)]
            if finite.size == 0:
                err("groupsummary",
                    "متغیر گروه‌بندی مقدار متناهی ندارد")
            lo, hi = finite.min(), finite.max()
            edges = np.linspace(lo - 0.5, hi + 0.5, int(nb) + 1) \
                if lo == hi else np.linspace(lo, hi, int(nb) + 1)
        else:
            edges = a.ravel()
            if edges.size < 2 or np.isnan(edges).any() or \
                    not bool(np.all(np.diff(edges) > 0)):
                err("groupsummary",
                    "لبه‌های groupbins صعودیِ اکید و دست‌کم دو "
                    "تایند")
        labels = bin_labels(edges, incl)
        idx = bin_index(x.reshape(-1, 1), edges, incl).ravel()
        vals = [None if np.isnan(v) else labels[int(v) - 1]
                for v in idx]
        return spec_categorical(vals, labels, True,
                                spec.get("name"))

    def parse_methods(arg):
        """-> list of ('name', str) / ('handle', fn) or None
        if arg cannot be a method specification."""
        if is_handle(arg):
            return [("handle", arg)]
        t = text_of(arg)
        if t is not None:
            key = t.strip().lower()
            if key == "all":
                return [("name", m) for m in METHODS]
            if key in METHODS:
                return [("name", key)]
            return None
        if isinstance(arg, (CellArray, StringArray)):
            items = arg.flat_column_major()
            if not items:
                return None
            out = []
            for item in items:
                sub = parse_methods(item)
                if sub is None:
                    return None
                out.extend(sub)
            return out
        return None

    def is_bins(arg):
        if text_of(arg) is not None:
            return text_of(arg).strip().lower() in \
                ("none",) + TIME_UNITS
        if is_handle(arg):
            return False
        if isinstance(arg, CellArray):
            items = arg.flat_column_major()
            return bool(items) and all(is_bins(v) for v in items)
        if isinstance(arg, (StringArray, CategoricalArray)):
            return False
        try:
            a = np.asarray(as_array(arg))
        except Exception:
            return False
        return a.dtype.kind in "biuf" and a.size >= 1

    def parse_options(rest, have_bins):
        opts = H["name_value"]("groupsummary", rest, OPTIONS)
        include_missing = True
        include_empty = False
        incl = "left"
        for key in ("IncludeMissingGroups",
                    "IncludeEmptyGroups"):
            if key in opts:
                v = opts[key]
                a = numeric("groupsummary", v, key)
                if a.size != 1:
                    err("groupsummary", f"{key} اسکالر منطقی است")
                if key == "IncludeMissingGroups":
                    include_missing = bool(a.ravel()[0])
                else:
                    include_empty = bool(a.ravel()[0])
        if "IncludedEdge" in opts:
            if not have_bins:
                err("groupsummary",
                    "IncludedEdge فقط با groupbins می‌آید")
            v = opts["IncludedEdge"]
            if not isinstance(v, str) or \
                    v.strip().lower() not in ("left", "right"):
                err("groupsummary",
                    "IncludedEdge یکی از 'left' و 'right' است")
            incl = v.strip().lower()
        return include_missing, include_empty, incl

    def split_options(rest):
        """Split trailing name-value pairs from positional
        args: the first text arg naming an option starts
        them."""
        for i, arg in enumerate(rest):
            t = text_of(arg)
            if t is not None and t.strip().lower() in \
                    tuple(o.lower() for o in OPTIONS):
                return rest[:i], rest[i:]
        return rest, []

    def group_rows(specs, n, include_missing, include_empty):
        """-> (combos, rows_of): combos sorted by domain
        order (missing last), rows_of[i] row indices."""
        keys = [tuple(spec["vals"][r] for spec in specs)
                for r in range(n)]
        if not include_missing:
            keys = [k if all(v is not None for v in k) else None
                    for k in keys]
        domains = []
        for spec in specs:
            dom = list(spec["domain"])
            if include_missing and any(
                    v is None for v in spec["vals"]):
                dom = dom + [None]
            domains.append(dom)
        rank = [{v: i for i, v in enumerate(dom)}
                for dom in domains]
        if include_empty:
            combos = list(itertools.product(*domains))
        else:
            combos = sorted(
                {k for k in keys if k is not None},
                key=lambda k: tuple(rank[j][k[j]]
                                     for j in range(len(specs))))
        rows_of = [[r for r in range(n) if keys[r] == combo]
                   for combo in combos]
        return combos, rows_of

    def bg_column(spec, combos, col):
        vals = [combo[col] for combo in combos]
        kind = spec["kind"]
        if kind == "numeric":
            return np.array([[np.nan if v is None else v]
                             for v in vals], dtype=float)
        if kind == "logical":
            return np.array([[bool(v)] for v in vals], dtype=bool)
        if kind == "string":
            return StringArray([[v] for v in vals])
        if kind == "cellstr":
            return CellArray([[v] for v in vals])
        return CategoricalArray([[v] for v in vals],
                                spec["cats"], spec["ordinal"])

    def compute(it, methods, columns, rows_of):
        """columns: list of (label, [input vectors]) -- one
        entry per output column block position; a named
        method uses the first input, a handle uses all.
        Returns (blocks, labels): blocks[m] is a 2-D array
        groups x width for method m."""
        blocks, labels = [], []
        for kind, method in methods:
            rows_out = []
            width = None
            for rows in rows_of:
                row = []
                for label, inputs in columns:
                    if kind == "name":
                        row.append(stat(
                            method, inputs[0][rows]
                            if rows else np.empty(0)))
                    else:
                        if not rows:
                            row.extend([np.nan] * (width or 1))
                            continue
                        args = [v[rows].reshape(-1, 1)
                                for v in inputs]
                        out = it.call_handle(method, args, 1)
                        if type(out) is not np.ndarray or \
                                out.dtype.kind not in "biuf" or \
                                out.ndim != 2 or \
                                out.shape[0] != 1:
                            err("groupsummary",
                                "دستگیرهٔ method خروجی عددی با "
                                "بُعد نخست 1 برمی‌گرداند")
                        if width is None:
                            width = out.shape[1]
                        elif out.shape[1] != width:
                            err("groupsummary",
                                "پهنای خروجی دستگیره برای همهٔ "
                                "گروه‌ها و ستون‌ها یکسان است")
                        row.extend(float(v) for v in out.ravel())
                rows_out.append(row)
            # empty groups before the first nonempty one were
            # filled with a guessed width; fix them now
            if kind == "handle" and width is not None:
                total = width * len(columns)
                rows_out = [[np.nan] * total
                            if len(r) != total else r
                            for r in rows_out]
            blocks.append(np.array(rows_out, dtype=float)
                          .reshape(len(rows_of), -1))
            labels.append(method if kind == "name" else None)
        return blocks, labels

    def finish_array(it, specs, combos, rows_of, blocks):
        B = np.hstack(blocks) if blocks else \
            np.empty((len(combos), 0))
        if len(specs) == 1:
            BG = bg_column(specs[0], combos, 0)
        else:
            BG = CellArray([[bg_column(spec, combos, j)
                             for j, spec in enumerate(specs)]])
        BC = np.array([[float(len(r))] for r in rows_of])
        return multi_out(it, [B, BG, BC])

    def array_form(it, a):
        # data columns
        cell_a = isinstance(a[0], CellArray)
        if cell_a:
            elements = []
            n = None
            for item in a[0].flat_column_major():
                m = numeric("groupsummary", item, "A") \
                    .astype(float)
                if m.ndim != 2:
                    err("groupsummary", "A ماتریس است")
                if n is None:
                    n = m.shape[0]
                elif m.shape[0] != n:
                    err("groupsummary",
                        "همهٔ عنصرهای سلول A هم‌سطرند")
                elements.append(m)
            if not elements:
                err("groupsummary", "A خالی است")
        else:
            A = numeric("groupsummary", a[0], "A").astype(float)
            if A.ndim != 2:
                err("groupsummary", "A بردار ستونی یا ماتریس است")
            n = A.shape[0]
            elements = [A]
        specs = grouping_specs(a[1], n)
        rest, opt_args = split_options(list(a[2:]))
        bins = None
        if rest and is_bins(rest[0]) and \
                parse_methods(rest[0]) is None:
            bins = rest.pop(0)
        if not rest:
            err("groupsummary",
                "B = groupsummary(A, groupvars, method)؛ "
                "method لازم است")
        methods = parse_methods(rest.pop(0))
        if methods is None:
            err("groupsummary",
                "method یکی از " + " و ".join(METHODS) +
                " و 'all' یا دستگیرهٔ تابع یا سلولی از آن‌هاست")
        if rest:
            err("groupsummary",
                "ورودی اضافی؛ datavars فقط برای جدول است: "
                "groupsummary(T, groupvars, method, datavars)")
        include_missing, include_empty, incl = parse_options(
            opt_args, bins is not None)
        if bins is not None:
            if isinstance(bins, CellArray):
                items = bins.flat_column_major()
                if len(items) != len(specs):
                    err("groupsummary",
                        "groupbins سلولی به شمار متغیرهای "
                        "گروه‌بندی عنصر می‌خواهد")
                specs = [apply_bins(s, b, incl, n)
                         for s, b in zip(specs, items)]
            else:
                specs = [apply_bins(s, bins, incl, n)
                         for s in specs]
        combos, rows_of = group_rows(specs, n, include_missing,
                                     include_empty)
        # columns: multi-input handle over cell A pairs the
        # columns of the elements; everything else runs per
        # data column.
        multi = cell_a and len(elements) > 1 and any(
            kind == "handle" and
            (handle_arity(m) or 1) == len(elements)
            for kind, m in methods)
        if multi:
            widths = {m.shape[1] for m in elements}
            if len(widths) != 1:
                err("groupsummary",
                    "عنصرهای سلول A برای دستگیرهٔ چندورودی "
                    "هم‌عرض‌اند")
            columns = [(None, [m[:, c] for m in elements])
                       for c in range(elements[0].shape[1])]
        else:
            columns = [(None, [m[:, c]])
                       for m in elements
                       for c in range(m.shape[1])]
        blocks, _ = compute(it, methods, columns, rows_of)
        return finish_array(it, specs, combos, rows_of, blocks)

    def resolve_vars(T, arg, what):
        """Table variable selector -> list of column indices."""
        t = text_of(arg)
        if t is not None:
            if t not in T.names:
                err("groupsummary",
                    f"{what}: متغیر '{t}' در جدول نیست")
            return [T.names.index(t)]
        if isinstance(arg, (CellArray, StringArray)):
            items = arg.flat_column_major()
            if items and all(text_of(v) is not None
                             for v in items):
                return [resolve_vars(T, text_of(v), what)[0]
                        for v in items]
            err("groupsummary",
                f"{what} نام متغیر یا سلول نام‌هاست")
        if is_handle(arg):
            err("groupsummary",
                f"{what} با دستگیره و vartype و pattern "
                "پشتیبانی نمی‌شود؛ نام یا شمارهٔ متغیر بده")
        if isinstance(arg, np.ndarray) and \
                arg.dtype.kind == "b":
            return [i for i, v in enumerate(arg.ravel()) if v]
        a = numeric("groupsummary", arg, what)
        flat = a.ravel()
        if a.dtype.kind == "b":
            return [i for i, v in enumerate(flat) if v]
        idx = []
        for v in flat:
            if v != int(v) or not 1 <= int(v) <= len(T.names):
                err("groupsummary",
                    f"{what}: شمارهٔ متغیر میان 1 و "
                    f"{len(T.names)} است")
            idx.append(int(v) - 1)
        return idx

    def table_spec(T, idx):
        col = T.cols[idx]
        name = T.names[idx]
        n = T.height
        parsed = column_values("groupsummary", col, n,
                               "متغیر گروه‌بندی")
        if parsed is None:
            err("groupsummary",
                f"متغیر گروه‌بندی '{name}' بردار عددی یا متنی "
                "یا رده‌ای تک‌ستونی است")
        return make_spec(parsed, name)

    def table_data_column(T, idx):
        col = T.cols[idx]
        if isinstance(col, np.ndarray) and \
                col.dtype.kind in "biuf" and col.ndim == 2:
            return [col[:, c].astype(float)
                    for c in range(col.shape[1])]
        err("groupsummary",
            f"متغیر داده '{T.names[idx]}' عددی نیست؛ روش‌های "
            "groupsummary بر دادهٔ عددی می‌نشینند")

    def table_form(it, a):
        T = a[0]
        if getattr(T, "is_timetable", False):
            err("groupsummary",
                "timetable پشتیبانی نمی‌شود؛ جدول بده")
        if len(a) < 2:
            err("groupsummary",
                "G = groupsummary(T, groupvars[, method"
                "[, datavars]])")
        group_idx = resolve_vars(T, a[1], "groupvars")
        if not group_idx:
            err("groupsummary", "groupvars خالی است")
        specs = [table_spec(T, i) for i in group_idx]
        rest, opt_args = split_options(list(a[2:]))
        bins = None
        if rest and is_bins(rest[0]) and \
                parse_methods(rest[0]) is None:
            bins = rest.pop(0)
        methods = []
        datavars = None
        if rest:
            methods = parse_methods(rest[0])
            if methods is None:
                err("groupsummary",
                    "method یکی از " + " و ".join(METHODS) +
                    " و 'all' یا دستگیرهٔ تابع یا سلولی از "
                    "آن‌هاست")
            rest = rest[1:]
        if rest:
            datavars = rest.pop(0)
        if rest:
            err("groupsummary", "ورودی اضافی داده شد")
        include_missing, include_empty, incl = parse_options(
            opt_args, bins is not None)
        binned = bins is not None
        if binned:
            if isinstance(bins, CellArray):
                items = bins.flat_column_major()
                if len(items) != len(specs):
                    err("groupsummary",
                        "groupbins سلولی به شمار متغیرهای "
                        "گروه‌بندی عنصر می‌خواهد")
                specs = [apply_bins(s, b, incl, T.height)
                         for s, b in zip(specs, items)]
            else:
                specs = [apply_bins(s, bins, incl, T.height)
                         for s in specs]
        combos, rows_of = group_rows(specs, T.height,
                                     include_missing,
                                     include_empty)
        names, cols = [], []
        for j, spec in enumerate(specs):
            base = T.names[group_idx[j]]
            names.append(f"disc_{base}" if binned and
                         spec["kind"] == "categorical" and
                         text_of(bins) is None or
                         (binned and isinstance(bins, CellArray)
                          and text_of(
                              bins.flat_column_major()[j])
                          is None)
                         else base)
            cols.append(bg_column(spec, combos, j))
        names.append("GroupCount")
        cols.append(np.array([[float(len(r))] for r in rows_of]))
        if methods:
            # data columns: (label, [input vectors])
            handle_only = len(methods) == 1 and \
                methods[0][0] == "handle"
            arity = handle_arity(methods[0][1]) \
                if handle_only else None
            if handle_only and arity and arity > 1:
                if datavars is None or not isinstance(
                        datavars, CellArray):
                    err("groupsummary",
                        "دستگیرهٔ چندورودی datavars سلولی "
                        "می‌خواهد، یک عنصر برای هر ورودی")
                items = datavars.flat_column_major()
                if len(items) != arity:
                    err("groupsummary",
                        "datavars سلولی به شمار ورودی‌های "
                        "دستگیره عنصر می‌خواهد")
                var_lists = [resolve_vars(T, item, "datavars")
                             for item in items]
                if len({len(v) for v in var_lists}) != 1:
                    err("groupsummary",
                        "عنصرهای datavars هم‌طول‌اند تا جفت‌جفت "
                        "اجرا شوند")
                columns = []
                for pos in range(len(var_lists[0])):
                    inputs, labels = [], []
                    for vl in var_lists:
                        vecs = table_data_column(T, vl[pos])
                        if len(vecs) != 1:
                            err("groupsummary",
                                "متغیر دادهٔ دستگیرهٔ چندورودی "
                                "تک‌ستونی است")
                        inputs.append(vecs[0])
                        labels.append(T.names[vl[pos]])
                    columns.append(("_".join(labels), inputs))
            else:
                if datavars is None:
                    data_idx = [i for i in range(len(T.names))
                                if i not in group_idx and
                                isinstance(T.cols[i], np.ndarray)
                                and T.cols[i].dtype.kind
                                in "biuf"]
                else:
                    data_idx = resolve_vars(T, datavars,
                                            "datavars")
                columns = []
                for i in data_idx:
                    for vec in table_data_column(T, i):
                        columns.append((T.names[i], [vec]))
            blocks, _ = compute(it, methods, columns, rows_of)
            fun_no = 0
            for (kind, method), block in zip(methods, blocks):
                if kind == "handle":
                    fun_no += 1
                    prefix = f"fun{fun_no}"
                else:
                    prefix = method
                width = block.shape[1] // max(len(columns), 1) \
                    if columns else 0
                for label, _inputs in columns:
                    for _ in range(width):
                        names.append(f"{prefix}_{label}")
                for c in range(block.shape[1]):
                    cols.append(block[:, [c]])
        return multi_out(it, [TableArray(names, cols)])

    def groupsummary(it, a):
        if not a:
            err("groupsummary",
                "groupsummary(A, groupvars, method) یا "
                "groupsummary(T, groupvars, method, datavars)")
        if isinstance(a[0], TableArray):
            return table_form(it, a)
        if len(a) < 3:
            err("groupsummary",
                "B = groupsummary(A, groupvars, method)؛ "
                "method برای آرایه لازم است")
        return array_form(it, a)

    return {
        "discretize": (
            discretize,
            "Y = discretize(X, edges) | discretize(X, N) | "
            "discretize(X, edges, values) | discretize(X, "
            "edges, 'categorical'[, catnames])\n"
            "هر عنصر X در بازهٔ [edges(i), edges(i+1)) "
            "می‌نشیند (بازهٔ آخر بسته) و شمارهٔ بازه، یا "
            "values(i)، یا ردهٔ ترتیبی برمی‌گردد؛ بیرون از "
            "بازه‌ها و NaN مقدار NaN یا <undefined> می‌گیرند. "
            "با N لبه‌ها هم‌پهنا میان کمینه و بیشینهٔ X "
            "ساخته می‌شوند و [Y, E] لبه‌ها را نیز می‌دهد. "
            "'IncludedEdge','right' بازه‌ها را "
            "(edges(i), edges(i+1)] می‌کند (بازهٔ نخست بسته).\n"
            "مثال: Y = discretize([0.5 1.5 9], [0 1 2], [10 20])",
            (-1, 2), CAT),
        "groupsummary": (
            groupsummary,
            "B = groupsummary(A, groupvars, method) | "
            "[B, BG, BC] = groupsummary(A, groupvars, "
            "groupbins, method) | G = groupsummary(T, "
            "groupvars, method, datavars)\n"
            "خلاصهٔ گروهی به قرارداد متلب: گروه‌ها ترکیب‌های "
            "یکتای مرتبِ متغیرهای گروه‌بندی‌اند و هر سطر "
            "خروجی یک گروه است. روش‌ها 'sum' و 'mean' و "
            "'median' و 'mode' و 'var' و 'std' و 'min' و "
            "'max' و 'range' و 'nummissing' و 'numunique' و "
            "'nnz' و 'all'، سلولی از روش‌ها، یا دستگیرهٔ تابع "
            "(NaN در روش‌های نامی حذف می‌شود، در دستگیره نه). "
            "groupbins لبه‌ها یا شمار بازه‌ها یا 'none' است؛ "
            "'IncludeMissingGroups' و 'IncludeEmptyGroups' و "
            "'IncludedEdge' نیز هست. صورت جدولی جدول با "
            "GroupCount و ستون‌های <method>_<var> می‌دهد و "
            "datavars فقط مال جدول است.\n"
            "مثال: [B, BG, BC] = groupsummary([1;2;3;4], "
            "[1;1;2;2], 'mean')",
            (-1, 3), CAT),
    }
