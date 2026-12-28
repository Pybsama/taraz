"""گام ۷۷۴ — هستهٔ MATLAB Compiler و Deployment (لاین ۲).

نامزد دستور سنجیده شد: فهرست رسمی Application
Deployment در MathWorks بیشتر نقطه‌دار است
(compiler.build.* و compiler.package.* و
compiler.runtime.* و simulink.compiler.* و mps.*) و
mclmcrInitialize و MCRVersion نام‌های C و .NET‌اند، نه
تابع متلب، و depfun حذف‌شده و
matlab.codetools.requiredFilesAndProducts نقطه‌دار
است؛ اما با اپ‌های هدف‌ویژهٔ R2025a شمار نام‌های
سادهٔ مستند غایب به ۲۴ رسید و پیوت لازم نشد
(cppSharedLibraryCompiler وارسی نشد و نیامد؛ املای
مستند dotNetAssemblyCompiler و excelAddinCompiler
است). غیبت هر ۲۴ نام پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۶۲۴۶ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ
این فایل دقیقاً ۲۴ است). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: mcc با -m و -e و -l و -W و -o
و -a و -d، deploytool با -build و -package،
createDeploymentScript از فایل PRJ، ctfroot و
isdeployed و ismcc، mcrversion و mcrinstaller،
mbuild با -setup، اپ‌های applicationCompiler تا
dotNetAssemblyCompiler با نام پروژهٔ اختیاری،
componentinfo و figToImStream با قالب تصویر و
getmcruserdata و setmcruserdata با کلید و مقدار.
استقرار واقعی نیست: هیچ اجرایی و کتابخانه و آرشیو
CTF و نصاب و Runtime و پنجرهٔ اپی ساخته نمی‌شود و
Built و AppOpen و Created همیشه صفرند و هیچ موفقیتی
جعل نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ گزینه‌های
mcc و mbuild و استنتاج هدف و نام خروجی، شمارندهٔ
بازشدن اپ‌ها، رجیستری userdata، جریان بایت
شبیه‌سازی‌شدهٔ figToImStream با سرآیند قالب و
چک‌سام فرم‌بسته) و این مرز در D1 تا D8 ثبت است.
isdeployed و ismcc صادقانه صفرند، چون این مفسر نه
مستقر است و نه در حال کامپایل. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""

import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "CompilerDeployment"

    NAMES = ("mcc deploytool createDeploymentScript "
             "ctfroot isdeployed ismcc mcrversion "
             "mcrinstaller mbuild libraryCompiler "
             "productionServerCompiler applicationCompiler "
             "webAppCompiler excelAddinCompiler "
             "standaloneApplicationCompiler "
             "javaPackageCompiler cSharedLibraryCompiler "
             "comComponentCompiler pythonPackageCompiler "
             "dotNetAssemblyCompiler componentinfo "
             "figToImStream getmcruserdata "
             "setmcruserdata").split()

    APPS = {
        "libraryCompiler": "library",
        "productionServerCompiler": "productionServerArchive",
        "applicationCompiler": "standaloneApplication",
        "webAppCompiler": "webAppArchive",
        "excelAddinCompiler": "excelAddIn",
        "standaloneApplicationCompiler":
            "standaloneApplication",
        "javaPackageCompiler": "javaPackage",
        "cSharedLibraryCompiler": "cSharedLibrary",
        "comComponentCompiler": "comComponent",
        "pythonPackageCompiler": "pythonPackage",
        "dotNetAssemblyCompiler": "dotNETAssembly",
    }
    W_TARGETS = {
        "main": "standaloneApplication",
        "winmain": "standaloneWindowsApplication",
        "excel": "excelAddIn",
        "python": "pythonPackage",
        "java": "javaPackage",
        "dotnet": "dotNETAssembly",
        "com": "comComponent",
        "cpplib": "cppSharedLibrary",
        "lib": "cSharedLibrary",
        "mpsxl": "excelClientForProductionServer",
        "hadoop": "hadoop",
        "ctf": "productionServerArchive",
    }
    HEADERS = {
        "png": [137, 80, 78, 71],
        "jpg": [255, 216, 255],
        "jpeg": [255, 216, 255],
        "gif": [71, 73, 70, 56],
        "bmp": [66, 77],
        "tif": [73, 73, 42, 0],
        "tiff": [73, 73, 42, 0],
    }

    state = {"userdata": {}, "app_counts": {}}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def text(name, v, what="متن", allow_empty=False):
        t = text_of(v)
        if t is None or (not t and not allow_empty):
            err(name, f"{what} متن لازم است")
        return t

    def no_args(name, a):
        if a:
            err(name, "ورودی نمی‌گیرد")

    def base_name(path):
        name = re.split(r"[/\\]", path)[-1]
        return re.sub(r"\.[A-Za-z0-9]+$", "", name)

    def store_value(name, v):
        t = text_of(v)
        if t is not None:
            return t
        try:
            return np.array(as_array(v), dtype=float)
        except Exception:
            err(name, "مقدار متن یا عددی باشد")

    # ---------- mcc / mbuild ----------
    def parse_flags(name, a, bool_flags, value_flags):
        files, opts, values = [], [], {}
        i = 0
        while i < len(a):
            t = text(name, a[i], "گزینه یا فایل")
            if t.startswith("-") and t != "-":
                if t in bool_flags:
                    opts.append(t)
                elif t in value_flags:
                    if i + 1 >= len(a):
                        err(name, f"مقدار {t} لازم است")
                    values.setdefault(t, []).append(
                        text(name, a[i + 1], f"مقدار {t}"))
                    opts.append(t)
                    i += 1
                else:
                    err(name, f"گزینهٔ ناشناخته: {t}")
            else:
                files.append(t)
            i += 1
        return files, opts, values

    def mcc(it, a):
        if not a:
            err("mcc", "گزینه و فایل لازم است")
        files, opts, values = parse_flags(
            "mcc", a,
            {"-m", "-e", "-l", "-H", "-v", "-b", "-j", "-s",
             "-N", "-g", "-C", "-?"},
            {"-a", "-d", "-o", "-W", "-R", "-T", "-B", "-I",
             "-p", "-L"})
        if "-?" in opts:
            return struct({
                "Type": "mcc", "Target": "help",
                "OutputName": "", "NumFiles": sc(0),
                "NumOptions": sc(len(opts)),
                "NumAdditionalFiles": sc(0),
                "Built": sc(0), "Simulated": sc(1),
                "Files": CellArray([]),
                "OutputLength": sc(0)})
        if not files:
            err("mcc", "فایل ورودی لازم است")
        target = "unspecified"
        if "-m" in opts:
            target = "standaloneApplication"
        if "-e" in opts:
            target = "standaloneWindowsApplication"
        if "-l" in opts:
            target = "cSharedLibrary"
        if "-H" in opts:
            target = "hadoop"
        if "-W" in values:
            spec = values["-W"][-1]
            key = spec.split(":")[0].lower()
            if key not in W_TARGETS:
                err("mcc", f"هدف -W ناشناخته: {key}")
            target = W_TARGETS[key]
        output = (values["-o"][-1] if "-o" in values
                  else base_name(files[0]))
        return struct({
            "Type": "mcc", "Target": target,
            "OutputName": output,
            "NumFiles": sc(len(files)),
            "NumOptions": sc(len(opts)),
            "NumAdditionalFiles":
                sc(len(values.get("-a", []))),
            "Built": sc(0), "Simulated": sc(1),
            "Files": CellArray([[f for f in files]]),
            "OutputLength": sc(len(output))})

    def mbuild(it, a):
        files, opts, values = parse_flags(
            "mbuild", a,
            {"-setup", "-v", "-g", "-help", "-?"},
            {"-O", "-I", "-L", "-l", "-output"})
        setup = 1 if "-setup" in opts else 0
        if not files and not setup and "-help" not in opts \
                and "-?" not in opts:
            err("mbuild", "فایل یا -setup لازم است")
        output = (values["-output"][-1]
                  if "-output" in values
                  else (base_name(files[0]) if files else ""))
        return struct({
            "Type": "mbuild", "Setup": sc(setup),
            "OutputName": output,
            "NumFiles": sc(len(files)),
            "NumOptions": sc(len(opts)),
            "Built": sc(0), "Simulated": sc(1),
            "OutputLength": sc(len(output))})

    # ---------- deployment state / runtime ----------
    def deploytool(it, a):
        mode, project = "open", ""
        if len(a) == 1:
            project = text("deploytool", a[0], "project")
            if project in ("-build", "-package"):
                err("deploytool", "نام پروژه لازم است")
        elif len(a) == 2:
            flag = text("deploytool", a[0], "گزینه")
            if flag not in ("-build", "-package"):
                err("deploytool", f"گزینهٔ ناشناخته: {flag}")
            mode = flag[1:]
            project = text("deploytool", a[1], "project")
        elif len(a) > 2:
            err("deploytool", "ورودی اضافه")
        return struct({
            "Type": "deploytool", "Mode": mode,
            "Project": project,
            "ProjectLength": sc(len(project)),
            "AppOpen": sc(0), "Built": sc(0),
            "Simulated": sc(1)})

    def create_script(it, a):
        if len(a) not in (1, 2):
            err("createDeploymentScript",
                "فایل PRJ لازم است")
        prj = text("createDeploymentScript", a[0], "prjFile")
        if not prj.lower().endswith(".prj"):
            err("createDeploymentScript",
                "فایل ورودی پسوند .prj داشته باشد")
        script = (text("createDeploymentScript", a[1],
                       "scriptFile") if len(a) == 2
                  else base_name(prj) + ".m")
        return struct({
            "Type": "createDeploymentScript",
            "PrjFile": prj, "ScriptName": script,
            "ScriptLength": sc(len(script)),
            "Created": sc(0), "Simulated": sc(1)})

    def ctfroot(it, a):
        no_args("ctfroot", a)
        return "/simulated/ctfroot"

    def isdeployed(it, a):
        no_args("isdeployed", a)
        return sc(0)  # truthful: not running deployed

    def ismcc(it, a):
        no_args("ismcc", a)
        return sc(0)  # truthful: not compiling

    def mcrversion(it, a):
        no_args("mcrversion", a)
        # no real MATLAB Runtime: no version is invented
        return struct({
            "Type": "mcrversion", "Version": "simulated",
            "Major": sc(0), "Minor": sc(0),
            "NumNames": sc(len(NAMES)), "Simulated": sc(1)})

    def mcrinstaller(it, a):
        no_args("mcrinstaller", a)
        return struct({
            "Type": "mcrinstaller", "Version": "simulated",
            "InstallerPath": "/simulated/mcrinstaller",
            "PathLength": sc(len("/simulated/mcrinstaller")),
            "Downloaded": sc(0), "Simulated": sc(1)})

    # ---------- compiler apps ----------
    def make_app(name, target):
        def fn(it, a):
            if len(a) > 1:
                err(name, "ورودی اضافه")
            project = (text(name, a[0], "project_name")
                       if a else "")
            count = state["app_counts"].get(name, 0) + 1
            state["app_counts"][name] = count
            return struct({
                "Type": name, "Target": target,
                "Project": project,
                "ProjectLength": sc(len(project)),
                "Count": sc(count),
                "AppOpen": sc(0), "Built": sc(0),
                "Simulated": sc(1)})
        return fn

    # ---------- deployment utilities ----------
    def componentinfo(it, a):
        if len(a) > 1:
            err("componentinfo", "ورودی اضافه")
        name = text("componentinfo", a[0], "component") \
            if a else ""
        return struct({
            "Type": "componentinfo", "Name": name,
            "NameLength": sc(len(name)),
            "Registered": sc(0), "Simulated": sc(1)})

    def fig_stream(it, a):
        if len(a) not in (1, 2):
            err("figToImStream", "fig و قالب اختیاری لازم است")
        try:
            fig = np.asarray(as_array(a[0]), dtype=float)
        except Exception:
            err("figToImStream", "fig عددی لازم است")
        if fig.size == 0 or not np.all(np.isfinite(fig)):
            err("figToImStream", "fig متناهی و ناتهی باشد")
        fmt = (text("figToImStream", a[1], "format").lower()
               if len(a) == 2 else "png")
        if fmt not in HEADERS:
            err("figToImStream", f"قالب ناشناخته: {fmt}")
        rows, cols = fig.shape if fig.ndim == 2 else (1, fig.size)
        checksum = int((np.sum(np.round(np.abs(fig)))
                        + fig.size) % 256)
        # simulated stream: format header + shape + checksum
        return np.array([HEADERS[fmt]
                         + [rows % 256, cols % 256, checksum]],
                        dtype=float)

    def get_userdata(it, a):
        if len(a) != 1:
            err("getmcruserdata", "کلید لازم است")
        key = text("getmcruserdata", a[0], "key")
        if key not in state["userdata"]:
            return np.empty((0, 0))
        v = state["userdata"][key]
        return v.copy() if isinstance(v, np.ndarray) else v

    def set_userdata(it, a):
        if len(a) != 2:
            err("setmcruserdata", "کلید و مقدار لازم است")
        key = text("setmcruserdata", a[0], "key")
        state["userdata"][key] = store_value(
            "setmcruserdata", a[1])
        return struct({
            "Type": "setmcruserdata", "Key": key,
            "KeyLength": sc(len(key)),
            "NumKeys": sc(len(state["userdata"])),
            "Stored": sc(1), "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["mcc"] = reg(
        "mcc", mcc,
        "تجزیهٔ گزینه‌های کامپایل شبیه‌سازی‌شده؛ ساخته نمی‌شود.",
        "h=mcc('-m','magic774.m'); s=h.NumFiles;")
    FNS["deploytool"] = reg(
        "deploytool", deploytool,
        "فهرست اپ‌های استقرار شبیه‌سازی‌شده؛ پنجره‌ای نیست.",
        "h=deploytool('-build','proj774');"
        " s=h.ProjectLength;")
    FNS["createDeploymentScript"] = reg(
        "createDeploymentScript", create_script,
        "اسکریپت استقرار شبیه‌سازی‌شده از PRJ؛ فایلی نیست.",
        "h=createDeploymentScript('proj774.prj');"
        " s=h.ScriptLength;")
    FNS["ctfroot"] = reg(
        "ctfroot", ctfroot,
        "ریشهٔ CTF شبیه‌سازی‌شده.",
        "s=length(ctfroot());", (0, 1))
    FNS["isdeployed"] = reg(
        "isdeployed", isdeployed,
        "حالت استقرار؛ این مفسر مستقر نیست و صفر است.",
        "s=isdeployed();", (0, 1))
    FNS["ismcc"] = reg(
        "ismcc", ismcc,
        "حالت کامپایل؛ این مفسر در کامپایل نیست و صفر است.",
        "s=ismcc();", (0, 1))
    FNS["mcrversion"] = reg(
        "mcrversion", mcrversion,
        "نسخهٔ Runtime شبیه‌سازی‌شده؛ عدد نسخه ساخته نشده است.",
        "h=mcrversion(); s=h.Simulated;", (0, 1))
    FNS["mcrinstaller"] = reg(
        "mcrinstaller", mcrinstaller,
        "نصاب Runtime شبیه‌سازی‌شده؛ دانلودی نیست.",
        "h=mcrinstaller(); s=h.PathLength;", (0, 1))
    FNS["mbuild"] = reg(
        "mbuild", mbuild,
        "پیوند شبیه‌سازی‌شده با کتابخانهٔ ساخته‌شده.",
        "h=mbuild('-setup'); s=h.Setup;")
    for _app, _target in APPS.items():
        FNS[_app] = reg(
            _app, make_app(_app, _target),
            "اپ کامپایلر شبیه‌سازی‌شده؛ پنجره و ساختی نیست.",
            f"h={_app}('proj774'); s=h.ProjectLength;")
    FNS["componentinfo"] = reg(
        "componentinfo", componentinfo,
        "اطلاعات کامپوننت COM شبیه‌سازی‌شده؛ رجیستری نیست.",
        "h=componentinfo('comp774'); s=h.NameLength;")
    FNS["figToImStream"] = reg(
        "figToImStream", fig_stream,
        "جریان بایت تصویر شبیه‌سازی‌شده با سرآیند قالب.",
        "b=figToImStream([1 2;3 4],'png'); s=length(b);")
    FNS["getmcruserdata"] = reg(
        "getmcruserdata", get_userdata,
        "خواندن دادهٔ کاربر Runtime شبیه‌سازی‌شده.",
        "setmcruserdata('k774',7); s=getmcruserdata('k774');")
    FNS["setmcruserdata"] = reg(
        "setmcruserdata", set_userdata,
        "نشاندن دادهٔ کاربر Runtime شبیه‌سازی‌شده.",
        "h=setmcruserdata('k774',7); s=h.Stored;")

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
