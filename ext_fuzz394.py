"""گام ۳۹۴ — نام‌های نبودهٔ خانوادهٔ سلول و ساختار (Lane 2).

شاهد (fuzz394_cellstruct.py، سه بذر 394394 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ سلول و ساختار در برابر معنای مستقل پایتون و
قرارداد مستند MathWorks؛ دو نام مستند غایب بود، celldisp و
cellplot، و هر دو همین‌جا ساخته شدند. نقص‌های هستهٔ مانده در
fuzz394-fa.md فهرست‌اند و این ماژول نام موجود را override نمی‌کند.

قرارداد celldisp(C) و celldisp(C,name): محتوای هر خانه با نشانی
C{i} (یا name{i}) نمایش داده می‌شود و خانهٔ سلولی تو در تو با
نشانی زنجیره‌ای می‌آید؛ خروجی ندارد. قرارداد cellplot(C): ساختار
سلول‌آرایه را گرافیکی نشان می‌دهد؛ در محیط بی‌نمایش تراز ورودی
را وریفای می‌کند و چیزی برنمی‌گرداند. ورودی غیرسلولی در هر دو
خطای EvalError است.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    empty_array = H["empty_array"]
    text_of = H["text_of"]

    def fmt_scalar(v):
        if isinstance(v, bool) or (isinstance(v, np.generic)
                                   and v.dtype == bool):
            return "true" if v else "false"
        if isinstance(v, complex) or np.iscomplexobj(v):
            v = complex(v)
            return f"{fmt_scalar(v.real)}{v.imag:+g}i"
        v = float(v)
        if v != v:
            return "NaN"
        if v in (float("inf"), float("-inf")):
            return "Inf" if v > 0 else "-Inf"
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return f"{v:g}"

    def fmt_value(v):
        """خط‌های نمایش یک مقدار، به سبک disp متلب."""
        if isinstance(v, str):
            return [f"    '{v}'"]
        if isinstance(v, StringArray):
            return ["    " + "    ".join(f'"{x}"' for x in row)
                    for row in v.data] or ["    []"]
        if isinstance(v, StructArray):
            lines = [f"    {v.shape[0]}x{v.shape[1]} struct array "
                     "with fields:"]
            lines += [f"        {f}" for f in v.fields]
            return lines
        if isinstance(v, np.ndarray):
            if v.size == 0:
                return ["     []"]
            return ["     " + "   ".join(fmt_scalar(x) for x in row)
                    for row in np.atleast_2d(v)]
        return [f"     {v!r}"]

    def walk(it, cell, prefix, depth):
        if depth > 8:
            it.output.append(f"{prefix} = ...")
            return
        if cell._nd_shape is not None:
            items = list(cell._nd_flat)
            for i, v in enumerate(items, 1):
                emit(it, v, f"{prefix}{{{i}}}", depth)
            return
        for i, row in enumerate(cell.data, 1):
            for j, v in enumerate(row, 1):
                if len(cell.data) == 1 or len(row) == 1:
                    idx = (i - 1) * len(row) + j if len(cell.data) == 1 \
                        else i
                    emit(it, v, f"{prefix}{{{idx}}}", depth)
                else:
                    emit(it, v, f"{prefix}{{{i},{j}}}", depth)

    def emit(it, v, label, depth):
        if isinstance(v, CellArray):
            walk(it, v, label, depth + 1)
        else:
            it.output.append(f"{label} =")
            it.output.extend(fmt_value(v))

    def cell_arg(name, v):
        if not isinstance(v, CellArray):
            raise EvalError(f"{name}: سلول‌آرایه می‌خواهد")
        return v

    def celldisp(it, args):
        if len(args) not in (1, 2):
            raise EvalError("celldisp: celldisp(C) یا "
                            "celldisp(C,name) می‌خواهد")
        cell = cell_arg("celldisp", args[0])
        name = "ans"
        if len(args) == 2:
            name = text_of(args[1])
            if not name:
                raise EvalError("celldisp: نام باید رشته باشد")
        walk(it, cell, name, 0)
        return empty_array()

    def cellplot(it, args):
        if len(args) != 1:
            raise EvalError("cellplot: cellplot(C) یک ورودی می‌خواهد")
        cell_arg("cellplot", args[0])
        return empty_array()

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("celldisp", celldisp,
        "celldisp(C) — محتوای هر خانهٔ سلول‌آرایه را با نشانی "
        "C{i} نمایش می‌دهد؛ celldisp(C,name) نام را جای C "
        "می‌نشاند.\nمثال: celldisp({1,'ab'})",
        (-1, 0), "سلول و ساختار")
    add("cellplot", cellplot,
        "cellplot(C) — ساختار سلول‌آرایه را گرافیکی نشان "
        "می‌دهد؛ در محیط بی‌نمایش ورودی را وریفای می‌کند.\n"
        "مثال: cellplot({1,2})",
        (1, 0), "سلول و ساختار")
    return S
