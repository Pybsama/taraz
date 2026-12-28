"""Plan-2 step 321 (Lane 1): regression defects D1-D8 from
fuzz318-fa.md (483 mismatches / 2879 elements after
ext_fuzz318, exactly these eight classes).  Every form
already exact delegates to the captured original; witnesses
are the documented MathWorks contracts catalogued there,
checked against analytic normal equations / WLS, Pearson
dispersion, hat-matrix studentization and soft thresholding
in test_compat321.py.

D1  regress removes NaN rows as missing and returns a basic
    solution for rank-deficient X (greedy in-order column
    selection, zero coefficient and zero-width interval for
    a dependent column); residuals of removed rows are NaN.
    Full-rank finite input delegates unchanged.
D2  fitlm gains the documented LinearModel properties MSE,
    SSE, SSR, SST, Fitted, Residuals (Raw/Pearson/
    Standardized), CoefficientCovariance, NumCoefficients,
    NumEstimatedCoefficients, LogLikelihood and
    ModelCriterion (AIC/BIC/AICc/CAIC), and the options
    Weights (WLS), RobustOpts (bisquare/huber/... IRLS),
    Exclude, PredictorNames and modelspec ('linear',
    'interactions', 'purequadratic', 'quadratic', a formula
    'y ~ x1 + x2', or a terms matrix).  Plain and
    Intercept-only calls delegate and are enriched, so the
    Coefficients table is byte-identical to the original.
    SST is centred with an intercept and uncentred without,
    matching the original Rsquared definition.
D3  fitglm accepts the documented forms fitglm(X,y)
    (normal default), a modelspec, and name-value pairs
    'Distribution', 'Link', 'Intercept', 'Weights',
    'Offset', 'Exclude', 'estdisp'; Distribution is a
    struct with Name, and Fitted, Residuals,
    CoefficientCovariance, NumCoefficients and
    CoefficientNames are present.  The fit itself is the
    captured glmfit, so coefficients/SE/deviance are the
    already-verified originals.  The legacy positional
    distribution spelling keeps working.
D4  glmfit stats gains sfit (Pearson dispersion estimate
    sum(residp^2)/dfe), s (sqrt(sfit) when dispersion is
    estimated, else the theoretical 1) and estdisp becomes
    the documented 0/1 flag (estimated for normal, gamma
    and inverse gaussian, or as forced by 'estdisp').
    The original already rescaled se/covb for a forced
    'estdisp', so only the fields change.
D5  robustfit stats gains ols_s (OLS sigma), mad_s
    (median|r-median(r)|/0.6745), robust_s (the final
    scale, stats.s: mad_s, or the residual RMS when the
    MAD is zero) and rstud (r/(robust_s*sqrt(1-h))).
    A function-handle wfun is also accepted (IRLS).
D6  lasso FitInfo.Lambda is ascending and the B columns
    follow it, for a supplied Lambda and for the default
    path; 'Intercept',false (no centring, FitInfo.Intercept
    zero), 'Weights' and 'CV',k are accepted.  CV folds are
    deterministic (observation i in fold mod(i,k); MATLAB
    partitions randomly, so fold order is not part of the
    contract), FitInfo.MSE/SE are the cross-validated MSE
    and its standard error, and IndexMinMSE / Index1SE /
    LambdaMinMSE / Lambda1SE follow the documented rules.
    The plain path delegates with Lambda pre-sorted.
D7  statset/statget are new (+2 builtins): statset('nlinfit')
    carries the documented defaults (TolFun/TolX 1e-8,
    MaxIter 100, Display 'off', Robust 'off',
    RobustWgtFun 'bisquare', Tune 4.685, DerivStep
    eps^(1/3), FunValCheck 'on'), the merge and name-value
    forms work, and an unknown option name errors in both.
    nlinfit accepts the options struct (TolFun/TolX/
    MaxIter/Display/Robust/RobustWgtFun/Tune/DerivStep/
    FunValCheck) plus observation Weights; the four-
    argument form delegates unchanged.
D8  predict and feval evaluate a NonlinearModel (ModelFun
    at Coefficients.Estimate), predict handles the
    Distribution-struct GLM and modelspec designs, and
    [ypred, yci] = predict(mdl, Xnew, 'Alpha', a,
    'Prediction', 'curve'/'observation') returns the
    documented interval (t for linear/nonlinear, normal
    on the link scale for GLM).  Other models delegate.

Help/category/arity are re-registered verbatim except
nlinfit (options argument: (-1, 5)) and predict ((-1, 2));
statset/statget are new, so the builtin count rises by 2.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if isinstance(out, tuple):
            return list(out)
        return [out]

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def nonempty(v):
        return v is not None and not is_empty(v)

    def struct_of(fields):
        return StructArray(list(fields), [[dict(fields)]])

    def struct_rebuild(s, updates):
        fields = list(s.fields)
        row = dict(s.data[0][0])
        for k, v in updates.items():
            if k not in fields:
                fields.append(k)
            row[k] = v
        return StructArray(fields, [[row]])

    def field_of(s, name):
        if isinstance(s, StructArray) and s.size == 1:
            for f in s.fields:
                if f.lower() == name.lower():
                    return s.data[0][0][f]
        return None

    def fields_dict(s):
        if isinstance(s, StructArray) and s.size == 1:
            return dict(s.data[0][0])
        return {}

    def mat(name, v, what="ورودی", allow_nan=False):
        if text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(name, f"{what} ماتریس عددی است")
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} ماتریس حقیقی است")
            a = a.real
        a = np.asarray(a, dtype=float)
        if not allow_nan and not np.all(np.isfinite(a)):
            err(name, f"{what} باید متناهی باشد (NaN/Inf نه)")
        return a

    def vec(name, v, what="ورودی", allow_nan=False):
        return mat(name, v, what, allow_nan=allow_nan).ravel()

    def scalar(name, v, what="ورودی"):
        a = vec(name, v, what)
        if len(a) != 1:
            err(name, f"{what} اسکالر است")
        return float(a[0])

    def bool_of(name, v, what="گزینه"):
        t = text_of(v)
        if t is not None:
            if t.strip().lower() in ("on", "true", "yes"):
                return True
            if t.strip().lower() in ("off", "false", "no"):
                return False
            err(name, f"{what} یا true/false است یا 'on'/'off'")
        a = np.asarray(v)
        if a.size == 1 and a.dtype.kind in "biuf":
            return bool(a.ravel()[0])
        err(name, f"{what} منطقی است")

    def cellstr(name, v, what="گزینه"):
        if isinstance(v, CellArray):
            out = [text_of(c) for row in v.data for c in row]
            if any(t is None for t in out):
                err(name, f"{what} سلول رشته‌ای است")
            return out
        t = text_of(v)
        if t is not None:
            return [t]
        err(name, f"{what} سلول رشته‌ای است")

    def name_values(name, rest, allowed):
        """allowed: {lower: canonical}; returns {canonical: v}"""
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند، مثل 'Alpha', 0.01")
        opts = {}
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None:
                err(name, "نام گزینه رشته است")
            canon = allowed.get(key.strip().lower())
            if canon is None:
                err(name, f"گزینهٔ '{key}' شناخته نیست؛ گزینه‌ها: "
                          + "، ".join(sorted(set(
                              allowed.values()))))
            opts[canon] = rest[i + 1]
        return opts

    def call_handle(it, fun, args, name):
        if text_of(fun) is not None:
            return it.call_named(text_of(fun), args, 1)
        try:
            return it.call_handle(fun, args, 1)
        except AttributeError:
            err(name, "دستگیرهٔ تابع (@f) می‌خواهد")

    def xy(name, xv, yv, allow_nan=False):
        """X (n x p), y (n,) with the row-vector courtesy."""
        y = vec(name, yv, "y", allow_nan=allow_nan)
        X = mat(name, xv, "X", allow_nan=allow_nan)
        if X.shape[0] != len(y) and X.shape[1] == len(y) \
                and min(X.shape) == 1:
            X = X.T
        if X.shape[0] != len(y):
            err(name, "شمار سطرهای X باید با طول y یکی باشد")
        return X, y

    def drop_rows(name, X, y, opts, extra):
        """Exclude option + NaN rows; extra: {key: vector}."""
        n = len(y)
        keep = np.ones(n, bool)
        if "Exclude" in opts:
            ex = vec(name, opts["Exclude"], "Exclude",
                     allow_nan=True)
            if len(ex) == n and np.all(np.isin(
                    ex[~np.isnan(ex)], [0.0, 1.0])):
                keep &= ex == 0
            elif np.all(np.isfinite(ex)) and len(ex) \
                    and np.all(ex == np.round(ex)) \
                    and ex.min() >= 1 and ex.max() <= n:
                keep[ex.astype(int) - 1] = False
            elif len(ex) == 0:
                pass
            else:
                err(name, "Exclude بردار منطقی هم‌طول y یا "
                          "شاخص سطرهای حذف‌شونده است")
        keep &= np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        out = {}
        for k, v in extra.items():
            if v is None:
                out[k] = None
            else:
                if len(v) != n:
                    err(name, f"{k} بردار هم‌طول y است")
                out[k] = v[keep]
        return X[keep], y[keep], out, keep

    # ------------------------------------------------ modelspec
    SPEC_WORDS = ("linear", "interactions", "purequadratic",
                  "quadratic")

    def var_index(name, tok, pred_names):
        tok = tok.strip()
        if tok in pred_names:
            return pred_names.index(tok)
        if len(tok) > 1 and tok[0] in "xX" and tok[1:].isdigit():
            i = int(tok[1:]) - 1
            if 0 <= i < len(pred_names):
                return i
        err(name, f"پیش‌بین '{tok}' در فرمول شناخته نیست؛ "
                  "پیش‌بین‌ها: " + "، ".join(pred_names))

    def term_of(pairs):
        """[(index, power)] -> canonical term tuple."""
        acc = {}
        for i, pw in pairs:
            acc[i] = acc.get(i, 0) + pw
        return tuple(sorted((i, pw) for i, pw in acc.items()
                            if pw))

    def factor_terms(name, tok, pred_names):
        """One factor: xi, xi^2, or (xi+xj+...)^2."""
        tok = tok.strip()
        if tok.startswith("(") and tok.endswith(")^2"):
            inner = tok[1:-3]
            vars_ = [var_index(name, t, pred_names)
                     for t in inner.split("+")]
            terms = [( (i, 1),) for i in vars_]
            terms += [((i, 2),) for i in vars_]
            terms += [term_of([(vars_[a], 1), (vars_[b], 1)])
                      for a in range(len(vars_))
                      for b in range(a + 1, len(vars_))]
            return terms
        if "^" in tok:
            base, pw = tok.rsplit("^", 1)
            if not pw.strip().isdigit():
                err(name, f"توان در '{tok}' عدد صحیح است")
            return [((var_index(name, base, pred_names),
                      int(pw)),)]
        return [((var_index(name, tok, pred_names), 1),)]

    def formula_terms(name, rhs, pred_names):
        terms, intercept = [], None
        # split on top-level + and -
        parts, depth, cur, sign = [], 0, "", "+"
        for ch in rhs:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if depth == 0 and ch in "+-" and cur.strip():
                parts.append((sign, cur))
                sign, cur = ch, ""
            else:
                cur += ch
        if cur.strip():
            parts.append((sign, cur))
        for sign, tok in parts:
            tok = tok.strip()
            if tok == "1":
                intercept = sign == "+"
                continue
            if sign == "-":
                err(name, "حذف جمله با '-' در فرمول پشتیبانی "
                          "نمی‌شود، جز '- 1' برای بی‌عرض‌از‌مبدأ")
            if "*" in tok:
                factors = [factor_terms(name, f, pred_names)
                           for f in tok.split("*")]
                # all nonempty subset products
                combos = [()]
                for fac in factors:
                    combos += [term_of(list(c) + list(f))
                               for c in list(combos) for f in fac]
                terms += [c for c in combos if c]
            elif ":" in tok:
                pairs = []
                for f in tok.split(":"):
                    for t in factor_terms(name, f, pred_names):
                        pairs += list(t)
                terms.append(term_of(pairs))
            else:
                terms += factor_terms(name, tok, pred_names)
        seen, out = set(), []
        for t in terms:
            if t not in seen:
                seen.add(t)
                out.append(t)
        return out, intercept

    def expand_spec(name, spec, p, pred_names):
        """-> (terms, intercept_or_None, label)"""
        main = [((i, 1),) for i in range(p)]
        inter = [term_of([(i, 1), (j, 1)])
                 for i in range(p) for j in range(i + 1, p)]
        squares = [((i, 2),) for i in range(p)]
        if spec is None:
            return main, None, "linear"
        t = text_of(spec)
        if t is not None:
            word = t.strip().lower()
            if word == "linear":
                return main, None, "linear"
            if word == "interactions":
                return main + inter, None, "interactions"
            if word == "purequadratic":
                return main + squares, None, "purequadratic"
            if word == "quadratic":
                return main + inter + squares, None, "quadratic"
            if "~" in t:
                rhs = t.split("~", 1)[1]
                terms, intercept = formula_terms(
                    name, rhs, pred_names)
                return terms, intercept, t.strip()
            err(name, f"modelspec '{t}' شناخته نیست؛ یکی از "
                      "'linear'، 'interactions'، "
                      "'purequadratic'، 'quadratic' یا فرمول "
                      "'y ~ x1 + x2' است")
        # terms matrix: one row per term, exponents per column
        M = mat(name, spec, "modelspec")
        if M.shape[1] != p:
            err(name, "ماتریس جمله‌ها باید به شمار پیش‌بین‌ها "
                      "ستون داشته باشد")
        terms, intercept = [], None
        for row in M:
            if np.all(row == 0):
                intercept = True
                continue
            if np.any(row < 0) or np.any(row != np.round(row)):
                err(name, "توان‌های ماتریس جمله‌ها عدد صحیح "
                          "نامنفی‌اند")
            terms.append(term_of(
                [(i, int(row[i])) for i in range(p) if row[i]]))
        return terms, intercept, "terms"

    def design(X, terms, intercept):
        cols = [np.ones(len(X))] if intercept else []
        for term in terms:
            col = np.ones(len(X))
            for i, pw in term:
                col = col * X[:, i] ** pw
            cols.append(col)
        if not cols:
            return np.empty((len(X), 0))
        return np.column_stack(cols)

    def term_names(terms, intercept, pred_names):
        names = ["(Intercept)"] if intercept else []
        for term in terms:
            names.append(":".join(
                pred_names[i] if pw == 1
                else f"{pred_names[i]}^{pw}"
                for i, pw in term))
        return names

    def is_spec_arg(v):
        t = text_of(v)
        if t is not None:
            return t.strip().lower() in SPEC_WORDS or "~" in t
        return isinstance(v, np.ndarray) and v.size > 0

    # ------------------------------------------------ robust core
    TUNE_DEFAULT = {"bisquare": 4.685, "huber": 1.345,
                    "cauchy": 2.385, "fair": 1.400,
                    "logistic": 1.205, "andrews": 1.339,
                    "talwar": 2.795, "welsch": 2.985,
                    "ols": 1.0}

    def robust_weights(wfun, u):
        """u = r/(tune*s); weights of the named wfun."""
        au = np.abs(u)
        if wfun == "bisquare":
            return np.where(au < 1, (1 - u ** 2) ** 2, 0.0)
        if wfun == "huber":
            return np.where(au <= 1, 1.0, 1.0 / np.maximum(au, 1e-300))
        if wfun == "cauchy":
            return 1.0 / (1 + u ** 2)
        if wfun == "fair":
            return 1.0 / (1 + au)
        if wfun == "logistic":
            return np.where(au < 1e-8, 1.0, np.tanh(u) / np.where(
                au < 1e-8, 1.0, u))
        if wfun == "andrews":
            return np.where(au < 1, np.sin(np.pi * u)
                            / np.where(au < 1e-8, 1.0, np.pi * u),
                            0.0)
        if wfun == "talwar":
            return np.where(au < 1, 1.0, 0.0)
        if wfun == "welsch":
            return np.exp(-u ** 2)
        return np.ones_like(u)  # ols

    def mad_scale(r):
        return float(np.median(np.abs(r - np.median(r))) / 0.6745)

    def wls(D, y, w):
        sw = np.sqrt(w)
        beta, *_ = np.linalg.lstsq(D * sw[:, None], y * sw,
                                   rcond=None)
        return beta

    def robust_irls(name, D, y, base_w, wfun, tune, it=None):
        """-> beta, final total weights, scale s (unadjusted)"""
        n, p = D.shape
        w = base_w.copy()
        beta = wls(D, y, w)
        s = mad_scale(y - D @ beta)
        for _ in range(100):
            r = y - D @ beta
            s = mad_scale(r)
            if s <= 0:
                break
            s_adj = s / np.sqrt(max(1 - p / n, 1e-12)) \
                if n > p else s
            if isinstance(wfun, str):
                rw = robust_weights(wfun, r / (tune * s_adj))
            else:
                rw = vec(name, call_handle(
                    it, wfun,
                    [(r / (tune * s_adj)).reshape(-1, 1)], name),
                    "wfun")
                if len(rw) != n or np.any(rw < 0) \
                        or not np.all(np.isfinite(rw)):
                    err(name, "wfun باید وزن نامنفی هم‌طول y "
                              "برگرداند")
            w_new = base_w * rw
            if np.sum(w_new > 0) < max(p, 1):
                break
            beta_new = wls(D, y, w_new)
            done = np.max(np.abs(beta_new - beta)) \
                < 1e-12 * (1 + np.max(np.abs(beta)))
            beta, w = beta_new, w_new
            if done:
                break
        r = y - D @ beta
        s = mad_scale(r)
        if s <= 0:
            s = float(np.sqrt(np.mean(r ** 2)))
        return beta, w, s

    # ------------------------------------------------ D1 regress
    def regress(it, a):
        a = list(a)
        if len(a) < 2 or len(a) > 3:
            return ORIG["regress"](it, a)
        y = vec("regress", a[0], "y", allow_nan=True)
        X = mat("regress", a[1], "X", allow_nan=True)
        if X.shape[0] != len(y):
            err("regress", "شمار سطرهای X باید با طول y یکی باشد")
        alpha = scalar("regress", a[2], "alpha") \
            if len(a) == 3 else 0.05
        if not 0 < alpha < 1:
            err("regress", "alpha باید میان 0 و 1 باشد")
        n, p = X.shape
        if np.any(np.isinf(y)) or np.any(np.isinf(X)):
            err("regress", "داده‌ها باید متناهی باشند (Inf نه)؛ "
                           "NaN دادهٔ گمشده شمرده و حذف می‌شود")
        keep = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        Xk, yk = X[keep], y[keep]
        nk = len(yk)
        if nk <= p:
            err("regress", "مشاهده‌ها باید از شمار ضریب‌ها "
                           "بیشتر باشند")
        if keep.all() and np.linalg.matrix_rank(Xk) == p:
            return ORIG["regress"](it, a)  # already exact
        from scipy import stats as st
        # greedy in-order column selection: a dependent column
        # gets a zero coefficient (basic solution)
        kept_cols, basis = [], []
        for j in range(p):
            col = Xk[:, j].astype(float)
            resid = col.copy()
            for q in basis:
                resid = resid - q * (q @ resid)
            if np.linalg.norm(resid) > 1e-10 * max(
                    1.0, np.linalg.norm(col)):
                kept_cols.append(j)
                basis.append(resid / np.linalg.norm(resid))
        rank = len(kept_cols)
        Dk = Xk[:, kept_cols]
        beta_k = wls(Dk, yk, np.ones(nk))
        beta = np.zeros(p)
        beta[kept_cols] = beta_k
        fitted = Xk @ beta
        r_k = yk - fitted
        dfe = nk - rank
        sse = float(r_k @ r_k)
        s2 = sse / dfe if dfe > 0 else np.nan
        has_const = any(np.all(Xk[:, j] == Xk[0, j])
                        and Xk[0, j] != 0 for j in kept_cols)
        sst = float(np.sum((yk - yk.mean()) ** 2)) if has_const \
            else float(yk @ yk)
        r2 = 1 - sse / sst if sst > 0 else np.nan
        df_model = rank - 1 if has_const else rank
        if df_model > 0 and s2 > 0:
            fstat = ((sst - sse) / df_model) / s2
            pval = float(st.f.sf(fstat, df_model, dfe))
        else:
            fstat, pval = np.nan, np.nan
        cov_k = s2 * np.linalg.pinv(Dk.T @ Dk)
        se = np.zeros(p)
        se[kept_cols] = np.sqrt(np.maximum(np.diag(cov_k), 0))
        tcrit = float(st.t.ppf(1 - alpha / 2, dfe)) \
            if dfe > 0 else np.nan
        bint = np.column_stack([beta - tcrit * se,
                                beta + tcrit * se])
        hat = np.sum((Dk @ np.linalg.pinv(Dk.T @ Dk)) * Dk,
                     axis=1)
        half = tcrit * np.sqrt(s2) * np.sqrt(
            np.maximum(1 - hat, 0))
        r = np.full(n, np.nan)
        r[keep] = r_k
        rint = np.full((n, 2), np.nan)
        rint[keep] = np.column_stack([r_k - half, r_k + half])
        stats_row = np.array([[r2, fstat, pval, s2]])
        return multi_out(it, [beta.reshape(-1, 1), bint,
                              r.reshape(-1, 1), rint, stats_row])

    # ------------------------------------------------ D2 fitlm
    def enrich_linear(fields, X, y, D, beta, w, intercept,
                      terms, label, pred_names, cov):
        from scipy import stats as st
        n = len(y)
        rank = int(np.linalg.matrix_rank(
            D * np.sqrt(w)[:, None])) if D.shape[1] else 0
        dfe = n - rank
        fitted = D @ beta if D.shape[1] else np.zeros(n)
        resid = y - fitted
        sse = float(np.sum(w * resid ** 2))
        if intercept:
            ybar = np.sum(w * y) / np.sum(w) if np.sum(w) else 0
            sst = float(np.sum(w * (y - ybar) ** 2))
        else:
            sst = float(np.sum(w * y ** 2))
        ssr = sst - sse
        mse = sse / dfe if dfe > 0 else np.nan
        r2 = ssr / sst if sst > 0 else np.nan
        adj = 1 - (1 - r2) * (n - 1) / dfe \
            if intercept and dfe > 0 else r2
        if D.shape[1]:
            Dw = D * np.sqrt(w)[:, None]
            hat = np.sum((Dw @ np.linalg.pinv(Dw.T @ Dw)) * Dw,
                         axis=1)
        else:
            hat = np.zeros(n)
        with np.errstate(divide="ignore", invalid="ignore"):
            pearson = resid / np.sqrt(mse)
            standardized = resid / (np.sqrt(mse) * np.sqrt(
                np.maximum(1 - hat, 0)))
        ll = -n / 2 * (np.log(2 * np.pi * sse / n) + 1) \
            if sse > 0 else np.inf
        k = rank + 1
        names = term_names(terms, intercept, pred_names)
        fields.update({
            "Rsquared": struct_of({
                "Ordinary": np.array([[float(r2)]]),
                "Adjusted": np.array([[float(adj)]])}),
            "RMSE": np.array([[float(np.sqrt(mse))]]),
            "DFE": np.array([[float(dfe)]]),
            "NumObservations": np.array([[float(n)]]),
            "MSE": np.array([[float(mse)]]),
            "SSE": np.array([[float(sse)]]),
            "SSR": np.array([[float(ssr)]]),
            "SST": np.array([[float(sst)]]),
            "Fitted": fitted.reshape(-1, 1),
            "Residuals": struct_of({
                "Raw": resid.reshape(-1, 1),
                "Pearson": pearson.reshape(-1, 1),
                "Standardized": standardized.reshape(-1, 1)}),
            "CoefficientCovariance": cov,
            "CoefficientNames": CellArray(
                [[v] for v in names]),
            "NumCoefficients": np.array(
                [[float(D.shape[1])]]),
            "NumEstimatedCoefficients": np.array(
                [[float(rank)]]),
            "LogLikelihood": np.array([[float(ll)]]),
            "ModelCriterion": struct_of({
                "AIC": np.array([[-2 * ll + 2 * k]]),
                "BIC": np.array([[-2 * ll + np.log(n) * k]]),
                "AICc": np.array([[-2 * ll + 2 * k
                                   + 2 * k * (k + 1)
                                   / max(n - k - 1, 1)]]),
                "CAIC": np.array(
                    [[-2 * ll + (np.log(n) + 1) * k]])}),
            "ModelSpec": label,
        })
        return fields

    def parse_robust_opts(name, v):
        """-> (wfun, tune) or None"""
        t = text_of(v)
        if t is not None:
            if t.strip().lower() in ("off", "false", "no"):
                return None
            if t.strip().lower() in ("on", "true", "yes"):
                return "bisquare", TUNE_DEFAULT["bisquare"]
            err(name, "RobustOpts یا 'on'/'off' است یا ساختار "
                      "با WgtFun و Tune")
        if isinstance(v, CellArray):
            cells = [c for row in v.data for c in row]
            wfun = text_of(cells[0]) if cells else None
            if wfun is None or wfun.strip().lower() \
                    not in TUNE_DEFAULT:
                err(name, "RobustOpts سلول {'bisquare', 4.685} "
                          "مانند است")
            wfun = wfun.strip().lower()
            tune = scalar(name, cells[1], "Tune") \
                if len(cells) > 1 else TUNE_DEFAULT[wfun]
            return wfun, tune
        if isinstance(v, StructArray) and v.size == 1:
            wfun_v = field_of(v, "WgtFun")
            wfun = text_of(wfun_v) if wfun_v is not None \
                else "bisquare"
            if wfun is None or wfun.strip().lower() \
                    not in TUNE_DEFAULT:
                err(name, "RobustOpts.WgtFun نام تابع وزن است، "
                          "مثل 'bisquare'")
            wfun = wfun.strip().lower()
            tune_v = field_of(v, "Tune")
            tune = scalar(name, tune_v, "Tune") \
                if tune_v is not None else TUNE_DEFAULT[wfun]
            return wfun, tune
        if bool_of(name, v, "RobustOpts"):
            return "bisquare", TUNE_DEFAULT["bisquare"]
        return None

    FITLM_OPTS = {"intercept": "Intercept", "weights": "Weights",
                  "robustopts": "RobustOpts",
                  "exclude": "Exclude",
                  "predictornames": "PredictorNames",
                  "responsename": "ResponseName",
                  "varnames": "VarNames"}

    def fitlm(it, a):
        a = list(a)
        if len(a) < 2:
            return ORIG["fitlm"](it, a)
        X, y = xy("fitlm", a[0], a[1], allow_nan=True)
        rest = a[2:]
        spec = None
        if rest and is_spec_arg(rest[0]):
            spec, rest = rest[0], rest[1:]
        opts = name_values("fitlm", rest, FITLM_OPTS)
        p = X.shape[1]
        pred_names = [f"x{i + 1}" for i in range(p)]
        if "PredictorNames" in opts:
            pred_names = cellstr("fitlm", opts["PredictorNames"],
                                 "PredictorNames")
            if len(pred_names) != p:
                err("fitlm", "PredictorNames هم‌شمار پیش‌بین‌هاست")
        if "VarNames" in opts:
            vn = cellstr("fitlm", opts["VarNames"], "VarNames")
            if len(vn) == p + 1:
                pred_names = vn[:p]
        terms, spec_intercept, label = expand_spec(
            "fitlm", spec, p, pred_names)
        intercept = True if spec_intercept is None \
            else spec_intercept
        if "Intercept" in opts:
            intercept = bool_of("fitlm", opts["Intercept"],
                                "Intercept")
        w = None
        if "Weights" in opts:
            w = vec("fitlm", opts["Weights"], "Weights")
            if np.any(w < 0):
                err("fitlm", "Weights نامنفی است")
        robust = parse_robust_opts("fitlm", opts["RobustOpts"]) \
            if "RobustOpts" in opts else None
        Xk, yk, extra, keep = drop_rows(
            "fitlm", X, y, opts, {"Weights": w})
        wk = extra["Weights"]
        if wk is None:
            wk = np.ones(len(yk))
        D = design(Xk, terms, intercept)
        if len(yk) <= D.shape[1]:
            err("fitlm", "مشاهده‌ها باید از شمار ضریب‌ها "
                         "بیشتر باشند")
        plain = spec is None and "Weights" not in opts \
            and robust is None and "Exclude" not in opts \
            and keep.all() and "PredictorNames" not in opts \
            and "VarNames" not in opts
        if plain:
            args = [a[0], a[1]]
            if "Intercept" in opts:
                args += ["Intercept", opts["Intercept"]]
            mdl = call_orig("fitlm", it, args, 1)[0]
            fields = fields_dict(mdl)
            beta = vec("fitlm", fields["Beta"], "Beta")
            rank = D.shape[1]
            dfe = len(yk) - rank
            sse = float(np.sum((yk - D @ beta) ** 2))
            cov = (sse / dfe) * np.linalg.pinv(D.T @ D)
            fields = enrich_linear(fields, Xk, yk, D, beta, wk,
                                   intercept, terms, label,
                                   pred_names, cov)
            return multi_out(it, [struct_of(fields)])
        from scipy import stats as st
        if robust is not None:
            wfun, tune = robust
            beta, w_final, s_rob = robust_irls(
                "fitlm", D, yk, wk, wfun, tune, it)
            cov = s_rob ** 2 * np.linalg.pinv(
                D.T @ (D * w_final[:, None]))
        else:
            beta = wls(D, yk, wk)
            rank = int(np.linalg.matrix_rank(
                D * np.sqrt(wk)[:, None]))
            dfe = len(yk) - rank
            sse = float(np.sum(wk * (yk - D @ beta) ** 2))
            cov = (sse / dfe) * np.linalg.pinv(
                D.T @ (D * wk[:, None]))
        rank = int(np.linalg.matrix_rank(
            D * np.sqrt(wk)[:, None]))
        dfe = len(yk) - rank
        se = np.sqrt(np.maximum(np.diag(cov), 0))
        with np.errstate(divide="ignore", invalid="ignore"):
            tstat = np.where(se > 0,
                             beta / np.where(se > 0, se, 1),
                             np.nan)
        pval = 2 * st.t.sf(np.abs(tstat), dfe) if dfe > 0 \
            else np.full(len(beta), np.nan)
        names = term_names(terms, intercept, pred_names)
        coef = TableArray(
            ["Estimate", "SE", "tStat", "pValue"],
            [beta.reshape(-1, 1), se.reshape(-1, 1),
             tstat.reshape(-1, 1), pval.reshape(-1, 1)],
            rownames=names)
        fields = {"Coefficients": coef,
                  "Beta": beta.reshape(-1, 1),
                  "Intercept": np.array([[intercept]])}
        fields = enrich_linear(fields, Xk, yk, D, beta, wk,
                               intercept, terms, label,
                               pred_names, cov)
        return multi_out(it, [struct_of(fields)])

    # ------------------------------------------------ D4 glmfit
    DISTRS = ("normal", "binomial", "poisson", "gamma",
              "inverse gaussian")
    ESTDISP_DEFAULT = {"normal", "gamma", "inverse gaussian"}
    DEFAULT_LINK = {"normal": "identity", "binomial": "logit",
                    "poisson": "log", "gamma": "reciprocal",
                    "inverse gaussian": "reciprocal"}

    def distr_of(name, v):
        t = text_of(v)
        if t is None:
            err(name, "توزیع رشته است، مثل 'binomial'")
        d = t.strip().lower().replace("_", " ")
        if d == "inversegaussian":
            d = "inverse gaussian"
        if d not in DISTRS:
            err(name, f"توزیع '{t}' شناخته نیست؛ یکی از "
                      + "، ".join(DISTRS))
        return d

    def glmfit_core(it, a):
        outs = call_orig("glmfit", it, a, 3)
        if len(outs) < 3 or not isinstance(outs[2], StructArray):
            return outs
        distr = distr_of("glmfit", a[2]) if len(a) > 2 \
            else "normal"
        est = distr in ESTDISP_DEFAULT
        for i in range(3, len(a) - 1):
            key = text_of(a[i])
            if key is not None and key.strip().lower() == "estdisp":
                est = bool_of("glmfit", a[i + 1], "estdisp")
        stats = outs[2]
        residp = field_of(stats, "residp")
        dfe_v = field_of(stats, "dfe")
        if residp is None or dfe_v is None:
            return outs
        rp = np.asarray(residp, dtype=float).ravel()
        dfe = float(np.asarray(dfe_v, dtype=float).ravel()[0])
        sfit = float(np.sum(rp ** 2) / dfe) if dfe > 0 else np.nan
        outs[2] = struct_rebuild(stats, {
            "estdisp": np.array([[1.0 if est else 0.0]]),
            "sfit": np.array([[sfit]]),
            "s": np.array([[np.sqrt(sfit) if est else 1.0]]),
        })
        return outs

    def glmfit(it, a):
        return multi_out(it, glmfit_core(it, list(a)))

    def invlink(link, eta):
        eta = np.asarray(eta, dtype=float)
        if link == "identity":
            return eta
        if link == "log":
            return np.exp(eta)
        if link == "logit":
            return 1 / (1 + np.exp(-eta))
        if link == "probit":
            from scipy import stats as st
            return st.norm.cdf(eta)
        if link == "cloglog":
            return 1 - np.exp(-np.exp(eta))
        if link == "loglog":
            return np.exp(-np.exp(-eta))
        if link == "reciprocal":
            return 1 / eta
        err("fitglm", f"پیوند '{link}' شناخته نیست؛ یکی از "
                      "identity، log، logit، probit، cloglog، "
                      "reciprocal")

    # ------------------------------------------------ D3 fitglm
    FITGLM_OPTS = dict(FITLM_OPTS)
    FITGLM_OPTS.update({"distribution": "Distribution",
                        "link": "Link", "offset": "Offset",
                        "estdisp": "estdisp",
                        "constant": "Constant"})
    del FITGLM_OPTS["robustopts"]

    def fitglm(it, a):
        a = list(a)
        if len(a) < 2:
            err("fitglm", "دو ورودی می‌خواهد: "
                          "mdl = fitglm(X, y)")
        X, y = xy("fitglm", a[0], a[1], allow_nan=True)
        y_mat = mat("fitglm", a[1], "y", allow_nan=True)
        rest = a[2:]
        spec, distr = None, None
        while rest:
            t = text_of(rest[0])
            if t is not None and t.strip().lower() in DISTRS \
                    and distr is None:
                distr, rest = distr_of("fitglm", rest[0]), rest[1:]
            elif is_spec_arg(rest[0]) and spec is None \
                    and not (t is not None and t.strip().lower()
                             in FITGLM_OPTS):
                spec, rest = rest[0], rest[1:]
            else:
                break
        opts = name_values("fitglm", rest, FITGLM_OPTS)
        if "Distribution" in opts:
            distr = distr_of("fitglm", opts["Distribution"])
        if distr is None:
            distr = "normal"
        link = DEFAULT_LINK[distr]
        if "Link" in opts:
            lt = text_of(opts["Link"])
            if lt is None:
                err("fitglm", "Link رشته است، مثل 'logit'")
            link = lt.strip().lower()
            invlink(link, np.array([0.5]))  # validate name
        p = X.shape[1]
        pred_names = [f"x{i + 1}" for i in range(p)]
        if "PredictorNames" in opts:
            pred_names = cellstr("fitglm",
                                 opts["PredictorNames"],
                                 "PredictorNames")
            if len(pred_names) != p:
                err("fitglm", "PredictorNames هم‌شمار پیش‌بین‌هاست")
        terms, spec_intercept, label = expand_spec(
            "fitglm", spec, p, pred_names)
        intercept = True if spec_intercept is None \
            else spec_intercept
        if "Intercept" in opts:
            intercept = bool_of("fitglm", opts["Intercept"],
                                "Intercept")
        if "Constant" in opts:
            intercept = bool_of("fitglm", opts["Constant"],
                                "Constant")
        w = vec("fitglm", opts["Weights"], "Weights") \
            if "Weights" in opts else None
        if w is not None and np.any(w < 0):
            err("fitglm", "Weights نامنفی است")
        offset = vec("fitglm", opts["Offset"], "Offset") \
            if "Offset" in opts else None
        # binomial trials form: y is n x 2 (successes, trials)
        trials = y_mat.shape[1] == 2 and distr == "binomial" \
            and y_mat.shape[0] == X.shape[0]
        if trials:
            keep = np.isfinite(y_mat).all(axis=1) \
                & np.all(np.isfinite(X), axis=1)
            if "Exclude" in opts:
                ex = vec("fitglm", opts["Exclude"], "Exclude",
                         allow_nan=True)
                if len(ex) == len(keep):
                    keep &= ex == 0
            Xk, yk_mat = X[keep], y_mat[keep]
            wk = w[keep] if w is not None else None
            offk = offset[keep] if offset is not None else None
            y_resp = yk_mat[:, 0] / np.maximum(yk_mat[:, 1], 1)
            y_arg = yk_mat
        else:
            Xk, yk, extra, keep = drop_rows(
                "fitglm", X, y, opts,
                {"Weights": w, "Offset": offset})
            wk, offk = extra["Weights"], extra["Offset"]
            y_resp, y_arg = yk, yk.reshape(-1, 1)
        D_terms = design(Xk, terms, False)
        gargs = [D_terms, y_arg, distr, "link", link,
                 "Constant", "on" if intercept else "off"]
        if wk is not None:
            gargs += ["Weights", wk.reshape(-1, 1)]
        if offk is not None:
            gargs += ["Offset", offk.reshape(-1, 1)]
        if "estdisp" in opts:
            gargs += ["estdisp", opts["estdisp"]]
        b, dev, gstats = glmfit_core(it, gargs)
        beta = np.asarray(b, dtype=float).ravel()
        D = design(Xk, terms, intercept)
        eta = D @ beta + (offk if offk is not None else 0)
        fitted = invlink(link, eta)
        names = term_names(terms, intercept, pred_names)
        coef = TableArray(
            ["Estimate", "SE", "tStat", "pValue"],
            [beta.reshape(-1, 1),
             np.asarray(field_of(gstats, "se"), dtype=float),
             np.asarray(field_of(gstats, "t"), dtype=float),
             np.asarray(field_of(gstats, "p"), dtype=float)],
            rownames=names)
        s_val = float(np.asarray(
            field_of(gstats, "s"), dtype=float).ravel()[0])
        fields = {
            "Coefficients": coef,
            "Beta": beta.reshape(-1, 1),
            "Intercept": np.array([[intercept]]),
            "Distribution": struct_of({"Name": distr}),
            "Link": link,
            "Deviance": np.asarray(dev, dtype=float),
            "Dispersion": np.array([[s_val ** 2]]),
            "DFE": np.asarray(field_of(gstats, "dfe"),
                              dtype=float),
            "NumObservations": np.array([[float(len(y_resp))]]),
            "Fitted": fitted.reshape(-1, 1),
            "Residuals": struct_of({
                "Raw": (y_resp - fitted).reshape(-1, 1),
                "Pearson": np.asarray(
                    field_of(gstats, "residp"), dtype=float)}),
            "CoefficientCovariance": np.asarray(
                field_of(gstats, "covb"), dtype=float),
            "CoefficientNames": CellArray(
                [[v] for v in names]),
            "NumCoefficients": np.array([[float(len(beta))]]),
            "NumEstimatedCoefficients": np.array(
                [[float(len(beta))]]),
            "ModelSpec": label,
        }
        return multi_out(it, [struct_of(fields)])

    # ------------------------------------------------ D5 robustfit
    def robustfit(it, a):
        a = list(a)
        if len(a) < 2:
            return ORIG["robustfit"](it, a)
        X, y = xy("robustfit", a[0], a[1])
        const = True
        if len(a) > 4:
            const = bool_of("robustfit", a[4], "const")
        D = np.column_stack([np.ones(len(y)), X]) if const else X
        n, p = D.shape
        wfun_arg = a[2] if len(a) > 2 else "bisquare"
        wfun_t = text_of(wfun_arg)
        if wfun_t is None and nonempty(wfun_arg):
            # function-handle wfun: own IRLS
            from scipy import stats as st
            tune = scalar("robustfit", a[3], "tune") \
                if len(a) > 3 and nonempty(a[3]) else 4.685
            beta, w, s = robust_irls(
                "robustfit", D, y, np.ones(n), wfun_arg, tune, it)
            resid = y - D @ beta
            dfe = n - p
            covb = s ** 2 * np.linalg.pinv(
                D.T @ (D * w[:, None]))
            se = np.sqrt(np.maximum(np.diag(covb), 0))
            with np.errstate(divide="ignore", invalid="ignore"):
                tstat = np.where(se > 0,
                                 beta / np.where(se > 0, se, 1),
                                 np.nan)
            stats = struct_of({
                "s": np.array([[s]]),
                "w": w.reshape(-1, 1),
                "dfe": np.array([[float(dfe)]]),
                "covb": covb,
                "se": se.reshape(-1, 1),
                "t": tstat.reshape(-1, 1),
                "p": (2 * st.t.sf(np.abs(tstat), dfe)
                      ).reshape(-1, 1),
                "resid": resid.reshape(-1, 1),
            })
            outs = [beta.reshape(-1, 1), stats]
        else:
            outs = call_orig("robustfit", it, a, 2)
            if len(outs) < 2 or not isinstance(outs[1],
                                               StructArray):
                return multi_out(it, outs)
            stats = outs[1]
        resid = np.asarray(field_of(stats, "resid"),
                           dtype=float).ravel()
        bols = wls(D, y, np.ones(n))
        dfe = n - p
        ols_s = float(np.sqrt(
            np.sum((y - D @ bols) ** 2) / dfe)) if dfe > 0 \
            else np.nan
        mad_s = mad_scale(resid)
        robust_s = float(np.asarray(
            field_of(stats, "s"), dtype=float).ravel()[0])
        hat = np.sum((D @ np.linalg.pinv(D.T @ D)) * D, axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            rstud = resid / (robust_s * np.sqrt(
                np.maximum(1 - hat, 0)))
        rstud = np.where(np.isfinite(rstud), rstud, 0.0)
        outs[1] = struct_rebuild(stats, {
            "ols_s": np.array([[ols_s]]),
            "robust_s": np.array([[robust_s]]),
            "mad_s": np.array([[mad_s]]),
            "rstud": rstud.reshape(-1, 1),
        })
        return multi_out(it, outs)

    # ------------------------------------------------ D6 lasso
    def lasso_solve(X, y, lam, alpha, standardize, intercept, w):
        """Coordinate descent for the documented objective
        (1/(2n)) sum w_i r_i^2 + lam*(alpha*|b|_1
        + (1-alpha)/2*|b|_2^2) on standardized predictors;
        weights are normalized to sum to n."""
        n, p = X.shape
        w = w * (n / np.sum(w)) if np.sum(w) > 0 else w
        if intercept:
            mx = np.sum(w[:, None] * X, axis=0) / np.sum(w)
            my = float(np.sum(w * y) / np.sum(w))
        else:
            mx, my = np.zeros(p), 0.0
        if standardize:
            sd = X.std(axis=0, ddof=1) if n > 1 else np.ones(p)
            sd = np.where(sd > 0, sd, 1.0)
        else:
            sd = np.ones(p)
        Xs = (X - mx) / sd
        yc = y - my
        b = np.zeros(p)
        col_sq = np.sum(w[:, None] * Xs ** 2, axis=0) / n
        for _ in range(10000):
            bold = b.copy()
            r = yc - Xs @ b
            for j in range(p):
                rho = np.sum(w * Xs[:, j]
                             * (r + Xs[:, j] * b[j])) / n
                denom = col_sq[j] + lam * (1 - alpha)
                new = np.sign(rho) * max(
                    abs(rho) - lam * alpha, 0.0) / denom \
                    if denom > 0 else 0.0
                r = r + Xs[:, j] * (b[j] - new)
                b[j] = new
            if np.max(np.abs(b - bold)) < 1e-13:
                break
        b_orig = b / sd
        icpt = my - mx @ b_orig if intercept else 0.0
        return b_orig, float(icpt)

    def lasso_fitinfo(X, y, B, icpts, lams, alpha, w):
        n = len(y)
        wn = w * (n / np.sum(w)) if np.sum(w) > 0 else w
        ybar = np.sum(wn * y) / np.sum(wn)
        sst = float(np.sum(wn * (y - ybar) ** 2) / n)
        mse, df = [], []
        for k in range(B.shape[1]):
            r = y - icpts[k] - X @ B[:, k]
            mse.append(float(np.sum(wn * r ** 2) / n))
            df.append(float(np.sum(np.abs(B[:, k]) > 1e-10)))
        mse = np.array(mse)
        return {
            "Intercept": np.asarray(icpts, dtype=float
                                    ).reshape(1, -1),
            "Lambda": np.asarray(lams, dtype=float).reshape(1, -1),
            "Alpha": np.array([[float(alpha)]]),
            "DF": np.array(df).reshape(1, -1),
            "MSE": mse.reshape(1, -1),
            "RSquared": (1 - mse / sst if sst > 0
                         else np.full_like(mse, np.nan)
                         ).reshape(1, -1),
        }

    LASSO_OPTS = {"lambda": "Lambda", "alpha": "Alpha",
                  "standardize": "Standardize",
                  "numlambda": "NumLambda",
                  "intercept": "Intercept", "cv": "CV",
                  "weights": "Weights", "reltol": "RelTol",
                  "maxiter": "MaxIter",
                  "predictornames": "PredictorNames"}

    def lasso(it, a):
        a = list(a)
        if len(a) < 2:
            return ORIG["lasso"](it, a)
        X, y = xy("lasso", a[0], a[1])
        opts = name_values("lasso", a[2:], LASSO_OPTS)
        alpha = scalar("lasso", opts["Alpha"], "Alpha") \
            if "Alpha" in opts else 1.0
        if not 0 < alpha <= 1:
            err("lasso", "Alpha باید میان 0 و 1 باشد (0 نه)")
        standardize = bool_of("lasso", opts["Standardize"],
                              "Standardize") \
            if "Standardize" in opts else True
        intercept = bool_of("lasso", opts["Intercept"],
                            "Intercept") \
            if "Intercept" in opts else True
        w = vec("lasso", opts["Weights"], "Weights") \
            if "Weights" in opts else np.ones(len(y))
        if len(w) != len(y) or np.any(w < 0) or np.sum(w) <= 0:
            err("lasso", "Weights بردار نامنفی هم‌طول y است")
        if "Lambda" in opts:
            lams = np.sort(vec("lasso", opts["Lambda"], "Lambda"))
            if len(lams) == 0 or np.any(lams < 0):
                err("lasso", "Lambda نامنفی است")
        else:
            lams = None
        own = (not intercept) or "Weights" in opts \
            or "CV" in opts
        if not own:
            args = [a[0], a[1]]
            for key in ("Alpha", "Standardize", "NumLambda"):
                if key in opts:
                    args += [key, opts[key]]
            if lams is not None:
                args += ["Lambda", lams.reshape(1, -1)]
            outs = call_orig("lasso", it, args, 2)
            if lams is None and len(outs) > 1:
                # default path comes back descending; reverse
                B = np.asarray(outs[0], dtype=float)
                info = outs[1]
                updates = {}
                for f in info.fields:
                    v = info.data[0][0][f]
                    if isinstance(v, np.ndarray) \
                            and v.shape == (1, B.shape[1]):
                        updates[f] = v[:, ::-1].copy()
                outs[0] = B[:, ::-1].copy()
                outs[1] = struct_rebuild(info, updates)
            return multi_out(it, outs)
        n, p = X.shape
        if lams is None:
            num = int(scalar("lasso", opts["NumLambda"],
                             "NumLambda")) \
                if "NumLambda" in opts else 100
            if num < 1:
                err("lasso", "NumLambda مثبت است")
            mx = X.mean(axis=0) if intercept else np.zeros(p)
            sd = X.std(axis=0, ddof=1) if standardize and n > 1 \
                else np.ones(p)
            sd = np.where(sd > 0, sd, 1.0)
            Xs = (X - mx) / sd
            yc = y - (y.mean() if intercept else 0.0)
            lam_max = float(np.max(np.abs(Xs.T @ yc))
                            / (n * alpha)) if p else 1.0
            lam_max = lam_max or 1.0
            lams = np.geomspace(lam_max * 1e-3, lam_max, num)
        B = np.empty((p, len(lams)))
        icpts = np.empty(len(lams))
        for k, lam in enumerate(lams):
            B[:, k], icpts[k] = lasso_solve(
                X, y, lam, alpha, standardize, intercept, w)
        info = lasso_fitinfo(X, y, B, icpts, lams, alpha, w)
        if "CV" in opts:
            kfold = scalar("lasso", opts["CV"], "CV")
            if kfold != int(kfold) or not 2 <= kfold <= n:
                err("lasso", "CV شمار صحیح تاشوها میان 2 و n است")
            kfold = int(kfold)
            fold = np.arange(n) % kfold
            fold_mse = np.empty((kfold, len(lams)))
            for f in range(kfold):
                tr, te = fold != f, fold == f
                for k, lam in enumerate(lams):
                    bf, icf = lasso_solve(
                        X[tr], y[tr], lam, alpha, standardize,
                        intercept, w[tr])
                    r = y[te] - icf - X[te] @ bf
                    fold_mse[f, k] = np.mean(r ** 2)
            cv_mse = np.average(
                fold_mse, axis=0,
                weights=[np.sum(fold == f)
                         for f in range(kfold)])
            cv_se = fold_mse.std(axis=0, ddof=1) / np.sqrt(kfold)
            idx_min = int(np.argmin(cv_mse))
            within = np.where(
                cv_mse <= cv_mse[idx_min] + cv_se[idx_min])[0]
            idx_1se = int(within[-1])
            info["MSE"] = cv_mse.reshape(1, -1)
            info["SE"] = cv_se.reshape(1, -1)
            info["IndexMinMSE"] = np.array([[idx_min + 1.0]])
            info["Index1SE"] = np.array([[idx_1se + 1.0]])
            info["LambdaMinMSE"] = np.array([[lams[idx_min]]])
            info["Lambda1SE"] = np.array([[lams[idx_1se]]])
        return multi_out(it, [B, struct_of(info)])

    # ------------------------------------------------ D7 statset
    STAT_DEFAULTS = [
        ("Display", "off"),
        ("TolBnd", 1e-6),
        ("TolFun", 1e-6),
        ("TolTypeFun", "rel"),
        ("TolTypeX", "rel"),
        ("TolX", 1e-6),
        ("MaxIter", 100.0),
        ("DerivStep", float(np.finfo(float).eps ** (1 / 3))),
        ("FunValCheck", "on"),
        ("Robust", "off"),
        ("RobustWgtFun", "bisquare"),
        ("Tune", 4.685),
        ("UseParallel", False),
        ("UseSubstreams", False),
        ("Streams", None),
    ]
    STAT_FUN_TOL = {"nlinfit": 1e-8, "fitnlm": 1e-8}
    STAT_FUNCTIONS = {
        "anova1", "anova2", "anovan", "aoctool", "bootci",
        "bootstrp", "canoncorr", "clusterdata", "cmdscale",
        "coxphfit", "crossval", "dendrogram", "factoran",
        "fitdist", "fitgmdist", "fitnlm", "glmfit",
        "gmdistribution", "kmeans", "lasso", "lassoglm",
        "manova1", "mvregress", "nlinfit", "nlmefit",
        "pca", "pcacov", "plsregress", "procrustes",
        "robustfit", "rstool", "stepwisefit", "stepwiseglm",
        "treefit",
    }
    STAT_CANON = {k.lower(): k for k, _ in STAT_DEFAULTS}

    def stat_value(name, field, v):
        if field in ("TolBnd", "TolFun", "TolX", "MaxIter",
                     "DerivStep", "Tune"):
            val = scalar(name, v, field)
            if val <= 0:
                err(name, f"{field} عدد مثبت است")
            return np.array([[val]])
        if field in ("Display", "TolTypeFun", "TolTypeX",
                     "FunValCheck", "Robust", "RobustWgtFun"):
            t = text_of(v)
            if t is None:
                err(name, f"{field} رشته است")
            return t.strip().lower()
        if field in ("UseParallel", "UseSubstreams"):
            return np.array([[bool_of(name, v, field)]])
        return v

    def stat_struct(name, fun, pairs, old=None):
        fields = {}
        for k, v in STAT_DEFAULTS:
            if k in ("TolFun", "TolX") and fun in STAT_FUN_TOL:
                v = STAT_FUN_TOL[fun]
            fields[k] = np.empty((0, 0)) if v is None \
                else np.array([[v]]) if isinstance(
                    v, (int, float)) and not isinstance(v, bool) \
                else np.array([[v]]) if isinstance(v, bool) \
                else v
        if old is not None:
            for f in old.fields:
                canon = STAT_CANON.get(f.lower())
                if canon is not None:
                    fields[canon] = old.data[0][0][f]
        for key, v in pairs:
            canon = STAT_CANON.get(key.strip().lower())
            if canon is None:
                err(name, f"گزینهٔ '{key}' شناخته نیست؛ گزینه‌ها: "
                          + "، ".join(k for k, _ in STAT_DEFAULTS))
            fields[canon] = stat_value(name, canon, v)
        return struct_of(fields)

    def parse_stat_pairs(name, rest):
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        pairs = []
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None:
                err(name, "نام گزینه رشته است")
            pairs.append((key, rest[i + 1]))
        return pairs

    def statset(it, a):
        a = list(a)
        fun, old, rest = None, None, a
        if a and isinstance(a[0], StructArray):
            old, rest = a[0], a[1:]
        elif a:
            t = text_of(a[0])
            if t is None:
                t = getattr(a[0], "name", None)
            if t is not None and (len(a) == 1
                                  or len(a) % 2 == 1):
                fun = t.strip().lower()
                if fun not in STAT_FUNCTIONS:
                    err("statset", f"تابع '{t}' برای statset "
                                   "شناخته نیست")
                rest = a[1:]
        pairs = parse_stat_pairs("statset", rest)
        return multi_out(it, [stat_struct(
            "statset", fun, pairs, old)])

    def statget(it, a):
        if len(a) < 2:
            err("statget", "دو ورودی می‌خواهد: "
                           "v = statget(options, 'TolFun', "
                           "default)")
        name = text_of(a[1])
        if name is None:
            err("statget", "نام گزینه رشته است")
        canon = STAT_CANON.get(name.strip().lower())
        if canon is None:
            err("statget", f"گزینهٔ '{name}' شناخته نیست")
        default = a[2] if len(a) > 2 else np.empty((0, 0))
        opts = a[0]
        if isinstance(opts, StructArray) and opts.size == 1:
            v = field_of(opts, canon)
            if v is not None and nonempty(v):
                return multi_out(it, [v])
            return multi_out(it, [default])
        if is_empty(opts):
            return multi_out(it, [default])
        err("statget", "options ساختار statset است")

    # ------------------------------------------------ D7 nlinfit
    def nlinfit(it, a):
        a = list(a)
        if len(a) == 4:
            return ORIG["nlinfit"](it, a)
        if len(a) < 4:
            return ORIG["nlinfit"](it, a)
        X = mat("nlinfit", a[0], "X", allow_nan=True)
        y = vec("nlinfit", a[1], "y", allow_nan=True)
        if X.shape[0] != len(y) and X.shape[1] == len(y) \
                and min(X.shape) == 1:
            X = X.T
        if X.shape[0] != len(y):
            err("nlinfit", "شمار سطرهای X باید با طول y یکی باشد")
        fun, beta0 = a[2], vec("nlinfit", a[3], "beta0")
        options, rest = a[4], a[5:]
        opts = {}
        if isinstance(options, StructArray) and options.size == 1:
            for f in options.fields:
                canon = STAT_CANON.get(f.lower())
                if canon is None:
                    err("nlinfit", f"گزینهٔ '{f}' در options "
                                   "شناخته نیست")
                v = options.data[0][0][f]
                if nonempty(v):
                    opts[canon] = v
        elif not is_empty(options):
            err("nlinfit", "options ساختار statset است")
        weights = None
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StructArray):
            weights, rest = vec("nlinfit", rest[0], "Weights"), \
                rest[1:]
        nv = name_values("nlinfit", rest,
                         {"weights": "Weights",
                          "errormodel": "ErrorModel"})
        if "Weights" in nv:
            weights = vec("nlinfit", nv["Weights"], "Weights")
        if "ErrorModel" in nv:
            em = text_of(nv["ErrorModel"])
            if em is None or em.strip().lower() != "constant":
                err("nlinfit", "ErrorModel فقط 'constant' "
                               "پشتیبانی می‌شود")
        n, p = len(y), len(beta0)
        if weights is None:
            weights = np.ones(n)
        if len(weights) != n or np.any(weights < 0):
            err("nlinfit", "Weights بردار نامنفی هم‌طول y است")
        keep = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        X, y, weights = X[keep], y[keep], weights[keep]
        n = len(y)
        if n <= p:
            err("nlinfit", "مشاهده‌ها باید از شمار پارامترها "
                           "بیشتر باشند")
        tol_fun = scalar("nlinfit", opts["TolFun"], "TolFun") \
            if "TolFun" in opts else 1e-8
        tol_x = scalar("nlinfit", opts["TolX"], "TolX") \
            if "TolX" in opts else 1e-8
        max_iter = int(scalar("nlinfit", opts["MaxIter"],
                              "MaxIter")) \
            if "MaxIter" in opts else 100
        robust = bool_of("nlinfit", opts["Robust"], "Robust") \
            if "Robust" in opts else False
        wfun = text_of(opts["RobustWgtFun"]).strip().lower() \
            if "RobustWgtFun" in opts else "bisquare"
        if wfun not in TUNE_DEFAULT:
            err("nlinfit", f"RobustWgtFun '{wfun}' شناخته نیست")
        tune = scalar("nlinfit", opts["Tune"], "Tune") \
            if "Tune" in opts else TUNE_DEFAULT[wfun]
        deriv = scalar("nlinfit", opts["DerivStep"],
                       "DerivStep") \
            if "DerivStep" in opts else None

        def model(beta):
            out = call_handle(it, fun,
                              [beta.reshape(-1, 1), X], "nlinfit")
            v = vec("nlinfit", out, "modelfun")
            if len(v) == 1 and n > 1:
                v = np.full(n, v[0])
            if len(v) != n:
                err("nlinfit", "modelfun باید بردار هم‌طول y "
                               "برگرداند")
            return v

        from scipy import optimize as so
        w_total = weights.copy()
        beta = beta0.copy()
        for _ in range(50 if robust else 1):
            sw = np.sqrt(w_total)
            sol = so.least_squares(
                lambda b: (model(b) - y) * sw, beta,
                xtol=tol_x, ftol=tol_fun, gtol=tol_fun,
                max_nfev=max_iter * (p + 1))
            beta_new = sol.x
            if not robust:
                beta = beta_new
                break
            r = y - model(beta_new)
            s = mad_scale(r)
            if s <= 0:
                beta = beta_new
                break
            s_adj = s / np.sqrt(max(1 - p / n, 1e-12))
            w_new = weights * robust_weights(
                wfun, r / (tune * s_adj))
            done = np.max(np.abs(beta_new - beta)) \
                < 1e-12 * (1 + np.max(np.abs(beta)))
            beta, w_total = beta_new, w_new
            if done:
                break
        fitted = model(beta)
        resid = y - fitted
        J = np.empty((n, p))
        for j in range(p):
            h = deriv if deriv else 1e-6 * max(1.0, abs(beta[j]))
            bp, bm = beta.copy(), beta.copy()
            bp[j] += h
            bm[j] -= h
            J[:, j] = (model(bp) - model(bm)) / (2 * h)
        dfe = n - p
        mse = float(np.sum(weights * resid ** 2) / dfe)
        covb = mse * np.linalg.pinv(
            J.T @ (J * w_total[:, None]))
        return multi_out(it, [beta.reshape(-1, 1),
                              resid.reshape(-1, 1), J, covb,
                              np.array([[mse]])])

    # ------------------------------------------------ D8 predict
    def coef_estimate(name, mdl_fields):
        coef = mdl_fields.get("Coefficients")
        if isinstance(coef, TableArray):
            for nm, col in zip(coef.names, coef.cols):
                if nm.lower() == "estimate":
                    return np.asarray(col, dtype=float).ravel()
        if isinstance(coef, StructArray):
            est = field_of(coef, "Estimate")
            if est is not None:
                return np.asarray(est, dtype=float).ravel()
        if "Beta" in mdl_fields:
            return np.asarray(mdl_fields["Beta"],
                              dtype=float).ravel()
        err(name, "mdl ضریب‌های مدل ندارد")

    def predict(it, a):
        a = list(a)
        if len(a) < 2 or not isinstance(a[0], StructArray) \
                or a[0].size != 1:
            return ORIG["predict"](it, a)
        fields = fields_dict(a[0])
        opts = name_values(
            "predict", a[2:],
            {"alpha": "Alpha", "prediction": "Prediction",
             "offset": "Offset", "simultaneous": "Simultaneous"})
        alpha = scalar("predict", opts["Alpha"], "Alpha") \
            if "Alpha" in opts else 0.05
        if not 0 < alpha < 1:
            err("predict", "Alpha باید میان 0 و 1 باشد")
        prediction = "curve"
        if "Prediction" in opts:
            pt = text_of(opts["Prediction"])
            if pt is None or pt.strip().lower() not in (
                    "curve", "observation"):
                err("predict", "Prediction یا 'curve' است یا "
                               "'observation'")
            prediction = pt.strip().lower()
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        want_ci = requested >= 2
        from scipy import stats as st

        if "ModelFun" in fields:
            beta = coef_estimate("predict", fields)
            Xnew = a[1]
            out = call_handle(it, fields["ModelFun"],
                              [beta.reshape(-1, 1), Xnew],
                              "predict")
            yhat = vec("predict", out, "پیش‌بینی")
            if not want_ci:
                return multi_out(it, [yhat.reshape(-1, 1)])
            cov = np.asarray(fields["CoefficientCovariance"],
                             dtype=float)
            J = np.empty((len(yhat), len(beta)))
            for j in range(len(beta)):
                h = 1e-6 * max(1.0, abs(beta[j]))
                bp, bm = beta.copy(), beta.copy()
                bp[j] += h
                bm[j] -= h
                J[:, j] = (vec("predict", call_handle(
                    it, fields["ModelFun"],
                    [bp.reshape(-1, 1), Xnew], "predict"))
                    - vec("predict", call_handle(
                        it, fields["ModelFun"],
                        [bm.reshape(-1, 1), Xnew], "predict"))
                    ) / (2 * h)
            var = np.sum((J @ cov) * J, axis=1)
            if prediction == "observation":
                var = var + float(np.asarray(
                    fields["MSE"], dtype=float).ravel()[0])
            dfe = float(np.asarray(fields["DFE"],
                                   dtype=float).ravel()[0])
            half = float(st.t.ppf(1 - alpha / 2, dfe)) \
                * np.sqrt(np.maximum(var, 0))
            return multi_out(it, [
                yhat.reshape(-1, 1),
                np.column_stack([yhat - half, yhat + half])])

        if "Distribution" in fields or "Beta" in fields:
            beta = coef_estimate("predict", fields)
            intercept_v = fields.get("Intercept")
            intercept = bool(np.asarray(intercept_v).ravel()[0]) \
                if intercept_v is not None else True
            label = fields.get("ModelSpec")
            label = label if isinstance(label, str) else "linear"
            if "Distribution" not in fields \
                    and label == "linear" and not opts \
                    and not want_ci:
                return ORIG["predict"](it, a)  # already exact
            # predictor count from the design width
            p_terms = len(beta) - (1 if intercept else 0)
            Xnew = mat("predict", a[1], "Xnew")
            # recover p: try the stored spec against widths
            p = None
            for cand in range(0, 64):
                pred_names = [f"x{i + 1}" for i in range(cand)]
                try:
                    terms_c, _, _ = expand_spec(
                        "predict", label, cand, pred_names)
                except EvalError:
                    continue
                if len(terms_c) == p_terms:
                    p = cand
                    terms = terms_c
                    break
            if p is None:
                err("predict", "ابعاد Xnew با مدل سازگار نیست")
            if Xnew.shape[1] != p:
                if Xnew.size == p and p > 1:
                    Xnew = Xnew.reshape(1, p)
                else:
                    err("predict", "Xnew باید به شمار پیش‌بین‌های "
                                   "مدل ستون داشته باشد")
            D = design(Xnew, terms, intercept)
            eta = D @ beta
            if "Offset" in opts:
                off = vec("predict", opts["Offset"], "Offset")
                if len(off) == 1:
                    off = np.full(len(eta), off[0])
                if len(off) != len(eta):
                    err("predict", "Offset هم‌طول سطرهای Xnew است")
                eta = eta + off
            if "Distribution" in fields:
                link = fields.get("Link", "identity")
                yhat = invlink(link, eta)
                if not want_ci:
                    return multi_out(it, [yhat.reshape(-1, 1)])
                if prediction == "observation":
                    err("predict", "بازهٔ مشاهده برای مدل "
                                   "تعمیم‌یافته نیست؛ 'curve' "
                                   "بخواه")
                cov = np.asarray(
                    fields["CoefficientCovariance"], dtype=float)
                se = np.sqrt(np.maximum(
                    np.sum((D @ cov) * D, axis=1), 0))
                z = float(st.norm.ppf(1 - alpha / 2))
                lo = invlink(link, eta - z * se)
                hi = invlink(link, eta + z * se)
                ci = np.column_stack([np.minimum(lo, hi),
                                      np.maximum(lo, hi)])
                return multi_out(it, [yhat.reshape(-1, 1), ci])
            yhat = eta
            if not want_ci:
                return multi_out(it, [yhat.reshape(-1, 1)])
            cov = np.asarray(fields["CoefficientCovariance"],
                             dtype=float)
            var = np.sum((D @ cov) * D, axis=1)
            if prediction == "observation":
                var = var + float(np.asarray(
                    fields["MSE"], dtype=float).ravel()[0])
            dfe = float(np.asarray(fields["DFE"],
                                   dtype=float).ravel()[0])
            half = float(st.t.ppf(1 - alpha / 2, dfe)) \
                * np.sqrt(np.maximum(var, 0))
            return multi_out(it, [
                yhat.reshape(-1, 1),
                np.column_stack([yhat - half, yhat + half])])
        return ORIG["predict"](it, a)

    def feval(it, a):
        a = list(a)
        if a and isinstance(a[0], StructArray) and a[0].size == 1:
            fields = fields_dict(a[0])
            if "ModelFun" in fields or "Distribution" in fields \
                    or "Beta" in fields:
                return predict(it, a)
        return ORIG["feval"](it, a)

    # ------------------------------------------------ registration
    def entry(name, fn, note=None, arity=None):
        help_text = HELP.get(name, name)
        if note:
            help_text = help_text + "\n" + note
        return (fn, help_text,
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "آمار و احتمال"))

    return {
        "regress": entry(
            "regress", regress,
            "سطرهای NaN دادهٔ گمشده شمرده و حذف می‌شوند "
            "(ماندهٔ آن سطرها NaN است) و X رتبه‌ناقص جواب پایه "
            "با ضریب صفر برای ستون وابسته می‌دهد."),
        "fitlm": entry(
            "fitlm", fitlm,
            "mdl.MSE و SSE و SSR و SST و Fitted و "
            "Residuals.Raw و CoefficientCovariance و "
            "NumCoefficients و LogLikelihood و "
            "ModelCriterion.AIC/BIC دارد؛ گزینه‌های Weights و "
            "RobustOpts و Exclude و modelspec "
            "('linear'/'interactions'/'purequadratic'/"
            "'quadratic' یا فرمول 'y ~ x1 + x2') هم می‌شود."),
        "fitglm": entry(
            "fitglm", fitglm,
            "mdl = fitglm(X, y) پیش‌فرض normal است؛ "
            "fitglm(X, y, 'linear', 'Distribution', "
            "'binomial') و جفت‌های 'Link' و 'Intercept' و "
            "'Weights' و 'Offset' و 'Exclude' هم می‌شود؛ "
            "mdl.Distribution.Name و mdl.Fitted و "
            "mdl.CoefficientCovariance هست."),
        "glmfit": entry(
            "glmfit", glmfit,
            "stats.sfit پراکندگی برآوردی، stats.s جذر آن یا "
            "مقدار نظری 1 و stats.estdisp پرچم 0/1 است."),
        "robustfit": entry(
            "robustfit", robustfit,
            "stats.ols_s و stats.robust_s و stats.mad_s و "
            "stats.rstud هم هست و wfun دستگیرهٔ تابع هم می‌شود."),
        "lasso": entry(
            "lasso", lasso,
            "FitInfo.Lambda صعودی است و ستون‌های B همان ترتیب "
            "را دارند؛ گزینه‌های 'Intercept',false و 'Weights' "
            "و 'CV',k با FitInfo.IndexMinMSE و Index1SE هم "
            "می‌شود."),
        "nlinfit": entry(
            "nlinfit", nlinfit,
            "[beta, R, J, CovB, MSE] = nlinfit(X, y, modelfun, "
            "beta0, options) با options ساختار statset و "
            "'Weights' هم می‌شود.",
            arity=(-1, 5)),
        "predict": entry(
            "predict", predict,
            "predict(mdl, Xnew) برای مدل fitlm و fitglm و "
            "fitnlm و [ypred, yci] = predict(mdl, Xnew, "
            "'Alpha', 0.05) با بازهٔ اطمینان هم می‌شود.",
            arity=(-1, 2)),
        "feval": entry(
            "feval", feval,
            "feval(mdl, Xnew) مدل fitlm/fitglm/fitnlm را هم "
            "ارزیابی می‌کند."),
        "statset": (
            statset,
            "options = statset('nlinfit')  یا  statset(options, "
            "'TolFun', 1e-6)  یا  statset('TolFun', 1e-6)\n"
            "ساختار گزینه‌های آماری با پیش‌فرض‌های مستند: "
            "برای nlinfit ‏TolFun و TolX برابر 1e-8 و MaxIter "
            "برابر 100 و Display برابر 'off' و Robust برابر "
            "'off' و RobustWgtFun برابر 'bisquare' و Tune "
            "برابر 4.685 است.\n"
            "مثال: o = statset('nlinfit', 'TolFun', 1e-12)",
            (-1, 1), CATEGORY.get("nlinfit", "آمار و احتمال")),
        "statget": (
            statget,
            "v = statget(options, 'TolFun')  یا  "
            "statget(options, 'TolFun', default)\n"
            "خواندن گزینه از ساختار statset؛ نام ناشناخته "
            "خطا می‌دهد.\n"
            "مثال: v = statget(statset('nlinfit'), 'TolFun')",
            (-1, 1), CATEGORY.get("nlinfit", "آمار و احتمال")),
    }
