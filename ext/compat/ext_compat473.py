"""گام ۴۷۳ (Lane 1) — بستن نقص‌های D1 تا D6 رادار در fuzz470-fa.md.

سند هر حکم صفحه‌های رسمی MathWorks است (خوانده‌شده ۲۰۲۶-۱۲-۲۶):
bw2rangeres و rangeres2bw و freq2wavelen و physconst و
beat2range و radareqsnr و radareqrng و radareqpow و rcssphere و
rcscylinder و rcsdisc و rcstruncone و مثال‌های range2beat و
radialspeed.

D1 هر ۸ همسایه ساخته شد. D2 هر ۴ پترن RCS ساخته شد (کره سری
دقیق Mie، دیسک و استوانه اپتیک فیزیکی، مخروط ناقص انتگرال
عددی اپتیک فیزیکی روی سطح روشن به‌علاوهٔ درپوش‌ها؛ شبکهٔ
پیش‌فرض az برابر ‎-180:180 و el برابر ‎-90:90 خانه است و با
MATLAB زنده وارسی نشده، چون سند پیش‌فرض را نمی‌گوید).
D3 سند radareqrng فقط RCS و Ts و Gain و Loss و CustomFactor و
UnitStr دارد؛ AtmosphericLoss و PropagationFactor در آن رد
می‌شوند و CustomFactor مستند است. در radareqsnr و radareqpow
گزینهٔ PropagationFactor هم مستند بود و غایب بود، افزوده شد.
CustomFactor در سند «عامل تلف» و کاهندهٔ انرژی دریافتی است، پس
علامتش از ‎+ به ‎- اصلاح شد (فازر گام ۴۷۰ مرجعش را با علامت
افزاینده نوشته بود؛ ناهمخوانی‌های بازاجرای آن در
compat473-fa.md شمرده شده است). D4 خروجی معادله‌ها ستون J×1
ماند (خانوادهٔ radareqsarrng و radareqsearchrng خروجی ستونی
مستند دارند). D5 اسکالر AtmosphericLoss در سند تلف یک‌طرفه
است، پس دوبرابر شمردن درست بود و ماند؛ PropagationFactor
اسکالر نیز یک‌طرفه و دوبرابر به SNR افزوده می‌شود (L/F در
معادلهٔ رادار). D6 ‏RangeBroadening فقط جفت
bw2rangeres/rangeres2bw است؛ bw2range منسوخ بی‌گزینه ماند و
گزینه روی آن خطاست.
"""

import math

from scipy import special as _sp

C_LIGHT = 299792458.0
K_BOLTZ = 1.380649e-23


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "رادار و آرایهٔ فازی"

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

    def scalar(name, v, what, positive=False, nonnegative=False,
               nonzero=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        if nonzero and x == 0:
            err(name, f"{what} ناصفر است")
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
            err(name, f"{what} یکی از " + " و ".join(allowed) + " است")
        return t

    def nv(name, args, allowed):
        if len(args) % 2:
            err(name, "نام-مقدارها جفت‌اند")
        out = {}
        for i in range(0, len(args), 2):
            k = text(name, args[i], "نام گزینه", allowed)
            if k in out:
                err(name, f"گزینهٔ {k} تکراری است")
            out[k] = args[i + 1]
        return out

    def opt_c(name, args, idx):
        """Optional propagation speed at args[idx] if numeric."""
        if len(args) > idx and text_of(args[idx]) is None:
            return scalar(name, args[idx], "سرعت انتشار c",
                          positive=True), idx + 1
        return C_LIGHT, idx

    # ---------- D1/D6: conversions ----------
    def broadening(name, a, idx):
        c, j = opt_c(name, a, idx)
        opts = nv(name, a[j:], ["RangeBroadening"])
        rb = scalar(name, opts["RangeBroadening"],
                    "RangeBroadening", positive=True) \
            if "RangeBroadening" in opts else 1.0
        return c, rb

    def b_bw2rangeres(it, a):
        need("bw2rangeres", a, 1)
        bw = mat("bw2rangeres", a[0], "bw")
        if np.any(bw <= 0):
            err("bw2rangeres", "bw مثبت است")
        c, rb = broadening("bw2rangeres", a, 1)
        return c * rb / (2.0 * bw)

    def b_rangeres2bw(it, a):
        need("rangeres2bw", a, 1)
        rr = mat("rangeres2bw", a[0], "rangeres")
        if np.any(rr <= 0):
            err("rangeres2bw", "rangeres مثبت است")
        c, rb = broadening("rangeres2bw", a, 1)
        return c * rb / (2.0 * rr)

    def freq_wave(it, name, a, invert):
        need(name, a, 1, 2)
        x = mat(name, a[0], "freq" if not invert else "wavelen")
        if np.any(x <= 0):
            err(name, "ورودی مثبت است")
        c, _ = opt_c(name, a, 1)
        return multi_out(it, [c / x, np.array([[c]])])

    def b_freq2wavelen(it, a):
        return freq_wave(it, "freq2wavelen", a, False)

    def b_wavelen2freq(it, a):
        return freq_wave(it, "wavelen2freq", a, True)

    CONSTS = {"lightspeed": C_LIGHT,
              "boltzmann": 1.3806504e-23,
              "earthradius": 6371000.0}

    def b_physconst(it, a):
        need("physconst", a, 1, 1)
        t = text("physconst", a[0], "name")
        key = t.lower()
        if key not in CONSTS:
            err("physconst", "name یکی از LightSpeed و Boltzmann "
                "و EarthRadius است")
        return np.array([[CONSTS[key]]])

    def b_range2beat(it, a):
        need("range2beat", a, 2, 3)
        r = mat("range2beat", a[0], "r")
        if np.any(r < 0):
            err("range2beat", "r نامنفی است")
        slope = scalar("range2beat", a[1], "slope", nonzero=True)
        c, _ = opt_c("range2beat", a, 2)
        return 2.0 * r * slope / c

    def b_beat2range(it, a):
        need("beat2range", a, 2, 3)
        fb = mat("beat2range", a[0], "fb")
        slope = scalar("beat2range", a[1], "slope", nonzero=True)
        c, _ = opt_c("beat2range", a, 2)
        if fb.shape[1] == 1:
            f = fb[:, 0]
        elif fb.shape[1] == 2:
            # triangular sweep: [up down] pairs, slope is up-sweep
            f = (fb[:, 0] - fb[:, 1]) / 2.0
        else:
            err("beat2range", "fb بردار ستونی یا M×2 است")
        return (c * f / (2.0 * slope)).reshape(-1, 1)

    def pos3(name, v, what):
        a = mat(name, v, what)
        if a.shape[0] != 3:
            err(name, f"{what} ماتریس 3×N است")
        return a

    def b_radialspeed(it, a):
        need("radialspeed", a, 2, 4)
        tp = pos3("radialspeed", a[0], "tgtpos")
        tv = pos3("radialspeed", a[1], "tgtvel")
        sp = pos3("radialspeed", a[2], "sensorpos") \
            if len(a) > 2 else np.zeros((3, 1))
        sv = pos3("radialspeed", a[3], "sensorvel") \
            if len(a) > 3 else np.zeros((3, 1))
        n = tp.shape[1]
        for nm, m in (("tgtvel", tv), ("sensorpos", sp),
                      ("sensorvel", sv)):
            if m.shape[1] not in (1, n):
                err("radialspeed", f"{nm} ستونش 1 یا {n} است")
        rel = tp - sp
        rng = np.sqrt(np.sum(rel ** 2, axis=0))
        if np.any(rng == 0):
            err("radialspeed", "هدف و حسگر هم‌مکان‌اند")
        # positive when approaching the sensor (Doppler sign)
        v = -np.sum((tv - sv) * rel, axis=0) / rng
        return v.reshape(1, -1)

    # ---------- D3/D4/D5: radar equation, documented options ----
    NV_FULL = ["RCS", "Ts", "Gain", "Loss", "AtmosphericLoss",
               "PropagationFactor", "CustomFactor"]
    NV_RNG = ["RCS", "Ts", "Gain", "Loss", "CustomFactor",
              "UnitStr"]

    def parse_tgtrng(name, v):
        a = mat(name, v, "tgtrng")
        if np.any(a <= 0):
            err(name, "tgtrng مثبت است")
        if a.size == 1:
            r = float(a.ravel()[0])
            return np.array([r]), np.array([r])
        if a.shape == (1, 2):
            return a[:, 0].copy(), a[:, 1].copy()
        if a.shape[1] == 1:
            return a[:, 0].copy(), a[:, 0].copy()
        if a.shape[1] == 2:
            return a[:, 0].copy(), a[:, 1].copy()
        err(name, "tgtrng اسکالر یا بردار ستونی یا J×2 است")

    def vec_j(name, v, what, j, positive=False):
        a = mat(name, v, what)
        if positive and np.any(a <= 0):
            err(name, f"{what} مثبت است")
        if a.size == 1:
            return np.full(j, float(a.ravel()[0]))
        if a.size == j:
            return a.ravel().astype(float)
        err(name, f"{what} اسکالر یا بردار طول {j} است")

    def path_term(name, opts, key, j):
        """Scalar/Jx1 is one-way (doubled); 1x2/Jx2 sums tx+rx."""
        if key not in opts:
            return np.zeros(j)
        a = mat(name, opts[key], key)
        if a.size == 1:
            return np.full(j, 2.0 * float(a.ravel()[0]))
        if a.shape == (1, 2) and j == 1:
            return np.array([a.sum()])
        if a.shape == (j, 1):
            return 2.0 * a[:, 0]
        if a.shape == (j, 2):
            return a.sum(axis=1)
        err(name, f"{key} اسکالر یا J×1 یا J×2 است")

    def parse_opts(name, opts, j):
        rcs = vec_j(name, opts["RCS"], "RCS", j, positive=True) \
            if "RCS" in opts else np.ones(j)
        ts = scalar(name, opts["Ts"], "Ts", positive=True) \
            if "Ts" in opts else 290.0
        if "Gain" in opts:
            g = mat(name, opts["Gain"], "Gain")
            if g.size == 1:
                gt = gr = float(g.ravel()[0])
            elif g.shape == (1, 2):
                gt, gr = float(g[0, 0]), float(g[0, 1])
            else:
                err(name, "Gain اسکالر یا [Gt Gr] است")
        else:
            gt = gr = 20.0
        loss = vec_j(name, opts["Loss"], "Loss", j) \
            if "Loss" in opts else np.zeros(j)
        custom = vec_j(name, opts["CustomFactor"],
                       "CustomFactor", j) \
            if "CustomFactor" in opts else np.zeros(j)
        atm = path_term(name, opts, "AtmosphericLoss", j)
        prop = path_term(name, opts, "PropagationFactor", j)
        return rcs, ts, gt, gr, loss, custom, atm, prop

    def base_db(lam, tau, gt, gr, rcs, ts):
        return 10.0 * np.log10(
            tau * 10.0 ** (gt / 10.0) * 10.0 ** (gr / 10.0)
            * lam ** 2 * rcs
            / ((4.0 * math.pi) ** 3 * K_BOLTZ * ts))

    def b_radareqsnr(it, a):
        need("radareqsnr", a, 4)
        lam = scalar("radareqsnr", a[0], "lambda", positive=True)
        rtx, rrx = parse_tgtrng("radareqsnr", a[1])
        pt = scalar("radareqsnr", a[2], "Pt", positive=True)
        tau = scalar("radareqsnr", a[3], "tau", positive=True)
        opts = nv("radareqsnr", a[4:], NV_FULL)
        rcs, ts, gt, gr, loss, custom, atm, prop = parse_opts(
            "radareqsnr", opts, len(rtx))
        snr = (10.0 * math.log10(pt)
               + base_db(lam, tau, gt, gr, rcs, ts)
               - 20.0 * np.log10(rtx) - 20.0 * np.log10(rrx)
               - loss - atm + prop - custom)
        return snr.reshape(-1, 1)

    def b_radareqpow(it, a):
        need("radareqpow", a, 4)
        lam = scalar("radareqpow", a[0], "lambda", positive=True)
        rtx, rrx = parse_tgtrng("radareqpow", a[1])
        snr = vec_j("radareqpow", a[2], "SNR", len(rtx))
        tau = scalar("radareqpow", a[3], "tau", positive=True)
        opts = nv("radareqpow", a[4:], NV_FULL)
        rcs, ts, gt, gr, loss, custom, atm, prop = parse_opts(
            "radareqpow", opts, len(rtx))
        pt_db = (snr - base_db(lam, tau, gt, gr, rcs, ts)
                 + 20.0 * np.log10(rtx) + 20.0 * np.log10(rrx)
                 + loss + atm - prop + custom)
        return (10.0 ** (pt_db / 10.0)).reshape(-1, 1)

    UNITS = {"m": 1.0, "km": 1e3, "mi": 1609.344, "nmi": 1852.0}

    def b_radareqrng(it, a):
        need("radareqrng", a, 4)
        lam = scalar("radareqrng", a[0], "lambda", positive=True)
        snr = mat("radareqrng", a[1], "SNR").ravel().astype(float)
        j = len(snr)
        pt = scalar("radareqrng", a[2], "Pt", positive=True)
        tau = scalar("radareqrng", a[3], "tau", positive=True)
        opts = nv("radareqrng", a[4:], NV_RNG)
        unit = text("radareqrng", opts["UnitStr"], "UnitStr",
                    list(UNITS)) if "UnitStr" in opts else "m"
        rcs, ts, gt, gr, loss, custom, atm, prop = parse_opts(
            "radareqrng", opts, j)
        r_db = (10.0 * math.log10(pt)
                + base_db(lam, tau, gt, gr, rcs, ts)
                - snr - loss - custom)
        rng = 10.0 ** (r_db / 40.0)
        return (rng / UNITS[unit]).reshape(-1, 1)

    # ---------- D2: RCS shape patterns ----------
    def rcs_args(name, a, ngeo, allow_model=False):
        need(name, a, ngeo + 2)
        geo = a[:ngeo]
        c = scalar(name, a[ngeo], "c", positive=True)
        fc = mat(name, a[ngeo + 1], "fc").ravel()
        if np.any(fc <= 0):
            err(name, "fc مثبت است")
        rest = a[ngeo + 2:]
        az = np.arange(-180.0, 181.0)
        el = np.arange(-90.0, 91.0)
        model = "Small Wavelength"
        if rest and text_of(rest[0]) is None:
            if len(rest) < 2 or text_of(rest[1]) is not None:
                err(name, "az و el با هم می‌آیند")
            az = mat(name, rest[0], "az").ravel()
            el = mat(name, rest[1], "el").ravel()
            rest = rest[2:]
        if rest:
            if not allow_model:
                err(name, "گزینهٔ ناشناخته است")
            opts = nv(name, rest, ["model"])
            if "model" in opts:
                model = text(name, opts["model"], "model",
                             ["Small Wavelength", "Knott"])
        if np.any(az < -180) or np.any(az > 180):
            err(name, "az در بازهٔ ‎[-180,180] است")
        if np.any(el < -90) or np.any(el > 90):
            err(name, "el در بازهٔ ‎[-90,90] است")
        return geo, c, fc, az, el, model

    def rcs_out(it, pat, az, el):
        # pat: (len(el), len(az), len(fc)); trailing singleton
        # frequency dimension collapses as in MATLAB
        if pat.shape[2] == 1:
            pat = pat[:, :, 0]
        return multi_out(it, [pat, az.reshape(1, -1),
                              el.reshape(1, -1)])

    def mie_sphere(r, lam):
        """Exact PEC sphere backscatter RCS (Mie series)."""
        x = 2.0 * math.pi * r / lam
        nmax = int(x + 4.0 * x ** (1.0 / 3.0) + 2) + 10
        n = np.arange(1, nmax + 1)
        j = _sp.spherical_jn(n, x)
        y = _sp.spherical_yn(n, x)
        jp = _sp.spherical_jn(n, x, derivative=True)
        yp = _sp.spherical_yn(n, x, derivative=True)
        h = j + 1j * y
        hp = jp + 1j * yp
        a_n = (j + x * jp) / (h + x * hp)
        b_n = j / h
        s = np.sum((2 * n + 1) * (-1.0) ** n * (a_n - b_n))
        return lam ** 2 / (4.0 * math.pi) * abs(s) ** 2

    def b_rcssphere(it, a):
        geo, c, fc, az, el, _ = rcs_args("rcssphere", a, 1)
        r = scalar("rcssphere", geo[0], "r", positive=True)
        sig = np.array([mie_sphere(r, c / f) for f in fc])
        pat = np.broadcast_to(
            sig.reshape(1, 1, -1),
            (len(el), len(az), len(fc))).copy()
        return rcs_out(it, pat, az, el)

    def disc_sigma(r, lam, el_deg):
        """PO flat circular plate in xy-plane, per elevation."""
        elr = np.radians(el_deg)
        cos_t = np.abs(np.sin(elr))       # angle from plate normal
        sin_t = np.abs(np.cos(elr))
        k = 2.0 * math.pi / lam
        x = k * r * sin_t
        fac = np.ones_like(x)
        nz = x > 1e-12
        fac[nz] = (2.0 * _sp.j1(x[nz]) / x[nz]) ** 2
        area = math.pi * r ** 2
        return 4.0 * math.pi * area ** 2 / lam ** 2 \
            * cos_t ** 2 * fac

    def b_rcsdisc(it, a):
        geo, c, fc, az, el, _ = rcs_args("rcsdisc", a, 1)
        r = scalar("rcsdisc", geo[0], "r", positive=True)
        pat = np.empty((len(el), len(az), len(fc)))
        for i, f in enumerate(fc):
            pat[:, :, i] = disc_sigma(r, c / f, el)[:, None]
        return rcs_out(it, pat, az, el)

    def b_rcscylinder(it, a):
        geo, c, fc, az, el, model = rcs_args(
            "rcscylinder", a, 3, allow_model=True)
        r1 = scalar("rcscylinder", geo[0], "r1", positive=True)
        r2 = scalar("rcscylinder", geo[1], "r2", positive=True)
        hgt = scalar("rcscylinder", geo[2], "height",
                     positive=True)
        if model == "Knott" and r1 != r2:
            err("rcscylinder",
                "مدل Knott فقط استوانهٔ دایره‌ای است (r1=r2)")
        azr = np.radians(az)
        # curvature radius at the specular generator
        rho = (r1 ** 2 * r2 ** 2
               / (r1 ** 2 * np.cos(azr) ** 2
                  + r2 ** 2 * np.sin(azr) ** 2) ** 1.5)
        elr = np.radians(el)
        pat = np.empty((len(el), len(az), len(fc)))
        for i, f in enumerate(fc):
            lam = c / f
            k = 2.0 * math.pi / lam
            u = k * hgt * np.sin(elr)
            sinc = np.ones_like(u)
            nz = np.abs(u) > 1e-12
            sinc[nz] = np.sin(u[nz]) / u[nz]
            side = (2.0 * math.pi * hgt ** 2 / lam
                    * np.maximum(np.cos(elr), 0.0) * sinc ** 2)
            pat[:, :, i] = side[:, None] * rho[None, :]
            if model == "Knott":
                # end caps, incoherent PO addition (house model)
                pat[:, :, i] += disc_sigma(r1, lam, el)[:, None]
        return rcs_out(it, pat, az, el)

    def frustum_sigma(r1, r2, hgt, lam, el_deg):
        """PO integral over the lit frustum side plus end caps.

        r1 is the bottom (z=0) radius, r2 the top (z=height)
        radius, per the MathWorks example geometry.
        """
        k = 2.0 * math.pi / lam
        alpha = math.atan2(r2 - r1, hgt)
        out = np.empty(len(el_deg))
        gx, gw = np.polynomial.legendre.leggauss(8)
        for idx, eld in enumerate(el_deg):
            elr = math.radians(eld)
            cos_el, sin_el = math.cos(elr), math.sin(elr)
            total = 0j
            # end caps (lit side only), coherent PO amplitude
            for r_cap, z_cap, sgn in ((r2, hgt, 1.0),
                                      (r1, 0.0, -1.0)):
                ndotu = sgn * sin_el
                if r_cap > 0 and ndotu > 0:
                    x = k * r_cap * cos_el
                    fac = 1.0 if abs(x) < 1e-12 \
                        else 2.0 * _sp.j1(x) / x
                    total += (ndotu * math.pi * r_cap ** 2 * fac
                              * np.exp(2j * k * z_cap * sin_el))
            # lit side: cos(phi) > tan(alpha) tan(el)
            if cos_el > 1e-12:
                lim = math.tan(alpha) * math.tan(elr) \
                    if abs(elr) < math.pi / 2 else math.inf
                if lim < 1.0:
                    phi0 = math.pi if lim <= -1.0 \
                        else math.acos(lim)
                    nseg_z = int(min(400, max(
                        8, math.ceil(k * hgt / 2.0))))
                    beta = 2.0 * k * max(r1, r2) * cos_el
                    nseg_p = int(min(64, max(
                        8, math.ceil(beta / 2.0))))
                    ze = np.linspace(0.0, hgt, nseg_z + 1)
                    pe = np.linspace(-phi0, phi0, nseg_p + 1)
                    zc = 0.5 * (ze[:-1] + ze[1:])
                    zh = 0.5 * (ze[1] - ze[0])
                    pc = 0.5 * (pe[:-1] + pe[1:])
                    ph = 0.5 * (pe[1] - pe[0])
                    z = (zc[:, None] + zh * gx[None, :]).ravel()
                    zw = np.tile(gw * zh, nseg_z)
                    phi = (pc[:, None]
                           + ph * gx[None, :]).ravel()
                    pw = np.tile(gw * ph, nseg_p)
                    rz = r1 + (r2 - r1) * z / hgt
                    ndotu = (math.cos(alpha) * cos_el
                             * np.cos(phi)[None, :]
                             - math.sin(alpha) * sin_el)
                    phase = np.exp(2j * k * (
                        rz[:, None] * cos_el * np.cos(phi)[None, :]
                        + z[:, None] * sin_el))
                    integ = (rz / math.cos(alpha))[:, None] \
                        * ndotu * phase
                    total += np.sum(integ * zw[:, None]
                                    * pw[None, :])
            out[idx] = 4.0 * math.pi / lam ** 2 * abs(total) ** 2
        return out

    def b_rcstruncone(it, a):
        geo, c, fc, az, el, _ = rcs_args("rcstruncone", a, 3)
        r1 = scalar("rcstruncone", geo[0], "r1",
                    nonnegative=True)
        r2 = scalar("rcstruncone", geo[1], "r2", positive=True)
        hgt = scalar("rcstruncone", geo[2], "height",
                     positive=True)
        pat = np.empty((len(el), len(az), len(fc)))
        for i, f in enumerate(fc):
            pat[:, :, i] = frustum_sigma(
                r1, r2, hgt, c / f, el)[:, None]
        return rcs_out(it, pat, az, el)

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("bw2rangeres", b_bw2rangeres,
        "rangeres = bw2rangeres(bw) یا bw2rangeres(bw,c,"
        "'RangeBroadening',rb)\nتفکیک‌پذیری برد از پهنای باند: "
        "rangeres=c*rb/(2*bw) (rb پیش‌فرض 1).\n"
        "مثال: r = bw2rangeres(20e6)", (-1, 1))
    add("rangeres2bw", b_rangeres2bw,
        "bw = rangeres2bw(rangeres) یا rangeres2bw(rangeres,c,"
        "'RangeBroadening',rb)\nپهنای باند از تفکیک‌پذیری برد: "
        "bw=c*rb/(2*rangeres).\nمثال: b = rangeres2bw(150)",
        (-1, 1))
    add("freq2wavelen", b_freq2wavelen,
        "wavelen = freq2wavelen(freq) یا [wavelen,c] = "
        "freq2wavelen(freq,c)\nطول موج از بسامد: wavelen=c/freq "
        "(پیش‌فرض c سرعت نور).\n"
        "مثال: l = freq2wavelen(3e9)", (-1, 2))
    add("wavelen2freq", b_wavelen2freq,
        "freq = wavelen2freq(wavelen) یا [freq,c] = "
        "wavelen2freq(wavelen,c)\nبسامد از طول موج: "
        "freq=c/wavelen.\nمثال: f = wavelen2freq(0.1)", (-1, 2))
    add("physconst", b_physconst,
        "const = physconst(name)\nثابت فیزیکی SI: 'LightSpeed' "
        "برابر 299792458 و 'Boltzmann' برابر 1.3806504e-23 و "
        "'EarthRadius' برابر 6371000.\n"
        "مثال: c = physconst('LightSpeed')", (-1, 1))
    add("range2beat", b_range2beat,
        "fb = range2beat(r,slope) یا range2beat(r,slope,c)\n"
        "بسامد ضربانی FMCW از برد: fb=2*r*slope/c.\n"
        "مثال: fb = range2beat(100,1.5e13)", (-1, 1))
    add("beat2range", b_beat2range,
        "r = beat2range(fb,slope) یا beat2range(fb,slope,c)\n"
        "برد از بسامد ضربانی: r=c*fb/(2*slope)؛ fb ستونی یا "
        "M×2 جفت رفت‌وبرگشت مثلثی است.\n"
        "مثال: r = beat2range(1e3,1.5e13)", (-1, 1))
    add("radialspeed", b_radialspeed,
        "v = radialspeed(tgtpos,tgtvel) یا radialspeed(tgtpos,"
        "tgtvel,sensorpos,sensorvel)\nسرعت شعاعی نسبی (مثبت "
        "هنگام نزدیک‌شدن به حسگر)؛ مکان و سرعت 3×N است.\n"
        "مثال: v = radialspeed([5000;8000;0],[-30;-45;0],"
        "[1000;1000;0])", (-1, 1))
    add("radareqsnr", b_radareqsnr,
        "SNR = radareqsnr(lambda,tgtrng,Pt,tau,Name,Value)\n"
        "SNR خروجی (dB) از معادلهٔ رادار؛ گزینه‌ها RCS و Ts و "
        "Gain و Loss و AtmosphericLoss و PropagationFactor و "
        "CustomFactor (تلف سفارشی، کاهنده). خروجی ستون J×1.\n"
        "مثال: s = radareqsnr(0.03,50e3,1e6,1e-6)", (-1, 1))
    add("radareqrng", b_radareqrng,
        "maxrng = radareqrng(lambda,SNR,Pt,tau,Name,Value)\n"
        "بیشینهٔ برد آشکارسازی؛ گزینه‌ها RCS و Ts و Gain و "
        "Loss و CustomFactor و UnitStr ('m' یا 'km' یا 'mi' "
        "یا 'nmi'). AtmosphericLoss در این تابع مستند نیست. "
        "خروجی ستون J×1.\n"
        "مثال: r = radareqrng(0.03,6,1e6,10e-6)", (-1, 1))
    add("radareqpow", b_radareqpow,
        "Pt = radareqpow(lambda,tgtrng,SNR,tau,Name,Value)\n"
        "توان اوج لازم (W) از معادلهٔ رادار؛ گزینه‌ها RCS و "
        "Ts و Gain و Loss و AtmosphericLoss و "
        "PropagationFactor و CustomFactor. خروجی ستون J×1.\n"
        "مثال: p = radareqpow(0.03,50e3,10,1e-6)", (-1, 1))
    add("rcssphere", b_rcssphere,
        "[rcspat,azout,elout] = rcssphere(r,c,fc,az,el)\n"
        "پترن RCS کره (سری دقیق Mie) بر شبکهٔ az/el و بسامد "
        "fc؛ خروجی N×M×L مترمربع.\n"
        "مثال: p = rcssphere(0.2,299792458,4.5e9,0,0)",
        (-1, 3))
    add("rcscylinder", b_rcscylinder,
        "[rcspat,azout,elout] = rcscylinder(r1,r2,height,c,fc,"
        "az,el)\nپترن RCS استوانهٔ بیضوی (نیم‌محور r1 و r2)؛ "
        "گزینهٔ model برابر 'Small Wavelength' (پیش‌فرض) یا "
        "'Knott' (فقط دایره‌ای، با درپوش‌ها).\n"
        "مثال: p = rcscylinder(0.125,0.09,1,299792458,4.5e9,"
        "0,0)", (-1, 3))
    add("rcsdisc", b_rcsdisc,
        "[rcspat,azout,elout] = rcsdisc(r,c,fc,az,el)\n"
        "پترن RCS صفحهٔ دایره‌ای تخت در صفحهٔ xy (اپتیک "
        "فیزیکی).\nمثال: p = rcsdisc(0.225,299792458,4.5e9,"
        "0,90)", (-1, 3))
    add("rcstruncone", b_rcstruncone,
        "[rcspat,azout,elout] = rcstruncone(r1,r2,height,c,fc,"
        "az,el)\nپترن RCS مخروط ناقص (r1 شعاع پایین و r2 شعاع "
        "بالا) با انتگرال اپتیک فیزیکی.\n"
        "مثال: p = rcstruncone(0.09,0.125,1,299792458,4.5e9,"
        "0,0)", (-1, 3))
    return S
