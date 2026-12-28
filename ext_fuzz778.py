"""گام ۷۷۸ — هستهٔ MATLAB Unit Testing (لاین ۲).

نامزد نخست دستور سنجیده شد و پیوت لازم نشد: خانوادهٔ
MATLAB Unit Testing پیش‌تر در هیچ fuzz*-fa.md یا
compat*-fa.md فاز نشده بود (grep سرخط‌ها؛ اشاره‌های
incidental به unittest پایتون در چند گزارش قدیمی
خانواده نیست). نامزدهای بعدی یا نقطه‌دارند
(Simulink Test با sltest.* و DDS با dds.* و بخش
اصلی Report Generator با mlreportgen.*) یا پیش‌تر
فاز شده‌اند (Data Acquisition گام ۶۹۰، Instrument
Control گام ۶۸۶، Vehicle Network گام ۵۵۸، ROS گام
۶۹۸). در خود خانواده، کلاس‌ها نقطه‌دارند
(matlab.unittest.TestCase و TestSuite و TestRunner و
constraints و plugins و selectors و fixtures و
matlab.perftest.* و matlab.mock.*) و صادقانه غایب
می‌مانند؛ اما نام‌های سادهٔ مستند فراوان‌اند:
functiontests و testsuite و testrunner و runperf و
حدود ۲۵ روش صلاحیت‌سنجی برای هر یک از چهار نوع
verify و assume و assert و fatalAssert (جدول رسمی
MathWorks). بخشی پیش‌تر در ext_phase627 آمده بود
(verifyEqual و verifyTrue و runtests و مانند آن، با
دو نام نادرست verifyGreaterThanOrEqualTo و
verifyLessThanOrEqualTo که صورت مستندشان
...OrEqual است)؛ غیبت هر ۲۴ نام این فایل پیش از
ساخت در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل
هنگام بررسی ۶۲۷۵ بود و با لاین‌های موازی در حرکت
است؛ افزودهٔ این فایل دقیقاً ۲۴ است). قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: functiontests از
سلول دستگیره‌های تابع محلی (نام تست با test آغاز یا
پایان می‌یابد و setup و teardown فیکسچرند)،
testsuite و testrunner و runperf (گرم‌کردن ۵ بار و
۴ تا ۲۵۶ اندازه‌گیری در چارچوب عملکرد)، و صلاحیت‌ها
با معنای مستندشان (verify شکست را ثبت می‌کند و
ادامه می‌دهد، assume تست را فیلتر می‌کند، assert
تست جاری و fatalAssert نشست را می‌ایستاند).
چارچوب واقعی نیست: هیچ فایل تستی کشف و هیچ تستی
اجرا و هیچ زمانی اندازه‌گیری نمی‌شود و Ran و
Measured همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
تحلیلی درحافظه است (شمارش تست و فیکسچر از نام‌ها،
ساختار تحلیلی suite و runner و runperf، و صلاحیت‌های
مستقل با قرارداد موجود phase627: verify و assume
خروجی [ok, msg] می‌دهند و assert و fatalAssert هنگام
شکست خطا می‌اندازند، بی آرگومان نخست testCase).
این مرز در D1 تا D8 ثبت است. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد.
"""

import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    multi_out = H["multi_out"]
    logical_scalar = H["logical_scalar"]
    cat = "UnitTesting"

    NAMES = ("functiontests testsuite testrunner runperf "
             "verifyNotEqual verifyLessThanOrEqual "
             "verifyGreaterThanOrEqual verifyNumElements "
             "verifyInstanceOf verifyWarning "
             "verifyWarningFree verifyReturnsTrue "
             "verifyThat verifyFail verifyMatches "
             "verifySameHandle verifyNotSameHandle "
             "assertTrue assertFalse assertNotEqual "
             "assumeEqual assumeTrue fatalAssertEqual "
             "fatalAssertTrue").split()
    FIXTURES = {"setup", "teardown", "setuponce",
                "teardownonce"}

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

    def verdict(it, ok, message):
        return multi_out(
            it, [logical_scalar(bool(ok)),
                 "" if ok else message])

    def num_array(name, v):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, "ورودی عددی لازم است")
        return a

    def equal(name, a, b, abstol=0.0):
        ta, tb = text_of(a), text_of(b)
        if ta is not None or tb is not None:
            return ta is not None and ta == tb
        try:
            x = np.asarray(as_array(a), dtype=float)
            y = np.asarray(as_array(b), dtype=float)
        except Exception:
            return a is b
        if x.shape != y.shape:
            return False
        return bool(np.all(
            (np.abs(x - y) <= abstol)
            | (np.isnan(x) & np.isnan(y)) | (x == y)))

    def tolerances(name, args):
        abstol = 0.0
        i = 0
        while i < len(args):
            key = text_of(args[i])
            if key != "AbsTol" or i + 1 >= len(args):
                err(name, "گزینه فقط 'AbsTol', مقدار است")
            abstol = float(num_array(name, args[i + 1])
                           .ravel()[0])
            if abstol < 0:
                err(name, "AbsTol نامنفی است")
            i += 2
        return abstol

    def scalar_truth(v):
        if type(v).__name__ == "ndarray" and v.size == 1:
            return bool(v.ravel()[0])
        return None

    def class_of(v):
        t = type(v).__name__
        if t == "ndarray":
            return "logical" if v.dtype == bool else "double"
        return {"str": "char", "StringArray": "string",
                "CellArray": "cell", "StructArray": "struct",
                "FunctionHandle": "function_handle"}.get(t, t)

    def numel_of(v):
        if isinstance(v, str):
            return len(v)
        if hasattr(v, "shape"):
            n = 1
            for d in v.shape:
                n *= int(d)
            return n
        return 1

    # ---------- framework (analytic, nothing runs) ----------
    def handle_name(name, v):
        t = text_of(v)
        if t is not None:
            return t
        if type(v).__name__ == "FunctionHandle":
            if not v.name:
                err(name, "دستگیرهٔ ناشناس نام ندارد؛ "
                          "نام تابع محلی لازم است")
            return v.name
        err(name, "سلول دستگیره یا نام لازم است")

    def functiontests(it, a):
        if len(a) != 1 or type(a[0]).__name__ != "CellArray":
            err("functiontests",
                "سلول دستگیره لازم است: "
                "functiontests({@testOne, @setup})")
        names = [handle_name("functiontests", v)
                 for row in a[0].data for v in row]
        tests = [n for n in names
                 if n.lower() not in FIXTURES
                 and (n.lower().startswith("test")
                      or n.lower().endswith("test"))]
        fixtures = [n for n in names
                    if n.lower() in FIXTURES]
        return struct({
            "Type": "functiontests",
            "NumHandles": sc(len(names)),
            "NumTests": sc(len(tests)),
            "NumFixtures": sc(len(fixtures)),
            "Names": CellArray([[n for n in tests]])
            if tests else CellArray([]),
            "NameLength": sc(sum(len(n) for n in tests)),
            "Ran": sc(0), "Simulated": sc(1)})

    def sources(name, a):
        """(num_tests, num_sources, name_length)."""
        tests = srcs = length = 0
        for v in a:
            t = text_of(v)
            if t is not None:
                if not t:
                    err(name, "نام منبع تهی است")
                tests += 1
                srcs += 1
                length += len(t)
            elif type(v).__name__ == "StructArray" \
                    and "NumTests" in v.fields:
                n = int(float(
                    v.data[0][0]["NumTests"].ravel()[0]))
                tests += n
                srcs += 1
                length += int(float(
                    v.data[0][0].get(
                        "NameLength", sc(0)).ravel()[0])) \
                    if "NameLength" in v.fields else 0
            elif type(v).__name__ == "CellArray":
                sub = sources(name, [x for row in v.data
                                     for x in row])
                tests += sub[0]
                srcs += sub[1]
                length += sub[2]
            else:
                err(name, "نام منبع یا ساختار suite لازم است")
        return tests, srcs, length

    def testsuite(it, a):
        tests, srcs, length = sources("testsuite", a)
        return struct({
            "Type": "testsuite", "NumTests": sc(tests),
            "NumSources": sc(srcs),
            "NameLength": sc(length),
            "Ran": sc(0), "Simulated": sc(1)})

    def testrunner(it, a):
        if len(a) > 1:
            err("testrunner", "ورودی اضافه")
        mode = text("testrunner", a[0], "mode") if a \
            else "textoutput"
        if mode.lower() != "textoutput":
            err("testrunner",
                f"حالت ناشناخته: {mode} "
                "(فقط 'textoutput' مستند است)")
        return struct({
            "Type": "testrunner", "Mode": "textoutput",
            "ModeLength": sc(len("textoutput")),
            "NumPlugins": sc(0),
            "Ran": sc(0), "Simulated": sc(1)})

    def runperf(it, a):
        if not a:
            err("runperf", "منبع تست لازم است")
        tests, srcs, length = sources("runperf", a)
        # documented frequentist plan; nothing is measured
        return struct({
            "Type": "runperf", "NumTests": sc(tests),
            "NumSources": sc(srcs),
            "NameLength": sc(length),
            "PlannedWarmupRuns": sc(5),
            "MinMeasurements": sc(4),
            "MaxMeasurements": sc(256),
            "Measured": sc(0), "Ran": sc(0),
            "Simulated": sc(1)})

    # ---------- qualifications ----------
    def make_not_equal(name, throw):
        def fn(it, a):
            if len(a) < 2:
                err(name, "دو ورودی لازم است")
            abstol = tolerances(name, a[2:])
            ok = not equal(name, a[0], a[1], abstol)
            if throw:
                if not ok:
                    err(name, "مقادیر برابرند")
                return logical_scalar(True)
            return verdict(it, ok,
                           f"{name}: مقادیر برابرند")
        return fn

    def make_bound(name, le):
        def fn(it, a):
            if len(a) != 2:
                err(name, "دو ورودی لازم است")
            x = num_array(name, a[0])
            y = num_array(name, a[1])
            if x.size == 0 or y.size == 0:
                return verdict(it, False,
                               f"{name}: ورودی تهی است")
            ok = bool(np.max(x) <= np.min(y)) if le \
                else bool(np.min(x) >= np.max(y))
            return verdict(it, ok, f"{name}: کران نقض شد")
        return fn

    def verify_num_elements(it, a):
        if len(a) != 2:
            err("verifyNumElements", "دو ورودی لازم است")
        want = float(num_array(
            "verifyNumElements", a[1]).ravel()[0])
        got = numel_of(a[0])
        return verdict(it, got == want,
                       f"verifyNumElements: numel "
                       f"{got} است، {want:g} خواسته شد")

    def verify_instance_of(it, a):
        if len(a) != 2:
            err("verifyInstanceOf", "دو ورودی لازم است")
        want = text("verifyInstanceOf", a[1], "class")
        got = class_of(a[0])
        ok = got == want or (want == "numeric"
                             and got == "double")
        return verdict(it, ok,
                       f"verifyInstanceOf: کلاس {got} است، "
                       f"{want} خواسته شد")

    def call_handle(name, it, v):
        if type(v).__name__ != "FunctionHandle":
            err(name, "دستگیرهٔ تابع لازم است")
        return it.call_handle(v, [], 1)

    def verify_warning(it, a):
        if len(a) not in (1, 2):
            err("verifyWarning", "دستگیره و شناسهٔ اختیاری")
        want = text("verifyWarning", a[1], "identifier") \
            if len(a) == 2 else ""
        it._last_warning = ("", "")
        call_handle("verifyWarning", it, a[0])
        got = it._last_warning[1]
        ok = bool(got) and (not want or got == want)
        return verdict(it, ok,
                       f"verifyWarning: شناسه '{got}' است")

    def verify_warning_free(it, a):
        if len(a) != 1:
            err("verifyWarningFree", "دستگیره لازم است")
        it._last_warning = ("", "")
        call_handle("verifyWarningFree", it, a[0])
        got = it._last_warning[1]
        return verdict(it, not got,
                       f"verifyWarningFree: هشدار '{got}'")

    def verify_returns_true(it, a):
        if len(a) != 1:
            err("verifyReturnsTrue", "دستگیره لازم است")
        got = scalar_truth(
            call_handle("verifyReturnsTrue", it, a[0]))
        return verdict(it, got is True,
                       "verifyReturnsTrue: درست برنگشت")

    def verify_that(it, a):
        if len(a) != 2 \
                or type(a[1]).__name__ != "FunctionHandle":
            err("verifyThat",
                "مقدار و دستگیرهٔ گزاره لازم است: "
                "verifyThat(x, @(v) v > 0)")
        got = scalar_truth(it.call_handle(a[1], [a[0]], 1))
        return verdict(it, got is True,
                       "verifyThat: گزاره درست نشد")

    def verify_fail(it, a):
        if len(a) > 1:
            err("verifyFail", "تشخیص اختیاری یک متن است")
        msg = text("verifyFail", a[0], "diagnostic") if a \
            else "verifyFail: شکست بی‌قید"
        return verdict(it, False, msg)

    def verify_matches(it, a):
        if len(a) != 2:
            err("verifyMatches", "متن و الگو لازم است")
        value = text("verifyMatches", a[0], "value")
        pattern = text("verifyMatches", a[1], "pattern")
        try:
            ok = re.search(pattern, value) is not None
        except re.error:
            err("verifyMatches", f"الگوی نادرست: {pattern}")
        return verdict(it, ok,
                       "verifyMatches: الگو یافت نشد")

    def make_same_handle(name, same):
        def fn(it, a):
            if len(a) != 2:
                err(name, "دو ورودی لازم است")
            ok = (a[0] is a[1]) == same
            return verdict(it, ok,
                           f"{name}: هویت نمی‌خواند")
        return fn

    def make_bool(name, want, throw):
        def fn(it, a):
            if len(a) != 1:
                err(name, "یک ورودی لازم است")
            got = scalar_truth(a[0])
            ok = got is not None and got == want
            if throw:
                if not ok:
                    err(name, f"مقدار {got} است")
                return logical_scalar(True)
            return verdict(it, ok,
                           f"{name}: مقدار {got} است")
        return fn

    def make_equal(name, throw):
        def fn(it, a):
            if len(a) < 2:
                err(name, "دو ورودی لازم است")
            abstol = tolerances(name, a[2:])
            ok = equal(name, a[0], a[1], abstol)
            if throw:
                if not ok:
                    err(name, "مقادیر برابر نیستند")
                return logical_scalar(True)
            return verdict(it, ok,
                           f"{name}: مقادیر برابر نیستند")
        return fn

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["functiontests"] = reg(
        "functiontests", functiontests,
        "شمارش تحلیلی تست و فیکسچر از سلول دستگیره؛ "
        "تستی اجرا نمی‌شود.",
        "h=functiontests({'testOne778','setup',"
        "'twoTest'}); s=h.NumTests;", (1, 1))
    FNS["testsuite"] = reg(
        "testsuite", testsuite,
        "ساختار تحلیلی مجموعهٔ تست؛ فایلی کشف نمی‌شود.",
        "h=testsuite('MyTest778'); s=h.NumTests;")
    FNS["testrunner"] = reg(
        "testrunner", testrunner,
        "اجراکنندهٔ تحلیلی textoutput؛ تستی اجرا نمی‌شود.",
        "h=testrunner('textoutput'); s=h.ModeLength;",
        (-1, 1))
    FNS["runperf"] = reg(
        "runperf", runperf,
        "برنامهٔ تحلیلی سنجش عملکرد؛ زمانی اندازه‌گیری "
        "نمی‌شود و Measured صفر است.",
        "h=runperf('MyTest778'); s=h.Measured;")
    FNS["verifyNotEqual"] = reg(
        "verifyNotEqual", make_not_equal("verifyNotEqual",
                                         False),
        "نابرابری بی خطا؛ خروجی [ok, msg] است.",
        "[ok,msg]=verifyNotEqual(1,2); s=ok;", (-1, 2))
    FNS["verifyLessThanOrEqual"] = reg(
        "verifyLessThanOrEqual",
        make_bound("verifyLessThanOrEqual", True),
        "همهٔ actual حداکثر کمینهٔ ceiling؛ [ok, msg].",
        "[ok,msg]=verifyLessThanOrEqual([1 2],2); s=ok;",
        (2, 2))
    FNS["verifyGreaterThanOrEqual"] = reg(
        "verifyGreaterThanOrEqual",
        make_bound("verifyGreaterThanOrEqual", False),
        "همهٔ actual دست‌کم بیشینهٔ floor؛ [ok, msg].",
        "[ok,msg]=verifyGreaterThanOrEqual([2 3],2);"
        " s=ok;", (2, 2))
    FNS["verifyNumElements"] = reg(
        "verifyNumElements", verify_num_elements,
        "شمار عناصر برابر خواسته است؛ [ok, msg].",
        "[ok,msg]=verifyNumElements([1 2;3 4],4); s=ok;",
        (2, 2))
    FNS["verifyInstanceOf"] = reg(
        "verifyInstanceOf", verify_instance_of,
        "کلاس مقدار همان یا زیرنوع آن است؛ [ok, msg].",
        "[ok,msg]=verifyInstanceOf(3,'numeric'); s=ok;",
        (2, 2))
    FNS["verifyWarning"] = reg(
        "verifyWarning", verify_warning,
        "دستگیره هشداری با همان شناسه می‌دهد؛ [ok, msg].",
        "[ok,msg]=verifyWarning(@() warning('t778:x',"
        "'w'),'t778:x'); s=ok;", (-1, 2))
    FNS["verifyWarningFree"] = reg(
        "verifyWarningFree", verify_warning_free,
        "دستگیره هیچ هشداری نمی‌دهد؛ [ok, msg].",
        "[ok,msg]=verifyWarningFree(@() 1); s=ok;", (1, 2))
    FNS["verifyReturnsTrue"] = reg(
        "verifyReturnsTrue", verify_returns_true,
        "دستگیره اسکالر درست برمی‌گرداند؛ [ok, msg].",
        "[ok,msg]=verifyReturnsTrue(@() 1<2); s=ok;",
        (1, 2))
    FNS["verifyThat"] = reg(
        "verifyThat", verify_that,
        "گزارهٔ دستگیره‌ای بر مقدار درست است؛ [ok, msg].",
        "[ok,msg]=verifyThat(3,@(v) v>0); s=ok;", (2, 2))
    FNS["verifyFail"] = reg(
        "verifyFail", verify_fail,
        "شکست بی‌قید؛ همیشه ok صفر است.",
        "[ok,msg]=verifyFail('no778'); s=ok;", (-1, 2))
    FNS["verifyMatches"] = reg(
        "verifyMatches", verify_matches,
        "متن با الگوی منظم می‌خواند؛ [ok, msg].",
        "[ok,msg]=verifyMatches('abc778','[0-9]+');"
        " s=ok;", (2, 2))
    FNS["verifySameHandle"] = reg(
        "verifySameHandle",
        make_same_handle("verifySameHandle", True),
        "دو ورودی یک شیء واحدند؛ [ok, msg].",
        "a=[1 2]; [ok,msg]=verifySameHandle(a,a); s=ok;",
        (2, 2))
    FNS["verifyNotSameHandle"] = reg(
        "verifyNotSameHandle",
        make_same_handle("verifyNotSameHandle", False),
        "دو ورودی دو شیء جدا هستند؛ [ok, msg].",
        "[ok,msg]=verifyNotSameHandle([1],[1]); s=ok;",
        (2, 2))
    FNS["assertTrue"] = reg(
        "assertTrue", make_bool("assertTrue", True, True),
        "اسکالر درست است وگرنه خطا.",
        "s=assertTrue(1<2);", (1, 1))
    FNS["assertFalse"] = reg(
        "assertFalse", make_bool("assertFalse", False, True),
        "اسکالر نادرست است وگرنه خطا.",
        "s=assertFalse(1>2);", (1, 1))
    FNS["assertNotEqual"] = reg(
        "assertNotEqual",
        make_not_equal("assertNotEqual", True),
        "نابرابری وگرنه خطا.",
        "s=assertNotEqual(1,2);", (-1, 1))
    FNS["assumeEqual"] = reg(
        "assumeEqual", make_equal("assumeEqual", False),
        "برابری پیش‌شرط؛ شکست ok صفر می‌دهد و فیلتر "
        "واقعی نیست.",
        "[ok,msg]=assumeEqual(2,2); s=ok;", (-1, 2))
    FNS["assumeTrue"] = reg(
        "assumeTrue", make_bool("assumeTrue", True, False),
        "درستی پیش‌شرط؛ [ok, msg].",
        "[ok,msg]=assumeTrue(1<2); s=ok;", (1, 2))
    FNS["fatalAssertEqual"] = reg(
        "fatalAssertEqual",
        make_equal("fatalAssertEqual", True),
        "برابری حیاتی وگرنه خطا؛ نشست واقعاً نمی‌ایستد.",
        "s=fatalAssertEqual(2,2);", (-1, 1))
    FNS["fatalAssertTrue"] = reg(
        "fatalAssertTrue",
        make_bool("fatalAssertTrue", True, True),
        "درستی حیاتی وگرنه خطا.",
        "s=fatalAssertTrue(1<2);", (1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
