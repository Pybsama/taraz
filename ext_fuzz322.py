"""Plan-2 step 322 (Lane 2): signal-processing family fuzz.

Witness: fuzz322_scratch.py, seeds 322322/2718/42, 79,521
elementwise cases against scipy.signal references adapted to
the documented MathWorks contract (filter/filtfilt, IIR design
butter/cheby1/cheby2/ellip incl. zpk and analog 's', freqz/
impz/grpdelay, xcorr scales, upfirdn, resample, decimate,
envelope analytic/rms, findpeaks options, pwelch/periodogram/
spectrogram, medfilt1, sgolayfilt, fir1/firls/firpm, the
window family, chirp/square/sawtooth, pulstran/gauspuls/
rectpuls/tripuls).  8,781 mismatches before this module; the
delta of 6,900 is the missing documented names built here:
fftfilt (overlap-add FFT FIR filtering), interp and its
design companion intfilt (FIR interpolation filter, length
2*l*r+1, DC gain r), filtic (DFII-transposed initial state
from past inputs/outputs), dst/idst (orthonormal DST-I),
parzenwin and taylorwin.  Remaining 1,881 are core defects
catalogued in fuzz322-fa.md, which an ext module cannot
override.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    cat = "سیگنال و FFT"

    def err(msg):
        raise EvalError(msg)

    def mat(name, v, allow_complex=True):
        if text_of(v) is not None:
            err(f"{name}: ورودی باید ماتریس عددی باشد، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if np.iscomplexobj(a) and not allow_complex:
            if np.any(a.imag != 0):
                err(f"{name}: ورودی باید حقیقی باشد")
            a = a.real
        return np.asarray(a, dtype=complex if allow_complex
                          else float)

    def scalar(name, v, what="عدد"):
        a = mat(name, v, allow_complex=False)
        if a.size != 1:
            err(f"{name}: {what} باید اسکالر باشد")
        return float(a.ravel()[0])

    def pos_int(name, v, what, minimum=1):
        s = scalar(name, v, what)
        if not np.isfinite(s) or s != int(s) or s < minimum:
            err(f"{name}: {what} باید عدد صحیح دست‌کم "
                f"{minimum} باشد")
        return int(s)

    def columns(name, v):
        """Return (2-D array with signals in columns, was_row)."""
        a = mat(name, v)
        if a.shape[0] == 1 and a.shape[1] > 1:
            return a.T.copy(), True
        return a, False

    def restore(a, was_row):
        return a.T.copy() if was_row else a

    def real_if(a):
        return a.real if np.all(np.asarray(a).imag == 0) else a

    # ---------------------------------------------------------- fftfilt
    def fftfilt(it, a):
        if len(a) not in (2, 3):
            err("fftfilt دو یا سه ورودی می‌خواهد: "
                "y = fftfilt(b, x) یا fftfilt(b, x, n)")
        b = mat("fftfilt", a[0]).ravel()
        if b.size == 0:
            err("fftfilt: b بردار ضرایب ناتهی است")
        if not np.all(np.isfinite(b)):
            err("fftfilt: ضرایب b باید متناهی باشند")
        x, was_row = columns("fftfilt", a[1])
        if len(a) == 3:
            n = pos_int("fftfilt", a[2], "طول بلوک n")
        else:
            # documented default: block length chosen for speed;
            # any block length gives the same overlap-add result
            n = max(1, 2 ** int(np.ceil(np.log2(max(2, len(b))))))
        if x.size == 0:
            return real_if(restore(x, was_row))
        nfft = 1
        while nfft < n + len(b) - 1:
            nfft *= 2
        bf = np.fft.fft(b, nfft)
        y = np.zeros_like(x)
        for j in range(x.shape[1]):
            col = x[:, j]
            out = np.zeros(len(col) + len(b) - 1, dtype=complex)
            for start in range(0, len(col), n):
                seg = col[start:start + n]
                conv = np.fft.ifft(np.fft.fft(seg, nfft) * bf)
                take = min(nfft, len(out) - start)
                out[start:start + take] += conv[:take]
            y[:, j] = out[:len(col)]
        return real_if(restore(y, was_row))

    # ---------------------------------------------------------- intfilt
    def _intfilt_h(r, l, alpha):
        from scipy import signal as sg
        if r == 1:
            h = np.zeros(2 * l + 1)
            h[l] = 1.0
            return h
        # least-squares lowpass: passband to alpha/r, stopband
        # from (2-alpha)/r (first image edge), DC gain r
        h = sg.firls(2 * l * r + 1,
                     [0, alpha / r, (2 - alpha) / r, 1],
                     [1, 1, 0, 0]) * r
        h = 0.5 * (h + h[::-1])
        return h * (r / np.sum(h))

    def _interp_params(name, a, start):
        l, alpha = 4, 0.5
        if len(a) > start:
            l = pos_int(name, a[start], "نیم‌طول l")
        if len(a) > start + 1:
            alpha = scalar(name, a[start + 1], "alpha")
            if not (0 < alpha <= 1):
                err(f"{name}: alpha باید در بازهٔ (0, 1] باشد")
        return l, alpha

    def intfilt(it, a):
        if not (1 <= len(a) <= 3):
            err("intfilt یک تا سه ورودی می‌خواهد: "
                "h = intfilt(r, l, alpha)")
        r = pos_int("intfilt", a[0], "ضریب r")
        l, alpha = _interp_params("intfilt", a, 1)
        return _intfilt_h(r, l, alpha).reshape(-1, 1)

    # ---------------------------------------------------------- interp
    def interp(it, a):
        if not (2 <= len(a) <= 4):
            err("interp دو تا چهار ورودی می‌خواهد: "
                "y = interp(x, r, l, alpha)")
        r = pos_int("interp", a[1], "ضریب r")
        l, alpha = _interp_params("interp", a, 2)
        x, was_row = columns("interp", a[0])
        if x.size == 0:
            return real_if(restore(x, was_row))
        if r == 1:
            return real_if(restore(x.copy(), was_row))
        h = _intfilt_h(r, l, alpha)
        # normalize each polyphase branch to unit DC gain so a
        # constant signal interpolates exactly
        for p in range(r):
            branch = h[p::r]
            if np.sum(branch) != 0:
                h[p::r] = branch / np.sum(branch)
        delay = l * r
        # edge extension by l samples so the first/last outputs
        # see a plausible past instead of zeros (DC stays exact)
        xp = np.pad(x, ((l, l), (0, 0)), mode="edge")
        up = np.zeros((xp.shape[0] * r, xp.shape[1]), dtype=complex)
        up[::r] = xp
        y = np.zeros((x.shape[0] * r, x.shape[1]), dtype=complex)
        for j in range(x.shape[1]):
            full = np.convolve(up[:, j], h)
            y[:, j] = full[l * r + delay:
                           l * r + delay + x.shape[0] * r]
        return real_if(restore(y, was_row))

    # ---------------------------------------------------------- filtic
    def filtic(it, a):
        if len(a) not in (3, 4):
            err("filtic سه یا چهار ورودی می‌خواهد: "
                "zi = filtic(b, a, y, x)")
        b = mat("filtic", a[0]).ravel()
        av = mat("filtic", a[1]).ravel()
        if b.size == 0 or av.size == 0:
            err("filtic: b و a بردار ضرایب ناتهی‌اند")
        if av[0] == 0:
            err("filtic: a(1) نباید صفر باشد")
        b = b / av[0]
        av = av / av[0]
        m = max(len(b), len(av)) - 1
        bb = np.pad(b, (0, m + 1 - len(b)))
        aa = np.pad(av, (0, m + 1 - len(av)))
        # past outputs/inputs, most recent first, one channel
        # per column; short histories are zero-padded
        ypast, _ = columns("filtic", a[2])
        if len(a) == 4:
            xpast, _ = columns("filtic", a[3])
            if xpast.shape[1] != ypast.shape[1]:
                if xpast.shape[1] == 1:
                    xpast = np.repeat(xpast, ypast.shape[1], axis=1)
                else:
                    err("filtic: شمار کانال‌های x و y باید یکی باشد")
        else:
            xpast = np.zeros_like(ypast)
        zi = np.zeros((m, ypast.shape[1]), dtype=complex)
        for ch in range(ypast.shape[1]):
            yp = np.pad(ypast[:, ch], (0, max(0, m - len(ypast))))
            xp = np.pad(xpast[:, ch], (0, max(0, m - len(xpast))))
            for i in range(1, m + 1):
                zi[i - 1, ch] = sum(
                    bb[i + j] * xp[j] - aa[i + j] * yp[j]
                    for j in range(m - i + 1))
        return real_if(zi)

    # ---------------------------------------------------------- dst/idst
    def _dst(it, a, name):
        if len(a) != 1:
            err(f"{name} یک ورودی می‌خواهد: y = {name}(x)")
        x, was_row = columns(name, a[0])
        if x.size == 0:
            return real_if(restore(x, was_row))
        n = x.shape[0]
        k = np.arange(1, n + 1)
        # orthonormal DST-I; it is its own inverse, so dst and
        # idst share the matrix
        mtx = np.sqrt(2.0 / (n + 1)) * np.sin(
            np.pi * np.outer(k, k) / (n + 1))
        return real_if(restore(mtx @ x, was_row))

    def dst(it, a):
        return _dst(it, a, "dst")

    def idst(it, a):
        return _dst(it, a, "idst")

    # ---------------------------------------------------------- windows
    def parzenwin(it, a):
        if len(a) != 1:
            err("parzenwin یک ورودی می‌خواهد: w = parzenwin(L)")
        n = pos_int("parzenwin", a[0], "طول L")
        if n == 1:
            return np.ones((1, 1))
        # documented piecewise definition (de la Vallée Poussin)
        k = np.arange(n) - (n - 1) / 2.0
        u = 2 * k / n
        w = np.where(np.abs(k) <= n / 4.0,
                     1 - 6 * u ** 2 * (1 - np.abs(u)),
                     2 * (1 - np.abs(u)) ** 3)
        return w.reshape(-1, 1)

    def taylorwin(it, a):
        if not (1 <= len(a) <= 3):
            err("taylorwin یک تا سه ورودی می‌خواهد: "
                "w = taylorwin(L, nbar, sll)")
        n = pos_int("taylorwin", a[0], "طول L")
        nbar = 4
        sll = -30.0
        if len(a) > 1:
            nbar = pos_int("taylorwin", a[1], "nbar")
        if len(a) > 2:
            sll = scalar("taylorwin", a[2], "sll")
            if sll >= 0:
                err("taylorwin: sll سطح لوب کناری برحسب dB و "
                    "منفی است (پیش‌فرض -30)")
        if n == 1:
            return np.ones((1, 1))
        from scipy import signal as sg
        try:
            w = sg.windows.taylor(n, nbar=nbar, sll=-sll, norm=True)
        except Exception:
            err("taylorwin: پارامترهای nbar و sll معتبر نیستند")
        return np.asarray(w, dtype=float).reshape(-1, 1)

    return {
        "fftfilt": (
            fftfilt,
            "y = fftfilt(b, x)  یا  y = fftfilt(b, x, n)\n"
            "فیلتر FIR با روش هم‌پوشانی‌جمع (overlap-add) و FFT؛ "
            "خروجی هم‌طول x است و ستون‌های ماتریس جدا فیلتر "
            "می‌شوند. n طول بلوک است و نتیجه به آن وابسته نیست.\n"
            "مثال: y = fftfilt([1 1], [1; 2; 3; 4])",
            (-1, 1), cat),
        "interp": (
            interp,
            "y = interp(x, r)  یا  interp(x, r, l, alpha)\n"
            "نرخ نمونه‌برداری را r برابر می‌کند: درج صفر و "
            "فیلتر پایین‌گذر FIR با طول 2*l*r+1 (پیش‌فرض l=4 و "
            "alpha=0.5، برش alpha/r از نایکوئیست نرخ تازه)؛ "
            "طول خروجی r برابر طول x است و ستون‌های ماتریس "
            "جدا درون‌یابی می‌شوند.\n"
            "مثال: y = interp([1; 2; 3], 2)",
            (-1, 1), cat),
        "intfilt": (
            intfilt,
            "h = intfilt(r)  یا  intfilt(r, l, alpha)\n"
            "فیلتر FIR درون‌یابی interp را طراحی می‌کند: طول "
            "2*l*r+1 (پیش‌فرض l=4)، متقارن، با بهرهٔ DC برابر r "
            "و فرکانس برش alpha/r (پیش‌فرض alpha=0.5).\n"
            "مثال: h = intfilt(2)",
            (-1, 1), cat),
        "filtic": (
            filtic,
            "zi = filtic(b, a, y)  یا  filtic(b, a, y, x)\n"
            "حالت آغازین فرم مستقیم دوم ترانهاده برای filter را "
            "از خروجی‌های گذشتهٔ y و ورودی‌های گذشتهٔ x "
            "(تازه‌ترین نخست؛ نبود x یعنی ورودی گذشته صفر) "
            "می‌سازد تا ادامهٔ فیلتر با filter(b,a,xf,zi) "
            "پیوسته باشد. طول zi برابر "
            "max(length(a),length(b))-1 است.\n"
            "مثال: zi = filtic([1 1], [1 -0.5], 3)",
            (-1, 1), cat),
        "dst": (
            dst,
            "y = dst(x)\n"
            "تبدیل سینوسی گسستهٔ نوع یک با نرمال‌سازی یکانی: "
            "y(k) = sqrt(2/(n+1)) * sum_j x(j) sin(pi*k*j/(n+1))؛ "
            "روی ستون‌های ماتریس اعمال می‌شود و وارونش idst است.\n"
            "مثال: y = dst([1; 2; 3])",
            (-1, 1), cat),
        "idst": (
            idst,
            "y = idst(x)\n"
            "وارون تبدیل سینوسی گسستهٔ dst؛ چون ماتریس DST-I "
            "یکانی و متقارن است، idst(dst(x)) همان x است.\n"
            "مثال: y = idst(dst([1; 2; 3]))",
            (-1, 1), cat),
        "parzenwin": (
            parzenwin,
            "w = parzenwin(L)\n"
            "پنجرهٔ پارزن (de la Vallée Poussin) به طول L، "
            "ستونی و متقارن با بیشینهٔ 1.\n"
            "مثال: w = parzenwin(16)",
            (-1, 1), cat),
        "taylorwin": (
            taylorwin,
            "w = taylorwin(L)  یا  taylorwin(L, nbar, sll)\n"
            "پنجرهٔ تیلور به طول L؛ nbar شمار لوب‌های کناری "
            "هم‌سطح (پیش‌فرض 4) و sll سطح لوب کناری برحسب dB "
            "و منفی است (پیش‌فرض -30)؛ بیشینهٔ پنجره 1 است.\n"
            "مثال: w = taylorwin(64, 4, -40)",
            (-1, 1), cat),
    }
