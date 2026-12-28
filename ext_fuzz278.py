"""Plan-2 step 278 (Lane 2): MLE distribution-fitting family fuzz.

Witness: fuzz278_scratch.py, seeds 278278/2718/42, 8,677 cases
against scipy.stats fit (MathWorks-fixed parameters), analytic
exact CIs, an independent profile-likelihood root, independent
censored-likelihood optimisation and the MathWorks contract.
487 mismatches before this module; the missing-name class fixed
here is nbinfit (documented MathWorks name, undefined) plus
weibfit (alias completing Taraz's existing weibpdf/weibcdf/
weibinv/weibstat/weiblike family; MathWorks' documented name is
wblfit).  Everything else is catalogued in fuzz278-fa.md because
an ext_fuzz module cannot override existing names: unifit CI
formula, binofit vector pci shape / noninteger r, mle default
and distribution-name coverage, alpha closed interval, unifit
matrix data, gpfit degenerate parmci, Inf data, gevfit NaN
(Lane 1 owns gevfit order this run; catalogue only).

nbinfit: [phat, pci] = nbinfit(data, alpha, options).  phat is
[r, p] (successes, success probability; failures before r
successes, as nbinpdf).  MLE by profile likelihood: p = r/(r+mean)
and r solves mean(psi(r+x)-psi(r)) + log(r/(r+mean)) = 0.
pci is the raw-scale Wald interval from the observed information,
matching the symmetric pci in the MathWorks example.  Sample
variance <= mean has no MLE (MathWorks directs to poissfit) and
errors.  options (statset struct) is accepted and ignored: the
profile root is exact, there is no iteration to tune.
weibfit mirrors wblfit(data, alpha, censoring, freq): [scale,
shape] MLE (profile root for shape under right censoring),
parmci log-scale Wald from the observed information.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    cat = "آمار و احتمال"

    def err(msg):
        raise EvalError(msg)

    def vec(name, v):
        if H["text_of"](v) is not None:
            err(f"{name}: داده بردار عددی است، نه رشته")
        try:
            a = np.asarray(H["as_array"](v))
        except EvalError:
            err(f"{name}: داده بردار عددی است")
        if a.ndim != 2 or a.size == 0 or min(a.shape) != 1:
            err(f"{name}: داده بردار ناتهی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: داده باید حقیقی باشد")
            a = a.real
        return np.asarray(a, dtype=float).ravel(order="F")

    def scalar_of(name, what, v):
        a = vec(name, v)
        if a.size != 1:
            err(f"{name}: {what} اسکالر است")
        return float(a[0])

    def is_empty(v):
        try:
            a = np.asarray(H["as_array"](v))
        except EvalError:
            return False
        return a.size == 0

    def asymp_ci(parm, nll, alpha, log_mask):
        """Wald CI from numeric observed information; log scale for
        positive parameters when log_mask, raw scale otherwise."""
        from scipy.special import ndtri
        parm = np.asarray(parm, float)
        k = len(parm)
        log_mask = np.asarray(log_mask, bool)
        q0 = np.where(log_mask, np.log(parm), parm)

        def nll_q(q):
            return nll(np.where(log_mask, np.exp(q), q))
        steps = 1e-5 * np.maximum(1.0, np.abs(q0))
        f0 = nll_q(q0)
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

    def nbinfit(it, a):
        if not 1 <= len(a) <= 3:
            err("nbinfit(data, alpha, options) می‌خواهد")
        x = vec("nbinfit", a[0])
        x = x[~np.isnan(x)]
        if len(x) < 2:
            err("nbinfit: دست‌کم دو مشاهده لازم است")
        if np.any(~np.isfinite(x)) or np.any(x < 0) \
                or np.any(x != np.floor(x)):
            err("nbinfit: داده شمارش صحیح نامنفی است")
        alpha = 0.05
        if len(a) > 1 and not is_empty(a[1]):
            alpha = scalar_of("nbinfit", "alpha", a[1])
            if not 0 < alpha < 1:
                err("nbinfit: alpha میان 0 و 1 است")
        # a[2] options struct: accepted, no iteration to tune.
        mean = float(np.mean(x))
        var = float(np.var(x, ddof=1))
        if mean == 0 or var <= mean:
            err("nbinfit: واریانس نمونه از میانگین بزرگ‌تر نیست؛ "
                "MLE ندارد، poissfit به کار برید")
        from scipy.optimize import brentq
        from scipy.special import digamma, gammaln

        def score(r):
            return float(np.mean(digamma(r + x) - digamma(r))
                         + math.log(r / (r + mean)))
        lo, hi = 1e-8, 1.0
        while score(hi) > 0 and hi < 1e12:
            hi *= 4
        if score(lo) * score(hi) > 0:
            err("nbinfit: ریشهٔ درست‌نمایی یافت نشد")
        r = float(brentq(score, lo, hi, xtol=1e-13))
        p = r / (r + mean)
        parm = np.array([r, p])

        def nll(q):
            rr, pp = q
            if rr <= 0 or not 0 < pp < 1:
                return 1e100
            return float(-np.sum(gammaln(rr + x) - gammaln(rr)
                                 - gammaln(x + 1)
                                 + rr * math.log(pp)
                                 + x * math.log1p(-pp)))
        ci = asymp_ci(parm, nll, alpha, log_mask=[False, False])
        return multi_out(it, [parm.reshape(1, -1), ci])

    def weibfit(it, a):
        if not 1 <= len(a) <= 4:
            err("weibfit(data, alpha, censoring, freq) می‌خواهد")
        x = vec("weibfit", a[0])
        alpha = 0.05
        if len(a) > 1 and not is_empty(a[1]):
            alpha = scalar_of("weibfit", "alpha", a[1])
            if not 0 < alpha < 1:
                err("weibfit: alpha میان 0 و 1 است")
        cens = np.zeros(len(x))
        if len(a) > 2 and not is_empty(a[2]):
            cens = vec("weibfit", a[2])
            if len(cens) != len(x) or np.any((cens != 0)
                                             & (cens != 1)):
                err("weibfit: censoring بردار 0/1 هم‌اندازهٔ داده "
                    "است (1 یعنی سانسور راست)")
        if len(a) > 3 and not is_empty(a[3]):
            freq = vec("weibfit", a[3])
            if len(freq) != len(x) or np.any(freq < 0) \
                    or np.any(freq != np.floor(freq)):
                err("weibfit: freq شمار تکرار نامنفی هر مشاهده است")
            x = np.repeat(x, freq.astype(int))
            cens = np.repeat(cens, freq.astype(int))
        keep = ~np.isnan(x)
        x, cens = x[keep], cens[keep]
        if len(x) < 2:
            err("weibfit: دست‌کم دو مشاهده لازم است")
        if np.any(~np.isfinite(x)) or np.any(x <= 0):
            err("weibfit: داده باید مثبت و متناهی باشد")
        failed = cens == 0
        r = int(np.sum(failed))
        if r == 0:
            err("weibfit: همهٔ داده سانسور است")
        if len(np.unique(x[failed])) == 1 and r == len(x):
            err("weibfit: داده ثابت است؛ shape به بی‌نهایت می‌رود")
        from scipy.optimize import brentq
        lx = np.log(x)

        def shape_score(beta):
            # profile score: 1/beta + mean(log x_fail)
            #   - sum(x^beta log x)/sum(x^beta) = 0
            w = np.exp(beta * (lx - lx.max()))
            return float(1.0 / beta + np.mean(lx[failed])
                         - np.sum(w * lx) / np.sum(w))
        lo, hi = 1e-6, 1.0
        while shape_score(hi) > 0 and hi < 1e9:
            hi *= 2
        if shape_score(lo) * shape_score(hi) > 0:
            err("weibfit: ریشهٔ shape یافت نشد")
        beta = float(brentq(shape_score, lo, hi, xtol=1e-13))
        eta = float((np.sum(x ** beta) / r) ** (1.0 / beta))
        parm = np.array([eta, beta])

        def nll(q):
            e, b = q
            if e <= 0 or b <= 0:
                return 1e100
            return float(-np.sum(math.log(b / e)
                                 + (b - 1) * np.log(x[failed] / e)
                                 - (x[failed] / e) ** b)
                         + np.sum((x[~failed] / e) ** b))
        ci = asymp_ci(parm, nll, alpha, log_mask=[True, True])
        return multi_out(it, [parm.reshape(1, -1), ci])

    return {
        "nbinfit": (
            nbinfit,
            "[phat, pci] = nbinfit(data, alpha, options)\n"
            "برآورد درست‌نمایی بیشینهٔ توزیع دوجمله‌ای منفی: "
            "phat برابر [r p] است (r شمار موفقیت، p احتمال "
            "موفقیت؛ داده شمار شکست پیش از r موفقیت است) و pci "
            "بازهٔ اطمینان مجانبی 2x2 در سطح 1-alpha (پیش‌فرض "
            "0.05) است. واریانس نمونه اگر از میانگین بزرگ‌تر "
            "نباشد MLE ندارد و خطا می‌دهد؛ poissfit به کار برید. "
            "options پذیرفته و نادیده گرفته می‌شود.\n"
            "مثال: [phat, pci] = nbinfit([0 1 2 0 5 3 1 8 2 4])",
            (-1, 2), cat),
        "weibfit": (
            weibfit,
            "[parmhat, parmci] = weibfit(data, alpha, censoring, "
            "freq)\n"
            "نام دیگر wblfit: برآورد درست‌نمایی بیشینهٔ وایبول، "
            "parmhat برابر [scale shape] و parmci بازهٔ اطمینان "
            "مجانبی 2x2 در سطح 1-alpha (پیش‌فرض 0.05) است؛ "
            "censoring سانسور راست (1) و freq وزن تکرار است.\n"
            "مثال: [parm, ci] = weibfit([1.2 2.3 0.9 3.1 1.8])",
            (-1, 2), cat),
    }
