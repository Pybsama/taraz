"""گام ۶۴۶ — هستهٔ محاسباتی Satellite Communications Toolbox.

۲۴ نام مستند و غایب در آغاز لاین (builtin=5106):
satelliteScenario و satellite و groundStation و states و
aer و access و accessStatus و accessIntervals و
accessPercentage و conicalSensor و gimbal و transmitter و
receiver و link و ebno و p618Config و
p618PropagationLosses و p618SiteDiversityOutage و
satelliteCNRConfig و satelliteCNR و dvbs2WaveformGenerator و
dvbs2xWaveformGenerator و dvbsapskmod و dvbsapskdemod.
قراردادها از صفحه‌های رسمی MathWorks؛ انحراف‌ها D1 تا D8
در fuzz646-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود. زمان‌ها ثانیه از
آغاز سناریو‌اند (نه datetime) و اشیا ساختارند.
"""
import math

MU = 3.986004418e14        # m^3/s^2, WGS84 GM
RE = 6378137.0             # m, WGS84 semi-major axis
FLAT = 1.0 / 298.257223563
OMEGA = 7.2921150e-5       # rad/s Earth rotation
CLIGHT = 299792458.0
KB = 1.380649e-23


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]
    multi_out = H["multi_out"]
    cat = "Satellite Communications"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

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
        t = text_of(v)
        if t is not None:
            return default
        a = np.asarray(as_array(v), dtype=float)
        return float(a.ravel()[0]) if a.size else default

    def ftext(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        t = text_of(v)
        return t.strip() if t is not None else default

    def nv_pairs(name, args):
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    def make_cfg(name, defaults, args):
        d = dict(defaults)
        canon = {k.lower(): k for k in defaults}
        for k, v in nv_pairs(name, args).items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    def apply_nv(name, d, args):
        canon = {k.lower(): k for k in d}
        for k, v in nv_pairs(name, args).items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return d

    # ---------- orbital mechanics (two-body Kepler) ----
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

    def sat_elements(name, sat):
        d = fields_of(name, sat, "sat")
        keys = ("SemiMajorAxis", "Eccentricity",
                "Inclination", "RAAN",
                "ArgumentOfPeriapsis", "TrueAnomaly")
        if any(k not in d for k in keys):
            err(name, "sat ماهوارهٔ satellite است")
        return d, [fnum(d, k) for k in keys]

    def propagate(elem, t):
        """ECI position/velocity at time t (s from epoch)."""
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

    def look_angles(gs_d, sat_elem, t):
        """Azimuth/elevation/range (deg,deg,m) gs -> sat."""
        r_eci, v_eci = propagate(sat_elem, t)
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
        el = math.degrees(math.asin(up / rng))
        # range rate from ECI relative velocity
        v_ecef = eci_to_ecef(v_eci, t) - np.cross(
            np.array([0, 0, OMEGA]), r_ecef)
        rr = float(np.dot(d, v_ecef) / rng)
        return az, el, rng, rr

    def times_of(name, args, default):
        if not args:
            return list(default)
        a = mat(name, args[0], "time").ravel()
        if not np.all(np.isfinite(a)):
            err(name, "time متناهی است")
        return [float(x) for x in a]

    def scenario_times(d):
        start = fnum(d, "StartTime", 0.0)
        stop = fnum(d, "StopTime", 0.0)
        step = fnum(d, "SampleTime", 60.0)
        if step <= 0 or stop < start:
            return [start]
        n = int(math.floor((stop - start) / step + 1e-9))
        return [start + i * step for i in range(n + 1)]

    # ---------- scenario objects ------------------------
    def b_scenario(it, a):
        name = "satelliteScenario"
        d = {"StartTime": 0.0, "StopTime": 0.0,
             "SampleTime": 60.0, "AutoSimulate": 1.0}
        if len(a) == 3:
            d["StartTime"] = scalar(name, a[0], "startTime")
            d["StopTime"] = scalar(name, a[1], "stopTime")
            d["SampleTime"] = scalar(name, a[2], "sampleTime")
        elif a:
            # name-value form
            apply_nv(name, d, a)
            for k in d:
                if not isinstance(d[k], (int, float)):
                    d[k] = scalar(name, d[k], k)
        if d["SampleTime"] <= 0:
            err(name, "SampleTime مثبت است")
        return struct(d)

    def b_satellite(it, a):
        name = "satellite"
        if len(a) < 7:
            err(name, "sat = satellite(sc,a,e,i,RAAN,"
                      "argp,nu) با عناصر کپلری")
        sc = fields_of(name, a[0], "sc")
        vals = [scalar(name, x, k) for x, k in zip(
            a[1:7], ("semiMajorAxis", "eccentricity",
                     "inclination", "RAAN",
                     "argumentOfPeriapsis", "trueAnomaly"))]
        if vals[0] <= 0 or not (0 <= vals[1] < 1):
            err(name, "a مثبت و e در [0,1) است")
        d = {"SemiMajorAxis": vals[0],
             "Eccentricity": vals[1],
             "Inclination": vals[2], "RAAN": vals[3],
             "ArgumentOfPeriapsis": vals[4],
             "TrueAnomaly": vals[5],
             "Period": 2 * math.pi *
             math.sqrt(vals[0] ** 3 / MU),
             "StartTime": fnum(sc, "StartTime", 0.0),
             "StopTime": fnum(sc, "StopTime", 0.0),
             "SampleTime": fnum(sc, "SampleTime", 60.0)}
        apply_nv(name, d, a[7:])
        return struct(d)

    def b_ground_station(it, a):
        name = "groundStation"
        if not a:
            err(name, "gs = groundStation(sc,lat,lon)")
        sc = fields_of(name, a[0], "sc")
        # documented defaults: Natick, MA
        d = {"Latitude": 42.3001, "Longitude": -71.3504,
             "Altitude": 0.0, "MinElevationAngle": 0.0,
             "StartTime": fnum(sc, "StartTime", 0.0),
             "StopTime": fnum(sc, "StopTime", 0.0),
             "SampleTime": fnum(sc, "SampleTime", 60.0)}
        rest = a[1:]
        if len(rest) >= 2 and text_of(rest[0]) is None:
            d["Latitude"] = scalar(name, rest[0], "lat")
            d["Longitude"] = scalar(name, rest[1], "lon")
            rest = rest[2:]
        apply_nv(name, d, rest)
        for k in ("Latitude", "Longitude", "Altitude",
                  "MinElevationAngle"):
            if not isinstance(d[k], (int, float)):
                d[k] = scalar(name, d[k], k)
        if not (-90 <= d["Latitude"] <= 90):
            err(name, "Latitude در [-90,90] است")
        return struct(d)

    def b_states(it, a):
        name = "states"
        if not a:
            err(name, "[pos,vel] = states(sat,time)")
        d, elem = sat_elements(name, a[0])
        ts = times_of(name, a[1:], scenario_times(d))
        pos = np.zeros((3, len(ts)))
        vel = np.zeros((3, len(ts)))
        for j, t in enumerate(ts):
            pos[:, j], vel[:, j] = propagate(elem, t)
        return multi_out(it, [pos, vel])

    def b_aer(it, a):
        name = "aer"
        if len(a) < 2:
            err(name, "[az,el,range] = aer(gs,sat,time)")
        gs = fields_of(name, a[0], "gs")
        _, elem = sat_elements(name, a[1])
        ts = times_of(name, a[2:], scenario_times(gs))
        az = np.zeros((1, len(ts)))
        el = np.zeros((1, len(ts)))
        rg = np.zeros((1, len(ts)))
        for j, t in enumerate(ts):
            az[0, j], el[0, j], rg[0, j], _ = \
                look_angles(gs, elem, t)
        return multi_out(it, [az, el, rg])

    def access_pair(name, a):
        if len(a) != 2:
            err(name, "acc = access(asset1,asset2)")
        d1 = fields_of(name, a[0], "asset1")
        d2 = fields_of(name, a[1], "asset2")
        return d1, d2

    def is_sat(d):
        return "SemiMajorAxis" in d

    def access_at(d1, d2, t):
        if is_sat(d1) and not is_sat(d2):
            d1, d2 = d2, d1
        if not is_sat(d1) and is_sat(d2):
            _, elem = None, [fnum(d2, k) for k in (
                "SemiMajorAxis", "Eccentricity",
                "Inclination", "RAAN",
                "ArgumentOfPeriapsis", "TrueAnomaly")]
            _, el, _, _ = look_angles(d1, elem, t)
            return el >= fnum(d1, "MinElevationAngle", 0.0)
        if is_sat(d1) and is_sat(d2):
            e1 = [fnum(d1, k) for k in (
                "SemiMajorAxis", "Eccentricity",
                "Inclination", "RAAN",
                "ArgumentOfPeriapsis", "TrueAnomaly")]
            e2 = [fnum(d2, k) for k in (
                "SemiMajorAxis", "Eccentricity",
                "Inclination", "RAAN",
                "ArgumentOfPeriapsis", "TrueAnomaly")]
            r1, _ = propagate(e1, t)
            r2, _ = propagate(e2, t)
            seg = r2 - r1
            u = -np.dot(r1, seg) / np.dot(seg, seg)
            u = min(1.0, max(0.0, u))
            return float(np.linalg.norm(r1 + u * seg)) > RE
        return True

    def b_access(it, a):
        name = "access"
        d1, d2 = access_pair(name, a)
        out = {}
        for pre, d in (("A", d1), ("B", d2)):
            for k, v in d.items():
                out[pre + k] = v
        return struct(out)

    def access_unpack(name, acc):
        d = fields_of(name, acc, "acc")
        d1 = {k[1:]: v for k, v in d.items()
              if k.startswith("A")}
        d2 = {k[1:]: v for k, v in d.items()
              if k.startswith("B")}
        if not d1 or not d2:
            err(name, "acc خروجی access است")
        return d1, d2

    def b_access_status(it, a):
        name = "accessStatus"
        if not a:
            err(name, "s = accessStatus(acc,time)")
        d1, d2 = access_unpack(name, a[0])
        ts = times_of(name, a[1:], scenario_times(d1))
        return np.array([[1.0 if access_at(d1, d2, t)
                          else 0.0 for t in ts]])

    def b_access_intervals(it, a):
        name = "accessIntervals"
        if not a:
            err(name, "iv = accessIntervals(acc,time)")
        d1, d2 = access_unpack(name, a[0])
        ts = times_of(name, a[1:], scenario_times(d1))
        st = [access_at(d1, d2, t) for t in ts]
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

    def b_access_percentage(it, a):
        name = "accessPercentage"
        if not a:
            err(name, "p = accessPercentage(acc,time)")
        d1, d2 = access_unpack(name, a[0])
        ts = times_of(name, a[1:], scenario_times(d1))
        if not ts:
            return one(0.0)
        hits = sum(1 for t in ts if access_at(d1, d2, t))
        return one(100.0 * hits / len(ts))

    def b_conical_sensor(it, a):
        name = "conicalSensor"
        if not a:
            err(name, "cs = conicalSensor(parent,...)")
        parent = fields_of(name, a[0], "parent")
        d = {"MaxViewAngle": 60.0}
        for k, v in parent.items():
            d["Parent" + k] = v
        apply_nv(name, d, a[1:])
        if not isinstance(d["MaxViewAngle"], (int, float)):
            d["MaxViewAngle"] = scalar(
                name, d["MaxViewAngle"], "MaxViewAngle")
        return struct(d)

    def b_gimbal(it, a):
        name = "gimbal"
        if not a:
            err(name, "g = gimbal(parent,...)")
        parent = fields_of(name, a[0], "parent")
        d = {"MountingAngles": np.zeros((3, 1)),
             "MountingLocation": np.zeros((3, 1))}
        for k, v in parent.items():
            d[k] = v
        apply_nv(name, d, a[1:])
        return struct(d)

    # ---------- link budget -----------------------------
    def b_transmitter(it, a):
        name = "transmitter"
        if not a:
            err(name, "tx = transmitter(parent,...)")
        parent = fields_of(name, a[0], "parent")
        d = {"Frequency": 2.5e9, "Power": 10.0,
             "BitRate": 1.0, "SystemLoss": 0.0,
             "Gain": 0.0}
        for k, v in parent.items():
            d["Parent" + k] = v
        apply_nv(name, d, a[1:])
        for k in ("Frequency", "Power", "BitRate",
                  "SystemLoss", "Gain"):
            if not isinstance(d[k], (int, float)):
                d[k] = scalar(name, d[k], k)
        return struct(d)

    def b_receiver(it, a):
        name = "receiver"
        if not a:
            err(name, "rx = receiver(parent,...)")
        parent = fields_of(name, a[0], "parent")
        d = {"GainToNoiseTemperatureRatio": 0.0,
             "RequiredEbNo": 10.0, "SystemLoss": 0.0,
             "PreReceiverLoss": 0.0}
        for k, v in parent.items():
            d["Parent" + k] = v
        apply_nv(name, d, a[1:])
        for k in ("GainToNoiseTemperatureRatio",
                  "RequiredEbNo", "SystemLoss",
                  "PreReceiverLoss"):
            if not isinstance(d[k], (int, float)):
                d[k] = scalar(name, d[k], k)
        return struct(d)

    def b_link(it, a):
        name = "link"
        if len(a) != 2:
            err(name, "lnk = link(tx,rx)")
        tx = fields_of(name, a[0], "tx")
        rx = fields_of(name, a[1], "rx")
        out = {}
        for k, v in tx.items():
            out["Tx" + k] = v
        for k, v in rx.items():
            out["Rx" + k] = v
        return struct(out)

    def fspl_db(dist_m, freq_hz):
        return 20 * math.log10(
            4 * math.pi * dist_m * freq_hz / CLIGHT)

    def b_ebno(it, a):
        name = "ebno"
        if not a:
            err(name, "[e,t] = ebno(lnk,time)")
        d = fields_of(name, a[0], "lnk")
        tx = {k[2:]: v for k, v in d.items()
              if k.startswith("Tx")}
        rx = {k[2:]: v for k, v in d.items()
              if k.startswith("Rx")}
        if "Frequency" not in tx:
            err(name, "lnk خروجی link است")
        # locate satellite element set and ground station
        sat_d = gs_d = None
        for pre, dd in (("TxParent", tx), ("RxParent", rx)):
            sub = {k[len("Parent"):]: v
                   for k, v in dd.items()
                   if k.startswith("Parent")}
            if "SemiMajorAxis" in sub:
                sat_d = sub
            elif "Latitude" in sub:
                gs_d = sub
        if sat_d is None or gs_d is None:
            err(name, "لینک ماهواره-ایستگاه زمینی لازم است")
        elem = [fnum(sat_d, k) for k in (
            "SemiMajorAxis", "Eccentricity", "Inclination",
            "RAAN", "ArgumentOfPeriapsis", "TrueAnomaly")]
        ts = times_of(name, a[1:], scenario_times(sat_d))
        eirp = fnum(tx, "Power") + fnum(tx, "Gain", 0.0) \
            - fnum(tx, "SystemLoss", 0.0)
        out = np.zeros((1, len(ts)))
        for j, t in enumerate(ts):
            _, el, rng, _ = look_angles(gs_d, elem, t)
            if el < fnum(gs_d, "MinElevationAngle", 0.0):
                out[0, j] = -np.inf
                continue
            cn0 = eirp - fspl_db(rng, fnum(tx, "Frequency")) \
                + fnum(rx, "GainToNoiseTemperatureRatio") \
                - 10 * math.log10(KB) \
                - fnum(rx, "SystemLoss", 0.0)
            out[0, j] = cn0 - 10 * math.log10(
                fnum(tx, "BitRate") * 1e6)
        return multi_out(it, [out, np.array([ts],
                                           dtype=float)])

    # ---------- P.618 (approximate; ITU maps absent) ----
    P618_DEFAULTS = {
        "Frequency": 14.25e9, "ElevationAngle": 31.0769,
        "Latitude": 51.5, "Longitude": -0.14,
        "GasAnnualExceedance": 1.0,
        "CloudAnnualExceedance": 1.0,
        "RainAnnualExceedance": 1.0,
        "ScintillationAnnualExceedance": 1.0,
        "TotalAnnualExceedance": 1.0,
        "PolarizationTiltAngle": 0.0,
        "AntennaDiameter": 1.0, "AntennaEfficiency": 0.5}

    def b_p618_config(it, a):
        return make_cfg("p618Config",
                        dict(P618_DEFAULTS), a)

    def p618_losses(cfg, rain_rate=None, station_h=0.0):
        f_ghz = fnum(cfg, "Frequency") / 1e9
        el = math.radians(fnum(cfg, "ElevationAngle"))
        slant = 1.0 / max(math.sin(el), 0.05)
        # clear-sky gaseous zenith approx (dB), rising
        # toward the 22 GHz water line and 60 GHz O2 band
        zen_gas = 0.05 + 0.10 * math.exp(
            -((f_ghz - 22.2) / 6.0) ** 2) \
            + 0.002 * f_ghz
        ag = zen_gas * slant
        ac = 0.02 * (f_ghz / 10.0) ** 1.5 * slant
        if rain_rate is None:
            # nominal exceedance-scaled rain term
            p = fnum(cfg, "RainAnnualExceedance", 1.0)
            ar = 0.5 * (f_ghz / 14.25) ** 1.8 \
                * (1.0 / max(p, 0.001)) ** 0.25 * slant
        else:
            k = 0.01 * (f_ghz / 10.0) ** 1.5
            ar = k * rain_rate ** 1.1 * 3.0 * slant \
                * math.exp(-station_h)
        as_ = 0.05 * (f_ghz / 10.0) ** (7.0 / 12.0) \
            * slant ** 1.2
        at = ag + math.sqrt((ar + as_) ** 2 + ac ** 2)
        xpd = 40.0 - 10 * math.log10(max(at, 1e-6)) \
            - 0.5 * abs(fnum(cfg, "PolarizationTiltAngle",
                             0.0))
        tsky = 290.0 * (1 - 10 ** (-at / 10.0)) + 2.7
        return ag, ac, ar, as_, at, xpd, tsky

    def b_p618_losses(it, a):
        name = "p618PropagationLosses"
        if not a:
            err(name, "[pl,xpd,tsky] = "
                      "p618PropagationLosses(cfg)")
        cfg = fields_of(name, a[0], "cfg")
        opts = nv_pairs(name, a[1:])
        rain = scalar(name, opts["rainrate"], "RainRate") \
            if "rainrate" in opts else None
        h = scalar(name, opts["stationheight"],
                   "StationHeight") \
            if "stationheight" in opts else 0.0
        ag, ac, ar, as_, at, xpd, tsky = p618_losses(
            cfg, rain, h)
        pl = struct({"Ag": ag, "Ac": ac, "Ar": ar,
                     "As": as_, "At": at})
        return multi_out(it, [pl, one(xpd), one(tsky)])

    def b_p618_diversity(it, a):
        name = "p618SiteDiversityOutage"
        if len(a) < 2:
            err(name, "p = p618SiteDiversityOutage"
                      "(cfg1,cfg2)")
        ps = []
        for v in a:
            cfg = fields_of(name, v, "cfg")
            ps.append(fnum(cfg, "TotalAnnualExceedance",
                           1.0) / 100.0)
        joint = 1.0
        for p in ps:
            joint *= p
        return one(joint)

    # ---------- satellite CNR (documented formulas) -----
    CNR_DEFAULTS = {
        "TransmitterPower": 10.0,
        "TransmitterSystemLoss": 0.0,
        "TransmitterAntennaGain": 10.0,
        "Distance": 3786.0, "Frequency": 14.0,
        "MiscellaneousLoss": 0.0,
        "GainToNoiseTemperatureRatio": 0.0,
        "ReceiverSystemLoss": 0.0, "BitRate": 10.0,
        "SymbolRate": 10.0, "Bandwidth": 6.0}

    def b_cnr_config(it, a):
        return make_cfg("satelliteCNRConfig",
                        dict(CNR_DEFAULTS), a)

    def b_cnr(it, a):
        name = "satelliteCNR"
        if len(a) != 1:
            err(name, "[cn,info] = satelliteCNR(cfg)")
        cfg = fields_of(name, a[0], "cfg")
        g = lambda k: fnum(cfg, k, CNR_DEFAULTS[k])
        eirp = g("TransmitterPower") \
            - g("TransmitterSystemLoss") \
            + g("TransmitterAntennaGain")
        fspl = 20 * math.log10(
            4 * math.pi * g("Distance") * 1e3
            * g("Frequency") * 1e9 / CLIGHT)
        rip = eirp - fspl - g("MiscellaneousLoss")
        cn0 = rip + g("GainToNoiseTemperatureRatio") \
            - 10 * math.log10(KB) \
            - g("ReceiverSystemLoss")
        ebno = cn0 - 10 * math.log10(g("BitRate")) - 60
        esno = cn0 - 10 * math.log10(g("SymbolRate")) - 60
        cn = cn0 - 10 * math.log10(g("Bandwidth")) - 60
        info = struct({
            "TransmitterEIRP": eirp, "FSPL": fspl,
            "ReceivedIsotropicPower": rip,
            "CarrierToNoiseDensityRatio": cn0,
            "ReceivedEbNo": ebno, "ReceivedEsNo": esno})
        return multi_out(it, [one(cn), info])

    # ---------- DVB-S2 / APSK ---------------------------
    def b_dvbs2(it, a):
        d = {"NumInputStreams": 1.0, "MODCOD": 18.0,
             "DFL": 42960.0, "HasPilots": 0.0,
             "RolloffFactor": 0.35,
             "FilterSpanInSymbols": 10.0,
             "SamplesPerSymbol": 4.0}
        apply_nv("dvbs2WaveformGenerator", d, a)
        return struct(d)

    def b_dvbs2x(it, a):
        d = {"NumInputStreams": 1.0, "DFL": 42960.0,
             "HasPilots": 0.0, "RolloffFactor": 0.35,
             "FilterSpanInSymbols": 10.0,
             "SamplesPerSymbol": 4.0}
        apply_nv("dvbs2xWaveformGenerator", d, a)
        return struct(d)

    # ring radius ratios (ETSI EN 302 307-1 tables)
    GAMMA16 = {"2/3": 2.57, "3/4": 2.85, "4/5": 3.15,
               "5/6": 3.45, "8/9": 3.95, "9/10": 4.20}
    GAMMA32 = {"3/4": (2.84, 5.27), "4/5": (3.15, 5.54),
               "5/6": (3.45, 5.81), "8/9": (3.95, 6.42),
               "9/10": (4.20, 6.68)}

    def apsk_constellation(name, M, std, code):
        if std not in ("s2", "s2x", "s2h", "sh"):
            err(name, "stdSuffix یکی از s2 و s2x و s2h است")
        if M == 16:
            gamma = GAMMA16.get(code or "3/4")
            if gamma is None:
                err(name, "codeIDF برای 16APSK نامعتبر است")
            rings = [(4, 1.0, math.pi / 4),
                     (12, gamma, math.pi / 12)]
        elif M == 32:
            g = GAMMA32.get(code or "3/4")
            if g is None:
                err(name, "codeIDF برای 32APSK نامعتبر است")
            rings = [(4, 1.0, math.pi / 4),
                     (12, g[0], math.pi / 12),
                     (16, g[1], 0.0)]
        else:
            err(name, "M در این هسته 16 یا 32 است")
        pts = []
        for cnt, rad, ph0 in rings:
            for j in range(cnt):
                ph = ph0 + 2 * math.pi * j / cnt
                pts.append(rad * complex(math.cos(ph),
                                         math.sin(ph)))
        pts = np.array(pts, dtype=complex)
        pts /= math.sqrt(float(np.mean(np.abs(pts) ** 2)))
        return pts

    def apsk_args(name, a, first):
        if len(a) < first + 2:
            err(name, f"y = {name}(x,M,stdSuffix,codeIDF)")
        M = int(scalar(name, a[first], "M"))
        std = text_arg(name, a[first + 1],
                       "stdSuffix").lower()
        code = None
        rest = a[first + 2:]
        if rest and text_of(rest[0]) is not None and \
                "/" in text_of(rest[0]):
            code = text_of(rest[0]).strip()
            rest = rest[1:]
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip().lower() in (
                    "normal", "short"):
            rest = rest[1:]
        opts = nv_pairs(name, rest) if rest else {}
        return M, std, code, opts

    def b_apsk_mod(it, a):
        name = "dvbsapskmod"
        if not a:
            err(name, "y = dvbsapskmod(x,M,stdSuffix)")
        M, std, code, opts = apsk_args(name, a, 1)
        pts = apsk_constellation(name, M, std, code)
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

    def b_apsk_demod(it, a):
        name = "dvbsapskdemod"
        if not a:
            err(name, "z = dvbsapskdemod(y,M,stdSuffix)")
        M, std, code, opts = apsk_args(name, a, 1)
        pts = apsk_constellation(name, M, std, code)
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

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("satelliteScenario", b_scenario,
        "sc = satelliteScenario(start,stop,sample)\n"
        "سناریوی ماهواره‌ای (زمان‌ها ثانیه).\n"
        "مثال: c=satelliteScenario(); s=c.SampleTime",
        (-1, 1))
    reg("satellite", b_satellite,
        "sat = satellite(sc,a,e,i,RAAN,argp,nu)\n"
        "ماهواره با عناصر کپلری (متر و درجه).\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,10000000,0.01,0,0,0,0); "
        "s=sat.Period", (-1, 1))
    reg("groundStation", b_ground_station,
        "gs = groundStation(sc,lat,lon)\n"
        "ایستگاه زمینی؛ پیش‌فرض Natick.\n"
        "مثال: sc=satelliteScenario(); "
        "gs=groundStation(sc); s=gs.Latitude", (-1, 1))
    reg("states", b_states,
        "[pos,vel] = states(sat,time)\n"
        "موقعیت و سرعت ECI با انتشار کپلری.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "[p,v]=states(sat,0); s=p(1)", (-1, -1))
    reg("aer", b_aer,
        "[az,el,range] = aer(gs,sat,time)\n"
        "زاویهٔ سمت و ارتفاع و برد.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); [az,el,r]=aer(gs,sat,0); "
        "s=el", (-1, -1))
    reg("access", b_access,
        "acc = access(asset1,asset2)\nتحلیل دسترسی.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); "
        "s=accessStatus(access(gs,sat),0)", (2, 1))
    reg("accessStatus", b_access_status,
        "s = accessStatus(acc,time)\nوضعیت دسترسی.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); "
        "s=accessStatus(access(gs,sat),0)", (-1, 1))
    reg("accessIntervals", b_access_intervals,
        "iv = accessIntervals(acc,time)\nبازه‌های دسترسی.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); "
        "iv=accessIntervals(access(gs,sat),[0 60]); "
        "s=iv(1,1)", (-1, 1))
    reg("accessPercentage", b_access_percentage,
        "p = accessPercentage(acc,time)\nدرصد دسترسی.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); "
        "s=accessPercentage(access(gs,sat),[0 60])",
        (-1, 1))
    reg("conicalSensor", b_conical_sensor,
        "cs = conicalSensor(parent,'MaxViewAngle',deg)\n"
        "حسگر مخروطی.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "cs=conicalSensor(sat,'MaxViewAngle',90); "
        "s=cs.MaxViewAngle", (-1, 1))
    reg("gimbal", b_gimbal,
        "g = gimbal(parent)\nگیمبال نصب.\n"
        "مثال: sc=satelliteScenario(); "
        "gs=groundStation(sc,0,0); g=gimbal(gs); "
        "s=g.Latitude", (-1, 1))
    reg("transmitter", b_transmitter,
        "tx = transmitter(parent,'Frequency',f,"
        "'Power',dBW,'BitRate',Mbps)\nفرستنده.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "tx=transmitter(sat); s=tx.Frequency", (-1, 1))
    reg("receiver", b_receiver,
        "rx = receiver(parent,"
        "'GainToNoiseTemperatureRatio',gt)\nگیرنده.\n"
        "مثال: sc=satelliteScenario(); "
        "gs=groundStation(sc,0,0); rx=receiver(gs); "
        "s=rx.RequiredEbNo", (-1, 1))
    reg("link", b_link,
        "lnk = link(tx,rx)\nتحلیل لینک.\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); "
        "[e,t]=ebno(link(transmitter(sat),receiver(gs)),0); "
        "s=e", (2, 1))
    reg("ebno", b_ebno,
        "[e,t] = ebno(lnk,time)\nEb/No در گیرنده (dB).\n"
        "مثال: sc=satelliteScenario(); "
        "sat=satellite(sc,7000000,0,0,0,0,0); "
        "gs=groundStation(sc,0,0); "
        "[e,t]=ebno(link(transmitter(sat),receiver(gs)),0); "
        "s=e", (-1, -1))
    reg("p618Config", b_p618_config,
        "cfg = p618Config(Name,Value)\nپیکربندی P.618.\n"
        "مثال: c=p618Config(); s=c.Frequency", (-1, 1))
    reg("p618PropagationLosses", b_p618_losses,
        "[pl,xpd,tsky] = p618PropagationLosses(cfg)\n"
        "تلفات انتشار زمین-فضا (تقریبی؛ نقشهٔ ITU نیست).\n"
        "مثال: [pl,x,ts]=p618PropagationLosses"
        "(p618Config()); s=pl.At", (-1, -1))
    reg("p618SiteDiversityOutage", b_p618_diversity,
        "p = p618SiteDiversityOutage(cfg1,cfg2)\n"
        "احتمال قطعی تنوع مکانی (تقریبی).\n"
        "مثال: s=p618SiteDiversityOutage(p618Config(),"
        "p618Config())", (-1, 1))
    reg("satelliteCNRConfig", b_cnr_config,
        "cfg = satelliteCNRConfig(Name,Value)\n"
        "پیکربندی بودجهٔ لینک CNR.\n"
        "مثال: c=satelliteCNRConfig(); s=c.Distance",
        (-1, 1))
    reg("satelliteCNR", b_cnr,
        "[cn,info] = satelliteCNR(cfg)\n"
        "نسبت حامل به نویز بودجهٔ لینک.\n"
        "مثال: [cn,info]=satelliteCNR"
        "(satelliteCNRConfig()); s=cn", (1, -1))
    reg("dvbs2WaveformGenerator", b_dvbs2,
        "g = dvbs2WaveformGenerator(Name,Value)\n"
        "پیکربندی مولد موج DVB-S2.\n"
        "مثال: g=dvbs2WaveformGenerator(); "
        "s=g.RolloffFactor", (-1, 1))
    reg("dvbs2xWaveformGenerator", b_dvbs2x,
        "g = dvbs2xWaveformGenerator(Name,Value)\n"
        "پیکربندی مولد موج DVB-S2X.\n"
        "مثال: g=dvbs2xWaveformGenerator(); "
        "s=g.SamplesPerSymbol", (-1, 1))
    reg("dvbsapskmod", b_apsk_mod,
        "y = dvbsapskmod(x,M,stdSuffix,codeIDF)\n"
        "مدولاسیون APSK استاندارد DVB.\n"
        "مثال: s=abs(dvbsapskmod(0,16,'s2'))", (-1, 1))
    reg("dvbsapskdemod", b_apsk_demod,
        "z = dvbsapskdemod(y,M,stdSuffix,codeIDF)\n"
        "دمدولاسیون APSK استاندارد DVB.\n"
        "مثال: s=dvbsapskdemod(dvbsapskmod(3,16,'s2'),"
        "16,'s2')", (-1, 1))
    return S
