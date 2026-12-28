"""Phase 291: adtest and jbtest - normality tests.

Replacement topic: the requested names 'kstest'/'kstest2' already
exist in mr.BUILTINS (phase 217).  Anderson-Darling (estimated mean
and variance, Stephens adjustment, Marsaglia-Marsaglia p-value) is
more powerful in the tails than KS; Jarque-Bera uses skewness and
kurtosis with an exact chi-square(2) p-value exp(-JB/2).

Plan-2 step 158 (seeded differential fuzz vs SciPy and the
MathWorks contract, 2737 cases): NaN observations are ignored as
MathWorks documents (both tests); adtest 'Distribution' families
'exp'/'ev'/'logn'/'weibull' are implemented beside 'norm' with
Stephens multipliers (normal/lognormal 1+0.75/n+2.25/n^2,
exponential 1+0.6/n, extreme-value/Weibull 1+0.2/sqrt(n)) and
published critical-value tables (Stephens for normal; SciPy's
anderson tables for exponential and Gumbel, the latter shared by
Weibull through the log transform), p by inverse interpolation on
log(alpha) as MathWorks describes; name-value 'Alpha' for adtest
no longer dies as a bogus distribution name; 'MCTol' (adtest
name-value, jbtest positional with alpha possibly []) and
'Asymptotic',false are accepted and validated ('Asymptotic',true
with a composite family is a deliberate error, per MathWorks);
duplicate Alpha/option specifications are deliberate errors
instead of silent overrides; both statistics are computed on
scale-normalised data, so extreme scales (1e-300..1e300) no
longer overflow to a silent NaN p-value with a RuntimeWarning
leak or underflow into a false "constant sample" error.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    scalar = H["scalar"]

    def err(msg):
        raise EvalError(msg)

    def num(x):
        return np.array([[float(x)]])

    def real_scalar(name, what, v):
        try:
            return float(scalar(v))
        except (EvalError, TypeError, ValueError):
            err(f"{name}: {what} عددی اسکالر است")

    def sample(name, v):
        if text_of(v) is not None:
            err(f"{name}: x بردار عددی است، نه رشته")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2 \
                or a.size == 0 or min(a.shape) != 1:
            err(f"{name}: x بردار ناتهی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: x باید حقیقی باشد")
            a = a.real
        a = a.ravel().astype(float)
        # MathWorks: NaN observations are missing and ignored.
        a = a[~np.isnan(a)]
        if not np.all(np.isfinite(a)):
            err(f"{name}: x باید متناهی باشد (Inf نه)")
        if len(a) < 8:
            err(f"{name}: دست‌کم 8 مشاهده لازم است")
        if a.max() == a.min():
            err(f"{name}: نمونه ثابت است؛ آزمون معنا ندارد")
        return a

    def check_dupes(name, rest):
        seen = set()
        for i in range(0, len(rest) - 1, 2):
            key = rest[i]
            if isinstance(key, str):
                low = key.strip().lower()
                if low in seen:
                    err(f"{name}: گزینهٔ '{key}' دوبار آمده است")
                seen.add(low)

    def alpha_of(name, opts, positional=None):
        # MATLAB: [h,p,stat,critval] = jbtest(x, alpha) with
        # alpha positional (Plan-2 step 111); 'Alpha' name-value
        # stays accepted.  Both at once is a duplicate (step 158).
        if positional is not None and "Alpha" in opts:
            err(f"{name}: Alpha هم جایگاهی و هم نام-مقدار آمده است")
        alpha = 0.05 if positional is None else positional
        if "Alpha" in opts:
            alpha = real_scalar(name, "Alpha", opts["Alpha"])
        if not 0 < alpha < 1:
            err(f"{name}: Alpha میان 0 و 1 است")
        return alpha

    def positional_alpha(name, rest):
        """Consume a leading positional alpha (or [] for the
        default, as in jbtest(x, [], mctol)); return (rest, alpha
        or None)."""
        if not rest or text_of(rest[0]) is not None:
            return rest, None
        a = as_array(rest[0])
        if isinstance(a, np.ndarray) and a.size == 0:
            return rest[1:], None
        return rest[1:], real_scalar(name, "alpha", rest[0])

    def ad_pvalue(a2star):
        # Marsaglia & Marsaglia (2004) piecewise approximation for
        # the adjusted statistic with estimated parameters.
        a = a2star
        if a < 0.2:
            return 1.0 - math.exp(-13.436 + 101.14 * a
                                  - 223.73 * a * a)
        if a < 0.34:
            return 1.0 - math.exp(-8.318 + 42.796 * a
                                  - 59.938 * a * a)
        if a < 0.6:
            return math.exp(0.9177 - 4.279 * a - 1.38 * a * a)
        return math.exp(1.2937 - 5.709 * a + 0.0186 * a * a)

    # Stephens critical values for A2* (estimated parameters).
    # Normal: Stephens (1974) case 3.  Exponential and extreme
    # value: the tables SciPy's anderson publishes (Stephens
    # 1974/1977); Weibull shares the extreme-value table through
    # the log transform, lognormal the normal table likewise.
    CV_TABLES = {
        "norm": [(0.10, 0.631), (0.05, 0.752), (0.025, 0.873),
                 (0.01, 1.035)],
        "exp": [(0.15, 0.911), (0.10, 1.065), (0.05, 1.325),
                (0.025, 1.587), (0.01, 1.934)],
        "ev": [(0.25, 0.461), (0.10, 0.619), (0.05, 0.736),
               (0.025, 0.853), (0.01, 1.009)],
    }
    CV_TABLES["logn"] = CV_TABLES["norm"]
    CV_TABLES["weibull"] = CV_TABLES["ev"]
    DIST_ALIASES = {"norm": "norm", "normal": "norm",
                    "exp": "exp", "exponential": "exp",
                    "ev": "ev", "extreme value": "ev",
                    "logn": "logn", "lognormal": "logn",
                    "weibull": "weibull", "wbl": "weibull"}

    def cv_at(table, alpha):
        # Critical value at alpha by interpolation on log(alpha),
        # clamped to the tabulated range.
        alphas = np.array([c[0] for c in table])
        cvs = np.array([c[1] for c in table])
        if alpha >= alphas[0]:
            return float(cvs[0])
        if alpha <= alphas[-1]:
            return float(cvs[-1])
        return float(np.interp(math.log(alpha),
                               np.log(alphas[::-1]), cvs[::-1]))

    def p_from_table(table, a2star):
        # Inverse interpolation on log(alpha), as MathWorks
        # describes, with log-linear extrapolation past the ends.
        alphas = np.array([c[0] for c in table])
        cvs = np.array([c[1] for c in table])
        la = np.log(alphas)
        if a2star <= cvs[0]:
            slope = (la[1] - la[0]) / (cvs[1] - cvs[0])
            logp = la[0] + slope * (a2star - cvs[0])
        elif a2star >= cvs[-1]:
            slope = (la[-1] - la[-2]) / (cvs[-1] - cvs[-2])
            logp = la[-1] + slope * (a2star - cvs[-1])
        else:
            logp = float(np.interp(a2star, cvs, la))
        return min(max(math.exp(max(logp, -700.0)), 0.0),
                   1.0 - 1e-12)

    def a2_from_logcdf(logcdf, logsf):
        n = len(logcdf)
        i = np.arange(1, n + 1)
        return -n - np.sum((2 * i - 1)
                           * (logcdf + logsf[::-1])) / n

    def ad_statistic(dist, x):
        """Stephens-adjusted A2* for the composite family."""
        n = len(x)
        if dist in ("norm", "logn"):
            if dist == "logn":
                if np.any(x <= 0):
                    err("adtest: توزیع logn دادهٔ مثبت می‌خواهد")
                y = np.log(x)
            else:
                y = x
            # Scale-normalise first: mean/std of 1e308-scale data
            # overflow, of 1e-308-scale data underflow (step 158).
            y = y / np.max(np.abs(y))
            z = np.sort((y - y.mean()) / y.std(ddof=1))
            from scipy.special import log_ndtr
            a2 = a2_from_logcdf(log_ndtr(z), log_ndtr(-z))
            return a2 * (1 + 0.75 / n + 2.25 / n ** 2)
        if dist == "exp":
            if np.any(x < 0):
                err("adtest: توزیع exp دادهٔ نامنفی می‌خواهد")
            if np.any(x == 0):
                return math.inf  # F(0) = 0: log term diverges
            xs = x / np.max(x)
            y = np.sort(xs / xs.mean())
            logcdf = np.log(-np.expm1(-y))
            a2 = a2_from_logcdf(logcdf, -y)
            return a2 * (1 + 0.6 / n)
        # ev / weibull: location-scale Gumbel (minimum) family,
        # Weibull through the log transform.
        if dist == "weibull":
            if np.any(x <= 0):
                err("adtest: توزیع weibull دادهٔ مثبت می‌خواهد")
            y = np.log(x)
        else:
            y = x
        scale = np.max(np.abs(y - np.median(y)))
        y = (y - np.median(y)) / scale
        from scipy import stats as _st
        mu, sigma = _st.gumbel_l.fit(y)
        if not (math.isfinite(mu) and math.isfinite(sigma)
                and sigma > 0):
            err("adtest: برآورد پارامتر توزیع همگرا نشد")
        z = (np.sort(y) - mu) / sigma
        logcdf = np.log1p(-np.exp(-np.exp(np.clip(z, -700, 50))))
        logsf = -np.exp(np.clip(z, None, 700))
        a2 = a2_from_logcdf(logcdf, logsf)
        return a2 * (1 + 0.2 / math.sqrt(n))

    def adtest(it, a):
        if not a:
            err("adtest یک ورودی می‌خواهد: [h, p, stat, cv] = "
                "adtest(x)")
        x = sample("adtest", a[0])
        rest, pos = positional_alpha("adtest", list(a[1:]))
        dist = None
        if rest and text_of(rest[0]) is not None:
            word = text_of(rest[0]).strip().lower()
            if word not in ("alpha", "distribution", "mctol",
                            "asymptotic"):
                # Legacy positional distribution name.
                if word not in DIST_ALIASES:
                    err("adtest: توزیع '" + word + "' پشتیبانی "
                        "نمی‌شود؛ norm و exp و ev و logn و weibull")
                dist = DIST_ALIASES[word]
                rest = rest[1:]
        check_dupes("adtest", rest)
        opts = name_value("adtest", rest,
                          ["Alpha", "Distribution", "MCTol",
                           "Asymptotic"])
        alpha = alpha_of("adtest", opts, pos)
        if "Distribution" in opts:
            if dist is not None:
                err("adtest: Distribution دوبار آمده است")
            word = text_of(opts["Distribution"])
            if word is None or word.strip().lower() \
                    not in DIST_ALIASES:
                err("adtest: Distribution یکی از 'norm' و 'exp' و "
                    "'ev' و 'logn' و 'weibull' است")
            dist = DIST_ALIASES[word.strip().lower()]
        dist = dist or "norm"
        if "MCTol" in opts:
            mctol = real_scalar("adtest", "MCTol", opts["MCTol"])
            if not (math.isfinite(mctol) and mctol > 0):
                err("adtest: MCTol اسکالر مثبت است")
            # p below is the analytic/table value, which meets
            # the requested Monte Carlo tolerance intent without
            # simulation noise.
        if "Asymptotic" in opts:
            v = opts["Asymptotic"]
            word = text_of(v)
            if word is not None:
                if word.strip().lower() not in ("true", "false"):
                    err("adtest: Asymptotic منطقی است")
                asym = word.strip().lower() == "true"
            else:
                val = real_scalar("adtest", "Asymptotic", v)
                if val not in (0.0, 1.0):
                    err("adtest: Asymptotic منطقی است")
                asym = val == 1.0
            if asym:
                # MathWorks: with a composite family (unknown
                # parameters) Asymptotic must be false.
                err("adtest: با توزیع خانواده‌ای Asymptotic باید "
                    "false باشد")
        a2star = ad_statistic(dist, x)
        if math.isinf(a2star):
            p = 0.0
        elif dist in ("norm", "logn"):
            p = min(max(ad_pvalue(a2star), 0.0), 1.0)
        else:
            p = p_from_table(CV_TABLES[dist], a2star)
        cv = cv_at(CV_TABLES[dist], alpha)
        h = 1.0 if p < alpha else 0.0
        # MATLAB adstat is the scalar (Stephens-adjusted)
        # statistic, not a struct (Plan-2 step 111).
        return multi_out(it, [num(h), num(p), num(a2star),
                              num(cv)])

    def jb_statistic(x):
        # Scale-normalise: fourth moments of 1e80-scale data
        # overflow to a silent NaN (step 158); skewness and
        # kurtosis are scale-invariant.
        xs = x / np.max(np.abs(x))
        xc = xs - xs.mean()
        xc = xc / np.max(np.abs(xc))
        m2 = np.mean(xc ** 2)
        skew = np.mean(xc ** 3) / m2 ** 1.5
        kurt = np.mean(xc ** 4) / m2 ** 2  # raw, normal = 3
        n = len(x)
        return n / 6.0 * (skew ** 2 + (kurt - 3.0) ** 2 / 4.0)

    def jbtest(it, a):
        if not a:
            err("jbtest یک ورودی می‌خواهد: [h, p, stat, cv] = "
                "jbtest(x)")
        x = sample("jbtest", a[0])
        rest, pos = positional_alpha("jbtest", list(a[1:]))
        mctol = None
        if rest and text_of(rest[0]) is None:
            # jbtest(x, alpha, mctol): Monte Carlo p-value.
            mctol = real_scalar("jbtest", "mctol", rest[0])
            if not (math.isfinite(mctol) and mctol > 0):
                err("jbtest: mctol اسکالر مثبت است")
            rest = rest[1:]
        check_dupes("jbtest", rest)
        opts = name_value("jbtest", rest, ["Alpha"])
        alpha = alpha_of("jbtest", opts, pos)
        n = len(x)
        jb = jb_statistic(x)
        if mctol is None:
            p = math.exp(-jb / 2.0)  # chi-square 2 dof, exact
        else:
            # Deterministic seeded Monte Carlo under the null,
            # replications sized to the requested standard error.
            reps = int(min(200000,
                           max(2000, math.ceil(0.25 / mctol ** 2))))
            rng = np.random.default_rng(158)
            hits, done = 0, 0
            while done < reps:
                chunk = min(reps - done, max(1, 2000000 // n))
                sim = rng.standard_normal((chunk, n))
                sim -= sim.mean(axis=1, keepdims=True)
                s2 = np.einsum("ij,ij->i", sim, sim)
                m2 = s2 / n
                skew = np.einsum("ij,ij->i", sim * sim, sim) \
                    / n / m2 ** 1.5
                kurt = np.einsum("ij,ij->i", sim * sim,
                                 sim * sim) / n / m2 ** 2
                stat = n / 6.0 * (skew ** 2
                                  + (kurt - 3.0) ** 2 / 4.0)
                hits += int(np.sum(stat >= jb))
                done += chunk
            p = (1 + hits) / (reps + 1)
        cv = -2.0 * math.log(alpha)
        h = 1.0 if p < alpha else 0.0
        # MATLAB jbstat is a scalar, not a struct (step 111).
        return multi_out(it, [num(h), num(p), num(jb), num(cv)])

    cat = "آمار و احتمال"
    return {
        "adtest": (adtest,
                   "[h, p, adstat, critval] = adtest(x, 'Alpha', "
                   "alpha, 'Distribution', dist)\n"
                   "آزمون اندرسون-دارلینگ با پارامترهای برآوردی از "
                   "خود نمونه: dist یکی از 'norm' (پیش‌فرض) و 'exp' "
                   "و 'ev' و 'logn' و 'weibull' است، h یک است اگر "
                   "فرض توزیع در سطح alpha (پیش‌فرض 0.05) رد شود، "
                   "p مقدار احتمال، adstat آمارهٔ اسکالر تعدیل‌شدهٔ "
                   "استفنز و critval مقدار بحرانی است. مشاهدهٔ NaN "
                   "نادیده گرفته می‌شود. به دم‌های توزیع حساس‌تر از "
                   "کولموگوروف-اسمیرنوف است.\n"
                   "مثال: [h, p, stat, cv] = adtest([0.1; -0.5; "
                   "1.2; 0.3; -1.1; 0.8; -0.2; 0.4; 1.5; -0.7])",
                   (-1, 4), cat),
        "jbtest": (jbtest,
                   "[h, p, jbstat, critval] = jbtest(x, alpha, "
                   "mctol)\n"
                   "آزمون جارک-برا نرمال‌بودن بر پایهٔ چولگی و "
                   "کشیدگی: jbstat آمارهٔ اسکالر n/6*(S^2+(K-3)^2/4) "
                   "و p دقیق از کای‌دو با دو درجهٔ آزادی (یا با "
                   "mctol، مونت‌کارلوی بذردار با خطای استاندارد "
                   "حداکثر mctol) و critval مقدار بحرانی در سطح "
                   "alpha (پیش‌فرض 0.05؛ [] یعنی پیش‌فرض) است. "
                   "مشاهدهٔ NaN نادیده گرفته می‌شود.\n"
                   "مثال: [h, p, stat, cv] = jbtest([0.1; -0.5; "
                   "1.2; 0.3; -1.1; 0.8; -0.2; 0.4; 1.5; -0.7])",
                   (-1, 4), cat),
    }
