# -*- coding: utf-8 -*-
"""گام ۶۵۳ — سازگاری Database Toolbox: نقص‌های D1 تا D8 گام ۶۵۰.

D1: صورت عملگری مستند RowFilter ساخته شد: rf=rowfilter('a')
و rf.a>1 و ترکیب با & و | و ~ و مقایسهٔ ستون با ستون؛
شرط مرکب در sqlread و fetch و joinها و sqlupdate و
opts.RowFilter کار می‌کند. ismissing(rf.a) و مقایسه با
missing و string و datetime (مسیر عملگر تایپ‌دار هسته
پیش از قلاب ساختار می‌نشیند) و توابع رشته‌ای RowFilter
سنجاق است.
D2: close(conn) اتصال واقعی SQLite را می‌بندد و isopen پس از
آن ۰ است و هر عملیات بعدی خطاست؛ close گرافیکی به نسخهٔ
اصلی سپرده می‌شود. فیلد IsOpen در ساختار کپی‌شده کهنه
می‌ماند (handle نیست) و سنجاق است.
D3: testConnection برای Vendor=SQLite زیر برچسب jdbc/odbc
فایل را واقعاً با موتور SQLite می‌آزماید و
databaseConnectionOptions رابط ناشناخته را رد می‌کند؛
اتصال واقعی JDBC/ODBC و MySQL/PostgreSQL و odbc و ORM
(ormread/ormwrite/ormupdate) نیست و سنجاق است؛ database
امضای هستهٔ دیگری دارد و دست نخورد.
D4: ستون متنی خوانده‌شده string است؛ datetime و
categorical و logical با نوع اعلامی ستون
(DATETIME/TEXT_CATEGORICAL/BOOLEAN) در sqlwrite و
datainsert و sqlupdate رفت‌وبرگشت می‌شوند و ColumnType در
sqlwrite و VariableTypes در databaseImportOptions پذیرفته
می‌شود. ترتیب رده‌های categorical و قالب datetime و
NULL منطقی حفظ نمی‌شود و سنجاق است.
D5: splitsqlquery نحو مستند OFFSET/FETCH NEXT می‌دهد و
fetch و execute و exec آن را برای SQLite به LIMIT/OFFSET
ترجمه می‌کنند تا صفحه‌ها بازچینی شوند؛ سند رابط SQLite را
پشتیبانی نمی‌کند و کوئری داده‌شده بیرون از تراز روی SQLite
خام اجرا نمی‌شود؛ سنجاق است.
D6: runstoredprocedure ساخته نشد؛ SQLite رویهٔ ذخیره‌شده
ندارد و نامِ همیشه‌خطا شاهد جعلی بود. سنجاق ماند.
D7: NULL متنی <missing> رشته‌ای است و از '' جداست؛ NULL
عددی NaN می‌ماند. شکل sqltableinfo و Metadata در
fetchmulti و :memory: همچنان وارسی‌نشده و سنجاق است.
D8: sqlupdate چندردیفی طبق سند سلولِ فیلتر می‌خواهد
(یک فیلتر برای هر ردیف، جفت‌به‌جفت) و فیلتر یگانه با
دادهٔ چندردیفی خطاست؛ انتظار سنجاق گام ۶۵۰ (جفت‌شدن با
فیلتر یگانه) مستند نیست. datainsert و fastinsert جدول
موجود می‌خواهند و جدول نیست خطاست؛ sqlwrite همچنان
می‌سازد.
نوزده override و هیچ نام تازه؛ mr.py و ext_fuzz650.py دست
نخورد. صورت‌های استاندارد ۶۵۰ تا حد امکان به نسخهٔ اصلی
سپرده می‌شوند. اتصال زنده از رجیستری ماژول اصلی خوانده
می‌شود (سابقهٔ دسترسی به حالت ماژول در گام‌های ۱۹۳ و
۲۰۵) تا close واقعی و خواندن دقیق NULL و نوع ممکن شود.
"""

import math
import os
import re
import sqlite3
from datetime import datetime as _dt

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_FETCH_NEXT = re.compile(
    r"^(.*?)\s+OFFSET\s+(\d+)\s+ROWS\s+FETCH\s+NEXT\s+"
    r"(\d+)\s+ROWS\s+ONLY\s*;?\s*$", re.I | re.S)
_RESERVED = ("VariableNames", "Column", "Operator",
             "Value", "TarazRF", "SQL")


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    DateTimeArray = H["DateTimeArray"]
    CategoricalArray = H["CategoricalArray"]
    datenum_of = H["datenum_of"]
    from_datenum = H["from_datenum"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)
    PREV_UNOP = getattr(_mr, "_SYS_UNOP_HOOK", None)
    # Live connection registry of the original implementation
    # (ext_fuzz650 module state); closing/typing need the real
    # sqlite3 connection, which no public surface exposes.
    CONNS = ORIG["sqlite"].__globals__.get("_CONNS", {})
    CAT = "Database"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۵۳: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۵۳: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args):
        it._nout_stack.append(1)
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    def one(x):
        return np.array([[float(x)]])

    def struct(d):
        d = {k: (one(v) if isinstance(v, (int, float))
                 and not isinstance(v, bool) else v)
             for k, v in d.items()}
        return StructArray(list(d.keys()), [[d]])

    def fields_of(name, v, what="cfg"):
        if not (isinstance(v, StructArray)
                and v.shape == (1, 1)):
            err(name, f"{what} ساختار است")
        return v.data[0][0]

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        return t.strip()

    def scalar(name, v, what="ورودی"):
        a = np.asarray(as_array(v), dtype=float)
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی است")
        return float(a.ravel()[0])

    def cellstr(name, v, what="نام‌ها"):
        t = text_of(v)
        if t is not None:
            return [t.strip()]
        if isinstance(v, StringArray):
            return [x for row in v.data for x in row]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for x in row:
                    tx = text_of(x)
                    if tx is None:
                        err(name, f"{what} سلول رشته‌ای است")
                    out.append(tx.strip())
            return out
        err(name, f"{what} رشته یا سلول رشته‌ای است")

    def cell_of_strs(strs):
        return CellArray([[s for s in strs]])

    def nv_pairs(name, args):
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    def ident(name, s, what="نام"):
        if not _IDENT.match(s or ""):
            err(name, f"{what} نامعتبر است: {s!r}")
        return '"' + s + '"'

    def sanitize(names):
        out, seen = [], {}
        for n in names:
            s = re.sub(r"[^A-Za-z0-9_]", "_", str(n))
            if not s or s[0].isdigit():
                s = "x" + s
            if s in seen:
                seen[s] += 1
                s = f"{s}_{seen[s]}"
            else:
                seen[s] = 1
            out.append(s)
        return out

    # ---------- connection ----------
    def is_conn(v):
        return (isinstance(v, StructArray)
                and v.shape == (1, 1)
                and "ConnectionId" in v.data[0][0]
                and "Database" in v.data[0][0]
                and "IsOpen" in v.data[0][0])

    def conn_rec(name, v):
        d = fields_of(name, v, "conn")
        if "ConnectionId" not in d:
            err(name, "conn اتصال sqlite است")
        cid = int(np.asarray(as_array(d["ConnectionId"]),
                             dtype=float).ravel()[0])
        rec = CONNS.get(cid)
        if rec is None or rec["conn"] is None:
            err(name, "اتصال بسته است")
        return cid, rec, d

    def maybe_begin(rec, d):
        t = text_of(d.get("AutoCommit", "on")) or "on"
        if t.strip().lower() == "off" \
                and not rec["conn"].in_transaction:
            rec["conn"].execute("BEGIN")

    def run_sql(name, rec, d, sql, params=()):
        maybe_begin(rec, d)
        try:
            return rec["conn"].execute(sql, list(params))
        except sqlite3.Error as e:
            err(name, f"خطای SQL: {e}")

    def table_info(name, rec, table):
        cur = rec["conn"].execute(
            f"PRAGMA table_info({ident(name, table, 'جدول')})")
        info = cur.fetchall()
        if not info:
            err(name, f"جدول نیست: {table}")
        return info

    def translate(sql):
        m = _FETCH_NEXT.match(sql.strip())
        if not m:
            return sql, False
        return (f"{m.group(1)} LIMIT {m.group(3)} "
                f"OFFSET {m.group(2)}"), True

    # ---------- RowFilter conditions (D1) ----------
    def sql_literal(name, v):
        if v is None:
            return "NULL"
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, (int, float)):
            if isinstance(v, float) and math.isnan(v):
                return "NULL"
            if isinstance(v, float) and math.isinf(v):
                err(name, "مقدار RowFilter متناهی است")
            return repr(float(v))
        return "'" + str(v).replace("'", "''") + "'"

    def cond_value(name, v):
        """MATLAB value -> python value for a condition."""
        t = text_of(v)
        if t is not None:
            return t
        if isinstance(v, StringArray):
            flat = [x for row in v.data for x in row]
            if len(flat) != 1:
                err(name, "مقدار RowFilter اسکالر است")
            return flat[0]  # may be None = missing
        if isinstance(v, DateTimeArray):
            flat = [x for row in v.data for x in row]
            if len(flat) != 1:
                err(name, "مقدار RowFilter اسکالر است")
            return from_datenum(float(flat[0])).isoformat(
                sep=" ")
        if hasattr(v, "cats") and hasattr(v, "data"):
            flat = [x for row in v.data for x in row]
            if len(flat) != 1:
                err(name, "مقدار RowFilter اسکالر است")
            return flat[0]
        a = np.asarray(as_array(v))
        if a.size != 1:
            err(name, "مقدار RowFilter اسکالر است")
        x = a.ravel()[0]
        if a.dtype == bool:
            return bool(x)
        return float(x)

    def make_cond(col, op, value, fragment, varnames):
        return struct({
            "TarazRF": "cond", "Column": col or "",
            "Operator": op, "Value": value,
            "SQL": fragment,
            "VariableNames": cell_of_strs(varnames)})

    def comparison(name, col, op, raw_value):
        sql_op = {"==": "=", "~=": "<>", "=": "=",
                  "<>": "<>", "!=": "<>", "<": "<",
                  "<=": "<=", ">": ">", ">=": ">="}.get(op)
        if sql_op is None:
            err(name, f"عملگر RowFilter نامعتبر: {op}")
        # column vs column
        if isinstance(raw_value, StructArray) \
                and raw_value.shape == (1, 1) \
                and raw_value.data[0][0].get("TarazRF") \
                == "col":
            other = raw_value.data[0][0]["Column"]
            frag = (f"{ident(name, col, 'ستون')} {sql_op} "
                    f"{ident(name, other, 'ستون')}")
            return make_cond(col, sql_op, raw_value, frag,
                             [col, other])
        v = cond_value(name, raw_value)
        if v is None:
            if sql_op == "=":
                frag = f"{ident(name, col, 'ستون')} IS NULL"
            elif sql_op == "<>":
                frag = (f"{ident(name, col, 'ستون')} "
                        f"IS NOT NULL")
            else:
                err(name, "مقایسه با missing فقط == و ~= است")
            return make_cond(col, sql_op, raw_value, frag,
                             [col])
        frag = (f"{ident(name, col, 'ستون')} {sql_op} "
                f"{sql_literal(name, v)}")
        return make_cond(col, sql_op, raw_value, frag, [col])

    def rf_kind(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("TarazRF")
        return None

    def where_fragment(name, rf):
        if rf is None:
            return None
        if isinstance(rf, np.ndarray) and rf.size == 0:
            return None
        t = text_of(rf)
        if t is not None:
            return t
        d = fields_of(name, rf, "RowFilter")
        kind = d.get("TarazRF")
        if kind == "cond":
            return d["SQL"]
        if kind in ("filter", "col"):
            return None
        col = text_of(d.get("Column", "")) or ""
        op = (text_of(d.get("Operator", "")) or "").strip()
        if not col or not op:
            return None
        if op == "between":
            arr = np.asarray(as_array(d.get("Value")),
                             dtype=float).ravel()
            if arr.size != 2:
                err(name, "between دو مقدار می‌خواهد")
            return (f"{ident(name, col, 'ستون')} BETWEEN "
                    f"{sql_literal(name, float(arr[0]))} AND "
                    f"{sql_literal(name, float(arr[1]))}")
        return comparison(name, col, op,
                          d.get("Value")).data[0][0]["SQL"]

    def binop_hook(op, lv, rv):
        lk, rk = rf_kind(lv), rf_kind(rv)
        if lk == "cond" and rk == "cond" \
                and op in ("&", "|"):
            ld, rd = lv.data[0][0], rv.data[0][0]
            joiner = "AND" if op == "&" else "OR"
            frag = f"({ld['SQL']}) {joiner} ({rd['SQL']})"
            names = []
            for src in (ld, rd):
                for n in cellstr("rowfilter",
                                 src["VariableNames"]):
                    if n not in names:
                        names.append(n)
            return make_cond("", op, np.empty((0, 0)),
                             frag, names)
        if lk == "col" and op in ("==", "~=", "<", "<=",
                                  ">", ">="):
            return comparison("rowfilter",
                              lv.data[0][0]["Column"],
                              op, rv)
        if rk == "col" and op in ("==", "~=", "<", "<=",
                                  ">", ">="):
            flip = {"<": ">", "<=": ">=", ">": "<",
                    ">=": "<=", "==": "==", "~=": "~="}[op]
            return comparison("rowfilter",
                              rv.data[0][0]["Column"],
                              flip, lv)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, lv, rv)
        return None

    def unop_hook(op, raw):
        if op == "~" and rf_kind(raw) == "cond":
            d = raw.data[0][0]
            return make_cond(
                "", "~", np.empty((0, 0)),
                f"NOT ({d['SQL']})",
                cellstr("rowfilter", d["VariableNames"]))
        if PREV_UNOP is not None:
            return PREV_UNOP(op, raw)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook
    _mr._SYS_UNOP_HOOK = unop_hook

    def filter_object(cols):
        d = {"TarazRF": "filter",
             "VariableNames": cell_of_strs(cols),
             "Column": cols[0] if cols else "",
             "Operator": "", "Value": np.empty((0, 0))}
        for c in cols:
            if c not in _RESERVED and _IDENT.match(c):
                d[c] = struct({
                    "TarazRF": "col", "Column": c,
                    "VariableNames": cell_of_strs([c])})
        return struct(d)

    def b_rowfilter(it, a):
        name = "rowfilter"
        if len(a) == 1:
            return filter_object(cellstr(name, a[0], "ستون"))
        if len(a) == 3:
            col = text_arg(name, a[0], "ستون")
            op = text_arg(name, a[1], "عملگر")
            if op == "between":
                frag = where_fragment(name, struct({
                    "Column": col, "Operator": op,
                    "Value": a[2]}))
                return make_cond(col, op, a[2], frag, [col])
            return comparison(name, col, op, a[2])
        err(name, "rowfilter(cols) یا rowfilter(col,op,value)")

    # ---------- typed reading (D4/D7) ----------
    def decl_kind(decl):
        u = (decl or "").upper()
        if "CATEGORICAL" in u:
            return "categorical"
        if "DATETIME" in u or "TIMESTAMP" in u \
                or u.strip() == "DATE":
            return "datetime"
        if "BOOLEAN" in u or "BOOL" in u \
                or "LOGICAL" in u:
            return "logical"
        if any(k in u for k in
               ("TEXT", "CHAR", "CLOB", "STRING")):
            return "string"
        return None

    def parse_datetime(v):
        if v is None:
            return math.nan
        if isinstance(v, (int, float)):
            return float(v)
        s = str(v).strip()
        for fmt in (None,):
            try:
                return datenum_of(_dt.fromisoformat(s))
            except ValueError:
                pass
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d",
                    "%d-%b-%Y %H:%M:%S", "%d-%b-%Y"):
            try:
                return datenum_of(_dt.strptime(s, fmt))
            except ValueError:
                continue
        return math.nan

    def rows_to_typed(names, rows, decls=None,
                      var_types=None):
        names = sanitize(names)
        cols = []
        for j in range(len(names)):
            vals = [r[j] for r in rows]
            kind = None
            if var_types and j < len(var_types) \
                    and var_types[j] \
                    and var_types[j] != "auto":
                kind = var_types[j]
            if kind is None and decls \
                    and j < len(decls):
                kind = decl_kind(decls[j])
            if kind is None:
                kind = ("string" if any(
                    isinstance(v, str) for v in vals)
                    else "double")
            if kind == "string":
                cols.append(StringArray(
                    [[None if v is None else str(v)]
                     for v in vals]))
            elif kind == "datetime":
                cols.append(DateTimeArray(
                    [[parse_datetime(v)] for v in vals]))
            elif kind == "logical":
                cols.append(np.array(
                    [[bool(v)] for v in vals], dtype=bool)
                    .reshape(len(vals), 1))
            elif kind == "categorical":
                labels = [None if v is None else str(v)
                          for v in vals]
                cats = tuple(sorted(
                    {x for x in labels if x is not None}))
                cols.append(CategoricalArray(
                    [[x] for x in labels], cats=cats))
            elif kind in ("cell", "cellstr"):
                cols.append(CellArray(
                    [[("" if v is None else str(v))]
                     for v in vals]))
            else:  # double and numeric MATLAB types
                def num(v):
                    if v is None:
                        return math.nan
                    try:
                        return float(v)
                    except (TypeError, ValueError):
                        return math.nan
                cols.append(np.array(
                    [[num(v)] for v in vals], dtype=float)
                    .reshape(len(vals), 1))
        return TableArray(names, cols)

    def format_rows(name, names, rows, fmt, decls=None,
                    var_types=None):
        fmt = (fmt or "table").lower()
        if fmt == "table":
            return rows_to_typed(names, rows, decls,
                                 var_types)
        if fmt == "cellarray":
            return CellArray(
                [[(one(v) if isinstance(v, (int, float))
                   else ("" if v is None else str(v)))
                  for v in r] for r in rows])
        if fmt == "numeric":
            if any(isinstance(v, str) for r in rows
                   for v in r):
                err(name, "DataReturnFormat numeric با "
                          "ستون متنی نمی‌شود")
            return np.array(
                [[math.nan if v is None else float(v)
                  for v in r] for r in rows],
                dtype=float).reshape(len(rows), len(names))
        if fmt == "structure":
            sn = sanitize(names)
            d = {}
            for j, nm in enumerate(sn):
                vals = [r[j] for r in rows]
                if any(isinstance(v, str) for v in vals):
                    d[nm] = CellArray(
                        [[("" if v is None else str(v))]
                         for v in vals])
                else:
                    d[nm] = np.array(
                        [[math.nan if v is None
                          else float(v)] for v in vals])
            return struct(d)
        err(name, f"DataReturnFormat نامعتبر: {fmt}")

    def opts_fields(name, v):
        d = fields_of(name, v, "opts")
        if "SelectedVariableNames" not in d:
            err(name, "opts از databaseImportOptions است")
        return d

    def read_query(name, rec, d, base_sql, opts, nv,
                   decl_map=None):
        maxrows, fmt, rf = None, "table", None
        selected, distinct, var_types = None, False, None
        if opts is not None:
            selected = cellstr(
                name, opts["SelectedVariableNames"],
                "SelectedVariableNames")
            allnames = cellstr(name, opts["VariableNames"],
                               "VariableNames")
            if selected == allnames:
                selected = None
            ed = opts.get("ExcludeDuplicates", 0)
            distinct = bool(np.asarray(
                as_array(ed), dtype=float).ravel()[0]) \
                if text_of(ed) is None else \
                text_of(ed).lower() in ("true", "on")
            rf = opts.get("RowFilter")
            if "VariableTypes" in opts:
                vt = cellstr(name, opts["VariableTypes"],
                             "VariableTypes")
                if len(vt) == len(allnames):
                    keep = selected or allnames
                    var_types = [vt[allnames.index(c)]
                                 if c in allnames else None
                                 for c in keep]
        for k, v in nv.items():
            if k == "maxrows":
                maxrows = int(scalar(name, v, "MaxRows"))
            elif k == "datareturnformat":
                fmt = text_arg(name, v, "DataReturnFormat")
            elif k == "rowfilter":
                rf = v
            elif k == "selectedvariablenames":
                selected = cellstr(name, v,
                                   "SelectedVariableNames")
            elif k == "excludeduplicates":
                distinct = bool(scalar(
                    name, v, "ExcludeDuplicates"))
            elif k in ("catalog", "schema",
                       "variablenamingrule"):
                pass
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        base_sql, _ = translate(base_sql)
        sql, w = base_sql, where_fragment(name, rf)
        if selected or distinct or w:
            cols = (", ".join(ident(name, c, "ستون")
                              for c in selected)
                    if selected else "*")
            sql = (f"SELECT {'DISTINCT ' if distinct else ''}"
                   f"{cols} FROM ({base_sql})")
            if w:
                sql += f" WHERE {w}"
        if maxrows is not None:
            if maxrows < 0:
                err(name, "MaxRows نامنفی است")
            sql += f" LIMIT {maxrows}"
        cur = run_sql(name, rec, d, sql)
        names = [c[0] for c in cur.description or []]
        rows = cur.fetchall()
        decls = None
        if decl_map is not None:
            decls = [decl_map.get(n) for n in names]
        return format_rows(name, names, rows, fmt, decls,
                           var_types)

    def split_statements(sql):
        parts, buf, quote = [], [], None
        for ch in sql:
            if quote:
                buf.append(ch)
                if ch == quote:
                    quote = None
            elif ch in ("'", '"'):
                quote = ch
                buf.append(ch)
            elif ch == ";":
                s = "".join(buf).strip()
                if s:
                    parts.append(s)
                buf = []
            else:
                buf.append(ch)
        s = "".join(buf).strip()
        if s:
            parts.append(s)
        return parts

    # ---------- typed writing (D4/D8) ----------
    def extract_typed(name, data, colnames=None):
        """Table -> (names, kinds, rows of DB values)."""
        if not isinstance(data, TableArray):
            return None
        names, kinds, columns = [], [], []
        for nm, col in zip(data.names, data.cols):
            if isinstance(col, DateTimeArray):
                names.append(nm)
                kinds.append("datetime")
                columns.append([
                    None if (x is None or (isinstance(
                        x, float) and math.isnan(x)))
                    else from_datenum(float(x)).isoformat(
                        sep=" ")
                    for row in col.data for x in row[:1]])
            elif hasattr(col, "cats") \
                    and hasattr(col, "data"):
                names.append(nm)
                kinds.append("categorical")
                columns.append([row[0] if row else None
                                for row in col.data])
            elif isinstance(col, StringArray):
                names.append(nm)
                kinds.append("string")
                columns.append([row[0] if row else None
                                for row in col.data])
            elif isinstance(col, CellArray):
                vals = []
                for row in col.data:
                    v = row[0] if row else ""
                    t = text_of(v)
                    if t is not None:
                        vals.append(t)
                    elif isinstance(v, StringArray):
                        flat = [x for r in v.data
                                for x in r]
                        vals.append(flat[0] if flat
                                    else None)
                    else:
                        arr = np.asarray(as_array(v),
                                         dtype=float)
                        vals.append(
                            float(arr.ravel()[0])
                            if arr.size else None)
                names.append(nm)
                kinds.append("string" if any(
                    isinstance(x, str) for x in vals)
                    else "double")
                columns.append(vals)
            else:
                # as_array widens logical to double; keep
                # the bool dtype so kind stays logical
                arr = col if isinstance(col, np.ndarray) \
                    else np.asarray(as_array(col))
                if arr.ndim == 1:
                    arr = arr.reshape(-1, 1)
                for k in range(arr.shape[1]):
                    names.append(nm if arr.shape[1] == 1
                                 else f"{nm}_{k + 1}")
                    if arr.dtype == bool:
                        kinds.append("logical")
                        columns.append(
                            [int(bool(x))
                             for x in arr[:, k]])
                    else:
                        kinds.append("double")
                        columns.append(
                            [None if math.isnan(float(x))
                             else float(x)
                             for x in arr[:, k]])
        height = data.height
        rows = [[columns[j][i] for j in range(len(names))]
                for i in range(height)]
        return (colnames or names), kinds, rows

    _DECL = {"datetime": "DATETIME",
             "categorical": "TEXT_CATEGORICAL",
             "logical": "BOOLEAN", "string": "TEXT",
             "double": "REAL", "cell": "TEXT"}

    def own_insert(name, rec, d, table, names, kinds, rows,
                   create):
        if create:
            cols = ", ".join(
                f"{ident(name, n, 'ستون')} "
                f"{_DECL.get(k, 'REAL')}"
                for n, k in zip(names, kinds))
            run_sql(name, rec, d,
                    f"CREATE TABLE IF NOT EXISTS "
                    f"{ident(name, table, 'جدول')} ({cols})")
        else:
            table_info(name, rec, table)  # existing only
        if not rows:
            return
        sql = (f"INSERT INTO {ident(name, table, 'جدول')} "
               f"({', '.join(ident(name, n, 'ستون') for n in names)}) "
               f"VALUES ({', '.join('?' * len(names))})")
        maybe_begin(rec, d)
        try:
            rec["conn"].executemany(sql, rows)
        except sqlite3.Error as e:
            err(name, f"خطای SQL: {e}")

    def typed_needed(kinds):
        return any(k in ("datetime", "categorical",
                         "logical") for k in kinds)

    # ---------- overrides ----------
    def b_close(it, a):
        if len(a) == 1 and is_conn(a[0]):
            cid, rec, d = conn_rec("close", a[0]) \
                if CONNS.get(int(np.asarray(
                    as_array(a[0].data[0][0]
                             ["ConnectionId"]),
                    dtype=float).ravel()[0]),
                    {}).get("conn") is not None else \
                (None, None, None)
            if rec is not None:
                try:
                    rec["conn"].close()
                finally:
                    rec["conn"] = None
            return np.empty((0, 0))
        return call_orig("close", it, a)

    def b_execute(it, a):
        if len(a) >= 2 and text_of(a[1]) is not None:
            sql, changed = translate(text_of(a[1]))
            if changed:
                return call_orig(
                    "execute", it, [a[0], sql] + list(a[2:]))
        return call_orig("execute", it, a)

    def b_exec(it, a):
        name = "exec"
        if len(a) != 2:
            err(name, "exec(conn,sqlquery)")
        cid, rec, d = conn_rec(name, a[0])
        sql = text_arg(name, a[1], "sqlquery")
        cur = run_sql(name, rec, d, translate(sql)[0])
        if cur.description:
            names = [c[0] for c in cur.description]
            data = rows_to_typed(names, cur.fetchall())
        else:
            data = rows_to_typed([], [])
        return struct({"Data": data, "Message": "",
                       "SQLQuery": sql,
                       "ConnectionId": float(cid)})

    def b_fetch(it, a):
        name = "fetch"
        if len(a) >= 1 and isinstance(a[0], StructArray) \
                and a[0].shape == (1, 1) \
                and "SQLQuery" in a[0].data[0][0] \
                and "Data" in a[0].data[0][0]:
            return a[0].data[0][0]["Data"]
        if len(a) < 2:
            err(name, "fetch(conn,sqlquery)")
        cid, rec, d = conn_rec(name, a[0])
        sql = text_arg(name, a[1], "sqlquery")
        rest = list(a[2:])
        opts = None
        if rest and isinstance(rest[0], StructArray):
            opts = opts_fields(name, rest.pop(0))
        return read_query(name, rec, d, sql, opts,
                          nv_pairs(name, rest))

    def multi(name, rec, d, sql, fmt, store_errors):
        out = []
        for stmt in split_statements(sql):
            msg = ""
            try:
                cur = run_sql(name, rec, d,
                              translate(stmt)[0])
                if cur.description:
                    names = [c[0]
                             for c in cur.description]
                    data = format_rows(
                        name, names, cur.fetchall(), fmt)
                else:
                    data = format_rows(name, [], [], fmt)
            except EvalError as e:
                if not store_errors:
                    raise
                msg = str(e)
                data = format_rows(name, [], [], fmt)
            out.append({"Data": data, "Message": msg,
                        "SQLQuery": stmt})
        if not out:
            out = [{"Data": format_rows(name, [], [], fmt),
                    "Message": "", "SQLQuery": ""}]
        return out

    def b_fetchmulti(it, a):
        name = "fetchmulti"
        if len(a) < 2:
            err(name, "fetchmulti(conn,sqlquery)")
        cid, rec, d = conn_rec(name, a[0])
        sql = text_arg(name, a[1], "sqlquery")
        fmt = "table"
        for k, v in nv_pairs(name, a[2:]).items():
            if k == "datareturnformat":
                fmt = text_arg(name, v, "DataReturnFormat")
            elif k == "variablenamingrule":
                pass
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        out = []
        for cell in multi(name, rec, d, sql, fmt, False):
            data = cell["Data"]
            if isinstance(data, TableArray):
                meta = struct({
                    "VariableNames":
                        cell_of_strs(data.names),
                    "NumRows": float(data.height)})
            else:
                meta = struct({
                    "VariableNames": cell_of_strs([]),
                    "NumRows": 0.0})
            out.append({"Data": data, "Metadata": meta})
        return StructArray(["Data", "Metadata"], [out])

    def b_execute_script(it, a):
        name = "executeSQLScript"
        if len(a) < 2:
            err(name, "executeSQLScript(conn,scriptfile)")
        cid, rec, d = conn_rec(name, a[0])
        path = text_arg(name, a[1], "scriptfile")
        if not os.path.exists(path):
            err(name, f"فایل اسکریپت نیست: {path}")
        with open(path, encoding="utf-8") as f:
            sql = f.read()
        if len(sql) > 25000:
            err(name, "اسکریپت از 25000 نویسه بلندتر است")
        fmt, store = "table", False
        for k, v in nv_pairs(name, a[2:]).items():
            if k == "datareturnformat":
                fmt = text_arg(name, v, "DataReturnFormat")
            elif k == "errorhandling":
                store = text_arg(
                    name, v, "ErrorHandling").lower() \
                    == "store"
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        return StructArray(
            ["Data", "Message", "SQLQuery"],
            [multi(name, rec, d, sql, fmt, store)])

    def b_sqlread(it, a):
        name = "sqlread"
        if len(a) < 2:
            err(name, "sqlread(conn,tablename)")
        cid, rec, d = conn_rec(name, a[0])
        table = text_arg(name, a[1], "tablename")
        info = table_info(name, rec, table)
        decl_map = {r[1]: (r[2] or "") for r in info}
        rest = list(a[2:])
        opts = None
        if rest and isinstance(rest[0], StructArray):
            opts = opts_fields(name, rest.pop(0))
        base = f"SELECT * FROM {ident(name, table, 'جدول')}"
        return read_query(name, rec, d, base, opts,
                          nv_pairs(name, rest), decl_map)

    def b_sqlwrite(it, a):
        name = "sqlwrite"
        if len(a) < 3:
            err(name, "sqlwrite(conn,tablename,data)")
        nv = nv_pairs(name, a[3:])
        for k in nv:
            if k not in ("catalog", "schema", "columntype"):
                err(name, f"گزینهٔ ناشناخته: {k}")
        ext = extract_typed(name, a[2])
        if ext is None and "columntype" not in nv:
            return call_orig(name, it, a)
        cid, rec, d = conn_rec(name, a[0])
        table = text_arg(name, a[1], "tablename")
        if ext is None:
            err(name, "ColumnType با data جدولی است")
        names, kinds, rows = ext
        if "columntype" in nv:
            cts = cellstr(name, nv["columntype"],
                          "ColumnType")
            if len(cts) != len(names):
                err(name, "ColumnType هم‌درازای ستون‌هاست")
            kinds = []
            for j, ct in enumerate(cts):
                k = ct.strip().lower()
                kind = {"datetime": "datetime",
                        "categorical": "categorical",
                        "logical": "logical",
                        "boolean": "logical",
                        "string": "string",
                        "text": "string",
                        "double": "double"}.get(k)
                if kind is None:
                    kind = decl_kind(ct) or "double"
                kinds.append(kind)
                if kind == "datetime":
                    rows = [list(r) for r in rows]
                    for r in rows:
                        v = r[j]
                        if isinstance(v, (int, float)):
                            r[j] = from_datenum(
                                float(v)).isoformat(sep=" ")
        if not typed_needed(kinds) \
                and "columntype" not in nv:
            return call_orig(name, it, a)
        own_insert(name, rec, d, table, names, kinds,
                   rows, create=True)
        return a[0]

    def insert_like(name):
        def fn(it, a):
            if len(a) != 4:
                err(name, f"{name}(conn,tablename,"
                          "columnnames,data)")
            cid, rec, d = conn_rec(name, a[0])
            table = text_arg(name, a[1], "tablename")
            # D8: documented insert into an existing table
            table_info(name, rec, table)
            cols = cellstr(name, a[2], "columnnames")
            ext = extract_typed(name, a[3], cols)
            if ext is not None and typed_needed(ext[1]):
                names, kinds, rows = ext
                if rows and len(rows[0]) != len(cols):
                    err(name, "پهنای data با columnnames "
                              "نمی‌خواند")
                own_insert(name, rec, d, table, cols,
                           kinds, rows, create=False)
                return a[0]
            return call_orig(name, it, a)
        return fn

    def b_sqlupdate(it, a):
        name = "sqlupdate"
        if len(a) < 4:
            err(name, "sqlupdate(conn,tablename,data,filter)")
        for k in nv_pairs(name, a[4:]):
            if k not in ("catalog", "schema"):
                err(name, f"گزینهٔ ناشناخته: {k}")
        cid, rec, d = conn_rec(name, a[0])
        table = text_arg(name, a[1], "tablename")
        table_info(name, rec, table)
        ext = extract_typed(name, a[2])
        if ext is None:
            return call_orig(name, it, a[:4])
        names, kinds, rows = ext
        filt = a[3]
        if isinstance(filt, CellArray):
            # D8 documented: one filter per data row
            filters = [x for row in filt.data for x in row]
            if len(filters) != len(rows):
                err(name, "شمار فیلترها با ارتفاع data "
                          "نمی‌خواند")
            frags = [where_fragment(name, f)
                     for f in filters]
        else:
            if len(rows) > 1:
                err(name, "فیلتر یگانه با data چندردیفی "
                          "نمی‌شود؛ سلول فیلتر بده")
            frags = [where_fragment(name, filt)] * len(rows)
        if any(f is None for f in frags):
            err(name, "filter شرط RowFilter می‌خواهد")
        if not typed_needed(kinds) \
                and not isinstance(filt, CellArray) \
                and rf_kind(filt) != "cond":
            return call_orig(name, it, a[:4])
        sets = ", ".join(f"{ident(name, n, 'ستون')} = ?"
                         for n in names)
        for r, frag in zip(rows, frags):
            run_sql(name, rec, d,
                    f"UPDATE {ident(name, table, 'جدول')} "
                    f"SET {sets} WHERE {frag}", r)
        return a[0]

    def b_sqlfind(it, a):
        data = call_orig("sqlfind", it, a)
        if isinstance(data, TableArray):
            cols = []
            for col in data.cols:
                if isinstance(col, CellArray):
                    cols.append(StringArray(
                        [[row[0] if row else ""]
                         for row in col.data]))
                else:
                    cols.append(col)
            return TableArray(data.names, cols)
        return data

    def join_impl(name, outer):
        def fn(it, a):
            if len(a) < 3:
                err(name, f"{name}(conn,lefttable,"
                          "righttable)")
            cid, rec, d = conn_rec(name, a[0])
            left = text_arg(name, a[1], "lefttable")
            right = text_arg(name, a[2], "righttable")
            linfo = table_info(name, rec, left)
            rinfo = table_info(name, rec, right)
            lcols = [r[1] for r in linfo]
            rcols = [r[1] for r in rinfo]
            ldecl = {r[1]: (r[2] or "") for r in linfo}
            rdecl = {r[1]: (r[2] or "") for r in rinfo}
            keys = lkeys = rkeys = None
            maxrows, rf = None, None
            for k, v in nv_pairs(name, a[3:]).items():
                if k == "keys":
                    keys = cellstr(name, v, "Keys")
                elif k == "leftkeys":
                    lkeys = cellstr(name, v, "LeftKeys")
                elif k == "rightkeys":
                    rkeys = cellstr(name, v, "RightKeys")
                elif k == "maxrows":
                    maxrows = int(scalar(name, v, "MaxRows"))
                elif k == "rowfilter":
                    rf = v
                elif k in ("leftcatalog", "leftschema",
                           "rightcatalog", "rightschema",
                           "variablenamingrule"):
                    pass
                else:
                    err(name, f"گزینهٔ ناشناخته: {k}")
            if keys is not None:
                lkeys = rkeys = keys
            if lkeys is None:
                lkeys = [c for c in lcols if c in rcols]
                rkeys = list(lkeys)
            if not lkeys or len(lkeys) != len(rkeys):
                err(name, "کلید مشترک برای join نیست")
            rkeep = [c for c in rcols if c not in rkeys]
            sel = [f"l.{ident(name, c, 'ستون')}"
                   for c in lcols]
            sel += [f"r.{ident(name, c, 'ستون')}"
                    for c in rkeep]
            on = " AND ".join(
                f"l.{ident(name, lk, 'ستون')} = "
                f"r.{ident(name, rk, 'ستون')}"
                for lk, rk in zip(lkeys, rkeys))
            jt = "LEFT OUTER JOIN" if outer \
                else "INNER JOIN"
            sql = (f"SELECT {', '.join(sel)} FROM "
                   f"{ident(name, left, 'جدول')} l {jt} "
                   f"{ident(name, right, 'جدول')} r "
                   f"ON {on}")
            decl_map = dict(ldecl)
            for c in rkeep:
                decl_map.setdefault(c, rdecl.get(c, ""))
            nv = {}
            if maxrows is not None:
                nv["maxrows"] = one(maxrows)
            if rf is not None:
                nv["rowfilter"] = rf
            return read_query(name, rec, d, sql, None, nv,
                              decl_map)
        return fn

    def b_import_options(it, a):
        name = "databaseImportOptions"
        opts = call_orig(name, it, a)
        d = dict(opts.data[0][0])
        names = cellstr(name, d["VariableNames"],
                        "VariableNames")
        # documented opts.RowFilter.<col> pattern
        d["RowFilter"] = filter_object(names)
        source = text_of(d.get("Source", "")) or ""
        if _IDENT.match(source):
            cid, rec, cd = conn_rec(name, a[0])
            info = table_info(name, rec, source)
            decl = {r[1]: (r[2] or "") for r in info}
            d["VariableTypes"] = cell_of_strs([
                decl_kind(decl.get(n, "")) or "double"
                for n in names])
        else:
            d["VariableTypes"] = cell_of_strs(
                ["auto"] * len(names))
        return struct(d)

    def b_conn_options(it, a):
        name = "databaseConnectionOptions"
        if len(a) >= 1:
            iface = text_arg(name, a[0],
                             "interface").lower()
            if iface not in ("jdbc", "odbc", "sqlite"):
                err(name, "interface یکی از jdbc/odbc/"
                          "sqlite است")
        return call_orig(name, it, a)

    def b_test_connection(it, a):
        out = call_orig("testConnection", it, a)
        if bool(np.asarray(out).ravel()[0]):
            return out
        if a and isinstance(a[0], StructArray) \
                and a[0].shape == (1, 1):
            d = a[0].data[0][0]
            vendor = (text_of(d.get("Vendor", "")) or "")
            dbname = text_of(d.get("DatabaseName", "")) \
                or ""
            if vendor.strip().lower() == "sqlite" and (
                    dbname == ":memory:"
                    or os.path.exists(dbname)):
                try:
                    probe = sqlite3.connect(dbname)
                    probe.execute("SELECT 1")
                    probe.close()
                    return np.array([[True]])
                except sqlite3.Error:
                    pass
        return out

    def b_splitsqlquery(it, a):
        name = "splitsqlquery"
        if len(a) < 2:
            err(name, "splitsqlquery(conn,sqlquery)")
        cid, rec, d = conn_rec(name, a[0])
        sql = text_arg(name, a[1], "sqlquery").rstrip(";")
        size = 100000
        for k, v in nv_pairs(name, a[2:]).items():
            if k == "splitsize":
                size = int(scalar(name, v, "SplitSize"))
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        if size <= 0:
            err(name, "SplitSize مثبت است")
        cur = run_sql(name, rec, d,
                      f"SELECT COUNT(*) FROM ({sql})")
        total = cur.fetchone()[0]
        if total <= size:
            return StringArray([[sql]])
        # D5: documented OFFSET/FETCH NEXT paging syntax;
        # fetch/execute/exec translate it back for SQLite.
        return StringArray(
            [[f"SELECT * FROM ({sql}) OFFSET {off} ROWS "
              f"FETCH NEXT {size} ROWS ONLY"]
             for off in range(0, total, size)])

    override("rowfilter", b_rowfilter,
             "صورت عملگری rf.a>1 و ترکیب & و | و ~ افزوده شد")
    override("close", b_close,
             "close(conn) اتصال sqlite را واقعاً می‌بندد")
    override("execute", b_execute,
             "نحو OFFSET/FETCH NEXT برای SQLite ترجمه می‌شود")
    override("exec", b_exec,
             "ستون متنی string و NULL متنی missing است")
    override("fetch", b_fetch,
             "ستون متنی string، شرط مرکب RowFilter و ترجمهٔ "
             "FETCH NEXT")
    override("fetchmulti", b_fetchmulti,
             "ستون متنی string و NULL متنی missing است")
    override("executeSQLScript", b_execute_script,
             "ستون متنی string و NULL متنی missing است")
    override("sqlread", b_sqlread,
             "string و datetime و categorical و logical از "
             "نوع اعلامی ستون خوانده می‌شود")
    override("sqlwrite", b_sqlwrite,
             "datetime و categorical و logical و ColumnType "
             "رفت‌وبرگشت می‌شود")
    override("datainsert", insert_like("datainsert"),
             "جدول موجود واجب است؛ درج تایپ‌دار پشتیبانی "
             "می‌شود")
    override("fastinsert", insert_like("fastinsert"),
             "جدول موجود واجب است؛ درج تایپ‌دار پشتیبانی "
             "می‌شود")
    override("sqlupdate", b_sqlupdate,
             "سلول فیلتر جفت‌به‌جفت؛ فیلتر یگانه با دادهٔ "
             "چندردیفی خطاست")
    override("sqlfind", b_sqlfind,
             "ستون‌های متنی string است")
    override("sqlinnerjoin", join_impl("sqlinnerjoin",
                                       False),
             "خروجی تایپ‌دار و RowFilter مرکب اعمال می‌شود")
    override("sqlouterjoin", join_impl("sqlouterjoin",
                                       True),
             "خروجی تایپ‌دار و RowFilter مرکب اعمال می‌شود")
    override("databaseImportOptions", b_import_options,
             "opts.RowFilter عملگری و VariableTypes افزوده شد")
    override("databaseConnectionOptions", b_conn_options,
             "interface فقط jdbc/odbc/sqlite است")
    override("testConnection", b_test_connection,
             "Vendor=SQLite با موتور SQLite واقعاً آزموده "
             "می‌شود")
    override("splitsqlquery", b_splitsqlquery,
             "نحو مستند OFFSET/FETCH NEXT داده می‌شود")
    return S
