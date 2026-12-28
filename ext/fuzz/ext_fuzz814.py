"""گام ۸۱۴ — هستهٔ Datafeed Toolbox (لاین ۲).

Datafeed Toolbox در PHASES-fa.md و DOCS-fa.md صفر بار
آمده و هرگز ساخته نشده بود. نامزدهای صادقانه ردشده:
MATLAB Coder و Simulink Compiler و DDS Blockset و
Simulink Check و Simulink Design Optimization چون
API اصلی‌شان نقطه‌دار است (coder.* و compiler.build.*
و dds.* و ModelAdvisor.* و sdo.*) و نام سادهٔ مستندشان
به هشت نمی‌رسد؛ Simscape Multibody با پنج نام سادهٔ
smimport و smexport و smwritevideo و smreadvideo و
smupdate کمتر از هشت است؛ Spreadsheet Link نیز
تابع‌هایش سمت اکسل (ML*) است و نام سادهٔ متلبی‌اش به
هشت نمی‌رسد. در برابر، از فهرست رسمی توابع Datafeed
Toolbox در MathWorks دست‌کم بیست‌وپنج نام سادهٔ مستند
شمرده شد و غیبتشان پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۴۴۹ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۸
است): هفده سازندهٔ اتصال و هشت نام دیگر. این گام هشت
سازندهٔ هسته را می‌سازد و هفده نام مستند دیگر غایب و
در مانده‌اند و ساخته نشدند: bloombergEMSX و emsx و
haverdirect و xtrader و wds و datascopeSelect و
quandl و bpipe و blpsrv و history و realtime و
createOrder و createInstrument و createNotifier و
startUp و currencies و databases؛ دو نام fetch و
getdata و series و category از پیش حاضر بودند.
قراردادها از مستندات رسمی MathWorks: bloomberg و blp
اتصال Bloomberg Desktop می‌سازند؛
bloombergHypermedia(credentials) اتصال Hypermedia؛
fredrs اتصال REST به FRED؛ haver(path) اتصال پایگاه
محلی Haver Analytics؛ haverview(user,password) اتصال
ابری HaverView؛ datastreamws(user,password) اتصال
Datastream Web Services؛ cqg اتصال CQG می‌سازد.
موتور واقعی نیست: هیچ اتصالی به هیچ ارائه‌دهنده‌ای
برقرار نمی‌شود، هیچ داده‌ای گرفته نمی‌شود و هیچ
سفارشی ثبت نمی‌گردد و Connected و Fetched و Ordered
همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ واقعی حالت
و رجیستری درحافظه است: هر سازنده واقعاً در رجیستری
این فرایند ذخیره می‌شود (Stored یک و NumConnections
شمار اتصال‌های همان برچسب و NumProvider شمار همان
ارائه‌دهنده برای آن برچسب) و گذرواژه و کلید فقط با
طول و چک‌سام سنجیده می‌شوند و مقدارشان ذخیره نمی‌شود،
با Simulated یک. این مرز در D1 تا D8 fuzz814-fa.md
ثبت است. سیم‌کشی با glob خودکار ext_*.py در mr.py
است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Datafeed Toolbox"
    REGISTRY = {}
    # name -> (code, min_args, max_args, second_kind)
    SPECS = {
        "bloomberg": (1, 0, 2, "port"),
        "blp": (2, 0, 2, "port"),
        "bloombergHypermedia": (3, 1, 1, None),
        "fredrs": (4, 0, 1, None),
        "haver": (5, 1, 1, None),
        "haverview": (6, 2, 2, "secret"),
        "datastreamws": (7, 2, 2, "secret"),
        "cqg": (8, 0, 2, "port"),
    }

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

    def make(name):
        code, lo, hi, second = SPECS[name]

        def fn(it, a):
            if not lo <= len(a) <= hi:
                err(name, "شمار آرگومان نادرست است")
            texts = []
            port = 0
            if a:
                texts.append(text(name, a[0],
                                  "برچسب اتصال"))
            if len(a) == 2:
                if second == "port":
                    v = np.asarray(a[1], dtype=float)
                    if v.size != 1:
                        err(name, "درگاه اسکالر لازم است")
                    port = float(v.ravel()[0])
                    if (port != int(port)
                            or not 1 <= port <= 65535):
                        err(name, "درگاه نادرست است")
                else:
                    texts.append(text(name, a[1],
                                      "گذرواژه"))
            label = texts[0] if texts else name
            leaf = label.rsplit("/", 1)[-1]
            depth = label.count("/")
            checksum = (sum(ord(c) for c in name)
                        + sum(sum(ord(c) for c in t)
                              for t in texts)
                        + int(port))
            # only lengths/checksum kept; secret values
            # themselves are never stored
            REGISTRY[(name, leaf)] = checksum
            n_conn = sum(1 for (_, lf) in REGISTRY
                         if lf == leaf)
            n_prov = sum(1 for (nm, lf) in REGISTRY
                         if lf == leaf and nm == name)
            return struct({
                "Type": name,
                "ProviderCode": sc(code),
                "NumArgs": sc(len(a)),
                "LabelLength": sc(len(label)),
                "LeafLength": sc(len(leaf)),
                "PathDepth": sc(depth),
                "ValueLength": sc(sum(len(t)
                                      for t in texts)),
                "Port": sc(port),
                "Checksum": sc(checksum),
                "Stored": sc(1),
                "NumConnections": sc(n_conn),
                "NumProvider": sc(n_prov),
                "Connected": sc(0), "Fetched": sc(0),
                "Ordered": sc(0), "Simulated": sc(1)})
        return fn

    DESC = {
        "bloomberg": "ساخت تحلیلی اتصال Bloomberg در "
                     "رجیستری؛ اتصالی برقرار نمی‌شود.",
        "blp": "ساخت تحلیلی اتصال Bloomberg Desktop در "
               "رجیستری؛ اتصالی برقرار نمی‌شود.",
        "bloombergHypermedia": "ساخت تحلیلی اتصال "
                               "Hypermedia در رجیستری؛ "
                               "اتصالی برقرار نمی‌شود.",
        "fredrs": "ساخت تحلیلی اتصال FRED REST در "
                  "رجیستری؛ اتصالی برقرار نمی‌شود.",
        "haver": "ساخت تحلیلی اتصال Haver محلی در "
                 "رجیستری؛ اتصالی برقرار نمی‌شود.",
        "haverview": "ساخت تحلیلی اتصال HaverView در "
                     "رجیستری؛ اتصالی برقرار نمی‌شود.",
        "datastreamws": "ساخت تحلیلی اتصال Datastream "
                        "در رجیستری؛ اتصالی برقرار "
                        "نمی‌شود.",
        "cqg": "ساخت تحلیلی اتصال CQG در رجیستری؛ "
               "اتصالی برقرار نمی‌شود.",
    }
    EX = {
        "bloomberg": "h=bloomberg('conn814',8194);"
                     " s=h.Stored;",
        "blp": "h=blp('conn814',8194); s=h.Stored;",
        "bloombergHypermedia":
            "h=bloombergHypermedia('cred814');"
            " s=h.Stored;",
        "fredrs": "h=fredrs('key814'); s=h.Stored;",
        "haver": "h=haver('data814/conn814');"
                 " s=h.Stored;",
        "haverview": "h=haverview('conn814','pw814');"
                     " s=h.Stored;",
        "datastreamws":
            "h=datastreamws('conn814','pw814');"
            " s=h.Stored;",
        "cqg": "h=cqg('conn814',1234); s=h.Stored;",
    }
    ARITY = {"bloomberg": (-1, 1), "blp": (-1, 1),
             "bloombergHypermedia": (1, 1),
             "fredrs": (-1, 1), "haver": (1, 1),
             "haverview": (2, 1),
             "datastreamws": (2, 1), "cqg": (-1, 1)}

    out = {}
    for nm in SPECS:
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (make(nm), help_text, ARITY[nm], cat)
    return out
