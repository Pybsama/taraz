"""گام ۴۸۱ (Lane 1) — بستن/داوری نقص‌های D1 تا D9 در fuzz478-fa.md.

سند هر حکم صفحه‌های رسمی MathWorks خوانده‌شده در ۲۰۲۶-۱۲-۲۶
است: ردهٔ 3-D Coordinate and Vector Transformations و
ecefOffset و lookAtSpheroid و geodetic2enu و aer2enu و
ecef2geodetic و utmzone و Create UTM Maps و utmgeoid و
projfwd و defaultm و lla2ecef و ecef2lla. ثبت خودکار
ext_compat است؛ این ماژول پس از ext_fuzz478 بار می‌شود،
۱۷ نام آن را بازنویسی و ۹ نام تازه می‌افزاید و mr.py دست
نخورد.

حکم‌ها: D1 هر ۹ همسایه ساخته شد (ecefOffset و lookAtSpheroid
و lla2ecef و ecef2lla هستهٔ مستند کامل؛ utmgeoid فقط مثال
مستند 47N و بقیه خطای صریح جدول غایب؛ mfwdtran و minvtran و
projfwd و projinv با mstruct ساختاری برای utm و tranmerc و
mercator و بقیهٔ پروجکشن‌ها خطای صریح). D2 استثناهای نروژ و
سوالبارد اعمال شد (سند utmzone پرسش زون‌های غیراستاندارد
30V تا 37X را ممکن می‌داند و Create UTM Maps پهنای نابرابر
آن‌ها را می‌گوید؛ حدود از تعریف استاندارد UTM است). D3
میانگین جغرافیایی کروی (میانگین بردار واحد) جای میانگین
حسابی را گرفت. D4 حدود زون بی‌حرف [-80,84] ماند (شمارهٔ زون
هر دو نیم‌کره را می‌پوشاند) و ورودی عددی بی‌سند خطا شد؛
پین [0,84] خلاف سند است. D5 spheroid واجب ماند (نحو مستند
آن را دارد و صفحهٔ elevation صریح می‌گوید geodetic2aer
spheroid می‌خواهد؛ پیش‌فرض WGS84 مال Octave است). D6 طول
قطب 0 ماند (خروجی lon در [-180,180] و جدول محور z طول 0
می‌دهد؛ NaN بی‌سند است). D7 فقط 'degrees' و 'radians'
ماند. D8 برد منفی خطا ماند (slantRange در سند «فاصله»
است و صورت علامت‌دار مستند نیست). D9 مبدأ برداری و
چرخش بردار با lat0 و lon0 آرایه‌ای ساخته شد (سند هر ورودی
مختصات را هم‌اندازه یا اسکالر می‌گوید و مبدأ را سری نقطه
می‌داند).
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
    WGS84_A = 6378137.0
    WGS84_F = 1.0 / 298.257223563
    WGS84_E = math.sqrt(WGS84_F * (2.0 - WGS84_F))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی", finite=True):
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
        if a.ndim != 2 or (finite and not np.all(np.isfinite(a))):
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
            return list(np.broadcast_arrays(*arrs))
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها سازگار نیست")

    def check_lat(name, lat_rad, what="lat"):
        if np.any(np.abs(lat_rad) > math.pi / 2 + 1e-12):
            err(name, f"{what} در [-90,90] درجه است")

    # ---------- core math ----------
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
        h = np.where(np.abs(np.cos(lat)) > 1e-8,
                     p / np.maximum(np.cos(lat), 1e-300) - n,
                     np.abs(z) - b)
        lat = np.where(p == 0, np.sign(z) * math.pi / 2, lat)
        lon = np.where(p == 0, 0.0, lon)
        return lat, lon, h

    def enu_basis(lat0, lon0):
        """East/north/up unit vectors (arrays) in ECEF."""
        sp, cp = np.sin(lat0), np.cos(lat0)
        sl, cl = np.sin(lon0), np.cos(lon0)
        east = (-sl, cl, np.zeros_like(sl))
        north = (-sp * cl, -sp * sl, cp)
        up = (cp * cl, cp * sl, sp)
        return east, north, up

    def dot3(u, v):
        return u[0] * v[0] + u[1] * v[1] + u[2] * v[2]

    def parse_origin(name, args):
        """coords(3), lat0, lon0, h0, spheroid [, angleUnit];
        every coordinate input scalar or matching size (D9)."""
        args, scale = angle_unit(name, list(args))
        if len(args) != 7:
            err(name, "شمار ورودی نادرست است؛ spheroid واجب است")
        a, e = spheroid(name, args[6])
        vals = broadcast(name, args[:6],
                         ("c1", "c2", "c3", "lat0", "lon0", "h0"))
        lat0 = vals[3] * scale
        lon0 = vals[4] * scale
        check_lat(name, lat0, "lat0")
        return vals[:3], a, e, lat0, lon0, vals[5], scale

    def aer_to_enu(name, az, el, rg):
        check_lat(name, el, "el")
        if np.any(rg < 0):
            err(name, "slantRange فاصلهٔ نامنفی است")
        return (rg * np.cos(el) * np.sin(az),
                rg * np.cos(el) * np.cos(az),
                rg * np.sin(el))

    def point_ecef(name, coords, a, e, scale):
        kind = name.split("2")[0]
        if kind == "geodetic":
            lat, lon, h = coords
            lat, lon = lat * scale, lon * scale
            check_lat(name, lat)
            return geod2ecef(a, e, lat, lon, h)
        return tuple(coords)

    def to_local(name, args, frame):
        coords, a, e, lat0, lon0, h0, scale = parse_origin(
            name, args)
        if name.split("2")[0] == "aer":
            az, el, rg = coords
            east, north, up = aer_to_enu(
                name, az * scale, el * scale, rg)
        else:
            x, y, z = point_ecef(name, coords, a, e, scale)
            x0, y0, z0 = geod2ecef(a, e, lat0, lon0, h0)
            d = (x - x0, y - y0, z - z0)
            eb, nb, ub = enu_basis(lat0, lon0)
            east, north, up = dot3(eb, d), dot3(nb, d), dot3(ub, d)
        if frame == "enu":
            return east, north, up
        return north, east, -up

    def local_ecef(name, east, north, up, a, e, lat0, lon0, h0):
        x0, y0, z0 = geod2ecef(a, e, lat0, lon0, h0)
        eb, nb, ub = enu_basis(lat0, lon0)
        return tuple(o + east * eb[i] + north * nb[i]
                     + up * ub[i]
                     for i, o in enumerate((x0, y0, z0)))

    def from_local(name, args, frame, target):
        coords, a, e, lat0, lon0, h0, scale = parse_origin(
            name, args)
        c1, c2, c3 = coords
        if frame == "enu":
            east, north, up = c1, c2, c3
        else:
            north, east, up = c1, c2, -c3
        x, y, z = local_ecef(name, east, north, up,
                             a, e, lat0, lon0, h0)
        if target == "ecef":
            return x, y, z
        lat, lon, h = ecef2geod(name, a, e, x, y, z)
        return lat / scale, lon / scale, h

    def local_to_aer(east, north, up, scale):
        rg = np.sqrt(east ** 2 + north ** 2 + up ** 2)
        az = np.arctan2(east, north) % (2 * math.pi)
        el = np.arcsin(np.where(rg > 0,
                                up / np.maximum(rg, 1e-300), 0.0))
        return az / scale, el / scale, rg

    def to_aer(name, args):
        coords, a, e, lat0, lon0, h0, scale = parse_origin(
            name, args)
        x, y, z = point_ecef(name, coords, a, e, scale)
        x0, y0, z0 = geod2ecef(a, e, lat0, lon0, h0)
        d = (x - x0, y - y0, z - z0)
        eb, nb, ub = enu_basis(lat0, lon0)
        return local_to_aer(dot3(eb, d), dot3(nb, d),
                            dot3(ub, d), scale)

    def aer_global(name, args, target):
        coords, a, e, lat0, lon0, h0, scale = parse_origin(
            name, args)
        az, el, rg = coords
        east, north, up = aer_to_enu(
            name, az * scale, el * scale, rg)
        x, y, z = local_ecef(name, east, north, up,
                             a, e, lat0, lon0, h0)
        if target == "ecef":
            return x, y, z
        lat, lon, h = ecef2geod(name, a, e, x, y, z)
        return lat / scale, lon / scale, h

    def vector_rot(name, args, frame, forward):
        args, scale = angle_unit(name, list(args))
        if len(args) != 5:
            err(name, "شمار ورودی نادرست است")
        c1, c2, c3, lat0, lon0 = broadcast(
            name, args, ("u", "v", "w", "lat0", "lon0"))
        lat0, lon0 = lat0 * scale, lon0 * scale
        check_lat(name, lat0, "lat0")
        eb, nb, ub = enu_basis(lat0, lon0)
        rows = (eb, nb, ub) if frame == "enu" else \
            (nb, eb, tuple(-t for t in ub))
        if forward:
            v = (c1, c2, c3)
            return tuple(dot3(r, v) for r in rows)
        return tuple(c1 * rows[0][i] + c2 * rows[1][i]
                     + c3 * rows[2][i] for i in range(3))

    # ---------- utmzone (D2 exceptions, D3 spherical mean) ----
    NONSTD = {(31, "V"): (0.0, 3.0), (32, "V"): (3.0, 12.0),
              (31, "X"): (0.0, 9.0), (33, "X"): (9.0, 21.0),
              (35, "X"): (21.0, 33.0), (37, "X"): (33.0, 42.0)}
    ABSENT = {(32, "X"), (34, "X"), (36, "X")}

    def zone_of(lat, lon):
        band = BANDS[min(int((lat + 80.0) // 8), len(BANDS) - 1)]
        if band == "V" and 3.0 <= lon < 12.0:
            return 32, band
        if band == "X" and 0.0 <= lon < 42.0:
            for lo, z in ((33.0, 37), (21.0, 35),
                          (9.0, 33), (0.0, 31)):
                if lon >= lo:
                    return z, band
        zone = min(int(math.floor((lon + 180.0) / 6.0)) + 1, 60)
        return zone, band

    def b_utmzone(it, a):
        if len(a) == 1:
            t = text_of(a[0])
            if t is None:
                err("utmzone", "queryZone رشتهٔ '19' یا '19T' است")
            m = re.fullmatch(r"\s*(\d{1,2})\s*([A-Za-z]?)\s*", t)
            if not m:
                err("utmzone", "queryZone صورت '19T' دارد")
            zone, band = int(m.group(1)), m.group(2).upper()
            if not (1 <= zone <= 60):
                err("utmzone", "شمارهٔ زون در 1..60 است")
            if band and band not in BANDS:
                err("utmzone", "حرف نوار C تا X بی I و O است")
            if (zone, band) in ABSENT:
                err("utmzone", f"زون {zone}{band} در UTM نیست")
            if (zone, band) in NONSTD:
                lonlim = np.array([NONSTD[(zone, band)]],
                                  dtype=float)
            else:
                lonlim = np.array(
                    [[-180 + 6 * (zone - 1),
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
        if lat.shape != lon.shape:
            err("utmzone", "اندازهٔ lat و lon برابر باشد")
        if np.any(lat < -80) or np.any(lat > 84):
            err("utmzone", "lat در [-80,84] است")
        if np.any(lon < -180) or np.any(lon > 180):
            err("utmzone", "lon در [-180,180] است")
        if lat.size == 1:
            mlat, mlon = float(lat.ravel()[0]), float(lon.ravel()[0])
        else:
            # geographic (spherical) mean, not arithmetic (D3)
            la, lo = np.radians(lat), np.radians(lon)
            vx = float(np.mean(np.cos(la) * np.cos(lo)))
            vy = float(np.mean(np.cos(la) * np.sin(lo)))
            vz = float(np.mean(np.sin(la)))
            if math.hypot(vx, vy) < 1e-15 and abs(vz) < 1e-15:
                err("utmzone", "میانگین جغرافیایی نقطه‌های "
                               "پادپودی تعریف ندارد")
            mlat = math.degrees(math.atan2(
                vz, math.hypot(vx, vy)))
            mlon = math.degrees(math.atan2(vy, vx))
            if mlon == -180.0:
                mlon = 180.0
        zone, band = zone_of(mlat, mlon)
        return f"{zone}{band}"

    # ---------- D1 neighbours ----------
    def b_ecef_offset(it, a):
        args, scale = angle_unit("ecefOffset", list(a))
        if len(args) != 7:
            err("ecefOffset", "شمار ورودی نادرست است")
        aa, e = spheroid("ecefOffset", args[0])
        lat1, lon1, h1, lat2, lon2, h2 = broadcast(
            "ecefOffset", args[1:],
            ("lat1", "lon1", "h1", "lat2", "lon2", "h2"))
        check_lat("ecefOffset", lat1 * scale, "lat1")
        check_lat("ecefOffset", lat2 * scale, "lat2")
        p1 = geod2ecef(aa, e, lat1 * scale, lon1 * scale, h1)
        p2 = geod2ecef(aa, e, lat2 * scale, lon2 * scale, h2)
        return multi_out(it, [p2[i] - p1[i] for i in range(3)])

    def b_look_at(it, a):
        if len(a) != 6:
            err("lookAtSpheroid", "شمار ورودی نادرست است")
        aa, e = spheroid("lookAtSpheroid", a[5])
        lat0, lon0, h0, az, tilt = broadcast(
            "lookAtSpheroid", a[:5],
            ("lat0", "lon0", "h0", "az", "tilt"))
        check_lat("lookAtSpheroid", np.radians(lat0), "lat0")
        if np.any(tilt < 0) or np.any(tilt > 180):
            err("lookAtSpheroid", "tilt در [0,180] درجه است")
        la, lo = np.radians(lat0), np.radians(lon0)
        origin = geod2ecef(aa, e, la, lo, h0)
        azr, tir = np.radians(az), np.radians(tilt)
        east = np.sin(tir) * np.sin(azr)
        north = np.sin(tir) * np.cos(azr)
        up = -np.cos(tir)
        eb, nb, ub = enu_basis(la, lo)
        d = tuple(east * eb[i] + north * nb[i] + up * ub[i]
                  for i in range(3))
        b = aa * math.sqrt(1.0 - e * e)
        inv = (1.0 / aa ** 2, 1.0 / aa ** 2, 1.0 / b ** 2)
        qa = sum(d[i] ** 2 * inv[i] for i in range(3))
        qb = 2.0 * sum(origin[i] * d[i] * inv[i] for i in range(3))
        qc = sum(origin[i] ** 2 * inv[i] for i in range(3)) - 1.0
        disc = qb ** 2 - 4.0 * qa * qc
        with np.errstate(invalid="ignore"):
            root = np.sqrt(np.maximum(disc, 0.0))
            t1 = (-qb - root) / (2.0 * qa)
            t2 = (-qb + root) / (2.0 * qa)
        t = np.where(t1 >= -1e-9 * np.maximum(1.0, np.abs(t2)),
                     np.maximum(t1, 0.0),
                     np.where(t2 > 0, t2, np.nan))
        t = np.where(disc < 0, np.nan, t)
        hit = tuple(origin[i] + t * d[i] for i in range(3))
        finite = np.isfinite(t)
        lat = np.full_like(t, np.nan)
        lon = np.full_like(t, np.nan)
        if np.any(finite):
            la2, lo2, _ = ecef2geod(
                "lookAtSpheroid", aa, e,
                np.where(finite, hit[0], aa),
                np.where(finite, hit[1], 0.0),
                np.where(finite, hit[2], 0.0))
            lat = np.where(finite, np.degrees(la2), np.nan)
            lon = np.where(finite, np.degrees(lo2), np.nan)
        return multi_out(it, [lat, lon, t])

    def lla_args(name, a):
        if len(a) == 1:
            return WGS84_A, WGS84_E
        if len(a) == 2:
            t = text_of(a[1])
            if t is None or t.strip().lower() != "wgs84":
                err(name, "model فقط 'WGS84' مستند است")
            return WGS84_A, WGS84_E
        if len(a) == 3:
            f = mat(name, a[1], "f")
            re_ = mat(name, a[2], "Re")
            if f.size != 1 or re_.size != 1:
                err(name, "f و Re اسکالرند")
            f, re_ = float(f.ravel()[0]), float(re_.ravel()[0])
            if re_ <= 0 or not (0 <= f < 1):
                err(name, "Re مثبت و f در [0,1) است")
            return re_, math.sqrt(f * (2.0 - f))
        err(name, "شمار ورودی نادرست است")

    def b_lla2ecef(it, a):
        if not a:
            err("lla2ecef", "شمار ورودی نادرست است")
        aa, e = lla_args("lla2ecef", a)
        m = mat("lla2ecef", a[0], "lla")
        if m.shape[1] != 3:
            err("lla2ecef", "lla آرایهٔ m×3 است")
        x, y, z = geod2ecef(aa, e, np.radians(m[:, 0]),
                            np.radians(m[:, 1]), m[:, 2])
        return np.column_stack([x, y, z])

    def b_ecef2lla(it, a):
        if not a:
            err("ecef2lla", "شمار ورودی نادرست است")
        aa, e = lla_args("ecef2lla", a)
        m = mat("ecef2lla", a[0], "ecef")
        if m.shape[1] != 3:
            err("ecef2lla", "ecef آرایهٔ m×3 است")
        lat, lon, h = ecef2geod("ecef2lla", aa, e,
                                m[:, 0], m[:, 1], m[:, 2])
        return np.column_stack([np.degrees(lat),
                                np.degrees(lon), h])

    def b_utmgeoid(it, a):
        if len(a) != 1:
            err("utmgeoid", "صورت بی‌ورودی رابط گرافیکی است و "
                            "در تراز نیست؛ zone بده")
        t = text_of(a[0])
        if t is None or t.strip().upper() != "47N":
            err("utmgeoid", "جدول بیضوی زون‌ها در تراز حاضر "
                            "نیست؛ فقط مثال مستند '47N' ساخته "
                            "شده و عدد ساخته نمی‌شود")
        ellipsoid = np.array([[6377.3, 0.081473],
                              [6377.4, 0.081697]])
        # char matrix is unsupported in Taraz; string column
        names = StringArray([["everest"], ["bessel"]])
        return multi_out(it, [ellipsoid, names])

    # ---- projections via mstruct (utm / tranmerc / mercator) --
    def field(d, key):
        return d.get(key)

    def field_text(d, key, default=""):
        v = field(d, key)
        if v is None:
            return default
        t = text_of(v)
        return t.strip().lower() if t is not None else default

    def field_num(name, d, key):
        v = field(d, key)
        if v is None:
            return None
        m = mat(name, v, key)
        if m.size == 0:
            return None
        return m

    def parse_mstruct(name, v):
        if not isinstance(v, StructArray) or v.size != 1:
            err(name, "proj ساختار mstruct اسکالر است؛ "
                      "projcrs و GeoTIFF در تراز نیستند")
        d = v.data[0][0]
        proj = field_text(d, "mapprojection")
        if proj not in ("utm", "tranmerc", "mercator"):
            err(name, f"پروجکشن '{proj}' در تراز ساخته نشده "
                      "است؛ utm و tranmerc و mercator هست و "
                      "عدد ساخته نمی‌شود")
        geoid = field(d, "geoid")
        if geoid is None or (not isinstance(geoid, StructArray)
                             and mat(name, geoid, "geoid").size == 0):
            aa, e = 1.0, 0.0
        else:
            aa, e = spheroid(name, geoid)
        origin = field_num(name, d, "origin")
        lat0 = lon0 = 0.0
        if origin is not None:
            o = origin.ravel()
            if o.size >= 1:
                lat0 = float(o[0])
            if o.size >= 2:
                lon0 = float(o[1])
        zone = field(d, "zone")
        south = False
        if proj == "utm":
            zt = text_of(zone) if zone is not None else None
            if zt is not None and zt.strip():
                m = re.fullmatch(r"\s*(\d{1,2})\s*([A-Za-z]?)\s*",
                                 zt)
                if not m:
                    err(name, "zone صورت '19T' دارد")
                znum, band = int(m.group(1)), m.group(2).upper()
                south = bool(band) and band in BANDS[:10]
            else:
                zm = field_num(name, d, "zone")
                if zm is None or zm.size != 1:
                    err(name, "پروجکشن utm فیلد zone می‌خواهد")
                znum = int(zm.ravel()[0])
            if not (1 <= znum <= 60):
                err(name, "شمارهٔ زون در 1..60 است")
            lon0 = 6.0 * znum - 183.0
            lat0 = 0.0
        fe_m = field_num(name, d, "falseeasting")
        fn_m = field_num(name, d, "falsenorthing")
        sf_m = field_num(name, d, "scalefactor")
        scale = aa / WGS84_A
        fe = float(fe_m.ravel()[0]) if fe_m is not None else \
            (500000.0 * scale if proj == "utm" else 0.0)
        fn = float(fn_m.ravel()[0]) if fn_m is not None else \
            (10000000.0 * scale if proj == "utm" and south
             else 0.0)
        k0 = float(sf_m.ravel()[0]) if sf_m is not None else \
            (0.9996 if proj == "utm" else 1.0)
        units = field_text(d, "angleunits", "degrees")
        if units not in ("degrees", "radians"):
            err(name, "angleunits ‏'degrees' یا 'radians' است")
        return proj, aa, e, lat0, lon0, fe, fn, k0, units

    def tm_fwd(aa, e, lat, lon, lat0, lon0, fe, fn, k0):
        e2 = e * e
        ep2 = e2 / (1.0 - e2)

        def merid(phi):
            return aa * ((1 - e2 / 4 - 3 * e2 ** 2 / 64
                          - 5 * e2 ** 3 / 256) * phi
                         - (3 * e2 / 8 + 3 * e2 ** 2 / 32
                            + 45 * e2 ** 3 / 1024)
                         * np.sin(2 * phi)
                         + (15 * e2 ** 2 / 256
                            + 45 * e2 ** 3 / 1024)
                         * np.sin(4 * phi)
                         - (35 * e2 ** 3 / 3072)
                         * np.sin(6 * phi))

        s, c, t = np.sin(lat), np.cos(lat), np.tan(lat)
        n = aa / np.sqrt(1 - e2 * s * s)
        rho = aa * (1 - e2) / (1 - e2 * s * s) ** 1.5
        eta2 = ep2 * c * c
        dl = (lon - lon0 + math.pi) % (2 * math.pi) - math.pi
        x = fe + k0 * n * c * (
            dl + dl ** 3 / 6 * c ** 2
            * (1 - t ** 2 + eta2)
            + dl ** 5 / 120 * c ** 4
            * (5 - 18 * t ** 2 + t ** 4 + 72 * eta2
               - 58 * ep2))
        y = fn + k0 * (merid(lat) - merid(np.array(lat0))
                       + n * t * (dl ** 2 / 2 * c ** 2
                                  + dl ** 4 / 24 * c ** 4
                                  * (5 - t ** 2 + 9 * eta2
                                     + 4 * eta2 ** 2)
                                  + dl ** 6 / 720 * c ** 6
                                  * (61 - 58 * t ** 2
                                     + t ** 4 + 270 * eta2
                                     - 445 * ep2)))
        _ = rho
        return x, y

    def tm_inv(aa, e, x, y, lat0, lon0, fe, fn, k0):
        e2 = e * e
        ep2 = e2 / (1.0 - e2)
        m0 = tm_fwd(aa, e, np.array([[lat0]]), np.array([[lon0]]),
                    lat0, lon0, 0.0, 0.0, 1.0)[1]
        m = m0 + (y - fn) / k0
        mu = m / (aa * (1 - e2 / 4 - 3 * e2 ** 2 / 64
                        - 5 * e2 ** 3 / 256))
        e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
        fp = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32)
              * np.sin(2 * mu)
              + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32)
              * np.sin(4 * mu)
              + (151 * e1 ** 3 / 96) * np.sin(6 * mu)
              + (1097 * e1 ** 4 / 512) * np.sin(8 * mu))
        s, c, t = np.sin(fp), np.cos(fp), np.tan(fp)
        n1 = aa / np.sqrt(1 - e2 * s * s)
        rho1 = aa * (1 - e2) / (1 - e2 * s * s) ** 1.5
        eta2 = ep2 * c * c
        dd = (x - fe) / (n1 * k0)
        lat = fp - (n1 * t / rho1) * (
            dd ** 2 / 2
            - dd ** 4 / 24 * (5 + 3 * t ** 2 + eta2
                              - 9 * eta2 * t ** 2
                              - 4 * eta2 ** 2)
            + dd ** 6 / 720 * (61 + 90 * t ** 2
                               + 298 * eta2 + 45 * t ** 4
                               - 252 * ep2 - 3 * eta2 ** 2))
        lon = lon0 + (dd - dd ** 3 / 6
                      * (1 + 2 * t ** 2 + eta2)
                      + dd ** 5 / 120
                      * (5 - 2 * eta2 + 28 * t ** 2
                         - 8 * eta2 ** 2 + 8 * ep2
                         + 24 * t ** 4)) / c
        return lat, lon

    def proj_fwd(name, args, degrees_only):
        if len(args) not in (3, 4):
            err(name, "شمار ورودی نادرست است")
        proj, aa, e, lat0, lon0, fe, fn, k0, units = \
            parse_mstruct(name, args[0])
        lat, lon = broadcast(name, args[1:3], ("lat", "lon"))
        if lat.shape != lon.shape:
            err(name, "اندازهٔ lat و lon برابر باشد")
        sc = math.pi / 180.0 if (degrees_only
                                 or units == "degrees") else 1.0
        latr, lonr = lat * sc, lon * sc
        check_lat(name, latr)
        if proj == "mercator":
            if np.any(np.abs(latr) >= math.pi / 2 - 1e-12):
                err(name, "mercator در قطب تعریف ندارد")
            dl = (lonr - math.radians(lon0) + math.pi) \
                % (2 * math.pi) - math.pi
            x = fe + aa * k0 * dl
            y = fn + aa * k0 * np.log(
                np.tan(math.pi / 4 + latr / 2)
                * ((1 - e * np.sin(latr))
                   / (1 + e * np.sin(latr))) ** (e / 2))
        else:
            x, y = tm_fwd(aa, e, latr, lonr, math.radians(lat0),
                          math.radians(lon0), fe, fn, k0)
        out = [x, y]
        if len(args) == 4:
            out.append(mat(name, args[3], "alt"))
        return out

    def proj_inv(name, args, degrees_only):
        if len(args) not in (3, 4):
            err(name, "شمار ورودی نادرست است")
        proj, aa, e, lat0, lon0, fe, fn, k0, units = \
            parse_mstruct(name, args[0])
        x, y = broadcast(name, args[1:3], ("x", "y"))
        if x.shape != y.shape:
            err(name, "اندازهٔ x و y برابر باشد")
        if proj == "mercator":
            lonr = math.radians(lon0) + (x - fe) / (aa * k0)
            ts = np.exp(-(y - fn) / (aa * k0))
            latr = math.pi / 2 - 2 * np.arctan(ts)
            for _ in range(50):
                s = np.sin(latr)
                latr = math.pi / 2 - 2 * np.arctan(
                    ts * ((1 - e * s) / (1 + e * s)) ** (e / 2))
        else:
            latr, lonr = tm_inv(aa, e, x, y, math.radians(lat0),
                                math.radians(lon0), fe, fn, k0)
        sc = math.pi / 180.0 if (degrees_only
                                 or units == "degrees") else 1.0
        out = [latr / sc, lonr / sc]
        if len(args) == 4:
            out.append(mat(name, args[3], "alt"))
        return out

    S = {}

    def add(nm, fn, help_text, arity=(-1, 3)):
        S[nm] = (fn, help_text, arity, cat)

    def wrap(name, fn):
        def w(it, a):
            return multi_out(it, list(fn(name, a)))
        return w

    def make_to_local(nm, frame):
        def fn(it, a):
            return multi_out(it, list(to_local(nm, a, frame)))
        return fn

    for nm, frame in (("geodetic2enu", "enu"), ("ecef2enu", "enu"),
                      ("geodetic2ned", "ned"), ("ecef2ned", "ned")):
        src = nm.split("2")[0]
        coords = {"geodetic": "lat,lon,h", "ecef": "x,y,z"}[src]
        add(nm, make_to_local(nm, frame),
            f"[c1,c2,c3] = {nm}({coords},lat0,lon0,h0,spheroid)\n"
            f"تبدیل به قاب محلی {frame.upper()}؛ هر ورودی مختصات "
            "هم‌اندازه یا اسکالر است و مبدأ می‌تواند سری نقطه "
            "باشد؛ spheroid واجب و angleUnit ‏'degrees' یا "
            "'radians' است.\n"
            "مثال: s=wgs84Ellipsoid();"
            + (f"[e,n,u]={nm}(48.9,2.4,100,48.8562,2.3508,67,s)"
               if src == "geodetic" else
               f"[e,n,u]={nm}(4201000,172460,4780100,48.8562,2.3508,67,s)"
               if src == "ecef" else ""))
    for nm, frame, target in (("enu2geodetic", "enu", "geodetic"),
                              ("ned2geodetic", "ned", "geodetic"),
                              ("enu2ecef", "enu", "ecef"),
                              ("ned2ecef", "ned", "ecef")):
        add(nm, wrap(nm, lambda n, a, f=frame, t=target:
                     from_local(n, a, f, t)),
            f"[c1,c2,c3] = {nm}(c1,c2,c3,lat0,lon0,h0,spheroid)\n"
            f"از قاب محلی {frame.upper()}؛ مبدأ هم‌اندازه یا "
            "اسکالر؛ spheroid واجب است.\n"
            "مثال: s=wgs84Ellipsoid();"
            f"[a,b,c]={nm}(100,200,10,48.8562,2.3508,67,s)")
    for nm in ("geodetic2aer", "ecef2aer"):
        src = nm.split("2")[0]
        coords = "lat,lon,h" if src == "geodetic" else "x,y,z"
        add(nm, wrap(nm, to_aer),
            f"[az,el,slantRange] = {nm}({coords},lat0,lon0,h0,"
            "spheroid)\nآزیموت ساعتگرد از شمال؛ مبدأ هم‌اندازه "
            "یا اسکالر؛ spheroid واجب است.\n"
            "مثال: s=wgs84Ellipsoid();"
            + (f"[az,el,r]={nm}(48.9,2.4,100,48.8562,2.3508,67,s)"
               if src == "geodetic" else
               f"[az,el,r]={nm}(4201000,172460,4780100,48.8562,2.3508,67,s)"))
    for nm, target in (("aer2geodetic", "geodetic"),
                       ("aer2ecef", "ecef")):
        add(nm, wrap(nm, lambda n, a, t=target:
                     aer_global(n, a, t)),
            f"[c1,c2,c3] = {nm}(az,el,slantRange,lat0,lon0,h0,"
            "spheroid)\nاز کروی محلی؛ slantRange فاصلهٔ نامنفی "
            "و مبدأ هم‌اندازه یا اسکالر است.\n"
            "مثال: s=wgs84Ellipsoid();"
            f"[a,b,c]={nm}(45,10,1000,48.8562,2.3508,67,s)")
    for nm, frame, fwd in (("ecef2enuv", "enu", True),
                           ("enu2ecefv", "enu", False),
                           ("ecef2nedv", "ned", True),
                           ("ned2ecefv", "ned", False)):
        add(nm, wrap(nm, lambda n, a, f=frame, w=fwd:
                     vector_rot(n, a, f, w)),
            f"[u2,v2,w2] = {nm}(u,v,w,lat0,lon0)\nچرخش بردار "
            f"میان ECEF و {frame.upper()}؛ lat0 و lon0 "
            "هم‌اندازه یا اسکالرند.\n"
            f"مثال: [u,v,w]={nm}(1,2,3,48.8562,2.3508)")
    add("utmzone", b_utmzone,
        "zone = utmzone(lat,lon) یا [latlim,lonlim] = "
        "utmzone(queryZone)\nزون UTM با استثناهای نروژ و "
        "سوالبارد؛ چند نقطه با میانگین جغرافیایی کروی؛ "
        "queryZone رشتهٔ '19' یا '19T' است.\n"
        "مثال: z = utmzone(42.3013,-71.3782)", (-1, 2))
    add("ecefOffset", b_ecef_offset,
        "[dx,dy,dz] = ecefOffset(spheroid,lat1,lon1,h1,"
        "lat2,lon2,h2)\nآفست دکارتی ECEF میان دو نقطهٔ "
        "ژئودزیک؛ angleUnit اختیاری.\n"
        "مثال: s=wgs84Ellipsoid();"
        "[dx,dy,dz]=ecefOffset(s,48.8567,2.3508,80,"
        "25.7753,-80.2089,-25)")
    add("lookAtSpheroid", b_look_at,
        "[lat,lon,slantrange] = lookAtSpheroid(lat0,lon0,h0,"
        "az,tilt,spheroid)\nنخستین برخورد خط دید با بیضوی؛ "
        "tilt از نادیر در [0,180] و بی‌برخورد NaN است.\n"
        "مثال: s=wgs84Ellipsoid('km');"
        "[la,lo,r]=lookAtSpheroid(0,-100,35786,45,6,s)")
    add("lla2ecef", b_lla2ecef,
        "ecef = lla2ecef(lla) یا lla2ecef(lla,'WGS84') یا "
        "lla2ecef(lla,f,Re)\nlla آرایهٔ m×3 [درجه درجه متر] "
        "و خروجی m×3 متر است.\n"
        "مثال: p = lla2ecef([0 45 1000])", (-1, 1))
    add("ecef2lla", b_ecef2lla,
        "lla = ecef2lla(ecef) یا ecef2lla(ecef,'WGS84') یا "
        "ecef2lla(ecef,f,Re)\necef آرایهٔ m×3 متر و خروجی "
        "[درجه درجه متر] است.\n"
        "مثال: lla = ecef2lla([4510731 4510731 0])", (-1, 1))
    add("utmgeoid", b_utmgeoid,
        "[ellipsoid,names] = utmgeoid(zone)\nبیضوی‌های محلی "
        "پیشنهادی زون؛ در تراز فقط مثال مستند '47N' ساخته "
        "شده و زون دیگر خطای صریح می‌دهد.\n"
        "مثال: [e,names] = utmgeoid('47N')", (-1, 2))
    for nm, degrees_only, inv in (("mfwdtran", False, False),
                                  ("minvtran", False, True),
                                  ("projfwd", True, False),
                                  ("projinv", True, True)):
        def make(nm=nm, degrees_only=degrees_only, inv=inv):
            def fn(it, a):
                out = proj_inv(nm, a, degrees_only) if inv \
                    else proj_fwd(nm, a, degrees_only)
                return multi_out(it, out)
            return fn
        coords = "x,y" if inv else "lat,lon"
        add(nm, make(),
            f"[a,b] = {nm}(mstruct,{coords})\n"
            + ("وارون پروجکشن نقشه با ساختار mstruct؛ "
               if inv else "پروجکشن نقشه با ساختار mstruct؛ ")
            + "در تراز mapprojection ‏'utm' و 'tranmerc' و "
            "'mercator' ساخته شده و بقیه خطای صریح می‌دهد.\n"
            "مثال: m=struct('mapprojection','utm','zone','19T',"
            "'geoid',[6378137 0.0818191908426215]);"
            + (f"[la,lo]={nm}(m,330000,4690000)" if inv else
               f"[x,y]={nm}(m,42.3013,-71.3782)"), (-1, 3))
    return S
