# -*- coding: utf-8 -*-
"""گام ۸۰۵ — سازگاری Embedded Coder (لاین ۱):
نقص‌های D1 تا D8 گام ۸۰۲ (fuzz802-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz802؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۸۰۲ عیناً حفظ
می‌شود: هر مقدار آن سبد (نام و مشخصه و طول و برگ و عمق
مسیر و چک‌سام و صفرهای Built و Generated و Packaged و
Compiled و Linked و Rebuilt و NumLibraries و NumFiles
و NumProducts و Added و NumSignals و Known و
ValueLength) بی‌تغییر ماند و فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد.
۱۴ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۱۴ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۴۱۶ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۱۴ است؛ هر چهارده همان نام‌های سادهٔ مستند
ساخته‌نشدهٔ کاتالوگ گام ۸۰۲‌اند و مستندبودنشان در
فهرست توابع رسمی MathWorks برای Embedded Coder دوباره
وریفای شد): getFunction و setFunction و removeSignal
و setSignal و setState و getDataStore و setDataStore
و getInport و getOutport و getModelParameter و
getDataDefault و getFunctionDefault و
setFunctionDefault و getDeploymentType. overrideها ۸
تاست: هر ۸ نام گام ۸۰۲. هیچ موفقیتی جعل نشد: Built و
Generated و Packaged و Compiled و Linked و Rebuilt و
NumLibraries و NumFiles و NumProducts و Added و
Removed و NumSignals و Known و ValueLength و Applied
و Stored همیشه صفرند و هیچ کد واقعی‌ای ساخته یا
تولید یا بسته‌بندی یا کامپایل یا پیوند یا بازساخته
نمی‌شود، هیچ کتابخانه‌ای ساخته نمی‌شود و هیچ سیگنالی
به نگاشت کد افزوده یا از آن حذف و هیچ پیکربندی‌ای
خوانده یا نشانده نمی‌شود.
D1 نیمه‌بسته: هر ۸ نام گام ۸۰۲ میدان Message علت
انجام‌نشدن و متن‌های واقعی یا وجود واقعی روی دیسک
دارند (ModelFileExists و PathExists و PackType و
FileName و BuildMethod و BuildVariant و IsNumericPort
و Property و IsDocumentedProperty) و خواننده‌های تازه
نیز Property واقعی و IsDocumentedProperty دارند؛
تک‌خروجی‌ها همچنان ساختارند نه مقدار واقعی پیکربندی
و Known و ValueLength صفر ماندند و سنجاق ماند.
D2 نیمه‌بسته: slbuild وجود واقعی فایل مدل ‎.slx یا
‎.mdl روی دیسک را می‌سنجد (ModelFileExists)؛ هیچ کد
واقعی‌ای ساخته یا تولید نمی‌شود و Built و Generated
صفر ماندند و سنجاق ماند.
D3 نیمه‌بسته: packNGo وجود واقعی مسیر روی دیسک و متن
واقعی گزینه‌های packType و fileName را دارد؛ هیچ ZIP
واقعی‌ای از کد ساخته‌شده نوشته نمی‌شود و Packaged و
NumFiles صفر ماندند و سنجاق ماند.
D4 نیمه‌بسته: codebuild وجود واقعی مسیر و متن واقعی
گزینه‌های BuildMethod و BuildVariant را دارد؛ هیچ کد
واقعی‌ای کامپایل یا پیوند داده نمی‌شود و Compiled و
Linked و NumProducts صفر ماندند و سنجاق ماند.
D5 نیمه‌بسته: rtwrebuild وجود واقعی فایل مدل را
می‌سنجد؛ هیچ کد ساخته‌شدهٔ واقعی‌ای بازساخته نمی‌شود
و Rebuilt و Built صفر ماندند و سنجاق ماند.
D6 نیمه‌بسته: rtw_precompile_libs وجود واقعی فایل
مدل را می‌سنجد؛ هیچ کتابخانهٔ واقعی‌ای ساخته نمی‌شود
و Built و NumLibraries صفر ماندند و سنجاق ماند.
D7 نیمه‌بسته: addSignal گونهٔ واقعی دستهٔ درگاه را
می‌سنجد (IsNumericPort و IsTextPort) و removeSignal
تازه نیز همان را دارد؛ هیچ سیگنالی به نگاشت کد واقعی
افزوده یا از آن حذف نمی‌شود و Added و Removed و
NumSignals صفر ماندند و سنجاق ماند.
D8 نیمه‌بسته: هر چهارده نام سادهٔ مستند مانده ساخته
شد و getDeploymentType نوع استقرار پیش‌فرض مستند را
به صورت متن واقعی دارد
(DocumentedDefaultDeploymentType برابر Automatic،
بی‌ادعای شناخت نوع استقرار مدل) و getState میدان‌های
Message و Property و IsDocumentedProperty را دارد؛
هیچ پیکربندی واقعی‌ای خوانده یا نشانده نمی‌شود
(Known و ValueLength و Applied و Stored صفرند و
نشاندن و سپس خواندن چیزی را نگه نمی‌دارد) و سنجاق
ماند؛ setDeploymentType و setInport و setOutport و
setModelParameter و setDataDefault مستند همچنان
ساخته نشده‌اند.
حدس‌های برچسب‌خورده: قرارداد آرگومان هر چهارده نام
تازه (در مستندات رسمی روش‌های شیء نگاشت کد
coder.mapping.api.CodeMapping با آرگومان نخست شیء
نگاشت؛ این‌جا متن یا عدد یا ساختار دارای Name و شیء
نقطه‌داری شبیه‌سازی نشد)، الزام دست‌کم یک جفت
نام-مقدار در نشاننده‌ها، فهرست ویژگی‌های مستند
IsDocumentedProperty، و میدان‌های شبیه‌سازی Message
و ModelFileExists و PathExists و PackType و FileName
و BuildMethod و BuildVariant و IsNumericPort و
IsTextPort و Property و IsDocumentedProperty و
DocumentedDefaultDeploymentType و Applied و Stored و
Removed. هیچ معنای ساختگی تمام‌بسته اعلام نشد و هیچ
D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Embedded Coder"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    NO_ENGINE = ("no Embedded Coder engine is "
                 "available; no code was generated, "
                 "built, packaged or configured")
    DOC_PROPS = ("StorageClass", "Identifier",
                 "MeasurementService", "GetFunction",
                 "SetFunction", "StructName", "Owner",
                 "HeaderFile", "DefinitionFile",
                 "MemorySection",
                 "FunctionCustomizationTemplate")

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

    def handle(name, v, what="دسته"):
        if isinstance(v, StructArray):
            d = v.data[0][0]
            nm = d.get("Name")
            if isinstance(nm, str) and nm:
                return nm, 1
            return what, len(d)
        t = text_of(v)
        if t:
            return t, 1
        arr = np.asarray(v, dtype=float)
        if arr.size == 0:
            err(name, f"{what} لازم است")
        return "", int(arr.size)

    def pairs(name, a):
        if len(a) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(a), 2):
            k = text_arg(name, a[i], "نام گزینه")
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

    def port_kinds(v):
        is_text = text_of(v) is not None
        is_struct = isinstance(v, StructArray)
        return (int(not is_text and not is_struct),
                int(is_text))

    # ---------- overrides (D1-D8) ----------
    def slbuild(it, a):
        obj = ORIG["slbuild"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelFileExists": sc(model_file_exists(
                obj.data[0][0]["Model"]))})

    def packNGo(it, a):
        obj = ORIG["packNGo"](it, a)
        opts = pairs("packNGo", a[1:])
        return augment(obj, {
            "Message": NO_ENGINE,
            "PathExists": sc(os.path.exists(
                obj.data[0][0]["Path"])),
            "PackType": opts.get("packType", ""),
            "FileName": opts.get("fileName", "")})

    def codebuild(it, a):
        obj = ORIG["codebuild"](it, a)
        opts = pairs("codebuild", a[1:])
        return augment(obj, {
            "Message": NO_ENGINE,
            "PathExists": sc(os.path.exists(
                obj.data[0][0]["Path"])),
            "BuildMethod": opts.get("BuildMethod", ""),
            "BuildVariant": opts.get(
                "BuildVariant", "")})

    def rtwrebuild(it, a):
        obj = ORIG["rtwrebuild"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelFileExists": sc(model_file_exists(
                obj.data[0][0]["Model"]))})

    def rtw_precompile_libs(it, a):
        obj = ORIG["rtw_precompile_libs"](it, a)
        return augment(obj, {
            "Message": NO_ENGINE,
            "ModelFileExists": sc(model_file_exists(
                obj.data[0][0]["Model"]))})

    def addSignal(it, a):
        obj = ORIG["addSignal"](it, a)
        numeric, textual = port_kinds(a[1])
        return augment(obj, {
            "Message": NO_ENGINE,
            "IsNumericPort": sc(numeric),
            "IsTextPort": sc(textual)})

    def _getter_override(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            prop = text_of(a[2]) if len(a) == 3 else ""
            return augment(obj, {
                "Message": NO_ENGINE,
                "Property": prop or "",
                "IsDocumentedProperty": sc(
                    prop in DOC_PROPS)})
        return fn

    getSignal = _getter_override("getSignal")
    getState = _getter_override("getState")

    # ---------- new plain names (D8) ----------
    def make_getter(name):
        def fn(it, a):
            if not 2 <= len(a) <= 3:
                err(name, "نگاشت کد و عنصر و ویژگی "
                          "اختیاری لازم است")
            cm, _ = handle(name, a[0], "cm")
            elem, nelem = handle(name, a[1], "element")
            prop = text_arg(name, a[2], "ویژگی") \
                if len(a) == 3 else ""
            return struct({
                "Type": name, "NumArgs": sc(len(a)),
                "CmLength": sc(len(cm)),
                "ElemLength": sc(len(elem)),
                "NumElems": sc(nelem),
                "PropLength": sc(len(prop)),
                "HasProp": sc(bool(prop)),
                "Property": prop,
                "IsDocumentedProperty": sc(
                    prop in DOC_PROPS),
                "Message": NO_ENGINE,
                "Checksum": sc(checksum(
                    cm + elem + prop)),
                "Known": sc(0), "ValueLength": sc(0),
                "Simulated": sc(1)})
        return fn

    def make_setter(name):
        def fn(it, a):
            if len(a) < 4:
                err(name, "نگاشت کد و عنصر و دست‌کم یک "
                          "جفت نام-مقدار لازم است")
            cm, _ = handle(name, a[0], "cm")
            elem, nelem = handle(name, a[1], "element")
            opts = pairs(name, a[2:])
            return struct({
                "Type": name, "NumArgs": sc(len(a)),
                "CmLength": sc(len(cm)),
                "ElemLength": sc(len(elem)),
                "NumElems": sc(nelem),
                "NumOptions": sc(len(opts)),
                "Message": NO_ENGINE,
                "Checksum": sc(checksum(
                    cm + elem + "".join(opts))),
                "Applied": sc(0), "Stored": sc(0),
                "Simulated": sc(1)})
        return fn

    def removeSignal(it, a):
        name = "removeSignal"
        if len(a) != 2:
            err(name, "نگاشت کد و دستهٔ درگاه لازم است")
        cm, _ = handle(name, a[0], "cm")
        port, nport = handle(name, a[1], "port")
        numeric, textual = port_kinds(a[1])
        return struct({
            "Type": name, "NumArgs": sc(2),
            "CmLength": sc(len(cm)),
            "PortLength": sc(len(port)),
            "NumPorts": sc(nport),
            "IsNumericPort": sc(numeric),
            "IsTextPort": sc(textual),
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(cm + port)),
            "Removed": sc(0), "NumSignals": sc(0),
            "Simulated": sc(1)})

    def getDeploymentType(it, a):
        name = "getDeploymentType"
        if len(a) != 1:
            err(name, "نگاشت کد لازم است")
        cm, _ = handle(name, a[0], "cm")
        return struct({
            "Type": name, "NumArgs": sc(1),
            "CmLength": sc(len(cm)),
            "DeploymentType": "",
            "DocumentedDefaultDeploymentType":
                "Automatic",
            "Message": NO_ENGINE,
            "Checksum": sc(checksum(cm)),
            "Known": sc(0), "ValueLength": sc(0),
            "Simulated": sc(1)})

    OVERRIDES = {
        "slbuild": (slbuild, (-1, 1)),
        "packNGo": (packNGo, (-1, 1)),
        "codebuild": (codebuild, (-1, 1)),
        "rtwrebuild": (rtwrebuild, (1, 1)),
        "rtw_precompile_libs": (
            rtw_precompile_libs, (2, 1)),
        "addSignal": (addSignal, (2, 1)),
        "getSignal": (getSignal, (-1, 1)),
        "getState": (getState, (-1, 1)),
    }
    GETTERS = ("getFunction getDataStore getInport "
               "getOutport getModelParameter "
               "getDataDefault "
               "getFunctionDefault").split()
    SETTERS = ("setFunction setSignal setState "
               "setDataStore "
               "setFunctionDefault").split()
    NEW = {}
    for nm in GETTERS:
        NEW[nm] = (
            make_getter(nm),
            f"{nm}\nخواندن تحلیلی پیکربندی نگاشت کد؛ "
            "پیکربندی‌ای شناخته نیست و Known صفر است.\n"
            f"مثال: h={nm}('cm805','elem805',"
            "'StorageClass'); s=h.Known;", (-1, 1))
    for nm in SETTERS:
        NEW[nm] = (
            make_setter(nm),
            f"{nm}\nنشاندن تحلیلی پیکربندی نگاشت کد؛ "
            "چیزی نشانده نمی‌شود و Applied صفر است.\n"
            f"مثال: h={nm}('cm805','elem805',"
            "'StorageClass','Auto'); s=h.Applied;",
            (-1, 1))
    NEW["removeSignal"] = (
        removeSignal,
        "removeSignal\nحذف تحلیلی سیگنال از نگاشت کد؛ "
        "سیگنالی حذف نمی‌شود و Removed صفر است.\n"
        "مثال: h=removeSignal('cm805',1);"
        " s=h.Removed;", (2, 1))
    NEW["getDeploymentType"] = (
        getDeploymentType,
        "getDeploymentType\nنوع استقرار تحلیلی مدل؛ "
        "پیش‌فرض مستند Automatic است و Known صفر "
        "است.\n"
        "مثال: h=getDeploymentType('cm805');"
        " s=length(h.DocumentedDefaultDeploymentType);",
        (1, 1))

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
