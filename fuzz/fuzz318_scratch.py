#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 318 Lane-2 fuzz: regression / linear-model family.

Seeds 318318/2718/42 against independent references built from
numpy.linalg and scipy.stats and closed forms (no statsmodels):
OLS normal equations for regress/fitlm, a from-scratch IRLS for
glmfit/fitglm, stepwise p-enter/p-remove replication, ANOVA /
MANOVA / canonical-correlation sums of squares and Bartlett
tests, analytic ridge, coordinate descent for the documented
lasso/elastic-net objective, SIMPLS (de Jong) for plsregress,
closed-form MLE / EM for mvregress, scipy least_squares for
nlinfit/fitnlm/lsqcurvefit, and the documented MathWorks
contract for output lists, model properties, name-value forms
and missing documented names (fitnlm, mvregress, plsregress,
coefCI, coefTest, mvregresslike; elasticnet is not a MathWorks
function -- elastic net is lasso with 'Alpha' in (0,1)).
Element counting as in fuzz314: shape error / error instead of
value counts all reference elements, a string or property
result counts 1, invalid input counts 1 and must raise
mr.EvalError (raw leak = mismatch).  Tolerances: exact algebra
1e-8 relative, iterative fits 1e-6, p-values 1e-6.
"""
import numpy as np
from scipy import optimize as so
from scipy import stats as st

import mr

SEEDS = [318318, 2718, 42]
stats = {}
examples = {}


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        v = float(a)
        return "NaN" if np.isnan(v) else repr(v)
    if a.ndim == 1:
        return "[" + " ".join(fmt(v) for v in a) + "]"
    return "[" + ";".join(" ".join(fmt(v) for v in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env["x"]


def _ok(g, r, tol):
    if np.isnan(r):
        return np.isnan(g)
    if np.isinf(r):
        return g == r
    return np.isfinite(g) and abs(g - r) <= tol * max(1.0, abs(r))


def check(sec, src, ref, tol=1e-8):
    ref = np.asarray(ref, dtype=complex)
    s = stats.setdefault(sec, [0, 0])
    s[1] += max(ref.size, 1)
    try:
        got = np.asarray(run(src), dtype=complex)
    except Exception as e:
        s[0] += max(ref.size, 1)
        examples.setdefault(
            sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if got.shape != ref.shape:
        if got.size == ref.size == 1:
            got = got.reshape(ref.shape)
        else:
            s[0] += max(ref.size, 1)
            examples.setdefault(
                sec, f"{src} shape {got.shape} ref {ref.shape}")
            return
    bad = sum(0 if ((np.isnan(r.real) and np.isnan(g.real))
                    or (_ok(g.real, r.real, tol)
                        and _ok(g.imag, r.imag, tol))) else 1
              for g, r in zip(got.ravel(), ref.ravel()))
    s[0] += bad
    if bad:
        examples.setdefault(sec, f"{src} got={got} ref={ref}")


def check_err(sec, src):
    s = stats.setdefault(sec, [0, 0])
    s[1] += 1
    try:
        run(src)
        s[0] += 1
        examples.setdefault(sec, f"{src} -> no error")
    except mr.EvalError:
        pass
    except Exception as e:
        s[0] += 1
        examples.setdefault(
            sec, f"{src} -> raw leak {type(e).__name__}: {e}")


def check_pred(sec, src, pred, what):
    s = stats.setdefault(sec, [0, 0])
    s[1] += 1
    try:
        got = np.asarray(run(src), dtype=float)
    except Exception as e:
        s[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if not pred(got):
        s[0] += 1
        examples.setdefault(sec, f"{src} pred {what} got={got}")


def check_str(sec, src, ref):
    s = stats.setdefault(sec, [0, 0])
    s[1] += 1
    try:
        got = run(src)
    except Exception as e:
        s[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if got != ref:
        s[0] += 1
        examples.setdefault(sec, f"{src} got={got!r} ref={ref!r}")


# ---------------------------------------------------------- references
def ols(y, X, alpha=0.05):
    y = np.asarray(y, float).ravel()
    X = np.asarray(X, float)
    n, p = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    r = y - X @ b
    dfe = n - p
    s2 = r @ r / dfe
    cov = s2 * XtXi
    se = np.sqrt(np.diag(cov))
    tcrit = st.t.ppf(1 - alpha / 2, dfe)
    bint = np.column_stack([b - tcrit * se, b + tcrit * se])
    h = np.diag(X @ XtXi @ X.T)
    rint = np.column_stack(
        [r - tcrit * np.sqrt(s2 * (1 - h)),
         r + tcrit * np.sqrt(s2 * (1 - h))])
    sst = np.sum((y - y.mean()) ** 2)
    sse = r @ r
    r2 = 1 - sse / sst
    if p > 1:
        fstat = ((sst - sse) / (p - 1)) / (sse / dfe)
        pval = st.f.sf(fstat, p - 1, dfe)
    else:
        fstat, pval = 0.0, 1.0
    return dict(b=b, bint=bint, r=r, rint=rint, s2=s2, cov=cov,
                se=se, dfe=dfe, sst=sst, sse=sse, ssr=sst - sse,
                r2=r2, adj=1 - (1 - r2) * (n - 1) / dfe,
                f=fstat, p=pval, fitted=X @ b, h=h)


def glm_ref(X, y, distr, link=None, const=True, trials=None,
            offset=None, weights=None):
    X = np.asarray(X, float)
    y = np.asarray(y, float).ravel()
    n = len(y)
    D = np.column_stack([np.ones(n), X]) if const else X
    if trials is None:
        trials = np.ones(n)
    if offset is None:
        offset = np.zeros(n)
    if weights is None:
        weights = np.ones(n)
    canon = {"normal": "identity", "binomial": "logit",
             "poisson": "log", "gamma": "reciprocal",
             "inverse gaussian": "reciprocal"}
    link = link or canon[distr]

    def invlink(eta):
        if link == "identity":
            return eta
        if link == "log":
            return np.exp(eta)
        if link == "logit":
            return 1 / (1 + np.exp(-eta))
        if link == "probit":
            return st.norm.cdf(eta)
        if link == "cloglog":
            return 1 - np.exp(-np.exp(eta))
        return 1 / eta

    def dmu(eta, mu):
        if link == "identity":
            return np.ones_like(mu)
        if link == "log":
            return mu
        if link == "logit":
            return mu * (1 - mu)
        if link == "probit":
            return st.norm.pdf(eta)
        if link == "cloglog":
            return np.exp(eta) * (1 - mu)
        return -mu ** 2

    def var(mu):
        return {"normal": np.ones_like(mu),
                "binomial": mu * (1 - mu), "poisson": mu,
                "gamma": mu ** 2,
                "inverse gaussian": mu ** 3}[distr]

    mu = np.clip(y.copy(), 0.05, None)
    if distr == "binomial":
        mu = np.clip(y, 0.05, 0.95)
    eta0 = {"identity": lambda: mu, "log": lambda: np.log(mu),
            "logit": lambda: np.log(mu / (1 - mu)),
            "probit": lambda: st.norm.ppf(mu),
            "cloglog": lambda: np.log(-np.log(1 - mu)),
            "reciprocal": lambda: 1 / mu}[link]() - offset
    b = np.linalg.lstsq(D, eta0, rcond=None)[0]
    for _ in range(200):
        eta = D @ b + offset
        mu = invlink(eta)
        g = dmu(eta, mu)
        w = weights * trials * g ** 2 / var(mu)
        z = eta - offset + (y - mu) / g
        sw = np.sqrt(w)
        b_new = np.linalg.lstsq(D * sw[:, None], z * sw,
                                rcond=None)[0]
        if np.max(np.abs(b_new - b)) < 1e-13:
            b = b_new
            break
        b = b_new
    eta = D @ b + offset
    mu = invlink(eta)
    g = dmu(eta, mu)
    w = weights * trials * g ** 2 / var(mu)
    cov_unit = np.linalg.inv(D.T @ (D * w[:, None]))
    dfe = n - D.shape[1]
    eps = 1e-12
    if distr == "normal":
        dev_comp = weights * (y - mu) ** 2
    elif distr == "binomial":
        s_ = y * trials
        muc = np.clip(mu, eps, 1 - eps)
        dev_comp = 2 * weights * (
            np.where(s_ > 0, s_ * np.log(np.maximum(s_, eps)
                                         / (trials * muc)), 0)
            + np.where(trials - s_ > 0,
                       (trials - s_) * np.log(
                           np.maximum(trials - s_, eps)
                           / (trials * (1 - muc))), 0))
    elif distr == "poisson":
        dev_comp = 2 * weights * (
            np.where(y > 0, y * np.log(np.maximum(y, eps) / mu), 0)
            - (y - mu))
    elif distr == "gamma":
        dev_comp = 2 * weights * (-np.log(y / mu) + (y - mu) / mu)
    else:
        dev_comp = weights * (y - mu) ** 2 / (mu ** 2 * y)
    dev = float(np.sum(dev_comp))
    pearson = (y - mu) / np.sqrt(var(mu) / (weights * trials))
    sfit = float(np.sum(pearson ** 2) / dfe)
    estdisp = distr in ("normal", "gamma", "inverse gaussian")
    disp = sfit if estdisp else 1.0
    cov = cov_unit * disp
    se = np.sqrt(np.diag(cov))
    tstat = b / se
    pval = 2 * st.norm.sf(np.abs(tstat))
    return dict(b=b, dev=dev, mu=mu, cov=cov, se=se, t=tstat,
                p=pval, dfe=dfe, resid=y - mu, residp=pearson,
                sfit=sfit, s=np.sqrt(disp), disp=disp,
                estdisp=1.0 if estdisp else 0.0, link=link)


def stepwise_ref(X, y, penter=0.05, premove=0.10, inmodel=None):
    X = np.asarray(X, float)
    y = np.asarray(y, float).ravel()
    n, p = X.shape
    inmodel = list(inmodel) if inmodel is not None \
        else [False] * p

    def fit(cols):
        D = np.column_stack([np.ones(n)] + [X[:, j] for j in cols])
        return ols(y, D)

    for _ in range(100):
        changed = False
        cols = [j for j in range(p) if inmodel[j]]
        if cols:
            o = fit(cols)
            pvals = 2 * st.t.sf(np.abs(o["b"][1:] / o["se"][1:]),
                                o["dfe"])
            worst = int(np.argmax(pvals))
            if pvals[worst] > premove:
                inmodel[cols[worst]] = False
                changed = True
                continue
        best_j, best_p = None, np.inf
        for j in range(p):
            if inmodel[j]:
                continue
            o = fit(sorted(cols + [j]))
            k = sorted(cols + [j]).index(j)
            pv = 2 * st.t.sf(abs(o["b"][1 + k] / o["se"][1 + k]),
                             o["dfe"])
            if pv < best_p:
                best_j, best_p = j, pv
        if best_j is not None and best_p < penter:
            inmodel[best_j] = True
            changed = True
        if not changed:
            break
    cols = [j for j in range(p) if inmodel[j]]
    b = np.zeros(p)
    se = np.zeros(p)
    pv = np.ones(p)
    intercept = float(y.mean())
    for j in range(p):
        trial = sorted(set(cols + [j]))
        o = fit(trial)
        k = trial.index(j)
        b[j] = o["b"][1 + k]
        se[j] = o["se"][1 + k]
        pv[j] = 2 * st.t.sf(abs(b[j] / se[j]), o["dfe"])
        if j in cols:
            intercept = float(o["b"][0])
    if cols:
        intercept = float(fit(cols)["b"][0])
    return b, se, pv, np.array(inmodel, float), intercept


def simpls_ref(X, Y, ncomp, intercept=True):
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    if Y.ndim == 1:
        Y = Y[:, None]
    n, p = X.shape
    m = Y.shape[1]
    mx = X.mean(0) if intercept else np.zeros(p)
    my = Y.mean(0) if intercept else np.zeros(m)
    X0, Y0 = X - mx, Y - my
    S = X0.T @ Y0
    R = np.zeros((p, ncomp)); P = np.zeros((p, ncomp))
    Q = np.zeros((m, ncomp)); T = np.zeros((n, ncomp))
    U = np.zeros((n, ncomp)); V = np.zeros((p, ncomp))
    for a in range(ncomp):
        if m == 1:
            r = S[:, 0].copy()
        else:
            r = np.linalg.svd(S, full_matrices=False)[0][:, 0] \
                * np.linalg.svd(S, full_matrices=False)[1][0]
            # r = S q with q dominant right singular vector
            _, _, Vt = np.linalg.svd(S, full_matrices=False)
            r = S @ Vt[0]
        t = X0 @ r
        nt = np.linalg.norm(t)
        t = t / nt
        r = r / nt
        q = Y0.T @ t
        u = Y0 @ q
        pp = X0.T @ t
        v = pp - V[:, :a] @ (V[:, :a].T @ pp) if a else pp.copy()
        v = v / np.linalg.norm(v)
        S = S - np.outer(v, v @ S)
        R[:, a], P[:, a], Q[:, a] = r, pp, q
        T[:, a], U[:, a], V[:, a] = t, u, v
    beta_slopes = R @ Q.T
    if intercept:
        beta = np.vstack([my - mx @ beta_slopes, beta_slopes])
    else:
        beta = beta_slopes
    pctvar = np.vstack([
        np.sum(P ** 2, 0) / np.sum(X0 ** 2),
        np.sum(Q ** 2, 0) / np.sum(Y0 ** 2)])
    mse = np.zeros((2, ncomp + 1))
    for j in range(ncomp + 1):
        mse[0, j] = np.mean((X0 - T[:, :j] @ P[:, :j].T) ** 2)
        mse[1, j] = np.mean((Y0 - T[:, :j] @ Q[:, :j].T) ** 2)
    return dict(XL=P, YL=Q, XS=T, YS=U, BETA=beta, PCTVAR=pctvar,
                MSE=mse, W=R,
                Xres=X0 - T @ P.T, Yres=Y0 - T @ Q.T)


# ---------------------------------------------------------- per seed
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    n = 24
    X = rng.normal(size=(n, 3))
    beta_true = np.array([1.5, 2.0, -1.0, 0.5])
    D = np.column_stack([np.ones(n), X])
    y = D @ beta_true + 0.4 * rng.normal(size=n)
    o = ols(y, D)
    src_y, src_X, src_D = fmt(y[:, None]), fmt(X), fmt(D)

    # regress: full output list + alpha
    check("regress",
          f"[b,bint,r,rint,s]=regress({src_y},{src_D});"
          " x=[b' s];",
          [[*o["b"], o["r2"], o["f"], o["p"], o["s2"]]], tol=1e-9)
    check("regress",
          f"[b,bint,r,rint,s]=regress({src_y},{src_D}); x=bint;",
          o["bint"], tol=1e-9)
    check("regress",
          f"[b,bint,r,rint,s]=regress({src_y},{src_D});"
          " x=[r rint];",
          np.column_stack([o["r"], o["rint"]]), tol=1e-9)
    o01 = ols(y, D, alpha=0.01)
    check("regress-alpha",
          f"[b,bint]=regress({src_y},{src_D},0.01); x=bint;",
          o01["bint"], tol=1e-9)
    # regress documented NaN-row removal + rank deficiency
    y_nan = y.copy(); y_nan[3] = np.nan
    keep = np.ones(n, bool); keep[3] = False
    check("regress-nan",
          f"b=regress({fmt(y_nan[:, None])},{src_D}); x=b';",
          [ols(y[keep], D[keep])["b"]], tol=1e-9)
    Ddup = np.column_stack([D, X[:, 0]])
    check_pred("regress-rankdef",
               f"b=regress({src_y},{fmt(Ddup)}); x=b';",
               lambda g: g.shape == (1, 5)
               and abs(g[0, 0] - o["b"][0]) < 1e-6,
               "rank-deficient b with a zero for dependent col")

    # fitlm: coefficients table, summary, predict
    check("fitlm",
          f"m=fitlm({src_X},{src_y});"
          " x=[m.Coefficients.Estimate' m.Coefficients.SE'"
          " m.Coefficients.tStat' m.Coefficients.pValue'];",
          [[*o["b"], *o["se"], *(o["b"] / o["se"]),
            *(2 * st.t.sf(np.abs(o["b"] / o["se"]), o["dfe"]))]],
          tol=1e-9)
    check("fitlm",
          f"m=fitlm({src_X},{src_y});"
          " x=[m.Rsquared.Ordinary m.Rsquared.Adjusted m.RMSE"
          " m.DFE m.NumObservations];",
          [[o["r2"], o["adj"], np.sqrt(o["sse"] / o["dfe"]),
            o["dfe"], n]], tol=1e-9)
    Xnew = rng.normal(size=(3, 3))
    check("fitlm-predict",
          f"m=fitlm({src_X},{src_y});"
          f" x=predict(m,{fmt(Xnew)});",
          (np.column_stack([np.ones(3), Xnew]) @ o["b"])[:, None],
          tol=1e-9)
    # fitlm documented properties beyond the Taraz struct
    check("fitlm-props",
          f"m=fitlm({src_X},{src_y});"
          " x=[m.MSE m.SSE m.SSR m.SST m.NumCoefficients"
          " m.NumEstimatedCoefficients];",
          [[o["sse"] / o["dfe"], o["sse"], o["ssr"], o["sst"],
            4, 4]], tol=1e-9)
    check("fitlm-props",
          f"m=fitlm({src_X},{src_y}); x=m.Fitted;",
          o["fitted"][:, None], tol=1e-9)
    check("fitlm-props",
          f"m=fitlm({src_X},{src_y}); x=m.Residuals.Raw;",
          o["r"][:, None], tol=1e-9)
    check("fitlm-props",
          f"m=fitlm({src_X},{src_y}); x=m.CoefficientCovariance;",
          o["cov"], tol=1e-9)
    ll = -n / 2 * (np.log(2 * np.pi * o["sse"] / n) + 1)
    check("fitlm-props",
          f"m=fitlm({src_X},{src_y});"
          " x=[m.LogLikelihood m.ModelCriterion.AIC"
          " m.ModelCriterion.BIC];",
          [[ll, -2 * ll + 2 * 5, -2 * ll + np.log(n) * 5]],
          tol=1e-8)
    # fitlm documented options: Weights, RobustOpts, modelspec
    wts = rng.uniform(0.5, 2.0, n)
    sw = np.sqrt(wts)
    bw = np.linalg.lstsq(D * sw[:, None], y * sw, rcond=None)[0]
    check("fitlm-options",
          f"m=fitlm({src_X},{src_y},'Weights',{fmt(wts[:, None])});"
          " x=m.Coefficients.Estimate';", [bw], tol=1e-8)
    check_pred("fitlm-options",
               f"m=fitlm({src_X},{src_y},'RobustOpts','on');"
               " x=m.Coefficients.Estimate';",
               lambda g: g.shape == (1, 4)
               and np.all(np.isfinite(g)), "robust fitlm")
    check("fitlm-options",
          f"m=fitlm({src_X},{src_y},'y ~ x1 + x2 + x3');"
          " x=m.Coefficients.Estimate';", [o["b"]], tol=1e-8)
    check("fitlm-noint",
          f"m=fitlm({src_X},{src_y},'Intercept',false);"
          " x=m.Coefficients.Estimate';",
          [np.linalg.lstsq(X, y, rcond=None)[0]], tol=1e-9)

    # coefCI / coefTest (documented model methods, missing)
    tcrit = st.t.ppf(0.975, o["dfe"])
    check("coefCI",
          f"m=fitlm({src_X},{src_y}); x=coefCI(m);",
          np.column_stack([o["b"] - tcrit * o["se"],
                           o["b"] + tcrit * o["se"]]), tol=1e-8)
    check("coefCI",
          f"m=fitlm({src_X},{src_y}); x=coefCI(m,0.01);",
          np.column_stack(
              [o["b"] - st.t.ppf(0.995, o["dfe"]) * o["se"],
               o["b"] + st.t.ppf(0.995, o["dfe"]) * o["se"]]),
          tol=1e-8)
    # coefTest default: all non-intercept coefficients zero
    H = np.column_stack([np.zeros(3), np.eye(3)])
    Hb = H @ o["b"]
    F = float(Hb @ np.linalg.inv(H @ o["cov"] @ H.T) @ Hb / 3)
    check("coefTest",
          f"m=fitlm({src_X},{src_y}); [p,F]=coefTest(m); x=[p F];",
          [[st.f.sf(F, 3, o["dfe"]), F]], tol=1e-8)

    # glmfit: normal / binomial / poisson / gamma
    g = glm_ref(X, y, "normal")
    check("glmfit-normal",
          f"[b,d,s]=glmfit({src_X},{src_y},'normal');"
          " x=[b' d s.se' s.t' s.p' s.dfe s.estdisp];",
          [[*g["b"], g["dev"], *g["se"], *g["t"], *g["p"],
            g["dfe"], g["estdisp"]]], tol=1e-8)
    check("glmfit-stats-fields",
          f"[b,d,s]=glmfit({src_X},{src_y},'normal');"
          " x=[s.sfit s.s];", [[g["sfit"], g["s"]]], tol=1e-8)
    xb = rng.normal(size=(n, 2))
    pb = 1 / (1 + np.exp(-(0.3 + xb @ [1.2, -0.8])))
    yb = (rng.uniform(size=n) < pb).astype(float)
    g = glm_ref(xb, yb, "binomial")
    check("glmfit-binomial",
          f"[b,d,s]=glmfit({fmt(xb)},{fmt(yb[:, None])},'binomial');"
          " x=[b' d s.se' s.p' s.estdisp];",
          [[*g["b"], g["dev"], *g["se"], *g["p"], 0]], tol=1e-7)
    check("glmfit-binomial",
          f"[b,d,s]=glmfit({fmt(xb)},{fmt(yb[:, None])},'binomial');"
          " x=[s.resid s.residp];",
          np.column_stack([g["resid"], g["residp"]]), tol=1e-7)
    g = glm_ref(xb, yb, "binomial", link="probit")
    check("glmfit-probit",
          f"b=glmfit({fmt(xb)},{fmt(yb[:, None])},'binomial',"
          "'link','probit'); x=b';", [g["b"]], tol=1e-7)
    trials = rng.integers(5, 20, n).astype(float)
    succ = rng.binomial(trials.astype(int), pb).astype(float)
    g = glm_ref(xb, succ / trials, "binomial", trials=trials)
    check("glmfit-trials",
          f"b=glmfit({fmt(xb)},{fmt(np.column_stack([succ, trials]))},"
          "'binomial'); x=b';", [g["b"]], tol=1e-7)
    yp = rng.poisson(np.exp(0.5 + 0.4 * X[:, 0])).astype(float)
    g = glm_ref(X[:, :1], yp, "poisson")
    check("glmfit-poisson",
          f"[b,d,s]=glmfit({fmt(X[:, :1])},{fmt(yp[:, None])},"
          "'poisson'); x=[b' d s.se'];",
          [[*g["b"], g["dev"], *g["se"]]], tol=1e-7)
    yg = rng.gamma(4.0, np.exp(0.3 + 0.2 * X[:, 0]) / 4.0)
    g = glm_ref(X[:, :1], yg, "gamma")
    check("glmfit-gamma",
          f"[b,d,s]=glmfit({fmt(X[:, :1])},{fmt(yg[:, None])},"
          "'gamma'); x=[b' d];", [[*g["b"], g["dev"]]], tol=1e-7)
    check("glmfit-stats-fields",
          f"[b,d,s]=glmfit({fmt(X[:, :1])},{fmt(yg[:, None])},"
          "'gamma'); x=[s.sfit s.s];",
          [[g["sfit"], g["s"]]], tol=1e-7)
    g = glm_ref(xb, yb, "binomial", const=False)
    check("glmfit-noconst",
          f"b=glmfit({fmt(xb)},{fmt(yb[:, None])},'binomial',"
          "'Constant','off'); x=b';", [g["b"]], tol=1e-7)
    off = 0.1 * rng.normal(size=n)
    g = glm_ref(X[:, :1], yp, "poisson", offset=off)
    check("glmfit-offset",
          f"b=glmfit({fmt(X[:, :1])},{fmt(yp[:, None])},'poisson',"
          f"'Offset',{fmt(off[:, None])}); x=b';",
          [g["b"]], tol=1e-7)

    # fitglm: Taraz positional form + documented forms/props
    g = glm_ref(xb, yb, "binomial")
    check("fitglm",
          f"m=fitglm({fmt(xb)},{fmt(yb[:, None])},'binomial');"
          " x=[m.Coefficients.Estimate' m.Deviance m.Dispersion"
          " m.DFE m.NumObservations];",
          [[*g["b"], g["dev"], 1, g["dfe"], n]], tol=1e-7)
    check("fitglm-documented",
          f"m=fitglm({src_X},{src_y});"
          " x=m.Coefficients.Estimate';", [o["b"]], tol=1e-8)
    check("fitglm-documented",
          f"m=fitglm({fmt(xb)},{fmt(yb[:, None])},"
          "'Distribution','binomial');"
          " x=m.Coefficients.Estimate';", [g["b"]], tol=1e-7)
    gp = glm_ref(X[:, :1], yp, "poisson")
    check("fitglm-documented",
          f"m=fitglm({fmt(X[:, :1])},{fmt(yp[:, None])},'linear',"
          "'Distribution','poisson');"
          " x=m.Coefficients.Estimate';", [gp["b"]], tol=1e-7)
    check_str("fitglm-documented",
              f"m=fitglm({fmt(xb)},{fmt(yb[:, None])},'binomial');"
              " x=m.Distribution.Name;", "binomial")
    check("fitglm-documented",
          f"m=fitglm({fmt(xb)},{fmt(yb[:, None])},'binomial');"
          " x=m.Fitted;", g["mu"][:, None], tol=1e-7)
    check("fitglm-documented",
          f"m=fitglm({fmt(xb)},{fmt(yb[:, None])},'binomial');"
          " x=m.CoefficientCovariance;", g["cov"], tol=1e-7)

    # robustfit: analytic line + gross outlier, weight functions
    xr = np.arange(1, 13, dtype=float)
    yr = 1 + 2 * xr
    yr[-1] = 100.0
    check("robustfit",
          f"[b,s]=robustfit({fmt(xr[:, None])},{fmt(yr[:, None])});"
          " x=[b' s.w(end) s.dfe];", [[1, 2, 0, 10]], tol=1e-6)
    check("robustfit",
          f"b=robustfit({fmt(xr[:, None])},{fmt(yr[:, None])},"
          "'huber'); x=b';", [[1, 2]], tol=1e-4)
    bols = ols(yr, np.column_stack([np.ones(12), xr]))["b"]
    check("robustfit-ols",
          f"b=robustfit({fmt(xr[:, None])},{fmt(yr[:, None])},"
          "'ols'); x=b';", [bols], tol=1e-9)
    check("robustfit-noconst",
          f"b=robustfit({fmt(xr[:, None])},"
          f"{fmt((2 * xr)[:, None])},'bisquare',4.685,'off'); x=b';",
          [[2]], tol=1e-8)
    check("robustfit-stats-fields",
          f"[b,s]=robustfit({fmt(xr[:, None])},{fmt(yr[:, None])});"
          " x=s.ols_s;",
          [[np.sqrt(np.sum((yr - np.column_stack(
              [np.ones(12), xr]) @ bols) ** 2) / 10)]], tol=1e-8)
    for fld in ("robust_s", "mad_s", "rstud"):
        check_pred("robustfit-stats-fields",
                   f"[b,s]=robustfit({fmt(xr[:, None])},"
                   f"{fmt(yr[:, None])}); x=s.{fld};",
                   lambda g: np.all(np.isfinite(g)),
                   f"stats.{fld} finite")

    # stepwisefit
    Xs = rng.normal(size=(30, 4))
    ys = 1 + 2 * Xs[:, 0] - 1.5 * Xs[:, 2] \
        + 0.3 * rng.normal(size=30)
    b, se, pv, inm, icpt = stepwise_ref(Xs, ys)
    check("stepwisefit",
          f"[b,se,p,in,s]=stepwisefit({fmt(Xs)},{fmt(ys[:, None])},"
          "'Display','off'); x=[b' in s.intercept];",
          [[*b, *inm, icpt]], tol=1e-7)
    check("stepwisefit",
          f"[b,se,p,in,s]=stepwisefit({fmt(Xs)},{fmt(ys[:, None])},"
          "'Display','off'); x=[se' p'];",
          [[*se, *pv]], tol=1e-7)
    b, se, pv, inm, icpt = stepwise_ref(Xs, ys, penter=0.001)
    check("stepwisefit-penter",
          f"[b,se,p,in,s]=stepwisefit({fmt(Xs)},{fmt(ys[:, None])},"
          "'Display','off','PEnter',0.001); x=in;",
          [inm], tol=1e-9)

    # anova1: matrix groups + group vector + NaN padding
    groups = [rng.normal(loc, 1.0, 9) for loc in (0.0, 0.8, 1.6)]
    Ya = np.column_stack(groups)
    gm = Ya.mean(0)
    ssb = 9 * np.sum((gm - Ya.mean()) ** 2)
    ssw = np.sum((Ya - gm) ** 2)
    F = (ssb / 2) / (ssw / 24)
    check("anova1",
          f"[p,t,s]=anova1({fmt(Ya)},[],'off');"
          " x=[p s.means s.n s.df s.s t{2,2} t{2,5}];",
          [[st.f.sf(F, 2, 24), *gm, 9, 9, 9, 24,
            np.sqrt(ssw / 24), ssb, F]], tol=1e-9)
    yv = Ya.ravel(order="F")
    gv = np.repeat([1, 2, 3], 9)
    check("anova1-group",
          f"p=anova1({fmt(yv[:, None])},{fmt(gv[:, None])},'off');"
          " x=p;", [[st.f.sf(F, 2, 24)]], tol=1e-9)
    Ynan = Ya.copy()
    Ynan[0, 0] = np.nan
    check_pred("anova1-nan",
               f"p=anova1({fmt(Ynan)},[],'off'); x=p;",
               lambda g: np.isfinite(g).all()
               and 0 <= g[0, 0] <= 1, "anova1 NaN p in [0,1]")

    # anova2: reps and no-reps layouts
    cell = np.array([[1.0, 2.0], [3.0, 5.0]])  # row x col means
    reps = 4
    Y2 = np.zeros((8, 2))
    for i in range(2):
        for j in range(2):
            Y2[i * reps:(i + 1) * reps, j] = \
                cell[i, j] + 0.3 * rng.normal(size=reps)
    grand = Y2.mean()
    rowm = np.array([Y2[:reps].mean(), Y2[reps:].mean()])
    colm = Y2.mean(0)
    cm = np.array([[Y2[:reps, 0].mean(), Y2[:reps, 1].mean()],
                   [Y2[reps:, 0].mean(), Y2[reps:, 1].mean()]])
    ss_col = 8 * np.sum((colm - grand) ** 2)
    ss_row = 8 * np.sum((rowm - grand) ** 2)
    ss_int = reps * np.sum((cm - rowm[:, None] - colm[None, :]
                            + grand) ** 2)
    ss_err = np.sum((Y2 - np.vstack(
        [np.tile(cm[0], (reps, 1)),
         np.tile(cm[1], (reps, 1))])) ** 2)
    mse = ss_err / 12
    check("anova2",
          f"[p,t,s]=anova2({fmt(Y2)},{reps},'off'); x=p;",
          [[st.f.sf(ss_col / mse, 1, 12),
            st.f.sf(ss_row / mse, 1, 12),
            st.f.sf(ss_int / mse, 1, 12)]], tol=1e-9)
    check("anova2",
          f"[p,t,s]=anova2({fmt(Y2)},{reps},'off');"
          " x=[s.colmeans s.rowmeans s.df s.s];",
          [[*colm, *rowm, 12, np.sqrt(mse)]], tol=1e-9)
    Y2b = cell + 0.2 * rng.normal(size=(2, 2))
    gm2 = Y2b.mean()
    ss_c = 2 * np.sum((Y2b.mean(0) - gm2) ** 2)
    ss_r = 2 * np.sum((Y2b.mean(1) - gm2) ** 2)
    ss_e = np.sum((Y2b - gm2) ** 2) - ss_c - ss_r
    check("anova2-noreps",
          f"p=anova2({fmt(Y2b)},1,'off'); x=p;",
          [[st.f.sf(ss_c / ss_e, 1, 1),
            st.f.sf(ss_r / ss_e, 1, 1)]], tol=1e-9)

    # manova1: 3 groups, 2 responses
    Xm = np.vstack([rng.normal(loc, 0.7, (10, 2))
                    for loc in ([0, 0], [1.5, 0.5], [0.5, 2])])
    gm_ = np.repeat([1, 2, 3], 10)
    grand = Xm.mean(0)
    W = np.zeros((2, 2)); Bm = np.zeros((2, 2))
    for k in range(3):
        Xk = Xm[gm_ == k + 1]
        W += (Xk - Xk.mean(0)).T @ (Xk - Xk.mean(0))
        dvec = (Xk.mean(0) - grand)[:, None]
        Bm += len(Xk) * dvec @ dvec.T
    eig = np.sort(np.real(np.linalg.eigvals(
        np.linalg.solve(W, Bm))))[::-1]
    pvals = []
    for k in range(2):
        lam = np.prod(1 / (1 + eig[k:]))
        chi2 = -(30 - 1 - (2 + 3) / 2) * np.log(lam)
        pvals.append(st.chi2.sf(chi2, (2 - k) * (2 - k)))
    check("manova1",
          f"[d,p,s]=manova1({fmt(Xm)},{fmt(gm_[:, None])});"
          " x=[d p'];", [[2, *pvals]], tol=1e-7)
    check("manova1",
          f"[d,p,s]=manova1({fmt(Xm)},{fmt(gm_[:, None])});"
          " x=s.eigenval;", eig[:, None], tol=1e-7)

    # canoncorr: r + Bartlett stats + derived identities
    Xc = rng.normal(size=(30, 2))
    Yc = Xc @ [[0.8, 0.2], [0.1, 0.7]] + 0.6 * rng.normal(
        size=(30, 2))
    X0 = Xc - Xc.mean(0); Y0 = Yc - Yc.mean(0)
    Sxx = X0.T @ X0 / 29; Syy = Y0.T @ Y0 / 29
    Sxy = X0.T @ Y0 / 29
    M = np.linalg.solve(
        np.linalg.cholesky(Sxx),
        Sxy @ np.linalg.inv(np.linalg.cholesky(Syy)).T)
    rcan = np.linalg.svd(M, compute_uv=False)
    wilks = [np.prod(1 - rcan[k:] ** 2) for k in range(2)]
    chisq = [-(30 - 1 - (2 + 2 + 1) / 2) * np.log(w)
             for w in wilks]
    check("canoncorr",
          f"[a,b,r,u,v,s]=canoncorr({fmt(Xc)},{fmt(Yc)});"
          " x=[r s.wilks' s.chisq' s.df' s.p'];",
          [[*rcan, *wilks, *chisq, 4, 1,
            st.chi2.sf(chisq[0], 4), st.chi2.sf(chisq[1], 1)]],
          tol=1e-7)
    check("canoncorr-identities",
          f"[a,b,r,u,v,s]=canoncorr({fmt(Xc)},{fmt(Yc)});"
          " x=[diag(u'*v/29)' diag(cov(u))' diag(cov(v))'];",
          [[*rcan, 1, 1, 1, 1]], tol=1e-7)

    # nlinfit / lsqcurvefit fresh angle: J, CovB, MSE
    xn = np.linspace(0, 2, 12)
    yn = 2 * np.exp(0.5 * xn) + 0.05 * rng.normal(size=12)
    sol = so.least_squares(
        lambda b: b[0] * np.exp(b[1] * xn) - yn, [1, 0.3])
    bh = sol.x
    J = np.column_stack([np.exp(bh[1] * xn),
                         bh[0] * xn * np.exp(bh[1] * xn)])
    resid = yn - bh[0] * np.exp(bh[1] * xn)
    mse_n = resid @ resid / 10
    covb = mse_n * np.linalg.inv(J.T @ J)
    check("nlinfit",
          f"[b,r,j,c,m]=nlinfit({fmt(xn[:, None])},"
          f"{fmt(yn[:, None])},@(b,x) b(1)*exp(b(2)*x),[1;0.3]);"
          " x=[b' m c(1,1) c(2,2) c(1,2)];",
          [[*bh, mse_n, covb[0, 0], covb[1, 1], covb[0, 1]]],
          tol=1e-6)
    check("nlinfit",
          f"[b,r,j,c,m]=nlinfit({fmt(xn[:, None])},"
          f"{fmt(yn[:, None])},@(b,x) b(1)*exp(b(2)*x),[1;0.3]);"
          " x=[r j];", np.column_stack([resid, J]), tol=1e-6)
    check("lsqcurvefit-angle",
          f"[b,rn,r,ef]=lsqcurvefit(@(b,x) b(1)*exp(b(2)*x),"
          f"[1;0.3],{fmt(xn[None, :])},{fmt(yn[None, :])});"
          " x=[b' rn];",
          [[*bh, resid @ resid]], tol=1e-6)
    check_pred("lsqcurvefit-angle",
               f"[b,rn,r,ef]=lsqcurvefit(@(b,x) b(1)*exp(b(2)*x),"
               f"[1;0.3],{fmt(xn[None, :])},{fmt(yn[None, :])});"
               " x=ef;",
               lambda g: g[0, 0] > 0, "exitflag positive")
    check_pred("nlinfit-options",
               "o=statset('nlinfit'); x=o.TolFun;",
               lambda g: np.isfinite(g).all() and g[0, 0] > 0,
               "statset TolFun")
    check("nlinfit-options",
          f"b=nlinfit({fmt(xn[:, None])},{fmt(yn[:, None])},"
          "@(b,x) b(1)*exp(b(2)*x),[1;0.3],"
          "struct('TolFun',1e-12,'MaxIter',100)); x=b';",
          [bh], tol=1e-6)

    # fitnlm (missing documented name)
    check("fitnlm",
          f"m=fitnlm({fmt(xn[:, None])},{fmt(yn[:, None])},"
          "@(b,x) b(1)*exp(b(2)*x(:,1)),[1;0.3]);"
          " x=[m.Coefficients.Estimate' m.Coefficients.SE'"
          " m.RMSE m.DFE m.NumObservations];",
          [[*bh, *np.sqrt(np.diag(covb)), np.sqrt(mse_n), 10, 12]],
          tol=1e-6)
    sst_n = np.sum((yn - yn.mean()) ** 2)
    r2_n = 1 - resid @ resid / sst_n
    check("fitnlm",
          f"m=fitnlm({fmt(xn[:, None])},{fmt(yn[:, None])},"
          "@(b,x) b(1)*exp(b(2)*x(:,1)),[1;0.3]);"
          " x=[m.Rsquared.Ordinary m.Rsquared.Adjusted];",
          [[r2_n, 1 - (1 - r2_n) * 11 / 10]], tol=1e-6)
    check("fitnlm",
          f"m=fitnlm({fmt(xn[:, None])},{fmt(yn[:, None])},"
          "@(b,x) b(1)*exp(b(2)*x(:,1)),[1;0.3]);"
          " x=[m.Fitted m.Residuals.Raw];",
          np.column_stack([yn - resid, resid]), tol=1e-6)
    check("fitnlm-coefCI",
          f"m=fitnlm({fmt(xn[:, None])},{fmt(yn[:, None])},"
          "@(b,x) b(1)*exp(b(2)*x(:,1)),[1;0.3]); x=coefCI(m);",
          np.column_stack(
              [bh - st.t.ppf(0.975, 10) * np.sqrt(np.diag(covb)),
               bh + st.t.ppf(0.975, 10) * np.sqrt(np.diag(covb))]),
          tol=1e-6)
    check("fitnlm-predict",
          f"m=fitnlm({fmt(xn[:, None])},{fmt(yn[:, None])},"
          "@(b,x) b(1)*exp(b(2)*x(:,1)),[1;0.3]);"
          " x=predict(m,[0;1;2]);",
          (bh[0] * np.exp(bh[1] * np.array([0, 1, 2.])))[:, None],
          tol=1e-6)

    # mvregress (missing): matrix design, cell design, missing Y
    Ym = D @ np.array([[1.0, 0.5], [2.0, -1.0], [0.0, 1.5],
                       [-0.5, 0.0]]) \
        + 0.4 * rng.normal(size=(n, 2))
    Bmle = np.linalg.lstsq(D, Ym, rcond=None)[0]
    Em = Ym - D @ Bmle
    Sig = Em.T @ Em / n
    logL = -n / 2 * (2 * np.log(2 * np.pi)
                     + np.log(np.linalg.det(Sig)) + 2)
    CovB = np.kron(Sig, np.linalg.inv(D.T @ D))
    check("mvregress",
          f"[b,s,e,c,l]=mvregress({src_D},{fmt(Ym)}); x=[b; s];",
          np.vstack([Bmle, Sig]), tol=1e-8)
    check("mvregress",
          f"[b,s,e,c,l]=mvregress({src_D},{fmt(Ym)});"
          " x=[l diag(c)'];",
          [[logL, *np.diag(CovB)]], tol=1e-8)
    check("mvregress",
          f"[b,s,e,c,l]=mvregress({src_D},{fmt(Ym)}); x=e;",
          Em, tol=1e-8)
    # cell design: common slope, separate intercepts (K=3, d=2)
    xv = rng.normal(size=n)
    Ycell = np.column_stack(
        [1 + 2 * xv, -1 + 2 * xv]) + 0.3 * rng.normal(size=(n, 2))
    cells = ";".join(
        f"[1 0 {xv[i]:.17g};0 1 {xv[i]:.17g}]" for i in range(n))
    Xbig = np.zeros((2 * n, 3))
    Xbig[0::2] = np.column_stack([np.ones(n), np.zeros(n), xv])
    Xbig[1::2] = np.column_stack([np.zeros(n), np.ones(n), xv])
    ybig = Ycell.ravel()
    # GLS with Sigma from OLS residuals, iterated to MLE
    bcell = np.linalg.lstsq(Xbig, ybig, rcond=None)[0]
    for _ in range(100):
        Ecell = (ybig - Xbig @ bcell).reshape(n, 2)
        Sigc = Ecell.T @ Ecell / n
        Si = np.linalg.inv(Sigc)
        A = np.zeros((3, 3)); rhs = np.zeros(3)
        for i in range(n):
            Xi = np.array([[1, 0, xv[i]], [0, 1, xv[i]]], float)
            A += Xi.T @ Si @ Xi
            rhs += Xi.T @ Si @ Ycell[i]
        bnew = np.linalg.solve(A, rhs)
        if np.max(np.abs(bnew - bcell)) < 1e-13:
            bcell = bnew
            break
        bcell = bnew
    Ecell = (ybig - Xbig @ bcell).reshape(n, 2)
    Sigc = Ecell.T @ Ecell / n
    check("mvregress-cell",
          f"Xc={{{cells}}};"
          f" [b,s]=mvregress(Xc',{fmt(Ycell)}); x=[b' s(1,:)];",
          [[*bcell, *Sigc[0]]], tol=1e-7)
    # missing responses: ecm (default) vs mvn (omit rows)
    Ymiss = Ym.copy()
    Ymiss[2, 1] = np.nan
    Ymiss[5, 0] = np.nan
    keepm = np.ones(n, bool); keepm[[2, 5]] = False
    Bmvn = np.linalg.lstsq(D[keepm], Ym[keepm], rcond=None)[0]
    check("mvregress-missing",
          f"b=mvregress({src_D},{fmt(Ymiss)},'algorithm','mvn');"
          " x=b;", Bmvn, tol=1e-8)
    # EM reference for ecm
    B_em = Bmvn.copy()
    E0 = Ym[keepm] - D[keepm] @ B_em
    S_em = E0.T @ E0 / keepm.sum()
    for _ in range(500):
        Yfill = Ymiss.copy()
        Csum = np.zeros((2, 2))
        for i in range(n):
            obs = ~np.isnan(Ymiss[i])
            if obs.all():
                continue
            mis = ~obs
            mu_i = D[i] @ B_em
            Yfill[i, mis] = mu_i[mis] + S_em[np.ix_(mis, obs)] \
                @ np.linalg.solve(S_em[np.ix_(obs, obs)],
                                  Ymiss[i, obs] - mu_i[obs])
            C = np.zeros((2, 2))
            C[np.ix_(mis, mis)] = S_em[np.ix_(mis, mis)] \
                - S_em[np.ix_(mis, obs)] @ np.linalg.solve(
                    S_em[np.ix_(obs, obs)],
                    S_em[np.ix_(obs, mis)])
            Csum += C
        B_new = np.linalg.lstsq(D, Yfill, rcond=None)[0]
        E_em = Yfill - D @ B_new
        S_new = (E_em.T @ E_em + Csum) / n
        if np.max(np.abs(B_new - B_em)) < 1e-12:
            B_em, S_em = B_new, S_new
            break
        B_em, S_em = B_new, S_new
    check("mvregress-missing",
          f"[b,s]=mvregress({src_D},{fmt(Ymiss)}); x=[b; s];",
          np.vstack([B_em, S_em]), tol=1e-6)
    check("mvregresslike",
          f"[nl,c]=mvregresslike({src_D},{fmt(Ym)},"
          f"{fmt(Bmle.ravel(order='F')[:, None])},{fmt(Sig)},'mvn');"
          " x=[nl diag(c)'];",
          [[-logL, *np.diag(CovB)]], tol=1e-8)

    # ridge: scaled / unscaled, vector k
    for scaled in (True, False):
        for kval in (0.1, 1.0, 10.0):
            xc = X - X.mean(0)
            yc = y - y.mean()
            scale = X.std(0, ddof=1) if scaled else np.ones(3)
            Xs_ = xc / scale
            bs = np.linalg.solve(Xs_.T @ Xs_ + kval * np.eye(3),
                                 Xs_.T @ yc)
            b_r = bs / scale
            icpt = y.mean() - X.mean(0) @ b_r
            check("ridge",
                  f"B=ridge({src_y},{src_X},{kval},"
                  f"{'true' if scaled else 'false'}); x=B;",
                  np.concatenate([[icpt], b_r])[:, None], tol=1e-9)
    check_pred("ridge-veck",
               f"B=ridge({src_y},{src_X},[0 1 10]); x=size(B);",
               lambda g: (g == [[4, 3]]).all(), "ridge size 4x3")

    # lasso / elastic net: coordinate-descent reference
    def lasso_ref(Xl, yl, lam, alpha=1.0, standardize=True):
        nn, pp = Xl.shape
        mx = Xl.mean(0)
        sd = Xl.std(0, ddof=1) if standardize else np.ones(pp)
        Xs_ = (Xl - mx) / sd
        yc = yl - yl.mean()
        b = np.zeros(pp)
        for _ in range(20000):
            bold = b.copy()
            for j in range(pp):
                rj = yc - Xs_ @ b + Xs_[:, j] * b[j]
                rho = Xs_[:, j] @ rj / nn
                denom = Xs_[:, j] @ Xs_[:, j] / nn \
                    + lam * (1 - alpha)
                b[j] = np.sign(rho) * max(
                    abs(rho) - lam * alpha, 0) / denom
            if np.max(np.abs(b - bold)) < 1e-13:
                break
        b_orig = b / sd
        icpt = yl.mean() - mx @ b_orig
        mse = np.mean((yl - icpt - Xl @ b_orig) ** 2)
        return b_orig, icpt, mse

    Xl = rng.normal(size=(30, 4))
    yl = Xl @ [2, 0, -1, 0] + 0.5 + 0.3 * rng.normal(size=30)
    for lam, alpha in ((0.05, 1.0), (0.2, 1.0), (0.1, 0.5),
                       (0.1, 0.2)):
        b_l, icpt_l, mse_l = lasso_ref(Xl, yl, lam, alpha)
        check("lasso" if alpha == 1 else "elasticnet",
              f"[B,i]=lasso({fmt(Xl)},{fmt(yl[:, None])},"
              f"'Lambda',{lam},'Alpha',{alpha});"
              " x=[B' i.Intercept i.DF i.MSE i.Alpha];",
              [[*b_l, icpt_l, np.sum(np.abs(b_l) > 1e-10),
                mse_l, alpha]], tol=1e-6)
    b_l, icpt_l, _ = lasso_ref(Xl, yl, 0.1, 1.0, standardize=False)
    check("lasso-nostd",
          f"[B,i]=lasso({fmt(Xl)},{fmt(yl[:, None])},'Lambda',0.1,"
          "'Standardize',false); x=[B' i.Intercept];",
          [[*b_l, icpt_l]], tol=1e-6)
    # documented: FitInfo.Lambda ascending, B columns follow
    lams = [0.02, 0.1, 0.5]
    cols = [lasso_ref(Xl, yl, lam)[0] for lam in lams]
    check("lasso-lambda-order",
          f"[B,i]=lasso({fmt(Xl)},{fmt(yl[:, None])},"
          "'Lambda',[0.5 0.02 0.1]); x=[B; i.Lambda];",
          np.vstack([np.column_stack(cols), lams]), tol=1e-6)
    check_pred("lasso-default",
               f"[B,i]=lasso({fmt(Xl)},{fmt(yl[:, None])});"
               " x=[size(B) i.Lambda(1) i.Lambda(end)];",
               lambda g: g[0, 0] == 4 and g[0, 1] == 100
               and 0 < g[0, 2] < g[0, 3],
               "default 100 lambdas ascending")
    check_pred("lasso-intercept-off",
               f"[B,i]=lasso({fmt(Xl)},{fmt(yl[:, None])},"
               "'Lambda',0.1,'Intercept',false);"
               " x=[B' i.Intercept];",
               lambda g: g.shape == (1, 5) and g[0, 4] == 0
               and np.all(np.isfinite(g)), "no-intercept lasso")
    check_pred("lasso-cv",
               f"[B,i]=lasso({fmt(Xl)},{fmt(yl[:, None])},"
               "'Lambda',[0.02 0.1 0.5],'CV',5);"
               " x=[i.IndexMinMSE i.Index1SE];",
               lambda g: np.all((g >= 1) & (g <= 3)),
               "CV indices in range")

    # plsregress (missing): SIMPLS reference + full-rank = OLS
    Xp = rng.normal(size=(25, 4))
    Yp = Xp @ [[1.0, 0.5], [0.0, 1.0], [2.0, -1.0],
               [0.5, 0.0]] + 0.4 * rng.normal(size=(25, 2))
    ref = simpls_ref(Xp, Yp, 2)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2); x=beta;", ref["BETA"], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2); x=pct;", ref["PCTVAR"], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2); x=mse;", ref["MSE"], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2); x=xl;", ref["XL"], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2); x=yl;", ref["YL"], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2);"
          " x=s.W;", ref["W"], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2);"
          " x=sum(xs.*ys)./sqrt(sum(xs.^2).*sum(ys.^2));",
          [[np.corrcoef(ref["XS"][:, j], ref["YS"][:, j])[0, 1]
            for j in range(2)]], tol=1e-8)
    check("plsregress",
          f"[xl,yl,xs,ys,beta,pct,mse,s]=plsregress({fmt(Xp)},"
          f"{fmt(Yp)},2); x=[s.Xresiduals s.Yresiduals];",
          np.hstack([ref["Xres"], ref["Yres"]]), tol=1e-8)
    bols_p = np.linalg.lstsq(
        np.column_stack([np.ones(25), Xp]), Yp, rcond=None)[0]
    check("plsregress-fullrank",
          f"[xl,yl,xs,ys,beta]=plsregress({fmt(Xp)},{fmt(Yp)},4);"
          " x=beta;", bols_p, tol=1e-8)
    check_pred("plsregress-default-ncomp",
               f"[xl,yl]=plsregress({fmt(Xp)},{fmt(Yp)});"
               " x=size(xl);",
               lambda g: (g == [[4, 4]]).all(),
               "default ncomp=min(n-1,p)=4")
    check_pred("plsregress-cv",
               f"[xl,yl,xs,ys,beta,pct,mse]=plsregress({fmt(Xp)},"
               f"{fmt(Yp)},2,'CV',5); x=size(mse);",
               lambda g: (g == [[2, 3]]).all(), "CV MSE 2x3")

    # polyfit/polyval fresh angle: delta, mu, weights
    xp = np.linspace(-2, 2, 15)
    yp2 = 1 + 2 * xp + 0.5 * xp ** 2 + 0.1 * rng.normal(size=15)
    V = np.column_stack([xp ** 2, xp, np.ones(15)])
    op = ols(yp2, V)
    xq = np.array([0.0, 1.0, 3.0])
    Vq = np.column_stack([xq ** 2, xq, np.ones(3)])
    delta = np.sqrt((1 + np.sum(
        (Vq @ np.linalg.inv(V.T @ V)) * Vq, axis=1)) * op["s2"])
    check("polyfit-delta",
          f"[p,s]=polyfit({fmt(xp[None, :])},{fmt(yp2[None, :])},2);"
          f" [y,d]=polyval(p,{fmt(xq[None, :])},s); x=[p; y; d];",
          np.vstack([op["b"], Vq @ op["b"], delta]), tol=1e-8)
    mu = np.array([xp.mean(), xp.std(ddof=1)])
    z = (xp - mu[0]) / mu[1]
    Vz = np.column_stack([z ** 2, z, np.ones(15)])
    check("polyfit-mu",
          f"[p,s,mu]=polyfit({fmt(xp[None, :])},"
          f"{fmt(yp2[None, :])},2); x=[p mu'];",
          [[*np.linalg.lstsq(Vz, yp2, rcond=None)[0], *mu]],
          tol=1e-8)
    wp = rng.uniform(0.5, 2, 15)
    check("polyfit-weights",
          f"p=polyfit({fmt(xp[None, :])},{fmt(yp2[None, :])},2,"
          f"{fmt(wp[None, :])}); x=p;",
          [np.linalg.lstsq(V * np.sqrt(wp)[:, None],
                           yp2 * np.sqrt(wp), rcond=None)[0]],
          tol=1e-8)

# --- invalid inputs (once) ---
for src in [
        "x=regress([1;2;3],[1 1;1 2]);",
        "x=regress([1;2;3;4],[ones(4,1) (1:4)'],1.5);",
        "x=regress([],[]);",
        "x=fitlm([1;2],[1;2;3]);",
        "x=fitlm([1;2;3;4],[1;2;3;4],'Bogus',1);",
        "x=glmfit([1;2;3],[0;1;2],'binomial');",
        "x=glmfit([1;2;3],[1;2;3],'bogusdistr');",
        "x=glmfit([1;2;3],[-1;2;3],'poisson');",
        "x=robustfit([1;2;3],[1;2],'bisquare');",
        "x=robustfit([1;2;3;4],[1;2;3;4],'boguswfun');",
        "x=stepwisefit([1 2;2 1],[1;2],'Display','off');",
        "x=anova1([1;2;3],[1;1;1],'off');",
        "x=anova2([1 2;3 4],0,'off');",
        "x=manova1([1 2;2 1;3 3],[1;1;2]);",
        "x=canoncorr([1;2;3],[1;2]);",
        "x=nlinfit([1;2;3],[1;2;3],@(b,x) b*x,[1;2]);",
        "x=ridge([1;2;3],[1;2;3],-1);",
        "x=lasso([1;2;3],[1;2;3],'Lambda',-0.1);",
        "x=lasso([1;2;3],[1;2;3],'Alpha',0);",
        "x=lasso([1;2;3],[1;2;3],'Alpha',1.5);",
        "x=polyfit([1;2;3],[1;2],1);",
        "x=fitnlm([1;2],[1;2],@(b,x) b(1)*x,[1;2]);",
        "x=fitnlm([1;2;3],[1;2],@(b,x) b(1)*x,1);",
        "x=mvregress([1 1;1 2],[1 2;3 4;5 6]);",
        "x=mvregress([1 1;1 2;1 3],[1 2;3 4;5 6],"
        "'algorithm','bogus');",
        "x=plsregress([1 2;2 1;3 3],[1;2;3],5);",
        "x=plsregress([1 2;2 1;3 3],[1;2],1);",
        "x=coefCI(42);",
        "x=mvregresslike([1 1;1 2;1 3],[1;2;3],[1;1],-1,'mvn');",
]:
    check_err("invalid", src)

tot_bad = tot = 0
for sec in sorted(stats):
    bad, n = stats[sec]
    tot_bad += bad
    tot += n
    flag = "" if bad == 0 else "  <-- " + examples.get(sec, "")
    print(f"{sec:34s} {bad:4d} / {n:4d}{flag}")
print(f"TOTAL {tot_bad} / {tot}")
