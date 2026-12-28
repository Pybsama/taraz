# -*- coding: utf-8 -*-
"""گام ۷۴۵ — سازگاری RF PCB Toolbox (لاین ۱):
نقص‌های D1 تا D8 گام ۷۴۲ (fuzz742-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz742؛ mr.py دست نخورد.
رجیستری گام ۷۴۲ بسته است، پس این فایل جزءها را در
رجیستری کناری خودش نگه می‌دارد (IDهای بالای ۷۴۵۰۰۰۰۰۰)
و سازنده‌ها را با همان پیش‌فرض‌های مستند گام ۷۴۲
بازمی‌سازد تا کلاس و نحو متدی و انتساب ویژگی و عملگر
بولی شکل و فایل واقعی Gerber عدد واقعی داشته باشند.
۴ نام تازهٔ مستند (غیبت هر ۴ پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد): current و charge و
layout و feedCurrent. نام‌های shapes و coupling و
isolation و directivity و inductance و capacitance به
صورت تابع ساخته نشدند (سند تابع‌بودنشان در این گام
قطعی نشد) و صادقانه غایب‌اند؛ coupling و isolation و
directivity ویژگی کوپلرها و Inductance و Capacitance
ویژگی spiralInductor شدند. قراردادها از صفحه‌های رسمی
MathWorks RF PCB خوانده شد: کلاس‌های هم‌نام سازنده،
design حول بسامد با Z0 و LineLength، sparameters جزء
در بسامد، gerberWrite و gerberRead فایل Gerber،
Substrate از جنس dielectric و Conductor از جنس metal،
عملگرهای + و - و & شکل‌ها و add و subtract و
intersect و area شکل، current و charge و layout و
show و mesh و feedCurrent.
D1 بسته: class نام مستند هر جزء را می‌دهد، نحو متدی و
get و set و properties و methods و isa و isobject و
eq و ne و isvalid و copyobj و delete برقرار است و
pcbComponent فیلدهای Layers و FeedLocations و
BoardShape و FeedViaModel و ViaLocations دارد؛ شیء
واقعی کلاس نیست و دسترسی ویژگی پس از delete خطا
نمی‌دهد و سنجاق دارد و class pcbcascade حدس برچسب‌خورده
است. D2 نیمه‌بسته: getZ0 و propagationDelay با بسامد
پراکندگی رفتاری Getsingerگونه و rlgc با Substrate و
Conductor صریح تلفات هادی و دی‌الکتریک دارد، ولی
getZ0 پیش‌فرض مستند ۴۷٫۶۱۴۵ (MoM) با هستهٔ
Hammerstad اینجا ۵۰٫۸۰ می‌شود و سنجاق گام ۷۴۲ ماند و
شیء پیش‌فرض بی‌مادهٔ صریح همچنان ایستا و بی‌تلف است
تا سبد فازینگ ۷۴۲ بر آن بنا شده است. D3 بسته:
gerberWrite فایل واقعی RS-274X می‌نویسد و gerberRead
آن و Gerber بیگانهٔ ساده را می‌خواند و PCBReader و
PCBWriter روی همان فایل کار می‌کنند؛ ODB++ و Allegro
نیست و سنجاق دارد. D4 بسته: design برای خط‌ها و
wilkinson و branchline و couplerDirectional و
spiralInductor ابعاد را از بسامد و Z0 و LineLength و
Coupling و Inductance حل می‌کند و روی آنتن به رفتار
پیشین واگذار می‌شود؛ واحد LineLength موج‌راهنما حدس
برچسب‌خورده است. D5 نیمه‌بسته: sparameters تحلیلی
خط انتقال و شبکهٔ گرهی wilkinson و branchline و مد
زوج/فرد کوپل‌شده و سلف سری است و روی داده و فایل به
رفتار پیشین واگذار می‌شود، ولی MoM/FEM نیست و
coupling و isolation و directivity ویژگی در بسامد
مرکزی‌اند نه تابع. D6 بسته: + و - و & و add و
subtract و intersect شکل‌ها با مساحت دقیق چندضلعی
(برش قائم و بازه‌ها) و area و Center برقرار است؛
شکل خمیده چندضلعی تقریبی است و مساحت بولی آن تقریبی
می‌ماند. D7 بسته: Substrate dielectric و Conductor
metal در سازنده و انتساب به Z0 و تلفات می‌رسند و
Layers چندلایهٔ pcbComponent میانگین ضخامت‌وزن
گذردهی می‌دهد؛ کاتالوگ مواد و ناهمسانگردی نیست.
D8 نیمه‌بسته: current و charge پروفایل تحلیلی موج
رونده و feedCurrent از Zin و layout و show خلاصهٔ
هندسه است و mesh بی‌خروجی یادداشت صریح می‌دهد و با
خروجی خطای صادقانه؛ حل‌گر MoM و مش واقعی و نمودار
سه‌بعدی نیست و سنجاق ماند. حدس‌های برچسب‌خورده در
متن فایل‌اند: شکل خروجی current و charge و layout،
تحریک ۱ ولت feedCurrent، تقریب خط انتقال
pcbComponent در sparameters، فعال‌شدن تلفات فقط با
مادهٔ صریح، و قالب نظر G04 در Gerber برای نوع جزء.
هیچ معنای ساختگی تمام‌بسته اعلام نشد.
"""
import copy
import math
import os
import re

C0 = 299792458.0
MU0 = 4e-7 * math.pi
EPS0 = 8.8541878128e-12


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "RF PCB"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _title, _names in _mr._HELP_CATEGORIES:
        for _n in _names:
            ORIG_CAT.setdefault(_n, _title)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "next": 745000001}

    LINES = ("microstripLine", "coplanarWaveguide",
             "coupledMicrostripLine")
    SHAPES = ("traceRectangular", "traceTee",
              "traceCross", "traceSpiral",
              "traceTapered", "traceStep", "radial",
              "delta", "curve", "pcbShape")
    COMPONENTS = ("pcbComponent",) + LINES + (
        "wilkinsonSplitter", "wilkinsonSplitterUnequal",
        "wilkinsonSplitterWideband", "couplerBranchline",
        "couplerDirectional", "spiralInductor",
        "pcbcascade", "pcbElement")
    PORTS = {"microstripLine": 2, "coplanarWaveguide": 2,
             "coupledMicrostripLine": 4,
             "wilkinsonSplitter": 3,
             "wilkinsonSplitterUnequal": 3,
             "wilkinsonSplitterWideband": 3,
             "couplerBranchline": 4,
             "couplerDirectional": 4, "spiralInductor": 2,
             "pcbComponent": 2, "pcbcascade": 2,
             "pcbElement": 2}
    GENERIC_M = ("properties", "methods", "get", "set",
                 "isvalid", "delete", "copyobj", "isa",
                 "isobject", "eq", "ne")
    RF_M = ("sparameters", "current", "charge", "layout",
            "show", "mesh", "feedCurrent", "gerberWrite")
    METHODS = {}
    for _k in LINES:
        METHODS[_k] = ("getZ0", "propagationDelay",
                       "rlgc", "design") + RF_M + GENERIC_M
    METHODS["coupledMicrostripLine"] += ("getZEven",
                                         "getZOdd")
    for _k in ("wilkinsonSplitter",
               "wilkinsonSplitterUnequal",
               "wilkinsonSplitterWideband",
               "couplerBranchline", "couplerDirectional",
               "spiralInductor"):
        METHODS[_k] = ("design",) + RF_M + GENERIC_M
    METHODS["pcbComponent"] = RF_M + GENERIC_M
    METHODS["pcbcascade"] = RF_M + GENERIC_M
    METHODS["pcbElement"] = RF_M + GENERIC_M
    for _k in SHAPES:
        METHODS[_k] = ("area", "add", "subtract",
                       "intersect", "layout", "show",
                       "gerberWrite") + GENERIC_M
    METHODS["PCBReader"] = ("show", "layout") + GENERIC_M
    METHODS["PCBWriter"] = ("show", "gerberWrite") \
        + GENERIC_M

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def empty():
        return np.empty((0, 0))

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

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def cell_items(v):
        if isinstance(v, CellArray):
            return [v.data[i][j]
                    for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        return None

    def pairs(name, a, i=0):
        if (len(a) - i) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        while i < len(a):
            k = text_of(a[i])
            if k is None:
                err(name, "جفت نام-مقدار لازم است")
            out[k] = a[i + 1]
            i += 2
        return out

    # ---------- defaults / property tables ----------
    def teflon():
        return {"Name": "Teflon", "EpsilonR": 2.1,
                "LossTangent": 0.0002, "Thickness": 0.0016}

    def pec():
        return {"Name": "PEC", "Conductivity": math.inf,
                "Thickness": 0.0}

    def defaults(kind):
        d = {}
        if kind == "pcbComponent":
            d = {"Name": "MyPCB", "Revision": "v1.0",
                 "BoardThickness": 0.0016,
                 "FeedDiameter": 0.0025,
                 "FeedViaModel": "Standard",
                 "NumPorts": 2.0, "EpsilonR": 2.1,
                 "Substrate": teflon(),
                 "Conductor": pec(),
                 "FeedLocations": np.array(
                     [[-0.02, 0.0], [0.02, 0.0]]),
                 "ViaLocations": empty(),
                 "ViaDiameter": 0.001}
        elif kind == "microstripLine":
            d = {"Length": 0.0200, "Width": 0.0050,
                 "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "coplanarWaveguide":
            d = {"Length": 0.0231, "Width": 0.0047,
                 "Spacing": 0.0005, "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "coupledMicrostripLine":
            d = {"Length": 0.0271, "Width": 0.0051,
                 "Spacing": 0.0046, "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "wilkinsonSplitter":
            d = {"Shape": "Rectangular",
                 "PortLineLength": 0.0060,
                 "PortLineWidth": 0.0049,
                 "SplitLineLength": 0.0300,
                 "SplitLineWidth": 0.0028,
                 "ResistorLength": 0.0020,
                 "Resistance": 100.0, "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "wilkinsonSplitterUnequal":
            d = {"Shape": "Rectangular",
                 "PortLineLength": 0.0060,
                 "PortLineWidth": 0.0049,
                 "SplitLineLength": 0.0279,
                 "SplitLineWidth": np.array(
                     [[0.0014, 0.0049]]),
                 "MatchLineLength": 0.0277,
                 "MatchLineWidth": np.array(
                     [[0.0039, 0.0066]]),
                 "ResistorLength": 0.0020,
                 "Resistance": 106.0, "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "wilkinsonSplitterWideband":
            d = {"Shape": "Rectangular", "NumSections": 3.0,
                 "PortLineLength": 0.0060,
                 "PortLineWidth": 0.0049,
                 "SplitLineLength": 0.0300,
                 "SplitLineWidth": np.array(
                     [[0.000855, 0.0014, 0.0021]]),
                 "ResistorLength": 0.0020,
                 "Resistance": np.array(
                     [[100.0, 183.40, 141.42]]),
                 "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "couplerBranchline":
            d = {"PortLineLength": 0.0060,
                 "PortLineWidth": 0.0049,
                 "SeriesLineLength": 0.0300,
                 "SeriesLineWidth": 0.0028,
                 "ShuntLineLength": 0.0300,
                 "ShuntLineWidth": 0.0049,
                 "Height": 0.0016,
                 "GroundPlaneWidth": 0.0400,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "couplerDirectional":
            d = {"Length": 0.0271, "Width": 0.0051,
                 "Spacing": 0.0010, "Height": 0.0016,
                 "GroundPlaneWidth": 0.0300,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind == "spiralInductor":
            d = {"SpiralShape": "Square",
                 "InnerDiameter": 5e-4, "Width": 2.5e-4,
                 "Spacing": 2.5e-4, "NumTurns": 4.0,
                 "Height": 0.0010,
                 "GroundPlaneLength": 0.0056,
                 "GroundPlaneWidth": 0.0056,
                 "EpsilonR": 2.1, "Substrate": teflon(),
                 "Conductor": pec()}
        elif kind in SHAPES:
            base = {"CenterX": 0.0, "CenterY": 0.0}
            if kind == "traceRectangular":
                d = {"Length": 0.0200, "Width": 0.0050,
                     **base}
            elif kind in ("traceTee", "traceCross",
                          "delta"):
                d = {"Length": 0.0200, "Width": 0.0050,
                     **base}
            elif kind == "traceSpiral":
                d = {"InnerDiameter": 5e-4,
                     "Width": 2.5e-4, "Spacing": 2.5e-4,
                     "NumTurns": 4.0, **base}
            elif kind == "traceTapered":
                d = {"Length": 0.0200,
                     "Width": np.array([[0.0050, 0.0025]]),
                     **base}
            elif kind == "traceStep":
                d = {"Length": np.array([[0.0100, 0.0100]]),
                     "Width": np.array([[0.0050, 0.0025]]),
                     **base}
            elif kind == "radial":
                d = {"Radius": 0.0100, "Angle": 90.0,
                     **base}
            elif kind == "curve":
                d = {"Radius": 0.0100, "Width": 0.0050,
                     "Angle": 90.0, **base}
            else:  # pcbShape boolean result
                d = dict(base)
        elif kind == "pcbcascade":
            d = {"Length": 0.0, "Width": 0.0,
                 "NumComponents": 0.0, "EpsilonR": 2.1,
                 "Substrate": teflon(), "Conductor": pec()}
        elif kind == "pcbElement":
            d = {"ElementType": "", "NumPorts": 2.0,
                 "Z0": 50.0}
        elif kind == "PCBReader":
            d = {"FileName": "", "NumLayers": 3.0,
                 "ElementType": "", "Exists": 0.0,
                 "ApertureCount": 0.0, "DrawCount": 0.0,
                 "Bounds": empty(), "Area": 0.0}
        elif kind == "PCBWriter":
            d = {"FileName": "", "ElementType": "",
                 "NumLayers": 3.0}
        return d

    TEXT_PROPS = {"Name", "Shape", "SpiralShape",
                  "Revision", "FeedViaModel", "ElementType",
                  "FileName"}
    DERIVED = {
        "spiralInductor": ("OuterDiameter", "Inductance",
                           "Capacitance"),
        "couplerDirectional": ("Coupling", "Isolation",
                               "Directivity"),
        "couplerBranchline": ("Coupling", "Isolation",
                              "Directivity"),
        "coupledMicrostripLine": ("Coupling", "Isolation",
                                  "Directivity"),
        "pcbComponent": ("NumLayers", "BoardShape",
                         "Layers"),
    }
    for _k in SHAPES:
        DERIVED[_k] = ("Center", "Area")

    def writable(kind):
        w = set(defaults(kind))
        if kind == "pcbComponent":
            w |= {"NumLayers", "BoardShape", "Layers"}
        if kind in SHAPES and kind != "pcbShape":
            w |= {"Center"}
        if kind == "pcbShape":
            w = {"Center", "CenterX", "CenterY"}
        if kind == "PCBWriter":
            w |= {"Design"}
        if kind == "pcbElement":
            w = set()
        if kind == "pcbcascade":
            w = set()
        return w

    def prop_names(kind):
        names = list(defaults(kind))
        for extra in DERIVED.get(kind, ()):
            if extra not in names:
                names.append(extra)
        if kind == "PCBWriter":
            names.append("Design")
        if kind == "pcbcascade":
            names.append("Components")
        if kind == "pcbElement":
            names.append("Element")
        return names

    # ---------- registry / struct building ----------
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

    def struct_of_dict(d):
        fields = list(d)
        vals = {}
        for k, v in d.items():
            if isinstance(v, str):
                vals[k] = v
            elif isinstance(v, np.ndarray):
                vals[k] = v
            else:
                vals[k] = sc(v)
        return StructArray(fields, [[vals]])

    def dict_of_struct(v):
        if not (is_struct(v) and v.size == 1):
            return None
        d = v.data[0][0]
        out = {}
        for k in v.fields:
            x = d.get(k)
            if isinstance(x, str):
                out[k] = x
            else:
                try:
                    a = np.asarray(x, dtype=float)
                except Exception:
                    continue
                if a.size == 1:
                    out[k] = float(a.ravel()[0])
        return out

    def inject(obj, methods):
        obj.fields = list(obj.fields)
        for m in methods:
            if m not in obj.fields:
                obj.fields.append(m)
            if m in obj.data[0][0]:
                continue
            body = ("call", m, [("var", "self745"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self745": obj})
        return obj

    def sync_from_struct(rec):
        """Capture plain-path nested edits (for example
        m.Substrate.EpsilonR = x) into the registry."""
        obj = rec.get("struct")
        if obj is None or not is_struct(obj) \
                or obj.size != 1:
            return
        d = obj.data[0][0]
        vals = rec["vals"]
        last = rec.get("last", {})
        for k in list(vals):
            if k in ("Substrate", "Conductor",
                     "FeedLocations", "ViaLocations"):
                continue
            if k not in d:
                continue
            x = d[k]
            if isinstance(vals[k], str):
                if isinstance(x, str):
                    vals[k] = x
            elif isinstance(vals[k], np.ndarray):
                try:
                    a = np.asarray(x, dtype=float)
                    if a.size:
                        vals[k] = a.reshape(1, -1) \
                            if a.ndim <= 2 else a
                except Exception:
                    pass
            elif isinstance(vals[k], (int, float)):
                try:
                    a = np.asarray(x, dtype=float)
                    if a.size == 1 and np.isfinite(
                            a.ravel()[0]):
                        vals[k] = float(a.ravel()[0])
                except Exception:
                    pass
        for k in ("Substrate", "Conductor"):
            if k in vals and k in d:
                nd = dict_of_struct(d[k])
                if nd:
                    old = vals[k]
                    if nd.get("EpsilonR", old.get(
                            "EpsilonR")) != old.get(
                            "EpsilonR") or nd.get(
                            "Conductivity", old.get(
                                "Conductivity")) != old.get(
                                "Conductivity"):
                        rec["materials_explicit"] = True
                    vals[k].update(nd)
        if "EpsilonR" in vals and "Substrate" in vals:
            er_field = vals["EpsilonR"]
            er_sub = vals["Substrate"].get("EpsilonR",
                                           er_field)
            if abs(er_sub - last.get("er", er_sub)) > 0 \
                    and abs(er_field
                            - last.get("er", er_field)) == 0:
                vals["EpsilonR"] = er_sub
            else:
                vals["Substrate"]["EpsilonR"] = er_field
        if rec["kind"] in SHAPES and "Center" in d:
            try:
                c = np.asarray(d["Center"], dtype=float) \
                    .ravel()
                if c.size == 2:
                    lc = last.get("center")
                    cur = (vals.get("CenterX", 0.0),
                           vals.get("CenterY", 0.0))
                    if lc is not None and tuple(c) != lc \
                            and cur == lc:
                        vals["CenterX"] = float(c[0])
                        vals["CenterY"] = float(c[1])
            except Exception:
                pass
        for k in ("FeedLocations", "ViaLocations"):
            if k in vals and k in d:
                try:
                    a = np.asarray(d[k], dtype=float)
                    if a.size:
                        vals[k] = a
                except Exception:
                    pass

    def derived_values(rec):
        kind, vals = rec["kind"], rec["vals"]
        out = {}
        if kind == "spiralInductor":
            n = vals["NumTurns"]
            d_out = (vals["InnerDiameter"]
                     + 2 * n * vals["Width"]
                     + 2 * (n - 1) * vals["Spacing"])
            d_avg = (d_out + vals["InnerDiameter"]) / 2
            rho = ((d_out - vals["InnerDiameter"])
                   / (d_out + vals["InnerDiameter"]))
            ind = (2.34 * MU0 * n * n * d_avg
                   / (1 + 2.75 * rho))
            # guess: parallel-plate capacitance of the
            # metal area to the ground plane
            metal_area = vals["Width"] * sum(
                4 * (vals["InnerDiameter"]
                     + 2 * i * (vals["Width"]
                                + vals["Spacing"]))
                for i in range(int(round(n))))
            cap = (EPS0 * vals["EpsilonR"] * metal_area
                   / vals["Height"])
            out = {"OuterDiameter": d_out,
                   "Inductance": ind, "Capacitance": cap}
        elif kind in SHAPES:
            out = {"Center": np.array(
                [[vals.get("CenterX", 0.0),
                  vals.get("CenterY", 0.0)]]),
                "Area": shape_area(rec)}
        elif kind in ("couplerDirectional",
                      "couplerBranchline",
                      "coupledMicrostripLine"):
            out = coupling_props(rec)
        elif kind == "pcbComponent":
            layers = rec.get("layers") or []
            out = {"NumLayers": float(len(layers))}
        return out

    def build_struct(rec, obj=None):
        kind, vals = rec["kind"], rec["vals"]
        if obj is None:
            obj = rec.get("struct")
        # method fields are appended by inject() only:
        # StructArray fills declared-but-missing fields
        # with empty arrays, which would shadow handles
        fields = ["ID", "Type"] + prop_names(kind)
        if obj is None or id_of(obj) != rec["id"]:
            obj = StructArray(fields, [[{}]])
        obj.fields = list(fields)
        d = obj.data[0][0]
        d["ID"] = sc(rec["id"])
        d["Type"] = kind
        der = derived_values(rec)
        for k in prop_names(kind):
            if k in der:
                v = der[k]
                d[k] = v if isinstance(v, np.ndarray) \
                    else sc(v)
            elif k == "BoardShape":
                d[k] = rec.get("boardshape") \
                    or empty()
            elif k == "Layers":
                layers = rec.get("layers") or []
                d[k] = CellArray([[x] for x in layers]) \
                    if layers else CellArray([])
            elif k == "Components":
                types = rec.get("component_types") or []
                d[k] = CellArray([[t] for t in types]) \
                    if types else CellArray([])
            elif k == "Element":
                d[k] = rec.get("element") or empty()
            elif k == "Design":
                d[k] = rec.get("design") or empty()
            elif k in ("Substrate", "Conductor"):
                d[k] = struct_of_dict(vals[k])
            else:
                v = vals.get(k, 0.0)
                if isinstance(v, str) \
                        or isinstance(v, np.ndarray) \
                        or is_struct(v):
                    d[k] = v
                else:
                    d[k] = sc(v)
        rec["struct"] = obj
        rec["last"] = {
            "er": vals.get("EpsilonR"),
            "center": (vals.get("CenterX", 0.0),
                       vals.get("CenterY", 0.0))}
        return inject(obj, METHODS.get(kind, ()))

    def make_obj(kind, vals=None, **extra):
        rec = {"id": new_id(), "kind": kind,
               "vals": vals if vals is not None
               else defaults(kind),
               "deleted": False,
               "materials_explicit": False,
               "struct": None, "last": {}}
        rec.update(extra)
        S["objs"][rec["id"]] = rec
        if kind == "pcbComponent" and "layers" not in rec:
            rec["layers"] = [
                struct_of_dict(pec()),
                struct_of_dict(teflon()),
                None]  # filled below with board shape
            shape_rec = make_shape_rec(
                "traceRectangular",
                {"Length": 0.06, "Width": 0.06,
                 "CenterX": 0.0, "CenterY": 0.0})
            rec["boardshape"] = build_struct(shape_rec)
            rec["boardshape_id"] = shape_rec["id"]
            rec["layers"][2] = rec["boardshape"]
        return rec

    def make_shape_rec(kind, vals):
        rec = {"id": new_id(), "kind": kind, "vals": vals,
               "deleted": False,
               "materials_explicit": False,
               "struct": None, "last": {}}
        S["objs"][rec["id"]] = rec
        return rec

    def rec_of(v, kinds=None):
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None:
            return None
        if kinds and rec["kind"] not in kinds:
            return None
        t = text_of(v.data[0][0].get("Type", ""))
        if t is not None and t != rec["kind"]:
            return None
        rec["struct"] = v
        sync_from_struct(rec)
        return rec

    def need_rec(name, v, kinds, what):
        rec = rec_of(v, kinds)
        if rec is None:
            err(name, f"{what} لازم است")
        if rec.get("deleted"):
            err(name, f"{what} حذف شده است")
        return rec

    # ---------- analytic core ----------
    def microstrip(w, h, er, t=0.0):
        """Hammerstad-Jensen closed form: (Z0, eps_eff).
        Conductor thickness widens the strip (labelled
        approximation, explicit conductor only)."""
        if t and t > 0:
            w = w + t / math.pi * (
                1 + math.log(max(4 * math.pi * w / t,
                                 1.0)))
        u = w / h
        ee = (er + 1) / 2 + (er - 1) / 2 * (
            1 + 12 / u) ** -0.5
        ee_low = ee + (er - 1) / 2 * 0.04 * (1 - u) ** 2
        z_low = 60 / math.sqrt(ee_low) * math.log(
            8 / u + u / 4)
        z_high = 120 * math.pi / (math.sqrt(ee) * (
            u + 1.393 + 0.667 * math.log(u + 1.444)))
        if u < 0.999:
            return z_low, ee_low
        if u > 1.001:
            return z_high, ee
        # the two Hammerstad branches jump at u=1;
        # blend over a narrow band so design() can hit
        # targets inside the jump (labelled smoothing)
        f = (u - 0.999) / 0.002
        return (z_low + f * (z_high - z_low),
                ee_low + f * (ee - ee_low))

    def ellip_k(k):
        a, b = 1.0, math.sqrt(max(0.0, 1 - k * k))
        for _ in range(60):
            a, b = (a + b) / 2, math.sqrt(a * b)
            if abs(a - b) < 1e-16:
                break
        return math.pi / (2 * a)

    def cpw(w, s, er):
        k = w / (w + 2 * s)
        ee = (er + 1) / 2
        z0 = 30 * math.pi / math.sqrt(ee) * (
            ellip_k(math.sqrt(1 - k * k)) / ellip_k(k))
        return z0, ee

    def materials(rec):
        """(er, loss tangent, conductivity, thickness);
        loss only with an explicitly assigned material
        (labelled behavioural boundary, step-742 basket
        objects stay static and lossless)."""
        vals = rec["vals"]
        er = vals.get("EpsilonR", 2.1)
        if not rec.get("materials_explicit"):
            return er, 0.0, math.inf, 0.0
        sub = vals.get("Substrate") or {}
        con = vals.get("Conductor") or {}
        return (er, float(sub.get("LossTangent", 0.0)),
                float(con.get("Conductivity", math.inf)),
                float(con.get("Thickness", 0.0)))

    def line_static(rec):
        """(Z0, eps_eff, length) static, step-742 core."""
        kind, vals = rec["kind"], rec["vals"]
        er, _, _, t = materials(rec)
        if kind == "microstripLine":
            z0, ee = microstrip(vals["Width"],
                                vals["Height"], er, t)
        elif kind == "coplanarWaveguide":
            z0, ee = cpw(vals["Width"], vals["Spacing"],
                         er)
        elif kind == "coupledMicrostripLine":
            ze, zo, ee = coupled_static(rec)
            z0 = math.sqrt(ze * zo)
        else:
            err("getZ0", f"خط انتقال نیست: {kind}")
        return z0, ee, vals["Length"]

    def coupled_static(rec):
        vals = rec["vals"]
        er, _, _, t = materials(rec)
        z0, ee = microstrip(vals["Width"], vals["Height"],
                            er, t)
        c = math.exp(-vals["Spacing"] / vals["Height"])
        return z0 * (1 + c), z0 * (1 - c), ee

    def dispersed(rec, freq):
        """(Z0(f), eps_eff(f), alpha) behavioural
        Getsinger-like dispersion + conductor/dielectric
        loss; labelled approximation, not MoM."""
        z0, ee0, _ = line_static(rec)
        er, tand, sigma, _t = materials(rec)
        vals = rec["vals"]
        h = vals.get("Height", 0.0016)
        if freq is None or freq <= 0:
            return z0, ee0, 0.0
        fp = z0 / (2 * MU0 * h)  # Getsinger-like corner
        ee = er - (er - ee0) / (1 + (freq / fp) ** 2) \
            if er > ee0 else ee0
        z0f = z0 * math.sqrt(ee0 / ee)
        alpha = 0.0
        if tand > 0 and er > 1:
            k0 = 2 * math.pi * freq / C0
            alpha += (k0 * er * (ee - 1) * tand
                      / (2 * math.sqrt(ee) * (er - 1)))
        if math.isfinite(sigma) and sigma > 0:
            rs = math.sqrt(math.pi * freq * MU0 / sigma)
            w = vals.get("Width", 0.005)
            if isinstance(w, np.ndarray):
                w = float(np.asarray(w, float).ravel()[0])
            alpha += rs / (z0f * w)
        return z0f, ee, alpha

    def segment_z(rec, width):
        vals = rec["vals"]
        er, _, _, t = materials(rec)
        return microstrip(width, vals["Height"], er, t)

    def width_for_z0(rec, target, kind=None):
        kind = kind or rec["kind"]
        vals = rec["vals"]
        er = vals.get("EpsilonR", 2.1)
        h = vals.get("Height", 0.0016)

        def z_of(w):
            if kind == "coplanarWaveguide":
                return cpw(w, vals["Spacing"], er)[0]
            if kind == "coupledMicrostripLine":
                z0, _ = microstrip(w, h, er)
                c = math.exp(-vals["Spacing"] / h)
                return z0 * math.sqrt(1 - c * c)
            return microstrip(w, h, er)[0]

        lo, hi = 1e-7, 0.5
        if z_of(lo) < target or z_of(hi) > target:
            err("design", "Z0 هدف دست‌یافتنی نیست")
        for _ in range(80):
            mid = (lo + hi) / 2
            if z_of(mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    # ---------- shapes: polygons and boolean area ----------
    def shape_polygons(kind, vals):
        cx, cy = vals.get("CenterX", 0.0), \
            vals.get("CenterY", 0.0)
        if kind == "traceRectangular" or kind == "delta" \
                or kind in ("traceTee", "traceCross"):
            L, W = vals["Length"], vals["Width"]
            if kind == "traceRectangular":
                return [[(cx - L / 2, cy - W / 2),
                         (cx + L / 2, cy - W / 2),
                         (cx + L / 2, cy + W / 2),
                         (cx - L / 2, cy + W / 2)]]
            if kind == "delta":
                return [[(cx - L / 2, cy - W / 2),
                         (cx + L / 2, cy),
                         (cx - L / 2, cy + W / 2)]]
            if kind == "traceCross":
                a, b = L / 2, W / 2
                pts = [(-a, -b), (-b, -b), (-b, -a),
                       (b, -a), (b, -b), (a, -b),
                       (a, b), (b, b), (b, a), (-b, a),
                       (-b, b), (-a, b)]
                return [[(cx + x, cy + y) for x, y in pts]]
            # tee: horizontal bar plus stem downward
            a, b = L / 2, W / 2
            pts = [(-a, b), (a, b), (a, -b), (b, -b),
                   (b, -a), (-b, -a), (-b, -b), (-a, -b)]
            return [[(cx + x, cy + y) for x, y in pts]]
        if kind == "traceTapered":
            L = vals["Length"]
            w = np.asarray(vals["Width"], float).ravel()
            return [[(cx - L / 2, cy - w[0] / 2),
                     (cx + L / 2, cy - w[1] / 2),
                     (cx + L / 2, cy + w[1] / 2),
                     (cx - L / 2, cy + w[0] / 2)]]
        if kind == "traceStep":
            ls = np.asarray(vals["Length"], float).ravel()
            ws = np.asarray(vals["Width"], float).ravel()
            polys, x = [], cx - ls.sum() / 2
            for li, wi in zip(ls, ws):
                polys.append([(x, cy - wi / 2),
                              (x + li, cy - wi / 2),
                              (x + li, cy + wi / 2),
                              (x, cy + wi / 2)])
                x += li
            return polys
        if kind == "radial":
            r, ang = vals["Radius"], math.radians(
                vals["Angle"])
            n = 128
            pts = [(cx, cy)] + [
                (cx + r * math.cos(-ang / 2 + ang * i / n),
                 cy + r * math.sin(-ang / 2 + ang * i / n))
                for i in range(n + 1)]
            return [pts]
        if kind == "curve":
            r, w = vals["Radius"], vals["Width"]
            ang = math.radians(vals["Angle"])
            n = 128
            outer = [(cx + (r + w / 2) * math.cos(
                -ang / 2 + ang * i / n),
                cy + (r + w / 2) * math.sin(
                    -ang / 2 + ang * i / n))
                for i in range(n + 1)]
            inner = [(cx + (r - w / 2) * math.cos(
                -ang / 2 + ang * i / n),
                cy + (r - w / 2) * math.sin(
                    -ang / 2 + ang * i / n))
                for i in range(n, -1, -1)]
            return [outer + inner]
        if kind == "traceSpiral":
            polys = []
            n = int(round(vals["NumTurns"]))
            for i in range(n):
                d = vals["InnerDiameter"] + 2 * i * (
                    vals["Width"] + vals["Spacing"])
                w = vals["Width"]
                for (x0, y0, x1, y1) in (
                        (-d / 2 - w / 2, d / 2 - w / 2,
                         d / 2 + w / 2, d / 2 + w / 2),
                        (-d / 2 - w / 2, -d / 2 - w / 2,
                         d / 2 + w / 2, -d / 2 + w / 2),
                        (-d / 2 - w / 2, -d / 2 - w / 2,
                         -d / 2 + w / 2, d / 2 + w / 2),
                        (d / 2 - w / 2, -d / 2 - w / 2,
                         d / 2 + w / 2, d / 2 + w / 2)):
                    polys.append([(cx + x0, cy + y0),
                                  (cx + x1, cy + y0),
                                  (cx + x1, cy + y1),
                                  (cx + x0, cy + y1)])
            return polys
        return []

    def shape_tree(rec):
        if rec["kind"] == "pcbShape":
            return rec["tree"]
        return ("leaf", shape_polygons(rec["kind"],
                                       rec["vals"]))

    def shape_area(rec):
        kind, vals = rec["kind"], rec["vals"]
        if kind == "pcbShape":
            return tree_area(rec["tree"])
        if kind == "traceRectangular":
            return vals["Length"] * vals["Width"]
        if kind == "traceTee":
            return (vals["Length"] * vals["Width"]
                    + vals["Width"] * max(
                        vals["Length"] - vals["Width"],
                        0.0))
        if kind == "traceCross":
            return (2 * vals["Length"] * vals["Width"]
                    - vals["Width"] ** 2)
        if kind == "traceSpiral":
            return vals["Width"] * sum(
                4 * (vals["InnerDiameter"]
                     + 2 * i * (vals["Width"]
                                + vals["Spacing"]))
                for i in range(int(round(
                    vals["NumTurns"]))))
        if kind == "traceTapered":
            return vals["Length"] * float(np.asarray(
                vals["Width"], float).mean())
        if kind == "traceStep":
            return float(np.sum(
                np.asarray(vals["Length"], float)
                * np.asarray(vals["Width"], float)))
        if kind == "radial":
            return (0.5 * vals["Radius"] ** 2
                    * math.radians(vals["Angle"]))
        if kind == "delta":
            return 0.5 * vals["Length"] * vals["Width"]
        if kind == "curve":
            return (math.radians(vals["Angle"])
                    * vals["Radius"] * vals["Width"])
        return 0.0

    def tree_polygons(tree):
        if tree[0] == "leaf":
            return list(tree[1])
        return tree_polygons(tree[1]) + tree_polygons(
            tree[2])

    def intervals_at(tree, x):
        if tree[0] == "leaf":
            out = []
            for poly in tree[1]:
                ys = []
                n = len(poly)
                for i in range(n):
                    x0, y0 = poly[i]
                    x1, y1 = poly[(i + 1) % n]
                    if (x0 <= x < x1) or (x1 <= x < x0):
                        ys.append(y0 + (y1 - y0)
                                  * (x - x0) / (x1 - x0))
                ys.sort()
                for i in range(0, len(ys) - 1, 2):
                    out.append((ys[i], ys[i + 1]))
            return merge_intervals(out)
        a = intervals_at(tree[1], x)
        b = intervals_at(tree[2], x)
        if tree[0] == "union":
            return merge_intervals(a + b)
        if tree[0] == "inter":
            out = []
            for a0, a1 in a:
                for b0, b1 in b:
                    lo, hi = max(a0, b0), min(a1, b1)
                    if hi > lo:
                        out.append((lo, hi))
            return merge_intervals(out)
        # subtract
        out = list(a)
        for b0, b1 in b:
            nxt = []
            for a0, a1 in out:
                if b1 <= a0 or b0 >= a1:
                    nxt.append((a0, a1))
                    continue
                if b0 > a0:
                    nxt.append((a0, b0))
                if b1 < a1:
                    nxt.append((b1, a1))
            out = nxt
        return merge_intervals(out)

    def merge_intervals(intervals):
        out = []
        for lo, hi in sorted(intervals):
            if hi <= lo:
                continue
            if out and lo <= out[-1][1]:
                out[-1] = (out[-1][0],
                           max(out[-1][1], hi))
            else:
                out.append((lo, hi))
        return out

    def tree_area(tree):
        """Exact polygon boolean area: cross-section
        length is piecewise linear in x with breakpoints
        at vertices and edge crossings, so the midpoint
        rule on each slab is exact."""
        polys = tree_polygons(tree)
        xs = set()
        edges = []
        for poly in polys:
            n = len(poly)
            for i in range(n):
                p, q = poly[i], poly[(i + 1) % n]
                xs.add(p[0])
                edges.append((p, q))
        for i in range(len(edges)):
            (x0, y0), (x1, y1) = edges[i]
            for j in range(i + 1, len(edges)):
                (x2, y2), (x3, y3) = edges[j]
                den = (x0 - x1) * (y2 - y3) \
                    - (y0 - y1) * (x2 - x3)
                if den == 0:
                    continue
                t = ((x0 - x2) * (y2 - y3)
                     - (y0 - y2) * (x2 - x3)) / den
                u = -((x0 - x1) * (y0 - y2)
                      - (y0 - y1) * (x0 - x2)) / den
                if 0 <= t <= 1 and 0 <= u <= 1:
                    xs.add(x0 + t * (x1 - x0))
        xs = sorted(xs)
        area = 0.0
        for i in range(len(xs) - 1):
            width = xs[i + 1] - xs[i]
            if width <= 0:
                continue
            mid = (xs[i] + xs[i + 1]) / 2
            length = sum(hi - lo for lo, hi
                         in intervals_at(tree, mid))
            area += width * length
        return area

    def tree_bounds(tree):
        pts = [p for poly in tree_polygons(tree)
               for p in poly]
        if not pts:
            return (0.0, 0.0, 0.0, 0.0)
        return (min(p[0] for p in pts),
                min(p[1] for p in pts),
                max(p[0] for p in pts),
                max(p[1] for p in pts))

    def boolean_shape(op, ra, rb):
        tree = (op, copy.deepcopy(shape_tree(ra)),
                copy.deepcopy(shape_tree(rb)))
        x0, y0, x1, y1 = tree_bounds(tree)
        rec = make_obj("pcbShape",
                       {"CenterX": (x0 + x1) / 2,
                        "CenterY": (y0 + y1) / 2},
                       tree=tree)
        return build_struct(rec)

    # ---------- property application ----------
    def parse_material(name, v, kind_want):
        """dielectric/metal struct, or material name text
        resolved through the existing constructors."""
        t = text_of(v)
        if t is not None:
            ctor = ORIG["dielectric"
                        if kind_want == "Substrate"
                        else "metal"]
            v = ctor(None, [t])
        d = dict_of_struct(v)
        if not d:
            err(name, f"{kind_want} شیء ماده لازم است")
        if kind_want == "Substrate":
            if "EpsilonR" not in d:
                err(name, "Substrate باید EpsilonR داشته "
                          "باشد")
            return {"Name": d.get("Name", ""),
                    "EpsilonR": float(d["EpsilonR"]),
                    "LossTangent": float(
                        d.get("LossTangent", 0.0)),
                    "Thickness": float(
                        d.get("Thickness", 0.0))}
        if "Conductivity" not in d:
            err(name, "Conductor باید Conductivity داشته "
                      "باشد")
        return {"Name": d.get("Name", ""),
                "Conductivity": float(d["Conductivity"]),
                "Thickness": float(d.get("Thickness", 0.0))}

    def apply_prop(name, rec, prop, v):
        kind, vals = rec["kind"], rec["vals"]
        if prop == "Substrate":
            # cell of dielectric layers: thickness-weighted
            # effective permittivity (labelled guess)
            items = cell_items(v)
            if items is not None:
                mats = [parse_material(name, x, "Substrate")
                        for x in items]
                if not mats:
                    err(name, "Substrate خالی است")
                wts = [max(m["Thickness"], 1e-9)
                       for m in mats]
                er = sum(m["EpsilonR"] * w
                         for m, w in zip(mats, wts)) \
                    / sum(wts)
                tand = sum(m["LossTangent"] * w
                           for m, w in zip(mats, wts)) \
                    / sum(wts)
                vals["Substrate"] = {
                    "Name": "+".join(m["Name"]
                                     for m in mats),
                    "EpsilonR": er, "LossTangent": tand,
                    "Thickness": sum(wts)}
            else:
                vals["Substrate"] = parse_material(
                    name, v, "Substrate")
            vals["EpsilonR"] = vals["Substrate"]["EpsilonR"]
            rec["materials_explicit"] = True
            return
        if prop == "Conductor":
            vals["Conductor"] = parse_material(
                name, v, "Conductor")
            rec["materials_explicit"] = True
            return
        if prop == "EpsilonR":
            x = scalar(name, v, prop)
            if x <= 0:
                err(name, "EpsilonR مثبت باشد")
            vals["EpsilonR"] = x
            if "Substrate" in vals:
                vals["Substrate"]["EpsilonR"] = x
            return
        if prop == "Center":
            c = vec(name, v, prop).ravel()
            if c.size != 2:
                err(name, "Center بردار دوتایی باشد")
            vals["CenterX"], vals["CenterY"] = \
                float(c[0]), float(c[1])
            return
        if prop == "BoardShape":
            srec = rec_of(v, SHAPES)
            if srec is not None:
                rec["boardshape"] = build_struct(srec)
                rec["boardshape_id"] = srec["id"]
            elif is_struct(v):
                rec["boardshape"] = v
            else:
                err(name, "BoardShape شکل لازم است")
            layers = rec.get("layers") or []
            if layers:
                layers[-1] = rec["boardshape"]
            return
        if prop == "Layers":
            items = cell_items(v)
            if items is None:
                err(name, "Layers سلول‌آرایه باشد")
            rec["layers"] = list(items)
            diels = []
            for x in items:
                d = dict_of_struct(x)
                if d and "EpsilonR" in d:
                    diels.append(d)
            if diels:
                wts = [max(float(d.get("Thickness", 0.0)),
                           1e-9) for d in diels]
                vals["EpsilonR"] = sum(
                    float(d["EpsilonR"]) * w
                    for d, w in zip(diels, wts)) / sum(wts)
                rec["materials_explicit"] = True
            return
        if prop == "NumLayers":
            n = int(round(scalar(name, v, prop)))
            if n < 1:
                err(name, "NumLayers مثبت باشد")
            layers = list(rec.get("layers") or [])
            while len(layers) < n:
                layers.append(struct_of_dict(teflon()))
            rec["layers"] = layers[:n]
            return
        if prop in ("FeedLocations", "ViaLocations"):
            try:
                a = np.asarray(as_array(v), dtype=float)
            except Exception:
                err(name, f"{prop} ماتریس عددی باشد")
            if a.size and (a.ndim != 2 or a.shape[1] != 2):
                err(name, f"{prop} ماتریس N در ۲ باشد")
            vals[prop] = a if a.size else empty()
            return
        if prop == "Design":
            drec = rec_of(v)
            if drec is None:
                err(name, "Design جزء RF PCB لازم است")
            rec["design"] = build_struct(drec)
            rec["design_id"] = drec["id"]
            vals["ElementType"] = drec["kind"]
            return
        if prop in TEXT_PROPS:
            vals[prop] = text_arg(name, v, prop)
            return
        if prop not in vals:
            err(name, f"ویژگی ناشناخته: {prop}")
        if isinstance(vals[prop], np.ndarray):
            a = vec(name, v, prop)
            if np.any(a <= 0):
                err(name, f"{prop} مثبت باشد")
            vals[prop] = a
            return
        x = scalar(name, v, prop)
        if prop in ("CenterX", "CenterY"):
            vals[prop] = x
            return
        if x <= 0:
            err(name, f"{prop} مثبت باشد")
        if prop == "Angle" and x > 360:
            err(name, "Angle حداکثر ۳۶۰ باشد")
        if prop == "NumSections" and not (2 <= x <= 7):
            err(name, "NumSections میان ۲ و ۷ باشد")
        vals[prop] = x

    def construct(kind):
        def fn(it, a):
            rec = make_obj(kind)
            for k, v in pairs(kind, a).items():
                if k not in writable(kind):
                    err(kind, f"ویژگی ناشناخته: {k}")
                apply_prop(kind, rec, k, v)
            return build_struct(rec)
        return fn

    # ---------- analysis ----------
    def freq_arg(name, a, i, required=False):
        if len(a) <= i:
            if required:
                err(name, "بسامد لازم است")
            return None
        f = scalar(name, a[i], "Frequency")
        if f <= 0:
            err(name, "Frequency مثبت باشد")
        return f

    def get_z0(it, a):
        need("getZ0", a, 1, 2)
        rec = need_rec("getZ0", a[0], LINES, "خط انتقال")
        f = freq_arg("getZ0", a, 1)
        if f is None:
            return sc(line_static(rec)[0])
        return sc(dispersed(rec, f)[0])

    def get_z_even(it, a):
        need("getZEven", a, 1, 2)
        rec = need_rec("getZEven", a[0],
                       ("coupledMicrostripLine",),
                       "خط کوپل‌شده")
        ze, _, ee = coupled_static(rec)
        f = freq_arg("getZEven", a, 1)
        if f is not None:
            _, ee_f, _ = dispersed(rec, f)
            ze *= math.sqrt(ee / ee_f)
        return sc(ze)

    def get_z_odd(it, a):
        need("getZOdd", a, 1, 2)
        rec = need_rec("getZOdd", a[0],
                       ("coupledMicrostripLine",),
                       "خط کوپل‌شده")
        _, zo, ee = coupled_static(rec)
        f = freq_arg("getZOdd", a, 1)
        if f is not None:
            _, ee_f, _ = dispersed(rec, f)
            zo *= math.sqrt(ee / ee_f)
        return sc(zo)

    def propagation_delay(it, a):
        need("propagationDelay", a, 1, 2)
        rec = need_rec("propagationDelay", a[0], LINES,
                       "خط انتقال")
        f = freq_arg("propagationDelay", a, 1)
        if f is None:
            _, ee, length = line_static(rec)
        else:
            _, ee, _ = dispersed(rec, f)
            length = rec["vals"]["Length"]
        return sc(length * math.sqrt(ee) / C0)

    def rlgc(it, a):
        need("rlgc", a, 1, 2)
        rec = need_rec("rlgc", a[0], LINES, "خط انتقال")
        f = freq_arg("rlgc", a, 1)
        if f is None or not rec.get("materials_explicit"):
            z0, ee, _ = line_static(rec)
            vp = C0 / math.sqrt(ee)
            return multi_out(it, [sc(0.0), sc(z0 / vp),
                                  sc(0.0),
                                  sc(1.0 / (z0 * vp))])
        z0, ee, alpha = dispersed(rec, f)
        vp = C0 / math.sqrt(ee)
        er, tand, sigma, _t = materials(rec)
        # split alpha into conductor / dielectric parts
        alpha_d = 0.0
        if tand > 0 and er > 1:
            k0 = 2 * math.pi * f / C0
            alpha_d = (k0 * er * (ee - 1) * tand
                       / (2 * math.sqrt(ee) * (er - 1)))
        alpha_c = max(alpha - alpha_d, 0.0)
        return multi_out(it, [sc(2 * alpha_c * z0),
                              sc(z0 / vp),
                              sc(2 * alpha_d / z0),
                              sc(1.0 / (z0 * vp))])

    def pcbcascade(it, a):
        if len(a) < 2:
            err("pcbcascade", "دست‌کم دو جزء لازم است")
        recs = [need_rec("pcbcascade", v, COMPONENTS,
                         "جزء PCB") for v in a]
        total_len = 0.0
        max_w = 0.0
        for r in recs:
            vals = r["vals"]
            if "Length" in vals:
                total_len += float(np.asarray(
                    vals["Length"], float).ravel()[0])
            elif "SplitLineLength" in vals:
                total_len += vals["SplitLineLength"]
            if "Width" in vals:
                max_w = max(max_w, float(np.asarray(
                    vals["Width"], float).max()))
        vals = defaults("pcbcascade")
        vals["Length"] = total_len
        vals["Width"] = max_w
        vals["NumComponents"] = float(len(a))
        vals["EpsilonR"] = float(np.mean([
            r["vals"].get("EpsilonR", 2.1) for r in recs]))
        rec = make_obj(
            "pcbcascade", vals,
            component_ids=[r["id"] for r in recs],
            component_types=[r["kind"] for r in recs])
        return build_struct(rec)

    def pcb_element(it, a):
        need("pcbElement", a, 1, 1)
        rec = need_rec("pcbElement", a[0], COMPONENTS,
                       "جزء PCB")
        vals = defaults("pcbElement")
        vals["ElementType"] = rec["kind"]
        vals["NumPorts"] = float(PORTS.get(rec["kind"], 2))
        vals["Z0"] = line_static(rec)[0] \
            if rec["kind"] in LINES else 50.0
        out = make_obj("pcbElement", vals,
                       element=build_struct(rec),
                       element_id=rec["id"])
        return build_struct(out)

    # ----- s-parameters: analytic network models -----
    def tl_abcd(z0, gamma_l):
        ch, sh = np.cosh(gamma_l), np.sinh(gamma_l)
        return np.array([[ch, z0 * sh], [sh / z0, ch]],
                        dtype=complex)

    def abcd_to_s(abcd, zref=50.0):
        A, B, C, D = abcd[0, 0], abcd[0, 1], \
            abcd[1, 0], abcd[1, 1]
        den = A + B / zref + C * zref + D
        return np.array(
            [[(A + B / zref - C * zref - D) / den,
              2 * (A * D - B * C) / den],
             [2 / den,
              (-A + B / zref - C * zref + D) / den]],
            dtype=complex)

    def s_to_abcd(s, zref=50.0):
        s11, s12, s21, s22 = s[0, 0], s[0, 1], s[1, 0], \
            s[1, 1]
        return np.array([
            [(1 + s11) * (1 - s22) + s12 * s21,
             zref * ((1 + s11) * (1 + s22) - s12 * s21)],
            [((1 - s11) * (1 - s22) - s12 * s21) / zref,
             (1 - s11) * (1 + s22) + s12 * s21]],
            dtype=complex) / (2 * s21)

    def y_to_s(y, zref=50.0):
        n = y.shape[0]
        ident = np.eye(n, dtype=complex)
        return (ident - zref * y) @ np.linalg.inv(
            ident + zref * y)

    def tl_y(z0, theta):
        gl = 1e-12 + 1j * theta
        y11 = 1 / (z0 * np.tanh(gl))
        y12 = -1 / (z0 * np.sinh(gl))
        return np.array([[y11, y12], [y12, y11]],
                        dtype=complex)

    class Net:
        """Nodal admittance builder with internal-node
        elimination (Schur complement)."""

        def __init__(self):
            self.n = 0
            self.stamps = []

        def node(self):
            self.n += 1
            return self.n - 1

        def tl(self, a, b, z0, theta):
            self.stamps.append((a, b, tl_y(z0, theta)))

        def resistor(self, a, b, r):
            g = 1.0 / r
            self.stamps.append((a, b, np.array(
                [[g, -g], [-g, g]], dtype=complex)))

        def y_ports(self, ports):
            y = np.zeros((self.n, self.n), dtype=complex)
            for a, b, m in self.stamps:
                for i, ni in enumerate((a, b)):
                    for j, nj in enumerate((a, b)):
                        y[ni, nj] += m[i, j]
            internal = [i for i in range(self.n)
                        if i not in ports]
            if not internal:
                return y[np.ix_(ports, ports)]
            ypp = y[np.ix_(ports, ports)]
            ypi = y[np.ix_(ports, internal)]
            yip = y[np.ix_(internal, ports)]
            yii = y[np.ix_(internal, internal)]
            return ypp - ypi @ np.linalg.solve(yii, yip)

    def theta_of(rec, width, length, freq):
        _z0, ee = segment_z(rec, width)
        return 2 * math.pi * freq * math.sqrt(ee) / C0 \
            * length

    def coupled_s(rec, freq, zref):
        ze, zo, ee = coupled_static(rec)
        if rec.get("materials_explicit"):
            _, ee_f, alpha = dispersed(rec, freq)
            scale = math.sqrt(ee / ee_f)
            ze, zo, ee = ze * scale, zo * scale, ee_f
        else:
            alpha = 0.0
        theta = 2 * math.pi * freq * math.sqrt(ee) / C0 \
            * rec["vals"]["Length"]
        # even/odd mode transformation; port order
        # 1,2 = line A ends, 3,4 = line B ends (guess)
        ye = tl_y(ze, theta)
        yo = tl_y(zo, theta)
        ym = np.zeros((4, 4), dtype=complex)
        # mode order [e_near, o_near, e_far, o_far]
        ym[np.ix_([0, 2], [0, 2])] = ye
        ym[np.ix_([1, 3], [1, 3])] = yo
        t = np.array([[1, 1, 0, 0], [0, 0, 1, 1],
                      [1, -1, 0, 0], [0, 0, 1, -1]],
                     dtype=complex)  # port [1,2,3,4]
        y = t @ ym @ (0.5 * t.T)
        return y_to_s(y, zref)

    def component_s(rec, freq, zref=50.0):
        kind, vals = rec["kind"], rec["vals"]
        if kind in ("microstripLine", "coplanarWaveguide"):
            if rec.get("materials_explicit"):
                z0, ee, alpha = dispersed(rec, freq)
            else:
                z0, ee, _ = line_static(rec)
                alpha = 0.0
            beta = 2 * math.pi * freq * math.sqrt(ee) / C0
            gl = (alpha + 1j * beta) * vals["Length"]
            return abcd_to_s(tl_abcd(z0, gl), zref)
        if kind in ("coupledMicrostripLine",
                    "couplerDirectional"):
            return coupled_s(rec, freq, zref)
        if kind == "spiralInductor":
            ind = derived_values(rec)["Inductance"]
            r_loss = 0.0
            _er, _tand, sigma, _t = materials(rec)
            if math.isfinite(sigma) and sigma > 0:
                rs = math.sqrt(math.pi * freq * MU0 / sigma)
                length = vals["Width"] and sum(
                    4 * (vals["InnerDiameter"]
                         + 2 * i * (vals["Width"]
                                    + vals["Spacing"]))
                    for i in range(int(round(
                        vals["NumTurns"]))))
                r_loss = rs * length / vals["Width"]
            z = r_loss + 1j * 2 * math.pi * freq * ind
            return abcd_to_s(
                np.array([[1, z], [0, 1]], dtype=complex),
                zref)
        if kind == "pcbComponent":
            # guess: feed microstrip across the board
            board = rec.get("boardshape")
            length = 0.06
            if board is not None and "Length" in board.fields:
                length = float(np.asarray(
                    board.data[0][0]["Length"], float)
                    .ravel()[0])
            z0, ee = microstrip(vals["FeedDiameter"],
                                vals["BoardThickness"],
                                vals["EpsilonR"])
            beta = 2 * math.pi * freq * math.sqrt(ee) / C0
            return abcd_to_s(tl_abcd(z0, 1j * beta * length),
                             zref)
        if kind == "pcbcascade":
            abcd = np.eye(2, dtype=complex)
            for cid in rec.get("component_ids", []):
                crec = S["objs"][cid]
                if PORTS.get(crec["kind"], 2) != 2:
                    err("sparameters",
                        "آبشار فقط جزءهای دوپورت را می‌پذیرد")
                abcd = abcd @ s_to_abcd(
                    component_s(crec, freq, zref), zref)
            return abcd_to_s(abcd, zref)
        if kind == "pcbElement":
            return component_s(S["objs"][rec["element_id"]],
                               freq, zref)
        if kind.startswith("wilkinson") \
                or kind == "couplerBranchline":
            return network_s(rec, freq, zref)
        err("sparameters", f"تحلیل {kind} نیست")

    def network_s(rec, freq, zref):
        kind, vals = rec["kind"], rec["vals"]
        net = Net()

        def seg(a, b, width, length):
            z0, _ee = segment_z(rec, width)
            net.tl(a, b, z0,
                   theta_of(rec, width, length, freq))

        if kind == "wilkinsonSplitter":
            p = [net.node() for _ in range(3)]
            j = net.node()
            o = [net.node(), net.node()]
            seg(p[0], j, vals["PortLineWidth"],
                vals["PortLineLength"])
            for i in range(2):
                seg(j, o[i], vals["SplitLineWidth"],
                    vals["SplitLineLength"])
                seg(o[i], p[i + 1], vals["PortLineWidth"],
                    vals["PortLineLength"])
            net.resistor(o[0], o[1], vals["Resistance"])
            return y_to_s(net.y_ports(p), zref)
        if kind == "wilkinsonSplitterUnequal":
            p = [net.node() for _ in range(3)]
            j = net.node()
            o = [net.node(), net.node()]
            sw = np.asarray(vals["SplitLineWidth"],
                            float).ravel()
            mw = np.asarray(vals["MatchLineWidth"],
                            float).ravel()
            seg(p[0], j, vals["PortLineWidth"],
                vals["PortLineLength"])
            for i in range(2):
                seg(j, o[i], sw[i],
                    vals["SplitLineLength"])
                seg(o[i], p[i + 1], mw[i],
                    vals["MatchLineLength"])
            net.resistor(o[0], o[1], vals["Resistance"])
            return y_to_s(net.y_ports(p), zref)
        if kind == "wilkinsonSplitterWideband":
            p = [net.node() for _ in range(3)]
            sw = np.asarray(vals["SplitLineWidth"],
                            float).ravel()
            rs = np.asarray(vals["Resistance"],
                            float).ravel()
            nsec = int(round(vals["NumSections"]))
            sw = (list(sw) + [sw[-1]] * nsec)[:nsec]
            rs = (list(rs) + [rs[-1]] * nsec)[:nsec]
            left = [net.node() for _ in range(nsec + 1)]
            right = [net.node() for _ in range(nsec + 1)]
            seg(p[0], left[0], vals["PortLineWidth"],
                vals["PortLineLength"])
            # input junction feeds both arms
            net.resistor(left[0], right[0], 1e-9)
            for i in range(nsec):
                seg(left[i], left[i + 1], sw[i],
                    vals["SplitLineLength"])
                seg(right[i], right[i + 1], sw[i],
                    vals["SplitLineLength"])
                net.resistor(left[i + 1], right[i + 1],
                             rs[i])
            seg(left[-1], p[1], vals["PortLineWidth"],
                vals["PortLineLength"])
            seg(right[-1], p[2], vals["PortLineWidth"],
                vals["PortLineLength"])
            return y_to_s(net.y_ports(p), zref)
        # couplerBranchline: ring of series/shunt lines
        p = [net.node() for _ in range(4)]
        c = [net.node() for _ in range(4)]
        for i in range(4):
            seg(p[i], c[i], vals["PortLineWidth"],
                vals["PortLineLength"])
        seg(c[0], c[1], vals["SeriesLineWidth"],
            vals["SeriesLineLength"])
        seg(c[3], c[2], vals["SeriesLineWidth"],
            vals["SeriesLineLength"])
        seg(c[0], c[3], vals["ShuntLineWidth"],
            vals["ShuntLineLength"])
        seg(c[1], c[2], vals["ShuntLineWidth"],
            vals["ShuntLineLength"])
        return y_to_s(net.y_ports(p), zref)

    def coupling_props(rec):
        """Coupling/isolation/directivity in dB at the
        quarter-wave centre frequency (labelled guess:
        properties, not documented functions here)."""
        vals = rec["vals"]
        if rec["kind"] == "couplerBranchline":
            length = vals["SeriesLineLength"]
            width = vals["SeriesLineWidth"]
            _z, ee = segment_z(rec, width)
        else:
            length = vals["Length"]
            _z, ee, _l = line_static(rec) \
                if rec["kind"] in LINES else (50.0, 1.8, 0)
            if rec["kind"] == "couplerDirectional":
                _z, ee = microstrip(vals["Width"],
                                    vals["Height"],
                                    vals["EpsilonR"])
        fc = C0 / (4 * length * math.sqrt(ee))
        s = component_s(rec, fc, 50.0)
        def db(x):
            return -20 * math.log10(max(abs(x), 1e-12))
        if rec["kind"] == "couplerBranchline":
            coupling, isolation = db(s[2, 0]), db(s[3, 0])
        else:
            coupling, isolation = db(s[2, 0]), db(s[3, 0])
        return {"Coupling": coupling,
                "Isolation": isolation,
                "Directivity": isolation - coupling}

    def sparameters745(it, a):
        if a and rec_of(a[0], COMPONENTS) is not None:
            rec = need_rec("sparameters", a[0], COMPONENTS,
                           "جزء RF PCB")
            if len(a) < 2:
                err("sparameters", "بسامد لازم است")
            try:
                freqs = np.asarray(as_array(a[1]),
                                   dtype=float).ravel()
            except Exception:
                err("sparameters", "بسامد عددی لازم است")
            if freqs.size == 0 or np.any(freqs <= 0) \
                    or not np.all(np.isfinite(freqs)):
                err("sparameters", "بسامد مثبت باشد")
            zref = 50.0
            if len(a) >= 3:
                zref = scalar("sparameters", a[2], "Z0")
                if zref <= 0:
                    err("sparameters", "Z0 مثبت باشد")
            mats = [component_s(rec, float(f), zref)
                    for f in freqs]
            n = mats[0].shape[0]
            if len(mats) == 1:
                params = mats[0]
            else:
                params = np.stack(mats, axis=2)
            fields = ["NumPorts", "Frequencies",
                      "Parameters", "Impedance", "Type"]
            return StructArray(fields, [[{
                "NumPorts": sc(n),
                "Frequencies": freqs.reshape(1, -1),
                "Parameters": params,
                "Impedance": sc(zref),
                "Type": "sparameters"}]])
        return ORIG["sparameters"](it, a)

    # ---------- design ----------
    def clone_rec(rec):
        vals = copy.deepcopy(rec["vals"])
        out = make_obj(rec["kind"], vals)
        out["materials_explicit"] = \
            rec.get("materials_explicit", False)
        if rec["kind"] == "pcbComponent":
            out["layers"] = list(rec.get("layers") or [])
            out["boardshape"] = rec.get("boardshape")
            out["boardshape_id"] = rec.get("boardshape_id")
        if rec["kind"] == "pcbShape":
            out["tree"] = copy.deepcopy(rec["tree"])
        return out

    def design745(it, a):
        if not a or rec_of(a[0]) is None:
            return ORIG["design"](it, a)
        rec = need_rec("design", a[0], None, "جزء RF PCB")
        kind = rec["kind"]
        if kind in SHAPES or kind in (
                "pcbComponent", "pcbcascade", "pcbElement",
                "PCBReader", "PCBWriter"):
            err("design", f"طراحی {kind} نیست")
        need("design", a, 2)
        freq = scalar("design", a[1], "Frequency")
        if freq <= 0:
            err("design", "Frequency مثبت باشد")
        opts = pairs("design", a, 2)
        allowed = {"Z0", "LineLength", "Coupling",
                   "Inductance"}
        for k in opts:
            if k not in allowed:
                err("design", f"گزینهٔ ناشناخته: {k}")
        out = clone_rec(rec)
        vals = out["vals"]
        z0t = scalar("design", opts["Z0"], "Z0") \
            if "Z0" in opts else 50.0
        if z0t <= 0:
            err("design", "Z0 مثبت باشد")

        def lambda_g(width):
            _z, ee = segment_z(out, width) \
                if kind != "coplanarWaveguide" else \
                cpw(width, vals["Spacing"],
                    vals["EpsilonR"])
            return C0 / (freq * math.sqrt(ee))

        if kind in LINES:
            vals["Width"] = width_for_z0(out, z0t, kind)
            if kind == "coupledMicrostripLine" \
                    and "Coupling" in opts:
                coup = scalar("design", opts["Coupling"],
                              "Coupling")
                k = 10 ** (-coup / 20)
                if not (0 < k < 1):
                    err("design", "Coupling مثبت باشد")
                vals["Spacing"] = -vals["Height"] \
                    * math.log(k)
                vals["Width"] = width_for_z0(out, z0t, kind)
            if "LineLength" in opts:
                # guess: electrical length in guided
                # wavelengths
                ll = scalar("design", opts["LineLength"],
                            "LineLength")
                if ll <= 0:
                    err("design", "LineLength مثبت باشد")
                vals["Length"] = ll * lambda_g(vals["Width"])
            else:
                vals["Length"] = lambda_g(vals["Width"]) / 4
        elif kind == "couplerDirectional":
            if "Coupling" in opts:
                coup = scalar("design", opts["Coupling"],
                              "Coupling")
                k = 10 ** (-coup / 20)
                if not (0 < k < 1):
                    err("design", "Coupling مثبت باشد")
                vals["Spacing"] = -vals["Height"] \
                    * math.log(k)
            vals["Width"] = width_for_z0(
                out, z0t, "coupledMicrostripLine")
            vals["Length"] = lambda_g(vals["Width"]) / 4
        elif kind.startswith("wilkinson"):
            vals["PortLineWidth"] = width_for_z0(
                out, z0t, "microstripLine")
            if kind == "wilkinsonSplitter":
                vals["SplitLineWidth"] = width_for_z0(
                    out, z0t * math.sqrt(2),
                    "microstripLine")
                vals["Resistance"] = 2 * z0t
            vals["SplitLineLength"] = lambda_g(
                float(np.asarray(vals["SplitLineWidth"],
                                 float).ravel()[0])) / 4
            if kind == "wilkinsonSplitterUnequal":
                vals["MatchLineLength"] = \
                    vals["SplitLineLength"]
        elif kind == "couplerBranchline":
            vals["PortLineWidth"] = width_for_z0(
                out, z0t, "microstripLine")
            vals["SeriesLineWidth"] = width_for_z0(
                out, z0t / math.sqrt(2), "microstripLine")
            vals["ShuntLineWidth"] = width_for_z0(
                out, z0t, "microstripLine")
            vals["SeriesLineLength"] = lambda_g(
                vals["SeriesLineWidth"]) / 4
            vals["ShuntLineLength"] = lambda_g(
                vals["ShuntLineWidth"]) / 4
        elif kind == "spiralInductor":
            if "Inductance" in opts:
                target = scalar("design",
                                opts["Inductance"],
                                "Inductance")
                if target <= 0:
                    err("design", "Inductance مثبت باشد")
                lo, hi = 0.1, 100.0
                for _ in range(80):
                    mid = (lo + hi) / 2
                    vals["NumTurns"] = mid
                    ind = derived_values(out)["Inductance"]
                    if ind < target:
                        lo = mid
                    else:
                        hi = mid
                vals["NumTurns"] = (lo + hi) / 2
        return build_struct(out)

    # ---------- current / charge / layout / show ----------
    def profile_rec(rec):
        kind, vals = rec["kind"], rec["vals"]
        if kind in LINES or kind == "couplerDirectional":
            return vals["Length"], vals.get("Width", 0.005)
        if kind.startswith("wilkinson"):
            return vals["SplitLineLength"], \
                float(np.asarray(vals["SplitLineWidth"],
                                 float).ravel()[0])
        if kind == "couplerBranchline":
            return vals["SeriesLineLength"], \
                vals["SeriesLineWidth"]
        if kind == "spiralInductor":
            return derived_values(rec)["OuterDiameter"], \
                vals["Width"]
        if kind == "pcbComponent":
            return 0.06, vals["FeedDiameter"]
        err("current", f"پروفایل {kind} نیست")

    def current745(it, a):
        need("current", a, 1, 2)
        rec = need_rec("current", a[0], COMPONENTS,
                       "جزء RF PCB")
        freq = freq_arg("current", a, 1) or 1e9
        length, _w = profile_rec(rec)
        if rec["kind"] in LINES:
            z0, ee, alpha = dispersed(rec, freq) \
                if rec.get("materials_explicit") else \
                (*line_static(rec)[:2], 0.0)
        else:
            z0, ee, alpha = 50.0, 1.8, 0.0
        x = np.linspace(0, length, 51)
        beta = 2 * math.pi * freq * math.sqrt(ee) / C0
        cur = np.exp(-(alpha + 1j * beta) * x)
        fields = ["Type", "Frequencies", "Position",
                  "Current", "ElementType"]
        return StructArray(fields, [[{
            "Type": "current", "Frequencies": sc(freq),
            "Position": x.reshape(1, -1),
            "Current": cur.reshape(1, -1),
            "ElementType": rec["kind"]}]])

    def charge745(it, a):
        need("charge", a, 1, 2)
        rec = need_rec("charge", a[0], COMPONENTS,
                       "جزء RF PCB")
        freq = freq_arg("charge", a, 1) or 1e9
        length, _w = profile_rec(rec)
        if rec["kind"] in LINES:
            z0, ee, alpha = dispersed(rec, freq) \
                if rec.get("materials_explicit") else \
                (*line_static(rec)[:2], 0.0)
        else:
            z0, ee, alpha = 50.0, 1.8, 0.0
        x = np.linspace(0, length, 51)
        beta = 2 * math.pi * freq * math.sqrt(ee) / C0
        vp = C0 / math.sqrt(ee)
        cap = 1.0 / (z0 * vp)  # F/m
        volt = z0 * np.exp(-(alpha + 1j * beta) * x)
        fields = ["Type", "Frequencies", "Position",
                  "Charge", "ElementType"]
        return StructArray(fields, [[{
            "Type": "charge", "Frequencies": sc(freq),
            "Position": x.reshape(1, -1),
            "Charge": (cap * volt).reshape(1, -1),
            "ElementType": rec["kind"]}]])

    def feed_current745(it, a):
        need("feedCurrent", a, 1, 2)
        rec = need_rec("feedCurrent", a[0], COMPONENTS,
                       "جزء RF PCB")
        freq = freq_arg("feedCurrent", a, 1) or 1e9
        s = component_s(rec, freq, 50.0)
        s11 = s[0, 0]
        if abs(1 - s11) < 1e-12:
            err("feedCurrent", "امپدانس ورودی بی‌نهایت است")
        zin = 50.0 * (1 + s11) / (1 - s11)
        # guess: 1 V feed excitation
        return sc(abs(1.0 / zin)) if abs(zin) else sc(0.0)

    def layout745(it, a):
        need("layout", a, 1, 1)
        rec = need_rec("layout", a[0],
                       COMPONENTS + SHAPES
                       + ("PCBReader", "PCBWriter"),
                       "جزء RF PCB")
        if rec["kind"] in SHAPES:
            bounds = tree_bounds(shape_tree(rec))
            num_layers = 1
        elif rec["kind"] == "pcbComponent":
            bounds = (-0.03, -0.03, 0.03, 0.03)
            num_layers = len(rec.get("layers") or [])
        else:
            length, width = profile_rec(rec) \
                if rec["kind"] in COMPONENTS else (0, 0)
            bounds = (-length / 2, -width / 2,
                      length / 2, width / 2)
            num_layers = 3
        print(f"layout {rec['kind']}: "
              f"bounds={bounds} layers={num_layers}")
        fields = ["Type", "ElementType", "Bounds",
                  "NumLayers", "FeedLocations"]
        return StructArray(fields, [[{
            "Type": "layout", "ElementType": rec["kind"],
            "Bounds": np.array([bounds], dtype=float),
            "NumLayers": sc(num_layers),
            "FeedLocations": rec["vals"].get(
                "FeedLocations", empty())}]])

    def show745(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            print(f"{rec['kind']} with properties:")
            der = derived_values(rec)
            for k in prop_names(rec["kind"]):
                if k in der:
                    print(f"  {k}: {der[k]}")
                elif k in rec["vals"]:
                    print(f"  {k}: {rec['vals'][k]}")
            return empty()
        return ORIG["show"](it, a)

    def mesh745(it, a):
        if a and rec_of(a[0]) is not None:
            try:
                nout = it._nout_stack[-1]
            except Exception:
                nout = 1
            if nout >= 1:
                err("mesh", "مش MoM در تراز نیست و شمار "
                            "مثلث ساخته نمی‌شود")
            print(f"mesh {rec_of(a[0])['kind']}: مش MoM "
                  "در تراز نیست؛ هندسه با layout است")
            return empty()
        return ORIG["mesh"](it, a)

    def area745(it, a):
        if len(a) == 1 and rec_of(a[0], SHAPES) is not None:
            return sc(shape_area(rec_of(a[0], SHAPES)))
        return ORIG["area"](it, a)

    def shape_binary(name, op):
        def fn(it, a):
            if len(a) == 2 \
                    and rec_of(a[0], SHAPES) is not None \
                    and rec_of(a[1], SHAPES) is not None:
                return boolean_shape(
                    op, rec_of(a[0], SHAPES),
                    rec_of(a[1], SHAPES))
            return ORIG[name](it, a)
        return fn

    # ---------- Gerber RS-274X real files ----------
    def geometry(rec):
        """(polygons with polarity, circles, polylines)"""
        kind, vals = rec["kind"], rec["vals"]
        polys, circles, lines = [], [], []
        def rect(cx, cy, length, width):
            return [(cx - length / 2, cy - width / 2),
                    (cx + length / 2, cy - width / 2),
                    (cx + length / 2, cy + width / 2),
                    (cx - length / 2, cy + width / 2)]
        if kind in SHAPES:
            tree = shape_tree(rec)
            def walk(t, polarity):
                if t[0] == "leaf":
                    for p in t[1]:
                        polys.append((p, polarity))
                elif t[0] == "subtract":
                    walk(t[1], polarity)
                    walk(t[2], -polarity)
                else:
                    walk(t[1], polarity)
                    walk(t[2], polarity)
            walk(tree, 1)
        elif kind in ("microstripLine",
                      "coplanarWaveguide"):
            polys.append((rect(0, 0, vals["Length"],
                               vals["Width"]), 1))
            if kind == "coplanarWaveguide":
                off = vals["Width"] / 2 + vals["Spacing"] \
                    + 0.0025
                polys.append((rect(0, off, vals["Length"],
                                   0.005), 1))
                polys.append((rect(0, -off, vals["Length"],
                                   0.005), 1))
        elif kind in ("coupledMicrostripLine",
                      "couplerDirectional"):
            off = vals["Spacing"] / 2 + vals["Width"] / 2
            polys.append((rect(0, off, vals["Length"],
                               vals["Width"]), 1))
            polys.append((rect(0, -off, vals["Length"],
                               vals["Width"]), 1))
        elif kind.startswith("wilkinson"):
            sw = float(np.asarray(vals["SplitLineWidth"],
                                  float).ravel()[0])
            polys.append((rect(-vals["PortLineLength"] / 2,
                               0, vals["PortLineLength"],
                               vals["PortLineWidth"]), 1))
            for sgn in (1, -1):
                polys.append((rect(
                    vals["SplitLineLength"] / 2,
                    sgn * 0.005, vals["SplitLineLength"],
                    sw), 1))
        elif kind == "couplerBranchline":
            polys.append((rect(0, 0.01,
                               vals["SeriesLineLength"],
                               vals["SeriesLineWidth"]), 1))
            polys.append((rect(0, -0.01,
                               vals["SeriesLineLength"],
                               vals["SeriesLineWidth"]), 1))
            polys.append((rect(-0.015, 0,
                               vals["ShuntLineWidth"],
                               vals["ShuntLineLength"]), 1))
            polys.append((rect(0.015, 0,
                               vals["ShuntLineWidth"],
                               vals["ShuntLineLength"]), 1))
        elif kind == "spiralInductor":
            pts = []
            n = int(round(vals["NumTurns"]))
            for i in range(n):
                d = (vals["InnerDiameter"]
                     + 2 * i * (vals["Width"]
                                + vals["Spacing"])) / 2
                pts += [(-d, -d), (d, -d), (d, d), (-d, d),
                        (-d, -d)]
            lines.append((pts, vals["Width"]))
        elif kind == "pcbComponent":
            board = rec.get("boardshape")
            if board is not None \
                    and rec_of(board, SHAPES) is not None:
                polys.extend(geometry(
                    rec_of(board, SHAPES))[0])
            else:
                polys.append((rect(0, 0, 0.06, 0.06), 1))
            feeds = np.asarray(
                vals.get("FeedLocations", empty()),
                dtype=float)
            if feeds.size:
                for x, y in feeds.reshape(-1, 2):
                    circles.append(((float(x), float(y)),
                                    vals["FeedDiameter"]))
        elif kind == "pcbcascade":
            x_off = 0.0
            for cid in rec.get("component_ids", []):
                crec = S["objs"][cid]
                p, c, l = geometry(crec)
                polys.extend(
                    ([(x + x_off, y) for x, y in poly],
                     pol) for poly, pol in p)
                circles.extend(
                    ((x + x_off, y), d) for (x, y), d in c)
                lines.extend(
                    ([(x + x_off, y) for x, y in pts], w)
                    for pts, w in l)
                x_off += crec["vals"].get("Length", 0.02)
        elif kind == "pcbElement":
            return geometry(S["objs"][rec["element_id"]])
        elif kind == "PCBWriter":
            return geometry(S["objs"][rec["design_id"]])
        return polys, circles, lines

    def gerber_text(rec):
        polys, circles, lines = geometry(rec)
        eff = S["objs"][rec["design_id"]] \
            if rec["kind"] == "PCBWriter" else rec
        layers = len(eff.get("layers") or []) or 3
        out = ["G04 Taraz RF PCB*",
               f"G04 elementType={eff['kind']} "
               f"layers={layers}*",
               "%FSLAX46Y46*%", "%MOMM*%",
               "%ADD10C,0.100000*%"]

        # coordinates: metres -> mm with 6 decimals
        def coord_mm(x, y):
            return (f"X{int(round(x * 1e9)):+010d}"
                    f"Y{int(round(y * 1e9)):+010d}")
        # note: x[m]*1000 = mm; 6 decimals => x*1e9 units
        out.append("D10*")
        for poly, polarity in polys:
            out.append("%LPD*%" if polarity > 0
                       else "%LPC*%")
            out.append("G36*")
            out.append(coord_mm(*poly[0]) + "D02*")
            for p in poly[1:] + [poly[0]]:
                out.append(coord_mm(*p) + "D01*")
            out.append("G37*")
        out.append("%LPD*%")
        ap = 11
        for pts, width in lines:
            out.append(f"%ADD{ap}C,{width * 1000:.6f}*%")
            out.append(f"D{ap}*")
            ap += 1
            out.append(coord_mm(*pts[0]) + "D02*")
            for p in pts[1:]:
                out.append(coord_mm(*p) + "D01*")
        for (x, y), dia in circles:
            out.append(f"%ADD{ap}C,{dia * 1000:.6f}*%")
            out.append(f"D{ap}*")
            ap += 1
            out.append(coord_mm(x, y) + "D03*")
        out.append("M02*")
        return "\n".join(out) + "\n"

    def parse_gerber(path):
        with open(path, encoding="utf-8",
                  errors="replace") as fh:
            text = fh.read()
        element_type, layers = "", 1
        m = re.search(r"elementType=(\w+)", text)
        if m:
            element_type = m.group(1)
        m = re.search(r"layers=(\d+)", text)
        if m:
            layers = int(m.group(1))
        dec = 6
        m = re.search(r"%FSLAX\d(\d)Y\d(\d)\*%", text)
        if m:
            dec = int(m.group(1))
        unit = 1e-3  # mm -> m
        if "%MOIN*%" in text:
            unit = 0.0254
        apertures = len(re.findall(r"%ADD\d+", text))
        draws = len(re.findall(r"D01\*", text))
        flashes = len(re.findall(r"D03\*", text))
        pts, region, area = [], None, 0.0

        def parse_coord(tok, axis):
            m2 = re.search(axis + r"([+-]?[\d.]+)", tok)
            if not m2:
                return None
            raw = m2.group(1)
            if "." in raw:
                return float(raw) * unit
            return int(raw) / (10 ** dec) * unit

        cur = (0.0, 0.0)
        for tok in re.split(r"\*", text):
            tok = tok.strip().strip("%").strip()
            if "G36" in tok:
                region = []
                continue
            if "G37" in tok:
                if region and len(region) >= 3:
                    a = 0.0
                    for i in range(len(region)):
                        x0, y0 = region[i]
                        x1, y1 = region[(i + 1)
                                        % len(region)]
                        a += x0 * y1 - x1 * y0
                    area += abs(a) / 2
                region = None
                continue
            x = parse_coord(tok, "X")
            y = parse_coord(tok, "Y")
            if x is None and y is None:
                continue
            cur = (cur[0] if x is None else x,
                   cur[1] if y is None else y)
            pts.append(cur)
            if region is not None:
                region.append(cur)
        if pts:
            bounds = np.array([[
                min(p[0] for p in pts),
                min(p[1] for p in pts),
                max(p[0] for p in pts),
                max(p[1] for p in pts)]])
        else:
            bounds = empty()
        return {"ElementType": element_type,
                "NumLayers": float(layers),
                "ApertureCount": float(apertures),
                "DrawCount": float(draws + flashes),
                "Bounds": bounds, "Area": float(area),
                "Exists": 1.0}

    def reader_struct(fname, info):
        vals = defaults("PCBReader")
        vals.update(info)
        vals["FileName"] = fname
        rec = make_obj("PCBReader", vals)
        return build_struct(rec)

    def gerber_write(it, a):
        need("gerberWrite", a, 1, 2)
        rec = need_rec("gerberWrite", a[0],
                       COMPONENTS + SHAPES + ("PCBWriter",),
                       "جزء RF PCB")
        fname = text_of(a[1]) if len(a) == 2 \
            else "pcb742.gbr"
        if not fname:
            err("gerberWrite", "نام فایل متن لازم است")
        try:
            with open(fname, "w", encoding="utf-8") as fh:
                fh.write(gerber_text(rec))
        except OSError as exc:
            err("gerberWrite", f"نوشتن فایل نشد: {exc}")
        return fname

    def gerber_read(it, a):
        need("gerberRead", a, 1, 1)
        fname = text_of(a[0])
        if fname is None or not os.path.isfile(fname):
            err("gerberRead", f"فایل Gerber نیست: {fname}")
        return reader_struct(fname, parse_gerber(fname))

    def pcb_reader(it, a):
        need("PCBReader", a, 0, 1)
        fname = text_of(a[0]) if a else ""
        if fname is None:
            err("PCBReader", "نام فایل متن لازم است")
        if fname and os.path.isfile(fname):
            return reader_struct(fname,
                                 parse_gerber(fname))
        # labelled guess: missing file stays a lenient
        # reader object with Exists=0 (step-742 help
        # example reads before any write in isolation)
        vals = defaults("PCBReader")
        vals["FileName"] = fname
        rec = make_obj("PCBReader", vals)
        return build_struct(rec)

    def pcb_writer(it, a):
        need("PCBWriter", a, 0, 1)
        rec = make_obj("PCBWriter")
        if a:
            apply_prop("PCBWriter", rec, "Design", a[0])
            drec = S["objs"][rec["design_id"]]
            rec["vals"]["NumLayers"] = float(
                len(drec.get("layers") or []) or 3)
        return build_struct(rec)

    # ---------- generic object protocol ----------
    def class745(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            return rec_of(a[0])["kind"]
        return ORIG["class"](it, a)

    def isa745(it, a):
        if len(a) == 2 and rec_of(a[0]) is not None:
            t = text_of(a[1])
            if t is not None:
                return lg(t in (rec_of(a[0])["kind"],
                                "handle"))
        return ORIG["isa"](it, a)

    def isobject745(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            return lg(True)
        return ORIG["isobject"](it, a)

    def properties745(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            names = prop_names(rec_of(a[0])["kind"])
            return CellArray([[n] for n in names])
        return ORIG["properties"](it, a)

    def methods745(it, a):
        if a and rec_of(a[0]) is not None:
            names = list(METHODS.get(rec_of(a[0])["kind"],
                                     ()))
            return CellArray([[n] for n in names])
        return ORIG["methods"](it, a)

    def get745(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            obj = build_struct(rec)
            if len(a) == 1:
                fields = prop_names(rec["kind"])
                return StructArray(fields, [[{
                    k: obj.data[0][0][k] for k in fields}]])
            t = text_arg("get", a[1], "نام ویژگی")
            if t not in prop_names(rec["kind"]):
                err("get", f"ویژگی ناشناخته: {t}")
            return obj.data[0][0][t]
        return ORIG["get"](it, a)

    def set745(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            if len(a) == 1:
                names = sorted(writable(rec["kind"]))
                return CellArray([[n] for n in names])
            for k, v in pairs("set", a, 1).items():
                if k not in writable(rec["kind"]):
                    err("set", f"ویژگی '{k}' نوشتنی نیست")
                apply_prop("set", rec, k, v)
            return build_struct(rec)
        return ORIG["set"](it, a)

    def isvalid745(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            return lg(not rec_of(a[0]).get("deleted"))
        return ORIG["isvalid"](it, a)

    def eq745(it, a):
        if len(a) == 2 and (rec_of(a[0]) is not None
                            or rec_of(a[1]) is not None):
            return lg(rec_of(a[0]) is not None
                      and rec_of(a[1]) is not None
                      and id_of(a[0]) == id_of(a[1]))
        return ORIG["eq"](it, a)

    def ne745(it, a):
        if len(a) == 2 and (rec_of(a[0]) is not None
                            or rec_of(a[1]) is not None):
            return lg(not (rec_of(a[0]) is not None
                           and rec_of(a[1]) is not None
                           and id_of(a[0]) == id_of(a[1])))
        return ORIG["ne"](it, a)

    def delete745(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            rec_of(a[0])["deleted"] = True
            return empty()
        return ORIG["delete"](it, a)

    def copyobj745(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            out = clone_rec(rec)
            if rec["kind"] == "pcbcascade":
                out["component_ids"] = list(
                    rec.get("component_ids", []))
                out["component_types"] = list(
                    rec.get("component_types", []))
            if rec["kind"] == "pcbElement":
                out["element"] = rec.get("element")
                out["element_id"] = rec.get("element_id")
            if rec["kind"] == "PCBWriter":
                out["design"] = rec.get("design")
                out["design_id"] = rec.get("design_id")
            return build_struct(out)
        return ORIG["copyobj"](it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        rec = rec_of(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        rec["struct"] = value
        sync_from_struct(rec)
        if prop in METHODS.get(rec["kind"], ()):
            err(rec["kind"],
                f"روش '{prop}' فقط‌خواندنی است")
        if prop in writable(rec["kind"]):
            apply_prop(rec["kind"], rec, prop, val)
            build_struct(rec, value)
            return value
        if prop in prop_names(rec["kind"]):
            err(rec["kind"],
                f"ویژگی '{prop}' فقط‌خواندنی است")
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        rx, ry = rec_of(x), rec_of(y)
        if op in ("+", "-", "&") \
                and rx is not None and ry is not None \
                and rx["kind"] in SHAPES \
                and ry["kind"] in SHAPES:
            return boolean_shape(
                {"+" : "union", "-": "subtract",
                 "&": "inter"}[op], rx, ry)
        if op in ("==", "~=") and rx is not None \
                and ry is not None:
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {"current": current745, "charge": charge745,
           "layout": layout745,
           "feedCurrent": feed_current745}
    HELP_NEW = {
        "current": (
            "c = current(obj,freq)\n"
            "پروفایل تحلیلی جریان موج رونده روی جزء RF "
            "PCB؛ حل‌گر MoM نیست.\n"
            "مثال: c=current(microstripLine(),1e9); "
            "s=numel(c.Current);"),
        "charge": (
            "c = charge(obj,freq)\n"
            "پروفایل تحلیلی بار بر واحد طول روی جزء RF "
            "PCB؛ حل‌گر MoM نیست.\n"
            "مثال: c=charge(microstripLine(),1e9); "
            "s=numel(c.Charge);"),
        "layout": (
            "l = layout(obj)\n"
            "خلاصهٔ هندسه و لایه‌های جزء RF PCB.\n"
            "مثال: s=layout(pcbComponent()).NumLayers;"),
        "feedCurrent": (
            "i = feedCurrent(obj,freq)\n"
            "جریان تغذیه با تحریک ۱ ولت از امپدانس ورودی "
            "(حدس برچسب‌خورده).\n"
            "مثال: s=feedCurrent(microstripLine(),1e9);"),
    }
    OVERRIDES = {}
    for _k in ("pcbComponent", "microstripLine",
               "coplanarWaveguide",
               "coupledMicrostripLine",
               "wilkinsonSplitter",
               "wilkinsonSplitterUnequal",
               "wilkinsonSplitterWideband",
               "couplerBranchline", "couplerDirectional",
               "spiralInductor", "traceRectangular",
               "traceTee", "traceCross", "traceSpiral",
               "traceTapered", "traceStep", "radial",
               "delta", "curve"):
        OVERRIDES[_k] = construct(_k)
    OVERRIDES.update({
        "pcbcascade": pcbcascade,
        "getZ0": get_z0, "getZEven": get_z_even,
        "getZOdd": get_z_odd,
        "propagationDelay": propagation_delay,
        "rlgc": rlgc, "gerberWrite": gerber_write,
        "gerberRead": gerber_read,
        "PCBReader": pcb_reader, "PCBWriter": pcb_writer,
        "pcbElement": pcb_element,
        "design": design745,
        "sparameters": sparameters745,
        "area": area745, "show": show745,
        "mesh": mesh745,
        "add": shape_binary("add", "union"),
        "subtract": shape_binary("subtract", "subtract"),
        "intersect": shape_binary("intersect", "inter"),
        "copyobj": copyobj745, "class": class745,
        "isa": isa745, "isobject": isobject745,
        "properties": properties745,
        "methods": methods745, "get": get745,
        "set": set745, "isvalid": isvalid745,
        "eq": eq745, "ne": ne745, "delete": delete745,
    })
    HELP_FIX = {
        "design": (
            "obj2 = design(obj,freq,'Z0',z0,"
            "'LineLength',ll)\n"
            "طراحی جزء RF PCB حول بسامد؛ روی آنتن رفتار "
            "پیشین است. LineLength موج‌راهنماست (حدس).\n"
            "مثال: m=design(microstripLine(),3e9,'Z0',70,"
            "'LineLength',1.5); s=m.Width;"),
        "sparameters": (
            "sp = sparameters(obj,freq) یا صورت‌های پیشین\n"
            "پارامتر S تحلیلی جزء RF PCB؛ روی داده و فایل "
            "رفتار پیشین است.\n"
            "مثال: sp=sparameters(microstripLine(),1e9); "
            "s=sp.NumPorts;"),
        "area": (
            "a = area(shape) یا صورت‌های پیشین\n"
            "مساحت شکل RF PCB؛ روی polyshape و عدد رفتار "
            "پیشین است.\n"
            "مثال: s=area(traceRectangular());"),
        "show": (
            "show(obj)\n"
            "نمایش ویژگی‌های جزء RF PCB یا آنتن.\n"
            "مثال: show(microstripLine()); s=1;"),
        "mesh": (
            "mesh(obj)\n"
            "مش MoM در تراز نیست؛ بی‌خروجی یادداشت صریح و "
            "با خروجی خطای صادقانه.\n"
            "مثال: mesh(microstripLine()); s=1;"),
        "add": (
            "u = add(shape1,shape2) یا صورت مدار پیشین\n"
            "اجتماع دو شکل RF PCB.\n"
            "مثال: s=add(traceRectangular(),"
            "traceRectangular()).Area;"),
        "subtract": (
            "u = subtract(shape1,shape2) یا صورت polyshape "
            "پیشین\n"
            "تفاضل دو شکل RF PCB.\n"
            "مثال: s=subtract(traceRectangular(),"
            "traceRectangular()).Area;"),
        "intersect": (
            "u = intersect(shape1,shape2) یا صورت‌های "
            "پیشین\n"
            "اشتراک دو شکل RF PCB.\n"
            "مثال: s=intersect(traceRectangular(),"
            "traceRectangular()).Area;"),
        "gerberWrite": (
            "gerberWrite(obj,filename)\n"
            "نوشتن فایل واقعی Gerber RS-274X از جزء RF "
            "PCB.\n"
            "مثال: s=strcmp(gerberWrite(pcbComponent(),"
            "'b745.gbr'),'b745.gbr');"),
        "gerberRead": (
            "r = gerberRead(filename)\n"
            "خواندن فایل واقعی Gerber؛ نوع جزء و کران و "
            "مساحت ناحیه‌ها خوانده می‌شود.\n"
            "مثال: gerberWrite(pcbComponent(),'b745r.gbr');"
            " s=strcmp(gerberRead('b745r.gbr').Type,"
            "'PCBReader');"),
        "getZ0": (
            "z = getZ0(line) یا getZ0(line,freq)\n"
            "امپدانس مشخصهٔ خط؛ با بسامد پراکندگی رفتاری "
            "اعمال می‌شود.\n"
            "مثال: s=getZ0(microstripLine());"),
    }
    ARITY_FIX = {"design": (-1, 1), "mesh": (-1, 1),
                 "getZ0": (-1, 1), "getZEven": (-1, 1),
                 "getZOdd": (-1, 1), "add": (-1, 1)}
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, HELP_FIX.get(nm, ORIG_HELP[nm]),
                   ARITY_FIX.get(nm, ORIG_ARITY[nm]),
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
