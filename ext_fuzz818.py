"""گام ۸۱۸ — هستهٔ Financial Instruments Toolbox (لاین ۲).

Financial Instruments Toolbox در PHASES-fa.md و
DOCS-fa.md صفر بار آمده و هرگز ساخته نشده بود.
نامزدهای صادقانه ردشده: Database Toolbox و Instrument
Control Toolbox و Image Acquisition Toolbox و Data
Acquisition Toolbox و Risk Management Toolbox چون نامشان
در PHASES-fa.md یک بار آمده و شرط صفر-بار را ندارند؛
OPC Toolbox با آن‌که صفر بار آمده، از ۲۷ نام مستند
بررسی‌شده فقط چهار نام opcroot و dagroup و daitem و
opcDataAccessExplorer غایب‌اند و بقیه از پیش حاضرند، پس
به هشت نمی‌رسد؛ Trading Toolbox نیز صفر بار آمده اما
نام‌های هسته‌اش (bloombergEMSX و emsx و xtrader و
createOrder) همان مانده‌های D8 گام ۸۱۴ Datafeed
هستند و سند جاری‌شان زیر Datafeed است، پس ساختنشان
زیر این نام شمارش دوباره بود. در برابر، از فهرست رسمی
سازنده‌های ابزار Financial Instruments Toolbox در
MathWorks دست‌کم بیست‌ونه نام سادهٔ مستند شمرده شد و
غیبت هر بیست‌ونه نام پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۴۶۵
بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۸ است). این گام هشت سازندهٔ هسته را می‌سازد و
بیست‌ویک نام مستند دیگر غایب و در مانده‌اند و ساخته
نشدند: instasian و instbarrier و instoptbnd و
instcompound و instoptstock و instswaption و instadd و
instaddfield و instdisp و instfind و instselect و
intenvset و intenvget و asianbycrr و barrierbybls و
instoptembnd و instoptfloat و instrangefloat و
bondbyzero و swapbyzero و intenvprice؛ دو نام cfamounts
و cfdates از پیش حاضر بودند و ساخته نشدند.
قراردادها از مستندات رسمی MathWorks:
instbond(CouponRate,Settle,Maturity) مجموعهٔ Bond؛
instcbond(CouponRate,Settle,Maturity,ConvRatio) مجموعهٔ
CBond؛ instcap(Strike,Settle,Maturity) مجموعهٔ Cap و
Settle پیش از Maturity؛ instfloor(Strike,Settle,
Maturity) مجموعهٔ Floor؛ instfixed(CouponRate,Settle,
Maturity) مجموعهٔ Fixed؛ instfloat(Spread,Settle,
Maturity) مجموعهٔ Float و Spread بر حسب نقطهٔ پایه؛
instswap(LegRate,Settle,Maturity) مجموعهٔ Swap؛
instcf(CFlowAmounts,CFlowDates,Settle) مجموعهٔ
CashFlow. موتور قیمت‌گذاری واقعی نیست: هیچ قیمتی
محاسبه نمی‌شود، هیچ حساسیتی گرفته نمی‌شود و Priced و
Hedged همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ واقعی
حالت و رجیستری درحافظه است: هر سازنده واقعاً در
رجیستری این فرایند ذخیره می‌شود (Stored یک و
NumInstruments شمار ابزارهای همان جفت تاریخ و NumType
شمار همان نوع برای آن جفت) و TenorDays و Checksum از
ورودی‌ها بازمحاسبه می‌شوند، با Simulated یک. این مرز
در D1 تا D8 fuzz818-fa.md ثبت است. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    cat = "Financial Instruments Toolbox"
    REGISTRY = {}
    # name -> (code, nargs, nonnegative_rate)
    SPECS = {
        "instbond": (1, 3, True),
        "instcbond": (2, 4, True),
        "instcap": (3, 3, True),
        "instfloor": (4, 3, True),
        "instfixed": (5, 3, True),
        "instfloat": (6, 3, False),
        "instswap": (7, 3, False),
        "instcf": (8, 3, False),
    }

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def scalar(name, v, what):
        arr = np.asarray(v, dtype=float)
        if arr.size != 1 or not np.isfinite(arr).all():
            err(name, f"{what} اسکالر متناهی لازم است")
        return float(arr.ravel()[0])

    def make(name):
        code, nargs, nonneg = SPECS[name]

        def fn(it, a):
            if len(a) != nargs:
                err(name, "شمار آرگومان نادرست است")
            extra = 0.0
            if name == "instcf":
                amounts = np.asarray(a[0], dtype=float)
                dates = np.asarray(a[1], dtype=float)
                if (amounts.size < 1
                        or amounts.shape != dates.shape
                        or not np.isfinite(amounts).all()
                        or not np.isfinite(dates).all()):
                    err(name, "مبلغ و تاریخ جریان هم‌اندازه"
                              " لازم است")
                rate = float(amounts.sum())
                settle = scalar(name, a[2], "Settle")
                maturity = float(dates.max())
                extra = float(amounts.size)
                if settle <= 0 or dates.min() <= settle:
                    err(name, "تاریخ جریان پس از Settle"
                              " لازم است")
            else:
                rate = scalar(name, a[0], "نرخ")
                settle = scalar(name, a[1], "Settle")
                maturity = scalar(name, a[2], "Maturity")
                if nonneg and rate < 0:
                    err(name, "نرخ نامنفی لازم است")
                if settle <= 0 or maturity <= settle:
                    err(name, "Settle پیش از Maturity"
                              " لازم است")
                if name == "instcbond":
                    extra = scalar(name, a[3], "ConvRatio")
                    if extra <= 0:
                        err(name, "ConvRatio مثبت لازم است")
            checksum = (code * 100000
                        + round(rate * 10000)
                        + int(settle) + int(maturity)
                        + round(extra * 100))
            REGISTRY[(name, settle, maturity)] = checksum
            n_inst = sum(
                1 for (_, s, m) in REGISTRY
                if s == settle and m == maturity)
            n_type = sum(
                1 for (nm, s, m) in REGISTRY
                if s == settle and m == maturity
                and nm == name)
            return struct({
                "Type": name,
                "TypeCode": sc(code),
                "NumArgs": sc(len(a)),
                "Rate": sc(rate),
                "Settle": sc(settle),
                "Maturity": sc(maturity),
                "TenorDays": sc(maturity - settle),
                "Extra": sc(extra),
                "Checksum": sc(checksum),
                "Stored": sc(1),
                "NumInstruments": sc(n_inst),
                "NumType": sc(n_type),
                "Basis": sc(0),
                "Priced": sc(0), "Hedged": sc(0),
                "Simulated": sc(1)})
        return fn

    DESC = {
        "instbond": "ساخت تحلیلی ابزار Bond در رجیستری؛ "
                    "قیمتی محاسبه نمی‌شود.",
        "instcbond": "ساخت تحلیلی ابزار CBond در "
                     "رجیستری؛ قیمتی محاسبه نمی‌شود.",
        "instcap": "ساخت تحلیلی ابزار Cap در رجیستری؛ "
                   "قیمتی محاسبه نمی‌شود.",
        "instfloor": "ساخت تحلیلی ابزار Floor در "
                     "رجیستری؛ قیمتی محاسبه نمی‌شود.",
        "instfixed": "ساخت تحلیلی ابزار Fixed در "
                     "رجیستری؛ قیمتی محاسبه نمی‌شود.",
        "instfloat": "ساخت تحلیلی ابزار Float در "
                     "رجیستری؛ قیمتی محاسبه نمی‌شود.",
        "instswap": "ساخت تحلیلی ابزار Swap در رجیستری؛ "
                    "قیمتی محاسبه نمی‌شود.",
        "instcf": "ساخت تحلیلی ابزار CashFlow در "
                  "رجیستری؛ قیمتی محاسبه نمی‌شود.",
    }
    EX = {
        "instbond": "h=instbond(0.04,738000,739000);"
                    " s=h.Stored;",
        "instcbond": "h=instcbond(0.03,738000,739000,1.5);"
                     " s=h.Stored;",
        "instcap": "h=instcap(0.035,738000,739000);"
                   " s=h.Stored;",
        "instfloor": "h=instfloor(0.03,738000,739000);"
                     " s=h.Stored;",
        "instfixed": "h=instfixed(0.03,738000,739000);"
                     " s=h.Stored;",
        "instfloat": "h=instfloat(2,738000,739000);"
                     " s=h.Stored;",
        "instswap": "h=instswap(0.025,738000,739000);"
                    " s=h.Stored;",
        "instcf": "h=instcf([5 105],[738500 739000],"
                  "738000); s=h.Stored;",
    }
    ARITY = {nm: (SPECS[nm][1], 1) for nm in SPECS}

    out = {}
    for nm in SPECS:
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (make(nm), help_text, ARITY[nm], cat)
    return out
