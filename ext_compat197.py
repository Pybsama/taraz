"""Plan-2 step 197 (Lane 1): rmmissing / ismissing /
standardizeMissing documented-contract gaps, flagged at
step 185.  Overrides the phase-577 rmmissing and the mr.py
core ismissing / standardizeMissing (ext_compat modules
load after ext_phase* and may override).

Probing the pre-step code against the MathWorks pages
(rmmissing, ismissing, standardizeMissing) found, and this
module closes:
- rmmissing(A, dim) positional dim was an error; only the
  non-documented 'Dimension', dim name-value worked.
  dim=2 was rejected for string/categorical arrays and
  rmmissing on datetime/duration arrays was an error.
  Now dim 1 removes rows, dim 2 columns, for numeric
  (complex preserved; the old code silently cast to real),
  logical, string, categorical, datetime, duration and
  cellstr arrays, and dim combines with 'MinNumMissing'.
  An explicit dim on a vector is matrix semantics (the
  single row/column goes if it holds enough missing
  values); without dim a vector loses its missing
  elements, honouring 'MinNumMissing' (the old row-vector
  shortcut ignored it).  TF is a column for row removal,
  a row for column removal, and keeps a vector's shape.
- rmmissing on a cellstr kept '' rows; '' is the standard
  missing value for a cell array of character vectors.
  A cellstr table variable counts '' the same way.
- rmmissing(T, 'DataVariables', vars) was rejected; vars
  is a variable name, cellstr/string array of names, index
  vector, or logical mask.  Only the named variables are
  inspected for missing values; MinNumMissing counts
  missing elements across them.
- ismissing on a cellstr was an error ('' is missing, a
  <missing> string element is missing); ismissing(A,
  indicator) -- the documented second input, values also
  considered missing -- was an error for every type.
  Indicators: numeric vector, text (char/string/cellstr),
  datetime/duration/categorical values of the matching
  kind.  String "" and categorical <undefined> and NaT
  and duration NaN keep their standard meanings.
- standardizeMissing on a cellstr was an error (sentinel
  text becomes ''); on a table with mixed indicators
  {-99, 'N/A'} the numeric sentinel was silently not
  applied (the per-column error was swallowed); and
  'DataVariables' was rejected.  Mixed indicator cells
  now apply per variable type, inapplicable indicators
  leave a table variable unchanged, and a mismatched
  indicator on a non-table input is an error by name.
  Complex data keeps its imaginary part.

Preserved Taraz extensions from phase 577, pinned by the
guard test: 'Dimension' as a dim alias (conflicting with
a positional dim is an error), 'OutlierMethod' /
'ThresholdFactor' row removal on numeric data and tables,
and the third info output.  None of these is MathWorks
rmmissing syntax; they stay for compatibility.

Assumptions where the pages are silent in my reading:
dim beyond 2 is rejected (Taraz arrays are 2-D here);
ismissing(T) returns one logical column per variable
(any missing element in that variable's row); a general
cell array element that is a numeric/datetime/duration/
categorical scalar is judged by its own missing value,
other cell contents are rejected by name.

Witness: test_compat197.py -- 18 of 21 guard tests red
before (6 failures + 12 errors; the 3 passing pinned
already-working forms), 21 green after; reference values
hand-computed.
"""
import math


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
    StructArray = H["StructArray"]
    CAT = "آمار و احتمال"
    GRID_KINDS = {"StringArray": "string",
                  "DateTimeArray": "datetime",
                  "DurationArray": "duration",
                  "CategoricalArray": "categorical"}
    OUTLIERS = ("none", "median", "quartiles", "mean")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def kind_of(v):
        if isinstance(v, TableArray):
            return "table"
        if isinstance(v, CellArray):
            return "cell"
        if isinstance(v, str):
            return "char"
        return GRID_KINDS.get(type(v).__name__, "numeric")

    # ---------- indicators ----------
    def parse_indicators(ind):
        """-> {numeric: [..], text: {..}, datetime: [..],
        duration: [..]}; a cell array may mix kinds (the
        documented table form {-99, 'N/A'})."""
        out = {"numeric": [], "text": set(),
               "datetime": [], "duration": []}
        _collect(ind, out)
        return out

    def _collect(ind, out):
        if isinstance(ind, CellArray):
            for row in ind.data:
                for v in row:
                    _collect(v, out)
            return
        text = text_of(ind)
        if text is not None:
            out["text"].add(text)
            return
        kind = GRID_KINDS.get(type(ind).__name__)
        if kind in ("string", "categorical"):
            out["text"].update(
                v for row in ind.data for v in row
                if v is not None)
            return
        if kind in ("datetime", "duration"):
            out[kind].extend(
                float(v) for row in ind.data for v in row
                if not (isinstance(v, float)
                        and math.isnan(v)))
            return
        try:
            arr = np.asarray(as_array(ind))
        except EvalError:
            raise
        except Exception:
            err("ismissing",
                "indicator عددی یا متن یا datetime یا "
                "duration یا categorical است")
        if arr.dtype.kind not in "biufc":
            err("ismissing",
                "indicator عددی یا متن یا datetime یا "
                "duration یا categorical است")
        out["numeric"].extend(arr.ravel().tolist())

    def has_indicator(parsed, *kinds):
        return any(parsed[k] for k in kinds)

    # ---------- missing mask ----------
    def cell_element_missing(name, v, parsed):
        if isinstance(v, str):
            return v == "" or v in parsed["text"]
        kind = GRID_KINDS.get(type(v).__name__)
        if kind in ("string", "categorical"):
            if v.size != 1:
                err(name, "خانهٔ سلول متن یا مقدار اسکالر است")
            x = v.data[0][0]
            return x is None or x in parsed["text"]
        if kind in ("datetime", "duration"):
            if v.size != 1:
                err(name, "خانهٔ سلول متن یا مقدار اسکالر است")
            x = float(v.data[0][0])
            return math.isnan(x) or x in parsed[kind]
        if type(v) is np.ndarray and v.size == 1 \
                and v.dtype.kind in "biufc":
            x = v.ravel()[0]
            return bool(np.isnan(x)) or \
                any(x == s for s in parsed["numeric"])
        err(name, "ismissing روی سلول فقط برای cellstr و "
                  "مقدارهای اسکالر است")

    def missing_mask(name, v, parsed=None):
        """2-D bool ndarray, same shape as v (table: one
        column per variable)."""
        if parsed is None:
            parsed = parse_indicators(np.empty((0, 0)))
        kind = kind_of(v)
        if kind == "table":
            cols = []
            for col in v.cols:
                try:
                    sub = missing_mask(name, col, parsed)
                except EvalError:
                    sub = np.zeros((v.height, 1), dtype=bool)
                cols.append(sub.any(axis=1, keepdims=True)
                            if sub.shape[1] else
                            np.zeros((v.height, 1), dtype=bool))
            return np.hstack(cols) if cols else \
                np.zeros((v.height, 0), dtype=bool)
        if kind == "char":
            return np.array([[v in parsed["text"]]], dtype=bool)
        if kind in ("string", "categorical"):
            return np.array(
                [[x is None or x in parsed["text"]
                  for x in row] for row in v.data],
                dtype=bool).reshape(v.shape)
        if kind in ("datetime", "duration"):
            return np.array(
                [[math.isnan(float(x)) or
                  float(x) in parsed[kind] for x in row]
                 for row in v.data],
                dtype=bool).reshape(v.shape)
        if kind == "cell":
            if getattr(v, "_nd_shape", None) is not None:
                err(name, "سلول چندبعدی پشتیبانی نمی‌شود")
            return np.array(
                [[cell_element_missing(name, x, parsed)
                  for x in row] for row in v.data],
                dtype=bool).reshape(v.shape)
        arr = np.asarray(as_array(v))
        if arr.dtype.kind not in "biufc":
            err(name, "ورودی عددی یا رشته یا categorical یا "
                      "datetime یا duration یا cellstr یا "
                      "جدول است")
        if arr.dtype == bool:
            mask = np.zeros(arr.shape, dtype=bool)
        elif np.iscomplexobj(arr):
            mask = np.isnan(arr.real) | np.isnan(arr.imag)
        else:
            mask = np.isnan(arr.astype(float))
        for s in parsed["numeric"]:
            mask = mask | (arr == s)
        return np.asarray(mask, dtype=bool).reshape(arr.shape)

    # ---------- slicing ----------
    def slice_rows(v, keep):
        if type(v) is np.ndarray:
            return v[keep]
        if isinstance(v, CellArray):
            return CellArray([list(v.data[i]) for i in keep],
                             ncols=v.shape[1])
        if isinstance(v, StructArray):
            return StructArray(v.fields,
                               [list(v.data[i]) for i in keep])
        if hasattr(v, "_spawn"):
            return v._spawn([list(v.data[i]) for i in keep])
        return v

    def slice_cols(v, keep):
        if type(v) is np.ndarray:
            return v[:, keep]
        if isinstance(v, CellArray):
            return CellArray([[v.data[i][j] for j in keep]
                              for i in range(v.shape[0])])
        if isinstance(v, StructArray):
            return StructArray(
                v.fields,
                [[v.data[i][j] for j in keep]
                 for i in range(v.shape[0])])
        if hasattr(v, "_spawn"):
            return v._spawn([[v.data[i][j] for j in keep]
                             for i in range(v.shape[0])])
        err("rmmissing", "این نوع با dim=2 برش نمی‌خورد")

    def copy_value(v):
        if type(v) is np.ndarray:
            return v.copy()
        if isinstance(v, CellArray):
            return CellArray([list(r) for r in v.data],
                             ncols=v.shape[1])
        if isinstance(v, StructArray):
            return StructArray(v.fields,
                               [list(r) for r in v.data])
        if hasattr(v, "_spawn"):
            return v._spawn([list(r) for r in v.data])
        return v

    # ---------- DataVariables ----------
    def data_variables(name, table, sel):
        names = table.names
        text = text_of(sel)
        if text is not None:
            wanted = [text]
        elif isinstance(sel, StringArray):
            wanted = [x for row in sel.data for x in row]
        elif isinstance(sel, CellArray):
            wanted = []
            for row in sel.data:
                for x in row:
                    t = text_of(x)
                    if t is None:
                        err(name, "DataVariables نام متغیرها "
                                  "یا شاخص یا ماسک منطقی است")
                    wanted.append(t)
        elif type(sel) is np.ndarray and sel.dtype == bool:
            if sel.size != table.width:
                err(name, "ماسک منطقی DataVariables به شمار "
                          "متغیرهای جدول است")
            return [i for i, b in enumerate(sel.ravel()) if b]
        elif type(sel) is np.ndarray \
                and sel.dtype.kind in "iuf":
            idx = []
            for x in sel.ravel():
                if float(x) != int(x) \
                        or not 1 <= int(x) <= table.width:
                    err(name, "شاخص DataVariables میان 1 و "
                              "شمار متغیرهای جدول است")
                idx.append(int(x) - 1)
            return idx
        else:
            err(name, "DataVariables نام متغیرها یا شاخص یا "
                      "ماسک منطقی است؛ vartype و pattern "
                      "پشتیبانی نمی‌شود")
        idx = []
        for w in wanted:
            if w not in names:
                err(name, f"متغیر '{w}' در جدول نیست")
            idx.append(names.index(w))
        return idx

    def positive_int(name, value, what):
        try:
            x = float(H["scalar"](value))
        except EvalError:
            err(name, f"{what} عدد صحیح مثبت است")
        if x < 1 or x != int(x) or not math.isfinite(x):
            err(name, f"{what} عدد صحیح مثبت است")
        return int(x)

    # ---------- ismissing ----------
    def ismissing(it, a):
        if not 1 <= len(a) <= 2:
            err("ismissing",
                "TF = ismissing(A) یا TF = ismissing(A, "
                "indicator)")
        parsed = parse_indicators(a[1]) if len(a) == 2 else None
        return missing_mask("ismissing", a[0], parsed)

    # ---------- standardizeMissing ----------
    def standardize(name, v, parsed, in_table):
        """Returns the standardized value, or None when the
        indicators do not apply to this type (table columns
        only; a bare input errors instead)."""
        kind = kind_of(v)

        def inapplicable(msg):
            if in_table:
                return None
            err(name, msg)

        if kind == "numeric":
            arr = np.asarray(as_array(v))
            if arr.dtype.kind not in "biufc" or arr.dtype == bool:
                return inapplicable(
                    "داده عددی یا رشته یا categorical یا "
                    "datetime یا duration یا cellstr یا جدول "
                    "است")
            if not parsed["numeric"]:
                return inapplicable(
                    "شاخص دادهٔ عددی عددی است")
            out = np.array(arr, copy=True)
            if not np.iscomplexobj(out) \
                    and out.dtype.kind in "biu":
                out = out.astype(float)
            for s in parsed["numeric"]:
                if isinstance(s, float) and math.isnan(s):
                    continue
                out[out == s] = np.nan
            return out
        if kind == "char":
            if not parsed["text"]:
                return inapplicable("شاخص دادهٔ متنی متن است")
            return "" if v in parsed["text"] else v
        if kind in ("string", "categorical"):
            if not parsed["text"]:
                return inapplicable(
                    "شاخص دادهٔ رشته‌ای یا categorical متن است")
            return v._spawn([
                [None if x in parsed["text"] else x
                 for x in row] for row in v.data])
        if kind in ("datetime", "duration"):
            if not parsed[kind]:
                return inapplicable(
                    f"شاخص دادهٔ {kind} از همان نوع است")
            sent = set(parsed[kind])
            return v._spawn([
                [np.nan if float(x) in sent else x
                 for x in row] for row in v.data])
        if kind == "cell":
            if not parsed["text"]:
                return inapplicable("شاخص cellstr متن است")
            rows = []
            for row in v.data:
                out_row = []
                for x in row:
                    if isinstance(x, str):
                        out_row.append(
                            "" if x in parsed["text"] else x)
                    elif isinstance(x, StringArray) \
                            and x.size == 1:
                        t = x.data[0][0]
                        out_row.append(
                            "" if t in parsed["text"] else x)
                    else:
                        return inapplicable(
                            "standardizeMissing روی سلول فقط "
                            "برای cellstr است")
                rows.append(out_row)
            return CellArray(rows, ncols=v.shape[1])
        return inapplicable(
            "داده عددی یا رشته یا categorical یا datetime "
            "یا duration یا cellstr یا جدول است")

    def standardize_missing(it, a):
        name = "standardizeMissing"
        if len(a) < 2:
            err(name, "B = standardizeMissing(A, indicators) "
                      "یا B = standardizeMissing(T, "
                      "indicators, 'DataVariables', vars)")
        data, parsed = a[0], parse_indicators(a[1])
        opts = H["name_value"](name, list(a[2:]),
                               ["DataVariables"])
        if isinstance(data, TableArray):
            selected = data_variables(
                name, data, opts["DataVariables"]) \
                if "DataVariables" in opts \
                else list(range(data.width))
            cols = []
            for i, col in enumerate(data.cols):
                if i not in selected:
                    cols.append(copy_value(col))
                    continue
                out = standardize(name, col, parsed, True)
                cols.append(copy_value(col) if out is None
                            else out)
            return data._like(data.names, cols)
        if opts:
            err(name, "'DataVariables' مال جدول است")
        return standardize(name, data, parsed, False)

    # ---------- rmmissing ----------
    def outlier_mask(col, method, factor):
        x = np.asarray(col, dtype=float)
        finite = np.isfinite(x)
        mask = np.zeros(len(x), dtype=bool)
        if finite.sum() < 4:
            return mask
        v = x[finite]
        if method == "median":
            med = np.median(v)
            mad = np.median(np.abs(v - med)) * 1.4826
            if mad == 0:
                return mask
            mask = finite & (np.abs(x - med) > factor * mad)
        elif method == "quartiles":
            q1, q3 = np.percentile(v, [25, 75])
            iqr = q3 - q1
            if iqr == 0:
                return mask
            mask = finite & ((x < q1 - factor * iqr) |
                             (x > q3 + factor * iqr))
        else:                                        # mean
            mu, sd = v.mean(), v.std(ddof=1)
            if sd == 0:
                return mask
            mask = finite & (np.abs(x - mu) > factor * sd)
        return mask

    def rmmissing(it, a):
        name = "rmmissing"
        if not a:
            err(name, "R = rmmissing(A) یا R = rmmissing(A, "
                      "dim) یا R = rmmissing(A, "
                      "'MinNumMissing', n)")
        x, rest = a[0], list(a[1:])
        dim = None
        if rest and type(rest[0]) is np.ndarray \
                and rest[0].size == 1 \
                and rest[0].dtype.kind in "iuf":
            dim = positive_int(name, rest[0], "dim")
            if dim not in (1, 2):
                err(name, "dim یک یا دو است")
            rest = rest[1:]
        opts = H["name_value"](
            name, rest,
            ["MinNumMissing", "DataVariables", "Dimension",
             "OutlierMethod", "ThresholdFactor"])
        if "Dimension" in opts:
            alias = positive_int(name, opts["Dimension"],
                                 "Dimension")
            if alias not in (1, 2):
                err(name, "Dimension یک یا دو است")
            if dim is not None and dim != alias:
                err(name, "dim جایگاهی با 'Dimension' "
                          "نمی‌خواند")
            dim = alias
        min_missing = positive_int(
            name, opts["MinNumMissing"], "MinNumMissing") \
            if "MinNumMissing" in opts else 1
        outlier = "none"
        if "OutlierMethod" in opts:
            t = text_of(opts["OutlierMethod"])
            if t is None or t.strip().lower() not in OUTLIERS:
                err(name, "OutlierMethod یکی از "
                          + " و ".join(OUTLIERS) + " است")
            outlier = t.strip().lower()
        factor = {"median": 3.0, "quartiles": 1.5,
                  "mean": 3.0}.get(outlier, 3.0)
        if "ThresholdFactor" in opts:
            try:
                factor = float(H["scalar"](
                    opts["ThresholdFactor"]))
            except EvalError:
                err(name, "ThresholdFactor عدد مثبت است")
            if not math.isfinite(factor) or factor <= 0:
                err(name, "ThresholdFactor عدد مثبت است")

        if isinstance(x, TableArray):
            if dim is not None:
                err(name, "برای جدول dim نیست؛ سطر حذف "
                          "می‌شود و 'DataVariables' متغیرها "
                          "را برمی‌گزیند")
            selected = data_variables(
                name, x, opts["DataVariables"]) \
                if "DataVariables" in opts \
                else list(range(x.width))
            counts = np.zeros(x.height, dtype=int)
            out_mask = np.zeros(x.height, dtype=bool)
            for i in selected:
                col = x.cols[i]
                try:
                    counts += missing_mask(
                        name, col).sum(axis=1)
                except EvalError:
                    if "DataVariables" in opts:
                        raise
                    continue
                if outlier != "none" \
                        and type(col) is np.ndarray \
                        and col.dtype.kind in "iufc":
                    mag = np.abs(col.astype(
                        complex if np.iscomplexobj(col)
                        else float))
                    for j in range(mag.shape[1]):
                        out_mask |= outlier_mask(
                            mag[:, j], outlier, factor)
            if outlier != "none" and not any(
                    type(x.cols[i]) is np.ndarray
                    for i in selected):
                err(name, "OutlierMethod ستون عددی می‌خواهد")
            removed = (counts >= min_missing) | out_mask
            keep = [i for i in range(x.height)
                    if not removed[i]]
            cols = [slice_rows(col, keep) for col in x.cols]
            rowtimes = slice_rows(x.rowtimes, keep) \
                if x.rowtimes is not None else None
            rownames = [x.rownames[i] for i in keep] \
                if x.rownames else None
            y = TableArray(x.names, cols, rownames, rowtimes,
                           x.time_name)
            return _out(it, y, removed, outlier,
                        removed.reshape(-1, 1))

        if "DataVariables" in opts:
            err(name, "'DataVariables' مال جدول است")
        mask = missing_mask(name, x)
        shape = mask.shape
        if dim is not None:
            axis = dim - 1
        elif min(shape) == 1 and max(shape) > 1:
            axis = 1 if shape[0] == 1 else 0
        else:
            axis = 0
        counts = mask.sum(axis=1 - axis)
        removed = counts >= min_missing
        if outlier != "none":
            if type(x) is not np.ndarray \
                    or x.dtype.kind not in "iufc":
                err(name, "OutlierMethod دادهٔ عددی می‌خواهد")
            mag = np.abs(x.astype(
                complex if np.iscomplexobj(x) else float))
            if min(shape) == 1 and dim is None:
                removed = removed | outlier_mask(
                    mag.ravel(), outlier, factor)
            elif axis == 0:
                for j in range(mag.shape[1]):
                    removed = removed | outlier_mask(
                        mag[:, j], outlier, factor)
            else:
                for i in range(mag.shape[0]):
                    removed = removed | outlier_mask(
                        mag[i, :], outlier, factor)
        keep = [i for i in range(len(removed))
                if not removed[i]]
        y = slice_rows(x, keep) if axis == 0 \
            else slice_cols(x, keep)
        tf = removed.reshape(-1, 1) if axis == 0 \
            else removed.reshape(1, -1)
        return _out(it, y, removed, outlier, tf)

    def _out(it, y, removed, outlier, tf):
        def num(v):
            return np.array([[float(v)]])
        fields = ["removedCount", "keptCount", "outlierMethod"]
        row = {"removedCount": num(int(removed.sum())),
               "keptCount": num(len(removed)
                                - int(removed.sum())),
               "outlierMethod": outlier}
        return multi_out(it, [y, tf.astype(bool),
                              StructArray(fields, [[row]])])

    return {
        "rmmissing": (
            rmmissing,
            "R = rmmissing(A)  یا  [R, TF] = rmmissing(A, dim)"
            "  یا  R = rmmissing(A, 'MinNumMissing', n)  یا  "
            "R = rmmissing(T, 'DataVariables', vars)\n"
            "حذف سطرها (dim=1) یا ستون‌های (dim=2) دارای "
            "دست‌کم n مقدار گمشده؛ بردار بی‌dim عنصرهای "
            "گمشده‌اش را از دست می‌دهد. گمشده یعنی NaN و "
            "<missing> و <undefined> و NaT و duration گمشده و "
            "'' در cellstr. TF ماسک حذف است (ستونی برای سطر، "
            "سطری برای ستون). در جدول فقط متغیرهای "
            "DataVariables بازرسی می‌شوند. افزونهٔ تراز: "
            "'OutlierMethod' و خروجی سوم info.\n"
            "مثال: [R, TF] = rmmissing([1 NaN 3; 4 5 6], 2)",
            (-1, 3), CAT),
        "ismissing": (
            ismissing,
            "TF = ismissing(A)  یا  TF = ismissing(A, "
            "indicator)\n"
            "عنصرهای گمشده: NaN عددی، رشتهٔ <missing>، "
            "categorical ‏<undefined>، NaT، duration گمشده و "
            "'' در cellstr؛ برای جدول هر متغیر یک ستون "
            "منطقی می‌دهد. indicator مقدارهایی است که افزون "
            "بر گمشدهٔ استاندارد گمشده شمرده می‌شوند.\n"
            "مثال: TF = ismissing({'a','','b'}, 'b')",
            (-2, 1), CAT),
        "standardizeMissing": (
            standardize_missing,
            "B = standardizeMissing(A, indicators)  یا  "
            "B = standardizeMissing(T, indicators, "
            "'DataVariables', vars)\n"
            "مقادیر نگهبان را به گمشدهٔ استاندارد نوع داده "
            "بدل می‌کند: NaN عددی، <missing> رشته، "
            "<undefined> categorical، NaT، duration گمشده و "
            "'' در cellstr. در جدول شاخص‌های آمیخته "
            "{-99, 'N/A'} هر یک بر متغیر هم‌نوعش می‌نشیند.\n"
            "مثال: B = standardizeMissing({'a','N/A'}, 'N/A')",
            (-1, 1), CAT),
    }
