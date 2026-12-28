"""گام ۴۷۸ — تبدیل‌های سه‌بعدی Mapping (ژئودزیک/ECEF/ENU/NED/AER) و utmzone.

شاهد fuzz_478.py است (سه بذر): فازینگ دیفرانسیلی در برابر
مرجع‌های مستقل در فازر (ECEF با چرخش نقطهٔ صفحهٔ نصف‌النهاری،
قاب‌های محلی با بردارهای پایهٔ شرق/شمال/بالا، وارون‌ها با
بازیابی ورودی شناخته‌شده، UTM با جدول نوارها) و مثال‌های
مستند MathWorks (پاریس، utmzone ‏19T و 47N و حدود 19F). پیش از
گام هر ۲۳ نام ساخته‌شده غایب بودند؛ ۸ نام بی‌سند رد شد
(geo2utm و utm2geo و latlon2utm و utm2latlon و geodetic2utm و
utm2geodetic و enu2ned و ned2enu) و همسایه‌های مستند
ecefOffset و lookAtSpheroid و utmgeoid و mfwdtran و minvtran و
projfwd و projinv و lla2ecef و ecef2lla برای گام بعد ماندند.
جزئیات در fuzz478-fa.md.
"""

import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    cat = "نقشه‌برداری و تبدیل مختصات سه‌بعدی"
    BANDS = "CDEFGHJKLMNPQRSTUVWX"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} ماتریس عددی حقیقی است")
            a = a.real
        try:
            a = np.asarray(a, dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def is_spheroid(v):
        if isinstance(v, StructArray):
            return True
        if text_of(v) is not None or isinstance(
                v, (CellArray, StringArray)):
            return False
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            return False
        return a.size == 2 and a.ravel()[0] > 0 \
            and 0 <= a.ravel()[1] < 1

    def spheroid(name, v):
        if isinstance(v, StructArray):
            if v.size != 1:
                err(name, "بیضوی مرجع اسکالر باشد")
            d = v.data[0][0]
            if "SemimajorAxis" not in d or "Eccentricity" not in d:
                err(name, "ساختار بیضوی SemimajorAxis و "
                          "Eccentricity می‌خواهد")
            a = float(np.asarray(d["SemimajorAxis"],
                                 dtype=float).ravel()[0])
            e = float(np.asarray(d["Eccentricity"],
                                 dtype=float).ravel()[0])
        else:
            a_arr = mat(name, v, "spheroid").ravel()
            if a_arr.size != 2:
                err(name, "spheroid ساختار بیضوی یا بردار "
                          "[semimajor eccentricity] است")
            a, e = float(a_arr[0]), float(a_arr[1])
        if a <= 0 or not (0 <= e < 1):
            err(name, "spheroid نیم‌محور مثبت و خروج‌ازمرکز در "
                      "[0,1) دارد")
        return a, e

    def angle_unit(name, args):
        """Pop trailing 'degrees'/'radians'; return (args, scale)
        where scale converts input angles to radians."""
        if args and text_of(args[-1]) is not None:
            t = text_of(args[-1]).strip().lower()
            if t in ("degrees", "radians"):
                return args[:-1], (math.pi / 180.0
                                   if t == "degrees" else 1.0)
            err(name, "angleUnit ‏'degrees' یا 'radians' است")
        return args, math.pi / 180.0

    def broadcast(name, vals, whats):
        arrs = [mat(name, v, w) for v, w in zip(vals, whats)]
        try:
            return np.broadcast_arrays(*arrs)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها سازگار نیست")

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def check_lat(name, lat_rad, what="lat"):
        if np.any(np.abs(lat_rad) > math.pi / 2 + 1e-12):
            err(name, f"{what} در [-90,90] درجه است")

    # ---------- core math (component trig) ----------
    def geod2ecef(a, e, lat, lon, h):
        e2 = e * e
        s = np.sin(lat)
        n = a / np.sqrt(1.0 - e2 * s * s)
        return ((n + h) * np.cos(lat) * np.cos(lon),
                (n + h) * np.cos(lat) * np.sin(lon),
                (n * (1.0 - e2) + h) * s)

    def ecef2geod(name, a, e, x, y, z):
        e2 = e * e
        b = a * math.sqrt(1.0 - e2)
        p = np.hypot(x, y)
        if np.any((p == 0) & (z == 0)):
            err(name, "نقطهٔ مبدأ ECEF عرض ژئودزیک ندارد")
        lon = np.arctan2(y, x)
        lat = np.arctan2(z, p * (1.0 - e2))
        with np.errstate(divide="ignore", invalid="ignore"):
            for _ in range(100):
                s = np.sin(lat)
                n = a / np.sqrt(1.0 - e2 * s * s)
                h = p / np.maximum(np.cos(lat), 1e-300) - n
                new = np.arctan2(z, p * (1.0 - e2 * n / (n + h)))
                new = np.where(p == 0, lat, new)
                if np.max(np.abs(new - lat)) < 1e-15:
                    lat = new
                    break
                lat = new
        s = np.sin(lat)
        n = a / np.sqrt(1.0 - e2 * s * s)
        # height stable at poles via the z arrangement
        h = np.where(np.abs(np.cos(lat)) > 1e-8,
                     p / np.maximum(np.cos(lat), 1e-300) - n,
                     np.abs(z) - b)
        lat = np.where(p == 0, np.sign(z) * math.pi / 2, lat)
        lon = np.where(p == 0, 0.0, lon)
        return lat, lon, h

    def enu_components(lat0, lon0):
        """Rows: east/north/up unit vectors in ECEF."""
        sp, cp = math.sin(lat0), math.cos(lat0)
        sl, cl = math.sin(lon0), math.cos(lon0)
        return np.array([[-sl, cl, 0.0],
                         [-sp * cl, -sp * sl, cp],
                         [cp * cl, cp * sl, sp]])

    def parse_origin(name, args, ncoord):
        """coords..., lat0, lon0, h0, spheroid [, angleUnit]"""
        args, scale = angle_unit(name, list(args))
        if len(args) != ncoord + 4:
            err(name, "شمار ورودی نادرست است")
        a, e = spheroid(name, args[-1])
        lat0 = scalar(name, args[ncoord], "lat0") * scale
        lon0 = scalar(name, args[ncoord + 1], "lon0") * scale
        h0 = scalar(name, args[ncoord + 2], "h0")
        check_lat(name, np.array(lat0), "lat0")
        return args[:ncoord], a, e, lat0, lon0, h0, scale

    def to_local(name, args, frame):
        """ECEF/geodetic/AER point -> ENU or NED."""
        coords, a, e, lat0, lon0, h0, scale = parse_origin(
            name, args, 3)
        kind = name.split("2")[0]
        if kind == "geodetic":
            lat, lon, h = broadcast(name, coords,
                                    ("lat", "lon", "h"))
            lat, lon = lat * scale, lon * scale
            check_lat(name, lat)
            x, y, z = geod2ecef(a, e, lat, lon, h)
        elif kind == "ecef":
            x, y, z = broadcast(name, coords, ("x", "y", "z"))
        else:  # aer: go through ENU components directly
            az, el, rg = broadcast(name, coords,
                                   ("az", "el", "slantRange"))
            az, el = az * scale, el * scale
            check_lat(name, el, "el")
            if np.any(rg < 0):
                err(name, "slantRange نامنفی است")
            east = rg * np.cos(el) * np.sin(az)
            north = rg * np.cos(el) * np.cos(az)
            up = rg * np.sin(el)
            if frame == "enu":
                return east, north, up
            return north, east, -up
        x0, y0, z0 = geod2ecef(a, e, lat0, lon0, h0)
        d = np.stack([x - x0, y - y0, z - z0])
        loc = np.tensordot(enu_components(lat0, lon0), d,
                           axes=(1, 0))
        east, north, up = loc[0], loc[1], loc[2]
        if frame == "enu":
            return east, north, up
        return north, east, -up

    def from_local(name, args, frame, target):
        coords, a, e, lat0, lon0, h0, scale = parse_origin(
            name, args, 3)
        c1, c2, c3 = broadcast(name, coords, ("c1", "c2", "c3"))
        if frame == "enu":
            east, north, up = c1, c2, c3
        else:
            north, east, up = c1, c2, -c3
        x0, y0, z0 = geod2ecef(a, e, lat0, lon0, h0)
        loc = np.stack([east, north, up])
        d = np.tensordot(enu_components(lat0, lon0).T, loc,
                         axes=(1, 0))
        x, y, z = x0 + d[0], y0 + d[1], z0 + d[2]
        if target == "ecef":
            return x, y, z
        lat, lon, h = ecef2geod(name, a, e, x, y, z)
        return lat / scale, lon / scale, h

    def local_to_aer(name, east, north, up, scale):
        rg = np.sqrt(east ** 2 + north ** 2 + up ** 2)
        az = np.arctan2(east, north) % (2 * math.pi)
        el = np.arcsin(np.where(rg > 0,
                                up / np.maximum(rg, 1e-300), 0.0))
        return az / scale, el / scale, rg

    # ---------- geodetic <-> ECEF ----------
    def b_geodetic2ecef(it, a):
        args, scale = angle_unit("geodetic2ecef", list(a))
        if len(args) != 4:
            err("geodetic2ecef", "شمار ورودی نادرست است")
        if is_spheroid(args[0]) and not is_spheroid(args[3]):
            aa, e = spheroid("geodetic2ecef", args[0])
            coords = args[1:]
        elif is_spheroid(args[3]):
            # legacy form: angles in radians
            aa, e = spheroid("geodetic2ecef", args[3])
            coords, scale = args[:3], 1.0
        else:
            err("geodetic2ecef", "spheroid ساختار بیضوی یا بردار "
                                 "[semimajor eccentricity] است")
        lat, lon, h = broadcast("geodetic2ecef", coords,
                                ("lat", "lon", "h"))
        lat, lon = lat * scale, lon * scale
        check_lat("geodetic2ecef", lat)
        return multi_out(it, list(geod2ecef(aa, e, lat, lon, h)))

    def b_ecef2geodetic(it, a):
        args, scale = angle_unit("ecef2geodetic", list(a))
        if len(args) != 4:
            err("ecef2geodetic", "شمار ورودی نادرست است")
        if is_spheroid(args[0]) and not is_spheroid(args[3]):
            aa, e = spheroid("ecef2geodetic", args[0])
            coords = args[1:]
        elif is_spheroid(args[3]):
            aa, e = spheroid("ecef2geodetic", args[3])
            coords, scale = args[:3], 1.0
        else:
            err("ecef2geodetic", "spheroid ساختار بیضوی یا بردار "
                                 "[semimajor eccentricity] است")
        x, y, z = broadcast("ecef2geodetic", coords,
                            ("x", "y", "z"))
        lat, lon, h = ecef2geod("ecef2geodetic", aa, e, x, y, z)
        return multi_out(it, [lat / scale, lon / scale, h])

    # ---------- local-frame coordinate transforms ----------
    def make_to_local(frame):
        def fn(it, a):
            return multi_out(it, list(to_local(
                it_name[0], a, frame)))
        return fn

    it_name = [""]

    def named(name, fn):
        def wrap(it, a):
            it_name[0] = name
            return fn(it, a)
        return wrap

    def to_aer(name, a):
        coords, aa, e, lat0, lon0, h0, scale = parse_origin(
            name, a, 3)
        kind = name.split("2")[0]
        if kind == "geodetic":
            lat, lon, h = broadcast(name, coords,
                                    ("lat", "lon", "h"))
            lat, lon = lat * scale, lon * scale
            check_lat(name, lat)
            x, y, z = geod2ecef(aa, e, lat, lon, h)
        else:
            x, y, z = broadcast(name, coords, ("x", "y", "z"))
        x0, y0, z0 = geod2ecef(aa, e, lat0, lon0, h0)
        d = np.stack([x - x0, y - y0, z - z0])
        loc = np.tensordot(enu_components(lat0, lon0), d,
                           axes=(1, 0))
        return multi_out(None, []) if False else loc, scale

    def b_to_aer(name):
        def fn(it, a):
            loc, scale = to_aer(name, a)
            return multi_out(it, list(local_to_aer(
                name, loc[0], loc[1], loc[2], scale)))
        return fn

    def b_aer_local(frame):
        name = "aer2" + frame

        def fn(it, a):
            args, scale = angle_unit(name, list(a))
            if len(args) != 3:
                err(name, "شمار ورودی نادرست است")
            az, el, rg = broadcast(name, args,
                                   ("az", "el", "slantRange"))
            az, el = az * scale, el * scale
            check_lat(name, el, "el")
            if np.any(rg < 0):
                err(name, "slantRange نامنفی است")
            east = rg * np.cos(el) * np.sin(az)
            north = rg * np.cos(el) * np.cos(az)
            up = rg * np.sin(el)
            if frame == "enu":
                return multi_out(it, [east, north, up])
            return multi_out(it, [north, east, -up])
        return fn

    def b_local_aer(frame):
        name = frame + "2aer"

        def fn(it, a):
            args, scale = angle_unit(name, list(a))
            if len(args) != 3:
                err(name, "شمار ورودی نادرست است")
            c1, c2, c3 = broadcast(name, args, ("c1", "c2", "c3"))
            if frame == "enu":
                east, north, up = c1, c2, c3
            else:
                north, east, up = c1, c2, -c3
            return multi_out(it, list(local_to_aer(
                name, east, north, up, scale)))
        return fn

    def b_from_local(frame, target):
        name = frame + "2" + target

        def fn(it, a):
            return multi_out(it, list(from_local(
                name, a, frame, target)))
        return fn

    def b_aer_global(target):
        name = "aer2" + target

        def fn(it, a):
            coords, aa, e, lat0, lon0, h0, scale = parse_origin(
                name, a, 3)
            az, el, rg = broadcast(name, coords,
                                   ("az", "el", "slantRange"))
            az, el = az * scale, el * scale
            check_lat(name, el, "el")
            if np.any(rg < 0):
                err(name, "slantRange نامنفی است")
            east = rg * np.cos(el) * np.sin(az)
            north = rg * np.cos(el) * np.cos(az)
            up = rg * np.sin(el)
            x0, y0, z0 = geod2ecef(aa, e, lat0, lon0, h0)
            loc = np.stack([east, north, up])
            d = np.tensordot(enu_components(lat0, lon0).T, loc,
                             axes=(1, 0))
            x, y, z = x0 + d[0], y0 + d[1], z0 + d[2]
            if target == "ecef":
                return multi_out(it, [x, y, z])
            lat, lon, h = ecef2geod(name, aa, e, x, y, z)
            return multi_out(it, [lat / scale, lon / scale, h])
        return fn

    # ---------- vector rotations ----------
    def b_vector(name, frame, forward):
        def fn(it, a):
            args, scale = angle_unit(name, list(a))
            if len(args) != 5:
                err(name, "شمار ورودی نادرست است")
            lat0 = scalar(name, args[3], "lat0") * scale
            lon0 = scalar(name, args[4], "lon0") * scale
            check_lat(name, np.array(lat0), "lat0")
            c1, c2, c3 = broadcast(name, args[:3],
                                   ("u", "v", "w"))
            rot = enu_components(lat0, lon0)
            if frame == "ned":
                rot = np.array([rot[1], rot[0], -rot[2]])
            if not forward:
                rot = rot.T
            loc = np.tensordot(rot, np.stack([c1, c2, c3]),
                               axes=(1, 0))
            return multi_out(it, [loc[0], loc[1], loc[2]])
        return fn

    # ---------- utmzone ----------
    def b_utmzone(it, a):
        if len(a) == 1:
            v = a[0]
            t = text_of(v)
            if t is not None:
                m = re.fullmatch(r"\s*(\d{1,2})\s*([A-Za-z]?)\s*",
                                 t)
                if not m:
                    err("utmzone", "queryZone صورت '19T' دارد")
                zone, band = int(m.group(1)), m.group(2).upper()
            else:
                zone = scalar("utmzone", v, "queryZone")
                if zone != int(zone):
                    err("utmzone", "queryZone عدد صحیح است")
                zone, band = int(zone), ""
            if not (1 <= zone <= 60):
                err("utmzone", "شمارهٔ زون در 1..60 است")
            if band and band not in BANDS:
                err("utmzone", "حرف نوار C تا X بی I و O است")
            lonlim = np.array([[-180 + 6 * (zone - 1),
                                -174 + 6 * (zone - 1)]], dtype=float)
            if band:
                i = BANDS.index(band)
                latlim = np.array([[-80 + 8 * i,
                                    84 if band == "X"
                                    else -72 + 8 * i]], dtype=float)
            else:
                latlim = np.array([[-80, 84]], dtype=float)
            return multi_out(it, [latlim, lonlim])
        if len(a) != 2:
            err("utmzone", "شمار ورودی نادرست است")
        lat, lon = broadcast("utmzone", a, ("lat", "lon"))
        if np.any(lat < -80) or np.any(lat > 84):
            err("utmzone", "lat در [-80,84] است")
        if np.any(lon < -180) or np.any(lon > 180):
            err("utmzone", "lon در [-180,180] است")
        mlat, mlon = float(np.mean(lat)), float(np.mean(lon))
        zone = min(int(math.floor((mlon + 180.0) / 6.0)) + 1, 60)
        band = BANDS[min(int((mlat + 80.0) // 8), len(BANDS) - 1)]
        return f"{zone}{band}"

    S = {}

    def add(nm, fn, help_text, arity=(-1, 3)):
        S[nm] = (fn, help_text, arity, cat)

    add("geodetic2ecef", b_geodetic2ecef,
        "[x,y,z] = geodetic2ecef(spheroid,lat,lon,h) یا با "
        "angleUnit ‏'degrees' (پیش‌فرض) یا 'radians'؛ صورت "
        "قدیمی geodetic2ecef(lat,lon,h,spheroid) رادیانی است و "
        "spheroid بردار [semimajor eccentricity] هم می‌پذیرد.\n"
        "مثال: s=wgs84Ellipsoid('kilometer');"
        "[x,y,z]=geodetic2ecef(s,48.8562,2.3508,0.0674)")
    add("ecef2geodetic", b_ecef2geodetic,
        "[lat,lon,h] = ecef2geodetic(spheroid,x,y,z) یا با "
        "angleUnit؛ صورت قدیمی ecef2geodetic(x,y,z,spheroid) "
        "رادیانی است.\n"
        "مثال: s=wgs84Ellipsoid('kilometer');"
        "[la,lo,h]=ecef2geodetic(s,4201,172.46,4780.1)")
    for nm, frame in (("geodetic2enu", "enu"),
                      ("ecef2enu", "enu"),
                      ("geodetic2ned", "ned"),
                      ("ecef2ned", "ned")):
        src = nm.split("2")[0]
        coords = "lat,lon,h" if src == "geodetic" else "x,y,z"
        add(nm, named(nm, make_to_local(frame)),
            f"[c1,c2,c3] = {nm}({coords},lat0,lon0,h0,spheroid)"
            f"\nتبدیل به قاب محلی {frame.upper()} حول مبدأ "
            "(lat0,lon0,h0)؛ angleUnit اختیاری پس از spheroid.\n"
            "مثال: s=wgs84Ellipsoid();"
            + (f"[e,n,u]={nm}(48.9,2.4,100,48.8562,2.3508,67,s)"
               if src == "geodetic" else
               f"[e,n,u]={nm}(4201000,172460,4780100,48.8562,2.3508,67,s)"))
    for nm, frame, target in (("enu2geodetic", "enu", "geodetic"),
                              ("ned2geodetic", "ned", "geodetic"),
                              ("enu2ecef", "enu", "ecef"),
                              ("ned2ecef", "ned", "ecef")):
        add(nm, b_from_local(frame, target),
            f"[c1,c2,c3] = {nm}(c1,c2,c3,lat0,lon0,h0,spheroid)"
            f"\nتبدیل از قاب محلی {frame.upper()} حول مبدأ "
            "(lat0,lon0,h0)؛ angleUnit اختیاری پس از spheroid.\n"
            "مثال: s=wgs84Ellipsoid();"
            f"[a,b,c]={nm}(100,200,10,48.8562,2.3508,67,s)")
    for nm in ("geodetic2aer", "ecef2aer"):
        src = nm.split("2")[0]
        coords = "lat,lon,h" if src == "geodetic" else "x,y,z"
        add(nm, b_to_aer(nm),
            f"[az,el,slantRange] = {nm}({coords},lat0,lon0,h0,"
            "spheroid)\nآزیموت ساعتگرد از شمال در [0,360) و "
            "ارتفاع از افق؛ angleUnit اختیاری.\n"
            "مثال: s=wgs84Ellipsoid();"
            + (f"[az,el,r]={nm}(48.9,2.4,100,48.8562,2.3508,67,s)"
               if src == "geodetic" else
               f"[az,el,r]={nm}(4201000,172460,4780100,48.8562,2.3508,67,s)"))
    for nm, target in (("aer2geodetic", "geodetic"),
                       ("aer2ecef", "ecef")):
        add(nm, b_aer_global(target),
            f"[c1,c2,c3] = {nm}(az,el,slantRange,lat0,lon0,h0,"
            "spheroid)\nاز مختصات کروی محلی حول مبدأ؛ "
            "angleUnit اختیاری پس از spheroid.\n"
            "مثال: s=wgs84Ellipsoid();"
            f"[a,b,c]={nm}(45,10,1000,48.8562,2.3508,67,s)")
    for frame in ("enu", "ned"):
        add("aer2" + frame, b_aer_local(frame),
            f"[c1,c2,c3] = aer2{frame}(az,el,slantRange)\n"
            f"از کروی محلی به {frame.upper()}؛ angleUnit "
            "اختیاری.\n"
            f"مثال: [a,b,c]=aer2{frame}(45,10,1000)")
        add(frame + "2aer", b_local_aer(frame),
            f"[az,el,slantRange] = {frame}2aer(c1,c2,c3)\n"
            f"از {frame.upper()} به کروی محلی؛ آزیموت در "
            "[0,360)؛ angleUnit اختیاری.\n"
            f"مثال: [az,el,r]={frame}2aer(100,200,10)")
    for nm, frame, fwd in (("ecef2enuv", "enu", True),
                           ("enu2ecefv", "enu", False),
                           ("ecef2nedv", "ned", True),
                           ("ned2ecefv", "ned", False)):
        add(nm, b_vector(nm, frame, fwd),
            f"[u2,v2,w2] = {nm}(u,v,w,lat0,lon0)\nچرخش بردار "
            f"میان ECEF و {frame.upper()} در (lat0,lon0)؛ "
            "angleUnit اختیاری.\n"
            f"مثال: [u,v,w]={nm}(1,2,3,48.8562,2.3508)")
    add("utmzone", b_utmzone,
        "zone = utmzone(lat,lon) یا [latlim,lonlim] = "
        "utmzone(queryZone)\nزون UTM نقطه (چند نقطه: میانگین "
        "جغرافیایی) به صورت '19T'؛ یا حدود زون پرسیده‌شده.\n"
        "مثال: z = utmzone(42.3013,-71.3782)", (-1, 2))
    return S
