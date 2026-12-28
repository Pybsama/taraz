"""Plan-2 step 205 (Lane 1): table/timetable set operations
and table join -- intersect, union, setdiff, setxor,
ismember and join all rejected tables before this step
("روی جدول کار نمی‌کند" / join misrouted to the string
builtin), although innerjoin/outerjoin already existed.
A real table workflow died at its first set operation.

Documented semantics followed (MathWorks intersect, union,
setxor, ismember, join pages):
- intersect(A,B) / union / setdiff / setxor on tables
  return the common / combined / A-only / symmetric-
  difference rows with no repetitions, sorted by the
  variables in A's order ('stable' keeps first-appearance
  order: A rows first, then B-only rows).  [C,ia,ib] index
  vectors are column vectors in C order, so C is the
  sorted combination of A(ia,:) and B(ib,:); setdiff
  returns [C,ia].  Variables are matched by name, so B may
  list them in a different order (the documented smoker
  union has B as Smoker/Height/Age against A's
  Smoker/Age/Height); the output carries A's variable
  order.  Row names are ignored for equality and the row
  kept for an equal pair is A's, with A's row name
  (Betty in A equals Smith in B).  For timetables the row
  times take part in equality and the output is sorted by
  them.  'legacy' is documented as unsupported for tables
  and is rejected; 'rows' is accepted as the same row-wise
  operation.  Flags may be string scalars ("stable").
- ismember(A,B) on tables/timetables returns a logical
  column, one value per row of A, and Locb the lowest
  matching row index in B (0 where there is none).
- A row holding a missing value (NaN, <missing>,
  <undefined>, NaT) never matches another row, exactly as
  the core numeric set operations treat NaN: it is in no
  intersection, both copies survive a union, and ismember
  reports false for it.
- join(Tleft,Tright) appends right rows matched on the
  key variables (all same-named variables by default;
  row times when both inputs are timetables), keeping
  Tleft's row order and row names/times.  Each key value
  must occur once in Tright and Tright must contain every
  Tleft key value; violations are errors.  [T,iright]
  also returns the matching Tright row per output row.
  'Keys', 'LeftKeys'/'RightKeys' (names or indices, 'Row'
  for row names), 'LeftVariables', 'RightVariables' and
  'KeepOneCopy' follow the documented examples: a nonkey
  name clash is suffixed _Tleft/_Tright unless KeepOneCopy
  keeps only the left copy.

Everything that is not a table path delegates to the core
builtin captured at registration (numeric/string/cell set
operations, string join), so existing semantics cannot
regress here.  Rejected by name, never approximated:
struct/calendarDuration table variables, non-text cell
elements in a table variable, a table against a timetable
in a set operation, row names on only one side of a set
operation, and variables whose kind or width differs
between the two tables.

Witness: test_compat205.py -- 16 of 19 guard tests red
before (table set-operation / join errors; the delegation
pin and the two error-assertion tests already passed),
green after; reference values are the documented
MathWorks examples above.
"""
import math
import sys


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    GRID_KINDS = {"StringArray": "string",
                  "DateTimeArray": "datetime",
                  "DurationArray": "duration",
                  "CategoricalArray": "categorical"}
    SET_OPS = ("intersect", "union", "setdiff", "setxor")

    # The core builtins this module wraps: mr.py is
    # mid-import while extensions load, and BUILTINS
    # already holds them.
    core = {}
    for mod in list(sys.modules.values()):
        builtins = getattr(mod, "BUILTINS", None)
        if isinstance(builtins, dict) and "intersect" in builtins \
                and str(getattr(mod, "__file__", "")) \
                .endswith("mr.py"):
            for name in SET_OPS + ("ismember", "join"):
                core[name] = builtins[name]
            break
    if len(core) != 6:
        raise RuntimeError(
            "ext_compat205: core set/join builtins not found")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---- row elements: (key, sortkey); key None = missing ----
    def element(value, kind, cats=()):
        if value is None or (isinstance(value, float)
                             and math.isnan(value)):
            return None, (1, 0.0, 0.0, "")
        if kind == "logical":
            return ("bool", bool(value)), (0, float(value), 0.0, "")
        if kind == "num":
            z = complex(value)
            if math.isnan(z.real) or math.isnan(z.imag):
                return None, (1, 0.0, 0.0, "")
            key = ("num", 0.0 if z.real == 0 else z.real,
                   0.0 if z.imag == 0 else z.imag)
            if z.imag:
                ang = math.atan2(z.imag, z.real)
                if ang == -math.pi:
                    ang = math.pi
                return key, (0, abs(z), ang, "")
            return key, (0, z.real, 0.0, "")
        if kind == "categorical":
            rank = cats.index(value) if value in cats \
                else len(cats)
            return ("cat", value), (0, float(rank), 0.0, "")
        if kind in ("string", "cellstr"):
            return ("str", value), (0, 0.0, 0.0, value)
        # datetime / duration: datenum / days float
        return (kind, float(value)), (0, float(value), 0.0, "")

    def col_kind(name, col):
        if type(col) is np.ndarray:
            return "logical" if col.dtype == bool else "num"
        kind = GRID_KINDS.get(type(col).__name__)
        if kind is not None:
            return kind
        if isinstance(col, CellArray):
            return "cellstr"
        err(name, "متغیر جدول از این نوع در عملیات مجموعه‌ای "
                  "نمی‌نشیند؛ ستون عددی، رشته‌ای، رده‌ای، "
                  "datetime یا duration بده")

    def col_width(col):
        return col.shape[1] if len(col.shape) > 1 else 1

    def column_elements(name, col, height, cats=()):
        kind = col_kind(name, col)
        if type(col) is np.ndarray:
            return [[element(col[r, c], kind)
                     for c in range(col.shape[1])]
                    for r in range(height)]
        if isinstance(col, CellArray):
            rows = []
            for r in range(height):
                elements = []
                for v in col.data[r]:
                    if not isinstance(v, str):
                        err(name, "متغیر سلولی جدول فقط رشته "
                                  "نگه می‌دارد تا در عملیات "
                                  "مجموعه‌ای بنشیند")
                    elements.append(element(v, "cellstr"))
                rows.append(elements)
            return rows
        own_cats = tuple(col.cats) \
            if isinstance(col, CategoricalArray) else ()
        return [[element(v, kind, cats or own_cats)
                 for v in col.data[r]] for r in range(height)]

    def slice_rows(col, picked):
        if type(col) is np.ndarray:
            return col[picked, :] if picked else col[:0, :]
        if isinstance(col, CellArray):
            return CellArray([col.data[r] for r in picked],
                             ncols=col.shape[1])
        return col._spawn([col.data[r] for r in picked])

    def mix_rows(col_a, col_b, entries):
        """entries: [('A'|'B', row)] -> column of those rows."""
        if type(col_a) is np.ndarray:
            if not entries:
                return col_a[:0, :]
            return np.vstack([
                (col_a if src == "A" else col_b)[r:r + 1, :]
                for src, r in entries])
        data = [(col_a if src == "A" else col_b).data[r]
                for src, r in entries]
        if isinstance(col_a, CellArray):
            return CellArray(data, ncols=col_a.shape[1])
        return col_a._spawn(data)

    def table_rows(name, table, cols):
        """Per-row (key, sortkey); key None if any element
        of the row is missing (such a row never matches)."""
        height = table.height
        per_row = [[] for _ in range(height)]
        if table.is_timetable:
            times = column_elements(name, table.rowtimes, height)
            for r in range(height):
                per_row[r].extend(times[r])
        for col in cols:
            elements = column_elements(name, col, height)
            for r in range(height):
                per_row[r].extend(elements[r])
        rows = []
        for elements in per_row:
            if any(key is None for key, _ in elements):
                key = None
            else:
                key = tuple(k for k, _ in elements)
            rows.append((key, tuple(sk for _, sk in elements)))
        return rows

    def check_pair(name, a, b):
        """Validate a table pair; return B's columns in A's
        variable order."""
        if a.is_timetable != b.is_timetable:
            err(name, "هر دو ورودی جدول‌اند یا هر دو "
                      "timetable؛ آمیخته نمی‌شود")
        if sorted(a.names) != sorted(b.names) or \
                len(set(a.names)) != len(a.names):
            err(name, "نام متغیرهای دو جدول یکسان است")
        if bool(a.rownames) != bool(b.rownames):
            err(name, "نام سطر یا در هر دو جدول هست یا در "
                      "هیچ‌کدام")
        b_cols = [b.cols[b.names.index(n)] for n in a.names]
        for var, col_a, col_b in zip(a.names, a.cols, b_cols):
            if col_kind(name, col_a) != col_kind(name, col_b) \
                    or col_width(col_a) != col_width(col_b):
                err(name, f"متغیر '{var}' در دو جدول از یک "
                          "نوع و یک پهنا است")
        if a.is_timetable and (
                col_kind(name, a.rowtimes)
                != col_kind(name, b.rowtimes)):
            err(name, "زمان سطرهای دو timetable از یک نوع است")
        return b_cols

    def flag_text(arg):
        text = text_of(arg)
        return text.strip().lower() if text is not None else None

    def parse_order(name, args):
        order = "sorted"
        seen = set()
        for arg in args:
            flag = flag_text(arg)
            if flag is None:
                err(name, "گزینه رشته است: 'stable' یا "
                          "'sorted' یا 'rows'")
            if flag == "legacy":
                err(name, "'legacy' برای جدول و timetable "
                          "پشتیبانی نمی‌شود")
            if flag not in ("stable", "sorted", "rows") \
                    or flag in seen:
                err(name, f"گزینهٔ '{flag}' شناخته نیست یا "
                          "تکراری است")
            seen.add(flag)
            if flag in ("stable", "sorted"):
                if seen & {"stable", "sorted"} - {flag}:
                    err(name, "'stable' و 'sorted' با هم "
                              "نمی‌آیند")
                order = flag
        return order

    def index_col(indices):
        return np.array([[float(i + 1)] for i in indices]) \
            .reshape(-1, 1)

    # ---- set operations ----
    def set_op(name, a, b, order):
        b_cols = check_pair(name, a, b)
        rows_a = table_rows(name, a, a.cols)
        rows_b = table_rows(name, b, b_cols)
        first_a, first_b = {}, {}
        for i, (key, _) in enumerate(rows_a):
            if key is not None and key not in first_a:
                first_a[key] = i
        for j, (key, _) in enumerate(rows_b):
            if key is not None and key not in first_b:
                first_b[key] = j

        def distinct(rows, first, src):
            """First occurrences plus every missing row."""
            return [(src, i) for i, (key, _) in enumerate(rows)
                    if key is None or first[key] == i]

        entries_a = distinct(rows_a, first_a, "A")
        entries_b = distinct(rows_b, first_b, "B")
        if name == "intersect":
            entries = [(src, i) for src, i in entries_a
                       if rows_a[i][0] is not None
                       and rows_a[i][0] in first_b]
        elif name == "setdiff":
            entries = [(src, i) for src, i in entries_a
                       if rows_a[i][0] is None
                       or rows_a[i][0] not in first_b]
        elif name == "union":
            entries = entries_a + [
                (src, j) for src, j in entries_b
                if rows_b[j][0] is None
                or rows_b[j][0] not in first_a]
        else:  # setxor
            entries = [(src, i) for src, i in entries_a
                       if rows_a[i][0] is None
                       or rows_a[i][0] not in first_b] + [
                (src, j) for src, j in entries_b
                if rows_b[j][0] is None
                or rows_b[j][0] not in first_a]
        if order == "sorted":
            def sortkey(entry):
                src, i = entry
                return (rows_a if src == "A" else rows_b)[i][1]
            entries = sorted(entries, key=sortkey)
        cols = [mix_rows(col_a, col_b, entries)
                for col_a, col_b in zip(a.cols, b_cols)]
        rownames = [(a.rownames if src == "A" else b.rownames)[i]
                    for src, i in entries] if a.rownames else None
        rowtimes = mix_rows(a.rowtimes, b.rowtimes, entries) \
            if a.is_timetable else None
        result = TableArray(list(a.names), cols,
                            rownames=rownames,
                            rowtimes=rowtimes,
                            time_name=a.time_name)
        ia = index_col([i for src, i in entries if src == "A"])
        if name == "intersect":
            ib = index_col([first_b[rows_a[i][0]]
                            for _, i in entries])
            return [result, ia, ib]
        if name == "setdiff":
            return [result, ia]
        ib = index_col([j for src, j in entries if src == "B"])
        return [result, ia, ib]

    def make_set_op(name):
        def run(it, args):
            if len(args) >= 2 and (isinstance(args[0], TableArray)
                                   or isinstance(args[1],
                                                 TableArray)):
                if not all(isinstance(x, TableArray)
                           for x in args[:2]):
                    err(name, "هر دو ورودی جدول‌اند")
                order = parse_order(name, args[2:])
                return multi_out(
                    it, set_op(name, args[0], args[1], order))
            # Delegate, normalising string-scalar flags to
            # char (the documented spelling is "stable").
            return core[name](it, [
                text_of(arg) if text_of(arg) is not None
                and i >= 2 else arg
                for i, arg in enumerate(args)])
        return run

    def ismember(it, args):
        if len(args) >= 2 and (isinstance(args[0], TableArray)
                               or isinstance(args[1], TableArray)):
            if not all(isinstance(x, TableArray)
                       for x in args[:2]):
                err("ismember", "هر دو ورودی جدول‌اند")
            for arg in args[2:]:
                flag = flag_text(arg)
                if flag == "legacy":
                    err("ismember", "'legacy' برای جدول و "
                                    "timetable پشتیبانی نمی‌شود")
                if flag != "rows":
                    err("ismember", "تنها گزینه 'rows' است")
            a, b = args[0], args[1]
            b_cols = check_pair("ismember", a, b)
            first_b = {}
            for j, (key, _) in enumerate(
                    table_rows("ismember", b, b_cols)):
                if key is not None and key not in first_b:
                    first_b[key] = j
            lia, locb = [], []
            for key, _ in table_rows("ismember", a, a.cols):
                j = first_b.get(key) if key is not None else None
                lia.append([j is not None])
                locb.append([float(j + 1) if j is not None
                             else 0.0])
            return multi_out(it, [
                np.array(lia, dtype=bool).reshape(-1, 1),
                np.array(locb, dtype=float).reshape(-1, 1)])
        return core["ismember"](it, [
            text_of(arg) if text_of(arg) is not None and i >= 2
            else arg for i, arg in enumerate(args)])

    # ---- join ----
    def spec_names(name, value, table, what):
        """Variable selector -> list of names (names, cellstr,
        string array, indices, or a logical vector)."""
        text = text_of(value)
        if text is not None:
            names = [text]
        elif isinstance(value, (CellArray, StringArray)):
            flat = value.flat_column_major() \
                if hasattr(value, "flat_column_major") else \
                [c for row in value.data for c in row]
            names = [text_of(c) for c in flat]
            if not names or any(n is None for n in names):
                err(name, f"{what} نام متغیر یا سلول نام‌هاست")
        elif type(value) is np.ndarray and value.dtype == bool:
            flat = value.ravel(order="F")
            if flat.size != table.width:
                err(name, f"{what} بردار منطقی به پهنای جدول است")
            names = [n for n, keep in zip(table.names, flat)
                     if keep]
        elif type(value) is np.ndarray \
                and value.dtype.kind in "biuf":
            names = []
            for v in value.ravel(order="F"):
                if v != int(v) or not 1 <= int(v) <= table.width:
                    err(name, f"{what} شاخص متغیر در بازهٔ "
                              "۱ تا پهنای جدول است")
                names.append(table.names[int(v) - 1])
        else:
            err(name, f"{what} نام، شاخص یا بردار منطقی است")
        if len(set(names)) != len(names):
            err(name, f"{what} متغیر تکراری ندارد")
        return names

    def key_descriptors(name, value, table, what):
        """Key selector -> [('var', name) | ('row',)]."""
        if type(value) is np.ndarray \
                and value.dtype.kind in "biuf" \
                and value.dtype != bool:
            return [("var", n) for n in
                    spec_names(name, value, table, what)]
        names = spec_names(name, value, table, what)
        out = []
        for n in names:
            if n == "Row" or (table.is_timetable
                              and n == table.time_name):
                out.append(("row",))
            elif n in table.names:
                out.append(("var", n))
            else:
                err(name, f"کلید '{n}' در جدول نیست")
        return out

    def join_keys(name, table, descriptors):
        """Per-row key tuple, or None where a key element is
        missing (a missing key never matches)."""
        height = table.height
        per_row = [[] for _ in range(height)]
        for desc in descriptors:
            if desc[0] == "row":
                if table.is_timetable:
                    elements = column_elements(
                        name, table.rowtimes, height)
                    for r in range(height):
                        per_row[r].extend(elements[r])
                elif table.rownames:
                    for r in range(height):
                        per_row[r].append(
                            element(table.rownames[r], "string"))
                else:
                    err(name, "کلید 'Row' نام سطر می‌خواهد")
            else:
                col = table.cols[table.names.index(desc[1])]
                elements = column_elements(name, col, height)
                for r in range(height):
                    per_row[r].extend(elements[r])
        keys = []
        for elements in per_row:
            if any(key is None for key, _ in elements):
                keys.append(None)
            else:
                keys.append(tuple(k for k, _ in elements))
        return keys

    def join(it, args):
        if not args or not isinstance(args[0], TableArray):
            return core["join"](it, args)
        if len(args) < 2 or not isinstance(args[1], TableArray):
            err("join", "T = join(Tleft, Tright) دو جدول "
                        "می‌خواهد")
        left, right = args[0], args[1]
        opts = H["name_value"](
            "join", list(args[2:]),
            ["Keys", "LeftKeys", "RightKeys", "LeftVariables",
             "RightVariables", "KeepOneCopy"])
        if "Keys" in opts and ("LeftKeys" in opts
                               or "RightKeys" in opts):
            err("join", "یا 'Keys' یا 'LeftKeys'/'RightKeys'")
        if ("LeftKeys" in opts) != ("RightKeys" in opts):
            err("join", "'LeftKeys' و 'RightKeys' با هم‌اند")
        if "LeftKeys" in opts:
            ldesc = key_descriptors("join", opts["LeftKeys"],
                                    left, "LeftKeys")
            rdesc = key_descriptors("join", opts["RightKeys"],
                                    right, "RightKeys")
            if len(ldesc) != len(rdesc):
                err("join", "شمار کلیدهای چپ و راست برابر است")
        elif "Keys" in opts:
            ldesc = key_descriptors("join", opts["Keys"],
                                    left, "Keys")
            rdesc = key_descriptors("join", opts["Keys"],
                                    right, "Keys")
        else:
            common = [n for n in left.names if n in right.names]
            ldesc = rdesc = [("var", n) for n in common]
            if left.is_timetable and right.is_timetable:
                ldesc = [("row",)] + ldesc
                rdesc = [("row",)] + rdesc
            if not ldesc:
                err("join", "متغیر مشترکی برای کلید نیست؛ "
                            "'Keys' را صریح بدهید")
        # Key variables must agree in kind and width.
        for ld, rd in zip(ldesc, rdesc):
            if ld[0] == "var" and rd[0] == "var":
                col_l = left.cols[left.names.index(ld[1])]
                col_r = right.cols[right.names.index(rd[1])]
                if col_kind("join", col_l) \
                        != col_kind("join", col_r) \
                        or col_width(col_l) != col_width(col_r):
                    err("join", f"کلید '{ld[1]}' در دو جدول از "
                                "یک نوع و یک پهناست")
        right_index = {}
        for j, key in enumerate(join_keys("join", right, rdesc)):
            if key is None:
                continue
            if key in right_index:
                err("join", "مقدار کلید در Tright یکتا است؛ "
                            "تکراری یافت شد")
            right_index[key] = j
        iright = []
        for key in join_keys("join", left, ldesc):
            if key is None or key not in right_index:
                err("join", "Tright همهٔ مقادیر کلید Tleft را "
                            "دارد؛ مقداری یافت نشد")
            iright.append(right_index[key])
        lkey_vars = [d[1] for d in ldesc if d[0] == "var"]
        rkey_vars = [d[1] for d in rdesc if d[0] == "var"]
        left_vars = spec_names("join", opts["LeftVariables"],
                               left, "LeftVariables") \
            if "LeftVariables" in opts else list(left.names)
        right_vars = spec_names("join", opts["RightVariables"],
                                right, "RightVariables") \
            if "RightVariables" in opts else \
            [n for n in right.names if n not in rkey_vars]
        for n in left_vars:
            if n not in left.names:
                err("join", f"متغیر '{n}' در Tleft نیست")
        for n in right_vars:
            if n not in right.names:
                err("join", f"متغیر '{n}' در Tright نیست")
        if "KeepOneCopy" in opts:
            keep = spec_names("join", opts["KeepOneCopy"],
                              left, "KeepOneCopy")
            for n in keep:
                if n in lkey_vars or n not in left.names \
                        or n not in right.names:
                    err("join", f"KeepOneCopy متغیر غیرکلید "
                                f"مشترک است؛ '{n}' نیست")
            right_vars = [n for n in right_vars if n not in keep]
        clash = set(left_vars) & set(right_vars)
        out_names = [n + "_Tleft" if n in clash else n
                     for n in left_vars] + \
                    [n + "_Tright" if n in clash else n
                     for n in right_vars]
        if len(set(out_names)) != len(out_names):
            err("join", "نام متغیر خروجی پس از پسوند هم "
                        "تکراری است")
        out_cols = [slice_rows(
                        left.cols[left.names.index(n)],
                        list(range(left.height)))
                    for n in left_vars] + \
                   [slice_rows(right.cols[right.names.index(n)],
                               iright) for n in right_vars]
        result = TableArray(
            out_names, out_cols,
            rownames=list(left.rownames) if left.rownames
            else None,
            rowtimes=slice_rows(left.rowtimes,
                                list(range(left.height)))
            if left.is_timetable else None,
            time_name=left.time_name)
        return multi_out(it, [result, index_col(iright)])

    set_help = {
        "intersect": ("اشتراک سطرهای دو جدول یا timetable "
                      "بی‌تکرار، مرتب‌شده؛ 'stable' ترتیب "
                      "ظهور در A را نگه می‌دارد و ia و ib "
                      "جای سطرهای C در A و B‌اند. روی آرایه "
                      "اشتراک مقادیر است."),
        "union": ("اجتماع سطرهای دو جدول یا timetable "
                  "بی‌تکرار، مرتب‌شده؛ 'stable' ترتیب ظهور "
                  "در A و سپس B را نگه می‌دارد و C ترکیب "
                  "مرتب A(ia,:) و B(ib,:) است. روی آرایه "
                  "اجتماع مقادیر است."),
        "setdiff": ("سطرهای A که در B نیستند، بی‌تکرار و "
                    "مرتب‌شده؛ 'stable' ترتیب ظهور در A را "
                    "نگه می‌دارد و ia جای سطرهای C در A است. "
                    "روی آرایه تفاضل مقادیر است."),
        "setxor": ("سطرهایی که فقط در یکی از دو جدول یا "
                   "timetable هستند، بی‌تکرار و مرتب‌شده؛ "
                   "'stable' ترتیب ظهور در A و سپس B را نگه "
                   "می‌دارد. روی آرایه تفاضل متقارن مقادیر "
                   "است."),
    }
    out = {}
    for name in SET_OPS:
        outs = "[C, ia] = " if name == "setdiff" \
            else "[C, ia, ib] = "
        out[name] = (
            make_set_op(name),
            f"C = {name}(A, B)  یا  {outs}{name}(A, B, "
            f"'stable')\n{set_help[name]} نام متغیرها در دو "
            "جدول یکسان و تطبیق با نام است، نام سطر در "
            "برابری شمرده نمی‌شود، در timetable زمان سطر "
            "شمرده می‌شود و سطر دارای مقدار گمشده هرگز "
            "جفت نمی‌شود.\n"
            "مثال: C = " + name +
            "(table([1;2;3]), table([2;3;4]))",
            (-1, 2 if name == "setdiff" else 3), "مجموعه")
    out["ismember"] = (
        ismember,
        "Lia = ismember(A, B)  یا  [Lia, Locb] = "
        "ismember(A, B)\nروی جدول و timetable برای هر سطر "
        "A یک مقدار منطقی در ستونی برمی‌گردد و Locb جای "
        "نخستین سطر برابر در B است (۰ یعنی نیست)؛ زمان "
        "سطر timetable شمرده می‌شود و سطر دارای مقدار "
        "گمشده هرگز عضو نیست. روی آرایه عضویت مقادیر است "
        "و 'rows' سطرها را مقایسه می‌کند.\n"
        "مثال: [Lia, Locb] = ismember(table([1;2;3]), "
        "table([2;3;4]))",
        (-1, 2), "مرتب‌سازی و جست‌وجو")
    out["join"] = (
        join,
        "T = join(Tleft, Tright)  یا  [T, iright] = "
        "join(Tleft, Tright, 'Keys', 'id')  یا  t = "
        "join(s, delim)\nدو جدول را با متغیرهای کلید "
        "(پیش‌فرض متغیرهای هم‌نام؛ در دو timetable زمان "
        "سطر) به هم می‌چسباند: ترتیب سطر Tleft می‌ماند، "
        "مقدار کلید در Tright یکتاست و همهٔ کلیدهای Tleft "
        "را دارد، و iright سطر متناظر Tright است. گزینه‌ها: "
        "'Keys'، 'LeftKeys'/'RightKeys' ('Row' برای نام "
        "سطر)، 'LeftVariables'، 'RightVariables' و "
        "'KeepOneCopy'؛ هم‌نام غیرکلید پسوند _Tleft و "
        "_Tright می‌گیرد. روی بردار رشته، join آن را با "
        "جداکننده (پیش‌فرض فاصله) یک رشته می‌کند.\n"
        "مثال: T = join(table([1;2],[10;20],"
        "'VariableNames',{'id','v'}), table([2;1],"
        "[200;100],'VariableNames',{'id','w'}))",
        (-1, 2), "رشته و چاپ")
    return out
