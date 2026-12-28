# -*- coding: utf-8 -*-
"""گام ۷۵۷ — سازگاری Simulink Control Design (لاین ۱):
نقص‌های D1 تا D8 گام ۷۵۴ (fuzz754-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz754 و ext_compat753؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. اشیای
گیاه شبیه‌سازی‌شدهٔ گام ۷۵۴ در رجیستری کناری این فایل
با IDهای بالای ۷۵۷۰۰۰۰۰۰ نگه داشته می‌شوند تا class و
هندل و نحو متدی و انتساب ویژگی عدد واقعی داشته باشند؛
هستهٔ عددی تریم و خطی‌سازی و پاسخ بسامدی و قلهٔ
حساسیت به پیاده‌سازی گام ۷۵۴ واگذار می‌شود تا سبد
فازینگ آن نشکند.
۹ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۹ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۰۶۱ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است): getOpenings
و removePoint و removeAllPoints و removeAllOpenings و
getBlockParam و setBlockParam و getTunedValue و
setTunedValue و systuneOptions. overrideها: ۲۹ نام
گام ۷۵۴ و ۱۲ نام عمومی class و isa و isobject و
properties و methods و get و set و isvalid و eq و ne
و delete و copyobj و نیز getPoints و getBlockValue و
setBlockValue و systune و getSensitivity و
getCompSensitivity و getIOTransfer و getLoopTransfer و
showTunable و sample و get_param و set_param با
واگذاری به رفتار پیشین برای ورودی غیر-SCD.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
opspec.Inputs(1).Known/.u و States(i).x/.Known/
.SteadyState و Outputs(1).Known/.y و Min/Max و
dxMin/dxMax و Period/PeriodicTolerance،
[op,opreport]=findop و [sys,op,info]=linearize و
[sysest,simout]=frestimate با ورودی frest.Sinestream
و خروجی frd، addPoint(s,blk,port) و getPoints و
getOpenings و removePoint و removeAllPoints و
removeAllOpenings، getIOTransfer و getLoopTransfer و
getSensitivity و getCompSensitivity روی slLinearizer،
setBlockParam(st,blk,mdl) و getBlockParam و
getTunedValue و setTunedValue و writeBlockValue و
systune(st,req,opt) با systuneOptions('RandomStart',N)
و evalGoal/viewGoal روی TuningGoal.Sensitivity و
ssInterpolant(ssArray) مدل LPV (lpvss) و sample آن.
D1 نیمه‌بسته: class مشخصه OperatingSpec و نقطهٔ کار
OperatingPoint و رابط‌ها slLinearizer/slTuner می‌دهد
و نحو متدی و get/set و properties/methods و isa و
isobject و eq/ne و isvalid و copyobj مستقل و delete
برقرار است و روی ورودی دیگر به رفتار پیشین واگذار
می‌شود؛ مدل واقعی سیمولینک بارگذاری نمی‌شود و گیاه
ثابت دوبعدی مکعبی است و سنجاق دارد.
D2 نیمه‌بسته: linearize شیء class ss با A/B/C/D و Ts
و Numerator/Denominator و Poles و DCGain می‌دهد و
خروجی دوم و سوم op و info هست و getIOTransfer و
getLoopTransfer و getSensitivity و getCompSensitivity
روی رابط ss تحلیلی می‌دهند؛ بلوک و زیرسامانهٔ دلخواه
و جایگزینی بلوک و کاهش حالت نیست و کپی ss alias است
و سنجاق دارد.
D3 نیمه‌بسته: مشخصهٔ تودرتوی Inputs/States/Outputs
با Known و u/x/y و Min/Max و dxMin/dxMax و
SteadyState هست و findop آن را می‌خواند و کران و
حالت معلوم را اجرا می‌کند و میدان‌های تخت گام ۷۵۴
همچنان کار می‌کنند؛ خواندن تخت U پس از نوشتن تودرتو
کهنه می‌ماند و سنجاق دارد.
D4 نیمه‌بسته: frestimate ورودی struct سین‌استریم و
گزینه می‌گیرد و frd با ResponseData و Frequency و Ts
و simout دوم می‌دهد؛ frest.Sinestream نقطه‌دار و
شبیه‌سازی واقعی نیست و سنجاق دارد.
D5 نیمه‌بسته: addPoint و addOpening و removeOpening
و removePoint و removeAllPoints و removeAllOpenings
و addBlock و removeBlock و writeBlockValue و
setBlockValue و setTunedValue و setBlockParam هندل را
درجا عوض می‌کنند و فراخوانی بی‌تخصیص اثر دارد.
D6 نیمه‌بسته: evalGoal و viewGoal هدف struct حساسیت
و کران اسکالر می‌گیرند و systune روی st بهرهٔ K را
با جست‌وجوی قطعی کمینه می‌کند و systuneOptions هست؛
TuningGoal.* نقطه‌دار و نمودار viewGoal نیست و
سنجاق دارد.
D7 نیمه‌بسته: ssInterpolant(grid,{sys...}) شیء lpvss
می‌سازد و sample آن A/B/C/D و offsetها را درون‌یابی
می‌کند و فرم اسکالر گام ۷۵۴ دست‌نخورده ماند؛ آرایهٔ
ss واقعی و برنامه‌ریزی بهرهٔ سیمولینک نیست و سنجاق
دارد.
D8 نیمه‌بسته: writeBlockValue بهره را در رجیستری مدل
شبیه‌سازی‌شده می‌نشاند و get_param/set_param آن را
می‌خوانند و getOpenings و setBlockParam و
getBlockParam و getTunedValue و setTunedValue هست؛
مدل واقعی و Model Linearizer و Steady State Manager
و frest.* و TuningGoal.* نیست و سنجاق دارد.
حدس‌های برچسب‌خورده: نام بلوک‌های States/Inputs/
Outputs و فهرست properties/methods هر کلاس، شکل
opreport و info خطی‌سازی و simout، بهرهٔ هر بلوک
تنظیم (حاصل‌ضربشان K است و بلوک نخست K و بقیه ۱)،
پارامتر پیش‌فرض بلوک realp، علامت getLoopTransfer،
SamplingGrid.p در lpvss و روش درون‌یابی sample،
میدان‌های systuneOptions فراتر از Display و
RandomStart و UseParallel، و struct بودن هدف
TuningGoal و ورودی frest به‌جای سازندهٔ نقطه‌دار.
هیچ معنای ساختگی تمام‌بسته اعلام نشد.
"""
import copy
import math

PARAMS = ("a", "b", "d", "e", "f", "g", "h")
PLANT_FIELDS = ("Type", "Model", "Pa", "Pb", "Pd", "Pe",
                "Pf", "Pg", "Ph", "X", "U", "K", "KnownU",
                "KnownY", "Y", "NumOutputs",
                "OutputBlocks", "Points", "Openings",
                "NumPoints", "NumOpenings", "TunedBlocks",
                "NumBlocks", "Written", "WrittenGain",
                "Count", "Blocks", "Types", "Block",
                "Port", "IOType")
CLASS_OF = {"OperatingSpec": "OperatingSpec",
            "OperatingPoint": "OperatingPoint",
            "slLinearizer": "slLinearizer",
            "slTuner": "slTuner", "ss": "ss",
            "frd": "frd", "lpvss": "lpvss"}
PROPS = {
    "OperatingSpec": ["Model", "States", "Inputs",
                      "Outputs", "X", "U", "Y", "KnownU",
                      "KnownY", "NumOutputs", "Simulated"],
    "OperatingPoint": ["Model", "States", "Inputs",
                       "Outputs", "X", "U", "Y", "Simulated"],
    "slLinearizer": ["Model", "Points", "Openings",
                     "NumPoints", "NumOpenings", "Options",
                     "Simulated"],
    "slTuner": ["Model", "Points", "Openings",
                "NumPoints", "NumOpenings", "TunedBlocks",
                "NumBlocks", "Written", "Simulated"],
    "ss": ["A", "B", "C", "D", "Ts", "StateName",
           "InputName", "OutputName", "Poles", "DCGain",
           "Simulated"],
    "frd": ["ResponseData", "Frequency", "Ts",
            "Magnitude", "Phase", "Simulated"],
    "lpvss": ["Grid", "Models", "SamplingGrid",
              "Offsets", "InterpolationMethod",
              "Simulated"],
}
METHODS = {
    "OperatingSpec": ("findop", "initopspec",
                      "addoutputspec", "getStateIndex",
                      "getInputIndex", "getOutputIndex",
                      "properties", "methods", "get",
                      "set", "isvalid", "delete",
                      "copyobj", "isa", "isobject"),
    "OperatingPoint": ("getstatestruct",
                       "getinputstruct", "linearize",
                       "properties", "methods", "get",
                       "set", "isvalid", "delete",
                       "copyobj", "isa", "isobject"),
    "slLinearizer": ("addPoint", "addOpening",
                     "removePoint", "removeOpening",
                     "removeAllPoints",
                     "removeAllOpenings", "getPoints",
                     "getOpenings", "getIOTransfer",
                     "getLoopTransfer", "getSensitivity",
                     "getCompSensitivity", "linearize",
                     "properties", "methods", "get",
                     "set", "isvalid", "delete",
                     "copyobj", "isa", "isobject"),
    "slTuner": ("addPoint", "addOpening", "removePoint",
                "removeOpening", "removeAllPoints",
                "removeAllOpenings", "getPoints",
                "getOpenings", "addBlock", "removeBlock",
                "getBlockParam", "setBlockParam",
                "getBlockValue", "setBlockValue",
                "getTunedValue", "setTunedValue",
                "writeBlockValue", "systune",
                "getIOTransfer", "getLoopTransfer",
                "getSensitivity", "getCompSensitivity",
                "showTunable", "properties", "methods",
                "get", "set", "isvalid", "delete",
                "copyobj", "isa", "isobject"),
    "ss": ("properties", "methods", "get", "set",
           "isvalid", "delete", "copyobj", "isa",
           "isobject"),
    "frd": ("properties", "methods", "get", "set",
            "isvalid", "delete", "copyobj", "isa",
            "isobject"),
    "lpvss": ("sample", "properties", "methods", "get",
              "set", "isvalid", "delete", "copyobj",
              "isa", "isobject"),
}
WRITABLE = {
    "OperatingSpec": {"X", "U", "Y", "KnownU", "KnownY",
                      "K", "States", "Inputs", "Outputs"},
    "OperatingPoint": {"X", "U", "Y", "K", "States",
                       "Inputs", "Outputs"},
    "slLinearizer": {"X", "U", "K", "Points", "Openings"},
    "slTuner": {"X", "U", "K", "Points", "Openings",
                "TunedBlocks"},
    "ss": {"A", "B", "C", "D", "Ts", "StateName",
           "InputName", "OutputName"},
    "frd": {"ResponseData", "Frequency", "Ts"},
    "lpvss": {"Grid", "SamplingGrid", "Offsets",
              "InterpolationMethod"},
}


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "SimulinkControlDesign"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    PREV_ASSIGN = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "written": {}, "fast": {},
         "next": 757000001}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def empty():
        return np.empty((0, 0))

    def nout(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    def scalar(name, v, what="مقدار"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def vec(name, v, what="بردار"):
        try:
            a = np.asarray(as_array(v), dtype=float).ravel()
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size == 0 or not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی و ناتهی باشد")
        return a

    def text_arg(name, v, what="متن"):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def pairs(name, a):
        if len(a) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(a), 2):
            k = text_of(a[i])
            if k is None:
                err(name, "جفت نام-مقدار لازم است")
            out[k] = a[i + 1]
        return out

    def struct(d):
        return StructArray(list(d), [[d]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.size == 1

    def fields(v):
        return v.data[0][0] if is_struct(v) else {}

    def num(d, k, default=0.0):
        if k not in d:
            return float(default)
        return float(np.asarray(d[k], dtype=float)
                     .ravel()[0])

    def cell_list(v):
        if isinstance(v, CellArray):
            return [c for row in v.data for c in row]
        return []

    def text_list(name, v):
        if text_of(v) is not None:
            return [text_of(v)]
        if isinstance(v, CellArray):
            return [text_arg(name, c, "نام")
                    for c in cell_list(v)]
        err(name, "نام یا سلول نام‌ها لازم است")

    # ---------- registry / object protocol ----------
    def id_of(v):
        if is_struct(v) and "Id" in v.fields:
            try:
                return int(np.asarray(
                    v.data[0][0]["Id"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
        return None

    def rec_of(v):
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None:
            return None
        if text_of(fields(v).get("Type", "")) \
                != rec["kind"]:
            return None
        rec["struct"] = v
        return rec

    def inject(obj, kind):
        for m in METHODS[kind]:
            if m not in obj.fields:
                obj.fields.append(m)
            cur = obj.data[0][0].get(m)
            if isinstance(cur, _mr.FunctionHandle):
                continue
            body = ("call", m, [("var", "self757"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self757": obj})
        return obj

    def wrap(d, kind=None, gains=None, params=None):
        kind = kind or text_of(d.get("Type", ""))
        d = dict(d)
        d["Type"] = kind
        rid = S["next"]
        S["next"] += 1
        d["Id"] = sc(float(rid))
        d["Simulated"] = sc(1.0)
        obj = inject(struct(d), kind)
        S["objs"][rid] = {
            "id": rid, "kind": kind, "deleted": False,
            "struct": obj, "gains": dict(gains or {}),
            "params": dict(params or {})}
        return obj

    def plain(v):
        """Step-754-shaped struct for ORIG delegation."""
        d = fields(v)
        return struct({k: copy.deepcopy(d[k])
                       for k in PLANT_FIELDS if k in d})

    def delegate(name, it, a):
        return ORIG[name](it, a)

    def convert_arg(v):
        if rec_of(v) is not None:
            sync_nested(fields(v))
            return plain(v)
        return v

    # ---------- nested operating-point specification --
    def nested_states(model, x, old=None):
        rows = []
        for i in range(2):
            o = old.data[0][i] if old is not None \
                and old.size > i else {}
            rows.append({
                "Block": o.get("Block",
                               f"{model}/x{i + 1}"),
                "x": sc(x[i]),
                "Known": o.get("Known", sc(0.0)),
                "SteadyState": o.get("SteadyState",
                                     sc(1.0)),
                "Min": o.get("Min", sc(-math.inf)),
                "Max": o.get("Max", sc(math.inf)),
                "dxMin": o.get("dxMin", sc(-math.inf)),
                "dxMax": o.get("dxMax", sc(math.inf))})
        return StructArray(list(rows[0]), [rows])

    def nested_inputs(model, u, known, old=None):
        o = old.data[0][0] if old is not None \
            and old.size else {}
        row = {"Block": o.get("Block", f"{model}/u"),
               "u": sc(u), "Known": sc(known),
               "Min": o.get("Min", sc(-math.inf)),
               "Max": o.get("Max", sc(math.inf))}
        return StructArray(list(row), [[row]])

    def nested_outputs(blocks, y, known, old=None):
        rows = []
        for i, b in enumerate(blocks):
            o = old.data[0][i] if old is not None \
                and old.size > i else {}
            rows.append({
                "Block": b,
                "y": sc(y) if i == 0
                else o.get("y", sc(0.0)),
                "Known": sc(known) if i == 0
                else o.get("Known", sc(0.0)),
                "Min": o.get("Min", sc(-math.inf)),
                "Max": o.get("Max", sc(math.inf)),
                "Period": o.get("Period", sc(-1.0)),
                "PeriodicTolerance": o.get(
                    "PeriodicTolerance", sc(1e-4))})
        if not rows:
            rows = [{"Block": "y", "y": sc(y),
                     "Known": sc(known),
                     "Min": sc(-math.inf),
                     "Max": sc(math.inf),
                     "Period": sc(-1.0),
                     "PeriodicTolerance": sc(1e-4)}]
        return StructArray(list(rows[0]), [rows])

    def build_nested(d):
        model = d.get("Model", "plant")
        x = np.asarray(d.get("X", np.zeros((1, 2))),
                       dtype=float).ravel()
        if x.size != 2:
            x = np.zeros(2)
        blocks = cell_list(d.get("OutputBlocks",
                                  CellArray([["y"]])))
        d["States"] = nested_states(
            model, x, d.get("States")
            if isinstance(d.get("States"), StructArray)
            else None)
        d["Inputs"] = nested_inputs(
            model, num(d, "U"), num(d, "KnownU"),
            d.get("Inputs")
            if isinstance(d.get("Inputs"), StructArray)
            else None)
        d["Outputs"] = nested_outputs(
            blocks, num(d, "Y"), num(d, "KnownY"),
            d.get("Outputs")
            if isinstance(d.get("Outputs"), StructArray)
            else None)
        return d

    def sync_flat(d):
        """Flat fields -> nested (after flat assignment)."""
        if "States" in d or "Inputs" in d:
            build_nested(d)
        return d

    def sync_nested(d):
        """Nested specification -> flat fields (nested
        assignment bypasses the assign hook)."""
        inp = d.get("Inputs")
        if isinstance(inp, StructArray) and inp.size:
            r = inp.data[0][0]
            if "u" in r:
                d["U"] = sc(num(r, "u"))
            if "Known" in r:
                d["KnownU"] = sc(
                    1.0 if num(r, "Known") else 0.0)
        out = d.get("Outputs")
        if isinstance(out, StructArray) and out.size:
            r = out.data[0][0]
            if "y" in r:
                d["Y"] = sc(num(r, "y"))
            if "Known" in r:
                d["KnownY"] = sc(
                    1.0 if num(r, "Known") else 0.0)
        st = d.get("States")
        if isinstance(st, StructArray) and st.size >= 2:
            d["X"] = np.array(
                [[num(st.data[0][0], "x"),
                  num(st.data[0][1], "x")]])
        return d

    def wrap_plant(plain_obj, kind=None, spec_d=None):
        d = dict(fields(plain_obj))
        if spec_d:
            for k in ("States", "Inputs", "Outputs"):
                if k in spec_d:
                    d[k] = copy.deepcopy(spec_d[k])
        build_nested(d)
        # result values win over the specification guess
        sync_flat(d)
        return wrap(d, kind or text_of(d["Type"]))

    # ---------- creation ----------
    def split_creation(name, a, points_at=None):
        """(model_args, points, op) for interface ctors."""
        if not a:
            err(name, "model لازم است")
        rest = list(a[1:])
        points, op = [], None
        kept = []
        i = 0
        while i < len(rest):
            v = rest[i]
            if isinstance(v, CellArray) or (
                    text_of(v) is not None
                    and points_at is not None
                    and i == points_at
                    and text_of(v) not in PARAMS
                    and text_of(v) not in ("U", "K", "X")):
                points += text_list(name, v)
                i += 1
            elif is_struct(v) and text_of(
                    fields(v).get("Type", "")) in (
                    "OperatingPoint", "OperatingSpec"):
                op = v
                i += 1
            elif text_of(v) is not None:
                kept += [v, rest[i + 1]] \
                    if i + 1 < len(rest) else [v]
                i += 2
            else:
                err(name, "آرگومان ناشناخته است")
        return [a[0]] + kept, points, op

    def operspec(it, a):
        return wrap_plant(delegate("operspec", it, a),
                          "OperatingSpec")

    def operpoint(it, a):
        return wrap_plant(delegate("operpoint", it, a),
                          "OperatingPoint")

    def sl_linearizer(it, a):
        args, points, op = split_creation(
            "slLinearizer", a, points_at=0)
        obj = wrap_plant(delegate("slLinearizer", it,
                                  args), "slLinearizer")
        d = fields(obj)
        if op is not None:
            od = fields(op)
            sync_nested(od)
            d["X"] = np.asarray(od["X"], dtype=float)
            d["U"] = sc(num(od, "U"))
            sync_flat(d)
        if points:
            add_names(obj, "Points", points)
        d["Options"] = linearize_options(it, [])
        if "Options" not in obj.fields:
            obj.fields.append("Options")
        return obj

    def sl_tuner(it, a):
        if len(a) < 2:
            err("slTuner", "model و tuned blocks لازم است")
        blocks = text_list("slTuner", a[1])
        args, points, op = split_creation(
            "slTuner", [a[0]] + list(a[2:]), points_at=0)
        obj = wrap_plant(
            delegate("slTuner", it,
                     [args[0], CellArray([blocks])]
                     + args[1:]), "slTuner")
        d = fields(obj)
        rec = rec_of(obj)
        rec["gains"] = {b: (num(d, "K") if i == 0
                            else 1.0)
                        for i, b in enumerate(blocks)}
        if op is not None:
            od = fields(op)
            sync_nested(od)
            d["X"] = np.asarray(od["X"], dtype=float)
            d["U"] = sc(num(od, "U"))
            sync_flat(d)
        if points:
            add_names(obj, "Points", points)
        return obj

    def add_names(obj, field, names, add=True):
        d = fields(obj)
        cur = cell_list(d[field])
        if add:
            for n in names:
                if n not in cur:
                    cur.append(n)
        else:
            for n in names:
                if n not in cur:
                    err("remove", f"نام یافت نشد: {n}")
                cur.remove(n)
        d[field] = CellArray([cur])
        d["Num" + field] = sc(float(len(cur)))
        return obj

    # ---------- operating points ----------
    def check_bounds(name, d, x=None, u=None, y=None):
        inp = d.get("Inputs")
        if isinstance(inp, StructArray) and inp.size:
            r = inp.data[0][0]
            if u is not None and not (
                    num(r, "Min", -math.inf) - 1e-12
                    <= u <= num(r, "Max", math.inf)
                    + 1e-12):
                err(name, "ورودی بیرون کران Inputs است")
        out = d.get("Outputs")
        if isinstance(out, StructArray) and out.size:
            for i in range(out.size):
                r = out.data[0][i]
                if y is not None and num(r, "Known") \
                        and abs(num(r, "y") - y) > 1e-8:
                    err(name,
                        "خروجی معلوم با تریم ناسازگار است")
                if y is not None and i == 0 and not (
                        num(r, "Min", -math.inf) - 1e-12
                        <= y <= num(r, "Max", math.inf)
                        + 1e-12):
                    err(name,
                        "خروجی بیرون کران Outputs است")
        st = d.get("States")
        if isinstance(st, StructArray):
            for i in range(min(2, st.size)):
                r = st.data[0][i]
                if x is not None:
                    if not (num(r, "Min", -math.inf)
                            - 1e-12 <= x[i]
                            <= num(r, "Max", math.inf)
                            + 1e-12):
                        err(name,
                            "حالت بیرون کران States است")
                    if num(r, "Known") and abs(
                            num(r, "x") - x[i]) > 1e-8:
                        err(name, "حالت معلوم با تریم "
                                  "ناسازگار است")
                if num(r, "SteadyState", 1.0) and not (
                        num(r, "dxMin", -math.inf)
                        <= 0.0 <= num(r, "dxMax",
                                      math.inf)):
                    err(name, "dx=0 بیرون dxMin/dxMax است")

    def known_state_input(d):
        """u implied by a known steady state, or None."""
        st = d.get("States")
        if not isinstance(st, StructArray) \
                or st.size < 2:
            return None
        p = {k: num(d, "P" + k) for k in PARAMS}
        x1 = None
        if num(st.data[0][0], "Known"):
            x1 = num(st.data[0][0], "x")
        elif num(st.data[0][1], "Known") \
                and abs(p["f"]) > 1e-14:
            x1 = p["e"] * num(st.data[0][1], "x") / p["f"]
        if x1 is None or abs(p["b"]) <= 1e-14:
            return None
        return (p["a"] * x1 + p["d"] * x1 ** 3) / p["b"]

    def findop(it, a):
        if not a:
            err("findop", "model لازم است")
        spec_d = None
        snapshot = any(
            not is_struct(v) and text_of(v) is None
            for v in a[1:])
        for v in a:
            if rec_of(v) is not None and text_of(
                    fields(v).get("Type", "")) in (
                    "OperatingSpec", "OperatingPoint"):
                sync_nested(fields(v))
                spec_d = fields(v)
        args = [convert_arg(v) for v in a]
        if spec_d is not None and not snapshot:
            d = spec_d
            if not num(d, "KnownU") \
                    and not num(d, "KnownY"):
                u_imp = known_state_input(d)
                if u_imp is not None:
                    for v in args:
                        if is_struct(v) and "KnownU" \
                                in fields(v):
                            fields(v)["KnownU"] = sc(1.0)
                            fields(v)["U"] = sc(u_imp)
            check_bounds("findop", d,
                         u=num(d, "U")
                         if num(d, "KnownU") else None)
        out = delegate("findop", it, args)
        od = fields(out)
        x = np.asarray(od["X"], dtype=float).ravel()
        if spec_d is not None and not snapshot:
            check_bounds("findop", spec_d, x=x,
                         u=num(od, "U"), y=num(od, "Y"))
        op = wrap_plant(out, "OperatingPoint", spec_d)
        if nout(it) > 1:
            d = fields(op)
            report = struct({
                "Type": "OperatingPointReport",
                "Model": d.get("Model", "plant"),
                "States": d["States"],
                "Inputs": d["Inputs"],
                "Outputs": d["Outputs"],
                "Success": sc(1.0), "Simulated": sc(1.0)})
            return multi_out(it, [op, report])
        return op

    def findop_options(it, a):
        return delegate("findopOptions", it, a)

    def initopspec(it, a):
        if len(a) != 2 or rec_of(a[0]) is None:
            return delegate("initopspec", it,
                            [convert_arg(v) for v in a]) \
                if len(a) == 2 else err(
                    "initopspec", "opspec و op لازم است")
        spec, op = a
        od = fields(op)
        sync_nested(od)
        d = fields(spec)
        d["X"] = np.asarray(od["X"], dtype=float)
        d["U"] = sc(num(od, "U"))
        sync_flat(d)
        return spec

    def addoutputspec(it, a):
        if len(a) not in (2, 3) or rec_of(a[0]) is None:
            return delegate(
                "addoutputspec", it,
                [convert_arg(v) for v in a])
        spec = a[0]
        sync_nested(fields(spec))
        out = delegate("addoutputspec", it,
                       [plain(spec)] + list(a[1:]))
        od = fields(out)
        d = fields(spec)
        d["OutputBlocks"] = od["OutputBlocks"]
        d["NumOutputs"] = od["NumOutputs"]
        build_nested(d)
        return spec

    def index_fn(name):
        def fn(it, a):
            return delegate(name, it,
                            [convert_arg(v) for v in a])
        return fn

    def struct_fn(name):
        def fn(it, a):
            return delegate(name, it,
                            [convert_arg(v) for v in a])
        return fn

    # ---------- linearization ----------
    def linio(it, a):
        return delegate("linio", it, a)

    def getlinio(it, a):
        if a and rec_of(a[0]) is not None:
            return delegate("getlinio", it,
                            [fields(a[0]).get("Model",
                                              "plant")])
        return delegate("getlinio", it, a)

    def linearize_options(it, a):
        out = delegate("linearizeOptions", it, a)
        d = fields(out)
        for k, v in (("StoreOffsets", sc(0.0)),
                     ("UseFullBlockNameAlignment",
                      "off")):
            if k not in d:
                d[k] = v
                out.fields.append(k)
        return out

    def tf_coeffs(A, B, C, D):
        n = A.shape[0]
        den = np.poly(A).real
        # Leverrier: adj(sI-A) coefficients
        adj = [np.eye(n)]
        Mk = np.eye(n)
        for k in range(1, n):
            Mk = A @ Mk + den[k] * np.eye(n)
            adj.append(Mk)
        numc = np.zeros(n + 1)
        numc[0] = D[0, 0]
        for k in range(n):
            numc[k + 1] = float((C @ adj[k] @ B)[0, 0]) \
                + D[0, 0] * den[k + 1]
        return numc, den

    def wrap_ss(d):
        d = dict(d)
        A = np.asarray(d["A"], dtype=float)
        B = np.asarray(d["B"], dtype=float)
        C = np.asarray(d["C"], dtype=float)
        D = np.asarray(d["D"], dtype=float)
        numc, den = tf_coeffs(A, B, C, D)
        d.setdefault("Numerator", numc.reshape(1, -1))
        d.setdefault("Denominator", den.reshape(1, -1))
        d.setdefault("StateName",
                     CellArray([[f"x{i + 1}"
                                 for i in range(
                                     A.shape[0])]]))
        d.setdefault("InputName", CellArray([["u"]]))
        d.setdefault("OutputName", CellArray([["y"]]))
        if "Poles" not in d:
            d["Poles"] = np.sort(
                np.linalg.eigvals(A).real).reshape(1, -1)
        if "DCGain" not in d:
            d["DCGain"] = sc(float(
                (C @ np.linalg.solve(-A, B) + D)[0, 0]))
        d.setdefault("Ts", sc(0.0))
        return wrap(d, "ss")

    def linearize(it, a):
        if not a:
            err("linearize", "model لازم است")
        args = [convert_arg(v) for v in a]
        out = delegate("linearize", it, args)
        sys = wrap_ss(fields(out))
        if nout(it) > 1:
            op = None
            for v in a:
                if rec_of(v) is not None and text_of(
                        fields(v).get("Type", "")) == \
                        "OperatingPoint":
                    op = v
            if op is None:
                stack = getattr(it, "_nout_stack", None)
                if stack:
                    stack.append(1)
                try:
                    op = findop(it, [a[0]] + [
                        v for v in a[1:]
                        if rec_of(v) is not None
                        and text_of(
                            fields(v).get("Type", "")) ==
                        "OperatingSpec"])
                finally:
                    if stack:
                        stack.pop()
            d = fields(sys)
            info = struct({
                "Type": "linearizeInfo",
                "Offsets": struct({
                    "dx": np.zeros((1, 2)),
                    "x": d.get("X0", np.zeros((1, 2))),
                    "u": d.get("U0", sc(0.0)),
                    "y": d.get("Y0", sc(0.0))}),
                "Simulated": sc(1.0)})
            outs = [sys, op, info][:nout(it)]
            return multi_out(it, outs)
        return sys

    def plant_ss(it, iface):
        out = delegate("linearize", it, [plain(iface)])
        return fields(out)

    def iface_transfer(name, kind):
        def fn(it, a):
            if not a or rec_of(a[0]) is None or text_of(
                    fields(a[0]).get("Type", "")) not in (
                    "slLinearizer", "slTuner"):
                return delegate(name, it, a)
            iface = a[0]
            d = fields(iface)
            points = cell_list(d["Points"])
            base = plant_ss(it, iface)
            A = np.asarray(base["A"], dtype=float)
            B = np.asarray(base["B"], dtype=float)
            C = np.asarray(base["C"], dtype=float)
            D = np.asarray(base["D"], dtype=float)
            K = num(d, "K", 1.0)
            if kind == "io":
                if len(a) < 3:
                    err(name, "inputs و outputs لازم است")
                for v in a[1:3]:
                    for p in text_list(name, v):
                        if points and p not in points:
                            err(name,
                                f"نقطه یافت نشد: {p}")
                return wrap_ss(base)
            if len(a) < 2:
                err(name, "نقطه لازم است")
            for p in text_list(name, a[1]):
                if points and p not in points:
                    err(name, f"نقطه یافت نشد: {p}")
            if kind == "loop":
                sign = scalar(name, a[2], "sign") \
                    if len(a) >= 3 else -1.0
                out = dict(base)
                out.update(A=A, B=B, C=sign * K * C,
                           D=sign * K * D)
                out.pop("Poles", None)
                out.pop("DCGain", None)
                return wrap_ss(out)
            denom = 1.0 + K * D[0, 0]
            if abs(denom) < 1e-14:
                err(name, "حلقه تکین است")
            Acl = A - B @ (K * C) / denom
            if kind == "sens":
                Bcl = -B * K / denom
                Dcl = np.array([[1.0 / denom]])
            else:  # comp
                Bcl = B * K / denom
                Dcl = np.array([[K * D[0, 0] / denom]])
            out = dict(base)
            out.update(A=Acl, B=Bcl, C=C / denom, D=Dcl)
            out.pop("Poles", None)
            out.pop("DCGain", None)
            return wrap_ss(out)
        return fn

    # ---------- interface mutation (D5) ----------
    def point_name(name, a):
        if len(a) == 2:
            v = a[1]
            if is_struct(v) and "Block" in fields(v):
                return [fields(v)["Block"]]
            return text_list(name, v)
        if len(a) == 3:
            blk = text_arg(name, a[1], "block")
            port = scalar(name, a[2], "port")
            if port < 1 or port != int(port):
                err(name, "port عدد صحیح مثبت باشد")
            return [f"{blk}/{int(port)}"]
        err(name, "interface و نام لازم است")

    def mutate_names(name, field, add=True):
        def fn(it, a):
            if not a or rec_of(a[0]) is None:
                err(name, "رابط slLinearizer/slTuner لازم است")
            names = point_name(name, a)
            return add_names(a[0], field, names, add)
        return fn

    def remove_all(field):
        def fn(it, a):
            if len(a) != 1 or rec_of(a[0]) is None:
                err("removeAll", "رابط لازم است")
            d = fields(a[0])
            d[field] = CellArray([[]])
            d["Num" + field] = sc(0.0)
            return a[0]
        return fn

    def get_names(name, field):
        def fn(it, a):
            if a and rec_of(a[0]) is not None and \
                    field in fields(a[0]):
                return fields(a[0])[field]
            if name == "getPoints":
                return delegate(name, it, a)
            err(name, "رابط slLinearizer/slTuner لازم است")
        return fn

    def block_mutate(name, add):
        def fn(it, a):
            if len(a) != 2 or rec_of(a[0]) is None:
                err(name, "st و block لازم است")
            st = a[0]
            names = text_list(name, a[1])
            d = fields(st)
            cur = cell_list(d["TunedBlocks"])
            rec = rec_of(st)
            if add:
                for n in names:
                    if n not in cur:
                        cur.append(n)
                        rec["gains"].setdefault(n, 1.0)
            else:
                for n in names:
                    if n not in cur:
                        err(name, f"بلوک یافت نشد: {n}")
                    cur.remove(n)
                    rec["gains"].pop(n, None)
                    rec["params"].pop(n, None)
            d["TunedBlocks"] = CellArray([cur])
            d["NumBlocks"] = sc(float(len(cur)))
            sync_gain(st)
            return st
        return fn

    def sync_gain(st):
        rec = rec_of(st)
        d = fields(st)
        if rec["gains"]:
            k = 1.0
            for v in rec["gains"].values():
                k *= v
            d["K"] = sc(k)

    def require_block(name, st, blk):
        if blk not in cell_list(fields(st)["TunedBlocks"]):
            err(name, f"بلوک یافت نشد: {blk}")

    def get_block_value(it, a):
        if a and rec_of(a[0]) is not None and text_of(
                fields(a[0]).get("Type", "")) == "slTuner":
            st = a[0]
            rec = rec_of(st)
            if len(a) == 1:
                return struct({
                    b: sc(rec["gains"].get(b, 1.0))
                    for b in cell_list(
                        fields(st)["TunedBlocks"])})
            blk = text_arg("getBlockValue", a[1], "block")
            require_block("getBlockValue", st, blk)
            return sc(rec["gains"].get(blk, 1.0))
        return delegate("getBlockValue", it, a)

    def set_block_value(it, a):
        if a and rec_of(a[0]) is not None and text_of(
                fields(a[0]).get("Type", "")) == "slTuner":
            if len(a) != 3:
                err("setBlockValue", "st و block و value لازم است")
            st, blk = a[0], text_arg(
                "setBlockValue", a[1], "block")
            require_block("setBlockValue", st, blk)
            rec_of(st)["gains"][blk] = scalar(
                "setBlockValue", a[2], "value")
            sync_gain(st)
            return st
        return delegate("setBlockValue", it, a)

    def get_tuned_value(it, a):
        if not a or rec_of(a[0]) is None:
            err("getTunedValue", "st لازم است")
        return get_block_value(it, a)

    def set_tuned_value(it, a):
        if not a or rec_of(a[0]) is None:
            err("setTunedValue", "st لازم است")
        st = a[0]
        if len(a) == 2 and is_struct(a[1]):
            for k, v in fields(a[1]).items():
                require_block("setTunedValue", st, k)
                rec_of(st)["gains"][k] = scalar(
                    "setTunedValue", v, k)
            sync_gain(st)
            return st
        return set_block_value(it, a)

    def get_block_param(it, a):
        if len(a) != 2 or rec_of(a[0]) is None:
            err("getBlockParam", "st و block لازم است")
        st, blk = a[0], text_arg(
            "getBlockParam", a[1], "block")
        require_block("getBlockParam", st, blk)
        rec = rec_of(st)
        if blk in rec["params"]:
            return rec["params"][blk]
        return struct({
            "Type": "realp", "Name": blk,
            "Value": sc(rec["gains"].get(blk, 1.0)),
            "Simulated": sc(1.0)})

    def set_block_param(it, a):
        if not a or rec_of(a[0]) is None:
            err("setBlockParam", "st لازم است")
        st = a[0]
        rec = rec_of(st)
        if len(a) == 1:
            rec["params"] = {}
            return st
        if len(a) % 2 == 0:
            blk = text_arg("setBlockParam", a[1], "block")
            require_block("setBlockParam", st, blk)
            rec["params"].pop(blk, None)
            return st
        for i in range(1, len(a), 2):
            blk = text_arg("setBlockParam", a[i], "block")
            require_block("setBlockParam", st, blk)
            rec["params"][blk] = a[i + 1]
        return st

    def write_block_value(it, a):
        if len(a) not in (1, 2) or rec_of(a[0]) is None:
            err("writeBlockValue", "st لازم است")
        st = a[0]
        d = fields(st)
        rec = rec_of(st)
        blocks = cell_list(d["TunedBlocks"])
        if len(a) == 2:
            blocks = text_list("writeBlockValue", a[1])
            for b in blocks:
                require_block("writeBlockValue", st, b)
        d["Written"] = sc(1.0)
        d["WrittenGain"] = sc(num(d, "K"))
        if "WrittenGain" not in st.fields:
            st.fields.append("WrittenGain")
        model = d.get("Model", "plant")
        for b in blocks:
            gain = rec["gains"].get(b, 1.0)
            S["written"][f"{model}/{b}"] = (gain, rec["id"], b)
            S["written"][b] = (gain, rec["id"], b)
        return st

    def get_param(it, a):
        if len(a) == 2 and text_of(a[0]) in S["written"] \
                and text_of(a[1]) == "Gain":
            return sc(S["written"][text_of(a[0])][0])
        return delegate("get_param", it, a)

    def set_param(it, a):
        if len(a) == 3 and text_of(a[0]) in S["written"] \
                and text_of(a[1]) == "Gain":
            gain = scalar("set_param", a[2], "Gain")
            _, rid, blk = S["written"][text_of(a[0])]
            S["written"][text_of(a[0])] = (gain, rid, blk)
            rec = S["objs"].get(rid)
            if rec is not None:
                rec["gains"][blk] = gain
                sync_gain(rec["struct"])
            return empty()
        return delegate("set_param", it, a)

    def show_tunable(it, a):
        if a and rec_of(a[0]) is not None and text_of(
                fields(a[0]).get("Type", "")) == "slTuner":
            return get_block_value(it, [a[0]])
        return delegate("showTunable", it, a)

    # ---------- frequency response (D4) ----------
    def frestimate_options(it, a):
        out = delegate("frestimateOptions", it, a)
        d = fields(out)
        for k in ("ParallelPathDependencies",
                  "BlocksToHoldConstant"):
            if k not in d:
                d[k] = CellArray([[]])
                out.fields.append(k)
        return out

    def frestimate(it, a):
        if len(a) < 2:
            err("frestimate", "model و ورودی لازم است")
        freqs, args = None, []
        for v in a:
            if is_struct(v) and text_of(
                    fields(v).get("Type", "")).startswith(
                    "frest."):
                fd = fields(v)
                if "Frequency" not in fd:
                    err("frestimate",
                        "Frequency در ورودی frest لازم است")
                freqs = vec("frestimate", fd["Frequency"],
                            "Frequency")
            elif not is_struct(v) and text_of(v) is None:
                freqs = vec("frestimate", v, "freqs")
            else:
                args.append(convert_arg(v))
        if freqs is None:
            err("frestimate", "فرکانس یا ورودی frest لازم است")
        out = delegate("frestimate", it,
                       args + [freqs.reshape(1, -1)])
        d = dict(fields(out))
        resp = np.asarray(d["Response"]).ravel()
        d["ResponseData"] = resp.reshape(-1, 1)
        d["FrequencyUnit"] = "rad/s"
        d.setdefault("Ts", sc(0.0))
        fr = wrap(d, "frd")
        if nout(it) > 1:
            simout = struct({
                "Type": "Simulink.SimulationOutput",
                "Frequency": d["Frequency"],
                "Response": d["Response"],
                "Time": empty(), "Data": empty(),
                "Simulated": sc(1.0)})
            return multi_out(it, [fr, simout])
        return fr

    def fast_restart(it, a):
        out = delegate("fastRestartForLinearAnalysis",
                       it, a)
        d = fields(out)
        S["fast"][d.get("Model", "")] = num(
            d, "FastRestart")
        return out

    # ---------- tuning goals / systune (D6) ----------
    def goal_bounds(name, goal):
        if isinstance(goal, CellArray):
            out = []
            for g in cell_list(goal):
                out += goal_bounds(name, g)
            return out
        if is_struct(goal):
            d = fields(goal)
            for k in ("MaxSensitivity", "MaxGain",
                      "bound", "Bound", "Value"):
                if k in d:
                    return [scalar(name, d[k], k)]
            err(name, "MaxSensitivity در هدف لازم است")
        return [scalar(name, goal, "goal")]

    def eval_goal(it, a):
        if len(a) != 2:
            err("evalGoal", "goal و st لازم است")
        goal, st = a
        if rec_of(st) is None:
            err("evalGoal", "st لازم است")
        bounds = goal_bounds("evalGoal", goal)
        fs, peaks = [], []
        for b in bounds:
            if b <= 0:
                err("evalGoal", "goal مثبت باشد")
            f, peak = delegate(
                "evalGoal", it, [sc(b), plain(st)])
            fs.append(float(np.asarray(f).ravel()[0]))
            peaks.append(
                float(np.asarray(peak).ravel()[0]))
        if len(fs) == 1:
            return multi_out(it, [sc(fs[0]),
                                  sc(peaks[0])])
        return multi_out(it, [
            np.array([fs]), np.array([peaks])])

    def view_goal(it, a):
        if len(a) == 1:
            bounds = goal_bounds("viewGoal", a[0])
            return sc(bounds[0]) if bounds else empty()
        if len(a) != 2:
            err("viewGoal", "goal و st لازم است")
        # no figure is drawn (pinned remainder)
        stack = getattr(it, "_nout_stack", None)
        if stack:
            stack.append(2)
        try:
            f, _ = eval_goal(it, a)
        finally:
            if stack:
                stack.pop()
        return f

    def systune_options(it, a):
        d = {"Type": "systuneOptions", "Display": "final",
             "RandomStart": sc(0.0), "UseParallel": "off",
             "Simulated": sc(1.0)}
        for k, v in pairs("systuneOptions",
                          list(a)).items():
            if k == "Display":
                t = text_arg("systuneOptions", v, k)
                if t not in ("final", "sub", "iter",
                             "off"):
                    err("systuneOptions",
                        "Display نامعتبر است")
                d[k] = t
            elif k == "RandomStart":
                r = scalar("systuneOptions", v, k)
                if r < 0 or r != int(r):
                    err("systuneOptions",
                        "RandomStart نامنفی باشد")
                d[k] = sc(r)
            elif k == "UseParallel":
                t = text_of(v)
                if t is None:
                    t = "on" if scalar(
                        "systuneOptions", v, k) else "off"
                if t not in ("off", "auto", "on"):
                    err("systuneOptions",
                        "UseParallel نامعتبر است")
                d[k] = t
            else:
                err("systuneOptions",
                    f"ویژگی ناشناخته: {k}")
        return struct(d)

    def peak_for(it, st, k_gain, base=None):
        # unstable closed loop is not a tuning result:
        # sensitivity peak alone would reward it
        if base is None:
            base = plant_ss(it, st)
        A = np.asarray(base["A"], dtype=float)
        B = np.asarray(base["B"], dtype=float)
        C = np.asarray(base["C"], dtype=float)
        D = float(np.asarray(base["D"]).ravel()[0])
        denom = 1.0 + k_gain * D
        if abs(denom) < 1e-14:
            return math.inf
        Acl = A - B @ (k_gain * C) / denom
        if np.max(np.linalg.eigvals(Acl).real) >= 0:
            return math.inf
        p = plain(st)
        fields(p)["K"] = sc(k_gain)
        _, peak = delegate("evalGoal", it, [sc(1.0), p])
        return float(np.asarray(peak).ravel()[0])

    def systune(it, a):
        if not a or rec_of(a[0]) is None or text_of(
                fields(a[0]).get("Type", "")) != "slTuner":
            return delegate("systune", it, a)
        st = a[0]
        if len(a) < 2:
            err("systune", "هدف لازم است")
        soft = goal_bounds("systune", a[1])
        hard, opts = [], None
        for v in a[2:]:
            if is_struct(v) and text_of(
                    fields(v).get("Type", "")) == \
                    "systuneOptions":
                opts = v
            else:
                hard += goal_bounds("systune", v)
        bound = min(soft)
        if bound <= 0:
            err("systune", "goal مثبت باشد")
        # deterministic search over the scalar loop gain
        cands = [num(fields(st), "K", 1.0), 0.0]
        for sgn in (1.0, -1.0):
            cands += [sgn * float(x) for x in
                      np.logspace(-3, 3, 121)]
        base = plant_ss(it, st)
        scored = [(peak_for(it, st, k, base), k)
                  for k in cands]
        best_peak, best_k = min(scored)
        step = max(0.1, abs(best_k) * 0.5)
        iters = len(scored)
        while step > 1e-10 and iters < 600:
            improved = False
            for k in (min(1000.0, best_k + step),
                      max(-1000.0, best_k - step)):
                pk = peak_for(it, st, k, base)
                iters += 1
                if pk < best_peak - 1e-15:
                    best_peak, best_k = pk, k
                    improved = True
            if not improved:
                step *= 0.5
        tuned = copyobj757(it, [st])
        rec = rec_of(tuned)
        blocks = cell_list(fields(tuned)["TunedBlocks"])
        if blocks:
            others = 1.0
            for b in blocks[1:]:
                others *= rec["gains"].get(b, 1.0)
            rec["gains"][blocks[0]] = \
                best_k / others if others else best_k
        fields(tuned)["K"] = sc(best_k)
        f_soft = best_peak / bound
        g_hard = best_peak / min(hard) if hard \
            else -math.inf
        info = struct({
            "Type": "systuneInfo", "Run": sc(1.0),
            "Iterations": sc(float(iters)),
            "f": sc(f_soft), "Simulated": sc(1.0)})
        outs = [tuned, sc(f_soft), sc(g_hard), info]
        return multi_out(it, outs[:max(1, nout(it))])

    # ---------- ssInterpolant (D7) ----------
    def model_dict(v):
        d = fields(v)
        if not all(k in d for k in ("A", "B", "C", "D")):
            err("ssInterpolant", "مدل ss لازم است")
        return {k: copy.deepcopy(d[k]) for k in
                ("A", "B", "C", "D", "Ts", "X0", "U0",
                 "Y0", "Model") if k in d}

    def ss_interpolant(it, a):
        # step-754 scalar form, untouched
        if len(a) == 3 and all(
                not is_struct(v)
                and not isinstance(v, CellArray)
                and text_of(v) is None for v in a):
            return delegate("ssInterpolant", it, a)
        grid, models, method = None, None, "linear"
        for v in a:
            t = text_of(v)
            if t is not None:
                if t not in ("linear", "spline",
                              "pchip", "clip", "nearest"):
                    err("ssInterpolant",
                        f"روش ناشناخته: {t}")
                if t != "clip":
                    method = t
            elif isinstance(v, CellArray):
                models = [model_dict(m)
                          for m in cell_list(v)]
            elif isinstance(v, StructArray) \
                    and v.size > 1:
                models = [model_dict(
                    StructArray(v.fields, [[row]]))
                    for row in v.data[0]]
                sg = fields(StructArray(
                    v.fields, [[v.data[0][0]]])).get(
                    "SamplingGrid")
                if isinstance(sg, StructArray):
                    for k in sg.fields:
                        grid = vec("ssInterpolant",
                                   sg.data[0][0][k],
                                   "SamplingGrid")
            elif is_struct(v):
                err("ssInterpolant",
                    "آرایه یا سلول مدل‌های ss لازم است")
            else:
                grid = vec("ssInterpolant", v, "grid")
        if models is None or len(models) < 2:
            err("ssInterpolant",
                "دست‌کم دو مدل ss لازم است")
        if grid is None:
            grid = np.arange(len(models), dtype=float)
        if grid.size != len(models) or np.any(
                np.diff(grid) <= 0):
            err("ssInterpolant",
                "grid صعودی و هم‌اندازه با مدل‌ها باشد")
        d = {"Type": "lpvss",
             "Grid": grid.reshape(1, -1),
             "Models": CellArray(
                 [[struct(m) for m in models]]),
             "SamplingGrid": struct(
                 {"p": grid.reshape(1, -1)}),
             "Offsets": CellArray([[
                 struct({
                     "x": m.get("X0", np.zeros((1, 2))),
                     "u": m.get("U0", sc(0.0)),
                     "y": m.get("Y0", sc(0.0))})
                 for m in models]]),
             "InterpolationMethod": method}
        return wrap(d, "lpvss")

    def interp_entry(grid, vals, q, method):
        vals = np.asarray(vals, dtype=float)
        if method == "nearest":
            return float(vals[np.argmin(
                np.abs(grid - q))])
        if method in ("pchip", "spline") \
                and grid.size >= 3:
            from scipy.interpolate import (
                CubicSpline, PchipInterpolator)
            fn = PchipInterpolator(grid, vals) \
                if method == "pchip" else CubicSpline(
                    grid, vals, bc_type="natural")
            return float(fn(min(max(q, grid[0]),
                                grid[-1])))
        return float(np.interp(q, grid, vals))

    def sample757(it, a):
        if not a or rec_of(a[0]) is None or text_of(
                fields(a[0]).get("Type", "")) != "lpvss":
            return delegate("sample", it, a)
        lpv = a[0]
        d = fields(lpv)
        qargs = [v for v in a[1:]
                 if not (isinstance(v, np.ndarray)
                         and v.size == 0)]
        if len(qargs) != 1:
            err("sample", "نقطهٔ پارامتر لازم است")
        q = scalar("sample", qargs[0], "p")
        grid = np.asarray(d["Grid"], dtype=float).ravel()
        models = [fields(m)
                  for m in cell_list(d["Models"])]
        method = text_of(d.get(
            "InterpolationMethod", "linear")) or "linear"
        out = {"Type": "ss", "Model": "lpv",
               "Ts": sc(0.0)}
        for k in ("A", "B", "C", "D"):
            shape = np.asarray(
                models[0][k], dtype=float).shape
            stack = np.array([np.asarray(
                m[k], dtype=float) for m in models])
            vals = np.zeros(shape)
            for idx in np.ndindex(*shape):
                vals[idx] = interp_entry(
                    grid, stack[(slice(None),) + idx],
                    q, method)
            out[k] = vals
        for k in ("X0", "U0", "Y0"):
            if all(k in m for m in models):
                shape = np.asarray(
                    models[0][k], dtype=float).shape
                stack = np.array([np.asarray(
                    m[k], dtype=float) for m in models])
                vals = np.zeros(shape)
                for idx in np.ndindex(*shape):
                    vals[idx] = interp_entry(
                        grid,
                        stack[(slice(None),) + idx],
                        q, method)
                out[k] = vals
        return wrap_ss(out)

    # ---------- generic object protocol ----------
    def kind_of(v):
        rec = rec_of(v)
        return rec["kind"] if rec else None

    def class757(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return CLASS_OF[kind_of(a[0])]
        return ORIG["class"](it, a)

    def isa757(it, a):
        if len(a) == 2 and kind_of(a[0]):
            t = text_of(a[1])
            if t is not None:
                ok = {CLASS_OF[kind_of(a[0])]}
                if kind_of(a[0]) in (
                        "OperatingSpec", "OperatingPoint",
                        "slLinearizer", "slTuner"):
                    ok.add("handle")
                if kind_of(a[0]) in ("ss", "frd",
                                      "lpvss"):
                    ok.add("DynamicSystem")
                return lg(t in ok)
        return ORIG["isa"](it, a)

    def isobject757(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(True)
        return ORIG["isobject"](it, a)

    def properties757(it, a):
        if len(a) == 1:
            k = kind_of(a[0])
            if k:
                return CellArray([[n] for n in PROPS[k]])
            t = text_of(a[0])
            for kind, cls in CLASS_OF.items():
                if t == cls:
                    return CellArray(
                        [[n] for n in PROPS[kind]])
        return ORIG["properties"](it, a)

    def methods757(it, a):
        if a:
            k = kind_of(a[0])
            if k:
                return CellArray(
                    [[n] for n in METHODS[k]])
            t = text_of(a[0])
            for kind, cls in CLASS_OF.items():
                if t == cls:
                    return CellArray(
                        [[n] for n in METHODS[kind]])
        return ORIG["methods"](it, a)

    def get757(it, a):
        if a and kind_of(a[0]):
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("get", "شیء حذف شده است")
            d = fields(a[0])
            sync_nested(d)
            if len(a) == 1:
                return StructArray(
                    PROPS[kind_of(a[0])],
                    [[{k: d[k] for k in
                       PROPS[kind_of(a[0])] if k in d}]])
            t = text_arg("get", a[1], "نام ویژگی")
            if t not in d or t in METHODS[kind_of(a[0])]:
                err("get", f"ویژگی ناشناخته: {t}")
            return d[t]
        return ORIG["get"](it, a)

    def apply_prop(name, obj, prop, v):
        kind = kind_of(obj)
        d = fields(obj)
        if prop in ("X",):
            x = vec(name, v, prop)
            if x.size != 2:
                err(name, "X دو حالت دارد")
            d[prop] = x.reshape(1, 2)
        elif prop in ("U", "Y", "K", "Ts"):
            d[prop] = sc(scalar(name, v, prop))
        elif prop in ("KnownU", "KnownY"):
            d[prop] = sc(1.0 if scalar(name, v, prop)
                         else 0.0)
        elif prop in ("States", "Inputs", "Outputs",
                       "SamplingGrid"):
            if not isinstance(v, StructArray):
                err(name, f"{prop} ساختار لازم است")
            d[prop] = v
            sync_nested(d)
            return
        elif prop in ("Points", "Openings",
                      "TunedBlocks"):
            names = text_list(name, v)
            d[prop] = CellArray([names])
            d["Num" + prop if prop != "TunedBlocks"
              else "NumBlocks"] = sc(float(len(names)))
            return
        elif prop in ("A", "B", "C", "D",
                      "ResponseData", "Frequency",
                      "Grid"):
            d[prop] = np.asarray(as_array(v))
            if kind == "ss":
                for k in ("Numerator", "Denominator",
                          "Poles", "DCGain"):
                    d.pop(k, None)
                fresh = fields(wrap_ss(
                    {k: d[k] for k in
                     ("A", "B", "C", "D", "Ts")
                     if k in d}))
                for k in ("Numerator", "Denominator",
                          "Poles", "DCGain"):
                    d[k] = fresh[k]
            return
        elif prop in ("StateName", "InputName",
                      "OutputName", "Offsets"):
            d[prop] = v
            return
        elif prop == "InterpolationMethod":
            t = text_arg(name, v, prop)
            if t not in ("linear", "spline", "pchip",
                          "nearest"):
                err(name, "روش ناشناخته است")
            d[prop] = t
            return
        else:
            d[prop] = v
            return
        sync_flat(d)

    def set757(it, a):
        if a and kind_of(a[0]):
            if len(a) == 1:
                return CellArray([[n] for n in sorted(
                    WRITABLE[kind_of(a[0])])])
            for k, v in pairs("set", a[1:]).items():
                if k not in WRITABLE[kind_of(a[0])]:
                    err("set",
                        f"ویژگی '{k}' نوشتنی نیست")
                apply_prop("set", a[0], k, v)
            return a[0]
        return ORIG["set"](it, a)

    def isvalid757(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(not rec_of(a[0])["deleted"])
        return ORIG["isvalid"](it, a)

    def eq757(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(bool(kind_of(a[0]))
                      and bool(kind_of(a[1]))
                      and id_of(a[0]) == id_of(a[1]))
        return ORIG["eq"](it, a)

    def ne757(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(not (bool(kind_of(a[0]))
                           and bool(kind_of(a[1]))
                           and id_of(a[0])
                           == id_of(a[1])))
        return ORIG["ne"](it, a)

    def delete757(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec_of(a[0])["deleted"] = True
            return empty()
        return ORIG["delete"](it, a)

    def copyobj757(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            d = copy.deepcopy(fields(a[0]))
            for m in METHODS[rec["kind"]]:
                d.pop(m, None)
            d.pop("Id", None)
            d.pop("Simulated", None)
            return wrap(d, rec["kind"],
                        gains=rec["gains"],
                        params=rec["params"])
        return ORIG["copyobj"](it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        rec = rec_of(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        if rec["deleted"]:
            err("scdObject", "شیء حذف شده است")
        if prop in METHODS[rec["kind"]]:
            err("scdObject",
                f"روش '{prop}' فقط‌خواندنی است")
        if prop in WRITABLE[rec["kind"]] or prop in (
                "Pa", "Pb", "Pd", "Pe", "Pf", "Pg",
                "Ph"):
            if prop.startswith("P") and len(prop) == 2:
                x = scalar("scdObject", val, prop)
                if prop == "Pa" and x <= 0:
                    err("scdObject", "a مثبت باشد")
                if prop == "Pe" and x <= 0:
                    err("scdObject", "e مثبت باشد")
                if prop == "Pd" and x < 0:
                    err("scdObject", "d نامنفی باشد")
                fields(value)[prop] = sc(x)
            else:
                apply_prop("scdObject", value, prop, val)
            rec["struct"] = value
            return value
        if prop in PROPS[rec["kind"]] or prop in (
                "Type", "Id", "Model"):
            err("scdObject",
                f"ویژگی '{prop}' فقط‌خواندنی است")
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        rx, ry = rec_of(x), rec_of(y)
        if op in ("==", "~=") and rx is not None \
                and ry is not None:
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {
        "getOpenings": get_names("getOpenings",
                                 "Openings"),
        "removePoint": mutate_names("removePoint",
                                    "Points", add=False),
        "removeAllPoints": remove_all("Points"),
        "removeAllOpenings": remove_all("Openings"),
        "getBlockParam": get_block_param,
        "setBlockParam": set_block_param,
        "getTunedValue": get_tuned_value,
        "setTunedValue": set_tuned_value,
        "systuneOptions": systune_options,
    }
    HELP_NEW = {
        "getOpenings": (
            "openings = getOpenings(s)\n"
            "فهرست گشودگی‌های دائمی رابط خطی‌سازی یا "
            "تنظیم.\n"
            "مثال: sllin=slLinearizer('plant');"
            " addOpening(sllin,'e');"
            " o=getOpenings(sllin); s=numel(o);"),
        "removePoint": (
            "removePoint(s,pt)\n"
            "حذف نقطهٔ تحلیل از رابط؛ هندل درجا عوض "
            "می‌شود.\n"
            "مثال: sllin=slLinearizer('plant');"
            " addPoint(sllin,'y');"
            " removePoint(sllin,'y');"
            " s=sllin.NumPoints;"),
        "removeAllPoints": (
            "removeAllPoints(s)\n"
            "حذف همهٔ نقاط تحلیل رابط.\n"
            "مثال: sllin=slLinearizer('plant');"
            " addPoint(sllin,{'y','u'});"
            " removeAllPoints(sllin);"
            " s=sllin.NumPoints;"),
        "removeAllOpenings": (
            "removeAllOpenings(s)\n"
            "حذف همهٔ گشودگی‌های دائمی رابط.\n"
            "مثال: sllin=slLinearizer('plant');"
            " addOpening(sllin,'e');"
            " removeAllOpenings(sllin);"
            " s=sllin.NumOpenings;"),
        "getBlockParam": (
            "mdl = getBlockParam(st,blk)\n"
            "پارامتری‌سازی بلوک تنظیم‌شدهٔ رابط slTuner.\n"
            "مثال: st=slTuner('plant',{'C1'},'K',2);"
            " m=getBlockParam(st,'C1'); s=m.Value;"),
        "setBlockParam": (
            "setBlockParam(st,blk,tunable_mdl)\n"
            "نشاندن پارامتری‌سازی بلوک تنظیم‌شده؛ بی‌مدل "
            "به پیش‌فرض برمی‌گردد.\n"
            "مثال: st=slTuner('plant',{'C1'});"
            " setBlockParam(st,'C1',"
            "struct('Type','realp','Value',3));"
            " m=getBlockParam(st,'C1'); s=m.Value;"),
        "getTunedValue": (
            "value = getTunedValue(st,var)\n"
            "مقدار کنونی متغیر تنظیم‌شدهٔ رابط slTuner.\n"
            "مثال: st=slTuner('plant',{'C1'},'K',2);"
            " s=getTunedValue(st,'C1');"),
        "setTunedValue": (
            "setTunedValue(st,var,value)\n"
            "نشاندن مقدار متغیر تنظیم‌شده؛ هندل درجا عوض "
            "می‌شود.\n"
            "مثال: st=slTuner('plant',{'C1'});"
            " setTunedValue(st,'C1',3); s=st.K;"),
        "systuneOptions": (
            "options = systuneOptions('RandomStart',3)\n"
            "گزینه‌های systune: Display و RandomStart و "
            "UseParallel.\n"
            "مثال: o=systuneOptions('RandomStart',3);"
            " s=o.RandomStart;"),
    }
    OVERRIDES = {
        "operspec": operspec, "operpoint": operpoint,
        "findop": findop, "findopOptions": findop_options,
        "initopspec": initopspec,
        "addoutputspec": addoutputspec,
        "getStateIndex": index_fn("getStateIndex"),
        "getInputIndex": index_fn("getInputIndex"),
        "getOutputIndex": index_fn("getOutputIndex"),
        "getinputstruct": struct_fn("getinputstruct"),
        "getstatestruct": struct_fn("getstatestruct"),
        "linio": linio, "getlinio": getlinio,
        "linearize": linearize,
        "linearizeOptions": linearize_options,
        "slLinearizer": sl_linearizer,
        "addPoint": mutate_names("addPoint", "Points"),
        "addOpening": mutate_names("addOpening",
                                   "Openings"),
        "removeOpening": mutate_names(
            "removeOpening", "Openings", add=False),
        "frestimate": frestimate,
        "frestimateOptions": frestimate_options,
        "fastRestartForLinearAnalysis": fast_restart,
        "slTuner": sl_tuner,
        "addBlock": block_mutate("addBlock", True),
        "removeBlock": block_mutate("removeBlock",
                                    False),
        "writeBlockValue": write_block_value,
        "evalGoal": eval_goal, "viewGoal": view_goal,
        "ssInterpolant": ss_interpolant,
        "class": class757, "isa": isa757,
        "isobject": isobject757,
        "properties": properties757,
        "methods": methods757, "get": get757,
        "set": set757, "isvalid": isvalid757,
        "eq": eq757, "ne": ne757, "delete": delete757,
        "copyobj": copyobj757,
        "getPoints": get_names("getPoints", "Points"),
        "getBlockValue": get_block_value,
        "setBlockValue": set_block_value,
        "systune": systune,
        "getSensitivity": iface_transfer(
            "getSensitivity", "sens"),
        "getCompSensitivity": iface_transfer(
            "getCompSensitivity", "comp"),
        "getIOTransfer": iface_transfer(
            "getIOTransfer", "io"),
        "getLoopTransfer": iface_transfer(
            "getLoopTransfer", "loop"),
        "showTunable": show_tunable,
        "sample": sample757,
        "get_param": get_param, "set_param": set_param,
    }
    ARITY_FIX = {
        "findop": (-1, 2), "linearize": (-1, 3),
        "frestimate": (-1, 2), "viewGoal": (-1, 1),
        "addPoint": (-1, 1), "addOpening": (-1, 1),
        "removeOpening": (-1, 1),
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm],
                   ARITY_FIX.get(nm, ORIG_ARITY[nm]),
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
