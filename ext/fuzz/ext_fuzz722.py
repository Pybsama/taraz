"""گام ۷۲۲ — ماندهٔ SerDes Toolbox (لاین ۲).

RF Toolbox در گام‌های ۴۳۰ و ۵۱۸ بسته شده بود، پس ماندهٔ
SerDes برگزیده شد؛ نام SerDes و Mixed-Signal در
PHASES-fa.md و fuzz*-fa.md فقط اشارهٔ گام ۶۸۶ بود و هیچ
گام فازینگی نداشت. غیبت هر ۲۴ نام زیر پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۵۶۸۹ و با لاین‌های موازی در حرکت؛ افزودهٔ این فایل دقیقاً
۲۴ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
SerDes Toolbox خوانده شد: هفت تبدیل پاسخ
(impulse2step و impulse2pulse و step2impulse و
pulse2impulse و pulse2wave با کانولوشن دایره‌ای مستند و
wave2pulse و pulse2pda)، optPulseMetric با الگوریتم و
فیلدهای مستند مثال رسمی (COM=20log10(Signal/Noise))،
prbs با LFSR و خروجی‌های pattern و seed و tapPosition،
چهار سازندهٔ eyeMask مستند، و یازده تابع jitter و
timingError و timeIntervalError با تعریف‌های مستند
صفحهٔ jitter (TJ از خود دنبالهٔ خطای زمانی، DCD اختلاف
میانگین زوج و فرد، DDJ کانولوشن ISI و DCD، DJ افزودن
SJ، RJ مانده). نام‌هایی که پیش‌فرض یا قرارداد عددی‌شان
از سند رسمی قطعی درنمی‌آمد ساخته نشدند و در
fuzz722-fa.md ردشده شمرده شدند. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای
افزوده نشد.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "SerDes Toolbox"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or a.size == 0:
            err(name, f"{what} ماتریس ستونی ناتهی باشد")
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def vec(name, v, what="بردار"):
        a = mat(name, v, what)
        if min(a.shape) != 1:
            err(name, f"{what} بردار باشد")
        return a.ravel()

    def scalar(name, v, what, positive=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        x = float(a.ravel()[0])
        if positive and not x > 0:
            err(name, f"{what} مثبت باشد، {x} آمد")
        return x

    def int_pos(name, v, what):
        x = scalar(name, v, what, positive=True)
        if x != int(x):
            err(name, f"{what} عدد صحیح مثبت باشد")
        return int(x)

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def col(x):
        return np.asarray(x, dtype=float).reshape(-1, 1)

    def row(x):
        return np.asarray(x, dtype=float).reshape(1, -1)

    # ---------- response conversions ----------
    def impulse2step(it, a):
        need("impulse2step", a, 2, 2)
        I = mat("impulse2step", a[0], "I")
        dt = scalar("impulse2step", a[1], "dt", positive=True)
        return np.cumsum(I, axis=0) * dt

    def step2impulse(it, a):
        need("step2impulse", a, 2, 2)
        S = mat("step2impulse", a[0], "S")
        dt = scalar("step2impulse", a[1], "dt", positive=True)
        if S.shape[0] < 2:
            err("step2impulse", "S دست‌کم دو سطر داشته باشد")
        # documented: rows(I) = rows(S)-1
        return np.diff(S, axis=0) / dt

    def impulse2pulse(it, a):
        need("impulse2pulse", a, 3, 3)
        I = mat("impulse2pulse", a[0], "I")
        N = int_pos("impulse2pulse", a[1], "N")
        dt = scalar("impulse2pulse", a[2], "dt", positive=True)
        S = np.cumsum(I, axis=0) * dt
        P = S.copy()
        if N < S.shape[0]:
            P[N:] = S[N:] - S[:-N]
        return P

    def pulse2impulse(it, a):
        need("pulse2impulse", a, 3, 3)
        P = mat("pulse2impulse", a[0], "P")
        N = int_pos("pulse2impulse", a[1], "N")
        dt = scalar("pulse2impulse", a[2], "dt", positive=True)
        # P(t)=S(t)-S(t-T): rebuild S phase by phase, then
        # differentiate (documented derivative, zero delay)
        S = np.zeros_like(P)
        for r in range(min(N, P.shape[0])):
            S[r::N] = np.cumsum(P[r::N], axis=0)
        I = np.empty_like(S)
        I[0] = S[0] / dt
        if S.shape[0] > 1:
            I[1:] = np.diff(S, axis=0) / dt
        return I

    def pulse2wave(it, a):
        need("pulse2wave", a, 3, 3)
        P = mat("pulse2wave", a[0], "P")
        D = vec("pulse2wave", a[1], "D")
        N = int_pos("pulse2wave", a[2], "N")
        L = len(D)
        # documented circular convolution onto the pattern
        W = np.zeros((L * N, P.shape[1]))
        idx = np.arange(P.shape[0])
        for k in range(L):
            W[(idx + k * N) % (L * N)] += D[k] * P
        return W

    def wave2pulse(it, a):
        need("wave2pulse", a, 3, 4)
        W = vec("wave2pulse", a[0], "W")
        D = vec("wave2pulse", a[1], "D")
        N = int_pos("wave2pulse", a[2], "N")
        L = len(D)
        if len(W) != L * N:
            err("wave2pulse", "طول W باید length(D)*N باشد")
        K = int_pos("wave2pulse", a[3], "K") \
            if len(a) == 4 else L
        # per-phase circulant deconvolution via FFT
        Fd = np.fft.fft(D)
        if np.min(np.abs(Fd)) < 1e-12:
            err("wave2pulse",
                "طیف الگوی D صفر دارد و وارون یکتا نیست")
        P = np.zeros((L * N,))
        for r in range(N):
            w = W[r::N]
            p = np.real(np.fft.ifft(np.fft.fft(w) / Fd))
            P[r::N] = p
        out = np.zeros((N * K,))
        m = min(len(out), len(P))
        out[:m] = P[:m]
        return col(out)

    def pulse2pda(it, a):
        need("pulse2pda", a, 3, 4)
        P = mat("pulse2pda", a[0], "P")[:, 0]
        N = int_pos("pulse2pda", a[1], "N")
        M = int_pos("pulse2pda", a[2], "M")
        if M < 2:
            err("pulse2pda", "M دست‌کم ۲ باشد")
        dc = False
        if len(a) == 4:
            dc = bool(scalar("pulse2pda", a[3], "DC"))
        if not dc:
            P = P - P[0]
        # peak-distortion eye: per phase, main cursor minus
        # worst-case ISI sum, scaled by level spacing 2/M
        nUI = int(math.ceil(len(P) / N))
        pad = np.zeros(nUI * N)
        pad[:len(P)] = P
        C = pad.reshape(nUI, N)  # C[ui, phase], MATLAB order
        j0 = int(np.argmax(np.abs(C).max(axis=1)))
        main = C[j0]
        isi = np.sum(np.abs(C), axis=0) - np.abs(main)
        upper = main - isi * (2.0 / M)
        lower = -main + isi * (2.0 / M)
        E = np.column_stack([upper, lower])
        TH = row(np.arange(N) / N)
        return multi_out(it, [E, TH, col(upper)])

    def opt_pulse_metric(it, a):
        need("optPulseMetric", a, 4, 4)
        P = vec("optPulseMetric", a[0], "P")
        N = int_pos("optPulseMetric", a[1], "N")
        dt = scalar("optPulseMetric", a[2], "dt",
                    positive=True)
        B = scalar("optPulseMetric", a[3], "B", positive=True)
        if B >= 1:
            err("optPulseMetric", "B باید کمتر از ۱ باشد")
        nUI = len(P) // N
        if nUI < 2:
            err("optPulseMetric",
                "P دست‌کم دو نماد کامل داشته باشد")
        # documented example algorithm, verbatim structure:
        # sort |pulse| per phase descending over UI
        M = P[:N * nUI].reshape(nUI, N)  # MATLAB reshape
        S = -np.sort(-np.abs(M), axis=0)
        mean_h = S[0]
        nBER = int(math.floor(min(abs(math.log(B)
                                      / math.log(2)),
                                  nUI - 1)))
        while True:
            noise = np.sum(S[1:nBER + 1], axis=0) \
                if nBER >= 1 else np.zeros(N)
            height = mean_h - noise
            if height.max() > 0 or nBER == 0:
                break
            nBER -= 1  # documented: raise BER until open
        used = 2.0 ** (-nBER) if nBER > 0 else 1.0
        imax = int(np.argmax(height))
        icen = int(np.argmax(mean_h))
        with np.errstate(divide="ignore", invalid="ignore"):
            com = 20 * np.log10(mean_h
                                / np.where(noise > 0,
                                           noise, np.nan))
        cursor = np.sum(np.abs(S[0]))
        rest = np.sum(np.abs(S[1:]))
        fields = ["maxEyeHeight", "maxMeanEyeHeight",
                  "maxCOM", "eyeArea", "eyeWidth",
                  "centerEyeHeight", "centerMeanEyeHeight",
                  "centerCOM", "SNR", "usedBER"]
        vals = {
            "maxEyeHeight": sc(height[imax]),
            "maxMeanEyeHeight": sc(mean_h[imax]),
            "maxCOM": sc(com[imax]),
            "eyeArea": sc(np.sum(np.maximum(height, 0))
                          * dt),
            "eyeWidth": sc(np.sum(height > 0) * dt),
            "centerEyeHeight": sc(height[icen]),
            "centerMeanEyeHeight": sc(mean_h[icen]),
            "centerCOM": sc(com[icen]),
            "SNR": sc(cursor / rest if rest > 0
                      else float("inf")),
            "usedBER": sc(min(used, 1.0) if height.max() > 0
                          else used),
        }
        return StructArray(fields, [[vals]])

    # ---------- prbs ----------
    TAPS = {2: [2, 1], 3: [3, 2], 4: [4, 3], 5: [5, 3],
            6: [6, 5], 7: [7, 6], 8: [8, 6, 5, 4], 9: [9, 5],
            10: [10, 7], 11: [11, 9], 12: [12, 11, 10, 4],
            13: [13, 12, 11, 8], 14: [14, 13, 12, 2],
            15: [15, 14], 16: [16, 15, 13, 4], 17: [17, 14],
            18: [18, 11], 19: [19, 18, 17, 14],
            20: [20, 17], 21: [21, 19], 22: [22, 21],
            23: [23, 18]}

    def prbs(it, a):
        need("prbs", a, 2, 4)
        O = int_pos("prbs", a[0], "O")
        N = int_pos("prbs", a[1], "N")
        if O not in TAPS:
            err("prbs", f"مرتبهٔ {O} در جدول تپ مستند نیست")
        taps = TAPS[O]
        if len(a) >= 3 and np.asarray(as_array(a[2]),
                                      dtype=float).size:
            seed = vec("prbs", a[2], "seed").astype(int)
            if len(seed) != O or np.any((seed != 0)
                                        & (seed != 1)):
                err("prbs", "seed بردار دودویی هم‌طول O باشد")
            state = list(seed)
        else:
            state = [1] * O
        if not any(state):
            err("prbs", "seed صفر دنبالهٔ صفر می‌دهد")
        reverse = bool(scalar("prbs", a[3], "reverse")) \
            if len(a) == 4 else False
        use_taps = [O - t + 1 for t in taps] if reverse \
            else taps
        out = []
        for _ in range(N):
            out.append(state[-1])
            fb = 0
            for t in use_taps:
                fb ^= state[O - t]
            state = [fb] + state[:-1]
        return multi_out(it, [row(out), row(state),
                              row(taps)])

    # ---------- eyeMask family ----------
    def mask_struct(shape_x, shape_y, width, height,
                    width2=None):
        shape = StructArray(
            ["X", "Y"],
            [[{"X": row(shape_x), "Y": row(shape_y)}]])
        fields = ["Shape", "Position", "Width", "Height"]
        d = {"Shape": shape, "Position": row([0.0, 0.0]),
             "Width": sc(width), "Height": sc(height)}
        if width2 is not None:
            fields.append("Width2")
            d["Width2"] = sc(width2)
        return StructArray(fields, [[d]])

    def eye_mask(it, a):
        need("eyeMask", a, 0, 2)
        if len(a) == 0:
            return mask_struct([], [], 0.0, 0.0)
        if len(a) != 2:
            err("eyeMask", "eyeMask(x,y) یا eyeMask() باشد")
        x = vec("eyeMask", a[0], "x")
        y = vec("eyeMask", a[1], "y")
        if len(x) != len(y) or len(x) < 3:
            err("eyeMask", "x و y هم‌طول و دست‌کم ۳ رأس باشند")
        return mask_struct(x, y, x.max() - x.min(),
                           y.max() - y.min())

    def eye_mask_rectangle(it, a):
        need("eyeMaskRectangle", a, 2, 2)
        w = scalar("eyeMaskRectangle", a[0], "w1",
                   positive=True)
        h = scalar("eyeMaskRectangle", a[1], "h",
                   positive=True)
        return mask_struct([-w / 2, -w / 2, w / 2, w / 2],
                           [-h / 2, h / 2, h / 2, -h / 2],
                           w, h)

    def eye_mask_diamond(it, a):
        need("eyeMaskDiamond", a, 2, 2)
        w = scalar("eyeMaskDiamond", a[0], "w1",
                   positive=True)
        h = scalar("eyeMaskDiamond", a[1], "h",
                   positive=True)
        return mask_struct([-w / 2, 0, w / 2, 0],
                           [0, h / 2, 0, -h / 2], w, h)

    def eye_mask_hexagon(it, a):
        need("eyeMaskHexagon", a, 3, 3)
        w1 = scalar("eyeMaskHexagon", a[0], "w1",
                    positive=True)
        w2 = scalar("eyeMaskHexagon", a[1], "w2",
                    positive=True)
        h = scalar("eyeMaskHexagon", a[2], "h",
                   positive=True)
        return mask_struct(
            [-w1 / 2, -w2 / 2, w2 / 2, w1 / 2, w2 / 2,
             -w2 / 2],
            [0, h / 2, h / 2, 0, -h / 2, -h / 2],
            w1, h, width2=w2)

    # ---------- jitter core ----------
    NV_KEYS = {"symbolthresholds", "referencethresholds",
               "sampleinterval", "symboltime", "plot",
               "debouncegain", "debouncehold", "delaytime",
               "sjfrequencies", "pastsymbols",
               "futuresymbols", "dcdreference", "binedges",
               "interval", "compare", "ddj", "isi", "dcd",
               "sj"}

    def parse_jitter_args(name, a):
        pos, nv = [], {}
        i = 0
        while i < len(a):
            t = text_of(a[i])
            if t is not None and t.strip().lower() in NV_KEYS:
                if i + 1 >= len(a):
                    err(name, f"مقدار {t} نیست")
                nv[t.strip().lower()] = a[i + 1]
                i += 2
            elif t is not None:
                err(name, f"آرگومان نام-مقدار '{t}' مستند نیست")
            else:
                pos.append(a[i])
                i += 1
        return pos, nv

    def edges(name, x, y, thr):
        s = np.sign(y - thr)
        idx = np.where(s[:-1] * s[1:] < 0)[0]
        if len(idx) == 0:
            err(name, "گذر از آستانه در موج نیست")
        frac = (thr - y[idx]) / (y[idx + 1] - y[idx])
        et = x[idx] + frac * (x[idx + 1] - x[idx])
        rising = y[idx + 1] > y[idx]
        return et, rising, idx

    def timing(name, a):
        """Return dict: TE, edge times, rising, symbols."""
        pos, nv = parse_jitter_args(name, a)
        si = scalar(name, nv["sampleinterval"],
                    "SampleInterval", positive=True) \
            if "sampleinterval" in nv else None
        st = scalar(name, nv["symboltime"], "SymbolTime",
                    positive=True) \
            if "symboltime" in nv else None
        thr = None
        if "symbolthresholds" in nv:
            tv = vec(name, nv["symbolthresholds"],
                      "SymbolThresholds")
            thr = float(tv[0])
        ref = None
        if len(pos) == 4:
            x = vec(name, pos[0], "x")
            y = vec(name, pos[1], "y")
            xr = vec(name, pos[2], "xr")
            yr = vec(name, pos[3], "yr")
            ref = (xr, yr)
        elif len(pos) == 2 and si is not None:
            y = vec(name, pos[0], "y")
            yr = vec(name, pos[1], "yr")
            x = np.arange(len(y)) * si
            ref = (np.arange(len(yr)) * si, yr)
        elif len(pos) == 2:
            x = vec(name, pos[0], "x")
            y = vec(name, pos[1], "y")
        elif len(pos) == 1:
            if si is None:
                err(name, "SampleInterval لازم است")
            y = vec(name, pos[0], "y")
            x = np.arange(len(y)) * si
        else:
            err(name, "صورت ورودی مستند نیست")
        if len(x) != len(y):
            err(name, "x و y هم‌طول باشند")
        if thr is None:
            thr = 0.5 * (y.min() + y.max())
        et, rising, idx = edges(name, x, y, thr)
        if ref is not None:
            xr, yr = ref
            rthr = thr
            if "referencethresholds" in nv:
                rthr = float(vec(name,
                                 nv["referencethresholds"],
                                 "ReferenceThresholds")[0])
            rt, rrising, _ = edges(name, xr, yr, rthr)
            m = min(len(et), len(rt))
            et, rising, rt = et[:m], rising[:m], rt[:m]
            te = et - rt
            delay = scalar(name, nv["delaytime"], "Delaytime") \
                if "delaytime" in nv else 0.0
            te = te - delay
            ref_times = rt
        else:
            if st is None:
                err(name, "SymbolTime یا موج مرجع لازم است")
            te = ((et / st + 0.5) % 1.0 - 0.5) * st
            ref_times = et - te
        # symbol level before each edge (NRZ: 0 low, 1 high)
        sym_before = (y[idx] > thr).astype(int)[:len(et)]
        return {"te": te, "et": et, "rising": rising,
                "ref": ref_times, "sym": sym_before,
                "nv": nv, "st": st}

    def rms(v):
        v = np.asarray(v, dtype=float)
        return float(np.sqrt(np.mean(v ** 2))) if len(v) \
            else 0.0

    def pkpk(v):
        v = np.asarray(v, dtype=float)
        return float(v.max() - v.min()) if len(v) else 0.0

    def dcd_parts(T):
        te = T["te"]
        odd, even = te[0::2], te[1::2]
        mo = float(np.mean(odd)) if len(odd) else 0.0
        me = float(np.mean(even)) if len(even) else mo
        seq = np.where(np.arange(len(te)) % 2 == 0, mo, me)
        return mo, me, seq

    def isi_parts(name, T):
        te, sym = T["te"], T["sym"]
        nv = T["nv"]
        past = int_pos(name, nv["pastsymbols"],
                       "PastSymbols") \
            if "pastsymbols" in nv else 3
        future = int(scalar(name, nv["futuresymbols"],
                            "FutureSymbols")) \
            if "futuresymbols" in nv else 0
        delays = list(range(-past, 0)) + \
            list(range(1, future + 1))
        mean = np.zeros((2, len(delays)))
        var = np.zeros((2, len(delays)))
        seq = np.zeros(len(te))
        for j, d in enumerate(delays):
            # symbol d edges away (edge-index proxy)
            shifted = np.full(len(te), -1)
            if d < 0:
                shifted[-d:] = sym[:d]
            else:
                shifted[:-d] = sym[d:]
            for lev in (0, 1):
                m = shifted == lev
                if np.any(m):
                    mean[lev, j] = np.mean(te[m])
                    var[lev, j] = np.var(te[m])
            centre = 0.5 * (mean[0, j] + mean[1, j])
            contrib = np.where(shifted >= 0,
                               mean[np.maximum(shifted, 0), j]
                               - centre, 0.0)
            seq = seq + contrib
            mean[:, j] = mean[:, j] - centre
        return seq, mean, var, delays

    def sj_fit(T, resid):
        t = T["et"]
        if len(t) < 8 or t[-1] <= t[0]:
            return 0.0, 0.0, 0.0, np.zeros_like(resid)
        # FFT peak on uniformly resampled residual
        tu = np.linspace(t[0], t[-1], len(t))
        ru = np.interp(tu, t, resid)
        ru = ru - ru.mean()
        F = np.fft.rfft(ru * np.hanning(len(ru)))
        freqs = np.fft.rfftfreq(len(ru), tu[1] - tu[0])
        if len(F) <= 1:
            return 0.0, 0.0, 0.0, np.zeros_like(resid)
        k = int(np.argmax(np.abs(F[1:]))) + 1
        f = freqs[k]
        A = np.column_stack([np.cos(2 * np.pi * f * t),
                             np.sin(2 * np.pi * f * t),
                             np.ones(len(t))])
        coef, *_ = np.linalg.lstsq(A, resid, rcond=None)
        amp = float(np.hypot(coef[0], coef[1]))
        phase = float(np.arctan2(-coef[1], coef[0]))
        seq = amp * np.cos(2 * np.pi * f * t + phase)
        return amp, float(f), phase, seq

    def decompose(name, T):
        te = T["te"]
        mo, me, dcd_seq = dcd_parts(T)
        isi_seq, imean, ivar, delays = isi_parts(name, T)
        ddj_seq = dcd_seq - np.mean(dcd_seq) + isi_seq
        amp, freq, phase, sj_seq = sj_fit(
            T, te - np.mean(te) - ddj_seq)
        dj_seq = ddj_seq + sj_seq
        rj_seq = te - np.mean(te) - dj_seq
        return {"te": te, "mo": mo, "me": me,
                "dcd": dcd_seq, "isi": isi_seq,
                "imean": imean, "ivar": ivar,
                "delays": delays, "ddj": ddj_seq,
                "sj": sj_seq, "sja": amp, "sjf": freq,
                "sjp": phase, "dj": dj_seq, "rj": rj_seq}

    def pdf_bins(name, T, seq):
        nv = T["nv"]
        if "binedges" in nv:
            be = vec(name, nv["binedges"], "BinEdges")
        else:
            # documented default: twice Scott's rule
            n = len(seq)
            sd = np.std(seq)
            width = 3.5 * sd / max(n, 1) ** (1 / 3) / 2 \
                if sd > 0 else 1.0
            lo = seq.min() - width
            hi = seq.max() + width
            be = np.arange(lo, hi + width, width)
        counts, _ = np.histogram(seq, bins=be)
        widths = np.diff(be)
        pdf = counts / max(len(seq), 1) / widths
        return pdf, be

    def corr_struct(name, T, metric, mean, var, seq,
                    symbol_index):
        pdf, be = pdf_bins(name, T, seq)
        fields = ["Metric", "Mean", "Variance", "PDF",
                  "BinEdges", "SymbolIndex"]
        d = {"Metric": metric,
             "Mean": np.asarray(mean, dtype=float),
             "Variance": np.asarray(var, dtype=float),
             "PDF": row(pdf), "BinEdges": row(be),
             "SymbolIndex": row(symbol_index)}
        return StructArray(fields, [[d]])

    # ---------- jitter functions ----------
    def timing_error(it, a):
        T = timing("timingError", a)
        te, rising = T["te"], T["rising"]
        cells = [[col(te[(~rising)]), col(te[rising])],
                 [col(te[rising]), col(te[(~rising)])]]
        # TEs: origin rows x destination cols (NRZ)
        tes = CellArray([
            [col(te[rising]), col(np.zeros(0))],
            [col(np.zeros(0)), col(te[~rising])]])
        origin = np.where(rising, 1, 2)
        dest = np.where(rising, 2, 1)
        index = np.column_stack(
            [origin, dest, np.arange(1, len(te) + 1)])
        return multi_out(it, [col(te), tes, index,
                              col(T["ref"])])

    def time_interval_error(it, a):
        T = timing("timeIntervalError", a)
        nv = T["nv"]
        interval = int_pos("timeIntervalError",
                           nv["interval"], "Interval") \
            if "interval" in nv else 1
        te = T["te"]
        if len(te) <= interval:
            err("timeIntervalError",
                "لبه‌ها از Interval کمترند")
        tie = te[interval:] - te[:-interval]
        tes = CellArray([[col(tie)]])
        index = np.column_stack(
            [np.ones(len(tie)), np.ones(len(tie)),
             np.arange(1, len(tie) + 1)])
        return multi_out(it, [col(tie), tes, index])

    def jitter_total(it, a):
        T = timing("jitterTotal", a)
        pdf, be = pdf_bins("jitterTotal", T, T["te"])
        return multi_out(it, [sc(rms(T["te"] - T["te"].mean())),
                              sc(pkpk(T["te"])),
                              row(pdf), row(be)])

    def jitter_duty_cycle(it, a):
        T = timing("jitterDutyCycle", a)
        D = decompose("jitterDutyCycle", T)
        seq = D["dcd"] - np.mean(D["dcd"])
        c = corr_struct(
            "jitterDutyCycle", T, "DCD",
            col([D["mo"], D["me"]]),
            col([np.var(T["te"][0::2]),
                 np.var(T["te"][1::2])
                 if len(T["te"]) > 1 else 0.0]),
            seq, [1, 2])
        return multi_out(it, [sc(rms(seq)),
                              sc(abs(D["mo"] - D["me"])), c])

    def jitter_intersymbol(it, a):
        T = timing("jitterIntersymbol", a)
        D = decompose("jitterIntersymbol", T)
        c = corr_struct("jitterIntersymbol", T, "ISI",
                        D["imean"], D["ivar"], D["isi"],
                        D["delays"])
        return multi_out(it, [sc(rms(D["isi"])),
                              sc(pkpk(D["isi"])), c])

    def jitter_data_dependent(it, a):
        T = timing("jitterDataDependent", a)
        D = decompose("jitterDataDependent", T)
        pdf, be = pdf_bins("jitterDataDependent", T,
                           D["ddj"])
        return multi_out(it, [sc(rms(D["ddj"])),
                              sc(pkpk(D["ddj"])),
                              row(pdf), row(be)])

    def jitter_sinusoidal(it, a):
        T = timing("jitterSinusoidal", a)
        D = decompose("jitterSinusoidal", T)
        return multi_out(it, [sc(D["sja"]), sc(D["sjf"]),
                              sc(D["sjp"])])

    def jitter_periodic(it, a):
        T = timing("jitterPeriodic", a)
        D = decompose("jitterPeriodic", T)
        return multi_out(it, [sc(rms(D["sj"])),
                              sc(pkpk(D["sj"]))])

    def jitter_deterministic(it, a):
        T = timing("jitterDeterministic", a)
        D = decompose("jitterDeterministic", T)
        pdf, be = pdf_bins("jitterDeterministic", T, D["dj"])
        return multi_out(it, [sc(rms(D["dj"])),
                              sc(pkpk(D["dj"])),
                              row(pdf), row(be)])

    def jitter_random(it, a):
        T = timing("jitterRandom", a)
        D = decompose("jitterRandom", T)
        pdf, be = pdf_bins("jitterRandom", T, D["rj"])
        return multi_out(it, [sc(rms(D["rj"])), row(pdf),
                              row(be)])

    def jitter(it, a):
        T = timing("jitter", a)
        D = decompose("jitter", T)
        te = T["te"]
        fields = ["TJrms", "TJpkpk", "RJrms", "DJrms",
                  "DJpkpk", "SJa", "SJf", "SJp", "DDJrms",
                  "DDJpkpk", "DCDrms", "DCDpkpk", "ISIrms",
                  "ISIpkpk"]
        dcd_seq = D["dcd"] - np.mean(D["dcd"])
        vals = [rms(te - te.mean()), pkpk(te), rms(D["rj"]),
                rms(D["dj"]), pkpk(D["dj"]), D["sja"],
                D["sjf"], D["sjp"], rms(D["ddj"]),
                pkpk(D["ddj"]), rms(dcd_seq),
                abs(D["mo"] - D["me"]), rms(D["isi"]),
                pkpk(D["isi"])]
        return StructArray(
            fields, [[{f: sc(v)
                       for f, v in zip(fields, vals)}]])

    HELP = {
        "impulse2step": (
            "S = impulse2step(I,dt)\n"
            "پاسخ پله از پاسخ ضربه؛ انتگرال تجمعی در dt.\n"
            "مثال: s = impulse2step([1;0;0],0.5);"),
        "impulse2pulse": (
            "P = impulse2pulse(I,N,dt)\n"
            "پاسخ پالس از پاسخ ضربه؛ N نمونه در نماد.\n"
            "مثال: s = impulse2pulse([2;0;0;0],2,0.5);"),
        "step2impulse": (
            "I = step2impulse(S,dt)\n"
            "پاسخ ضربه از پاسخ پله؛ سطرهای خروجی یکی کمتر.\n"
            "مثال: s = step2impulse([0;1;1],0.5);"),
        "pulse2impulse": (
            "I = pulse2impulse(P,N,dt)\n"
            "پاسخ ضربه از پاسخ پالس با بازسازی پله و مشتق.\n"
            "مثال: s = pulse2impulse([1;1;0;0],2,0.5);"),
        "pulse2wave": (
            "W = pulse2wave(P,D,N)\n"
            "موج الگوی داده از پاسخ پالس، کانولوشن دایره‌ای.\n"
            "مثال: s = pulse2wave([1;0],[1 -1],2);"),
        "wave2pulse": (
            "P = wave2pulse(W,D,N) یا wave2pulse(W,D,N,K)\n"
            "بازیابی پاسخ پالس از موج الگوی داده.\n"
            "مثال: s = wave2pulse(pulse2wave([1;0;0.5;0],"
            "[1 1 -1],2),[1 1 -1],2);"),
        "pulse2pda": (
            "[E,TH,D] = pulse2pda(P,N,M) یا با DC\n"
            "چشم تحلیل اعوجاج قله‌ای؛ M سطح مدولاسیون.\n"
            "مثال: [e,th,d] = pulse2pda([0;1;0;0],2,2);"
            " s = e;"),
        "optPulseMetric": (
            "metric = optPulseMetric(P,N,dt,B)\n"
            "سنجه‌های چشم NRZ در BER هدف B؛ struct مستند.\n"
            "مثال: m = optPulseMetric([0;1;0.1;0],2,0.5,"
            "1e-3); s = m.maxEyeHeight;"),
        "prbs": (
            "[pattern,seed,taps] = prbs(O,N) یا با seed و"
            " reverse\n"
            "دنبالهٔ دودویی شبه‌تصادفی مرتبهٔ O طول N.\n"
            "مثال: s = prbs(4,15);"),
        "eyeMask": (
            "m = eyeMask() یا eyeMask(x,y)\n"
            "ماسک چشم با رأس‌های داده‌شده.\n"
            "مثال: m = eyeMask([-0.1 -0.1 0.1 0.1],"
            "[-0.01 0.01 0.01 -0.01]); s = m.Width;"),
        "eyeMaskRectangle": (
            "m = eyeMaskRectangle(w1,h)\n"
            "ماسک چشم مستطیلی با پهنای w1 و ارتفاع h.\n"
            "مثال: m = eyeMaskRectangle(0.2,0.02);"
            " s = m.Width;"),
        "eyeMaskDiamond": (
            "m = eyeMaskDiamond(w1,h)\n"
            "ماسک چشم لوزی با پهنای w1 و ارتفاع h.\n"
            "مثال: m = eyeMaskDiamond(0.2,0.02);"
            " s = m.Height;"),
        "eyeMaskHexagon": (
            "m = eyeMaskHexagon(w1,w2,h)\n"
            "ماسک چشم شش‌ضلعی؛ w1 پهنای میانی و w2 بالا و"
            " پایین.\n"
            "مثال: m = eyeMaskHexagon(0.3,0.2,0.02);"
            " s = m.Width;"),
        "timingError": (
            "[TE,TEs,TEindex,refTimes] = timingError(x,y,"
            "'SymbolTime',t)\n"
            "خطای زمانی لبه‌ها نسبت به شبکهٔ نماد یا مرجع.\n"
            "مثال: [te,tes] = timingError([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = te;"),
        "timeIntervalError": (
            "[TIE,TIEs,TIEindex] = timeIntervalError(x,y,"
            "'SymbolTime',t)\n"
            "خطای فاصلهٔ زمانی میان لبه‌ها.\n"
            "مثال: [tie,ties] = timeIntervalError("
            "[0 1 2 3 4],[-1 1 -1 1 -1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = tie;"),
        "jitterTotal": (
            "[TJrms,TJpkpk] = jitterTotal(x,y,"
            "'SymbolTime',t)\n"
            "جیتر کل از دنبالهٔ خطای زمانی.\n"
            "مثال: [r,p] = jitterTotal([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = r;"),
        "jitterDutyCycle": (
            "[DCDrms,DCDpkpk,C] = jitterDutyCycle(x,y,"
            "'SymbolTime',t)\n"
            "اعوجاج چرخهٔ کاری؛ اختلاف میانگین زوج و فرد.\n"
            "مثال: [r,p] = jitterDutyCycle([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = p;"),
        "jitterIntersymbol": (
            "[ISIrms,ISIpkpk,C] = jitterIntersymbol(x,y,"
            "'SymbolTime',t)\n"
            "جیتر همبسته با تداخل بین‌نمادی.\n"
            "مثال: [r,p] = jitterIntersymbol([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = r;"),
        "jitterDataDependent": (
            "[DDJrms,DDJpkpk] = jitterDataDependent(x,y,"
            "'SymbolTime',t)\n"
            "جیتر وابسته به داده؛ ترکیب ISI و DCD.\n"
            "مثال: [r,p] = jitterDataDependent([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = r;"),
        "jitterSinusoidal": (
            "[SJa,SJf,SJp] = jitterSinusoidal(x,y,"
            "'SymbolTime',t)\n"
            "دامنه و بسامد و فاز جیتر سینوسی.\n"
            "مثال: [a,f,p] = jitterSinusoidal([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = a;"),
        "jitterPeriodic": (
            "[PJrms,PJpkpk] = jitterPeriodic(x,y,"
            "'SymbolTime',t)\n"
            "جیتر دوره‌ای از برازش سینوسی خطای زمانی.\n"
            "مثال: [r,p] = jitterPeriodic([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = r;"),
        "jitterDeterministic": (
            "[DJrms,DJpkpk] = jitterDeterministic(x,y,"
            "'SymbolTime',t)\n"
            "جیتر قطعی؛ ترکیب DDJ و جیتر دوره‌ای.\n"
            "مثال: [r,p] = jitterDeterministic([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0); s = r;"),
        "jitterRandom": (
            "RJrms = jitterRandom(x,y,'SymbolTime',t)\n"
            "جیتر تصادفی؛ مانده پس از جبران DJ.\n"
            "مثال: s = jitterRandom([0 1 2 3],"
            "[-1 1 -1 1],'SymbolTime',2,"
            "'SymbolThresholds',0);"),
        "jitter": (
            "J = jitter(x,y,'SymbolTime',t)\n"
            "همهٔ سنجه‌های جیتر در struct مستند.\n"
            "مثال: J = jitter([0 1 2 3],[-1 1 -1 1],"
            "'SymbolTime',2,'SymbolThresholds',0);"
            " s = J.TJrms;"),
    }

    FNS = {
        "impulse2step": impulse2step,
        "impulse2pulse": impulse2pulse,
        "step2impulse": step2impulse,
        "pulse2impulse": pulse2impulse,
        "pulse2wave": pulse2wave,
        "wave2pulse": wave2pulse,
        "pulse2pda": pulse2pda,
        "optPulseMetric": opt_pulse_metric,
        "prbs": prbs,
        "eyeMask": eye_mask,
        "eyeMaskRectangle": eye_mask_rectangle,
        "eyeMaskDiamond": eye_mask_diamond,
        "eyeMaskHexagon": eye_mask_hexagon,
        "timingError": timing_error,
        "timeIntervalError": time_interval_error,
        "jitterTotal": jitter_total,
        "jitterDutyCycle": jitter_duty_cycle,
        "jitterIntersymbol": jitter_intersymbol,
        "jitterDataDependent": jitter_data_dependent,
        "jitterSinusoidal": jitter_sinusoidal,
        "jitterPeriodic": jitter_periodic,
        "jitterDeterministic": jitter_deterministic,
        "jitterRandom": jitter_random,
        "jitter": jitter,
    }
    ARITY = {"pulse2pda": (-1, 3), "prbs": (-1, 3),
             "timingError": (-1, 4),
             "timeIntervalError": (-1, 3),
             "jitterTotal": (-1, 4),
             "jitterDutyCycle": (-1, 3),
             "jitterIntersymbol": (-1, 3),
             "jitterDataDependent": (-1, 4),
             "jitterSinusoidal": (-1, 3),
             "jitterPeriodic": (-1, 2),
             "jitterDeterministic": (-1, 4),
             "jitterRandom": (-1, 3)}
    S = {}
    for nm, fn in FNS.items():
        S[nm] = (fn, HELP[nm], ARITY.get(nm, (-1, 1)), cat)
    return S
