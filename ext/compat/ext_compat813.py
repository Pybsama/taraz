# -*- coding: utf-8 -*-
"""گام ۸۱۳ — سازگاری Requirements Toolbox (لاین ۱):
نقص‌های D1 تا D8 گام ۸۱۰ (fuzz810-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz810؛ mr.py دست نخورد
و وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۸۱۰ عیناً حفظ
می‌شود: هر مقدار آن سبد (نام و طول و برگ و عمق مسیر و
چک‌سام و شمارهای رجیستری و صفرهای Opened و Created و
Deleted و Imported و Assigned و Queried و TestsRun و
NumPass و NumFail و Total و Implemented و Verified و
Justified و NoneCount) بی‌تغییر ماند و فقط رفتار
واقعیِ قابل‌سنجش و میدان‌های صادقانه افزوده شد.
۸ نام تازهٔ مستند رسمی MathWorks (از شانزده نام سادهٔ
مستند ساخته‌نشدهٔ کاتالوگ گام ۸۱۰: createReferences و
inspectAttribute و profiles و removeProfile و
saveProfileMapping و updateAttribute و
updateImplementationStatus و updateVerificationStatus؛
غیبت هر شانزده نام پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد و افزودهٔ این فایل دقیقاً ۸ است) و
overrideها ۸ تاست: هر ۸ نام گام ۸۱۰. هشت نام مستند
دیگر در ماندهٔ برچسب‌خورده ماندند و ساخته نشدند:
getPostLoadFcn و getPreSaveFcn و importFromDocument و
setPostLoadFcn و setPreSaveFcn و updateReferences و
updateSrcArtifactUri و updateSrcFileLocation. هیچ
موفقیتی جعل نشد: Opened و Created و Deleted و
Imported و Assigned و Queried و TestsRun و NumPass و
NumFail و Total و Implemented و Verified و Justified
و NoneCount و Updated و Saved و Removed و Inspected
و NumReferences همیشه صفرند و هیچ مجموعهٔ نیازمندی
واقعی‌ای ساخته و خوانده نمی‌شود، هیچ ویرایشگری گشوده
نمی‌شود، هیچ پروفایلی خوانده و نشانده و ذخیره نمی‌شود
و هیچ آزمونی اجرا نمی‌شود. نشاندن‌ها واقعاً در
رجیستری سازگاری این فرایند ذخیره می‌شوند (Stored یک و
NumCompatSettings شمار تنظیم‌های سازگاری همان مجموعه)
و deleteAttribute و removeProfile همان رجیستری را
واقعاً کم می‌کنند (CompatRemoved و RegistryRemoved) و
خواندن‌ها همان رجیستری را می‌خوانند (HasCompatReqSet
و TotalNumSettings)، با Simulated یک.
D1 نیمه‌بسته: هر ۸ نام گام ۸۱۰ میدان Message علت
انجام‌نشدن و متن‌های واقعی یا وجود واقعی روی دیسک
دارند (AttrName و AttrType و Description و Summary و
RsName و ProfileFile و ProfileFileExists)؛
تک‌خروجی‌ها همچنان ساختار رجیستری‌اند نه اشیای
مجموعهٔ واقعی و Total صفر ماند و سنجاق ماند.
D2 نیمه‌بسته: explore متن واقعی نام مجموعه و خواندن
رجیستری سازگاری را دارد (RsName و HasCompatReqSet و
NumCompatSettings و TotalNumSettings)؛ هیچ Requirements
Editor واقعی‌ای گشوده نمی‌شود و Opened صفر ماند و
سنجاق ماند.
D3 نیمه‌بسته: addAttribute متن واقعی نام و نوع و
Description ویژگی را دارد و در رجیستری سازگاری نیز
می‌نشیند؛ هیچ ویژگی سفارشی واقعی‌ای ساخته نمی‌شود و
Created صفر ماند و سنجاق ماند.
D4 نیمه‌بسته: addJustification متن واقعی Summary را
دارد و در رجیستری سازگاری نیز می‌نشیند؛ هیچ توجیه
واقعی‌ای ساخته نمی‌شود و Created صفر ماند و سنجاق
ماند.
D5 نیمه‌بسته: deleteAttribute متن واقعی نام ویژگی را
دارد و از رجیستری سازگاری نیز واقعاً کم می‌کند
(CompatRemoved)؛ از مجموعهٔ واقعی حذف نمی‌شود و
Deleted صفر ماند و سنجاق ماند.
D6 نیمه‌بسته: getImplementationStatus و
getVerificationStatus متن واقعی نام مجموعه و خواندن
رجیستری سازگاری را دارند؛ هیچ وضعیتی سنجیده نمی‌شود
و Total و Implemented و Verified و Justified و
NoneCount و Queried صفر ماندند و سنجاق ماند.
D7 نیمه‌بسته: importProfile متن واقعی فایل پروفایل و
وجود واقعی آن روی دیسک را دارد (ProfileFile و
ProfileFileExists) و در رجیستری سازگاری می‌نشیند و
runTests متن واقعی نام مجموعه و خواندن رجیستری
سازگاری را دارد؛ هیچ پروفایلی خوانده و نشانده و هیچ
آزمونی اجرا نمی‌شود و Imported و Assigned و TestsRun
و NumPass و NumFail صفر ماندند و سنجاق ماند.
D8 نیمه‌بسته: هشت نام سادهٔ مستند مانده ساخته شد و
نشاننده‌های تازه واقعاً در رجیستری سازگاری می‌نشینند
و خواننده‌ها و حذف‌کنندهٔ تازه همان رجیستری را
می‌خوانند و کم می‌کنند؛ هشت نام مستند دیگر
(getPostLoadFcn و getPreSaveFcn و importFromDocument و
setPostLoadFcn و setPreSaveFcn و updateReferences و
updateSrcArtifactUri و updateSrcFileLocation) در
ماندهٔ برچسب‌خورده ماندند و هیچ مرجع و وضعیت و
نگاشتی ساخته و به‌روز و ذخیره نمی‌شود و Created و
Updated و Saved و Removed و Queried صفر ماندند و
سنجاق ماند.
حدس‌های برچسب‌خورده: قرارداد آرگومان هر هشت نام تازه
(در مستندات رسمی روش‌های شیء مجموعهٔ نیازمندی
slreq.ReqSet با آرگومان نخست شیء مجموعه؛ این‌جا متن
یا ساختار دارای Name و شیء نقطه‌داری شبیه‌سازی نشد؛
createReferences و profiles و removeProfile و
updateImplementationStatus و updateVerificationStatus
فقط مجموعه می‌گیرند و inspectAttribute مجموعه و نام
ویژگی و saveProfileMapping مجموعه و فایل نگاشت و
updateAttribute مجموعه و نام و نوع ویژگی)، و
میدان‌های شبیه‌سازی Message و AttrName و AttrType و
Description و Summary و RsName و ProfileFile و
ProfileFileExists و HasCompatReqSet و
NumCompatSettings و TotalNumSettings و CompatRemoved
و HasAttribute و Inspected و NumProfiles و
RegistryRemoved و Removed و MappingFile و
MappingFileExists و Saved و Updated و NumReferences.
هیچ معنای ساختگی تمام‌بسته اعلام نشد و هیچ D
تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Requirements Toolbox"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    REGISTRY = {}
    TYPES = {"Edit": 1, "Checkbox": 2,
             "Combobox": 3, "DateTime": 4}

    NO_ENGINE = ("no Requirements Toolbox engine "
                 "is available; no requirement set "
                 "was created or read, no editor was "
                 "opened, no profile was read, "
                 "assigned or saved and no test was "
                 "run")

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

    def compat_fields(rs, obj=None):
        compat = REGISTRY.get(rs, {})
        out = {
            "HasCompatReqSet": sc(rs in REGISTRY),
            "NumCompatSettings": sc(len(compat))}
        if obj is not None:
            base = float(np.asarray(
                obj.data[0][0]["NumSettings"],
                dtype=float).ravel()[0])
            out["TotalNumSettings"] = sc(
                base + len(compat))
        return out

    # ---------- overrides (D1-D8) ----------
    def addAttribute(it, a):
        obj = ORIG["addAttribute"](it, a)
        rs = handle("addAttribute", a[0])
        name = text("addAttribute", a[1], "نام ویژگی")
        typ = text("addAttribute", a[2], "نوع ویژگی")
        opts = pairs("addAttribute", a[3:])
        entry(rs)["attr:" + name] = typ
        extra = {
            "Message": NO_ENGINE,
            "AttrName": name, "AttrType": typ,
            "Description": opts.get(
                "Description", "")}
        extra.update(compat_fields(rs, obj))
        return augment(obj, extra)

    def addJustification(it, a):
        obj = ORIG["addJustification"](it, a)
        rs = handle("addJustification", a[0])
        opts = pairs("addJustification", a[1:])
        summary = opts.get("Summary", "")
        e = entry(rs)
        nj = sum(1 for k in e
                 if k.startswith("just:"))
        e[f"just:{nj}"] = summary
        extra = {"Message": NO_ENGINE,
                 "Summary": summary}
        extra.update(compat_fields(rs, obj))
        return augment(obj, extra)

    def deleteAttribute(it, a):
        obj = ORIG["deleteAttribute"](it, a)
        rs = handle("deleteAttribute", a[0])
        name = text("deleteAttribute", a[1],
                    "نام ویژگی")
        e = REGISTRY.get(rs, {})
        removed = 1 if e.pop("attr:" + name,
                             None) is not None else 0
        extra = {"Message": NO_ENGINE,
                 "AttrName": name,
                 "CompatRemoved": sc(removed)}
        extra.update(compat_fields(rs, obj))
        return augment(obj, extra)

    def _reader_override(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            rs = handle(name, a[0])
            extra = {"Message": NO_ENGINE,
                     "RsName": rs}
            extra.update(compat_fields(rs, obj))
            return augment(obj, extra)
        return fn

    explore = _reader_override("explore")
    getImplementationStatus = _reader_override(
        "getImplementationStatus")
    getVerificationStatus = _reader_override(
        "getVerificationStatus")
    runTests = _reader_override("runTests")

    def importProfile(it, a):
        obj = ORIG["importProfile"](it, a)
        rs = handle("importProfile", a[0])
        val = text("importProfile", a[1],
                   "فایل پروفایل")
        entry(rs)["profile"] = val
        extra = {
            "Message": NO_ENGINE,
            "ProfileFile": val,
            "ProfileFileExists": sc(
                os.path.isfile(val))}
        extra.update(compat_fields(rs, obj))
        return augment(obj, extra)

    # ---------- new plain names (D8) ----------
    def _rs_only(name, a):
        if len(a) != 1:
            err(name, "مجموعه لازم است")
        return handle(name, a[0])

    def createReferences(it, a):
        name = "createReferences"
        rs = _rs_only(name, a)
        compat = REGISTRY.get(rs, {})
        return struct({
            "Type": name, "NumArgs": sc(1),
            "RsLength": sc(len(rs)),
            "Checksum": sc(checksum(rs)),
            "HasCompatReqSet": sc(rs in REGISTRY),
            "NumCompatSettings": sc(len(compat)),
            "NumReferences": sc(0),
            "Created": sc(0), "Queried": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def inspectAttribute(it, a):
        name = "inspectAttribute"
        if len(a) != 2:
            err(name, "مجموعه و نام ویژگی لازم است")
        rs = handle(name, a[0])
        attr = text(name, a[1], "نام ویژگی")
        compat = REGISTRY.get(rs, {})
        typ = compat.get("attr:" + attr, "")
        return struct({
            "Type": name, "NumArgs": sc(2),
            "RsLength": sc(len(rs)),
            "NameLength": sc(len(attr)),
            "AttrName": attr, "AttrType": typ,
            "HasAttribute": sc(bool(typ)),
            "Checksum": sc(checksum(rs + attr)),
            "HasCompatReqSet": sc(rs in REGISTRY),
            "NumCompatSettings": sc(len(compat)),
            "Inspected": sc(0), "Queried": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def profiles(it, a):
        name = "profiles"
        rs = _rs_only(name, a)
        compat = REGISTRY.get(rs, {})
        prof = compat.get("profile", "")
        return struct({
            "Type": name, "NumArgs": sc(1),
            "RsLength": sc(len(rs)),
            "Checksum": sc(checksum(rs)),
            "HasCompatReqSet": sc(rs in REGISTRY),
            "NumProfiles": sc(bool(prof)),
            "ProfileFile": prof,
            "NumCompatSettings": sc(len(compat)),
            "Queried": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def removeProfile(it, a):
        name = "removeProfile"
        rs = _rs_only(name, a)
        e = REGISTRY.get(rs, {})
        removed = 1 if e.pop("profile",
                             None) is not None else 0
        return struct({
            "Type": name, "NumArgs": sc(1),
            "RsLength": sc(len(rs)),
            "Checksum": sc(checksum(rs)),
            "HasCompatReqSet": sc(rs in REGISTRY),
            "RegistryRemoved": sc(removed),
            "NumCompatSettings": sc(len(e)),
            "Removed": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def saveProfileMapping(it, a):
        name = "saveProfileMapping"
        if len(a) != 2:
            err(name,
                "مجموعه و فایل نگاشت لازم است")
        rs = handle(name, a[0])
        val = text(name, a[1], "فایل نگاشت")
        leaf, depth = parts(val)
        entry(rs)["mapping"] = val
        return struct({
            "Type": name, "NumArgs": sc(2),
            "RsLength": sc(len(rs)),
            "ValueLength": sc(len(val)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "MappingFile": val,
            "MappingFileExists": sc(
                os.path.isfile(val)),
            "Checksum": sc(checksum(rs + val)),
            "Stored": sc(1),
            "NumCompatSettings": sc(
                len(REGISTRY[rs])),
            "Saved": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def updateAttribute(it, a):
        name = "updateAttribute"
        if len(a) != 3:
            err(name,
                "مجموعه و نام و نوع لازم است")
        rs = handle(name, a[0])
        attr = text(name, a[1], "نام ویژگی")
        typ = text(name, a[2], "نوع ویژگی")
        if typ not in TYPES:
            err(name, "نوع ویژگی ناشناخته است")
        entry(rs)["attr:" + attr] = typ
        return struct({
            "Type": name, "NumArgs": sc(3),
            "RsLength": sc(len(rs)),
            "NameLength": sc(len(attr)),
            "TypeLength": sc(len(typ)),
            "TypeCode": sc(TYPES[typ]),
            "AttrName": attr, "AttrType": typ,
            "Checksum": sc(checksum(rs + attr + typ)),
            "Stored": sc(1),
            "NumCompatSettings": sc(
                len(REGISTRY[rs])),
            "Updated": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def _update_status(name, done_key):
        def fn(it, a):
            rs = _rs_only(name, a)
            compat = REGISTRY.get(rs, {})
            return struct({
                "Type": name, "NumArgs": sc(1),
                "RsLength": sc(len(rs)),
                "Checksum": sc(checksum(rs)),
                "HasCompatReqSet": sc(
                    rs in REGISTRY),
                "NumCompatSettings": sc(len(compat)),
                "Total": sc(0), done_key: sc(0),
                "Updated": sc(0), "Queried": sc(0),
                "Message": NO_ENGINE,
                "Simulated": sc(1)})
        return fn

    updateImplementationStatus = _update_status(
        "updateImplementationStatus", "Implemented")
    updateVerificationStatus = _update_status(
        "updateVerificationStatus", "Verified")

    OVERRIDES = {
        "addAttribute": (addAttribute, (-1, 1)),
        "addJustification": (addJustification, (-1, 1)),
        "deleteAttribute": (deleteAttribute, (2, 1)),
        "explore": (explore, (1, 1)),
        "getImplementationStatus": (
            getImplementationStatus, (1, 1)),
        "getVerificationStatus": (
            getVerificationStatus, (1, 1)),
        "importProfile": (importProfile, (2, 1)),
        "runTests": (runTests, (-1, 1)),
    }
    NEW = {
        "createReferences": (
            createReferences,
            "createReferences\nساختن تحلیلی مرجع‌ها با "
            "خواندن رجیستری سازگاری؛ مرجعی ساخته "
            "نمی‌شود و Created صفر است.\n"
            "مثال: h=createReferences('rs813');"
            " s=h.Created;", (1, 1)),
        "inspectAttribute": (
            inspectAttribute,
            "inspectAttribute\nخواندن تحلیلی ویژگی از "
            "رجیستری سازگاری؛ بازرسی‌ای نمی‌شود و "
            "Inspected صفر است.\n"
            "مثال: h=inspectAttribute('rs813',"
            "'attr813'); s=h.HasAttribute;", (2, 1)),
        "profiles": (
            profiles,
            "profiles\nخواندن تحلیلی پروفایل از "
            "رجیستری سازگاری؛ مجموعه‌ای خوانده "
            "نمی‌شود و Queried صفر است.\n"
            "مثال: h=profiles('rs813');"
            " s=h.NumProfiles;", (1, 1)),
        "removeProfile": (
            removeProfile,
            "removeProfile\nحذف پروفایل از رجیستری "
            "سازگاری؛ از مجموعهٔ واقعی حذف نمی‌شود و "
            "Removed صفر است.\n"
            "مثال: h=removeProfile('rs813');"
            " s=h.RegistryRemoved;", (1, 1)),
        "saveProfileMapping": (
            saveProfileMapping,
            "saveProfileMapping\nنشاندن تحلیلی نگاشت "
            "پروفایل در رجیستری سازگاری؛ فایلی ذخیره "
            "نمی‌شود و Saved صفر است.\n"
            "مثال: h=saveProfileMapping('rs813',"
            "'map813.xml'); s=h.Stored;", (2, 1)),
        "updateAttribute": (
            updateAttribute,
            "updateAttribute\nنشاندن تحلیلی ویژگی در "
            "رجیستری سازگاری؛ ویژگی واقعی به‌روز "
            "نمی‌شود و Updated صفر است.\n"
            "مثال: h=updateAttribute('rs813',"
            "'attr813','Edit'); s=h.Stored;", (3, 1)),
        "updateImplementationStatus": (
            updateImplementationStatus,
            "updateImplementationStatus\nخواندن تحلیلی "
            "رجیستری سازگاری؛ وضعیتی به‌روز نمی‌شود و "
            "Updated صفر است.\n"
            "مثال: h=updateImplementationStatus"
            "('rs813'); s=h.Updated;", (1, 1)),
        "updateVerificationStatus": (
            updateVerificationStatus,
            "updateVerificationStatus\nخواندن تحلیلی "
            "رجیستری سازگاری؛ وضعیتی به‌روز نمی‌شود و "
            "Updated صفر است.\n"
            "مثال: h=updateVerificationStatus"
            "('rs813'); s=h.Updated;", (1, 1)),
    }

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
