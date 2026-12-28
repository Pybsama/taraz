"""گام ۴۶۲ — هستهٔ Sensor Fusion and Tracking Toolbox.

شاهد fuzz_462.py است (سه بذر): فازینگ دیفرانسیلی در برابر
قراردادهای مستند MathWorks و فرمول‌های کالمن/UKF که مستقل در
فازر پیاده شده‌اند. پیش از گام هر ۲۸ نام غایب بودند؛ جزئیات
در fuzz462-fa.md.

نام‌ها: constvel و constveljac و cvmeas و cvmeasjac و
constacc و constaccjac و cameas و cameasjac و constturn و
constturnjac و ctmeas و ctmeasjac و trackingKF و trackingEKF
و trackingUKF و trackingCKF و correct و likelihood و residual
و objectDetection و initcvkf و initcakf و initcvekf و
initcaekf و initctekf و initcvukf و initcaukf و initctukf.

قرارداد پین‌شده (MATLAB زنده وارسی نشده): فیلتر و detection
ساختارند نه کلاس و میدان FilterClass افزون است؛ predict و
distance نام‌های موجود خانه‌اند و روی این ساختارها دیسپچ
نمی‌شوند (نقص D1)؛ correct فقط [x,P] برمی‌گرداند و ساختار
ورودی را عوض نمی‌کند (D2)؛ نویز مدل حرکتی شتاب/جرک است با
ضرایب dt^2/2 و dt و dt^3/6؛ ژاکوبین اندازه‌گیری EKF بی
دستگیرهٔ صریح با تفاضل مرکزی است؛ پیش‌فرض‌های کوواریانس
همانی و نویزها 1 پین شده‌اند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "ردیابی و همجوشی حسگر"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def scalar(name, v, what, positive=False, nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

    def text(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از " + " و ".join(allowed)
                + " است")
        return t

    def boolv(name, v, what):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on"):
                return True
            if s in ("false", "off"):
                return False
            err(name, f"{what} منطقی است")
        x = scalar(name, v, what)
        if x not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر است")
        return bool(x)

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def fields(v):
        return v.data[0][0]

    def cov(name, v, n, what, psd=True):
        a = mat(name, v, what)
        if a.size == 1:
            a = float(a.ravel()[0]) * np.eye(n)
        if a.shape != (n, n):
            err(name, f"{what} باید {n}×{n} یا اسکالر باشد")
        if not np.allclose(a, a.T, rtol=1e-9, atol=1e-12):
            err(name, f"{what} متقارن است")
        a = (a + a.T) / 2
        if psd and np.linalg.eigvalsh(a).min() < -1e-9 * max(
                1.0, np.abs(a).max()):
            err(name, f"{what} نیمه‌معین مثبت است")
        return a

    def call(it, name, fun, args, nout=1):
        # multi_out reads _nout_stack top, which here holds the
        # outer builtin's requested outputs; push our own.
        it._nout_stack.append(nout)
        try:
            if text_of(fun) is not None:
                return it.call_named(text_of(fun), args, nout)
            try:
                return it.call_handle(fun, args, nout)
            except AttributeError:
                err(name, "دستگیرهٔ تابع (@f) می‌خواهد")
        finally:
            it._nout_stack.pop()

    def handle_name(fun):
        return getattr(fun, "name", None)

    # ---------- motion models ----------
    # kind: cv (2 rows/dim), ca (3), ct (5 or 7)
    def state_mat(name, v, kind):
        a = mat(name, v, "state")
        rows = {"cv": (2, 4, 6), "ca": (3, 6, 9),
                "ct": (5, 7)}[kind]
        if a.shape[0] not in rows:
            # row vector spelling
            if a.shape[0] == 1 and a.shape[1] in rows:
                a = a.T
            else:
                err(name, "state شمار سطر نامعتبر دارد: "
                    + " یا ".join(str(r) for r in rows))
        return a

    def dim_of(kind, rows):
        return {"cv": rows // 2, "ca": rows // 3,
                "ct": 2 if rows == 5 else 3}[kind]

    def parse_dt_w(name, a, kind, rows, ncols):
        """(dt, w or None); syntaxes (state),(state,dt),
        (state,w,dt)."""
        if len(a) == 1:
            return 1.0, None
        if len(a) == 2:
            return scalar(name, a[1], "dt", positive=True), None
        if len(a) == 3:
            dt = scalar(name, a[2], "dt", positive=True)
            w = mat(name, a[1], "w")
            d = dim_of(kind, rows)
            nw = d + 1 if kind == "ct" else d
            if w.size == 1:
                w = np.full((nw, ncols), float(w.ravel()[0]))
            if w.shape != (nw, ncols):
                err(name, f"w باید {nw}×{ncols} یا اسکالر باشد")
            return dt, w
        err(name, "شمار ورودی نادرست است")

    def trans_cv(s, dt, w):
        out = s.copy()
        out[0::2] += dt * s[1::2]
        if w is not None:
            out[0::2] += 0.5 * dt * dt * w
            out[1::2] += dt * w
        return out

    def trans_ca(s, dt, w):
        out = s.copy()
        out[0::3] += dt * s[1::3] + 0.5 * dt * dt * s[2::3]
        out[1::3] += dt * s[2::3]
        if w is not None:
            out[0::3] += dt ** 3 / 6 * w
            out[1::3] += 0.5 * dt * dt * w
            out[2::3] += dt * w
        return out

    def trans_ct(s, dt, w):
        out = s.copy()
        om = np.deg2rad(s[4])
        vx, vy = s[1], s[3]
        small = np.abs(om) < 1e-12
        # exact rotation integral, series at omega=0
        sn = np.where(small, dt, np.sin(om * dt) /
                      np.where(small, 1.0, om))
        cs = np.where(small, 0.0, (1 - np.cos(om * dt)) /
                      np.where(small, 1.0, om))
        out[0] = s[0] + sn * vx - cs * vy
        out[2] = s[2] + cs * vx + sn * vy
        c, snr = np.cos(om * dt), np.sin(om * dt)
        out[1] = c * vx - snr * vy
        out[3] = snr * vx + c * vy
        if s.shape[0] == 7:
            out[5] = s[5] + dt * s[6]
        if w is not None:
            out[0] += 0.5 * dt * dt * w[0]
            out[1] += dt * w[0]
            out[2] += 0.5 * dt * dt * w[1]
            out[3] += dt * w[1]
            out[4] += dt * w[2]
            if s.shape[0] == 7:
                out[5] += 0.5 * dt * dt * w[3]
                out[6] += dt * w[3]
        return out

    TRANS = {"cv": trans_cv, "ca": trans_ca, "ct": trans_ct}

    def make_trans(name, kind):
        def f(it, a):
            need(name, a, 1, 3)
            s = state_mat(name, a[0], kind)
            dt, w = parse_dt_w(name, a, kind, s.shape[0],
                               s.shape[1])
            return TRANS[kind](s, dt, w)
        return f

    def jac_trans(name, kind, s, dt):
        n = s.shape[0]
        if kind in ("cv", "ca"):
            J = np.eye(n)
            step = 2 if kind == "cv" else 3
            for i in range(0, n, step):
                J[i, i + 1] = dt
                if kind == "ca":
                    J[i, i + 2] = 0.5 * dt * dt
                    J[i + 1, i + 2] = dt
            return J
        # ct, single column (documented)
        if s.shape[1] != 1:
            err(name, "state یک ستون است")
        x = s[:, 0]
        om = math.radians(x[4])
        vx, vy = x[1], x[3]
        J = np.eye(n)
        if abs(om) < 1e-12:
            # series limits
            dsn = -dt ** 3 / 6      # d(sin(om dt)/om)/dom
            dcs = dt * dt / 2       # d((1-cos)/om)/dom
            sn, cs = dt, 0.0
        else:
            sn = math.sin(om * dt) / om
            cs = (1 - math.cos(om * dt)) / om
            dsn = (dt * math.cos(om * dt) * om
                   - math.sin(om * dt)) / om ** 2
            dcs = (dt * math.sin(om * dt) * om
                   - (1 - math.cos(om * dt))) / om ** 2
        k = math.pi / 180.0
        J[0, 1], J[0, 3] = sn, -cs
        J[0, 4] = (dsn * vx - dcs * vy) * k
        J[2, 1], J[2, 3] = cs, sn
        J[2, 4] = (dcs * vx + dsn * vy) * k
        c, sr = math.cos(om * dt), math.sin(om * dt)
        J[1, 1], J[1, 3] = c, -sr
        J[1, 4] = (-dt * sr * vx - dt * c * vy) * k
        J[3, 1], J[3, 3] = sr, c
        J[3, 4] = (dt * c * vx - dt * sr * vy) * k
        if n == 7:
            J[5, 6] = dt
        return J

    def jac_noise(kind, rows, dt):
        d = dim_of(kind, rows)
        if kind == "cv":
            J = np.zeros((rows, d))
            for i in range(d):
                J[2 * i, i] = 0.5 * dt * dt
                J[2 * i + 1, i] = dt
            return J
        if kind == "ca":
            J = np.zeros((rows, d))
            for i in range(d):
                J[3 * i, i] = dt ** 3 / 6
                J[3 * i + 1, i] = 0.5 * dt * dt
                J[3 * i + 2, i] = dt
            return J
        J = np.zeros((rows, d + 1))
        J[0, 0] = J[2, 1] = 0.5 * dt * dt
        J[1, 0] = J[3, 1] = dt
        J[4, 2] = dt
        if rows == 7:
            J[5, 3] = 0.5 * dt * dt
            J[6, 3] = dt
        return J

    def make_trans_jac(name, kind):
        def f(it, a):
            need(name, a, 1, 3)
            s = state_mat(name, a[0], kind)
            if kind in ("cv", "ca") and s.shape[1] != 1:
                err(name, "state یک ستون است")
            dt, w = parse_dt_w(name, a, kind, s.shape[0],
                               s.shape[1])
            J = jac_trans(name, kind, s, dt)
            return multi_out(it, [J, jac_noise(kind, s.shape[0],
                                               dt)])
        return f

    # ---------- measurement models ----------
    def pos_vel(kind, s):
        """3xN position and velocity (zeros padded)."""
        n = s.shape[1]
        p, v = np.zeros((3, n)), np.zeros((3, n))
        if kind == "cv":
            d = s.shape[0] // 2
            p[:d] = s[0::2]
            v[:d] = s[1::2]
        elif kind == "ca":
            d = s.shape[0] // 3
            p[:d] = s[0::3]
            v[:d] = s[1::3]
        else:
            p[0], v[0], p[1], v[1] = s[0], s[1], s[2], s[3]
            if s.shape[0] == 7:
                p[2], v[2] = s[5], s[6]
        return p, v

    def meas_params(name, a):
        """dict frame/origin/ovel/laxes/has* or None if plain
        frame syntax handled by caller defaults."""
        prm = {"frame": "rectangular",
               "origin": np.zeros(3), "ovel": np.zeros(3),
               "laxes": np.eye(3), "hasaz": True,
               "hasel": True, "hasrange": True,
               "hasvel": True, "structured": False}
        if len(a) == 1:
            return prm
        if is_struct(a[1]):
            if len(a) != 2:
                err(name, "شمار ورودی نادرست است")
            prm["structured"] = True
            fd = fields(a[1])
            for k, v in fd.items():
                lk = k.lower()
                if lk == "frame":
                    prm["frame"] = text(
                        name, v, "Frame",
                        ["rectangular", "spherical"]).lower()
                elif lk == "originposition":
                    prm["origin"] = mat(
                        name, v, "OriginPosition").ravel()
                    if prm["origin"].size != 3:
                        err(name, "OriginPosition سه مؤلفه است")
                elif lk == "originvelocity":
                    prm["ovel"] = mat(
                        name, v, "OriginVelocity").ravel()
                    if prm["ovel"].size != 3:
                        err(name, "OriginVelocity سه مؤلفه است")
                elif lk == "orientation":
                    prm["laxes"] = mat(name, v, "Orientation")
                    if prm["laxes"].shape != (3, 3):
                        err(name, "Orientation باید 3×3 باشد")
                elif lk in ("hasazimuth", "haselevation",
                            "hasrange", "hasvelocity"):
                    key = {"hasazimuth": "hasaz",
                           "haselevation": "hasel",
                           "hasrange": "hasrange",
                           "hasvelocity": "hasvel"}[lk]
                    prm[key] = boolv(name, v, k)
                elif lk == "isparenttochild":
                    if boolv(name, v, k):
                        prm["transpose"] = True
                else:
                    err(name, f"میدان ناشناختهٔ پارامتر: {k}")
            return prm
        prm["frame"] = text(name, a[1], "frame",
                            ["rectangular", "spherical"]).lower()
        if len(a) >= 3:
            prm["origin"] = mat(name, a[2],
                                "sensorpos").ravel()
            if prm["origin"].size != 3:
                err(name, "sensorpos سه مؤلفه است")
        if len(a) >= 4:
            prm["ovel"] = mat(name, a[3],
                              "sensorvel").ravel()
            if prm["ovel"].size != 3:
                err(name, "sensorvel سه مؤلفه است")
        if len(a) >= 5:
            prm["laxes"] = mat(name, a[4], "laxes")
            if prm["laxes"].shape != (3, 3):
                err(name, "laxes باید 3×3 باشد")
        if len(a) > 5:
            err(name, "شمار ورودی نادرست است")
        return prm

    def local_pv(prm, p, v):
        L = prm["laxes"]
        R = L if prm.get("transpose") else L.T
        return (R @ (p - prm["origin"][:, None]),
                R @ (v - prm["ovel"][:, None]), R)

    def spherical(p, v):
        x, y, z = p
        r = np.sqrt(x * x + y * y + z * z)
        az = np.degrees(np.arctan2(y, x))
        el = np.degrees(np.arcsin(np.where(
            r > 0, z / np.where(r > 0, r, 1.0), 0.0)))
        rr = np.where(r > 0,
                      (x * v[0] + y * v[1] + z * v[2]) /
                      np.where(r > 0, r, 1.0), 0.0)
        return np.vstack([az, el, r, rr])

    def select_rows(name, prm, full, bounds_full):
        if not prm["structured"]:
            return full, bounds_full
        if prm["frame"] == "spherical":
            keep = []
            if prm["hasaz"]:
                keep.append(0)
            if prm["hasel"]:
                keep.append(1)
            if prm["hasrange"]:
                keep.append(2)
            if prm["hasvel"]:
                keep.append(3)
            if not keep:
                err(name, "دست‌کم یک مؤلفهٔ اندازه‌گیری لازم است")
            return full[keep], bounds_full[keep]
        # rectangular structured: position, plus velocity
        return full, bounds_full

    def meas_of(name, kind, s, prm):
        p, v = pos_vel(kind, s)
        pl, vl, _R = local_pv(prm, p, v)
        if prm["frame"] == "spherical":
            full = spherical(pl, vl)
            bounds = np.array([[-180., 180.], [-90., 90.],
                               [-np.inf, np.inf],
                               [-np.inf, np.inf]])
            return select_rows(name, prm, full, bounds)
        if prm["structured"] and prm["hasvel"]:
            full = np.vstack([pl, vl])
        else:
            full = pl
        bounds = np.tile(np.array([[-np.inf, np.inf]]),
                         (full.shape[0], 1))
        return full, bounds

    def make_meas(name, kind):
        def f(it, a):
            need(name, a, 1, 5)
            s = state_mat(name, a[0], kind)
            prm = meas_params(name, a)
            m, b = meas_of(name, kind, s, prm)
            return multi_out(it, [m, b])
        return f

    def meas_jac(name, kind, s, prm):
        if s.shape[1] != 1:
            err(name, "state یک ستون است")
        n = s.shape[0]
        p, v = pos_vel(kind, s)
        pl, vl, R = local_pv(prm, p, v)
        # d(local p,v)/d(state): 6 x n
        D = np.zeros((6, n))
        if kind == "cv":
            d = n // 2
            for i in range(d):
                D[i, 2 * i] = 1
                D[3 + i, 2 * i + 1] = 1
        elif kind == "ca":
            d = n // 3
            for i in range(d):
                D[i, 3 * i] = 1
                D[3 + i, 3 * i + 1] = 1
        else:
            D[0, 0] = D[3, 1] = D[1, 2] = D[4, 3] = 1
            if n == 7:
                D[2, 5] = D[5, 6] = 1
        T = np.zeros((6, 6))
        T[:3, :3] = R
        T[3:, 3:] = R
        D = T @ D
        if prm["frame"] == "rectangular":
            if prm["structured"] and prm["hasvel"]:
                return D
            return D[:3]
        x, y, z = pl[:, 0]
        vx, vy, vz = vl[:, 0]
        r2 = x * x + y * y + z * z
        r = math.sqrt(r2)
        rho2 = x * x + y * y
        if r == 0 or rho2 == 0:
            err(name, "ژاکوبین کروی در مبدأ/محور z وجود ندارد")
        k = 180.0 / math.pi
        J = np.zeros((4, 6))
        J[0, 0], J[0, 1] = -y / rho2 * k, x / rho2 * k
        # el = asin(z/r)
        J[1, 0] = -z * x / (r2 * math.sqrt(rho2)) * k
        J[1, 1] = -z * y / (r2 * math.sqrt(rho2)) * k
        J[1, 2] = math.sqrt(rho2) / r2 * k
        J[2, :3] = [x / r, y / r, z / r]
        pdv = x * vx + y * vy + z * vz
        J[3, :3] = (np.array([vx, vy, vz]) / r
                    - pdv * np.array([x, y, z]) / r ** 3)
        J[3, 3:] = [x / r, y / r, z / r]
        full = J @ D
        bounds = np.array([[-180., 180.], [-90., 90.],
                           [-np.inf, np.inf], [-np.inf, np.inf]])
        return select_rows(name, prm, full, bounds)[0]

    def make_meas_jac(name, kind):
        def f(it, a):
            need(name, a, 1, 5)
            s = state_mat(name, a[0], kind)
            prm = meas_params(name, a)
            return meas_jac(name, kind, s, prm)
        return f

    # ---------- filters ----------
    def default_handle(nm):
        import mr as _mr
        return _mr.FunctionHandle(name=nm)

    def parse_nv(name, a, allowed):
        if not a:
            return {}
        return name_value(name, list(a), allowed)

    def get_opt(opts, key, default=None):
        for k, v in opts.items():
            if k.lower() == key.lower():
                return v
        return default

    def filter_fields(name, a, cls):
        # positional: (transFcn, measFcn, state) for nonlinear
        pos = []
        rest = list(a)
        if cls != "trackingKF":
            while rest and text_of(rest[0]) is None and \
                    len(pos) < 3:
                pos.append(rest.pop(0))
            if len(pos) not in (0, 3):
                err(name, "صورت مستند (transitionfcn,"
                    "measurementfcn,state) یا نام-مقدار است")
        allowed = ["State", "StateCovariance", "ProcessNoise",
                   "MeasurementNoise", "EnableSmoothing",
                   "MaxNumSmoothingSteps"]
        if cls == "trackingKF":
            allowed += ["MotionModel", "StateTransitionModel",
                        "MeasurementModel", "ControlModel",
                        "MaxNumOOSMSteps"]
        else:
            allowed += ["StateTransitionFcn", "MeasurementFcn",
                        "HasAdditiveProcessNoise",
                        "HasAdditiveMeasurementNoise",
                        "HasMeasurementWrapping"]
            if cls == "trackingEKF":
                allowed += ["StateTransitionJacobianFcn",
                            "MeasurementJacobianFcn"]
            if cls == "trackingUKF":
                allowed += ["Alpha", "Beta", "Kappa"]
        opts = parse_nv(name, rest, allowed)
        return pos, opts

    def make_nonlinear(cls):
        def f(it, a):
            pos, opts = filter_fields(cls, a, cls)
            trans = pos[0] if pos else get_opt(
                opts, "StateTransitionFcn",
                default_handle("constvel"))
            meas = pos[1] if pos else get_opt(
                opts, "MeasurementFcn", default_handle("cvmeas"))
            state_v = pos[2] if pos else get_opt(opts, "State")
            if state_v is None:
                state = np.zeros((4, 1))
            else:
                state = mat(cls, state_v, "State")
                if state.shape[1] != 1 and state.shape[0] == 1:
                    state = state.T
                if state.shape[1] != 1:
                    err(cls, "State بردار ستونی است")
            n = state.shape[0]
            P = cov(cls, get_opt(opts, "StateCovariance",
                                 np.eye(n)), n, "StateCovariance")
            Qv = get_opt(opts, "ProcessNoise", 1.0)
            Rv = get_opt(opts, "MeasurementNoise", 1.0)
            # validate shapes loosely: scalar or square
            for what, vv in (("ProcessNoise", Qv),
                             ("MeasurementNoise", Rv)):
                m = mat(cls, vv, what)
                if m.size != 1 and m.shape[0] != m.shape[1]:
                    err(cls, f"{what} اسکالر یا مربعی است")
                if m.size > 1:
                    cov(cls, vv, m.shape[0], what)
            d = {"FilterClass": cls, "State": state,
                 "StateCovariance": P,
                 "StateTransitionFcn": trans,
                 "ProcessNoise": mat(cls, Qv, "ProcessNoise"),
                 "HasAdditiveProcessNoise": boolv(
                     cls, get_opt(opts, "HasAdditiveProcessNoise",
                                  1.0 if cls == "trackingEKF"
                                  else 0.0),
                     "HasAdditiveProcessNoise"),
                 "MeasurementFcn": meas,
                 "HasMeasurementWrapping": boolv(
                     cls, get_opt(opts, "HasMeasurementWrapping",
                                  0.0), "HasMeasurementWrapping"),
                 "MeasurementNoise": mat(cls, Rv,
                                         "MeasurementNoise"),
                 "HasAdditiveMeasurementNoise": boolv(
                     cls, get_opt(
                         opts, "HasAdditiveMeasurementNoise", 1.0),
                     "HasAdditiveMeasurementNoise"),
                 "EnableSmoothing": boolv(
                     cls, get_opt(opts, "EnableSmoothing", 0.0),
                     "EnableSmoothing")}
            if cls == "trackingEKF":
                d["StateTransitionJacobianFcn"] = get_opt(
                    opts, "StateTransitionJacobianFcn",
                    default_handle("constveljac"))
                d["MeasurementJacobianFcn"] = get_opt(
                    opts, "MeasurementJacobianFcn",
                    default_handle("cvmeasjac"))
            if cls == "trackingUKF":
                alpha = scalar(cls, get_opt(opts, "Alpha", 1e-3),
                               "Alpha", positive=True)
                if alpha > 1:
                    err(cls, "Alpha حداکثر 1 است")
                beta = scalar(cls, get_opt(opts, "Beta", 2.0),
                              "Beta", nonnegative=True)
                kappa = scalar(cls, get_opt(opts, "Kappa", 0.0),
                               "Kappa", nonnegative=True)
                if kappa > 3:
                    err(cls, "Kappa حداکثر 3 است")
                d.update({"Alpha": np.array([[alpha]]),
                          "Beta": np.array([[beta]]),
                          "Kappa": np.array([[kappa]])})
            return struct_of(d)
        return f

    KF_MODELS = {
        "1d constant velocity": (1, "cv"),
        "2d constant velocity": (2, "cv"),
        "3d constant velocity": (3, "cv"),
        "1d constant acceleration": (1, "ca"),
        "2d constant acceleration": (2, "ca"),
        "3d constant acceleration": (3, "ca"),
    }

    def kf_matrices(d, kind):
        step = 2 if kind == "cv" else 3
        n = step * d
        A = np.eye(n)
        Hm = np.zeros((d, n))
        for i in range(d):
            A[step * i, step * i + 1] = 1
            if kind == "ca":
                A[step * i, step * i + 2] = 0.5
                A[step * i + 1, step * i + 2] = 1
            Hm[i, step * i] = 1
        return A, Hm

    def b_tracking_kf(it, a):
        pos, opts = filter_fields("trackingKF", a, "trackingKF")
        model = text("trackingKF",
                     get_opt(opts, "MotionModel",
                             "2D Constant Velocity"),
                     "MotionModel")
        key = " ".join(model.lower().split())
        if key == "custom":
            A_v = get_opt(opts, "StateTransitionModel")
            H_v = get_opt(opts, "MeasurementModel")
            if A_v is None or H_v is None:
                err("trackingKF", "مدل Custom به "
                    "StateTransitionModel و MeasurementModel "
                    "نیاز دارد")
            A = mat("trackingKF", A_v, "StateTransitionModel")
            Hm = mat("trackingKF", H_v, "MeasurementModel")
            if A.shape[0] != A.shape[1] or \
                    Hm.shape[1] != A.shape[0]:
                err("trackingKF", "ابعاد مدل Custom ناسازگار است")
            n, d = A.shape[0], Hm.shape[0]
            model_name = "Custom"
        elif key in KF_MODELS:
            d, kind = KF_MODELS[key]
            A, Hm = kf_matrices(d, kind)
            n = A.shape[0]
            model_name = f"{d}D Constant " + (
                "Velocity" if kind == "cv" else "Acceleration")
            if get_opt(opts, "StateTransitionModel") is not None:
                A = mat("trackingKF",
                        get_opt(opts, "StateTransitionModel"),
                        "StateTransitionModel")
                if A.shape != (n, n):
                    err("trackingKF",
                        "StateTransitionModel ابعاد نادرست دارد")
            if get_opt(opts, "MeasurementModel") is not None:
                Hm = mat("trackingKF",
                         get_opt(opts, "MeasurementModel"),
                         "MeasurementModel")
                if Hm.shape[1] != n:
                    err("trackingKF",
                        "MeasurementModel ابعاد نادرست دارد")
        else:
            err("trackingKF", "MotionModel ناشناخته است")
        state_v = get_opt(opts, "State")
        if state_v is None:
            state = np.zeros((n, 1))
        else:
            state = mat("trackingKF", state_v, "State")
            if state.shape == (1, n):
                state = state.T
            if state.shape != (n, 1):
                err("trackingKF", f"State باید {n}×1 باشد")
        P = cov("trackingKF",
                get_opt(opts, "StateCovariance", np.eye(n)),
                n, "StateCovariance")
        Qv = get_opt(opts, "ProcessNoise")
        if Qv is None:
            Q = np.eye(d if key != "custom" else n)
        else:
            m = mat("trackingKF", Qv, "ProcessNoise")
            qn = d if key != "custom" and m.shape != (n, n) \
                else n
            Q = cov("trackingKF", Qv, qn, "ProcessNoise")
        Rv = get_opt(opts, "MeasurementNoise")
        R = cov("trackingKF", 1.0 if Rv is None else Rv,
                Hm.shape[0], "MeasurementNoise")
        Bv = get_opt(opts, "ControlModel")
        B = np.zeros((0, 0)) if Bv is None else mat(
            "trackingKF", Bv, "ControlModel")
        if B.size and B.shape[0] != n:
            err("trackingKF", "ControlModel سطر نادرست دارد")
        return struct_of({
            "FilterClass": "trackingKF", "State": state,
            "StateCovariance": P, "MotionModel": model_name,
            "StateTransitionModel": A, "ControlModel": B,
            "ProcessNoise": Q, "MeasurementModel": Hm,
            "MeasurementNoise": R,
            "EnableSmoothing": boolv(
                "trackingKF",
                get_opt(opts, "EnableSmoothing", 0.0),
                "EnableSmoothing")})

    def filter_of(name, v):
        if not is_struct(v):
            err(name, "فیلتر ردیابی (ساختار trackingKF/EKF/UKF/"
                "CKF) می‌خواهد")
        fd = fields(v)
        if fd.get("FilterClass") not in (
                "trackingKF", "trackingEKF", "trackingUKF",
                "trackingCKF"):
            err(name, "فیلتر ردیابی می‌خواهد")
        return fd

    def meas_noise(fd, m):
        R = np.asarray(fd["MeasurementNoise"], dtype=float)
        if R.size == 1:
            return float(R.ravel()[0]) * np.eye(m)
        if R.shape != (m, m):
            raise EvalError("MeasurementNoise با بُعد اندازه‌گیری"
                            " ناسازگار است")
        return R

    def wrap_residual(res, bounds):
        out = res.copy()
        for i, (lo, hi) in enumerate(bounds):
            if np.isfinite(lo) and np.isfinite(hi):
                w = hi - lo
                out[i] = lo + np.mod(out[i] - lo, w)
                # MATLAB wraps to [lo,hi); keep -180 not 180
        return out

    def predicted_meas(it, name, fd, x, P, measparams):
        """(zpred, S, K-ish cross cov Pxz or H) per class."""
        cls = fd["FilterClass"]
        if cls == "trackingKF":
            Hm = np.asarray(fd["MeasurementModel"], dtype=float)
            zp = Hm @ x
            S = Hm @ P @ Hm.T
            return zp, S, ("H", Hm)
        meas = fd["MeasurementFcn"]
        args_extra = list(measparams)
        if cls == "trackingEKF":
            zp = mat(name, call(it, name, meas,
                                [x.reshape(-1, 1)] + args_extra),
                     "measurement").ravel()
            jac = fd.get("MeasurementJacobianFcn")
            # use analytic jac only when it matches meas fcn
            pair = {"cvmeas": "cvmeasjac", "cameas": "cameasjac",
                    "ctmeas": "ctmeasjac"}
            if jac is not None and handle_name(jac) == pair.get(
                    handle_name(meas)):
                Hm = mat(name, call(it, name, jac,
                                    [x.reshape(-1, 1)]
                                    + args_extra), "jacobian")
            else:
                Hm = np.zeros((zp.size, x.size))
                for j in range(x.size):
                    h = 1e-6 * max(1.0, abs(x[j]))
                    xp, xm = x.copy(), x.copy()
                    xp[j] += h
                    xm[j] -= h
                    zp_p = mat(name, call(
                        it, name, meas,
                        [xp.reshape(-1, 1)] + args_extra),
                        "measurement").ravel()
                    zp_m = mat(name, call(
                        it, name, meas,
                        [xm.reshape(-1, 1)] + args_extra),
                        "measurement").ravel()
                    Hm[:, j] = (zp_p - zp_m) / (2 * h)
            if Hm.shape != (zp.size, x.size):
                err(name, "ژاکوبین اندازه‌گیری ابعاد نادرست دارد")
            return zp, Hm @ P @ Hm.T, ("H", Hm)
        # UKF / CKF sigma points
        if cls == "trackingUKF":
            alpha = float(np.asarray(fd["Alpha"]).ravel()[0])
            beta = float(np.asarray(fd["Beta"]).ravel()[0])
            kappa = float(np.asarray(fd["Kappa"]).ravel()[0])
        else:
            alpha, beta, kappa = 1.0, 0.0, 0.0
        n = x.size
        lam = alpha * alpha * (n + kappa) - n
        c = n + lam
        if c <= 0:
            err(name, "پارامترهای سیگما نامعتبرند")
        try:
            L = np.linalg.cholesky(c * P)
        except np.linalg.LinAlgError:
            err(name, "StateCovariance معین مثبت نیست")
        sig = [x]
        for j in range(n):
            sig.append(x + L[:, j])
        for j in range(n):
            sig.append(x - L[:, j])
        wm = np.full(2 * n + 1, 1.0 / (2 * c))
        wc = wm.copy()
        wm[0] = lam / c
        wc[0] = lam / c + (1 - alpha * alpha + beta)
        Z = []
        for s in sig:
            Z.append(mat(name, call(it, name, meas,
                                    [s.reshape(-1, 1)]
                                    + args_extra),
                         "measurement").ravel())
        Z = np.array(Z).T
        zp = Z @ wm
        dz = Z - zp[:, None]
        dx = np.array(sig).T - x[:, None]
        S = (dz * wc) @ dz.T
        Pxz = (dx * wc) @ dz.T
        return zp, S, ("Pxz", Pxz)

    def residual_core(it, name, fd, z, measparams):
        x = np.asarray(fd["State"], dtype=float).ravel()
        P = np.asarray(fd["StateCovariance"], dtype=float)
        zp, S0, gain_info = predicted_meas(
            it, name, fd, x, P, measparams)
        if z.size != zp.size:
            err(name, "بُعد اندازه‌گیری ناسازگار است")
        R = meas_noise(fd, zp.size)
        S = (S0 + S0.T) / 2 + R
        res = z - zp
        if fd.get("HasMeasurementWrapping"):
            # bounds from meas fcn second output if available
            try:
                outs = call(it, name, fd["MeasurementFcn"],
                            [x.reshape(-1, 1)] + list(measparams),
                            nout=2)
                bounds = mat(name, outs[1], "bounds")
                if bounds.shape == (zp.size, 2):
                    res = wrap_residual(res, bounds)
            except Exception:
                pass
        return x, P, zp, res, S, gain_info

    def measparams_of(name, a, fd):
        if len(a) == 2:
            return []
        if fd["FilterClass"] == "trackingKF":
            err(name, "trackingKF پارامتر اندازه‌گیری نمی‌گیرد")
        if len(a) != 3:
            err(name, "شمار ورودی نادرست است")
        v = a[2]
        if isinstance(v, CellArray):
            return list(v.flat_column_major())
        return [v]

    def b_correct(it, a):
        need("correct", a, 2, 3)
        fd = filter_of("correct", a[0])
        z = mat("correct", a[1], "zmeas").ravel()
        mp = measparams_of("correct", a, fd)
        x, P, zp, res, S, gain_info = residual_core(
            it, "correct", fd, z, mp)
        try:
            Sinv_res = np.linalg.solve(S, res)
            Sinv = np.linalg.inv(S)
        except np.linalg.LinAlgError:
            err("correct", "کوواریانس باقیمانده تکین است")
        kind, G = gain_info
        K = P @ G.T @ Sinv if kind == "H" else G @ Sinv
        x_new = x + K @ res
        if kind == "H":
            I = np.eye(x.size)
            P_new = (I - K @ G) @ P @ (I - K @ G).T + \
                K @ meas_noise(fd, z.size) @ K.T
        else:
            P_new = P - K @ S @ K.T
        P_new = (P_new + P_new.T) / 2
        return multi_out(it, [x_new.reshape(-1, 1), P_new])

    def b_residual(it, a):
        need("residual", a, 2, 3)
        fd = filter_of("residual", a[0])
        z = mat("residual", a[1], "zmeas")
        mp = measparams_of("residual", a, fd)
        if z.shape[1] == 1 or z.shape[0] == 1:
            zz = z.ravel()
            _x, _P, _zp, res, S, _g = residual_core(
                it, "residual", fd, zz, mp)
            return multi_out(it, [res.reshape(-1, 1), S])
        # columns are measurements
        res_cols, S = [], None
        for j in range(z.shape[1]):
            _x, _P, _zp, res, S, _g = residual_core(
                it, "residual", fd, z[:, j], mp)
            res_cols.append(res)
        return multi_out(it, [np.array(res_cols).T, S])

    def b_likelihood(it, a):
        need("likelihood", a, 2, 3)
        fd = filter_of("likelihood", a[0])
        z = mat("likelihood", a[1], "zmeas")
        mp = measparams_of("likelihood", a, fd)
        cols = [z.ravel()] if (z.shape[1] == 1
                               or z.shape[0] == 1) else \
            [z[:, j] for j in range(z.shape[1])]
        out = []
        for zz in cols:
            _x, _P, _zp, res, S, _g = residual_core(
                it, "likelihood", fd, zz, mp)
            sign, logdet = np.linalg.slogdet(S)
            if sign <= 0:
                err("likelihood",
                    "کوواریانس باقیمانده معین مثبت نیست")
            d2 = float(res @ np.linalg.solve(S, res))
            out.append(math.exp(-0.5 * (d2 + logdet
                                        + zz.size
                                        * math.log(2 * math.pi))))
        return np.array([out], dtype=float)

    # ---------- detection & init ----------
    def b_object_detection(it, a):
        need("objectDetection", a, 2, 20)
        t = scalar("objectDetection", a[0], "time",
                   nonnegative=True)
        meas = mat("objectDetection", a[1], "measurement")
        if meas.shape[1] != 1 and meas.shape[0] == 1:
            meas = meas.T
        if meas.shape[1] != 1 or meas.size == 0:
            err("objectDetection", "measurement بردار ستونی است")
        opts = parse_nv("objectDetection", a[2:],
                        ["MeasurementNoise", "SensorIndex",
                         "ObjectClassID", "ObjectClassParameters",
                         "MeasurementParameters",
                         "ObjectAttributes"])
        n = meas.shape[0]
        Rv = get_opt(opts, "MeasurementNoise")
        R = np.eye(n) if Rv is None else cov(
            "objectDetection", Rv, n, "MeasurementNoise")
        si = scalar("objectDetection",
                    get_opt(opts, "SensorIndex", 1.0),
                    "SensorIndex", positive=True)
        if si != int(si):
            err("objectDetection", "SensorIndex عدد صحیح مثبت است")
        oc = scalar("objectDetection",
                    get_opt(opts, "ObjectClassID", 0.0),
                    "ObjectClassID", nonnegative=True)
        mp = get_opt(opts, "MeasurementParameters")
        oa = get_opt(opts, "ObjectAttributes")
        ocp = get_opt(opts, "ObjectClassParameters")
        empty_cell = CellArray([])
        return struct_of({
            "FilterClass": "objectDetection",
            "Time": np.array([[t]]), "Measurement": meas,
            "MeasurementNoise": R,
            "SensorIndex": np.array([[si]]),
            "ObjectClassID": np.array([[oc]]),
            "ObjectClassParameters":
                np.zeros((0, 0)) if ocp is None else ocp,
            "MeasurementParameters":
                empty_cell if mp is None else mp,
            "ObjectAttributes":
                empty_cell if oa is None else oa})

    def detection_of(name, v):
        if is_struct(v) and "Measurement" in fields(v):
            fd = fields(v)
            meas = mat(name, fd["Measurement"],
                       "Measurement").ravel()
            R = fd.get("MeasurementNoise")
            R = np.eye(meas.size) if R is None else cov(
                name, R, meas.size, "MeasurementNoise")
            return meas, R, fd
        err(name, "objectDetection یا ساختار با Measurement و "
            "MeasurementNoise می‌خواهد")

    def init_state(name, meas, R, kind):
        """Position-only detection 1-3D -> state, P, d."""
        d = meas.size
        if d not in (1, 2, 3):
            err(name, "اندازه‌گیری مکانی 1 تا 3 بُعدی است")
        step = {"cv": 2, "ca": 3, "ct": None}[kind]
        if kind == "ct":
            if d != 2:
                err(name, "initct فقط اندازه‌گیری دوبعدی می‌گیرد")
            state = np.array([meas[0], 0, meas[1], 0, 0],
                             dtype=float)
            P = np.diag([R[0, 0], 100.0, R[1, 1], 100.0, 100.0])
            P[0, 2] = P[2, 0] = R[0, 1]
            return state, P, d
        n = step * d
        state = np.zeros(n)
        P = np.zeros((n, n))
        for i in range(d):
            state[step * i] = meas[i]
            P[step * i + 1, step * i + 1] = 100.0
            if kind == "ca":
                P[step * i + 2, step * i + 2] = 100.0
            for j in range(d):
                P[step * i, step * j] = R[i, j]
        return state, P, d

    def make_init(name, kind, cls):
        def f(it, a):
            need(name, a, 1, 20)
            meas, R, _fd = detection_of(name, a[0])
            state, P, d = init_state(name, meas, R, kind)
            extra = list(a[1:])
            if cls == "trackingKF":
                model = f"{d}D Constant " + (
                    "Velocity" if kind == "cv"
                    else "Acceleration")
                base = ["MotionModel", model, "State",
                        state.reshape(-1, 1), "StateCovariance",
                        P, "ProcessNoise", np.eye(d),
                        "MeasurementNoise", R]
                return b_tracking_kf(it, base + extra)
            trans = {"cv": "constvel", "ca": "constacc",
                     "ct": "constturn"}[kind]
            measf = {"cv": "cvmeas", "ca": "cameas",
                     "ct": "ctmeas"}[kind]
            base = [default_handle(trans),
                    default_handle(measf),
                    state.reshape(-1, 1),
                    "StateCovariance", P,
                    "ProcessNoise", np.eye(
                        d + 1 if kind == "ct" else d),
                    "MeasurementNoise", R]
            if cls == "trackingEKF":
                base += ["StateTransitionJacobianFcn",
                         default_handle(trans + "jac"),
                         "MeasurementJacobianFcn",
                         default_handle(measf + "jac")]
            return make_nonlinear(cls)(it, base + extra)
        return f

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("constvel", make_trans("constvel", "cv"),
        "s = constvel(state,dt) یا constvel(state,w,dt)\n"
        "پیش‌بینی سرعت ثابت؛ state با سطرهای [x;vx;y;vy;...] و "
        "dt پیش‌فرض 1. نویز w شتاب هر بُعد است.\n"
        "مثال: s = constvel([1;1;2;1])", (-1, 1))
    add("constveljac", make_trans_jac("constveljac", "cv"),
        "[J,Jw] = constveljac(state,dt)\n"
        "ژاکوبین انتقال سرعت ثابت و ژاکوبین نویز آن.\n"
        "مثال: J = constveljac([1;1;2;1],0.5)", (-1, 2))
    add("cvmeas", make_meas("cvmeas", "cv"),
        "[m,bounds] = cvmeas(state,frame,sensorpos,sensorvel,"
        "laxes) یا cvmeas(state,mp)\n"
        "اندازه‌گیری سرعت ثابت: rectangular برابر [x;y;z] و "
        "spherical برابر [az;el;r;rr] درجه/متر.\n"
        "مثال: m = cvmeas([1;10;2;20],'spherical')", (-1, 2))
    add("cvmeasjac", make_meas_jac("cvmeasjac", "cv"),
        "J = cvmeasjac(state,frame,...)\n"
        "ژاکوبین تحلیلی اندازه‌گیری سرعت ثابت.\n"
        "مثال: J = cvmeasjac([1;10;2;20])", (-1, 1))
    add("constacc", make_trans("constacc", "ca"),
        "s = constacc(state,dt) یا constacc(state,w,dt)\n"
        "پیش‌بینی شتاب ثابت؛ state با [x;vx;ax;y;vy;ay;...] و "
        "نویز w جرک هر بُعد است.\n"
        "مثال: s = constacc([1;1;1;2;1;0],0.5)", (-1, 1))
    add("constaccjac", make_trans_jac("constaccjac", "ca"),
        "[J,Jw] = constaccjac(state,dt)\n"
        "ژاکوبین انتقال شتاب ثابت و ژاکوبین نویز آن.\n"
        "مثال: J = constaccjac([1;1;1;2;1;0])", (-1, 2))
    add("cameas", make_meas("cameas", "ca"),
        "[m,bounds] = cameas(state,frame,...) یا cameas(state,mp)\n"
        "اندازه‌گیری شتاب ثابت، rectangular یا spherical.\n"
        "مثال: m = cameas([1;10;0;2;20;0])", (-1, 2))
    add("cameasjac", make_meas_jac("cameasjac", "ca"),
        "J = cameasjac(state,frame,...)\n"
        "ژاکوبین تحلیلی اندازه‌گیری شتاب ثابت.\n"
        "مثال: J = cameasjac([1;10;0;2;20;0],'spherical')",
        (-1, 1))
    add("constturn", make_trans("constturn", "ct"),
        "s = constturn(state,dt) یا constturn(state,w,dt)\n"
        "نرخ چرخش ثابت؛ state برابر [x;vx;y;vy;omega] (درجه بر "
        "ثانیه) یا صورت هفت‌مؤلفه‌ای با z و vz.\n"
        "مثال: s = constturn([500;0;0;100;12])", (-1, 1))
    add("constturnjac", make_trans_jac("constturnjac", "ct"),
        "[J,Jw] = constturnjac(state,dt)\n"
        "ژاکوبین تحلیلی انتقال نرخ چرخش ثابت.\n"
        "مثال: J = constturnjac([500;0;0;100;12])", (-1, 2))
    add("ctmeas", make_meas("ctmeas", "ct"),
        "[m,bounds] = ctmeas(state,frame,...) یا ctmeas(state,mp)\n"
        "اندازه‌گیری نرخ چرخش ثابت، rectangular یا spherical.\n"
        "مثال: m = ctmeas([1;10;2;20;5])", (-1, 2))
    add("ctmeasjac", make_meas_jac("ctmeasjac", "ct"),
        "J = ctmeasjac(state,frame,...)\n"
        "ژاکوبین تحلیلی اندازه‌گیری نرخ چرخش ثابت.\n"
        "مثال: J = ctmeasjac([1;10;2;20;5],'spherical')",
        (-1, 1))
    add("trackingKF", b_tracking_kf,
        "f = trackingKF('MotionModel',model,Name,Value)\n"
        "فیلتر کالمن خطی ردیابی (ساختار)؛ مدل‌های 1D/2D/3D "
        "Constant Velocity/Acceleration و Custom. predict و "
        "distance خانه روی آن دیسپچ نمی‌شوند.\n"
        "مثال: f = trackingKF('MotionModel',"
        "'2D Constant Velocity','State',[0;1;0;1])", (-1, 1))
    add("trackingEKF", make_nonlinear("trackingEKF"),
        "f = trackingEKF(@constvel,@cvmeas,state,Name,Value)\n"
        "فیلتر کالمن توسعه‌یافتهٔ ردیابی (ساختار) با "
        "StateCovariance و ProcessNoise و MeasurementNoise و "
        "دستگیره‌های ژاکوبین.\n"
        "مثال: f = trackingEKF(@constvel,@cvmeas,[0;0;0;0])",
        (-1, 1))
    add("trackingUKF", make_nonlinear("trackingUKF"),
        "f = trackingUKF(@constvel,@cvmeas,state,Name,Value)\n"
        "فیلتر کالمن بی‌بو (ساختار) با Alpha (1e-3) و Beta (2) "
        "و Kappa (0).\n"
        "مثال: f = trackingUKF(@constvel,@cvmeas,[0;0;0;0],"
        "'Alpha',1e-2)", (-1, 1))
    add("trackingCKF", make_nonlinear("trackingCKF"),
        "f = trackingCKF(@constvel,@cvmeas,state,Name,Value)\n"
        "فیلتر کالمن کوباتور (ساختار)؛ هم‌ارز UKF با Alpha=1 و "
        "Beta=0 و Kappa=0.\n"
        "مثال: f = trackingCKF(@constvel,@cvmeas,[0;0;0;0])",
        (-1, 1))
    add("correct", b_correct,
        "[x,P] = correct(filter,zmeas) یا correct(filter,zmeas,"
        "measparams)\n"
        "تصحیح حالت و کوواریانس با اندازه‌گیری؛ ساختار ورودی "
        "عوض نمی‌شود (ساختار است نه handle class).\n"
        "مثال: [x,P] = correct(trackingEKF(@constvel,@cvmeas,"
        "[0;0;0;0]),[1;1;0])", (-1, 2))
    add("likelihood", b_likelihood,
        "l = likelihood(filter,zmeas)\n"
        "درست‌نمایی گاوسی اندازه‌گیری زیر کوواریانس باقیمانده.\n"
        "مثال: l = likelihood(trackingKF(),[1;2])", (-1, 1))
    add("residual", b_residual,
        "[zres,S] = residual(filter,zmeas)\n"
        "باقیماندهٔ اندازه‌گیری و کوواریانس آن.\n"
        "مثال: [r,S] = residual(trackingKF(),[1;2])", (-1, 2))
    add("objectDetection", b_object_detection,
        "d = objectDetection(time,measurement,Name,Value)\n"
        "گزارش آشکارسازی (ساختار) با Time و Measurement و "
        "MeasurementNoise و SensorIndex و MeasurementParameters.\n"
        "مثال: d = objectDetection(0,[10;20],"
        "'MeasurementNoise',eye(2))", (-1, 1))
    for nm, kind, cls in (
            ("initcvkf", "cv", "trackingKF"),
            ("initcakf", "ca", "trackingKF"),
            ("initcvekf", "cv", "trackingEKF"),
            ("initcaekf", "ca", "trackingEKF"),
            ("initctekf", "ct", "trackingEKF"),
            ("initcvukf", "cv", "trackingUKF"),
            ("initcaukf", "ca", "trackingUKF"),
            ("initctukf", "ct", "trackingUKF")):
        add(nm, make_init(nm, kind, cls),
            f"f = {nm}(detection)\n"
            "ساخت فیلتر از آشکارسازی مکانی؛ سرعت/شتاب صفر و "
            "کوواریانس مؤلفه‌های نامقاس 100 است.\n"
            f"مثال: f = {nm}(objectDetection(0,[10;20]))",
            (-1, 1))
    return S
