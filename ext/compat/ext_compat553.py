# -*- coding: utf-8 -*-
"""گام ۵۵۳ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ INS/GPS/IMU
گام ۵۵۰.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: فهرست
Object Functions شیء insEKF (predict و fuse و residual و
correct و stateparts و statecovparts و stateinfo و
estimateStates و tune و copy و reset)؛ مثال insMagnetometer
با حالت سیزده‌عضوی و stateinfo شامل GeomagneticVector در
شاخص‌های 8 تا 10 و Magnetometer_Bias در 11 تا 13 و مقدار
بردار ژئومغناطیسی پس از fuse برابر
[27.5550 -2.4168 -16.0849]؛ مثال insEKF با
شتاب‌سنج و ژیروسکوپ و مغناطیس‌سنج و insMotionPose با
State بیست‌وهشت‌عضوی؛ Object Functions شیء سیستمی
complementaryFilter (step و release و reset و clone و
isLocked)؛ accelparams و gyroparams و magparams با
پیش‌فرض‌های MeasurementRange برابر Inf و Resolution
برابر 0 و ConstantBias و NoiseDensity برابر [0 0 0] و
AxesMisalignment برابر diag([100 100 100]) و
AccelerationBias ژیروسکوپ برابر [0 0 0] و مثال
imuSensor('SampleRate',Fs,'Accelerometer',params)؛
estimateStates با sensorData از گونهٔ timetable و ستون‌های
هم‌نام SensorNames و measurementNoise ساختاری و خروجی
timetable با ستون‌های هم‌نام بخش‌های حالت و خروجی دوم
هموارسازی RTS؛ tune با
tune(filter,measureNoise,sensorData,groundTruth[,config])
و میدان‌های AccelerometerNoise و GyroscopeNoise و
tunerconfig با StepForward پیش‌فرض 1.1 و StepBackward
پیش‌فرض 0.5 و MaxIterations پیش‌فرض 20 و ObjectiveLimit
پیش‌فرض 0.1 و FunctionTolerance پیش‌فرض 0؛ و Seed شیء
insSensor با پیش‌فرض 67. ثبت با glob خودکار ext_*.py
است و این ماژول پس از ext_fuzz550 بار می‌شود؛ overrideها
برای حالت‌های غیرهمجوشی به پیاده‌سازی پیشین واگذار
می‌کنند و mr.py دست نخورده است. شیءها struct نشانگردار
FusionClass550 گام ۵۵۰‌اند.

D1 نیمه: دیسپچ step(obj,...) برای چهار شیء سیستمی
(imuSensor و gpsSensor و insSensor و complementaryFilter)
نشست؛ فراخوانی مستقیم obj(...) در مفسر نمایه‌سازی است و
بدون تغییر mr.py ممکن نیست و پینش در نگهبان این گام است.
D2 پین می‌ماند: سازندهٔ بی‌پرانتز بدون تغییر mr.py ممکن
نیست.
D3 نیمه: predict و correct و residual و reset و copy
برای insEKF و reset و release و clone و isLocked برای
شیءهای سیستمی و class نشست. مانده: clone برای insEKF
سند ندارد و ساخته نشد (copy سند دارد)؛ امضای residual
به قیاس residual شیءهای insfilter است
(residual(filter,stateIndices,measurement,
measurementNoise)) و صفحهٔ خودش خوانده نشد.
D4 نیمه: estimateStates و tune و tunernoise و
tunerconfig ساخته شد؛ sensorData و groundTruth
timetable سند است و صورت ساختاری با میدان Time گسترش
برچسب‌خوردهٔ این پیاده‌سازی است؛ ستون Orientation خروجی
ماتریس N-by-4 عددی است نه timetable کواترنیونی؛ مقدار
آغازین tunernoise (یک برای هر حسگر) و فهرست پیش‌فرض
TunableParameters در صفحه‌های خوانده‌شده نیامد و انتخاب
این پیاده‌سازی است؛ tune فقط insEKF است و Cost سفارشی و
tunerCostFcnParam و createTunerCostTemplate ساخته نشد؛
حسگر و مدل حرکت سفارشی با ارث‌بری از
positioning.INSSensorModel ساخته نشد.
D5 نیمه: accelparams و gyroparams و magparams و صورت
imuSensor(..., 'Accelerometer',params) ساخته شد و
پارامترهای پیش‌فرض imuSensor کلاس درست دارند.
loadimupart (از R2026b) ساخته نشد: کاتالوگ قطعه‌های
سخت‌افزاری و مقدار پارامترهایش در دست نیست و حدس زده
نمی‌شود.
D6 نیمه: class و isa و isobject و fieldnames و
properties و disp برای شیءهای همجوشی درست شد و نام
مستعار جهش را می‌بیند (از گام ۵۵۰). مانده: حفاظت
ویژگی‌های فقط‌خواندنی و انتساب ویژگی از راه alias در
مفسر ممکن نیست.
D7 بسته: insMagnetometer حالت GeomagneticVector
سه‌عضوی با مقدار آغازین میدان پیش‌فرض
[27.5550 -2.4169 -16.0849] می‌افزاید؛ اندازه‌ها 13
(مغناطیس‌سنج تنها) و 28 (شتاب‌سنج و ژیروسکوپ و
مغناطیس‌سنج و insMotionPose) با سند می‌خواند و fuse
مغناطیس‌سنج بردار حالت را به کار می‌برد. کوواریانس و
نویز فرایند آغازین بخش تازه در سند نیامد و مقدار این
پیاده‌سازی است.
D8 جزئی: Seed شیء insSensor برابر 67 از سند وریفای شد.
پیش‌فرض‌های complementaryFilter و StateCovariance و
AdditiveProcessNoise آغازین insEKF در صفحه‌های خوانده‌شده
نیامد و برچسب‌خورده سر جایشان‌اند و حدس زده نشدند.
"""


def register(H):
    import copy as _copy
    import math

    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    cat = "ناوبری"
    CLS = "FusionClass550"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    SYSTEM_CLASSES = ("imuSensor", "gpsSensor", "insSensor",
                      "complementaryFilter")
    PARAM_CLASSES = ("accelparams", "gyroparams",
                     "magparams")
    FUSION_CLASSES = SYSTEM_CLASSES + PARAM_CLASSES + (
        "insEKF", "insAccelerometer", "insGyroscope",
        "insMagnetometer", "insGPS", "insMotionOrientation",
        "insMotionPose", "insOptions", "tunerconfig")
    GEOMAG_DEFAULT = np.array([27.5550, -2.4169, -16.0849])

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
        if text_of(v) is not None \
                or isinstance(v, (StructArray, CellArray)):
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

    def public_fields(v):
        f = fields_of(v)
        return [k for k in f
                if k != CLS and not k.endswith("550")
                and not k.endswith("553")]

    # ---------- quaternion helpers ----------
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

    # ---------- insEKF layout / state ----------
    def ekf_parts(f):
        out = {}
        start = 0
        for part, size in f["Layout550"]:
            out[part] = list(range(start, start + size))
            start += size
        return out

    def ekf_state(name, f):
        n_state = sum(s for _, s in f["Layout550"])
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
        x = np.array(x, dtype=float).copy()
        nq = np.linalg.norm(x[:4])
        if nq > 0:
            x[:4] = x[:4] / nq
        if x[0] < 0:
            x[:4] = -x[:4]
        f["State"] = x.reshape(-1, 1)
        f["StateCovariance"] = (P + P.T) / 2

    def sensor_names(f):
        cell = f.get("SensorNames")
        if isinstance(cell, CellArray) and cell.data:
            return list(cell.data[0])
        return list(f.get("Kinds550", []))

    def expand_geomag(obj):
        """D7: insMagnetometer adds GeomagneticVector."""
        f = fields_of(obj)
        if "Magnetometer" not in f.get("Kinds550", []):
            return obj
        layout = list(f["Layout550"])
        if any(p == "GeomagneticVector" for p, _ in layout):
            return obj
        pos = next(i for i, (p, _) in enumerate(layout)
                   if p == "Magnetometer_Bias")
        offset = sum(s for _, s in layout[:pos])
        initial = GEOMAG_DEFAULT
        sensors = f.get("Sensors")
        if isinstance(sensors, CellArray) and sensors.data:
            for s in sensors.data[0]:
                if cls_of(s) == "insMagnetometer":
                    sf = fields_of(s)
                    if "MagneticField" in sf:
                        initial = vec(
                            "insEKF", sf["MagneticField"],
                            "MagneticField", 3)
                    break
        layout.insert(pos, ("GeomagneticVector", 3))
        f["Layout550"] = layout
        x = np.asarray(f["State"], dtype=float).ravel()
        f["State"] = np.concatenate(
            [x[:offset], initial, x[offset:]]).reshape(-1, 1)
        for key, diag in (("StateCovariance", 1.0),
                          ("AdditiveProcessNoise", 1e-10)):
            # Initial covariance / process noise of the new
            # part is not in the pages read: implementation
            # choice, labelled in the module docstring.
            m = np.asarray(f[key], dtype=float)
            n = m.shape[0] + 3
            out = np.zeros((n, n))
            out[:offset, :offset] = m[:offset, :offset]
            out[:offset, offset + 3:] = m[:offset, offset:]
            out[offset + 3:, :offset] = m[offset:, :offset]
            out[offset + 3:, offset + 3:] = m[offset:, offset:]
            out[offset:offset + 3,
                offset:offset + 3] = diag * np.eye(3)
            f[key] = out
        return obj

    def ins_ekf553(it, a):
        return expand_geomag(ORIG["insEKF"](it, a))

    def ekf_update(f, h, H, meas, R):
        x, P = ekf_state("insEKF", f)
        S = H @ P @ H.T + R
        K = np.linalg.solve(S.T, (P @ H.T).T).T
        x_new = x + K @ (meas - h)
        I_KH = np.eye(x.size) - K @ H
        P_new = I_KH @ P @ I_KH.T + K @ R @ K.T
        ekf_sync(f, x_new, P_new)

    def noise_matrix(name, v, m):
        noise = arr_of(name, v, "measurementNoise")
        if noise.size == 1:
            R = np.eye(m) * float(noise.ravel()[0])
        elif noise.shape == (m, m):
            R = (noise + noise.T) / 2
        elif noise.size == m:
            R = np.diag(noise.ravel())
        else:
            err(name, "measurementNoise اسکالر یا قطری یا "
                "ماتریس هم‌اندازه باشد")
        if np.min(np.linalg.eigvalsh(R)) < 0:
            err(name, "measurementNoise نیمه‌معین مثبت باشد")
        return R

    def fuse553(it, a):
        if len(a) == 4 and cls_of(a[0]) == "insEKF" \
                and cls_of(a[1]) == "insMagnetometer":
            name = "fuse"
            f = fields_of(a[0])
            if "Magnetometer" not in f.get("Kinds550", []):
                err(name, "حسگر در ساخت فیلتر نبوده است")
            meas = vec(name, a[2], "measurement", 3)
            R = noise_matrix(name, a[3], 3)
            parts = ekf_parts(f)
            x, _ = ekf_state(name, f)

            def measure(v):
                rot = quat_to_rot(v[:4])
                return rot @ v[parts["GeomagneticVector"]] \
                    + v[parts["Magnetometer_Bias"]]

            h = measure(x)
            H = np.zeros((3, x.size))
            for j in range(x.size):
                step = 1e-6 * max(1.0, abs(x[j]))
                xp = x.copy()
                xp[j] += step
                xm = x.copy()
                xm[j] -= step
                H[:, j] = (measure(xp) - measure(xm)) \
                    / (2 * step)
            ekf_update(f, h, H, meas, R)
            return np.zeros((0, 0))
        return ORIG["fuse"](it, a)

    # ---------- D3: predict / correct / residual ----------
    def predict553(it, a):
        if a and cls_of(a[0]) == "insEKF":
            if len(a) != 2:
                err("predict", "predict(filter,dt) می‌خواهد")
            return ORIG["step550"](it, a)
        return ORIG["predict"](it, a)

    def direct_measurement(name, f, a):
        if len(a) != 4:
            err(name, f"{name}(filter,stateIndices,"
                "measurement,measurementNoise) می‌خواهد")
        n_state = sum(s for _, s in f["Layout550"])
        idx = arr_of(name, a[1], "stateIndices").ravel()
        if idx.size == 0 or np.any(idx != np.round(idx)) \
                or np.any(idx < 1) or np.any(idx > n_state):
            err(name, "stateIndices شاخص حالت موجود باشد")
        idx = [int(i) - 1 for i in idx]
        meas = vec(name, a[2], "measurement", len(idx))
        R = noise_matrix(name, a[3], len(idx))
        return idx, meas, R

    def correct553(it, a):
        if a and cls_of(a[0]) == "insEKF":
            f = fields_of(a[0])
            idx, meas, R = direct_measurement(
                "correct", f, a)
            x, _ = ekf_state("correct", f)
            H = np.zeros((len(idx), x.size))
            H[np.arange(len(idx)), idx] = 1.0
            ekf_update(f, x[idx], H, meas, R)
            return np.zeros((0, 0))
        return ORIG["correct"](it, a)

    def residual553(it, a):
        if a and cls_of(a[0]) == "insEKF":
            f = fields_of(a[0])
            idx, meas, R = direct_measurement(
                "residual", f, a)
            x, P = ekf_state("residual", f)
            H = np.zeros((len(idx), x.size))
            H[np.arange(len(idx)), idx] = 1.0
            res = (meas - x[idx]).reshape(-1, 1)
            cov = H @ P @ H.T + R
            return multi_out(it, [res, cov])
        return ORIG["residual"](it, a)

    def statecovparts(it, a):
        name = "statecovparts"
        if len(a) not in (2, 3) or cls_of(a[0]) != "insEKF":
            err(name, "statecovparts(filter,part[,value]) "
                "می‌خواهد")
        f = fields_of(a[0])
        parts = ekf_parts(f)
        part = text_of(a[1])
        if part is None or part.strip() not in parts:
            err(name, "part بخش حالت فیلتر باشد")
        idx = parts[part.strip()]
        x, P = ekf_state(name, f)
        if len(a) == 2:
            return P[np.ix_(idx, idx)]
        v = arr_of(name, a[2], "value")
        if v.size == 1:
            block = float(v.ravel()[0]) * np.eye(len(idx))
        elif v.size == len(idx):
            block = np.diag(v.ravel())
        elif v.shape == (len(idx), len(idx)):
            block = (v + v.T) / 2
        else:
            err(name, "value اسکالر یا قطری یا ماتریس "
                "هم‌اندازهٔ بخش باشد")
        if np.min(np.linalg.eigvalsh(block)) < 0:
            err(name, "value نیمه‌معین مثبت باشد")
        P[np.ix_(idx, idx)] = block
        ekf_sync(f, x, P)
        return np.zeros((0, 0))

    # ---------- D1/D3/D6: system-object dispatch ----------
    def reset_internal(f, cls):
        if cls == "complementaryFilter":
            f["Q550"] = np.array([1.0, 0.0, 0.0, 0.0])
            f["MagRef550"] = None
        if cls == "gpsSensor":
            f["Err550"] = np.zeros(3)
        if "Rng550" in f:
            f["Rng550"] = None

    def step553(it, a):
        if a and cls_of(a[0]) in SYSTEM_CLASSES:
            fields_of(a[0])["Locked553"] = True
            return ORIG["step550"](it, a)
        return ORIG["step"](it, a)

    def reset553(it, a):
        if a and cls_of(a[0]) in SYSTEM_CLASSES:
            if len(a) != 1:
                err("reset", "reset(obj) می‌خواهد")
            reset_internal(fields_of(a[0]), cls_of(a[0]))
            return np.zeros((0, 0))
        if a and cls_of(a[0]) == "insEKF":
            if len(a) != 1:
                err("reset", "reset(filter) می‌خواهد")
            f = fields_of(a[0])
            sensors = f["Sensors"].data[0] \
                if isinstance(f.get("Sensors"), CellArray) \
                and f["Sensors"].data else []
            args = list(sensors) + [f["MotionModel"]]
            rf = f.get("ReferenceFrame", "NED")
            if rf != "NED":
                args.append(ORIG["insOptions"](
                    it, ["ReferenceFrame", rf]))
            fresh = fields_of(ins_ekf553(it, args))
            # Documented: State and StateCovariance return
            # to their default values.
            f["State"] = fresh["State"]
            f["StateCovariance"] = fresh["StateCovariance"]
            f["Layout550"] = fresh["Layout550"]
            return np.zeros((0, 0))
        return ORIG["reset"](it, a)

    def release553(it, a):
        if a and cls_of(a[0]) in SYSTEM_CLASSES:
            if len(a) != 1:
                err("release", "release(obj) می‌خواهد")
            f = fields_of(a[0])
            reset_internal(f, cls_of(a[0]))
            f["Locked553"] = False
            return np.zeros((0, 0))
        return ORIG["release"](it, a)

    def clone553(it, a):
        if a and cls_of(a[0]) in SYSTEM_CLASSES:
            if len(a) != 1:
                err("clone", "clone(obj) می‌خواهد")
            return _copy.deepcopy(a[0])
        return ORIG["clone"](it, a)

    def copy553(it, a):
        if a and cls_of(a[0]) in FUSION_CLASSES:
            if len(a) != 1:
                err("copy", "copy(obj) می‌خواهد")
            return _copy.deepcopy(a[0])
        return ORIG["copy"](it, a)

    def is_locked(it, a):
        if len(a) != 1 or cls_of(a[0]) not in SYSTEM_CLASSES:
            err("isLocked", "isLocked(obj) شیء سیستمی "
                "می‌خواهد")
        return np.array([[bool(fields_of(a[0]).get(
            "Locked553", False))]])

    def class553(it, a):
        if a and cls_of(a[0]) in FUSION_CLASSES:
            return cls_of(a[0])
        return ORIG["class"](it, a)

    def isa553(it, a):
        if len(a) == 2 and cls_of(a[0]) in FUSION_CLASSES:
            wanted = text_of(a[1])
            if wanted is not None:
                ok = wanted == cls_of(a[0]) \
                    or wanted == "handle"
                return np.array([[1.0 if ok else 0.0]])
        return ORIG["isa"](it, a)

    def isobject553(it, a):
        if a and cls_of(a[0]) in FUSION_CLASSES:
            return np.array([[1.0]])
        return ORIG["isobject"](it, a)

    def fieldnames553(it, a):
        if a and cls_of(a[0]) in FUSION_CLASSES:
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["fieldnames"](it, a)

    def properties553(it, a):
        if a and cls_of(a[0]) in FUSION_CLASSES:
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["properties"](it, a)

    def disp553(it, a):
        if a and cls_of(a[0]) in FUSION_CLASSES:
            obj = a[0]
            f = fields_of(obj)
            print(f"{cls_of(obj)} with properties:")
            for key in public_fields(obj):
                v = f.get(key)
                if isinstance(v, CellArray):
                    text = f"{{{v.shape[0]}x{v.shape[1]} cell}}"
                elif isinstance(v, StructArray):
                    sub = cls_of(v)
                    text = f"[1x1 {sub}]" if sub \
                        else f"[{v.shape[0]}x{v.shape[1]} struct]"
                elif isinstance(v, str):
                    text = f"'{v}'"
                elif v is None:
                    text = "[]"
                else:
                    arr = np.asarray(v, dtype=float)
                    if arr.size > 8:
                        text = f"[{arr.shape[0]}x" \
                            f"{arr.shape[1]} double]"
                    else:
                        text = " ".join(
                            f"{x:g}" for x in arr.ravel())
                print(f"    {key}: {text}")
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    # ---------- D5: parameter objects ----------
    PARAM_FIELDS = (
        "MeasurementRange", "Resolution", "ConstantBias",
        "AxesMisalignment", "NoiseDensity", "BiasInstability",
        "RandomWalk", "NoiseType", "TemperatureBias",
        "TemperatureScaleFactor")

    def make_params(kind):
        def ctor(it, a):
            fields = list(PARAM_FIELDS)
            if kind == "gyroparams":
                fields.append("AccelerationBias")
            opts = name_value(kind, list(a), fields) if a \
                else {}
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
            if kind == "gyroparams":
                pairs.append(("AccelerationBias",
                              np.zeros((1, 3))))
            vals = dict(pairs)
            for key, v in opts.items():
                if key == "MeasurementRange":
                    x = scalar_of(kind, v, key, positive=True)
                    vals[key] = np.array([[x]])
                elif key == "Resolution":
                    x = scalar_of(kind, v, key,
                                  nonnegative=True)
                    vals[key] = np.array([[x]])
                elif key == "NoiseType":
                    t = text_of(v)
                    if t is None or t.strip().lower() not in (
                            "double-sided", "single-sided"):
                        err(kind, "NoiseType از double-sided "
                            "و single-sided باشد")
                    vals[key] = t.strip().lower()
                elif key == "AxesMisalignment":
                    m = arr_of(kind, v, key)
                    if m.size not in (1, 3) \
                            and m.shape != (3, 3):
                        err(kind, "AxesMisalignment اسکالر "
                            "یا سه‌عضوی یا 3-by-3 باشد")
                    vals[key] = m
                else:
                    w = vec(kind, v, key)
                    if w.size == 1:
                        w = np.repeat(w, 3)
                    elif w.size != 3:
                        err(kind, f"{key} اسکالر یا سه‌عضوی "
                            "باشد")
                    if key in ("NoiseDensity",
                               "BiasInstability",
                               "RandomWalk") \
                            and np.any(w < 0):
                        err(kind, f"{key} نامنفی باشد")
                    vals[key] = w.reshape(1, 3)
            ordered = [(k, vals[k]) for k, _ in pairs]
            ordered.append((CLS, kind))
            return struct_of(ordered)
        return ctor

    def imu_sensor553(it, a):
        name = "imuSensor"
        rest = list(a)
        params = {}
        cleaned = []
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            if t is not None and t.strip() in (
                    "Accelerometer", "Gyroscope",
                    "Magnetometer"):
                key = t.strip()
                if i + 1 >= len(rest):
                    err(name, f"{key} مقدار می‌خواهد")
                want = {"Accelerometer": "accelparams",
                        "Gyroscope": "gyroparams",
                        "Magnetometer": "magparams"}[key]
                if cls_of(rest[i + 1]) != want:
                    err(name, f"{key} از گونهٔ {want} باشد")
                params[key] = _copy.deepcopy(rest[i + 1])
                i += 2
            else:
                cleaned.append(rest[i])
                i += 1
        obj = ORIG["imuSensor"](it, cleaned)
        f = fields_of(obj)
        for key, want in (("Accelerometer", "accelparams"),
                          ("Gyroscope", "gyroparams"),
                          ("Magnetometer", "magparams")):
            if key in params:
                f[key] = params[key]
            else:
                sub = fields_of(f.get(key))
                if sub is not None:
                    sub[CLS] = want
        return obj

    # ---------- D4: estimateStates / tune ----------
    def table_data(name, v, what):
        """timetable (documented) or struct with Time
        (labelled extension) -> (times, {name: rows})."""
        if isinstance(v, TableArray):
            if v.rowtimes is None:
                err(name, f"{what} timetable با RowTimes "
                    "باشد")
            times = np.asarray(v.rowtimes.data,
                               dtype=float).ravel() * 86400.0
            cols = {}
            for col_name, col in zip(v.names, v.cols):
                arr = np.asarray(col, dtype=float)
                if arr.ndim == 1:
                    arr = arr.reshape(-1, 1)
                cols[col_name] = arr
            return times, cols
        f = fields_of(v)
        if f is not None and "Time" in f:
            times = vec(name, f["Time"], "Time")
            cols = {}
            for key, val in f.items():
                if key == "Time" or key == CLS:
                    continue
                arr = arr_of(name, val, key, finite=False)
                cols[key] = arr
            return times, cols
        err(name, f"{what} timetable باشد")

    def noise_struct(name, f, v):
        nf = fields_of(v)
        if nf is None:
            err(name, "measurementNoise ساختار باشد")
        names = sensor_names(f)
        out = {}
        for sensor_name in names:
            key = sensor_name if sensor_name in nf \
                else sensor_name + "Noise"
            if key not in nf:
                err(name, f"measurementNoise میدان "
                    f"{sensor_name} یا {sensor_name}Noise "
                    "داشته باشد")
            x = scalar_of(name, nf[key], key,
                          nonnegative=True)
            out[sensor_name] = x
        return out

    def run_batch(it, filt, times, cols, noises):
        """Predict/fuse over rows; returns per-row states,
        covariances and smoother bookkeeping."""
        f = fields_of(filt)
        names = sensor_names(f)
        sensors = f["Sensors"].data[0] \
            if isinstance(f.get("Sensors"), CellArray) \
            and f["Sensors"].data else []
        by_name = dict(zip(names, sensors))
        for col_name in cols:
            if col_name not in by_name:
                err("estimateStates",
                    f"ستون {col_name} نام حسگر فیلتر نیست")
        n = len(times)
        if n == 0 or np.any(np.diff(times) < 0):
            err("estimateStates",
                "زمان سطرها نامنفی و ناکاهشی باشد")
        states = []
        covs = []
        pred_states = []
        pred_covs = []
        transitions = []
        prev = None
        for i in range(n):
            x_before, P_before = ekf_state(
                "estimateStates", f)
            if prev is not None and times[i] > prev:
                dt = times[i] - prev
                ORIG["step550"](
                    it, [filt, np.array([[dt]])])
                x_pred, P_pred = ekf_state(
                    "estimateStates", f)
                # Numeric transition Jacobian for the RTS
                # smoother, recovered from a probe copy.
                probe = _copy.deepcopy(filt)
                pf = fields_of(probe)
                base = x_before.copy()
                F = np.zeros((base.size, base.size))
                for j in range(base.size):
                    step = 1e-6 * max(1.0, abs(base[j]))
                    for sign, slot in ((1, 0), (-1, 1)):
                        trial = base.copy()
                        trial[j] += sign * step
                        ekf_sync(pf, trial, P_before)
                        ORIG["step550"](
                            it, [probe, np.array([[dt]])])
                        got, _ = ekf_state(
                            "estimateStates", pf)
                        if slot == 0:
                            plus = got
                        else:
                            minus = got
                    F[:, j] = (plus - minus) / (2 * step)
                transitions.append(F)
            else:
                x_pred, P_pred = x_before, P_before
                transitions.append(np.eye(x_before.size))
            pred_states.append(x_pred)
            pred_covs.append(P_pred)
            for sensor_name in names:
                if sensor_name not in cols:
                    continue
                row = cols[sensor_name][i]
                if np.all(np.isnan(row)):
                    continue
                if row.size != 3 or np.any(~np.isfinite(row)):
                    err("estimateStates",
                        f"اندازه‌گیری {sensor_name} سه‌عضوی "
                        "متناهی یا NaN باشد")
                fuse553(it, [filt, by_name[sensor_name],
                             row.reshape(1, 3),
                             np.array([[noises[sensor_name]]])])
            x_now, P_now = ekf_state("estimateStates", f)
            states.append(x_now)
            covs.append(P_now)
            prev = times[i]
        return states, covs, pred_states, pred_covs, \
            transitions

    def estimates_table(f, times, states, covs, rowtimes):
        parts = ekf_parts(f)
        names = []
        cols = []
        arr = np.array(states)
        for part, idx in parts.items():
            names.append(part)
            cols.append(arr[:, idx])
        names.append("StateCovariance")
        cols.append(np.array(covs))
        return TableArray(names, cols, rowtimes=rowtimes)

    def estimate_states(it, a):
        name = "estimateStates"
        if len(a) != 3 or cls_of(a[0]) != "insEKF":
            err(name, "estimateStates(filter,sensorData,"
                "measurementNoise) می‌خواهد")
        f = fields_of(a[0])
        times, cols = table_data(name, a[1], "sensorData")
        noises = noise_struct(name, f, a[2])
        rowtimes = a[1].rowtimes \
            if isinstance(a[1], TableArray) else None
        states, covs, pred_states, pred_covs, transitions \
            = run_batch(it, a[0], times, cols, noises)
        estimates = estimates_table(
            f, times, states, covs, rowtimes)
        # RTS smoother (documented second output).
        smooth = [None] * len(states)
        smooth_covs = [None] * len(states)
        smooth[-1] = states[-1]
        smooth_covs[-1] = covs[-1]
        for i in range(len(states) - 2, -1, -1):
            F = transitions[i + 1]
            G = np.linalg.solve(
                pred_covs[i + 1].T,
                (covs[i] @ F.T).T).T
            smooth[i] = states[i] + G @ (
                smooth[i + 1] - pred_states[i + 1])
            smooth_covs[i] = covs[i] + G @ (
                smooth_covs[i + 1] - pred_covs[i + 1]) @ G.T
            nq = np.linalg.norm(smooth[i][:4])
            if nq > 0:
                smooth[i][:4] = smooth[i][:4] / nq
        smoothed = estimates_table(
            f, times, smooth, smooth_covs, rowtimes)
        return multi_out(it, [estimates, smoothed])

    def tuner_noise(it, a):
        name = "tunernoise"
        if len(a) != 1 or cls_of(a[0]) != "insEKF":
            err(name, "tunernoise(filter) با insEKF می‌خواهد")
        f = fields_of(a[0])
        # Representative initial values are not in the
        # pages read: 1 per sensor, labelled.
        return struct_of([
            (sensor_name + "Noise", np.array([[1.0]]))
            for sensor_name in sensor_names(f)])

    def tuner_config(it, a):
        name = "tunerconfig"
        if not a:
            err(name, "tunerconfig(filter) می‌خواهد")
        if cls_of(a[0]) == "insEKF":
            filter_name = "insEKF"
            names = sensor_names(fields_of(a[0]))
            tunable = ["AdditiveProcessNoise"] + [
                n + "Noise" for n in names]
        else:
            t = text_of(a[0])
            allowed = ("imufilter", "ahrsfilter",
                       "ahrs10filter", "insfilterAsync",
                       "insfilterMARG", "insfilterErrorState",
                       "insfilterNonholonomic")
            if t is None or t.strip() not in allowed:
                err(name, "tunerconfig شیء insEKF یا نام "
                    "فیلتر مستند می‌خواهد؛ insEKF با نام "
                    "ساخته نمی‌شود")
            filter_name = t.strip()
            tunable = []
        opts = name_value(name, list(a[1:]), [
            "MaxIterations", "ObjectiveLimit", "StepForward",
            "StepBackward", "FunctionTolerance", "Display",
            "TunableParameters"]) if len(a) > 1 else {}
        vals = {"MaxIterations": 20.0, "ObjectiveLimit": 0.1,
                "StepForward": 1.1, "StepBackward": 0.5,
                "FunctionTolerance": 0.0}
        for key in vals:
            if key in opts:
                vals[key] = scalar_of(name, opts[key], key)
        if vals["MaxIterations"] < 1 \
                or vals["MaxIterations"] \
                != int(vals["MaxIterations"]):
            err(name, "MaxIterations صحیح مثبت باشد")
        if vals["ObjectiveLimit"] <= 0:
            err(name, "ObjectiveLimit مثبت باشد")
        if vals["StepForward"] <= 1:
            err(name, "StepForward بزرگ‌تر از 1 باشد")
        if not 0 < vals["StepBackward"] < 1:
            err(name, "StepBackward در (0,1) باشد")
        if vals["FunctionTolerance"] < 0:
            err(name, "FunctionTolerance نامنفی باشد")
        display = "iter"
        if "Display" in opts:
            t = text_of(opts["Display"])
            if t is None or t.strip() not in ("none", "iter"):
                err(name, "Display از none و iter باشد")
            display = t.strip()
        if "TunableParameters" in opts:
            cell = opts["TunableParameters"]
            if not isinstance(cell, CellArray) \
                    or not cell.data:
                err(name, "TunableParameters سلول رشته باشد")
            tunable = [text_of(x) for x in cell.data[0]]
            if any(x is None for x in tunable):
                err(name, "TunableParameters سلول رشته باشد")
        pairs = [("Filter", filter_name),
                 ("TunableParameters",
                  CellArray([list(tunable)]))]
        pairs += [(k, np.array([[vals[k]]])) for k in (
            "StepForward", "StepBackward", "MaxIterations",
            "ObjectiveLimit", "FunctionTolerance")]
        pairs.append(("Display", display))
        pairs.append((CLS, "tunerconfig"))
        return struct_of(pairs)

    def tune_cost(it, filt, times, cols, noises,
                  gt_times, gt_cols):
        probe = _copy.deepcopy(filt)
        states, _, _, _, _ = run_batch(
            it, probe, times, cols, noises)
        parts = ekf_parts(fields_of(filt))
        total = 0.0
        count = 0
        arr = np.array(states)
        for part, truth in gt_cols.items():
            if part not in parts:
                err("tune", f"ستون {part} بخش حالت نیست")
            idx = parts[part]
            if truth.shape != (len(times), len(idx)):
                err("tune", f"حقیقت {part} هم‌اندازهٔ داده "
                    "باشد")
            est = arr[:, idx].copy()
            if part == "Orientation":
                flip = np.sum(est * truth, axis=1) < 0
                est[flip] = -est[flip]
            diff = est - truth
            total += float(np.sum(diff ** 2))
            count += diff.size
        if count == 0:
            err("tune", "groundTruth ستون حالت داشته باشد")
        return math.sqrt(total / count)

    def tune553(it, a):
        name = "tune"
        if len(a) not in (4, 5) or cls_of(a[0]) != "insEKF":
            err(name, "tune(filter,measureNoise,sensorData,"
                "groundTruth[,config]) با insEKF می‌خواهد")
        filt = a[0]
        f = fields_of(filt)
        noises = noise_struct(name, f, a[1])
        times, cols = table_data(name, a[2], "sensorData")
        gt_times, gt_cols = table_data(
            name, a[3], "groundTruth")
        if len(gt_times) != len(times) \
                or np.any(np.abs(gt_times - times) > 1e-9):
            err(name, "sensorData و groundTruth زمان سطر "
                "یکسان داشته باشند")
        cfg = {"MaxIterations": 20, "ObjectiveLimit": 0.1,
               "StepForward": 1.1, "StepBackward": 0.5,
               "FunctionTolerance": 0.0}
        if len(a) == 5:
            if cls_of(a[4]) != "tunerconfig":
                err(name, "config از گونهٔ tunerconfig باشد")
            cf = fields_of(a[4])
            for key in cfg:
                cfg[key] = float(np.asarray(
                    cf[key], dtype=float).ravel()[0])
        # Coordinate scaling of the AdditiveProcessNoise
        # diagonal (grouped by state part) and of each
        # sensor noise, with the documented step factors.
        parts = ekf_parts(f)
        groups = [(part, idx) for part, idx in parts.items()]
        best = tune_cost(it, filt, times, cols, noises,
                         gt_times, gt_cols)
        for _ in range(int(cfg["MaxIterations"])):
            if best <= cfg["ObjectiveLimit"]:
                break
            improved = False
            for part, idx in groups:
                for factor in (cfg["StepForward"],
                               cfg["StepBackward"]):
                    saved = np.asarray(
                        f["AdditiveProcessNoise"],
                        dtype=float).copy()
                    trial = saved.copy()
                    for j in idx:
                        trial[j, j] = saved[j, j] * factor
                    f["AdditiveProcessNoise"] = trial
                    cost = tune_cost(
                        it, filt, times, cols, noises,
                        gt_times, gt_cols)
                    if cost < best - cfg["FunctionTolerance"]:
                        best = cost
                        improved = True
                    else:
                        f["AdditiveProcessNoise"] = saved
            for sensor_name in list(noises):
                for factor in (cfg["StepForward"],
                               cfg["StepBackward"]):
                    saved = noises[sensor_name]
                    noises[sensor_name] = saved * factor
                    cost = tune_cost(
                        it, filt, times, cols, noises,
                        gt_times, gt_cols)
                    if cost < best - cfg["FunctionTolerance"]:
                        best = cost
                        improved = True
                    else:
                        noises[sensor_name] = saved
            if not improved:
                break
        return struct_of([
            (sensor_name + "Noise",
             np.array([[noises[sensor_name]]]))
            for sensor_name in sensor_names(f)])

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, arity=(-1, 1)):
        note = "\nگام ۵۵۳: صورت همجوشی INS/GPS/IMU کامل‌تر " \
            "شد (ext_compat553)."
        S[name] = (fn, ORIG_HELP.get(name, name) + note,
                   arity, ORIG_CAT.get(name, cat))

    reg("estimateStates", estimate_states,
        "estimates = estimateStates(filter,sensorData,"
        "measurementNoise)\n"
        "همجوشی دسته‌ای insEKF روی timetable دادهٔ حسگر؛ "
        "خروجی دوم هموارسازی RTS است.\n"
        "مثال: filt = insEKF(); "
        "sd = timetable(seconds([0;0.1]),"
        "[0 0 9.81;0 0 9.81],[0 0 0;0 0 0],"
        "'VariableNames',{'Accelerometer','Gyroscope'}); "
        "est = estimateStates(filt,sd,tunernoise(filt)); "
        "s = est.Orientation(1,1)", (-1, 2))
    reg("tune", tune553,
        "tunedNoise = tune(filter,measureNoise,sensorData,"
        "groundTruth)\n"
        "تنظیم AdditiveProcessNoise و نویز اندازه‌گیری "
        "insEKF برای کمینهٔ خطای RMS.\n"
        "مثال: filt = insEKF(); "
        "sd = timetable(seconds([0;0.1]),"
        "[0 0 9.81;0 0 9.81],[0 0 0;0 0 0],"
        "'VariableNames',{'Accelerometer','Gyroscope'}); "
        "gt = timetable(seconds([0;0.1]),[1 0 0 0;1 0 0 0],"
        "'VariableNames',{'Orientation'}); "
        "cfg = tunerconfig(filt,'MaxIterations',1,"
        "'Display','none'); "
        "tn = tune(filt,tunernoise(filt),sd,gt,cfg); "
        "s = tn.AccelerometerNoise(1)")
    reg("tunernoise", tuner_noise,
        "measureNoise = tunernoise(filter)\n"
        "ساختار نویز اندازه‌گیری آغازین insEKF با میدان "
        "هر حسگر و پسوند Noise.\n"
        "مثال: filt = insEKF(); mn = tunernoise(filt); "
        "s = mn.AccelerometerNoise(1)")
    reg("tunerconfig", tuner_config,
        "config = tunerconfig(filter)\n"
        "گزینه‌های تنظیم insEKF؛ MaxIterations پیش‌فرض 20 "
        "و ObjectiveLimit پیش‌فرض 0.1.\n"
        "مثال: filt = insEKF(); "
        "cfg = tunerconfig(filt,'MaxIterations',10); "
        "s = cfg.MaxIterations(1)")
    for _kind, _fa in (
            ("accelparams", "شتاب‌سنج"),
            ("gyroparams", "ژیروسکوپ"),
            ("magparams", "مغناطیس‌سنج")):
        reg(_kind, make_params(_kind),
            f"params = {_kind}()\n"
            f"پارامترهای {_fa} برای imuSensor؛ "
            "MeasurementRange پیش‌فرض Inf و ConstantBias "
            "پیش‌فرض [0 0 0].\n"
            f"مثال: params = {_kind}('ConstantBias',0.1); "
            "s = params.ConstantBias(1)")
    reg("statecovparts", statecovparts,
        "statecovparts(filter,part,value)\n"
        "خواندن یا نشاندن بخش کوواریانس حالت insEKF.\n"
        "مثال: filt = insEKF(); "
        "statecovparts(filt,'Orientation',0.01); "
        "c = statecovparts(filt,'Orientation'); s = c(1,1)")
    reg("isLocked", is_locked,
        "tf = isLocked(obj)\n"
        "قفل بودن شیء سیستمی پس از step و پیش از release.\n"
        "مثال: imu = imuSensor(); "
        "[a,g] = step(imu,[0 0 0],[0 0 0]); "
        "s = isLocked(imu)")

    override("step", step553, (-1, 4))
    override("predict", predict553, (-1, 2))
    override("correct", correct553, (-1, 2))
    override("residual", residual553, (-1, 2))
    override("reset", reset553)
    override("release", release553)
    override("clone", clone553)
    override("copy", copy553)
    override("class", class553)
    override("isa", isa553)
    override("isobject", isobject553)
    override("fieldnames", fieldnames553)
    override("properties", properties553)
    override("disp", disp553)
    override("insEKF", ins_ekf553)
    override("fuse", fuse553)
    override("imuSensor", imu_sensor553)
    return S
