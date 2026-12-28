# -*- coding: utf-8 -*-
"""گام ۸۰۹ — سازگاری Simulink Code Inspector (لاین ۱):
نقص‌های D1 تا D8 گام ۸۰۶ (fuzz806-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz806؛ mr.py دست نخورد
و وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۸۰۶ عیناً حفظ
می‌شود: هر مقدار آن سبد (نام و طول و برگ و عمق مسیر و
چک‌سام و شمار تنظیم‌های رجیستری و صفرهای Opened و
NumChecks و Checked و Inspected و Generated و
ReportShown و ReportWritten و NumPass و NumWarn و
NumFail) بی‌تغییر ماند و فقط رفتار واقعیِ قابل‌سنجش و
میدان‌های صادقانه افزوده شد.
۳ نام تازهٔ مستند رسمی MathWorks (همان سه نام سادهٔ
مستند ساخته‌نشدهٔ کاتالوگ گام ۸۰۶:
fixIncompatibilities و setFollowModelLinks و
setTerminateOnIncompatibility؛ افزودهٔ این فایل دقیقاً
۳ است) و overrideها ۸ تاست: هر ۸ نام گام ۸۰۶. هیچ
موفقیتی جعل نشد: Opened و NumChecks و Checked و
Inspected و Generated و ReportShown و ReportWritten
و NumPass و NumWarn و NumFail و Fixed و NumFixed
همیشه صفرند و هیچ نشست مشاوری گشوده نمی‌شود، هیچ
سازگاری و بازرسی‌ای اجرا نمی‌شود، هیچ ناسازگاری‌ای
اصلاح نمی‌شود، هیچ کدی تولید و هیچ گزارشی نوشته و
گشوده نمی‌شود. نشاندن‌های تازه واقعاً در رجیستری
سازگاری این فرایند ذخیره می‌شوند (Stored یک و
NumSettings شمار تنظیم‌های سازگاری همان پیکربندی) و
checkCompatibility و fixIncompatibilities همان
رجیستری را می‌خوانند (HasCompatConfig و
NumCompatSettings و TotalNumSettings)، با Simulated
یک.
D1 نیمه‌بسته: هر ۸ نام گام ۸۰۶ میدان Message علت
انجام‌نشدن و متن‌های واقعی یا وجود واقعی روی دیسک
دارند (ModelFileExists و DisplayResults و Folder و
FolderExists و Placement و IsTopModel و ShowReport
و GenerateCode)؛ تک‌خروجی‌ها همچنان ساختار رجیستری‌اند
نه اشیای نتیجهٔ واقعی و Checked صفر ماند و سنجاق ماند.
D2 نیمه‌بسته: slciadvisor وجود واقعی فایل مدل ‎.slx یا
‎.mdl روی دیسک را می‌سنجد (ModelFileExists)؛ هیچ نشست
SLCI Advisor واقعی‌ای گشوده نمی‌شود و Opened و
NumChecks صفر ماندند و سنجاق ماند.
D3 نیمه‌بسته: checkCompatibility متن واقعی گزینهٔ
DisplayResults را دارد و رجیستری سازگاری را نیز
می‌خواند (HasCompatConfig و NumCompatSettings و
TotalNumSettings)؛ هیچ سازگاری واقعی‌ای سنجیده
نمی‌شود و Checked و NumPass و NumWarn و NumFail صفر
ماندند و سنجاق ماند.
D4 نیمه‌بسته: setTopModel مقدار واقعی نشانده‌شده را
دارد (IsTopModel برابر Value)؛ به بازرسی واقعی
نمی‌رسد و Inspected صفر ماند و سنجاق ماند.
D5 نیمه‌بسته: setCodeFolder وجود واقعی پوشه روی دیسک
و متن واقعی پوشه را دارد (FolderExists و Folder) و
setCodePlacement متن واقعی جای کد را دارد
(Placement)؛ هیچ کد ساخته‌شدهٔ واقعی‌ای خوانده
نمی‌شود و Inspected صفر ماند و سنجاق ماند.
D6 نیمه‌بسته: setReportFolder وجود واقعی پوشه روی
دیسک و متن واقعی پوشه را دارد (FolderExists و
Folder)؛ هیچ گزارش بازرسی واقعی‌ای نوشته نمی‌شود و
ReportWritten صفر ماند و سنجاق ماند.
D7 نیمه‌بسته: setShowReport و setGenerateCode مقدار
واقعی نشانده‌شده را دارند (ShowReport و GenerateCode
برابر Value)؛ هیچ گزارشی گشوده و هیچ کدی تولید
نمی‌شود و ReportShown و Generated صفر ماندند و سنجاق
ماند.
D8 نیمه‌بسته: هر سه نام سادهٔ مستند مانده ساخته شد و
دو نشانندهٔ تازه واقعاً در رجیستری سازگاری
می‌نشینند و fixIncompatibilities همان رجیستری را
می‌خواند؛ هیچ ناسازگاری‌ای اصلاح و هیچ بازرسی
واقعی‌ای اجرا نمی‌شود و Fixed و NumFixed و Inspected
صفر ماندند و سنجاق ماند.
حدس‌های برچسب‌خورده: قرارداد آرگومان هر سه نام تازه
(در مستندات رسمی روش‌های شیء پیکربندی
slci.Configuration با آرگومان نخست شیء پیکربندی؛
این‌جا متن یا ساختار دارای Name و شیء نقطه‌داری
شبیه‌سازی نشد؛ fixIncompatibilities فقط پیکربندی
می‌گیرد و دو نشاننده پیکربندی و پرچم منطقی)، و
میدان‌های شبیه‌سازی Message و ModelFileExists و
DisplayResults و HasCompatConfig و NumCompatSettings
و TotalNumSettings و IsTopModel و Folder و
FolderExists و Placement و ShowReport و GenerateCode
و FollowModelLinks و TerminateOnIncompatibility و
Fixed و NumFixed. هیچ معنای ساختگی تمام‌بسته اعلام
نشد و هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Simulink Code Inspector"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    REGISTRY = {}

    NO_ENGINE = ("no Simulink Code Inspector engine "
                 "is available; no advisor session "
                 "was opened, no compatibility check "
                 "or inspection was run, no "
                 "incompatibility was fixed, no code "
                 "was generated and no report was "
                 "written or shown")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def augment(obj, extra):
        d = obj.data[0][0]
        for k, v in extra.items():
            d[k] = v
            if k not in obj.fields:
                obj.fields.append(k)
        return obj

    def text(name, v, what="متن"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def handle(name, v, what="پیکربندی"):
        if isinstance(v, StructArray):
            d = v.data[0][0]
            nm = d.get("Name")
            if isinstance(nm, str) and nm:
                return nm
            err(name, f"{what} نام‌دار لازم است")
        return text(name, v, what)

    def flag(name, v):
        t = text_of(v)
        if t is not None:
            if t in ("true", "True", "on"):
                return 1
            if t in ("false", "False", "off"):
                return 0
            err(name, "پرچم منطقی لازم است")
        arr = np.asarray(v, dtype=float)
        if arr.size != 1 or arr.ravel()[0] not in (0.0, 1.0):
            err(name, "پرچم منطقی لازم است")
        return int(arr.ravel()[0])

    def pairs(name, a):
        if len(a) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(a), 2):
            k = text(name, a[i], "نام گزینه")
            v = text_of(a[i + 1])
            out[k] = v if v is not None else ""
        return out

    def model_file_exists(model):
        if not model:
            return 0
        return int(any(os.path.isfile(model + ext)
                       for ext in (".slx", ".mdl")))

    def checksum(s):
        return sum(ord(c) for c in s)

    def store(cfg, key, value):
        REGISTRY.setdefault(cfg, {})[key] = value
        return len(REGISTRY[cfg])

    def value_of(obj, field):
        return float(np.asarray(
            obj.data[0][0][field],
            dtype=float).ravel()[0])

    # ---------- overrides (D1-D8) ----------
    def slciadvisor(it, a):
        obj = ORIG["slciadvisor"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelFileExists": sc(model_file_exists(
                obj.data[0][0]["Model"]))})

    def checkCompatibility(it, a):
        obj = ORIG["checkCompatibility"](it, a)
        cfg = handle("checkCompatibility", a[0])
        opts = pairs("checkCompatibility", a[1:])
        compat = REGISTRY.get(cfg, {})
        return augment(obj, {
            "Message": NO_ENGINE,
            "DisplayResults": opts.get(
                "DisplayResults", ""),
            "HasCompatConfig": sc(cfg in REGISTRY),
            "NumCompatSettings": sc(len(compat)),
            "TotalNumSettings": sc(
                value_of(obj, "NumSettings")
                + len(compat))})

    def _bool_override(name, field):
        def fn(it, a):
            obj = ORIG[name](it, a)
            return augment(obj, {
                "Message": NO_ENGINE,
                field: sc(value_of(obj, "Value"))})
        return fn

    def _folder_override(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            folder = text(name, a[1], "پوشه")
            return augment(obj, {
                "Message": NO_ENGINE,
                "Folder": folder,
                "FolderExists": sc(
                    os.path.isdir(folder))})
        return fn

    def setCodePlacement(it, a):
        obj = ORIG["setCodePlacement"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "Placement": text(
                "setCodePlacement", a[1], "جای کد")})

    setTopModel = _bool_override(
        "setTopModel", "IsTopModel")
    setCodeFolder = _folder_override("setCodeFolder")
    setReportFolder = _folder_override(
        "setReportFolder")
    setShowReport = _bool_override(
        "setShowReport", "ShowReport")
    setGenerateCode = _bool_override(
        "setGenerateCode", "GenerateCode")

    # ---------- new plain names (D8) ----------
    def make_bool_setter(name, key, field):
        def fn(it, a):
            if len(a) != 2:
                err(name, "پیکربندی و پرچم لازم است")
            cfg = handle(name, a[0])
            val = flag(name, a[1])
            n = store(cfg, key, val)
            return struct({
                "Type": name, "NumArgs": sc(2),
                "CfgLength": sc(len(cfg)),
                "Value": sc(val), field: sc(val),
                "Checksum": sc(checksum(cfg) + val),
                "Stored": sc(1), "NumSettings": sc(n),
                "Inspected": sc(0),
                "Message": NO_ENGINE,
                "Simulated": sc(1)})
        return fn

    def fixIncompatibilities(it, a):
        name = "fixIncompatibilities"
        if len(a) != 1:
            err(name, "پیکربندی لازم است")
        cfg = handle(name, a[0])
        compat = REGISTRY.get(cfg, {})
        return struct({
            "Type": name, "NumArgs": sc(1),
            "CfgLength": sc(len(cfg)),
            "Checksum": sc(checksum(cfg)),
            "HasCompatConfig": sc(cfg in REGISTRY),
            "NumCompatSettings": sc(len(compat)),
            "Fixed": sc(0), "NumFixed": sc(0),
            "Inspected": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    OVERRIDES = {
        "slciadvisor": (slciadvisor, (1, 1)),
        "checkCompatibility": (
            checkCompatibility, (-1, 1)),
        "setTopModel": (setTopModel, (2, 1)),
        "setCodeFolder": (setCodeFolder, (2, 1)),
        "setCodePlacement": (setCodePlacement, (2, 1)),
        "setReportFolder": (setReportFolder, (2, 1)),
        "setShowReport": (setShowReport, (2, 1)),
        "setGenerateCode": (setGenerateCode, (2, 1)),
    }
    NEW = {
        "fixIncompatibilities": (
            fixIncompatibilities,
            "fixIncompatibilities\nاصلاح تحلیلی "
            "ناسازگاری‌های بازرسی کد؛ ناسازگاری‌ای "
            "اصلاح نمی‌شود و Fixed صفر است.\n"
            "مثال: h=fixIncompatibilities('cfg809');"
            " s=h.Fixed;", (1, 1)),
        "setFollowModelLinks": (
            make_bool_setter(
                "setFollowModelLinks",
                "FollowModelLinks",
                "FollowModelLinks"),
            "setFollowModelLinks\nنشاندن پیروی از "
            "پیوندهای مدل در رجیستری سازگاری؛ بازرسی‌ای "
            "نمی‌شود و Inspected صفر است.\n"
            "مثال: h=setFollowModelLinks('cfg809',1);"
            " s=h.Stored;", (2, 1)),
        "setTerminateOnIncompatibility": (
            make_bool_setter(
                "setTerminateOnIncompatibility",
                "TerminateOnIncompatibility",
                "TerminateOnIncompatibility"),
            "setTerminateOnIncompatibility\nنشاندن "
            "توقف بر ناسازگاری در رجیستری سازگاری؛ "
            "بازرسی‌ای نمی‌شود و Inspected صفر است.\n"
            "مثال: h=setTerminateOnIncompatibility"
            "('cfg809',0); s=h.Stored;", (2, 1)),
    }

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
