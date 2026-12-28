"""گام ۷۰۲ — هستهٔ Radar Toolbox (لاین ۲).

در PHASES-fa.md عبارت Radar Toolbox صفر بار آمده است؛
بخش‌هایی از رادار پیش‌تر در گام‌های ۴۷۰/۴۷۳/۶۲۶ ساخته
شده بود (radareqpow/radareqrng/radareqsnr و albersheim و
مانند آن) و این فایل ماندهٔ مستند را می‌بندد. در آغاز لاین
شمار builtinها ۵۵۱۷ بود و غیبت هر ۲۴ نام زیر پیش از ساخت
در برابر mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ این فایل
دقیقاً ۲۴ است. قراردادها از فهرست رسمی MathWorks Radar
Toolbox (https://www.mathworks.com/add-ons/RA/) و صفحات
رسمی هر تابع خوانده شد: معادلهٔ SAR
(radareqsarsnr/radareqsarpow/radareqsarrng، مثال‌های مستند
34.5704 و 17.4555 و 205.6978 km)، معادلهٔ جست‌وجو
(radareqsearchsnr/radareqsearchrng/radareqsearchpap با
مخرج 4π و مثال‌های 13.8182 و 80.7673 km و 2.3689e4)،
solidangle (مثال 0.3925/0.1792/0.8236)، sarazgain (مثال
31.8103)، هندسهٔ SAR از مثال رسمی Airborne SAR System
Design (sarlen و sarazres و sarbeamwidth و sarinttime و
sarintang و sarchirprate و sarpointdopbw و sarscenedopbw
و sarbeamcompratio و sarprf و sarmaxswath و sarmaxcovrate
و aperture2swath با مثال 119.6776/44.8791)، beamloss
(1.2338 یک‌بعدی و 2.4677 دوبعدی)، eclipsingfactor و
grazingang (مثال 17.4544 و Flat برابر 30). هسته تحلیلی
است؛ موتور موج/سخت‌افزار/سناریو نیست (مرز صریح D7).
انحراف‌ها D1 تا D8 در fuzz702-fa.md. ثبت با glob خودکار
ext_*.py؛ mr.py دست نخورد.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    cat = "Radar Toolbox"
    C = 299792458.0
    KB = 1.380649e-23
    RE = 4.0 / 3.0 * 6371000.0

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size == 0:
            err(name, f"{what} تهی نمی‌شود")
        return a

    def scalar(name, v, what, positive=False, nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر لازم است")
        x = float(a.ravel()[0])
        if positive and not x > 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

    def pos(name, v, what):
        a = mat(name, v, what)
        if np.any(a <= 0):
            err(name, f"{what} مثبت است")
        return a

    def nv(name, args, allowed):
        if len(args) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip() not in allowed:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[k.strip()] = args[i + 1]
        return out

    def need(name, a, n):
        if len(a) < n:
            err(name, f"دست‌کم {n} آرگومان لازم است")

    def bcast(name, *arrs):
        try:
            return np.broadcast_arrays(*arrs)
        except ValueError:
            err(name, "ابعاد ورودی‌ها سازگار نیست")

    def col(a):
        return np.asarray(a, dtype=float).ravel().reshape(-1, 1)

    # ---------- shared radar-equation options ----------
    EQ_NV = ["RCS", "Ts", "Gain", "Loss", "AtmosphericLoss",
             "PropagationFactor", "CustomFactor"]
    UNITS = {"m": 1.0, "km": 1e3, "mi": 1609.344,
             "nmi": 1852.0}

    def eq_opts(name, opts, j, gain=True):
        def vec(key, default, positive=False):
            if key not in opts:
                return np.full(j, default)
            a = mat(name, opts[key], key)
            if positive and np.any(a <= 0):
                err(name, f"{key} مثبت است")
            if a.size == 1:
                return np.full(j, float(a.ravel()[0]))
            if a.size == j:
                return a.ravel().astype(float)
            err(name, f"{key} اسکالر یا بردار طول {j} است")
        rcs = vec("RCS", 1.0, positive=True)
        ts = scalar(name, opts["Ts"], "Ts", positive=True) \
            if "Ts" in opts else 290.0
        gt = gr = 20.0
        if gain and "Gain" in opts:
            g = mat(name, opts["Gain"], "Gain")
            if g.size == 1:
                gt = gr = float(g.ravel()[0])
            elif g.shape == (1, 2):
                gt, gr = float(g[0, 0]), float(g[0, 1])
            else:
                err(name, "Gain اسکالر یا [Gt Gr] است")
        # one-way terms are doubled; CustomFactor is a signed
        # additive factor (documented SAR example passes
        # -Lb-customLoss), Loss subtracts.
        loss = vec("Loss", 0.0)
        atm = 2.0 * vec("AtmosphericLoss", 0.0)
        prop = 2.0 * vec("PropagationFactor", 0.0)
        custom = vec("CustomFactor", 0.0)
        return rcs, ts, gt, gr, -loss - atm + prop + custom

    def parse_range(name, v):
        a = pos(name, v, "r")
        if a.size == 1:
            r = float(a.ravel()[0])
            return np.array([r]), np.array([r])
        if a.shape == (1, 2):
            return a[:, 0].copy(), a[:, 1].copy()
        if a.ndim == 2 and a.shape[1] == 1:
            return a[:, 0].copy(), a[:, 0].copy()
        if a.ndim == 2 and a.shape[1] == 2:
            return a[:, 0].copy(), a[:, 1].copy()
        if a.ndim == 1:
            return a.copy(), a.copy()
        err(name, "r اسکالر یا ستونی یا J×2 است")

    def sar_base_db(lam, tau, gt, gr, rcs, ts, rnggain, azgain):
        return (10.0 * np.log10(
            tau * 10.0 ** ((gt + gr) / 10.0) * lam ** 2 * rcs
            / ((4.0 * math.pi) ** 3 * KB * ts))
            + rnggain + azgain)

    def b_radareqsarsnr(it, a):
        need("radareqsarsnr", a, 6)
        rtx, rrx = parse_range("radareqsarsnr", a[0])
        lam = scalar("radareqsarsnr", a[1], "lambda",
                     positive=True)
        pt = mat("radareqsarsnr", a[2], "pt").ravel()
        if np.any(pt <= 0):
            err("radareqsarsnr", "pt مثبت است")
        tau = scalar("radareqsarsnr", a[3], "tau", positive=True)
        rnggain = scalar("radareqsarsnr", a[4], "rnggain")
        azgain = scalar("radareqsarsnr", a[5], "azgain")
        opts = nv("radareqsarsnr", a[6:], EQ_NV)
        j = max(len(rtx), pt.size)
        rtx = np.resize(rtx, j) if len(rtx) == 1 else rtx
        rrx = np.resize(rrx, j) if len(rrx) == 1 else rrx
        pt = np.resize(pt, j) if pt.size == 1 else pt
        if len(rtx) != j or pt.size != j:
            err("radareqsarsnr", "طول r و pt سازگار نیست")
        rcs, ts, gt, gr, adj = eq_opts("radareqsarsnr", opts, j)
        snr = (10.0 * np.log10(pt)
               + sar_base_db(lam, tau, gt, gr, rcs, ts,
                             rnggain, azgain)
               - 20.0 * np.log10(rtx) - 20.0 * np.log10(rrx)
               + adj)
        return col(snr)

    def b_radareqsarpow(it, a):
        need("radareqsarpow", a, 6)
        rtx, rrx = parse_range("radareqsarpow", a[0])
        lam = scalar("radareqsarpow", a[1], "lambda",
                     positive=True)
        snr = mat("radareqsarpow", a[2], "snr").ravel()
        tau = scalar("radareqsarpow", a[3], "tau", positive=True)
        rnggain = scalar("radareqsarpow", a[4], "rnggain")
        azgain = scalar("radareqsarpow", a[5], "azgain")
        opts = nv("radareqsarpow", a[6:], EQ_NV)
        j = max(len(rtx), snr.size)
        rtx = np.resize(rtx, j) if len(rtx) == 1 else rtx
        rrx = np.resize(rrx, j) if len(rrx) == 1 else rrx
        snr = np.resize(snr, j) if snr.size == 1 else snr
        if len(rtx) != j or snr.size != j:
            err("radareqsarpow", "طول r و snr سازگار نیست")
        rcs, ts, gt, gr, adj = eq_opts("radareqsarpow", opts, j)
        pt_db = (snr
                 - sar_base_db(lam, tau, gt, gr, rcs, ts,
                               rnggain, azgain)
                 + 20.0 * np.log10(rtx)
                 + 20.0 * np.log10(rrx) - adj)
        return col(10.0 ** (pt_db / 10.0))

    def unit_of(name, opts):
        for k in ("UnitStr", "unitstr"):
            if k in opts:
                u = text_of(opts[k])
                if u is None or u.strip() not in UNITS:
                    err(name, "UnitStr یکی از m/km/mi/nmi است")
                return UNITS[u.strip()]
        return 1.0

    def b_radareqsarrng(it, a):
        need("radareqsarrng", a, 6)
        lam = scalar("radareqsarrng", a[0], "lambda",
                     positive=True)
        snr = mat("radareqsarrng", a[1], "snr").ravel()
        pt = mat("radareqsarrng", a[2], "pt").ravel()
        if np.any(pt <= 0):
            err("radareqsarrng", "pt مثبت است")
        tau = scalar("radareqsarrng", a[3], "tau", positive=True)
        rnggain = scalar("radareqsarrng", a[4], "rnggain")
        azgain = scalar("radareqsarrng", a[5], "azgain")
        opts = nv("radareqsarrng", a[6:],
                  EQ_NV + ["UnitStr", "unitstr"])
        j = max(snr.size, pt.size)
        snr = np.resize(snr, j) if snr.size == 1 else snr
        pt = np.resize(pt, j) if pt.size == 1 else pt
        if snr.size != j or pt.size != j:
            err("radareqsarrng", "طول snr و pt سازگار نیست")
        rcs, ts, gt, gr, adj = eq_opts("radareqsarrng", opts, j)
        r_db = (10.0 * np.log10(pt)
                + sar_base_db(lam, tau, gt, gr, rcs, ts,
                              rnggain, azgain)
                - snr + adj)
        return col(10.0 ** (r_db / 40.0)
                   / unit_of("radareqsarrng", opts))

    # ---------- search radar equation ----------
    # SNR = pap*sigma*tsearch /
    #       (4*pi*R^4*k*Ts*omega) with loss adjustments.
    def search_args(name, a, first_what):
        need(name, a, 4)
        x = mat(name, a[0], first_what).ravel()
        y = mat(name, a[1], "pap/snr").ravel()
        omega = scalar(name, a[2], "omega", positive=True)
        tsearch = scalar(name, a[3], "tsearch", positive=True)
        opts = nv(name, a[4:],
                  [k for k in EQ_NV if k != "Gain"]
                  + ["UnitStr", "unitstr"])
        j = max(x.size, y.size)
        x = np.resize(x, j) if x.size == 1 else x
        y = np.resize(y, j) if y.size == 1 else y
        if x.size != j or y.size != j:
            err(name, "طول ورودی‌ها سازگار نیست")
        rcs, ts, _gt, _gr, adj = eq_opts(name, opts, j,
                                         gain=False)
        return x, y, omega, tsearch, rcs, ts, adj, opts

    def b_radareqsearchsnr(it, a):
        rng, pap, omega, tsearch, rcs, ts, adj, _ = \
            search_args("radareqsearchsnr", a, "range")
        if np.any(rng <= 0) or np.any(pap <= 0):
            err("radareqsearchsnr", "range و pap مثبت‌اند")
        snr = (10.0 * np.log10(
            pap * rcs * tsearch
            / (4.0 * math.pi * KB * ts * omega))
            - 40.0 * np.log10(rng) + adj)
        return col(snr)

    def b_radareqsearchrng(it, a):
        snr, pap, omega, tsearch, rcs, ts, adj, opts = \
            search_args("radareqsearchrng", a, "snr")
        if np.any(pap <= 0):
            err("radareqsearchrng", "pap مثبت است")
        r_db = (10.0 * np.log10(
            pap * rcs * tsearch
            / (4.0 * math.pi * KB * ts * omega))
            - snr + adj)
        return col(10.0 ** (r_db / 40.0)
                   / unit_of("radareqsearchrng", opts))

    def b_radareqsearchpap(it, a):
        rng, snr, omega, tsearch, rcs, ts, adj, _ = \
            search_args("radareqsearchpap", a, "range")
        if np.any(rng <= 0):
            err("radareqsearchpap", "range مثبت است")
        pap_db = (snr + 40.0 * np.log10(rng)
                  + 10.0 * np.log10(
                      4.0 * math.pi * KB * ts * omega
                      / (rcs * tsearch)) - adj)
        return col(10.0 ** (pap_db / 10.0))

    # ---------- solid angle / losses / geometry ----------
    def b_solidangle(it, a):
        need("solidangle", a, 2)
        az = mat("solidangle", a[0], "az")
        el = mat("solidangle", a[1], "el")
        if az.shape[0] != 2 or el.shape[0] != 2:
            err("solidangle", "az و el ماتریس دورطری‌اند")
        if np.any(az < -180) or np.any(az > 180):
            err("solidangle", "az در [-180,180] است")
        if np.any(el < -90) or np.any(el > 90):
            err("solidangle", "el در [-90,90] است")
        az1, az2 = bcast("solidangle", az[0], az[1])
        el1, el2 = bcast("solidangle", el[0], el[1])
        # broadcast columns against each other
        cols = max(az.shape[1], el.shape[1])
        if az.shape[1] == 1:
            az1 = np.repeat(az1, cols)
            az2 = np.repeat(az2, cols)
        if el.shape[1] == 1:
            el1 = np.repeat(el1, cols)
            el2 = np.repeat(el2, cols)
        if len(az1) != cols or len(el1) != cols:
            err("solidangle", "شمار ستون‌ها سازگار نیست")
        daz = np.mod(az2 - az1, 360.0)
        # full circle when limits are -180..180
        daz = np.where((az2 - az1) == 360.0, 360.0, daz)
        omega = (np.radians(daz)
                 * (np.sin(np.radians(el2))
                    - np.sin(np.radians(el1))))
        return np.asarray(omega, dtype=float).reshape(1, -1)

    def b_beamloss(it, a):
        two = False
        if a:
            if len(a) != 1:
                err("beamloss", "beamloss([twoDim]) است")
            two = scalar("beamloss", a[0], "twoDim") != 0
        # documented Gaussian-pattern values
        return np.array([[2.4677 if two else 1.2338]])

    def b_eclipsingfactor(it, a):
        need("eclipsingfactor", a, 3)
        rng = mat("eclipsingfactor", a[0], "R")
        if np.any(rng < 0):
            err("eclipsingfactor", "R نامنفی است")
        du = scalar("eclipsingfactor", a[1], "duty",
                    positive=True)
        if du >= 1:
            err("eclipsingfactor", "duty کمتر از ۱ است")
        prf = scalar("eclipsingfactor", a[2], "PRF",
                     positive=True)
        ru = C / (2.0 * prf)
        rp = du * ru
        x = np.mod(rng, ru)
        frac = np.minimum(1.0, np.minimum(x, ru - x) / rp)
        with np.errstate(divide="ignore"):
            return 10.0 * np.log10(frac)

    def b_grazingang(it, a):
        need("grazingang", a, 2)
        h = mat("grazingang", a[0], "H")
        rng = pos("grazingang", a[1], "R")
        rest = list(a[2:])
        model = "Curved"
        re = RE
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip() in ("Flat", "Curved"):
            model = text_of(rest.pop(0)).strip()
            if rest and text_of(rest[0]) is None:
                re = scalar("grazingang", rest.pop(0), "Re",
                            positive=True)
        opts = nv("grazingang", rest,
                  ["Model", "TargetHeight"])
        if "Model" in opts:
            model = text_of(opts["Model"])
            if model not in ("Flat", "Curved"):
                err("grazingang", "Model Flat/Curved است")
        tgt = mat("grazingang", opts["TargetHeight"],
                  "TargetHeight") if "TargetHeight" in opts \
            else np.zeros(1)
        h, rng, tgt = bcast("grazingang", h, rng, tgt)
        if model == "Flat":
            ratio = (h - tgt) / rng
            if np.any(np.abs(ratio) > 1):
                err("grazingang", "R از اختلاف ارتفاع کمتر است")
            return np.degrees(np.arcsin(ratio))
        # curved earth: chord vs tangent at target
        rs = re + h
        rt = re + tgt
        cosang = (rt ** 2 + rs ** 2 - rng ** 2) / (2 * rt * rs)
        if np.any(np.abs(cosang) > 1):
            err("grazingang", "R بیرون بازهٔ افق است")
        theta = np.arccos(cosang)
        radial = rs * np.cos(theta) - rt
        tang = rs * np.sin(theta)
        return np.degrees(np.arctan2(radial, tang))

    # ---------- SAR geometry ----------
    def cone_factor(name, opts, power=2):
        cone = scalar(name, opts["ConeAngle"], "ConeAngle") \
            if "ConeAngle" in opts else 90.0
        if not 0 <= cone <= 180:
            err(name, "ConeAngle در [0,180] است")
        return abs(math.sin(math.radians(cone))) ** power

    def b_sarazgain(it, a):
        need("sarazgain", a, 5)
        r = pos("sarazgain", a[0], "r")
        lam = pos("sarazgain", a[1], "lambda")
        v = scalar("sarazgain", a[2], "v", positive=True)
        azres = scalar("sarazgain", a[3], "azres",
                       positive=True)
        prf = scalar("sarazgain", a[4], "prf", positive=True)
        opts = nv("sarazgain", a[5:],
                  ["AzimuthBroadening",
                   "AzimuthFilteringLoss", "ConeAngle"])
        azb = scalar("sarazgain", opts["AzimuthBroadening"],
                     "AzimuthBroadening", positive=True) \
            if "AzimuthBroadening" in opts else 1.0
        la = scalar("sarazgain", opts["AzimuthFilteringLoss"],
                    "AzimuthFilteringLoss", nonnegative=True) \
            if "AzimuthFilteringLoss" in opts else 0.0
        cf = cone_factor("sarazgain", opts, power=1)
        if cf == 0:
            err("sarazgain", "ConeAngle صفر/۱۸۰ نمی‌شود")
        r, lam = bcast("sarazgain", r, lam)
        n = prf * r * lam * azb / (2.0 * v * azres * cf)
        return 10.0 * np.log10(n) - la

    def b_sarazres(it, a):
        need("sarazres", a, 3)
        r = pos("sarazres", a[0], "r")
        lam = pos("sarazres", a[1], "lambda")
        length = pos("sarazres", a[2], "len")
        r, lam, length = bcast("sarazres", r, lam, length)
        return r * lam / (2.0 * length)

    def b_sarlen(it, a):
        need("sarlen", a, 1)
        r = pos("sarlen", a[0], "r")
        rest = list(a[1:])
        if rest and text_of(rest[0]) is not None:
            opts = nv("sarlen", rest,
                      ["CoherentIntegrationAngle"])
            if "CoherentIntegrationAngle" not in opts:
                err("sarlen", "CoherentIntegrationAngle لازم است")
            ang = scalar("sarlen",
                         opts["CoherentIntegrationAngle"],
                         "CoherentIntegrationAngle",
                         positive=True)
            return 2.0 * r * math.tan(math.radians(ang) / 2.0)
        need("sarlen", a, 3)
        lam = pos("sarlen", a[1], "lambda")
        daz = pos("sarlen", a[2], "daz")
        r, lam, daz = bcast("sarlen", r, lam, daz)
        return r * lam / daz

    def b_sarchirprate(it, a):
        need("sarchirprate", a, 3)
        r = pos("sarchirprate", a[0], "r")
        lam = pos("sarchirprate", a[1], "lambda")
        v = scalar("sarchirprate", a[2], "v", positive=True)
        cone = 90.0
        if len(a) >= 4:
            cone = scalar("sarchirprate", a[3], "cone")
            if not 0 <= cone <= 180:
                err("sarchirprate", "cone در [0,180] است")
        r, lam = bcast("sarchirprate", r, lam)
        return (2.0 * v ** 2
                * math.sin(math.radians(cone)) ** 2
                / (lam * r))

    def b_sarpointdopbw(it, a):
        need("sarpointdopbw", a, 2)
        v = pos("sarpointdopbw", a[0], "v")
        azres = pos("sarpointdopbw", a[1], "azres")
        v, azres = bcast("sarpointdopbw", v, azres)
        return v / azres

    def b_sarscenedopbw(it, a):
        need("sarscenedopbw", a, 4)
        r = pos("sarscenedopbw", a[0], "r")
        lam = pos("sarscenedopbw", a[1], "lambda")
        v = scalar("sarscenedopbw", a[2], "v", positive=True)
        wa = scalar("sarscenedopbw", a[3], "Wa", positive=True)
        cone = 90.0
        if len(a) >= 5:
            cone = scalar("sarscenedopbw", a[4], "cone")
            if not 0 <= cone <= 180:
                err("sarscenedopbw", "cone در [0,180] است")
        r, lam = bcast("sarscenedopbw", r, lam)
        return (2.0 * v * wa
                * math.sin(math.radians(cone)) ** 2
                / (lam * r))

    def b_sarbeamcompratio(it, a):
        need("sarbeamcompratio", a, 4)
        r = pos("sarbeamcompratio", a[0], "r")
        lam = pos("sarbeamcompratio", a[1], "lambda")
        length = pos("sarbeamcompratio", a[2], "len")
        wa = scalar("sarbeamcompratio", a[3], "Wa",
                    positive=True)
        r, lam, length = bcast("sarbeamcompratio", r, lam,
                               length)
        return 2.0 * length * wa / (r * lam)

    def b_sarbeamwidth(it, a):
        need("sarbeamwidth", a, 2)
        lam = pos("sarbeamwidth", a[0], "lambda")
        length = pos("sarbeamwidth", a[1], "len")
        lam, length = bcast("sarbeamwidth", lam, length)
        return np.degrees(lam / (2.0 * length))

    def b_sarinttime(it, a):
        need("sarinttime", a, 2)
        v = pos("sarinttime", a[0], "v")
        length = pos("sarinttime", a[1], "len")
        v, length = bcast("sarinttime", v, length)
        return length / v

    def b_sarintang(it, a):
        need("sarintang", a, 2)
        lam = pos("sarintang", a[0], "lambda")
        azres = pos("sarintang", a[1], "azres")
        lam, azres = bcast("sarintang", lam, azres)
        return np.degrees(lam / (2.0 * azres))

    def b_sarprf(it, a):
        need("sarprf", a, 2)
        v = pos("sarprf", a[0], "v")
        daz = pos("sarprf", a[1], "daz")
        opts = nv("sarprf", a[2:], ["RollOff", "ConeAngle"])
        roll = scalar("sarprf", opts["RollOff"], "RollOff",
                      positive=True) \
            if "RollOff" in opts else 1.0
        cf = cone_factor("sarprf", opts, power=1)
        if cf == 0:
            err("sarprf", "ConeAngle صفر/۱۸۰ نمی‌شود")
        v, daz = bcast("sarprf", v, daz)
        return roll * 2.0 * v * cf / daz

    def b_sarmaxswath(it, a):
        need("sarmaxswath", a, 3)
        v = pos("sarmaxswath", a[0], "v")
        azres = pos("sarmaxswath", a[1], "azres")
        graz = scalar("sarmaxswath", a[2], "grazang")
        if not 0 < graz < 90:
            err("sarmaxswath", "grazang در (0,90) است")
        v, azres = bcast("sarmaxswath", v, azres)
        return C * azres / (2.0 * v
                             * math.cos(math.radians(graz)))

    def b_sarmaxcovrate(it, a):
        need("sarmaxcovrate", a, 2)
        azres = pos("sarmaxcovrate", a[0], "azres")
        graz = scalar("sarmaxcovrate", a[1], "grazang")
        if not 0 < graz < 90:
            err("sarmaxcovrate", "grazang در (0,90) است")
        return C * azres / (2.0
                             * math.cos(math.radians(graz)))

    def b_aperture2swath(it, a):
        need("aperture2swath", a, 4)
        r = pos("aperture2swath", a[0], "r")
        lam = scalar("aperture2swath", a[1], "lambda",
                     positive=True)
        d = mat("aperture2swath", a[2], "d").ravel()
        if np.any(d <= 0) or d.size not in (1, 2):
            err("aperture2swath", "d اسکالر یا [el az] است")
        del_ = float(d[0])
        daz = float(d[1]) if d.size == 2 else del_
        graz = scalar("aperture2swath", a[3], "grazang")
        if not 0 < graz <= 90:
            err("aperture2swath", "grazang در (0,90] است")
        swlen = r * lam / (del_
                           * math.sin(math.radians(graz)))
        swwidth = r * lam / daz
        return multi_out(it, [swlen, swwidth])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("radareqsarsnr", b_radareqsarsnr,
        "snr = radareqsarsnr(r,lambda,pt,tau,rnggain,azgain)\n"
        "SNR تصویر SAR از معادلهٔ رادار (dB).\nمثال: "
        "s=radareqsarsnr(50e3,299792458/5.3e9,5e3,0.05e-6,"
        "29.8,42.7)")
    reg("radareqsarpow", b_radareqsarpow,
        "pt = radareqsarpow(r,lambda,snr,tau,rnggain,azgain)\n"
        "توان اوج لازم SAR (W).\nمثال: "
        "s=radareqsarpow(50e3,299792458/5.3e9,30,0.05e-6,"
        "29.8,42.7,'Gain',30)")
    reg("radareqsarrng", b_radareqsarrng,
        "rng = radareqsarrng(lambda,snr,pt,tau,rnggain,"
        "azgain)\nبرد بیشینهٔ SAR.\nمثال: "
        "s=radareqsarrng(299792458/5.3e9,30,5e3,0.05e-6,"
        "29.8,42.7,'Gain',30,'UnitStr','km')")
    reg("radareqsearchsnr", b_radareqsearchsnr,
        "snr = radareqsearchsnr(range,pap,omega,tsearch)\n"
        "SNR رادار جست‌وجو (dB).\nمثال: "
        "s=radareqsearchsnr(1000e3,3e6,solidangle([0;30],"
        "[0;45]),10,'RCS',0.1,'Ts',487,'Loss',6)")
    reg("radareqsearchrng", b_radareqsearchrng,
        "range = radareqsearchrng(snr,pap,omega,tsearch)\n"
        "برد بیشینهٔ رادار جست‌وجو.\nمثال: "
        "s=radareqsearchrng(13,6036.3,solidangle([-180;180],"
        "[0;40]),4.8,'Ts',487,'Loss',20,'unitstr','km')")
    reg("radareqsearchpap", b_radareqsearchpap,
        "pap = radareqsearchpap(range,snr,omega,tsearch)\n"
        "حاصل‌ضرب توان-روزنهٔ جست‌وجو (W m^2).\nمثال: "
        "s=radareqsearchpap(111e3,13,solidangle([-180;180],"
        "[0;45]),4.8,'Ts',487,'Loss',20)")
    reg("solidangle", b_solidangle,
        "omega = solidangle(az,el)\nزاویهٔ فضایی ناحیهٔ "
        "آزیموت/ارتفاع (sr).\nمثال: "
        "s=solidangle([0;65],[-15 20 15;5 30 80]); s=s(2)")
    reg("sarazgain", b_sarazgain,
        "ag = sarazgain(r,lambda,v,azres,prf)\nبهرهٔ پردازش "
        "آزیموتی SAR (dB).\nمثال: "
        "s=sarazgain(5e3,0.05,100,1.5,2e3,"
        "'AzimuthBroadening',1.2,'AzimuthFilteringLoss',1.2)")
    reg("sarazres", b_sarazres,
        "res = sarazres(r,lambda,len)\nتفکیک آزیموتی SAR "
        "(m).\nمثال: s=sarazres(10e3,0.03,150)")
    reg("sarlen", b_sarlen,
        "len = sarlen(r,lambda,daz)\nطول روزنهٔ مصنوعی SAR "
        "(m).\nمثال: s=sarlen(10e3,0.03,2)")
    reg("sarchirprate", b_sarchirprate,
        "rate = sarchirprate(r,lambda,v[,cone])\nنرخ چیرپ "
        "آزیموتی SAR (Hz/s).\nمثال: "
        "s=sarchirprate(10e3,0.03,100)")
    reg("sarpointdopbw", b_sarpointdopbw,
        "bw = sarpointdopbw(v,azres)\nپهنای باند داپلر نقطهٔ "
        "SAR (Hz).\nمثال: s=sarpointdopbw(100,1)")
    reg("sarscenedopbw", b_sarscenedopbw,
        "bw = sarscenedopbw(r,lambda,v,Wa[,cone])\nپهنای "
        "باند داپلر صحنه پس از dechirp (Hz).\nمثال: "
        "s=sarscenedopbw(10e3,0.03,100,916)")
    reg("sarbeamcompratio", b_sarbeamcompratio,
        "bcr = sarbeamcompratio(r,lambda,len,Wa)\nنسبت "
        "فشردگی پرتو SAR.\nمثال: "
        "s=sarbeamcompratio(10e3,0.03,150,916)")
    reg("sarbeamwidth", b_sarbeamwidth,
        "bw = sarbeamwidth(lambda,len)\nپهنای پرتو مصنوعی "
        "SAR (deg).\nمثال: s=sarbeamwidth(0.03,150)")
    reg("sarinttime", b_sarinttime,
        "t = sarinttime(v,len)\nزمان انتگرال‌گیری SAR (s).\n"
        "مثال: s=sarinttime(100,150)")
    reg("sarintang", b_sarintang,
        "ang = sarintang(lambda,azres)\nزاویهٔ انتگرال‌گیری "
        "همدوس SAR (deg).\nمثال: s=sarintang(0.03,1)")
    reg("sarprf", b_sarprf,
        "prf = sarprf(v,daz)\nPRF رادار SAR (Hz).\nمثال: "
        "s=sarprf(100,1.5,'RollOff',1.2)")
    reg("sarmaxswath", b_sarmaxswath,
        "w = sarmaxswath(v,azres,grazang)\nکران بالای پهنای "
        "نوار SAR (m).\nمثال: s=sarmaxswath(100,1,30)/1e3")
    reg("sarmaxcovrate", b_sarmaxcovrate,
        "rate = sarmaxcovrate(azres,grazang)\nکران بالای نرخ "
        "پوشش SAR (m^2/s).\nمثال: s=sarmaxcovrate(1,30)/1e6")
    reg("aperture2swath", b_aperture2swath,
        "[swlen,swwidth] = aperture2swath(r,lambda,d,"
        "grazang)\nابعاد نوار روی زمین تخت (m).\nمثال: "
        "[a,b]=aperture2swath(10e3,299792458/16.7e9,[3 4],30);"
        " s=a+b", (-1, 2))
    reg("beamloss", b_beamloss,
        "lb = beamloss([twoDim])\nتلف شکل پرتو گاوسی (dB).\n"
        "مثال: s=beamloss(true)")
    reg("eclipsingfactor", b_eclipsingfactor,
        "f = eclipsingfactor(R,duty,PRF)\nعامل گرفتگی پالس "
        "وابسته به برد (dB).\nمثال: "
        "s=eclipsingfactor(75000,0.1,1000)")
    reg("grazingang", b_grazingang,
        "ang = grazingang(H,R[,model])\nزاویهٔ چرا روی سطح "
        "(deg).\nمثال: s=grazingang(5000,10e3,'Flat')")
    return S
