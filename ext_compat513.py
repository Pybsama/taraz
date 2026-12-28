# -*- coding: utf-8 -*-
"""گام ۵۱۳ — بستن نقص‌های Fuzzy Logic فازینگ ۵۱۰ (D1 تا D6).

قرارداد هر حکم از صفحه‌های رسمی MathWorks خوانده شد (فهرست در
compat513-fa.md). D1 کلاس fismf/fisvar (و fisrule/fismftype2)؛
D2 صورت شیئی evalmf(mf,x) و [yUpper,yLower]=evalmf(mfT2,x)؛
D3 صورت متغیری addMF(varIn,...) و گزینهٔ VariableType؛
D4 سازندهٔ fisrule (پیش‌فرض، متنی، عددی)؛ D5 ماندهٔ نوع دوم
(sugfistype2 و fismftype2 و convertToType1 و convertToType2)؛
D6 نیمه: writeFIS مستند ساخته شد، readFIS در سند نیست (فقط
readfis کوچک‌نویس) و رد شد. نمایش زیرین همان struct گام‌های
۴۱۰/۴۱۳/۵۱۰ است؛ این ماژول پس از آن‌ها بار می‌شود و نام‌های
موجود را با گرفتن اصلشان override می‌کند.
"""
import copy
import itertools
import os
import re


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "کنترل و سیستم"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)

    def err(msg):
        raise EvalError(msg)

    VAR_FIELDS = ["Name", "Range", "MembershipFunctions"]
    MF_FIELDS = ["Name", "Type", "Parameters"]
    MF2_FIELDS = ["Name", "Type", "UpperParameters",
                  "LowerScale", "LowerLag"]
    RULE_FIELDS = ["Antecedent", "Consequent", "Weight",
                   "Connection"]
    RULE2_FIELDS = ["Description"] + RULE_FIELDS
    FIS_FIELDS = ["Name", "Type", "AndMethod", "OrMethod",
                  "ImpMethod", "AggMethod",
                  "DefuzzificationMethod", "Inputs", "Outputs",
                  "Rules"]
    MF_NPARAM = {"trimf": 3, "trapmf": 4, "gaussmf": 2,
                 "gauss2mf": 4, "gbellmf": 3, "sigmf": 2,
                 "dsigmf": 4, "psigmf": 4, "pimf": 4, "smf": 2,
                 "zmf": 2, "linsmf": 2, "linzmf": 2,
                 "constant": 1}
    SCALAR_LAG = ("gaussmf", "gbellmf", "sigmf", "smf", "zmf")
    # documented fismftype2/addMF defaults
    LOWER_SCALE0 = 1.0
    LOWER_LAG0 = 0.2

    def struct_list(sa):
        return [d for row in sa.data for d in row]

    def make_structs(fields, dicts):
        if not dicts:
            return StructArray(fields, [[]])
        return StructArray(fields, [[dict(d) for d in dicts]])

    def is_fis(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and set(FIS_FIELDS) <= set(v.fields)

    def is_type2_fis(v):
        return is_fis(v) and "TypeReductionMethod" in v.fields

    def fis_dict(f):
        return f.data[0][0]

    def num_vec(v, name, what):
        if isinstance(v, np.ndarray) and v.dtype != object \
                and not np.iscomplexobj(v):
            a = np.asarray(v, dtype=float)
            if a.ndim <= 2 and min(a.shape + (1,)) == 1 \
                    and a.size and np.all(np.isfinite(a)):
                return a.ravel()
        err(f"{name}: {what} بردار عددی متناهی باشد")

    def scalar_num(v, name, what):
        a = num_vec(v, name, what)
        if len(a) != 1:
            err(f"{name}: {what} اسکالر باشد")
        return float(a[0])

    def pairs(a, name):
        if len(a) % 2:
            err(f"{name}: گزینه‌ها جفت نام-مقدارند")
        out = []
        for i in range(0, len(a), 2):
            key = text_of(a[i])
            if key is None:
                err(f"{name}: نام گزینه رشته باشد")
            out.append((key.strip(), a[i + 1]))
        return out

    # ---------- object identity (D1) ----------
    def object_class(v):
        if not isinstance(v, StructArray) or v.size == 0:
            return None
        fields = set(v.fields)
        if is_fis(v):
            d = fis_dict(v)
            if is_type2_fis(v):
                return "mamfistype2" if d["Type"] == "mamdani" \
                    else "sugfistype2"
            return "mamfis" if d["Type"] == "mamdani" else "sugfis"
        if {"Name", "Type", "UpperParameters", "LowerScale",
                "LowerLag"} <= fields:
            return "fismftype2"
        if fields == set(MF_FIELDS):
            return "fismf"
        if fields == set(VAR_FIELDS):
            return "fisvar"
        if fields in (set(RULE_FIELDS), set(RULE2_FIELDS)):
            return "fisrule"
        return None

    def class513(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa513(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return np.array([[name.strip() == oc]], dtype=bool)
        return ORIG["isa"](it, a)

    def isobject513(it, a):
        if a and object_class(a[0]):
            return np.array([[True]], dtype=bool)
        return ORIG["isobject"](it, a)

    # ---------- membership-function evaluation ----------
    def check_params(kind, p, name):
        if kind not in MF_NPARAM and kind != "linear":
            err(f"{name}: نوع تابع عضویت '{kind}' شناخته نیست")
        if kind == "linear":
            if len(p) < 2:
                err(f"{name}: پارامتر linear دست‌کم دو عدد است")
        elif len(p) != MF_NPARAM[kind]:
            err(f"{name}: {kind} {MF_NPARAM[kind]} پارامتر "
                f"می‌خواهد، {len(p)} آمد")
        if kind == "trimf" and not (p[0] <= p[1] <= p[2]
                                    and p[0] < p[2]):
            err(f"{name}: پارامتر trimf صعودی [a b c] باشد")
        if kind in ("trapmf", "pimf") and not (
                p[0] <= p[1] <= p[2] <= p[3] and p[0] < p[3]):
            err(f"{name}: پارامتر {kind} صعودی باشد")
        if kind in ("smf", "zmf", "linsmf", "linzmf") \
                and not p[0] <= p[1]:
            err(f"{name}: پارامتر {kind} [a b] با a<=b باشد")
        if kind in ("gaussmf", "gbellmf") and p[0] == 0:
            err(f"{name}: پارامتر نخست {kind} ناصفر باشد")
        if kind == "gauss2mf" and (p[0] == 0 or p[2] == 0
                                   or p[1] > p[3]):
            err(f"{name}: پارامتر gauss2mf [sig1 c1 sig2 c2] "
                "با sigma ناصفر و c1<=c2 باشد")
        return p

    def mf_eval(kind, x, p):
        x = np.asarray(x, dtype=float)
        if kind == "trimf":
            a, b, c = p
            left = np.ones_like(x) if a == b else np.clip(
                (x - a) / (b - a), 0, 1)
            right = np.ones_like(x) if b == c else np.clip(
                (c - x) / (c - b), 0, 1)
            return np.minimum(left, right) * (x >= a) * (x <= c)
        if kind == "trapmf":
            a, b, c, d = p
            left = np.ones_like(x) if a == b else np.clip(
                (x - a) / (b - a), 0, 1)
            right = np.ones_like(x) if c == d else np.clip(
                (d - x) / (d - c), 0, 1)
            return np.minimum(left, right) * (x >= a) * (x <= d)
        if kind == "gaussmf":
            return np.exp(-0.5 * ((x - p[1]) / p[0]) ** 2)
        if kind == "gauss2mf":
            s1, c1, s2, c2 = p
            return np.where(
                x < c1, np.exp(-0.5 * ((x - c1) / s1) ** 2),
                np.where(x > c2,
                         np.exp(-0.5 * ((x - c2) / s2) ** 2), 1.0))
        if kind == "gbellmf":
            return 1.0 / (1.0 + np.abs((x - p[2]) / p[0])
                          ** (2 * p[1]))
        if kind == "sigmf":
            z = p[0] * (x - p[1])
            return np.where(z >= 0, 1 / (1 + np.exp(-z)),
                            np.exp(z) / (1 + np.exp(z)))
        if kind == "dsigmf":
            return mf_eval("sigmf", x, p[:2]) \
                - mf_eval("sigmf", x, p[2:])
        if kind == "psigmf":
            return mf_eval("sigmf", x, p[:2]) \
                * mf_eval("sigmf", x, p[2:])
        if kind in ("smf", "zmf"):
            t = np.clip((x - p[0]) / (p[1] - p[0]), 0, 1) \
                if p[1] > p[0] else (x >= p[1]).astype(float)
            s = np.where(t <= 0.5, 2 * t ** 2, 1 - 2 * (1 - t) ** 2)
            return s if kind == "smf" else 1.0 - s
        if kind in ("linsmf", "linzmf"):
            y = np.clip((x - p[0]) / (p[1] - p[0]), 0, 1) \
                if p[1] > p[0] else (x >= p[1]).astype(float)
            return y if kind == "linsmf" else 1.0 - y
        if kind == "pimf":
            return mf_eval("smf", x, p[:2]) \
                * mf_eval("zmf", x, p[2:])
        if kind == "constant":
            return np.full_like(x, p[0])
        err(f"evalmf: نوع '{kind}' این‌جا ارزیابی نمی‌شود")

    def mf_centre(kind, p):
        if kind == "trimf":
            return p[1]
        if kind in ("trapmf", "pimf"):
            return 0.5 * (p[1] + p[2])
        if kind == "gauss2mf":
            return 0.5 * (p[1] + p[3])
        if kind in ("dsigmf", "psigmf"):
            return 0.5 * (p[1] + p[3])
        return None

    def lower_eval(kind, x, p, mu_upper, scale, lag):
        """Lower MF from the documented LowerScale/LowerLag
        semantics: the lower MF becomes positive where the upper
        reaches lag, and its maximum is scale.  A two-element lag
        applies its first value on the left side and its second
        on the right (documented); the side split at the MF
        centre is this lane's reading (compat513-fa.md)."""
        lag = np.asarray(lag, dtype=float).ravel()
        if len(lag) == 2 and lag[0] != lag[1]:
            centre = mf_centre(kind, p)
            if centre is None:
                err(f"evalmf: LowerLag برداری برای {kind} نیست")
            side = np.where(np.asarray(x, dtype=float) <= centre,
                            lag[0], lag[1])
        else:
            side = np.full_like(np.asarray(x, dtype=float), lag[0])
        out = np.zeros_like(mu_upper)
        ok = side < 1.0
        out[ok] = scale * np.clip(
            (mu_upper[ok] - side[ok]) / (1.0 - side[ok]), 0, 1)
        return out

    def mf_bounds(m, x):
        kind = str(m["Type"]).strip().lower()
        p = np.asarray(m["UpperParameters"]
                       if "UpperParameters" in m
                       else m["Parameters"], dtype=float).ravel()
        mu = mf_eval(kind, x, p)
        scale = float(np.asarray(
            m.get("LowerScale", [[LOWER_SCALE0]])).ravel()[0])
        lag = np.asarray(m.get("LowerLag", [[LOWER_LAG0]]),
                         dtype=float)
        return mu, lower_eval(kind, x, p, mu, scale, lag)

    # ---------- D2: evalmf object form ----------
    def evalmf513(it, a):
        if a and object_class(a[0]) in ("fismf", "fismftype2"):
            if len(a) != 2:
                err("evalmf: evalmf(mf,x) می‌خواهد")
            if not (isinstance(a[1], np.ndarray)
                    and a[1].dtype != object
                    and not np.iscomplexobj(a[1])):
                err("evalmf: x آرایهٔ عددی باشد")
            x = np.asarray(a[1], dtype=float)
            mfs = struct_list(a[0])
            type2 = object_class(a[0]) == "fismftype2"
            if len(mfs) == 1:
                m = mfs[0]
                if type2:
                    upper, lower = mf_bounds(m, x)
                else:
                    kind = str(m["Type"]).strip().lower()
                    upper = mf_eval(
                        kind, x,
                        np.asarray(m["Parameters"],
                                   dtype=float).ravel())
                    lower = None
            else:
                if x.ndim == 2 and min(x.shape) > 1:
                    err("evalmf: برای بردار MF، x اسکالر یا بردار "
                        "باشد")
                xv = x.ravel()
                ups, lows = [], []
                for m in mfs:
                    if type2:
                        u, l = mf_bounds(m, xv)
                        ups.append(u)
                        lows.append(l)
                    else:
                        kind = str(m["Type"]).strip().lower()
                        ups.append(mf_eval(
                            kind, xv,
                            np.asarray(m["Parameters"],
                                       dtype=float).ravel()))
                upper = np.vstack(ups)
                lower = np.vstack(lows) if type2 else None
            if type2:
                if it._nout_stack[-1] >= 2:
                    return multi_out(it, [upper, lower])
                return upper
            return upper
        return ORIG["evalmf"](it, a)

    # ---------- fisvar default name (documented "var") ----------
    def fisvar513(it, a):
        out = ORIG["fisvar"](it, a)
        has_name = any(text_of(v) is not None
                       and text_of(v).strip().lower() == "name"
                       for v in a)
        if not has_name:
            out = copy.deepcopy(out)
            out.data[0][0]["Name"] = "var"
        return out

    # ---------- D5: fismftype2 ----------
    def lag_value(value, kind, name):
        lag = num_vec(value, name, "LowerLag")
        if len(lag) not in (1, 2) or np.any(lag < 0) \
                or np.any(lag > 1):
            err(f"{name}: LowerLag اسکالر یا بردار دوتایی "
                "میان 0 و 1 باشد")
        if len(lag) == 2 and kind in SCALAR_LAG:
            err(f"{name}: LowerLag برای {kind} فقط اسکالر است")
        if kind in ("gaussmf", "gauss2mf", "gbellmf", "sigmf",
                    "dsigmf", "psigmf") and np.any(lag >= 1):
            err(f"{name}: LowerLag برای {kind} کمتر از 1 باشد")
        return lag

    def lag_default(kind):
        if kind in SCALAR_LAG:
            return np.array([[LOWER_LAG0]])
        return np.array([[LOWER_LAG0, LOWER_LAG0]])

    def make_mf2(mf_name, kind, params, scale, lag):
        return {"Name": mf_name, "Type": kind,
                "UpperParameters": np.asarray(
                    params, dtype=float).reshape(1, -1),
                "LowerScale": np.array([[float(scale)]]),
                "LowerLag": np.asarray(
                    lag, dtype=float).reshape(1, -1)}

    def fismftype2(it, a):
        name = "fismftype2"
        mf_name, kind, params = "mf", "trimf", [0.0, 0.5, 1.0]
        scale, lag = LOWER_SCALE0, None
        rest = list(a)
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() not in (
                    "name", "lowerscale", "lowerlag"):
            kind = text_of(rest[0]).strip().lower()
            if len(rest) < 2:
                err("fismftype2: fismftype2(type,upperParameters) "
                    "می‌خواهد")
            params = num_vec(rest[1], name, "upperParameters")
            rest = rest[2:]
        for key, value in pairs(rest, name):
            lk = key.lower()
            if lk == "name":
                mf_name = text_of(value)
                if mf_name is None:
                    err("fismftype2: Name رشته باشد")
            elif lk == "lowerscale":
                scale = scalar_num(value, name, "LowerScale")
                if not 0 < scale <= 1:
                    err("fismftype2: LowerScale مثبت و حداکثر 1 "
                        "باشد")
            elif lk == "lowerlag":
                lag = lag_value(value, kind, name)
            else:
                err(f"fismftype2: گزینهٔ '{key}' شناخته نیست")
        p = check_params(kind, np.asarray(params, dtype=float),
                         name)
        if kind in ("constant", "linear"):
            err(f"fismftype2: نوع '{kind}' تابع عضویت نوع دوم "
                "نیست")
        if lag is None:
            lag = lag_default(kind)
        return make_structs(
            MF2_FIELDS, [make_mf2(mf_name, kind, p, scale, lag)])

    # ---------- D3: addMF variable form + VariableType ----------
    def unique_mf_name(mfs, wanted):
        if wanted is not None:
            if any(m["Name"] == wanted for m in mfs):
                err(f"addMF: نام MF '{wanted}' تکراری است")
            return wanted
        k = len(mfs) + 1
        while any(m["Name"] == f"mf{k}" for m in mfs):
            k += 1
        return f"mf{k}"

    def add_mf_var(var, rest):
        name = "addMF"
        opts = {}
        core = list(rest)
        while len(core) >= 2:
            key = text_of(core[-2])
            if key is None or key.strip().lower() not in (
                    "name", "lowerscale", "lowerlag"):
                break
            opts[key.strip().lower()] = core[-1]
            core = core[:-2]
        if len(core) == 0:
            kind, params = "trimf", np.array([0.0, 0.5, 1.0])
        elif len(core) == 2:
            kind = text_of(core[0])
            if kind is None:
                err("addMF: mfType رشته باشد")
            kind = kind.strip().lower()
            params = num_vec(core[1], name, "parameters")
        else:
            err("addMF: addMF(varIn[,type,parameters]) می‌خواهد")
        p = check_params(kind, params, name)
        out = copy.deepcopy(var)
        vd = out.data[0][0]
        mfs_sa = vd["MembershipFunctions"]
        mfs = [dict(m) for m in struct_list(mfs_sa)]
        existing2 = "LowerScale" in mfs_sa.fields and bool(mfs)
        want2 = existing2 or "lowerscale" in opts \
            or "lowerlag" in opts
        if mfs and not existing2 and want2:
            err("addMF: متغیر تابع عضویت نوع یک دارد؛ "
                "LowerScale/LowerLag نمی‌پذیرد")
        mf_name = None
        if "name" in opts:
            mf_name = text_of(opts["name"])
            if mf_name is None or not mf_name.strip():
                err("addMF: Name رشتهٔ ناتهی باشد")
        mf_name = unique_mf_name(mfs, mf_name)
        if want2:
            if kind in ("constant", "linear"):
                err(f"addMF: نوع '{kind}' تابع عضویت نوع دوم "
                    "نیست")
            scale = LOWER_SCALE0
            if "lowerscale" in opts:
                scale = scalar_num(opts["lowerscale"], name,
                                   "LowerScale")
                if not 0 < scale <= 1:
                    err("addMF: LowerScale مثبت و حداکثر 1 باشد")
            lag = lag_value(opts["lowerlag"], kind, name) \
                if "lowerlag" in opts else lag_default(kind)
            mfs.append(make_mf2(mf_name, kind, p, scale, lag))
            vd["MembershipFunctions"] = make_structs(
                MF2_FIELDS, mfs)
        else:
            mfs.append({"Name": mf_name, "Type": kind,
                        "Parameters": p.reshape(1, -1)})
            vd["MembershipFunctions"] = make_structs(
                MF_FIELDS, mfs)
        return out

    def find_var_kind(d, var_name):
        hits = []
        for kind, key in (("input", "Inputs"),
                          ("output", "Outputs")):
            for i, v in enumerate(struct_list(d[key])):
                if v["Name"] == var_name:
                    hits.append((kind, key, i))
        return hits

    def strip_output_lower(f):
        """Type-2 Sugeno outputs are type-1 (documented): drop
        any Lower fields an earlier layer attached to them."""
        d = fis_dict(f)
        outputs = []
        changed = False
        for v in struct_list(d["Outputs"]):
            mfs = []
            for m in struct_list(v["MembershipFunctions"]):
                if "LowerScale" in m:
                    changed = True
                mfs.append({k: m[k] for k in MF_FIELDS})
            v = dict(v)
            v["MembershipFunctions"] = make_structs(MF_FIELDS, mfs)
            outputs.append(v)
        if not changed:
            return f
        d2 = dict(d)
        d2["Outputs"] = make_structs(VAR_FIELDS, outputs)
        fields = list(FIS_FIELDS) + [k for k in d2
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d2]])

    def add_mf513(it, a):
        if a and object_class(a[0]) == "fisvar":
            return add_mf_var(a[0], a[1:])
        if a and is_fis(a[0]):
            # pull VariableType out of the trailing pairs; the
            # earlier layers do not know it
            args = list(a)
            var_type = None
            i = 2
            while i + 1 < len(args) + 0 and i < len(args):
                key = text_of(args[i]) if i < len(args) else None
                if key is not None \
                        and key.strip().lower() == "variabletype" \
                        and i + 1 < len(args):
                    val = text_of(args[i + 1])
                    if val is None or val.strip().lower() not in (
                            "input", "output"):
                        err("addMF: VariableType 'input' یا "
                            "'output' باشد")
                    var_type = val.strip().lower()
                    del args[i:i + 2]
                    break
                i += 1
            f = args[0]
            d = fis_dict(f)
            var_name = text_of(args[1]) if len(args) > 1 else None
            target_kind = None
            if var_name is not None:
                hits = find_var_kind(d, var_name)
                if var_type is not None:
                    hits = [h for h in hits if h[0] == var_type]
                    if not hits:
                        err(f"addMF: متغیر {var_type} "
                            f"'{var_name}' در FIS نیست")
                if hits:
                    target_kind = hits[0][0]
                if var_type is not None and len(
                        find_var_kind(d, var_name)) > 1:
                    # name shared by input and output: rename the
                    # other variable aside, delegate, rename back
                    f2 = copy.deepcopy(f)
                    d2 = fis_dict(f2)
                    other_key = "Outputs" if var_type == "input" \
                        else "Inputs"
                    vars_ = [dict(v)
                             for v in struct_list(d2[other_key])]
                    for v in vars_:
                        if v["Name"] == var_name:
                            v["Name"] = var_name + "\x00other"
                    d2[other_key] = make_structs(VAR_FIELDS, vars_)
                    out = ORIG["addMF"](it, [f2] + args[1:])
                    d3 = fis_dict(out)
                    vars_ = [dict(v) for v in struct_list(
                        d3[other_key])]
                    for v in vars_:
                        if v["Name"] == var_name + "\x00other":
                            v["Name"] = var_name
                    d3[other_key] = make_structs(VAR_FIELDS, vars_)
                    if is_type2_fis(out) \
                            and d3["Type"] == "sugeno":
                        out = strip_output_lower(out)
                    return out
            if is_type2_fis(f) and d["Type"] == "sugeno" \
                    and target_kind == "output":
                for v in args:
                    t = text_of(v)
                    if t is not None and t.strip().lower() in (
                            "lowerscale", "lowerlag"):
                        err("addMF: خروجی سوگنوی نوع دوم نوع یک "
                            "است؛ LowerScale/LowerLag نمی‌پذیرد")
            out = ORIG["addMF"](it, args)
            if is_type2_fis(out) and fis_dict(out)["Type"] \
                    == "sugeno":
                out = strip_output_lower(out)
            return out
        return ORIG["addMF"](it, a)

    def add_var513(kind, name):
        # documented: an input and an output may share a name
        # (the addMF VariableType example); the earlier layer
        # rejects any duplicate, so rename the other variable
        # aside, delegate, and rename it back
        def fn(it, a):
            if a and is_fis(a[0]):
                nm = None
                for i, v in enumerate(a):
                    t = text_of(v)
                    if t is not None \
                            and t.strip().lower() == "name" \
                            and i + 1 < len(a):
                        nm = text_of(a[i + 1])
                if nm is not None:
                    d = fis_dict(a[0])
                    same = "Inputs" if kind == "input" else "Outputs"
                    other = "Outputs" if kind == "input" \
                        else "Inputs"
                    if not any(v["Name"] == nm
                               for v in struct_list(d[same])) \
                            and any(v["Name"] == nm for v in
                                    struct_list(d[other])):
                        f2 = copy.deepcopy(a[0])
                        d2 = fis_dict(f2)
                        vars_ = [dict(v) for v in
                                 struct_list(d2[other])]
                        for v in vars_:
                            if v["Name"] == nm:
                                v["Name"] = nm + "\x00other"
                        d2[other] = make_structs(VAR_FIELDS, vars_)
                        out = ORIG[name](it, [f2] + list(a[1:]))
                        d3 = fis_dict(out)
                        vars_ = [dict(v) for v in
                                 struct_list(d3[other])]
                        for v in vars_:
                            if v["Name"] == nm + "\x00other":
                                v["Name"] = nm
                        d3[other] = make_structs(VAR_FIELDS, vars_)
                        return out
            return ORIG[name](it, a)
        return fn

    def remove_mf513(it, a):
        # variable form: preserve the MF field set (type-2 vars
        # keep UpperParameters/LowerScale/LowerLag)
        if a and object_class(a[0]) == "fisvar" and len(a) == 3:
            var_name, mf_name = text_of(a[1]), text_of(a[2])
            if var_name is None or mf_name is None:
                err("removeMF: نام متغیر و MF رشته باشند")
            out = copy.deepcopy(a[0])
            vd = out.data[0][0]
            mfs_sa = vd["MembershipFunctions"]
            mfs = [dict(m) for m in struct_list(mfs_sa)]
            j = next((k for k, m in enumerate(mfs)
                      if m["Name"] == mf_name), None)
            if j is None:
                err(f"removeMF: MF '{mf_name}' نیست")
            del mfs[j]
            vd["MembershipFunctions"] = make_structs(
                list(mfs_sa.fields), mfs)
            return out
        return ORIG["removeMF"](it, a)

    # ---------- D4: fisrule ----------
    def fmt_weight(w):
        return f"{w:g}"

    def rule_description(ant_terms, con_terms, weight, conn):
        joiner = " | " if conn == 2 else " & "
        return (joiner.join(ant_terms) + " => "
                + ", ".join(con_terms)
                + f" ({fmt_weight(weight)})")

    def parse_rule_text(text):
        s = text.strip()
        weight = 1.0
        m = re.search(r"\(([\d.eE+-]+)\)\s*$", s)
        if m:
            weight = float(m.group(1))
            s = s[:m.start()].strip()
        if not 0 <= weight <= 1:
            err("fisrule: وزن قاعده میان 0 و 1 باشد")
        verbose = re.match(r"(?i)if\b", s) is not None
        if verbose:
            parts = re.split(r"(?i)\bthen\b", s)
            if len(parts) != 2:
                err("fisrule: قاعدهٔ متنی 'then' می‌خواهد")
            lhs = re.sub(r"(?i)^if\b", "", parts[0]).strip()
            rhs = parts[1].strip()
            has_and = re.search(r"(?i)\band\b", lhs) is not None
            has_or = re.search(r"(?i)\bor\b", lhs) is not None
            if has_and and has_or:
                err("fisrule: and و or در یک قاعده آمیخته نمی‌شوند")
            conn = 2 if has_or else 1
            ant_terms = []
            for term in re.split(r"(?i)\b(?:and|or)\b", lhs):
                term = term.strip()
                if not term:
                    continue
                mm = re.match(
                    r"^(\w+)\s+is\s+(not\s+)?(\w+)$", term,
                    re.IGNORECASE)
                if not mm:
                    err(f"fisrule: جملهٔ پیش‌فرض '{term}' "
                        "خوانا نیست")
                var, neg, mf = mm.groups()
                ant_terms.append(
                    f"{var}{'~=' if neg else '=='}{mf}")
            con_terms = []
            for term in re.split(r"(?i),|\band\b", rhs):
                term = term.strip()
                if not term:
                    continue
                mm = re.match(
                    r"^(\w+)\s+is\s+(not\s+)?(\w+)$", term,
                    re.IGNORECASE)
                if not mm:
                    err(f"fisrule: جملهٔ پیامد '{term}' خوانا نیست")
                var, neg, mf = mm.groups()
                con_terms.append(
                    f"{var}{'~=' if neg else '='}{mf}")
        else:
            if "=>" not in s:
                err("fisrule: قاعدهٔ نمادین '=>' می‌خواهد")
            lhs, rhs = s.split("=>", 1)
            has_and, has_or = "&" in lhs, "|" in lhs
            if has_and and has_or:
                err("fisrule: & و | در یک قاعده آمیخته نمی‌شوند")
            conn = 2 if has_or else 1
            ant_terms = []
            for term in re.split(r"[&|]", lhs):
                term = term.strip()
                if not term:
                    continue
                mm = re.match(r"^(\w+)\s*(==|~=|=)\s*(\w+)$", term)
                if not mm:
                    err(f"fisrule: جملهٔ پیش‌فرض '{term}' "
                        "خوانا نیست")
                var, op, mf = mm.groups()
                ant_terms.append(
                    f"{var}{'~=' if op == '~=' else '=='}{mf}")
            con_terms = []
            for term in re.split(r"[&,]", rhs):
                term = term.strip()
                if not term:
                    continue
                mm = re.match(r"^(\w+)\s*(==|~=|=)\s*(\w+)$", term)
                if not mm:
                    err(f"fisrule: جملهٔ پیامد '{term}' خوانا نیست")
                var, op, mf = mm.groups()
                con_terms.append(
                    f"{var}{'~=' if op == '~=' else '='}{mf}")
        if not ant_terms or not con_terms:
            err("fisrule: پیش‌فرض و پیامد هر دو می‌خواهد")
        return {"Description": rule_description(
                    ant_terms, con_terms, weight, conn),
                "Antecedent": np.empty((0, 0)),
                "Consequent": np.empty((0, 0)),
                "Weight": np.array([[weight]]),
                "Connection": np.array([[float(conn)]])}

    def fisrule(it, a):
        name = "fisrule"
        if len(a) == 0:
            return make_structs(RULE2_FIELDS, [{
                "Description": "input1==mf1 => output1=mf1 (1)",
                "Antecedent": np.array([[1.0]]),
                "Consequent": np.array([[1.0]]),
                "Weight": np.array([[1.0]]),
                "Connection": np.array([[1.0]])}])
        if len(a) == 1 and object_class(a[0]) == "fisrule":
            return copy.deepcopy(a[0])
        if len(a) == 1:
            texts = None
            t = text_of(a[0])
            if t is not None:
                texts = [t]
            elif isinstance(a[0], StringArray):
                items = [text_of(v)
                         for v in a[0].flat_column_major()]
                if all(v is not None for v in items):
                    texts = items
            if texts is not None:
                return make_structs(
                    RULE2_FIELDS,
                    [parse_rule_text(t) for t in texts])
            err("fisrule: fisrule(ruleText) یا "
                "fisrule(ruleValues,numInputs) می‌خواهد")
        if len(a) == 2:
            mat = a[0]
            if not (isinstance(mat, np.ndarray)
                    and mat.dtype != object
                    and not np.iscomplexobj(mat)):
                err("fisrule: ruleValues ماتریس عددی باشد")
            mat = np.asarray(mat, dtype=float)
            if mat.ndim == 1:
                mat = mat.reshape(1, -1)
            ni = scalar_num(a[1], name, "numInputs")
            if ni != int(ni) or ni < 1:
                err("fisrule: numInputs صحیح مثبت باشد")
            ni = int(ni)
            if mat.ndim != 2 or mat.shape[1] < ni + 3:
                err("fisrule: هر سطر ruleValues دست‌کم "
                    "numInputs+3 ستون می‌خواهد")
            no = mat.shape[1] - ni - 2
            rules = []
            for row in mat:
                ant, con = row[:ni], row[ni:ni + no]
                weight, conn = row[ni + no], row[ni + no + 1]
                for v in list(ant) + list(con):
                    if v != int(v):
                        err("fisrule: شاخص MF صحیح باشد")
                if not np.any(ant != 0):
                    err("fisrule: دست‌کم یک شاخص پیش‌فرض ناصفر "
                        "باشد")
                if not np.any(con != 0):
                    err("fisrule: دست‌کم یک شاخص پیامد ناصفر "
                        "باشد")
                if not 0 <= weight <= 1:
                    err("fisrule: وزن قاعده میان 0 و 1 باشد")
                if conn not in (1, 2):
                    err("fisrule: اتصال 1 (AND) یا 2 (OR) باشد")
                ant_terms = [
                    f"input{i + 1}"
                    f"{'~=' if v < 0 else '=='}mf{abs(int(v))}"
                    for i, v in enumerate(ant) if v != 0]
                con_terms = [
                    f"output{j + 1}"
                    f"{'~=' if v < 0 else '='}mf{abs(int(v))}"
                    for j, v in enumerate(con) if v != 0]
                rules.append({
                    "Description": rule_description(
                        ant_terms, con_terms, weight, int(conn)),
                    "Antecedent": ant.reshape(1, -1),
                    "Consequent": con.reshape(1, -1),
                    "Weight": np.array([[weight]]),
                    "Connection": np.array([[float(conn)]])})
            return make_structs(RULE2_FIELDS, rules)
        err("fisrule: fisrule یا fisrule(ruleText) یا "
            "fisrule(ruleValues,numInputs) می‌خواهد")

    def add_rule513(it, a):
        if len(a) == 2 and is_fis(a[0]) \
                and object_class(a[1]) == "fisrule":
            f = copy.deepcopy(a[0])
            d = fis_dict(f)
            ni = len(struct_list(d["Inputs"]))
            no = len(struct_list(d["Outputs"]))
            for rule in struct_list(a[1]):
                ant = np.asarray(rule["Antecedent"],
                                 dtype=float).ravel()
                con = np.asarray(rule["Consequent"],
                                 dtype=float).ravel()
                if ant.size == 0:
                    # text rule: resolve names against the FIS
                    desc = rule.get("Description")
                    if not desc:
                        err("addRule: قاعدهٔ متنی Description "
                            "می‌خواهد")
                    f = ORIG["addRule"](it, [f, desc])
                    d = fis_dict(f)
                    continue
                if ant.size != ni or con.size != no:
                    err("addRule: شمار پیش‌فرض/پیامد قاعده با "
                        "FIS نمی‌خواند")
                for i, v in enumerate(ant):
                    nmf = len(struct_list(
                        struct_list(d["Inputs"])[i]
                        ["MembershipFunctions"]))
                    if v != int(v) or abs(v) > nmf:
                        err("addRule: شاخص MF پیش‌فرض بیرون "
                            "بازه است")
                for j, v in enumerate(con):
                    nmf = len(struct_list(
                        struct_list(d["Outputs"])[j]
                        ["MembershipFunctions"]))
                    if v != int(v) or abs(v) > nmf:
                        err("addRule: شاخص MF پیامد بیرون "
                            "بازه است")
                    if v < 0 and d["Type"] == "sugeno":
                        err("addRule: پیامد NOT برای سوگنو نیست")
                weight = float(np.asarray(
                    rule["Weight"], dtype=float).ravel()[0])
                conn = float(np.asarray(
                    rule["Connection"], dtype=float).ravel()[0])
                if not 0 <= weight <= 1 or conn not in (1, 2):
                    err("addRule: وزن میان 0 و 1 و اتصال 1 یا 2 "
                        "باشد")
                rules = [dict(r) for r in struct_list(d["Rules"])]
                rules.append({
                    "Antecedent": ant.reshape(1, -1),
                    "Consequent": con.reshape(1, -1),
                    "Weight": np.array([[weight]]),
                    "Connection": np.array([[conn]])})
                d["Rules"] = make_structs(RULE_FIELDS, rules)
            return f
        return ORIG["addRule"](it, a)

    # ---------- D5: sugfistype2 ----------
    def uniform_params(kind, lo, hi, n):
        if n == 1:
            centres, d = [0.5 * (lo + hi)], hi - lo
        else:
            centres = list(np.linspace(lo, hi, n))
            d = (hi - lo) / (n - 1)
        out = []
        for c in centres:
            if kind == "trimf":
                out.append([c - 0.8 * d, c, c + 0.8 * d])
            else:  # gaussmf
                out.append([d / 2, c])
        return out

    def count_opt(value, name, key, positive=False):
        v = scalar_num(value, name, key)
        if v != int(v) or v < (1 if positive else 0):
            err(f"{name}: {key} صحیح "
                + ("مثبت" if positive else "نامنفی") + " باشد")
        return int(v)

    def sugfistype2(it, a):
        name = "sugfistype2"
        d = {"Name": "fis", "Type": "sugeno",
             "AndMethod": "prod", "OrMethod": "probor",
             "ImpMethod": "prod", "AggMethod": "sum",
             "DefuzzificationMethod": "wtaver",
             "TypeReductionMethod": "karnikmendel"}
        num_in = num_out = 0
        num_in_mfs = num_out_mfs = 3
        mf_type, add_rules = "trimf", "allcombinations"
        for key, value in pairs(a, name):
            lk = key.lower()
            if lk == "name":
                v = text_of(value)
                if v is None:
                    err("sugfistype2: Name رشته باشد")
                d["Name"] = v
            elif lk == "numinputs":
                num_in = count_opt(value, name, key)
            elif lk == "numoutputs":
                num_out = count_opt(value, name, key)
            elif lk == "numinputmfs":
                num_in_mfs = count_opt(value, name, key, True)
            elif lk == "numoutputmfs":
                num_out_mfs = count_opt(value, name, key, True)
            elif lk == "mftype":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "trimf", "gaussmf"):
                    err("sugfistype2: MFType 'trimf' یا "
                        "'gaussmf' باشد")
                mf_type = v.strip().lower()
            elif lk == "addrules":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "allcombinations", "none"):
                    err("sugfistype2: AddRules "
                        "'allcombinations' یا 'none' باشد")
                add_rules = v.strip().lower()
            elif lk == "andmethod":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "prod", "min"):
                    err("sugfistype2: AndMethod 'prod' یا "
                        "'min' باشد")
                d["AndMethod"] = v.strip().lower()
            elif lk == "ormethod":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "probor", "max"):
                    err("sugfistype2: OrMethod 'probor' یا "
                        "'max' باشد")
                d["OrMethod"] = v.strip().lower()
            elif lk in ("implicationmethod", "impmethod"):
                v = text_of(value)
                if v is None or v.strip().lower() != "prod":
                    err("sugfistype2: ImplicationMethod فقط "
                        "'prod' است")
            elif lk in ("aggregationmethod", "aggmethod"):
                v = text_of(value)
                if v is None or v.strip().lower() != "sum":
                    err("sugfistype2: AggregationMethod فقط "
                        "'sum' است")
            elif lk in ("defuzzificationmethod", "defuzzmethod"):
                v = text_of(value)
                if v is None or v.strip().lower() != "wtaver":
                    err("sugfistype2: DefuzzificationMethod فقط "
                        "'wtaver' است")
            elif lk == "typereductionmethod":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "karnikmendel", "ekm", "iasc", "eiasc"):
                    err("sugfistype2: TypeReductionMethod یکی از "
                        "karnikmendel و ekm و iasc و eiasc باشد")
                d["TypeReductionMethod"] = v.strip().lower()
            elif lk == "disablestructuralchecks":
                v = scalar_num(value, name, key)
                d["DisableStructuralChecks"] = np.array(
                    [[1.0 if v else 0.0]])
            else:
                err(f"sugfistype2: گزینهٔ '{key}' شناخته نیست")
        inputs = []
        for i in range(num_in):
            mfs = []
            for j, p in enumerate(uniform_params(
                    mf_type, 0.0, 1.0, num_in_mfs)):
                m = {"Name": f"mf{j + 1}", "Type": mf_type,
                     "Parameters": np.asarray(
                         p, dtype=float).reshape(1, -1),
                     "UpperParameters": np.asarray(
                         p, dtype=float).reshape(1, -1),
                     "LowerScale": np.array([[LOWER_SCALE0]]),
                     "LowerLag": lag_default(mf_type)}
                mfs.append(m)
            inputs.append({
                "Name": f"input{i + 1}",
                "Range": np.array([[0.0, 1.0]]),
                "MembershipFunctions": make_structs(
                    MF_FIELDS + ["UpperParameters", "LowerScale",
                                 "LowerLag"], mfs)})
        outputs = []
        for i in range(num_out):
            # documented: output MFs constant, uniformly
            # distributed over the output range
            vals = [0.5] if num_out_mfs == 1 else list(
                np.linspace(0.0, 1.0, num_out_mfs))
            mfs = [{"Name": f"mf{j + 1}", "Type": "constant",
                    "Parameters": np.array([[float(v)]])}
                   for j, v in enumerate(vals)]
            outputs.append({
                "Name": f"output{i + 1}",
                "Range": np.array([[0.0, 1.0]]),
                "MembershipFunctions": make_structs(
                    MF_FIELDS, mfs)})
        rules = []
        if add_rules == "allcombinations" and num_in and num_out:
            for combo in itertools.product(
                    range(1, num_in_mfs + 1), repeat=num_in):
                rules.append({
                    "Antecedent": np.asarray(
                        combo, dtype=float).reshape(1, -1),
                    "Consequent": np.ones((1, num_out)),
                    "Weight": np.array([[1.0]]),
                    "Connection": np.array([[1.0]])})
        d["Inputs"] = make_structs(VAR_FIELDS, inputs)
        d["Outputs"] = make_structs(VAR_FIELDS, outputs)
        d["Rules"] = make_structs(RULE_FIELDS, rules)
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    # ---------- D5: convertToType1 / convertToType2 ----------
    def convert_to_type2(it, a):
        name = "convertToType2"
        if len(a) != 1 or not is_fis(a[0]):
            err("convertToType2: convertToType2(fisT1) می‌خواهد")
        if is_type2_fis(a[0]):
            err("convertToType2: ورودی FIS نوع یک باشد")
        f = copy.deepcopy(a[0])
        d = fis_dict(f)
        for key in ("Inputs", "Outputs"):
            if key == "Outputs" and d["Type"] == "sugeno":
                continue  # Sugeno outputs stay type-1
            vars_ = []
            for v in struct_list(d[key]):
                mfs = []
                for m in struct_list(v["MembershipFunctions"]):
                    kind = str(m["Type"]).strip().lower()
                    m2 = dict(m)
                    m2["UpperParameters"] = np.array(
                        m["Parameters"], dtype=float)
                    m2["LowerScale"] = np.array([[LOWER_SCALE0]])
                    m2["LowerLag"] = lag_default(kind)
                    mfs.append(m2)
                v = dict(v)
                v["MembershipFunctions"] = make_structs(
                    MF_FIELDS + ["UpperParameters", "LowerScale",
                                 "LowerLag"], mfs)
                vars_.append(v)
            d[key] = make_structs(VAR_FIELDS, vars_)
        d["TypeReductionMethod"] = "karnikmendel"
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    def convert_to_type1(it, a):
        name = "convertToType1"
        if len(a) != 1 or not is_fis(a[0]):
            err("convertToType1: convertToType1(fisT2) می‌خواهد")
        if not is_type2_fis(a[0]):
            err("convertToType1: ورودی FIS نوع دو باشد")
        f = copy.deepcopy(a[0])
        d = dict(fis_dict(f))
        for key in ("Inputs", "Outputs"):
            vars_ = []
            for v in struct_list(d[key]):
                mfs = []
                for m in struct_list(v["MembershipFunctions"]):
                    # documented: type-1 parameters match the
                    # upper MF parameters
                    params = m.get("UpperParameters",
                                   m["Parameters"])
                    mfs.append({"Name": m["Name"],
                                "Type": m["Type"],
                                "Parameters": np.array(
                                    params, dtype=float)})
                v = dict(v)
                v["MembershipFunctions"] = make_structs(
                    MF_FIELDS, mfs)
                vars_.append(v)
            d[key] = make_structs(VAR_FIELDS, vars_)
        d.pop("TypeReductionMethod", None)
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    def convert_to_sugeno513(it, a):
        out = ORIG["convertToSugeno"](it, a)
        if is_type2_fis(out):
            out = strip_output_lower(out)
        return out

    # ---------- evalfis: type-2 Sugeno type reduction ----------
    def km_discrete(z, fire_lo, fire_hi):
        """Karnik-Mendel centroid interval of discrete rule
        outputs z with firing-strength intervals."""
        order = np.argsort(z)
        z = np.asarray(z, dtype=float)[order]
        lo = np.asarray(fire_lo, dtype=float)[order]
        hi = np.asarray(fire_hi, dtype=float)[order]
        if np.max(hi) <= 0:
            return np.nan
        vals_lo, vals_hi = [], []
        for k in range(len(z) + 1):
            w = np.concatenate([hi[:k], lo[k:]])
            if np.sum(w) > 0:
                vals_lo.append(np.sum(w * z) / np.sum(w))
            w = np.concatenate([lo[:k], hi[k:]])
            if np.sum(w) > 0:
                vals_hi.append(np.sum(w * z) / np.sum(w))
        return 0.5 * (min(vals_lo) + max(vals_hi))

    def evalfis513(it, a):
        f = None
        if len(a) >= 2:
            if is_fis(a[0]):
                f, X = a[0], a[1]
            elif is_fis(a[1]):
                f, X = a[1], a[0]
        if f is None or not is_type2_fis(f) \
                or fis_dict(f)["Type"] != "sugeno":
            return ORIG["evalfis"](it, a)
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        if not inputs or not outputs or not rules:
            err("evalfis: FIS ورودی و خروجی و قاعده می‌خواهد")
        if not (isinstance(X, np.ndarray) and X.dtype != object
                and not np.iscomplexobj(X)):
            err("evalfis: دادهٔ ورودی ماتریس عددی باشد")
        X = np.asarray(X, dtype=float)
        ni, no = len(inputs), len(outputs)
        if ni == 1:
            X = X.reshape(-1, 1)
        elif X.ndim == 1:
            X = X.reshape(1, -1)
        if X.ndim != 2 or X.shape[1] != ni or X.shape[0] == 0:
            err(f"evalfis: داده {ni} ستون می‌خواهد")
        out = np.zeros((X.shape[0], no))
        for r_i, row in enumerate(X):
            degs = []
            for i, v in enumerate(inputs):
                degs.append([
                    tuple(float(t[0]) for t in mf_bounds(
                        m, np.array([row[i]])))
                    for m in struct_list(v["MembershipFunctions"])])
            fire_lo, fire_hi, cons = [], [], []
            for rule in rules:
                ant = np.asarray(rule["Antecedent"],
                                 dtype=float).ravel()
                vals_lo, vals_hi = [], []
                for i, av in enumerate(ant):
                    if av == 0:
                        continue
                    upper, lower = degs[i][abs(int(av)) - 1]
                    if av < 0:
                        vals_lo.append(1 - upper)
                        vals_hi.append(1 - lower)
                    else:
                        vals_lo.append(lower)
                        vals_hi.append(upper)

                def combine(vals, conn=rule["Connection"]):
                    if not vals:
                        return 1.0
                    if np.asarray(conn).ravel()[0] == 2:
                        return 1 - float(np.prod(
                            [1 - v for v in vals])) \
                            if d["OrMethod"] == "probor" \
                            else max(vals)
                    return float(np.prod(vals)) \
                        if d["AndMethod"] == "prod" else min(vals)
                w = float(np.asarray(
                    rule["Weight"], dtype=float).ravel()[0])
                fire_lo.append(combine(vals_lo) * w)
                fire_hi.append(combine(vals_hi) * w)
                cons.append(np.asarray(
                    rule["Consequent"], dtype=float).ravel())
            for j, v in enumerate(outputs):
                mfs = struct_list(v["MembershipFunctions"])
                z = []
                for con in cons:
                    m = mfs[int(con[j]) - 1]
                    p = np.asarray(m["Parameters"],
                                   dtype=float).ravel()
                    if m["Type"] == "constant":
                        z.append(p[0])
                    elif m["Type"] == "linear":
                        z.append(float(np.dot(p[:-1], row)
                                       + p[-1]))
                    else:
                        err("evalfis: خروجی سوگنو constant یا "
                            "linear باشد")
                out[r_i, j] = km_discrete(z, fire_lo, fire_hi)
        return out

    # ---------- D6: writeFIS (readFIS is not documented) ----------
    def write_fis513(it, a):
        name = "writeFIS"
        if not a or not is_fis(a[0]):
            err("writeFIS: writeFIS(fis,fileName) می‌خواهد")
        if len(a) < 2:
            err("writeFIS: نام فایل می‌خواهد (گفت‌وگوی گرافیکی "
                "در تراز نیست)")
        if len(a) > 2:
            err("writeFIS: صورت 'dialog' در تراز نیست")
        fname = text_of(a[1])
        if fname is None or not fname.strip():
            err("writeFIS: fileName رشتهٔ ناتهی باشد")
        f = copy.deepcopy(a[0])
        d = fis_dict(f)
        # documented: the saved FIS name matches the file name
        stem = os.path.basename(fname)
        if stem.lower().endswith(".fis"):
            stem = stem[:-4]
        d["Name"] = stem
        if is_type2_fis(f) and d["Type"] == "sugeno":
            return write_sugeno_type2(f, fname)
        return ORIG["writefis"](it, [f, fname])

    def quoted(s):
        return "'" + str(s).replace("'", "''") + "'"

    def write_sugeno_type2(f, fname):
        d = fis_dict(f)
        path = fname if "." in os.path.basename(fname) \
            else fname + ".fis"
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        lines = ["[System]",
                 f"Name={quoted(d['Name'])}",
                 f"Type={quoted(d['Type'])}",
                 "Version=2.0",
                 f"NumInputs={len(inputs)}",
                 f"NumOutputs={len(outputs)}",
                 f"NumRules={len(rules)}",
                 f"AndMethod={quoted(d['AndMethod'])}",
                 f"OrMethod={quoted(d['OrMethod'])}",
                 f"ImpMethod={quoted(d['ImpMethod'])}",
                 f"AggMethod={quoted(d['AggMethod'])}",
                 f"DefuzzMethod="
                 f"{quoted(d['DefuzzificationMethod'])}",
                 "TypeReductionMethod="
                 + quoted(d["TypeReductionMethod"])]
        for kind, vars_ in (("Input", inputs),
                            ("Output", outputs)):
            for i, v in enumerate(vars_):
                mfs = struct_list(v["MembershipFunctions"])
                lo, hi = np.asarray(v["Range"],
                                    dtype=float).ravel()
                lines += ["", f"[{kind}{i + 1}]",
                          f"Name={quoted(v['Name'])}",
                          f"Range=[{lo!r} {hi!r}]",
                          f"NumMFs={len(mfs)}"]
                for j, m in enumerate(mfs):
                    params = " ".join(
                        repr(float(x)) for x in np.asarray(
                            m["Parameters"], dtype=float).ravel())
                    line = (f"MF{j + 1}={quoted(m['Name'])}:"
                            f"{quoted(m['Type'])},[{params}]")
                    if kind == "Input":
                        scale = float(np.asarray(
                            m.get("LowerScale",
                                  [[LOWER_SCALE0]])).ravel()[0])
                        lag = float(np.asarray(
                            m.get("LowerLag",
                                  [[LOWER_LAG0]])).ravel()[0])
                        line += f",[{scale!r} {lag!r}]"
                    lines.append(line)
        lines += ["", "[Rules]"]
        for r in rules:
            ant = " ".join(str(int(x)) for x in np.asarray(
                r["Antecedent"], dtype=float).ravel())
            con = " ".join(str(int(x)) for x in np.asarray(
                r["Consequent"], dtype=float).ravel())
            lines.append(
                f"{ant}, {con} "
                f"({float(np.asarray(r['Weight']).ravel()[0])!r})"
                f" : {int(np.asarray(r['Connection']).ravel()[0])}")
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError as exc:
            err(f"writeFIS: نوشتن '{path}' نشد: {exc}")
        return None

    def readfis513(it, a):
        # the earlier reader rejects type-2 Sugeno files; parse
        # those here, delegate everything else
        if a:
            fname = text_of(a[0])
            if fname is not None:
                path = fname if "." in os.path.basename(fname) \
                    else fname + ".fis"
                if not os.path.isfile(path) \
                        and os.path.isfile(fname):
                    path = fname
                if os.path.isfile(path):
                    with open(path, encoding="utf-8") as fh:
                        text = fh.read()
                    if "TypeReductionMethod" in text and re.search(
                            r"Type\s*=\s*'sugeno'", text):
                        return parse_sugeno_type2(text, a[1:])
        return ORIG["readfis"](it, a)

    def parse_sugeno_type2(text, rest):
        for key, value in pairs(rest, "readfis"):
            if key.lower() == "fuzzysettype":
                v = text_of(value)
                if v is None or v.strip().lower() != "type2":
                    err("readfis: FuzzySetType با محتوای فایل "
                        "نمی‌خواند")
            else:
                err(f"readfis: گزینهٔ '{key}' شناخته نیست")
        sections, current = {}, None
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("%"):
                continue
            m = re.match(r"^\[(.+)\]$", line)
            if m:
                current = m.group(1).strip()
                sections[current] = []
                continue
            if current is None:
                err("readfis: فایل .fis بخش [System] می‌خواهد")
            sections[current].append(line)

        def section_map(sec):
            out = {}
            for line in sections.get(sec, []):
                if "=" in line:
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip()
            return out

        def unquote(s):
            s = s.strip()
            if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
                return s[1:-1].replace("''", "'")
            err(f"readfis: مقدار رشته‌ای خوانا نیست: {s}")

        def num_list(s):
            s = s.strip()
            if not (s.startswith("[") and s.endswith("]")):
                err(f"readfis: بردار عددی خوانا نیست: {s}")
            body = s[1:-1].strip()
            return np.array([float(x) for x in
                             re.split(r"[\s,]+", body) if x]) \
                if body else np.empty(0)

        sysmap = section_map("System")
        d = {"Name": unquote(sysmap["Name"]), "Type": "sugeno",
             "AndMethod": unquote(sysmap.get("AndMethod",
                                             "'prod'")).lower(),
             "OrMethod": unquote(sysmap.get("OrMethod",
                                            "'probor'")).lower(),
             "ImpMethod": "prod", "AggMethod": "sum",
             "DefuzzificationMethod": "wtaver",
             "TypeReductionMethod": unquote(
                 sysmap["TypeReductionMethod"]).lower()}
        num_in = int(sysmap["NumInputs"])
        num_out = int(sysmap["NumOutputs"])
        num_rules = int(sysmap["NumRules"])

        def read_vars(kind, count, type2):
            vars_ = []
            for i in range(count):
                vmap = section_map(f"{kind}{i + 1}")
                rng = num_list(vmap["Range"])
                mfs = []
                for j in range(int(vmap["NumMFs"])):
                    m = re.match(
                        r"^'((?:[^']|'')*)'\s*:\s*"
                        r"'((?:[^']|'')*)'\s*,\s*(\[[^\]]*\])"
                        r"(?:\s*,\s*(\[[^\]]*\]))?$",
                        vmap[f"MF{j + 1}"])
                    if not m:
                        err("readfis: خط MF خوانا نیست")
                    mf = {"Name": m.group(1).replace("''", "'"),
                          "Type": m.group(2).replace(
                              "''", "'").lower(),
                          "Parameters": num_list(
                              m.group(3)).reshape(1, -1)}
                    if type2:
                        mf["UpperParameters"] = mf[
                            "Parameters"].copy()
                        low = num_list(m.group(4)) \
                            if m.group(4) else np.array(
                                [LOWER_SCALE0, LOWER_LAG0])
                        mf["LowerScale"] = np.array([[low[0]]])
                        mf["LowerLag"] = np.array([[low[1]]]) \
                            if len(low) > 1 else lag_default(
                                mf["Type"])
                    mfs.append(mf)
                fields = MF_FIELDS + (
                    ["UpperParameters", "LowerScale", "LowerLag"]
                    if type2 else [])
                vars_.append({
                    "Name": unquote(vmap["Name"]),
                    "Range": rng.reshape(1, 2),
                    "MembershipFunctions": make_structs(
                        fields, mfs)})
            return vars_

        inputs = read_vars("Input", num_in, True)
        outputs = read_vars("Output", num_out, False)
        rules = []
        for line in sections.get("Rules", []):
            m = re.match(
                r"^([\d\s-]+),\s*([\d\s-]+)\s*"
                r"\(([^)]*)\)\s*:\s*(\d+)$", line)
            if not m:
                err(f"readfis: خط قاعده خوانا نیست: {line}")
            rules.append({
                "Antecedent": np.array(
                    [int(x) for x in m.group(1).split()],
                    dtype=float).reshape(1, -1),
                "Consequent": np.array(
                    [int(x) for x in m.group(2).split()],
                    dtype=float).reshape(1, -1),
                "Weight": np.array([[float(m.group(3))]]),
                "Connection": np.array([[float(m.group(4))]])})
        if len(rules) != num_rules:
            err("readfis: NumRules با شمار قاعده‌ها نمی‌خواند")
        d["Inputs"] = make_structs(VAR_FIELDS, inputs)
        d["Outputs"] = make_structs(VAR_FIELDS, outputs)
        d["Rules"] = make_structs(RULE_FIELDS, rules)
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        base = "\n".join(
            line for line in ORIG_HELP.get(name, name).splitlines()
            if not line.startswith("مثال: "))
        add(name, fn, base + "\n" + note,
            ORIG_ARITY.get(name, (-1, 1)) if arity is None
            else arity)

    override("class", class513,
             "برای fismf و fisvar و fisrule و fismftype2 و FIS "
             "نام کلاس خودشان برمی‌گردد.\n"
             "مثال: c = class(fismf())")
    override("isa", isa513,
             "برای شیءهای فازی نام کلاس خودشان سنجیده می‌شود.\n"
             "مثال: b = isa(fisvar(),'fisvar')")
    override("isobject", isobject513,
             "شیءهای فازی (fismf و fisvar و fisrule و FIS) "
             "شیءاند.\nمثال: b = isobject(fismf())")
    override("evalmf", evalmf513,
             "y = evalmf(mf,x) صورت شیئی است؛ برای نوع دوم "
             "[yUpper,yLower] = evalmf(mf,x).\n"
             "مثال: y = evalmf(fismf(),[0 0.5 1])", (-1, 2))
    override("fisvar", fisvar513,
             "نام پیش‌فرض متغیر 'var' و بازهٔ پیش‌فرض [0 1] "
             "است.\nمثال: var = fisvar([0 10],'Name','service')")
    override("addMF", add_mf513,
             "varOut = addMF(varIn,type,parameters) صورت متغیری "
             "است و گزینهٔ 'VariableType' نام مشترک ورودی و "
             "خروجی را جدا می‌کند.\n"
             "مثال: var = addMF(fisvar([0 10]),'trimf',[0 0 5])")
    override("addInput", add_var513("input", "addInput"),
             "نام ورودی می‌تواند با نام خروجی یکی باشد.\n"
             "مثال: fis = addInput(mamfis(),[0 10],'Name','s')")
    override("addOutput", add_var513("output", "addOutput"),
             "نام خروجی می‌تواند با نام ورودی یکی باشد.\n"
             "مثال: fis = addOutput(mamfis(),[0 30],'Name','tip')")
    override("removeMF", remove_mf513,
             "صورت متغیری فیلدهای نوع دوم را نگه می‌دارد.\n"
             "مثال: var = addMF(fisvar([0 10]),'trimf',[0 0 5]); "
             "var = removeMF(var,'var','mf1')")
    override("addRule", add_rule513,
             "fis = addRule(fis,rule) شیء fisrule را نیز "
             "می‌پذیرد.\n"
             "مثال: fis = addRule(mamfis('NumInputs',1,"
             "'NumOutputs',1),fisrule())")
    override("evalfis", evalfis513,
             "سوگنوی نوع دوم با کاهش نوع Karnik-Mendel روی "
             "بازهٔ آتش قاعده‌ها ارزیابی می‌شود.\n"
             "مثال: y = evalfis(sugfistype2('NumInputs',1,"
             "'NumOutputs',1),0.5)")
    override("convertToSugeno", convert_to_sugeno513,
             "ممدانی نوع دوم به sugfistype2 بدل می‌شود و خروجی‌ها "
             "نوع یک می‌مانند.\n"
             "مثال: fis = convertToSugeno(mamfistype2())")
    override("readfis", readfis513,
             "فایل سوگنوی نوع دوم را نیز می‌خواند.\n"
             "مثال: writeFIS(sugfistype2(),'sug2'); "
             "fis = readfis('sug2')")
    add("fisrule", fisrule,
        "rule = fisrule یا fisrule(ruleText) یا "
        "fisrule(ruleValues,numInputs)\nقاعدهٔ فازی؛ پیش‌فرض "
        "\"input1==mf1 => output1=mf1 (1)\" با وزن و اتصال ۱.\n"
        "مثال: rule = fisrule('service==poor => tip=cheap')",
        (-1, 1))
    add("sugfistype2", sugfistype2,
        "fis = sugfistype2\nسامانهٔ استنتاج فازی سوگنوی نوع دوم؛ "
        "ورودی‌ها تابع عضویت نوع دوم و خروجی‌ها constant "
        "نوع یک‌اند و کاهش نوع پیش‌فرض karnikmendel است.\n"
        "مثال: fis = sugfistype2('NumInputs',2,'NumOutputs',1)",
        (-1, 1))
    add("fismftype2", fismftype2,
        "mf = fismftype2(type,upperParameters)\nتابع عضویت "
        "فازی نوع دوم؛ پیش‌فرض trimf و [0 0.5 1] و LowerScale "
        "۱ و LowerLag ‏0.2.\n"
        "مثال: mf = fismftype2('trimf',[5 7 9],'LowerLag',0.3,"
        "'LowerScale',0.8)", (-1, 1))
    add("convertToType1", convert_to_type1,
        "fisT1 = convertToType1(fisT2)\nFIS نوع دو را به نوع "
        "یک بدل می‌کند؛ پارامترها همان پارامترهای تابع عضویت "
        "بالایی‌اند.\n"
        "مثال: fis = convertToType1(mamfistype2())", (1, 1))
    add("convertToType2", convert_to_type2,
        "fisT2 = convertToType2(fisT1)\nFIS نوع یک را به نوع "
        "دو بدل می‌کند؛ در سوگنو فقط ورودی‌ها نوع دو می‌شوند.\n"
        "مثال: fis = convertToType2(mamfis())", (1, 1))
    add("writeFIS", write_fis513,
        "writeFIS(fis,fileName)\nFIS را در فایل .fis "
        "می‌نویسد؛ نام ذخیره‌شده با نام فایل یکی می‌شود. "
        "خواندنش با readfis کوچک‌نویس است.\n"
        "مثال: writeFIS(mamfis(),'tipper')", (3, 0))
    return S
