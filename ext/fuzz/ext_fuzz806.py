"""گام ۸۰۶ — هستهٔ Simulink Code Inspector (لاین ۲).

Simulink Code Inspector در PHASES-fa.md و DOCS-fa.md
صفر بار آمده و هرگز ساخته نشده بود. دوازده نام سادهٔ
مستند از صفحه‌ها و مثال رسمی MathWorks شمرده شد:
slciadvisor و checkCompatibility و setTopModel و
setCodeFolder و setCodePlacement و setReportFolder و
setShowReport و setGenerateCode و
fixIncompatibilities و setFollowModelLinks و
setTerminateOnIncompatibility و inspect. یازده نام
نخست غایب و inspect از پیش حاضر بود؛ غیبت هر یازده
نام پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۴۱۶ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۸ است) و چون از
آستانهٔ هشت گذشت، Requirements Toolbox و Simulink
Check و DO Qualification Kit سنجیده نشدند. این گام
هشت نام هسته را می‌سازد و سه نام مستند دیگر غایب و
در مانده‌اند و ساخته نشدند: fixIncompatibilities و
setFollowModelLinks و setTerminateOnIncompatibility.
قراردادها از مستندات رسمی MathWorks:
slciadvisor('model_name') نشست SLCI Advisor را برای
مدل باز می‌کند؛ checkCompatibility(cfgObj
[,'DisplayResults',value]) سازگاری مدل با بازرسی کد
را می‌سنجد و نتیجه برمی‌گرداند؛ setTopModel(cfgObj,
flag) مدل را مدل سطح‌بالا می‌نشاند؛
setCodeFolder(cfgObj,folder) و
setCodePlacement(cfgObj,placement) جای کد ساخته‌شده
را مشخص می‌کنند؛ setReportFolder(cfgObj,folder)
پوشهٔ گزارش بازرسی و setShowReport(cfgObj,flag)
گشودن خودکار گزارش و setGenerateCode(cfgObj,flag)
تولید کد پیش از بازرسی را می‌نشانند. نام نقطه‌دار
(slci.Configuration) شبیه‌سازی نشد. موتور واقعی
نیست: هیچ نشست مشاوری گشوده نمی‌شود، هیچ سازگاری و
بازرسی‌ای اجرا نمی‌شود، هیچ کدی تولید و هیچ گزارشی
نوشته و گشوده نمی‌شود و Opened و Checked و
Inspected و Generated و ReportShown و NumPass و
NumWarn و NumFail همیشه صفرند و هیچ موفقیتی جعل
نشد؛ هستهٔ واقعی حالت و رجیستری درحافظه است:
نشاندن‌ها واقعاً در رجیستری این فرایند ذخیره
می‌شوند (Stored یک و NumSettings شمار تنظیم‌های
همان پیکربندی) و checkCompatibility همان رجیستری
را می‌خواند (HasConfig و NumSettings)، با Simulated
یک. این مرز در D1 تا D8 fuzz806-fa.md ثبت است.
سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Simulink Code Inspector"
    REGISTRY = {}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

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

    def parts(path):
        depth = path.count("/")
        leaf = path.rsplit("/", 1)[-1]
        return leaf, depth

    def checksum(s):
        return sum(ord(c) for c in s)

    def store(cfg, key, value):
        REGISTRY.setdefault(cfg, {})[key] = value
        return len(REGISTRY[cfg])

    def slciadvisor(it, a):
        if len(a) != 1:
            err("slciadvisor", "نام مدل لازم است")
        model = text("slciadvisor", a[0], "مدل")
        return struct({
            "Type": "slciadvisor", "Model": model,
            "NumArgs": sc(1),
            "ModelLength": sc(len(model)),
            "Checksum": sc(checksum(model)),
            "Opened": sc(0), "NumChecks": sc(0),
            "Simulated": sc(1)})

    def checkCompatibility(it, a):
        if len(a) < 1:
            err("checkCompatibility",
                "پیکربندی لازم است")
        cfg = handle("checkCompatibility", a[0])
        opts = pairs("checkCompatibility", a[1:])
        settings = REGISTRY.get(cfg, {})
        disp = opts.get("DisplayResults", "")
        return struct({
            "Type": "checkCompatibility",
            "NumArgs": sc(len(a)),
            "CfgLength": sc(len(cfg)),
            "NumOptions": sc(len(opts)),
            "HasDisplayResults": sc(
                "DisplayResults" in opts),
            "DisplayResultsLength": sc(len(disp)),
            "HasConfig": sc(cfg in REGISTRY),
            "NumSettings": sc(len(settings)),
            "Checksum": sc(checksum(cfg + disp)),
            "Checked": sc(0), "Inspected": sc(0),
            "NumPass": sc(0), "NumWarn": sc(0),
            "NumFail": sc(0), "Simulated": sc(1)})

    def bool_setter(name, key, zero):
        def fn(it, a):
            if len(a) != 2:
                err(name, "پیکربندی و پرچم لازم است")
            cfg = handle(name, a[0])
            val = flag(name, a[1])
            n = store(cfg, key, val)
            d = {"Type": name, "NumArgs": sc(2),
                 "CfgLength": sc(len(cfg)),
                 "Value": sc(val),
                 "Checksum": sc(checksum(cfg) + val),
                 "Stored": sc(1), "NumSettings": sc(n)}
            for f in zero:
                d[f] = sc(0)
            d["Simulated"] = sc(1)
            return struct(d)
        return fn

    def text_setter(name, key, zero):
        def fn(it, a):
            if len(a) != 2:
                err(name, "پیکربندی و مقدار لازم است")
            cfg = handle(name, a[0])
            val = text(name, a[1], "مقدار")
            leaf, depth = parts(val)
            n = store(cfg, key, val)
            d = {"Type": name, "NumArgs": sc(2),
                 "CfgLength": sc(len(cfg)),
                 "ValueLength": sc(len(val)),
                 "PathDepth": sc(depth),
                 "LeafLength": sc(len(leaf)),
                 "Checksum": sc(checksum(cfg + val)),
                 "Stored": sc(1), "NumSettings": sc(n)}
            for f in zero:
                d[f] = sc(0)
            d["Simulated"] = sc(1)
            return struct(d)
        return fn

    setTopModel = bool_setter(
        "setTopModel", "TopModel", ("Inspected",))
    setCodeFolder = text_setter(
        "setCodeFolder", "CodeFolder", ("Inspected",))
    setCodePlacement = text_setter(
        "setCodePlacement", "CodePlacement",
        ("Inspected",))
    setReportFolder = text_setter(
        "setReportFolder", "ReportFolder",
        ("ReportWritten",))
    setShowReport = bool_setter(
        "setShowReport", "ShowReport", ("ReportShown",))
    setGenerateCode = bool_setter(
        "setGenerateCode", "GenerateCode",
        ("Generated",))

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["slciadvisor"] = reg(
        "slciadvisor", slciadvisor,
        "گشودن تحلیلی SLCI Advisor؛ نشستی گشوده "
        "نمی‌شود.",
        "h=slciadvisor('model806'); s=h.Opened;",
        (1, 1))
    FNS["checkCompatibility"] = reg(
        "checkCompatibility", checkCompatibility,
        "سنجش تحلیلی سازگاری؛ سازگاری‌ای سنجیده "
        "نمی‌شود.",
        "h=checkCompatibility('cfg806',"
        "'DisplayResults','None'); s=h.Checked;",
        (-1, 1))
    FNS["setTopModel"] = reg(
        "setTopModel", setTopModel,
        "نشاندن مدل سطح‌بالا در رجیستری؛ بازرسی‌ای "
        "نمی‌شود.",
        "h=setTopModel('cfg806',1); s=h.Stored;",
        (2, 1))
    FNS["setCodeFolder"] = reg(
        "setCodeFolder", setCodeFolder,
        "نشاندن پوشهٔ کد در رجیستری؛ کدی خوانده "
        "نمی‌شود.",
        "h=setCodeFolder('cfg806','code806');"
        " s=h.Stored;", (2, 1))
    FNS["setCodePlacement"] = reg(
        "setCodePlacement", setCodePlacement,
        "نشاندن جای کد در رجیستری؛ کدی خوانده "
        "نمی‌شود.",
        "h=setCodePlacement('cfg806','place806');"
        " s=h.Stored;", (2, 1))
    FNS["setReportFolder"] = reg(
        "setReportFolder", setReportFolder,
        "نشاندن پوشهٔ گزارش در رجیستری؛ گزارشی "
        "نوشته نمی‌شود.",
        "h=setReportFolder('cfg806','report806');"
        " s=h.Stored;", (2, 1))
    FNS["setShowReport"] = reg(
        "setShowReport", setShowReport,
        "نشاندن گشودن گزارش در رجیستری؛ گزارشی "
        "گشوده نمی‌شود.",
        "h=setShowReport('cfg806',0); s=h.Stored;",
        (2, 1))
    FNS["setGenerateCode"] = reg(
        "setGenerateCode", setGenerateCode,
        "نشاندن تولید کد در رجیستری؛ کدی تولید "
        "نمی‌شود.",
        "h=setGenerateCode('cfg806',1); s=h.Stored;",
        (2, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
