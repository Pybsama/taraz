"""گام ۴۵۰ — هستهٔ Audio Toolbox که در خانه نبود (Lane 2).

شاهد (fuzz_450.py، سه بذر 450450 و 2718 و 42): فازینگ
دیفرانسیلی در برابر فرمول‌های مستند MathWorks که مستقل در
اسکریپت فازر با numpy پیاده شده‌اند: توصیف‌گرهای طیفی
یازده‌گانه از صفحهٔ Spectral Descriptors (مرکز و پخش و
چولگی و کشیدگی گشتاوری، آنتروپی نرمال‌شده بر log شمار
بین‌ها، تختگی میانگین هندسی بر حسابی، crest بیشینه بر
میانگین، شار با نرم ۱ یا ۲ و حالت آغازین، شیب رگرسیون،
کاهش طیفی، نقطهٔ rolloff با آستانهٔ پیش‌فرض 0.95) در هر
دو صورت زمان و بسامد؛ melSpectrogram با بانک فیلتر مثلثی
مل (oshaughnessy) و نرمال‌سازی‌های bandwidth و area و
none؛ harmonicRatio با خودهمبستگی نرمال‌شده تا تأخیر
40 ms و درون‌یابی سهموی؛ zerocrossrate با روش‌های
difference و comparison و مثال‌های مستند 0.95 و 0.90؛
pitch پنج روش NCF و PEF و CEP و LHS و SRH در برابر f0
حقیقی لحن‌های هارمونیک ساخته‌شده؛ و audioFeatureExtractor
با ترتیب و طول ویژگی‌ها (پیش‌فرض همه‌روشن 713) و info و
setExtractorParameters. پیش از این گام هر ۱۸ نام زیر غایب
بودند و هر ۳۴٬۰۸۷ عنصر (۶۹۰ کیس) ناهمخوان بود؛ جزئیات و
عدد پسین در fuzz450-fa.md.

نام‌ها: melSpectrogram و pitch و harmonicRatio و
spectralCentroid و spectralCrest و spectralDecrease و
spectralEntropy و spectralFlatness و spectralFlux و
spectralKurtosis و spectralRolloffPoint و
spectralSkewness و spectralSlope و spectralSpread و
zerocrossrate و audioFeatureExtractor و info و
setExtractorParameters. نام shortTimeEnergy تابع مستقل
مستند MathWorks نیست و ساخته نشد؛ فقط ویژگی
audioFeatureExtractor است با فرمول مستند sum(xbw.^2,1).
شیء audioFeatureExtractor ساختار (struct) است؛ از این رو
extract روی آن، که نام موجود رشته‌ای extract را می‌خواهد
و این ماژول حق override ندارد، نقص کاتالوگ‌شده است.

قراردادهای پین‌شده (MATLAB زنده وارسی نشده است):
قاب‌بندی از نمونهٔ صفر با گام Window-Overlap و فقط
قاب‌های کامل؛ بردار سطری یک کانال است و ستون‌های ماتریس
کانال‌اند؛ طیف یک‌سویهٔ توصیف‌گرها با پنجرهٔ پیش‌فرض
rectwin(round(0.03*fs)) و هم‌پوشانی round(0.02*fs) و
SpectrumType پیش‌فرض power و نرمال‌سازی پنجره
|X|/sum(Window) (توان مربع آن)؛ Range بین‌های درون بازهٔ
بسته را نگه می‌دارد و در ورودی بسامدی گزینه‌های زمانی
نادیده گرفته می‌شوند؛ طیف صفر همهٔ توصیف‌گرها را صفر
می‌دهد؛ آنتروپی با p=s/sum(s) بر log شمار بین‌ها؛ کاهش
طیفی مخرج k-b1 دارد؛ pitch پیش‌فرض Method برابر NCF و
Range برابر [50 400] و WindowLength برابر round(0.052*fs)
و گام 10 ms است و پنج روش تقریب مستندند نه رونوشت
بیت‌به‌بیت MATLAB؛ harmonicRatio پنجرهٔ پیش‌فرض
hamming(round(0.03*fs),'periodic') و هم‌پوشانی
round(0.02*fs)؛ melSpectrogram پنجرهٔ پیش‌فرض
hamming(round(0.03*fs),'periodic') و هم‌پوشانی
round(0.02*fs) و NumBands برابر 32 و مرکز قاب
(start+(WindowLength-1)/2)/fs؛ نرمال‌سازی bandwidth تقسیم
بر پهنای فیلتر بر حسب Hz و area تقسیم بر مساحت گسستهٔ
فیلتر است؛ پارامترهای صریح audioFeatureExtractor در میدان
ExtractorParameters نگه داشته می‌شوند و پیش‌فرض‌های پویا
(FrequencyRange و شمار باند erb) از SampleRate پیروی
می‌کنند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "پردازش سیگنال و صوت"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------- generic helpers ----------

    def num(name, v, what, allow_empty=False, ndim=2):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StringArray, StructArray)):
            err(name, f"{what} عددی است، نه رشته یا سلول یا ساختار")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} عددی است")
        if a.dtype == object or a.ndim > ndim:
            err(name, f"{what} آرایهٔ عددی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی است")
            a = a.real
        a = np.asarray(a, dtype=float)
        if a.size == 0 and not allow_empty:
            err(name, f"{what} تهی نیست")
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی است")
        return a

    def scalar_num(name, v, what):
        a = num(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def pos_scalar(name, v, what):
        x = scalar_num(name, v, what)
        if x <= 0:
            err(name, f"{what} مثبت است")
        return x

    def int_scalar(name, v, what, lo=None):
        x = scalar_num(name, v, what)
        if x != int(x) or (lo is not None and x < lo):
            err(name, f"{what} عدد صحیح"
                + (f" دست‌کم {lo}" if lo is not None else "")
                + " است")
        return int(x)

    def bool_scalar(name, v, what):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on"):
                return True
            if s in ("false", "off"):
                return False
            err(name, f"{what} منطقی است")
        a = num(name, v, what)
        if a.size != 1 or a.ravel()[0] not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر است")
        return bool(a.ravel()[0])

    def text_opt(name, v, what, allowed):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        s = t.strip()
        for a in allowed:
            if a.lower() == s.lower():
                return a
        err(name, f"{what} یکی از "
            + " و ".join(repr(a) for a in allowed) + " است")

    def range_pair(name, v, what, hi_max=None):
        a = num(name, v, what)
        if a.size != 2:
            err(name, f"{what} بردار دو عضوی است")
        lo, hi = float(a.ravel()[0]), float(a.ravel()[1])
        if not lo < hi or lo < 0:
            err(name, f"{what} بازهٔ افزایشی نامنفی است")
        if hi_max is not None and hi > hi_max:
            err(name, f"{what} از {hi_max} بزرگ‌تر نیست")
        return lo, hi

    def channels(name, v, what="سیگنال"):
        """Samples x channels; a row vector is one channel."""
        a = num(name, v, what)
        if a.ndim == 1:
            a = a.reshape(-1, 1)
        if a.shape[0] == 1 and a.shape[1] > 1:
            a = a.T
        return a

    def window_vec(name, v, what="Window"):
        a = num(name, v, what)
        if min(a.shape) != 1:
            err(name, f"{what} بردار است")
        return a.ravel()

    def hamming_periodic(n):
        return 0.54 - 0.46 * np.cos(
            2 * np.pi * np.arange(n) / n)

    def frame_starts(name, n, winlen, overlap):
        if winlen > n:
            err(name, "طول پنجره از طول سیگنال بزرگ‌تر نیست")
        if overlap < 0 or overlap >= winlen:
            err(name, "OverlapLength در بازهٔ [0, WindowLength) است")
        hop = winlen - overlap
        return list(range(0, n - winlen + 1, hop))

    def scal(x):
        return np.array([[float(x)]])

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    # ---------- spectral descriptors ----------

    SPEC_OPTS = ["Window", "OverlapLength", "FFTLength",
                 "Range", "SpectrumType"]

    def descriptor_spectrum(name, x, f, opts):
        """Return (S bins x frames x channels, freqs)."""
        fa = num(name, f, "f", ndim=2)
        if fa.size == 1:
            fs = float(fa.ravel()[0])
            if fs <= 0:
                err(name, "نرخ نمونه‌برداری مثبت است")
            sig = channels(name, x)
            if "Window" in opts:
                win = window_vec(name, opts["Window"])
            else:
                win = np.ones(max(1, int(round(fs * 0.03))))
            overlap = int_scalar(
                name, opts["OverlapLength"], "OverlapLength",
                lo=0) if "OverlapLength" in opts \
                else int(round(fs * 0.02))
            fftlen = int_scalar(
                name, opts["FFTLength"], "FFTLength", lo=1) \
                if "FFTLength" in opts else len(win)
            lo, hi = range_pair(
                name, opts["Range"], "Range", hi_max=fs / 2) \
                if "Range" in opts else (0.0, fs / 2)
            stype = text_opt(
                name, opts.get("SpectrumType", "power"),
                "SpectrumType", ["power", "magnitude"])
            starts = frame_starts(name, sig.shape[0],
                                  len(win), overlap)
            nb = fftlen // 2 + 1
            freqs = np.arange(nb) * fs / fftlen
            keep = (freqs >= lo) & (freqs <= hi)
            if not np.any(keep):
                err(name, "Range هیچ بینی را نگه نمی‌دارد")
            cols = []
            for ch in range(sig.shape[1]):
                frames = np.array([
                    sig[s:s + len(win), ch] * win
                    for s in starts])
                X = np.fft.fft(frames, fftlen, axis=1)[:, :nb]
                mag = np.abs(X) / win.sum()
                spec = mag ** 2 if stype == "power" else mag
                cols.append(spec.T[keep])
            return np.stack(cols, axis=2), freqs[keep]
        # frequency-domain input: time options are ignored
        freqs = fa.ravel()
        S = num(name, x, "x", ndim=3)
        if S.ndim == 2:
            S = S[:, :, None]
        if S.shape[0] != freqs.size:
            err(name, "شمار سطرهای x با شمار بسامدهای f برابر است")
        if np.any(S < 0):
            err(name, "مقادیر طیفی نامنفی‌اند")
        return S, freqs

    def descriptor_values(name, S, freqs, threshold=0.95,
                          norm=2, init=None):
        L, M, N = S.shape
        out = np.zeros((M, N))
        centroid = np.zeros((M, N))
        spread = np.zeros((M, N))
        peak = S.max(axis=0)
        mean = S.mean(axis=0)
        for ch in range(N):
            prev = None if init is None else init[:, ch]
            for t in range(M):
                s = S[:, t, ch]
                tot = s.sum()
                cen = float((freqs * s).sum() / tot) \
                    if tot > 0 else 0.0
                var = float(((freqs - cen) ** 2 * s).sum()
                            / tot) if tot > 0 else 0.0
                spr = math.sqrt(max(var, 0.0))
                centroid[t, ch] = cen
                spread[t, ch] = spr
                if name == "spectralCentroid":
                    out[t, ch] = cen
                elif name == "spectralSpread":
                    out[t, ch] = spr
                elif name == "spectralSkewness":
                    out[t, ch] = float(
                        ((freqs - cen) ** 3 * s).sum()
                        / (spr ** 3 * tot)) \
                        if tot > 0 and spr > 0 else 0.0
                elif name == "spectralKurtosis":
                    out[t, ch] = float(
                        ((freqs - cen) ** 4 * s).sum()
                        / (spr ** 4 * tot)) \
                        if tot > 0 and spr > 0 else 0.0
                elif name == "spectralEntropy":
                    if tot > 0 and L > 1:
                        p = s[s > 0] / tot
                        out[t, ch] = float(
                            -(p * np.log(p)).sum()
                            / math.log(L))
                elif name == "spectralFlatness":
                    if tot > 0 and np.all(s > 0):
                        out[t, ch] = float(
                            math.exp(np.log(s).mean())
                            / s.mean())
                elif name == "spectralCrest":
                    out[t, ch] = float(s.max() / s.mean()) \
                        if tot > 0 else 0.0
                elif name == "spectralSlope":
                    if L > 1:
                        df = freqs - freqs.mean()
                        out[t, ch] = float(
                            (df * (s - s.mean())).sum()
                            / (df * df).sum())
                elif name == "spectralDecrease":
                    if L > 1 and s[1:].sum() > 0:
                        k = np.arange(1, L, dtype=float)
                        out[t, ch] = float(
                            ((s[1:] - s[0]) / k).sum()
                            / s[1:].sum())
                elif name == "spectralRolloffPoint":
                    if tot > 0:
                        i = int(np.searchsorted(
                            np.cumsum(s), threshold * tot))
                        out[t, ch] = freqs[min(i, L - 1)]
                elif name == "spectralFlux":
                    base = s if prev is None else prev
                    out[t, ch] = float(
                        np.sum(np.abs(s - base) ** norm)
                        ** (1.0 / norm))
                    prev = s
        if name == "spectralSpread":
            return [out, centroid]
        if name in ("spectralSkewness", "spectralKurtosis"):
            return [out, spread, centroid]
        if name == "spectralCrest":
            return [out, peak, mean]
        if name == "spectralFlux":
            return [out, S[:, -1, :].copy()]
        return [out]

    def make_descriptor(name):
        extra = []
        if name == "spectralRolloffPoint":
            extra = ["Threshold"]
        elif name == "spectralFlux":
            extra = ["NormType"]

        def fn(it, a):
            if len(a) < 2:
                err(name, f"{name}(x,f) دو ورودی می‌خواهد")
            rest = list(a[2:])
            init = None
            if name == "spectralFlux" and rest and \
                    text_of(rest[0]) is None:
                init_raw = rest.pop(0)
                if not (isinstance(init_raw, np.ndarray)
                        and init_raw.size == 0):
                    init = num(name, init_raw,
                               "initialCondition")
                    if init.ndim == 1:
                        init = init.reshape(-1, 1)
            opts = name_value(name, rest, SPEC_OPTS + extra)
            threshold = 0.95
            norm = 2
            if "Threshold" in opts:
                threshold = scalar_num(
                    name, opts["Threshold"], "Threshold")
                if not 0 < threshold < 1:
                    err(name, "Threshold میان 0 و 1 است")
            if "NormType" in opts:
                norm = int_scalar(name, opts["NormType"],
                                  "NormType")
                if norm not in (1, 2):
                    err(name, "NormType برابر 1 یا 2 است")
            S, freqs = descriptor_spectrum(name, a[0], a[1],
                                           opts)
            if init is not None and (
                    init.shape[0] != S.shape[0]
                    or init.shape[1] != S.shape[2]):
                err(name, "initialCondition شکل "
                    "bins-by-channels دارد")
            return multi_out(it, descriptor_values(
                name, S, freqs, threshold, norm, init))
        return fn

    # ---------- melSpectrogram ----------

    def hz2mel(f):
        return 2595.0 * np.log10(1.0 + np.asarray(f) / 700.0)

    def mel2hz(m):
        return 700.0 * (10.0 ** (np.asarray(m) / 2595.0)
                        - 1.0)

    def mel_filterbank(nbands, frange, fbin, fbnorm):
        edges = mel2hz(np.linspace(hz2mel(frange[0]),
                                   hz2mel(frange[1]),
                                   nbands + 2))
        FB = np.zeros((nbands, len(fbin)))
        for b in range(nbands):
            lo, ce, hi = edges[b], edges[b + 1], edges[b + 2]
            FB[b] = np.clip(np.minimum(
                (fbin - lo) / (ce - lo),
                (hi - fbin) / (hi - ce)), 0, None)
            if fbnorm == "bandwidth":
                FB[b] /= (hi - lo)
            elif fbnorm == "area":
                df = fbin[1] - fbin[0] if len(fbin) > 1 else 1.0
                area = FB[b].sum() * df
                if area > 0:
                    FB[b] /= area
        return FB, edges[1:-1]

    def b_mel(it, a):
        name = "melSpectrogram"
        if len(a) < 2:
            err(name, "melSpectrogram(audioIn,fs) دو ورودی می‌خواهد")
        sig = channels(name, a[0], "audioIn")
        fs = pos_scalar(name, a[1], "fs")
        opts = name_value(name, list(a[2:]), [
            "Window", "WindowLength", "OverlapLength",
            "FFTLength", "NumBands", "FrequencyRange",
            "SpectrumType", "WindowNormalization",
            "FilterBankNormalization"])
        if "Window" in opts and "WindowLength" in opts:
            err(name, "Window و WindowLength با هم نمی‌آیند")
        if "Window" in opts:
            win = window_vec(name, opts["Window"])
        elif "WindowLength" in opts:
            win = hamming_periodic(int_scalar(
                name, opts["WindowLength"], "WindowLength",
                lo=1))
        else:
            win = hamming_periodic(
                max(1, int(round(fs * 0.03))))
        overlap = int_scalar(name, opts["OverlapLength"],
                             "OverlapLength", lo=0) \
            if "OverlapLength" in opts \
            else int(round(fs * 0.02))
        fftlen = int_scalar(name, opts["FFTLength"],
                            "FFTLength", lo=1) \
            if "FFTLength" in opts else len(win)
        if fftlen < len(win):
            err(name, "FFTLength از طول پنجره کوچک‌تر نیست")
        nbands = int_scalar(name, opts.get("NumBands", 32),
                            "NumBands", lo=1) \
            if "NumBands" in opts else 32
        frange = range_pair(name, opts["FrequencyRange"],
                            "FrequencyRange", hi_max=fs / 2) \
            if "FrequencyRange" in opts else (0.0, fs / 2)
        stype = text_opt(name, opts.get("SpectrumType",
                                        "power"),
                         "SpectrumType",
                         ["power", "magnitude"])
        wnorm = bool_scalar(
            name, opts["WindowNormalization"],
            "WindowNormalization") \
            if "WindowNormalization" in opts else True
        fbnorm = text_opt(
            name, opts.get("FilterBankNormalization",
                           "bandwidth"),
            "FilterBankNormalization",
            ["bandwidth", "area", "none"])
        starts = frame_starts(name, sig.shape[0], len(win),
                              overlap)
        nb = fftlen // 2 + 1
        fbin = np.arange(nb) * fs / fftlen
        FB, centers = mel_filterbank(nbands, frange, fbin,
                                     fbnorm)
        outs = []
        for ch in range(sig.shape[1]):
            frames = np.array([
                sig[s:s + len(win), ch] * win for s in starts])
            X = np.fft.fft(frames, fftlen, axis=1)[:, :nb]
            mag = np.abs(X)
            if wnorm:
                mag = mag / win.sum()
            spec = mag ** 2 if stype == "power" else mag
            outs.append((FB @ spec.T))
        S = np.stack(outs, axis=2)
        if S.shape[2] == 1:
            S = S[:, :, 0]
        T = np.array([(s + (len(win) - 1) / 2) / fs
                      for s in starts]).reshape(1, -1)
        return multi_out(it, [S, centers.reshape(1, -1), T])

    # ---------- harmonicRatio ----------

    def hr_frame(s, fs):
        maxlag = min(len(s) - 1, int(round(0.04 * fs)))
        if maxlag < 1 or not np.any(s):
            return 0.0
        r = np.zeros(maxlag + 1)
        for lag in range(maxlag + 1):
            u, v = s[:len(s) - lag], s[lag:]
            den = math.sqrt(float(u @ u) * float(v @ v))
            r[lag] = float(u @ v) / den if den > 0 else 0.0
        below = np.nonzero(r[1:] <= 0)[0]
        m0 = int(below[0]) + 1 if len(below) else 1
        if m0 >= len(r):
            return 0.0
        lag = m0 + int(np.argmax(r[m0:]))
        val = r[lag]
        if 0 < lag < len(r) - 1:
            aa, bb, cc = r[lag - 1], r[lag], r[lag + 1]
            den = aa - 2 * bb + cc
            if den != 0:
                d = 0.5 * (aa - cc) / den
                val = bb - 0.25 * (aa - cc) * d
        return float(min(max(val, 0.0), 1.0))

    def b_harmonic(it, a):
        name = "harmonicRatio"
        if len(a) < 2:
            err(name, "harmonicRatio(audioIn,fs) دو ورودی می‌خواهد")
        sig = channels(name, a[0], "audioIn")
        fs = pos_scalar(name, a[1], "fs")
        opts = name_value(name, list(a[2:]),
                          ["Window", "OverlapLength"])
        win = window_vec(name, opts["Window"]) \
            if "Window" in opts else hamming_periodic(
                max(1, int(round(fs * 0.03))))
        overlap = int_scalar(name, opts["OverlapLength"],
                             "OverlapLength", lo=0) \
            if "OverlapLength" in opts \
            else int(round(fs * 0.02))
        starts = frame_starts(name, sig.shape[0], len(win),
                              overlap)
        out = np.array([[hr_frame(sig[s:s + len(win), ch]
                                  * win, fs)
                         for ch in range(sig.shape[1])]
                        for s in starts])
        return out

    # ---------- pitch ----------

    def parabolic(y, i):
        if i <= 0 or i >= len(y) - 1:
            return float(i), float(y[i])
        aa, bb, cc = y[i - 1], y[i], y[i + 1]
        den = aa - 2 * bb + cc
        if den == 0:
            return float(i), float(bb)
        d = 0.5 * (aa - cc) / den
        return i + d, bb - 0.25 * (aa - cc) * d

    def pitch_frame(x, fs, method, lo, hi):
        x = x - x.mean()
        if not np.any(x):
            return float(lo)
        lag_lo = max(1, int(math.ceil(fs / hi)))
        lag_hi = min(len(x) - 1, int(math.floor(fs / lo)))
        if method in ("NCF", "PEF"):
            if lag_hi <= lag_lo:
                err("pitch", "WindowLength برای Range کوتاه است")
            if method == "NCF":
                score = np.zeros(lag_hi + 1)
                for lag in range(1, lag_hi + 1):
                    u, v = x[:-lag], x[lag:]
                    den = math.sqrt(float(u @ u)
                                    * float(v @ v))
                    score[lag] = float(u @ v) / den \
                        if den > 0 else 0.0
                seg = score[lag_lo:lag_hi + 1]
                thresh = 0.9 * seg.max()
                peaks = [i for i in range(len(seg))
                         if seg[i] >= thresh
                         and (i == 0 or seg[i] >= seg[i - 1])
                         and (i == len(seg) - 1
                              or seg[i] >= seg[i + 1])]
                i = peaks[0] if peaks else int(np.argmax(seg))
                lag, _ = parabolic(score, lag_lo + i)
                return fs / lag
            # PEF approximation: normalized difference
            # function (pitch-estimation-filter family)
            d = np.zeros(lag_hi + 1)
            for lag in range(1, lag_hi + 1):
                diff = x[:-lag] - x[lag:]
                d[lag] = float(diff @ diff) / max(
                    float(x[:-lag] @ x[:-lag])
                    + float(x[lag:] @ x[lag:]), 1e-30)
            seg = d[lag_lo:lag_hi + 1]
            thresh = max(0.1, 1.5 * seg.min())
            dips = [i for i in range(len(seg))
                    if seg[i] <= thresh
                    and (i == 0 or seg[i] <= seg[i - 1])
                    and (i == len(seg) - 1
                         or seg[i] <= seg[i + 1])]
            i = dips[0] if dips else int(np.argmin(seg))
            lag, _ = parabolic(-d, lag_lo + i)
            return fs / lag
        # spectral methods on a zero-padded magnitude spectrum
        nfft = 1
        while nfft < 4 * len(x):
            nfft *= 2
        win = 0.5 - 0.5 * np.cos(
            2 * np.pi * np.arange(len(x)) / len(x))
        if method == "CEP":
            spec = np.fft.rfft(x * win, nfft)
            mag = np.abs(spec)
            cep = np.fft.irfft(
                np.log(np.maximum(mag, 0.01 * mag.max())),
                               nfft)
            if lag_hi <= lag_lo:
                err("pitch", "WindowLength برای Range کوتاه است")
            seg = cep[lag_lo:lag_hi + 1]
            lag, _ = parabolic(cep, lag_lo + int(
                np.argmax(seg)))
            return fs / lag
        mag = np.abs(np.fft.rfft(x * win, nfft))
        freqs = np.arange(len(mag)) * fs / nfft

        def mag_at(f):
            return float(np.interp(f, freqs, mag))

        cand = np.arange(math.ceil(lo), math.floor(hi) + 1,
                         dtype=float)
        scores = np.zeros(len(cand))
        for i, f0 in enumerate(cand):
            harm = [k * f0 for k in range(1, 9)
                    if k * f0 < fs / 2]
            if method == "LHS":
                floor = 0.01 * float(mag.max())
                scores[i] = sum(
                    math.log(max(mag_at(f), floor)) / k
                    for k, f in enumerate(harm, 1))
            else:  # SRH approximation
                sub = [(k - 0.5) * f0 for k in range(1, 9)
                       if (k - 0.5) * f0 < fs / 2]
                scores[i] = sum(mag_at(f) / k for k, f
                                in enumerate(harm, 1)) \
                    - sum(mag_at(f) / k for k, f
                          in enumerate(sub, 1))
        i = int(np.argmax(scores))
        f0, _ = parabolic(scores, i)
        return float(cand[0] + f0)

    def b_pitch(it, a):
        name = "pitch"
        if len(a) < 2:
            err(name, "pitch(audioIn,fs) دو ورودی می‌خواهد")
        sig = channels(name, a[0], "audioIn")
        fs = pos_scalar(name, a[1], "fs")
        opts = name_value(name, list(a[2:]), [
            "Method", "Range", "WindowLength",
            "OverlapLength", "MedianFilterLength"])
        method = text_opt(name, opts.get("Method", "NCF"),
                          "Method",
                          ["NCF", "PEF", "CEP", "LHS", "SRH"])
        lo, hi = range_pair(name, opts["Range"], "Range") \
            if "Range" in opts else (50.0, 400.0)
        if fs < 2 * hi:
            err(name, "fs دست‌کم دو برابر کران بالای Range است")
        winlen = int_scalar(name, opts["WindowLength"],
                            "WindowLength", lo=1) \
            if "WindowLength" in opts \
            else int(round(0.052 * fs))
        if winlen > min(sig.shape[0], 192000):
            err(name, "WindowLength در بازهٔ "
                "[1, min(size(audioIn,1),192000)] است")
        overlap = int_scalar(name, opts["OverlapLength"],
                             "OverlapLength") \
            if "OverlapLength" in opts \
            else winlen - int(round(0.01 * fs))
        if overlap >= winlen:
            err(name, "OverlapLength از WindowLength کوچک‌تر است")
        med = int_scalar(name, opts["MedianFilterLength"],
                         "MedianFilterLength", lo=1) \
            if "MedianFilterLength" in opts else 1
        hop = winlen - overlap
        starts = list(range(0, sig.shape[0] - winlen + 1,
                            hop))
        if not starts:
            err(name, "سیگنال از WindowLength کوتاه‌تر است")
        f0 = np.array([[pitch_frame(
            sig[s:s + winlen, ch], fs, method, lo, hi)
            for ch in range(sig.shape[1])] for s in starts])
        if med > 1:
            half = med // 2
            sm = np.zeros_like(f0)
            for t in range(len(f0)):
                lo_i = max(0, t - half)
                hi_i = min(len(f0), t + half + 1)
                sm[t] = np.median(f0[lo_i:hi_i], axis=0)
            f0 = sm
        loc = np.array([[s + winlen] * sig.shape[1]
                        for s in starts], dtype=float)
        return multi_out(it, [f0, loc])

    # ---------- zerocrossrate ----------

    def b_zcr(it, a):
        name = "zerocrossrate"
        if len(a) < 1:
            err(name, "zerocrossrate(x) یک ورودی می‌خواهد")
        if is_struct(a[0]) or text_of(a[0]) is not None:
            err(name, "ورودی timetable در این خانه نیست")
        sig = channels(name, a[0], "x")
        opts = name_value(name, list(a[1:]), [
            "InitialState", "Method", "WindowLength",
            "OverlapLength", "Level", "Threshold",
            "TransitionEdge", "ZeroPositive"])
        method = text_opt(name, opts.get("Method",
                                         "difference"),
                          "Method",
                          ["difference", "comparison"])
        winlen = int_scalar(name, opts["WindowLength"],
                            "WindowLength", lo=1) \
            if "WindowLength" in opts else sig.shape[0]
        if winlen > sig.shape[0]:
            err(name, "WindowLength از طول سیگنال بزرگ‌تر نیست")
        overlap = int_scalar(name, opts["OverlapLength"],
                             "OverlapLength", lo=0) \
            if "OverlapLength" in opts else 0
        if overlap >= winlen:
            err(name, "OverlapLength از WindowLength کوچک‌تر است")
        level = scalar_num(name, opts["Level"], "Level") \
            if "Level" in opts else 0.0
        thresh = scalar_num(name, opts["Threshold"],
                            "Threshold") \
            if "Threshold" in opts else 0.0
        if thresh < 0:
            err(name, "Threshold نامنفی است")
        edge = text_opt(name, opts.get("TransitionEdge",
                                       "both"),
                        "TransitionEdge",
                        ["both", "rising", "falling"])
        zpos = bool_scalar(name, opts["ZeroPositive"],
                           "ZeroPositive") \
            if "ZeroPositive" in opts else False
        init = np.zeros(sig.shape[1])
        if "InitialState" in opts:
            iv = num(name, opts["InitialState"],
                     "InitialState").ravel()
            if iv.size == 1:
                init[:] = iv[0]
            elif iv.size == sig.shape[1]:
                init = iv.copy()
            else:
                err(name, "InitialState به شمار کانال‌هاست")
        hop = winlen - overlap
        starts = list(range(0, sig.shape[0] - winlen + 1,
                            hop))

        def sgn(v):
            if zpos:
                return 1.0 if v >= 0 else -1.0
            return float(np.sign(v))

        rate = np.zeros((len(starts), sig.shape[1]))
        count = np.zeros_like(rate)
        idx = np.zeros((len(starts), winlen, sig.shape[1]))
        for ch in range(sig.shape[1]):
            prev_state = init[ch]
            for ti, s0 in enumerate(starts):
                seg = sig[s0:s0 + winlen, ch] - level
                seg = np.where(np.abs(seg) <= thresh, 0.0,
                               seg)
                marks = np.zeros(winlen)
                weight = 0.0
                prev = prev_state
                for i, v in enumerate(seg):
                    ds = sgn(v) - sgn(prev)
                    if method == "difference":
                        hit = ds != 0
                        w = abs(ds) / 2.0
                    else:
                        if zpos:
                            hit = (prev < 0 <= v) or \
                                (prev >= 0 > v)
                        else:
                            hit = (prev < 0 < v) or \
                                (prev > 0 > v)
                        w = 1.0
                    if hit:
                        rising = ds > 0
                        if edge == "both" or \
                                (edge == "rising" and rising) \
                                or (edge == "falling"
                                    and not rising):
                            marks[i] = 1
                            weight += w
                    prev = v
                idx[ti, :, ch] = marks
                count[ti, ch] = marks.sum()
                rate[ti, ch] = weight / winlen
                prev_state = sig[s0 + hop - 1, ch] - level
                if abs(prev_state) <= thresh:
                    prev_state = 0.0
        if winlen == sig.shape[0]:
            rate = rate.reshape(1, -1)
            count = count.reshape(1, -1)
        return multi_out(it, [rate, count, idx])

    # ---------- audioFeatureExtractor ----------

    FEATURES = (
        "linearSpectrum melSpectrum barkSpectrum erbSpectrum "
        "mfcc mfccDelta mfccDeltaDelta gtcc gtccDelta "
        "gtccDeltaDelta spectralCentroid spectralCrest "
        "spectralDecrease spectralEntropy spectralFlatness "
        "spectralFlux spectralKurtosis spectralRolloffPoint "
        "spectralSkewness spectralSlope spectralSpread pitch "
        "harmonicRatio zerocrossrate shortTimeEnergy").split()
    SETTABLE = ("linearSpectrum melSpectrum barkSpectrum "
                "erbSpectrum mfcc gtcc spectralFlux "
                "spectralRolloffPoint pitch "
                "zerocrossrate").split()

    def hz2erb(f):
        return 21.4 * math.log10(1 + 0.00437 * f)

    def default_params(feature, sr):
        fr = np.array([[0.0, sr / 2]])
        if feature == "linearSpectrum":
            return {"FrequencyRange": fr,
                    "SpectrumType": "power",
                    "WindowNormalization": scal(1),
                    "ApplyLog": scal(0)}
        if feature in ("melSpectrum", "barkSpectrum",
                       "erbSpectrum"):
            d = {"NumBands": scal(32), "FrequencyRange": fr,
                 "FilterBankNormalization": "bandwidth",
                 "WindowNormalization": scal(1),
                 "SpectrumType": "power",
                 "FilterBankDesignDomain": "linear",
                 "ApplyLog": scal(0)}
            if feature == "erbSpectrum":
                d["NumBands"] = scal(math.ceil(
                    hz2erb(sr / 2) - hz2erb(0)))
            if feature == "melSpectrum":
                d["MelStyle"] = "oshaughnessy"
            return d
        if feature in ("mfcc", "gtcc"):
            return {"NumCoeffs": scal(13),
                    "DeltaWindowLength": scal(9),
                    "Rectification": "log"}
        if feature == "spectralFlux":
            return {"NormType": scal(2)}
        if feature == "spectralRolloffPoint":
            return {"Threshold": scal(0.95)}
        if feature == "pitch":
            return {"Method": "NCF",
                    "Range": np.array([[50.0, 400.0]]),
                    "MedianFilterLength": scal(1)}
        if feature == "zerocrossrate":
            return {"Method": "difference", "Level": scal(0),
                    "Threshold": scal(0),
                    "TransitionEdge": "both",
                    "ZeroPositive": scal(0)}
        return {}

    def afe_fields(name, v):
        if not is_struct(v):
            err(name, "ورودی audioFeatureExtractor است")
        d = v.data[0][0]
        if "Window" not in d or "SampleRate" not in d \
                or "mfcc" not in d:
            err(name, "ورودی audioFeatureExtractor است")
        return d

    def afe_explicit(d):
        ep = d.get("ExtractorParameters")
        if is_struct(ep):
            return {k: dict(val.data[0][0])
                    for k, val in ep.data[0][0].items()
                    if is_struct(val)}
        return {}

    def afe_effective_params(d, feature):
        sr = float(np.asarray(d["SampleRate"]).ravel()[0])
        p = default_params(feature, sr)
        p.update(afe_explicit(d).get(feature, {}))
        return p

    def afe_feature_length(d, feature):
        sr = float(np.asarray(d["SampleRate"]).ravel()[0])
        win = np.asarray(d["Window"], dtype=float)
        fft = d.get("FFTLength")
        fftlen = int(np.asarray(fft).ravel()[0]) \
            if fft is not None and np.asarray(fft).size \
            else win.size
        if feature == "linearSpectrum":
            p = afe_effective_params(d, feature)
            fr = np.asarray(p["FrequencyRange"]).ravel()
            freqs = np.arange(fftlen // 2 + 1) * sr / fftlen
            return int(np.sum((freqs >= fr[0])
                              & (freqs <= fr[1])))
        if feature in ("melSpectrum", "barkSpectrum",
                       "erbSpectrum"):
            p = afe_effective_params(d, feature)
            return int(np.asarray(p["NumBands"]).ravel()[0])
        if feature in ("mfcc", "mfccDelta", "mfccDeltaDelta"):
            p = afe_effective_params(d, "mfcc")
            return int(np.asarray(p["NumCoeffs"]).ravel()[0])
        if feature in ("gtcc", "gtccDelta", "gtccDeltaDelta"):
            p = afe_effective_params(d, "gtcc")
            return int(np.asarray(p["NumCoeffs"]).ravel()[0])
        return 1

    def afe_enabled(d, feature):
        v = d.get(feature)
        return v is not None and bool(
            np.asarray(v).ravel()[0])

    def afe_total_length(d):
        return sum(afe_feature_length(d, f) for f in FEATURES
                   if afe_enabled(d, f))

    def validate_param(name, feature, key, value):
        """Return stored representation or raise."""
        p = default_params(feature, 44100)
        if key not in p:
            err(name, f"پارامتر '{key}' برای {feature} نیست؛ "
                "پارامترها: " + "، ".join(p))
        if key in ("NumBands", "NumCoeffs"):
            return scal(int_scalar(name, value, key, lo=1))
        if key == "DeltaWindowLength":
            v = int_scalar(name, value, key, lo=3)
            if v % 2 == 0:
                err(name, "DeltaWindowLength فرد و بزرگ‌تر از 2 است")
            return scal(v)
        if key == "FrequencyRange":
            lo, hi = range_pair(name, value, key)
            return np.array([[lo, hi]])
        if key == "Range":
            lo, hi = range_pair(name, value, key)
            return np.array([[lo, hi]])
        if key == "SpectrumType":
            return text_opt(name, value, key,
                            ["power", "magnitude"])
        if key == "FilterBankNormalization":
            return text_opt(name, value, key,
                            ["bandwidth", "area", "none"])
        if key == "FilterBankDesignDomain":
            return text_opt(name, value, key,
                            ["linear", "warped"])
        if key == "MelStyle":
            return text_opt(name, value, key,
                            ["oshaughnessy", "slaney"])
        if key == "Rectification":
            return text_opt(name, value, key,
                            ["log", "cubic-root"])
        if key in ("WindowNormalization", "ApplyLog",
                   "ZeroPositive"):
            return scal(1 if bool_scalar(name, value, key)
                        else 0)
        if key == "NormType":
            v = int_scalar(name, value, key)
            if v not in (1, 2):
                err(name, "NormType برابر 1 یا 2 است")
            return scal(v)
        if key == "Threshold" and feature == \
                "spectralRolloffPoint":
            v = scalar_num(name, value, key)
            if not 0 < v < 1:
                err(name, "Threshold میان 0 و 1 است")
            return scal(v)
        if key == "Method" and feature == "pitch":
            return text_opt(name, value, key,
                            ["NCF", "PEF", "CEP", "LHS",
                             "SRH"])
        if key == "Method":
            return text_opt(name, value, key,
                            ["difference", "comparison"])
        if key == "MedianFilterLength":
            return scal(int_scalar(name, value, key, lo=1))
        if key == "TransitionEdge":
            return text_opt(name, value, key,
                            ["both", "rising", "falling"])
        return scal(scalar_num(name, value, key))

    def b_afe(it, a):
        name = "audioFeatureExtractor"
        opts = name_value(name, list(a), [
            "Window", "OverlapLength", "FFTLength",
            "SampleRate", "SpectralDescriptorInput"]
            + FEATURES)
        d = {}
        d["Window"] = window_vec(name, opts["Window"]) \
            .reshape(-1, 1) if "Window" in opts \
            else hamming_periodic(1024).reshape(-1, 1)
        d["OverlapLength"] = scal(int_scalar(
            name, opts["OverlapLength"], "OverlapLength",
            lo=0)) if "OverlapLength" in opts else scal(512)
        if float(d["OverlapLength"][0, 0]) >= \
                d["Window"].size:
            err(name, "OverlapLength در بازهٔ "
                "[0, numel(Window)) است")
        if "FFTLength" in opts:
            fv = opts["FFTLength"]
            if isinstance(fv, np.ndarray) and fv.size == 0:
                d["FFTLength"] = np.empty((0, 0))
            else:
                d["FFTLength"] = scal(int_scalar(
                    name, fv, "FFTLength", lo=1))
        else:
            d["FFTLength"] = np.empty((0, 0))
        d["SampleRate"] = scal(pos_scalar(
            name, opts["SampleRate"], "SampleRate")) \
            if "SampleRate" in opts else scal(44100)
        d["SpectralDescriptorInput"] = text_opt(
            name, opts.get("SpectralDescriptorInput",
                           "linearSpectrum"),
            "SpectralDescriptorInput",
            ["linearSpectrum", "melSpectrum", "barkSpectrum",
             "erbSpectrum"])
        for f in FEATURES:
            on = bool_scalar(name, opts[f], f) \
                if f in opts else False
            d[f] = np.array([[on]])
        d["ExtractorParameters"] = struct_of({})
        d["FeatureVectorLength"] = scal(afe_total_length(d))
        # documented property order first
        order = (["Window", "OverlapLength", "SampleRate",
                  "FFTLength", "SpectralDescriptorInput",
                  "FeatureVectorLength"] + FEATURES
                 + ["ExtractorParameters"])
        return struct_of({k: d[k] for k in order})

    def b_info(it, a):
        name = "info"
        if len(a) < 1 or len(a) > 2:
            err(name, "info(aFE) یا info(aFE,'all')")
        d = afe_fields(name, a[0])
        all_flag = False
        if len(a) == 2:
            t = text_of(a[1])
            if t is None or t.strip().lower() != "all":
                err(name, "آرگومان دوم info برابر 'all' است")
            all_flag = True
        idx = {}
        pos = 1
        for f in FEATURES:
            if afe_enabled(d, f):
                ln = afe_feature_length(d, f)
                idx[f] = np.arange(
                    pos, pos + ln, dtype=float).reshape(1, -1)
                pos += ln
            elif all_flag:
                idx[f] = np.empty((1, 0))
        params = {}
        for f in SETTABLE:
            if all_flag or afe_enabled(d, f):
                params[f] = struct_of(
                    afe_effective_params(d, f))
        return multi_out(it, [struct_of(idx),
                              struct_of(params)])

    def b_set_params(it, a):
        name = "setExtractorParameters"
        if len(a) < 2:
            err(name, "setExtractorParameters(aFE,feature,...)")
        d = dict(afe_fields(name, a[0]))
        rest = list(a[1:])
        updates = {}
        # form: setExtractorParameters(aFE, feature=params)
        # reaches here as name-value pairs naming features
        if text_of(rest[0]) is not None and \
                text_of(rest[0]).strip() in FEATURES and \
                len(rest) >= 2 and is_struct(rest[1]):
            updates[text_of(rest[0]).strip()] = rest[1]
            rest = rest[2:]
            while rest:
                if len(rest) < 2 or text_of(rest[0]) is None \
                        or text_of(rest[0]).strip() \
                        not in FEATURES \
                        or not is_struct(rest[1]):
                    err(name, "جفت ویژگی-ساختار پارامترها")
                updates[text_of(rest[0]).strip()] = rest[1]
                rest = rest[2:]
        else:
            feat = text_of(rest[0])
            if feat is None or feat.strip() not in FEATURES:
                err(name, "نام ویژگی شناخته نیست")
            feat = feat.strip()
            rest = rest[1:]
            if not rest:
                updates[feat] = None  # reset to defaults
            elif len(rest) == 1 and is_struct(rest[0]):
                updates[feat] = rest[0]
            else:
                allowed = list(default_params(feat, 44100))
                if not allowed:
                    err(name, f"{feat} پارامتر تنظیم‌پذیر ندارد")
                opts = name_value(name, rest, allowed)
                updates[feat] = opts
        explicit = afe_explicit(d)
        for feat, val in updates.items():
            if feat not in SETTABLE:
                err(name, f"{feat} پارامتر تنظیم‌پذیر ندارد")
            if val is None:
                explicit.pop(feat, None)
                continue
            if is_struct(val):
                pairs = val.data[0][0]
            else:
                pairs = val
            cur = dict(explicit.get(feat, {}))
            for k, v in pairs.items():
                cur[k] = validate_param(name, feat, k, v)
            explicit[feat] = cur
        d["ExtractorParameters"] = struct_of(
            {k: struct_of(v) for k, v in explicit.items()})
        d["FeatureVectorLength"] = scal(afe_total_length(d))
        return struct_of(d)

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    spec_help = {
        "spectralCentroid": ("مرکز طیفی بر حسب Hz",
                             "[centroid]"),
        "spectralCrest": ("crest طیفی؛ خروجی دوم و سوم قله و "
                          "میانگین طیفی", "[crest,peak,mean]"),
        "spectralDecrease": ("کاهش طیفی", "[decrease]"),
        "spectralEntropy": ("آنتروپی طیفی نرمال‌شده",
                            "[entropy]"),
        "spectralFlatness": ("تختگی طیفی", "[flatness]"),
        "spectralFlux": ("شار طیفی؛ خروجی دوم حالت پایانی",
                         "[flux,finalState]"),
        "spectralKurtosis": ("کشیدگی طیفی؛ خروجی دوم و سوم "
                             "پخش و مرکز",
                             "[kurtosis,spread,centroid]"),
        "spectralRolloffPoint": ("نقطهٔ rolloff بر حسب Hz با "
                                 "گزینهٔ Threshold",
                                 "[rolloffPoint]"),
        "spectralSkewness": ("چولگی طیفی؛ خروجی دوم و سوم "
                             "پخش و مرکز",
                             "[skewness,spread,centroid]"),
        "spectralSlope": ("شیب طیفی", "[slope]"),
        "spectralSpread": ("پخش طیفی بر حسب Hz؛ خروجی دوم مرکز",
                           "[spread,centroid]"),
    }
    for nm, (desc, sig) in spec_help.items():
        arity = 3 if nm in ("spectralCrest",
                            "spectralKurtosis",
                            "spectralSkewness") else \
            2 if nm in ("spectralSpread", "spectralFlux") \
            else 1
        add(nm, make_descriptor(nm),
            f"{sig} = {nm}(x,f,Name,Value)\n{desc}. اگر f "
            "اسکالر باشد x سیگنال زمانی با نرخ f است و "
            "گزینه‌های Window و OverlapLength و FFTLength و "
            "Range و SpectrumType ('power' پیش‌فرض یا "
            "'magnitude') به کار می‌روند؛ اگر f بردار باشد x "
            "طیف با بسامدهای f است. پیش‌فرض پنجره "
            "rectwin(round(0.03*f)) و هم‌پوشانی "
            "round(0.02*f) است.\n"
            f"مثال: v = {nm}(sin(2*pi*440*(0:7999)'/8000),8000)",
            (-1, arity))
    add("melSpectrogram", b_mel,
        "[S,F,T] = melSpectrogram(audioIn,fs,Name,Value)\n"
        "طیف‌نگار مل: S باند در قاب در کانال، F بسامدهای مرکز "
        "باندها و T مرکز قاب‌ها بر حسب ثانیه. گزینه‌ها: Window "
        "(پیش‌فرض hamming(round(0.03*fs),'periodic')) و "
        "OverlapLength (پیش‌فرض round(0.02*fs)) و FFTLength و "
        "NumBands (پیش‌فرض 32) و FrequencyRange و "
        "SpectrumType ('power' پیش‌فرض) و WindowNormalization "
        "(پیش‌فرض true) و FilterBankNormalization "
        "('bandwidth' پیش‌فرض یا 'area' یا 'none').\n"
        "مثال: S = melSpectrogram(sin(2*pi*440*(0:7999)'/8000),8000)",
        (-1, 3))
    add("pitch", b_pitch,
        "[f0,loc] = pitch(audioIn,fs,Name,Value)\n"
        "بسامد پایه بر حسب Hz در هر قاب و loc آخرین نمونهٔ "
        "قاب. گزینه‌ها: Method ('NCF' پیش‌فرض یا 'PEF' یا "
        "'CEP' یا 'LHS' یا 'SRH') و Range (پیش‌فرض [50 400]) "
        "و WindowLength (پیش‌فرض 52 ms) و OverlapLength "
        "(پیش‌فرض گام 10 ms) و MedianFilterLength (پیش‌فرض 1).\n"
        "مثال: f0 = pitch(sin(2*pi*220*(0:15999)'/16000),16000)",
        (-1, 2))
    add("harmonicRatio", b_harmonic,
        "hr = harmonicRatio(audioIn,fs,Name,Value)\n"
        "نسبت هارمونیک در بازهٔ [0,1] از بیشینهٔ خودهمبستگی "
        "نرمال‌شده پس از نخستین گذر صفر تا تأخیر 40 ms با "
        "درون‌یابی سهموی. پیش‌فرض پنجره "
        "hamming(round(0.03*fs),'periodic') و هم‌پوشانی "
        "round(0.02*fs) است.\n"
        "مثال: hr = harmonicRatio(sin(2*pi*220*(0:15999)'/16000),16000)",
        (-1, 1))
    add("zerocrossrate", b_zcr,
        "[rate,count,indices] = zerocrossrate(x,Name,Value)\n"
        "نرخ گذر از صفر: گزینه‌ها Method ('difference' "
        "پیش‌فرض یا 'comparison') و WindowLength (پیش‌فرض طول "
        "سیگنال) و OverlapLength و Level و Threshold و "
        "TransitionEdge ('both' پیش‌فرض) و ZeroPositive و "
        "InitialState. rate سطری است وقتی پنجره کل سیگنال "
        "باشد و indices منطقی قاب در پنجره در کانال است.\n"
        "مثال: r = zerocrossrate([1;-1;1;-1])",
        (-1, 3))
    add("audioFeatureExtractor", b_afe,
        "aFE = audioFeatureExtractor(Name,Value)\n"
        "استخراج‌گر ویژگی صوتی به صورت ساختار: Window "
        "(پیش‌فرض hamming(1024,'periodic')) و OverlapLength "
        "(512) و SampleRate (44100) و FFTLength ([]) و "
        "SpectralDescriptorInput ('linearSpectrum') و "
        "FeatureVectorLength و ویژگی‌های منطقی از "
        "linearSpectrum تا shortTimeEnergy (همه پیش‌فرض "
        "false). نگاشت ستون‌ها با info و پارامترها با "
        "setExtractorParameters است؛ extract روی این ساختار "
        "در این خانه نیست.\n"
        "مثال: aFE = audioFeatureExtractor('SampleRate',16000,'mfcc',true)",
        (-1, 1))
    add("info", b_info,
        "[idx,params] = info(aFE) یا info(aFE,'all')\n"
        "نگاشت ویژگی‌های audioFeatureExtractor به ستون‌های "
        "خروجی و پارامترهای تنظیم‌پذیر هر ویژگی؛ با 'all' "
        "همهٔ ویژگی‌ها می‌آیند و خاموش‌ها تهی‌اند.\n"
        "مثال: aFE = audioFeatureExtractor('mfcc',true); idx = info(aFE)",
        (-1, 2))
    add("setExtractorParameters", b_set_params,
        "aFE = setExtractorParameters(aFE,feature,Name,Value)\n"
        "پارامترهای یک ویژگی audioFeatureExtractor را "
        "می‌نشاند و ساختار تازه برمی‌گرداند؛ بی پارامتر یعنی "
        "بازگشت به پیش‌فرض و ساختار پارامتر نیز پذیرفته است.\n"
        "مثال: aFE = audioFeatureExtractor('pitch',true); "
        "aFE = setExtractorParameters(aFE,'pitch','Method','SRH')",
        (-1, 1))
    return S
