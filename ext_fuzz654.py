"""گام ۶۵۴ — هستهٔ محاسباتی Fuzzy Logic Toolbox (بخش دوم).

پوشش پیشین (گام‌های ۴۱۰/۴۱۳/۵۱۰/۵۱۳) نام‌های اصلی را
داشت: mamfis و sugfis و addInput و addMF و addRule و
evalfis و توابع عضویت و defuzz و getfis و setfis و
showfis و plotmf و gensurf و evalmf و anfis و genfis و
readfis و writeFIS و convertToType2 و fcm و subclust.
در آغاز این لاین builtin=5155 بود و ۲۴ نام مستند زیر با
مفسر غایب راستی‌آزمایی شد و اینجا ساخته می‌شود:
mf2mf و probor و fuzarith و newfis و genfis1 و genfis2
و genfis3 و evalfisOptions و gensurfOptions و
tunefisOptions و tunefis و getTunableSettings و
setTunable و fistree و convertToStruct و convertfis و
plotfis و fuzzy و mfedit و ruleedit و ruleview و
surfview و anfisedit و findcluster.
قراردادها از فهرست توابع Fuzzy Logic Toolbox در
MathWorks و صفحه‌های رسمی هر تابع؛ نمایش FIS همان
ساختار گام‌های پیشین است تا با evalfis موجود کار کند.
انحراف‌ها D1 تا D8 در fuzz654-fa.md. ثبت با glob خودکار
ext_*.py؛ mr.py دست نخورد و هیچ نام موجودی override
نمی‌شود.
"""
import copy
import math

FIS_FIELDS = ["Name", "Type", "AndMethod", "OrMethod",
              "ImpMethod", "AggMethod",
              "DefuzzificationMethod", "Inputs", "Outputs",
              "Rules"]
VAR_FIELDS = ["Name", "Range", "MembershipFunctions"]
MF_FIELDS = ["Name", "Type", "Parameters"]
RULE_FIELDS = ["Antecedent", "Consequent", "Weight",
               "Connection"]


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "Fuzzy Logic"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def struct(d):
        d = {k: (one(v) if isinstance(v, (int, float))
                 and not isinstance(v, bool) else v)
             for k, v in d.items()}
        return StructArray(list(d.keys()), [[d]])

    def struct_list(fields, dicts):
        if not dicts:
            return StructArray(fields, [[]])
        return StructArray(fields, [[dict(d) for d in dicts]])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        return t.strip()

    def num_mat(name, v, what="ورودی"):
        if isinstance(v, (CellArray, StructArray,
                          StringArray)) or text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است")
        a = np.asarray(as_array(v), dtype=float)
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی است")
        return a

    def num_vec(name, v, what="ورودی"):
        return num_mat(name, v, what).ravel()

    def scalar(name, v, what="ورودی"):
        a = num_vec(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a[0])

    def nv_pairs(name, args):
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    # ---------- FIS struct helpers ----------
    def is_fis(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and set(FIS_FIELDS) <= set(v.fields)

    def fis_of(name, v):
        if not is_fis(v):
            err(name, "fis ساختار FIS است (mamfis/sugfis)")
        return copy.deepcopy(v.data[0][0])

    def fis_struct(d):
        return StructArray(FIS_FIELDS, [[d]])

    def vars_of(d, key):
        sa = d[key]
        return [dict(x) for row in sa.data for x in row]

    def mfs_of(var):
        sa = var["MembershipFunctions"]
        return [dict(x) for row in sa.data for x in row]

    def rules_of(d):
        sa = d["Rules"]
        return [dict(x) for row in sa.data for x in row]

    def empty_fis(name, ftype, andm, orm, imp, agg, defuzz):
        return fis_struct({
            "Name": name, "Type": ftype, "AndMethod": andm,
            "OrMethod": orm, "ImpMethod": imp,
            "AggMethod": agg,
            "DefuzzificationMethod": defuzz,
            "Inputs": struct_list(VAR_FIELDS, []),
            "Outputs": struct_list(VAR_FIELDS, []),
            "Rules": struct_list(RULE_FIELDS, [])})

    # ---------- probor / fuzarith / mf2mf ----------
    def b_probor(it, a):
        name = "probor"
        if len(a) != 2:
            err(name, "probor(a,b)")
        x = num_mat(name, a[0], "a")
        y = num_mat(name, a[1], "b")
        try:
            # documented: probor(a,b) = a + b - a*b
            return x + y - x * y
        except ValueError:
            err(name, "ابعاد a و b ناسازگار است")

    def b_fuzarith(it, a):
        name = "fuzarith"
        if len(a) != 4:
            err(name, "fuzarith(x,mf1,mf2,operator)")
        x = num_vec(name, a[0], "x")
        m1 = num_vec(name, a[1], "mf1")
        m2 = num_vec(name, a[2], "mf2")
        op = text_arg(name, a[3], "operator").lower()
        if op not in ("sum", "sub", "prod", "div"):
            err(name, "operator یکی از sum/sub/prod/div است")
        if not (x.size == m1.size == m2.size) or x.size < 2:
            err(name, "x و mf1 و mf2 هم‌اندازه‌اند")
        if np.any(np.diff(x) <= 0):
            err(name, "x صعودی است")
        # alpha-cut (extension principle): for every height
        # level present in either MF, the result cut is the
        # interval arithmetic of the two operand cuts.
        levels = sorted(set(np.round(
            np.concatenate([m1, m2]), 12)) - {0.0})
        y = np.zeros_like(x)
        for h in levels:
            if h <= 0:
                continue
            s1 = x[m1 >= h - 1e-12]
            s2 = x[m2 >= h - 1e-12]
            if s1.size == 0 or s2.size == 0:
                continue
            lo1, hi1 = s1.min(), s1.max()
            lo2, hi2 = s2.min(), s2.max()
            if op == "sum":
                lo, hi = lo1 + lo2, hi1 + hi2
            elif op == "sub":
                lo, hi = lo1 - hi2, hi1 - lo2
            elif op == "prod":
                cs = [lo1 * lo2, lo1 * hi2, hi1 * lo2,
                      hi1 * hi2]
                lo, hi = min(cs), max(cs)
            else:
                if lo2 <= 0 <= hi2:
                    err(name, "تقسیم بر بازهٔ شامل صفر")
                cs = [lo1 / lo2, lo1 / hi2, hi1 / lo2,
                      hi1 / hi2]
                lo, hi = min(cs), max(cs)
            y[(x >= lo - 1e-12) & (x <= hi + 1e-12)] = \
                np.maximum(
                    y[(x >= lo - 1e-12) & (x <= hi + 1e-12)], h)
        return y.reshape(np.asarray(as_array(a[0])).shape
                         if np.asarray(as_array(a[0])).ndim
                         else (1, -1))

    # mf2mf: match centre and half-height half-width w.
    # trimf half height at a+(b-a)/2 and c-(c-b)/2;
    # trapmf at a+(b-a)/2 and d-(d-c)/2; gaussmf at
    # c +/- sigma*sqrt(2*ln2); gbellmf at c +/- a.
    def mf_centre_width(name, p, typ):
        if typ == "trimf":
            if len(p) != 3:
                err(name, "trimf سه پارامتر دارد")
            return p[1], (p[2] - p[0]) / 4.0
        if typ == "trapmf":
            if len(p) != 4:
                err(name, "trapmf چهار پارامتر دارد")
            lo = p[0] + (p[1] - p[0]) / 2.0
            hi = p[3] - (p[3] - p[2]) / 2.0
            return (p[1] + p[2]) / 2.0, (hi - lo) / 2.0
        if typ == "gaussmf":
            if len(p) != 2:
                err(name, "gaussmf دو پارامتر دارد")
            return p[1], abs(p[0]) * math.sqrt(2 * math.log(2))
        if typ == "gbellmf":
            if len(p) != 3:
                err(name, "gbellmf سه پارامتر دارد")
            return p[2], abs(p[0])
        err(name, f"تبدیل {typ} پشتیبانی نمی‌شود")

    def mf_from_centre_width(name, c, w, typ):
        if w <= 0:
            err(name, "پهنای تابع عضویت مثبت است")
        if typ == "trimf":
            return [c - 2 * w, c, c + 2 * w]
        if typ == "trapmf":
            return [c - 2 * w, c, c, c + 2 * w]
        if typ == "gaussmf":
            return [w / math.sqrt(2 * math.log(2)), c]
        if typ == "gbellmf":
            return [w, 2.0, c]
        err(name, f"تبدیل به {typ} پشتیبانی نمی‌شود")

    def b_mf2mf(it, a):
        name = "mf2mf"
        if len(a) != 4:
            err(name, "mf2mf(x,inparams,intype,outtype)")
        num_vec(name, a[0], "x")  # universe of discourse
        p = num_vec(name, a[1], "inparams")
        intype = text_arg(name, a[2], "intype").lower()
        outtype = text_arg(name, a[3], "outtype").lower()
        if intype == outtype:
            return p.reshape(1, -1)
        c, w = mf_centre_width(name, p, intype)
        return np.array(
            [mf_from_centre_width(name, c, w, outtype)],
            dtype=float)

    # ---------- newfis (legacy constructor) ----------
    def b_newfis(it, a):
        name = "newfis"
        if not 1 <= len(a) <= 7:
            err(name, "newfis(name,type,andMethod,orMethod,"
                      "impMethod,aggMethod,defuzzMethod)")
        fname = text_arg(name, a[0], "name")
        ftype = (text_arg(name, a[1], "type").lower()
                 if len(a) > 1 else "mamdani")
        if ftype not in ("mamdani", "sugeno"):
            err(name, "type یکی از mamdani/sugeno است")
        defaults = ["min", "max", "min", "max",
                    "centroid" if ftype == "mamdani"
                    else "wtaver"]
        allowed = [{"min", "prod"}, {"max", "probor"},
                   {"min", "prod"}, {"max", "sum", "probor"},
                   {"centroid", "bisector", "mom", "lom",
                    "som", "wtaver", "wtsum"}]
        methods = []
        for i in range(5):
            m = (text_arg(name, a[2 + i], "method").lower()
                 if len(a) > 2 + i else defaults[i])
            if m not in allowed[i]:
                err(name, f"روش نامعتبر: {m}")
            methods.append(m)
        return empty_fis(fname, ftype, *methods)

    # ---------- genfis1/2/3 (legacy generators) ----------
    def genfis_via(it, name, data, opt_args):
        # reuse the existing documented genfis/genfisOptions
        opts = _mr.BUILTINS["genfisOptions"](it, opt_args)
        x = data[:, :-1]
        y = data[:, -1:]
        return _mr.BUILTINS["genfis"](it, [x, y, opts])

    def data_mat(name, v):
        d = num_mat(name, v, "data")
        if d.ndim != 2 or d.shape[1] < 2 or d.shape[0] < 2:
            err(name, "data ماتریس N×(nin+1) است")
        return d

    def b_genfis1(it, a):
        name = "genfis1"
        if not 1 <= len(a) <= 3:
            err(name, "genfis1(data,numMFs,mfType)")
        d = data_mat(name, a[0])
        nin = d.shape[1] - 1
        num = (num_vec(name, a[1], "numMFs")
               if len(a) > 1 else np.array([2.0]))
        if num.size == 1:
            num = np.repeat(num, nin)
        if num.size != nin or np.any(num < 1) \
                or np.any(num != np.round(num)):
            err(name, "numMFs بردار صحیح مثبت به شمار ورودی‌هاست")
        mftype = (text_arg(name, a[2], "mfType").lower()
                  if len(a) > 2 else "gbellmf")
        opt_args = ["GridPartition",
                    "NumMembershipFunctions",
                    num.reshape(1, -1),
                    "InputMembershipFunctionType", mftype]
        return genfis_via(it, name, d, opt_args)

    def b_genfis2(it, a):
        name = "genfis2"
        if not 1 <= len(a) <= 4:
            err(name, "genfis2(data,radii)")
        d = data_mat(name, a[0])
        radii = (num_vec(name, a[1], "radii")
                 if len(a) > 1 else np.array([0.5]))
        if radii.size != 1:
            err(name, "radii برداری پشتیبانی نمی‌شود (D6)")
        if not 0 < radii[0] <= 1:
            err(name, "radii در (0,1] است")
        opt_args = ["SubtractiveClustering",
                    "ClusterInfluenceRange", one(radii[0])]
        return genfis_via(it, name, d, opt_args)

    def b_genfis3(it, a):
        name = "genfis3"
        if not 2 <= len(a) <= 3:
            err(name, "genfis3(data,numClusters,mfType)")
        d = data_mat(name, a[0])
        k = scalar(name, a[1], "numClusters")
        if k < 1 or k != round(k):
            err(name, "numClusters صحیح مثبت است")
        mftype = (text_arg(name, a[2], "mfType").lower()
                  if len(a) > 2 else "gaussmf")
        if mftype != "gaussmf":
            err(name, "genfis3 فقط gaussmf می‌پذیرد (D6)")
        opt_args = ["FCMClustering", "NumClusters", one(k),
                    "Verbose", one(0)]
        return genfis_via(it, name, d, opt_args)

    # ---------- options objects ----------
    def options_struct(name, a, defaults, validators):
        vals = dict(defaults)
        for k, v in nv_pairs(name, a).items():
            match = [d for d in defaults
                     if d.lower() == k]
            if not match:
                err(name, f"گزینهٔ ناشناخته: {k}")
            key = match[0]
            vals[key] = validators[key](v)
        return struct(vals)

    def msg_validator(name, what):
        def f(v):
            t = text_arg(name, v, what).lower()
            if t not in ("warning", "error", "none"):
                err(name, f"{what} یکی از warning/error/none است")
            return t
        return f

    def b_evalfis_options(it, a):
        name = "evalfisOptions"
        defaults = {
            "NumSamplePoints": 101.0,
            "EmptyOutputFuzzySetMessage": "warning",
            "NoRuleFiredMessage": "warning",
            "OutOfRangeInputValueMessage": "warning"}
        validators = {
            "NumSamplePoints": lambda v: (
                scalar(name, v, "NumSamplePoints")
                if scalar(name, v, "NumSamplePoints") >= 2
                else err(name, "NumSamplePoints دست‌کم ۲ است")),
            "EmptyOutputFuzzySetMessage":
                msg_validator(name, "EmptyOutputFuzzySetMessage"),
            "NoRuleFiredMessage":
                msg_validator(name, "NoRuleFiredMessage"),
            "OutOfRangeInputValueMessage":
                msg_validator(name,
                              "OutOfRangeInputValueMessage")}
        return options_struct(name, a, defaults, validators)

    def b_gensurf_options(it, a):
        name = "gensurfOptions"
        defaults = {"NumGridPoints": 15.0,
                    "RefInput": np.zeros((0, 0)),
                    "RefOutput": np.zeros((0, 0))}
        validators = {
            "NumGridPoints": lambda v: (
                scalar(name, v, "NumGridPoints")
                if scalar(name, v, "NumGridPoints") >= 2
                else err(name, "NumGridPoints دست‌کم ۲ است")),
            "RefInput": lambda v: num_mat(name, v, "RefInput"),
            "RefOutput": lambda v: num_mat(name, v,
                                           "RefOutput")}
        return options_struct(name, a, defaults, validators)

    def b_tunefis_options(it, a):
        name = "tunefisOptions"
        args = list(a)
        method = "ga"  # documented default
        if args and text_of(args[0]) is not None \
                and (len(args) == 1
                     or text_of(args[0]).strip().lower()
                     in ("ga", "particleswarm",
                         "patternsearch", "anfis")):
            method = text_arg(name, args.pop(0),
                              "Method").lower()
        defaults = {"Method": method,
                    "OptimizationType": "tuning",
                    "UseParallel": 0.0,
                    "DistanceMetric": "rmse",
                    "Display": "none"}

        def method_v(v):
            t = text_arg(name, v, "Method").lower()
            if t not in ("ga", "particleswarm",
                         "patternsearch", "anfis"):
                err(name, "Method نامعتبر است")
            return t

        def opt_type_v(v):
            t = text_arg(name, v, "OptimizationType").lower()
            if t not in ("tuning", "learning"):
                err(name, "OptimizationType یکی از "
                          "tuning/learning است")
            return t

        def metric_v(v):
            t = text_arg(name, v, "DistanceMetric").lower()
            if t not in ("rmse", "norm1", "norm2"):
                err(name, "DistanceMetric نامعتبر است")
            return t

        validators = {
            "Method": method_v,
            "OptimizationType": opt_type_v,
            "UseParallel": lambda v: scalar(
                name, v, "UseParallel"),
            "DistanceMetric": metric_v,
            "Display": lambda v: text_arg(name, v, "Display")}
        return options_struct(name, args, defaults, validators)

    # ---------- tunable settings / tunefis ----------
    def settings_for(d, key, vtype):
        out = []
        for var in vars_of(d, key):
            mfs = []
            for mf in mfs_of(var):
                p = np.asarray(as_array(mf["Parameters"]),
                               dtype=float).ravel()
                mfs.append({
                    "Name": mf["Name"], "Type": mf["Type"],
                    "Parameters": p.reshape(1, -1),
                    "IsTunable": one(1),
                    "Minimum": (p - np.maximum(
                        1.0, np.abs(p))).reshape(1, -1),
                    "Maximum": (p + np.maximum(
                        1.0, np.abs(p))).reshape(1, -1)})
            out.append({
                "FISName": d["Name"],
                "VariableName": var["Name"],
                "VariableType": vtype,
                "MembershipFunctions": struct_list(
                    ["Name", "Type", "Parameters",
                     "IsTunable", "Minimum", "Maximum"], mfs)})
        return struct_list(
            ["FISName", "VariableName", "VariableType",
             "MembershipFunctions"], out)

    def b_get_tunable(it, a):
        name = "getTunableSettings"
        if len(a) != 1:
            err(name, "getTunableSettings(fis)")
        d = fis_of(name, a[0])
        rules = []
        for r in rules_of(d):
            rules.append({
                "Antecedent": np.asarray(
                    as_array(r["Antecedent"]), dtype=float),
                "Consequent": np.asarray(
                    as_array(r["Consequent"]), dtype=float),
                "Weight": np.asarray(
                    as_array(r["Weight"]), dtype=float),
                "IsTunable": one(1)})
        rule_settings = struct_list(
            ["Antecedent", "Consequent", "Weight",
             "IsTunable"], rules)
        return multi_out(it, [settings_for(d, "Inputs",
                                           "input"),
                              settings_for(d, "Outputs",
                                           "output"),
                              rule_settings])

    def b_set_tunable(it, a):
        name = "setTunable"
        if len(a) != 2:
            err(name, "setTunable(settings,tf)")
        tf = scalar(name, a[1], "tf")
        if not isinstance(a[0], StructArray):
            err(name, "settings ساختار است")
        sa = copy.deepcopy(a[0])

        def apply(d):
            if "IsTunable" in d:
                d["IsTunable"] = one(1 if tf else 0)
            for v in d.values():
                if isinstance(v, StructArray):
                    for row in v.data:
                        for sub in row:
                            apply(sub)

        for row in sa.data:
            for d in row:
                apply(d)
        return sa

    def tunable_mask(paramset):
        # {(VariableType, VariableName, MFName): bool}
        mask = {}
        if paramset is None:
            return mask
        if not isinstance(paramset, StructArray):
            return mask
        for row in paramset.data:
            for d in row:
                if "MembershipFunctions" not in d:
                    continue
                for mf in [x for r in
                           d["MembershipFunctions"].data
                           for x in r]:
                    mask[(d.get("VariableType"),
                          d.get("VariableName"),
                          mf.get("Name"))] = bool(
                        np.asarray(as_array(
                            mf.get("IsTunable", one(1))),
                            dtype=float).ravel()[0])
        return mask

    def b_tunefis(it, a):
        name = "tunefis"
        if not 4 <= len(a) <= 5:
            err(name, "tunefis(fisin,paramset,in,out,options)")
        d = fis_of(name, a[0])
        mask = tunable_mask(a[1])
        x = num_mat(name, a[2], "in")
        y = num_mat(name, a[3], "out")
        if x.shape[0] != y.shape[0]:
            err(name, "in و out هم‌ردیف‌اند")
        # collect tunable parameter slots
        slots = []  # (key, var idx, mf idx, param idx)
        for key, vtype in (("Inputs", "input"),
                           ("Outputs", "output")):
            for vi, var in enumerate(vars_of(d, key)):
                for mi, mf in enumerate(mfs_of(var)):
                    if not mask.get((vtype, var["Name"],
                                     mf["Name"]), True):
                        continue
                    p = np.asarray(as_array(mf["Parameters"]),
                                   dtype=float).ravel()
                    for pi in range(p.size):
                        slots.append((key, vi, mi, pi))

        def params_of(dd):
            vals = []
            for key, vi, mi, pi in slots:
                var = vars_of(dd, key)[vi]
                mf = mfs_of(var)[mi]
                vals.append(float(np.asarray(
                    as_array(mf["Parameters"]),
                    dtype=float).ravel()[pi]))
            return np.array(vals, dtype=float)

        def with_params(dd, vals):
            dd = copy.deepcopy(dd)
            for (key, vi, mi, pi), val in zip(slots, vals):
                var = vars_of(dd, key)[vi]
                mfs = mfs_of(var)
                p = np.asarray(as_array(
                    mfs[mi]["Parameters"]),
                    dtype=float).ravel().copy()
                p[pi] = val
                mfs[mi]["Parameters"] = p.reshape(1, -1)
                var["MembershipFunctions"] = struct_list(
                    MF_FIELDS, mfs)
                all_vars = vars_of(dd, key)
                all_vars[vi] = var
                dd[key] = struct_list(VAR_FIELDS, all_vars)
            return dd

        def rmse(dd):
            out = _mr.BUILTINS["evalfis"](
                it, [fis_struct(dd), x])
            out = np.asarray(as_array(out), dtype=float)
            if out.shape != y.shape:
                out = out.reshape(y.shape)
            return float(np.sqrt(np.mean((out - y) ** 2)))

        cur = params_of(d)
        best = rmse(d)
        initial = best
        steps = 0.25 * np.maximum(1.0, np.abs(cur))
        evals = 1
        # deterministic coordinate pattern search (D2: the
        # documented ga/particleswarm/anfis methods are not
        # reproduced; Method option is accepted, not used)
        while evals < 400 and slots and \
                np.max(steps) > 1e-6:
            improved = False
            for i in range(len(cur)):
                for sgn in (1.0, -1.0):
                    if evals >= 400:
                        break
                    trial = cur.copy()
                    trial[i] += sgn * steps[i]
                    val = rmse(with_params(d, trial))
                    evals += 1
                    if val < best - 1e-12:
                        cur, best = trial, val
                        improved = True
                        break
            if not improved:
                steps = steps / 2.0
        fisout = fis_struct(with_params(d, cur))
        summary = struct({
            "Method": "patternsearch",
            "InitialRMSE": initial, "FinalRMSE": best,
            "FunctionEvaluations": float(evals)})
        return multi_out(it, [fisout, summary])

    # ---------- fistree ----------
    def b_fistree(it, a):
        name = "fistree"
        if not 1 <= len(a) <= 3:
            err(name, "fistree(fisArray)")
        v = a[0]
        if isinstance(v, CellArray):
            items = [x for row in v.data for x in row]
        elif isinstance(v, StructArray):
            items = [StructArray(v.fields, [[d]])
                     for row in v.data for d in row]
        else:
            err(name, "fisArray آرایهٔ FIS است")
        if not items:
            err(name, "fisArray تهی نیست")
        dicts = [fis_of(name, x) for x in items]
        tree_name = "fistree"
        for k, val in nv_pairs(name, a[1:]).items():
            if k == "name":
                tree_name = text_arg(name, val, "Name")
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        produced = {}
        for d in dicts:
            for var in vars_of(d, "Outputs"):
                produced[var["Name"]] = d["Name"]
        connections = []
        ext_inputs, ext_outputs = [], []
        for d in dicts:
            for var in vars_of(d, "Inputs"):
                if var["Name"] in produced and \
                        produced[var["Name"]] != d["Name"]:
                    connections.append({
                        "SourceFIS": produced[var["Name"]],
                        "SourceOutput": var["Name"],
                        "DestinationFIS": d["Name"],
                        "DestinationInput": var["Name"]})
                elif var["Name"] not in ext_inputs:
                    ext_inputs.append(var["Name"])
            for var in vars_of(d, "Outputs"):
                consumed = any(
                    var["Name"] == iv["Name"]
                    for od in dicts if od is not d
                    for iv in vars_of(od, "Inputs"))
                if not consumed and \
                        var["Name"] not in ext_outputs:
                    ext_outputs.append(var["Name"])
        return struct({
            "Name": tree_name,
            "FuzzyInferenceSystems": struct_list(
                FIS_FIELDS, dicts),
            "Inputs": CellArray([[s for s in ext_inputs]]),
            "Outputs": CellArray([[s for s in ext_outputs]]),
            "Connections": struct_list(
                ["SourceFIS", "SourceOutput",
                 "DestinationFIS", "DestinationInput"],
                connections)})

    # ---------- convertToStruct / convertfis ----------
    def var_to_legacy(var):
        mfs = [{"name": mf["Name"], "type": mf["Type"],
                "params": np.asarray(
                    as_array(mf["Parameters"]),
                    dtype=float).reshape(1, -1)}
               for mf in mfs_of(var)]
        return {"name": var["Name"],
                "range": np.asarray(as_array(var["Range"]),
                                    dtype=float).reshape(1, -1),
                "mf": struct_list(["name", "type", "params"],
                                  mfs)}

    def b_convert_to_struct(it, a):
        name = "convertToStruct"
        if len(a) != 1:
            err(name, "convertToStruct(fis)")
        d = fis_of(name, a[0])
        rules = [{"antecedent": np.asarray(
                      as_array(r["Antecedent"]), dtype=float),
                  "consequent": np.asarray(
                      as_array(r["Consequent"]), dtype=float),
                  "weight": np.asarray(
                      as_array(r["Weight"]), dtype=float),
                  "connection": np.asarray(
                      as_array(r["Connection"]), dtype=float)}
                 for r in rules_of(d)]
        return struct({
            "name": d["Name"], "type": d["Type"],
            "andMethod": d["AndMethod"],
            "orMethod": d["OrMethod"],
            "impMethod": d["ImpMethod"],
            "aggMethod": d["AggMethod"],
            "defuzzMethod": d["DefuzzificationMethod"],
            "input": struct_list(
                ["name", "range", "mf"],
                [var_to_legacy(v)
                 for v in vars_of(d, "Inputs")]),
            "output": struct_list(
                ["name", "range", "mf"],
                [var_to_legacy(v)
                 for v in vars_of(d, "Outputs")]),
            "rule": struct_list(
                ["antecedent", "consequent", "weight",
                 "connection"], rules)})

    def var_from_legacy(name, var):
        mfs = []
        sa = var["mf"]
        for mf in [x for row in sa.data for x in row]:
            mfs.append({
                "Name": mf["name"], "Type": mf["type"],
                "Parameters": np.asarray(
                    as_array(mf["params"]),
                    dtype=float).reshape(1, -1)})
        return {"Name": var["name"],
                "Range": np.asarray(as_array(var["range"]),
                                    dtype=float).reshape(1, -1),
                "MembershipFunctions": struct_list(
                    MF_FIELDS, mfs)}

    def b_convertfis(it, a):
        name = "convertfis"
        if len(a) != 1:
            err(name, "convertfis(fis)")
        if is_fis(a[0]):
            return a[0]
        if not (isinstance(a[0], StructArray)
                and a[0].size == 1
                and "type" in a[0].fields):
            err(name, "fis ساختار قدیمی FIS است")
        d = a[0].data[0][0]
        rules = []
        for r in [x for row in d["rule"].data for x in row]:
            rules.append({
                "Antecedent": np.asarray(
                    as_array(r["antecedent"]), dtype=float),
                "Consequent": np.asarray(
                    as_array(r["consequent"]), dtype=float),
                "Weight": np.asarray(
                    as_array(r["weight"]), dtype=float),
                "Connection": np.asarray(
                    as_array(r["connection"]), dtype=float)})
        return fis_struct({
            "Name": d["name"], "Type": d["type"],
            "AndMethod": d["andMethod"],
            "OrMethod": d["orMethod"],
            "ImpMethod": d["impMethod"],
            "AggMethod": d["aggMethod"],
            "DefuzzificationMethod": d["defuzzMethod"],
            "Inputs": struct_list(
                VAR_FIELDS,
                [var_from_legacy(name, v) for v in
                 [x for row in d["input"].data for x in row]]),
            "Outputs": struct_list(
                VAR_FIELDS,
                [var_from_legacy(name, v) for v in
                 [x for row in d["output"].data
                  for x in row]]),
            "Rules": struct_list(RULE_FIELDS, rules)})

    # ---------- GUI launchers / plotfis (descriptors) ----------
    def descriptor(name, a, kind):
        fis_name, nin, nout, nrules = "", 0, 0, 0
        if a and is_fis(a[0]):
            d = a[0].data[0][0]
            fis_name = d["Name"]
            nin = len(vars_of(d, "Inputs"))
            nout = len(vars_of(d, "Outputs"))
            nrules = len(rules_of(d))
        return struct({
            "Name": name, "Type": kind, "FISName": fis_name,
            "NumInputs": float(nin), "NumOutputs": float(nout),
            "NumRules": float(nrules)})

    def gui_impl(name):
        def f(it, a):
            if len(a) > 1:
                err(name, f"{name}(fis)")
            return descriptor(name, a, "gui")
        return f

    def b_plotfis(it, a):
        name = "plotfis"
        if len(a) != 1:
            err(name, "plotfis(fis)")
        d = fis_of(name, a[0])
        return struct({
            "Name": d["Name"], "Type": d["Type"],
            "NumInputs": float(len(vars_of(d, "Inputs"))),
            "NumOutputs": float(len(vars_of(d, "Outputs"))),
            "NumRules": float(len(rules_of(d))),
            "InputNames": CellArray(
                [[v["Name"] for v in vars_of(d, "Inputs")]]),
            "OutputNames": CellArray(
                [[v["Name"] for v in vars_of(d, "Outputs")]])})

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    fis_ex = ("fis=mamfis('NumInputs',1,'NumOutputs',1); "
              "fis=addRule(fis,[1 1 1 1]); ")
    reg("mf2mf", b_mf2mf,
        "outparams = mf2mf(x,inparams,intype,outtype)\n"
        "ترجمهٔ پارامتر تابع عضویت میان trimf و trapmf و "
        "gaussmf و gbellmf با تطابق مرکز و پهنای نیم‌ارتفاع.\n"
        "مثال: p=mf2mf(0:0.1:10,[3 6 8],'trimf','gaussmf'); "
        "s=p(2)", (4, 1))
    reg("probor", b_probor,
        "y = probor(a,b)\nOR احتمالی: a+b-a*b.\n"
        "مثال: s=probor(0.2,0.5)", (2, 1))
    reg("fuzarith", b_fuzarith,
        "y = fuzarith(x,mf1,mf2,operator)\nحساب فازی با "
        "برش آلفا؛ operator یکی از sum/sub/prod/div.\n"
        "مثال: x=0:0.5:10; y=fuzarith(x,trimf(x,[1 2 3]),"
        "trimf(x,[2 3 4]),'sum'); s=max(y)", (4, 1))
    reg("newfis", b_newfis,
        "fis = newfis(name,type,andMethod,orMethod,"
        "impMethod,aggMethod,defuzzMethod)\nسازندهٔ قدیمی FIS؛ "
        "پیش‌فرض mamdani و min و max و min و max و centroid.\n"
        "مثال: fis=newfis('tip'); s=numel(fis.Inputs)", (7, 1))
    reg("genfis1", b_genfis1,
        "fis = genfis1(data,numMFs,mfType)\nFIS سوگنوی تقسیم "
        "شبکه‌ای از دادهٔ [x y]؛ پیش‌فرض ۲ MF از نوع gbellmf.\n"
        "مثال: x=(0:0.5:5)'; fis=genfis1([x sin(x)]); "
        "s=numel(fis.Rules)", (3, 1))
    reg("genfis2", b_genfis2,
        "fis = genfis2(data,radii)\nFIS سوگنوی خوشه‌بندی "
        "کاهشی؛ radii پیش‌فرض 0.5.\n"
        "مثال: x=(0:0.5:5)'; fis=genfis2([x sin(x)],0.5); "
        "s=numel(fis.Rules)", (4, 1))
    reg("genfis3", b_genfis3,
        "fis = genfis3(data,numClusters,mfType)\nFIS سوگنوی "
        "خوشه‌بندی FCM؛ mfType پیش‌فرض gaussmf.\n"
        "مثال: x=(0:0.5:5)'; fis=genfis3([x sin(x)],3); "
        "s=numel(fis.Rules)", (3, 1))
    reg("evalfisOptions", b_evalfis_options,
        "options = evalfisOptions(Name,Value)\nگزینه‌های "
        "evalfis؛ NumSamplePoints پیش‌فرض 101 و پیام‌ها "
        "warning.\n"
        "مثال: o=evalfisOptions(); s=o.NumSamplePoints",
        (-1, 1))
    reg("gensurfOptions", b_gensurf_options,
        "options = gensurfOptions(Name,Value)\nگزینه‌های "
        "gensurf؛ NumGridPoints پیش‌فرض 15.\n"
        "مثال: o=gensurfOptions(); s=o.NumGridPoints",
        (-1, 1))
    reg("tunefisOptions", b_tunefis_options,
        "options = tunefisOptions(method)\nگزینه‌های tunefis؛ "
        "Method پیش‌فرض ga.\n"
        "مثال: o=tunefisOptions(); s=strcmp(o.Method,'ga')",
        (-1, 1))
    reg("tunefis", b_tunefis,
        "[fisout,summary] = tunefis(fisin,paramset,in,out,"
        "options)\nتنظیم پارامترهای MF با جست‌وجوی الگوی "
        "قطعی روی RMSE دادهٔ آموزشی.\n"
        "مثال: x=(0:0.5:5)'; fis=genfis3([x sin(x)],3); "
        "[in,out]=getTunableSettings(fis); "
        "[f2,sm]=tunefis(fis,[in;out],x,sin(x)); "
        "s=sm.FinalRMSE<=sm.InitialRMSE", (-1, 2))
    reg("getTunableSettings", b_get_tunable,
        "[in,out,rule] = getTunableSettings(fis)\nتنظیمات "
        "قابل‌تنظیم ورودی‌ها و خروجی‌ها و قاعده‌ها.\n"
        f"مثال: {fis_ex}[in,out,rule]="
        "getTunableSettings(fis); s=numel(in)", (1, 3))
    reg("setTunable", b_set_tunable,
        "settings = setTunable(settings,tf)\nقابل‌تنظیم‌بودن "
        "همهٔ پارامترهای تنظیمات را می‌نشاند.\n"
        f"مثال: {fis_ex}[in,out]=getTunableSettings(fis); "
        "in=setTunable(in,false); "
        "s=in(1).MembershipFunctions(1).IsTunable", (2, 1))
    reg("fistree", b_fistree,
        "tree = fistree(fisArray)\nدرخت FISهای به‌هم‌پیوسته؛ "
        "پیوند از نام خروجی و ورودی هم‌نام ساخته می‌شود.\n"
        "مثال: f1=mamfis('NumInputs',1,'NumOutputs',1); "
        "f2=mamfis('NumInputs',1,'NumOutputs',1); "
        "t=fistree([f1 f2]); s=numel(t.FuzzyInferenceSystems)",
        (-1, 1))
    reg("convertToStruct", b_convert_to_struct,
        "s = convertToStruct(fis)\nتبدیل FIS به ساختار قدیمی "
        "با فیلدهای name و type و input و output و rule.\n"
        f"مثال: {fis_ex}st=convertToStruct(fis); "
        "s=numel(st.rule)", (1, 1))
    reg("convertfis", b_convertfis,
        "fis = convertfis(fisStruct)\nتبدیل ساختار قدیمی FIS "
        "به شیء mamfis/sugfis.\n"
        f"مثال: {fis_ex}st=convertToStruct(fis); "
        "f2=convertfis(st); s=numel(f2.Rules)", (1, 1))
    reg("plotfis", b_plotfis,
        "info = plotfis(fis)\nخلاصهٔ ساختاری FIS (اینجا "
        "توصیف‌گر ساختاری، نه شکل).\n"
        f"مثال: {fis_ex}info=plotfis(fis); s=info.NumRules",
        (1, 1))
    for gui_name, fa in (
            ("fuzzy", "ویرایشگر FIS"),
            ("mfedit", "ویرایشگر تابع عضویت"),
            ("ruleedit", "ویرایشگر قاعده"),
            ("ruleview", "نمایشگر قاعده"),
            ("surfview", "نمایشگر سطح"),
            ("anfisedit", "ویرایشگر ANFIS"),
            ("findcluster", "ابزار خوشه‌بندی")):
        reg(gui_name, gui_impl(gui_name),
            f"info = {gui_name}(fis)\n{fa}؛ اینجا توصیف‌گر "
            "ساختاری برمی‌گردد و پنجره‌ای باز نمی‌شود (D1).\n"
            f"مثال: {fis_ex}info={gui_name}(fis); "
            "s=info.NumRules", (1, 1))
    return S
