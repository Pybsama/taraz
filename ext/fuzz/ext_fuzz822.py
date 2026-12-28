"""گام ۸۲۲ — هستهٔ Econometrics Toolbox (لاین ۲).

نامزد نخست Trading Toolbox در PHASES-fa.md و
DOCS-fa.md صفر بار آمده، اما گام ۸۱۸ آن را صادقانه رد
کرده بود: نام‌های هسته‌اش bloombergEMSX و emsx و
xtrader و createOrder همان مانده‌های D8 گام ۸۱۴
Datafeed هستند و سند جاری‌شان زیر Datafeed است، پس
ساختنشان زیر این نام شمارش دوباره بود؛ Risk Management
Toolbox نیز در PHASES-fa.md یک بار آمده و شرط صفر-بار
را ندارد. در برابر، Econometrics Toolbox در هر دو فایل
صفر بار آمده و هرگز ساخته نشده بود. از فهرست رسمی
MathWorks سی‌ودو نام سادهٔ مستند شمرده و پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۶۴۸۱ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۸ است): بیست‌ودو نام غایب بود و ده نام
arima و garch و egarch و gjr و vecm و ssm و dssm و
regARIMA و bayeslm و conjugateblm از پیش حاضر بودند و
ساخته نشدند. این گام هشت سازندهٔ هسته را می‌سازد و
چهارده نام مستند دیگر غایب و در مانده‌اند و ساخته
نشدند: mixsemiconjugateblm و msVAR و tsVAR و threshold
و sampleroptions و recreg و i10test و gctest و lmctest
و jcontest و lagmatrix و price2ret و ret2price و
fitrepanel. قراردادها از مستندات رسمی MathWorks:
varm(numseries,numlags) مدل VAR؛ bayesvarm(numseries,
numlags) مدل Bayesian VAR با پیشین پخش؛
normalbvarm(numseries,numlags) مدل Bayesian VAR با
پیشین نرمال همیوغ و کوواریانس ثابت؛ و سازنده‌های
semiconjugateblm و diffuseblm و empiricalblm و
customblm و mixconjugateblm هر یک با NumPredictors مدل
رگرسیون خطی بیزی با پیشین خود می‌سازند و بُعد بتا
NumPredictors+1 است (با عرض از مبدأ). موتور برآورد
واقعی نیست: هیچ پارامتری برآورد نمی‌شود، هیچ پیش‌بینی
و شبیه‌سازی پسینی گرفته نمی‌شود و Estimated و
Forecasted همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
واقعی حالت و رجیستری درحافظه است: هر سازنده واقعاً در
رجیستری این فرایند ذخیره می‌شود (Stored یک و NumModels
شمار مدل‌های همان جفت بُعد و NumType شمار همان نوع
برای آن جفت) و TotalParams و Checksum از ورودی‌ها با
فرم بسته بازمحاسبه می‌شوند، با Simulated یک. این مرز
در D1 تا D8 fuzz822-fa.md ثبت است. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    cat = "Econometrics Toolbox"
    REGISTRY = {}
    # name -> (code, kind) kind: var | blm
    SPECS = {
        "varm": (1, "var"),
        "bayesvarm": (2, "var"),
        "normalbvarm": (3, "var"),
        "semiconjugateblm": (4, "blm"),
        "diffuseblm": (5, "blm"),
        "empiricalblm": (6, "blm"),
        "customblm": (7, "blm"),
        "mixconjugateblm": (8, "blm"),
    }

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def posint(name, v, what, lo):
        arr = np.asarray(v, dtype=float)
        if arr.size != 1 or not np.isfinite(arr).all():
            err(name, f"{what} اسکالر متناهی لازم است")
        x = float(arr.ravel()[0])
        if x != int(x) or x < lo:
            err(name, f"{what} عدد صحیح دست‌کم {lo} لازم است")
        return int(x)

    def make(name):
        code, kind = SPECS[name]
        nargs = 2 if kind == "var" else 1

        def fn(it, a):
            if len(a) != nargs:
                err(name, "شمار آرگومان نادرست است")
            if kind == "var":
                dim1 = posint(name, a[0], "numseries", 1)
                dim2 = posint(name, a[1], "numlags", 0)
                total = (dim1 * (dim1 * dim2 + 1)
                         + dim1 * (dim1 + 1) // 2)
            else:
                dim1 = posint(name, a[0],
                              "NumPredictors", 1)
                dim2 = dim1 + 1
                total = dim2 + 1
            checksum = (code * 100000 + dim1 * 1000
                        + dim2 * 10 + total)
            REGISTRY[(name, dim1, dim2)] = checksum
            n_models = sum(
                1 for (_, d1, d2) in REGISTRY
                if d1 == dim1 and d2 == dim2)
            n_type = sum(
                1 for (nm, d1, d2) in REGISTRY
                if d1 == dim1 and d2 == dim2
                and nm == name)
            return struct({
                "Type": name,
                "TypeCode": sc(code),
                "NumArgs": sc(len(a)),
                "Dim1": sc(dim1),
                "Dim2": sc(dim2),
                "TotalParams": sc(total),
                "Checksum": sc(checksum),
                "Stored": sc(1),
                "NumModels": sc(n_models),
                "NumType": sc(n_type),
                "Estimated": sc(0), "Forecasted": sc(0),
                "Simulated": sc(1)})
        return fn

    DESC = {
        "varm": "ساخت تحلیلی مدل VAR در رجیستری؛ "
                "پارامتری برآورد نمی‌شود.",
        "bayesvarm": "ساخت تحلیلی مدل Bayesian VAR در "
                     "رجیستری؛ پارامتری برآورد نمی‌شود.",
        "normalbvarm": "ساخت تحلیلی مدل Bayesian VAR "
                       "نرمال در رجیستری؛ برآوردی نیست.",
        "semiconjugateblm": "ساخت تحلیلی مدل بیزی "
                            "نیمه‌همیوغ در رجیستری؛ "
                            "برآوردی نیست.",
        "diffuseblm": "ساخت تحلیلی مدل بیزی پخش در "
                      "رجیستری؛ برآوردی نیست.",
        "empiricalblm": "ساخت تحلیلی مدل بیزی تجربی در "
                        "رجیستری؛ برآوردی نیست.",
        "customblm": "ساخت تحلیلی مدل بیزی سفارشی در "
                     "رجیستری؛ برآوردی نیست.",
        "mixconjugateblm": "ساخت تحلیلی مدل بیزی آمیختهٔ "
                           "همیوغ در رجیستری؛ برآوردی "
                           "نیست.",
    }
    EX = {
        "varm": "h=varm(2,4); s=h.Stored;",
        "bayesvarm": "h=bayesvarm(3,4); s=h.Stored;",
        "normalbvarm": "h=normalbvarm(3,1); s=h.Stored;",
        "semiconjugateblm": "h=semiconjugateblm(3);"
                            " s=h.Stored;",
        "diffuseblm": "h=diffuseblm(3); s=h.Stored;",
        "empiricalblm": "h=empiricalblm(3); s=h.Stored;",
        "customblm": "h=customblm(3); s=h.Stored;",
        "mixconjugateblm": "h=mixconjugateblm(3);"
                           " s=h.Stored;",
    }
    ARITY = {nm: ((2 if SPECS[nm][1] == "var" else 1), 1)
             for nm in SPECS}

    out = {}
    for nm in SPECS:
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (make(nm), help_text, ARITY[nm], cat)
    return out
