# -*- coding: utf-8 -*-
"""گام ۷۴۱ — سازگاری SimBiology (لاین ۱):
نقص‌های D1 تا D8 گام ۷۳۸ (fuzz738-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz738؛ mr.py دست نخورد.
رجیستری گام ۷۳۸ بسته است، پس این فایل مدل را در
رجیستری کناری خودش نگه می‌دارد (IDهای بالای ۷۴۱۰۰۰۰۰۰)
و ساخت و شبیه‌سازی را با همان قرارداد گام ۷۳۸ بازمی‌سازد
تا انتساب ویژگی و قاعده و قانون سینتیک و حذف و کپی و
فایل واقعی عدد واقعی داشته باشند. ۷ نام تازهٔ مستند
(غیبت هر ۷ پیش از ساخت در برابر mr.BUILTINS با جمع کل
۵۹۱۷ راستی‌آزمایی شد): addkineticlaw و createSimFunction
و sbiodiff و sbioplot و rmcontent و removedose و
getsensmatrix. قراردادها از صفحه‌های رسمی MathWorks
SimBiology خوانده شد: addrule با ruleTypeهای
initialAssignment و repeatedAssignment و rate،
addkineticlaw با 'MassAction' و ParameterVariableNames،
commit واریانت، copyobj و delete جزء، کلاس‌های
SimBiology.Model و مانند آن، sbioexport فایل SBML و
sbiosaveproject فایل .sbproj، SolverType برابر 'ssa'
برای Gillespie، حساسیت محلی با
SolverOptions.SensitivityAnalysis و getsensmatrix،
createSimFunction با params و observables و dosed،
sbiodiff با Comparisons، sbioplot روی SimData.
D1 بسته: addrule روی مدل SimBiology قاعده می‌نشاند و
روی FIS به رفتار پیشین واگذار می‌شود، addkineticlaw
MassAction نرخ را می‌سازد، copyobj و delete و commit
و removedose و rmcontent کار می‌کنند. D2 بسته: class
نام‌های مستند را می‌دهد، نحو متدی و get و set و
properties و methods و isa و isobject و eq و ne و
isvalid برقرار است، sbioselect چندتایی آرایهٔ struct
برمی‌گرداند و فیلدهای مدل پس از افزودن جزء تازه
می‌شوند؛ شیء واقعی کلاس نیست و دسترسی ویژگی پس از
delete خطا نمی‌دهد. D3 بسته: انتساب rx.ReactionRate و
دیگر ویژگی‌های نوشتنی با hook انتساب به رجیستری
می‌رسد و شبیه‌سازی را عوض می‌کند. D4 نیمه‌بسته:
SolverType صریح و تلرانس‌های SolverOptions با RK45
تطبیقی و شبکهٔ خروجی متغیر اعمال می‌شود، ولی شبکهٔ
پیش‌فرض ۵۱ نقطه‌ای گام ۷۳۸ ماند (سبد فازینگ و
مثال‌های مستند آن بر آن بنا شده‌اند) و غلظت از ظرفیت
محفظه ساخته نمی‌شود و سنجاق ماند. D5 بسته: sbioexport
فایل SBML واقعی می‌نویسد و sbioimport آن را می‌خواند
(زیرمجموعهٔ SBML بیگانه نیز خوانده می‌شود) و
sbiosaveproject و sbioloadproject فایل واقعی
.sbproj می‌نویسند و می‌خوانند و sbiofit چندپارامتری و
خروجی دوم estimatedInfo دارد؛ groupedData مستند و
قالب باینری واقعی .sbproj نیست. D6 نیمه‌بسته: رویداد
با یافتن ریشه در زیرگام آتش می‌شود، واحدها ثبت
می‌شوند ولی تبدیل واحد نیست، و SolverType برابر
'ssa' Gillespie واقعی است؛ سنجاق گام ۷۳۸ برداشته شد
ولی ادعای خودش از نظر آماری ناسالم بود (با A0=10 و
StopTime=10 مقدار پایانی SSA مستند نیز معمولاً صفر
است) و شاهدش در نگهبان با میانگین و واریانس گروهی
جایگزین شد.
D7 نیمه‌بسته: حساسیت محلی با تفاضل متناهی و
getsensmatrix و createSimFunction و sbiodiff و
sbioplot ساخته شد؛ Sobol و اثرات ابتدایی و
SimBiology.Scenarios و فراخوانی SimFunction مانند
دسته‌تابع نیست و سنجاق ماند. D8 نیمه‌بسته: شتاب فقط
پرچم است و برنامهٔ گرافیکی و نمودار مدل و
PKModelDesign نیست و سنجاق ماند. حدس‌های برچسب‌خورده:
قالب JSON درون annotation فایل SBML و فایل .sbproj،
شکل Sensitivity و estimatedInfo و Comparisons،
پذیرش نرخ سفارشی در SSA (سند MassAction می‌خواهد)،
شبکهٔ پیش‌فرض ۵۱ نقطه‌ای، و معنای rmcontent با شاخص.
هیچ معنای ساختگی تمام‌بسته اعلام نشد.
"""
import ast
import copy
import json
import math
import os
import random
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "SimBiology"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "next": 741000001, "models": []}
    FUNCS = {"exp": math.exp, "log": math.log,
             "log10": math.log10, "sqrt": math.sqrt,
             "abs": abs, "min": min, "max": max,
             "sin": math.sin, "cos": math.cos,
             "tanh": math.tanh}
    TYPES = ("compartment", "species", "parameter",
             "reaction", "event", "variant", "dose",
             "observable", "configset", "rule")
    CLASS_OF = {
        "model": "SimBiology.Model",
        "compartment": "SimBiology.Compartment",
        "species": "SimBiology.Species",
        "parameter": "SimBiology.Parameter",
        "reaction": "SimBiology.Reaction",
        "event": "SimBiology.Event",
        "observable": "SimBiology.Observable",
        "variant": "SimBiology.Variant",
        "configset": "SimBiology.configset",
        "simdata": "SimBiology.SimData",
        "rule": "SimBiology.Rule",
        "kineticlaw": "SimBiology.KineticLaw",
        "root": "SimBiology.Root",
        "simfunction": "SimBiology.function.SimFunction",
        "diffresults": "SimBiology.DiffResults",
    }
    TYPE_OF = {"model": "sbiomodel", "simdata": "SimData",
               "root": "sbioroot"}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def col(vals):
        return np.asarray(vals, dtype=float).reshape(-1, 1)

    def empty():
        return np.empty((0, 0))

    def cell_col(items):
        return CellArray([[x] for x in items]) if items \
            else CellArray([])

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def scalar(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def cell_items(v):
        if isinstance(v, CellArray):
            return [v.data[i][j]
                    for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        return None

    def pairs(name, a, i=0):
        out = {}
        while i < len(a):
            k = text_of(a[i])
            if k is None or i + 1 >= len(a):
                err(name, "جفت نام-مقدار لازم است")
            out[k] = a[i + 1]
            i += 2
        return out

    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

    def is_struct(v):
        return isinstance(v, StructArray)

    def id_of(v):
        if is_struct(v) and v.size == 1 and "ID" in v.fields:
            try:
                return int(np.asarray(
                    v.data[0][0]["ID"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
        return None

    def rec_of(v, kinds=None):
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None:
            return None
        if kinds and rec["kind"] not in kinds:
            return None
        # signature: Type field must agree with the kind
        t = text_of(v.data[0][0].get("Type", ""))
        want = TYPE_OF.get(rec["kind"], rec["kind"])
        if rec["kind"] == "dose":
            want = "dose"
        if t is not None and t != want:
            return None
        rec["struct"] = v
        return rec

    def need_rec(name, v, kinds, what):
        rec = rec_of(v, kinds)
        if rec is None:
            err(name, f"{what} لازم است")
        if rec.get("deleted"):
            err(name, f"{what} حذف شده است")
        return rec

    def find(items, name):
        for it in items:
            if it["name"] == name:
                return it
        return None

    # ---------- expressions ----------
    def compile_expr(name, expr, allowed):
        src = expr.replace("^", "**")
        try:
            tree = ast.parse(src, mode="eval")
        except SyntaxError:
            err(name, f"عبارت نادرست: {expr}")
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                if node.id not in allowed \
                        and node.id not in FUNCS:
                    err(name, f"نام ناشناخته در عبارت: "
                              f"{node.id}")
            elif isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name) \
                        or node.func.id not in FUNCS \
                        or node.keywords:
                    err(name, f"فراخوانی نامجاز در عبارت: "
                              f"{expr}")
            elif not isinstance(node, (
                    ast.Expression, ast.BinOp, ast.UnaryOp,
                    ast.Load, ast.Constant, ast.Add,
                    ast.Sub, ast.Mult, ast.Div, ast.Pow,
                    ast.Mod, ast.USub, ast.UAdd)):
                err(name, f"عبارت نامجاز: {expr}")
        return compile(tree, "<sbio741>", "eval")

    def eval_code(code, ns):
        return float(eval(code, ns))

    # ---------- struct builders / decoration ----------
    GENERIC_M = ("delete", "isvalid", "properties",
                 "methods", "get", "set", "copyobj")
    METHODS = {
        "model": ("addcompartment", "addspecies",
                  "addparameter", "addreaction",
                  "addevent", "addrule", "addvariant",
                  "adddose", "addobservable",
                  "addconfigset", "getvariant", "getdose",
                  "getconfigset", "sbioselect",
                  "sbiosimulate", "sbiosteadystate",
                  "createSimFunction", "sbioexport",
                  "sbioaccelerate") + GENERIC_M,
        "compartment": ("addspecies",) + GENERIC_M,
        "species": GENERIC_M,
        "parameter": GENERIC_M,
        "reaction": ("addkineticlaw", "addparameter")
        + GENERIC_M,
        "event": GENERIC_M,
        "observable": GENERIC_M,
        "rule": GENERIC_M,
        "kineticlaw": ("addparameter",) + GENERIC_M,
        "variant": ("addcontent", "rmcontent", "commit")
        + GENERIC_M,
        "dose": GENERIC_M,
        "configset": GENERIC_M,
        "simdata": ("selectbyname", "sbioplot",
                    "getsensmatrix") + GENERIC_M,
        "simfunction": GENERIC_M,
        "diffresults": GENERIC_M,
        "root": GENERIC_M,
    }
    FIELDS = {
        "compartment": ["ID", "Name", "Type", "Capacity",
                        "CapacityUnits",
                        "ConstantCapacity"],
        "species": ["ID", "Name", "Type",
                    "InitialAmount",
                    "InitialAmountUnits", "Parent",
                    "ConstantAmount"],
        "parameter": ["ID", "Name", "Type", "Value",
                      "ValueUnits", "Constant"],
        "reaction": ["ID", "Name", "Type", "Reaction",
                     "ReactionRate", "Reversible",
                     "KineticLaw", "Active"],
        "event": ["ID", "Name", "Type", "Trigger",
                  "Actions", "Active"],
        "observable": ["ID", "Name", "Type",
                       "Expression"],
        "rule": ["ID", "Name", "Type", "Rule",
                 "RuleType", "Active"],
        "kineticlaw": ["ID", "Name", "Type",
                       "KineticLawName",
                       "ParameterVariableNames", "Parent"],
        "variant": ["ID", "Name", "Type", "Active",
                    "Content"],
        "dose": ["ID", "Name", "Type", "DoseType",
                 "TargetName", "Amount", "Time", "Rate",
                 "Interval", "RepeatCount", "Active"],
        "configset": ["ID", "Name", "Type", "StopTime",
                      "SolverType", "Active",
                      "SensitivityAnalysis",
                      "SolverOptions",
                      "SensitivityAnalysisOptions"],
        "simdata": ["ID", "Name", "Type", "Time", "Data",
                    "DataNames", "Sensitivity"],
        "simfunction": ["ID", "Name", "Type",
                        "Parameters", "Observables",
                        "Dosed"],
        "diffresults": ["ID", "Name", "Type",
                        "Comparisons"],
    }

    def inject(obj, methods):
        if not is_struct(obj) or obj.size != 1:
            return obj
        obj.fields = list(obj.fields)
        for m in methods:
            if m not in obj.fields:
                obj.fields.append(m)
            if m in obj.data[0][0]:
                continue
            body = ("call", m, [("var", "self741"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self741": obj})
        return obj

    def set_fields(obj, values):
        obj.fields = list(obj.fields)
        d = obj.data[0][0]
        for k, v in values.items():
            if k not in obj.fields:
                obj.fields.append(k)
            d[k] = v
        return obj

    def decorate(rec, obj):
        inject(obj, METHODS.get(rec["kind"], GENERIC_M))
        rec["struct"] = obj
        return obj

    def comp_array(recs, kind):
        if not recs:
            return StructArray(FIELDS[kind], [])
        rows = [[comp_struct(r).data[0][0]] for r in recs]
        return StructArray(
            list(rows[0][0].keys()), rows)

    def model_fields(m):
        return {
            "ID": sc(m["id"]), "Name": m["name"],
            "Type": "sbiomodel",
            "Compartments": comp_array(
                m["compartments"], "compartment"),
            "Species": comp_array(m["species"], "species"),
            "Parameters": comp_array(
                m["params"], "parameter"),
            "Reactions": comp_array(
                m["reactions"], "reaction"),
            "Events": comp_array(m["events"], "event"),
            "Observables": comp_array(
                m["observables"], "observable"),
            "Rules": comp_array(m["rules"], "rule"),
            "Variants": comp_array(
                list(m["variants"].values()), "variant"),
            "Doses": comp_array(
                list(m["doses"].values()), "dose"),
            "Configsets": comp_array(
                list(m["configsets"].values()),
                "configset"),
            "Accelerated": sc(m["accelerated"]),
        }

    MODEL_FIELDS = ["ID", "Name", "Type", "Compartments",
                    "Species", "Parameters", "Reactions",
                    "Events", "Observables", "Rules",
                    "Variants", "Doses", "Configsets",
                    "Accelerated"]

    def model_struct(m, obj=None):
        if obj is None:
            obj = m.get("struct")
        if obj is None or id_of(obj) != m["id"]:
            obj = StructArray(MODEL_FIELDS, [[{}]])
        set_fields(obj, model_fields(m))
        return decorate(m, obj)

    def refresh_model(m):
        if m.get("struct") is not None:
            model_struct(m, m["struct"])

    def comp_struct(rec):
        k = rec["kind"]
        if k == "model":
            return model_struct(rec)
        if k == "compartment":
            d = {"Capacity": sc(rec["capacity"]),
                 "CapacityUnits": rec.get("units", ""),
                 "ConstantCapacity": sc(
                     1 if rec.get("constant", True) else 0)}
        elif k == "species":
            d = {"InitialAmount": sc(rec["init"]),
                 "InitialAmountUnits": rec.get("units", ""),
                 "Parent": rec["comp"],
                 "ConstantAmount": sc(
                     1 if rec.get("constant", False)
                     else 0)}
        elif k == "parameter":
            d = {"Value": sc(rec["value"]),
                 "ValueUnits": rec.get("units", ""),
                 "Constant": sc(
                     1 if rec.get("constant", True) else 0)}
        elif k == "reaction":
            kl = S["objs"].get(rec.get("kineticlaw_id"))
            d = {"Reaction": rec["str"],
                 "ReactionRate": rec["rate"] or "",
                 "Reversible": sc(rec["rev"]),
                 "KineticLaw": comp_struct(kl)
                 if kl is not None else empty(),
                 "Active": sc(1 if rec.get("active", True)
                              else 0)}
        elif k == "event":
            d = {"Trigger": rec["trigger"],
                 "Actions": cell_col(rec["actions"]),
                 "Active": sc(1 if rec.get("active", True)
                              else 0)}
        elif k == "observable":
            d = {"Expression": rec["expr"]}
        elif k == "rule":
            d = {"Rule": rec["rule_str"],
                 "RuleType": rec["rule_type"],
                 "Active": sc(1 if rec.get("active", True)
                              else 0)}
        elif k == "kineticlaw":
            d = {"KineticLawName": rec["law_name"],
                 "ParameterVariableNames": cell_col(
                     rec["param_names"]),
                 "Parent": rec.get("parent_name", "")}
        elif k == "variant":
            d = {"Active": sc(1 if rec.get("active", False)
                              else 0),
                 "Content": cell_col(
                     [f"{t} {n} {p} {v:g}"
                      for t, n, p, v in rec["content"]])}
        elif k == "dose":
            d = {"DoseType": rec["dose_type"],
                 "TargetName": rec["target"],
                 "Amount": sc(rec["amount"]),
                 "Time": sc(rec["time"]),
                 "Rate": sc(rec["rate"]),
                 "Interval": sc(rec["interval"]),
                 "RepeatCount": sc(rec["repeat"]),
                 "Active": sc(1 if rec.get("active", True)
                              else 0)}
        elif k == "configset":
            d = {"StopTime": sc(rec["StopTime"]),
                 "SolverType": rec["SolverType"],
                 "Active": sc(1 if rec.get("active", False)
                              else 0),
                 "SensitivityAnalysis": sc(
                     1 if rec.get("sensitivity") else 0),
                 "SolverOptions": struct(
                     ["AbsoluteTolerance",
                      "RelativeTolerance",
                      "SensitivityAnalysis"],
                     {"AbsoluteTolerance": sc(
                         rec.get("abstol", 1e-6)),
                      "RelativeTolerance": sc(
                          rec.get("reltol", 1e-3)),
                      "SensitivityAnalysis": sc(
                          1 if rec.get("sensitivity")
                          else 0)}),
                 "SensitivityAnalysisOptions": struct(
                     ["Inputs", "Outputs", "Normalization"],
                     {"Inputs": cell_col(
                         rec.get("sens_inputs", [])),
                      "Outputs": cell_col(
                          rec.get("sens_outputs", [])),
                      "Normalization": "Full"})}
        elif k == "simdata":
            sens = rec.get("sensitivity")
            if sens:
                sens_struct = struct(
                    ["Data", "Inputs", "Outputs", "Time"],
                    {"Data": np.asarray(sens["data"],
                                        dtype=float),
                     "Inputs": cell_col(sens["inputs"]),
                     "Outputs": cell_col(sens["outputs"]),
                     "Time": col(rec["time"])})
            else:
                sens_struct = struct(
                    ["Data", "Inputs", "Outputs", "Time"],
                    {"Data": empty(),
                     "Inputs": cell_col([]),
                     "Outputs": cell_col([]),
                     "Time": col(rec["time"])})
            d = {"Time": col(rec["time"]),
                 "Data": np.asarray(rec["data"],
                                    dtype=float),
                 "DataNames": cell_col(rec["names"]),
                 "Sensitivity": sens_struct}
        elif k == "simfunction":
            d = {"Parameters": cell_col(rec["params"]),
                 "Observables": cell_col(
                     rec["observables"]),
                 "Dosed": cell_col(rec["dosed"])}
        elif k == "diffresults":
            rows = rec["rows"]
            if rows:
                comp = StructArray(
                    ["Class", "Source", "Target",
                     "Property", "SourceValue",
                     "TargetValue"],
                    [[r] for r in rows])
            else:
                comp = StructArray(
                    ["Class", "Source", "Target",
                     "Property", "SourceValue",
                     "TargetValue"], [])
            d = {"Comparisons": comp}
        else:
            d = {}
        base = {"ID": sc(rec["id"]), "Name": rec["name"],
                "Type": TYPE_OF.get(k, k)}
        base.update(d)
        obj = rec.get("struct")
        if obj is None or id_of(obj) != rec["id"] \
                or set(FIELDS[k]) - set(obj.fields):
            obj = StructArray(FIELDS[k], [[{}]])
        set_fields(obj, base)
        return decorate(rec, obj)

    # ---------- model records ----------
    def new_rec(kind, name, **kw):
        rec = {"kind": kind, "id": new_id(), "name": name,
               "model_id": None, "deleted": False,
               "struct": None}
        rec.update(kw)
        S["objs"][rec["id"]] = rec
        return rec

    def new_configset(name, stop=10.0, solver="ode15s",
                      model=None, explicit=False):
        rec = new_rec(
            "configset", name, StopTime=float(stop),
            SolverType=solver, explicit_solver=explicit,
            sensitivity=False, abstol=1e-6, reltol=1e-3,
            sens_inputs=[], sens_outputs=[],
            active=False)
        if model is not None:
            rec["model_id"] = model["id"]
        return rec

    def new_model(name):
        rec = new_rec(
            "model", name, compartments=[], species=[],
            params=[], reactions=[], events=[],
            observables=[], rules=[], variants={},
            doses={}, configsets={}, active_cs=None,
            accelerated=0)
        cs = new_configset("default", model=rec)
        cs["active"] = True
        rec["configsets"]["default"] = cs
        rec["active_cs"] = "default"
        S["models"].append(rec["id"])
        return rec

    def species_names(m):
        return [s["name"] for s in m["species"]]

    def param_dict(m):
        out = {p["name"]: p["value"] for p in m["params"]}
        for r in m["reactions"]:
            kl = S["objs"].get(r.get("kineticlaw_id"))
            if kl is not None:
                for p in kl.get("params", []):
                    out.setdefault(p["name"], p["value"])
        return out

    def model_of(rec):
        if rec["kind"] == "model":
            return rec
        mid = rec.get("model_id")
        return S["objs"].get(mid) if mid else None

    # ---------- constructors / builders ----------
    def sbiomodel741(it, a):
        need("sbiomodel", a, 0, 1)
        name = text_arg("sbiomodel", a[0], "نام مدل") \
            if a else "unnamed"
        return model_struct(new_model(name))

    def sbioroot741(it, a):
        need("sbioroot", a, 0, 0)
        names = [S["objs"][i]["name"] for i in S["models"]
                 if not S["objs"][i].get("deleted")]
        return struct(["Name", "Type", "Models"],
                      {"Name": "sbioroot",
                       "Type": "sbioroot",
                       "Models": cell_col(names)})

    def addcompartment741(it, a):
        need("addcompartment", a, 2)
        m = need_rec("addcompartment", a[0], ("model",),
                     "مدل")
        name = text_arg("addcompartment", a[1],
                        "نام محفظه")
        cap, units = 1.0, ""
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            cap = scalar("addcompartment", rest[0],
                         "Capacity")
            rest = rest[1:]
        opt = pairs("addcompartment", rest)
        for k, v in opt.items():
            if k == "Capacity":
                cap = scalar("addcompartment", v, k)
            elif k in ("CapacityUnits", "Units"):
                units = text_arg("addcompartment", v, k)
            else:
                err("addcompartment",
                    f"گزینهٔ ناشناخته: {k}")
        if cap <= 0:
            err("addcompartment", "Capacity مثبت باشد")
        if find(m["compartments"], name):
            err("addcompartment", f"محفظهٔ تکراری: {name}")
        rec = new_rec("compartment", name, capacity=cap,
                      units=units, constant=True)
        rec["model_id"] = m["id"]
        m["compartments"].append(rec)
        refresh_model(m)
        return comp_struct(rec)

    def parent_model(name, v):
        rec = need_rec(name, v, ("model", "compartment"),
                       "مدل یا محفظه")
        if rec["kind"] == "model":
            return rec, None
        return S["objs"][rec["model_id"]], rec

    def addspecies741(it, a):
        need("addspecies", a, 2)
        m, comp = parent_model("addspecies", a[0])
        if comp is None:
            if not m["compartments"]:
                err("addspecies",
                    "گونه باید در محفظه باشد؛ نخست "
                    "addcompartment")
            comp = m["compartments"][0]
        name = text_arg("addspecies", a[1], "نام گونه")
        init, units = 0.0, ""
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            init = scalar("addspecies", rest[0],
                          "InitialAmount")
            rest = rest[1:]
        opt = pairs("addspecies", rest)
        for k, v in opt.items():
            if k == "InitialAmount":
                init = scalar("addspecies", v, k)
            elif k in ("InitialAmountUnits", "Units"):
                units = text_arg("addspecies", v, k)
            else:
                err("addspecies", f"گزینهٔ ناشناخته: {k}")
        if init < 0:
            err("addspecies", "InitialAmount نامنفی باشد")
        if find(m["species"], name):
            err("addspecies", f"گونهٔ تکراری: {name}")
        rec = new_rec("species", name, comp=comp["name"],
                      init=init, units=units,
                      constant=False)
        rec["model_id"] = m["id"]
        m["species"].append(rec)
        refresh_model(m)
        return comp_struct(rec)

    def addparameter741(it, a):
        need("addparameter", a, 2)
        parent = need_rec(
            "addparameter", a[0],
            ("model", "reaction", "kineticlaw"), "مدل")
        name = text_arg("addparameter", a[1],
                        "نام پارامتر")
        val, units = 0.0, ""
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            val = scalar("addparameter", rest[0], "Value")
            rest = rest[1:]
        opt = pairs("addparameter", rest)
        for k, v in opt.items():
            if k == "Value":
                val = scalar("addparameter", v, k)
            elif k in ("ValueUnits", "Units"):
                units = text_arg("addparameter", v, k)
            else:
                err("addparameter", f"گزینهٔ ناشناخته: {k}")
        rec = new_rec("parameter", name, value=val,
                      units=units, constant=True)
        if parent["kind"] == "kineticlaw":
            if find(parent.get("params", []), name):
                err("addparameter",
                    f"پارامتر تکراری: {name}")
            parent.setdefault("params", []).append(rec)
            rec["model_id"] = parent.get("model_id")
            m = model_of(parent)
        else:
            m = parent if parent["kind"] == "model" \
                else model_of(parent)
            if find(m["params"], name):
                err("addparameter",
                    f"پارامتر تکراری: {name}")
            rec["model_id"] = m["id"]
            m["params"].append(rec)
        if m is not None:
            refresh_model(m)
        return comp_struct(rec)

    def parse_side(name, m, side):
        side = side.strip()
        out = {}
        if not side or side == "null":
            return out
        for term in side.split("+"):
            term = term.strip()
            mm = re.fullmatch(
                r"(?:(\d+(?:\.\d+)?)\s*\*\s*)?"
                r"(?:([A-Za-z]\w*)\.)?([A-Za-z]\w*)",
                term)
            if not mm:
                err(name, f"جملهٔ واکنش نادرست: {term}")
            coef = float(mm.group(1)) if mm.group(1) \
                else 1.0
            comp, sp = mm.group(2), mm.group(3)
            item = find(m["species"], sp)
            if item is None:
                err(name, f"گونهٔ ناشناخته در واکنش: {sp}")
            if comp and comp != item["comp"]:
                err(name, f"محفظهٔ گونه نادرست: {term}")
            out[sp] = out.get(sp, 0.0) + coef
        return out

    def addreaction741(it, a):
        need("addreaction", a, 2)
        m = need_rec("addreaction", a[0], ("model",),
                     "مدل")
        rstr = text_arg("addreaction", a[1],
                        "رشتهٔ واکنش")
        opt = pairs("addreaction", a, 2)
        for k in opt:
            if k not in ("ReactionRate", "Name"):
                err("addreaction",
                    f"گزینهٔ ناشناخته: {k}")
        if "<->" in rstr:
            lhs, rhs = rstr.split("<->", 1)
            rev = 1
        elif "->" in rstr:
            lhs, rhs = rstr.split("->", 1)
            rev = 0
        else:
            err("addreaction",
                "واکنش باید '->' یا '<->' داشته باشد")
        react = parse_side("addreaction", m, lhs)
        prod = parse_side("addreaction", m, rhs)
        if not react and not prod:
            err("addreaction", "واکنش تهی است")
        rate = None
        if "ReactionRate" in opt:
            rate = text_arg("addreaction",
                            opt["ReactionRate"],
                            "ReactionRate")
            allowed = set(species_names(m)) \
                | set(param_dict(m)) | {"time"}
            compile_expr("addreaction", rate, allowed)
        name = text_arg("addreaction", opt["Name"],
                        "Name") if "Name" in opt \
            else f"reaction{len(m['reactions']) + 1}"
        if find(m["reactions"], name):
            err("addreaction", f"واکنش تکراری: {name}")
        rec = new_rec("reaction", name, str=rstr,
                      react=react, prod=prod, rev=rev,
                      rate=rate, kineticlaw_id=None,
                      active=True)
        rec["model_id"] = m["id"]
        m["reactions"].append(rec)
        refresh_model(m)
        return comp_struct(rec)

    def addevent741(it, a):
        need("addevent", a, 3)
        m = need_rec("addevent", a[0], ("model",), "مدل")
        trigger = text_arg("addevent", a[1], "trigger")
        acts = cell_items(a[2])
        if acts is None:
            t = text_of(a[2])
            acts = [t] if t is not None else None
        if not acts or any(text_of(x) is None
                           for x in acts):
            err("addevent", "action سلول متنی لازم است")
        acts = [text_of(x) for x in acts]
        opt = pairs("addevent", a, 3)
        name = text_arg("addevent", opt["Name"], "Name") \
            if "Name" in opt \
            else f"event{len(m['events']) + 1}"
        allowed = set(species_names(m)) \
            | set(param_dict(m)) | {"time"}
        trig = trigger
        for op in (">=", "<=", "==", "!=", ">", "<"):
            if op in trig:
                lhs, rhs = trig.split(op, 1)
                compile_expr("addevent", lhs.strip(),
                             allowed)
                compile_expr("addevent", rhs.strip(),
                             allowed)
                break
        else:
            compile_expr("addevent", trig, allowed)
        for act in acts:
            if "=" not in act:
                err("addevent", f"action نادرست: {act}")
            lhs, rhs = act.split("=", 1)
            if lhs.strip() not in allowed - {"time"}:
                err("addevent",
                    f"هدف action ناشناخته: {lhs.strip()}")
            compile_expr("addevent", rhs.strip(), allowed)
        rec = new_rec("event", name, trigger=trigger,
                      actions=acts, active=True)
        rec["model_id"] = m["id"]
        m["events"].append(rec)
        refresh_model(m)
        return comp_struct(rec)

    def addobservable741(it, a):
        need("addobservable", a, 3, 3)
        m = need_rec("addobservable", a[0], ("model",),
                     "مدل")
        name = text_arg("addobservable", a[1],
                        "نام مشاهده‌پذیر")
        expr = text_arg("addobservable", a[2], "عبارت")
        allowed = set(species_names(m)) \
            | set(param_dict(m)) | {"time"}
        compile_expr("addobservable", expr, allowed)
        if find(m["observables"], name):
            err("addobservable",
                f"مشاهده‌پذیر تکراری: {name}")
        rec = new_rec("observable", name, expr=expr)
        rec["model_id"] = m["id"]
        m["observables"].append(rec)
        refresh_model(m)
        return comp_struct(rec)

    def addrule741(it, a):
        if a and rec_of(a[0], ("model",)) is not None:
            need("addrule", a, 2, 3)
            m = need_rec("addrule", a[0], ("model",),
                         "مدل")
            rule_str = text_arg("addrule", a[1], "قاعده")
            rule_type = text_arg("addrule", a[2],
                                 "ruleType") \
                if len(a) == 3 else "repeatedAssignment"
            if rule_type not in ("initialAssignment",
                                 "repeatedAssignment",
                                 "rate"):
                err("addrule",
                    f"ruleType نامجاز: {rule_type}")
            if "=" not in rule_str:
                err("addrule", "قاعده باید '=' داشته باشد")
            lhs, rhs = rule_str.split("=", 1)
            target = lhs.strip()
            # qualified target compartment.species etc.
            target = target.split(".")[-1]
            allowed = set(species_names(m)) \
                | set(param_dict(m)) \
                | {c["name"] for c in m["compartments"]} \
                | {"time"}
            if target not in allowed - {"time"}:
                err("addrule",
                    f"هدف قاعده ناشناخته: {target}")
            compile_expr("addrule", rhs.strip(), allowed)
            rec = new_rec(
                "rule", f"rule{len(m['rules']) + 1}",
                rule_str=rule_str, rule_type=rule_type,
                target=target, expr=rhs.strip(),
                active=True)
            rec["model_id"] = m["id"]
            m["rules"].append(rec)
            refresh_model(m)
            return comp_struct(rec)
        return ORIG["addrule"](it, a)

    def addkineticlaw741(it, a):
        need("addkineticlaw", a, 2, 2)
        rx = need_rec("addkineticlaw", a[0],
                      ("reaction",), "واکنش")
        law = text_arg("addkineticlaw", a[1],
                       "نام قانون سینتیک")
        if law != "MassAction":
            err("addkineticlaw",
                "فقط 'MassAction' پشتیبانی می‌شود")
        rec = new_rec("kineticlaw", "", law_name=law,
                      param_names=[], params=[],
                      parent_name=rx["name"],
                      reaction_id=rx["id"])
        rec["model_id"] = rx.get("model_id")
        rx["kineticlaw_id"] = rec["id"]
        m = model_of(rx)
        if m is not None:
            refresh_model(m)
        return comp_struct(rec)

    # ---------- variants / doses / configsets ----------
    def parse_content(name, v):
        items = cell_items(v)
        if items is None:
            err(name, "محتوای واریانت سلول لازم است")
        if items and cell_items(items[0]) is not None:
            rows = [cell_items(x) for x in items]
        else:
            rows = [items]
        out = []
        for row in rows:
            if len(row) != 4:
                err(name, "محتوا چهارتایی "
                          "{type,name,property,value} است")
            typ = text_arg(name, row[0], "نوع محتوا")
            nm = text_arg(name, row[1], "نام محتوا")
            prop = text_arg(name, row[2], "ویژگی محتوا")
            if typ not in ("parameter", "species",
                           "compartment"):
                err(name, f"نوع محتوای نامجاز: {typ}")
            out.append((typ, nm, prop,
                        scalar(name, row[3], "مقدار محتوا")))
        return out

    def new_variant(name, content):
        return new_rec("variant", name,
                       content=list(content), active=False)

    def sbiovariant741(it, a):
        need("sbiovariant", a, 1, 2)
        name = text_arg("sbiovariant", a[0],
                        "نام واریانت")
        content = parse_content("sbiovariant", a[1]) \
            if len(a) == 2 else []
        return comp_struct(new_variant(name, content))

    def addcontent741(it, a):
        need("addcontent", a, 2, 2)
        rec = need_rec("addcontent", a[0], ("variant",),
                       "واریانت")
        rec["content"].extend(
            parse_content("addcontent", a[1]))
        m = model_of(rec)
        if m is not None:
            refresh_model(m)
        return comp_struct(rec)

    def rmcontent741(it, a):
        need("rmcontent", a, 2, 2)
        rec = need_rec("rmcontent", a[0], ("variant",),
                       "واریانت")
        items = cell_items(a[1])
        if items is not None:
            drop = parse_content("rmcontent", a[1])
            rec["content"] = [c for c in rec["content"]
                              if c not in drop]
        else:
            idx = int(scalar("rmcontent", a[1], "شاخص"))
            if not 1 <= idx <= len(rec["content"]):
                err("rmcontent", "شاخص محتوا بیرون است")
            del rec["content"][idx - 1]
        m = model_of(rec)
        if m is not None:
            refresh_model(m)
        return comp_struct(rec)

    def addvariant741(it, a):
        need("addvariant", a, 2, 3)
        m = need_rec("addvariant", a[0], ("model",),
                     "مدل")
        r = rec_of(a[1], ("variant",))
        if r is not None:
            if len(a) == 3:
                err("addvariant", "ورودی سوم نامجاز است")
            rec = r
        else:
            name = text_arg("addvariant", a[1],
                            "نام واریانت")
            content = parse_content("addvariant", a[2]) \
                if len(a) == 3 else []
            rec = new_variant(name, content)
        if rec["name"] in m["variants"]:
            err("addvariant",
                f"واریانت تکراری: {rec['name']}")
        rec["model_id"] = m["id"]
        m["variants"][rec["name"]] = rec
        refresh_model(m)
        return comp_struct(rec)

    def commit741(it, a):
        if a and rec_of(a[0], ("variant",)) is not None:
            rec = need_rec("commit", a[0], ("variant",),
                           "واریانت")
            m = model_of(rec)
            if m is None:
                err("commit",
                    "واریانت در مدلی نیست؛ نخست addvariant")
            for typ, nm, prop, val in rec["content"]:
                if typ == "parameter":
                    p = find(m["params"], nm)
                    if p is None:
                        err("commit",
                            f"پارامتر نیست: {nm}")
                    p["value"] = val
                    comp_struct(p)
                elif typ == "species":
                    s = find(m["species"], nm)
                    if s is None:
                        err("commit", f"گونه نیست: {nm}")
                    s["init"] = val
                    comp_struct(s)
                else:
                    c = find(m["compartments"], nm)
                    if c is None:
                        err("commit",
                            f"محفظه نیست: {nm}")
                    c["capacity"] = val
                    comp_struct(c)
            refresh_model(m)
            return comp_struct(rec)
        return ORIG["commit"](it, a)

    def new_dose(name, dose_type):
        if dose_type not in ("schedule", "repeat"):
            err("sbiodose",
                "نوع دوز 'schedule' یا 'repeat' است")
        return new_rec(
            "dose", name, dose_type=dose_type, target="",
            amount=0.0, time=0.0, rate=0.0, interval=0.0,
            repeat=0, active=True)

    def sbiodose741(it, a):
        need("sbiodose", a, 1, 2)
        name = text_arg("sbiodose", a[0], "نام دوز")
        typ = text_arg("sbiodose", a[1], "نوع دوز") \
            if len(a) == 2 else "schedule"
        return comp_struct(new_dose(name, typ))

    def adddose741(it, a):
        need("adddose", a, 2, 3)
        m = need_rec("adddose", a[0], ("model",), "مدل")
        r = rec_of(a[1], ("dose",))
        if r is not None:
            if len(a) == 3:
                err("adddose", "ورودی سوم نامجاز است")
            rec = r
        else:
            name = text_arg("adddose", a[1], "نام دوز")
            typ = text_arg("adddose", a[2], "نوع دوز") \
                if len(a) == 3 else "schedule"
            rec = new_dose(name, typ)
        if rec["name"] in m["doses"]:
            err("adddose", f"دوز تکراری: {rec['name']}")
        rec["model_id"] = m["id"]
        m["doses"][rec["name"]] = rec
        refresh_model(m)
        return comp_struct(rec)

    def removedose741(it, a):
        need("removedose", a, 2, 2)
        m = need_rec("removedose", a[0], ("model",),
                     "مدل")
        r = rec_of(a[1], ("dose",))
        name = r["name"] if r is not None else \
            text_arg("removedose", a[1], "نام دوز")
        if name not in m["doses"]:
            err("removedose", f"دوز نیست: {name}")
        rec = m["doses"].pop(name)
        rec["model_id"] = None
        refresh_model(m)
        return comp_struct(rec)

    def sbioconfigset741(it, a):
        name = "configset"
        i = 0
        if a and text_of(a[0]) is not None \
                and (len(a) == 1 or text_of(a[0])
                     not in ("StopTime", "SolverType")):
            name = text_arg("sbioconfigset", a[0],
                            "نام پیکربندی")
            i = 1
        opt = pairs("sbioconfigset", a, i)
        stop = scalar("sbioconfigset", opt["StopTime"],
                      "StopTime") \
            if "StopTime" in opt else 10.0
        solver = text_arg("sbioconfigset",
                          opt["SolverType"],
                          "SolverType") \
            if "SolverType" in opt else "ode15s"
        for k in opt:
            if k not in ("StopTime", "SolverType"):
                err("sbioconfigset",
                    f"گزینهٔ ناشناخته: {k}")
        if not (0 < stop <= 1e6):
            err("sbioconfigset", "StopTime مثبت باشد")
        return comp_struct(new_configset(
            name, stop, solver,
            explicit="SolverType" in opt))

    def addconfigset741(it, a):
        need("addconfigset", a, 1, 2)
        m = need_rec("addconfigset", a[0], ("model",),
                     "مدل")
        if len(a) == 2:
            r = rec_of(a[1], ("configset",))
            if r is not None:
                rec = r
            else:
                name = text_arg("addconfigset", a[1],
                                "نام پیکربندی")
                rec = new_configset(name, model=m)
        else:
            rec = new_configset(
                f"configset{len(m['configsets']) + 1}",
                model=m)
        if rec["name"] in m["configsets"]:
            err("addconfigset",
                f"پیکربندی تکراری: {rec['name']}")
        rec["model_id"] = m["id"]
        m["configsets"][rec["name"]] = rec
        refresh_model(m)
        return comp_struct(rec)

    def getvariant741(it, a):
        need("getvariant", a, 1, 2)
        m = need_rec("getvariant", a[0], ("model",),
                     "مدل")
        if len(a) == 1:
            recs = list(m["variants"].values())
            if not recs:
                return StructArray(FIELDS["variant"], [])
            return comp_array(recs, "variant")
        name = text_arg("getvariant", a[1],
                        "نام واریانت")
        if name not in m["variants"]:
            err("getvariant", f"واریانت نیست: {name}")
        return comp_struct(m["variants"][name])

    def getdose741(it, a):
        need("getdose", a, 2, 2)
        m = need_rec("getdose", a[0], ("model",), "مدل")
        name = text_arg("getdose", a[1], "نام دوز")
        if name not in m["doses"]:
            err("getdose", f"دوز نیست: {name}")
        return comp_struct(m["doses"][name])

    def getconfigset741(it, a):
        need("getconfigset", a, 1, 2)
        m = need_rec("getconfigset", a[0], ("model",),
                     "مدل")
        name = text_arg("getconfigset", a[1],
                        "نام پیکربندی") if len(a) == 2 \
            else m["active_cs"]
        if name == "active":
            name = m["active_cs"]
        if name not in m["configsets"]:
            err("getconfigset", f"پیکربندی نیست: {name}")
        return comp_struct(m["configsets"][name])

    def sbioselect741(it, a):
        need("sbioselect", a, 1)
        m = need_rec("sbioselect", a[0], ("model",),
                     "مدل")
        opt = pairs("sbioselect", a, 1)
        for k in opt:
            if k not in ("Type", "Name", "Reaction"):
                err("sbioselect", f"گزینهٔ ناشناخته: {k}")
        typ = text_arg("sbioselect", opt["Type"],
                       "Type") if "Type" in opt else None
        nm = None
        if "Name" in opt:
            items = cell_items(opt["Name"])
            if items is not None:
                nm = [text_arg("sbioselect", x, "Name")
                      for x in items]
            else:
                nm = [text_arg("sbioselect", opt["Name"],
                               "Name")]
        rxn = text_arg("sbioselect", opt["Reaction"],
                       "Reaction") \
            if "Reaction" in opt else None
        if typ is not None and typ not in TYPES:
            err("sbioselect", f"Type نامجاز: {typ}")
        pools = {
            "compartment": m["compartments"],
            "species": m["species"],
            "parameter": m["params"],
            "reaction": m["reactions"],
            "event": m["events"],
            "observable": m["observables"],
            "rule": m["rules"],
            "variant": list(m["variants"].values()),
            "dose": list(m["doses"].values()),
            "configset": list(m["configsets"].values())}
        hits = []
        for t in TYPES:
            if typ is not None and t != typ:
                continue
            for rec in pools[t]:
                if nm is not None and rec["name"] not in nm:
                    continue
                if rxn is not None and not (
                        t == "reaction"
                        and rec["str"] == rxn):
                    continue
                hits.append(rec)
        if not hits:
            return StructArray(
                FIELDS[typ] if typ else ["ID", "Name",
                                          "Type"], [])
        if len(hits) == 1:
            return comp_struct(hits[0])
        kinds = {r["kind"] for r in hits}
        if len(kinds) == 1:
            return comp_array(hits, hits[0]["kind"])
        # mixed kinds: union-field struct array
        dicts = [comp_struct(r).data[0][0] for r in hits]
        fields = []
        for d in dicts:
            for k in d:
                if k not in fields:
                    fields.append(k)
        return StructArray(fields, [[d] for d in dicts])

    # ---------- simulation core ----------
    def apply_variant(name, m, content, params, init,
                      caps):
        idx = {s["name"]: i
               for i, s in enumerate(m["species"])}
        for typ, nm, prop, val in content:
            if typ == "parameter":
                if nm not in params:
                    err(name, f"پارامتر واریانت نیست: {nm}")
                if prop != "Value":
                    err(name, f"ویژگی نامجاز: {prop}")
                params[nm] = val
            elif typ == "species":
                if nm not in idx:
                    err(name, f"گونهٔ واریانت نیست: {nm}")
                if prop not in ("InitialAmount", "Value"):
                    err(name, f"ویژگی نامجاز: {prop}")
                init[idx[nm]] = val
            else:
                if nm not in caps:
                    err(name, f"محفظهٔ واریانت نیست: {nm}")
                if prop != "Capacity":
                    err(name, f"ویژگی نامجاز: {prop}")
                caps[nm] = val

    def dose_schedule(name, m, doses, stop):
        idx = {s["name"]: i
               for i, s in enumerate(m["species"])}
        bolus, infusion = [], []
        for d in doses:
            if not d.get("active", True):
                continue
            if d["target"] not in idx:
                err(name, "هدف دوز گونهٔ مدل نیست: "
                          f"{d['target']}")
            times = [d["time"]]
            if d["dose_type"] == "repeat":
                if d["interval"] <= 0 and d["repeat"] > 0:
                    err(name, "Interval دوز تکراری "
                              "مثبت باشد")
                times = [d["time"] + i * d["interval"]
                         for i in range(d["repeat"] + 1)]
            for t0 in times:
                if t0 > stop:
                    continue
                if d["rate"] > 0:
                    infusion.append(
                        (t0, t0 + d["amount"] / d["rate"],
                         idx[d["target"]], d["rate"]))
                else:
                    bolus.append((t0, idx[d["target"]],
                                  d["amount"]))
        return bolus, infusion

    def simulate(name, m, stop, doses=(), content=(),
                 output_times=None, hmax=None,
                 param_over=None, solver="ode15s",
                 explicit_solver=False, abstol=1e-6,
                 reltol=1e-3, rng=None):
        if not m["species"]:
            err(name, "مدل گونه ندارد")
        names = species_names(m)
        idx = {s: i for i, s in enumerate(names)}
        params = param_dict(m)
        init = [s["init"] for s in m["species"]]
        caps = {c["name"]: c["capacity"]
                for c in m["compartments"]}
        apply_variant(name, m, content, params, init,
                      caps)
        if param_over:
            params.update(param_over)
        allowed = set(names) | set(params) | set(caps) \
            | {"time"}
        rates = []
        for r in m["reactions"]:
            if not r.get("active", True):
                continue
            code = compile_expr(name, r["rate"], allowed) \
                if r["rate"] else None
            stoich = [0.0] * len(names)
            for sp, c in r["react"].items():
                stoich[idx[sp]] -= c
            for sp, c in r["prod"].items():
                stoich[idx[sp]] += c
            kl = S["objs"].get(r.get("kineticlaw_id"))
            rates.append((r, code, kl,
                          [(i, s) for i, s
                           in enumerate(stoich) if s]))
        obs = [(o["name"],
                compile_expr(name, o["expr"], allowed))
               for o in m["observables"]]
        rules = [r for r in m["rules"]
                 if r.get("active", True)]
        for r in rules:
            r["_code"] = compile_expr(name, r["expr"],
                                      allowed)
        rate_params = [r["target"] for r in rules
                       if r["rule_type"] == "rate"
                       and r["target"] in params
                       and r["target"] not in idx]
        events = []
        for ev in m["events"]:
            if not ev.get("active", True):
                continue
            trig = ev["trigger"]
            for op in (">=", "<=", "==", "!=", ">", "<"):
                if op in trig:
                    lhs, rhs = trig.split(op, 1)
                    events.append((
                        compile_expr(name, lhs.strip(),
                                     allowed),
                        op,
                        compile_expr(name, rhs.strip(),
                                     allowed),
                        ev["actions"], [False]))
                    break
            else:
                events.append((
                    compile_expr(name, trig, allowed),
                    "!=", compile_expr(name, "0", allowed),
                    ev["actions"], [False]))
        bolus, infusion = dose_schedule(name, m, doses,
                                        stop)
        state = {"params": dict(params),
                 "caps": dict(caps), "seg": (0.0, 0.0)}
        ns = {"__builtins__": {}}
        ns.update(FUNCS)
        nsp = len(names)

        def env_of(t, y):
            ns.update(state["params"])
            ns.update(state["caps"])
            for i in range(nsp):
                ns[names[i]] = y[i]
            for j, pn in enumerate(rate_params):
                ns[pn] = y[nsp + j]
            ns["time"] = t
            return ns

        def apply_repeated(t, y):
            yy = list(y)
            for _ in range(3):
                for r in rules:
                    if r["rule_type"] != \
                            "repeatedAssignment":
                        continue
                    val = eval_code(r["_code"],
                                    env_of(t, yy))
                    if r["target"] in idx:
                        yy[idx[r["target"]]] = val
                    elif r["target"] in state["caps"]:
                        state["caps"][r["target"]] = val
                    else:
                        state["params"][r["target"]] = val
            return yy

        def reaction_rate(r, code, kl, env, y):
            if kl is not None and kl["param_names"]:
                pnames = kl["param_names"]
                for pn in pnames:
                    if pn not in state["params"]:
                        err(name, "پارامتر قانون سینتیک "
                                  f"نیست: {pn}")
                rate = state["params"][pnames[0]]
                for sp, c in r["react"].items():
                    rate *= y[idx[sp]] ** c
                if r["rev"]:
                    kr = state["params"][pnames[1]] \
                        if len(pnames) > 1 \
                        else state["params"][pnames[0]]
                    back = kr
                    for sp, c in r["prod"].items():
                        back *= y[idx[sp]] ** c
                    rate -= back
                return rate
            if code is not None:
                return eval_code(code, env)
            rate = 1.0
            for sp, c in r["react"].items():
                rate *= y[idx[sp]] ** c
            if r["rev"]:
                back = 1.0
                for sp, c in r["prod"].items():
                    back *= y[idx[sp]] ** c
                rate -= back
            if "k" in state["params"]:
                rate *= state["params"]["k"]
            return rate

        def deriv(t, y):
            y = apply_repeated(t, y)
            env = env_of(t, y)
            dy = [0.0] * len(y)
            for r, code, kl, stoich in rates:
                rate = reaction_rate(r, code, kl, env, y)
                for i, s in stoich:
                    dy[i] += s * rate
            seg0, seg1 = state["seg"]
            for t0, t1, i, rt in infusion:
                if t0 <= t < t1 or (t == t1 == seg1
                                    and seg0 < t1):
                    dy[i] += rt
            for r in rules:
                if r["rule_type"] == "rate":
                    val = eval_code(r["_code"],
                                    env_of(t, y))
                    if r["target"] in idx:
                        dy[idx[r["target"]]] += val
                    elif r["target"] in rate_params:
                        dy[nsp + rate_params.index(
                            r["target"])] += val
            for r in rules:
                if r["rule_type"] == "repeatedAssignment" \
                        and r["target"] in idx:
                    dy[idx[r["target"]]] = 0.0
            return dy

        def trigger_now(lc, op, rc, t, y):
            env = env_of(t, apply_repeated(t, y))
            lv, rv = eval_code(lc, env), eval_code(rc, env)
            return {">=": lv >= rv, "<=": lv <= rv,
                    "==": lv == rv, "!=": lv != rv,
                    ">": lv > rv, "<": lv < rv}[op]

        def fire_events(t, y):
            for lc, op, rc, acts, was in events:
                now = trigger_now(lc, op, rc, t, y)
                if now and not was[0]:
                    for act in acts:
                        lhs, rhs = act.split("=", 1)
                        lhs = lhs.strip()
                        val = eval_code(
                            compile_expr(name, rhs.strip(),
                                         allowed),
                            env_of(t, y))
                        if lhs in idx:
                            y[idx[lhs]] = val
                        elif lhs in rate_params:
                            y[nsp + rate_params.index(
                                lhs)] = val
                        else:
                            state["params"][lhs] = val
                was[0] = now

        # initial assignment rules
        y0 = list(init) + [params[pn]
                           for pn in rate_params]
        for r in rules:
            if r["rule_type"] == "initialAssignment":
                val = eval_code(r["_code"], env_of(0.0, y0))
                if r["target"] in idx:
                    y0[idx[r["target"]]] = val
                elif r["target"] in state["caps"]:
                    state["caps"][r["target"]] = val
                else:
                    state["params"][r["target"]] = val
        y0 = apply_repeated(0.0, y0)

        def row_of(t, y):
            yy = apply_repeated(t, y)
            env = env_of(t, yy)
            return list(yy[:nsp]) + [
                eval_code(code, env) for _, code in obs]

        all_names = names + [o for o, _ in obs]

        if solver == "ssa":
            times, data = run_ssa(
                name, stop, y0, rates, reaction_rate,
                env_of, apply_repeated, row_of, bolus,
                infusion, events, trigger_now, fire_events,
                rng or random.Random())
            return times, data, all_names, deriv, \
                list(init), params

        if output_times is None and explicit_solver \
                and solver != "ssa":
            times, data = run_adaptive(
                name, stop, y0, deriv, row_of, bolus,
                infusion, events, trigger_now,
                fire_events, state, abstol, reltol)
            return times, data, all_names, deriv, \
                list(init), params

        if output_times is None:
            output_times = [stop * i / 50.0
                            for i in range(51)]
        output_times = [float(t) for t in output_times]
        if hmax is None:
            hmax = stop / 1000.0
        crit = sorted(set(output_times)
                      | {t for t, _, _ in bolus}
                      | {min(t1, stop)
                         for _, t1, _, _ in infusion}
                      | {float(x) for ev in m["events"]
                         for x in re.findall(
                             r"time\s*>=\s*([0-9.]+)",
                             ev["trigger"])
                         if float(x) <= stop})
        y = list(y0)
        rows = {}
        t = 0.0

        def rk4(t, y, h):
            k1 = deriv(t, y)
            k2 = deriv(t + h / 2,
                       [y[i] + h * k1[i] / 2
                        for i in range(len(y))])
            k3 = deriv(t + h / 2,
                       [y[i] + h * k2[i] / 2
                        for i in range(len(y))])
            k4 = deriv(t + h,
                       [y[i] + h * k3[i]
                        for i in range(len(y))])
            return [y[i] + h * (k1[i] + 2 * k2[i]
                                + 2 * k3[i] + k4[i]) / 6
                    for i in range(len(y))]

        for ct in crit:
            state["seg"] = (t, ct)
            while t < ct - 1e-12:
                h = min(hmax, ct - t)
                y1 = rk4(t, y, h)
                # event root-finding inside the substep
                crossed = [ev for ev in events
                           if not ev[4][0]
                           and trigger_now(ev[0], ev[1],
                                           ev[2], t + h,
                                           y1)]
                if crossed and h > 1e-13:
                    lo, hi = 0.0, h
                    for _ in range(50):
                        mid = (lo + hi) / 2
                        ym = rk4(t, y, mid)
                        if any(trigger_now(
                                ev[0], ev[1], ev[2],
                                t + mid, ym)
                               for ev in crossed):
                            hi = mid
                        else:
                            lo = mid
                    y = rk4(t, y, hi)
                    t += hi
                    fire_events(t, y)
                    continue
                y = y1
                t += h
                fire_events(t, y)
            fire_events(ct, y)
            for bt, bi, amt in bolus:
                if abs(bt - ct) < 1e-12:
                    y[bi] += amt
            if ct in output_times:
                rows[ct] = row_of(ct, y)
        data = [rows[t] for t in output_times]
        return output_times, data, all_names, deriv, \
            list(init), params

    def run_adaptive(name, stop, y0, deriv, row_of, bolus,
                     infusion, events, trigger_now,
                     fire_events, state, abstol, reltol):
        """Dormand-Prince RK45, recorded accepted steps."""
        crit = sorted({0.0, stop}
                      | {t for t, _, _ in bolus}
                      | {min(t1, stop)
                         for _, t1, _, _ in infusion})
        times, data = [], []
        y = list(y0)
        t = 0.0
        # bolus at t=0 applies before the first row, as
        # in the fixed-grid contract
        for bt, bi, amt in bolus:
            if bt == 0.0:
                y[bi] += amt
        times.append(0.0)
        data.append(row_of(0.0, y))
        fire_events(0.0, y)
        h = stop / 100.0 if stop > 0 else 1e-6
        for ct in crit:
            if ct <= t:
                continue
            state["seg"] = (t, ct)
            guard = 0
            while t < ct - 1e-13:
                guard += 1
                if guard > 200000:
                    err(name, "حل‌گر تطبیقی همگرا نشد")
                h = min(h, ct - t)
                k1 = deriv(t, y)
                k2 = deriv(t + h / 5,
                           [y[i] + h * k1[i] / 5
                            for i in range(len(y))])
                k3 = deriv(t + 3 * h / 10,
                           [y[i] + h * (3 * k1[i]
                                        + 9 * k2[i]) / 40
                            for i in range(len(y))])
                k4 = deriv(t + 4 * h / 5,
                           [y[i] + h * (44 * k1[i] / 45
                                        - 56 * k2[i] / 15
                                        + 32 * k3[i] / 9)
                            for i in range(len(y))])
                k5 = deriv(t + 8 * h / 9,
                           [y[i] + h * (19372 * k1[i]
                                        / 6561
                                        - 25360 * k2[i]
                                        / 2187
                                        + 64448 * k3[i]
                                        / 6561
                                        - 212 * k4[i] / 729)
                            for i in range(len(y))])
                k6 = deriv(t + h,
                           [y[i] + h * (9017 * k1[i] / 3168
                                        - 355 * k2[i] / 33
                                        + 46732 * k3[i] / 5247
                                        + 49 * k4[i] / 176
                                        - 5103 * k5[i]
                                        / 18656)
                            for i in range(len(y))])
                y5 = [y[i] + h * (35 * k1[i] / 384
                                  + 500 * k3[i] / 1113
                                  + 125 * k4[i] / 192
                                  - 2187 * k5[i] / 6784
                                  + 11 * k6[i] / 84)
                      for i in range(len(y))]
                k7 = deriv(t + h, y5)
                y4 = [y[i] + h * (5179 * k1[i] / 57600
                                  + 7571 * k3[i] / 16695
                                  + 393 * k4[i] / 640
                                  - 92097 * k5[i] / 339200
                                  + 187 * k6[i] / 2100
                                  + k7[i] / 40)
                      for i in range(len(y))]
                errv = max(
                    abs(y5[i] - y4[i])
                    / (abstol + reltol * abs(y5[i]))
                    for i in range(len(y)))
                if errv <= 1.0 or h <= 1e-13:
                    t += h
                    y = y5
                    fire_events(t, y)
                    times.append(t)
                    data.append(row_of(t, y))
                factor = 5.0 if errv == 0 else min(
                    5.0, max(0.2, 0.9 * errv ** -0.2))
                h *= factor
            for bt, bi, amt in bolus:
                if abs(bt - ct) < 1e-12 and ct > 0:
                    y[bi] += amt
                    if times and abs(times[-1] - ct) < 1e-12:
                        data[-1] = row_of(ct, y)
        return times, data

    def run_ssa(name, stop, y0, rates, reaction_rate,
                env_of, apply_repeated, row_of, bolus,
                infusion, events, trigger_now,
                fire_events, rng):
        """Gillespie SSA on the 51-point output grid."""
        out_times = [stop * i / 50.0 for i in range(51)]
        y = [float(round(v)) if i < len(y0) else v
             for i, v in enumerate(y0)]
        t = 0.0
        bolus = sorted(bolus)
        applied = set()
        for bi_, (bt, bi, amt) in enumerate(bolus):
            if bt == 0.0:
                y[bi] += amt
                applied.add(bi_)
        rows = {}
        guard = 0
        for ct in out_times:
            while t < ct - 1e-13:
                guard += 1
                if guard > 5000000:
                    err(name, "SSA همگرا نشد")
                nxt = ct
                for bt, _, _ in bolus:
                    if t < bt < nxt:
                        nxt = bt
                yy = apply_repeated(t, y)
                env = env_of(t, yy)
                props = []
                for r, code, kl, stoich in rates:
                    p = reaction_rate(r, code, kl, env, yy)
                    props.append(max(0.0, p))
                total = sum(props)
                if total <= 0:
                    dt = nxt - t
                    for t0, t1, i, rt in infusion:
                        lo, hi = max(t, t0), min(nxt, t1)
                        if hi > lo:
                            y[i] += rt * (hi - lo)
                    t = nxt
                else:
                    dt = -math.log(1.0 - rng.random()) \
                        / total
                    if t + dt > nxt:
                        for t0, t1, i, rt in infusion:
                            lo, hi = max(t, t0), \
                                min(nxt, t1)
                            if hi > lo:
                                y[i] += rt * (hi - lo)
                        t = nxt
                    else:
                        t += dt
                        pick = rng.random() * total
                        acc = 0.0
                        for (r, code, kl, stoich), p in \
                                zip(rates, props):
                            acc += p
                            if pick <= acc:
                                for i, s in stoich:
                                    y[i] = max(
                                        0.0, y[i] + s)
                                break
                        fire_events(t, y)
                for bi_, (bt, bi, amt) in \
                        enumerate(bolus):
                    if bi_ not in applied \
                            and abs(bt - t) < 1e-12 \
                            and t <= ct:
                        y[bi] += amt
                        applied.add(bi_)
            fire_events(ct, y)
            rows[ct] = row_of(ct, y)
        return out_times, [rows[t] for t in out_times]

    def simdata_rec(m_name, times, data, names,
                    sensitivity=None):
        rec = new_rec("simdata", m_name,
                      time=list(times),
                      data=[list(r) for r in data],
                      names=list(names),
                      sensitivity=sensitivity)
        return rec

    def read_cs_snapshot(v, rec):
        """Nested SolverOptions edits on a snapshot."""
        out = dict(rec)
        d = v.data[0][0]
        try:
            if "StopTime" in d:
                out["StopTime"] = scalar(
                    "sbiosimulate", d["StopTime"],
                    "StopTime")
            if "SolverType" in d:
                t = text_of(d["SolverType"])
                if t:
                    if t != rec["SolverType"]:
                        out["explicit_solver"] = True
                    out["SolverType"] = t
            # either documented path enables sensitivity;
            # a stale default 0 on the other path must not
            # override an explicit enable (coordinator fix:
            # generic struct assignment after registry
            # pollution left SolverOptions at 0)
            sens = False
            if "SensitivityAnalysis" in d:
                sens = sens or bool(scalar(
                    "sbiosimulate",
                    d["SensitivityAnalysis"],
                    "SensitivityAnalysis"))
            so = d.get("SolverOptions")
            if is_struct(so) and so.size == 1:
                sd = so.data[0][0]
                if "SensitivityAnalysis" in sd:
                    sens = sens or bool(scalar(
                        "sbiosimulate",
                        sd["SensitivityAnalysis"],
                        "SensitivityAnalysis"))
                if "AbsoluteTolerance" in sd:
                    out["abstol"] = scalar(
                        "sbiosimulate",
                        sd["AbsoluteTolerance"],
                        "AbsoluteTolerance")
                if "RelativeTolerance" in sd:
                    out["reltol"] = scalar(
                        "sbiosimulate",
                        sd["RelativeTolerance"],
                        "RelativeTolerance")
            out["sensitivity"] = sens
        except EvalError:
            raise
        except Exception:
            pass
        if not (0 < out["StopTime"] <= 1e6):
            err("sbiosimulate", "StopTime مثبت باشد")
        return out

    def parse_sim_args(name, m, a, i=1):
        active = m["configsets"][m["active_cs"]]
        cs = dict(active)
        doses, content = [], []
        while i < len(a):
            v = a[i]
            items = cell_items(v)
            if items is not None:
                for x in items:
                    sub = parse_sim_args(name, m, [None, x])
                    doses.extend(sub[1])
                    content.extend(sub[2])
                i += 1
                continue
            t = text_of(v)
            if t is not None:
                if t in m["variants"]:
                    content.extend(
                        m["variants"][t]["content"])
                elif t in m["doses"]:
                    doses.append(m["doses"][t])
                else:
                    err(name, f"واریانت یا دوز نیست: {t}")
                i += 1
                continue
            r = rec_of(v)
            if r is None:
                err(name, "ورودی شبیه‌سازی نامجاز است")
            if r["kind"] == "configset":
                cs = read_cs_snapshot(v, r)
            elif r["kind"] == "dose":
                doses.append(r)
            elif r["kind"] == "variant":
                content.extend(r["content"])
            else:
                err(name, "ورودی شبیه‌سازی نامجاز است")
            i += 1
        return cs, doses, content

    def run_model(name, m, cs, doses, content,
                  param_over=None):
        times, data, names, *_ = simulate(
            name, m, cs["StopTime"], doses, content,
            param_over=param_over,
            solver=cs["SolverType"],
            explicit_solver=cs.get("explicit_solver",
                                   False),
            abstol=cs.get("abstol", 1e-6),
            reltol=cs.get("reltol", 1e-3))
        sensitivity = None
        if cs.get("sensitivity") \
                and cs["SolverType"] != "ssa":
            inputs = cs.get("sens_inputs") or \
                [p["name"] for p in m["params"]]
            outputs = cs.get("sens_outputs") or \
                species_names(m)
            base_params = param_dict(m)
            mats = []
            for pn in inputs:
                if pn not in base_params:
                    err(name, f"ورودی حساسیت نیست: {pn}")
                p0 = base_params[pn]
                dp = max(abs(p0), 1.0) * 1e-6
                _, dplus, _, *_ = simulate(
                    name, m, cs["StopTime"], doses,
                    content,
                    param_over={pn: p0 + dp},
                    solver=cs["SolverType"],
                    explicit_solver=cs.get(
                        "explicit_solver", False),
                    abstol=cs.get("abstol", 1e-6),
                    reltol=cs.get("reltol", 1e-3))
                _, dminus, _, *_ = simulate(
                    name, m, cs["StopTime"], doses,
                    content,
                    param_over={pn: p0 - dp},
                    solver=cs["SolverType"],
                    explicit_solver=cs.get(
                        "explicit_solver", False),
                    abstol=cs.get("abstol", 1e-6),
                    reltol=cs.get("reltol", 1e-3))
                cols = [names.index(o) for o in outputs]
                mats.append([
                    [(dplus[i][j] - dminus[i][j])
                     / (2 * dp) for j in cols]
                    for i in range(len(times))])
            sensitivity = {
                "data": mats[0] if mats else [],
                "inputs": list(inputs),
                "outputs": list(outputs), "all": mats}
        return times, data, names, sensitivity

    def sbiosimulate741(it, a):
        need("sbiosimulate", a, 1)
        m = need_rec("sbiosimulate", a[0], ("model",),
                     "مدل")
        cs, doses, content = parse_sim_args(
            "sbiosimulate", m, a)
        times, data, names, sensitivity = run_model(
            "sbiosimulate", m, cs, doses, content)
        sd = comp_struct(simdata_rec(
            m["name"], times, data, names, sensitivity))
        try:
            nout = it._nout_stack[-1]
        except Exception:
            nout = 1
        if nout <= 1:
            return sd
        if nout == 2:
            return multi_out(it, [col(times),
                                  np.asarray(data,
                                             dtype=float)])
        return multi_out(it, [col(times),
                              np.asarray(data, dtype=float),
                              cell_col(names)])

    def selectbyname741(it, a):
        need("selectbyname", a, 2, 2)
        rec = need_rec("selectbyname", a[0],
                       ("simdata",), "SimData")
        items = cell_items(a[1])
        if items is not None:
            want = [text_arg("selectbyname", x, "نام")
                    for x in items]
        else:
            want = [text_arg("selectbyname", a[1], "نام")]
        cols = []
        for w in want:
            if w not in rec["names"]:
                err("selectbyname",
                    f"نام در SimData نیست: {w}")
            j = rec["names"].index(w)
            cols.append([row[j] for row in rec["data"]])
        data = [[cols[j][i] for j in range(len(want))]
                for i in range(len(rec["time"]))]
        return comp_struct(simdata_rec(
            rec["name"], rec["time"], data, want))

    def getsensmatrix741(it, a):
        need("getsensmatrix", a, 1, 1)
        rec = need_rec("getsensmatrix", a[0],
                       ("simdata",), "SimData")
        sens = rec.get("sensitivity")
        if not sens:
            err("getsensmatrix",
                "حساسیت در این SimData نیست؛ "
                "SensitivityAnalysis را روشن کن")
        return multi_out(it, [
            col(rec["time"]),
            np.asarray(sens["data"], dtype=float)])

    def sbiosteadystate741(it, a):
        need("sbiosteadystate", a, 1)
        m = need_rec("sbiosteadystate", a[0], ("model",),
                     "مدل")
        cs, doses, content = parse_sim_args(
            "sbiosteadystate", m, a)
        _, _, names, deriv, init, _ = simulate(
            "sbiosteadystate", m, min(cs["StopTime"], 1.0),
            (), content, output_times=[0.0], hmax=1.0)
        y = [float(v) for v in init]
        t, h, ok = 0.0, 0.01, 0
        while t < 5000.0:
            f = deriv(t, y)
            if max(abs(v) for v in f) < 1e-10:
                ok = 1
                break
            hh = min(h, 0.5)
            k1 = f
            k2 = deriv(t + hh / 2,
                       [y[i] + hh * k1[i] / 2
                        for i in range(len(y))])
            k3 = deriv(t + hh / 2,
                       [y[i] + hh * k2[i] / 2
                        for i in range(len(y))])
            k4 = deriv(t + hh,
                       [y[i] + hh * k3[i]
                        for i in range(len(y))])
            y = [y[i] + hh * (k1[i] + 2 * k2[i]
                              + 2 * k3[i] + k4[i]) / 6
                 for i in range(len(y))]
            t += hh
            h *= 1.05
        else:
            f = deriv(t, y)
            ok = 1 if max(abs(v) for v in f) < 1e-8 else 0
        sd = comp_struct(simdata_rec(
            m["name"], [0.0],
            [[float(v) for v in y]], species_names(m)))
        return multi_out(it, [sc(ok), sd])

    def sbiofit741(it, a):
        need("sbiofit", a, 5, 6)
        m = need_rec("sbiofit", a[0], ("model",), "مدل")
        try:
            t = np.asarray(as_array(a[1]), dtype=float) \
                .ravel()
            yv = np.asarray(as_array(a[2]), dtype=float) \
                .ravel()
        except Exception:
            err("sbiofit", "دادهٔ عددی لازم است")
        if t.size != yv.size or t.size < 2 \
                or np.any(np.diff(t) <= 0) or t[0] < 0:
            err("sbiofit", "زمان و داده هم‌اندازه و "
                           "صعودی باشند")
        pitems = cell_items(a[3])
        if pitems is not None:
            pnames = [text_arg("sbiofit", x, "نام پارامتر")
                      for x in pitems]
        else:
            pnames = [text_arg("sbiofit", a[3],
                               "نام پارامتر")]
        sname = text_arg("sbiofit", a[4], "نام گونه")
        params = param_dict(m)
        for pn in pnames:
            if pn not in params:
                err("sbiofit", f"پارامتر نیست: {pn}")
        if sname not in species_names(m):
            err("sbiofit", f"گونه نیست: {sname}")
        if len(a) == 6:
            guess_arr = np.asarray(as_array(a[5]),
                                   dtype=float).ravel()
            if guess_arr.size == 1 and len(pnames) > 1:
                guess_arr = np.repeat(guess_arr,
                                      len(pnames))
            if guess_arr.size != len(pnames):
                err("sbiofit",
                    "حدس نخست هم‌اندازهٔ پارامترها باشد")
            guesses = [float(x) for x in guess_arr]
        else:
            guesses = [params[pn] for pn in pnames]
        if any(g <= 0 for g in guesses):
            err("sbiofit", "حدس نخست مثبت باشد")
        stop = float(t[-1]) if t[-1] > 0 else 1.0

        def sse(logps):
            over = {pn: math.exp(lp)
                    for pn, lp in zip(pnames, logps)}
            _, data, names, *_ = simulate(
                "sbiofit", m, stop, (), (),
                output_times=[float(x) for x in t],
                hmax=stop / 250.0, param_over=over)
            j = names.index(sname)
            return sum((row[j] - yv[i]) ** 2
                       for i, row in enumerate(data))

        if len(pnames) == 1:
            p0 = guesses[0]
            lo, hi = math.log(p0 / 50.0), \
                math.log(p0 * 50.0)
            gr = (math.sqrt(5.0) - 1.0) / 2.0
            x1 = hi - gr * (hi - lo)
            x2 = lo + gr * (hi - lo)
            f1, f2 = sse([x1]), sse([x2])
            for _ in range(45):
                if f1 > f2:
                    lo, x1, f1 = x1, x2, f2
                    x2 = lo + gr * (hi - lo)
                    f2 = sse([x2])
                else:
                    hi, x2, f2 = x2, x1, f1
                    x1 = hi - gr * (hi - lo)
                    f1 = sse([x1])
            log_est = [(lo + hi) / 2.0]
        else:
            # Nelder-Mead in log space
            n = len(pnames)
            x0 = [math.log(g) for g in guesses]
            simplex = [list(x0)]
            for i in range(n):
                x = list(x0)
                x[i] += 0.25
                simplex.append(x)
            vals = [sse(x) for x in simplex]
            for _ in range(300):
                order = sorted(range(n + 1),
                               key=lambda i: vals[i])
                simplex = [simplex[i] for i in order]
                vals = [vals[i] for i in order]
                if max(abs(vals[i] - vals[0])
                       for i in range(1, n + 1)) < 1e-14:
                    break
                cent = [sum(simplex[i][j]
                            for i in range(n)) / n
                        for j in range(n)]
                xr = [cent[j] + (cent[j]
                                 - simplex[n][j])
                      for j in range(n)]
                fr = sse(xr)
                if fr < vals[0]:
                    xe = [cent[j] + 2 * (cent[j]
                                         - simplex[n][j])
                          for j in range(n)]
                    fe = sse(xe)
                    simplex[n], vals[n] = (xe, fe) \
                        if fe < fr else (xr, fr)
                elif fr < vals[n - 1]:
                    simplex[n], vals[n] = xr, fr
                else:
                    xc = [cent[j] + 0.5 * (simplex[n][j]
                                           - cent[j])
                          for j in range(n)]
                    fc = sse(xc)
                    if fc < vals[n]:
                        simplex[n], vals[n] = xc, fc
                    else:
                        for i in range(1, n + 1):
                            simplex[i] = [
                                simplex[0][j]
                                + 0.5 * (simplex[i][j]
                                         - simplex[0][j])
                                for j in range(n)]
                            vals[i] = sse(simplex[i])
            best = min(range(n + 1), key=lambda i: vals[i])
            log_est = simplex[best]
        estimates = [math.exp(x) for x in log_est]
        result = struct(
            ["ParameterName", "SpeciesName", "Estimate",
             "SSE", "InitialGuess"],
            {"ParameterName": pnames[0]
             if len(pnames) == 1 else cell_col(pnames),
             "SpeciesName": sname,
             "Estimate": sc(estimates[0])
             if len(estimates) == 1
             else col(estimates),
             "SSE": sc(sse(log_est)),
             "InitialGuess": sc(guesses[0])
             if len(guesses) == 1 else col(guesses)})
        info = struct(
            ["ParameterNames", "Estimates", "SSE",
             "SpeciesName"],
            {"ParameterNames": cell_col(pnames),
             "Estimates": col(estimates),
             "SSE": sc(sse(log_est)),
             "SpeciesName": sname})
        try:
            nout = it._nout_stack[-1]
        except Exception:
            nout = 1
        if nout <= 1:
            return result
        return multi_out(it, [result, info])

    def sbioensemblerun741(it, a):
        need("sbioensemblerun", a, 2)
        m = need_rec("sbioensemblerun", a[0], ("model",),
                     "مدل")
        # numeric second argument: nRuns (SSA ensembles)
        if len(a) == 2 and text_of(a[1]) is None \
                and cell_items(a[1]) is None \
                and rec_of(a[1]) is None:
            nruns = int(scalar("sbioensemblerun", a[1],
                               "nRuns"))
            if nruns < 1:
                err("sbioensemblerun", "nRuns مثبت باشد")
            cs = dict(m["configsets"][m["active_cs"]])
            out = []
            for _ in range(nruns):
                times, data, names, sens = run_model(
                    "sbioensemblerun", m, cs, [], [])
                out.append(comp_struct(simdata_rec(
                    m["name"], times, data, names, sens)))
            return cell_col(out)
        cs = dict(m["configsets"][m["active_cs"]])
        doses, runs = [], []
        for v in a[1:]:
            items = cell_items(v)
            if items is not None:
                for x in items:
                    r = rec_of(x)
                    if r is not None \
                            and r["kind"] == "variant":
                        runs.append(r["content"])
                    elif r is not None \
                            and r["kind"] == "dose":
                        doses.append(r)
                    else:
                        err("sbioensemblerun",
                            "سلول واریانت لازم است")
                continue
            r = rec_of(v)
            if r is not None and r["kind"] == "configset":
                cs = read_cs_snapshot(v, r)
            elif r is not None and r["kind"] == "dose":
                doses.append(r)
            elif r is not None and r["kind"] == "variant":
                runs.append(r["content"])
            else:
                err("sbioensemblerun",
                    "ورودی نامجاز است")
        if not runs:
            err("sbioensemblerun",
                "دست‌کم یک واریانت لازم است")
        out = []
        for content in runs:
            times, data, names, sens = run_model(
                "sbioensemblerun", m, cs, doses, content)
            out.append(comp_struct(simdata_rec(
                m["name"], times, data, names, sens)))
        return cell_col(out)

    def sbioensemblestats741(it, a):
        need("sbioensemblestats", a, 1, 1)
        items = cell_items(a[0])
        if items is None:
            r = rec_of(a[0], ("simdata",))
            items = [a[0]] if r is not None else None
        if not items:
            err("sbioensemblestats",
                "سلول SimData لازم است")
        recs = [need_rec("sbioensemblestats", x,
                         ("simdata",), "SimData")
                for x in items]
        names = recs[0]["names"]
        for r in recs:
            if r["names"] != names \
                    or len(r["time"]) != len(recs[0]["time"]):
                err("sbioensemblestats",
                    "SimDataها هم‌شکل باشند")
        arr = np.asarray([r["data"] for r in recs],
                         dtype=float)
        std = arr.std(axis=0, ddof=1) if len(recs) > 1 \
            else np.zeros_like(arr[0])
        return struct(
            ["Time", "DataNames", "Mean", "Std", "Min",
             "Max", "Count"],
            {"Time": col(recs[0]["time"]),
             "DataNames": cell_col(names),
             "Mean": arr.mean(axis=0), "Std": std,
             "Min": arr.min(axis=0),
             "Max": arr.max(axis=0),
             "Count": sc(len(recs))})

    def sbioaccelerate741(it, a):
        need("sbioaccelerate", a, 1, 1)
        m = need_rec("sbioaccelerate", a[0], ("model",),
                     "مدل")
        m["accelerated"] = 1
        return model_struct(m)

    # ---------- serialization / files ----------
    def model_to_dict(m):
        def comp(rec, keys):
            return {k: rec.get(k) for k in keys}
        return {
            "format": "taraz-sbio-741", "name": m["name"],
            "accelerated": m["accelerated"],
            "compartments": [comp(c, ("name", "capacity",
                                      "units"))
                             for c in m["compartments"]],
            "species": [comp(s, ("name", "comp", "init",
                                 "units"))
                        for s in m["species"]],
            "params": [comp(p, ("name", "value", "units"))
                       for p in m["params"]],
            "reactions": [{
                "name": r["name"], "str": r["str"],
                "react": r["react"], "prod": r["prod"],
                "rev": r["rev"], "rate": r["rate"],
                "active": r.get("active", True),
                "kineticlaw": (
                    {"law_name": kl["law_name"],
                     "param_names": kl["param_names"],
                     "params": [comp(p, ("name", "value",
                                         "units"))
                                for p in kl.get("params",
                                                [])]}
                    if (kl := S["objs"].get(
                        r.get("kineticlaw_id"))) else None),
            } for r in m["reactions"]],
            "events": [comp(e, ("name", "trigger",
                                "actions"))
                       for e in m["events"]],
            "observables": [comp(o, ("name", "expr"))
                            for o in m["observables"]],
            "rules": [comp(r, ("name", "rule_str",
                               "rule_type", "target",
                               "expr"))
                      for r in m["rules"]],
            "variants": [{"name": v["name"],
                          "content": [list(c) for c in
                                      v["content"]]}
                         for v in m["variants"].values()],
            "doses": [comp(d, ("name", "dose_type",
                               "target", "amount", "time",
                               "rate", "interval",
                               "repeat"))
                      for d in m["doses"].values()],
            "configsets": [{
                "name": c["name"],
                "StopTime": c["StopTime"],
                "SolverType": c["SolverType"],
                "explicit_solver": c.get(
                    "explicit_solver", False),
                "sensitivity": c.get("sensitivity", False),
            } for c in m["configsets"].values()],
            "active_cs": m["active_cs"],
        }

    def model_from_dict(d):
        m = new_model(d["name"])
        m["accelerated"] = d.get("accelerated", 0)
        for c in d.get("compartments", []):
            rec = new_rec("compartment", c["name"],
                          capacity=c["capacity"],
                          units=c.get("units", ""),
                          constant=True)
            rec["model_id"] = m["id"]
            m["compartments"].append(rec)
        for s in d.get("species", []):
            rec = new_rec("species", s["name"],
                          comp=s["comp"], init=s["init"],
                          units=s.get("units", ""),
                          constant=False)
            rec["model_id"] = m["id"]
            m["species"].append(rec)
        for p in d.get("params", []):
            rec = new_rec("parameter", p["name"],
                          value=p["value"],
                          units=p.get("units", ""),
                          constant=True)
            rec["model_id"] = m["id"]
            m["params"].append(rec)
        for r in d.get("reactions", []):
            rec = new_rec(
                "reaction", r["name"], str=r["str"],
                react={k: float(v) for k, v in
                       r["react"].items()},
                prod={k: float(v) for k, v in
                      r["prod"].items()},
                rev=r["rev"], rate=r["rate"],
                kineticlaw_id=None,
                active=r.get("active", True))
            rec["model_id"] = m["id"]
            m["reactions"].append(rec)
            kl = r.get("kineticlaw")
            if kl:
                krec = new_rec(
                    "kineticlaw", "",
                    law_name=kl["law_name"],
                    param_names=list(kl["param_names"]),
                    params=[], parent_name=r["name"],
                    reaction_id=rec["id"])
                krec["model_id"] = m["id"]
                for p in kl.get("params", []):
                    prec = new_rec(
                        "parameter", p["name"],
                        value=p["value"],
                        units=p.get("units", ""),
                        constant=True)
                    prec["model_id"] = m["id"]
                    krec["params"].append(prec)
                rec["kineticlaw_id"] = krec["id"]
        for e in d.get("events", []):
            rec = new_rec("event", e["name"],
                          trigger=e["trigger"],
                          actions=list(e["actions"]),
                          active=True)
            rec["model_id"] = m["id"]
            m["events"].append(rec)
        for o in d.get("observables", []):
            rec = new_rec("observable", o["name"],
                          expr=o["expr"])
            rec["model_id"] = m["id"]
            m["observables"].append(rec)
        for r in d.get("rules", []):
            rec = new_rec("rule", r["name"],
                          rule_str=r["rule_str"],
                          rule_type=r["rule_type"],
                          target=r["target"],
                          expr=r["expr"], active=True)
            rec["model_id"] = m["id"]
            m["rules"].append(rec)
        for v in d.get("variants", []):
            rec = new_variant(
                v["name"],
                [tuple(c) for c in v["content"]])
            rec["model_id"] = m["id"]
            m["variants"][v["name"]] = rec
        for dd in d.get("doses", []):
            rec = new_rec(
                "dose", dd["name"],
                dose_type=dd["dose_type"],
                target=dd["target"], amount=dd["amount"],
                time=dd["time"], rate=dd["rate"],
                interval=dd["interval"],
                repeat=dd["repeat"], active=True)
            rec["model_id"] = m["id"]
            m["doses"][dd["name"]] = rec
        if d.get("configsets"):
            m["configsets"] = {}
            for c in d["configsets"]:
                rec = new_configset(
                    c["name"], c["StopTime"],
                    c["SolverType"], model=m,
                    explicit=c.get("explicit_solver",
                                   False))
                rec["sensitivity"] = c.get("sensitivity",
                                           False)
                m["configsets"][c["name"]] = rec
            m["active_cs"] = d.get("active_cs", "default")
            if m["active_cs"] not in m["configsets"]:
                m["active_cs"] = next(
                    iter(m["configsets"]))
            m["configsets"][m["active_cs"]]["active"] = \
                True
        return m

    def sbml_text(m):
        d = model_to_dict(m)
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<sbml xmlns="http://www.sbml.org/sbml/'
                 'level3/version1/core" level="3" '
                 'version="1">',
                 f'  <model id="{xml_escape(m["name"])}" '
                 f'name="{xml_escape(m["name"])}">',
                 '    <annotation><taraz>'
                 + xml_escape(json.dumps(d))
                 + '</taraz></annotation>',
                 '    <listOfCompartments>']
        for c in m["compartments"]:
            lines.append(
                f'      <compartment id="{c["name"]}" '
                f'size="{c["capacity"]:g}" '
                'constant="true"/>')
        lines.append('    </listOfCompartments>')
        lines.append('    <listOfSpecies>')
        for s in m["species"]:
            lines.append(
                f'      <species id="{s["name"]}" '
                f'compartment="{s["comp"]}" '
                f'initialAmount="{s["init"]:g}" '
                'hasOnlySubstanceUnits="true" '
                'boundaryCondition="false" '
                'constant="false"/>')
        lines.append('    </listOfSpecies>')
        lines.append('    <listOfParameters>')
        for p in m["params"]:
            lines.append(
                f'      <parameter id="{p["name"]}" '
                f'value="{p["value"]:g}" '
                'constant="true"/>')
        lines.append('    </listOfParameters>')
        lines.append('    <listOfReactions>')
        for r in m["reactions"]:
            lines.append(
                f'      <reaction id="{r["name"]}" '
                f'reversible="'
                f'{"true" if r["rev"] else "false"}" '
                'fast="false">')
            lines.append('        <listOfReactants>')
            for sp, coef in r["react"].items():
                lines.append(
                    '          <speciesReference '
                    f'species="{sp}" '
                    f'stoichiometry="{coef:g}" '
                    'constant="true"/>')
            lines.append('        </listOfReactants>')
            lines.append('        <listOfProducts>')
            for sp, coef in r["prod"].items():
                lines.append(
                    '          <speciesReference '
                    f'species="{sp}" '
                    f'stoichiometry="{coef:g}" '
                    'constant="true"/>')
            lines.append('        </listOfProducts>')
            if r["rate"]:
                lines.append(
                    '        <kineticLaw><math xmlns='
                    '"http://www.w3.org/1998/Math/MathML">'
                    f'<ci>{xml_escape(r["rate"])}</ci>'
                    '</math></kineticLaw>')
            lines.append('      </reaction>')
        lines.append('    </listOfReactions>')
        lines.append('  </model>')
        lines.append('</sbml>')
        return "\n".join(lines) + "\n"

    def sbioexport741(it, a):
        need("sbioexport", a, 1, 2)
        m = need_rec("sbioexport", a[0], ("model",),
                     "مدل")
        fname = text_arg("sbioexport", a[1], "نام فایل") \
            if len(a) == 2 else m["name"]
        path = fname if "." in os.path.basename(fname) \
            else fname + ".xml"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(sbml_text(m))
        return fname

    def mathml_expr(elem):
        tag = elem.tag.split("}")[-1]
        if tag == "ci":
            return (elem.text or "").strip()
        if tag == "cn":
            return (elem.text or "0").strip()
        if tag == "apply":
            kids = list(elem)
            if not kids:
                return "0"
            op = kids[0].tag.split("}")[-1]
            args = [mathml_expr(k) for k in kids[1:]]
            sym = {"times": "*", "divide": "/",
                   "plus": "+", "minus": "-",
                   "power": "^"}.get(op)
            if sym and len(args) >= 2:
                return "(" + sym.join(args) + ")"
            if op == "minus" and len(args) == 1:
                return f"(-{args[0]})"
            return args[0] if args else "0"
        return "0"

    def parse_sbml(path):
        tree = ET.parse(path)
        root = tree.getroot()

        def local(tag):
            return tag.split("}")[-1]

        for elem in root.iter():
            if local(elem.tag) == "taraz" and elem.text:
                try:
                    d = json.loads(elem.text)
                    if d.get("format") == "taraz-sbio-741":
                        return model_from_dict(d)
                except Exception:
                    pass
        model_elem = None
        for elem in root.iter():
            if local(elem.tag) == "model":
                model_elem = elem
                break
        if model_elem is None:
            err("sbioimport", "فایل SBML مدل ندارد")
        d = {"name": model_elem.get("name")
             or model_elem.get("id") or "imported",
             "compartments": [], "species": [],
             "params": [], "reactions": []}
        for elem in model_elem.iter():
            tag = local(elem.tag)
            if tag == "compartment":
                d["compartments"].append({
                    "name": elem.get("id"),
                    "capacity": float(
                        elem.get("size", "1") or 1),
                    "units": ""})
            elif tag == "species":
                d["species"].append({
                    "name": elem.get("id"),
                    "comp": elem.get("compartment"),
                    "init": float(
                        elem.get("initialAmount",
                                 elem.get(
                                     "initialConcentration",
                                     "0")) or 0),
                    "units": ""})
            elif tag == "parameter":
                d["params"].append({
                    "name": elem.get("id"),
                    "value": float(
                        elem.get("value", "0") or 0),
                    "units": ""})
        for elem in model_elem.iter():
            if local(elem.tag) != "reaction":
                continue
            react, prod, rate = {}, {}, None
            for sub in elem.iter():
                stag = local(sub.tag)
                if stag == "speciesReference":
                    # parent list decides the side; the
                    # walk order is reactants then
                    # products in valid SBML
                    pass
            for child in elem:
                ctag = local(child.tag)
                if ctag in ("listOfReactants",
                            "listOfProducts"):
                    target = react if ctag == \
                        "listOfReactants" else prod
                    for ref in child:
                        target[ref.get("species")] = float(
                            ref.get("stoichiometry", "1")
                            or 1)
                elif ctag == "kineticLaw":
                    for sub in child.iter():
                        if local(sub.tag) == "apply":
                            rate = mathml_expr(sub)
                            break
            lhs = " + ".join(react) or "null"
            rhs = " + ".join(prod) or "null"
            rev = elem.get("reversible") == "true"
            d["reactions"].append({
                "name": elem.get("id") or
                f"reaction{len(d['reactions']) + 1}",
                "str": lhs + (" <-> " if rev else " -> ")
                + rhs,
                "react": react, "prod": prod,
                "rev": 1 if rev else 0, "rate": rate,
                "active": True, "kineticlaw": None})
        return model_from_dict(d)

    def sbioimport741(it, a):
        need("sbioimport", a, 1, 1)
        fname = text_arg("sbioimport", a[0], "نام فایل")
        for path in (fname, fname + ".xml"):
            if os.path.isfile(path):
                return model_struct(parse_sbml(path))
        err("sbioimport", f"فایل صادرشده نیست: {fname}")

    def project_path(fname):
        return fname if fname.lower().endswith(".sbproj") \
            else fname + ".sbproj"

    def sbiosaveproject741(it, a):
        need("sbiosaveproject", a, 2, 2)
        fname = text_arg("sbiosaveproject", a[0],
                         "نام فایل")
        m = need_rec("sbiosaveproject", a[1], ("model",),
                     "مدل")
        with open(project_path(fname), "w",
                  encoding="utf-8") as fh:
            json.dump(model_to_dict(m), fh,
                      ensure_ascii=False)
        return fname

    def sbioloadproject741(it, a):
        need("sbioloadproject", a, 1, 2)
        fname = text_arg("sbioloadproject", a[0],
                         "نام فایل")
        for path in (fname, project_path(fname)):
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as fh:
                    d = json.load(fh)
                return model_struct(model_from_dict(d))
        err("sbioloadproject", f"پروژه نیست: {fname}")

    # ---------- createSimFunction / sbiodiff / plot --
    def name_list(name, v, what):
        items = cell_items(v)
        if items is not None:
            return [text_arg(name, x, what) for x in items]
        t = text_of(v)
        if t is not None:
            return [t] if t else []
        try:
            arr = np.asarray(as_array(v), dtype=float)
            if arr.size == 0:
                return []
        except Exception:
            pass
        err(name, f"{what} متن یا سلول متن باشد")

    def create_sim_function741(it, a):
        need("createSimFunction", a, 4, 5)
        m = need_rec("createSimFunction", a[0],
                     ("model",), "مدل")
        params = name_list("createSimFunction", a[1],
                           "params")
        observables = name_list("createSimFunction", a[2],
                                "observables")
        dosed = name_list("createSimFunction", a[3],
                          "dosed")
        known_params = set(param_dict(m))
        for p in params:
            base = p.split(".")[-1]
            if base not in known_params:
                err("createSimFunction",
                    f"پارامتر نیست: {p}")
        known_out = set(species_names(m)) | {
            o["name"] for o in m["observables"]}
        for o in observables:
            if o not in known_out:
                err("createSimFunction",
                    f"مشاهده‌پذیر نیست: {o}")
        rec = new_rec("simfunction", m["name"],
                      params=params,
                      observables=observables,
                      dosed=dosed, model_id=m["id"])
        return comp_struct(rec)

    def sbiodiff741(it, a):
        need("sbiodiff", a, 2, 2)
        m1 = need_rec("sbiodiff", a[0], ("model",), "مدل")
        m2 = need_rec("sbiodiff", a[1], ("model",), "مدل")
        rows = []

        def add(cls, src, tgt, prop, sv, tv):
            rows.append({"Class": cls, "Source": src,
                         "Target": tgt, "Property": prop,
                         "SourceValue": str(sv),
                         "TargetValue": str(tv)})

        if m1["name"] != m2["name"]:
            add("Model", m1["name"], m2["name"], "Name",
                m1["name"], m2["name"])
        specs = [
            ("Compartment", m1["compartments"],
             m2["compartments"], "capacity"),
            ("Species", m1["species"], m2["species"],
             "init"),
            ("Parameter", m1["params"], m2["params"],
             "value"),
            ("Reaction", m1["reactions"], m2["reactions"],
             "str"),
        ]
        for cls, left, right, prop in specs:
            lmap = {r["name"]: r for r in left}
            rmap = {r["name"]: r for r in right}
            for nm in sorted(set(lmap) | set(rmap)):
                if nm not in rmap:
                    add(cls, nm, "", "Presence",
                        "present", "absent")
                elif nm not in lmap:
                    add(cls, "", nm, "Presence",
                        "absent", "present")
                elif lmap[nm][prop] != rmap[nm][prop]:
                    add(cls, nm, nm, prop,
                        lmap[nm][prop], rmap[nm][prop])
                if cls == "Reaction" and nm in lmap \
                        and nm in rmap and \
                        (lmap[nm]["rate"] or "") != \
                        (rmap[nm]["rate"] or ""):
                    add(cls, nm, nm, "ReactionRate",
                        lmap[nm]["rate"] or "",
                        rmap[nm]["rate"] or "")
        rec = new_rec("diffresults", m1["name"], rows=rows)
        return comp_struct(rec)

    def sbioplot741(it, a):
        need("sbioplot", a, 1, 1)
        items = cell_items(a[0])
        recs = []
        if items is not None:
            recs = [need_rec("sbioplot", x, ("simdata",),
                             "SimData") for x in items]
        else:
            recs = [need_rec("sbioplot", a[0],
                             ("simdata",), "SimData")]
        for rec in recs:
            ORIG["plot"](it, [col(rec["time"]),
                              np.asarray(rec["data"],
                                         dtype=float)])
        return struct(
            ["Name", "Type", "DataNames", "Count"],
            {"Name": recs[0]["name"], "Type": "sbioplot",
             "DataNames": cell_col(recs[0]["names"]),
             "Count": sc(len(recs))})

    # ---------- copy / delete / generic surface -------
    def copyobj741(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            if rec["kind"] == "model":
                return model_struct(model_from_dict(
                    model_to_dict(rec)))
            if rec["kind"] in ("variant", "dose",
                               "configset"):
                clone = copy.deepcopy(
                    {k: v for k, v in rec.items()
                     if k not in ("struct",)})
                clone["id"] = new_id()
                clone["struct"] = None
                clone["model_id"] = None
                S["objs"][clone["id"]] = clone
                return comp_struct(clone)
            err("copyobj",
                "کپی این جزء پشتیبانی نمی‌شود")
        return ORIG["copyobj"](it, a)

    def delete741(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            if rec["kind"] == "model":
                rec["deleted"] = True
                return empty()
            m = model_of(rec)
            if m is not None:
                pools = {
                    "compartment": "compartments",
                    "species": "species",
                    "parameter": "params",
                    "reaction": "reactions",
                    "event": "events",
                    "observable": "observables",
                    "rule": "rules",
                }
                if rec["kind"] in pools:
                    attr = pools[rec["kind"]]
                    m[attr] = [r for r in m[attr]
                               if r["id"] != rec["id"]]
                elif rec["kind"] == "variant":
                    m["variants"].pop(rec["name"], None)
                elif rec["kind"] == "dose":
                    m["doses"].pop(rec["name"], None)
                elif rec["kind"] == "configset":
                    if rec["name"] == m["active_cs"]:
                        err("delete",
                            "پیکربندی فعال حذف نمی‌شود")
                    m["configsets"].pop(rec["name"], None)
                refresh_model(m)
            rec["deleted"] = True
            return empty()
        return ORIG["delete"](it, a)

    def object_class(v):
        if is_struct(v) and v.size == 1:
            t = text_of(v.data[0][0].get("Type", ""))
            if t == "sbioroot":
                return "SimBiology.Root"
            if t == "sbioplot":
                return None
        rec = rec_of(v)
        if rec is None:
            return None
        if rec["kind"] == "dose":
            return "SimBiology.ScheduleDose" \
                if rec["dose_type"] == "schedule" \
                else "SimBiology.RepeatDose"
        return CLASS_OF.get(rec["kind"])

    PROPS = {
        "model": MODEL_FIELDS,
        "compartment": FIELDS["compartment"],
        "species": FIELDS["species"],
        "parameter": FIELDS["parameter"],
        "reaction": FIELDS["reaction"],
        "event": FIELDS["event"],
        "observable": FIELDS["observable"],
        "rule": FIELDS["rule"],
        "kineticlaw": FIELDS["kineticlaw"],
        "variant": FIELDS["variant"],
        "dose": FIELDS["dose"],
        "configset": FIELDS["configset"],
        "simdata": FIELDS["simdata"],
        "simfunction": FIELDS["simfunction"],
        "diffresults": FIELDS["diffresults"],
    }
    WRITABLE = {
        "model": {"Name"},
        "compartment": {"Name", "Capacity",
                        "CapacityUnits",
                        "ConstantCapacity"},
        "species": {"Name", "InitialAmount",
                    "InitialAmountUnits",
                    "ConstantAmount"},
        "parameter": {"Name", "Value", "ValueUnits",
                      "Constant"},
        "reaction": {"Name", "ReactionRate", "Active"},
        "event": {"Name", "Trigger", "Actions",
                  "Active"},
        "observable": {"Name", "Expression"},
        "rule": {"Name", "Rule", "RuleType", "Active"},
        "kineticlaw": {"KineticLawName",
                       "ParameterVariableNames"},
        "variant": {"Name", "Active"},
        "dose": {"Name", "TargetName", "Amount", "Time",
                 "Rate", "Interval", "RepeatCount",
                 "Active"},
        "configset": {"Name", "StopTime", "SolverType",
                      "Active", "SensitivityAnalysis"},
        "simdata": set(),
        "simfunction": set(),
        "diffresults": set(),
    }

    def class741(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa741(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return lg(name.strip() == oc)
        return ORIG["isa"](it, a)

    def isobject741(it, a):
        if a and object_class(a[0]):
            return lg(True)
        return ORIG["isobject"](it, a)

    def properties741(it, a):
        if len(a) == 1:
            rec = rec_of(a[0])
            if rec is not None:
                return cell_col(PROPS[rec["kind"]])
            t = text_of(a[0])
            if t is not None:
                for kind, cls in CLASS_OF.items():
                    if t.strip() == cls and kind in PROPS:
                        return cell_col(PROPS[kind])
        return ORIG["properties"](it, a)

    def methods741(it, a):
        if len(a) == 1:
            rec = rec_of(a[0])
            if rec is not None:
                return cell_col(
                    list(METHODS[rec["kind"]]))
            t = text_of(a[0])
            if t is not None:
                for kind, cls in CLASS_OF.items():
                    if t.strip() == cls and kind in METHODS:
                        return cell_col(
                            list(METHODS[kind]))
        return ORIG["methods"](it, a)

    def isvalid741(it, a):
        if a and rec_of(a[0]) is not None:
            return lg(not rec_of(a[0]).get("deleted",
                                           False))
        return ORIG["isvalid"](it, a)

    def prop_values(rec):
        obj = comp_struct(rec) if rec["kind"] != "model" \
            else model_struct(rec)
        d = obj.data[0][0]
        return {k: d[k] for k in PROPS[rec["kind"]]
                if k in d}

    def get741(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            vals = prop_values(rec)
            if len(a) == 1:
                fields = list(vals)
                return StructArray(fields, [[vals]])
            t = text_of(a[1])
            if t is None or t not in vals:
                err("get", f"ویژگی '{t}' نیست")
            return vals[t]
        return ORIG["get"](it, a)

    def apply_prop(rec, prop, val):
        """Write a documented property into the mirror."""
        kind = rec["kind"]
        m = model_of(rec)
        if prop == "Name":
            name = text_arg("set", val, "Name")
            old = rec["name"]
            if m is not None and kind in (
                    "variant", "dose", "configset"):
                pool = {"variant": m["variants"],
                        "dose": m["doses"],
                        "configset": m["configsets"]}[kind]
                if old in pool:
                    del pool[old]
                    pool[name] = rec
                if kind == "configset" \
                        and m["active_cs"] == old:
                    m["active_cs"] = name
            if kind == "species" and m is not None:
                for r in m["reactions"]:
                    for side in ("react", "prod"):
                        if old in r[side]:
                            r[side][name] = \
                                r[side].pop(old)
                    if r["rate"]:
                        r["rate"] = re.sub(
                            rf"\b{re.escape(old)}\b", name,
                            r["rate"])
                for d in m["doses"].values():
                    if d["target"] == old:
                        d["target"] = name
            rec["name"] = name
        elif kind == "compartment" and prop == "Capacity":
            cap = scalar("set", val, prop)
            if cap <= 0:
                err("set", "Capacity مثبت باشد")
            rec["capacity"] = cap
        elif kind == "species" \
                and prop == "InitialAmount":
            init = scalar("set", val, prop)
            if init < 0:
                err("set", "InitialAmount نامنفی باشد")
            rec["init"] = init
        elif kind == "parameter" and prop == "Value":
            rec["value"] = scalar("set", val, prop)
        elif kind == "reaction" \
                and prop == "ReactionRate":
            rate = text_arg("set", val, prop)
            if m is not None:
                allowed = set(species_names(m)) \
                    | set(param_dict(m)) | {"time"}
                compile_expr("set", rate, allowed)
            rec["rate"] = rate
        elif kind == "event" and prop == "Trigger":
            rec["trigger"] = text_arg("set", val, prop)
        elif kind == "event" and prop == "Actions":
            items = cell_items(val)
            if items is None:
                t = text_of(val)
                items = [t] if t is not None else None
            if not items or any(text_of(x) is None
                                for x in items):
                err("set", "Actions سلول متنی باشد")
            rec["actions"] = [text_of(x) for x in items]
        elif kind == "observable" \
                and prop == "Expression":
            expr = text_arg("set", val, prop)
            if m is not None:
                allowed = set(species_names(m)) \
                    | set(param_dict(m)) | {"time"}
                compile_expr("set", expr, allowed)
            rec["expr"] = expr
        elif kind == "rule" and prop == "Rule":
            rule_str = text_arg("set", val, prop)
            if "=" not in rule_str:
                err("set", "قاعده باید '=' داشته باشد")
            lhs, rhs = rule_str.split("=", 1)
            rec["rule_str"] = rule_str
            rec["target"] = lhs.strip().split(".")[-1]
            rec["expr"] = rhs.strip()
        elif kind == "rule" and prop == "RuleType":
            rt = text_arg("set", val, prop)
            if rt not in ("initialAssignment",
                          "repeatedAssignment", "rate"):
                err("set", f"RuleType نامجاز: {rt}")
            rec["rule_type"] = rt
        elif kind == "kineticlaw" \
                and prop == "KineticLawName":
            law = text_arg("set", val, prop)
            if law != "MassAction":
                err("set",
                    "فقط 'MassAction' پشتیبانی می‌شود")
            rec["law_name"] = law
        elif kind == "kineticlaw" and prop == \
                "ParameterVariableNames":
            rec["param_names"] = name_list(
                "set", val, prop)
        elif kind == "dose" and prop == "TargetName":
            rec["target"] = text_arg("set", val, prop)
        elif kind == "dose" and prop in (
                "Amount", "Time", "Rate", "Interval",
                "RepeatCount"):
            v = scalar("set", val, prop)
            if v < 0:
                err("set", "ویژگی دوز نامنفی باشد")
            key = {"Amount": "amount", "Time": "time",
                   "Rate": "rate", "Interval": "interval",
                   "RepeatCount": "repeat"}[prop]
            rec[key] = int(v) \
                if prop == "RepeatCount" else v
        elif kind == "configset" and prop == "StopTime":
            v = scalar("set", val, prop)
            if not (0 < v <= 1e6):
                err("set", "StopTime مثبت باشد")
            rec["StopTime"] = v
        elif kind == "configset" \
                and prop == "SolverType":
            rec["SolverType"] = text_arg("set", val, prop)
            rec["explicit_solver"] = True
        elif kind == "configset" and prop == \
                "SensitivityAnalysis":
            rec["sensitivity"] = bool(
                scalar("set", val, prop))
        elif prop in ("CapacityUnits",
                      "InitialAmountUnits", "ValueUnits"):
            rec["units"] = text_arg("set", val, prop)
        elif prop in ("ConstantCapacity",
                      "ConstantAmount", "Constant",
                      "Active"):
            rec["constant" if prop != "Active"
                else "active"] = bool(
                    scalar("set", val, prop))
            if kind == "configset" and prop == "Active" \
                    and rec["active"] and m is not None:
                for c in m["configsets"].values():
                    c["active"] = c is rec
                m["active_cs"] = rec["name"]
        else:
            err("set", f"ویژگی '{prop}' نوشتنی نیست")
        if kind == "model":
            model_struct(rec)
        else:
            comp_struct(rec)
        if m is not None and kind != "model":
            refresh_model(m)

    def set741(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            if len(a) == 1:
                return cell_col(sorted(
                    WRITABLE[rec["kind"]]))
            if len(a) % 2 == 0:
                err("set", "جفت نام-مقدار لازم است")
            for i in range(1, len(a), 2):
                t = text_of(a[i])
                if t is None:
                    err("set", "نام ویژگی متن باشد")
                prop = t.strip()
                if prop not in WRITABLE[rec["kind"]]:
                    err("set",
                        f"ویژگی '{prop}' نوشتنی نیست")
                apply_prop(rec, prop, a[i + 1])
            return comp_struct(rec) \
                if rec["kind"] != "model" \
                else model_struct(rec)
        return ORIG["set"](it, a)

    def eq741(it, a):
        if len(a) == 2 and rec_of(a[0]) is not None \
                and rec_of(a[1]) is not None:
            return lg(id_of(a[0]) == id_of(a[1]))
        return ORIG["eq"](it, a)

    def ne741(it, a):
        if len(a) == 2 and rec_of(a[0]) is not None \
                and rec_of(a[1]) is not None:
            return lg(id_of(a[0]) != id_of(a[1]))
        return ORIG["ne"](it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        rec = rec_of(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        rec["struct"] = value
        if prop in METHODS.get(rec["kind"], ()):
            err(CLASS_OF.get(rec["kind"], rec["kind"]),
                f"روش '{prop}' فقط‌خواندنی است")
        if prop in WRITABLE.get(rec["kind"], set()):
            apply_prop(rec, prop, val)
            # the assigned variable keeps its own struct;
            # mirror the new field values into it
            fresh = comp_struct(rec) \
                if rec["kind"] != "model" \
                else model_struct(rec)
            set_fields(value, {
                k: fresh.data[0][0][k]
                for k in PROPS[rec["kind"]]
                if k in fresh.data[0][0]})
            rec["struct"] = value
            return value
        if prop in PROPS.get(rec["kind"], []):
            err(CLASS_OF.get(rec["kind"], rec["kind"]),
                f"ویژگی '{prop}' فقط‌خواندنی است")
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        if op in ("==", "~=") and rec_of(x) is not None \
                and rec_of(y) is not None:
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {
        "addkineticlaw": addkineticlaw741,
        "createSimFunction": create_sim_function741,
        "sbiodiff": sbiodiff741,
        "sbioplot": sbioplot741,
        "rmcontent": rmcontent741,
        "removedose": removedose741,
        "getsensmatrix": getsensmatrix741,
    }
    M741 = ("m=sbiomodel('m741'); "
            "c=addcompartment(m,'central',1); "
            "addspecies(c,'A',10); addspecies(c,'B',0); "
            "addparameter(m,'k',0.5); "
            "rx=addreaction(m,'A -> B',"
            "'ReactionRate','k*A'); ")
    HELP_NEW = {
        "addkineticlaw": (
            "kl = addkineticlaw(reactionObj,'MassAction')\n"
            "قانون سینتیک جرم‌اثر به واکنش می‌افزاید؛ "
            "ParameterVariableNames پارامتر نرخ است.\n"
            "مثال: " + M741
            + "kl=addkineticlaw(rx,'MassAction');"
              " kl.ParameterVariableNames={'k'};"
              " s=strcmp(kl.KineticLawName,"
              "'MassAction');"),
        "createSimFunction": (
            "F = createSimFunction(model,params,"
            "observables,dosed)\n"
            "شیء SimFunction برای اسکن پارامتر می‌سازد.\n"
            "مثال: " + M741
            + "f=createSimFunction(m,{'k'},{'A'},[]);"
              " s=strcmp(class(f),"
              "'SimBiology.function.SimFunction');"),
        "sbiodiff": (
            "diffResults = sbiodiff(source,target)\n"
            "دو مدل SimBiology را مقایسه می‌کند.\n"
            "مثال: " + M741
            + "m2=copyobj(m); d=sbiodiff(m,m2);"
              " s=numel(d.Comparisons);"),
        "sbioplot": (
            "sbioplot(simData)\n"
            "نتایج شبیه‌سازی را رسم می‌کند.\n"
            "مثال: " + M741
            + "sd=sbiosimulate(m); s=sbioplot(sd).Count;"),
        "rmcontent": (
            "rmcontent(variantObj,index)\n"
            "محتوای واریانت را با شاخص حذف می‌کند.\n"
            "مثال: v=sbiovariant('fast',"
            "{'parameter','k','Value',1});"
            " v=rmcontent(v,1); s=numel(v.Content);"),
        "removedose": (
            "removedose(modelObj,doseName)\n"
            "دوز را از مدل حذف می‌کند.\n"
            "مثال: " + M741
            + "adddose(m,'bolus','schedule');"
              " removedose(m,'bolus');"
              " s=numel(m.Doses);"),
        "getsensmatrix": (
            "[t,R] = getsensmatrix(simData)\n"
            "ماتریس حساسیت محلی SimData را می‌دهد.\n"
            "مثال: " + M741
            + "cs=getconfigset(m);"
              " cs.SolverOptions.SensitivityAnalysis=1;"
              " sd=sbiosimulate(m,cs);"
              " [t,R]=getsensmatrix(sd); s=R(end,1);"),
    }
    OVERRIDES = {
        "sbiomodel": sbiomodel741,
        "sbioroot": sbioroot741,
        "addcompartment": addcompartment741,
        "addspecies": addspecies741,
        "addparameter": addparameter741,
        "addreaction": addreaction741,
        "addevent": addevent741,
        "addvariant": addvariant741,
        "adddose": adddose741,
        "addobservable": addobservable741,
        "addconfigset": addconfigset741,
        "getvariant": getvariant741,
        "getdose": getdose741,
        "getconfigset": getconfigset741,
        "sbioselect": sbioselect741,
        "sbiovariant": sbiovariant741,
        "sbiodose": sbiodose741,
        "sbioconfigset": sbioconfigset741,
        "sbiosimulate": sbiosimulate741,
        "sbiosteadystate": sbiosteadystate741,
        "sbiofit": sbiofit741,
        "sbioensemblerun": sbioensemblerun741,
        "sbioensemblestats": sbioensemblestats741,
        "sbioaccelerate": sbioaccelerate741,
        "sbioexport": sbioexport741,
        "sbioimport": sbioimport741,
        "sbioloadproject": sbioloadproject741,
        "sbiosaveproject": sbiosaveproject741,
        "addcontent": addcontent741,
        "selectbyname": selectbyname741,
        "addrule": addrule741,
        "copyobj": copyobj741,
        "delete": delete741,
        "commit": commit741,
        "class": class741,
        "isa": isa741,
        "isobject": isobject741,
        "properties": properties741,
        "methods": methods741,
        "get": get741,
        "set": set741,
        "isvalid": isvalid741,
        "eq": eq741,
        "ne": ne741,
    }
    HELP_FIX = {
        "addrule": (
            "ruleObj = addrule(modelObj,ruleString,"
            "ruleType)\n"
            "قاعدهٔ مدل SimBiology را می‌افزاید؛ روی FIS "
            "رفتار پیشین.\n"
            "مثال: " + M741
            + "r=addrule(m,'k = 2');"
              " s=strcmp(r.RuleType,"
              "'repeatedAssignment');"),
        "copyobj": (
            "copyObj = copyobj(obj)\n"
            "نسخهٔ مستقل مدل SimBiology را می‌سازد؛ روی "
            "ورودی دیگر رفتار پیشین.\n"
            "مثال: " + M741
            + "m2=copyobj(m);"
              " s=strcmp(class(m2),'SimBiology.Model');"),
        "delete": (
            "delete(obj)\n"
            "جزء یا مدل SimBiology را حذف می‌کند؛ روی "
            "ورودی دیگر رفتار پیشین.\n"
            "مثال: " + M741
            + "p=sbioselect(m,'Type','parameter',"
              "'Name','k'); delete(p);"
              " s=numel(m.Parameters);"),
        "commit": (
            "commit(variantObj)\n"
            "محتوای واریانت را در مدل پایدار می‌کند؛ روی "
            "اتصال رفتار پیشین.\n"
            "مثال: " + M741
            + "v=addvariant(m,'fast',"
              "{'parameter','k','Value',1}); commit(v);"
              " s=sbioselect(m,'Type','parameter',"
              "'Name','k').Value;"),
        "sbioexport": (
            "sbioexport(modelObj,fileName)\n"
            "مدل را در فایل SBML واقعی صادر می‌کند.\n"
            "مثال: " + M741
            + "sbioexport(m,'m741exp');"
              " s=exist('m741exp.xml','file');"),
        "sbiosaveproject": (
            "sbiosaveproject(fileName,modelObj)\n"
            "پروژهٔ SimBiology را در فایل .sbproj واقعی "
            "ذخیره می‌کند.\n"
            "مثال: " + M741
            + "sbiosaveproject('p741',m);"
              " s=exist('p741.sbproj','file');"),
    }

    out = {}
    for nm, fn in OVERRIDES.items():
        arity = ORIG_ARITY[nm]
        if nm in ("addrule", "commit"):
            arity = (-1, 1)
        if nm == "sbiofit":
            arity = (-1, 2)
        if nm == "getvariant":
            arity = (-1, 1)
        out[nm] = (fn, HELP_FIX.get(nm, ORIG_HELP[nm]),
                   arity, cat)
    for nm, fn in NEW.items():
        arity = (-1, 2) if nm == "getsensmatrix" \
            else (-1, 1)
        out[nm] = (fn, HELP_NEW[nm], arity, cat)
    return out
