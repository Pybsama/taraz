"""Plan-2 step 318 (Lane 2): regression / linear-model family.

Witness: fuzz318_scratch.py, seeds 318318/2718/42, 2879
elementwise cases against independent references built from
numpy.linalg / scipy.stats and closed forms (OLS normal
equations, from-scratch GLM IRLS, stepwise p-enter/p-remove,
ANOVA/MANOVA/canoncorr sums of squares with Bartlett tests,
analytic ridge, coordinate descent for the documented
lasso/elastic-net objective, SIMPLS, closed-form MLE / EM,
scipy least_squares) adapted to the documented MathWorks
contract.  1569 mismatches before this module; the delta is
the missing documented names built here: fitnlm (nonlinear
model struct in the fitlm style, Coefficients/Rsquared/RMSE/
Fitted/Residuals/CoefficientCovariance), mvregress (matrix
and cell design, mvn/ecm/cwls, missing responses by EM),
mvregresslike, plsregress (SIMPLS, PCTVAR, resubstitution or
k-fold MSE, stats.W/T2/residuals), coefCI and coefTest.
elasticnet is not a MathWorks function (elastic net is lasso
with 'Alpha' in (0,1), already present and verified).
Remaining mismatches are core defects catalogued in
fuzz318-fa.md, which an ext module cannot override.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "آمار و احتمال"

    def err(msg):
        raise EvalError(msg)

    def is_empty(v):
        if v is None or isinstance(v, (str, StructArray, CellArray)):
            return False
        try:
            a = H["as_array"](v)
        except EvalError:
            return False
        return isinstance(a, np.ndarray) and a.size == 0

    def mat(name, v, allow_nan=False):
        if text_of(v) is not None:
            err(f"{name}: ورودی باید ماتریس عددی باشد، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: ورودی باید حقیقی باشد")
            a = a.real
        a = np.asarray(a, dtype=float)
        if not allow_nan and not np.all(np.isfinite(a)):
            err(f"{name}: داده‌ها باید متناهی باشند (NaN/Inf نه)")
        return a

    def vec(name, v, n=None, allow_nan=False):
        a = mat(name, v, allow_nan=allow_nan).ravel()
        if n is not None and len(a) != n:
            err(f"{name}: باید {n} مؤلفه داشته باشد")
        return a

    def struct_of(fields):
        return StructArray(list(fields), [[dict(fields)]])

    def name_values(name, rest, allowed):
        if len(rest) % 2:
            err(f"{name}: گزینه‌ها جفت نام-مقدارند")
        opts = {}
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None:
                err(f"{name}: نام گزینه رشته است")
            key = key.strip().lower()
            if key not in allowed:
                err(f"{name}: گزینهٔ '{key}' شناخته نیست؛ گزینه‌ها: "
                    + "، ".join(sorted(allowed)))
            opts[key] = rest[i + 1]
        return opts

    def call_handle(it, fun, args, name):
        if text_of(fun) is not None:
            return it.call_named(text_of(fun), args, 1)
        try:
            return it.call_handle(fun, args, 1)
        except AttributeError:
            err(f"{name}: دستگیرهٔ تابع (@f) می‌خواهد")

    # ---------------------------------------------------------- fitnlm
    def fitnlm(it, a):
        from scipy import optimize as so
        from scipy import stats as st
        if len(a) < 4:
            err("fitnlm چهار ورودی می‌خواهد: "
                "mdl = fitnlm(X, y, modelfun, beta0)")
        X = mat("fitnlm", a[0], allow_nan=True)
        y = vec("fitnlm", a[1], allow_nan=True)
        fun = a[2]
        beta0 = vec("fitnlm", a[3])
        if X.shape[0] != len(y) and X.shape[1] == len(y) \
                and min(X.shape) == 1:
            X = X.T
        if X.shape[0] != len(y):
            err("fitnlm: شمار سطرهای X باید با طول y یکی باشد")
        if len(beta0) == 0:
            err("fitnlm: beta0 بردار ناتهی است")
        opts = name_values("fitnlm", list(a[4:]),
                           {"weights", "coefficientnames",
                            "options"})
        keep = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        X, y = X[keep], y[keep]
        n, p = len(y), len(beta0)
        if n <= p:
            err("fitnlm: مشاهده‌ها باید از شمار ضریب‌ها بیشتر باشند")
        weights = np.ones(n)
        if "weights" in opts:
            wv = opts["weights"]
            if text_of(wv) is None and not isinstance(
                    wv, (StructArray, CellArray)):
                try:
                    weights = vec("fitnlm", wv)
                except EvalError:
                    weights = None
            else:
                weights = None
            if weights is None:
                # function handle w(mu): iterate from unweighted fit
                wfun = wv
                weights = np.ones(n)
                for _ in range(20):
                    mdl_w = _fitnlm_core(it, X, y, fun, beta0,
                                         weights, name="fitnlm")
                    mu = mdl_w[1]
                    new_w = vec("fitnlm",
                                call_handle(it, wfun, [mu],
                                            "fitnlm"), n)
                    if np.any(new_w < 0) \
                            or not np.all(np.isfinite(new_w)):
                        err("fitnlm: Weights باید نامنفی و متناهی "
                            "باشد")
                    if np.max(np.abs(new_w - weights)) < 1e-10:
                        weights = new_w
                        break
                    weights = new_w
            else:
                if len(weights) == len(keep):
                    weights = weights[keep]
                if len(weights) != n or np.any(weights < 0) \
                        or not np.all(np.isfinite(weights)):
                    err("fitnlm: Weights بردار نامنفی هم‌طول y است")
        beta, fitted, resid, J = _fitnlm_core(
            it, X, y, fun, beta0, weights, name="fitnlm")
        dfe = n - p
        sse = float(np.sum(weights * resid ** 2))
        mse = sse / dfe
        Jw = J * np.sqrt(weights)[:, None]
        try:
            covb = mse * np.linalg.inv(Jw.T @ Jw)
        except np.linalg.LinAlgError:
            covb = mse * np.linalg.pinv(Jw.T @ Jw)
        se = np.sqrt(np.maximum(np.diag(covb), 0))
        with np.errstate(divide="ignore", invalid="ignore"):
            tstat = np.where(se > 0, beta / np.where(se > 0, se, 1),
                             np.nan)
        pval = 2 * st.t.sf(np.abs(tstat), dfe)
        sst = float(np.sum(weights * (y - np.average(
            y, weights=weights)) ** 2))
        ssr = sst - sse
        r2 = ssr / sst if sst > 0 else np.nan
        adj = 1 - (1 - r2) * (n - 1) / dfe if sst > 0 else np.nan
        hat = np.sum((Jw @ np.linalg.pinv(Jw.T @ Jw)) * Jw, axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            std_resid = resid / (np.sqrt(mse)
                                 * np.sqrt(np.maximum(1 - hat, 0)))
        ll = -n / 2 * (np.log(2 * np.pi * sse / n) + 1) \
            if sse > 0 else np.inf
        names = [f"b{i + 1}" for i in range(p)]
        if "coefficientnames" in opts:
            cn = opts["coefficientnames"]
            if isinstance(cn, CellArray):
                names = [text_of(v) for row in cn.data for v in row]
                if len(names) != p or any(v is None for v in names):
                    err("fitnlm: CoefficientNames سلول رشته‌ای "
                        "هم‌شمار ضریب‌هاست")
            else:
                err("fitnlm: CoefficientNames سلول رشته‌ای است")
        coef = struct_of({
            "Estimate": beta.reshape(-1, 1),
            "SE": se.reshape(-1, 1),
            "tStat": tstat.reshape(-1, 1),
            "pValue": pval.reshape(-1, 1)})
        mdl = struct_of({
            "Coefficients": coef,
            "CoefficientNames": CellArray(
                [[v] for v in names]),
            "CoefficientCovariance": covb,
            "NumCoefficients": np.array([[float(p)]]),
            "NumEstimatedCoefficients": np.array([[float(p)]]),
            "NumObservations": np.array([[float(n)]]),
            "DFE": np.array([[float(dfe)]]),
            "RMSE": np.array([[float(np.sqrt(mse))]]),
            "MSE": np.array([[float(mse)]]),
            "SSE": np.array([[float(sse)]]),
            "SSR": np.array([[float(ssr)]]),
            "SST": np.array([[float(sst)]]),
            "Rsquared": struct_of({
                "Ordinary": np.array([[float(r2)]]),
                "Adjusted": np.array([[float(adj)]])}),
            "Fitted": fitted.reshape(-1, 1),
            "Residuals": struct_of({
                "Raw": resid.reshape(-1, 1),
                "Standardized": std_resid.reshape(-1, 1)}),
            "LogLikelihood": np.array([[float(ll)]]),
            "ModelCriterion": struct_of({
                "AIC": np.array([[-2 * ll + 2 * (p + 1)]]),
                "BIC": np.array(
                    [[-2 * ll + np.log(n) * (p + 1)]]),
                "AICc": np.array(
                    [[-2 * ll + 2 * (p + 1)
                      + 2 * (p + 1) * (p + 2)
                      / max(n - p - 2, 1)]]),
                "CAIC": np.array(
                    [[-2 * ll + (np.log(n) + 1) * (p + 1)]])}),
            "ModelFun": fun,
            "Beta0": beta0.reshape(-1, 1),
        })
        return multi_out(it, [mdl])

    def _fitnlm_core(it, X, y, fun, beta0, weights, name):
        from scipy import optimize as so
        sw = np.sqrt(weights)

        def model(beta):
            out = call_handle(it, fun, [beta.reshape(-1, 1), X],
                              name)
            v = vec(name, out)
            if len(v) == 1 and len(y) > 1:
                v = np.full(len(y), v[0])
            if len(v) != len(y):
                err(f"{name}: modelfun باید بردار هم‌طول y برگرداند")
            return v

        sol = so.least_squares(
            lambda b: (model(b) - y) * sw, beta0,
            xtol=1e-14, ftol=1e-14, gtol=1e-14)
        beta = sol.x
        fitted = model(beta)
        # Jacobian by central differences on the model itself
        J = np.zeros((len(y), len(beta)))
        for j in range(len(beta)):
            h = 1e-6 * max(1.0, abs(beta[j]))
            bp = beta.copy(); bp[j] += h
            bm = beta.copy(); bm[j] -= h
            J[:, j] = (model(bp) - model(bm)) / (2 * h)
        return beta, fitted, y - fitted, J

    # ------------------------------------------------------- mvregress
    def _mv_designs(name, Xv, Y):
        """Return (designs list d-by-K, beta_shape, is_cell)."""
        n, d = Y.shape
        if isinstance(Xv, CellArray):
            cells = [v for row in Xv.data for v in row]
            if len(cells) != n:
                err(f"{name}: سلول X باید n={n} ماتریس طرح داشته "
                    "باشد")
            designs = []
            K = None
            for c in cells:
                Xi = mat(name, c, allow_nan=True)
                if Xi.shape[0] != d:
                    err(f"{name}: هر ماتریس طرح باید {d} سطر داشته "
                        "باشد")
                if K is None:
                    K = Xi.shape[1]
                elif Xi.shape[1] != K:
                    err(f"{name}: ماتریس‌های طرح باید شمار ستون "
                        "یکسان داشته باشند")
                designs.append(Xi)
            return designs, (K, 1), True
        X = mat(name, Xv, allow_nan=True)
        if X.shape[0] != n:
            err(f"{name}: شمار سطرهای X باید با Y یکی باشد")
        P = X.shape[1]
        designs = [np.kron(np.eye(d), X[i][None, :])
                   for i in range(n)]
        return designs, (P, d), False

    def _mv_gls(designs, Yfill, Sigma):
        Si = np.linalg.inv(Sigma)
        K = designs[0].shape[1]
        A = np.zeros((K, K))
        rhs = np.zeros(K)
        for Xi, yi in zip(designs, Yfill):
            A += Xi.T @ Si @ Xi
            rhs += Xi.T @ Si @ yi
        return np.linalg.solve(A, rhs), A

    def _mv_loglik(designs, Y, beta, Sigma, drop_missing):
        ll = 0.0
        used = 0
        for Xi, yi in zip(designs, Y):
            obs = ~np.isnan(yi)
            if drop_missing and not obs.all():
                continue
            if not obs.any():
                continue
            used += 1
            mu = Xi @ beta
            r = yi[obs] - mu[obs]
            S = Sigma[np.ix_(obs, obs)]
            sign, logdet = np.linalg.slogdet(S)
            if sign <= 0:
                err("mvregress: Sigma باید معین مثبت باشد")
            ll += -0.5 * (obs.sum() * np.log(2 * np.pi) + logdet
                          + r @ np.linalg.solve(S, r))
        return ll, used

    def _mv_covb(designs, Y, Sigma, drop_missing):
        K = designs[0].shape[1]
        A = np.zeros((K, K))
        for Xi, yi in zip(designs, Y):
            obs = ~np.isnan(yi)
            if drop_missing and not obs.all():
                continue
            if not obs.any():
                continue
            Xo = Xi[obs]
            Si = np.linalg.inv(Sigma[np.ix_(obs, obs)])
            A += Xo.T @ Si @ Xo
        return np.linalg.inv(A)

    def mvregress(it, a):
        if len(a) < 2:
            err("mvregress دو ورودی می‌خواهد: "
                "[beta, Sigma, E, CovB, logL] = mvregress(X, Y)")
        Y = mat("mvregress", a[1], allow_nan=True)
        if Y.size == 0:
            err("mvregress: Y ناتهی است")
        designs, beta_shape, is_cell = _mv_designs(
            "mvregress", a[0], Y)
        n, d = Y.shape
        K = designs[0].shape[1]
        opts = name_values(
            "mvregress", list(a[2:]),
            {"algorithm", "beta0", "covar0", "maxiter",
             "tolparam", "tolobj", "varformat", "vartype"})
        algo = text_of(opts.get("algorithm")) \
            if "algorithm" in opts else None
        if algo is not None:
            algo = algo.strip().lower()
            if algo not in ("mvn", "ecm", "cwls"):
                err("mvregress: algorithm یکی از 'mvn' و 'ecm' و "
                    "'cwls' است")
        if "varformat" in opts:
            vf = (text_of(opts["varformat"]) or "").lower()
            if vf not in ("beta", "full"):
                err("mvregress: varformat یا 'beta' است یا 'full'")
            if vf == "full":
                err("mvregress: varformat='full' هنوز پیاده نشده "
                    "است؛ 'beta' را به کار ببر")
        if "vartype" in opts:
            vt = (text_of(opts["vartype"]) or "").lower()
            if vt not in ("hessian", "fisher"):
                err("mvregress: vartype یا 'hessian' است یا 'fisher'")
        maxiter = 1000
        if "maxiter" in opts:
            maxiter = int(vec("mvregress", opts["maxiter"], 1)[0])
            if maxiter < 1:
                err("mvregress: maxiter عدد صحیح مثبت است")
        # rows with missing design are ignored
        keep = [i for i, Xi in enumerate(designs)
                if np.all(np.isfinite(Xi))]
        if not keep:
            err("mvregress: هیچ مشاهدهٔ کاملی در X نیست")
        designs = [designs[i] for i in keep]
        Yk = Y[keep]
        nk = len(keep)
        has_missing = bool(np.isnan(Yk).any())
        if algo is None:
            algo = "ecm" if has_missing else "mvn"
        beta = np.zeros(K)
        if "beta0" in opts:
            beta = vec("mvregress", opts["beta0"], K)
        Sigma = np.eye(d)
        if "covar0" in opts:
            Sigma = mat("mvregress", opts["covar0"])
            if Sigma.shape != (d, d):
                err(f"mvregress: covar0 ماتریس {d}×{d} است")
        if algo == "mvn":
            rows = [i for i in range(nk)
                    if not np.isnan(Yk[i]).any()]
            if len(rows) * d <= K:
                err("mvregress: مشاهدهٔ کامل برای برآورد بس نیست")
            dd = [designs[i] for i in rows]
            Yd = Yk[rows]
            # MLE: iterate GLS / Sigma (closed form for matrix
            # design, converges in one step there)
            Sigma = np.eye(d) if "covar0" not in opts else Sigma
            for _ in range(maxiter):
                beta_new, _ = _mv_gls(dd, Yd, Sigma)
                E = Yd - np.array([Xi @ beta_new for Xi in dd])
                Sigma_new = E.T @ E / len(rows)
                if np.max(np.abs(beta_new - beta)) < 1e-13 \
                        and np.max(np.abs(Sigma_new - Sigma)) < 1e-13:
                    beta, Sigma = beta_new, Sigma_new
                    break
                beta, Sigma = beta_new, Sigma_new
            E_full = Yk - np.array([Xi @ beta for Xi in designs])
            logL, _ = _mv_loglik(designs, Yk, beta, Sigma, True)
            CovB = _mv_covb(designs, Yk, Sigma, True)
        elif algo == "cwls":
            # GLS weighted by covar0 (identity by default), with
            # conditional imputation if responses are missing
            Sigma_w = Sigma.copy()
            beta, _ = _mv_gls(
                designs,
                np.where(np.isnan(Yk), 0.0, Yk), Sigma_w) \
                if not has_missing else (beta, None)
            for _ in range(maxiter if has_missing else 1):
                Yfill, _ = _mv_impute(designs, Yk, beta, Sigma_w)
                beta_new, _ = _mv_gls(designs, Yfill, Sigma_w)
                if np.max(np.abs(beta_new - beta)) < 1e-13:
                    beta = beta_new
                    break
                beta = beta_new
            Yfill, _ = _mv_impute(designs, Yk, beta, Sigma_w)
            E_full = Yfill - np.array(
                [Xi @ beta for Xi in designs])
            Sigma = E_full.T @ E_full / nk
            logL, _ = _mv_loglik(designs, Yk, beta, Sigma, False)
            CovB = _mv_covb(designs, Yk, Sigma, False)
        else:  # ecm: EM for missing responses
            if "beta0" not in opts or "covar0" not in opts:
                rows = [i for i in range(nk)
                        if not np.isnan(Yk[i]).any()]
                if rows:
                    dd = [designs[i] for i in rows]
                    b0, _ = _mv_gls(dd, Yk[rows], np.eye(d))
                    E0 = Yk[rows] - np.array(
                        [Xi @ b0 for Xi in dd])
                    if "beta0" not in opts:
                        beta = b0
                    if "covar0" not in opts:
                        Sigma = E0.T @ E0 / len(rows)
            for _ in range(maxiter):
                Yfill, Csum = _mv_impute(designs, Yk, beta, Sigma)
                beta_new, _ = _mv_gls(designs, Yfill, Sigma)
                E = Yfill - np.array(
                    [Xi @ beta_new for Xi in designs])
                Sigma_new = (E.T @ E + Csum) / nk
                done = np.max(np.abs(beta_new - beta)) < 1e-12 \
                    and np.max(np.abs(Sigma_new - Sigma)) < 1e-12
                beta, Sigma = beta_new, Sigma_new
                if done:
                    break
            Yfill, _ = _mv_impute(designs, Yk, beta, Sigma)
            E_full = Yfill - np.array(
                [Xi @ beta for Xi in designs])
            logL, _ = _mv_loglik(designs, Yk, beta, Sigma, False)
            CovB = _mv_covb(designs, Yk, Sigma, False)
        # residuals back on the original row set
        E_out = np.full((n, d), np.nan)
        E_out[keep] = E_full
        beta_out = beta.reshape(beta_shape, order="F") \
            if not is_cell else beta.reshape(-1, 1)
        return multi_out(it, [
            beta_out, Sigma, E_out, CovB,
            np.array([[float(logL)]])])

    def _mv_impute(designs, Y, beta, Sigma):
        Yfill = Y.copy()
        d = Y.shape[1]
        Csum = np.zeros((d, d))
        for i, (Xi, yi) in enumerate(zip(designs, Y)):
            obs = ~np.isnan(yi)
            if obs.all():
                continue
            mis = ~obs
            mu = Xi @ beta
            if obs.any():
                Yfill[i, mis] = mu[mis] + Sigma[np.ix_(mis, obs)] \
                    @ np.linalg.solve(
                        Sigma[np.ix_(obs, obs)], yi[obs] - mu[obs])
                C = np.zeros((d, d))
                C[np.ix_(mis, mis)] = Sigma[np.ix_(mis, mis)] \
                    - Sigma[np.ix_(mis, obs)] @ np.linalg.solve(
                        Sigma[np.ix_(obs, obs)],
                        Sigma[np.ix_(obs, mis)])
                Csum += C
            else:
                Yfill[i] = mu
                Csum += Sigma
        return Yfill, Csum

    def mvregresslike(it, a):
        if len(a) < 5:
            err("mvregresslike پنج ورودی می‌خواهد: "
                "[nlogL, COVB] = mvregresslike(X, Y, b, SIGMA, alg)")
        Y = mat("mvregresslike", a[1], allow_nan=True)
        designs, beta_shape, is_cell = _mv_designs(
            "mvregresslike", a[0], Y)
        n, d = Y.shape
        K = designs[0].shape[1]
        bmat = mat("mvregresslike", a[2])
        beta = bmat.ravel(order="F")
        if len(beta) != K:
            err(f"mvregresslike: b باید {K} مؤلفه داشته باشد")
        Sigma = mat("mvregresslike", a[3])
        if Sigma.shape != (d, d):
            err(f"mvregresslike: SIGMA ماتریس {d}×{d} است")
        if np.min(np.linalg.eigvalsh(
                (Sigma + Sigma.T) / 2)) <= 0:
            err("mvregresslike: SIGMA باید معین مثبت باشد")
        alg = (text_of(a[4]) or "").strip().lower()
        if alg not in ("mvn", "ecm", "cwls"):
            err("mvregresslike: alg یکی از 'mvn' و 'ecm' و 'cwls' "
                "است")
        if len(a) > 5:
            vtype = (text_of(a[5]) or "").lower()
            if vtype not in ("hessian", "fisher"):
                err("mvregresslike: type یا 'hessian' است یا "
                    "'fisher'")
        if len(a) > 6:
            vformat = (text_of(a[6]) or "").lower()
            if vformat not in ("beta", "full"):
                err("mvregresslike: format یا 'beta' است یا 'full'")
            if vformat == "full":
                err("mvregresslike: format='full' هنوز پیاده نشده "
                    "است؛ 'beta' را به کار ببر")
        keep = [i for i, Xi in enumerate(designs)
                if np.all(np.isfinite(Xi))]
        designs = [designs[i] for i in keep]
        Yk = Y[keep]
        drop = alg == "mvn"
        logL, _ = _mv_loglik(designs, Yk, beta, Sigma, drop)
        CovB = _mv_covb(designs, Yk, Sigma, drop)
        return multi_out(it, [np.array([[-float(logL)]]), CovB])

    # ------------------------------------------------------ plsregress
    def _simpls(X, Y, ncomp, intercept):
        n, p = X.shape
        m = Y.shape[1]
        mx = X.mean(0) if intercept else np.zeros(p)
        my = Y.mean(0) if intercept else np.zeros(m)
        X0, Y0 = X - mx, Y - my
        S = X0.T @ Y0
        R = np.zeros((p, ncomp)); P = np.zeros((p, ncomp))
        Q = np.zeros((m, ncomp)); T = np.zeros((n, ncomp))
        U = np.zeros((n, ncomp)); V = np.zeros((p, ncomp))
        for comp in range(ncomp):
            if m == 1:
                r = S[:, 0].copy()
            else:
                _, _, Vt = np.linalg.svd(S, full_matrices=False)
                r = S @ Vt[0]
            t = X0 @ r
            nt = np.linalg.norm(t)
            if nt == 0:
                err("plsregress: مؤلفهٔ PLS بعدی تعریف نمی‌شود "
                    "(رتبهٔ داده کمتر از ncomp است)")
            t = t / nt
            r = r / nt
            q = Y0.T @ t
            u = Y0 @ q
            pp = X0.T @ t
            v = pp - V[:, :comp] @ (V[:, :comp].T @ pp) \
                if comp else pp.copy()
            nv = np.linalg.norm(v)
            if nv == 0:
                err("plsregress: مؤلفهٔ PLS بعدی تعریف نمی‌شود "
                    "(رتبهٔ داده کمتر از ncomp است)")
            v = v / nv
            S = S - np.outer(v, v @ S)
            R[:, comp], P[:, comp], Q[:, comp] = r, pp, q
            T[:, comp], U[:, comp], V[:, comp] = t, u, v
        return mx, my, X0, Y0, R, P, Q, T, U

    def plsregress(it, a):
        if len(a) < 2:
            err("plsregress دو ورودی می‌خواهد: "
                "[XL, YL, XS, YS, BETA, PCTVAR, MSE, stats] = "
                "plsregress(X, Y, ncomp)")
        X = mat("plsregress", a[0])
        Y = mat("plsregress", a[1])
        if X.shape[0] != Y.shape[0]:
            err("plsregress: شمار سطرهای X و Y باید یکی باشد")
        n, p = X.shape
        m = Y.shape[1]
        rest = list(a[2:])
        ncomp = None
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StructArray):
            ncomp = vec("plsregress", rest.pop(0), 1)[0]
        opts = name_values("plsregress", rest,
                           {"cv", "intercept", "options"})
        intercept = True
        if "intercept" in opts:
            intercept = bool(vec("plsregress",
                                 opts["intercept"], 1)[0])
        maxcomp = min(n - 1, p)
        if ncomp is None:
            ncomp = maxcomp
        if ncomp != int(ncomp) or ncomp < 0 or ncomp > maxcomp:
            err(f"plsregress: ncomp عدد صحیح میان 0 و {maxcomp} "
                "است")
        ncomp = int(ncomp)
        mx, my, X0, Y0, R, P, Q, T, U = _simpls(
            X, Y, ncomp, intercept)
        slopes = R @ Q.T
        if intercept:
            beta = np.vstack([my - mx @ slopes, slopes])
        else:
            beta = slopes
        ssx = np.sum(X0 ** 2)
        ssy = np.sum(Y0 ** 2)
        pctvar = np.vstack([
            np.sum(P ** 2, 0) / ssx if ssx > 0
            else np.zeros(ncomp),
            np.sum(Q ** 2, 0) / ssy if ssy > 0
            else np.zeros(ncomp)])
        cv = opts.get("cv")
        if cv is None or (text_of(cv) or "").lower() \
                == "resubstitution":
            mse = np.zeros((2, ncomp + 1))
            for j in range(ncomp + 1):
                mse[0, j] = np.mean(
                    (X0 - T[:, :j] @ P[:, :j].T) ** 2)
                mse[1, j] = np.mean(
                    (Y0 - T[:, :j] @ Q[:, :j].T) ** 2)
        else:
            k = vec("plsregress", cv, 1)[0]
            if k != int(k) or k < 2 or k > n:
                err("plsregress: CV یا 'resubstitution' است یا "
                    "عدد صحیح میان 2 و n")
            k = int(k)
            sse = np.zeros((2, ncomp + 1))
            for fold in range(k):
                test = np.arange(n) % k == fold
                train = ~test
                mxf, myf, X0f, Y0f, Rf, Pf, Qf, Tf, Uf = _simpls(
                    X[train], Y[train], ncomp, intercept)
                Xte = X[test] - mxf
                Yte = Y[test] - myf
                for j in range(ncomp + 1):
                    # scores for test rows via weights R
                    Tte = Xte @ Rf[:, :j] if j else \
                        np.zeros((test.sum(), 0))
                    sse[0, j] += np.sum(
                        (Xte - Tte @ Pf[:, :j].T) ** 2)
                    sse[1, j] += np.sum(
                        (Yte - Tte @ Qf[:, :j].T) ** 2)
            mse = np.vstack([sse[0] / (n * p), sse[1] / (n * m)])
        if ncomp:
            var_t = np.var(T, axis=0, ddof=1)
            t2 = np.sum(T ** 2 / var_t, axis=1)
        else:
            t2 = np.zeros(n)
        stats = struct_of({
            "W": R,
            "T2": t2.reshape(-1, 1),
            "Xresiduals": X0 - T @ P.T,
            "Yresiduals": Y0 - T @ Q.T})
        return multi_out(it, [P, Q, T, U, beta, pctvar, mse,
                              stats])

    # ------------------------------------------------- coefCI / coefTest
    def _model_coef(name, mdl):
        if not isinstance(mdl, StructArray) or mdl.size != 1:
            err(f"{name}: mdl مدل fitlm/fitglm/fitnlm است")
        fields = mdl.data[0][0]
        if "Coefficients" not in fields:
            err(f"{name}: mdl مدل fitlm/fitglm/fitnlm است")
        coef = fields["Coefficients"]
        if isinstance(coef, StructArray):
            cf = coef.data[0][0]
            est = vec(name, cf["Estimate"])
            se = vec(name, cf["SE"])
        elif hasattr(coef, "names") and hasattr(coef, "cols"):
            # fitlm/fitglm Coefficients is a table in Taraz
            cols = {nm: coef.cols[i]
                    for i, nm in enumerate(coef.names)}
            if "Estimate" not in cols or "SE" not in cols:
                err(f"{name}: mdl.Coefficients جدول ضریب‌هاست")
            est = vec(name, cols["Estimate"])
            se = vec(name, cols["SE"])
        else:
            err(f"{name}: mdl.Coefficients ساختار ضریب‌هاست")
        dfe = None
        if "DFE" in fields:
            dfe = float(vec(name, fields["DFE"], 1)[0])
        return fields, est, se, dfe

    def coef_ci(it, a):
        from scipy import stats as st
        if len(a) < 1 or len(a) > 2:
            err("coefCI یک یا دو ورودی می‌خواهد: "
                "ci = coefCI(mdl, alpha)")
        fields, est, se, dfe = _model_coef("coefCI", a[0])
        alpha = 0.05
        if len(a) == 2:
            alpha = float(vec("coefCI", a[1], 1)[0])
            if not 0 < alpha < 1:
                err("coefCI: alpha میان 0 و 1 است")
        if dfe is None or dfe <= 0:
            err("coefCI: درجهٔ آزادی خطای مدل معلوم نیست")
        # GLM models use the normal quantile (dispersion known
        # or estimated); linear/nonlinear models use t.
        if "Distribution" in fields and "Link" in fields:
            crit = st.norm.ppf(1 - alpha / 2)
        else:
            crit = st.t.ppf(1 - alpha / 2, dfe)
        return multi_out(it, [np.column_stack(
            [est - crit * se, est + crit * se])])

    def coef_test(it, a):
        from scipy import stats as st
        if len(a) < 1 or len(a) > 4:
            err("coefTest یک تا چهار ورودی می‌خواهد: "
                "[p, F] = coefTest(mdl, H, c, d)")
        fields, est, se, dfe = _model_coef("coefTest", a[0])
        p = len(est)
        if dfe is None or dfe <= 0:
            err("coefTest: درجهٔ آزادی خطای مدل معلوم نیست")
        intercept = False
        if "Intercept" in fields:
            intercept = bool(vec("coefTest",
                                 fields["Intercept"], 1)[0])
        default_h = len(a) == 1
        if default_h:
            if intercept and p > 1:
                H = np.column_stack([np.zeros(p - 1), np.eye(p - 1)])
            else:
                H = np.eye(p)
            c = np.zeros(H.shape[0])
        else:
            H = mat("coefTest", a[1])
            if H.shape[1] != p:
                err(f"coefTest: H باید {p} ستون داشته باشد")
            c = vec("coefTest", a[2], H.shape[0]) \
                if len(a) > 2 else np.zeros(H.shape[0])
        d = float(vec("coefTest", a[3], 1)[0]) \
            if len(a) > 3 else 0.0
        q = H.shape[0]
        diff = H @ est - c
        if "CoefficientCovariance" in fields:
            covb = mat("coefTest", fields["CoefficientCovariance"])
            if covb.shape != (p, p):
                err("coefTest: CoefficientCovariance مدل ناسازگار "
                    "است")
            middle = H @ covb @ H.T
            F = float(diff @ np.linalg.solve(middle, diff) / q)
        elif default_h and intercept and p > 1 \
                and "Rsquared" in fields:
            r2s = fields["Rsquared"]
            r2 = float(vec("coefTest",
                           r2s.data[0][0]["Ordinary"], 1)[0])
            F = float((r2 / q) / ((1 - r2) / dfe))
        elif q == 1 and np.count_nonzero(H) == 1:
            j = int(np.argmax(np.abs(H[0])))
            if abs(H[0, j]) != 1:
                err("coefTest: برای این H ماتریس کوواریانس "
                    "ضریب‌ها لازم است و مدل آن را ندارد")
            F = float((diff[0] / se[j]) ** 2)
        else:
            err("coefTest: برای این H ماتریس کوواریانس ضریب‌ها "
                "لازم است و مدل آن را ندارد (fitlm تراز "
                "CoefficientCovariance ندارد)")
        if d != 0:
            # noncentral F: p for F statistic against
            # noncentrality d (documented fourth argument)
            pval = float(st.ncf.sf(F, q, dfe, d))
        else:
            pval = float(st.f.sf(F, q, dfe))
        return multi_out(it, [np.array([[pval]]),
                              np.array([[F]])])

    return {
        "fitnlm": (
            fitnlm,
            "mdl = fitnlm(X, y, modelfun, beta0)  یا  "
            "fitnlm(X, y, modelfun, beta0, 'Weights', w)\n"
            "مدل رگرسیون غیرخطی: modelfun(beta, X) پاسخ پیش‌بینی‌شده "
            "را می‌دهد و برازش کمترین مربعات (وزن‌دار با Weights) "
            "از beta0 آغاز می‌شود؛ سطرهای NaN حذف می‌شوند. "
            "mdl.Coefficients جدول Estimate/SE/tStat/pValue و "
            "mdl.Rsquared و mdl.RMSE و mdl.DFE و mdl.Fitted و "
            "mdl.Residuals.Raw و mdl.CoefficientCovariance و "
            "mdl.ModelFun دارد و coefCI روی آن کار می‌کند؛ "
            "predict برای مدل غیرخطی هنوز در هسته نیست.\n"
            "مثال: mdl = fitnlm((0:5)', 2*exp(0.5*(0:5)'), "
            "@(b, X) b(1)*exp(b(2)*X(:,1)), [1; 0])",
            (-1, 1), cat),
        "mvregress": (
            mvregress,
            "[beta, Sigma, E, CovB, logL] = mvregress(X, Y)  یا  "
            "mvregress(X, Y, 'algorithm', 'ecm')\n"
            "رگرسیون خطی چندمتغیره: X یا ماتریس طرح n×P مشترک همهٔ "
            "پاسخ‌هاست (beta ماتریس P×d، عرض از مبدأ را خودت با "
            "ستون ones بگذار) یا سلول nتایی ماتریس‌های طرح d×K "
            "(beta بردار Kتایی). algorithm یکی از 'mvn' (پیش‌فرض "
            "دادهٔ کامل، سطرهای ناقص حذف) و 'ecm' (پیش‌فرض با "
            "پاسخ گمشدهٔ NaN، بیشینهٔ درست‌نمایی با EM) و 'cwls' "
            "(کمترین مربعات وزن‌دار با covar0) است؛ 'beta0' و "
            "'covar0' و 'maxiter' هم هست. Sigma کوواریانس خطا، "
            "E مانده‌ها (برای پاسخ گمشده: مقدار درون‌نهاده منهای "
            "برازش)، CovB کوواریانس ضریب‌ها و logL لگاریتم "
            "درست‌نمایی است.\n"
            "مثال: [beta, Sigma] = mvregress([ones(4,1) (1:4)'], "
            "[2 1; 4 2; 5 5; 8 6])",
            (-1, 5), cat),
        "mvregresslike": (
            mvregresslike,
            "[nlogL, COVB] = mvregresslike(X, Y, b, SIGMA, alg)\n"
            "منفی لگاریتم درست‌نمایی رگرسیون چندمتغیره در ضریب‌های "
            "b و کوواریانس SIGMA؛ X و Y و alg همان قرارداد "
            "mvregress را دارند ('mvn' سطرهای ناقص را حذف می‌کند، "
            "'ecm' و 'cwls' روی پاسخ‌های مشاهده‌شده حاشیه‌ای "
            "می‌گیرند) و COVB کوواریانس برآوردی ضریب‌هاست.\n"
            "مثال: [beta, Sigma] = mvregress([ones(4,1) (1:4)'], "
            "[2 1; 4 2; 5 5; 8 6]); nlogL = mvregresslike("
            "[ones(4,1) (1:4)'], [2 1; 4 2; 5 5; 8 6], beta(:), "
            "Sigma, 'mvn')",
            (-1, 2), cat),
        "plsregress": (
            plsregress,
            "[XL, YL, XS, YS, BETA, PCTVAR, MSE, stats] = "
            "plsregress(X, Y, ncomp)  یا  plsregress(X, Y, ncomp, "
            "'CV', 5)\n"
            "رگرسیون کمترین مربعات جزئی با الگوریتم SIMPLS روی "
            "دادهٔ مرکززدوده: XL و YL بارها، XS و YS نمره‌ها، "
            "BETA ضریب‌ها با عرض از مبدأ در سطر نخست (پیش‌بینی "
            "[ones(n,1) X]*BETA)، PCTVAR کسر واریانس توضیح‌داده‌شدهٔ "
            "هر مؤلفه در X (سطر نخست) و Y (سطر دوم)، MSE ماتریس "
            "2×(ncomp+1) خطای میانگین مربع برای 0 تا ncomp مؤلفه "
            "(پیش‌فرض بازجایگذاری، با 'CV',k اعتبارسنجی kتایی) و "
            "stats دارای W و T2 و Xresiduals و Yresiduals است. "
            "ncomp پیش‌فرض min(n-1,p) و 'Intercept',false "
            "مرکززدایی و عرض از مبدأ را برمی‌دارد.\n"
            "مثال: [XL, YL, XS, YS, BETA] = plsregress("
            "[1 2; 2 1; 3 3; 4 2; 5 5], [3; 3; 6; 6; 10], 2)",
            (-1, 8), cat),
        "coefCI": (
            coef_ci,
            "ci = coefCI(mdl)  یا  coefCI(mdl, alpha)\n"
            "بازه‌های اطمینان ضریب‌های مدل fitlm/fitglm/fitnlm؛ "
            "هر سطر [کران پایین، کران بالا] برای یک ضریب است و "
            "alpha پیش‌فرض 0.05 است (مدل خطی و غیرخطی چندک t با "
            "DFE درجهٔ آزادی، مدل تعمیم‌یافته چندک نرمال).\n"
            "مثال: mdl = fitlm((1:5)', [3.1; 5.0; 6.9; 9.2; "
            "10.8]); ci = coefCI(mdl)",
            (-1, 1), cat),
        "coefTest": (
            coef_test,
            "[p, F] = coefTest(mdl)  یا  coefTest(mdl, H, c)\n"
            "آزمون فرض خطی H*beta = c روی ضریب‌های مدل؛ بی H همهٔ "
            "ضریب‌های جز عرض از مبدأ صفر آزموده می‌شوند. F آمارهٔ "
            "F با rank(H) و DFE درجهٔ آزادی و p مقدار p آن است. "
            "برای H کلی ماتریس CoefficientCovariance مدل لازم است "
            "(fitnlm دارد؛ fitlm تراز ندارد و آنجا فقط آزمون "
            "پیش‌فرض و تک‌ضریبی کار می‌کند).\n"
            "مثال: mdl = fitlm((1:5)', [3.1; 5.0; 6.9; 9.2; "
            "10.8]); [p, F] = coefTest(mdl)",
            (-1, 2), cat),
    }
