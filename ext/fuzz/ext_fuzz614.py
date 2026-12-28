"""گام ۶۱۴ — ماندهٔ مستند Communications Toolbox (لاین ۲).

هستهٔ مخابرات در گام ۴۱۸ و سازگاری مدولاسیون در گام ۴۲۱
ساخته شد؛ این گام ماندهٔ مستند و غایب را می‌سازد (۲۴ نام):
oqpskmod و oqpskdemod (صورت میراثی، حذف‌شده در R2017b)،
bersync و berfit و semianalytic، bsc، سه‌گانهٔ CRC
(crcConfig و crcGenerate و crcDetect، از R2024a)، آرایهٔ
gf و gfprimck و gfprimfd و gfrank و gfroots و gflineq و
gfrepcov و isprimitive و genpoly2b، منابع randint
(میراثی، حذف‌شده در R2016b) و randerr و randsrc،
frequencyOffset و ldpcEncoderConfig و ldpcEncode.
قراردادها از صفحه‌های رسمی MathWorks (R2026b) خوانده شد؛
bersync با مثال رسمی (EbNo=[4 8 12] و timerr=0.2) و CRC
مستقیم با مقادیر کنترلی کاتالوگ CRC (XMODEM و
CCITT-FALSE و X25 و CRC-32 برای «123456789») سنجیده شد.
انحراف‌ها D1 تا D8 در fuzz614-fa.md کاتالوگ دارند. ثبت با
glob خودکار ext_*.py است؛ mr.py دست نخورد و هیچ نام
موجودی override نمی‌شود.
"""

import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    cat = "مخابرات"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def mat(name, v, what="ورودی", finite=True, complex_ok=False):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v),
                           dtype=complex if complex_ok else float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or (finite
                           and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی متناهی است")
        if not complex_ok and np.iscomplexobj(a):
            err(name, f"{what} ماتریس عددی حقیقی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def int_scalar(name, v, what, lo=None, hi=None):
        x = scalar(name, v, what)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(name, f"{what} عدد صحیح در بازهٔ مجاز است")
        return int(x)

    def nv_pairs(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None:
                err(name, "نام گزینه رشته است")
            match = [x for x in allowed
                     if x.lower() == k.lower()]
            if not match:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[match[0]] = args[i + 1]
        return out

    def type_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("Type")
        return None

    def fields(name, v, *types):
        if type_of(v) not in types:
            err(name, "شیء " + " یا ".join(types) + " لازم است")
        return v.data[0][0]

    def truthy(name, v, what):
        t = text_of(v)
        if t is not None:
            if t.strip().lower() in ("true", "on", "yes"):
                return True
            if t.strip().lower() in ("false", "off", "no"):
                return False
            err(name, f"{what} منطقی است")
        return scalar(name, v, what) != 0.0

    def rng_of(it, seed=None):
        if seed is not None:
            return np.random.default_rng(int(seed) % (2 ** 32))
        rng = getattr(it, "_rng", None)
        return rng if rng is not None else np.random.default_rng()

    def seed_arg(name, v):
        if v is None or is_empty(v):
            return None
        return int_scalar(name, v, "seed", lo=0)

    def bits_mat(name, v, what="داده"):
        a = mat(name, v, what)
        if np.any((a != 0) & (a != 1)):
            err(name, f"{what} دودویی است")
        return a.astype(int)

    # ---------- OQPSK (legacy oqpskmod/oqpskdemod) ----------
    def gray_code(pos):
        return pos ^ (pos >> 1)

    def oqpsk_points(ini_phase, symorder, name):
        # labels[pos] = symbol at angle ini_phase + pos*pi/2
        if symorder is None or (isinstance(symorder, str)
                                and symorder.lower() == "gray"):
            labels = [gray_code(p) for p in range(4)]
        elif isinstance(symorder, str) \
                and symorder.lower() in ("bin", "binary"):
            labels = [0, 1, 2, 3]
        else:
            lab = mat(name, symorder, "symorder").ravel()
            if sorted(lab.astype(int)) != [0, 1, 2, 3] \
                    or np.any(lab != np.round(lab)):
                err(name, "symorder جایگشت 0:3 است")
            labels = [int(x) for x in lab]
        pts = np.array([np.exp(1j * (ini_phase + p * math.pi / 2))
                        for p in range(4)])
        return pts, labels

    def oqpsk_parse(name, a):
        ini_phase = math.pi / 4
        symorder = None
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StructArray):
            arr = mat(name, rest[0], "ini_phase")
            if arr.size == 1:
                ini_phase = float(arr.ravel()[0])
                rest.pop(0)
        opts = {}
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() not in (
                    "inputtype", "outputtype"):
            symorder = text_of(rest.pop(0)).strip()
            if symorder.lower() not in ("gray", "bin", "binary"):
                err(name, "symorder یکی از 'gray' و 'bin' است")
        elif rest and text_of(rest[0]) is None:
            symorder = rest.pop(0)
        if rest:
            opts = nv_pairs(name, rest,
                            ["InputType", "OutputType"])
        return ini_phase, symorder, opts

    def b_oqpskmod(it, a):
        name = "oqpskmod"
        if not a:
            err(name, "y = oqpskmod(x,ini_phase,symorder)")
        ini_phase, symorder, opts = oqpsk_parse(name, a)
        pts, labels = oqpsk_points(ini_phase, symorder, name)
        pos_of = np.empty(4, dtype=int)
        pos_of[labels] = np.arange(4)
        x = mat(name, a[0], "x")
        itype = text_of(opts.get("InputType")) or "integer"
        if itype.lower() == "bit":
            if x.shape[0] % 2 or np.any((x != 0) & (x != 1)):
                err(name, "ورودی بیتی سطر زوج و دودویی است")
            syms = (2 * x[0::2] + x[1::2]).astype(int)
        elif itype.lower() == "integer":
            if np.any(x != np.round(x)) or np.any(x < 0) \
                    or np.any(x > 3):
                err(name, "نمادها صحیح در [0,3] هستند")
            syms = x.astype(int)
        else:
            err(name, "InputType یکی از 'integer' و 'bit' است")
        p = pts[pos_of[syms]]          # symbols x channels
        out = np.zeros((2 * p.shape[0], p.shape[1]), dtype=complex)
        # Q delayed half a symbol: even sample carries the
        # previous symbol's Q (zero before the first symbol)
        q_prev = np.vstack([np.zeros((1, p.shape[1])),
                            p.imag[:-1]]) if len(p) else p.imag
        out[0::2] = p.real + 1j * q_prev
        out[1::2] = p
        return out

    def b_oqpskdemod(it, a):
        name = "oqpskdemod"
        if not a:
            err(name, "z = oqpskdemod(y,ini_phase,symorder)")
        ini_phase, symorder, opts = oqpsk_parse(name, a)
        pts, labels = oqpsk_points(ini_phase, symorder, name)
        y = mat(name, a[0], "y", complex_ok=True)
        if y.shape[0] % 2:
            err(name, "شمار نمونه‌ها زوج است (دو نمونه در نماد)")
        rec = y[0::2].real + 1j * y[1::2].imag
        dist = np.abs(rec[:, :, None] - pts[None, None, :])
        syms = np.array(labels)[np.argmin(dist, axis=2)]
        otype = text_of(opts.get("OutputType")) or "integer"
        if otype.lower() == "bit":
            out = np.zeros((2 * syms.shape[0], syms.shape[1]))
            out[0::2] = syms // 2
            out[1::2] = syms % 2
            return out
        if otype.lower() != "integer":
            err(name, "OutputType یکی از 'integer' و 'bit' است")
        return syms.astype(float)

    # ---------- BER: bersync / berfit / semianalytic ----------
    def qfunc(x):
        from scipy.special import erfc
        return 0.5 * erfc(np.asarray(x, dtype=float)
                          / math.sqrt(2.0))

    def b_bersync(it, a):
        name = "bersync"
        if len(a) != 3:
            err(name, "ber = bersync(EbNo,timerr,'timing')")
        ebno = mat(name, a[0], "EbNo")
        sigma = scalar(name, a[1], "خطای هم‌زمانی")
        kind = text_of(a[2])
        if kind is None:
            err(name, "نوع خطا رشته است")
        kind = kind.strip().lower()
        if kind in ("timing", "timerr"):
            if not 0.0 <= sigma <= 0.5:
                err(name, "timerr در [0,0.5] است")
        elif kind in ("carrier", "phaserr"):
            if sigma < 0:
                err(name, "phaserr نامنفی است")
        else:
            err(name, "نوع یکی از 'timing' و 'carrier' است")
        s = np.sqrt(2.0 * 10.0 ** (ebno / 10.0))
        if sigma < np.finfo(float).eps:
            return qfunc(s)
        # E[f(eps)], eps ~ N(0,sigma^2); adaptive quadrature
        # (the timing integrand has a kink at eps=0)
        from scipy.integrate import quad
        norm = 1.0 / (sigma * math.sqrt(2.0 * math.pi))

        def integrand(eps, sv):
            density = norm * math.exp(-eps * eps
                                      / (2.0 * sigma * sigma))
            if kind in ("timing", "timerr"):
                # adjacent bit same sign w.p. 1/2 (amplitude
                # 1), opposite w.p. 1/2 (amplitude 1-2|eps|)
                return density * (
                    0.5 * float(qfunc(sv))
                    + 0.5 * float(qfunc(sv * (1.0
                                              - 2.0 * abs(eps)))))
            return density * float(qfunc(sv * math.cos(eps)))

        out = np.empty_like(s)
        bound = 12.0 * sigma + 1.0
        for idx in np.ndindex(s.shape):
            sv = float(s[idx])
            out[idx] = quad(integrand, -bound, 0.0, args=(sv,),
                            epsabs=1e-14, epsrel=1e-12,
                            limit=200)[0] \
                + quad(integrand, 0.0, bound, args=(sv,),
                       epsabs=1e-14, epsrel=1e-12,
                       limit=200)[0]
        return out

    BERFIT_TYPES = ("exp", "exp+const", "polyRatio",
                    "doubleExp+const")

    def berfit_model(kind, coeffs, x):
        x = np.asarray(x, dtype=float)
        if kind == "exp":
            a1, a2, a3, a4 = coeffs
            base = np.maximum(x - a2, 0.0)
            return a1 * np.exp(-a4 * base ** a3)
        if kind == "exp+const":
            return berfit_model("exp", coeffs[:4], x) + coeffs[4]
        if kind == "doubleExp+const":
            return berfit_model("exp", coeffs[:4], x) \
                + berfit_model("exp", coeffs[4:8], x) + coeffs[8]
        if kind == "polyRatio":
            a1, a2, a3, a4, a5, a6 = coeffs
            return (a1 * x ** 2 + a2 * x + a3) \
                / (x ** 3 + a4 * x ** 2 + a5 * x + a6)
        err("berfit", f"fittype ناشناخته {kind}")

    def berfit_one(kind, x, log_emp, x_fit):
        from scipy.optimize import minimize
        ncoef = {"exp": 4, "exp+const": 5, "polyRatio": 6,
                 "doubleExp+const": 9}[kind]
        emp = np.exp(log_emp)

        def objective(c):
            with np.errstate(all="ignore"):
                f = berfit_model(kind, c, x)
            if not np.all(np.isfinite(f)) or np.any(f <= 0):
                return 1e100
            r = np.log(f) - log_emp
            return float(r @ r)

        starts = []
        a1 = float(emp[0])
        if kind == "exp":
            starts = [[a1, 0.0, 0.5, 0.5], [a1, 0.0, 1.0, 0.1],
                      [1.0, 0.0, 0.3, 1.0]]
        elif kind == "exp+const":
            starts = [[a1, 0.0, 0.5, 0.5, emp[-1] / 2],
                      [a1, 0.0, 1.0, 0.1, 0.0]]
        elif kind == "doubleExp+const":
            starts = [[a1 / 2, 0.0, 0.5, 0.5,
                       a1 / 2, 0.0, 1.0, 0.05, emp[-1] / 2]]
        else:
            starts = [[0.0, 0.0, a1, 0.0, 0.0, 1.0],
                      [a1, 0.0, 0.0, 1.0, 0.0, 1.0],
                      [0.0, a1, 0.0, 0.0, 1.0, 1.0]]
        best = None
        total_eval = 0
        total_iter = 0
        for c0 in starts:
            res = minimize(objective, np.array(c0, float),
                           method="Nelder-Mead",
                           options={"maxfev": 20000,
                                    "maxiter": 20000,
                                    "xatol": 1e-10,
                                    "fatol": 1e-12})
            total_eval += int(res.nfev)
            total_iter += int(res.nit)
            if best is None or res.fun < best.fun:
                best = res
        coeffs = np.asarray(best.x, float)
        with np.errstate(all="ignore"):
            fitted = berfit_model(kind, coeffs, x_fit)
        valid = np.all(np.isfinite(fitted)) \
            and np.all(fitted >= 0) and np.all(fitted <= 1) \
            and np.all(np.diff(fitted) <= 1e-12)
        return coeffs, float(best.fun), fitted, valid, \
            total_eval, total_iter

    def b_berfit(it, a):
        name = "berfit"
        if len(a) < 2:
            err(name, "fitber = berfit(empEbNo,empber,fitEbNo,"
                      "options,fittype)")
        emp_ebno = mat(name, a[0], "empEbNo")
        emp_ber = mat(name, a[1], "empber")
        if emp_ebno.size != emp_ber.size or emp_ebno.size < 4:
            err(name, "empEbNo و empber هم‌طول و دست‌کم ۴ نقطه")
        emp_x = emp_ebno.ravel(order="F")
        emp_y = emp_ber.ravel(order="F")
        if np.any(np.diff(emp_x) <= 0):
            err(name, "empEbNo صعودی است")
        if np.any(emp_y <= 0) or np.any(emp_y > 1):
            err(name, "empber در (0,1] است؛ صفر لگاریتم ندارد")
        fit_ebno = emp_ebno
        if len(a) > 2 and not is_empty(a[2]):
            fit_ebno = mat(name, a[2], "fitEbNo")
            if fit_ebno.size < emp_ebno.size:
                err(name, "طول fitEbNo دست‌کم empEbNo است")
            if np.any(np.diff(fit_ebno.ravel(order="F")) < 0):
                err(name, "fitEbNo صعودی است")
        if len(a) > 3 and not is_empty(a[3]) \
                and not isinstance(a[3], StructArray):
            err(name, "options ساختار است یا []")
        fittype = None
        if len(a) > 4:
            fittype = text_of(a[4])
            if fittype is None:
                err(name, "fittype رشته است")
            fittype = fittype.strip()
            match = [t for t in BERFIT_TYPES + ("all",)
                     if t.lower() == fittype.lower()]
            if not match:
                err(name, "fittype یکی از 'exp' و 'exp+const' و "
                          "'polyRatio' و 'doubleExp+const' و "
                          "'all' است")
            fittype = match[0]
        x = 10.0 ** (emp_x / 10.0)
        x_fit = 10.0 ** (fit_ebno.ravel(order="F") / 10.0)
        # documented best-fit example selects polyRatio;
        # doubleExp+const is tried only on request / 'all'
        kinds = ("exp", "exp+const", "polyRatio") \
            if fittype is None else \
            BERFIT_TYPES if fittype == "all" else (fittype,)
        results = []
        for kind in kinds:
            coeffs, sse, fitted, valid, nfev, nit = \
                berfit_one(kind, x, np.log(emp_y), x_fit)
            results.append((kind, coeffs, sse, fitted, valid,
                            nfev, nit))
        valid_results = [r for r in results if r[4]]
        if valid_results:
            kind, coeffs, sse, fitted, _v, nfev, nit = min(
                valid_results, key=lambda r: r[2])
            exit_state = "The curve fit converged to a solution."
            coeffs_out = coeffs.reshape(-1, 1)
        else:
            kind, _c, sse, fitted, _v, nfev, nit = min(
                results, key=lambda r: r[2])
            fitted = np.full_like(fitted, np.nan)
            exit_state = "No desirable fit was found."
            coeffs_out = np.zeros((0, 0))
        fitber = fitted.reshape(fit_ebno.shape, order="F")
        props = struct({
            "fitType": kind,
            "coeffs": coeffs_out,
            "sumSqErr": np.array([[sse]]),
            "exitState": exit_state,
            "funcCount": np.array([[float(nfev)]]),
            "iterations": np.array([[float(nit)]])})
        return multi_out(it, [fitber, props])

    def constellation(name, modtype, m):
        if modtype == "pam":
            pts = np.array([2 * i - m + 1 for i in range(m)],
                           dtype=complex)
            labels = [gray_code(i) for i in range(m)]
            return pts, labels
        if modtype == "psk":
            pts = np.exp(2j * math.pi * np.arange(m) / m)
            labels = [gray_code(i) for i in range(m)]
            return pts, labels
        if modtype == "qam":
            root = int(round(math.sqrt(m)))
            if root * root != m:
                err(name, "qam مربعی این‌جا M مربع کامل می‌خواهد")
            levels = np.array([2 * i - root + 1
                               for i in range(root)], float)
            pts, labels = [], []
            half = int(round(math.log2(root)))
            for iq, q in enumerate(levels):
                for ii, i_ in enumerate(levels):
                    pts.append(i_ + 1j * q)
                    labels.append((gray_code(iq) << half)
                                  | gray_code(ii))
            return np.array(pts), labels
        err(name, "modtype یکی از 'pam' و 'psk' و 'qam' است")

    def b_semianalytic(it, a):
        name = "semianalytic"
        if len(a) < 5:
            err(name, "ber = semianalytic(txsig,rxsig,modtype,"
                      "M,Nsamp,num,den,EbNo)")
        tx = mat(name, a[0], "txsig", complex_ok=True).ravel(
            order="F")
        rx = mat(name, a[1], "rxsig", complex_ok=True).ravel(
            order="F")
        modtype = text_of(a[2])
        if modtype is None:
            err(name, "modtype رشته است")
        modtype = modtype.strip().lower()
        if modtype not in ("pam", "psk", "qam"):
            err(name, "modtype یکی از 'pam' و 'psk' و 'qam' است")
        m = int_scalar(name, a[3], "M", lo=2)
        k = math.log2(m)
        if k != int(k):
            err(name, "M توان ۲ است")
        k = int(k)
        nsamp = int_scalar(name, a[4], "Nsamp", lo=1)
        rest = list(a[5:])
        num = np.ones(nsamp) / nsamp
        den = np.array([1.0])
        ebno = np.arange(0.0, 21.0).reshape(1, -1)
        if len(rest) >= 2:
            num = mat(name, rest[0], "num").ravel(order="F")
            den = mat(name, rest[1], "den").ravel(order="F")
            rest = rest[2:]
        if rest:
            ebno = mat(name, rest[0], "EbNo")
        if len(tx) != len(rx) or len(tx) < nsamp:
            err(name, "txsig و rxsig هم‌طول و دست‌کم Nsamp")
        from scipy.signal import lfilter
        rx_filt = lfilter(num, den, rx)
        rx_sym = rx_filt[nsamp - 1::nsamp]
        tx_sym = tx[0::nsamp]
        n = min(len(rx_sym), len(tx_sym))
        rx_sym, tx_sym = rx_sym[:n], tx_sym[:n]
        avgampl = float(np.mean(np.abs(tx)))
        avgpower = float(np.mean(np.abs(tx) ** 2))
        if avgpower <= 0:
            err(name, "txsig توان مثبت دارد")
        # receiver-filter noise gain relative to ideal integrator
        delta = np.zeros(max(64, 8 * nsamp + len(num) + len(den)))
        delta[0] = 1.0
        h = lfilter(num, den, delta)
        gain = math.sqrt(nsamp * float(np.sum(np.abs(h) ** 2)))
        pts, _labels = constellation(name, modtype, m)
        # transmitted symbol = nearest constellation point,
        # scaled to the transmitted signal's own amplitude
        scale = math.sqrt(avgpower
                          / float(np.mean(np.abs(pts) ** 2)))
        pts = pts * scale
        tx_idx = np.argmin(
            np.abs(tx_sym[:, None] - pts[None, :]), axis=1)

        def interval_prob(center, lo, hi, sigma):
            from scipy.special import erf
            def cdf(v):
                if np.isinf(v):
                    return 1.0 if v > 0 else 0.0
                return 0.5 * (1.0 + erf(
                    (v - center) / (sigma * math.sqrt(2.0))))
            return cdf(hi) - cdf(lo)

        def correct_prob(r, ti, sigma):
            if modtype in ("pam", "qam"):
                # rectangular decision cell: product of the
                # per-dimension Gaussian interval probabilities
                prob = 1.0
                dims = [(r.real, pts.real)] if modtype == "pam" \
                    else [(r.real, pts.real), (r.imag, pts.imag)]
                target = pts[ti]
                targets = [target.real] if modtype == "pam" \
                    else [target.real, target.imag]
                for (center, levels), tv in zip(dims, targets):
                    uniq = np.unique(levels)
                    pos = int(np.argmin(np.abs(uniq - tv)))
                    lo = -np.inf if pos == 0 else \
                        0.5 * (uniq[pos - 1] + uniq[pos])
                    hi = np.inf if pos == len(uniq) - 1 else \
                        0.5 * (uniq[pos] + uniq[pos + 1])
                    prob *= interval_prob(center, lo, hi, sigma)
                return prob
            # PSK wedge: half-planes through the origin at
            # angles angle(pts[ti]) +/- pi/M; isotropic noise
            # angle is uniform, radius Rayleigh(sigma)
            center_angle = math.atan2(pts[ti].imag, pts[ti].real)
            normals = []
            for sign in (-1.0, 1.0):
                edge = center_angle + sign * math.pi / m
                # inward normal of the edge line
                normals.append(np.array(
                    [sign * math.sin(edge),
                     -sign * math.cos(edge)]))
            thetas = np.linspace(0.0, 2.0 * math.pi, 1441)[:-1]
            dirs = np.vstack([np.cos(thetas), np.sin(thetas)])
            r_vec = np.array([r.real, r.imag])
            rho_lo = np.zeros(len(thetas))
            rho_hi = np.full(len(thetas), np.inf)
            feasible = np.ones(len(thetas), dtype=bool)
            for normal in normals:
                alpha = float(normal @ r_vec)
                beta = normal @ dirs
                # alpha + rho*beta >= 0, rho >= 0
                pos = beta > 1e-15
                neg = beta < -1e-15
                rho_lo[pos] = np.maximum(
                    rho_lo[pos], -alpha / beta[pos])
                rho_hi[neg] = np.minimum(
                    rho_hi[neg], -alpha / beta[neg])
                feasible &= ~((np.abs(beta) <= 1e-15)
                              & (alpha < 0))
            rho_lo = np.maximum(rho_lo, 0.0)
            ok = feasible & (rho_hi > rho_lo)
            with np.errstate(all="ignore"):
                seg = np.exp(-rho_lo ** 2 / (2.0 * sigma ** 2)) \
                    - np.where(np.isinf(rho_hi), 0.0,
                               np.exp(-rho_hi ** 2
                                      / (2.0 * sigma ** 2)))
            return float(np.mean(np.where(ok, seg, 0.0)))

        bers = []
        for eb in ebno.ravel(order="F"):
            sigma = gain * math.sqrt(
                avgpower / (2.0 * k * 10.0 ** (eb / 10.0)))
            ser = sum(1.0 - correct_prob(r, ti, sigma)
                      for r, ti in zip(rx_sym, tx_idx))
            bers.append(ser / n / k)
        ber = np.array(bers).reshape(ebno.shape, order="F")
        return multi_out(it, [ber, np.array([[avgampl]]),
                              np.array([[avgpower]])])

    # ---------- bsc / random sources ----------
    def b_bsc(it, a):
        name = "bsc"
        if len(a) < 2:
            err(name, "[ndata,err] = bsc(data,probability,seed)")
        data = bits_mat(name, a[0], "data")
        prob = scalar(name, a[1], "probability")
        if not 0.0 <= prob <= 1.0:
            err(name, "probability در [0,1] است")
        seed = seed_arg(name, a[2]) if len(a) > 2 else None
        rng = rng_of(it, seed)
        flip = (rng.random(data.shape) < prob).astype(int)
        return multi_out(it, [(data ^ flip).astype(float),
                              flip.astype(float)])

    def size_args(name, a, what="m"):
        m = int_scalar(name, a[0], what, lo=0)
        n = m
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None:
            arr = mat(name, rest[0], "n")
            if arr.size == 1:
                n = int_scalar(name, rest.pop(0), "n", lo=0)
        return m, n, rest

    def b_randint(it, a):
        name = "randint"
        if not a:
            err(name, "out = randint(m,n,irange,seed)")
        m, n, rest = size_args(name, a)
        lo, hi = 0, 1
        if rest:
            irange = mat(name, rest.pop(0), "irange").ravel()
            if len(irange) == 1:
                if irange[0] != int(irange[0]) or irange[0] < 1:
                    err(name, "irange اسکالر صحیح مثبت است")
                lo, hi = 0, int(irange[0]) - 1
            elif len(irange) == 2:
                if np.any(irange != np.round(irange)) \
                        or irange[0] > irange[1]:
                    err(name, "irange بردار [min max] صحیح است")
                lo, hi = int(irange[0]), int(irange[1])
            else:
                err(name, "irange اسکالر یا [min max] است")
        seed = seed_arg(name, rest[0]) if rest else None
        rng = rng_of(it, seed)
        return rng.integers(lo, hi + 1, size=(m, n)).astype(float)

    def b_randerr(it, a):
        name = "randerr"
        if not a:
            err(name, "out = randerr(m,n,errors,seed)")
        m, n, rest = size_args(name, a)
        counts = np.array([1])
        probs = np.array([1.0])
        if rest and not is_empty(rest[0]):
            errors = mat(name, rest.pop(0), "errors")
            if errors.shape[0] == 2 and errors.shape[1] > 1:
                counts, probs = errors[0], errors[1]
            elif errors.shape[0] == 1 or errors.shape[1] == 1:
                counts = errors.ravel()
                probs = np.full(len(counts), 1.0 / len(counts))
            else:
                err(name, "errors بردار شمارش یا ماتریس ۲سطری است")
            if np.any(counts != np.round(counts)) \
                    or np.any(counts < 0) or np.any(counts > n):
                err(name, "شمارش خطاها صحیح در [0,n] است")
            if np.any(probs < 0) or probs.sum() <= 0:
                err(name, "احتمال‌ها نامنفی با جمع مثبت")
            probs = probs / probs.sum()
            counts = counts.astype(int)
        elif rest:
            rest.pop(0)
        seed = seed_arg(name, rest[0]) if rest else None
        rng = rng_of(it, seed)
        out = np.zeros((m, n))
        for i in range(m):
            c = int(rng.choice(counts, p=probs))
            if c:
                out[i, rng.choice(n, size=c, replace=False)] = 1.0
        return out

    def b_randsrc(it, a):
        name = "randsrc"
        if not a:
            err(name, "out = randsrc(m,n,alphabet,seed)")
        m, n, rest = size_args(name, a)
        values = np.array([-1.0, 1.0])
        probs = np.array([0.5, 0.5])
        if rest and not is_empty(rest[0]):
            alphabet = mat(name, rest.pop(0), "alphabet",
                           complex_ok=True)
            if alphabet.shape[0] == 2 and alphabet.shape[1] > 1:
                values = alphabet[0]
                probs = np.real(alphabet[1])
            elif alphabet.shape[0] == 1 or alphabet.shape[1] == 1:
                values = alphabet.ravel()
                probs = np.full(len(values), 1.0 / len(values))
            else:
                err(name, "alphabet بردار یا ماتریس ۲سطری است")
            if np.any(probs < 0) or probs.sum() <= 0:
                err(name, "احتمال‌ها نامنفی با جمع مثبت")
            probs = probs / probs.sum()
        elif rest:
            rest.pop(0)
        seed = seed_arg(name, rest[0]) if rest else None
        rng = rng_of(it, seed)
        idx = rng.choice(len(values), size=(m, n), p=probs)
        return values[idx]

    # ---------- frequencyOffset ----------
    def b_frequency_offset(it, a):
        name = "frequencyOffset"
        if len(a) != 3:
            err(name, "Y = frequencyOffset(X,samplerate,offset)")
        x = mat(name, a[0], "X", complex_ok=True)
        fs = scalar(name, a[1], "samplerate")
        if fs <= 0:
            err(name, "samplerate مثبت است")
        offset = mat(name, a[2], "offset").ravel()
        if len(offset) == 1:
            offset = np.full(x.shape[1], offset[0])
        if len(offset) != x.shape[1]:
            err(name, "offset اسکالر یا هم‌طول ستون‌های X است")
        t = np.arange(x.shape[0]) / fs
        return x * np.exp(2j * math.pi
                          * np.outer(t, offset))

    # ---------- CRC ----------
    def parse_poly(name, v):
        """Return coefficient list, descending powers."""
        t = text_of(v)
        if t is not None:
            s = t.strip()
            if s.lower().startswith("0x"):
                try:
                    value = int(s, 16)
                except ValueError:
                    err(name, "Polynomial هگز معتبر نیست")
                if value < 2 or value % 2 == 0:
                    err(name, "درجهٔ Polynomial دست‌کم ۱ و جملهٔ ثابت یک است")
                return [int(c) for c in bin(value)[2:]]
            terms = [x.strip() for x in s.replace("-", "+")
                     .split("+") if x.strip()]
            exps = []
            for term in terms:
                mobj = re.fullmatch(
                    r"(?:[zx](?:\^(\d+))?|1)", term, re.I)
                if not mobj:
                    err(name, f"جملهٔ Polynomial ناشناخته {term}")
                if term == "1":
                    exps.append(0)
                elif mobj.group(1) is not None:
                    exps.append(int(mobj.group(1)))
                else:
                    exps.append(1)
            if not exps or max(exps) < 1:
                err(name, "درجهٔ Polynomial دست‌کم ۱ است")
            coeffs = [0] * (max(exps) + 1)
            for e in exps:
                coeffs[max(exps) - e] ^= 1
            if coeffs[0] != 1 or coeffs[-1] != 1:
                err(name, "ضریب پیشرو و جملهٔ ثابت Polynomial یک است")
            return coeffs
        arr = mat(name, v, "Polynomial").ravel()
        if len(arr) < 2 or np.any(arr != np.round(arr)):
            err(name, "Polynomial بردار صحیح است")
        if np.all((arr == 0) | (arr == 1)):
            if arr[0] != 1 or arr[-1] != 1:
                err(name, "ضریب پیشرو و جملهٔ ثابت Polynomial یک است")
            return [int(x) for x in arr]
        # exponent vector, descending
        if np.any(np.diff(arr) >= 0) or arr[-1] != 0:
            err(name, "بردار توان‌های Polynomial نزولی است")
        degree = int(arr[0])
        coeffs = [0] * (degree + 1)
        for e in arr:
            coeffs[degree - int(e)] = 1
        return coeffs

    def crc_bit_vector(name, v, degree, what):
        arr = mat(name, v, what).ravel()
        if len(arr) == 1:
            if arr[0] not in (0.0, 1.0):
                err(name, f"{what} دودویی است")
            return [int(arr[0])] * degree
        if len(arr) != degree or np.any((arr != 0) & (arr != 1)):
            err(name, f"{what} اسکالر دودویی یا بردار هم‌طول درجه")
        return [int(x) for x in arr]

    def b_crc_config(it, a):
        name = "crcConfig"
        args = list(a)
        opts = {}
        if args and (text_of(args[0]) is None
                     or text_of(args[0]).strip().lower() not in (
                         "polynomial", "initialconditions",
                         "directmethod", "reflectinputbytes",
                         "reflectchecksums", "finalxor",
                         "checksumsperframe")):
            # positional polynomial (extension of the
            # documented name-value form)
            if len(args) % 2 == 1:
                opts["Polynomial"] = args.pop(0)
        if args:
            opts.update(nv_pairs(
                name, args,
                ["Polynomial", "InitialConditions",
                 "DirectMethod", "ReflectInputBytes",
                 "ReflectChecksums", "FinalXOR",
                 "ChecksumsPerFrame"]))
        poly_value = opts.get("Polynomial",
                              "z^16 + z^12 + z^5 + 1")
        coeffs = parse_poly(name, poly_value)
        degree = len(coeffs) - 1
        init = opts.get("InitialConditions", 0)
        crc_bit_vector(name, init, degree, "InitialConditions")
        final = opts.get("FinalXOR", 0)
        crc_bit_vector(name, final, degree, "FinalXOR")
        checksums = 1
        if "ChecksumsPerFrame" in opts:
            checksums = int_scalar(
                name, opts["ChecksumsPerFrame"],
                "ChecksumsPerFrame", lo=1)
        return struct({
            "Type": "crcConfig",
            "Polynomial": poly_value
            if text_of(poly_value) is not None
            else mat(name, poly_value, "Polynomial"),
            "InitialConditions": np.array(
                [[float(np.asarray(as_array(init)).ravel()[0])]])
            if np.asarray(as_array(init)).size == 1
            else mat(name, init, "InitialConditions"),
            "DirectMethod": np.array([[
                1.0 if truthy(name, opts.get("DirectMethod", 0),
                              "DirectMethod") else 0.0]]),
            "ReflectInputBytes": np.array([[
                1.0 if truthy(name,
                              opts.get("ReflectInputBytes", 0),
                              "ReflectInputBytes") else 0.0]]),
            "ReflectChecksums": np.array([[
                1.0 if truthy(name,
                              opts.get("ReflectChecksums", 0),
                              "ReflectChecksums") else 0.0]]),
            "FinalXOR": np.array(
                [[float(np.asarray(as_array(final)).ravel()[0])]])
            if np.asarray(as_array(final)).size == 1
            else mat(name, final, "FinalXOR"),
            "ChecksumsPerFrame": np.array([[float(checksums)]])})

    def crc_params(name, cfg):
        d = fields(name, cfg, "crcConfig")
        coeffs = parse_poly(name, d["Polynomial"])
        degree = len(coeffs) - 1
        return {
            "coeffs": coeffs,
            "degree": degree,
            "init": crc_bit_vector(name, d["InitialConditions"],
                                   degree, "InitialConditions"),
            "direct": bool(np.asarray(
                d["DirectMethod"], float).ravel()[0]),
            "reflect_in": bool(np.asarray(
                d["ReflectInputBytes"], float).ravel()[0]),
            "reflect_out": bool(np.asarray(
                d["ReflectChecksums"], float).ravel()[0]),
            "final": crc_bit_vector(name, d["FinalXOR"],
                                    degree, "FinalXOR"),
            "checksums": int(np.asarray(
                d["ChecksumsPerFrame"], float).ravel()[0]),
        }

    def crc_checksum(name, bits, par):
        coeffs, degree = par["coeffs"], par["degree"]
        work = list(bits)
        if par["reflect_in"]:
            if len(work) % 8:
                err(name, "ReflectInputBytes طول مضرب ۸ می‌خواهد")
            work = [b for i in range(0, len(work), 8)
                    for b in work[i:i + 8][::-1]]
        if par["direct"]:
            reg = list(par["init"])
            for b in work:
                feedback = reg[0] ^ b
                reg = reg[1:] + [0]
                if feedback:
                    reg = [x ^ y for x, y in zip(reg, coeffs[1:])]
        else:
            # subframe prefixed with initial states, augmented
            # with degree zeros, divided by the polynomial
            reg = [0] * degree
            for b in par["init"] + work + [0] * degree:
                feedback = reg[0]
                reg = reg[1:] + [b]
                if feedback:
                    reg = [x ^ y for x, y in zip(reg, coeffs[1:])]
        if par["reflect_out"]:
            reg = reg[::-1]
        return [x ^ y for x, y in zip(reg, par["final"])]

    def b_crc_generate(it, a):
        name = "crcGenerate"
        if len(a) != 2:
            err(name, "codeword = crcGenerate(msg,crcCfg)")
        msg = bits_mat(name, a[0], "msg")
        par = crc_params(name, a[1])
        c = par["checksums"]
        if msg.shape[0] % c:
            err(name, "طول قاب بر ChecksumsPerFrame بخش‌پذیر است")
        sub = msg.shape[0] // c
        out_cols = []
        for col in range(msg.shape[1]):
            pieces = []
            for j in range(c):
                frame = [int(x) for x in
                         msg[j * sub:(j + 1) * sub, col]]
                pieces += frame + crc_checksum(name, frame, par)
            out_cols.append(pieces)
        return np.array(out_cols, dtype=float).T

    def b_crc_detect(it, a):
        name = "crcDetect"
        if len(a) != 2:
            err(name, "[msg,err] = crcDetect(codeword,crcCfg)")
        code = bits_mat(name, a[0], "codeword")
        par = crc_params(name, a[1])
        c, degree = par["checksums"], par["degree"]
        if code.shape[0] % c:
            err(name, "طول قاب بر ChecksumsPerFrame بخش‌پذیر است")
        sub = code.shape[0] // c
        if sub <= degree:
            err(name, "زیرقاب از درجهٔ CRC بزرگ‌تر است")
        msg_cols, err_cols = [], []
        for col in range(code.shape[1]):
            pieces, errors = [], []
            for j in range(c):
                frame = [int(x) for x in
                         code[j * sub:(j + 1) * sub, col]]
                body, given = frame[:-degree], frame[-degree:]
                errors.append(
                    0.0 if crc_checksum(name, body, par) == given
                    else 1.0)
                pieces += body
            msg_cols.append(pieces)
            err_cols.append(errors)
        return multi_out(it, [np.array(msg_cols, float).T,
                              np.array(err_cols, float).T])

    # ---------- Galois fields ----------
    DEFAULT_PRIM = {1: 3, 2: 7, 3: 11, 4: 19, 5: 37, 6: 67,
                    7: 137, 8: 285, 9: 529, 10: 1033, 11: 2053,
                    12: 4179, 13: 8219, 14: 17475, 15: 32771,
                    16: 69643}

    def is_prime(p):
        if p < 2:
            return False
        return all(p % d for d in range(2, int(p ** 0.5) + 1))

    def poly_mod(coeffs, p):
        return [int(c) % p for c in coeffs]

    def poly_trim(coeffs):
        coeffs = list(coeffs)
        while len(coeffs) > 1 and coeffs[-1] == 0:
            coeffs.pop()
        return coeffs

    def poly_mul_mod(a, b, modulus, p):
        """Polynomials ascending, reduced mod modulus over GF(p)."""
        if not any(a) or not any(b):
            return [0]
        prod = [0] * (len(a) + len(b) - 1)
        for i, ca in enumerate(a):
            for j, cb in enumerate(b):
                prod[i + j] = (prod[i + j] + ca * cb) % p
        degree = len(modulus) - 1
        inv_lead = pow(modulus[-1] % p, -1, p)
        while len(prod) - 1 >= degree and any(prod):
            k = len(prod) - 1 - degree
            factor = prod[-1] * inv_lead % p
            for i in range(degree + 1):
                prod[k + i] = (prod[k + i]
                               - factor * modulus[i]) % p
            prod = poly_trim(prod)
        return poly_trim(prod)

    def poly_pow_mod(base, exponent, modulus, p):
        result = [1]
        while exponent:
            if exponent & 1:
                result = poly_mul_mod(result, base, modulus, p)
            base = poly_mul_mod(base, base, modulus, p)
            exponent >>= 1
        return result

    def poly_divmod(a, b, p):
        a = poly_mod(a, p)
        b = poly_trim(poly_mod(b, p))
        if not any(b):
            raise ZeroDivisionError
        quotient = [0] * max(1, len(a) - len(b) + 1)
        inv_lead = pow(b[-1], -1, p)
        rem = list(a)
        while len(rem) >= len(b) and any(rem):
            k = len(rem) - 1 - (len(b) - 1)
            factor = rem[-1] * inv_lead % p
            quotient[k] = factor
            for i in range(len(b)):
                rem[k + i] = (rem[k + i] - factor * b[i]) % p
            rem = poly_trim(rem)
        return poly_trim(quotient), poly_trim(rem)

    def poly_irreducible(coeffs, p):
        coeffs = poly_trim(poly_mod(coeffs, p))
        degree = len(coeffs) - 1
        if degree < 1 or coeffs[-1] == 0:
            return False
        if degree == 1:
            return True
        # Rabin: x^(p^(d)) = x mod f for d = degree, and
        # gcd(f, x^(p^(degree/q)) - x) = 1 for prime q | degree
        x = [0, 1]

        def x_pow_p_pow(e):
            result = x
            for _ in range(e):
                result = poly_pow_mod(result, p, coeffs, p)
            return result

        if x_pow_p_pow(degree) != x:
            return False
        remaining, factors = degree, set()
        d = 2
        while d * d <= remaining:
            if remaining % d == 0:
                factors.add(d)
                while remaining % d == 0:
                    remaining //= d
            d += 1
        if remaining > 1:
            factors.add(remaining)
        for q in factors:
            h = x_pow_p_pow(degree // q)
            h = poly_mod([h[0] if h else 0,
                          (h[1] - 1) if len(h) > 1 else -1]
                         + h[2:], p)
            # gcd(coeffs, h) by the Euclidean algorithm
            g, r = coeffs, poly_trim(h)
            while any(r):
                g, r = r, poly_divmod(g, r, p)[1]
            if len(poly_trim(g)) > 1:
                return False
        return True

    def primitivity(coeffs, p):
        """1 primitive, 0 irreducible not primitive, -1 else."""
        coeffs = poly_trim(poly_mod(coeffs, p))
        degree = len(coeffs) - 1
        if degree < 1 or coeffs[0] == 0 \
                or not poly_irreducible(coeffs, p):
            return -1
        order_target = p ** degree - 1
        if order_target == 1:
            return 1
        # order of x modulo coeffs
        remaining, factors = order_target, {}
        d = 2
        while d * d <= remaining:
            while remaining % d == 0:
                factors[d] = factors.get(d, 0) + 1
                remaining //= d
            d += 1
        if remaining > 1:
            factors[remaining] = factors.get(remaining, 0) + 1
        for q in factors:
            if poly_pow_mod([0, 1], order_target // q,
                            coeffs, p) == [1]:
                return 0
        return 1

    def parse_prim_poly(name, v, m):
        t = text_of(v)
        if t is not None:
            coeffs = parse_poly(name, t)
            value = 0
            for c in coeffs:
                value = (value << 1) | c
            return value
        arr = mat(name, v, "prim_poly").ravel()
        if len(arr) == 1:
            return int_scalar(name, v, "prim_poly", lo=2)
        # binary row vector, ascending powers
        if np.any((arr != 0) & (arr != 1)):
            err(name, "prim_poly بردار دودویی صعودی است")
        value = sum(int(c) << i for i, c in enumerate(arr))
        return value

    def b_gf(it, a):
        name = "gf"
        if not a:
            err(name, "x_gf = gf(x,m,prim_poly)")
        x = mat(name, a[0], "x")
        m = int_scalar(name, a[1], "m", lo=1, hi=16) \
            if len(a) > 1 else 1
        if np.any(x != np.round(x)) or np.any(x < 0) \
                or np.any(x >= 2 ** m):
            err(name, f"عنصرهای x صحیح در [0,{2 ** m - 1}]")
        prim = DEFAULT_PRIM[m]
        if len(a) > 2 and not is_empty(a[2]):
            prim = parse_prim_poly(name, a[2], m)
        coeffs = [int(c) for c in bin(prim)[2:]][::-1]
        if len(coeffs) - 1 != m or primitivity(coeffs, 2) != 1:
            err(name, "prim_poly چندجمله‌ای بدوی درجهٔ m است")
        return struct({"Type": "gf", "x": x,
                       "m": np.array([[float(m)]]),
                       "prim_poly": np.array([[float(prim)]])})

    def gf_coeffs(name, v, what="a"):
        arr = mat(name, v, what)
        if arr.shape[0] != 1:
            err(name, f"{what} بردار سطری ضرایب صعودی است")
        return arr.ravel()

    def prime_arg(name, a, index, default=2):
        if len(a) <= index or is_empty(a[index]):
            return default
        p = int_scalar(name, a[index], "p", lo=2)
        if not is_prime(p):
            err(name, "p اول است")
        return p

    def b_gfprimck(it, a):
        name = "gfprimck"
        if not a:
            err(name, "ck = gfprimck(a,p)")
        coeffs = gf_coeffs(name, a[0])
        p = prime_arg(name, a, 1)
        if np.any(coeffs != np.round(coeffs)):
            err(name, "ضرایب صحیح هستند")
        return np.array([[float(primitivity(
            [int(c) for c in coeffs], p))]])

    def b_isprimitive(it, a):
        name = "isprimitive"
        if not a:
            err(name, "tf = isprimitive(a)")
        t = text_of(a[0])
        if t is not None:
            coeffs = parse_poly(name, t)[::-1]
        else:
            arr = mat(name, a[0], "a").ravel()
            if len(arr) == 1:
                value = int_scalar(name, a[0], "a", lo=2)
                coeffs = [int(c) for c in bin(value)[2:]][::-1]
            else:
                coeffs = [int(c) for c in arr]
                if np.any((arr != 0) & (arr != 1)):
                    err(name, "a بردار دودویی صعودی یا عدد صحیح")
        return np.array([[1.0 if primitivity(coeffs, 2) == 1
                          else 0.0]])

    def b_gfprimfd(it, a):
        name = "gfprimfd"
        if not a:
            err(name, "pol = gfprimfd(m,opt,p)")
        m = int_scalar(name, a[0], "m", lo=1, hi=16)
        opt = "min"
        p = 2
        rest = list(a[1:])
        if rest:
            t = text_of(rest[0])
            if t is not None:
                opt = t.strip().lower()
                rest.pop(0)
                if opt not in ("min", "max", "all"):
                    err(name, "opt یکی از 'min' و 'max' و 'all' "
                              "یا عدد صحیح است")
            else:
                arr = mat(name, rest[0], "opt")
                if arr.size == 1 and len(rest) > 1:
                    opt = int_scalar(name, rest.pop(0), "opt",
                                     lo=1)
                elif arr.size == 1:
                    # single numeric: opt if > 2 or not prime
                    value = int(arr.ravel()[0])
                    if value in (2, 3, 5, 7) and is_prime(value):
                        p = value
                        rest.pop(0)
                    else:
                        opt = int_scalar(name, rest.pop(0),
                                         "opt", lo=1)
        if rest:
            p = prime_arg(name, rest, 0)
        if m == 1:
            return np.array([[1.0]])
        found = []
        for value in range(p ** m, p ** (m + 1)):
            coeffs, v = [], value
            for _ in range(m + 1):
                coeffs.append(v % p)
                v //= p
            if coeffs[-1] != 1 or coeffs[0] == 0:
                continue
            if primitivity(coeffs, p) == 1:
                found.append(coeffs)
        if not found:
            err(name, "چندجمله‌ای بدوی یافت نشد")
        if opt == "all":
            return np.array(found, dtype=float)
        if isinstance(opt, int):
            chosen = [c for c in found
                      if sum(1 for x in c if x) == opt]
            if not chosen:
                return np.zeros((0, 0))
            return np.array(chosen, dtype=float)
        counts = [sum(1 for x in c if x) for c in found]
        target = min(counts) if opt == "min" else max(counts)
        first = found[counts.index(target)]
        return np.array([first], dtype=float)

    def gf_eliminate(matrix, p, rhs=None):
        """Gaussian elimination over GF(p); returns rank,
        particular solution (or None), pivot columns."""
        a = np.mod(np.asarray(matrix, dtype=int), p).copy()
        rows, cols = a.shape
        b = None if rhs is None else np.mod(
            np.asarray(rhs, dtype=int).ravel(), p).copy()
        pivots = []
        r = 0
        for c in range(cols):
            pivot = None
            for i in range(r, rows):
                if a[i, c] % p:
                    pivot = i
                    break
            if pivot is None:
                continue
            a[[r, pivot]] = a[[pivot, r]]
            if b is not None:
                b[[r, pivot]] = b[[pivot, r]]
            inv = pow(int(a[r, c]), -1, p)
            a[r] = (a[r] * inv) % p
            if b is not None:
                b[r] = (b[r] * inv) % p
            for i in range(rows):
                if i != r and a[i, c]:
                    factor = int(a[i, c])
                    a[i] = (a[i] - factor * a[r]) % p
                    if b is not None:
                        b[i] = (b[i] - factor * b[r]) % p
            pivots.append(c)
            r += 1
            if r == rows:
                break
        solution = None
        if b is not None:
            if np.any((np.all(a == 0, axis=1)) & (b != 0)):
                solution = None
            else:
                solution = np.zeros(cols, dtype=int)
                for i, c in enumerate(pivots):
                    solution[c] = b[i]
        return len(pivots), solution, pivots

    def field_matrix(name, v):
        field = mat(name, v, "field")
        if field.shape[0] < 2:
            err(name, "field ماتریس mتایی‌های GF(p^m) است")
        return field

    def b_gfrank(it, a):
        name = "gfrank"
        if not a:
            err(name, "r = gfrank(a,p)")
        matrix = mat(name, a[0], "a")
        if len(a) > 1 and not is_empty(a[1]) \
                and mat(name, a[1], "p/field").size > 1:
            err(name, "صورت field نمای نمایی این‌جا نیست")
        p = prime_arg(name, a, 1)
        if np.any(matrix != np.round(matrix)):
            err(name, "عنصرهای a صحیح هستند")
        rank, _s, _p = gf_eliminate(matrix.astype(int), p)
        return np.array([[float(rank)]])

    def b_gflineq(it, a):
        name = "gflineq"
        if len(a) < 2:
            err(name, "[x,tf] = gflineq(a,b,p)")
        matrix = mat(name, a[0], "a")
        rhs = mat(name, a[1], "b").ravel()
        if len(rhs) != matrix.shape[0]:
            err(name, "طول b شمار سطرهای a است")
        if len(a) > 2 and not is_empty(a[2]) \
                and mat(name, a[2], "p/field").size > 1:
            err(name, "صورت field نمای نمایی این‌جا نیست")
        p = prime_arg(name, a, 2)
        if np.any(matrix != np.round(matrix)) \
                or np.any(rhs != np.round(rhs)):
            err(name, "عنصرها صحیح هستند")
        _rank, solution, _piv = gf_eliminate(
            matrix.astype(int), p, rhs.astype(int))
        if solution is None:
            return multi_out(it, [np.zeros((0, 0)),
                                  np.array([[0.0]])])
        return multi_out(it, [solution.reshape(-1, 1).astype(float),
                              np.array([[1.0]])])

    def b_gfroots(it, a):
        name = "gfroots"
        if not a:
            err(name, "rt = gfroots(a,p)")
        coeffs = gf_coeffs(name, a[0])
        if len(a) > 1 and not is_empty(a[1]) \
                and mat(name, a[1], "p/field").size > 1:
            err(name, "صورت field نمای نمایی این‌جا نیست")
        p = prime_arg(name, a, 1)
        if np.any(coeffs != np.round(coeffs)):
            err(name, "ضرایب صحیح هستند")
        roots = []
        for x in range(p):
            value = 0
            for c in coeffs[::-1]:
                value = (value * x + int(c)) % p
            if value == 0:
                roots.append(float(x))
        return np.array(roots, dtype=float).reshape(-1, 1)

    def b_gfrepcov(it, a):
        name = "gfrepcov"
        if not a:
            err(name, "b = gfrepcov(a)")
        arr = mat(name, a[0], "a", finite=False).ravel()
        flag = text_of(a[1]).strip().lower() if len(a) > 1 \
            and text_of(a[1]) is not None else None
        if flag in ("exp", "exponent"):
            # binary coefficients -> exponents of nonzero terms
            if np.any((arr != 0) & (arr != 1)):
                err(name, "a بردار دودویی است")
            return np.nonzero(arr)[0].reshape(1, -1).astype(float)
        if flag not in (None, "bin", "binary"):
            err(name, "flag یکی از 'bin' و 'exp' است")
        # exponent format -> binary coefficients (ascending)
        exps = [int(e) for e in arr
                if np.isfinite(e)]
        if any(e < 0 for e in exps) \
                or np.any(arr[np.isfinite(arr)]
                          != np.round(arr[np.isfinite(arr)])):
            err(name, "توان‌ها صحیح نامنفی یا -Inf هستند")
        if not exps:
            return np.array([[0.0]])
        out = np.zeros(max(exps) + 1)
        out[exps] = 1.0
        return out.reshape(1, -1)

    def gf2_mul(x, y, prim, m):
        result = 0
        while y:
            if y & 1:
                result ^= x
            y >>= 1
            x <<= 1
            if x & (1 << m):
                x ^= prim
        return result

    def gf2_pow(x, exponent, prim, m):
        result = 1
        while exponent:
            if exponent & 1:
                result = gf2_mul(result, x, prim, m)
            x = gf2_mul(x, x, prim, m)
            exponent >>= 1
        return result

    def b_genpoly2b(it, a):
        name = "genpoly2b"
        if not a:
            err(name, "[b,ecode] = genpoly2b(genpoly,m,prim_poly)")
        if type_of(a[0]) == "gf":
            d = a[0].data[0][0]
            coeffs = np.asarray(d["x"], float).ravel()
            m = int(np.asarray(d["m"], float).ravel()[0])
            prim = int(np.asarray(d["prim_poly"],
                                  float).ravel()[0])
        else:
            coeffs = mat(name, a[0], "genpoly").ravel()
            m = int_scalar(name, a[1], "m", lo=1, hi=16) \
                if len(a) > 1 else 3
            prim = parse_prim_poly(name, a[2], m) \
                if len(a) > 2 and not is_empty(a[2]) \
                else DEFAULT_PRIM[m]
        if len(a) > 1 and type_of(a[0]) == "gf":
            m = int_scalar(name, a[1], "m", lo=1, hi=16)
        if len(a) > 2 and type_of(a[0]) == "gf" \
                and not is_empty(a[2]):
            prim = parse_prim_poly(name, a[2], m)
        if np.any(coeffs != np.round(coeffs)) \
                or np.any(coeffs < 0) or np.any(coeffs >= 2 ** m):
            err(name, "ضرایب genpoly عنصرهای GF(2^m) هستند")
        # roots alpha^e of the polynomial (descending coeffs)
        alpha = 2 if m > 1 else 1
        roots = []
        for e in range(2 ** m - 1):
            x = gf2_pow(alpha, e, prim, m)
            value = 0
            for c in coeffs:
                value = gf2_mul(value, x, prim, m) ^ int(c)
            if value == 0:
                roots.append(e)
        degree = len(coeffs) - 1
        # b = start of a consecutive run of root exponents
        b_value, ecode = 0, 1
        if roots and len(roots) == degree:
            root_set = set(roots)
            for start in roots:
                if all((start + j) % (2 ** m - 1) in root_set
                       for j in range(degree)):
                    b_value, ecode = start, 0
                    break
            if ecode:
                b_value = roots[0]
        elif roots:
            b_value = roots[0]
        return multi_out(it, [np.array([[float(b_value)]]),
                              np.array([[float(ecode)]])])

    # ---------- LDPC ----------
    def b_ldpc_encoder_config(it, a):
        name = "ldpcEncoderConfig"
        if not a:
            err(name, "ماتریس پیش‌فرض WLAN این‌جا نیست؛ "
                      "ldpcEncoderConfig(H) بده")
        if type_of(a[0]) == "ldpcEncoderConfig":
            return a[0]
        h = bits_mat(name, a[0], "ParityCheckMatrix")
        rows, cols = h.shape
        if cols <= rows:
            err(name, "H ابعاد (N-K)xN با N>K دارد")
        return struct({
            "Type": "ldpcEncoderConfig",
            "ParityCheckMatrix": h.astype(float),
            "BlockLength": np.array([[float(cols)]]),
            "NumInformationBits": np.array(
                [[float(cols - rows)]]),
            "NumParityCheckBits": np.array([[float(rows)]]),
            "CodeRate": np.array([[(cols - rows) / cols]])})

    def b_ldpc_encode(it, a):
        name = "ldpcEncode"
        if len(a) < 2:
            err(name, "Y = ldpcEncode(informationbits,encodercfg)")
        msg = bits_mat(name, a[0], "informationbits")
        d = fields(name, a[1], "ldpcEncoderConfig")
        h = np.asarray(d["ParityCheckMatrix"], float).astype(int)
        rows, cols = h.shape
        k = cols - rows
        if msg.shape[0] != k:
            err(name, f"پیام {k} بیت در هر ستون دارد")
        if len(a) > 2:
            opts = nv_pairs(name, a[2:], ["OutputFormat"])
            fmt = text_of(opts.get("OutputFormat")) or "double"
            if fmt.lower() not in ("double", "logical", "int8"):
                err(name, "OutputFormat ناشناخته")
        h1, h2 = h[:, :k], h[:, k:]
        rank, _s, _p = gf_eliminate(h2, 2)
        if rank != rows:
            err(name, "ستون‌های پایانی H در GF(2) وارون‌پذیر "
                      "نیستند")
        out = np.zeros((cols, msg.shape[1]))
        out[:k] = msg
        for col in range(msg.shape[1]):
            rhs = (h1 @ msg[:, col]) % 2
            _r, parity, _p = gf_eliminate(h2, 2, rhs)
            out[k:, col] = parity
        return out

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("oqpskmod", b_oqpskmod,
        "y = oqpskmod(x,ini_phase,symorder)\n"
        "مدولاسیون OQPSK میراثی: دو نمونه در نماد، مؤلفهٔ Q "
        "نیم‌نماد تأخیر دارد و ini_phase پیش‌فرض pi/4 است.\n"
        "مثال: y=oqpskmod([0 1 2 3]'); s=abs(y(2))", (-1, 1))
    reg("oqpskdemod", b_oqpskdemod,
        "z = oqpskdemod(y,ini_phase,symorder)\n"
        "دمدولاسیون OQPSK میراثی از دو نمونه در نماد؛ وارون "
        "oqpskmod است.\n"
        "مثال: z=oqpskdemod(oqpskmod([0 1 2 3]')); s=z(4)",
        (-1, 1))
    reg("bersync", b_bersync,
        "ber = bersync(EbNo,timerr,'timing')\n"
        "BER ‏BPSK با هم‌زمانی ناقص: خطای زمان‌بندی یا فاز "
        "حامل گاوسی.\n"
        "مثال: s=bersync(8,0,'timing')", (3, 1))
    reg("berfit", b_berfit,
        "[fitber,fitprops] = berfit(empEbNo,empber,fitEbNo,"
        "options,fittype)\n"
        "برازش منحنی به BER تجربی با کمینه‌سازی خطای "
        "لگاریتمی.\n"
        "مثال: f=berfit(0:3,[.2 .1 .05 .01]); s=f(1)", (-1, 2))
    reg("semianalytic", b_semianalytic,
        "[ber,avgampl,avgpower] = semianalytic(txsig,rxsig,"
        "modtype,M,Nsamp,num,den,EbNo)\n"
        "BER نیمه‌تحلیلی با اعمال تحلیلی نویز گاوسی بر هر "
        "نماد دریافتی.\n"
        "مثال: b=semianalytic([1;-1],[1;-1],'psk',2,1); s=b(9)",
        (-1, 3))
    reg("bsc", b_bsc,
        "[ndata,err] = bsc(data,probability,seed)\n"
        "کانال متقارن دودویی با احتمال خطای probability.\n"
        "مثال: [n,e]=bsc([0 1],0); s=n(2)", (-1, 2))
    reg("crcConfig", b_crc_config,
        "crcCfg = crcConfig('Polynomial','z^3 + 1',"
        "'ChecksumsPerFrame',2)\n"
        "پیکربندی CRC: چندجمله‌ای و شرایط آغازین و روش "
        "مستقیم و بازتاب و XOR پایانی.\n"
        "مثال: c=crcConfig(); s=c.ChecksumsPerFrame", (-1, 1))
    reg("crcGenerate", b_crc_generate,
        "codeword = crcGenerate(msg,crcCfg)\n"
        "تولید بیت‌های CRC و الحاق به هر زیرقاب پیام.\n"
        "مثال: c=crcConfig('Polynomial','x^3 + x^2 + 1');"
        " w=crcGenerate([1;1;0;0;1;1;0],c); s=w(8)", (2, 1))
    reg("crcDetect", b_crc_detect,
        "[msg,err] = crcDetect(codeword,crcCfg)\n"
        "آشکارسازی خطای CRC و حذف چک‌سام از هر زیرقاب.\n"
        "مثال: c=crcConfig('Polynomial','x^3 + x^2 + 1');"
        " [m,e]=crcDetect(crcGenerate([1;0;1],c),c); s=e", (2, 2))
    reg("gf", b_gf,
        "x_gf = gf(x,m,prim_poly)\n"
        "آرایهٔ میدان گالوا GF(2^m) با چندجمله‌ای بدوی.\n"
        "مثال: y=gf([3 2],4); s=y.prim_poly", (-1, 1))
    reg("gfprimck", b_gfprimck,
        "ck = gfprimck(a,p)\n"
        "بدوی بودن چندجمله‌ای GF(p): ‏1 بدوی، 0 تحویل‌ناپذیر "
        "نابدوی، ‎-1 تحویل‌پذیر.\n"
        "مثال: s=gfprimck([1 1 0 1])", (-1, 1))
    reg("gfprimfd", b_gfprimfd,
        "pol = gfprimfd(m,opt,p)\n"
        "یافتن چندجمله‌ای‌های بدوی GF(p^m) با opt چون 'min' "
        "و 'all'.\n"
        "مثال: s=gfprimfd(3,'min',2); s=s(2)", (-1, 1))
    reg("gfrank", b_gfrank,
        "r = gfrank(a,p)\n"
        "رتبهٔ ماتریس روی GF(p).\n"
        "مثال: s=gfrank([1 1;1 1])", (-1, 1))
    reg("gfroots", b_gfroots,
        "rt = gfroots(a,p)\n"
        "ریشه‌های چندجمله‌ای GF(p) با ضرایب صعودی.\n"
        "مثال: r=gfroots([0 1 1],2); s=r(2)", (-1, 1))
    reg("gflineq", b_gflineq,
        "[x,tf] = gflineq(a,b,p)\n"
        "جواب خاص ax=b روی GF(p)؛ بی‌جواب یعنی x تهی.\n"
        "مثال: [x,t]=gflineq([2 0 1;1 1 0;1 1 2],[1;0;0],3);"
        " s=x(1)", (-1, 2))
    reg("gfrepcov", b_gfrepcov,
        "b = gfrepcov(a)\n"
        "تبدیل نمایش نمایی چندجمله‌ای دودویی به ضرایب.\n"
        "مثال: b=gfrepcov(3); s=b(4)", (-1, 1))
    reg("isprimitive", b_isprimitive,
        "tf = isprimitive(a)\n"
        "بدوی بودن چندجمله‌ای دودویی GF(2^m).\n"
        "مثال: s=isprimitive(11)", (1, 1))
    reg("genpoly2b", b_genpoly2b,
        "[b,ecode] = genpoly2b(genpoly,m,prim_poly)\n"
        "توان آغازین b ریشه‌های پیاپی چندجمله‌ای مولد RS و "
        "نشانهٔ اعتبار ecode.\n"
        "مثال: [b,e]=genpoly2b(gf([1 1 6],3),3,11); s=b",
        (-1, 2))
    reg("randint", b_randint,
        "out = randint(m,n,irange,seed)\n"
        "ماتریس صحیح تصادفی میراثی در بازهٔ irange.\n"
        "مثال: s=size(randint(2,3,[0 9],42),2)", (-1, 1))
    reg("randerr", b_randerr,
        "out = randerr(m,n,errors,seed)\n"
        "الگوی خطای بیتی تصادفی؛ هر سطر شمارش خطای مستقل.\n"
        "مثال: s=sum(randerr(1,5,[2],42))", (-1, 1))
    reg("randsrc", b_randsrc,
        "out = randsrc(m,n,alphabet,seed)\n"
        "ماتریس تصادفی از الفبای داده‌شده با احتمال‌های آن.\n"
        "مثال: s=size(randsrc(2,4,[1 3 5],42),2)", (-1, 1))
    reg("frequencyOffset", b_frequency_offset,
        "Y = frequencyOffset(X,samplerate,offset)\n"
        "اعمال آفست فرکانسی offset هرتز بر سیگنال X.\n"
        "مثال: y=frequencyOffset([1;1],4,1); s=imag(y(2))",
        (3, 1))
    reg("ldpcEncoderConfig", b_ldpc_encoder_config,
        "encodercfg = ldpcEncoderConfig(H)\n"
        "پیکربندی رمزگذار LDPC از ماتریس بررسی پریتی H.\n"
        "مثال: c=ldpcEncoderConfig([1 1 0 1 0;0 1 1 0 1]);"
        " s=c.NumInformationBits", (-1, 1))
    reg("ldpcEncode", b_ldpc_encode,
        "Y = ldpcEncode(informationbits,encodercfg)\n"
        "رمزگذاری LDPC: بیت‌های پیام و سپس بیت‌های پریتی.\n"
        "مثال: c=ldpcEncoderConfig([1 1 0 1 0;0 1 1 0 1]);"
        " y=ldpcEncode([1;0;1],c); s=y(4)", (-1, 1))
    return S
