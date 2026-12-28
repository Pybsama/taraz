# -*- coding: utf-8 -*-
"""گام ۵۹۷ — سازگاری Risk Management Toolbox: باقی‌مانده‌های
D1 تا D8 گام ۵۹۴ (fuzz594-fa.md).

قراردادها از صفحه‌های رسمی MathWorks راستی‌آزمایی شده‌اند:
makedist (Normal با mu و sigma و پیش‌فرض 0 و 1؛
tLocationScale با mu و sigma و nu و پیش‌فرض 0 و 1 و 5)،
creditDefaultCopula و creditMigrationCopula (جدول Portfolio
با ID و EAD/PD/LGD/Weights یا migrationValues/ratings/LGD/
Weights، RatingLabels، UseParallel برابر "off"،
PortfolioLosses و PortfolioValues خالی تا simulate)،
simulate و getScenarios (خروجی NumCounterparties در N)،
confidenceBands با RiskMeasure و ConfidenceIntervalLevel و
NumPoints و جدول NumScenarios/Lower/سنجه/Upper، transprob
با جدول ID/Date/Rating و رتبهٔ متنی و برچسب پیش‌فرض
AAA تا D، developmentTriangle با جدول Origin/Development/
Claims و ویژگی‌های Origin و Development و Description و
LatestDiagonal و SelectedLinkRatio و TailFactor،
portfolioECL با جدول‌های IDدار و ستون‌های سناریو و
ScenarioNames و ScenarioProbabilities، varbacktest و
esbacktest با summary مستند (ستون‌های PortfolioID و VaRID
و VaRLevel و ObservedLevel و Observations و Failures و
Expected و Ratio و FirstFailure/Missing و برای ES
ExpectedSeverity و ObservedSeverity؛ PortfolioID پیش‌فرض
'Portfolio' و Time پیش‌فرض 1:NumRows)، unconditional
Acerbi–Szekely برای esbacktestbysim (رد اگر آماره از مقدار
بحرانی کمتر باشد)، و CDS با BusinessDayConvention پیش‌فرض
actual و مقادیر follow و previous و modifiedfollow و
modifiedprevious.

روش الگوی ext_compat است: نسخهٔ پیشین در ORIG نگه داشته
می‌شود و هرجا رفتار تازه لازم نیست، کار عیناً به همان نسخه
سپرده می‌شود تا شاهد فاز گام ۵۹۴ دست‌نخورده بماند. نام
تازه دو تاست: makedist و unconditional. باقی‌مانده‌های
نام‌برده در compat597-fa.md ثبت‌اند؛ عدد و نام بی‌سند
ساخته نمی‌شود.
"""
import math
from datetime import date, datetime

import mr as _mr


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "مدیریت ریسک"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۵۹۷: " + note +
                         "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۵۹۷: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def new_name(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(nout)
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    def nout(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    # ---------- helpers ----------
    def is_text(v):
        return isinstance(v, str) or text_of(v) is not None

    def text_arg(name, v, what="ورودی"):
        t = v if isinstance(v, str) else text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return str(t).strip()

    def is_table(v):
        return hasattr(v, "names") and hasattr(v, "cols")

    def arr(name, v, what="ورودی", allow_nan=False):
        if is_text(v) or isinstance(
                v, (StructArray, CellArray, StringArray)) \
                or is_table(v):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if not allow_nan and not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def vec(name, v, what="ورودی"):
        a = arr(name, v, what)
        if min(a.shape) != 1:
            err(name, f"{what} بردار باشد")
        return a.ravel()

    def scalar(name, v, what="ورودی"):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def parse_nv(name, rest, allowed):
        if len(rest) % 2:
            err(name, "گزینه‌های نام-مقدار جفت باشند")
        out = {}
        for i in range(0, len(rest), 2):
            key = text_arg(name, rest[i], "نام گزینه")
            match = [k for k in allowed
                     if k.lower() == key.lower()]
            if not match:
                err(name, f"گزینهٔ «{key}» مستند نیست")
            out[match[0]] = rest[i + 1]
        return out

    def text_list(name, v, what="فهرست"):
        """Cell/string/text value -> flat list of strings."""
        if isinstance(v, CellArray):
            return [text_arg(name, c, what)
                    for row in v.data for c in row]
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        if is_text(v):
            return [text_arg(name, v, what)]
        err(name, f"{what} سلول یا رشته باشد")

    def col_values(v):
        """Table column -> flat python list (floats or text)."""
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for c in row:
                    t = c if isinstance(c, str) else text_of(c)
                    if t is not None:
                        out.append(str(t))
                    else:
                        a = as_array(c)
                        out.append(float(np.asarray(
                            a, dtype=float).ravel()[0]))
            return out
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        a = np.asarray(v, dtype=float)
        return [float(x) for x in a.ravel()]

    def struct_rebuild(obj, extra=(), replace=None):
        """Copy scalar struct, append/replace fields."""
        fields = list(obj.fields)
        row = dict(obj.data[0][0])
        for k, v in extra:
            if k not in fields:
                fields.append(k)
            row[k] = v
        for k, v in (replace or {}).items():
            if k not in fields:
                fields.append(k)
            row[k] = v
        return StructArray(fields, [[row]])

    def type_of(v):
        if isinstance(v, StructArray) and v.size == 1 \
                and "Type594" in v.fields:
            t = v.data[0][0].get("Type594")
            t = t if isinstance(t, str) else text_of(t)
            if t:
                return str(t)
        return None

    RISK_TYPES = (
        "creditDefaultCopula", "creditMigrationCopula",
        "varbacktest", "esbacktest", "esbacktestbysim",
        "esbacktestbyde", "developmentTriangle", "chainLadder",
        "expectedClaims", "bornhuetterFerguson", "capeCod")
    BACKTEST_TYPES = ("varbacktest", "esbacktest",
                      "esbacktestbysim", "esbacktestbyde")
    COPULA_TYPES = ("creditDefaultCopula",
                    "creditMigrationCopula")

    def pdobj_of(v):
        """(dist, params dict) for Normal/tLocationScale pdobj."""
        if not isinstance(v, StructArray) or v.size != 1 \
                or "DistributionName" not in v.fields:
            return None
        d = v.data[0][0]
        dist = d["DistributionName"]
        dist = dist if isinstance(dist, str) \
            else text_of(dist)
        if dist is None:
            return None
        dist = str(dist).strip()
        params = {}
        if "Params" in d and isinstance(d["Params"],
                                        StructArray):
            pd_ = d["Params"].data[0][0]
            for k in ("mu", "sigma", "nu"):
                if k in pd_:
                    params[k] = float(np.asarray(
                        pd_[k], dtype=float).ravel()[0])
        for k in ("mu", "sigma", "nu"):
            if k in d:
                params[k] = float(np.asarray(
                    d[k], dtype=float).ravel()[0])
        return dist, params

    def class_of(v):
        t = type_of(v)
        if t in RISK_TYPES:
            return t
        p = pdobj_of(v)
        if p is not None:
            if p[0].lower() == "normal":
                return "NormalDistribution"
            if p[0].lower() == "tlocationscale":
                return "tLocationScaleDistribution"
        return None

    def props_of(v):
        cls = class_of(v)
        if cls is None:
            return None
        return [f for f in v.fields if f != "Type594"]

    METHODS = {
        "creditDefaultCopula": [
            "confidenceBands", "getScenarios",
            "portfolioRisk", "riskContribution", "simulate"],
        "creditMigrationCopula": [
            "confidenceBands", "getScenarios",
            "portfolioRisk", "riskContribution", "simulate"],
        "varbacktest": ["summary"],
        "esbacktest": ["summary"],
        "esbacktestbysim": ["runtests", "summary",
                            "unconditional"],
        "esbacktestbyde": ["summary"],
        "developmentTriangle": [
            "cdfSummary", "fullTriangle", "linkRatioAverages",
            "linkRatios"],
        "chainLadder": ["ibnr", "ultimateClaims",
                        "unpaidClaims"],
        "expectedClaims": ["ibnr", "ultimateClaims",
                           "unpaidClaims"],
        "bornhuetterFerguson": ["ibnr", "ultimateClaims",
                                "unpaidClaims"],
        "capeCod": ["ibnr", "ultimateClaims", "unpaidClaims"],
    }

    # ---------- D1: object protocol ----------
    def b_class(it, a):
        if a:
            cls = class_of(a[0])
            if cls:
                return cls
        return call_orig("class", it, a, nout(it))

    def b_isa(it, a):
        if len(a) >= 2:
            cls = class_of(a[0])
            if cls:
                want = text_of(a[1])
                if want is not None:
                    return np.array([[1.0 if want == cls
                                      else 0.0]])
        return call_orig("isa", it, a, nout(it))

    def b_isobject(it, a):
        if a and class_of(a[0]):
            return np.array([[1.0]])
        return call_orig("isobject", it, a, nout(it))

    def _names_cell(names):
        return CellArray([[n] for n in names])

    def b_properties(it, a):
        if a:
            props = props_of(a[0])
            if props is not None:
                return _names_cell(props)
        return call_orig("properties", it, a, nout(it))

    def b_fieldnames(it, a):
        if a:
            props = props_of(a[0])
            if props is not None:
                return _names_cell(props)
        return call_orig("fieldnames", it, a, nout(it))

    def b_isprop(it, a):
        if len(a) >= 2:
            props = props_of(a[0])
            if props is not None:
                want = text_of(a[1])
                if want is not None:
                    return np.array([[1.0 if want in props
                                      else 0.0]])
        return call_orig("isprop", it, a, nout(it))

    def b_methods(it, a):
        if a:
            cls = class_of(a[0])
            if cls in METHODS:
                return _names_cell(METHODS[cls])
            if cls in ("NormalDistribution",
                       "tLocationScaleDistribution"):
                return _names_cell([])
            t = a[0] if isinstance(a[0], str) \
                else text_of(a[0])
            if t in METHODS:
                return _names_cell(METHODS[t])
        return call_orig("methods", it, a, nout(it))

    def _describe(v):
        if isinstance(v, str):
            return f'"{v}"'
        if is_table(v):
            return (f"[{len(col_values(v.cols[0]))}x"
                    f"{len(v.names)} table]")
        if isinstance(v, CellArray):
            r, c = v.shape
            return f"{{{r}x{c} cell}}"
        if isinstance(v, StringArray):
            r, c = v.shape
            return f"[{r}x{c} string]"
        if isinstance(v, StructArray):
            return "[1x1 struct]"
        a = np.asarray(v, dtype=float)
        if a.size == 1:
            return repr(float(a.ravel()[0]))
        if a.size == 0:
            return "[]"
        return f"[{a.shape[0]}x{a.shape[1]} double]"

    def b_disp(it, a):
        if a:
            cls = class_of(a[0])
            if cls:
                d = a[0].data[0][0]
                lines = [f"{cls} with properties:"]
                for k in props_of(a[0]):
                    lines.append(f"{k:>24}: "
                                 f"{_describe(d[k])}")
                print("\n".join(lines))
                return np.empty((0, 0))
        return call_orig("disp", it, a, nout(it))

    def b_length(it, a):
        if a and class_of(a[0]):
            return np.array([[1.0]])
        return call_orig("length", it, a, nout(it))

    def b_size(it, a):
        if a and class_of(a[0]):
            if len(a) >= 2:
                return np.array([[1.0]])
            return multi_out(it, [np.array([[1.0, 1.0]]),
                                  np.array([[1.0]]),
                                  np.array([[1.0]])])
        return call_orig("size", it, a, nout(it))

    def b_isempty(it, a):
        if a and class_of(a[0]):
            return np.array([[0.0]])
        return call_orig("isempty", it, a, nout(it))

    def b_get(it, a):
        if a and class_of(a[0]):
            props = props_of(a[0])
            d = a[0].data[0][0]
            if len(a) == 1:
                row = {k: d[k] for k in props}
                return StructArray(props, [[row]])
            want = text_of(a[1])
            if want is None or want not in props:
                err("get", f"ویژگی ناشناخته: {want}")
            return d[want]
        return call_orig("get", it, a, nout(it))

    # assignment hook: settable documented properties only
    def _cdf_fields(selected, tail, n):
        cdf_all = np.array([
            tail * float(np.prod(selected[j:]))
            if j < n - 1 else tail for j in range(n)])
        cdf_age = np.empty(n)
        for i in range(n):
            age = n - 1 - i
            cdf_age[i] = tail * float(np.prod(selected[age:])) \
                if age < len(selected) else tail
        return cdf_all.reshape(1, -1), cdf_age.reshape(-1, 1)

    def risk_set(obj, field, val):
        cls = class_of(obj)
        d = obj.data[0][0]
        if field == "VaRLevel" and cls in COPULA_TYPES:
            x = scalar(cls, val, "VaRLevel")
            if not 0.0 < x < 1.0:
                err(cls, "VaRLevel در (0,1) باشد")
            return struct_rebuild(
                obj, replace={"VaRLevel": np.array([[x]])})
        if field == "UseParallel" and cls in COPULA_TYPES:
            if is_text(val):
                t = text_arg(cls, val, "UseParallel").lower()
                if t not in ("on", "off"):
                    err(cls, "UseParallel برابر 'on' یا "
                             "'off' باشد")
            else:
                t = "on" if scalar(cls, val,
                                    "UseParallel") else "off"
            return struct_rebuild(obj, replace={
                "UseParallel": t})
        if field in ("PortfolioID",) and cls in BACKTEST_TYPES:
            return struct_rebuild(obj, replace={
                "PortfolioID": text_arg(cls, val, field)})
        if field == "VaRID" and cls in BACKTEST_TYPES:
            ids = text_list(cls, val, "VaRID")
            return struct_rebuild(obj, replace={
                "VaRID": CellArray([ids])})
        if cls == "developmentTriangle" and field in (
                "SelectedLinkRatio", "TailFactor",
                "Description"):
            claims = np.asarray(d["Claims"], dtype=float)
            n = claims.shape[0]
            selected = np.asarray(
                d["SelectedLinkRatio"], dtype=float).ravel()
            tail = float(np.asarray(
                d["TailFactor"], dtype=float).ravel()[0])
            replace = {}
            if field == "SelectedLinkRatio":
                selected = vec(cls, val, field)
                if selected.size != n - 1:
                    err(cls, "SelectedLinkRatio به طول N-1 "
                             "باشد")
                replace[field] = selected.reshape(1, -1)
            elif field == "TailFactor":
                tail = scalar(cls, val, field)
                replace[field] = np.array([[tail]])
            else:
                replace[field] = text_arg(cls, val, field)
                return struct_rebuild(obj, replace=replace)
            cdf_all, cdf_age = _cdf_fields(selected, tail, n)
            replace["CumulativeDevelopmentFactors"] = cdf_all
            replace["CDFAtAge"] = cdf_age
            return struct_rebuild(obj, replace=replace)
        if field not in props_of(obj):
            err(cls, f"ویژگی ناشناخته: {field}")
        err(cls, f"ویژگی {field} فقط‌خواندنی است")

    def pdobj_set(obj, field, val):
        dist, params = pdobj_of(obj)
        allowed = ("mu", "sigma", "nu") \
            if dist.lower() == "tlocationscale" \
            else ("mu", "sigma")
        if field not in allowed:
            err(dist, f"ویژگی {field} فقط‌خواندنی یا "
                      "ناشناخته است")
        x = scalar(dist, val, field)
        if field in ("sigma", "nu") and x <= 0:
            err(dist, f"{field} مثبت باشد")
        params[field] = x
        return _pdobj_struct(dist, params)

    def _pdobj_struct(dist, params):
        if dist.lower() == "normal":
            mu = params.get("mu", 0.0)
            sigma = params.get("sigma", 1.0)
            names = ["mu", "sigma"]
            vals = [mu, sigma]
            mean, var = mu, sigma * sigma
            extra = [("mu", np.array([[mu]])),
                     ("sigma", np.array([[sigma]]))]
            dname = "Normal"
        else:
            mu = params.get("mu", 0.0)
            sigma = params.get("sigma", 1.0)
            nu = params.get("nu", 5.0)
            names = ["mu", "sigma", "nu"]
            vals = [mu, sigma, nu]
            mean = mu if nu > 1 else math.nan
            var = sigma * sigma * nu / (nu - 2.0) \
                if nu > 2 else math.inf
            extra = [("mu", np.array([[mu]])),
                     ("sigma", np.array([[sigma]])),
                     ("nu", np.array([[nu]]))]
            dname = "tLocationScale"
        prow = {k: np.array([[v]])
                for k, v in zip(names, vals)}
        fields = (["DistributionName"] +
                  [k for k, _ in extra] +
                  ["ParameterNames", "ParameterValues",
                   "Params", "NumParameters", "IsTruncated",
                   "Mean", "Variance"])
        row = {"DistributionName": dname,
               "ParameterNames": CellArray([names]),
               "ParameterValues": np.array([vals],
                                           dtype=float),
               "Params": StructArray(names, [[prow]]),
               "NumParameters": np.array(
                   [[float(len(names))]]),
               "IsTruncated": np.array([[0.0]]),
               "Mean": np.array([[mean]]),
               "Variance": np.array([[var]])}
        row.update(dict(extra))
        return StructArray(fields, [[row]])

    _prev_assign = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)

    def assign_hook(value, field, val):
        if isinstance(value, StructArray) and value.size == 1:
            if class_of(value) in RISK_TYPES:
                return risk_set(value, field, val)
            if class_of(value) in (
                    "NormalDistribution",
                    "tLocationScaleDistribution"):
                return pdobj_set(value, field, val)
        if _prev_assign is not None:
            return _prev_assign(value, field, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def b_set(it, a):
        if a and class_of(a[0]):
            if len(a) == 1:
                return _names_cell(props_of(a[0]))
            if len(a) % 2 == 0:
                err("set", "جفت‌های نام و مقدار می‌خواهد")
            out = a[0]
            for i in range(1, len(a), 2):
                want = text_of(a[i])
                if want is None:
                    err("set", "نام ویژگی متن باشد")
                if class_of(out) in RISK_TYPES:
                    out = risk_set(out, want, a[i + 1])
                else:
                    out = pdobj_set(out, want, a[i + 1])
            return out
        return call_orig("set", it, a, nout(it))

    # ---------- D2: makedist + pdobj VaR/ES ----------
    def b_makedist(it, a):
        name = "makedist"
        if not a:
            err(name, "نام توزیع می‌خواهد")
        dist = text_arg(name, a[0], "distname")
        low = dist.lower()
        if low == "normal":
            opts = parse_nv(name, a[1:], ("mu", "sigma"))
            params = {k: scalar(name, v, k)
                      for k, v in opts.items()}
            if params.get("sigma", 1.0) <= 0:
                err(name, "sigma مثبت باشد")
            return _pdobj_struct("Normal", params)
        if low == "tlocationscale":
            opts = parse_nv(name, a[1:], ("mu", "sigma", "nu"))
            params = {k: scalar(name, v, k)
                      for k, v in opts.items()}
            if params.get("sigma", 1.0) <= 0:
                err(name, "sigma مثبت باشد")
            if params.get("nu", 5.0) <= 0:
                err(name, "nu مثبت باشد")
            return _pdobj_struct("tLocationScale", params)
        err(name, f"توزیع «{dist}» در این گام ساخته نمی‌شود؛ "
                  "Normal و tLocationScale هست (باقی‌ماندهٔ D2)")

    def _var_es_pdobj(name, it, a):
        p = pdobj_of(a[0]) if a else None
        if p is None:
            return None
        dist, params = p
        if len(a) < 2:
            err(name, "VaRLevels می‌خواهد")
        if dist.lower() == "normal":
            return call_orig(name, it, [
                "normal", a[1], "Mean", np.array(
                    [[params.get("mu", 0.0)]]),
                "StandardDeviation", np.array(
                    [[params.get("sigma", 1.0)]])] + list(a[2:]),
                nout(it))
        if dist.lower() == "tlocationscale":
            return call_orig(name, it, [
                "t", a[1], "DegreesOfFreedom", np.array(
                    [[params.get("nu", 5.0)]]),
                "Location", np.array(
                    [[params.get("mu", 0.0)]]),
                "Scale", np.array(
                    [[params.get("sigma", 1.0)]])] + list(a[2:]),
                nout(it))
        err(name, f"pdobj توزیع «{dist}» پشتیبانی نمی‌شود "
                  "(باقی‌ماندهٔ D2)")

    def b_value_at_risk(it, a):
        r = _var_es_pdobj("valueAtRisk", it, a)
        return r if r is not None else call_orig(
            "valueAtRisk", it, a, nout(it))

    def b_expected_shortfall(it, a):
        r = _var_es_pdobj("expectedShortfall", it, a)
        return r if r is not None else call_orig(
            "expectedShortfall", it, a, nout(it))

    # ---------- D1/D4: copula enrichment + simulate ----------
    def _enrich_default_copula(obj):
        d = obj.data[0][0]
        ead = np.asarray(d["EAD"], dtype=float).ravel()
        n = ead.size
        portfolio = TableArray(
            ["ID", "EAD", "PD", "LGD", "Weights"],
            [np.arange(1, n + 1).reshape(-1, 1).astype(float),
             ead.reshape(-1, 1),
             np.asarray(d["PD"], dtype=float).reshape(-1, 1),
             np.asarray(d["LGD"], dtype=float).reshape(-1, 1),
             np.asarray(d["Weights"], dtype=float)])
        return struct_rebuild(obj, extra=[
            ("Portfolio", portfolio),
            ("UseParallel", "off")])

    def _enrich_migration_copula(obj, labels):
        d = obj.data[0][0]
        values = np.asarray(d["migrationValues"], dtype=float)
        n, n_ratings = values.shape
        portfolio = TableArray(
            ["ID", "migrationValues", "ratings", "LGD",
             "Weights"],
            [np.arange(1, n + 1).reshape(-1, 1).astype(float),
             values,
             np.asarray(d["ratings"], dtype=float).reshape(
                 -1, 1),
             np.asarray(d["LGD"], dtype=float).reshape(-1, 1),
             np.asarray(d["Weights"], dtype=float)])
        if labels is None:
            default = ["AAA", "AA", "A", "BBB", "BB", "B",
                       "CCC", "D"]
            labels = default[:n_ratings] \
                if n_ratings <= len(default) else \
                [str(i + 1) for i in range(n_ratings)]
        return struct_rebuild(obj, extra=[
            ("Portfolio", portfolio),
            ("RatingLabels", CellArray([[x] for x in labels])),
            ("UseParallel", "off")])

    def b_credit_default_copula(it, a):
        obj = call_orig("creditDefaultCopula", it, a)
        return _enrich_default_copula(obj)

    def _rating_labels_opt(name, rest):
        for i in range(0, len(rest) - 1, 2):
            key = rest[i] if isinstance(rest[i], str) \
                else text_of(rest[i])
            if key and key.lower() == "ratinglabels":
                return text_list(name, rest[i + 1],
                                 "RatingLabels")
        return None

    def b_credit_migration_copula(it, a):
        labels = _rating_labels_opt(
            "creditMigrationCopula", a[5:])
        obj = call_orig("creditMigrationCopula", it, a)
        return _enrich_migration_copula(obj, labels)

    def b_simulate(it, a):
        if not a or type_of(a[0]) not in COPULA_TYPES:
            return call_orig("simulate", it, a, nout(it))
        name = "simulate"
        obj = a[0]
        cls = type_of(obj)
        d = obj.data[0][0]
        if len(a) < 2:
            err(name, "NumScenarios می‌خواهد")
        n_scen = scalar(name, a[1], "NumScenarios")
        if n_scen < 0 or n_scen != int(n_scen):
            err(name, "NumScenarios عدد صحیح نامنفی باشد")
        opts = parse_nv(name, a[2:], (
            "Copula", "DegreesOfFreedom", "BlockSize", "Seed"))
        if "BlockSize" in opts and scalar(
                name, opts["BlockSize"], "BlockSize") <= 0:
            err(name, "BlockSize مثبت باشد")
        if "Seed" in opts:
            seed = scalar(name, opts["Seed"], "Seed")
        elif hasattr(it, "_rng"):
            seed = float(it._rng.integers(0, 2 ** 31 - 1))
        else:
            seed = 0.0
        nv = ["FactorCorrelation", d["FactorCorrelation"],
              "VaRLevel", d["VaRLevel"],
              "NumScenarios", np.array([[float(n_scen)]]),
              "Seed", np.array([[seed]])]
        if "Copula" in opts:
            nv += ["Copula", opts["Copula"]]
        if "DegreesOfFreedom" in opts:
            nv += ["DegreesOfFreedom",
                   opts["DegreesOfFreedom"]]
        if cls == "creditDefaultCopula":
            fresh = call_orig(cls, it, [
                d["EAD"], d["PD"], d["LGD"], d["Weights"]]
                + nv)
            out = _enrich_default_copula(fresh)
        else:
            labels = None
            if "RatingLabels" in d:
                labels = text_list(name, d["RatingLabels"],
                                   "RatingLabels")
                nv += ["RatingLabels", d["RatingLabels"]]
            fresh = call_orig(cls, it, [
                d["migrationValues"], d["ratings"],
                d["TransitionMatrix"], d["LGD"], d["Weights"]]
                + nv)
            out = _enrich_migration_copula(fresh, labels)
        if "UseParallel" in d:
            out = struct_rebuild(out, replace={
                "UseParallel": d["UseParallel"]})
        return out

    def b_get_scenarios(it, a):
        if not a or type_of(a[0]) not in COPULA_TYPES:
            return call_orig("getScenarios", it, a, nout(it))
        name = "getScenarios"
        cls = type_of(a[0])
        d = a[0].data[0][0]
        key = "CounterpartyLosses" \
            if cls == "creditDefaultCopula" \
            else "CounterpartyValues"
        mat = np.asarray(d[key], dtype=float)
        if mat.size == 0:
            err(name, "نخست simulate لازم است")
        if len(a) < 2:
            err(name, "scenarioIndices می‌خواهد")
        idx = vec(name, a[1], "scenarioIndices")
        if np.any(idx != np.round(idx)) or np.any(idx < 1) \
                or np.any(idx > mat.shape[0]):
            err(name, "scenarioIndices در بازهٔ سناریوها باشد")
        return mat[idx.astype(int) - 1, :].T

    def _norm_ppf(p):
        lo, hi = -12.0, 12.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < p:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def _measure(port, level, measure):
        if measure == "EL":
            return float(np.mean(port))
        if measure == "Std":
            return float(np.std(port, ddof=1)) \
                if port.size > 1 else 0.0
        var = float(np.quantile(port, level, method="linear"))
        if measure == "VaR":
            return var
        tail_n = (1.0 - level) * port.size
        ordered = np.sort(port)
        whole = int(math.floor(tail_n))
        frac = tail_n - whole
        total = float(np.sum(ordered[port.size - whole:])) \
            if whole else 0.0
        if frac > 0:
            total += frac * ordered[port.size - whole - 1]
        return total / tail_n if tail_n > 0 else var

    def _measure_se(port, level, measure, estimate):
        k = port.size
        sd = float(np.std(port, ddof=1)) if k > 1 else 0.0
        if measure == "EL":
            return sd / math.sqrt(k)
        if measure == "Std":
            return sd / math.sqrt(2.0 * k)
        if measure == "CVaR":
            var = _measure(port, level, "VaR")
            tail = port[port >= var]
            return float(np.std(tail, ddof=1)
                         / math.sqrt(max(len(tail), 1))) \
                if len(tail) > 1 else 0.0
        # VaR: order-statistic spacing density estimate
        ordered = np.sort(port)
        pos = level * (k - 1)
        w = max(1, int(round(math.sqrt(k))))
        lo = max(0, int(math.floor(pos)) - w)
        hi = min(k - 1, int(math.ceil(pos)) + w)
        span = ordered[hi] - ordered[lo]
        if span <= 0 or hi == lo:
            return 0.0
        dens = (hi - lo) / (k * span)
        return math.sqrt(level * (1.0 - level) / k) / dens

    def b_confidence_bands(it, a):
        if len(a) <= 1:
            return call_orig("confidenceBands", it, a,
                             nout(it))
        name = "confidenceBands"
        if type_of(a[0]) not in COPULA_TYPES:
            err(name, "شیء کوپولا باشد")
        opts = parse_nv(name, a[1:], (
            "RiskMeasure", "ConfidenceIntervalLevel",
            "NumPoints"))
        measure = text_arg(name, opts["RiskMeasure"],
                           "RiskMeasure") \
            if "RiskMeasure" in opts else "CVaR"
        if measure not in ("EL", "Std", "VaR", "CVaR"):
            err(name, "RiskMeasure برابر EL یا Std یا VaR "
                      "یا CVaR باشد")
        cil = scalar(name, opts["ConfidenceIntervalLevel"],
                     "ConfidenceIntervalLevel") \
            if "ConfidenceIntervalLevel" in opts else 0.95
        if not 0.0 < cil < 1.0:
            err(name, "ConfidenceIntervalLevel در (0,1) باشد")
        num_points = int(scalar(name, opts["NumPoints"],
                                "NumPoints")) \
            if "NumPoints" in opts else 10
        if num_points <= 1:
            err(name, "NumPoints بزرگ‌تر از ۱ باشد")
        d = a[0].data[0][0]
        port = np.asarray(d["PortfolioLosses"],
                          dtype=float).ravel()
        if port.size == 0:
            err(name, "نخست simulate لازم است")
        level = float(np.asarray(d["VaRLevel"],
                                 dtype=float).ravel()[0])
        ks = np.unique(np.maximum(
            2, np.round(np.linspace(port.size / num_points,
                                    port.size,
                                    num_points)).astype(int)))
        z = _norm_ppf(0.5 * (1.0 + cil))
        est, lower, upper = [], [], []
        for k in ks:
            sub = port[:k]
            e = _measure(sub, level, measure)
            se = _measure_se(sub, level, measure, e)
            est.append(e)
            lower.append(e - z * se)
            upper.append(e + z * se)
        return TableArray(
            ["NumScenarios", "Lower", measure, "Upper"],
            [ks.reshape(-1, 1).astype(float),
             np.array(lower).reshape(-1, 1),
             np.array(est).reshape(-1, 1),
             np.array(upper).reshape(-1, 1)])

    # ---------- D3: transprob table/cell input ----------
    DEFAULT_LABELS = ["AAA", "AA", "A", "BBB", "BB", "B",
                      "CCC", "D"]

    def _datenum_text(name, t):
        t = str(t).strip()
        for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%b-%y",
                    "%d/%m/%Y", "%m/%d/%Y"):
            try:
                dt = datetime.strptime(t, fmt)
                break
            except ValueError:
                continue
        else:
            err(name, f"تاریخ «{t}» معتبر نیست")
        return float(dt.toordinal() - date(1, 1, 1)
                     .toordinal() + 367)

    def _labels_from_rest(name, rest):
        labels = list(DEFAULT_LABELS)
        for i in range(0, len(rest) - 1, 2):
            key = rest[i] if isinstance(rest[i], str) \
                else text_of(rest[i])
            if key and key.lower() == "labels":
                labels = text_list(name, rest[i + 1], "labels")
        return labels

    def _trans_rows(name, data):
        """(ids, dates, ratings) raw lists or None if numeric."""
        if is_table(data):
            names = [str(x) for x in data.names]
            if len(names) < 3:
                err(name, "جدول data دست‌کم سه ستون "
                          "ID/Date/Rating می‌خواهد")
            idx = []
            for want in ("ID", "Date", "Rating"):
                hit = [i for i, x in enumerate(names)
                       if x.lower() == want.lower()]
                idx.append(hit[0] if hit else len(idx))
            return tuple(col_values(data.cols[i]) for i in idx)
        if isinstance(data, CellArray):
            rows = data.data
            if not rows or len(rows[0]) != 3:
                err(name, "data سلولی Nx3 [ID Date Rating] "
                          "باشد")
            cols = [[], [], []]
            for row in rows:
                for j, c in enumerate(row):
                    t = c if isinstance(c, str) else text_of(c)
                    if t is not None:
                        cols[j].append(str(t))
                    else:
                        cols[j].append(float(np.asarray(
                            as_array(c), dtype=float)
                            .ravel()[0]))
            return tuple(cols)
        return None

    def _trans_matrix(name, data, labels):
        rows = _trans_rows(name, data)
        if rows is None:
            return None
        ids_raw, dates_raw, ratings_raw = rows
        if not ids_raw or not (len(ids_raw) == len(dates_raw)
                               == len(ratings_raw)):
            err(name, "ستون‌های data هم‌طول و ناتهی باشند")
        id_map = {}
        ids = []
        for v in ids_raw:
            key = v if isinstance(v, str) else float(v)
            if key not in id_map:
                id_map[key] = len(id_map) + 1
            ids.append(float(id_map[key]))
        dates = []
        for v in dates_raw:
            dates.append(_datenum_text(name, v)
                         if isinstance(v, str) else float(v))
        ratings = []
        upper = [x.upper() for x in labels]
        for v in ratings_raw:
            if isinstance(v, str):
                t = v.strip()
                if t in labels:
                    ratings.append(float(labels.index(t) + 1))
                elif t.upper() in upper:
                    ratings.append(
                        float(upper.index(t.upper()) + 1))
                else:
                    err(name, f"رتبهٔ «{t}» در labels نیست")
            else:
                ratings.append(float(v))
        return np.column_stack([ids, dates, ratings])

    def _trans_forward(name, it, a, nout_req):
        rest = list(a[1:])
        # named remainders instead of silent ignoring
        for i in range(0, len(rest) - 1, 2):
            key = rest[i] if isinstance(rest[i], str) \
                else text_of(rest[i])
            if key and key.lower() in ("startdate", "enddate"):
                err(name, f"گزینهٔ {key} پشتیبانی نمی‌شود "
                          "(باقی‌ماندهٔ D3)")
            if key and key.lower() == "snapsperyear":
                snaps = scalar(name, rest[i + 1],
                               "snapsPerYear")
                if snaps != 1.0:
                    err(name, "snapsPerYear نابرابر ۱ "
                              "پشتیبانی نمی‌شود "
                              "(باقی‌ماندهٔ D3)")
            if key and key.lower() == "labels":
                rest[i + 1] = CellArray(
                    [[x] for x in text_list(
                        name, rest[i + 1], "labels")])
        labels = _labels_from_rest(name, rest)
        mat = _trans_matrix(name, a[0], labels)
        if mat is None:
            return call_orig(name, it, [a[0]] + rest, nout_req)
        return call_orig(name, it, [mat] + rest, nout_req)

    def b_transprob(it, a):
        return _trans_forward("transprob", it, a, nout(it))

    def b_transprobprep(it, a):
        return _trans_forward("transprobprep", it, a, nout(it))

    # ---------- D6: developmentTriangle table input ----------
    def b_development_triangle(it, a):
        name = "developmentTriangle"
        if not a:
            err(name, "data می‌خواهد")
        opts = parse_nv(name, a[1:], (
            "Origin", "Development", "Claims",
            "SelectedLinkRatio", "TailFactor", "Description"))
        forward = []
        for k in ("SelectedLinkRatio", "TailFactor"):
            if k in opts:
                forward += [k, opts[k]]
        description = text_arg(name, opts["Description"],
                               "Description") \
            if "Description" in opts else ""
        if is_table(a[0]):
            names = [str(x) for x in a[0].names]
            if len(names) < 3:
                err(name, "جدول data دست‌کم سه ستون می‌خواهد")

            def pick(key, pos):
                if key in opts:
                    want = text_arg(name, opts[key], key)
                    hit = [i for i, x in enumerate(names)
                           if x.lower() == want.lower()]
                    if not hit:
                        err(name, f"ستون «{want}» در جدول نیست")
                    return hit[0]
                return pos

            oi, di, ci = pick("Origin", 0), \
                pick("Development", 1), pick("Claims", 2)
            origins_raw = col_values(a[0].cols[oi])
            devs_raw = col_values(a[0].cols[di])
            claims_raw = col_values(a[0].cols[ci])
            if not origins_raw or not (
                    len(origins_raw) == len(devs_raw)
                    == len(claims_raw)):
                err(name, "ستون‌های جدول هم‌طول و ناتهی باشند")

            def uniq(vals):
                out = []
                for v in vals:
                    if v not in out:
                        out.append(v)
                if all(isinstance(v, float) for v in out):
                    out.sort()
                return out

            origins, devs = uniq(origins_raw), uniq(devs_raw)
            if len(origins) != len(devs):
                err(name, "شمار دوره‌های Origin و Development "
                          "برابر باشد")
            n = len(origins)
            claims = np.full((n, n), np.nan)
            for o, dv, c in zip(origins_raw, devs_raw,
                                claims_raw):
                if isinstance(c, str):
                    err(name, "Claims عددی باشد")
                i, j = origins.index(o), devs.index(dv)
                if np.isfinite(claims[i, j]):
                    err(name, "سلول تکراری در مثلث توسعه")
                claims[i, j] = float(c)
            obj = call_orig(name, it, [claims] + forward)
            return struct_rebuild(obj, extra=[
                ("Origin", CellArray([[o] for o in origins])),
                ("Development",
                 CellArray([[x] for x in devs])),
                ("Description", description)])
        obj = call_orig(name, it, [a[0]] + forward)
        n = np.asarray(obj.data[0][0]["Claims"],
                       dtype=float).shape[0]
        return struct_rebuild(obj, extra=[
            ("Origin", CellArray(
                [[float(i + 1)] for i in range(n)])),
            ("Development", CellArray(
                [[float(i + 1)] for i in range(n)])),
            ("Description", description)])

    # ---------- D5: CDS payment-date adjustment ----------
    def _weekday(d):
        # MATLAB weekday: 1=Sunday .. 7=Saturday
        return int((int(d) + 5) % 7) + 1

    def _adjust_date(d, convention):
        d = int(math.floor(d + 0.5))
        if convention == "actual":
            return float(d)

        def follow(x):
            while _weekday(x) in (1, 7):
                x += 1
            return x

        def previous(x):
            while _weekday(x) in (1, 7):
                x -= 1
            return x

        def month(x):
            return date.fromordinal(x - 366).month \
                if x > 366 else None

        if convention == "follow":
            return float(follow(d))
        if convention == "previous":
            return float(previous(d))
        if convention == "modifiedfollow":
            f = follow(d)
            return float(previous(d)
                         if month(f) != month(d) else f)
        p = previous(d)
        return float(follow(d) if month(p) != month(d) else p)

    def _cds_dates(name, it, a):
        convention = "actual"
        for i in range(4, len(a) - 1, 2):
            key = a[i] if isinstance(a[i], str) \
                else text_of(a[i])
            if key and key.lower() in (
                    "businessdayconvention",
                    "busdayconvention"):
                convention = text_arg(
                    name, a[i + 1],
                    "BusinessDayConvention").lower()
        if convention not in ("actual", "follow", "previous",
                              "modifiedfollow",
                              "modifiedprevious"):
            err(name, "BusinessDayConvention مستند نیست")
        out = call_orig(name, it, a, 3)
        vals, dates, times = out[0], out[1], out[2]
        dates = np.asarray(dates, dtype=float).copy()
        for idx in np.ndindex(dates.shape):
            if np.isfinite(dates[idx]):
                dates[idx] = _adjust_date(dates[idx],
                                          convention)
        return multi_out(it, [vals, dates, times])

    def b_cdsrpv01(it, a):
        return _cds_dates("cdsrpv01", it, a)

    def b_cdsspread(it, a):
        return _cds_dates("cdsspread", it, a)

    # ---------- D7: portfolioECL scenarios/tables ----------
    def _ecl_finish(it, pd3, lgd3, ead3, probs, rates):
        # pd3/lgd3/ead3: loans x scenarios x periods
        n, _s, periods = pd3.shape
        if np.any(pd3 < 0) or np.any(pd3 > 1):
            err("portfolioECL", "MarginalPD در [0,1] باشد")
        if np.any(lgd3 < 0) or np.any(lgd3 > 1):
            err("portfolioECL", "LGD در [0,1] باشد")
        disc = (1.0 + rates[:, None]) ** (
            -np.arange(1, periods + 1)[None, :])
        ecl = np.sum(pd3 * lgd3 * ead3
                     * probs[None, :, None], axis=1) * disc
        return multi_out(it, [
            np.array([[float(np.sum(ecl))]]),
            np.sum(ecl, axis=1).reshape(-1, 1),
            np.sum(ecl, axis=0).reshape(1, -1)])

    def _ecl_broadcast(name, v, shape):
        m = arr(name, v, "LGD/EAD")
        if m.size == 1:
            return np.full(shape, m.ravel()[0])
        if m.shape == shape:
            return m
        if m.shape == (shape[0], 1):
            return np.broadcast_to(m, shape).copy()
        if m.shape == (1, shape[1]):
            return np.broadcast_to(m, shape).copy()
        err(name, "LGD و EAD با MarginalPD سازگار باشند")

    def _ecl_table_cube(name, table, ids, periods_of,
                        n_scen, what):
        """Table (ID + data cols) -> loans x scen x periods."""
        names = [str(x) for x in table.names]
        if len(names) < 2:
            err(name, f"جدول {what} ستون ID و داده می‌خواهد")
        row_ids = col_values(table.cols[0])
        data_cols = [col_values(c) for c in table.cols[1:]]
        n_periods = max(periods_of.values())
        cube = np.zeros((len(ids), n_scen, n_periods))
        if len(data_cols) not in (1, n_scen):
            err(name, f"ستون‌های {what} یک یا هم‌شمار "
                      "سناریوها باشد")
        # scalar-per-ID form: one row per ID
        if len(row_ids) == len(ids) and len(
                set(map(str, row_ids))) == len(ids) and \
                max(periods_of.values()) > 1 and \
                len(row_ids) != sum(periods_of.values()):
            for r, rid in enumerate(row_ids):
                i = ids.index(rid)
                for s in range(n_scen):
                    v = data_cols[s if len(data_cols) > 1
                                  else 0][r]
                    if isinstance(v, str):
                        err(name, f"{what} عددی باشد")
                    cube[i, s, :] = float(v)
            return cube
        seen = {}
        for r, rid in enumerate(row_ids):
            if rid not in ids:
                err(name, f"ID جدول {what} با MarginalPD "
                          "نمی‌خواند")
            i = ids.index(rid)
            p = seen.get(rid, 0)
            seen[rid] = p + 1
            if p >= n_periods:
                err(name, f"سطرهای {what} بیش از دوره‌هاست")
            for s in range(n_scen):
                v = data_cols[s if len(data_cols) > 1 else 0][r]
                if isinstance(v, str):
                    err(name, f"{what} عددی باشد")
                cube[i, s, p] = float(v)
        return cube

    def b_portfolio_ecl(it, a):
        name = "portfolioECL"
        if len(a) < 3:
            err(name, "MarginalPD و LGD و EAD می‌خواهد")
        opts = parse_nv(name, a[3:], (
            "InterestRate", "ScenarioNames",
            "ScenarioProbabilities"))
        table_form = any(is_table(v) for v in a[:3])
        if "ScenarioProbabilities" not in opts \
                and not table_form:
            return call_orig(name, it, a, nout(it))
        if table_form:
            if not is_table(a[0]):
                err(name, "MarginalPD جدولی باشد")
            pd_names = [str(x) for x in a[0].names]
            if len(pd_names) < 2:
                err(name, "جدول MarginalPD ستون ID و سناریو "
                          "می‌خواهد")
            scen_names = pd_names[1:]
            n_scen = len(scen_names)
            if "ScenarioNames" in opts:
                want = text_list(name, opts["ScenarioNames"],
                                 "ScenarioNames")
                if want != scen_names:
                    err(name, "ScenarioNames با ستون‌های "
                              "MarginalPD نمی‌خواند")
            probs = vec(name, opts["ScenarioProbabilities"],
                        "ScenarioProbabilities") \
                if "ScenarioProbabilities" in opts \
                else np.ones(n_scen)
            row_ids = col_values(a[0].cols[0])
            ids = []
            periods_of = {}
            for rid in row_ids:
                if rid not in ids:
                    ids.append(rid)
                periods_of[rid] = periods_of.get(rid, 0) + 1
            pd3 = _ecl_table_cube(name, a[0], ids, periods_of,
                                  n_scen, "MarginalPD")
            cubes = []
            for v, what in ((a[1], "LGD"), (a[2], "EAD")):
                if is_table(v):
                    cubes.append(_ecl_table_cube(
                        name, v, ids, periods_of, n_scen, what))
                else:
                    m = _ecl_broadcast(
                        name, v,
                        (len(ids), n_scen
                         * pd3.shape[2]))
                    cubes.append(m.reshape(
                        len(ids), n_scen, pd3.shape[2]))
            rate_v = opts.get("InterestRate")
            if rate_v is not None and is_table(rate_v):
                r_ids = col_values(rate_v.cols[0])
                r_vals = col_values(rate_v.cols[1])
                rates = np.zeros(len(ids))
                for rid, rv in zip(r_ids, r_vals):
                    if rid not in ids or isinstance(rv, str):
                        err(name, "جدول InterestRate با IDها "
                                  "نمی‌خواند")
                    rates[ids.index(rid)] = float(rv)
            elif rate_v is not None:
                rv = vec(name, rate_v, "InterestRate")
                rates = np.broadcast_to(
                    rv, (len(ids),)).astype(float) \
                    if rv.size in (1, len(ids)) else err(
                        name, "InterestRate هم‌اندازه باشد")
            else:
                rates = np.zeros(len(ids))
        else:
            probs = vec(name, opts["ScenarioProbabilities"],
                        "ScenarioProbabilities")
            n_scen = probs.size
            if "ScenarioNames" in opts and len(text_list(
                    name, opts["ScenarioNames"],
                    "ScenarioNames")) != n_scen:
                err(name, "ScenarioNames هم‌شمار سناریوها باشد")
            pd = arr(name, a[0], "MarginalPD")
            if pd.shape[1] % n_scen:
                err(name, "ستون‌های MarginalPD بر شمار "
                          "سناریوها بخش‌پذیر باشد (بلوک‌های "
                          "سناریویی)")
            periods = pd.shape[1] // n_scen
            pd3 = pd.reshape(pd.shape[0], n_scen, periods)
            cubes = [_ecl_broadcast(name, v, pd.shape).reshape(
                pd.shape[0], n_scen, periods)
                for v in a[1:3]]
            rate_v = opts.get("InterestRate")
            if rate_v is not None:
                rv = vec(name, rate_v, "InterestRate")
                if rv.size not in (1, pd.shape[0]):
                    err(name, "InterestRate هم‌اندازه باشد")
                rates = np.broadcast_to(
                    rv, (pd.shape[0],)).astype(float)
            else:
                rates = np.zeros(pd.shape[0])
        if np.any(probs < 0) or abs(np.sum(probs) - 1.0) > 1e-9:
            err(name, "ScenarioProbabilities نامنفی با جمع "
                      "یک باشد")
        if np.any(rates <= -1.0):
            err(name, "InterestRate بزرگ‌تر از ‎-1 باشد")
        return _ecl_finish(it, pd3, cubes[0], cubes[1],
                           probs, rates)

    # ---------- D8: backtest enrichment/summary/tests ----------
    def _backtest_enrich(obj, rest):
        d = obj.data[0][0]
        port = np.asarray(d["PortfolioData"],
                          dtype=float).ravel()
        var_data = np.asarray(d["VaRData"], dtype=float)
        n_cols = var_data.shape[1]
        extra = []
        if "PortfolioID" not in d:
            extra.append(("PortfolioID", "Portfolio"))
        var_id = None
        num_scen = None
        seed = None
        for i in range(0, len(rest) - 1, 2):
            key = rest[i] if isinstance(rest[i], str) \
                else text_of(rest[i])
            if not key:
                continue
            if key.lower() == "varid":
                var_id = text_list("varbacktest", rest[i + 1],
                                   "VaRID")
            elif key.lower() == "numscenarios":
                num_scen = scalar("esbacktestbysim",
                                  rest[i + 1], "NumScenarios")
            elif key.lower() == "seed":
                seed = scalar("esbacktestbysim", rest[i + 1],
                              "Seed")
        if var_id is None:
            var_id = [""] * n_cols
        if len(var_id) == 1 and n_cols > 1:
            var_id = var_id * n_cols
        extra.append(("VaRID", CellArray([var_id])))
        extra.append(("Time", np.arange(
            1, port.size + 1).reshape(-1, 1).astype(float)))
        if num_scen is not None:
            extra.append(("NumScenarios",
                          np.array([[num_scen]])))
        if seed is not None:
            extra.append(("Seed", np.array([[seed]])))
        return struct_rebuild(obj, extra=extra)

    def _mk_backtest(name, n_positional):
        def fn(it, a):
            obj = call_orig(name, it, a)
            return _backtest_enrich(obj, a[n_positional:])
        return fn

    def _backtest_parts(obj):
        d = obj.data[0][0]
        port = np.asarray(d["PortfolioData"],
                          dtype=float).ravel()
        var_data = np.asarray(d["VaRData"], dtype=float)
        levels = np.asarray(d["VaRLevel"],
                            dtype=float).ravel()
        pid = d.get("PortfolioID", "Portfolio")
        pid = pid if isinstance(pid, str) else text_of(pid)
        var_id = [""] * var_data.shape[1]
        if "VaRID" in d:
            try:
                var_id = text_list("summary", d["VaRID"],
                                   "VaRID")
            except Exception:
                var_id = [""] * var_data.shape[1]
        if len(var_id) < var_data.shape[1]:
            var_id += [""] * (var_data.shape[1] - len(var_id))
        return d, port, var_data, levels, str(pid), var_id

    def b_summary(it, a):
        if not a or type_of(a[0]) not in BACKTEST_TYPES:
            return call_orig("summary", it, a, nout(it))
        cls = type_of(a[0])
        d, port, var_data, levels, pid, var_id = \
            _backtest_parts(a[0])
        n = port.size
        n_cols = var_data.shape[1]
        failures = np.sum(port[:, None] < -var_data, axis=0)
        expected = n * (1.0 - levels)
        observed = 1.0 - failures / n
        ratio = failures / np.maximum(expected, 1e-300)
        pid_col = CellArray([[pid]] * n_cols)
        varid_col = CellArray([[x] for x in var_id[:n_cols]])
        if cls == "varbacktest":
            first = []
            for j in range(n_cols):
                hit = np.where(port < -var_data[:, j])[0]
                first.append(float(hit[0] + 1)
                             if hit.size else math.nan)
            return TableArray(
                ["PortfolioID", "VaRID", "VaRLevel",
                 "ObservedLevel", "Observations", "Failures",
                 "Expected", "Ratio", "FirstFailure",
                 "Missing"],
                [pid_col, varid_col,
                 levels.reshape(-1, 1),
                 observed.reshape(-1, 1),
                 np.full((n_cols, 1), float(n)),
                 failures.reshape(-1, 1).astype(float),
                 expected.reshape(-1, 1),
                 ratio.reshape(-1, 1),
                 np.array(first).reshape(-1, 1),
                 np.zeros((n_cols, 1))])
        es_data = np.asarray(d["ESData"], dtype=float)
        exp_sev, obs_sev = [], []
        for j in range(n_cols):
            mask = port < -var_data[:, j]
            if np.any(mask) and np.all(var_data[mask, j] != 0):
                exp_sev.append(float(np.mean(
                    es_data[mask, j] / var_data[mask, j])))
                obs_sev.append(float(np.mean(
                    -port[mask] / var_data[mask, j])))
            else:
                exp_sev.append(math.nan)
                obs_sev.append(math.nan)
        return TableArray(
            ["PortfolioID", "VaRID", "VaRLevel",
             "ObservedLevel", "ExpectedSeverity",
             "ObservedSeverity", "Observations", "Failures",
             "Expected", "Ratio", "Missing"],
            [pid_col, varid_col, levels.reshape(-1, 1),
             observed.reshape(-1, 1),
             np.array(exp_sev).reshape(-1, 1),
             np.array(obs_sev).reshape(-1, 1),
             np.full((n_cols, 1), float(n)),
             failures.reshape(-1, 1).astype(float),
             expected.reshape(-1, 1), ratio.reshape(-1, 1),
             np.zeros((n_cols, 1))])

    def _unconditional_table(it, obj, rest):
        name = "unconditional"
        opts = parse_nv(name, rest, (
            "TestLevel", "NumScenarios", "Seed"))
        test_level = scalar(name, opts["TestLevel"],
                            "TestLevel") \
            if "TestLevel" in opts else 0.95
        if not 0.0 < test_level < 1.0:
            err(name, "TestLevel در (0,1) باشد")
        d, port, var_data, levels, pid, var_id = \
            _backtest_parts(obj)
        es_data = np.asarray(d["ESData"], dtype=float)
        n, n_cols = var_data.shape
        if "NumScenarios" in opts:
            n_scen = int(scalar(name, opts["NumScenarios"],
                                "NumScenarios"))
        elif "NumScenarios" in d:
            n_scen = int(np.asarray(
                d["NumScenarios"], dtype=float).ravel()[0])
        else:
            n_scen = 1000
        if n_scen <= 0:
            err(name, "NumScenarios مثبت باشد")
        if "Seed" in opts:
            rng = np.random.default_rng(
                int(scalar(name, opts["Seed"], "Seed")))
        elif "Seed" in d:
            rng = np.random.default_rng(int(np.asarray(
                d["Seed"], dtype=float).ravel()[0]))
        elif hasattr(it, "_rng"):
            rng = it._rng
        else:
            rng = np.random.default_rng(0)
        dist = d.get("Distribution", "normal")
        dist = dist if isinstance(dist, str) else text_of(dist)
        dist = str(dist).lower()

        def param(key, default):
            if key not in d:
                return np.full(n, default)
            v = np.asarray(d[key], dtype=float).ravel()
            if v.size == 1:
                return np.full(n, v[0])
            if v.size == n:
                return v
            err(name, f"{key} اسکالر یا هم‌طول داده باشد")

        loc = param("Location", 0.0)
        scale = param("Scale", 1.0)
        if np.any(scale <= 0):
            err(name, "Scale مثبت باشد")
        nu = None
        if dist == "t":
            if "DegreesOfFreedom" not in d:
                err(name, "توزیع t گزینهٔ DegreesOfFreedom "
                          "می‌خواهد")
            nu = float(np.asarray(
                d["DegreesOfFreedom"], dtype=float).ravel()[0])
            if nu <= 0:
                err(name, "DegreesOfFreedom مثبت باشد")
        elif dist != "normal":
            err(name, "Distribution برابر normal یا t باشد")
        z_obs = np.asarray(d["ZUnconditional"],
                           dtype=float).ravel()
        results, pvals, crits = [], [], []
        sim_stats = np.empty((n_cols, n_scen))
        for j in range(n_cols):
            if dist == "normal":
                x = loc[None, :] + scale[None, :] * \
                    rng.standard_normal((n_scen, n))
            else:
                x = loc[None, :] + scale[None, :] * \
                    rng.standard_t(nu, size=(n_scen, n))
            mask = x < -var_data[None, :, j]
            z_sim = np.sum(
                np.where(mask, x / es_data[None, :, j], 0.0),
                axis=1) / (n * (1.0 - levels[j])) + 1.0
            sim_stats[j] = z_sim
            crit = float(np.quantile(
                z_sim, 1.0 - test_level, method="linear"))
            crits.append(crit)
            pvals.append(float(np.mean(z_sim <= z_obs[j])))
            results.append("reject" if z_obs[j] < crit
                           else "accept")
        table = TableArray(
            ["PortfolioID", "VaRID", "VaRLevel",
             "Unconditional", "PValue", "TestStatistic",
             "CriticalValue", "Observations", "Scenarios",
             "TestLevel"],
            [CellArray([[pid]] * n_cols),
             CellArray([[x] for x in var_id[:n_cols]]),
             levels.reshape(-1, 1),
             CellArray([[x] for x in results]),
             np.array(pvals).reshape(-1, 1),
             z_obs.reshape(-1, 1),
             np.array(crits).reshape(-1, 1),
             np.full((n_cols, 1), float(n)),
             np.full((n_cols, 1), float(n_scen)),
             np.full((n_cols, 1), test_level)])
        return table, sim_stats

    def b_unconditional(it, a):
        name = "unconditional"
        if not a or type_of(a[0]) != "esbacktestbysim":
            err(name, "شیء esbacktestbysim باشد "
                      "(باقی‌ماندهٔ D8)")
        table, sim_stats = _unconditional_table(it, a[0], a[1:])
        return multi_out(it, [table, sim_stats])

    def b_runtests(it, a):
        if a and type_of(a[0]) in BACKTEST_TYPES:
            cls = type_of(a[0])
            if cls == "esbacktestbysim":
                table, _s = _unconditional_table(
                    it, a[0], a[1:])
                return table
            err("runtests",
                f"آزمون‌های {cls} جدول مقدار بحرانی یا "
                "فرمول‌های جداگانه می‌خواهند و ساخته نمی‌شوند "
                "(باقی‌ماندهٔ D8)؛ summary هست")
        return call_orig("runtests", it, a, nout(it))

    # ---------- registration ----------
    new_name("makedist", b_makedist,
             "pd = makedist('Normal','mu',0,'sigma',1)\n"
             "شیء توزیع احتمال؛ Normal با mu و sigma و "
             "tLocationScale با mu و sigma و nu ساخته "
             "می‌شود و در valueAtRisk و expectedShortfall "
             "کار می‌کند (باقی‌ماندهٔ D2: دیگر توزیع‌ها).\n"
             "مثال: pd=makedist('Normal','mu',0,'sigma',1); "
             "s=valueAtRisk(pd,0.95)")
    new_name("unconditional", b_unconditional,
             "[TestResults,SimTestStatistic] = "
             "unconditional(ebts)\n"
             "آزمون نامشروط Acerbi–Szekely برای "
             "esbacktestbysim با مقدار بحرانی شبیه‌سازی‌شده؛ "
             "TestLevel پیش‌فرض 0.95 است (باقی‌ماندهٔ D8).\n"
             "مثال: e=esbacktestbysim([0.01;-0.05;0.02],"
             "[0.03;0.03;0.03],[0.04;0.04;0.04],'normal'); "
             "t=unconditional(e,'NumScenarios',100,'Seed',1); "
             "s=t.TestStatistic(1)", (-1, 2))

    override("valueAtRisk", b_value_at_risk,
             "pdobj ساختهٔ makedist و fitdist نرمال و "
             "tLocationScale نیز پذیرفته می‌شود.")
    override("expectedShortfall", b_expected_shortfall,
             "pdobj ساختهٔ makedist و fitdist نرمال و "
             "tLocationScale نیز پذیرفته می‌شود.")
    override("creditDefaultCopula", b_credit_default_copula,
             "جدول Portfolio و UseParallel دارد و "
             "simulate و getScenarios روی آن می‌نشینند.")
    override("creditMigrationCopula",
             b_credit_migration_copula,
             "جدول Portfolio و RatingLabels و UseParallel "
             "دارد و simulate و getScenarios روی آن "
             "می‌نشینند.")
    override("simulate", b_simulate,
             "برای اشیای کوپولا simulate(cc,NumScenarios) "
             "با Copula و DegreesOfFreedom و BlockSize "
             "شبیه‌سازی می‌کند؛ برای دیگر ورودی‌ها رفتار "
             "پیشین است.")
    override("getScenarios", b_get_scenarios,
             "برای اشیای کوپولا getScenarios(cc,indices) "
             "ماتریس طرف‌مقابل در سناریو می‌دهد؛ برای دیگر "
             "ورودی‌ها رفتار پیشین است.")
    override("confidenceBands", b_confidence_bands,
             "صورت گزینه‌دار RiskMeasure و "
             "ConfidenceIntervalLevel و NumPoints جدول "
             "NumScenarios/Lower/سنجه/Upper می‌دهد.")
    override("transprob", b_transprob,
             "جدول ID/Date/Rating با رتبهٔ متنی و data "
             "سلولی Nx3 نیز پذیرفته می‌شود.")
    override("transprobprep", b_transprobprep,
             "جدول ID/Date/Rating با رتبهٔ متنی و data "
             "سلولی Nx3 نیز پذیرفته می‌شود.")
    override("developmentTriangle", b_development_triangle,
             "جدول Origin/Development/Claims با گزینه‌های "
             "نام ستون نیز پذیرفته می‌شود و Origin و "
             "Development و Description دارد؛ "
             "SelectedLinkRatio و TailFactor نشاندنی‌اند و "
             "CDFها به‌روز می‌شوند.")
    override("cdsrpv01", b_cdsrpv01,
             "تاریخ‌های پرداخت عدد صحیح‌اند و "
             "BusinessDayConvention با actual و follow و "
             "previous و modifiedfollow و modifiedprevious "
             "اعمال می‌شود.")
    override("cdsspread", b_cdsspread,
             "تاریخ‌های پرداخت عدد صحیح‌اند و "
             "BusinessDayConvention اعمال می‌شود.")
    override("portfolioECL", b_portfolio_ecl,
             "ScenarioProbabilities و ScenarioNames و "
             "جدول‌های IDدار با ستون سناریو نیز پذیرفته "
             "می‌شود و ECL وزن‌دار سناریویی است.")
    override("varbacktest", _mk_backtest("varbacktest", 2),
             "PortfolioID پیش‌فرض 'Portfolio' و VaRID و "
             "Time دارد و summary روی آن می‌نشیند.")
    override("esbacktest", _mk_backtest("esbacktest", 3),
             "PortfolioID و VaRID و Time دارد و summary "
             "روی آن می‌نشیند.")
    override("esbacktestbysim",
             _mk_backtest("esbacktestbysim", 3),
             "PortfolioID و VaRID و Time دارد و summary و "
             "runtests و unconditional روی آن می‌نشینند.")
    override("esbacktestbyde",
             _mk_backtest("esbacktestbyde", 3),
             "PortfolioID و VaRID و Time دارد و summary "
             "روی آن می‌نشیند.")
    override("summary", b_summary,
             "برای اشیای بک‌تست جدول مستند summary را "
             "می‌دهد؛ برای دیگر ورودی‌ها رفتار پیشین است.")
    override("runtests", b_runtests,
             "برای esbacktestbysim آزمون unconditional را "
             "اجرا می‌کند؛ برای دیگر بک‌تست‌ها خطای نام‌دار "
             "باقی‌ماندهٔ D8 و برای دیگر ورودی‌ها رفتار "
             "پیشین است.")
    for _name, _fn in (
            ("class", b_class), ("isa", b_isa),
            ("isobject", b_isobject),
            ("properties", b_properties),
            ("fieldnames", b_fieldnames),
            ("isprop", b_isprop), ("methods", b_methods),
            ("disp", b_disp), ("length", b_length),
            ("size", b_size), ("isempty", b_isempty),
            ("get", b_get), ("set", b_set)):
        override(_name, _fn,
                 "برای اشیای مدیریت ریسک و pdobj پروتکل "
                 "متلب را دارد و برای دیگر ورودی‌ها به "
                 "نسخهٔ پیشین می‌سپارد.")
    return S
