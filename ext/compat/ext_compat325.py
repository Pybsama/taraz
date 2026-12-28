"""Plan-2 step 325 (Lane 1): signal defects D1-D5 from
fuzz322-fa.md (1881 mismatches / 79521 elements after
ext_fuzz322; the five classes below are 1248 + 384 + 192 +
54 + 3 = 1881, i.e. all of them).  Every form already exact
delegates to the captured original; witnesses are the
documented MathWorks contracts catalogued there, checked
against scipy.signal / closed forms in test_compat325.py.

D1  decimate default (and explicit 'iir') is the documented
    eighth-order Chebyshev Type I filter cheby1(8, 0.05,
    0.8/r) applied zero-phase (filtfilt) and then downsampled
    from the first sample; the original defaulted to the FIR
    form.  decimate(x, r, n[, 'iir'/'fir']) takes the filter
    order n.  Explicit 'fir' without n delegates unchanged
    (already exact).  The input must also satisfy the
    filtfilt length rule of D5 for the IIR form.
D2  freqz gains the documented second-order-sections form:
    freqz(sos[, n | w[, fs]]) and the 'whole' variants in
    either order (freqz(sos, n, 'whole', fs),
    freqz(sos, 'whole', n)); sos is K-by-6 with K >= 2, a
    1-by-6 input stays a numerator vector, as documented.
    Each section [b0 b1 b2 a0 a1 a2] is evaluated and the
    section responses multiplied.  The b/a form delegates.
D3  fir1 gains the documented 'scale'/'noscale' option in
    any string-argument position (before/after ftype and
    window): 'scale' is stripped and delegated (the default
    passband-gain normalisation), 'noscale' returns the
    windowed ideal response with no normalisation.  Giving
    both is an error.
D4  triang with even length L uses the documented
    w(n) = (2n-1)/L for n <= L/2, mirrored; odd lengths
    (already exact) delegate.  window(@triang, L) follows.
D5  filtfilt errors when the input length along the signal
    axis is not more than three times the filter order
    max(length(b), length(a)) - 1, as documented; longer
    inputs delegate unchanged.

Help/category/arity are re-registered verbatim with a note,
except decimate/triang whose base help stated the defective
behaviour and is rewritten.  No new builtin names.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def numeric(name, v, what="ورودی"):
        if text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(name, f"{what} ماتریس عددی است")
        if not isinstance(a, np.ndarray):
            err(name, f"{what} ماتریس عددی است")
        return a

    def scalar_int(name, v, what, lo, hi=None):
        a = numeric(name, v, what)
        if a.size != 1 or (np.iscomplexobj(a)
                           and a.ravel()[0].imag != 0):
            err(name, f"{what} اسکالر صحیح است")
        x = float(np.real(a.ravel()[0]))
        if not np.isfinite(x) or x != int(x) or x < lo or \
                (hi is not None and x > hi):
            bound = f" میان {lo} و {hi}" if hi is not None \
                else f" دست‌کم {lo}"
            err(name, f"{what} عدد صحیح{bound} است")
        return int(x)

    # ------------------------------------------------ D1 decimate
    def decimate(it, a):
        a = list(a)
        if len(a) not in (2, 3, 4):
            return ORIG["decimate"](it, a)  # original error
        order = None
        ftype = None
        rest = a[2:]
        if rest and text_of(rest[0]) is None:
            order = scalar_int("decimate", rest[0],
                               "مرتبهٔ فیلتر n", 1)
            rest = rest[1:]
        if rest:
            t = text_of(rest[0])
            if t is None or t.strip().lower() not in ("fir",
                                                      "iir") \
                    or len(rest) > 1:
                if order is None and len(a) <= 3:
                    return ORIG["decimate"](it, a)
                err("decimate",
                    "گزینه فقط 'fir' یا 'iir' است: "
                    "y = decimate(x, r, n, 'iir')")
            ftype = t.strip().lower()
        if ftype == "fir" and order is None:
            return ORIG["decimate"](it, a)  # already exact
        xa = numeric("decimate", a[0], "x")
        if xa.ndim != 2 or xa.size == 0 or min(xa.shape) != 1:
            err("decimate", "x بردار ناتهی است")
        if not np.all(np.isfinite(xa)):
            err("decimate", "x باید متناهی باشد")
        row = xa.shape[0] == 1 and xa.shape[1] > 1
        x = xa.ravel()
        if np.iscomplexobj(x) and np.any(x.imag != 0):
            err("decimate", "x باید حقیقی باشد")
        x = np.real(x).astype(float)
        r = scalar_int("decimate", a[1], "ضریب کاهش r", 1,
                       hi=1000)
        if len(x) < 8 * r:
            err("decimate", "سیگنال برای این ضریب کوتاه است "
                            f"(دست‌کم {8 * r} نمونه)")
        from scipy import signal
        if ftype == "fir":
            try:
                y = signal.decimate(x, r, n=order, ftype="fir",
                                    zero_phase=True)
            except ValueError as exc:
                err("decimate", f"شدنی نیست ({exc})")
        else:
            n = 8 if order is None else order
            if len(x) <= 3 * n:
                err("decimate",
                    "طول x باید از سه برابر مرتبهٔ فیلتر "
                    f"({3 * n}) بیشتر باشد؛ طول x برابر "
                    f"{len(x)} است")
            try:
                b, den = signal.cheby1(n, 0.05, 0.8 / r)
                padlen = min(3 * max(len(b), len(den)),
                             len(x) - 1)
                y = signal.filtfilt(b, den, x,
                                    padlen=padlen)[::r]
            except ValueError as exc:
                err("decimate", f"شدنی نیست ({exc})")
        y = np.asarray(y, dtype=float)
        return y.reshape(1, -1) if row else y.reshape(-1, 1)

    # -------------------------------------------------- D2 freqz
    def freqz_sos(it, sos, rest):
        npts, w, fs, whole = None, None, None, False
        w_given = False
        for pos, opt in enumerate(rest):
            text = text_of(opt)
            if text is not None:
                if text.strip().lower() != "whole" or whole:
                    err("freqz", "گزینهٔ متنی فقط 'whole' است")
                whole = True
                continue
            mat = numeric("freqz", opt, "n یا w یا fs")
            if mat.size == 0:
                if npts is not None or w is not None:
                    err("freqz", "شمار نقطه‌ها n یک بار می‌آید")
                npts = 512        # freqz(sos, []) as documented
                continue
            if mat.size == 1:
                value = mat.ravel()[0]
                if np.iscomplexobj(mat) or \
                        not np.isfinite(value):
                    err("freqz", "n و fs حقیقی متناهی‌اند")
                value = float(value)
                if npts is None and w is None and fs is None \
                        and pos == 0 or \
                        (npts is None and w is None
                         and fs is None and whole):
                    if value != int(value) or value < 2:
                        err("freqz", "شمار نقطه‌ها n عدد صحیح "
                                     "دست‌کم 2 است")
                    npts = int(value)
                elif fs is None and (npts is not None
                                     or w is not None):
                    if not value > 0:
                        err("freqz",
                            "fs نرخ نمونه‌برداری مثبت است")
                    fs = value
                else:
                    err("freqz",
                        "ورودی‌ها sos، شمار نقطه یا w، و fs یا "
                        "'whole' اند")
                continue
            if w is not None or npts is not None or \
                    mat.ndim > 2 or min(mat.shape) != 1 or \
                    np.iscomplexobj(mat) or \
                    not np.all(np.isfinite(mat)):
                err("freqz", "w بردار حقیقی فرکانس‌هاست")
            w = mat.ravel().astype(float)
            w_given = True
        if whole and w_given:
            err("freqz", "'whole' فقط با شمار نقطه‌ها n می‌آید، "
                         "نه با بردار w")
        if w is None:
            if npts is None:
                npts = 512
            span = 2 * np.pi if whole else np.pi
            w = span * np.arange(npts) / npts
            freq = w / (2 * np.pi) * fs if fs is not None else w
        elif fs is not None:
            freq = w
            w = 2 * np.pi * w / fs
        else:
            freq = w
        e1 = np.exp(-1j * w)
        e2 = e1 * e1
        h = np.ones(len(w), dtype=complex)
        for row in sos:
            h = h * (row[0] + row[1] * e1 + row[2] * e2) / \
                (row[3] + row[4] * e1 + row[5] * e2)
        if it._nout_stack[-1] == 0:
            # plot through the original b/a path (text figure)
            b = np.array([1.0 + 0j])
            den = np.array([1.0 + 0j])
            for row in sos:
                b = np.convolve(b, row[:3])
                den = np.convolve(den, row[3:])
            if fs is not None:
                return ORIG["freqz"](it, [b.reshape(1, -1),
                                           den.reshape(1, -1),
                                           np.asarray(freq).reshape(
                                               1, -1),
                                           np.array([[fs]])])
            return ORIG["freqz"](it, [b.reshape(1, -1),
                                       den.reshape(1, -1),
                                       np.asarray(w).reshape(1, -1)])
        return multi_out(it, [h.reshape(-1, 1),
                              np.asarray(freq, dtype=float)
                              .reshape(-1, 1)])

    def freqz(it, a):
        a = list(a)
        if a and text_of(a[0]) is None:
            try:
                mat = H["as_array"](a[0])
            except EvalError:
                mat = None
            if isinstance(mat, np.ndarray) and mat.ndim == 2 \
                    and mat.shape[1] == 6 and mat.shape[0] >= 2:
                if not np.all(np.isfinite(mat)):
                    err("freqz",
                        "sos نمی‌تواند NaN یا Inf داشته باشد")
                sos = mat.astype(complex) \
                    if np.iscomplexobj(mat) \
                    else mat.astype(float)
                if np.any(sos[:, 3] == 0):
                    err("freqz", "a0 هر بخش sos ناصفر است")
                if len(a) > 4:
                    err("freqz",
                        "freqz(sos, n, 'whole', fs) بیشینهٔ "
                        "صورت sos است")
                return freqz_sos(it, sos, a[1:])
        return ORIG["freqz"](it, a)

    # --------------------------------------------------- D3 fir1
    def fir1(it, a):
        a = list(a)
        scale_at = [i for i, opt in enumerate(a[2:], start=2)
                    if (text_of(opt) or "").strip().lower()
                    in ("scale", "noscale")]
        if not scale_at:
            return ORIG["fir1"](it, a)  # already exact
        modes = {(text_of(a[i]) or "").strip().lower()
                 for i in scale_at}
        if len(modes) > 1:
            err("fir1", "'scale' و 'noscale' با هم نمی‌آیند")
        stripped = [opt for i, opt in enumerate(a)
                    if i not in scale_at]
        # the scaled original validates n/Wn/ftype/window,
        # raises the odd-order warning and bumps the order
        scaled = ORIG["fir1"](it, stripped)
        if modes == {"scale"}:
            return scaled
        n = scaled.shape[1] - 1
        wn = numeric("fir1", a[1], "Wn").ravel().astype(float)
        ftype = None
        window = None
        for opt in stripped[2:]:
            text = text_of(opt)
            if text is not None:
                ftype = text.strip().lower()
            else:
                window = opt
        if ftype is None:
            ftype = "low" if len(wn) == 1 else "bandpass"
        if window is None:
            k = np.arange(n + 1)
            win = 0.54 - 0.46 * np.cos(2 * np.pi * k / n) \
                if n > 0 else np.ones(1)
        else:
            win = numeric("fir1", window,
                          "window").ravel().astype(float)
        if ftype == "low":
            bands = [(0.0, wn[0])]
        elif ftype == "high":
            bands = [(wn[0], 1.0)]
        elif ftype == "bandpass":
            bands = [(wn[0], wn[1])]
        else:  # stop, the only other ftype the original passes
            bands = [(0.0, wn[0]), (wn[1], 1.0)]
        k = np.arange(n + 1) - n / 2
        ideal = np.zeros(n + 1)
        for f1, f2 in bands:
            ideal += f2 * np.sinc(f2 * k) - f1 * np.sinc(f1 * k)
        return (ideal * win).reshape(1, -1)

    # ------------------------------------------- D4 triang/window
    def triang_even(length):
        k = np.arange(1, length + 1, dtype=float)
        w = np.minimum(2 * k - 1,
                       2 * (length - k) + 1) / length
        return w.reshape(-1, 1)

    def triang_length(v):
        """Even length >= 2, else None (delegate)."""
        if text_of(v) is not None:
            return None
        try:
            mat = H["as_array"](v)
        except EvalError:
            return None
        if not isinstance(mat, np.ndarray) or mat.size != 1 \
                or np.iscomplexobj(mat):
            return None
        x = float(mat.ravel()[0])
        if not np.isfinite(x) or x != int(x) or x < 2 \
                or int(x) % 2:
            return None
        return int(x)

    def triang(it, a):
        a = list(a)
        if len(a) == 1:
            length = triang_length(a[0])
            if length is not None:
                return triang_even(length)
        return ORIG["triang"](it, a)

    def window(it, a):
        a = list(a)
        if len(a) == 2:
            kind = getattr(a[0], "name", None) or \
                (text_of(a[0]) or "").strip().lower()
            if kind == "triang":
                length = triang_length(a[1])
                if length is not None:
                    return triang_even(length)
        return ORIG["window"](it, a)

    # ------------------------------------------------ D5 filtfilt
    def filtfilt(it, a):
        a = list(a)
        if len(a) == 3 and text_of(a[0]) is None \
                and text_of(a[1]) is None \
                and text_of(a[2]) is None:
            try:
                b = H["as_array"](a[0])
                den = H["as_array"](a[1])
                x = H["as_array"](a[2])
            except EvalError:
                b = den = x = None
            if all(isinstance(v, np.ndarray)
                   for v in (b, den, x)) \
                    and b.ndim <= 2 and den.ndim <= 2 \
                    and b.size and den.size \
                    and min(b.shape) == 1 \
                    and min(den.shape) == 1:
                order = max(b.size, den.size) - 1
                shape = x.shape if x.ndim >= 2 \
                    else (1, x.size)
                if min(shape) == 1:
                    dim = next((i for i, s in enumerate(shape)
                                if s != 1), 0)
                else:
                    dim = 0
                length = shape[dim]
                if length <= 3 * order:
                    err("filtfilt",
                        "طول ورودی باید از سه برابر مرتبهٔ "
                        f"فیلتر ({3 * order}) بیشتر باشد؛ "
                        f"طول ورودی {length} و مرتبهٔ فیلتر "
                        f"{order} است")
        return ORIG["filtfilt"](it, a)

    def entry(name, fn, note=None, help_text=None):
        text = help_text if help_text is not None \
            else HELP.get(name, name)
        if note:
            text = text + "\n" + note
        return (fn, text, ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "سیگنال و FFT"))

    return {
        "decimate": entry(
            "decimate", decimate, help_text=(
                "y = decimate(x, r)  یا  decimate(x, r, n)  یا  "
                "decimate(x, r, n, 'fir')\n"
                "کاهش نرخ نمونه‌برداری r برابر پشت فیلتر ضد "
                "هم‌پوشانی: پیش‌فرض و 'iir' چبیشف نوع یک "
                "مرتبهٔ 8 با ریپل 0.05 dB و فرکانس برش 0.8/r "
                "است که صفر‌فاز (filtfilt) اعمال و سپس هر "
                "rمین نمونه از نخست برداشته می‌شود؛ n مرتبهٔ "
                "فیلتر را عوض می‌کند و 'fir' فیلتر FIR با "
                "تأخیر جبران‌شده است. طول خروجی ceil(len(x)/r) "
                "و طول x باید از سه برابر مرتبهٔ فیلتر IIR "
                "بیشتر باشد.\n"
                "مثال: t = 0:255; y = decimate("
                "sin(2*pi*t/64), 4)")),
        "freqz": entry(
            "freqz", freqz,
            "[h, w] = freqz(sos, n) و [h, f] = freqz(sos, n, "
            "fs) و h = freqz(sos, w) هم می‌شود: sos ماتریس "
            "Kx6 بخش‌های درجهٔ دوم [b0 b1 b2 a0 a1 a2] با "
            "K>=2 است و پاسخ بخش‌ها در هم ضرب می‌شود؛ "
            "'whole' پیش یا پس از n می‌آید. سطر 1x6 بردار "
            "صورت شمرده می‌شود، چنان‌که مستند است."),
        "fir1": entry(
            "fir1", fir1,
            "گزینهٔ 'scale' (پیش‌فرض) و 'noscale' در هر جای "
            "آرگومان رشته‌ای می‌آید: fir1(n, Wn, 'noscale') "
            "یا fir1(n, Wn, 'high', window, 'noscale')؛ "
            "'noscale' نرمال‌سازی بهرهٔ باند گذر را حذف "
            "می‌کند."),
        "triang": entry(
            "triang", triang, help_text=(
                "w = triang(n)\n"
                "پنجرهٔ مثلثی ستونی طول n با دو سر ناصفر: "
                "برای n فرد triang(5) برابر "
                "[1/3 2/3 1 2/3 1/3] و برای n زوج "
                "w(k)=(2k-1)/n برای k<=n/2 و قرینهٔ آن است، "
                "پس triang(4) برابر [0.25 0.75 0.75 0.25] "
                "است.\n"
                "مثال: w = triang(5)")),
        "window": entry(
            "window", window,
            "window(@triang, n) برای n زوج همان فرمول مستند "
            "triang را می‌دهد."),
        "filtfilt": entry(
            "filtfilt", filtfilt,
            "طول ورودی در امتداد محور سیگنال باید از سه "
            "برابر مرتبهٔ فیلتر max(length(b),length(a))-1 "
            "بیشتر باشد، وگرنه خطاست."),
    }
