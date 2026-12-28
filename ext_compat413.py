"""Plan-2 step 413 (Lane 1): fuzzy-logic defects D1-D4 of
fuzz410-fa.md (33/22761 elements mismatched before;
fuzz410_fuzzy.py is the witness).  This module loads after
ext_fuzz410 (ext_compat* sort last in mr._load_extensions) and
overrides the FIS constructors and accessors, capturing the
originals for the forms that were already clean.

- D1 class(fis) is 'mamfis'/'sugfis'/'mamfistype2' (and isa /
  isobject agree); the FIS stays a struct with the documented
  fields underneath, so dot access is unchanged.
- D2 the bare constructor form (f = mamfis) works: mr.py's
  bare-builtin list gains mamfis/sugfis/mamfistype2 (and
  anfisOptions, whose bare form is documented).
- D3 the seven missing documented names are built with real
  numerics, not stubs: anfis (hybrid least-squares +
  backpropagation premise tuning, anfisOptions companion),
  genfis (grid partition / subtractive clustering / FCM
  clustering, genfisOptions companion), fcm (fuzzy c-means),
  subclust (Chiu subtractive clustering), mamfistype2
  (interval type-2 Mamdani: LowerScale/LowerLag MFs, firing
  intervals, Karnik-Mendel type reduction in evalfis),
  writefis/readfis (the .fis text format, round-trip exact).
- D4 mamfis/sugfis/mamfistype2 accept 'NumInputs'/'NumOutputs'
  with 'NumInputMFs'/'NumOutputMFs' (default 3), 'MFType'
  ('trimf' default, 'gaussmf') and 'AddRules'
  ('allcombinations' default, 'none'); addInput/addOutput
  accept 'NumMFs'/'MFType', addMF accepts
  'LowerScale'/'LowerLag' for type-2 systems.

Contracts are the MathWorks pages read 2026-12-25 (mamfis /
mamfistype2 / genfis / genfisOptions / anfis / fcm / subclust /
writefis / readfis).  Honest remainders: the exact uniform-MF
placement inside a variable range is only documented as
"uniformly distributed with approximately 80% overlap", so the
trimf half-width 0.8*spacing (matching published .fis
examples) and gaussmf sigma = spacing/2 are our reading;
genfis clustering consequent/MF-width formulas are the
documented method (least squares for genfis2-style subtractive
consequents, cluster centres as MF centres) with the width
reading stated in code; the type-2 .fis file layout beyond
the type-1 sections is unverified against MATLAB (our
TypeReductionMethod line and trailing [LowerScale LowerLag]
MF field round-trip here); sugfistype2, convertToType2,
fcmOptions and the writeFIS/readFIS spellings are not built;
custom AND/OR/implication function handles are not accepted.
"""


def register(H):
    import itertools
    import math
    import os
    import re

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

    # ---------- shared FIS structure helpers ----------
    VAR_FIELDS = ["Name", "Range", "MembershipFunctions"]
    MF_FIELDS = ["Name", "Type", "Parameters"]
    RULE_FIELDS = ["Antecedent", "Consequent", "Weight",
                   "Connection"]
    FIS_FIELDS = ["Name", "Type", "AndMethod", "OrMethod",
                  "ImpMethod", "AggMethod",
                  "DefuzzificationMethod", "Inputs", "Outputs",
                  "Rules"]
    MF_NPARAM = {"trimf": 3, "trapmf": 4, "gaussmf": 2,
                 "gauss2mf": 4, "gbellmf": 3, "sigmf": 2,
                 "dsigmf": 4, "psigmf": 4, "pimf": 4, "smf": 2,
                 "zmf": 2, "linsmf": 2, "linzmf": 2,
                 "constant": 1}
    LOWER_SCALE0 = 0.8
    LOWER_LAG0 = 0.1

    def struct_list(sa):
        return [d for row in sa.data for d in row]

    def make_structs(fields, dicts):
        if not dicts:
            return StructArray(fields, [[]])
        return StructArray(fields, [[dict(d) for d in dicts]])

    def is_fis(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and set(FIS_FIELDS) <= set(v.fields)

    def fis_dict(f):
        return f.data[0][0]

    def is_type2(f):
        return is_fis(f) and "TypeReductionMethod" in f.fields

    def fis_class(f):
        d = fis_dict(f)
        if is_type2(f):
            return "mamfistype2" if d["Type"] == "mamdani" \
                else "sugfistype2"
        return "mamfis" if d["Type"] == "mamdani" else "sugfis"

    def need_fis(v, name):
        if not is_fis(v):
            err(f"{name}: ورودی نخست FIS باشد (mamfis یا sugfis "
                "یا mamfistype2)")
        return v

    def num_mat(v, name, what):
        if isinstance(v, np.ndarray) and v.dtype != object \
                and not np.iscomplexobj(v):
            a = np.asarray(v, dtype=float)
            if a.ndim == 1:
                a = a.reshape(1, -1)
            if a.ndim == 2 and a.size:
                return a
        err(f"{name}: {what} ماتریس عددی باشد")

    def num_vec(v, name, what):
        a = num_mat(v, name, what)
        if min(a.shape) != 1:
            err(f"{name}: {what} بردار عددی باشد")
        return a.ravel()

    def scalar_num(v, name, what):
        a = num_vec(v, name, what)
        if len(a) != 1:
            err(f"{name}: {what} اسکالر باشد")
        return float(a[0])

    def text_items(v):
        """Char / string / string array -> list of str or None."""
        t = text_of(v)
        if t is not None:
            return [t]
        if isinstance(v, StringArray):
            items = [text_of(x) for x in v.flat_column_major()]
            if all(x is not None for x in items):
                return items
        return None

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

    # ---------- extra-field stash/restore ----------
    # ext_fuzz410 copies a FIS through its fixed field lists, so
    # fields it does not know (TypeReductionMethod, MF
    # LowerScale/LowerLag) would be dropped by its mutators.
    # Wrap those mutators: stash extras by variable/MF name,
    # delegate, reattach.
    def stash(f):
        if not is_fis(f):
            return None
        d = fis_dict(f)
        st = {"fis": {k: d[k] for k in f.fields
                      if k not in FIS_FIELDS},
              "var": {}, "mf": {}}
        for kind, key in (("input", "Inputs"),
                          ("output", "Outputs")):
            for v in struct_list(d[key]):
                extra = {k: v[k] for k in d[key].fields
                         if k not in VAR_FIELDS}
                if extra:
                    st["var"][(kind, v["Name"])] = extra
                mfs = v["MembershipFunctions"]
                for m in struct_list(mfs):
                    extra = {k: m[k] for k in mfs.fields
                             if k not in MF_FIELDS}
                    if extra:
                        st["mf"][(kind, v["Name"], m["Name"])] = \
                            extra
        return st

    def restore(f, st):
        if st is None or not is_fis(f):
            return f
        d = dict(fis_dict(f))
        for kind, key in (("input", "Inputs"),
                          ("output", "Outputs")):
            vars_ = []
            var_fields = list(VAR_FIELDS)
            for v in struct_list(d[key]):
                v = dict(v)
                v.update(st["var"].get((kind, v["Name"]), {}))
                for k in v:
                    if k not in var_fields:
                        var_fields.append(k)
                mfs = []
                mf_fields = list(MF_FIELDS)
                for m in struct_list(v["MembershipFunctions"]):
                    m = dict(m)
                    m.update(st["mf"].get(
                        (kind, v["Name"], m["Name"]), {}))
                    for k in m:
                        if k not in mf_fields:
                            mf_fields.append(k)
                    mfs.append(m)
                v["MembershipFunctions"] = make_structs(
                    mf_fields, mfs)
                vars_.append(v)
            d[key] = make_structs(var_fields, vars_)
        d.update(st["fis"])
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    def wrap_mutator(name):
        orig = ORIG[name]

        def fn(it, a):
            st = stash(a[0]) if a else None
            return restore(orig(it, a), st)
        return fn

    # ---------- membership functions ----------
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
            a, b, c, dd = p
            left = np.ones_like(x) if a == b else np.clip(
                (x - a) / (b - a), 0.0, 1.0)
            right = np.ones_like(x) if c == dd else np.clip(
                (dd - x) / (dd - c), 0.0, 1.0)
            return np.minimum(left, right) * (x >= a) * (x <= dd)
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
            z = p[0] * (x - p[1])
            return np.where(z >= 0, 1.0 / (1.0 + np.exp(-z)),
                            np.exp(z) / (1.0 + np.exp(z)))
        if kind == "dsigmf":
            return mf_eval("sigmf", x, p[:2]) \
                - mf_eval("sigmf", x, p[2:])
        if kind == "psigmf":
            return mf_eval("sigmf", x, p[:2]) \
                * mf_eval("sigmf", x, p[2:])
        if kind == "smf":
            t = np.clip((x - p[0]) / (p[1] - p[0]), 0.0, 1.0)
            return np.where(t <= 0.5, 2 * t ** 2,
                            1 - 2 * (1 - t) ** 2)
        if kind == "zmf":
            return 1.0 - mf_eval("smf", x, p)
        if kind == "pimf":
            return mf_eval("smf", x, p[:2]) \
                * mf_eval("zmf", x, p[2:])
        if kind == "linsmf":
            return np.clip((x - p[0]) / (p[1] - p[0]), 0.0, 1.0)
        if kind == "linzmf":
            return np.clip((p[1] - x) / (p[1] - p[0]), 0.0, 1.0)
        if kind == "constant":
            return np.full_like(x, p[0])
        err(f"evalfis: نوع تابع عضویت '{kind}' شناخته نیست")

    def uniform_params(kind, lo, hi, n):
        """n MFs uniformly over [lo,hi], ~80% support overlap
        (the documented placement; see module docstring)."""
        if n == 1:
            centers = [0.5 * (lo + hi)]
            d = hi - lo
        else:
            centers = list(np.linspace(lo, hi, n))
            d = (hi - lo) / (n - 1)
        out = []
        for c in centers:
            if kind == "trimf":
                p = [c - 0.8 * d, c, c + 0.8 * d]
            elif kind == "trapmf":
                p = [c - 0.8 * d, c - 0.2 * d, c + 0.2 * d,
                     c + 0.8 * d]
            elif kind == "gaussmf":
                p = [d / 2, c]
            elif kind == "gauss2mf":
                p = [d / 2, c - 0.25 * d, d / 2, c + 0.25 * d]
            elif kind == "gbellmf":
                p = [d / 2, 2.0, c]
            elif kind == "sigmf":
                p = [4.0 / d, c]
            elif kind in ("dsigmf", "psigmf"):
                p = [4.0 / d, c - 0.5 * d, -4.0 / d, c + 0.5 * d]
            elif kind == "pimf":
                p = [c - 0.8 * d, c - 0.2 * d, c + 0.2 * d,
                     c + 0.8 * d]
            elif kind in ("smf", "zmf", "linsmf", "linzmf"):
                p = [c - 0.5 * d, c + 0.5 * d]
            else:
                err(f"MFType '{kind}' شناخته نیست")
            out.append(np.array(p, dtype=float))
        return out

    def make_var(name, lo, hi, mf_specs, type2=False):
        """mf_specs: list of (mf_name, mf_type, params array)."""
        mfs = []
        for mf_name, mf_type, params in mf_specs:
            m = {"Name": mf_name, "Type": mf_type,
                 "Parameters": np.asarray(
                     params, dtype=float).reshape(1, -1)}
            if type2:
                m["UpperParameters"] = m["Parameters"].copy()
                m["LowerScale"] = np.array([[LOWER_SCALE0]])
                m["LowerLag"] = np.array([[LOWER_LAG0]])
            mfs.append(m)
        fields = MF_FIELDS + (["UpperParameters", "LowerScale",
                               "LowerLag"] if type2 else [])
        return {"Name": name,
                "Range": np.array([[lo, hi]], dtype=float),
                "MembershipFunctions": make_structs(fields, mfs)}

    def make_rule(ant, con, weight=1.0, conn=1):
        return {"Antecedent": np.asarray(
                    ant, dtype=float).reshape(1, -1),
                "Consequent": np.asarray(
                    con, dtype=float).reshape(1, -1),
                "Weight": np.array([[float(weight)]]),
                "Connection": np.array([[float(conn)]])}

    def assemble_fis(d, inputs, outputs, rules):
        d = dict(d)
        d["Inputs"] = make_structs(VAR_FIELDS, inputs)
        d["Outputs"] = make_structs(VAR_FIELDS, outputs)
        d["Rules"] = make_structs(RULE_FIELDS, rules)
        fields = list(FIS_FIELDS) + [k for k in d
                                     if k not in FIS_FIELDS]
        return StructArray(fields, [[d]])

    # ---------- constructors (D2 bare form, D4 counts) ----------
    METHODS = {"AndMethod": ("min", "prod"),
               "OrMethod": ("max", "probor"),
               "ImpMethod": ("min", "prod"),
               "AggMethod": ("max", "sum", "probor")}
    KEY_ALIAS = {"name": "Name", "andmethod": "AndMethod",
                 "ormethod": "OrMethod", "impmethod": "ImpMethod",
                 "implicationmethod": "ImpMethod",
                 "aggmethod": "AggMethod",
                 "aggregationmethod": "AggMethod",
                 "defuzzificationmethod": "DefuzzificationMethod",
                 "defuzzmethod": "DefuzzificationMethod"}

    def set_method(d, key, value, name):
        v = text_of(value)
        if v is None:
            err(f"{name}: {key} رشته باشد")
        v = v.strip().lower()
        if key == "DefuzzificationMethod":
            allowed = ("centroid", "bisector", "mom", "som",
                       "lom") if d["Type"] == "mamdani" \
                else ("wtaver", "wtsum")
            if "TypeReductionMethod" in d:
                allowed = ("centroid",)
        else:
            allowed = METHODS[key]
        if v not in allowed:
            err(f"{name}: {key} یکی از " + " و ".join(allowed)
                + f" باشد، '{v}' آمد")
        d[key] = v

    def count_opt(value, name, key, positive=False):
        v = scalar_num(value, name, key)
        if v != int(v) or v < (1 if positive else 0):
            err(f"{name}: {key} صحیح "
                + ("مثبت" if positive else "نامنفی") + " باشد")
        return int(v)

    def make_fis(kind, a, name):
        type2 = kind == "mamfistype2"
        if kind in ("mamdani", "mamfistype2"):
            d = {"Name": "fis", "Type": "mamdani",
                 "AndMethod": "min", "OrMethod": "max",
                 "ImpMethod": "min", "AggMethod": "max",
                 "DefuzzificationMethod": "centroid"}
        else:
            d = {"Name": "fis", "Type": "sugeno",
                 "AndMethod": "prod", "OrMethod": "probor",
                 "ImpMethod": "prod", "AggMethod": "sum",
                 "DefuzzificationMethod": "wtaver"}
        if type2:
            d["TypeReductionMethod"] = "karnikmendel"
        num_in = num_out = 0
        num_in_mfs = num_out_mfs = 3
        mf_type = "trimf"
        add_rules = "allcombinations"
        for key, value in pairs(a, name):
            lk = key.lower()
            if lk in KEY_ALIAS:
                canon = KEY_ALIAS[lk]
                if canon == "Name":
                    v = text_of(value)
                    if v is None:
                        err(f"{name}: Name رشته باشد")
                    d["Name"] = v
                else:
                    set_method(d, canon, value, name)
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
                    err(f"{name}: MFType 'trimf' یا 'gaussmf' باشد")
                mf_type = v.strip().lower()
            elif lk == "addrules":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "allcombinations", "none"):
                    err(f"{name}: AddRules 'allcombinations' یا "
                        "'none' باشد")
                add_rules = v.strip().lower()
            elif lk == "typereductionmethod":
                if not type2:
                    err(f"{name}: TypeReductionMethod فقط برای "
                        "mamfistype2 است")
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "karnikmendel", "ekm", "iasc", "eiasc"):
                    err(f"{name}: TypeReductionMethod یکی از "
                        "karnikmendel و ekm و iasc و eiasc باشد")
                d["TypeReductionMethod"] = v.strip().lower()
            elif lk == "disablestructuralchecks":
                v = scalar_num(value, name, key)
                d["DisableStructuralChecks"] = np.array(
                    [[1.0 if v else 0.0]])
            else:
                err(f"{name}: گزینهٔ '{key}' شناخته نیست")
        inputs = []
        for i in range(num_in):
            specs = [(f"mf{j + 1}", mf_type, p) for j, p in
                     enumerate(uniform_params(
                         mf_type, 0.0, 1.0, num_in_mfs))]
            inputs.append(make_var(f"input{i + 1}", 0.0, 1.0,
                                   specs, type2))
        outputs = []
        for i in range(num_out):
            if d["Type"] == "sugeno":
                specs = [(f"mf{j + 1}", "linear",
                          np.zeros(num_in + 1))
                         for j in range(num_out_mfs)]
            else:
                specs = [(f"mf{j + 1}", mf_type, p) for j, p in
                         enumerate(uniform_params(
                             mf_type, 0.0, 1.0, num_out_mfs))]
            outputs.append(make_var(f"output{i + 1}", 0.0, 1.0,
                                    specs, type2))
        rules = []
        if add_rules == "allcombinations" and num_in and num_out:
            for combo in itertools.product(
                    range(1, num_in_mfs + 1), repeat=num_in):
                rules.append(make_rule(
                    list(combo), [1] * num_out))
        return assemble_fis(d, inputs, outputs, rules)

    # ---------- addInput / addOutput / addMF ----------
    def add_var413(kind, name):
        def fn(it, a):
            if not a:
                err(f"{name}: {name}(fis,range) می‌خواهد")
            f = need_fis(a[0], name)
            rest = list(a[1:])
            rng = [0.0, 1.0]
            if rest and not (text_of(rest[0]) is not None):
                rng = num_vec(rest[0], name, "range")
                if len(rng) != 2 or not np.all(np.isfinite(rng)) \
                        or not rng[0] < rng[1]:
                    err(f"{name}: range [min max] با min<max باشد")
                rest = rest[1:]
            nm = None
            num_mfs = 0
            mf_type = "trimf"
            for key, value in pairs(rest, name):
                lk = key.lower()
                if lk == "name":
                    nm = text_of(value)
                    if nm is None or not nm.strip():
                        err(f"{name}: Name رشتهٔ ناتهی باشد")
                elif lk == "nummfs":
                    num_mfs = count_opt(value, name, key, True)
                elif lk == "mftype":
                    v = text_of(value)
                    if v is None or v.strip().lower() \
                            not in MF_NPARAM:
                        err(f"{name}: MFType شناخته نیست")
                    mf_type = v.strip().lower()
                else:
                    err(f"{name}: گزینهٔ '{key}' شناخته نیست")
            st = stash(f)
            args = [f, np.array([rng], dtype=float)]
            if nm is not None:
                args += ["Name", nm]
            out = restore(ORIG[name](it, args), st)
            if num_mfs:
                d = fis_dict(out)
                key = "Inputs" if kind == "input" else "Outputs"
                vars_ = struct_list(d[key])
                v = vars_[-1]
                sug_out = kind == "output" \
                    and d["Type"] == "sugeno" \
                    and mf_type in ("linear", "constant")
                if sug_out:
                    ni = len(struct_list(d["Inputs"]))
                    specs = [(f"mf{j + 1}", mf_type,
                              np.zeros(ni + 1)
                              if mf_type == "linear"
                              else np.zeros(1))
                             for j in range(num_mfs)]
                else:
                    if mf_type in ("linear", "constant"):
                        err(f"{name}: {mf_type} فقط خروجی سوگنو "
                            "است")
                    lo, hi = v["Range"].ravel()
                    specs = [(f"mf{j + 1}", mf_type, p)
                             for j, p in enumerate(uniform_params(
                                 mf_type, lo, hi, num_mfs))]
                new_var = make_var(v["Name"], *v["Range"].ravel(),
                                   specs, is_type2(out))
                vars_[-1] = new_var
                d2 = dict(d)
                d2[key] = make_structs(VAR_FIELDS, vars_)
                out = assemble_fis(
                    {k: d2[k] for k in d2
                     if k not in ("Inputs", "Outputs", "Rules")},
                    struct_list(d2["Inputs"]),
                    struct_list(d2["Outputs"]),
                    struct_list(d2["Rules"]))
            return out
        return fn

    def add_mf413(it, a):
        name = "addMF"
        if len(a) < 2:
            err("addMF: addMF(fis,varName,...) می‌خواهد")
        f = need_fis(a[0], name)
        # split trailing name-value pairs (Name/LowerScale/LowerLag)
        opts = {}
        core = list(a)
        while len(core) >= 4:
            key = text_of(core[-2])
            if key is None or key.strip().lower() not in (
                    "name", "lowerscale", "lowerlag"):
                break
            opts[key.strip().lower()] = core[-1]
            core = core[:-2]
        if "lowerscale" in opts or "lowerlag" in opts:
            if not is_type2(f):
                err("addMF: LowerScale/LowerLag فقط برای FIS "
                    "نوع دوم است")
            for k in ("lowerscale", "lowerlag"):
                if k in opts:
                    v = scalar_num(opts[k], name, k)
                    if not 0.0 <= v <= 1.0:
                        err(f"addMF: {k} میان 0 و 1 باشد")
                    opts[k] = v
        st = stash(f)
        if len(core) == 2:
            # addMF(fis,varName): default MF over the var range
            var = text_of(core[1])
            if var is None:
                err("addMF: نام متغیر رشته باشد")
            d = fis_dict(f)
            found = None
            for kind, key in (("input", "Inputs"),
                              ("output", "Outputs")):
                for v in struct_list(d[key]):
                    if v["Name"] == var:
                        found = (kind, v)
            if found is None:
                err(f"addMF: متغیر '{var}' در FIS نیست")
            kind, v = found
            lo, hi = v["Range"].ravel()
            if kind == "output" and d["Type"] == "sugeno":
                mf_type = "linear"
                params = np.zeros(len(struct_list(d["Inputs"])) + 1)
            else:
                mf_type = "trimf"
                params = uniform_params("trimf", lo, hi, 3)[1]
            core = [f, var, mf_type,
                    np.asarray(params).reshape(1, -1)]
        args = list(core)
        if "name" in opts:
            args += ["Name", opts["name"]]
        out = restore(ORIG["addMF"](it, args), st)
        if is_type2(out):
            # the MF just added (last of its variable) gains the
            # type-2 fields; existing MFs keep theirs via stash
            d = fis_dict(out)
            var = text_of(core[1])
            for kind, key in (("input", "Inputs"),
                              ("output", "Outputs")):
                vars_ = struct_list(d[key])
                for vi, v in enumerate(vars_):
                    if v["Name"] != var:
                        continue
                    mfs = [dict(m) for m in struct_list(
                        v["MembershipFunctions"])]
                    if mfs:
                        last = mfs[-1]
                        last.setdefault(
                            "UpperParameters",
                            np.array(last["Parameters"], dtype=float))
                        last["LowerScale"] = np.array(
                            [[opts.get("lowerscale", LOWER_SCALE0)]])
                        last["LowerLag"] = np.array(
                            [[opts.get("lowerlag", LOWER_LAG0)]])
                    fields = MF_FIELDS + ["UpperParameters",
                                          "LowerScale", "LowerLag"]
                    v = dict(v)
                    v["MembershipFunctions"] = make_structs(
                        fields, mfs)
                    vars_[vi] = v
                    d2 = dict(d)
                    d2[key] = make_structs(VAR_FIELDS, vars_)
                    return assemble_fis(
                        {k: d2[k] for k in d2 if k not in
                         ("Inputs", "Outputs", "Rules")},
                        struct_list(d2["Inputs"]),
                        struct_list(d2["Outputs"]),
                        struct_list(d2["Rules"]))
        return out

    # ---------- evaluation (type-2 + linsmf/linzmf) ----------
    def lower_mf(mu_upper, scale, lag):
        if lag >= 1.0:
            return np.zeros_like(mu_upper)
        return scale * np.clip((mu_upper - lag) / (1.0 - lag),
                               0.0, 1.0)

    def mf_bounds(m, x):
        """(upper, lower) membership of MF dict m at x array."""
        mu = mf_eval(m["Type"], x, m["Parameters"].ravel())
        scale = float(np.asarray(
            m.get("LowerScale", [[LOWER_SCALE0]])).ravel()[0])
        lag = float(np.asarray(
            m.get("LowerLag", [[LOWER_LAG0]])).ravel()[0])
        return mu, lower_mf(mu, scale, lag)

    def km_centroid(grid, mu_lo, mu_hi):
        """Exact Karnik-Mendel centroid interval [yL, yR] by
        switch-point search with prefix sums (ekm/iasc/eiasc
        converge to the same interval)."""
        if np.max(mu_hi) <= 0:
            return np.nan, np.nan
        # yL: upper weights left of switch, lower right
        def switch(mu_left, mu_right, want_min):
            cl = np.concatenate([[0.0], np.cumsum(mu_left)])
            cr = np.concatenate([[0.0], np.cumsum(mu_right)])
            xl = np.concatenate([[0.0], np.cumsum(grid * mu_left)])
            xr = np.concatenate([[0.0], np.cumsum(grid * mu_right)])
            # switch after k points (k = 0..n)
            den = cl + (cr[-1] - cr)
            num = xl + (xr[-1] - xr)
            with np.errstate(invalid="ignore", divide="ignore"):
                vals = np.where(den > 0, num / np.where(
                    den > 0, den, 1.0), np.nan)
            return np.nanmin(vals) if want_min \
                else np.nanmax(vals)
        y_left = switch(mu_hi, mu_lo, True)
        y_right = switch(mu_lo, mu_hi, False)
        return float(y_left), float(y_right)

    def eval_fis413(f, X, npoints=1001):
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        if not inputs or not outputs:
            err("evalfis: FIS دست‌کم یک ورودی و یک خروجی می‌خواهد")
        if not rules:
            err("evalfis: FIS قاعده‌ای ندارد")
        ni, no = len(inputs), len(outputs)
        X = num_mat(X, "evalfis", "دادهٔ ورودی")
        if ni == 1:
            X = X.reshape(-1, 1)
        elif X.shape[1] != ni:
            if X.size == ni:
                X = X.reshape(1, ni)
            else:
                err(f"evalfis: داده {ni} ستون می‌خواهد "
                    "(هر سطر یک نقطه)")
        type2 = is_type2(f)
        grids = [np.linspace(*v["Range"].ravel(), npoints)
                 for v in outputs]
        out = np.zeros((X.shape[0], no))
        for r_i, row in enumerate(X):
            degs = []  # per input: list of (upper, lower)
            for i, v in enumerate(inputs):
                degs.append([
                    mf_bounds(m, np.array([row[i]]))
                    if type2 else
                    (mf_eval(m["Type"], np.array([row[i]]),
                             m["Parameters"].ravel()),) * 2
                    for m in struct_list(v["MembershipFunctions"])])
                degs[-1] = [(float(u[0]), float(l[0]))
                            for u, l in degs[-1]]
            fire_lo, fire_hi, cons = [], [], []
            for rule in rules:
                ant = rule["Antecedent"].ravel()
                vals_lo, vals_hi = [], []
                for i, av in enumerate(ant):
                    if av == 0:
                        continue
                    u, l = degs[i][abs(int(av)) - 1]
                    if av < 0:
                        vals_lo.append(1 - u)
                        vals_hi.append(1 - l)
                    else:
                        vals_lo.append(l)
                        vals_hi.append(u)

                def combine(vals):
                    if not vals:
                        return 1.0
                    if rule["Connection"].ravel()[0] == 2:
                        return 1 - float(np.prod(
                            [1 - v for v in vals])) \
                            if d["OrMethod"] == "probor" \
                            else max(vals)
                    return float(np.prod(vals)) \
                        if d["AndMethod"] == "prod" else min(vals)
                w = rule["Weight"].ravel()[0]
                fire_lo.append(combine(vals_lo) * w)
                fire_hi.append(combine(vals_hi) * w)
                cons.append(rule["Consequent"].ravel())
            fire_lo = np.array(fire_lo)
            fire_hi = np.array(fire_hi)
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
                        out[r_i, j] = np.sum(fire_hi * z)
                    else:
                        s = np.sum(fire_hi)
                        out[r_i, j] = np.sum(fire_hi * z) / s \
                            if s > 0 else np.nan
                    continue
                grid = grids[j]
                agg_lo = np.zeros_like(grid)
                agg_hi = np.zeros_like(grid)
                for flo, fhi, con in zip(fire_lo, fire_hi, cons):
                    m = mfs[int(con[j]) - 1]
                    if type2:
                        mu_hi, mu_lo = mf_bounds(m, grid)
                    else:
                        mu_hi = mf_eval(m["Type"], grid,
                                        m["Parameters"].ravel())
                        mu_lo = mu_hi
                    if d["ImpMethod"] == "prod":
                        imp_hi, imp_lo = fhi * mu_hi, flo * mu_lo
                    else:
                        imp_hi = np.minimum(fhi, mu_hi)
                        imp_lo = np.minimum(flo, mu_lo)
                    for agg_name in ("hi", "lo"):
                        imp = imp_hi if agg_name == "hi" else imp_lo
                        agg = agg_hi if agg_name == "hi" else agg_lo
                        if d["AggMethod"] == "sum":
                            agg = agg + imp
                        elif d["AggMethod"] == "probor":
                            agg = agg + imp - agg * imp
                        else:
                            agg = np.maximum(agg, imp)
                        if agg_name == "hi":
                            agg_hi = agg
                        else:
                            agg_lo = agg
                if type2:
                    yl, yr = km_centroid(grid, agg_lo, agg_hi)
                    out[r_i, j] = 0.5 * (yl + yr)
                else:
                    mu = agg_hi
                    method = d["DefuzzificationMethod"]
                    if method == "centroid":
                        s = np.sum(mu)
                        out[r_i, j] = np.sum(grid * mu) / s \
                            if s > 0 else np.nan
                    elif np.max(mu) <= 0:
                        out[r_i, j] = np.nan
                    elif method == "bisector":
                        cum = np.cumsum(mu)
                        out[r_i, j] = grid[np.searchsorted(
                            cum, cum[-1] / 2)]
                    else:
                        peak = grid[mu >= np.max(mu) - 1e-12]
                        out[r_i, j] = {"mom": np.mean(peak),
                                       "som": peak[0],
                                       "lom": peak[-1]}[method]
        return out

    def needs_own_eval(f):
        if is_type2(f):
            return True
        d = fis_dict(f)
        for key in ("Inputs", "Outputs"):
            for v in struct_list(d[key]):
                for m in struct_list(v["MembershipFunctions"]):
                    if m["Type"] in ("linsmf", "linzmf"):
                        return True
        return False

    def evalfis413(it, a):
        if len(a) < 2:
            err("evalfis: evalfis(fis,input) می‌خواهد")
        f = a[0] if is_fis(a[0]) else a[1] if is_fis(a[1]) \
            else None
        if f is None or not needs_own_eval(f):
            return ORIG["evalfis"](it, a)
        X = a[1] if f is a[0] else a[0]
        rest = a[2:]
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
        return eval_fis413(f, X, npoints)

    def gensurf413(it, a):
        if not a or not is_fis(a[0]) or not needs_own_eval(a[0]):
            return ORIG["gensurf"](it, a)
        f = a[0]
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        if len(inputs) < 2:
            err("gensurf: دست‌کم دو ورودی می‌خواهد")
        idx, out_idx, n = [0, 1], 0, 15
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
            if len(arr) != 1 or arr[0] != int(arr[0]) \
                    or arr[0] < 2:
                err("gensurf: numPoints صحیح دست‌کم 2 باشد")
            n = int(arr[0])
        if len(a) > 4:
            err("gensurf: gensurf(fis[,inputIndex,outputIndex,"
                "numPoints]) می‌خواهد")
        xs = np.linspace(*inputs[idx[0]]["Range"].ravel(), n)
        ys = np.linspace(*inputs[idx[1]]["Range"].ravel(), n)
        X, Y = np.meshgrid(xs, ys)
        base = np.array([np.mean(v["Range"]) for v in inputs])
        pts = np.tile(base, (n * n, 1))
        pts[:, idx[0]] = X.ravel()
        pts[:, idx[1]] = Y.ravel()
        Z = eval_fis413(f, pts)[:, out_idx].reshape(n, n)
        return multi_out(it, [X, Y, Z])

    # ---------- class / isa / isobject (D1) ----------
    def options_class(v):
        if isinstance(v, StructArray) and v.size == 1:
            if "ClusteringType" in v.fields:
                return {"GridPartition": "GridPartitionOptions",
                        "SubtractiveClustering":
                            "SubtractiveClusteringOptions",
                        "FCMClustering": "FCMClusteringOptions"
                        }.get(fis_dict(v)["ClusteringType"])
            if "EpochNumber" in v.fields \
                    and "InitialFIS" in v.fields:
                return "anfisOptions"
        return None

    def class413(it, a):
        if a and is_fis(a[0]):
            return fis_class(a[0])
        if a:
            oc = options_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa413(it, a):
        if len(a) == 2 and is_fis(a[0]):
            name = text_of(a[1])
            if name is not None:
                return np.array([[name.strip() == fis_class(a[0])]],
                                dtype=bool)
        if len(a) == 2:
            oc = options_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return np.array([[name.strip() == oc]], dtype=bool)
        return ORIG["isa"](it, a)

    def isobject413(it, a):
        if a and (is_fis(a[0]) or options_class(a[0])):
            return np.array([[True]], dtype=bool)
        return ORIG["isobject"](it, a)

    # ---------- getfis / setfis / showfis ----------
    def getfis413(it, a):
        if len(a) == 2 and is_fis(a[0]):
            prop = text_of(a[1])
            if prop is not None and prop.strip().lower() in (
                    "typereductionmethod", "typereduction"):
                if not is_type2(a[0]):
                    err("getfis: FIS نوع یک TypeReductionMethod "
                        "ندارد")
                return fis_dict(a[0])["TypeReductionMethod"]
            if prop is not None and prop.strip().lower() in (
                    "implicationmethod", "aggregationmethod"):
                return fis_dict(a[0])[
                    "ImpMethod" if prop.strip().lower().startswith(
                        "imp") else "AggMethod"]
        return ORIG["getfis"](it, a)

    def setfis413(it, a):
        if len(a) >= 3 and is_fis(a[0]):
            rest = list(a[1:])
            keep = []
            extra = {}
            for i in range(0, len(rest) - 1, 2):
                prop = text_of(rest[i])
                if prop is not None and prop.strip().lower() in (
                        "typereductionmethod", "typereduction"):
                    extra["TypeReductionMethod"] = rest[i + 1]
                elif prop is not None and prop.strip().lower() in (
                        "implicationmethod", "aggregationmethod"):
                    keep += ["ImpMethod" if prop.strip().lower()
                             .startswith("imp") else "AggMethod",
                             rest[i + 1]]
                else:
                    keep += [rest[i], rest[i + 1]]
            if len(rest) % 2:
                keep.append(rest[-1])
            st = stash(a[0])
            out = restore(ORIG["setfis"](it, [a[0]] + keep)
                          if keep else a[0], st)
            if extra:
                if not is_type2(out):
                    err("setfis: TypeReductionMethod فقط برای FIS "
                        "نوع دوم است")
                v = text_of(extra["TypeReductionMethod"])
                if v is None or v.strip().lower() not in (
                        "karnikmendel", "ekm", "iasc", "eiasc"):
                    err("setfis: TypeReductionMethod یکی از "
                        "karnikmendel و ekm و iasc و eiasc باشد")
                d = dict(fis_dict(out))
                d["TypeReductionMethod"] = v.strip().lower()
                out = assemble_fis(
                    {k: d[k] for k in d if k not in
                     ("Inputs", "Outputs", "Rules")},
                    struct_list(d["Inputs"]),
                    struct_list(d["Outputs"]),
                    struct_list(d["Rules"]))
            return out
        return ORIG["setfis"](it, a)

    def showfis413(it, a):
        out = ORIG["showfis"](it, a)
        if a and is_type2(a[0]):
            out += ("; Type2 TypeReduction="
                    + fis_dict(a[0])["TypeReductionMethod"])
        return out

    # ---------- fcm ----------
    def fcm_core(it, data, nc, exponent, max_iter, min_improve,
                 verbose, name="fcm"):
        data = num_mat(data, name, "data")
        if not np.all(np.isfinite(data)):
            err(f"{name}: data متناهی باشد")
        nd = data.shape[0]
        if nc < 2 or nc != int(nc):
            err(f"{name}: شمار خوشه‌ها صحیح بزرگ‌تر از 1 باشد")
        nc = int(nc)
        if exponent <= 1.0 or not np.isfinite(exponent):
            err(f"{name}: exponent بزرگ‌تر از 1 باشد")
        if max_iter < 1 or max_iter != int(max_iter):
            err(f"{name}: MaxNumIteration صحیح مثبت باشد")
        if min_improve <= 0 or not np.isfinite(min_improve):
            err(f"{name}: MinImprovement مثبت باشد")
        rng = getattr(it, "_rng", None) or np.random.default_rng()
        U = rng.random((nc, nd))
        U = U / np.sum(U, axis=0, keepdims=True)
        obj = []
        centers = np.zeros((nc, data.shape[1]))
        for iteration in range(1, int(max_iter) + 1):
            um = U ** exponent
            denom = np.sum(um, axis=1)
            centers = (um @ data) / np.where(
                denom > 0, denom, 1.0)[:, None]
            dist2 = np.sum((data[None, :, :]
                            - centers[:, None, :]) ** 2, axis=2)
            obj.append(float(np.sum(um * dist2)))
            if verbose:
                it.output.append(
                    f"Iteration count = {iteration}, "
                    f"obj. fcn = {obj[-1]:.6f}")
            # update partition matrix
            power = 2.0 / (exponent - 1.0)
            with np.errstate(divide="ignore", invalid="ignore"):
                inv = np.where(dist2 > 0,
                               dist2 ** (-power / 2.0), np.inf)
            U_new = inv / np.sum(inv, axis=0, keepdims=True)
            zero = ~np.isfinite(U_new).all(axis=0)
            if np.any(zero):
                U_new[:, zero] = (dist2[:, zero] == 0).astype(
                    float)
                s = np.sum(U_new[:, zero], axis=0, keepdims=True)
                U_new[:, zero] = U_new[:, zero] / np.where(
                    s > 0, s, 1.0)
            U = U_new
            if len(obj) > 1 and obj[-2] - obj[-1] < min_improve:
                break
        return centers, U, np.array(obj).reshape(-1, 1)

    def fcm413(it, a):
        if len(a) not in (2, 3):
            err("fcm: fcm(data,numClusters[,options]) می‌خواهد")
        nc = scalar_num(a[1], "fcm", "numClusters")
        exponent, max_iter, min_improve, verbose = 2.0, 100, 1e-5, 1
        if len(a) == 3:
            opts = num_vec(a[2], "fcm", "options")
            if len(opts) > 4:
                err("fcm: options حداکثر چهار عنصر دارد")
            vals = [exponent, max_iter, min_improve, verbose]
            for i, v in enumerate(opts):
                if not np.isnan(v):
                    vals[i] = v
            exponent, max_iter, min_improve, verbose = vals
        centers, U, obj = fcm_core(
            it, a[0], nc, exponent, max_iter, min_improve,
            bool(verbose))
        return multi_out(it, [centers, U, obj])

    # ---------- subclust ----------
    def subclust_core(data, radii, bounds, squash, accept, reject,
                      name="subclust"):
        data = num_mat(data, name, "data")
        if not np.all(np.isfinite(data)):
            err(f"{name}: data متناهی باشد")
        ndim = data.shape[1]
        radii = np.asarray(radii, dtype=float).ravel()
        if len(radii) == 1:
            radii = np.repeat(radii, ndim)
        if len(radii) != ndim or np.any(radii <= 0) \
                or np.any(radii > 1):
            err(f"{name}: radii برداری از (0,1] به درازای بعد "
                "داده باشد")
        if bounds is None:
            lo = np.min(data, axis=0)
            hi = np.max(data, axis=0)
        else:
            b = num_mat(bounds, name, "DataScale")
            if b.shape != (2, ndim) or np.any(b[1] <= b[0]):
                err(f"{name}: DataScale ماتریس 2xN با سطر دوم "
                    "بزرگ‌تر از سطر نخست باشد")
            lo, hi = b[0], b[1]
        span = hi - lo
        span_safe = np.where(span > 0, span, 1.0)
        z = (data - lo) / span_safe
        if squash <= 0 or not np.isfinite(squash):
            err(f"{name}: SquashFactor مثبت باشد")
        if not 0.0 <= reject < accept <= 1.0:
            err(f"{name}: 0<=RejectRatio<AcceptRatio<=1 باشد")
        # Chiu (1994) potentials in radii-normalised space
        scaled = z / radii
        d2 = np.sum((scaled[:, None, :] - scaled[None, :, :]) ** 2,
                    axis=2)
        potential = np.sum(np.exp(-4.0 * d2), axis=1)
        centers_idx = []
        first_potential = None
        squash_scaled = z / (squash * radii)
        while True:
            k = int(np.argmax(potential))
            pk = potential[k]
            if first_potential is None:
                first_potential = pk
                accept_it = True
            elif pk > accept * first_potential:
                accept_it = True
            elif pk < reject * first_potential:
                break
            else:
                dmin = min(float(np.sqrt(np.sum(
                    ((z[k] - z[c]) / radii) ** 2)))
                    for c in centers_idx)
                accept_it = (dmin + pk / first_potential >= 1.0)
                if not accept_it:
                    potential[k] = 0.0
                    if np.max(potential) < reject * first_potential:
                        break
                    continue
            if accept_it:
                centers_idx.append(k)
                d2c = np.sum((squash_scaled
                              - squash_scaled[k]) ** 2, axis=1)
                potential = potential - pk * np.exp(-4.0 * d2c)
                potential[k] = 0.0
                if np.max(potential) < reject * first_potential:
                    break
        centers = data[centers_idx]
        sigma = radii * span / math.sqrt(8.0)
        return centers, sigma.reshape(1, -1)

    def subclust413(it, a):
        if len(a) < 2:
            err("subclust: subclust(data,clusterInfluenceRange"
                "[,Name,Value]) می‌خواهد")
        radii = num_vec(a[1], "subclust", "clusterInfluenceRange")
        bounds = None
        options = [1.25, 0.5, 0.15, 0.0]
        rest = list(a[2:])
        # legacy positional xBounds / options
        if rest and text_of(rest[0]) is None:
            if isinstance(rest[0], np.ndarray) \
                    and rest[0].size:
                bounds = rest[0]
            rest = rest[1:]
            if rest and text_of(rest[0]) is None:
                opts = num_vec(rest[0], "subclust", "options")
                for i, v in enumerate(opts[:4]):
                    if not np.isnan(v):
                        options[i] = v
                rest = rest[1:]
        for key, value in pairs(rest, "subclust"):
            lk = key.lower()
            if lk in ("datascale", "xbounds"):
                if text_of(value) is not None:
                    if text_of(value).strip().lower() != "auto":
                        err("subclust: DataScale 'auto' یا ماتریس "
                            "2xN باشد")
                    bounds = None
                else:
                    bounds = value
            elif lk == "options":
                opts = num_vec(value, "subclust", "Options")
                if len(opts) > 4:
                    err("subclust: Options حداکثر چهار عنصر دارد")
                for i, v in enumerate(opts):
                    if not np.isnan(v):
                        options[i] = v
            elif lk == "squashfactor":
                options[0] = scalar_num(value, "subclust", key)
            elif lk == "acceptratio":
                options[1] = scalar_num(value, "subclust", key)
            elif lk == "rejectratio":
                options[2] = scalar_num(value, "subclust", key)
            elif lk == "verbose":
                options[3] = scalar_num(value, "subclust", key)
            else:
                err(f"subclust: گزینهٔ '{key}' شناخته نیست")
        centers, sigma = subclust_core(
            a[0], radii, bounds, options[0], options[1],
            options[2])
        if options[3]:
            it.output.append(
                f"subclust: {centers.shape[0]} cluster(s) found")
        return multi_out(it, [centers, sigma])

    # ---------- options objects ----------
    GENFIS_DEFAULTS = {
        "GridPartition": {
            "NumMembershipFunctions": np.array([[2.0]]),
            "InputMembershipFunctionType": "gbellmf",
            "OutputMembershipFunctionType": "linear"},
        "SubtractiveClustering": {
            "ClusterInfluenceRange": np.array([[0.5]]),
            "DataScale": "auto",
            "SquashFactor": np.array([[1.25]]),
            "AcceptRatio": np.array([[0.5]]),
            "RejectRatio": np.array([[0.15]]),
            "Verbose": np.array([[0.0]]),
            "CustomClusterCenters": np.empty((0, 0))},
        "FCMClustering": {
            "FISType": "sugeno",
            "NumClusters": "auto",
            "Exponent": np.array([[2.0]]),
            "MaxNumIteration": np.array([[100.0]]),
            "MinImprovement": np.array([[1e-5]]),
            "Verbose": np.array([[1.0]])}}

    def options_struct(fields_values):
        fields = list(fields_values)
        return StructArray(fields, [[dict(fields_values)]])

    def genfis_options413(it, a):
        if not a:
            err("genfisOptions: genfisOptions(clusteringType) "
                "می‌خواهد")
        ctype = text_of(a[0])
        canon = next((k for k in GENFIS_DEFAULTS
                      if ctype is not None
                      and k.lower() == ctype.strip().lower()), None)
        if canon is None:
            err("genfisOptions: clusteringType یکی از "
                "GridPartition و SubtractiveClustering و "
                "FCMClustering باشد")
        values = {"ClusteringType": canon}
        for k, v in GENFIS_DEFAULTS[canon].items():
            values[k] = v.copy() if isinstance(v, np.ndarray) else v
        for key, value in pairs(a[1:], "genfisOptions"):
            match = next((k for k in values
                          if k.lower() == key.lower()
                          and k != "ClusteringType"), None)
            if match is None:
                err(f"genfisOptions: گزینهٔ '{key}' برای "
                    f"{canon} شناخته نیست")
            values[match] = value
        return options_struct(values)

    ANFIS_DEFAULTS = {
        "InitialFIS": np.empty((0, 0)),
        "EpochNumber": np.array([[10.0]]),
        "ErrorGoal": np.array([[0.0]]),
        "InitialStepSize": np.array([[0.01]]),
        "StepSizeDecreaseRate": np.array([[0.9]]),
        "StepSizeIncreaseRate": np.array([[1.1]]),
        "OptimizationMethod": np.array([[1.0]]),
        "ValidationData": np.empty((0, 0)),
        "DisplayANFISInformation": np.array([[1.0]]),
        "DisplayErrorValues": np.array([[1.0]]),
        "DisplayStepSize": np.array([[1.0]]),
        "DisplayFinalResults": np.array([[1.0]])}

    def anfis_options413(it, a):
        values = {}
        for k, v in ANFIS_DEFAULTS.items():
            values[k] = v.copy() if isinstance(v, np.ndarray) else v
        for key, value in pairs(a, "anfisOptions"):
            match = next((k for k in values
                          if k.lower() == key.lower()), None)
            if match is None:
                err(f"anfisOptions: گزینهٔ '{key}' شناخته نیست")
            values[match] = value
        return options_struct(values)

    def opt_value(opts, key, default=None):
        if isinstance(opts, StructArray) and opts.size == 1 \
                and key in opts.fields:
            return fis_dict(opts)[key]
        return default

    def opt_num(opts, key, default, name):
        v = opt_value(opts, key, None)
        if v is None:
            return default
        return scalar_num(v, name, key)

    # ---------- genfis ----------
    def data_range(col):
        lo, hi = float(np.min(col)), float(np.max(col))
        if hi <= lo:
            lo, hi = lo - 0.5, hi + 0.5
        return lo, hi

    def sugeno_d():
        return {"Name": "fis", "Type": "sugeno",
                "AndMethod": "prod", "OrMethod": "probor",
                "ImpMethod": "prod", "AggMethod": "sum",
                "DefuzzificationMethod": "wtaver"}

    def mamdani_d():
        return {"Name": "fis", "Type": "mamdani",
                "AndMethod": "min", "OrMethod": "max",
                "ImpMethod": "min", "AggMethod": "max",
                "DefuzzificationMethod": "centroid"}

    def firing_matrix(fis_inputs, rules_ant, X):
        """Normalised product firing strengths (rules x points
        transposed): returns (n_points, n_rules)."""
        degs = []
        for i, v in enumerate(fis_inputs):
            degs.append(np.column_stack([
                mf_eval(m["Type"], X[:, i],
                        m["Parameters"].ravel())
                for m in struct_list(v["MembershipFunctions"])]))
        W = np.ones((X.shape[0], len(rules_ant)))
        for r, ant in enumerate(rules_ant):
            for i, av in enumerate(ant):
                if av == 0:
                    continue
                mu = degs[i][:, abs(int(av)) - 1]
                W[:, r] *= (1 - mu) if av < 0 else mu
        s = np.sum(W, axis=1, keepdims=True)
        return np.where(s > 0, W / np.where(s > 0, s, 1.0), 0.0)

    def lse_consequents(inputs, rules_ant, X, Y, out_type):
        """Least-squares Sugeno consequents (genfis2/anfis
        forward pass).  Y: (n, n_out).  Returns list per rule of
        list per output of parameter arrays."""
        W = firing_matrix(inputs, rules_ant, X)
        ni = X.shape[1]
        blocks = []
        for r in range(len(rules_ant)):
            if out_type == "linear":
                blocks.append(W[:, [r]] * np.hstack(
                    [X, np.ones((X.shape[0], 1))]))
            else:
                blocks.append(W[:, [r]])
        A = np.hstack(blocks) if blocks else np.zeros((len(X), 0))
        coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
        width = ni + 1 if out_type == "linear" else 1
        out = []
        for r in range(len(rules_ant)):
            out.append([coef[r * width:(r + 1) * width, j].copy()
                        for j in range(Y.shape[1])])
        return out

    def genfis_grid(X, Y, opts):
        ni = X.shape[1]
        nmf_raw = opt_value(opts, "NumMembershipFunctions",
                            np.array([[2.0]]))
        nmf = num_vec(nmf_raw, "genfis", "NumMembershipFunctions")
        if len(nmf) == 1:
            nmf = np.repeat(nmf, ni)
        if len(nmf) != ni or np.any(nmf != np.floor(nmf)) \
                or np.any(nmf < 2):
            err("genfis: NumMembershipFunctions صحیح بزرگ‌تر از "
                "1 برای هر ورودی باشد")
        nmf = [int(v) for v in nmf]
        types_raw = opt_value(opts, "InputMembershipFunctionType",
                              "gbellmf")
        types = text_items(types_raw)
        if types is None:
            err("genfis: InputMembershipFunctionType رشته باشد")
        types = [t.strip().lower() for t in types]
        if len(types) == 1:
            types = types * ni
        if len(types) != ni or any(t not in MF_NPARAM
                                   or t in ("constant",)
                                   for t in types):
            err("genfis: InputMembershipFunctionType برای هر "
                "ورودی یک نوع MF معتبر باشد")
        out_type = text_of(opt_value(
            opts, "OutputMembershipFunctionType", "linear"))
        if out_type is None or out_type.strip().lower() not in (
                "linear", "constant"):
            err("genfis: OutputMembershipFunctionType 'linear' "
                "یا 'constant' باشد")
        out_type = out_type.strip().lower()
        inputs = []
        for i in range(ni):
            lo, hi = data_range(X[:, i])
            specs = [(f"mf{j + 1}", types[i], p)
                     for j, p in enumerate(uniform_params(
                         types[i], lo, hi, nmf[i]))]
            inputs.append(make_var(f"input{i + 1}", lo, hi, specs))
        combos = list(itertools.product(
            *[range(1, n + 1) for n in nmf]))
        y = Y[:, [0]]
        lo, hi = data_range(y[:, 0])
        width = ni + 1 if out_type == "linear" else 1
        out_specs = [(f"mf{j + 1}", out_type, np.zeros(width))
                     for j in range(len(combos))]
        outputs = [make_var("output1", lo, hi, out_specs)]
        rules = [make_rule(list(combo), [j + 1])
                 for j, combo in enumerate(combos)]
        return assemble_fis(sugeno_d(), inputs, outputs, rules)

    def genfis_cluster(it, X, Y, opts, method):
        ni, no = X.shape[1], Y.shape[1]
        data = np.hstack([X, Y])
        if method == "SubtractiveClustering":
            radii = num_vec(opt_value(
                opts, "ClusterInfluenceRange", np.array([[0.5]])),
                "genfis", "ClusterInfluenceRange")
            bounds = opt_value(opts, "DataScale", "auto")
            if text_of(bounds) is not None:
                bounds = None
            custom = opt_value(opts, "CustomClusterCenters",
                               np.empty((0, 0)))
            if isinstance(custom, np.ndarray) and custom.size:
                centers = num_mat(custom, "genfis",
                                  "CustomClusterCenters")
                if centers.shape[1] != ni + no:
                    err("genfis: CustomClusterCenters ستون به شمار "
                        "ورودی+خروجی می‌خواهد")
                _, sigma = subclust_core(
                    data, radii, bounds, 1.25, 0.5, 0.15,
                    "genfis")
            else:
                centers, sigma = subclust_core(
                    data, radii, bounds,
                    opt_num(opts, "SquashFactor", 1.25, "genfis"),
                    opt_num(opts, "AcceptRatio", 0.5, "genfis"),
                    opt_num(opts, "RejectRatio", 0.15, "genfis"),
                    "genfis")
            sigma = sigma.ravel()
            fis_type = "sugeno"
            sigmas = np.tile(sigma, (centers.shape[0], 1))
        else:
            fis_type = text_of(opt_value(opts, "FISType", "sugeno"))
            if fis_type is None or fis_type.strip().lower() not in (
                    "sugeno", "mamdani"):
                err("genfis: FISType 'sugeno' یا 'mamdani' باشد")
            fis_type = fis_type.strip().lower()
            nc_raw = opt_value(opts, "NumClusters", "auto")
            if text_of(nc_raw) is not None:
                if text_of(nc_raw).strip().lower() != "auto":
                    err("genfis: NumClusters 'auto' یا صحیح "
                        "بزرگ‌تر از 1 باشد")
                auto_centers, _ = subclust_core(
                    data, np.array([0.5]), None, 1.25, 0.5, 0.15,
                    "genfis")
                nc = max(2, auto_centers.shape[0])
            else:
                nc = scalar_num(nc_raw, "genfis", "NumClusters")
                if nc != int(nc) or nc < 2:
                    err("genfis: NumClusters صحیح بزرگ‌تر از 1 "
                        "باشد")
                nc = int(nc)
            exponent = opt_num(opts, "Exponent", 2.0, "genfis")
            centers, U, _ = fcm_core(
                it, data, nc, exponent,
                opt_num(opts, "MaxNumIteration", 100, "genfis"),
                opt_num(opts, "MinImprovement", 1e-5, "genfis"),
                bool(opt_num(opts, "Verbose", 1, "genfis")),
                "genfis")
            # MF width: fuzzy weighted std per cluster/dimension
            um = U ** exponent
            sigmas = np.zeros_like(centers)
            for c in range(centers.shape[0]):
                var = np.sum(um[c][:, None]
                             * (data - centers[c]) ** 2, axis=0) \
                    / max(np.sum(um[c]), 1e-300)
                sigmas[c] = np.sqrt(var)
            span = np.max(data, axis=0) - np.min(data, axis=0)
            floor = np.where(span > 0, span, 1.0) * 1e-3
            sigmas = np.maximum(sigmas, floor)
        nc = centers.shape[0]
        inputs = []
        for i in range(ni):
            lo, hi = data_range(X[:, i])
            specs = [(f"in{i + 1}cluster{c + 1}", "gaussmf",
                      np.array([sigmas[c, i], centers[c, i]]))
                     for c in range(nc)]
            inputs.append(make_var(f"input{i + 1}", lo, hi, specs))
        ants = [[c + 1] * ni for c in range(nc)]
        outputs = []
        if fis_type == "sugeno":
            cons = lse_consequents(inputs, ants, X, Y, "linear")
            for j in range(no):
                lo, hi = data_range(Y[:, j])
                specs = [(f"out{j + 1}cluster{c + 1}", "linear",
                          cons[c][j]) for c in range(nc)]
                outputs.append(make_var(f"output{j + 1}", lo, hi,
                                        specs))
            d = sugeno_d()
        else:
            for j in range(no):
                lo, hi = data_range(Y[:, j])
                specs = [(f"out{j + 1}cluster{c + 1}", "gaussmf",
                          np.array([sigmas[c, ni + j],
                                    centers[c, ni + j]]))
                         for c in range(nc)]
                outputs.append(make_var(f"output{j + 1}", lo, hi,
                                        specs))
            d = mamdani_d()
        rules = [make_rule(ants[c], [c + 1] * no)
                 for c in range(nc)]
        return assemble_fis(d, inputs, outputs, rules)

    def genfis413(it, a):
        if len(a) not in (2, 3):
            err("genfis: genfis(inputData,outputData[,options]) "
                "می‌خواهد")
        X = num_mat(a[0], "genfis", "inputData")
        Y = num_mat(a[1], "genfis", "outputData")
        if X.shape[0] != Y.shape[0]:
            err("genfis: inputData و outputData شمار سطر برابر "
                "می‌خواهند")
        if not (np.all(np.isfinite(X)) and np.all(np.isfinite(Y))):
            err("genfis: داده‌ها متناهی باشند")
        opts = a[2] if len(a) == 3 else None
        if opts is not None and options_class(opts) is None:
            err("genfis: options از genfisOptions باشد")
        method = opt_value(opts, "ClusteringType", "GridPartition")
        if method == "GridPartition":
            return genfis_grid(X, Y, opts)
        return genfis_cluster(it, X, Y, opts, method)

    # ---------- anfis ----------
    def anfis413(it, a):
        if not a:
            err("anfis: anfis(trainingData[,options]) می‌خواهد")
        data = num_mat(a[0], "anfis", "trainingData")
        if data.shape[1] < 2 or not np.all(np.isfinite(data)):
            err("anfis: trainingData ماتریس متناهی با دست‌کم دو "
                "ستون باشد (ورودی‌ها و خروجی)")
        opts = None
        legacy = {}
        if len(a) >= 2:
            if options_class(a[1]) == "anfisOptions":
                if len(a) > 2:
                    err("anfis: anfis(trainingData,options) "
                        "می‌خواهد")
                opts = a[1]
            else:
                # legacy: anfis(trnData,inFis,epoch_n,dispOpt,
                #               chkData,optMethod)
                if len(a) > 6:
                    err("anfis: حداکثر شش ورودی می‌خواهد")
                legacy["InitialFIS"] = a[1]
                if len(a) >= 3 and isinstance(a[2], np.ndarray) \
                        and a[2].size:
                    legacy["EpochNumber"] = a[2]
                if len(a) >= 4 and isinstance(a[3], np.ndarray) \
                        and a[3].size:
                    disp = num_vec(a[3], "anfis", "dispOpt")
                    for i, key in enumerate((
                            "DisplayANFISInformation",
                            "DisplayErrorValues",
                            "DisplayStepSize",
                            "DisplayFinalResults")):
                        if i < len(disp):
                            legacy[key] = np.array([[disp[i]]])
                if len(a) >= 5 and isinstance(a[4], np.ndarray) \
                        and a[4].size:
                    legacy["ValidationData"] = a[4]
                if len(a) >= 6 and isinstance(a[5], np.ndarray) \
                        and a[5].size:
                    legacy["OptimizationMethod"] = a[5]

        def get(key, default):
            if key in legacy:
                return legacy[key]
            v = opt_value(opts, key, None)
            return default if v is None else v

        def get_num(key, default):
            return scalar_num(get(key, np.array([[default]])),
                              "anfis", key)

        epochs = get_num("EpochNumber", 10)
        if epochs != int(epochs) or epochs < 1:
            err("anfis: EpochNumber صحیح مثبت باشد")
        epochs = int(epochs)
        error_goal = get_num("ErrorGoal", 0.0)
        step = get_num("InitialStepSize", 0.01)
        step_dec = get_num("StepSizeDecreaseRate", 0.9)
        step_inc = get_num("StepSizeIncreaseRate", 1.1)
        opt_method = get_num("OptimizationMethod", 1)
        if step <= 0 or not 0 < step_dec < 1 or step_inc <= 1:
            err("anfis: InitialStepSize مثبت، "
                "StepSizeDecreaseRate در (0,1) و "
                "StepSizeIncreaseRate بزرگ‌تر از 1 باشد")
        if opt_method not in (0, 1):
            err("anfis: OptimizationMethod 0 (backpropagation) "
                "یا 1 (hybrid) باشد")
        X, y = data[:, :-1], data[:, -1]
        ni = X.shape[1]
        initial = get("InitialFIS", np.empty((0, 0)))
        if is_fis(initial):
            fis = initial
        elif isinstance(initial, np.ndarray) and initial.size:
            k = scalar_num(initial, "anfis", "InitialFIS")
            if k != int(k) or k < 2:
                err("anfis: InitialFIS عددی شمار MF هر ورودی "
                    "(صحیح بزرگ‌تر از 1) باشد")
            gopts = options_struct({
                "ClusteringType": "GridPartition",
                "NumMembershipFunctions": np.array([[float(k)]]),
                "InputMembershipFunctionType": "gbellmf",
                "OutputMembershipFunctionType": "linear"})
            fis = genfis_grid(X, y.reshape(-1, 1), gopts)
        else:
            fis = genfis_grid(X, y.reshape(-1, 1), None)
        d = fis_dict(fis)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        if d["Type"] != "sugeno" or len(outputs) != 1:
            err("anfis: FIS آغازین سوگنو با یک خروجی باشد")
        if len(inputs) != ni:
            err("anfis: شمار ورودی FIS با ستون‌های داده نمی‌خواند")
        if d["DefuzzificationMethod"] != "wtaver":
            err("anfis: DefuzzificationMethod باید wtaver باشد")
        if d["AndMethod"] != "prod":
            err("anfis: AndMethod باید prod باشد")
        out_mfs = struct_list(outputs[0]["MembershipFunctions"])
        out_types = {m["Type"] for m in out_mfs}
        if len(out_types) != 1 or not out_types <= {
                "linear", "constant"}:
            err("anfis: همهٔ MF خروجی linear یا همه constant "
                "باشند")
        out_type = out_types.pop()
        if len(out_mfs) != len(rules):
            err("anfis: شمار MF خروجی با شمار قاعده‌ها برابر "
                "باشد (قاعدهٔ مشترک نیست)")
        ants = [list(r["Antecedent"].ravel()) for r in rules]
        cons_idx = [int(r["Consequent"].ravel()[0]) - 1
                    for r in rules]
        if sorted(cons_idx) != list(range(len(rules))):
            err("anfis: هر قاعده پیامد جداگانه می‌خواهد")
        if any(r["Weight"].ravel()[0] != 1 for r in rules):
            err("anfis: وزن همهٔ قاعده‌ها 1 باشد")
        # premise parameter vector
        premise = []
        for i, v in enumerate(inputs):
            for j, m in enumerate(struct_list(
                    v["MembershipFunctions"])):
                for k in range(len(m["Parameters"].ravel())):
                    premise.append((i, j, k))
        theta0 = np.array([
            struct_list(inputs[i]["MembershipFunctions"])[j]
            ["Parameters"].ravel()[k] for i, j, k in premise],
            dtype=float)
        width = ni + 1 if out_type == "linear" else 1
        coef0 = np.array([
            out_mfs[cons_idx[r]]["Parameters"].ravel()
            for r in range(len(rules))], dtype=float)

        def build_inputs(theta):
            built = []
            pos = 0
            for i, v in enumerate(inputs):
                specs = []
                for m in struct_list(v["MembershipFunctions"]):
                    p = theta[pos:pos + len(
                        m["Parameters"].ravel())]
                    pos += len(p)
                    specs.append((m["Name"], m["Type"], p.copy()))
                built.append(make_var(v["Name"],
                                      *v["Range"].ravel(), specs))
            return built

        def predict(theta, coef, Xq):
            W = firing_matrix(build_inputs(theta), ants, Xq)
            if out_type == "linear":
                Z = Xq @ coef[:, :-1].T + coef[:, -1]
            else:
                Z = np.tile(coef[:, 0], (Xq.shape[0], 1))
            return np.sum(W * Z, axis=1)

        def solve_coef(theta):
            cons = lse_consequents(build_inputs(theta), ants, X,
                                   y.reshape(-1, 1), out_type)
            return np.array([cons[r][0]
                             for r in range(len(rules))])

        def project(theta):
            theta = theta.copy()
            pos = 0
            for i, v in enumerate(inputs):
                for m in struct_list(v["MembershipFunctions"]):
                    n = len(m["Parameters"].ravel())
                    p = theta[pos:pos + n]
                    if m["Type"] in ("trimf", "trapmf", "pimf",
                                     "smf", "zmf", "linsmf",
                                     "linzmf"):
                        p = np.sort(p)
                        if p[-1] <= p[0]:
                            p[-1] = p[0] + 1e-6
                    elif m["Type"] == "gaussmf":
                        p[0] = max(abs(p[0]), 1e-8)
                    elif m["Type"] == "gauss2mf":
                        p[0] = max(abs(p[0]), 1e-8)
                        p[2] = max(abs(p[2]), 1e-8)
                    elif m["Type"] == "gbellmf":
                        p[0] = max(abs(p[0]), 1e-8)
                        p[1] = max(p[1], 0.01)
                    theta[pos:pos + n] = p
                    pos += n
            return theta

        val_raw = get("ValidationData", np.empty((0, 0)))
        val = None
        if isinstance(val_raw, np.ndarray) and val_raw.size:
            val = num_mat(val_raw, "anfis", "ValidationData")
            if val.shape[1] != ni + 1:
                err("anfis: ValidationData ستون به شمار "
                    "ورودی+1 می‌خواهد")
        disp_info = get_num("DisplayANFISInformation", 1)
        disp_err = get_num("DisplayErrorValues", 1)
        disp_step = get_num("DisplayStepSize", 1)
        disp_final = get_num("DisplayFinalResults", 1)
        if disp_info:
            n_linear = len(rules) * width
            it.output.append(
                "ANFIS info:\n"
                f"\tNumber of linear parameters: {n_linear}\n"
                f"\tNumber of nonlinear parameters: "
                f"{len(theta0)}\n"
                f"\tTotal number of parameters: "
                f"{n_linear + len(theta0)}\n"
                f"\tNumber of training data pairs: {len(X)}\n"
                f"\tNumber of checking data pairs: "
                f"{0 if val is None else len(val)}\n"
                f"\tNumber of fuzzy rules: {len(rules)}\n"
                "Start training ANFIS ...")
        theta = theta0.copy()
        coef = coef0.copy()
        train_err, step_sizes, chk_err = [], [], []
        best = None       # (err, theta, coef)
        best_chk = None
        decrease_run = 0
        up_down = 0
        for epoch in range(1, epochs + 1):
            if opt_method == 1:
                coef = solve_coef(theta)
            pred = predict(theta, coef, X)
            rmse = float(np.sqrt(np.mean((pred - y) ** 2)))
            train_err.append(rmse)
            step_sizes.append(step)
            if best is None or rmse < best[0]:
                best = (rmse, theta.copy(), coef.copy())
            if val is not None:
                vpred = predict(theta, coef, val[:, :-1])
                vrmse = float(np.sqrt(np.mean(
                    (vpred - val[:, -1]) ** 2)))
                chk_err.append(vrmse)
                if best_chk is None or vrmse < best_chk[0]:
                    best_chk = (vrmse, theta.copy(), coef.copy())
            if disp_err:
                it.output.append(f"{epoch} \t {rmse:.6g}")
            if rmse <= error_goal or epoch == epochs:
                break
            # gradient of 0.5*mean squared error (finite
            # differences; hybrid refits consequents per probe)
            def loss(th, cf):
                if opt_method == 1:
                    cf = solve_coef(th)
                r = predict(th, cf, X) - y
                return 0.5 * float(np.mean(r ** 2)), cf
            grad = np.zeros(len(theta))
            for t in range(len(theta)):
                h = 1e-6 * max(1.0, abs(theta[t]))
                th = theta.copy()
                th[t] += h
                lp, _ = loss(project(th), coef)
                th[t] -= 2 * h
                lm, _ = loss(project(th), coef)
                grad[t] = (lp - lm) / (2 * h)
            if opt_method == 0:
                cgrad = np.zeros_like(coef)
                for r in range(coef.shape[0]):
                    for k in range(coef.shape[1]):
                        h = 1e-6 * max(1.0, abs(coef[r, k]))
                        cf = coef.copy()
                        cf[r, k] += h
                        lp, _ = loss(theta, cf)
                        cf[r, k] -= 2 * h
                        lm, _ = loss(theta, cf)
                        cgrad[r, k] = (lp - lm) / (2 * h)
                norm = float(np.sqrt(np.sum(grad ** 2)
                                     + np.sum(cgrad ** 2)))
                if norm > 0:
                    theta = project(theta - step * grad / norm)
                    coef = coef - step * cgrad / norm
            else:
                norm = float(np.sqrt(np.sum(grad ** 2)))
                if norm > 0:
                    theta = project(theta - step * grad / norm)
            # documented step-size adaptation
            if len(train_err) >= 2:
                if train_err[-1] < train_err[-2]:
                    decrease_run += 1
                else:
                    if decrease_run == 1:
                        up_down += 1
                    decrease_run = 0
                if decrease_run >= 4:
                    step *= step_inc
                    decrease_run = 0
                    if disp_step:
                        it.output.append(
                            f"Step size increases to {step:.6f} "
                            f"after epoch {epoch}.")
                elif up_down >= 2:
                    step *= step_dec
                    up_down = 0
                    if disp_step:
                        it.output.append(
                            f"Step size decreases to {step:.6f} "
                            f"after epoch {epoch}.")
        if disp_final:
            it.output.append(
                f"ANFIS training completed at epoch "
                f"{len(train_err)}.\n"
                f"Minimal training RMSE = {best[0]:.6g}")

        def build_fis(theta_b, coef_b):
            built_inputs = build_inputs(theta_b)
            specs = [None] * len(rules)
            for r in range(len(rules)):
                specs[cons_idx[r]] = (
                    out_mfs[cons_idx[r]]["Name"], out_type,
                    coef_b[r].copy())
            built_outputs = [make_var(
                outputs[0]["Name"], *outputs[0]["Range"].ravel(),
                specs)]
            d2 = {k: d[k] for k in d if k not in
                  ("Inputs", "Outputs", "Rules")}
            return assemble_fis(d2, built_inputs, built_outputs,
                                rules)

        outs = [build_fis(best[1], best[2]),
                np.array(train_err).reshape(-1, 1),
                np.array(step_sizes).reshape(-1, 1)]
        if val is not None:
            outs.append(build_fis(best_chk[1], best_chk[2]))
            outs.append(np.array(chk_err).reshape(-1, 1))
        elif it._nout_stack[-1] > 3:
            err("anfis: chkFIS/chkError فقط با ValidationData "
                "برمی‌گردد")
        return multi_out(it, outs)

    # ---------- writefis / readfis ----------
    def fmt_num(v):
        return repr(float(v))

    def fis_filename(path, name):
        if not path.strip():
            err(f"{name}: نام فایل ناتهی باشد")
        base = os.path.basename(path)
        if "." not in base:
            path = path + ".fis"
        return path

    def writefis413(it, a):
        if not a or not is_fis(a[0]):
            err("writefis: writefis(fis,filename) می‌خواهد")
        if len(a) < 2:
            err("writefis: نام فایل می‌خواهد (گفت‌وگوی گرافیکی "
                "در تراز نیست)")
        if len(a) > 2:
            err("writefis: صورت 'dialog' در تراز نیست")
        fname = text_of(a[1])
        if fname is None:
            err("writefis: filename رشته باشد")
        path = fis_filename(fname, "writefis")
        f = a[0]
        d = fis_dict(f)
        inputs = struct_list(d["Inputs"])
        outputs = struct_list(d["Outputs"])
        rules = struct_list(d["Rules"])
        type2 = is_type2(f)

        def quoted(s):
            return "'" + str(s).replace("'", "''") + "'"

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
                 f"{quoted(d['DefuzzificationMethod'])}"]
        if type2:
            lines.append("TypeReductionMethod="
                         + quoted(d["TypeReductionMethod"]))
        for kind, vars_ in (("Input", inputs),
                            ("Output", outputs)):
            for i, v in enumerate(vars_):
                mfs = struct_list(v["MembershipFunctions"])
                lo, hi = v["Range"].ravel()
                lines += ["", f"[{kind}{i + 1}]",
                          f"Name={quoted(v['Name'])}",
                          f"Range=[{fmt_num(lo)} {fmt_num(hi)}]",
                          f"NumMFs={len(mfs)}"]
                for j, m in enumerate(mfs):
                    params = " ".join(
                        fmt_num(x)
                        for x in m["Parameters"].ravel())
                    line = (f"MF{j + 1}={quoted(m['Name'])}:"
                            f"{quoted(m['Type'])},[{params}]")
                    if type2:
                        scale = float(np.asarray(m.get(
                            "LowerScale",
                            [[LOWER_SCALE0]])).ravel()[0])
                        lag = float(np.asarray(m.get(
                            "LowerLag", [[LOWER_LAG0]])).ravel()[0])
                        line += (f",[{fmt_num(scale)} "
                                 f"{fmt_num(lag)}]")
                    lines.append(line)
        lines += ["", "[Rules]"]
        for r in rules:
            ant = " ".join(str(int(x))
                           for x in r["Antecedent"].ravel())
            con = " ".join(str(int(x))
                           for x in r["Consequent"].ravel())
            lines.append(
                f"{ant}, {con} "
                f"({fmt_num(r['Weight'].ravel()[0])}) : "
                f"{int(r['Connection'].ravel()[0])}")
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError as exc:
            err(f"writefis: نوشتن '{path}' نشد: {exc}")
        return None

    def parse_quoted(s, name):
        s = s.strip()
        if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
            return s[1:-1].replace("''", "'")
        err(f"{name}: مقدار رشته‌ای در فایل .fis خوانا نیست: {s}")

    def parse_num_list(s, name):
        s = s.strip()
        if not (s.startswith("[") and s.endswith("]")):
            err(f"{name}: بردار عددی در فایل .fis خوانا نیست: {s}")
        body = s[1:-1].strip()
        if not body:
            return np.empty(0)
        try:
            return np.array([float(x) for x in
                             re.split(r"[\s,]+", body) if x])
        except ValueError:
            err(f"{name}: عدد در فایل .fis خوانا نیست: {s}")

    def readfis413(it, a):
        if not a:
            err("readfis: readfis(filename) می‌خواهد (گفت‌وگوی "
                "گرافیکی در تراز نیست)")
        fname = text_of(a[0])
        if fname is None:
            err("readfis: filename رشته باشد")
        want_type2 = None
        for key, value in pairs(a[1:], "readfis"):
            if key.lower() == "fuzzysettype":
                v = text_of(value)
                if v is None or v.strip().lower() not in (
                        "type1", "type2"):
                    err("readfis: FuzzySetType 'type1' یا "
                        "'type2' باشد")
                want_type2 = v.strip().lower() == "type2"
            else:
                err(f"readfis: گزینهٔ '{key}' شناخته نیست")
        path = fis_filename(fname, "readfis")
        if not os.path.isfile(path) and os.path.isfile(fname):
            path = fname
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            err(f"readfis: فایل '{path}' یافت نشد")
        sections = {}
        current = None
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
        if "System" not in sections:
            err("readfis: بخش [System] در فایل نیست")

        def section_map(sec):
            out = {}
            for line in sections.get(sec, []):
                if "=" in line:
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip()
            return out

        sysmap = section_map("System")
        for key in ("Name", "Type", "NumInputs", "NumOutputs",
                    "NumRules"):
            if key not in sysmap:
                err(f"readfis: {key} در بخش [System] نیست")
        fis_type = parse_quoted(sysmap["Type"], "readfis").lower()
        if fis_type not in ("mamdani", "sugeno"):
            err(f"readfis: Type '{fis_type}' شناخته نیست")
        type2 = "TypeReductionMethod" in sysmap
        if want_type2 is not None and want_type2 != type2:
            err("readfis: FuzzySetType با محتوای فایل نمی‌خواند")
        d = mamdani_d() if fis_type == "mamdani" else sugeno_d()
        d["Name"] = parse_quoted(sysmap["Name"], "readfis")
        for file_key, field in (("AndMethod", "AndMethod"),
                                ("OrMethod", "OrMethod"),
                                ("ImpMethod", "ImpMethod"),
                                ("AggMethod", "AggMethod"),
                                ("DefuzzMethod",
                                 "DefuzzificationMethod")):
            if file_key in sysmap:
                set_method(d, field,
                           parse_quoted(sysmap[file_key],
                                        "readfis"), "readfis")
        if type2:
            if fis_type != "mamdani":
                err("readfis: FIS نوع دوم سوگنو ساخته نشده است")
            d["TypeReductionMethod"] = parse_quoted(
                sysmap["TypeReductionMethod"], "readfis").lower()
        try:
            num_in = int(sysmap["NumInputs"])
            num_out = int(sysmap["NumOutputs"])
            num_rules = int(sysmap["NumRules"])
        except ValueError:
            err("readfis: NumInputs/NumOutputs/NumRules صحیح "
                "باشند")

        def read_vars(kind, count):
            vars_ = []
            for i in range(count):
                sec = f"{kind}{i + 1}"
                if sec not in sections:
                    err(f"readfis: بخش [{sec}] در فایل نیست")
                vmap = section_map(sec)
                for key in ("Name", "Range", "NumMFs"):
                    if key not in vmap:
                        err(f"readfis: {key} در بخش [{sec}] نیست")
                rng = parse_num_list(vmap["Range"], "readfis")
                if len(rng) != 2 or not rng[0] < rng[1]:
                    err(f"readfis: Range بخش [{sec}] [min max] "
                        "با min<max باشد")
                specs = []
                lowers = []
                for j in range(int(vmap["NumMFs"])):
                    key = f"MF{j + 1}"
                    if key not in vmap:
                        err(f"readfis: {key} در بخش [{sec}] نیست")
                    m = re.match(
                        r"^'((?:[^']|'')*)'\s*:\s*"
                        r"'((?:[^']|'')*)'\s*,\s*(\[[^\]]*\])"
                        r"(?:\s*,\s*(\[[^\]]*\]))?$",
                        vmap[key])
                    if not m:
                        err(f"readfis: خط {key} بخش [{sec}] "
                            "خوانا نیست")
                    mf_name = m.group(1).replace("''", "'")
                    mf_type = m.group(2).replace(
                        "''", "'").lower()
                    params = parse_num_list(m.group(3), "readfis")
                    if mf_type != "linear" and (
                            mf_type not in MF_NPARAM
                            or len(params) != MF_NPARAM[mf_type]):
                        err(f"readfis: پارامتر {mf_type} در بخش "
                            f"[{sec}] درست نیست")
                    specs.append((mf_name, mf_type, params))
                    lowers.append(
                        parse_num_list(m.group(4), "readfis")
                        if m.group(4) else None)
                var = make_var(
                    parse_quoted(vmap["Name"], "readfis"),
                    rng[0], rng[1], specs, type2)
                if type2:
                    mfs = [dict(m) for m in struct_list(
                        var["MembershipFunctions"])]
                    for m, low in zip(mfs, lowers):
                        if low is not None and len(low) == 2:
                            m["LowerScale"] = np.array([[low[0]]])
                            m["LowerLag"] = np.array([[low[1]]])
                    var["MembershipFunctions"] = make_structs(
                        MF_FIELDS + ["UpperParameters",
                                     "LowerScale", "LowerLag"], mfs)
                vars_.append(var)
            return vars_

        inputs = read_vars("Input", num_in)
        outputs = read_vars("Output", num_out)
        rules = []
        for line in sections.get("Rules", []):
            m = re.match(
                r"^([\d\s-]+),\s*([\d\s-]+)\s*"
                r"\(([^)]*)\)\s*:\s*(\d+)$", line)
            if not m:
                err(f"readfis: خط قاعده خوانا نیست: {line}")
            ant = [int(x) for x in m.group(1).split()]
            con = [int(x) for x in m.group(2).split()]
            if len(ant) != num_in or len(con) != num_out:
                err("readfis: شمار پیش‌فرض/پیامد قاعده با "
                    "NumInputs/NumOutputs نمی‌خواند")
            rules.append(make_rule(ant, con, float(m.group(3)),
                                   int(m.group(4))))
        if len(rules) != num_rules:
            err(f"readfis: NumRules={num_rules} ولی "
                f"{len(rules)} قاعده در فایل است")
        return assemble_fis(d, inputs, outputs, rules)

    # ---------- registration ----------
    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    def reuse(name, fn):
        S[name] = (fn, ORIG_HELP[name], ORIG_ARITY[name], cat)

    add("mamfis", lambda it, a: make_fis("mamdani", a, "mamfis"),
        "fis = mamfis\nسامانهٔ استنتاج فازی ممدانی با پیش‌فرض‌های "
        "min/max/min/max/centroid؛ گزینه‌های نام-مقدار Name و "
        "NumInputs و NumOutputs و NumInputMFs و NumOutputMFs و "
        "MFType و AddRules و روش‌ها. با NumInputs/NumOutputs "
        "متغیرها روی [0 1] با سه MF و قاعدهٔ همهٔ ترکیب‌ها "
        "ساخته می‌شوند.\n"
        "مثال: fis = mamfis('NumInputs',2,'NumOutputs',1)",
        (-1, 1))
    add("sugfis", lambda it, a: make_fis("sugeno", a, "sugfis"),
        "fis = sugfis\nسامانهٔ استنتاج فازی سوگنو با پیش‌فرض‌های "
        "prod/probor/prod/sum/wtaver و پیامدهای constant و "
        "linear؛ گزینه‌های NumInputs و NumOutputs و "
        "NumInputMFs و NumOutputMFs و MFType و AddRules.\n"
        "مثال: fis = sugfis('NumInputs',1,'NumOutputs',1)",
        (-1, 1))
    add("mamfistype2",
        lambda it, a: make_fis("mamfistype2", a, "mamfistype2"),
        "fis = mamfistype2\nسامانهٔ استنتاج فازی ممدانی نوع دوم "
        "بازه‌ای با MFهای LowerScale/LowerLag و کاهش نوع "
        "Karnik-Mendel؛ گزینه‌های mamfis به‌علاوهٔ "
        "TypeReductionMethod.\n"
        "مثال: fis = mamfistype2('NumInputs',1,'NumOutputs',1)",
        (-1, 1))
    add("addInput", add_var413("input", "addInput"),
        "fis = addInput(fis,range,'Name',name)\nورودی تازه با "
        "بازهٔ [min max] به FIS می‌افزاید؛ گزینه‌های 'NumMFs' "
        "و 'MFType' MFهای یکنواخت می‌سازند.\n"
        "مثال: fis = addInput(mamfis(),[0 10],'Name','service',"
        "'NumMFs',3)", (-1, 1))
    add("addOutput", add_var413("output", "addOutput"),
        "fis = addOutput(fis,range,'Name',name)\nخروجی تازه با "
        "بازهٔ [min max] به FIS می‌افزاید؛ گزینه‌های 'NumMFs' "
        "و 'MFType' MFهای یکنواخت می‌سازند.\n"
        "مثال: fis = addOutput(mamfis(),[0 30],'Name','tip',"
        "'NumMFs',3)", (-1, 1))
    add("addMF", add_mf413,
        "fis = addMF(fis,varName,mfType,params,'Name',name)\n"
        "تابع عضویت به متغیر نام‌برده می‌افزاید؛ برای FIS نوع "
        "دوم گزینه‌های 'LowerScale' و 'LowerLag' هم هست و "
        "addMF(fis,varName) MF پیش‌فرض می‌سازد.\n"
        "مثال: fis = addMF(addInput(mamfis(),[0 10],'Name','s'),"
        "'s','trimf',[0 0 5],'Name','poor')", (-1, 1))
    for _name in ("addRule", "rmInput", "rmOutput", "rmMF",
                  "rmRule", "addvar", "addmf", "addrule",
                  "showrule", "plotmf"):
        reuse(_name, wrap_mutator(_name))
    add("evalfis", evalfis413,
        "y = evalfis(fis,input)\nFIS را روی هر سطر دادهٔ ورودی "
        "ارزیابی می‌کند؛ برای mamfistype2 کاهش نوع "
        "Karnik-Mendel و مرکز ثقل بازه‌ای است و گزینهٔ "
        "'NumSamplePoints' شبکهٔ غیرفازی‌سازی را تعیین می‌کند.\n"
        "مثال: fis = mamfis('NumInputs',1,'NumOutputs',1); "
        "y = evalfis(fis,0.5)", (4, 1))
    add("gensurf", gensurf413, ORIG_HELP["gensurf"],
        ORIG_ARITY["gensurf"])
    add("getfis", getfis413, ORIG_HELP["getfis"],
        ORIG_ARITY["getfis"])
    add("setfis", setfis413, ORIG_HELP["setfis"],
        ORIG_ARITY["setfis"])
    add("showfis", showfis413, ORIG_HELP["showfis"],
        ORIG_ARITY["showfis"])
    add("class", class413,
        "c = class(obj)\nنام کلاس مقدار: برای FIS نامش "
        "(mamfis/sugfis/mamfistype2)، برای شیء نام کلاسش، "
        "وگرنه double/logical/char/cell/struct/"
        "function_handle.\n"
        "مثال: c = class(mamfis())", (1, 1))
    add("isa", isa413,
        "b = isa(obj,'Point')  یا  b = isa(x,'double')\nاگر obj "
        "از کلاس نام‌برده یا زیرکلاسش باشد 1؛ برای FIS نام "
        "کلاسش (mamfis/sugfis/mamfistype2) و برای مقدارهای "
        "پایه نام نوع و numeric هم کار می‌کند.\n"
        "مثال: b = isa(mamfis(),'mamfis')", (2, 1))
    add("isobject", isobject413,
        "b = isobject(obj)\nاگر مقدار شیء باشد (classdef یا FIS) "
        "1 وگرنه 0.\n"
        "مثال: b = isobject(mamfis())", (1, 1))
    add("fcm", fcm413,
        "[centers,U,objFcn] = fcm(data,numClusters,options)\n"
        "خوشه‌بندی فازی c-means؛ options بردار "
        "[exponent maxIter minImprove verbose] با پیش‌فرض "
        "[2 100 1e-5 1] و NaN یعنی پیش‌فرض همان عنصر. U ماتریس "
        "افراز فازی و objFcn تابع هدف هر تکرار است.\n"
        "مثال: [centers,U] = fcm([0 0;0.1 0;5 5;5.1 5],2,"
        "[2 100 1e-5 0])", (3, 3))
    add("subclust", subclust413,
        "[centers,sigma] = subclust(data,clusterInfluenceRange)\n"
        "مرکز خوشه‌ها با خوشه‌بندی کاهشی Chiu؛ گزینه‌های "
        "'DataScale' و 'Options' "
        "([squashFactor acceptRatio rejectRatio verbose]) و "
        "صورت قدیمی subclust(data,radii,xBounds,options). sigma "
        "پهنای نفوذ هر بعد است.\n"
        "مثال: [centers,sigma] = subclust("
        "[0 0;0.1 0;1 1;0.9 1],0.5)", (-1, 2))
    add("genfisOptions", genfis_options413,
        "opt = genfisOptions(clusteringType,Name,Value)\nگزینهٔ "
        "genfis: 'GridPartition' یا 'SubtractiveClustering' یا "
        "'FCMClustering'؛ با نقطه‌گذاری عوض می‌شود.\n"
        "مثال: opt = genfisOptions('GridPartition',"
        "'NumMembershipFunctions',3)", (-1, 1))
    add("genfis", genfis413,
        "fis = genfis(inputData,outputData,options)\nFIS از "
        "داده می‌سازد: بی‌گزینه تقسیم شبکه‌ای سوگنو با دو MF "
        "gbellmf هر ورودی؛ با genfisOptions خوشه‌بندی کاهشی یا "
        "FCM (سوگنو یا ممدانی) هم هست.\n"
        "مثال: x = (0:0.5:5)'; fis = genfis(x,sin(x))", (3, 1))
    add("anfisOptions", anfis_options413,
        "opt = anfisOptions(Name,Value)\nگزینهٔ anfis: "
        "InitialFIS و EpochNumber و ErrorGoal و "
        "InitialStepSize و StepSizeDecreaseRate و "
        "StepSizeIncreaseRate و OptimizationMethod و "
        "ValidationData و پرچم‌های Display.\n"
        "مثال: opt = anfisOptions('EpochNumber',40)", (-1, 1))
    add("anfis", anfis413,
        "[fis,trainError,stepSize,chkFIS,chkError] = "
        "anfis(trainingData,options)\nFIS سوگنوی تک‌خروجی را با "
        "دادهٔ آموزش (ستون آخر خروجی) تنظیم می‌کند: hybrid یعنی "
        "کمترین مربعات پیامد و backpropagation پیش‌فرض؛ "
        "بی‌گزینه FIS با تقسیم شبکه‌ای دو MF ساخته می‌شود.\n"
        "مثال: opt = anfisOptions('EpochNumber',5,"
        "'DisplayANFISInformation',0,'DisplayErrorValues',0,"
        "'DisplayStepSize',0,'DisplayFinalResults',0); "
        "x = (0:0.5:5)'; fis = anfis([x sin(x)],opt)", (-1, 5))
    add("writefis", writefis413,
        "writefis(fis,filename)\nFIS را در قالب متنی .fis روی "
        "دیسک می‌نویسد؛ پسوند .fis اگر نباشد افزوده می‌شود.\n"
        "مثال: fis = mamfis('NumInputs',1,'NumOutputs',1); "
        "writefis(fis,[tempdir '/taraz413.fis'])", (3, 0))
    add("readfis", readfis413,
        "fis = readfis(filename)\nFIS را از فایل .fis می‌خواند؛ "
        "پسوند .fis اگر نباشد افزوده می‌شود.\n"
        "مثال: fis = mamfis('NumInputs',1,'NumOutputs',1); "
        "writefis(fis,[tempdir '/taraz413.fis']); "
        "fis2 = readfis([tempdir '/taraz413.fis'])", (-1, 1))
    return S
