"""گام ۴۱۰ — نام‌های نبودهٔ خانوادهٔ منطق فازی (Lane 2).

شاهد (fuzz410_fuzzy.py، سه بذر 410410 و 2718 و 42): فازینگ
دیفرانسیلی هستهٔ عددی Fuzzy Logic Toolbox در برابر قرارداد مستند
MathWorks که مستقل در فازر کد شده است (فرم‌های بستهٔ تابع‌های
عضویت، انتگرال عددی ریز‌شبکهٔ استنتاج ممدانی، میانگین وزنی دقیق
سوگنو). پیش از این گام هر ۳۳ نام زیر غایب بودند (exist صفر) و
فقط fuzzycontrol سفارشی فاز ۴۳۸ بود؛ این ماژول همان ۳۳ نام را
می‌سازد و نام موجودی را override نمی‌کند: یازده تابع عضویت
(trimf و trapmf و gaussmf و gauss2mf و gbellmf و sigmf و dsigmf
و psigmf و pimf و smf و zmf)، ساخت FIS ‏(mamfis و sugfis و
addInput و addOutput و addMF و addRule و rmInput و rmOutput و
rmMF و rmRule و صورت‌های قدیمی addvar و addmf و addrule)، و
ارزیابی (evalfis و evalmf و defuzz و showrule و showfis و getfis
و setfis و plotmf و gensurf).

FIS به‌صورت struct با فیلدهای مستند Name و Type و AndMethod و
OrMethod و ImpMethod و AggMethod و DefuzzificationMethod و
Inputs و Outputs و Rules نگه داشته می‌شود؛ هر متغیر Name و Range
و MembershipFunctions دارد و هر قاعده Antecedent و Consequent و
Weight و Connection. پیش‌فرض ممدانی min/max/min/max/centroid و
سوگنو prod/probor/prod/sum/wtaver است. انتگرال مرکز ثقل ممدانی
روی شبکهٔ ۱۰۰۱ نقطه‌ای بازهٔ خروجی است (گزینهٔ NumSamplePoints
در evalfis آن را عوض می‌کند). مانده‌های صادقانه در fuzz410-fa.md
است: class(fis) ساختار است نه mamfis، و anfis و genfis و fcm و
subclust و mamfistype2 و writefis و readfis ساخته نشده‌اند.
"""
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "کنترل و سیستم"

    def err(msg):
        raise EvalError(msg)

    # ---------- membership functions ----------
    MF_NPARAM = {"trimf": 3, "trapmf": 4, "gaussmf": 2,
                 "gauss2mf": 4, "gbellmf": 3, "sigmf": 2,
                 "dsigmf": 4, "psigmf": 4, "pimf": 4, "smf": 2,
                 "zmf": 2, "constant": 1}

    def num_vec(v, name, what):
        if isinstance(v, np.ndarray) and v.dtype != object \
                and not np.iscomplexobj(v):
            a = np.asarray(v, dtype=float)
            if a.ndim <= 2 and min(a.shape + (1,)) == 1 \
                    and a.size:
                return a.ravel()
        err(f"{name}: {what} بردار عددی باشد")

    def check_params(kind, p, name):
        if kind not in MF_NPARAM and kind != "linear":
            err(f"{name}: نوع تابع عضویت '{kind}' شناخته نیست")
        if kind == "linear":
            if len(p) < 2:
                err(f"{name}: پارامتر linear دست‌کم دو عدد است")
        elif len(p) != MF_NPARAM[kind]:
            err(f"{name}: {kind} {MF_NPARAM[kind]} پارامتر "
                f"می‌خواهد، {len(p)} آمد")
        if not np.all(np.isfinite(p)):
            err(f"{name}: پارامترهای {kind} متناهی باشند")
        if kind == "trimf" and not (p[0] <= p[1] <= p[2]
                                    and p[0] < p[2]):
            err(f"{name}: پارامتر trimf صعودی [a b c] باشد")
        if kind in ("trapmf", "pimf") and not (
                p[0] <= p[1] <= p[2] <= p[3] and p[0] < p[3]):
            err(f"{name}: پارامتر {kind} صعودی باشد")
        if kind in ("smf", "zmf") and not p[0] < p[1]:
            err(f"{name}: پارامتر {kind} [a b] با a<b باشد")
        if kind == "gaussmf" and p[0] == 0:
            err(f"{name}: sigma در gaussmf ناصفر باشد")
        if kind == "gauss2mf" and (p[0] == 0 or p[2] == 0
                                   or p[1] > p[3]):
            err(f"{name}: پارامتر gauss2mf [sig1 c1 sig2 c2] "
                "با sigma ناصفر و c1<=c2 باشد")
        if kind == "gbellmf" and p[0] == 0:
            err(f"{name}: a در gbellmf ناصفر باشد")
        return p

    def mf_eval(kind, x, p):
        x = np.asarray(x, dtype=float)
        if kind == "trimf":
            a, b, c = p
            y = np.zeros_like(x)
            if a < b:
                y = np.maximum(y, np.minimum(
                    (x - a) / (b - a), 1.0) * (x <= b))
            else:
                y = np.maximum(y, (x == b).astype(float))
            if b < c:
                y = np.maximum(y, np.minimum(
                    (c - x) / (c - b), 1.0) * (x >= b))
            else:
                y = np.maximum(y, (x == b).astype(float))
            return np.clip(y, 0.0, 1.0)
        if kind == "trapmf":
            a, b, c, d = p
            left = np.ones_like(x) if a == b else np.clip(
                (x - a) / (b - a), 0.0, 1.0)
            right = np.ones_like(x) if c == d else np.clip(
                (d - x) / (d - c), 0.0, 1.0)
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
            a, b, c = p
            return 1.0 / (1.0 + np.abs((x - c) / a) ** (2 * b))
        if kind == "sigmf":
            a, c = p
            z = a * (x - c)
            return np.where(z >= 0, 1.0 / (1.0 + np.exp(-z)),
                            np.exp(z) / (1.0 + np.exp(z)))
        if kind == "dsigmf":
            return mf_eval("sigmf", x, p[:2]) \
                - mf_eval("sigmf", x, p[2:])
        if kind == "psigmf":
            return mf_eval("sigmf", x, p[:2]) \
                * mf_eval("sigmf", x, p[2:])
        if kind == "smf":
            a, b = p
            t = np.clip((x - a) / (b - a), 0.0, 1.0)
            return np.where(t <= 0.5, 2 * t ** 2,
                            1 - 2 * (1 - t) ** 2)
        if kind == "zmf":
            return 1.0 - mf_eval("smf", x, p)
        if kind == "pimf":
            return mf_eval("smf", x, p[:2]) \
                * mf_eval("zmf", x, p[2:])
        if kind == "constant":
            return np.full_like(x, p[0])
        err(f"evalmf: نوع '{kind}' این‌جا ارزیابی نمی‌شود")

    def mf_builtin(kind):
        def fn(it, a):
            if len(a) != 2:
                err(f"{kind}: دو ورودی می‌خواهد: {kind}(x,params)")
            if not (isinstance(a[0], np.ndarray)
                    and a[0].dtype != object
                    and not np.iscomplexobj(a[0])):
                err(f"{kind}: x آرایهٔ عددی باشد")
            p = check_params(kind, num_vec(a[1], kind, "params"),
                             kind)
            return mf_eval(kind, np.asarray(a[0], dtype=float), p)
        return fn

    def evalmf(it, a):
        if len(a) != 3:
            err("evalmf: سه ورودی می‌خواهد: "
                "evalmf(x,params,type)")
        kind = text_of(a[2])
        if kind is None:
            err("evalmf: type رشته باشد")
        kind = kind.strip().lower()
        if not (isinstance(a[0], np.ndarray)
                and a[0].dtype != object
                and not np.iscomplexobj(a[0])):
            err("evalmf: x آرایهٔ عددی باشد")
        p = check_params(kind, num_vec(a[1], "evalmf", "params"),
                         "evalmf")
        return mf_eval(kind, np.asarray(a[0], dtype=float), p)

    # ---------- FIS representation ----------
    VAR_FIELDS = ["Name", "Range", "MembershipFunctions"]
    MF_FIELDS = ["Name", "Type", "Parameters"]
    RULE_FIELDS = ["Antecedent", "Consequent", "Weight",
                   "Connection"]
    FIS_FIELDS = ["Name", "Type", "AndMethod", "OrMethod",
                  "ImpMethod", "AggMethod",
                  "DefuzzificationMethod", "Inputs", "Outputs",
                  "Rules"]
    METHODS = {
        "AndMethod": ("min", "prod"),
        "OrMethod": ("max", "probor"),
        "ImpMethod": ("min", "prod"),
        "AggMethod": ("max", "sum", "probor"),
    }

    def empty_struct(fields):
        return StructArray(fields, [[]])

    def struct_list(sa):
        return [d for row in sa.data for d in row]

    def make_structs(fields, dicts):
        if not dicts:
            return empty_struct(fields)
        return StructArray(fields, [[d for d in dicts]])

    def copy_var(v):
        mfs = [dict(m) for m in struct_list(
            v["MembershipFunctions"])]
        for m in mfs:
            m["Parameters"] = np.array(m["Parameters"], dtype=float)
        return {"Name": v["Name"],
                "Range": np.array(v["Range"], dtype=float),
                "MembershipFunctions": make_structs(MF_FIELDS, mfs)}

    def copy_fis(f):
        d = f.data[0][0]
        rules = []
        for r in struct_list(d["Rules"]):
            rules.append({
                "Antecedent": np.array(r["Antecedent"], dtype=float),
                "Consequent": np.array(r["Consequent"], dtype=float),
                "Weight": np.array(r["Weight"], dtype=float),
                "Connection": np.array(r["Connection"],
                                       dtype=float)})
        return StructArray(FIS_FIELDS, [[{
            "Name": d["Name"], "Type": d["Type"],
            "AndMethod": d["AndMethod"], "OrMethod": d["OrMethod"],
            "ImpMethod": d["ImpMethod"], "AggMethod": d["AggMethod"],
            "DefuzzificationMethod": d["DefuzzificationMethod"],
            "Inputs": make_structs(
                VAR_FIELDS,
                [copy_var(v) for v in struct_list(d["Inputs"])]),
            "Outputs": make_structs(
                VAR_FIELDS,
                [copy_var(v) for v in struct_list(d["Outputs"])]),
            "Rules": make_structs(RULE_FIELDS, rules)}]])

    def is_fis(v):
        return isinstance(v, StructArray) \
            and set(FIS_FIELDS) <= set(v.fields) and v.size == 1

    def need_fis(v, name):
        if not is_fis(v):
            err(f"{name}: ورودی نخست FIS باشد (mamfis یا sugfis)")
        return copy_fis(v)

    def fis_dict(f):
        return f.data[0][0]

    def set_method(d, key, value, name):
        v = text_of(value)
        if v is None:
            err(f"{name}: {key} رشته باشد")
        v = v.strip().lower()
        if key == "DefuzzificationMethod":
            allowed = ("centroid", "bisector", "mom", "som", "lom") \
                if d["Type"] == "mamdani" else ("wtaver", "wtsum")
        else:
            allowed = METHODS[key]
        if v not in allowed:
            err(f"{name}: {key} یکی از "
                + " و ".join(allowed) + f" باشد، '{v}' آمد")
        d[key] = v

    def make_fis(ftype, a, name):
        if ftype == "mamdani":
            d = {"Name": "Untitled", "Type": "mamdani",
                 "AndMethod": "min", "OrMethod": "max",
                 "ImpMethod": "min", "AggMethod": "max",
                 "DefuzzificationMethod": "centroid"}
        else:
            d = {"Name": "Untitled", "Type": "sugeno",
                 "AndMethod": "prod", "OrMethod": "probor",
                 "ImpMethod": "prod", "AggMethod": "sum",
                 "DefuzzificationMethod": "wtaver"}
        if len(a) % 2:
            err(f"{name}: گزینه‌ها جفت نام-مقدارند")
        for i in range(0, len(a), 2):
            key = text_of(a[i])
            if key is None:
                err(f"{name}: نام گزینه رشته باشد")
            canon = next((k for k in FIS_FIELDS[:7]
                          if k.lower() == key.strip().lower()
                          and k != "Type"), None)
            if canon is None:
                err(f"{name}: گزینهٔ '{key}' شناخته نیست")
            if canon == "Name":
                v = text_of(a[i + 1])
                if v is None:
                    err(f"{name}: Name رشته باشد")
                d["Name"] = v
            else:
                set_method(d, canon, a[i + 1], name)
        d["Inputs"] = empty_struct(VAR_FIELDS)
        d["Outputs"] = empty_struct(VAR_FIELDS)
        d["Rules"] = empty_struct(RULE_FIELDS)
        return StructArray(FIS_FIELDS, [[d]])

    def parse_name_opt(a, name):
        """Trailing 'Name',value pairs -> (name or None, rest)."""
        nm = None
        i = 0
        while i < len(a):
            key = text_of(a[i])
            if key is None or key.strip().lower() != "name" \
                    or i + 1 >= len(a):
                err(f"{name}: گزینهٔ ناشناخته؛ فقط 'Name' هست")
            nm = text_of(a[i + 1])
            if nm is None or not nm.strip():
                err(f"{name}: Name رشتهٔ ناتهی باشد")
            i += 2
        return nm

    def add_var(f, kind, rng, nm, name):
        d = fis_dict(f)
        r = num_vec(rng, name, "range")
        if len(r) != 2 or not np.all(np.isfinite(r)) \
                or not r[0] < r[1]:
            err(f"{name}: range [min max] با min<max باشد")
        vars_ = struct_list(d["Inputs" if kind == "input"
                              else "Outputs"])
        other = struct_list(d["Outputs" if kind == "input"
                              else "Inputs"])
        if nm is None:
            nm = f"{kind}{len(vars_) + 1}"
        if any(v["Name"] == nm for v in vars_ + other):
            err(f"{name}: نام متغیر '{nm}' تکراری است")
        vars_.append({"Name": nm,
                      "Range": r.reshape(1, 2),
                      "MembershipFunctions":
                          empty_struct(MF_FIELDS)})
        d["Inputs" if kind == "input" else "Outputs"] = \
            make_structs(VAR_FIELDS, vars_)
        return f

    def add_input_output(kind, name):
        def fn(it, a):
            if len(a) < 2:
                err(f"{name}: {name}(fis,range) می‌خواهد")
            f = need_fis(a[0], name)
            return add_var(f, kind, a[1],
                           parse_name_opt(a[2:], name), name)
        return fn

    def find_var(d, var_name, name):
        for kind, key in (("input", "Inputs"),
                          ("output", "Outputs")):
            for i, v in enumerate(struct_list(d[key])):
                if v["Name"] == var_name:
                    return kind, key, i, v
        err(f"{name}: متغیر '{var_name}' در FIS نیست")

    def add_mf_to(f, kind, key, idx, mf_name, mf_type, params,
                  name):
        d = fis_dict(f)
        mf_type = mf_type.strip().lower()
        p = check_params(mf_type,
                         num_vec(params, name, "params"), name)
        if mf_type in ("constant", "linear") and not (
                kind == "output" and d["Type"] == "sugeno"):
            err(f"{name}: {mf_type} فقط خروجی سوگنو است")
        if mf_type == "linear" and len(p) != \
                len(struct_list(d["Inputs"])) + 1:
            err(f"{name}: linear به شمار ورودی+۱ پارامتر "
                "می‌خواهد")
        vars_ = struct_list(d[key])
        v = vars_[idx]
        mfs = struct_list(v["MembershipFunctions"])
        if mf_name is None:
            mf_name = f"mf{len(mfs) + 1}"
        if any(m["Name"] == mf_name for m in mfs):
            err(f"{name}: نام MF '{mf_name}' تکراری است")
        mfs.append({"Name": mf_name, "Type": mf_type,
                    "Parameters": p.reshape(1, -1)})
        v["MembershipFunctions"] = make_structs(MF_FIELDS, mfs)
        d[key] = make_structs(VAR_FIELDS, vars_)
        return f

    def add_mf(it, a):
        name = "addMF"
        if len(a) < 4:
            err("addMF: addMF(fis,varName,mfType,params) می‌خواهد")
        f = need_fis(a[0], name)
        d = fis_dict(f)
        var = text_of(a[1])
        if var is None:
            err("addMF: نام متغیر رشته باشد")
        rest = a[2:]
        if var.strip().lower() in ("input", "output") \
                and isinstance(a[2], np.ndarray):
            kind = var.strip().lower()
            key = "Inputs" if kind == "input" else "Outputs"
            idx_arr = num_vec(a[2], name, "index")
            if len(idx_arr) != 1 or idx_arr[0] != int(idx_arr[0]) \
                    or not 1 <= idx_arr[0] <= len(
                        struct_list(d[key])):
                err("addMF: شاخص متغیر بیرون بازه است")
            idx = int(idx_arr[0]) - 1
            rest = a[3:]
            if len(rest) < 2:
                err("addMF: mfType و params می‌خواهد")
        else:
            kind, key, idx, _ = find_var(d, var, name)
        mf_type = text_of(rest[0])
        if mf_type is None:
            err("addMF: mfType رشته باشد")
        return add_mf_to(f, kind, key, idx,
                         parse_name_opt(rest[2:], name),
                         mf_type, rest[1], name)

    def addvar(it, a):
        if len(a) != 4:
            err("addvar: addvar(fis,'input'|'output',name,range) "
                "می‌خواهد")
        f = need_fis(a[0], "addvar")
        kind = text_of(a[1])
        nm = text_of(a[2])
        if kind is None or kind.strip().lower() not in (
                "input", "output") or nm is None:
            err("addvar: نوع 'input' یا 'output' و نام رشته باشد")
        return add_var(f, kind.strip().lower(), a[3], nm, "addvar")

    def addmf(it, a):
        if len(a) != 6:
            err("addmf: addmf(fis,'input'|'output',index,name,"
                "type,params) می‌خواهد")
        f = need_fis(a[0], "addmf")
        d = fis_dict(f)
        kind = text_of(a[1])
        nm = text_of(a[3])
        mf_type = text_of(a[4])
        if kind is None or kind.strip().lower() not in (
                "input", "output") or nm is None \
                or mf_type is None:
            err("addmf: نوع و نام و mfType رشته باشند")
        kind = kind.strip().lower()
        key = "Inputs" if kind == "input" else "Outputs"
        idx_arr = num_vec(a[2], "addmf", "index")
        if len(idx_arr) != 1 or idx_arr[0] != int(idx_arr[0]) \
                or not 1 <= idx_arr[0] <= len(struct_list(d[key])):
            err("addmf: شاخص متغیر بیرون بازه است")
        return add_mf_to(f, kind, key, int(idx_arr[0]) - 1, nm,
                         mf_type, a[5], "addmf")

    # ---------- rules ----------
    def add_rule_matrix(f, mat, name):
        d = fis_dict(f)
        ni = len(struct_list(d["Inputs"]))
        no = len(struct_list(d["Outputs"]))
        if not (isinstance(mat, np.ndarray)
                and mat.dtype != object
                and not np.iscomplexobj(mat)):
            err(f"{name}: ماتریس قاعده عددی باشد")
        mat = np.asarray(mat, dtype=float)
        if mat.ndim == 1:
            mat = mat.reshape(1, -1)
        if mat.ndim != 2 or mat.shape[1] != ni + no + 2 \
                or mat.shape[0] == 0:
            err(f"{name}: هر سطر قاعده {ni + no + 2} ستون "
                "می‌خواهد (پیش‌فرض‌ها، پیامدها، وزن، اتصال)")
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        for row in mat:
            ant, con = row[:ni], row[ni:ni + no]
            w, conn = row[ni + no], row[ni + no + 1]
            for i, av in enumerate(ant):
                nmf = len(struct_list(
                    inputs[i]["MembershipFunctions"]))
                if av != int(av) or abs(av) > nmf:
                    err(f"{name}: شاخص MF پیش‌فرض {av:g} "
                        "بیرون بازه است")
            for j, cv in enumerate(con):
                nmf = len(struct_list(
                    outputs[j]["MembershipFunctions"]))
                if cv != int(cv) or not 1 <= cv <= nmf:
                    err(f"{name}: شاخص MF پیامد {cv:g} "
                        "بیرون بازه است")
            if not np.isfinite(w) or not 0 <= w <= 1:
                err(f"{name}: وزن قاعده میان 0 و 1 باشد")
            if conn not in (1, 2):
                err(f"{name}: اتصال 1 (AND) یا 2 (OR) باشد")
            rules.append({
                "Antecedent": ant.reshape(1, -1),
                "Consequent": con.reshape(1, -1),
                "Weight": np.array([[w]]),
                "Connection": np.array([[conn]])})
        d["Rules"] = make_structs(RULE_FIELDS, rules)
        return f

    def parse_rule_string(f, s, name):
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        if "=>" not in s:
            err(f"{name}: قاعدهٔ رشته‌ای '=>' می‌خواهد")
        lhs, rhs = s.split("=>", 1)
        weight = 1.0
        m = re.search(r"\(([\d.eE+-]+)\)\s*$", rhs)
        if m:
            weight = float(m.group(1))
            rhs = rhs[:m.start()]
        has_and, has_or = "&" in lhs, "|" in lhs
        if has_and and has_or:
            err(f"{name}: & و | در یک قاعده آمیخته نمی‌شوند")
        conn = 2 if has_or else 1
        ant = np.zeros(len(inputs))
        for term in re.split(r"[&|]", lhs):
            term = term.strip()
            if not term:
                continue
            m = re.match(r"^(\w+)\s*(==|~=|=)\s*(~?)(\w+)$", term)
            if not m:
                err(f"{name}: جملهٔ پیش‌فرض '{term}' خوانا نیست")
            var, op, neg, mf = m.groups()
            idx = next((i for i, v in enumerate(inputs)
                        if v["Name"] == var), None)
            if idx is None:
                err(f"{name}: ورودی '{var}' در FIS نیست")
            mfs = struct_list(inputs[idx]["MembershipFunctions"])
            j = next((k for k, mm in enumerate(mfs)
                      if mm["Name"] == mf), None)
            if j is None:
                err(f"{name}: MF '{mf}' برای '{var}' نیست")
            ant[idx] = -(j + 1) if (neg or op == "~=") else j + 1
        con = np.zeros(len(outputs))
        for term in re.split(r"[&]", rhs):
            term = term.strip()
            if not term:
                continue
            m = re.match(r"^(\w+)\s*(==|=)\s*(\w+)$", term)
            if not m:
                err(f"{name}: جملهٔ پیامد '{term}' خوانا نیست")
            var, _, mf = m.groups()
            idx = next((i for i, v in enumerate(outputs)
                        if v["Name"] == var), None)
            if idx is None:
                err(f"{name}: خروجی '{var}' در FIS نیست")
            mfs = struct_list(outputs[idx]["MembershipFunctions"])
            j = next((k for k, mm in enumerate(mfs)
                      if mm["Name"] == mf), None)
            if j is None:
                err(f"{name}: MF '{mf}' برای '{var}' نیست")
            con[idx] = j + 1
        if np.any(con == 0):
            err(f"{name}: پیامد همهٔ خروجی‌ها در قاعده باشد")
        row = np.concatenate([ant, con, [weight, conn]])
        return add_rule_matrix(f, row.reshape(1, -1), name)

    def add_rule(it, a):
        if len(a) != 2:
            err("addRule: addRule(fis,rule) می‌خواهد")
        f = need_fis(a[0], "addRule")
        s = text_of(a[1])
        if s is not None:
            return parse_rule_string(f, s, "addRule")
        if isinstance(a[1], StringArray) or (
                hasattr(a[1], "data")
                and not isinstance(a[1], np.ndarray)):
            try:
                items = [text_of(v)
                         for v in a[1].flat_column_major()]
            except Exception:
                items = [None]
            if all(v is not None for v in items):
                for v in items:
                    f = parse_rule_string(f, v, "addRule")
                return f
        return add_rule_matrix(f, a[1], "addRule")

    def addrule(it, a):
        if len(a) != 2:
            err("addrule: addrule(fis,ruleMatrix) می‌خواهد")
        return add_rule_matrix(need_fis(a[0], "addrule"), a[1],
                               "addrule")

    def rm_var(kind, name):
        def fn(it, a):
            if len(a) != 2:
                err(f"{name}: {name}(fis,name) می‌خواهد")
            f = need_fis(a[0], name)
            d = fis_dict(f)
            key = "Inputs" if kind == "input" else "Outputs"
            vars_ = struct_list(d[key])
            nm = text_of(a[1])
            if nm is not None:
                idx = next((i for i, v in enumerate(vars_)
                            if v["Name"] == nm), None)
            else:
                arr = num_vec(a[1], name, "index")
                idx = int(arr[0]) - 1 if len(arr) == 1 \
                    and arr[0] == int(arr[0]) else None
            if idx is None or not 0 <= idx < len(vars_):
                err(f"{name}: متغیر یافت نشد")
            del vars_[idx]
            d[key] = make_structs(VAR_FIELDS, vars_)
            return f
        return fn

    def rm_mf(it, a):
        if len(a) != 3:
            err("rmMF: rmMF(fis,varName,mfName) می‌خواهد")
        f = need_fis(a[0], "rmMF")
        d = fis_dict(f)
        var, mf = text_of(a[1]), text_of(a[2])
        if var is None or mf is None:
            err("rmMF: نام متغیر و MF رشته باشند")
        kind, key, idx, v = find_var(d, var, "rmMF")
        vars_ = struct_list(d[key])
        mfs = struct_list(v["MembershipFunctions"])
        j = next((k for k, m in enumerate(mfs)
                  if m["Name"] == mf), None)
        if j is None:
            err(f"rmMF: MF '{mf}' نیست")
        del mfs[j]
        vars_[idx]["MembershipFunctions"] = make_structs(
            MF_FIELDS, mfs)
        d[key] = make_structs(VAR_FIELDS, vars_)
        return f

    def rm_rule(it, a):
        if len(a) != 2:
            err("rmRule: rmRule(fis,index) می‌خواهد")
        f = need_fis(a[0], "rmRule")
        d = fis_dict(f)
        rules = struct_list(d["Rules"])
        arr = num_vec(a[1], "rmRule", "index")
        if len(arr) != 1 or arr[0] != int(arr[0]) \
                or not 1 <= arr[0] <= len(rules):
            err("rmRule: شاخص قاعده بیرون بازه است")
        del rules[int(arr[0]) - 1]
        d["Rules"] = make_structs(RULE_FIELDS, rules)
        return f

    # ---------- evaluation ----------
    def defuzz_core(x, mu, method, name="defuzz"):
        if method == "centroid":
            s = np.sum(mu)
            return float(np.sum(x * mu) / s) if s > 0 else np.nan
        if np.max(mu) <= 0:
            return np.nan
        if method == "bisector":
            cum = np.cumsum(mu)
            return float(x[np.searchsorted(cum, cum[-1] / 2)])
        peak = x[mu >= np.max(mu) - 1e-12]
        return float({"mom": np.mean(peak), "som": peak[0],
                      "lom": peak[-1]}[method])

    def defuzz(it, a):
        if len(a) != 3:
            err("defuzz: defuzz(x,mf,type) می‌خواهد")
        x = num_vec(a[0], "defuzz", "x")
        mu = num_vec(a[1], "defuzz", "mf")
        method = text_of(a[2])
        if len(x) != len(mu):
            err("defuzz: x و mf هم‌درازا باشند")
        if method is None or method.strip().lower() not in (
                "centroid", "bisector", "mom", "som", "lom"):
            err("defuzz: type یکی از centroid و bisector و mom "
                "و som و lom باشد")
        return np.array([[defuzz_core(
            x, mu, method.strip().lower())]])

    def eval_fis(f, X, npoints=1001):
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        if not inputs or not outputs:
            err("evalfis: FIS دست‌کم یک ورودی و یک خروجی "
                "می‌خواهد")
        if not rules:
            err("evalfis: FIS قاعده‌ای ندارد")
        ni, no = len(inputs), len(outputs)
        if not (isinstance(X, np.ndarray) and X.dtype != object
                and not np.iscomplexobj(X)):
            err("evalfis: دادهٔ ورودی ماتریس عددی باشد")
        X = np.asarray(X, dtype=float)
        if X.ndim == 0:
            X = X.reshape(1, 1)
        if ni == 1:
            X = X.reshape(-1, 1)
        elif X.ndim == 1:
            X = X.reshape(1, -1)
        if X.ndim != 2 or X.shape[1] != ni or X.shape[0] == 0:
            err(f"evalfis: داده {ni} ستون می‌خواهد "
                "(هر سطر یک نقطه)")
        grids = []
        for v in outputs:
            lo, hi = v["Range"].ravel()
            grids.append(np.linspace(lo, hi, npoints))
        out = np.zeros((X.shape[0], no))
        for r_i, row in enumerate(X):
            degs = []
            for i, v in enumerate(inputs):
                degs.append([
                    float(mf_eval(
                        m["Type"], np.array([row[i]]),
                        m["Parameters"].ravel())[0])
                    for m in struct_list(
                        v["MembershipFunctions"])])
            firing, cons = [], []
            for rule in rules:
                ant = rule["Antecedent"].ravel()
                vals = []
                for i, av in enumerate(ant):
                    if av == 0:
                        continue
                    dv = degs[i][abs(int(av)) - 1]
                    vals.append(1 - dv if av < 0 else dv)
                if not vals:
                    fire = 1.0
                elif rule["Connection"].ravel()[0] == 2:
                    fire = 1 - float(np.prod(
                        [1 - v for v in vals])) \
                        if d["OrMethod"] == "probor" else max(vals)
                else:
                    fire = float(np.prod(vals)) \
                        if d["AndMethod"] == "prod" else min(vals)
                firing.append(fire
                              * rule["Weight"].ravel()[0])
                cons.append(rule["Consequent"].ravel())
            firing = np.array(firing)
            for j, v in enumerate(outputs):
                mfs = struct_list(v["MembershipFunctions"])
                if d["Type"] == "sugeno":
                    z = []
                    for con in cons:
                        m = mfs[int(con[j]) - 1]
                        p = m["Parameters"].ravel()
                        if m["Type"] == "constant":
                            z.append(p[0])
                        elif m["Type"] == "linear":
                            z.append(float(np.dot(p[:-1], row)
                                           + p[-1]))
                        else:
                            err("evalfis: خروجی سوگنو constant "
                                "یا linear باشد")
                    z = np.array(z)
                    if d["DefuzzificationMethod"] == "wtsum":
                        out[r_i, j] = np.sum(firing * z)
                    else:
                        s = np.sum(firing)
                        out[r_i, j] = np.sum(firing * z) / s \
                            if s > 0 else np.nan
                    continue
                grid = grids[j]
                agg = np.zeros_like(grid)
                for fire, con in zip(firing, cons):
                    m = mfs[int(con[j]) - 1]
                    mu = mf_eval(m["Type"], grid,
                                 m["Parameters"].ravel())
                    implied = fire * mu \
                        if d["ImpMethod"] == "prod" \
                        else np.minimum(fire, mu)
                    if d["AggMethod"] == "sum":
                        agg = agg + implied
                    elif d["AggMethod"] == "probor":
                        agg = agg + implied - agg * implied
                    else:
                        agg = np.maximum(agg, implied)
                out[r_i, j] = defuzz_core(
                    grid, agg, d["DefuzzificationMethod"],
                    "evalfis")
        return out

    def evalfis(it, a):
        if len(a) < 2:
            err("evalfis: evalfis(fis,input) می‌خواهد")
        if is_fis(a[0]):
            f, X, rest = need_fis(a[0], "evalfis"), a[1], a[2:]
        elif is_fis(a[1]):
            f, X, rest = need_fis(a[1], "evalfis"), a[0], a[2:]
        else:
            err("evalfis: یکی از دو ورودی FIS باشد")
        npoints = 1001
        if rest:
            opt = text_of(rest[0]) if len(rest) == 2 else None
            if opt is None or opt.strip().lower() \
                    != "numsamplespoints":
                err("evalfis: گزینهٔ شناخته‌شده فقط "
                    "'NumSamplePoints' است")
            arr = num_vec(rest[1], "evalfis", "NumSamplePoints")
            if len(arr) != 1 or arr[0] != int(arr[0]) \
                    or arr[0] < 2:
                err("evalfis: NumSamplePoints صحیح دست‌کم 2 باشد")
            npoints = int(arr[0])
        return eval_fis(f, X, npoints)

    # ---------- misc ----------
    def rule_text(d, rule):
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        ant = rule["Antecedent"].ravel()
        con = rule["Consequent"].ravel()
        conn = " or " if rule["Connection"].ravel()[0] == 2 \
            else " and "
        terms = []
        for i, av in enumerate(ant):
            if av == 0:
                continue
            mfs = struct_list(inputs[i]["MembershipFunctions"])
            nm = mfs[abs(int(av)) - 1]["Name"]
            terms.append(f"({inputs[i]['Name']} is "
                         f"{'not ' if av < 0 else ''}{nm})")
        cons = []
        for j, cv in enumerate(con):
            mfs = struct_list(outputs[j]["MembershipFunctions"])
            cons.append(f"({outputs[j]['Name']} is "
                        f"{mfs[int(cv) - 1]['Name']})")
        return ("If " + (conn.join(terms) or "(always)")
                + " then " + " and ".join(cons)
                + f" ({rule['Weight'].ravel()[0]:g})")

    def showrule(it, a):
        if len(a) not in (1, 2):
            err("showrule: showrule(fis) می‌خواهد")
        f = need_fis(a[0], "showrule")
        d = fis_dict(f)
        rows = [[f"{i + 1}. {rule_text(d, r)}"]
                for i, r in enumerate(struct_list(d["Rules"]))]
        return StringArray(rows if rows else [[]])

    def showfis(it, a):
        if len(a) != 1:
            err("showfis: showfis(fis) می‌خواهد")
        f = need_fis(a[0], "showfis")
        d = fis_dict(f)
        return (f"{d['Name']} ({d['Type']}): "
                f"{len(struct_list(d['Inputs']))} inputs, "
                f"{len(struct_list(d['Outputs']))} outputs, "
                f"{len(struct_list(d['Rules']))} rules; "
                f"And={d['AndMethod']} Or={d['OrMethod']} "
                f"Imp={d['ImpMethod']} Agg={d['AggMethod']} "
                f"Defuzz={d['DefuzzificationMethod']}")

    PROP_ALIAS = {"name": "Name", "type": "Type",
                  "andmethod": "AndMethod",
                  "ormethod": "OrMethod",
                  "impmethod": "ImpMethod",
                  "aggmethod": "AggMethod",
                  "defuzzmethod": "DefuzzificationMethod",
                  "defuzzificationmethod":
                      "DefuzzificationMethod"}

    def getfis(it, a):
        if len(a) != 2:
            err("getfis: getfis(fis,property) می‌خواهد")
        f = need_fis(a[0], "getfis")
        d = fis_dict(f)
        prop = text_of(a[1])
        if prop is None:
            err("getfis: property رشته باشد")
        key = prop.strip().lower()
        if key in PROP_ALIAS:
            return d[PROP_ALIAS[key]]
        counts = {"numinputs": "Inputs", "numoutputs": "Outputs",
                  "numrules": "Rules"}
        if key in counts:
            return np.array(
                [[float(len(struct_list(d[counts[key]])))]])
        err(f"getfis: ویژگی '{prop}' شناخته نیست")

    def setfis(it, a):
        if len(a) < 3 or len(a) % 2 == 0:
            err("setfis: setfis(fis,property,value,...) می‌خواهد")
        f = need_fis(a[0], "setfis")
        d = fis_dict(f)
        for i in range(1, len(a), 2):
            prop = text_of(a[i])
            if prop is None:
                err("setfis: property رشته باشد")
            key = prop.strip().lower()
            if key not in PROP_ALIAS or PROP_ALIAS[key] == "Type":
                err(f"setfis: ویژگی '{prop}' نوشتنی نیست")
            canon = PROP_ALIAS[key]
            if canon == "Name":
                v = text_of(a[i + 1])
                if v is None:
                    err("setfis: Name رشته باشد")
                d["Name"] = v
            else:
                set_method(d, canon, a[i + 1], "setfis")
        return f

    def plotmf(it, a):
        if len(a) not in (2, 3):
            err("plotmf: plotmf(fis,'input'|'output',index) "
                "می‌خواهد")
        f = need_fis(a[0], "plotmf")
        d = fis_dict(f)
        if len(a) == 3:
            kind = text_of(a[1])
            if kind is None or kind.strip().lower() not in (
                    "input", "output"):
                err("plotmf: نوع 'input' یا 'output' باشد")
            key = "Inputs" if kind.strip().lower() == "input" \
                else "Outputs"
            arr = num_vec(a[2], "plotmf", "index")
            vars_ = struct_list(d[key])
            if len(arr) != 1 or arr[0] != int(arr[0]) \
                    or not 1 <= arr[0] <= len(vars_):
                err("plotmf: شاخص متغیر بیرون بازه است")
            v = vars_[int(arr[0]) - 1]
        else:
            var = text_of(a[1])
            if var is None:
                err("plotmf: نام متغیر رشته باشد")
            _, _, _, v = find_var(d, var, "plotmf")
        lo, hi = v["Range"].ravel()
        x = np.linspace(lo, hi, 101)
        cols = []
        for m in struct_list(v["MembershipFunctions"]):
            if m["Type"] in ("constant", "linear"):
                cols.append(np.full_like(
                    x, m["Parameters"].ravel()[-1]
                    if m["Type"] == "constant" else 0.0))
            else:
                cols.append(mf_eval(m["Type"], x,
                                    m["Parameters"].ravel()))
        y = np.column_stack(cols) if cols else np.empty((101, 0))
        return multi_out(it, [x.reshape(1, -1), y])

    def gensurf(it, a):
        if not 1 <= len(a) <= 4:
            err("gensurf: gensurf(fis[,inputIndex,outputIndex,"
                "numPoints]) می‌خواهد")
        f = need_fis(a[0], "gensurf")
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        if len(inputs) < 2:
            err("gensurf: دست‌کم دو ورودی می‌خواهد")
        idx = [0, 1]
        out_idx, n = 0, 15
        if len(a) >= 2:
            arr = num_vec(a[1], "gensurf", "inputIndex")
            if len(arr) != 2 or np.any(arr != np.floor(arr)) \
                    or np.any(arr < 1) \
                    or np.any(arr > len(inputs)):
                err("gensurf: inputIndex دو شاخص معتبر باشد")
            idx = [int(arr[0]) - 1, int(arr[1]) - 1]
        if len(a) >= 3:
            arr = num_vec(a[2], "gensurf", "outputIndex")
            if len(arr) != 1 or arr[0] != int(arr[0]) \
                    or not 1 <= arr[0] <= len(outputs):
                err("gensurf: outputIndex معتبر باشد")
            out_idx = int(arr[0]) - 1
        if len(a) == 4:
            arr = num_vec(a[3], "gensurf", "numPoints")
            if len(arr) != 1 or arr[0] != int(arr[0]) or arr[0] < 2:
                err("gensurf: numPoints صحیح دست‌کم 2 باشد")
            n = int(arr[0])
        xs = np.linspace(*inputs[idx[0]]["Range"].ravel(), n)
        ys = np.linspace(*inputs[idx[1]]["Range"].ravel(), n)
        X, Y = np.meshgrid(xs, ys)
        # other inputs held at range midpoints
        base = np.array([np.mean(v["Range"]) for v in inputs])
        pts = np.tile(base, (n * n, 1))
        pts[:, idx[0]] = X.ravel()
        pts[:, idx[1]] = Y.ravel()
        Z = eval_fis(f, pts)[:, out_idx].reshape(n, n)
        return multi_out(it, [X, Y, Z])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    mf_help = {
        "trimf": ("y = trimf(x,[a b c])\nتابع عضویت مثلثی با "
                  "قلهٔ ۱ در b و صفر بیرون [a c].\n"
                  "مثال: y = trimf([0 2.5 5],[0 0 5])"),
        "trapmf": ("y = trapmf(x,[a b c d])\nتابع عضویت "
                   "ذوزنقه‌ای با سکوی ۱ میان b و c.\n"
                   "مثال: y = trapmf([0 5 10],[0 0 5 10])"),
        "gaussmf": ("y = gaussmf(x,[sigma c])\nتابع عضویت "
                    "گاوسی با مرکز c و پهنای sigma.\n"
                    "مثال: y = gaussmf([-1 0 1],[1 0])"),
        "gauss2mf": ("y = gauss2mf(x,[sig1 c1 sig2 c2])\nتابع "
                     "عضویت گاوسی دوسویه با سکوی ۱ میان c1 و c2.\n"
                     "مثال: y = gauss2mf([0 2 4],[1 0 1 4])"),
        "gbellmf": ("y = gbellmf(x,[a b c])\nتابع عضویت زنگوله‌ای "
                    "تعمیم‌یافته با مرکز c.\n"
                    "مثال: y = gbellmf([0 2],[2 2 0])"),
        "sigmf": ("y = sigmf(x,[a c])\nتابع عضویت سیگمویدی "
                  "1/(1+exp(-a(x-c))).\n"
                  "مثال: y = sigmf([-1 0 1],[2 0])"),
        "dsigmf": ("y = dsigmf(x,[a1 c1 a2 c2])\nتفاضل دو تابع "
                   "عضویت سیگمویدی.\n"
                   "مثال: y = dsigmf([0 5],[2 0 2 5])"),
        "psigmf": ("y = psigmf(x,[a1 c1 a2 c2])\nحاصل‌ضرب دو "
                   "تابع عضویت سیگمویدی.\n"
                   "مثال: y = psigmf([0 5],[2 0 2 5])"),
        "pimf": ("y = pimf(x,[a b c d])\nتابع عضویت پی: حاصل‌ضرب "
                 "smf و zmf.\n"
                 "مثال: y = pimf([5 7.5 10],[0 5 10 15])"),
        "smf": ("y = smf(x,[a b])\nتابع عضویت اسپلاین S از ۰ در "
                "a تا ۱ در b.\n"
                "مثال: y = smf([0 5 10],[0 10])"),
        "zmf": ("y = zmf(x,[a b])\nتابع عضویت اسپلاین Z از ۱ در "
                "a تا ۰ در b.\n"
                "مثال: y = zmf([0 5 10],[0 10])"),
    }
    for kind, help_text in mf_help.items():
        add(kind, mf_builtin(kind), help_text, (2, 1))

    add("mamfis", lambda it, a: make_fis("mamdani", a, "mamfis"),
        "fis = mamfis\nسامانهٔ استنتاج فازی ممدانی با پیش‌فرض‌های "
        "min/max/min/max/centroid؛ گزینه‌های نام-مقدار Name و "
        "AndMethod و OrMethod و ImpMethod و AggMethod و "
        "DefuzzificationMethod.\n"
        "مثال: fis = mamfis('Name','tipper')", (12, 1))
    add("sugfis", lambda it, a: make_fis("sugeno", a, "sugfis"),
        "fis = sugfis\nسامانهٔ استنتاج فازی سوگنو با پیش‌فرض‌های "
        "prod/probor/prod/sum/wtaver و پیامدهای constant و "
        "linear.\n"
        "مثال: fis = sugfis('Name','tipper')", (12, 1))
    add("addInput", add_input_output("input", "addInput"),
        "fis = addInput(fis,range,'Name',name)\nورودی تازه با "
        "بازهٔ [min max] به FIS می‌افزاید.\n"
        "مثال: fis = addInput(mamfis(),[0 10],'Name','service')",
        (4, 1))
    add("addOutput", add_input_output("output", "addOutput"),
        "fis = addOutput(fis,range,'Name',name)\nخروجی تازه با "
        "بازهٔ [min max] به FIS می‌افزاید.\n"
        "مثال: fis = addOutput(mamfis(),[0 30],'Name','tip')",
        (4, 1))
    add("addMF", add_mf,
        "fis = addMF(fis,varName,mfType,params,'Name',name)\n"
        "تابع عضویت به متغیر نام‌برده می‌افزاید.\n"
        "مثال: fis = addMF(addInput(mamfis(),[0 10],'Name','s'),"
        "'s','trimf',[0 0 5],'Name','poor')", (7, 1))
    add("addRule", add_rule,
        "fis = addRule(fis,rule)\nقاعدهٔ رشته‌ای چون "
        "\"service==poor => tip=cheap\" یا ماتریس قاعده "
        "می‌افزاید؛ & یعنی AND و | یعنی OR و وزن در پرانتز "
        "پایانی است.\n"
        "مثال: fis = mamfis(); fis = addInput(fis,[0 10],'Name',"
        "'s'); fis = addMF(fis,'s','trimf',[0 0 5],'Name','poor'); "
        "fis = addOutput(fis,[0 30],'Name','tip'); "
        "fis = addMF(fis,'tip','trimf',[0 5 10],'Name','cheap'); "
        "fis = addRule(fis,\"s==poor => tip=cheap\")", (2, 1))
    add("rmInput", rm_var("input", "rmInput"),
        "fis = rmInput(fis,name)\nورودی نام‌برده را از FIS "
        "برمی‌دارد.\n"
        "مثال: fis = rmInput(addInput(mamfis(),[0 10],'Name','s'),"
        "'s')", (2, 1))
    add("rmOutput", rm_var("output", "rmOutput"),
        "fis = rmOutput(fis,name)\nخروجی نام‌برده را از FIS "
        "برمی‌دارد.\n"
        "مثال: fis = rmOutput(addOutput(mamfis(),[0 30],'Name',"
        "'tip'),'tip')", (2, 1))
    add("rmMF", rm_mf,
        "fis = rmMF(fis,varName,mfName)\nتابع عضویت نام‌برده را "
        "برمی‌دارد.\n"
        "مثال: fis = addInput(mamfis(),[0 10],'Name','s'); "
        "fis = addMF(fis,'s','trimf',[0 0 5],'Name','poor'); "
        "fis = rmMF(fis,'s','poor')", (3, 1))
    add("rmRule", rm_rule,
        "fis = rmRule(fis,index)\nقاعدهٔ شمارهٔ index را "
        "برمی‌دارد.\n"
        "مثال: fis = mamfis(); fis = addvar(fis,'input','s',"
        "[0 10]); fis = addmf(fis,'input',1,'poor','trimf',"
        "[0 0 5]); fis = addvar(fis,'output','tip',[0 30]); "
        "fis = addmf(fis,'output',1,'cheap','trimf',[0 5 10]); "
        "fis = addrule(fis,[1 1 1 1]); fis = rmRule(fis,1)",
        (2, 1))
    add("addvar", addvar,
        "fis = addvar(fis,'input'|'output',name,range)\nصورت "
        "قدیمی افزودن متغیر به FIS.\n"
        "مثال: fis = addvar(mamfis(),'input','service',[0 10])",
        (4, 1))
    add("addmf", addmf,
        "fis = addmf(fis,'input'|'output',index,name,type,"
        "params)\nصورت قدیمی افزودن تابع عضویت.\n"
        "مثال: fis = addvar(mamfis(),'input','s',[0 10]); "
        "fis = addmf(fis,'input',1,'poor','trimf',[0 0 5])",
        (6, 1))
    add("addrule", addrule,
        "fis = addrule(fis,ruleMatrix)\nماتریس قاعده: هر سطر "
        "[پیش‌فرض‌ها پیامدها وزن اتصال]؛ ۰ یعنی بی‌تفاوت، منفی "
        "یعنی NOT، اتصال ۱ یعنی AND و ۲ یعنی OR.\n"
        "مثال: fis = mamfis(); fis = addvar(fis,'input','s',"
        "[0 10]); fis = addmf(fis,'input',1,'poor','trimf',"
        "[0 0 5]); fis = addvar(fis,'output','tip',[0 30]); "
        "fis = addmf(fis,'output',1,'cheap','trimf',[0 5 10]); "
        "fis = addrule(fis,[1 1 1 1])", (2, 1))
    add("evalfis", evalfis,
        "y = evalfis(fis,input)\nFIS را روی هر سطر دادهٔ ورودی "
        "ارزیابی می‌کند؛ گزینهٔ 'NumSamplePoints' شبکهٔ "
        "غیرفازی‌سازی ممدانی را تعیین می‌کند.\n"
        "مثال: fis = mamfis(); fis = addvar(fis,'input','s',"
        "[0 10]); fis = addmf(fis,'input',1,'poor','trimf',"
        "[0 0 5]); fis = addvar(fis,'output','tip',[0 30]); "
        "fis = addmf(fis,'output',1,'cheap','trimf',[0 5 10]); "
        "fis = addrule(fis,[1 1 1 1]); y = evalfis(fis,0)",
        (4, 1))
    add("evalmf", evalmf,
        "y = evalmf(x,params,type)\nتابع عضویت نوع type را با "
        "پارامترهای داده‌شده روی x ارزیابی می‌کند.\n"
        "مثال: y = evalmf([0 2.5 5],[0 0 5],'trimf')", (3, 1))
    add("defuzz", defuzz,
        "y = defuzz(x,mf,type)\nغیرفازی‌سازی مجموعهٔ نمونه‌برداری "
        "شده: centroid یا bisector یا mom یا som یا lom.\n"
        "مثال: y = defuzz([0 1 2],[0 1 0],'centroid')", (3, 1))
    add("showrule", showrule,
        "r = showrule(fis)\nقاعده‌های FIS را به‌صورت متن "
        "برمی‌گرداند.\n"
        "مثال: fis = mamfis(); fis = addvar(fis,'input','s',"
        "[0 10]); fis = addmf(fis,'input',1,'poor','trimf',"
        "[0 0 5]); fis = addvar(fis,'output','tip',[0 30]); "
        "fis = addmf(fis,'output',1,'cheap','trimf',[0 5 10]); "
        "fis = addrule(fis,[1 1 1 1]); r = showrule(fis)", (2, 1))
    add("showfis", showfis,
        "s = showfis(fis)\nخلاصهٔ متنی FIS: نوع، شمار متغیرها و "
        "قاعده‌ها و روش‌ها.\n"
        "مثال: s = showfis(mamfis())", (1, 1))
    add("getfis", getfis,
        "v = getfis(fis,property)\nویژگی FIS چون 'name' و "
        "'andmethod' و 'numinputs' را می‌خواند.\n"
        "مثال: v = getfis(mamfis(),'andmethod')", (2, 1))
    add("setfis", setfis,
        "fis = setfis(fis,property,value)\nویژگی FIS چون 'name' "
        "و 'andmethod' و 'defuzzmethod' را می‌نهد.\n"
        "مثال: fis = setfis(mamfis(),'name','tipper')", (7, 1))
    add("plotmf", plotmf,
        "[x,y] = plotmf(fis,'input'|'output',index)\nدادهٔ "
        "تابع‌های عضویت متغیر روی بازه‌اش؛ هر ستون y یک MF است.\n"
        "مثال: fis = addvar(mamfis(),'input','s',[0 10]); "
        "fis = addmf(fis,'input',1,'poor','trimf',[0 0 5]); "
        "[x,y] = plotmf(fis,'input',1)", (3, 2))
    add("gensurf", gensurf,
        "[X,Y,Z] = gensurf(fis[,inputIndex,outputIndex,"
        "numPoints])\nسطح خروجی FIS روی دو ورودی؛ پیش‌فرض "
        "numPoints پانزده است و ورودی‌های دیگر در میانهٔ بازه "
        "ثابت‌اند.\n"
        "مثال: fis = mamfis(); fis = addvar(fis,'input','a',"
        "[0 10]); fis = addmf(fis,'input',1,'lo','trimf',"
        "[0 0 5]); fis = addvar(fis,'input','b',[0 10]); "
        "fis = addmf(fis,'input',2,'lo','trimf',[0 0 5]); "
        "fis = addvar(fis,'output','o',[0 10]); "
        "fis = addmf(fis,'output',1,'lo','trimf',[0 0 5]); "
        "fis = addrule(fis,[1 1 1 1 1]); [X,Y,Z] = gensurf(fis)",
        (4, 3))
    return S
