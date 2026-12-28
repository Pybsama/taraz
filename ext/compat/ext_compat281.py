"""Plan-2 step 281 (Lane 1): closes fuzz278 defects D1-D4.

D1: MathWorks unifit CI half-width is span*(alpha^(-1/n)-1) (doc
example n=100, alpha=0.01, span 4.7935, half-width 0.2259); Taraz
used (alpha/2)^(-1/(n-1))-1, ~17% wider there.  Fixed in unifit
and in mle 'uniform', whose parmci is [[a-w, b], [a, b+w]].
D2: binofit pci is k-by-2 (k = numel of the broadcast x/n, in
column-major order) and elements of r may be noninteger
(Clopper-Pearson beta quantiles at the noninteger r).  The exact
scalar integer form delegates to the original unchanged.
D3: mle(data) defaults to the normal distribution (also with
only alpha/censoring/frequency options), and the documented
names 'extreme value', 'generalized extreme value',
'generalized pareto' (with 'theta'), 'negative binomial',
'logistic' and 'tlocationscale' are accepted.  The first four
delegate to evfit/gevfit/gpfit/nbinfit; logistic [mu, sigma] and
t location-scale [mu, sigma, nu] have no *fit in Taraz, so their
MLE is computed here (right censoring and frequency honoured,
parmci asymptotic from the observed information, log scale for
positive parameters).  Other documented names (rician,
nakagami, ...) stay unimplemented and error.
D4: alpha in the closed interval [0, 1] for normfit, unifit and
binofit (the three catalogued in fuzz278-fa.md): alpha=0 gives
the trivially-wide interval, alpha=1 the degenerate/formula
limit.  unifit also accepts a matrix, fitted column by column:
ahat/bhat are 1-by-ncols rows, aci/bci 2-by-ncols, NaN dropped
per column.

Exact forms delegate to the captured originals: normfit and
binofit (scalar integer) at alpha in (0, 1), and mle for the
nine previously known names (uniform parmhat) and custom
pdf/nloglf.  unifit is recomputed because its CI formula
changes at every alpha; its censoring/frequency extension and
error messages mirror the original.

Witness: fuzz278_scratch.py, seeds 278278/2718/42, 273
mismatches / 9,093 cases before this module (unifit-ci 216,
binofit 3+3, mle 3+18, alpha 6, unifit-matrix 3); guard
test_compat281 (12 of 13 methods red before).  D5/D6 (gpfit
degenerate parmci, Inf data, gevfit NaN/statset, gevfit
irregular shape) stay catalogued.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(msg):
        raise EvalError(msg)

    def call_orig(it, name, args, nout):
        """Original builtin with a forced output count, as a list."""
        stack = getattr(it, "_nout_stack", None)
        if stack is None:
            out = ORIG[name](it, list(args))
            return list(out) if type(out).__name__ == "MultiOut" \
                else [out]
        stack.append(nout)
        try:
            out = ORIG[name](it, list(args))
        finally:
            stack.pop()
        return list(out) if type(out).__name__ == "MultiOut" \
            else [out]

    def numeric(v):
        """float ndarray, or None when the original must judge it."""
        if text_of(v) is not None:
            return None
        try:
            a = np.asarray(H["as_array"](v))
        except EvalError:
            return None
        if a.dtype == object or np.iscomplexobj(a):
            return None
        try:
            return a.astype(float)
        except (TypeError, ValueError):
            return None

    def is_empty(v):
        a = numeric(v)
        return a is not None and a.size == 0

    def scalar_alpha(v):
        """alpha value, None for empty, 'bad' for non-scalar/text."""
        if is_empty(v):
            return None
        a = numeric(v)
        if a is None or a.size != 1:
            return "bad"
        return float(a.ravel()[0])

    def vec_arg(name, v, what):
        a = numeric(v)
        if a is None or a.ndim != 2 or a.size == 0 \
                or min(a.shape) != 1:
            err(f"{name}: {what} بردار عددی ناتهی است")
        return a.ravel(order="F")

    # ---------------------------------------------------------- D4
    def normfit(it, a):
        if len(a) >= 2:
            alpha = scalar_alpha(a[1])
            if alpha in (0.0, 1.0):
                # parmhat (and every validation) from the original
                # at a valid alpha; only the interval is replaced.
                mu_a, sg_a = call_orig(
                    it, "normfit",
                    [a[0], np.array([[0.05]])] + list(a[2:]), 2)
                mu = float(np.asarray(mu_a, float).ravel()[0])
                sg = float(np.asarray(sg_a, float).ravel()[0])
                censored = False
                if len(a) > 2 and not is_empty(a[2]):
                    carr = numeric(a[2])
                    censored = carr is not None \
                        and bool(np.any(carr != 0))
                if alpha == 0.0:
                    muci = np.array([[-np.inf], [np.inf]])
                    sgci = np.array([[0.0], [np.inf]])
                elif censored:
                    muci = np.array([[mu], [mu]])
                    sgci = np.array([[sg], [sg]])
                else:
                    # t quantile at 1-alpha/2 = 0.5 is 0; sigma
                    # bounds both use the chi-square median pivot.
                    x = vec_arg("normfit", a[0], "داده")
                    freq = np.ones(len(x))
                    if len(a) > 3 and not is_empty(a[3]):
                        freq = vec_arg("normfit", a[3], "freq")
                    n = float(np.sum(freq[~np.isnan(x)]))
                    from scipy.special import chdtri
                    med = sg * math.sqrt(
                        (n - 1) / float(chdtri(n - 1, 0.5)))
                    muci = np.array([[mu], [mu]])
                    sgci = np.array([[med], [med]])
                return multi_out(it, [np.array([[mu]]),
                                      np.array([[sg]]),
                                      muci, sgci])
        return ORIG["normfit"](it, a)

    # ------------------------------------------------------- D1+D4
    def unifit(it, a):
        if not a or len(a) > 4:
            return ORIG["unifit"](it, a)
        data = numeric(a[0])
        if data is None or data.ndim != 2 or data.size == 0:
            return ORIG["unifit"](it, a)
        alpha = 0.05
        if len(a) > 1:
            av = scalar_alpha(a[1])
            if av == "bad":
                return ORIG["unifit"](it, a) \
                    if min(data.shape) == 1 else \
                    err("unifit: alpha اسکالر است")
            if av is not None:
                alpha = av
                if not 0 <= alpha <= 1:
                    err("unifit: alpha میان 0 و 1 است")
        matrix = min(data.shape) > 1
        if matrix:
            if (len(a) > 2 and not is_empty(a[2])) \
                    or (len(a) > 3 and not is_empty(a[3])):
                err("unifit: censoring و freq برای دادهٔ ماتریسی "
                    "پذیرفته نیست")
            cols = []
            for j in range(data.shape[1]):
                col = data[:, j]
                cols.append(col[~np.isnan(col)])
            if any(len(c) < 2 for c in cols):
                err("unifit: دست‌کم دو مشاهده لازم است")
            lo = np.array([c.min() for c in cols])
            hi = np.array([c.max() for c in cols])
            ns = np.array([len(c) for c in cols], float)
        else:
            x = data.ravel(order="F")
            if len(a) > 2 and not is_empty(a[2]):
                cens = vec_arg("unifit", a[2], "censoring")
                if len(cens) != len(x) or np.any(
                        (cens != 0) & (cens != 1)):
                    err("unifit: censoring بردار 0/1 هم‌اندازهٔ "
                        "داده است (1 یعنی سانسور راست)")
                if np.any(cens):
                    err("unifit: سانسور برای این توزیع پذیرفته "
                        "نیست")
            if len(a) > 3 and not is_empty(a[3]):
                freq = vec_arg("unifit", a[3], "freq")
                if len(freq) != len(x) or np.any(freq < 0) \
                        or np.any(freq != np.floor(freq)):
                    err("unifit: freq شمار تکرار نامنفی هر "
                        "مشاهده است")
                x = np.repeat(x, freq.astype(int))
            x = x[~np.isnan(x)]
            if len(x) < 2:
                err("unifit: دست‌کم دو مشاهده لازم است")
            lo = np.array([x.min()])
            hi = np.array([x.max()])
            ns = np.array([len(x)], float)
        if np.any(hi == lo):
            err("unifit: داده ثابت است؛ بازه صفر می‌شود")
        if alpha == 0.0:
            t = np.full_like(ns, np.inf)
        elif alpha == 1.0:
            t = np.zeros_like(ns)
        else:
            t = alpha ** (-1.0 / ns) - 1.0
        w = (hi - lo) * t
        return multi_out(it, [lo.reshape(1, -1), hi.reshape(1, -1),
                              np.vstack([lo - w, lo]),
                              np.vstack([hi, hi + w])])

    # ------------------------------------------------------- D2+D4
    def binofit(it, a):
        if len(a) < 2 or len(a) > 3:
            return ORIG["binofit"](it, a)
        xs, ns = numeric(a[0]), numeric(a[1])
        if xs is None or ns is None or xs.ndim > 2 or ns.ndim > 2:
            return ORIG["binofit"](it, a)
        alpha = 0.05
        if len(a) > 2:
            av = scalar_alpha(a[2])
            if av == "bad":
                return ORIG["binofit"](it, a)
            if av is not None:
                alpha = av
        # exact form delegates: scalar integer r, alpha in (0, 1)
        try:
            xb, nb = np.broadcast_arrays(xs, ns)
        except ValueError:
            return ORIG["binofit"](it, a)
        if xb.size == 1 and 0 < alpha < 1 \
                and float(xb.ravel()[0]) == np.floor(xb.ravel()[0]):
            return ORIG["binofit"](it, a)
        if not 0 <= alpha <= 1:
            err("binofit: alpha میان 0 و 1 است")
        if np.any(nb < 1) or np.any(xb < 0) or np.any(xb > nb) \
                or np.any(nb != np.floor(nb)):
            err("binofit: x شمار موفقیت میان 0 و n است و n "
                "شمار آزمایش صحیح مثبت است")
        from scipy.special import betaincinv
        with np.errstate(invalid="ignore", divide="ignore"):
            lo = np.where(
                xb == 0, 0.0,
                betaincinv(np.maximum(xb, 1e-300), nb - xb + 1,
                           alpha / 2))
            hi = np.where(
                xb == nb, 1.0,
                betaincinv(xb + 1, np.maximum(nb - xb, 1e-300),
                           1 - alpha / 2))
        pci = np.column_stack([lo.ravel(order="F"),
                               hi.ravel(order="F")])
        return multi_out(it, [np.asarray(xb / nb, float), pci])

    # ---------------------------------------------------------- D3
    OLD_NAMES = {"beta", "exponential", "gamma", "lognormal",
                 "normal", "poisson", "rayleigh", "uniform",
                 "weibull"}
    MLE_OPTS = ("distribution", "pdf", "cdf", "nloglf", "start",
                "alpha", "censoring", "frequency", "lowerbound",
                "upperbound", "options", "theta")

    def mle_data(opts, data_v):
        """(x, cens) expanded by frequency, NaN dropped, as the
        original mle parser does."""
        x = vec_arg("mle", data_v, "داده")
        cens = np.zeros(len(x))
        if "censoring" in opts and not is_empty(opts["censoring"]):
            cens = vec_arg("mle", opts["censoring"], "censoring")
            if len(cens) != len(x) or np.any(
                    (cens != 0) & (cens != 1)):
                err("mle: censoring بردار 0/1 هم‌اندازهٔ داده "
                    "است (1 یعنی سانسور راست)")
        if "frequency" in opts and not is_empty(opts["frequency"]):
            freq = vec_arg("mle", opts["frequency"], "frequency")
            if len(freq) != len(x) or np.any(freq < 0) \
                    or np.any(freq != np.floor(freq)):
                err("mle: freq شمار تکرار نامنفی هر مشاهده است")
            x = np.repeat(x, freq.astype(int))
            cens = np.repeat(cens, freq.astype(int))
        keep = ~np.isnan(x)
        x, cens = x[keep], cens[keep]
        if len(x) < 2:
            err("mle: دست‌کم دو مشاهده لازم است")
        return x, cens

    def mle_alpha(opts):
        if "alpha" not in opts or is_empty(opts["alpha"]):
            return 0.05
        av = scalar_alpha(opts["alpha"])
        if av == "bad" or av is None or not 0 < av < 1:
            err("mle: alpha میان 0 و 1 است")
        return av

    def asymp_ci(parm, nll, alpha, log_mask):
        from scipy.special import ndtri
        parm = np.asarray(parm, float)
        log_mask = np.asarray(log_mask, bool)
        q0 = parm.copy()
        q0[log_mask] = np.log(parm[log_mask])

        def nll_q(q):
            return nll(np.where(log_mask, np.exp(q), q))
        steps = 1e-5 * np.maximum(1.0, np.abs(q0))
        f0 = nll_q(q0)
        k = len(parm)
        hess = np.zeros((k, k))
        for i in range(k):
            ei = np.zeros(k)
            ei[i] = steps[i]
            hess[i, i] = (nll_q(q0 + ei) - 2 * f0
                          + nll_q(q0 - ei)) / steps[i] ** 2
            for j in range(i + 1, k):
                ej = np.zeros(k)
                ej[j] = steps[j]
                hess[i, j] = hess[j, i] = (
                    nll_q(q0 + ei + ej) - nll_q(q0 + ei - ej)
                    - nll_q(q0 - ei + ej) + nll_q(q0 - ei - ej)) \
                    / (4 * steps[i] * steps[j])
        try:
            cov = np.linalg.inv(hess)
            se = np.sqrt(np.maximum(np.diag(cov), 0.0))
        except np.linalg.LinAlgError:
            se = np.full(k, np.nan)
        z = float(ndtri(1 - alpha / 2))
        lo, hi = q0 - z * se, q0 + z * se
        return np.vstack([np.where(log_mask, np.exp(lo), lo),
                          np.where(log_mask, np.exp(hi), hi)])

    def mle_logistic_t(it, key, opts, data_v):
        alpha = mle_alpha(opts)
        x, cens = mle_data(opts, data_v)
        if not np.any(cens == 0) or np.std(x[cens == 0]) == 0:
            err("mle: داده ثابت یا همه سانسور است")
        from scipy.optimize import minimize
        from scipy.special import gammaln
        obs, cen = x[cens == 0], x[cens == 1]
        med = float(np.median(obs))
        spread = max(float(np.std(obs)), 1e-6)

        if key == "logistic":
            def nll(parm):
                mu, sigma = parm
                if sigma <= 0:
                    return 1e100
                z = (obs - mu) / sigma
                out = float(np.sum(math.log(sigma) + z
                                   + 2 * np.logaddexp(0, -z)))
                if len(cen):
                    out += float(np.sum(np.logaddexp(
                        0, (cen - mu) / sigma)))
                return out
            starts = [[med, math.log(spread * math.sqrt(3)
                                     / math.pi)]]
            unpack = lambda q: np.array([q[0], math.exp(q[1])])
            log_mask = [False, True]
        else:  # tlocationscale: [mu, sigma, nu]
            from scipy import stats as _st

            def nll(parm):
                mu, sigma, nu = parm
                if sigma <= 0 or nu <= 0:
                    return 1e100
                z = (obs - mu) / sigma
                out = float(-np.sum(
                    gammaln((nu + 1) / 2) - gammaln(nu / 2)
                    - 0.5 * math.log(nu * math.pi) - math.log(sigma)
                    - (nu + 1) / 2 * np.log1p(z ** 2 / nu)))
                if len(cen):
                    out -= float(np.sum(_st.t.logsf(
                        (cen - mu) / sigma, nu)))
                return out
            starts = [[med, math.log(spread * 0.7), math.log(nu0)]
                      for nu0 in (1.0, 3.0, 5.0, 10.0, 30.0)]
            unpack = lambda q: np.array(
                [q[0], math.exp(q[1]), math.exp(q[2])])
            log_mask = [False, True, True]

        best = None
        for start in starts:
            res = minimize(lambda q: nll(unpack(q)),
                           np.array(start, float),
                           method="Nelder-Mead",
                           options={"xatol": 1e-11, "fatol": 1e-11,
                                    "maxiter": 10000,
                                    "maxfev": 10000})
            # one polish from the optimum, as _df51_optimise does
            res2 = minimize(lambda q: nll(unpack(q)), res.x,
                            method="Nelder-Mead",
                            options={"xatol": 1e-12, "fatol": 1e-12,
                                     "maxiter": 10000,
                                     "maxfev": 10000})
            if res2.fun < res.fun:
                res = res2
            if best is None or res.fun < best.fun:
                best = res
        if best is None or not math.isfinite(best.fun) \
                or best.fun >= 1e99:
            err("mle: بهینه‌سازی همگرا نشد؛ 'start' را نزدیک‌تر "
                "بگیر")
        parm = unpack(best.x)
        ci = asymp_ci(parm, nll, alpha, log_mask)
        return multi_out(it, [parm.reshape(1, -1), ci])

    def mle(it, a):
        if not a:
            return ORIG["mle"](it, a)
        try:
            opts = H["name_value"]("mle", list(a[1:]), MLE_OPTS)
        except EvalError:
            return ORIG["mle"](it, a)
        if "distribution" not in opts:
            if "pdf" in opts or "nloglf" in opts \
                    or "start" in opts or "theta" in opts:
                return ORIG["mle"](it, a)
            # D3: default distribution is normal
            return ORIG["mle"](
                it, [a[0], "distribution", "normal"]
                + list(a[1:]))
        key = opts["distribution"]
        key = key.strip().lower() if isinstance(key, str) else None
        if key in OLD_NAMES:
            if "theta" in opts:
                return ORIG["mle"](it, a)
            if key != "uniform":
                return ORIG["mle"](it, a)
            # D1: uniform parmhat from the original, CI formula
            # span*(alpha^(-1/n)-1) with n after freq/NaN.
            parm_a, _ci = call_orig(it, "mle", a, 2)
            parm = np.asarray(parm_a, float).ravel()
            x, _cens = mle_data(opts, a[0])
            alpha = mle_alpha(opts)
            w = (parm[1] - parm[0]) * (alpha ** (-1.0 / len(x))
                                       - 1.0)
            ci = np.array([[parm[0] - w, parm[1]],
                           [parm[0], parm[1] + w]])
            return multi_out(it, [parm.reshape(1, -1), ci])
        if key in ("logistic", "tlocationscale"):
            if "theta" in opts:
                return ORIG["mle"](it, a)
            return mle_logistic_t(it, key, opts, a[0])
        if key not in ("extreme value",
                       "generalized extreme value",
                       "generalized pareto",
                       "negative binomial"):
            err("mle: توزیع شناخته نیست؛ یکی از "
                + "، ".join(sorted(OLD_NAMES))
                + "، extreme value، generalized extreme value، "
                "generalized pareto، negative binomial، "
                "logistic، tlocationscale")
        if key != "generalized pareto" and "theta" in opts:
            return ORIG["mle"](it, a)
        alpha = mle_alpha(opts)
        alpha_a = np.array([[alpha]])
        if key == "extreme value":
            # evfit takes (data, alpha, censoring, freq) directly
            args = [a[0], alpha_a,
                    opts.get("censoring", np.empty((0, 0))),
                    opts.get("frequency", np.empty((0, 0)))]
            parm, ci = call_orig(it, "evfit", args, 2)
            return multi_out(it, [parm, ci])
        x, cens = mle_data(opts, a[0])
        if np.any(cens):
            err(f"mle: سانسور برای توزیع '{key}' پذیرفته نیست")
        col = x.reshape(-1, 1)
        if key == "generalized extreme value":
            parm, ci = call_orig(it, "gevfit", [col, alpha_a], 2)
        elif key == "generalized pareto":
            theta = 0.0
            if "theta" in opts:
                tv = scalar_alpha(opts["theta"])
                if tv == "bad" or tv is None:
                    err("mle: theta اسکالر است")
                theta = tv
            parm, ci = call_orig(
                it, "gpfit",
                [col, alpha_a, np.array([[theta]])], 2)
        else:  # negative binomial
            parm, ci = call_orig(it, "nbinfit", [col, alpha_a], 2)
        return multi_out(it, [parm, ci])

    S = {}
    for name, fn in (("normfit", normfit), ("unifit", unifit),
                     ("binofit", binofit), ("mle", mle)):
        S[name] = (fn, HELP[name], ARITY[name], CATEGORY[name])
    S["unifit"] = (
        unifit,
        "[ahat, bhat, aci, bci] = unifit(x, alpha)\n"
        "برازش یکنواخت: ahat کمینه و bhat بیشینهٔ نمونه است و "
        "نیم‌پهنای بازه‌ها span*(alpha^(-1/n)-1) است، چنان‌که "
        "aci سقفش خود ahat و bci کفش خود bhat است. x ماتریسی "
        "ستون‌به‌ستون برازش می‌شود: ahat و bhat سطر 1 در شمار "
        "ستون‌ها و aci و bci ماتریس 2 در شمار ستون‌هاست. alpha "
        "در بازهٔ بستهٔ [0,1] پذیرفته است (پیش‌فرض 0.05).\n"
        "مثال: [a, b, aci, bci] = unifit([2 5 3 9 4])",
        ARITY["unifit"], CATEGORY["unifit"])
    S["binofit"] = (
        binofit,
        "[phat, pci] = binofit(x, n, alpha)\n"
        "برازش دوجمله‌ای: phat برابر x/n و pci بازهٔ دقیق "
        "کلاپر-پیرسون در سطح 1-alpha است؛ pci ماتریس k در 2 "
        "است (k شمار عناصر x) و عناصر x می‌توانند غیرصحیح "
        "باشند. alpha در بازهٔ بستهٔ [0,1] پذیرفته است "
        "(پیش‌فرض 0.05).\n"
        "مثال: [p, ci] = binofit(3, 10)",
        ARITY["binofit"], CATEGORY["binofit"])
    S["mle"] = (
        mle,
        "[phat, pci] = mle(data, 'distribution', name)  یا  "
        "mle(data, 'pdf', @f, 'start', s)\n"
        "برآورد بیشینهٔ درست‌نمایی: بی‌نام توزیع، نرمال است. "
        "توزیع نام‌دار یکی از 'normal' و 'exponential' و "
        "'gamma' و 'beta' و 'lognormal' و 'weibull' و "
        "'poisson' و 'uniform' و 'rayleigh' و 'extreme value' "
        "و 'generalized extreme value' و 'generalized pareto' "
        "(با 'theta') و 'negative binomial' و 'logistic' "
        "([mu sigma]) و 'tlocationscale' ([mu sigma nu]) است؛ "
        "یا چگالی کاربر با 'pdf' و نقطهٔ شروع 'start' یا "
        "'nloglf' با امضای @(params, data). گزینه‌های 'alpha' "
        "و 'censoring' و 'frequency' و 'lowerbound' و "
        "'upperbound' و 'cdf' هم پذیرفته‌اند و pci بازهٔ "
        "مجانبی است مگر نمایی و پواسون و یکنواخت که دقیق‌اند.\n"
        "مثال: [p, ci] = mle([1 2 3 4 5], 'distribution', "
        "'normal')",
        ARITY["mle"], CATEGORY["mle"])
    return S
