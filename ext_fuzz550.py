"""گام ۵۵۰ — هستهٔ INS/GPS/IMU همجوشی حسگر (لاین ۲).

خانواده در تراز غایب بود: insEKF و gpsSensor و imuSensor و
insSensor و complementaryFilter هیچ‌یک builtin نبودند
(۴٬۲۵۴ نام در آغاز لاین؛ ahrsfilter و imufilter از پیش
builtin بودند و دست نخوردند). نام gyrocal سند رسمی
MathWorks ندارد (فهرست Sensor Models فقط accelcal و
magcal و gyroparams و allanvar را دارد و در گام ۴۶۵ رد و
پین شده بود) و ساخته نشد. قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: insEKF پیش‌فرض شتاب‌سنج و ژیروسکوپ
با حرکت جهت‌تنها و State سیزده‌عضوی و SensorNames برابر
{'Accelerometer' 'Gyroscope'} و ReferenceFrame پیش‌فرض
'NED' و ساخت با حسگرهای insAccelerometer و insGyroscope
و insGPS و insMagnetometer و مدل‌های insMotionOrientation
و insMotionPose و insOptions و fuse(filt,sensor,meas,
noise) و stateparts و stateinfo؛ gpsSensor با SampleRate
پیش‌فرض 1 و ReferenceLocation پیش‌فرض [0 0 0] و
PositionInputFormat پیش‌فرض 'Local' و
HorizontalPositionAccuracy پیش‌فرض 1.6 و
VerticalPositionAccuracy پیش‌فرض 3 و VelocityAccuracy
پیش‌فرض 0.1 و DecayFactor پیش‌فرض 0.999 و Seed پیش‌فرض
67 و خروجی [position,velocity,groundspeed,course] با
course در [0,360] و شمال 360 و شرق 90؛ imuSensor با
IMUType پیش‌فرض 'accel-gyro' و SampleRate پیش‌فرض 100 و
Temperature پیش‌فرض 25 و MagneticField پیش‌فرض
[27.5550 -2.4169 -16.0849] و گرانش NED برابر
[0 0 9.81] و ENU برابر [0 0 -9.81] و خوانش شتاب‌سنج
منفی شتاب ورودی به‌علاوهٔ گرانش در قاب بدنه؛ insSensor
با MountingLocation پیش‌فرض [0 0 0] و RollAccuracy و
PitchAccuracy پیش‌فرض 0.2 درجه و YawAccuracy پیش‌فرض 1
و PositionAccuracy پیش‌فرض [1 1 1] و VelocityAccuracy
پیش‌فرض 0.05 و AccelerationAccuracy و
AngularVelocityAccuracy پیش‌فرض 0 و TimeInput پیش‌فرض
false و HasGNSSFix پیش‌فرض true و PositionErrorFactor
پیش‌فرض [0 0 0] و خطای موقعیت بی‌GNSS برابر
0.5*alpha*t^2؛ complementaryFilter با بهره‌های
AccelerometerGain و MagnetometerGain در [0,1] و
HasMagnetometer و OrientationFormat از 'quaternion' یا
'Rotation matrix' و گرانش 9.81 و جهت آغازین هم‌قاب مرجع.
شیءها ساختار خانه‌اند با میدان کلاس درونی FusionClass550.
فراخوانی مستقیم obj(...) در مفسر نمایه‌سازی ساختار است و
step و predict و correct موجود را لاین فاز نمی‌تواند
بازتعریف کند (ترتیب بارگذاری ext_compat پس از ext_fuzz
است)؛ پس اجرای شیء سیستمی و predict فیلتر با نام داخلی
step550 انجام می‌شود تا لاین compat بعدی دیسپچ step را
بنشاند؛ این انحراف در fuzz550-fa.md کاتالوگ شده است.
fuse نام روش مستند insEKF است و ساخته شد، هرچند در گام
۴۶۵ بی‌سند پنداشته و پین شده بود. ثبت با glob خودکار
ext_*.py است و mr.py دست نخورده و هیچ نام موجودی
override نمی‌شود. شاهد فازینگ بذردار در test_fuzz550.py
و گزارش fuzz550-fa.md است.
"""

import copy as _copy
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "ناوبری"
    CLS = "FusionClass550"
    G = 9.81

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(pairs):
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cls_of(v):
        f = fields_of(v)
        return f.get(CLS) if f is not None else None

    def arr_of(name, v, what, finite=True):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray)):
            err(name, f"{what} ماتریس عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if finite and np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def rows3(name, v, what):
        a = arr_of(name, v, what)
        if a.shape[1] != 3 or a.shape[0] < 1:
            err(name, f"{what} ماتریس N-by-3 باشد")
        return a

    def vec(name, v, what, n=None):
        a = arr_of(name, v, what).ravel()
        if n is not None and a.size != n:
            err(name, f"{what} بردار {n} عضوی باشد")
        return a

    def scalar_of(name, v, what, positive=False,
                  nonnegative=False):
        a = arr_of(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت باشد")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی باشد")
        return x

    def text_arg(name, v, what, allowed=None):
        t = text_of(v)
        if t is None or not t.strip():
            err(name, f"{what} رشتهٔ ناتهی باشد")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " باشد")
        return t

    def bool_of(name, v, what):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on"):
                return True
            if s in ("false", "off"):
                return False
            err(name, f"{what} منطقی باشد")
        x = scalar_of(name, v, what)
        if x not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر باشد")
        return bool(x)

    def prop_scalar(name, f, key, default):
        v = f.get(key, default)
        if isinstance(v, (int, float, np.floating)):
            return float(v)
        return scalar_of(name, v, key)

    def prop_vec(name, f, key, default, n=3):
        v = f.get(key, default)
        if isinstance(v, np.ndarray) and v.size == n:
            return v.astype(float).ravel()
        return vec(name, v, key, n)

    def prop_text(name, f, key, default, allowed=None):
        v = f.get(key, default)
        if isinstance(v, str) and allowed is None:
            return v
        return text_arg(name, v, key, allowed)

    def prop_bool(name, f, key, default):
        v = f.get(key, default)
        if isinstance(v, (bool, np.bool_)):
            return bool(v)
        if isinstance(v, np.ndarray) and v.size == 1:
            return bool(v.ravel()[0])
        return bool_of(name, v, key)

    # ---------- rotation helpers ----------
    def skew(w):
        return np.array([[0.0, -w[2], w[1]],
                         [w[2], 0.0, -w[0]],
                         [-w[1], w[0], 0.0]])

    def rot_axis(axis, angle):
        n = np.linalg.norm(axis)
        if n == 0 or angle == 0:
            return np.eye(3)
        k = skew(np.asarray(axis, dtype=float) / n)
        return (np.eye(3) + math.sin(angle) * k
                + (1.0 - math.cos(angle)) * (k @ k))

    def quat_to_rot(q):
        q = np.asarray(q, dtype=float).ravel()
        q = q / np.linalg.norm(q)
        w, x, y, z = q
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z),
             2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z),
             2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x),
             1 - 2 * (x * x + y * y)]])

    def rot_to_quat(R):
        tr = np.trace(R)
        if tr > 0:
            s = math.sqrt(tr + 1.0) * 2
            q = np.array([0.25 * s, (R[2, 1] - R[1, 2]) / s,
                          (R[0, 2] - R[2, 0]) / s,
                          (R[1, 0] - R[0, 1]) / s])
        elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
            s = math.sqrt(1.0 + R[0, 0] - R[1, 1]
                          - R[2, 2]) * 2
            q = np.array([(R[2, 1] - R[1, 2]) / s, 0.25 * s,
                          (R[0, 1] + R[1, 0]) / s,
                          (R[0, 2] + R[2, 0]) / s])
        elif R[1, 1] > R[2, 2]:
            s = math.sqrt(1.0 + R[1, 1] - R[0, 0]
                          - R[2, 2]) * 2
            q = np.array([(R[0, 2] - R[2, 0]) / s,
                          (R[0, 1] + R[1, 0]) / s, 0.25 * s,
                          (R[1, 2] + R[2, 1]) / s])
        else:
            s = math.sqrt(1.0 + R[2, 2] - R[0, 0]
                          - R[1, 1]) * 2
            q = np.array([(R[1, 0] - R[0, 1]) / s,
                          (R[0, 2] + R[2, 0]) / s,
                          (R[1, 2] + R[2, 1]) / s, 0.25 * s])
        q = q / np.linalg.norm(q)
        return q if q[0] >= 0 else -q

    def quat_mul(p, q):
        pw, px, py, pz = p
        qw, qx, qy, qz = q
        return np.array([
            pw * qw - px * qx - py * qy - pz * qz,
            pw * qx + px * qw + py * qz - pz * qy,
            pw * qy - px * qz + py * qw + pz * qx,
            pw * qz + px * qy - py * qx + pz * qw])

    def quat_struct(parts):
        parts = np.atleast_2d(np.asarray(parts, dtype=float))
        return struct_of([
            ("Type", "quaternion"),
            ("Parts", parts),
            ("Shape", np.array([[float(parts.shape[0]), 1.0]])),
        ])

    def orientation_rots(name, v, n):
        f = fields_of(v)
        if f is not None and f.get("Type") == "quaternion":
            parts = np.atleast_2d(
                np.asarray(f["Parts"], dtype=float))
            if parts.shape != (n, 4):
                err(name, "orientation کواترنیون N عضوی باشد")
            return [quat_to_rot(p) for p in parts]
        a = as_array(v)
        if isinstance(a, np.ndarray) and a.ndim == 3:
            if a.shape != (3, 3, n):
                err(name, "orientation ماتریس 3-by-3-by-N باشد")
            return [np.asarray(a[:, :, i], dtype=float)
                    for i in range(n)]
        a = arr_of(name, v, "orientation")
        if a.shape == (n, 4):
            return [quat_to_rot(p) for p in a]
        err(name, "orientation کواترنیون یا 3-by-3-by-N باشد")

    def rng_of(f):
        r = f.get("Rng550")
        if r is None:
            seed = int(prop_scalar("sensor", f, "Seed", 67))
            r = np.random.RandomState(seed % (2 ** 32))
            f["Rng550"] = r
        return r

    # ---------- complementaryFilter ----------
    def complementary_filter(it, a):
        name = "complementaryFilter"
        rest = list(a)
        rf = "NED"
        if len(rest) >= 2 and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() \
                == "referenceframe":
            rf = text_arg(name, rest[1], "ReferenceFrame",
                          ["NED", "ENU"])
            rest = rest[2:]
        opts = name_value(name, rest, [
            "SampleRate", "AccelerometerGain",
            "MagnetometerGain", "HasMagnetometer",
            "OrientationFormat", "ReferenceFrame"]) \
            if rest else {}
        if "ReferenceFrame" in opts:
            rf = text_arg(name, opts["ReferenceFrame"],
                          "ReferenceFrame", ["NED", "ENU"])
        sr = scalar_of(name, opts["SampleRate"], "SampleRate",
                       positive=True) \
            if "SampleRate" in opts else 100.0
        ga = scalar_of(name, opts["AccelerometerGain"],
                       "AccelerometerGain") \
            if "AccelerometerGain" in opts else 0.01
        gm = scalar_of(name, opts["MagnetometerGain"],
                       "MagnetometerGain") \
            if "MagnetometerGain" in opts else 0.01
        for key, g in (("AccelerometerGain", ga),
                       ("MagnetometerGain", gm)):
            if not 0.0 <= g <= 1.0:
                err(name, f"{key} در [0,1] باشد")
        has_mag = bool_of(name, opts["HasMagnetometer"],
                          "HasMagnetometer") \
            if "HasMagnetometer" in opts else True
        fmt = text_arg(name, opts["OrientationFormat"],
                       "OrientationFormat",
                       ["quaternion", "Rotation matrix"]) \
            if "OrientationFormat" in opts else "quaternion"
        return struct_of([
            ("SampleRate", np.array([[sr]])),
            ("AccelerometerGain", np.array([[ga]])),
            ("MagnetometerGain", np.array([[gm]])),
            ("HasMagnetometer", np.array([[has_mag]])),
            ("OrientationFormat", fmt),
            ("ReferenceFrame", rf),
            ("Q550", np.array([1.0, 0.0, 0.0, 0.0])),
            ("MagRef550", None),
            (CLS, "complementaryFilter"),
        ])

    def step_complementary(f, a):
        name = "complementaryFilter"
        has_mag = prop_bool(name, f, "HasMagnetometer", True)
        if len(a) != (3 if has_mag else 2):
            err(name, "step550(fuse,accel,gyro[,mag]) با "
                "HasMagnetometer هماهنگ باشد")
        acc = rows3(name, a[0], "accelReadings")
        gyro = rows3(name, a[1], "gyroReadings")
        mag = rows3(name, a[2], "magReadings") \
            if has_mag else None
        n = acc.shape[0]
        if gyro.shape[0] != n or (mag is not None
                                  and mag.shape[0] != n):
            err(name, "شمار نمونه‌ها یکسان باشد")
        sr = prop_scalar(name, f, "SampleRate", 100.0)
        if sr <= 0:
            err(name, "SampleRate مثبت باشد")
        ga = prop_scalar(name, f, "AccelerometerGain", 0.01)
        gm = prop_scalar(name, f, "MagnetometerGain", 0.01)
        for key, g in (("AccelerometerGain", ga),
                       ("MagnetometerGain", gm)):
            if not 0.0 <= g <= 1.0:
                err(name, f"{key} در [0,1] باشد")
        rf = prop_text(name, f, "ReferenceFrame", "NED",
                       ["NED", "ENU"])
        fmt = prop_text(name, f, "OrientationFormat",
                        "quaternion",
                        ["quaternion", "Rotation matrix"])
        g_nav = np.array([0.0, 0.0, 1.0]) if rf == "NED" \
            else np.array([0.0, 0.0, -1.0])
        q = np.asarray(f.get("Q550",
                             [1.0, 0.0, 0.0, 0.0]),
                       dtype=float).ravel()
        q = q / np.linalg.norm(q)
        dt = 1.0 / sr
        parts = []
        rots = []
        for i in range(n):
            w = gyro[i]
            ang = np.linalg.norm(w) * dt
            if ang > 0:
                dq = np.concatenate(
                    [[math.cos(ang / 2)],
                     -math.sin(ang / 2) * w
                     / np.linalg.norm(w)])
                q = quat_mul(dq, q)
                q = q / np.linalg.norm(q)
            R = quat_to_rot(q)
            if ga > 0 and np.linalg.norm(acc[i]) > 0:
                g_pred = R @ g_nav
                a_hat = acc[i] / np.linalg.norm(acc[i])
                axis = np.cross(g_pred, a_hat)
                s = np.linalg.norm(axis)
                if s > 1e-12:
                    theta = math.atan2(
                        s, float(np.clip(g_pred @ a_hat,
                                         -1.0, 1.0)))
                    R = rot_axis(axis, ga * theta) @ R
                    q = rot_to_quat(R)
            if has_mag and gm > 0 \
                    and np.linalg.norm(mag[i]) > 0:
                if f.get("MagRef550") is None:
                    mh = math.hypot(mag[i][0], mag[i][1])
                    f["MagRef550"] = np.array(
                        [mh, 0.0, mag[i][2]]) if rf == "NED" \
                        else np.array([0.0, mh, mag[i][2]])
                R = quat_to_rot(q)
                g_pred = R @ g_nav
                m_pred = R @ f["MagRef550"]
                mp = m_pred - (m_pred @ g_pred) * g_pred
                mm = mag[i] - (mag[i] @ g_pred) * g_pred
                if np.linalg.norm(mp) > 1e-12 \
                        and np.linalg.norm(mm) > 1e-12:
                    theta = math.atan2(
                        float(np.cross(mp, mm) @ g_pred),
                        float(mp @ mm))
                    R = rot_axis(g_pred, gm * theta) @ R
                    q = rot_to_quat(R)
            parts.append(q.copy())
            rots.append(quat_to_rot(q))
        f["Q550"] = q
        if fmt == "Rotation matrix":
            orient = np.stack(rots, axis=2)
        else:
            orient = quat_struct(np.array(parts))
        return [orient, gyro.copy()]

    # ---------- imuSensor ----------
    def params_struct(kind):
        pairs = [
            ("MeasurementRange", np.array([[np.inf]])),
            ("Resolution", np.array([[0.0]])),
            ("ConstantBias", np.zeros((1, 3))),
            ("AxesMisalignment", 100.0 * np.eye(3)),
            ("NoiseDensity", np.zeros((1, 3))),
            ("BiasInstability", np.zeros((1, 3))),
            ("RandomWalk", np.zeros((1, 3))),
            ("NoiseType", "double-sided"),
            ("TemperatureBias", np.zeros((1, 3))),
            ("TemperatureScaleFactor", np.zeros((1, 3))),
        ]
        if kind == "gyro":
            pairs.append(("AccelerationBias", np.zeros((1, 3))))
        return struct_of(pairs)

    def imu_sensor(it, a):
        name = "imuSensor"
        rest = list(a)
        imu_type = "accel-gyro"
        rf = "NED"
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip().lower() in (
                    "accel-gyro", "accel-mag",
                    "accel-gyro-mag"):
            imu_type = text_of(rest[0]).strip().lower()
            rest = rest[1:]
        opts = name_value(name, rest, [
            "IMUType", "SampleRate", "Temperature",
            "MagneticField", "ReferenceFrame",
            "RandomStream", "Seed"]) if rest else {}
        if "IMUType" in opts:
            imu_type = text_arg(
                name, opts["IMUType"], "IMUType",
                ["accel-gyro", "accel-mag",
                 "accel-gyro-mag"]).lower()
        if "ReferenceFrame" in opts:
            rf = text_arg(name, opts["ReferenceFrame"],
                          "ReferenceFrame", ["NED", "ENU"])
        sr = scalar_of(name, opts["SampleRate"], "SampleRate",
                       positive=True) \
            if "SampleRate" in opts else 100.0
        temp = scalar_of(name, opts["Temperature"],
                         "Temperature") \
            if "Temperature" in opts else 25.0
        mag_field = vec(name, opts["MagneticField"],
                        "MagneticField", 3) \
            if "MagneticField" in opts else np.array(
                [27.5550, -2.4169, -16.0849])
        stream = text_arg(name, opts["RandomStream"],
                          "RandomStream",
                          ["Global stream",
                           "mt19937ar with seed"]) \
            if "RandomStream" in opts else "Global stream"
        seed = scalar_of(name, opts["Seed"], "Seed",
                         nonnegative=True) \
            if "Seed" in opts else 67.0
        if seed != int(seed):
            err(name, "Seed صحیح نامنفی باشد")
        return struct_of([
            ("IMUType", imu_type),
            ("SampleRate", np.array([[sr]])),
            ("Temperature", np.array([[temp]])),
            ("MagneticField", mag_field.reshape(1, 3)),
            ("ReferenceFrame", rf),
            ("Accelerometer", params_struct("accel")),
            ("Gyroscope", params_struct("gyro")),
            ("Magnetometer", params_struct("mag")),
            ("RandomStream", stream),
            ("Seed", np.array([[seed]])),
            ("Rng550", None),
            (CLS, "imuSensor"),
        ])

    def apply_params(name, f, key, x, sr, temp, rng):
        pf = fields_of(f.get(key))
        if pf is None:
            return x
        mis = np.asarray(pf.get("AxesMisalignment",
                                100.0 * np.eye(3)),
                         dtype=float)
        if mis.size == 1:
            M = np.eye(3) * float(mis.ravel()[0]) / 100.0
        elif mis.size == 3:
            M = np.diag(mis.ravel() / 100.0)
        elif mis.shape == (3, 3):
            M = mis / 100.0
        else:
            err(name, "AxesMisalignment اسکالر یا سه‌عضوی یا "
                "3-by-3 باشد")
        bias = prop_vec(name, pf, "ConstantBias",
                        np.zeros(3))
        tbias = prop_vec(name, pf, "TemperatureBias",
                         np.zeros(3))
        tsf = prop_vec(name, pf, "TemperatureScaleFactor",
                       np.zeros(3))
        y = x @ M.T + bias + tbias * (temp - 25.0)
        y = y * (1.0 + tsf / 100.0 * (temp - 25.0))
        nd = prop_vec(name, pf, "NoiseDensity", np.zeros(3))
        if np.any(nd < 0):
            err(name, "NoiseDensity نامنفی باشد")
        if np.any(nd > 0):
            y = y + rng.randn(*y.shape) \
                * (nd * math.sqrt(sr))
        rng_range = pf.get("MeasurementRange", np.inf)
        rng_range = float(np.asarray(rng_range,
                                     dtype=float).ravel()[0]) \
            if not isinstance(rng_range, (int, float)) \
            else float(rng_range)
        if rng_range <= 0:
            err(name, "MeasurementRange مثبت باشد")
        if np.isfinite(rng_range):
            y = np.clip(y, -rng_range, rng_range)
        res = prop_scalar(name, pf, "Resolution", 0.0)
        if res < 0:
            err(name, "Resolution نامنفی باشد")
        if res > 0:
            y = np.round(y / res) * res
        return y

    def step_imu(f, a):
        name = "imuSensor"
        if len(a) not in (2, 3):
            err(name, "step550(IMU,acc,angVel[,orientation]) "
                "می‌خواهد")
        acc = rows3(name, a[0], "acc")
        ang = rows3(name, a[1], "angVel")
        n = acc.shape[0]
        if ang.shape[0] != n:
            err(name, "شمار نمونه‌ها یکسان باشد")
        rots = orientation_rots(name, a[2], n) \
            if len(a) == 3 else [np.eye(3)] * n
        rf = prop_text(name, f, "ReferenceFrame", "NED",
                       ["NED", "ENU"])
        sr = prop_scalar(name, f, "SampleRate", 100.0)
        temp = prop_scalar(name, f, "Temperature", 25.0)
        imu_type = prop_text(name, f, "IMUType", "accel-gyro",
                             ["accel-gyro", "accel-mag",
                              "accel-gyro-mag"]).lower()
        g_nav = np.array([0.0, 0.0, G]) if rf == "NED" \
            else np.array([0.0, 0.0, -G])
        mag_field = prop_vec(name, f, "MagneticField",
                             np.array([27.5550, -2.4169,
                                       -16.0849]))
        rng = rng_of(f)
        acc_body = np.array([R @ (g_nav - acc[i])
                             for i, R in enumerate(rots)])
        outs = [apply_params(name, f, "Accelerometer",
                             acc_body, sr, temp, rng)]
        if "gyro" in imu_type:
            gyro_body = np.array([R @ ang[i]
                                  for i, R in enumerate(rots)])
            pf = fields_of(f.get("Gyroscope"))
            if pf is not None and "AccelerationBias" in pf:
                ab = prop_vec(name, pf, "AccelerationBias",
                              np.zeros(3))
                gyro_body = gyro_body + acc_body * ab
            outs.append(apply_params(name, f, "Gyroscope",
                                     gyro_body, sr, temp,
                                     rng))
        if "mag" in imu_type:
            mag_body = np.array([R @ mag_field
                                 for R in rots])
            outs.append(apply_params(name, f, "Magnetometer",
                                     mag_body, sr, temp,
                                     rng))
        return outs

    # ---------- gpsSensor ----------
    WGS_A = 6378137.0
    WGS_F = 1.0 / 298.257223563

    def local_to_lla(ref, north, east, up):
        lat0 = math.radians(ref[0])
        e2 = WGS_F * (2 - WGS_F)
        s = math.sin(lat0)
        M = WGS_A * (1 - e2) / (1 - e2 * s * s) ** 1.5
        N = WGS_A / math.sqrt(1 - e2 * s * s)
        lat = ref[0] + math.degrees(north / (M + ref[2]))
        lon = ref[1] + math.degrees(
            east / ((N + ref[2]) * math.cos(lat0)))
        return np.array([lat, lon, ref[2] + up])

    def gps_sensor(it, a):
        name = "gpsSensor"
        opts = name_value(name, list(a), [
            "SampleRate", "ReferenceLocation",
            "PositionInputFormat", "ReferenceFrame",
            "HorizontalPositionAccuracy",
            "VerticalPositionAccuracy", "VelocityAccuracy",
            "DecayFactor", "RandomStream", "Seed"]) \
            if a else {}
        rf = text_arg(name, opts["ReferenceFrame"],
                      "ReferenceFrame", ["NED", "ENU"]) \
            if "ReferenceFrame" in opts else "NED"
        sr = scalar_of(name, opts["SampleRate"], "SampleRate",
                       positive=True) \
            if "SampleRate" in opts else 1.0
        ref = vec(name, opts["ReferenceLocation"],
                  "ReferenceLocation", 3) \
            if "ReferenceLocation" in opts else np.zeros(3)
        fmt = text_arg(name, opts["PositionInputFormat"],
                       "PositionInputFormat",
                       ["Local", "Geodetic"]) \
            if "PositionInputFormat" in opts else "Local"
        vals = {}
        for key, default in (
                ("HorizontalPositionAccuracy", 1.6),
                ("VerticalPositionAccuracy", 3.0),
                ("VelocityAccuracy", 0.1)):
            vals[key] = scalar_of(name, opts[key], key,
                                  nonnegative=True) \
                if key in opts else default
        decay = scalar_of(name, opts["DecayFactor"],
                          "DecayFactor") \
            if "DecayFactor" in opts else 0.999
        if not 0.0 <= decay <= 1.0:
            err(name, "DecayFactor در [0,1] باشد")
        stream = text_arg(name, opts["RandomStream"],
                          "RandomStream",
                          ["Global stream",
                           "mt19937ar with seed"]) \
            if "RandomStream" in opts else "Global stream"
        seed = scalar_of(name, opts["Seed"], "Seed",
                         nonnegative=True) \
            if "Seed" in opts else 67.0
        if seed != int(seed):
            err(name, "Seed صحیح نامنفی باشد")
        return struct_of([
            ("SampleRate", np.array([[sr]])),
            ("ReferenceLocation", ref.reshape(1, 3)),
            ("PositionInputFormat", fmt),
            ("ReferenceFrame", rf),
            ("HorizontalPositionAccuracy",
             np.array([[vals["HorizontalPositionAccuracy"]]])),
            ("VerticalPositionAccuracy",
             np.array([[vals["VerticalPositionAccuracy"]]])),
            ("VelocityAccuracy",
             np.array([[vals["VelocityAccuracy"]]])),
            ("DecayFactor", np.array([[decay]])),
            ("RandomStream", stream),
            ("Seed", np.array([[seed]])),
            ("Rng550", None),
            ("Err550", np.zeros(3)),
            (CLS, "gpsSensor"),
        ])

    def step_gps(f, a):
        name = "gpsSensor"
        if len(a) != 2:
            err(name, "step550(GPS,truePosition,"
                "trueVelocity) می‌خواهد")
        pos = rows3(name, a[0], "truePosition")
        vel = rows3(name, a[1], "trueVelocity")
        n = pos.shape[0]
        if vel.shape[0] != n:
            err(name, "شمار نمونه‌ها یکسان باشد")
        rf = prop_text(name, f, "ReferenceFrame", "NED",
                       ["NED", "ENU"])
        fmt = prop_text(name, f, "PositionInputFormat",
                        "Local", ["Local", "Geodetic"])
        ref = prop_vec(name, f, "ReferenceLocation",
                       np.zeros(3))
        h_acc = prop_scalar(name, f,
                            "HorizontalPositionAccuracy", 1.6)
        v_acc = prop_scalar(name, f,
                            "VerticalPositionAccuracy", 3.0)
        vel_acc = prop_scalar(name, f, "VelocityAccuracy",
                              0.1)
        decay = prop_scalar(name, f, "DecayFactor", 0.999)
        if min(h_acc, v_acc, vel_acc) < 0:
            err(name, "دقت‌ها نامنفی باشند")
        if not 0.0 <= decay <= 1.0:
            err(name, "DecayFactor در [0,1] باشد")
        rng = rng_of(f)
        err_state = np.asarray(f.get("Err550", np.zeros(3)),
                               dtype=float).ravel()
        sigma = np.array([h_acc, h_acc, v_acc])
        out_pos = []
        out_vel = []
        for i in range(n):
            err_state = decay * err_state \
                + math.sqrt(max(0.0, 1 - decay ** 2)) \
                * sigma * rng.randn(3)
            if fmt == "Geodetic":
                lla = local_to_lla(pos[i], err_state[0],
                                   err_state[1], err_state[2])
            else:
                if rf == "NED":
                    north, east, up = pos[i][0], pos[i][1], \
                        -pos[i][2]
                else:
                    east, north, up = pos[i][0], pos[i][1], \
                        pos[i][2]
                lla = local_to_lla(
                    ref, north + err_state[0],
                    east + err_state[1], up + err_state[2])
            out_pos.append(lla)
            out_vel.append(vel[i] + vel_acc * rng.randn(3))
        f["Err550"] = err_state
        out_pos = np.array(out_pos)
        out_vel = np.array(out_vel)
        if rf == "NED":
            vn, ve = out_vel[:, 0], out_vel[:, 1]
        else:
            ve, vn = out_vel[:, 0], out_vel[:, 1]
        ground = np.hypot(vn, ve).reshape(-1, 1)
        course = np.degrees(np.arctan2(ve, vn)) % 360.0
        course = np.where(course == 0.0, 360.0,
                          course).reshape(-1, 1)
        return [out_pos, out_vel, ground, course]

    # ---------- insSensor ----------
    def ins_sensor(it, a):
        name = "insSensor"
        opts = name_value(name, list(a), [
            "MountingLocation", "RollAccuracy",
            "PitchAccuracy", "YawAccuracy",
            "PositionAccuracy", "VelocityAccuracy",
            "AccelerationAccuracy",
            "AngularVelocityAccuracy", "TimeInput",
            "HasGNSSFix", "PositionErrorFactor",
            "RandomStream", "Seed"]) if a else {}
        mount = vec(name, opts["MountingLocation"],
                    "MountingLocation", 3) \
            if "MountingLocation" in opts else np.zeros(3)
        vals = {}
        for key, default in (
                ("RollAccuracy", 0.2), ("PitchAccuracy", 0.2),
                ("YawAccuracy", 1.0),
                ("VelocityAccuracy", 0.05),
                ("AccelerationAccuracy", 0.0),
                ("AngularVelocityAccuracy", 0.0)):
            vals[key] = scalar_of(name, opts[key], key,
                                  nonnegative=True) \
                if key in opts else default

        def vec3_opt(key, default):
            if key not in opts:
                return np.array(default, dtype=float)
            v = vec(name, opts[key], key)
            if v.size == 1:
                v = np.repeat(v, 3)
            elif v.size != 3:
                err(name, f"{key} اسکالر یا سه‌عضوی باشد")
            if np.any(v < 0):
                err(name, f"{key} نامنفی باشد")
            return v

        pa = vec3_opt("PositionAccuracy", [1, 1, 1])
        pef = vec3_opt("PositionErrorFactor", [0, 0, 0])
        time_input = bool_of(name, opts["TimeInput"],
                             "TimeInput") \
            if "TimeInput" in opts else False
        has_fix = bool_of(name, opts["HasGNSSFix"],
                          "HasGNSSFix") \
            if "HasGNSSFix" in opts else True
        stream = text_arg(name, opts["RandomStream"],
                          "RandomStream",
                          ["Global stream",
                           "mt19937ar with seed"]) \
            if "RandomStream" in opts else "Global stream"
        seed = scalar_of(name, opts["Seed"], "Seed",
                         nonnegative=True) \
            if "Seed" in opts else 67.0
        if seed != int(seed):
            err(name, "Seed صحیح نامنفی باشد")
        return struct_of([
            ("MountingLocation", mount.reshape(1, 3)),
            ("RollAccuracy", np.array([[vals["RollAccuracy"]]])),
            ("PitchAccuracy",
             np.array([[vals["PitchAccuracy"]]])),
            ("YawAccuracy", np.array([[vals["YawAccuracy"]]])),
            ("PositionAccuracy", pa.reshape(1, 3)),
            ("VelocityAccuracy",
             np.array([[vals["VelocityAccuracy"]]])),
            ("AccelerationAccuracy",
             np.array([[vals["AccelerationAccuracy"]]])),
            ("AngularVelocityAccuracy",
             np.array([[vals["AngularVelocityAccuracy"]]])),
            ("TimeInput", np.array([[time_input]])),
            ("HasGNSSFix", np.array([[has_fix]])),
            ("PositionErrorFactor", pef.reshape(1, 3)),
            ("RandomStream", stream),
            ("Seed", np.array([[seed]])),
            ("Rng550", None),
            (CLS, "insSensor"),
        ])

    def rpy_to_rot(rpy_deg):
        r, p, y = np.radians(rpy_deg)
        Rx = np.array([[1, 0, 0],
                       [0, math.cos(r), -math.sin(r)],
                       [0, math.sin(r), math.cos(r)]])
        Ry = np.array([[math.cos(p), 0, math.sin(p)],
                       [0, 1, 0],
                       [-math.sin(p), 0, math.cos(p)]])
        Rz = np.array([[math.cos(y), -math.sin(y), 0],
                       [math.sin(y), math.cos(y), 0],
                       [0, 0, 1]])
        # frame rotation nav->body is the transpose of the
        # body->nav ZYX (yaw-pitch-roll) rotation
        return (Rz @ Ry @ Rx).T

    def rot_to_rpy(R):
        B = R.T
        pitch = math.asin(float(np.clip(-B[2, 0], -1, 1)))
        roll = math.atan2(B[2, 1], B[2, 2])
        yaw = math.atan2(B[1, 0], B[0, 0])
        return np.degrees([roll, pitch, yaw])

    def step_ins_sensor(f, a):
        name = "insSensor"
        if len(a) not in (1, 2):
            err(name, "step550(INS,gTruth[,simTime]) "
                "می‌خواهد")
        gt = fields_of(a[0])
        if gt is None:
            err(name, "gTruth ساختار باشد")
        for key in ("Position", "Velocity", "Orientation"):
            if key not in gt:
                err(name, f"gTruth میدان {key} داشته باشد")
        pos = rows3(name, gt["Position"], "Position")
        vel = rows3(name, gt["Velocity"], "Velocity")
        n = pos.shape[0]
        if vel.shape[0] != n:
            err(name, "شمار نمونه‌ها یکسان باشد")
        orient_in = gt["Orientation"]
        of = fields_of(orient_in)
        if of is not None and of.get("Type") == "quaternion":
            rots = orientation_rots(name, orient_in, n)
            fmt = "quaternion"
        else:
            arr = as_array(orient_in)
            if isinstance(arr, np.ndarray) and arr.ndim == 3:
                rots = orientation_rots(name, orient_in, n)
                fmt = "rotmat"
            else:
                rpy = rows3(name, orient_in, "Orientation")
                if rpy.shape[0] != n:
                    err(name, "شمار نمونه‌ها یکسان باشد")
                rots = [rpy_to_rot(r) for r in rpy]
                fmt = "rpy"
        time_input = prop_bool(name, f, "TimeInput", False)
        sim_time = 0.0
        if len(a) == 2:
            if not time_input:
                err(name, "simTime فقط با TimeInput درست است")
            sim_time = scalar_of(name, a[1], "simTime",
                                 nonnegative=True)
        elif time_input:
            err(name, "با TimeInput درست simTime لازم است")
        rng = rng_of(f)
        mount = prop_vec(name, f, "MountingLocation",
                         np.zeros(3))

        def prop_vec3(key, default):
            v = np.asarray(f.get(key, default), dtype=float)
            if v.size == 1:
                return np.repeat(v.ravel(), 3)
            return prop_vec(name, f, key, default)

        pa = prop_vec3("PositionAccuracy", np.ones(3))
        pef = prop_vec3("PositionErrorFactor", np.zeros(3))
        has_fix = prop_bool(name, f, "HasGNSSFix", True)
        drift = np.zeros(3) if has_fix \
            else 0.5 * pef * sim_time ** 2
        out_pos = np.array([
            pos[i] + rots[i].T @ mount + drift
            + pa * rng.randn(3) for i in range(n)])
        va = prop_scalar(name, f, "VelocityAccuracy", 0.05)
        out_vel = vel + va * rng.randn(n, 3)
        sig = np.radians([
            prop_scalar(name, f, "RollAccuracy", 0.2),
            prop_scalar(name, f, "PitchAccuracy", 0.2),
            prop_scalar(name, f, "YawAccuracy", 1.0)])
        out_rots = []
        for i in range(n):
            noise = sig * rng.randn(3)
            dR = rot_axis([0, 0, 1], noise[2]) \
                @ rot_axis([0, 1, 0], noise[1]) \
                @ rot_axis([1, 0, 0], noise[0])
            out_rots.append(dR @ rots[i])
        if fmt == "quaternion":
            orient_out = quat_struct(np.array(
                [rot_to_quat(R) for R in out_rots]))
        elif fmt == "rotmat":
            orient_out = np.stack(out_rots, axis=2)
        else:
            orient_out = np.array([rot_to_rpy(R)
                                   for R in out_rots])
        pairs = [("Position", out_pos),
                 ("Velocity", out_vel),
                 ("Orientation", orient_out)]
        if "Acceleration" in gt:
            acc = rows3(name, gt["Acceleration"],
                        "Acceleration")
            if acc.shape[0] != n:
                err(name, "شمار نمونه‌ها یکسان باشد")
            aa = prop_scalar(name, f, "AccelerationAccuracy",
                             0.0)
            pairs.append(("Acceleration",
                          acc + aa * rng.randn(n, 3)))
        if "AngularVelocity" in gt:
            av = rows3(name, gt["AngularVelocity"],
                       "AngularVelocity")
            if av.shape[0] != n:
                err(name, "شمار نمونه‌ها یکسان باشد")
            aa = prop_scalar(name, f,
                             "AngularVelocityAccuracy", 0.0)
            pairs.append(("AngularVelocity",
                          av + aa * rng.randn(n, 3)))
        return [struct_of(pairs)]

    # ---------- insEKF family ----------
    SENSOR_KINDS = {
        "insAccelerometer": "Accelerometer",
        "insGyroscope": "Gyroscope",
        "insMagnetometer": "Magnetometer",
        "insGPS": "GPS",
    }

    def make_sensor(kind):
        def ctor(it, a):
            opts = name_value(kind, list(a), [
                "ReferenceLocation", "MagneticField"]) \
                if a else {}
            pairs = [("Type", kind)]
            if kind == "insGPS":
                ref = vec(kind, opts["ReferenceLocation"],
                          "ReferenceLocation", 3) \
                    if "ReferenceLocation" in opts \
                    else np.zeros(3)
                pairs.append(("ReferenceLocation",
                              ref.reshape(1, 3)))
            if kind == "insMagnetometer":
                mf = vec(kind, opts["MagneticField"],
                         "MagneticField", 3) \
                    if "MagneticField" in opts else np.array(
                        [27.5550, -2.4169, -16.0849])
                pairs.append(("MagneticField",
                              mf.reshape(1, 3)))
            pairs.append((CLS, kind))
            return struct_of(pairs)
        return ctor

    def make_motion(kind):
        def ctor(it, a):
            if a:
                err(kind, f"{kind}() بی‌آرگومان است")
            return struct_of([("Type", kind), (CLS, kind)])
        return ctor

    def ins_options(it, a):
        name = "insOptions"
        opts = name_value(name, list(a), ["ReferenceFrame"]) \
            if a else {}
        rf = text_arg(name, opts["ReferenceFrame"],
                      "ReferenceFrame", ["NED", "ENU"]) \
            if "ReferenceFrame" in opts else "NED"
        return struct_of([("ReferenceFrame", rf),
                          (CLS, "insOptions")])

    def ekf_layout(f):
        return f["Layout550"]

    def ins_ekf(it, a):
        name = "insEKF"
        sensors = []
        motion = None
        rf = "NED"
        for arg in a:
            cls = cls_of(arg)
            if cls in SENSOR_KINDS:
                sensors.append(arg)
            elif cls in ("insMotionOrientation",
                         "insMotionPose"):
                if motion is not None:
                    err(name, "یک مدل حرکت بیشتر نباشد")
                motion = arg
            elif cls == "insOptions":
                rf = prop_text(name, fields_of(arg),
                               "ReferenceFrame", "NED",
                               ["NED", "ENU"])
            else:
                err(name, "آرگومان حسگر ins* یا مدل حرکت یا "
                    "insOptions باشد")
        if not sensors:
            sensors = [make_sensor("insAccelerometer")(it, []),
                       make_sensor("insGyroscope")(it, [])]
        kinds = [SENSOR_KINDS[cls_of(s)] for s in sensors]
        if motion is None:
            motion_kind = "insMotionPose" if "GPS" in kinds \
                else "insMotionOrientation"
            motion = make_motion(motion_kind)(it, [])
        else:
            motion_kind = cls_of(motion)
        layout = [("Orientation", 4), ("AngularVelocity", 3)]
        if motion_kind == "insMotionPose":
            layout += [("Position", 3), ("Velocity", 3),
                       ("Acceleration", 3)]
        for kind, part in (("Accelerometer",
                            "Accelerometer_Bias"),
                           ("Gyroscope", "Gyroscope_Bias"),
                           ("Magnetometer",
                            "Magnetometer_Bias")):
            if kind in kinds:
                layout.append((part, 3))
        n_state = sum(s for _, s in layout)
        state = np.zeros((n_state, 1))
        state[0, 0] = 1.0
        p0 = {"Orientation": 0.01, "AngularVelocity": 1e-4,
              "Position": 10000.0, "Velocity": 0.01,
              "Acceleration": 1e-4}
        q0 = {"Orientation": 1e-10, "AngularVelocity": 1e-8,
              "Position": 1e-10, "Velocity": 1e-10,
              "Acceleration": 1e-8}
        cov_diag = []
        proc_diag = []
        for part, size in layout:
            cov_diag += [p0.get(part, 1e-4)] * size
            proc_diag += [q0.get(part, 1e-12)] * size
        cov = np.diag(cov_diag)
        proc = np.diag(proc_diag)
        names = []
        seen = {}
        for kind in kinds:
            seen[kind] = seen.get(kind, 0) + 1
            names.append(kind if seen[kind] == 1
                         else f"{kind}_{seen[kind] - 1}")
        return struct_of([
            ("State", state),
            ("StateCovariance", cov),
            ("AdditiveProcessNoise", proc),
            ("MotionModel", motion),
            ("Sensors", CellArray([list(sensors)])),
            ("SensorNames", CellArray([names])),
            ("ReferenceFrame", rf),
            ("Layout550", layout),
            ("Kinds550", kinds),
            (CLS, "insEKF"),
        ])

    def ekf_parts(f):
        out = {}
        start = 0
        for part, size in ekf_layout(f):
            out[part] = list(range(start, start + size))
            start += size
        return out

    def ekf_state(name, f):
        n_state = sum(s for _, s in ekf_layout(f))
        x = vec(name, f.get("State"), "State", n_state).copy()
        nq = np.linalg.norm(x[:4])
        if nq == 0:
            err(name, "بخش Orientation حالت صفر نباشد")
        x[:4] = x[:4] / nq
        if x[0] < 0:
            x[:4] = -x[:4]
        P = arr_of(name, f.get("StateCovariance"),
                   "StateCovariance")
        if P.shape != (n_state, n_state):
            err(name, "StateCovariance هم‌اندازهٔ State باشد")
        return x, (P + P.T) / 2

    def ekf_sync(f, x, P):
        x = x.copy()
        nq = np.linalg.norm(x[:4])
        if nq > 0:
            x[:4] = x[:4] / nq
        if x[0] < 0:
            x[:4] = -x[:4]
        f["State"] = x.reshape(-1, 1)
        f["StateCovariance"] = (P + P.T) / 2

    def ekf_transition(f, x, dt):
        parts = ekf_parts(f)
        y = x.copy()
        w = x[parts["AngularVelocity"]]
        ang = np.linalg.norm(w) * dt
        if ang > 0:
            dq = np.concatenate(
                [[math.cos(ang / 2)],
                 -math.sin(ang / 2) * w / np.linalg.norm(w)])
            y[:4] = quat_mul(dq, x[:4])
        y[:4] = y[:4] / np.linalg.norm(y[:4])
        if "Position" in parts:
            pos = x[parts["Position"]]
            vel = x[parts["Velocity"]]
            acc = x[parts["Acceleration"]]
            y[parts["Position"]] = pos + vel * dt \
                + 0.5 * acc * dt ** 2
            y[parts["Velocity"]] = vel + acc * dt
        return y

    def numeric_jacobian(fun, x):
        f0 = fun(x)
        J = np.zeros((f0.size, x.size))
        for j in range(x.size):
            h = 1e-6 * max(1.0, abs(x[j]))
            xp = x.copy()
            xp[j] += h
            xm = x.copy()
            xm[j] -= h
            J[:, j] = (fun(xp) - fun(xm)) / (2 * h)
        return J

    def predict_ekf(f, dt):
        name = "insEKF"
        if dt < 0:
            err(name, "dt نامنفی باشد")
        x, P = ekf_state(name, f)
        y = ekf_transition(f, x, dt)
        F = numeric_jacobian(
            lambda v: ekf_transition(f, v, dt), x)
        Q = arr_of(name, f.get("AdditiveProcessNoise"),
                   "AdditiveProcessNoise")
        if Q.shape != P.shape:
            err(name, "AdditiveProcessNoise هم‌اندازهٔ "
                "State باشد")
        ekf_sync(f, y, F @ P @ F.T + Q * dt)
        return np.zeros((0, 0))

    def ekf_measurement(f, sensor, x):
        parts = ekf_parts(f)
        rf = prop_text("insEKF", f, "ReferenceFrame", "NED",
                       ["NED", "ENU"])
        kind = SENSOR_KINDS[cls_of(sensor)]
        R = quat_to_rot(x[:4])
        if kind == "Accelerometer":
            g_nav = np.array([0.0, 0.0, G]) if rf == "NED" \
                else np.array([0.0, 0.0, -G])
            a_nav = x[parts["Acceleration"]] \
                if "Acceleration" in parts else np.zeros(3)
            bias = x[parts["Accelerometer_Bias"]] \
                if "Accelerometer_Bias" in parts \
                else np.zeros(3)
            return R @ (g_nav - a_nav) + bias
        if kind == "Gyroscope":
            bias = x[parts["Gyroscope_Bias"]] \
                if "Gyroscope_Bias" in parts else np.zeros(3)
            return x[parts["AngularVelocity"]] + bias
        if kind == "Magnetometer":
            sf = fields_of(sensor)
            mf = prop_vec("insMagnetometer", sf,
                          "MagneticField",
                          np.array([27.5550, -2.4169,
                                    -16.0849]))
            bias = x[parts["Magnetometer_Bias"]] \
                if "Magnetometer_Bias" in parts \
                else np.zeros(3)
            return R @ mf + bias
        if kind == "GPS":
            if "Position" not in parts:
                err("fuse", "GPS مدل حرکت insMotionPose "
                    "می‌خواهد")
            sf = fields_of(sensor)
            ref = prop_vec("insGPS", sf, "ReferenceLocation",
                           np.zeros(3))
            pos = x[parts["Position"]]
            if rf == "NED":
                north, east, up = pos[0], pos[1], -pos[2]
            else:
                east, north, up = pos[0], pos[1], pos[2]
            return local_to_lla(ref, north, east, up)
        err("fuse", "حسگر ناشناخته است")

    def fuse(it, a):
        name = "fuse"
        if len(a) != 4 or cls_of(a[0]) != "insEKF":
            err(name, "fuse(filt,sensor,measurement,noise) "
                "می‌خواهد")
        f = fields_of(a[0])
        sensor = a[1]
        if cls_of(sensor) not in SENSOR_KINDS:
            err(name, "sensor حسگر ins* باشد")
        kind = SENSOR_KINDS[cls_of(sensor)]
        if kind not in f["Kinds550"]:
            err(name, "حسگر در ساخت فیلتر نبوده است")
        meas = vec(name, a[2], "measurement", 3)
        noise = arr_of(name, a[3], "noise")
        if noise.size == 1:
            R = np.eye(3) * float(noise.ravel()[0])
        elif noise.shape == (3, 3):
            R = (noise + noise.T) / 2
        else:
            err(name, "noise اسکالر یا 3-by-3 باشد")
        if np.min(np.linalg.eigvalsh(R)) < 0:
            err(name, "noise نیمه‌معین مثبت باشد")
        x, P = ekf_state(name, f)
        h = ekf_measurement(f, sensor, x)
        H = numeric_jacobian(
            lambda v: ekf_measurement(f, sensor, v), x)
        S = H @ P @ H.T + R
        K = np.linalg.solve(S.T, (P @ H.T).T).T
        x_new = x + K @ (meas - h)
        I_KH = np.eye(x.size) - K @ H
        P_new = I_KH @ P @ I_KH.T + K @ R @ K.T
        ekf_sync(f, x_new, P_new)
        return np.zeros((0, 0))

    def stateparts(it, a):
        name = "stateparts"
        if len(a) not in (2, 3) or cls_of(a[0]) != "insEKF":
            err(name, "stateparts(filt,part[,value]) "
                "می‌خواهد")
        f = fields_of(a[0])
        parts = ekf_parts(f)
        part = text_arg(name, a[1], "part", list(parts))
        idx = parts[part]
        x, P = ekf_state(name, f)
        if len(a) == 3:
            x[idx] = vec(name, a[2], "value", len(idx))
            ekf_sync(f, x, P)
            return np.zeros((0, 0))
        return x[idx].reshape(-1, 1)

    def stateinfo(it, a):
        name = "stateinfo"
        if len(a) != 1 or cls_of(a[0]) != "insEKF":
            err(name, "stateinfo(filt) می‌خواهد")
        parts = ekf_parts(fields_of(a[0]))
        return struct_of([
            (part, np.array([[i + 1 for i in idx]],
                            dtype=float))
            for part, idx in parts.items()])

    # ---------- step550 dispatch ----------
    def step550(it, a):
        name = "step550"
        if not a:
            err(name, "step550(obj,...) می‌خواهد")
        cls = cls_of(a[0])
        f = fields_of(a[0])
        if cls == "complementaryFilter":
            return multi_out(it, step_complementary(f, a[1:]))
        if cls == "imuSensor":
            return multi_out(it, step_imu(f, a[1:]))
        if cls == "gpsSensor":
            return multi_out(it, step_gps(f, a[1:]))
        if cls == "insSensor":
            return multi_out(it, step_ins_sensor(f, a[1:]))
        if cls == "insEKF":
            if len(a) != 2:
                err(name, "step550(filt,dt) پیش‌بینی insEKF "
                    "است")
            return predict_ekf(
                f, scalar_of(name, a[1], "dt",
                             nonnegative=True))
        err(name, "شیء همجوشی حسگر گام ۵۵۰ باشد")

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("insEKF", ins_ekf,
        "filter = insEKF()\n"
        "فیلتر کالمن گستردهٔ ناوبری اینرسی؛ پیش‌فرض "
        "شتاب‌سنج و ژیروسکوپ با حرکت جهت‌تنها و State "
        "سیزده‌عضوی. fuse(filter,sensor,meas,noise) و "
        "stateparts و stateinfo؛ پیش‌بینی با "
        "step550(filter,dt).\n"
        "مثال: filt = insEKF(); step550(filt,0.01); "
        "s = filt.State(1)")
    for _kind in ("insAccelerometer", "insGyroscope",
                  "insMagnetometer", "insGPS"):
        reg(_kind, make_sensor(_kind),
            f"sensor = {_kind}()\n"
            "مدل حسگر insEKF.\n"
            f"مثال: sensor = {_kind}(); "
            "filt = insEKF(sensor); s = filt.State(1)")
    for _kind in ("insMotionOrientation", "insMotionPose"):
        reg(_kind, make_motion(_kind),
            f"model = {_kind}()\n"
            "مدل حرکت insEKF.\n"
            f"مثال: filt = insEKF({_kind}()); "
            "s = filt.State(1)")
    reg("insOptions", ins_options,
        "options = insOptions('ReferenceFrame','ENU')\n"
        "گزینه‌های insEKF.\n"
        "مثال: filt = insEKF(insOptions('ReferenceFrame',"
        "'ENU')); s = filt.State(1)")
    reg("fuse", fuse,
        "fuse(filter,sensor,measurement,noise)\n"
        "همجوشی اندازه‌گیری حسگر ins* در insEKF؛ noise "
        "اسکالر واریانس قطری است.\n"
        "مثال: accel = insAccelerometer(); "
        "filt = insEKF(accel); "
        "fuse(filt,accel,[0 0 9.81],0.01); "
        "s = filt.State(1)")
    reg("stateparts", stateparts,
        "value = stateparts(filter,part)\n"
        "خواندن یا نشاندن بخش حالت insEKF.\n"
        "مثال: filt = insEKF(); "
        "o = stateparts(filt,'Orientation'); s = o(1)")
    reg("stateinfo", stateinfo,
        "info = stateinfo(filter)\n"
        "شاخص بخش‌های حالت insEKF.\n"
        "مثال: filt = insEKF(); info = stateinfo(filt); "
        "s = info.Orientation(1)")
    reg("gpsSensor", gps_sensor,
        "GPS = gpsSensor('ReferenceLocation',refLoc)\n"
        "مدل گیرندهٔ GPS؛ SampleRate پیش‌فرض 1 و "
        "HorizontalPositionAccuracy پیش‌فرض 1.6 و "
        "DecayFactor پیش‌فرض 0.999. اجرا با "
        "[position,velocity,groundspeed,course] = "
        "step550(GPS,truePosition,trueVelocity).\n"
        "مثال: gps = gpsSensor('HorizontalPositionAccuracy',"
        "0,'VerticalPositionAccuracy',0,"
        "'VelocityAccuracy',0); "
        "pos = step550(gps,[0 0 0],[0 0 0]); s = pos(1)")
    reg("imuSensor", imu_sensor,
        "IMU = imuSensor('accel-gyro')\n"
        "مدل IMU؛ SampleRate پیش‌فرض 100 و گرانش NED "
        "[0 0 9.81]. اجرا با [accel,gyro] = "
        "step550(IMU,acc,angVel[,orientation]).\n"
        "مثال: imu = imuSensor(); "
        "[a,g] = step550(imu,[0 0 0],[0 0 0]); s = a(3)")
    reg("insSensor", ins_sensor,
        "INS = insSensor()\n"
        "مدل INS/GNSS؛ RollAccuracy و PitchAccuracy "
        "پیش‌فرض 0.2 درجه و PositionAccuracy پیش‌فرض "
        "[1 1 1]. اجرا با measurement = "
        "step550(INS,gTruth).\n"
        "مثال: ins = insSensor('RollAccuracy',0,"
        "'PitchAccuracy',0,'YawAccuracy',0,"
        "'PositionAccuracy',0,'VelocityAccuracy',0); "
        "m = step550(ins,struct('Position',[0 0 0],"
        "'Velocity',[0 0 0],'Orientation',[0 0 0])); "
        "s = m.Position(1)")
    reg("complementaryFilter", complementary_filter,
        "FUSE = complementaryFilter('SampleRate',Fs)\n"
        "فیلتر مکمل جهت؛ بهره‌های شتاب‌سنج و مغناطیس‌سنج "
        "در [0,1] و گرانش 9.81. اجرا با "
        "[orientation,angularVelocity] = "
        "step550(FUSE,accel,gyro,mag).\n"
        "مثال: fuseObj = complementaryFilter('SampleRate',"
        "100,'HasMagnetometer',false); "
        "[q,w] = step550(fuseObj,[0 0 9.81],[0 0 0]); "
        "s = q.Parts(1)")
    reg("step550", step550,
        "step550(obj,...)\n"
        "اجرای داخلی شیء سیستمی همجوشی حسگر گام ۵۵۰؛ "
        "نام داخلی خانه است، نه MATLAB.\n"
        "مثال: imu = imuSensor(); "
        "[a,g] = step550(imu,[0 0 0],[0 0 0]); s = a(3)",
        (-1, 4))
    return S
