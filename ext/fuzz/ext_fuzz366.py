"""گام ۳۶۶ — نام‌های نبودهٔ خانوادهٔ رشته و متن (Lane 2).

شاهد (fuzz366_scratch.py، سه بذر 366366 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ رشته/متن در برابر معنای Python str/re و
قرارداد مستند MathWorks؛ سه نام مستند غایب همین‌جا ساخته شدند:
strvcat و formattedDisplayText و evalc. نقص‌های هستهٔ مانده در
fuzz366-fa.md فهرست‌اند و این ماژول نام موجود را override
نمی‌کند (ثبت ext_fuzz اجازهٔ override ندارد).

ماندهٔ صادقانه: تراز ماتریس کاراکتر چندسطر ندارد، پس strvcat
سطرهای پدشده را با نویسهٔ خط تازه به هم می‌چسباند و یک بردار
کاراکتر می‌دهد، نه ماتریس کاراکتر مستند؛ این انحراف در کاتالوگ
سنجاق است. formattedDisplayText و evalc خروجی disp همین سامانه
را می‌گیرند، پس فاصله‌گذاری و قالب عددی‌شان قالب disp تراز است،
نه قالب پنجرهٔ فرمان متلب.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]

    def err(msg):
        raise EvalError(msg)

    def rows_of(v):
        t = text_of(v)
        if t is not None:
            return [t] if t != "" else []
        if isinstance(v, StringArray):
            return [x for row in v.data for x in row
                    if x not in (None, "")]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for x in row:
                    out += rows_of(x)
            return out
        if isinstance(v, np.ndarray) and v.ndim == 2:
            return ["".join(chr(int(c)) for c in row)
                    for row in v if len(row)]
        err("strvcat: ورودی متن، سلول رشته‌ها یا کد عددی است")

    def strvcat(it, args):
        if not args:
            err("strvcat: دست‌کم یک ورودی می‌خواهد")
        rows = []
        for a in args:
            rows += rows_of(a)
        if not rows:
            return ""
        w = max(len(r) for r in rows)
        return "\n".join(r.ljust(w) for r in rows)

    def formatted_display_text(it, args):
        if not args:
            err("formattedDisplayText: یک ورودی می‌خواهد")
        rest = args[1:]
        if len(rest) % 2:
            err("formattedDisplayText: گزینه‌ها جفت نام و مقدارند")
        opts = {}
        for i in range(0, len(rest), 2):
            name = text_of(rest[i])
            if name not in ("NumericFormat", "LineSpacing",
                            "SuppressMarkup",
                            "UseTrueFalseForLogical"):
                err("formattedDisplayText: گزینهٔ ناشناخته %r" % name)
            opts[name] = rest[i + 1]
        v = args[0]
        tf = opts.get("UseTrueFalseForLogical")
        if tf is not None and isinstance(v, np.ndarray) \
                and v.dtype == bool and bool(np.asarray(tf).ravel()[0]):
            text = "\n".join(
                "  ".join("true" if x else "false" for x in row)
                for row in np.atleast_2d(v))
            return StringArray([[text]])
        import mr
        return StringArray([[mr.format_value(v)]])

    def evalc(it, args):
        if len(args) != 1 or text_of(args[0]) is None:
            err("evalc: evalc('expression')")
        import mr
        stmts = mr.parse_source(text_of(args[0]))
        before = len(it.output)
        result = None
        if len(stmts) == 1 and stmts[0][0] == "expr":
            result = it.eval(stmts[0][1])
            if len(it.output) == before and result is not None:
                it.output.append(mr.format_value(result))
        else:
            try:
                it._exec_body(stmts)
            except mr.ReturnSignal:
                pass
        captured = "\n".join(it.output[before:])
        del it.output[before:]
        if captured:
            captured += "\n"
        return multi_out(it, [captured, result])

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("strvcat", strvcat,
        "strvcat(t1,t2,...) — رشته‌ها سطرهای یک ماتریس کاراکتر "
        "می‌شوند و با فاصله پد می‌خورند؛ ورودی تهی نادیده گرفته "
        "می‌شود. تراز ماتریس کاراکتر چندسطر ندارد، پس سطرهای "
        "پدشده با خط تازه به هم چسبیده برمی‌گردند.\n"
        "مثال: strvcat('ab','c')",
        (-1, 1), "رشته و چاپ")
    add("formattedDisplayText", formatted_display_text,
        "formattedDisplayText(X) — خروجی disp(X) را به‌صورت رشتهٔ "
        "اسکالر برمی‌گرداند؛ گزینه‌های NumericFormat و LineSpacing "
        "و SuppressMarkup و UseTrueFalseForLogical پذیرفته‌اند.\n"
        "مثال: formattedDisplayText(3.14)",
        (-1, 1), "رشته و چاپ")
    add("evalc", evalc,
        "evalc('expression') — عبارت را اجرا و خروجی پنجرهٔ فرمان "
        "را به‌صورت بردار کاراکتر می‌گیرد؛ "
        "[results,output]=evalc(...) مقدار عبارت را هم می‌دهد.\n"
        "مثال: evalc('disp(42)')",
        (1, -1), "رشته و چاپ")
    return S
