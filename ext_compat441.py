"""گام ۴۴۱ (Lane 1) — بستن نقص‌های D1 تا D4 خانوادهٔ
System Identification در fuzz438-fa.md.

D1: هر ۱۶ نام غایب ساخته شد: n4sid و ssest و tfest و
procest و pem و polyest و idinput و impulseest و spafdr و
ivx و ivar و getpvec و setpvec و سازنده‌های idss و idtf و
idfrd (با تبدیل میان idpoly و idss و idtf و idfrd).
D2: صورت شناسایی سیستمی predict(sys,data,k) و
detrend(iddata) با override روی نام‌های موجود (صورت fitlm
و عددی به اصل واگذار می‌شود). D3: arx چندخروجی و چندورودی
با مرتبهٔ اسکالر [na nb nk] و گزینهٔ 'IntegrateNoise'؛
n4sid و ssest نیز MIMO و پیوسته (Ts=0) هستند و tfest و
procest پیوسته‌اند. D4: class و isa و isobject برای شیءهای
شناسایی سیستم نام واقعی می‌دهند (الگوی خانه ext_compat413
و 417)؛ کلاس واقعی و متد و نمایه‌سازی شیئی همچنان نیست.

شاهد (test_compat441.py، ۱۹ تست؛ پیش از ساخت ۱۸ قرمز):
قرارداد مستند MathWorks خوانده‌شده در همین گام (نوع‌های
idinput یعنی rbs و rgs و prbs و sine با band و levels و
sinedata؛ ivx با ابزار x و افزودن خودکار تأخیرهای ورودی و
ivar با nc پیش‌فرض na؛ مرتبه‌های polyest و pem به صورت
[na nb nc nd nf nk]؛ impulseest مدل FIR از نوع idtf؛
spafdr وضوح فرکانس‌وابسته؛ n4sid گسسته و ssest و tfest و
procest پیوستهٔ پیش‌فرض با 'Ts' برای گسسته؛ ساختارهای
procest چون P1D؛ سازنده‌ها و تبدیل‌های idss و idtf و
idfrd؛ getpvec و setpvec) و مرجع‌های مستقل در نگهبان:
حل بستهٔ IV برای ivx، lstsq چندخروجی برای arx MIMO،
کمترین مربعات روند برای detrend، و بازیابی پارامتر راستین
بی‌نویز برای polyest و pem و ivar و impulseest و قطب‌های
n4sid و ssest و tfest و procest.

قراردادهای پین‌شده و مانده‌های صادقانه: شیءها struct با
فیلد Type‌اند؛ کوواریانس پارامتر و Report و گزینه‌های
*Options ساخته نشده‌اند (dpvec صفر است)؛ idinput با
شکل‌دهی FFT برای band است نه باترورث مرتبهٔ ۸ مستند و
دنبالهٔ تصادفی MATLAB بازتولید نمی‌شود (rng تراز حاکم
است)؛ impulseest کمترین مربعات بی‌تنظیم است نه کرنل TC
پیش‌فرض مستند و مرتبهٔ پیش‌فرضش min(50,max(10,N/10))
پین شده است؛ نگاشت وضوح spafdr به طول پنجره
M=clamp(round(res/(w*Ts)),5,min(500,N/4)) پین این‌جاست و
با MATLAB زنده سنجیده نشده است؛ ترتیب getpvec برای idpoly
‏[a b c d f] با حذف صفرهای تأخیر B و برای idss ستون‌محور
[A B C D K] است و پرچم free/bound نیست؛ K در n4sid و
ssest و تبدیل idpoly به idss صفر است (مدل نویز برآورد
نمی‌شود) و ssest و tfest و procest خطای شبیه‌سازی را
کمینه می‌کنند نه خطای پیش‌بینی با مدل نویز؛ arx MIMO فقط
مرتبهٔ اسکالر مشترک دارد نه ماتریس مرتبهٔ هر کانال و
compare و pe روی مدل MIMO و idss نیستند (predict هست)؛
pem(data) بی‌مرتبه با انتخاب مرتبه از مقادیر تکین هانکل
پین شده است؛ شرایط آغازین predict صفر است مگر X0 مدل
idss در شبیه‌سازی.
"""

import math
import re
import warnings


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    lazy_import = H["lazy_import"]
    cat = "شناسایی سیستم"

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)

    def err(msg):
        raise EvalError(msg)

    SYSID_TYPES = ("iddata", "idpoly", "idss", "idtf",
                   "idfrd", "idproc")
    MODEL_TYPES = ("idpoly", "idss", "idtf", "idproc")

    # ---------- generic helpers ----------

    def struct(fields):
        return StructArray(list(fields), [[fields]])

    def is_type(v, *names):
        return (isinstance(v, StructArray) and v.size == 1
                and v.data[0][0].get("Type") in names)

    def fields_of(v, fname, *names):
        if not is_type(v, *names):
            err(f"{fname}: ورودی شیء "
                + " یا ".join(names) + " باشد")
        return v.data[0][0]

    def num(v, fname, what, allow_nan=False, allow_complex=False):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim > 3:
            err(f"{fname}: {what} ماتریس عددی باشد")
        if np.iscomplexobj(a) and not allow_complex:
            err(f"{fname}: {what} حقیقی باشد")
        a = np.asarray(a, dtype=complex if allow_complex
                       else float)
        if not allow_nan and not np.all(np.isfinite(a)):
            err(f"{fname}: {what} متناهی باشد")
        return a

    def scalar(v, fname, what):
        a = num(v, fname, what)
        if a.size != 1:
            err(f"{fname}: {what} اسکالر باشد")
        return float(a.ravel()[0])

    def int_scalar(v, fname, what, lo=None):
        x = scalar(v, fname, what)
        if x != int(x) or (lo is not None and x < lo):
            err(f"{fname}: {what} صحیح معتبر باشد")
        return int(x)

    def orders_vec(v, fname, length=None):
        a = num(v, fname, "orders")
        if a.ndim != 2 or a.shape[0] != 1 or a.size == 0:
            err(f"{fname}: orders بردار سطری باشد")
        if length is not None and a.size != length:
            err(f"{fname}: orders باید {length} درایه داشته باشد")
        o = a.ravel()
        if np.any(o < 0) or np.any(o != np.round(o)):
            err(f"{fname}: مرتبه‌ها صحیح نامنفی باشند")
        return [int(x) for x in o]

    def poly(v, fname, what):
        a = num(v, fname, what)
        if a.size == 0 or a.ndim != 2 or min(a.shape) != 1:
            err(f"{fname}: {what} بردار چندجمله‌ای باشد")
        return a.ravel().astype(float)

    def name_values(args, fname, allowed):
        """Parse trailing Name,Value pairs; returns dict."""
        out = {}
        i = 0
        while i < len(args):
            key = text_of(args[i])
            if key is None or i + 1 >= len(args):
                err(f"{fname}: جفت نام-مقدار ناقص است")
            k = key.strip().lower()
            if k not in allowed:
                err(f"{fname}: گزینهٔ '{key}' پشتیبانی نمی‌شود")
            out[k] = args[i + 1]
            i += 2
        return out

    def filt(b, a, x):
        b = np.asarray(b, dtype=float).ravel()
        a = np.asarray(a, dtype=float).ravel()
        x = np.asarray(x, dtype=float).ravel()
        if a[0] == 0:
            err("filter: ضریب پیشروی مخرج صفر نباشد")
        b, a = b / a[0], a / a[0]
        y = np.zeros(len(x))
        for t in range(len(x)):
            acc = 0.0
            for i in range(len(b)):
                if t - i >= 0:
                    acc += b[i] * x[t - i]
            for i in range(1, len(a)):
                if t - i >= 0:
                    acc -= a[i] * y[t - i]
            y[t] = acc
        return y

    def lm_minimize(resid, th0, maxiter=60):
        """Levenberg-Marquardt with numeric Jacobian."""
        th = np.asarray(th0, dtype=float).copy()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            with np.errstate(all="ignore"):
                return _lm_inner(resid, th, maxiter)

    def _lm_inner(resid, th, maxiter):
            r = resid(th)
            if not np.all(np.isfinite(r)):
                err("برآورد: باقی‌ماندهٔ آغازین متناهی نیست")
            cost = float(r @ r)
            lam = 1e-3
            for _ in range(maxiter):
                if cost <= 1e-24:
                    break
                jac = np.empty((len(r), len(th)))
                for j in range(len(th)):
                    h = 1e-6 * (1 + abs(th[j]))
                    tp = th.copy()
                    tp[j] += h
                    jac[:, j] = (resid(tp) - r) / h
                step = None
                for _try in range(40):
                    g = jac.T @ jac
                    try:
                        cand = np.linalg.solve(
                            g + lam * np.diag(np.maximum(
                                np.diag(g), 1e-12)),
                            -jac.T @ r)
                    except np.linalg.LinAlgError:
                        lam *= 10
                        continue
                    rn = resid(th + cand)
                    cn = float(rn @ rn) if np.all(
                        np.isfinite(rn)) and np.max(
                        np.abs(rn)) < 1e100 else np.inf
                    if cn < cost:
                        step = (cand, rn, cn)
                        lam = max(lam / 5, 1e-12)
                        break
                    lam *= 10
                    if lam > 1e12:
                        break
                if step is None:
                    break
                cand, r, new_cost = step
                th = th + cand
                if cost - new_cost <= 1e-13 * (1 + cost):
                    cost = new_cost
                    break
                cost = new_cost
            return th, cost

    # ---------- objects ----------

    def make_data(y, u, ts):
        y = np.asarray(y, dtype=float)
        u = np.asarray(u, dtype=float)
        return struct({
            "Type": "iddata", "y": y, "u": u,
            "OutputData": y, "InputData": u,
            "Ts": np.array([[float(ts)]])})

    def parse_data(v, fname):
        f = fields_of(v, fname, "iddata")
        y = np.asarray(f["y"], dtype=float)
        u = np.asarray(f["u"], dtype=float)
        ts = float(np.asarray(f["Ts"], dtype=float).ravel()[0])
        if y.ndim == 1:
            y = y.reshape(-1, 1)
        if u.ndim == 1 and u.size:
            u = u.reshape(-1, 1)
        return y, u, ts

    def siso_data(v, fname, need_input=True):
        y, u, ts = parse_data(v, fname)
        if y.ndim != 2 or y.shape[1] != 1 or y.shape[0] == 0:
            err(f"{fname}: داده تک‌خروجی باشد")
        if need_input and (u.size == 0 or u.ndim != 2
                           or u.shape[1] != 1):
            err(f"{fname}: داده تک‌ورودی لازم دارد")
        if u.size and u.shape[0] != y.shape[0]:
            err(f"{fname}: طول ورودی و خروجی برابر باشد")
        return y.ravel(), (u.ravel() if u.size
                           else np.zeros(0)), ts

    def make_idpoly(A, B, C, D, F, ts=1.0, noise_var=1.0,
                    extra=None):
        row = lambda p: np.asarray(p, dtype=float).reshape(1, -1)
        fields = {
            "Type": "idpoly", "A": row(A), "B": row(B),
            "C": row(C), "D": row(D), "F": row(F),
            "Ts": np.array([[float(ts)]]),
            "NoiseVariance": np.array([[float(noise_var)]])}
        if extra:
            fields.update(extra)
        return struct(fields)

    def parse_idpoly(v, fname):
        f = fields_of(v, fname, "idpoly")
        get = lambda k: np.asarray(f[k], dtype=float)
        ts = float(get("Ts").ravel()[0])
        return f, get("A"), get("B"), get("C"), get("D"), \
            get("F"), ts

    def make_idss(A, B, C, D, K=None, x0=None, ts=1.0,
                  noise_var=1.0):
        A = np.asarray(A, dtype=float)
        B = np.asarray(B, dtype=float)
        C = np.asarray(C, dtype=float)
        D = np.asarray(D, dtype=float)
        nx, ny, nu = A.shape[0], C.shape[0], B.shape[1]
        if K is None:
            K = np.zeros((nx, ny))
        if x0 is None:
            x0 = np.zeros((nx, 1))
        return struct({
            "Type": "idss", "A": A, "B": B, "C": C, "D": D,
            "K": np.asarray(K, dtype=float),
            "X0": np.asarray(x0, dtype=float).reshape(nx, 1),
            "Ts": np.array([[float(ts)]]),
            "NoiseVariance": np.array([[float(noise_var)]])})

    def parse_idss(v, fname):
        f = fields_of(v, fname, "idss")
        get = lambda k: np.asarray(f[k], dtype=float)
        return f, get("A"), get("B"), get("C"), get("D"), \
            get("K"), get("X0").ravel(), float(get("Ts").ravel()[0])

    def make_idtf(num_, den, ts=0.0, noise_var=1.0, delay=0.0):
        return struct({
            "Type": "idtf",
            "Numerator": np.asarray(num_, dtype=float)
            .reshape(1, -1),
            "Denominator": np.asarray(den, dtype=float)
            .reshape(1, -1),
            "Ts": np.array([[float(ts)]]),
            "InputDelay": np.array([[float(delay)]]),
            "NoiseVariance": np.array([[float(noise_var)]])})

    def parse_idtf(v, fname):
        f = fields_of(v, fname, "idtf")
        get = lambda k: np.asarray(f[k], dtype=float)
        delay = float(get("InputDelay").ravel()[0]) \
            if "InputDelay" in f else 0.0
        return f, get("Numerator").ravel(), \
            get("Denominator").ravel(), \
            float(get("Ts").ravel()[0]), delay

    def make_idfrd(freq, resp, spectrum, ts):
        return struct({
            "Type": "idfrd",
            "Frequency": np.asarray(freq, dtype=float)
            .reshape(-1, 1),
            "ResponseData": np.asarray(resp).reshape(-1, 1),
            "SpectrumData": np.asarray(spectrum, dtype=float)
            .reshape(-1, 1),
            "Ts": np.array([[float(ts)]])})

    # ---------- state-space utilities ----------

    def expm(m):
        return lazy_import("scipy.linalg").expm(m)

    def discretize_ss(A, B, ts):
        nx, nu = A.shape[0], B.shape[1]
        m = np.zeros((nx + nu, nx + nu))
        m[:nx, :nx] = A * ts
        m[:nx, nx:] = B * ts
        e = expm(m)
        return e[:nx, :nx], e[:nx, nx:]

    def sim_ss(A, B, C, D, u, x0=None):
        """u: N x nu -> y: N x ny (discrete recursion)."""
        u = np.asarray(u, dtype=float)
        if u.ndim == 1:
            u = u.reshape(-1, 1)
        nx, ny = A.shape[0], C.shape[0]
        x = np.zeros(nx) if x0 is None else \
            np.asarray(x0, dtype=float).ravel().copy()
        y = np.zeros((len(u), ny))
        for t in range(len(u)):
            y[t] = C @ x + D @ u[t]
            x = A @ x + B @ u[t]
        return y

    def canonical_ss(num_, den, ts):
        """SISO realization; den monic degree n, num padded
        to n+1 coefficients (z^-1 form if ts>0, s form if 0)."""
        den = np.asarray(den, dtype=float).ravel()
        num_ = np.asarray(num_, dtype=float).ravel()
        if den[0] == 0:
            err("مخرج: ضریب پیشروی صفر نباشد")
        num_ = num_ / den[0]
        den = den / den[0]
        n = len(den) - 1
        if len(num_) > n + 1:
            err("صورت از مخرج بزرگ‌تر است (ناعلی)")
        b = np.concatenate([np.zeros(n + 1 - len(num_)), num_]) \
            if ts == 0 else np.concatenate(
                [num_, np.zeros(n + 1 - len(num_))])
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((0, 1)),
                    np.zeros((1, 0)), np.array([[b[0]]]))
        a = den[1:]
        if ts > 0:
            A = np.zeros((n, n))
            A[0, :] = -a
            if n > 1:
                A[1:, :-1] = np.eye(n - 1)
            B = np.zeros((n, 1))
            B[0, 0] = 1.0
            C = (b[1:] - b[0] * a).reshape(1, -1)
        else:
            A = np.zeros((n, n))
            if n > 1:
                A[:-1, 1:] = np.eye(n - 1)
            A[-1, :] = -a[::-1]
            B = np.zeros((n, 1))
            B[-1, 0] = 1.0
            C = (b[1:][::-1] - b[0] * a[::-1]).reshape(1, -1)
        return A, B, C, np.array([[b[0]]])

    def ss_to_tf(A, B, C, D):
        """SISO num/den from state space (either time domain)."""
        n = A.shape[0]
        den = np.poly(A) if n else np.array([1.0])
        h = [float(D[0, 0])]
        Ak = np.eye(n)
        for _ in range(n):
            h.append(float((C @ Ak @ B)[0, 0]))
            Ak = Ak @ A
        b = np.zeros(n + 1)
        for k in range(n + 1):
            b[k] = h[k] + sum(den[i] * h[k - i]
                              for i in range(1, k + 1))
        return b, den

    def model_to_ss(v, fname):
        """(A,B,C,D,K,x0,ts) for idss/idtf/idpoly/idproc."""
        if is_type(v, "idss"):
            _f, A, B, C, D, K, x0, ts = parse_idss(v, fname)
            return A, B, C, D, K, x0, ts
        if is_type(v, "idtf"):
            _f, num_, den, ts, delay = parse_idtf(v, fname)
            if delay:
                err(f"{fname}: InputDelay در تبدیل پشتیبانی "
                    "نمی‌شود")
            A, B, C, D = canonical_ss(num_, den, ts)
            return A, B, C, D, np.zeros((A.shape[0], 1)), \
                np.zeros(A.shape[0]), ts
        if is_type(v, "idpoly"):
            _f, A, B, C, D, F, ts = parse_idpoly(v, fname)
            if A.ndim != 2 or A.shape[0] != 1 or B.ndim != 2 \
                    or B.shape[0] != 1:
                err(f"{fname}: تبدیل مدل MIMO پشتیبانی نمی‌شود")
            den = np.convolve(A.ravel(), F.ravel())
            Aa, Ba, Ca, Da = canonical_ss(B.ravel(), den, ts)
            return Aa, Ba, Ca, Da, np.zeros((Aa.shape[0], 1)), \
                np.zeros(Aa.shape[0]), ts
        if is_type(v, "idproc"):
            f = fields_of(v, fname, "idproc")
            num_, den = proc_tf(f)
            A, B, C, D = canonical_ss(num_, den, 0.0)
            return A, B, C, D, np.zeros((A.shape[0], 1)), \
                np.zeros(A.shape[0]), 0.0
        err(f"{fname}: مدل شناسایی سیستم لازم است")

    def proc_tf(f):
        """Numerator/denominator (s) of an idproc struct."""
        get = lambda k: float(np.asarray(f[k], dtype=float)
                              .ravel()[0])
        num_ = np.array([get("Kp")])
        if "Tz" in f:
            num_ = np.convolve(num_, [get("Tz"), 1.0])
        den = np.array([1.0])
        if "Tw" in f:
            den = np.convolve(den, [get("Tw") ** 2,
                                    2 * get("Zeta") * get("Tw"),
                                    1.0])
        for k in ("Tp1", "Tp2", "Tp3"):
            if k in f:
                den = np.convolve(den, [get(k), 1.0])
        if "Integrator" in f and get("Integrator"):
            den = np.convolve(den, [1.0, 0.0])
        return num_, den

    def freq_response(v, w, fname):
        """G at frequencies w (rad/s) for a model struct."""
        if is_type(v, "idpoly"):
            _f, A, B, C, D, F, ts = parse_idpoly(v, fname)
            if A.ndim != 2 or A.shape[0] != 1:
                err(f"{fname}: پاسخ فرکانسی MIMO نیست")
            z = np.exp(1j * w * ts) if ts > 0 else 1j * w
            ev = lambda p: np.polyval(
                p.ravel()[::-1] if ts > 0 else p.ravel(),
                1.0 / z if ts > 0 else z) if ts > 0 else \
                np.polyval(p.ravel(), z)
            # discrete polys are in z^-1: evaluate directly
            if ts > 0:
                zi = np.exp(-1j * w * ts)
                ev = lambda p: sum(c * zi ** i for i, c in
                                   enumerate(p.ravel()))
            return ev(B) / (ev(A) * ev(F))
        A, B, C, D, _K, _x0, ts = model_to_ss(v, fname)
        if B.shape[1] != 1 or C.shape[0] != 1:
            err(f"{fname}: پاسخ فرکانسی MIMO نیست")
        out = np.zeros(len(w), dtype=complex)
        for i, wi in enumerate(w):
            s = np.exp(1j * wi * ts) if ts > 0 else 1j * wi
            out[i] = (C @ np.linalg.solve(
                s * np.eye(A.shape[0]) - A, B) + D)[0, 0] \
                if A.shape[0] else D[0, 0]
        if is_type(v, "idproc"):
            f = v.data[0][0]
            if "Td" in f:
                td = float(np.asarray(f["Td"]).ravel()[0])
                out = out * np.exp(-1j * w * td)
        if is_type(v, "idtf"):
            _f, _n, _d, _ts, delay = parse_idtf(v, fname)
            if delay:
                out = out * np.exp(-1j * w * delay)
        return out

    # ---------- constructors idss / idtf / idfrd ----------

    def idss(it, a):
        if not a:
            err("idss: sys = idss(A,B,C,D,K,x0,Ts)")
        if is_type(a[0], *MODEL_TYPES):
            if len(a) > 1:
                err("idss: تبدیل یک ورودی می‌گیرد")
            A, B, C, D, K, x0, ts = model_to_ss(a[0], "idss")
            return make_idss(A, B, C, D, K, x0, ts)
        # idss(nx,ny,nu): empty structured model
        if all(text_of(v) is None and num(v, "idss", "مرتبه")
               .size == 1 for v in a) and len(a) <= 3:
            dims = [int_scalar(v, "idss", "مرتبه", 0) for v in a]
            nx = dims[0]
            ny = dims[1] if len(dims) > 1 else 1
            nu = dims[2] if len(dims) > 2 else 1
            return make_idss(np.zeros((nx, nx)),
                             np.zeros((nx, nu)),
                             np.zeros((ny, nx)),
                             np.zeros((ny, nu)))
        mats = []
        i = 0
        while i < len(a) and i < 6 and text_of(a[i]) is None:
            mats.append(num(a[i], "idss", "ماتریس"))
            i += 1
        if len(mats) < 4:
            err("idss: A و B و C و D لازم است")
        A, B, C, D = mats[:4]
        if A.ndim != 2 or A.shape[0] != A.shape[1]:
            err("idss: A مربعی باشد")
        nx = A.shape[0]
        if B.ndim != 2 or B.shape[0] != nx or C.ndim != 2 \
                or C.shape[1] != nx or D.shape != (C.shape[0],
                                                   B.shape[1]):
            err("idss: ابعاد B و C و D با A نمی‌خواند")
        K = mats[4] if len(mats) > 4 else None
        x0 = mats[5].ravel() if len(mats) > 5 else None
        if K is not None and K.shape != (nx, C.shape[0]):
            err("idss: K ابعاد nx-by-ny داشته باشد")
        if x0 is not None and len(x0) != nx:
            err("idss: x0 طول nx داشته باشد")
        ts = 1.0
        if i < len(a) and text_of(a[i]) is None:
            ts = scalar(a[i], "idss", "Ts")
            i += 1
        opts = name_values(a[i:], "idss", ("ts", "noisevariance"))
        if "ts" in opts:
            ts = scalar(opts["ts"], "idss", "Ts")
        nv = scalar(opts["noisevariance"], "idss",
                    "NoiseVariance") \
            if "noisevariance" in opts else 1.0
        if ts < 0:
            err("idss: Ts نامنفی باشد")
        return make_idss(A, B, C, D, K, x0, ts, nv)

    def idtf(it, a):
        if not a:
            err("idtf: sys = idtf(num,den,Ts)")
        if is_type(a[0], *MODEL_TYPES):
            if len(a) > 1:
                err("idtf: تبدیل یک ورودی می‌گیرد")
            if is_type(a[0], "idpoly"):
                _f, A, B, C, D, F, ts = parse_idpoly(a[0], "idtf")
                if A.ndim != 2 or A.shape[0] != 1 \
                        or B.ndim != 2 or B.shape[0] != 1:
                    err("idtf: تبدیل مدل MIMO پشتیبانی نمی‌شود")
                return make_idtf(B.ravel(),
                                 np.convolve(A.ravel(), F.ravel()),
                                 ts)
            A, B, C, D, _K, _x0, ts = model_to_ss(a[0], "idtf")
            if B.shape[1] != 1 or C.shape[0] != 1:
                err("idtf: تبدیل مدل MIMO پشتیبانی نمی‌شود")
            num_, den = ss_to_tf(A, B, C, D)
            delay = 0.0
            if is_type(a[0], "idproc") and "Td" in a[0].data[0][0]:
                delay = float(np.asarray(
                    a[0].data[0][0]["Td"]).ravel()[0])
            return make_idtf(num_, den, ts, delay=delay)
        # idtf(np,nz): empty structured model
        if len(a) >= 2 and all(
                text_of(v) is None
                and num(v, "idtf", "مرتبه").size == 1
                for v in a[:2]) and not (
                len(a) == 2 and num(a[0], "idtf", "num").size > 1):
            np_ = int_scalar(a[0], "idtf", "np", 0)
            nz = int_scalar(a[1], "idtf", "nz", 0)
            ts = scalar(a[2], "idtf", "Ts") if len(a) > 2 else 0.0
            return make_idtf(np.zeros(nz + 1),
                             np.r_[1.0, np.zeros(np_)], ts)
        if len(a) < 2:
            err("idtf: num و den لازم است")
        num_ = poly(a[0], "idtf", "num")
        den = poly(a[1], "idtf", "den")
        if den[0] == 0:
            err("idtf: ضریب پیشروی den صفر نباشد")
        ts, delay, i = 0.0, 0.0, 2
        if i < len(a) and text_of(a[i]) is None:
            ts = scalar(a[i], "idtf", "Ts")
            i += 1
        opts = name_values(a[i:], "idtf",
                           ("ts", "inputdelay", "noisevariance"))
        if "ts" in opts:
            ts = scalar(opts["ts"], "idtf", "Ts")
        if "inputdelay" in opts:
            delay = scalar(opts["inputdelay"], "idtf",
                           "InputDelay")
        nv = scalar(opts["noisevariance"], "idtf",
                    "NoiseVariance") \
            if "noisevariance" in opts else 1.0
        if ts < 0 or delay < 0:
            err("idtf: Ts و InputDelay نامنفی باشند")
        return make_idtf(num_ / den[0], den / den[0], ts, nv,
                         delay)

    def idfrd(it, a):
        if not a:
            err("idfrd: sys = idfrd(resp,freq,Ts)")
        if is_type(a[0], *MODEL_TYPES + ("idfrd",)):
            if is_type(a[0], "idfrd") and len(a) == 1:
                return a[0]
            _f = a[0].data[0][0]
            ts = float(np.asarray(_f["Ts"]).ravel()[0])
            if len(a) >= 2:
                w = num(a[1], "idfrd", "freq").ravel()
            elif ts > 0:
                w = np.logspace(-2, math.log10(np.pi / ts), 50)
            else:
                w = np.logspace(-2, 2, 50)
            resp = freq_response(a[0], w, "idfrd")
            return make_idfrd(w, resp, np.abs(resp) ** 2, ts)
        if len(a) < 2:
            err("idfrd: resp و freq لازم است")
        resp = num(a[0], "idfrd", "resp", allow_complex=True)
        freq = num(a[1], "idfrd", "freq")
        if resp.size != freq.size or resp.size == 0:
            err("idfrd: resp و freq هم‌طول باشند")
        ts = scalar(a[2], "idfrd", "Ts") if len(a) > 2 else 0.0
        if ts < 0:
            err("idfrd: Ts نامنفی باشد")
        return make_idfrd(freq.ravel(), resp.ravel(),
                          np.zeros(resp.size), ts)

    def idpoly441(it, a):
        """idpoly conversion from idss/idtf; else original."""
        if len(a) == 1 and is_type(a[0], "idss", "idtf",
                                   "idproc"):
            A, B, C, D, _K, _x0, ts = model_to_ss(a[0],
                                                  "idpoly")
            if ts == 0:
                err("idpoly: مدل پیوسته به idpoly بدل نمی‌شود")
            if B.shape[1] != 1 or C.shape[0] != 1:
                err("idpoly: تبدیل مدل MIMO پشتیبانی نمی‌شود")
            num_, den = ss_to_tf(A, B, C, D)
            return make_idpoly(den, num_, [1.0], [1.0], [1.0],
                               ts)
        return ORIG["idpoly"](it, a)

    # ---------- getpvec / setpvec ----------

    def pvec_segments(v, fname):
        """[(key, array, slice-info)] free-parameter segments
        and a rebuild function via setpvec below."""
        if is_type(v, "idpoly"):
            f, A, B, C, D, F, _ts = parse_idpoly(v, fname)
            if A.ndim == 3:  # MIMO arx
                return [("A", A[:, :, 1:].ravel()),
                        ("B", B.ravel())]
            segs = []
            if A.size > 1:
                segs.append(("A", A.ravel()[1:]))
            brow = B.ravel()
            if B.ndim == 2 and B.shape[0] > 1:  # MISO rows
                segs.append(("B", B.ravel()))
            else:
                lead = 0
                while lead < len(brow) and brow[lead] == 0:
                    lead += 1
                if lead < len(brow):
                    segs.append(("B", brow[lead:]))
            for key, p in (("C", C), ("D", D), ("F", F)):
                if p.size > 1:
                    segs.append((key, p.ravel()[1:]))
            return segs
        if is_type(v, "idss"):
            _f, A, B, C, D, K, _x0, _ts = parse_idss(v, fname)
            return [(k, m.ravel(order="F")) for k, m in
                    (("A", A), ("B", B), ("C", C), ("D", D),
                     ("K", K))]
        if is_type(v, "idtf"):
            _f, num_, den, _ts, _d = parse_idtf(v, fname)
            return [("Numerator", num_),
                    ("Denominator", den[1:])]
        if is_type(v, "idproc"):
            f = fields_of(v, fname, "idproc")
            keys = [k for k in ("Kp", "Tp1", "Tp2", "Tp3",
                                "Tz", "Td", "Tw", "Zeta")
                    if k in f]
            return [(k, np.asarray(f[k], dtype=float).ravel())
                    for k in keys]
        if is_type(v, "idfrd"):
            f = fields_of(v, fname, "idfrd")
            resp = np.asarray(f["ResponseData"]).ravel()
            return [("ResponseReal", resp.real),
                    ("ResponseImag", resp.imag)]
        err(f"{fname}: مدل شناسایی سیستم لازم است")

    def getpvec(it, a):
        if len(a) != 1:
            err("getpvec: pvec = getpvec(sys)")
        segs = pvec_segments(a[0], "getpvec")
        pvec = np.concatenate([s for _k, s in segs]) \
            if segs else np.zeros(0)
        return multi_out(it, [pvec.reshape(-1, 1),
                              np.zeros((len(pvec), 1))])

    def setpvec(it, a):
        if len(a) != 2:
            err("setpvec: sys = setpvec(sys,pvec)")
        v = a[0]
        segs = pvec_segments(v, "setpvec")
        total = sum(len(s) for _k, s in segs)
        pvec = num(a[1], "setpvec", "pvec").ravel()
        if len(pvec) != total:
            err(f"setpvec: pvec باید {total} درایه داشته باشد")
        fields = dict(v.data[0][0])
        pos = 0
        for key, seg in segs:
            vals = pvec[pos:pos + len(seg)]
            pos += len(seg)
            if is_type(v, "idpoly"):
                old = np.asarray(fields[key], dtype=float)
                if old.ndim == 3 and key == "A":
                    new = old.copy()
                    new[:, :, 1:] = vals.reshape(
                        old[:, :, 1:].shape)
                    fields[key] = new
                elif key == "B" and old.ndim == 3:
                    fields[key] = vals.reshape(old.shape)
                elif key == "B" and old.shape[0] > 1:
                    fields[key] = vals.reshape(old.shape)
                elif key == "B":
                    lead = old.size - len(seg)
                    fields[key] = np.concatenate(
                        [np.zeros(lead), vals]).reshape(1, -1)
                else:
                    fields[key] = np.concatenate(
                        [[1.0], vals]).reshape(1, -1)
            elif is_type(v, "idss"):
                old = np.asarray(fields[key], dtype=float)
                fields[key] = vals.reshape(old.shape, order="F")
            elif is_type(v, "idtf") and key == "Denominator":
                fields[key] = np.concatenate(
                    [[1.0], vals]).reshape(1, -1)
            elif is_type(v, "idtf"):
                fields[key] = vals.reshape(1, -1)
            elif is_type(v, "idproc"):
                fields[key] = np.array([[vals[0]]])
            elif is_type(v, "idfrd"):
                resp = np.asarray(fields["ResponseData"],
                                  dtype=complex).ravel().copy()
                if key == "ResponseReal":
                    resp = vals + 1j * resp.imag
                else:
                    resp = resp.real + 1j * vals
                fields["ResponseData"] = resp.reshape(-1, 1)
        return struct(fields)

    # ---------- idinput ----------

    def idinput(it, a):
        if not a:
            err("idinput: u = idinput(N,type,band,levels)")
        nvec = num(a[0], "idinput", "N").ravel()
        if len(nvec) > 3 or np.any(nvec <= 0) \
                or np.any(nvec != np.round(nvec)):
            err("idinput: N صحیح مثبت یا [N nu] باشد")
        n = int(nvec[0])
        nu = int(nvec[1]) if len(nvec) > 1 else 1
        sig_type = "rbs"
        if len(a) >= 2 and text_of(a[1]) is not None:
            sig_type = text_of(a[1]).strip().lower()
        if sig_type not in ("rbs", "rgs", "prbs", "sine"):
            err("idinput: type یکی از 'rbs' و 'rgs' و 'prbs' و "
                "'sine' باشد")
        band = np.array([0.0, 1.0])
        if len(a) >= 3 and as_array(a[2]).size:
            band = num(a[2], "idinput", "band").ravel()
        levels = np.array([-1.0, 1.0])
        if len(a) >= 4 and as_array(a[3]).size:
            levels = num(a[3], "idinput", "levels").ravel()
        if len(band) != 2 or not (0 <= band[0] < band[1] <= 1):
            err("idinput: band=[wlow whigh] در [0,1] باشد")
        if len(levels) != 2 or levels[0] >= levels[1]:
            err("idinput: levels=[minu maxu] با minu<maxu باشد")
        sinedata = [10, 10, 1]
        if len(a) >= 5 and as_array(a[4]).size:
            sd = num(a[4], "idinput", "sinedata").ravel()
            if len(sd) != 3 or np.any(sd <= 0) \
                    or np.any(sd != np.round(sd)):
                err("idinput: sinedata=[nsin trials gridskip] "
                    "باشد")
            sinedata = [int(x) for x in sd]
        rng = it._rng
        lo, hi = levels
        mid, amp = (lo + hi) / 2, (hi - lo) / 2
        cols, freqs = [], np.zeros((0, 0))
        for _col in range(nu):
            if sig_type in ("rgs", "rbs"):
                x = rng.standard_normal(n)
                if not (band[0] == 0 and band[1] == 1):
                    spec = np.fft.rfft(x)
                    fr = np.arange(len(spec)) / max(n // 2, 1)
                    spec[(fr < band[0]) | (fr > band[1])] = 0
                    x = np.fft.irfft(spec, n)
                if sig_type == "rgs":
                    x = (x - x.mean()) / (x.std() or 1.0)
                    cols.append(mid + amp * x)
                else:
                    cols.append(np.where(x >= np.median(x),
                                         hi, lo))
            elif sig_type == "prbs":
                clock = max(1, int(round(1.0 / band[1])))
                bits = int(math.ceil(n / clock))
                m = 2
                while 2 ** m - 1 < bits:
                    m += 1
                taps = {2: (2, 1), 3: (3, 1), 4: (4, 1),
                        5: (5, 2), 6: (6, 1), 7: (7, 1),
                        8: (8, 4, 3, 2), 9: (9, 4),
                        10: (10, 3), 11: (11, 2),
                        12: (12, 6, 4, 1), 13: (13, 4, 3, 1),
                        14: (14, 10, 6, 1), 15: (15, 14),
                        16: (16, 15, 13, 4)}.get(m, (m, 1))
                state = (1 << m) - 1
                seq = []
                for _i in range(bits):
                    seq.append(state & 1)
                    fb = 0
                    for tp in taps:
                        fb ^= (state >> (tp - 1)) & 1
                    state = (state >> 1) | (fb << (m - 1))
                vals = np.where(np.array(seq) == 1, hi, lo)
                cols.append(np.repeat(vals, clock)[:n])
            else:  # sine
                nsin, _trials, grid = sinedata
                cand = [k for k in range(1, n // 2 + 1, grid)
                        if band[0] * np.pi <= 2 * np.pi * k / n
                        <= band[1] * np.pi]
                if nsin > len(cand):
                    err("idinput: سینوس‌های درخواستی از شبکهٔ "
                        "فرکانسی band بیشتر است")
                idx = np.linspace(0, len(cand) - 1, nsin)
                ks = [cand[int(round(i))] for i in idx]
                freqs = (2 * np.pi * np.array(ks) / n) \
                    .reshape(-1, 1)
                phases = rng.uniform(0, 2 * np.pi, nsin)
                t = np.arange(n)
                x = sum(np.sin(2 * np.pi * k * t / n + ph)
                        for k, ph in zip(ks, phases))
                peak = np.max(np.abs(x)) or 1.0
                cols.append(mid + amp * x / peak)
        u = np.column_stack(cols)
        return multi_out(it, [u, freqs])

    # ---------- instrumental variables ----------

    def arx_design(y, u, na, nb, nk):
        n = len(y)
        start = max(na, nk + nb - 1 if nb else 0)
        if n - start < na + nb:
            err("داده برای این مرتبه‌ها کوتاه است")
        rows, rhs = [], []
        for t in range(start, n):
            rows.append([-y[t - i] for i in range(1, na + 1)]
                        + [u[t - nk - j] for j in range(nb)])
            rhs.append(y[t])
        return np.array(rows), np.array(rhs), start

    def arx_theta(y, u, na, nb, nk):
        phi, rhs, _s = arx_design(y, u, na, nb, nk)
        q, r = np.linalg.qr(phi)
        try:
            return np.linalg.solve(r, q.T @ rhs)
        except np.linalg.LinAlgError:
            err("arx: ماتریس رگرسیون تکین است")

    def ivx(it, a):
        if len(a) < 3:
            err("ivx: m = ivx(data,[na nb nk],x)")
        y, u, ts = siso_data(a[0], "ivx")
        na, nb, nk = orders_vec(a[1], "ivx", 3)
        x = num(a[2], "ivx", "x")
        if x.ndim != 2 or x.shape[1] != 1 \
                or x.shape[0] != len(y):
            err("ivx: x بردار هم‌طول خروجی باشد")
        x = x.ravel()
        if len(a) >= 4:
            int_scalar(a[3], "ivx", "maxsize", 1)
        phi, rhs, start = arx_design(y, u, na, nb, nk)
        zrows = []
        for t in range(start, len(y)):
            zrows.append([x[t - i] for i in range(1, na + 1)]
                         + [u[t - nk - j] for j in range(nb)])
        Z = np.array(zrows)
        try:
            theta = np.linalg.solve(Z.T @ phi, Z.T @ rhs)
        except np.linalg.LinAlgError:
            err("ivx: ماتریس ابزار تکین است")
        A = np.r_[1.0, theta[:na]]
        B = np.r_[np.zeros(nk), theta[na:]]
        e = filt(A, [1.0], y) - filt(B, [1.0], u)
        return make_idpoly(A, B, [1.0], [1.0], [1.0], ts,
                           float(np.mean(e ** 2)))

    def ivar(it, a):
        if len(a) < 2:
            err("ivar: m = ivar(y,na,nc)")
        if is_type(a[0], "iddata"):
            y, u, ts = siso_data(a[0], "ivar", need_input=False)
            if u.size:
                err("ivar: داده سری زمانی بی‌ورودی باشد")
        else:
            yy = num(a[0], "ivar", "y")
            if min(yy.shape) != 1:
                err("ivar: y بردار باشد")
            y, ts = yy.ravel(), 1.0
        na = orders_vec(a[1], "ivar", 1)[0]
        if na == 0:
            err("ivar: na مثبت باشد")
        nc = int_scalar(a[2], "ivar", "nc", 0) \
            if len(a) >= 3 else na
        if len(a) >= 4:
            int_scalar(a[3], "ivar", "maxsize", 1)
        start = na + nc
        if len(y) - start < na:
            err("ivar: داده برای این مرتبه کوتاه است")
        phi, zrows, rhs = [], [], []
        for t in range(start, len(y)):
            phi.append([-y[t - i] for i in range(1, na + 1)])
            zrows.append([-y[t - i - nc]
                          for i in range(1, na + 1)])
            rhs.append(y[t])
        phi, Z, rhs = np.array(phi), np.array(zrows), \
            np.array(rhs)
        try:
            theta = np.linalg.solve(Z.T @ phi, Z.T @ rhs)
        except np.linalg.LinAlgError:
            err("ivar: ماتریس ابزار تکین است")
        A = np.r_[1.0, theta]
        e = filt(A, [1.0], y)
        return make_idpoly(A, [0.0], [1.0], [1.0], [1.0], ts,
                           float(np.mean(e ** 2)))

    # ---------- polyest / pem (general polynomial PEM) ----------

    def pem_poly(y, u, orders, init=None):
        na, nb, nc, nd, nf, nk = orders
        if init is not None:
            A0, B0, C0, D0, F0 = init
            th = np.concatenate([
                A0[1:1 + na], B0[nk:nk + nb], C0[1:1 + nc],
                D0[1:1 + nd], F0[1:1 + nf]])
            th = np.pad(th, (0, na + nb + nc + nd + nf
                             - len(th)))
        else:
            th_arx = arx_theta(y, u, na + nf, nb, nk)
            a_init = th_arx[:na]
            f_init = th_arx[na:na + nf]
            th = np.concatenate([a_init, th_arx[na + nf:],
                                 np.zeros(nc + nd), f_init])

        def unpack(t):
            pos = 0
            seg = {}
            for key, ln in (("A", na), ("B", nb), ("C", nc),
                            ("D", nd), ("F", nf)):
                seg[key] = t[pos:pos + ln]
                pos += ln
            return (np.r_[1.0, seg["A"]],
                    np.r_[np.zeros(nk), seg["B"]],
                    np.r_[1.0, seg["C"]], np.r_[1.0, seg["D"]],
                    np.r_[1.0, seg["F"]])

        def resid(t):
            A, B, C, D, F = unpack(t)
            return filt(D, C, filt(A, [1.0], y)
                        - filt(B, F, u))

        th, cost = lm_minimize(resid, th)
        return unpack(th), cost / len(y)

    def poly_orders_from_model(v, fname):
        _f, A, B, C, D, F, _ts = parse_idpoly(v, fname)
        if A.ndim != 2 or A.shape[0] != 1:
            err(f"{fname}: مدل MIMO پشتیبانی نمی‌شود")
        brow = B.ravel()
        nk = 0
        while nk < len(brow) and brow[nk] == 0:
            nk += 1
        orders = [A.size - 1, max(len(brow) - nk, 0),
                  C.size - 1, D.size - 1, F.size - 1, nk]
        init = (A.ravel(), brow, C.ravel(), D.ravel(),
                F.ravel())
        return orders, init

    def polyest(it, a):
        if len(a) < 2:
            err("polyest: sys = polyest(data,orders)")
        y, u, ts = siso_data(a[0], "polyest", need_input=False)
        if is_type(a[1], "idpoly"):
            orders, init = poly_orders_from_model(a[1],
                                                  "polyest")
        else:
            orders, init = orders_vec(a[1], "polyest", 6), None
        if orders[1] and not u.size:
            err("polyest: داده ورودی لازم دارد")
        uu = u if u.size else np.zeros(len(y))
        (A, B, C, D, F), nv = pem_poly(y, uu, orders, init)
        return make_idpoly(A, B, C, D, F, ts, nv)

    def pem(it, a):
        if not a:
            err("pem: sys = pem(data,orders) یا pem(data,sys)")
        if len(a) == 1:
            # pinned: order from Hankel singular values
            y2, u2, ts = parse_data(a[0], "pem") \
                if is_type(a[0], "iddata") else (None, None, None)
            if y2 is None:
                err("pem: داده iddata لازم است")
            nx = auto_order(y2, u2)
            return estimate_ss(a[0], nx, ct=False, refine=True,
                               fname="pem")
        if is_type(a[1], "idpoly"):
            y, u, ts = siso_data(a[0], "pem", need_input=False)
            orders, init = poly_orders_from_model(a[1], "pem")
            uu = u if u.size else np.zeros(len(y))
            (A, B, C, D, F), nv = pem_poly(y, uu, orders, init)
            return make_idpoly(A, B, C, D, F, ts, nv)
        if is_type(a[1], "idss"):
            _f, A, B, C, D, K, x0, ts = parse_idss(a[1], "pem")
            return refine_ss(a[0], A, B, C, D, x0, ts, "pem")
        if is_type(a[1], "idtf"):
            _f, num_, den, ts, delay = parse_idtf(a[1], "pem")
            return refine_tf(a[0], num_, den, ts, delay, "pem")
        if text_of(a[1]) is not None:
            opts = name_values(a[1:], "pem",
                               ("na", "nb", "nc", "nd", "nf",
                                "nk", "nx"))
            if "nx" in opts:
                nx = int_scalar(opts["nx"], "pem", "nx", 1)
                return estimate_ss(a[0], nx, ct=False,
                                   refine=True, fname="pem")
            orders = [int_scalar(opts[k], "pem", k, 0)
                      if k in opts else 0
                      for k in ("na", "nb", "nc", "nd", "nf",
                                "nk")]
            y, u, ts = siso_data(a[0], "pem", need_input=False)
            uu = u if u.size else np.zeros(len(y))
            (A, B, C, D, F), nv = pem_poly(y, uu, orders)
            return make_idpoly(A, B, C, D, F, ts, nv)
        arr = num(a[1], "pem", "orders")
        if arr.size == 1:
            nx = int_scalar(a[1], "pem", "nx", 1)
            return estimate_ss(a[0], nx, ct=False, refine=True,
                               fname="pem")
        y, u, ts = siso_data(a[0], "pem", need_input=False)
        orders = orders_vec(a[1], "pem", 6)
        uu = u if u.size else np.zeros(len(y))
        (A, B, C, D, F), nv = pem_poly(y, uu, orders)
        return make_idpoly(A, B, C, D, F, ts, nv)

    # ---------- impulseest / spafdr ----------

    def impulseest(it, a):
        if not a:
            err("impulseest: sys = impulseest(data,n,nk)")
        y2, u2, ts = parse_data(a[0], "impulseest")
        if u2.size == 0 or u2.shape[1] != 1:
            err("impulseest: داده تک‌ورودی لازم دارد")
        n_data, ny = y2.shape
        u = u2.ravel()
        n = None
        nk = 0
        for arg in a[1:]:
            t = text_of(arg)
            if t is not None:
                if t.strip().lower() == "negative":
                    nk = -min(10, n_data // 10)
                    continue
                err(f"impulseest: گزینهٔ '{t}' پشتیبانی نمی‌شود")
            if as_array(arg).size == 0:
                continue
            if n is None:
                n = int_scalar(arg, "impulseest", "n", 1)
            else:
                nk = int_scalar(arg, "impulseest", "nk")
        if n is None:
            n = min(50, max(10, n_data // 10))
        lags = list(range(nk, nk + n))
        rows_t = [t for t in range(n_data)
                  if all(0 <= t - lag < n_data for lag in lags)]
        if len(rows_t) < n:
            err("impulseest: داده برای این مرتبه کوتاه است")
        phi = np.array([[u[t - lag] for lag in lags]
                        for t in rows_t])
        theta, *_ = np.linalg.lstsq(phi, y2[rows_t],
                                    rcond=None)
        resid = y2[rows_t] - phi @ theta
        nv = float(np.mean(resid ** 2))
        if ny == 1:
            num_ = np.r_[np.zeros(max(nk, 0)), theta.ravel()] \
                if nk > 0 else theta.ravel()
            return make_idtf(num_, [1.0], ts, nv)
        fields = {"Type": "idtf", "Numerator": theta.T,
                   "Denominator": np.array([[1.0]]),
                   "Ts": np.array([[ts]]),
                   "InputDelay": np.array([[float(nk)]]),
                   "NoiseVariance": np.array([[nv]])}
        return struct(fields)

    def cov_biased(x, yv, maxlag):
        x = x - x.mean()
        yv = yv - yv.mean()
        n = len(x)
        out = {}
        for tau in range(-maxlag, maxlag + 1):
            if tau >= 0:
                out[tau] = np.dot(x[tau:], yv[:n - tau]) / n
            else:
                out[tau] = np.dot(x[:n + tau], yv[-tau:]) / n
        return out

    def spafdr(it, a):
        if not a:
            err("spafdr: g = spafdr(data,res,w)")
        y, u, ts = siso_data(a[0], "spafdr", need_input=False)
        n_data = len(y)
        res = scalar(a[1], "spafdr", "res") \
            if len(a) >= 2 and as_array(a[1]).size else 20.0
        if res <= 0:
            err("spafdr: res مثبت باشد")
        if len(a) >= 3 and as_array(a[2]).size:
            w = num(a[2], "spafdr", "w").ravel()
        else:
            w = np.pi / ts * np.logspace(-2, 0, 64)
        if np.any(w <= 0):
            err("spafdr: w مثبت باشد")
        resp = np.zeros(len(w), dtype=complex)
        spectrum = np.zeros(len(w))
        for i, wi in enumerate(w):
            m = int(min(max(round(res / (wi * ts)), 5),
                        min(500, n_data // 4)))
            lags = np.arange(-m, m + 1)
            win = 0.54 + 0.46 * np.cos(np.pi * lags / m)
            e = np.exp(-1j * wi * ts * lags)

            def spec(x, yv):
                r = cov_biased(x, yv, m)
                return ts * e @ (win * np.array(
                    [r[t] for t in lags]))

            if u.size:
                phi_yu = spec(y, u)
                phi_uu = spec(u, u)
                phi_yy = spec(y, y)
                g = phi_yu / phi_uu
                resp[i] = g
                spectrum[i] = np.real(phi_yy
                                      - abs(g) ** 2 * phi_uu)
            else:
                phi_y = np.real(spec(y, y))
                resp[i] = phi_y
                spectrum[i] = phi_y
        return make_idfrd(w, resp, spectrum, ts)

    # ---------- subspace / state-space estimation ----------

    def hankel_blocks(sig, i, start, cols):
        """Block Hankel: rows i*channels, cols columns."""
        ch = sig.shape[1]
        out = np.zeros((i * ch, cols))
        for r in range(i):
            out[r * ch:(r + 1) * ch, :] = \
                sig[start + r:start + r + cols].T
        return out

    def subspace(y, u, nx, fname):
        """MOESP-style projection estimate (A,B,C,D,x0)."""
        n_data, ny = y.shape
        nu = u.shape[1] if u.size else 0
        if nx < 1:
            err(f"{fname}: مرتبه مثبت باشد")
        i = max(nx + 1, min(15, n_data // (4 * (ny + nu + 1))))
        cols = n_data - 2 * i + 1
        if cols <= i * (ny + nu) or cols < 10:
            err(f"{fname}: داده برای این مرتبه کوتاه است")
        uu = u if nu else np.zeros((n_data, 0))
        U_p = hankel_blocks(uu, i, 0, cols) if nu else \
            np.zeros((0, cols))
        U_f = hankel_blocks(uu, i, i, cols) if nu else \
            np.zeros((0, cols))
        Y_p = hankel_blocks(y, i, 0, cols)
        Y_f = hankel_blocks(y, i, i, cols)
        W_p = np.vstack([U_p, Y_p])
        Z = np.vstack([U_f, W_p])
        coef, *_ = np.linalg.lstsq(Z.T, Y_f.T, rcond=None)
        O = coef.T[:, U_f.shape[0]:] @ W_p
        U_svd, S_svd, _Vt = np.linalg.svd(O, full_matrices=False)
        if nx > len(S_svd):
            err(f"{fname}: مرتبه از رتبهٔ داده بیشتر است")
        Gamma = U_svd[:, :nx] * np.sqrt(S_svd[:nx])
        C = Gamma[:ny].copy()
        A, *_ = np.linalg.lstsq(Gamma[:-ny], Gamma[ny:],
                                rcond=None)
        # B, D, x0 by linear simulation least squares
        p = nx + nx * nu + ny * nu
        rows, rhs = [], []
        dX = np.zeros((nx, p))
        dX[:, :nx] = np.eye(nx)
        for t in range(n_data):
            row = np.zeros((ny, p))
            row[:, :nx + nx * nu] = C @ dX[:, :nx + nx * nu]
            for c in range(nu):
                row[:, nx + nx * nu + c * ny:
                    nx + nx * nu + (c + 1) * ny] = \
                    np.eye(ny) * u[t, c]
            rows.append(row)
            rhs.append(y[t])
            dX = A @ dX
            for c in range(nu):
                dX[:, nx + c * nx:nx + (c + 1) * nx] += \
                    np.eye(nx) * u[t, c]
        phi = np.vstack(rows)
        theta, *_ = np.linalg.lstsq(phi, np.concatenate(rhs),
                                    rcond=None)
        x0 = theta[:nx]
        B = np.zeros((nx, nu))
        for c in range(nu):
            B[:, c] = theta[nx + c * nx:nx + (c + 1) * nx]
        D = np.zeros((ny, nu))
        for c in range(nu):
            D[:, c] = theta[nx + nx * nu + c * ny:
                            nx + nx * nu + (c + 1) * ny]
        return A, B, C, D, x0

    def auto_order(y, u):
        n_data, ny = y.shape
        nu = u.shape[1] if u.size else 0
        i = max(6, min(15, n_data // (4 * (ny + nu + 1))))
        cols = n_data - 2 * i + 1
        if cols < 10:
            return 1
        uu = u if nu else np.zeros((n_data, 0))
        U_p = hankel_blocks(uu, i, 0, cols) if nu else \
            np.zeros((0, cols))
        U_f = hankel_blocks(uu, i, i, cols) if nu else \
            np.zeros((0, cols))
        Y_p = hankel_blocks(y, i, 0, cols)
        Y_f = hankel_blocks(y, i, i, cols)
        W_p = np.vstack([U_p, Y_p])
        Z = np.vstack([U_f, W_p])
        coef, *_ = np.linalg.lstsq(Z.T, Y_f.T, rcond=None)
        O = coef.T[:, U_f.shape[0]:] @ W_p
        s = np.linalg.svd(O, compute_uv=False)
        if len(s) == 0 or s[0] == 0:
            return 1
        return int(min(8, max(1, np.sum(s > 0.01 * s[0]))))

    def ss_residual_maker(y, u, nx, ny, nu, ts_data, ct):
        def unpack(th):
            pos = 0
            A = th[pos:pos + nx * nx].reshape(nx, nx)
            pos += nx * nx
            B = th[pos:pos + nx * nu].reshape(nx, nu)
            pos += nx * nu
            C = th[pos:pos + ny * nx].reshape(ny, nx)
            pos += ny * nx
            D = th[pos:pos + ny * nu].reshape(ny, nu)
            pos += ny * nu
            x0 = th[pos:pos + nx]
            return A, B, C, D, x0

        def resid(th):
            A, B, C, D, x0 = unpack(th)
            if ct:
                Ad, Bd = discretize_ss(A, B, ts_data)
            else:
                Ad, Bd = A, B
            yh = sim_ss(Ad, Bd, C, D, u, x0)
            return (y - yh).ravel()

        return unpack, resid

    def refine_ss(data, A, B, C, D, x0, ts_model, fname):
        y, u, ts_data = parse_data(data, fname)
        if u.size == 0:
            u = np.zeros((len(y), 0))
        nx, ny, nu = A.shape[0], C.shape[0], B.shape[1]
        ct = ts_model == 0
        unpack, resid = ss_residual_maker(y, u, nx, ny, nu,
                                          ts_data, ct)
        th0 = np.concatenate([A.ravel(), B.ravel(), C.ravel(),
                              D.ravel(), np.asarray(x0).ravel()])
        th, cost = lm_minimize(resid, th0, maxiter=40)
        A2, B2, C2, D2, x02 = unpack(th)
        return make_idss(A2, B2, C2, D2,
                         np.zeros((nx, ny)), x02, ts_model,
                         cost / len(y))

    def estimate_ss(data, nx, ct, refine, fname):
        y, u, ts_data = parse_data(data, fname)
        if u.size == 0:
            u = np.zeros((len(y), 0))
        if u.size and u.shape[0] != y.shape[0]:
            err(f"{fname}: طول ورودی و خروجی برابر باشد")
        A, B, C, D, x0 = subspace(y, u, nx, fname)
        if ct:
            # discrete -> continuous via matrix logarithm
            logm = lazy_import("scipy.linalg").logm
            Ac = np.real(logm(A)) / ts_data
            if not np.all(np.isfinite(Ac)):
                err(f"{fname}: تبدیل پیوسته ممکن نیست")
            # B_d = Ac^-1 (A_d - I) B_c  (series if singular)
            try:
                Bc = np.linalg.solve(
                    np.linalg.solve(Ac, A - np.eye(len(A))), B)
            except np.linalg.LinAlgError:
                Bc = B / ts_data
            A, B = Ac, Bc
            ts_model = 0.0
        else:
            ts_model = ts_data
        if refine:
            return refine_ss(data, A, B, C, D, x0, ts_model,
                             fname)
        yh = sim_ss(*discretize_ss(A, B, ts_data), C, D, u, x0) \
            if ct else sim_ss(A, B, C, D, u, x0)
        nv = float(np.mean((y - yh) ** 2))
        return make_idss(A, B, C, D,
                         np.zeros((nx, y.shape[1])), x0,
                         ts_model, nv)

    def parse_ss_args(a, fname, default_ct):
        if len(a) < 2:
            err(f"{fname}: sys = {fname}(data,nx)")
        if not is_type(a[0], "iddata"):
            err(f"{fname}: داده iddata لازم است")
        orders = orders_vec(a[1], fname)
        if any(o == 0 for o in orders):
            err(f"{fname}: مرتبه مثبت باشد")
        opts = name_values(a[2:], fname,
                           ("ts", "feedthrough",
                            "disturbancemodel"))
        _y, _u, ts_data = parse_data(a[0], fname)
        if "ts" in opts:
            ts_req = scalar(opts["ts"], fname, "Ts")
            ct = ts_req == 0
            if not ct and abs(ts_req - ts_data) > 1e-12:
                err(f"{fname}: Ts مدل با Ts داده برابر باشد "
                    "یا صفر (پیوسته)")
        else:
            ct = default_ct
        return orders, ct

    def pick_order_ss(data, orders, ct, refine, fname):
        if len(orders) == 1:
            return estimate_ss(data, orders[0], ct, refine,
                               fname)
        # pinned: BIC over the requested order range
        y, _u, _ts = parse_data(data, fname)
        best, best_bic = None, np.inf
        for nx in orders:
            m = estimate_ss(data, nx, ct, refine, fname)
            nv = float(m.data[0][0]["NoiseVariance"][0, 0])
            bic = len(y) * math.log(max(nv, 1e-300)) \
                + nx * nx * math.log(len(y))
            if bic < best_bic:
                best, best_bic = m, bic
        return best

    def n4sid(it, a):
        orders, ct = parse_ss_args(a, "n4sid", default_ct=False)
        return pick_order_ss(a[0], orders, ct, refine=False,
                             fname="n4sid")

    def ssest(it, a):
        if len(a) >= 2 and is_type(a[1], "idss"):
            _f, A, B, C, D, K, x0, ts = parse_idss(a[1], "ssest")
            return refine_ss(a[0], A, B, C, D, x0, ts, "ssest")
        orders, ct = parse_ss_args(a, "ssest", default_ct=True)
        return pick_order_ss(a[0], orders, ct, refine=True,
                             fname="ssest")

    # ---------- tfest ----------

    def refine_tf(data, num_, den, ts_model, delay, fname):
        y, u, ts_data = siso_data(data, fname)
        ct = ts_model == 0
        np_ = len(den) - 1
        nz = len(num_) - 1
        nk = int(round(delay / ts_data)) if delay else 0
        uu = np.concatenate([np.zeros(nk), u])[:len(u)] \
            if nk else u
        th0 = np.concatenate([num_, den[1:]])

        def resid(th):
            num_t, den_t = th[:nz + 1], np.r_[1.0, th[nz + 1:]]
            if ct:
                A, B, C, D = canonical_ss(num_t, den_t, 0.0)
                Ad, Bd = discretize_ss(A, B, ts_data)
                yh = sim_ss(Ad, Bd, C, D, uu).ravel()
            else:
                yh = filt(num_t, den_t, uu)
            return y - yh

        th, cost = lm_minimize(resid, th0)
        return make_idtf(th[:nz + 1], np.r_[1.0, th[nz + 1:]],
                         ts_model, cost / len(y), delay)

    def tfest(it, a):
        if len(a) < 2:
            err("tfest: sys = tfest(data,np,nz,iodelay)")
        y, u, ts_data = siso_data(a[0], "tfest")
        np_ = int_scalar(a[1], "tfest", "np", 0)
        nz = int_scalar(a[2], "tfest", "nz", 0) \
            if len(a) >= 3 and text_of(a[2]) is None \
            and as_array(a[2]).size else max(np_ - 1, 0)
        iodelay, i = 0.0, 3
        if len(a) >= 4 and text_of(a[3]) is None:
            iodelay = scalar(a[3], "tfest", "iodelay")
            i = 4
        opts = name_values(a[i:], "tfest", ("ts",))
        ct = True
        if "ts" in opts:
            ts_req = scalar(opts["ts"], "tfest", "Ts")
            ct = ts_req == 0
            if not ct and abs(ts_req - ts_data) > 1e-12:
                err("tfest: Ts مدل با Ts داده برابر باشد یا "
                    "صفر (پیوسته)")
        if nz > np_:
            err("tfest: nz از np بزرگ‌تر نباشد")
        nk = int(round(iodelay / ts_data)) if iodelay else 0
        # discrete OE-style initialization
        th_arx = arx_theta(y, u, max(np_, 1), nz + 1, nk)
        den_d = np.r_[1.0, th_arx[:np_]] if np_ else \
            np.array([1.0])
        num_d = np.r_[np.zeros(nk), th_arx[np_:]] \
            if False else th_arx[np_:np_ + nz + 1]
        if not ct:
            return refine_tf(a[0], num_d, den_d, ts_data,
                             iodelay, "tfest")
        # continuous initialization from discrete poles/gain
        if np_:
            poles_d = np.roots(den_d)
            poles_c = np.log(poles_d.astype(complex)) / ts_data
            den_c = np.poly(poles_c).real
        else:
            den_c = np.array([1.0])
        gain = np.sum(num_d) / np.sum(den_d) \
            if np.sum(den_d) != 0 else 1.0
        num_c = np.zeros(nz + 1)
        num_c[-1] = gain * den_c[-1]
        return refine_tf(a[0], num_c, den_c, 0.0, iodelay,
                         "tfest")

    # ---------- procest ----------

    def proc_sim(params, structure, u, ts):
        """Simulate a process model; params dict of values."""
        k, flags = structure
        f = {"Kp": np.array([[params["Kp"]]]),
             "Integrator": np.array([[1.0 if "I" in flags
                                      else 0.0]])}
        if "Z" in flags:
            f["Tz"] = np.array([[params["Tz"]]])
        if "U" in flags:
            f["Tw"] = np.array([[params["Tw"]]])
            f["Zeta"] = np.array([[params["Zeta"]]])
            for j in range(k - 2):
                f[f"Tp{j + 1}"] = np.array(
                    [[params[f"Tp{j + 1}"]]])
        else:
            for j in range(k):
                f[f"Tp{j + 1}"] = np.array(
                    [[params[f"Tp{j + 1}"]]])
        num_, den = proc_tf(f)
        A, B, C, D = canonical_ss(num_, den, 0.0)
        td = params.get("Td", 0.0)
        if td:
            pos = np.arange(len(u)) - td / ts
            uu = np.interp(pos, np.arange(len(u)), u,
                           left=0.0, right=u[-1])
        else:
            uu = u
        if A.shape[0] == 0:
            return (D[0, 0] * uu).ravel()
        Ad, Bd = discretize_ss(A, B, ts)
        return sim_ss(Ad, Bd, C, D, uu).ravel()

    def procest(it, a):
        if len(a) < 2:
            err("procest: sys = procest(data,'P1D')")
        y, u, ts = siso_data(a[0], "procest")
        type_str = text_of(a[1])
        if type_str is None:
            err("procest: ساختار رشته‌ای چون 'P1D' لازم است")
        type_str = type_str.strip().upper()
        m = re.fullmatch(r"P([0-3])([ZDU I]*)", type_str)
        if not m:
            err("procest: ساختار Pk با پرچم‌های Z و D و U و I "
                "باشد، چون 'P1D' و 'P2DU'")
        k = int(m.group(1))
        flags = m.group(2).replace(" ", "")
        if len(set(flags)) != len(flags):
            err("procest: پرچم تکراری مجاز نیست")
        if "U" in flags and k < 2:
            err("procest: U دست‌کم دو قطب می‌خواهد")
        if "Z" in flags and k < 1:
            err("procest: Z دست‌کم یک قطب می‌خواهد")
        if len(a) > 2:
            name_values(a[2:], "procest", ())
        names = ["Kp"]
        if "U" in flags:
            names += ["Tw", "Zeta"] + \
                [f"Tp{j + 1}" for j in range(k - 2)]
        else:
            names += [f"Tp{j + 1}" for j in range(k)]
        if "Z" in flags:
            names.append("Tz")
        if "D" in flags:
            names.append("Td")
        log_names = {n for n in names
                      if n not in ("Kp", "Zeta")}

        def unpack(th):
            return {n: (math.exp(v) if n in log_names else v)
                    for n, v in zip(names, th)}

        def resid(th):
            try:
                return y - proc_sim(unpack(th), (k, flags),
                                    u, ts)
            except (OverflowError, ValueError):
                return np.full(len(y), 1e6)

        gain0 = float(np.mean(y) / np.mean(u)) \
            if np.mean(u) != 0 else 1.0
        if not np.isfinite(gain0) or gain0 == 0:
            gain0 = 1.0
        best = None
        for scale in (2.0, 10.0, 50.0):
            th0 = []
            for n in names:
                if n == "Kp":
                    th0.append(gain0)
                elif n == "Zeta":
                    th0.append(0.7)
                elif n == "Td":
                    th0.append(math.log(ts))
                else:
                    th0.append(math.log(scale * ts))
            th, cost = lm_minimize(resid, np.array(th0),
                                   maxiter=50)
            if best is None or cost < best[1]:
                best = (th, cost)
        params = unpack(best[0])
        fields = {"Type": "idproc",
                  "Structure": type_str,
                  "Ts": np.array([[0.0]]),
                  "NoiseVariance": np.array(
                      [[best[1] / len(y)]]),
                  "Integrator": np.array(
                      [[1.0 if "I" in flags else 0.0]])}
        for n in names:
            fields[n] = np.array([[params[n]]])
        return struct(fields)

    # ---------- predict / detrend (D2 overrides) ----------

    def predict_k_poly(A, B, C, D, F, y, u, kstep):
        n = len(y)
        uu = u if u is not None else np.zeros(n)
        w_u = filt(B, F, uu)
        e = filt(D, C, filt(A, [1.0], y) - filt(B, F, uu))
        v = filt(C, D, e)
        yh = np.zeros(n)
        for t in range(n):
            yext = y.copy()
            vext = v.copy()
            for s in range(max(0, t - kstep + 1), t + 1):
                val = w_u[s]
                for i in range(1, len(A)):
                    if s - i >= 0:
                        val -= A[i] * yext[s - i]
                vv = 0.0
                for i in range(1, len(C)):
                    if s - i >= 0 and s - i < t - kstep + 1:
                        vv += C[i] * e[s - i]
                for i in range(1, len(D)):
                    if s - i >= 0:
                        vv -= D[i] * vext[s - i]
                vext[s] = vv
                yext[s] = val + vv
            yh[t] = yext[t]
        return yh

    def predict441(it, a):
        if not (a and is_type(a[0], *MODEL_TYPES)):
            return ORIG["predict"](it, a)
        if len(a) < 2 or not is_type(a[1], "iddata"):
            err("predict: yp = predict(sys,data,k)")
        y2, u2, ts = parse_data(a[1], "predict")
        kstep = 1.0
        if len(a) >= 3 and text_of(a[2]) is None:
            ka = as_array(a[2])
            if isinstance(ka, str) or ka.size != 1:
                err("predict: k اسکالر باشد")
            kstep = float(ka.ravel()[0])
            rest = a[3:]
        else:
            rest = a[2:]
        if rest:
            name_values(rest, "predict", ())
        if kstep <= 0 or (np.isfinite(kstep)
                          and kstep != int(kstep)):
            err("predict: k صحیح مثبت یا Inf باشد")
        sim = np.isinf(kstep)
        model = a[0]
        x0_out = np.zeros((0, 0))
        if is_type(model, "idpoly"):
            _f, A, B, C, D, F, _mts = parse_idpoly(model,
                                                   "predict")
            if A.ndim == 3:  # MIMO arx: predictor recursion
                ny = A.shape[1]
                yh = np.zeros_like(y2)
                for t in range(len(y2)):
                    yext = y2.copy()
                    lo = 0 if sim else max(0, t - int(kstep) + 1)
                    for s in range(lo, t + 1):
                        val = np.zeros(ny)
                        for i in range(1, A.shape[2]):
                            if s - i >= 0:
                                val -= A[:, :, i] @ yext[s - i]
                        for j in range(B.shape[2]):
                            if s - j >= 0 and u2.size:
                                val += B[:, :, j] @ u2[s - j]
                        yext[s] = val
                    yh[t] = yext[t]
                return multi_out(it, [make_data(yh, u2, ts),
                                      x0_out])
            if B.ndim == 2 and B.shape[0] > 1:  # MISO
                y, _u, _ts = siso_data(a[1], "predict",
                                       need_input=False)
                w_u = sum(filt(B[r], F, u2[:, r])
                          for r in range(B.shape[0]))
                # fold input term into an equivalent B/F path
                e = filt(D, C, filt(A.ravel(), [1.0], y) - w_u)
                if sim:
                    yh = filt([1.0], A.ravel(), w_u)
                else:
                    yh = predict_k_poly(
                        A.ravel(), np.array([1.0]), C.ravel(),
                        D.ravel(), np.array([1.0]), y, w_u,
                        int(kstep))
                return multi_out(it, [make_data(
                    yh.reshape(-1, 1), u2, ts), x0_out])
            y, u, _ts = siso_data(a[1], "predict",
                                  need_input=False)
            uu = u if u.size else None
            if np.any(B != 0) and uu is None:
                err("predict: مدل ورودی دارد ولی داده ورودی "
                    "ندارد")
            if sim:
                yh = filt([1.0], A.ravel(),
                          filt(B.ravel(), F.ravel(),
                               uu if uu is not None
                               else np.zeros(len(y))))
            else:
                yh = predict_k_poly(A.ravel(), B.ravel(),
                                    C.ravel(), D.ravel(),
                                    F.ravel(), y, uu,
                                    int(kstep))
            return multi_out(it, [make_data(
                yh.reshape(-1, 1),
                u.reshape(-1, 1) if u.size else u2, ts),
                x0_out])
        if is_type(model, "idproc"):
            y, u, _ts = siso_data(a[1], "predict")
            f = model.data[0][0]
            params = {k: float(np.asarray(f[k]).ravel()[0])
                      for k in ("Kp", "Tp1", "Tp2", "Tp3",
                                "Tz", "Td", "Tw", "Zeta")
                      if k in f}
            type_str = f.get("Structure", "P1")
            mm = re.fullmatch(r"P([0-3])([ZDU I]*)",
                              str(type_str))
            structure = (int(mm.group(1)),
                         mm.group(2).replace(" ", ""))
            yh = proc_sim(params, structure, u, ts)
            return multi_out(it, [make_data(
                yh.reshape(-1, 1), u.reshape(-1, 1), ts),
                x0_out])
        # idss / idtf via state space
        A, B, C, D, K, x0, ts_model = model_to_ss(model,
                                                  "predict")
        if is_type(model, "idtf"):
            _f, _n, _d, _t, delay = parse_idtf(model, "predict")
            if delay:
                nk = int(round(delay / ts))
                u2 = np.vstack([np.zeros((nk, u2.shape[1])),
                                u2])[:len(u2)] if u2.size else u2
        if ts_model == 0:
            A, B = discretize_ss(A, B, ts)
            K = np.zeros_like(K)
        if u2.size == 0:
            u2 = np.zeros((len(y2), B.shape[1]))
        nx = A.shape[0]
        x0_out = x0.reshape(-1, 1)
        if sim:
            yh = sim_ss(A, B, C, D, u2, x0)
        else:
            k = int(kstep)
            yh = np.zeros_like(y2)
            # one-step predictor states xhat(t|t-1)
            xhat = np.zeros((len(y2) + 1, nx))
            xhat[0] = x0
            for t in range(len(y2)):
                innov = y2[t] - C @ xhat[t] - D @ u2[t]
                xhat[t + 1] = A @ xhat[t] + B @ u2[t] + K @ innov
            for t in range(len(y2)):
                x = xhat[max(0, t - k + 1)].copy()
                for s in range(max(0, t - k + 1), t + 1):
                    if s == t:
                        yh[t] = C @ x + D @ u2[t]
                    x = A @ x + B @ u2[s]
        return multi_out(it, [make_data(yh, u2, ts), x0_out])

    def detrend441(it, a):
        if not (a and is_type(a[0], "iddata")):
            return ORIG["detrend"](it, a)
        y, u, ts = parse_data(a[0], "detrend")
        order = 0
        trend_in = None
        if len(a) >= 2:
            t = text_of(a[1])
            if t is not None:
                tl = t.strip().lower()
                if tl == "constant":
                    order = 0
                elif tl == "linear":
                    order = 1
                else:
                    err("detrend: گزینهٔ 'constant' یا 'linear' "
                        "باشد")
            elif is_type(a[1], "idtrend"):
                trend_in = a[1].data[0][0]
            else:
                order = int_scalar(a[1], "detrend", "order", 0)
                if order > 1:
                    err("detrend: order صفر (میانگین) یا 1 "
                        "(روند خطی) باشد")
        n = len(y)
        tt = np.arange(n, dtype=float)

        def remove(sig):
            if sig.size == 0:
                return sig, np.zeros((1, 0)), np.zeros((1, 0))
            if trend_in is not None:
                key = "MeanY" if sig is y else "MeanU"
                skey = "SlopeY" if sig is y else "SlopeU"
                mean = np.asarray(trend_in[key], dtype=float)
                slope = np.asarray(trend_in[skey], dtype=float)
                return sig - mean - np.outer(tt, slope.ravel()), \
                    mean, slope
            if order == 0:
                mean = sig.mean(axis=0, keepdims=True)
                return sig - mean, mean, np.zeros_like(mean)
            design = np.column_stack([np.ones(n), tt])
            coef, *_ = np.linalg.lstsq(design, sig, rcond=None)
            return sig - design @ coef, coef[0:1], coef[1:2]

        y_out, mean_y, slope_y = remove(y)
        u_out, mean_u, slope_u = remove(u)
        trend = struct({
            "Type": "idtrend", "MeanY": mean_y,
            "SlopeY": slope_y, "MeanU": mean_u,
            "SlopeU": slope_u,
            "Order": np.array([[float(order)]])})
        return multi_out(it, [make_data(y_out, u_out, ts),
                              trend])

    # ---------- arx MIMO / IntegrateNoise (D3 override) ----------

    def arx441(it, a):
        # split trailing name-value options
        opts = {}
        core = list(a)
        while len(core) >= 2 and text_of(core[-2]) is not None:
            opts[text_of(core[-2]).strip().lower()] = core[-1]
            core = core[:-2]
        for k in opts:
            if k != "integratenoise":
                err(f"arx: گزینهٔ '{k}' پشتیبانی نمی‌شود")
        integrate = False
        if "integratenoise" in opts:
            v = as_array(opts["integratenoise"])
            if isinstance(v, str) or v.size != 1:
                err("arx: IntegrateNoise منطقی اسکالر باشد")
            integrate = bool(v.ravel()[0])
        if not core or not is_type(core[0], "iddata"):
            if integrate:
                err("arx: IntegrateNoise با داده iddata باشد")
            return ORIG["arx"](it, a)
        y, u, ts = parse_data(core[0], "arx")
        ny = y.shape[1] if y.ndim == 2 else 1
        nu = u.shape[1] if u.size and u.ndim == 2 else 0
        if ny == 1 and nu <= 1 and not integrate:
            return ORIG["arx"](it, a)
        if len(core) < 2:
            err("arx: orders لازم است")
        na, nb, nk = orders_vec(core[1], "arx", 3)
        if nu == 0 and nb:
            err("arx: داده ورودی لازم دارد")
        yy, uu = y, u
        if integrate:
            yy = np.diff(y, axis=0)
            uu = np.diff(u, axis=0) if u.size else u
        n = len(yy)
        start = max(na, nk + nb - 1 if nb else 0)
        if n - start < na * ny + nb * nu:
            err("arx: داده برای این مرتبه‌ها کوتاه است")
        rows, rhs = [], []
        for t in range(start, n):
            row = []
            for i in range(1, na + 1):
                row.extend(-yy[t - i])
            for j in range(nb):
                row.extend(uu[t - nk - j])
            rows.append(row)
            rhs.append(yy[t])
        phi, rhs = np.array(rows), np.array(rhs)
        theta, *_ = np.linalg.lstsq(phi, rhs, rcond=None)
        resid = rhs - phi @ theta
        nv = float(np.mean(resid ** 2))
        extra = {}
        if integrate:
            extra["IntegrateNoise"] = np.array([[1.0]])
        if ny == 1:
            A = np.r_[1.0, theta[:na, 0]]
            B = np.zeros((nu, nk + nb))
            for c in range(nu):
                for j in range(nb):
                    B[c, nk + j] = theta[na + j * nu + c, 0]
            fields = {"Type": "idpoly",
                      "A": A.reshape(1, -1), "B": B,
                      "C": np.array([[1.0]]),
                      "D": np.array([[1.0]]),
                      "F": np.array([[1.0]]),
                      "Ts": np.array([[ts]]),
                      "NoiseVariance": np.array([[nv]])}
            fields.update(extra)
            return struct(fields)
        A3 = np.zeros((ny, ny, na + 1))
        A3[:, :, 0] = np.eye(ny)
        for i in range(na):
            A3[:, :, i + 1] = theta[i * ny:(i + 1) * ny].T
        B3 = np.zeros((ny, nu, nk + nb))
        for j in range(nb):
            B3[:, :, nk + j] = \
                theta[na * ny + j * nu:
                      na * ny + (j + 1) * nu].T
        fields = {"Type": "idpoly", "A": A3, "B": B3,
                  "C": np.array([[1.0]]),
                  "D": np.array([[1.0]]),
                  "F": np.array([[1.0]]),
                  "Ts": np.array([[ts]]),
                  "NoiseVariance": np.array([[nv]]),
                  "Ny": np.array([[float(ny)]]),
                  "Nu": np.array([[float(nu)]])}
        fields.update(extra)
        return struct(fields)

    # ---------- class / isa / isobject (D4 overrides) ----------

    def sysid_type(v):
        if isinstance(v, StructArray) and v.size == 1:
            t = v.data[0][0].get("Type")
            if t in SYSID_TYPES:
                return t
        return None

    def class441(it, a):
        if len(a) == 1:
            t = sysid_type(a[0])
            if t is not None:
                return t
        return ORIG["class"](it, a)

    def isa441(it, a):
        if len(a) == 2 and text_of(a[1]) is not None:
            t = sysid_type(a[0])
            if t is not None:
                target = text_of(a[1]).strip()
                hit = target == t or target == "idmodel" \
                    and t in MODEL_TYPES
                return np.array([[bool(hit)]])
        return ORIG["isa"](it, a)

    def isobject441(it, a):
        if len(a) == 1 and sysid_type(a[0]) is not None:
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity_):
        S[nm] = (fn, help_text, arity_, cat)

    Z30 = ("z=iddata([0.5;1.2;0.8;1.9;0.4;-0.6;0.9;0.2;1.4;"
           "0.1;-0.8;0.6;1.7;0.3;1.1;0.0;1.5;2.0;0.2;-0.9;"
           "0.7;-0.1;1.3;1.8;0.0;0.9;-0.4;-1.0;0.5;-0.2],"
           "[1;-1;1;1;-1;-1;1;-1;1;-1;-1;1;1;-1;1;-1;1;1;-1;"
           "-1;1;-1;1;1;-1;1;-1;-1;1;-1],0.25); ")

    add("idss", idss,
        "sys = idss(A,B,C,D,K,x0,Ts)\n"
        "مدل فضای حالت شناسایی‌شده؛ idss(nx,ny,nu) مدل خالی و "
        "idss(sys) تبدیل از idpoly و idtf است. Ts صفر یعنی "
        "پیوسته.\n"
        "مثال: s = idss([0.5 0.1;0 0.2],[1;0.5],[1 2],0.3)",
        (-1, 1))
    add("idtf", idtf,
        "sys = idtf(num,den,Ts)\n"
        "مدل تابع تبدیل شناسایی‌شده؛ Ts صفر (پیش‌فرض) پیوسته "
        "است و idtf(sys) تبدیل از idpoly و idss است.\n"
        "مثال: t = idtf([0 1 0.5],[1 -1.5 0.7],0.25)",
        (-1, 1))
    add("idfrd", idfrd,
        "sys = idfrd(resp,freq,Ts)\n"
        "دادهٔ پاسخ فرکانسی؛ idfrd(sys,w) پاسخ مدل در "
        "فرکانس‌های w (رادیان بر ثانیه) است.\n"
        "مثال: f = idfrd([1+1i;2-1i],[0.1;0.2],0.25)",
        (-1, 1))
    add("idpoly", idpoly441,
        "sys = idpoly(A,B,C,D,F,'Ts',Ts)\n"
        "مدل چندجمله‌ای A y = (B/F) u + (C/D) e؛ idpoly(sys) "
        "تبدیل از idss و idtf گسسته است.\n"
        "مثال: m = idpoly([1 -1.5 0.7],[0 1 0.5])", (-1, 1))
    add("getpvec", getpvec,
        "pvec = getpvec(sys)\n"
        "بردار پارامترهای آزاد مدل؛ خروجی دوم dpvec عدم‌قطعیت "
        "است (این‌جا صفر، کوواریانس برآورد نمی‌شود).\n"
        "مثال: p=idpoly([1 -1.5 0.7],[0 1 0.5]); "
        "v = getpvec(p)", (-1, 2))
    add("setpvec", setpvec,
        "sys = setpvec(sys,pvec)\n"
        "نشاندن پارامترهای آزاد مدل از بردار pvec هم‌طول "
        "getpvec.\n"
        "مثال: p=idpoly([1 -1.5 0.7],[0 1 0.5]); "
        "q = setpvec(p,getpvec(p))", (-1, 1))
    add("idinput", idinput,
        "u = idinput(N,type,band,levels,sinedata)\n"
        "سیگنال ورودی شناسایی: type یکی از 'rbs' (پیش‌فرض) و "
        "'rgs' و 'prbs' و 'sine'؛ band کسر نایکوئیست و "
        "levels=[minu maxu] است (برای rgs میانگین ± انحراف "
        "معیار). خروجی دوم sine فرکانس‌هاست.\n"
        "مثال: u = idinput(200,'rbs',[0 0.5],[-1 1])",
        (-1, 2))
    add("ivx", ivx,
        "sys = ivx(data,[na nb nk],x)\n"
        "برآورد ARX با متغیر ابزاری دلخواه x؛ تأخیرهای ورودی "
        "خودکار به ابزارها افزوده می‌شوند.\n"
        "مثال: " + Z30 + "m = ivx(z,[2 2 1],z.y)",
        (-1, 1))
    add("ivar", ivar,
        "sys = ivar(y,na,nc)\n"
        "برآورد AR سری زمانی با متغیر ابزاری؛ nc مرتبهٔ نویز "
        "MA و پیش‌فرضش na است.\n"
        "مثال: y=iddata(sin(0.9*(1:200)'),[]); m = ivar(y,2)",
        (-1, 1))
    add("polyest", polyest,
        "sys = polyest(data,[na nb nc nd nf nk])\n"
        "برآورد مدل چندجمله‌ای عمومی با روش خطای پیش‌بینی؛ "
        "صورت polyest(data,sys) از مدل آغازین شروع می‌کند.\n"
        "مثال: " + Z30 + "m = polyest(z,[2 2 0 0 0 1])",
        (-1, 1))
    add("pem", pem,
        "sys = pem(data,orders) یا pem(data,sys) یا "
        "pem(data,nx)\n"
        "برآورد خطای پیش‌بینی عمومی: مرتبه‌های چندجمله‌ای "
        "[na nb nc nd nf nk]، پالایش مدل آغازین، یا مدل "
        "فضای حالت مرتبهٔ nx.\n"
        "مثال: " + Z30 + "m = pem(z,[2 2 2 0 0 1])",
        (-1, 1))
    add("impulseest", impulseest,
        "sys = impulseest(data,n,nk)\n"
        "برآورد ناپارامتری پاسخ ضربه (FIR مرتبهٔ n با تأخیر "
        "nk) به صورت مدل idtf؛ کمترین مربعات بی‌تنظیم است.\n"
        "مثال: " + Z30 + "m = impulseest(z,10,1)", (-1, 1))
    add("spafdr", spafdr,
        "g = spafdr(data,res,w)\n"
        "برآورد پاسخ فرکانسی با تحلیل طیفی و وضوح "
        "فرکانس‌وابسته؛ res وضوح (پیش‌فرض 20) و w فرکانس‌ها "
        "است.\n"
        "مثال: " + Z30 + "g = spafdr(z,20)", (-1, 1))
    add("n4sid", n4sid,
        "sys = n4sid(data,nx)\n"
        "برآورد فضای حالت زیرفضایی (تصویر MOESP)؛ گسستهٔ "
        "پیش‌فرض و با 'Ts',0 پیوسته است و MIMO را می‌پذیرد.\n"
        "مثال: " + Z30 + "m = n4sid(z,2)", (-1, 1))
    add("ssest", ssest,
        "sys = ssest(data,nx,'Ts',Ts)\n"
        "برآورد فضای حالت با پالایش خطای شبیه‌سازی از آغاز "
        "n4sid؛ پیوستهٔ پیش‌فرض و با 'Ts',data.Ts گسسته است.\n"
        "مثال: " + Z30 + "m = ssest(z,2,'Ts',0.25)",
        (-1, 1))
    add("tfest", tfest,
        "sys = tfest(data,np,nz,iodelay,'Ts',Ts)\n"
        "برآورد تابع تبدیل با np قطب و nz صفر؛ پیوستهٔ "
        "پیش‌فرض و با 'Ts',data.Ts گسسته است.\n"
        "مثال: " + Z30 + "m = tfest(z,2,1,0.25)", (-1, 1))
    add("procest", procest,
        "sys = procest(data,'P1D')\n"
        "برآورد مدل فرایندی پیوسته با ساختار Pk و پرچم‌های Z "
        "(صفر) و D (تأخیر) و U (کم‌میرا) و I (انتگرال‌گیر)؛ "
        "پارامترها Kp و Tp و Tz و Td و Tw و Zeta هستند.\n"
        "مثال: " + Z30 + "m = procest(z,'P1D')", (-1, 1))
    add("predict", predict441,
        "yp = predict(sys,data,k)\n"
        "پیش‌بینی k گامی مدل شناسایی سیستم روی داده "
        "(k=Inf شبیه‌سازی است)؛ صورت predict(mdl,Xnew) مدل "
        "رگرسیون نیز هست.\n"
        "مثال: " + Z30 + "m=arx(z,[2 2 1]); "
        "yp = predict(m,z,1)", (-1, 2))
    add("detrend", detrend441,
        "zd = detrend(z,order)\n"
        "روندزدایی دادهٔ iddata: order صفر میانگین و 1 روند "
        "خطی را از ورودی و خروجی برمی‌دارد و خروجی دوم "
        "اطلاعات روند است؛ صورت عددی detrend(A) نیز هست.\n"
        "مثال: " + Z30 + "zd = detrend(z)", (-1, 2))
    add("arx", arx441,
        "sys = arx(data,[na nb nk])\n"
        "برآورد ARX با کمترین مربعات؛ چندخروجی و چندورودی با "
        "مرتبهٔ اسکالر مشترک و گزینهٔ 'IntegrateNoise' نیز "
        "هست.\n"
        "مثال: " + Z30 + "m = arx(z,[2 2 1])", (-1, 1))
    add("class", class441,
        "c = class(obj)\n"
        "نام کلاس مقدار؛ برای شیءهای شناسایی سیستم نام "
        "واقعی (iddata و idpoly و idss و idtf و idfrd و "
        "idproc) است.\n"
        "مثال: c = class(iddata([1;2],[1;1]))", (1, 1))
    add("isa", isa441,
        "tf = isa(obj,'classname')\n"
        "بررسی کلاس، با شیءهای شناسایی سیستم و ابرکلاس "
        "'idmodel'.\n"
        "مثال: tf = isa(iddata([1;2],[1;1]),'iddata')",
        (2, 1))
    add("isobject", isobject441,
        "tf = isobject(obj)\n"
        "اگر مقدار شیء باشد 1؛ شیءهای شناسایی سیستم شیء "
        "شمرده می‌شوند.\n"
        "مثال: tf = isobject(idtf([1],[1 1]))", (1, 1))
    return S
