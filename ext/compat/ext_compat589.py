# -*- coding: utf-8 -*-
"""گام ۵۸۹ — سازگاری Financial Toolbox: اشیای Portfolio و PortfolioCVaR
و PortfolioMAD (باقی‌مانده‌های D1 تا D8 گام ۵۸۶).

قراردادها از صفحات رسمی MathWorks (Portfolio، setGroups، setGroupRatio،
addGroups، addGroupRatio، getGroups، setConditionalBudget،
simulateNormalScenariosByData، setCosts، getCosts، addEquality،
setSolver، setSolverMINLP، plotFrontier، estimateMaxSharpeRatio،
setDefaultConstraints، getBounds، checkFeasibility) راستی‌آزمایی شده‌اند.
نام بی‌سند ساخته نمی‌شود.

روش: ماژول‌های ext_compat پس از دیگر ext_* بار می‌شوند و بازنویسی نام
موجود فقط برای آن‌ها مجاز است. نسخهٔ گام ۵۸۶ در ORIG نگه داشته می‌شود و
هرجا رفتار تازه لازم نیست، کار عیناً به همان نسخه سپرده می‌شود تا
شاهد فاز گام ۵۸۶ دست‌نخورده بماند. قید گروهی و نسبت گروهی به صورت
ردیف‌های AInequality مادی می‌شوند؛ بودجهٔ مشروط با شمارش زیرمجموعه
(سقف ۲۰۰۰۰) و برای کلاس‌های خطی با MILP دقیق؛ کاردینالیتهٔ بزرگ در
کلاس‌های خطی با MILP دقیق (HiGHS) و در Portfolio برای هدف‌های خطی با
MILP و برای کمینهٔ ریسک با جست‌وجوی محلی تکیه‌گاه حل می‌شود.
"""
import itertools
import math

import mr as _mr


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "مالی و سبد"
    S = {}

    def reg(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, CAT)

    def override(name, fn, note, arity=None, example=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            if example is not None:
                tail = " " + example
            help_text = (head.rstrip() + "\nگام ۵۸۹: " + note +
                         "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۵۸۹: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (0, 9)) if arity is None
                   else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(nout)
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    EMPTY = np.empty((0, 0))
    CLASSES = ("Portfolio", "PortfolioCVaR", "PortfolioMAD")
    BASE_FIELDS = [
        "Class", "Name", "NumAssets", "AssetList", "InitPort",
        "AssetMean", "AssetCovar", "Scenarios", "NumScenarios",
        "ProbabilityLevel", "RiskFreeRate", "BuyCost", "SellCost",
        "LowerBound", "UpperBound", "BoundType", "LowerBudget",
        "UpperBudget", "AInequality", "bInequality", "AEquality",
        "bEquality", "Turnover", "BuyTurnover", "SellTurnover",
        "MinNumAssets", "MaxNumAssets",
    ]
    EXTRA_FIELDS = [
        "GroupMatrix", "LowerGroup", "UpperGroup", "GroupA", "GroupB",
        "LowerRatio", "UpperRatio", "ConditionalBudgetThreshold",
        "ConditionalUpperBudget", "TrackingError", "TrackingPort",
        "solverType", "solverOptions", "solverTypeMINLP",
        "solverOptionsMINLP",
    ]
    ALL_FIELDS = BASE_FIELDS + EXTRA_FIELDS
    GROUP_KEYS = ("GroupMatrix", "LowerGroup", "UpperGroup", "GroupA",
                  "GroupB", "LowerRatio", "UpperRatio")
    COND_KEYS = ("ConditionalBudgetThreshold", "ConditionalUpperBudget")

    # فهرست ویژگی‌های مستند به ترتیب disp متلب
    PROPS = {
        "Portfolio": [
            "BuyCost", "SellCost", "RiskFreeRate", "AssetMean",
            "AssetCovar", "TrackingError", "TrackingPort", "Turnover",
            "BuyTurnover", "SellTurnover", "Name", "NumAssets",
            "AssetList", "InitPort", "AInequality", "bInequality",
            "AEquality", "bEquality", "LowerBound", "UpperBound",
            "LowerBudget", "UpperBudget", "GroupMatrix", "LowerGroup",
            "UpperGroup", "GroupA", "GroupB", "LowerRatio",
            "UpperRatio", "MinNumAssets", "MaxNumAssets",
            "ConditionalBudgetThreshold", "ConditionalUpperBudget",
            "BoundType"],
        "PortfolioCVaR": [
            "BuyCost", "SellCost", "RiskFreeRate", "ProbabilityLevel",
            "Turnover", "BuyTurnover", "SellTurnover", "NumScenarios",
            "Name", "NumAssets", "AssetList", "InitPort",
            "AInequality", "bInequality", "AEquality", "bEquality",
            "LowerBound", "UpperBound", "LowerBudget", "UpperBudget",
            "GroupMatrix", "LowerGroup", "UpperGroup", "GroupA",
            "GroupB", "LowerRatio", "UpperRatio", "MinNumAssets",
            "MaxNumAssets", "ConditionalBudgetThreshold",
            "ConditionalUpperBudget", "BoundType"],
        "PortfolioMAD": [
            "BuyCost", "SellCost", "RiskFreeRate", "Turnover",
            "BuyTurnover", "SellTurnover", "NumScenarios", "Name",
            "NumAssets", "AssetList", "InitPort", "AInequality",
            "bInequality", "AEquality", "bEquality", "LowerBound",
            "UpperBound", "LowerBudget", "UpperBudget", "GroupMatrix",
            "LowerGroup", "UpperGroup", "GroupA", "GroupB",
            "LowerRatio", "UpperRatio", "MinNumAssets",
            "MaxNumAssets", "ConditionalBudgetThreshold",
            "ConditionalUpperBudget", "BoundType"],
    }
    METHODS = [
        "setAssetList", "setInitPort", "setDefaultConstraints",
        "getAssetMoments", "setAssetMoments", "estimateAssetMoments",
        "setCosts", "addEquality", "addGroupRatio", "addGroups",
        "addInequality", "getBounds", "getBudget", "getCosts",
        "getEquality", "getGroupRatio", "getGroups", "getInequality",
        "getOneWayTurnover", "setGroups", "setInequality",
        "setBounds", "setBudget", "setEquality", "setGroupRatio",
        "setOneWayTurnover", "setTurnover", "setTrackingPort",
        "setTrackingError", "setMinMaxNumAssets", "checkFeasibility",
        "estimateBounds", "estimateFrontier",
        "estimateFrontierByReturn", "estimateFrontierByRisk",
        "estimateFrontierLimits", "plotFrontier",
        "estimateMaxSharpeRatio", "estimatePortMoments",
        "estimatePortReturn", "estimatePortRisk", "setSolver",
        "setSolverMINLP",
    ]
    METHODS_SCEN = METHODS + [
        "setScenarios", "getScenarios", "setProbabilityLevel",
        "estimateScenarioMoments", "estimatePortStd",
        "estimatePortVaR", "simulateNormalScenariosByData",
        "simulateNormalScenariosByMoments",
    ]

    def _subclass(clsname):
        def copy(self):
            return type(self)(self.fields, self.data)

        def transpose(self):
            r, c = self.shape
            return type(self)(self.fields,
                              [[self.data[i][j] for i in range(r)]
                               for j in range(c)])
        return type(clsname, (StructArray,),
                    {"copy": copy, "transpose": transpose})

    SUB = {c: _subclass(c) for c in CLASSES}

    def is_port(v):
        return (isinstance(v, StructArray) and v.shape == (1, 1)
                and isinstance(v.data[0][0].get("Class"), str)
                and v.data[0][0]["Class"] in CLASSES)

    def fields_of(v):
        return v.data[0][0]

    def wrap(f):
        d = {}
        for k in ALL_FIELDS:
            d[k] = f.get(k, EMPTY)
        for k, v in f.items():
            if k not in d:
                d[k] = v
        return SUB[d["Class"]](list(d.keys()), [[d]])

    def copy_f(f):
        out = {}
        for k, v in f.items():
            out[k] = v.copy() if isinstance(v, np.ndarray) else v
        return out

    def port_arg(name, v, kinds=None):
        if not is_port(v):
            err(name, "شیء Portfolio یا PortfolioCVaR یا "
                      "PortfolioMAD می‌خواهد")
        f = fields_of(v)
        if kinds is not None and f["Class"] not in kinds:
            err(name, "برای " + " و ".join(kinds) + " است، نه "
                      + f["Class"])
        return copy_f(f)

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def num(v):
        a = as_array(v)
        return float(a.ravel()[0]) if a.size else None

    def vec(v):
        a = as_array(v)
        return a.astype(float).ravel() if a.size else None

    def preserve(inp, out):
        """فیلدهای افزودهٔ گام ۵۸۹ را پس از سپردن به نسخهٔ ۵۸۶ برگردان."""
        if not is_port(out):
            return out
        f = copy_f(fields_of(out))
        if is_port(inp):
            src = fields_of(inp)
            for k in EXTRA_FIELDS:
                if k in src:
                    f[k] = src[k]
        return wrap(f)

    def delegate_obj(name, it, a, nout=1):
        out = call_orig(name, it, a, nout)
        return preserve(a[0] if a else None, out)

    # ---------- D1: پروتکل شیء ----------
    def b_class(it, a):
        if a and is_port(a[0]):
            return fields_of(a[0])["Class"]
        return call_orig("class", it, a)

    def b_isa(it, a):
        if len(a) >= 2 and is_port(a[0]):
            want = text_of(a[1])
            if want is not None:
                cls = fields_of(a[0])["Class"]
                ok = want == cls or want == "AbstractPortfolio"
                return np.array([[1.0 if ok else 0.0]])
        return call_orig("isa", it, a)

    def b_isobject(it, a):
        if a and is_port(a[0]):
            return np.array([[1.0]])
        return call_orig("isobject", it, a)

    def _names_cell(names):
        return CellArray([[n] for n in names])

    def b_properties(it, a):
        if a and is_port(a[0]):
            return _names_cell(PROPS[fields_of(a[0])["Class"]])
        return call_orig("properties", it, a)

    def b_fieldnames(it, a):
        if a and is_port(a[0]):
            return _names_cell(PROPS[fields_of(a[0])["Class"]])
        return call_orig("fieldnames", it, a)

    def b_methods(it, a):
        if a and is_port(a[0]):
            cls = fields_of(a[0])["Class"]
            return _names_cell(METHODS if cls == "Portfolio"
                               else METHODS_SCEN)
        return call_orig("methods", it, a)

    def _fmt_val(v):
        if isinstance(v, str):
            return "'" + v + "'"
        if isinstance(v, StructArray):
            return "1x1 struct"
        if isinstance(v, (CellArray, StringArray)):
            return "cell"
        a = as_array(v) if not isinstance(v, np.ndarray) else v
        if a.size == 0:
            return "[]"
        if a.size == 1:
            return repr(float(a.ravel()[0]))
        return f"{a.shape[0]}x{a.shape[1]} double"

    def b_disp(it, a):
        if a and is_port(a[0]):
            f = fields_of(a[0])
            cls = f["Class"]
            lines = [f"{cls} with properties:"]
            for k in PROPS[cls]:
                lines.append(f"{k:>34}: {_fmt_val(f.get(k, EMPTY))}")
            print("\n".join(lines))
            return EMPTY
        return call_orig("disp", it, a)

    def b_length(it, a):
        if a and is_port(a[0]):
            return np.array([[1.0]])
        return call_orig("length", it, a)

    def b_size(it, a):
        if a and is_port(a[0]):
            if len(a) >= 2:
                d = int(num(a[1]))
                return np.array([[1.0 if d in (1, 2) else 1.0]])
            return multi_out(it, [np.array([[1.0, 1.0]]),
                                  np.array([[1.0]]),
                                  np.array([[1.0]])])
        return call_orig("size", it, a,
                         it._nout_stack[-1] if it._nout_stack else 1)

    def b_isempty(it, a):
        if a and is_port(a[0]):
            return np.array([[0.0]])
        return call_orig("isempty", it, a)

    def b_get(it, a):
        if a and is_port(a[0]):
            f = fields_of(a[0])
            if len(a) == 1:
                d = {k: f.get(k, EMPTY)
                     for k in PROPS[f["Class"]]}
                return StructArray(list(d.keys()), [[d]])
            want = text_of(a[1])
            if want is None:
                err("get", "نام ویژگی متن باشد")
            for k in ALL_FIELDS:
                if k.lower() == want.lower():
                    return f.get(k, EMPTY)
            err("get", f"ویژگی ناشناخته: {want}")
        return call_orig("get", it, a)

    def b_set(it, a):
        if a and is_port(a[0]):
            f = port_arg("set", a[0])
            pairs = name_value("set", a[1:], ALL_FIELDS + list(SHORTCUTS)).items()
            for k, v in pairs:
                apply_extra("set", f, k, v)
            return wrap(f)
        return call_orig("set", it, a)

    # ---------- اعتبارسنجی فیلدهای افزوده ----------
    def _mat(name, v, what):
        if is_empty(v):
            return EMPTY
        a = as_array(v)
        if a.dtype == bool:
            a = a.astype(float)
        a = np.asarray(a, dtype=float)
        if a.ndim == 1:
            a = a.reshape(1, -1)
        if not np.all(np.isfinite(a)):
            err(name, what + " متناهی باشد")
        return a

    def _bound_vec(name, v, rows, what):
        if is_empty(v):
            return EMPTY
        a = vec(v)
        if a.size == 1:
            a = np.full(rows, a[0])
        if a.size != rows:
            err(name, what + " به شمار سطرهای ماتریس گروه باشد")
        return a.reshape(-1, 1)

    def _set_num_assets(name, f, n):
        cur = f.get("NumAssets", EMPTY)
        if is_empty(cur):
            f["NumAssets"] = np.array([[float(n)]])
        elif int(num(cur)) != n:
            err(name, "بعد با NumAssets موجود نمی‌خواند")

    def set_groups(name, f, gm, lo, hi, add=False):
        gm = _mat(name, gm, "GroupMatrix")
        if gm.size == 0:
            if add:
                err(name, "GroupMatrix تهی در addGroups مجاز نیست")
            f["GroupMatrix"] = EMPTY
            f["LowerGroup"] = EMPTY
            f["UpperGroup"] = EMPTY
            return
        rows, n = gm.shape
        lo_v = _bound_vec(name, lo, rows, "LowerGroup")
        hi_v = _bound_vec(name, hi, rows, "UpperGroup")
        if add and not is_empty(f.get("GroupMatrix", EMPTY)):
            old = np.asarray(f["GroupMatrix"], dtype=float)
            if old.shape[1] != n:
                err(name, "ستون‌های GroupMatrix با موجود نمی‌خواند")
            old_lo = f.get("LowerGroup", EMPTY)
            old_hi = f.get("UpperGroup", EMPTY)
            old_lo = (np.full((old.shape[0], 1), -np.inf)
                      if is_empty(old_lo)
                      else np.asarray(old_lo, dtype=float)
                      .reshape(-1, 1))
            old_hi = (np.full((old.shape[0], 1), np.inf)
                      if is_empty(old_hi)
                      else np.asarray(old_hi, dtype=float)
                      .reshape(-1, 1))
            new_lo = (np.full((rows, 1), -np.inf) if is_empty(lo_v)
                      else lo_v)
            new_hi = (np.full((rows, 1), np.inf) if is_empty(hi_v)
                      else hi_v)
            f["GroupMatrix"] = np.vstack([old, gm])
            f["LowerGroup"] = np.vstack([old_lo, new_lo])
            f["UpperGroup"] = np.vstack([old_hi, new_hi])
        else:
            f["GroupMatrix"] = gm
            f["LowerGroup"] = lo_v
            f["UpperGroup"] = hi_v
        lo_s = f["LowerGroup"]
        hi_s = f["UpperGroup"]
        if not is_empty(lo_s) and not is_empty(hi_s):
            if np.any(np.asarray(lo_s) > np.asarray(hi_s)):
                err(name, "LowerGroup از UpperGroup بزرگ‌تر است")
        _set_num_assets(name, f, n)

    def set_ratio(name, f, ga, gb, lo, hi, add=False):
        ga = _mat(name, ga, "GroupA")
        gb = _mat(name, gb, "GroupB")
        if ga.size == 0 and gb.size == 0:
            if add:
                err(name, "GroupA و GroupB تهی در addGroupRatio "
                          "مجاز نیست")
            for k in ("GroupA", "GroupB", "LowerRatio", "UpperRatio"):
                f[k] = EMPTY
            return
        if ga.shape != gb.shape:
            err(name, "GroupA و GroupB هم‌اندازه باشند")
        rows, n = ga.shape
        lo_v = _bound_vec(name, lo, rows, "LowerRatio")
        hi_v = _bound_vec(name, hi, rows, "UpperRatio")
        if add and not is_empty(f.get("GroupA", EMPTY)):
            old_a = np.asarray(f["GroupA"], dtype=float)
            old_b = np.asarray(f["GroupB"], dtype=float)
            if old_a.shape[1] != n:
                err(name, "ستون‌های GroupA با موجود نمی‌خواند")
            old_lo = f.get("LowerRatio", EMPTY)
            old_hi = f.get("UpperRatio", EMPTY)
            old_lo = (np.full((old_a.shape[0], 1), -np.inf)
                      if is_empty(old_lo)
                      else np.asarray(old_lo, dtype=float)
                      .reshape(-1, 1))
            old_hi = (np.full((old_a.shape[0], 1), np.inf)
                      if is_empty(old_hi)
                      else np.asarray(old_hi, dtype=float)
                      .reshape(-1, 1))
            new_lo = (np.full((rows, 1), -np.inf) if is_empty(lo_v)
                      else lo_v)
            new_hi = (np.full((rows, 1), np.inf) if is_empty(hi_v)
                      else hi_v)
            f["GroupA"] = np.vstack([old_a, ga])
            f["GroupB"] = np.vstack([old_b, gb])
            f["LowerRatio"] = np.vstack([old_lo, new_lo])
            f["UpperRatio"] = np.vstack([old_hi, new_hi])
        else:
            f["GroupA"] = ga
            f["GroupB"] = gb
            f["LowerRatio"] = lo_v
            f["UpperRatio"] = hi_v
        lo_s = f["LowerRatio"]
        hi_s = f["UpperRatio"]
        if not is_empty(lo_s) and not is_empty(hi_s):
            if np.any(np.asarray(lo_s) > np.asarray(hi_s)):
                err(name, "LowerRatio از UpperRatio بزرگ‌تر است")
        _set_num_assets(name, f, n)

    def set_conditional(name, f, alpha, beta):
        if is_empty(alpha) and is_empty(beta):
            f["ConditionalBudgetThreshold"] = EMPTY
            f["ConditionalUpperBudget"] = EMPTY
            return
        a = vec(alpha)
        if a is None or a.size == 0:
            err(name, "ConditionalBudgetThreshold تهی نباشد")
        if np.any(np.isnan(a)) or np.any(a == -np.inf):
            err(name, "ConditionalBudgetThreshold NaN یا -Inf نباشد")
        b = num(beta)
        if b is None or math.isnan(b) or b == -math.inf:
            err(name, "ConditionalUpperBudget عددی و نه NaN و نه "
                      "-Inf باشد")
        if a.size > 1:
            _set_num_assets(name, f, a.size)
            f["ConditionalBudgetThreshold"] = a.reshape(-1, 1)
        else:
            f["ConditionalBudgetThreshold"] = np.array([[a[0]]])
        f["ConditionalUpperBudget"] = np.array([[b]])

    SOLVERS = {
        "Portfolio": ("lcprog", "fmincon", "quadprog"),
        "PortfolioCVaR": ("trustregioncp", "extendedcp", "fmincon",
                          "cuttingplane"),
        "PortfolioMAD": ("trustregioncp", "extendedcp", "fmincon"),
    }
    SOLVERS_MINLP = ("outerapproximation", "extendedcp",
                     "trustregioncp")
    CP_DEFAULTS = [
        ("MaxIterations", 1000.0), ("AbsoluteGapTolerance", 1e-7),
        ("RelativeGapTolerance", 1e-5),
        ("NonlinearScalingFactor", 1000.0),
        ("ObjectiveScalingFactor", 1000.0), ("Display", "off"),
        ("CutGeneration", "basic"),
        ("MaxIterationsInactiveCut", 30.0),
        ("ActiveCutTolerance", 1e-7), ("ShrinkRatio", 0.75),
        ("TrustRegionStartIteration", 2.0), ("InitialDelta", 0.5),
        ("DeltaLimit", 1000000.0),
    ]
    MINLP_DEFAULTS = [
        ("MaxIterations", 1000.0), ("AbsoluteGapTolerance", 1e-7),
        ("RelativeGapTolerance", 1e-5),
        ("NonlinearScalingFactor", 1000.0),
        ("ObjectiveScalingFactor", 1000.0), ("Display", "off"),
        ("CutGeneration", "basic"),
        ("MaxIterationsInactiveCut", 30.0),
        ("ActiveCutTolerance", 1e-7),
        ("NumIterationsEarlyIntegerConvergence", 30.0),
    ]

    def _opts_struct(pairs):
        d = {}
        for k, v in pairs:
            d[k] = (np.array([[float(v)]])
                    if isinstance(v, (int, float)) else v)
        return StructArray(list(d.keys()), [ [d] ])

    def _store_solver(name, f, solver, opt_args, minlp=False):
        cls = f["Class"]
        allowed = SOLVERS_MINLP if minlp else SOLVERS[cls]
        key = solver.lower().replace("_", "").replace(" ", "")
        canon = {"trustregioncp": "TrustRegionCP",
                 "extendedcp": "ExtendedCP",
                 "cuttingplane": "cuttingplane",
                 "outerapproximation": "OuterApproximation"}
        if key not in allowed:
            err(name, "حل‌گر مستند برای " + cls + " از این‌هاست: "
                      + ", ".join(allowed))
        stored = canon.get(key, key)
        defaults = MINLP_DEFAULTS if minlp else CP_DEFAULTS
        pairs = list(defaults)
        if opt_args:
            if len(opt_args) == 1 and isinstance(
                    opt_args[0], StructArray):
                pairs = [(k, opt_args[0].data[0][0][k])
                         for k in opt_args[0].fields]
            else:
                nv = name_value(name, opt_args, [k for k, _ in defaults] + ["MasterSolverOptions", "IntMasterSolverOptions", "Algorithm", "TolFun", "TolCon", "TolX", "MaxIter", "Display"]).items()
                known = {k.lower(): k for k, _ in defaults}
                extra = {"mastersolveroptions",
                         "intmastersolveroptions", "algorithm",
                         "tolfun", "tolcon", "tolx", "maxiter",
                         "display"}
                for k, v in nv:
                    lk = k.lower()
                    if lk in known:
                        pairs = [(kk, v if kk == known[lk] else vv)
                                 for kk, vv in pairs]
                    elif lk in extra:
                        pairs.append((k, v))
                    else:
                        err(name, f"گزینهٔ ناشناخته: {k}")
        if minlp:
            f["solverTypeMINLP"] = stored
            f["solverOptionsMINLP"] = _opts_struct(pairs)
        else:
            f["solverType"] = stored
            f["solverOptions"] = _opts_struct(pairs)

    SHORTCUTS = {"mean": "AssetMean", "covar": "AssetCovar",
                 "budget": None, "lb": "LowerBound",
                 "ub": "UpperBound"}

    def apply_extra(name, f, key, v):
        """یک جفت نام-مقدار سازنده/set را بر f بنشان."""
        lk = key.lower()
        canon = {k.lower(): k for k in ALL_FIELDS}
        if lk in SHORTCUTS:
            if lk == "budget":
                apply_extra(name, f, "LowerBudget", v)
                apply_extra(name, f, "UpperBudget", v)
                return
            key = SHORTCUTS[lk]
            lk = key.lower()
        if lk in ("groupmatrix", "lowergroup", "uppergroup"):
            cur = {k: f.get(k, EMPTY)
                   for k in ("GroupMatrix", "LowerGroup",
                             "UpperGroup")}
            cur[canon[lk]] = v
            if is_empty(cur["GroupMatrix"]):
                f[canon[lk]] = v
            else:
                set_groups(name, f, cur["GroupMatrix"],
                           cur["LowerGroup"], cur["UpperGroup"])
            return
        if lk in ("groupa", "groupb", "lowerratio", "upperratio"):
            cur = {k: f.get(k, EMPTY)
                   for k in ("GroupA", "GroupB", "LowerRatio",
                             "UpperRatio")}
            cur[canon[lk]] = v
            if is_empty(cur["GroupA"]) or is_empty(cur["GroupB"]):
                f[canon[lk]] = v
            else:
                set_ratio(name, f, cur["GroupA"], cur["GroupB"],
                          cur["LowerRatio"], cur["UpperRatio"])
            return
        if lk in ("conditionalbudgetthreshold",
                  "conditionalupperbudget"):
            cur = {k: f.get(k, EMPTY) for k in COND_KEYS}
            cur[canon[lk]] = v
            if (is_empty(cur["ConditionalBudgetThreshold"])
                    or is_empty(cur["ConditionalUpperBudget"])):
                f[canon[lk]] = v
            else:
                set_conditional(
                    name, f, cur["ConditionalBudgetThreshold"],
                    cur["ConditionalUpperBudget"])
            return
        if lk in ("trackingerror", "trackingport"):
            f[canon[lk]] = v
            return
        if lk in ("solvertype", "solveroptions",
                  "solvertypeminlp", "solveroptionsminlp"):
            f[canon[lk]] = v
            return
        # ویژگی پایه: به سازندهٔ گام ۵۸۶ سپرده شود
        out = call_orig(f["Class"], _IT[0], [wrap(f), key, v])
        nf = fields_of(out)
        for k in BASE_FIELDS:
            if k in nf:
                f[k] = nf[k]

    _IT = [None]

    # ---------- سازنده‌ها (D1) ----------
    def make_ctor(cls):
        def fn(it, a):
            _IT[0] = it
            if a and is_port(a[0]):
                if fields_of(a[0])["Class"] != cls:
                    err(cls, "شیء آغازین از همان کلاس باشد")
                f = port_arg(cls, a[0])
                rest = a[1:]
            else:
                out = call_orig(cls, it, [])
                f = copy_f(fields_of(out))
                for k in EXTRA_FIELDS:
                    f.setdefault(k, EMPTY)
                if cls in ("PortfolioCVaR", "PortfolioMAD"):
                    # disp مستند: ProbabilityLevel پیش‌فرض []
                    f["ProbabilityLevel"] = EMPTY
                rest = a
            for k, v in name_value(cls, rest, [x for x in ALL_FIELDS if x not in ("Class", "NumScenarios")] + list(SHORTCUTS)).items():
                apply_extra(cls, f, k, v)
            return wrap(f)
        return fn

    def guard_level(name, f):
        cls = f["Class"]
        if cls == "PortfolioCVaR" and is_empty(
                f.get("ProbabilityLevel", EMPTY)):
            err(name, "ProbabilityLevel تنظیم نشده است؛ "
                      "setProbabilityLevel را فرا بخوانید")
        if name == "estimatePortVaR" and cls == "PortfolioMAD" \
                and is_empty(f.get("ProbabilityLevel", EMPTY)):
            err(name, "ProbabilityLevel تنظیم نشده است")

    def guard_tracking(name, f):
        if not is_empty(f.get("TrackingError", EMPTY)):
            err(name, "قید TrackingError در حل‌گر خانه پشتیبانی "
                      "نمی‌شود")

    # ---------- سپردن عمومی به نسخهٔ ۵۸۶ با حفظ فیلد افزوده ----------
    def make_setter(name):
        def fn(it, a):
            _IT[0] = it
            if not a or not is_port(a[0]):
                return call_orig(name, it, a)
            return delegate_obj(name, it, a)
        return fn

    def b_set_default(it, a):
        name = "setDefaultConstraints"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a)
        f = port_arg(name, a[0])
        if len(a) >= 2:
            na = num(a[1])
            if na is None or na < 1 or na != int(na):
                err(name, "NumAssets عدد صحیح مثبت باشد")
            _set_num_assets(name, f, int(na))
        elif is_empty(f.get("NumAssets", EMPTY)):
            # مستند: پیش‌فرض NumAssets یک است
            f["NumAssets"] = np.array([[1.0]])
        out = call_orig(name, it, [wrap(f)])
        nf = copy_f(fields_of(out))
        for k in EXTRA_FIELDS:
            if k in f:
                nf[k] = f[k]
        nf["UpperBound"] = EMPTY  # مستند: کران بالا تهی می‌ماند
        return wrap(nf)

    def b_get_bounds(it, a):
        name = "getBounds"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a,
                             it._nout_stack[-1] if it._nout_stack else 1)
        f = fields_of(a[0])
        lb = f.get("LowerBound", EMPTY)
        ub = f.get("UpperBound", EMPTY)
        return multi_out(it, [lb, ub])

    def _data_moments(name, data, opts):
        """داده را به بازده پاک بدل کن؛ (ماتریس، MissingData) برگردان."""
        fmt = "returns"
        missing = False
        for k, v in opts:
            lk = k.lower()
            if lk == "dataformat":
                fmt = (text_of(v) or "").lower()
                if fmt not in ("returns", "prices"):
                    err(name, "DataFormat از returns و prices باشد")
            elif lk == "missingdata":
                missing = bool(num(v))
            elif lk == "getassetlist":
                if num(v):
                    err(name, "GetAssetList فقط برای timetable است")
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        X = np.asarray(as_array(data), dtype=float)
        if X.ndim == 1:
            X = X.reshape(-1, 1)
        if fmt == "prices":
            if X.shape[0] < 2 or np.any(X <= 0):
                err(name, "قیمت‌ها مثبت و دست‌کم دو سطر باشند")
            X = X[1:] / X[:-1] - 1.0
        if not missing:
            X = X[np.all(np.isfinite(X), axis=1)]
            if X.shape[0] < 2:
                err(name, "پس از حذف سطرهای NaN دادهٔ کافی نیست")
        return X, missing

    def b_estimate_asset_moments(it, a):
        name = "estimateAssetMoments"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a)
        if len(a) < 2:
            err(name, "دادهٔ بازده یا قیمت می‌خواهد")
        opts = name_value(name, a[2:], ["DataFormat", "MissingData", "GetAssetList"]).items()
        X, missing = _data_moments(name, a[1], opts)
        args = [a[0], X]
        if missing:
            args += ["MissingData", np.array([[1.0]])]
        return delegate_obj(name, it, args)

    def b_set_one_way(it, a):
        name = "setOneWayTurnover"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a)
        if len(a) >= 4:
            # مستند: آرگومان سوم InitPort است
            f = port_arg(name, a[0])
            out = call_orig("setInitPort", it, [wrap(f), a[3]])
            nf = copy_f(fields_of(out))
            for k in EXTRA_FIELDS:
                if k in f:
                    nf[k] = f[k]
            a = [wrap(nf), a[1], a[2]]
        return delegate_obj(name, it, a)

    # ---------- setCosts / getCosts (D4) ----------
    def b_set_costs(it, a):
        name = "setCosts"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a)
        f = port_arg(name, a[0])
        if len(a) < 3:
            err(name, "BuyCost و SellCost می‌خواهد")
        init = a[3] if len(a) >= 4 else None
        na = a[4] if len(a) >= 5 else None
        if na is not None and not is_empty(na):
            _set_num_assets(name, f, int(num(na)))
        for key, v in (("BuyCost", a[1]), ("SellCost", a[2])):
            if is_empty(v):
                f[key] = EMPTY
                continue
            cv = vec(v)
            if cv is None or not np.all(np.isfinite(cv)):
                err(name, key + " متناهی باشد")
            # مستند: هزینه می‌تواند منفی باشد (اعتبار معامله)
            ncur = f.get("NumAssets", EMPTY)
            if cv.size == 1 and not is_empty(ncur):
                cv = np.full(int(num(ncur)), cv[0])
            elif cv.size > 1:
                _set_num_assets(name, f, cv.size)
            f[key] = cv.reshape(-1, 1)
        if init is not None:
            if is_empty(init):
                if not (is_empty(f.get("BuyCost", EMPTY))
                        and is_empty(f.get("SellCost", EMPTY))
                        and is_empty(f.get("Turnover", EMPTY))):
                    err(name, "InitPort تهی فقط وقتی هزینه و "
                              "گردش تهی‌اند مجاز است")
                f["InitPort"] = EMPTY
            else:
                out = call_orig("setInitPort", it, [wrap(f), init])
                nf = copy_f(fields_of(out))
                for k in EXTRA_FIELDS:
                    if k in f:
                        nf[k] = f[k]
                f = nf
        return wrap(f)

    def b_get_costs(it, a):
        if not a or not is_port(a[0]):
            return call_orig("getCosts", it, a,
                             it._nout_stack[-1] if it._nout_stack else 1)
        f = fields_of(a[0])
        return multi_out(it, [f.get("BuyCost", EMPTY),
                              f.get("SellCost", EMPTY)])

    # ---------- مدل و حل ----------
    def has_group(f):
        return (not is_empty(f.get("GroupMatrix", EMPTY))
                or not is_empty(f.get("GroupA", EMPTY)))

    def has_cond(f):
        return (not is_empty(
            f.get("ConditionalBudgetThreshold", EMPTY))
            and not is_empty(f.get("ConditionalUpperBudget", EMPTY)))

    def materialize(f):
        """قید گروه و نسبت را ردیف AInequality کن."""
        g = copy_f(f)
        if not has_group(g):
            return g
        n = int(num(g["NumAssets"]))
        rows = []
        rhs = []
        if not is_empty(g.get("GroupMatrix", EMPTY)):
            G = np.asarray(g["GroupMatrix"], dtype=float)
            lo = g.get("LowerGroup", EMPTY)
            hi = g.get("UpperGroup", EMPTY)
            lo = (np.full(G.shape[0], -np.inf) if is_empty(lo)
                  else np.asarray(lo, dtype=float).ravel())
            hi = (np.full(G.shape[0], np.inf) if is_empty(hi)
                  else np.asarray(hi, dtype=float).ravel())
            for i in range(G.shape[0]):
                if np.isfinite(hi[i]):
                    rows.append(G[i]); rhs.append(hi[i])
                if np.isfinite(lo[i]):
                    rows.append(-G[i]); rhs.append(-lo[i])
        if not is_empty(g.get("GroupA", EMPTY)):
            GA = np.asarray(g["GroupA"], dtype=float)
            GB = np.asarray(g["GroupB"], dtype=float)
            lo = g.get("LowerRatio", EMPTY)
            hi = g.get("UpperRatio", EMPTY)
            lo = (np.full(GA.shape[0], -np.inf) if is_empty(lo)
                  else np.asarray(lo, dtype=float).ravel())
            hi = (np.full(GA.shape[0], np.inf) if is_empty(hi)
                  else np.asarray(hi, dtype=float).ravel())
            for i in range(GA.shape[0]):
                if np.isfinite(hi[i]):
                    rows.append(GA[i] - hi[i] * GB[i]); rhs.append(0.0)
                if np.isfinite(lo[i]):
                    rows.append(-(GA[i] - lo[i] * GB[i]))
                    rhs.append(0.0)
        if rows:
            A = np.vstack(rows)
            b = np.array(rhs).reshape(-1, 1)
            old_a = g.get("AInequality", EMPTY)
            old_b = g.get("bInequality", EMPTY)
            if is_empty(old_a):
                g["AInequality"] = A
                g["bInequality"] = b
            else:
                g["AInequality"] = np.vstack(
                    [np.asarray(old_a, dtype=float), A])
                g["bInequality"] = np.vstack(
                    [np.asarray(old_b, dtype=float).reshape(-1, 1), b])
        return g

    def _n_assets(f):
        v = f.get("NumAssets", EMPTY)
        return None if is_empty(v) else int(num(v))

    def card_large(f):
        n = _n_assets(f)
        if n is None:
            return False
        bt = f.get("BoundType", EMPTY)
        cond_bt = isinstance(bt, str) and bt.lower().startswith("c")
        mn = f.get("MinNumAssets", EMPTY)
        mx = f.get("MaxNumAssets", EMPTY)
        if not cond_bt and is_empty(mn) and is_empty(mx):
            return False
        lo = 0 if is_empty(mn) else int(num(mn))
        hi = n if is_empty(mx) else int(num(mx))
        total = 0
        for k in range(max(0, lo), min(n, hi) + 1):
            total += math.comb(n, k)
            if total > 20000:
                return True
        return False

    def risk_return(it, f, W):
        out = call_orig("estimatePortMoments", it,
                        [wrap(materialize(f)), W], nout=2)
        risk = np.asarray(out[0], dtype=float).ravel()
        ret = np.asarray(out[1], dtype=float).ravel()
        return risk, ret

    def _score(it, f, mode, w):
        risk, ret = risk_return(it, f, w.reshape(-1, 1))
        if mode in ("minrisk", "minrisk_ret"):
            return float(risk[0])
        return -float(ret[0])

    def _delegate_mode(it, name, f, mode, target):
        g = wrap(materialize(f))
        if mode == "minrisk":
            out = call_orig("estimateFrontierLimits", it,
                            [g, "Min"], nout=1)
        elif mode == "maxreturn":
            out = call_orig("estimateFrontierLimits", it,
                            [g, "Max"], nout=1)
        elif mode == "minrisk_ret":
            out = call_orig("estimateFrontierByReturn", it,
                            [g, np.array([[target]])], nout=1)
        elif mode == "maxreturn_risk":
            out = call_orig("estimateFrontierByRisk", it,
                            [g, np.array([[target]])], nout=1)
        else:
            err(name, "حالت حل ناشناخته")
        return np.asarray(out, dtype=float).ravel()

    def solve_mode(it, name, f, mode, target=None):
        guard_tracking(name, f)
        if f["Class"] == "PortfolioCVaR":
            guard_level(name, f)
        if has_cond(f) and f["Class"] == "Portfolio":
            return _solve_conditional(it, name, f, mode, target)
        if mode == "coord" or card_large(f) or (has_cond(f)
                             and f["Class"] != "Portfolio"):
            if f["Class"] != "Portfolio" or mode in (
                    "maxreturn", "coord"):
                return _solve_milp(it, name, f, mode, target)
            return _solve_local(it, name, f, mode, target)
        return _delegate_mode(it, name, f, mode, target)

    def _solve_conditional(it, name, f, mode, target):
        n = _n_assets(f)
        if n is None or 2 ** n > 20000:
            err(name, "بودجهٔ مشروط با این شمار دارایی از سقف "
                      "شمارش زیرمجموعه (۲۰۰۰۰) می‌گذرد")
        alpha = vec(f["ConditionalBudgetThreshold"])
        if alpha.size == 1:
            alpha = np.full(n, alpha[0])
        beta = num(f["ConditionalUpperBudget"])
        lb0 = vec(f.get("LowerBound", EMPTY))
        ub0 = vec(f.get("UpperBound", EMPTY))
        lb0 = np.full(n, -np.inf) if lb0 is None else lb0
        ub0 = np.full(n, np.inf) if ub0 is None else ub0
        best = None
        for r in range(n + 1):
            for I in itertools.combinations(range(n), r):
                Iset = set(I)
                g = copy_f(f)
                g["ConditionalBudgetThreshold"] = EMPTY
                g["ConditionalUpperBudget"] = EMPTY
                lb = lb0.copy()
                ub = ub0.copy()
                ok = True
                for i in range(n):
                    if i in Iset:
                        lb[i] = max(lb[i], alpha[i])
                    else:
                        ub[i] = min(ub[i], alpha[i])
                    if lb[i] > ub[i] + 1e-12:
                        ok = False
                if not ok:
                    continue
                g["LowerBound"] = lb.reshape(-1, 1)
                g["UpperBound"] = ub.reshape(-1, 1)
                if I:
                    row = np.zeros((1, n))
                    row[0, list(I)] = 1.0
                    g = materialize(g)
                    old_a = g.get("AInequality", EMPTY)
                    old_b = g.get("bInequality", EMPTY)
                    if is_empty(old_a):
                        g["AInequality"] = row
                        g["bInequality"] = np.array([[beta]])
                    else:
                        g["AInequality"] = np.vstack(
                            [np.asarray(old_a, dtype=float), row])
                        g["bInequality"] = np.vstack(
                            [np.asarray(old_b, dtype=float)
                             .reshape(-1, 1), [[beta]]])
                try:
                    w = solve_mode(it, name, g, mode, target)
                except EvalError:
                    continue
                # راستی‌آزمایی بودجهٔ مشروط با تعریف مستند
                above = w >= alpha - 1e-9
                if np.sum(w[above]) > beta + 1e-7:
                    continue
                if mode == "coord":
                    sc = target[1] * w[target[0]]
                else:
                    sc = _score(it, f, mode, w)
                if best is None or sc < best[0] - 1e-12:
                    best = (sc, w)
        if best is None:
            err(name, "مسئله با بودجهٔ مشروط شدنی نیست")
        return best[1]

    def _model(f):
        g = materialize(f)
        n = _n_assets(g)
        cls = g["Class"]
        if cls == "Portfolio":
            mu = vec(g.get("AssetMean", EMPTY))
            S = None
        else:
            S = np.asarray(g.get("Scenarios", EMPTY), dtype=float)
            mu = S.mean(axis=0) if S.size else None
        lb = vec(g.get("LowerBound", EMPTY))
        ub = vec(g.get("UpperBound", EMPTY))
        lb = np.full(n, -np.inf) if lb is None else lb
        ub = np.full(n, np.inf) if ub is None else ub
        bt = g.get("BoundType", EMPTY)
        cond_bt = isinstance(bt, str) and bt.lower().startswith("c")
        init = vec(g.get("InitPort", EMPTY))
        init = np.zeros(n) if init is None else init
        buy_c = vec(g.get("BuyCost", EMPTY))
        sell_c = vec(g.get("SellCost", EMPTY))
        buy_c = np.zeros(n) if buy_c is None else buy_c
        sell_c = np.zeros(n) if sell_c is None else sell_c
        if buy_c.size == 1:
            buy_c = np.full(n, buy_c[0])
        if sell_c.size == 1:
            sell_c = np.full(n, sell_c[0])
        return g, n, mu, S, lb, ub, cond_bt, init, buy_c, sell_c

    def _solve_milp(it, name, f, mode, target):
        from scipy.optimize import (Bounds, LinearConstraint, milp)
        (g, n, mu, S, lb, ub, cond_bt, init, buy_c,
         sell_c) = _model(f)
        cls = g["Class"]
        if mu is None or mu.size != n:
            err(name, "میانگین دارایی یا سناریو تنظیم نشده است")
        if np.any(buy_c < 0) or np.any(sell_c < 0):
            err(name, "هزینهٔ منفی در مسیر MILP پشتیبانی نمی‌شود")
        lo_b = num(g.get("LowerBudget", EMPTY))
        hi_b = num(g.get("UpperBudget", EMPTY))
        lo_b = -np.inf if lo_b is None else lo_b
        hi_b = np.inf if hi_b is None else hi_b
        turnover = num(g.get("Turnover", EMPTY))
        buy_to = num(g.get("BuyTurnover", EMPTY))
        sell_to = num(g.get("SellTurnover", EMPTY))
        need_bs = (turnover is not None or buy_to is not None
                   or sell_to is not None or np.any(buy_c)
                   or np.any(sell_c))
        mn = num(g.get("MinNumAssets", EMPTY))
        mx = num(g.get("MaxNumAssets", EMPTY))
        need_z = cond_bt or mn is not None or mx is not None
        # متغیرها: w | buy sell | z | ریسک کمکی | y s (مشروط)
        idx = {}
        bounds_lo = []
        bounds_hi = []
        integrality = []

        def add_var(key, lo, hi, integer=0):
            idx[key] = len(bounds_lo)
            bounds_lo.append(lo)
            bounds_hi.append(hi)
            integrality.append(integer)

        for i in range(n):
            if cond_bt:
                add_var(("w", i), min(0.0, lb[i]), max(0.0, ub[i]))
            else:
                add_var(("w", i), lb[i], ub[i])
        if need_bs:
            for i in range(n):
                add_var(("buy", i), 0.0, np.inf)
            for i in range(n):
                add_var(("sell", i), 0.0, np.inf)
        if need_z:
            for i in range(n):
                add_var(("z", i), 0.0, 1.0, 1)
        T = 0
        if cls == "PortfolioCVaR":
            T = S.shape[0]
            add_var(("t", 0), -np.inf, np.inf)
            for t in range(T):
                add_var(("u", t), 0.0, np.inf)
        elif cls == "PortfolioMAD":
            T = S.shape[0]
            for t in range(T):
                add_var(("d", t), 0.0, np.inf)
        cond = has_cond(g)
        alpha = beta = None
        if cond:
            if np.any(lb < 0):
                err(name, "بودجهٔ مشروط با کران پایین منفی در مسیر "
                          "MILP پشتیبانی نمی‌شود")
            alpha = vec(g["ConditionalBudgetThreshold"])
            if alpha.size == 1:
                alpha = np.full(n, alpha[0])
            beta = num(g["ConditionalUpperBudget"])
            for i in range(n):
                add_var(("y", i), 0.0, 1.0, 1)
                add_var(("s", i), 0.0, np.inf)
        nv = len(bounds_lo)
        rows = []
        rlo = []
        rhi = []

        def row(coefs, lo, hi):
            r = np.zeros(nv)
            for k, v in coefs.items():
                r[idx[k]] = v
            rows.append(r)
            rlo.append(lo)
            rhi.append(hi)

        row({("w", i): 1.0 for i in range(n)}, lo_b, hi_b)
        Aeq = g.get("AEquality", EMPTY)
        if not is_empty(Aeq):
            Aeq = np.asarray(Aeq, dtype=float)
            beq = np.asarray(g["bEquality"], dtype=float).ravel()
            for r in range(Aeq.shape[0]):
                row({("w", i): Aeq[r, i] for i in range(n)
                     if Aeq[r, i]}, beq[r], beq[r])
        Aiq = g.get("AInequality", EMPTY)
        if not is_empty(Aiq):
            Aiq = np.asarray(Aiq, dtype=float)
            biq = np.asarray(g["bInequality"], dtype=float).ravel()
            for r in range(Aiq.shape[0]):
                row({("w", i): Aiq[r, i] for i in range(n)
                     if Aiq[r, i]}, -np.inf, biq[r])
        if need_bs:
            for i in range(n):
                row({("buy", i): 1.0, ("w", i): -1.0},
                    -init[i], np.inf)
                row({("sell", i): 1.0, ("w", i): 1.0},
                    init[i], np.inf)
            if turnover is not None:
                row({**{("buy", i): 1.0 for i in range(n)},
                     **{("sell", i): 1.0 for i in range(n)}},
                    -np.inf, turnover)
            if buy_to is not None:
                row({("buy", i): 1.0 for i in range(n)},
                    -np.inf, buy_to)
            if sell_to is not None:
                row({("sell", i): 1.0 for i in range(n)},
                    -np.inf, sell_to)
        if need_z:
            for i in range(n):
                M = max(abs(lb[i]) if np.isfinite(lb[i]) else 0.0,
                        abs(ub[i]) if np.isfinite(ub[i]) else 0.0,
                        abs(hi_b) if np.isfinite(hi_b) else 0.0)
                if M == 0:
                    err(name, "کران متناهی برای پیوند کاردینالیته "
                              "لازم است")
                if cond_bt:
                    row({("w", i): 1.0, ("z", i): -ub[i]
                         if np.isfinite(ub[i]) else -M},
                        -np.inf, 0.0)
                    row({("w", i): -1.0, ("z", i): lb[i]
                         if np.isfinite(lb[i]) else -M},
                        -np.inf, 0.0)
                else:
                    row({("w", i): 1.0, ("z", i): -M},
                        -np.inf, 0.0)
                    row({("w", i): -1.0, ("z", i): -M},
                        -np.inf, 0.0)
            row({("z", i): 1.0 for i in range(n)},
                0 if mn is None else mn,
                n if mx is None else mx)
        if cond:
            for i in range(n):
                if not np.isfinite(alpha[i]):
                    row({("y", i): 1.0}, 0.0, 0.0)
                    row({("s", i): 1.0}, 0.0, 0.0)
                    continue
                M = (ub[i] if np.isfinite(ub[i])
                     else (hi_b if np.isfinite(hi_b) else None))
                if M is None:
                    err(name, "کران متناهی برای بودجهٔ مشروط لازم است")
                row({("w", i): 1.0, ("y", i): -(M - alpha[i])},
                    -np.inf, alpha[i])
                row({("s", i): 1.0, ("w", i): -1.0},
                    -np.inf, 0.0)
                row({("s", i): 1.0, ("y", i): -M}, -np.inf, 0.0)
                row({("s", i): 1.0, ("w", i): -1.0,
                     ("y", i): M}, -np.inf, M)
            row({("s", i): 1.0 for i in range(n)}, -np.inf, beta)
        # عبارت بازده خالص و ریسک
        ret_c = np.zeros(nv)
        for i in range(n):
            ret_c[idx[("w", i)]] = mu[i]
            if need_bs:
                ret_c[idx[("buy", i)]] = -buy_c[i]
                ret_c[idx[("sell", i)]] = -sell_c[i]
        risk_c = np.zeros(nv)
        if cls == "PortfolioCVaR":
            a_lvl = num(g["ProbabilityLevel"])
            risk_c[idx[("t", 0)]] = 1.0
            for t in range(T):
                risk_c[idx[("u", t)]] = 1.0 / ((1.0 - a_lvl) * T)
                coefs = {("u", t): 1.0, ("t", 0): 1.0}
                for i in range(n):
                    if S[t, i]:
                        coefs[("w", i)] = S[t, i]
                row(coefs, 0.0, np.inf)
        elif cls == "PortfolioMAD":
            dev = S - mu[None, :]
            for t in range(T):
                risk_c[idx[("d", t)]] = 1.0 / T
                c1 = {("d", t): 1.0}
                c2 = {("d", t): 1.0}
                for i in range(n):
                    if dev[t, i]:
                        c1[("w", i)] = -dev[t, i]
                        c2[("w", i)] = dev[t, i]
                row(c1, 0.0, np.inf)
                row(c2, 0.0, np.inf)
        if mode == "minrisk_ret":
            rows.append(ret_c.copy())
            rlo.append(target)
            rhi.append(np.inf)
            obj = risk_c
        elif mode == "maxreturn_risk":
            rows.append(risk_c.copy())
            rlo.append(-np.inf)
            rhi.append(target)
            obj = -ret_c
        elif mode == "minrisk":
            obj = risk_c
        elif mode == "maxreturn":
            obj = -ret_c
        elif mode == "coord":
            obj = np.zeros(nv)
            obj[idx[("w", target[0])]] = target[1]
        else:
            err(name, "حالت حل ناشناخته")
        res = milp(obj, integrality=np.array(integrality),
                   bounds=Bounds(np.array(bounds_lo),
                                 np.array(bounds_hi)),
                   constraints=LinearConstraint(
                       np.vstack(rows), np.array(rlo),
                       np.array(rhi)))
        if not res.success or res.x is None:
            err(name, "مسئله شدنی نیست یا حل‌گر MILP ناکام ماند")
        w = np.array([res.x[idx[("w", i)]] for i in range(n)])
        w[np.abs(w) < 1e-12] = 0.0
        return w

    def _solve_local(it, name, f, mode, target):
        """Portfolio کاردینالیتهٔ بزرگ: جست‌وجوی محلی تکیه‌گاه."""
        (g, n, mu, S, lb, ub, cond_bt, init, buy_c,
         sell_c) = _model(f)
        mn = num(g.get("MinNumAssets", EMPTY))
        mx = num(g.get("MaxNumAssets", EMPTY))
        mn = 0 if mn is None else int(mn)
        mx = n if mx is None else int(mx)
        evals = [0]

        def evaluate(support):
            evals[0] += 1
            h = copy_f(g)
            h["MinNumAssets"] = EMPTY
            h["MaxNumAssets"] = EMPTY
            h["BoundType"] = "Simple"
            lbh = lb.copy()
            ubh = ub.copy()
            for i in range(n):
                if i not in support:
                    lbh[i] = 0.0
                    ubh[i] = 0.0
            h["LowerBound"] = lbh.reshape(-1, 1)
            h["UpperBound"] = ubh.reshape(-1, 1)
            try:
                w = _delegate_mode(it, name, h, mode, target)
            except EvalError:
                return None, np.inf
            if np.sum(np.abs(w) > 1e-9) < mn:
                return None, np.inf
            return w, _score(it, f, mode, w)

        starts = []
        try:
            relax = _delegate_mode(it, name,
                                   {**copy_f(g),
                                    "MinNumAssets": EMPTY,
                                    "MaxNumAssets": EMPTY,
                                    "BoundType": "Simple"},
                                   mode, target)
            starts.append(set(np.argsort(-np.abs(relax))[:mx]
                              .tolist()))
        except EvalError:
            pass
        if mu is not None:
            starts.append(set(np.argsort(-mu)[:mx].tolist()))
            diag = np.diag(np.asarray(g["AssetCovar"], dtype=float))
            starts.append(set(np.argsort(diag)[:mx].tolist()))
        best = None
        for sup in starts:
            if len(sup) < mn:
                sup = set(list(sup) + [i for i in range(n)
                                       if i not in sup][:mn - len(sup)])
            w, sc = evaluate(sup)
            if w is not None and (best is None or sc < best[0]):
                best = (sc, set(sup), w)
        if best is None:
            err(name, "مسئله شدنی نیست")
        improved = True
        while improved and evals[0] < 600:
            improved = False
            sup = best[1]
            cands = []
            for out_i in sorted(sup):
                for in_i in range(n):
                    if in_i not in sup:
                        cands.append((sup - {out_i}) | {in_i})
            if len(sup) < mx:
                for in_i in range(n):
                    if in_i not in sup:
                        cands.append(sup | {in_i})
            if len(sup) > mn:
                for out_i in sorted(sup):
                    cands.append(sup - {out_i})
            for cand in cands:
                if evals[0] >= 600:
                    break
                w, sc = evaluate(cand)
                if w is not None and sc < best[0] - 1e-12:
                    best = (sc, set(cand), w)
                    improved = True
                    break
        return best[2]

    # ---------- برآوردگرها ----------
    def is_special(f):
        return (has_group(f) or has_cond(f) or card_large(f)
                or not is_empty(f.get("TrackingError", EMPTY)))

    def _buy_sell(f, W):
        n = W.shape[0]
        init = vec(f.get("InitPort", EMPTY))
        init = np.zeros(n) if init is None else init
        d = W - init[:, None]
        return np.maximum(d, 0), np.maximum(-d, 0)

    def _frontier_out(it, f, W):
        pbuy, psell = _buy_sell(f, W)
        return multi_out(it, [W, pbuy, psell])

    def b_frontier(it, a):
        name = "estimateFrontier"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        if not is_special(f):
            guard_level(name, f)
            return call_orig(name, it, a, it._nout_stack[-1])
        num = 10
        if len(a) >= 2:
            num = int(num_(a[1]))
            if num < 1:
                err(name, "NumPorts مثبت باشد")
        wmin = solve_mode(it, name, f, "minrisk")
        if num == 1:
            return _frontier_out(it, f, wmin.reshape(-1, 1))
        wmax = solve_mode(it, name, f, "maxreturn")
        _, rets = risk_return(it, f, np.column_stack([wmin, wmax]))
        targets = np.linspace(rets[0], rets[1], num)
        cols = []
        for t in targets:
            cols.append(solve_mode(it, name, f, "minrisk_ret",
                                   float(t)))
        return _frontier_out(it, f, np.column_stack(cols))

    def num_(v):
        x = num(v)
        if x is None:
            err("estimateFrontier", "عدد می‌خواهد")
        return x

    def b_by_return(it, a):
        name = "estimateFrontierByReturn"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        if not is_special(f):
            guard_level(name, f)
            return call_orig(name, it, a, it._nout_stack[-1])
        targets = vec(a[1])
        cols = [solve_mode(it, name, f, "minrisk_ret", float(t))
                for t in targets]
        return _frontier_out(it, f, np.column_stack(cols))

    def b_by_risk(it, a):
        name = "estimateFrontierByRisk"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        if not is_special(f):
            guard_level(name, f)
            return call_orig(name, it, a, it._nout_stack[-1])
        targets = vec(a[1])
        cols = []
        for t in targets:
            if f["Class"] != "Portfolio":
                cols.append(solve_mode(it, name, f,
                                       "maxreturn_risk", float(t)))
                continue
            wmin = solve_mode(it, name, f, "minrisk")
            wmax = solve_mode(it, name, f, "maxreturn")
            risks, rets = risk_return(
                it, f, np.column_stack([wmin, wmax]))
            if t < risks[0] - 1e-10:
                err(name, "ریسک هدف از کمینهٔ ریسک مرز کمتر است")
            if t >= risks[1]:
                cols.append(wmax)
                continue
            lo_r, hi_r = rets[0], rets[1]
            best = wmin
            for _ in range(50):
                mid = 0.5 * (lo_r + hi_r)
                w = solve_mode(it, name, f, "minrisk_ret", mid)
                rk, _ = risk_return(it, f, w.reshape(-1, 1))
                if rk[0] <= t:
                    best = w
                    lo_r = mid
                else:
                    hi_r = mid
            cols.append(best)
        return _frontier_out(it, f, np.column_stack(cols))

    def b_limits(it, a):
        name = "estimateFrontierLimits"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        if not is_special(f):
            guard_level(name, f)
            return call_orig(name, it, a, it._nout_stack[-1])
        choice = "Both"
        if len(a) >= 2:
            choice = (text_of(a[1]) or "").strip()
        if choice.lower() == "min":
            W = solve_mode(it, name, f, "minrisk").reshape(-1, 1)
        elif choice.lower() == "max":
            W = solve_mode(it, name, f, "maxreturn").reshape(-1, 1)
        elif choice.lower() == "both":
            W = np.column_stack([
                solve_mode(it, name, f, "minrisk"),
                solve_mode(it, name, f, "maxreturn")])
        else:
            err(name, "Choice از Both و Min و Max باشد")
        return _frontier_out(it, f, W)

    def b_bounds_est(it, a):
        name = "estimateBounds"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        if not is_special(f):
            return call_orig(name, it, a, it._nout_stack[-1])
        n = _n_assets(f)
        lb = np.empty(n)
        ub = np.empty(n)
        for i in range(n):
            lb[i] = solve_mode(it, name, f, "coord",
                               (i, 1.0))[i]
            ub[i] = solve_mode(it, name, f, "coord",
                               (i, -1.0))[i]
        return multi_out(it, [lb.reshape(-1, 1), ub.reshape(-1, 1)])

    def b_feasible(it, a):
        name = "checkFeasibility"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        out = call_orig(name, it, [wrap(materialize(f)), a[1]],
                        it._nout_stack[-1])
        ok = np.asarray(out, dtype=float).ravel().astype(bool)
        W = np.asarray(as_array(a[1]), dtype=float)
        if W.ndim == 1:
            W = W.reshape(-1, 1)
        if has_cond(f):
            alpha = vec(f["ConditionalBudgetThreshold"])
            if alpha.size == 1:
                alpha = np.full(W.shape[0], alpha[0])
            beta = num(f["ConditionalUpperBudget"])
            for j in range(W.shape[1]):
                above = W[:, j] >= alpha - 1e-9
                if np.sum(W[above, j]) > beta + 1e-8:
                    ok[j] = False
        if not is_empty(f.get("TrackingError", EMPTY)) \
                and not is_empty(f.get("TrackingPort", EMPTY)) \
                and f["Class"] == "Portfolio":
            te = num(f["TrackingError"])
            wt = vec(f["TrackingPort"])
            Sig = np.asarray(f["AssetCovar"], dtype=float)
            for j in range(W.shape[1]):
                d = W[:, j] - wt
                if float(d @ Sig @ d) > te * te + 1e-10:
                    ok[j] = False
        return ok.astype(float).reshape(1, -1)

    def make_guard_delegate(name):
        def fn(it, a):
            if not a or not is_port(a[0]):
                return call_orig(name, it, a, it._nout_stack[-1])
            f = fields_of(a[0])
            if name in ("estimatePortRisk", "estimatePortMoments",
                        "estimatePortVaR"):
                guard_level(name, f)
            return call_orig(name, it, a, it._nout_stack[-1])
        return fn

    def b_sharpe(it, a):
        name = "estimateMaxSharpeRatio"
        if not a or not is_port(a[0]):
            return call_orig(name, it, a, it._nout_stack[-1])
        f = port_arg(name, a[0])
        guard_level(name, f)
        guard_tracking(name, f)
        for k, v in name_value(name, a[1:], ["Method", "TolX"]).items():
            lk = k.lower()
            if lk == "method":
                if (text_of(v) or "").lower() not in (
                        "direct", "iterative"):
                    err(name, "Method از direct و iterative باشد")
            elif lk == "tolx":
                if num(v) is None or num(v) <= 0:
                    err(name, "TolX مثبت باشد")
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        rf = num(f.get("RiskFreeRate", EMPTY))
        rf = 0.0 if rf is None else rf
        wmax = solve_mode(it, name, f, "maxreturn")
        _, retmax = risk_return(it, f, wmax.reshape(-1, 1))
        if retmax[0] <= rf:
            # مستند: سبد بیشینهٔ بازده با شارپ منفی برمی‌گردد
            return _frontier_out(it, f, wmax.reshape(-1, 1))
        has_turn = not is_empty(f.get("Turnover", EMPTY)) \
            or not is_empty(f.get("BuyTurnover", EMPTY)) \
            or not is_empty(f.get("SellTurnover", EMPTY))
        bc = vec(f.get("BuyCost", EMPTY))
        sc_ = vec(f.get("SellCost", EMPTY))
        has_cost = (bc is not None and np.any(bc)) or \
            (sc_ is not None and np.any(sc_))
        if not (has_turn or has_cost or is_special(f)):
            return call_orig(name, it, [a[0]],
                             it._nout_stack[-1])
        wmin = solve_mode(it, name, f, "minrisk")
        _, retmin = risk_return(it, f, wmin.reshape(-1, 1))
        lo_t = max(retmin[0], rf + 1e-12)
        hi_t = retmax[0]

        def sharpe_at(t):
            w = solve_mode(it, name, f, "minrisk_ret", float(t))
            rk, rt = risk_return(it, f, w.reshape(-1, 1))
            if rk[0] <= 0:
                return (np.inf if rt[0] > rf else -np.inf), w
            return (rt[0] - rf) / rk[0], w

        grid = np.linspace(lo_t, hi_t, 41)
        vals = [sharpe_at(t) for t in grid]
        bi = int(np.argmax([v[0] for v in vals]))
        best = vals[bi]
        lo_b = grid[max(0, bi - 1)]
        hi_b = grid[min(len(grid) - 1, bi + 1)]
        for _ in range(40):
            m1 = lo_b + (hi_b - lo_b) / 3.0
            m2 = hi_b - (hi_b - lo_b) / 3.0
            v1 = sharpe_at(m1)
            v2 = sharpe_at(m2)
            if v1[0] > best[0]:
                best = v1
            if v2[0] > best[0]:
                best = v2
            if v1[0] < v2[0]:
                lo_b = m1
            else:
                hi_b = m2
        return _frontier_out(it, f, best[1].reshape(-1, 1))

    # ---------- نام‌های تازه: گروه و نسبت و بودجهٔ مشروط (D2) ----------
    def b_set_groups(it, a):
        name = "setGroups"
        f = port_arg(name, a[0])
        lo = a[2] if len(a) >= 3 else EMPTY
        hi = a[3] if len(a) >= 4 else EMPTY
        set_groups(name, f, a[1], lo, hi)
        return wrap(f)

    def b_add_groups(it, a):
        name = "addGroups"
        f = port_arg(name, a[0])
        lo = a[2] if len(a) >= 3 else EMPTY
        hi = a[3] if len(a) >= 4 else EMPTY
        set_groups(name, f, a[1], lo, hi, add=True)
        return wrap(f)

    def b_set_ratio(it, a):
        name = "setGroupRatio"
        f = port_arg(name, a[0])
        if len(a) < 4:
            err(name, "GroupA و GroupB و LowerRatio می‌خواهد")
        hi = a[4] if len(a) >= 5 else EMPTY
        set_ratio(name, f, a[1], a[2], a[3], hi)
        return wrap(f)

    def b_add_ratio(it, a):
        name = "addGroupRatio"
        f = port_arg(name, a[0])
        if len(a) < 4:
            err(name, "GroupA و GroupB و LowerRatio می‌خواهد")
        hi = a[4] if len(a) >= 5 else EMPTY
        set_ratio(name, f, a[1], a[2], a[3], hi, add=True)
        return wrap(f)

    def b_get_groups(it, a):
        f = port_arg("getGroups", a[0])
        return multi_out(it, [f.get("GroupMatrix", EMPTY),
                              f.get("LowerGroup", EMPTY),
                              f.get("UpperGroup", EMPTY)])

    def b_get_ratio(it, a):
        f = port_arg("getGroupRatio", a[0])
        return multi_out(it, [f.get("GroupA", EMPTY),
                              f.get("GroupB", EMPTY),
                              f.get("LowerRatio", EMPTY),
                              f.get("UpperRatio", EMPTY)])

    def b_set_conditional(it, a):
        name = "setConditionalBudget"
        f = port_arg(name, a[0])
        if len(a) < 3:
            err(name, "ConditionalBudgetThreshold و "
                      "ConditionalUpperBudget می‌خواهد")
        set_conditional(name, f, a[1], a[2])
        return wrap(f)

    # ---------- شبیه‌سازی سناریو (D3) ----------
    def _simulate(it, name, f, mu, C, nscen):
        scen = call_orig("mvnrnd", it,
                         [np.asarray(mu, dtype=float).reshape(1, -1),
                          np.asarray(C, dtype=float),
                          np.array([[float(nscen)]])])
        out = call_orig("setScenarios", it, [wrap(f), scen])
        nf = copy_f(fields_of(out))
        for k in EXTRA_FIELDS:
            if k in f:
                nf[k] = f[k]
        return wrap(nf)

    def b_sim_moments(it, a):
        name = "simulateNormalScenariosByMoments"
        f = port_arg(name, a[0],
                     kinds=("PortfolioCVaR", "PortfolioMAD"))
        if len(a) < 4:
            err(name, "AssetMean و AssetCovar و NumScenarios "
                      "می‌خواهد")
        mu = vec(a[1])
        C = np.asarray(as_array(a[2]), dtype=float)
        nscen = int(num(a[3]))
        if nscen < 1 or C.shape != (mu.size, mu.size):
            err(name, "بعد میانگین و کوواریانس و شمار سناریو "
                      "نمی‌خواند")
        return _simulate(it, name, f, mu, C, nscen)

    def b_sim_data(it, a):
        name = "simulateNormalScenariosByData"
        f = port_arg(name, a[0],
                     kinds=("PortfolioCVaR", "PortfolioMAD"))
        if len(a) < 3:
            err(name, "داده و NumScenarios می‌خواهد")
        nscen = int(num(a[2]))
        if nscen < 1:
            err(name, "NumScenarios مثبت باشد")
        opts = name_value(name, a[3:], ["DataFormat", "MissingData", "GetAssetList"]).items()
        X, missing = _data_moments(name, a[1], opts)
        if missing and np.any(~np.isfinite(X)):
            # خانه: میانگین و کوواریانس جفت‌کامل (ECM متلب نیست)
            mu = np.nanmean(X, axis=0)
            n = X.shape[1]
            C = np.zeros((n, n))
            for i in range(n):
                for j in range(n):
                    m = np.isfinite(X[:, i]) & np.isfinite(X[:, j])
                    if np.sum(m) < 2:
                        err(name, "دادهٔ جفت‌کامل کافی نیست")
                    C[i, j] = np.cov(X[m, i], X[m, j],
                                     ddof=1)[0, 1]
        else:
            mu = X.mean(axis=0)
            C = np.cov(X, rowvar=False, ddof=1)
            C = np.atleast_2d(C)
        return _simulate(it, name, f, mu, C, nscen)

    # ---------- افزودن قید و حل‌گر (D4) ----------
    def _add_linear(name, f, A, b, key_a, key_b):
        A = _mat(name, A, key_a)
        if A.size == 0:
            if not is_empty(b):
                err(name, key_a + " و " + key_b
                    + " هر دو تهی یا هر دو پر باشند")
            return
        if is_empty(b):
            err(name, key_a + " و " + key_b
                + " هر دو تهی یا هر دو پر باشند")
        bv = vec(b)
        if bv.size == 1:
            bv = np.full(A.shape[0], bv[0])
        if bv.size != A.shape[0]:
            err(name, key_b + " به شمار سطرهای " + key_a + " باشد")
        _set_num_assets(name, f, A.shape[1])
        old_a = f.get(key_a, EMPTY)
        old_b = f.get(key_b, EMPTY)
        if is_empty(old_a):
            f[key_a] = A
            f[key_b] = bv.reshape(-1, 1)
        else:
            f[key_a] = np.vstack([np.asarray(old_a, dtype=float), A])
            f[key_b] = np.vstack(
                [np.asarray(old_b, dtype=float).reshape(-1, 1),
                 bv.reshape(-1, 1)])

    def b_add_equality(it, a):
        name = "addEquality"
        f = port_arg(name, a[0])
        _add_linear(name, f, a[1], a[2] if len(a) >= 3 else EMPTY,
                    "AEquality", "bEquality")
        return wrap(f)

    def b_add_inequality(it, a):
        name = "addInequality"
        f = port_arg(name, a[0])
        _add_linear(name, f, a[1], a[2] if len(a) >= 3 else EMPTY,
                    "AInequality", "bInequality")
        return wrap(f)

    def b_set_solver(it, a):
        name = "setSolver"
        f = port_arg(name, a[0])
        solver = text_of(a[1]) if len(a) >= 2 else None
        if solver is None:
            err(name, "نام حل‌گر متن باشد")
        _store_solver(name, f, solver, a[2:], minlp=False)
        return wrap(f)

    def b_set_solver_minlp(it, a):
        name = "setSolverMINLP"
        f = port_arg(name, a[0])
        solver = text_of(a[1]) if len(a) >= 2 else None
        if solver is None:
            err(name, "نام حل‌گر متن باشد")
        _store_solver(name, f, solver, a[2:], minlp=True)
        return wrap(f)

    def b_get_equality(it, a):
        f = port_arg("getEquality", a[0])
        return multi_out(it, [f.get("AEquality", EMPTY),
                              f.get("bEquality", EMPTY)])

    def b_get_inequality(it, a):
        f = port_arg("getInequality", a[0])
        return multi_out(it, [f.get("AInequality", EMPTY),
                              f.get("bInequality", EMPTY)])

    def b_get_one_way(it, a):
        f = port_arg("getOneWayTurnover", a[0])
        return multi_out(it, [f.get("BuyTurnover", EMPTY),
                              f.get("SellTurnover", EMPTY)])

    def b_set_tracking_port(it, a):
        name = "setTrackingPort"
        f = port_arg(name, a[0], kinds=("Portfolio",))
        if is_empty(a[1]):
            f["TrackingPort"] = EMPTY
        else:
            v = vec(a[1])
            _set_num_assets(name, f, v.size)
            f["TrackingPort"] = v.reshape(-1, 1)
        return wrap(f)

    def b_set_tracking_error(it, a):
        name = "setTrackingError"
        f = port_arg(name, a[0], kinds=("Portfolio",))
        if is_empty(a[1]):
            f["TrackingError"] = EMPTY
        else:
            v = num(a[1])
            if v is None or v < 0:
                err(name, "TrackingError نامنفی باشد")
            f["TrackingError"] = np.array([[v]])
        return wrap(f)

    # ---------- plotFrontier (D6) ----------
    def b_plot_frontier(it, a):
        name = "plotFrontier"
        f = port_arg(name, a[0])
        guard_level(name, f)
        rest = list(a[1:])
        # گزینهٔ Parent مستند است ولی خانه محور گرافیکی ندارد
        if len(rest) >= 2 and text_of(rest[-2]) is not None \
                and text_of(rest[-2]).lower() == "parent":
            err(name, "Parent در خانه پشتیبانی نمی‌شود؛ محور "
                      "گرافیکی نیست")
        if not rest:
            W = np.asarray(call_orig(
                "estimateFrontier", it, [a[0]], nout=1),
                dtype=float) if not is_special(f) else None
            if W is None:
                it._nout_stack.append(1)
                try:
                    out = b_frontier(it, [a[0]])
                finally:
                    it._nout_stack.pop()
                W = np.asarray(out, dtype=float)
            prsk, pret = risk_return(it, f, W)
        elif len(rest) == 1 and np.asarray(
                as_array(rest[0])).size == 1:
            it._nout_stack.append(1)
            try:
                out = b_frontier(it, [a[0], rest[0]])
            finally:
                it._nout_stack.pop()
            W = np.asarray(out, dtype=float)
            prsk, pret = risk_return(it, f, W)
        elif len(rest) == 1:
            W = np.asarray(as_array(rest[0]), dtype=float)
            if W.ndim == 1:
                W = W.reshape(-1, 1)
            prsk, pret = risk_return(it, f, W)
        elif len(rest) == 2:
            prsk = vec(rest[0])
            pret = vec(rest[1])
            if prsk.size != pret.size:
                err(name, "PortRisk و PortReturn هم‌اندازه باشند")
            order = np.argsort(prsk)
            prsk = prsk[order]
            pret = pret[order]
        else:
            err(name, "صورت فراخوانی مستند نیست")
        try:
            call_orig("plot", it,
                      [prsk.reshape(-1, 1), pret.reshape(-1, 1)])
        except Exception:
            pass
        return multi_out(it, [prsk.reshape(-1, 1),
                              pret.reshape(-1, 1)])

    # ---------- ثبت ----------
    MV = ("p=Portfolio('AssetMean',[0.1;0.2;0.15],"
          "'AssetCovar',diag([0.01 0.04 0.02]));"
          "p=setDefaultConstraints(p);")
    CV = ("p=PortfolioCVaR('Scenarios',"
          "[0.01 0.02;-0.01 0.03;0.02 -0.01;0 0.01],"
          "'ProbabilityLevel',0.95);p=setDefaultConstraints(p);")

    for cls in CLASSES:
        override(cls, make_ctor(cls),
                 "شیء کلاس‌دار؛ ویژگی گروهی و مشروط و میان‌برهای "
                 "mean و covar و budget و lb و ub پذیرفته می‌شود؛ "
                 "ProbabilityLevel پیش‌فرض تهی است")
    for nm in ("setAssetList", "setInitPort", "setAssetMoments",
               "setBounds", "setBudget", "setEquality",
               "setInequality", "setTurnover", "setMinMaxNumAssets",
               "setProbabilityLevel", "setScenarios"):
        override(nm, make_setter(nm),
                 "فیلدهای افزودهٔ شیء حفظ می‌شود")
    override("setDefaultConstraints", b_set_default,
             "NumAssets اختیاری با پیش‌فرض یک؛ UpperBound تهی "
             "می‌ماند، چنان‌که مستند است")
    override("getBounds", b_get_bounds,
             "کران تنظیم‌نشده تهی برمی‌گردد، چنان‌که مستند است")
    override("estimateAssetMoments", b_estimate_asset_moments,
             "MissingData پیش‌فرض نادرست است و سطرهای NaN حذف "
             "می‌شوند؛ DataFormat از returns و prices")
    override("setOneWayTurnover", b_set_one_way,
             "آرگومان سوم مستند InitPort است")
    override("setCosts", b_set_costs,
             "برای شیء سبد: setCosts(p,BuyCost,SellCost,InitPort,"
             "NumAssets)؛ هزینهٔ منفی مجاز است؛ برای costmap "
             "رفتار پیشین می‌ماند")
    override("getCosts", b_get_costs,
             "برای شیء سبد [BuyCost,SellCost]؛ برای costmap "
             "رفتار پیشین می‌ماند", arity=(-1, 2))
    override("estimateFrontier", b_frontier,
             "قید گروهی و مشروط و کاردینالیتهٔ بزرگ نیز حل می‌شود")
    override("estimateFrontierByReturn", b_by_return,
             "قید گروهی و مشروط و کاردینالیتهٔ بزرگ نیز حل می‌شود")
    override("estimateFrontierByRisk", b_by_risk,
             "قید گروهی و مشروط و کاردینالیتهٔ بزرگ نیز حل می‌شود")
    override("estimateFrontierLimits", b_limits,
             "قید گروهی و مشروط و کاردینالیتهٔ بزرگ نیز حل می‌شود")
    override("estimateBounds", b_bounds_est,
             "قید گروهی و مشروط و کاردینالیتهٔ بزرگ نیز حل می‌شود")
    override("checkFeasibility", b_feasible,
             "بودجهٔ مشروط و TrackingError نیز سنجیده می‌شود")
    override("estimateMaxSharpeRatio", b_sharpe,
             "Method و TolX پذیرفته می‌شود؛ با گردش و هزینه از "
             "جست‌وجوی مرز حل می‌شود؛ بازده بیشینه زیر نرخ بدون "
             "ریسک، سبد بیشینهٔ بازده را می‌دهد")
    for nm in ("estimatePortRisk", "estimatePortMoments",
               "estimatePortReturn", "estimatePortStd"):
        override(nm, make_guard_delegate(nm),
                 "ProbabilityLevel تنظیم‌نشده خطای نام‌دار می‌دهد")
    override("estimatePortVaR", make_guard_delegate(
        "estimatePortVaR"),
        "ProbabilityLevel تنظیم‌نشده خطای نام‌دار می‌دهد",
        example=CV + "s=estimatePortVaR(p,[0.5;0.5])")
    for nm, fn in (("class", b_class), ("isa", b_isa),
                   ("isobject", b_isobject),
                   ("properties", b_properties),
                   ("fieldnames", b_fieldnames),
                   ("methods", b_methods), ("disp", b_disp),
                   ("length", b_length), ("size", b_size),
                   ("isempty", b_isempty), ("get", b_get),
                   ("set", b_set)):
        if nm in ORIG:
            override(nm, fn, "برای اشیای سبد پروتکل شیء متلب؛ "
                             "برای دیگر ورودی‌ها رفتار پیشین")

    reg("setGroups", b_set_groups,
        "p = setGroups(p,GroupMatrix,LowerGroup,UpperGroup)\n"
        "قید گروهی: LowerGroup <= GroupMatrix*Port <= UpperGroup؛ "
        "کران تهی یعنی بی‌کران.\n"
        "مثال: " + MV + "p=setGroups(p,[1 1 0],[],0.8); "
        "[G,lo,hi]=getGroups(p); s=hi", (-1, 1))
    reg("addGroups", b_add_groups,
        "p = addGroups(p,GroupMatrix,LowerGroup,UpperGroup)\n"
        "ردیف‌های گروهی تازه بر قید موجود افزوده می‌شود؛ کران "
        "غایب با بی‌نهایت پر می‌شود.\n"
        "مثال: " + MV + "p=setGroups(p,[1 1 0],[],0.8); "
        "p=addGroups(p,[0 1 1],0.2); s=p.UpperGroup(2)", (-1, 1))
    reg("setGroupRatio", b_set_ratio,
        "p = setGroupRatio(p,GroupA,GroupB,LowerRatio,UpperRatio)\n"
        "قید نسبت گروهی: (GroupB*Port).*LowerRatio <= GroupA*Port "
        "<= (GroupB*Port).*UpperRatio.\n"
        "مثال: " + MV + "p=setGroupRatio(p,[1 0 0],[0 1 1],[],0.5); "
        "s=p.UpperRatio", (-1, 1))
    reg("addGroupRatio", b_add_ratio,
        "p = addGroupRatio(p,GroupA,GroupB,LowerRatio,UpperRatio)\n"
        "ردیف‌های نسبت گروهی تازه افزوده می‌شود.\n"
        "مثال: " + MV + "p=setGroupRatio(p,[1 0 0],[0 1 1],[],0.5); "
        "p=addGroupRatio(p,[0 1 0],[1 0 1],0.2); "
        "s=p.LowerRatio(2)", (-1, 1))
    reg("getGroups", b_get_groups,
        "[GroupMatrix,LowerGroup,UpperGroup] = getGroups(p)\n"
        "قید گروهی ذخیره‌شده را برمی‌گرداند.\n"
        "مثال: " + MV + "p=setGroups(p,[1 1 0],[],0.8); "
        "[G,lo,hi]=getGroups(p); s=G(1,2)", (-1, 3))
    reg("getGroupRatio", b_get_ratio,
        "[GroupA,GroupB,LowerRatio,UpperRatio] = getGroupRatio(p)\n"
        "قید نسبت گروهی ذخیره‌شده را برمی‌گرداند.\n"
        "مثال: " + MV + "p=setGroupRatio(p,[1 0 0],[0 1 1],[],0.5); "
        "[A,B,lo,hi]=getGroupRatio(p); s=hi", (-1, 4))
    reg("setConditionalBudget", b_set_conditional,
        "p = setConditionalBudget(p,ConditionalBudgetThreshold,"
        "ConditionalUpperBudget)\n"
        "مجموع وزن دارایی‌هایی که وزنشان به آستانه می‌رسد یا از آن "
        "می‌گذرد از سقف نمی‌گذرد.\n"
        "مثال: " + MV + "p=setConditionalBudget(p,0.1,0.6); "
        "s=p.ConditionalUpperBudget", (-1, 1))
    reg("simulateNormalScenariosByMoments", b_sim_moments,
        "p = simulateNormalScenariosByMoments(p,AssetMean,"
        "AssetCovar,NumScenarios)\n"
        "سناریوی نرمال چندمتغیره از میانگین و کوواریانس برای "
        "PortfolioCVaR و PortfolioMAD؛ با rng بذرپذیر است.\n"
        "مثال: rng(1); p=PortfolioCVaR(); "
        "p=simulateNormalScenariosByMoments(p,[0.05;0.1],"
        "diag([0.01 0.02]),100); s=p.NumScenarios", (-1, 1))
    reg("simulateNormalScenariosByData", b_sim_data,
        "p = simulateNormalScenariosByData(p,AssetReturns,"
        "NumScenarios,Name,Value)\n"
        "میانگین و کوواریانس از داده برآورد و سناریوی نرمال ساخته "
        "می‌شود؛ DataFormat و MissingData و GetAssetList.\n"
        "مثال: rng(1); p=PortfolioMAD(); "
        "p=simulateNormalScenariosByData(p,"
        "[0.01 0.02;-0.01 0.03;0.02 -0.01;0 0.01],100); "
        "s=p.NumScenarios", (-1, 1))
    reg("addEquality", b_add_equality,
        "p = addEquality(p,AEquality,bEquality)\n"
        "ردیف‌های تساوی تازه بر قید موجود افزوده می‌شود.\n"
        "مثال: " + MV + "p=setEquality(p,[1 0 0],0.2); "
        "p=addEquality(p,[0 1 0],0.3); [A,b]=getEquality(p); "
        "s=b(2)", (-1, 1))
    reg("addInequality", b_add_inequality,
        "p = addInequality(p,AInequality,bInequality)\n"
        "ردیف‌های نابرابری تازه بر قید موجود افزوده می‌شود.\n"
        "مثال: " + MV + "p=addInequality(p,[1 1 0],0.8); "
        "[A,b]=getInequality(p); s=b", (-1, 1))
    reg("setSolver", b_set_solver,
        "p = setSolver(p,solverType,Name,Value)\n"
        "حل‌گر مستند هر کلاس برگزیده و گزینه‌ها در solverType و "
        "solverOptions ذخیره می‌شود.\n"
        "مثال: " + CV + "p=setSolver(p,'TrustRegionCP'); "
        "s=p.solverType", (-1, 1))
    reg("setSolverMINLP", b_set_solver_minlp,
        "p = setSolverMINLP(p,solverTypeMINLP,Name,Value)\n"
        "حل‌گر MINLP از OuterApproximation و ExtendedCP و "
        "TrustRegionCP برگزیده و ذخیره می‌شود.\n"
        "مثال: " + MV + "p=setSolverMINLP(p,'OuterApproximation'); "
        "s=p.solverTypeMINLP", (-1, 1))
    reg("getEquality", b_get_equality,
        "[AEquality,bEquality] = getEquality(p)\n"
        "ماتریس‌های قید تساوی را برمی‌گرداند.\n"
        "مثال: " + MV + "p=setEquality(p,[1 1 0],0.5); "
        "[A,b]=getEquality(p); s=b", (-1, 2))
    reg("getInequality", b_get_inequality,
        "[AInequality,bInequality] = getInequality(p)\n"
        "ماتریس‌های قید نابرابری را برمی‌گرداند.\n"
        "مثال: " + MV + "p=setInequality(p,[1 1 0],0.8); "
        "[A,b]=getInequality(p); s=b", (-1, 2))
    reg("getOneWayTurnover", b_get_one_way,
        "[BuyTurnover,SellTurnover] = getOneWayTurnover(p)\n"
        "قید گردش یک‌سویه را برمی‌گرداند.\n"
        "مثال: " + MV + "p=setOneWayTurnover(p,1.3,0.3,0); "
        "[b,sell]=getOneWayTurnover(p); s=b", (-1, 2))
    reg("setTrackingPort", b_set_tracking_port,
        "p = setTrackingPort(p,TrackingPort)\n"
        "سبد مرجع خطای ردیابی را می‌نشاند.\n"
        "مثال: " + MV + "p=setTrackingPort(p,[0.5;0.3;0.2]); "
        "s=p.TrackingPort(1)", (-1, 1))
    reg("setTrackingError", b_set_tracking_error,
        "p = setTrackingError(p,TrackingError)\n"
        "سقف خطای ردیابی را می‌نشاند.\n"
        "مثال: " + MV + "p=setTrackingError(p,0.05); "
        "s=p.TrackingError", (-1, 1))
    reg("plotFrontier", b_plot_frontier,
        "[prsk,pret] = plotFrontier(p,NumPorts)\n"
        "مرز کارا را می‌کشد و ریسک و بازده سبدها را برمی‌گرداند؛ "
        "صورت‌های PortWeights و PortRisk و PortReturn نیز هست.\n"
        "مثال: " + MV + "[prsk,pret]=plotFrontier(p,5); "
        "s=numel(prsk)", (-1, 2))
    return S
