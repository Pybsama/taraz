"""گام ۷۹۸ — هستهٔ Simulink Real-Time (لاین ۲).

نامزدها سنجیده شدند: Simulink 3D Animation در گام
۷۵۸ و Automated Driving Toolbox در گام ۵۶۲ بسته
بودند، Simulink Code Inspector API نقطه‌دار دارد
(slci.*) و Vehicle Dynamics Blockset و Powertrain
Blockset نام سادهٔ مستندشان کمتر از آستانه و بیشتر
بلاک است؛ Simulink Real-Time در PHASES-fa.md و
DOCS-fa.md صفر بار آمده و هرگز ساخته نشده بود (فقط
در گام‌های پیشین به‌سبب کمتر از بیست نام رد شده
بود). سیزده نام سادهٔ مستند و غایب از صفحه‌های رسمی
MathWorks شمرده شد و این گام هشت نام هسته را
می‌سازد: slrealtime و slrtExplorer و slrtTETMonitor
و slrtAppGenerator و slrtApplicationInspector و
configureModelForTargetPlatform و getSTFName و
setipaddr. پنج نام مستند دیگر غایب و در مانده‌اند و
ساخته نشدند: slrtLogViewer و slrtPerformanceAnalyzer
و addTarget و removeTarget و getDefaultTargetName.
غیبت هر سیزده نام پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۳۹۳ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۸ است). قراردادها از صفحه‌های رسمی MathWorks:
slrealtime بی آرگومان شیء Target رایانهٔ پیش‌فرض
TargetPC1 و با نام، رایانهٔ نام‌دار را می‌سازد؛
slrtExplorer و slrtTETMonitor و slrtAppGenerator بی
آرگومان به‌ترتیب Explorer و پایشگر زمان اجرای وظیفه
و App Generator را می‌گشایند؛ slrtApplicationInspector
(path) بازرس ویژگی فایل برنامهٔ .mldatx را
می‌گشاید؛ configureModelForTargetPlatform(target,
model) مدل را برای سکوی رایانهٔ مقصد پیکربندی
می‌کند؛ getSTFName(target) نام فایل هدف سامانه را
برمی‌گرداند؛ setipaddr(target) نشانی IP و netmask
رایانهٔ مقصد را می‌نشاند. نامزد نقطه‌دار
(slrealtime.* و slci.*) شبیه‌سازی نشد. موتور واقعی
نیست: هیچ رایانهٔ مقصدی وصل و هیچ برنامه‌ای بار یا
اجرا و هیچ پنجره‌ای گشوده و هیچ مدلی پیکربندی و
هیچ نشانی‌ای نشانده نمی‌شود و Connected و Loaded و
Running و Opened و Generated و Configured و Known
و Applied و NumSignals و NumParameters و NumTasks و
MaxTet و STFLength همیشه صفرند و هیچ موفقیتی جعل
نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ نام و مسیر و
برگ، با Simulated یک). این مرز در D1 تا D8
fuzz798-fa.md ثبت است. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Simulink Real-Time"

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

    def target_name(name, v):
        if isinstance(v, StructArray):
            d = v.data[0][0]
            if "Name" in d and isinstance(d["Name"], str) \
                    and d["Name"]:
                return d["Name"]
            err(name, "شیء Target با Name لازم است")
        return text(name, v, "رایانهٔ مقصد")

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

    def slrealtime(it, a):
        if len(a) > 1:
            err("slrealtime", "حداکثر نام رایانه")
        name = text("slrealtime", a[0],
                    "نام رایانه") if a else "TargetPC1"
        return struct({
            "Type": "slrealtime", "Name": name,
            "NumArgs": sc(len(a)),
            "HasName": sc(bool(a)),
            "NameLength": sc(len(name)),
            "Checksum": sc(checksum(name)),
            "Connected": sc(0), "Loaded": sc(0),
            "Running": sc(0), "Simulated": sc(1)})

    def app_struct(name, a, zero_fields):
        if a:
            err(name, "آرگومان نمی‌گیرد")
        d = {"Type": name, "NumArgs": sc(0),
             "NameLength": sc(len(name)),
             "Checksum": sc(checksum(name))}
        for f in zero_fields:
            d[f] = sc(0)
        d["Simulated"] = sc(1)
        return struct(d)

    def slrtExplorer(it, a):
        return app_struct("slrtExplorer", a, ("Opened",))

    def slrtTETMonitor(it, a):
        return app_struct("slrtTETMonitor", a,
                          ("Opened", "NumTasks", "MaxTet"))

    def slrtAppGenerator(it, a):
        return app_struct("slrtAppGenerator", a,
                          ("Opened", "Generated", "NumApps"))

    def slrtApplicationInspector(it, a):
        if len(a) != 1:
            err("slrtApplicationInspector",
                "مسیر فایل برنامه لازم است")
        path = text("slrtApplicationInspector", a[0],
                    "مسیر")
        leaf, base, ext, depth = parts(path)
        return struct({
            "Type": "slrtApplicationInspector",
            "Path": path, "NumArgs": sc(1),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "BaseLength": sc(len(base)),
            "ExtLength": sc(len(ext)),
            "IsMldatx": sc(ext == "mldatx"),
            "Checksum": sc(checksum(path)),
            "Opened": sc(0), "NumSignals": sc(0),
            "NumParameters": sc(0), "Simulated": sc(1)})

    def configureModelForTargetPlatform(it, a):
        if len(a) != 2:
            err("configureModelForTargetPlatform",
                "رایانهٔ مقصد و نام مدل لازم است")
        target = target_name(
            "configureModelForTargetPlatform", a[0])
        model = text("configureModelForTargetPlatform",
                     a[1], "مدل")
        return struct({
            "Type": "configureModelForTargetPlatform",
            "Target": target, "Model": model,
            "NumArgs": sc(2),
            "TargetLength": sc(len(target)),
            "ModelLength": sc(len(model)),
            "Checksum": sc(checksum(target + model)),
            "Configured": sc(0), "Simulated": sc(1)})

    def getSTFName(it, a):
        if len(a) != 1:
            err("getSTFName", "رایانهٔ مقصد لازم است")
        target = target_name("getSTFName", a[0])
        return struct({
            "Type": "getSTFName", "Target": target,
            "STFName": "", "NumArgs": sc(1),
            "TargetLength": sc(len(target)),
            "STFLength": sc(0), "Known": sc(0),
            "Checksum": sc(checksum(target)),
            "Simulated": sc(1)})

    def setipaddr(it, a):
        if len(a) != 1:
            err("setipaddr", "رایانهٔ مقصد لازم است")
        target = target_name("setipaddr", a[0])
        return struct({
            "Type": "setipaddr", "Target": target,
            "NumArgs": sc(1),
            "TargetLength": sc(len(target)),
            "Checksum": sc(checksum(target)),
            "Applied": sc(0), "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["slrealtime"] = reg(
        "slrealtime", slrealtime,
        "شیء تحلیلی Target با پیش‌فرض مستند TargetPC1؛ "
        "رایانه‌ای وصل نمی‌شود.",
        "h=slrealtime('TargetPC798');"
        " s=h.NameLength;", (-1, 1))
    FNS["slrtExplorer"] = reg(
        "slrtExplorer", slrtExplorer,
        "Explorer تحلیلی؛ پنجره‌ای گشوده نمی‌شود.",
        "h=slrtExplorer(); s=h.Opened;", (0, 1))
    FNS["slrtTETMonitor"] = reg(
        "slrtTETMonitor", slrtTETMonitor,
        "پایشگر تحلیلی زمان اجرای وظیفه؛ وظیفه‌ای "
        "پایش نمی‌شود.",
        "h=slrtTETMonitor(); s=h.NumTasks;", (0, 1))
    FNS["slrtAppGenerator"] = reg(
        "slrtAppGenerator", slrtAppGenerator,
        "App Generator تحلیلی؛ برنامه‌ای ساخته "
        "نمی‌شود.",
        "h=slrtAppGenerator(); s=h.Generated;", (0, 1))
    FNS["slrtApplicationInspector"] = reg(
        "slrtApplicationInspector",
        slrtApplicationInspector,
        "بازرس تحلیلی فایل .mldatx؛ فایلی خوانده "
        "نمی‌شود.",
        "h=slrtApplicationInspector('app798.mldatx');"
        " s=h.IsMldatx;", (1, 1))
    FNS["configureModelForTargetPlatform"] = reg(
        "configureModelForTargetPlatform",
        configureModelForTargetPlatform,
        "پیکربندی تحلیلی مدل برای سکو؛ مدلی پیکربندی "
        "نمی‌شود.",
        "tg=slrealtime();"
        " h=configureModelForTargetPlatform(tg,"
        "'model798'); s=h.ModelLength;", (2, 1))
    FNS["getSTFName"] = reg(
        "getSTFName", getSTFName,
        "نام تحلیلی فایل هدف؛ سکویی شناخته نیست و "
        "STFLength صفر است.",
        "tg=slrealtime(); h=getSTFName(tg);"
        " s=h.STFLength;", (1, 1))
    FNS["setipaddr"] = reg(
        "setipaddr", setipaddr,
        "نشاندن تحلیلی نشانی IP؛ نشانی‌ای نشانده "
        "نمی‌شود.",
        "tg=slrealtime(); h=setipaddr(tg);"
        " s=h.Applied;", (1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
