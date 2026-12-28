"""Plan-2 step 274 (Lane 2): distribution-family differential fuzz.

Witness: fuzz274_scratch.py, seeds 274274/2718/42, 4,261 cases per
seed (12,783 total) against scipy.stats and the MathWorks contract.
Every registered pdf/cdf/inv section is exact (0 mismatches) except
the defect classes below.  An ext_fuzz module cannot override an
existing name, so D1/D2 are catalogued for the coordinator and the
missing-name class D3 is fixed here.

Defect classes (minimal repro, expected, actual):
D1. GEV parameter order in gevpdf/gevcdf/gevrnd (360/360 elements):
    MathWorks gevpdf(x,k,sigma,mu) / gevcdf(x,k,sigma,mu,'upper');
    Taraz reads (x,k,mu,sigma), so gevpdf(0,0,1,0) errors
    "sigma must be positive" instead of returning exp(-1)=0.3679,
    and gevpdf(1,0.2,2,5) silently swaps scale/location.
    gevinv(p,k,mu,sigma) already matches the documented MathWorks
    quirk (inv order differs from pdf/cdf) and is exact.  gevfit's
    parmhat order should be checked by the coordinator with D1.
D2. Invalid parameters error instead of NaN (81/81 probes):
    MathWorks distribution functions return NaN for out-of-range
    parameters (e.g. normpdf(0,0,-1) = NaN, norminv(1.1) = NaN,
    betapdf(0.5,-1,2) = NaN, binopdf(1,10,1.5) = NaN); Taraz raises
    EvalError for all 27 probed forms across norm/beta/gam/exp/
    chi2/t/bino/poiss/unif/wbl/rayl/geo/hyge/logn/ev/f/nbin/unid.
    Elementwise NaN (valid elements still computed) is the contract.
D3. 34 documented names undefined (102/102 probes).  FIXED HERE:
    the *stat mean/variance family (betastat, chi2stat, evstat,
    expstat, fstat, gamstat, geostat, gevstat, gpstat, hygestat,
    lognstat, nbinstat, ncfstat, nctstat, ncx2stat, normstat,
    poisstat, raylstat, tstat, unidstat, unifstat, weibstat,
    wblstat), the *like negative-log-likelihood family (betalike,
    evlike, explike, gamlike, gevlike, lognlike, nbinlike,
    normlike, wbllike, weiblike) and trnd.  *stat follows the D2
    contract (invalid parameters give NaN elementwise, undefined
    moments NaN/Inf per MathWorks), *like returns [nll, avar] with
    avar the inverse Fisher information (analytic; for gevlike and
    nbinlike by quantile-grid quadrature, documented in
    fuzz274-fa.md), trnd draws from the interpreter rng stream.
After this module the scratch rerun is 147 mismatches / 4,261 per
seed (441 / 12,783 total; gevpdf 60 + gevcdf 60 + invalid 27),
all in D1/D2; missing-names 102 -> 0.
"""
import math

EULER = 0.5772156649015329


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    cat = "آمار و احتمال"

    def err(msg):
        raise EvalError(msg)

    def arr(name, v):
        if H["text_of"](v) is not None:
            err(f"{name}: ورودی باید عددی باشد، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(f"{name}: ورودی باید عددی باشد")
        a = np.asarray(a)
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: ورودی باید حقیقی باشد")
            a = a.real
        return np.asarray(a, dtype=float)

    def bcast(name, args, lo, hi):
        if not lo <= len(args) <= hi:
            err(f"{name}: شمار ورودی نادرست است")
        xs = [arr(name, v) for v in args]
        try:
            return np.broadcast_arrays(*xs)
        except ValueError:
            err(f"{name}: اندازهٔ ورودی‌ها با هم نمی‌خواند")

    def stat(name, lo, hi, fn):
        def f(it, a):
            xs = bcast(name, a, lo, hi)
            with np.errstate(all="ignore"):
                m, v = fn(*[np.array(x, dtype=float) for x in xs])
            m = np.where(np.isfinite(m) | np.isnan(m) | np.isinf(m), m, np.nan)
            return multi_out(it, [np.asarray(m, dtype=float),
                                  np.asarray(v, dtype=float)])
        return f

    nan = np.nan

    def beta_mv(a, b):
        ok = (a > 0) & (b > 0)
        m = np.where(ok, a / (a + b), nan)
        v = np.where(ok, a * b / ((a + b) ** 2 * (a + b + 1)), nan)
        return m, v

    def chi2_mv(nu):
        ok = nu > 0
        return np.where(ok, nu, nan), np.where(ok, 2 * nu, nan)

    def ev_mv(mu, sg):
        ok = sg > 0
        return (np.where(ok, mu - EULER * sg, nan),
                np.where(ok, np.pi ** 2 * sg ** 2 / 6, nan))

    def exp_mv(mu):
        ok = mu > 0
        return np.where(ok, mu, nan), np.where(ok, mu ** 2, nan)

    def f_mv(n1, n2):
        ok = (n1 > 0) & (n2 > 0)
        m = np.where(ok & (n2 > 2), n2 / (n2 - 2), nan)
        v = np.where(ok & (n2 > 4),
                     2 * n2 ** 2 * (n1 + n2 - 2)
                     / (n1 * (n2 - 2) ** 2 * (n2 - 4)), nan)
        return m, v

    def gam_mv(a, b):
        ok = (a > 0) & (b > 0)
        return np.where(ok, a * b, nan), np.where(ok, a * b ** 2, nan)

    def geo_mv(p):
        ok = (p > 0) & (p <= 1)
        return (np.where(ok, (1 - p) / p, nan),
                np.where(ok, (1 - p) / p ** 2, nan))

    def gev_mv(k, sg, mu):
        # MathWorks gevstat(k, sigma, mu)
        from scipy.special import gamma as Gamma
        ok = sg > 0
        with np.errstate(all="ignore"):
            m = np.where(k == 0, mu + EULER * sg,
                         mu + sg * (Gamma(1 - k) - 1) / k)
            v = np.where(k == 0, np.pi ** 2 * sg ** 2 / 6,
                         sg ** 2 * (Gamma(1 - 2 * k) - Gamma(1 - k) ** 2)
                         / k ** 2)
        m = np.where(ok & (k < 1), m, nan)
        v = np.where(ok & (k < 0.5), v, nan)
        return m, v

    def gp_mv(k, sg, theta=None):
        if theta is None:
            theta = np.zeros_like(k)
        ok = sg > 0
        m = np.where(ok & (k < 1), theta + sg / (1 - k), nan)
        v = np.where(ok & (k < 0.5),
                     sg ** 2 / ((1 - k) ** 2 * (1 - 2 * k)), nan)
        return m, v

    def hyge_mv(M, K, N):
        ok = (M >= 1) & (K >= 0) & (K <= M) & (N >= 0) & (N <= M) \
            & (M == np.floor(M)) & (K == np.floor(K)) & (N == np.floor(N))
        with np.errstate(all="ignore"):
            p = K / M
            m = N * p
            v = np.where(M > 1, N * p * (1 - p) * (M - N) / (M - 1), 0.0)
        return np.where(ok, m, nan), np.where(ok, v, nan)

    def logn_mv(mu, sg):
        ok = sg > 0
        with np.errstate(all="ignore"):
            m = np.exp(mu + sg ** 2 / 2)
            v = (np.exp(sg ** 2) - 1) * np.exp(2 * mu + sg ** 2)
        return np.where(ok, m, nan), np.where(ok, v, nan)

    def nbin_mv(r, p):
        ok = (r > 0) & (p > 0) & (p <= 1)
        return (np.where(ok, r * (1 - p) / p, nan),
                np.where(ok, r * (1 - p) / p ** 2, nan))

    def ncf_mv(n1, n2, lam):
        ok = (n1 > 0) & (n2 > 0) & (lam >= 0)
        m = np.where(ok & (n2 > 2), n2 * (n1 + lam) / (n1 * (n2 - 2)), nan)
        v = np.where(ok & (n2 > 4),
                     2 * (n2 / n1) ** 2
                     * ((n1 + lam) ** 2 + (n1 + 2 * lam) * (n2 - 2))
                     / ((n2 - 2) ** 2 * (n2 - 4)), nan)
        return m, v

    def nct_mv(nu, delta):
        from scipy.special import gamma as Gamma
        ok = nu > 0
        with np.errstate(all="ignore"):
            m = delta * np.sqrt(nu / 2) * Gamma((nu - 1) / 2) / Gamma(nu / 2)
            v = nu * (1 + delta ** 2) / (nu - 2) - m ** 2
        m = np.where(ok & (nu > 1), m, nan)
        v = np.where(ok & (nu > 2), v, nan)
        return m, v

    def ncx2_mv(nu, delta):
        ok = (nu > 0) & (delta >= 0)
        return (np.where(ok, nu + delta, nan),
                np.where(ok, 2 * (nu + 2 * delta), nan))

    def norm_mv(mu, sg):
        ok = sg >= 0
        return np.where(ok, mu, nan), np.where(ok, sg ** 2, nan)

    def pois_mv(lam):
        ok = lam >= 0
        return np.where(ok, lam, nan), np.where(ok, lam, nan)

    def rayl_mv(b):
        ok = b > 0
        return (np.where(ok, b * np.sqrt(np.pi / 2), nan),
                np.where(ok, (4 - np.pi) / 2 * b ** 2, nan))

    def t_mv(nu):
        ok = nu > 0
        m = np.where(ok & (nu > 1), 0.0, nan)
        v = np.where(ok & (nu > 2), nu / (nu - 2), nan)
        return m, v

    def unid_mv(n):
        ok = (n >= 1) & (n == np.floor(n))
        return (np.where(ok, (n + 1) / 2, nan),
                np.where(ok, (n ** 2 - 1) / 12, nan))

    def unif_mv(a, b):
        ok = b > a
        return (np.where(ok, (a + b) / 2, nan),
                np.where(ok, (b - a) ** 2 / 12, nan))

    def weib_mv(a, b):
        from scipy.special import gamma as Gamma
        ok = (a > 0) & (b > 0)
        with np.errstate(all="ignore"):
            g1 = Gamma(1 + 1 / b)
            m = a * g1
            v = a ** 2 * (Gamma(1 + 2 / b) - g1 ** 2)
        return np.where(ok, m, nan), np.where(ok, v, nan)

    # ------------------------------------------------------------- *like
    def like_dist(name, par):
        """(scipy dist, avar or None) for parameter vector par."""
        from scipy import stats as st
        from scipy.special import polygamma
        if name in ("normlike", "lognlike"):
            mu, sg = par
            if sg <= 0:
                err(f"{name}: sigma باید مثبت باشد")
            d = st.norm(mu, sg) if name == "normlike" \
                else st.lognorm(sg, scale=math.exp(mu))
            return d, None  # avar needs n; filled by caller marker
        if name == "explike":
            (mu,) = par
            if mu <= 0:
                err("explike: mu باید مثبت باشد")
            return st.expon(scale=mu), "exp"
        if name == "gamlike":
            a, b = par
            if a <= 0 or b <= 0:
                err("gamlike: a و b باید مثبت باشند")
            return st.gamma(a, scale=b), "gam"
        if name == "betalike":
            a, b = par
            if a <= 0 or b <= 0:
                err("betalike: a و b باید مثبت باشند")
            return st.beta(a, b), "beta"
        if name == "evlike":
            mu, sg = par
            if sg <= 0:
                err("evlike: sigma باید مثبت باشد")
            return st.gumbel_l(mu, sg), "ev"
        if name in ("wbllike", "weiblike"):
            a, b = par
            if a <= 0 or b <= 0:
                err(f"{name}: a و b باید مثبت باشند")
            return st.weibull_min(b, scale=a), "weib"
        if name == "gevlike":
            k, sg, mu = par  # MathWorks params [k sigma mu]
            if sg <= 0:
                err("gevlike: sigma باید مثبت باشد")
            return st.genextreme(-k, loc=mu, scale=sg), "numeric"
        if name == "nbinlike":
            r, p = par
            if r <= 0 or not 0 < p <= 1:
                err("nbinlike: r مثبت و p در (0,1] است")
            return st.nbinom(r, p), "numeric"
        err(f"{name}: ناشناخته")

    NPARAM = {"normlike": 2, "lognlike": 2, "explike": 1, "gamlike": 2,
              "betalike": 2, "evlike": 2, "wbllike": 2, "weiblike": 2,
              "gevlike": 3, "nbinlike": 2}

    def avar_of(name, par, n, kind):
        from scipy.special import polygamma
        if kind is None:  # norm / logn
            sg = par[1]
            return np.diag([sg ** 2 / n, sg ** 2 / (2 * n)])
        if kind == "exp":
            return np.array([[par[0] ** 2 / n]])
        if kind == "gam":
            a, b = par
            t = polygamma(1, a)
            return (1.0 / (n * (a * t - 1))) * np.array(
                [[a, -b], [-b, b ** 2 * t]])
        if kind == "beta":
            a, b = par
            t = lambda z: polygamma(1, z)  # noqa: E731
            info = n * np.array([[t(a) - t(a + b), -t(a + b)],
                                 [-t(a + b), t(b) - t(a + b)]])
            return np.linalg.inv(info)
        if kind in ("ev", "weib"):
            # EV Fisher per obs (mu,sigma); Weibull via delta method
            # from log X ~ EV(log a, 1/b).
            if kind == "ev":
                sg = par[1]
                jac = np.eye(2)
            else:
                a, b = par
                sg = 1.0 / b
                jac = np.array([[a, 0.0], [0.0, -b ** 2]])
            g = EULER
            info = (n / sg ** 2) * np.array(
                [[1.0, g - 1], [g - 1, (1 - g) ** 2 + np.pi ** 2 / 6]])
            return jac @ np.linalg.inv(info) @ jac.T
        return None  # numeric

    def make_like(name):
        def f(it, a):
            if not 2 <= len(a) <= 4:
                err(f"{name}: [nll, avar] = {name}(params, data[, censoring, freq])")
            par = arr(name, a[0]).ravel()
            if len(par) != NPARAM[name]:
                err(f"{name}: params باید {NPARAM[name]} مؤلفه داشته باشد")
            data = arr(name, a[1]).ravel()
            if data.size == 0:
                err(f"{name}: data تهی است")
            cens = np.zeros_like(data)
            freq = np.ones_like(data)
            if len(a) >= 3 and arr(name, a[2]).size:
                cens = arr(name, a[2]).ravel()
                if cens.shape != data.shape or not np.all(
                        np.isin(cens, [0.0, 1.0])):
                    err(f"{name}: censoring هم‌اندازهٔ data با مقادیر 0/1 است")
            if len(a) >= 4 and arr(name, a[3]).size:
                freq = arr(name, a[3]).ravel()
                if freq.shape != data.shape or np.any(freq < 0):
                    err(f"{name}: freq هم‌اندازهٔ data و نامنفی است")
            dist, kind = like_dist(name, par)
            with np.errstate(all="ignore"):
                lp = dist.logpmf(data) if hasattr(dist, 'logpmf') else dist.logpdf(data)
                ll = np.where(cens > 0, dist.logsf(data), lp)
            nll = -float(np.sum(freq * ll))
            n = float(np.sum(freq))
            av = avar_of(name, par, n, kind)
            if av is None:
                # Expected Fisher information by quantile-grid
                # quadrature: E[score score'] over u in (0,1).
                u = (np.arange(20001) + 0.5) / 20001
                xq = dist.ppf(u)
                keep = np.isfinite(xq)
                xq, u = xq[keep], u[keep]
                m = len(par)
                scores = np.zeros((len(xq), m))
                for i in range(m):
                    h = 1e-6 * max(1.0, abs(par[i]))
                    pp = par.copy(); pp[i] += h
                    pm = par.copy(); pm[i] -= h
                    dpp, _ = like_dist(name, pp)
                    dpm, _ = like_dist(name, pm)
                    lp = lambda d: d.logpmf(xq) if hasattr(d, "logpmf") \
                        else d.logpdf(xq)
                    with np.errstate(all="ignore"):
                        scores[:, i] = (lp(dpp) - lp(dpm)) / (2 * h)
                scores = np.where(np.isfinite(scores), scores, 0.0)
                info = n * (scores.T @ scores) / len(u)
                try:
                    av = np.linalg.inv(info)
                except np.linalg.LinAlgError:
                    av = np.full((m, m), np.nan)
            return multi_out(it, [np.array([[nll]]), np.asarray(av, float)])
        return f

    # --------------------------------------------------------------- trnd
    def trnd(it, a):
        if not a:
            err("trnd: R = trnd(nu) یا trnd(nu, m, n)")
        nu = arr("trnd", a[0])
        if np.any(nu <= 0):
            err("trnd: nu باید مثبت باشد")
        rest = a[1:]
        if rest:
            if len(rest) == 1 and arr("trnd", rest[0]).size > 1:
                size = [int(v) for v in arr("trnd", rest[0]).ravel()]
            else:
                size = [int(arr("trnd", v).ravel()[0]) for v in rest]
            if any(s < 0 for s in size):
                err("trnd: اندازه نامنفی است")
            if len(size) == 1:
                size = [size[0], size[0]]
            shape = tuple(size)
            try:
                nu_b = np.broadcast_to(nu, shape)
            except ValueError:
                err("trnd: nu با اندازهٔ خواسته‌شده نمی‌خواند")
        else:
            shape = nu.shape
            nu_b = nu
        rng = it._rng
        z = rng.standard_normal(shape)
        chi = rng.chisquare(np.asarray(nu_b, dtype=float))
        with np.errstate(all="ignore"):
            out = z / np.sqrt(chi / nu_b)
        return multi_out(it, [np.asarray(out, dtype=float)])

    S = {}
    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    STAT_EXAMPLES = {'betastat': 'betastat(2,5)', 'chi2stat': 'chi2stat(7)', 'evstat': 'evstat(1,2)', 'expstat': 'expstat(2)', 'fstat': 'fstat(5,10)', 'gamstat': 'gamstat(2.5,1.7)', 'geostat': 'geostat(0.25)', 'gevstat': 'gevstat(0.2,2,1)', 'gpstat': 'gpstat(0.2,2,1)', 'hygestat': 'hygestat(20,5,4)', 'lognstat': 'lognstat(0.5,0.8)', 'nbinstat': 'nbinstat(5,0.5)', 'ncfstat': 'ncfstat(3,20,2)', 'nctstat': 'nctstat(10,1.5)', 'ncx2stat': 'ncx2stat(4,2)', 'normstat': 'normstat(2,3)', 'poisstat': 'poisstat(3)', 'raylstat': 'raylstat(2)', 'tstat': 'tstat(5)', 'unidstat': 'unidstat(6)', 'unifstat': 'unifstat(1,4)', 'weibstat': 'weibstat(2,1.5)', 'wblstat': 'wblstat(2,1.5)'}
    LIKE_EXAMPLES = {'betalike': 'betalike([2 5],[0.2 0.4 0.6])', 'evlike': 'evlike([1 2],[0.5 1 1.5])', 'explike': 'explike(2,[0.5 1 1.5])', 'gamlike': 'gamlike([2.5 1.7],[0.5 1 1.5])', 'gevlike': 'gevlike([0.1 2 1],[0.5 1 1.5])', 'lognlike': 'lognlike([0.5 0.8],[0.5 1 1.5])', 'nbinlike': 'nbinlike([5 0.5],[1 2 3])', 'normlike': 'normlike([0.5 1.5],[-1 0 1])', 'wbllike': 'wbllike([2 1.5],[0.5 1 1.5])', 'weiblike': 'weiblike([2 1.5],[0.5 1 1.5])'}
    stats_def = [
        ("betastat", 2, 2, beta_mv, "[m, v] = betastat(a, b)"),
        ("chi2stat", 1, 1, chi2_mv, "[m, v] = chi2stat(nu)"),
        ("evstat", 2, 2, ev_mv, "[m, v] = evstat(mu, sigma)"),
        ("expstat", 1, 1, exp_mv, "[m, v] = expstat(mu)"),
        ("fstat", 2, 2, f_mv, "[m, v] = fstat(nu1, nu2)"),
        ("gamstat", 2, 2, gam_mv, "[m, v] = gamstat(a, b)"),
        ("geostat", 1, 1, geo_mv, "[m, v] = geostat(p)"),
        ("gevstat", 3, 3, gev_mv, "[m, v] = gevstat(k, sigma, mu)"),
        ("gpstat", 2, 3, gp_mv, "[m, v] = gpstat(k, sigma, theta)"),
        ("hygestat", 3, 3, hyge_mv, "[m, v] = hygestat(M, K, N)"),
        ("lognstat", 2, 2, logn_mv, "[m, v] = lognstat(mu, sigma)"),
        ("nbinstat", 2, 2, nbin_mv, "[m, v] = nbinstat(r, p)"),
        ("ncfstat", 3, 3, ncf_mv, "[m, v] = ncfstat(nu1, nu2, delta)"),
        ("nctstat", 2, 2, nct_mv, "[m, v] = nctstat(nu, delta)"),
        ("ncx2stat", 2, 2, ncx2_mv, "[m, v] = ncx2stat(nu, delta)"),
        ("normstat", 2, 2, norm_mv, "[m, v] = normstat(mu, sigma)"),
        ("poisstat", 1, 1, pois_mv, "[m, v] = poisstat(lambda)"),
        ("raylstat", 1, 1, rayl_mv, "[m, v] = raylstat(b)"),
        ("tstat", 1, 1, t_mv, "[m, v] = tstat(nu)"),
        ("unidstat", 1, 1, unid_mv, "[m, v] = unidstat(n)"),
        ("unifstat", 2, 2, unif_mv, "[m, v] = unifstat(a, b)"),
        ("weibstat", 2, 2, weib_mv, "[m, v] = weibstat(a, b)"),
        ("wblstat", 2, 2, weib_mv, "[m, v] = wblstat(a, b)"),
    ]
    for name, lo, hi, fn, sig in stats_def:
        add(name, stat(name, lo, hi, fn),
            f"{sig}\nمیانگین و واریانس توزیع؛ پارامتر بیرون بازه NaN "
            f"می‌دهد و گشتاور تعریف‌نشده NaN یا Inf است، به قرارداد "
            f"MathWorks. ورودی‌ها عنصر‌به‌عنصر پخش می‌شوند.\n"
            f"مثال: [m, v] = {STAT_EXAMPLES[name]}",
            (-1, 2))
    for name in NPARAM:
        add(name, make_like(name),
            f"[nll, avar] = {name}(params, data)\n"
            f"منفی لگاریتم درست‌نمایی و وارون اطلاعات فیشر؛ "
            f"censoring و freq اختیاری‌اند و دادهٔ بیرون تکیه‌گاه "
            f"nll نامتناهی می‌دهد.\n"
            f"مثال: nll = {LIKE_EXAMPLES[name]}",
            (-1, 2))
    add("trnd", trnd,
        "R = trnd(nu)  یا  R = trnd(nu, m, n)  یا  R = trnd(nu, [m n])\n"
        "عدد تصادفی t با nu درجهٔ آزادی از جریان rng مفسر؛ "
        "با rng(seed) بازتولیدپذیر است.\n"
        "مثال: rng(7); R = trnd(5, 2, 3)",
        (-1, 1))
    return S
