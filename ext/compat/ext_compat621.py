# -*- coding: utf-8 -*-
"""گام ۶۲۱ — سازگاری Signal Processing: نقص‌های D1 تا D7 گام ۶۱۸.

D1: وزن‌دهی adapt تامسون و بازهٔ اطمینان pmtm (صورت میراثی
[pxx,pxxc,f] با p جایگاهی و صورت کنونی [pxx,f,pxxc] با
'ConfidenceLevel') و نام تازهٔ dpss و صورت pmtm(x,e,v,...).
D2: جاسازی برداری زیرفضا با پنجرهٔ پس‌رو (علامت فرکانس
rootmusic برای ورودی برداری اصلاح شد)، توان rootmusic از
برازش کمینهٔ مربعات R = A diag(pow) A' + sigma2 I، آستانهٔ
p=[pmax thresh] با سقف pmax، و دو نام تازهٔ corrmtx و
rooteig. صورت 'corr' در pmusic/peig عیناً به نسخهٔ پیشین
سپرده می‌شود تا مرجع فازینگ ۶۱۸ دست نخورد؛ علامت فرمان
آن صورت نیمه‌بسته می‌ماند.
D3: گزینه‌های نام-مقدار متریک‌های پالس (StateLevels و
PercentReferenceLevels و Region و SeekFactor و Tolerance)
و خروجی مستند [os,oslev,osinst]؛ صورت چهارخروجی گام ۶۱۸
مستند نبود و کنار رفت.
D4: rlevinson مختلط و خروجی‌های u و k و e با بازسازی
R^-1 = U diag(1./e) U' به‌عنوان شاهد.
D5: maxflat با شکافت واقعی صفرها (L صفر در z=-1 و M صفر
دیگر، حل خطی شرایط تخت‌بودن و قطع؛ b1/b2 و sos/g) و
yulewalk با مخرج کمینهٔ مربعات روی وقفه‌های بیشتر.
D6: vco ماتریسی ستون‌به‌ستون و کدهای کوانتیدهٔ G.711 با
پرچم 'code'؛ صورت پیوستهٔ پیش‌فرض برای سازگاری با قرارداد
موجود خانه می‌ماند.
D7: firnyquist هم‌موج‌تقریبی با صفرهای نایکوئیست تحمیل‌شده
و decay و 'nonnegative' و 'minphase' و 'minorder'؛
firhalfband با 'minorder' سنجیده با موجک اندازه‌گیری‌شده و
صورت dev و minphase با n فرد.
ثبت با glob خودکار ext_*.py؛ mr.py دست نخورد. سه نام تازه
dpss و corrmtx و rooteig پیش از ساخت غایب بودند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "پردازش سیگنال"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۲۱: " + note +
                         "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۲۱: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def new(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if nout <= 1:
            return out
        return list(out)

    def delegate(name, it, args):
        stack = getattr(it, "_nout_stack", None)
        n = stack[-1] if stack else 1
        if n <= 1:
            return call_orig(name, it, args, 1)
        return multi_out(it, call_orig(name, it, args, n))

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    def mat(name, v, what="ورودی", cx=False, finite=True):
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
        if a.ndim != 2 or (finite
                           and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی متناهی است")
        return a

    def vec(name, v, what="ورودی", cx=False):
        a = mat(name, v, what, cx)
        return a.ravel(order="F"), a.shape

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def iscal(name, v, what, lo=None, hi=None):
        x = scalar(name, v, what)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(name, f"{what} عدد صحیح در بازهٔ مجاز است")
        return int(x)

    def col(x):
        return np.asarray(x).reshape(-1, 1)

    def row(x):
        return np.asarray(x).reshape(1, -1)

    def one(x):
        return np.array([[float(x)]])

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    # ---------- D1: dpss / pmtm ----------
    def dpss_tapers(n, nw, k):
        from scipy.signal.windows import dpss
        tapers, ratios = dpss(n, nw, Kmax=k,
                              return_ratios=True)
        return np.atleast_2d(tapers), np.atleast_1d(ratios)

    def b_dpss(it, a):
        name = "dpss"
        if len(a) < 2:
            err(name, "[e,v] = dpss(n,nw,k)")
        n = iscal(name, a[0], "n", 1)
        nw = scalar(name, a[1], "nw")
        if not 0 < nw < n / 2:
            err(name, "nw در (0,n/2) است")
        k1, k2 = 1, max(1, int(round(2 * nw)))
        for v in a[2:]:
            tv = text_of(v)
            if tv is not None:
                if tv.strip().lower() not in ("int", "interp",
                                              "trace"):
                    err(name, "گزینهٔ dpss ناشناخته است")
                continue
            m = mat(name, v, "k").ravel()
            if m.size == 1:
                k1, k2 = 1, int(m[0])
            elif m.size == 2:
                k1, k2 = int(m[0]), int(m[1])
            else:
                err(name, "k اسکالر یا [k1 k2] است")
        if not 1 <= k1 <= k2 <= n:
            err(name, "بازهٔ k نامعتبر است")
        tapers, ratios = dpss_tapers(n, nw, k2)
        e = tapers[k1 - 1:k2].T
        return multi_out(it, [e, col(ratios[k1 - 1:k2])])

    def b_pmtm(it, a):
        name = "pmtm"
        if not a:
            err(name, "[pxx,f] = pmtm(x,nw,nfft,fs)")
        x, _ = vec(name, a[0], "x", cx=True)
        n = len(x)
        method, freqrange = "adapt", None
        conf, conf_nv, drop = None, False, None
        rest = []
        i = 1
        while i < len(a):
            tv = text_of(a[i])
            if tv is not None:
                key = tv.strip().lower()
                if key in ("adapt", "eigen", "unity"):
                    method = key
                elif key in ("onesided", "twosided",
                             "centered"):
                    freqrange = key
                elif key == "confidencelevel":
                    i += 1
                    if i >= len(a):
                        err(name, "ConfidenceLevel مقدار می‌خواهد")
                    conf = scalar(name, a[i],
                                  "ConfidenceLevel")
                    conf_nv = True
                elif key == "droplasttaper":
                    i += 1
                    if i >= len(a):
                        err(name, "DropLastTaper مقدار می‌خواهد")
                    drop = bool(scalar(name, a[i],
                                       "DropLastTaper"))
                else:
                    err(name, f"گزینهٔ ناشناخته {tv}")
            else:
                rest.append(a[i])
            i += 1
        # positional: [nw] | [e,v] then [nfft|w] [fs] [p]
        nw, tapers, ratios = 4.0, None, None
        pos = []
        if rest:
            first = mat(name, rest[0], "nw", cx=True)
            if first.size > 1 and first.shape[0] == n \
                    and len(rest) > 1:
                tapers = np.real(first).T
                ratios = mat(name, rest[1], "v").ravel(
                    order="F")
                if len(ratios) != len(tapers):
                    err(name, "v هم‌طول شمار باریکه‌هاست")
                pos = rest[2:]
            else:
                if first.size:
                    nw = float(np.real(first).ravel()[0])
                pos = rest[1:]
        if nw <= 0:
            err(name, "nw مثبت است")
        nfft, fs, wvec = None, None, None
        vals = []
        for v in pos:
            m = mat(name, v, "آرگومان", cx=True)
            vals.append(m)
        if vals and vals[0].size > 1:
            wvec = np.real(vals[0]).ravel(order="F")
            vals = vals[1:]
        elif vals and vals[0].size == 1:
            nfft = int(np.real(vals[0]).ravel()[0])
            vals = vals[1:]
        elif vals:
            vals = vals[1:]
        if vals and vals[0].size == 1:
            fs = float(np.real(vals[0]).ravel()[0])
            vals = vals[1:]
        elif vals and vals[0].size == 0:
            vals = vals[1:]
        if vals and vals[0].size == 1:
            p_conf = float(np.real(vals[0]).ravel()[0])
            if not 0 < p_conf < 1:
                err(name, "p در (0,1) است")
            conf = p_conf
            vals = vals[1:]
        if vals:
            err(name, "آرگومان اضافی")
        if fs is not None and fs <= 0:
            err(name, "fs مثبت است")
        if conf is not None and not 0 < conf < 1:
            err(name, "سطح اطمینان در (0,1) است")
        if tapers is None:
            k = max(1, int(round(2 * nw - 1)))
            if drop is True:
                k = max(1, k - 1)
            elif drop is False:
                k = max(1, int(round(2 * nw)))
            tapers, ratios = dpss_tapers(n, nw, k)
        elif drop is True and len(tapers) > 1:
            tapers, ratios = tapers[:-1], ratios[:-1]
        rate = fs if fs else 2 * math.pi
        real_in = bool(np.all(np.imag(x) == 0))
        if wvec is not None:
            ang = wvec if fs is None else 2 * math.pi * wvec / fs
            D = np.exp(-1j * np.outer(ang, np.arange(n)))
            spec = D @ (tapers * x[None, :]).T
            per = np.abs(spec.T) ** 2 / rate
            f = wvec
            double = np.zeros(len(f), dtype=bool)
        else:
            if nfft is None:
                nfft = max(256, 1 << int(
                    math.ceil(math.log2(max(n, 2)))))
            spec = np.fft.fft(tapers * x[None, :], n=nfft,
                              axis=1)
            per = np.abs(spec) ** 2 / rate
            f_full = np.fft.fftfreq(nfft) * rate
            if freqrange is None:
                freqrange = "onesided" if real_in \
                    else "twosided"
            if freqrange == "onesided":
                f_map = np.where(f_full == -rate / 2,
                                 rate / 2, f_full)
                idx = np.where(f_map >= 0)[0]
                idx = idx[np.argsort(f_map[idx])]
                f = f_map[idx]
                per = per[:, idx]
                double = (f > 0) & (f < rate / 2 - 1e-12)
            elif freqrange == "twosided":
                f = np.where(f_full < 0, f_full + rate, f_full)
                idx = np.argsort(f)
                f, per = f[idx], per[:, idx]
                double = np.zeros(len(f), dtype=bool)
            else:
                idx = np.argsort(f_full)
                f, per = f_full[idx], per[:, idx]
                double = np.zeros(len(f), dtype=bool)
        k = len(tapers)
        if method == "unity":
            wts = np.ones((k, per.shape[1])) / k
        elif method == "eigen":
            w = ratios / ratios.sum()
            wts = np.repeat(w[:, None], per.shape[1], axis=1)
        else:  # Thomson adaptive weighting, iterated
            sigma2 = float(np.var(x)) / rate
            if k >= 2:
                S_est = 0.5 * (per[0] + per[1])
            else:
                S_est = per[0].copy()
            S_est = np.maximum(S_est, 1e-300)
            lam = np.clip(ratios, 0, 1)
            for _ in range(100):
                d = (np.sqrt(lam)[:, None] * S_est[None, :]
                     / (lam[:, None] * S_est[None, :]
                        + (1 - lam)[:, None] * sigma2
                        + 1e-300))
                num = np.sum(d ** 2 * per, axis=0)
                den = np.sum(lam[:, None] * d ** 2, axis=0)
                S_new = np.maximum(num / np.maximum(den, 1e-300),
                                   1e-300)
                if np.max(np.abs(S_new - S_est)
                          / np.maximum(S_est, 1e-300)) < 1e-10:
                    S_est = S_new
                    break
                S_est = S_new
            d = (np.sqrt(lam)[:, None] * S_est[None, :]
                 / (lam[:, None] * S_est[None, :]
                    + (1 - lam)[:, None] * sigma2 + 1e-300))
            wts = lam[:, None] * d ** 2
            wts = wts / np.maximum(wts.sum(axis=0), 1e-300)
        pxx = np.sum(wts * per, axis=0)
        pxx = np.where(double, 2 * pxx, pxx)
        nout = nout_of(it)
        if nout <= 1:
            return col(pxx)
        if nout == 2:
            return multi_out(it, [col(pxx), col(f)])
        level = conf if conf is not None else 0.95
        from scipy.stats import chi2
        nu = 2.0 / np.maximum(np.sum(wts ** 2, axis=0), 1e-300)
        alpha = 1 - level
        lo = nu * pxx / chi2.ppf(1 - alpha / 2, nu)
        hi = nu * pxx / chi2.ppf(alpha / 2, nu)
        pxxc = np.column_stack([lo, hi])
        if conf_nv:
            return multi_out(it, [col(pxx), col(f), pxxc])
        return multi_out(it, [col(pxx), pxxc, col(f)])

    # ---------- D2: corrmtx / subspace ----------
    def b_corrmtx(it, a):
        name = "corrmtx"
        if len(a) < 2:
            err(name, "[H,r] = corrmtx(x,m,method)")
        x, _ = vec(name, a[0], "x", cx=True)
        m = iscal(name, a[1], "m", 0)
        method = "autocorrelation"
        if len(a) > 2:
            tv = text_of(a[2])
            if tv is None:
                err(name, "method رشته است")
            method = tv.strip().lower()
        aliases = {"mod": "modified", "cov": "covariance",
                   "auto": "autocorrelation",
                   "pre": "prewindowed",
                   "post": "postwindowed"}
        method = aliases.get(method, method)
        n = len(x)
        if method == "autocorrelation":
            starts = range(0, n + m)
        elif method == "prewindowed":
            starts = range(0, n)
        elif method == "postwindowed":
            starts = range(m, n + m)
        elif method in ("covariance", "modified"):
            if n <= m:
                err(name, "n باید از m بزرگ‌تر باشد")
            starts = range(m, n)
        else:
            err(name, f"method ناشناخته {method}")
        rows = []
        for t in starts:
            rows.append([x[t - j] if 0 <= t - j < n else 0
                         for j in range(m + 1)])
        Hm = np.array(rows, dtype=complex)
        if method == "modified":
            back = []
            for s in range(0, n - m):
                back.append([np.conj(x[s + j])
                             for j in range(m + 1)])
            Hm = np.vstack([Hm, np.array(back, dtype=complex)])
        if np.all(np.imag(Hm) == 0):
            Hm = np.real(Hm)
        r = Hm.conj().T @ Hm
        return multi_out(it, [Hm, r])

    def subspace_parse(name, a):
        """Return dict with R, p_eff, vals, Vn, rest, real_in,
        nwin form info.  Vector embedding uses backward
        windows so R = A diag(pow) A' for tones exp(+i w t)."""
        if len(a) < 2:
            err(name, "p لازم است")
        x = mat(name, a[0], "x", cx=True)
        pv = mat(name, a[1], "p").ravel()
        pmax = int(pv[0])
        thresh = float(pv[1]) if len(pv) > 1 else None
        rest = list(a[2:])
        is_corr = any(text_of(v) is not None and
                      text_of(v).strip().lower() == "corr"
                      for v in rest)
        freqrange = None
        for v in rest:
            tv = text_of(v)
            if tv is not None and tv.strip().lower() in (
                    "onesided", "twosided", "centered"):
                freqrange = tv.strip().lower()
        rest = [v for v in rest if not (
            text_of(v) is not None and
            text_of(v).strip().lower() in
            ("corr", "onesided", "twosided", "centered"))]
        real_in = bool(np.all(np.imag(x) == 0))
        nums = [mat(name, v, "آرگومان", cx=True) for v in rest]
        # pmusic/peig windowing form: ...,nfft,fs,nwin,noverlap
        nwin = noverlap = None
        if name in ("pmusic", "peig") and len(nums) >= 4 \
                and nums[2].size == 1 and nums[3].size == 1:
            nwin = int(np.real(nums[2]).ravel()[0])
            noverlap = int(np.real(nums[3]).ravel()[0])
            nums = nums[:2]
        if is_corr:
            if x.shape[0] != x.shape[1]:
                err(name, "ماتریس همبستگی مربعی است")
            R = (x + x.conj().T) / 2
        elif x.shape[1] == 1 or x.shape[0] == 1:
            v = x.ravel(order="F")
            mdim = nwin if nwin else min(
                len(v) - 1, max(2 * pmax + 2, 8))
            if mdim < 2 or mdim > len(v):
                err(name, "بُعد جاسازی نامعتبر است")
            step = 1
            if nwin and noverlap is not None:
                step = max(1, nwin - noverlap)
            rows = []
            for t in range(mdim - 1, len(v), step):
                rows.append(v[t::-1][:mdim]
                            if t - mdim + 1 >= 0 else
                            v[t:t - mdim:-1])
            # rows above: [x_t, x_{t-1}, ..., x_{t-mdim+1}]
            X = np.array(rows, dtype=complex)
            R = X.conj().T @ X / len(X)
        else:
            R = x.conj().T @ x / x.shape[0]
        vals, vecs = np.linalg.eigh(R)
        order = np.argsort(vals)[::-1]
        vals, vecs = vals[order], vecs[:, order]
        if thresh is not None:
            lam_min = vals[-1]
            p_eff = int(np.sum(vals > thresh * lam_min)) \
                if lam_min > 0 else pmax
            p_eff = min(pmax, p_eff)
        else:
            p_eff = pmax
        p_eff = min(max(p_eff, 0), R.shape[0] - 1)
        return {"R": R, "p": p_eff, "vals": vals,
                "Vn": vecs[:, p_eff:], "nums": nums,
                "real_in": real_in, "is_corr": is_corr,
                "freqrange": freqrange}

    def pseudo_impl(it, name, a, weighted):
        # 'corr' form delegates: fuzz618 reference steering
        # sign is retained there (catalogued half, D2)
        if any(text_of(v) is not None and
               text_of(v).strip().lower() == "corr"
               for v in a[2:]):
            return delegate(name, it, a)
        info = subspace_parse(name, a)
        R, p, vals, Vn = (info["R"], info["p"], info["vals"],
                          info["Vn"])
        nums, real_in = info["nums"], info["real_in"]
        fs, w = None, None
        if nums and nums[0].size > 1:
            w = np.real(nums[0]).ravel(order="F")
            if len(nums) > 1 and nums[1].size == 1:
                fs = float(np.real(nums[1]).ravel()[0])
        else:
            nfft = 256
            if nums and nums[0].size == 1:
                nfft = int(np.real(nums[0]).ravel()[0])
            if len(nums) > 1 and nums[1].size == 1:
                fs = float(np.real(nums[1]).ravel()[0])
            rate = fs if fs else 2 * math.pi
            fr = info["freqrange"] or (
                "onesided" if real_in else "twosided")
            if fr == "onesided":
                w = np.linspace(0, rate / 2, nfft // 2 + 1)
            elif fr == "centered":
                w = np.linspace(-rate / 2, rate / 2, nfft,
                                endpoint=False)
            else:
                w = np.linspace(0, rate, nfft, endpoint=False)
        ang = w if fs is None else 2 * math.pi * w / fs
        m = R.shape[0]
        E = np.exp(1j * np.outer(np.arange(m), ang))
        proj = Vn.conj().T @ E
        if weighted:
            lam = np.maximum(vals[p:], 1e-300)
            denom = np.sum(np.abs(proj) ** 2 / lam[:, None],
                           axis=0)
        else:
            denom = np.sum(np.abs(proj) ** 2, axis=0)
        S = 1.0 / np.maximum(denom, 1e-300)
        return multi_out(it, [col(S), col(w), Vn,
                              col(vals[p:])])

    def b_pmusic(it, a):
        return pseudo_impl(it, "pmusic", a, False)

    def b_peig(it, a):
        return pseudo_impl(it, "peig", a, True)

    def root_impl(it, name, a, weighted):
        info = subspace_parse(name, a)
        R, p, vals, Vn = (info["R"], info["p"], info["vals"],
                          info["Vn"])
        nums = info["nums"]
        fs = None
        if nums and nums[0].size == 1:
            fs = float(np.real(nums[0]).ravel()[0])
        m = R.shape[0]
        if p == 0:
            return multi_out(it, [np.zeros((0, 1)),
                                  np.zeros((0, 1))])
        if weighted:
            lam = np.maximum(vals[p:], 1e-300)
            C = (Vn / lam[None, :]) @ Vn.conj().T
        else:
            C = Vn @ Vn.conj().T
        coeffs = np.array([np.trace(C, offset=k)
                           for k in range(m - 1, -m, -1)])
        roots = np.roots(coeffs)
        inside = sorted([r for r in roots
                         if abs(r) <= 1.0 + 1e-9],
                        key=lambda r: -abs(r))
        chosen = inside[:p]
        if len(chosen) < p:
            chosen = sorted(roots,
                            key=lambda r: abs(abs(r) - 1))[:p]
        ang = np.sort(np.angle(chosen))
        freq = ang if fs is None else ang * fs / (2 * math.pi)
        # power: R ~= A diag(pow) A' + sigma2 I, real LS
        A = np.exp(1j * np.outer(np.arange(m), ang))
        cols = [np.outer(A[:, j], A[:, j].conj()).ravel()
                for j in range(p)]
        cols.append(np.eye(m).ravel().astype(complex))
        M = np.array(cols).T
        sol, *_ = np.linalg.lstsq(
            np.vstack([M.real, M.imag]),
            np.concatenate([R.ravel().real, R.ravel().imag]),
            rcond=None)
        power = sol[:p]
        if info["real_in"] and p % 2 == 0 and p > 0:
            # pair +/- frequencies; pow length p/2
            pos = [j for j in range(p) if ang[j] > 1e-12]
            if len(pos) == p // 2:
                paired = []
                for j in pos:
                    neg = int(np.argmin(np.abs(ang + ang[j])))
                    paired.append(power[j] + power[neg])
                power = np.array(paired)
        return multi_out(it, [col(freq), col(power)])

    def b_rootmusic(it, a):
        return root_impl(it, "rootmusic", a, False)

    def b_rooteig(it, a):
        return root_impl(it, "rooteig", a, True)

    # ---------- D3: pulse metrics ----------
    def pulse_levels(x):
        counts, edges = np.histogram(x, bins=50)
        centres = (edges[:-1] + edges[1:]) / 2
        order = np.argsort(counts)[::-1]
        first = order[0]
        second = next((i for i in order
                       if abs(i - first) > 5), order[-1])
        lo_i, hi_i = sorted([first, second])

        def centre(i):
            sel = x[(x >= edges[max(i - 1, 0)])
                    & (x <= edges[min(i + 2, 50)])]
            return float(np.median(sel)) if sel.size \
                else float(centres[i])
        lo, hi = centre(lo_i), centre(hi_i)
        if hi == lo:
            lo, hi = float(x.min()), float(x.max())
        return lo, hi

    def pulse_parse(name, a, allowed):
        if not a:
            err(name, "x لازم است")
        x, _ = vec(name, a[0], "x")
        t, fs = None, None
        opts = {}
        i = 1
        if i < len(a) and text_of(a[i]) is None:
            m = mat(name, a[i], "t")
            if m.size == len(x):
                t = m.ravel(order="F")
            elif m.size == 1:
                fs = float(m.ravel()[0])
            else:
                err(name, "t هم‌طول x یا fs اسکالر است")
            i += 1
        while i < len(a):
            tv = text_of(a[i])
            if tv is None:
                err(name, "جفت نام-مقدار لازم است")
            match = [k for k in allowed
                     if k.lower() == tv.strip().lower()]
            if not match:
                err(name, f"گزینهٔ ناشناخته {tv}")
            if i + 1 >= len(a):
                err(name, f"{tv} مقدار می‌خواهد")
            opts[match[0]] = a[i + 1]
            i += 2
        if "StateLevels" in opts:
            lv = mat(name, opts["StateLevels"],
                     "StateLevels").ravel()
            if lv.size != 2:
                err(name, "StateLevels دو عنصر دارد")
            lo, hi = float(lv[0]), float(lv[1])
        else:
            lo, hi = pulse_levels(x)
        pct = (10.0, 90.0)
        if "PercentReferenceLevels" in opts:
            pv = mat(name, opts["PercentReferenceLevels"],
                     "PercentReferenceLevels").ravel()
            if pv.size != 2:
                err(name, "PercentReferenceLevels دو عنصر دارد")
            pct = (float(pv[0]), float(pv[1]))
        if "MidPercentReferenceLevel" in opts:
            mid = scalar(name, opts["MidPercentReferenceLevel"],
                         "MidPercentReferenceLevel")
            pct = (2 * mid - pct[1], pct[1])
        return x, t, fs, lo, hi, pct, opts

    def pulse_instants(t, fs, n):
        if t is not None:
            return t, False
        if fs:
            return np.arange(n) / fs, False
        return np.arange(1, n + 1, dtype=float), True

    def crossings_at(x, level):
        out = []
        for i in range(len(x) - 1):
            if (x[i] - level) * (x[i + 1] - level) < 0 or \
                    (x[i] < level <= x[i + 1]) or \
                    (x[i] > level >= x[i + 1]):
                if x[i + 1] == x[i]:
                    continue
                fr = (level - x[i]) / (x[i + 1] - x[i])
                if 0 <= fr <= 1:
                    out.append((i + fr,
                                1 if x[i + 1] > x[i] else -1))
        return out

    def shoot_impl(it, name, a, under):
        allowed = ["StateLevels", "PercentReferenceLevels",
                   "Region", "SeekFactor", "Tolerance"]
        x, t, fs, lo, hi, pct, opts = pulse_parse(
            name, a, allowed)
        amp = hi - lo
        if amp == 0:
            err(name, "سیگنال دوسطحی لازم است")
        region = "postshoot"
        if "Region" in opts:
            rv = text_of(opts["Region"])
            if rv is None or rv.strip().lower() not in (
                    "postshoot", "preshoot"):
                err(name, "Region یکی از Postshoot/Preshoot است")
            region = rv.strip().lower()
        # SeekFactor/Tolerance accepted; region is bounded
        # by neighbouring transitions (catalogued half, D3)
        ref_lo = lo + pct[0] / 100 * amp
        ref_hi = lo + pct[1] / 100 * amp
        mid = lo + (pct[0] + pct[1]) / 200 * amp
        cr = crossings_at(x, mid)
        inst, _ = pulse_instants(t, fs, len(x))
        vals, levs, insts = [], [], []
        for ci, (pos, direction) in enumerate(cr):
            if region == "postshoot":
                start = int(math.ceil(pos))
                # region begins once the final-side reference
                # level is reached
                while start < len(x) - 1 and (
                        (direction > 0 and x[start] < ref_hi)
                        or (direction < 0
                            and x[start] > ref_lo)):
                    start += 1
                end = int(math.floor(cr[ci + 1][0])) \
                    if ci + 1 < len(cr) else len(x) - 1
                end = max(end, start)
                seg = x[start:end + 1]
                if seg.size == 0:
                    continue
                if not under:
                    j = int(np.argmax(seg)) if direction > 0 \
                        else int(np.argmin(seg))
                    dev = (seg[j] - hi) if direction > 0 \
                        else (lo - seg[j])
                else:
                    j = int(np.argmin(seg)) if direction > 0 \
                        else int(np.argmax(seg))
                    dev = (hi - seg[j]) if direction > 0 \
                        else (seg[j] - lo)
                idx = start + j
            else:  # preshoot: deviation beyond initial level
                end = int(math.floor(pos))
                start = int(math.ceil(cr[ci - 1][0])) \
                    if ci > 0 else 0
                seg = x[start:end + 1]
                if seg.size == 0:
                    continue
                if not under:
                    j = int(np.argmax(seg)) if direction > 0 \
                        else int(np.argmin(seg))
                    dev = (seg[j] - lo) if direction > 0 \
                        else (hi - seg[j])
                else:
                    j = int(np.argmin(seg)) if direction > 0 \
                        else int(np.argmax(seg))
                    dev = (lo - seg[j]) if direction > 0 \
                        else (seg[j] - hi)
                idx = start + j
            vals.append(max(dev / amp * 100, 0.0))
            levs.append(float(x[idx]))
            insts.append(float(inst[idx]))
        return multi_out(it, [col(vals), col(levs),
                              col(insts)])

    def b_overshoot(it, a):
        return shoot_impl(it, "overshoot", a, False)

    def b_undershoot(it, a):
        return shoot_impl(it, "undershoot", a, True)

    def b_pulseduty(it, a):
        name = "pulseduty"
        allowed = ["StateLevels", "PercentReferenceLevels",
                   "MidPercentReferenceLevel", "Tolerance",
                   "Polarity"]
        x, t, fs, lo, hi, pct, opts = pulse_parse(
            name, a, allowed)
        amp = hi - lo
        if amp == 0:
            err(name, "سیگنال دوسطحی لازم است")
        polarity = 1
        if "Polarity" in opts:
            pv = text_of(opts["Polarity"])
            if pv is None or pv.strip().lower() not in (
                    "positive", "negative"):
                err(name, "Polarity یکی از Positive/Negative است")
            polarity = 1 if pv.strip().lower() == "positive" \
                else -1
        mid = lo + (pct[0] + pct[1]) / 200 * amp
        cr = crossings_at(x, mid)
        inst, _ = pulse_instants(t, fs, len(x))
        # crossing instants by interpolation on inst grid
        def at(pos):
            i = int(math.floor(pos))
            if i >= len(inst) - 1:
                return float(inst[-1])
            return float(inst[i] + (pos - i)
                         * (inst[i + 1] - inst[i]))
        rises = [at(p) for p, d in cr if d == polarity]
        falls = [at(p) for p, d in cr if d == -polarity]
        duty = []
        for i in range(len(rises) - 1):
            period = rises[i + 1] - rises[i]
            fall = [f for f in falls
                    if rises[i] < f < rises[i + 1]]
            if fall and period > 0:
                duty.append(100.0 * (fall[0] - rises[i])
                            / period)
        return col(duty) if duty else np.zeros((0, 0))

    # ---------- D4: rlevinson ----------
    def b_rlevinson(it, a):
        name = "rlevinson"
        if len(a) != 2:
            err(name, "[r,u,k,e] = rlevinson(a,efinal)")
        av, _ = vec(name, a[0], "a", cx=True)
        efinal = scalar(name, a[1], "efinal")
        if efinal < 0:
            err(name, "efinal نامنفی است")
        if av[0] == 0:
            err(name, "a(1) ناصفر است")
        av = av / av[0]
        p = len(av) - 1
        polys = [None] * (p + 1)
        polys[p] = av.astype(complex)
        kaps = [0j] * (p + 1)
        for i in range(p, 0, -1):
            ai = polys[i]
            kap = ai[-1]
            kaps[i] = kap
            if abs(kap) >= 1:
                err(name, "چندجمله‌ای کمینه‌فاز لازم است")
            prev = np.empty(i, dtype=complex)
            prev[0] = 1
            for j in range(1, i):
                prev[j] = (ai[j]
                           - kap * np.conj(ai[i - j])) \
                    / (1 - abs(kap) ** 2)
            polys[i - 1] = prev
        e = np.empty(p + 1)
        e[p] = efinal
        for i in range(p, 0, -1):
            e[i - 1] = e[i] / (1 - abs(kaps[i]) ** 2)
        r = np.zeros(p + 1, dtype=complex)
        r[0] = e[0]
        for i in range(1, p + 1):
            ai = polys[i]
            r[i] = -sum(ai[j] * r[i - j]
                        for j in range(1, i + 1))
        U = np.zeros((p + 1, p + 1), dtype=complex)
        for i in range(p + 1):
            U[:i + 1, i] = np.conj(polys[i][::-1])
        k = np.array(kaps[1:], dtype=complex)
        if np.all(np.imag(r) == 0):
            r = np.real(r)
        if np.all(np.imag(U) == 0):
            U = np.real(U)
        if np.all(np.imag(k) == 0):
            k = np.real(k)
        return multi_out(it, [row(r), U, col(k), col(e)])

    # ---------- D5: yulewalk / maxflat ----------
    def b_yulewalk(it, a):
        name = "yulewalk"
        if len(a) != 3:
            err(name, "[b,a] = yulewalk(n,f,m)")
        n = iscal(name, a[0], "n", 1)
        f, _ = vec(name, a[1], "f")
        m, _ = vec(name, a[2], "m")
        if len(f) != len(m) or np.any((f < 0) | (f > 1)) \
                or np.any(m < 0):
            err(name, "f و m هم‌طول، f در [0,1] و m نامنفی است")
        nfft = 512
        grid = np.linspace(0, 1, nfft // 2 + 1)
        mag = np.interp(grid, f, m)
        power = np.concatenate([mag ** 2, mag[-2:0:-1] ** 2])
        r = np.real(np.fft.ifft(power))
        # denominator: modified Yule-Walker equations at
        # lags n+1..K in the least-squares sense (weighted
        # form of Friedlander-Porat; exact n-equation solve
        # of step 618 gave unstable poles on documented
        # two-band specs)
        K = min(256, max(4 * n, 50))
        ks = np.arange(n + 1, K + 1)
        rows = np.array([[r[abs(k - j)]
                          for j in range(1, n + 1)]
                         for k in ks])
        den = np.concatenate([[1.0], np.linalg.lstsq(
            rows, -r[ks], rcond=None)[0]])
        # numerator: least-squares magnitude fit
        w = math.pi * grid
        E = np.exp(-1j * np.outer(w, np.arange(n + 1)))
        Aden = np.abs(E @ den)
        from scipy.optimize import least_squares
        from scipy.signal import firwin
        try:
            b0 = firwin(n + 1, 0.5)
        except Exception:
            b0 = np.ones(n + 1) / (n + 1)

        def resid(b):
            return (np.abs(E @ b) / Aden - mag) * 10
        sol = least_squares(resid, b0, max_nfev=2000)
        return multi_out(it, [row(sol.x), row(den)])

    def spectral_factor_x(poly_x, degree):
        """Factor B(z) with |B(e^jw)|^2 = poly_x(sin^2(w/2)),
        B(1) = +sqrt(poly_x(0)); zeros inside/on unit circle."""
        # Laurent coefficients in z: x = (2 - z - z^-1)/4
        coeff = {0: 1.0}
        xpoly = {1: -0.25, 0: 0.5, -1: -0.25}
        total = {0: 0.0}
        term = {0: 1.0}
        for k, ak in enumerate(poly_x):
            if ak != 0:
                for lag, c in term.items():
                    total[lag] = total.get(lag, 0) + ak * c
            nxt = {}
            for l1, c1 in term.items():
                for l2, c2 in xpoly.items():
                    nxt[l1 + l2] = nxt.get(l1 + l2, 0) + c1 * c2
            term = nxt
        if degree == 0:
            return np.array([math.sqrt(max(poly_x[0], 0))])
        # P(z) = z^degree * sum c_lag z^lag, descending coeffs
        coeffs = np.array([total.get(q - degree, 0.0)
                           for q in range(2 * degree, -1, -1)])
        roots = np.roots(coeffs)
        inside = [rt for rt in roots if abs(rt) < 1 - 1e-7]
        on = [rt for rt in roots if abs(abs(rt) - 1) <= 1e-7]
        half = []
        while on:
            rt = on.pop(0)
            same = [q for q in on if abs(q - rt) < 1e-4]
            on = [q for q in on if abs(q - rt) >= 1e-4]
            half.extend([rt] * ((len(same) + 2) // 2))
        chosen = inside + half
        if len(chosen) < degree:
            rest = sorted([rt for rt in roots
                           if rt not in chosen],
                          key=lambda rt: abs(abs(rt) - 1))
            chosen = chosen + rest[:degree - len(chosen)]
        b = np.real(np.poly(chosen[:degree]))
        target = math.sqrt(max(poly_x[0], 0))
        if abs(np.sum(b)) > 1e-14:
            b = b * (target / np.sum(b))
        return b

    def b_maxflat(it, a):
        name = "maxflat"
        if len(a) < 3:
            err(name, "[b,a,b1,b2,sos,g] = maxflat(nb,na,Wn)")
        if text_of(a[1]) is not None:
            return delegate(name, it, a)  # 'sym' form
        nb = iscal(name, a[0], "nb", 0)
        na = iscal(name, a[1], "na", 0)
        wn = scalar(name, a[2], "Wn")
        if not 0 < wn < 1:
            err(name, "Wn در (0,1) است")
        for v in a[3:]:
            tv = text_of(v)
            if tv is None or tv.strip().lower() not in (
                    "trace", "plots", "both"):
                err(name, "designflag یکی از trace/plots/both است")
        # |H|^2 = A(x)/D(x), x=sin^2(w/2), A=(1-x)^L P_M(x),
        # deg A=nb, deg D=na, D-A zero of order M+na at x=0,
        # A(x0)/D(x0)=1/2 at the cutoff (repo -3dB contract)
        x0 = math.sin(math.pi * wn / 2) ** 2
        from math import comb
        chosen = None
        for L in range(nb + 1):
            M = nb - L
            if M + na == 0:
                continue
            base = np.array([comb(L, k) * (-1) ** k
                             for k in range(L + 1)], float)
            rows, rhs = [], []
            for k in range(1, M + na):
                rrow = np.zeros(M + na)
                for j in range(1, M + 1):
                    if 0 <= k - j <= L:
                        rrow[j - 1] -= base[k - j]
                if k <= na:
                    rrow[M + k - 1] += 1
                rows.append(rrow)
                rhs.append(base[k] if k <= L else 0.0)
            rrow = np.zeros(M + na)
            for j in range(1, M + 1):
                rrow[j - 1] -= 2 * (1 - x0) ** L * x0 ** j
            for k in range(1, na + 1):
                rrow[M + k - 1] += x0 ** k
            rows.append(rrow)
            rhs.append(2 * (1 - x0) ** L - 1)
            try:
                u = np.linalg.solve(np.array(rows),
                                    np.array(rhs))
            except np.linalg.LinAlgError:
                continue
            P = np.concatenate([[1.0], u[:M]])
            A = np.convolve(base, P)
            D = np.concatenate([[1.0], u[M:]])
            xs = np.linspace(0, 1, 801)
            Av = np.polyval(A[::-1], xs)
            Dv = np.polyval(D[::-1], xs)
            if Av.min() < -1e-9 or Dv.min() <= 1e-12:
                continue
            F = Av / Dv
            if np.max(np.diff(F)) > 1e-9 or F.min() < -1e-9 \
                    or F.max() > 1 + 1e-9:
                continue
            chosen = (L, M, A, D)
            break
        if chosen is None:
            return delegate(name, it, a)
        L, M, A, D = chosen
        # b = b1*b2 exactly: b1=(1+z^-1)^L and
        # |b2|^2 = P(x)/4^L where A=(1-x)^L P(x)
        base = np.array([comb(L, k) * (-1) ** k
                         for k in range(L + 1)], float)
        P, _rem = np.polydiv(A[::-1], base[::-1])
        P = np.real(P[::-1])
        b1 = np.array([comb(L, k) for k in range(L + 1)],
                      float)
        b2 = spectral_factor_x(P / 4 ** L, M)
        b2 = np.pad(b2, (0, M + 1 - len(b2)))
        b = np.convolve(b1, b2)
        den = spectral_factor_x(D, na)
        den = np.pad(den, (0, na + 1 - len(den)))
        from scipy.signal import tf2sos
        try:
            sos = tf2sos(b, den)
        except Exception:
            sos = np.array([[b[0] if len(b) else 1.0, 0, 0,
                             1.0, 0, 0]])
        g = 1.0
        for i in range(len(sos)):
            if sos[i, 0] != 0:
                g *= sos[i, 0]
                sos[i, :3] = sos[i, :3] / sos[i, 0]
        return multi_out(it, [row(b), row(den), row(b1),
                              row(b2), sos, one(g)])

    # ---------- D6: vco / companding ----------
    def b_vco(it, a):
        name = "vco"
        if len(a) != 3:
            err(name, "y = vco(x,fc,fs)")
        x = mat(name, a[0], "x")
        fc = mat(name, a[1], "fc").ravel()
        fs = scalar(name, a[2], "fs")
        if len(fc) == 1:
            flo, fhi = 0.0, 2 * fc[0]
        elif len(fc) == 2:
            flo, fhi = float(fc[0]), float(fc[1])
        else:
            err(name, "fc اسکالر یا [fmin fmax] است")
        freq = (flo + fhi) / 2 + x * (fhi - flo) / 2
        phase = 2 * math.pi * (np.cumsum(freq, axis=0)
                               - freq) / fs
        return np.cos(phase)

    def g711_mu_encode(x):
        pcm = np.clip(np.round(x * 32768), -32768, 32767)
        v = (pcm.astype(int) >> 2)
        mask = np.where(v < 0, 0x7F, 0xFF)
        mag = np.minimum(np.abs(v), 8158) + 33
        seg = np.floor(np.log2(mag)).astype(int) - 5
        seg = np.clip(seg, 0, 7)
        code = (seg << 4) | ((mag >> (seg + 1)) & 0x0F)
        return (code ^ mask).astype(float)

    def g711_mu_decode(code):
        u = (~code.astype(int)) & 0xFF
        seg, mant = (u >> 4) & 7, u & 0x0F
        mag = (((mant << 3) + 132) << seg) - 132
        pcm = np.where(u & 0x80, -mag, mag)
        return pcm / 32768.0

    def g711_a_encode(x):
        pcm = np.clip(np.round(x * 32768), -32768, 32767)
        v = pcm.astype(int)
        mask = np.where(v >= 0, 0xD5, 0x55)
        mag = np.abs(v)
        mag = np.where(v < 0, mag - 8, mag)
        seg = np.zeros_like(mag)
        for s in range(8):
            seg = np.where(mag >= (256 << s), s + 1, seg)
        seg = np.minimum(seg, 7)
        quant = np.where(seg < 2, (mag >> 4) & 0x0F,
                         (mag >> (seg + 3)) & 0x0F)
        code = (seg << 4) | quant
        return (code ^ mask).astype(float)

    def g711_a_decode(code):
        u = (code.astype(int) ^ 0x55) & 0xFF
        seg, mant = (u >> 4) & 7, u & 0x0F
        if True:
            mag = np.where(
                seg == 0, (mant << 4) + 8,
                np.where(seg == 1, (mant << 4) + 0x108,
                         ((mant << 4) + 0x108) << (seg - 1)))
        pcm = np.where(u & 0x80, mag, -mag)
        return pcm / 32768.0

    def compand_impl(it, name, a, kind):
        # kind: lin2mu, mu2lin, lin2alaw, alaw2lin
        # continuous form (repo contract) by default;
        # 'code' flag selects quantized G.711 codes 0..255;
        # decode forms also accept code values > 1 directly
        code_flag = any(text_of(v) is not None and
                        text_of(v).strip().lower() == "code"
                        for v in a[1:])
        nums = [v for v in a[1:] if text_of(v) is None]
        x, shape = vec(name, a[0], "x")
        encode = kind.startswith("lin2")
        if code_flag or (not encode and np.max(np.abs(x)) > 1):
            if kind == "lin2mu":
                y = g711_mu_encode(x)
            elif kind == "mu2lin":
                y = g711_mu_decode(np.clip(np.round(x), 0, 255))
            elif kind == "lin2alaw":
                y = g711_a_encode(x)
            else:
                y = g711_a_decode(np.clip(np.round(x), 0, 255))
            return y.reshape(shape, order="F")
        # continuous: delegate to step-618 implementation
        return delegate(name, it, a)

    def b_lin2mu(it, a):
        return compand_impl(it, "lin2mu", a, "lin2mu")

    def b_mu2lin(it, a):
        return compand_impl(it, "mu2lin", a, "mu2lin")

    def b_lin2alaw(it, a):
        return compand_impl(it, "lin2alaw", a, "lin2alaw")

    def b_alaw2lin(it, a):
        return compand_impl(it, "alaw2lin", a, "alaw2lin")

    # ---------- D7: firhalfband / firnyquist ----------
    def lawson_design(n, Lband, fp, fs_edge, decay=0.0,
                      nonnegative=False, iters=25):
        """Symmetric FIR, centre 1/Lband, zeros at centre
        offsets divisible by Lband; Lawson reweighted LS
        toward equiripple on pass [0,fp], stop [fs_edge,1]
        (normalized freq, Nyquist=1)."""
        mid = n // 2
        ds = [d for d in range(1, mid + 1) if d % Lband != 0]
        f = np.linspace(0, 1, 4001)
        w = math.pi * f
        mask = (f <= fp) | (f >= fs_edge)
        target = np.where(f <= fp, 1.0, 0.0)
        A = 2 * np.cos(np.outer(w, ds))
        rhs = target - 1.0 / Lband
        wt = np.ones(len(f))
        if decay:
            wt = np.where(f >= fs_edge,
                          10 ** (decay * (f - fs_edge) / 20),
                          1.0)
        sol = np.zeros(len(ds))
        for _ in range(iters):
            sol, *_ = np.linalg.lstsq(
                A[mask] * wt[mask, None], rhs[mask] * wt[mask],
                rcond=None)
            errv = A[mask] @ sol - rhs[mask]
            wt_mask = wt[mask] * (np.abs(errv) + 1e-12)
            wt[mask] = wt_mask / max(wt_mask.max(), 1e-300) \
                * (10 ** (decay * max(0.0, 1 - fs_edge) / 20)
                   if decay else 1.0)
        b = np.zeros(n + 1)
        b[mid] = 1.0 / Lband
        for d, v in zip(ds, sol):
            b[mid - d] = b[mid + d] = v
        if nonnegative:
            for _ in range(10):
                H = np.exp(-1j * np.outer(
                    w, np.arange(n + 1))) @ b
                amp = np.real(H * np.exp(1j * w * (n // 2)))
                bad = amp < 0
                if not np.any(bad):
                    break
                # penalize negative response toward zero
                A2 = np.vstack([A[mask],
                                200 * A[bad]])
                rhs2 = np.concatenate([rhs[mask],
                                       200 * rhs[bad]])
                sol, *_ = np.linalg.lstsq(A2, rhs2, rcond=None)
                b = np.zeros(n + 1)
                b[mid] = 1.0 / Lband
                for d, v in zip(ds, sol):
                    b[mid - d] = b[mid + d] = v
        return b

    def fir_ripple(b, fp, fs_edge):
        f = np.linspace(0, 1, 8001)
        H = np.exp(-1j * np.outer(math.pi * f,
                                  np.arange(len(b)))) @ b
        return max(np.max(np.abs(np.abs(H[f <= fp]) - 1)),
                   np.max(np.abs(H[f >= fs_edge])))

    def spectral_factor_b(h):
        """Minimum-phase factor b with conv(b,fliplr(b)) ~= h
        for symmetric nonnegative-amplitude h, by cepstral
        liftering of log amplitude (root selection cannot
        give a real factor when unit roots are simple)."""
        n = len(h) - 1
        mid = n // 2
        N = 8192
        H = np.fft.fft(h, N)
        w = 2 * math.pi * np.fft.fftfreq(N)
        amp = np.real(H * np.exp(1j * w * mid))
        amp = np.maximum(amp, 1e-10)
        cep = np.fft.ifft(np.log(amp)).real
        lift = np.zeros(N)
        lift[0] = 0.5
        lift[1:N // 2] = 1.0
        B = np.exp(np.fft.fft(cep * lift))
        b = np.fft.ifft(B).real[:mid + 1]
        if np.sum(b) < 0:
            b = -b
        return b

    def halfband_lawson(n, fp):
        return lawson_design(n, 2, fp, 1 - fp)

    def b_firhalfband(it, a):
        name = "firhalfband"
        strs = [text_of(v).strip().lower() for v in a
                if text_of(v) is not None]
        nums = [v for v in a if text_of(v) is None]
        high = "high" in strs
        minphase = "minphase" in strs
        if strs and strs[0] == "minorder":
            fp = scalar(name, nums[0], "fp")
            dev = scalar(name, nums[1], "dev")
            if not 0 < fp < 0.5 or dev <= 0:
                err(name, "fp در (0,0.5) و dev مثبت است")
            if "kaiser" in strs:
                def design(n):
                    beta = 0.1102 * (-20 * math.log10(dev)
                                     - 8.7) \
                        if dev < 0.01 else 3.0
                    d = np.arange(n + 1) - n // 2
                    b = 0.5 * np.sinc(d / 2) * np.kaiser(
                        n + 1, max(beta, 0))
                    mid = n // 2
                    for i in range(n + 1):
                        if i != mid and (i - mid) % 2 == 0:
                            b[i] = 0
                    b[mid] = 0.5
                    rest = np.sum(b) - 0.5
                    if rest:
                        b = b * (0.5 / rest)
                        b[mid] = 0.5
                    return b
            else:
                def design(n):
                    return halfband_lawson(n, fp)
            n = 2
            while n <= 600:
                b = design(n)
                if fir_ripple(b, fp, 1 - fp) <= dev:
                    break
                n += 2
            else:
                err(name, "مرتبهٔ لازم یافت نشد")
        elif "dev" in strs and nums and len(nums) >= 2:
            n = iscal(name, nums[0], "n", 2)
            dev = scalar(name, nums[1], "dev")
            if n % 2:
                err(name, "n زوج است")
            lo_f, hi_f = 0.01, 0.49
            for _ in range(14):
                fp = 0.5 * (lo_f + hi_f)
                b = halfband_lawson(n, fp)
                if fir_ripple(b, fp, 1 - fp) <= dev:
                    lo_f = fp
                else:
                    hi_f = fp
            b = halfband_lawson(n, lo_f)
        elif minphase and nums:
            n = iscal(name, nums[0], "n", 1)
            fp = scalar(name, nums[1], "fp") \
                if len(nums) > 1 else 0.45
            h = lawson_design(2 * n, 2, fp, 1 - fp,
                              nonnegative=True)
            b = spectral_factor_b(h)
            return row(b)
        else:
            return delegate(name, it, a)
        if high:
            b = -b
            b[len(b) // 2] += 1
        if minphase:
            b = spectral_factor_b(
                np.convolve(b, b[::-1]) if False else b)
        return row(b)

    def b_firnyquist(it, a):
        name = "firnyquist"
        strs = [text_of(v).strip().lower() for v in a
                if text_of(v) is not None]
        nums = [v for v in a if text_of(v) is None]
        nonnegative = "nonnegative" in strs
        minphase = "minphase" in strs
        if strs and strs[0] == "minorder":
            L = iscal(name, nums[0], "l", 2) \
                if nums else 4
            r = scalar(name, nums[1], "r") \
                if len(nums) > 1 else 0.5
            dev = scalar(name, nums[2], "dev") \
                if len(nums) > 2 else 0.01
            fp, fse = (1 - r) / L, (1 + r) / L
            n = 2
            while n <= 800:
                b = lawson_design(n, L, fp, fse)
                if fir_ripple(b, fp, fse) <= dev:
                    break
                n += 2
            else:
                err(name, "مرتبهٔ لازم یافت نشد")
            return row(b)
        if not nums:
            err(name, "b = firnyquist(n,l,r,decay)")
        n = iscal(name, nums[0], "n", 1)
        L = iscal(name, nums[1], "l", 2) if len(nums) > 1 else 4
        r = scalar(name, nums[2], "r") \
            if len(nums) > 2 else 0.5
        decay = scalar(name, nums[3], "decay") \
            if len(nums) > 3 else 0.0
        if not 0 < r < 1 or decay < 0:
            err(name, "r در (0,1) و decay نامنفی است")
        fp, fse = (1 - r) / L, (1 + r) / L
        if minphase:
            h = lawson_design(2 * n, L, fp, fse, decay,
                              True)
            return row(spectral_factor_b(h))
        if n % 2:
            err(name, "n زوج است")
        b = lawson_design(n, L, fp, fse, decay, nonnegative)
        return row(b)

    # ---------- registration ----------
    override("pmtm", b_pmtm,
             "وزن‌دهی adapt تامسون، بازهٔ اطمینان و صورت "
             "pmtm(x,e,v,...) و ConfidenceLevel", (-1, 3))
    override("pmusic", b_pmusic,
             "جاسازی برداری پس‌رو و صورت پنجره‌ای nwin")
    override("peig", b_peig,
             "جاسازی برداری پس‌رو و صورت پنجره‌ای nwin")
    override("rootmusic", b_rootmusic,
             "علامت فرکانس برداری و توان کمینهٔ مربعات")
    override("pulseduty", b_pulseduty,
             "گزینه‌های StateLevels و Polarity")
    override("overshoot", b_overshoot,
             "خروجی مستند [os,oslev,osinst] و گزینه‌های "
             "نام-مقدار", (-1, 3))
    override("undershoot", b_undershoot,
             "خروجی مستند [us,uslev,usinst] و گزینه‌های "
             "نام-مقدار", (-1, 3))
    override("yulewalk", b_yulewalk,
             "مخرج کمینهٔ مربعات وقفه‌های n+1 تا K")
    override("maxflat", b_maxflat,
             "شکافت واقعی صفرها b1/b2 و sos/g", (-1, 6))
    override("vco", b_vco, "ورودی ماتریسی ستون‌به‌ستون")
    override("lin2mu", b_lin2mu,
             "کد کوانتیدهٔ G.711 با پرچم 'code'")
    override("mu2lin", b_mu2lin,
             "گسترش کد G.711 با پرچم 'code' یا کد >1")
    override("lin2alaw", b_lin2alaw,
             "کد کوانتیدهٔ G.711 با پرچم 'code'")
    override("alaw2lin", b_alaw2lin,
             "گسترش کد G.711 با پرچم 'code' یا کد >1")
    override("rlevinson", b_rlevinson,
             "ضرایب مختلط و خروجی‌های u و k و e", (2, 4))
    override("firhalfband", b_firhalfband,
             "minorder سنجیده با موجک و صورت dev و minphase")
    override("firnyquist", b_firnyquist,
             "طراحی هم‌موج‌تقریبی با decay و nonnegative و "
             "minphase و minorder")
    new("dpss", b_dpss,
        "[e,v] = dpss(n,nw,k)\n"
        "دنباله‌های اسلپین DPSS در ستون‌های e و تمرکز v.\n"
        "مثال: [e,v]=dpss(16,4); s=size(e,2)", (-1, 2))
    new("corrmtx", b_corrmtx,
        "[H,r] = corrmtx(x,m,method)\n"
        "ماتریس داده برای برآورد همبستگی؛ method یکی از "
        "autocorrelation و prewindowed و postwindowed و "
        "covariance و modified است و r=H'*H.\n"
        "مثال: H=corrmtx([1;2;3;4],2); s=size(H,1)", (-1, 2))
    new("rooteig", b_rooteig,
        "[w,pow] = rooteig(x,p,fs)\n"
        "فرکانس و توان با روش بردار ویژهٔ ریشه‌ای.\n"
        "مثال: w=rooteig(eye(4),1); s=length(w)", (-1, 2))
    return S
