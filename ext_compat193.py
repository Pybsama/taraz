"""Plan-2 step 193 (Lane 1): unique TreatMissingAsDistinct
remainder, closing the flag left by step 165.

The numeric core was already closed in mr.py at step 186
(NaN distinct by default; TreatMissingAsDistinct=false
collapses it, with 'rows'/'stable'/'sorted'/'first'/'last'
and NaT/<missing>/<undefined> likewise).  Probing against
the MathWorks unique page (R2026b) found the documented
remainder still red, and this module closes exactly that:

- 'legacy' together with TreatMissingAsDistinct is
  documented as not supported; it was silently accepted.
- Option flags as string scalars ("stable", "rows",
  "TreatMissingAsDistinct", ...) were rejected; the page
  writes every flag in double quotes.
- unique(T) on a table/timetable was an error.  Now: unique
  rows in sorted order (by the variables in order; a
  timetable counts its row times and the output is sorted
  by them), 'stable'/'first'/'last' honoured, row names
  ignored for uniqueness, 'rows' accepted as the same
  row-wise operation, 'legacy' rejected (documented).
  With TreatMissingAsDistinct=false two rows are duplicates
  when the missing values sit in the same columns and the
  nonmissing values match; by default a row holding a
  missing value never duplicates another.
- unique(A,'rows') on string/datetime/duration/categorical
  arrays was rejected; only cell arrays are documented as
  unsupported for 'rows'.  'legacy' stays rejected for
  categorical/datetime/duration (documented) and keeps its
  row-vector/last-occurrence behaviour for string rows.

Everything else delegates to the mr.py core builtin captured
at registration, so step-186 semantics cannot regress here.
Rejected by name, never approximated: struct-valued table
variables and non-text cell elements in a table variable.

Witness: test_compat193.py -- 13 of 16 guard tests red
before (1 failure + 12 errors; the 2 step-186 core pins and
the table-'legacy' error assertion already passed), 16
green after; reference values hand-computed.
"""
import math
import sys


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    CAT = "مجموعه"
    GRID_KINDS = {"StringArray": "string",
                  "DateTimeArray": "datetime",
                  "DurationArray": "duration",
                  "CategoricalArray": "categorical"}
    FLAGS = ("rows", "stable", "sorted", "first", "last",
             "legacy")

    # The core builtin this module wraps: mr.py is mid-import
    # while extensions load, and BUILTINS already holds it.
    core = None
    for mod in list(sys.modules.values()):
        builtins = getattr(mod, "BUILTINS", None)
        if isinstance(builtins, dict) and "unique" in builtins \
                and str(getattr(mod, "__file__", "")) \
                .endswith("mr.py"):
            core = builtins["unique"]
            break
    if core is None:
        raise RuntimeError(
            "ext_compat193: core unique builtin not found")

    def err(msg):
        raise EvalError(f"unique: {msg}")

    def flag_text(arg):
        """Option flag as text: char, or a string scalar."""
        if isinstance(arg, str):
            return arg
        if isinstance(arg, StringArray) and arg.size == 1:
            value = arg.data[0][0]
            if isinstance(value, str):
                return value
        return None

    def missing_value(value):
        if isinstance(value, bool):
            return value
        if type(value) is np.ndarray and value.size == 1 \
                and value.dtype in (bool, float, int):
            v = float(value.ravel()[0])
            if v in (0.0, 1.0):
                return bool(v)
        err("TreatMissingAsDistinct مقدار منطقی می‌خواهد: "
            "true / false")

    def parse(args):
        """Loose option scan: (opts, unknown_seen).  Unknown
        options are left for the core to reject on the
        delegation path; intercepted paths reject them here."""
        opts = {"rows": False, "order": "sorted",
                "order_explicit": False,
                "occurrence": "first",
                "occurrence_explicit": False,
                "legacy": False, "treat_missing": True,
                "treat_missing_explicit": False}
        unknown = False
        seen = set()
        i = 0
        while i < len(args):
            text = flag_text(args[i])
            i += 1
            if text is None:
                unknown = True
                continue
            flag = text.strip().lower()
            if flag == "treatmissingasdistinct":
                if i >= len(args):
                    err("TreatMissingAsDistinct=false")
                opts["treat_missing"] = missing_value(args[i])
                opts["treat_missing_explicit"] = True
                i += 1
                continue
            if flag not in FLAGS or flag in seen:
                unknown = True
                continue
            seen.add(flag)
            if flag == "rows":
                opts["rows"] = True
            elif flag in ("stable", "sorted"):
                if seen & {"stable", "sorted"} - {flag}:
                    unknown = True
                opts["order"] = flag
                opts["order_explicit"] = True
            elif flag in ("first", "last"):
                if seen & {"first", "last"} - {flag}:
                    unknown = True
                opts["occurrence"] = flag
                opts["occurrence_explicit"] = True
            else:
                opts["legacy"] = True
        return opts, unknown

    # One row element -> (key, sortkey); key None marks a
    # missing element.  Keys are type-tagged so values from
    # different table variables never collide.
    def element(value, kind, cats=()):
        if value is None or (isinstance(value, float)
                             and math.isnan(value)):
            return None, (1, 0.0, 0.0, "")
        if kind == "logical":
            return ("bool", bool(value)), \
                (0, float(value), 0.0, "")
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

    def run_rows(row_elements, opts):
        """row_elements: list of rows, each a list of
        (key, sortkey).  Returns (picked row indices 0-based
        in result order, ia, ic) with MATLAB index shapes."""
        groups, by_key = [], {}
        for r, elements in enumerate(row_elements):
            if any(key is None for key, _ in elements):
                if opts["treat_missing"]:
                    key = None  # never duplicates another row
                else:
                    key = tuple(
                        ("missing",) if k is None else k
                        for k, _ in elements)
            else:
                key = tuple(k for k, _ in elements)
            if key is not None and key in by_key:
                by_key[key]["last"] = r
                continue
            group = {"key": key, "first": r, "last": r,
                     "sortkey": tuple(sk for _, sk in elements)}
            groups.append(group)
            if key is not None:
                by_key[key] = group
        ordered = groups if opts["order"] == "stable" else \
            sorted(groups, key=lambda g: g["sortkey"])
        pick = opts["occurrence"] if \
            opts["occurrence_explicit"] or not opts["legacy"] \
            else "last"
        picked = [g[pick] for g in ordered]
        place = {id(g): i + 1 for i, g in enumerate(ordered)}
        distinct = [g for g in groups if g["key"] is None]
        ic_values = []
        for elements in row_elements:
            if opts["treat_missing"] and any(
                    key is None for key, _ in elements):
                group = distinct.pop(0)
            else:
                key = tuple(
                    ("missing",) if k is None else k
                    for k, _ in elements)
                group = by_key[key]
            ic_values.append(float(place[id(group)]))
        if opts["legacy"]:
            ia = np.array([[float(r + 1) for r in picked]])
            ic = np.array([ic_values], dtype=float) \
                .reshape(1, -1)
        else:
            ia = np.array([[float(r + 1)] for r in picked]) \
                .reshape(-1, 1)
            ic = np.array([[v] for v in ic_values]) \
                .reshape(-1, 1)
        return picked, ia, ic

    def check_intercepted(opts, unknown, legacy_ok):
        if unknown:
            err("گزینهٔ ناشناخته یا تکراری؛ 'rows'، 'stable'، "
                "'sorted'، 'first'، 'last'، 'legacy' و "
                "TreatMissingAsDistinct پشتیبانی می‌شود")
        if opts["legacy"] and not legacy_ok:
            err("'legacy' برای categorical و datetime و "
                "duration و table و timetable نیست")
        if opts["legacy"] and opts["order_explicit"] \
                and opts["occurrence_explicit"]:
            err("'legacy' با هر دو گزینهٔ ترتیب و رخداد "
                "('stable'/'sorted' و 'first'/'last') نمی‌آید")

    def grid_rows(value, opts, unknown):
        kind = GRID_KINDS[type(value).__name__]
        check_intercepted(opts, unknown, kind == "string")
        cats = tuple(value.cats) \
            if isinstance(value, CategoricalArray) else ()
        rows = [[element(v, kind, cats) for v in row]
                for row in value.data]
        picked, ia, ic = run_rows(rows, opts)
        result = value._spawn([value.data[r] for r in picked])
        return result, ia, ic

    def column_elements(col, height):
        """One table variable -> per-row list of element
        lists (a variable may itself have several columns)."""
        if type(col) is np.ndarray:
            if col.ndim != 2 or col.shape[0] != height:
                err("متغیر جدول ماتریس هم‌ارتفاع با جدول است")
            kind = "logical" if col.dtype == bool else "num"
            return [[element(col[r, c], kind)
                     for c in range(col.shape[1])]
                    for r in range(height)]
        kind = GRID_KINDS.get(type(col).__name__)
        if kind is not None:
            cats = tuple(col.cats) \
                if isinstance(col, CategoricalArray) else ()
            return [[element(v, kind, cats) for v in col.data[r]]
                    for r in range(height)]
        if isinstance(col, CellArray):
            rows = []
            for r in range(height):
                elements = []
                for v in col.data[r]:
                    if not isinstance(v, str):
                        err("متغیر سلولی جدول فقط رشته نگه "
                            "می‌دارد تا unique شود")
                    elements.append(element(v, "cellstr"))
                rows.append(elements)
            return rows
        err("متغیر جدول از این نوع unique نمی‌شود؛ ستون عددی، "
            "رشته‌ای، رده‌ای، datetime یا duration بده")

    def slice_column(col, picked):
        if type(col) is np.ndarray:
            return col[picked, :] if picked else \
                col[:0, :]
        if isinstance(col, CellArray):
            return CellArray([col.data[r] for r in picked],
                             ncols=col.shape[1])
        return col._spawn([col.data[r] for r in picked])

    def table_unique(table, opts, unknown):
        check_intercepted(opts, unknown, legacy_ok=False)
        height = table.height
        per_row = [[] for _ in range(height)]
        if table.is_timetable:
            times = column_elements(table.rowtimes, height)
            for r in range(height):
                per_row[r].extend(times[r])
        for col in table.cols:
            elements = column_elements(col, height)
            for r in range(height):
                per_row[r].extend(elements[r])
        picked, ia, ic = run_rows(per_row, opts)
        result = TableArray(
            list(table.names),
            [slice_column(col, picked) for col in table.cols],
            rownames=[table.rownames[r] for r in picked]
            if table.rownames else None,
            rowtimes=slice_column(table.rowtimes, picked)
            if table.is_timetable else None,
            time_name=table.time_name)
        return result, ia, ic

    def unique(it, a):
        if not a:
            return core(it, a)  # core raises its own message
        opts, unknown = parse(a[1:])
        if opts["legacy"] and opts["treat_missing_explicit"]:
            err("'legacy' با TreatMissingAsDistinct نمی‌آید")
        value = a[0]
        if isinstance(value, TableArray):
            result, ia, ic = table_unique(value, opts, unknown)
            return multi_out(it, [result, ia, ic])
        if opts["rows"] and type(value).__name__ in GRID_KINDS:
            result, ia, ic = grid_rows(value, opts, unknown)
            return multi_out(it, [result, ia, ic])
        # Delegate with string-scalar flags normalised to char.
        args = [value] + [
            flag_text(arg) if flag_text(arg) is not None else arg
            for arg in a[1:]]
        return core(it, args)

    return {
        "unique": (
            unique,
            "C = unique(A)  یا  [C, ia, ic] = unique(A)  یا  "
            "C = unique(A, 'stable')  یا  C = unique(A, 'rows')"
            "  یا  C = unique(A, TreatMissingAsDistinct=false)\n"
            "مقادیر یکتا به ترتیب مرتب (یا 'stable' به ترتیب "
            "ظهور)؛ 'first'/'last' شاخص ia را برمی‌گزیند و "
            "'rows' هر سطر را یک موجودیت می‌گیرد، برای آرایهٔ "
            "رشته‌ای و datetime و duration و categorical نیز. "
            "مقدار گمشده (NaN و NaT و <missing> و <undefined>) "
            "پیش‌فرض متمایز است و هر نمونه‌اش در C می‌آید؛ با "
            "TreatMissingAsDistinct=false نمونه‌های تکراری "
            "گمشده یکی می‌شوند (در 'rows' و جدول، سطرها وقتی "
            "تکراری‌اند که گمشده‌ها در ستون‌های یکسان باشند و "
            "باقی برابر). روی جدول و timetable سطرهای یکتا "
            "برمی‌گردد و 'legacy' با TreatMissingAsDistinct و "
            "برای جدول نمی‌آید.\n"
            "مثال: C = unique([5 8 NaN NaN], "
            "TreatMissingAsDistinct=false)",
            (-1, 3), CAT),
    }
