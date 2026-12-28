"""گام ۷۷۰ — هستهٔ Preferences و Environment متلب (لاین ۲).

نامزدها سنجیده شدند: MATLAB Coder و Simulink Coder و
Simulink Check و Polyspace هر یک در استخر بررسی‌شده سه
نام ساده و Simulink Design Verifier چهار و Simscape
Battery/Driveline/Fluids چهار و DO/IEC Qualification
چهار و Simulink Design Optimization دو و HDL Verifier
دو (hdlsetup از پیش بود) و Simscape Multibody سه و
بلاک‌ست‌های Motor/Powertrain/Vehicle/Aerospace سه نام
ساده داشتند؛ API اصلی آن‌ها نقطه‌دار (coder.* و
sdo.* و Advisor.*) یا کتابخانهٔ بلوک است و هر ده گروه
به کمتر از بیست نام رد شدند. Preferences/Environment
که گام ۷۶۲ واجد شرایط و برای بعد گذاشته بود برگزیده
شد: ۳۲ نام سادهٔ مستند غایب پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۱۸۵
بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۳۲ است؛ پنج نام ترجیح هم‌زمان در ext_compat769 لاین ۱ نیز آمد و آن نسخه override می‌شود). قراردادها از صفحه‌های رسمی MathWorks
خوانده شد: prefdir() و getpref/setpref/addpref/rmpref/
ispref با گروه و ترجیح و مقدار پیش‌فرض، preferences،
matlabroot و userpath با reset، computer با arch و
خروجی سه‌تایی maxSize و endian، ispc/ismac/isunix/
islinux، ver و license با test/checkout/inuse، inmem()
با خروجی دوتایی، memory() با میدان‌های مستند،
maxNumCompThreads() با مقدار قبلی، restoredefaultpath() با
مسیر قبلی، rehash با toolbox/toolboxcache/pathreset،
matlabrc() و path2rc() و savepath() با وضعیت صفر، genpath،
bench با ماتریس زمان، whatsnew، opengl با info و save،
rendererinfo، more و beep() با on/off و commandwindow.
محیط واقعی نیست: هیچ فایل ترجیح و مسیر جست‌وجوی واقعی
و پنجره و GPU و زمان‌سنجی و صدایی در کار نیست؛ هستهٔ
تحلیلی درحافظه است (رجیستری ترجیح‌ها، مسیر شبیه‌سازی،
ثابت‌های محیط لینوکس شبیه‌سازی‌شده، شمارنده‌های حالت)
و این مرز در D1 تا D8 ثبت است و هیچ عددی به‌نام واقعیت
ساخته نشد. سیم‌کشی با glob خودکار ext_*.py در mr.py
است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""

import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "PreferencesEnvironment"

    NAMES = ("prefdir getpref setpref addpref rmpref "
             "ispref preferences matlabroot userpath "
             "computer ispc ismac isunix islinux ver "
             "license inmem memory maxNumCompThreads "
             "restoredefaultpath rehash matlabrc path2rc "
             "savepath genpath bench whatsnew opengl "
             "rendererinfo more beep commandwindow").split()

    state = {
        "prefs": {},          # group -> {pref: value}
        "userpath": "/simulated/user",
        "threads": 4,
        "path": ["/simulated/matlab/toolbox"],
        "more": "off", "more_lines": 25,
        "beep": "on", "beep_count": 0,
        "opengl": "software",
        "rehash_count": 0, "focus_count": 0,
        "matlabrc_count": 0, "checked_out": [],
    }
    DEFAULT_PATH = ["/simulated/matlab/toolbox"]
    DEFAULT_USERPATH = "/simulated/user"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def scalar(name, v, what="مقدار"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def text(name, v, what="متن", allow_empty=False):
        t = text_of(v)
        if t is None or (not t and not allow_empty):
            err(name, f"{what} متن لازم است")
        return t

    def no_args(name, a):
        if a:
            err(name, "ورودی نمی‌گیرد")

    def ident(name, v, what):
        t = text(name, v, what)
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", t):
            err(name, f"{what} شناسهٔ معتبر باشد")
        return t

    def store_value(name, v):
        t = text_of(v)
        if t is not None:
            return t
        try:
            return np.array(as_array(v), dtype=float)
        except Exception:
            err(name, "مقدار متن یا عددی باشد")

    # ---------- preferences() registry ----------
    def prefdir(it, a):
        no_args("prefdir", a)
        return "/simulated/matlab/prefdir"

    def getpref(it, a):
        prefs = state["prefs"]
        if len(a) == 0:
            return struct({g: struct(dict(p))
                           for g, p in prefs.items()}
                          or {"Empty": sc(1)})
        group = ident("getpref", a[0], "group")
        if len(a) == 1:
            if group not in prefs:
                err("getpref", f"گروه نیست: {group}")
            return struct(dict(prefs[group]))
        pref = ident("getpref", a[1], "pref")
        if len(a) > 3:
            err("getpref", "ورودی اضافه")
        if group in prefs and pref in prefs[group]:
            v = prefs[group][pref]
            return v.copy() if isinstance(v, np.ndarray) else v
        if len(a) == 3:
            return store_value("getpref", a[2])
        err("getpref", f"ترجیح نیست: {group}.{pref}")

    def set_pref(name):
        def fn(it, a):
            if len(a) != 3:
                err(name, "group و pref و value لازم است")
            group = ident(name, a[0], "group")
            pref = ident(name, a[1], "pref")
            value = store_value(name, a[2])
            if name == "setpref" and pref not in \
                    state["prefs"].get(group, {}):
                err(name, f"ترجیح نیست: {group}.{pref}")
            state["prefs"].setdefault(group, {})[pref] = value
            return struct({
                "Type": name, "Group": group, "Pref": pref,
                "NumPrefs": sc(len(state["prefs"][group])),
                "NumGroups": sc(len(state["prefs"]))})
        return fn

    def rmpref(it, a):
        prefs = state["prefs"]
        if len(a) not in (1, 2):
            err("rmpref", "group و pref اختیاری لازم است")
        group = ident("rmpref", a[0], "group")
        if group not in prefs:
            err("rmpref", f"گروه نیست: {group}")
        if len(a) == 1:
            del prefs[group]
            return struct({"Type": "rmpref", "Group": group,
                           "Removed": sc(1),
                           "NumGroups": sc(len(prefs))})
        pref = ident("rmpref", a[1], "pref")
        if pref not in prefs[group]:
            err("rmpref", f"ترجیح نیست: {group}.{pref}")
        del prefs[group][pref]
        return struct({"Type": "rmpref", "Group": group,
                       "Pref": pref, "Removed": sc(1),
                       "NumPrefs": sc(len(prefs[group]))})

    def ispref(it, a):
        if len(a) not in (1, 2):
            err("ispref", "group و pref اختیاری لازم است")
        group = ident("ispref", a[0], "group")
        if len(a) == 1:
            return sc(1 if group in state["prefs"] else 0)
        pref = ident("ispref", a[1], "pref")
        return sc(1 if pref in state["prefs"].get(group, {})
                  else 0)

    def preferences(it, a):
        if len(a) > 1:
            err("preferences", "ورودی اضافه")
        if a:
            text("preferences", a[0], "topic")
        return struct({
            "Type": "preferences", "DialogOpen": sc(0),
            "NumGroups": sc(len(state["prefs"])),
            "PrefDirLength": sc(len(prefdir(it, [])))})

    # ---------- roots and platform ----------
    def matlabroot(it, a):
        no_args("matlabroot", a)
        return "/simulated/matlab"

    def userpath(it, a):
        if len(a) > 1:
            err("userpath", "ورودی اضافه")
        if a:
            t = text("userpath", a[0], "newpath")
            state["userpath"] = (DEFAULT_USERPATH
                                 if t == "reset" else t)
        return state["userpath"]

    def computer(it, a):
        if len(a) > 1:
            err("computer", "ورودی اضافه")
        if a:
            opt = text("computer", a[0], "option")
            if opt != "arch":
                err("computer", f"گزینهٔ ناشناخته: {opt}")
            return "glnxa64"
        # documented 64-bit max array size is 2^48-1
        # elements; little-endian simulated Linux
        return multi_out(it, ["GLNXA64", sc(2.0 ** 48 - 1),
                              "L"])

    def platform(flag):
        def fn(it, a):
            no_args(flag, a)
            return sc(1 if flag in ("isunix", "islinux")
                      else 0)
        return fn

    def ver(it, a):
        if len(a) > 1:
            err("ver", "ورودی اضافه")
        topic = "matlab"
        if a:
            topic = text("ver", a[0], "product").lower()
            if topic not in ("matlab", "-support",
                             "simulink"):
                err("ver", f"محصول ناشناخته: {topic}")
        return struct({
            "Name": "MATLAB" if topic != "simulink"
                    else "Simulink",
            "Version": "simulated", "Release": "simulated",
            "Date": "", "NumNames": sc(len(NAMES)),
            "Simulated": sc(1)})

    def license_fn(it, a):
        if not a:
            err("license", "گزینه لازم است")
        opt = text("license", a[0], "option").lower()
        if opt in ("test", "checkout"):
            if len(a) != 2:
                err("license", "feature لازم است")
            feature = text("license", a[1], "feature")
            if opt == "checkout" and \
                    feature not in state["checked_out"]:
                state["checked_out"].append(feature)
            return sc(1)
        if opt == "inuse":
            if len(a) > 2:
                err("license", "ورودی اضافه")
            if len(a) == 2:
                feature = text("license", a[1], "feature")
                return sc(1 if feature
                          in state["checked_out"] else 0)
            return struct({
                "Type": "license",
                "NumInUse": sc(len(state["checked_out"])),
                "Features": CellArray(
                    [[f for f in state["checked_out"]]])
                if state["checked_out"] else CellArray([])})
        err("license", f"گزینهٔ ناشناخته: {opt}")

    def inmem(it, a):
        no_args("inmem", a)
        return multi_out(it, [CellArray([[n for n in NAMES]]),
                              CellArray([])])

    def memory(it, a):
        no_args("memory", a)
        # simulated constants (documented field names);
        # relations are closed-form, values are not real
        total = 2.0 ** 34
        used = 2.0 ** 28
        return struct({
            "MaxPossibleArrayBytes": sc(2.0 ** 48),
            "MemAvailableAllArrays": sc(total - used),
            "MemUsedMATLAB": sc(used),
            "PhysicalMemoryAvailable": sc(total - used),
            "PhysicalMemoryTotal": sc(total),
            "Simulated": sc(1)})

    def max_threads(it, a):
        if len(a) > 1:
            err("maxNumCompThreads", "ورودی اضافه")
        prev = state["threads"]
        if a:
            n = scalar("maxNumCompThreads", a[0], "N")
            if n != int(n) or n < 1:
                err("maxNumCompThreads",
                    "N صحیح مثبت باشد")
            state["threads"] = int(n)
            return sc(prev)
        return sc(prev)

    # ---------- search path ----------
    def restoredefaultpath(it, a):
        no_args("restoredefaultpath", a)
        old = ":".join(state["path"])
        state["path"] = list(DEFAULT_PATH)
        return old

    def rehash(it, a):
        if len(a) > 1:
            err("rehash", "ورودی اضافه")
        opt = ""
        if a:
            opt = text("rehash", a[0], "option")
            if opt not in ("toolbox", "toolboxcache",
                           "pathreset"):
                err("rehash", f"گزینهٔ ناشناخته: {opt}")
        state["rehash_count"] += 1
        return struct({"Type": "rehash", "Option": opt,
                       "Count": sc(state["rehash_count"]),
                       "NumPathEntries":
                       sc(len(state["path"]))})

    def matlabrc(it, a):
        no_args("matlabrc", a)
        state["matlabrc_count"] += 1
        return struct({"Type": "matlabrc", "Ran": sc(1),
                       "Count": sc(state["matlabrc_count"])})

    def path2rc(it, a):
        no_args("path2rc", a)
        joined = ":".join(state["path"])
        return struct({
            "Type": "path2rc", "Saved": sc(0),
            "PathLength": sc(len(joined)),
            "NumPathEntries": sc(len(state["path"]))})

    def savepath(it, a):
        if len(a) > 1:
            err("savepath", "ورودی اضافه")
        if a:
            text("savepath", a[0], "file")
        return sc(0)  # documented success status

    def genpath(it, a):
        if len(a) not in (1, 2):
            err("genpath", "folder لازم است")
        folder = text("genpath", a[0], "folder")
        if len(a) == 2:
            text("genpath", a[1], "excludeDirs",
                 allow_empty=True)
        # simulated leaf folder: no filesystem scan (D5)
        return folder.rstrip("/") or "/"

    # ---------- misc environment ----------
    def bench(it, a):
        if len(a) > 1:
            err("bench", "ورودی اضافه")
        n = 1
        if a:
            v = scalar("bench", a[0], "n")
            if v != int(v) or v < 1:
                err("bench", "n صحیح مثبت باشد")
            n = int(v)
        # simulated unit times: n-by-6, each 1/n (D6)
        return np.full((n, 6), 1.0 / n)

    def whatsnew(it, a):
        if len(a) > 1:
            err("whatsnew", "ورودی اضافه")
        topic = "matlab"
        if a:
            topic = text("whatsnew", a[0], "topic")
        return struct({"Type": "whatsnew", "Topic": topic,
                       "Open": sc(0),
                       "TopicLength": sc(len(topic))})

    def opengl(it, a):
        if len(a) == 0 or (len(a) == 1 and
                           text_of(a[0]) == "info"):
            return struct({
                "Version": "simulated", "Vendor": "",
                "Renderer": "simulated",
                "Mode": state["opengl"],
                "Software": sc(1 if state["opengl"]
                               == "software" else 0),
                "Simulated": sc(1)})
        if len(a) == 2 and text_of(a[0]) == "save":
            mode = text("opengl", a[1], "mode")
            if mode not in ("software", "hardware",
                            "hardwarebasic", "autoselect"):
                err("opengl", f"mode ناشناخته: {mode}")
            state["opengl"] = mode
            return opengl(it, [])
        err("opengl", "info یا save و mode لازم است")

    def rendererinfo(it, a):
        if len(a) > 1:
            err("rendererinfo", "ورودی اضافه")
        return struct({
            "GraphicsRenderer": "simulated",
            "Vendor": "", "Version": "simulated",
            "RendererDevice": "simulated",
            "Simulated": sc(1)})

    def more(it, a):
        if len(a) > 1:
            err("more", "ورودی اضافه")
        if a:
            t = text_of(a[0])
            if t is not None:
                if t not in ("on", "off"):
                    err("more", f"گزینهٔ ناشناخته: {t}")
                state["more"] = t
            else:
                n = scalar("more", a[0], "n")
                if n != int(n) or n < 1:
                    err("more", "n صحیح مثبت باشد")
                state["more_lines"] = int(n)
                state["more"] = "on"
        return struct({
            "Type": "more", "State": state["more"],
            "On": sc(1 if state["more"] == "on" else 0),
            "NumLines": sc(state["more_lines"])})

    def beep(it, a):
        if len(a) > 1:
            err("beep", "ورودی اضافه")
        if a:
            t = text("beep", a[0], "option")
            if t not in ("on", "off"):
                err("beep", f"گزینهٔ ناشناخته: {t}")
            state["beep"] = t
        else:
            state["beep_count"] += 1
        return struct({
            "Type": "beep", "State": state["beep"],
            "On": sc(1 if state["beep"] == "on" else 0),
            "Count": sc(state["beep_count"])})

    def commandwindow(it, a):
        no_args("commandwindow", a)
        state["focus_count"] += 1
        return struct({"Type": "commandwindow",
                       "Focused": sc(1),
                       "Count": sc(state["focus_count"])})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["prefdir"] = reg(
        "prefdir", prefdir,
        "پوشهٔ ترجیحات شبیه‌سازی‌شده.",
        "s=length(prefdir());", (0, 1))
    FNS["getpref"] = reg(
        "getpref", getpref,
        "خواندن ترجیح شبیه‌سازی‌شده با پیش‌فرض.",
        "addpref('ex770','v',7); s=getpref('ex770','v',0);")
    FNS["setpref"] = reg(
        "setpref", set_pref("setpref"),
        "نشاندن ترجیح شبیه‌سازی‌شده.",
        "addpref('ex770','v',1); setpref('ex770','v',7);"" s=getpref('ex770','v');")
    FNS["addpref"] = reg(
        "addpref", set_pref("addpref"),
        "افزودن ترجیح شبیه‌سازی‌شده.",
        "h=addpref('ex770','w',8); s=getpref('ex770','w');")
    FNS["rmpref"] = reg(
        "rmpref", rmpref,
        "برداشتن ترجیح شبیه‌سازی‌شده.",
        "addpref('ex770','tmp',1); s=rmpref('ex770','tmp');")
    FNS["ispref"] = reg(
        "ispref", ispref,
        "بودن گروه یا ترجیح شبیه‌سازی‌شده.",
        "addpref('ex770','v',7); s=ispref('ex770','v');")
    FNS["preferences"] = reg(
        "preferences", preferences,
        "پنجرهٔ ترجیحات شبیه‌سازی‌شده؛ پنجره‌ای نیست.",
        "h=preferences(); s=h.DialogOpen;", (0, 1))
    FNS["matlabroot"] = reg(
        "matlabroot", matlabroot,
        "ریشهٔ نصب شبیه‌سازی‌شده.",
        "s=length(matlabroot());", (0, 1))
    FNS["userpath"] = reg(
        "userpath", userpath,
        "مسیر کاربر شبیه‌سازی‌شده با reset.",
        "p=userpath('reset'); s=strcmp(p,'/simulated/user');")
    FNS["computer"] = reg(
        "computer", computer,
        "سکوی شبیه‌سازی‌شدهٔ لینوکس و arch و endian.",
        "[c,m,e]=computer(); s=strcmp(c,'GLNXA64');", (-1, 3))
    for _flag in ("ispc", "ismac", "isunix", "islinux"):
        FNS[_flag] = reg(
            _flag, platform(_flag),
            "سکوی شبیه‌سازی‌شدهٔ لینوکس.",
            f"s={_flag}();", (0, 1))
    FNS["ver"] = reg(
        "ver", ver,
        "نسخهٔ شبیه‌سازی‌شده؛ عدد نسخه ساخته نشده است.",
        "v=ver('matlab'); s=v.Simulated;")
    FNS["license"] = reg(
        "license", license_fn,
        "مجوز شبیه‌سازی‌شده با test و checkout و inuse.",
        "s=license('test','MATLAB');")
    FNS["inmem"] = reg(
        "inmem", inmem,
        "نام‌های بارگذاری‌شدهٔ شبیه‌سازی‌شده.",
        "[m,x]=inmem(); s=length(m);", (0, 2))
    FNS["memory"] = reg(
        "memory", memory,
        "حافظهٔ شبیه‌سازی‌شده با میدان‌های مستند.",
        "m=memory(); s=m.Simulated;", (0, 1))
    FNS["maxNumCompThreads"] = reg(
        "maxNumCompThreads", max_threads,
        "سقف رشتهٔ محاسباتی شبیه‌سازی‌شده؛ مقدار قبلی.",
        "p=maxNumCompThreads(2); s=maxNumCompThreads();")
    FNS["restoredefaultpath"] = reg(
        "restoredefaultpath", restoredefaultpath,
        "بازنشاندن مسیر شبیه‌سازی‌شده؛ مسیر قبلی.",
        "old=restoredefaultpath(); s=length(old);", (0, 1))
    FNS["rehash"] = reg(
        "rehash", rehash,
        "بازخوانی کش مسیر شبیه‌سازی‌شده.",
        "h=rehash('toolboxcache'); s=h.NumPathEntries;")
    FNS["matlabrc"] = reg(
        "matlabrc", matlabrc,
        "اجرای آغازین شبیه‌سازی‌شده.",
        "h=matlabrc(); s=h.Ran;", (0, 1))
    FNS["path2rc"] = reg(
        "path2rc", path2rc,
        "ذخیرهٔ مسیر شبیه‌سازی‌شده در pathdef.",
        "restoredefaultpath(); h=path2rc(); s=h.PathLength;",
        (0, 1))
    FNS["savepath"] = reg(
        "savepath", savepath,
        "ذخیرهٔ مسیر شبیه‌سازی‌شده؛ وضعیت صفر.",
        "s=savepath();")
    FNS["genpath"] = reg(
        "genpath", genpath,
        "مسیر پوشهٔ شبیه‌سازی‌شده؛ اسکن فایل‌سیستم نیست.",
        "p=genpath('a/b'); s=strcmp(p,'a/b');")
    FNS["bench"] = reg(
        "bench", bench,
        "بنچمارک شبیه‌سازی‌شده؛ زمان واقعی سنجیده نمی‌شود.",
        "t=bench(2); s=sum(sum(t));")
    FNS["whatsnew"] = reg(
        "whatsnew", whatsnew,
        "یادداشت انتشار شبیه‌سازی‌شده؛ پنجره‌ای نیست.",
        "h=whatsnew('matlab'); s=h.TopicLength;")
    FNS["opengl"] = reg(
        "opengl", opengl,
        "حالت OpenGL شبیه‌سازی‌شده با info و save.",
        "h=opengl('save','software'); s=h.Software;")
    FNS["rendererinfo"] = reg(
        "rendererinfo", rendererinfo,
        "رندرر شبیه‌سازی‌شده؛ GPU واقعی نیست.",
        "h=rendererinfo(); s=h.Simulated;")
    FNS["more"] = reg(
        "more", more,
        "صفحه‌بندی خروجی شبیه‌سازی‌شده با on و off.",
        "h=more('off'); s=h.On;")
    FNS["beep"] = reg(
        "beep", beep,
        "بوق شبیه‌سازی‌شده با on و off؛ صدایی نیست.",
        "h=beep('on'); s=h.On;")
    FNS["commandwindow"] = reg(
        "commandwindow", commandwindow,
        "پنجرهٔ فرمان شبیه‌سازی‌شده؛ پنجره‌ای نیست.",
        "h=commandwindow(); s=h.Focused;", (0, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
