#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 278 Lane 2: MLE distribution-FITTING family differential fuzz.

Reference: scipy.stats.<dist>.fit with MathWorks-fixed parameters
(floc=0 / fscale=1 as documented), analytic exact CIs (t / chi-square
/ Clopper-Pearson / Garwood pivots), an independent profile-likelihood
root for nbinfit, independent censored-likelihood optimisation, and
the MathWorks documented contract (unifit CI formula read off the
doc example: half-width = span*(alpha^(-1/n)-1); binofit pci is
k-by-2 and r may be noninteger; mle(x) defaults to normal;
alpha in [0,1] for normfit/unifit/binofit).
normfit/lognfit sigma is the n-1 estimator (documented), so the
scipy MLE sigma is rescaled by sqrt(n/(n-1)) before comparison;
mle 'normal'/'lognormal' sigma is the MLE (no rescale).
gevfit is catalogued only (Lane 1 owns its parmhat order this run).
Counts are per compared element (parmhat + parmci bounds).
"""
import math
import sys

import numpy as np
from scipy import optimize, special, stats as st

import mr

SEEDS = [278278, 2718, 42]
fails = []
counts = {}
coverage = {}  # dist -> [covered, total] for parmci vs true params


def lit(a):
    a = np.atleast_1d(np.asarray(a, dtype=float)).ravel()
    return "[" + " ".join(repr(float(v)) for v in a) + "]"


def call(src, var="x"):
    try:
        return np.asarray(mr.run_source(src).env[var], dtype=float), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def bump(section, n, bad, seed, detail=""):
    c = counts.setdefault(section, [0, 0])
    c[0] += n
    c[1] += bad
    if bad and detail:
        fails.append((seed, section, detail))


def check(seed, section, src, ref, rtol=2e-3, atol=1e-9, var="x"):
    ref = np.atleast_1d(np.asarray(ref, dtype=float)).ravel()
    got, err = call(src, var)
    if err is not None:
        bump(section, len(ref), len(ref), seed,
             f"{src[:120]} -> ERROR {err[:120]} ref={ref}")
        return None
    got = got.ravel()
    if got.shape != ref.shape:
        bump(section, len(ref), len(ref), seed,
             f"{src[:120]} shape {got.shape} != {ref.shape}")
        return None
    bad = np.abs(got - ref) > atol + rtol * np.abs(ref)
    n = int(bad.sum())
    bump(section, len(ref), n, seed,
         f"{src[:100]} got={got} ref={ref}" if n else "")
    return got


def check_ci_sane(seed, section, src, parm, true=None):
    """parmci from [p,c]=...;x=c : ordered, finite, contains parmhat,
    non-degenerate.  Coverage vs true params tallied separately."""
    ci, err = call(src)
    k = len(parm)
    if err is not None or ci is None or ci.shape != (2, k):
        bump(section, 2 * k, 2 * k, seed,
             f"{src[:100]} parmci err/shape {err} "
             f"{None if ci is None else ci.shape}")
        return
    bad = 0
    for j in range(k):
        lo, hi = ci[0, j], ci[1, j]
        if not (np.isfinite(lo) and np.isfinite(hi)
                and lo < parm[j] < hi):
            bad += 2
    bump(section, 2 * k, bad, seed,
         f"{src[:100]} parm={parm} ci={ci.tolist()}" if bad else "")
    if true is not None:
        cov = coverage.setdefault(section, [0, 0])
        for j in range(k):
            cov[1] += 1
            cov[0] += int(ci[0, j] <= true[j] <= ci[1, j])


def fit2(seed, section, fn, x, ref, true=None, rtol=2e-3, extra="", atol=1e-9):
    """[p,c]=fn(x<extra>); parmhat vs ref, parmci sanity."""
    src = f"[p,c]={fn}({lit(x)}{extra});x=p;"
    got = check(seed, section, src, ref, rtol=rtol, atol=atol)
    if got is not None:
        check_ci_sane(seed, section + "-parmci",
                      f"[p,c]={fn}({lit(x)}{extra});x=c;",
                      np.asarray(ref, float), true)
    return got


def exact_norm_ci(x, alpha):
    n = len(x)
    mu, s = x.mean(), x.std(ddof=1)
    t = st.t.ppf(1 - alpha / 2, n - 1)
    muci = [mu - t * s / math.sqrt(n), mu + t * s / math.sqrt(n)]
    sgci = [s * math.sqrt((n - 1) / st.chi2.ppf(1 - alpha / 2, n - 1)),
            s * math.sqrt((n - 1) / st.chi2.ppf(alpha / 2, n - 1))]
    return mu, s, muci, sgci


def nbin_ref(x):
    m = x.mean()

    def score(r):
        return (np.mean(special.digamma(r + x) - special.digamma(r))
                + math.log(r / (r + m)))
    lo, hi = 1e-6, 1e7
    if score(lo) * score(hi) > 0:
        return None
    r = optimize.brentq(score, lo, hi, xtol=1e-12)
    return [r, r / (r + m)]


def run_seed(seed):
    rng = np.random.default_rng(seed)
    K = 36
    ns = [25, 60, 150, 400]
    for i in range(K):
        n = ns[i % 4]
        alpha = [0.05, 0.01, 0.10][i % 3]
        # normfit (exact parm + exact CI)
        mu, sg = rng.normal(0, 3), rng.uniform(0.3, 4)
        x = rng.normal(mu, sg, n)
        m_, s_, muci, sgci = exact_norm_ci(x, alpha)
        check(seed, "normfit", f"[a,b,c,d]=normfit({lit(x)},{alpha});x=[a b];",
              [m_, s_], rtol=1e-9)
        check(seed, "normfit-ci",
              f"[a,b,c,d]=normfit({lit(x)},{alpha});x=[c' d'];",
              muci + sgci, rtol=1e-9)
        # lognfit
        mu, sg = rng.normal(0, 1), rng.uniform(0.2, 1.2)
        x = np.exp(rng.normal(mu, sg, n))
        m_, s_, muci, sgci = exact_norm_ci(np.log(x), alpha)
        check(seed, "lognfit", f"[a,b,c,d]=lognfit({lit(x)},{alpha});x=[a b];",
              [m_, s_], rtol=1e-9)
        check(seed, "lognfit-ci",
              f"[a,b,c,d]=lognfit({lit(x)},{alpha});x=[c' d'];",
              muci + sgci, rtol=1e-9)
        # expfit exact
        mu = rng.uniform(0.2, 8)
        x = rng.exponential(mu, n)
        tot = x.sum()
        ci = [2 * tot / st.chi2.ppf(1 - alpha / 2, 2 * n),
              2 * tot / st.chi2.ppf(alpha / 2, 2 * n)]
        check(seed, "expfit", f"[a,b]=expfit({lit(x)},{alpha});x=a;",
              [x.mean()], rtol=1e-9)
        check(seed, "expfit-ci", f"[a,b]=expfit({lit(x)},{alpha});x=b;",
              ci, rtol=1e-9)
        # poissfit exact (Garwood)
        lam = rng.uniform(0.3, 30)
        x = rng.poisson(lam, n).astype(float)
        tot = x.sum()
        lo = 0.0 if tot == 0 else st.chi2.ppf(alpha / 2, 2 * tot) / (2 * n)
        hi = st.chi2.ppf(1 - alpha / 2, 2 * (tot + 1)) / (2 * n)
        check(seed, "poissfit", f"[a,b]=poissfit({lit(x)},{alpha});x=a;",
              [x.mean()], rtol=1e-9)
        check(seed, "poissfit-ci",
              f"[a,b]=poissfit({lit(x)},{alpha});x=b;", [lo, hi], rtol=1e-9)
        # raylfit exact
        b = rng.uniform(0.3, 5)
        x = rng.rayleigh(b, n)
        s2 = float(np.sum(x ** 2))
        ci = [math.sqrt(s2 / st.chi2.ppf(1 - alpha / 2, 2 * n)),
              math.sqrt(s2 / st.chi2.ppf(alpha / 2, 2 * n))]
        check(seed, "raylfit", f"[a,c]=raylfit({lit(x)},{alpha});x=a;",
              [math.sqrt(s2 / (2 * n))], rtol=1e-9)
        check(seed, "raylfit-ci", f"[a,c]=raylfit({lit(x)},{alpha});x=c;",
              ci, rtol=1e-9)
        # unifit: parmhat exact; CI vs MathWorks doc-example formula
        lo_t, hi_t = rng.normal(0, 3), 0
        hi_t = lo_t + rng.uniform(0.5, 8)
        x = rng.uniform(lo_t, hi_t, n)
        span = x.max() - x.min()
        t = alpha ** (-1.0 / n) - 1
        check(seed, "unifit",
              f"[a,b,c,d]=unifit({lit(x)},{alpha});x=[a b];",
              [x.min(), x.max()], rtol=1e-12)
        check(seed, "unifit-ci",
              f"[a,b,c,d]=unifit({lit(x)},{alpha});x=[c' d'];",
              [x.min() - span * t, x.min(), x.max(), x.max() + span * t],
              rtol=1e-9)
        # gamfit / betafit / wblfit / evfit / gpfit / gevfit vs scipy
        a_t, b_t = rng.uniform(0.4, 9), rng.uniform(0.2, 5)
        x = rng.gamma(a_t, b_t, n)
        ref = st.gamma.fit(x, floc=0)
        fit2(seed, "gamfit", "gamfit", x, [ref[0], ref[2]], [a_t, b_t],
             extra=f",{alpha}")
        a_t, b_t = rng.uniform(0.4, 9), rng.uniform(0.4, 9)
        x = rng.beta(a_t, b_t, n)
        ref = st.beta.fit(x, floc=0, fscale=1)
        fit2(seed, "betafit", "betafit", x, [ref[0], ref[1]], [a_t, b_t],
             extra=f",{alpha}")
        a_t, b_t = rng.uniform(0.3, 8), rng.uniform(0.5, 4)  # scale, shape
        x = a_t * rng.weibull(b_t, n)
        ref = st.weibull_min.fit(x, floc=0)
        fit2(seed, "wblfit", "wblfit", x, [ref[2], ref[0]], [a_t, b_t],
             extra=f",{alpha}")
        mu, sg = rng.normal(0, 3), rng.uniform(0.3, 4)
        x = st.gumbel_l.rvs(mu, sg, n, random_state=rng)
        ref = st.gumbel_l.fit(x)
        fit2(seed, "evfit", "evfit", x, list(ref), [mu, sg],
             extra=f",{alpha}")
        k_t, sg, th = rng.uniform(-0.4, 0.6), rng.uniform(0.3, 5), \
            rng.normal(0, 2)
        x = th + st.genpareto.rvs(k_t, scale=sg, size=n, random_state=rng)
        ref = st.genpareto.fit(x, floc=th)
        fit2(seed, "gpfit", "gpfit", x, [ref[0], ref[2]], [k_t, sg],
             rtol=5e-3, atol=2e-4, extra=f",{alpha},{th!r}")
        k_t, sg, mu = rng.uniform(-0.4, 0.4), rng.uniform(0.3, 4), \
            rng.normal(0, 3)
        x = st.genextreme.rvs(-k_t, loc=mu, scale=sg, size=n,
                              random_state=rng)
        ref = st.genextreme.fit(x)
        fit2(seed, "gevfit-catalogue", "gevfit", x,
             [-ref[0], ref[2], ref[1]], [k_t, sg, mu], rtol=5e-3, atol=2e-4,
             extra=f",{alpha}")
        # nbinfit vs profile-likelihood root
        r_t, p_t = rng.uniform(0.5, 12), rng.uniform(0.05, 0.8)
        x = rng.negative_binomial(r_t, p_t, max(n, 60)).astype(float)
        if x.var(ddof=1) > x.mean() > 0:
            ref = nbin_ref(x)
            if ref is not None:
                fit2(seed, "nbinfit", "nbinfit", x, ref, [r_t, p_t],
                     rtol=2e-3, extra=f",{alpha}")
        # binofit scalar exact Clopper-Pearson
        nn = int(rng.integers(3, 300))
        p_t = rng.uniform(0.02, 0.98)
        r_ = int(rng.binomial(nn, p_t))
        lo = 0.0 if r_ == 0 else st.beta.ppf(alpha / 2, r_, nn - r_ + 1)
        hi = 1.0 if r_ == nn else st.beta.ppf(1 - alpha / 2, r_ + 1,
                                              nn - r_)
        check(seed, "binofit",
              f"[a,b]=binofit({r_},{nn},{alpha});x=[a b];",
              [r_ / nn, lo, hi], rtol=1e-9)

    # ---- censoring: independent censored-likelihood optimum
    for i in range(12):
        n = 120
        kind = ["normfit", "expfit", "gamfit", "wblfit", "evfit",
                "raylfit", "lognfit"][i % 7]
        if kind == "normfit":
            x = rng.normal(2, 3, n)
            nll = lambda p: float(np.sum(0.5 * ((x - p[0]) / p[1])[c == 0] ** 2
                                         + math.log(p[1]))
                                  - np.sum(st.norm.logsf(x[c == 1], p[0], p[1])))
            start, tf = [x.mean(), x.std()], lambda p: p
        elif kind == "lognfit":
            x = np.exp(rng.normal(0.5, 0.7, n))
            nll = lambda p: float(np.sum(0.5 * ((np.log(x) - p[0]) / p[1])[c == 0] ** 2
                                         + math.log(p[1]) + np.log(x)[c == 0])
                                  - np.sum(st.norm.logsf(np.log(x)[c == 1], p[0], p[1])))
            start, tf = [np.log(x).mean(), np.log(x).std()], lambda p: p
        elif kind == "expfit":
            x = rng.exponential(3, n)
            nll = lambda p: float(np.sum(c == 0) * math.log(p[0])
                                  + x.sum() / p[0])
            start, tf = [x.mean()], lambda p: p
        elif kind == "gamfit":
            x = rng.gamma(3, 2, n)
            nll = lambda p: float(-np.sum(st.gamma.logpdf(x[c == 0], p[0], scale=p[1]))
                                  - np.sum(st.gamma.logsf(x[c == 1], p[0], scale=p[1])))
            start, tf = [3.0, 2.0], lambda p: p
        elif kind == "wblfit":
            x = 4 * rng.weibull(1.8, n)
            nll = lambda p: float(-np.sum(st.weibull_min.logpdf(x[c == 0], p[1], scale=p[0]))
                                  - np.sum(st.weibull_min.logsf(x[c == 1], p[1], scale=p[0])))
            start, tf = [4.0, 1.8], lambda p: p
        elif kind == "evfit":
            x = st.gumbel_l.rvs(1, 2, n, random_state=rng)
            nll = lambda p: float(-np.sum(st.gumbel_l.logpdf(x[c == 0], p[0], p[1]))
                                  - np.sum(st.gumbel_l.logsf(x[c == 1], p[0], p[1])))
            start, tf = [x.mean(), x.std()], lambda p: p
        else:
            x = rng.rayleigh(2.5, n)
            nll = lambda p: float(-np.sum(st.rayleigh.logpdf(x[c == 0], scale=p[0]))
                                  - np.sum(st.rayleigh.logsf(x[c == 1], scale=p[0])))
            start, tf = [2.5], lambda p: p
        thr = np.quantile(x, 0.7)
        c = (x > thr).astype(float)
        x = np.minimum(x, thr)
        if kind in ("normfit", "lognfit"):
            src = f"[a,b,c2,d]={kind}({lit(x)},0.05,{lit(c)});x=[a b];"
        elif kind in ("expfit", "raylfit"):
            src = f"[a,b]={kind}({lit(x)},0.05,{lit(c)});x=a;"
        else:
            src = f"[p,ci]={kind}({lit(x)},0.05,{lit(c)});x=p;"
        res = optimize.minimize(
            lambda q: nll(np.where(np.arange(len(start)) == 0,
                                   q[0], np.exp(q[1:])) if len(start) > 1
                            and kind in ("normfit", "lognfit", "evfit")
                            else np.exp(q)),
            np.array([start[0]] + [math.log(s) for s in start[1:]])
            if len(start) > 1 and kind in ("normfit", "lognfit", "evfit")
            else np.log(start), method="Nelder-Mead",
            options={"xatol": 1e-10, "fatol": 1e-10})
        q = res.x
        ref = ([q[0]] + list(np.exp(q[1:]))) if len(start) > 1 and \
            kind in ("normfit", "lognfit", "evfit") else list(np.exp(q))
        check(seed, f"censored-{kind}", src, ref, rtol=2e-3)

    # ---- frequency weights == expanded sample
    for i in range(10):
        vals = rng.gamma(3, 2, 15)
        freq = rng.integers(0, 5, 15).astype(float)
        if freq.sum() < 5:
            freq[0] = 5
        exp_x = np.repeat(vals, freq.astype(int))
        for fn in ("gamfit", "expfit", "normfit"):
            got, e1 = call(f"p={fn}({lit(vals)},0.05,[],{lit(freq)});x=p;")
            ref, e2 = call(f"p={fn}({lit(exp_x)});x=p;")
            if fn == "normfit":  # first output is mu only
                got2, _ = call(
                    f"[a,b]={fn}({lit(vals)},0.05,[],{lit(freq)});x=[a b];")
                ref2, _ = call(f"[a,b]={fn}({lit(exp_x)});x=[a b];")
                got, ref = got2, ref2
            ok = e1 is None and e2 is None and got is not None and \
                ref is not None and np.allclose(got, ref, rtol=1e-8)
            bump(f"freq-{fn}", 2, 0 if ok else 2, seed,
                 f"freq {fn} got={got} ref={ref} {e1} {e2}" if not ok else "")

    # ---- mle named vs scipy / *fit, custom pdf & nloglf
    for i in range(12):
        n = 150
        cases = []
        x = rng.normal(1, 2, n)
        cases.append(("normal", x, [x.mean(), x.std(ddof=0)]))
        x = np.exp(rng.normal(0.3, 0.6, n))
        cases.append(("lognormal", x,
                      [np.log(x).mean(), np.log(x).std(ddof=0)]))
        x = rng.exponential(3, n)
        cases.append(("exponential", x, [x.mean()]))
        x = rng.gamma(3, 2, n)
        r = st.gamma.fit(x, floc=0)
        cases.append(("gamma", x, [r[0], r[2]]))
        x = rng.beta(2, 5, n)
        r = st.beta.fit(x, floc=0, fscale=1)
        cases.append(("beta", x, [r[0], r[1]]))
        x = 4 * rng.weibull(1.8, n)
        r = st.weibull_min.fit(x, floc=0)
        cases.append(("weibull", x, [r[2], r[0]]))
        x = rng.rayleigh(2, n)
        cases.append(("rayleigh", x, [math.sqrt(np.sum(x ** 2) / (2 * n))]))
        x = rng.poisson(7, n).astype(float)
        cases.append(("poisson", x, [x.mean()]))
        x = rng.uniform(1, 6, n)
        cases.append(("uniform", x, [x.min(), x.max()]))
        for name, x, ref in cases:
            check(seed, f"mle-{name}",
                  f"p=mle({lit(x)},'distribution','{name}');x=p;", ref)
        x = rng.normal(1, 2, n)
        check(seed, "mle-custom-pdf",
              f"p=mle({lit(x)},'pdf',@(v,mu,sg) normpdf(v,mu,sg),"
              f"'start',[0 1]);x=p;", [x.mean(), x.std(ddof=0)], rtol=5e-3)
        check(seed, "mle-custom-nloglf",
              f"p=mle({lit(x)},'nloglf',@(th,v) normlike(th,v),"
              f"'start',[0 1]);x=p;", [x.mean(), x.std(ddof=0)], rtol=5e-3)

    # ---- documented-contract / edge probes (1 case each)
    probes = [
        # (section, src, expect_ok, detail)
        ("missing-names", "x=nbinfit([1 2 3 5 8 13]);", True),
        ("missing-names", "x=weibfit([1 2 3 4]);", True),
        ("missing-names", "x=statset('normfit');", True),
        ("binofit-vector-pci", "[a,b]=binofit([3 5],[10 10]);x=size(b);"
         "if isequal(x,[2 2]), x=1; else, x=0; end", "one"),
        ("binofit-noninteger-r", "x=binofit(2.5,10);", True),
        ("alpha-closed-interval", "x=normfit([1 2 3],0);", True),
        ("alpha-closed-interval", "x=unifit([1 2 3],1);", True),
        ("mle-default-normal", "x=mle([1 2 3 4]);", True),
        ("mle-dist-names", "x=mle([1 2 3 4 5],'distribution',"
         "'extreme value');", True),
        ("mle-dist-names", "x=mle([1 2 3 4 5],'distribution',"
         "'generalized extreme value');", True),
        ("mle-dist-names", "x=mle([0.1 0.5 1 2 3],'distribution',"
         "'generalized pareto');", True),
        ("mle-dist-names", "x=mle([1 2 3 5 8],'distribution',"
         "'negative binomial');", True),
        ("mle-dist-names", "x=mle([1 2 3 4 5],'distribution',"
         "'logistic');", True),
        ("mle-dist-names", "x=mle([1 2 3 4 5],'distribution',"
         "'tlocationscale');", True),
        ("unifit-matrix", "[a,b]=unifit([1 2;3 5;2 9]);x=a;", True),
        ("gevfit-nan-drop", "x=gevfit([1 2 3 4 5 NaN]);", True),
        ("gpfit-degenerate-ci",
         "[p,c]=gpfit([0.1 0.5 1 2]);x=double(c(1,1)<p(1) && p(1)<c(2,1));",
         "one"),
        ("inf-data", "x=normfit([1 2 Inf]);", "error"),
        # invalid data must error (these should pass)
        ("invalid-data-error", "x=gamfit([0 1 2]);", "error"),
        ("invalid-data-error", "x=betafit([0 0.5 1]);", "error"),
        ("invalid-data-error", "x=wblfit([0 1 2]);", "error"),
        ("invalid-data-error", "x=lognfit([0 1 2]);", "error"),
        ("invalid-data-error", "x=poissfit([1 2.5 3]);", "error"),
        ("invalid-data-error", "x=binofit(11,10);", "error"),
        ("invalid-data-error", "x=normfit([1 2 3],1.5);", "error"),
        ("invalid-data-error", "x=normfit([2 2 2]);", "error"),
        ("invalid-data-error", "x=unifit([2 2 2]);", "error"),
        ("invalid-data-error", "x=betafit([0.2 0.5 0.8],0.05,[0 0 1]);",
         "error"),
        ("nan-drop", "x=normfit([1 2 NaN 4]);", True),
        ("nan-drop", "x=gamfit([1 2 NaN 4]);", True),
    ]
    for section, src, expect in probes:
        got, err = call(src)
        if expect is True:
            ok = err is None
        elif expect == "error":
            ok = err is not None
        else:  # "one"
            ok = err is None and got is not None and \
                float(np.asarray(got).ravel()[0]) == 1.0
        bump(section, 1, 0 if ok else 1, seed,
             f"{src} expect={expect} err={err} got={got}" if not ok else "")


if __name__ == "__main__":
    for s in SEEDS:
        before = {k: list(v) for k, v in counts.items()}
        run_seed(s)
        tot = sum(v[0] for v in counts.values()) - \
            sum(v[0] for v in before.values())
        bad = sum(v[1] for v in counts.values()) - \
            sum(v[1] for v in before.values())
        print(f"seed {s}: {bad} mismatches / {tot} cases")
    print("\nper-section (all seeds): cases mismatches")
    for k in sorted(counts):
        print(f"  {k:26s} {counts[k][0]:6d} {counts[k][1]:6d}")
    print(f"\nTOTAL {sum(v[1] for v in counts.values())} / "
          f"{sum(v[0] for v in counts.values())}")
    print("\nparmci coverage of true params (nominal 95/99/90 mix):")
    for k in sorted(coverage):
        c, t = coverage[k]
        print(f"  {k:26s} {c}/{t} = {c / t:.3f}")
    seen = set()
    print("\nfirst failure per section:")
    for seed, sec, detail in fails:
        if sec in seen:
            continue
        seen.add(sec)
        print(f"  [{sec}] seed={seed} {detail[:260]}")
    if "--all" in sys.argv:
        for seed, sec, detail in fails:
            print(f"FAIL [{sec}] seed={seed} {detail[:260]}")
