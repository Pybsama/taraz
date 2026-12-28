"""گام ۷۳۸ — هستهٔ SimBiology Toolbox (لاین ۲).

نامزدها با grep در PHASES-fa.md و BACKLOG-fa.md و
فهرست fuzz*.md سنجیده شدند: Simulink Design Verifier
نام سادهٔ sldv* کمتر از بیست دارد و Polyspace و HDL
Verifier و Simulink PLC Coder نیز نام سادهٔ مستند غایب
دست‌کم بیست‌تایی نمی‌دهند و Simulink Real-Time و
Simulink Design Optimization و Model-Based Calibration
Toolbox و Embedded Coder APIشان تقریباً سراسر نقطه‌دار
است (slrealtime.* و sdo.* و mbc.* و coder.* که به
BUILTINS نمی‌رسند)؛ هر هشت صادقانه رد شدند و
SimBiology برگزیده شد که در هیچ فاز پیشین نیامده بود:
۳۰ نام سادهٔ مستند غایب پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۸۸۵
بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۳۰ است). قراردادها از صفحه‌های رسمی MathWorks
SimBiology خوانده شد: sbiomodel و addcompartment و
addspecies و addparameter و addreaction با رشتهٔ
واکنش 'A -> B' و 'null' و برگشت‌پذیر '<->' و
addevent با trigger و action و addvariant و sbiovariant
با محتوای {'parameter','k','Value',v} و addcontent و
sbiodose با 'schedule' و 'repeat' و TargetName و
Amount و Time و Rate و Interval و RepeatCount و
adddose و addobservable و addconfigset و sbioconfigset
با StopTime و SolverType و getvariant و getdose و
getconfigset و sbioselect با جفت‌های 'Type' و 'Name' و
sbiosimulate با خروجی SimData یا [t,x,names] و دوز و
واریانت و sbiosteadystate و sbiofit و sbioensemblerun
و sbioensemblestats و sbioaccelerate و sbioexport و
sbioimport و sbiosaveproject و sbioloadproject و
sbioroot و selectbyname. مدل واقعی SimBiology نیست:
رجیستری درون‌حافظه‌ای با انتگرال RK4 روی شبکهٔ خروجی
۵۱ نقطه‌ای و نرخ واکنش از عبارت ReactionRate یا
قانون جرم‌اثر پیش‌فرض است؛ مرزها در fuzz738-fa.md با
D1 تا D8 ثبت است و عددی ساخته نشد. نام‌های نقطه‌دار
SimBiology.Model و SimBiology.Scenarios ساخته نشدند و
نام موجودی override نمی‌شود (addrule و copyobj و
delete از آنِ جعبه‌ابزارهای دیگرند). سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""

import ast
import copy
import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "SimBiology"

    # registry: structs are value snapshots carrying an ID;
    # live state (models, components, projects) sits here
    S = {"objs": {}, "next": 1, "projects": {},
         "exports": {}}
    FUNCS = {"exp": math.exp, "log": math.log,
             "log10": math.log10, "sqrt": math.sqrt,
             "abs": abs, "min": min, "max": max,
             "sin": math.sin, "cos": math.cos,
             "tanh": math.tanh}
    TYPES = ("compartment", "species", "parameter",
             "reaction", "event", "variant", "dose",
             "observable", "configset")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def col(vals):
        return np.asarray(vals, dtype=float).reshape(-1, 1)

    def cell_col(items):
        return CellArray([[x] for x in items]) if items \
            else CellArray([])

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

    def rec_of(v):
        if isinstance(v, StructArray) and v.size == 1 \
                and "ID" in v.fields:
            try:
                i = int(np.asarray(v.data[0][0]["ID"],
                                   dtype=float).ravel()[0])
            except Exception:
                return None
            return S["objs"].get(i)
        return None

    def need_rec(name, v, kinds, what):
        r = rec_of(v)
        if r is None or r["kind"] not in kinds:
            err(name, f"{what} لازم است")
        return r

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
        return compile(tree, "<sbio>", "eval")

    def eval_code(code, ns):
        return float(eval(code, ns))

    # ---------- model records ----------
    def new_model(name):
        rec = {"kind": "model", "id": new_id(),
               "name": name, "compartments": [],
               "species": [], "params": [], "reactions": [],
               "events": [], "variants": {}, "doses": {},
               "observables": [], "configsets": {},
               "active_cs": None, "accelerated": 0}
        S["objs"][rec["id"]] = rec
        cs = new_configset("default", model=rec)
        rec["configsets"]["default"] = cs
        rec["active_cs"] = "default"
        return rec

    def new_configset(name, stop=10.0, solver="ode15s",
                      model=None):
        rec = {"kind": "configset", "id": new_id(),
               "name": name, "StopTime": float(stop),
               "SolverType": solver,
               "model_id": model["id"] if model else None}
        S["objs"][rec["id"]] = rec
        return rec

    def model_struct(m):
        return struct(
            ["ID", "Name", "Type", "Compartments",
             "Species", "Parameters", "Reactions",
             "Accelerated"],
            {"ID": sc(m["id"]), "Name": m["name"],
             "Type": "sbiomodel",
             "Compartments": cell_col(
                 [c["name"] for c in m["compartments"]]),
             "Species": cell_col(
                 [s["name"] for s in m["species"]]),
             "Parameters": cell_col(
                 [p["name"] for p in m["params"]]),
             "Reactions": cell_col(
                 [r["name"] for r in m["reactions"]]),
             "Accelerated": sc(m["accelerated"])})

    def comp_struct(kind, m, item, extra_fields,
                    extra):
        rec = {"kind": kind, "id": new_id(),
               "model_id": m["id"] if m else None,
               "item": item}
        S["objs"][rec["id"]] = rec
        item["_rec_id"] = rec["id"]
        d = {"ID": sc(rec["id"]), "Name": item["name"],
             "Type": kind}
        d.update(extra)
        return struct(["ID", "Name", "Type"]
                      + extra_fields, d)

    def find(items, name):
        for it in items:
            if it["name"] == name:
                return it
        return None

    def species_names(m):
        return [s["name"] for s in m["species"]]

    def param_dict(m):
        return {p["name"]: p["value"] for p in m["params"]}

    # ---------- constructors ----------
    def sbiomodel(it, a):
        need("sbiomodel", a, 0, 1)
        name = text_arg("sbiomodel", a[0], "نام مدل") \
            if a else "unnamed"
        return model_struct(new_model(name))

    def sbioroot(it, a):
        need("sbioroot", a, 0, 0)
        names = [r["name"] for r in S["objs"].values()
                 if r["kind"] == "model"]
        return struct(["Name", "Type", "Models"],
                      {"Name": "sbioroot",
                       "Type": "sbioroot",
                       "Models": cell_col(names)})

    def addcompartment(it, a):
        need("addcompartment", a, 2, 3)
        m = need_rec("addcompartment", a[0], ("model",),
                     "مدل")
        name = text_arg("addcompartment", a[1],
                        "نام محفظه")
        cap = scalar("addcompartment", a[2], "Capacity") \
            if len(a) == 3 else 1.0
        if cap <= 0:
            err("addcompartment", "Capacity مثبت باشد")
        if find(m["compartments"], name):
            err("addcompartment", f"محفظهٔ تکراری: {name}")
        item = {"name": name, "capacity": cap}
        m["compartments"].append(item)
        return comp_struct("compartment", m, item,
                           ["Capacity"],
                           {"Capacity": sc(cap)})

    def parent_model(name, v, kinds=("model",
                                     "compartment")):
        r = need_rec(name, v, kinds, "مدل یا محفظه")
        if r["kind"] == "model":
            return r, None
        return S["objs"][r["model_id"]], r["item"]

    def addspecies(it, a):
        need("addspecies", a, 2, 3)
        m, comp = parent_model("addspecies", a[0])
        if comp is None:
            if not m["compartments"]:
                err("addspecies",
                    "گونه باید در محفظه باشد؛ نخست "
                    "addcompartment")
            comp = m["compartments"][0]
        name = text_arg("addspecies", a[1], "نام گونه")
        init = scalar("addspecies", a[2],
                      "InitialAmount") if len(a) == 3 \
            else 0.0
        if init < 0:
            err("addspecies", "InitialAmount نامنفی باشد")
        if find(m["species"], name):
            err("addspecies", f"گونهٔ تکراری: {name}")
        item = {"name": name, "comp": comp["name"],
                "init": init}
        m["species"].append(item)
        return comp_struct(
            "species", m, item,
            ["InitialAmount", "Parent"],
            {"InitialAmount": sc(init),
             "Parent": comp["name"]})

    def addparameter(it, a):
        need("addparameter", a, 2, 3)
        r = need_rec("addparameter", a[0],
                     ("model", "reaction"), "مدل")
        m = r if r["kind"] == "model" \
            else S["objs"][r["model_id"]]
        name = text_arg("addparameter", a[1],
                        "نام پارامتر")
        val = scalar("addparameter", a[2], "Value") \
            if len(a) == 3 else 0.0
        if find(m["params"], name):
            err("addparameter", f"پارامتر تکراری: {name}")
        item = {"name": name, "value": val}
        m["params"].append(item)
        return comp_struct("parameter", m, item,
                           ["Value", "Constant"],
                           {"Value": sc(val),
                            "Constant": sc(1)})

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

    def addreaction(it, a):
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
        item = {"name": name, "str": rstr,
                "react": react, "prod": prod, "rev": rev,
                "rate": rate}
        m["reactions"].append(item)
        return comp_struct(
            "reaction", m, item,
            ["Reaction", "ReactionRate", "Reversible"],
            {"Reaction": rstr,
             "ReactionRate": rate or "",
             "Reversible": sc(rev)})

    def addevent(it, a):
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
        # trigger may use comparisons: rewrite to a
        # numeric 0/1 expression for the AST checker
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
        item = {"name": name, "trigger": trigger,
                "actions": acts}
        m["events"].append(item)
        return comp_struct("event", m, item,
                           ["Trigger", "Actions"],
                           {"Trigger": trigger,
                            "Actions": cell_col(acts)})

    def addobservable(it, a):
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
        item = {"name": name, "expr": expr}
        m["observables"].append(item)
        return comp_struct("observable", m, item,
                           ["Expression"],
                           {"Expression": expr})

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

    def variant_struct(rec):
        return struct(
            ["ID", "Name", "Type", "Active", "Content"],
            {"ID": sc(rec["id"]), "Name": rec["name"],
             "Type": "variant", "Active": sc(0),
             "Content": cell_col(
                 [f"{t} {n} {p} {v:g}"
                  for t, n, p, v in rec["content"]])})

    def new_variant(name, content):
        rec = {"kind": "variant", "id": new_id(),
               "name": name, "content": list(content),
               "model_id": None}
        S["objs"][rec["id"]] = rec
        return rec

    def sbiovariant(it, a):
        need("sbiovariant", a, 1, 2)
        name = text_arg("sbiovariant", a[0],
                        "نام واریانت")
        content = parse_content("sbiovariant", a[1]) \
            if len(a) == 2 else []
        return variant_struct(new_variant(name, content))

    def addcontent(it, a):
        need("addcontent", a, 2, 2)
        rec = need_rec("addcontent", a[0], ("variant",),
                       "واریانت")
        rec["content"].extend(
            parse_content("addcontent", a[1]))
        return variant_struct(rec)

    def addvariant(it, a):
        need("addvariant", a, 2, 3)
        m = need_rec("addvariant", a[0], ("model",),
                     "مدل")
        r = rec_of(a[1])
        if r is not None and r["kind"] == "variant":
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
        return variant_struct(rec)

    def dose_struct(rec):
        return struct(
            ["ID", "Name", "Type", "DoseType",
             "TargetName", "Amount", "Time", "Rate",
             "Interval", "RepeatCount"],
            {"ID": sc(rec["id"]), "Name": rec["name"],
             "Type": "dose", "DoseType": rec["dose_type"],
             "TargetName": rec["target"],
             "Amount": sc(rec["amount"]),
             "Time": sc(rec["time"]),
             "Rate": sc(rec["rate"]),
             "Interval": sc(rec["interval"]),
             "RepeatCount": sc(rec["repeat"])})

    def new_dose(name, dose_type):
        if dose_type not in ("schedule", "repeat"):
            err("sbiodose",
                "نوع دوز 'schedule' یا 'repeat' است")
        rec = {"kind": "dose", "id": new_id(),
               "name": name, "dose_type": dose_type,
               "target": "", "amount": 0.0, "time": 0.0,
               "rate": 0.0, "interval": 0.0, "repeat": 0,
               "model_id": None}
        S["objs"][rec["id"]] = rec
        return rec

    def read_dose_snapshot(name, v, rec):
        """Dose fields may be edited on the snapshot."""
        d = v.data[0][0]
        try:
            rec = dict(rec)
            rec["target"] = text_of(d["TargetName"]) or ""
            rec["amount"] = scalar(name, d["Amount"],
                                   "Amount")
            rec["time"] = scalar(name, d["Time"], "Time")
            rec["rate"] = scalar(name, d["Rate"], "Rate")
            rec["interval"] = scalar(name, d["Interval"],
                                     "Interval")
            rec["repeat"] = int(scalar(
                name, d["RepeatCount"], "RepeatCount"))
        except EvalError:
            raise
        except Exception:
            pass
        if rec["amount"] < 0 or rec["time"] < 0 \
                or rec["rate"] < 0 or rec["interval"] < 0 \
                or rec["repeat"] < 0:
            err(name, "ویژگی دوز نامنفی باشد")
        return rec

    def sbiodose(it, a):
        need("sbiodose", a, 1, 2)
        name = text_arg("sbiodose", a[0], "نام دوز")
        typ = text_arg("sbiodose", a[1], "نوع دوز") \
            if len(a) == 2 else "schedule"
        return dose_struct(new_dose(name, typ))

    def adddose(it, a):
        need("adddose", a, 2, 3)
        m = need_rec("adddose", a[0], ("model",), "مدل")
        r = rec_of(a[1])
        if r is not None and r["kind"] == "dose":
            if len(a) == 3:
                err("adddose", "ورودی سوم نامجاز است")
            rec = read_dose_snapshot("adddose", a[1], r)
            rec["id"] = r["id"]
        else:
            name = text_arg("adddose", a[1], "نام دوز")
            typ = text_arg("adddose", a[2], "نوع دوز") \
                if len(a) == 3 else "schedule"
            rec = new_dose(name, typ)
        if rec["name"] in m["doses"]:
            err("adddose", f"دوز تکراری: {rec['name']}")
        rec["model_id"] = m["id"]
        m["doses"][rec["name"]] = rec
        S["objs"][rec["id"]] = rec
        return dose_struct(rec)

    def configset_struct(rec):
        return struct(
            ["ID", "Name", "Type", "StopTime",
             "SolverType"],
            {"ID": sc(rec["id"]), "Name": rec["name"],
             "Type": "configset",
             "StopTime": sc(rec["StopTime"]),
             "SolverType": rec["SolverType"]})

    def read_cs_snapshot(name, v, rec):
        d = v.data[0][0]
        out = dict(rec)
        try:
            out["StopTime"] = scalar(name, d["StopTime"],
                                     "StopTime")
            out["SolverType"] = text_of(
                d["SolverType"]) or rec["SolverType"]
        except EvalError:
            raise
        except Exception:
            pass
        if not (0 < out["StopTime"] <= 1e6):
            err(name, "StopTime مثبت باشد")
        return out

    def sbioconfigset(it, a):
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
        return configset_struct(
            new_configset(name, stop, solver))

    def addconfigset(it, a):
        need("addconfigset", a, 1, 2)
        m = need_rec("addconfigset", a[0], ("model",),
                     "مدل")
        if len(a) == 2:
            r = rec_of(a[1])
            if r is not None and r["kind"] == "configset":
                rec = read_cs_snapshot("addconfigset",
                                       a[1], r)
                rec["id"] = r["id"]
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
        S["objs"][rec["id"]] = rec
        return configset_struct(rec)

    def getvariant(it, a):
        need("getvariant", a, 2, 2)
        m = need_rec("getvariant", a[0], ("model",),
                     "مدل")
        name = text_arg("getvariant", a[1],
                        "نام واریانت")
        if name not in m["variants"]:
            err("getvariant", f"واریانت نیست: {name}")
        return variant_struct(m["variants"][name])

    def getdose(it, a):
        need("getdose", a, 2, 2)
        m = need_rec("getdose", a[0], ("model",), "مدل")
        name = text_arg("getdose", a[1], "نام دوز")
        if name not in m["doses"]:
            err("getdose", f"دوز نیست: {name}")
        return dose_struct(m["doses"][name])

    def getconfigset(it, a):
        need("getconfigset", a, 1, 2)
        m = need_rec("getconfigset", a[0], ("model",),
                     "مدل")
        name = text_arg("getconfigset", a[1],
                        "نام پیکربندی") if len(a) == 2 \
            else m["active_cs"]
        if name not in m["configsets"]:
            err("getconfigset", f"پیکربندی نیست: {name}")
        return configset_struct(m["configsets"][name])

    def component_struct(m, typ, item):
        if typ == "compartment":
            return comp_struct(typ, m, item, ["Capacity"],
                               {"Capacity":
                                sc(item["capacity"])})
        if typ == "species":
            return comp_struct(
                typ, m, item, ["InitialAmount", "Parent"],
                {"InitialAmount": sc(item["init"]),
                 "Parent": item["comp"]})
        if typ == "parameter":
            return comp_struct(
                typ, m, item, ["Value", "Constant"],
                {"Value": sc(item["value"]),
                 "Constant": sc(1)})
        if typ == "reaction":
            return comp_struct(
                typ, m, item,
                ["Reaction", "ReactionRate", "Reversible"],
                {"Reaction": item["str"],
                 "ReactionRate": item["rate"] or "",
                 "Reversible": sc(item["rev"])})
        if typ == "event":
            return comp_struct(
                typ, m, item, ["Trigger", "Actions"],
                {"Trigger": item["trigger"],
                 "Actions": cell_col(item["actions"])})
        if typ == "observable":
            return comp_struct(
                typ, m, item, ["Expression"],
                {"Expression": item["expr"]})
        if typ == "variant":
            return variant_struct(item)
        if typ == "dose":
            return dose_struct(item)
        return configset_struct(item)

    def sbioselect(it, a):
        need("sbioselect", a, 1)
        m = need_rec("sbioselect", a[0], ("model",),
                     "مدل")
        opt = pairs("sbioselect", a, 1)
        for k in opt:
            if k not in ("Type", "Name"):
                err("sbioselect", f"گزینهٔ ناشناخته: {k}")
        typ = text_arg("sbioselect", opt["Type"],
                       "Type") if "Type" in opt else None
        nm = text_arg("sbioselect", opt["Name"],
                      "Name") if "Name" in opt else None
        if typ is not None and typ not in TYPES:
            err("sbioselect", f"Type نامجاز: {typ}")
        pools = {
            "compartment": m["compartments"],
            "species": m["species"],
            "parameter": m["params"],
            "reaction": m["reactions"],
            "event": m["events"],
            "observable": m["observables"],
            "variant": list(m["variants"].values()),
            "dose": list(m["doses"].values()),
            "configset": list(m["configsets"].values())}
        hits = []
        for t in TYPES:
            if typ is not None and t != typ:
                continue
            for item in pools[t]:
                if nm is None or item["name"] == nm:
                    hits.append(component_struct(m, t,
                                                 item))
        if not hits:
            return cell_col([])
        if len(hits) == 1:
            return hits[0]
        return cell_col(hits)

    # ---------- simulation core ----------
    def apply_variant(name, m, content, params, init):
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
                if find(m["compartments"], nm) is None:
                    err(name, f"محفظهٔ واریانت نیست: {nm}")
                if prop != "Capacity":
                    err(name, f"ویژگی نامجاز: {prop}")
                # capacity recorded only; amounts are the
                # state here (see D4)

    def dose_schedule(name, m, doses, stop):
        """Bolus list and infusion list from dose recs."""
        idx = {s["name"]: i
               for i, s in enumerate(m["species"])}
        bolus, infusion = [], []
        for d in doses:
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
                 param_over=None):
        if not m["species"]:
            err(name, "مدل گونه ندارد")
        names = species_names(m)
        idx = {s: i for i, s in enumerate(names)}
        params = param_dict(m)
        init = [s["init"] for s in m["species"]]
        apply_variant(name, m, content, params, init)
        if param_over:
            params.update(param_over)
        allowed = set(names) | set(params) | {"time"}
        rates = []
        for r in m["reactions"]:
            code = compile_expr(name, r["rate"], allowed) \
                if r["rate"] else None
            stoich = [0.0] * len(names)
            for sp, c in r["react"].items():
                stoich[idx[sp]] -= c
            for sp, c in r["prod"].items():
                stoich[idx[sp]] += c
            rates.append((r, code,
                          [(i, s) for i, s
                           in enumerate(stoich) if s]))
        obs = [(o["name"],
                compile_expr(name, o["expr"], allowed))
               for o in m["observables"]]
        events = []
        for ev in m["events"]:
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
        if output_times is None:
            output_times = [stop * i / 50.0
                            for i in range(51)]
        output_times = [float(t) for t in output_times]
        if hmax is None:
            hmax = stop / 1000.0
        state = {"params": dict(params), "seg": (0.0, 0.0)}
        ns = {"__builtins__": {}}
        ns.update(FUNCS)

        def env_of(t, y):
            ns.update(state["params"])
            for i in range(len(names)):
                ns[names[i]] = y[i]
            ns["time"] = t
            return ns

        def deriv(t, y):
            env = env_of(t, y)
            dy = [0.0] * len(names)
            for r, code, stoich in rates:
                if code is not None:
                    rate = eval_code(code, env)
                else:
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
                for i, s in stoich:
                    dy[i] += s * rate
            seg0, seg1 = state["seg"]
            for t0, t1, i, rt in infusion:
                if t0 <= t < t1 or (t == t1 == seg1
                                    and seg0 < t1):
                    dy[i] += rt
            return dy

        def fire_events(t, y):
            for lc, op, rc, acts, was in events:
                env = env_of(t, y)
                lv, rv = eval_code(lc, env), \
                    eval_code(rc, env)
                now = {">=": lv >= rv, "<=": lv <= rv,
                       "==": lv == rv, "!=": lv != rv,
                       ">": lv > rv, "<": lv < rv}[op]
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
                        else:
                            state["params"][lhs] = val
                was[0] = now

        crit = sorted(set(output_times)
                      | {t for t, _, _ in bolus}
                      | {min(t1, stop)
                         for _, t1, _, _ in infusion}
                      | {float(x) for ev in m["events"]
                         for x in re.findall(
                             r"time\s*>=\s*([0-9.]+)",
                             ev["trigger"])
                         if float(x) <= stop})
        y = list(init)
        rows = {}
        t = 0.0
        for ct in crit:
            state["seg"] = (t, ct)
            while t < ct - 1e-12:
                h = min(hmax, ct - t)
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
                y = [y[i] + h * (k1[i] + 2 * k2[i]
                                 + 2 * k3[i] + k4[i]) / 6
                     for i in range(len(y))]
                t += h
                fire_events(t, y)
            fire_events(ct, y)
            for bt, bi, amt in bolus:
                if abs(bt - ct) < 1e-12:
                    y[bi] += amt
            if ct in output_times:
                env = env_of(ct, y)
                rows[ct] = list(y) + [
                    eval_code(code, env)
                    for _, code in obs]
        data = [rows[t] for t in output_times]
        all_names = names + [o for o, _ in obs]
        return output_times, data, all_names, deriv, \
            list(init), params

    def simdata_struct(m_name, times, data, names):
        rec = {"kind": "simdata", "id": new_id(),
               "name": m_name, "time": list(times),
               "data": [list(r) for r in data],
               "names": list(names)}
        S["objs"][rec["id"]] = rec
        return struct(
            ["ID", "Name", "Type", "Time", "Data",
             "DataNames"],
            {"ID": sc(rec["id"]), "Name": m_name,
             "Type": "SimData", "Time": col(times),
             "Data": np.asarray(data, dtype=float),
             "DataNames": cell_col(names)})

    def parse_sim_args(name, m, a, i=1):
        """Configset, doses and variants in any order."""
        stop = m["configsets"][m["active_cs"]]["StopTime"]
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
                stop = read_cs_snapshot(name, v,
                                        r)["StopTime"]
            elif r["kind"] == "dose":
                doses.append(read_dose_snapshot(name, v, r))
            elif r["kind"] == "variant":
                content.extend(r["content"])
            else:
                err(name, "ورودی شبیه‌سازی نامجاز است")
            i += 1
        return stop, doses, content

    def sbiosimulate(it, a):
        need("sbiosimulate", a, 1)
        m = need_rec("sbiosimulate", a[0], ("model",),
                     "مدل")
        stop, doses, content = parse_sim_args(
            "sbiosimulate", m, a)
        times, data, names, *_ = simulate(
            "sbiosimulate", m, stop, doses, content)
        sd = simdata_struct(m["name"], times, data, names)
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

    def selectbyname(it, a):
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
        return simdata_struct(rec["name"], rec["time"],
                              data, want)

    def sbiosteadystate(it, a):
        need("sbiosteadystate", a, 1)
        m = need_rec("sbiosteadystate", a[0], ("model",),
                     "مدل")
        stop, doses, content = parse_sim_args(
            "sbiosteadystate", m, a)
        # deriv at the initial state, variant applied;
        # doses do not enter the steady-state equations
        _, _, names, deriv, init, _ = simulate(
            "sbiosteadystate", m, min(stop, 1.0), (),
            content, output_times=[0.0],
            hmax=1.0)
        # long RK4 march to the reachable steady state
        # (conserved quantities stay conserved, unlike a
        # bare Newton solve on a singular Jacobian)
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
        sd = simdata_struct(m["name"], [0.0],
                            [[float(v) for v in y]],
                            species_names(m))
        return multi_out(it, [sc(ok), sd])

    def sbiofit(it, a):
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
        pname = text_arg("sbiofit", a[3], "نام پارامتر")
        sname = text_arg("sbiofit", a[4], "نام گونه")
        params = param_dict(m)
        if pname not in params:
            err("sbiofit", f"پارامتر نیست: {pname}")
        if sname not in species_names(m):
            err("sbiofit", f"گونه نیست: {sname}")
        p0 = scalar("sbiofit", a[5], "حدس نخست") \
            if len(a) == 6 else params[pname]
        if p0 <= 0:
            err("sbiofit", "حدس نخست مثبت باشد")
        stop = float(t[-1]) if t[-1] > 0 else 1.0

        def sse(logp):
            _, data, names, *_ = simulate(
                "sbiofit", m, stop, (), (),
                output_times=[float(x) for x in t],
                hmax=stop / 250.0,
                param_over={pname: math.exp(logp)})
            j = names.index(sname)
            return sum((row[j] - yv[i]) ** 2
                       for i, row in enumerate(data))

        lo, hi = math.log(p0 / 50.0), math.log(p0 * 50.0)
        gr = (math.sqrt(5.0) - 1.0) / 2.0
        x1, x2 = hi - gr * (hi - lo), lo + gr * (hi - lo)
        f1, f2 = sse(x1), sse(x2)
        for _ in range(45):
            if f1 > f2:
                lo, x1, f1 = x1, x2, f2
                x2 = lo + gr * (hi - lo)
                f2 = sse(x2)
            else:
                hi, x2, f2 = x2, x1, f1
                x1 = hi - gr * (hi - lo)
                f1 = sse(x1)
        est = math.exp((lo + hi) / 2.0)
        return struct(
            ["ParameterName", "SpeciesName", "Estimate",
             "SSE", "InitialGuess"],
            {"ParameterName": pname,
             "SpeciesName": sname, "Estimate": sc(est),
             "SSE": sc(sse(math.log(est))),
             "InitialGuess": sc(p0)})

    def sbioensemblerun(it, a):
        need("sbioensemblerun", a, 2)
        m = need_rec("sbioensemblerun", a[0], ("model",),
                     "مدل")
        stop = m["configsets"][m["active_cs"]]["StopTime"]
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
                        doses.append(read_dose_snapshot(
                            "sbioensemblerun", x, r))
                    else:
                        err("sbioensemblerun",
                            "سلول واریانت لازم است")
                continue
            r = rec_of(v)
            if r is not None and r["kind"] == "configset":
                stop = read_cs_snapshot(
                    "sbioensemblerun", v, r)["StopTime"]
            elif r is not None and r["kind"] == "dose":
                doses.append(read_dose_snapshot(
                    "sbioensemblerun", v, r))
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
            times, data, names, *_ = simulate(
                "sbioensemblerun", m, stop, doses, content)
            out.append(simdata_struct(m["name"], times,
                                      data, names))
        return cell_col(out)

    def sbioensemblestats(it, a):
        need("sbioensemblestats", a, 1, 1)
        items = cell_items(a[0])
        if items is None:
            r = rec_of(a[0])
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

    def sbioaccelerate(it, a):
        need("sbioaccelerate", a, 1, 1)
        m = need_rec("sbioaccelerate", a[0], ("model",),
                     "مدل")
        m["accelerated"] = 1
        return model_struct(m)

    def clone_model(m, name=None):
        rec = copy.deepcopy(m)
        rec["id"] = new_id()
        if name:
            rec["name"] = name
        S["objs"][rec["id"]] = rec
        for cs in rec["configsets"].values():
            cs["id"] = new_id()
            cs["model_id"] = rec["id"]
            S["objs"][cs["id"]] = cs
        for v in list(rec["variants"].values()) \
                + list(rec["doses"].values()):
            v["id"] = new_id()
            v["model_id"] = rec["id"]
            S["objs"][v["id"]] = v
        return rec

    def sbioexport(it, a):
        need("sbioexport", a, 1, 2)
        m = need_rec("sbioexport", a[0], ("model",),
                     "مدل")
        fname = text_arg("sbioexport", a[1], "نام فایل") \
            if len(a) == 2 else m["name"]
        S["exports"][fname] = copy.deepcopy(m)
        return fname

    def sbioimport(it, a):
        need("sbioimport", a, 1, 1)
        fname = text_arg("sbioimport", a[0], "نام فایل")
        if fname not in S["exports"]:
            err("sbioimport",
                f"فایل صادرشده نیست: {fname}")
        return model_struct(clone_model(
            S["exports"][fname]))

    def sbiosaveproject(it, a):
        need("sbiosaveproject", a, 2, 2)
        fname = text_arg("sbiosaveproject", a[0],
                         "نام فایل")
        m = need_rec("sbiosaveproject", a[1], ("model",),
                     "مدل")
        S["projects"][fname] = copy.deepcopy(m)
        return fname

    def sbioloadproject(it, a):
        need("sbioloadproject", a, 1, 1)
        fname = text_arg("sbioloadproject", a[0],
                         "نام فایل")
        if fname not in S["projects"]:
            err("sbioloadproject",
                f"پروژه نیست: {fname}")
        return model_struct(clone_model(
            S["projects"][fname]))

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    M = ("m=sbiomodel('m738'); "
         "c=addcompartment(m,'central',1); "
         "addspecies(c,'A',10); addspecies(c,'B',0); "
         "addparameter(m,'k',0.5); "
         "addreaction(m,'A -> B','ReactionRate','k*A'); ")
    FNS = {}
    FNS["sbiomodel"] = reg(
        "sbiomodel", sbiomodel,
        "ساخت مدل SimBiology با نام.",
        "m=sbiomodel('m738x'); s=strcmp(m.Type,'sbiomodel');",
        (1, 1))
    FNS["sbioroot"] = reg(
        "sbioroot", sbioroot,
        "ریشهٔ SimBiology و فهرست مدل‌های ساخته‌شده.",
        M + "r=sbioroot; s=numel(r.Models)>0;", (0, 1))
    FNS["addcompartment"] = reg(
        "addcompartment", addcompartment,
        "افزودن محفظه با ظرفیت به مدل.",
        "m=sbiomodel('m738c'); c=addcompartment(m,'central',2); s=c.Capacity;",
        (3, 1))
    FNS["addspecies"] = reg(
        "addspecies", addspecies,
        "افزودن گونه با مقدار نخستین به محفظه.",
        "m=sbiomodel('m738s'); c=addcompartment(m,'central',1); a=addspecies(c,'A',10); s=a.InitialAmount;",
        (3, 1))
    FNS["addparameter"] = reg(
        "addparameter", addparameter,
        "افزودن پارامتر به مدل.",
        "m=sbiomodel('m738p'); p=addparameter(m,'k',0.5); s=p.Value;",
        (3, 1))
    FNS["addreaction"] = reg(
        "addreaction", addreaction,
        "افزودن واکنش با رشتهٔ 'A -> B' و ReactionRate.",
        M + "s=numel(m.Reactions)+1;", (2, 1))
    FNS["addevent"] = reg(
        "addevent", addevent,
        "افزودن رویداد با trigger و action.",
        M + "e=addevent(m,'time >= 5',{'A = A + 1'}); s=numel(e.Trigger)>0;",
        (-1, 1))
    FNS["addvariant"] = reg(
        "addvariant", addvariant,
        "افزودن واریانت به مدل.",
        M + "v=addvariant(m,'fast',{'parameter','k','Value',1}); s=strcmp(v.Name,'fast');",
        (-1, 1))
    FNS["adddose"] = reg(
        "adddose", adddose,
        "افزودن دوز به مدل.",
        M + "d=sbiodose('bolus','schedule'); d.TargetName='A'; d.Amount=5; adddose(m,d); s=getdose(m,'bolus').Amount;",
        (-1, 1))
    FNS["addobservable"] = reg(
        "addobservable", addobservable,
        "افزودن مشاهده‌پذیر با عبارت پس از شبیه‌سازی.",
        M + "o=addobservable(m,'total','A + B'); s=strcmp(o.Name,'total');",
        (3, 1))
    FNS["addconfigset"] = reg(
        "addconfigset", addconfigset,
        "افزودن پیکربندی شبیه‌سازی به مدل.",
        M + "cs=addconfigset(m,'long'); s=cs.StopTime;",
        (-1, 1))
    FNS["getvariant"] = reg(
        "getvariant", getvariant,
        "گرفتن واریانت مدل با نام.",
        M + "addvariant(m,'fast',{'parameter','k','Value',1}); s=strcmp(getvariant(m,'fast').Name,'fast');",
        (2, 1))
    FNS["getdose"] = reg(
        "getdose", getdose,
        "گرفتن دوز مدل با نام.",
        M + "adddose(m,'bolus','schedule'); s=strcmp(getdose(m,'bolus').DoseType,'schedule');",
        (2, 1))
    FNS["getconfigset"] = reg(
        "getconfigset", getconfigset,
        "گرفتن پیکربندی فعال یا نام‌دار مدل.",
        M + "s=getconfigset(m).StopTime;", (1, 1))
    FNS["sbioselect"] = reg(
        "sbioselect", sbioselect,
        "گزینش جزء مدل با 'Type' و 'Name'.",
        M + "p=sbioselect(m,'Type','parameter','Name','k'); s=p.Value;",
        (-1, 1))
    FNS["sbiovariant"] = reg(
        "sbiovariant", sbiovariant,
        "ساخت واریانت مستقل با محتوا.",
        "v=sbiovariant('fast',{'parameter','k','Value',1}); s=strcmp(v.Name,'fast');",
        (-1, 1))
    FNS["sbiodose"] = reg(
        "sbiodose", sbiodose,
        "ساخت دوز 'schedule' یا 'repeat'.",
        "d=sbiodose('bolus','schedule'); d.Amount=5; s=d.Amount;",
        (-1, 1))
    FNS["sbioconfigset"] = reg(
        "sbioconfigset", sbioconfigset,
        "ساخت پیکربندی شبیه‌سازی با StopTime.",
        "cs=sbioconfigset('cs738','StopTime',20); s=cs.StopTime;",
        (-1, 1))
    FNS["sbiosimulate"] = reg(
        "sbiosimulate", sbiosimulate,
        "شبیه‌سازی مدل؛ SimData یا [t,x,names]، با دوز و واریانت.",
        M + "sd=sbiosimulate(m); s=sd.Data(end,2);",
        (-1, 3))
    FNS["sbiosteadystate"] = reg(
        "sbiosteadystate", sbiosteadystate,
        "یافتن حالت ماندگار مدل.",
        M + "[ok,sd]=sbiosteadystate(m); s=ok;", (-1, 2))
    FNS["sbiofit"] = reg(
        "sbiofit", sbiofit,
        "برازش یک پارامتر بر دادهٔ زمانی گونه.",
        M + "t=[0;2;4;6;10]; y=10*exp(-0.5*t); r=sbiofit(m,t,y,'k','A',0.3); s=r.Estimate;",
        (-1, 1))
    FNS["sbioensemblerun"] = reg(
        "sbioensemblerun", sbioensemblerun,
        "اجرای گروهی مدل با واریانت‌ها.",
        M + "v1=sbiovariant('a',{'parameter','k','Value',0.25}); v2=sbiovariant('b',{'parameter','k','Value',1}); e=sbioensemblerun(m,{v1,v2}); s=numel(e);",
        (-1, 1))
    FNS["sbioensemblestats"] = reg(
        "sbioensemblestats", sbioensemblestats,
        "آمار میانگین و انحراف اجرای گروهی.",
        M + "v1=sbiovariant('a',{'parameter','k','Value',0.25}); v2=sbiovariant('b',{'parameter','k','Value',1}); st=sbioensemblestats(sbioensemblerun(m,{v1,v2})); s=st.Count;",
        (1, 1))
    FNS["sbioaccelerate"] = reg(
        "sbioaccelerate", sbioaccelerate,
        "آماده‌سازی مدل برای شبیه‌سازی شتاب‌یافته؛ در تراز پرچم.",
        M + "s=sbioaccelerate(m).Accelerated;", (1, 1))
    FNS["sbioexport"] = reg(
        "sbioexport", sbioexport,
        "صدور مدل؛ در تراز رجیستری درون‌حافظه‌ای.",
        M + "s=strcmp(sbioexport(m,'m738exp'),'m738exp');",
        (-1, 1))
    FNS["sbioimport"] = reg(
        "sbioimport", sbioimport,
        "واردکردن مدل صادرشده؛ در تراز از رجیستری.",
        M + "sbioexport(m,'m738imp'); m2=sbioimport('m738imp'); s=strcmp(m2.Name,'m738');",
        (1, 1))
    FNS["sbiosaveproject"] = reg(
        "sbiosaveproject", sbiosaveproject,
        "ذخیرهٔ پروژهٔ SimBiology؛ در تراز رجیستری.",
        M + "s=strcmp(sbiosaveproject('p738',m),'p738');",
        (2, 1))
    FNS["sbioloadproject"] = reg(
        "sbioloadproject", sbioloadproject,
        "بارگذاری پروژهٔ SimBiology؛ در تراز از رجیستری.",
        M + "sbiosaveproject('p738l',m); m2=sbioloadproject('p738l'); s=strcmp(m2.Name,'m738');",
        (1, 1))
    FNS["addcontent"] = reg(
        "addcontent", addcontent,
        "افزودن محتوا به واریانت.",
        "v=sbiovariant('fast'); v=addcontent(v,{'parameter','k','Value',1}); s=numel(v.Content);",
        (2, 1))
    FNS["selectbyname"] = reg(
        "selectbyname", selectbyname,
        "گزینش ستون‌های SimData با نام.",
        M + "sd=sbiosimulate(m); s=selectbyname(sd,'B').Data(end,1);",
        (2, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
