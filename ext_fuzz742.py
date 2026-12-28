"""گام ۷۴۲ — هستهٔ RF PCB Toolbox (لاین ۲).

نامزدها سنجیده شدند: Simulink Test و Requirements و
System Composer و AUTOSAR APIشان سراسر نقطه‌دار است
(sltest.* و slreq.* و systemcomposer.* و autosar.* که به
BUILTINS نمی‌رسند) و Vehicle Dynamics Blockset و Simscape
نام سادهٔ مستند غایبشان کمتر از بیست است (Simscape فقط
sscbuild/sscmirror/sscprotect/sscclean/sscnew و صورت‌های
قدیمی ssc_* و subsystem2ssc و sl_postprocess) و
Simulink Real-Time و Embedded Coder و MATLAB Coder و
GPU Coder و Simulink Design Verifier و Polyspace در
گام‌های پیشین صادقانه رد شده بودند؛ RF PCB Toolbox
برگزیده شد که در هیچ فاز پیشین فازینگ نشده بود: ۳۰ نام
سادهٔ مستند غایب پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۹۱۷ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۳۰
است). قراردادها از صفحه‌های رسمی MathWorks RF PCB
خوانده شد: pcbComponent با Name پیش‌فرض 'MyPCB' و
BoardThickness ‏۰٫۰۰۱۶ و FeedDiameter ‏۰٫۰۰۲۵ و
microstripLine با Length ‏۰٫۰۲۰۰ و Width ‏۰٫۰۰۵۰ و
Height ‏۰٫۰۰۱۶ و GroundPlaneWidth ‏۰٫۰۳۰۰ و بستر Teflon
و coplanarWaveguide با Length ‏۰٫۰۲۳۱ و
coupledMicrostripLine با Length ‏۰٫۰۲۷۱ و Width ‏۰٫۰۰۵۱
و Spacing ‏۰٫۰۰۴۶ و wilkinsonSplitter با
PortLineLength ‏۰٫۰۰۶۰ و PortLineWidth ‏۰٫۰۰۴۹ و
SplitLineLength ‏۰٫۰۳۰۰ و SplitLineWidth ‏۰٫۰۰۲۸ و
Resistance ‏۱۰۰ و spiralInductor با InnerDiameter
‏۵e-4 و Width و Spacing ‏۲٫۵e-4 و NumTurns ‏۴ و
getZ0 برای سه خط انتقال و getZEven و getZOdd و
propagationDelay و rlgc و pcbcascade و pcbElement و
gerberWrite و gerberRead و PCBReader و PCBWriter و
شکل‌های traceRectangular و traceTee و traceCross و
traceSpiral و traceTapered و traceStep و radial و
delta و curve. موتور واقعی RF PCB نیست: اشیاء struct
با هستهٔ تحلیلی رفتاری‌اند (میکرواستریپ Hammerstad،
CPW نگاشت همدیس با انتگرال بیضوی کامل از راه AGM،
کوپل‌شده با عامل کوپلینگ نمایی ساده) و Gerber رجیستری
درون‌حافظه‌ای است؛ مرزها در fuzz742-fa.md با D1 تا D8
ثبت است و عددی ساخته نشد. نام‌های موجود dielectric و
metal و sparameters و design و area و show override
نشدند. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""

import math

C0 = 299792458.0
MU0 = 4e-7 * math.pi


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "RF PCB"

    S = {"gerber": {}}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def scalar(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def vec(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size == 0 or not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a.reshape(1, -1)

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

    TEXT_KEYS = {"Name", "Shape", "SpiralShape",
                 "Revision", "FeedViaModel"}

    def make(name, defaults, a, extra=None):
        """Struct object: defaults overridden by name-value
        pairs; dimensional values must be positive."""
        vals = dict(defaults)
        for k, v in pairs(name, a).items():
            if k not in defaults:
                err(name, f"ویژگی ناشناخته: {k}")
            if k in TEXT_KEYS:
                t = text_of(v)
                if t is None or not t:
                    err(name, f"{k} متن لازم است")
                vals[k] = t
            elif isinstance(defaults[k], (list, tuple)):
                arr = vec(name, v, k)
                if np.any(arr <= 0):
                    err(name, f"{k} مثبت باشد")
                vals[k] = arr
            else:
                x = scalar(name, v, k)
                if k not in ("CenterX", "CenterY") and x <= 0:
                    err(name, f"{k} مثبت باشد")
                vals[k] = x
        if extra:
            vals.update(extra(vals))
        fields = ["Type"] + list(vals)
        d = {"Type": name}
        for k, v in vals.items():
            if isinstance(v, str):
                d[k] = v
            elif isinstance(v, (list, tuple)):
                d[k] = np.asarray(v, dtype=float).reshape(1, -1)
            elif isinstance(v, np.ndarray):
                d[k] = v
            else:
                d[k] = sc(v)
        return struct(fields, d)

    def fields_of(name, v, types=None):
        if not (isinstance(v, StructArray) and v.size == 1
                and "Type" in v.fields):
            err(name, "شیء RF PCB لازم است")
        d = v.data[0][0]
        if types and d["Type"] not in types:
            err(name, f"نوع {d['Type']} اینجا مجاز نیست")
        return d

    def num(d, k):
        return float(np.asarray(d[k], dtype=float).ravel()[0])

    # ---------- analytic core ----------
    def microstrip(w, h, er):
        """Hammerstad-Jensen closed form: (Z0, eps_eff)."""
        u = w / h
        ee = (er + 1) / 2 + (er - 1) / 2 * (
            1 + 12 / u) ** -0.5
        if u < 1:
            ee += (er - 1) / 2 * 0.04 * (1 - u) ** 2
            z0 = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
        else:
            z0 = 120 * math.pi / (math.sqrt(ee) * (
                u + 1.393 + 0.667 * math.log(u + 1.444)))
        return z0, ee

    def ellip_k(k):
        """Complete elliptic integral K(k) by AGM."""
        a, b = 1.0, math.sqrt(max(0.0, 1 - k * k))
        for _ in range(60):
            a, b = (a + b) / 2, math.sqrt(a * b)
            if abs(a - b) < 1e-16:
                break
        return math.pi / (2 * a)

    def cpw(w, s, er):
        """Conformal-mapping CPW: (Z0, eps_eff)."""
        k = w / (w + 2 * s)
        ee = (er + 1) / 2
        z0 = 30 * math.pi / math.sqrt(ee) * (
            ellip_k(math.sqrt(1 - k * k)) / ellip_k(k))
        return z0, ee

    def line_params(name, d):
        """(Z0, eps_eff, length) for the three line types."""
        t = d["Type"]
        er = num(d, "EpsilonR")
        if t == "microstripLine":
            z0, ee = microstrip(num(d, "Width"),
                                num(d, "Height"), er)
        elif t == "coplanarWaveguide":
            z0, ee = cpw(num(d, "Width"),
                         num(d, "Spacing"), er)
        elif t == "coupledMicrostripLine":
            z0, ee = microstrip(num(d, "Width"),
                                num(d, "Height"), er)
            ze, zo = coupled_z(d)
            z0 = math.sqrt(ze * zo)
        else:
            err(name, f"خط انتقال نیست: {t}")
        return z0, ee, num(d, "Length")

    def coupled_z(d):
        z0, _ = microstrip(num(d, "Width"),
                           num(d, "Height"),
                           num(d, "EpsilonR"))
        c = math.exp(-num(d, "Spacing") / num(d, "Height"))
        return z0 * (1 + c), z0 * (1 - c)

    LINES = ("microstripLine", "coplanarWaveguide",
             "coupledMicrostripLine")

    # ---------- constructors ----------
    def pcb_component(it, a):
        return make("pcbComponent", {
            "Name": "MyPCB", "Revision": "v1.0",
            "BoardThickness": 0.0016,
            "FeedDiameter": 0.0025, "NumPorts": 2,
            "NumLayers": 3, "EpsilonR": 2.1}, a)

    def microstrip_line(it, a):
        return make("microstripLine", {
            "Length": 0.0200, "Width": 0.0050,
            "Height": 0.0016, "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a)

    def coplanar(it, a):
        return make("coplanarWaveguide", {
            "Length": 0.0231, "Width": 0.0047,
            "Spacing": 0.0005, "Height": 0.0016,
            "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a)

    def coupled(it, a):
        return make("coupledMicrostripLine", {
            "Length": 0.0271, "Width": 0.0051,
            "Spacing": 0.0046, "Height": 0.0016,
            "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a)

    def wilkinson(it, a):
        return make("wilkinsonSplitter", {
            "Shape": "Rectangular",
            "PortLineLength": 0.0060,
            "PortLineWidth": 0.0049,
            "SplitLineLength": 0.0300,
            "SplitLineWidth": 0.0028,
            "ResistorLength": 0.0020, "Resistance": 100.0,
            "Height": 0.0016, "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a)

    def wilkinson_unequal(it, a):
        return make("wilkinsonSplitterUnequal", {
            "Shape": "Rectangular",
            "PortLineLength": 0.0060,
            "PortLineWidth": 0.0049,
            "SplitLineLength": 0.0279,
            "SplitLineWidth": [0.0014, 0.0049],
            "MatchLineLength": 0.0277,
            "MatchLineWidth": [0.0039, 0.0066],
            "ResistorLength": 0.0020, "Resistance": 106.0,
            "Height": 0.0016, "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a)

    def wilkinson_wideband(it, a):
        def extra(v):
            n = int(round(v["NumSections"]))
            if n < 2 or n > 7:
                err("wilkinsonSplitterWideband",
                    "NumSections میان ۲ و ۷ باشد")
            return {}
        return make("wilkinsonSplitterWideband", {
            "Shape": "Rectangular", "NumSections": 3,
            "PortLineLength": 0.0060,
            "PortLineWidth": 0.0049,
            "SplitLineLength": 0.0300,
            "SplitLineWidth": [0.000855, 0.0014, 0.0021],
            "ResistorLength": 0.0020,
            "Resistance": [100.0, 183.40, 141.42],
            "Height": 0.0016, "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a, extra)

    def coupler_branchline(it, a):
        return make("couplerBranchline", {
            "PortLineLength": 0.0060,
            "PortLineWidth": 0.0049,
            "SeriesLineLength": 0.0300,
            "SeriesLineWidth": 0.0028,
            "ShuntLineLength": 0.0300,
            "ShuntLineWidth": 0.0049,
            "Height": 0.0016, "GroundPlaneWidth": 0.0400,
            "EpsilonR": 2.1}, a)

    def coupler_directional(it, a):
        return make("couplerDirectional", {
            "Length": 0.0271, "Width": 0.0051,
            "Spacing": 0.0010, "Height": 0.0016,
            "GroundPlaneWidth": 0.0300,
            "EpsilonR": 2.1}, a)

    def spiral_inductor(it, a):
        def extra(v):
            # modified Wheeler, square spiral
            n = v["NumTurns"]
            d_out = (v["InnerDiameter"]
                     + 2 * n * v["Width"]
                     + 2 * (n - 1) * v["Spacing"])
            d_avg = (d_out + v["InnerDiameter"]) / 2
            rho = ((d_out - v["InnerDiameter"])
                   / (d_out + v["InnerDiameter"]))
            ind = (2.34 * MU0 * n * n * d_avg
                   / (1 + 2.75 * rho))
            return {"OuterDiameter": d_out,
                    "Inductance": ind}
        return make("spiralInductor", {
            "SpiralShape": "Square",
            "InnerDiameter": 5e-4, "Width": 2.5e-4,
            "Spacing": 2.5e-4, "NumTurns": 4,
            "Height": 0.0010,
            "GroundPlaneLength": 0.0056,
            "GroundPlaneWidth": 0.0056,
            "EpsilonR": 2.1}, a, extra)

    # ---------- shapes ----------
    def shape(name, defaults, area_fn):
        def fn(it, a):
            return make(name, defaults, a,
                        lambda v: {"Area": area_fn(v)})
        return fn

    trace_rectangular = shape(
        "traceRectangular",
        {"Length": 0.0200, "Width": 0.0050,
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: v["Length"] * v["Width"])
    trace_tee = shape(
        "traceTee",
        {"Length": 0.0200, "Width": 0.0050,
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: v["Length"] * v["Width"]
        + v["Width"] * max(v["Length"] - v["Width"], 0.0))
    trace_cross = shape(
        "traceCross",
        {"Length": 0.0200, "Width": 0.0050,
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: 2 * v["Length"] * v["Width"]
        - v["Width"] ** 2)
    trace_spiral = shape(
        "traceSpiral",
        {"InnerDiameter": 5e-4, "Width": 2.5e-4,
         "Spacing": 2.5e-4, "NumTurns": 4,
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: v["Width"] * sum(
            4 * (v["InnerDiameter"]
                 + 2 * i * (v["Width"] + v["Spacing"]))
            for i in range(int(round(v["NumTurns"])))))
    trace_tapered = shape(
        "traceTapered",
        {"Length": 0.0200, "Width": [0.0050, 0.0025],
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: v["Length"] * float(
            np.asarray(v["Width"], float).mean()))
    trace_step = shape(
        "traceStep",
        {"Length": [0.0100, 0.0100],
         "Width": [0.0050, 0.0025],
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: float(np.sum(
            np.asarray(v["Length"], float)
            * np.asarray(v["Width"], float))))
    radial = shape(
        "radial",
        {"Radius": 0.0100, "Angle": 90.0,
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: 0.5 * v["Radius"] ** 2
        * math.radians(v["Angle"]))
    delta = shape(
        "delta",
        {"Length": 0.0200, "Width": 0.0050,
         "CenterX": 0.0, "CenterY": 0.0},
        lambda v: 0.5 * v["Length"] * v["Width"])
    curve = shape(
        "curve",
        {"Radius": 0.0100, "Width": 0.0050,
         "Angle": 90.0, "CenterX": 0.0, "CenterY": 0.0},
        lambda v: math.radians(v["Angle"])
        * v["Radius"] * v["Width"])

    # ---------- analysis ----------
    def get_z0(it, a):
        if len(a) != 1:
            err("getZ0", "یک خط انتقال لازم است")
        d = fields_of("getZ0", a[0], LINES)
        return sc(line_params("getZ0", d)[0])

    def get_z_even(it, a):
        if len(a) != 1:
            err("getZEven", "یک خط کوپل‌شده لازم است")
        d = fields_of("getZEven", a[0],
                      ("coupledMicrostripLine",))
        return sc(coupled_z(d)[0])

    def get_z_odd(it, a):
        if len(a) != 1:
            err("getZOdd", "یک خط کوپل‌شده لازم است")
        d = fields_of("getZOdd", a[0],
                      ("coupledMicrostripLine",))
        return sc(coupled_z(d)[1])

    def propagation_delay(it, a):
        if len(a) not in (1, 2):
            err("propagationDelay", "یک خط انتقال لازم است")
        d = fields_of("propagationDelay", a[0], LINES)
        _, ee, length = line_params("propagationDelay", d)
        return sc(length * math.sqrt(ee) / C0)

    def rlgc(it, a):
        if len(a) not in (1, 2):
            err("rlgc", "خط انتقال و بسامد لازم است")
        d = fields_of("rlgc", a[0], LINES)
        if len(a) == 2 and scalar("rlgc", a[1],
                                   "Frequency") <= 0:
            err("rlgc", "Frequency مثبت باشد")
        z0, ee, _ = line_params("rlgc", d)
        vp = C0 / math.sqrt(ee)
        # lossless PEC behavioural core: R = G = 0
        return multi_out(it, [sc(0.0), sc(z0 / vp),
                              sc(0.0), sc(1.0 / (z0 * vp))])

    def pcb_cascade(it, a):
        if len(a) < 2:
            err("pcbcascade", "دست‌کم دو جزء لازم است")
        total_len = 0.0
        max_w = 0.0
        types = []
        for v in a:
            d = fields_of("pcbcascade", v)
            types.append(d["Type"])
            if "Length" in d:
                total_len += num(d, "Length")
            elif "SplitLineLength" in d:
                total_len += num(d, "SplitLineLength")
            if "Width" in d:
                w = np.asarray(d["Width"], float)
                max_w = max(max_w, float(w.max()))
        return struct(
            ["Type", "Length", "Width", "NumComponents",
             "Components"],
            {"Type": "pcbcascade", "Length": sc(total_len),
             "Width": sc(max_w),
             "NumComponents": sc(len(a)),
             "Components": CellArray([[t] for t in types])})

    PORTS = {"microstripLine": 2, "coplanarWaveguide": 2,
             "coupledMicrostripLine": 4,
             "wilkinsonSplitter": 3,
             "wilkinsonSplitterUnequal": 3,
             "wilkinsonSplitterWideband": 3,
             "couplerBranchline": 4,
             "couplerDirectional": 4, "spiralInductor": 2,
             "pcbComponent": 2, "pcbcascade": 2}

    def pcb_element(it, a):
        if len(a) != 1:
            err("pcbElement", "یک جزء لازم است")
        d = fields_of("pcbElement", a[0])
        z0 = line_params("pcbElement", d)[0] \
            if d["Type"] in LINES else 50.0
        return struct(
            ["Type", "ElementType", "NumPorts", "Z0"],
            {"Type": "pcbElement",
             "ElementType": d["Type"],
             "NumPorts": sc(PORTS.get(d["Type"], 2)),
             "Z0": sc(z0)})

    # ---------- Gerber (in-memory registry) ----------
    def gerber_write(it, a):
        if len(a) not in (1, 2):
            err("gerberWrite", "جزء و نام فایل لازم است")
        d = fields_of("gerberWrite", a[0])
        fname = text_of(a[1]) if len(a) == 2 \
            else "pcb742.gbr"
        if not fname:
            err("gerberWrite", "نام فایل متن لازم است")
        S["gerber"][fname] = d["Type"]
        return fname

    def gerber_read(it, a):
        if len(a) != 1:
            err("gerberRead", "نام فایل لازم است")
        fname = text_of(a[0])
        if fname is None or fname not in S["gerber"]:
            err("gerberRead", f"فایل Gerber نیست: {fname}")
        return struct(
            ["Type", "FileName", "ElementType"],
            {"Type": "PCBReader", "FileName": fname,
             "ElementType": S["gerber"][fname]})

    def pcb_reader(it, a):
        if len(a) > 1:
            err("PCBReader", "نام فایل لازم است")
        fname = text_of(a[0]) if a else ""
        if fname is None:
            err("PCBReader", "نام فایل متن لازم است")
        return struct(
            ["Type", "FileName", "NumLayers"],
            {"Type": "PCBReader", "FileName": fname,
             "NumLayers": sc(3)})

    def pcb_writer(it, a):
        if len(a) > 1:
            err("PCBWriter", "یک جزء لازم است")
        etype = ""
        if a:
            etype = fields_of("PCBWriter", a[0])["Type"]
        return struct(
            ["Type", "ElementType", "NumLayers"],
            {"Type": "PCBWriter", "ElementType": etype,
             "NumLayers": sc(3)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["pcbComponent"] = reg(
        "pcbComponent", pcb_component,
        "ساخت جزء PCB چندلایه با نام و ضخامت برد.",
        "p=pcbComponent(); s=p.BoardThickness;", (-1, 1))
    FNS["microstripLine"] = reg(
        "microstripLine", microstrip_line,
        "خط انتقال میکرواستریپ با Length و Width و Height.",
        "m=microstripLine(); s=m.Width;", (-1, 1))
    FNS["coplanarWaveguide"] = reg(
        "coplanarWaveguide", coplanar,
        "موجبر هم‌صفحه با Width و Spacing.",
        "c=coplanarWaveguide(); s=c.Length;", (-1, 1))
    FNS["coupledMicrostripLine"] = reg(
        "coupledMicrostripLine", coupled,
        "خط میکرواستریپ کوپل‌شده با Spacing.",
        "c=coupledMicrostripLine(); s=c.Spacing;", (-1, 1))
    FNS["wilkinsonSplitter"] = reg(
        "wilkinsonSplitter", wilkinson,
        "تقسیم‌کنندهٔ ویلکینسون برابر با Resistance ‏۱۰۰.",
        "w=wilkinsonSplitter(); s=w.Resistance;", (-1, 1))
    FNS["wilkinsonSplitterUnequal"] = reg(
        "wilkinsonSplitterUnequal", wilkinson_unequal,
        "تقسیم‌کنندهٔ ویلکینسون نابرابر.",
        "w=wilkinsonSplitterUnequal(); s=w.Resistance;",
        (-1, 1))
    FNS["wilkinsonSplitterWideband"] = reg(
        "wilkinsonSplitterWideband", wilkinson_wideband,
        "تقسیم‌کنندهٔ ویلکینسون پهن‌باند چندبخشی.",
        "w=wilkinsonSplitterWideband(); s=w.NumSections;",
        (-1, 1))
    FNS["couplerBranchline"] = reg(
        "couplerBranchline", coupler_branchline,
        "کوپلر شاخه‌خطی چهارپورت.",
        "c=couplerBranchline(); s=c.SeriesLineWidth;",
        (-1, 1))
    FNS["couplerDirectional"] = reg(
        "couplerDirectional", coupler_directional,
        "کوپلر جهتی میکرواستریپ.",
        "c=couplerDirectional(); s=c.Spacing;", (-1, 1))
    FNS["spiralInductor"] = reg(
        "spiralInductor", spiral_inductor,
        "سلف مارپیچ صفحه‌ای با Inductance تحلیلی Wheeler.",
        "i=spiralInductor(); s=i.NumTurns;", (-1, 1))
    FNS["traceRectangular"] = reg(
        "traceRectangular", trace_rectangular,
        "رد مستطیلی با Length و Width و Area.",
        "t=traceRectangular(); s=t.Area;", (-1, 1))
    FNS["traceTee"] = reg(
        "traceTee", trace_tee, "رد تی‌شکل با Area تحلیلی.",
        "t=traceTee(); s=t.Area;", (-1, 1))
    FNS["traceCross"] = reg(
        "traceCross", trace_cross,
        "رد صلیبی با Area تحلیلی.",
        "t=traceCross(); s=t.Area;", (-1, 1))
    FNS["traceSpiral"] = reg(
        "traceSpiral", trace_spiral,
        "رد مارپیچ با NumTurns و Area تحلیلی.",
        "t=traceSpiral(); s=t.Area;", (-1, 1))
    FNS["traceTapered"] = reg(
        "traceTapered", trace_tapered,
        "رد مخروطی با Width دوتایی و Area.",
        "t=traceTapered(); s=t.Area;", (-1, 1))
    FNS["traceStep"] = reg(
        "traceStep", trace_step,
        "رد پله‌ای با Length و Width دوتایی و Area.",
        "t=traceStep(); s=t.Area;", (-1, 1))
    FNS["radial"] = reg(
        "radial", radial,
        "شکل شعاعی با Radius و Angle درجه و Area.",
        "t=radial(); s=t.Area;", (-1, 1))
    FNS["delta"] = reg(
        "delta", delta, "شکل دلتا با Area نصف L*W.",
        "t=delta(); s=t.Area;", (-1, 1))
    FNS["curve"] = reg(
        "curve", curve,
        "شکل خمیده با Radius و Width و Angle و Area.",
        "t=curve(); s=t.Area;", (-1, 1))
    FNS["pcbcascade"] = reg(
        "pcbcascade", pcb_cascade,
        "آبشاری‌کردن جزءهای PCB؛ طول کل جمع است.",
        "c=pcbcascade(microstripLine(),microstripLine());"
        " s=c.Length;", (-1, 1))
    FNS["getZ0"] = reg(
        "getZ0", get_z0,
        "امپدانس مشخصهٔ خط انتقال (Hammerstad/همدیس).",
        "s=getZ0(microstripLine());", (1, 1))
    FNS["getZEven"] = reg(
        "getZEven", get_z_even,
        "امپدانس مد زوج خط کوپل‌شده.",
        "s=getZEven(coupledMicrostripLine());", (1, 1))
    FNS["getZOdd"] = reg(
        "getZOdd", get_z_odd,
        "امپدانس مد فرد خط کوپل‌شده.",
        "s=getZOdd(coupledMicrostripLine());", (1, 1))
    FNS["propagationDelay"] = reg(
        "propagationDelay", propagation_delay,
        "تأخیر انتشار خط: L*sqrt(eps_eff)/c.",
        "s=propagationDelay(microstripLine());", (-1, 1))
    FNS["rlgc"] = reg(
        "rlgc", rlgc,
        "[R,L,G,C] بر واحد طول؛ هستهٔ بی‌تلف R=G=0.",
        "[r,l,g,c]=rlgc(microstripLine(),1e9); s=l;",
        (-1, 4))
    FNS["gerberWrite"] = reg(
        "gerberWrite", gerber_write,
        "نوشتن Gerber؛ در تراز رجیستری درون‌حافظه‌ای.",
        "s=strcmp(gerberWrite(pcbComponent(),'b742.gbr'),"
        "'b742.gbr');", (-1, 1))
    FNS["gerberRead"] = reg(
        "gerberRead", gerber_read,
        "خواندن Gerber نوشته‌شده؛ در تراز از رجیستری.",
        "gerberWrite(pcbComponent(),'b742r.gbr');"
        " s=strcmp(gerberRead('b742r.gbr').Type,"
        "'PCBReader');", (1, 1))
    FNS["PCBReader"] = reg(
        "PCBReader", pcb_reader,
        "خوانندهٔ فایل PCB/Gerber.",
        "r=PCBReader('b742.gbr'); s=r.NumLayers;",
        (-1, 1))
    FNS["PCBWriter"] = reg(
        "PCBWriter", pcb_writer,
        "نویسندهٔ تعریف برد PCB از جزء دوبعدی.",
        "w=PCBWriter(pcbComponent()); s=w.NumLayers;",
        (-1, 1))
    FNS["pcbElement"] = reg(
        "pcbElement", pcb_element,
        "تبدیل جزء PCB به عنصر مدار RF با NumPorts و Z0.",
        "e=pcbElement(wilkinsonSplitter()); s=e.NumPorts;",
        (1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
