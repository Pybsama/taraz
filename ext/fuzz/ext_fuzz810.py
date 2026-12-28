"""گام ۸۱۰ — هستهٔ Requirements Toolbox (لاین ۲).

Requirements Toolbox در PHASES-fa.md و DOCS-fa.md
صفر بار آمده و هرگز ساخته نشده بود. سی‌ویک نام سادهٔ
مستند روش‌های slreq.ReqSet از صفحهٔ رسمی MathWorks
شمرده شد؛ بیست‌وچهار نام غایب و هفت نام (add و
children و close و discard و exportToVersion و find
و save) از پیش حاضر بودند؛ غیبت هر بیست‌وچهار نام
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۴۳۸ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۸ است) و چون از
آستانهٔ هشت گذشت، نامزدهای بعدی سنجیده نشدند. این
گام هشت نام هسته را می‌سازد و شانزده نام مستند دیگر
غایب و در مانده‌اند و ساخته نشدند: createReferences
و getPostLoadFcn و getPreSaveFcn و importFromDocument
و inspectAttribute و profiles و removeProfile و
saveProfileMapping و setPostLoadFcn و setPreSaveFcn
و updateAttribute و updateImplementationStatus و
updateReferences و updateSrcArtifactUri و
updateSrcFileLocation و updateVerificationStatus.
قراردادها از مستندات رسمی MathWorks:
addAttribute(rs,name,type) ویژگی سفارشی از نوع Edit
یا Checkbox یا Combobox یا DateTime به مجموعهٔ
نیازمندی می‌افزاید؛ addJustification(rs[,...])
توجیهی به مجموعه می‌افزاید؛ deleteAttribute(rs,name)
ویژگی سفارشی را حذف می‌کند؛ explore(rs) مجموعه را در
Requirements Editor می‌گشاید؛
getImplementationStatus(rs) و getVerificationStatus(rs)
خلاصهٔ وضعیت پیاده‌سازی و راستی‌آزمایی برمی‌گردانند؛
importProfile(rs,fileName) پروفایل را به مجموعه
می‌نشاند؛ runTests(rs) آزمون‌های پیوندخورده را اجرا
می‌کند. نام نقطه‌دار (slreq.ReqSet و slreq.new)
شبیه‌سازی نشد. موتور واقعی نیست: هیچ مجموعهٔ
نیازمندی واقعی‌ای ساخته و خوانده نمی‌شود، هیچ
ویرایشگری گشوده نمی‌شود، هیچ پروفایلی خوانده و
نشانده نمی‌شود و هیچ آزمونی اجرا نمی‌شود و Opened و
Created و Deleted و Imported و Assigned و Queried و
TestsRun و NumPass و NumFail و Total و Implemented و
Verified و Justified و NoneCount همیشه صفرند و هیچ
موفقیتی جعل نشد؛ هستهٔ واقعی حالت و رجیستری
درحافظه است: افزودن‌ها و نشاندن پروفایل واقعاً در
رجیستری این فرایند ذخیره می‌شوند (Stored یک و
NumSettings و NumAttributes و NumJustifications شمار
همان مجموعه) و deleteAttribute همان رجیستری را
واقعاً کم می‌کند (RegistryRemoved) و خواندن‌ها همان
رجیستری را می‌خوانند (HasReqSet)، با Simulated یک.
این مرز در D1 تا D8 fuzz810-fa.md ثبت است. سیم‌کشی
با glob خودکار ext_*.py در mr.py است؛ mr.py دست
نخورد و وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Requirements Toolbox"
    REGISTRY = {}
    TYPES = {"Edit": 1, "Checkbox": 2,
             "Combobox": 3, "DateTime": 4}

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

    def handle(name, v, what="مجموعهٔ نیازمندی"):
        if isinstance(v, StructArray):
            d = v.data[0][0]
            nm = d.get("Name")
            if isinstance(nm, str) and nm:
                return nm
            err(name, f"{what} نام‌دار لازم است")
        return text(name, v, what)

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

    def entry(rs):
        return REGISTRY.setdefault(rs, {})

    def counts(rs):
        e = REGISTRY.get(rs, {})
        attrs = sum(1 for k in e
                    if k.startswith("attr:"))
        justs = sum(1 for k in e
                    if k.startswith("just:"))
        return len(e), attrs, justs

    def addAttribute(it, a):
        if len(a) < 3:
            err("addAttribute",
                "مجموعه و نام و نوع لازم است")
        rs = handle("addAttribute", a[0])
        name = text("addAttribute", a[1], "نام ویژگی")
        typ = text("addAttribute", a[2], "نوع ویژگی")
        if typ not in TYPES:
            err("addAttribute", "نوع ویژگی ناشناخته است")
        opts = pairs("addAttribute", a[3:])
        entry(rs)["attr:" + name] = typ
        n, na, nj = counts(rs)
        return struct({
            "Type": "addAttribute",
            "NumArgs": sc(len(a)),
            "RsLength": sc(len(rs)),
            "NameLength": sc(len(name)),
            "TypeLength": sc(len(typ)),
            "TypeCode": sc(TYPES[typ]),
            "NumOptions": sc(len(opts)),
            "Checksum": sc(checksum(rs + name + typ)),
            "Stored": sc(1), "NumSettings": sc(n),
            "NumAttributes": sc(na),
            "NumJustifications": sc(nj),
            "Created": sc(0), "Simulated": sc(1)})

    def addJustification(it, a):
        if len(a) < 1:
            err("addJustification", "مجموعه لازم است")
        rs = handle("addJustification", a[0])
        opts = pairs("addJustification", a[1:])
        summary = opts.get("Summary", "")
        e = entry(rs)
        _, _, nj = counts(rs)
        e[f"just:{nj}"] = summary
        n, na, nj = counts(rs)
        return struct({
            "Type": "addJustification",
            "NumArgs": sc(len(a)),
            "RsLength": sc(len(rs)),
            "NumOptions": sc(len(opts)),
            "SummaryLength": sc(len(summary)),
            "Checksum": sc(checksum(rs + summary)),
            "Stored": sc(1), "NumSettings": sc(n),
            "NumAttributes": sc(na),
            "NumJustifications": sc(nj),
            "Created": sc(0), "Simulated": sc(1)})

    def deleteAttribute(it, a):
        if len(a) != 2:
            err("deleteAttribute",
                "مجموعه و نام ویژگی لازم است")
        rs = handle("deleteAttribute", a[0])
        name = text("deleteAttribute", a[1],
                    "نام ویژگی")
        e = REGISTRY.get(rs, {})
        removed = 1 if e.pop("attr:" + name,
                             None) is not None else 0
        n, na, nj = counts(rs)
        return struct({
            "Type": "deleteAttribute",
            "NumArgs": sc(2),
            "RsLength": sc(len(rs)),
            "NameLength": sc(len(name)),
            "Checksum": sc(checksum(rs + name)),
            "RegistryRemoved": sc(removed),
            "NumSettings": sc(n),
            "NumAttributes": sc(na),
            "NumJustifications": sc(nj),
            "Deleted": sc(0), "Simulated": sc(1)})

    def explore(it, a):
        if len(a) != 1:
            err("explore", "مجموعه لازم است")
        rs = handle("explore", a[0])
        n, na, nj = counts(rs)
        return struct({
            "Type": "explore", "NumArgs": sc(1),
            "RsLength": sc(len(rs)),
            "HasReqSet": sc(rs in REGISTRY),
            "NumSettings": sc(n),
            "NumAttributes": sc(na),
            "NumJustifications": sc(nj),
            "Checksum": sc(checksum(rs)),
            "Opened": sc(0), "Simulated": sc(1)})

    def status(name, done_key):
        def fn(it, a):
            if len(a) != 1:
                err(name, "مجموعه لازم است")
            rs = handle(name, a[0])
            n, na, nj = counts(rs)
            return struct({
                "Type": name, "NumArgs": sc(1),
                "RsLength": sc(len(rs)),
                "HasReqSet": sc(rs in REGISTRY),
                "NumSettings": sc(n),
                "NumAttributes": sc(na),
                "NumJustifications": sc(nj),
                "Checksum": sc(checksum(rs)),
                "Total": sc(0), done_key: sc(0),
                "Justified": sc(0), "NoneCount": sc(0),
                "Queried": sc(0), "Simulated": sc(1)})
        return fn

    getImplementationStatus = status(
        "getImplementationStatus", "Implemented")
    getVerificationStatus = status(
        "getVerificationStatus", "Verified")

    def importProfile(it, a):
        if len(a) != 2:
            err("importProfile",
                "مجموعه و نام فایل پروفایل لازم است")
        rs = handle("importProfile", a[0])
        val = text("importProfile", a[1],
                   "فایل پروفایل")
        leaf, depth = parts(val)
        entry(rs)["profile"] = val
        n, na, nj = counts(rs)
        return struct({
            "Type": "importProfile", "NumArgs": sc(2),
            "RsLength": sc(len(rs)),
            "ValueLength": sc(len(val)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "Checksum": sc(checksum(rs + val)),
            "Stored": sc(1), "NumSettings": sc(n),
            "NumAttributes": sc(na),
            "NumJustifications": sc(nj),
            "Imported": sc(0), "Assigned": sc(0),
            "Simulated": sc(1)})

    def runTests(it, a):
        if len(a) < 1:
            err("runTests", "مجموعه لازم است")
        rs = handle("runTests", a[0])
        opts = pairs("runTests", a[1:])
        n, na, nj = counts(rs)
        return struct({
            "Type": "runTests",
            "NumArgs": sc(len(a)),
            "RsLength": sc(len(rs)),
            "NumOptions": sc(len(opts)),
            "HasReqSet": sc(rs in REGISTRY),
            "NumSettings": sc(n),
            "NumAttributes": sc(na),
            "NumJustifications": sc(nj),
            "Checksum": sc(checksum(rs)),
            "TestsRun": sc(0), "NumPass": sc(0),
            "NumFail": sc(0), "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["addAttribute"] = reg(
        "addAttribute", addAttribute,
        "افزودن تحلیلی ویژگی سفارشی در رجیستری؛ "
        "مجموعه‌ای ساخته نمی‌شود.",
        "h=addAttribute('rs810','attr810','Edit');"
        " s=h.Stored;", (-1, 1))
    FNS["addJustification"] = reg(
        "addJustification", addJustification,
        "افزودن تحلیلی توجیه در رجیستری؛ توجیهی ساخته "
        "نمی‌شود.",
        "h=addJustification('rs810','Summary',"
        "'sum810'); s=h.Stored;", (-1, 1))
    FNS["deleteAttribute"] = reg(
        "deleteAttribute", deleteAttribute,
        "حذف ویژگی از رجیستری؛ از مجموعهٔ واقعی حذف "
        "نمی‌شود.",
        "h=deleteAttribute('rs810','attr810');"
        " s=h.Deleted;", (2, 1))
    FNS["explore"] = reg(
        "explore", explore,
        "گشودن تحلیلی Requirements Editor؛ ویرایشگری "
        "گشوده نمی‌شود.",
        "h=explore('rs810'); s=h.Opened;", (1, 1))
    FNS["getImplementationStatus"] = reg(
        "getImplementationStatus",
        getImplementationStatus,
        "خواندن تحلیلی وضعیت پیاده‌سازی؛ وضعیتی "
        "سنجیده نمی‌شود.",
        "h=getImplementationStatus('rs810');"
        " s=h.Queried;", (1, 1))
    FNS["getVerificationStatus"] = reg(
        "getVerificationStatus", getVerificationStatus,
        "خواندن تحلیلی وضعیت راستی‌آزمایی؛ وضعیتی "
        "سنجیده نمی‌شود.",
        "h=getVerificationStatus('rs810');"
        " s=h.Queried;", (1, 1))
    FNS["importProfile"] = reg(
        "importProfile", importProfile,
        "نشاندن تحلیلی پروفایل در رجیستری؛ پروفایلی "
        "خوانده نمی‌شود.",
        "h=importProfile('rs810','prof810.xml');"
        " s=h.Stored;", (2, 1))
    FNS["runTests"] = reg(
        "runTests", runTests,
        "اجرای تحلیلی آزمون‌های پیوندخورده؛ آزمونی "
        "اجرا نمی‌شود.",
        "h=runTests('rs810'); s=h.TestsRun;",
        (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
