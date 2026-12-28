# -*- coding: utf-8 -*-
"""گام ۶۵۷ — سازگاری Fuzzy Logic Toolbox: نقص‌های D1 تا D8 گام ۶۵۴.

D1: راه‌اندازهای GUI همچنان توصیف‌گر ساختاری‌اند و پنجره‌ای
باز نمی‌شود؛ سنجاق ماند.
D2: tunefis هر پنج روش مستند را واقعاً اجرا می‌کند: ga و
particleswarm و patternsearch و simulannealbnd با بهینه‌ساز
قطعی بذردار همین ماژول و anfis با سپردن به anfis موجود
(فقط سوگنوی نوع یک تک‌خروجی، فقط tuning و rmse، طبق سند).
OptimizationType='learning' قاعده‌ها را تا NumMaxRules
می‌آموزد و قاعده‌های با پیش‌فرض یکسان حذف می‌شوند.
DistanceMetric هر سه مقدار rmse و norm1 و norm2 را دارد.
MethodOptions و KFoldValue ساخته نشد و سنجاق است.
D3: mf2mf هر ۱۳ نوع مستند را با تطابق تحلیلی گذر نیم‌ارتفاع
و سکوی اوج و گذر یک‌چهارم‌ارتفاع (برای gbellmf) تبدیل
می‌کند؛ نامتقارنی trimf/trapmf در هدف‌های نامتقارن حفظ
می‌شود و sigmf و dsigmf و psigmf و pimf و smf و zmf و
linsmf و linzmf و gauss2mf نیز تبدیل می‌شوند. جدول دقیق
تبدیل MathWorks (حذف‌شده از R2024b) بازتولید نشده و سنجاق
است؛ صورت سه‌ورودی mf2mf(params,intype,outtype) نیز هست.
D4: fistree اتصال صریح Nx2 رشته‌ای «fis/output» و
«fis/input» می‌پذیرد، فیلدهای مستند Name و FIS و Inputs و
Outputs و DisableStructuralChecks را دارد و evalfis درخت
را توپولوژیک ارزیابی می‌کند. Connections همچنان آرایهٔ
ساختار گام ۶۵۴ است، نه ماتریس رشته‌ای مستند؛ سنجاق است.
D5: getTunableSettings شکل مستند را می‌دهد: VariableSettings
با Type و Name و MembershipFunctions و FISName و پارامتر
NumericParameters با Minimum=-Inf و Maximum=Inf و Free=1 و
RuleSettings با Index و Antecedent و Consequent از نوع
ClauseParameters با AllowNot=0 و AllowEmpty=1 و Free=1؛
class نام‌های fuzzy.tuning.* را می‌دهد و [in;out;rule]
الحاق می‌شود. tunefis ماسک Free و کران Minimum/Maximum و
تنظیم قاعده (Free و AllowNot و AllowEmpty) و setTunable را
اعمال می‌کند. getTunableValues و setTunableValues مستند
افزوده شد (+۲ نام). شیء واقعی نیست؛ ساختار است و سنجاق
شکل شیئی ماند.
D6: genfis2 صورت مستند genfis2(Xin,Xout,radii,xBounds,
options) با radii برداری و xBounds و options قدیمی را
می‌پذیرد و صورت دادهٔ گام ۶۵۴ نیز می‌ماند. genfis3 صورت
مستند genfis3(Xin,Xout,type,numClusters,options) با type
ممدانی/سوگنو و numClusters عدد یا 'auto' و options FCM را
می‌پذیرد؛ نوع MF ورودی طبق سند gaussmf ثابت است.
genfis1 خروجی outmftype و inmftype به ازای هر ورودی گرفت.
D7: convertToStruct عدم‌قطعیت نوع دوم (UpperParameters و
LowerScale و LowerLag هر MF و TypeReductionMethod سامانه)
را نگه می‌دارد و convertfis آن را به FIS نوع دوم برمی‌گرداند
تا evalfis رفت‌وبرگشت برابر بماند.
D8: evalfis شیء evalfisOptions و صورت نام-مقدار
'NumSamplePoints' را واقعاً می‌خواند و پیام‌های
EmptyOutputFuzzySetMessage و NoRuleFiredMessage و
OutOfRangeInputValueMessage را با warning/error/none اعمال
می‌کند؛ gensurf شیء gensurfOptions مستند (InputIndex و
OutputIndex و NumGridPoints و ReferenceInputs و
NumSamplePoints) را می‌خواند. plotfis همچنان توصیف‌گر است
و شکل نمی‌کشد؛ سنجاق ماند.
mr.py و ext_fuzz654.py دست نخورد؛ صورت‌های استاندارد تا حد
امکان به نسخهٔ اصلی سپرده می‌شوند.
"""
import copy
import itertools
import math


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
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "Fuzzy Logic"
    S = {}

    FIS_FIELDS = ["Name", "Type", "AndMethod", "OrMethod",
                  "ImpMethod", "AggMethod",
                  "DefuzzificationMethod", "Inputs",
                  "Outputs", "Rules"]
    VAR_FIELDS = ["Name", "Range", "MembershipFunctions"]
    MF_FIELDS = ["Name", "Type", "Parameters"]
    RULE_FIELDS = ["Antecedent", "Consequent", "Weight",
                   "Connection"]
    SET_FIELDS = ["FISName", "Type", "Name",
                  "MembershipFunctions", "Index",
                  "Antecedent", "Consequent", "IsTunable"]

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            # earlier overrides may have appended notes after
            # the example; move them before it
            lines = tail.strip().split("\n")
            example = lines[0]
            notes = "\n".join(lines[1:])
            help_text = (head.rstrip()
                         + ("\n" + notes if notes else "")
                         + "\nگام ۶۵۷: " + note
                         + "\nمثال: " + example)
        else:
            help_text = help_text + "\nگام ۶۵۷: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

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

    def rows(sa):
        return [d for row in sa.data for d in row]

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
        if a.ndim == 1:
            a = a.reshape(1, -1)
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

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(nout)
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    # ---------- FIS helpers ----------
    def is_fis(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and set(FIS_FIELDS) <= set(v.fields)

    def is_tree(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and {"FIS", "Connections", "Inputs",
                 "Outputs"} <= set(v.fields) \
            and not is_fis(v)

    def fis_dict(v):
        return copy.deepcopy(v.data[0][0])

    def vars_of(d, key):
        return [dict(x) for x in rows(d[key])]

    def mfs_of(var):
        return [dict(x)
                for x in rows(var["MembershipFunctions"])]

    def rules_of(d):
        return [dict(x) for x in rows(d["Rules"])]

    def union_fields(dicts, base):
        fields = list(base)
        for d in dicts:
            for k in d:
                if k not in fields:
                    fields.append(k)
        for d in dicts:
            for k in fields:
                d.setdefault(k, np.empty((0, 0)))
        return fields

    def fis_struct(d):
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    def rebuild(d, inputs=None, outputs=None, rules=None):
        d = dict(d)
        if inputs is not None:
            d["Inputs"] = struct_list(
                union_fields(inputs, VAR_FIELDS), inputs)
        if outputs is not None:
            d["Outputs"] = struct_list(
                union_fields(outputs, VAR_FIELDS), outputs)
        if rules is not None:
            d["Rules"] = struct_list(
                union_fields(rules, RULE_FIELDS), rules)
        return fis_struct(d)

    def set_var_mfs(var, mfs):
        var = dict(var)
        var["MembershipFunctions"] = struct_list(
            union_fields(mfs, MF_FIELDS), mfs)
        return var

    # ---------- D3: mf2mf ----------
    MF_NPARAM = {"trimf": 3, "trapmf": 4, "gaussmf": 2,
                 "gauss2mf": 4, "gbellmf": 3, "sigmf": 2,
                 "dsigmf": 4, "psigmf": 4, "pimf": 4,
                 "smf": 2, "zmf": 2, "linsmf": 2,
                 "linzmf": 2}
    K_HALF = math.sqrt(2 * math.log(2))

    def mf_eval(kind, x, p):
        x = np.asarray(x, dtype=float)
        if kind == "trimf":
            a, b, c = p
            left = np.ones_like(x) if a == b else np.clip(
                (x - a) / (b - a), 0, 1)
            right = np.ones_like(x) if b == c else np.clip(
                (c - x) / (c - b), 0, 1)
            return np.minimum(left, right) \
                * (x >= a) * (x <= c) if a < c else \
                (x == b).astype(float)
        if kind == "trapmf":
            a, b, c, dd = p
            left = np.ones_like(x) if a == b else np.clip(
                (x - a) / (b - a), 0, 1)
            right = np.ones_like(x) if c == dd else np.clip(
                (dd - x) / (dd - c), 0, 1)
            return np.minimum(left, right) \
                * (x >= a) * (x <= dd)
        if kind == "gaussmf":
            return np.exp(-0.5 * ((x - p[1]) / p[0]) ** 2)
        if kind == "gauss2mf":
            s1, c1, s2, c2 = p
            return np.where(
                x < c1, np.exp(-0.5 * ((x - c1) / s1) ** 2),
                np.where(x > c2,
                         np.exp(-0.5 * ((x - c2) / s2) ** 2),
                         1.0))
        if kind == "gbellmf":
            a, b, c = p
            return 1.0 / (1.0 + np.abs((x - c) / a) ** (2 * b))
        if kind == "sigmf":
            z = p[0] * (x - p[1])
            return np.where(z >= 0,
                            1.0 / (1.0 + np.exp(-np.abs(z))),
                            np.exp(-np.abs(z))
                            / (1.0 + np.exp(-np.abs(z)))) \
                if p[0] >= 0 else \
                1.0 - mf_eval("sigmf", x, [-p[0], p[1]])
        if kind == "dsigmf":
            return mf_eval("sigmf", x, p[:2]) \
                - mf_eval("sigmf", x, p[2:])
        if kind == "psigmf":
            return mf_eval("sigmf", x, p[:2]) \
                * mf_eval("sigmf", x, p[2:])
        if kind == "smf":
            t = np.clip((x - p[0]) / (p[1] - p[0]), 0, 1)
            return np.where(t <= 0.5, 2 * t ** 2,
                            1 - 2 * (1 - t) ** 2)
        if kind == "zmf":
            return 1.0 - mf_eval("smf", x, p)
        if kind == "pimf":
            return mf_eval("smf", x, p[:2]) \
                * mf_eval("zmf", x, p[2:])
        if kind == "linsmf":
            return np.clip((x - p[0]) / (p[1] - p[0]), 0, 1)
        if kind == "linzmf":
            return np.clip((p[1] - x) / (p[1] - p[0]), 0, 1)
        err("mf2mf", f"نوع {kind} شناخته نیست")

    def mf_shape(name, kind, p, xmin, xmax):
        """(pL,pR,cL,cR,qL,qR,slopeL,slopeR,open_side).
        p=plateau, c=half-height crossing, q=quarter-height
        crossing; open_side in {'', 'right', 'left'}."""
        big = 1e6
        if kind == "trimf":
            a, b, c = p
            return (b, b, (a + b) / 2, (b + c) / 2,
                    a + 0.25 * (b - a), c - 0.25 * (c - b),
                    1.0 / (b - a) if b > a else big,
                    -1.0 / (c - b) if c > b else -big, "")
        if kind == "trapmf":
            a, b, c, dd = p
            return (b, c, (a + b) / 2, (c + dd) / 2,
                    a + 0.25 * (b - a), dd - 0.25 * (dd - c),
                    1.0 / (b - a) if b > a else big,
                    -1.0 / (dd - c) if dd > c else -big, "")
        if kind == "gaussmf":
            s, c = abs(p[0]), p[1]
            w = s * K_HALF
            qw = s * math.sqrt(2 * math.log(4))
            sl = 0.5 * w / (s * s)
            return (c, c, c - w, c + w, c - qw, c + qw,
                    sl, -sl, "")
        if kind == "gauss2mf":
            s1, c1, s2, c2 = abs(p[0]), p[1], abs(p[2]), p[3]
            return (c1, c2, c1 - s1 * K_HALF, c2 + s2 * K_HALF,
                    c1 - s1 * math.sqrt(2 * math.log(4)),
                    c2 + s2 * math.sqrt(2 * math.log(4)),
                    0.5 * K_HALF / s1, -0.5 * K_HALF / s2, "")
        if kind == "gbellmf":
            a, b, c = abs(p[0]), p[1], p[2]
            qw = a * 3.0 ** (1.0 / (2 * b)) if b > 0 else a
            sl = b / (2 * a)
            return (c, c, c - a, c + a, c - qw, c + qw,
                    sl, -sl, "")
        if kind == "sigmf":
            a, c = p
            if a == 0:
                err(name, "sigmf با a=0 ثابت است")
            dq = math.log(3) / abs(a)
            if a > 0:
                return (c, xmax, c, xmax, c - dq, xmax,
                        a / 4, 0.0, "right")
            return (xmin, c, xmin, c, xmin, c + dq,
                    0.0, a / 4, "left")
        if kind in ("smf", "linsmf"):
            a, b = p
            if kind == "smf":
                q = a + (b - a) / (2 * math.sqrt(2))
                sl = 2.0 / (b - a)
            else:
                q = a + 0.25 * (b - a)
                sl = 1.0 / (b - a)
            return ((a + b) / 2, xmax, (a + b) / 2, xmax,
                    q, xmax, sl, 0.0, "right") \
                if False else (b, xmax, (a + b) / 2, xmax,
                               q, xmax, sl, 0.0, "right")
        if kind in ("zmf", "linzmf"):
            a, b = p
            if kind == "zmf":
                q = b - (b - a) / (2 * math.sqrt(2))
                sl = -2.0 / (b - a)
            else:
                q = b - 0.25 * (b - a)
                sl = -1.0 / (b - a)
            return (xmin, a, xmin, (a + b) / 2, xmin, q,
                    0.0, sl, "left")
        # dsigmf / psigmf / pimf: bisection crossings
        grid = np.linspace(xmin, xmax, 2001)
        mu = mf_eval(kind, grid, p)
        peak = float(np.max(mu))
        if peak <= 0:
            err(name, f"{kind} روی بازهٔ x صفر است")
        ipk = int(np.argmax(mu))
        plateau = grid[mu >= peak - 1e-9]
        pL, pR = float(plateau[0]), float(plateau[-1])

        def cross(level, lo, hi, rising):
            flo = float(mf_eval(kind, np.array([lo]), p)[0]) \
                - level
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                fm = float(mf_eval(kind, np.array([mid]),
                                   p)[0]) - level
                if (fm < 0) == rising:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)

        def slope(x0):
            h = 1e-6 * max(1.0, abs(x0))
            return float((mf_eval(kind, np.array([x0 + h]), p)
                          - mf_eval(kind,
                                    np.array([x0 - h]), p))[0]
                         / (2 * h))

        cL = cross(peak / 2, xmin, grid[ipk], True) \
            if mu[0] < peak / 2 else xmin
        cR = cross(peak / 2, grid[ipk], xmax, False) \
            if mu[-1] < peak / 2 else xmax
        qL = cross(peak / 4, xmin, grid[ipk], True) \
            if mu[0] < peak / 4 else xmin
        qR = cross(peak / 4, grid[ipk], xmax, False) \
            if mu[-1] < peak / 4 else xmax
        return (pL, pR, cL, cR, qL, qR,
                slope(cL), slope(cR), "")

    def mf_from_shape(name, kind, sh):
        pL, pR, cL, cR, qL, qR, sl, sr, open_side = sh
        if kind == "trimf":
            b = 0.5 * (pL + pR)
            return [2 * cL - b, b, 2 * cR - b]
        if kind in ("trapmf", "pimf"):
            return [2 * cL - pL, pL, pR, 2 * cR - pR]
        if kind == "gaussmf":
            return [max((cR - cL) / 2, 1e-12) / K_HALF,
                    0.5 * (cL + cR)]
        if kind == "gauss2mf":
            return [max(pL - cL, 1e-12) / K_HALF, pL,
                    max(cR - pR, 1e-12) / K_HALF, pR]
        if kind == "gbellmf":
            a = max((cR - cL) / 2, 1e-12)
            qw = (qR - qL) / 2
            b = math.log(3) / (2 * math.log(qw / a)) \
                if qw > a * 1.000001 else 2.0
            return [a, min(max(b, 0.1), 10.0),
                    0.5 * (cL + cR)]
        if kind == "sigmf":
            if open_side == "left":
                return [4 * sr, cR]
            return [4 * sl, cL]
        if kind in ("dsigmf", "psigmf"):
            return [4 * sl, cL, 4 * sr, cR]
        if kind in ("smf", "linsmf"):
            return [2 * cL - pR, pR]
        if kind in ("zmf", "linzmf"):
            return [pL, 2 * cR - pL]
        err(name, f"تبدیل به {kind} پشتیبانی نمی‌شود")

    def b_mf2mf(it, a):
        name = "mf2mf"
        if len(a) == 4:
            x = num_vec(name, a[0], "x")
            p = num_vec(name, a[1], "inparams")
            intype = text_arg(name, a[2], "intype").lower()
            outtype = text_arg(name, a[3], "outtype").lower()
        elif len(a) == 3:
            p = num_vec(name, a[0], "inparams")
            intype = text_arg(name, a[1], "intype").lower()
            outtype = text_arg(name, a[2], "outtype").lower()
            span = max(1.0, float(np.max(p) - np.min(p)))
            x = np.array([np.min(p) - span, np.max(p) + span])
        else:
            err(name, "mf2mf(x,inparams,intype,outtype)")
        for t in (intype, outtype):
            if t not in MF_NPARAM:
                err(name, f"نوع تابع عضویت {t} شناخته نیست")
        if len(p) != MF_NPARAM[intype]:
            err(name, f"{intype} {MF_NPARAM[intype]} "
                      "پارامتر دارد")
        if intype == outtype:
            return p.reshape(1, -1)
        sh = mf_shape(name, intype, p,
                      float(np.min(x)), float(np.max(x)))
        return np.array([mf_from_shape(name, outtype, sh)],
                        dtype=float)

    # ---------- D6: genfis1/2/3 ----------
    def genfis_via(it, x, y, opt_args):
        opts = call_orig("genfisOptions", it, opt_args)
        return call_orig("genfis", it, [x, y, opts])

    def is_data_pair(a0, a1):
        try:
            m0 = num_mat("genfis", a0)
            m1 = num_mat("genfis", a1)
        except EvalError:
            return False
        return m0.shape[0] == m1.shape[0] and m0.shape[0] > 1 \
            and m1.shape[1] >= 1

    def b_genfis1(it, a):
        name = "genfis1"
        if not 1 <= len(a) <= 4:
            err(name, "genfis1(data,numMFs,inmftype,outmftype)")
        d = num_mat(name, a[0], "data")
        if d.shape[1] < 2 or d.shape[0] < 2:
            err(name, "data ماتریس N×(nin+1) است")
        nin = d.shape[1] - 1
        num = num_vec(name, a[1], "numMFs") \
            if len(a) > 1 else np.array([2.0])
        if num.size == 1:
            num = np.repeat(num, nin)
        if num.size != nin or np.any(num < 2) \
                or np.any(num != np.round(num)):
            err(name, "numMFs بردار صحیح بزرگ‌تر از ۱ است")
        if len(a) > 2:
            t = text_of(a[2])
            if t is not None:
                intype = t.strip().lower()
            elif isinstance(a[2], (CellArray, StringArray)):
                items = [text_of(v) for row in a[2].data
                         for v in row]
                if any(v is None for v in items):
                    err(name, "inmftype رشته‌ای است")
                intype = StringArray(
                    [[v.strip().lower()] for v in items])
            else:
                err(name, "inmftype رشته یا آرایهٔ رشته‌ای است")
        else:
            intype = "gbellmf"
        outtype = text_arg(name, a[3], "outmftype").lower() \
            if len(a) > 3 else "linear"
        if outtype not in ("linear", "constant"):
            err(name, "outmftype یکی از linear/constant است")
        return genfis_via(it, d[:, :-1], d[:, -1:],
                          ["GridPartition",
                           "NumMembershipFunctions",
                           num.reshape(1, -1),
                           "InputMembershipFunctionType", intype,
                           "OutputMembershipFunctionType",
                           outtype])

    def b_genfis2(it, a):
        name = "genfis2"
        if not 1 <= len(a) <= 5:
            err(name, "genfis2(Xin,Xout,radii,xBounds,options)")
        if len(a) >= 2 and is_data_pair(a[0], a[1]) and \
                (len(a) >= 3 or num_mat(name, a[1]).shape[0]
                 == num_mat(name, a[0]).shape[0]):
            # documented form; a 1-row radii vector cannot be
            # Xout for >1 data rows, so this is unambiguous
            xin = num_mat(name, a[0], "Xin")
            xout = num_mat(name, a[1], "Xout")
            if xin.shape[0] != xout.shape[0]:
                err(name, "Xin و Xout هم‌ردیف‌اند")
            radii = num_vec(name, a[2], "radii") \
                if len(a) > 2 else np.array([0.5])
            ndim = xin.shape[1] + xout.shape[1]
            if radii.size == 1:
                radii = np.repeat(radii, ndim)
            if radii.size != ndim or np.any(radii <= 0) \
                    or np.any(radii > 1):
                err(name, "radii اسکالر یا بردار (0,1] به "
                          "درازای بعد داده است")
            opt = ["SubtractiveClustering",
                   "ClusterInfluenceRange",
                   radii.reshape(1, -1)]
            if len(a) > 3 and np.asarray(
                    as_array(a[3]), dtype=float).size:
                xb = num_mat(name, a[3], "xBounds")
                if xb.shape != (2, ndim) \
                        or np.any(xb[1] <= xb[0]):
                    err(name, "xBounds ماتریس 2×N است")
                opt += ["DataScale", xb]
            if len(a) > 4:
                o = num_vec(name, a[4], "options")
                keys = ["SquashFactor", "AcceptRatio",
                        "RejectRatio", "Verbose"]
                for k, v in zip(keys, o):
                    if not np.isnan(v):
                        opt += [k, one(v)]
            return genfis_via(it, xin, xout, opt)
        # legacy step-654 form genfis2(data,radii)
        d = num_mat(name, a[0], "data")
        if d.shape[1] < 2 or d.shape[0] < 2:
            err(name, "data ماتریس N×(nin+1) است")
        radii = num_vec(name, a[1], "radii") \
            if len(a) > 1 else np.array([0.5])
        if radii.size == 1:
            radii = np.repeat(radii, d.shape[1])
        if radii.size != d.shape[1] or np.any(radii <= 0) \
                or np.any(radii > 1):
            err(name, "radii اسکالر یا بردار (0,1] به درازای "
                      "ستون‌های data است")
        return genfis_via(it, d[:, :-1], d[:, -1:],
                          ["SubtractiveClustering",
                           "ClusterInfluenceRange",
                           radii.reshape(1, -1)])

    def b_genfis3(it, a):
        name = "genfis3"
        if not 2 <= len(a) <= 5:
            err(name, "genfis3(Xin,Xout,type,numClusters,"
                      "options)")
        if is_data_pair(a[0], a[1]):
            xin = num_mat(name, a[0], "Xin")
            xout = num_mat(name, a[1], "Xout")
            ftype = text_arg(name, a[2], "type").lower() \
                if len(a) > 2 else "sugeno"
            if ftype not in ("sugeno", "mamdani"):
                err(name, "type یکی از sugeno/mamdani است")
            opt = ["FCMClustering", "FISType", ftype,
                   "Verbose", one(0)]
            if len(a) > 3:
                t = text_of(a[3])
                if t is not None:
                    if t.strip().lower() != "auto":
                        err(name, "numClusters عدد یا 'auto' است")
                    # documented 'auto': subclust radii 0.5
                    data = np.hstack([xin, xout])
                    centers, _ = call_orig(
                        "subclust", it, [data, one(0.5)],
                        nout=2)
                    k = max(2, np.asarray(centers).shape[0])
                    opt += ["NumClusters", one(k)]
                else:
                    k = scalar(name, a[3], "numClusters")
                    if k < 2 or k != round(k):
                        err(name, "numClusters صحیح بزرگ‌تر "
                                  "از ۱ است")
                    opt += ["NumClusters", one(k)]
            if len(a) > 4:
                o = num_vec(name, a[4], "options")
                keys = ["Exponent", "MaxNumIteration",
                        "MinImprovement", "Verbose"]
                for kk, v in zip(keys, o):
                    if not np.isnan(v):
                        opt += [kk, one(v)]
            return genfis_via(it, xin, xout, opt)
        # legacy step-654 form genfis3(data,numClusters,mfType)
        d = num_mat(name, a[0], "data")
        if d.shape[1] < 2 or d.shape[0] < 2:
            err(name, "data ماتریس N×(nin+1) است")
        k = scalar(name, a[1], "numClusters")
        if k < 2 or k != round(k):
            err(name, "numClusters صحیح بزرگ‌تر از ۱ است")
        mftype = text_arg(name, a[2], "mfType").lower() \
            if len(a) > 2 else "gaussmf"
        if mftype != "gaussmf":
            err(name, "نوع MF ورودی genfis3 طبق سند gaussmf "
                      "ثابت است")
        return genfis_via(it, d[:, :-1], d[:, -1:],
                          ["FCMClustering", "NumClusters",
                           one(k), "Verbose", one(0)])

    # ---------- options objects (D8/D2) ----------
    def options_from(name, args, defaults, validators):
        vals = dict(defaults)
        for k, v in nv_pairs(name, args).items():
            match = [d for d in defaults if d.lower() == k]
            if not match:
                err(name, f"گزینهٔ ناشناخته: {k}")
            vals[match[0]] = validators[match[0]](v)
        return struct(vals)

    def auto_or(name, v, what, conv):
        t = text_of(v)
        if t is not None:
            if t.strip().lower() != "auto":
                err(name, f"{what} 'auto' یا عددی است")
            return "auto"
        return conv(v)

    def b_gensurf_options(it, a):
        name = "gensurfOptions"
        defaults = {"InputIndex": "auto",
                    "OutputIndex": "auto",
                    "NumGridPoints": 15.0,
                    "ReferenceInputs": "auto",
                    "NumSamplePoints": 101.0}

        def idx(v):
            arr = num_vec(name, v, "InputIndex")
            if arr.size not in (1, 2) or np.any(arr < 1) \
                    or np.any(arr != np.round(arr)):
                err(name, "InputIndex یک یا دو شاخص مثبت است")
            return arr.reshape(1, -1)

        def grid(v):
            arr = num_vec(name, v, "NumGridPoints")
            if arr.size not in (1, 2) or np.any(arr < 2) \
                    or np.any(arr != np.round(arr)):
                err(name, "NumGridPoints صحیح بزرگ‌تر از ۱ "
                          "یا بردار دوتایی آن است")
            return arr.reshape(1, -1) if arr.size == 2 \
                else float(arr[0])

        validators = {
            "InputIndex": lambda v: auto_or(name, v,
                                            "InputIndex", idx),
            "OutputIndex": lambda v: auto_or(
                name, v, "OutputIndex",
                lambda u: scalar(name, u, "OutputIndex")),
            "NumGridPoints": grid,
            "ReferenceInputs": lambda v: auto_or(
                name, v, "ReferenceInputs",
                lambda u: num_vec(
                    name, u, "ReferenceInputs").reshape(1, -1)),
            "NumSamplePoints": lambda v: (
                scalar(name, v, "NumSamplePoints")
                if scalar(name, v, "NumSamplePoints") >= 2
                else err(name, "NumSamplePoints دست‌کم ۲ است"))}
        return options_from(name, a, defaults, validators)

    def b_tunefis_options(it, a):
        name = "tunefisOptions"
        args = list(a)
        method = "ga"
        if args and text_of(args[0]) is not None and (
                len(args) == 1 or text_of(args[0]).strip()
                .lower() in ("ga", "particleswarm",
                             "patternsearch",
                             "simulannealbnd", "anfis")):
            method = text_arg(name, args.pop(0),
                              "Method").lower()
        defaults = {"Method": method,
                    "OptimizationType": "tuning",
                    "NumMaxRules": float("inf"),
                    "UseParallel": 0.0,
                    "DistanceMetric": "rmse",
                    "Display": "none"}

        def choice(what, allowed):
            def f(v):
                t = text_arg(name, v, what).lower()
                if t not in allowed:
                    err(name, f"{what} یکی از "
                              + "/".join(allowed) + " است")
                return t
            return f

        def use_parallel(v):
            t = text_of(v)
            if t is not None:
                return choice("UseParallel",
                              ("off", "auto", "on"))(v)
            return scalar(name, v, "UseParallel")

        validators = {
            "Method": choice("Method",
                             ("ga", "particleswarm",
                              "patternsearch",
                              "simulannealbnd", "anfis")),
            "OptimizationType": choice(
                "OptimizationType", ("tuning", "learning")),
            "NumMaxRules": lambda v: scalar(
                name, v, "NumMaxRules"),
            "UseParallel": use_parallel,
            "DistanceMetric": choice(
                "DistanceMetric", ("rmse", "norm1", "norm2")),
            "Display": choice(
                "Display", ("all", "tuningonly",
                            "validationonly", "none"))}
        return options_from(name, args, defaults, validators)

    # ---------- D5: tunable settings ----------
    def numeric_params(n, lo=None, hi=None):
        return struct({
            "Minimum": np.full((1, n),
                               -np.inf if lo is None else lo),
            "Maximum": np.full((1, n),
                               np.inf if hi is None else hi),
            "Free": np.ones((1, n))})

    def clause_params(n, allow_empty=1.0):
        return struct({
            "AllowNot": np.zeros((1, n)),
            "AllowEmpty": np.full((1, n), allow_empty),
            "Free": np.ones((1, n))})

    def settings_for(d, key, vtype):
        out = []
        type2 = "TypeReductionMethod" in d
        for var in vars_of(d, key):
            mfs = []
            for mf in mfs_of(var):
                p = np.asarray(as_array(mf["Parameters"]),
                               dtype=float).ravel()
                entry = {"Name": mf["Name"], "Type": mf["Type"],
                         "Parameters": numeric_params(p.size),
                         "IsTunable": one(1)}
                if type2:
                    entry["LowerScale"] = numeric_params(
                        1, 0.0, 1.0)
                    entry["LowerLag"] = numeric_params(
                        1, 0.0, 1.0)
                mfs.append(entry)
            mf_fields = ["Name", "Type", "Parameters",
                         "IsTunable"] + (
                             ["LowerScale", "LowerLag"]
                             if type2 else [])
            out.append({
                "FISName": d["Name"], "Type": vtype,
                "Name": var["Name"],
                "MembershipFunctions": struct_list(
                    mf_fields, mfs),
                "Index": np.empty((0, 0)),
                "Antecedent": np.empty((0, 0)),
                "Consequent": np.empty((0, 0)),
                "IsTunable": one(1)})
        return out

    def rule_settings_for(d):
        out = []
        nin = len(vars_of(d, "Inputs"))
        nout = len(vars_of(d, "Outputs"))
        for i in range(len(rules_of(d))):
            out.append({
                "FISName": d["Name"], "Type": "rule",
                "Name": "",
                "MembershipFunctions": StructArray(
                    ["Name", "Type", "Parameters",
                     "IsTunable"], [[]]),
                "Index": one(i + 1),
                "Antecedent": clause_params(nin),
                "Consequent": clause_params(nout),
                "IsTunable": one(1)})
        return out

    def system_fis_dicts(name, v):
        if is_fis(v):
            return [fis_dict(v)], False
        if is_tree(v):
            d = v.data[0][0]
            return [dict(x) for x in rows(d["FIS"])], True
        err(name, "fis ساختار FIS یا fistree است")

    def b_get_tunable(it, a):
        name = "getTunableSettings"
        if len(a) != 1:
            err(name, "getTunableSettings(fis)")
        dicts, _ = system_fis_dicts(name, a[0])
        ins, outs, rules = [], [], []
        for d in dicts:
            ins += settings_for(d, "Inputs", "input")
            outs += settings_for(d, "Outputs", "output")
            rules += rule_settings_for(d)
        def col(dicts):
            if not dicts:
                return StructArray(SET_FIELDS, [[]])
            return StructArray(SET_FIELDS,
                               [[d] for d in dicts])
        return multi_out(it, [col(ins), col(outs),
                              col(rules)])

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
            if "Free" in d and isinstance(d["Free"],
                                          np.ndarray):
                d["Free"] = np.full_like(
                    np.asarray(d["Free"], dtype=float),
                    1.0 if tf else 0.0)
            for v in d.values():
                if isinstance(v, StructArray):
                    for sub in rows(v):
                        apply(sub)

        for d in rows(sa):
            apply(d)
        return sa

    # ----- param slots shared by tunefis / values -----
    def vec_or_broadcast(v, n, default):
        if v is None:
            return np.full(n, default, dtype=float)
        arr = np.asarray(as_array(v), dtype=float).ravel()
        if arr.size == 1:
            return np.full(n, arr[0])
        if arr.size < n:
            return np.pad(arr, (0, n - arr.size),
                          constant_values=default)
        return arr[:n]

    def entry_free(entry):
        v = entry.get("IsTunable", one(1))
        return bool(np.asarray(as_array(v), dtype=float)
                    .ravel()[0])

    def build_slots(name, dicts, paramset):
        """Slots: dicts with kind/fis/key/var/mf/param or
        rule/clause/idx, lo/hi, allowed (discrete) or None,
        initial value."""
        slots = []
        if paramset is None or (
                isinstance(paramset, np.ndarray)
                and paramset.size == 0):
            entries = []
            for d in dicts:
                entries += settings_for(d, "Inputs", "input")
                entries += settings_for(d, "Outputs", "output")
                entries += rule_settings_for(d)
        elif isinstance(paramset, StructArray):
            entries = [dict(x) for x in rows(paramset)]
        else:
            err(name, "paramset از getTunableSettings است")
        for entry in entries:
            if not entry_free(entry):
                continue
            fis_name = entry.get("FISName")
            cand = [i for i, d in enumerate(dicts)
                    if d["Name"] == fis_name] \
                or list(range(len(dicts)))
            # legacy step-654 variable entry
            if "VariableName" in entry:
                vtype = entry.get("VariableType", "input")
                key = "Inputs" if vtype == "input" \
                    else "Outputs"
                for fi in cand:
                    d = dicts[fi]
                    for vi, var in enumerate(vars_of(d, key)):
                        if var["Name"] != entry["VariableName"]:
                            continue
                        for mi, mf in enumerate(mfs_of(var)):
                            ment = next(
                                (m for m in rows(entry[
                                    "MembershipFunctions"])
                                 if m.get("Name") == mf["Name"]),
                                None)
                            if ment is None or \
                                    not entry_free(ment):
                                continue
                            p = np.asarray(
                                as_array(mf["Parameters"]),
                                dtype=float).ravel()
                            lo = vec_or_broadcast(
                                ment.get("Minimum"), p.size,
                                -np.inf)
                            hi = vec_or_broadcast(
                                ment.get("Maximum"), p.size,
                                np.inf)
                            rng = np.asarray(
                                as_array(var["Range"]),
                                dtype=float).ravel()
                            for pi in range(p.size):
                                slots.append({
                                    "kind": "mf", "fis": fi,
                                    "key": key, "var": vi,
                                    "mf": mi, "param": pi,
                                    "lo": lo[pi], "hi": hi[pi],
                                    "range": rng,
                                    "initial": p[pi]})
                continue
            etype = entry.get("Type")
            if etype in ("input", "output"):
                key = "Inputs" if etype == "input" else "Outputs"
                for fi in cand:
                    d = dicts[fi]
                    for vi, var in enumerate(vars_of(d, key)):
                        if var["Name"] != entry.get("Name"):
                            continue
                        ment_by_name = {
                            m.get("Name"): m for m in rows(
                                entry["MembershipFunctions"])}
                        for mi, mf in enumerate(mfs_of(var)):
                            ment = ment_by_name.get(mf["Name"])
                            if ment is None or \
                                    not entry_free(ment):
                                continue
                            p = np.asarray(
                                as_array(mf["Parameters"]),
                                dtype=float).ravel()
                            pars = ment.get("Parameters")
                            if isinstance(pars, StructArray):
                                pd = pars.data[0][0]
                                free = vec_or_broadcast(
                                    pd.get("Free"), p.size, 1)
                                lo = vec_or_broadcast(
                                    pd.get("Minimum"), p.size,
                                    -np.inf)
                                hi = vec_or_broadcast(
                                    pd.get("Maximum"), p.size,
                                    np.inf)
                            else:
                                free = np.ones(p.size)
                                lo = np.full(p.size, -np.inf)
                                hi = np.full(p.size, np.inf)
                            rng = np.asarray(
                                as_array(var["Range"]),
                                dtype=float).ravel()
                            for pi in range(p.size):
                                if free[pi]:
                                    slots.append({
                                        "kind": "mf", "fis": fi,
                                        "key": key, "var": vi,
                                        "mf": mi, "param": pi,
                                        "lo": lo[pi],
                                        "hi": hi[pi],
                                        "range": rng,
                                        "initial": p[pi]})
                            for extra, field in (
                                    ("scale", "LowerScale"),
                                    ("lag", "LowerLag")):
                                if field in ment and isinstance(
                                        ment[field], StructArray):
                                    pd = ment[field].data[0][0]
                                    if vec_or_broadcast(
                                            pd.get("Free"), 1,
                                            1)[0]:
                                        cur = float(np.asarray(
                                            as_array(mf.get(
                                                field, one(0))),
                                            dtype=float).ravel()[0])
                                        slots.append({
                                            "kind": extra,
                                            "fis": fi, "key": key,
                                            "var": vi, "mf": mi,
                                            "param": 0,
                                            "lo": 0.0, "hi": 1.0,
                                            "range": np.array(
                                                [0.0, 1.0]),
                                            "initial": cur})
            elif etype == "rule" or "Antecedent" in entry:
                idx = entry.get("Index")
                for fi in cand:
                    d = dicts[fi]
                    rules = rules_of(d)
                    if idx is None or np.asarray(
                            as_array(idx)).size == 0:
                        ridxs = list(range(len(rules)))
                    else:
                        ridxs = [int(np.asarray(
                            as_array(idx), dtype=float)
                            .ravel()[0]) - 1]
                    for ri in ridxs:
                        if not 0 <= ri < len(rules):
                            continue
                        for clause, key, vkey in (
                                ("Antecedent", "Antecedent",
                                 "Inputs"),
                                ("Consequent", "Consequent",
                                 "Outputs")):
                            cent = entry.get(clause)
                            cur = np.asarray(
                                as_array(rules[ri][key]),
                                dtype=float).ravel()
                            if isinstance(cent, StructArray):
                                cd = cent.data[0][0]
                                free = vec_or_broadcast(
                                    cd.get("Free"), cur.size, 1)
                                allow_not = vec_or_broadcast(
                                    cd.get("AllowNot"),
                                    cur.size, 0)
                                allow_empty = \
                                    vec_or_broadcast(
                                        cd.get("AllowEmpty"),
                                        cur.size, 1)
                            elif cent is not None and \
                                    entry_free(entry):
                                # legacy: numeric clause,
                                # IsTunable governs all
                                free = np.ones(cur.size)
                                allow_not = np.zeros(cur.size)
                                allow_empty = np.ones(cur.size)
                            else:
                                continue
                            varlist = vars_of(d, vkey)
                            for ci in range(cur.size):
                                if not free[ci]:
                                    continue
                                nmf = len(mfs_of(varlist[ci])) \
                                    if ci < len(varlist) else 1
                                allowed = list(range(1, nmf + 1))
                                if allow_empty[ci]:
                                    allowed = [0] + allowed
                                if allow_not[ci]:
                                    allowed += [-v for v in
                                                range(1, nmf + 1)]
                                slots.append({
                                    "kind": "rule", "fis": fi,
                                    "rule": ri, "clause": key,
                                    "idx": ci,
                                    "lo": min(allowed),
                                    "hi": max(allowed),
                                    "allowed": allowed,
                                    "initial": cur[ci]})
        # finite bounds for optimizers: documented default is
        # the variable range; always include the initial value
        for s in slots:
            rng = s.get("range", np.array([s["lo"], s["hi"]]))
            # explicit finite bounds bind even when the
            # initial value lies outside them; only the
            # default range bound expands to include it
            lo = s["lo"] if np.isfinite(s["lo"]) else \
                min(rng[0], s["initial"])
            hi = s["hi"] if np.isfinite(s["hi"]) else \
                max(rng[1], s["initial"])
            if hi <= lo:
                lo, hi = lo - 0.5, hi + 0.5
            s["blo"] = lo
            s["bhi"] = hi
            if s["bhi"] <= s["blo"]:
                s["bhi"] = s["blo"] + 1.0
        return slots

    def apply_slots(dicts, slots, values):
        out = copy.deepcopy(dicts)
        for s, v in zip(slots, values):
            d = out[s["fis"]]
            if s["kind"] in ("mf", "scale", "lag"):
                varlist = vars_of(d, s["key"])
                var = varlist[s["var"]]
                mfs = mfs_of(var)
                mf = dict(mfs[s["mf"]])
                if s["kind"] == "mf":
                    p = np.asarray(as_array(mf["Parameters"]),
                                   dtype=float).ravel().copy()
                    p[s["param"]] = v
                    mf["Parameters"] = p.reshape(1, -1)
                    if "UpperParameters" in mf:
                        mf["UpperParameters"] = \
                            p.reshape(1, -1)
                else:
                    mf["LowerScale" if s["kind"] == "scale"
                       else "LowerLag"] = one(v)
                mfs[s["mf"]] = mf
                varlist[s["var"]] = set_var_mfs(var, mfs)
                d[s["key"]] = struct_list(
                    union_fields(varlist, VAR_FIELDS), varlist)
            else:
                rules = rules_of(d)
                rule = dict(rules[s["rule"]])
                arr = np.asarray(as_array(rule[s["clause"]]),
                                 dtype=float).ravel().copy()
                arr[s["idx"]] = v
                rule[s["clause"]] = arr.reshape(1, -1)
                rules[s["rule"]] = rule
                d["Rules"] = struct_list(RULE_FIELDS, rules)
            out[s["fis"]] = d
        # drop rules with an empty (0) consequent clause
        for i, d in enumerate(out):
            rules = [r for r in rules_of(d)
                     if np.all(np.asarray(
                         as_array(r["Consequent"]),
                         dtype=float).ravel() != 0)]
            if rules:
                d = dict(d)
                d["Rules"] = struct_list(RULE_FIELDS, rules)
                out[i] = d
        return out

    def slot_values(dicts, slots):
        vals = []
        for s in slots:
            d = dicts[s["fis"]]
            if s["kind"] in ("mf", "scale", "lag"):
                var = vars_of(d, s["key"])[s["var"]]
                mf = mfs_of(var)[s["mf"]]
                if s["kind"] == "mf":
                    vals.append(float(np.asarray(
                        as_array(mf["Parameters"]),
                        dtype=float).ravel()[s["param"]]))
                else:
                    vals.append(float(np.asarray(
                        as_array(mf["LowerScale"
                                    if s["kind"] == "scale"
                                    else "LowerLag"]),
                        dtype=float).ravel()[0]))
            else:
                rule = rules_of(d)[s["rule"]]
                vals.append(float(np.asarray(
                    as_array(rule[s["clause"]]),
                    dtype=float).ravel()[s["idx"]]))
        return np.array(vals, dtype=float)

    def b_get_tunable_values(it, a):
        name = "getTunableValues"
        if len(a) != 2:
            err(name, "getTunableValues(fis,paramset)")
        dicts, _ = system_fis_dicts(name, a[0])
        slots = build_slots(name, dicts, a[1])
        return slot_values(dicts, slots).reshape(1, -1)

    def b_set_tunable_values(it, a):
        name = "setTunableValues"
        if len(a) < 3:
            err(name, "setTunableValues(fis,paramset,values)")
        dicts, is_tr = system_fis_dicts(name, a[0])
        slots = build_slots(name, dicts, a[1])
        vals = num_vec(name, a[2], "values")
        if vals.size != len(slots):
            err(name, f"values {len(slots)} عنصر می‌خواهد")
        ignore = False
        for k, v in nv_pairs(name, a[3:]).items():
            if k == "ignoreinvalidparameters":
                ignore = bool(scalar(name, v, k))
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        keep_slots, keep_vals = [], []
        for s, v in zip(slots, vals):
            bad = not np.isfinite(v) or v < s["lo"] \
                or v > s["hi"] or (
                    "allowed" in s
                    and int(round(v)) not in s["allowed"])
            if bad and not ignore:
                err(name, "مقدار نامعتبر برای پارامتر "
                          "قابل‌تنظیم")
            if not bad:
                keep_slots.append(s)
                keep_vals.append(
                    int(round(v)) if "allowed" in s else v)
        out = apply_slots(dicts, keep_slots, keep_vals)
        if is_tr:
            return make_tree(a[0].data[0][0]["Name"], out,
                             tree_connections(a[0]))
        return fis_struct(out[0])

    # ---------- D4: fistree ----------
    def parse_endpoint(name, s):
        if "/" not in s:
            err(name, f"اتصال «{s}» صورت fis/variable می‌خواهد")
        fis_name, var = s.split("/", 1)
        return fis_name.strip(), var.strip()

    def connection_strings(v):
        if isinstance(v, StringArray):
            return [[text_of(x) for x in row] for row in v.data]
        if isinstance(v, CellArray):
            return [[text_of(x) for x in row] for row in v.data]
        t = text_of(v)
        if t is not None:
            return [[t]]
        return None

    def make_tree(tree_name, dicts, connections,
                  disable_checks=0.0):
        """connections: list of (src_fis,src_var,dst_fis,
        dst_var).  External inputs/outputs derived."""
        conn_dicts = [{
            "SourceFIS": c[0], "SourceOutput": c[1],
            "DestinationFIS": c[2], "DestinationInput": c[3]}
            for c in connections]
        dst = {(c[2], c[3]) for c in connections}
        src = {(c[0], c[1]) for c in connections}
        ext_in, ext_out = [], []
        for d in dicts:
            for var in vars_of(d, "Inputs"):
                key = (d["Name"], var["Name"])
                if key not in dst and \
                        f"{key[0]}/{key[1]}" not in ext_in:
                    ext_in.append(f"{key[0]}/{key[1]}")
            for var in vars_of(d, "Outputs"):
                key = (d["Name"], var["Name"])
                if key not in src and \
                        f"{key[0]}/{key[1]}" not in ext_out:
                    ext_out.append(f"{key[0]}/{key[1]}")
        fis_fields = union_fields([dict(d) for d in dicts],
                                  FIS_FIELDS)
        fis_sa = struct_list(fis_fields,
                             [dict(d) for d in dicts])
        return struct({
            "Name": tree_name,
            "FIS": fis_sa,
            "FuzzyInferenceSystems": fis_sa,
            "Connections": struct_list(
                ["SourceFIS", "SourceOutput",
                 "DestinationFIS", "DestinationInput"],
                conn_dicts),
            "Inputs": StringArray([[s] for s in ext_in])
            if ext_in else StringArray([[]]),
            "Outputs": StringArray([[s] for s in ext_out])
            if ext_out else StringArray([[]]),
            "DisableStructuralChecks": float(disable_checks)})

    def tree_connections(tree):
        d = tree.data[0][0]
        return [(c["SourceFIS"], c["SourceOutput"],
                 c["DestinationFIS"], c["DestinationInput"])
                for c in rows(d["Connections"])]

    def b_fistree(it, a):
        name = "fistree"
        if not 1 <= len(a) <= 5:
            err(name, "fistree(fisArray,connections)")
        v = a[0]
        if isinstance(v, CellArray):
            items = [x for row in v.data for x in row]
        elif isinstance(v, StructArray):
            items = [StructArray(v.fields, [[d]])
                     for d in rows(v)]
        else:
            err(name, "fisArray آرایهٔ FIS است")
        if not items or not all(is_fis(x) for x in items):
            err(name, "fisArray آرایهٔ FIS است")
        dicts = [fis_dict(x) for x in items]
        tree_name = "fistreemodel"
        disable = 0.0
        rest = list(a[1:])
        connections = None
        if rest:
            cs = connection_strings(rest[0])
            if cs is not None and not (
                    len(rest) >= 2
                    and text_of(rest[0]) is not None
                    and text_of(rest[0]).strip().lower()
                    in ("name", "disablestructuralchecks")):
                connections = []
                for row in cs:
                    if len(row) != 2 or any(
                            x is None for x in row):
                        err(name, "connections ماتریس Nx2 "
                                  "رشته‌ای است")
                    sf, sv = parse_endpoint(name, row[0])
                    df, dv = parse_endpoint(name, row[1])
                    connections.append((sf, sv, df, dv))
                rest = rest[1:]
        for k, val in nv_pairs(name, rest).items():
            if k == "name":
                tree_name = text_arg(name, val, "Name")
            elif k == "disablestructuralchecks":
                disable = scalar(name, val, k)
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        if connections is None:
            # legacy step-654: link same-named output/input
            produced = {}
            for d in dicts:
                for var in vars_of(d, "Outputs"):
                    produced[var["Name"]] = d["Name"]
            connections = []
            for d in dicts:
                for var in vars_of(d, "Inputs"):
                    if var["Name"] in produced and \
                            produced[var["Name"]] != d["Name"]:
                        connections.append(
                            (produced[var["Name"]],
                             var["Name"], d["Name"],
                             var["Name"]))
        if not disable:
            names = [d["Name"] for d in dicts]
            for sf, sv, df, dv in connections:
                for fis_name, var, key in (
                        (sf, sv, "Outputs"), (df, dv, "Inputs")):
                    match = [d for d in dicts
                             if d["Name"] == fis_name]
                    if not match:
                        err(name, f"نام FIS ناشناخته در اتصال: "
                                  f"{fis_name}")
                    if var not in [x["Name"] for x in
                                   vars_of(match[0], key)]:
                        err(name, f"متغیر {var} در {fis_name} "
                                  "نیست")
            if len(set(names)) != len(names) and connections:
                err(name, "نام FISها در درخت یکتا باشد")
        return make_tree(tree_name, dicts, connections, disable)

    def eval_tree(it, tree, X, npoints=None, dicts=None):
        name = "evalfis"
        d = tree.data[0][0]
        if dicts is None:
            dicts = [dict(x) for x in rows(d["FIS"])]
        connections = tree_connections(tree)
        ext_in = [text_of(x) for row in d["Inputs"].data
                  for x in row] \
            if isinstance(d["Inputs"], StringArray) else []
        ext_out = [text_of(x) for row in d["Outputs"].data
                   for x in row] \
            if isinstance(d["Outputs"], StringArray) else []
        X = num_mat(name, X, "input")
        if len(ext_in) == 1:
            X = X.reshape(-1, 1)
        elif X.shape[1] != len(ext_in):
            if X.size == len(ext_in):
                X = X.reshape(1, -1)
            else:
                err(name, f"input {len(ext_in)} ستون می‌خواهد")
        dst = {(c[2], c[3]) for c in connections}
        produced = {}
        for c in connections:
            produced.setdefault((c[2], c[3]), (c[0], c[1]))
        out = np.zeros((X.shape[0], len(ext_out)))
        for r in range(X.shape[0]):
            values = {}   # (fis,var) -> value
            for entry, val in zip(ext_in, X[r]):
                ef, ev = parse_endpoint(name, entry)
                for dd in dicts:
                    if dd["Name"] == ef:
                        values[(ef, ev)] = val
            pending = list(range(len(dicts)))
            done = set()
            while pending:
                progressed = False
                for i in list(pending):
                    dd = dicts[i]
                    ins = vars_of(dd, "Inputs")
                    row = []
                    ready = True
                    for var in ins:
                        key = (dd["Name"], var["Name"])
                        if key in produced:
                            src = produced[key]
                            if src not in values:
                                ready = False
                                break
                            row.append(values[src])
                        elif key in values:
                            row.append(values[key])
                        else:
                            ready = False
                            break
                    if not ready:
                        continue
                    args = [fis_struct(dd),
                            np.array([row], dtype=float)]
                    if npoints:
                        # internal spelling of the original
                        args += ["NumSamplesPoints", one(npoints)]
                    y = np.asarray(as_array(call_orig(
                        "evalfis", it, args)), dtype=float)
                    for var, val in zip(vars_of(dd, "Outputs"),
                                        y.ravel()):
                        values[(dd["Name"], var["Name"])] = val
                    pending.remove(i)
                    done.add(i)
                    progressed = True
                if not progressed:
                    err(name, "درخت FIS چرخه دارد یا ورودی "
                              "بی‌منبع است")
            for j, entry in enumerate(ext_out):
                ef, ev = parse_endpoint(name, entry)
                out[r, j] = values.get((ef, ev), np.nan)
        return out

    # ---------- D8: evalfis / gensurf ----------
    def eval_options(name, rest):
        """Returns (npoints, messages dict)."""
        msgs = {"EmptyOutputFuzzySetMessage": "warning",
                "NoRuleFiredMessage": "warning",
                "OutOfRangeInputValueMessage": "warning"}
        npoints = None
        if not rest:
            return npoints, msgs
        if len(rest) == 1 and isinstance(rest[0], StructArray) \
                and "NumSamplePoints" in rest[0].fields:
            d = rest[0].data[0][0]
            npoints = int(scalar(name, d["NumSamplePoints"],
                                 "NumSamplePoints"))
            for k in msgs:
                if k in d:
                    msgs[k] = str(d[k]).lower()
            return npoints, msgs
        for k, v in nv_pairs(name, rest).items():
            if k == "numsamplepoints":
                npoints = int(scalar(name, v,
                                     "NumSamplePoints"))
            else:
                match = [m for m in msgs if m.lower() == k]
                if not match:
                    err(name, f"گزینهٔ ناشناخته: {k}")
                msgs[match[0]] = text_arg(
                    name, v, match[0]).lower()
        if npoints is not None and npoints < 2:
            err(name, "NumSamplePoints دست‌کم ۲ است")
        return npoints, msgs

    def b_evalfis(it, a):
        name = "evalfis"
        if len(a) < 2:
            err(name, "evalfis(fis,input[,options])")
        if is_tree(a[0]):
            npoints, _ = eval_options(name, a[2:])
            return eval_tree(it, a[0], a[1], npoints)
        f = a[0] if is_fis(a[0]) else a[1] if is_fis(a[1]) \
            else None
        if f is None:
            return call_orig(name, it, a)
        X = a[1] if f is a[0] else a[0]
        npoints, msgs = eval_options(name, a[2:])
        d = fis_dict(f)
        # out-of-range check
        try:
            Xm = num_mat(name, X, "input")
            ins = vars_of(d, "Inputs")
            if len(ins) == 1:
                Xm = Xm.reshape(-1, 1)
            oor = False
            if Xm.shape[1] == len(ins):
                for j, var in enumerate(ins):
                    lo, hi = np.asarray(
                        as_array(var["Range"]),
                        dtype=float).ravel()
                    if np.any(Xm[:, j] < lo) or \
                            np.any(Xm[:, j] > hi):
                        oor = True
        except EvalError:
            oor = False
        if oor:
            mode = msgs["OutOfRangeInputValueMessage"]
            if mode == "error":
                err(name, "مقدار ورودی بیرون از بازه است")
            if mode == "warning":
                it.output.append(
                    "Warning: evalfis input value out of range")
        args = [f, X]
        if npoints:
            args += ["NumSamplesPoints", one(npoints)]
        y = call_orig(name, it, args)
        ya = np.asarray(as_array(y), dtype=float)
        if ya.size and np.any(~np.isfinite(ya)):
            for key, text in (
                    ("NoRuleFiredMessage",
                     "no rule fired"),
                    ("EmptyOutputFuzzySetMessage",
                     "empty output fuzzy set")):
                mode = msgs[key]
                if mode == "error":
                    err(name, text)
                if mode == "warning":
                    it.output.append(f"Warning: evalfis {text}")
                break
        return y

    def b_gensurf(it, a):
        name = "gensurf"
        if not a or not is_fis(a[0]):
            return call_orig(name, it, a,
                             nout=it._nout_stack[-1])
        if len(a) == 1:
            return call_orig(name, it, a,
                             nout=it._nout_stack[-1])
        if not (len(a) == 2 and isinstance(a[1], StructArray)
                and "NumGridPoints" in a[1].fields):
            return call_orig(name, it, a,
                             nout=it._nout_stack[-1])
        f = a[0]
        d = fis_dict(f)
        ins = vars_of(d, "Inputs")
        outs = vars_of(d, "Outputs")
        opt = a[1].data[0][0]
        idx = opt.get("InputIndex", "auto")
        if isinstance(idx, str):
            idx = [1, 2] if len(ins) >= 2 else [1]
        else:
            idx = [int(v) for v in num_vec(
                name, idx, "InputIndex")]
        if any(i < 1 or i > len(ins) for i in idx):
            err(name, "InputIndex بیرون از شمار ورودی‌هاست")
        oidx = opt.get("OutputIndex", "auto")
        oidx = 1 if isinstance(oidx, str) else int(
            scalar(name, oidx, "OutputIndex"))
        if not 1 <= oidx <= len(outs):
            err(name, "OutputIndex بیرون از شمار خروجی‌هاست")
        grid = num_vec(name, opt["NumGridPoints"],
                       "NumGridPoints")
        npts = [int(grid[0])] * len(idx) if grid.size == 1 \
            else [int(v) for v in grid]
        if len(npts) != len(idx):
            err(name, "NumGridPoints با InputIndex نمی‌خواند")
        ref = opt.get("ReferenceInputs", "auto")
        base = np.array([np.mean(np.asarray(
            as_array(v["Range"]), dtype=float))
            for v in ins])
        if not isinstance(ref, str):
            rv = num_vec(name, ref, "ReferenceInputs")
            if rv.size != len(ins):
                err(name, "ReferenceInputs به درازای شمار "
                          "ورودی‌هاست")
            for j in range(len(ins)):
                if j + 1 not in idx and np.isfinite(rv[j]):
                    base[j] = rv[j]
        npoints = int(scalar(name, opt.get(
            "NumSamplePoints", one(101)), "NumSamplePoints"))
        axes = [np.linspace(*np.asarray(
            as_array(ins[i - 1]["Range"]), dtype=float).ravel(),
            n) for i, n in zip(idx, npts)]
        if len(idx) == 1:
            pts = np.tile(base, (npts[0], 1))
            pts[:, idx[0] - 1] = axes[0]
            y = b_evalfis(it, [f, pts, struct(
                {"NumSamplePoints": float(npoints)})])
            Z = np.asarray(as_array(y), dtype=float) \
                [:, oidx - 1].reshape(-1, 1)
            return multi_out(it, [axes[0].reshape(-1, 1),
                                  np.empty((0, 0)), Z])
        Xg, Yg = np.meshgrid(axes[0], axes[1])
        pts = np.tile(base, (Xg.size, 1))
        pts[:, idx[0] - 1] = Xg.ravel()
        pts[:, idx[1] - 1] = Yg.ravel()
        y = b_evalfis(it, [f, pts, struct(
            {"NumSamplePoints": float(npoints)})])
        Z = np.asarray(as_array(y), dtype=float) \
            [:, oidx - 1].reshape(Xg.shape)
        return multi_out(it, [Xg, Yg, Z])

    # ---------- D2: tunefis ----------
    def metric_of(err_mat, metric):
        e = np.asarray(err_mat, dtype=float).ravel()
        if metric == "norm1":
            return float(np.sum(np.abs(e)))
        if metric == "norm2":
            return float(np.sqrt(np.sum(e ** 2)))
        return float(np.sqrt(np.mean(e ** 2)))

    def snap(slots, v):
        v = np.asarray(v, dtype=float).copy()
        for i, s in enumerate(slots):
            v[i] = min(max(v[i], s["blo"]), s["bhi"])
            if "allowed" in s:
                v[i] = min(s["allowed"],
                           key=lambda u: abs(u - v[i]))
        return v

    def optimize(method, cost, slots, x0, budget=400):
        """Deterministic seeded optimizers.  Returns
        (best_v, best_cost, evals)."""
        rng = np.random.default_rng(657)
        lo = np.array([s["blo"] for s in slots], dtype=float)
        hi = np.array([s["bhi"] for s in slots], dtype=float)
        span = np.maximum(hi - lo, 1e-12)
        evals = [0]

        def c(v):
            evals[0] += 1
            return cost(snap(slots, v))

        x0 = snap(slots, x0)
        best_v, best_c = x0.copy(), c(x0)
        if not slots:
            return best_v, best_c, evals[0]

        def consider(v):
            nonlocal best_v, best_c
            v = snap(slots, v)
            cv = c(v)
            if cv < best_c:
                best_v, best_c = v.copy(), cv
            return cv

        if method == "patternsearch":
            cur, cur_c = best_v.copy(), best_c
            steps = 0.25 * span
            while evals[0] < budget and \
                    np.max(steps / span) > 1e-7:
                improved = False
                for i in range(len(cur)):
                    for sgn in (1.0, -1.0):
                        if evals[0] >= budget:
                            break
                        trial = cur.copy()
                        trial[i] += sgn * max(
                            steps[i],
                            1.0 if "allowed" in slots[i]
                            else 0.0)
                        cv = consider(trial)
                        if cv < cur_c - 1e-15:
                            cur, cur_c = snap(slots, trial), cv
                            improved = True
                            break
                if not improved:
                    steps = steps / 2.0
        elif method == "ga":
            pop_n = 24
            pop = [x0] + [snap(slots, lo + rng.random(
                len(slots)) * span)
                for _ in range(pop_n - 1)]
            fits = [best_c] + [c(v) for v in pop[1:]]
            while evals[0] < budget:
                order = np.argsort(fits)
                pop = [pop[i] for i in order]
                fits = [fits[i] for i in order]
                if fits[0] < best_c:
                    best_v, best_c = pop[0].copy(), fits[0]
                children = pop[:2]
                while len(children) < pop_n:
                    def tourney():
                        idxs = rng.integers(0, pop_n, 3)
                        return pop[min(idxs,
                                       key=lambda i: fits[i])]
                    p1, p2 = tourney(), tourney()
                    mask = rng.random(len(slots)) < 0.5
                    child = np.where(mask, p1, p2)
                    mut = rng.random(len(slots)) < \
                        max(1.0 / len(slots), 0.05)
                    child = child + mut * rng.normal(
                        0, 0.1, len(slots)) * span
                    children.append(snap(slots, child))
                pop = children
                fits = fits[:2] + [c(v) for v in pop[2:]]
            order = np.argsort(fits)
            if fits[order[0]] < best_c:
                best_v = pop[order[0]].copy()
                best_c = fits[order[0]]
        elif method == "particleswarm":
            swarm_n = 24
            pos = [x0] + [snap(slots, lo + rng.random(
                len(slots)) * span)
                for _ in range(swarm_n - 1)]
            vel = [rng.normal(0, 0.1, len(slots)) * span
                   for _ in range(swarm_n)]
            fits = [best_c] + [c(v) for v in pos[1:]]
            pbest = [p.copy() for p in pos]
            pfit = list(fits)
            iters = max(1, (budget - evals[0]) // swarm_n)
            for itn in range(iters):
                w = 0.9 - 0.5 * itn / max(iters - 1, 1)
                for i in range(swarm_n):
                    vel[i] = w * vel[i] \
                        + 1.5 * rng.random(len(slots)) \
                        * (pbest[i] - pos[i]) \
                        + 1.5 * rng.random(len(slots)) \
                        * (best_v - pos[i])
                    pos[i] = snap(slots, pos[i] + vel[i])
                    fits[i] = c(pos[i])
                    if fits[i] < pfit[i]:
                        pbest[i], pfit[i] = pos[i].copy(), fits[i]
                    if fits[i] < best_c:
                        best_v, best_c = pos[i].copy(), fits[i]
        elif method == "simulannealbnd":
            cur, cur_c = best_v.copy(), best_c
            scale = max(abs(best_c), 1e-12)
            steps_total = budget - evals[0]
            for k in range(steps_total):
                frac = k / max(steps_total - 1, 1)
                temp = 0.05 * scale * (0.001 ** frac)
                trial = snap(slots, cur + rng.normal(
                    0, 0.1 * (1 - frac) + 0.001,
                    len(slots)) * span)
                cv = c(trial)
                if cv < cur_c or rng.random() < math.exp(
                        -(cv - cur_c) / max(temp, 1e-300)):
                    cur, cur_c = trial, cv
                if cv < best_c:
                    best_v, best_c = trial.copy(), cv
        return best_v, best_c, evals[0]

    def b_tunefis(it, a):
        name = "tunefis"
        if not 4 <= len(a) <= 5:
            err(name, "tunefis(fisin,paramset,in,out,options)")
        dicts, is_tr = system_fis_dicts(name, a[0])
        x = num_mat(name, a[2], "in")
        y = num_mat(name, a[3], "out")
        if x.shape[0] != y.shape[0]:
            err(name, "in و out هم‌ردیف‌اند")
        opts = {"Method": "ga", "OptimizationType": "tuning",
                "NumMaxRules": float("inf"),
                "DistanceMetric": "rmse", "Display": "none"}
        if len(a) == 5:
            if not (isinstance(a[4], StructArray)
                    and "Method" in a[4].fields):
                err(name, "options از tunefisOptions است")
            for k, v in a[4].data[0][0].items():
                opts[k] = v
        method = str(opts["Method"]).lower()
        otype = str(opts["OptimizationType"]).lower()
        metric = str(opts["DistanceMetric"]).lower()

        def evaluate(ds):
            if is_tr:
                return eval_tree(it, a[0], x, 201, dicts=ds)
            return np.asarray(as_array(call_orig(
                "evalfis", it,
                [fis_struct(ds[0]), x,
                 "NumSamplesPoints", one(201)])),
                dtype=float)

        def cost_of(ds):
            try:
                out = evaluate(ds)
            except EvalError:
                return 1e50
            if out.shape != y.shape:
                try:
                    out = out.reshape(y.shape)
                except ValueError:
                    return 1e50
            if not np.all(np.isfinite(out)):
                return 1e50 + float(np.sum(~np.isfinite(out)))
            return metric_of(out - y, metric)

        initial_cost = cost_of(dicts)
        initial_rmse = metric_of(
            evaluate(dicts) - y, "rmse") \
            if initial_cost < 1e49 else float("nan")

        if method == "anfis":
            if otype != "tuning" or metric != "rmse":
                err(name, "anfis فقط tuning و rmse را "
                          "پشتیبانی می‌کند")
            if is_tr or dicts[0]["Type"] != "sugeno" \
                    or "TypeReductionMethod" in dicts[0] \
                    or len(vars_of(dicts[0], "Outputs")) != 1:
                err(name, "anfis فقط سوگنوی نوع یک تک‌خروجی است")
            data = np.hstack([x, y])
            aopts = call_orig("anfisOptions", it, [
                "InitialFIS", fis_struct(dicts[0]),
                "EpochNumber", one(10),
                "DisplayANFISInformation", one(0),
                "DisplayErrorValues", one(0),
                "DisplayStepSize", one(0),
                "DisplayFinalResults", one(0)])
            fisout = call_orig("anfis", it, [data, aopts])
            out_dicts = [fis_dict(fisout)]
            final_cost = cost_of(out_dicts)
            evals = 10
            best_v = None
        elif otype == "learning":
            if len(dicts) != 1:
                err(name, "learning برای fistree ساخته نشده است")
            d = dicts[0]
            ins = vars_of(d, "Inputs")
            outs = vars_of(d, "Outputs")
            max_possible = 1
            for var in ins:
                max_possible *= max(1, len(mfs_of(var)))
            nmr = opts.get("NumMaxRules", float("inf"))
            nmr = float(np.asarray(as_array(nmr),
                                   dtype=float).ravel()[0]) \
                if not isinstance(nmr, (int, float)) else nmr
            nrules = int(min(max_possible, 128)) \
                if not np.isfinite(nmr) else \
                int(min(nmr, max_possible, 128))
            if nrules < 1:
                err(name, "NumMaxRules مثبت است")
            slots = []
            existing = rules_of(d)
            rng = np.random.default_rng(657)
            for ri in range(nrules):
                for ci, var in enumerate(ins):
                    nmf = len(mfs_of(var))
                    init = float(np.asarray(as_array(
                        existing[ri]["Antecedent"]),
                        dtype=float).ravel()[ci]) \
                        if ri < len(existing) else float(
                            rng.integers(1, nmf + 1))
                    slots.append({
                        "kind": "rule", "fis": 0, "rule": ri,
                        "clause": "Antecedent", "idx": ci,
                        "lo": 0, "hi": nmf,
                        "allowed": list(range(0, nmf + 1)),
                        "initial": init,
                        "blo": 0.0, "bhi": float(nmf)})
                for ci, var in enumerate(outs):
                    nmf = len(mfs_of(var))
                    init = float(np.asarray(as_array(
                        existing[ri]["Consequent"]),
                        dtype=float).ravel()[ci]) \
                        if ri < len(existing) else float(
                            rng.integers(1, nmf + 1))
                    slots.append({
                        "kind": "rule", "fis": 0, "rule": ri,
                        "clause": "Consequent", "idx": ci,
                        "lo": 1, "hi": nmf,
                        "allowed": list(range(1, nmf + 1)),
                        "initial": init,
                        "blo": 1.0, "bhi": float(nmf)})
            base = copy.deepcopy(dicts)
            base[0] = dict(base[0])
            base[0]["Rules"] = struct_list(RULE_FIELDS, [{
                "Antecedent": np.ones((1, len(ins))),
                "Consequent": np.ones((1, len(outs))),
                "Weight": one(1), "Connection": one(1)}
                for _ in range(nrules)])

            def learn_cost(v):
                ds = apply_slots(base, slots, v)
                # documented: duplicate antecedents removed
                seen, kept = set(), []
                for r in rules_of(ds[0]):
                    key = tuple(np.asarray(
                        as_array(r["Antecedent"]),
                        dtype=float).ravel())
                    if key not in seen:
                        seen.add(key)
                        kept.append(r)
                if not kept:
                    return 1e50
                ds[0] = dict(ds[0])
                ds[0]["Rules"] = struct_list(RULE_FIELDS, kept)
                return cost_of(ds)

            x0 = np.array([s["initial"] for s in slots],
                          dtype=float)
            best_v, final_cost, evals = optimize(
                method, learn_cost, slots, x0)
            out_dicts = apply_slots(base, slots, best_v)
            seen, kept = set(), []
            for r in rules_of(out_dicts[0]):
                key = tuple(np.asarray(
                    as_array(r["Antecedent"]),
                    dtype=float).ravel())
                if key not in seen:
                    seen.add(key)
                    kept.append(r)
            out_dicts[0] = dict(out_dicts[0])
            out_dicts[0]["Rules"] = struct_list(
                RULE_FIELDS, kept)
            final_cost = cost_of(out_dicts)
        else:
            slots = build_slots(name, dicts, a[1])
            x0 = slot_values(dicts, slots)
            best_v, final_cost, evals = optimize(
                method,
                lambda v: cost_of(apply_slots(dicts, slots, v)),
                slots, x0)
            out_dicts = apply_slots(dicts, slots, best_v)
            final_cost = cost_of(out_dicts)
        final_rmse = metric_of(evaluate(out_dicts) - y, "rmse") \
            if final_cost < 1e49 else float("nan")
        if str(opts.get("Display", "none")).lower() != "none":
            it.output.append(
                f"tunefis: {method} cost {initial_cost:.6g} "
                f"-> {final_cost:.6g}")
        fisout = make_tree(a[0].data[0][0]["Name"], out_dicts,
                           tree_connections(a[0])) if is_tr \
            else fis_struct(out_dicts[0])
        summary = struct({
            "Method": method,
            "OptimizationType": otype,
            "DistanceMetric": metric,
            "InitialRMSE": initial_rmse,
            "FinalRMSE": final_rmse,
            "InitialCost": initial_cost,
            "FinalCost": final_cost,
            "FunctionEvaluations": float(evals)})
        return multi_out(it, [fisout, summary])

    # ---------- D7: convert ----------
    def b_convert_to_struct(it, a):
        name = "convertToStruct"
        if len(a) != 1 or not is_fis(a[0]):
            err(name, "convertToStruct(fis)")
        d = fis_dict(a[0])
        type2 = "TypeReductionMethod" in d

        def var_legacy(var):
            mfs = []
            for mf in mfs_of(var):
                entry = {"name": mf["Name"], "type": mf["Type"],
                         "params": np.asarray(
                             as_array(mf["Parameters"]),
                             dtype=float).reshape(1, -1)}
                if type2:
                    entry["UpperParameters"] = np.asarray(
                        as_array(mf.get("UpperParameters",
                                        mf["Parameters"])),
                        dtype=float).reshape(1, -1)
                    entry["LowerScale"] = np.asarray(
                        as_array(mf.get("LowerScale", one(1))),
                        dtype=float).reshape(1, -1)
                    entry["LowerLag"] = np.asarray(
                        as_array(mf.get("LowerLag", one(0.2))),
                        dtype=float).reshape(1, -1)
                mfs.append(entry)
            fields = ["name", "type", "params"] + (
                ["UpperParameters", "LowerScale", "LowerLag"]
                if type2 else [])
            return {"name": var["Name"],
                    "range": np.asarray(
                        as_array(var["Range"]),
                        dtype=float).reshape(1, -1),
                    "mf": struct_list(fields, mfs)}

        rules = [{"antecedent": np.asarray(
                      as_array(r["Antecedent"]), dtype=float),
                  "consequent": np.asarray(
                      as_array(r["Consequent"]), dtype=float),
                  "weight": np.asarray(
                      as_array(r["Weight"]), dtype=float),
                  "connection": np.asarray(
                      as_array(r["Connection"]), dtype=float)}
                 for r in rules_of(d)]
        out = {"name": d["Name"], "type": d["Type"],
               "andMethod": d["AndMethod"],
               "orMethod": d["OrMethod"],
               "impMethod": d["ImpMethod"],
               "aggMethod": d["AggMethod"],
               "defuzzMethod": d["DefuzzificationMethod"]}
        if type2:
            out["TypeReductionMethod"] = \
                d["TypeReductionMethod"]
        out["input"] = struct_list(
            ["name", "range", "mf"],
            [var_legacy(v) for v in vars_of(d, "Inputs")])
        out["output"] = struct_list(
            ["name", "range", "mf"],
            [var_legacy(v) for v in vars_of(d, "Outputs")])
        out["rule"] = struct_list(
            ["antecedent", "consequent", "weight",
             "connection"], rules)
        return struct(out)

    def b_convertfis(it, a):
        name = "convertfis"
        if len(a) != 1:
            err(name, "convertfis(fis)")
        if is_fis(a[0]):
            return a[0]
        if not (isinstance(a[0], StructArray)
                and a[0].size == 1 and "type" in a[0].fields):
            err(name, "fis ساختار قدیمی FIS است")
        d = a[0].data[0][0]
        type2 = "TypeReductionMethod" in d

        def var_from(var):
            nonlocal type2
            mfs = []
            for mf in rows(var["mf"]):
                entry = {"Name": mf["name"], "Type": mf["type"],
                         "Parameters": np.asarray(
                             as_array(mf["params"]),
                             dtype=float).reshape(1, -1)}
                if "LowerScale" in mf:
                    type2 = True
                    entry["UpperParameters"] = np.asarray(
                        as_array(mf.get("UpperParameters",
                                        mf["params"])),
                        dtype=float).reshape(1, -1)
                    entry["LowerScale"] = np.asarray(
                        as_array(mf["LowerScale"]),
                        dtype=float).reshape(1, -1)
                    entry["LowerLag"] = np.asarray(
                        as_array(mf.get("LowerLag", one(0.2))),
                        dtype=float).reshape(1, -1)
                mfs.append(entry)
            fields = MF_FIELDS + (
                ["UpperParameters", "LowerScale", "LowerLag"]
                if any("LowerScale" in m for m in mfs) else [])
            for m in mfs:
                for k in fields:
                    m.setdefault(k, one(0))
            return {"Name": var["name"],
                    "Range": np.asarray(
                        as_array(var["range"]),
                        dtype=float).reshape(1, -1),
                    "MembershipFunctions": struct_list(
                        fields, mfs)}

        inputs = [var_from(v) for v in rows(d["input"])]
        outputs = [var_from(v) for v in rows(d["output"])]
        rules = [{"Antecedent": np.asarray(
                      as_array(r["antecedent"]), dtype=float),
                  "Consequent": np.asarray(
                      as_array(r["consequent"]), dtype=float),
                  "Weight": np.asarray(
                      as_array(r["weight"]), dtype=float),
                  "Connection": np.asarray(
                      as_array(r["connection"]), dtype=float)}
                 for r in rows(d["rule"])]
        out = {"Name": d["name"], "Type": d["type"],
               "AndMethod": d["andMethod"],
               "OrMethod": d["orMethod"],
               "ImpMethod": d["impMethod"],
               "AggMethod": d["aggMethod"],
               "DefuzzificationMethod": d["defuzzMethod"],
               "Inputs": struct_list(VAR_FIELDS, inputs),
               "Outputs": struct_list(VAR_FIELDS, outputs),
               "Rules": struct_list(RULE_FIELDS, rules)}
        if type2:
            out["TypeReductionMethod"] = d.get(
                "TypeReductionMethod", "karnikmendel")
        return fis_struct(out)

    # ---------- D8: plotfis descriptor ----------
    def b_plotfis(it, a):
        name = "plotfis"
        if len(a) != 1:
            err(name, "plotfis(fis)")
        if is_tree(a[0]):
            d = a[0].data[0][0]
            dicts = rows(d["FIS"])
            return struct({
                "Name": d["Name"], "Type": "fistree",
                "NumInputs": float(len(rows(
                    d["Inputs"].data)) if isinstance(
                        d["Inputs"], StringArray) else 0),
                "NumOutputs": float(len(rows(
                    d["Outputs"].data)) if isinstance(
                        d["Outputs"], StringArray) else 0),
                "NumRules": float(sum(
                    len(rules_of(x)) for x in dicts)),
                "NumFIS": float(len(dicts)),
                "NumConnections": float(len(
                    tree_connections(a[0]))),
                "InputNames": CellArray([[
                    text_of(x) for row in d["Inputs"].data
                    for x in row]]),
                "OutputNames": CellArray([[
                    text_of(x) for row in d["Outputs"].data
                    for x in row]])})
        if not is_fis(a[0]):
            err(name, "plotfis(fis)")
        d = fis_dict(a[0])
        return struct({
            "Name": d["Name"], "Type": d["Type"],
            "NumInputs": float(len(vars_of(d, "Inputs"))),
            "NumOutputs": float(len(vars_of(d, "Outputs"))),
            "NumRules": float(len(rules_of(d))),
            "InputNames": CellArray(
                [[v["Name"] for v in vars_of(d, "Inputs")]]),
            "OutputNames": CellArray(
                [[v["Name"] for v in vars_of(d, "Outputs")]])})

    # ---------- class / isa / isobject ----------
    def object_class(v):
        if is_tree(v):
            return "fistree"
        if isinstance(v, StructArray) and v.size >= 1:
            fields = set(v.fields)
            if fields == set(SET_FIELDS):
                t = v.data[0][0].get("Type")
                return "fuzzy.tuning.RuleSettings" \
                    if t == "rule" else \
                    "fuzzy.tuning.VariableSettings"
            if fields in ({"Name", "Type", "Parameters",
                           "IsTunable"},
                          {"Name", "Type", "Parameters",
                           "IsTunable", "LowerScale",
                           "LowerLag"}):
                return "fuzzy.tuning." \
                    "MembershipFunctionSettings"
            if fields == {"Minimum", "Maximum", "Free"}:
                return "fuzzy.tuning.NumericParameters"
            if fields == {"AllowNot", "AllowEmpty", "Free"}:
                return "fuzzy.tuning.ClauseParameters"
            if v.size == 1 and fields == {
                    "NumSamplePoints",
                    "EmptyOutputFuzzySetMessage",
                    "NoRuleFiredMessage",
                    "OutOfRangeInputValueMessage"}:
                return "evalfisOptions"
            if v.size == 1 and fields == {
                    "InputIndex", "OutputIndex",
                    "NumGridPoints", "ReferenceInputs",
                    "NumSamplePoints"}:
                return "gensurfOptions"
            if v.size == 1 and fields == {
                    "Method", "OptimizationType",
                    "NumMaxRules", "UseParallel",
                    "DistanceMetric", "Display"}:
                return "tunefisOptions"
        return None

    def b_class(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return call_orig("class", it, a)

    def b_isa(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            t = text_of(a[1])
            if oc and t is not None:
                return np.array([[t.strip() == oc]], dtype=bool)
        return call_orig("isa", it, a)

    def b_isobject(it, a):
        if a and object_class(a[0]):
            return np.array([[True]], dtype=bool)
        return call_orig("isobject", it, a)

    # ---------- registration ----------
    override("mf2mf", b_mf2mf,
             "هر ۱۳ نوع MF با تطابق گذر نیم‌ارتفاع و سکوی اوج "
             "تبدیل می‌شود؛ sigmf نیز هست.", arity=(4, 1))
    override("genfis1", b_genfis1,
             "inmftype به ازای هر ورودی و outmftype چهارم "
             "افزوده شد.", arity=(4, 1))
    override("genfis2", b_genfis2,
             "صورت مستند Xin/Xout با radii برداری و xBounds و "
             "options افزوده شد.", arity=(5, 1))
    override("genfis3", b_genfis3,
             "صورت مستند Xin/Xout با type و numClusters و "
             "options FCM افزوده شد.", arity=(5, 1))
    override("gensurfOptions", b_gensurf_options,
             "فیلدهای مستند InputIndex و OutputIndex و "
             "NumGridPoints و ReferenceInputs و "
             "NumSamplePoints.")
    override("tunefisOptions", b_tunefis_options,
             "Method simulannealbnd و NumMaxRules افزوده شد.")
    override("tunefis", b_tunefis,
             "هر پنج روش مستند و learning و تنظیم قاعده "
             "اجرا می‌شود.", arity=(5, 2))
    override("getTunableSettings", b_get_tunable,
             "شکل مستند VariableSettings و RuleSettings با "
             "Free و Minimum و Maximum و AllowNot.")
    override("setTunable", b_set_tunable,
             "Free همهٔ پارامترها را نیز می‌نشاند.")
    override("fistree", b_fistree,
             "اتصال صریح Nx2 رشته‌ای و فیلدهای مستند FIS و "
             "Inputs و Outputs و DisableStructuralChecks.",
             arity=(-1, 1))
    override("convertToStruct", b_convert_to_struct,
             "عدم‌قطعیت نوع دوم نگه داشته می‌شود.")
    override("convertfis", b_convertfis,
             "ساختار نوع دوم به FIS نوع دوم برمی‌گردد.")
    override("plotfis", b_plotfis,
             "fistree را نیز توصیف می‌کند؛ شکل نمی‌کشد.")
    override("evalfis", b_evalfis,
             "شیء evalfisOptions و fistree و پیام‌های "
             "warning/error خوانده می‌شود.", arity=(4, 1))
    override("gensurf", b_gensurf,
             "شیء gensurfOptions خوانده می‌شود.",
             arity=(4, 3))
    override("class", b_class,
             "کلاس تنظیمات و گزینه‌ها و fistree را می‌دهد.")
    override("isa", b_isa,
             "کلاس تنظیمات و گزینه‌ها و fistree را می‌شناسد.")
    override("isobject", b_isobject,
             "تنظیمات و گزینه‌ها و fistree شیء شمرده می‌شوند.")
    S["getTunableValues"] = (
        b_get_tunable_values,
        "values = getTunableValues(fis,paramset)\nمقدار "
        "پارامترهای آزاد قابل‌تنظیم را به ترتیب paramset "
        "برمی‌گرداند.\n"
        "مثال: fis=mamfis('NumInputs',1,'NumOutputs',1); "
        "[in,out]=getTunableSettings(fis); "
        "s=numel(getTunableValues(fis,[in;out]))",
        (2, 1), CAT)
    S["setTunableValues"] = (
        b_set_tunable_values,
        "fis = setTunableValues(fis,paramset,values)\nمقدار "
        "پارامترهای آزاد قابل‌تنظیم را می‌نشاند؛ گزینهٔ "
        "'IgnoreInvalidParameters' مقدار نامعتبر را رد "
        "می‌کند.\n"
        "مثال: fis=mamfis('NumInputs',1,'NumOutputs',1); "
        "[in,out]=getTunableSettings(fis); "
        "v=getTunableValues(fis,[in;out]); "
        "f2=setTunableValues(fis,[in;out],v); "
        "s=numel(f2.Rules)",
        (-1, 1), CAT)
    return S
