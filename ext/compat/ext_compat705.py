# -*- coding: utf-8 -*-
"""گام ۷۰۵ — سازگاری Radar Toolbox: نقص‌های D1 تا D8
گام ۷۰۲ (fuzz702-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz702؛ mr.py دست نخورد.
۹ override و ۳ نام تازهٔ مستند؛ غیبت هر ۳ نام تازه
(radarScenario و ap2beamwidth و depressionang) پیش از
ساخت در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل آن
لحظه ۵۵۶۹). قراردادها از صفحات رسمی MathWorks:
aperture2swath با r و lambda برداری و خروجی ماتریسی
سطر=r و ستون=lambda و زمین تخت
(https://au.mathworks.com/help/radar/ref/aperture2swath.html)؛
sarlen با sarlen(v,t) ماتریسی و sarlen(r) spotlight و
sarlen(r,lambda,daz,'AzimuthBroadening',1.3)=216.6667
(https://se.mathworks.com/help/radar/ref/sarlen.html)؛
sarinttime با sarinttime(v,synlen) و
sarinttime(r,lambda,v,azres)=1.4990
(https://uk.mathworks.com/help/radar/ref/sarinttime.html)؛
sarpointdopbw با نام-مقدار AzimuthBroadening و
ConeAngle و خروجی سطر=v و ستون=azres
(https://UK.mathworks.com/help/radar/ref/sarpointdopbw.html)؛
sarbeamwidth با خروجی دوم synfnbw و مثال
0.0172/0.0191 و سطر=lambda و ستون=synlen
(https://www.mathworks.com/help/radar/ref/sarbeamwidth.html)؛
ap2beamwidth با 180*lambda/(pi*d) و سطر=d و ستون=lambda
(https://se.mathworks.com/help/phased/ref/ap2beamwidth.html)؛
grazingang و depressionang با (H,R,MODEL,Re) و
TargetHeight فقط نام-مقدار و شعاع مؤثر پیش‌فرض
effearthradius برابر 8.4774e6
(http://in.mathworks.com/help/radar/ref/grazingang.html و
https://UK.mathworks.com/help/radar/ref/depressionang.html)؛
radareqsarsnr با AtmosphericLoss و PropagationFactor
اسکالر یا ستونی J×1 (یک‌طرفه) یا 1×2 یا J×2
(ارسال/دریافت) و CustomFactor اسکالر یا بردار
(https://www.mathworks.com/help/releases/R2022b/radar/ref/radareqsarsnr.html)؛
radarScenario با IsEarthCentered و UpdateRate و
StopTime و SimulationStatus=NotStarted
(https://uk.mathworks.com/help/radar/ref/radarscenario.html).
حدس‌های برچسب‌خورده: عامل مخروط 1/sin(cone) در
sarlen/sarinttime/sarbeamwidth و sin(cone) در
sarpointdopbw، پیش‌فرض‌های radarScenario
(UpdateRate=1 و StopTime=Inf و InitialAdvance='Zero')
و Platforms تهی عددی به‌جای سلول شیء. سناریو
شبیه‌سازی‌شدهٔ آشکار است (Transport) و platform و
advance و موج نیست (مرز D7).
D1 بسته: aperture2swath ماتریس r×lambda می‌دهد.
D2 نیمه‌بسته: sarlen(v,t) و spotlight با
CoherentIntegrationAngle و AzimuthBroadening و
sarinttime چهارآرگومانی و نام-مقدارهای مستند
sarpointdopbw/sarbeamwidth و خروجی دوم sarbeamwidth
افزوده شد؛ sarlen(r) بی‌زاویه (پیش‌فرض نامعلوم) و
beamloss بی‌پرانتز سنجاق‌اند.
D3 نیمه‌بسته: sin^2(cone) در sarchirprate و
sarscenedopbw از مشتق فاز داپلر می‌آید (سرعت عرضی
v*sin(cone)) و سنجاق sin^1 گام ۷۰۲ ایده‌آل حدسی بود
و ماند؛ وریفای متلب زنده نیست.
D4 نیمه‌بسته: eclipsingfactor کسر انرژی خطی است و
مثال رسمی db2pow(Fecl) آن را توان می‌خواند
(10*log10) و سنجاق 20*log10 ماند؛ beamloss ثابت
مستند گاوسی است و eclipsingloss و arrayscanloss و
beamdwellfactor و matchingloss ساخته نشدند و پین‌اند.
D5 نیمه‌بسته: depressionang افزوده شد و grazingang
شعاع مؤثر effearthradius و اعتبارسنجی ابعاد برابر و
R>=|H-TargetHeight| گرفت و صورت موضعی پنجم
نامستند و رد می‌شود و سنجاقش ماند.
D6 نیمه‌بسته: aperture2swath زمین تخت مستند است و
ap2beamwidth افزوده شد؛ انحنا در سند نیست و سنجاق
خمیده ماند.
D7 نیمه‌بسته: radarScenario عکس ساختاری با میدان
Transport='simulated-analytic' است و سنجاق ساخت
برداشته شد؛ platform و radarTransceiver و advance
و موج مرز موتور و پین‌اند.
D8 بسته: جمله‌های مسیر J×2 و 1×2 در هر سه معادلهٔ
SAR پیاده شد.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    cat = "Radar Toolbox"
    C = 299792458.0
    KB = 1.380649e-23
    RE_EFF = 8477361.54596417  # effearthradius() default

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

    def scalar(name, v, what, positive=False,
               nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر لازم است")
        x = float(a.ravel()[0])
        if positive and not x > 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

    def posvec(name, v, what):
        a = mat(name, v, what).ravel()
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

    def azb_cone(name, opts):
        azb = scalar(name, opts["AzimuthBroadening"],
                     "AzimuthBroadening", positive=True) \
            if "AzimuthBroadening" in opts else 1.0
        cone = scalar(name, opts["ConeAngle"], "ConeAngle") \
            if "ConeAngle" in opts else 90.0
        if not 0 <= cone <= 180:
            err(name, "ConeAngle در [0,180] است")
        s = abs(math.sin(math.radians(cone)))
        if s == 0:
            err(name, "ConeAngle صفر/۱۸۰ نمی‌شود")
        return azb, s

    # ---------- D1/D6 aperture2swath matrix ----------
    def b_aperture2swath(it, a):
        need("aperture2swath", a, 4)
        if len(a) != 4:
            err("aperture2swath", "aperture2swath(r,lambda,"
                "d,grazang) است")
        r = posvec("aperture2swath", a[0], "r")
        lam = posvec("aperture2swath", a[1], "lambda")
        d = mat("aperture2swath", a[2], "d").ravel()
        if np.any(d <= 0) or d.size not in (1, 2):
            err("aperture2swath", "d اسکالر یا [el az] است")
        del_ = float(d[0])
        daz = float(d[1]) if d.size == 2 else del_
        graz = scalar("aperture2swath", a[3], "grazang")
        if not 0 <= graz <= 90:
            err("aperture2swath", "grazang در [0,90] است")
        base = np.outer(r, lam)
        with np.errstate(divide="ignore"):
            swlen = base / (del_
                            * math.sin(math.radians(graz)))
        swwidth = base / daz
        return multi_out(it, [swlen, swwidth])

    def b_ap2beamwidth(it, a):
        need("ap2beamwidth", a, 2)
        d = posvec("ap2beamwidth", a[0], "d")
        lam = posvec("ap2beamwidth", a[1], "lambda")
        azb = scalar("ap2beamwidth", a[2], "azb",
                     positive=True) if len(a) >= 3 else 1.0
        if len(a) > 3:
            err("ap2beamwidth", "ap2beamwidth(d,lambda[,azb])")
        return 180.0 * azb * np.outer(1.0 / d, lam) / math.pi

    # ---------- D2 SAR geometry forms ----------
    def b_sarlen(it, a):
        need("sarlen", a, 1)
        # spotlight: sarlen(r[,Name,Value])
        if len(a) == 1 or text_of(a[1]) is not None:
            r = mat("sarlen", a[0], "r")
            if np.any(r <= 0):
                err("sarlen", "r مثبت است")
            opts = nv("sarlen", a[1:],
                      ["ConeAngle",
                       "CoherentIntegrationAngle"])
            if "CoherentIntegrationAngle" not in opts:
                err("sarlen", "CoherentIntegrationAngle "
                    "لازم است (پیش‌فرض نامعلوم)")
            ang = scalar("sarlen",
                         opts["CoherentIntegrationAngle"],
                         "CoherentIntegrationAngle")
            if not 0 <= ang <= 180:
                err("sarlen", "زاویه در [0,180] است")
            _azb, s = azb_cone("sarlen", opts)
            return 2.0 * r * math.tan(
                math.radians(ang) / 2.0) / s
        if len(a) == 2:
            # sarlen(v,t): rows v, columns t
            v = posvec("sarlen", a[0], "v")
            t = posvec("sarlen", a[1], "t")
            return np.outer(v, t)
        # stripmap sarlen(r,lambda,daz[,Name,Value]):
        # rows r, columns daz
        r = posvec("sarlen", a[0], "r")
        lam = posvec("sarlen", a[1], "lambda")
        daz = posvec("sarlen", a[2], "daz")
        opts = nv("sarlen", a[3:],
                  ["ConeAngle", "AzimuthBroadening"])
        azb, s = azb_cone("sarlen", opts)
        if lam.size == 1:
            rl = r * float(lam[0])
        elif lam.size == r.size:
            rl = r * lam
        else:
            err("sarlen", "lambda اسکالر یا هم‌طول r است")
        return azb * np.outer(rl, 1.0 / daz) / s

    def b_sarinttime(it, a):
        need("sarinttime", a, 2)
        if len(a) == 2:
            v = posvec("sarinttime", a[0], "v")
            length = posvec("sarinttime", a[1], "synlen")
            return np.outer(1.0 / v, length)
        need("sarinttime", a, 4)
        r = posvec("sarinttime", a[0], "r")
        lam = scalar("sarinttime", a[1], "lambda",
                     positive=True)
        v = scalar("sarinttime", a[2], "v", positive=True)
        azres = posvec("sarinttime", a[3], "azres")
        opts = nv("sarinttime", a[4:],
                  ["ConeAngle", "AzimuthBroadening"])
        azb, s = azb_cone("sarinttime", opts)
        return azb * np.outer(r * lam / (2.0 * v * s),
                              1.0 / azres)

    def b_sarpointdopbw(it, a):
        need("sarpointdopbw", a, 2)
        v = posvec("sarpointdopbw", a[0], "v")
        azres = posvec("sarpointdopbw", a[1], "azres")
        opts = nv("sarpointdopbw", a[2:],
                  ["ConeAngle", "AzimuthBroadening"])
        azb, s = azb_cone("sarpointdopbw", opts)
        return azb * s * np.outer(v, 1.0 / azres)

    def b_sarbeamwidth(it, a):
        need("sarbeamwidth", a, 2)
        lam = posvec("sarbeamwidth", a[0], "lambda")
        length = posvec("sarbeamwidth", a[1], "synlen")
        opts = nv("sarbeamwidth", a[2:],
                  ["ConeAngle", "AzimuthBroadening"])
        azb, s = azb_cone("sarbeamwidth", opts)
        fnbw = np.degrees(np.outer(lam, 1.0 / length)
                          / (2.0 * s))
        return multi_out(it, [azb * fnbw, fnbw])

    # ---------- D5 grazing / depression ----------
    def earth_angles(name, a):
        need(name, a, 2)
        h = mat(name, a[0], "H")
        rng = mat(name, a[1], "R")
        if np.any(rng <= 0):
            err(name, "R مثبت است")
        rest = list(a[2:])
        model = "Curved"
        re = RE_EFF
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip() in ("Flat", "Curved"):
            model = text_of(rest.pop(0)).strip()
            if rest and text_of(rest[0]) is None:
                re = scalar(name, rest.pop(0), "Re",
                            positive=True)
        opts = nv(name, rest, ["Model", "TargetHeight"])
        if "Model" in opts:
            model = text_of(opts["Model"])
            if model not in ("Flat", "Curved"):
                err(name, "Model Flat/Curved است")
        tgt = mat(name, opts["TargetHeight"],
                  "TargetHeight") if "TargetHeight" in opts \
            else np.zeros(1)
        # documented: nonscalar H/R/TargetHeight equal dims
        shapes = [x.shape for x in (h, rng, tgt)
                  if x.size > 1]
        if shapes and any(s != shapes[0] for s in shapes):
            err(name, "ابعاد H و R و TargetHeight برابر است")
        try:
            h, rng, tgt = np.broadcast_arrays(h, rng, tgt)
        except ValueError:
            err(name, "ابعاد ورودی‌ها سازگار نیست")
        if np.any(rng < np.abs(h - tgt)):
            err(name, "R از اختلاف ارتفاع کمتر است")
        return h, rng, tgt, model, re

    def b_grazingang(it, a):
        h, rng, tgt, model, re = earth_angles(
            "grazingang", a)
        if model == "Flat":
            return np.degrees(np.arcsin((h - tgt) / rng))
        rs, rt = re + h, re + tgt
        cosang = (rt ** 2 + rs ** 2 - rng ** 2) / (2 * rt * rs)
        if np.any(np.abs(cosang) > 1):
            err("grazingang", "R بیرون بازهٔ افق است")
        theta = np.arccos(cosang)
        return np.degrees(np.arctan2(
            rs * np.cos(theta) - rt, rs * np.sin(theta)))

    def b_depressionang(it, a):
        h, rng, tgt, model, re = earth_angles(
            "depressionang", a)
        if model == "Flat":
            return np.degrees(np.arcsin((h - tgt) / rng))
        rs, rt = re + h, re + tgt
        cosang = (rt ** 2 + rs ** 2 - rng ** 2) / (2 * rt * rs)
        if np.any(np.abs(cosang) > 1):
            err("depressionang", "R بیرون بازهٔ افق است")
        theta = np.arccos(cosang)
        return np.degrees(np.arctan2(
            rs - rt * np.cos(theta), rt * np.sin(theta)))

    # ---------- D8 SAR equation path terms Jx2 ----------
    EQ_NV = ["RCS", "Ts", "Gain", "Loss", "AtmosphericLoss",
             "PropagationFactor", "CustomFactor"]
    UNITS = {"m": 1.0, "km": 1e3, "mi": 1609.344,
             "nmi": 1852.0}

    def eq_opts(name, opts, j):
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

        def path(key):
            # scalar/column J: one-way, doubled;
            # 1x2 or Jx2: transmit + receive
            if key not in opts:
                return np.zeros(j)
            a = mat(name, opts[key], key)
            if a.size == 1:
                return np.full(j, 2.0 * float(a.ravel()[0]))
            if a.shape == (1, 2):
                return np.full(j, float(a.sum()))
            if a.ndim == 2 and a.shape == (j, 2):
                return a.sum(axis=1)
            if a.size == j:
                return 2.0 * a.ravel().astype(float)
            err(name, f"{key} اسکالر یا J×1 یا 1×2 یا "
                      f"J×2 است")

        rcs = vec("RCS", 1.0, positive=True)
        ts = scalar(name, opts["Ts"], "Ts", positive=True) \
            if "Ts" in opts else 290.0
        gt = gr = 20.0
        if "Gain" in opts:
            g = mat(name, opts["Gain"], "Gain")
            if g.size == 1:
                gt = gr = float(g.ravel()[0])
            elif g.shape == (1, 2):
                gt, gr = float(g[0, 0]), float(g[0, 1])
            else:
                err(name, "Gain اسکالر یا [Gt Gr] است")
        adj = (-vec("Loss", 0.0)
               - path("AtmosphericLoss")
               + path("PropagationFactor")
               + vec("CustomFactor", 0.0))
        return rcs, ts, gt, gr, adj

    def parse_range(name, v):
        a = mat(name, v, "r")
        if np.any(a <= 0):
            err(name, "r مثبت است")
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

    def sar_base_db(lam, tau, gt, gr, rcs, ts, rg, ag):
        return (10.0 * np.log10(
            tau * 10.0 ** ((gt + gr) / 10.0) * lam ** 2 * rcs
            / ((4.0 * math.pi) ** 3 * KB * ts)) + rg + ag)

    def col(a):
        return np.asarray(a, dtype=float).ravel().reshape(-1, 1)

    def stretch(name, rtx, rrx, x, what):
        j = max(len(rtx), x.size)
        rtx = np.resize(rtx, j) if len(rtx) == 1 else rtx
        rrx = np.resize(rrx, j) if len(rrx) == 1 else rrx
        x = np.resize(x, j) if x.size == 1 else x
        if len(rtx) != j or x.size != j:
            err(name, f"طول r و {what} سازگار نیست")
        return rtx, rrx, x, j

    def b_radareqsarsnr(it, a):
        need("radareqsarsnr", a, 6)
        rtx, rrx = parse_range("radareqsarsnr", a[0])
        lam = scalar("radareqsarsnr", a[1], "lambda",
                     positive=True)
        pt = mat("radareqsarsnr", a[2], "pt").ravel()
        if np.any(pt <= 0):
            err("radareqsarsnr", "pt مثبت است")
        tau = scalar("radareqsarsnr", a[3], "tau",
                     positive=True)
        rg = scalar("radareqsarsnr", a[4], "rnggain")
        ag = scalar("radareqsarsnr", a[5], "azgain")
        opts = nv("radareqsarsnr", a[6:], EQ_NV)
        rtx, rrx, pt, j = stretch("radareqsarsnr",
                                  rtx, rrx, pt, "pt")
        rcs, ts, gt, gr, adj = eq_opts("radareqsarsnr",
                                       opts, j)
        return col(10.0 * np.log10(pt)
                   + sar_base_db(lam, tau, gt, gr, rcs, ts,
                                 rg, ag)
                   - 20.0 * np.log10(rtx)
                   - 20.0 * np.log10(rrx) + adj)

    def b_radareqsarpow(it, a):
        need("radareqsarpow", a, 6)
        rtx, rrx = parse_range("radareqsarpow", a[0])
        lam = scalar("radareqsarpow", a[1], "lambda",
                     positive=True)
        snr = mat("radareqsarpow", a[2], "snr").ravel()
        tau = scalar("radareqsarpow", a[3], "tau",
                     positive=True)
        rg = scalar("radareqsarpow", a[4], "rnggain")
        ag = scalar("radareqsarpow", a[5], "azgain")
        opts = nv("radareqsarpow", a[6:], EQ_NV)
        rtx, rrx, snr, j = stretch("radareqsarpow",
                                   rtx, rrx, snr, "snr")
        rcs, ts, gt, gr, adj = eq_opts("radareqsarpow",
                                       opts, j)
        pt_db = (snr - sar_base_db(lam, tau, gt, gr, rcs,
                                   ts, rg, ag)
                 + 20.0 * np.log10(rtx)
                 + 20.0 * np.log10(rrx) - adj)
        return col(10.0 ** (pt_db / 10.0))

    def b_radareqsarrng(it, a):
        need("radareqsarrng", a, 6)
        lam = scalar("radareqsarrng", a[0], "lambda",
                     positive=True)
        snr = mat("radareqsarrng", a[1], "snr").ravel()
        pt = mat("radareqsarrng", a[2], "pt").ravel()
        if np.any(pt <= 0):
            err("radareqsarrng", "pt مثبت است")
        tau = scalar("radareqsarrng", a[3], "tau",
                     positive=True)
        rg = scalar("radareqsarrng", a[4], "rnggain")
        ag = scalar("radareqsarrng", a[5], "azgain")
        opts = nv("radareqsarrng", a[6:],
                  EQ_NV + ["UnitStr", "unitstr"])
        j = max(snr.size, pt.size)
        snr = np.resize(snr, j) if snr.size == 1 else snr
        pt = np.resize(pt, j) if pt.size == 1 else pt
        if snr.size != j or pt.size != j:
            err("radareqsarrng", "طول snr و pt سازگار نیست")
        rcs, ts, gt, gr, adj = eq_opts("radareqsarrng",
                                       opts, j)
        unit = 1.0
        for k in ("UnitStr", "unitstr"):
            if k in opts:
                u = text_of(opts[k])
                if u is None or u.strip() not in UNITS:
                    err("radareqsarrng",
                        "UnitStr یکی از m/km/mi/nmi است")
                unit = UNITS[u.strip()]
        r_db = (10.0 * np.log10(pt)
                + sar_base_db(lam, tau, gt, gr, rcs, ts,
                              rg, ag) - snr + adj)
        return col(10.0 ** (r_db / 40.0) / unit)

    # ---------- D7 radarScenario snapshot ----------
    def b_radar_scenario(it, a):
        opts = nv("radarScenario", a,
                  ["IsEarthCentered", "UpdateRate",
                   "StopTime", "InitialAdvance"])
        f = {
            "IsEarthCentered": np.array([[0.0]]),
            "UpdateRate": np.array([[1.0]]),
            "StopTime": np.array([[np.inf]]),
            "SimulationTime": np.array([[0.0]]),
            "SimulationStatus": "NotStarted",
            "InitialAdvance": "Zero",
            "Platforms": np.zeros((0, 0)),
            "Transport": "simulated-analytic",
        }
        if "IsEarthCentered" in opts:
            v = opts["IsEarthCentered"]
            t = text_of(v)
            if t is not None:
                if t.strip() not in ("true", "false"):
                    err("radarScenario",
                        "IsEarthCentered منطقی است")
                f["IsEarthCentered"] = np.array(
                    [[1.0 if t.strip() == "true" else 0.0]])
            else:
                f["IsEarthCentered"] = np.array(
                    [[1.0 if scalar("radarScenario", v,
                                     "IsEarthCentered")
                      else 0.0]])
        if "UpdateRate" in opts:
            f["UpdateRate"] = np.array([[
                scalar("radarScenario", opts["UpdateRate"],
                       "UpdateRate", nonnegative=True)]])
        if "StopTime" in opts:
            f["StopTime"] = np.array([[
                scalar("radarScenario", opts["StopTime"],
                       "StopTime", positive=True)]])
        if "InitialAdvance" in opts:
            t = text_of(opts["InitialAdvance"])
            if t is None or t.strip() not in (
                    "Zero", "UpdateInterval"):
                err("radarScenario",
                    "InitialAdvance Zero/UpdateInterval است")
            f["InitialAdvance"] = t.strip()
        return StructArray(list(f), [[f]])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("aperture2swath", b_aperture2swath,
        "[swlen,swwidth] = aperture2swath(r,lambda,d,"
        "grazang)\nابعاد نوار روی زمین تخت؛ سطر=r و "
        "ستون=lambda (m).\nمثال: "
        "[a,b]=aperture2swath(10e3,299792458/16.7e9,"
        "[3 4],30); s=a+b", (-1, 2))
    reg("ap2beamwidth", b_ap2beamwidth,
        "rlhpbw = ap2beamwidth(d,lambda[,azb])\nپهنای پرتو "
        "نیم‌توان روزنه (deg)؛ سطر=d و ستون=lambda.\n"
        "مثال: s=ap2beamwidth(2,0.03)")
    reg("sarlen", b_sarlen,
        "len = sarlen(v,t) | sarlen(r,lambda,daz) | "
        "sarlen(r,'CoherentIntegrationAngle',ang)\nطول "
        "روزنهٔ مصنوعی SAR (m).\nمثال: "
        "s=sarlen(10e3,0.05,3,'AzimuthBroadening',1.3)")
    reg("sarinttime", b_sarinttime,
        "t = sarinttime(v,synlen) | "
        "sarinttime(r,lambda,v,azres)\nزمان انتگرال‌گیری "
        "SAR (s).\nمثال: s=sarinttime(100,149.9)")
    reg("sarpointdopbw", b_sarpointdopbw,
        "bw = sarpointdopbw(v,azres[,Name,Value])\nپهنای "
        "باند داپلر نقطهٔ SAR (Hz)؛ سطر=v و ستون=azres.\n"
        "مثال: s=sarpointdopbw(100,1)")
    reg("sarbeamwidth", b_sarbeamwidth,
        "[synhpbw,synfnbw] = sarbeamwidth(lambda,synlen"
        "[,Name,Value])\nپهنای پرتو مصنوعی SAR (deg)؛ "
        "سطر=lambda و ستون=synlen.\nمثال: "
        "s=sarbeamwidth(0.03,150)", (-1, 2))
    reg("grazingang", b_grazingang,
        "ang = grazingang(H,R[,model[,Re]]"
        "[,'TargetHeight',tgt])\nزاویهٔ چرا روی سطح "
        "(deg).\nمثال: s=grazingang(5000,10e3,'Flat')")
    reg("depressionang", b_depressionang,
        "ang = depressionang(H,R[,model[,Re]]"
        "[,'TargetHeight',tgt])\nزاویهٔ فرود از افق حسگر "
        "(deg).\nمثال: s=depressionang(5000,10e3,'Flat')")
    reg("radareqsarsnr", b_radareqsarsnr,
        "snr = radareqsarsnr(r,lambda,pt,tau,rnggain,"
        "azgain)\nSNR تصویر SAR از معادلهٔ رادار (dB)؛ "
        "جملهٔ مسیر J×2 ارسال/دریافت.\nمثال: "
        "s=radareqsarsnr(50e3,299792458/5.3e9,5e3,"
        "0.05e-6,29.8,42.7)")
    reg("radareqsarpow", b_radareqsarpow,
        "pt = radareqsarpow(r,lambda,snr,tau,rnggain,"
        "azgain)\nتوان اوج لازم SAR (W).\nمثال: "
        "s=radareqsarpow(50e3,299792458/5.3e9,30,"
        "0.05e-6,29.8,42.7,'Gain',30)")
    reg("radareqsarrng", b_radareqsarrng,
        "rng = radareqsarrng(lambda,snr,pt,tau,rnggain,"
        "azgain)\nبرد بیشینهٔ SAR.\nمثال: "
        "s=radareqsarrng(299792458/5.3e9,30,5e3,"
        "0.05e-6,29.8,42.7,'Gain',30,'UnitStr','km')")
    reg("radarScenario", b_radar_scenario,
        "scene = radarScenario([Name,Value])\nعکس ساختاری "
        "سناریوی رادار (شبیه‌سازی‌شدهٔ آشکار؛ سکو و موج "
        "نیست).\nمثال: sc=radarScenario('UpdateRate',100,"
        "'StopTime',1.2); s=sc.UpdateRate")
    return S
