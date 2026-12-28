# -*- coding: utf-8 -*-
"""گام ۸۱۷ — سازگاری Datafeed Toolbox (لاین ۱):
نقص‌های D1 تا D8 گام ۸۱۴ (fuzz814-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz814؛ mr.py دست نخورد
و وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد
پایتون و numpy موجود). سبد فازینگ گام ۸۱۴ عیناً حفظ
می‌شود: هر مقدار آن سبد (کد ارائه‌دهنده و شمار
آرگومان و طول برچسب و برگ و عمق مسیر و طول مقدار و
درگاه و چک‌سام و Stored و NumConnections و NumProvider
و صفرهای Connected و Fetched و Ordered و Simulated)
بی‌تغییر ماند و فقط رفتار واقعیِ قابل‌سنجش و میدان‌های
صادقانه افزوده شد.
۸ نام تازهٔ مستند رسمی MathWorks (از هفده نام سادهٔ
مستند ساخته‌نشدهٔ کاتالوگ گام ۸۱۴: bloombergEMSX و
haverdirect و wds و datascopeSelect و quandl و history
و realtime و createOrder؛ غیبت هر هفده نام پیش از ساخت
در برابر mr.BUILTINS با جمع کل ۶۴۶۵ راستی‌آزمایی شد و
جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۸ است) و overrideها ۸ تاست: هر ۸ نام گام ۸۱۴.
نه نام مستند دیگر در ماندهٔ برچسب‌خورده ماندند و ساخته
نشدند: emsx و xtrader و bpipe و blpsrv و
createInstrument و createNotifier و startUp و
currencies و databases. هیچ موفقیتی جعل نشد: Connected
و Fetched و Ordered و Created و Subscribed همیشه
صفرند و هیچ اتصالی به هیچ ارائه‌دهنده‌ای برقرار
نمی‌شود، هیچ داده‌ای گرفته نمی‌شود و هیچ سفارشی ثبت
نمی‌گردد. نشاندن‌ها واقعاً در رجیستری سازگاری این
فرایند ذخیره می‌شوند (Stored یک و NumCompatSettings
شمار تنظیم‌های سازگاری همان برچسب و
TotalNumConnections جمع NumConnections اصلی و آن شمار)
و خواندن‌های history و realtime همان رجیستری را
می‌خوانند (HasCompatConn و NumCompatSettings)، با
Simulated یک. گذرواژه و کلید و اعتبارنامه نه در میدان
خروجی می‌آیند و نه در رجیستری سازگاری ذخیره می‌شوند؛
فقط طولشان (SecretLength و ApiKeyLength و
CredentialLength) و چک‌سام سنجیده می‌شود و کلید
رجیستری سازگاری برای fredrs و bloombergHypermedia و
quandl چک‌سام است، نه خود مقدار محرمانه (کلید رجیستری
اصلی گام ۸۱۴ برای حفظ سبدش دست‌نخورده ماند).
D1 نیمه‌بسته: هر ۸ نام گام ۸۱۴ میدان Message علت
انجام‌نشدن و متن واقعی برچسب یا کاربر یا مسیر یا وجود
واقعی روی دیسک یا طول مقدار محرمانه دارند (Label و
User و Path و PathExists و SecretLength و
ApiKeyLength و CredentialLength)؛ تک‌خروجی‌ها همچنان
ساختار رجیستری‌اند نه اشیای اتصال زنده و Connected
صفر ماند و سنجاق ماند.
D2 نیمه‌بسته: bloomberg و blp متن واقعی Label و
نشاندن در رجیستری سازگاری را دارند؛ هیچ اتصال
Bloomberg Desktop واقعی‌ای برقرار نمی‌شود و Connected
صفر ماند و سنجاق ماند.
D3 نیمه‌بسته: bloombergHypermedia میدان Message و
CredentialLength و نشاندن چک‌سام‌کلید در رجیستری
سازگاری را دارد و متن اعتبارنامه در خروجی نیست؛ هیچ
داده‌ای از Hypermedia گرفته نمی‌شود و Fetched صفر
ماند و سنجاق ماند.
D4 نیمه‌بسته: fredrs میدان Message و ApiKeyLength و
نشاندن چک‌سام‌کلید در رجیستری سازگاری را دارد و متن
کلید در خروجی نیست؛ هیچ سری FRED گرفته نمی‌شود و
Fetched صفر ماند و سنجاق ماند.
D5 نیمه‌بسته: haver متن واقعی Path و وجود واقعی آن
روی دیسک (PathExists) و نشاندن در رجیستری سازگاری را
دارد؛ هیچ پایگاه محلی Haver Analytics گشوده نمی‌شود و
Connected صفر ماند و سنجاق ماند.
D6 نیمه‌بسته: haverview و datastreamws متن واقعی User
و SecretLength و نشاندن در رجیستری سازگاری را دارند و
گذرواژه در خروجی و رجیستری سازگاری نیست؛ هیچ اتصال
ابری‌ای برقرار نمی‌شود و Connected صفر ماند و سنجاق
ماند.
D7 نیمه‌بسته: cqg متن واقعی Label و نشاندن در
رجیستری سازگاری را دارد و createOrder تازه قصد سفارش
را واقعاً در همان رجیستری می‌نشاند؛ هیچ سفارشی ثبت
نمی‌شود و Ordered و Created صفر ماندند و سنجاق ماند.
D8 نیمه‌بسته: هشت نام سادهٔ مستند مانده ساخته شد و
نشاننده‌های تازه واقعاً در رجیستری سازگاری می‌نشینند
و history و realtime همان رجیستری را می‌خوانند؛ نه
نام مستند دیگر (emsx و xtrader و bpipe و blpsrv و
createInstrument و createNotifier و startUp و
currencies و databases) در ماندهٔ برچسب‌خورده ماندند و
ساخته نشدند و هیچ دادهٔ واقعی‌ای گرفته نمی‌شود و
Connected و Fetched و Ordered صفر ماندند و سنجاق ماند.
حدس‌های برچسب‌خورده: قرارداد آرگومان هر هشت نام تازه
(در مستندات رسمی bloombergEMSX و haverdirect و wds و
datascopeSelect و quandl سازندهٔ اتصال‌اند و history و
realtime و createOrder روش‌های شیء اتصال با آرگومان
نخست شیء اتصال؛ این‌جا متن برچسب اتصال و شیء
نقطه‌داری شبیه‌سازی نشد؛ bloombergEMSX برچسب و درگاه
اختیاری و haverdirect مسیر و wds و datascopeSelect
کاربر و گذرواژه و quandl کلید و history و realtime و
createOrder برچسب و نماد می‌گیرند)، و میدان‌های
شبیه‌سازی Message و Label و User و Path و PathExists و
SecretLength و ApiKeyLength و CredentialLength و
HasCompatConn و NumCompatSettings و
TotalNumConnections و Security و SecurityLength و
Created و Subscribed. هیچ معنای ساختگی تمام‌بسته اعلام
نشد و هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.
"""
import os


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Datafeed Toolbox"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    REGISTRY = {}

    NO_ENGINE = ("no Datafeed Toolbox engine "
                 "is available; no provider was "
                 "contacted, no data was fetched "
                 "and no order was placed")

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

    def csum(s):
        return sum(ord(c) for c in s)

    def leaf_of(label):
        return label.rsplit("/", 1)[-1]

    def store(key, setting, value=1):
        entry = REGISTRY.setdefault(key, {})
        entry[setting] = value
        return len(entry)

    def compat_fields(key, obj=None):
        compat = REGISTRY.get(key, {})
        out = {
            "HasCompatConn": sc(key in REGISTRY),
            "NumCompatSettings": sc(len(compat))}
        if obj is not None:
            base = float(np.asarray(
                obj.data[0][0]["NumConnections"],
                dtype=float).ravel()[0])
            out["TotalNumConnections"] = sc(
                base + len(compat))
        return out

    def secret_key(name, obj):
        chk = int(float(np.asarray(
            obj.data[0][0]["Checksum"],
            dtype=float).ravel()[0]))
        return f"{name}:chk{chk}"

    # ---------- overrides (D1-D8) ----------
    def _label_override(name):
        # bloomberg / blp / cqg: optional label + port
        def fn(it, a):
            obj = ORIG[name](it, a)
            label = (text(name, a[0], "برچسب اتصال")
                     if a else name)
            key = leaf_of(label)
            store(key, "conn:" + name)
            extra = {"Message": NO_ENGINE,
                     "Label": label}
            extra.update(compat_fields(key, obj))
            return augment(obj, extra)
        return fn

    bloomberg = _label_override("bloomberg")
    blp = _label_override("blp")
    cqg = _label_override("cqg")

    def bloombergHypermedia(it, a):
        name = "bloombergHypermedia"
        obj = ORIG[name](it, a)
        cred = text(name, a[0], "اعتبارنامه")
        key = secret_key(name, obj)
        store(key, "conn:" + name)
        extra = {"Message": NO_ENGINE,
                 "CredentialLength": sc(len(cred))}
        extra.update(compat_fields(key, obj))
        return augment(obj, extra)

    def fredrs(it, a):
        name = "fredrs"
        obj = ORIG[name](it, a)
        key_len = (len(text(name, a[0], "کلید"))
                   if a else 0)
        key = secret_key(name, obj)
        store(key, "conn:" + name)
        extra = {"Message": NO_ENGINE,
                 "ApiKeyLength": sc(key_len)}
        extra.update(compat_fields(key, obj))
        return augment(obj, extra)

    def haver(it, a):
        name = "haver"
        obj = ORIG[name](it, a)
        path = text(name, a[0], "مسیر پایگاه")
        key = leaf_of(path)
        store(key, "conn:" + name)
        extra = {"Message": NO_ENGINE,
                 "Path": path,
                 "PathExists": sc(os.path.exists(path))}
        extra.update(compat_fields(key, obj))
        return augment(obj, extra)

    def _user_override(name):
        # haverview / datastreamws: user + password;
        # the password is measured by length only
        def fn(it, a):
            obj = ORIG[name](it, a)
            user = text(name, a[0], "کاربر")
            secret = text(name, a[1], "گذرواژه")
            key = leaf_of(user)
            store(key, "conn:" + name)
            extra = {"Message": NO_ENGINE,
                     "User": user,
                     "SecretLength": sc(len(secret))}
            extra.update(compat_fields(key, obj))
            return augment(obj, extra)
        return fn

    haverview = _user_override("haverview")
    datastreamws = _user_override("datastreamws")

    # ---------- new plain names (D8) ----------
    def _new_conn(name, label, texts, port=0,
                  key=None, extra=None):
        leaf = leaf_of(label)
        if key is None:
            key = leaf
        n_compat = store(key, "conn:" + name)
        d = {
            "Type": name, "NumArgs": sc(len(texts)
                                        + bool(port)),
            "LabelLength": sc(len(label)),
            "LeafLength": sc(len(leaf)),
            "PathDepth": sc(label.count("/")),
            "ValueLength": sc(sum(len(t)
                                  for t in texts)),
            "Port": sc(port),
            "Checksum": sc(csum(name)
                           + sum(csum(t) for t in texts)
                           + int(port)),
            "Stored": sc(1),
            "HasCompatConn": sc(1),
            "NumCompatSettings": sc(n_compat),
            "Connected": sc(0), "Fetched": sc(0),
            "Ordered": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)}
        if extra:
            d.update(extra)
        return struct(d)

    def bloombergEMSX(it, a):
        name = "bloombergEMSX"
        if not 0 <= len(a) <= 2:
            err(name, "شمار آرگومان نادرست است")
        label = (text(name, a[0], "برچسب اتصال")
                 if a else name)
        port = 0
        if len(a) == 2:
            v = np.asarray(a[1], dtype=float)
            if v.size != 1:
                err(name, "درگاه اسکالر لازم است")
            port = float(v.ravel()[0])
            if (port != int(port)
                    or not 1 <= port <= 65535):
                err(name, "درگاه نادرست است")
        texts = [label] if a else []
        obj = _new_conn(name, label, texts, port,
                        extra={"Label": label})
        # NumArgs counts given arguments, not the
        # defaulted label
        obj.data[0][0]["NumArgs"] = sc(len(a))
        return obj

    def haverdirect(it, a):
        name = "haverdirect"
        if len(a) != 1:
            err(name, "مسیر پایگاه لازم است")
        path = text(name, a[0], "مسیر پایگاه")
        return _new_conn(
            name, path, [path],
            extra={"Path": path,
                   "PathExists": sc(
                       os.path.exists(path))})

    def _new_user_conn(name):
        def fn(it, a):
            if len(a) != 2:
                err(name, "کاربر و گذرواژه لازم است")
            user = text(name, a[0], "کاربر")
            secret = text(name, a[1], "گذرواژه")
            return _new_conn(
                name, user, [user, secret],
                extra={"User": user,
                       "SecretLength": sc(len(secret))})
        return fn

    wds = _new_user_conn("wds")
    datascopeSelect = _new_user_conn("datascopeSelect")

    def quandl(it, a):
        name = "quandl"
        if len(a) != 1:
            err(name, "کلید لازم است")
        api_key = text(name, a[0], "کلید")
        chk = csum(name) + csum(api_key)
        return _new_conn(
            name, api_key, [api_key],
            key=f"{name}:chk{chk}",
            extra={"ApiKeyLength": sc(len(api_key))})

    def _security_args(name, a):
        if len(a) != 2:
            err(name, "برچسب اتصال و نماد لازم است")
        label = text(name, a[0], "برچسب اتصال")
        sec = text(name, a[1], "نماد")
        return label, sec

    def _reader(name, extra_zero):
        def fn(it, a):
            label, sec = _security_args(name, a)
            key = leaf_of(label)
            d = {
                "Type": name, "NumArgs": sc(2),
                "LabelLength": sc(len(label)),
                "SecurityLength": sc(len(sec)),
                "Security": sec,
                "Checksum": sc(csum(name + label + sec)),
                "Connected": sc(0), "Fetched": sc(0),
                "Ordered": sc(0),
                "Message": NO_ENGINE,
                "Simulated": sc(1)}
            d.update(extra_zero)
            d.update(compat_fields(key))
            return struct(d)
        return fn

    history = _reader("history", {})
    realtime = _reader("realtime",
                       {"Subscribed": sc(0)})

    def createOrder(it, a):
        name = "createOrder"
        label, sec = _security_args(name, a)
        key = leaf_of(label)
        n_compat = store(key, "order:" + sec, len(sec))
        return struct({
            "Type": name, "NumArgs": sc(2),
            "LabelLength": sc(len(label)),
            "SecurityLength": sc(len(sec)),
            "Security": sec,
            "Checksum": sc(csum(name + label + sec)),
            "Stored": sc(1),
            "HasCompatConn": sc(1),
            "NumCompatSettings": sc(n_compat),
            "Connected": sc(0), "Fetched": sc(0),
            "Ordered": sc(0), "Created": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    OVERRIDES = {
        "bloomberg": (bloomberg, (-1, 1)),
        "blp": (blp, (-1, 1)),
        "bloombergHypermedia": (
            bloombergHypermedia, (1, 1)),
        "fredrs": (fredrs, (-1, 1)),
        "haver": (haver, (1, 1)),
        "haverview": (haverview, (2, 1)),
        "datastreamws": (datastreamws, (2, 1)),
        "cqg": (cqg, (-1, 1)),
    }
    NEW = {
        "bloombergEMSX": (
            bloombergEMSX,
            "bloombergEMSX\nساخت تحلیلی اتصال EMSX در "
            "رجیستری سازگاری؛ اتصالی برقرار نمی‌شود و "
            "Connected صفر است.\n"
            "مثال: h=bloombergEMSX('conn817',8194);"
            " s=h.Stored;", (-1, 1)),
        "haverdirect": (
            haverdirect,
            "haverdirect\nساخت تحلیلی اتصال Haver "
            "Direct در رجیستری سازگاری؛ پایگاهی گشوده "
            "نمی‌شود و Connected صفر است.\n"
            "مثال: h=haverdirect('data817/conn817');"
            " s=h.Stored;", (1, 1)),
        "wds": (
            wds,
            "wds\nساخت تحلیلی اتصال Wind در رجیستری "
            "سازگاری؛ اتصالی برقرار نمی‌شود و "
            "Connected صفر است.\n"
            "مثال: h=wds('conn817','pw817');"
            " s=h.Stored;", (2, 1)),
        "datascopeSelect": (
            datascopeSelect,
            "datascopeSelect\nساخت تحلیلی اتصال "
            "Datascope Select در رجیستری سازگاری؛ "
            "اتصالی برقرار نمی‌شود و Connected صفر "
            "است.\n"
            "مثال: h=datascopeSelect('conn817',"
            "'pw817'); s=h.Stored;", (2, 1)),
        "quandl": (
            quandl,
            "quandl\nساخت تحلیلی اتصال Quandl در "
            "رجیستری سازگاری؛ داده‌ای گرفته نمی‌شود و "
            "Fetched صفر است.\n"
            "مثال: h=quandl('key817'); s=h.Stored;",
            (1, 1)),
        "history": (
            history,
            "history\nخواندن تحلیلی رجیستری سازگاری؛ "
            "دادهٔ تاریخی گرفته نمی‌شود و Fetched صفر "
            "است.\n"
            "مثال: h=history('conn817','sec817');"
            " s=h.Fetched;", (2, 1)),
        "realtime": (
            realtime,
            "realtime\nخواندن تحلیلی رجیستری سازگاری؛ "
            "اشتراکی ساخته نمی‌شود و Fetched و "
            "Subscribed صفرند.\n"
            "مثال: h=realtime('conn817','sec817');"
            " s=h.Fetched;", (2, 1)),
        "createOrder": (
            createOrder,
            "createOrder\nنشاندن تحلیلی قصد سفارش در "
            "رجیستری سازگاری؛ سفارشی ثبت نمی‌شود و "
            "Ordered صفر است.\n"
            "مثال: h=createOrder('conn817','sec817');"
            " s=h.Ordered;", (2, 1)),
    }

    out = {}
    for nm, (fn, arity) in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
