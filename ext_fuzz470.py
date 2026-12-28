"""گام ۴۷۰ — هستهٔ رادار/Phased Array (تبدیل برد و داپلر و معادلهٔ رادار).

شاهد fuzz_470.py است (سه بذر): فازینگ دیفرانسیلی در برابر
فرمول‌های مستند MathWorks و فیزیک مستقل در فازر (c=299792458،
معادلهٔ نقطه‌ای رادار با k=1.380649e-23). پیش از گام هر ۱۹ نام
نامزد غایب بودند؛ ۸ نام مستند ساخته شد و ۱۱ نام بی‌سند رد شد
(range2bw و range2rngres و rngres2bw و dop2freq و freq2dop و
صورت‌های camelCase ‏RCS؛ صورت مستند bw2rangeres و rangeres2bw و
rcssphere و rcscylinder و rcsdisc و rcstruncone است و برای گام
بعد ماند). جزئیات در fuzz470-fa.md.
"""

import math

C_LIGHT = 299792458.0
K_BOLTZ = 1.380649e-23


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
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

    def scalar(name, v, what, positive=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت است")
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

    # ---------- range / time / bandwidth / Doppler ----------
    def speed_arg(name, a, idx):
        if len(a) > idx:
            return scalar(name, a[idx], "سرعت انتشار c", positive=True)
        return C_LIGHT

    def b_range2time(it, a):
        need("range2time", a, 1, 2)
        rng = mat("range2time", a[0], "rng")
        if np.any(rng < 0):
            err("range2time", "rng نامنفی است")
        return 2.0 * rng / speed_arg("range2time", a, 1)

    def b_time2range(it, a):
        need("time2range", a, 1, 2)
        t = mat("time2range", a[0], "t")
        if np.any(t < 0):
            err("time2range", "t نامنفی است")
        return speed_arg("time2range", a, 1) * t / 2.0

    def b_bw2range(it, a):
        need("bw2range", a, 1, 2)
        bw = mat("bw2range", a[0], "bw")
        if np.any(bw <= 0):
            err("bw2range", "bw مثبت است")
        return speed_arg("bw2range", a, 1) / (2.0 * bw)

    def b_dop2speed(it, a):
        need("dop2speed", a, 2, 2)
        dps = mat("dop2speed", a[0], "dps")
        lam = scalar("dop2speed", a[1], "lambda", positive=True)
        return dps * lam

    def b_speed2dop(it, a):
        need("speed2dop", a, 2, 2)
        v = mat("speed2dop", a[0], "radvel")
        lam = scalar("speed2dop", a[1], "lambda", positive=True)
        return v / lam

    # ---------- radar equation ----------
    NV = ["RCS", "Ts", "Gain", "Loss", "AtmosphericLoss",
          "CustomFactor"]

    def parse_tgtrng(name, v):
        """Return (Rtx, Rrx) column vectors of length J."""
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
        if "AtmosphericLoss" in opts:
            a = mat(name, opts["AtmosphericLoss"],
                    "AtmosphericLoss")
            if a.size == 1:
                atm = np.full(j, 2.0 * float(a.ravel()[0]))
            elif a.shape == (1, 2) and j == 1:
                atm = np.array([a.sum()])
            elif a.shape == (j, 1):
                atm = 2.0 * a[:, 0]
            elif a.shape == (j, 2):
                atm = a.sum(axis=1)
            else:
                err(name, "AtmosphericLoss اسکالر یا J×1 یا J×2 است")
        else:
            atm = np.zeros(j)
        return rcs, ts, gt, gr, loss, custom, atm

    def base_db(lam, tau, gt, gr, rcs, ts):
        """10log10(tau Gt Gr lam^2 RCS / ((4pi)^3 k Ts)), per target."""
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
        opts = nv("radareqsnr", a[4:], NV)
        rcs, ts, gt, gr, loss, custom, atm = parse_opts(
            "radareqsnr", opts, len(rtx))
        snr = (10.0 * math.log10(pt)
               + base_db(lam, tau, gt, gr, rcs, ts)
               - 20.0 * np.log10(rtx) - 20.0 * np.log10(rrx)
               - loss - atm + custom)
        return snr.reshape(-1, 1)

    def b_radareqpow(it, a):
        need("radareqpow", a, 4)
        lam = scalar("radareqpow", a[0], "lambda", positive=True)
        rtx, rrx = parse_tgtrng("radareqpow", a[1])
        snr = vec_j("radareqpow", a[2], "SNR", len(rtx))
        tau = scalar("radareqpow", a[3], "tau", positive=True)
        opts = nv("radareqpow", a[4:], NV)
        rcs, ts, gt, gr, loss, custom, atm = parse_opts(
            "radareqpow", opts, len(rtx))
        pt_db = (snr - base_db(lam, tau, gt, gr, rcs, ts)
                 + 20.0 * np.log10(rtx) + 20.0 * np.log10(rrx)
                 + loss + atm - custom)
        return (10.0 ** (pt_db / 10.0)).reshape(-1, 1)

    UNITS = {"m": 1.0, "km": 1e3, "mi": 1609.344, "nmi": 1852.0}

    def b_radareqrng(it, a):
        need("radareqrng", a, 4)
        lam = scalar("radareqrng", a[0], "lambda", positive=True)
        snr_raw = mat("radareqrng", a[1], "SNR")
        snr = snr_raw.ravel().astype(float)
        j = len(snr)
        pt = scalar("radareqrng", a[2], "Pt", positive=True)
        tau = scalar("radareqrng", a[3], "tau", positive=True)
        opts = nv("radareqrng", a[4:], NV + ["UnitStr"])
        unit = text("radareqrng", opts["UnitStr"], "UnitStr",
                    list(UNITS)) if "UnitStr" in opts else "m"
        rcs, ts, gt, gr, loss, custom, atm = parse_opts(
            "radareqrng", opts, j)
        # geometric-mean range: R^4 = Pt * 10^(base/10) / SNRlin
        r_db = (10.0 * math.log10(pt)
                + base_db(lam, tau, gt, gr, rcs, ts)
                - snr - loss - atm + custom)
        rng = 10.0 ** (r_db / 40.0)
        return (rng / UNITS[unit]).reshape(-1, 1)

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("range2time", b_range2time,
        "t = range2time(rng) یا range2time(rng,c)\n"
        "زمان انتشار دوطرفهٔ برد rng: ‏t=2*rng/c (پیش‌فرض "
        "c=299792458).\nمثال: t = range2time(1500)", (-1, 1))
    add("time2range", b_time2range,
        "rng = time2range(t) یا time2range(t,c)\n"
        "برد از زمان انتشار دوطرفه: ‏rng=c*t/2.\n"
        "مثال: rng = time2range(1e-5)", (-1, 1))
    add("bw2range", b_bw2range,
        "rngres = bw2range(bw) یا bw2range(bw,c)\n"
        "تفکیک‌پذیری برد از پهنای باند: ‏rngres=c/(2*bw) "
        "(نام مستند تازه bw2rangeres است).\n"
        "مثال: r = bw2range(1e6)", (-1, 1))
    add("dop2speed", b_dop2speed,
        "radvel = dop2speed(dps,lambda)\n"
        "سرعت شعاعی از جابه‌جایی داپلر یک‌طرفه: "
        "radvel=dps*lambda.\nمثال: v = dop2speed(2880,0.0124)",
        (-1, 1))
    add("speed2dop", b_speed2dop,
        "dps = speed2dop(radvel,lambda)\n"
        "جابه‌جایی داپلر یک‌طرفه از سرعت شعاعی: "
        "dps=radvel/lambda.\nمثال: d = speed2dop(35.76,0.0124)",
        (-1, 1))
    add("radareqsnr", b_radareqsnr,
        "SNR = radareqsnr(lambda,tgtrng,Pt,tau,Name,Value)\n"
        "SNR خروجی (dB) از معادلهٔ رادار؛ گزینه‌ها RCS و Ts و "
        "Gain و Loss و AtmosphericLoss و CustomFactor "
        "(پیش‌فرض RCS=1 و Ts=290 و Gain=20 و Loss=0). tgtrng "
        "اسکالر یا ستونی J×1 یا دوسویهٔ J×2 است.\n"
        "مثال: s = radareqsnr(0.03,50e3,1e6,1e-6)", (-1, 1))
    add("radareqrng", b_radareqrng,
        "maxrng = radareqrng(lambda,SNR,Pt,tau,Name,Value)\n"
        "بیشینهٔ برد آشکارسازی از معادلهٔ رادار؛ گزینه‌ها RCS و "
        "Ts و Gain و Loss و AtmosphericLoss و CustomFactor و "
        "UnitStr ('m' یا 'km' یا 'mi' یا 'nmi').\n"
        "مثال: r = radareqrng(0.03,6,1e6,10e-6)", (-1, 1))
    add("radareqpow", b_radareqpow,
        "Pt = radareqpow(lambda,tgtrng,SNR,tau,Name,Value)\n"
        "توان اوج لازم (W) از معادلهٔ رادار؛ گزینه‌ها RCS و Ts "
        "و Gain و Loss و AtmosphericLoss و CustomFactor.\n"
        "مثال: p = radareqpow(0.03,50e3,10,1e-6)", (-1, 1))
    return S
