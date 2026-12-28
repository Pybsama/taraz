# -*- coding: utf-8 -*-
"""گام ۶۲۹ — سازگاری Phased Array / Radar: نقص‌های D1 تا D8 گام ۶۲۶.

D1: صورت effearthradius(R,ha,ht,...) با روش شعاع انحنای
میانگین CRPL و گزینه‌های SurfaceRefractivity و
BreakPointAltitude و BreakPointRefractivity؛ پنج مثال مستند
MathWorks در نگهبان با رواداری ۵۰۰ متر.
D2: تصحیح C2 شنیدمن بازسازی‌پذیر از یک مثال مستند نیست؛
دست‌نخورده ماند و در نگهبان و فازینگ سنجاق است (نیمه‌بسته).
D3: rangeangle با refaxes (ماتریس 3x3 یا صفحه‌های 3x3xN).
D4: مدل دورایی rangeangle با صورت مستند 'two-ray' (و
'freespace')؛ پین گام ۶۲۶ با املای نامستند 'TwoRay' بود و
به صورت مستند اصلاح شد.
D5: گزینه‌های نام-مقدار horizonrange: ‏EffectiveEarthRadius
و SurfaceHeight (دومی از مثال رسمی MathWorks).
D6: cart2sphvec و sph2cartvec با صفحه‌های 3xNxM و az و el
برداری طول M (صورت مستند)؛ پین گام ۶۲۶ صورت ستونی نامستند
می‌خواست و به صورت صفحه‌ای مستند اصلاح شد.
D7: ترتیب ستون‌های azelaxes همان [e_R و e_az و e_el] ساخت
۶۲۶ است؛ شاهد آن کاربرد مستند به‌عنوان OrientationAxes و
همانی در az=el=0 است و پین وارونهٔ گام ۶۲۶ اصلاح شد؛ کد
دست نخورد.
D8: npwgnthresh با pfa آرایه‌ای (ابرمجموعهٔ خانه بر قرارداد
اسکالر مستند) و سازگار عنصری با صورت اسکالر؛ dB برای
pfa>=0.5 در real و coherent علامت erfcinv را از دست می‌دهد
و مستندات 'linear' را راه آن می‌دانند.
شش override و صفر نام تازه؛ صورت‌های پیشین عیناً به نسخهٔ
۶۲۶ سپرده می‌شوند تا فازینگ دست نخورد. ثبت با glob خودکار
ext_compat*.py؛ mr.py دست نخورد.
"""

import math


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

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "آرایهٔ فازی و رادار"
    R_EARTH = 6371000.0
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۲۹: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۲۹: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args):
        return ORIG[name](it, list(args))

    def mat(name, v, what="ورودی"):
        if isinstance(v, SparseArray):
            v = v.full()
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی متناهی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def nv(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip().lower() not in allowed:
                err(name, f"گزینهٔ ناشناخته: {k}")
            out[k.strip().lower()] = args[i + 1]
        return out

    # ---------- D1: effearthradius CRPL ----------
    def crpl_radius(rng, ha, ht, ns, hb, nb):
        # N(h) = ns*exp(-h/Hb), Hb = hb/ln(ns/nb); mean radius
        # of curvature rho over [ha,ht], divided by cos(psi)
        # with psi the spherical-chord elevation at the radar;
        # k = 1/(1 - R_earth/rho).  Matches the five documented
        # MathWorks examples to <= 2e2 m (guard test_compat629).
        if ns == nb:
            return R_EARTH
        Hb = hb / math.log(ns / nb)
        if ht == ha:
            rho = Hb / (1e-6 * ns) * math.exp(ha / Hb)
        else:
            rho = (Hb ** 2 / (1e-6 * ns)
                   * (math.exp(ht / Hb) - math.exp(ha / Hb))
                   / (ht - ha))
        ct = ((R_EARTH + ha) ** 2 + (R_EARTH + ht) ** 2
              - rng ** 2) / (2 * (R_EARTH + ha)
                             * (R_EARTH + ht))
        th = math.acos(max(-1.0, min(1.0, ct)))
        if th == 0:
            psi = math.asin(max(-1.0, min(1.0,
                                          (ht - ha) / rng)))
        else:
            psi = math.atan2(
                (R_EARTH + ht) * math.cos(th) - (R_EARTH + ha),
                (R_EARTH + ht) * math.sin(th))
        rho = rho / math.cos(psi)
        return R_EARTH / (1.0 - R_EARTH / rho)

    def b_effearthradius(it, a):
        name = "effearthradius"
        nums = []
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            nums.append(a[i])
            i += 1
        if len(nums) <= 1:
            return call_orig(name, it, a)
        if len(nums) != 3:
            err(name, "effearthradius(refgrad) یا "
                      "effearthradius(R,ha,ht,...)")
        opts = nv(name, a[i:], {"surfacerefractivity",
                                "breakpointaltitude",
                                "breakpointrefractivity"})
        vecs = []
        for v, w in zip(nums, ("R", "ha", "ht")):
            x = mat(name, v, w)
            if x.ndim != 2 or min(x.shape) != 1:
                err(name, f"{w} اسکالر یا بردار سطری است")
            vecs.append(x.ravel(order="F"))
        m = max(len(x) for x in vecs)
        for j, x in enumerate(vecs):
            if len(x) == 1:
                vecs[j] = np.full(m, x[0])
            elif len(x) != m:
                err(name, "طول R و ha و ht یکسان است")
        rng, ha, ht = vecs
        if np.any(rng <= 0):
            err(name, "R مثبت است")
        ns = scalar(name, opts["surfacerefractivity"],
                    "SurfaceRefractivity") \
            if "surfacerefractivity" in opts else 313.0
        if ns <= 0:
            err(name, "SurfaceRefractivity مثبت است")
        high = bool(np.any(ha > 9144) or np.any(ht > 9144))
        hb = scalar(name, opts["breakpointaltitude"],
                    "BreakPointAltitude") \
            if "breakpointaltitude" in opts \
            else (12192.0 if high else 9144.0)
        nb = scalar(name, opts["breakpointrefractivity"],
                    "BreakPointRefractivity") \
            if "breakpointrefractivity" in opts \
            else (66.65 if high else 102.9)
        if hb <= 0 or nb <= 0:
            err(name, "نقطهٔ شکست مثبت است")
        re = np.array([[crpl_radius(r, x, y, ns, hb, nb)
                        for r, x, y in zip(rng, ha, ht)]])
        return multi_out(it, [re, re / R_EARTH])

    # ---------- D5: horizonrange name-value ----------
    def b_horizonrange(it, a):
        name = "horizonrange"
        nums = []
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            nums.append(a[i])
            i += 1
        if i == len(a):
            return call_orig(name, it, a)
        if not 1 <= len(nums) <= 2:
            err(name, "rng = horizonrange(ha,ht,...)")
        opts = nv(name, a[i:], {"effectiveearthradius",
                                "surfaceheight"})
        ha = mat(name, nums[0], "ha")
        ht = mat(name, nums[1], "ht") if len(nums) == 2 \
            else np.zeros((1, 1))
        if np.any(ha < 0) or np.any(ht < 0):
            err(name, "ارتفاع‌ها نامنفی‌اند")
        if "effectiveearthradius" in opts:
            re = scalar(name, opts["effectiveearthradius"],
                        "EffectiveEarthRadius")
            if re <= 0:
                err(name, "EffectiveEarthRadius مثبت است")
        else:
            re = R_EARTH / (1.0 - 39e-9 * R_EARTH)
        surf = scalar(name, opts["surfaceheight"],
                      "SurfaceHeight") \
            if "surfaceheight" in opts else 0.0
        if surf < 0:
            err(name, "SurfaceHeight نامنفی است")

        def tangent(h):
            return np.sqrt(np.maximum(
                0.0, (re + h) ** 2 - (re + surf) ** 2))

        return tangent(ha) + tangent(ht)

    # ---------- D3/D4: rangeangle refaxes + two-ray ----------
    def azel_from_dir(d):
        return np.vstack([
            np.rad2deg(np.arctan2(d[1], d[0])),
            np.rad2deg(np.arcsin(np.clip(d[2], -1, 1)))])

    def b_rangeangle(it, a):
        name = "rangeangle"
        if len(a) <= 2 and all(text_of(x) is None for x in a):
            return call_orig(name, it, a)
        if not 1 <= len(a) <= 4:
            err(name, "[rng,ang] = rangeangle(pos,refpos,"
                      "refaxes,model)")
        model = "freespace"
        args = list(a)
        if text_of(args[-1]) is not None:
            model = text_of(args[-1]).strip().lower()
            args = args[:-1]
            if model not in ("freespace", "two-ray"):
                err(name, f"مدل ناشناخته: {model}")
        if not 1 <= len(args) <= 3:
            err(name, "[rng,ang] = rangeangle(pos,refpos,"
                      "refaxes,model)")
        pos = mat(name, args[0], "pos")
        if pos.ndim != 2 or pos.shape[0] != 3:
            err(name, "pos ماتریس 3xN است")
        ref = mat(name, args[1], "refpos") if len(args) >= 2 \
            else np.zeros((3, 1))
        if ref.ndim != 2 or ref.shape[0] != 3:
            err(name, "refpos ماتریس 3xN است")
        n = max(pos.shape[1], ref.shape[1])
        if pos.shape[1] == 1:
            pos = np.tile(pos, (1, n))
        if ref.shape[1] == 1:
            ref = np.tile(ref, (1, n))
        if pos.shape[1] != n or ref.shape[1] != n:
            err(name, "ابعاد pos و refpos ناسازگار است")
        axes = None
        if len(args) == 3:
            ax = mat(name, args[2], "refaxes")
            if ax.ndim == 2 and ax.shape == (3, 3):
                axes = np.tile(ax[:, :, None], (1, 1, n))
            elif ax.ndim == 3 and ax.shape[:2] == (3, 3) \
                    and ax.shape[2] in (1, n):
                axes = np.tile(ax, (1, 1, n // ax.shape[2]))
            else:
                err(name, "refaxes ماتریس 3x3 یا 3x3xN است")

        def path(d):
            rng = np.sqrt(np.sum(d ** 2, axis=0))
            local = d
            if axes is not None:
                local = np.einsum("jik,jk->ik", axes, d)
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                ang = azel_from_dir(
                    local / np.where(rng == 0, 1, rng))
            return rng, ang

        rng1, ang1 = path(pos - ref)
        if model == "freespace":
            return multi_out(it, [rng1.reshape(1, -1), ang1])
        mirrored = pos.copy()
        mirrored[2] = -mirrored[2]
        rng2, ang2 = path(mirrored - ref)
        rng = np.empty((1, 2 * n))
        rng[0, 0::2] = rng1
        rng[0, 1::2] = rng2
        ang = np.empty((2, 2 * n))
        ang[:, 0::2] = ang1
        ang[:, 1::2] = ang2
        return multi_out(it, [rng, ang])

    # ---------- D6: sphvec multiple bases (pages) ----------
    def sph_basis(az_deg, el_deg):
        az, el = math.radians(az_deg), math.radians(el_deg)
        return np.array([
            [-math.sin(az), math.cos(az), 0.0],
            [-math.sin(el) * math.cos(az),
             -math.sin(el) * math.sin(az), math.cos(el)],
            [math.cos(el) * math.cos(az),
             math.cos(el) * math.sin(az), math.sin(el)]])

    def sphvec(name, it, a, inverse):
        if len(a) != 3:
            err(name, f"v = {name}(v,az,el)")
        v = mat(name, a[0], "v")
        az = mat(name, a[1], "az")
        el = mat(name, a[2], "el")
        if v.ndim == 2 and az.size == 1 and el.size == 1:
            return call_orig(name, it, a)
        if v.ndim == 2:
            v = v[:, :, None]
        if v.ndim != 3 or v.shape[0] != 3:
            err(name, "v ماتریس 3xN یا آرایهٔ 3xNxM است")
        m = v.shape[2]
        azv = np.full(m, az.ravel()[0]) if az.size == 1 \
            else az.ravel(order="F")
        elv = np.full(m, el.ravel()[0]) if el.size == 1 \
            else el.ravel(order="F")
        if len(azv) != m or len(elv) != m:
            err(name, "az و el بردار طول M است")
        out = np.empty_like(v)
        for j in range(m):
            basis = sph_basis(float(azv[j]), float(elv[j]))
            out[:, :, j] = (basis.T if inverse else basis) \
                @ v[:, :, j]
        return out

    def b_cart2sphvec(it, a):
        return sphvec("cart2sphvec", it, a, inverse=False)

    def b_sph2cartvec(it, a):
        return sphvec("sph2cartvec", it, a, inverse=True)

    # ---------- D8: npwgnthresh array pfa ----------
    def b_npwgnthresh(it, a):
        name = "npwgnthresh"
        if len(a) >= 1:
            pfa0 = mat(name, a[0], "pfa")
            if pfa0.size == 1:
                return call_orig(name, it, a)
        else:
            return call_orig(name, it, a)
        if not 1 <= len(a) <= 4:
            err(name, "npwgnthresh(pfa,numpulses,dettype,"
                      "outscale)")
        pfa = pfa0
        if pfa.ndim != 2 or not np.all((pfa > 0) & (pfa < 1)):
            err(name, "pfa در بازهٔ (0,1) است")
        n = 1
        if len(a) >= 2:
            x = scalar(name, a[1], "numpulses")
            if x != int(x) or x < 1:
                err(name, "numpulses عدد صحیح مثبت است")
            n = int(x)
        det = text_of(a[2]) if len(a) >= 3 else "coherent"
        if det is None or det.strip().lower() not in (
                "real", "coherent", "noncoherent"):
            err(name, f"dettype ناشناخته: {det}")
        det = det.strip().lower()
        scale = text_of(a[3]) if len(a) == 4 else "db"
        if scale is None or scale.strip().lower() not in (
                "db", "linear"):
            err(name, f"outscale ناشناخته: {scale}")
        from scipy import special, stats
        if det == "real":
            lin = (math.sqrt(2)
                   * special.erfcinv(2 * pfa)) ** 2 / n
        elif det == "coherent":
            lin = special.erfcinv(2 * pfa) ** 2 / n
        else:
            lin = stats.gamma.isf(pfa, n) / n
        if scale.strip().lower() == "linear":
            return np.asarray(lin, dtype=float)
        if np.any(np.asarray(lin) <= 0):
            err(name, "آستانهٔ dB نامعتبر است (D8)")
        return 10 * np.log10(lin)

    override("effearthradius", b_effearthradius,
             "صورت R و ha و ht با روش شعاع انحنای میانگین "
             "CRPL و گزینه‌های SurfaceRefractivity و "
             "BreakPointAltitude و BreakPointRefractivity.")
    override("horizonrange", b_horizonrange,
             "گزینه‌های EffectiveEarthRadius و "
             "SurfaceHeight.")
    override("rangeangle", b_rangeangle,
             "محورهای محلی refaxes و مدل‌های 'freespace' و "
             "'two-ray'.")
    override("cart2sphvec", b_cart2sphvec,
             "صفحه‌های 3xNxM با az و el برداری طول M.")
    override("sph2cartvec", b_sph2cartvec,
             "صفحه‌های 3xNxM با az و el برداری طول M.")
    override("npwgnthresh", b_npwgnthresh,
             "pfa آرایه‌ای با همان شکل خروجی.")
    return S
