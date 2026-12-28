"""گام ۵۱۴ — هستهٔ Antenna Toolbox (لاین ۲).

خانواده پیش از این فاز نشده بود: در fuzz494-fa.md فقط به‌عنوان
نامزد غایب نام برده شد و در PHASES-fa.md و fuzz*.md و compat*.md
اثر دیگری از dipole و helix و monopole نیست. یازده نام مستند
غایب ساخته شد: سازنده‌های dipole و monopole و
monopoleCylindrical و dipoleMeander و helix و
spiralArchimedean و patchMicrostrip و lumpedElement، و سه تابع
تحلیلی cylinder2strip (w=4r) و strip2cylinder (r=w/4) و
helixpitch2spacing (s=2*pi*r*tand(a)). قرارداد و پیش‌فرض هر نام
از صفحه‌های رسمی MathWorks خوانده شد؛ شاهد فازینگ بذردار در
test_fuzz514.py و گزارش fuzz514-fa.md است. اشیا struct با
فیلدهای مستندند و هیچ نام موجودی override نمی‌شود.
"""


def register(H):
    import copy

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "RF و آنتن"

    def err(msg):
        raise EvalError(msg)

    # ---------- helpers ----------
    def num_arr(v, name, what, complex_ok=False):
        if isinstance(v, np.ndarray) and v.dtype != object \
                and (complex_ok or not np.iscomplexobj(v)):
            a = np.asarray(v, dtype=complex if complex_ok
                           else float)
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

    def text_enum(v, name, what, allowed):
        t = text_of(v)
        if t is None or t.strip().upper() not in allowed:
            err(f"{name}: {what} یکی از {sorted(allowed)} باشد")
        return t.strip().upper()

    def pass_through(v, name, what):
        # Conductor/Substrate/Load: documented object or name;
        # stored as given (metal/dielectric are D4, not built).
        t = text_of(v)
        if t is not None:
            return t
        if isinstance(v, StructArray):
            return copy.deepcopy(v)
        err(f"{name}: {what} نام یا شیء مستند باشد")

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

    # kind -> validator(name, value) -> stored value
    def make_validator(kind):
        if kind == "pos":
            return lambda n, v, w: scalar(v, n, w, positive=True)
        if kind == "pos_inf":
            return lambda n, v, w: scalar(
                v, n, w, positive=True, allow_inf=True)
        if kind == "nonneg":
            return lambda n, v, w: scalar(
                v, n, w, nonnegative=True)
        if kind == "scalar":
            return lambda n, v, w: scalar(v, n, w)
        if kind == "vec2":
            return lambda n, v, w: vec(v, n, w, n=2)
        if kind == "vec_pos":
            return lambda n, v, w: vec(v, n, w, positive=True)
        if kind == "int_pos":
            def f(n, v, w):
                a = scalar(v, n, w, positive=True)
                if a[0, 0] != int(a[0, 0]):
                    err(f"{n}: {w} عدد صحیح مثبت باشد")
                return a
            return f
        if kind == "flag":
            def f(n, v, w):
                a = scalar(v, n, w)
                if a[0, 0] not in (0.0, 1.0):
                    err(f"{n}: {w} صفر یا یک باشد")
                return a
            return f
        if kind == "winding":
            return lambda n, v, w: text_enum(
                v, n, w, {"CW", "CCW"})
        if kind == "tilt":
            return lambda n, v, w: tilt(v, n)
        if kind == "tilt_axis":
            return lambda n, v, w: tilt_axis(v, n)
        if kind == "pass":
            return lambda n, v, w: pass_through(v, n, w)
        if kind == "radius_helix":
            def f(n, v, w):
                a = num_arr(v, n, w)
                if a.size == 1:
                    return scalar(v, n, w, positive=True)
                return vec(v, n, w, n=2, positive=True)
            return f
        raise AssertionError(kind)

    COMMON = [("Conductor", "PEC", "pass"),
              ("Tilt", np.array([[0.0]]), "tilt"),
              ("TiltAxis", np.array([[1.0, 0.0, 0.0]]),
               "tilt_axis"),
              ("Load", None, "pass")]  # Load default: lumped

    SPECS = {
        "dipole": [
            ("Length", 2.0, "pos"), ("Width", 0.1, "pos"),
            ("FeedOffset", 0.0, "scalar")],
        "monopole": [
            ("Height", 1.0, "pos"), ("Width", 0.01, "pos"),
            ("GroundPlaneLength", 2.0, "pos_inf"),
            ("GroundPlaneWidth", 2.0, "pos_inf"),
            ("FeedOffset", [0.0, 0.0], "vec2")],
        "monopoleCylindrical": [
            ("Height", 1.0, "pos"), ("Radius", 0.04, "pos"),
            ("GroundPlaneLength", 2.0, "pos"),
            ("GroundPlaneWidth", 2.0, "pos"),
            ("FeedOffset", [0.0, 0.0], "vec2"),
            ("ClosedEnd", 0.0, "flag")],
        "dipoleMeander": [
            ("Width", 0.004, "pos"),
            ("ArmLength", [0.088, 0.071, 0.073, 0.065],
             "vec_pos"),
            ("NotchLength", 0.0238, "pos"),
            ("NotchWidth", 0.017, "pos")],
        "helix": [
            ("Radius", 0.022, "radius_helix"),
            ("Width", 0.001, "pos"), ("Turns", 3.0, "pos"),
            ("Spacing", 0.035, "pos"),
            ("WindingDirection", "CCW", "winding"),
            ("FeedStubHeight", 0.001, "nonneg"),
            ("GroundPlaneRadius", 0.075, "pos")],
        "spiralArchimedean": [
            ("NumArms", 2.0, "int_pos"),
            ("Turns", 1.5, "pos"),
            ("InnerRadius", 0.0005, "pos"),
            ("OuterRadius", 0.0398, "pos"),
            ("WindingDirection", "CCW", "winding")],
        "patchMicrostrip": [
            ("Length", 0.075, "pos"), ("Width", 0.0375, "pos"),
            ("Height", 0.006, "pos"),
            ("Substrate", "Air", "pass"),
            ("GroundPlaneLength", 0.15, "pos_inf"),
            ("GroundPlaneWidth", 0.075, "pos_inf"),
            ("PatchCenterOffset", [0.0, 0.0], "vec2"),
            ("FeedOffset", [-0.0187, 0.0], "vec2")],
    }
    # documented field order: own fields, then Conductor, Tilt,
    # TiltAxis, Load (patchMicrostrip keeps that order too).
    for _k in SPECS:
        SPECS[_k] = SPECS[_k] + COMMON

    def check_constraints(name, d):
        def val(f):
            return float(np.asarray(d[f], dtype=float)
                         .ravel()[0])
        if name == "monopole":
            h, w = val("Height"), val("Width")
            if not h / 1001 < w < h / 4:
                err("monopole: Width باید میان Height/1001 و"
                    " Height/4 باشد (مستند)")
        elif name == "helix":
            r = float(np.min(np.asarray(d["Radius"],
                                         dtype=float)))
            w = val("Width")
            if not r / 250 < w < r / 5:
                err("helix: Width باید میان Radius/250 و"
                    " Radius/5 باشد (مستند)")
        elif name == "spiralArchimedean":
            if not val("InnerRadius") < val("OuterRadius"):
                err("spiralArchimedean: InnerRadius باید از"
                    " OuterRadius کوچک‌تر باشد")

    def constructor(name):
        spec = SPECS[name]
        fields = [f for f, _, _ in spec]
        kinds = {f: k for f, _, k in spec}

        def fn(it, a):
            if len(a) % 2:
                err(f"{name}: آرگومان‌ها جفت نام-مقدار باشند")
            d = {}
            for f, default, kind in spec:
                if f == "Load":
                    d[f] = lumped_default()
                elif isinstance(default, str):
                    d[f] = default
                elif isinstance(default, list):
                    d[f] = np.array([default], dtype=float)
                elif isinstance(default, np.ndarray):
                    d[f] = default.copy()
                else:
                    d[f] = np.array([[float(default)]])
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
        return fn

    # ---------- lumpedElement ----------
    def lumped_element(it, a):
        name = "lumpedElement"
        if len(a) % 2:
            err(f"{name}: آرگومان‌ها جفت نام-مقدار باشند")
        d = {"Impedance": np.zeros((0, 0)),
             "Frequency": np.zeros((0, 0)),
             "Location": np.array([[0.0, 0.0, 0.0]])}
        for i in range(0, len(a), 2):
            key = text_of(a[i])
            if key is None:
                err(f"{name}: نام ویژگی رشته باشد")
            k = key.strip().lower()
            v = a[i + 1]
            if k == "impedance":
                arr = num_arr(v, name, "Impedance",
                              complex_ok=True)
                if min(arr.shape) != 1:
                    err(f"{name}: Impedance بردار باشد")
                d["Impedance"] = arr.reshape(1, -1)
            elif k == "frequency":
                d["Frequency"] = vec(v, name, "Frequency",
                                      positive=True)
            elif k == "location":
                t = text_of(v)
                if t is not None:
                    if t.strip().lower() != "feed":
                        err(f"{name}: Location بردار سه‌عضوی"
                            " یا 'feed' باشد")
                    d["Location"] = "feed"
                else:
                    d["Location"] = vec(v, name, "Location", n=3)
            else:
                err(f"{name}: ویژگی '{key}' مستند نیست؛"
                    " Impedance و Frequency و Location")
        if d["Impedance"].size and d["Frequency"].size \
                and d["Impedance"].size != d["Frequency"].size:
            err(f"{name}: Impedance و Frequency هم‌اندازه"
                " باشند")
        return StructArray(
            ["Impedance", "Frequency", "Location"], [[d]])

    # ---------- analytic utilities ----------
    def strip_convert(factor, name, what):
        def fn(it, a):
            if len(a) != 1:
                err(f"{name}: یک ورودی می‌خواهد")
            x = num_arr(a[0], name, what)
            if not np.all(np.isfinite(x)) or np.any(x < 0):
                err(f"{name}: {what} نامنفی و متناهی باشد")
            return factor * x.astype(float)
        return fn

    def helix_pitch(it, a):
        name = "helixpitch2spacing"
        if len(a) != 2:
            err(f"{name}: helixpitch2spacing(a,r) می‌خواهد")
        ang = num_arr(a[0], name, "a")
        rad = num_arr(a[1], name, "r")
        if not np.all(np.isfinite(ang)) \
                or not np.all(np.isfinite(rad)) \
                or np.any(rad < 0):
            err(f"{name}: a متناهی و r نامنفی و متناهی باشد")
        if ang.size > 1 and rad.size > 1 \
                and ang.size != rad.size:
            err(f"{name}: اگر a و r هر دو بردارند، هم‌اندازه"
                " باشند (مستند)")
        return 2 * np.pi * rad.astype(float) \
            * np.tan(np.deg2rad(ang.astype(float)))

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    HELP = {
        "dipole": ("ant = dipole('Length',L,'Width',W,"
                   "'FeedOffset',o)\nدوقطبی نواری؛ پیش‌فرض"
                   " Length=2 و Width=0.1 و FeedOffset=0.\n"
                   "مثال: ant = dipole('Length',1);"
                   " L = ant.Length"),
        "monopole": ("ant = monopole('Height',H,'Width',W)\n"
                     "تک‌قطبی بر صفحهٔ زمین مستطیلی؛ پیش‌فرض"
                     " Height=1 و Width=0.01 و صفحهٔ 2x2 و"
                     " Height/1001<Width<Height/4.\n"
                     "مثال: ant = monopole('Height',2,"
                     "'Width',0.02); H = ant.Height"),
        "monopoleCylindrical": (
            "ant = monopoleCylindrical('Height',H,'Radius',r)\n"
            "تک‌قطبی استوانه‌ای؛ پیش‌فرض Height=1 و"
            " Radius=0.04 و صفحهٔ 2x2 و ClosedEnd=0.\n"
            "مثال: ant = monopoleCylindrical('Radius',0.05);"
            " r = ant.Radius"),
        "dipoleMeander": (
            "ant = dipoleMeander('Width',W,'ArmLength',v)\n"
            "دوقطبی پیچاپیچ؛ پیش‌فرض Width=0.004 و"
            " ArmLength=[0.088 0.071 0.073 0.065].\n"
            "مثال: ant = dipoleMeander('Width',0.005);"
            " W = ant.Width"),
        "helix": ("ant = helix('Radius',r,'Width',W,'Turns',n)\n"
                  "مارپیچ بر صفحهٔ زمین دایره‌ای؛ پیش‌فرض"
                  " Radius=0.022 و Width=0.001 و Turns=3 و"
                  " Spacing=0.035 و Radius/250<Width<Radius/5.\n"
                  "مثال: ant = helix('Radius',0.028,'Width',"
                  "0.0012,'Turns',4); n = ant.Turns"),
        "spiralArchimedean": (
            "ant = spiralArchimedean('Turns',t,'OuterRadius',r)\n"
            "مارپیچ ارشمیدسی تخت؛ پیش‌فرض Turns=1.5 و"
            " InnerRadius=0.0005 و OuterRadius=0.0398.\n"
            "مثال: ant = spiralArchimedean('Turns',2);"
            " t = ant.Turns"),
        "patchMicrostrip": (
            "ant = patchMicrostrip('Length',L,'Width',W)\n"
            "پچ میکرواستریپ؛ پیش‌فرض Length=0.075 و"
            " Width=0.0375 و Height=0.006 و Substrate='Air'.\n"
            "مثال: ant = patchMicrostrip('Length',0.05);"
            " L = ant.Length"),
    }
    for nm, help_text in HELP.items():
        add(nm, constructor(nm), help_text, (24, 1))
    add("lumpedElement", lumped_element,
        "le = lumpedElement('Impedance',Z,'Location',loc)\n"
        "بار فشردهٔ آنتن؛ پیش‌فرض تهی با Location=[0 0 0] و"
        " 'feed' نیز پذیرفته است.\n"
        "مثال: le = lumpedElement('Impedance',50);"
        " Z = le.Impedance", (6, 1))
    add("cylinder2strip",
        strip_convert(4.0, "cylinder2strip", "r"),
        "w = cylinder2strip(r)\nپهنای نوار معادل استوانهٔ"
        " شعاع r: w=4r.\nمثال: w = cylinder2strip(0.01)",
        (1, 1))
    add("strip2cylinder",
        strip_convert(0.25, "strip2cylinder", "w"),
        "r = strip2cylinder(w)\nشعاع استوانهٔ معادل نوار"
        " پهنای w: r=w/4.\nمثال: r = strip2cylinder(0.04)",
        (1, 1))
    add("helixpitch2spacing", helix_pitch,
        "s = helixpitch2spacing(a,r)\nفاصلهٔ دورهای مارپیچ از"
        " زاویهٔ گام a درجه و شعاع r: s=2*pi*r*tand(a)؛ دو"
        " بردار هم‌اندازه باشند.\n"
        "مثال: s = helixpitch2spacing(12,20e-3)", (2, 1))
    return S
