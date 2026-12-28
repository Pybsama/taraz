# -*- coding: utf-8 -*-
"""گام ۷۷۷ — سازگاری MATLAB Compiler و Deployment متلب
(لاین ۱): نقص‌های D1 تا D8 گام ۷۷۴ (fuzz774-fa.md). ثبت با
glob خودکار ext_compat* پس از ext_fuzz774 و ext_compat773؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ
استاندارد پایتون و numpy موجود). سبد فازینگ گام ۷۷۴ عیناً
حفظ می‌شود: هر مقدار عددی و رشته‌ای آن سبد (هدف و نام
خروجی mcc، شمار فایل و گزینه، طول ctfroot برابر ۱۸، صفرهای
isdeployed و ismcc و Built و AppOpen و Created،
Major/Minor صفر mcrversion، بایت‌های figToImStream و
مانند آن‌ها) بی‌تغییر ماند و فقط میدان‌های صادقانه و رفتار
واقعیِ قابل‌سنجش افزوده شد. ۲ نام تازهٔ مستند رسمی
MathWorks (غیبت هر ۲ پیش از ساخت در برابر mr.BUILTINS با
جمع کل ۶۲۷۵ راستی‌آزمایی شد و جمع با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۲ است):
cppSharedLibraryCompiler (اپ C++ Shared Library Compiler،
در گام ۷۷۴ وارسی‌نشده بود و این‌جا از صفحهٔ رسمی MathWorks
وارسی شد) و productionServerArchiveCompiler (اپ
Production Server Archive Compiler از R2025a).
overrideها ۲۴ تاست: هر ۲۴ نام گام ۷۷۴. قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: mcc با -m و -e و -l و
-W و -o و -a و -d، mbuild با -setup، deploytool با -build
و -package، createDeploymentScript از فایل PRJ، ctfroot و
isdeployed و ismcc، mcrversion و mcrinstaller، اپ‌های
کامپایلر با نام پروژهٔ اختیاری، componentinfo و
figToImStream با قالب تصویر و getmcruserdata و
setmcruserdata با کلید و مقدار.
D1 نیمه‌بسته: mcc و mbuild وجود واقعی فایل‌های ورودی و
فایل خروجی را با os.path.isfile می‌سنجند
(NumExistingFiles و AllFilesExist و OutputFileExists،
این‌جا خروجی صفر صادقانه) و سکوی واقعی را دارند؛ هیچ
اجرایی و کتابخانه‌ای ساخته نمی‌شود و Built صفر ماند و
سنجاق ماند.
D2 نیمه‌بسته: deploytool و سیزده اپ کامپایلر (یازده اپ
گام ۷۷۴ و دو اپ تازه) میدان‌های صادقانهٔ WindowOpen=0 و
وجود واقعی فایل پروژه (ProjectFileExists) و شمار اپ‌ها
(NumCompilerApps=13) دارند؛ پنجره و پروژهٔ واقعی باز
نمی‌شود و AppOpen صفر ماند و سنجاق ماند.
D3 نیمه‌بسته: ctfroot پوشهٔ واقعی روی دیسک است
(/tmp/taraz_ctf_777، هنگام ثبت و فراخوانی ساخته می‌شود و
طولش همان ۱۸ سبد است) و mcrversion وجود واقعی آن را
می‌سنجد (CtfRootExists)؛ آرشیو مستقر و محتوای CTF نیست و
isdeployed و ismcc صادقانه صفر ماندند و سنجاقِ پوشهٔ
واقعی گام ۷۷۴ برداشته شد و ماندهٔ آرشیو سنجاق ماند.
D4 نیمه‌بسته: mcrversion و mcrinstaller نسخهٔ واقعی تراز
(TarazVersion) و سکوی واقعی و RuntimeInstalled=0 و وجود
واقعی فایل نصاب (InstallerFileExists، صفر صادقانه) را
کنار Version=simulated و Major/Minor صفر دارند؛ نسخه و
نصاب واقعی MATLAB Runtime نیست و عدد نسخه‌ای ساخته نشد و
سنجاق ماند.
D5 نیمه‌بسته: createDeploymentScript وجود واقعی فایل PRJ
و فایل اسکریپت را می‌سنجد (PrjFileExists و
ScriptFileExists)؛ فایل اسکریپت نوشته نمی‌شود و Created
صفر ماند و سنجاق ماند.
D6 نیمه‌بسته: figToImStream سرآیند واقعی قالب و ابعاد و
چک‌سام فرم‌بستهٔ گام ۷۷۴ را عیناً نگه می‌دارد؛ تصویر
واقعی شکل رمز نمی‌شود و جریان همان سرآیند و چک‌سام است و
سنجاق ماند.
D7 نیمه‌بسته: componentinfo میدان‌های صادقانهٔ
RegistryQueried=0 و سکوی واقعی دارد و userdata در فایل
واقعی JSON زیر پوشهٔ موقت سیستم
(taraz_mcruserdata777.json) ماندگار می‌شود و هنگام ثبت
دوباره خوانده می‌شود و setmcruserdata میدان‌های Persisted
و UserdataFile دارد؛ رجیستری سیستم خوانده نمی‌شود و
Registered صفر ماند و سنجاق ماند. فقط مقدار متنی و عددی
ماندگار می‌شود و NumKeys شمار کلیدهای نشست جاری است.
D8 نیمه‌بسته: cppSharedLibraryCompiler و
productionServerArchiveCompiler ساخته شد و هر دو همان
قرارداد اپ‌های گام ۷۷۴ را دارند (هدف cppSharedLibrary و
productionServerArchive، شمارنده و AppOpen و Built صفر)؛
نحو نقطه‌دار compiler.build.* و compiler.package.* و
compiler.runtime.* و simulink.compiler.* و mps.* نیست و
سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: بازگشت ساختار
شبیه‌سازی‌شده از دو اپ تازه، پوشهٔ ctfroot در
/tmp/taraz_ctf_777 به جای پوشهٔ آرشیو مستقر، فایل
ماندگاری taraz_mcruserdata777.json زیر پوشهٔ موقت،
NumKeys به معنای شمار کلیدهای نشست جاری، نگاشت سکوی
ناشناخته به glnxa64، و میدان‌های شبیه‌سازی WindowOpen و
ProjectFileExists و NumCompilerApps و CtfRootExists و
TarazVersion و RuntimeInstalled و InstallerFileExists و
PrjFileExists و ScriptFileExists و RegistryQueried و
Persisted و UserdataFile و NumExistingFiles و
AllFilesExist و OutputFileExists و Platform. هیچ معنای
ساختگی تمام‌بسته اعلام نشد و Built و AppOpen و Created
همیشه صفرند و isdeployed و ismcc صادقانه صفرند.
"""
import json
import os
import platform
import sys
import tempfile


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "CompilerDeployment"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    CTF_ROOT = "/tmp/taraz_ctf_777"
    USERDATA_FILE = os.path.join(
        tempfile.gettempdir(), "taraz_mcruserdata777.json")
    NUM_APPS = 13

    S = {"userdata": {}, "session_keys": set(),
         "persisted": 0, "app_counts": {}}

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

    def text(name, v, what="متن", allow_empty=False):
        t = text_of(v)
        if t is None or (not t and not allow_empty):
            err(name, f"{what} متن لازم است")
        return t

    def arch():
        mach = platform.machine().lower()
        if sys.platform.startswith("linux"):
            return "glnxa64"
        if sys.platform == "darwin":
            return "maca64" if mach == "arm64" else "maci64"
        if sys.platform.startswith("win"):
            return "win64"
        # labelled guess: unknown platform keeps the
        # simulated Linux arch of step 773
        return "glnxa64"

    def ensure_ctf_root():
        try:
            os.makedirs(CTF_ROOT, exist_ok=True)
        except Exception:
            pass
        return CTF_ROOT

    ensure_ctf_root()

    # ---------- userdata persistence (D7) ----------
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
        data = {}
        for key, v in S["userdata"].items():
            sv = serialisable(v)
            if sv is not None:
                data[key] = sv
        try:
            tmp = USERDATA_FILE + ".tmp777"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            os.replace(tmp, USERDATA_FILE)
            S["persisted"] = 1
        except Exception:
            S["persisted"] = 0
        return S["persisted"]

    def load_persisted():
        try:
            with open(USERDATA_FILE, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            return
        for key, v in data.items():
            if isinstance(v, str):
                S["userdata"][key] = v
            elif isinstance(v, (int, float)):
                S["userdata"][key] = sc(v)
            elif isinstance(v, list):
                S["userdata"][key] = np.asarray(
                    v, dtype=float).reshape(1, -1)
        S["persisted"] = 1

    load_persisted()

    def store_value(name, v):
        t = text_of(v)
        if t is not None:
            return t
        try:
            return np.array(as_array(v), dtype=float)
        except Exception:
            err(name, "مقدار متن یا عددی باشد")

    # ---------- build tools (D1) ----------
    def files_of(obj):
        cell = obj.data[0][0].get("Files")
        if cell is None:
            return []
        return [f for row in cell.data for f in row]

    def build_augment(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            files = files_of(obj)
            if not files:
                # mbuild carries no Files field; recover
                # its input files from the arguments,
                # skipping flag values
                skip = False
                for x in a:
                    t = text_of(x)
                    if skip:
                        skip = False
                    elif t in ("-O", "-I", "-L", "-l",
                               "-output"):
                        skip = True
                    elif t and not t.startswith("-"):
                        files.append(t)
            existing = sum(1 for f in files
                           if os.path.isfile(f))
            output = obj.data[0][0].get("OutputName", "")
            return augment(obj, {
                "NumExistingFiles": sc(existing),
                "AllFilesExist": sc(
                    1 if files and existing == len(files)
                    else 0),
                "OutputFileExists": sc(
                    1 if output and os.path.isfile(output)
                    else 0),
                "Platform": arch()})
        return fn

    # ---------- apps and deploytool (D2/D8) ----------
    def project_exists(project):
        return 1 if project and os.path.isfile(project) else 0

    def deploytool(it, a):
        obj = ORIG["deploytool"](it, a)
        project = obj.data[0][0].get("Project", "")
        return augment(obj, {
            "WindowOpen": sc(0),
            "ProjectFileExists": sc(project_exists(project)),
            "NumCompilerApps": sc(NUM_APPS),
            "Platform": arch()})

    def app_augment(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            project = obj.data[0][0].get("Project", "")
            return augment(obj, {
                "WindowOpen": sc(0),
                "ProjectFileExists":
                    sc(project_exists(project)),
                "NumCompilerApps": sc(NUM_APPS),
                "Platform": arch()})
        return fn

    def make_new_app(name, target):
        def fn(it, a):
            if len(a) > 1:
                err(name, "ورودی اضافه")
            project = (text(name, a[0], "project_name")
                       if a else "")
            count = S["app_counts"].get(name, 0) + 1
            S["app_counts"][name] = count
            return struct({
                "Type": name, "Target": target,
                "Project": project,
                "ProjectLength": sc(len(project)),
                "Count": sc(count),
                "AppOpen": sc(0), "Built": sc(0),
                "Simulated": sc(1),
                "WindowOpen": sc(0),
                "ProjectFileExists":
                    sc(project_exists(project)),
                "NumCompilerApps": sc(NUM_APPS),
                "Platform": arch()})
        return fn

    # ---------- deployment state / runtime (D3/D4/D5) ----------
    def ctfroot(it, a):
        if a:
            err("ctfroot", "ورودی نمی‌گیرد")
        return ensure_ctf_root()

    def mcrversion(it, a):
        obj = ORIG["mcrversion"](it, a)
        return augment(obj, {
            "TarazVersion": str(H.get("version", "")),
            "Platform": arch(),
            "RuntimeInstalled": sc(0),
            "CtfRoot": ensure_ctf_root(),
            "CtfRootExists": sc(
                1 if os.path.isdir(CTF_ROOT) else 0)})

    def mcrinstaller(it, a):
        obj = ORIG["mcrinstaller"](it, a)
        path = obj.data[0][0].get("InstallerPath", "")
        return augment(obj, {
            "TarazVersion": str(H.get("version", "")),
            "Platform": arch(),
            "RuntimeInstalled": sc(0),
            "InstallerFileExists": sc(
                1 if path and os.path.isfile(path) else 0)})

    def create_script(it, a):
        obj = ORIG["createDeploymentScript"](it, a)
        d = obj.data[0][0]
        prj = d.get("PrjFile", "")
        script = d.get("ScriptName", "")
        return augment(obj, {
            "PrjFileExists": sc(
                1 if prj and os.path.isfile(prj) else 0),
            "ScriptFileExists": sc(
                1 if script and os.path.isfile(script)
                else 0),
            "Platform": arch()})

    # ---------- utilities (D6/D7) ----------
    def componentinfo(it, a):
        obj = ORIG["componentinfo"](it, a)
        return augment(obj, {
            "RegistryQueried": sc(0),
            "Platform": arch()})

    def get_userdata(it, a):
        if len(a) != 1:
            err("getmcruserdata", "کلید لازم است")
        key = text("getmcruserdata", a[0], "key")
        if key not in S["userdata"]:
            return np.empty((0, 0))
        v = S["userdata"][key]
        return v.copy() if isinstance(v, np.ndarray) else v

    def set_userdata(it, a):
        if len(a) != 2:
            err("setmcruserdata", "کلید و مقدار لازم است")
        key = text("setmcruserdata", a[0], "key")
        S["userdata"][key] = store_value(
            "setmcruserdata", a[1])
        S["session_keys"].add(key)
        persist()
        return struct({
            "Type": "setmcruserdata", "Key": key,
            "KeyLength": sc(len(key)),
            "NumKeys": sc(len(S["session_keys"])),
            "Stored": sc(1), "Simulated": sc(1),
            "Persisted": sc(S["persisted"]),
            "UserdataFile": USERDATA_FILE})

    def delegate(name):
        def fn(it, a):
            return ORIG[name](it, a)
        return fn

    APPS_774 = (
        "libraryCompiler productionServerCompiler "
        "applicationCompiler webAppCompiler "
        "excelAddinCompiler standaloneApplicationCompiler "
        "javaPackageCompiler cSharedLibraryCompiler "
        "comComponentCompiler pythonPackageCompiler "
        "dotNetAssemblyCompiler").split()

    OVERRIDES = {
        "mcc": build_augment("mcc"),
        "deploytool": deploytool,
        "createDeploymentScript": create_script,
        "ctfroot": ctfroot,
        "isdeployed": delegate("isdeployed"),
        "ismcc": delegate("ismcc"),
        "mcrversion": mcrversion,
        "mcrinstaller": mcrinstaller,
        "mbuild": build_augment("mbuild"),
        "componentinfo": componentinfo,
        "figToImStream": delegate("figToImStream"),
        "getmcruserdata": get_userdata,
        "setmcruserdata": set_userdata,
    }
    for _app in APPS_774:
        OVERRIDES[_app] = app_augment(_app)

    NEW = {
        "cppSharedLibraryCompiler": make_new_app(
            "cppSharedLibraryCompiler", "cppSharedLibrary"),
        "productionServerArchiveCompiler": make_new_app(
            "productionServerArchiveCompiler",
            "productionServerArchive"),
    }
    HELP_NEW = {
        "cppSharedLibraryCompiler": (
            "cppSharedLibraryCompiler(project_name)\n"
            "اپ کتابخانهٔ اشتراکی C++ شبیه‌سازی‌شده؛ "
            "پنجره و ساختی نیست.\n"
            "مثال: h=cppSharedLibraryCompiler('proj777');"
            " s=h.ProjectLength;"),
        "productionServerArchiveCompiler": (
            "productionServerArchiveCompiler(project_name)\n"
            "اپ آرشیو Production Server شبیه‌سازی‌شده؛ "
            "پنجره و ساختی نیست.\n"
            "مثال: h=productionServerArchiveCompiler"
            "('proj777'); s=h.ProjectLength;"),
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], ORIG_ARITY[nm],
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
