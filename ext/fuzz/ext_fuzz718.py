"""گام ۷۱۸ — ماندهٔ Antenna Toolbox (لاین ۲).

هستهٔ آنتن در گام ۵۱۴ ساخته شد (dipole و monopole و helix و
patchMicrostrip و مانند آن‌ها) و نقص‌هایش در گام ۵۱۷ رسیدگی
شد؛ نام Antenna در PHASES-fa.md فقط در همان دو گام و اشارهٔ
گام ۶۴۹ آمده است و ماندهٔ کاتالوگ بزرگ ماند. این فایل ۲۴ نام
مستند غایب را می‌سازد: چهار آرایه (rectangularArray و
circularArray و conformalArray و infiniteArray)، شش پچ
(patchMicrostripCircular و Elliptical و Triangular و
Insetfed و Enotch و Hnotch)، dipoleCycloid و دو مارپیچ
چندرشته‌ای و wireStack، monopoleRadial و invertedL و دو
صورت هم‌صفحه، سه بازتابنده و quadCustom و bicone و
monocone. غیبت هر ۲۴ پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد. قرارداد و پیش‌فرض هر نام از صفحه‌های رسمی
MathWorks خوانده شد؛ اشیا struct با فیلدهای مستندند و هیچ
نام موجودی override نمی‌شود. شاهد فازینگ بذردار در
test_fuzz718.py و گزارش fuzz718-fa.md است.
"""


def register(H):
    import copy

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "RF و آنتن"

    def err(msg):
        raise EvalError(msg)

    # ---------- helpers (pattern of ext_fuzz514) ----------
    def num_arr(v, name, what):
        if isinstance(v, np.ndarray) and v.dtype != object \
                and not np.iscomplexobj(v):
            a = np.asarray(v, dtype=float)
            if a.ndim <= 2 and a.size:
                return a
        err(f"{name}: {what} آرایهٔ عددی باشد")

    def scalar(v, name, what, positive=False, nonnegative=False,
               allow_inf=False):
        a = num_arr(v, name, what)
        if a.size != 1:
            err(f"{name}: {what} اسکالر باشد")
        x = float(a.ravel()[0])
        if not allow_inf and not np.isfinite(x):
            err(f"{name}: {what} متناهی باشد")
        if positive and not x > 0:
            err(f"{name}: {what} مثبت باشد، {x} آمد")
        if nonnegative and not x >= 0:
            err(f"{name}: {what} نامنفی باشد، {x} آمد")
        return np.array([[x]])

    def vec(v, name, what, n=None, positive=False):
        a = num_arr(v, name, what)
        if min(a.shape) != 1 or (n is not None and a.size != n):
            err(f"{name}: {what} بردار"
                + (f" {n} عضوی" if n else "") + " باشد")
        x = a.ravel().astype(float)
        if not np.all(np.isfinite(x)):
            err(f"{name}: {what} متناهی باشد")
        if positive and not np.all(x > 0):
            err(f"{name}: {what} مثبت باشد")
        return x.reshape(1, -1)

    def text_enum(v, name, what, allowed, lower=False):
        t = text_of(v)
        if t is None or t.strip().upper() not in allowed:
            err(f"{name}: {what} یکی از {sorted(allowed)} باشد")
        return t.strip().lower() if lower \
            else t.strip().upper()

    def pass_through(v, name, what):
        # Element/Exciter/Conductor/Substrate/Load: documented
        # object, name, cell, or [] (reflector without exciter);
        # stored as given.
        t = text_of(v)
        if t is not None:
            return t
        if isinstance(v, (StructArray, CellArray)):
            return copy.deepcopy(v)
        if isinstance(v, np.ndarray) and v.size == 0:
            return np.zeros((0, 0))
        err(f"{name}: {what} نام یا شیء مستند باشد")

    def cell_pass(v, name, what):
        if isinstance(v, CellArray):
            return copy.deepcopy(v)
        err(f"{name}: {what} سلولِ اشیای مستند باشد")

    def tilt(v, name):
        a = num_arr(v, name, "Tilt")
        if min(a.shape) != 1 or not np.all(np.isfinite(a)):
            err(f"{name}: Tilt اسکالر یا بردار متناهی باشد")
        return a.astype(float).reshape(1, -1) \
            if a.size > 1 else np.array([[float(a.ravel()[0])]])

    def tilt_axis(v, name):
        t = text_of(v)
        if t is not None:
            if t.strip().lower() not in ("x", "y", "z"):
                err(f"{name}: TiltAxis 'x' یا 'y' یا 'z' باشد")
            return t.strip()
        a = num_arr(v, name, "TiltAxis")
        if a.shape not in ((1, 3), (2, 3)) \
                or not np.all(np.isfinite(a)):
            err(f"{name}: TiltAxis بردار سه‌عضوی یا ماتریس"
                " 2x3 باشد")
        return a.astype(float)

    def lumped_default():
        return StructArray(
            ["Impedance", "Frequency", "Location"],
            [[{"Impedance": np.zeros((0, 0)),
               "Frequency": np.zeros((0, 0)),
               "Location": np.array([[0.0, 0.0, 0.0]])}]])

    def dipole_default():
        # documented dipole defaults (step 514 spec)
        return StructArray(
            ["Length", "Width", "FeedOffset", "Conductor",
             "Tilt", "TiltAxis", "Load"],
            [[{"Length": np.array([[2.0]]),
               "Width": np.array([[0.1]]),
               "FeedOffset": np.array([[0.0]]),
               "Conductor": "PEC",
               "Tilt": np.array([[0.0]]),
               "TiltAxis": np.array([[1.0, 0.0, 0.0]]),
               "Load": lumped_default()}]])

    def bowtie_default():
        # FlareAngle default 90 is documented; the default
        # Length was not verified, so it is absent (D7).
        return StructArray(
            ["FlareAngle", "Conductor", "Tilt", "TiltAxis",
             "Load"],
            [[{"FlareAngle": np.array([[90.0]]),
               "Conductor": "PEC",
               "Tilt": np.array([[0.0]]),
               "TiltAxis": np.array([[1.0, 0.0, 0.0]]),
               "Load": lumped_default()}]])

    # kind -> validator(name, value, field) -> stored value
    def make_validator(kind):
        if kind == "pos":
            return lambda n, v, w: scalar(v, n, w, positive=True)
        if kind == "pos_inf":
            return lambda n, v, w: scalar(
                v, n, w, positive=True, allow_inf=True)
        if kind == "nonneg":
            return lambda n, v, w: scalar(
                v, n, w, nonnegative=True)
        if kind == "nonneg_inf":
            return lambda n, v, w: scalar(
                v, n, w, nonnegative=True, allow_inf=True)
        if kind == "scalar":
            return lambda n, v, w: scalar(v, n, w)
        if kind == "vec2":
            return lambda n, v, w: vec(v, n, w, n=2)
        if kind == "vec3":
            return lambda n, v, w: vec(v, n, w, n=3)
        if kind == "vec3_pos":
            return lambda n, v, w: vec(v, n, w, n=3,
                                       positive=True)
        if kind == "vec_any":
            return lambda n, v, w: vec(v, n, w)
        if kind == "int_pos":
            def f(n, v, w):
                a = scalar(v, n, w, positive=True)
                if a[0, 0] != int(a[0, 0]):
                    err(f"{n}: {w} عدد صحیح مثبت باشد")
                return a
            return f
        if kind == "arms":
            def f(n, v, w):
                a = scalar(v, n, w, positive=True)
                if a[0, 0] not in (2.0, 4.0):
                    err(f"{n}: {w} فقط ۲ یا ۴ باشد (مستند)")
                return a
            return f
        if kind == "flag":
            def f(n, v, w):
                a = scalar(v, n, w)
                if a[0, 0] not in (0.0, 1.0):
                    err(f"{n}: {w} صفر یا یک باشد")
                return a
            return f
        if kind == "size2":
            def f(n, v, w):
                a = vec(v, n, w, n=2, positive=True)
                if np.any(a != np.round(a)):
                    err(f"{n}: {w} دو عدد صحیح مثبت باشد")
                return a
            return f
        if kind == "mat":
            def f(n, v, w):
                a = num_arr(v, n, w)
                if not np.all(np.isfinite(a)):
                    err(f"{n}: {w} متناهی باشد")
                return a.astype(float)
            return f
        if kind == "mat3":
            def f(n, v, w):
                a = num_arr(v, n, w)
                if a.shape[1] != 3 \
                        or not np.all(np.isfinite(a)):
                    err(f"{n}: {w} ماتریس N در 3 متناهی باشد")
                return a.astype(float)
            return f
        if kind == "scalvec2":
            def f(n, v, w):
                a = num_arr(v, n, w)
                if a.size == 1:
                    return scalar(v, n, w, positive=True)
                return vec(v, n, w, n=2, positive=True)
            return f
        if kind == "side":
            def f(n, v, w):
                a = num_arr(v, n, w)
                if a.size == 1:
                    return scalar(v, n, w, positive=True)
                return vec(v, n, w, positive=True) \
                    if a.size in (2, 3) else err(
                        f"{n}: {w} اسکالر یا بردار ۲ یا ۳ عضوی"
                        " مثبت باشد")
            return f
        if kind == "spacing_vec":
            def f(n, v, w):
                a = num_arr(v, n, w)
                if a.size == 1:
                    return scalar(v, n, w, positive=True)
                return vec(v, n, w, positive=True)
            return f
        if kind == "winding":
            return lambda n, v, w: text_enum(
                v, n, w, {"CW", "CCW"})
        if kind == "reference":
            return lambda n, v, w: text_enum(
                v, n, w, {"FEED", "ORIGIN"}, lower=True)
        if kind == "text":
            def f(n, v, w):
                t = text_of(v)
                if t is None or not t.strip():
                    err(f"{n}: {w} رشته باشد")
                return t
            return f
        if kind == "tilt":
            return lambda n, v, w: tilt(v, n)
        if kind == "tilt_axis":
            return lambda n, v, w: tilt_axis(v, n)
        if kind == "pass":
            return lambda n, v, w: pass_through(v, n, w)
        if kind == "cellpass":
            return lambda n, v, w: cell_pass(v, n, w)
        raise AssertionError(kind)

    FULL = [("Conductor", "PEC", "pass"),
            ("Tilt", np.array([[0.0]]), "tilt"),
            ("TiltAxis", np.array([[1.0, 0.0, 0.0]]),
             "tilt_axis"),
            ("Load", None, "pass")]  # Load default: lumped
    TILT = FULL[1:3]

    # defaults from official MathWorks reference pages;
    # "@dipole"/"@conformal"/"@reflector"/"@directors"/
    # "@reflectorcell" are documented object defaults.
    SPECS = {
        "rectangularArray": ([
            ("Element", "@dipole", "pass"),
            ("Size", [2.0, 2.0], "size2"),
            ("RowSpacing", 2.0, "pos"),
            ("ColumnSpacing", 2.0, "pos"),
            ("Lattice", "Rectangular", "text"),
            ("AmplitudeTaper", 1.0, "mat"),
            ("PhaseShift", 0.0, "mat")], TILT),
        "circularArray": ([
            ("Element", "@dipole", "pass"),
            ("NumElements", 6.0, "int_pos"),
            ("Radius", 1.0, "pos"),
            ("AngleOffset", 0.0, "scalar"),
            ("AmplitudeTaper", 1.0, "mat"),
            ("PhaseShift", 0.0, "mat")], TILT),
        "conformalArray": ([
            ("Element", "@conformal", "pass"),
            ("ElementPosition",
             [[0.0, 0.0, 0.0], [0.0, 0.0, 0.15]], "mat3"),
            ("Reference", "feed", "reference"),
            ("AmplitudeTaper", 1.0, "mat"),
            ("PhaseShift", 0.0, "mat")], TILT),
        "infiniteArray": ([
            ("Element", "@reflector", "pass"),
            ("ScanAzimuth", 0.0, "scalar"),
            ("ScanElevation", 90.0, "scalar"),
            ("RemoveGround", 0.0, "flag")], TILT),
        "patchMicrostripCircular": ([
            ("Radius", 0.0798, "pos"),
            ("Height", 0.006, "pos"),
            ("Substrate", "Air", "pass"),
            ("GroundPlaneLength", 0.3, "pos_inf"),
            ("GroundPlaneWidth", 0.3, "pos_inf"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [-0.0525, 0.0], "vec2")], FULL),
        "patchMicrostripElliptical": ([
            ("MajorAxis", 0.03, "pos"),
            ("MinorAxis", 0.02, "pos"),
            ("Height", 0.0016, "pos"),
            ("Substrate", "Air", "pass"),
            ("GroundPlaneLength", 0.045, "pos_inf"),
            ("GroundPlaneWidth", 0.045, "pos_inf"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [0.0047, 0.0045], "vec2")], FULL),
        "patchMicrostripTriangular": ([
            ("Side", 0.0102, "side"),
            ("Height", 0.0016, "pos"),
            ("Substrate", "Air", "pass"),
            ("GroundPlaneLength", 0.012, "pos_inf"),
            ("GroundPlaneWidth", 0.012, "pos_inf"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [0.0, 5.4173e-04], "vec2"),
            ("FeedDiameter", 2.5e-04, "pos")], FULL),
        "patchMicrostripInsetfed": ([
            ("Length", 0.03, "pos"),
            ("Width", 0.029, "pos"),
            ("Height", 0.0013, "pos"),
            ("Substrate", "Air", "pass"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [-0.03, 0.0], "vec2"),
            ("StripLineWidth", 1e-03, "pos"),
            ("NotchLength", 0.008, "pos"),
            ("NotchWidth", 0.003, "pos"),
            ("GroundPlaneLength", 0.06, "pos_inf"),
            ("GroundPlaneWidth", 0.06, "pos_inf")], FULL),
        "patchMicrostripEnotch": ([
            ("Length", 0.0172, "pos"),
            ("Width", 0.02, "pos"),
            ("Height", 0.0032, "pos"),
            ("Substrate", "Air", "pass"),
            ("NotchLength", 0.01, "pos"),
            ("NotchWidth", 1e-03, "pos"),
            ("CenterArmNotchLength", 0.0028, "pos"),
            ("CenterArmNotchWidth", 0.0062, "pos"),
            ("GroundPlaneLength", 0.025, "pos_inf"),
            ("GroundPlaneWidth", 0.03, "pos_inf"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [-0.0034, 0.0], "vec2"),
            ("FeedDiameter", 0.0013, "pos")], FULL),
        "patchMicrostripHnotch": ([
            ("Length", 0.029, "pos"),
            ("Width", 0.03, "pos"),
            ("NotchLength", 0.0065, "pos"),
            ("NotchWidth", 0.0076, "pos"),
            ("Height", 0.0016, "pos"),
            ("Substrate", "Air", "pass"),
            ("GroundPlaneLength", 0.0435, "pos_inf"),
            ("GroundPlaneWidth", 0.045, "pos_inf"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [-0.0025, -0.005], "vec2"),
            ("FeedDiameter", 1e-03, "pos")], FULL),
        "dipoleCycloid": ([
            ("Length", 1.22, "pos"),
            ("Width", 0.0508, "pos"),
            ("LoopRadius", 0.31, "pos"),
            ("Gap", 0.04, "pos")], FULL),
        "dipoleHelixMultifilar": ([
            ("NumArms", 4.0, "arms"),
            ("Radius", 0.022, "pos"),
            ("Width", 1e-03, "pos"),
            ("Turns", 3.0, "pos"),
            ("Spacing", 0.035, "pos"),
            ("ShortEnds", 1.0, "flag"),
            ("WindingDirection", "CCW", "winding")], FULL),
        "helixMultifilar": ([
            ("NumArms", 4.0, "arms"),
            ("Radius", 0.022, "scalvec2"),
            ("Width", 1e-03, "pos"),
            ("Turns", 3.0, "pos"),
            ("Spacing", 0.035, "pos"),
            ("ShortEnds", 0.0, "flag"),
            ("WindingDirection", "CCW", "winding"),
            ("FeedStubHeight", 1e-03, "nonneg"),
            ("GroundPlaneRadius", 0.075, "pos"),
            ("Substrate", "Air", "pass")], FULL),
        "wireStack": ([
            ("Name", "Dipole", "text"),
            ("FeedLocation", [[0.0, 0.0, 0.0]], "mat3"),
            ("FeedVoltage", 1.0, "vec_any"),
            ("FeedPhase", 0.0, "vec_any")], TILT),
        "monopoleRadial": ([
            ("Height", 1.0, "pos"),
            ("Width", 0.1, "pos"),
            ("NumRadials", 12.0, "int_pos"),
            ("RadialWidth", 0.02, "pos"),
            ("RadialLength", 2.85, "pos"),
            ("RadialTilt", 0.0, "scalar")], FULL),
        "invertedL": ([
            ("Height", 0.014, "pos"),
            ("Width", 0.002, "pos"),
            ("Length", 0.031, "pos"),
            ("GroundPlaneLength", 0.1, "pos"),
            ("GroundPlaneWidth", 0.1, "pos"),
            ("FeedOffset", [0.0, 0.0], "vec2")], FULL),
        "invertedLcoplanar": ([
            ("RadiatorArmWidth", 0.002, "pos"),
            ("FeederArmWidth", 0.002, "pos"),
            ("Length", 0.035, "pos"),
            ("Height", 0.01, "pos"),
            ("GroundPlaneLength", 0.08, "pos"),
            ("GroundPlaneWidth", 0.07, "pos"),
            ("FeedOffset", 0.0, "scalar")], FULL),
        "invertedFcoplanar": ([
            ("RadiatorArmWidth", 0.004, "pos"),
            ("FeederArmWidth", 1e-03, "pos"),
            ("ShortingArmWidth", 0.004, "pos"),
            ("Height", 0.01, "pos"),
            ("LengthToOpenEnd", 0.035, "pos"),
            ("LengthToShortEnd", 0.01, "pos"),
            ("GroundPlaneLength", 0.08, "pos"),
            ("GroundPlaneWidth", 0.07, "pos"),
            ("FeedOffset", 0.0, "scalar")], FULL),
        "reflector": ([
            ("Exciter", "@dipole", "pass"),
            ("Substrate", "Air", "pass"),
            ("GroundPlaneLength", 0.2, "nonneg_inf"),
            ("GroundPlaneWidth", 0.2, "nonneg_inf"),
            ("Spacing", 0.075, "nonneg"),
            ("EnableProbeFeed", 0.0, "flag")], FULL),
        "reflectorCorner": ([
            ("Exciter", "@dipole", "pass"),
            ("GroundPlaneLength", 0.2, "pos"),
            ("GroundPlaneWidth", 0.4, "pos"),
            ("CornerAngle", 90.0, "scalar"),
            ("Spacing", 0.075, "nonneg")], FULL),
        "reflectorCylindrical": ([
            ("Exciter", "@dipole", "pass"),
            ("GroundPlaneLength", 0.2, "pos"),
            ("GroundPlaneWidth", 0.2, "pos"),
            ("Spacing", 0.075, "nonneg"),
            ("Depth", 0.075, "pos"),
            ("EnableProbeFeed", 0.0, "flag")], FULL),
        "quadCustom": ([
            ("Exciter", "@dipole", "pass"),
            ("Director", "@directors", "cellpass"),
            ("DirectorSpacing", 0.0423, "spacing_vec"),
            ("Reflector", "@reflectorcell", "cellpass"),
            ("ReflectorSpacing", 0.0308, "spacing_vec"),
            ("BoomLength", 0.18, "pos"),
            ("BoomWidth", 0.002, "pos"),
            ("BoomOffset", [0.0, 0.005, 0.045], "vec3")],
            FULL),
        "bicone": ([
            ("ConeHeight", 0.0215, "scalvec2"),
            ("NarrowRadius", 0.0013, "scalvec2"),
            ("BroadRadius", 0.0385, "scalvec2"),
            ("FeedHeight", 5e-04, "pos"),
            ("FeedWidth", 1e-03, "pos")], FULL),
        "monocone": ([
            ("Radii", [5e-04, 0.011, 0.011], "vec3_pos"),
            ("GroundPlaneRadius", 0.0325, "pos_inf"),
            ("ConeHeight", 0.0115, "pos"),
            ("Height", 0.025, "pos"),
            ("FeedHeight", 5e-04, "pos"),
            ("FeedWidth", 5e-04, "pos")], FULL),
    }

    def default_value(default):
        if default is None:
            return lumped_default()
        if isinstance(default, str):
            if default == "@dipole":
                return dipole_default()
            if default == "@conformal":
                return CellArray([[dipole_default(),
                                   bowtie_default()]])
            if default == "@reflector":
                return build("reflector", [])
            if default == "@directors":
                return CellArray([[dipole_default()
                                   for _ in range(3)]])
            if default == "@reflectorcell":
                return CellArray([[dipole_default()]])
            return default
        if isinstance(default, list):
            if default and isinstance(default[0], list):
                return np.array(default, dtype=float)
            return np.array([default], dtype=float)
        if isinstance(default, np.ndarray):
            return default.copy()
        return np.array([[float(default)]])

    def check_constraints(name, d):
        def val(f):
            return float(np.asarray(d[f], dtype=float)
                         .ravel()[0])
        if name in ("monopoleRadial", "invertedL"):
            h, w = val("Height"), val("Width")
            if not h / 1001 < w < h / 4:
                err(f"{name}: Width باید میان Height/1001 و"
                    " Height/4 باشد (مستند)")
        elif name == "reflectorCylindrical":
            if val("Depth") > val("GroundPlaneLength") / 2:
                err("reflectorCylindrical: Depth باید حداکثر"
                    " نصف GroundPlaneLength باشد (مستند)")

    def build(name, a):
        own, common = SPECS[name]
        spec = own + common
        fields = [f for f, _, _ in spec]
        kinds = {f: k for f, _, k in spec}
        if len(a) % 2:
            err(f"{name}: آرگومان‌ها جفت نام-مقدار باشند")
        d = {f: default_value(default)
             for f, default, _ in spec}
        for i in range(0, len(a), 2):
            key = text_of(a[i])
            if key is None:
                err(f"{name}: نام ویژگی رشته باشد")
            match = next((f for f in fields
                          if f.lower() == key.strip().lower()),
                         None)
            if match is None:
                err(f"{name}: ویژگی '{key}' مستند نیست؛"
                    f" ویژگی‌ها: {', '.join(fields)}")
            d[match] = make_validator(kinds[match])(
                name, a[i + 1], match)
        check_constraints(name, d)
        return StructArray(fields, [[d]])

    def constructor(name):
        def fn(it, a):
            if name == "wireStack" and len(a) == 1 \
                    and isinstance(a[0], StructArray):
                # documented wireStack(libant) conversion is
                # not built (D3); never fake it.
                err("wireStack: تبدیل عنصر کتابخانه‌ای"
                    " پشتیبانی نمی‌شود")
            return build(name, a)
        return fn

    HELP = {
        "rectangularArray": (
            "a = rectangularArray('Size',[r c],'RowSpacing',x)\n"
            "آرایهٔ مستطیلی؛ پیش‌فرض Size=[2 2] و فاصله‌ها 2 و"
            " Lattice='Rectangular' و Element دوقطبی.\n"
            "مثال: a = rectangularArray('Size',[3 3]);"
            " s = a.Size"),
        "circularArray": (
            "a = circularArray('NumElements',n,'Radius',r)\n"
            "آرایهٔ دایره‌ای؛ پیش‌فرض NumElements=6 و Radius=1"
            " و Element دوقطبی.\n"
            "مثال: a = circularArray('NumElements',8);"
            " s = a.NumElements"),
        "conformalArray": (
            "a = conformalArray('ElementPosition',P)\n"
            "آرایهٔ هم‌شکل؛ پیش‌فرض دو عنصر در [0 0 0] و"
            " [0 0 0.15] و Reference='feed'.\n"
            "مثال: a = conformalArray();"
            " s = a.ElementPosition"),
        "infiniteArray": (
            "a = infiniteArray('ScanAzimuth',az,"
            "'ScanElevation',el)\n"
            "آرایهٔ بی‌نهایت؛ پیش‌فرض ScanAzimuth=0 و"
            " ScanElevation=90 و Element بازتابنده.\n"
            "مثال: a = infiniteArray('ScanAzimuth',30);"
            " s = a.ScanAzimuth"),
        "patchMicrostripCircular": (
            "a = patchMicrostripCircular('Radius',r)\n"
            "پچ دایره‌ای؛ پیش‌فرض Radius=0.0798 و Height=0.006"
            " و صفحهٔ 0.3x0.3.\n"
            "مثال: a = patchMicrostripCircular('Radius',0.05);"
            " s = a.Radius"),
        "patchMicrostripElliptical": (
            "a = patchMicrostripElliptical('MajorAxis',x)\n"
            "پچ بیضوی؛ پیش‌فرض MajorAxis=0.03 و MinorAxis=0.02"
            " و Height=0.0016.\n"
            "مثال: a = patchMicrostripElliptical("
            "'MajorAxis',0.04); s = a.MajorAxis"),
        "patchMicrostripTriangular": (
            "a = patchMicrostripTriangular('Side',x)\n"
            "پچ مثلثی؛ پیش‌فرض Side=0.0102 و Height=0.0016 و"
            " FeedDiameter=2.5e-04.\n"
            "مثال: a = patchMicrostripTriangular('Side',0.02);"
            " s = a.Side"),
        "patchMicrostripInsetfed": (
            "a = patchMicrostripInsetfed('Length',L,'Width',W)\n"
            "پچ با تغذیهٔ درون‌برش؛ پیش‌فرض Length=0.03 و"
            " Width=0.029 و Height=0.0013.\n"
            "مثال: a = patchMicrostripInsetfed('Length',0.04);"
            " s = a.Length"),
        "patchMicrostripEnotch": (
            "a = patchMicrostripEnotch('Length',L,'Width',W)\n"
            "پچ برش E؛ پیش‌فرض Length=0.0172 و Width=0.02 و"
            " Height=0.0032.\n"
            "مثال: a = patchMicrostripEnotch('Length',0.02);"
            " s = a.Length"),
        "patchMicrostripHnotch": (
            "a = patchMicrostripHnotch('Length',L,'Width',W)\n"
            "پچ برش H؛ پیش‌فرض Length=0.029 و Width=0.03 و"
            " Height=0.0016.\n"
            "مثال: a = patchMicrostripHnotch('Length',0.03);"
            " s = a.Length"),
        "dipoleCycloid": (
            "a = dipoleCycloid('Length',L,'LoopRadius',r)\n"
            "دوقطبی سیکلوئیدی؛ پیش‌فرض Length=1.22 و"
            " Width=0.0508 و LoopRadius=0.31 و Gap=0.04.\n"
            "مثال: a = dipoleCycloid('Length',1.5);"
            " s = a.Length"),
        "dipoleHelixMultifilar": (
            "a = dipoleHelixMultifilar('NumArms',n)\n"
            "دوقطبی مارپیچ چندرشته‌ای؛ NumArms فقط ۲ یا ۴؛"
            " پیش‌فرض Radius=0.022 و Turns=3 و ShortEnds=1.\n"
            "مثال: a = dipoleHelixMultifilar('NumArms',2);"
            " s = a.NumArms"),
        "helixMultifilar": (
            "a = helixMultifilar('NumArms',n,'Radius',r)\n"
            "مارپیچ چندرشته‌ای؛ NumArms فقط ۲ یا ۴؛ پیش‌فرض"
            " Radius=0.022 و Turns=3 و ShortEnds=0.\n"
            "مثال: a = helixMultifilar('NumArms',2);"
            " s = a.NumArms"),
        "wireStack": (
            "a = wireStack('FeedLocation',P,'FeedVoltage',v)\n"
            "آنتن سیمی تک/چندتغذیه؛ پیش‌فرض Name='Dipole' و"
            " FeedLocation=[0 0 0] و FeedVoltage=1.\n"
            "مثال: a = wireStack('FeedVoltage',2);"
            " s = a.FeedVoltage"),
        "monopoleRadial": (
            "a = monopoleRadial('Height',H,'NumRadials',n)\n"
            "تک‌قطبی با شعاعی‌ها؛ پیش‌فرض Height=1 و Width=0.1"
            " و NumRadials=12 و RadialLength=2.85.\n"
            "مثال: a = monopoleRadial('NumRadials',8);"
            " s = a.NumRadials"),
        "invertedL": (
            "a = invertedL('Height',H,'Length',L)\n"
            "آنتن L معکوس؛ پیش‌فرض Height=0.014 و Width=0.002"
            " و Length=0.031 و صفحهٔ 0.1x0.1.\n"
            "مثال: a = invertedL('Length',0.04); s = a.Length"),
        "invertedLcoplanar": (
            "a = invertedLcoplanar('Length',L,'Height',H)\n"
            "L معکوس هم‌صفحه؛ پیش‌فرض Length=0.035 و"
            " Height=0.01 و FeedOffset=0.\n"
            "مثال: a = invertedLcoplanar('Length',0.05);"
            " s = a.Length"),
        "invertedFcoplanar": (
            "a = invertedFcoplanar('LengthToOpenEnd',L)\n"
            "F معکوس هم‌صفحه؛ پیش‌فرض LengthToOpenEnd=0.035 و"
            " LengthToShortEnd=0.01 و Height=0.01.\n"
            "مثال: a = invertedFcoplanar("
            "'LengthToOpenEnd',0.04); s = a.LengthToOpenEnd"),
        "reflector": (
            "a = reflector('Exciter',e,'Spacing',x)\n"
            "آنتن با بازتابندهٔ تخت؛ پیش‌فرض صفحهٔ 0.2x0.2 و"
            " Spacing=0.075 و Exciter دوقطبی؛ Inf و صفر مجاز.\n"
            "مثال: a = reflector('Spacing',0.1); s = a.Spacing"),
        "reflectorCorner": (
            "a = reflectorCorner('CornerAngle',ang)\n"
            "بازتابندهٔ گوشه‌ای؛ پیش‌فرض صفحهٔ 0.2x0.4 و"
            " CornerAngle=90 و Spacing=0.075.\n"
            "مثال: a = reflectorCorner('CornerAngle',60);"
            " s = a.CornerAngle"),
        "reflectorCylindrical": (
            "a = reflectorCylindrical('Depth',d)\n"
            "بازتابندهٔ استوانه‌ای؛ پیش‌فرض صفحهٔ 0.2x0.2 و"
            " Spacing=0.075 و Depth=0.075 و Depth حداکثر نصف"
            " طول صفحه.\n"
            "مثال: a = reflectorCylindrical('Depth',0.05);"
            " s = a.Depth"),
        "quadCustom": (
            "a = quadCustom('BoomLength',L)\n"
            "آرایهٔ یاگی سفارشی؛ پیش‌فرض سه مدیر و یک بازتابنده"
            " و DirectorSpacing=0.0423 و BoomLength=0.18.\n"
            "مثال: a = quadCustom('BoomLength',0.25);"
            " s = a.BoomLength"),
        "bicone": (
            "a = bicone('ConeHeight',h,'BroadRadius',r)\n"
            "آنتن دومخروطی؛ پیش‌فرض ConeHeight=0.0215 و"
            " NarrowRadius=0.0013 و BroadRadius=0.0385.\n"
            "مثال: a = bicone('ConeHeight',0.03);"
            " s = a.ConeHeight"),
        "monocone": (
            "a = monocone('Height',H,'ConeHeight',h)\n"
            "آنتن تک‌مخروطی؛ پیش‌فرض Radii=[5e-04 0.011 0.011]"
            " و Height=0.025 و ConeHeight=0.0115.\n"
            "مثال: a = monocone('Height',0.03); s = a.Height"),
    }

    S = {}
    for nm, help_text in HELP.items():
        S[nm] = (constructor(nm), help_text, (24, 1), cat)
    return S
