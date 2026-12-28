"""گام ۷۸۶ — هستهٔ Polyspace (لاین ۲).

خانواده در PHASES-fa.md صفر بار آمده و هرگز فاز نشده
بود. نامزد نخست کافی بود و نامزدهای بعدی (Embedded
Coder و MATLAB Coder و Datafeed Toolbox و Spreadsheet
Link) سنجیده نشدند: ۱۴ نام سادهٔ مستند و غایب شمرده
شد و این گام هشت نام هسته را می‌سازد:
polyspaceBugFinder و polyspaceCodeProver و
polyspaceConfigure و polyspaceroot و polyspacesetup و
pslinkoptions و pslinkrun و polyspacePackNGo. غیبت هر
هشت پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۳۴۹ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۸ است). شش نام سادهٔ
مستند دیگر غایب و در مانده‌اند و ساخته نشدند:
polyspaceBugFinderServer و polyspaceCodeProverServer و
polyspaceAutosar و pslinkfun و polyspaceArtifact و
pslinkrunCrossRelease. قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: polyspaceBugFinder و
polyspaceCodeProver بی آرگومان رابط کاربری را می‌گشایند
و با فایل پروژه (.psprj و .psprjx) یا فایل نتایج یا
‎-sources یا ‎-results-dir یا ‎-options-file تحلیل
می‌رانند و status برمی‌گردانند؛ polyspaceConfigure
فرمان ساخت را ردیابی و پروژه یا فایل گزینه می‌سازد
(‎-prog و ‎-output-options-file و
‎-output-platform-project و ‎-compilation-database و
‎-no-project و ‎-no-build)؛ polyspaceroot پوشهٔ نصب
را برمی‌گرداند؛ polyspacesetup با install و uninstall
و showpolyspacefolders و گزینه‌های polyspaceFolder و
silent پیوند نصب را برقرار یا قطع می‌کند؛
pslinkoptions با 'ec' یا 'codegen' یا نام مدل یا
S-Function شیء گزینه با پیش‌فرض‌های ResultDir برابر
results_$ModelName$ و VerificationSettings برابر
PrjConfig و VerificationMode برابر BugFinder
می‌سازد؛ pslinkrun روی مدل یا ‎-slcc یا
‎-codegenfolder تحلیل می‌راند و پوشه‌های نتایج
برمی‌گرداند؛ polyspacePackNGo گزینه‌های تحلیل کد
تولیدشده از مدل را بسته‌بندی و مسیر بایگانی
برمی‌گرداند. نامزدهای نقطه‌دار صادقانه رد و در D8
ثبت شدند و هیچ‌یک شبیه‌سازی نشد: polyspace.Project و
polyspace.Options و polyspace.BugFinderResults و
polyspace.CodeProverResults و
polyspace.CodingRulesOptions و
polyspace.GenericTargetOptions و
polyspace.ModelLinkOptions و هر matlab.* مرتبط.
موتور واقعی نیست: هیچ تحلیلی رانده، هیچ پروژه یا
فایل گزینه‌ای ساخته، هیچ نصبی یافته یا پیوندی برقرار
و هیچ بایگانی‌ای بسته نمی‌شود و Status و Analyzed و
Created و Found و Integrated و Packaged همیشه صفرند
و هیچ موفقیتی جعل نشد؛ هستهٔ تحلیلی درحافظه است
(تجزیهٔ هدف و پسوند و حالت و پرچم و گزینه، با
Simulated یک). این مرز در D1 تا D8 ثبت است. سیم‌کشی
با glob خودکار ext_*.py در mr.py است؛ mr.py دست
نخورد و وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Polyspace"

    EXT_CODE = {"psprj": 1, "psprjx": 2, "c": 3,
                "cpp": 4, "cxx": 5, "h": 6, "zip": 7}
    VALUE_FLAGS = {"-sources", "-results-dir",
                   "-options-file", "-misra3",
                   "-compiler", "-prog", "-author",
                   "-target", "-checkers", "-lang"}
    SOLO_FLAGS = {"-nodesktop", "-batch"}
    CONF_VALUE = {"-prog", "-output-options-file",
                  "-output-platform-project",
                  "-update-platform-project",
                  "-compilation-database",
                  "-cache-path", "-build-trace",
                  "-include-sources",
                  "-exclude-sources"}
    CONF_SOLO = {"-no-project", "-no-build", "-module"}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def text(name, v, what="مسیر"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def parts(path):
        depth = path.count("/") + path.count("\\")
        leaf = path.replace("\\", "/").rsplit("/", 1)[-1]
        if "." in leaf[1:]:
            base, ext = leaf.rsplit(".", 1)
        else:
            base, ext = leaf, ""
        return base, ext.lower(), depth

    def checksum(s):
        return sum(ord(c) for c in s)

    def flag(name, v):
        try:
            x = float(np.asarray(as_array(v),
                                 dtype=float).ravel()[0])
        except Exception:
            err(name, "مقدار منطقی لازم است")
        if x not in (0.0, 1.0):
            err(name, "مقدار منطقی ۰ یا ۱ است")
        return int(x)

    def is_opts(v):
        return text_of(v) is None

    # ---------- Bug Finder / Code Prover ----------
    def runner(name, product):
        def fn(it, a):
            target = ""
            mode = 0
            flags = []
            rest = list(a)
            if rest:
                first = text(name, rest[0], "target")
                if first.startswith("-"):
                    mode = 3
                else:
                    target = first
                    _, ext, _ = parts(target)
                    mode = 1 if ext in ("psprj",
                                        "psprjx") else 2
                    rest = rest[1:]
            i = 0
            while i < len(rest):
                f = text(name, rest[i], "option")
                if f in SOLO_FLAGS:
                    flags.append(f)
                    i += 1
                elif f in VALUE_FLAGS:
                    if i + 1 >= len(rest):
                        err(name, f"مقدار {f} لازم است")
                    text(name, rest[i + 1], "value")
                    flags.append(f)
                    i += 2
                else:
                    err(name, f"گزینهٔ ناشناخته: {f}")
            base, ext, depth = parts(target) if target \
                else ("", "", 0)
            return struct({
                "Type": name, "Target": target,
                "NumArgs": sc(len(a)),
                "TargetLength": sc(len(target)),
                "BaseLength": sc(len(base)),
                "ExtLength": sc(len(ext)),
                "ExtCode": sc(EXT_CODE.get(ext, 0)),
                "ModeCode": sc(mode),
                "NumOptions": sc(len(flags)),
                "HasSources": sc("-sources" in flags),
                "HasResultsDir": sc(
                    "-results-dir" in flags),
                "NoDesktop": sc("-nodesktop" in flags),
                "PathDepth": sc(depth),
                "Checksum": sc(checksum(target)),
                "ProductCode": sc(product),
                "Status": sc(0), "Analyzed": sc(0),
                "Simulated": sc(1)})
        return fn

    # ---------- configure from build system ----------
    def polyspaceConfigure(it, a):
        if not a:
            err("polyspaceConfigure",
                "فرمان ساخت لازم است")
        toks = [text("polyspaceConfigure", v, "token")
                for v in a]
        i = 0
        opts = []
        prog = ""
        output = 0
        has_db = 0
        while i < len(toks) and toks[i].startswith("-"):
            f = toks[i]
            if f in CONF_SOLO:
                opts.append(f)
                if f == "-no-project":
                    output = 3
                i += 1
            elif f in CONF_VALUE:
                if i + 1 >= len(toks):
                    err("polyspaceConfigure",
                        f"مقدار {f} لازم است")
                opts.append(f)
                if f == "-prog":
                    prog = toks[i + 1]
                elif f == "-output-options-file":
                    output = 1
                elif f in ("-output-platform-project",
                           "-update-platform-project"):
                    output = 2
                elif f == "-compilation-database":
                    has_db = 1
                i += 2
            else:
                err("polyspaceConfigure",
                    f"گزینهٔ ناشناخته: {f}")
        build = toks[i:]
        if not build and not has_db \
                and "-no-build" not in opts:
            err("polyspaceConfigure",
                "فرمان ساخت لازم است")
        joined = " ".join(toks)
        return struct({
            "Type": "polyspaceConfigure",
            "NumArgs": sc(len(a)),
            "NumOptions": sc(len(opts)),
            "ProgLength": sc(len(prog)),
            "HasProg": sc(bool(prog)),
            "OutputCode": sc(output),
            "HasCompilationDatabase": sc(has_db),
            "BuildTokens": sc(len(build)),
            "BuildLength": sc(sum(len(t)
                                  for t in build)),
            "Checksum": sc(checksum(joined)),
            "Created": sc(0), "Simulated": sc(1)})

    def polyspaceroot(it, a):
        if a:
            err("polyspaceroot", "آرگومان نمی‌گیرد")
        return struct({
            "Type": "polyspaceroot", "Root": "",
            "RootLength": sc(0), "Found": sc(0),
            "Simulated": sc(1)})

    def polyspacesetup(it, a):
        if not a:
            err("polyspacesetup", "عمل لازم است")
        action = text("polyspacesetup", a[0],
                      "action").lower()
        codes = {"install": 1, "uninstall": 2,
                 "showpolyspacefolders": 3}
        if action not in codes:
            err("polyspacesetup",
                f"عمل ناشناخته: {action}")
        rest = list(a[1:])
        if len(rest) % 2:
            err("polyspacesetup",
                "گزینه‌ها جفت نام و مقدارند")
        folder = ""
        silent = 0
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            low = key.lower() if key else ""
            if low == "polyspacefolder":
                folder = text("polyspacesetup",
                              rest[i + 1], "folder")
            elif low == "silent":
                silent = flag("polyspacesetup",
                              rest[i + 1])
            else:
                err("polyspacesetup",
                    f"گزینهٔ ناشناخته: {key}")
        return struct({
            "Type": "polyspacesetup",
            "ActionCode": sc(codes[action]),
            "NumArgs": sc(len(a)),
            "FolderLength": sc(len(folder)),
            "HasFolder": sc(bool(folder)),
            "Silent": sc(silent),
            "Checksum": sc(checksum(folder)),
            "Integrated": sc(0), "Simulated": sc(1)})

    # ---------- Simulink / codegen link ----------
    def pslinkoptions(it, a):
        if len(a) != 1:
            err("pslinkoptions", "یک هدف لازم است")
        target = text("pslinkoptions", a[0], "target")
        kind = {"ec": 1, "codegen": 2}.get(target, 3)
        return struct({
            "Type": "pslinkoptions",
            "Target": target,
            "TargetLength": sc(len(target)),
            "KindCode": sc(kind),
            "VerificationModeCode": sc(1),
            "ResultDirLength": sc(
                len("results_$ModelName$")),
            "VerificationSettingsLength": sc(
                len("PrjConfig")),
            "OpenProjectManager": sc(0),
            "Checksum": sc(checksum(target)),
            "Simulated": sc(1)})

    def pslinkrun(it, a):
        target = ""
        mode = 0
        has_opts = 0
        as_ref = 0
        rest = list(a)
        if rest:
            first = text("pslinkrun", rest[0], "target")
            if first in ("-slcc", "-codegenfolder"):
                mode = 2 if first == "-slcc" else 3
                if len(rest) < 2:
                    err("pslinkrun", "هدف لازم است")
                target = text("pslinkrun", rest[1],
                              "target")
                rest = rest[2:]
            elif first.startswith("-"):
                err("pslinkrun",
                    f"گزینهٔ ناشناخته: {first}")
            else:
                mode = 1
                target = first
                rest = rest[1:]
        for v in rest:
            if is_opts(v):
                try:
                    arr = np.asarray(as_array(v),
                                     dtype=float)
                    if arr.size == 1 and float(
                            arr.ravel()[0]) in (0.0, 1.0):
                        as_ref = int(arr.ravel()[0])
                        continue
                except Exception:
                    pass
                has_opts = 1
            else:
                err("pslinkrun", "آرگومان اضافه")
        base, ext, depth = parts(target) if target \
            else ("", "", 0)
        return struct({
            "Type": "pslinkrun", "Target": target,
            "NumArgs": sc(len(a)),
            "ModeCode": sc(mode),
            "TargetLength": sc(len(target)),
            "HasOpts": sc(has_opts),
            "AsModelRef": sc(as_ref),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(target)),
            "Status": sc(0), "Analyzed": sc(0),
            "Simulated": sc(1)})

    def polyspacePackNGo(it, a):
        if not a or len(a) > 3:
            err("polyspacePackNGo",
                "نام مدل و حداکثر دو آرگومان لازم است")
        model = text("polyspacePackNGo", a[0], "model")
        has_opts = 0
        as_ref = 0
        if len(a) >= 2:
            try:
                arr = np.asarray(as_array(a[1]),
                                 dtype=float)
                has_opts = int(arr.size > 0)
            except Exception:
                has_opts = 1
        if len(a) == 3:
            as_ref = flag("polyspacePackNGo", a[2])
        return struct({
            "Type": "polyspacePackNGo",
            "Model": model,
            "ModelLength": sc(len(model)),
            "NumArgs": sc(len(a)),
            "HasOpts": sc(has_opts),
            "AsModelRef": sc(as_ref),
            "ZipLength": sc(0),
            "Checksum": sc(checksum(model)),
            "Packaged": sc(0), "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["polyspaceBugFinder"] = reg(
        "polyspaceBugFinder",
        runner("polyspaceBugFinder", 1),
        "تحلیل تحلیلی Bug Finder؛ تحلیلی رانده نمی‌شود "
        "و Status صفر است.",
        "h=polyspaceBugFinder('demo786.psprjx',"
        "'-nodesktop'); s=h.ModeCode;", (-1, 1))
    FNS["polyspaceCodeProver"] = reg(
        "polyspaceCodeProver",
        runner("polyspaceCodeProver", 2),
        "تحلیل تحلیلی Code Prover؛ تحلیلی رانده نمی‌شود "
        "و Status صفر است.",
        "h=polyspaceCodeProver('-sources','demo786.c');"
        " s=h.HasSources;", (-1, 1))
    FNS["polyspaceConfigure"] = reg(
        "polyspaceConfigure", polyspaceConfigure,
        "ساخت تحلیلی پروژه از سیستم ساخت؛ چیزی ساخته "
        "نمی‌شود.",
        "h=polyspaceConfigure('-prog','demo786',"
        "'make','-B'); s=h.BuildTokens;", (-1, 1))
    FNS["polyspaceroot"] = reg(
        "polyspaceroot", polyspaceroot,
        "پوشهٔ نصب تحلیلی؛ نصبی یافته نمی‌شود و Found "
        "صفر است.",
        "h=polyspaceroot(); s=h.Found;", (0, 1))
    FNS["polyspacesetup"] = reg(
        "polyspacesetup", polyspacesetup,
        "پیوند تحلیلی نصب با MATLAB؛ پیوندی برقرار "
        "نمی‌شود.",
        "h=polyspacesetup('install','silent',1);"
        " s=h.ActionCode;", (-1, 1))
    FNS["pslinkoptions"] = reg(
        "pslinkoptions", pslinkoptions,
        "گزینه‌های تحلیلی تحلیل کد تولیدشده با "
        "پیش‌فرض‌های مستند.",
        "h=pslinkoptions('codegen'); s=h.KindCode;",
        (1, 1))
    FNS["pslinkrun"] = reg(
        "pslinkrun", pslinkrun,
        "اجرای تحلیلی تحلیل روی مدل یا پوشهٔ codegen؛ "
        "تحلیلی رانده نمی‌شود.",
        "h=pslinkrun('-codegenfolder',"
        "'codegen/lib/demo786'); s=h.ModeCode;",
        (-1, 1))
    FNS["polyspacePackNGo"] = reg(
        "polyspacePackNGo", polyspacePackNGo,
        "بسته‌بندی تحلیلی گزینه‌های تحلیل مدل؛ "
        "بایگانی‌ای ساخته نمی‌شود.",
        "h=polyspacePackNGo('demo786',[],1);"
        " s=h.AsModelRef;", (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
