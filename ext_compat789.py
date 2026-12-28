# -*- coding: utf-8 -*-
"""گام ۷۸۹ — سازگاری Polyspace متلب (لاین ۱): نقص‌های
D1 تا D8 گام ۷۸۶ (fuzz786-fa.md). ثبت با glob خودکار
ext_compat* پس از ext_fuzz786؛ mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد پایتون و numpy
موجود). سبد فازینگ گام ۷۸۶ عیناً حفظ می‌شود: هر مقدار آن
سبد (طول و پایه و پسوند و کد حالت و شمار گزینه و چک‌سام و
صفرهای Status و Analyzed و Created و Found و Integrated و
Packaged) بی‌تغییر ماند و فقط رفتار واقعیِ قابل‌سنجش و
میدان‌های صادقانه افزوده شد. ۶ نام تازهٔ مستند رسمی
MathWorks (غیبت هر ۶ پیش از ساخت در برابر mr.BUILTINS با
جمع کل ۶۳۶۲ راستی‌آزمایی شد و جمع با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۶ است؛ هر شش همان
نام‌های سادهٔ مستند ساخته‌نشدهٔ کاتالوگ گام ۷۸۶‌اند و در
صفحه‌های رسمی MathWorks وارسی شدند):
polyspaceBugFinderServer و polyspaceCodeProverServer
(فراخوانی سرور از خط فرمان متلب) و polyspaceAutosar
(‎[status,msg] با ‎-create-project و ‎-update-project و
‎-update-and-clean-project و ‎-arxml-dir و ‎-sources-dir و
‎-output-platform-project) و pslinkfun (annotations و
openresults و settemplate و gettemplate و
advancedoptions و enablebacktomodel و help و metrics و
jobmonitor و stop) و polyspaceArtifact (از R2024a؛ نام
مدل و psOpt و asModelRef و artifacts) و
pslinkrunCrossRelease (از R2021a؛ مدل و psOpt و
asModelRef و فایل گزینه، دو خروجی پوشه). overrideها ۸
تاست: هر ۸ نام گام ۷۸۶. هیچ موفقیتی جعل نشد: Status و
Analyzed و Created و Found و Integrated و Packaged و
Generated و Annotated و Opened و Stopped همیشه صفرند و
هیچ تحلیل ایستایی رانده، هیچ پروژه یا فایل گزینه یا
بایگانی یا مصنوعی ساخته، هیچ نصبی یافته یا پیوندی برقرار
نمی‌شود و هیچ نتیجهٔ تحلیل (نقص و خطای زمان اجرا و قاعدهٔ
کدگذاری) ساخته نمی‌شود.
D1 نیمه‌بسته: runnerها و pslinkrun و polyspacePackNGo
میدان Message علت انجام‌نشدن و مسیرهای برنامه‌ریزی‌شده و
وجود واقعی فایل‌ها روی دیسک دارند (TargetExists و
TargetBytes و SourcesExists و ResultsDir و
ResultsDirExists و OptionsFileExists و
PlannedResultsDir و PlannedZip و ZipExists) و
polyspaceAutosar با دو خروجی شکل مستند [status,msg] را
واقعاً می‌دهد (status صفر صادقانه) و
pslinkrunCrossRelease با دو خروجی دو مسیر تهی صادقانه
می‌دهد؛ تک‌خروجی‌ها همچنان ساختارند نه status عددی یا
مسیر پوشهٔ مستند و سنجاق ماند.
D2 نیمه‌بسته: گزینه‌های مستند ‎-checkers و ‎-lang و
‎-compiler و ‎-target و ‎-misra3 اعتبارسنجی و پرچم
می‌شوند (HasCheckers و HasLang و HasCompiler و
HasTarget و HasMisra) و وجود واقعی منبع و فایل گزینه
سنجیده می‌شود؛ هیچ تحلیل ایستای واقعی رانده و رابط
کاربری گشوده نمی‌شود و Status و Analyzed صفر ماندند و
سنجاق ماند.
D3 نیمه‌بسته: polyspaceConfigure متن فرمان ساخت
(BuildCommand) و مسیر خروجی برنامه‌ریزی‌شده (OutputFile)
و وجود واقعی آن و پایگاه دادهٔ کامپایل
(CompilationDatabase و CompilationDatabaseExists) و
BuildTraced صفر دارد؛ هیچ فرمان ساختی ردیابی و پروژه و
فایل گزینه‌ای ساخته نمی‌شود و Created صفر ماند و سنجاق
ماند.
D4 نیمه‌بسته: polyspaceroot سکوی واقعی (Platform) و
حضور متغیر محیطی POLYSPACE_ROOT (EnvRoot و
EnvRootPresent) و حضور اجرایی polyspace-bug-finder روی
PATH (BugFinderOnPath) را واقعاً می‌سنجد؛ هیچ نصب
واقعی‌ای یافته نمی‌شود و Root تهی و Found صفر ماند و
سنجاق ماند.
D5 نیمه‌بسته: polyspacesetup پوشهٔ داده‌شده (Folder) و
وجود واقعی آن (FolderExists) و LinkWritten صفر دارد؛
هیچ پیوند نصبی برقرار یا قطع و پوشه‌ای فهرست نمی‌شود و
Integrated صفر ماند و سنجاق ماند.
D6 نیمه‌بسته: pslinkoptions پیش‌فرض‌های مستند را به
صورت متن واقعی دارد (VerificationMode برابر BugFinder و
ResultDir برابر results_$ModelName$ و
VerificationSettings برابر PrjConfig) و Settable صفر
صادقانه است؛ شیء قابل تنظیم نیست و انتساب
VerificationMode کد VerificationModeCode را همگام
نمی‌کند و سنجاق ماند.
D7 نیمه‌بسته: pslinkrun وجود واقعی فایل مدل
(ModelFileExists برای ‎.slx و ‎.mdl) و پوشهٔ نتایج
برنامه‌ریزی‌شده و وجود واقعی آن و polyspacePackNGo
مسیر بایگانی برنامه‌ریزی‌شده و وجود واقعی آن را می‌سنجند
و pslinkfun و polyspaceArtifact و
pslinkrunCrossRelease به صورت تحلیلی با صفرهای صادقانه
ساخته شدند؛ هیچ کد تولیدشده‌ای تحلیل و بایگانی و مصنوعی
ساخته نمی‌شود و Analyzed و Packaged و Generated صفر
ماندند و سنجاق ماند.
D8 نیمه‌بسته: شش نام سادهٔ مستند مانده ساخته شد؛ نحو
نقطه‌دار polyspace.Project و polyspace.Options و
polyspace.BugFinderResults و
polyspace.CodeProverResults و
polyspace.CodingRulesOptions و
polyspace.GenericTargetOptions و
polyspace.ModelLinkOptions نیست و سنجاق ماند.
حدس‌های برچسب‌خورده: مجموعهٔ پرچم سرورها همان مجموعهٔ
runner گام ۷۸۶، پوشهٔ نتایج برنامه‌ریزی‌شدهٔ pslinkrun و
pslinkrunCrossRelease از پیش‌فرض مستند
results_$ModelName$، بایگانی برنامه‌ریزی‌شدهٔ
polyspacePackNGo با پسوند ‎.zip کنار نام مدل، بازگشت متن
تهی pslinkfun('gettemplate') به جای مسیر قالب واقعی، دو
مسیر تهی pslinkrunCrossRelease به جای پوشه‌های واقعی، و
میدان‌های شبیه‌سازی Message و TargetExists و TargetBytes
و Sources و SourcesExists و ResultsDir و
ResultsDirExists و OptionsFile و OptionsFileExists و
HasCheckers و HasLang و HasCompiler و HasTarget و
HasMisra و Server و BuildCommand و OutputFile و
OutputExists و CompilationDatabase و
CompilationDatabaseExists و BuildTraced و Platform و
EnvRoot و EnvRootPresent و BugFinderOnPath و Folder و
FolderExists و LinkWritten و VerificationMode و
ResultDir و VerificationSettings و Settable و
ModelFileExists و PlannedResultsDir و PlannedZip و
ZipExists و ModeCode و ProjectFolder و
ProjectFolderExists و ArxmlDir و SourcesDir و
OutputPlatformProject و Created و Action و ActionCode و
AnnotationType و AnnotationKind و Template و
TemplateExists و Annotated و Opened و Stopped و Model و
HasOpts و AsModelRef و ArtifactsSpecified و Generated و
PathToArtifacts و OptionsFileExists. هیچ معنای ساختگی
تمام‌بسته اعلام نشد.
"""
import os
import shutil
import sys


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    multi_out = H["multi_out"]
    cat = "Polyspace"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    VALUE_FLAGS = {"-sources", "-results-dir",
                   "-options-file", "-misra3",
                   "-compiler", "-prog", "-author",
                   "-target", "-checkers", "-lang"}
    SOLO_FLAGS = {"-nodesktop", "-batch"}
    NO_ANALYSIS = ("no static analysis was performed; "
                   "no Polyspace engine is available")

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

    def file_info(path):
        if path and os.path.isfile(path):
            return 1, os.path.getsize(path)
        return 0, 0

    def text_arg(name, v, what="متن"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def flag(name, v):
        try:
            x = float(np.asarray(H["as_array"](v),
                                 dtype=float).ravel()[0])
        except Exception:
            err(name, "مقدار منطقی لازم است")
        if x not in (0.0, 1.0):
            err(name, "مقدار منطقی ۰ یا ۱ است")
        return int(x)

    def flag_values(a):
        """value-flag -> value, solo flags -> True."""
        vals = {}
        rest = list(a)
        if rest and text_of(rest[0]) \
                and not text_of(rest[0]).startswith("-"):
            rest = rest[1:]
        i = 0
        while i < len(rest):
            f = text_of(rest[i])
            if f in SOLO_FLAGS:
                vals[f] = True
                i += 1
            elif f in VALUE_FLAGS and i + 1 < len(rest):
                vals[f] = text_of(rest[i + 1]) or ""
                i += 2
            else:
                i += 1
        return vals

    def runner_extra(a, target):
        vals = flag_values(a)
        t_exists, t_bytes = file_info(target)
        src = vals.get("-sources", "")
        src_exists, _ = file_info(src)
        res_dir = vals.get("-results-dir", "")
        opt = vals.get("-options-file", "")
        opt_exists, _ = file_info(opt)
        return {
            "Message": NO_ANALYSIS,
            "TargetExists": sc(t_exists),
            "TargetBytes": sc(t_bytes),
            "Sources": src,
            "SourcesExists": sc(src_exists),
            "ResultsDir": res_dir,
            "ResultsDirExists": sc(
                bool(res_dir) and os.path.isdir(res_dir)),
            "OptionsFile": opt,
            "OptionsFileExists": sc(opt_exists),
            "HasCheckers": sc("-checkers" in vals),
            "HasLang": sc("-lang" in vals),
            "HasCompiler": sc("-compiler" in vals),
            "HasTarget": sc("-target" in vals),
            "HasMisra": sc("-misra3" in vals)}

    def model_file_exists(model):
        return int(any(os.path.isfile(model + ext)
                       for ext in (".slx", ".mdl")))

    def planned_results(model):
        base = model.replace("\\", "/").rsplit("/", 1)[-1]
        return "results_" + base if base else ""

    # ---------- overrides (D1-D7) ----------
    def make_runner(name):
        def fn(it, a):
            obj = ORIG[name](it, a)
            return augment(obj, runner_extra(
                a, obj.data[0][0]["Target"]))
        return fn

    def polyspaceConfigure(it, a):
        obj = ORIG["polyspaceConfigure"](it, a)
        toks = [text_of(v) or "" for v in a]
        output_file = ""
        database = ""
        for i, t in enumerate(toks[:-1]):
            if t in ("-output-options-file",
                     "-output-platform-project",
                     "-update-platform-project"):
                output_file = toks[i + 1]
            elif t == "-compilation-database":
                database = toks[i + 1]
        out_exists, _ = file_info(output_file)
        db_exists, _ = file_info(database)
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "BuildCommand": " ".join(toks),
            "OutputFile": output_file,
            "OutputExists": sc(out_exists),
            "CompilationDatabase": database,
            "CompilationDatabaseExists": sc(db_exists),
            "BuildTraced": sc(0)})

    def polyspaceroot(it, a):
        obj = ORIG["polyspaceroot"](it, a)
        env_root = os.environ.get("POLYSPACE_ROOT", "")
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "Platform": sys.platform,
            "EnvRoot": env_root,
            "EnvRootPresent": sc(bool(env_root)),
            "BugFinderOnPath": sc(
                shutil.which("polyspace-bug-finder")
                is not None)})

    def polyspacesetup(it, a):
        obj = ORIG["polyspacesetup"](it, a)
        folder = ""
        for i in range(1, len(a) - 1, 2):
            key = text_of(a[i])
            if key and key.lower() == "polyspacefolder":
                folder = text_of(a[i + 1]) or ""
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "Folder": folder,
            "FolderExists": sc(
                bool(folder) and os.path.isdir(folder)),
            "LinkWritten": sc(0)})

    def pslinkoptions(it, a):
        obj = ORIG["pslinkoptions"](it, a)
        return augment(obj, {
            "VerificationMode": "BugFinder",
            "ResultDir": "results_$ModelName$",
            "VerificationSettings": "PrjConfig",
            "Settable": sc(0)})

    def pslinkrun(it, a):
        obj = ORIG["pslinkrun"](it, a)
        d = obj.data[0][0]
        planned = planned_results(d["Target"]) \
            if int(d["ModeCode"].ravel()[0]) == 1 else ""
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(
                model_file_exists(d["Target"])),
            "PlannedResultsDir": planned,
            "ResultsDirExists": sc(
                bool(planned) and os.path.isdir(planned))})

    def polyspacePackNGo(it, a):
        obj = ORIG["polyspacePackNGo"](it, a)
        model = obj.data[0][0]["Model"]
        planned = model + ".zip"
        zip_exists, _ = file_info(planned)
        return augment(obj, {
            "Message": NO_ANALYSIS,
            "ModelFileExists": sc(model_file_exists(model)),
            "PlannedZip": planned,
            "ZipExists": sc(zip_exists)})

    # ---------- new plain names (D7/D8) ----------
    def make_server(name, product):
        def fn(it, a):
            # same analytic contract as the desktop
            # runner; no server analysis is submitted
            obj = ORIG["polyspaceBugFinder"](it, a)
            d = obj.data[0][0]
            d["Type"] = name
            d["ProductCode"] = sc(product)
            return augment(obj, dict(
                runner_extra(a, d["Target"]),
                Server=sc(1)))
        return fn

    AUTOSAR_VALUE = {"-create-project", "-update-project",
                     "-update-and-clean-project",
                     "-arxml-dir", "-sources-dir",
                     "-select-arxml-files",
                     "-select-source-files"}
    AUTOSAR_SOLO = {"-output-platform-project",
                    "-generate-autosar-headers"}

    def polyspaceAutosar(it, a):
        name = "polyspaceAutosar"
        if not a:
            err(name, "حالت ‎-create-project یا "
                      "‎-update-project لازم است")
        modes = {"-create-project": 1,
                 "-update-project": 2,
                 "-update-and-clean-project": 3}
        toks = [text_arg(name, v, "option") for v in a]
        if toks[0] not in modes:
            err(name, f"حالت ناشناخته: {toks[0]}")
        vals = {}
        i = 0
        while i < len(toks):
            f = toks[i]
            if f in AUTOSAR_SOLO:
                vals[f] = True
                i += 1
            elif f in AUTOSAR_VALUE:
                if i + 1 >= len(toks):
                    err(name, f"مقدار {f} لازم است")
                vals[f] = toks[i + 1]
                i += 2
            else:
                err(name, f"گزینهٔ ناشناخته: {f}")
        folder = vals.get(toks[0], "")
        obj = struct({
            "Type": name, "ModeCode": sc(modes[toks[0]]),
            "NumArgs": sc(len(a)),
            "ProjectFolder": folder,
            "ProjectFolderExists": sc(
                os.path.isdir(folder)),
            "ArxmlDir": vals.get("-arxml-dir", ""),
            "SourcesDir": vals.get("-sources-dir", ""),
            "OutputPlatformProject": sc(
                "-output-platform-project" in vals),
            "Message": NO_ANALYSIS,
            "Checksum": sc(sum(ord(c)
                               for c in " ".join(toks))),
            "Status": sc(0), "Analyzed": sc(0),
            "Created": sc(0), "Simulated": sc(1)})
        if it._nout_stack[-1] >= 2:
            return multi_out(it, [sc(0), NO_ANALYSIS])
        return obj

    PSLINKFUN_ACTIONS = {
        "annotations": 1, "openresults": 2,
        "settemplate": 3, "gettemplate": 4,
        "advancedoptions": 5, "enablebacktomodel": 6,
        "help": 7, "metrics": 8, "jobmonitor": 9,
        "stop": 10}

    def pslinkfun(it, a):
        name = "pslinkfun"
        if not a:
            err(name, "عمل لازم است")
        action = text_arg(name, a[0], "action").lower()
        if action not in PSLINKFUN_ACTIONS:
            err(name, f"عمل ناشناخته: {action}")
        rest = list(a[1:])
        ann_type = ann_kind = template = ""
        if action == "annotations":
            if len(rest) % 2:
                err(name, "گزینه‌ها جفت نام و مقدارند")
            for i in range(0, len(rest), 2):
                key = text_of(rest[i])
                if key not in ("type", "kind", "status",
                               "comment", "block"):
                    err(name, f"گزینهٔ ناشناخته: {key}")
                if key == "type":
                    ann_type = text_arg(name, rest[i + 1],
                                        "type")
                elif key == "kind":
                    ann_kind = text_arg(name, rest[i + 1],
                                        "kind")
        elif action in ("openresults", "settemplate"):
            if len(rest) != 1:
                err(name, "یک آرگومان لازم است")
            template = text_arg(name, rest[0], "target") \
                if action == "settemplate" else ""
            if action == "openresults":
                text_arg(name, rest[0], "systemName")
        elif rest:
            err(name, "آرگومان اضافه")
        if action == "gettemplate":
            # documented template path is not known here;
            # empty text is the honest unknown
            return ""
        tpl_exists, _ = file_info(template)
        return struct({
            "Type": name, "Action": action,
            "ActionCode": sc(PSLINKFUN_ACTIONS[action]),
            "NumArgs": sc(len(a)),
            "AnnotationType": ann_type,
            "AnnotationKind": ann_kind,
            "Template": template,
            "TemplateExists": sc(tpl_exists),
            "Message": NO_ANALYSIS,
            "Annotated": sc(0), "Opened": sc(0),
            "Stopped": sc(0), "Simulated": sc(1)})

    def _model_args(name, a, max_args):
        if len(a) > max_args:
            err(name, "آرگومان اضافه")
        model = text_arg(name, a[0], "model") if a else ""
        has_opts = 0
        as_ref = 0
        if len(a) >= 2:
            try:
                arr = np.asarray(H["as_array"](a[1]),
                                 dtype=float)
                has_opts = int(arr.size > 0)
            except Exception:
                has_opts = 1
        if len(a) >= 3:
            as_ref = flag(name, a[2])
        return model, has_opts, as_ref

    def polyspaceArtifact(it, a):
        name = "polyspaceArtifact"
        model, has_opts, as_ref = _model_args(name, a, 4)
        artifacts = ""
        if len(a) == 4:
            artifacts = text_arg(name, a[3], "artifacts")
        return struct({
            "Type": name, "Model": model,
            "ModelLength": sc(len(model)),
            "NumArgs": sc(len(a)),
            "HasOpts": sc(has_opts),
            "AsModelRef": sc(as_ref),
            "ArtifactsSpecified": sc(bool(artifacts)),
            "ModelFileExists": sc(
                model_file_exists(model) if model else 0),
            "PathToArtifacts": "",
            "Message": NO_ANALYSIS,
            "Generated": sc(0), "Simulated": sc(1)})

    def pslinkrunCrossRelease(it, a):
        name = "pslinkrunCrossRelease"
        if not a:
            err(name, "نام مدل لازم است")
        model, has_opts, as_ref = _model_args(name, a, 4)
        options_file = ""
        if len(a) == 4:
            options_file = text_arg(name, a[3],
                                    "OptionsFile")
        opt_exists, _ = file_info(options_file)
        planned = planned_results(model)
        obj = struct({
            "Type": name, "Model": model,
            "ModelLength": sc(len(model)),
            "NumArgs": sc(len(a)),
            "HasOpts": sc(has_opts),
            "AsModelRef": sc(as_ref),
            "OptionsFile": options_file,
            "OptionsFileExists": sc(opt_exists),
            "ModelFileExists": sc(model_file_exists(model)),
            "PlannedResultsDir": planned,
            "ResultsDirExists": sc(
                os.path.isdir(planned)),
            "Message": NO_ANALYSIS,
            "Status": sc(0), "Analyzed": sc(0),
            "Simulated": sc(1)})
        if it._nout_stack[-1] >= 2:
            # documented [polyspaceFolder, resultsFolder];
            # both honestly empty, nothing was analyzed
            return multi_out(it, ["", ""])
        return obj

    OVERRIDES = {
        "polyspaceBugFinder":
            make_runner("polyspaceBugFinder"),
        "polyspaceCodeProver":
            make_runner("polyspaceCodeProver"),
        "polyspaceConfigure": polyspaceConfigure,
        "polyspaceroot": polyspaceroot,
        "polyspacesetup": polyspacesetup,
        "pslinkoptions": pslinkoptions,
        "pslinkrun": pslinkrun,
        "polyspacePackNGo": polyspacePackNGo,
    }
    NEW = {
        "polyspaceBugFinderServer": (
            make_server("polyspaceBugFinderServer", 3),
            "polyspaceBugFinderServer\nBug Finder سرور "
            "تحلیلی؛ تحلیلی فرستاده نمی‌شود و Status صفر "
            "است.\nمثال: h=polyspaceBugFinderServer"
            "('demo789.psprjx','-nodesktop');"
            " s=h.Server;", (-1, 1)),
        "polyspaceCodeProverServer": (
            make_server("polyspaceCodeProverServer", 4),
            "polyspaceCodeProverServer\nCode Prover سرور "
            "تحلیلی؛ تحلیلی فرستاده نمی‌شود و Status صفر "
            "است.\nمثال: h=polyspaceCodeProverServer"
            "('-sources','demo789.c'); s=h.Server;",
            (-1, 1)),
        "polyspaceAutosar": (
            polyspaceAutosar,
            "polyspaceAutosar\nتحلیل تحلیلی AUTOSAR؛ "
            "پروژه‌ای ساخته و تحلیلی رانده نمی‌شود.\n"
            "مثال: [st,msg]=polyspaceAutosar"
            "('-create-project','proj789','-arxml-dir',"
            "'arxml789','-sources-dir','src789'); s=st;",
            (-1, 2)),
        "pslinkfun": (
            pslinkfun,
            "pslinkfun\nمدیریت تحلیلی تحلیل مدل؛ حاشیه و "
            "نمایشگری ساخته و گشوده نمی‌شود.\n"
            "مثال: h=pslinkfun('annotations','type','RTE',"
            "'kind','ZDV'); s=h.ActionCode;", (-1, 1)),
        "polyspaceArtifact": (
            polyspaceArtifact,
            "polyspaceArtifact\nمصنوع تحلیلی مدل؛ مصنوعی "
            "ساخته نمی‌شود و Generated صفر است.\n"
            "مثال: h=polyspaceArtifact('demo789',[],1);"
            " s=h.AsModelRef;", (-1, 1)),
        "pslinkrunCrossRelease": (
            pslinkrunCrossRelease,
            "pslinkrunCrossRelease\nتحلیل تحلیلی کد "
            "نسخهٔ پیشین؛ تحلیلی رانده نمی‌شود.\n"
            "مثال: h=pslinkrunCrossRelease('demo789',[],0);"
            " s=h.Analyzed;", (-1, 2)),
    }

    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], (-1, 1),
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
