"""گام ۴۹۸ — هستهٔ Phased Array System Toolbox (لاین ۲).

بردار هدایت و وزن‌های شکل‌دهی پرتو و تخمین جهت ورود و
کوواریانس حسگر و آزمون‌های AIC/MDL: steervec و cbfweights و
mvdrweights و lcmvweights و sensorcov و musicdoa و espritdoa
و rootmusicdoa و aictest و mdltest، به‌علاوهٔ phasedelay که
سند MathWorks آن را تأخیر فاز فیلتر دیجیتال (Signal
Processing) تعریف می‌کند نه آرایهٔ فازی. سند هر نام پیش از
ساخت از صفحه‌های رسمی MathWorks خوانده شد؛ قراردادها و
مثال‌های مستند در fuzz498-fa.md آمده است. شاهد fuzz_498.py
است. ترتیب خروجی DOAها صعودی است (مثال‌های مستند ترتیب
ثابتی نشان نمی‌دهند؛ نقص D2) و مقیاس طیف MUSIC و فرمول
forward-backward آزمون‌ها حدس این لاین است (D3 و D4).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "رادار و آرایهٔ فازی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.dtype == object:
            err(name, f"{what} ماتریس عددی است")
        a = a.astype(complex) if np.iscomplexobj(a) \
            else a.astype(float)
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس عددی است")
        return a

    def rmat(name, v, what):
        a = mat(name, v, what)
        if np.iscomplexobj(a) and np.any(a.imag != 0):
            err(name, f"{what} حقیقی است")
        return np.real(a).astype(float)

    def scalar(name, v, what):
        a = rmat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر حقیقی است")
        return float(a.ravel()[0])

    def num(x):
        return np.array([[float(x)]])

    # ---------- geometry: pos / ang / steering ----------
    def parse_pos(name, v):
        """pos: 1xN (y), 2xN (y,z) or 3xN (x,y,z), wavelengths.
        Returns 3xN coordinates."""
        p = rmat(name, v, "pos")
        if p.shape[0] not in (1, 2, 3) or p.shape[1] < 1 \
                or not np.all(np.isfinite(p)):
            err(name, "pos بردار 1xN یا ماتریس 2xN یا 3xN است")
        out = np.zeros((3, p.shape[1]))
        if p.shape[0] == 1:
            out[1] = p[0]
        elif p.shape[0] == 2:
            out[1], out[2] = p[0], p[1]
        else:
            out[:] = p
        return out

    def parse_ang(name, v):
        """ang: 1xM azimuths (elevation 0) or 2xM [az;el], deg.
        Returns (az, el) row arrays."""
        a = rmat(name, v, "ang")
        if a.shape[0] not in (1, 2) or a.shape[1] < 1 \
                or not np.all(np.isfinite(a)):
            err(name, "ang بردار 1xM یا ماتریس 2xM است")
        az = a[0]
        el = a[1] if a.shape[0] == 2 else np.zeros_like(az)
        if np.any(az < -180) or np.any(az > 180):
            err(name, "azimuth میان ‎-180 و 180 درجه است")
        if np.any(el < -90) or np.any(el > 90):
            err(name, "elevation میان ‎-90 و 90 درجه است")
        return az, el

    def steering(pos3, az, el):
        """sv = exp(+2j*pi*pos.u), u the unit arrival vector
        [cos az cos el; sin az cos el; sin el] (documented
        example values fix the sign)."""
        azr, elr = np.deg2rad(az), np.deg2rad(el)
        u = np.vstack([np.cos(azr) * np.cos(elr),
                       np.sin(azr) * np.cos(elr),
                       np.sin(elr)])
        return np.exp(2j * np.pi * (pos3.T @ u))

    def qbits(name, v):
        x = scalar(name, v, "nqbits")
        if x != int(x) or x < 0:
            err(name, "nqbits عدد صحیح نامنفی است")
        return int(x)

    def quantize_phase(w, bits):
        """Round each phase to the nearest multiple of
        2*pi/2^bits, magnitude preserved; 0 bits = no-op."""
        if bits == 0:
            return w
        step = 2 * np.pi / 2 ** bits
        ph = np.round(np.angle(w) / step) * step
        return np.abs(w) * np.exp(1j * ph)

    def steer_args(name, a, extra):
        if len(a) not in (2, 2 + extra):
            err(name, f"{name}(pos,ang) یا با ورودی افزوده")
        pos3 = parse_pos(name, a[0])
        az, el = parse_ang(name, a[1])
        return pos3, az, el

    # ---------- steervec / cbfweights ----------
    def b_steervec(it, a):
        pos3, az, el = steer_args("steervec", a, 1)
        sv = steering(pos3, az, el)
        if len(a) == 3:
            sv = quantize_phase(sv, qbits("steervec", a[2]))
        return sv

    def b_cbfweights(it, a):
        pos3, az, el = steer_args("cbfweights", a, 1)
        sv = steering(pos3, az, el)
        if len(a) == 3:
            sv = quantize_phase(sv, qbits("cbfweights", a[2]))
        return sv / pos3.shape[1]

    # ---------- sensorcov ----------
    def cov_form(name, v, n, what, allow_vector=True):
        """Scalar -> scaled identity; 1xN -> diag; NxN -> as is."""
        c = mat(name, v, what)
        if c.size == 1:
            s = c.ravel()[0]
            if s.imag != 0 or s.real < 0:
                err(name, f"{what} اسکالر نامنفی است")
            return float(s.real) * np.eye(n)
        if allow_vector and c.shape == (1, n):
            if np.iscomplexobj(c) and np.any(c.imag != 0):
                err(name, f"{what} بردار حقیقی نامنفی است")
            d = np.real(c).ravel()
            if np.any(d < 0):
                err(name, f"{what} بردار حقیقی نامنفی است")
            return np.diag(d.astype(complex))
        if c.shape == (n, n):
            return c.astype(complex)
        err(name, f"{what} اسکالر یا بردار 1x{n} یا ماتریس "
                  f"{n}x{n} است")

    def b_sensorcov(it, a):
        name = "sensorcov"
        if len(a) not in (2, 3, 4):
            err(name, "sensorcov(pos,ang[,ncov[,scov]])")
        pos3 = parse_pos(name, a[0])
        az, el = parse_ang(name, a[1])
        n, m = pos3.shape[1], len(az)
        ncov = np.zeros((n, n), dtype=complex) if len(a) < 3 \
            else cov_form(name, a[2], n, "ncov")
        scov = np.eye(m, dtype=complex) if len(a) < 4 \
            else cov_form(name, a[3], m, "scov")
        A = steering(pos3, az, el)
        return A @ scov @ A.conj().T + ncov

    # ---------- mvdrweights / lcmvweights ----------
    def solve_cov(name, cov):
        try:
            return np.linalg.inv(cov)
        except np.linalg.LinAlgError:
            err(name, "cov وارون‌پذیر نیست")

    def b_mvdrweights(it, a):
        name = "mvdrweights"
        if len(a) not in (3, 4):
            err(name, "mvdrweights(pos,ang,cov[,nqbits])")
        pos3 = parse_pos(name, a[0])
        az, el = parse_ang(name, a[1])
        n = pos3.shape[1]
        cov = mat(name, a[2], "cov").astype(complex)
        if cov.shape != (n, n):
            err(name, f"cov ماتریس {n}x{n} است")
        V = steering(pos3, az, el)
        X = solve_cov(name, cov) @ V
        denom = np.sum(np.conj(V) * X, axis=0)
        if np.any(denom == 0):
            err(name, "پاسخ MVDR صفر است")
        w = X / denom
        if len(a) == 4:
            w = quantize_phase(w, qbits(name, a[3]))
        return w

    def b_lcmvweights(it, a):
        name = "lcmvweights"
        if len(a) != 3:
            err(name, "lcmvweights(constr,resp,cov)")
        C = mat(name, a[0], "constr").astype(complex)
        resp = mat(name, a[1], "resp").astype(complex)
        cov = mat(name, a[2], "cov").astype(complex)
        n, k = C.shape
        if k < 1 or k > n:
            err(name, "شمار قیدها K میان 1 و N است")
        if resp.shape != (k, 1):
            err(name, f"resp بردار ستونی {k}x1 است")
        if cov.shape != (n, n):
            err(name, f"cov ماتریس {n}x{n} است")
        X = solve_cov(name, cov) @ C
        G = C.conj().T @ X
        try:
            lam = np.linalg.solve(G, resp)
        except np.linalg.LinAlgError:
            err(name, "ماتریس قیدها تکین است")
        return X @ lam

    # ---------- DOA estimators on a covariance matrix ----------
    def parse_R_nsig(name, a, allowed):
        if len(a) < 2 or (len(a) - 2) % 2:
            err(name, f"{name}(R,nsig[,'Name',Value])")
        R = mat(name, a[0], "R").astype(complex)
        if R.shape[0] != R.shape[1] or R.shape[0] < 2 \
                or not np.all(np.isfinite(R)):
            err(name, "R ماتریس مربعی N x N است")
        ns = scalar(name, a[1], "nsig")
        if ns != int(ns) or ns < 1 or ns >= R.shape[0]:
            err(name, "nsig عدد صحیح مثبت کوچک‌تر از N است")
        opts = name_value(name, a[2:], allowed)
        R = (R + R.conj().T) / 2
        return R, int(ns), opts

    def spacing(name, opts):
        if "ElementSpacing" not in opts:
            return 0.5
        d = scalar(name, opts["ElementSpacing"],
                   "ElementSpacing")
        if not d > 0 or not np.isfinite(d):
            err(name, "ElementSpacing اسکالر مثبت است")
        return d

    def ula_steering(n, d, ang_deg):
        pos = np.zeros((3, n))
        pos[1] = d * np.arange(n)
        return steering(pos, np.atleast_1d(ang_deg),
                        np.zeros(len(np.atleast_1d(ang_deg))))

    def b_musicdoa(it, a):
        name = "musicdoa"
        R, nsig, opts = parse_R_nsig(
            name, a, ["ScanAngles", "ElementSpacing"])
        d = spacing(name, opts)
        if "ScanAngles" in opts:
            scan = rmat(name, opts["ScanAngles"],
                        "ScanAngles").ravel()
            if scan.size < 1 or np.any(scan < -90) \
                    or np.any(scan > 90) \
                    or np.any(np.diff(scan) <= 0):
                err(name, "ScanAngles صعودی در ‎[-90,90] است")
        else:
            scan = np.arange(-90.0, 91.0)
        n = R.shape[0]
        _, V = np.linalg.eigh(R)
        En = V[:, :n - nsig]
        A = ula_steering(n, d, scan)
        denom = np.sum(np.abs(En.conj().T @ A) ** 2, axis=0)
        with np.errstate(divide="ignore"):
            spec = 1.0 / denom
        # nsig highest local maxima (endpoints included);
        # fill by height if fewer maxima than signals
        peaks = [i for i in range(len(scan))
                 if (i == 0 or spec[i] >= spec[i - 1])
                 and (i == len(scan) - 1
                      or spec[i] >= spec[i + 1])]
        peaks.sort(key=lambda i: -spec[i])
        chosen = peaks[:nsig]
        if len(chosen) < nsig:
            rest = sorted((i for i in range(len(scan))
                           if i not in chosen),
                          key=lambda i: -spec[i])
            chosen += rest[:nsig - len(chosen)]
        doas = np.sort(scan[chosen]).reshape(1, -1)
        return multi_out(it, [doas, spec.reshape(-1, 1),
                              scan.reshape(-1, 1).astype(float)])

    def b_espritdoa(it, a):
        name = "espritdoa"
        R, nsig, opts = parse_R_nsig(
            name, a, ["ElementSpacing", "RowWeighting"])
        d = spacing(name, opts)
        n = R.shape[0]
        rw = 1.0
        if "RowWeighting" in opts:
            rw = scalar(name, opts["RowWeighting"],
                        "RowWeighting")
            if not rw > 0 or rw > (n - 2) / 2:
                err(name, "RowWeighting مثبت و حداکثر "
                          "(N-2)/2 است")
        _, V = np.linalg.eigh(R)
        Us = V[:, n - nsig:]
        U1, U2 = Us[:-1], Us[1:]
        if rw != 1.0:
            idx = np.arange(n - 1)
            w = np.minimum(np.minimum(idx + 1, n - 1 - idx),
                           rw)
            U1 = U1 * w[:, None]
            U2 = U2 * w[:, None]
        _, _, Vh = np.linalg.svd(np.hstack([U1, U2]))
        Vv = Vh.conj().T
        try:
            Phi = -Vv[:nsig, nsig:] @ np.linalg.inv(
                Vv[nsig:, nsig:])
        except np.linalg.LinAlgError:
            err(name, "زیرفضای سیگنال تکین است")
        ev = np.linalg.eigvals(Phi)
        s = np.angle(ev) / (2 * np.pi * d)
        if np.any(np.abs(s) > 1 + 1e-9):
            err(name, "زاویهٔ برآوردشده بیرون از بازه است")
        ang = np.rad2deg(np.arcsin(np.clip(s, -1, 1)))
        return np.sort(ang).reshape(1, -1)

    def b_rootmusicdoa(it, a):
        name = "rootmusicdoa"
        R, nsig, opts = parse_R_nsig(name, a,
                                     ["ElementSpacing"])
        d = spacing(name, opts)
        n = R.shape[0]
        _, V = np.linalg.eigh(R)
        En = V[:, :n - nsig]
        C = En @ En.conj().T
        # D(z) = a(z)^H C a(z), a_i = z^i: coefficient of
        # z^k is sum_i C[i, i+k]
        coeff = np.array([np.sum(np.diag(C, k))
                          for k in range(-(n - 1), n)])
        roots = np.roots(coeff[::-1])
        inside = [r for r in roots if abs(r) <= 1]
        inside.sort(key=lambda r: -abs(r))
        if len(inside) < nsig:
            err(name, "ریشهٔ درون دایرهٔ واحد کم است")
        sel = np.array(inside[:nsig])
        s = np.angle(sel) / (2 * np.pi * d)
        if np.any(np.abs(s) > 1 + 1e-9):
            err(name, "زاویهٔ برآوردشده بیرون از بازه است")
        ang = np.rad2deg(np.arcsin(np.clip(s, -1, 1)))
        return np.sort(ang).reshape(1, -1)

    # ---------- aictest / mdltest ----------
    def subspace_test(name, a, mdl):
        if len(a) not in (1, 2):
            err(name, f"{name}(X) یا {name}(X,'fb')")
        X = mat(name, a[0], "X").astype(complex)
        K, n = X.shape
        if n < 2 or K < 1 or not np.all(np.isfinite(X)):
            err(name, "X ماتریس K x N با N>=2 است")
        fb = False
        if len(a) == 2:
            t = text_of(a[1])
            if t is None or t.strip().lower() != "fb":
                err(name, "گزینه فقط 'fb' است")
            fb = True
        S = X.conj().T @ X / K
        if fb:
            J = np.eye(n)[::-1]
            S = S + J @ np.conj(S) @ J
        ev = np.linalg.eigvalsh((S + S.conj().T) / 2)
        ev = np.sort(np.real(ev))[::-1]  # descending
        floor = np.finfo(float).eps * max(ev[0], 1.0)
        ev = np.maximum(ev, floor)
        best_d, best_cost = 0, None
        for d in range(n):
            tail = ev[d:]
            ratio = np.mean(tail) / np.exp(
                np.mean(np.log(tail)))
            if mdl:
                cost = K * (n - d) * np.log(ratio) \
                    + 0.5 * d * (2 * n - d) * np.log(K) \
                    if K > 1 else K * (n - d) * np.log(ratio)
            else:
                cost = 2 * K * (n - d) * np.log(ratio) \
                    + 2 * d * (2 * n - d)
            if best_cost is None or cost < best_cost:
                best_d, best_cost = d, cost
        return num(best_d)

    # ---------- phasedelay (digital filter) ----------
    def coef_vec(name, v, what):
        c = mat(name, v, what).astype(complex)
        if min(c.shape) != 1 or c.size < 1 \
                or not np.all(np.isfinite(c)):
            err(name, f"{what} بردار ضرایب است")
        return c.ravel()

    def b_phasedelay(it, a):
        name = "phasedelay"
        if len(a) < 1 or len(a) > 5:
            err(name, "phasedelay(b,a[,n|w[,fs]]) یا "
                      "phasedelay(sos,n)")
        first = mat(name, a[0], "b")
        rest = list(a[1:])
        if first.ndim == 2 and first.shape[1] == 6 \
                and first.shape[0] >= 2 \
                and (not rest or text_of(rest[0]) is not None
                     or mat(name, rest[0], "n").size == 1
                     or min(mat(name, rest[0], "w").shape)
                     == 1):
            # second-order sections, each row [b0 b1 b2 a0 a1 a2]
            sos = first.astype(complex)
            if np.any(sos[:, 3] == 0):
                err(name, "a0 هر بخش ناصفر است")
            b = np.array([1.0 + 0j])
            den = np.array([1.0 + 0j])
            for row in sos:
                b = np.convolve(b, row[:3] / row[3])
                den = np.convolve(den, row[3:] / row[3])
        else:
            b = coef_vec(name, a[0], "b")
            den = np.array([1.0 + 0j])
            if rest and text_of(rest[0]) is None:
                m0 = mat(name, rest[0], "a")
                # a denominator vector is taken only when a
                # further argument follows or it cannot be a
                # frequency spec (grpdelay convention: the
                # second numeric argument is always `a`)
                den = coef_vec(name, rest.pop(0), "a")
            if den[0] == 0:
                err(name, "a(1) نباید صفر باشد")
        npts, w, fs, whole = 512, None, None, False
        for pos, opt in enumerate(rest):
            t = text_of(opt)
            if t is not None:
                if t.strip().lower() != "whole" or whole:
                    err(name, "گزینهٔ متنی فقط 'whole' است")
                whole = True
                continue
            m = rmat(name, opt, "n/w/fs")
            if m.size == 1 and pos == 0 and w is None:
                v = float(m.ravel()[0])
                if v != int(v) or v < 1:
                    err(name, "n عدد صحیح مثبت است")
                npts = int(v)
            elif m.size == 1 and fs is None and pos > 0:
                fs = float(m.ravel()[0])
                if not fs > 0 or not np.isfinite(fs):
                    err(name, "fs نرخ نمونه‌برداری مثبت است")
            elif w is None and min(m.shape) == 1:
                if m.size < 2:
                    err(name, "w دست‌کم دو عنصر دارد")
                w = m.ravel()
            else:
                err(name, "ورودی‌ها b و a و n یا w و fs یا "
                          "'whole' اند")
        if w is None:
            span = 2 * np.pi if whole else np.pi
            w = span * np.arange(npts) / npts
            freq = w / (2 * np.pi) * fs if fs is not None \
                else w
        elif fs is not None:
            freq = w
            w = 2 * np.pi * w / fs
        else:
            freq = w
        kb = np.arange(len(b), dtype=float)
        ka = np.arange(len(den), dtype=float)
        eb = np.exp(-1j * np.outer(w, kb))
        ea = np.exp(-1j * np.outer(w, ka))
        with np.errstate(divide="ignore", invalid="ignore"):
            H = (eb @ b) / (ea @ den)
            phi = -np.unwrap(np.angle(H)) / w
        zero = w == 0
        if np.any(zero):
            # limit at w=0 is the group delay there
            gd0 = np.real(np.sum(kb * b) / np.sum(b)
                          - np.sum(ka * den) / np.sum(den))
            phi = np.where(zero, gd0, phi)
        return multi_out(it, [np.real(phi).reshape(-1, 1),
                              np.asarray(freq, dtype=float)
                              .reshape(-1, 1)])

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("steervec", b_steervec,
        "sv = steervec(pos,ang[,nqbits])\nبردار هدایت آرایه؛ "
        "pos در واحد طول موج (1xN یعنی y، ‏2xN یعنی (y,z)، "
        "‏3xN یعنی (x,y,z)) و ang آزیموت یا [az;el] درجه. "
        "nqbits فاز را کوانتیزه می‌کند.\n"
        "مثال: sv = steervec([0 0.5 1],[30 45])", (-1, 1))
    add("cbfweights", b_cbfweights,
        "wt = cbfweights(pos,ang[,nqbits])\nوزن‌های شکل‌دهندهٔ "
        "پرتو متعارف؛ برابر steervec تقسیم بر شمار عناصر.\n"
        "مثال: wt = cbfweights([0 0.5 1],30)", (-1, 1))
    add("mvdrweights", b_mvdrweights,
        "wt = mvdrweights(pos,ang,cov[,nqbits])\nوزن‌های MVDR؛ "
        "کمینهٔ توان خروجی با بهرهٔ یک در جهت ang.\n"
        "مثال: wt = mvdrweights([0 0.5 1],30,eye(3))", (-1, 1))
    add("lcmvweights", b_lcmvweights,
        "wt = lcmvweights(constr,resp,cov)\nوزن‌های LCMV؛ "
        "کمینهٔ توان با قید constr'‎*wt=resp.\n"
        "مثال: wt = lcmvweights([1;1;1],1,eye(3))", (-1, 1))
    add("sensorcov", b_sensorcov,
        "xcov = sensorcov(pos,ang[,ncov[,scov]])\nکوواریانس "
        "فضایی حسگرها؛ پیش‌فرض نویز صفر و توان سیگنال یک.\n"
        "مثال: xcov = sensorcov([0 0.5 1],[30 60])", (-1, 1))
    add("musicdoa", b_musicdoa,
        "[doas,spec,specang] = musicdoa(covmat,nsig,...)\n"
        "تخمین جهت ورود با MUSIC روی ULA؛ گزینه‌های "
        "'ScanAngles' (پیش‌فرض ‎-90:90) و 'ElementSpacing' "
        "(پیش‌فرض 0.5).\n"
        "مثال: doas = musicdoa(sensorcov((0:9)*0.5,[0 -25 30],"
        "0.3162),3)", (-1, 3))
    add("espritdoa", b_espritdoa,
        "ang = espritdoa(R,nsig[,'ElementSpacing',d])\nتخمین "
        "جهت ورود با TLS ESPRIT روی ULA؛ فاصلهٔ پیش‌فرض نیم "
        "طول موج و گزینهٔ 'RowWeighting'.\n"
        "مثال: ang = espritdoa(sensorcov((0:9)*0.5,[0 -25 30],"
        "0.3162),3)", (-1, 1))
    add("rootmusicdoa", b_rootmusicdoa,
        "ang = rootmusicdoa(R,nsig[,'ElementSpacing',d])\n"
        "تخمین جهت ورود با Root MUSIC روی ULA؛ فاصلهٔ پیش‌فرض "
        "نیم طول موج.\n"
        "مثال: ang = rootmusicdoa(sensorcov((0:9)*0.5,"
        "[0 -25 30],0.3162),3)", (-1, 1))
    add("aictest", lambda it, a: subspace_test("aictest", a,
                                               False),
        "nsig = aictest(X[,'fb'])\nبُعد زیرفضای سیگنال با "
        "معیار AIC؛ X عکس لحظه‌ای K x N و 'fb' میانگین‌گیری "
        "پیشرو-پسرو است.\n"
        "مثال: nsig = aictest(randn(300,10)+1i*randn(300,10))",
        (-1, 1))
    add("mdltest", lambda it, a: subspace_test("mdltest", a,
                                               True),
        "nsig = mdltest(X[,'fb'])\nبُعد زیرفضای سیگنال با "
        "معیار MDL؛ X عکس لحظه‌ای K x N و 'fb' میانگین‌گیری "
        "پیشرو-پسرو است.\n"
        "مثال: nsig = mdltest(randn(300,10)+1i*randn(300,10))",
        (-1, 1))
    add("phasedelay", b_phasedelay,
        "[phi,w] = phasedelay(b,a[,n|w[,fs]])\nتأخیر فاز فیلتر "
        "دیجیتال در نمونه؛ n پیش‌فرض 512 و 'whole' دایرهٔ "
        "کامل و phasedelay(sos,n) بخش‌های مرتبهٔ دو.\n"
        "مثال: [phi,w] = phasedelay([1 0.5],1,8)", (-1, 2))
    return S
