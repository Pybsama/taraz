"""گام ۵۹۰ — ماندهٔ مستند Mapping Toolbox: مسیر و دایرهٔ کوچک
و مساحت و آمار جغرافیایی و واحدها (لاین ۲).

هستهٔ ژئودزی پیش‌تر پوشش یافته بود (گام ۴۲۶: distance و
azimuth و reckon و بیضوی‌های مرجع و تبدیل‌های فاصلهٔ کروی) و
دوباره ساخته نشد؛ ماندهٔ محاسباتی Mapping Toolbox غایب بود:
در آغاز این لاین ۴٬۶۶۱ builtin بود و هر سی‌وچهار نام این گام
غایب بودند. این گام می‌سازد: track و track1 و track2 و
departure و meridianarc و gc2sc و scircle1 و scircle2 و
areaint و areaquad و oblateSpheroid و earthRadius و rsphere
و convertlat و rcurve و axes2ecc و majaxis و minaxis و
ecc2flat و flat2ecc و ecc2n و n2ecc و distdim و unitsratio
و validateLengthUnit و meanm و stdm و stdist و newpole و
rotatem و degrees2dm و dm2degrees و degrees2dms و
dms2degrees.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: track پیش‌فرض 'rh' و npts برابر ۳۰ در هر
قطعه؛ track1 و track2 و scircle1 و scircle2 پیش‌فرض 'gc' و
npts برابر ۱۰۰؛ departure فاصله در امتداد مدار و با بیضوی
N·cosφ·Δλ؛ meridianarc با عرض رادیانی و بیضوی واجب و خروجی
علامت‌دار؛ gc2sc مرکز دایرهٔ بزرگ با شعاع ۹۰؛ areaint کسر
سطح کرهٔ واحد و با بیضوی مساحت در واحد مربع نیم‌محور بزرگ؛
areaquad مساحت چهارضلعی عرض‌وطولی؛ oblateSpheroid کرهٔ واحد
پیش‌فرض؛ earthRadius برابر 6371000 متر؛ rsphere شعاع کره‌های
کمکی؛ convertlat میان هفت نوع عرض؛ rcurve شعاع‌های انحنا؛
distdim با ft برابر فوت نقشه‌برداری آمریکا؛ unitsratio با
ترتیب (هدف، مبدأ)؛ meanm میانگین جغرافیایی روی کرهٔ هم‌مساحت؛
stdm با نرمال‌سازی n−1 و londev از فاصلهٔ departure و stdist
میانگین فاصله از نقطهٔ میانگین؛ newpole و rotatem با پیش‌فرض
رادیان در rotatem؛ و چهار تبدیل DM و DMS با علامت روی نخستین
عنصر ناصفر هر سطر. ژئودزیک بیضوی با سری Vincenty و رامب با
عرض ایزومتریک و کمان نصف‌النهاری و مساحت با افراز کروی و
نگاشت هم‌مساحت است. انحراف‌ها در fuzz590-fa.md کاتالوگ D1 تا
D8 دارند. ثبت با glob خودکار ext_*.py در mr.py است؛ mr.py و
aot.py دست نخوردند و هیچ نام موجودی override نمی‌شود.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "نقشه‌برداری و ژئودزی"
    D2R = math.pi / 180.0

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def is_empty(v):
        if v is None:
            return True
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray, StringArray)):
            return False
        a = as_array(v)
        return isinstance(a, np.ndarray) and a.size == 0

    def arr(name, v, what="ورودی", allow_nan=False):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray, StringArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if not allow_nan and not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def text_arg(name, v, what="ورودی"):
        t = v if isinstance(v, str) else text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return str(t).strip()

    def broadcast(name, mats):
        shape = None
        for m in mats:
            if m.size != 1:
                if shape is None:
                    shape = m.shape
                elif m.shape != shape:
                    err(name, "اندازهٔ ورودی‌ها ناسازگار است")
        if shape is None:
            shape = (1, 1)
        return [np.broadcast_to(m, shape).astype(float)
                for m in mats], shape

    def wrap180(x):
        return (x + 180.0) % 360.0 - 180.0

    def check_lat(name, lat_deg):
        if np.any(np.abs(lat_deg) > 90.0):
            err(name, "عرض جغرافیایی در [-90, 90] درجه باشد")

    def nout(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    def angle_units(name, v):
        u = text_arg(name, v, "واحد زاویه").lower()
        if u in ("degrees", "degree", "deg"):
            return "degrees"
        if u in ("radians", "radian", "rad"):
            return "radians"
        err(name, f"واحد زاویهٔ «{u}» مستند نیست؛ 'degrees' یا "
                  "'radians' باشد")

    def to_deg_val(x, units):
        return x / D2R if units == "radians" else x

    def from_deg_val(x, units):
        return x * D2R if units == "radians" else x

    # ---------- ellipsoid argument ----------
    def check_ae(name, a, e):
        if not (math.isfinite(a) and a > 0):
            err(name, "نیم‌محور بزرگ بیضوی مثبت باشد")
        if not (math.isfinite(e) and 0.0 <= e < 1.0):
            err(name, "خروج از مرکز بیضوی در [0, 1) باشد")

    def parse_ellipsoid(name, v):
        """(a, e) or None for text/empty; scalar means sphere
        of that radius (earthRadius idiom)."""
        if is_empty(v) or text_of(v) is not None:
            return None
        if isinstance(v, StructArray):
            if v.size != 1:
                err(name, "بیضوی مرجع اسکالر باشد")
            d = v.data[0][0]
            if "SemimajorAxis" not in d \
                    or "Eccentricity" not in d:
                err(name, "ساختار بیضوی SemimajorAxis و "
                          "Eccentricity می‌خواهد")
            a = float(np.asarray(d["SemimajorAxis"],
                                 dtype=float).ravel()[0])
            e = float(np.asarray(d["Eccentricity"],
                                 dtype=float).ravel()[0])
            check_ae(name, a, e)
            return a, e
        m = arr(name, v, "بیضوی")
        if m.size == 1:
            a = float(m.ravel()[0])
            check_ae(name, a, 0.0)
            return a, 0.0
        if m.size != 2:
            err(name, "بیضوی بردار [semimajor eccentricity] یا "
                      "ساختار referenceEllipsoid باشد")
        a, e = float(m.ravel()[0]), float(m.ravel()[1])
        check_ae(name, a, e)
        return a, e

    def parse_tail(name, rest, allow_npts=False):
        """Optional ellipsoid/units/npts in any documented
        order.  Returns (ellipsoid or None, units, npts)."""
        ellipsoid = None
        units = "degrees"
        npts = None
        seen_units = False
        for v in rest:
            if is_empty(v):
                continue
            if text_of(v) is not None:
                units = angle_units(name, v)
                seen_units = True
            elif allow_npts and seen_units \
                    and not isinstance(v, StructArray) \
                    and arr(name, v, "npts").size == 1:
                npts = float(arr(name, v, "npts").ravel()[0])
            elif isinstance(v, StructArray) or ellipsoid is None \
                    and not (allow_npts and npts is None
                             and ellipsoid is not None):
                got = parse_ellipsoid(name, v)
                if got is None:
                    continue
                if ellipsoid is not None:
                    # a second numeric scalar is npts
                    m = arr(name, v, "npts")
                    if allow_npts and m.size == 1:
                        npts = m.ravel()[0]
                        continue
                    err(name, "بیضوی مرجع تکراری است")
                ellipsoid = got
            else:
                err(name, "ورودی اختیاری ناشناخته است")
        if allow_npts and npts is not None:
            if npts != int(npts) or npts < 2:
                err(name, "npts عدد صحیح دست‌کم ۲ باشد")
            npts = int(npts)
        return ellipsoid, units, npts

    # ---------- kernels (degrees at the boundary) ----------
    def vec(lat, lon):
        la, lo = lat * D2R, lon * D2R
        return np.array([math.cos(la) * math.cos(lo),
                         math.cos(la) * math.sin(lo),
                         math.sin(la)])

    def latlon(v):
        n = float(np.linalg.norm(v))
        return (math.degrees(math.asin(max(-1.0, min(
            1.0, v[2] / n)))),
            wrap180(math.degrees(math.atan2(v[1], v[0]))))

    def sphere_reckon(lat1, lon1, arc_deg, az_deg):
        p1, d, az = lat1 * D2R, arc_deg * D2R, az_deg * D2R
        sp2 = (math.sin(p1) * math.cos(d)
               + math.cos(p1) * math.sin(d) * math.cos(az))
        p2 = math.asin(max(-1.0, min(1.0, sp2)))
        dl = math.atan2(math.sin(az) * math.sin(d)
                        * math.cos(p1),
                        math.cos(d) - math.sin(p1) * sp2)
        return math.degrees(p2), wrap180(
            lon1 + math.degrees(dl))

    def sphere_gc(lat1, lon1, lat2, lon2):
        p1, p2 = lat1 * D2R, lat2 * D2R
        dl = wrap180(lon2 - lon1) * D2R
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
            - math.sin(p1) * math.cos(p2) * math.cos(dl))) % 360
        return arc, az

    def vincenty_inverse(lat1, lon1, lat2, lon2, a, e):
        f = 1.0 - math.sqrt(1.0 - e * e)
        b = a * (1.0 - f)
        phi1, phi2 = lat1 * D2R, lat2 * D2R
        big_l = wrap180(lon2 - lon1) * D2R
        u1 = math.atan((1 - f) * math.tan(phi1))
        u2 = math.atan((1 - f) * math.tan(phi2))
        su1, cu1 = math.sin(u1), math.cos(u1)
        su2, cu2 = math.sin(u2), math.cos(u2)
        lam = big_l
        sin_sig = cos_sig = cos2_al = cos2_sigm = 0.0
        sig = 0.0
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
            cos2_sigm = 0.0 if cos2_al == 0.0 else \
                cos_sig - 2 * su1 * su2 / cos2_al
            c = f / 16 * cos2_al * (4 + f * (4 - 3 * cos2_al))
            prev = lam
            lam = big_l + (1 - c) * f * sin_al * (
                sig + c * sin_sig * (
                    cos2_sigm + c * cos_sig
                    * (-1 + 2 * cos2_sigm ** 2)))
            if abs(lam - prev) < 1e-13:
                break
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
        phi1, al1 = lat1 * D2R, az_deg * D2R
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
            prev = sig
            sig = s / (b * big_a) + d_sig
            if abs(sig - prev) < 1e-13:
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
        return math.degrees(phi2), wrap180(
            lon1 + math.degrees(big_l))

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

    def rhumb_inverse(lat1, lon1, lat2, lon2, a, e):
        dpsi = (isometric(lat2 * D2R, e)
                - isometric(lat1 * D2R, e))
        dlam = wrap180(lon2 - lon1) * D2R
        if dpsi == 0.0 and dlam == 0.0:
            return 0.0, 0.0
        az = math.degrees(math.atan2(dlam, dpsi)) % 360.0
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

    def rhumb_direct(name, lat1, lon1, s, az_deg, a, e):
        az = az_deg * D2R
        if abs(math.cos(az)) <= 1e-15:
            phi = lat1 * D2R
            n = a / math.sqrt(1 - (e * math.sin(phi)) ** 2)
            if abs(math.cos(phi)) < 1e-15:
                err(name, "خط رامب شرقی‌غربی در قطب تعریف "
                          "نشده است")
            dlam = s * math.sin(az) / (n * math.cos(phi))
            return lat1, wrap180(lon1 + math.degrees(dlam))
        target = meridian_arc(lat1 * D2R, a, e) \
            + s * math.cos(az)
        phi = lat1 * D2R + s * math.cos(az) / a
        for _ in range(60):
            m = a * (1 - e * e) \
                / (1 - (e * math.sin(phi)) ** 2) ** 1.5
            step = (meridian_arc(phi, a, e) - target) / m
            phi -= step
            if abs(step) < 1e-14:
                break
        if abs(phi) > math.pi / 2 + 1e-12:
            err(name, "خط رامب از قطب می‌گذرد و نقطهٔ مقصد "
                      "تعریف نشده است")
        phi = max(-math.pi / 2, min(math.pi / 2, phi))
        dpsi = isometric(phi, e) - isometric(lat1 * D2R, e) \
            if abs(phi) < math.pi / 2 else 0.0
        dlam = math.tan(az) * dpsi
        return math.degrees(phi), wrap180(
            lon1 + math.degrees(dlam))

    def direct(name, method, lat1, lon1, s, az, ellipsoid):
        """s in degrees of arc (sphere) or linear (ellipsoid)."""
        if ellipsoid is None:
            if method == "gc":
                return sphere_reckon(lat1, lon1, s, az)
            return rhumb_direct(name, lat1, lon1, s * D2R, az,
                                1.0, 0.0)
        a, e = ellipsoid
        if method == "gc":
            return vincenty_direct(lat1, lon1, s, az, a, e)
        return rhumb_direct(name, lat1, lon1, s, az, a, e)

    def inverse(method, lat1, lon1, lat2, lon2, ellipsoid):
        """(s, az): s degrees of arc or linear units."""
        if ellipsoid is None:
            if method == "gc":
                return sphere_gc(lat1, lon1, lat2, lon2)
            s, az = rhumb_inverse(lat1, lon1, lat2, lon2,
                                  1.0, 0.0)
            return math.degrees(s), az
        a, e = ellipsoid
        if method == "gc":
            return vincenty_inverse(lat1, lon1, lat2, lon2, a, e)
        return rhumb_inverse(lat1, lon1, lat2, lon2, a, e)

    def authalic_lat(phi, e):
        if e == 0.0:
            return phi

        def q(p):
            s = math.sin(p)
            return (1 - e * e) * (
                s / (1 - e * e * s * s)
                - 1 / (2 * e)
                * math.log((1 - e * s) / (1 + e * s)))

        return math.asin(max(-1.0, min(
            1.0, q(phi) / q(math.pi / 2))))

    def geodetic_from_authalic(beta, e):
        if e == 0.0:
            return beta
        lo, hi = -math.pi / 2, math.pi / 2
        for _ in range(100):
            mid = (lo + hi) / 2
            if authalic_lat(mid, e) < beta:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def ellipsoid_area_radius(a, e):
        if e == 0.0:
            return a
        area = 2 * math.pi * a * a * (
            1 + (1 - e * e) / e * math.atanh(e))
        return math.sqrt(area / (4 * math.pi))

    # ---------- length units (validateLengthUnit set) ----------
    # standard name -> metres per unit (exact definitions;
    # Clarke's foot, German legal metre and Indian foot are
    # the EPSG values, deviation D6)
    LENGTH_STD = {
        "meter": 1.0,
        "centimeter": 0.01,
        "millimeter": 0.001,
        "micron": 1e-6,
        "kilometer": 1000.0,
        "nautical mile": 1852.0,
        "foot": 0.3048,
        "inch": 0.0254,
        "yard": 0.9144,
        "mile": 1609.344,
        "U.S. survey foot": 1200.0 / 3937.0,
        "U.S. survey mile": 5280.0 * 1200.0 / 3937.0,
        "Clarke's foot": 0.3047972654,
        "German legal metre": 1.0000135965,
        "Indian foot": 0.30479951024814694,
    }
    LENGTH_ALIASES = {
        "meter": ("m meter meters metre metres",),
        "centimeter": ("cm centimeter centimeters centimetre "
                       "centimetres",),
        "millimeter": ("mm millimeter millimeters millimetre "
                       "millimetres",),
        "micron": ("micron microns",),
        "kilometer": ("km kilometer kilometers kilometre "
                      "kilometres",),
        "nautical mile": ("nm", "naut mi", "nautical mile",
                          "nautical miles"),
        "foot": ("ft", "international ft", "foot",
                 "international foot", "feet",
                 "international feet"),
        "inch": ("in inch inches",),
        "yard": ("yd yds yard yards",),
        "mile": ("mi mile miles", "international mile",
                 "international miles"),
        "U.S. survey foot": ("sf", "survey ft",
                             "US survey ft", "U.S. survey ft",
                             "survey foot", "US survey foot",
                             "U.S. survey foot", "survey feet",
                             "US survey feet",
                             "U.S. survey feet"),
        "U.S. survey mile": ("sm", "survey mile",
                             "survey miles", "statute mile",
                             "statute miles", "US survey mile",
                             "US survey miles",
                             "U.S. survey mile",
                             "U.S. survey miles"),
        "Clarke's foot": ("Clarke's foot", "Clarkes foot"),
        "German legal metre": ("German legal metre",
                               "German legal meter"),
        "Indian foot": ("Indian foot",),
    }

    def norm_unit(u):
        return "".join(ch for ch in u.lower()
                       if ch not in " .'")

    LENGTH_LOOKUP = {}
    for _std, _groups in LENGTH_ALIASES.items():
        for _g in _groups:
            LENGTH_LOOKUP[norm_unit(_g)] = _std
            # a group written as space-separated single tokens
            # (no phrase) registers each token on its own
            if _g == _g.lower() and all(
                    len(_t) <= 12 for _t in _g.split()) \
                    and _std in ("meter", "centimeter",
                                 "millimeter", "micron",
                                 "kilometer", "inch", "yard",
                                 "mile"):
                for _t in _g.split():
                    LENGTH_LOOKUP[norm_unit(_t)] = _std
    LENGTH_LOOKUP["ft"] = "foot"
    LENGTH_LOOKUP["feet"] = "foot"
    LENGTH_LOOKUP["nautmi"] = "nautical mile"
    LENGTH_LOOKUP["clarkesfoot"] = "Clarke's foot"
    LENGTH_LOOKUP["clarkefoot"] = "Clarke's foot"

    def length_unit(name, v):
        u = text_arg(name, v, "واحد طول")
        std = LENGTH_LOOKUP.get(norm_unit(u))
        if std is None:
            err(name, f"واحد طول «{u}» در مجموعهٔ مستند "
                      "validateLengthUnit نیست")
        return std

    ANGLE_STD = {"degree": D2R, "radian": 1.0}
    ANGLE_LOOKUP = {"degree": "degree", "degrees": "degree",
                    "deg": "degree", "radian": "radian",
                    "radians": "radian", "rad": "radian"}

    # ---------- departure / meridianarc / gc2sc ----------
    def departure(it, a):
        need("departure", a, 3, 5)
        ellipsoid, units, _ = parse_tail("departure", a[3:])
        mats = [arr("departure", v, "مختصات") for v in a[:3]]
        mats, shape = broadcast("departure", mats)
        lon1, lon2, lat = [to_deg_val(m, units) for m in mats]
        check_lat("departure", lat)
        dlam = np.abs(wrap180(lon2 - lon1))
        if ellipsoid is None:
            out = dlam * np.cos(lat * D2R)
            return from_deg_val(out, units)
        aa, e = ellipsoid
        phi = lat * D2R
        n = aa / np.sqrt(1 - (e * np.sin(phi)) ** 2)
        return n * np.cos(phi) * dlam * D2R

    def meridianarc(it, a):
        need("meridianarc", a, 3, 3)
        ellipsoid = parse_ellipsoid("meridianarc", a[2])
        if ellipsoid is None:
            err("meridianarc", "بیضوی مرجع واجب است: "
                               "s = meridianarc(phi1,phi2,"
                               "ellipsoid)")
        mats = [arr("meridianarc", v, "عرض") for v in a[:2]]
        mats, shape = broadcast("meridianarc", mats)
        phi1, phi2 = mats
        if np.any(np.abs(phi1) > math.pi / 2 + 1e-12) \
                or np.any(np.abs(phi2) > math.pi / 2 + 1e-12):
            err("meridianarc", "عرض رادیانی در [-pi/2, pi/2] "
                               "باشد")
        aa, e = ellipsoid
        out = np.array([meridian_arc(p2, aa, e)
                        - meridian_arc(p1, aa, e)
                        for p1, p2 in zip(phi1.ravel(),
                                          phi2.ravel())])
        return out.reshape(shape)

    def gc2sc(it, a):
        need("gc2sc", a, 3, 4)
        units = "degrees"
        if len(a) == 4:
            units = angle_units("gc2sc", a[3])
        mats = [arr("gc2sc", v, "ورودی") for v in a[:3]]
        mats, shape = broadcast("gc2sc", mats)
        lat0, lon0, az = [to_deg_val(m, units) for m in mats]
        check_lat("gc2sc", lat0)
        lats = np.empty(lat0.size)
        lons = np.empty(lat0.size)
        for i, (la, lo, azv) in enumerate(zip(
                lat0.ravel(), lon0.ravel(), az.ravel())):
            clat, clon = sphere_reckon(la, lo, 90.0, azv + 90.0)
            if abs(abs(clat) - 90.0) < 1e-12:
                clat = math.copysign(90.0, clat)
                clon = 0.0
            lats[i], lons[i] = clat, clon
        lat_o = from_deg_val(lats.reshape(shape), units)
        lon_o = from_deg_val(lons.reshape(shape), units)
        rad_o = from_deg_val(np.full(shape, 90.0), units)
        if nout(it) <= 1:
            return np.hstack([lat_o.reshape(-1, 1),
                              lon_o.reshape(-1, 1),
                              rad_o.reshape(-1, 1)])
        return multi_out(it, [lat_o, lon_o, rad_o])

    # ---------- track / track1 / track2 ----------
    def split_method(name, a, default):
        args = list(a)
        method = default
        if args and text_of(args[0]) is not None:
            m = text_arg(name, args[0], "روش").lower()
            if m not in ("gc", "rh"):
                err(name, f"روش «{m}» مستند نیست؛ 'gc' یا "
                          "'rh' باشد")
            method = m
            args = args[1:]
        return method, args

    def track_points(name, method, lat1, lon1, lat2, lon2,
                     ellipsoid, npts):
        s, az = inverse(method, lat1, lon1, lat2, lon2,
                        ellipsoid)
        lats = np.empty(npts)
        lons = np.empty(npts)
        for i, frac in enumerate(np.linspace(0.0, 1.0, npts)):
            lats[i], lons[i] = direct(
                name, method, lat1, lon1, s * frac, az,
                ellipsoid)
        lats[0], lons[0] = lat1, wrap180(lon1)
        lats[-1], lons[-1] = lat2, wrap180(lon2)
        return lats, lons

    def emit_latlon(it, lat, lon):
        if nout(it) <= 1:
            return np.hstack([lat, lon])
        return multi_out(it, [lat, lon])

    def track(it, a):
        method, args = split_method("track", a, "rh")
        need("track", args, 1, 5)
        first = arr("track", args[0], "نقاط مسیر")
        if first.shape[1] == 2 and (len(args) == 1
                                     or text_of(args[1])
                                     is not None
                                     or isinstance(
                                         args[1], StructArray)
                                     or is_empty(args[1])
                                     or arr("track", args[1],
                                            "ورودی").size <= 2):
            waypts = first
            rest = args[1:]
            # a two-column second argument would be lon matrix
            # only in the lat/lon form; waypts form wins when
            # the tail parses as ellipsoid/units/npts
            if len(args) >= 2 and text_of(args[1]) is None \
                    and not isinstance(args[1], StructArray) \
                    and not is_empty(args[1]) \
                    and arr("track", args[1], "ورودی").shape \
                    == first.shape and first.shape[0] > 1:
                waypts = None
            if waypts is not None:
                lat = waypts[:, 0]
                lon = waypts[:, 1]
                ellipsoid, units, npts = parse_tail(
                    "track", rest, allow_npts=True)
                return _track_join(it, method, lat, lon,
                                   ellipsoid, units, npts)
        need("track", args, 2, 5)
        lat_m = arr("track", args[0], "lat")
        lon_m = arr("track", args[1], "lon")
        if lat_m.shape != lon_m.shape:
            err("track", "lat و lon هم‌اندازه باشند")
        ellipsoid, units, npts = parse_tail(
            "track", args[2:], allow_npts=True)
        return _track_join(it, method, lat_m.ravel(),
                           lon_m.ravel(), ellipsoid, units,
                           npts)

    def _track_join(it, method, lat, lon, ellipsoid, units,
                    npts):
        if npts is None:
            npts = 30
        lat = to_deg_val(np.asarray(lat, dtype=float), units)
        lon = to_deg_val(np.asarray(lon, dtype=float), units)
        check_lat("track", lat)
        if lat.size < 2:
            err("track", "دست‌کم دو نقطهٔ مسیر لازم است")
        lats, lons = [], []
        for i in range(lat.size - 1):
            la, lo = track_points(
                "track", method, lat[i], lon[i], lat[i + 1],
                lon[i + 1], ellipsoid, npts)
            if i:
                la, lo = la[1:], lo[1:]
            lats.append(la)
            lons.append(lo)
        lat_o = from_deg_val(np.concatenate(lats), units)
        lon_o = from_deg_val(np.concatenate(lons), units)
        return emit_latlon(it, lat_o.reshape(-1, 1),
                           lon_o.reshape(-1, 1))

    def track2(it, a):
        method, args = split_method("track2", a, "gc")
        need("track2", args, 4, 7)
        ellipsoid, units, npts = parse_tail(
            "track2", args[4:], allow_npts=True)
        if npts is None:
            npts = 100
        mats = [arr("track2", v, "مختصات") for v in args[:4]]
        for m in mats:
            if min(m.shape) != 1:
                err("track2", "مختصات اسکالر یا بردار ستونی "
                              "باشند")
        lat1, lon1, lat2, lon2 = [m.ravel() for m in mats]
        if lat1.size != lon1.size or lat2.size != lon2.size:
            err("track2", "اندازهٔ آغاز و پایان ناسازگار است")
        if lat1.size == 1 and lat2.size > 1:
            lat1 = np.full(lat2.size, lat1[0])
            lon1 = np.full(lat2.size, lon1[0])
        if lat1.size != lat2.size:
            err("track2", "اندازهٔ آغاز و پایان ناسازگار است")
        lat1 = to_deg_val(lat1, units)
        lon1 = to_deg_val(lon1, units)
        lat2 = to_deg_val(lat2, units)
        lon2 = to_deg_val(lon2, units)
        check_lat("track2", lat1)
        check_lat("track2", lat2)
        lat_cols, lon_cols = [], []
        for i in range(lat1.size):
            la, lo = track_points(
                "track2", method, lat1[i], lon1[i], lat2[i],
                lon2[i], ellipsoid, npts)
            lat_cols.append(la)
            lon_cols.append(lo)
        lat_o = from_deg_val(np.column_stack(lat_cols), units)
        lon_o = from_deg_val(np.column_stack(lon_cols), units)
        return emit_latlon(it, lat_o, lon_o)

    def track1(it, a):
        method, args = split_method("track1", a, "gc")
        need("track1", args, 3, 7)
        lat0 = scalar("track1", args[0], "lat0")
        lon0 = scalar("track1", args[1], "lon0")
        az_m = arr("track1", args[2], "az")
        if min(az_m.shape) != 1:
            err("track1", "az اسکالر یا بردار ستونی باشد")
        azs = az_m.ravel()
        rest = list(args[3:])
        arclen = None
        # first numeric tail argument is arclen unless it is
        # an ellipsoid struct or the tail is only units/npts
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StructArray):
            cand = arr("track1", rest[0], "arclen")
            # [a e] ellipsoid with no arclen is recognised
            # only when a further tail argument follows and
            # the pair cannot be a range (a > 360 or e < 1
            # with a large semimajor axis)
            if cand.size == 2 and len(rest) > 1 \
                    and abs(cand.ravel()[0]) > 360.0 \
                    and 0.0 <= cand.ravel()[1] < 1.0:
                pass
            else:
                arclen = cand
                rest = rest[1:]
        ellipsoid, units, npts = parse_tail(
            "track1", rest, allow_npts=True)
        if npts is None:
            npts = 100
        lat0 = to_deg_val(lat0, units)
        lon0 = to_deg_val(lon0, units)
        azs = to_deg_val(azs, units)
        check_lat("track1", np.array([lat0]))
        # arclen forms: scalar range, [start end] rows, or a
        # column of ranges paired with azimuths
        ranges = None
        if arclen is None or arclen.size == 0:
            ranges = [(None, None)] * azs.size
        elif arclen.size == 1:
            r = float(arclen.ravel()[0])
            if ellipsoid is None:
                r = to_deg_val(r, units)
            ranges = [(0.0, r)] * azs.size
        elif arclen.shape[1] == 2 and arclen.shape[0] >= 1 \
                and (azs.size == 1
                     or arclen.shape[0] == azs.size):
            rows = arclen if arclen.shape[0] == azs.size \
                else np.repeat(arclen, azs.size, axis=0)
            ranges = []
            for row in rows:
                s0, s1 = float(row[0]), float(row[1])
                if ellipsoid is None:
                    s0 = to_deg_val(s0, units)
                    s1 = to_deg_val(s1, units)
                ranges.append((s0, s1))
        elif min(arclen.shape) == 1:
            vals = arclen.ravel()
            if vals.size == azs.size:
                ranges = []
                for v in vals:
                    r = float(v)
                    if ellipsoid is None:
                        r = to_deg_val(r, units)
                    ranges.append((0.0, r))
            elif azs.size == 1:
                # distances from the start along one track
                dists = vals.astype(float)
                if ellipsoid is None:
                    dists = to_deg_val(dists, units)
                lats = np.empty(dists.size)
                lons = np.empty(dists.size)
                for i, s in enumerate(dists):
                    lats[i], lons[i] = direct(
                        "track1", method, lat0, lon0, s,
                        azs[0], ellipsoid)
                return emit_latlon(
                    it,
                    from_deg_val(lats.reshape(-1, 1), units),
                    from_deg_val(lons.reshape(-1, 1), units))
            else:
                err("track1", "اندازهٔ az و arclen ناسازگار "
                              "است")
        else:
            err("track1", "arclen اسکالر، بردار ستونی یا "
                          "ماتریس دو ستونی [start end] باشد")
        lat_cols, lon_cols = [], []
        for azv, (s0, s1) in zip(azs, ranges):
            if s0 is None:
                s0, s1 = _complete_range(
                    method, lat0, azv, ellipsoid)
            lats = np.empty(npts)
            lons = np.empty(npts)
            for i, s in enumerate(np.linspace(s0, s1, npts)):
                lats[i], lons[i] = direct(
                    "track1", method, lat0, lon0, s, azv,
                    ellipsoid)
            lat_cols.append(lats)
            lon_cols.append(lons)
        lat_o = from_deg_val(np.column_stack(lat_cols), units)
        lon_o = from_deg_val(np.column_stack(lon_cols), units)
        return emit_latlon(it, lat_o, lon_o)

    def _complete_range(method, lat0, az, ellipsoid):
        if method == "gc":
            if ellipsoid is None:
                return 0.0, 360.0
            a, e = ellipsoid
            return 0.0, 2.0 * meridian_arc(math.pi / 2, a, e) \
                * 2.0
        # complete rhumb: pole to pole along the rhumb line
        cos_az = math.cos(az * D2R)
        if ellipsoid is None:
            if abs(cos_az) < 1e-12:
                return 0.0, 360.0
            north = (90.0 - lat0) / cos_az \
                if cos_az > 0 else (90.0 + lat0) / -cos_az
            south = (90.0 + lat0) / cos_az \
                if cos_az > 0 else (90.0 - lat0) / -cos_az
            return -abs(south), abs(north)
        a, e = ellipsoid
        quad = meridian_arc(math.pi / 2, a, e)
        here = meridian_arc(lat0 * D2R, a, e)
        if abs(cos_az) < 1e-12:
            phi = lat0 * D2R
            n = a / math.sqrt(1 - (e * math.sin(phi)) ** 2)
            return 0.0, 2 * math.pi * n * math.cos(phi)
        north = (quad - here) / cos_az if cos_az > 0 \
            else (quad + here) / -cos_az
        south = (quad + here) / cos_az if cos_az > 0 \
            else (quad - here) / -cos_az
        return -abs(south), abs(north)

    # ---------- scircle1 / scircle2 ----------
    def _scircle(it, name, method, centers, radii, rest):
        az_pair = None
        rest = list(rest)
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StructArray):
            cand = arr(name, rest[0], "az")
            if cand.size == 0:
                rest = rest[1:]
            elif cand.size == 2:
                az_pair = cand.ravel()
                rest = rest[1:]
            elif cand.size == 1 and len(rest) == 1:
                err(name, "az بازهٔ دو عضوی [az1 az2] یا [] "
                          "باشد")
        ellipsoid, units, npts = parse_tail(
            name, rest, allow_npts=True)
        if npts is None:
            npts = 100
        lat_cols, lon_cols = [], []
        for (lat0, lon0), rad in zip(centers, radii):
            lat0 = to_deg_val(lat0, units)
            lon0 = to_deg_val(lon0, units)
            check_lat(name, np.array([lat0]))
            r = rad
            if ellipsoid is None:
                r = to_deg_val(r, units)
            if az_pair is None:
                azs = np.linspace(0.0, 360.0, npts)
            else:
                azs = np.linspace(
                    to_deg_val(float(az_pair[0]), units),
                    to_deg_val(float(az_pair[1]), units), npts)
            lats = np.empty(npts)
            lons = np.empty(npts)
            for i, azv in enumerate(azs):
                lats[i], lons[i] = direct(
                    name, method, lat0, lon0, r, azv, ellipsoid)
            lat_cols.append(lats)
            lon_cols.append(lons)
        lat_o = from_deg_val(np.column_stack(lat_cols), units)
        lon_o = from_deg_val(np.column_stack(lon_cols), units)
        return emit_latlon(it, lat_o, lon_o)

    def scircle1(it, a):
        method, args = split_method("scircle1", a, "gc")
        need("scircle1", args, 3, 7)
        mats = [arr("scircle1", v, "ورودی") for v in args[:3]]
        for m in mats:
            if min(m.shape) != 1:
                err("scircle1", "مرکز و شعاع اسکالر یا بردار "
                                "ستونی باشند")
        lat0, lon0, rad = [m.ravel() for m in mats]
        k = max(lat0.size, lon0.size, rad.size)
        lat0 = np.broadcast_to(lat0, (k,))
        lon0 = np.broadcast_to(lon0, (k,))
        rad = np.broadcast_to(rad, (k,))
        if np.any(rad < 0):
            err("scircle1", "شعاع نامنفی باشد")
        centers = list(zip(lat0, lon0))
        return _scircle(it, "scircle1", method, centers,
                        list(rad), args[3:])

    def scircle2(it, a):
        method, args = split_method("scircle2", a, "gc")
        need("scircle2", args, 4, 8)
        mats = [arr("scircle2", v, "مختصات") for v in args[:4]]
        for m in mats:
            if min(m.shape) != 1:
                err("scircle2", "مختصات اسکالر یا بردار ستونی "
                                "باشند")
        lat0, lon0, lat1, lon1 = [m.ravel() for m in mats]
        k = max(lat0.size, lon0.size, lat1.size, lon1.size)
        lat0 = np.broadcast_to(lat0, (k,))
        lon0 = np.broadcast_to(lon0, (k,))
        lat1 = np.broadcast_to(lat1, (k,))
        lon1 = np.broadcast_to(lon1, (k,))
        # radius needs ellipsoid/units from the tail first
        rest = list(args[4:])
        probe = list(rest)
        if probe and text_of(probe[0]) is None \
                and not isinstance(probe[0], StructArray) \
                and arr("scircle2", probe[0], "az").size == 2:
            probe = probe[1:]
        ellipsoid, units, _ = parse_tail(
            "scircle2", probe, allow_npts=True)
        radii = []
        centers = []
        for i in range(k):
            c_lat = to_deg_val(lat0[i], units)
            c_lon = to_deg_val(lon0[i], units)
            p_lat = to_deg_val(lat1[i], units)
            p_lon = to_deg_val(lon1[i], units)
            check_lat("scircle2", np.array([c_lat, p_lat]))
            s, _az = inverse(method, c_lat, c_lon, p_lat,
                             p_lon, ellipsoid)
            if ellipsoid is None:
                s = from_deg_val(s, units)
            radii.append(s)
            centers.append((lat0[i], lon0[i]))
        return _scircle(it, "scircle2", method, centers,
                        radii, rest)

    # ---------- areaint / areaquad ----------
    def _signed_excess(verts):
        """Signed spherical excess of a polygon whose vertices
        are unit vectors, by fan triangulation."""
        total = 0.0
        v0 = verts[0]
        for i in range(1, len(verts) - 1):
            v1, v2 = verts[i], verts[i + 1]
            det = float(np.dot(v0, np.cross(v1, v2)))
            den = 1.0 + float(np.dot(v0, v1)
                              + np.dot(v1, v2)
                              + np.dot(v2, v0))
            total += 2.0 * math.atan2(det, den)
        return total

    def areaint(it, a):
        need("areaint", a, 2, 4)
        ellipsoid, units, _ = parse_tail("areaint", a[2:])
        lat_m = arr("areaint", a[0], "lat", allow_nan=True)
        lon_m = arr("areaint", a[1], "lon", allow_nan=True)
        if lat_m.shape != lon_m.shape:
            err("areaint", "lat و lon هم‌اندازه باشند")
        lat = to_deg_val(lat_m.ravel(), units)
        lon = to_deg_val(lon_m.ravel(), units)
        finite = np.isfinite(lat) & np.isfinite(lon)
        check_lat("areaint", lat[finite])
        # split into NaN-separated polygons
        polys = []
        cur = []
        for la, lo, ok in zip(lat, lon, finite):
            if ok:
                cur.append((la, lo))
            elif cur:
                polys.append(cur)
                cur = []
        if cur:
            polys.append(cur)
        if not polys:
            err("areaint", "چندضلعی تهی است")
        total = 0.0
        for poly in polys:
            pts = poly[:-1] if len(poly) > 1 \
                and poly[0] == poly[-1] else poly
            if len(pts) < 3:
                err("areaint", "چندضلعی دست‌کم سه رأس "
                               "می‌خواهد")
            if ellipsoid is None:
                verts = [vec(la, lo) for la, lo in pts]
                total += abs(_signed_excess(verts)) \
                    / (4 * math.pi)
            else:
                aa, e = ellipsoid
                verts = [vec(math.degrees(authalic_lat(
                    la * D2R, e)), lo) for la, lo in pts]
                ra = ellipsoid_area_radius(aa, e)
                total += abs(_signed_excess(verts)) * ra * ra
        return np.array([[total]])

    def areaquad(it, a):
        need("areaquad", a, 4, 6)
        ellipsoid, units, _ = parse_tail("areaquad", a[4:])
        mats = [arr("areaquad", v, "مختصات") for v in a[:4]]
        mats, shape = broadcast("areaquad", mats)
        lat1, lon1, lat2, lon2 = [to_deg_val(m, units)
                                  for m in mats]
        check_lat("areaquad", lat1)
        check_lat("areaquad", lat2)
        dlam = np.abs(lon2 - lon1) * D2R
        if ellipsoid is None:
            out = dlam * np.abs(np.sin(lat2 * D2R)
                                - np.sin(lat1 * D2R)) \
                / (4 * math.pi)
            return out
        aa, e = ellipsoid
        b = aa * math.sqrt(1 - e * e)

        def strip(phi):
            s = np.sin(phi)
            if e == 0.0:
                return aa * aa * s
            return (b * b / 2) * (
                s / (1 - e * e * s * s)
                + 1 / (2 * e)
                * np.log((1 + e * s) / (1 - e * s)))

        return dlam * np.abs(strip(lat2 * D2R)
                             - strip(lat1 * D2R))

    # ---------- oblateSpheroid / earthRadius ----------
    def oblate_spheroid(it, a):
        need("oblateSpheroid", a, 0, 0)
        fields = ["SemimajorAxis", "SemiminorAxis",
                  "InverseFlattening", "Eccentricity",
                  "Flattening", "ThirdFlattening",
                  "MeanRadius", "SurfaceArea", "Volume"]
        vals = [1.0, 1.0, math.inf, 0.0, 0.0, 0.0, 1.0,
                4 * math.pi, 4 / 3 * math.pi]
        row = {k: np.array([[v]]) for k, v in zip(fields, vals)}
        return StructArray(fields, [[row]])

    def earth_radius(it, a):
        need("earthRadius", a, 0, 1)
        if not a:
            return np.array([[6371000.0]])
        std = length_unit("earthRadius", a[0])
        return np.array([[6371000.0 / LENGTH_STD[std]]])

    # ---------- rsphere / rcurve ----------
    def _radii(a, e, phi):
        m = a * (1 - e * e) / (1 - (e * math.sin(phi)) ** 2) \
            ** 1.5
        n = a / math.sqrt(1 - (e * math.sin(phi)) ** 2)
        return m, n

    def rsphere(it, a):
        need("rsphere", a, 2, 7)
        kind = text_arg("rsphere", a[0], "نوع کره").lower()
        if kind == "euler":
            need("rsphere", a, 6, 7)
            units = "degrees"
            if len(a) == 7:
                units = angle_units("rsphere", a[6])
            ellipsoid = parse_ellipsoid("rsphere", a[5])
            if ellipsoid is None:
                err("rsphere", "بیضوی مرجع واجب است")
            aa, e = ellipsoid
            lat1 = to_deg_val(scalar("rsphere", a[1], "lat1"),
                              units)
            lon1 = to_deg_val(scalar("rsphere", a[2], "lon1"),
                              units)
            lat2 = to_deg_val(scalar("rsphere", a[3], "lat2"),
                              units)
            lon2 = to_deg_val(scalar("rsphere", a[4], "lon2"),
                              units)
            check_lat("rsphere", np.array([lat1, lat2]))
            s, az = vincenty_inverse(lat1, lon1, lat2, lon2,
                                     aa, e)
            mlat, mlon = vincenty_direct(lat1, lon1, s / 2, az,
                                         aa, e)
            _s, maz = vincenty_inverse(mlat, mlon, lat2, lon2,
                                       aa, e)
            m, n = _radii(aa, e, mlat * D2R)
            r = 1.0 / (math.cos(maz * D2R) ** 2 / m
                       + math.sin(maz * D2R) ** 2 / n)
            return np.array([[r]])
        ellipsoid = parse_ellipsoid("rsphere", a[1])
        if ellipsoid is None:
            err("rsphere", "بیضوی مرجع واجب است")
        aa, e = ellipsoid
        b = aa * math.sqrt(1 - e * e)
        rest = list(a[2:])
        if kind in ("biaxial", "triaxial"):
            method = "mean"
            if rest:
                method = text_arg("rsphere", rest[0],
                                  "روش").lower()
                if method not in ("mean", "norm"):
                    err("rsphere", "روش 'mean' یا 'norm' باشد")
                rest = rest[1:]
            if rest:
                err("rsphere", "ورودی اضافی است")
            if kind == "biaxial":
                r = (aa + b) / 2 if method == "mean" \
                    else math.sqrt(aa * b)
            else:
                r = (2 * aa + b) / 3 if method == "mean" \
                    else (aa * aa * b) ** (1 / 3)
            return np.array([[r]])
        if kind == "eqavol":
            if rest:
                err("rsphere", "ورودی اضافی است")
            return np.array([[(aa * aa * b) ** (1 / 3)]])
        if kind == "authalic":
            if rest:
                err("rsphere", "ورودی اضافی است")
            return np.array([[ellipsoid_area_radius(aa, e)]])
        if kind == "rectifying":
            if rest:
                err("rsphere", "ورودی اضافی است")
            return np.array([[2 * meridian_arc(
                math.pi / 2, aa, e) / math.pi]])
        if kind == "curve":
            lat = 45.0
            method = "mean"
            units = "degrees"
            for v in rest:
                if text_of(v) is not None:
                    t = text_arg("rsphere", v, "ورودی").lower()
                    if t in ("mean", "norm"):
                        method = t
                    else:
                        units = angle_units("rsphere", v)
                else:
                    lat = scalar("rsphere", v, "lat")
            lat = to_deg_val(lat, units)
            check_lat("rsphere", np.array([lat]))
            m, n = _radii(aa, e, lat * D2R)
            r = (m + n) / 2 if method == "mean" \
                else math.sqrt(m * n)
            return np.array([[r]])
        err("rsphere", f"نوع «{kind}» مستند نیست؛ biaxial و "
                       "triaxial و eqavol و authalic و "
                       "rectifying و curve و euler است")

    def rcurve(it, a):
        need("rcurve", a, 2, 4)
        args = list(a)
        kind = "parallel"
        if text_of(args[0]) is not None:
            kind = text_arg("rcurve", args[0], "نوع").lower()
            if kind not in ("parallel", "meridian",
                            "transverse"):
                err("rcurve", f"نوع «{kind}» مستند نیست؛ "
                              "'parallel' و 'meridian' و "
                              "'transverse' است")
            args = args[1:]
        need("rcurve", args, 2, 3)
        ellipsoid = parse_ellipsoid("rcurve", args[0])
        if ellipsoid is None:
            err("rcurve", "بیضوی مرجع واجب است")
        units = "degrees"
        if len(args) == 3:
            units = angle_units("rcurve", args[2])
        lat = to_deg_val(arr("rcurve", args[1], "lat"), units)
        check_lat("rcurve", lat)
        aa, e = ellipsoid
        phi = lat * D2R
        if kind == "meridian":
            return aa * (1 - e * e) \
                / (1 - (e * np.sin(phi)) ** 2) ** 1.5
        if kind == "transverse":
            return aa / np.sqrt(1 - (e * np.sin(phi)) ** 2)
        b = aa * math.sqrt(1 - e * e)
        return b * np.cos(phi) \
            / np.sqrt(1 - (e * np.cos(phi)) ** 2)

    # ---------- convertlat ----------
    LAT_TYPES = ("geodetic", "authalic", "conformal",
                 "geocentric", "isometric", "parametric",
                 "rectifying")

    def _lat_from_geodetic(phi, e, kind):
        f = 1.0 - math.sqrt(1.0 - e * e)
        if kind == "geodetic":
            return phi
        if kind == "authalic":
            return authalic_lat(phi, e)
        if kind == "conformal":
            return 2 * math.atan(math.exp(isometric(phi, e))) \
                - math.pi / 2
        if kind == "isometric":
            return isometric(phi, e)
        if kind == "geocentric":
            return math.atan((1 - e * e) * math.tan(phi))
        if kind == "parametric":
            return math.atan((1 - f) * math.tan(phi))
        # rectifying
        return math.pi / 2 * meridian_arc(phi, 1.0, e) \
            / meridian_arc(math.pi / 2, 1.0, e)

    def _geodetic_from_lat(val, e, kind):
        f = 1.0 - math.sqrt(1.0 - e * e)
        if kind == "geodetic":
            return val
        if kind == "authalic":
            return geodetic_from_authalic(val, e)
        if kind == "conformal":
            psi = math.log(math.tan(math.pi / 4 + val / 2))
            return _geodetic_from_lat(psi, e, "isometric")
        if kind == "isometric":
            phi = 2 * math.atan(math.exp(val)) - math.pi / 2
            for _ in range(60):
                step = (isometric(phi, e) - val) \
                    * (1 - (e * math.sin(phi)) ** 2) \
                    / (1 - e * e) * math.cos(phi)
                phi -= step
                if abs(step) < 1e-14:
                    break
            return phi
        if kind == "geocentric":
            return math.atan(math.tan(val) / (1 - e * e))
        if kind == "parametric":
            return math.atan(math.tan(val) / (1 - f))
        # rectifying: Newton on meridian arc
        target = val / (math.pi / 2) \
            * meridian_arc(math.pi / 2, 1.0, e)
        phi = val
        for _ in range(60):
            m = (1 - e * e) \
                / (1 - (e * math.sin(phi)) ** 2) ** 1.5
            step = (meridian_arc(phi, 1.0, e) - target) / m
            phi -= step
            if abs(step) < 1e-14:
                break
        return phi

    def convertlat(it, a):
        need("convertlat", a, 4, 5)
        ellipsoid = parse_ellipsoid("convertlat", a[0])
        if ellipsoid is None:
            err("convertlat", "بیضوی مرجع واجب است: "
                              "convertlat(ellipsoid,lat,from,"
                              "to,units)")
        _aa, e = ellipsoid
        units = "degrees"
        if len(a) == 5:
            units = angle_units("convertlat", a[4])
        src = text_arg("convertlat", a[2], "نوع مبدأ").lower()
        dst = text_arg("convertlat", a[3], "نوع مقصد").lower()
        for t in (src, dst):
            if t not in LAT_TYPES:
                err("convertlat", f"نوع عرض «{t}» مستند "
                                  "نیست؛ geodetic و authalic "
                                  "و conformal و geocentric و "
                                  "isometric و parametric و "
                                  "rectifying است")
        lat = arr("convertlat", a[1], "lat")
        vals = lat * D2R if units == "degrees" else lat
        out = np.empty(vals.size)
        for i, v in enumerate(vals.ravel()):
            if src != "isometric" \
                    and abs(v) > math.pi / 2 + 1e-12:
                err("convertlat", "عرض در [-90, 90] درجه "
                                  "باشد")
            phi = _geodetic_from_lat(float(v), e, src)
            out[i] = _lat_from_geodetic(phi, e, dst)
        out = out.reshape(lat.shape)
        return out / D2R if units == "degrees" else out

    # ---------- ellipse axis helpers ----------
    def _pair_or_two(name, a, what1, what2):
        need(name, a, 1, 2)
        if len(a) == 1:
            m = arr(name, a[0], "vec")
            if m.size != 2:
                err(name, f"vec بردار دو عضوی [{what1} "
                          f"{what2}] باشد")
            return (np.array([[float(m.ravel()[0])]]),
                    np.array([[float(m.ravel()[1])]]))
        mats = [arr(name, v, w)
                for v, w in zip(a, (what1, what2))]
        mats, _shape = broadcast(name, mats)
        return mats[0], mats[1]

    def axes2ecc(it, a):
        semimajor, semiminor = _pair_or_two(
            "axes2ecc", a, "semimajor", "semiminor")
        if np.any(semimajor <= 0) or np.any(semiminor < 0) \
                or np.any(semiminor > semimajor):
            err("axes2ecc", "0 <= semiminor <= semimajor و "
                            "semimajor مثبت باشد")
        return np.sqrt(1 - (semiminor / semimajor) ** 2)

    def majaxis(it, a):
        semiminor, ecc = _pair_or_two(
            "majaxis", a, "semiminor", "ecc")
        if np.any(semiminor < 0) or np.any(ecc < 0) \
                or np.any(ecc >= 1):
            err("majaxis", "semiminor نامنفی و ecc در [0,1) "
                           "باشد")
        return semiminor / np.sqrt(1 - ecc ** 2)

    def minaxis(it, a):
        semimajor, ecc = _pair_or_two(
            "minaxis", a, "semimajor", "ecc")
        if np.any(semimajor < 0) or np.any(ecc < 0) \
                or np.any(ecc >= 1):
            err("minaxis", "semimajor نامنفی و ecc در [0,1) "
                           "باشد")
        return semimajor * np.sqrt(1 - ecc ** 2)

    def _ecc_unary(name, a, lo, hi, fn, what):
        need(name, a, 1, 1)
        x = arr(name, a[0], what)
        if np.any(x < lo) or np.any(x > hi):
            err(name, f"{what} در [{lo}, {hi}] باشد")
        return fn(x)

    def ecc2flat(it, a):
        return _ecc_unary("ecc2flat", a, 0.0, 1.0,
                          lambda e: 1 - np.sqrt(1 - e ** 2),
                          "ecc")

    def flat2ecc(it, a):
        return _ecc_unary("flat2ecc", a, 0.0, 1.0,
                          lambda f: np.sqrt(2 * f - f ** 2),
                          "flattening")

    def ecc2n(it, a):
        def fn(e):
            f = 1 - np.sqrt(1 - e ** 2)
            return f / (2 - f)
        return _ecc_unary("ecc2n", a, 0.0, 1.0, fn, "ecc")

    def n2ecc(it, a):
        def fn(n):
            f = 2 * n / (1 + n)
            return np.sqrt(2 * f - f ** 2)
        return _ecc_unary("n2ecc", a, 0.0, 1.0, fn,
                          "third flattening")

    # ---------- distdim / unitsratio / validateLengthUnit --
    # distdim unit set: ft is the U.S. survey foot there
    DISTDIM_LENGTH = {
        "km": 1000.0, "kilometers": 1000.0,
        "kilometer": 1000.0, "kilometres": 1000.0,
        "m": 1.0, "meters": 1.0, "meter": 1.0,
        "metres": 1.0,
        "nm": 1852.0, "nauticalmiles": 1852.0,
        "nauticalmile": 1852.0,
        "ft": 1200.0 / 3937.0, "feet": 1200.0 / 3937.0,
        "foot": 1200.0 / 3937.0,
        "mi": 1609.344, "sm": 1609.344, "miles": 1609.344,
        "mile": 1609.344, "statutemiles": 1609.344,
        "statutemile": 1609.344,
    }
    DISTDIM_ANGLE = {"degrees": D2R, "degree": D2R,
                     "deg": D2R, "radians": 1.0,
                     "radian": 1.0, "rad": 1.0}
    PLANET_RADIUS_KM = {"earth": 6371.0, "mars": 3390.0}

    def distdim(it, a):
        need("distdim", a, 3, 4)
        dist = arr("distdim", a[0], "dist")
        src = norm_unit(text_arg("distdim", a[1], "واحد مبدأ"))
        dst = norm_unit(text_arg("distdim", a[2], "واحد مقصد"))
        src_ang = src in DISTDIM_ANGLE
        dst_ang = dst in DISTDIM_ANGLE
        if not src_ang and src not in DISTDIM_LENGTH:
            err("distdim", f"واحد «{src}» در مجموعهٔ مستند "
                           "distdim نیست")
        if not dst_ang and dst not in DISTDIM_LENGTH:
            err("distdim", f"واحد «{dst}» در مجموعهٔ مستند "
                           "distdim نیست")
        if src_ang and dst_ang:
            return dist * DISTDIM_ANGLE[src] \
                / DISTDIM_ANGLE[dst]
        if not src_ang and not dst_ang:
            return dist * DISTDIM_LENGTH[src] \
                / DISTDIM_LENGTH[dst]
        # angular <-> length through a reference sphere
        length_unit = dst if src_ang else src
        metres = DISTDIM_LENGTH[length_unit]
        radius = 6371000.0 / metres
        if len(a) == 4 and not is_empty(a[3]):
            v = a[3]
            if text_of(v) is not None:
                body = text_arg("distdim", v,
                                "نام جرم").lower()
                if body not in PLANET_RADIUS_KM:
                    err("distdim", f"شعاع کرهٔ «{body}» در "
                                   "جدول تراز نیست؛ فقط "
                                   "'earth' و 'mars' ساخته "
                                   "شده‌اند و عدد ساخته "
                                   "نمی‌شود (نقص D7 در "
                                   "fuzz590-fa.md)")
                radius = PLANET_RADIUS_KM[body] * 1000.0 \
                    / metres
            elif isinstance(v, StructArray):
                got = parse_ellipsoid("distdim", v)
                radius = got[0]
            else:
                radius = scalar("distdim", v, "radius")
                if radius <= 0:
                    err("distdim", "radius مثبت باشد")
        if src_ang:
            return dist * DISTDIM_ANGLE[src] * radius
        return dist / radius / DISTDIM_ANGLE[dst]

    def unitsratio(it, a):
        need("unitsratio", a, 2, 2)
        target = text_arg("unitsratio", a[0], "واحد هدف")
        original = text_arg("unitsratio", a[1], "واحد مبدأ")
        t_ang = ANGLE_LOOKUP.get(norm_unit(target))
        o_ang = ANGLE_LOOKUP.get(norm_unit(original))
        if t_ang or o_ang:
            if not (t_ang and o_ang):
                err("unitsratio", "هر دو واحد زاویه‌ای یا هر "
                                  "دو طولی باشند")
            return np.array([[ANGLE_STD[o_ang]
                              / ANGLE_STD[t_ang]]])
        t_std = length_unit("unitsratio", a[0])
        o_std = length_unit("unitsratio", a[1])
        return np.array([[LENGTH_STD[o_std]
                          / LENGTH_STD[t_std]]])

    def validate_length_unit(it, a):
        need("validateLengthUnit", a, 1, 4)
        return length_unit("validateLengthUnit", a[0])

    # ---------- meanm / stdm / stdist ----------
    def _point_sets(name, lat_m, lon_m):
        """List of (lat, lon) column sets; matrix means one
        set per column."""
        if lat_m.shape != lon_m.shape:
            if min(lat_m.shape) == 1 and min(lon_m.shape) == 1 \
                    and lat_m.size == lon_m.size:
                return [(lat_m.ravel(), lon_m.ravel())], True
            err(name, "lat و lon هم‌اندازه باشند")
        if min(lat_m.shape) == 1:
            return [(lat_m.ravel(), lon_m.ravel())], True
        return [(lat_m[:, j], lon_m[:, j])
                for j in range(lat_m.shape[1])], False

    def _mean_point(name, lat, lon, ellipsoid):
        e = ellipsoid[1] if ellipsoid else 0.0
        vs = []
        for la, lo in zip(lat, lon):
            beta = math.degrees(authalic_lat(la * D2R, e))
            vs.append(vec(beta, lo))
        total = np.sum(vs, axis=0)
        if np.linalg.norm(total) <= 1e-12 * len(vs):
            err(name, "نقاط چنان پراکنده‌اند که میانگین "
                      "جغرافیایی تعریف نشده است")
        beta_bar, lon_bar = latlon(total)
        lat_bar = math.degrees(geodetic_from_authalic(
            beta_bar * D2R, e))
        return lat_bar, lon_bar

    def _stats_args(name, a):
        need(name, a, 2, 4)
        ellipsoid, units, _ = parse_tail(name, a[2:])
        lat_m = arr(name, a[0], "lat")
        lon_m = arr(name, a[1], "lon")
        sets, single = _point_sets(name, lat_m, lon_m)
        sets = [(to_deg_val(la, units), to_deg_val(lo, units))
                for la, lo in sets]
        for la, _lo in sets:
            check_lat(name, la)
        return sets, single, ellipsoid, units

    def meanm(it, a):
        sets, single, ellipsoid, units = _stats_args(
            "meanm", a)
        lat_bars, lon_bars = [], []
        for la, lo in sets:
            mlat, mlon = _mean_point("meanm", la, lo, ellipsoid)
            lat_bars.append(mlat)
            lon_bars.append(mlon)
        lat_o = from_deg_val(np.array([lat_bars]), units)
        lon_o = from_deg_val(np.array([lon_bars]), units)
        if nout(it) <= 1:
            return np.hstack([lat_o, lon_o])
        return multi_out(it, [lat_o, lon_o])

    def stdm(it, a):
        sets, single, ellipsoid, units = _stats_args(
            "stdm", a)
        lat_devs, lon_devs = [], []
        for la, lo in sets:
            if la.size < 2:
                err("stdm", "دست‌کم دو نقطه لازم است")
            mlat, mlon = _mean_point("stdm", la, lo, ellipsoid)
            lat_rms = math.sqrt(
                float(np.sum((la - mlat) ** 2)) / (la.size - 1))
            if ellipsoid is None:
                lat_dev = from_deg_val(lat_rms, units)
                dep = np.abs(wrap180(lo - mlon)) \
                    * np.cos(la * D2R)
                lon_dev = from_deg_val(math.sqrt(
                    float(np.sum(dep ** 2)) / (la.size - 1)),
                    units)
            else:
                aa, e = ellipsoid
                lat_dev = lat_rms * D2R * aa
                phi = la * D2R
                n = aa / np.sqrt(1 - (e * np.sin(phi)) ** 2)
                dep = n * np.cos(phi) \
                    * np.abs(wrap180(lo - mlon)) * D2R
                lon_dev = math.sqrt(
                    float(np.sum(dep ** 2)) / (la.size - 1))
            lat_devs.append(lat_dev)
            lon_devs.append(lon_dev)
        lat_o = np.array([lat_devs])
        lon_o = np.array([lon_devs])
        if nout(it) <= 1:
            return np.hstack([lat_o, lon_o])
        return multi_out(it, [lat_o, lon_o])

    def stdist(it, a):
        sets, single, ellipsoid, units = _stats_args(
            "stdist", a)
        out = []
        for la, lo in sets:
            mlat, mlon = _mean_point("stdist", la, lo,
                                     ellipsoid)
            dists = [inverse("gc", mlat, mlon, la_i, lo_i,
                             ellipsoid)[0]
                     for la_i, lo_i in zip(la, lo)]
            mean_d = float(np.mean(dists))
            if ellipsoid is None:
                mean_d = from_deg_val(mean_d, units)
            out.append(mean_d)
        return np.array([out])

    # ---------- newpole / rotatem ----------
    def newpole(it, a):
        need("newpole", a, 2, 3)
        units = "degrees"
        if len(a) == 3:
            units = angle_units("newpole", a[2])
        plat = to_deg_val(scalar("newpole", a[0], "polelat"),
                          units)
        plon = to_deg_val(scalar("newpole", a[1], "polelon"),
                          units)
        check_lat("newpole", np.array([plat]))
        if abs(abs(plat) - 90.0) < 1e-12:
            clat, clon = 0.0, wrap180(plon + 180.0) \
                if plat > 0 else wrap180(plon)
            orient = 0.0
        else:
            clat, clon = sphere_reckon(plat, plon, 90.0, 0.0)
            # a southern point reaches the new north pole
            # only with orientation 180 (deviation D5)
            orient = 0.0 if plat >= 0 else 180.0
        return np.array([[from_deg_val(clat, units),
                          from_deg_val(clon, units),
                          from_deg_val(orient, units)]])

    def _origin_basis(origin):
        """Orthonormal basis (ex, ey, ez) of the rotated
        system; origin = [lat lon orientation] in degrees."""
        clat, clon = origin[0], origin[1]
        theta = origin[2] if len(origin) > 2 else 0.0
        ex = vec(clat, clon)
        north = np.array([0.0, 0.0, 1.0])
        t = north - np.dot(north, ex) * ex
        if np.linalg.norm(t) < 1e-14:
            # origin at a pole: tangent toward north pole is
            # along the origin meridian
            t = vec(0.0, clon + 180.0) if clat > 0 \
                else vec(0.0, clon)
            t = t - np.dot(t, ex) * ex
        t = t / np.linalg.norm(t)
        s = np.cross(ex, t)
        ez = math.cos(theta * D2R) * t \
            + math.sin(theta * D2R) * s
        ey = np.cross(ez, ex)
        return ex, ey, ez

    def rotatem(it, a):
        need("rotatem", a, 4, 5)
        units = "radians"
        if len(a) == 5:
            units = angle_units("rotatem", a[4])
        direction = text_arg("rotatem", a[3],
                             "جهت").lower()
        if direction not in ("forward", "inverse"):
            err("rotatem", "جهت 'forward' یا 'inverse' باشد")
        origin_m = arr("rotatem", a[2], "origin")
        if origin_m.size not in (2, 3):
            err("rotatem", "origin بردار [lat lon orientation] "
                           "باشد")
        origin = [to_deg_val(float(v), units)
                  for v in origin_m.ravel()]
        check_lat("rotatem", np.array([origin[0]]))
        ex, ey, ez = _origin_basis(origin)
        lat_m = arr("rotatem", a[0], "lat", allow_nan=True)
        lon_m = arr("rotatem", a[1], "lon", allow_nan=True)
        if lat_m.shape != lon_m.shape:
            err("rotatem", "lat و lon هم‌اندازه باشند")
        lat = to_deg_val(lat_m, units)
        lon = to_deg_val(lon_m, units)
        finite = np.isfinite(lat) & np.isfinite(lon)
        check_lat("rotatem", lat[finite])
        lat_o = np.full(lat.shape, np.nan)
        lon_o = np.full(lon.shape, np.nan)
        for idx in zip(*np.where(finite)):
            p = vec(lat[idx], lon[idx])
            if direction == "forward":
                q = np.array([np.dot(p, ex), np.dot(p, ey),
                              np.dot(p, ez)])
            else:
                q = p[0] * ex + p[1] * ey + p[2] * ez
            la, lo = latlon(q)
            lat_o[idx] = la
            lon_o[idx] = lo
        return multi_out(it, [from_deg_val(lat_o, units),
                              from_deg_val(lon_o, units)])

    # ---------- DM / DMS ----------
    def _split_degrees(name, a, parts):
        need(name, a, 1, 1)
        m = arr(name, a[0], "degrees")
        if m.shape[1] != 1:
            err(name, "ورودی بردار ستونی باشد")
        vals = m.ravel()
        sign = np.sign(vals)
        rest = np.abs(vals)
        deg = np.floor(rest)
        rest = (rest - deg) * 60.0
        if parts == 2:
            out = np.column_stack([deg, rest])
        else:
            minute = np.floor(rest)
            second = (rest - minute) * 60.0
            # guard against 59.9999999 rounding up
            carry = second >= 60.0 - 1e-9
            second = np.where(carry, 0.0, second)
            minute = minute + carry
            carry2 = minute >= 60.0
            minute = np.where(carry2, 0.0, minute)
            deg = deg + carry2
            out = np.column_stack([deg, minute, second])
        if parts == 2:
            carry = out[:, 1] >= 60.0 - 1e-9
            out[carry, 1] = 0.0
            out[carry, 0] += 1.0
        # sign on first nonzero element of each row
        for i in range(out.shape[0]):
            if sign[i] < 0:
                for j in range(out.shape[1]):
                    if out[i, j] != 0:
                        out[i, j] = -out[i, j]
                        break
        return out

    def _join_degrees(name, a, parts):
        need(name, a, 1, 1)
        m = arr(name, a[0], "DM/DMS")
        if m.shape[1] != parts:
            err(name, f"ورودی ماتریس {parts} ستونی باشد")
        deg = m[:, 0]
        minute = m[:, 1]
        second = m[:, 2] if parts == 3 else np.zeros_like(deg)
        if np.any(deg != np.floor(deg)):
            err(name, "درجه عدد صحیح باشد")
        if parts == 3 and np.any(minute != np.floor(minute)):
            err(name, "دقیقه عدد صحیح باشد")
        if np.any(np.abs(minute) >= 60) \
                or np.any(np.abs(second) >= 60):
            err(name, "دقیقه و ثانیه در بازهٔ (-60, 60) باشند")
        for row in m:
            nz = [v for v in row if v != 0]
            if nz and any(v < 0 for v in nz[1:]):
                err(name, "علامت فقط روی نخستین عنصر ناصفر "
                          "هر سطر باشد و بقیه نامنفی باشند")
        sign = np.sign(deg)
        sign = np.where(sign == 0, np.sign(minute), sign)
        sign = np.where(sign == 0, np.sign(second), sign)
        sign = np.where(sign == 0, 1.0, sign)
        out = sign * (np.abs(deg) + np.abs(minute) / 60.0
                      + np.abs(second) / 3600.0)
        return out.reshape(-1, 1)

    def degrees2dm(it, a):
        return _split_degrees("degrees2dm", a, 2)

    def degrees2dms(it, a):
        return _split_degrees("degrees2dms", a, 3)

    def dm2degrees(it, a):
        return _join_degrees("dm2degrees", a, 2)

    def dms2degrees(it, a):
        return _join_degrees("dms2degrees", a, 3)

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("track", track,
        "[lattrk,lontrk] = track(lat,lon) یا track(waypts)\n"
        "نقاط مسیر میان نقاط ناوبری؛ روش پیش‌فرض 'rh' (رامب) "
        "و npts پیش‌فرض ۳۰ در هر قطعه است؛ بیضوی مرجع و واحد "
        "'radians' و روش 'gc' نیز هست و خروجی تکی ماتریس "
        "[lat lon] است.\n"
        "مثال: [la,lo]=track([0 0;0 10]); s=lo(end)", (-1, 2))
    reg("track1", track1,
        "[lat,lon] = track1(lat0,lon0,az,arclen)\n"
        "مسیر از مبدأ با آزیموت و برد؛ روش پیش‌فرض 'gc' و "
        "npts پیش‌فرض ۱۰۰ است؛ بی‌arclen مسیر کامل و با "
        "بیضوی مرجع arclen فاصلهٔ خطی در واحد نیم‌محور بزرگ "
        "است؛ arclen بردار ستونی برد چند مسیر و ماتریس دو "
        "ستونی بازهٔ [start end] است.\n"
        "مثال: [la,lo]=track1(0,0,90,10); s=lo(end)", (-1, 2))
    reg("track2", track2,
        "[lattrk,lontrk] = track2(lat1,lon1,lat2,lon2)\n"
        "نقاط مسیر میان آغاز و پایان؛ روش پیش‌فرض 'gc' و "
        "npts پیش‌فرض ۱۰۰ است؛ پایان بردار ستونی چند مسیر "
        "می‌سازد و با بیضوی مرجع مسیر ژئودزیک است.\n"
        "مثال: [la,lo]=track2(40.71,-74.01,48.86,2.35); "
        "s=la(end)", (-1, 2))
    reg("departure", departure,
        "dist = departure(long1,long2,lat)\n"
        "فاصله در امتداد مدار میان دو نصف‌النهار؛ روی کره "
        "درجهٔ کمان و با بیضوی مرجع فاصلهٔ خطی در واحد "
        "نیم‌محور بزرگ است.\n"
        "مثال: s=departure(0,10,60)")
    reg("meridianarc", meridianarc,
        "s = meridianarc(phi1,phi2,ellipsoid)\n"
        "طول کمان نصف‌النهاری میان دو عرض رادیانی روی "
        "بیضوی مرجع، علامت‌دار و در واحد نیم‌محور بزرگ.\n"
        "مثال: s=meridianarc(0,pi/4,wgs84Ellipsoid())/1000")
    reg("gc2sc", gc2sc,
        "[lat,lon,radius] = gc2sc(lat0,lon0,az)\n"
        "مرکز و شعاع دایرهٔ بزرگ گذرنده از نقطه با آزیموت؛ "
        "شعاع همواره ۹۰ درجه و خروجی تکی [lat lon radius] "
        "است.\n"
        "مثال: [la,lo,r]=gc2sc(-25,-70,45); s=r", (-1, 3))
    reg("scircle1", scircle1,
        "[lat,lon] = scircle1(lat0,lon0,rad)\n"
        "دایرهٔ کوچک با مرکز و شعاع؛ az بازهٔ آزیموتی کمان "
        "و روش پیش‌فرض 'gc' و npts پیش‌فرض ۱۰۰ است؛ با "
        "بیضوی مرجع شعاع فاصلهٔ خطی است.\n"
        "مثال: [la,lo]=scircle1(0,0,10); s=max(la)", (-1, 2))
    reg("scircle2", scircle2,
        "[lat,lon] = scircle2(lat0,lon0,lat1,lon1)\n"
        "دایرهٔ کوچک با مرکز و نقطه‌ای روی محیط؛ az و "
        "بیضوی مرجع و واحد و npts مانند scircle1 است.\n"
        "مثال: [la,lo]=scircle2(67,-135,55,-135); "
        "s=max(la)", (-1, 2))
    reg("areaint", areaint,
        "area = areaint(lat,lon)\n"
        "مساحت چندضلعی جغرافیایی؛ روی کره کسر سطح کرهٔ "
        "واحد و با بیضوی مرجع مساحت در واحد مربع نیم‌محور "
        "بزرگ است؛ چندضلعی‌های جدا با NaN جدا می‌شوند.\n"
        "مثال: s=areaint([0 0 10 10],[0 10 10 0])")
    reg("areaquad", areaquad,
        "aq = areaquad(lat1,lon1,lat2,lon2)\n"
        "مساحت چهارضلعی عرض‌وطولی میان دو مدار و دو "
        "نصف‌النهار؛ روی کره کسر سطح کرهٔ واحد و با بیضوی "
        "مرجع مساحت در واحد مربع نیم‌محور بزرگ است.\n"
        "مثال: s=areaquad(0,0,90,360)")
    reg("oblateSpheroid", oblate_spheroid,
        "s = oblateSpheroid\n"
        "کره‌وار پخ به‌صورت ساختار با فیلدهای SemimajorAxis "
        "و SemiminorAxis و InverseFlattening و "
        "Eccentricity و Flattening و ThirdFlattening و "
        "MeanRadius و SurfaceArea و Volume؛ پیش‌فرض کرهٔ "
        "واحد است (نقص D1).\n"
        "مثال: e=oblateSpheroid; s=e.SemimajorAxis", (0, 1))
    reg("earthRadius", earth_radius,
        "R = earthRadius یا earthRadius(lengthUnit)\n"
        "شعاع میانگین زمین: 6371000 متر یا در واحد طول "
        "داده‌شده از مجموعهٔ validateLengthUnit.\n"
        "مثال: s=earthRadius('km')")
    reg("rsphere", rsphere,
        "r = rsphere('authalic',ellipsoid)\n"
        "شعاع کره‌های کمکی: biaxial و triaxial و eqavol و "
        "authalic و rectifying و curve و euler، در واحد "
        "نیم‌محور بزرگ بیضوی.\n"
        "مثال: s=rsphere('triaxial',wgs84Ellipsoid('km'))")
    reg("convertlat", convertlat,
        "latout = convertlat(ellipsoid,latin,from,to,units)\n"
        "تبدیل میان نوع‌های عرض: geodetic و authalic و "
        "conformal و geocentric و isometric و parametric و "
        "rectifying.\n"
        "مثال: s=convertlat(wgs84Ellipsoid(),45,'geodetic',"
        "'authalic','degrees')")
    reg("rcurve", rcurve,
        "r = rcurve(ellipsoid,lat) یا rcurve('meridian',"
        "ellipsoid,lat)\n"
        "شعاع انحنای بیضوی: parallel پیش‌فرض و meridian و "
        "transverse، در واحد نیم‌محور بزرگ.\n"
        "مثال: s=rcurve('transverse',wgs84Ellipsoid('km'),"
        "45)")
    reg("axes2ecc", axes2ecc,
        "ecc = axes2ecc(semimajor,semiminor)\n"
        "خروج از مرکز بیضی از نیم‌محورهای بزرگ و کوچک؛ "
        "صورت برداری axes2ecc([semimajor semiminor]) نیز "
        "هست.\n"
        "مثال: s=axes2ecc(5,3)")
    reg("majaxis", majaxis,
        "a = majaxis(semiminor,ecc)\n"
        "نیم‌محور بزرگ بیضی از نیم‌محور کوچک و خروج از "
        "مرکز؛ صورت برداری majaxis([semiminor ecc]) نیز "
        "هست.\n"
        "مثال: s=majaxis(3,0.8)")
    reg("minaxis", minaxis,
        "b = minaxis(semimajor,ecc)\n"
        "نیم‌محور کوچک بیضی از نیم‌محور بزرگ و خروج از "
        "مرکز؛ صورت برداری minaxis([semimajor ecc]) نیز "
        "هست.\n"
        "مثال: s=minaxis(5,0.8)")
    reg("ecc2flat", ecc2flat,
        "f = ecc2flat(ecc)\n"
        "تخت‌شدگی بیضی از خروج از مرکز.\n"
        "مثال: s=ecc2flat(0.8)")
    reg("flat2ecc", flat2ecc,
        "ecc = flat2ecc(f)\n"
        "خروج از مرکز بیضی از تخت‌شدگی.\n"
        "مثال: s=flat2ecc(0.4)")
    reg("ecc2n", ecc2n,
        "n = ecc2n(ecc)\n"
        "تخت‌شدگی سوم بیضی از خروج از مرکز.\n"
        "مثال: s=ecc2n(0.8)")
    reg("n2ecc", n2ecc,
        "ecc = n2ecc(n)\n"
        "خروج از مرکز بیضی از تخت‌شدگی سوم.\n"
        "مثال: s=n2ecc(0.25)")
    reg("distdim", distdim,
        "distOut = distdim(distIn,originalUnit,targetUnit)\n"
        "تبدیل فاصله میان واحد زاویه‌ای و طولی روی کرهٔ "
        "مرجع شعاع میانگین زمین؛ ft در این تابع فوت "
        "نقشه‌برداری آمریکاست و radius یا نام جرم نیز "
        "می‌پذیرد (نقص D7).\n"
        "مثال: s=distdim(100,'km','nm')")
    reg("unitsratio", unitsratio,
        "C = unitsratio(targetUnit,originalUnit)\n"
        "نسبت تبدیل واحد طول یا زاویه: مقدار در واحد مبدأ "
        "ضرب در C مقدار در واحد هدف است.\n"
        "مثال: s=unitsratio('meter','feet')")
    reg("validateLengthUnit", validate_length_unit,
        "standardName = validateLengthUnit(unit)\n"
        "وارسی و استانداردسازی نام واحد طول؛ بی‌حساسیت به "
        "حروف بزرگ و کوچک و فاصله و نقطه و آپاستروف.\n"
        "مثال: s=length(validateLengthUnit('feet'))")
    reg("meanm", meanm,
        "[latbar,lonbar] = meanm(lat,lon)\n"
        "میانگین جغرافیایی نقاط روی کرهٔ هم‌مساحت؛ با "
        "بیضوی مرجع و واحد زاویه نیز هست و خروجی تکی "
        "[latbar lonbar] است.\n"
        "مثال: [la,lo]=meanm([0 0],[0 10]); s=lo", (-1, 2))
    reg("stdm", stdm,
        "[latdev,londev] = stdm(lat,lon)\n"
        "انحراف معیار جغرافیایی نقاط با نرمال‌سازی n-1؛ "
        "londev از فاصلهٔ departure و با بیضوی مرجع "
        "خروجی فاصلهٔ خطی است.\n"
        "مثال: [la,lo]=stdm([48.87 51.52],[2.41 -0.13]); "
        "s=la", (-1, 2))
    reg("stdist", stdist,
        "dist = stdist(lat,lon)\n"
        "فاصلهٔ استاندارد نقاط: میانگین فاصله از نقطهٔ "
        "میانگین جغرافیایی؛ با بیضوی مرجع فاصلهٔ خطی "
        "است.\n"
        "مثال: s=stdist([48.87 51.52],[2.41 -0.13])")
    reg("newpole", newpole,
        "origin = newpole(polelat,polelon)\n"
        "بردار مبدأ [latitude longitude orientation] برای "
        "نشاندن نقطه بر قطب شمال دستگاه تازه؛ orientation "
        "همواره صفر است.\n"
        "مثال: o=newpole(60,180); s=o(1)")
    reg("rotatem", rotatem,
        "[lat1,lon1] = rotatem(lat,lon,origin,'forward',"
        "units)\n"
        "چرخش دادهٔ جغرافیایی به مبدأ و جهت تازه یا وارون "
        "آن؛ واحد پیش‌فرض 'radians' است.\n"
        "مثال: [la,lo]=rotatem(-23,-43,newpole(41,-74),"
        "'forward','degrees'); s=la", (-1, 2))
    reg("degrees2dm", degrees2dm,
        "dm = degrees2dm(degrees)\n"
        "درجهٔ دهدهی بردار ستونی به ماتریس دو ستونی [درجهٔ "
        "صحیح، دقیقه] با علامت روی نخستین عنصر ناصفر هر "
        "سطر.\n"
        "مثال: d=degrees2dm(-57.5); s=d(2)")
    reg("dm2degrees", dm2degrees,
        "degrees = dm2degrees(dm)\n"
        "ماتریس دو ستونی [درجه، دقیقه] به درجهٔ دهدهی "
        "بردار ستونی.\n"
        "مثال: s=dm2degrees([-57 30])")
    reg("degrees2dms", degrees2dms,
        "dms = degrees2dms(degrees)\n"
        "درجهٔ دهدهی بردار ستونی به ماتریس سه ستونی [درجه، "
        "دقیقهٔ صحیح، ثانیه] با علامت روی نخستین عنصر "
        "ناصفر هر سطر.\n"
        "مثال: d=degrees2dms(-57.5); s=d(2)")
    reg("dms2degrees", dms2degrees,
        "degrees = dms2degrees(dms)\n"
        "ماتریس سه ستونی [درجه، دقیقه، ثانیه] به درجهٔ "
        "دهدهی بردار ستونی.\n"
        "مثال: s=dms2degrees([30 50 44.78012])")
    return S
