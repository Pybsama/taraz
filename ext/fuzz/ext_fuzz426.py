"""گام ۴۲۶ — نام‌های نبودهٔ خانوادهٔ Mapping Toolbox، ژئودزی
(Lane 2).

شاهد (fuzz426_map.py، سه بذر 426426 و 2718 و 42): فازینگ
دیفرانسیلی گذر نخست ژئودزی نقشه‌برداری در برابر قرارداد
مستند MathWorks (صورت‌ها و مثال‌های عددی صفحه‌های distance
و azimuth و reckon و deg2km و egm96geoid) و مرجع مستقل در
خود فازر (دایرهٔ بزرگ با بردارهای سه‌بعدی و پایهٔ ENU،
ژئودزیک بیضوی با انتگرال RK4 معادلهٔ دیفرانسیل ژئودزیک و
شلیک برای مسئلهٔ وارون، خط رامب با انتگرال آزیموت ثابت،
تعریف دقیق واحدها و انتگرال عددی مساحت و حجم بیضوی).
پیش از این گام هر ۲۷ نام زیر غایب بودند (exist صفر) و این
ماژول همان‌ها را واقعی می‌سازد و نام موجودی را override
نمی‌کند: distance و azimuth و reckon و antipode و
referenceEllipsoid و wgs84Ellipsoid و referenceSphere و
geoidheight و egm96geoid و هجده تبدیل فاصلهٔ کروی deg2km
و km2deg و deg2nm و nm2deg و deg2sm و sm2deg و rad2km و
km2rad و rad2nm و nm2rad و rad2sm و sm2rad و km2nm و
nm2km و km2sm و sm2km و nm2sm و sm2nm.

پیاده‌سازی این‌جا با سری Vincenty برای ژئودزیک بیضوی و
فرم بستهٔ عرض ایزومتریک و کمان نصف‌النهاری برای رامب است،
نه الگوریتم فازر. مانده‌های صادقانه در fuzz426-fa.md است:
جدول شبکهٔ EGM96 در دسترس نیست و geoidheight و egm96geoid
پس از وارسی ورودی خطای صریح می‌دهند (عدد ساخته نمی‌شود)؛
شعاع کرهٔ اجرام منظومه جز earth و mars و جدول EPSG
بیضوی‌ها جز wgs84 و grs80 نیز خطای صریح می‌دهند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    cat = "نقشه‌برداری و ژئودزی"
    D2R = math.pi / 180.0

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

    def broadcast(name, mats):
        shape = None
        for m in mats:
            if m.size != 1:
                if shape is None:
                    shape = m.shape
                elif m.shape != shape:
                    err(f"{name}: اندازهٔ ورودی‌ها ناسازگار است")
        if shape is None:
            shape = (1, 1)
        return [np.broadcast_to(m, shape).astype(float)
                for m in mats], shape

    def check_lat(name, lat_deg):
        if np.any(np.abs(lat_deg) > 90.0):
            err(f"{name}: عرض جغرافیایی در [-90, 90] درجه باشد")

    def wrap180(x):
        return (x + 180.0) % 360.0 - 180.0

    # ---------- ellipsoid model ----------
    # (a in metres, inverse flattening, code, name)
    ELLIPSOIDS = {
        "wgs84": (6378137.0, 298.257223563, 7030,
                  "World Geodetic System 1984"),
        "grs80": (6378137.0, 298.257222101, 7019,
                  "Geodetic Reference System 1980"),
    }
    CODES = {7030: "wgs84", 7019: "grs80"}
    # length unit -> (metres per unit, canonical LengthUnit)
    UNITS = {
        "m": (1.0, "meter"), "meter": (1.0, "meter"),
        "meters": (1.0, "meter"), "metre": (1.0, "meter"),
        "km": (1000.0, "kilometer"),
        "kilometer": (1000.0, "kilometer"),
        "kilometers": (1000.0, "kilometer"),
        "kilometre": (1000.0, "kilometer"),
        "nm": (1852.0, "nautical mile"),
        "nautical mile": (1852.0, "nautical mile"),
        "mi": (1609.344, "mile"), "mile": (1609.344, "mile"),
        "sm": (1609.344, "mile"),
        "ft": (0.3048, "foot"), "foot": (0.3048, "foot"),
        "feet": (0.3048, "foot"),
    }

    def unit_of(v, name):
        u = text_arg(v, name, "واحد طول").lower()
        if u not in UNITS:
            err(f"{name}: واحد طول «{u}» شناخته نیست")
        return UNITS[u]

    def ellipsoid_struct(a, invf, code, name, length_unit,
                         radius=None):
        f = 1.0 / invf if math.isfinite(invf) else 0.0
        b = a * (1.0 - f)
        e = math.sqrt(max(0.0, 1.0 - (b / a) ** 2)) if a else 0.0
        if e == 0.0:
            area = 4.0 * math.pi * a * a
        else:
            area = 2.0 * math.pi * a * a * (
                1.0 + (1.0 - e * e) / e * math.atanh(e))
        vals = {
            "Code": float(code), "Name": name,
            "LengthUnit": length_unit,
            "SemimajorAxis": a, "SemiminorAxis": b,
            "InverseFlattening": invf, "Eccentricity": e,
            "Flattening": f,
            "ThirdFlattening": f / (2.0 - f) if f else 0.0,
            "MeanRadius": (2.0 * a + b) / 3.0,
            "SurfaceArea": area,
            "Volume": 4.0 / 3.0 * math.pi * a * a * b,
        }
        fields = []
        row = {}
        if radius is not None:
            fields.append("Radius")
            row["Radius"] = np.array([[float(radius)]])
        for k, v in vals.items():
            fields.append(k)
            row[k] = v if isinstance(v, str) \
                else np.array([[float(v)]])
        return StructArray(fields, [[row]])

    def reference_ellipsoid(it, a):
        if not a:
            return ellipsoid_struct(1.0, math.inf, 0,
                                    "Unit Sphere", "")
        key = None
        rest = list(a)
        t = text_of(rest[0])
        if t is not None:
            key = t.strip().lower()
            rest = rest[1:]
        else:
            m = num_mat(rest[0], "referenceEllipsoid", "کد")
            if m.size != 1 or m.ravel()[0] != int(m.ravel()[0]):
                err("referenceEllipsoid: کد عدد صحیح باشد")
            code = int(m.ravel()[0])
            if code not in CODES:
                err("referenceEllipsoid: جدول EPSG در تراز "
                    "حاضر نیست و فقط کدهای 7030 (wgs84) و "
                    "7019 (grs80) ساخته شده‌اند (نقص D3 در "
                    "fuzz426-fa.md)")
            key = CODES[code]
            rest = rest[1:]
        if key not in ELLIPSOIDS:
            err(f"referenceEllipsoid: بیضوی «{key}» در جدول "
                "EPSG تراز نیست؛ فقط 'wgs84' و 'grs80' ساخته "
                "شده‌اند و عدد ساخته نمی‌شود (نقص D3 در "
                "fuzz426-fa.md)")
        if len(rest) > 1:
            err("referenceEllipsoid: حداکثر دو ورودی می‌خواهد")
        metres, unit_name = (1.0, "meter")
        if rest:
            metres, unit_name = unit_of(rest[0],
                                        "referenceEllipsoid")
        a_m, invf, code, name = ELLIPSOIDS[key]
        return ellipsoid_struct(a_m / metres, invf, code, name,
                                unit_name)

    def wgs84_ellipsoid(it, a):
        if len(a) > 1:
            err("wgs84Ellipsoid: حداکثر یک ورودی (واحد) "
                "می‌خواهد")
        metres, unit_name = (1.0, "meter")
        if a:
            metres, unit_name = unit_of(a[0], "wgs84Ellipsoid")
        a_m, invf, code, name = ELLIPSOIDS["wgs84"]
        return ellipsoid_struct(a_m / metres, invf, code, name,
                                unit_name)

    def reference_sphere(it, a):
        if not a:
            return ellipsoid_struct(1.0, math.inf, 0,
                                    "Unit Sphere", "",
                                    radius=1.0)
        body = text_arg(a[0], "referenceSphere", "نام جرم") \
            .lower()
        if len(a) > 2:
            err("referenceSphere: حداکثر دو ورودی می‌خواهد")
        if body != "earth":
            err(f"referenceSphere: شعاع کرهٔ «{body}» در جدول "
                "تراز نیست؛ فقط 'earth' ساخته شده است و عدد "
                "ساخته نمی‌شود (نقص D2 در fuzz426-fa.md)")
        metres, unit_name = (1.0, "meter")
        if len(a) == 2:
            metres, unit_name = unit_of(a[1], "referenceSphere")
        r = 6371000.0 / metres
        return ellipsoid_struct(r, math.inf, 0, "Earth",
                                unit_name, radius=r)

    def parse_ellipsoid(v, name):
        """Return (a, eccentricity) or None if v is not an
        ellipsoid argument."""
        if isinstance(v, StructArray):
            if v.size != 1:
                err(f"{name}: بیضوی مرجع اسکالر باشد")
            d = v.data[0][0]
            if "SemimajorAxis" not in d \
                    or "Eccentricity" not in d:
                err(f"{name}: ساختار بیضوی SemimajorAxis و "
                    "Eccentricity می‌خواهد")
            a = float(np.asarray(d["SemimajorAxis"],
                                 dtype=float).ravel()[0])
            e = float(np.asarray(d["Eccentricity"],
                                 dtype=float).ravel()[0])
            _check_ae(name, a, e)
            return a, e
        if text_of(v) is not None:
            return None
        m = num_mat(v, name, "بیضوی")
        if m.size != 2:
            err(f"{name}: بیضوی بردار [semimajor eccentricity] "
                "یا ساختار referenceEllipsoid باشد")
        a, e = float(m.ravel()[0]), float(m.ravel()[1])
        _check_ae(name, a, e)
        return a, e

    def _check_ae(name, a, e):
        if not (math.isfinite(a) and a > 0):
            err(f"{name}: نیم‌محور بزرگ بیضوی مثبت باشد")
        if not (math.isfinite(e) and 0.0 <= e < 1.0):
            err(f"{name}: خروج از مرکز بیضوی در [0, 1) باشد")

    # ---------- geodesic / rhumb kernels (degrees) ----------
    def vincenty_inverse(lat1, lon1, lat2, lon2, a, e):
        """(arc length in units of a, azimuth deg)."""
        f = 1.0 - math.sqrt(1.0 - e * e)
        b = a * (1.0 - f)
        phi1, phi2 = lat1 * D2R, lat2 * D2R
        big_l = wrap180(lon2 - lon1) * D2R
        u1 = math.atan((1 - f) * math.tan(phi1))
        u2 = math.atan((1 - f) * math.tan(phi2))
        su1, cu1 = math.sin(u1), math.cos(u1)
        su2, cu2 = math.sin(u2), math.cos(u2)
        lam = big_l
        for _ in range(200):
            slam, clam = math.sin(lam), math.cos(lam)
            sin_sig = math.hypot(cu2 * slam,
                                 cu1 * su2 - su1 * cu2 * clam)
            if sin_sig == 0.0:
                return 0.0, 0.0
            cos_sig = su1 * su2 + cu1 * cu2 * clam
            sig = math.atan2(sin_sig, cos_sig)
            sin_al = cu1 * cu2 * slam / sin_sig
            cos2_al = 1.0 - sin_al * sin_al
            if cos2_al == 0.0:
                cos2_sigm = 0.0
            else:
                cos2_sigm = cos_sig - 2 * su1 * su2 / cos2_al
            c = f / 16 * cos2_al * (4 + f * (4 - 3 * cos2_al))
            lam_prev = lam
            lam = big_l + (1 - c) * f * sin_al * (
                sig + c * sin_sig * (
                    cos2_sigm + c * cos_sig
                    * (-1 + 2 * cos2_sigm ** 2)))
            if abs(lam - lam_prev) < 1e-13:
                break
        else:
            return float("nan"), float("nan")
        u_sq = cos2_al * (a * a - b * b) / (b * b)
        big_a = 1 + u_sq / 16384 * (
            4096 + u_sq * (-768 + u_sq * (320 - 175 * u_sq)))
        big_b = u_sq / 1024 * (
            256 + u_sq * (-128 + u_sq * (74 - 47 * u_sq)))
        d_sig = big_b * sin_sig * (
            cos2_sigm + big_b / 4 * (
                cos_sig * (-1 + 2 * cos2_sigm ** 2)
                - big_b / 6 * cos2_sigm
                * (-3 + 4 * sin_sig ** 2)
                * (-3 + 4 * cos2_sigm ** 2)))
        s = b * big_a * (sig - d_sig)
        az = math.degrees(math.atan2(
            cu2 * math.sin(lam),
            cu1 * su2 - su1 * cu2 * math.cos(lam))) % 360.0
        return s, az

    def vincenty_direct(lat1, lon1, s, az_deg, a, e):
        f = 1.0 - math.sqrt(1.0 - e * e)
        b = a * (1.0 - f)
        phi1 = lat1 * D2R
        al1 = az_deg * D2R
        sal1, cal1 = math.sin(al1), math.cos(al1)
        tan_u1 = (1 - f) * math.tan(phi1)
        u1 = math.atan(tan_u1)
        su1, cu1 = math.sin(u1), math.cos(u1)
        sig1 = math.atan2(tan_u1, cal1)
        sin_al = cu1 * sal1
        cos2_al = 1.0 - sin_al * sin_al
        u_sq = cos2_al * (a * a - b * b) / (b * b)
        big_a = 1 + u_sq / 16384 * (
            4096 + u_sq * (-768 + u_sq * (320 - 175 * u_sq)))
        big_b = u_sq / 1024 * (
            256 + u_sq * (-128 + u_sq * (74 - 47 * u_sq)))
        sig = s / (b * big_a)
        for _ in range(200):
            cos2_sigm = math.cos(2 * sig1 + sig)
            sin_sig, cos_sig = math.sin(sig), math.cos(sig)
            d_sig = big_b * sin_sig * (
                cos2_sigm + big_b / 4 * (
                    cos_sig * (-1 + 2 * cos2_sigm ** 2)
                    - big_b / 6 * cos2_sigm
                    * (-3 + 4 * sin_sig ** 2)
                    * (-3 + 4 * cos2_sigm ** 2)))
            sig_prev = sig
            sig = s / (b * big_a) + d_sig
            if abs(sig - sig_prev) < 1e-13:
                break
        sin_sig, cos_sig = math.sin(sig), math.cos(sig)
        cos2_sigm = math.cos(2 * sig1 + sig)
        phi2 = math.atan2(
            su1 * cos_sig + cu1 * sin_sig * cal1,
            (1 - f) * math.hypot(
                sin_al,
                su1 * sin_sig - cu1 * cos_sig * cal1))
        lam = math.atan2(sin_sig * sal1,
                         cu1 * cos_sig - su1 * sin_sig * cal1)
        c = f / 16 * cos2_al * (4 + f * (4 - 3 * cos2_al))
        big_l = lam - (1 - c) * f * sin_al * (
            sig + c * sin_sig * (
                cos2_sigm + c * cos_sig
                * (-1 + 2 * cos2_sigm ** 2)))
        return math.degrees(phi2), wrap180(lon1
                                           + math.degrees(big_l))

    def sphere_gc_one(lat1, lon1, lat2, lon2):
        p1, p2 = lat1 * D2R, lat2 * D2R
        dl = wrap180(lon2 - lon1) * D2R
        # haversine-free stable form (Vincenty sphere formula)
        num = math.hypot(math.cos(p2) * math.sin(dl),
                         math.cos(p1) * math.sin(p2)
                         - math.sin(p1) * math.cos(p2)
                         * math.cos(dl))
        den = (math.sin(p1) * math.sin(p2)
               + math.cos(p1) * math.cos(p2) * math.cos(dl))
        arc = math.degrees(math.atan2(num, den))
        az = math.degrees(math.atan2(
            math.sin(dl) * math.cos(p2),
            math.cos(p1) * math.sin(p2)
            - math.sin(p1) * math.cos(p2) * math.cos(dl))) % 360.0
        return arc, az

    def sphere_reckon_one(lat1, lon1, arc_deg, az_deg):
        p1, dl_arc, az = lat1 * D2R, arc_deg * D2R, az_deg * D2R
        sin_p2 = (math.sin(p1) * math.cos(dl_arc)
                  + math.cos(p1) * math.sin(dl_arc)
                  * math.cos(az))
        p2 = math.asin(max(-1.0, min(1.0, sin_p2)))
        dl = math.atan2(math.sin(az) * math.sin(dl_arc)
                        * math.cos(p1),
                        math.cos(dl_arc)
                        - math.sin(p1) * sin_p2)
        return math.degrees(p2), wrap180(lon1
                                         + math.degrees(dl))

    def isometric(phi, e):
        return math.log(math.tan(math.pi / 4 + phi / 2)
                        * ((1 - e * math.sin(phi))
                           / (1 + e * math.sin(phi)))
                        ** (e / 2))

    def meridian_arc(phi, a, e):
        e2 = e * e
        return a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64
                     - 5 * e2 ** 3 / 256) * phi
                    - (3 * e2 / 8 + 3 * e2 ** 2 / 32
                       + 45 * e2 ** 3 / 1024)
                    * math.sin(2 * phi)
                    + (15 * e2 ** 2 / 256
                       + 45 * e2 ** 3 / 1024)
                    * math.sin(4 * phi)
                    - (35 * e2 ** 3 / 3072)
                    * math.sin(6 * phi))

    def rhumb_inverse_one(lat1, lon1, lat2, lon2, a, e):
        """(arc in units of a, azimuth deg); a=1/e=0 sphere
        gives arc in radians."""
        dpsi = (isometric(lat2 * D2R, e)
                - isometric(lat1 * D2R, e))
        dlam = wrap180(lon2 - lon1) * D2R
        az = math.degrees(math.atan2(dlam, dpsi)) % 360.0
        if lat1 == lat2 and dlam == 0.0:
            return 0.0, 0.0
        cos_az = math.cos(az * D2R)
        if abs(cos_az) > 1e-12:
            s = abs(meridian_arc(lat2 * D2R, a, e)
                    - meridian_arc(lat1 * D2R, a, e)) \
                / abs(cos_az)
        else:
            phi = lat1 * D2R
            n = a / math.sqrt(1 - (e * math.sin(phi)) ** 2)
            s = n * math.cos(phi) * abs(dlam)
        return s, az

    def rhumb_direct_one(lat1, lon1, s, az_deg, a, e):
        az = az_deg * D2R
        if abs(math.cos(az)) <= 1e-15:
            phi = lat1 * D2R
            n = a / math.sqrt(1 - (e * math.sin(phi)) ** 2)
            dlam = s * math.sin(az) / (n * math.cos(phi))
            return lat1, wrap180(lon1 + math.degrees(dlam))
        target = meridian_arc(lat1 * D2R, a, e) \
            + s * math.cos(az)
        phi = lat1 * D2R + s * math.cos(az) / a
        for _ in range(50):
            m = a * (1 - e * e) / (1 - (e * math.sin(phi)) ** 2) \
                ** 1.5
            step = (meridian_arc(phi, a, e) - target) / m
            phi -= step
            if abs(step) < 1e-14:
                break
        if abs(phi) > math.pi / 2:
            err("reckon: خط رامب از قطب می‌گذرد و نقطهٔ مقصد "
                "در این گذر تعریف نشده است")
        dpsi = isometric(phi, e) - isometric(lat1 * D2R, e)
        dlam = math.tan(az) * dpsi
        return math.degrees(phi), wrap180(lon1
                                          + math.degrees(dlam))

    # ---------- argument parsing for distance/azimuth/reckon
    def parse_common(name, a, n_coord):
        """Returns (method, coords list, ellipsoid or None,
        units).  coords are raw argument values."""
        args = list(a)
        method = "gc"
        if args and text_of(args[0]) is not None:
            method = text_arg(args[0], name, "روش").lower()
            if method not in ("gc", "rh"):
                err(f"{name}: روش «{method}» مستند نیست؛ "
                    "'gc' یا 'rh' باشد")
            args = args[1:]
        if len(args) < n_coord:
            err(f"{name}: ورودی ناکافی است")
        coords = args[:n_coord]
        rest = args[n_coord:]
        ellipsoid = None
        units = "degrees"
        for v in rest:
            t = text_of(v)
            if t is not None:
                u = t.strip().lower()
                if u not in ("degrees", "radians"):
                    err(f"{name}: واحد زاویه «{u}» مستند نیست؛ "
                        "'degrees' یا 'radians' باشد")
                units = u
            else:
                if ellipsoid is not None:
                    err(f"{name}: بیضوی مرجع تکراری است")
                ellipsoid = parse_ellipsoid(v, name)
        return method, coords, ellipsoid, units

    def to_deg(mats, units):
        if units == "radians":
            return [m / D2R for m in mats]
        return mats

    def from_deg(mat, units):
        return mat * D2R if units == "radians" else mat

    def distance_azimuth(name, it, a, want_distance):
        # pt form: two N-by-2 matrices (distance only in the
        # documented syntax; azimuth accepts it too)
        args = list(a)
        method = "gc"
        if args and text_of(args[0]) is not None \
                and text_of(args[0]).strip().lower() \
                in ("gc", "rh"):
            method = text_of(args[0]).strip().lower()
            args = args[1:]
        pt_form = False
        if len(args) >= 2 and text_of(args[0]) is None \
                and text_of(args[1]) is None:
            m0 = as_array(args[0])
            m1 = as_array(args[1])
            if isinstance(m0, np.ndarray) \
                    and isinstance(m1, np.ndarray) \
                    and m0.ndim == 2 and m1.ndim == 2 \
                    and m0.shape[1] == 2 and m1.shape[1] == 2 \
                    and (len(args) == 2
                         or text_of(args[2]) is not None
                         or isinstance(args[2], StructArray)
                         or (isinstance(as_array(args[2]),
                                        np.ndarray)
                             and as_array(args[2]).size == 2)):
                # distinguish pt form from 4-coordinate form:
                # pt form has exactly 2 coordinate arguments
                rest = args[2:]
                if all(text_of(v) is not None
                       or isinstance(v, StructArray)
                       or (isinstance(as_array(v), np.ndarray)
                           and as_array(v).size == 2)
                       for v in rest):
                    pt_form = True
        if pt_form:
            pt1 = num_mat(args[0], name, "pt1")
            pt2 = num_mat(args[1], name, "pt2")
            if pt1.shape != pt2.shape:
                err(f"{name}: pt1 و pt2 هم‌اندازه باشند")
            _, _, ellipsoid, units = parse_common(
                name, [method, 0, 0, 0, 0] + list(args[2:]), 4)
            lat1, lon1 = pt1[:, 0], pt1[:, 1]
            lat2, lon2 = pt2[:, 0], pt2[:, 1]
            if units == "radians":
                lat1, lon1, lat2, lon2 = [
                    v / D2R for v in (lat1, lon1, lat2, lon2)]
            shape = (pt1.shape[0], 1)
            quads = list(zip(lat1, lon1, lat2, lon2))
        else:
            method, coords, ellipsoid, units = parse_common(
                name, a, 4)
            mats = [num_mat(c, name, "مختصات") for c in coords]
            mats, shape = broadcast(name, mats)
            mats = to_deg(mats, units)
            quads = list(zip(*(m.ravel() for m in mats)))
        for la1, _, la2, _ in quads:
            check_lat(name, np.array([la1, la2]))
        arcs = np.empty(len(quads))
        azs = np.empty(len(quads))
        for i, (la1, lo1, la2, lo2) in enumerate(quads):
            if ellipsoid is None:
                if method == "gc":
                    arcs[i], azs[i] = sphere_gc_one(
                        la1, lo1, la2, lo2)
                else:
                    s, azs[i] = rhumb_inverse_one(
                        la1, lo1, la2, lo2, 1.0, 0.0)
                    arcs[i] = math.degrees(s)
            else:
                aa, e = ellipsoid
                if method == "gc":
                    arcs[i], azs[i] = vincenty_inverse(
                        la1, lo1, la2, lo2, aa, e)
                else:
                    arcs[i], azs[i] = rhumb_inverse_one(
                        la1, lo1, la2, lo2, aa, e)
        arc_mat = arcs.reshape(shape)
        az_mat = from_deg(azs.reshape(shape), units)
        if ellipsoid is None:
            arc_mat = from_deg(arc_mat, units)
        if want_distance:
            return multi_out(it, [arc_mat, az_mat])
        return az_mat

    def distance(it, a):
        return distance_azimuth("distance", it, a, True)

    def azimuth(it, a):
        return distance_azimuth("azimuth", it, a, False)

    def reckon(it, a):
        method, coords, ellipsoid, units = parse_common(
            "reckon", a, 4)
        mats = [num_mat(c, "reckon", "ورودی") for c in coords]
        mats, shape = broadcast("reckon", mats)
        lat1, lon1, arc, az = mats
        if units == "radians":
            lat1, lon1, az = lat1 / D2R, lon1 / D2R, az / D2R
            if ellipsoid is None:
                arc = arc / D2R
        check_lat("reckon", lat1)
        lat2 = np.empty(lat1.size)
        lon2 = np.empty(lat1.size)
        quads = zip(lat1.ravel(), lon1.ravel(), arc.ravel(),
                    az.ravel())
        for i, (la1, lo1, s, azv) in enumerate(quads):
            if ellipsoid is None:
                if method == "gc":
                    lat2[i], lon2[i] = sphere_reckon_one(
                        la1, lo1, s, azv)
                else:
                    lat2[i], lon2[i] = rhumb_direct_one(
                        la1, lo1, s * D2R, azv, 1.0, 0.0)
            else:
                aa, e = ellipsoid
                if method == "gc":
                    lat2[i], lon2[i] = vincenty_direct(
                        la1, lo1, s, azv, aa, e)
                else:
                    lat2[i], lon2[i] = rhumb_direct_one(
                        la1, lo1, s, azv, aa, e)
        lat2 = lat2.reshape(shape)
        lon2 = lon2.reshape(shape)
        if units == "radians":
            lat2, lon2 = lat2 * D2R, lon2 * D2R
        return multi_out(it, [lat2, lon2])

    def antipode(it, a):
        if len(a) != 2:
            err("antipode دو ورودی می‌خواهد: "
                "[lat2,lon2] = antipode(lat,lon)")
        mats = [num_mat(c, "antipode", "مختصات") for c in a]
        mats, shape = broadcast("antipode", mats)
        lat, lon = mats
        check_lat("antipode", lat)
        return multi_out(it, [-lat, wrap180(lon + 180.0)])

    # ---------- spherical-distance conversions ----------
    NM_KM, SM_KM, R_EARTH_KM = 1.852, 1.609344, 6371.0
    BODY_RADIUS_KM = {"earth": 6371.0, "mars": 3390.0}
    # name -> (kind, factor): kind 'len' exact ratio;
    # 'ang2len'/'len2ang' go through a sphere radius given in
    # the length unit; factor converts that unit to km and the
    # angle unit to radians.
    CONV = {
        "km2nm": ("len", 1 / NM_KM), "nm2km": ("len", NM_KM),
        "km2sm": ("len", 1 / SM_KM), "sm2km": ("len", SM_KM),
        "nm2sm": ("len", NM_KM / SM_KM),
        "sm2nm": ("len", SM_KM / NM_KM),
        "deg2km": ("ang2len", D2R, 1.0),
        "km2deg": ("len2ang", D2R, 1.0),
        "deg2nm": ("ang2len", D2R, NM_KM),
        "nm2deg": ("len2ang", D2R, NM_KM),
        "deg2sm": ("ang2len", D2R, SM_KM),
        "sm2deg": ("len2ang", D2R, SM_KM),
        "rad2km": ("ang2len", 1.0, 1.0),
        "km2rad": ("len2ang", 1.0, 1.0),
        "rad2nm": ("ang2len", 1.0, NM_KM),
        "nm2rad": ("len2ang", 1.0, NM_KM),
        "rad2sm": ("ang2len", 1.0, SM_KM),
        "sm2rad": ("len2ang", 1.0, SM_KM),
    }

    def make_conv(name):
        spec = CONV[name]

        def fn(it, a):
            if spec[0] == "len":
                if len(a) != 1:
                    err(f"{name} یک ورودی می‌خواهد: "
                        f"y = {name}(x)")
                return num_mat(a[0], name, "x") * spec[1]
            if len(a) not in (1, 2):
                err(f"{name} یک یا دو ورودی می‌خواهد: "
                    f"y = {name}(x) یا {name}(x,radius)")
            v = num_mat(a[0], name, "x")
            _, ang_rad, unit_km = spec
            radius_km = R_EARTH_KM
            if len(a) == 2:
                t = text_of(a[1])
                if t is not None:
                    body = t.strip().lower()
                    if body not in BODY_RADIUS_KM:
                        err(f"{name}: شعاع کرهٔ «{body}» در "
                            "جدول تراز نیست؛ فقط 'earth' و "
                            "'mars' ساخته شده‌اند و عدد ساخته "
                            "نمی‌شود (نقص D2 در fuzz426-fa.md)")
                    radius_km = BODY_RADIUS_KM[body]
                else:
                    r = num_mat(a[1], name, "radius")
                    if r.size != 1 or r.ravel()[0] <= 0:
                        err(f"{name}: radius اسکالر مثبت باشد")
                    radius_km = float(r.ravel()[0]) * unit_km
            if spec[0] == "ang2len":
                return v * ang_rad * radius_km / unit_km
            return v * unit_km / (ang_rad * radius_km)

        return fn

    # ---------- geoid (data table absent) ----------
    def egm96geoid(it, a):
        if len(a) != 2:
            err("egm96geoid دو ورودی می‌خواهد: "
                "N = egm96geoid(lat,lon)")
        mats = [num_mat(c, "egm96geoid", "مختصات") for c in a]
        broadcast("egm96geoid", mats)
        err("egm96geoid: شبکهٔ دادهٔ EGM96 (۱۵ دقیقه‌ای) در "
            "تراز حاضر نیست و عدد ساخته نمی‌شود (نقص D1 در "
            "fuzz426-fa.md)")

    def geoidheight(it, a):
        if len(a) not in (2, 3, 4):
            err("geoidheight دست‌کم دو ورودی می‌خواهد: "
                "N = geoidheight(lat,lon)")
        mats = [num_mat(c, "geoidheight", "مختصات")
                for c in a[:2]]
        broadcast("geoidheight", mats)
        for v in a[2:]:
            t = text_arg(v, "geoidheight", "مدل").lower()
            if t not in ("egm96", "egm2008", "warning",
                          "none", "error"):
                err(f"geoidheight: مدل یا کنش «{t}» مستند "
                    "نیست؛ 'EGM96' و 'EGM2008' است")
        err("geoidheight: شبکهٔ دادهٔ EGM96/EGM2008 در تراز "
            "حاضر نیست و عدد ساخته نمی‌شود (نقص D1 در "
            "fuzz426-fa.md)")

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("distance", distance,
        "[arclen,az] = distance(lat1,lon1,lat2,lon2) یا "
        "distance(pt1,pt2)\nفاصله و آزیموت دایرهٔ بزرگ روی کره "
        "(درجه)؛ با بیضوی مرجع [a e] یا ساختار "
        "referenceEllipsoid فاصله خطی در واحد نیم‌محور بزرگ "
        "است (ژئودزیک Vincenty)؛ روش 'rh' خط رامب و واحد "
        "'radians' نیز هست.\nمثال: d = "
        "distance(40.71,-74.01,48.86,2.35)", (-1, 2))
    add("azimuth", azimuth,
        "az = azimuth(lat1,lon1,lat2,lon2)\nآزیموت دایرهٔ "
        "بزرگ (ساعتگرد از شمال، [0,360) درجه)؛ بیضوی مرجع، "
        "روش 'rh' و واحد 'radians' مانند distance است.\n"
        "مثال: az = azimuth(10,10,10,40)", (-1, 1))
    add("reckon", reckon,
        "[lat2,lon2] = reckon(lat1,lon1,arclen,az)\nنقطهٔ "
        "مقصد از مبدأ با فاصلهٔ کروی و آزیموت (درجه)؛ با "
        "بیضوی مرجع arclen فاصلهٔ خطی در واحد نیم‌محور بزرگ "
        "است؛ روش 'rh' خط رامب است.\nمثال: [lat,lon] = "
        "reckon(51.5,0,nm2deg(600),315)", (-1, 2))
    add("antipode", antipode,
        "[lat2,lon2] = antipode(lat,lon)\nنقطهٔ پادپایی: "
        "عرض قرینه و طول با ۱۸۰ درجه اختلاف در (-180,180].\n"
        "مثال: [la,lo] = antipode(43,15)", (2, 2))
    add("referenceEllipsoid", reference_ellipsoid,
        "e = referenceEllipsoid('wgs84','km')\nبیضوی مرجع "
        "به‌صورت ساختار با فیلدهای Code و Name و LengthUnit "
        "و SemimajorAxis و SemiminorAxis و "
        "InverseFlattening و Eccentricity و Flattening و "
        "ThirdFlattening و MeanRadius و SurfaceArea و "
        "Volume؛ بی‌ورودی کرهٔ واحد است و فقط 'wgs84' "
        "(7030) و 'grs80' (7019) ساخته شده‌اند (نقص D3).\n"
        "مثال: e = referenceEllipsoid('wgs84','km')", (-1, 1))
    add("wgs84Ellipsoid", wgs84_ellipsoid,
        "e = wgs84Ellipsoid('km')\nبیضوی WGS84 به‌صورت "
        "ساختار؛ واحد پیش‌فرض متر است و 'km' و 'nm' و 'mi' "
        "و 'ft' نیز هست.\nمثال: e = wgs84Ellipsoid('km')",
        (-1, 1))
    add("referenceSphere", reference_sphere,
        "e = referenceSphere('earth','km')\nکرهٔ مرجع "
        "به‌صورت ساختار با فیلد Radius و فیلدهای بیضوی؛ "
        "بی‌ورودی کرهٔ واحد و فقط 'earth' (شعاع میانگین "
        "6371000 متر) ساخته شده است (نقص D2).\nمثال: e = "
        "referenceSphere('earth','km')", (-1, 1))
    add("egm96geoid", egm96geoid,
        "N = egm96geoid(lat,lon)\nارتفاع ژئویید EGM96 "
        "(متر)؛ شبکهٔ دادهٔ آن در تراز حاضر نیست و پس از "
        "وارسی ورودی خطای صریح می‌دهد (نقص D1 در "
        "fuzz426-fa.md).\nمثال: e = exist('egm96geoid')",
        (2, 1))
    add("geoidheight", geoidheight,
        "N = geoidheight(lat,lon)\nارتفاع ژئویید EGM96 "
        "(متر)؛ شبکهٔ دادهٔ آن در تراز حاضر نیست و پس از "
        "وارسی ورودی خطای صریح می‌دهد (نقص D1 در "
        "fuzz426-fa.md).\nمثال: e = exist('geoidheight')",
        (-1, 1))
    conv_help = {
        "deg2km": "deg2km(360)", "km2deg": "km2deg(111.195)",
        "deg2nm": "deg2nm(1)", "nm2deg": "nm2deg(600)",
        "deg2sm": "deg2sm(1)", "sm2deg": "sm2deg(69)",
        "rad2km": "rad2km(1)", "km2rad": "km2rad(6371)",
        "rad2nm": "rad2nm(1)", "nm2rad": "nm2rad(60)",
        "rad2sm": "rad2sm(1)", "sm2rad": "sm2rad(69)",
        "km2nm": "km2nm(1.852)", "nm2km": "nm2km(1)",
        "km2sm": "km2sm(1.609344)", "sm2km": "sm2km(1)",
        "nm2sm": "nm2sm(1)", "sm2nm": "sm2nm(1)",
    }
    for nm, example in conv_help.items():
        if CONV[nm][0] == "len":
            txt = (f"y = {nm}(x)\nتبدیل دقیق واحد طول "
                   "(nm ‏= 1852 متر و sm ‏= 1609.344 متر)."
                   f"\nمثال: y = {example}")
            arity = (1, 1)
        else:
            txt = (f"y = {nm}(x) یا {nm}(x,radius)\nتبدیل "
                   "فاصلهٔ کروی با کرهٔ شعاع میانگین زمین "
                   "6371 کیلومتر؛ radius عددی در واحد طول "
                   "تابع یا 'earth' و 'mars' است (دیگر اجرام "
                   "نقص D2). "
                   f"\nمثال: y = {example}")
            arity = (-1, 1)
        add(nm, make_conv(nm), txt, arity)
    return S
