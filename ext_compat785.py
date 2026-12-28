# -*- coding: utf-8 -*-
"""گام ۷۸۵ — سازگاری MATLAB Report Generator متلب
(لاین ۱): نقص‌های D1 تا D8 گام ۷۸۲ (fuzz782-fa.md). ثبت با
glob خودکار ext_compat* پس از ext_fuzz782؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد پایتون و
numpy موجود). سبد فازینگ گام ۷۸۲ عیناً حفظ می‌شود: هر مقدار
آن سبد (طول و پایه و پسوند و کد قالب و نمایشگر و حالت و شمار
عملیات و چک‌سام و صفرهای Generated و Viewed و Converted و
Opened و Status) بی‌تغییر ماند و فقط رفتار واقعیِ قابل‌سنجش و
میدان‌های صادقانه افزوده شد. ۵ نام تازهٔ مستند رسمی MathWorks
(غیبت هر ۵ پیش از ساخت در برابر mr.BUILTINS با جمع کل ۶۳۴۹
راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت است؛ افزودهٔ
این فایل دقیقاً ۵ است): normalizeString و makeSingleLineText
و capitalizeFirstChar و normalizeLinkID و findFile، هر پنج از
mlreportgen.utils.* که صفحه‌های رسمی MathWorks مثالشان را پس
از import mlreportgen.utils.* با نام ساده نشان می‌دهند؛ نحو
نقطه‌دار همچنان نیست و سنجاق ماند. overrideها ۷ تاست: هر ۷ نام
گام ۷۸۲. قراردادهای تازه از صفحه‌های رسمی خوانده شد:
normalizeString فاصله‌های آغاز و پایان و خط تازه و تب را به
فاصلهٔ یگانه بدل می‌کند؛ makeSingleLineText خط تازه و بازگشت
را با فاصله یا delim داده‌شده جایگزین و سلول متن‌ها را با
همان delim می‌چسباند؛ capitalizeFirstChar حرف نخست را بزرگ
می‌کند؛ normalizeLinkID پیشوند mw_ و هش MD5 ورودی است؛
findFile مسیر کامل فایل را با گزینه‌های FileExtensions و
FileMustExist می‌یابد. هیچ موفقیتی جعل نشد: Generated و
Viewed و Converted و Opened و Status و Written و ExecutedOps
همیشه صفرند و هیچ فایل و گزارش و نمایشگری ساخته یا گشوده
نمی‌شود.
D1 نیمه‌بسته: docview با دو خروجی شکل مستند [status, message]
را واقعاً می‌دهد (status صفر صادقانه و message علت انجام‌نشدن)
و در تک‌خروجی ساختار گام ۷۸۲ با Message و Operations سلولی
می‌ماند؛ rptconvert میدان OutputPath برنامه‌ریزی‌شده و List
سلولی دو ستونی دارد؛ تک‌خروجی rptconvert همچنان ساختار است نه
مسیر یا سلول مستند و سنجاق ماند.
D2 نیمه‌بسته: report و setedit وجود و اندازهٔ واقعی فایل
setup روی دیسک را می‌سنجند (SetupExists و SetupBytes) و
ExplorerOpen صفر صادقانه است؛ Report Explorer گشوده و گزارشی
ساخته نمی‌شود و Generated و Opened صفر ماندند و سنجاق ماند.
D3 نیمه‌بسته: rptview و pptview وجود و اندازهٔ واقعی فایل و
نام نمایشگر (ViewerName) و مسیر PDF برنامه‌ریزی‌شده
(PlannedPdfPath و PdfExists واقعی) دارند؛ نمایشگری گشوده و
تبدیل docx یا pptx به PDF انجام نمی‌شود، نحو تبدیل pptview
همچنان پیاده نشد و Viewed صفر ماند و سنجاق ماند.
D4 نیمه‌بسته: rptconvert برای ‎-domformatlist فهرست شناختهٔ
قالب‌های DOM (html و html-file و docx و pdf) و برای
‎-formatlist قالب‌های legacy شناختهٔ rtf و db را در List
دو ستونی می‌دهد و گزینهٔ افزودهٔ مستند ‎-view و ‎-quiet و
‎-verbose را اعتبارسنجی و پرچم می‌کند و وجود واقعی منبع و
خروجی برنامه‌ریزی‌شده را می‌سنجد؛ فهرست قالب‌بند و stylesheet
از رجیستری واقعی خوانده نمی‌شود (List خالی، ListComplete و
RegistryQueried صفر) و هیچ DocBookای بدل نمی‌شود و Converted
صفر ماند و سنجاق ماند.
D5 نیمه‌بسته: docview عملیات را سلولی ثبت و سکوی واقعی و
وجود واقعی soffice روی PATH را می‌سنجد (Platform و
SofficeAvailable) و ExecutedOps صفر است؛ هیچ عملیاتی در Word
یا soffice انجام نمی‌شود و Status صفر ماند و سنجاق ماند.
D6 نیمه‌بسته: rpt2api وجود و اندازهٔ واقعی منبع و هدف و متن
اسکلت برنامهٔ .m در حافظه (ProgramText و ProgramLength و
ProgramLines، فقط نظر و بی‌مؤلفهٔ بدل‌شده) دارد؛ فایلی نوشته
نمی‌شود و Written و ComponentsConverted و Converted صفرند و
سنجاق ماند.
D7 نیمه‌بسته: report میدان FormatCode صفر به معنای نامشخص و
Format و OutputPath تهی و SetupRead صفر دارد و وجود واقعی
setup را می‌سنجد و findFile مسیر واقعی فایل را در پوشهٔ جاری
می‌یابد؛ گزینه‌های تولید از خود فایل setup خوانده نمی‌شوند و
سنجاق ماند.
D8 نیمه‌بسته: پنج ابزار mlreportgen.utils.* با نام سادهٔ
پس از import ساخته شد و واقعاً کار می‌کنند؛ نحو نقطه‌دار
mlreportgen.report.Report و mlreportgen.dom.Document و
mlreportgen.ppt.* و mlreportgen.finder.* و
mlreportgen.utils.* و rptgen.loadRpt و rptgen.cfr_* نیست و
سنجاق ماند.
حدس‌های برچسب‌خورده: نام سادهٔ ابزارهای utils به جای نحو
نقطه‌دار یا import واقعی، جست‌وجوی findFile فقط در پوشهٔ جاری
به جای مسیر MATLAB و خطا هنگام نیافتن با FileMustExist یک،
فشردن هر رشتهٔ فاصله در normalizeString به یک فاصله، بازگشت
متن ساده از ابزارهای متنی به جای حفظ نوع string و char،
فهرست جزئی قالب‌های DOM و legacy با ListComplete صفر، نگاشت
html-file به پسوند html در OutputPath برنامه‌ریزی‌شده، متن
اسکلت rpt2api به جای برنامهٔ بدل‌شده از مؤلفه‌ها، و میدان‌های
شبیه‌سازی SetupExists و SetupBytes و ExplorerOpen و
FileExists و FileBytes و ViewerName و PlannedPdfPath و
PdfExists و OutputPath و OutputExists و List و ListCount و
ListComplete و RegistryQueried و FormatKnown و TemplateKnown
و View و Quiet و Verbose و Message و Operations و
ExecutedOps و Platform و SofficeAvailable و SourceExists و
SourceBytes و TargetExists و TargetBytes و Written و
ProgramText و ProgramLength و ProgramLines و
ComponentsConverted و Skeleton و FormatCode و Format و
SetupRead. هیچ معنای ساختگی تمام‌بسته اعلام نشد.
"""
import hashlib
import os
import re
import shutil
import sys


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    multi_out = H["multi_out"]
    cat = "ReportGenerator"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    VIEWER_NAME = {0: "unknown", 1: "browser", 2: "Word",
                   3: "PDF viewer", 4: "PowerPoint"}
    DOM_FORMATS = [("html", "HTML report"),
                   ("html-file", "single-file HTML report"),
                   ("docx", "Microsoft Word report"),
                   ("pdf", "PDF report")]
    LEGACY_FORMATS = [("rtf", "Rich Text Format"),
                      ("db", "DocBook XML")]
    FMT_EXT = {"html": "html", "html-file": "html",
               "docx": "docx", "pdf": "pdf", "pptx": "pptx",
               "rtf": "rtf", "db": "xml"}
    ADD_OPTS = {"-view": "View", "-quiet": "Quiet",
                "-verbose": "Verbose"}
    DOC_MESSAGE = ("docview: no Word or soffice operation "
                   "was performed")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def augment(obj, extra):
        d = obj.data[0][0]
        for k, v in extra.items():
            d[k] = v
            if k not in obj.fields:
                obj.fields.append(k)
        return obj

    def cell_rows(rows):
        return CellArray([list(r) for r in rows]) if rows \
            else CellArray([])

    def file_info(path):
        if path and os.path.isfile(path):
            return 1, os.path.getsize(path)
        return 0, 0

    def planned_pdf(path):
        root, _ext = os.path.splitext(path)
        return root + ".pdf"

    def text_arg(name, v, what="متن"):
        t = text_of(v)
        if t is None:
            err(name, f"{what} متن لازم است")
        return t

    # ---------- overrides (D1-D7) ----------
    def report(it, a):
        obj = ORIG["report"](it, a)
        setup = obj.data[0][0]["Setup"]
        exists, nbytes = file_info(setup)
        return augment(obj, {
            "SetupExists": sc(exists),
            "SetupBytes": sc(nbytes),
            "ExplorerOpen": sc(0), "SetupRead": sc(0),
            "FormatCode": sc(0), "Format": "",
            "OutputPath": "", "OutputExists": sc(0)})

    def setedit(it, a):
        obj = ORIG["setedit"](it, a)
        setup = obj.data[0][0]["Setup"]
        exists, nbytes = file_info(setup)
        return augment(obj, {
            "SetupExists": sc(exists),
            "SetupBytes": sc(nbytes),
            "ExplorerOpen": sc(0), "SetupRead": sc(0)})

    def rptview(it, a):
        obj = ORIG["rptview"](it, a)
        d = obj.data[0][0]
        exists, nbytes = file_info(d["Path"])
        planned = planned_pdf(d["Path"]) \
            if float(d["Convert"].ravel()[0]) else ""
        pdf_exists, _ = file_info(planned)
        return augment(obj, {
            "FileExists": sc(exists),
            "FileBytes": sc(nbytes),
            "ViewerName": VIEWER_NAME.get(
                int(d["ViewerCode"].ravel()[0]), "unknown"),
            "PlannedPdfPath": planned,
            "PdfExists": sc(pdf_exists)})

    def pptview(it, a):
        obj = ORIG["pptview"](it, a)
        d = obj.data[0][0]
        exists, nbytes = file_info(d["Path"])
        planned = planned_pdf(d["Path"])
        pdf_exists, _ = file_info(planned)
        return augment(obj, {
            "FileExists": sc(exists),
            "FileBytes": sc(nbytes),
            "ViewerName": "PowerPoint",
            "Convert": sc(0),
            "PlannedPdfPath": planned,
            "PdfExists": sc(pdf_exists)})

    def rptconvert(it, a):
        flags = {"View": 0, "Quiet": 0, "Verbose": 0}
        if len(a) == 4:
            opt = text_of(a[3])
            if opt not in ADD_OPTS:
                err("rptconvert",
                    f"گزینهٔ افزودهٔ ناشناخته: {opt} "
                    "(-view و -quiet و -verbose)")
            flags[ADD_OPTS[opt]] = 1
        obj = ORIG["rptconvert"](it, a)
        d = obj.data[0][0]
        mode = int(d["ModeCode"].ravel()[0])
        fmt = text_of(a[1]).lower() if len(a) >= 2 \
            and mode == 0 else (
                text_of(a[1]).lower() if len(a) == 2
                and mode >= 2 else "html" if mode == 0
                else "")
        if mode == 2:
            rows = DOM_FORMATS
        elif mode == 4:
            rows = LEGACY_FORMATS
        else:
            rows = []
        output = ""
        if mode == 0 and fmt in FMT_EXT:
            root, _ext = os.path.splitext(d["Source"])
            output = root + "." + FMT_EXT[fmt]
        src_exists, src_bytes = file_info(
            d["Source"] if mode == 0 else "")
        out_exists, _ = file_info(output)
        return augment(obj, {
            "SourceExists": sc(src_exists),
            "SourceBytes": sc(src_bytes),
            "OutputPath": output,
            "OutputExists": sc(out_exists),
            "List": cell_rows(rows),
            "ListCount": sc(len(rows)),
            "ListComplete": sc(0),
            "RegistryQueried": sc(0),
            "FormatKnown": sc(fmt in FMT_EXT),
            "TemplateKnown": sc(0),
            "View": sc(flags["View"]),
            "Quiet": sc(flags["Quiet"]),
            "Verbose": sc(flags["Verbose"])})

    def docview(it, a):
        obj = ORIG["docview"](it, a)
        d = obj.data[0][0]
        exists, nbytes = file_info(d["Path"])
        ops = [text_of(v).lower() for v in a[1:]]
        augment(obj, {
            "FileExists": sc(exists),
            "FileBytes": sc(nbytes),
            "Operations": cell_rows([ops]) if ops
            else CellArray([]),
            "ExecutedOps": sc(0),
            "Message": DOC_MESSAGE,
            "Platform": sys.platform,
            "SofficeAvailable": sc(
                shutil.which("soffice") is not None)})
        if it._nout_stack[-1] >= 2:
            return multi_out(it, [sc(0), DOC_MESSAGE])
        return obj

    def rpt2api(it, a):
        obj = ORIG["rpt2api"](it, a)
        d = obj.data[0][0]
        src_exists, src_bytes = file_info(d["Source"])
        tgt_exists, tgt_bytes = file_info(d["Target"])
        program = (
            "% Taraz rpt2api skeleton: setup components "
            "were not converted.\n"
            f"% setup: {d['Source']}\n"
            "% no report program was written.\n")
        return augment(obj, {
            "SourceExists": sc(src_exists),
            "SourceBytes": sc(src_bytes),
            "TargetExists": sc(tgt_exists),
            "TargetBytes": sc(tgt_bytes),
            "Written": sc(0), "Skeleton": sc(1),
            "ComponentsConverted": sc(0),
            "ProgramText": program,
            "ProgramLength": sc(len(program)),
            "ProgramLines": sc(program.count("\n"))})

    # ---------- mlreportgen.utils plain names (D8) ----------
    def normalize_string(it, a):
        if len(a) != 1:
            err("normalizeString", "یک متن لازم است")
        return " ".join(
            text_arg("normalizeString", a[0]).split())

    def make_single_line(it, a):
        if len(a) not in (1, 2):
            err("makeSingleLineText",
                "متن و جداکنندهٔ اختیاری لازم است")
        delim = text_arg("makeSingleLineText", a[1],
                         "delim") if len(a) == 2 else " "
        if type(a[0]).__name__ == "CellArray":
            parts = []
            for row in a[0].data:
                for v in row:
                    parts.append(text_arg(
                        "makeSingleLineText", v))
            return delim.join(
                re.sub(r"\r\n|\r|\n", delim, p)
                for p in parts)
        return re.sub(r"\r\n|\r|\n", delim,
                      text_arg("makeSingleLineText", a[0]))

    def capitalize_first(it, a):
        if len(a) != 1:
            err("capitalizeFirstChar", "یک متن لازم است")
        t = text_arg("capitalizeFirstChar", a[0])
        return t[:1].upper() + t[1:] if t else t

    def normalize_link_id(it, a):
        if len(a) != 1:
            err("normalizeLinkID", "یک شناسه لازم است")
        t = text_arg("normalizeLinkID", a[0])
        return "mw_" + hashlib.md5(
            t.encode("utf-8")).hexdigest()

    def find_file(it, a):
        if not a or len(a) % 2 == 0:
            err("findFile", "نام فایل و جفت‌های گزینه لازم است")
        name = text_arg("findFile", a[0], "filename")
        if not name:
            err("findFile", "نام فایل تهی است")
        extensions = []
        must_exist = 1
        for i in range(1, len(a), 2):
            key = text_of(a[i])
            if key == "FileExtensions":
                v = a[i + 1]
                if type(v).__name__ == "CellArray":
                    extensions = [
                        text_arg("findFile", x, "extension")
                        for row in v.data for x in row]
                else:
                    extensions = [text_arg(
                        "findFile", v, "extension")]
                extensions = [e.lstrip(".")
                              for e in extensions]
            elif key == "FileMustExist":
                try:
                    must_exist = int(float(
                        np.asarray(H["as_array"](a[i + 1]),
                                   dtype=float).ravel()[0]))
                except Exception:
                    err("findFile",
                        "FileMustExist منطقی لازم است")
                if must_exist not in (0, 1):
                    err("findFile",
                        "FileMustExist صفر یا یک است")
            else:
                err("findFile", f"گزینهٔ ناشناخته: {key}")
        candidates = [name] + [
            f"{name}.{e}" for e in extensions]
        for cand in candidates:
            if os.path.isfile(cand):
                return os.path.abspath(cand)
        if must_exist:
            err("findFile",
                f"فایل در پوشهٔ جاری یافت نشد: {name}")
        return os.path.abspath(name)

    OVERRIDES = {
        "report": report, "setedit": setedit,
        "rptview": rptview, "pptview": pptview,
        "rptconvert": rptconvert, "docview": docview,
        "rpt2api": rpt2api,
    }
    NEW = {
        "normalizeString": (
            normalize_string,
            "normalizeString\nابزار mlreportgen.utils: "
            "فاصله‌های اضافی و خط تازه به فاصلهٔ یگانه.\n"
            "مثال: t=normalizeString('  a785  b ');"
            " s=length(t);", (1, 1)),
        "makeSingleLineText": (
            make_single_line,
            "makeSingleLineText\nابزار mlreportgen.utils: "
            "متن چندخطی یا سلول متن‌ها در یک خط.\n"
            "مثال: t=makeSingleLineText(['a785' char(10)"
            " 'b']); s=length(t);", (-1, 1)),
        "capitalizeFirstChar": (
            capitalize_first,
            "capitalizeFirstChar\nابزار mlreportgen.utils: "
            "بزرگ‌کردن حرف نخست متن.\n"
            "مثال: t=capitalizeFirstChar('abc785');"
            " s=length(t);", (1, 1)),
        "normalizeLinkID": (
            normalize_link_id,
            "normalizeLinkID\nابزار mlreportgen.utils: "
            "پیشوند mw_ و هش MD5 شناسهٔ پیوند.\n"
            "مثال: t=normalizeLinkID('home785');"
            " s=length(t);", (1, 1)),
        "findFile": (
            find_file,
            "findFile\nابزار mlreportgen.utils: مسیر کامل "
            "فایل در پوشهٔ جاری با FileExtensions و "
            "FileMustExist.\n"
            "مثال: t=findFile('demo785none',"
            "'FileMustExist',0); s=length(t);", (-1, 1)),
    }

    out = {}
    for nm, fn in OVERRIDES.items():
        arity = (-1, 2) if nm == "docview" else (-1, 1)
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
