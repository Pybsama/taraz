"""گام ۳۵۸ — نام‌های نبودهٔ خانوادهٔ جدول و رده‌ای (Lane 2).

شاهد (fuzz358_scratch.py، سه بذر 358358 و 2718 و 42): 21617 عنصر
در برابر حساب مستقل پایتون و قرارداد مستند MathWorks؛ پیش از این
ماژول 5342 ناهمخوانی، که بخش نام‌های نبوده‌اش همین چهار نام بود:
cell2table و table2cell و iscategory و isprotected. نقص‌های هستهٔ
مانده در fuzz358-fa.md فهرست‌اند و این ماژول نام موجود را override
نمی‌کند.

قراردادها: cell2table سلول m در n را جدول m در n می‌کند، هر ستون
سلول یک متغیر است؛ ستون همگن عددی double و منطقی logical و متنی
string و رده‌ای categorical و datetime و duration می‌شود و ستون
ناهمگن سلولی می‌ماند؛ گزینه‌های VariableNames و RowNames و
DimensionNames با نام‌های یکتا و ناتهی. table2cell جدول را سلول
m در n می‌کند (n شمار متغیرها، نام سطرها و زمان سطرها نمی‌آید) و
هر خانه مقدار سطر از متغیر است. iscategory(C,names) می‌گوید هر نام
ردهٔ C است یا نه. isprotected(C) برای categorical ترتیبی true است
(ترتیبی همیشه محافظت‌شده است) و برای غیرترتیبی false؛ گزینهٔ
'Protected' در ساخت هسته نادیده گرفته می‌شود و آن نقص هسته است
(D6 در کاتالوگ)، چون این ماژول categorical موجود را override
نمی‌کند. نام پیش‌فرض متغیرهای cell2table در متلب از نام آرایهٔ
ورودی می‌آید (C1 و C2) و چون ماژول نام ورودی را نمی‌بیند Var1 و
Var2 می‌گذارد؛ ماندهٔ صادقانه در کاتالوگ ثبت است.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    CategoricalArray = H["CategoricalArray"]
    DateTimeArray = H["DateTimeArray"]
    DurationArray = H["DurationArray"]
    name_value = H["name_value"]

    def err(msg):
        raise EvalError(msg)

    def text_list(name, v, what):
        """Name list from char / string scalar / cellstr / string
        array, as (shape, flat column-major list)."""
        t = H["text_of"](v)
        if t is not None:
            return (1, 1), [t]
        if isinstance(v, StringArray):
            return v.shape, v.flat_column_major()
        if isinstance(v, CellArray) and all(
                H["text_of"](x) is not None
                for x in v.flat_column_major()):
            return v.shape, [H["text_of"](x)
                             for x in v.flat_column_major()]
        err(f"{name}: {what} رشته یا سلول رشته‌ها یا آرایهٔ رشته است")

    def check_names(name, names, count, what):
        if len(names) != count:
            err(f"{name}: {what} باید {count} نام داشته باشد، "
                f"{len(names)} داده شد")
        if any(not isinstance(n, str) or n == "" for n in names):
            err(f"{name}: {what} نام‌های ناتهی می‌خواهد")
        if len(set(names)) != len(names):
            err(f"{name}: {what} باید یکتا باشد")
        return list(names)

    # ----------------------------------------------------- cell2table
    def column_of(cells):
        """One table variable from a column of cell contents."""
        def is_scalar_num(x):
            return type(x) is np.ndarray and x.size == 1 \
                and x.dtype != bool
        def is_scalar_log(x):
            return type(x) is np.ndarray and x.size == 1 \
                and x.dtype == bool
        if cells and all(is_scalar_num(x) for x in cells):
            return np.array([[float(np.asarray(x).ravel()[0])]
                             for x in cells], dtype=float)
        if cells and all(is_scalar_log(x) for x in cells):
            return np.array([[bool(np.asarray(x).ravel()[0])]
                             for x in cells], dtype=bool)
        if cells and all(H["text_of"](x) is not None
                         or (isinstance(x, StringArray)
                             and x.size == 1) for x in cells):
            return StringArray([[H["text_of"](x)] for x in cells])
        if cells and all(isinstance(x, CategoricalArray)
                         and x.size == 1 for x in cells) and \
                all(x.cats == cells[0].cats
                    and x.ordinal == cells[0].ordinal
                    for x in cells):
            return CategoricalArray(
                [[x.data[0][0]] for x in cells],
                cats=cells[0].cats, ordinal=cells[0].ordinal)
        if cells and all(isinstance(x, DateTimeArray)
                         and x.size == 1 for x in cells):
            return DateTimeArray([[x.data[0][0]] for x in cells])
        if cells and all(isinstance(x, DurationArray)
                         and x.size == 1 for x in cells):
            return DurationArray([[x.data[0][0]] for x in cells])
        if cells and all(type(x) is np.ndarray and x.ndim == 2
                         and x.shape[0] == 1 and x.dtype != bool
                         for x in cells) and \
                len({x.shape[1] for x in cells}) == 1:
            return np.vstack([np.asarray(x, dtype=float)
                              for x in cells])
        return CellArray([[x] for x in cells])

    def cell2table(it, a):
        if not a:
            err("cell2table: T = cell2table(C)")
        c = a[0]
        if not isinstance(c, CellArray):
            err("cell2table: ورودی آرایهٔ سلولی دوبعدی است: "
                "T = cell2table(C)")
        opts = name_value("cell2table", list(a[1:]),
                          ["VariableNames", "RowNames",
                           "DimensionNames"])
        m, n = c.shape
        if "VariableNames" in opts:
            _, names = text_list("cell2table",
                                 opts["VariableNames"],
                                 "VariableNames")
            names = check_names("cell2table", names, n,
                                "VariableNames")
        else:
            names = [f"Var{i + 1}" for i in range(n)]
        rownames = None
        if "RowNames" in opts:
            _, rn = text_list("cell2table", opts["RowNames"],
                              "RowNames")
            rownames = check_names("cell2table", rn, m, "RowNames")
        if "DimensionNames" in opts:
            _, dn = text_list("cell2table", opts["DimensionNames"],
                              "DimensionNames")
            check_names("cell2table", dn, 2, "DimensionNames")
        cols = [column_of([c.data[i][j] for i in range(m)])
                for j in range(n)]
        return TableArray(names, cols, rownames)

    # ----------------------------------------------------- table2cell
    def cell_of(col, i):
        """Row i of one table variable as a cell content."""
        if type(col) is np.ndarray:
            row = col[i:i + 1, :]
            if row.shape[1] == 1:
                return row.copy()
            return row.copy()
        if isinstance(col, CellArray):
            if col.shape[1] == 1:
                return col.data[i][0]
            return CellArray([list(col.data[i])])
        if isinstance(col, CategoricalArray):
            return CategoricalArray([list(col.data[i])],
                                    cats=col.cats,
                                    ordinal=col.ordinal)
        if isinstance(col, StringArray):
            return StringArray([list(col.data[i])])
        if isinstance(col, DateTimeArray):
            return DateTimeArray([list(col.data[i])])
        if isinstance(col, DurationArray):
            return DurationArray([list(col.data[i])])
        # struct / other grid variables: slice one row if possible
        data = getattr(col, "data", None)
        if data is not None:
            try:
                return type(col)(col.fields, [list(data[i])])
            except Exception:
                pass
        err("table2cell: این نوع متغیر پشتیبانی نمی‌شود")

    def table2cell(it, a):
        if len(a) != 1:
            err("table2cell: C = table2cell(T)")
        t = a[0]
        if not isinstance(t, TableArray):
            err("table2cell: ورودی جدول یا timetable است: "
                "C = table2cell(T)")
        rows = [[cell_of(col, i) for col in t.cols]
                for i in range(t.height)]
        return CellArray(rows, ncols=t.width)

    # ----------------------------------------------------- iscategory
    def iscategory(it, a):
        if len(a) != 2:
            err("iscategory: tf = iscategory(C,names)")
        c = a[0]
        if not isinstance(c, CategoricalArray):
            err("iscategory: ورودی نخست categorical است")
        shape, names = text_list("iscategory", a[1], "names")
        if any(n is None for n in names):
            err("iscategory: names نام گمشده نمی‌گیرد")
        cats = set(c.cats)
        flat = [n in cats for n in names]
        out = np.empty(shape, dtype=bool)
        for idx, v in enumerate(flat):
            out[np.unravel_index(idx, shape, order="F")] = v
        return out

    # ---------------------------------------------------- isprotected
    def isprotected(it, a):
        if len(a) != 1:
            err("isprotected: tf = isprotected(C)")
        c = a[0]
        if not isinstance(c, CategoricalArray):
            err("isprotected: ورودی categorical است")
        # ordinal categoricals are always protected; the core
        # constructor ignores 'Protected',true (catalogue D6), so a
        # non-ordinal array here is never protected.
        return np.array([[bool(c.ordinal)]])

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("cell2table", cell2table,
        "T = cell2table(C) یا cell2table(C,'VariableNames',names) "
        "— سلول m در n به جدول m در n بدل می‌شود و هر ستون سلول "
        "یک متغیر است؛ ستون همگن عددی double و متنی string و "
        "منطقی logical می‌شود و ستون ناهمگن سلولی می‌ماند. "
        "گزینه‌های 'RowNames' و 'DimensionNames' هم هست.\n"
        "مثال: T = cell2table({1,'a';2,'b'},'VariableNames',"
        "{'A','C'})", (-1, 1), "جدول")
    add("table2cell", table2cell,
        "C = table2cell(T) — جدول یا timetable T به سلول m در n "
        "بدل می‌شود (n شمار متغیرها)؛ نام سطرها و زمان سطرها در "
        "خروجی نمی‌آید و هر خانه مقدار آن سطر از متغیر است.\n"
        "مثال: C = table2cell(table([1;2],{'a';'b'}))",
        (-1, 1), "جدول")
    add("iscategory", iscategory,
        "tf = iscategory(C,names) — برای هر نام در names می‌گوید "
        "ردهٔ categorical C هست یا نه؛ names رشته یا سلول رشته‌ها "
        "یا آرایهٔ رشته است و شکل خروجی شکل names است.\n"
        "مثال: tf = iscategory(categorical({'a';'b'}),{'a','z'})",
        (-1, 1), "رده‌ای categorical")
    add("isprotected", isprotected,
        "tf = isprotected(C) — آیا رده‌های categorical C "
        "محافظت‌شده است؛ categorical ترتیبی همیشه محافظت‌شده است "
        "و ردهٔ تازه به آن افزوده نمی‌شود مگر با addcats.\n"
        "مثال: tf = isprotected(categorical({'a';'b'},"
        "'Ordinal',true))", (-1, 1), "رده‌ای categorical")
    return S
