# -*- coding: utf-8 -*-
"""گام ۶۴۹ — سازگاری Satellite Communications: D1 تا D8 گام ۶۴۶.

D1: اعتبارسنجی بازه‌های مستند p618Config و تلفات باران با
γR=kR^α از جدول ITU-R P.838 (درون‌یابی لگاریتمی و آمیزش
قطبش) هنگام دادن RainRate؛ نقشه‌های رقمی ITU و مقادیر
دقیق مثال MathWorks همچنان نیست و سنجاق است.
D2: ساخت ماهواره از متن یا فایل TLE (ستون‌های ثابت،
چک‌سام مد۱۰، نیم‌قطر از حرکت میانگین، آنومالی حقیقی از
آنومالی میانگین). OMM/SEM و چندماهواره‌ای سنجاق است.
D3: SampleTime پیش‌فرض (Stop-Start)/99 و ۶۰ ثانیه در
برابری آغاز و پایان، و پذیرش datetime در satelliteScenario؛
فیلد StartTime همچنان ثانیه است و سنجاق دارد.
D4: فیلد OrbitPropagator (two-body-keplerian پیش‌فرض
کپلری و sgp4 پیش‌فرض TLE) و انتشار J2 سکولار در states
برای sgp4/sdp4؛ SGP4 کامل نیست و aer/access هنوز کپلری‌اند.
D5: پیش‌فرض‌های مستند MODCOD=1 و DFL=15928 برای DVB-S2
و DFL=18448 برای DVB-S2X و تولید موج قاب FEC با نگاشت
MODCOD و فیلتر RRC؛ کدگذاری LDPC و سرآیند PL نیست.
D6: APSK هشت‌نقطه‌ای 2+4+2 و 64APSK چهارحلقه‌ای
4+12+20+28 با نسبت شعاع‌های ETSI؛ 128/256 و نگاشت
دقیق بیت ETSI سنجاق است.
D7: دسترسی حسگر مخروطی با قید میدان دید (دو برابر
زاویهٔ خارج از نادیر ≤ MaxViewAngle) و ارتفاع کمینهٔ
ایستگاه؛ جهت‌گیری پیش‌فرض نادیر فرض است و pointAt نیست.
D8: ماسک زمین MaskElevationAngle/MaskAzimuthEdges در
دسترسی و ebno، نام تازهٔ مستند gaussianAntenna با بهرهٔ
η(πD/λ)² و افت نشانه‌روی گاوسی در ebno وقتی Gain
صریح داده نشده است؛ تغییر درجا‌ی آنتن سنجاق است.
شانزده override و یک نام تازه؛ mr.py و ext_fuzz646.py
دست نخورد. صورت‌های استاندارد ۶۴۶ به نسخهٔ اصلی
سپرده می‌شوند.
"""

import math
import os


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]
    DateTimeArray = H["DateTimeArray"]
    multi_out = H["multi_out"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "Satellite Communications"
    S = {}

    MU = 3.986004418e14
    RE = 6378137.0
    FLAT = 1.0 / 298.257223563
    OMEGA = 7.2921150e-5
    CLIGHT = 299792458.0
    J2 = 1.08262668e-3

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۴۹: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۴۹: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(max(nout, 1))
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    # ---------- helpers (mirroring ext_fuzz646) ----------
    def struct(d):
        d = {k: (np.array([[float(v)]])
                 if isinstance(v, (int, float)) else v)
             for k, v in d.items()}
        return StructArray(list(d.keys()), [[d]])

    def one(x):
        return np.array([[float(x)]])

    def mat(name, v, what="ورودی", cx=False):
        if isinstance(v, SparseArray):
            v = v.full()
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} آرایهٔ عددی است")
        try:
            a = np.asarray(as_array(v),
                           dtype=complex if cx else float)
        except Exception:
            err(name, f"{what} آرایهٔ عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی است")
        return float(a.ravel()[0])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        return t.strip()

    def fields_of(name, v, what="cfg"):
        if not (isinstance(v, StructArray)
                and v.shape == (1, 1)):
            err(name, f"{what} ساختار پارامتر است")
        return v.data[0][0]

    def fnum(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        if isinstance(v, (int, float)):
            return float(v)
        if text_of(v) is not None:
            return default
        a = np.asarray(as_array(v), dtype=float)
        return float(a.ravel()[0]) if a.size else default

    def ftext(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        t = text_of(v)
        return t.strip() if t is not None else default

    def farr(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        if isinstance(v, (int, float)):
            return np.array([[float(v)]])
        return np.asarray(as_array(v), dtype=float)

    def nv_pairs(name, args):
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    def strip_nv(name, args, strip_keys):
        """Split trailing name-value args; returns
        (kept_args, {lower_key: value}) for stripped."""
        kept, taken = [], {}
        i = 0
        while i < len(args):
            t = text_of(args[i])
            if t is not None and i + 1 < len(args) \
                    and t.strip().lower() in strip_keys:
                taken[t.strip().lower()] = args[i + 1]
                i += 2
            else:
                kept.append(args[i])
                i += 1
        return kept, taken

    # ---------- orbital geometry (for D4/D7/D8) ----------
    def kepler_E(M, e):
        M = math.fmod(M, 2 * math.pi)
        E = M if e < 0.8 else math.pi
        for _ in range(60):
            dE = (M - E + e * math.sin(E)) / \
                (1 - e * math.cos(E))
            E += dE
            if abs(dE) < 1e-14:
                break
        return E

    def nu_from_M(M_deg, e):
        E = kepler_E(math.radians(M_deg), e)
        nu = 2 * math.atan2(
            math.sqrt(1 + e) * math.sin(E / 2),
            math.sqrt(1 - e) * math.cos(E / 2))
        return math.degrees(nu) % 360.0

    def M_from_nu(nu_deg, e):
        nu = math.radians(nu_deg)
        E = 2 * math.atan2(
            math.sqrt(1 - e) * math.sin(nu / 2),
            math.sqrt(1 + e) * math.cos(nu / 2))
        return math.degrees(E - e * math.sin(E)) % 360.0

    def propagate(elem, t):
        a, e, inc, raan, argp, nu0 = elem
        inc, raan, argp, nu0 = [math.radians(x) for x in
                                (inc, raan, argp, nu0)]
        n = math.sqrt(MU / a ** 3)
        E0 = 2 * math.atan2(
            math.sqrt(1 - e) * math.sin(nu0 / 2),
            math.sqrt(1 + e) * math.cos(nu0 / 2))
        M = E0 - e * math.sin(E0) + n * t
        E = kepler_E(M, e)
        nu = 2 * math.atan2(
            math.sqrt(1 + e) * math.sin(E / 2),
            math.sqrt(1 - e) * math.cos(E / 2))
        r = a * (1 - e * math.cos(E))
        p = a * (1 - e * e)
        xp, yp = r * math.cos(nu), r * math.sin(nu)
        vfac = math.sqrt(MU / p)
        vxp = -vfac * math.sin(nu)
        vyp = vfac * (e + math.cos(nu))
        cO, sO = math.cos(raan), math.sin(raan)
        ci, si = math.cos(inc), math.sin(inc)
        cw, sw = math.cos(argp), math.sin(argp)
        R = np.array([
            [cO * cw - sO * sw * ci,
             -cO * sw - sO * cw * ci, sO * si],
            [sO * cw + cO * sw * ci,
             -sO * sw + cO * cw * ci, -cO * si],
            [sw * si, cw * si, ci]])
        return R @ np.array([xp, yp, 0.0]), \
            R @ np.array([vxp, vyp, 0.0])

    def elem_of(d):
        return [fnum(d, k) for k in (
            "SemiMajorAxis", "Eccentricity", "Inclination",
            "RAAN", "ArgumentOfPeriapsis", "TrueAnomaly")]

    def gs_ecef(d):
        lat = math.radians(fnum(d, "Latitude"))
        lon = math.radians(fnum(d, "Longitude"))
        alt = fnum(d, "Altitude", 0.0)
        e2 = FLAT * (2 - FLAT)
        N = RE / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        return np.array([
            (N + alt) * math.cos(lat) * math.cos(lon),
            (N + alt) * math.cos(lat) * math.sin(lon),
            (N * (1 - e2) + alt) * math.sin(lat)])

    def eci_to_ecef(r, t):
        th = OMEGA * t
        c, s = math.cos(th), math.sin(th)
        return np.array([c * r[0] + s * r[1],
                         -s * r[0] + c * r[1], r[2]])

    def ecef_to_eci(r, t):
        th = OMEGA * t
        c, s = math.cos(th), math.sin(th)
        return np.array([c * r[0] - s * r[1],
                         s * r[0] + c * r[1], r[2]])

    def look(gs_d, elem, t):
        """az, el, range, off-nadir angle (deg)."""
        r_eci, _ = propagate(elem, t)
        r_ecef = eci_to_ecef(r_eci, t)
        g = gs_ecef(gs_d)
        lat = math.radians(fnum(gs_d, "Latitude"))
        lon = math.radians(fnum(gs_d, "Longitude"))
        d = r_ecef - g
        east = -math.sin(lon) * d[0] + math.cos(lon) * d[1]
        north = -math.sin(lat) * math.cos(lon) * d[0] \
            - math.sin(lat) * math.sin(lon) * d[1] \
            + math.cos(lat) * d[2]
        up = math.cos(lat) * math.cos(lon) * d[0] \
            + math.cos(lat) * math.sin(lon) * d[1] \
            + math.sin(lat) * d[2]
        rng = float(np.linalg.norm(d))
        az = math.degrees(math.atan2(east, north)) % 360.0
        el = math.degrees(math.asin(
            max(-1.0, min(1.0, up / rng))))
        g_eci = ecef_to_eci(g, t)
        to_gs = g_eci - r_eci
        cosang = float(np.dot(-r_eci, to_gs)
                       / (np.linalg.norm(r_eci)
                          * np.linalg.norm(to_gs)))
        off = math.degrees(math.acos(
            max(-1.0, min(1.0, cosang))))
        return az, el, rng, off

    def mask_at(gs_d, az):
        m = farr(gs_d, "MaskElevationAngle", None)
        if m is None or m.size == 0:
            return 0.0
        vals = m.ravel()
        if vals.size == 1:
            return float(vals[0])
        edges = farr(gs_d, "MaskAzimuthEdges", None)
        if edges is None or edges.size != vals.size + 1:
            return float(vals[0])
        e = edges.ravel()
        for i in range(vals.size):
            if e[i] <= az < e[i + 1] or \
                    (i == vals.size - 1 and az == e[i + 1]):
                return float(vals[i])
        return float(vals[-1])

    def has_mask(gs_d):
        m = farr(gs_d, "MaskElevationAngle", None)
        return m is not None and np.any(m != 0)

    def scenario_times(d, prefix=""):
        start = fnum(d, prefix + "StartTime", 0.0)
        stop = fnum(d, prefix + "StopTime", 0.0)
        step = fnum(d, prefix + "SampleTime", 60.0)
        if step <= 0 or stop < start:
            return [start]
        n = int(math.floor((stop - start) / step + 1e-9))
        return [start + i * step for i in range(n + 1)]

    def times_of(name, args, default):
        if not args:
            return list(default)
        a = mat(name, args[0], "time").ravel()
        if not np.all(np.isfinite(a)):
            err(name, "time متناهی است")
        return [float(x) for x in a]

    # ---------- D3: satelliteScenario -------------------
    def datetime_seconds(v):
        """datenum days of a scalar DateTimeArray."""
        rows = v.data
        return float(rows[0][0]) * 86400.0

    def b_scenario(it, a):
        name = "satelliteScenario"
        if not a:
            return call_orig(name, it, a)
        # positional start, stop [, sample]
        if len(a) in (2, 3) and text_of(a[0]) is None:
            start_dt = stop_dt = None
            if isinstance(a[0], DateTimeArray):
                start_dt = a[0]
                t0 = datetime_seconds(a[0])
            else:
                t0 = scalar(name, a[0], "startTime")
            if isinstance(a[1], DateTimeArray):
                stop_dt = a[1]
                t1 = datetime_seconds(a[1])
            else:
                t1 = scalar(name, a[1], "stopTime")
            if start_dt is not None or stop_dt is not None:
                start, stop = 0.0, t1 - t0
            else:
                start, stop = t0, t1
            if len(a) == 3:
                sample = scalar(name, a[2], "sampleTime")
            elif stop > start:
                sample = (stop - start) / 99.0
            else:
                sample = 60.0
            if sample <= 0:
                err(name, "SampleTime مثبت است")
            d = {"StartTime": start, "StopTime": stop,
                 "SampleTime": sample, "AutoSimulate": 1.0}
            if start_dt is not None:
                d["StartDateTime"] = start_dt
            if stop_dt is not None:
                d["StopDateTime"] = stop_dt
            return struct(d)
        # name-value form
        o = nv_pairs(name, a)
        has_dt = any(isinstance(v, DateTimeArray)
                     for v in o.values())
        if has_dt or ("starttime" in o and "stoptime" in o
                      and "sampletime" not in o):
            d = {"StartTime": 0.0, "StopTime": 0.0,
                 "SampleTime": 60.0, "AutoSimulate": 1.0}
            t0 = t1 = None
            if "starttime" in o:
                v = o["starttime"]
                if isinstance(v, DateTimeArray):
                    d["StartDateTime"] = v
                    t0 = datetime_seconds(v)
                else:
                    t0 = scalar(name, v, "StartTime")
            if "stoptime" in o:
                v = o["stoptime"]
                if isinstance(v, DateTimeArray):
                    d["StopDateTime"] = v
                    t1 = datetime_seconds(v)
                else:
                    t1 = scalar(name, v, "StopTime")
            if "StartDateTime" in d or "StopDateTime" in d:
                base = t0 if t0 is not None else t1
                d["StartTime"] = (t0 - base) \
                    if t0 is not None else 0.0
                d["StopTime"] = (t1 - base) \
                    if t1 is not None else d["StartTime"]
            else:
                if t0 is not None:
                    d["StartTime"] = t0
                if t1 is not None:
                    d["StopTime"] = t1
            if "sampletime" in o:
                d["SampleTime"] = scalar(
                    name, o["sampletime"], "SampleTime")
            elif d["StopTime"] > d["StartTime"]:
                d["SampleTime"] = (d["StopTime"]
                                   - d["StartTime"]) / 99.0
            if "autosimulate" in o:
                d["AutoSimulate"] = scalar(
                    name, o["autosimulate"], "AutoSimulate")
            unknown = set(o) - {"starttime", "stoptime",
                                "sampletime", "autosimulate"}
            if unknown:
                err(name, f"گزینهٔ ناشناخته: "
                          f"{sorted(unknown)[0]}")
            if d["SampleTime"] <= 0:
                err(name, "SampleTime مثبت است")
            return struct(d)
        return call_orig(name, it, a)

    override("satelliteScenario", b_scenario,
             "SampleTime پیش‌فرض (Stop-Start)/99 و "
             "datetime (D3)")

    # ---------- D2/D4: satellite (TLE + propagator) -----
    PROPAGATORS = ("two-body-keplerian", "sgp4", "sdp4")

    def tle_checksum_ok(line):
        if len(line) < 69 or not line[68].isdigit():
            return False
        total = sum(int(c) if c.isdigit() else 1
                    for c in line[:68] if c.isdigit()
                    or c == "-")
        return total % 10 == int(line[68])

    def parse_tle(name, text):
        lines = [ln.rstrip("\n") for ln in
                 text.replace("\r", "").split("\n")]
        sat_name = None
        l1 = l2 = None
        for ln in lines:
            if ln.startswith("1 ") and l1 is None:
                l1 = ln
            elif ln.startswith("2 ") and l2 is None:
                l2 = ln
            elif ln.strip() and l1 is None \
                    and sat_name is None:
                sat_name = ln.strip()
        if l1 is None or l2 is None:
            err(name, "متن TLE دو خط ۱ و ۲ می‌خواهد (D2)")
        for ln in (l1, l2):
            if len(ln) >= 69 and not tle_checksum_ok(ln):
                err(name, "چک‌سام TLE نادرست است (D2)")
        try:
            inc = float(l2[8:16])
            raan = float(l2[17:25])
            ecc = float("0." + l2[26:33].strip())
            argp = float(l2[34:42])
            mean_anom = float(l2[43:51])
            mean_motion = float(l2[52:63])
            catalog = int(l2[2:7])
        except ValueError:
            err(name, "ستون‌های TLE خوانا نیست (D2)")
        if mean_motion <= 0 or not (0 <= ecc < 1):
            err(name, "حرکت میانگین و خروج از مرکز TLE "
                      "نامعتبر است (D2)")
        n_rad = mean_motion * 2 * math.pi / 86400.0
        a_axis = (MU / n_rad ** 2) ** (1.0 / 3.0)
        nu = nu_from_M(mean_anom, ecc)
        bstar = None
        raw = l1[53:61].strip() if len(l1) > 61 else ""
        if raw:
            try:
                mant, exp = raw[:-2], int(raw[-2:])
                bstar = float("0." + mant.lstrip("+-")) \
                    * 10 ** exp
                if mant.startswith("-"):
                    bstar = -bstar
            except ValueError:
                bstar = None
        return {"name": sat_name, "a": a_axis, "e": ecc,
                "inc": inc, "raan": raan, "argp": argp,
                "nu": nu, "mean_anomaly": mean_anom,
                "mean_motion": mean_motion,
                "catalog": catalog, "bstar": bstar,
                "epoch": l1[18:32].strip()
                if len(l1) > 32 else ""}

    def b_satellite(it, a):
        name = "satellite"
        if len(a) < 2:
            return call_orig(name, it, a)
        kept, taken = strip_nv(
            name, a[1:], {"orbitpropagator", "name"})
        prop = None
        if "orbitpropagator" in taken:
            prop = text_arg(
                name, taken["orbitpropagator"],
                "OrbitPropagator").lower()
            if prop not in PROPAGATORS:
                err(name, "OrbitPropagator یکی از "
                          "two-body-keplerian و sgp4 و "
                          "sdp4 است (D4)")
        sat_name = None
        if "name" in taken:
            sat_name = text_arg(name, taken["name"], "Name")
        second = a[1]
        t = text_of(second)
        if t is not None:
            text = t.strip()
            tle_text = None
            if "\n" in t or text.startswith(("1 ", "2 ")):
                tle_text = t
            elif os.path.isfile(text):
                with open(text, encoding="utf-8",
                          errors="replace") as fh:
                    tle_text = fh.read()
            elif text.lower().endswith(
                    (".omm", ".xml", ".sem")):
                err(name, "OMM/SEM پشتیبانی نمی‌شود؛ "
                          "فقط TLE (D2)")
            elif text.lower().endswith((".tle", ".txt")):
                err(name, f"فایل TLE یافت نشد: {text} (D2)")
            else:
                err(name, "satellite(sc,tleFile) یا عناصر "
                          "کپلری (D2)")
            info = parse_tle(name, tle_text)
            sat = call_orig(name, it, [a[0], one(info["a"]),
                                       one(info["e"]),
                                       one(info["inc"]),
                                       one(info["raan"]),
                                       one(info["argp"]),
                                       one(info["nu"])])
            d = fields_of(name, sat, "sat")
            d["OrbitPropagator"] = prop or "sgp4"
            d["MeanAnomaly"] = one(info["mean_anomaly"])
            d["MeanMotion"] = one(info["mean_motion"])
            d["CatalogNumber"] = one(info["catalog"])
            if info["bstar"] is not None:
                d["BStar"] = one(info["bstar"])
            if info["epoch"]:
                d["Epoch"] = info["epoch"]
            nm = sat_name or info["name"]
            if nm:
                d["Name"] = nm
            return struct(d)
        # Keplerian form: delegate, then add propagator
        sat = call_orig(name, it, [a[0]] + kept)
        d = fields_of(name, sat, "sat")
        d["OrbitPropagator"] = prop or "two-body-keplerian"
        if sat_name:
            d["Name"] = sat_name
        return struct(d)

    override("satellite", b_satellite,
             "TLE و OrbitPropagator (D2/D4)")

    # ---------- D4: states with J2 secular --------------
    def b_states(it, a):
        name = "states"
        if not a or not isinstance(a[0], StructArray):
            return call_orig(name, it, a, nout=2)
        d = fields_of(name, a[0], "sat")
        prop = str(ftext(d, "OrbitPropagator",
                         "two-body-keplerian")).lower()
        if prop not in ("sgp4", "sdp4"):
            return call_orig(name, it, a, nout=2)
        elem = elem_of(d)
        a_axis, e, inc, raan, argp, nu0 = elem
        ts = times_of(name, a[1:], scenario_times(d))
        n = math.sqrt(MU / a_axis ** 3)
        p = a_axis * (1 - e * e)
        factor = 1.5 * J2 * (RE / p) ** 2 * n
        inc_r = math.radians(inc)
        d_raan = -factor * math.cos(inc_r)
        d_argp = 0.5 * factor * (5 * math.cos(inc_r) ** 2
                                 - 1)
        d_mean = n + 0.5 * factor * math.sqrt(1 - e * e) \
            * (3 * math.cos(inc_r) ** 2 - 1)
        m0 = math.radians(M_from_nu(nu0, e))
        pos = np.zeros((3, len(ts)))
        vel = np.zeros((3, len(ts)))
        for j, t in enumerate(ts):
            nu = nu_from_M(math.degrees(m0 + d_mean * t), e)
            d2 = dict(d)
            d2["RAAN"] = one(raan + math.degrees(d_raan * t))
            d2["ArgumentOfPeriapsis"] = one(
                argp + math.degrees(d_argp * t))
            d2["TrueAnomaly"] = one(nu)
            d2["OrbitPropagator"] = "two-body-keplerian"
            # drifted elements already carry time t;
            # evaluate the Keplerian state at epoch 0
            pj, vj = call_orig(name, it,
                               [struct(d2), one(0.0)], nout=2)
            pos[:, j] = np.asarray(pj, dtype=float).ravel()
            vel[:, j] = np.asarray(vj, dtype=float).ravel()
        return multi_out(it, [pos, vel])

    override("states", b_states,
             "انتشار J2 سکولار برای sgp4/sdp4 (D4)")

    # ---------- D8: groundStation mask ------------------
    def b_ground_station(it, a):
        name = "groundStation"
        if not a:
            return call_orig(name, it, a)
        kept, taken = strip_nv(
            name, a[1:], {"maskelevationangle",
                          "maskazimuthedges", "name"})
        gs = call_orig(name, it, [a[0]] + kept)
        d = fields_of(name, gs, "gs")
        if "maskelevationangle" in taken:
            m = mat(name, taken["maskelevationangle"],
                    "MaskElevationAngle")
            if np.any(m < -90) or np.any(m > 90):
                err(name, "MaskElevationAngle در "
                          "[-90,90] است (D8)")
            d["MaskElevationAngle"] = m
        else:
            d["MaskElevationAngle"] = one(0.0)
        if "maskazimuthedges" in taken:
            e = mat(name, taken["maskazimuthedges"],
                    "MaskAzimuthEdges")
            if np.any(e < 0) or np.any(e > 360):
                err(name, "MaskAzimuthEdges در "
                          "[0,360] است (D8)")
            d["MaskAzimuthEdges"] = e
        else:
            d["MaskAzimuthEdges"] = np.array([[0.0, 360.0]])
        mvals = farr(d, "MaskElevationAngle").ravel()
        evals = farr(d, "MaskAzimuthEdges").ravel()
        if mvals.size > 1 and evals.size != mvals.size + 1:
            err(name, "طول MaskAzimuthEdges یکی بیش از "
                      "MaskElevationAngle است (D8)")
        if "name" in taken:
            d["Name"] = text_arg(name, taken["name"],
                                 "Name")
        return struct(d)

    override("groundStation", b_ground_station,
             "MaskElevationAngle و MaskAzimuthEdges (D8)")

    # ---------- D7: conicalSensor -----------------------
    def b_conical_sensor(it, a):
        name = "conicalSensor"
        cs = call_orig(name, it, a)
        d = fields_of(name, cs, "cs")
        mva = fnum(d, "MaxViewAngle", 60.0)
        if not (0 <= mva <= 180):
            err(name, "MaxViewAngle در [0,180] است (D7)")
        d["SensorType"] = "conical"
        return struct(d)

    override("conicalSensor", b_conical_sensor,
             "حسگر مخروطی با قید میدان دید در access (D7)")

    # ---------- D8: transmitter antenna + gaussian ------
    def dish_gain_db(freq, diameter, efficiency):
        lam = CLIGHT / freq
        return 10 * math.log10(
            efficiency * (math.pi * diameter / lam) ** 2)

    def b_transmitter(it, a):
        name = "transmitter"
        if not a:
            return call_orig(name, it, a)
        kept, taken = strip_nv(
            name, a[1:], {"dishdiameter",
                          "apertureefficiency", "name"})
        tx = call_orig(name, it, [a[0]] + kept)
        d = fields_of(name, tx, "tx")
        diameter = scalar(name, taken["dishdiameter"],
                          "DishDiameter") \
            if "dishdiameter" in taken else 1.0
        efficiency = scalar(name, taken["apertureefficiency"],
                            "ApertureEfficiency") \
            if "apertureefficiency" in taken else 0.65
        if diameter <= 0 or not (0 < efficiency <= 1):
            err(name, "DishDiameter مثبت و "
                      "ApertureEfficiency در (0,1] است (D8)")
        d["DishDiameter"] = one(diameter)
        d["ApertureEfficiency"] = one(efficiency)
        gain_keys = [text_of(x) for x in kept]
        explicit = any(
            t is not None and t.strip().lower() == "gain"
            for t in gain_keys)
        d["GainIsExplicit"] = one(1.0 if explicit else 0.0)
        if not explicit:
            d["Gain"] = one(dish_gain_db(
                fnum(d, "Frequency"), diameter, efficiency))
        if "name" in taken:
            d["Name"] = text_arg(name, taken["name"],
                                 "Name")
        return struct(d)

    override("transmitter", b_transmitter,
             "آنتن گاوسی پیش‌فرض D=1 و η=0.65 (D8)")

    def b_gaussian_antenna(it, a):
        name = "gaussianAntenna"
        if not a:
            err(name, "ant = gaussianAntenna(trx,...)")
        trx = fields_of(name, a[0], "trx")
        o = nv_pairs(name, a[1:])
        diameter = scalar(name, o["dishdiameter"],
                          "DishDiameter") \
            if "dishdiameter" in o else \
            fnum(trx, "DishDiameter", 1.0)
        efficiency = scalar(name, o["apertureefficiency"],
                            "ApertureEfficiency") \
            if "apertureefficiency" in o else \
            fnum(trx, "ApertureEfficiency", 0.65)
        if diameter <= 0 or not (0 < efficiency <= 1):
            err(name, "DishDiameter مثبت و "
                      "ApertureEfficiency در (0,1] است")
        unknown = set(o) - {"dishdiameter",
                            "apertureefficiency"}
        if unknown:
            err(name, f"گزینهٔ ناشناخته: "
                      f"{sorted(unknown)[0]}")
        d = {"DishDiameter": diameter,
             "ApertureEfficiency": efficiency}
        freq = fnum(trx, "Frequency", None)
        if freq:
            d["PeakGain"] = dish_gain_db(
                freq, diameter, efficiency)
            d["Beamwidth"] = 70.0 * (CLIGHT / freq) \
                / diameter
        return struct(d)

    S["gaussianAntenna"] = (
        b_gaussian_antenna,
        "ant = gaussianAntenna(trx,'DishDiameter',D,"
        "'ApertureEfficiency',eta)\n"
        "آنتن گاوسی؛ بهرهٔ اوج η(πD/λ)² و پهنای پرتو "
        "تقریبی 70λ/D درجه (D8).\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "ant=gaussianAntenna(transmitter(sat)); "
        "s=ant.DishDiameter",
        (-1, 1), CAT)

    # ---------- D7/D8: access status/intervals/pct ------
    def access_parts(name, acc):
        d = fields_of(name, acc, "acc")
        d1 = {k[1:]: v for k, v in d.items()
              if k.startswith("A")}
        d2 = {k[1:]: v for k, v in d.items()
              if k.startswith("B")}
        return d1, d2

    def side_kind(d):
        if "MaxViewAngle" in d:
            return "sensor"
        if "SemiMajorAxis" in d:
            return "sat"
        if "Latitude" in d:
            return "gs"
        return "other"

    def side_elem(d):
        if "SemiMajorAxis" in d:
            return elem_of(d)
        sub = {k[len("Parent"):]: v for k, v in d.items()
               if k.startswith("Parent")}
        if "SemiMajorAxis" in sub:
            return elem_of(sub)
        return None

    def side_gs(d):
        if "Latitude" in d:
            return d
        sub = {k[len("Parent"):]: v for k, v in d.items()
               if k.startswith("Parent")}
        return sub if "Latitude" in sub else None

    def access_needs_filter(d1, d2):
        if side_kind(d1) == "sensor" \
                or side_kind(d2) == "sensor":
            return True
        for d in (d1, d2):
            g = side_gs(d)
            if g is not None and has_mask(g):
                return True
        return False

    def access_ok(d1, d2, t):
        """Sensor cone + mask + elevation + LOS."""
        kinds = (side_kind(d1), side_kind(d2))
        # ground station vs satellite/sensor
        gs_d = None
        elem = None
        sensor = None
        for d, k in ((d1, kinds[0]), (d2, kinds[1])):
            if k == "gs":
                gs_d = d
            elif k == "sensor":
                sensor = d
                elem = side_elem(d)
                g = side_gs(d)
                if g is not None and gs_d is None:
                    pass
            elif k == "sat":
                elem = side_elem(d)
        if gs_d is not None and elem is not None:
            az, el, _rng, off = look(gs_d, elem, t)
            need = max(fnum(gs_d, "MinElevationAngle", 0.0),
                       mask_at(gs_d, az))
            if el < need:
                return False
            if sensor is not None:
                return 2 * off <= fnum(
                    sensor, "MaxViewAngle", 60.0)
            return True
        if sensor is not None:
            # sensor vs satellite (or sensor)
            e1 = side_elem(d1)
            e2 = side_elem(d2)
            if e1 is None or e2 is None:
                return True
            r1, _ = propagate(e1, t)
            r2, _ = propagate(e2, t)
            seg = r2 - r1
            u = -np.dot(r1, seg) / np.dot(seg, seg)
            u = min(1.0, max(0.0, u))
            if float(np.linalg.norm(r1 + u * seg)) <= RE:
                return False
            # cone of the sensor side, nadir boresight
            for d, k, rs, rt in (
                    (d1, kinds[0], r1, r2),
                    (d2, kinds[1], r2, r1)):
                if k != "sensor":
                    continue
                to_t = rt - rs
                cosang = float(np.dot(-rs, to_t)
                               / (np.linalg.norm(rs)
                                  * np.linalg.norm(to_t)))
                off = math.degrees(math.acos(
                    max(-1.0, min(1.0, cosang))))
                if 2 * off > fnum(d, "MaxViewAngle", 60.0):
                    return False
            return True
        return True

    def filtered_status(name, it, a):
        d1, d2 = access_parts(name, a[0])
        if not access_needs_filter(d1, d2):
            return None
        ts = times_of(name, a[1:], scenario_times(
            d1, "Parent" if side_kind(d1) == "sensor"
            else ""))
        orig = np.asarray(
            call_orig("accessStatus", it, [a[0],
                                           np.array([ts])]),
            dtype=float).ravel()
        out = []
        for j, t in enumerate(ts):
            ok = access_ok(d1, d2, t)
            # sensor pairs: orig is always 1, our geometry
            # decides; mask pairs: AND with orig elevation
            if side_kind(d1) == "sensor" \
                    or side_kind(d2) == "sensor":
                out.append(1.0 if ok else 0.0)
            else:
                out.append(1.0 if ok and orig[j] else 0.0)
        return ts, out

    def b_access_status(it, a):
        name = "accessStatus"
        if not a or not isinstance(a[0], StructArray):
            return call_orig(name, it, a)
        res = filtered_status(name, it, a)
        if res is None:
            return call_orig(name, it, a)
        _ts, out = res
        return np.array([out], dtype=float)

    override("accessStatus", b_access_status,
             "قید حسگر مخروطی و ماسک زمین (D7/D8)")

    def b_access_intervals(it, a):
        name = "accessIntervals"
        if not a or not isinstance(a[0], StructArray):
            return call_orig(name, it, a)
        res = filtered_status(name, it, a)
        if res is None:
            return call_orig(name, it, a)
        ts, st = res
        iv = []
        j = 0
        while j < len(ts):
            if st[j]:
                k = j
                while k + 1 < len(ts) and st[k + 1]:
                    k += 1
                iv.append([ts[j], ts[k]])
                j = k + 1
            else:
                j += 1
        return np.array(iv, dtype=float).reshape(-1, 2) \
            if iv else np.zeros((0, 2))

    override("accessIntervals", b_access_intervals,
             "بازه‌ها با قید حسگر و ماسک (D7/D8)")

    def b_access_percentage(it, a):
        name = "accessPercentage"
        if not a or not isinstance(a[0], StructArray):
            return call_orig(name, it, a)
        res = filtered_status(name, it, a)
        if res is None:
            return call_orig(name, it, a)
        _ts, st = res
        return one(100.0 * sum(st) / len(st) if st else 0.0)

    override("accessPercentage", b_access_percentage,
             "درصد دسترسی با قید حسگر و ماسک (D7/D8)")

    # ---------- D8: ebno mask + pointing ----------------
    def b_ebno(it, a):
        name = "ebno"
        if not a or not isinstance(a[0], StructArray):
            return call_orig(name, it, a, nout=2)
        d = fields_of(name, a[0], "lnk")
        tx = {k[2:]: v for k, v in d.items()
              if k.startswith("Tx")}
        rx = {k[2:]: v for k, v in d.items()
              if k.startswith("Rx")}
        sat_d = gs_d = None
        for dd in (tx, rx):
            sub = {k[len("Parent"):]: v
                   for k, v in dd.items()
                   if k.startswith("Parent")}
            if "SemiMajorAxis" in sub:
                sat_d = sub
            elif "Latitude" in sub:
                gs_d = sub
        if sat_d is None or gs_d is None:
            return call_orig(name, it, a, nout=2)
        explicit = fnum(tx, "GainIsExplicit", 1.0)
        masked = has_mask(gs_d)
        if explicit and not masked:
            return call_orig(name, it, a, nout=2)
        out, ts_arr = call_orig(name, it, a, nout=2)
        out = np.asarray(out, dtype=float).copy()
        ts = np.asarray(ts_arr, dtype=float).ravel()
        elem = elem_of(sat_d)
        freq = fnum(tx, "Frequency")
        diameter = fnum(tx, "DishDiameter", 1.0)
        beamwidth = 70.0 * (CLIGHT / freq) / diameter
        for j, t in enumerate(ts):
            if not np.isfinite(out.ravel()[j]):
                continue
            az, el, _rng, off = look(gs_d, elem, t)
            if el < mask_at(gs_d, az):
                out.ravel()[j] = -np.inf
                continue
            if not explicit:
                # Gaussian pattern pointing loss (dB),
                # floored at 60 dB: the quadratic pattern
                # approximation is not extrapolated beyond
                out.ravel()[j] -= min(
                    60.0, 12.0 * (off / beamwidth) ** 2)
        return multi_out(it, [out, np.array([ts],
                                           dtype=float)])

    override("ebno", b_ebno,
             "ماسک زمین و افت نشانه‌روی گاوسی (D8)")

    # ---------- D1: P.618 ranges + P.838 rain -----------
    P618_RANGES = {
        "Frequency": (1e9, 55e9),
        "ElevationAngle": (5.0, 90.0),
        "Latitude": (-90.0, 90.0),
        "Longitude": (-180.0, 180.0),
        "GasAnnualExceedance": (0.1, 99.0),
        "CloudAnnualExceedance": (0.1, 99.0),
        "TotalAnnualExceedance": (0.001, 50.0),
        "PolarizationTiltAngle": (-90.0, 90.0),
    }

    def b_p618_config(it, a):
        name = "p618Config"
        cfg = call_orig(name, it, a)
        d = fields_of(name, cfg, "cfg")
        for key, (lo, hi) in P618_RANGES.items():
            v = fnum(d, key, None)
            if v is not None and not (lo <= v <= hi):
                err(name, f"{key} در [{lo:g},{hi:g}] "
                          "است (D1)")
        return cfg

    override("p618Config", b_p618_config,
             "اعتبارسنجی بازه‌های مستند (D1)")

    # ITU-R P.838 table: f GHz, kH, kV, alphaH, alphaV
    P838 = [
        (1, 0.0000387, 0.0000352, 0.912, 0.880),
        (2, 0.000154, 0.000138, 0.963, 0.923),
        (4, 0.000650, 0.000591, 1.121, 1.075),
        (6, 0.00175, 0.00155, 1.308, 1.265),
        (7, 0.00301, 0.00265, 1.332, 1.312),
        (8, 0.00454, 0.00395, 1.327, 1.310),
        (10, 0.0101, 0.00887, 1.276, 1.264),
        (12, 0.0188, 0.0168, 1.217, 1.200),
        (15, 0.0367, 0.0335, 1.154, 1.128),
        (20, 0.0751, 0.0691, 1.099, 1.065),
        (25, 0.124, 0.113, 1.061, 1.030),
        (30, 0.187, 0.167, 1.021, 1.000),
        (35, 0.263, 0.233, 0.979, 0.963),
        (40, 0.350, 0.310, 0.939, 0.929),
        (45, 0.442, 0.393, 0.903, 0.897),
        (50, 0.536, 0.479, 0.873, 0.868),
        (60, 0.707, 0.642, 0.826, 0.824),
        (70, 0.851, 0.784, 0.793, 0.793),
        (80, 0.975, 0.906, 0.769, 0.769),
    ]

    def p838_gamma(f_ghz, el_deg, tau_deg, rain_rate):
        if f_ghz <= P838[0][0]:
            row = P838[0]
            kh, kv, ah, av = row[1], row[2], row[3], row[4]
        elif f_ghz >= P838[-1][0]:
            row = P838[-1]
            kh, kv, ah, av = row[1], row[2], row[3], row[4]
        else:
            for i in range(len(P838) - 1):
                if P838[i][0] <= f_ghz <= P838[i + 1][0]:
                    f0, f1 = P838[i][0], P838[i + 1][0]
                    w = (math.log(f_ghz) - math.log(f0)) \
                        / (math.log(f1) - math.log(f0))

                    def interp(idx, log=False):
                        v0, v1 = P838[i][idx], P838[i + 1][idx]
                        if log:
                            return math.exp(
                                math.log(v0) + w
                                * (math.log(v1)
                                   - math.log(v0)))
                        return v0 + w * (v1 - v0)
                    kh = interp(1, log=True)
                    kv = interp(2, log=True)
                    ah = interp(3)
                    av = interp(4)
                    break
        el = math.radians(el_deg)
        tau = math.radians(tau_deg)
        mix = math.cos(el) ** 2 * math.cos(2 * tau)
        k = (kh + kv + (kh - kv) * mix) / 2.0
        alpha = (kh * ah + kv * av
                 + (kh * ah - kv * av) * mix) / (2.0 * k)
        return k * rain_rate ** alpha

    def b_p618_losses(it, a):
        name = "p618PropagationLosses"
        if len(a) < 1 or not isinstance(a[0], StructArray):
            return call_orig(name, it, a, nout=3)
        opts = nv_pairs(name, a[1:]) if len(a) > 1 else {}
        if "rainrate" not in opts:
            return call_orig(name, it, a, nout=3)
        cfg = fields_of(name, a[0], "cfg")
        rain = scalar(name, opts["rainrate"], "RainRate")
        if rain < 0:
            err(name, "RainRate نامنفی است (D1)")
        h = scalar(name, opts["stationheight"],
                   "StationHeight") \
            if "stationheight" in opts else 0.0
        pl, _xpd, _tsky = call_orig(name, it, a, nout=3)
        d = dict(fields_of(name, pl, "pl"))
        el = fnum(cfg, "ElevationAngle")
        gamma = p838_gamma(
            fnum(cfg, "Frequency") / 1e9, el,
            fnum(cfg, "PolarizationTiltAngle", 0.0), rain)
        # slant path through a 1 km rain layer above the
        # station (stated approximation; P.839 rain-height
        # map absent, D1 pin)
        slant_km = 1.0 / max(math.sin(math.radians(el)),
                             0.05)
        ar = gamma * slant_km
        ag = fnum(d, "Ag")
        ac = fnum(d, "Ac")
        as_ = fnum(d, "As")
        at = ag + math.sqrt((ar + as_) ** 2 + ac ** 2)
        d["Ar"] = one(ar)
        d["At"] = one(at)
        d["GammaR"] = one(gamma)
        xpd = 40.0 - 10 * math.log10(max(at, 1e-6)) \
            - 0.5 * abs(fnum(cfg, "PolarizationTiltAngle",
                             0.0))
        tsky = 290.0 * (1 - 10 ** (-at / 10.0)) + 2.7
        return multi_out(it, [struct(d), one(xpd),
                              one(tsky)])

    override("p618PropagationLosses", b_p618_losses,
             "تلفات باران P.838 با RainRate (D1)")

    # ---------- D6: APSK 8 / 64 -------------------------
    def apsk_points(rings):
        pts = []
        for cnt, rad, ph0 in rings:
            for j in range(cnt):
                ph = ph0 + 2 * math.pi * j / cnt
                pts.append(rad * complex(math.cos(ph),
                                         math.sin(ph)))
        pts = np.array(pts, dtype=complex)
        pts /= math.sqrt(float(np.mean(np.abs(pts) ** 2)))
        return pts

    GAMMA8 = {"100/180": (5.32, 6.8),
              "104/180": (6.39, 8.0)}

    def apsk_new_constellation(name, M, std, code):
        if M == 8:
            if std != "s2x":
                err(name, "8APSK فقط در s2x است (D6)")
            g = GAMMA8.get(code or "100/180")
            if g is None:
                err(name, "codeIDF برای 8APSK یکی از "
                          "100/180 و 104/180 است (D6)")
            return apsk_points([
                (2, 1.0, math.pi / 2),
                (4, g[0], math.pi / 4),
                (2, g[1], 0.0)])
        if M == 64:
            if std != "s2x":
                err(name, "64APSK فقط در s2x است (D6)")
            return apsk_points([
                (4, 1.0, math.pi / 4),
                (12, 2.4, math.pi / 12),
                (20, 4.3, math.pi / 20),
                (28, 7.0, math.pi / 28)])
        err(name, "M در این هسته 8 و 16 و 32 و 64 است؛ "
                  "128/256 ساخته نشده است (D6)")

    def apsk_parse(name, a):
        if len(a) < 3:
            err(name, f"y = {name}(x,M,stdSuffix,codeIDF)")
        M = int(scalar(name, a[1], "M"))
        std = text_arg(name, a[2], "stdSuffix").lower()
        code = None
        rest = a[3:]
        if rest and text_of(rest[0]) is not None \
                and "/" in text_of(rest[0]):
            code = text_of(rest[0]).strip()
            rest = rest[1:]
        frame = "normal"
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() in (
                    "normal", "short"):
            frame = text_of(rest[0]).strip().lower()
            rest = rest[1:]
        opts = nv_pairs(name, rest) if rest else {}
        return M, std, code, frame, opts

    def apsk_check_combo(name, M, std, frame):
        if std not in ("s2", "s2x", "s2h", "sh"):
            err(name, "stdSuffix یکی از s2 و s2x و sh است")
        if std in ("s2h", "sh") and M != 16:
            err(name, "در SH فقط 16APSK است (D6)")
        if std == "s2" and M not in (16, 32):
            err(name, "در s2 فقط 16/32APSK است (D6)")
        if frame == "short" and M not in (16, 32):
            err(name, "در قاب کوتاه فقط 16/32APSK "
                      "است (D6)")

    def b_apsk_mod(it, a):
        name = "dvbsapskmod"
        if len(a) < 3:
            return call_orig(name, it, a)
        M, std, code, frame, opts = apsk_parse(name, a)
        apsk_check_combo(name, M, std, frame)
        if M in (16, 32):
            return call_orig(name, it, a)
        pts = apsk_new_constellation(name, M, std, code)
        x = mat(name, a[0], "x")
        if "inputtype" in opts and text_arg(
                name, opts["inputtype"],
                "InputType").lower() == "bit":
            k = int(round(math.log2(M)))
            bits = x.ravel().astype(int)
            if len(bits) % k or not np.all(
                    (bits == 0) | (bits == 1)):
                err(name, "x بیت‌های مضرب log2(M) است")
            idx = [int(sum(bits[i + j] << (k - 1 - j)
                           for j in range(k)))
                   for i in range(0, len(bits), k)]
            return pts[idx].reshape(-1, 1)
        idx = x.astype(int)
        if np.any(x != idx) or np.any(idx < 0) \
                or np.any(idx >= M):
            err(name, "x نمادهای صحیح در [0,M) است")
        return pts[idx]

    override("dvbsapskmod", b_apsk_mod,
             "8APSK و 64APSK در s2x (D6)")

    def b_apsk_demod(it, a):
        name = "dvbsapskdemod"
        if len(a) < 3:
            return call_orig(name, it, a)
        M, std, code, frame, opts = apsk_parse(name, a)
        apsk_check_combo(name, M, std, frame)
        if M in (16, 32):
            return call_orig(name, it, a)
        pts = apsk_new_constellation(name, M, std, code)
        y = mat(name, a[0], "y", cx=True)
        flat = y.ravel()
        idx = np.argmin(
            np.abs(flat[:, None] - pts[None, :]), axis=1)
        if "outputtype" in opts and text_arg(
                name, opts["outputtype"],
                "OutputType").lower() == "bit":
            k = int(round(math.log2(M)))
            bits = [(int(v) >> (k - 1 - j)) & 1
                    for v in idx for j in range(k)]
            return np.array(bits, dtype=float).reshape(-1, 1)
        return idx.astype(float).reshape(y.shape)

    override("dvbsapskdemod", b_apsk_demod,
             "دمدولاسیون 8APSK و 64APSK (D6)")

    # ---------- D5: DVB-S2/S2X defaults + waveform ------
    # MODCOD -> (modulation, code rate); ETSI EN 302 307-1
    MODCOD = {}
    for _i, _r in enumerate(
            ("1/4", "1/3", "2/5", "1/2", "3/5", "2/3",
             "3/4", "4/5", "5/6", "8/9", "9/10"), start=1):
        MODCOD[_i] = ("QPSK", _r)
    for _i, _r in enumerate(
            ("3/5", "2/3", "3/4", "5/6", "8/9", "9/10"),
            start=12):
        MODCOD[_i] = ("8PSK", _r)
    for _i, _r in enumerate(
            ("2/3", "3/4", "4/5", "5/6", "8/9", "9/10"),
            start=18):
        MODCOD[_i] = ("16APSK", _r)
    for _i, _r in enumerate(
            ("3/4", "4/5", "5/6", "8/9", "9/10"), start=24):
        MODCOD[_i] = ("32APSK", _r)
    BITS_PER_SYMBOL = {"QPSK": 2, "8PSK": 3,
                       "16APSK": 4, "32APSK": 5}

    def dvb_constellation(mod, code):
        if mod == "QPSK":
            return np.array(
                [complex(math.cos(math.pi / 4
                                  + k * math.pi / 2),
                         math.sin(math.pi / 4
                                  + k * math.pi / 2))
                 for k in range(4)])
        if mod == "8PSK":
            return np.array(
                [complex(math.cos(k * math.pi / 4),
                         math.sin(k * math.pi / 4))
                 for k in range(8)])
        gamma16 = {"2/3": 2.57, "3/4": 2.85, "4/5": 3.15,
                   "5/6": 3.45, "8/9": 3.95, "9/10": 4.20}
        gamma32 = {"3/4": (2.84, 5.27), "4/5": (3.15, 5.54),
                   "5/6": (3.45, 5.81), "8/9": (3.95, 6.42),
                   "9/10": (4.20, 6.68)}
        if mod == "16APSK":
            return apsk_points([
                (4, 1.0, math.pi / 4),
                (12, gamma16[code], math.pi / 12)])
        g = gamma32[code]
        return apsk_points([
            (4, 1.0, math.pi / 4),
            (12, g[0], math.pi / 12),
            (16, g[1], 0.0)])

    def rrc_waveform(symbols, sps, rolloff, span):
        n = len(symbols)
        up = np.zeros(n * sps, dtype=complex)
        up[::sps] = symbols
        t = np.arange(-span * sps, span * sps + 1) / sps
        taps = np.empty_like(t)
        for i, ti in enumerate(t):
            if abs(ti) < 1e-12:
                taps[i] = 1 - rolloff + 4 * rolloff / math.pi
            elif rolloff > 0 and abs(
                    abs(ti) - 1 / (4 * rolloff)) < 1e-12:
                taps[i] = (rolloff / math.sqrt(2)) * (
                    (1 + 2 / math.pi)
                    * math.sin(math.pi / (4 * rolloff))
                    + (1 - 2 / math.pi)
                    * math.cos(math.pi / (4 * rolloff)))
            else:
                taps[i] = (
                    math.sin(math.pi * ti * (1 - rolloff))
                    + 4 * rolloff * ti
                    * math.cos(math.pi * ti * (1 + rolloff))
                ) / (math.pi * ti
                     * (1 - (4 * rolloff * ti) ** 2))
        taps /= math.sqrt(float(np.sum(taps ** 2)) / sps)
        full = np.convolve(up, taps)
        start = span * sps
        return full[start:start + n * sps].reshape(-1, 1)

    def dvb_waveform(name, d, args):
        if len(args) != 1:
            err(name, "w = g(bits)")
        bits_in = mat(name, args[0], "bits").ravel()
        if not np.all((bits_in == 0) | (bits_in == 1)):
            err(name, "ورودی بیت‌های ۰/۱ است (D5)")
        modcod = int(fnum(d, "MODCOD", 1))
        if modcod not in MODCOD:
            err(name, "MODCOD در [1,28] است (D5)")
        mod, code = MODCOD[modcod]
        eta = BITS_PER_SYMBOL[mod]
        frame = str(ftext(d, "FECFrame", "normal")).lower()
        fec_bits = 16200 if frame == "short" else 64800
        nsym = fec_bits // eta
        need = nsym * eta
        bits = np.zeros(need, dtype=int)
        take = min(len(bits_in), need)
        bits[:take] = bits_in[:take].astype(int)
        idx = [int(sum(bits[i + j] << (eta - 1 - j)
                       for j in range(eta)))
               for i in range(0, need, eta)]
        pts = dvb_constellation(mod, code)
        symbols = pts[idx]
        sps = int(fnum(d, "SamplesPerSymbol", 4))
        rolloff = fnum(d, "RolloffFactor", 0.35)
        span = int(fnum(d, "FilterSpanInSymbols", 10))
        return rrc_waveform(symbols, sps, rolloff, span)

    def b_dvbs2(it, a):
        name = "dvbs2WaveformGenerator"
        kept, taken = strip_nv(
            name, a, {"fecframe", "streamformat"})
        g = call_orig(name, it, kept)
        d = fields_of(name, g, "g")
        o = nv_pairs(name, kept) if kept else {}
        if "modcod" not in o:
            d["MODCOD"] = one(1.0)
        if "dfl" not in o:
            d["DFL"] = one(15928.0)
        d["FECFrame"] = text_arg(
            name, taken["fecframe"], "FECFrame") \
            if "fecframe" in taken else "normal"
        d["StreamFormat"] = text_arg(
            name, taken["streamformat"], "StreamFormat") \
            if "streamformat" in taken else "TS"
        d["WaveformGeneratorType"] = "dvbs2"
        return struct(d)

    override("dvbs2WaveformGenerator", b_dvbs2,
             "پیش‌فرض MODCOD=1 و DFL=15928 و تولید "
             "موج قاب FEC (D5)")

    def b_dvbs2x(it, a):
        name = "dvbs2xWaveformGenerator"
        kept, taken = strip_nv(
            name, a, {"fecframe", "streamformat",
                      "decimalcode", "plsdecimalcode",
                      "modcod"})
        g = call_orig(name, it, kept)
        d = fields_of(name, g, "g")
        o = nv_pairs(name, kept) if kept else {}
        if "dfl" not in o:
            d["DFL"] = one(18448.0)
        d["DecimalCode"] = scalar(
            name, taken["decimalcode"], "DecimalCode") \
            if "decimalcode" in taken else 132.0
        d["MODCOD"] = scalar(name, taken["modcod"],
                             "MODCOD") \
            if "modcod" in taken else 1.0
        d["FECFrame"] = text_arg(
            name, taken["fecframe"], "FECFrame") \
            if "fecframe" in taken else "normal"
        d["WaveformGeneratorType"] = "dvbs2x"
        return struct(d)

    override("dvbs2xWaveformGenerator", b_dvbs2x,
             "پیش‌فرض DFL=18448 و تولید موج (D5)")

    PREV_STRUCT_CALL = getattr(_mr, "_STRUCT_CALL_HOOK",
                               None)

    def struct_call_hook(it, obj):
        if isinstance(obj, StructArray) \
                and obj.shape == (1, 1):
            d = obj.data[0][0]
            kind = ftext(d, "WaveformGeneratorType", None)
            if kind in ("dvbs2", "dvbs2x"):
                def evaluator(args):
                    return dvb_waveform(
                        "dvbs2WaveformGenerator"
                        if kind == "dvbs2"
                        else "dvbs2xWaveformGenerator",
                        d, args)
                return evaluator
        if PREV_STRUCT_CALL is not None:
            return PREV_STRUCT_CALL(it, obj)
        return None

    _mr._STRUCT_CALL_HOOK = struct_call_hook

    return S
