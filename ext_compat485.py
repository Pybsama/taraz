"""گام ۴۸۵ (Lane 1) — بستن/داوری نقص‌های D1 تا D8 در fuzz482-fa.md.

سند هر حکم صفحه‌های رسمی MathWorks خوانده‌شده در ۲۰۲۶-۱۲-۲۶
است: articulatedSteeringKinematics و derivative و
bicycleKinematics و ackermannKinematics و
unicycleKinematics و Articulated Steering MPPI Controller و
Simulate Different Kinematic Models و Mobile Robot Kinematics
Equations. ثبت خودکار ext_compat است؛ این ماژول پس از
ext_fuzz482 بار می‌شود، سازنده‌های چهار مدل و derivative و
class و isa و copy را بازنویسی و یک نام تازه
(articulatedSteeringKinematics) می‌افزاید و mr.py دست نخورد.

حکم‌ها: D1 بسته شد (articulated با حالت [x y thetaFront
gamma] و فرمان [v gammaDot] و ویژگی‌های FrontAxleOffset و
RearAxleOffset و VehicleSpeedRange و MaxSteeringAngleRate؛
معادله از هندسهٔ مستند دو محور و قید عدم لغزش جانبی استخراج
شد و v سرعت طولی محور جلوست؛ پیش‌فرض‌ها ۱ و ۱ و [-Inf Inf]
و Inf حدس هم‌خانواده است، نه شاهد، چون متن واکشی‌شدهٔ صفحه
پیش‌فرض‌ها را نیاورد). D2 بسته شد (class و isa و copy و
صورت متدی m.derivative و m.copy و سازندهٔ بی‌پرانتز؛ مدل
همچنان ساختار-پشتوانه است و فیلد نشانهٔ KinematicsClass و
دسته‌های متد در fieldnames دیده می‌شوند — ماندهٔ صادقانه).
D3 بسته شد (قلاب انتساب زنجیره‌ای: ویژگی وارسی می‌شود،
MinTurningRadius بازحساب و فقط‌خواندنی است، فیلد اضافی و
مقدار نامعتبر خطاست). D4 رد شد چون پین اشباع خلاف سند است
(MaxSteeringAngle در سند «برای وارسی ورودی» است؛ فقط نرخ
فرمان articulated صریح «محدود می‌شود» و همان اشباع ساخته
شد). D5 بسته شد (خروجی تکی همیشه ستونی dim×1 است، چون سند
برای cmds ‏N×2 خروجی dim×N می‌گوید و N=1 همان ستون است).
D6 رد شد چون پین خلاف سند است (مثال رسمی با ورودی تعمیم‌یافته
WheelSpeedRange را «قید سرعت چرخ» می‌افزاید). D7 رد شد چون
شاهد ندارد (سند فقط state ‏N×dim و cmds ‏N×2 را می‌گوید).
D8 رد شد چون شاهد ندارد (سند فقط pi/2 و شعاع صفر را می‌گوید
و پذیرش بزرگ‌تر از pi/2 در آن نیست؛ کران کنونی ماند).
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "رباتیک و سینماتیک خودرو"

    import mr as _mr
    ORIG = {n: _mr.BUILTINS[n] for n in ("class", "isa", "copy")
            if n in _mr.BUILTINS}
    ORIG_HELP = {n: _mr.BUILTIN_HELP.get(n, "") for n in ORIG}
    PREV_ASSIGN_HOOK = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی", finite=True):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or (finite and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def positive(name, v, what, allow_inf=False):
        a = mat(name, v, what, finite=not allow_inf)
        if a.size != 1 or np.isnan(a.ravel()[0]) or \
                a.ravel()[0] <= 0:
            err(name, f"{what} اسکالر مثبت است")
        return float(a.ravel()[0])

    def speed_range(name, v, what):
        a = mat(name, v, what, finite=False).ravel()
        if a.size != 2 or np.any(np.isnan(a)) or a[0] > a[1]:
            err(name, f"{what} بردار دو عنصری [min max] با "
                      "min<=max است")
        return np.array([[a[0], a[1]]], dtype=float)

    def choice(name, v, what, allowed):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        for a in allowed:
            if t.strip().lower() == a.lower():
                return a
        err(name, f"{what} یکی از " + " و ".join(allowed) + " است")

    def nv(name, args, allowed):
        if len(args) % 2:
            err(name, "نام-مقدارها جفت‌اند")
        out = {}
        for i in range(0, len(args), 2):
            k = choice(name, args[i], "نام ویژگی", allowed)
            if k in out:
                err(name, f"ویژگی {k} تکراری است")
            out[k] = args[i + 1]
        return out

    # ---------- model objects (struct-backed, handle-like) ----
    MODELS = ("bicycleKinematics", "ackermannKinematics",
              "differentialDriveKinematics", "unicycleKinematics",
              "articulatedSteeringKinematics")

    def is_model(v):
        return isinstance(v, StructArray) and v.shape == (1, 1) \
            and v.data[0][0].get("KinematicsClass") in MODELS

    def inject_methods(obj):
        d = obj.data[0][0]
        for m, params, body in (
                ("derivative", ["varargin"],
                 ("call", "derivative",
                  [("var", "self485"),
                   ("cellindex", ("var", "varargin"),
                    [("colon",)])])),
                ("copy", [],
                 ("call", "copy", [("var", "self485")]))):
            if m not in obj.fields:
                obj.fields.append(m)
            d[m] = _mr.FunctionHandle(
                params=params, body=body,
                captured={"self485": obj})
        return obj

    def make_model(cls, props):
        d = dict(props)
        d["KinematicsClass"] = cls
        return inject_methods(
            StructArray(list(d.keys()), [[d]]))

    def deep_copy(obj):
        d = {}
        for k, v in obj.data[0][0].items():
            if k in ("derivative", "copy"):
                continue
            d[k] = v.copy() if isinstance(v, np.ndarray) else v
        return inject_methods(StructArray(list(d.keys()), [[d]]))

    def min_turning(wheel_base, max_steer):
        return wheel_base / math.tan(max_steer) \
            if max_steer < math.pi / 2 else 0.0

    # ---------- constructors ----------
    def b_bicycle(it, args):
        name = "bicycleKinematics"
        o = nv(name, args, ("WheelBase", "VehicleSpeedRange",
                            "MaxSteeringAngle", "VehicleInputs"))
        wheel_base = positive(name, o["WheelBase"], "WheelBase") \
            if "WheelBase" in o else 1.0
        max_steer = math.pi / 4
        if "MaxSteeringAngle" in o:
            max_steer = positive(name, o["MaxSteeringAngle"],
                                 "MaxSteeringAngle")
            if max_steer > math.pi / 2:
                err(name, "MaxSteeringAngle در (0,pi/2] است")
        return make_model(name, {
            "WheelBase": np.array([[wheel_base]]),
            "VehicleSpeedRange": speed_range(
                name, o["VehicleSpeedRange"], "VehicleSpeedRange")
            if "VehicleSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
            "MaxSteeringAngle": np.array([[max_steer]]),
            "MinTurningRadius": np.array(
                [[min_turning(wheel_base, max_steer)]]),
            "VehicleInputs": choice(
                name, o["VehicleInputs"], "VehicleInputs",
                ("VehicleSpeedSteeringAngle",
                 "VehicleSpeedHeadingRate"))
            if "VehicleInputs" in o
            else "VehicleSpeedSteeringAngle",
        })

    def b_ackermann(it, args):
        name = "ackermannKinematics"
        o = nv(name, args, ("WheelBase", "VehicleSpeedRange"))
        return make_model(name, {
            "WheelBase": np.array([[positive(
                name, o["WheelBase"], "WheelBase")
                if "WheelBase" in o else 1.0]]),
            "VehicleSpeedRange": speed_range(
                name, o["VehicleSpeedRange"], "VehicleSpeedRange")
            if "VehicleSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
        })

    def b_diff(it, args):
        name = "differentialDriveKinematics"
        o = nv(name, args, ("VehicleInputs", "TrackWidth",
                            "WheelRadius", "WheelSpeedRange"))
        return make_model(name, {
            "VehicleInputs": choice(
                name, o["VehicleInputs"], "VehicleInputs",
                ("WheelSpeeds", "VehicleSpeedHeadingRate"))
            if "VehicleInputs" in o else "WheelSpeeds",
            "TrackWidth": np.array([[positive(
                name, o["TrackWidth"], "TrackWidth")
                if "TrackWidth" in o else 1.0]]),
            "WheelRadius": np.array([[positive(
                name, o["WheelRadius"], "WheelRadius")
                if "WheelRadius" in o else 1.0]]),
            "WheelSpeedRange": speed_range(
                name, o["WheelSpeedRange"], "WheelSpeedRange")
            if "WheelSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
        })

    def b_unicycle(it, args):
        name = "unicycleKinematics"
        o = nv(name, args, ("WheelRadius", "WheelSpeedRange",
                            "VehicleInputs"))
        return make_model(name, {
            "WheelRadius": np.array([[positive(
                name, o["WheelRadius"], "WheelRadius")
                if "WheelRadius" in o else 1.0]]),
            "WheelSpeedRange": speed_range(
                name, o["WheelSpeedRange"], "WheelSpeedRange")
            if "WheelSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
            "VehicleInputs": choice(
                name, o["VehicleInputs"], "VehicleInputs",
                ("WheelSpeedHeadingRate",
                 "VehicleSpeedHeadingRate"))
            if "VehicleInputs" in o else "WheelSpeedHeadingRate",
        })

    def b_articulated(it, args):
        name = "articulatedSteeringKinematics"
        o = nv(name, args, ("FrontAxleOffset", "RearAxleOffset",
                            "VehicleSpeedRange",
                            "MaxSteeringAngleRate"))
        return make_model(name, {
            "FrontAxleOffset": np.array([[positive(
                name, o["FrontAxleOffset"], "FrontAxleOffset")
                if "FrontAxleOffset" in o else 1.0]]),
            "RearAxleOffset": np.array([[positive(
                name, o["RearAxleOffset"], "RearAxleOffset")
                if "RearAxleOffset" in o else 1.0]]),
            "VehicleSpeedRange": speed_range(
                name, o["VehicleSpeedRange"], "VehicleSpeedRange")
            if "VehicleSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
            "MaxSteeringAngleRate": np.array([[positive(
                name, o["MaxSteeringAngleRate"],
                "MaxSteeringAngleRate", allow_inf=True)
                if "MaxSteeringAngleRate" in o else np.inf]]),
        })

    # ---------- property assignment (D3) ----------
    # field -> (kind, allowed choices or None)
    PROP_SPEC = {
        "bicycleKinematics": {
            "WheelBase": ("positive", None),
            "VehicleSpeedRange": ("range", None),
            "MaxSteeringAngle": ("maxsteer", None),
            "VehicleInputs": ("choice",
                              ("VehicleSpeedSteeringAngle",
                               "VehicleSpeedHeadingRate")),
        },
        "ackermannKinematics": {
            "WheelBase": ("positive", None),
            "VehicleSpeedRange": ("range", None),
        },
        "differentialDriveKinematics": {
            "VehicleInputs": ("choice",
                              ("WheelSpeeds",
                               "VehicleSpeedHeadingRate")),
            "TrackWidth": ("positive", None),
            "WheelRadius": ("positive", None),
            "WheelSpeedRange": ("range", None),
        },
        "unicycleKinematics": {
            "WheelRadius": ("positive", None),
            "WheelSpeedRange": ("range", None),
            "VehicleInputs": ("choice",
                              ("WheelSpeedHeadingRate",
                               "VehicleSpeedHeadingRate")),
        },
        "articulatedSteeringKinematics": {
            "FrontAxleOffset": ("positive", None),
            "RearAxleOffset": ("positive", None),
            "VehicleSpeedRange": ("range", None),
            "MaxSteeringAngleRate": ("positive_inf", None),
        },
    }

    def assign_hook(value, field, val):
        if not is_model(value):
            if PREV_ASSIGN_HOOK is not None:
                return PREV_ASSIGN_HOOK(value, field, val)
            return None
        cls = value.data[0][0]["KinematicsClass"]
        d = value.data[0][0]
        if field == "MinTurningRadius":
            err(cls, "MinTurningRadius فقط‌خواندنی است")
        spec = PROP_SPEC[cls].get(field)
        if spec is None:
            err(cls, f"ویژگی {field} در {cls} نیست")
        kind, allowed = spec
        if kind == "positive":
            d[field] = np.array([[positive(cls, val, field)]])
        elif kind == "positive_inf":
            d[field] = np.array([[positive(
                cls, val, field, allow_inf=True)]])
        elif kind == "range":
            d[field] = speed_range(cls, val, field)
        elif kind == "choice":
            d[field] = choice(cls, val, field, allowed)
        elif kind == "maxsteer":
            ms = positive(cls, val, field)
            if ms > math.pi / 2:
                err(cls, "MaxSteeringAngle در (0,pi/2] است")
            d[field] = np.array([[ms]])
        if cls == "bicycleKinematics":
            d["MinTurningRadius"] = np.array([[min_turning(
                float(np.asarray(d["WheelBase"]).ravel()[0]),
                float(np.asarray(
                    d["MaxSteeringAngle"]).ravel()[0]))]])
        return value

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- derivative ----------
    def prop_scalar(name, d, key, allow_inf=False):
        return positive(name, d[key], key, allow_inf=allow_inf)

    def prop_range(name, d, key):
        return speed_range(name, d[key], key).ravel()

    def check_in(name, values, rng, what):
        if np.any(values < rng[0]) or np.any(values > rng[1]):
            err(name, f"{what} بیرون از بازهٔ مجاز است")

    def b_derivative(it, args):
        name = "derivative"
        if len(args) != 3:
            err(name, "derivative(model,state,cmds) است")
        if not is_model(args[0]):
            err(name, "مدل حرکتی bicycleKinematics یا "
                      "ackermannKinematics یا "
                      "differentialDriveKinematics یا "
                      "unicycleKinematics یا "
                      "articulatedSteeringKinematics است")
        cls = args[0].data[0][0]["KinematicsClass"]
        d = args[0].data[0][0]
        dim = 4 if cls in ("ackermannKinematics",
                           "articulatedSteeringKinematics") else 3
        state = mat(name, args[1], "state")
        cmds = mat(name, args[2], "cmds")
        if state.shape == (dim, 1):
            state = state.T
        if cmds.shape == (2, 1):
            cmds = cmds.T
        if state.shape[1] != dim:
            err(name, f"state بردار {dim} عنصری یا ماتریس "
                      f"N×{dim} است")
        if cmds.shape[1] != 2:
            err(name, "cmds بردار دو عنصری یا ماتریس N×2 است")
        if state.shape[0] != 1 and cmds.shape[0] != 1 and \
                state.shape[0] != cmds.shape[0]:
            err(name, "شمار حالت‌ها ۱ یا برابر شمار فرمان‌هاست")
        n = max(state.shape[0], cmds.shape[0])
        if state.shape[0] == 1:
            state = np.repeat(state, n, axis=0)
        if cmds.shape[0] == 1:
            cmds = np.repeat(cmds, n, axis=0)
        theta = state[:, 2]
        if cls == "bicycleKinematics":
            wheel_base = prop_scalar(name, d, "WheelBase")
            max_steer = prop_scalar(name, d, "MaxSteeringAngle")
            if max_steer > math.pi / 2:
                err(name, "MaxSteeringAngle در (0,pi/2] است")
            inputs = choice(name, d["VehicleInputs"],
                            "VehicleInputs",
                            ("VehicleSpeedSteeringAngle",
                             "VehicleSpeedHeadingRate"))
            v = cmds[:, 0]
            check_in(name, v,
                     prop_range(name, d, "VehicleSpeedRange"),
                     "سرعت خودرو")
            if inputs == "VehicleSpeedSteeringAngle":
                psi = cmds[:, 1]
                if np.any(np.abs(psi) > max_steer):
                    err(name, "زاویهٔ فرمان بیرون از "
                              "MaxSteeringAngle است")
                omega = v / wheel_base * np.tan(psi)
            else:
                omega = cmds[:, 1]
                implied = np.arctan(wheel_base * omega /
                                    np.where(v == 0, 1.0, v))
                implied = np.where(v == 0, 0.0, implied)
                if np.any(np.abs(implied) > max_steer) or \
                        np.any((v == 0) & (omega != 0)):
                    err(name, "نرخ سمت زاویهٔ فرمان ضمنی بیرون از "
                              "MaxSteeringAngle می‌سازد")
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), omega])
        elif cls == "ackermannKinematics":
            wheel_base = prop_scalar(name, d, "WheelBase")
            v, psi_dot = cmds[:, 0], cmds[:, 1]
            check_in(name, v,
                     prop_range(name, d, "VehicleSpeedRange"),
                     "سرعت خودرو")
            omega = v / wheel_base * np.tan(state[:, 3])
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), omega,
                 psi_dot])
        elif cls == "articulatedSteeringKinematics":
            lf = prop_scalar(name, d, "FrontAxleOffset")
            lr = prop_scalar(name, d, "RearAxleOffset")
            max_rate = prop_scalar(name, d, "MaxSteeringAngleRate",
                                   allow_inf=True)
            v = cmds[:, 0]
            check_in(name, v,
                     prop_range(name, d, "VehicleSpeedRange"),
                     "سرعت خودرو")
            # documented: steering rate beyond the maximum is
            # limited to the maximum (clamp, not error)
            gamma_dot = np.clip(cmds[:, 1], -max_rate, max_rate)
            gamma = state[:, 3]
            denom = lf * np.cos(gamma) + lr
            if np.any(denom == 0):
                err(name, "پیکربندی مفصلی تکین است "
                          "(Lf*cos(gamma)+Lr=0)")
            # no lateral slip at either axle, v = front-axle
            # longitudinal speed, theta = front heading:
            # thetaDot = (v*sin(gamma) + Lr*gammaDot)
            #            / (Lf*cos(gamma) + Lr)
            theta_dot = (v * np.sin(gamma)
                         + lr * gamma_dot) / denom
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), theta_dot,
                 gamma_dot])
        elif cls == "differentialDriveKinematics":
            track = prop_scalar(name, d, "TrackWidth")
            radius = prop_scalar(name, d, "WheelRadius")
            inputs = choice(name, d["VehicleInputs"],
                            "VehicleInputs",
                            ("WheelSpeeds",
                             "VehicleSpeedHeadingRate"))
            wheel_rng = prop_range(name, d, "WheelSpeedRange")
            if inputs == "WheelSpeeds":
                check_in(name, cmds, wheel_rng, "سرعت چرخ")
                v = radius * (cmds[:, 0] + cmds[:, 1]) / 2.0
                omega = radius * (cmds[:, 1] - cmds[:, 0]) / track
            else:
                v, omega = cmds[:, 0], cmds[:, 1]
                wheel_l = (v - omega * track / 2.0) / radius
                wheel_r = (v + omega * track / 2.0) / radius
                check_in(name, np.column_stack([wheel_l, wheel_r]),
                         wheel_rng, "سرعت چرخ ضمنی")
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), omega])
        else:  # unicycleKinematics
            radius = prop_scalar(name, d, "WheelRadius")
            inputs = choice(name, d["VehicleInputs"],
                            "VehicleInputs",
                            ("WheelSpeedHeadingRate",
                             "VehicleSpeedHeadingRate"))
            wheel_rng = prop_range(name, d, "WheelSpeedRange")
            omega = cmds[:, 1]
            if inputs == "WheelSpeedHeadingRate":
                check_in(name, cmds[:, 0], wheel_rng, "سرعت چرخ")
                v = radius * cmds[:, 0]
            else:
                v = cmds[:, 0]
                check_in(name, v / radius, wheel_rng,
                         "سرعت چرخ ضمنی")
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), omega])
        # documented: N-by-2 cmds -> dim-by-N stateDot, so a
        # single command returns the dim-by-1 column (D5)
        return out.T

    # ---------- class / isa / copy (D2) ----------
    def b_class(it, a):
        if len(a) == 1 and is_model(a[0]):
            return a[0].data[0][0]["KinematicsClass"]
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if len(a) == 2 and is_model(a[0]) and \
                text_of(a[1]) is not None:
            return np.array([[text_of(a[1]).strip() ==
                              a[0].data[0][0]["KinematicsClass"]]])
        return ORIG["isa"](it, a)

    def b_copy(it, a):
        if len(a) == 1 and is_model(a[0]):
            return deep_copy(a[0])
        return ORIG["copy"](it, a)

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    # arity min 0: bare constructor (m = bicycleKinematics;)
    # is documented; name-value args still pass through
    add("bicycleKinematics", b_bicycle,
        "model = bicycleKinematics(Name,Value)\nمدل دوچرخه‌ای "
        "خودرو: WheelBase و VehicleSpeedRange و "
        "MaxSteeringAngle و MinTurningRadius (فقط‌خواندنی) و "
        "VehicleInputs؛ حالت [x y theta].\n"
        "مثال: m = bicycleKinematics('WheelBase',2.7)", (0, 1))
    add("ackermannKinematics", b_ackermann,
        "model = ackermannKinematics(Name,Value)\nمدل فرمان "
        "آکرمن: WheelBase و VehicleSpeedRange؛ حالت "
        "[x y theta psi] و فرمان [v psiDot].\n"
        "مثال: m = ackermannKinematics('WheelBase',2.7)", (0, 1))
    add("differentialDriveKinematics", b_diff,
        "model = differentialDriveKinematics(Name,Value)\nمدل "
        "دیفرانسیلی: VehicleInputs و TrackWidth و WheelRadius و "
        "WheelSpeedRange؛ حالت [x y theta].\n"
        "مثال: m = differentialDriveKinematics('TrackWidth',0.4)",
        (0, 1))
    add("unicycleKinematics", b_unicycle,
        "model = unicycleKinematics(Name,Value)\nمدل تک‌چرخ: "
        "WheelRadius و WheelSpeedRange و VehicleInputs؛ حالت "
        "[x y theta].\n"
        "مثال: m = unicycleKinematics('WheelRadius',0.1)", (0, 1))
    add("articulatedSteeringKinematics", b_articulated,
        "model = articulatedSteeringKinematics(Name,Value)\n"
        "مدل فرمان مفصلی: FrontAxleOffset و RearAxleOffset و "
        "VehicleSpeedRange و MaxSteeringAngleRate (نرخ فرمان "
        "بیش از آن محدود می‌شود)؛ حالت [x y thetaFront gamma] "
        "و فرمان [v gammaDot].\n"
        "مثال: m = articulatedSteeringKinematics("
        "'FrontAxleOffset',1.5,'RearAxleOffset',1.5)", (0, 1))
    add("derivative", b_derivative,
        "stateDot = derivative(model,state,cmds)\nمشتق زمانی "
        "حالت مدل حرکتی؛ چند فرمان: خروجی dim×N و فرمان تکی "
        "ستون dim×1.\n"
        "مثال: sd = derivative(bicycleKinematics('WheelBase',1),"
        "[0 0 0],[2 pi/4])", (3, 1))
    add("class", b_class, ORIG_HELP.get("class", ""), (1, 1))
    add("isa", b_isa, ORIG_HELP.get("isa", ""), (2, 1))
    add("copy", b_copy, ORIG_HELP.get("copy", ""), (1, 1))
    return S
