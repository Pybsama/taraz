"""گام ۴۲۲ — نام‌های نبودهٔ خانوادهٔ Aerospace Toolbox
(Lane 2).

شاهد (fuzz422_aero.py، سه بذر 422422 و 2718 و 42): فازینگ
دیفرانسیلی گذر نخست خانوادهٔ هوا و فضا در برابر قرارداد مستند
MathWorks (فهرست واحدها و مثال‌های عددی صفحه‌های help هر
تابع) و مرجع مستقل بسته‌فرم در خود فازر (تعریف‌های دقیق
واحدها، جو ISA/US76 لایه‌ای با انتگرال هیدرواستاتیک، گرانش
نرمال WGS84 با فرمول Somigliana و سری ارتفاع Moritz، DCM
پسیو اینرسی‌به‌بدن و جبر کواترنیون Hamilton اسکالرنخست).
پیش از این گام هر ۲۶ نام زیر غایب بودند (exist صفر) و این
ماژول همان‌ها را واقعی می‌سازد و نام موجودی را override
نمی‌کند: یازده تبدیل واحد conv*، ‏atmosisa و atmoscira و
gravitywgs84 و machnumber و airspeed و dcm2angle و angle2dcm
و هشت تابع کواترنیون quatmultiply و quatinv و quatconj و
quatnorm و quatnormalize و quatrotate و quat2dcm و dcm2quat.

مانده‌های صادقانه در fuzz422-fa.md است: جدول دادهٔ CIRA-86
در دسترس نیست و atmoscira پس از وارسی ورودی‌ها خطای صریح
می‌دهد (عدد ساخته نمی‌شود)؛ پرچم‌های noatm و prec در روش
Exact ‏gravitywgs84 نیز خطای صریح می‌دهند. quatnorm جمع
مربع‌هاست (مثال مستند: quatnorm([.5 -.5 .5 0]) = 0.75) و
quatrotate چرخش پسیو است (مثال مستند:
quatrotate([1 0 1 0],[1 1 1]) = [-1 1 1]).
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    cat = "هوا و فضا"

    def err(msg):
        raise EvalError(msg)

    def num_mat(v, name, what):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or a.size == 0 or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(f"{name}: {what} ماتریس عددی حقیقی متناهی باشد")
        return np.asarray(a, dtype=float)

    def text_arg(v, name, what):
        t = text_of(v)
        if t is None:
            err(f"{name}: {what} رشته باشد")
        return t.strip()

    # ---------- unit conversions ----------
    FT, IN, MI, NMI = 0.3048, 0.0254, 1609.344, 1852.0
    LBM, LBF = 0.45359237, 4.4482216152605
    SLUG = LBF / FT
    FACTORS = {
        "convang": {"deg": math.pi / 180, "rad": 1.0,
                    "rev": 2 * math.pi},
        "convangvel": {"deg/s": math.pi / 180, "rad/s": 1.0,
                       "rpm": 2 * math.pi / 60},
        "convangacc": {"deg/s^2": math.pi / 180, "rad/s^2": 1.0,
                       "rpm/s": 2 * math.pi / 60},
        "convlength": {"ft": FT, "m": 1.0, "km": 1000.0,
                       "in": IN, "mi": MI, "naut mi": NMI},
        "convvel": {"ft/s": FT, "m/s": 1.0, "km/s": 1000.0,
                    "in/s": IN, "km/h": 1000 / 3600,
                    "mph": MI / 3600, "kts": NMI / 3600,
                    "ft/min": FT / 60},
        "convacc": {"ft/s^2": FT, "m/s^2": 1.0, "km/s^2": 1000.0,
                    "in/s^2": IN, "km/h-s": 1000 / 3600,
                    "mph/s": MI / 3600, "G's": 9.80665},
        "convmass": {"lbm": LBM, "kg": 1.0, "slug": SLUG},
        "convforce": {"lbf": LBF, "N": 1.0},
        "convpres": {"psi": LBF / IN ** 2, "Pa": 1.0,
                     "psf": LBF / FT ** 2, "atm": 101325.0},
        "convdensity": {"lbm/ft^3": LBM / FT ** 3, "kg/m^3": 1.0,
                        "slug/ft^3": SLUG / FT ** 3,
                        "lbm/in^3": LBM / IN ** 3},
    }

    def make_conv(name):
        table = FACTORS[name]

        def fn(it, a):
            if len(a) != 3:
                err(f"{name} سه ورودی می‌خواهد: "
                    f"y = {name}(values,fromUnit,toUnit)")
            v = num_mat(a[0], name, "values")
            u_from = text_arg(a[1], name, "fromUnit")
            u_to = text_arg(a[2], name, "toUnit")
            for u in (u_from, u_to):
                if u not in table:
                    err(f"{name}: واحد «{u}» مستند نیست؛ واحدها: "
                        + " و ".join(f"'{k}'" for k in table))
            return v * (table[u_from] / table[u_to])

        return fn

    def convtemp(it, a):
        if len(a) != 3:
            err("convtemp سه ورودی می‌خواهد: "
                "y = convtemp(values,fromUnit,toUnit)")
        v = num_mat(a[0], "convtemp", "values")
        u_from = text_arg(a[1], "convtemp", "fromUnit")
        u_to = text_arg(a[2], "convtemp", "toUnit")
        for u in (u_from, u_to):
            if u not in ("K", "F", "C", "R"):
                err(f"convtemp: واحد «{u}» مستند نیست؛ "
                    "واحدها 'K' و 'F' و 'C' و 'R' است")
        kelvin = {"K": v, "C": v + 273.15,
                  "F": (v - 32.0) * 5 / 9 + 273.15,
                  "R": v * 5 / 9}[u_from]
        return {"K": kelvin, "C": kelvin - 273.15,
                "F": (kelvin - 273.15) * 9 / 5 + 32.0,
                "R": kelvin * 9 / 5}[u_to]

    # ---------- atmosisa ----------
    # US76/ISA layers above sea level: (base height, base T,
    # lapse rate K/m); pressure integrated hydrostatically.
    ISA = [(0.0, 288.15, -0.0065), (11000.0, 216.65, 0.0),
           (20000.0, 216.65, 0.001), (32000.0, 228.65, 0.0028),
           (47000.0, 270.65, 0.0), (51000.0, 270.65, -0.0028),
           (71000.0, 214.65, -0.002)]
    R_AIR, G0, P0 = 287.05287, 9.80665, 101325.0

    def isa_one(h):
        if h < 0:
            t = 288.15 - 0.0065 * h
            p = P0 * (t / 288.15) ** (-G0 / (R_AIR * -0.0065))
            return t, p
        pb = P0
        for i, (hb, tb, lapse) in enumerate(ISA):
            top = ISA[i + 1][0] if i + 1 < len(ISA) else 84852.0
            hh = min(h, top)
            t = tb + lapse * (hh - hb)
            if lapse == 0:
                p = pb * math.exp(-G0 * (hh - hb) / (R_AIR * tb))
            else:
                p = pb * (t / tb) ** (-G0 / (R_AIR * lapse))
            if h <= top:
                return t, p
            pb = p
        return t, p

    def atmosisa(it, a):
        if not a:
            err("atmosisa دست‌کم یک ورودی می‌خواهد: "
                "[T,a,P,rho,nu] = atmosisa(height)")
        height = num_mat(a[0], "atmosisa", "height")
        extended, action = False, "Warning"
        rest = a[1:]
        if len(rest) % 2:
            err("atmosisa: گزینه‌ها جفت نام و مقدار باشند")
        for i in range(0, len(rest), 2):
            key = text_arg(rest[i], "atmosisa",
                           "نام گزینه").lower()
            if key == "extended":
                t = text_of(rest[i + 1])
                if t is not None:
                    if t.strip().lower() not in ("on", "off",
                                                  "true",
                                                  "false"):
                        err("atmosisa: extended ‏true/false یا "
                            "'on'/'off' باشد")
                    extended = t.strip().lower() in ("on", "true")
                else:
                    v = num_mat(rest[i + 1], "atmosisa",
                                "extended")
                    if v.size != 1 or v.ravel()[0] not in (0, 1):
                        err("atmosisa: extended ‏true/false باشد")
                    extended = bool(v.ravel()[0])
            elif key == "action":
                action = text_arg(rest[i + 1], "atmosisa",
                                  "action")
                if action.lower() not in ("warning", "none",
                                           "error"):
                    err("atmosisa: action یکی از 'Warning' و "
                        "'None' و 'Error' باشد")
                action = action.capitalize()
            else:
                err(f"atmosisa: گزینهٔ «{key}» مستند نیست؛ "
                    "'extended' و 'action' است")
        lo, hi = (-5000.0, 84852.0) if extended else (0.0, 20000.0)
        if extended and action == "Error" and (
                np.any(height < lo) or np.any(height > hi)):
            err("atmosisa: ارتفاع بیرون بازهٔ "
                f"[{lo:g}, {hi:g}] متر است")
        h = np.clip(height, lo, hi)
        t = np.empty_like(h)
        p = np.empty_like(h)
        for idx in np.ndindex(h.shape):
            t[idx], p[idx] = isa_one(float(h[idx]))
        rho = p / (R_AIR * t)
        snd = np.sqrt(1.4 * R_AIR * t)
        mu = 1.458e-6 * t ** 1.5 / (t + 110.4)
        return multi_out(it, [t, snd, p, rho, mu / rho])

    # ---------- atmoscira ----------
    def atmoscira(it, a):
        if len(a) < 3:
            err("atmoscira دست‌کم سه ورودی می‌خواهد: "
                "[T,pressureOrAltitude,zonalWind] = "
                "atmoscira(latitude,ctype,coord)")
        lat = num_mat(a[0], "atmoscira", "latitude")
        ctype = text_arg(a[1], "atmoscira", "ctype")
        if ctype.lower() not in ("pressure", "gpheight"):
            err("atmoscira: ctype یکی از 'Pressure' و "
                "'GPHeight' باشد")
        coord = num_mat(a[2], "atmoscira", "coord")
        if ctype.lower() == "pressure" and np.any(coord <= 0):
            err("atmoscira: coord فشاری مثبت باشد")
        if ctype.lower() == "gpheight" and np.any(coord < 0):
            err("atmoscira: coord ارتفاعی نامنفی باشد")
        month = None
        for v in a[3:]:
            t = text_of(v)
            if t is not None:
                if t.strip().lower() not in (
                        "monthly", "annual", "warning", "none",
                        "error"):
                    err(f"atmoscira: گزینهٔ «{t.strip()}» مستند "
                        "نیست؛ 'Monthly' و 'Annual' و action "
                        "است")
            else:
                m = num_mat(v, "atmoscira", "month")
                if m.size != 1 or m.ravel()[0] != int(
                        m.ravel()[0]) \
                        or not 1 <= m.ravel()[0] <= 12:
                    err("atmoscira: month عدد صحیح ۱ تا ۱۲ باشد")
                month = int(m.ravel()[0])
        if np.any(np.abs(lat) > 90):
            err("atmoscira: latitude در [-90, 90] درجه باشد")
        # The CIRA-86 climatology is a data table (latitude x
        # level x month); without the table any number would be
        # invented, so this is an explicit error, catalogued in
        # fuzz422-fa.md as D1.
        err("atmoscira: جدول دادهٔ CIRA-86 در تراز حاضر نیست و "
            "عدد ساخته نمی‌شود (نقص D1 در fuzz422-fa.md)")

    # ---------- gravitywgs84 ----------
    WGS_A, WGS_F = 6378137.0, 1 / 298.257223563
    WGS_B = WGS_A * (1 - WGS_F)
    GAMMA_E, GAMMA_P = 9.7803253359, 9.8321849378
    OMEGA, GM = 7.292115e-5, 3.986004418e14
    WGS_M = OMEGA ** 2 * WGS_A ** 2 * WGS_B / GM
    WGS_E = math.sqrt(WGS_A ** 2 - WGS_B ** 2)

    def _q_series(u):
        # q(u) of the normal potential, series in E/u (the
        # closed form cancels catastrophically at u ~ b)
        t = WGS_E / u
        t2 = t * t
        return t ** 3 * (2 / 15 - 4 / 35 * t2 + 2 / 21 * t2 ** 2
                         - 4 / 45 * t2 ** 3)

    _Q0 = _q_series(WGS_B)

    def _potential(p, z):
        d = p * p + z * z - WGS_E ** 2
        u2 = 0.5 * (d + math.sqrt(d * d + 4 * WGS_E ** 2 * z * z))
        u = math.sqrt(max(u2, 1e-9))
        sin_b = z / u
        cos_b = p / math.sqrt(u2 + WGS_E ** 2)
        return (GM / WGS_E) * math.atan(WGS_E / u) \
            + 0.5 * OMEGA ** 2 * WGS_A ** 2 \
            * (_q_series(u) / _Q0) * (sin_b ** 2 - 1 / 3) \
            + 0.5 * OMEGA ** 2 * (u2 + WGS_E ** 2) * cos_b ** 2

    def _gravity_exact_one(h, lat_deg, nocent):
        phi = math.radians(lat_deg)
        e2 = WGS_F * (2 - WGS_F)
        n = WGS_A / math.sqrt(1 - e2 * math.sin(phi) ** 2)
        p = (n + h) * math.cos(phi)
        z = (n * (1 - e2) + h) * math.sin(phi)
        d = 0.1
        gp = (_potential(p + d, z)
              - _potential(p - d, z)) / (2 * d)
        gz = (_potential(p, z + d)
              - _potential(p, z - d)) / (2 * d)
        # NED components: down = (-cos, -sin), north =
        # (-sin, cos) in the (p, z) meridian plane
        gd = -gp * math.cos(phi) - gz * math.sin(phi)
        gn = -gp * math.sin(phi) + gz * math.cos(phi)
        if nocent:
            # remove the centrifugal acceleration omega^2 * p
            gd += OMEGA ** 2 * p * math.cos(phi)
            gn += OMEGA ** 2 * p * math.sin(phi)
        return gd, gn

    def _gravity_taylor(h, lat_deg):
        phi = np.radians(lat_deg)
        c, s = np.cos(phi), np.sin(phi)
        g0 = (WGS_A * GAMMA_E * c ** 2
              + WGS_B * GAMMA_P * s ** 2) \
            / np.sqrt(WGS_A ** 2 * c ** 2 + WGS_B ** 2 * s ** 2)
        return g0 * (1 - (2 * h / WGS_A)
                     * (1 + WGS_F + WGS_M - 2 * WGS_F * s ** 2)
                     + 3 * (h / WGS_A) ** 2)

    def gravitywgs84(it, a):
        if len(a) < 2:
            err("gravitywgs84 دست‌کم دو ورودی می‌خواهد: "
                "g = gravitywgs84(h,lat)")
        h = num_mat(a[0], "gravitywgs84", "h")
        lat = num_mat(a[1], "gravitywgs84", "lat")
        try:
            h, lat = np.broadcast_arrays(h, lat)
        except ValueError:
            err("gravitywgs84: h و lat هم‌اندازه باشند")
        if np.any(np.abs(lat) > 90):
            err("gravitywgs84: lat در [-90, 90] درجه باشد")
        method, action, flags = "TaylorSeries", "Warning", None
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            lon = num_mat(rest.pop(0), "gravitywgs84", "lon")
            try:
                np.broadcast_arrays(h, lon)
            except ValueError:
                err("gravitywgs84: lon هم‌اندازهٔ h و lat باشد")
        if rest:
            method = text_arg(rest.pop(0), "gravitywgs84",
                              "method")
            if method not in ("TaylorSeries", "CloseApprox",
                              "Exact"):
                err("gravitywgs84: method یکی از "
                    "'TaylorSeries' و 'CloseApprox' و 'Exact' "
                    "باشد")
        if rest and text_of(rest[0]) is None:
            flags = num_mat(rest.pop(0), "gravitywgs84",
                            "[noatm nocent prec jd]")
            if flags.size != 4:
                err("gravitywgs84: بردار پرچم چهار عنصر "
                    "[noatm nocent prec jd] باشد")
            flags = flags.ravel()
        if rest:
            action = text_arg(rest.pop(0), "gravitywgs84",
                              "action")
            if action.lower() not in ("warning", "none",
                                       "error"):
                err("gravitywgs84: action یکی از 'Warning' و "
                    "'None' و 'Error' باشد")
        if rest:
            err("gravitywgs84: ورودی اضافه داده شده است")
        if action.lower() == "error" and (
                np.any(h > 20000) or np.any(h < -5000)):
            err("gravitywgs84: h بیرون بازهٔ [-5000, 20000] "
                "متر است")
        nocent = False
        if flags is not None:
            if flags[0]:
                err("gravitywgs84: تصحیح جو (noatm) ساخته "
                    "نشده است (نقص D2 در fuzz422-fa.md)")
            if flags[2]:
                err("gravitywgs84: پیش‌روی قاب (prec) ساخته "
                    "نشده است (نقص D2 در fuzz422-fa.md)")
            nocent = bool(flags[1])
        if method == "TaylorSeries":
            if nocent:
                err("gravitywgs84: nocent فقط در روش Exact "
                    "است")
            return _gravity_taylor(h, lat)
        gd = np.empty_like(h)
        gn = np.empty_like(h)
        for idx in np.ndindex(h.shape):
            gd[idx], gn[idx] = _gravity_exact_one(
                float(h[idx]), float(lat[idx]), nocent)
        if method == "CloseApprox":
            return gd
        return multi_out(it, [gd, gn])

    # ---------- airspeed / machnumber ----------
    def _velocities(v, name):
        vel = num_mat(v, name, "velocities")
        if vel.shape[1] != 3:
            err(f"{name}: velocities ماتریس m-by-3 باشد")
        return vel

    def airspeed(it, a):
        if len(a) != 1:
            err("airspeed یک ورودی می‌خواهد: "
                "as = airspeed(velocities)")
        vel = _velocities(a[0], "airspeed")
        return np.linalg.norm(vel, axis=1).reshape(-1, 1)

    def machnumber(it, a):
        if len(a) != 2:
            err("machnumber دو ورودی می‌خواهد: "
                "mach = machnumber(velocities,speed_of_sound)")
        vel = _velocities(a[0], "machnumber")
        sos = num_mat(a[1], "machnumber", "speed_of_sound")
        if np.any(sos <= 0):
            err("machnumber: speed_of_sound مثبت باشد")
        spd = np.linalg.norm(vel, axis=1)
        if vel.shape[0] == 1:
            return spd[0] / sos
        if sos.size == 1:
            return (spd / sos.ravel()[0]).reshape(-1, 1)
        if sos.size != vel.shape[0]:
            err("machnumber: شمار سرعت‌های صوت با شمار "
                "بردارهای سرعت برابر باشد")
        return (spd / sos.ravel()).reshape(-1, 1)

    # ---------- DCM / Euler angles ----------
    SEQS = ("ZYX", "ZYZ", "ZXY", "ZXZ", "YXZ", "YXY", "YZX",
            "YZY", "XYZ", "XYX", "XZY", "XZX")
    AXIS = {"X": 0, "Y": 1, "Z": 2}

    def _seq_arg(v, name):
        seq = text_arg(v, name, "rotationSequence").upper()
        if seq not in SEQS:
            err(f"{name}: rotationSequence یکی از "
                + " و ".join(f"'{s}'" for s in SEQS) + " باشد")
        return seq

    def _passive(axis, ang):
        c, s = math.cos(ang), math.sin(ang)
        if axis == "X":
            return np.array([[1, 0, 0], [0, c, s], [0, -s, c]],
                            dtype=float)
        if axis == "Y":
            return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]],
                            dtype=float)
        return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]],
                        dtype=float)

    def angle2dcm(it, a):
        if len(a) not in (3, 4):
            err("angle2dcm سه یا چهار ورودی می‌خواهد: "
                "dcm = angle2dcm(ang1,ang2,ang3,sequence)")
        angs = [num_mat(v, "angle2dcm", f"ang{i + 1}")
                for i, v in enumerate(a[:3])]
        if any(v.shape[1] != 1 for v in angs):
            err("angle2dcm: هر زاویه بردار ستونی m-by-1 باشد")
        try:
            angs = np.broadcast_arrays(*angs)
        except ValueError:
            err("angle2dcm: شمار زاویه‌ها برابر باشد")
        seq = _seq_arg(a[3], "angle2dcm") if len(a) == 4 \
            else "ZYX"
        m = angs[0].shape[0]
        out = np.empty((3, 3, m))
        for i in range(m):
            d = np.eye(3)
            for axis, v in zip(seq, angs):
                d = _passive(axis, float(v[i, 0])) @ d
            out[:, :, i] = d
        return out

    def dcm2angle(it, a):
        if len(a) not in (1, 2):
            err("dcm2angle یک یا دو ورودی می‌خواهد: "
                "[ang1,ang2,ang3] = dcm2angle(dcm,sequence)")
        raw = as_array(a[0])
        if isinstance(raw, str) \
                or not isinstance(raw, np.ndarray) \
                or raw.dtype == object or np.iscomplexobj(raw) \
                or not np.all(np.isfinite(raw)) \
                or raw.shape[:2] != (3, 3) or raw.ndim not in (2, 3):
            err("dcm2angle: dcm ماتریس 3-by-3 یا 3-by-3-by-m "
                "حقیقی متناهی باشد")
        dcm = np.asarray(raw, dtype=float)
        if dcm.ndim == 2:
            dcm = dcm.reshape(3, 3, 1)
        seq = _seq_arg(a[1], "dcm2angle") if len(a) == 2 \
            else "ZYX"
        i, j = AXIS[seq[0]], AXIS[seq[1]]
        k = 3 - i - j
        perm = [i, j, k]
        eps = 1
        for x in range(3):
            for y in range(x + 1, 3):
                if perm[x] > perm[y]:
                    eps = -eps
        m = dcm.shape[2]
        out = [np.empty((m, 1)) for _ in range(3)]
        for n in range(m):
            d = dcm[:, :, n]
            if seq[0] != seq[2]:
                ang1 = math.atan2(-eps * d[k, j], d[k, k])
                ang2 = math.asin(max(-1.0, min(
                    1.0, eps * d[k, i])))
                ang3 = math.atan2(-eps * d[j, i], d[i, i])
            else:
                ang1 = math.atan2(d[i, j], -eps * d[i, k])
                ang2 = math.acos(max(-1.0, min(1.0, d[i, i])))
                ang3 = math.atan2(d[j, i], eps * d[k, i])
            out[0][n, 0], out[1][n, 0], out[2][n, 0] = \
                ang1, ang2, ang3
        return multi_out(it, out)

    # ---------- quaternions (scalar-first, passive) ----------
    def _quats(v, name, what="q"):
        q = num_mat(v, name, what)
        if q.shape[1] != 4:
            err(f"{name}: {what} ماتریس m-by-4 باشد "
                "(اسکالر در ستون نخست)")
        return q

    def _broadcast_rows(x, y, name):
        if x.shape[0] == y.shape[0]:
            return x, y
        if x.shape[0] == 1:
            return np.repeat(x, y.shape[0], axis=0), y
        if y.shape[0] == 1:
            return x, np.repeat(y, x.shape[0], axis=0)
        err(f"{name}: شمار سطرهای دو ورودی برابر یا یکی "
            "تک‌سطر باشد")

    def _qmul_rows(q, r):
        return np.column_stack([
            q[:, 0] * r[:, 0] - np.sum(q[:, 1:] * r[:, 1:],
                                       axis=1),
            q[:, 0:1] * r[:, 1:] + r[:, 0:1] * q[:, 1:]
            + np.cross(q[:, 1:], r[:, 1:])])

    def quatmultiply(it, a):
        if len(a) not in (1, 2):
            err("quatmultiply یک یا دو ورودی می‌خواهد: "
                "qp = quatmultiply(q,r)")
        q = _quats(a[0], "quatmultiply")
        r = _quats(a[1], "quatmultiply", "r") if len(a) == 2 \
            else q
        q, r = _broadcast_rows(q, r, "quatmultiply")
        return _qmul_rows(q, r)

    def quatconj(it, a):
        if len(a) != 1:
            err("quatconj یک ورودی می‌خواهد: qc = quatconj(q)")
        return _quats(a[0], "quatconj") * [1, -1, -1, -1]

    def quatnorm(it, a):
        if len(a) != 1:
            err("quatnorm یک ورودی می‌خواهد: n = quatnorm(q)")
        q = _quats(a[0], "quatnorm")
        return np.sum(q ** 2, axis=1).reshape(-1, 1)

    def _unit_quats(v, name):
        q = _quats(v, name)
        n = np.linalg.norm(q, axis=1)
        if np.any(n == 0):
            err(f"{name}: کواترنیون صفر مجاز نیست")
        return q, n

    def quatnormalize(it, a):
        if len(a) != 1:
            err("quatnormalize یک ورودی می‌خواهد: "
                "qn = quatnormalize(q)")
        q, n = _unit_quats(a[0], "quatnormalize")
        return q / n.reshape(-1, 1)

    def quatinv(it, a):
        if len(a) != 1:
            err("quatinv یک ورودی می‌خواهد: qi = quatinv(q)")
        q, n = _unit_quats(a[0], "quatinv")
        return (q * [1, -1, -1, -1]) / (n ** 2).reshape(-1, 1)

    def _quat_dcm(qn):
        w, x, y, z = qn
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y + w * z),
             2 * (x * z - w * y)],
            [2 * (x * y - w * z), 1 - 2 * (x * x + z * z),
             2 * (y * z + w * x)],
            [2 * (x * z + w * y), 2 * (y * z - w * x),
             1 - 2 * (x * x + y * y)]])

    def quat2dcm(it, a):
        if len(a) != 1:
            err("quat2dcm یک ورودی می‌خواهد: dcm = quat2dcm(q)")
        q, n = _unit_quats(a[0], "quat2dcm")
        q = q / n.reshape(-1, 1)
        out = np.empty((3, 3, q.shape[0]))
        for i in range(q.shape[0]):
            out[:, :, i] = _quat_dcm(q[i])
        return out

    def quatrotate(it, a):
        if len(a) != 2:
            err("quatrotate دو ورودی می‌خواهد: "
                "n = quatrotate(q,r)")
        q, n = _unit_quats(a[0], "quatrotate")
        q = q / n.reshape(-1, 1)
        r = num_mat(a[1], "quatrotate", "r")
        if r.shape[1] != 3:
            err("quatrotate: r ماتریس m-by-3 باشد")
        q, r = _broadcast_rows(q, r, "quatrotate")
        return np.array([_quat_dcm(q[i]) @ r[i]
                         for i in range(q.shape[0])])

    def dcm2quat(it, a):
        if len(a) != 1:
            err("dcm2quat یک ورودی می‌خواهد: q = dcm2quat(dcm)")
        raw = as_array(a[0])
        if isinstance(raw, str) \
                or not isinstance(raw, np.ndarray) \
                or raw.dtype == object or np.iscomplexobj(raw) \
                or not np.all(np.isfinite(raw)) \
                or raw.shape[:2] != (3, 3) \
                or raw.ndim not in (2, 3):
            err("dcm2quat: dcm ماتریس 3-by-3 یا 3-by-3-by-m "
                "حقیقی متناهی باشد")
        dcm = np.asarray(raw, dtype=float)
        if dcm.ndim == 2:
            dcm = dcm.reshape(3, 3, 1)
        out = np.empty((dcm.shape[2], 4))
        for n in range(dcm.shape[2]):
            # extract from the transpose: quat2dcm is the
            # passive (inertial-to-body) matrix
            m = dcm[:, :, n].T
            tr = np.trace(m)
            if tr > 0:
                s = math.sqrt(tr + 1.0) * 2
                q = np.array([0.25 * s,
                              (m[2, 1] - m[1, 2]) / s,
                              (m[0, 2] - m[2, 0]) / s,
                              (m[1, 0] - m[0, 1]) / s])
            else:
                diag = [m[0, 0], m[1, 1], m[2, 2]]
                i = int(np.argmax(diag))
                j, k = (i + 1) % 3, (i + 2) % 3
                s = math.sqrt(max(0.0, 1.0 + diag[i]
                                  - diag[j] - diag[k])) * 2
                if s == 0:
                    err("dcm2quat: dcm ماتریس چرخش نیست")
                q = np.empty(4)
                q[0] = (m[k, j] - m[j, k]) / s
                q[i + 1] = 0.25 * s
                q[j + 1] = (m[j, i] + m[i, j]) / s
                q[k + 1] = (m[k, i] + m[i, k]) / s
            q = q / np.linalg.norm(q)
            if q[0] < 0 or (q[0] == 0 and next(
                    (v for v in q[1:] if v != 0), 0) < 0):
                q = -q
            out[n] = q
        return out

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    conv_help = {
        "convang": ("deg و rad و rev", "convang(180,'deg','rad')"),
        "convvel": ("ft/s و m/s و km/s و in/s و km/h و mph و "
                    "kts و ft/min",
                    "convvel(250,'kts','m/s')"),
        "convacc": ("ft/s^2 و m/s^2 و km/s^2 و in/s^2 و "
                    "km/h-s و mph/s و G's",
                    "convacc(1,'G''s','m/s^2')"),
        "convlength": ("ft و m و km و in و mi و naut mi",
                       "convlength(35000,'ft','m')"),
        "convmass": ("lbm و kg و slug",
                     "convmass([3 1 5],'lbm','kg')"),
        "convforce": ("lbf و N", "convforce([120 1 5],'lbf','N')"),
        "convpres": ("psi و Pa و psf و atm",
                     "convpres([14.696 35],'psi','atm')"),
        "convdensity": ("lbm/ft^3 و kg/m^3 و slug/ft^3 و "
                        "lbm/in^3",
                        "convdensity(0.3,'lbm/ft^3','kg/m^3')"),
        "convangvel": ("deg/s و rad/s و rpm",
                       "convangvel(60,'rpm','rad/s')"),
        "convangacc": ("deg/s^2 و rad/s^2 و rpm/s",
                       "convangacc(1,'rpm/s','rad/s^2')"),
    }
    for nm, (units, example) in conv_help.items():
        add(nm, make_conv(nm),
            f"y = {nm}(values,fromUnit,toUnit)\nتبدیل واحد "
            f"با عامل‌های تعریف دقیق؛ واحدهای مستند: {units}."
            f"\nمثال: y = {example}", (3, 1))
    add("convtemp", convtemp,
        "y = convtemp(values,fromUnit,toUnit)\nتبدیل دما میان "
        "'K' و 'F' و 'C' و 'R'.\nمثال: "
        "y = convtemp([0 100 15],'C','F')", (3, 1))
    add("atmosisa", atmosisa,
        "[T,a,P,rho,nu] = atmosisa(height)\nجو استاندارد "
        "ISA/US76 بر حسب ارتفاع ژئوپتانسیل (متر): دما (K) و "
        "سرعت صوت (m/s) و فشار (Pa) و چگالی (kg/m^3) و "
        "گرانروی سینماتیکی (m^2/s). پیش‌فرض بازهٔ [0, 20000] "
        "و بیرون آن بریده می‌شود؛ با 'extended',true بازهٔ "
        "[-5000, 84852] و 'action','Error' بیرون بازه خطا "
        "می‌دهد.\nمثال: [T,a,P,rho] = atmosisa(1000)", (-1, 5))
    add("atmoscira", atmoscira,
        "[T,pressureOrAltitude,zonalWind] = "
        "atmoscira(latitude,ctype,coord,mtype,month)\nمدل "
        "CIRA-86؛ جدول دادهٔ آن در تراز حاضر نیست و پس از "
        "وارسی ورودی‌ها خطای صریح می‌دهد و عدد ساخته "
        "نمی‌شود (نقص D1 در fuzz422-fa.md).\n"
        "مثال: e = exist('atmoscira')", (-1, 3))
    add("gravitywgs84", gravitywgs84,
        "g = gravitywgs84(h,lat) یا "
        "[gn,gt] = gravitywgs84(h,lat,lon,'Exact',"
        "[noatm nocent prec jd])\nگرانش WGS84 (m/s^2) بر حسب "
        "ارتفاع (متر) و عرض ژئودتیک (درجه). پیش‌فرض "
        "TaylorSeries (Somigliana و سری ارتفاع)؛ "
        "'CloseApprox' و 'Exact' از پتانسیل نرمال بیضوی و "
        "Exact مؤلفهٔ مماسی شمالی را نیز می‌دهد. پرچم‌های "
        "noatm و prec ساخته نشده‌اند و خطای صریح می‌دهند "
        "(نقص D2).\nمثال: g = gravitywgs84(5000,55)", (-1, 2))
    add("machnumber", machnumber,
        "mach = machnumber(velocities,speed_of_sound)\nعدد "
        "ماخ از بردارهای سرعت m-by-3 و سرعت صوت؛ یک بردار "
        "با چند سرعت صوت شکل سرعت صوت را می‌گیرد.\nمثال: "
        "mach = machnumber([50 20 6],340)", (2, 1))
    add("airspeed", airspeed,
        "as = airspeed(velocities)\nسرعت هوا از بردارهای "
        "سرعت دکارتی m-by-3 (نرم هر سطر، ستون m-by-1).\n"
        "مثال: as = airspeed([50 20 6;5 0.5 2])", (1, 1))
    add("angle2dcm", angle2dcm,
        "dcm = angle2dcm(ang1,ang2,ang3,sequence)\nماتریس "
        "کسینوس جهت پسیو (اینرسی‌به‌بدن) از سه زاویهٔ "
        "چرخش ذاتی راست‌دست (رادیان)؛ توالی پیش‌فرض 'ZYX' "
        "و خروجی 3-by-3-by-m است.\nمثال: "
        "dcm = angle2dcm(0.3,0.2,0.1)", (-1, 1))
    add("dcm2angle", dcm2angle,
        "[ang1,ang2,ang3] = dcm2angle(dcm,sequence)\nزاویه‌های "
        "چرخش از DCM پسیو؛ توالی پیش‌فرض 'ZYX'، زاویهٔ میانی "
        "در توالی‌های Tait-Bryan در ±π/2 و در توالی‌های "
        "proper در [0, π] است.\nمثال: "
        "[yaw,pitch,roll] = dcm2angle(eye(3))", (-1, 3))
    add("quatmultiply", quatmultiply,
        "qp = quatmultiply(q,r)\nحاصل‌ضرب Hamilton دو "
        "کواترنیون اسکالرنخست m-by-4؛ تک‌سطر پخش می‌شود و "
        "quatmultiply(q) مربع q است.\nمثال: "
        "qp = quatmultiply([1 0 1 0],[1 0.5 0.5 0.75])",
        (-1, 1))
    add("quatinv", quatinv,
        "qi = quatinv(q)\nوارون کواترنیون: مزدوج تقسیم بر "
        "جمع مربع‌ها؛ کواترنیون صفر خطاست.\nمثال: "
        "qi = quatinv([1 0 1 0])", (1, 1))
    add("quatconj", quatconj,
        "qc = quatconj(q)\nمزدوج کواترنیون اسکالرنخست "
        "m-by-4.\nمثال: qc = quatconj([1 2 3 4])", (1, 1))
    add("quatnorm", quatnorm,
        "n = quatnorm(q)\nنرم کواترنیون یعنی جمع مربع‌های "
        "چهار مؤلفه (نه جذر آن)؛ خروجی ستون m-by-1 است.\n"
        "مثال: n = quatnorm([.5 -.5 .5 0])", (1, 1))
    add("quatnormalize", quatnormalize,
        "qn = quatnormalize(q)\nنرمال‌سازی هر سطر کواترنیون "
        "m-by-4 به نرم اقلیدسی یک؛ صفر خطاست.\nمثال: "
        "qn = quatnormalize([1 0 1 0])", (1, 1))
    add("quatrotate", quatrotate,
        "n = quatrotate(q,r)\nچرخش پسیو بردارهای r ‏(m-by-3) "
        "با کواترنیون‌های q ‏(m-by-4، اسکالرنخست، پیش از "
        "چرخش نرمال می‌شوند)؛ تک‌سطر پخش می‌شود.\nمثال: "
        "n = quatrotate([1 0 1 0],[1 1 1])", (2, 1))
    add("quat2dcm", quat2dcm,
        "dcm = quat2dcm(q)\nDCM پسیو اینرسی‌به‌بدن از "
        "کواترنیون‌های اسکالرنخست m-by-4 (نرمال می‌شوند)؛ "
        "خروجی 3-by-3-by-m است.\nمثال: "
        "dcm = quat2dcm([1 0 0 0])", (1, 1))
    add("dcm2quat", dcm2quat,
        "q = dcm2quat(dcm)\nکواترنیون اسکالرنخست از DCM "
        "پسیو 3-by-3 یا 3-by-3-by-m؛ علامت چنان است که "
        "مؤلفهٔ اسکالر نامنفی باشد.\nمثال: "
        "q = dcm2quat(eye(3))", (1, 1))
    return S
