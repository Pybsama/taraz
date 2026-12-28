# -*- coding: utf-8 -*-
"""گام ۷۸۱ — سازگاری MATLAB Unit Testing متلب
(لاین ۱): نقص‌های D1 تا D8 گام ۷۷۸ (fuzz778-fa.md). ثبت با
glob خودکار ext_compat* پس از ext_fuzz778؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد (فقط کتابخانهٔ استاندارد پایتون و
numpy موجود). سبد فازینگ گام ۷۷۸ عیناً حفظ می‌شود: هر مقدار
آن سبد (شمارش تست و فیکسچر و طول نام functiontests و
testsuite و testrunner و برنامهٔ runperf و نتیجهٔ صلاحیت‌ها و
تهی یا ناتهی بودن پیام شکست و صفرهای Ran و Measured و
NumPlugins بی‌پلاگین) بی‌تغییر ماند و فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد. ۴۱ نام تازهٔ مستند
رسمی MathWorks (غیبت هر ۴۱ پیش از ساخت در برابر mr.BUILTINS
با جمع کل ۶۳۰۱ راستی‌آزمایی شد و جمع با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۴۱ است): localfunctions و
۴۰ همتای assume و assert و fatalAssert برای سیزده پایهٔ
verify گام ۷۷۸ و False که غایب بودند (assume چهارده، assert
دوازده، fatalAssert چهارده؛ جدول رسمی صلاحیت‌های MathWorks
برای هر چهار نوع همان پایه‌ها را دارد). overrideها ۲۴ تاست:
هر ۲۴ نام گام ۷۷۸. ارزیابی هر صلاحیت از همتای verify خودش
می‌آید تا معنای چهار نوع یکی بماند: verify و assume خروجی
[ok, msg] می‌دهند و assert و fatalAssert هنگام شکست خطا
می‌اندازند.
D1 نیمه‌بسته: صلاحیت‌ها آرگومان نخست testCase ساختاری
می‌پذیرند و نتیجه را واقعاً روی همان ساختار ثبت می‌کنند
(NumQualifications و Passed و Failed و Incomplete و LastOk
و LastKind و LastDiagnostic؛ شکست assume در Incomplete
می‌نشیند نه Failed) و شمار نشست نیز در testrunner دیده
می‌شود؛ شیء واقعی matlab.unittest.TestCase و TestResult
نیست و سنجاق ماند. تشخیص ساختار testCase از مقدار ساختاری
با شمار آرگومان و نوع ورودی نخست است و ابهامش در حدس‌های
برچسب‌خورده آمده است.
D2 نیمه‌بسته: functiontests میدان Name و TestNames (سلول
نام تست‌ها) و FixtureNames و SetupCount و TeardownCount و
Discovered و Executed صفر دارد و testsuite میدان Name و
NumExistingSources و AllSourcesExist و Discovered و
Executed صفر دارد؛ آرایهٔ واقعی Test و کشف فایل تست نیست و
Ran صفر ماند و سنجاق ماند.
D3 نیمه‌بسته: runperf میدان‌های صادقانهٔ MeasuredSeconds و
ActualWarmupRuns و ActualMeasurements صفر و
ClockResolutionSeconds واقعی ساعت perf_counter و
TimingMethod برابر none دارد؛ هیچ زمانی اندازه‌گیری نمی‌شود
و Measured و Ran صفر ماندند و سنجاق ماند.
D4 نیمه‌بسته: شکست assume در شمار Incomplete نشست و
testCase ثبت می‌شود و assert و fatalAssert در شمار جدا و
FatalAssertTrips ثبت می‌شوند؛ بدنهٔ تست فیلتر و متوقف
نمی‌شود و نشست واقعاً نمی‌ایستد و سنجاق ماند.
D5 نیمه‌بسته: verifyThat و همتایانش قید متنی با کران صریح
(IsGreaterThan و IsLessThan و IsEqualTo و IsOfClass با
آرگومان سوم) و قید بی‌کران (IsTrue و IsFalse و IsEmpty) و
ساختار قید با میدان‌های Constraint و Bound می‌پذیرند؛ شیء
قید matlab.unittest.constraints.* نیست و صورت متنی بی‌کران
IsGreaterThan همچنان خطاست و سنجاق ماند.
D6 نیمه‌بسته: localfunctions سلول دستگیرهٔ توابع کاربر
ثبت‌شده در مفسر را برمی‌گرداند و گردش‌کار مستند
functiontests(localfunctions) ممکن شد؛ دامنه‌اش توابع ثبت‌شدهٔ
نشست است نه فقط توابع محلی فایل جاری و سنجاق ماند.
D7 نیمه‌بسته: آرگومان تشخیص متنی پایانی صلاحیت‌ها پذیرفته
می‌شود و هنگام شکست به پیام افزوده و در نشست و testCase
ثبت می‌شود و testrunner پلاگین‌های داده‌شده را می‌شمارد
(NumPlugins و PluginNames) با PluginExecuted صفر؛ پلاگین
واقعی اجرا نمی‌شود و سنجاق ماند.
D8 نیمه‌بسته: چهل همتای assume و assert و fatalAssert و
localfunctions ساخته شد؛ نحو نقطه‌دار
matlab.unittest.TestSuite.fromFile و matlab.unittest.TestCase
و matlab.perftest.* و matlab.mock.* نیست و سنجاق ماند.
حدس‌های برچسب‌خورده: ساختار testCase به جای شیء TestCase و
شمارش Passed و Failed و Incomplete روی آن، تشخیص testCase
از شمار آرگومان و نوع ورودی نخست، سلول Name به جای خاصیت
Name آرایهٔ Test، صورت متنی و ساختاری قید verifyThat به جای
شیء قید، دامنهٔ localfunctions برابر توابع ثبت‌شدهٔ نشست،
شمارش پلاگین testrunner از آرگومان‌های پس از mode، و
میدان‌های شبیه‌سازی Discovered و Executed و
NumExistingSources و AllSourcesExist و MeasuredSeconds و
ActualWarmupRuns و ActualMeasurements و
ClockResolutionSeconds و TimingMethod و PluginNames و
PluginExecuted و شمارهای نشست. هیچ معنای ساختگی تمام‌بسته
اعلام نشد و Ran و Measured همیشه صفرند و هیچ موفقیتی جعل
نشد.
"""
import os
import time


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    multi_out = H["multi_out"]
    logical_scalar = H["logical_scalar"]
    cat = "UnitTesting"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)

    S = {"num": 0, "passed": 0, "failed": 0,
         "incomplete": 0, "diagnostics": 0,
         "fatal_trips": 0, "last_diagnostic": ""}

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

    def cell_of(items):
        return CellArray([list(items)]) if items \
            else CellArray([])

    # base -> (core_min, core_max, first_kind, tol_pairs)
    SPECS = {
        "Equal": (2, 2, "any", True),
        "NotEqual": (2, 2, "any", True),
        "LessThanOrEqual": (2, 2, "numeric", False),
        "GreaterThanOrEqual": (2, 2, "numeric", False),
        "NumElements": (2, 2, "any", False),
        "InstanceOf": (2, 2, "any", False),
        "Warning": (1, 2, "handle", False),
        "WarningFree": (1, 1, "handle", False),
        "ReturnsTrue": (1, 1, "handle", False),
        "That": (2, 2, "any", False),
        "Fail": (0, 1, "text", False),
        "Matches": (2, 2, "text", False),
        "SameHandle": (2, 2, "any", False),
        "NotSameHandle": (2, 2, "any", False),
        "True": (1, 1, "scalar", False),
        "False": (1, 1, "scalar", False),
    }
    BASES_778 = ("NotEqual LessThanOrEqual "
                 "GreaterThanOrEqual NumElements "
                 "InstanceOf Warning WarningFree "
                 "ReturnsTrue That Fail Matches "
                 "SameHandle NotSameHandle").split()

    def first_valid(kind, v):
        if kind == "any":
            return True
        if kind == "handle":
            return type(v).__name__ == "FunctionHandle"
        if kind == "text":
            return text_of(v) is not None
        if kind == "numeric":
            return type(v).__name__ == "ndarray"
        if kind == "scalar":
            return type(v).__name__ == "ndarray" \
                and v.size == 1
        return True

    def parse_args(name, base, a):
        """(testcase, core_args, diagnostic)."""
        core_min, core_max, kind, tol = SPECS[base]
        args = list(a)
        testcase = None
        if args and type(args[0]).__name__ == "StructArray" \
                and len(args) - 1 >= core_min \
                and (len(args) > core_max
                     or not first_valid(kind, args[0])):
            testcase = args.pop(0)
        diagnostic = ""
        if base == "That" and len(args) >= 2 and (
                text_of(args[1]) is not None
                or type(args[1]).__name__ == "StructArray"):
            # constraint form: (x, constraint[, bound]
            # [, diagnostic])
            if len(args) == 4 and text_of(args[3]) is not None:
                diagnostic = args.pop()
            return testcase, args, diagnostic
        if tol:
            rest = args[2:]
            i = 0
            while i + 1 < len(rest) and text_of(rest[i]) in (
                    "AbsTol", "RelTol"):
                i += 2
            if len(rest) - i == 1 \
                    and text_of(rest[i]) is not None:
                diagnostic = rest[i]
                args = args[:2 + i]
            return testcase, args, diagnostic
        if base != "Fail" and len(args) == core_max + 1 \
                and text_of(args[-1]) is not None:
            diagnostic = args.pop()
        return testcase, args, diagnostic

    def class_of(v):
        t = type(v).__name__
        if t == "ndarray":
            return "logical" if v.dtype == bool else "double"
        return {"str": "char", "StringArray": "string",
                "CellArray": "cell", "StructArray": "struct",
                "FunctionHandle": "function_handle"}.get(t, t)

    def eval_constraint(name, core):
        """verifyThat constraint form -> (ok, msg)."""
        value = core[0]
        bound = core[2] if len(core) > 2 else None
        if len(core) > 3:
            err(name, "ورودی اضافه")
        spec = core[1]
        if type(spec).__name__ == "StructArray":
            d = spec.data[0][0]
            cname = text_of(d.get("Constraint"))
            if cname is None:
                err(name, "ساختار قید میدان Constraint "
                          "متنی می‌خواهد")
            if bound is None and "Bound" in d:
                bound = d["Bound"]
        else:
            cname = text_of(spec)
        if cname in ("IsTrue", "IsFalse", "IsEmpty"):
            if bound is not None:
                err(name, f"قید {cname} کران نمی‌گیرد")
            if cname == "IsEmpty":
                ok = (len(value) == 0 if isinstance(value, str)
                      else getattr(value, "size", 1) == 0)
            else:
                truth = type(value).__name__ == "ndarray" \
                    and value.size == 1 \
                    and bool(value.ravel()[0])
                ok = truth if cname == "IsTrue" else not truth
            return ok, "" if ok else f"{name}: قید {cname} نقض شد"
        if cname not in ("IsGreaterThan", "IsLessThan",
                         "IsEqualTo", "IsOfClass"):
            err(name, f"قید ناشناخته: {cname}")
        if bound is None:
            err(name, f"قید {cname} کران صریح می‌خواهد؛ "
                      "شیء قید matlab.unittest.constraints.* "
                      "نیست")
        if cname == "IsOfClass":
            want = text_of(bound)
            if want is None:
                err(name, "کران IsOfClass نام کلاس متنی است")
            got = class_of(value)
            ok = got == want or (want == "numeric"
                                 and got == "double")
            return ok, "" if ok else \
                f"{name}: کلاس {got} است، {want} خواسته شد"
        try:
            x = np.asarray(as_array(value), dtype=float)
            y = np.asarray(as_array(bound), dtype=float)
        except Exception:
            err(name, "قید عددی ورودی عددی می‌خواهد")
        if cname == "IsGreaterThan":
            ok = bool(x.size and np.min(x) > np.max(y))
        elif cname == "IsLessThan":
            ok = bool(x.size and np.max(x) < np.min(y))
        else:
            ok = x.shape == y.shape and bool(np.all(
                (x == y) | (np.isnan(x) & np.isnan(y))))
        return ok, "" if ok else f"{name}: قید {cname} نقض شد"

    def evaluate(name, base, it, core):
        if base == "That" and len(core) >= 2 and (
                text_of(core[1]) is not None
                or type(core[1]).__name__ == "StructArray"):
            return eval_constraint(name, core)
        fn = ORIG["verify" + base]
        stack = getattr(it, "_nout_stack", None)
        saved = stack[-1] if stack else None
        if stack:
            stack[-1] = 2
        try:
            out = fn(it, list(core))
        finally:
            if stack:
                stack[-1] = saved
        ok_arr, msg = out[0], out[1]
        ok = bool(np.asarray(ok_arr).ravel()[0])
        return ok, msg if isinstance(msg, str) else ""

    def record(kind, testcase, ok, diagnostic):
        S["num"] += 1
        S["passed"] += 1 if ok else 0
        if not ok and kind == "assume":
            S["incomplete"] += 1
        elif not ok:
            S["failed"] += 1
        if not ok and kind == "fatalAssert":
            S["fatal_trips"] += 1
        if diagnostic:
            S["diagnostics"] += 1
            S["last_diagnostic"] = diagnostic
        if testcase is not None:
            d = testcase.data[0][0]

            def bump(field, delta):
                cur = d.get(field)
                base_v = float(np.asarray(cur).ravel()[0]) \
                    if cur is not None else 0.0
                d[field] = sc(base_v + delta)
                if field not in testcase.fields:
                    testcase.fields.append(field)

            bump("NumQualifications", 1)
            bump("Passed", 1 if ok else 0)
            bump("Failed", 0 if ok or kind == "assume" else 1)
            bump("Incomplete",
                 1 if not ok and kind == "assume" else 0)
            for field, v in (("LastOk", sc(1 if ok else 0)),
                             ("LastKind", kind),
                             ("LastDiagnostic", diagnostic)):
                d[field] = v
                if field not in testcase.fields:
                    testcase.fields.append(field)

    def make_qual(name, kind, base):
        def fn(it, a):
            testcase, core, diagnostic = parse_args(
                name, base, a)
            ok, msg = evaluate(name, base, it, core)
            record(kind, testcase, ok, diagnostic)
            if not ok and diagnostic:
                msg = f"{msg} | {diagnostic}" if msg \
                    else diagnostic
            if kind in ("assert", "fatalAssert"):
                if not ok:
                    err(name, msg or "صلاحیت نقض شد")
                return logical_scalar(True)
            return multi_out(
                it, [logical_scalar(ok), "" if ok else msg])
        return fn

    # ---------- framework (D2/D3/D6/D7) ----------
    FIXTURES = {"setup", "teardown", "setuponce",
                "teardownonce"}

    def functiontests(it, a):
        obj = ORIG["functiontests"](it, a)
        names = []
        if a and type(a[0]).__name__ == "CellArray":
            for row in a[0].data:
                for v in row:
                    t = text_of(v)
                    if t is None and type(v).__name__ == \
                            "FunctionHandle":
                        t = v.name or ""
                    names.append(t or "")
        fixtures = [n for n in names
                    if n.lower() in FIXTURES]
        test_names = []
        cell = obj.data[0][0].get("Names")
        if cell is not None and cell.data:
            test_names = [n for row in cell.data for n in row]
        return augment(obj, {
            "Name": cell_of(test_names),
            "TestNames": cell_of(test_names),
            "FixtureNames": cell_of(fixtures),
            "SetupCount": sc(sum(
                1 for n in fixtures
                if n.lower().startswith("setup"))),
            "TeardownCount": sc(sum(
                1 for n in fixtures
                if n.lower().startswith("teardown"))),
            "Discovered": sc(0), "Executed": sc(0)})

    def source_names(a):
        names = []
        for v in a:
            t = text_of(v)
            if t is not None:
                names.append(t)
            elif type(v).__name__ == "CellArray":
                names.extend(source_names(
                    [x for row in v.data for x in row]))
            elif type(v).__name__ == "StructArray":
                cell = v.data[0][0].get("Name")
                if cell is not None and cell.data:
                    names.extend(
                        n for row in cell.data for n in row
                        if isinstance(n, str))
        return names

    def testsuite(it, a):
        obj = ORIG["testsuite"](it, a)
        names = source_names(a)
        text_sources = [t for t in (text_of(v) for v in a)
                        if t is not None]
        existing = sum(
            1 for t in text_sources
            if os.path.isfile(t) or os.path.isfile(t + ".m"))
        return augment(obj, {
            "Name": cell_of(names),
            "NumExistingSources": sc(existing),
            "AllSourcesExist": sc(
                1 if text_sources
                and existing == len(text_sources) else 0),
            "Discovered": sc(0), "Executed": sc(0)})

    def session_fields():
        return {
            "NumQualifications": sc(S["num"]),
            "NumPassed": sc(S["passed"]),
            "NumFailed": sc(S["failed"]),
            "NumIncomplete": sc(S["incomplete"]),
            "NumDiagnostics": sc(S["diagnostics"]),
            "FatalAssertTrips": sc(S["fatal_trips"]),
            "LastDiagnostic": S["last_diagnostic"]}

    def testrunner(it, a):
        args = list(a)
        plugins = []
        if args and text_of(args[0]) is not None:
            mode_args, plugins = args[:1], args[1:]
        elif args:
            mode_args, plugins = [], args
        else:
            mode_args = []
        obj = ORIG["testrunner"](it, mode_args)
        plugin_names = []
        for p in plugins:
            t = text_of(p)
            if t is None and type(p).__name__ == "StructArray":
                d = p.data[0][0]
                t = text_of(d.get("Name")) \
                    or text_of(d.get("Type"))
            plugin_names.append(t or "plugin")
        extra = {
            "NumPlugins": sc(len(plugins)),
            "PluginNames": cell_of(plugin_names),
            "PluginExecuted": sc(0), "Executed": sc(0)}
        extra.update(session_fields())
        return augment(obj, extra)

    def runperf(it, a):
        obj = ORIG["runperf"](it, a)
        try:
            resolution = time.get_clock_info(
                "perf_counter").resolution
        except Exception:
            resolution = 0.0
        return augment(obj, {
            "MeasuredSeconds": sc(0),
            "ActualWarmupRuns": sc(0),
            "ActualMeasurements": sc(0),
            "ClockResolutionSeconds": sc(resolution),
            "TimingMethod": "none", "Executed": sc(0)})

    def localfunctions(it, a):
        if a:
            err("localfunctions", "ورودی نمی‌گیرد")
        names = list(getattr(it, "functions", {}).keys())
        return cell_of(
            [_mr.FunctionHandle(name=n) for n in names])

    # ---------- registration ----------
    OVERRIDES = {
        "functiontests": functiontests,
        "testsuite": testsuite,
        "testrunner": testrunner,
        "runperf": runperf,
    }
    for _base in BASES_778:
        OVERRIDES["verify" + _base] = make_qual(
            "verify" + _base, "verify", _base)
    for _kind, _bases in (
            ("assert", ("True", "False", "NotEqual")),
            ("assume", ("Equal", "True")),
            ("fatalAssert", ("Equal", "True"))):
        for _base in _bases:
            OVERRIDES[_kind + _base] = make_qual(
                _kind + _base, _kind, _base)

    EXAMPLE_CORE = {
        "NotEqual": "1,2",
        "LessThanOrEqual": "[1 2],2",
        "GreaterThanOrEqual": "[2 3],2",
        "NumElements": "[1 2],2",
        "InstanceOf": "3,'numeric'",
        "Warning": "@() warning('t781:x','w'),'t781:x'",
        "WarningFree": "@() 1",
        "ReturnsTrue": "@() 1<2",
        "That": "3,@(v) v>0",
        "Fail": "",
        "Matches": "'abc781','[0-9]+'",
        "SameHandle": "a,a",
        "NotSameHandle": "[1],[1]",
        "False": "1>2",
    }
    KIND_DESC = {
        "assume": "پیش‌شرط؛ شکست در Incomplete ثبت می‌شود و "
                  "بدنه واقعاً فیلتر نمی‌شود؛ [ok, msg].",
        "assert": "صلاحیت ایستا؛ شکست خطا می‌اندازد.",
        "fatalAssert": "صلاحیت حیاتی؛ شکست خطا می‌اندازد و "
                       "نشست واقعاً نمی‌ایستد.",
    }
    NEW = {"localfunctions": (
        localfunctions,
        "localfunctions\nسلول دستگیرهٔ توابع کاربر ثبت‌شدهٔ "
        "نشست؛ برای functiontests(localfunctions).\n"
        "مثال: c=localfunctions(); s=length(c);",
        (0, 1))}
    for _kind, _bases in (
            ("assume", BASES_778 + ["False"]),
            ("assert", [b for b in BASES_778
                        if b != "NotEqual"]),
            ("fatalAssert", BASES_778 + ["False"])):
        for _base in _bases:
            _name = _kind + _base
            _core = EXAMPLE_CORE[_base]
            _prefix = "a=[1 2]; " if _base == "SameHandle" \
                else ""
            if _kind == "assume":
                _ex = f"{_prefix}[ok,msg]={_name}({_core});" \
                      " s=ok;"
                _arity = (-1, 2)
            elif _base == "Fail":
                _ex = f"try {_name}(); s=0; catch; s=1; end"
                _arity = (-1, 1)
            else:
                _ex = f"{_prefix}s={_name}({_core});"
                _arity = (-1, 1)
            NEW[_name] = (
                make_qual(_name, _kind, _base),
                f"{_name}\n{KIND_DESC[_kind]}\nمثال: {_ex}",
                _arity)

    out = {}
    for nm, fn in OVERRIDES.items():
        arity = (-1, 1) if nm in (
            "functiontests", "testsuite", "testrunner",
            "runperf") else (
            (-1, 2) if nm.startswith(("verify", "assume"))
            else (-1, 1))
        if nm == "functiontests":
            arity = (1, 1)
        out[nm] = (fn, ORIG_HELP[nm], arity,
                   ORIG_CAT.get(nm, cat))
    for nm, (fn, help_text, arity) in NEW.items():
        out[nm] = (fn, help_text, arity, cat)
    return out
