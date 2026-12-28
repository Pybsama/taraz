# -*- coding: utf-8 -*-
"""گام ۸۰۱ — سازگاری Simulink Real-Time (لاین ۱):
نقص‌های D1 تا D8 گام ۷۹۸ (fuzz798-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz798؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۷۹۸ عیناً حفظ
می‌شود: هر مقدار آن سبد (نام و پیش‌فرض TargetPC1 و طول
و برگ و عمق مسیر و چک‌سام و صفرهای Connected و Loaded
و Running و Opened و Generated و Configured و Known و
Applied و NumSignals و NumParameters و NumTasks و
MaxTet و STFLength و NumApps و IsMldatx) بی‌تغییر ماند
و فقط رفتار واقعیِ قابل‌سنجش و میدان‌های صادقانه
افزوده شد.
۵ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۵ پیش از ساخت
در برابر mr.BUILTINS با جمع کل ۶۴۰۳ راستی‌آزمایی شد و
جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۵ است؛ هر پنج همان نام‌های سادهٔ مستند
ساخته‌نشدهٔ کاتالوگ گام ۷۹۸‌اند و مستندبودنشان در
فهرست توابع رسمی MathWorks برای Simulink Real-Time
دوباره وریفای شد): slrtLogViewer و
slrtPerformanceAnalyzer و addTarget و removeTarget و
getDefaultTargetName. overrideها ۸ تاست: هر ۸ نام گام
۷۹۸. هیچ موفقیتی جعل نشد: Connected و Loaded و
Running و Opened و Generated و Configured و Known و
Applied و NumSignals و NumParameters و NumTasks و
MaxTet و STFLength و NumApps و NumLogEntries و
NumThreads و Added و Removed و Stored و NumTargets و
AddressKnown همیشه صفرند و هیچ رایانهٔ مقصدی وصل و
هیچ برنامه‌ای بار یا اجرا و هیچ پنجره و برگه و
تحلیل‌گری گشوده و هیچ فایل برنامه یا ردیابی خوانده و
هیچ مدلی پیکربندی و هیچ نشانی‌ای نشانده و هیچ تعریف
رایانهٔ مقصدی افزوده یا حذف یا نگه داشته نمی‌شود.
D1 نیمه‌بسته: هر ۸ نام گام ۷۹۸ میدان Message علت
انجام‌نشدن و متن‌های واقعی مستند یا وجود واقعی فایل
روی دیسک دارند (DefaultName و IsDefaultName و
WindowTitle و TabName و GeneratorTitle و FileExists و
ModelFileExists و DocumentedSTFName و AddressKnown) و
getDefaultTargetName نام پیش‌فرض کارخانهٔ مستند را به
صورت متن واقعی دارد (FactoryDefaultName برابر
TargetPC1)؛ تک‌خروجی‌ها همچنان ساختارند نه شیء Target
slrealtime یا متن نام STF در getSTFName یا متن نام
پیش‌فرض در getDefaultTargetName و سنجاق ماند.
D2 نیمه‌بسته: slrealtime پیش‌فرض‌بودن نام را واقعاً
می‌سنجد (IsDefaultName)؛ هیچ رایانهٔ مقصد واقعی‌ای
وصل و برنامه‌ای بار یا اجرا نمی‌شود و Connected و
Loaded و Running صفر ماندند و سنجاق ماند.
D3 نیمه‌بسته: slrtExplorer عنوان واقعی پنجره و
slrtLogViewer (تازه) نام واقعی برگهٔ System Log Viewer
را به صورت متن دارند؛ هیچ پنجرهٔ Explorer یا برگهٔ
گزارش واقعی‌ای گشوده نمی‌شود و Opened و NumLogEntries
صفر ماندند و سنجاق ماند.
D4 نیمه‌بسته: slrtTETMonitor نام واقعی برگه و
slrtPerformanceAnalyzer (تازه) وجود واقعی فایل ردیابی
و پسوند مستند آن (IsTraceFile برای ‎.txt و ‎.log) را
می‌سنجد؛ هیچ زمان اجرای وظیفه یا خط زمانی واقعی‌ای
نشان داده نمی‌شود و NumTasks و MaxTet و NumThreads
صفر ماندند و سنجاق ماند.
D5 نیمه‌بسته: slrtAppGenerator عنوان واقعی ابزار را
به صورت متن دارد؛ هیچ برنامهٔ پنل ابزار واقعی‌ای
ساخته نمی‌شود و Generated و NumApps صفر ماندند و
سنجاق ماند.
D6 نیمه‌بسته: slrtApplicationInspector وجود واقعی
فایل ‎.mldatx روی دیسک را می‌سنجد (FileExists)؛ هیچ
فایل واقعی‌ای خوانده و سیگنال و پارامتری فهرست
نمی‌شود و NumSignals و NumParameters صفر ماندند و
سنجاق ماند.
D7 نیمه‌بسته: configureModelForTargetPlatform وجود
واقعی فایل مدل (ModelFileExists برای ‎.slx و ‎.mdl) و
getSTFName نام STF مستند محصول را به صورت متن واقعی
دارد (DocumentedSTFName برابر slrealtime.tlc، بی‌ادعای
شناخت سکوی رایانهٔ مقصد)؛ هیچ تنظیمی بر مدل نشانده و
سکویی شناخته نمی‌شود و Configured و Known و STFLength
صفر و STFName تهی ماندند و سنجاق ماند.
D8 نیمه‌بسته: پنج نام سادهٔ مستند مانده ساخته شد و
setipaddr میدان Message و AddressKnown صفر صادقانه و
پیش‌فرض‌بودن نام را دارد؛ هیچ تعریف رایانه‌ای افزوده
یا حذف یا نگه داشته نمی‌شود (Added و Removed و Stored
و NumTargets صفرند و افزودن و سپس خواندن نام پیش‌فرض
چیزی را نگه نمی‌دارد) و هیچ نشانی IP یا netmask
واقعی‌ای نشانده نمی‌شود و Applied صفر ماند و سنجاق
ماند؛ setDefaultTargetName و getTargetNames و
getTargetSettings مستند همچنان ساخته نشده‌اند.
حدس‌های برچسب‌خورده: قرارداد آرگومان addTarget و
removeTarget و getDefaultTargetName (در مستندات رسمی
روی شیء Targets نقطه‌دار slrealtime.Targets و برای
addTarget با شیء TargetSettings؛ این‌جا آرگومان نخست
متن یا ساختار دارای Name و آرگومان دوم متن نام یا
ساختار دارای Name است و شیء نقطه‌داری شبیه‌سازی نشد)،
قرارداد بی‌آرگومان یا با فایل ردیابی
slrtPerformanceAnalyzer (صورت مستند)، و میدان‌های
شبیه‌سازی Message و DefaultName و IsDefaultName و
WindowTitle و TabName و GeneratorTitle و FileExists و
ModelFileExists و DocumentedSTFName و AddressKnown و
NumLogEntries و HasFile و IsTraceFile و NumThreads و
Added و Removed و Stored و NumTargets و
FactoryDefaultName. هیچ معنای ساختگی تمام‌بسته اعلام
نشد و هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Simulink Real-Time"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    NO_ENGINE = ("no Simulink Real-Time engine is "
                 "available; no target was connected")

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

    def text_arg(name, v, what="متن"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def name_of(name, v, what="رایانهٔ مقصد"):
        if isinstance(v, StructArray):
            d = v.data[0][0]
            if "Name" in d and isinstance(d["Name"], str) \
                    and d["Name"]:
                return d["Name"]
            err(name, f"ساختار دارای Name برای {what} "
                      "لازم است")
        return text_arg(name, v, what)

    def model_file_exists(model):
        if not model:
            return 0
        return int(any(os.path.isfile(model + ext)
                       for ext in (".slx", ".mdl")))

    def file_exists(path):
        return int(bool(path) and os.path.isfile(path))

    def checksum(s):
        return sum(ord(c) for c in s)

    # ---------- overrides (D1-D8) ----------
    def slrealtime(it, a):
        obj = ORIG["slrealtime"](it, a)
        name = obj.data[0][0]["Name"]
        return augment(obj, {
            "Message": NO_ENGINE,
            "DefaultName": "TargetPC1",
            "IsDefaultName": sc(name == "TargetPC1")})

    def slrtExplorer(it, a):
        obj = ORIG["slrtExplorer"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "WindowTitle":
                "Simulink Real-Time Explorer"})

    def slrtTETMonitor(it, a):
        obj = ORIG["slrtTETMonitor"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "TabName": "TET Monitor"})

    def slrtAppGenerator(it, a):
        obj = ORIG["slrtAppGenerator"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "GeneratorTitle": "App Generator"})

    def slrtApplicationInspector(it, a):
        obj = ORIG["slrtApplicationInspector"](it, a)
        path = obj.data[0][0]["Path"]
        return augment(obj, {
            "Message": NO_ENGINE,
            "FileExists": sc(file_exists(path))})

    def configureModelForTargetPlatform(it, a):
        obj = ORIG["configureModelForTargetPlatform"](
            it, a)
        d = obj.data[0][0]
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelFileExists": sc(
                model_file_exists(d["Model"])),
            "IsDefaultName": sc(
                d["Target"] == "TargetPC1")})

    def getSTFName(it, a):
        obj = ORIG["getSTFName"](it, a)
        target = obj.data[0][0]["Target"]
        return augment(obj, {
            "Message": NO_ENGINE,
            "DocumentedSTFName": "slrealtime.tlc",
            "IsDefaultName": sc(
                target == "TargetPC1")})

    def setipaddr(it, a):
        obj = ORIG["setipaddr"](it, a)
        target = obj.data[0][0]["Target"]
        return augment(obj, {
            "Message": NO_ENGINE,
            "AddressKnown": sc(0),
            "IsDefaultName": sc(
                target == "TargetPC1")})

    # ---------- new plain names (D3/D4/D8) ----------
    def slrtLogViewer(it, a):
        name = "slrtLogViewer"
        if a:
            err(name, "آرگومان نمی‌گیرد")
        return struct({
            "Type": name, "NumArgs": sc(0),
            "NameLength": sc(len(name)),
            "TabName": "System Log Viewer",
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(name)),
            "Opened": sc(0), "NumLogEntries": sc(0),
            "Simulated": sc(1)})

    def slrtPerformanceAnalyzer(it, a):
        name = "slrtPerformanceAnalyzer"
        if len(a) > 1:
            err(name, "حداکثر فایل ردیابی")
        path = text_arg(name, a[0], "فایل ردیابی") \
            if a else ""
        leaf = path.replace("\\", "/").rsplit("/", 1)[-1]
        ext = leaf.rsplit(".", 1)[-1].lower() \
            if "." in leaf[1:] else ""
        return struct({
            "Type": name, "Path": path,
            "NumArgs": sc(len(a)),
            "HasFile": sc(bool(a)),
            "PathLength": sc(len(path)),
            "PathDepth": sc(path.count("/")),
            "LeafLength": sc(len(leaf)),
            "IsTraceFile": sc(ext in ("txt", "log")),
            "FileExists": sc(file_exists(path)),
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(path or name)),
            "Opened": sc(0), "Loaded": sc(0),
            "NumThreads": sc(0), "Simulated": sc(1)})

    def addTarget(it, a):
        name = "addTarget"
        if len(a) != 2:
            err(name, "شیء Targets و تعریف رایانه "
                      "لازم است")
        targets = name_of(name, a[0], "Targets")
        target = name_of(name, a[1], "رایانهٔ مقصد")
        return struct({
            "Type": name, "Targets": targets,
            "TargetName": target, "NumArgs": sc(2),
            "TargetsLength": sc(len(targets)),
            "TargetNameLength": sc(len(target)),
            "IsDefaultName": sc(target == "TargetPC1"),
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(targets + target)),
            "Added": sc(0), "Stored": sc(0),
            "NumTargets": sc(0), "Simulated": sc(1)})

    def removeTarget(it, a):
        name = "removeTarget"
        if len(a) != 2:
            err(name, "شیء Targets و نام رایانه "
                      "لازم است")
        targets = name_of(name, a[0], "Targets")
        target = name_of(name, a[1], "رایانهٔ مقصد")
        return struct({
            "Type": name, "Targets": targets,
            "TargetName": target, "NumArgs": sc(2),
            "TargetsLength": sc(len(targets)),
            "TargetNameLength": sc(len(target)),
            "IsDefaultName": sc(target == "TargetPC1"),
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(targets + target)),
            "Removed": sc(0), "Stored": sc(0),
            "NumTargets": sc(0), "Simulated": sc(1)})

    def getDefaultTargetName(it, a):
        name = "getDefaultTargetName"
        if len(a) > 1:
            err(name, "حداکثر شیء Targets")
        targets = name_of(name, a[0], "Targets") \
            if a else ""
        return struct({
            "Type": name, "Targets": targets,
            "NumArgs": sc(len(a)),
            "TargetsLength": sc(len(targets)),
            "FactoryDefaultName": "TargetPC1",
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(
                targets or "TargetPC1")),
            "Stored": sc(0), "NumTargets": sc(0),
            "Simulated": sc(1)})

    OVERRIDES = {
        "slrealtime": (slrealtime, (-1, 1)),
        "slrtExplorer": (slrtExplorer, (0, 1)),
        "slrtTETMonitor": (slrtTETMonitor, (0, 1)),
        "slrtAppGenerator": (slrtAppGenerator, (0, 1)),
        "slrtApplicationInspector": (
            slrtApplicationInspector, (1, 1)),
        "configureModelForTargetPlatform": (
            configureModelForTargetPlatform, (2, 1)),
        "getSTFName": (getSTFName, (1, 1)),
        "setipaddr": (setipaddr, (1, 1)),
    }
    NEW = {
        "slrtLogViewer": (
            slrtLogViewer,
            "slrtLogViewer\nبرگهٔ تحلیلی System Log "
            "Viewer؛ پنجره‌ای گشوده نمی‌شود و Opened "
            "صفر است.\n"
            "مثال: h=slrtLogViewer();"
            " s=h.NumLogEntries;", (0, 1)),
        "slrtPerformanceAnalyzer": (
            slrtPerformanceAnalyzer,
            "slrtPerformanceAnalyzer\nتحلیل‌گر تحلیلی "
            "کارایی؛ فایل ردیابی خوانده نمی‌شود و "
            "Loaded صفر است.\n"
            "مثال: h=slrtPerformanceAnalyzer("
            "'trace801.txt'); s=h.IsTraceFile;",
            (-1, 1)),
        "addTarget": (
            addTarget,
            "addTarget\nافزودن تحلیلی تعریف رایانهٔ "
            "مقصد؛ تعریفی افزوده نمی‌شود و Added صفر "
            "است.\n"
            "مثال: tg=slrealtime();"
            " h=addTarget(tg,'TargetPC801');"
            " s=h.Added;", (2, 1)),
        "removeTarget": (
            removeTarget,
            "removeTarget\nحذف تحلیلی تعریف رایانهٔ "
            "مقصد؛ تعریفی حذف نمی‌شود و Removed صفر "
            "است.\n"
            "مثال: tg=slrealtime();"
            " h=removeTarget(tg,'TargetPC801');"
            " s=h.Removed;", (2, 1)),
        "getDefaultTargetName": (
            getDefaultTargetName,
            "getDefaultTargetName\nنام تحلیلی رایانهٔ "
            "پیش‌فرض؛ پیش‌فرض کارخانه TargetPC1 است و "
            "Stored صفر است.\n"
            "مثال: h=getDefaultTargetName();"
            " s=length(h.FactoryDefaultName);",
            (-1, 1)),
    }

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
