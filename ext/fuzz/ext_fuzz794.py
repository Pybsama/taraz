"""گام ۷۹۴ — هستهٔ Simulink PLC Coder (لاین ۲).

Simulink PLC Coder در PHASES-fa.md صفر بار آمده و
هرگز فاز نشده بود. ده نام سادهٔ مستند و غایب از
صفحه‌های رسمی MathWorks شمرده شد و این گام هشت نام
هسته را می‌سازد: plcgeneratecode و plcopenconfigset
و plccoderpref و plcimportladder و plcladderlib و
plcladderoption و plcloadtypes و plccleartypes.
دو نام مستند دیگر غایب و در مانده‌اند و ساخته
نشدند: plccoderdemos و plcgeneraterunnertb.
غیبت هر ده نام پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۳۸۵ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۸ است). قراردادها از صفحه‌های رسمی MathWorks:
plcgeneratecode(system) متن ساخت‌یافته یا نردبانی
(L5X) برای زیرسامانهٔ اتمی می‌سازد و cell array نام
فایل‌های ساخته‌شده برمی‌گرداند؛ plcopenconfigset
(system) پنجرهٔ Configuration Parameters زیرسامانه
را می‌گشاید؛ plccoderpref بی آرگومان ترجیح‌ها را
نشان می‌دهد و با directiveهای plctargetide و
plctargetidepaths و plctargetlist می‌خواند یا با
مقدار دوم می‌نشاند و پیش‌فرض کارخانهٔ IDE برابر
codesys23 است؛ plcimportladder(file,'OpenModel',
'On') فایل L5X را به مدل سیمولینک وارد می‌کند؛
plcladderlib کتابخانهٔ بلوک‌های نردبانی را می‌گشاید؛
plcladderoption(system,option,value) گزینه‌هایی چون
FastSim و Animation را با on و off می‌نشاند؛
plcloadtypes گونه‌های سفارشی نردبانی را بار می‌کند و
plccleartypes آن‌ها را پاک می‌کند. نامزد نقطه‌دار یا
بی‌سندی شبیه‌سازی نشد؛ صورت جمع plcladderoptions که
در یک مثال رسمی آمده در برابر صورت مفرد plcladderoption
در فهرست‌های See Also رد و در D8 ثبت شد. موتور
واقعی نیست: هیچ کدی ساخته، هیچ فایلی خوانده یا
وارد، هیچ پنجره و کتابخانه‌ای گشوده، هیچ ترجیح و
گزینه و گونه‌ای نشانده یا بار یا پاک نمی‌شود و
Generated و Opened و Changed و Imported و Applied
و Loaded و Cleared و NumFiles و NumBlocks و
NumTypes همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
تحلیلی درحافظه است (تجزیهٔ مسیر و برگ و directive و
گزینه، با Simulated یک). این مرز در D1 تا D8
fuzz794-fa.md ثبت است. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Simulink PLC Coder"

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
        depth = path.count("/")
        leaf = path.rsplit("/", 1)[-1]
        if "." in leaf[1:]:
            base = leaf.rsplit(".", 1)[0]
        else:
            base = leaf
        return leaf, base, depth

    def checksum(s):
        return sum(ord(c) for c in s)

    def system_struct(name, a, zero_fields):
        if len(a) != 1:
            err(name, "یک مسیر سامانه لازم است")
        path = text(name, a[0], "سامانه")
        leaf, base, depth = parts(path)
        d = {
            "Type": name, "Path": path,
            "NumArgs": sc(1),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "BaseLength": sc(len(base)),
            "Checksum": sc(checksum(path)),
        }
        for f in zero_fields:
            d[f] = sc(0)
        d["Simulated"] = sc(1)
        return struct(d)

    def plcgeneratecode(it, a):
        return system_struct(
            "plcgeneratecode", a,
            ("NumFiles", "Generated"))

    def plcopenconfigset(it, a):
        return system_struct(
            "plcopenconfigset", a, ("Opened",))

    DIRECTIVES = {"plctargetide": 1,
                  "plctargetidepaths": 2,
                  "plctargetlist": 3}

    def plccoderpref(it, a):
        if len(a) > 2:
            err("plccoderpref",
                "حداکثر directive و مقدار")
        directive = text("plccoderpref", a[0],
                         "directive") if a else ""
        if directive and directive not in DIRECTIVES:
            err("plccoderpref",
                "directive مستند نیست")
        value = text("plccoderpref", a[1],
                     "مقدار") if len(a) == 2 else ""
        return struct({
            "Type": "plccoderpref",
            "Directive": directive, "Value": value,
            "NumArgs": sc(len(a)),
            "HasDirective": sc(bool(directive)),
            "DirectiveLength": sc(len(directive)),
            "DirectiveCode": sc(
                DIRECTIVES.get(directive, 0)),
            "HasValue": sc(bool(value)),
            "ValueLength": sc(len(value)),
            "IsDefault": sc(value == "default"),
            "DefaultIdeLength": sc(len("codesys23")),
            "Checksum": sc(checksum(directive + value)),
            "Changed": sc(0), "Simulated": sc(1)})

    def plcimportladder(it, a):
        if not a or len(a) % 2 == 0:
            err("plcimportladder",
                "فایل و جفت‌های نام-مقدار لازم است")
        fname = text("plcimportladder", a[0], "فایل")
        open_code = 0
        has_open = 0
        for i in range(1, len(a), 2):
            key = text("plcimportladder", a[i], "نام")
            val = text("plcimportladder", a[i + 1],
                       "مقدار")
            if key != "OpenModel":
                err("plcimportladder",
                    "گزینهٔ مستند نیست")
            if val not in ("On", "Off"):
                err("plcimportladder",
                    "OpenModel برابر On یا Off است")
            has_open = 1
            open_code = 1 if val == "On" else 2
        leaf, base, depth = parts(fname)
        return struct({
            "Type": "plcimportladder", "File": fname,
            "NumArgs": sc(len(a)),
            "FileLength": sc(len(fname)),
            "LeafLength": sc(len(leaf)),
            "BaseLength": sc(len(base)),
            "PathDepth": sc(depth),
            "HasOpenModel": sc(has_open),
            "OpenModelCode": sc(open_code),
            "Checksum": sc(checksum(fname)),
            "Imported": sc(0), "Simulated": sc(1)})

    def plcladderlib(it, a):
        if a:
            err("plcladderlib", "آرگومان نمی‌گیرد")
        return struct({
            "Type": "plcladderlib",
            "NumArgs": sc(0),
            "LibraryLength": sc(len("plcladderlib")),
            "Checksum": sc(checksum("plcladderlib")),
            "NumBlocks": sc(0), "Opened": sc(0),
            "Simulated": sc(1)})

    OPTIONS = {"FastSim": 1, "Animation": 2}

    def plcladderoption(it, a):
        if len(a) != 3:
            err("plcladderoption",
                "سامانه و گزینه و مقدار لازم است")
        path = text("plcladderoption", a[0], "سامانه")
        option = text("plcladderoption", a[1], "گزینه")
        if option not in OPTIONS:
            err("plcladderoption", "گزینهٔ مستند نیست")
        value = text("plcladderoption", a[2], "مقدار")
        if value not in ("on", "off"):
            err("plcladderoption",
                "مقدار on یا off است")
        leaf, _, depth = parts(path)
        return struct({
            "Type": "plcladderoption", "Path": path,
            "NumArgs": sc(3),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "OptionCode": sc(OPTIONS[option]),
            "OptionLength": sc(len(option)),
            "ValueCode": sc(value == "on"),
            "Checksum": sc(checksum(
                path + option + value)),
            "Applied": sc(0), "Simulated": sc(1)})

    def plcloadtypes(it, a):
        if a:
            err("plcloadtypes", "آرگومان نمی‌گیرد")
        return struct({
            "Type": "plcloadtypes",
            "NumArgs": sc(0),
            "Checksum": sc(checksum("plcloadtypes")),
            "NumTypes": sc(0), "Loaded": sc(0),
            "Simulated": sc(1)})

    def plccleartypes(it, a):
        if a:
            err("plccleartypes", "آرگومان نمی‌گیرد")
        return struct({
            "Type": "plccleartypes",
            "NumArgs": sc(0),
            "Checksum": sc(checksum("plccleartypes")),
            "NumTypes": sc(0), "Cleared": sc(0),
            "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["plcgeneratecode"] = reg(
        "plcgeneratecode", plcgeneratecode,
        "ساخت تحلیلی کد PLC؛ کدی ساخته نمی‌شود و "
        "Generated صفر است.",
        "h=plcgeneratecode('demo794/ctrl794');"
        " s=h.PathDepth;", (1, 1))
    FNS["plcopenconfigset"] = reg(
        "plcopenconfigset", plcopenconfigset,
        "گشودن تحلیلی پنجرهٔ پیکربندی؛ پنجره‌ای گشوده "
        "نمی‌شود.",
        "h=plcopenconfigset('demo794/ctrl794');"
        " s=h.LeafLength;", (1, 1))
    FNS["plccoderpref"] = reg(
        "plccoderpref", plccoderpref,
        "ترجیح‌های تحلیلی PLC Coder با پیش‌فرض مستند "
        "codesys23؛ ترجیحی نشانده نمی‌شود.",
        "h=plccoderpref('plctargetide');"
        " s=h.DefaultIdeLength;", (-1, 1))
    FNS["plcimportladder"] = reg(
        "plcimportladder", plcimportladder,
        "واردسازی تحلیلی فایل L5X؛ فایلی خوانده و مدلی "
        "ساخته نمی‌شود.",
        "h=plcimportladder('demo794.L5X','OpenModel',"
        "'On'); s=h.OpenModelCode;", (-1, 1))
    FNS["plcladderlib"] = reg(
        "plcladderlib", plcladderlib,
        "کتابخانهٔ تحلیلی بلوک‌های نردبانی؛ کتابخانه‌ای "
        "گشوده نمی‌شود.",
        "h=plcladderlib(); s=h.NumBlocks;", (0, 1))
    FNS["plcladderoption"] = reg(
        "plcladderoption", plcladderoption,
        "گزینهٔ تحلیلی نردبانی FastSim و Animation؛ "
        "گزینه‌ای نشانده نمی‌شود.",
        "h=plcladderoption('demo794','FastSim','on');"
        " s=h.ValueCode;", (3, 1))
    FNS["plcloadtypes"] = reg(
        "plcloadtypes", plcloadtypes,
        "بارگذاری تحلیلی گونه‌های نردبانی؛ گونه‌ای بار "
        "نمی‌شود.",
        "h=plcloadtypes(); s=h.NumTypes;", (0, 1))
    FNS["plccleartypes"] = reg(
        "plccleartypes", plccleartypes,
        "پاک‌سازی تحلیلی گونه‌های نردبانی؛ گونه‌ای پاک "
        "نمی‌شود.",
        "h=plccleartypes(); s=h.NumTypes;", (0, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
