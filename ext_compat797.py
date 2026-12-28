# -*- coding: utf-8 -*-
"""گام ۷۹۷ — سازگاری Simulink PLC Coder (لاین ۱):
نقص‌های D1 تا D8 گام ۷۹۴ (fuzz794-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz794؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۷۹۴ عیناً حفظ
می‌شود: هر مقدار آن سبد (طول و برگ و عمق مسیر و کد و
چک‌سام و پیش‌فرض مستند و صفرهای Generated و NumFiles و
Opened و Changed و Imported و Applied و Loaded و
Cleared و NumBlocks و NumTypes) بی‌تغییر ماند و فقط
رفتار واقعیِ قابل‌سنجش و میدان‌های صادقانه افزوده شد.
۲ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۲ پیش از ساخت
در برابر mr.BUILTINS با جمع کل ۶۳۹۳ راستی‌آزمایی شد و
جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۲ است؛ هر دو همان نام‌های سادهٔ مستند
ساخته‌نشدهٔ کاتالوگ گام ۷۹۴‌اند): plccoderdemos و
plcgeneraterunnertb. overrideها ۸ تاست: هر ۸ نام گام
۷۹۴. هیچ موفقیتی جعل نشد: Generated و NumFiles و
Opened و Changed و Imported و Applied و Loaded و
Cleared و NumBlocks و NumTypes و NumDemos و Stored و
StoredTypes همیشه صفرند و هیچ کد Structured Text یا
نردبانی (L5X) ساخته، هیچ فایلی نوشته یا خوانده یا
وارد، هیچ پنجره و کتابخانه و صفحهٔ نمونه‌ای گشوده و
هیچ ترجیح و گزینه و گونه‌ای نشانده یا بار یا پاک و
هیچ تست‌بنچی ساخته نمی‌شود.
D1 نیمه‌بسته: هر ۸ نام گام ۷۹۴ میدان Message علت
انجام‌نشدن و وجود واقعی فایل مدل یا فایل ورودی روی
دیسک (ModelFileExists برای ‎.slx و ‎.mdl و FileExists)
و مسیرهای برنامه‌ریزی‌شده و وجود واقعی آن‌ها دارند
(PlannedFile و PlannedFileExists و OutputDirExists و
PlannedModel و PlannedModelFileExists) و
plcimportladder با خروجی چندگانه شکل مستند
‎[mdlName,mdlLib,busScript] را واقعاً می‌دهد (هر سه
متن تهی صادقانه، چون مدلی ساخته نشد)؛ تک‌خروجی‌ها
همچنان ساختارند نه cell array نام فایل‌های
plcgeneratecode یا مقدار خوانده‌شدهٔ plccoderpref یا
currentState گزینهٔ نردبانی و سنجاق ماند.
D2 نیمه‌بسته: plcgeneratecode وجود واقعی فایل مدل
ریشه و فایل برنامه‌ریزی‌شدهٔ plcsrc و پوشهٔ آن را
می‌سنجد؛ هیچ کد Structured Text یا L5X واقعی ساخته و
فایلی نوشته نمی‌شود و Generated و NumFiles صفر ماندند
و سنجاق ماند.
D3 نیمه‌بسته: plcopenconfigset ریشهٔ مدل و وجود واقعی
فایل آن را می‌سنجد؛ هیچ پنجرهٔ Configuration
Parameters واقعی‌ای گشوده و مدل واقعی خوانده نمی‌شود
و Opened صفر ماند و سنجاق ماند.
D4 نیمه‌بسته: plccoderpref پیش‌فرض کارخانهٔ مستند را
به صورت متن واقعی دارد (DefaultIde برابر codesys23) و
Stored صفر صادقانه است؛ هیچ ترجیحی نشانده و حالتی نگه
داشته نمی‌شود و نشاندن و خواندن پس از آن مقدار نشانده
را برنمی‌گرداند و Changed صفر ماند و سنجاق ماند.
D5 نیمه‌بسته: plcimportladder وجود واقعی فایل ورودی و
پسوند L5X آن (IsL5X) و مدل برنامه‌ریزی‌شده و وجود
واقعی فایل آن را می‌سنجد و خروجی سه‌گانهٔ مستند را با
متن‌های تهی صادقانه می‌دهد؛ هیچ فایل L5X واقعی‌ای
خوانده و مدل سیمولینکی ساخته نمی‌شود و Imported صفر
ماند و سنجاق ماند.
D6 نیمه‌بسته: plcladderlib نام کتابخانه را به صورت متن
واقعی و plcloadtypes و plccleartypes میدان StoredTypes
صفر صادقانه دارند؛ هیچ کتابخانه‌ای گشوده و هیچ گونه‌ای
بار یا پاک نمی‌شود و Opened و Loaded و Cleared و
NumBlocks و NumTypes صفر ماندند و سنجاق ماند.
D7 نیمه‌بسته: plcladderoption گزینه و مقدار را به صورت
متن واقعی (Option و Value) و وجود واقعی فایل مدل ریشه
را دارد؛ هیچ گزینهٔ FastSim یا Animation واقعی‌ای بر
مدل نشانده نمی‌شود و Applied صفر ماند و سنجاق ماند.
D8 نیمه‌بسته: دو نام سادهٔ مستند مانده ساخته شد؛ صورت
جمع plcladderoptions (در یک مثال رسمی، در برابر مفرد
plcladderoption در See Also) نیست و سنجاق ماند.
حدس‌های برچسب‌خورده: فایل برنامه‌ریزی‌شدهٔ
plcgeneratecode به صورت ‎plcsrc/<base>.exp، متن‌های تهی
خروجی سه‌گانهٔ plcimportladder به جای نام مدل و
کتابخانه و اسکریپت واقعی، قرارداد آرگومان
plcgeneraterunnertb (یک متن سامانه؛ در منابع رسمی فقط
در فهرست See Also دیده شد) و تست‌بنچ برنامه‌ریزی‌شدهٔ
آن با پسوند ‎_tb کنار برگ سامانه، قرارداد بی‌آرگومان
plccoderdemos (نمونه‌های محصول)، و میدان‌های شبیه‌سازی
Message و ModelFileExists و PlannedFile و
PlannedFileExists و OutputDirExists و ModelRoot و
DefaultIde و Stored و FileExists و IsL5X و
PlannedModel و PlannedModelFileExists و Library و
StoredTypes و Option و Value و NumDemos و
PlannedTestBench و PlannedTestBenchExists. هیچ معنای
ساختگی تمام‌بسته اعلام نشد و هیچ D تمام‌بسته نیست؛ هر
هشت نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    multi_out = H["multi_out"]
    cat = "Simulink PLC Coder"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    NO_ENGINE = ("no Simulink PLC Coder engine is "
                 "available; no code was generated")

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

    def text_arg(name, v, what="سامانه"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def leaf_of(path):
        return path.replace("\\", "/").rsplit("/", 1)[-1]

    def base_of(path):
        leaf = leaf_of(path)
        if "." in leaf[1:]:
            return leaf.rsplit(".", 1)[0]
        return leaf

    def root_of(path):
        return path.replace("\\", "/").split("/")[0]

    def model_file_exists(model):
        if not model:
            return 0
        return int(any(os.path.isfile(model + ext)
                       for ext in (".slx", ".mdl")))

    def file_exists(path):
        return int(bool(path) and os.path.isfile(path))

    def checksum(s):
        return sum(ord(c) for c in s)

    # ---------- overrides (D1-D7) ----------
    def plcgeneratecode(it, a):
        obj = ORIG["plcgeneratecode"](it, a)
        path = obj.data[0][0]["Path"]
        planned = "plcsrc/" + base_of(path) + ".exp"
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelFileExists": sc(
                model_file_exists(root_of(path))),
            "PlannedFile": planned,
            "PlannedFileExists": sc(
                file_exists(planned)),
            "OutputDirExists": sc(
                os.path.isdir("plcsrc"))})

    def plcopenconfigset(it, a):
        obj = ORIG["plcopenconfigset"](it, a)
        path = obj.data[0][0]["Path"]
        root = root_of(path)
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelRoot": root,
            "ModelFileExists": sc(
                model_file_exists(root))})

    def plccoderpref(it, a):
        obj = ORIG["plccoderpref"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "DefaultIde": "codesys23",
            "Stored": sc(0)})

    def plcimportladder(it, a):
        obj = ORIG["plcimportladder"](it, a)
        fname = obj.data[0][0]["File"]
        planned = base_of(fname)
        augment(obj, {
            "Message": NO_ENGINE,
            "FileExists": sc(file_exists(fname)),
            "IsL5X": sc(
                fname.lower().endswith(".l5x")),
            "PlannedModel": planned,
            "PlannedModelFileExists": sc(
                model_file_exists(planned))})
        if it._nout_stack[-1] >= 2:
            # documented [mdlName, mdlLib, busScript];
            # all honestly empty, no model was built
            return multi_out(it, ["", "", ""])
        return obj

    def plcladderlib(it, a):
        obj = ORIG["plcladderlib"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "Library": "plcladderlib"})

    def plcladderoption(it, a):
        obj = ORIG["plcladderoption"](it, a)
        path = obj.data[0][0]["Path"]
        return augment(obj, {
            "Message": NO_ENGINE,
            "Option": text_of(a[1]) or "",
            "Value": text_of(a[2]) or "",
            "ModelFileExists": sc(
                model_file_exists(root_of(path)))})

    def plcloadtypes(it, a):
        obj = ORIG["plcloadtypes"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "StoredTypes": sc(0)})

    def plccleartypes(it, a):
        obj = ORIG["plccleartypes"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "StoredTypes": sc(0)})

    # ---------- new plain names (D8) ----------
    def plccoderdemos(it, a):
        name = "plccoderdemos"
        if a:
            err(name, "آرگومان نمی‌گیرد")
        return struct({
            "Type": name,
            "NumArgs": sc(0),
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(name)),
            "NumDemos": sc(0), "Opened": sc(0),
            "Simulated": sc(1)})

    def plcgeneraterunnertb(it, a):
        name = "plcgeneraterunnertb"
        if len(a) != 1:
            err(name, "یک مسیر سامانه لازم است")
        path = text_arg(name, a[0])
        leaf = leaf_of(path)
        planned = leaf + "_tb"
        return struct({
            "Type": name, "Path": path,
            "NumArgs": sc(1),
            "PathLength": sc(len(path)),
            "PathDepth": sc(path.count("/")),
            "LeafLength": sc(len(leaf)),
            "ModelFileExists": sc(
                model_file_exists(root_of(path))),
            "PlannedTestBench": planned,
            "PlannedTestBenchExists": sc(
                model_file_exists(planned)),
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(path)),
            "Generated": sc(0), "NumFiles": sc(0),
            "Simulated": sc(1)})

    OVERRIDES = {
        "plcgeneratecode": (plcgeneratecode, (1, 1)),
        "plcopenconfigset": (plcopenconfigset, (1, 1)),
        "plccoderpref": (plccoderpref, (-1, 1)),
        "plcimportladder": (plcimportladder, (-1, 3)),
        "plcladderlib": (plcladderlib, (0, 1)),
        "plcladderoption": (plcladderoption, (3, 1)),
        "plcloadtypes": (plcloadtypes, (0, 1)),
        "plccleartypes": (plccleartypes, (0, 1)),
    }
    NEW = {
        "plccoderdemos": (
            plccoderdemos,
            "plccoderdemos\nنمونه‌های تحلیلی محصول "
            "Simulink PLC Coder؛ صفحه‌ای گشوده نمی‌شود و "
            "Opened صفر است.\n"
            "مثال: h=plccoderdemos(); s=h.NumDemos;",
            (0, 1)),
        "plcgeneraterunnertb": (
            plcgeneraterunnertb,
            "plcgeneraterunnertb\nتست‌بنچ تحلیلی رانر "
            "نردبانی؛ تست‌بنچی ساخته نمی‌شود و Generated "
            "صفر است.\n"
            "مثال: h=plcgeneraterunnertb('demo797');"
            " s=h.Generated;", (1, 1)),
    }

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
