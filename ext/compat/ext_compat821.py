# -*- coding: utf-8 -*-
"""گام ۸۲۱ — سازگاری Financial Instruments Toolbox
(لاین ۱): نقص‌های D1 تا D8 گام ۸۱۸ (fuzz818-fa.md).
ثبت با glob خودکار ext_compat* پس از ext_fuzz818؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد (فقط
کتابخانهٔ استاندارد پایتون و numpy موجود). سبد فازینگ
گام ۸۱۸ عیناً حفظ می‌شود: هر مقدار آن سبد (کد نوع و
شمار آرگومان و نرخ و تاریخ‌ها و TenorDays و Extra و
چک‌سام و Stored و NumInstruments و NumType و Basis و
صفرهای Priced و Hedged و Simulated) بی‌تغییر ماند و
فقط رفتار واقعیِ قابل‌سنجش و میدان‌های صادقانه افزوده
شد.
۸ نام تازهٔ مستند رسمی MathWorks از بیست‌ویک نام
ساخته‌نشدهٔ کاتالوگ گام ۸۱۸: instasian و instbarrier
و instswaption و instadd و instfind و instselect و
intenvset و intenvget؛ غیبت هر بیست‌ویک نام پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۴۸۱ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۸ است. منابع رسمی (خوانده‌شده ۲۰۲۶-۱۲-۲۸):
صفحهٔ «Instrument Construction and Portfolio
Management Using Functions» در
nl.mathworks.com/help/fininst/portfolio-management.html
(سازنده‌های instasian و instbarrier و instswaption و
کارکرد instadd و instfind و instselect)؛ صفحه‌های
instasian و instbarrier و instswaption و instadd و
intenvset در mathworks.com/help/fininst (قرارداد
آرگومان‌ها)؛ و صفحهٔ «Modeling the Interest-Rate Term
Structure» در se.mathworks.com/help/fininst/
modeling-the-interest-rate-term-structure.html
(intenvset سازنده و intenvget خوانندهٔ RateSpec).
سیزده نام مستند دیگر در ماندهٔ برچسب‌خورده ماندند و
ساخته نشدند: instoptbnd و instcompound و instoptstock
و instaddfield و instdisp و asianbycrr و barrierbybls
و instoptembnd و instoptfloat و instrangefloat و
bondbyzero و swapbyzero و intenvprice. overrideها ۸
تاست: هر ۸ نام گام ۸۱۸.
هیچ موفقیتی جعل نشد: Priced و Hedged همیشه صفرند و
هیچ قیمتی محاسبه نمی‌شود، هیچ حساسیتی گرفته نمی‌شود
و هیچ پوششی ساخته نمی‌گردد. نشاندن‌ها واقعاً در
رجیستری سازگاری این فرایند ذخیره می‌شوند (Stored یک
و NumCompatSettings شمار تنظیم‌های سازگاری همان جفت
تاریخ و TotalNumInstruments جمع NumInstruments اصلی
و آن شمار) و instfind و instselect همان رجیستری را
می‌خوانند (HasCompatInst و Found و NumSelected) و
intenvset محیط نرخ را واقعاً در رجیستری محیط
می‌نشاند و intenvget همان را می‌خواند (HasEnv و
Value)، با Simulated یک.
D1 نیمه‌بسته: هر ۸ نام گام ۸۱۸ میدان Message علت
انجام‌نشدن و Kind متن واقعی نوع مستند (Bond و CBond
و Cap و Floor و Fixed و Float و Swap و CashFlow) و
شمارهای رجیستری سازگاری دارند؛ تک‌خروجی‌ها همچنان
ساختار رجیستری‌اند نه ساختار InstSet مستند با
FinObj و IndexTable و Type و Priced صفر ماند و سنجاق
ماند.
D2 نیمه‌بسته: instbond میدان CouponRate واقعیِ
ورودی و نشاندن در رجیستری سازگاری را دارد؛ هیچ قیمت
Bond از intenvprice یا bondbyzero گرفته نمی‌شود و
Priced صفر ماند و سنجاق ماند.
D3 نیمه‌بسته: instcbond میدان ConvRatio واقعیِ
ورودی و نشاندن سازگاری را دارد؛ قیمت‌گذاری با تبدیل
انجام نمی‌شود و Priced صفر ماند و سنجاق ماند.
D4 نیمه‌بسته: instcap و instfloor میدان Strike
واقعیِ ورودی و نشاندن سازگاری را دارند؛ از درخت نرخ
قیمت نمی‌گیرند و Priced صفر ماند و سنجاق ماند.
D5 نیمه‌بسته: instfixed میدان CouponRate و instfloat
میدان SpreadBps واقعیِ ورودی و نشاندن سازگاری را
دارند؛ با منحنی صفر قیمت نمی‌گیرند و Priced صفر ماند
و سنجاق ماند.
D6 نیمه‌بسته: instswap میدان LegRate واقعیِ ورودی و
نشاندن سازگاری را دارد؛ حساسیت و پوشش ریسک ندارد و
Hedged صفر ماند و سنجاق ماند.
D7 نیمه‌بسته: instcf میدان‌های NumCashFlows و
TotalAmount واقعیِ ورودی و نشاندن سازگاری را دارد؛
جریان‌ها تنزیل نمی‌شوند و Priced صفر ماند و سنجاق
ماند.
D8 نیمه‌بسته: هشت نام سادهٔ مستند مانده ساخته شد و
نشاننده‌های تازه واقعاً در رجیستری سازگاری یا محیط
می‌نشینند و instfind و instselect و intenvget همان
رجیستری‌ها را می‌خوانند؛ سیزده نام مستند دیگر
(instoptbnd و instcompound و instoptstock و
instaddfield و instdisp و asianbycrr و barrierbybls
و instoptembnd و instoptfloat و instrangefloat و
bondbyzero و swapbyzero و intenvprice) در ماندهٔ
برچسب‌خورده ماندند و ساخته نشدند و هیچ قیمت واقعی‌ای
محاسبه نمی‌شود و Priced و Hedged صفر ماندند و سنجاق
ماند.
حدس‌های برچسب‌خورده: قرارداد آرگومان ساده‌شدهٔ هر
هشت نام تازه (instasian با OptSpec و Strike و Settle
و ExerciseDates و instbarrier با OptSpec و Strike و
Settle و ExerciseDates و AmericanOpt و BarrierSpec و
Barrier و Rebate اختیاری و instswaption با OptSpec و
Strike و ExerciseDates و Spread و Settle و Maturity
برابر مستندات رسمی‌اند اما بردار چندابزاری و
InstSetOld و فهرست فرادادهٔ بی‌آرگومان شبیه‌سازی
نشد؛ instadd فقط صورت instadd(TypeString,Rate,
Settle,Maturity) را می‌گیرد؛ instfind و instselect
به‌جای InstSet مستند جفت تاریخ و instfind نام پرس‌وجوی
اختیاری می‌گیرند و شیء نقطه‌داری شبیه‌سازی نشد؛
intenvset فقط جفت‌های نام-مقدار Rates و StartDates و
EndDates و Compounding و ValuationDate اسکالر را
می‌گیرد و Disc محاسبه نمی‌شود؛ intenvget به‌جای
RateSpec مستند جفت تاریخ و نام ویژگی می‌گیرد و نبود
محیط Value صفر با HasEnv صفر می‌دهد)، و میدان‌های
شبیه‌سازی Message و Kind و CouponRate و ConvRatio و
Strike و SpreadBps و LegRate و NumCashFlows و
TotalAmount و HasCompatInst و NumCompatSettings و
TotalNumInstruments و Found و NumSelected و Selected
و HasEnv و NumEnvSettings و Value و Property. هیچ
معنای ساختگی تمام‌بسته اعلام نشد و هیچ D تمام‌بسته
نیست؛ هر هشت نیمه‌بسته‌اند.
"""


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Financial Instruments Toolbox"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    REGISTRY = {}
    ENV = {}

    NO_ENGINE = ("no Financial Instruments Toolbox "
                 "pricing engine is available; no "
                 "price was computed and no hedge "
                 "was taken")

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

    def scalar(name, v, what):
        arr = np.asarray(v, dtype=float)
        if arr.size != 1 or not np.isfinite(arr).all():
            err(name, f"{what} اسکالر متناهی لازم است")
        return float(arr.ravel()[0])

    def csum(s):
        return sum(ord(c) for c in s)

    def store(settle, maturity, setting):
        entry = REGISTRY.setdefault((settle, maturity),
                                    {})
        entry[setting] = 1
        return len(entry)

    def compat_fields(settle, maturity, obj=None):
        compat = REGISTRY.get((settle, maturity), {})
        out = {
            "HasCompatInst": sc(
                (settle, maturity) in REGISTRY),
            "NumCompatSettings": sc(len(compat))}
        if obj is not None:
            base = float(np.asarray(
                obj.data[0][0]["NumInstruments"],
                dtype=float).ravel()[0])
            out["TotalNumInstruments"] = sc(
                base + len(compat))
        return out

    def dates(name, settle, maturity):
        if settle <= 0 or maturity <= settle:
            err(name, "Settle پیش از Maturity لازم است")

    def optspec(name, v):
        t = text(name, v, "OptSpec").lower()
        if t not in ("call", "put"):
            err(name, "OptSpec باید call یا put باشد")
        return t

    # ---------- overrides (D1-D8) ----------
    KIND = {
        "instbond": "Bond", "instcbond": "CBond",
        "instcap": "Cap", "instfloor": "Floor",
        "instfixed": "Fixed", "instfloat": "Float",
        "instswap": "Swap", "instcf": "CashFlow",
    }
    ECHO = {
        "instbond": "CouponRate",
        "instcap": "Strike", "instfloor": "Strike",
        "instfixed": "CouponRate",
        "instfloat": "SpreadBps",
        "instswap": "LegRate",
    }

    def _override(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            d = obj.data[0][0]
            settle = float(np.asarray(
                d["Settle"], dtype=float).ravel()[0])
            maturity = float(np.asarray(
                d["Maturity"], dtype=float).ravel()[0])
            rate = float(np.asarray(
                d["Rate"], dtype=float).ravel()[0])
            extra_val = float(np.asarray(
                d["Extra"], dtype=float).ravel()[0])
            store(settle, maturity, "inst:" + name)
            extra = {"Message": NO_ENGINE,
                     "Kind": KIND[name]}
            if name in ECHO:
                extra[ECHO[name]] = sc(rate)
            elif name == "instcbond":
                extra["ConvRatio"] = sc(extra_val)
            elif name == "instcf":
                extra["NumCashFlows"] = sc(extra_val)
                extra["TotalAmount"] = sc(rate)
            extra.update(
                compat_fields(settle, maturity, obj))
            return augment(obj, extra)
        return fn

    OVERRIDE_FNS = {nm: _override(nm) for nm in KIND}

    # ---------- new plain names (D8) ----------
    def _new_inst(name, code, kind, rate, settle,
                  maturity, extra_val, texts, nargs,
                  specific):
        n_compat = store(settle, maturity,
                         "inst:" + name)
        d = {
            "Type": name, "Kind": kind,
            "TypeCode": sc(code), "NumArgs": sc(nargs),
            "Rate": sc(rate), "Settle": sc(settle),
            "Maturity": sc(maturity),
            "TenorDays": sc(maturity - settle),
            "Extra": sc(extra_val),
            "Checksum": sc(
                code * 100000 + round(rate * 10000)
                + int(settle) + int(maturity)
                + round(extra_val * 100)
                + sum(csum(t) for t in texts)),
            "Stored": sc(1),
            "HasCompatInst": sc(1),
            "NumCompatSettings": sc(n_compat),
            "Priced": sc(0), "Hedged": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)}
        d.update(specific)
        return struct(d)

    def instasian(it, a):
        name = "instasian"
        if len(a) != 4:
            err(name, "OptSpec و Strike و Settle و "
                      "ExerciseDates لازم است")
        spec = optspec(name, a[0])
        strike = scalar(name, a[1], "Strike")
        settle = scalar(name, a[2], "Settle")
        exercise = scalar(name, a[3], "ExerciseDates")
        if strike < 0:
            err(name, "Strike نامنفی لازم است")
        dates(name, settle, exercise)
        return _new_inst(
            name, 9, "Asian", strike, settle, exercise,
            0, [spec], 4,
            {"OptSpec": spec,
             "OptSpecLength": sc(len(spec)),
             "Strike": sc(strike),
             "ExerciseDates": sc(exercise)})

    def instbarrier(it, a):
        name = "instbarrier"
        if not 7 <= len(a) <= 8:
            err(name, "OptSpec و Strike و Settle و "
                      "ExerciseDates و AmericanOpt و "
                      "BarrierSpec و Barrier لازم است")
        spec = optspec(name, a[0])
        strike = scalar(name, a[1], "Strike")
        settle = scalar(name, a[2], "Settle")
        exercise = scalar(name, a[3], "ExerciseDates")
        american = scalar(name, a[4], "AmericanOpt")
        bspec = text(name, a[5], "BarrierSpec").upper()
        barrier = scalar(name, a[6], "Barrier")
        rebate = (scalar(name, a[7], "Rebate")
                  if len(a) == 8 else 0.0)
        if strike < 0:
            err(name, "Strike نامنفی لازم است")
        dates(name, settle, exercise)
        if american not in (0.0, 1.0):
            err(name, "AmericanOpt باید ۰ یا ۱ باشد")
        if bspec not in ("UI", "UO", "DI", "DO"):
            err(name, "BarrierSpec نادرست است")
        if barrier <= 0 or rebate < 0:
            err(name, "Barrier مثبت و Rebate نامنفی "
                      "لازم است")
        return _new_inst(
            name, 10, "Barrier", strike, settle,
            exercise, barrier, [spec, bspec], len(a),
            {"OptSpec": spec,
             "OptSpecLength": sc(len(spec)),
             "Strike": sc(strike),
             "ExerciseDates": sc(exercise),
             "AmericanOpt": sc(american),
             "BarrierSpec": bspec,
             "Barrier": sc(barrier),
             "Rebate": sc(rebate)})

    def instswaption(it, a):
        name = "instswaption"
        if len(a) != 6:
            err(name, "OptSpec و Strike و ExerciseDates"
                      " و Spread و Settle و Maturity "
                      "لازم است")
        spec = optspec(name, a[0])
        strike = scalar(name, a[1], "Strike")
        exercise = scalar(name, a[2], "ExerciseDates")
        spread = scalar(name, a[3], "Spread")
        settle = scalar(name, a[4], "Settle")
        maturity = scalar(name, a[5], "Maturity")
        if strike < 0:
            err(name, "Strike نامنفی لازم است")
        if spread < 0 or spread != int(spread):
            err(name, "Spread صحیح نامنفی لازم است")
        if exercise <= 0:
            err(name, "ExerciseDates مثبت لازم است")
        dates(name, settle, maturity)
        return _new_inst(
            name, 11, "Swaption", strike, settle,
            maturity, spread, [spec], 6,
            {"OptSpec": spec,
             "OptSpecLength": sc(len(spec)),
             "Strike": sc(strike),
             "ExerciseDates": sc(exercise),
             "Spread": sc(spread)})

    ADD_TYPES = ("Asian Barrier Bond CBond Cap CashFlow "
                 "Compound Fixed Float Floor Lookback "
                 "OptBond OptStock Swap Swaption"
                 ).split()

    def instadd(it, a):
        name = "instadd"
        if len(a) != 4:
            err(name, "TypeString و Rate و Settle و "
                      "Maturity لازم است")
        kind = text(name, a[0], "TypeString")
        if kind not in ADD_TYPES:
            err(name, "TypeString مستند لازم است")
        rate = scalar(name, a[1], "Rate")
        settle = scalar(name, a[2], "Settle")
        maturity = scalar(name, a[3], "Maturity")
        dates(name, settle, maturity)
        n_compat = store(settle, maturity, "add:" + kind)
        return struct({
            "Type": name, "Kind": kind,
            "TypeCode": sc(12), "NumArgs": sc(4),
            "Rate": sc(rate), "Settle": sc(settle),
            "Maturity": sc(maturity),
            "TenorDays": sc(maturity - settle),
            "Extra": sc(0),
            "Checksum": sc(
                12 * 100000 + round(rate * 10000)
                + int(settle) + int(maturity)
                + csum(kind)),
            "Stored": sc(1),
            "HasCompatInst": sc(1),
            "NumCompatSettings": sc(n_compat),
            "Priced": sc(0), "Hedged": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def _reader(name, code, a):
        if not 2 <= len(a) <= 3:
            err(name, "Settle و Maturity لازم است")
        settle = scalar(name, a[0], "Settle")
        maturity = scalar(name, a[1], "Maturity")
        dates(name, settle, maturity)
        query = (text(name, a[2], "پرس‌وجو")
                 if len(a) == 3 else "")
        compat = REGISTRY.get((settle, maturity), {})
        found = bool(compat) if not query else (
            "inst:" + query in compat
            or "add:" + query in compat)
        d = {
            "Type": name, "TypeCode": sc(code),
            "NumArgs": sc(len(a)),
            "Settle": sc(settle),
            "Maturity": sc(maturity),
            "TenorDays": sc(maturity - settle),
            "Checksum": sc(
                code * 100000 + int(settle)
                + int(maturity) + csum(query)),
            "HasCompatInst": sc(bool(compat)),
            "NumCompatSettings": sc(len(compat)),
            "Priced": sc(0), "Hedged": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)}
        return d, query, found, len(compat)

    def instfind(it, a):
        d, query, found, _n = _reader("instfind", 13, a)
        d["Found"] = sc(found)
        d["Query"] = query
        d["QueryLength"] = sc(len(query))
        return struct(d)

    def instselect(it, a):
        d, query, found, n = _reader("instselect", 14, a)
        d["Selected"] = sc(found)
        d["NumSelected"] = sc(n)
        d["Query"] = query
        d["QueryLength"] = sc(len(query))
        return struct(d)

    def intenvset(it, a):
        name = "intenvset"
        if len(a) < 6 or len(a) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        vals = {}
        for i in range(0, len(a), 2):
            key = text(name, a[i], "نام ویژگی")
            if key not in ("Rates", "StartDates",
                           "EndDates", "Compounding",
                           "ValuationDate"):
                err(name, "نام ویژگی ناشناخته است")
            if key in vals:
                err(name, "نام ویژگی تکراری است")
            vals[key] = scalar(name, a[i + 1], key)
        for key in ("Rates", "StartDates", "EndDates"):
            if key not in vals:
                err(name, f"{key} لازم است")
        rate = vals["Rates"]
        start = vals["StartDates"]
        end = vals["EndDates"]
        compounding = vals.get("Compounding", 2.0)
        valuation = vals.get("ValuationDate", start)
        if rate <= -1:
            err(name, "Rates بزرگ‌تر از ‎-۱ لازم است")
        dates(name, start, end)
        if compounding not in (-1.0, 1.0, 2.0, 3.0,
                               4.0, 6.0, 12.0):
            err(name, "Compounding نادرست است")
        if valuation <= 0:
            err(name, "ValuationDate مثبت لازم است")
        entry = ENV.setdefault((start, end), {})
        entry.update({
            "Rates": rate, "Compounding": compounding,
            "ValuationDate": valuation,
            "StartDates": start, "EndDates": end,
            "TenorDays": end - start})
        return struct({
            "Type": name, "Kind": "RateSpec",
            "TypeCode": sc(15), "NumArgs": sc(len(a)),
            "Rates": sc(rate), "StartDates": sc(start),
            "EndDates": sc(end),
            "Compounding": sc(compounding),
            "ValuationDate": sc(valuation),
            "TenorDays": sc(end - start),
            "Checksum": sc(
                15 * 100000 + round(rate * 10000)
                + int(start) + int(end)
                + int(compounding)),
            "Stored": sc(1),
            "HasEnv": sc(1),
            "NumEnvSettings": sc(len(entry)),
            "Priced": sc(0), "Hedged": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    def intenvget(it, a):
        name = "intenvget"
        if len(a) != 3:
            err(name, "StartDates و EndDates و نام "
                      "ویژگی لازم است")
        start = scalar(name, a[0], "StartDates")
        end = scalar(name, a[1], "EndDates")
        prop = text(name, a[2], "نام ویژگی")
        dates(name, start, end)
        if prop not in ("Rates", "Compounding",
                        "ValuationDate", "TenorDays",
                        "StartDates", "EndDates"):
            err(name, "نام ویژگی ناشناخته است")
        entry = ENV.get((start, end), {})
        value = entry.get(prop, 0.0)
        return struct({
            "Type": name, "Kind": "RateSpec",
            "TypeCode": sc(16), "NumArgs": sc(3),
            "StartDates": sc(start), "EndDates": sc(end),
            "TenorDays": sc(end - start),
            "Property": prop,
            "PropertyLength": sc(len(prop)),
            "Value": sc(value),
            "Checksum": sc(
                16 * 100000 + int(start) + int(end)
                + csum(prop)),
            "HasEnv": sc(bool(entry)),
            "NumEnvSettings": sc(len(entry)),
            "Priced": sc(0), "Hedged": sc(0),
            "Message": NO_ENGINE,
            "Simulated": sc(1)})

    OVERRIDES = {
        "instbond": (3, 1), "instcbond": (4, 1),
        "instcap": (3, 1), "instfloor": (3, 1),
        "instfixed": (3, 1), "instfloat": (3, 1),
        "instswap": (3, 1), "instcf": (3, 1),
    }
    NEW = {
        "instasian": (
            instasian,
            "instasian\nساخت تحلیلی ابزار Asian در "
            "رجیستری سازگاری؛ قیمتی محاسبه نمی‌شود و "
            "Priced صفر است.\n"
            "مثال: h=instasian('call',100,738821,"
            "739821); s=h.Stored;", (4, 1)),
        "instbarrier": (
            instbarrier,
            "instbarrier\nساخت تحلیلی ابزار Barrier "
            "در رجیستری سازگاری؛ قیمتی محاسبه نمی‌شود "
            "و Priced صفر است.\n"
            "مثال: h=instbarrier('put',112,738822,"
            "739822,0,'DO',101); s=h.Stored;",
            (-1, 1)),
        "instswaption": (
            instswaption,
            "instswaption\nساخت تحلیلی ابزار Swaption "
            "در رجیستری سازگاری؛ قیمتی محاسبه نمی‌شود "
            "و Priced صفر است.\n"
            "مثال: h=instswaption('call',0.03,739823,"
            "10,738823,740823); s=h.Stored;", (6, 1)),
        "instadd": (
            instadd,
            "instadd\nنشاندن تحلیلی ابزار در رجیستری "
            "سازگاری؛ قیمتی محاسبه نمی‌شود و Priced "
            "صفر است.\n"
            "مثال: h=instadd('Cap',0.035,738824,"
            "739824); s=h.Stored;", (4, 1)),
        "instfind": (
            instfind,
            "instfind\nخواندن تحلیلی رجیستری سازگاری؛ "
            "مجموعهٔ InstSet برنمی‌گردد و Priced صفر "
            "است.\n"
            "مثال: a=instbond(0.04,738825,739825);"
            " h=instfind(738825,739825,'instbond');"
            " s=h.Found;", (-1, 1)),
        "instselect": (
            instselect,
            "instselect\nخواندن تحلیلی رجیستری "
            "سازگاری؛ زیرمجموعهٔ InstSet برنمی‌گردد و "
            "Priced صفر است.\n"
            "مثال: a=instbond(0.04,738826,739826);"
            " h=instselect(738826,739826);"
            " s=h.NumSelected;", (-1, 1)),
        "intenvset": (
            intenvset,
            "intenvset\nنشاندن تحلیلی محیط نرخ در "
            "رجیستری محیط؛ Disc و قیمتی محاسبه "
            "نمی‌شود و Priced صفر است.\n"
            "مثال: h=intenvset('Rates',0.05,"
            "'StartDates',738827,'EndDates',739827);"
            " s=h.Stored;", (-1, 1)),
        "intenvget": (
            intenvget,
            "intenvget\nخواندن تحلیلی رجیستری محیط؛ "
            "قیمتی محاسبه نمی‌شود و Priced صفر است.\n"
            "مثال: r=intenvset('Rates',0.05,"
            "'StartDates',738828,'EndDates',739828);"
            " h=intenvget(738828,739828,'Rates');"
            " s=h.Value;", (3, 1)),
    }

    out = {}
    for nm, arity in OVERRIDES.items():
        out[nm] = (OVERRIDE_FNS[nm], ORIG_HELP[nm],
                   arity, ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
