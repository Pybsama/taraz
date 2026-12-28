"""گام ۴۸۲ — مدل‌های سینماتیک ربات متحرک (bicycle/ackermann/
differentialDrive/unicycle) و derivative.

شاهد fuzz_482.py است (سه بذر): فازینگ دیفرانسیلی در برابر
معادلات تحلیلی مستقل مستند MathWorks در فازر (سرعت صفحه‌ای با
نمای مختلط، نرخ سمت از روابط مستند) و مثال مستند bicycle با
psi=pi/10. پیش از گام هر پنج نام ساخته‌شده غایب بودند. مدل‌ها
ساختارند نه کلاس (نقص D2)؛ همسایهٔ مستند
articulatedSteeringKinematics برای گام بعد ماند (D1).
ackermannKinematics برخلاف حدس اولیه فقط WheelBase و
VehicleSpeedRange دارد؛ TrackWidth و MaxSteeringAngle و
MaxSteeringRate ویژگی آن نیستند و در سازنده رد می‌شوند.
جزئیات در fuzz482-fa.md.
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

    def positive(name, v, what):
        a = mat(name, v, what)
        if a.size != 1 or a.ravel()[0] <= 0:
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

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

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
        return struct({
            "WheelBase": np.array([[wheel_base]]),
            "VehicleSpeedRange": speed_range(
                name, o["VehicleSpeedRange"], "VehicleSpeedRange")
            if "VehicleSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
            "MaxSteeringAngle": np.array([[max_steer]]),
            "MinTurningRadius": np.array(
                [[wheel_base / math.tan(max_steer)
                  if max_steer < math.pi / 2 else 0.0]]),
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
        wheel_base = positive(name, o["WheelBase"], "WheelBase") \
            if "WheelBase" in o else 1.0
        return struct({
            "WheelBase": np.array([[wheel_base]]),
            "VehicleSpeedRange": speed_range(
                name, o["VehicleSpeedRange"], "VehicleSpeedRange")
            if "VehicleSpeedRange" in o
            else np.array([[-np.inf, np.inf]]),
        })

    def b_diff(it, args):
        name = "differentialDriveKinematics"
        o = nv(name, args, ("VehicleInputs", "TrackWidth",
                            "WheelRadius", "WheelSpeedRange"))
        return struct({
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
        return struct({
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

    # ---------- derivative ----------
    def model_kind(name, m):
        if not isinstance(m, StructArray) or m.shape != (1, 1):
            err(name, "مدل حرکتی bicycleKinematics یا "
                      "ackermannKinematics یا "
                      "differentialDriveKinematics یا "
                      "unicycleKinematics است")
        fields = set(m.fields)
        if "MaxSteeringAngle" in fields:
            return "bicycle", m.data[0][0]
        if fields == {"WheelBase", "VehicleSpeedRange"}:
            return "ackermann", m.data[0][0]
        if "TrackWidth" in fields:
            return "diff", m.data[0][0]
        if "WheelRadius" in fields:
            return "unicycle", m.data[0][0]
        err(name, "مدل حرکتی شناخته‌شده نیست")

    def prop(name, d, key):
        return d[key]

    def prop_scalar(name, d, key):
        return positive(name, prop(name, d, key), key)

    def prop_range(name, d, key):
        return speed_range(name, prop(name, d, key), key).ravel()

    def check_in(name, values, rng, what):
        if np.any(values < rng[0]) or np.any(values > rng[1]):
            err(name, f"{what} بیرون از بازهٔ مجاز است")

    def b_derivative(it, args):
        name = "derivative"
        if len(args) != 3:
            err(name, "derivative(model,state,cmds) است")
        kind, d = model_kind(name, args[0])
        dim = 4 if kind == "ackermann" else 3
        state = mat(name, args[1], "state")
        cmds = mat(name, args[2], "cmds")
        single_col = state.shape == (dim, 1) and cmds.shape[0] == 1
        if single_col:
            state = state.T
        if state.shape[1] != dim:
            err(name, f"state بردار {dim} عنصری یا ماتریس "
                      f"N×{dim} است")
        if cmds.shape[1] != 2:
            err(name, "cmds بردار دو عنصری یا ماتریس N×2 است")
        if state.shape[0] != 1 and cmds.shape[0] != 1 and \
                state.shape[0] != cmds.shape[0]:
            err(name, "شمار حالت‌ها ۱ یا برابر شمار فرمان‌هاست")
        n = max(state.shape[0], cmds.shape[0])
        state = np.repeat(state, n, axis=0) \
            if state.shape[0] == 1 else state
        cmds = np.repeat(cmds, n, axis=0) \
            if cmds.shape[0] == 1 else cmds
        theta = state[:, 2]
        if kind == "bicycle":
            wheel_base = prop_scalar(name, d, "WheelBase")
            max_steer = prop_scalar(name, d, "MaxSteeringAngle")
            if max_steer > math.pi / 2:
                err(name, "MaxSteeringAngle در (0,pi/2] است")
            inputs = choice(name, prop(name, d, "VehicleInputs"),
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
                # implied steering angle must respect the limit
                implied = np.arctan(wheel_base * omega /
                                    np.where(v == 0, 1.0, v))
                implied = np.where(v == 0, 0.0, implied)
                if np.any(np.abs(implied) > max_steer) or \
                        np.any((v == 0) & (omega != 0)):
                    err(name, "نرخ سمت زاویهٔ فرمان ضمنی بیرون از "
                              "MaxSteeringAngle می‌سازد")
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), omega])
        elif kind == "ackermann":
            wheel_base = prop_scalar(name, d, "WheelBase")
            v, psi_dot = cmds[:, 0], cmds[:, 1]
            check_in(name, v,
                     prop_range(name, d, "VehicleSpeedRange"),
                     "سرعت خودرو")
            omega = v / wheel_base * np.tan(state[:, 3])
            out = np.column_stack(
                [v * np.cos(theta), v * np.sin(theta), omega,
                 psi_dot])
        elif kind == "diff":
            track = prop_scalar(name, d, "TrackWidth")
            radius = prop_scalar(name, d, "WheelRadius")
            inputs = choice(name, prop(name, d, "VehicleInputs"),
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
        else:  # unicycle
            radius = prop_scalar(name, d, "WheelRadius")
            inputs = choice(name, prop(name, d, "VehicleInputs"),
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
        if n == 1:
            return out.T if single_col else out
        return out.T  # documented dim-by-N for multiple cmds

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("bicycleKinematics", b_bicycle,
        "model = bicycleKinematics(Name,Value)\nمدل دوچرخه‌ای "
        "خودرو: WheelBase و VehicleSpeedRange و "
        "MaxSteeringAngle و MinTurningRadius (فقط‌خواندنی) و "
        "VehicleInputs؛ حالت [x y theta].\n"
        "مثال: m = bicycleKinematics('WheelBase',2.7)")
    add("ackermannKinematics", b_ackermann,
        "model = ackermannKinematics(Name,Value)\nمدل فرمان "
        "آکرمن: WheelBase و VehicleSpeedRange؛ حالت "
        "[x y theta psi] و فرمان [v psiDot].\n"
        "مثال: m = ackermannKinematics('WheelBase',2.7)")
    add("differentialDriveKinematics", b_diff,
        "model = differentialDriveKinematics(Name,Value)\nمدل "
        "دیفرانسیلی: VehicleInputs و TrackWidth و WheelRadius و "
        "WheelSpeedRange؛ حالت [x y theta].\n"
        "مثال: m = differentialDriveKinematics('TrackWidth',0.4)")
    add("unicycleKinematics", b_unicycle,
        "model = unicycleKinematics(Name,Value)\nمدل تک‌چرخ: "
        "WheelRadius و WheelSpeedRange و VehicleInputs؛ حالت "
        "[x y theta].\n"
        "مثال: m = unicycleKinematics('WheelRadius',0.1)")
    add("derivative", b_derivative,
        "stateDot = derivative(model,state,cmds)\nمشتق زمانی "
        "حالت مدل حرکتی؛ چند فرمان: خروجی dim×N.\n"
        "مثال: sd = derivative(bicycleKinematics('WheelBase',1),[0 0 0],[2 pi/4])",
        (3, 1))
    return S
