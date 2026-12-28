"""گام ۶۲۶ — ماندهٔ مستند Phased Array / Radar (لاین ۲).

۲۴ نام مستند و غایب در آغاز لاین (builtin=4980):
albersheim و shnidman و rocsnr و rocpfa و rocinterp و
npwgnthresh و pulsint و fspl و aperture2gain و
gain2aperture و effearthradius و horizonrange و azel2uv و
uv2azel و azel2phitheta و phitheta2azel و phitheta2uv و
uv2phitheta و cart2sphvec و sph2cartvec و azelaxes و
rangeangle و matchinggain و noisepow. قراردادها از
صفحه‌های رسمی MathWorks؛ انحراف‌ها D1 تا D8 در
fuzz626-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود.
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
    cat = "آرایهٔ فازی و رادار"
    R_EARTH = 6371000.0
    K_BOLTZ = 1.3806504e-23

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی", cx=False):
        if isinstance(v, SparseArray):
            v = v.full()
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v),
                           dtype=complex if cx else float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی متناهی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def iscal(name, v, what, lo=1):
        x = scalar(name, v, what)
        if x != int(x) or x < lo:
            err(name, f"{what} عدد صحیح مثبت است")
        return int(x)

    def col(x):
        return np.asarray(x, dtype=float).reshape(-1, 1)

    def one(x):
        return np.array([[float(x)]])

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

    def prob(name, x, what):
        if not np.all((x > 0) & (x < 1)):
            err(name, f"{what} در بازهٔ (0,1) است")
        return x

    # ---------- detection core (exact distributions) ----------
    def pd_exact(snr_db, pfa, n, sigtype):
        """Pd for per-pulse SNR (dB), false-alarm pfa, n pulses."""
        from scipy import special, stats
        chi = 10.0 ** (np.asarray(snr_db, dtype=float) / 10.0)
        pfa = np.asarray(pfa, dtype=float)
        st = sigtype.lower()
        if st == "nonfluctuatingcoherent":
            return 0.5 * special.erfc(
                special.erfcinv(2 * pfa) - np.sqrt(n * chi))
        # square-law statistic T = sum |y_i|^2 / sigma^2
        thr = stats.gamma.isf(pfa, n)  # Gamma(n,1) survival
        chi, thr = np.broadcast_arrays(chi, thr)
        if st == "nonfluctuatingnoncoherent":
            return stats.ncx2.sf(2 * thr, 2 * n, 2 * n * chi)
        if st == "swerling2":
            return special.gammaincc(n, thr / (1.0 + chi))
        if st == "swerling4":
            return special.gammaincc(2 * n,
                                     thr / ((1.0 + chi) / 2.0))
        if st in ("swerling1", "swerling3"):
            # RCS factor s: Sw1 Exp(1); Sw3 Gamma(2, 1/2).
            # Simpson quadrature over u = log(s).
            u = np.linspace(-30.0, 15.0, 4501)
            s = np.exp(u)
            if st == "swerling1":
                dens = np.exp(u - s)
            else:
                dens = 4.0 * np.exp(2 * u - 2 * s)
            vals = stats.ncx2.sf(
                2 * thr[..., None], 2 * n,
                2 * n * chi[..., None] * s) * dens
            h = u[1] - u[0]
            return (h / 3.0) * (vals[..., 0] + vals[..., -1]
                                + 4 * np.sum(vals[..., 1:-1:2],
                                             axis=-1)
                                + 2 * np.sum(vals[..., 2:-1:2],
                                             axis=-1))
        err("rocsnr", f"SignalType ناشناخته: {sigtype}")

    SIGTYPES = ("nonfluctuatingcoherent",
                "nonfluctuatingnoncoherent", "swerling1",
                "swerling2", "swerling3", "swerling4")

    def sigtype_of(name, opts):
        st = text_of(opts.get("signaltype",
                              "NonfluctuatingNoncoherent"))
        if st is None or st.strip().lower() not in SIGTYPES:
            err(name, f"SignalType ناشناخته: {st}")
        return st.strip().lower()

    def b_albersheim(it, a):
        name = "albersheim"
        if not 2 <= len(a) <= 3:
            err(name, "SNR = albersheim(Pd,Pfa,N)")
        pd = prob(name, mat(name, a[0], "Pd"), "Pd")
        pfa = prob(name, mat(name, a[1], "Pfa"), "Pfa")
        n = iscal(name, a[2], "N") if len(a) == 3 else 1
        A = np.log(0.62 / pfa)
        B = np.log(pd / (1 - pd))
        return (-5 * math.log10(n)
                + (6.2 + 4.54 / math.sqrt(n + 0.44))
                * np.log10(A + 0.12 * A * B + 1.7 * B))

    def b_shnidman(it, a):
        name = "shnidman"
        if not 2 <= len(a) <= 4:
            err(name, "SNR = shnidman(Pd,Pfa,N,Sw)")
        pd = prob(name, scalar(name, a[0], "Pd"), "Pd")
        pfa = prob(name, scalar(name, a[1], "Pfa"), "Pfa")
        n = iscal(name, a[2], "N") if len(a) >= 3 else 1
        sw = iscal(name, a[3], "Sw", lo=0) \
            if len(a) == 4 else 0
        if sw > 4:
            err(name, "Sw در {0,1,2,3,4} است")
        eta = (math.sqrt(-0.8 * math.log(4 * pfa * (1 - pfa)))
               + math.copysign(
                   math.sqrt(-0.8 * math.log(4 * pd * (1 - pd))),
                   pd - 0.5))
        alpha = 0.25 if n >= 40 else 0.0
        xinf = eta * (eta + 2 * math.sqrt(n / 2 - alpha))
        k = {0: math.inf, 1: 1.0, 2: float(n), 3: 2.0,
             4: 2.0 * n}[sw]
        c1 = 0.0 if math.isinf(k) else (
            17.7006 * pd ** 3 - 18.4496 * pd ** 2
            + 14.5339 * pd - 3.525) / k
        # C2 high-Pd correction: reconstructed form, D2.
        c2 = 0.0
        if pd > 0.872 and not math.isinf(k):
            c2 = (math.exp(27.31 * pd - 25.14) / k
                  * max(0.0, 1.0 - 0.8
                        - 0.7 * math.log10(
                            max(pfa, 1e-12)) / 10.0) / 5.0)
        return one(10 * math.log10(xinf / n) + c1 + c2)

    def b_rocsnr(it, a):
        name = "rocsnr"
        if len(a) < 1:
            err(name, "[Pd,Pfa] = rocsnr(snr,...)")
        snr = mat(name, a[0], "snr").ravel(order="F")
        opts = nv(name, a[1:], {"signaltype", "minpfa",
                                "numpoints", "numpulses"})
        st = sigtype_of(name, opts)
        minpfa = scalar(name, opts["minpfa"], "MinPfa") \
            if "minpfa" in opts else 1e-10
        if not 0 < minpfa < 1:
            err(name, "MinPfa در (0,1) است")
        npts = iscal(name, opts["numpoints"], "NumPoints") \
            if "numpoints" in opts else 101
        n = iscal(name, opts["numpulses"], "NumPulses") \
            if "numpulses" in opts else 1
        pfa = np.logspace(math.log10(minpfa), 0, npts)
        pd = np.column_stack(
            [pd_exact(s, pfa, n, st) for s in snr])
        return multi_out(it, [pd, np.tile(col(pfa),
                                          (1, len(snr)))])

    def b_rocpfa(it, a):
        name = "rocpfa"
        if len(a) < 1:
            err(name, "[Pd,SNR] = rocpfa(Pfa,...)")
        pfa = prob(name, mat(name, a[0], "Pfa")
                   .ravel(order="F"), "Pfa")
        opts = nv(name, a[1:], {"signaltype", "minsnr",
                                "maxsnr", "numpoints",
                                "numpulses"})
        st = sigtype_of(name, opts)
        lo = scalar(name, opts["minsnr"], "MinSNR") \
            if "minsnr" in opts else 0.0
        hi = scalar(name, opts["maxsnr"], "MaxSNR") \
            if "maxsnr" in opts else 20.0
        npts = iscal(name, opts["numpoints"], "NumPoints") \
            if "numpoints" in opts else 101
        n = iscal(name, opts["numpulses"], "NumPulses") \
            if "numpulses" in opts else 1
        snr = np.linspace(lo, hi, npts)
        pd = np.column_stack(
            [pd_exact(snr, p, n, st) for p in pfa])
        return multi_out(it, [pd, col(snr)])

    def b_rocinterp(it, a):
        name = "rocinterp"
        if len(a) != 4:
            err(name, "rocinterp(x,y,xq,type)")
        x = mat(name, a[0], "x")
        y = mat(name, a[1], "y")
        xq = mat(name, a[2], "xq")
        typ = text_of(a[3])
        if typ is None or typ.strip().lower() not in (
                "snr-pd", "pd-snr", "pfa-pd", "pd-pfa"):
            err(name, f"نوع ناشناخته: {typ}")
        if min(x.shape) == 1 and x.size == y.shape[0] \
                and y.shape[1] > 1:
            xv = x.ravel(order="F")
        elif x.size == y.size:
            y = y.reshape(-1, 1, order="F")
            xv = x.ravel(order="F")
        elif x.shape == y.shape:
            xv = None
        else:
            err(name, "ابعاد x و y ناسازگار است")
        out = np.full((xq.size, y.shape[1]), np.nan)
        for j in range(y.shape[1]):
            xx = xv if xv is not None else x[:, j]
            order = np.argsort(xx)
            out[:, j] = np.interp(
                xq.ravel(order="F"), xx[order],
                y[order, j], left=np.nan, right=np.nan)
        if y.shape[1] == 1:
            return out.reshape(xq.shape, order="F")
        return out

    def b_npwgnthresh(it, a):
        name = "npwgnthresh"
        if not 1 <= len(a) <= 4:
            err(name, "npwgnthresh(pfa,numpulses,dettype,"
                      "outscale)")
        pfa = prob(name, scalar(name, a[0], "pfa"), "pfa")
        n = iscal(name, a[1], "numpulses") if len(a) >= 2 else 1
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
            return one(lin)
        if lin <= 0:
            err(name, "آستانهٔ dB برای pfa>=0.5 نامعتبر است"
                      " (D8)")
        return one(10 * math.log10(lin))

    def b_pulsint(it, a):
        name = "pulsint"
        if not 1 <= len(a) <= 2:
            err(name, "Y = pulsint(X,METHOD)")
        x = mat(name, a[0], "X", cx=True)
        method = text_of(a[1]) if len(a) == 2 else "noncoherent"
        if method is None or method.strip().lower() not in (
                "coherent", "noncoherent"):
            err(name, f"METHOD ناشناخته: {method}")
        if method.strip().lower() == "coherent":
            y = np.sum(x, axis=1, keepdims=True)
            if np.all(np.imag(y) == 0):
                y = np.real(y)
            return y
        return np.sqrt(np.sum(np.abs(x) ** 2, axis=1,
                              keepdims=True))

    # ---------- propagation / antenna ----------
    def b_fspl(it, a):
        name = "fspl"
        if len(a) != 2:
            err(name, "L = fspl(R,lambda)")
        r = mat(name, a[0], "R").ravel(order="F")
        lam = mat(name, a[1], "lambda").ravel(order="F")
        if np.any(r < 0) or np.any(lam <= 0):
            err(name, "R>=0 و lambda>0 است")
        with np.errstate(divide="ignore"):
            loss = 20 * np.log10(4 * math.pi
                                 * r[:, None] / lam[None, :])
        return np.maximum(loss, 0.0)

    def b_aperture2gain(it, a):
        name = "aperture2gain"
        if len(a) != 2:
            err(name, "GdB = aperture2gain(A,lambda)")
        ap = mat(name, a[0], "A")
        lam = scalar(name, a[1], "lambda")
        if np.any(ap <= 0) or lam <= 0:
            err(name, "A و lambda مثبت‌اند")
        return 10 * np.log10(4 * math.pi * ap / lam ** 2)

    def b_gain2aperture(it, a):
        name = "gain2aperture"
        if len(a) != 2:
            err(name, "A = gain2aperture(GdB,lambda)")
        g = mat(name, a[0], "GdB")
        lam = scalar(name, a[1], "lambda")
        if lam <= 0:
            err(name, "lambda مثبت است")
        return 10 ** (g / 10.0) * lam ** 2 / (4 * math.pi)

    def eff_radius(grad):
        return R_EARTH / (1.0 + R_EARTH * grad)

    def b_effearthradius(it, a):
        name = "effearthradius"
        # numeric args then optional name-value (D3: the
        # R,ha,ht average-curvature form uses the gradient
        # model; heights do not yet affect the result)
        nums = []
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            nums.append(a[i])
            i += 1
        opts = nv(name, a[i:], {"surfacerefractivity",
                                "breakpointaltitude",
                                "breakpointrefractivity"})
        if len(nums) == 0:
            grad = -39e-9
        elif len(nums) == 1:
            grad = scalar(name, nums[0], "refgrad")
        elif len(nums) == 3:
            for v, w in zip(nums, ("R", "ha", "ht")):
                mat(name, v, w)
            grad = -39e-9
        else:
            err(name, "effearthradius(refgrad) یا "
                      "effearthradius(R,ha,ht,...)")
        re = eff_radius(grad)
        return multi_out(it, [one(re), one(re / R_EARTH)])

    def b_horizonrange(it, a):
        name = "horizonrange"
        if not 1 <= len(a) <= 2:
            err(name, "rng = horizonrange(ha,ht) (D4)")
        ha = mat(name, a[0], "ha")
        ht = mat(name, a[1], "ht") if len(a) == 2 else 0.0
        if np.any(ha < 0) or np.any(np.asarray(ht) < 0):
            err(name, "ارتفاع‌ها نامنفی‌اند")
        re = eff_radius(-39e-9)
        return (np.sqrt(2 * re * ha + ha ** 2)
                + np.sqrt(2 * re * ht
                          + np.asarray(ht) ** 2))

    def b_matchinggain(it, a):
        name = "matchinggain"
        if not 2 <= len(a) <= 3:
            err(name, "gain = matchinggain(pw,bw,lr)")
        pw = mat(name, a[0], "pw").ravel(order="F")
        bw = mat(name, a[1], "bw").ravel(order="F")
        lr = scalar(name, a[2], "lr") if len(a) == 3 else 0.0
        if np.any(pw <= 0) or np.any(bw <= 0) or lr < 0:
            err(name, "pw و bw مثبت و lr نامنفی است")
        return (10 * np.log10(pw[:, None] * bw[None, :])
                - lr)

    def b_noisepow(it, a):
        name = "noisepow"
        if not 1 <= len(a) <= 3:
            err(name, "NPOWER = noisepow(NBW,NF,REFTEMP)")
        nbw = scalar(name, a[0], "NBW")
        nf = scalar(name, a[1], "NF") if len(a) >= 2 else 0.0
        temp = scalar(name, a[2], "REFTEMP") \
            if len(a) == 3 else 290.0
        if nbw <= 0 or nf < 0 or temp < 0:
            err(name, "NBW>0 و NF و REFTEMP نامنفی‌اند")
        return one(K_BOLTZ * temp * nbw * 10 ** (nf / 10.0))

    # ---------- angle / coordinate conversions ----------
    def pair(name, v, what):
        a = mat(name, v, what)
        if a.shape[0] != 2:
            err(name, f"{what} ماتریس 2xN است")
        return a

    def dir_from_azel(azel):
        az, el = np.deg2rad(azel[0]), np.deg2rad(azel[1])
        return np.vstack([np.cos(el) * np.cos(az),
                          np.cos(el) * np.sin(az),
                          np.sin(el)])

    def azel_from_dir(d):
        return np.vstack([
            np.rad2deg(np.arctan2(d[1], d[0])),
            np.rad2deg(np.arcsin(np.clip(d[2], -1, 1)))])

    def b_azel2uv(it, a):
        name = "azel2uv"
        if len(a) != 1:
            err(name, "uv = azel2uv(azel)")
        azel = pair(name, a[0], "azel")
        if np.any(np.abs(azel[0]) > 90):
            err(name, "آزیموت در [-90,90] است")
        d = dir_from_azel(azel)
        return d[1:3]

    def b_uv2azel(it, a):
        name = "uv2azel"
        if len(a) != 1:
            err(name, "azel = uv2azel(uv)")
        uv = pair(name, a[0], "uv")
        u, v = uv[0], uv[1]
        if np.any(u ** 2 + v ** 2 > 1 + 1e-12):
            err(name, "u^2+v^2<=1 است")
        x = np.sqrt(np.maximum(0.0, 1 - u ** 2 - v ** 2))
        return azel_from_dir(np.vstack([x, u, v]))

    def b_azel2phitheta(it, a):
        name = "azel2phitheta"
        if len(a) != 1:
            err(name, "phitheta = azel2phitheta(azel)")
        d = dir_from_azel(pair(name, a[0], "azel"))
        return np.vstack([
            np.rad2deg(np.arctan2(d[2], d[1])),
            np.rad2deg(np.arccos(np.clip(d[0], -1, 1)))])

    def dir_from_phitheta(pt):
        phi, theta = np.deg2rad(pt[0]), np.deg2rad(pt[1])
        return np.vstack([np.cos(theta),
                          np.sin(theta) * np.cos(phi),
                          np.sin(theta) * np.sin(phi)])

    def b_phitheta2azel(it, a):
        name = "phitheta2azel"
        if len(a) != 1:
            err(name, "azel = phitheta2azel(phitheta)")
        return azel_from_dir(dir_from_phitheta(
            pair(name, a[0], "phitheta")))

    def b_phitheta2uv(it, a):
        name = "phitheta2uv"
        if len(a) != 1:
            err(name, "uv = phitheta2uv(phitheta)")
        return dir_from_phitheta(
            pair(name, a[0], "phitheta"))[1:3]

    def b_uv2phitheta(it, a):
        name = "uv2phitheta"
        if len(a) != 1:
            err(name, "phitheta = uv2phitheta(uv)")
        uv = pair(name, a[0], "uv")
        u, v = uv[0], uv[1]
        if np.any(u ** 2 + v ** 2 > 1 + 1e-12):
            err(name, "u^2+v^2<=1 است")
        x = np.sqrt(np.maximum(0.0, 1 - u ** 2 - v ** 2))
        return np.vstack([
            np.rad2deg(np.arctan2(v, u)),
            np.rad2deg(np.arccos(np.clip(x, -1, 1)))])

    def sph_basis(az_deg, el_deg):
        az, el = math.radians(az_deg), math.radians(el_deg)
        e_az = np.array([-math.sin(az), math.cos(az), 0.0])
        e_el = np.array([-math.sin(el) * math.cos(az),
                         -math.sin(el) * math.sin(az),
                         math.cos(el)])
        e_r = np.array([math.cos(el) * math.cos(az),
                        math.cos(el) * math.sin(az),
                        math.sin(el)])
        return e_az, e_el, e_r

    def b_cart2sphvec(it, a):
        name = "cart2sphvec"
        if len(a) != 3:
            err(name, "vs = cart2sphvec(vr,az,el) (D6)")
        vr = mat(name, a[0], "vr")
        if vr.shape[0] != 3:
            err(name, "vr ماتریس 3xN است")
        m = np.vstack(sph_basis(scalar(name, a[1], "az"),
                                scalar(name, a[2], "el")))
        return m @ vr

    def b_sph2cartvec(it, a):
        name = "sph2cartvec"
        if len(a) != 3:
            err(name, "vr = sph2cartvec(vs,az,el) (D6)")
        vs = mat(name, a[0], "vs")
        if vs.shape[0] != 3:
            err(name, "vs ماتریس 3xN است")
        m = np.vstack(sph_basis(scalar(name, a[1], "az"),
                                scalar(name, a[2], "el")))
        return m.T @ vs

    def b_azelaxes(it, a):
        name = "azelaxes"
        if len(a) != 2:
            err(name, "axes = azelaxes(az,el)")
        e_az, e_el, e_r = sph_basis(
            scalar(name, a[0], "az"), scalar(name, a[1], "el"))
        # columns [e_R, e_az, e_el]: identity at az=el=0 (D7)
        return np.column_stack([e_r, e_az, e_el])

    def b_rangeangle(it, a):
        name = "rangeangle"
        if not 1 <= len(a) <= 2:
            err(name, "[rng,ang] = rangeangle(pos,refpos)"
                      " (D5)")
        pos = mat(name, a[0], "pos")
        if pos.shape[0] != 3:
            err(name, "pos ماتریس 3xN است")
        ref = mat(name, a[1], "refpos") if len(a) == 2 \
            else np.zeros((3, 1))
        if ref.shape[0] != 3:
            err(name, "refpos ماتریس 3xN است")
        d = pos - ref
        rng = np.sqrt(np.sum(d ** 2, axis=0))
        with np.errstate(divide="ignore", invalid="ignore"):
            ang = azel_from_dir(d / np.where(rng == 0, 1, rng))
        return multi_out(it, [rng.reshape(1, -1), ang])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("albersheim", b_albersheim,
        "SNR = albersheim(Pd,Pfa,N)\nSNR لازم با معادلهٔ"
        " آلبِرسهایم (dB).\nمثال: s=albersheim(0.9,1e-6)",
        (-1, 1))
    reg("shnidman", b_shnidman,
        "SNR = shnidman(Pd,Pfa,N,Sw)\nSNR لازم با معادلهٔ"
        " شنیدمن (dB).\nمثال: s=shnidman(0.9,1e-6,10,2)",
        (-1, 1))
    reg("rocsnr", b_rocsnr,
        "[Pd,Pfa] = rocsnr(snr,'SignalType',t,'MinPfa',p,"
        "'NumPulses',N)\nمنحنی ROC بر حسب SNR.\n"
        "مثال: [pd,pfa]=rocsnr(13,'MinPfa',1e-6,"
        "'NumPoints',11); s=pd(end)", (-1, 2))
    reg("rocpfa", b_rocpfa,
        "[Pd,SNR] = rocpfa(Pfa,'SignalType',t,'NumPulses',N)"
        "\nمنحنی ROC بر حسب Pfa.\n"
        "مثال: [pd,snr]=rocpfa(1e-6,'NumPoints',11);"
        " s=pd(end)", (-1, 2))
    reg("rocinterp", b_rocinterp,
        "ipd = rocinterp(snr,pd,snrq,'snr-pd')\nدرون‌یابی"
        " منحنی ROC.\nمثال: s=rocinterp([0 10],[0.1 0.9],"
        "5,'snr-pd')", (4, 1))
    reg("npwgnthresh", b_npwgnthresh,
        "snrthresh = npwgnthresh(pfa,numpulses,dettype,"
        "outscale)\nآستانهٔ SNR آشکارسازی نیومن-پیرسون.\n"
        "مثال: s=npwgnthresh(0.01,1,'real')", (-1, 1))
    reg("pulsint", b_pulsint,
        "Y = pulsint(X,METHOD)\nانتگرال‌گیری پالس همدوس یا"
        " ناهمدوس.\nمثال: s=pulsint([3 4])", (-1, 1))
    reg("fspl", b_fspl,
        "L = fspl(R,lambda)\nتلفات مسیر فضای آزاد (dB).\n"
        "مثال: s=fspl(10000,0.03)", (2, 1))
    reg("aperture2gain", b_aperture2gain,
        "GdB = aperture2gain(A,lambda)\nبهرهٔ آنتن از"
        " روزنهٔ مؤثر.\nمثال: s=aperture2gain(3,0.1)",
        (2, 1))
    reg("gain2aperture", b_gain2aperture,
        "A = gain2aperture(GdB,lambda)\nروزنهٔ مؤثر از"
        " بهرهٔ آنتن.\nمثال: s=gain2aperture(30,0.1)",
        (2, 1))
    reg("effearthradius", b_effearthradius,
        "[Re,k] = effearthradius(refgrad)\nشعاع مؤثر زمین"
        " از گرادیان شکست.\nمثال: s=effearthradius()",
        (-1, 2))
    reg("horizonrange", b_horizonrange,
        "rng = horizonrange(ha,ht)\nبرد افق رادار از"
        " ارتفاع آنتن و هدف.\nمثال: s=horizonrange(100)",
        (-1, 1))
    reg("azel2uv", b_azel2uv,
        "uv = azel2uv(azel)\nتبدیل آزیموت/ارتفاع به u/v.\n"
        "مثال: s=azel2uv([30;0]); s=s(1)", (1, 1))
    reg("uv2azel", b_uv2azel,
        "azel = uv2azel(uv)\nتبدیل u/v به آزیموت/ارتفاع.\n"
        "مثال: s=uv2azel([0.5;0]); s=s(1)", (1, 1))
    reg("azel2phitheta", b_azel2phitheta,
        "phitheta = azel2phitheta(azel)\nتبدیل آزیموت/"
        "ارتفاع به phi/theta.\n"
        "مثال: s=azel2phitheta([0;0]); s=s(2)", (1, 1))
    reg("phitheta2azel", b_phitheta2azel,
        "azel = phitheta2azel(phitheta)\nتبدیل phi/theta"
        " به آزیموت/ارتفاع.\n"
        "مثال: s=phitheta2azel([0;90]); s=s(1)", (1, 1))
    reg("phitheta2uv", b_phitheta2uv,
        "uv = phitheta2uv(phitheta)\nتبدیل phi/theta به"
        " u/v.\nمثال: s=phitheta2uv([0;90]); s=s(1)", (1, 1))
    reg("uv2phitheta", b_uv2phitheta,
        "phitheta = uv2phitheta(uv)\nتبدیل u/v به"
        " phi/theta.\nمثال: s=uv2phitheta([1;0]); s=s(2)",
        (1, 1))
    reg("cart2sphvec", b_cart2sphvec,
        "vs = cart2sphvec(vr,az,el)\nبردار دکارتی به پایهٔ"
        " کروی.\nمثال: s=cart2sphvec([0;0;1],45,45); s=s(2)",
        (3, 1))
    reg("sph2cartvec", b_sph2cartvec,
        "vr = sph2cartvec(vs,az,el)\nبردار پایهٔ کروی به"
        " دکارتی.\nمثال: s=sph2cartvec([0;0;1],0,0); s=s(1)",
        (3, 1))
    reg("azelaxes", b_azelaxes,
        "axes = azelaxes(az,el)\nبردارهای پایهٔ کروی در"
        " ماتریس 3x3.\nمثال: s=azelaxes(0,0); s=s(1,1)",
        (2, 1))
    reg("rangeangle", b_rangeangle,
        "[rng,ang] = rangeangle(pos,refpos)\nبرد و زاویهٔ"
        " مسیر انتشار.\n"
        "مثال: [r,a]=rangeangle([1000;2000;50]); s=r",
        (-1, 2))
    reg("matchinggain", b_matchinggain,
        "gain = matchinggain(pw,bw,lr)\nبهرهٔ فیلتر منطبق"
        " (dB).\nمثال: s=matchinggain(100e-6,5e6,1.3)",
        (-1, 1))
    reg("noisepow", b_noisepow,
        "NPOWER = noisepow(NBW,NF,REFTEMP)\nتوان نویز"
        " گیرنده (W).\nمثال: s=noisepow(10e3,1,300)",
        (-1, 1))
    return S
