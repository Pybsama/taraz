"""گام ۷۸۲ — هستهٔ MATLAB Report Generator (لاین ۲).

خانواده پیش‌تر فقط نامزد ردشده بود (گام‌های ۷۳۴ و
۷۴۶ و ۷۵۴ و ۷۶۶ و ۷۷۸: API اصلی نقطه‌دار است و نام
سادهٔ مستند غایبش هفت شمرده شد) و هرگز فاز نشده بود.
این گام همان هفت نام سادهٔ مستند و غایب را می‌سازد:
report و setedit و rptview و pptview و rptconvert و
docview و rpt2api. غیبت هر هفت پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۶۳۰۱ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ
این فایل دقیقاً ۷ است). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: report بی آرگومان Report
Explorer را می‌گشاید و با فایل setup (.rpt) از آن
گزارش می‌سازد؛ setedit فایل setup را در Report
Explorer می‌گشاید؛ rptview گزارش را بر پایهٔ پسوند
یا قالب (html و html-file و docx و pdf) در نمایشگر
مناسب نشان می‌دهد و docx با قالب pdf به PDF بدل
می‌شود؛ pptview ارائهٔ PowerPoint را می‌گشاید یا به
PDF بدل می‌کند؛ rptconvert فایل DocBook XML را به
قالب خواسته (پیش‌فرض HTML) با قالب یا stylesheet
بدل می‌کند و حالت‌های فهرستی ‎-domformatlist و
‎-templatelist و ‎-formatlist و ‎-stylesheetlist
دارد؛ docview سند Word را می‌گشاید و عملیات
updatefields و updatedocxfields و convertdocxtopdf
و showdocxaspdf و unlinkdocxsubdoc و printdoc و
savedoc و closedoc و closeapp را انجام می‌دهد و
[status, message] برمی‌گرداند؛ rpt2api فایل setup
را به برنامهٔ MATLAB با همان نام و پسوند .m بدل
می‌کند و گزینه‌های OpenScript و ClearWorkspace
دارد. نامزدهای نقطه‌دار صادقانه رد و در D8 ثبت
شدند و هیچ‌یک شبیه‌سازی نشد: mlreportgen.report.*
(Report و Chapter و TitlePage و TableOfContents و
Section و Figure و BaseTable) و mlreportgen.dom.*
(Document و Paragraph و Text و Heading و Table و
Image) و mlreportgen.ppt.* (Presentation و Slide) و
mlreportgen.finder.* و mlreportgen.utils.* و
rptgen.loadRpt و rptgen.cfr_* و هر matlab.* مرتبط.
موتور واقعی نیست: هیچ فایلی خوانده یا نوشته
نمی‌شود، هیچ گزارشی ساخته و هیچ سندی گشوده یا بدل
نمی‌شود و Generated و Viewed و Converted و Opened
و Status همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
تحلیلی درحافظه است (تجزیهٔ مسیر و پسوند و قالب و
نمایشگر و حالت و عملیات و گزینه‌ها، با Simulated
یک). این مرز در D1 تا D8 ثبت است. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "ReportGenerator"

    EXT_CODE = {"html": 1, "htm": 1, "htmx": 6, "zip": 7,
                "docx": 3, "doc": 10, "rtf": 11, "pdf": 4,
                "pptx": 5, "ppt": 12, "rpt": 8, "xml": 9,
                "m": 13}
    FMT_CODE = {"html": 1, "html-file": 2, "docx": 3,
                "pdf": 4, "pptx": 5}
    VIEWER = {1: 1, 2: 1, 6: 1, 7: 1, 3: 2, 10: 2,
              11: 2, 4: 3, 5: 4, 12: 4}
    LIST_MODES = {"-domformatlist": 2, "-templatelist": 3,
                  "-formatlist": 4, "-stylesheetlist": 5}
    DOC_OPS = {"updatefields", "updatedocxfields",
               "convertdocxtopdf", "showdocxaspdf",
               "unlinkdocxsubdoc", "printdoc", "savedoc",
               "closedoc", "closeapp"}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def text(name, v, what="مسیر"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def parts(path):
        """(base, ext_without_dot, path_depth)."""
        depth = path.count("/") + path.count("\\")
        leaf = path.replace("\\", "/").rsplit("/", 1)[-1]
        if "." in leaf[1:]:
            base, ext = leaf.rsplit(".", 1)
        else:
            base, ext = leaf, ""
        return base, ext.lower(), depth

    def checksum(path):
        return sum(ord(c) for c in path)

    def flag(name, v):
        try:
            x = float(np.asarray(as_array(v),
                                 dtype=float).ravel()[0])
        except Exception:
            err(name, "مقدار منطقی لازم است")
        if x not in (0.0, 1.0):
            err(name, "مقدار منطقی ۰ یا ۱ است")
        return int(x)

    # ---------- Report Explorer setup files ----------
    def report(it, a):
        if len(a) > 1:
            err("report", "حداکثر یک فایل setup")
        setup = text("report", a[0], "setup") if a else ""
        base, ext, depth = parts(setup) if setup \
            else ("", "", 0)
        return struct({
            "Type": "report", "Setup": setup,
            "NumArgs": sc(len(a)),
            "SetupLength": sc(len(setup)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "HasRpt": sc(ext == "rpt"),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(setup)),
            "Explorer": sc(not a),
            "Generated": sc(0), "Simulated": sc(1)})

    def setedit(it, a):
        if len(a) != 1:
            err("setedit", "یک فایل setup لازم است")
        setup = text("setedit", a[0], "setup")
        base, ext, depth = parts(setup)
        return struct({
            "Type": "setedit", "Setup": setup,
            "SetupLength": sc(len(setup)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "HasRpt": sc(ext == "rpt"),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(setup)),
            "Explorer": sc(1), "Opened": sc(0),
            "Simulated": sc(1)})

    # ---------- viewers (nothing is displayed) ----------
    def rptview(it, a):
        if len(a) not in (1, 2):
            err("rptview", "مسیر و قالب اختیاری لازم است")
        path = text("rptview", a[0])
        base, ext, depth = parts(path)
        ext_code = EXT_CODE.get(ext, 0)
        if len(a) == 2:
            fmt = text("rptview", a[1], "format").lower()
            if fmt not in FMT_CODE:
                err("rptview",
                    f"قالب ناشناخته: {fmt} (html و "
                    "html-file و docx و pdf و pptx)")
            fmt_code = FMT_CODE[fmt]
        else:
            fmt_code = ext_code
        return struct({
            "Type": "rptview", "Path": path,
            "PathLength": sc(len(path)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "ExtCode": sc(ext_code),
            "FormatCode": sc(fmt_code),
            "ViewerCode": sc(VIEWER.get(fmt_code, 0)),
            "Convert": sc(ext == "docx"
                          and fmt_code == FMT_CODE["pdf"]),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(path)),
            "Viewed": sc(0), "Simulated": sc(1)})

    def pptview(it, a):
        if len(a) != 1:
            err("pptview", "یک مسیر ارائه لازم است")
        path = text("pptview", a[0])
        base, ext, depth = parts(path)
        return struct({
            "Type": "pptview", "Path": path,
            "PathLength": sc(len(path)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "ExtCode": sc(EXT_CODE.get(ext, 0)),
            "IsPptx": sc(ext == "pptx"),
            "IsPpt": sc(ext == "ppt"),
            "ViewerCode": sc(4),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(path)),
            "Viewed": sc(0), "Simulated": sc(1)})

    # ---------- conversion (nothing is converted) ----------
    def rptconvert(it, a):
        if len(a) > 4:
            err("rptconvert", "ورودی اضافه")
        if not a:
            mode, src, fmt, tmpl = 1, "", "", ""
        else:
            first = text("rptconvert", a[0], "source")
            if first in LIST_MODES:
                if len(a) > 2:
                    err("rptconvert",
                        "حالت فهرستی حداکثر یک قالب می‌گیرد")
                mode, src = LIST_MODES[first], first
                fmt = text("rptconvert", a[1], "format") \
                    if len(a) == 2 else ""
                tmpl = ""
            elif first.startswith("-"):
                err("rptconvert",
                    f"حالت ناشناخته: {first}")
            else:
                mode, src = 0, first
                fmt = text("rptconvert", a[1], "format") \
                    if len(a) >= 2 else "html"
                tmpl = text("rptconvert", a[2],
                            "template") if len(a) >= 3 else ""
                if len(a) == 4:
                    text("rptconvert", a[3], "options")
        base, ext, depth = parts(src) if mode == 0 \
            else ("", "", 0)
        return struct({
            "Type": "rptconvert", "Source": src,
            "NumArgs": sc(len(a)),
            "SrcLength": sc(len(src)),
            "FormatCode": sc(FMT_CODE.get(fmt.lower(), 0)),
            "FormatLength": sc(len(fmt)),
            "TemplateLength": sc(len(tmpl)),
            "ModeCode": sc(mode),
            "IsList": sc(mode >= 2),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(src)),
            "Converted": sc(0), "Simulated": sc(1)})

    def docview(it, a):
        if not a:
            err("docview", "نام فایل لازم است")
        path = text("docview", a[0], "filename")
        ops = [text("docview", v, "operation").lower()
               for v in a[1:]]
        for op in ops:
            if op not in DOC_OPS:
                err("docview", f"عملیات ناشناخته: {op}")
        base, ext, depth = parts(path)
        return struct({
            "Type": "docview", "Path": path,
            "PathLength": sc(len(path)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "ExtCode": sc(EXT_CODE.get(ext, 0)),
            "NumOps": sc(len(ops)),
            "OpsLength": sc(sum(len(o) for o in ops)),
            "HasConvert": sc("convertdocxtopdf" in ops
                             or "showdocxaspdf" in ops),
            "HasClose": sc("closedoc" in ops
                           or "closeapp" in ops),
            "Checksum": sc(checksum(path)),
            "Status": sc(0), "Simulated": sc(1)})

    def rpt2api(it, a):
        if not a:
            err("rpt2api", "مسیر فایل setup لازم است")
        src = text("rpt2api", a[0], "rptPath")
        base, ext, depth = parts(src)
        rest = list(a[1:])
        target = base + ".m"
        if rest and text_of(rest[0]) not in (
                "OpenScript", "ClearWorkspace"):
            target = text("rpt2api", rest[0], "mPath")
            rest = rest[1:]
        if len(rest) % 2:
            err("rpt2api", "گزینه‌ها جفت نام و مقدارند")
        open_script = clear_ws = 0
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key == "OpenScript":
                open_script = flag("rpt2api", rest[i + 1])
            elif key == "ClearWorkspace":
                clear_ws = flag("rpt2api", rest[i + 1])
            else:
                err("rpt2api", f"گزینهٔ ناشناخته: {key}")
        tbase, text_ext, _ = parts(target)
        return struct({
            "Type": "rpt2api", "Source": src,
            "Target": target,
            "SrcLength": sc(len(src)),
            "TargetLength": sc(len(target)),
            "HasRpt": sc(ext == "rpt"),
            "TargetIsM": sc(text_ext == "m"),
            "OpenScript": sc(open_script),
            "ClearWorkspace": sc(clear_ws),
            "NumOptions": sc(len(rest) // 2),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(src)),
            "Converted": sc(0), "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["report"] = reg(
        "report", report,
        "ساختار تحلیلی گزارش از فایل setup؛ گزارشی ساخته "
        "نمی‌شود و Generated صفر است.",
        "h=report('demo782.rpt'); s=h.SetupLength;",
        (-1, 1))
    FNS["setedit"] = reg(
        "setedit", setedit,
        "ساختار تحلیلی گشودن setup در Report Explorer؛ "
        "چیزی گشوده نمی‌شود.",
        "h=setedit('demo782.rpt'); s=h.HasRpt;", (1, 1))
    FNS["rptview"] = reg(
        "rptview", rptview,
        "نمایشگر تحلیلی گزارش بر پایهٔ پسوند یا قالب؛ "
        "چیزی نمایش داده نمی‌شود.",
        "h=rptview('demo782.docx','pdf'); s=h.Convert;",
        (-1, 1))
    FNS["pptview"] = reg(
        "pptview", pptview,
        "نمایشگر تحلیلی ارائهٔ PowerPoint؛ چیزی گشوده "
        "نمی‌شود.",
        "h=pptview('demo782.pptx'); s=h.IsPptx;", (1, 1))
    FNS["rptconvert"] = reg(
        "rptconvert", rptconvert,
        "تبدیل تحلیلی DocBook XML و حالت‌های فهرستی؛ "
        "چیزی بدل نمی‌شود.",
        "h=rptconvert('demo782.xml','pdf');"
        " s=h.FormatCode;", (-1, 1))
    FNS["docview"] = reg(
        "docview", docview,
        "عملیات تحلیلی سند Word؛ Status صفر است و "
        "عملیاتی انجام نمی‌شود.",
        "h=docview('demo782.docx','updatefields',"
        "'closeapp'); s=h.NumOps;", (-1, 1))
    FNS["rpt2api"] = reg(
        "rpt2api", rpt2api,
        "تبدیل تحلیلی setup به برنامهٔ .m؛ فایلی نوشته "
        "نمی‌شود.",
        "h=rpt2api('demo782.rpt','OpenScript',1);"
        " s=h.TargetLength;", (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
