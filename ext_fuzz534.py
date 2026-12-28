"""گام ۵۳۴ — ماندهٔ هستهٔ Audio Toolbox (لاین ۲).

هستهٔ اصلی صوت پیش‌تر ساخته شده بود (گام ۴۵۰ توصیف‌گرهای
طیفی و mfcc و pitch و melSpectrogram و audioFeatureExtractor،
گام ۴۵۳ designAuditoryFilterBank و gtcc و audioDelta)؛ پس
این گذر فقط نام‌های مستند غایب را می‌گیرد: هشت تبدیل مقیاس
شنیداری hz2mel و mel2hz و hz2bark و bark2hz و hz2erb و
erb2hz و phon2sone و sone2phon و نیز cepstralCoefficients.
هیچ‌یک در آغاز لاین builtin نبود (۴٬۰۸۹ نام). قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: hz2mel با MelStyle
پیش‌فرض 'oshaughnessy' و صورت 'slaney' خطی زیر 1000 Hz و
لگاریتمی بالای آن؛ phon2sone و sone2phon با استاندارد
جایگاهی پیش‌فرض 'ISO 532-1' و صورت 'ISO 532-2' با جدول
رسمی صفحه (۲۶ نقطهٔ phon/sone) و درون‌یابی؛
cepstralCoefficients روی طیف‌نگار حقیقی L-by-M با خروجی
M-by-B و NumCoeffs و Rectification از میان 'log' و
'cubic-root' و 'none' و الگوریتم رسمی: یکسوسازی، DCT-II،
نخستین N ضریب. فرمول‌های مقیاس با پیاده‌سازی داخلی موجود
ریپو (ext_compat453) یکدست است: mel اوشانسی
2595*log10(1+f/700)، slaney با شیب 3/200 زیر 1000 و
15+27*log(f/1000)/log(6.4) بالای آن، bark تراونمولر
26.81/(1+1960/f)-0.53، erb گلاسبرگ‌مور
21.4*log10(1+0.00437*f). شاخهٔ زیر 40 phon در ISO 532-1
وارون رابطهٔ مستند سطح بلندی است: LN=40+33.22*log10(N)
برای N<1 و LN=40+10*log2(N) برای N>=1. شاهد فازینگ
بذردار در test_fuzz534.py و گزارش fuzz534-fa.md است؛ ثبت
با glob خودکار ext_*.py است و mr.py دست نخورده و هیچ نام
موجودی override نمی‌شود.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    cat = "صوت"

    # ISO 532-2 table, verbatim from the official
    # phon2sone/sone2phon pages (table 5 of ISO 532-2).
    ISO2_PHON = np.array([
        0.0, 2.2, 4.0, 5.0, 7.5, 10.0, 15.0, 20.0, 25.0,
        30.0, 35.0, 40.0, 45.0, 50.0, 55.0, 60.0, 65.0,
        70.0, 75.0, 80.0, 85.0, 90.0, 95.0, 100.0, 105.0,
        110.0, 115.0, 120.0])
    ISO2_SONE = np.array([
        0.001, 0.004, 0.008, 0.010, 0.019, 0.031, 0.073,
        0.146, 0.26, 0.43, 0.67, 1.00, 1.46, 2.09, 2.96,
        4.14, 5.77, 8.04, 11.2, 15.8, 22.7, 32.9, 47.7,
        69.6, 102.0, 151.0, 225.0, 337.6])

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def arr_of(name, v, what="ورودی"):
        if text_of(v) is not None:
            err(name, f"{what} عددی باشد، نه رشته")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def nonneg(name, v, what):
        a = arr_of(name, v, what)
        if np.any(a < 0):
            err(name, f"{what} نامنفی باشد")
        return a

    def nv_pairs(name, args, allowed):
        if len(args) % 2:
            err(name, "آرگومان‌ها جفت نام-مقدار باشند")
        out = {}
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None:
                err(name, "نام گزینه رشته باشد")
            match = next((f for f in allowed
                          if f.lower() == key.strip().lower()),
                         None)
            if match is None:
                err(name, f"گزینهٔ '{key}' مستند نیست؛ "
                    f"گزینه‌ها: {', '.join(allowed)}")
            out[match] = args[i + 1]
        return out

    def text_opt(name, opts, key, allowed, default):
        if key not in opts:
            return default
        t = text_of(opts[key])
        if t is None or t.strip().lower() not in allowed:
            err(name, f"{key} یکی از {allowed} باشد")
        return t.strip().lower()

    # ---------- auditory scales ----------
    def hz2mel_vals(f, style):
        if style == "slaney":
            return np.where(
                f < 1000.0, f * 3.0 / 200.0,
                15.0 + np.log(np.maximum(f, 1000.0) / 1000.0)
                / math.log(6.4) * 27.0)
        return 2595.0 * np.log10(1.0 + f / 700.0)

    def mel2hz_vals(m, style):
        if style == "slaney":
            return np.where(
                m < 15.0, m * 200.0 / 3.0,
                1000.0 * 6.4 ** ((m - 15.0) / 27.0))
        return 700.0 * (10.0 ** (m / 2595.0) - 1.0)

    def make_mel(name, forward):
        def fn(it, a):
            if not a:
                err(name, f"{name}(x) می‌خواهد")
            opts = nv_pairs(name, a[1:], ["MelStyle"])
            style = text_opt(name, opts, "MelStyle",
                             ("oshaughnessy", "slaney"),
                             "oshaughnessy")
            x = nonneg(name, a[0],
                       "hz" if forward else "mel")
            return (hz2mel_vals(x, style) if forward
                    else mel2hz_vals(x, style))
        return fn

    def hz2bark(it, a):
        name = "hz2bark"
        if len(a) != 1:
            err(name, "hz2bark(hz) می‌خواهد")
        f = nonneg(name, a[0], "hz")
        return np.where(
            f > 0,
            26.81 / (1.0 + 1960.0 / np.maximum(f, 1e-12))
            - 0.53, -0.53)

    def bark2hz(it, a):
        name = "bark2hz"
        if len(a) != 1:
            err(name, "bark2hz(bark) می‌خواهد")
        b = arr_of(name, a[0], "bark")
        if np.any(b < -0.53) or np.any(b >= 26.28):
            err(name, "bark در بازهٔ [-0.53, 26.28) باشد")
        with np.errstate(divide="ignore", invalid="ignore"):
            out = 1960.0 / (26.81 / (b + 0.53) - 1.0)
        return np.where(b <= -0.53, 0.0, out)

    def hz2erb(it, a):
        name = "hz2erb"
        if len(a) != 1:
            err(name, "hz2erb(hz) می‌خواهد")
        f = nonneg(name, a[0], "hz")
        return 21.4 * np.log10(1.0 + 0.00437 * f)

    def erb2hz(it, a):
        name = "erb2hz"
        if len(a) != 1:
            err(name, "erb2hz(erb) می‌خواهد")
        e = nonneg(name, a[0], "erb")
        return (10.0 ** (e / 21.4) - 1.0) / 0.00437

    # ---------- phon / sone ----------
    def standard_of(name, a):
        if len(a) == 1:
            return "iso 532-1"
        if len(a) != 2:
            err(name, f"{name}(x) یا {name}(x,standard) "
                "می‌خواهد")
        t = text_of(a[1])
        if t is None or t.strip().lower() not in (
                "iso 532-1", "iso 532-2"):
            err(name, "standard یکی از 'ISO 532-1' یا "
                "'ISO 532-2' باشد")
        return t.strip().lower()

    def interp_extrap(x, xp, fp):
        y = np.interp(x, xp, fp)
        lo = x < xp[0]
        hi = x > xp[-1]
        if np.any(lo):
            slope = (fp[1] - fp[0]) / (xp[1] - xp[0])
            y = np.where(lo, fp[0] + slope * (x - xp[0]), y)
        if np.any(hi):
            slope = (fp[-1] - fp[-2]) / (xp[-1] - xp[-2])
            y = np.where(hi, fp[-1] + slope * (x - xp[-1]),
                         y)
        return y

    def phon2sone(it, a):
        name = "phon2sone"
        if not a:
            err(name, "phon2sone(phon) می‌خواهد")
        std = standard_of(name, a)
        p = nonneg(name, a[0], "phon")
        if std == "iso 532-2":
            return interp_extrap(p, ISO2_PHON, ISO2_SONE)
        return np.where(
            p >= 40.0, 2.0 ** ((p - 40.0) / 10.0),
            10.0 ** ((p - 40.0) / 33.22))

    def sone2phon(it, a):
        name = "sone2phon"
        if not a:
            err(name, "sone2phon(sone) می‌خواهد")
        std = standard_of(name, a)
        s = arr_of(name, a[0], "sone")
        if np.any(s <= 0):
            err(name, "sone مثبت باشد")
        if std == "iso 532-2":
            return interp_extrap(s, ISO2_SONE, ISO2_PHON)
        return np.where(
            s >= 1.0, 40.0 + 10.0 * np.log2(s),
            40.0 + 33.22 * np.log10(s))

    # ---------- cepstral coefficients ----------
    def cepstral_coefficients(it, a):
        name = "cepstralCoefficients"
        if not a:
            err(name, "cepstralCoefficients(S) می‌خواهد")
        opts = nv_pairs(name, a[1:],
                        ["NumCoeffs", "Rectification"])
        s = nonneg(name, a[0], "S")
        if s.size == 0:
            err(name, "S تهی نباشد")
        bands = s.shape[0]
        num = 13
        if "NumCoeffs" in opts:
            v = arr_of(name, opts["NumCoeffs"], "NumCoeffs")
            if v.size != 1 or v.ravel()[0] != int(
                    v.ravel()[0]):
                err(name, "NumCoeffs صحیح باشد")
            num = int(v.ravel()[0])
        if num <= 1:
            err(name, "NumCoeffs بزرگ‌تر از 1 باشد")
        if num > bands:
            err(name, "NumCoeffs از شمار باندهای S "
                "بیشتر نباشد")
        rect = text_opt(name, opts, "Rectification",
                        ("log", "cubic-root", "none"), "log")
        if rect == "log":
            r = np.log(np.maximum(s, 1e-12))
        elif rect == "cubic-root":
            r = np.cbrt(s)
        else:
            r = s
        # orthonormal DCT-II along bands, first num rows
        k = np.arange(num)[:, None]
        n = np.arange(bands)[None, :]
        dct = np.cos(np.pi * k * (2 * n + 1)
                     / (2.0 * bands)) \
            * math.sqrt(2.0 / bands)
        dct[0, :] /= math.sqrt(2.0)
        return (dct @ r).T

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("hz2mel", make_mel("hz2mel", True),
        "mel = hz2mel(hz)\n"
        "تبدیل هرتز به مقیاس مل؛ MelStyle پیش‌فرض "
        "'oshaughnessy' و صورت 'slaney' مستند است.\n"
        "مثال: m = hz2mel(1000); s = m(1)", (-1, 1))
    add("mel2hz", make_mel("mel2hz", False),
        "hz = mel2hz(mel)\n"
        "تبدیل مقیاس مل به هرتز؛ MelStyle پیش‌فرض "
        "'oshaughnessy' و صورت 'slaney' مستند است.\n"
        "مثال: f = mel2hz(1000); s = f(1)", (-1, 1))
    add("hz2bark", hz2bark,
        "bark = hz2bark(hz)\n"
        "تبدیل هرتز به مقیاس Bark تراونمولر.\n"
        "مثال: b = hz2bark(1000); s = b(1)", (-1, 1))
    add("bark2hz", bark2hz,
        "hz = bark2hz(bark)\n"
        "تبدیل مقیاس Bark به هرتز، وارون hz2bark.\n"
        "مثال: f = bark2hz(8.5); s = f(1)", (-1, 1))
    add("hz2erb", hz2erb,
        "erb = hz2erb(hz)\n"
        "تبدیل هرتز به مقیاس ERB گلاسبرگ‌مور.\n"
        "مثال: e = hz2erb(1000); s = e(1)", (-1, 1))
    add("erb2hz", erb2hz,
        "hz = erb2hz(erb)\n"
        "تبدیل مقیاس ERB به هرتز، وارون hz2erb.\n"
        "مثال: f = erb2hz(15); s = f(1)", (-1, 1))
    add("phon2sone", phon2sone,
        "sone = phon2sone(phon)\n"
        "تبدیل phon به sone؛ استاندارد جایگاهی پیش‌فرض "
        "'ISO 532-1' و صورت 'ISO 532-2' با جدول رسمی "
        "مستند است.\n"
        "مثال: s = phon2sone(60); v = s(1)", (-1, 1))
    add("sone2phon", sone2phon,
        "phon = sone2phon(sone)\n"
        "تبدیل sone به phon؛ استاندارد جایگاهی پیش‌فرض "
        "'ISO 532-1' و صورت 'ISO 532-2' با جدول رسمی "
        "مستند است.\n"
        "مثال: p = sone2phon(4); v = p(1)", (-1, 1))
    add("cepstralCoefficients", cepstral_coefficients,
        "coeffs = cepstralCoefficients(S)\n"
        "ضرایب کپسترال طیف‌نگار حقیقی L-by-M با خروجی "
        "M-by-B؛ NumCoeffs پیش‌فرض 13 و Rectification "
        "پیش‌فرض 'log' از میان 'log' و 'cubic-root' و "
        "'none'؛ الگوریتم یکسوسازی و DCT-II و نخستین "
        "ضرایب است.\n"
        "مثال: c = cepstralCoefficients(ones(20,3)); "
        "s = c(1,1)", (-1, 1))
    return S
