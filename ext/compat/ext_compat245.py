"""Plan-2 step 245 (Lane 1): rows2vars.

rows2vars was entirely undefined in Taraz, although the
other documented table reshapes (stack/unstack step 209,
movevars step 213, join family step 205) exist, so the
standard "rows become variables" reorientation died at
first call.  This module implements the MathWorks
table.rows2vars contract:

- T2 = rows2vars(T1[,Name,Value]): T1 a table or
  timetable, T2 always a table.  T2's first variable,
  OriginalVariableNames, is a cellstr column holding the
  names of the reoriented variables of T1; each remaining
  variable of T2 corresponds to one row of T1, named from
  T1's row names or row times, or Var1..VarN when T1 has
  neither.  If the contents of a row concatenate (same
  kind, with numeric/logical promoting to double and
  string/cellstr promoting to string, as vertcat does),
  the variables of T2 are arrays of that kind; otherwise
  they are cell arrays holding each element as it was
  (a numeric element stays a 1-by-w array, a cellstr
  element stays char), exactly the documented mixed-type
  behaviour.
- 'VariableNamesSource': the T1 variable (name, positive
  integer index, or one-true logical vector) whose values
  name T2's variables; that variable is not reoriented.
  Values convert to strings (text, numeric, logical,
  categorical, datetime as yyyy-MM-dd HH:mm:ss, duration
  in its display unit).
- 'DataVariables': names (char, string array, cellstr),
  indices, or a logical vector selecting the variables
  that become rows of T2, in the order given; the rest
  are discarded.  It cannot also name the
  VariableNamesSource variable.
- 'VariableNamingRule','modify' (default) makes the taken
  names valid identifiers the makeValidName way (invalid
  characters become '_', whitespace is dropped and the
  next letter capitalised, a leading non-letter gets an
  'x' prefix: the documented row time
  2016-06-09 06:03:00 -> x2016_06_0906_03_00);
  'preserve' keeps them.  Either way duplicate names,
  including a clash with OriginalVariableNames, are
  uniquified with _1, _2, ... as MATLAB must.

Rejected by name, never approximated: non-table input,
pattern / function-handle variable selectors, a
VariableNamesSource that is multicolumn, missing-valued
or of a kind with no string conversion here
(calendarDuration, struct, sparse, nested table),
categorical data variables whose category sets differ
(their vertcat category union is not guessed), and
unknown options or naming rules.

Witness: test_compat245.py -- 10 of 11 guard tests red
before (all undefined-function errors; the rejection test
passed vacuously), green after; reference values are the
MathWorks page's own patients / Boston timetable /
VariableNamesSource / DataVariables examples.
Builtins +1 (2712 -> 2713).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    DateTimeArray = H["DateTimeArray"]
    DurationArray = H["DurationArray"]
    CalendarDurationArray = H["CalendarDurationArray"]
    from_datenum = H["from_datenum"]
    CAT = "جدول"
    NAME = "rows2vars"

    def err(msg):
        raise EvalError(f"{NAME}: {msg}")

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    # ---------- variable selection ----------
    def select_vars(arg, table, what, single=False):
        """Names / indices / logical vector -> [indices]."""
        t = text_of(arg)
        if t is not None:
            if t not in table.names:
                err(f"{what}: متغیر '{t}' در جدول نیست")
            return [table.names.index(t)]
        if isinstance(arg, (CellArray, StringArray)):
            items = arg.flat_column_major()
            if items and all(text_of(v) is not None
                             for v in items):
                if single:
                    err(f"{what} یک متغیر را مشخص می‌کند")
                out = []
                for v in items:
                    out += select_vars(text_of(v), table,
                                       what)
                return out
            err(f"{what} نام متغیر یا سلول نام‌هاست")
        if is_handle(arg) or \
                type(arg).__name__ in ("VarTypeSelector",
                                       "PatternArray"):
            err(f"{what} با pattern و دستگیره و vartype "
                "پشتیبانی نمی‌شود؛ نام یا شمارهٔ متغیر بده")
        if type(arg) is np.ndarray and arg.dtype == bool:
            a = arg          # as_array would make it double
        else:
            try:
                a = np.asarray(as_array(arg))
            except Exception:
                err(f"{what} نام یا شمارهٔ متغیر است")
        if a.dtype.kind == "b":
            flat = a.ravel(order="F")
            if flat.size != len(table.names):
                err(f"بردار منطقی {what} به شمار متغیرهای "
                    "جدول است")
            idx = [i for i, v in enumerate(flat) if v]
            if single and len(idx) != 1:
                err(f"بردار منطقی {what} دقیقاً یک true دارد")
            return idx
        if a.dtype.kind not in "iuf" or a.size == 0:
            err(f"{what} نام یا شمارهٔ متغیر است")
        idx = []
        for v in a.ravel(order="F"):
            if v != int(v) or \
                    not 1 <= int(v) <= len(table.names):
                err(f"{what}: شمارهٔ متغیر میان 1 و "
                    f"{len(table.names)} است")
            idx.append(int(v) - 1)
        if single and len(idx) != 1:
            err(f"{what} یک متغیر را مشخص می‌کند")
        return idx

    # ---------- names taken from the input ----------
    def make_valid(text):
        out = []
        cap_next = False
        for ch in text:
            if ch.isspace():
                cap_next = True
                continue
            if ch.isalnum() or ch == "_":
                out.append(ch.upper() if cap_next else ch)
            else:
                out.append("_")
            cap_next = False
        name = "".join(out)
        if not name or not name[0].isalpha():
            name = "x" + name
        return name[:63]

    def uniquify(names, taken):
        out = []
        for name in names:
            base, cand, k = name, name, 0
            while cand in taken:
                k += 1
                cand = f"{base}_{k}"
            taken.add(cand)
            out.append(cand)
        return out

    def datetime_text(num):
        if num != num:                      # NaT
            err("نام برگرفته از datetime گمشده (NaT) است")
        dt = from_datenum(float(num))
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    DUR_UNITS = {"y": (365.2425, "yr"), "d": (1.0, "days"),
                 "h": (1 / 24, "hr"), "m": (1 / 1440, "min"),
                 "s": (1 / 86400, "sec"),
                 "ms": (1 / 86400000, "ms")}

    def duration_text(days, unit):
        if days != days:
            err("نام برگرفته از duration گمشده است")
        scale, suffix = DUR_UNITS.get(unit, DUR_UNITS["d"])
        return f"{days / scale:.15g} {suffix}"

    def value_text(col, row):
        """One element of a name-source column -> string."""
        if type(col) is np.ndarray:
            v = col[row, 0]
            if col.dtype.kind == "b":
                return "true" if v else "false"
            if col.dtype.kind == "c":
                return (f"{v.real:.15g}{v.imag:+.15g}i"
                        if v.imag else f"{v.real:.15g}")
            return f"{float(v):.15g}"
        if isinstance(col, (StringArray, CategoricalArray)):
            v = col.data[row][0]
            if v is None:
                err("نام برگرفته از مقدار گمشده است")
            return str(v)
        if isinstance(col, CellArray):
            v = col.data[row][0]
            t = text_of(v)
            if t is None:
                err("متغیر منبع نام سلولیِ متنی است؛ "
                    "محتوای غیرمتنی به نام بدل نمی‌شود")
            return t
        if isinstance(col, DateTimeArray):
            return datetime_text(col.data[row][0])
        if isinstance(col, DurationArray):
            return duration_text(col.data[row][0], col.unit)
        err("متغیر منبع نام از این گونه به رشته بدل "
            "نمی‌شود؛ متنی یا عددی یا datetime بده")

    def source_names(table, source_idx):
        col = table.cols[source_idx]
        width = col.shape[1] if hasattr(col, "shape") else 1
        if width != 1:
            err("متغیر VariableNamesSource تک‌ستونی است؛ "
                "شمار نام‌ها با شمار سطرها برابر است")
        return [value_text(col, r)
                for r in range(table.height)]

    # ---------- row contents ----------
    def kind_of(col):
        if type(col) is np.ndarray:
            if col.dtype.kind == "b":
                return "logical"
            if col.dtype.kind in "iufc":
                return "numeric"
            err("متغیر داده‌ای از این گونه پشتیبانی نمی‌شود")
        if isinstance(col, StringArray):
            return "string"
        if isinstance(col, CellArray):
            return "cell"
        if isinstance(col, CategoricalArray):
            return "categorical"
        if isinstance(col, DateTimeArray):
            return "datetime"
        if isinstance(col, DurationArray):
            return "duration"
        if isinstance(col, CalendarDurationArray):
            return "calendarduration"
        err(f"متغیر داده‌ای گونهٔ {type(col).__name__} "
            "پشتیبانی نمی‌شود")

    def is_cellstr(col):
        return isinstance(col, CellArray) and all(
            text_of(v) is not None
            for row in col.data for v in row)

    def row_element(col, row):
        """The element as it sits in a cell fallback."""
        if type(col) is np.ndarray:
            return col[row:row + 1, :].copy()
        if isinstance(col, CellArray):
            if col.shape[1] == 1:
                return col.data[row][0]
            return CellArray([list(col.data[row])])
        return col._spawn([list(col.data[row])])

    def build_column(cols, kinds, row):
        """Output variable for input row `row`."""
        widths = {c.shape[1] for c in cols}
        kind_set = set(kinds)
        if len(widths) == 1:
            if kind_set <= {"numeric", "logical"}:
                rows = [np.asarray(c[row:row + 1, :],
                                   dtype=complex
                                   if any(
                                       type(x) is np.ndarray
                                       and x.dtype.kind == "c"
                                       for x in cols)
                                   else float)
                        for c in cols]
                if all(k == "logical" for k in kinds):
                    return np.vstack(
                        [c[row:row + 1, :] for c in cols])
                return np.vstack(rows)
            if kind_set == {"string"} or \
                    (kind_set <= {"string", "cell"} and
                     all(k == "string" or is_cellstr(c)
                         for c, k in zip(cols, kinds))):
                rows = []
                for c, k in zip(cols, kinds):
                    if k == "string":
                        rows.append(list(c.data[row]))
                    else:
                        rows.append([text_of(v)
                                     for v in c.data[row]])
                return StringArray(rows)
            if kind_set == {"cell"}:
                return CellArray(
                    [list(c.data[row]) for c in cols])
            if kind_set == {"categorical"}:
                first = cols[0]
                if any(c.cats != first.cats or
                       c.ordinal != first.ordinal
                       for c in cols[1:]):
                    err("متغیرهای categorical با مجموعهٔ "
                        "رده‌های متفاوت پشتیبانی نمی‌شود")
                return CategoricalArray(
                    [list(c.data[row]) for c in cols],
                    first.cats, first.ordinal)
            if kind_set in ({"datetime"}, {"duration"},
                            {"calendarduration"}):
                return cols[0]._spawn(
                    [list(c.data[row]) for c in cols])
        return CellArray([[row_element(c, row)]
                          for c in cols])

    # ---------- the builtin ----------
    def rows2vars(it, a):
        if not a or not isinstance(a[0], TableArray):
            err("T2 = rows2vars(T1)؛ T1 جدول یا timetable "
                "است")
        table = a[0]
        opts = H["name_value"](
            NAME, list(a[1:]),
            ["VariableNamesSource", "DataVariables",
             "VariableNamingRule"])
        rule = "modify"
        if "VariableNamingRule" in opts:
            v = text_of(opts["VariableNamingRule"])
            if v is None or v.strip().lower() not in \
                    ("modify", "preserve"):
                err("VariableNamingRule یکی از 'modify' و "
                    "'preserve' است")
            rule = v.strip().lower()
        source_idx = None
        if "VariableNamesSource" in opts:
            source_idx = select_vars(
                opts["VariableNamesSource"], table,
                "VariableNamesSource", single=True)[0]
        if "DataVariables" in opts:
            data_idx = select_vars(opts["DataVariables"],
                                   table, "DataVariables")
            if len(set(data_idx)) != len(data_idx):
                err("DataVariables متغیر تکراری دارد")
        else:
            data_idx = [i for i in range(len(table.names))
                        if i != source_idx]
        if not data_idx:
            err("متغیر داده‌ای برای بازجهت‌گیری نیست")
        if source_idx is not None and source_idx in data_idx:
            err("VariableNamesSource نمی‌تواند در "
                "DataVariables هم باشد")
        if source_idx is not None:
            raw_names = source_names(table, source_idx)
        elif table.rownames:
            raw_names = list(table.rownames)
        elif table.is_timetable:
            times = table.rowtimes
            raw_names = [
                datetime_text(times.data[r][0])
                if isinstance(times, DateTimeArray)
                else duration_text(times.data[r][0],
                                   times.unit)
                for r in range(table.height)]
        else:
            raw_names = [f"Var{r + 1}"
                         for r in range(table.height)]
        if any(not str(n) for n in raw_names):
            err("نام برگرفته خالی است")
        if rule == "modify":
            raw_names = [make_valid(str(n))
                         for n in raw_names]
        names = ["OriginalVariableNames"] + uniquify(
            [str(n) for n in raw_names],
            {"OriginalVariableNames"})
        cols_data = [table.cols[i] for i in data_idx]
        kinds = [kind_of(c) for c in cols_data]
        out_cols = [CellArray(
            [[table.names[i]] for i in data_idx])]
        for r in range(table.height):
            out_cols.append(build_column(cols_data, kinds,
                                         r))
        return TableArray(names, out_cols)

    return {
        "rows2vars": (
            rows2vars,
            "T2 = rows2vars(T1)  یا  T2 = rows2vars(T1, "
            "'VariableNamesSource', var, 'DataVariables', "
            "vars, 'VariableNamingRule', rule)\n"
            "سطرهای جدول یا timetable ‏T1 را متغیرهای جدول "
            "T2 می‌کند (خروجی همیشه جدول است): نخستین متغیر "
            "OriginalVariableNames نام متغیرهای T1 را در "
            "سلول متنی دارد و هر متغیر دیگر یک سطر T1 است، "
            "با نام برگرفته از نام سطر یا زمان سطر یا "
            "Var1..VarN. اگر محتوای سطرها به هم بچسبد "
            "متغیرها آرایه‌اند وگرنه سلولی. "
            "'VariableNamesSource' متغیری از T1 است که "
            "مقادیرش نام متغیرهای T2 می‌شود و خودش "
            "بازجهت‌گیری نمی‌شود؛ 'DataVariables' متغیرهای "
            "داده را برمی‌گزیند و بقیه را می‌اندازد؛ "
            "'VariableNamingRule' ‏'modify' (پیش‌فرض، نام‌ها "
            "شناسهٔ معتبر می‌شوند) یا 'preserve' است و "
            "نام‌های تکراری با _1 یکتا می‌شوند.\n"
            "مثال: T2 = rows2vars(table([38;43],[71;69],"
            "'VariableNames',{'Age','Height'}))",
            (-1, 1), CAT),
    }
