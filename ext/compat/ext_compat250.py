"""Plan-2 step 250 (coordinator integration): signal-family
defect classes D1-D9 from the step-250 differential fuzz
(fuzz250_scratch.py, 9,129 cases, 3 seeds, vs independent
Welch/hilbert references + documented MathWorks contract;
3,156 mismatches).  Only ext_compat* may override existing
names, so the fixes live here, delegating to the captured
originals for forms already exact (periodogram/pwelch basic,
detrend except degree 0 with breakpoints):

- D1-D3 cpsd/mscohere rewritten on the documented Welch
  core: periodic Hamming window, no detrending, default
  segment length for ~8 segments at 50% overlap, default
  nfft = max(256, nextpow2(segment)), frequencies in
  rad/sample on [0, pi] without fs; [] placeholders,
  'onesided'/'twosided'/'centered', matrix columns,
  frequency-vector form.
- D4 envelope: mean removed for 'analytic', [upper, lower]
  outputs, matrix columns, fl + 'analytic'/'rms'/'peak'.
- D5 hilbert(x, n) zero-pad/truncate, matrix columns,
  complex input uses the real part (documented).
- D6 periodogram/pwelch frequency-vector form (two-sided
  estimates at the given frequencies, no doubling).
- D7 nfft shorter than the segment datawraps (folds) the
  windowed segment instead of truncating it.
- D8 'reassigned' periodogram (Auger-Flandrin frequency
  reassignment of the single-segment estimate) and the
  third-output confidence interval [pxx, f, pxxc] with
  'ConfidenceLevel' (chi-square, Welch effective DOF from
  the window overlap correlation).
- D9 detrend degree 0 with breakpoints and continuity is
  one constant over the whole signal (a continuous
  piecewise-constant fit), not a ramp.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CAT = "سیگنال و FFT"
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="x"):
        if text_of(v) is not None:
            err(name, f"{what} عددی است، نه رشته")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim > 2 \
                or a.size == 0:
            err(name, f"{what} بردار یا ماتریس ناتهی است")
        return a

    def columns(name, v, what="x"):
        a = mat(name, v, what)
        if a.shape[0] == 1 and a.shape[1] > 1:
            a = a.T
        return a

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1 or (np.iscomplexobj(a)
                           and a.ravel()[0].imag != 0):
            err(name, f"{what} اسکالر حقیقی است")
        return float(np.real(a.ravel()[0]))

    def hamming(m):
        return 0.54 - 0.46 * np.cos(
            2 * np.pi * np.arange(m) / m)

    def nextpow2(m):
        return 1 << int(np.ceil(np.log2(max(m, 1))))

    # ---- shared Welch core (datawrap folding) ----
    def seg_spec(x, win, noverlap, nfft):
        """x: (n, ncol). Returns spec (nfft, nseg, ncol)."""
        m = len(win)
        starts = list(range(0, x.shape[0] - m + 1,
                            m - noverlap)) or [0]
        out = []
        for s in starts:
            seg = x[s:s + m] * win[:, None]
            if nfft < m:
                folded = np.zeros((nfft, x.shape[1]),
                                  dtype=complex)
                np.add.at(folded, np.arange(m) % nfft, seg)
                out.append(np.fft.fft(folded, axis=0))
            else:
                out.append(np.fft.fft(seg, n=nfft, axis=0))
        return np.stack(out, axis=1), starts

    def shape_out(spec, scale, fs_eff, mode):
        """spec (nfft, nseg, ncol) -> (rows, ncol), f."""
        nfft = spec.shape[0]
        if mode == "one":
            rows = nfft // 2 + 1
            p = np.abs(spec[:rows]) ** 2 * scale
            if rows > 2:
                p[1:-1] *= 2
            elif rows == 2 and nfft % 2 == 1:
                p[1] *= 2
            return p, np.arange(rows) / nfft * fs_eff
        p = np.abs(spec) ** 2 * scale
        f = np.arange(nfft) / nfft * fs_eff
        if mode == "centered":
            p = np.fft.fftshift(p, axes=0)
            half = nfft // 2 if nfft % 2 == 0 \
                else (nfft - 1) // 2
            f = (np.arange(nfft) - half) / nfft * fs_eff
        return p, f

    def parse_spectral(name, a, two):
        """(x, y, win, noverlap, nfft_or_fvec, fs, options,
        conf) for cpsd/mscohere (two=True) and the
        intercepted periodogram/pwelch forms."""
        rest = list(a[2 if two else 1:])
        options = set()
        conf = None
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            if t is not None:
                low = t.strip().lower()
                if low == "confidencelevel":
                    if i + 1 >= len(rest):
                        err(name, "'ConfidenceLevel' مقدار "
                                  "می‌خواهد")
                    conf = scalar(name, rest[i + 1],
                                  "ConfidenceLevel")
                    if not 0 < conf < 1:
                        err(name, "ConfidenceLevel میان 0 و 1 "
                                  "است")
                    del rest[i:i + 2]
                    continue
                options.add(low)
                del rest[i]
                continue
            i += 1
        allowed = {"onesided", "twosided", "centered",
                   "power", "psd", "reassigned"}
        bad = options - allowed
        if bad:
            err(name, f"گزینهٔ ناشناخته {sorted(bad)[0]!r}")
        if "onesided" in options and "twosided" in options:
            err(name, "'onesided' و 'twosided' با هم نمی‌آیند")
        # slots: window, [noverlap], nfft/fvec, fs
        slots = 4 if (two or name == "pwelch") else 3
        if len(rest) > slots:
            err(name, "ورودی اضافی")
        rest += [None] * (slots - len(rest))
        x = columns(name, a[0], "x")
        y = columns(name, a[1], "y") if two else None
        if two:
            if x.shape[0] != y.shape[0]:
                err(name, "x و y هم‌طول‌اند")
            if x.shape[1] == 1 and y.shape[1] > 1:
                x = np.repeat(x, y.shape[1], axis=1)
            if y.shape[1] == 1 and x.shape[1] > 1:
                y = np.repeat(y, x.shape[1], axis=1)
            if x.shape[1] != y.shape[1]:
                err(name, "شمار ستون‌های x و y برابر است")
        n = x.shape[0]
        win = None
        if rest[0] is not None and not is_empty(rest[0]):
            w = mat(name, rest[0], "window")
            if w.size == 1:
                m = scalar(name, rest[0], "window")
                if m != int(m) or m < 1:
                    err(name, "طول پنجره عدد صحیح مثبت است")
                win = hamming(int(m))
            else:
                if min(w.shape) != 1 or np.iscomplexobj(w):
                    err(name, "window بردار حقیقی است")
                win = np.real(w).ravel().astype(float)
        if win is None:
            if name == "periodogram":
                win = np.ones(n)
            else:
                win = hamming(max(1, int(2 * n / 9)))
        if len(win) > n:
            if name == "periodogram":
                win = win[:n]
            else:
                err(name, f"پنجره ({len(win)}) از سیگنال "
                          f"({n}) بلندتر است")
        idx = 1
        noverlap = len(win) // 2
        if two or name == "pwelch":
            if rest[idx] is not None \
                    and not is_empty(rest[idx]):
                v = scalar(name, rest[idx], "noverlap")
                if v != int(v) or v < 0 or v >= len(win):
                    err(name, "noverlap عدد صحیح در "
                              "[0, length(window)) است")
                noverlap = int(v)
            idx += 1
        else:
            noverlap = 0
        nfft, fvec = None, None
        if rest[idx] is not None and not is_empty(rest[idx]):
            v = mat(name, rest[idx], "nfft")
            if v.size == 1:
                fv = scalar(name, rest[idx], "nfft")
                if fv != int(fv) or fv < 1:
                    err(name, "nfft عدد صحیح مثبت است")
                nfft = int(fv)
            else:
                if min(v.shape) != 1 or np.iscomplexobj(v):
                    err(name, "بردار فرکانس حقیقی است")
                fvec = np.real(v).ravel().astype(float)
        idx += 1
        if nfft is None and fvec is None:
            nfft = max(256, nextpow2(len(win)))
        fs = None
        if rest[idx] is not None and not is_empty(rest[idx]):
            fs = scalar(name, rest[idx], "fs")
            if not fs > 0 or not np.isfinite(fs):
                err(name, "fs نرخ نمونه‌برداری مثبت است")
        return x, y, win, noverlap, nfft, fvec, fs, options, \
            conf

    def mode_of(options, complex_in):
        if "onesided" in options:
            return "one"
        if "centered" in options:
            return "centered"
        if "twosided" in options or complex_in:
            return "two"
        return "one"

    def fvec_spec(x, win, noverlap, fvec, fs_eff):
        """Segment DFTs at arbitrary frequencies."""
        m = len(win)
        starts = list(range(0, x.shape[0] - m + 1,
                            m - noverlap)) or [0]
        t = np.arange(m)
        kern = np.exp(-2j * np.pi
                      * np.outer(t, fvec) / fs_eff)
        out = []
        for s in starts:
            seg = x[s:s + m] * win[:, None]
            out.append(kern.T @ seg)
        return np.stack(out, axis=1), starts

    # ---- cpsd / mscohere ----
    def make_cross(name):
        def fn(it, a):
            if len(a) < 2:
                err(name, f"[pxy, f] = {name}(x, y, ...)")
            x, y, win, nov, nfft, fvec, fs, options, _ = \
                parse_spectral(name, a, two=True)
            fs_eff = fs if fs is not None else 2 * np.pi
            scale = 1.0 / (fs_eff * float(np.sum(win ** 2)))
            if fvec is not None:
                sx, _ = fvec_spec(x, win, nov, fvec, fs_eff)
                sy, _ = fvec_spec(y, win, nov, fvec, fs_eff)
                cross = np.mean(np.conj(sx) * sy, axis=1) \
                    * scale
                pxx = np.mean(np.abs(sx) ** 2, axis=1) * scale
                pyy = np.mean(np.abs(sy) ** 2, axis=1) * scale
                f = fvec
            else:
                sx, _ = seg_spec(x, win, nov, nfft)
                sy, _ = seg_spec(y, win, nov, nfft)
                mode = mode_of(options, np.iscomplexobj(x)
                               or np.iscomplexobj(y))
                cross_full = np.conj(sx) * sy * scale
                if mode == "one":
                    rows = nfft // 2 + 1
                    cross = cross_full[:rows].mean(axis=1)
                    if rows > 2:
                        cross[1:-1] *= 2
                    elif rows == 2 and nfft % 2 == 1:
                        cross[1] *= 2
                    f = np.arange(rows) / nfft * fs_eff
                else:
                    cross = cross_full.mean(axis=1)
                    f = np.arange(nfft) / nfft * fs_eff
                    if mode == "centered":
                        cross = np.fft.fftshift(cross, axes=0)
                        half = nfft // 2 if nfft % 2 == 0 \
                            else (nfft - 1) // 2
                        f = (np.arange(nfft) - half) / nfft \
                            * fs_eff
                pxx = np.mean(np.abs(sx) ** 2, axis=1) * scale
                pyy = np.mean(np.abs(sy) ** 2, axis=1) * scale
                if mode == "one":
                    pxx, pyy = pxx[:len(f)], pyy[:len(f)]
                elif mode == "centered":
                    pxx = np.fft.fftshift(pxx, axes=0)
                    pyy = np.fft.fftshift(pyy, axes=0)
            if name == "cpsd":
                out = cross
            else:
                denom = pxx * pyy
                out = np.where(denom > 0,
                               np.abs(cross) ** 2
                               / np.where(denom > 0, denom, 1),
                               0.0)
                # undo onesided doubling in the ratio: the
                # doubled cross over undoubled autos would
                # inflate interior bins by 4; recompute ratio
                # from undoubled quantities when needed.
                if fvec is None and mode_of(
                        options, np.iscomplexobj(x)
                        or np.iscomplexobj(y)) == "one" \
                        and len(f) > 2:
                    out[1:-1] /= 4.0
                out = np.clip(np.real(out), 0.0, 1.0)
            return multi_out(it, [out, f.reshape(-1, 1)])
        return fn

    # ---- periodogram / pwelch intercepted forms ----
    def needs_intercept(name, a):
        if not a:
            return False
        texts = [text_of(v) for v in a[1:]]
        if any(t is not None and t.strip().lower() in
               ("reassigned", "confidencelevel")
               for t in texts):
            return True
        # nfft slot: periodogram a[2], pwelch a[3]
        slot = 2 if name == "periodogram" else 3
        if len(a) > slot and isinstance(a[slot], np.ndarray) \
                and a[slot].size > 1:
            return True
        # datawrap: nfft scalar < window/segment length
        try:
            x = columns(name, a[0], "x")
            n = x.shape[0]
            win_len = None
            if len(a) > 1 and not is_empty(a[1]) \
                    and text_of(a[1]) is None:
                w = mat(name, a[1], "window")
                win_len = int(np.real(w.ravel()[0])) \
                    if w.size == 1 else w.size
            if win_len is None:
                win_len = n if name == "periodogram" \
                    else max(1, int(2 * n / 9))
            if len(a) > slot and isinstance(a[slot],
                                            np.ndarray) \
                    and a[slot].size == 1:
                nv = float(np.real(a[slot].ravel()[0]))
                if nv == int(nv) and 1 <= nv < win_len:
                    return True
        except Exception:
            return False
        return False

    def make_psd(name):
        orig = ORIG[name]

        def fn(it, a):
            nout = it._nout_stack[-1] if it._nout_stack else 1
            if nout < 3 and not needs_intercept(name, a):
                return orig(it, a)
            x, _, win, nov, nfft, fvec, fs, options, conf = \
                parse_spectral(name, a, two=False)
            if name == "periodogram" and len(win) != x.shape[0]:
                err(name, "window باید هم‌طول x باشد")
            fs_eff = fs if fs is not None else 2 * np.pi
            if "power" in options:
                scale = 1.0 / float(np.sum(win)) ** 2
            else:
                scale = 1.0 / (fs_eff
                               * float(np.sum(win ** 2)))
            if fvec is not None:
                spec, starts = fvec_spec(x, win, nov, fvec,
                                         fs_eff)
                pxx = np.mean(np.abs(spec) ** 2, axis=1) \
                    * scale
                f = fvec
                nseg = spec.shape[1]
            else:
                spec, starts = seg_spec(x, win, nov, nfft)
                nseg = spec.shape[1]
                if "reassigned" in options:
                    pxx, f = reassigned(x, win, nfft, fs_eff,
                                        scale, options)
                else:
                    mode = mode_of(options,
                                   np.iscomplexobj(x))
                    p, f = shape_out(spec, scale, fs_eff, mode)
                    pxx = p.mean(axis=1)
            if nout == 0:
                return orig(it, a)
            outs = [pxx, f.reshape(-1, 1)]
            if nout >= 3:
                outs.append(conf_interval(
                    name, pxx, win, nov, nseg,
                    0.95 if conf is None else conf,
                    fvec is not None))
            return multi_out(it, outs)
        return fn

    def reassigned(x, win, nfft, fs_eff, scale, options):
        """Frequency-reassigned periodogram (single segment
        per column): each bin's power moves to the local
        frequency estimate from the derivative window."""
        m = len(win)
        t = np.arange(m)
        # derivative of the window (spectral derivative via
        # FFT of the window itself, periodic assumption)
        wspec = np.fft.fft(win)
        freqs = np.fft.fftfreq(m) * 2 * np.pi
        dwin = np.real(np.fft.ifft(1j * freqs * wspec))
        mode = mode_of(options, np.iscomplexobj(x))
        rows = nfft // 2 + 1 if mode == "one" else nfft
        pxx = np.zeros((rows, x.shape[1]))
        for c in range(x.shape[1]):
            seg = x[:m, c]
            X = np.fft.fft(seg * win, n=nfft)
            Xd = np.fft.fft(seg * dwin, n=nfft)
            power = np.abs(X) ** 2 * scale
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                shift = np.where(
                    np.abs(X) > 0,
                    -np.imag(Xd / np.where(X == 0, 1, X)),
                    0.0)
            # shift is in rad/sample; convert to bins
            bins = np.arange(nfft) \
                + shift / (2 * np.pi) * nfft
            target = np.mod(np.round(bins).astype(int), nfft)
            acc = np.zeros(nfft)
            np.add.at(acc, target, power)
            if mode == "one":
                p = acc[:rows].copy()
                if rows > 2:
                    p[1:-1] += acc[:rows][1:-1]
                    # fold negative-frequency power up
                    neg = acc[rows:][::-1]
                    p[1:1 + len(neg)] += neg[:rows - 1]
                pxx[:, c] = p
            elif mode == "centered":
                pxx[:, c] = np.fft.fftshift(acc)
            else:
                pxx[:, c] = acc
        if mode == "one":
            f = np.arange(rows) / nfft * fs_eff
        elif mode == "centered":
            half = nfft // 2 if nfft % 2 == 0 \
                else (nfft - 1) // 2
            f = (np.arange(nfft) - half) / nfft * fs_eff
        else:
            f = np.arange(nfft) / nfft * fs_eff
        return pxx, f

    def conf_interval(name, pxx, win, nov, nseg, level,
                      fvec_form):
        from scipy import stats
        if name == "periodogram" or nseg <= 1:
            dof = 2.0
        else:
            # Welch effective DOF: overlap correlation of
            # the window at the segment step.
            m = len(win)
            step = m - nov
            rho = 0.0
            for k in range(1, nseg):
                lag = k * step
                if lag >= m:
                    break
                c = float(np.sum(win[:m - lag] * win[lag:])
                          / np.sum(win ** 2))
                rho += (1 - k / nseg) * c ** 2
            dof = 2.0 * nseg / (1.0 + 2.0 * rho)
        alpha = 1.0 - level
        lo = dof / stats.chi2.ppf(1 - alpha / 2, dof)
        hi = dof / stats.chi2.ppf(alpha / 2, dof)
        return np.stack([pxx * lo, pxx * hi], axis=2) \
            if pxx.ndim == 2 else pxx

    # ---- hilbert / envelope ----
    def analytic(x, n=None):
        """x (n, ncol) real -> analytic signal columns."""
        m = x.shape[0]
        nn = m if n is None else n
        spec = np.fft.fft(x, n=nn, axis=0)
        mult = np.zeros(nn)
        mult[0] = 1.0
        if nn % 2 == 0:
            if nn > 1:
                mult[nn // 2] = 1.0
            mult[1:nn // 2] = 2.0
        else:
            mult[1:(nn + 1) // 2] = 2.0
        return np.fft.ifft(spec * mult[:, None], axis=0)

    def hilbert(it, a):
        if not 1 <= len(a) <= 2:
            err("hilbert", "z = hilbert(x) یا hilbert(x, n)")
        x = columns("hilbert", a[0], "x")
        row = np.asarray(mat("hilbert", a[0], "x")).shape[0] \
            == 1 and x.shape[0] > 1
        xr = np.real(x).astype(float)
        n = None
        if len(a) == 2:
            v = scalar("hilbert", a[1], "n")
            if v != int(v) or v < 1:
                err("hilbert", "n عدد صحیح مثبت است")
            n = int(v)
        z = analytic(xr, n)
        if row and n is None:
            return z.T
        return z

    def envelope(it, a):
        if not 1 <= len(a) <= 3:
            err("envelope",
                "[up, lo] = envelope(x, fl, method)")
        x = columns("envelope", a[0], "x")
        row = np.asarray(mat("envelope", a[0], "x")).shape[0] \
            == 1 and x.shape[0] > 1
        xr = np.real(x).astype(float)
        fl = None
        method = "analytic"
        for v in a[1:]:
            t = text_of(v)
            if t is not None:
                method = t.strip().lower()
                if method not in ("analytic", "rms", "peak"):
                    err("envelope",
                        f"روش ناشناخته {t!r}؛ 'analytic'، "
                        "'rms' یا 'peak' است")
            else:
                fv = scalar("envelope", v, "fl")
                if fv != int(fv) or fv < 1:
                    err("envelope",
                        "fl عدد صحیح مثبت است")
                fl = int(fv)
        n = xr.shape[0]
        if method == "analytic":
            mu = xr.mean(axis=0)
            mag = np.abs(analytic(xr - mu))
            up, lo = mu + mag, mu - mag
        elif method == "rms":
            if fl is None:
                fl = max(1, n // 10)
            up = np.empty_like(xr)
            lo = np.empty_like(xr)
            half = fl // 2
            cs = np.vstack([np.zeros((1, xr.shape[1])),
                            np.cumsum(xr ** 2, axis=0)])
            for i in range(n):
                s, e = max(0, i - half), min(n, i - half + fl)
                up[i] = np.sqrt((cs[e] - cs[s]) / (e - s))
            lo = -up
        else:  # peak: spline through local maxima/minima
            if fl is None:
                fl = max(1, n // 10)
            from scipy.interpolate import CubicSpline
            up = np.empty_like(xr)
            lo = np.empty_like(xr)
            t = np.arange(n)
            for c in range(xr.shape[1]):
                for sign, out in ((1, up), (-1, lo)):
                    v = sign * xr[:, c]
                    peaks = [0]
                    last = 0
                    for i in range(1, n - 1):
                        if v[i] >= v[i - 1] and v[i] >= v[i + 1] \
                                and i - last >= fl:
                            peaks.append(i)
                            last = i
                    if peaks[-1] != n - 1:
                        peaks.append(n - 1)
                    peaks = np.array(peaks)
                    if len(peaks) >= 4:
                        out[:, c] = sign * CubicSpline(
                            peaks, v[peaks],
                            bc_type="natural")(t)
                    else:
                        out[:, c] = sign * np.interp(
                            t, peaks, v[peaks])
        if row:
            up, lo = up.T, lo.T
        return multi_out(it, [up, lo])

    # ---- detrend degree 0 with breakpoints ----
    def detrend(it, a):
        orig = ORIG["detrend"]
        # intercept only: detrend(A, 0, bp) continuous
        if len(a) >= 3 and text_of(a[1]) is None \
                and text_of(a[2]) is None:
            try:
                deg = scalar("detrend", a[1], "n")
            except Exception:
                deg = None
            texts = [text_of(v) for v in a[3:]]
            continuous = True
            for i, t in enumerate(texts):
                if t is not None and t.strip().lower() \
                        == "continuous" and i + 1 < len(texts):
                    v = as_array(a[3 + i + 1])
                    if isinstance(v, np.ndarray) \
                            and v.size == 1:
                        continuous = bool(v.ravel()[0])
            bp = as_array(a[2])
            if deg == 0 and continuous \
                    and isinstance(bp, np.ndarray) \
                    and bp.size > 0:
                data = mat("detrend", a[0], "A")
                # validate bp through the original first
                orig(it, a)
                if min(data.shape) == 1:
                    mu = np.mean(data)
                    return data - mu
                return data - data.mean(axis=0)
        return orig(it, a)

    tail = ("window طول یا بردار پنجرهٔ همینگ دوره‌ای "
            "(پیش‌فرض حدود ۸ قطعه با هم‌پوشانی نصف)، "
            "noverlap، nfft یا بردار فرکانس، fs؛ بی‌fs "
            "فرکانس rad/sample است؛ [] جای خالی و "
            "'onesided'/'twosided'/'centered' پذیرفته است؛ "
            "ماتریس ستون‌به‌ستون.")
    return {
        "cpsd": (make_cross("cpsd"),
                 "[pxy, f] = cpsd(x, y, window, noverlap, "
                 "nfft, fs)\nچگالی طیفی متقابل ولش: پنجرهٔ "
                 "همینگ دوره‌ای، بی‌حذف میانگین، " + tail +
                 "\nمثال: [p, f] = cpsd(sin(0:255), sin(0:255))",
                 (-1, 2), CAT),
        "mscohere": (make_cross("mscohere"),
                     "[cxy, f] = mscohere(x, y, window, "
                     "noverlap, nfft, fs)\nهمدوسی مربعی "
                     "|Pxy|^2/(Pxx*Pyy) میان 0 و 1. " + tail +
                     "\nمثال: [c, f] = mscohere(sin(0:255), sin(0:255))",
                     (-1, 2), CAT),
        "periodogram": (make_psd("periodogram"),
                        "[pxx, f, pxxc] = periodogram(x, "
                        "window, nfft, fs)\nبرآورد دوره‌نگار؛ "
                        "nfft می‌تواند بردار فرکانس باشد "
                        "(دوسویه)، nfft کوتاه‌تر از قطعه "
                        "داده را تا می‌زند (datawrap)، "
                        "'reassigned' و بازهٔ اطمینان "
                        "'ConfidenceLevel' پشتیبانی می‌شود."
                        "\nمثال: [p, f] = periodogram(sin(0:63))",
                        (-1, 3), CAT),
        "pwelch": (make_psd("pwelch"),
                   "[pxx, f, pxxc] = pwelch(x, window, "
                   "noverlap, nfft, fs)\nبرآورد ولش؛ بردار "
                   "فرکانس، datawrap و بازهٔ اطمینان "
                   "'ConfidenceLevel' پشتیبانی می‌شود."
                   "\nمثال: [p, f] = pwelch(sin(0:255))",
                   (-1, 3), CAT),
        "hilbert": (hilbert,
                    "z = hilbert(x) یا hilbert(x, n)\nسیگنال "
                    "تحلیلی ستون‌به‌ستون؛ n طول FFT است "
                    "(صفرافزایی/برش)؛ ورودی مختلط بخش "
                    "حقیقی‌اش گرفته می‌شود."
                    "\nمثال: z = hilbert([1 2 3 4])",
                    (-1, 1), CAT),
        "envelope": (envelope,
                     "[up, lo] = envelope(x, fl, method)\n"
                     "پوش بالا و پایین: 'analytic' (پیش‌فرض، "
                     "میانگین کم و اندازهٔ سیگنال تحلیلی)، "
                     "'rms' با پنجرهٔ fl، 'peak' اسپلاین از "
                     "قله‌های محلی با فاصلهٔ دست‌کم fl؛ "
                     "ماتریس ستون‌به‌ستون."
                     "\nمثال: [up, lo] = envelope(sin(0:63))",
                     (-1, 2), CAT),
        "detrend": (detrend,
                    "D = detrend(A) یا detrend(A, n, bp)\n"
                    "حذف روند چندجمله‌ای درجهٔ n (پیش‌فرض "
                    "خطی) با نقاط شکست bp؛ درجهٔ صفر با "
                    "پیوستگی یک ثابت سراسری است."
                    "\nمثال: d = detrend([1 3 5 7])",
                    (-1, 1), CAT),
    }
