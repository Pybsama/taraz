"""گام ۷۵۴ — هستهٔ Simulink Control Design (لاین ۲).

نامزدها سنجیده شدند: MATLAB Compiler و Simulink
Compiler و Embedded Coder و GPU Coder API نقطه‌دار
دارند (compiler.* و coder.* و gpucoder.*) و MATLAB
Report Generator و Simulink Report Generator و System
Composer و AUTOSAR Blockset و Simulink Design
Optimization و Model-Based Calibration Toolbox نیز
نقطه‌دارند (mlreportgen.* و rptgen.* و systemcomposer.*
و autosar.* و sdo.* و mbcmodel.*) و نام سادهٔ مستند
غایبشان کمتر از بیست است و Simscape Fluids و Simscape
Driveline و Simscape Battery بلوک‌محور/نقطه‌دارند و
نام سادهٔ مستند غایبشان کمتر از بیست است؛ هر هشت رد
شدند و Simulink Control Design برگزیده شد که در هیچ
فاز پیشین فازینگ نشده بود: ۲۹ نام سادهٔ مستند غایب
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد (جمع
کل هنگام بررسی ۶۰۲۸ بود و با لاین‌های موازی در حرکت
است؛ افزودهٔ این فایل دقیقاً ۲۹ است). قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: opspec=operspec(mdl)
و op=findop(mdl,opspec) و opsim=findop(mdl,10) و
io(1)=linio('mdl/Controller',1,'input') و
sys=linearize(mdl,op,io) و sysest=frestimate(mdl,io,
input) و st=slTuner(mdl,{'C1','C2'}) و addPoint و
addOpening و removeOpening روی slLinearizer و
getstatestruct/getinputstruct با time صفر و
fastRestartForLinearAnalysis(model,'on'). موتور واقعی
Simulink نیست: گیاه غیرخطی دوبعدی شبیه‌سازی‌شدهٔ
struct است (dx1=-a*x1-d*x1^3+b*u و dx2=-e*x2+f*x1 و
y=g*x2+h*u) با تریم نیوتنی، عکس لحظه‌ای RK4، ژاکوبین
تحلیلی، پاسخ بسامدی دقیق و قلهٔ حساسیت حلقه؛ هیچ مدل
سیمولینکی در کار نیست؛ مرزها در fuzz754-fa.md با D1
تا D8 ثبت است و عددی ساخته نشد. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "SimulinkControlDesign"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[x]])

    def struct(d):
        return StructArray(list(d), [[d]])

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

    def text(name, v, what="متن"):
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

    def fields_of(name, v, types=None):
        if not (isinstance(v, StructArray) and v.size == 1
                and "Type" in v.fields):
            err(name, "شیء Simulink Control Design لازم است")
        d = v.data[0][0]
        if types and d["Type"] not in types:
            err(name, f"نوع {d['Type']} اینجا مجاز نیست")
        return d

    def num(d, k):
        return float(np.asarray(d[k], dtype=float).ravel()[0])

    def cell_list(v):
        if isinstance(v, CellArray):
            return [c for row in v.data for c in row]
        return []

    def text_list(name, v):
        if text_of(v) is not None:
            return [text_of(v)]
        if isinstance(v, CellArray):
            return [text(name, c, "نام") for c in cell_list(v)]
        err(name, "نام یا سلول نام‌ها لازم است")

    # ---------- simulated nonlinear plant ----------
    PARAMS = ("a", "b", "d", "e", "f", "g", "h")
    DEFAULTS = {"a": 1.0, "b": 1.0, "d": 0.1, "e": 2.0,
                "f": 1.0, "g": 1.0, "h": 0.0}

    def plant_dict(model="plant", **kw):
        p = dict(DEFAULTS)
        p.update(kw)
        d = {"Type": "scdPlant", "Model": model}
        for k in PARAMS:
            d["P" + k] = sc(p[k])
        d["X"] = np.zeros((1, 2))
        d["U"] = sc(0.0)
        d["K"] = sc(1.0)
        return d

    def check_params(name, d):
        p = {k: num(d, "P" + k) for k in PARAMS}
        if p["a"] <= 0 or p["e"] <= 0 or p["d"] < 0:
            err(name, "a و e مثبت و d نامنفی باشند")
        return p

    def apply_pairs(name, d, rest, extra=()):
        for k, v in pairs(name, rest).items():
            if k in PARAMS:
                d["P" + k] = sc(scalar(name, v, k))
            elif k == "X":
                x = vec(name, v, "X")
                if x.size != 2:
                    err(name, "X دو حالت دارد")
                d["X"] = x.reshape(1, 2)
            elif k in ("U", "K"):
                d[k] = sc(scalar(name, v, k))
            elif k in extra:
                d[k] = v
            else:
                err(name, f"ویژگی ناشناخته: {k}")
        check_params(name, d)
        return d

    def as_plant(name, v, rest=()):
        if isinstance(v, StructArray):
            d = dict(fields_of(name, v))
            if "Pa" not in d:
                err(name, "گیاه شبیه‌سازی‌شده لازم است")
            return apply_pairs(name, d, list(rest))
        model = text(name, v, "model")
        return apply_pairs(name, plant_dict(model),
                           list(rest))

    def output_of(p, x, u):
        return p["g"] * x[1] + p["h"] * u

    def steady_x1(p, u):
        # Newton on a*x + d*x^3 = b*u (monotone)
        x = p["b"] * u / p["a"]
        for _ in range(100):
            r = p["a"] * x + p["d"] * x ** 3 - p["b"] * u
            if abs(r) < 1e-15:
                break
            x -= r / (p["a"] + 3 * p["d"] * x ** 2)
        return x

    def trim(name, d):
        p = check_params(name, d)
        known_u = bool(num(d, "KnownU")) \
            if "KnownU" in d else False
        known_y = bool(num(d, "KnownY")) \
            if "KnownY" in d else False
        u = num(d, "U")
        if known_y and not known_u:
            # exact cubic in x1 after eliminating u, root
            # closest to the specification guess; Newton
            # fallback for degenerate coefficients
            y = num(d, "Y")
            guess = float(np.asarray(d["X"], dtype=float)
                          .ravel()[0])
            x1 = None
            if abs(p["b"]) > 1e-14:
                c3 = p["h"] * p["d"] / p["b"]
                c1 = p["g"] * p["f"] / p["e"] \
                    + p["h"] * p["a"] / p["b"]
                if abs(c3) > 1e-14:
                    roots = np.roots([c3, 0.0, c1, -y])
                    real = [r.real for r in roots
                            if abs(r.imag) < 1e-9]
                    if real:
                        x1 = min(real,
                                 key=lambda r: abs(r - guess))
                elif abs(c1) > 1e-14:
                    x1 = y / c1
            if x1 is not None:
                u = (p["a"] * x1 + p["d"] * x1 ** 3) \
                    / p["b"]
                x = np.array([x1, p["f"] * x1 / p["e"]])
                return x, u, output_of(p, x, u)
            x1 = guess
            for _ in range(100):
                r1 = p["a"] * x1 + p["d"] * x1 ** 3 \
                    - p["b"] * u
                r2 = p["g"] * p["f"] * x1 / p["e"] \
                    + p["h"] * u - y
                if max(abs(r1), abs(r2)) < 1e-15:
                    break
                J = np.array(
                    [[p["a"] + 3 * p["d"] * x1 ** 2,
                      -p["b"]],
                     [p["g"] * p["f"] / p["e"], p["h"]]])
                try:
                    step = np.linalg.solve(
                        J, np.array([r1, r2]))
                except np.linalg.LinAlgError:
                    err(name, "تریم تکین است")
                x1 -= step[0]
                u -= step[1]
            x = np.array([x1, p["f"] * x1 / p["e"]])
        else:
            x1 = steady_x1(p, u)
            x = np.array([x1, p["f"] * x1 / p["e"]])
            if known_y and abs(output_of(p, x, u)
                               - num(d, "Y")) > 1e-9:
                err(name, "مشخصهٔ ورودی و خروجی ناسازگار است")
        return x, u, output_of(p, x, u)

    def op_dict(d, x, u):
        p = check_params("findop", d)
        out = dict(d)
        out["Type"] = "OperatingPoint"
        out["X"] = np.asarray(x, dtype=float).reshape(1, 2)
        out["U"] = sc(u)
        out["Y"] = sc(output_of(p, np.asarray(x), u))
        out["KnownU"] = sc(1.0)
        out["KnownY"] = sc(1.0)
        return out

    def jacobian(p, x):
        A = np.array([[-(p["a"] + 3 * p["d"] * x[0] ** 2),
                       0.0],
                      [p["f"], -p["e"]]])
        B = np.array([[p["b"]], [0.0]])
        C = np.array([[0.0, p["g"]]])
        D = np.array([[p["h"]]])
        return A, B, C, D

    def freq_resp(p, x, w):
        s = 1j * np.asarray(w, dtype=float)
        return p["g"] * p["f"] * p["b"] / (
            (s + p["a"] + 3 * p["d"] * x[0] ** 2)
            * (s + p["e"])) + p["h"]

    # ---------- operating points ----------
    def operspec(it, a):
        if not a:
            err("operspec", "model لازم است")
        d = as_plant("operspec", a[0], a[1:])
        d["Type"] = "OperatingSpec"
        if "KnownU" not in d:
            d["KnownU"] = sc(0.0)
        if "KnownY" not in d:
            d["KnownY"] = sc(0.0)
        if "Y" not in d:
            d["Y"] = sc(0.0)
        d["NumOutputs"] = sc(1.0)
        d["OutputBlocks"] = CellArray([["y"]])
        return struct(d)

    def operpoint(it, a):
        if not a:
            err("operpoint", "model لازم است")
        d = as_plant("operpoint", a[0], a[1:])
        x = np.asarray(d["X"], dtype=float).ravel()
        return struct(op_dict(d, x, num(d, "U")))

    def findop_options(it, a):
        d = {"Type": "findopOptions",
             "DisplayReport": "on", "Tolerance": sc(1e-9)}
        for k, v in pairs("findopOptions", list(a)).items():
            if k == "DisplayReport":
                t = text("findopOptions", v, k)
                if t not in ("on", "off"):
                    err("findopOptions",
                        "DisplayReport on/off باشد")
                d[k] = t
            elif k == "Tolerance":
                tol = scalar("findopOptions", v, k)
                if tol <= 0:
                    err("findopOptions", "Tolerance مثبت باشد")
                d[k] = sc(tol)
            else:
                err("findopOptions", f"ویژگی ناشناخته: {k}")
        return struct(d)

    def findop(it, a):
        if not a:
            err("findop", "model لازم است")
        spec = None
        t_snap = None
        for v in a[1:]:
            if isinstance(v, StructArray):
                dv = fields_of("findop", v)
                if dv["Type"] == "OperatingSpec":
                    spec = dv
                elif dv["Type"] != "findopOptions":
                    err("findop", "opspec یا options لازم است")
            else:
                t_snap = scalar("findop", v, "t")
        if isinstance(a[0], StructArray) \
                and fields_of("findop", a[0])["Type"] \
                == "OperatingSpec":
            spec = fields_of("findop", a[0])
            d = dict(spec)
        else:
            d = as_plant("findop", a[0])
            if spec is not None:
                d = dict(spec)
        if t_snap is not None:
            if t_snap < 0:
                err("findop", "t نامنفی باشد")
            p = check_params("findop", d)
            x = np.asarray(d["X"], dtype=float).ravel() \
                .astype(float)
            u = num(d, "U")

            def rhs(x):
                return np.array([
                    -p["a"] * x[0] - p["d"] * x[0] ** 3
                    + p["b"] * u,
                    -p["e"] * x[1] + p["f"] * x[0]])

            n = max(1, int(math.ceil(t_snap / 0.001)))
            hstep = t_snap / n if t_snap else 0.0
            for _ in range(n):
                k1 = rhs(x)
                k2 = rhs(x + hstep / 2 * k1)
                k3 = rhs(x + hstep / 2 * k2)
                k4 = rhs(x + hstep * k3)
                x = x + hstep / 6 * (k1 + 2 * k2 + 2 * k3
                                     + k4)
            return struct(op_dict(d, x, u))
        x, u, _ = trim("findop", d)
        return struct(op_dict(d, x, u))

    def initopspec(it, a):
        if len(a) != 2:
            err("initopspec", "opspec و op لازم است")
        d = dict(fields_of("initopspec", a[0],
                           ("OperatingSpec",)))
        op = fields_of("initopspec", a[1],
                       ("OperatingPoint", "OperatingSpec"))
        d["X"] = np.asarray(op["X"], dtype=float)
        d["U"] = sc(num(op, "U"))
        return struct(d)

    def addoutputspec(it, a):
        if len(a) not in (2, 3):
            err("addoutputspec", "opspec و block لازم است")
        d = dict(fields_of("addoutputspec", a[0],
                           ("OperatingSpec",)))
        block = text("addoutputspec", a[1], "block")
        if len(a) == 3 and scalar("addoutputspec", a[2],
                                  "port") < 1:
            err("addoutputspec", "port مثبت باشد")
        blocks = cell_list(d["OutputBlocks"]) + [block]
        d["OutputBlocks"] = CellArray([blocks])
        d["NumOutputs"] = sc(float(len(blocks)))
        return struct(d)

    def index_of(name, a, kind):
        if len(a) not in (2, 3):
            err(name, "opspec و block لازم است")
        d = fields_of(name, a[0],
                      ("OperatingSpec", "OperatingPoint"))
        block = text(name, a[1], "block")
        tail = block.rsplit("/", 1)[-1]
        if kind == "state":
            if tail in ("x1", "State1"):
                return sc(1.0)
            if tail in ("x2", "State2"):
                return sc(2.0)
            err(name, f"حالت ناشناخته: {block}")
        if kind == "input":
            if tail in ("u", "Input", "In1"):
                return sc(1.0)
            err(name, f"ورودی ناشناخته: {block}")
        blocks = cell_list(d.get("OutputBlocks",
                                 CellArray([["y"]])))
        if block in blocks:
            return sc(float(blocks.index(block) + 1))
        if tail in ("y", "Output", "Out1"):
            return sc(1.0)
        err(name, f"خروجی ناشناخته: {block}")

    def get_state_index(it, a):
        return index_of("getStateIndex", a, "state")

    def get_input_index(it, a):
        return index_of("getInputIndex", a, "input")

    def get_output_index(it, a):
        return index_of("getOutputIndex", a, "output")

    def getinputstruct(it, a):
        if len(a) != 1:
            err("getinputstruct", "op لازم است")
        d = fields_of("getinputstruct", a[0],
                      ("OperatingPoint", "OperatingSpec"))
        return struct({"Type": "inputStruct",
                       "values": sc(num(d, "U")),
                       "time": sc(0.0)})

    def getstatestruct(it, a):
        if len(a) != 1:
            err("getstatestruct", "op لازم است")
        d = fields_of("getstatestruct", a[0],
                      ("OperatingPoint", "OperatingSpec"))
        return struct({
            "Type": "stateStruct",
            "values": np.asarray(d["X"], dtype=float),
            "time": sc(0.0)})

    # ---------- linearization ----------
    IO_TYPES = ("input", "output", "openinput",
                "openoutput", "none", "looptransfer")

    def linio(it, a):
        if len(a) not in (2, 3):
            err("linio", "block و port و type لازم است")
        block = text("linio", a[0], "block")
        port = scalar("linio", a[1], "port")
        if port < 1 or port != int(port):
            err("linio", "port عدد صحیح مثبت باشد")
        io_type = text("linio", a[2], "type") \
            if len(a) == 3 else "output"
        if io_type not in IO_TYPES:
            err("linio", f"نوع ناشناخته: {io_type}")
        return struct({"Type": "LinearizationIO",
                       "Block": block, "Port": sc(port),
                       "IOType": io_type})

    def getlinio(it, a):
        if len(a) != 1:
            err("getlinio", "model لازم است")
        d = as_plant("getlinio", a[0])
        return struct({
            "Type": "LinearizationIOSet",
            "Model": d["Model"], "Count": sc(2.0),
            "Blocks": CellArray(
                [[d["Model"] + "/Controller",
                  d["Model"] + "/Plant"]]),
            "Types": CellArray([["input", "openoutput"]])})

    def linearize_options(it, a):
        d = {"Type": "LinearizeOptions",
             "SampleTime": sc(-1.0),
             "Algorithm": "blockbyblock"}
        for k, v in pairs("linearizeOptions",
                          list(a)).items():
            if k == "SampleTime":
                d[k] = sc(scalar("linearizeOptions", v, k))
            elif k == "Algorithm":
                t = text("linearizeOptions", v, k)
                if t not in ("blockbyblock",
                             "numericalperturbation"):
                    err("linearizeOptions",
                        f"الگوریتم ناشناخته: {t}")
                d[k] = t
            else:
                err("linearizeOptions",
                    f"ویژگی ناشناخته: {k}")
        return struct(d)

    def resolve_op(name, a):
        """Return (plant dict, x, u) from model/spec/op."""
        d = None
        op = None
        rest = []
        for v in a:
            if isinstance(v, StructArray):
                dv = fields_of(name, v)
                if dv["Type"] == "OperatingPoint":
                    op = dv
                elif dv["Type"] in ("OperatingSpec",
                                    "scdPlant", "slLinearizer",
                                    "slTuner"):
                    if d is None:
                        d = dv
                elif dv["Type"] in ("LinearizationIO",
                                    "LinearizationIOSet",
                                    "LinearizeOptions",
                                    "frestimateOptions",
                                    "findopOptions"):
                    pass
                else:
                    err(name, f"ورودی ناشناخته: {dv['Type']}")
            elif text_of(v) is not None and d is None:
                d = plant_dict(text(name, v, "model"))
            else:
                rest.append(v)
        if op is not None:
            d = op
        if d is None:
            err(name, "model لازم است")
        d = dict(d)
        if op is not None or d["Type"] == "OperatingPoint":
            x = np.asarray(d["X"], dtype=float).ravel()
            return d, x, num(d, "U"), rest
        x, u, _ = trim(name, d)
        return d, x, u, rest

    def linearize(it, a):
        if not a:
            err("linearize", "model لازم است")
        d, x, u, _ = resolve_op("linearize", a)
        p = check_params("linearize", d)
        A, B, C, D = jacobian(p, x)
        poles = np.sort(np.linalg.eigvals(A).real)
        dc = float((C @ np.linalg.solve(-A, B) + D)[0, 0]) \
            if np.linalg.det(A) != 0 else math.inf
        return struct({
            "Type": "LinearModel", "Model": d["Model"],
            "A": A, "B": B, "C": C, "D": D,
            "X0": x.reshape(1, 2), "U0": sc(u),
            "Y0": sc(output_of(p, x, u)),
            "Poles": poles.reshape(1, -1),
            "DCGain": sc(dc), "Ts": sc(0.0)})

    def iface_dict(kind, model, d):
        out = dict(d)
        out["Type"] = kind
        out["Model"] = model
        out["Points"] = CellArray([[]])
        out["Openings"] = CellArray([[]])
        out["NumPoints"] = sc(0.0)
        out["NumOpenings"] = sc(0.0)
        return out

    def sl_linearizer(it, a):
        if not a:
            err("slLinearizer", "model لازم است")
        d = as_plant("slLinearizer", a[0], a[1:])
        return struct(iface_dict("slLinearizer",
                                 d["Model"], d))

    def iface_update(name, a, field, add=True):
        if len(a) != 2:
            err(name, "interface و نام لازم است")
        d = dict(fields_of(name, a[0],
                           ("slLinearizer", "slTuner")))
        names = text_list(name, a[1])
        cur = cell_list(d[field])
        if add:
            for n in names:
                if n not in cur:
                    cur.append(n)
        else:
            for n in names:
                if n not in cur:
                    err(name, f"نام یافت نشد: {n}")
                cur.remove(n)
        d[field] = CellArray([cur])
        d["Num" + field] = sc(float(len(cur)))
        return struct(d)

    def add_point(it, a):
        return iface_update("addPoint", a, "Points")

    def add_opening(it, a):
        return iface_update("addOpening", a, "Openings")

    def remove_opening(it, a):
        return iface_update("removeOpening", a, "Openings",
                            add=False)

    # ---------- frequency response estimation ----------
    def frestimate_options(it, a):
        d = {"Type": "frestimateOptions",
             "UseParallel": "off"}
        for k, v in pairs("frestimateOptions",
                          list(a)).items():
            if k == "UseParallel":
                t = text("frestimateOptions", v, k)
                if t not in ("on", "off"):
                    err("frestimateOptions",
                        "UseParallel on/off باشد")
                d[k] = t
            else:
                err("frestimateOptions",
                    f"ویژگی ناشناخته: {k}")
        return struct(d)

    def frestimate(it, a):
        if len(a) < 2:
            err("frestimate", "model و فرکانس لازم است")
        freqs = None
        args = []
        for v in a:
            if not isinstance(v, StructArray) \
                    and text_of(v) is None:
                freqs = vec("frestimate", v, "freqs")
            else:
                args.append(v)
        if freqs is None or np.any(freqs < 0):
            err("frestimate", "فرکانس نامنفی لازم است")
        d, x, u, _ = resolve_op("frestimate", args)
        p = check_params("frestimate", d)
        resp = freq_resp(p, x, freqs)
        return struct({
            "Type": "FrequencyResponse",
            "Model": d["Model"],
            "Frequency": freqs.reshape(1, -1),
            "Response": resp.reshape(1, -1),
            "Magnitude": np.abs(resp).reshape(1, -1),
            "Phase": np.angle(resp).reshape(1, -1),
            "X0": x.reshape(1, 2), "U0": sc(u)})

    def fast_restart(it, a):
        if len(a) != 2:
            err("fastRestartForLinearAnalysis",
                "model و on/off لازم است")
        d = as_plant("fastRestartForLinearAnalysis", a[0])
        mode = text("fastRestartForLinearAnalysis", a[1],
                    "mode")
        if mode not in ("on", "off"):
            err("fastRestartForLinearAnalysis",
                "mode on/off باشد")
        return struct({
            "Type": "fastRestart", "Model": d["Model"],
            "FastRestart": sc(1.0 if mode == "on" else 0.0)})

    # ---------- tuning interface ----------
    def sl_tuner(it, a):
        if len(a) < 2:
            err("slTuner", "model و tuned blocks لازم است")
        blocks = text_list("slTuner", a[1])
        d = as_plant("slTuner", a[0], a[2:])
        out = iface_dict("slTuner", d["Model"], d)
        out["TunedBlocks"] = CellArray([blocks])
        out["NumBlocks"] = sc(float(len(blocks)))
        out["Written"] = sc(0.0)
        return struct(out)

    def block_update(name, a, add=True):
        if len(a) != 2:
            err(name, "st و block لازم است")
        d = dict(fields_of(name, a[0], ("slTuner",)))
        names = text_list(name, a[1])
        cur = cell_list(d["TunedBlocks"])
        if add:
            for n in names:
                if n not in cur:
                    cur.append(n)
        else:
            for n in names:
                if n not in cur:
                    err(name, f"بلوک یافت نشد: {n}")
                cur.remove(n)
        d["TunedBlocks"] = CellArray([cur])
        d["NumBlocks"] = sc(float(len(cur)))
        return struct(d)

    def add_block(it, a):
        return block_update("addBlock", a, add=True)

    def remove_block(it, a):
        return block_update("removeBlock", a, add=False)

    def write_block_value(it, a):
        if len(a) != 1:
            err("writeBlockValue", "st لازم است")
        d = dict(fields_of("writeBlockValue", a[0],
                           ("slTuner",)))
        d["Written"] = sc(1.0)
        d["WrittenGain"] = sc(num(d, "K"))
        return struct(d)

    def goal_value(name, a):
        if len(a) != 2:
            err(name, "goal و st لازم است")
        bound = scalar(name, a[0], "goal")
        if bound <= 0:
            err(name, "goal مثبت باشد")
        d = fields_of(name, a[1], ("slTuner",))
        p = check_params(name, d)
        x, u, _ = trim(name, d)
        w = np.logspace(-2, 2, 401)
        loop = num(d, "K") * freq_resp(p, x, w)
        peak = float(np.max(np.abs(1.0 / (1.0 + loop))))
        return peak / bound, peak

    def eval_goal(it, a):
        f, peak = goal_value("evalGoal", a)
        return multi_out(it, [sc(f), sc(peak)])

    def view_goal(it, a):
        f, _ = goal_value("viewGoal", a)
        return sc(f)

    def ss_interpolant(it, a):
        if len(a) != 3:
            err("ssInterpolant",
                "grid و values و query لازم است")
        grid = vec("ssInterpolant", a[0], "grid")
        vals = vec("ssInterpolant", a[1], "values")
        xq = vec("ssInterpolant", a[2], "query")
        if grid.size != vals.size or grid.size < 2 \
                or np.any(np.diff(grid) <= 0):
            err("ssInterpolant",
                "grid صعودی و هم‌اندازه با values باشد")
        return np.interp(xq, grid, vals).reshape(1, -1)

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["operspec"] = reg(
        "operspec", operspec,
        "مشخصهٔ نقطهٔ کار گیاه شبیه‌سازی‌شده.",
        "spec=operspec('plant','a',2,'d',0.5);"
        " s=spec.Pa;", (-1, 1))
    FNS["operpoint"] = reg(
        "operpoint", operpoint,
        "نقطهٔ کار از حالت و ورودی داده‌شده.",
        "op=operpoint('plant','X',[1 2],'U',3);"
        " s=op.Y;", (-1, 1))
    FNS["findop"] = reg(
        "findop", findop,
        "تریم ماندگار نیوتنی یا عکس لحظه‌ای RK4.",
        "spec=operspec('plant'); spec.KnownU=1;"
        " spec.U=2; op=findop('plant',spec); s=op.X(1);",
        (-1, 1))
    FNS["findopOptions"] = reg(
        "findopOptions", findop_options,
        "گزینه‌های findop: DisplayReport و Tolerance.",
        "o=findopOptions('DisplayReport','off');"
        " s=o.Tolerance;", (-1, 1))
    FNS["initopspec"] = reg(
        "initopspec", initopspec,
        "مقداردهی مشخصه از نقطهٔ کار.",
        "spec=initopspec(operspec('plant'),"
        "operpoint('plant','X',[1 2],'U',3));"
        " s=spec.U;", (2, 1))
    FNS["addoutputspec"] = reg(
        "addoutputspec", addoutputspec,
        "افزودن مشخصهٔ خروجی به opspec.",
        "spec=addoutputspec(operspec('plant'),"
        "'plant/Plant',1); s=spec.NumOutputs;", (2, 1))
    FNS["getStateIndex"] = reg(
        "getStateIndex", get_state_index,
        "شاخص حالت x1/x2 در opspec.",
        "s=getStateIndex(operspec('plant'),'x2');",
        (2, 1))
    FNS["getInputIndex"] = reg(
        "getInputIndex", get_input_index,
        "شاخص ورودی u در opspec.",
        "s=getInputIndex(operspec('plant'),'u');",
        (2, 1))
    FNS["getOutputIndex"] = reg(
        "getOutputIndex", get_output_index,
        "شاخص خروجی y در opspec.",
        "s=getOutputIndex(operspec('plant'),'y');",
        (2, 1))
    FNS["getinputstruct"] = reg(
        "getinputstruct", getinputstruct,
        "ساختار ورودی نقطهٔ کار با time صفر.",
        "u=getinputstruct(operpoint('plant','U',3));"
        " s=u.values;", (1, 1))
    FNS["getstatestruct"] = reg(
        "getstatestruct", getstatestruct,
        "ساختار حالت نقطهٔ کار با time صفر.",
        "x=getstatestruct(operpoint('plant',"
        "'X',[1 2])); s=x.values(2);", (1, 1))
    FNS["linio"] = reg(
        "linio", linio,
        "نقطهٔ ورودی/خروجی خطی‌سازی.",
        "io=linio('plant/Controller',1,'input');"
        " s=io.Port;", (-1, 1))
    FNS["getlinio"] = reg(
        "getlinio", getlinio,
        "نقاط خطی‌سازی پیش‌فرض گیاه شبیه‌سازی‌شده.",
        "io=getlinio('plant'); s=io.Count;", (1, 1))
    FNS["linearize"] = reg(
        "linearize", linearize,
        "خطی‌سازی ژاکوبین تحلیلی در نقطهٔ کار.",
        "spec=operspec('plant'); spec.KnownU=1;"
        " spec.U=1; sys=linearize('plant',"
        "findop('plant',spec)); s=sys.A(1,1);", (-1, 1))
    FNS["linearizeOptions"] = reg(
        "linearizeOptions", linearize_options,
        "گزینه‌های خطی‌سازی: SampleTime و Algorithm.",
        "o=linearizeOptions('SampleTime',0);"
        " s=o.SampleTime;", (-1, 1))
    FNS["slLinearizer"] = reg(
        "slLinearizer", sl_linearizer,
        "رابط خطی‌سازی دسته‌ای گیاه شبیه‌سازی‌شده.",
        "sllin=slLinearizer('plant');"
        " s=sllin.NumPoints;", (-1, 1))
    FNS["addPoint"] = reg(
        "addPoint", add_point,
        "افزودن نقطهٔ تحلیل؛ رابط تازه برمی‌گردد.",
        "sllin=addPoint(slLinearizer('plant'),'y');"
        " s=sllin.NumPoints;", (2, 1))
    FNS["addOpening"] = reg(
        "addOpening", add_opening,
        "افزودن گشودگی دائمی حلقه؛ رابط تازه برمی‌گردد.",
        "sllin=addOpening(slLinearizer('plant'),'e');"
        " s=sllin.NumOpenings;", (2, 1))
    FNS["removeOpening"] = reg(
        "removeOpening", remove_opening,
        "حذف گشودگی دائمی؛ رابط تازه برمی‌گردد.",
        "sllin=addOpening(slLinearizer('plant'),'e');"
        " sllin=removeOpening(sllin,'e');"
        " s=sllin.NumOpenings;", (2, 1))
    FNS["frestimate"] = reg(
        "frestimate", frestimate,
        "پاسخ بسامدی دقیق در فرکانس‌های داده‌شده.",
        "fr=frestimate('plant',[0.1 1 10]);"
        " s=fr.Magnitude(2);", (-1, 1))
    FNS["frestimateOptions"] = reg(
        "frestimateOptions", frestimate_options,
        "گزینه‌های frestimate: UseParallel.",
        "o=frestimateOptions('UseParallel','off');"
        " s=strcmp(o.UseParallel,'off');", (-1, 1))
    FNS["fastRestartForLinearAnalysis"] = reg(
        "fastRestartForLinearAnalysis", fast_restart,
        "پرچم fast restart تحلیل خطی گیاه شبیه‌سازی‌شده.",
        "r=fastRestartForLinearAnalysis('plant','on');"
        " s=r.FastRestart;", (2, 1))
    FNS["slTuner"] = reg(
        "slTuner", sl_tuner,
        "رابط تنظیم گیاه شبیه‌سازی‌شده با بهرهٔ K.",
        "st=slTuner('plant',{'C1','C2'},'K',2);"
        " s=st.NumBlocks;", (-1, 1))
    FNS["addBlock"] = reg(
        "addBlock", add_block,
        "افزودن بلوک تنظیم؛ رابط تازه برمی‌گردد.",
        "st=addBlock(slTuner('plant',{'C1'}),'C2');"
        " s=st.NumBlocks;", (2, 1))
    FNS["removeBlock"] = reg(
        "removeBlock", remove_block,
        "حذف بلوک تنظیم؛ رابط تازه برمی‌گردد.",
        "st=removeBlock(slTuner('plant',"
        "{'C1','C2'}),'C2'); s=st.NumBlocks;", (2, 1))
    FNS["writeBlockValue"] = reg(
        "writeBlockValue", write_block_value,
        "ثبت بهرهٔ تنظیم‌شده؛ مدل واقعی نوشته نمی‌شود.",
        "st=writeBlockValue(slTuner('plant',{'C1'},"
        "'K',2)); s=st.WrittenGain;", (1, 1))
    FNS["evalGoal"] = reg(
        "evalGoal", eval_goal,
        "[f,peak] قلهٔ حساسیت نرمال‌شده بر کران هدف.",
        "[f,peak]=evalGoal(2,slTuner('plant',{'C1'}));"
        " s=f;", (2, 2))
    FNS["viewGoal"] = reg(
        "viewGoal", view_goal,
        "مقدار هدف حساسیت؛ نمودار کشیده نمی‌شود.",
        "s=viewGoal(2,slTuner('plant',{'C1'}));",
        (2, 1))
    FNS["ssInterpolant"] = reg(
        "ssInterpolant", ss_interpolant,
        "درون‌یابی خطی شبکه‌ای مقادیر مدل LPV.",
        "v=ssInterpolant([0 1 2],[0 10 30],0.5); s=v;",
        (3, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
