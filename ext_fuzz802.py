"""گام ۸۰۲ — هستهٔ Embedded Coder (لاین ۲).

نامزدها سنجیده شدند: Stateflow در گام ۶۶۶ و
SimEvents در گام ۶۶۲ و HDL Coder در گام ۶۷۸ بسته
بودند؛ Simulink Test و Powertrain Blockset فقط در
ردشدن‌های پیشین آمده‌اند؛ Aerospace Blockset و
Vehicle Dynamics Blockset و Simscape Fluids و
Simscape Driveline بیشتر بلاک‌اند و نام سادهٔ مستند
کافی ندادند؛ Simulink Desktop Real-Time فقط هفت نام
سادهٔ غایب داد (sldrtkernel و rtwho و
sldrtconfigset و createTimer و loadExecutable و
loadDriver و sldrtlib؛ stop و wait از پیش حاضرند و
SLDRT.run و RT.* نقطه‌دارند) و به آستانهٔ هشت
نرسید. Embedded Coder در PHASES-fa.md و DOCS-fa.md
صفر بار آمده و هرگز ساخته نشده بود. بیست‌ودو نام
سادهٔ مستند و غایب از صفحه‌های رسمی MathWorks شمرده
شد و این گام هشت نام هسته را می‌سازد: slbuild و
packNGo و codebuild و rtwrebuild و
rtw_precompile_libs و addSignal و getSignal و
getState. چهارده نام مستند دیگر غایب و در مانده‌اند
و ساخته نشدند: getFunction و setFunction و
removeSignal و setSignal و setState و getDataStore
و setDataStore و getInport و getOutport و
getModelParameter و getDataDefault و
getFunctionDefault و setFunctionDefault و
getDeploymentType. غیبت هر بیست‌ودو نام پیش از ساخت
در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام
بررسی ۶۴۰۳ بود و با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۸ است). قراردادها از
صفحه‌های رسمی MathWorks: slbuild(model[,buildSpec])
اجرای مستقل یا هدف مرجع مدل را می‌سازد؛
packNGo(buildInfo[,Name,Value]) کد ساخته‌شده را در
ZIP برای جابه‌جایی بسته‌بندی می‌کند؛
codebuild(buildFolder[,Name,Value]) کد ساخته‌شده را
کامپایل و پیوند می‌دهد؛ rtwrebuild(model) کد
ساخته‌شدهٔ مدل را بازمی‌سازد؛
rtw_precompile_libs(model,build_spec) کتابخانه‌های
مدل را بی‌ساختن خود مدل می‌سازد؛
addSignal(cm,portHandle) سیگنال خروجی بلاک را به
نگاشت کد مدل می‌افزاید؛ getSignal(cm,portHandle
[,property]) پیکربندی کد و کالیبراسیون سیگنال و
getState(cm,blockPath[,property]) همان را برای حالت
بلاک برمی‌گرداند. نام نقطه‌دار (coder.mapping.* و
RTW.* و coder.make.*) شبیه‌سازی نشد. موتور واقعی
نیست: هیچ کدی ساخته و کامپایل و بسته‌بندی و
بازساخته نمی‌شود، هیچ کتابخانه‌ای ساخته نمی‌شود و
هیچ سیگنالی به نگاشت افزوده و هیچ پیکربندی‌ای
خوانده نمی‌شود و Built و Generated و Packaged و
Compiled و Linked و Rebuilt و NumLibraries و
NumFiles و NumProducts و Added و NumSignals و
Known و ValueLength همیشه صفرند و هیچ موفقیتی جعل
نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ نام و مسیر و
جفت نام-مقدار و دستهٔ درگاه، با Simulated یک). این
مرز در D1 تا D8 fuzz802-fa.md ثبت است. سیم‌کشی با
glob خودکار ext_*.py در mr.py است؛ mr.py دست نخورد
و وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Embedded Coder"
    SPECS = ("StandaloneCoderTarget",
             "ModelReferenceSimTarget",
             "ModelReferenceCoderTarget",
             "CleanTopModel")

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

    def handle(name, v, what="دسته"):
        # cm / port handle: text, numeric, or struct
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
            k = text(name, a[i], "نام گزینه")
            v = text_of(a[i + 1])
            out[k] = v if v is not None else ""
        return out

    def parts(path):
        depth = path.count("/")
        leaf = path.rsplit("/", 1)[-1]
        if "." in leaf[1:]:
            base, ext = leaf.rsplit(".", 1)
        else:
            base, ext = leaf, ""
        return leaf, base, ext, depth

    def checksum(s):
        return sum(ord(c) for c in s)

    def slbuild(it, a):
        if not 1 <= len(a) <= 2:
            err("slbuild", "مدل و مشخصهٔ اختیاری لازم است")
        model = text("slbuild", a[0], "مدل")
        spec = text("slbuild", a[1],
                    "مشخصه") if len(a) == 2 else SPECS[0]
        return struct({
            "Type": "slbuild", "Model": model,
            "BuildSpec": spec, "NumArgs": sc(len(a)),
            "ModelLength": sc(len(model)),
            "SpecLength": sc(len(spec)),
            "IsKnownSpec": sc(spec in SPECS),
            "Checksum": sc(checksum(model + spec)),
            "Built": sc(0), "Generated": sc(0),
            "Simulated": sc(1)})

    def packNGo(it, a):
        if len(a) < 1:
            err("packNGo", "مسیر اطلاعات ساخت لازم است")
        path, _ = handle("packNGo", a[0], "buildInfo")
        if not path:
            err("packNGo", "مسیر متن لازم است")
        opts = pairs("packNGo", a[1:])
        leaf, base, ext, depth = parts(path)
        return struct({
            "Type": "packNGo", "Path": path,
            "NumArgs": sc(len(a)),
            "NumOptions": sc(len(opts)),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "IsHierarchical": sc(
                opts.get("packType") == "hierarchical"),
            "HasFileName": sc("fileName" in opts),
            "Checksum": sc(checksum(path)),
            "Packaged": sc(0), "NumFiles": sc(0),
            "Simulated": sc(1)})

    def codebuild(it, a):
        if len(a) < 1:
            err("codebuild", "پوشهٔ ساخت لازم است")
        path, _ = handle("codebuild", a[0], "buildInfo")
        if not path:
            err("codebuild", "مسیر متن لازم است")
        opts = pairs("codebuild", a[1:])
        leaf, base, ext, depth = parts(path)
        return struct({
            "Type": "codebuild", "Path": path,
            "NumArgs": sc(len(a)),
            "NumOptions": sc(len(opts)),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "HasBuildMethod": sc("BuildMethod" in opts),
            "HasBuildVariant": sc(
                "BuildVariant" in opts),
            "Checksum": sc(checksum(path)),
            "Compiled": sc(0), "Linked": sc(0),
            "NumProducts": sc(0), "Simulated": sc(1)})

    def rtwrebuild(it, a):
        if len(a) != 1:
            err("rtwrebuild", "نام مدل لازم است")
        model = text("rtwrebuild", a[0], "مدل")
        return struct({
            "Type": "rtwrebuild", "Model": model,
            "NumArgs": sc(1),
            "ModelLength": sc(len(model)),
            "Checksum": sc(checksum(model)),
            "Rebuilt": sc(0), "Built": sc(0),
            "Simulated": sc(1)})

    def rtw_precompile_libs(it, a):
        if len(a) != 2:
            err("rtw_precompile_libs",
                "مدل و مشخصهٔ ساخت لازم است")
        model = text("rtw_precompile_libs", a[0], "مدل")
        spec, nfields = handle(
            "rtw_precompile_libs", a[1], "build_spec")
        return struct({
            "Type": "rtw_precompile_libs",
            "Model": model, "NumArgs": sc(2),
            "ModelLength": sc(len(model)),
            "SpecLength": sc(len(spec)),
            "NumSpecFields": sc(nfields),
            "Checksum": sc(checksum(model + spec)),
            "Built": sc(0), "NumLibraries": sc(0),
            "Simulated": sc(1)})

    def addSignal(it, a):
        if len(a) != 2:
            err("addSignal",
                "نگاشت کد و دستهٔ درگاه لازم است")
        cm, _ = handle("addSignal", a[0], "cm")
        port, nport = handle("addSignal", a[1], "port")
        return struct({
            "Type": "addSignal", "NumArgs": sc(2),
            "CmLength": sc(len(cm)),
            "PortLength": sc(len(port)),
            "NumPorts": sc(nport),
            "Checksum": sc(checksum(cm + port)),
            "Added": sc(0), "NumSignals": sc(0),
            "Simulated": sc(1)})

    def getter(name, a, zero):
        if not 2 <= len(a) <= 3:
            err(name, "نگاشت کد و عنصر و ویژگی "
                      "اختیاری لازم است")
        cm, _ = handle(name, a[0], "cm")
        elem, nelem = handle(name, a[1], "element")
        prop = text(name, a[2],
                    "ویژگی") if len(a) == 3 else ""
        d = {"Type": name, "NumArgs": sc(len(a)),
             "CmLength": sc(len(cm)),
             "ElemLength": sc(len(elem)),
             "NumElems": sc(nelem),
             "PropLength": sc(len(prop)),
             "HasProp": sc(bool(prop)),
             "Checksum": sc(checksum(cm + elem + prop)),
             "Known": sc(0), "ValueLength": sc(0)}
        for f in zero:
            d[f] = sc(0)
        d["Simulated"] = sc(1)
        return struct(d)

    def getSignal(it, a):
        return getter("getSignal", a, ("NumSignals",))

    def getState(it, a):
        return getter("getState", a, ("NumStates",))

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["slbuild"] = reg(
        "slbuild", slbuild,
        "ساخت تحلیلی مدل؛ کدی ساخته نمی‌شود.",
        "h=slbuild('model802'); s=h.Built;", (-1, 1))
    FNS["packNGo"] = reg(
        "packNGo", packNGo,
        "بسته‌بندی تحلیلی کد؛ ZIP ساخته نمی‌شود.",
        "h=packNGo('build802','packType',"
        "'hierarchical'); s=h.IsHierarchical;", (-1, 1))
    FNS["codebuild"] = reg(
        "codebuild", codebuild,
        "کامپایل تحلیلی کد؛ چیزی کامپایل نمی‌شود.",
        "h=codebuild('build802','BuildMethod',"
        "'cmake'); s=h.Compiled;", (-1, 1))
    FNS["rtwrebuild"] = reg(
        "rtwrebuild", rtwrebuild,
        "بازساخت تحلیلی کد مدل؛ بازساخته نمی‌شود.",
        "h=rtwrebuild('model802'); s=h.Rebuilt;",
        (1, 1))
    FNS["rtw_precompile_libs"] = reg(
        "rtw_precompile_libs", rtw_precompile_libs,
        "پیش‌کامپایل تحلیلی کتابخانه؛ کتابخانه‌ای "
        "ساخته نمی‌شود.",
        "h=rtw_precompile_libs('model802','spec802');"
        " s=h.NumLibraries;", (2, 1))
    FNS["addSignal"] = reg(
        "addSignal", addSignal,
        "افزودن تحلیلی سیگنال به نگاشت؛ سیگنالی "
        "افزوده نمی‌شود.",
        "h=addSignal('cm802',1); s=h.Added;", (2, 1))
    FNS["getSignal"] = reg(
        "getSignal", getSignal,
        "خواندن تحلیلی پیکربندی سیگنال؛ پیکربندی‌ای "
        "شناخته نیست.",
        "h=getSignal('cm802',1,'StorageClass');"
        " s=h.Known;", (-1, 1))
    FNS["getState"] = reg(
        "getState", getState,
        "خواندن تحلیلی پیکربندی حالت؛ پیکربندی‌ای "
        "شناخته نیست.",
        "h=getState('cm802','model802/Int802',"
        "'MeasurementService'); s=h.Known;", (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
