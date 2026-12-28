"""گام ۷۹۰ — هستهٔ Simulink Design Verifier (لاین ۲).

نامزدهای دستور سنجیده شدند: Simulink Coverage در
گام ۷۳۴ بسته شده بود؛ Simulink Test و Requirements
Toolbox و System Composer سطحشان عمدتاً نقطه‌دار است
(sltest.* و slreq.* و systemcomposer.*) و MATLAB Test
نیز عمدتاً نقطه‌دار و روش‌های عمومی است
(matlabtest.* و build و execute که execute از پیش در
هسته هست)؛ پس هر پنج صادقانه رد شدند و هیچ نام
نقطه‌دار یا بی‌سندی شبیه‌سازی نشد. محور به Simulink
Design Verifier چرخید که در PHASES-fa.md صفر بار آمده
و هرگز فاز نشده بود: ۱۷ نام سادهٔ مستند و غایب شمرده
شد و این گام هشت نام هسته را می‌سازد: sldvoptions و
sldvrun و sldvcompat و sldvmakeharness و
sldvmergeharness و sldvlogsignals و sldvruntest و
sldvextract. غیبت هر هشت پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۶۳۶۲ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ
این فایل دقیقاً ۸ است). نه نام سادهٔ مستند دیگر غایب
و در مانده‌اند و ساخته نشدند: sldvreport و
sldvruntestopts و sldvharnessopts و sldvmakefilter و
sldvgencov و sldvgenspreadsheet و sldvtimer و
sldvmergedata و sldvruncgvtest. قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: sldvoptions بی
آرگومان یا با نام مدل شیء گزینه با پیش‌فرض‌های
Mode برابر TestGeneration و MaxProcessTime برابر
۳۰۰ و ModelCoverageObjectives برابر
ConditionDecision و MaxTestCaseSteps برابر ۱۰۰۰۰
می‌سازد؛ sldvrun بی آرگومان یا با مدل و گزینه و
showUI و startCov تحلیل می‌راند و status برمی‌گرداند؛
sldvcompat سازگاری مدل با تحلیل را می‌سنجد؛
sldvmakeharness از مدل و دادهٔ لاگ‌شده مدل هارنس
‎<model>_harness می‌سازد؛ sldvmergeharness چند هارنس
را یکی می‌کند؛ sldvlogsignals مقادیر پورت ورودی
زیرسامانه را لاگ می‌کند؛ sldvruntest مدل را با دادهٔ
آزمون شبیه‌سازی می‌کند؛ sldvextract زیرسامانه را به
مدل تازه می‌کشد. نامزدهای نقطه‌دار صادقانه رد و در
D8 ثبت شدند و هیچ‌یک شبیه‌سازی نشد: sldv.test و
sldv.condition و Sldv.Options و هر sltest.* و
slreq.* و systemcomposer.* و matlabtest.* مرتبط.
موتور واقعی نیست: هیچ تحلیلی رانده، هیچ مدلی خوانده
یا ساخته یا ادغام یا شبیه‌سازی و هیچ سیگنالی لاگ
نمی‌شود و Status و Analyzed و Checked و Compatible
و Created و Merged و Logged و Ran و Coverage و
Extracted همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
تحلیلی درحافظه است (تجزیهٔ مسیر و برگ و پرچم و
گزینه، با Simulated یک). این مرز در D1 تا D8 ثبت
است. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "Simulink Design Verifier"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def text(name, v, what="مدل"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def parts(path):
        depth = path.count("/")
        leaf = path.rsplit("/", 1)[-1]
        if "." in leaf[1:]:
            base = leaf.rsplit(".", 1)[0]
        else:
            base = leaf
        return leaf, base, depth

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

    def present(name, v, what="گزینه"):
        if text_of(v) is not None:
            err(name, f"{what} متن نیست")
        try:
            return int(np.asarray(as_array(v)).size > 0)
        except Exception:
            return 1

    def sldvoptions(it, a):
        if len(a) > 1:
            err("sldvoptions", "حداکثر یک مدل")
        model = text("sldvoptions", a[0]) if a else ""
        return struct({
            "Type": "sldvoptions", "Model": model,
            "NumArgs": sc(len(a)),
            "HasModel": sc(bool(model)),
            "ModelLength": sc(len(model)),
            "ModeCode": sc(1),
            "ModeLength": sc(len("TestGeneration")),
            "MaxProcessTime": sc(300),
            "CoverageLength": sc(
                len("ConditionDecision")),
            "MaxTestCaseSteps": sc(10000),
            "Checksum": sc(checksum(model)),
            "Simulated": sc(1)})

    def sldvrun(it, a):
        if len(a) > 4:
            err("sldvrun", "حداکثر چهار آرگومان")
        model = text("sldvrun", a[0]) if a else ""
        has_opts = present("sldvrun", a[1]) \
            if len(a) >= 2 else 0
        show_ui = flag("sldvrun", a[2]) \
            if len(a) >= 3 else 0
        has_cov = present("sldvrun", a[3], "startCov") \
            if len(a) == 4 else 0
        _, _, depth = parts(model) if model \
            else ("", "", 0)
        return struct({
            "Type": "sldvrun", "Model": model,
            "NumArgs": sc(len(a)),
            "HasModel": sc(bool(model)),
            "ModelLength": sc(len(model)),
            "HasOpts": sc(has_opts),
            "ShowUI": sc(show_ui),
            "HasStartCov": sc(has_cov),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(model)),
            "Status": sc(0), "Analyzed": sc(0),
            "Simulated": sc(1)})

    def sldvcompat(it, a):
        if not a or len(a) > 2:
            err("sldvcompat", "مدل و حداکثر یک گزینه")
        model = text("sldvcompat", a[0])
        has_opts = present("sldvcompat", a[1]) \
            if len(a) == 2 else 0
        _, _, depth = parts(model)
        return struct({
            "Type": "sldvcompat", "Model": model,
            "NumArgs": sc(len(a)),
            "ModelLength": sc(len(model)),
            "HasOpts": sc(has_opts),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(model)),
            "Status": sc(0), "Checked": sc(0),
            "Compatible": sc(0), "Simulated": sc(1)})

    def sldvmakeharness(it, a):
        if not a or len(a) > 3:
            err("sldvmakeharness",
                "مدل و حداکثر داده و گزینه")
        model = text("sldvmakeharness", a[0])
        has_data = present("sldvmakeharness", a[1],
                           "داده") if len(a) >= 2 else 0
        has_opts = present("sldvmakeharness", a[2]) \
            if len(a) == 3 else 0
        leaf, _, depth = parts(model)
        return struct({
            "Type": "sldvmakeharness", "Model": model,
            "NumArgs": sc(len(a)),
            "ModelLength": sc(len(model)),
            "LeafLength": sc(len(leaf)),
            "HasData": sc(has_data),
            "HasOpts": sc(has_opts),
            "HarnessLength": sc(len(leaf)
                                + len("_harness")),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(model)),
            "Created": sc(0), "Simulated": sc(1)})

    def sldvmergeharness(it, a):
        if len(a) < 2:
            err("sldvmergeharness",
                "دست‌کم دو هارنس لازم است")
        names = [text("sldvmergeharness", v, "هارنس")
                 for v in a]
        return struct({
            "Type": "sldvmergeharness",
            "NumArgs": sc(len(a)),
            "NumHarnesses": sc(len(names)),
            "TotalLength": sc(sum(len(n)
                                  for n in names)),
            "FirstLength": sc(len(names[0])),
            "LastLength": sc(len(names[-1])),
            "Checksum": sc(checksum("".join(names))),
            "Merged": sc(0), "Simulated": sc(1)})

    def sldvlogsignals(it, a):
        if len(a) != 1:
            err("sldvlogsignals", "یک مسیر لازم است")
        path = text("sldvlogsignals", a[0], "مسیر")
        leaf, base, depth = parts(path)
        return struct({
            "Type": "sldvlogsignals", "Path": path,
            "NumArgs": sc(1),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "BaseLength": sc(len(base)),
            "Checksum": sc(checksum(path)),
            "NumSignals": sc(0), "Logged": sc(0),
            "Simulated": sc(1)})

    def sldvruntest(it, a):
        if len(a) < 2 or len(a) > 3:
            err("sldvruntest",
                "مدل و داده و حداکثر یک گزینه")
        model = text("sldvruntest", a[0])
        has_data = present("sldvruntest", a[1], "داده")
        has_opts = present("sldvruntest", a[2]) \
            if len(a) == 3 else 0
        leaf, _, depth = parts(model)
        return struct({
            "Type": "sldvruntest", "Model": model,
            "NumArgs": sc(len(a)),
            "ModelLength": sc(len(model)),
            "LeafLength": sc(len(leaf)),
            "HasData": sc(has_data),
            "HasOpts": sc(has_opts),
            "PathDepth": sc(depth),
            "Checksum": sc(checksum(model)),
            "Ran": sc(0), "Coverage": sc(0),
            "Simulated": sc(1)})

    def sldvextract(it, a):
        if not a or len(a) > 2:
            err("sldvextract",
                "مسیر و حداکثر نام مدل تازه")
        path = text("sldvextract", a[0], "مسیر")
        new = text("sldvextract", a[1], "مدل تازه") \
            if len(a) == 2 else ""
        leaf, _, depth = parts(path)
        return struct({
            "Type": "sldvextract", "Path": path,
            "NumArgs": sc(len(a)),
            "PathLength": sc(len(path)),
            "PathDepth": sc(depth),
            "LeafLength": sc(len(leaf)),
            "HasNewModel": sc(bool(new)),
            "NewModelLength": sc(len(new)),
            "Checksum": sc(checksum(path + new)),
            "Extracted": sc(0), "Simulated": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["sldvoptions"] = reg(
        "sldvoptions", sldvoptions,
        "گزینه‌های تحلیلی Design Verifier با پیش‌فرض‌های "
        "مستند.",
        "h=sldvoptions('demo790'); s=h.MaxProcessTime;",
        (-1, 1))
    FNS["sldvrun"] = reg(
        "sldvrun", sldvrun,
        "اجرای تحلیلی Design Verifier؛ تحلیلی رانده "
        "نمی‌شود و Status صفر است.",
        "o=sldvoptions(); h=sldvrun('demo790',o,1);"
        " s=h.ShowUI;", (-1, 1))
    FNS["sldvcompat"] = reg(
        "sldvcompat", sldvcompat,
        "سنجش تحلیلی سازگاری مدل؛ مدلی سنجیده نمی‌شود.",
        "h=sldvcompat('demo790'); s=h.Checked;",
        (-1, 1))
    FNS["sldvmakeharness"] = reg(
        "sldvmakeharness", sldvmakeharness,
        "ساخت تحلیلی مدل هارنس؛ مدلی ساخته نمی‌شود.",
        "h=sldvmakeharness('demo790');"
        " s=h.HarnessLength;", (-1, 1))
    FNS["sldvmergeharness"] = reg(
        "sldvmergeharness", sldvmergeharness,
        "ادغام تحلیلی هارنس‌ها؛ ادغامی انجام نمی‌شود.",
        "h=sldvmergeharness('a790_harness',"
        "'b790_harness'); s=h.NumHarnesses;", (-1, 1))
    FNS["sldvlogsignals"] = reg(
        "sldvlogsignals", sldvlogsignals,
        "لاگ تحلیلی سیگنال‌های ورودی؛ سیگنالی لاگ "
        "نمی‌شود.",
        "h=sldvlogsignals('demo790/ctrl790');"
        " s=h.PathDepth;", (1, 1))
    FNS["sldvruntest"] = reg(
        "sldvruntest", sldvruntest,
        "شبیه‌سازی تحلیلی مدل با دادهٔ آزمون؛ "
        "شبیه‌سازی‌ای انجام نمی‌شود.",
        "d=sldvlogsignals('demo790/ctrl790');"
        " h=sldvruntest('demo790',d); s=h.Ran;",
        (-1, 1))
    FNS["sldvextract"] = reg(
        "sldvextract", sldvextract,
        "کشیدن تحلیلی زیرسامانه به مدل تازه؛ مدلی ساخته "
        "نمی‌شود.",
        "h=sldvextract('demo790/ctrl790','new790');"
        " s=h.NewModelLength;", (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
