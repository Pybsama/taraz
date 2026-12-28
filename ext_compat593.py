# -*- coding: utf-8 -*-
"""گام ۵۹۳ — سازگاری Mapping Toolbox: باقی‌مانده‌های D1 تا D8
گام ۵۹۰ (fuzz590-fa.md).

قراردادها از صفحه‌های رسمی MathWorks راستی‌آزمایی شده‌اند:
oblateSpheroid (ویژگی‌های به‌هم‌پیوسته؛ نشاندن SemimajorAxis
شکل را نگه می‌دارد و SemiminorAxis را مقیاس می‌کند؛ نشاندن
SemiminorAxis و InverseFlattening و Eccentricity شکل را عوض
می‌کند؛ Flattening و ThirdFlattening و MeanRadius و
SurfaceArea و Volume فقط‌خواندنی‌اند و MeanRadius برابر
(2a+b)/3 است)، distdim (نام‌های جرم earth و sun و moon و
mercury و venus و mars و jupiter و saturn و uranus و
neptune و pluto؛ شعاع پیش‌فرض ۶۳۷۱ کیلومتر؛ ft فوت
نقشه‌برداری آمریکاست)، validateLengthUnit (جدول کامل
نام‌های استاندارد و جمع‌ها در بیشتر موارد)، earthRadius
(صورت برهنهٔ بی‌پرانتز)، stdm و meanm (ماتریس ستون‌به‌ستون
و خروجی سطری)، newpole (orientation در سند همواره صفر است)،
track1 (مسیر کامل رامب در قطب‌ها پایان می‌یابد).

روش الگوی ext_compat است: نسخهٔ پیشین در ORIG نگه داشته
می‌شود و هرجا رفتار تازه لازم نیست، کار عیناً به همان نسخه
سپرده می‌شود تا شاهد فاز گام ۵۹۰ دست‌نخورده بماند. شعاع
کرهٔ مرجع اجرام distdim از جدول referenceSphere گام ۴۲۹
است (شعاع‌های حجمی NASA و IAU؛ مقدار دقیق جدول منتشرنشدهٔ
MathWorks وارسی نشده و در compat593-fa.md ثبت است).
نام تازه‌ای ساخته نمی‌شود؛ فقط نام‌های موجود بازنویسی
می‌شوند.
"""
import math

import mr as _mr


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "نقشه‌برداری و ژئودزی"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۵۹۳: " + note +
                         "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۵۹۳: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(nout)
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    def nout(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    # ---------- D1: oblateSpheroid به‌هم‌پیوسته ----------
    PROPS = ["SemimajorAxis", "SemiminorAxis",
             "InverseFlattening", "Eccentricity", "Flattening",
             "ThirdFlattening", "MeanRadius", "SurfaceArea",
             "Volume"]
    READONLY = ("Flattening", "ThirdFlattening", "MeanRadius",
                "SurfaceArea", "Volume")

    def is_oblate(v):
        return (isinstance(v, StructArray)
                and list(v.fields) == PROPS)

    def _scalar(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray)):
            err(name, f"{what} اسکالر عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.size != 1:
            err(name, f"{what} اسکالر عددی باشد")
        if np.iscomplexobj(a) and np.any(a.imag != 0):
            err(name, f"{what} حقیقی باشد")
        return float(np.real(a).ravel()[0])

    def _derive(a, b, keep=None):
        """همهٔ ویژگی‌ها از a و b؛ keep مقدار دقیق نشاندن را
        برای همان ویژگی نگه می‌دارد."""
        f = (a - b) / a
        ecc = math.sqrt(max(0.0, 1.0 - (b / a) ** 2))
        if ecc == 0.0:
            area = 4.0 * math.pi * a * a
        elif ecc >= 1.0:
            area = 2.0 * math.pi * a * a
        else:
            area = 2.0 * math.pi * a * a * (
                1.0 + (1.0 - ecc * ecc) / ecc
                * math.atanh(ecc))
        vals = {
            "SemimajorAxis": a,
            "SemiminorAxis": b,
            "InverseFlattening":
                math.inf if f == 0.0 else 1.0 / f,
            "Eccentricity": ecc,
            "Flattening": f,
            "ThirdFlattening": (a - b) / (a + b)
            if a + b > 0 else 0.0,
            "MeanRadius": (2.0 * a + b) / 3.0,
            "SurfaceArea": area,
            "Volume": 4.0 / 3.0 * math.pi * a * a * b,
        }
        if keep is not None:
            vals[keep[0]] = keep[1]
        row = {k: np.array([[vals[k]]]) for k in PROPS}
        return StructArray(PROPS, [[row]])

    def _current(v):
        d = v.data[0][0]
        a = float(np.asarray(d["SemimajorAxis"],
                             dtype=float).ravel()[0])
        b = float(np.asarray(d["SemiminorAxis"],
                             dtype=float).ravel()[0])
        return a, b

    def oblate_set(v, field, val):
        """نسخهٔ تازهٔ کره‌وار پس از نشاندن یک ویژگی مستند؛
        اصل دست‌نخورده می‌ماند (کلاس مقداری)."""
        name = "oblateSpheroid"
        if field in READONLY:
            err(name, f"ویژگی {field} فقط‌خواندنی است")
        if field not in PROPS:
            err(name, f"ویژگی ناشناخته: {field}")
        a, b = _current(v)
        x = _scalar(name, val, field)
        if field == "SemimajorAxis":
            if not (math.isfinite(x) and x > 0):
                err(name, "SemimajorAxis اسکالر مثبت متناهی "
                          "باشد")
            # شکل نگه داشته می‌شود: b مقیاس می‌شود
            return _derive(x, b * x / a)
        if field == "SemiminorAxis":
            if not (math.isfinite(x) and 0.0 <= x <= a):
                err(name, "SemiminorAxis نامنفی متناهی و "
                          "حداکثر SemimajorAxis باشد")
            return _derive(a, x)
        if field == "InverseFlattening":
            if not (x >= 1.0):
                err(name, "InverseFlattening در [1, Inf] باشد")
            b_new = a if math.isinf(x) else a * (1.0 - 1.0 / x)
            return _derive(a, b_new,
                           keep=("InverseFlattening", x))
        # Eccentricity
        if not (0.0 <= x <= 1.0):
            err(name, "Eccentricity در [0, 1] باشد")
        return _derive(a, a * math.sqrt(1.0 - x * x),
                       keep=("Eccentricity", x))

    _prev_assign = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)

    def assign_hook(value, field, val):
        if is_oblate(value) and value.size == 1:
            return oblate_set(value, field, val)
        if _prev_assign is not None:
            return _prev_assign(value, field, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def b_oblate(it, a):
        return call_orig("oblateSpheroid", it, a)

    def b_class(it, a):
        if a and is_oblate(a[0]):
            return "oblateSpheroid"
        return call_orig("class", it, a)

    def b_isa(it, a):
        if len(a) >= 2 and is_oblate(a[0]):
            want = text_of(a[1])
            if want is not None:
                return np.array(
                    [[1.0 if want == "oblateSpheroid" else 0.0]])
        return call_orig("isa", it, a)

    def b_isobject(it, a):
        if a and is_oblate(a[0]):
            return np.array([[1.0]])
        return call_orig("isobject", it, a)

    def _names_cell(names):
        return CellArray([[n] for n in names])

    def b_properties(it, a):
        if a and (is_oblate(a[0])
                  or text_of(a[0]) == "oblateSpheroid"):
            return _names_cell(PROPS)
        return call_orig("properties", it, a)

    def b_fieldnames(it, a):
        if a and is_oblate(a[0]):
            return _names_cell(PROPS)
        return call_orig("fieldnames", it, a)

    def b_isprop(it, a):
        if len(a) >= 2 and is_oblate(a[0]):
            want = text_of(a[1])
            if want is not None:
                return np.array(
                    [[1.0 if want in PROPS else 0.0]])
        return call_orig("isprop", it, a)

    def b_disp(it, a):
        if a and is_oblate(a[0]) and a[0].size == 1:
            d = a[0].data[0][0]

            def fmt(k):
                x = float(np.asarray(d[k], dtype=float)
                          .ravel()[0])
                return "Inf" if math.isinf(x) else repr(x)

            lines = ["oblateSpheroid with defining properties:"]
            for k in PROPS[:4]:
                lines.append(f"{k:>24}: {fmt(k)}")
            lines.append("  and additional properties:")
            for k in PROPS[4:]:
                lines.append(f"    {k}")
            print("\n".join(lines))
            return np.empty((0, 0))
        return call_orig("disp", it, a)

    def b_length(it, a):
        if a and is_oblate(a[0]):
            return np.array([[float(max(a[0].shape))]])
        return call_orig("length", it, a, nout(it))

    def b_size(it, a):
        if a and is_oblate(a[0]):
            r, c = a[0].shape
            if len(a) >= 2:
                d = int(_scalar("size", a[1], "dim"))
                return np.array(
                    [[float(r if d == 1 else c if d == 2
                            else 1)]])
            return multi_out(it, [np.array([[float(r),
                                             float(c)]]),
                                  np.array([[float(r)]]),
                                  np.array([[float(c)]])])
        return call_orig("size", it, a, nout(it))

    def b_isempty(it, a):
        if a and is_oblate(a[0]):
            return np.array([[1.0 if a[0].size == 0 else 0.0]])
        return call_orig("isempty", it, a, nout(it))

    def b_get(it, a):
        if a and is_oblate(a[0]) and a[0].size == 1:
            d = a[0].data[0][0]
            if len(a) == 1:
                row = {k: d[k] for k in PROPS}
                return StructArray(PROPS, [[row]])
            want = text_of(a[1])
            if want is None or want not in PROPS:
                err("get", f"ویژگی ناشناخته: {want}")
            return d[want]
        return call_orig("get", it, a, nout(it))

    def b_set(it, a):
        if a and is_oblate(a[0]) and a[0].size == 1:
            if len(a) < 3 or len(a) % 2 == 0:
                err("set", "جفت‌های نام و مقدار می‌خواهد: "
                           "set(e,'SemimajorAxis',6378137)")
            out = a[0]
            for i in range(1, len(a), 2):
                want = text_of(a[i])
                if want is None:
                    err("set", "نام ویژگی متن باشد")
                out = oblate_set(out, want, a[i + 1])
            return out
        return call_orig("set", it, a, nout(it))

    # ---------- D5/D6: نام‌های استاندارد واحد ----------
    def _norm(u):
        return "".join(ch for ch in u.lower()
                       if ch not in " .'()")

    # صورت‌هایی که جدول رسمی validateLengthUnit می‌پذیرد ولی
    # نسخهٔ گام ۵۹۰ نداشت، و نام استاندارد مایل نقشه‌برداری
    # با صورت کامل مستندش؛ مقدار متری هیچ‌کدام عوض نمی‌شود.
    UNIT_SPECIAL = {
        "indianfeet": ("Indian foot", "Indian foot"),
        "clarkesfeet": ("Clarke's foot", "Clarke's foot"),
        "clarkefeet": ("Clarke's foot", "Clarke's foot"),
        "germanlegalmetres": ("German legal metre",
                              "German legal metre"),
        "germanlegalmeters": ("German legal metre",
                              "German legal metre"),
        "ussurveymilestatutemile":
            ("U.S. survey mile (statute mile)", "sm"),
        "ussurveymilesstatutemiles":
            ("U.S. survey mile (statute mile)", "sm"),
        "ussurveymile": ("U.S. survey mile (statute mile)",
                         "sm"),
        "ussurveymiles": ("U.S. survey mile (statute mile)",
                          "sm"),
        "surveymile": ("U.S. survey mile (statute mile)",
                       "sm"),
        "surveymiles": ("U.S. survey mile (statute mile)",
                        "sm"),
        "statutemile": ("U.S. survey mile (statute mile)",
                        "sm"),
        "statutemiles": ("U.S. survey mile (statute mile)",
                         "sm"),
        "sm": ("U.S. survey mile (statute mile)", "sm"),
    }

    def _unit_arg(v):
        """آرگومان واحد را به صورت فهمیدنی نسخهٔ پیشین بدل کن."""
        t = v if isinstance(v, str) else text_of(v)
        if t is None:
            return v
        hit = UNIT_SPECIAL.get(_norm(str(t).strip()))
        return hit[1] if hit else v

    def b_validate(it, a):
        if a and len(a) <= 4:
            t = a[0] if isinstance(a[0], str) \
                else text_of(a[0])
            if t is not None:
                hit = UNIT_SPECIAL.get(_norm(str(t).strip()))
                if hit:
                    return hit[0]
        return call_orig("validateLengthUnit", it, a)

    def b_unitsratio(it, a):
        return call_orig("unitsratio", it,
                         [_unit_arg(v) for v in a])

    def b_earth_radius(it, a):
        # arity صفر یعنی صورت برهنهٔ earthRadius نیز فراخوانی
        # است، چنان‌که سند می‌گوید؛ باقی‌مانده: nargin آن در
        # تراز صفر گزارش می‌شود.
        return call_orig("earthRadius", it,
                         [_unit_arg(v) for v in a])

    # ---------- D7: جدول اجرام distdim ----------
    BODY_RADIUS_KM = {
        "earth": 6371.0, "sun": 695700.0, "moon": 1737.4,
        "mercury": 2439.7, "venus": 6051.8, "mars": 3390.0,
        "jupiter": 69911.0, "saturn": 58232.0,
        "uranus": 25362.0, "neptune": 24622.0,
        "pluto": 1188.3,
    }
    DISTDIM_LENGTH_M = {
        "km": 1000.0, "kilometers": 1000.0,
        "kilometer": 1000.0, "kilometres": 1000.0,
        "kilometre": 1000.0,
        "m": 1.0, "meters": 1.0, "meter": 1.0,
        "metres": 1.0, "metre": 1.0,
        "nm": 1852.0, "nauticalmiles": 1852.0,
        "nauticalmile": 1852.0,
        "ft": 1200.0 / 3937.0, "feet": 1200.0 / 3937.0,
        "foot": 1200.0 / 3937.0,
        "mi": 1609.344, "sm": 1609.344, "miles": 1609.344,
        "mile": 1609.344, "statutemiles": 1609.344,
        "statutemile": 1609.344,
    }
    DISTDIM_ANGLE = ("degrees", "degree", "deg",
                     "radians", "radian", "rad")

    def b_distdim(it, a):
        if len(a) == 4:
            body = a[3] if isinstance(a[3], str) \
                else text_of(a[3])
            if body is not None:
                key = str(body).strip().lower()
                if key in BODY_RADIUS_KM:
                    units = []
                    for v in a[1:3]:
                        t = v if isinstance(v, str) \
                            else text_of(v)
                        units.append(
                            _norm(str(t).strip())
                            if t is not None else None)
                    src, dst = units
                    src_ang = src in DISTDIM_ANGLE
                    dst_ang = dst in DISTDIM_ANGLE
                    if src_ang != dst_ang:
                        length_unit = dst if src_ang else src
                        metres = DISTDIM_LENGTH_M.get(
                            length_unit)
                        if metres is not None:
                            radius = (BODY_RADIUS_KM[key]
                                      * 1000.0 / metres)
                            return call_orig(
                                "distdim", it,
                                [a[0], a[1], a[2],
                                 np.array([[radius]])])
        return call_orig("distdim", it, a)

    override("oblateSpheroid", b_oblate,
             "ویژگی‌ها به‌هم‌پیوسته‌اند: نشاندن SemimajorAxis "
             "شکل را نگه می‌دارد و SemiminorAxis را مقیاس "
             "می‌کند؛ نشاندن SemiminorAxis و "
             "InverseFlattening و Eccentricity بقیه را "
             "به‌روز می‌کند و پنج ویژگی دیگر فقط‌خواندنی‌اند.")
    for _name, _fn in (
            ("class", b_class), ("isa", b_isa),
            ("isobject", b_isobject),
            ("properties", b_properties),
            ("fieldnames", b_fieldnames),
            ("isprop", b_isprop), ("disp", b_disp),
            ("length", b_length), ("size", b_size),
            ("isempty", b_isempty), ("get", b_get),
            ("set", b_set)):
        override(_name, _fn,
                 "برای شیء oblateSpheroid پروتکل متلب را "
                 "دارد و برای دیگر ورودی‌ها به نسخهٔ پیشین "
                 "می‌سپارد.")
    override("validateLengthUnit", b_validate,
             "نام استاندارد مایل نقشه‌برداری صورت کامل "
             "'U.S. survey mile (statute mile)' است و "
             "جمع‌های Indian feet و Clarke's feet و "
             "German legal metres نیز پذیرفته می‌شود.")
    override("unitsratio", b_unitsratio,
             "صورت کامل نام مایل نقشه‌برداری و جمع‌های "
             "واحدهای خاص نیز پذیرفته می‌شود؛ مقدار متری "
             "واحدهای خاص همان مقدار EPSG گام ۵۹۰ است.")
    override("earthRadius", b_earth_radius,
             "صورت برهنهٔ earthRadius بی‌پرانتز نیز "
             "فراخوانی است.", arity=(0, 1))
    override("distdim", b_distdim,
             "هر یازده نام جرم مستند پذیرفته می‌شود و شعاع "
             "کرهٔ مرجع هر یک از جدول referenceSphere "
             "است؛ referenceEllipsoid('earth') نیز هست.")
    return S
