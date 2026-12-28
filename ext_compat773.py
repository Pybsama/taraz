# -*- coding: utf-8 -*-
"""گام ۷۷۳ — سازگاری Preferences و Environment متلب
(لاین ۱): نقص‌های D1 تا D8 گام ۷۷۰ (fuzz770-fa.md). ثبت با
glob خودکار ext_compat* پس از ext_fuzz770 و ext_compat769؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ
استاندارد پایتون و numpy موجود). سبد فازینگ گام ۷۷۰ عیناً
حفظ می‌شود: هر مقدار عددی و رشته‌ای آن سبد (طول prefdir و
matlabroot، سکوی GLNXA64، نسبت‌های memory، زنجیرهٔ
maxNumCompThreads، bench واحد و مانند آن‌ها) بی‌تغییر ماند
و فقط میدان‌های صادقانه و رفتار واقعیِ قابل‌سنجش افزوده شد.
۵ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۵ پیش از ساخت در
برابر mr.BUILTINS با جمع کل ۶۲۴۶ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۵ است):
doc و lookfor و helpwin و commandhistory و isstudent.
overrideها ۳۲ تاست: هر ۳۲ نام گام ۷۷۰. پنج نام ترجیح
(addpref/getpref/setpref/rmpref/ispref) نمای یکپارچهٔ دو
رجیستری پیشین است: رجیستری این فایل نخست و رجیستری
ext_compat769 (که uigetpref در آن می‌نشاند) پشتیبان، تا
uigetpref گام ۷۶۹ نشکند؛ getpref() و getpref(group) مستند
نیز که override گام ۷۶۹ از دست داده بود برگشت.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد: prefdir و
matlabroot و userpath با reset، computer با arch و خروجی
سه‌تایی maxSize و endian، ispc/ismac/isunix/islinux، ver و
license با test/checkout/inuse، inmem با خروجی دوتایی،
memory با میدان‌های مستند، maxNumCompThreads با مقدار
قبلی، restoredefaultpath با مسیر قبلی، rehash با
toolbox/toolboxcache/pathreset، matlabrc و path2rc و
savepath با وضعیت صفر، genpath با زیرپوشه‌ها و excludeDirs،
bench با ماتریس زمان، whatsnew، opengl با info و save،
rendererinfo، more و beep با on/off، commandwindow، و
doc و lookfor و helpwin و commandhistory و isstudent.
D1 نیمه‌بسته: رشته‌های prefdir/matlabroot/userpath عین
گام ۷۷۰ ماند (سبد) و preferences وجود واقعی هر سه را با
os.path.isdir می‌سنجد (PrefDirExists و مانند آن، این‌جا
صفر صادقانه) و PrefFile مسیر فایل واقعی ماندگاری است؛
خود پوشه‌ها روی دیسک نیستند و سنجاق ماند.
D2 نیمه‌بسته: preferences و whatsnew و commandwindow
میدان‌های صادقانهٔ DialogOpen/Open/WindowOpen=0 و
Simulated=1 و شمار گروه و موضوع دارند؛ پنجرهٔ واقعی باز
نمی‌شود و سنجاق ماند.
D3 نیمه‌بسته: computer و ispc/ismac/isunix/islinux از
sys.platform و platform.machine و sys.byteorder واقعی
مشتق می‌شوند (این ماشین لینوکس x86_64 پس GLNXA64 و L،
همان سبد) و ver نسخهٔ واقعی تراز (TarazVersion) و سکو را
کنار Version=simulated دارد و memory بایت فیزیکی واقعی
ماشین (os.sysconf) و WindowsOnly=1 را کنار ثابت‌های
شبیه‌سازی‌شده می‌نشاند؛ ver عدد نسخهٔ متلب ندارد و memory
روی لینوکس خطا نمی‌دهد و سنجاق ماند.
D4 نیمه‌بسته: ترجیح‌ها در فایل واقعی JSON زیر پوشهٔ موقت
سیستم (taraz_prefs773.json) ماندگار می‌شوند و در ثبت
دوباره خوانده می‌شوند و preferences میدان‌های PrefFile و
Persisted دارد؛ فایل matlab.prf زیر prefdir شبیه‌سازی‌شده
نیست و سنجاق ماند. فقط مقدار متنی و عددی ماندگار می‌شود.
D5 نیمه‌بسته: genpath پوشهٔ واقعی روی دیسک را واقعاً
اسکن می‌کند (زیرپوشه‌ها با pathsep، بی private و @ و + و
excludeDirs) و پوشهٔ نابوده برگ شبیه‌سازی‌شدهٔ گام ۷۷۰ را
برمی‌گرداند و savepath(file) مسیر را واقعاً در فایل
می‌نویسد؛ مسیر جست‌وجوی واقعی مفسر دست نمی‌خورد و
genpath(matlabroot) برگ می‌ماند و سنجاق ماند.
D6 نیمه‌بسته: opengl و rendererinfo سکوی واقعی و
RealGPU=0 صادقانه دارند و حالت opengl save در فایل
ماندگاری D4 می‌نشیند؛ bench همچنان ماتریس واحد
شبیه‌سازی‌شده است و زمان واقعی نمی‌سنجد و سنجاق ماند.
D7 نیمه‌بسته: more و beep و setpref و همتایان میدان‌های
صادقانهٔ TerminalEffect/SoundPlayed=0 و Simulated=1
دارند (setpref همچنان ۱ برمی‌گرداند)؛ صورت مستند
بی‌خروجی و اثر ترمینال و صدا نیست و سنجاق ماند.
D8 نیمه‌بسته: doc و lookfor و helpwin و commandhistory و
isstudent ساخته شد؛ doc/helpwin بودن و طول راهنمای واقعی
نام را در رجیستری می‌سنجند و lookfor واقعاً در متن
راهنماها می‌جوید و commandhistory خط‌های فایل تاریخچهٔ
واقعی را می‌شمارد؛ پنجرهٔ مرورگر و نحو نقطه‌دار matlab.*
نیست و سنجاق ماند و پین D8 نگهبان گام ۷۷۰ برداشته شد.
حدس‌های برچسب‌خورده در docstring فایل‌اند: بازگشت ساختار
شبیه‌سازی‌شده از doc/lookfor/helpwin/commandhistory،
isstudent=0 (تراز نسخهٔ دانشجویی متلب نیست)، سقف ۲۰
نتیجهٔ lookfor با میدان Truncated، معنای excludeDirs به
صورت نام دقیق پوشه با جداکنندهٔ ; یا ,، نگاشت سکوی
ناشناخته به GLNXA64، فایل ماندگاری taraz_prefs773.json
زیر پوشهٔ موقت به جای matlab.prf، و میدان‌های شبیه‌سازی
Simulated و Persisted و PrefFile و RealGPU و WindowsOnly
و TarazVersion و WindowOpen و TerminalEffect و
SoundPlayed. هیچ معنای ساختگی تمام‌بسته اعلام نشد.
"""
import json
import os
import platform
import re
import sys
import tempfile


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "PreferencesEnvironment"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    PREF_FILE = os.path.join(tempfile.gettempdir(),
                             "taraz_prefs773.json")
    DEFAULT_PATH = ["/simulated/matlab/toolbox"]
    DEFAULT_USERPATH = "/simulated/user"

    S = {"prefs": {}, "userpath": DEFAULT_USERPATH,
         "threads": os.cpu_count() or 4,
         "path": list(DEFAULT_PATH),
         "more": "off", "more_lines": 25,
         "beep": "on", "beep_count": 0,
         "opengl": "software",
         "rehash_count": 0, "focus_count": 0,
         "matlabrc_count": 0, "checked_out": [],
         "persisted": 0}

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

    # ---------- real platform (D3) ----------
    def arch_pair():
        mach = platform.machine().lower()
        if sys.platform.startswith("linux"):
            if mach in ("x86_64", "amd64"):
                return "GLNXA64", "glnxa64"
            if mach in ("aarch64", "arm64"):
                return "GLNXA64", "glnxa64"
        if sys.platform == "darwin":
            if mach == "arm64":
                return "MACA64", "maca64"
            return "MACI64", "maci64"
        if sys.platform.startswith("win"):
            return "PCWIN64", "win64"
        # labelled guess: unknown platform keeps the
        # simulated Linux pair of step 770
        return "GLNXA64", "glnxa64"

    def real_physical_bytes():
        try:
            return float(os.sysconf("SC_PHYS_PAGES")
                         * os.sysconf("SC_PAGE_SIZE"))
        except Exception:
            return 0.0

    # ---------- preference persistence (D4) ----------
    def serialisable(v):
        t = text_of(v)
        if t is not None:
            return t
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            return None
        if a.size == 1:
            return float(a.ravel()[0])
        return [float(x) for x in a.ravel()]

    def persist():
        data = {"prefs": {}, "opengl": S["opengl"]}
        for group, prefs in S["prefs"].items():
            kept = {}
            for pref, v in prefs.items():
                sv = serialisable(v)
                if sv is not None:
                    kept[pref] = sv
            if kept:
                data["prefs"][group] = kept
        try:
            tmp = PREF_FILE + ".tmp773"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            os.replace(tmp, PREF_FILE)
            S["persisted"] = 1
        except Exception:
            S["persisted"] = 0
        return S["persisted"]

    def load_persisted():
        try:
            with open(PREF_FILE, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            return
        for group, prefs in data.get("prefs", {}).items():
            if not isinstance(prefs, dict):
                continue
            for pref, v in prefs.items():
                if isinstance(v, str):
                    S["prefs"].setdefault(group, {})[pref] = v
                elif isinstance(v, (int, float)):
                    S["prefs"].setdefault(
                        group, {})[pref] = sc(v)
                elif isinstance(v, list):
                    S["prefs"].setdefault(group, {})[pref] = \
                        np.asarray(v, dtype=float) \
                        .reshape(1, -1)
        mode = data.get("opengl")
        if mode in ("software", "hardware",
                    "hardwarebasic", "autoselect"):
            S["opengl"] = mode
        S["persisted"] = 1

    load_persisted()

    def orig_ispref(group, pref):
        try:
            r = ORIG["ispref"](None, [group, pref])
            return bool(np.asarray(r, dtype=float)
                        .ravel()[0])
        except Exception:
            return False

    # ---------- preferences registry (D4/D7) ----------
    def getpref(it, a):
        prefs = S["prefs"]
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
            return v.copy() if isinstance(v, np.ndarray) \
                else v
        if orig_ispref(group, pref):
            return ORIG["getpref"](it, [group, pref])
        if len(a) == 3:
            return a[2]
        err("getpref", f"ترجیح نیست: {group}.{pref}")

    def addpref(it, a):
        if len(a) != 3:
            err("addpref", "group و pref و value لازم است")
        group = ident("addpref", a[0], "group")
        pref = ident("addpref", a[1], "pref")
        S["prefs"].setdefault(group, {})[pref] = a[2]
        persist()
        return sc(1)

    def setpref(it, a):
        if len(a) != 3:
            err("setpref", "group و pref و value لازم است")
        group = ident("setpref", a[0], "group")
        pref = ident("setpref", a[1], "pref")
        if pref in S["prefs"].get(group, {}):
            S["prefs"][group][pref] = a[2]
            persist()
            return sc(1)
        if orig_ispref(group, pref):
            return ORIG["setpref"](it, a)
        err("setpref", f"ترجیح نیست: {group}.{pref}")

    def rmpref(it, a):
        prefs = S["prefs"]
        if len(a) not in (1, 2):
            err("rmpref", "group و pref اختیاری لازم است")
        group = ident("rmpref", a[0], "group")
        if len(a) == 1:
            if group in prefs:
                del prefs[group]
                persist()
                return sc(1)
            err("rmpref", f"گروه نیست: {group}")
        pref = ident("rmpref", a[1], "pref")
        if pref in prefs.get(group, {}):
            del prefs[group][pref]
            persist()
            return sc(1)
        if orig_ispref(group, pref):
            return ORIG["rmpref"](it, a)
        err("rmpref", f"ترجیح نیست: {group}.{pref}")

    def ispref(it, a):
        if len(a) not in (1, 2):
            err("ispref", "group و pref اختیاری لازم است")
        group = ident("ispref", a[0], "group")
        if len(a) == 1:
            return sc(1 if group in S["prefs"] else 0)
        pref = ident("ispref", a[1], "pref")
        if pref in S["prefs"].get(group, {}):
            return sc(1)
        return sc(1 if orig_ispref(group, pref) else 0)

    def preferences(it, a):
        if len(a) > 1:
            err("preferences", "ورودی اضافه")
        if a:
            text("preferences", a[0], "topic")
        pd = ORIG["prefdir"](it, [])
        root = ORIG["matlabroot"](it, [])
        return struct({
            "Type": "preferences", "DialogOpen": sc(0),
            "WindowOpen": sc(0), "Simulated": sc(1),
            "NumGroups": sc(len(S["prefs"])),
            "PrefDirLength": sc(len(pd)),
            "PrefDir": pd, "MatlabRoot": root,
            "UserPath": S["userpath"],
            "PrefDirExists": sc(
                1 if os.path.isdir(pd) else 0),
            "MatlabRootExists": sc(
                1 if os.path.isdir(root) else 0),
            "UserPathExists": sc(
                1 if os.path.isdir(S["userpath"]) else 0),
            "PrefFile": PREF_FILE,
            "PrefFileExists": sc(
                1 if os.path.isfile(PREF_FILE) else 0),
            "Persisted": sc(S["persisted"])})

    # ---------- roots and platform (D1/D3) ----------
    def userpath(it, a):
        if len(a) > 1:
            err("userpath", "ورودی اضافه")
        if a:
            t = text("userpath", a[0], "newpath")
            S["userpath"] = (DEFAULT_USERPATH
                             if t == "reset" else t)
        return S["userpath"]

    def computer(it, a):
        if len(a) > 1:
            err("computer", "ورودی اضافه")
        big, small = arch_pair()
        if a:
            opt = text("computer", a[0], "option")
            if opt != "arch":
                err("computer", f"گزینهٔ ناشناخته: {opt}")
            return small
        return multi_out(it, [
            big, sc(2.0 ** 48 - 1),
            "L" if sys.byteorder == "little" else "B"])

    def platform_flag(flag):
        def fn(it, a):
            no_args(flag, a)
            real = {
                "ispc": sys.platform.startswith("win"),
                "ismac": sys.platform == "darwin",
                "isunix": sys.platform.startswith(
                    ("linux", "darwin"))
                or "bsd" in sys.platform,
                "islinux": sys.platform.startswith("linux"),
            }[flag]
            return sc(1 if real else 0)
        return fn

    def ver(it, a):
        obj = ORIG["ver"](it, a)
        return augment(obj, {
            "TarazVersion": str(H.get("version", "")),
            "Platform": arch_pair()[1]})

    def license_fn(it, a):
        if not a:
            err("license", "گزینه لازم است")
        opt = text("license", a[0], "option").lower()
        if opt in ("test", "checkout"):
            if len(a) != 2:
                err("license", "feature لازم است")
            feature = text("license", a[1], "feature")
            if opt == "checkout" and \
                    feature not in S["checked_out"]:
                S["checked_out"].append(feature)
            return sc(1)
        if opt == "inuse":
            if len(a) > 2:
                err("license", "ورودی اضافه")
            if len(a) == 2:
                feature = text("license", a[1], "feature")
                return sc(1 if feature
                          in S["checked_out"] else 0)
            return struct({
                "Type": "license", "Simulated": sc(1),
                "NumInUse": sc(len(S["checked_out"])),
                "Features": CellArray(
                    [[f for f in S["checked_out"]]])
                if S["checked_out"] else CellArray([])})
        err("license", f"گزینهٔ ناشناخته: {opt}")

    def memory(it, a):
        obj = ORIG["memory"](it, a)
        return augment(obj, {
            "RealPhysicalMemoryBytes":
                sc(real_physical_bytes()),
            "Platform": arch_pair()[1],
            "WindowsOnly": sc(1)})

    def max_threads(it, a):
        if len(a) > 1:
            err("maxNumCompThreads", "ورودی اضافه")
        prev = S["threads"]
        if a:
            n = scalar("maxNumCompThreads", a[0], "N")
            if n != int(n) or n < 1:
                err("maxNumCompThreads",
                    "N صحیح مثبت باشد")
            S["threads"] = int(n)
            return sc(prev)
        return sc(prev)

    # ---------- search path (D5) ----------
    def restoredefaultpath(it, a):
        no_args("restoredefaultpath", a)
        old = ":".join(S["path"])
        S["path"] = list(DEFAULT_PATH)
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
        S["rehash_count"] += 1
        return struct({"Type": "rehash", "Option": opt,
                       "Count": sc(S["rehash_count"]),
                       "Simulated": sc(1),
                       "NumPathEntries":
                       sc(len(S["path"]))})

    def matlabrc(it, a):
        no_args("matlabrc", a)
        S["matlabrc_count"] += 1
        found = any(os.path.isfile(f) for f in
                    ("startup.m", "matlabrc.m"))
        return struct({"Type": "matlabrc", "Ran": sc(1),
                       "Simulated": sc(1),
                       "StartupFileExists":
                           sc(1 if found else 0),
                       "Count": sc(S["matlabrc_count"])})

    def path2rc(it, a):
        no_args("path2rc", a)
        joined = ":".join(S["path"])
        return struct({
            "Type": "path2rc", "Saved": sc(0),
            "Simulated": sc(1),
            "PathLength": sc(len(joined)),
            "NumPathEntries": sc(len(S["path"]))})

    def savepath(it, a):
        if len(a) > 1:
            err("savepath", "ورودی اضافه")
        if a:
            fname = text("savepath", a[0], "file")
            try:
                with open(fname, "w",
                          encoding="utf-8") as fh:
                    fh.write(":".join(S["path"]) + "\n")
            except Exception:
                return sc(1)
        return sc(0)

    def genpath(it, a):
        if len(a) not in (1, 2):
            err("genpath", "folder لازم است")
        folder = text("genpath", a[0], "folder")
        exclude = set()
        if len(a) == 2:
            raw = text("genpath", a[1], "excludeDirs",
                       allow_empty=True)
            exclude = {p for p in re.split(r"[;,]", raw)
                       if p}
        if not os.path.isdir(folder):
            # simulated leaf folder of step 770 (D5)
            return folder.rstrip("/") or "/"
        out = []
        for dirpath, dirnames, _files in os.walk(folder):
            dirnames[:] = sorted(
                d for d in dirnames
                if d != "private" and not d.startswith(
                    ("@", "+", ".")) and d not in exclude)
            out.append(dirpath)
        return os.pathsep.join(out)

    # ---------- misc environment (D2/D6/D7) ----------
    def whatsnew(it, a):
        if len(a) > 1:
            err("whatsnew", "ورودی اضافه")
        topic = "matlab"
        if a:
            topic = text("whatsnew", a[0], "topic")
        return struct({"Type": "whatsnew", "Topic": topic,
                       "Open": sc(0), "WindowOpen": sc(0),
                       "Simulated": sc(1),
                       "TopicLength": sc(len(topic))})

    def opengl(it, a):
        if len(a) == 0 or (len(a) == 1 and
                           text_of(a[0]) == "info"):
            return struct({
                "Version": "simulated", "Vendor": "",
                "Renderer": "simulated",
                "Mode": S["opengl"],
                "Software": sc(1 if S["opengl"]
                               == "software" else 0),
                "Platform": arch_pair()[1],
                "RealGPU": sc(0),
                "Simulated": sc(1)})
        if len(a) == 2 and text_of(a[0]) == "save":
            mode = text("opengl", a[1], "mode")
            if mode not in ("software", "hardware",
                            "hardwarebasic", "autoselect"):
                err("opengl", f"mode ناشناخته: {mode}")
            S["opengl"] = mode
            persist()
            return opengl(it, [])
        err("opengl", "info یا save و mode لازم است")

    def rendererinfo(it, a):
        if len(a) > 1:
            err("rendererinfo", "ورودی اضافه")
        obj = ORIG["rendererinfo"](it, a)
        return augment(obj, {
            "Platform": arch_pair()[1], "RealGPU": sc(0)})

    def more(it, a):
        if len(a) > 1:
            err("more", "ورودی اضافه")
        if a:
            t = text_of(a[0])
            if t is not None:
                if t not in ("on", "off"):
                    err("more", f"گزینهٔ ناشناخته: {t}")
                S["more"] = t
            else:
                n = scalar("more", a[0], "n")
                if n != int(n) or n < 1:
                    err("more", "n صحیح مثبت باشد")
                S["more_lines"] = int(n)
                S["more"] = "on"
        return struct({
            "Type": "more", "State": S["more"],
            "On": sc(1 if S["more"] == "on" else 0),
            "TerminalEffect": sc(0), "Simulated": sc(1),
            "NumLines": sc(S["more_lines"])})

    def beep(it, a):
        if len(a) > 1:
            err("beep", "ورودی اضافه")
        if a:
            t = text("beep", a[0], "option")
            if t not in ("on", "off"):
                err("beep", f"گزینهٔ ناشناخته: {t}")
            S["beep"] = t
        else:
            S["beep_count"] += 1
        return struct({
            "Type": "beep", "State": S["beep"],
            "On": sc(1 if S["beep"] == "on" else 0),
            "SoundPlayed": sc(0), "Simulated": sc(1),
            "Count": sc(S["beep_count"])})

    def commandwindow(it, a):
        no_args("commandwindow", a)
        S["focus_count"] += 1
        return struct({"Type": "commandwindow",
                       "Focused": sc(1),
                       "WindowOpen": sc(0),
                       "Simulated": sc(1),
                       "Count": sc(S["focus_count"])})

    # ---------- new documented names (D8) ----------
    def help_lookup(topic):
        help_text = _mr.BUILTIN_HELP.get(topic, "")
        return (1 if topic in _mr.BUILTINS else 0,
                len(help_text))

    def doc(it, a):
        if len(a) > 1:
            err("doc", "ورودی اضافه")
        topic = ""
        if a:
            topic = text("doc", a[0], "topic")
        found, hlen = help_lookup(topic)
        return struct({
            "Type": "doc", "Topic": topic,
            "Found": sc(found), "HelpLength": sc(hlen),
            "Open": sc(0), "WindowOpen": sc(0),
            "Simulated": sc(1)})

    def helpwin(it, a):
        if len(a) > 1:
            err("helpwin", "ورودی اضافه")
        topic = ""
        if a:
            topic = text("helpwin", a[0], "topic")
        found, hlen = help_lookup(topic)
        return struct({
            "Type": "helpwin", "Topic": topic,
            "Found": sc(found), "HelpLength": sc(hlen),
            "Open": sc(0), "WindowOpen": sc(0),
            "Simulated": sc(1)})

    def lookfor(it, a):
        if len(a) != 1:
            err("lookfor", "keyword لازم است")
        keyword = text("lookfor", a[0], "keyword")
        needle = keyword.lower()
        matches = [name for name, help_text
                   in _mr.BUILTIN_HELP.items()
                   if needle in name.lower()
                   or needle in help_text.lower()]
        shown = sorted(matches)[:20]
        return struct({
            "Type": "lookfor", "Keyword": keyword,
            "NumMatches": sc(len(matches)),
            "Matches": CellArray([[m for m in shown]])
            if shown else CellArray([]),
            "Truncated": sc(1 if len(matches) > 20
                            else 0),
            "Simulated": sc(1)})

    def commandhistory(it, a):
        no_args("commandhistory", a)
        hist = os.environ.get(
            "TARAZ_HISTORY",
            os.path.expanduser("~/.taraz_history"))
        entries = 0
        exists = os.path.isfile(hist)
        if exists:
            try:
                with open(hist, encoding="utf-8",
                          errors="replace") as fh:
                    entries = sum(1 for _ in fh)
            except Exception:
                entries = 0
        return struct({
            "Type": "commandhistory",
            "NumEntries": sc(entries),
            "HistoryFile": hist,
            "HistoryFileExists": sc(1 if exists else 0),
            "Open": sc(0), "WindowOpen": sc(0),
            "Simulated": sc(1)})

    def isstudent(it, a):
        no_args("isstudent", a)
        # labelled: Taraz is not a MATLAB student version
        return sc(0)

    def delegate(name):
        def fn(it, a):
            return ORIG[name](it, a)
        return fn

    OVERRIDES = {
        "prefdir": delegate("prefdir"),
        "getpref": getpref, "setpref": setpref,
        "addpref": addpref, "rmpref": rmpref,
        "ispref": ispref, "preferences": preferences,
        "matlabroot": delegate("matlabroot"),
        "userpath": userpath, "computer": computer,
        "ispc": platform_flag("ispc"),
        "ismac": platform_flag("ismac"),
        "isunix": platform_flag("isunix"),
        "islinux": platform_flag("islinux"),
        "ver": ver, "license": license_fn,
        "inmem": delegate("inmem"), "memory": memory,
        "maxNumCompThreads": max_threads,
        "restoredefaultpath": restoredefaultpath,
        "rehash": rehash, "matlabrc": matlabrc,
        "path2rc": path2rc, "savepath": savepath,
        "genpath": genpath, "bench": delegate("bench"),
        "whatsnew": whatsnew, "opengl": opengl,
        "rendererinfo": rendererinfo, "more": more,
        "beep": beep, "commandwindow": commandwindow,
    }
    NEW = {
        "doc": doc, "lookfor": lookfor,
        "helpwin": helpwin,
        "commandhistory": commandhistory,
        "isstudent": isstudent,
    }
    HELP_NEW = {
        "doc": (
            "doc(topic)\n"
            "مستندات شبیه‌سازی‌شده؛ مرورگری باز نمی‌شود.\n"
            "مثال: h=doc('mean'); s=h.Found;"),
        "lookfor": (
            "lookfor(keyword)\n"
            "جست‌وجوی واقعی در متن راهنماهای ثبت‌شده.\n"
            "مثال: h=lookfor('prefdir'); s=h.NumMatches>0;"),
        "helpwin": (
            "helpwin(topic)\n"
            "پنجرهٔ راهنمای شبیه‌سازی‌شده؛ پنجره‌ای نیست.\n"
            "مثال: h=helpwin('mean'); s=h.Found;"),
        "commandhistory": (
            "commandhistory\n"
            "تاریخچهٔ فرمان شبیه‌سازی‌شده با شمار خط واقعی.\n"
            "مثال: h=commandhistory(); s=h.NumEntries>=0;"),
        "isstudent": (
            "tf = isstudent\n"
            "نسخهٔ دانشجویی بودن؛ تراز چنین نیست.\n"
            "مثال: s=isstudent();"),
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], ORIG_ARITY[nm],
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
