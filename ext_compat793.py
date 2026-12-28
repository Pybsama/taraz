# -*- coding: utf-8 -*-
"""گام ۷۹۳ — سازگاری Simulink Design Verifier (لاین ۱):
نقص‌های D1 تا D8 گام ۷۹۰ (fuzz790-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz790؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۷۹۰ عیناً حفظ
می‌شود: هر مقدار آن سبد (طول و برگ و عمق مسیر و پرچم و
چک‌سام و پیش‌فرض‌های مستند و صفرهای Status و Analyzed و
Checked و Compatible و Created و Merged و Logged و Ran و
Coverage و Extracted) بی‌تغییر ماند و فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد. ۹ نام تازهٔ
مستند رسمی MathWorks (غیبت هر ۹ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۶۳۷۶ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۹
است؛ هر نه همان نام‌های سادهٔ مستند ساخته‌نشدهٔ کاتالوگ
گام ۷۹۰‌اند): sldvreport و sldvruntestopts و
sldvharnessopts و sldvmakefilter و sldvgencov و
sldvgenspreadsheet و sldvtimer و sldvmergedata و
sldvruncgvtest. overrideها ۸ تاست: هر ۸ نام گام ۷۹۰.
هیچ موفقیتی جعل نشد: Status و Analyzed و Checked و
Compatible و Created و Merged و Logged و Ran و Coverage
و Extracted و Generated و FilterCreated و MergedData و
Elapsed همیشه صفرند و هیچ تحلیل صوری رانده، هیچ مدل یا
هارنس یا گزارش یا فیلتر یا صفحه‌گسترده‌ای ساخته یا ادغام
یا شبیه‌سازی و هیچ سیگنالی لاگ نمی‌شود و هیچ نتیجهٔ
تحلیل (مورد آزمون و اثبات ویژگی و خطای طراحی) ساخته
نمی‌شود.
D1 نیمه‌بسته: runnerها و sldvcompat و sldvmakeharness و
sldvmergeharness و sldvlogsignals و sldvruntest و
sldvextract میدان Message علت انجام‌نشدن و وجود واقعی
فایل مدل روی دیسک (ModelFileExists برای ‎.slx و ‎.mdl) و
مسیرهای برنامه‌ریزی‌شده و وجود واقعی آن‌ها دارند
(PlannedHarness و HarnessFileExists و PlannedResultsDir
و ResultsDirExists و ExistingHarnesses و
NewModelFileExists) و sldvrun با دو خروجی شکل مستند
‎[status,files] را واقعاً می‌دهد (status صفر صادقانه و
files متن تهی صادقانه، چون فایلی ساخته نشد)؛ تک‌خروجی‌ها
همچنان ساختارند نه status عددی یا مسیر فایل هارنس یا
دادهٔ لاگ مستند و سنجاق ماند.
D2 نیمه‌بسته: sldvrun وجود واقعی فایل مدل و پوشهٔ نتایج
برنامه‌ریزی‌شده و وجود واقعی آن را می‌سنجد؛ هیچ تحلیل
صوری واقعی (تولید آزمون و اثبات ویژگی و کشف خطای طراحی)
رانده نمی‌شود و Status و Analyzed صفر ماندند و سنجاق
ماند.
D3 نیمه‌بسته: sldvcompat وجود واقعی فایل مدل را
می‌سنجد؛ هیچ مدل واقعی‌ای برای بلوک‌های ناسازگار سنجیده
نمی‌شود و Checked و Compatible صفر ماندند و سنجاق ماند.
D4 نیمه‌بسته: sldvmakeharness مسیر هارنس برنامه‌ریزی‌شده
‎<leaf>_harness و وجود واقعی فایل آن و
sldvmergeharness شمار هارنس‌های موجود روی دیسک
(ExistingHarnesses) را واقعاً می‌سنجند؛ هیچ مدل هارنسی
ساخته یا ادغام نمی‌شود و Created و Merged صفر ماندند و
سنجاق ماند.
D5 نیمه‌بسته: sldvlogsignals وجود واقعی فایل مدلِ ریشهٔ
مسیر را می‌سنجد؛ هیچ شبیه‌سازی‌ای رانده و مقادیر پورت
ورودی لاگ نمی‌شود و Logged و NumSignals صفر ماندند و
سنجاق ماند.
D6 نیمه‌بسته: sldvoptions پیش‌فرض‌های مستند را به صورت
متن واقعی دارد (Mode برابر TestGeneration و
ModelCoverageObjectives برابر ConditionDecision) و
Settable صفر صادقانه است و sldvruntestopts و
sldvharnessopts به صورت تحلیلی با شمار جفت‌های نام و
مقدار و Settable صفر ساخته شدند؛ شیء گزینه قابل تنظیم
نیست و انتساب Mode کد ModeCode را همگام نمی‌کند و سنجاق
ماند.
D7 نیمه‌بسته: sldvruntest وجود واقعی فایل مدل و پوشهٔ
نتایج برنامه‌ریزی‌شده و sldvextract وجود واقعی فایل مدل
تازه را می‌سنجند و sldvreport و sldvmakefilter و
sldvgencov و sldvgenspreadsheet و sldvtimer و
sldvmergedata و sldvruncgvtest به صورت تحلیلی با صفرهای
صادقانه ساخته شدند؛ هیچ مورد آزمونی شبیه‌سازی و پوششی
ثبت و مدل تازه و گزارش و فیلتر و صفحه‌گسترده‌ای ساخته
نمی‌شود و Ran و Coverage و Extracted و Generated صفر
ماندند و سنجاق ماند.
D8 نیمه‌بسته: نه نام سادهٔ مستند مانده ساخته شد؛ نحو
نقطه‌دار sldv.test و sldv.condition و Sldv.Options و
سطح‌های نقطه‌دار نامزدهای ردشدهٔ گام ۷۹۰ (sltest.* و
slreq.* و systemcomposer.* و matlabtest.*) نیست و سنجاق
ماند.
حدس‌های برچسب‌خورده: پوشهٔ نتایج برنامه‌ریزی‌شدهٔ
sldvrun و sldvruntest به صورت ‎sldv_output/<leaf>، متن
تهی خروجی دوم sldvrun به جای فهرست فایل‌های واقعی،
گزارش برنامه‌ریزی‌شدهٔ sldvreport با پسوند ‎_report.html
کنار پایهٔ فایل داده، فیلتر برنامه‌ریزی‌شدهٔ
sldvmakefilter با پسوند ‎_filter.cvf کنار نام مدل،
صفحه‌گستردهٔ برنامه‌ریزی‌شدهٔ sldvgenspreadsheet با
پسوند ‎_testcases.xlsx کنار پایهٔ فایل داده، قرارداد
جفت نام و مقدار sldvruntestopts و sldvharnessopts بدون
اعتبارسنجی نام ویژگی‌ها، قرارداد آرگومان sldvtimer
(حداکثر یک متن و Elapsed صفر) و sldvgencov و
sldvruncgvtest (مدل و حداکثر داده و گزینه)، و میدان‌های
شبیه‌سازی Message و ModelFileExists و PlannedHarness و
HarnessFileExists و PlannedResultsDir و ResultsDirExists
و ExistingHarnesses و NewModelFileExists و Mode و
ModelCoverageObjectives و Settable و DataFile و
DataFileExists و PlannedReport و ReportExists و
NumPairs و PlannedFilter و FilterExists و
FilterCreated و PlannedSpreadsheet و SpreadsheetExists
و Generated و Elapsed و NumFiles و ExistingFiles و
MergedData و HasData و HasOpts. هیچ معنای ساختگی
تمام‌بسته اعلام نشد و هیچ D تمام‌بسته نیست؛ هر هشت
نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    multi_out = H["multi_out"]
    cat = "Simulink Design Verifier"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    NO_ANALYSIS = ("no formal analysis was performed; "
                   "no Simulink Design Verifier engine "
                   "is available")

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

    def text_arg(name, v, what="مدل"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def present(name, v, what="گزینه"):
        if text_of(v) is not None:
            err(name, f"{what} متن نیست")
        try:
            return int(np.asarray(H["as_array"](v)).size > 0)
        except Exception:
            return 1

    def leaf_of(path):
        return path.replace("\\", "/").rsplit("/", 1)[-1]

    def base_of(path):
        leaf = leaf_of(path)
        if "." in leaf[1:]:
            return leaf.rsplit(".", 1)[0]
        return leaf

    def model_file_exists(model):
        if not model:
            return 0
        return int(any(os.path.isfile(model + ext)
                       for ext in (".slx", ".mdl")))

    def file_exists(path):
        return int(bool(path) and os.path.isfile(path))

    def planned_results(model):
        leaf = leaf_of(model)
        return "sldv_output/" + leaf if leaf else ""

    def checksum(s):
        return sum(ord(c) for c in s)

    # ---------- overrides (D1-D7) ----------
    def sldvoptions(it, a):
        obj = ORIG["sldvoptions"](it, a)
        return augment(obj, {
            "Mode": "TestGeneration",
            "ModelCoverageObjectives":
                "ConditionDecision",
            "Settable": sc(0)})

    def sldvrun(it, a):
        obj = ORIG["sldvrun"](it, a)
        model = obj.data[0][0]["Model"]
        planned = planned_results(model)
        augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(model)),
            "PlannedResultsDir": planned,
            "ResultsDirExists": sc(
                bool(planned) and os.path.isdir(planned))})
        if it._nout_stack[-1] >= 2:
            # documented [status, files]; status is the
            # honest 0 and files honestly empty, nothing
            # was analyzed or written
            return multi_out(it, [sc(0), ""])
        return obj

    def sldvcompat(it, a):
        obj = ORIG["sldvcompat"](it, a)
        model = obj.data[0][0]["Model"]
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(model))})

    def sldvmakeharness(it, a):
        obj = ORIG["sldvmakeharness"](it, a)
        model = obj.data[0][0]["Model"]
        planned = leaf_of(model) + "_harness"
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(model)),
            "PlannedHarness": planned,
            "HarnessFileExists": sc(
                model_file_exists(planned))})

    def sldvmergeharness(it, a):
        obj = ORIG["sldvmergeharness"](it, a)
        names = [text_of(v) or "" for v in a]
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ExistingHarnesses": sc(sum(
                model_file_exists(n) for n in names))})

    def sldvlogsignals(it, a):
        obj = ORIG["sldvlogsignals"](it, a)
        root = obj.data[0][0]["Path"].split("/")[0]
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(root))})

    def sldvruntest(it, a):
        obj = ORIG["sldvruntest"](it, a)
        model = obj.data[0][0]["Model"]
        planned = planned_results(model)
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(model)),
            "PlannedResultsDir": planned,
            "ResultsDirExists": sc(
                bool(planned) and os.path.isdir(planned))})

    def sldvextract(it, a):
        obj = ORIG["sldvextract"](it, a)
        path = obj.data[0][0]["Path"]
        root = path.split("/")[0]
        new = text_of(a[1]) if len(a) == 2 else ""
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(root)),
            "NewModelFileExists": sc(
                model_file_exists(new or ""))})

    # ---------- new plain names (D6-D8) ----------
    def sldvreport(it, a):
        name = "sldvreport"
        if not a or len(a) > 2:
            err(name, "فایل داده و حداکثر یک گزینه")
        data = text_arg(name, a[0], "فایل داده")
        has_opts = present(name, a[1]) \
            if len(a) == 2 else 0
        planned = base_of(data) + "_report.html"
        return struct({
            "Type": name, "DataFile": data,
            "NumArgs": sc(len(a)),
            "DataLength": sc(len(data)),
            "HasOpts": sc(has_opts),
            "DataFileExists": sc(file_exists(data)),
            "PlannedReport": planned,
            "ReportExists": sc(file_exists(planned)),
            "Message": NO_ANALYSIS,
            "Checksum": sc(checksum(data)),
            "Generated": sc(0), "Simulated": sc(1)})

    def make_opts(name):
        def fn(it, a):
            if len(a) % 2:
                err(name, "گزینه‌ها جفت نام و مقدارند")
            keys = []
            for i in range(0, len(a), 2):
                keys.append(text_arg(name, a[i], "ویژگی"))
            return struct({
                "Type": name,
                "NumArgs": sc(len(a)),
                "NumPairs": sc(len(keys)),
                "FirstKeyLength": sc(
                    len(keys[0]) if keys else 0),
                "Checksum": sc(checksum("".join(keys))),
                "Message": NO_ANALYSIS,
                "Settable": sc(0), "Simulated": sc(1)})
        return fn

    def sldvmakefilter(it, a):
        name = "sldvmakefilter"
        if not a or len(a) > 3:
            err(name, "مدل و حداکثر داده و فایل فیلتر")
        model = text_arg(name, a[0])
        has_data = present(name, a[1], "داده") \
            if len(a) >= 2 else 0
        planned = text_arg(name, a[2], "فایل فیلتر") \
            if len(a) == 3 else \
            leaf_of(model) + "_filter.cvf"
        return struct({
            "Type": name, "Model": model,
            "NumArgs": sc(len(a)),
            "ModelLength": sc(len(model)),
            "HasData": sc(has_data),
            "ModelFileExists": sc(
                model_file_exists(model)),
            "PlannedFilter": planned,
            "FilterExists": sc(file_exists(planned)),
            "Message": NO_ANALYSIS,
            "Checksum": sc(checksum(model)),
            "FilterCreated": sc(0), "Simulated": sc(1)})

    def make_model_data(name, done_field):
        def fn(it, a):
            if not a or len(a) > 3:
                err(name, "مدل و حداکثر داده و گزینه")
            model = text_arg(name, a[0])
            has_data = present(name, a[1], "داده") \
                if len(a) >= 2 else 0
            has_opts = present(name, a[2]) \
                if len(a) == 3 else 0
            return struct({
                "Type": name, "Model": model,
                "NumArgs": sc(len(a)),
                "ModelLength": sc(len(model)),
                "HasData": sc(has_data),
                "HasOpts": sc(has_opts),
                "ModelFileExists": sc(
                    model_file_exists(model)),
                "Message": NO_ANALYSIS,
                "Checksum": sc(checksum(model)),
                done_field: sc(0),
                "Coverage": sc(0), "Simulated": sc(1)})
        return fn

    def sldvgenspreadsheet(it, a):
        name = "sldvgenspreadsheet"
        if not a or len(a) > 2:
            err(name, "فایل داده و حداکثر یک گزینه")
        data = text_arg(name, a[0], "فایل داده")
        has_opts = present(name, a[1]) \
            if len(a) == 2 else 0
        planned = base_of(data) + "_testcases.xlsx"
        return struct({
            "Type": name, "DataFile": data,
            "NumArgs": sc(len(a)),
            "DataLength": sc(len(data)),
            "HasOpts": sc(has_opts),
            "DataFileExists": sc(file_exists(data)),
            "PlannedSpreadsheet": planned,
            "SpreadsheetExists": sc(
                file_exists(planned)),
            "Message": NO_ANALYSIS,
            "Checksum": sc(checksum(data)),
            "Generated": sc(0), "Simulated": sc(1)})

    def sldvtimer(it, a):
        name = "sldvtimer"
        if len(a) > 1:
            err(name, "حداکثر یک مدل")
        model = text_arg(name, a[0]) if a else ""
        return struct({
            "Type": name, "Model": model,
            "NumArgs": sc(len(a)),
            "HasModel": sc(bool(model)),
            "ModelLength": sc(len(model)),
            "ModelFileExists": sc(
                model_file_exists(model)),
            "Message": NO_ANALYSIS,
            "Checksum": sc(checksum(model)),
            "Elapsed": sc(0), "Simulated": sc(1)})

    def sldvmergedata(it, a):
        name = "sldvmergedata"
        if len(a) < 2:
            err(name, "دست‌کم دو فایل داده لازم است")
        files = [text_arg(name, v, "فایل داده")
                 for v in a]
        return struct({
            "Type": name,
            "NumArgs": sc(len(a)),
            "NumFiles": sc(len(files)),
            "ExistingFiles": sc(sum(
                file_exists(f) for f in files)),
            "TotalLength": sc(sum(len(f)
                                  for f in files)),
            "Message": NO_ANALYSIS,
            "Checksum": sc(checksum("".join(files))),
            "MergedData": sc(0), "Simulated": sc(1)})

    OVERRIDES = {
        "sldvoptions": (sldvoptions, (-1, 1)),
        "sldvrun": (sldvrun, (-1, 2)),
        "sldvcompat": (sldvcompat, (-1, 1)),
        "sldvmakeharness": (sldvmakeharness, (-1, 1)),
        "sldvmergeharness": (sldvmergeharness, (-1, 1)),
        "sldvlogsignals": (sldvlogsignals, (1, 1)),
        "sldvruntest": (sldvruntest, (-1, 1)),
        "sldvextract": (sldvextract, (-1, 1)),
    }
    NEW = {
        "sldvreport": (
            sldvreport,
            "sldvreport\nگزارش تحلیلی Design Verifier؛ "
            "گزارشی ساخته نمی‌شود و Generated صفر است.\n"
            "مثال: h=sldvreport('data793.mat');"
            " s=h.Generated;", (-1, 1)),
        "sldvruntestopts": (
            make_opts("sldvruntestopts"),
            "sldvruntestopts\nگزینه‌های تحلیلی اجرای "
            "آزمون؛ شیء قابل تنظیم نیست و Settable صفر "
            "است.\nمثال: h=sldvruntestopts();"
            " s=h.NumPairs;", (-1, 1)),
        "sldvharnessopts": (
            make_opts("sldvharnessopts"),
            "sldvharnessopts\nگزینه‌های تحلیلی ساخت "
            "هارنس؛ شیء قابل تنظیم نیست و Settable صفر "
            "است.\nمثال: h=sldvharnessopts();"
            " s=h.NumPairs;", (-1, 1)),
        "sldvmakefilter": (
            sldvmakefilter,
            "sldvmakefilter\nفیلتر تحلیلی پوشش؛ فیلتری "
            "ساخته نمی‌شود و FilterCreated صفر است.\n"
            "مثال: h=sldvmakefilter('demo793');"
            " s=h.FilterCreated;", (-1, 1)),
        "sldvgencov": (
            make_model_data("sldvgencov", "Generated"),
            "sldvgencov\nتولید تحلیلی پوشش؛ پوششی تولید "
            "نمی‌شود و Generated صفر است.\n"
            "مثال: h=sldvgencov('demo793');"
            " s=h.Generated;", (-1, 1)),
        "sldvgenspreadsheet": (
            sldvgenspreadsheet,
            "sldvgenspreadsheet\nصفحه‌گستردهٔ تحلیلی "
            "موردهای آزمون؛ صفحه‌ای ساخته نمی‌شود و "
            "Generated صفر است.\n"
            "مثال: h=sldvgenspreadsheet('data793.mat');"
            " s=h.Generated;", (-1, 1)),
        "sldvtimer": (
            sldvtimer,
            "sldvtimer\nزمان‌سنج تحلیلی Design "
            "Verifier؛ زمانی سنجیده نمی‌شود و Elapsed "
            "صفر است.\nمثال: h=sldvtimer('demo793');"
            " s=h.Elapsed;", (-1, 1)),
        "sldvmergedata": (
            sldvmergedata,
            "sldvmergedata\nادغام تحلیلی داده‌های "
            "Design Verifier؛ ادغامی انجام نمی‌شود و "
            "MergedData صفر است.\n"
            "مثال: h=sldvmergedata('a793.mat',"
            "'b793.mat'); s=h.NumFiles;", (-1, 1)),
        "sldvruncgvtest": (
            make_model_data("sldvruncgvtest", "Ran"),
            "sldvruncgvtest\nاجرای تحلیلی آزمون کد "
            "تولیدشده؛ آزمونی رانده نمی‌شود و Ran صفر "
            "است.\nمثال: h=sldvruncgvtest('demo793');"
            " s=h.Ran;", (-1, 1)),
    }

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
