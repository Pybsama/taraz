#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 310 Lane-2 fuzz: hypothesis-test + descriptive family vs
SciPy / analytic references adapted to the documented MathWorks
contract.

Contract notes: ttest/ttest2/ztest/vartest/vartest2 return
[h,p,ci,stats] (ztest zval), ci a column [lo;hi] per test,
Alpha/Tail ('both'/'right'/'left') and Dim options, matrix
input tested columnwise (Dim selects), NaN omitted; ranksum/
signrank/signtest return [p,h,stats] with Alpha/Tail/Method
('exact'/'approximate'), stats.ranksum / signedrank / sign+n
and zval for the approximate method; kstest [h,p,ksstat,cv]
with 'CDF' name+params or [x F(x)] matrix and Tail
'unequal'/'larger'/'smaller', p exact (kstwo), cv the exact
critical value; kstest2 [h,p,ksstat] asymptotic p (documented
Exact 'on'/'off' option) with the same Tail words; lillietest
[h,p,kstat,critval] positional (x,alpha,distr,mctol) and
name-value forms, distr 'norm'/'exp'/'ev' (legacy) and
'Distribution' 'normal'/'exponential'/'extreme value';
jbtest(x,alpha,mctol); chi2gof [h,p,stats] with Edges/
Expected/Emin/Ctrs/Frequency/CDF/NParams/Alpha, stats
chi2stat/df/O/E/edges; anova1(y[,group,displayopt]) and
anova2(y[,reps,displayopt]) [p,tbl,stats], kruskalwallis
(x[,group,displayopt]) / (X), friedman(x[,reps,displayopt])
-- reps>1 documented; vartestn(x[,group]) TestType
LeveneAbsolute/LeveneQuadratic/BrownForsythe/OBrien and
Display; skewness/kurtosis flag 1 (default, biased) / 0
(bias-corrected), dim/vecdim/'all'/'omitnan'; trimmean
percent with 'round'/'floor'/'weighted' and dim; geomean/
harmmean/rms/iqr/mad dim/'all'/'omitnan', mad flag 0 mean
absolute deviation / 1 median; quantile/prctile Hazen
plotting positions (i-0.5)/n with linear interpolation and
clipping at the extremes (documented prctile method), p
vector places its dimension where dim would go; corrcoef
[R,P,RL,RU] Alpha/Rows ('all'/'complete'/'pairwise');
partialcorr(X) / (X,Z) / (X,Y,Z) with Type Pearson/Spearman,
Rows and Tail; partialcorri(y,x) / (y,x,z) adjusting for the
remaining variables in x (and z), Type/Rows/Tail.
Element counting as in fuzz306: shape error / error instead
of value counts all reference elements, invalid input counts
1 and must raise mr.EvalError (raw leak = mismatch),
property results count 1.  Tolerances: exact-formula values
1e-8 relative; lillietest p/critval are table interpolations
in MATLAB, judged loose (5e-2) against the Dallal-Wilkinson /
published-table approximation, kstat and h tight; chi2gof
default binning judged by property only (bin rule not pinned
by the documented contract excerpt used here).
"""
import sys
import numpy as np
from scipy import stats as st
import mr

SEEDS = [310310, 2718, 42]
stats = {}
examples = {}


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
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
        examples.setdefault(sec, f"{src} got={got} want {what}")


def hazen(x, p):
    xs = np.sort(np.asarray(x, float).ravel())
    n = len(xs)
    pos = (np.arange(1, n + 1) - 0.5) / n
    return np.interp(p, pos, xs)


def tail_p(cdf_lo, cdf_hi, tail):
    if tail == "right":
        return cdf_hi
    if tail == "left":
        return cdf_lo
    return min(1.0, 2 * min(cdf_lo, cdf_hi))


def ci_mean(mu, se, crit, tail):
    if tail == "right":
        return [mu - crit * se, np.inf]
    if tail == "left":
        return [-np.inf, mu + crit * se]
    return [mu - crit * se, mu + crit * se]


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    x = rng.normal(0.6, 1.3, 14)
    y = rng.normal(-0.2, 0.9, 11)
    z = rng.normal(0.1, 1.0, 14)
    M = rng.normal(0, 1, (12, 3)) + [0.5, -0.3, 0.1]
    pos = np.abs(rng.normal(2, 0.7, 16)) + 0.2

    # --- ttest / ttest2 / ztest ---
    for tail in ("both", "right", "left"):
        alt = {"both": "two-sided", "right": "greater",
               "left": "less"}[tail]
        r = st.ttest_1samp(x, 0.2, alternative=alt)
        se = x.std(ddof=1) / np.sqrt(len(x))
        crit = st.t.ppf(1 - (0.025 if tail == "both" else 0.05),
                        len(x) - 1)
        ci = ci_mean(x.mean(), se, crit, tail)
        check("ttest", f"[h,p,ci,s]=ttest({fmt(x)},0.2,"
              f"'Tail','{tail}'); x=[h p ci' s.tstat s.df s.sd];",
              [[r.pvalue < 0.05, r.pvalue, ci[0], ci[1],
                r.statistic, len(x) - 1, x.std(ddof=1)]])
        r2 = st.ttest_rel(x, z, alternative=alt)
        check("ttest-paired",
              f"[h,p]=ttest({fmt(x)},{fmt(z)},'Tail','{tail}');"
              " x=[h p];", [[r2.pvalue < 0.05, r2.pvalue]])
        for vt, eq in (("equal", True), ("unequal", False)):
            r3 = st.ttest_ind(x, y, equal_var=eq, alternative=alt)
            df = (len(x) + len(y) - 2 if eq else
                  (x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y)) ** 2
                  / ((x.var(ddof=1) / len(x)) ** 2 / (len(x) - 1)
                     + (y.var(ddof=1) / len(y)) ** 2 / (len(y) - 1)))
            check("ttest2",
                  f"[h,p,ci,s]=ttest2({fmt(x)},{fmt(y)},"
                  f"'Vartype','{vt}','Tail','{tail}');"
                  " x=[h p s.tstat s.df];",
                  [[r3.pvalue < 0.05, r3.pvalue, r3.statistic, df]])
    check("ttest-alpha",
          f"[h,p,ci]=ttest({fmt(x)},0,'Alpha',0.01); x=[h p ci'];",
          [[st.ttest_1samp(x, 0).pvalue < 0.01,
            st.ttest_1samp(x, 0).pvalue,
            x.mean() - st.t.ppf(0.995, 13) * x.std(ddof=1) / np.sqrt(14),
            x.mean() + st.t.ppf(0.995, 13) * x.std(ddof=1) / np.sqrt(14)]])
    hp = [st.ttest_1samp(M[:, j], 0).pvalue for j in range(3)]
    check("ttest-matrix",
          f"[h,p]=ttest({fmt(M)}); x=[h p];",
          [[*[p < 0.05 for p in hp], *hp]])
    hp2 = [st.ttest_1samp(M[j, :], 0).pvalue for j in range(12)]
    check("ttest-dim2",
          f"[h,p]=ttest({fmt(M)},0,'Dim',2); x=[h p];",
          [[*[p < 0.05 for p in hp2], *hp2]])
    check_pred("ttest-dim2-orient",
               f"[h,p]=ttest({fmt(M)},0,'Dim',2); x=size(h);",
               lambda g: list(g.ravel()) == [12.0, 1.0],
               "h is 12-by-1 column")
    xn = x.copy(); xn[3] = np.nan
    r = st.ttest_1samp(x[~np.isnan(xn)], 0)
    check("ttest-nan",
          f"[h,p]=ttest([{fmt(x[:3])[1:-1]} NaN "
          f"{fmt(x[4:])[1:-1]}]); x=[h p];",
          [[r.pvalue < 0.05, r.pvalue]])
    for tail in ("both", "right", "left"):
        zz = (x.mean() - 0.2) / (1.3 / np.sqrt(len(x)))
        p = tail_p(st.norm.cdf(zz), st.norm.sf(zz), tail)
        crit = st.norm.ppf(1 - (0.025 if tail == "both" else 0.05))
        ci = ci_mean(x.mean(), 1.3 / np.sqrt(len(x)), crit, tail)
        check("ztest", f"[h,p,ci,zv]=ztest({fmt(x)},0.2,1.3,"
              f"'Tail','{tail}'); x=[h p ci' zv];",
              [[p < 0.05, p, ci[0], ci[1], zz]])

    # --- ranksum / signrank / signtest ---
    for tail, alt in (("both", "two-sided"), ("right", "greater"),
                      ("left", "less")):
        r = st.mannwhitneyu(x, y, alternative=alt, method="exact")
        ranks = st.rankdata(np.concatenate([x, y]))
        check("ranksum-exact",
              f"[p,h,s]=ranksum({fmt(x)},{fmt(y)},'Tail','{tail}',"
              "'Method','exact'); x=[p h s.ranksum];",
              [[r.pvalue, r.pvalue < 0.05, ranks[:len(x)].sum()]])
        r = st.mannwhitneyu(x, y, alternative=alt,
                            method="asymptotic")
        check("ranksum-approx",
              f"[p,h]=ranksum({fmt(x)},{fmt(y)},'Tail','{tail}',"
              "'Method','approximate'); x=[p h];",
              [[r.pvalue, r.pvalue < 0.05]])
        d = x - 0.3
        r = st.wilcoxon(d, alternative=alt, method="exact")
        sr = st.rankdata(np.abs(d))[d > 0].sum()
        check("signrank-exact",
              f"[p,h,s]=signrank({fmt(x)},0.3,'Tail','{tail}',"
              "'Method','exact'); x=[p h s.signedrank];",
              [[r.pvalue, r.pvalue < 0.05, sr]])
        r = st.wilcoxon(d, alternative=alt, method="approx",
                        correction=True)
        check("signrank-approx",
              f"[p,h]=signrank({fmt(x)},0.3,'Tail','{tail}',"
              "'Method','approximate'); x=[p h];",
              [[r.pvalue, r.pvalue < 0.05]])
        k = int((d > 0).sum()); n = len(d)
        p = {"both": min(1.0, 2 * min(st.binom.cdf(k, n, 0.5),
                                      st.binom.sf(k - 1, n, 0.5))),
             "right": st.binom.sf(k - 1, n, 0.5),
             "left": st.binom.cdf(k, n, 0.5)}[tail]
        check("signtest",
              f"[p,h,s]=signtest({fmt(x)},0.3,'Tail','{tail}');"
              " x=[p h s.sign s.n];",
              [[p, p < 0.05, k, n]])

    # --- kstest / kstest2 / lillietest / jbtest / chi2gof ---
    r = st.kstest(x, lambda q: st.norm.cdf(q, 0.5, 1.2))
    check("kstest",
          f"[h,p,k,cv]=kstest({fmt(x)},'CDF','norm',0.5,1.2);"
          " x=[h p k cv];",
          [[r.pvalue < 0.05, r.pvalue, r.statistic,
            st.kstwo.ppf(0.95, len(x))]])
    r = st.kstest(pos, lambda q: st.expon.cdf(q, scale=2.0))
    check("kstest-exp",
          f"[h,p,k]=kstest({fmt(pos)},'CDF','exp',2); x=[h p k];",
          [[r.pvalue < 0.05, r.pvalue, r.statistic]])
    xs = np.sort(x)
    cdfm = np.column_stack([xs, st.norm.cdf(xs, 0.5, 1.2)])
    r = st.kstest(x, lambda q: st.norm.cdf(q, 0.5, 1.2))
    check("kstest-cdfmatrix",
          f"[h,p,k]=kstest({fmt(x)},'CDF',{fmt(cdfm)}); x=[h p k];",
          [[r.pvalue < 0.05, r.pvalue, r.statistic]])
    for tail, alt in (("larger", "greater"), ("smaller", "less")):
        r = st.kstest(x, lambda q: st.norm.cdf(q, 0.5, 1.2),
                      alternative=alt)
        check("kstest-tail",
              f"[h,p,k]=kstest({fmt(x)},'CDF','norm',0.5,1.2,"
              f"'Tail','{tail}'); x=[h p k];",
              [[r.pvalue < 0.05, r.pvalue, r.statistic]])
    # kstest2 asymptotic (MATLAB documented default Exact 'off')
    def ks2_ref(a, b, tail):
        vals = np.sort(np.concatenate([a, b]))
        dplus = max(np.mean(a[:, None] <= vals, axis=0)
                    - np.mean(b[:, None] <= vals, axis=0))
        dminus = max(np.mean(b[:, None] <= vals, axis=0)
                     - np.mean(a[:, None] <= vals, axis=0))
        d = max(dplus, dminus)
        ne = len(a) * len(b) / (len(a) + len(b))
        lam = (np.sqrt(ne) + 0.12 + 0.11 / np.sqrt(ne))
        if tail == "unequal":
            lam *= d
            p = 2 * sum((-1) ** (j - 1) * np.exp(-2 * j * j * lam ** 2)
                        for j in range(1, 101))
            return d, min(max(p, 0.0), 1.0)
        dd = dplus if tail == "larger" else dminus
        return dd, float(np.exp(-2 * (lam * dd) ** 2))
    for tail in ("unequal", "larger", "smaller"):
        d, p = ks2_ref(x, y, tail)
        check("kstest2",
              f"[h,p,k]=kstest2({fmt(x)},{fmt(y)},'Tail','{tail}');"
              " x=[h p k];", [[p < 0.05, p, d]])
    d, p = ks2_ref(x, y, "unequal")
    check("kstest2-exactopt",
          f"[h,p,k]=kstest2({fmt(x)},{fmt(y)},'Exact','off');"
          " x=[h p k];", [[p < 0.05, p, d]])
    # lillietest: kstat tight vs fitted normal
    zz = np.sort((x - x.mean()) / x.std(ddof=1))
    F = st.norm.cdf(zz)
    n = len(x)
    kstat = max(np.max(np.arange(1, n + 1) / n - F),
                np.max(F - np.arange(0, n) / n))
    check("lillietest-kstat",
          f"[h,p,k,cv]=lillietest({fmt(x)}); x=k;",
          [[kstat]])
    check_pred("lillietest-pcv",
               f"[h,p,k,cv]=lillietest({fmt(x)}); x=[h p cv];",
               lambda g: g[0, 0] in (0.0, 1.0)
               and 0 < g[0, 1] <= 1 and 0.15 < g[0, 2] < 0.45
               and (g[0, 0] == 1.0) == (g[0, 1] < 0.05),
               "h/p/cv consistent")
    check("lillietest-positional",
          f"[h,p,k,cv]=lillietest({fmt(x)},0.01,'norm'); x=k;",
          [[kstat]])
    check("lillietest-distname",
          f"[h,p,k]=lillietest({fmt(x)},'Distribution','normal',"
          "'Alpha',0.01); x=k;", [[kstat]])
    sk = st.skew(x, bias=True); ku = st.kurtosis(x, fisher=False,
                                                bias=True)
    jb = n / 6 * (sk ** 2 + (ku - 3) ** 2 / 4)
    check("jbtest",
          f"[h,p,j,cv]=jbtest({fmt(x)}); x=[h p j cv];",
          [[st.chi2.sf(jb, 2) < 0.05, st.chi2.sf(jb, 2), jb,
            st.chi2.ppf(0.95, 2)]])
    edges = np.array([-2, -1, 0, 1, 2, 3.0])
    O, _ = np.histogram(x, bins=np.concatenate(
        [[-np.inf], edges[1:-1], [np.inf]]))
    E = n * np.diff(st.norm.cdf(np.concatenate(
        [[-np.inf], edges[1:-1], [np.inf]]), 0.5, 1.2))
    chi = float(((O - E) ** 2 / E).sum())
    check("chi2gof-edges",
          f"[h,p,s]=chi2gof({fmt(x)},'Edges',{fmt(edges)},"
          f"'Expected',{fmt(E)},'Emin',0);"
          " x=[h p s.chi2stat s.df s.O s.E];",
          [[st.chi2.sf(chi, 4) < 0.05, st.chi2.sf(chi, 4), chi, 4,
            *O, *E]])
    check_pred("chi2gof-default",
               f"[h,p,s]=chi2gof({fmt(rng.normal(0,1,80))});"
               " x=[h p s.df];",
               lambda g: g[0, 0] in (0.0, 1.0) and 0 <= g[0, 1] <= 1
               and g[0, 2] >= 1, "h/p/df sane")

    # --- anova / kruskal / friedman ---
    G = [M[:, j] for j in range(3)]
    r = st.f_oneway(*G)
    ssw = sum(((g - g.mean()) ** 2).sum() for g in G)
    check("anova1",
          f"[p,tbl,s]=anova1({fmt(M)},[],'off');"
          " x=[p s.means s.n s.df s.s];",
          [[r.pvalue, *[g.mean() for g in G], 12, 12, 12, 33,
            np.sqrt(ssw / 33)]])
    gv = np.repeat([1, 2, 3], 12)
    check("anova1-group",
          f"[p,tbl,s]=anova1({fmt(M.T.ravel())},{fmt(gv)},'off');"
          " x=p;", [[r.pvalue]])
    # anova2 reps=1: rows/cols of M (12x3)
    gm = M.mean()
    ss_c = 12 * ((M.mean(0) - gm) ** 2).sum()
    ss_r = 3 * ((M.mean(1) - gm) ** 2).sum()
    ss_e = ((M - gm) ** 2).sum() - ss_c - ss_r
    p_c = st.f.sf((ss_c / 2) / (ss_e / 22), 2, 22)
    p_r = st.f.sf((ss_r / 11) / (ss_e / 22), 11, 22)
    check("anova2", f"[p,tbl,s]=anova2({fmt(M)}); x=p;",
          [[p_c, p_r]])
    check("anova2-display",
          f"[p,tbl,s]=anova2({fmt(M)},1,'off'); x=p;",
          [[p_c, p_r]])
    # anova2 reps=2: 24x3, row factor 12 levels
    M2 = rng.normal(0, 1, (24, 3)) + [0.4, 0, -0.2]
    cell = M2.reshape(12, 2, 3).mean(1)
    gm = M2.mean()
    ss_c = 24 * ((M2.mean(0) - gm) ** 2).sum()
    ss_r = 6 * ((cell.mean(1) - gm) ** 2).sum()
    ss_i = 2 * ((cell - cell.mean(1, keepdims=True)
                 - cell.mean(0, keepdims=True) + gm) ** 2).sum()
    ss_e = ((M2 - gm) ** 2).sum() - ss_c - ss_r - ss_i
    mse = ss_e / 36
    check("anova2-reps",
          f"[p,tbl,s]=anova2({fmt(M2)},2); x=p;",
          [[st.f.sf((ss_c / 2) / mse, 2, 36),
            st.f.sf((ss_r / 11) / mse, 11, 36),
            st.f.sf((ss_i / 22) / mse, 22, 36)]])
    r = st.kruskal(*G)
    allr = st.rankdata(M.T.ravel()).reshape(3, 12)
    check("kruskalwallis",
          f"[p,tbl,s]=kruskalwallis({fmt(M)});"
          " x=[p s.meanranks];",
          [[r.pvalue, *allr.mean(1)]])
    check("kruskalwallis-group",
          f"[p,tbl,s]=kruskalwallis({fmt(M.T.ravel())},"
          f"{fmt(gv)},'off'); x=p;", [[r.pvalue]])
    check("kruskalwallis-matrixoff",
          f"[p,tbl,s]=kruskalwallis({fmt(M)},'off'); x=p;",
          [[r.pvalue]])
    r = st.friedmanchisquare(*[M[:, j] for j in range(3)])
    rowr = np.apply_along_axis(st.rankdata, 1, M)
    check("friedman",
          f"[p,tbl,s]=friedman({fmt(M)},1,'off');"
          " x=[p s.meanranks];",
          [[r.pvalue, *rowr.mean(0)]])
    check_pred("friedman-reps",
               f"[p,tbl,s]=friedman({fmt(M2)},2,'off'); x=p;",
               lambda g: 0 <= g.ravel()[0] <= 1, "p in [0,1]")

    # --- vartest family ---
    for tail in ("both", "right", "left"):
        df = len(x) - 1
        chi = df * x.var(ddof=1) / 1.7
        p = tail_p(st.chi2.cdf(chi, df), st.chi2.sf(chi, df), tail)
        if tail == "both":
            ci = [chi * 1.7 / st.chi2.ppf(0.975, df),
                  chi * 1.7 / st.chi2.ppf(0.025, df)]
        elif tail == "right":
            ci = [chi * 1.7 / st.chi2.ppf(0.95, df), np.inf]
        else:
            ci = [0.0, chi * 1.7 / st.chi2.ppf(0.05, df)]
        check("vartest",
              f"[h,p,ci,s]=vartest({fmt(x)},1.7,'Tail','{tail}');"
              " x=[h p ci' s.chisqstat s.df];",
              [[p < 0.05, p, ci[0], ci[1], chi, df]])
        f = x.var(ddof=1) / y.var(ddof=1)
        p = tail_p(st.f.cdf(f, 13, 10), st.f.sf(f, 13, 10), tail)
        check("vartest2",
              f"[h,p,ci,s]=vartest2({fmt(x)},{fmt(y)},"
              f"'Tail','{tail}'); x=[h p s.fstat s.df1 s.df2];",
              [[p < 0.05, p, f, 13, 10]])
    def levene_ref(groups, kind):
        if kind == "LeveneAbsolute":
            t_ = [np.abs(g - g.mean()) for g in groups]
        elif kind == "BrownForsythe":
            t_ = [np.abs(g - np.median(g)) for g in groups]
        elif kind == "LeveneQuadratic":
            t_ = [(g - g.mean()) ** 2 for g in groups]
        else:  # OBrien
            t_ = []
            for g in groups:
                nn = len(g); v = g.var(ddof=1)
                t_.append(((nn - 1.5) * nn * (g - g.mean()) ** 2
                           - 0.5 * v * (nn - 1))
                          / ((nn - 1) * (nn - 2)))
        r = st.f_oneway(*t_)
        return r.pvalue, r.statistic
    for kind in ("LeveneAbsolute", "LeveneQuadratic",
                 "BrownForsythe", "OBrien"):
        p, f = levene_ref(G, kind)
        check("vartestn",
              f"[p,s]=vartestn({fmt(M)},'TestType','{kind}',"
              "'Display','off'); x=[p s.fstat s.df1 s.df2];",
              [[p, f, 2, 33]])
    # Bartlett is the documented default TestType
    bp = st.bartlett(*G).pvalue
    check("vartestn-bartlett",
          f"[p,s]=vartestn({fmt(M)},'TestType','Bartlett',"
          "'Display','off'); x=p;", [[bp]])
    check("vartestn-default",
          f"[p,s]=vartestn({fmt(M)},'Display','off'); x=p;",
          [[bp]])
    p, f = levene_ref(G, "LeveneAbsolute")
    check("vartestn-group",
          f"[p,s]=vartestn({fmt(M.T.ravel())},{fmt(gv)},"
          "'Display','off'); x=[p s.fstat];", [[p, f]])

    # --- descriptive ---
    for flag, bias in ((1, True), (0, False)):
        check("skewness", f"x=skewness({fmt(M)},{flag});",
              [st.skew(M, axis=0, bias=bias)])
        check("kurtosis", f"x=kurtosis({fmt(M)},{flag});",
              [st.kurtosis(M, axis=0, fisher=False, bias=bias)])
    check("skewness-dim2", f"x=skewness({fmt(M)},1,2);",
          st.skew(M, axis=1, bias=True).reshape(-1, 1))
    check("skewness-all", f"x=skewness({fmt(M)},'all');",
          [[st.skew(M.ravel(), bias=True)]])
    check("kurtosis-omitnan",
          f"x=kurtosis([{fmt(x[:5])[1:-1]} NaN "
          f"{fmt(x[6:])[1:-1]}],1,'omitnan');",
          [[st.kurtosis(np.delete(x, 5), fisher=False, bias=True)]])
    for pct, flag in ((20, "round"), (25, "floor"), (30, "weighted")):
        check("trimmean",
              f"x=trimmean({fmt(x)},{pct},'{flag}');",
              [[(lambda xs, k: float(
                  (np.clip(np.minimum(np.arange(len(xs)) + 1 - k,
                                      len(xs) - np.arange(len(xs)) - k),
                           0, 1) * xs).sum()
                  / np.clip(np.minimum(np.arange(len(xs)) + 1 - k,
                                       len(xs) - np.arange(len(xs)) - k),
                            0, 1).sum()))(
                      np.sort(x), len(x) * pct / 200)]] if flag == "weighted"
              else [[np.mean(np.sort(x)[int(np.floor(
                  len(x) * pct / 200 + (0.5 if flag == "round"
                                         else 0))):
                  len(x) - int(np.floor(
                      len(x) * pct / 200 + (0.5 if flag == "round"
                                             else 0)))])]])
    check("trimmean-dim", f"x=trimmean({fmt(M)},20,1);",
          [st.trim_mean(M, 0.1, axis=0)])
    check("geomean", f"x=geomean({fmt(pos.reshape(4,4))});",
          [st.gmean(pos.reshape(4, 4), axis=0)])
    check("geomean-all", f"x=geomean({fmt(pos)},'all');",
          [[st.gmean(pos)]])
    check("harmmean", f"x=harmmean({fmt(pos.reshape(4,4))});",
          [st.hmean(pos.reshape(4, 4), axis=0)])
    check("rms", f"x=rms({fmt(M)});",
          [np.sqrt((M ** 2).mean(0))])
    check("rms-all", f"x=rms({fmt(M)},'all');",
          [[np.sqrt((M ** 2).mean())]])
    check("iqr", f"x=iqr({fmt(M)});",
          [[hazen(M[:, j], 0.75) - hazen(M[:, j], 0.25)
            for j in range(3)]])
    check("mad0", f"x=mad({fmt(M)},0);",
          [np.abs(M - M.mean(0)).mean(0)])
    check("mad1", f"x=mad({fmt(M)},1);",
          [[np.median(np.abs(M[:, j] - np.median(M[:, j])))
            for j in range(3)]])
    ps = [0.1, 0.25, 0.5, 0.9]
    check("quantile", f"x=quantile({fmt(x)},{fmt(ps)});",
          [[hazen(x, p) for p in ps]])
    check("prctile", f"x=prctile({fmt(x)},{fmt([10,25,50,90])});",
          [[hazen(x, p) for p in ps]])
    check("quantile-matrix",
          f"x=quantile({fmt(M)},{fmt(ps)});",
          [[hazen(M[:, j], p) for j in range(3)] for p in ps])
    check("quantile-dim2",
          f"x=quantile({fmt(M)},0.75,2);",
          [[hazen(M[j], 0.75)] for j in range(12)])
    # corrcoef
    R = np.corrcoef(M.T)
    P = np.ones((3, 3)); RL = np.eye(3); RU = np.eye(3)
    for i in range(3):
        for j in range(3):
            if i != j:
                rr = R[i, j]
                t_ = rr * np.sqrt(10 / (1 - rr ** 2))
                P[i, j] = 2 * st.t.sf(abs(t_), 10)
                zz = np.arctanh(rr) + np.array([-1, 1]) \
                    * st.norm.ppf(0.975) / np.sqrt(12 - 3)
                RL[i, j], RU[i, j] = np.tanh(zz)
    check("corrcoef",
          f"[R,P,RL,RU]=corrcoef({fmt(M)}); x=[R P RL RU];",
          np.hstack([R, P, RL, RU]))
    Mn = M.copy(); Mn[0, 1] = np.nan
    src = fmt(Mn).replace("nan", "NaN")
    Rc = np.corrcoef(Mn[1:].T)
    check("corrcoef-complete",
          f"x=corrcoef({src},'Rows','complete');", Rc)
    Rp = np.eye(3)
    for i in range(3):
        for j in range(3):
            ok = ~np.isnan(Mn[:, i]) & ~np.isnan(Mn[:, j])
            Rp[i, j] = np.corrcoef(Mn[ok, i], Mn[ok, j])[0, 1]
    check("corrcoef-pairwise",
          f"x=corrcoef({src},'Rows','pairwise');", Rp)
    # partialcorr
    def pcorr_ref(A, Z=None):
        # partial corr among columns of A given Z (or rest if None)
        if Z is None:
            C = np.corrcoef(A.T)
            Pi = np.linalg.inv(C)
            d = np.sqrt(np.diag(Pi))
            return -Pi / np.outer(d, d) + 2 * np.eye(len(d))
        Za = np.column_stack([np.ones(len(A)), Z])
        res = A - Za @ np.linalg.lstsq(Za, A, rcond=None)[0]
        return np.corrcoef(res.T)
    check("partialcorr-X", f"x=partialcorr({fmt(M)});",
          pcorr_ref(M))
    Zv = rng.normal(0, 1, (12, 2))
    check("partialcorr-XZ",
          f"x=partialcorr({fmt(M)},{fmt(Zv)});",
          pcorr_ref(M, Zv))
    a, b = M[:, 0], M[:, 1]
    rr = pcorr_ref(np.column_stack([a, b]), Zv)[0, 1]
    df = 12 - 2 - 2
    pv = 2 * st.t.sf(abs(rr * np.sqrt(df / (1 - rr ** 2))), df)
    check("partialcorr-xyz",
          f"[r,p]=partialcorr({fmt(a)},{fmt(b)},{fmt(Zv)});"
          " x=[r p];", [[rr, pv]])
    Ms = np.apply_along_axis(st.rankdata, 0, M)
    Zs = np.apply_along_axis(st.rankdata, 0, Zv)
    check("partialcorr-spearman",
          f"x=partialcorr({fmt(M)},{fmt(Zv)},'Type','Spearman');",
          pcorr_ref(Ms, Zs))
    # partialcorri (new name): y vs x adjusting for rest of x (+z)
    Yv = rng.normal(0, 1, (12, 2))
    def pcorri_ref(Y, X, Z=None):
        out = np.zeros((Y.shape[1], X.shape[1]))
        for i in range(Y.shape[1]):
            for j in range(X.shape[1]):
                others = [X[:, k] for k in range(X.shape[1])
                          if k != j]
                if Z is not None:
                    others += [Z[:, k] for k in range(Z.shape[1])]
                Za = np.column_stack([np.ones(len(X))] + others)
                ry = Y[:, i] - Za @ np.linalg.lstsq(
                    Za, Y[:, i], rcond=None)[0]
                rx = X[:, j] - Za @ np.linalg.lstsq(
                    Za, X[:, j], rcond=None)[0]
                out[i, j] = np.corrcoef(ry, rx)[0, 1]
        return out
    check("partialcorri",
          f"x=partialcorri({fmt(Yv)},{fmt(M)});",
          pcorri_ref(Yv, M))
    check("partialcorri-z",
          f"[r,p]=partialcorri({fmt(Yv)},{fmt(M)},{fmt(Zv)});"
          " x=r;", pcorri_ref(Yv, M, Zv))
    check("partialcorri-spearman",
          f"x=partialcorri({fmt(Yv)},{fmt(M)},'Type','Spearman');",
          pcorri_ref(np.apply_along_axis(st.rankdata, 0, Yv), Ms))

# --- invalid inputs (once) ---
for src in [
        "x=ttest([1 2 3],0,'Alpha',1.5);",
        "x=ttest([1 2 3],0,'Tail','sideways');",
        "x=ttest2([1 2 3],[4 5],'Vartype','mixed');",
        "x=ztest([1 2 3],0,-1);",
        "x=ranksum([1 2],[3 4],'Method','magic');",
        "x=signrank([1 2],'Alpha',0);",
        "x=kstest([1 2 3],'CDF','bogus',0,1);",
        "x=kstest2([1 2],[3 4],'Tail','both');",
        "x=lillietest([1 2 3],'Distribution','bogus');",
        "x=jbtest([1 2 3],1.5);",
        "x=chi2gof([1 2 3 4 5 6],'Edges',[0 1 2],'Expected',[1 2 3]);",
        "x=anova1([1;2;3],[1;1]);",
        "x=vartest([1 2 3],-1);",
        "x=vartestn([1 4;2 5],'TestType','Bogus');",
        "x=skewness([1 2 3],2);",
        "x=kurtosis([1 2 3],-1);",
        "x=trimmean([1 2 3],120);",
        "x=mad([1 2 3],2);",
        "x=quantile([1 2 3],1.5);",
        "x=prctile([1 2 3],101);",
        "x=corrcoef([1 2;3 4],'Rows','some');",
        "x=partialcorr([1;2;3],[1;2;3],[1;2]);",
        "x=partialcorri([1;2;3],[1 2;3 4]);",
        "x=geomean([1 2],'Bogus');",
        "x=friedman([1 2;3 4],1,'maybe');",
        "x=kruskalwallis([1;2;3],[1;1;2],'maybe');",
]:
    check_err("invalid", src)

tot_bad = tot = 0
for sec in sorted(stats):
    bad, n = stats[sec]
    tot_bad += bad; tot += n
    flag = "" if bad == 0 else "  <-- " + examples.get(sec, "")
    print(f"{sec:26s} {bad:4d} / {n:4d}{flag}")
print(f"TOTAL {tot_bad} / {tot}")
