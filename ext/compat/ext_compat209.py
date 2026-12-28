"""Plan-2 step 209 (Lane 1): stack / unstack / rowfun /
varfun -- all four documented table functions were
undefined in Taraz, so the standard wide<->long reshape
and apply-to-rows/variables workflows died at first call.

Documented semantics followed (MathWorks table.stack,
table.unstack, table.rowfun, table.varfun pages):
- stack(U,vars) interleaves the stacked variables row by
  row (m vars x n rows -> m*n rows), replicates the
  constant variables (default: every variable not
  stacked; 'ConstantVariables' selects/excludes), and
  adds a categorical indicator variable.  Default names:
  data = concatenation of the stacked names joined by
  '_' (Test1_Test2_Test3), indicator = that + '_Indicator';
  'NewDataVariableName' / 'IndexVariableName' override.
  vars as a cell array of groups stacks into several data
  variables (one name each); [S,iu] also returns the
  source-row index.  Timetable row times replicate.
- unstack(S,vars,ivar): remaining variables are grouping
  variables (timetable: row times group, other variables
  are discarded unless named in 'GroupingVariables' /
  'ConstantVariables'; constants take the first row of
  each group).  Groups keep first-appearance order
  (documented Storm order 3,1,4,2); new variables follow
  the indicator levels (categorical: category order;
  numeric/text: sorted; numeric levels are made valid
  identifiers, 10065 -> x10065, unless
  'VariableNamingRule','preserve').  Several data
  variables give var_level names; 'NewDataVariableNames'
  overrides.  Default aggregation is sum for numeric
  data and unique for nonnumeric, applied also to an
  empty combination (sum([]) = 0 fills a missing numeric
  cell; unique([]) fills the type's missing value);
  'AggregationFunction' is a function handle whose
  scalar result fills each cell.  [U,is] returns the
  first source row of each group.
- rowfun(func,A): func is called per row with one input
  per (input) variable ('SeparateInputs',false passes
  one concatenated row; 'ExtractCellContents' unwraps
  cell variables).  'InputVariables' (names, indices,
  logical vector, or a predicate handle), 'NumOutputs'
  and 'OutputVariableNames' (default Var1..VarN) shape
  the result; 'OutputFormat' table (default for a table)
  / timetable / auto / uniform (scalar outputs
  concatenated) / cell.  'GroupingVariables' applies
  func to each group's column vectors instead, groups
  sorted by their values (categorical: category order),
  rows with a missing grouping value excluded, and the
  output carries the grouping variables plus GroupCount.
  'ErrorHandler' receives (struct(identifier, message,
  index), inputs...) and returns replacement outputs.
- varfun(func,A): func is applied to each variable;
  output names are funcname_Var (Fun_Var for anonymous
  handles); 'InputVariables', 'GroupingVariables' (same
  grouping contract as rowfun), 'OutputFormat'
  table/uniform/cell and 'ErrorHandler' as documented.
  Uniform varfun of a reducing function is a row vector.

Rejected by name, never silently approximated: pattern
selectors, struct/other exotic variable kinds, stacking
a table with row names (their replication naming is not
documented on the stack page), a multicolumn data
variable in unstack, a datetime/duration indicator in
unstack, non-scalar aggregation results, and output
values that cannot form a table variable (use
'OutputFormat','cell').

Witness: test_compat209.py -- 21 of 25 guard tests red
before (all undefined-function errors; the four
error-assertion tests passed vacuously), green after;
reference values are the documented MathWorks examples
above.
"""
import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    StructArray = H["StructArray"]
    CAT = "جدول"
    GRID = {"StringArray": "string",
            "CategoricalArray": "categorical",
            "DateTimeArray": "datetime",
            "DurationArray": "duration",
            "CalendarDurationArray": "caldur"}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    # ---------- column basics ----------
    def kind(col):
        if type(col) is np.ndarray:
            return "logical" if col.dtype == bool else "num"
        if isinstance(col, CellArray):
            return "cell"
        return GRID.get(type(col).__name__)

    def width(col):
        return col.shape[1] if len(col.shape) > 1 else 1

    def check_col(name, col, what="متغیر"):
        if kind(col) is None:
            err(name, f"{what} از این نوع پشتیبانی نمی‌شود؛ "
                      "عدد، منطقی، رشته، رده‌ای، سلول، "
                      "datetime یا duration بده")
        return col

    def take_rows(col, rows):
        if type(col) is np.ndarray:
            return col[list(rows), :] if rows else col[:0, :]
        if isinstance(col, CellArray):
            return CellArray([col.data[r] for r in rows],
                             ncols=col.shape[1])
        return col._spawn([col.data[r] for r in rows])

    def stack_entries(name, entries):
        """entries: [(col, row)] of one kind/width -> column."""
        cols = [c for c, _ in entries]
        kinds = {kind(c) for c in cols}
        if kinds <= {"num", "logical"}:
            if len({width(c) for c in cols}) != 1:
                err(name, "متغیرهای روی‌هم‌چیده هم‌پهنا هستند")
            if not entries:
                return np.empty((0, width(cols[0])))
            return np.vstack([
                np.asarray(c[r:r + 1, :], dtype=float)
                if kind(c) == "logical" or
                (len(kinds) > 1) else c[r:r + 1, :]
                for c, r in entries])
        if len(kinds) != 1 or None in kinds:
            err(name, "متغیرهای روی‌هم‌چیده از یک نوع هستند")
        if len({width(c) for c in cols}) != 1:
            err(name, "متغیرهای روی‌هم‌چیده هم‌پهنا هستند")
        data = [list(c.data[r]) for c, r in entries]
        first = cols[0]
        if isinstance(first, CellArray):
            return CellArray(data, ncols=width(first))
        if isinstance(first, CategoricalArray):
            cats = list(first.cats)
            for c in cols:
                for cat in c.cats:
                    if cat not in cats:
                        cats.append(cat)
            return CategoricalArray(data, cats, first.ordinal)
        return first._spawn(data)

    def element(name, col, row):
        """(key, sortkey) of a single-column element;
        key None = missing."""
        k = kind(col)
        if k in ("num", "logical"):
            v = col[row, 0]
            if k == "logical":
                return ("bool", bool(v)), (0, float(v), "")
            z = complex(v)
            if math.isnan(z.real) or math.isnan(z.imag):
                return None, (1, 0.0, "")
            return ("num", z.real, z.imag), (0, z.real, "")
        v = col.data[row][0]
        if v is None or (isinstance(v, float)
                         and math.isnan(v)):
            return None, (1, 0.0, "")
        if k == "categorical":
            rank = col.cats.index(v) if v in col.cats \
                else len(col.cats)
            return ("cat", v), (0, float(rank), "")
        if k in ("string", "cell"):
            if not isinstance(v, str):
                err(name, "متغیر گروه‌بندی/شاخص سلولی فقط "
                          "رشته نگه می‌دارد")
            return ("str", v), (0, 0.0, v)
        if k == "caldur":
            return ("caldur", v), (0, float(v[0] * 30 + v[1]),
                                   "")
        return (k, float(v)), (0, float(v), "")

    # ---------- variable selectors ----------
    def spec_names(name, value, table, what, it=None,
                   allow_handle=False):
        if allow_handle and is_handle(value):
            names = []
            for var, col in zip(table.names, table.cols):
                out = it.call_handle(value, [col], 1)
                arr = np.asarray(out)
                if arr.dtype != bool or arr.size != 1:
                    err(name, f"{what} دستگیره‌ای است که برای "
                              "هر متغیر یک مقدار منطقی "
                              "برمی‌گرداند")
                if bool(arr.ravel()[0]):
                    names.append(var)
            return names
        text = text_of(value)
        if text is not None:
            names = [text]
        elif isinstance(value, (CellArray, StringArray)):
            flat = value.flat_column_major() \
                if hasattr(value, "flat_column_major") else \
                [c for row in value.data for c in row]
            names = [text_of(c) for c in flat]
            if any(n is None for n in names):
                err(name, f"{what} نام متغیر یا سلول نام‌هاست")
        elif type(value) is np.ndarray and value.dtype == bool:
            flat = value.ravel(order="F")
            if flat.size > table.width:
                err(name, f"{what} بردار منطقی به پهنای جدول "
                          "است")
            names = [n for n, keep in zip(table.names, flat)
                     if keep]
        elif type(value) is np.ndarray \
                and value.dtype.kind in "biuf":
            names = []
            for v in value.ravel(order="F"):
                if v != int(v) or not 1 <= int(v) <= table.width:
                    err(name, f"{what} شاخص متغیر در بازهٔ ۱ "
                              "تا پهنای جدول است")
                names.append(table.names[int(v) - 1])
        else:
            err(name, f"{what} نام، شاخص، بردار منطقی یا سلول "
                      "نام‌هاست (pattern پشتیبانی نمی‌شود)")
        if len(set(names)) != len(names):
            err(name, f"{what} متغیر تکراری ندارد")
        return names

    def var_names(name, value, table, what, it=None,
                  allow_handle=False):
        names = spec_names(name, value, table, what, it,
                           allow_handle)
        for n in names:
            if n not in table.names:
                err(name, f"متغیر '{n}' در جدول نیست")
        return names

    def descriptors(name, value, table, what):
        """Grouping/constant selector -> [('var', n) |
        ('row',) | ('time',)]."""
        names = spec_names(name, value, table, what)
        out = []
        for n in names:
            if n == "Row" and table.rownames:
                out.append(("row",))
            elif table.is_timetable and n == table.time_name:
                out.append(("time",))
            elif n in table.names:
                out.append(("var", n))
            else:
                err(name, f"متغیر '{n}' در جدول نیست")
        return out

    def desc_col(name, table, desc):
        if desc[0] == "var":
            col = table.cols[table.names.index(desc[1])]
            if width(col) != 1:
                err(name, f"متغیر گروه‌بندی '{desc[1]}' "
                          "تک‌ستونی است")
            return check_col(name, col)
        if desc[0] == "row":
            return StringArray([[r] for r in table.rownames])
        return table.rowtimes

    def make_groups(name, table, descs, order,
                    exclude_missing):
        """[(rows, first_row)] grouped by descriptor values."""
        cols = [desc_col(name, table, d) for d in descs]
        found = {}
        sequence = []
        for r in range(table.height):
            parts = [element(name, c, r) for c in cols]
            if any(k is None for k, _ in parts):
                if exclude_missing:
                    continue
                key = None
            else:
                key = tuple(k for k, _ in parts)
            if key not in found:
                found[key] = ([], tuple(sk for _, sk in parts))
                sequence.append(key)
            found[key][0].append(r)
        keys = sequence
        if order == "sorted":
            keys = sorted(sequence,
                          key=lambda k: found[k][1])
        return [(found[k][0], found[k][0][0]) for k in keys]

    def logical_opt(name, opts, key, default):
        if key not in opts:
            return default
        v = opts[key]
        arr = np.asarray(v)
        if arr.size != 1 or arr.dtype.kind not in "biuf":
            err(name, f"'{key}' مقدار منطقی است")
        return bool(arr.ravel()[0])

    def text_opt(name, opts, key, allowed, default):
        if key not in opts:
            return default
        v = opts[key]
        if not isinstance(v, str) or \
                v.strip().lower() not in allowed:
            err(name, f"'{key}' یکی از " +
                " و ".join(f"'{a}'" for a in allowed) + " است")
        return v.strip().lower()

    def name_list(name, value, what):
        text = text_of(value)
        if text is not None:
            return [text]
        if isinstance(value, (CellArray, StringArray)):
            flat = value.flat_column_major() \
                if hasattr(value, "flat_column_major") else \
                [c for row in value.data for c in row]
            names = [text_of(c) for c in flat]
            if names and all(n for n in names):
                return names
        err(name, f"{what} نام یا سلول نام‌هاست")

    def check_table(name, value):
        if not isinstance(value, TableArray):
            err(name, "ورودی جدول یا timetable است")
        return value

    def check_unique_names(name, names):
        if len(set(names)) != len(names):
            err(name, "نام متغیر خروجی تکراری است: " +
                "، ".join(names))

    # ---------- stack ----------
    def stack(it, args):
        if len(args) < 2:
            err("stack", "S = stack(U, vars)")
        table = check_table("stack", args[0])
        if table.rownames:
            err("stack", "جدول دارای نام سطر پشتیبانی "
                         "نمی‌شود؛ نام سطرها را بردارید")
        # vars: one group, or a cell array of groups
        raw = args[1]
        groups = None
        if isinstance(raw, CellArray) and raw.size and all(
                isinstance(c, (CellArray, StringArray))
                or (type(c) is np.ndarray
                    and c.dtype.kind in "biuf")
                for c in raw.flat_column_major()):
            groups = [var_names("stack", c, table, "vars")
                      for c in raw.flat_column_major()]
        else:
            groups = [var_names("stack", raw, table, "vars")]
        if any(not g for g in groups):
            err("stack", "vars دست‌کم یک متغیر دارد")
        if len({len(g) for g in groups}) != 1:
            err("stack", "همهٔ گروه‌های vars هم‌شمار متغیر "
                         "دارند")
        stacked = [n for g in groups for n in g]
        if len(set(stacked)) != len(stacked):
            err("stack", "متغیر در vars تکرار نمی‌شود")
        opts = H["name_value"](
            "stack", list(args[2:]),
            ["ConstantVariables", "NewDataVariableName",
             "NewDataVariableNames", "IndexVariableName"])
        if "ConstantVariables" in opts:
            const = [d for d in descriptors(
                "stack", opts["ConstantVariables"], table,
                "ConstantVariables") if d[0] == "var"]
            const_names = [d[1] for d in const]
            if set(const_names) & set(stacked):
                err("stack", "متغیر ثابت در vars نیست")
        else:
            const_names = [n for n in table.names
                           if n not in stacked]
        new_key = "NewDataVariableName" \
            if "NewDataVariableName" in opts else \
            "NewDataVariableNames"
        if new_key in opts:
            data_names = name_list("stack", opts[new_key],
                                   new_key)
            if len(data_names) != len(groups):
                err("stack", f"{new_key} به شمار گروه‌های "
                             "vars نام دارد")
        else:
            data_names = ["_".join(g) for g in groups]
        if "IndexVariableName" in opts:
            index_name = name_list(
                "stack", opts["IndexVariableName"],
                "IndexVariableName")
            if len(index_name) != 1:
                err("stack", "IndexVariableName یک نام است")
            index_name = index_name[0]
        else:
            index_name = data_names[0] + "_Indicator"
        out_names = const_names + [index_name] + data_names
        check_unique_names("stack", out_names)
        m = len(groups[0])
        entries = [(r, j) for r in range(table.height)
                   for j in range(m)]
        out_cols = []
        for n in const_names:
            col = check_col(
                "stack", table.cols[table.names.index(n)])
            out_cols.append(take_rows(
                col, [r for r, _ in entries]))
        indicator = CategoricalArray(
            [[groups[0][j]] for _, j in entries],
            tuple(groups[0]))
        out_cols.append(indicator)
        for g in groups:
            cols = [check_col(
                "stack", table.cols[table.names.index(n)])
                for n in g]
            out_cols.append(stack_entries(
                "stack", [(cols[j], r) for r, j in entries]))
        rowtimes = take_rows(table.rowtimes,
                             [r for r, _ in entries]) \
            if table.is_timetable else None
        result = TableArray(out_names, out_cols,
                            rowtimes=rowtimes,
                            time_name=table.time_name)
        iu = np.array([[float(r + 1)] for r, _ in entries]) \
            .reshape(-1, 1)
        return multi_out(it, [result, iu])

    # ---------- unstack ----------
    def make_valid(name_text):
        out = []
        cap_next = False
        for ch in name_text:
            if ch.isspace():
                cap_next = True
                continue
            if ch.isalnum() or ch == "_":
                out.append(ch.upper() if cap_next else ch)
            else:
                out.append("_")
            cap_next = False
        text = "".join(out)
        if not text or not text[0].isalpha():
            text = "x" + text
        return text

    def level_text(key):
        tag, value = key[0], key[1]
        if tag == "bool":
            return "true" if value else "false"
        if tag == "num":
            imag = key[2]
            if imag:
                return f"{value:g}{imag:+g}i"
            return f"{value:g}"
        return str(value)

    def indicator_levels(name, col):
        """[(key, level name)] in documented level order."""
        if width(col) != 1:
            err(name, "متغیر شاخص تک‌ستونی است")
        check_col(name, col, "متغیر شاخص")
        if kind(col) in ("datetime", "duration", "caldur"):
            err(name, "متغیر شاخص datetime/duration "
                      "پشتیبانی نمی‌شود")
        seen = {}
        for r in range(col.shape[0]):
            key, sortkey = element(name, col, r)
            if key is None:
                err(name, "متغیر شاخص مقدار گمشده دارد")
            seen.setdefault(key, sortkey)
        if isinstance(col, CategoricalArray):
            keys = [("cat", c) for c in col.cats]
        else:
            keys = sorted(seen, key=lambda k: seen[k])
        return [(k, level_text(k)) for k in keys]

    def agg_input(col, rows):
        return take_rows(col, rows)

    def fill_value(col):
        k = kind(col)
        if k == "num":
            return float("nan")
        if k == "logical":
            return False
        if k == "cell":
            return ""
        return None        # string / categorical / datetime

    def scalar_of(name, value, col):
        """Aggregation result -> one cell value for col."""
        if type(value) is np.ndarray:
            if value.size == 0:
                return fill_value(col)
            if value.size != 1:
                err(name, "AggregationFunction یک مقدار "
                          "اسکالر برمی‌گرداند")
            v = value.ravel()[0]
            if kind(col) in ("num", "logical"):
                return bool(v) if value.dtype == bool \
                    else complex(v) if np.iscomplexobj(v) \
                    else float(v)
            err(name, "خروجی AggregationFunction با نوع "
                      "متغیر داده نمی‌خواند")
        text = text_of(value)
        if text is not None:
            if kind(col) in ("string", "cell", "categorical"):
                return text
            err(name, "خروجی AggregationFunction با نوع "
                      "متغیر داده نمی‌خواند")
        if isinstance(value, CellArray) and value.size == 1:
            return value.data[0][0]
        if hasattr(value, "data") and value.size == 1:
            return value.data[0][0]
        err(name, "AggregationFunction یک مقدار اسکالر "
                  "برمی‌گرداند")

    def aggregate(name, it, col, rows, func):
        if func is not None:
            it._nout_stack.append(1)
            try:
                out = it.call_handle(
                    func, [agg_input(col, rows)], 1)
            finally:
                it._nout_stack.pop()
            return scalar_of(name, out, col)
        if kind(col) in ("num", "logical"):
            return float(np.sum(np.asarray(
                take_rows(col, rows), dtype=float)))
        values = []
        for r in rows:
            key, _ = element(name, col, r) \
                if width(col) == 1 else (None, None)
            raw = col.data[r][0]
            marker = key if key is not None else ("missing",)
            if marker not in [m for m, _ in values]:
                values.append((marker, raw))
        if not values:
            return fill_value(col)
        if len(values) > 1:
            err(name, "تجمیع پیش‌فرض unique چند مقدار "
                      "متفاوت یافت؛ AggregationFunction بده")
        return values[0][1]

    def column_from_scalars(col, values):
        k = kind(col)
        if k in ("num", "logical"):
            if k == "logical" and all(
                    isinstance(v, bool) for v in values):
                return np.array([[v] for v in values],
                                dtype=bool).reshape(-1, 1)
            return np.array([[complex(v)] if isinstance(
                v, complex) else [float(v)] for v in values],
                dtype=complex if any(isinstance(v, complex)
                                     for v in values)
                else float).reshape(-1, 1)
        data = [[v] for v in values]
        if isinstance(col, CellArray):
            return CellArray(data, ncols=1)
        if isinstance(col, CategoricalArray):
            return CategoricalArray(data, col.cats,
                                    col.ordinal)
        return col._spawn(data)

    def unstack(it, args):
        if len(args) < 3:
            err("unstack", "U = unstack(S, vars, ivar)")
        table = check_table("unstack", args[0])
        data_vars = var_names("unstack", args[1], table,
                              "vars")
        if not data_vars:
            err("unstack", "vars دست‌کم یک متغیر دارد")
        ivar_names = var_names("unstack", args[2], table,
                               "ivar")
        if len(ivar_names) != 1:
            err("unstack", "ivar یک متغیر است")
        ivar = ivar_names[0]
        if ivar in data_vars:
            err("unstack", "ivar در vars نیست")
        opts = H["name_value"](
            "unstack", list(args[3:]),
            ["GroupingVariables", "ConstantVariables",
             "NewDataVariableNames", "AggregationFunction",
             "VariableNamingRule"])
        rule = text_opt("unstack", opts, "VariableNamingRule",
                        ("modify", "preserve"), "modify")
        func = opts.get("AggregationFunction")
        if func is not None and not is_handle(func):
            err("unstack", "AggregationFunction دستگیرهٔ "
                           "تابع است (@mean)")
        const_descs = descriptors(
            "unstack", opts["ConstantVariables"], table,
            "ConstantVariables") \
            if "ConstantVariables" in opts else []
        if "GroupingVariables" in opts:
            group_descs = descriptors(
                "unstack", opts["GroupingVariables"], table,
                "GroupingVariables")
        elif table.is_timetable:
            group_descs = [("time",)]
        else:
            group_descs = [("var", n) for n in table.names
                           if n not in data_vars
                           and n != ivar
                           and ("var", n) not in const_descs]
        group_vars = [d[1] for d in group_descs
                      if d[0] == "var"]
        const_vars = [d[1] for d in const_descs if d[0] == "var"]
        for n in group_vars + const_vars:
            if n in data_vars or n == ivar:
                err("unstack", f"متغیر '{n}' هم‌زمان داده/"
                               "شاخص و گروه/ثابت نمی‌شود")
        if set(group_vars) & set(const_vars):
            err("unstack", "متغیر هم گروه است هم ثابت")
        data_cols = []
        for n in data_vars:
            col = check_col(
                "unstack", table.cols[table.names.index(n)])
            if width(col) != 1:
                err("unstack", f"متغیر دادهٔ چندستونی '{n}' "
                               "پشتیبانی نمی‌شود")
            data_cols.append(col)
        icol = table.cols[table.names.index(ivar)]
        levels = indicator_levels("unstack", icol)
        level_index = {k: j for j, (k, _) in enumerate(levels)}
        base_names = [t if rule == "preserve"
                      else make_valid(t) for _, t in levels]
        if "NewDataVariableNames" in opts:
            given = name_list(
                "unstack", opts["NewDataVariableNames"],
                "NewDataVariableNames")
            if len(given) == len(levels):
                base_names = given
                new_names = [f"{v}_{b}" for v in data_vars
                             for b in base_names] \
                    if len(data_vars) > 1 else list(base_names)
            elif len(given) == len(levels) * len(data_vars):
                new_names = given
            else:
                err("unstack", "NewDataVariableNames به شمار "
                               "سطح‌های شاخص نام دارد")
        elif len(data_vars) > 1:
            new_names = [f"{v}_{b}" for v in data_vars
                         for b in base_names]
        else:
            new_names = list(base_names)
        groups = make_groups("unstack", table, group_descs,
                             "first", exclude_missing=False)
        out_names = group_vars + const_vars + new_names
        check_unique_names("unstack", out_names)
        out_cols = []
        for n in group_vars:
            col = table.cols[table.names.index(n)]
            out_cols.append(take_rows(
                col, [first for _, first in groups]))
        for n in const_vars:
            col = check_col(
                "unstack", table.cols[table.names.index(n)])
            out_cols.append(take_rows(
                col, [first for _, first in groups]))
        for col in data_cols:
            for j, (key, _) in enumerate(levels):
                values = []
                for rows, _ in groups:
                    picked = [r for r in rows
                              if level_index[element(
                                  "unstack", icol, r)[0]] == j]
                    values.append(aggregate(
                        "unstack", it, col, picked, func))
                out_cols.append(column_from_scalars(col, values))
        rownames = None
        rowtimes = None
        if ("row",) in group_descs or ("row",) in const_descs:
            rownames = [table.rownames[first]
                        for _, first in groups]
        if ("time",) in group_descs or \
                ("time",) in const_descs:
            rowtimes = take_rows(
                table.rowtimes,
                [first for _, first in groups])
        result = TableArray(out_names, out_cols,
                            rownames=rownames,
                            rowtimes=rowtimes,
                            time_name=table.time_name)
        is_index = np.array(
            [[float(first + 1)] for _, first in groups]) \
            .reshape(-1, 1)
        return multi_out(it, [result, is_index])

    # ---------- rowfun / varfun shared ----------
    def call_func(name, it, func, inputs, n_out, handler,
                  index):
        # Builtins slice their outputs by the interpreter's
        # _nout_stack top (multi_out), which here holds this
        # builtin's own requested count; push func's count
        # so a multi-output builtin (@bounds) returns all.
        def invoke(handle, call_inputs):
            it._nout_stack.append(max(n_out, 1))
            try:
                return it.call_handle(handle, call_inputs,
                                      n_out)
            finally:
                it._nout_stack.pop()
        try:
            out = invoke(func, inputs)
        except EvalError as exc:
            if handler is None:
                raise
            info = StructArray(
                ["identifier", "message", "index"],
                [[{"identifier": "", "message": str(exc),
                   "index": np.array([[float(index)]])}]])
            out = invoke(handler, [info] + list(inputs))
        outs = list(out) if type(out).__name__ in (
            "MultiOut", "_OutputList") else [out]
        if len(outs) < n_out:
            err(name, "func خروجی کافی برنگرداند")
        return outs[:n_out]

    def value_rows(name, value):
        if type(value) is np.ndarray:
            return value.shape[0] if value.ndim else 1
        if isinstance(value, (CellArray, StringArray,
                              CategoricalArray)) or \
                hasattr(value, "data") and \
                kind(value) in GRID.values():
            return value.shape[0]
        if isinstance(value, str):
            return 1
        err(name, "خروجی func آرایه است؛ برای خروجی‌های "
                  "ناهمگون 'OutputFormat','cell' بده")

    def stack_values(name, values):
        """Per-unit output values -> one table variable."""
        if all(type(v) is np.ndarray for v in values):
            if len({v.shape[1] if v.ndim > 1 else 1
                    for v in values}) != 1:
                err(name, "خروجی func در همهٔ فراخوانی‌ها "
                          "هم‌پهنا است")
            return np.vstack([np.atleast_2d(v) for v in values]) \
                if values else np.empty((0, 1))
        if all(isinstance(v, str) for v in values):
            return CellArray([[v] for v in values], ncols=1)
        types = {type(v) for v in values}
        if len(types) == 1:
            first = values[0]
            if isinstance(first, CellArray):
                if len({v.shape[1] for v in values}) != 1:
                    err(name, "خروجی سلولی func هم‌پهنا است")
                return CellArray(
                    [row for v in values for row in v.data],
                    ncols=first.shape[1])
            if kind(first) in GRID.values():
                data = [row for v in values for row in v.data]
                if isinstance(first, CategoricalArray):
                    cats = list(first.cats)
                    for v in values:
                        for c in v.cats:
                            if c not in cats:
                                cats.append(c)
                    return CategoricalArray(data, cats,
                                            first.ordinal)
                return first._spawn(data)
        err(name, "خروجی func در همهٔ فراخوانی‌ها از یک نوع "
                  "است؛ وگرنه 'OutputFormat','cell' بده")

    def scalar_output(name, value):
        if type(value) is np.ndarray and value.size == 1 \
                and value.dtype.kind in "biufc":
            return float(value.ravel()[0]) \
                if value.dtype != bool else bool(
                    value.ravel()[0])
        err(name, "'OutputFormat','uniform' خروجی اسکالر "
                  "عددی می‌خواهد")

    def parse_apply(name, it, args, extra_allowed):
        if len(args) < 2:
            err(name, f"B = {name}(func, A)")
        func = args[0]
        if not is_handle(func):
            err(name, "func دستگیرهٔ تابع است (@mean)")
        table = check_table(name, args[1])
        opts = H["name_value"](
            name, list(args[2:]),
            ["InputVariables", "GroupingVariables",
             "OutputFormat", "ErrorHandler"] + extra_allowed)
        handler = opts.get("ErrorHandler")
        if handler is not None and not is_handle(handler):
            err(name, "ErrorHandler دستگیرهٔ تابع است")
        fmt = text_opt(name, opts, "OutputFormat",
                       ("auto", "table", "timetable",
                        "uniform", "cell"), "auto")
        group_descs = descriptors(
            name, opts["GroupingVariables"], table,
            "GroupingVariables") \
            if "GroupingVariables" in opts else []
        group_vars = [d[1] for d in group_descs
                      if d[0] == "var"]
        if "InputVariables" in opts:
            input_vars = var_names(
                name, opts["InputVariables"], table,
                "InputVariables", it=it, allow_handle=True)
        else:
            input_vars = [n for n in table.names
                          if n not in group_vars]
        if set(input_vars) & set(group_vars):
            err(name, "متغیر ورودی و گروه‌بندی یکی نمی‌شود")
        if not input_vars:
            err(name, "دست‌کم یک متغیر ورودی هست")
        for n in input_vars:
            check_col(name, table.cols[table.names.index(n)])
        groups = make_groups(name, table, group_descs,
                             "sorted", exclude_missing=True) \
            if group_descs else None
        return func, table, opts, handler, fmt, group_descs, \
            group_vars, input_vars, groups

    def prefix_cols(name, table, group_descs, groups,
                    repeats):
        """Grouping variables + GroupCount columns."""
        names, cols = [], []
        firsts = [first for _, first in groups]
        for desc in group_descs:
            if desc[0] != "var":
                continue
            col = table.cols[table.names.index(desc[1])]
            rows = [r for r, rep in zip(firsts, repeats)
                    for _ in range(rep)]
            names.append(desc[1])
            cols.append(take_rows(col, rows))
        names.append("GroupCount")
        cols.append(np.array(
            [[float(len(rows))] for (rows, _), rep
             in zip(groups, repeats) for _ in range(rep)])
            .reshape(-1, 1))
        return names, cols

    def finish_table(name, table, fmt, group_descs, groups,
                     out_names, out_cols, repeats=None,
                     same_height=False):
        check_unique_names(name, out_names)
        rownames = None
        rowtimes = None
        if fmt == "timetable" and not table.is_timetable:
            err(name, "'OutputFormat','timetable' ورودی "
                      "timetable می‌خواهد")
        if table.is_timetable and fmt in ("auto", "timetable"):
            if groups is not None:
                firsts = [first for _, first in groups]
                rows = [r for r, rep in zip(
                    firsts, repeats or [1] * len(groups))
                    for _ in range(rep)]
                rowtimes = take_rows(table.rowtimes, rows)
            elif same_height:
                rowtimes = take_rows(
                    table.rowtimes, list(range(table.height)))
            elif fmt == "timetable":
                err(name, "خروجی timetable زمان سطر ندارد؛ "
                          "'OutputFormat','table' بده")
        if groups is not None and ("row",) in group_descs \
                and not (repeats and any(r != 1
                                         for r in repeats)):
            rownames = [table.rownames[first]
                        for _, first in groups]
        elif groups is None and same_height and table.rownames:
            rownames = list(table.rownames)
        return TableArray(out_names, out_cols,
                          rownames=rownames,
                          rowtimes=rowtimes,
                          time_name=table.time_name)

    def row_input(name, table, var, rows, extract):
        col = table.cols[table.names.index(var)]
        if len(rows) == 1 and extract is not None:
            # ungrouped single row
            if isinstance(col, CellArray):
                if extract:
                    return col.data[rows[0]][0] \
                        if width(col) == 1 else \
                        err(name, "ExtractCellContents متغیر "
                                  "سلولی تک‌ستونی می‌خواهد")
                return take_rows(col, rows)
            return take_rows(col, rows)
        sliced = take_rows(col, rows)
        if extract and isinstance(col, CellArray):
            if width(col) != 1:
                err(name, "ExtractCellContents متغیر سلولی "
                          "تک‌ستونی می‌خواهد")
            parts = [col.data[r][0] for r in rows]
            if all(type(p) is np.ndarray for p in parts):
                return np.vstack([np.atleast_2d(p)
                                  for p in parts])
            err(name, "محتوای سلول‌ها عمودی به هم نمی‌چسبد")
        return sliced

    def rowfun(it, args):
        func, table, opts, handler, fmt, group_descs, \
            group_vars, input_vars, groups = parse_apply(
                "rowfun", it, args,
                ["SeparateInputs", "ExtractCellContents",
                 "OutputVariableNames", "NumOutputs"])
        separate = logical_opt("rowfun", opts,
                               "SeparateInputs", True)
        extract = logical_opt("rowfun", opts,
                              "ExtractCellContents", False)
        if "OutputVariableNames" in opts:
            out_names = name_list(
                "rowfun", opts["OutputVariableNames"],
                "OutputVariableNames")
        else:
            out_names = None
        if "NumOutputs" in opts:
            raw = np.asarray(opts["NumOutputs"])
            if raw.size != 1 or raw.ravel()[0] != \
                    int(raw.ravel()[0]) or raw.ravel()[0] < 0:
                err("rowfun", "NumOutputs عدد صحیح نامنفی است")
            n_out = int(raw.ravel()[0])
        else:
            n_out = len(out_names) if out_names else 1
        if out_names is not None and len(out_names) != n_out:
            err("rowfun", "شمار OutputVariableNames با "
                          "NumOutputs برابر است")
        if out_names is None:
            out_names = [f"Var{k + 1}" for k in range(n_out)]
        units = groups if groups is not None else \
            [([r], r) for r in range(table.height)]
        collected = [[] for _ in range(n_out)]
        for index, (rows, _) in enumerate(units, 1):
            inputs = [row_input(
                "rowfun", table, var, rows,
                extract if groups is None else extract)
                for var in input_vars]
            if not separate:
                if len(inputs) == 1:
                    inputs = inputs
                elif all(type(v) is np.ndarray
                         for v in inputs):
                    inputs = [np.hstack(inputs)]
                else:
                    err("rowfun", "'SeparateInputs',false "
                                  "متغیرهای عددی می‌خواهد")
            outs = call_func("rowfun", it, func, inputs,
                             n_out, handler, index) \
                if n_out else call_func(
                    "rowfun", it, func, inputs, 0, handler,
                    index)
            for k in range(n_out):
                collected[k].append(outs[k])
        if fmt == "uniform":
            if not n_out:
                return np.empty((len(units), 0))
            return np.array(
                [[scalar_output("rowfun", collected[k][i])
                  for k in range(n_out)]
                 for i in range(len(units))],
                dtype=float).reshape(len(units), n_out)
        if fmt == "cell":
            return CellArray(
                [[collected[k][i] for k in range(n_out)]
                 for i in range(len(units))],
                ncols=n_out)
        repeats = []
        for i in range(len(units)):
            rows_out = {value_rows("rowfun", collected[k][i])
                        for k in range(n_out)} or {1}
            if len(rows_out) != 1:
                err("rowfun", "همهٔ خروجی‌های func در هر "
                              "فراخوانی هم‌شمار سطر دارند")
            repeats.append(rows_out.pop())
        if groups is None and any(r != 1 for r in repeats):
            err("rowfun", "خروجی func برای هر سطر یک سطر "
                          "دارد؛ وگرنه 'OutputFormat',"
                          "'cell' بده")
        names, cols = [], []
        if groups is not None:
            names, cols = prefix_cols(
                "rowfun", table, group_descs, groups, repeats)
        names = names + out_names
        cols = cols + [stack_values("rowfun", collected[k])
                       for k in range(n_out)]
        return finish_table(
            "rowfun", table, fmt, group_descs, groups,
            names, cols, repeats=repeats,
            same_height=groups is None)

    def varfun(it, args):
        func, table, opts, handler, fmt, group_descs, \
            group_vars, input_vars, groups = parse_apply(
                "varfun", it, args, [])
        prefix = getattr(func, "name", None) or "Fun"
        out_names = [f"{prefix}_{n}" for n in input_vars]
        units = groups if groups is not None else \
            [(list(range(table.height)), 0)]
        # values[unit][var]
        values = []
        for index, (rows, _) in enumerate(units, 1):
            unit_values = []
            for var in input_vars:
                col = table.cols[table.names.index(var)]
                unit_values.append(call_func(
                    "varfun", it, func,
                    [take_rows(col, rows)], 1, handler,
                    index)[0])
            values.append(unit_values)
        if fmt == "uniform":
            return np.array(
                [[scalar_output("varfun", v) for v in unit]
                 for unit in values], dtype=float) \
                .reshape(len(units), len(input_vars))
        if fmt == "cell":
            return CellArray([list(unit) for unit in values],
                             ncols=len(input_vars))
        repeats = []
        for unit in values:
            rows_out = {value_rows("varfun", v) for v in unit}
            if len(rows_out) != 1:
                err("varfun", "func برای همهٔ متغیرها هم‌شمار "
                              "سطر برمی‌گرداند؛ وگرنه "
                              "'OutputFormat','cell' بده")
            repeats.append(rows_out.pop())
        names, cols = [], []
        if groups is not None:
            names, cols = prefix_cols(
                "varfun", table, group_descs, groups, repeats)
        names = names + out_names
        for j in range(len(input_vars)):
            cols.append(stack_values(
                "varfun", [unit[j] for unit in values]))
        return finish_table(
            "varfun", table, fmt, group_descs, groups,
            names, cols, repeats=repeats,
            same_height=groups is None
            and repeats == [table.height])

    return {
        "stack": (
            stack,
            "S = stack(U, vars)  یا  [S, iu] = stack(U, "
            "{'Height','Weight'}, 'NewDataVariableName', "
            "'Size', 'IndexVariableName', 'Dimension')\n"
            "متغیرهای vars را سطر‌به‌سطر در یک متغیر "
            "می‌چیند، متغیرهای ثابت را تکرار می‌کند و "
            "متغیر شاخص رده‌ای می‌افزاید؛ نام پیش‌فرض داده "
            "چسباندن نام‌هاست و شاخص همان + _Indicator. "
            "گزینه‌ها: 'ConstantVariables'، "
            "'NewDataVariableName'، 'IndexVariableName'؛ "
            "vars سلول گروه‌ها چند متغیر داده می‌سازد و iu "
            "سطر مبدأ هر سطر خروجی است.\n"
            "مثال: S = stack(table([1;2],[3;4]), 1:2)",
            (-1, 2), CAT),
        "unstack": (
            unstack,
            "U = unstack(S, vars, ivar)  یا  [U, is] = "
            "unstack(S, 'Price', 'Stock', "
            "'AggregationFunction', @mean)\nمتغیر داده را "
            "بر پایهٔ مقادیر ivar به چند متغیر پخش می‌کند؛ "
            "بقیهٔ متغیرها گروه‌بندی‌اند (در timetable زمان "
            "سطر) و ترتیب گروه‌ها ترتیب ظهور است. تجمیع "
            "پیش‌فرض برای عدد sum و برای غیرعدد unique است "
            "و خانهٔ خالی عددی ۰ می‌شود. گزینه‌ها: "
            "'GroupingVariables'، 'ConstantVariables'، "
            "'NewDataVariableNames'، "
            "'AggregationFunction'، 'VariableNamingRule'.\n"
            "مثال: U = unstack(table([1;1],{'a';'b'},"
            "[3;4],'VariableNames',{'G','K','V'}), 'V', 'K')",
            (-1, 2), CAT),
        "rowfun": (
            rowfun,
            "B = rowfun(func, A)  یا  B = rowfun(@plus, A, "
            "'OutputVariableNames', 'Sum')\nfunc را روی هر "
            "سطر جدول صدا می‌زند (یک ورودی برای هر متغیر)؛ "
            "گزینه‌ها: 'InputVariables'، "
            "'GroupingVariables' (خروجی گروه‌ها + "
            "GroupCount)، 'SeparateInputs'، "
            "'ExtractCellContents'، 'NumOutputs'، "
            "'OutputVariableNames'، 'OutputFormat' "
            "(table/timetable/uniform/cell) و "
            "'ErrorHandler'.\n"
            "مثال: B = rowfun(@plus, table([1;2],[3;4]))",
            (-1, 1), CAT),
        "varfun": (
            varfun,
            "B = varfun(func, A)  یا  B = varfun(@mean, A, "
            "'OutputFormat', 'uniform')\nfunc را روی هر "
            "متغیر جدول صدا می‌زند و نام خروجی "
            "funcname_Var است (دستگیرهٔ ناشناس Fun_Var)؛ "
            "گزینه‌ها: 'InputVariables'، "
            "'GroupingVariables' (خروجی گروه‌ها + "
            "GroupCount)، 'OutputFormat' "
            "(table/uniform/cell) و 'ErrorHandler'.\n"
            "مثال: B = varfun(@mean, table([1;2],[3;4]))",
            (-1, 1), CAT),
    }
