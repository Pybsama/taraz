"""Plan-2 step 162 (Lane 2): ksdensity -- kernel smoothing density
estimate, univariate and bivariate.  The function was absent from
Taraz entirely (every documented call died with "undefined
function"), beside ecdf/qqplot/fitdist.  Semantics follow the
MathWorks contract:

- [f, xi, bw] = ksdensity(x) / ksdensity(x, pts): x a vector
  (univariate) or two-column matrix (bivariate, product kernel);
  default grid 100 points univariate (30x30 bivariate) spanning
  the data range padded by 3*bw in estimation space; xi echoes
  pts (shape preserved) when given.  NaN observations are
  ignored (with their Weights/Censoring entries).
- 'Kernel': 'normal' (default), 'box', 'triangle',
  'epanechnikov' (legacy spelling 'epanechinikov' accepted),
  all scaled to unit standard deviation as MathWorks documents,
  or a custom function handle / function name called with the
  scaled distances u = (xi - x)/bw and returning kernel density
  values (cumulative values when 'Function' is not 'pdf').
  A custom kernel with 'Function','icdf' is a deliberate error,
  per MathWorks.
- 'Bandwidth' (legacy 'width'): positive scalar, or two-element
  vector for bivariate data.  Default is the normal-reference
  rule bw = sig*(4/((d+2)*n))^(1/(d+4)) with the robust scale
  sig = median|x - median(x)|/Phi^-1(0.75) (sample std fallback
  when the MAD is zero); constant or singleton data without an
  explicit Bandwidth is a deliberate error, never an invented
  unit width.  With log boundary correction the bandwidth is
  on the transformed scale, as documented.
- 'Function': 'pdf' (default), 'cdf', 'survivor', 'icdf' and
  'cumhazard' (the last two univariate only, per MathWorks).
  icdf inverts the kernel cdf by bisection; pts are then
  probabilities in [0, 1].
- 'Support': 'unbounded' (default), 'positive', [L U]
  (univariate) or [L1 L2; U1 U2] (bivariate, Inf allowed).
  'BoundaryCorrection': 'log' (default; log(x) for positive,
  log((x-L)/(U-x)) for bounded, Jacobian on the way back) or
  'reflection' (the documented reflected-copy estimator,
  cdf by the documented boundary-subtraction formula,
  generalised to bivariate by inclusion-exclusion).
  Density is zero outside the support; the reflection cdf is
  held at its boundary value beyond U.
- 'Weights': nonnegative observation weights.  'Censoring'
  (univariate): right-censoring indicators; observations get
  Kaplan-Meier weights S(t-)/Y(t) on uncensored points,
  renormalised, multiplied by any 'Weights'.
- 'NumPoints' (legacy 'npoints', univariate only) sets the
  default-grid size; combining it with explicit pts, duplicate
  options, unknown options and invalid values are deliberate
  errors instead of silent overrides.

Witness: seeded differential fuzz vs SciPy (gaussian_kde for the
normal kernel, scipy.stats mixture CDFs, documented reflection
and log formulas), 2320 cases over seeds 162162/2718/42:
2320 mismatches before (function undefined), 0 after.
Guard: test_fuzz_162.py.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    from scipy.special import ndtr

    SQ3, SQ5, SQ6 = math.sqrt(3), math.sqrt(5), math.sqrt(6)
    MAD_NORM = 0.6744897501960817  # Phi^-1(0.75)

    def err(msg):
        raise EvalError(f"ksdensity: {msg}")

    # ---------------- kernels (unit standard deviation) -------
    def kpdf_builtin(kernel, u):
        if kernel == "normal":
            return np.exp(-0.5 * u * u) / math.sqrt(2 * math.pi)
        if kernel == "box":
            return np.where(np.abs(u) <= SQ3, 1.0 / (2 * SQ3), 0.0)
        if kernel == "triangle":
            return np.where(np.abs(u) <= SQ6,
                            (1 - np.abs(u) / SQ6) / SQ6, 0.0)
        # epanechnikov
        return np.where(np.abs(u) <= SQ5,
                        3.0 / (4 * SQ5) * (1 - u * u / 5.0), 0.0)

    def kcdf_builtin(kernel, u):
        if kernel == "normal":
            return ndtr(u)
        if kernel == "box":
            return np.clip((u + SQ3) / (2 * SQ3), 0.0, 1.0)
        if kernel == "triangle":
            uc = np.clip(u, -SQ6, SQ6)
            return np.where(uc < 0, (uc + SQ6) ** 2 / 12.0,
                            1 - (SQ6 - uc) ** 2 / 12.0)
        uc = np.clip(u, -SQ5, SQ5)
        return 0.5 + 3 * uc / (4 * SQ5) - uc ** 3 / (4 * SQ5 ** 3)

    # ---------------- input helpers ---------------------------
    def numeric(v, what):
        if text_of(v) is not None:
            err(f"{what} عددی است، نه رشته")
        try:
            a = as_array(v)
        except EvalError:
            err(f"{what} عددی است")
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(f"{what} ماتریس عددی دوبعدی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{what} باید حقیقی باشد")
            a = a.real
        return a.astype(float)

    def text_opt(opts, name, allowed, default):
        if name not in opts:
            return default
        t = text_of(opts[name])
        if t is None or t.strip().lower() not in allowed:
            err(f"{name} یکی از "
                + " و ".join(f"'{a}'" for a in allowed) + " است")
        return t.strip().lower()

    ALIASES = {"bandwidth": "Bandwidth", "width": "Bandwidth",
               "kernel": "Kernel", "function": "Function",
               "support": "Support",
               "boundarycorrection": "BoundaryCorrection",
               "censoring": "Censoring", "weights": "Weights",
               "numpoints": "NumPoints", "npoints": "NumPoints",
               "plotfcn": "PlotFcn"}

    def parse_opts(args):
        if len(args) % 2:
            err("گزینه‌ها جفت نام-مقدارند: 'Bandwidth', 0.5")
        opts = {}
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None:
                err("نام گزینه رشته است: 'Bandwidth', 0.5")
            canon = ALIASES.get(key.strip().lower())
            if canon is None:
                err(f"گزینهٔ '{key}' شناخته نیست؛ گزینه‌ها: "
                    + "، ".join(sorted(set(ALIASES.values()))))
            if canon in opts:
                err(f"گزینهٔ {canon} دوبار داده شده است")
            opts[canon] = args[i + 1]
        return opts

    # ---------------- main ------------------------------------
    def ksdensity(it, a):
        if not a:
            err("داده می‌خواهد: [f, xi, bw] = ksdensity(x)")
        X = numeric(a[0], "x")
        if X.size == 0:
            err("x ناتهی است")
        if min(X.shape) == 1:
            X = X.reshape(-1, 1)
            d = 1
        elif X.shape[1] == 2:
            d = 2
        else:
            err("x بردار (تک‌متغیره) یا ماتریس دو ستونی "
                "(دومتغیره) است")
        n0 = X.shape[0]
        if np.any(np.isinf(X)):
            err("x مقدار Inf دارد")

        rest = list(a[1:])
        pts_in = None
        if rest and text_of(rest[0]) is None:
            cand = numeric(rest[0], "pts")
            if cand.size:
                pts_in = cand
            rest = rest[1:]
        opts = parse_opts(rest)

        fun = text_opt(opts, "Function",
                       ("pdf", "cdf", "icdf", "survivor", "cumhazard"),
                       "pdf")
        bc = text_opt(opts, "BoundaryCorrection",
                      ("log", "reflection"), "log")
        if d == 2 and fun in ("icdf", "cumhazard"):
            err(f"'Function','{fun}' فقط برای دادهٔ تک‌متغیره است")
        if "PlotFcn" in opts:
            text_opt(opts, "PlotFcn",
                     ("surf", "contour", "plot3", "surfc"), "surf")
            if d == 1:
                err("'PlotFcn' فقط برای دادهٔ دومتغیره است")

        # ---- kernel ----
        kernel = "normal"
        custom = None
        if "Kernel" in opts:
            kv = opts["Kernel"]
            kt = text_of(kv)
            if kt is not None:
                name = kt.strip().lower()
                if name == "epanechinikov":
                    name = "epanechnikov"
                if name in ("normal", "box", "triangle",
                            "epanechnikov"):
                    kernel = name
                else:
                    custom = ("named", kt.strip())
            elif type(kv).__name__ == "FunctionHandle" \
                    or hasattr(kv, "name"):
                custom = ("handle", kv)
            else:
                err("'Kernel' نام هسته یا دستگیرهٔ تابع است")
        if custom is not None and fun == "icdf":
            err("هستهٔ سفارشی با 'Function','icdf' نمی‌آید")

        def kpdf(u):
            if custom is None:
                return kpdf_builtin(kernel, u)
            return custom_eval(u)

        def kcdf(u):
            if custom is None:
                return kcdf_builtin(kernel, u)
            return custom_eval(u)

        def custom_eval(u):
            kind, fn = custom
            try:
                if kind == "named":
                    out = it.call_named(fn, [u], 1)
                else:
                    out = it.call_handle(fn, [u], 1)
            except EvalError as e:
                err(f"هستهٔ سفارشی خطا داد: {e}")
            arr = numeric(out, "خروجی هستهٔ سفارشی")
            if arr.shape != u.shape:
                err("هستهٔ سفارشی باید آرایه‌ای هم‌اندازهٔ ورودی "
                    f"برگرداند ({u.shape}، نه {arr.shape})")
            return arr

        # ---- support per dimension ----
        bounds = [(-np.inf, np.inf)] * d
        if "Support" in opts:
            sv = opts["Support"]
            st_ = text_of(sv)
            if st_ is not None:
                s = st_.strip().lower()
                if s == "unbounded":
                    pass
                elif s == "positive":
                    bounds = [(0.0, np.inf)] * d
                else:
                    err("'Support' یکی از 'unbounded' و 'positive' "
                        "یا بردار [L U] است")
            else:
                S = numeric(sv, "'Support'")
                if d == 1:
                    if S.size != 2:
                        err("'Support' تک‌متغیره بردار [L U] است")
                    lo, hi = (float(v) for v in S.ravel())
                    if np.isnan(lo) or np.isnan(hi) or not lo < hi:
                        err("'Support' باید [L U] با L < U باشد")
                    bounds = [(lo, hi)]
                else:
                    if S.shape != (2, 2):
                        err("'Support' دومتغیره ماتریس "
                            "[L1 L2; U1 U2] است")
                    bounds = []
                    for j in range(2):
                        lo, hi = float(S[0, j]), float(S[1, j])
                        if np.isnan(lo) or np.isnan(hi) \
                                or not lo < hi:
                            err("'Support' باید در هر بعد L < U باشد")
                        bounds.append((lo, hi))
        bounded = [np.isfinite(lo) or np.isfinite(hi)
                   for lo, hi in bounds]
        log_mode = [bounded[j] and bc == "log" for j in range(d)]
        refl = [bounded[j] and bc == "reflection" for j in range(d)]

        # ---- weights / censoring (before NaN drop) ----
        w = np.ones(n0)
        if "Weights" in opts:
            wv = numeric(opts["Weights"], "'Weights'")
            if wv.size != n0 or min(wv.shape) != 1:
                err(f"'Weights' برداری به طول {n0} است")
            w = wv.ravel()
            if not np.all(np.isfinite(w)) or np.any(w < 0):
                err("'Weights' نامنفی و متناهی است")
        cens = None
        if "Censoring" in opts:
            if d == 2:
                err("'Censoring' فقط برای دادهٔ تک‌متغیره است")
            cv = numeric(opts["Censoring"], "'Censoring'")
            if cv.size != n0 or min(cv.shape) != 1:
                err(f"'Censoring' برداری به طول {n0} است")
            cens = cv.ravel()
            if not np.all(np.isin(cens, (0.0, 1.0))):
                err("'Censoring' بردار منطقی 0/1 است")
            cens = cens.astype(bool)

        keep = ~np.any(np.isnan(X), axis=1)
        X, w = X[keep], w[keep]
        if cens is not None:
            cens = cens[keep]
        n = X.shape[0]
        if n == 0:
            err("x پس از حذف NaN تهی است")
        if cens is not None:
            if cens.all():
                err("همهٔ مشاهده‌ها سانسورشده‌اند؛ برآوردی نیست")
            km = np.zeros(n)
            surv = 1.0
            xv = X[:, 0]
            for t in np.unique(xv[~cens]):
                at_risk = np.sum(xv >= t)
                events = np.sum((xv == t) & ~cens)
                km[(xv == t) & ~cens] = surv / at_risk
                surv *= 1.0 - events / at_risk
            w = w * km
        if w.sum() <= 0:
            err("'Weights' دست‌کم یک وزن مثبت می‌خواهد")
        w = w / w.sum()

        # ---- data inside support; estimation-space data Y ----
        Y = X.copy()
        for j in range(d):
            lo, hi = bounds[j]
            col = X[:, j]
            if log_mode[j]:
                if np.any(col <= lo) or np.any(col >= hi):
                    err("داده باید اکیداً درون 'Support' باشد "
                        "(تصحیح لگاریتمی)")
                if np.isinf(lo):        # (-inf, hi): log(hi - x)
                    Y[:, j] = np.log(hi - col)
                elif np.isinf(hi):      # (lo, inf): log(x - lo)
                    Y[:, j] = np.log(col - lo)
                else:
                    Y[:, j] = np.log((col - lo) / (hi - col))
            elif refl[j]:
                if np.any(col < lo) or np.any(col > hi):
                    err("داده باید درون 'Support' باشد")
        # reflected copies of Y (reflection dims only; Y == X there)
        copies = [Y]
        for j in range(d):
            if not refl[j]:
                continue
            lo, hi = bounds[j]
            grown = []
            for C in copies:
                grown.append(C)
                if np.isfinite(lo):
                    R = C.copy()
                    R[:, j] = 2 * lo - C[:, j]
                    grown.append(R)
                if np.isfinite(hi):
                    R = C.copy()
                    R[:, j] = 2 * hi - C[:, j]
                    grown.append(R)
            copies = grown

        # ---- bandwidth ----
        if "Bandwidth" in opts:
            bv = numeric(opts["Bandwidth"], "'Bandwidth'")
            if bv.size == 1:
                bw = np.full(d, float(bv.ravel()[0]))
            elif d == 2 and bv.size == 2 and min(bv.shape) == 1:
                bw = bv.ravel().astype(float)
            else:
                err("'Bandwidth' اسکالر مثبت است"
                    + (" یا بردار دو عضوی" if d == 2 else ""))
            if not np.all(np.isfinite(bw)) or np.any(bw <= 0):
                err("'Bandwidth' مثبت و متناهی است")
        else:
            bw = np.empty(d)
            for j in range(d):
                col = Y[:, j]
                sig = np.median(np.abs(col - np.median(col))) \
                    / MAD_NORM
                if sig == 0 and n > 1:
                    sig = float(np.std(col, ddof=1))
                if sig == 0 or not np.isfinite(sig):
                    err("پهنای باند پیش‌فرض از دادهٔ ثابت یا "
                        "تک‌مشاهده‌ای درنمی‌آید؛ 'Bandwidth' را "
                        "صریح بده")
                bw[j] = sig * (4.0 / ((d + 2) * n)) ** (1.0 / (d + 4))

        # ---- evaluation points ----
        num_points = None
        if "NumPoints" in opts:
            if d == 2:
                err("'NumPoints' فقط برای دادهٔ تک‌متغیره است")
            nv = numeric(opts["NumPoints"], "'NumPoints'")
            if nv.size != 1 or not np.isfinite(nv.ravel()[0]) \
                    or nv.ravel()[0] < 1 \
                    or nv.ravel()[0] != int(nv.ravel()[0]):
                err("'NumPoints' عدد صحیح مثبت است")
            num_points = int(nv.ravel()[0])
            if pts_in is not None:
                err("'NumPoints' با نقاط صریح pts نمی‌آید")

        def inv_transform(j, t):
            lo, hi = bounds[j]
            if np.isinf(lo):
                return hi - np.exp(t)
            if np.isinf(hi):
                return lo + np.exp(t)
            e = np.exp(t)
            return (lo + hi * e) / (1 + e)

        if pts_in is not None:
            if d == 1:
                if min(pts_in.shape) != 1:
                    err("pts تک‌متغیره بردار است")
                pts_shape = pts_in.shape
                P = pts_in.reshape(-1, 1)
            else:
                if pts_in.shape[1] != 2:
                    err("pts دومتغیره ماتریس دو ستونی است")
                pts_shape = (pts_in.shape[0], 1)
                P = pts_in
        elif fun == "icdf":
            k = num_points or 100
            P = (np.arange(1, k + 1) / (k + 1)).reshape(-1, 1)
            pts_shape = P.shape
        elif d == 1:
            k = num_points or 100
            grid = np.linspace(Y[:, 0].min() - 3 * bw[0],
                               Y[:, 0].max() + 3 * bw[0], k)
            if log_mode[0]:
                P = inv_transform(0, grid).reshape(-1, 1)
            elif refl[0]:
                lo, hi = bounds[0]
                P = np.clip(grid, lo, hi).reshape(-1, 1)
            else:
                P = grid.reshape(-1, 1)
            pts_shape = P.shape
        else:
            grids = []
            for j in range(2):
                g = np.linspace(Y[:, j].min() - 3 * bw[j],
                                Y[:, j].max() + 3 * bw[j], 30)
                if log_mode[j]:
                    g = inv_transform(j, g)
                elif refl[j]:
                    g = np.clip(g, *bounds[j])
                grids.append(g)
            P = np.array([[a, b] for b in grids[1] for a in grids[0]])
            pts_shape = (P.shape[0], 1)

        # ---- core estimators on estimation-space points Q ----
        def estimate(Q, cdf):
            """Weighted product-kernel estimate at rows of Q,
            summed over reflected copies.  Q may hold +-inf."""
            m = Q.shape[0]
            out = np.zeros(m)
            block = max(1, int(4_000_000 // max(n, 1)))
            g = kcdf if cdf else kpdf
            for s in range(0, m, block):
                Qb = Q[s:s + block]
                acc = np.zeros(Qb.shape[0])
                for C in copies:
                    prod = None
                    for j in range(d):
                        u = (Qb[:, j][:, None] - C[:, j][None, :]) \
                            / bw[j]
                        part = g(u)
                        prod = part if prod is None else prod * part
                    acc += prod @ w
                out[s:s + block] = acc
            if not cdf:
                out = out / np.prod(bw)
            return out

        def to_estimation(P):
            """Original-scale pts -> estimation space + inside mask
            + log Jacobian (pdf).  Outside-support rows get
            +-inf coordinates so kernel limits apply."""
            Q = P.copy()
            jac = np.ones(P.shape[0])
            inside = np.ones(P.shape[0], bool)
            for j in range(d):
                lo, hi = bounds[j]
                col = P[:, j]
                if log_mode[j]:
                    ins = (col > lo) & (col < hi)
                    inside &= ins
                    safe = np.where(ins, col, np.nan)
                    if np.isinf(lo):
                        Q[:, j] = np.where(col >= hi, -np.inf,
                                           np.log(hi - safe))
                        jac *= np.where(ins, 1.0 / (hi - safe), 1.0)
                    elif np.isinf(hi):
                        Q[:, j] = np.where(col <= lo, -np.inf,
                                           np.log(safe - lo))
                        jac *= np.where(ins, 1.0 / (safe - lo), 1.0)
                    else:
                        Q[:, j] = np.where(
                            col <= lo, -np.inf,
                            np.where(col >= hi, np.inf,
                                     np.log((safe - lo)
                                            / (hi - safe))))
                        jac *= np.where(
                            ins, (hi - lo) / ((safe - lo)
                                              * (hi - safe)), 1.0)
                elif refl[j]:
                    inside &= (col >= lo) & (col <= hi)
                    Q[:, j] = np.clip(col, lo, hi)
            return Q, inside, jac

        def cdf_at(P):
            Q, _, _ = to_estimation(P)
            refl_dims = [j for j in range(d) if refl[j]]
            if not refl_dims:
                return estimate(Q, cdf=True)
            # documented boundary subtraction, inclusion-exclusion
            total = np.zeros(P.shape[0])
            for mask in range(1 << len(refl_dims)):
                Qq = Q.copy()
                bits = 0
                for t, j in enumerate(refl_dims):
                    if mask & (1 << t):
                        Qq[:, j] = bounds[j][0]
                        bits += 1
                total += (-1) ** bits * estimate(Qq, cdf=True)
            below = np.zeros(P.shape[0], bool)
            for j in refl_dims:
                below |= P[:, j] < bounds[j][0]
            return np.where(below, 0.0, total)

        # ---- dispatch on Function ----
        if fun == "icdf":
            p = P[:, 0]
            if not np.all(np.isfinite(p)) or np.any(p < 0) \
                    or np.any(p > 1):
                err("نقاط 'icdf' احتمال‌هایی میان 0 و 1 هستند")
            lo_b, hi_b = bounds[0]
            f = np.empty(len(p))
            # bracket in original scale (reflection cdf is flat
            # beyond the support, so cap the search there)
            span_lo = X[:, 0].min() - 40 * bw[0] if not log_mode[0] \
                else lo_b
            span_hi = X[:, 0].max() + 40 * bw[0] if not log_mode[0] \
                else hi_b
            if refl[0]:
                span_lo = max(span_lo, lo_b) if np.isfinite(lo_b) \
                    else span_lo
                span_hi = min(span_hi, hi_b) if np.isfinite(hi_b) \
                    else span_hi
            for i, q in enumerate(p):
                if q == 0:
                    f[i] = lo_b
                    continue
                if q == 1:
                    f[i] = hi_b
                    continue
                lo_t, hi_t = span_lo, span_hi
                if log_mode[0]:
                    # bisect in transformed space
                    ylo = Y[:, 0].min() - 40 * bw[0]
                    yhi = Y[:, 0].max() + 40 * bw[0]
                    for _ in range(200):
                        mid = 0.5 * (ylo + yhi)
                        cm = cdf_at(inv_transform(
                            0, np.array([[mid]])))[0]
                        if cm < q:
                            ylo = mid
                        else:
                            yhi = mid
                    f[i] = inv_transform(0, 0.5 * (ylo + yhi))
                else:
                    for _ in range(200):
                        mid = 0.5 * (lo_t + hi_t)
                        cm = cdf_at(np.array([[mid]]))[0]
                        if cm < q:
                            lo_t = mid
                        else:
                            hi_t = mid
                    f[i] = 0.5 * (lo_t + hi_t)
            xi = P.reshape(pts_shape)
            return multi_out(it, [f.reshape(pts_shape), xi,
                                  bw.reshape(1, -1) if d == 2
                                  else np.array([[bw[0]]])])

        if fun == "pdf":
            Q, inside, jac = to_estimation(P)
            f = estimate(Q, cdf=False) * jac
            f = np.where(inside, f, 0.0)
            f = np.where(np.any(np.isnan(P), axis=1), np.nan, f)
        else:
            F = cdf_at(P)
            F = np.where(np.any(np.isnan(P), axis=1), np.nan, F)
            if fun == "cdf":
                f = F
            elif fun == "survivor":
                f = 1.0 - F
            else:  # cumhazard
                with np.errstate(divide="ignore", invalid="ignore"):
                    f = -np.log(1.0 - F)
        xi = P if d == 2 else P.reshape(pts_shape)
        return multi_out(it, [f.reshape(pts_shape), xi,
                              bw.reshape(1, -1) if d == 2
                              else np.array([[bw[0]]])])

    cat = "آمار و احتمال"
    return {
        "ksdensity": (ksdensity,
                      "[f, xi, bw] = ksdensity(x, pts, 'Kernel', "
                      "kernel, 'Bandwidth', bw, 'Function', fun, "
                      "'Support', support)\n"
                      "برآورد چگالی هسته‌ای نمونهٔ x (بردار "
                      "تک‌متغیره یا ماتریس دو ستونی دومتغیره) در "
                      "نقاط pts یا شبکهٔ پیش‌فرض ۱۰۰ نقطه‌ای؛ "
                      "kernel یکی از 'normal' و 'box' و "
                      "'triangle' و 'epanechnikov' یا دستگیرهٔ "
                      "تابع سفارشی است و همگی انحراف معیار واحد "
                      "دارند. 'Bandwidth' پهنای پنجرهٔ هموارسازی "
                      "است (پیش‌فرض: قاعدهٔ مرجع نرمال با مقیاس "
                      "MAD) و bw همان را برمی‌گرداند. 'Function' "
                      "یکی از 'pdf' و 'cdf' و 'survivor' و "
                      "'icdf' و 'cumhazard' است؛ 'Support' یکی "
                      "از 'unbounded' و 'positive' و [L U] با "
                      "تصحیح مرزی 'BoundaryCorrection' لگاریتمی "
                      "(پیش‌فرض) یا بازتابی؛ 'Weights' وزن "
                      "مشاهده‌ها و 'Censoring' سانسور راست با "
                      "وزن‌های کاپلان-مایر است. مشاهدهٔ NaN "
                      "نادیده گرفته می‌شود.\n"
                      "مثال: [f, xi] = ksdensity([0.1; -0.5; 1.2; "
                      "0.3; -1.1; 0.8; -0.2; 0.4; 1.5; -0.7])",
                      (-1, 3), cat),
    }
