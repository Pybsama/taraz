#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 342 Lane 2 scratch: probability-distribution family, pass 2.

fuzz274 covered pdf/cdf/inv of the registered families, *stat and
*like.  This pass targets uncovered ground: the rice / nakagami /
logistic / tlocationscale families (absent entirely), generic
pdf/cdf/icdf/random name forms, chi2rnd/unifit/geofit/gplike/mnstat,
fit name-value forms, rnd size/array forms, multinomial matrix
forms and discrete edge cases.  Reference: scipy.stats + documented
MathWorks contract.  Element-counted; shape error or EvalError on a
valid call counts every reference element as mismatch.
"""
import os
import sys

import numpy as np
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mr  # noqa: E402

SEEDS = [342342, 2718, 42]
results = {}


def sec(name, elems, mism):
    e, m = results.get(name, (0, 0))
    results[name] = (e + elems, m + mism)


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    if a.ndim == 1:
        return "[" + " ".join(repr(float(v)) for v in a) + "]"
    return "[" + ";".join(" ".join(repr(float(v)) for v in r)
                           for r in a) + "]"


def run(src):
    return mr.run_source(src).env


def cmp(name, src, ref, var="x", rtol=1e-8, atol=1e-10):
    ref = np.asarray(ref, dtype=float)
    if ref.ndim == 1:
        ref = ref.reshape(1, -1)  # MATLAB row convention
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception:
        sec(name, ref.size, ref.size)
        return
    if got.shape != ref.shape:
        sec(name, ref.size, ref.size)
        return
    bad = ~np.isclose(got, ref, rtol=rtol, atol=atol, equal_nan=True)
    # inf sign agreement
    bad |= np.isinf(ref) & (got != ref)
    sec(name, ref.size, int(bad.sum()))


def cmp2(name, src, ref1, ref2):
    cmp(name, src, ref1, "x")
    cmp(name, src, ref2, "y")


def expect_err(name, src):
    try:
        run(src)
        sec(name, 1, 1)
    except mr.EvalError:
        sec(name, 1, 0)
    except Exception:
        sec(name, 1, 1)


def rnd_check(name, call, lo=-np.inf, hi=np.inf, shape=(2, 3)):
    """shape+support elements, plus seeded reproducibility."""
    try:
        r1 = np.asarray(run(f"rng(11); x={call};")["x"], dtype=float)
        r2 = np.asarray(run(f"rng(11); x={call};")["x"], dtype=float)
    except Exception:
        sec(name, 2 * int(np.prod(shape)), 2 * int(np.prod(shape)))
        return
    n = int(np.prod(shape))
    if r1.shape != shape:
        sec(name, 2 * n, 2 * n)
        return
    bad = int(((r1 < lo) | (r1 > hi) | ~np.isfinite(r1)).sum())
    bad += int((r1 != r2).sum())
    sec(name, 2 * n, bad)


# scipy counterparts of the four absent families
def dists(rng):
    s, sg = rng.uniform(0.2, 3), rng.uniform(0.4, 2.5)
    mu_n, om = rng.uniform(0.4, 4), rng.uniform(0.5, 5)
    mu_l, sg_l = rng.uniform(-2, 2), rng.uniform(0.3, 2)
    mu_t, sg_t, nu = rng.uniform(-1, 1), rng.uniform(0.4, 2), \
        rng.uniform(2.5, 12)
    return {
        "rice": (f"{s!r},{sg!r}", st.rice(s / sg, scale=sg), (s, sg)),
        "nakagami": (f"{mu_n!r},{om!r}",
                     st.nakagami(mu_n, scale=np.sqrt(om)), (mu_n, om)),
        "logistic": (f"{mu_l!r},{sg_l!r}",
                     st.logistic(mu_l, sg_l), (mu_l, sg_l)),
        "tlocationscale": (f"{mu_t!r},{sg_t!r},{nu!r}",
                           st.t(nu, mu_t, sg_t), (mu_t, sg_t, nu)),
    }


def fisher_avar(dist, par, make, n):
    """Independent quantile-grid quadrature (finer grid and larger
    difference step than the implementation) of E[score score'].
    x-space trapezoid was tried first and is inaccurate for the
    heavy-tailed gp/tlocationscale cases; the fine grid here was
    cross-checked against the analytic logistic Fisher matrix."""
    N = 400001
    u = (np.arange(N) + 0.5) / N
    xq = dist.ppf(u)
    xq = xq[np.isfinite(xq)]
    m = len(par)
    scores = np.zeros((len(xq), m))
    for i in range(m):
        h = 1e-5 * max(1.0, abs(par[i]))
        pp, pm = list(par), list(par)
        pp[i] += h
        pm[i] -= h
        scores[:, i] = (make(pp).logpdf(xq)
                        - make(pm).logpdf(xq)) / (2 * h)
    scores = np.where(np.isfinite(scores), scores, 0.0)
    info = n * (scores.T @ scores) / N
    return np.linalg.inv(info)


def one_seed(seed):
    rng = np.random.default_rng(seed)
    D = dists(rng)
    p = np.linspace(0.02, 0.98, 20)

    # ---- absent families: pdf/cdf/upper/inv/stat/like/fit/rnd
    for fam, (par_s, dist, par) in D.items():
        x = dist.ppf(p)
        cmp(f"{fam}pdf", f"x={fam}pdf({fmt(x)},{par_s});", dist.pdf(x))
        cmp(f"{fam}cdf", f"x={fam}cdf({fmt(x)},{par_s});", dist.cdf(x))
        cmp(f"{fam}cdf-upper",
            f"x={fam}cdf({fmt(x)},{par_s},'upper');", dist.sf(x))
        cmp(f"{fam}inv", f"x={fam}inv({fmt(p)},{par_s});", dist.ppf(p),
            rtol=1e-7)
        # stat with array params (broadcast, 20 each)
        reps = [np.full(20, v) * rng.uniform(0.6, 1.6, 20) for v in par]
        if fam == "tlocationscale":
            reps[2] = rng.uniform(0.5, 12, 20)  # undefined moments too
        src = "[x,y]=" + fam + "stat(" + ",".join(fmt(r) for r in reps) \
            + ");"
        ms, vs = [], []
        for i in range(20):
            pp = [r[i] for r in reps]
            d = {"rice": lambda q: st.rice(q[0] / q[1], scale=q[1]),
                 "nakagami": lambda q: st.nakagami(
                     q[0], scale=np.sqrt(q[1])),
                 "logistic": lambda q: st.logistic(q[0], q[1]),
                 "tlocationscale": lambda q: st.t(q[2], q[0], q[1]),
                 }[fam](pp)
            m_, v_ = d.stats()
            if fam == "tlocationscale":  # MathWorks: NaN if undefined
                if pp[2] <= 1:
                    m_ = np.nan
                if pp[2] <= 2:
                    v_ = np.nan
            ms.append(m_)
            vs.append(v_)
        cmp2(f"{fam}stat", src, ms, vs)
        # like: nll exact, avar vs independent Fisher quadrature
        data = dist.rvs(60, random_state=rng)
        src = f"[x,y]={fam}like([{par_s.replace(',', ' ')}],{fmt(data)});"
        cmp(f"{fam}like-nll", src, [[-dist.logpdf(data).sum()]])
        make = {"rice": lambda q: st.rice(q[0] / q[1], scale=q[1]),
                "nakagami": lambda q: st.nakagami(
                    q[0], scale=np.sqrt(q[1])),
                "logistic": lambda q: st.logistic(q[0], q[1]),
                "tlocationscale": lambda q: st.t(q[2], q[0], q[1]),
                }[fam]
        if fam == "nakagami":
            from scipy.special import polygamma
            av = np.diag([1 / (60 * (polygamma(1, par[0])
                                     - 1 / par[0])),
                          par[1] ** 2 / (60 * par[0])])
        elif fam == "logistic":
            av = np.diag([3 * par[1] ** 2 / 60,
                          9 * par[1] ** 2 / ((np.pi ** 2 + 3) * 60)])
        else:
            av = fisher_avar(dist, list(par), make, 60)
        cmp(f"{fam}like-avar", src, av, var="y", rtol=2e-3, atol=2e-6)
        # fit recovery vs scipy MLE on the same sample
        big = dist.rvs(500, random_state=rng)
        if fam == "rice":
            b, _, sc = st.rice.fit(big, floc=0)
            ref = [b * sc, sc]
        elif fam == "nakagami":
            nu_, _, sc = st.nakagami.fit(big, floc=0)
            ref = [nu_, sc ** 2]
        elif fam == "logistic":
            ref = list(st.logistic.fit(big))
        else:
            df_, loc_, sc_ = st.t.fit(big)
            ref = [loc_, sc_, df_]
        cmp(f"{fam}fit", f"x={fam}fit({fmt(big)});", [ref], rtol=2e-2,
            atol=1e-3)
        lo = 0.0 if fam in ("rice", "nakagami") else -np.inf
        rnd_check(f"{fam}rnd", f"{fam}rnd({par_s},2,3)", lo=lo)

    # ---- generic pdf/cdf/icdf/random name forms
    gen = [
        ("Normal", "0.5,2", st.norm(0.5, 2)),
        ("Exponential", "2", st.expon(scale=2)),
        ("Gamma", "3,1.5", st.gamma(3, scale=1.5)),
        ("Beta", "2,5", st.beta(2, 5)),
        ("Weibull", "2,1.5", st.weibull_min(1.5, scale=2)),
        ("Lognormal", "0.5,0.8", st.lognorm(0.8, scale=np.exp(0.5))),
        ("Poisson", "3", st.poisson(3)),
        ("Binomial", "10,0.4", st.binom(10, 0.4)),
        ("Uniform", "1,4", st.uniform(1, 3)),
        ("Rayleigh", "2", st.rayleigh(scale=2)),
        ("ExtremeValue", "1,2", st.gumbel_l(1, 2)),
        ("Logistic", "0,1.5", st.logistic(0, 1.5)),
        ("Rician", "2,1", st.rice(2, scale=1)),
        ("Nakagami", "2,3", st.nakagami(2, scale=np.sqrt(3))),
        ("tLocationScale", "0,1,5", st.t(5)),
        ("Geometric", "0.3", st.nbinom(1, 0.3)),  # MW counts failures
        ("NegativeBinomial", "5,0.5", st.nbinom(5, 0.5)),
        ("GeneralizedPareto", "0.2,2,1",
         st.genpareto(0.2, loc=1, scale=2)),
        ("GeneralizedExtremeValue", "0.1,2,1",
         st.genextreme(-0.1, loc=1, scale=2)),
    ]
    pg = np.linspace(0.05, 0.95, 10)
    for nm, par_s, dist in gen:
        x = dist.ppf(pg)
        is_disc = nm in ("Poisson", "Binomial", "Geometric",
                         "NegativeBinomial")
        ref_pdf = dist.pmf(x) if is_disc else dist.pdf(x)
        cmp("generic-pdf", f"x=pdf('{nm}',{fmt(x)},{par_s});", ref_pdf)
        cmp("generic-cdf", f"x=cdf('{nm}',{fmt(x)},{par_s});",
            dist.cdf(x))
        cmp("generic-cdf-upper",
            f"x=cdf('{nm}',{fmt(x)},{par_s},'upper');", dist.sf(x))
        cmp("generic-icdf", f"x=icdf('{nm}',{fmt(pg)},{par_s});",
            dist.ppf(pg), rtol=1e-7)
        rnd_check("generic-random", f"random('{nm}',{par_s},2,3)",
                  lo=0 if nm in ("Poisson", "Binomial", "Geometric",
                                 "NegativeBinomial", "Rician",
                                 "Nakagami", "Rayleigh", "Exponential",
                                 "Gamma", "Beta", "Weibull", "Lognormal")
                  else -np.inf)

    # ---- missing misc names
    rnd_check("chi2rnd", "chi2rnd(5,2,3)", lo=0)
    data = rng.uniform(1, 4, 80)
    cmp2("unifit", f"[x,y]=unifit({fmt(data)});",
         [[data.min()]], [[data.max()]])
    try:
        e = run(f"[x,y,z,w]=unifit({fmt(data)},0.05);")
        aci = np.asarray(e["z"], float).ravel()
        bci = np.asarray(e["w"], float).ravel()
        bad = int(aci.size != 2) + int(bci.size != 2)
        if aci.size == 2 and bci.size == 2:
            bad += int(not (aci[0] <= data.min() <= aci[1]))
            bad += int(not (bci[0] <= data.max() <= bci[1]))
        sec("unifit-ci", 4, bad)
    except Exception:
        sec("unifit-ci", 4, 4)
    gdata = st.geom(0.3).rvs(400, random_state=rng) - 1
    phat = 1.0 / (1.0 + gdata.mean())
    cmp("geofit", f"x=geofit({fmt(gdata)});", [[phat]], rtol=1e-9)
    gpdata = st.genpareto(0.2, loc=1, scale=2).rvs(60,
                                                    random_state=rng)
    dgp = st.genpareto(0.2, loc=1, scale=2)
    src = f"[x,y]=gplike([0.2 2 1],{fmt(gpdata)});"
    cmp("gplike-nll", src, [[-dgp.logpdf(gpdata).sum()]])
    av = fisher_avar(dgp, [0.2, 2, 1],
                     lambda q: st.genpareto(q[0], loc=q[2], scale=q[1]),
                     60)
    cmp("gplike-avar", src, av, var="y", rtol=2e-3, atol=2e-6)
    pr = np.array([0.2, 0.3, 0.5])
    cmp2("mnstat", " [x,y]=mnstat(10,[0.2 0.3 0.5]);".strip(),
         [10 * pr], [10 * pr * (1 - pr)])

    # ---- fit name-value forms (documented) vs positional contract
    sdata = rng.normal(2, 1.5, 60)
    for fn, dd in [("normfit", sdata), ("expfit", np.abs(sdata)),
                   ("wblfit", np.abs(sdata) + 0.1),
                   ("gamfit", np.abs(sdata) + 0.1),
                   ("lognfit", np.abs(sdata) + 0.1),
                   ("betafit", rng.uniform(0.05, 0.95, 60)),
                   ("evfit", sdata), ("raylfit", np.abs(sdata))]:
        # reference: positional-alpha form in Taraz itself (form
        # equivalence is the documented contract under test)
        try:
            ref = run(f"[x,y,z]={fn}({fmt(dd)},0.1);")
            refv = [np.asarray(ref[k], float) for k in "xyz"]
        except Exception:
            refv = None
        if refv is None:
            sec("fit-alpha-namevalue", 3, 3)
            continue
        src = f"[x,y,z]={fn}({fmt(dd)},'Alpha',0.1);"
        for k, rv in zip("xyz", refv):
            cmp("fit-alpha-namevalue", src, rv, var=k, rtol=1e-9)
    # censoring / frequency name-values vs scipy numeric MLE
    from scipy.optimize import minimize
    cens = (sdata > 3).astype(float)
    obs = np.where(cens > 0, 3.0, sdata)

    def nll_norm(q):
        mu, sg = q
        if sg <= 0:
            return 1e18
        d = st.norm(mu, sg)
        return -np.sum(np.where(cens > 0, d.logsf(obs),
                                d.logpdf(obs)))
    sol = minimize(nll_norm, [sdata.mean(), sdata.std()],
                   method="Nelder-Mead")
    cmp("fit-censoring-namevalue",
        f"x=normfit({fmt(obs)},'Censoring',{fmt(cens)});",
        [sol.x], rtol=1e-3, atol=1e-3)
    freq = rng.integers(1, 4, 60).astype(float)
    mu_w = np.average(sdata, weights=freq)
    sg_w = np.sqrt(np.average((sdata - mu_w) ** 2, weights=freq))
    cmp("fit-frequency-namevalue",
        f"x=normfit({fmt(sdata)},'Frequency',{fmt(freq)});",
        [[mu_w, sg_w]], rtol=1e-6)

    # ---- existing rnd: size + array-param forms
    for call, lo in [("betarnd(2,5,2,3)", 0), ("gamrnd(3,1.5,2,3)", 0),
                     ("wblrnd(2,1.5,2,3)", 0), ("evrnd(1,2,2,3)", -np.inf),
                     ("gevrnd(0.1,2,1,2,3)", -np.inf),
                     ("gprnd(0.2,2,1,2,3)", 1),
                     ("lognrnd(0.5,0.8,2,3)", 0), ("raylrnd(2,2,3)", 0),
                     ("nbinrnd(5,0.5,2,3)", 0), ("hygernd(20,5,4,2,3)", 0),
                     ("unidrnd(6,2,3)", 1), ("nctrnd(10,1.5,2,3)", -np.inf),
                     ("ncx2rnd(4,2,2,3)", 0), ("ncfrnd(3,20,2,2,3)", 0),
                     ("frnd(3,20,2,3)", 0), ("geornd(0.3,2,3)", 0),
                     ("poissrnd(3,2,3)", 0)]:
        hi = 1 if call.startswith("betarnd") else \
            4 if call.startswith("hygernd") else \
            6 if call.startswith("unidrnd") else np.inf
        rnd_check("rnd-existing", call, lo=lo, hi=hi)
    # array params, no size: shape follows params
    try:
        r = np.asarray(run("rng(5); x=normrnd([0 10;20 30],1);")["x"],
                       float)
        sec("rnd-arrayparam", 4, 0 if r.shape == (2, 2) else 4)
    except Exception:
        sec("rnd-arrayparam", 4, 4)

    # ---- multinomial forms
    X = np.array([[1, 2, 7], [3, 3, 4], [0, 5, 5]], float)
    ref = [st.multinomial(10, pr).pmf(row) for row in X]
    cmp("mnpdf-matrix", f"x=mnpdf({fmt(X)},[0.2 0.3 0.5]);",
        np.array(ref).reshape(-1, 1))
    try:
        r = np.asarray(run("rng(3); x=mnrnd(10,[0.2 0.3 0.5],4);")["x"],
                       float)
        bad = 0 if r.shape == (4, 3) else 12
        if r.shape == (4, 3):
            bad = int((r.sum(axis=1) != 10).sum()) * 3
        sec("mnrnd-rowsum", 12, bad)
    except Exception:
        sec("mnrnd-rowsum", 12, 12)

    # ---- discrete edges + upper tails (existing families)
    cmp("disc-edge", "x=binopdf([0.5 1.5],10,0.5);", [[0, 0]])
    cmp("disc-edge", "x=poissinv([0 1],3);", [[0, np.inf]])
    cmp("disc-edge", "x=geoinv([0 0.5 1],0.3);",
        [[0, 1, np.inf]])
    cmp("disc-edge", "x=hygeinv([0 0.5 1],20,5,4);",
        [[0, 1, 4]])
    cmp("disc-edge", "x=unidinv([0 0.5 1],6);",
        [[1, 3, 6]])
    cmp("disc-edge", "x=nbininv([0 0.5 1],5,0.5);",
        [[0, 4, np.inf]])
    cmp("disc-edge", "x=binoinv([0 0.5 1],10,0.4);",
        [[0, 4, 10]])

    # ---- broadcasting shape (existing) + defaults
    cmp("bcast-shape", "x=normpdf([0 1;2 3],0,[1 2]);",
        st.norm(0, [[1, 2], [1, 2]]).pdf([[0, 1], [2, 3]]))
    cmp("bcast-shape", "x=betapdf(0.5,[1;2],[2 3]);",
        st.beta([[1, 1], [2, 2]], [[2, 3], [2, 3]]).pdf(0.5))
    cmp("defaults", "x=normpdf([0 1]);", [st.norm.pdf([0, 1])])
    cmp("defaults", "x=expinv(0.5);", [[st.expon.ppf(0.5)]])

    # ---- invalid: structural -> EvalError; param range -> NaN
    for src in ["x=pdf('Bogus',0,1);", "x=pdf('Normal',0);",
                "x=ricepdf('a',1,1);", "x=ricepdf(1,1);",
                "x=nakagamipdf(1,[1 2;3 4],[1 2 3]);",
                "x=mnstat(10,[0.5 0.6]);", "x=unifit([]);",
                "x=chi2rnd(5,-1,2);", "x=logisticfit('a');",
                "x=icdf('Normal',0.5,0,'x');",
                "x=random('Normal',0,1,-2);",
                "x=tlocationscalepdf(0,0,1);"]:
        expect_err("invalid-structural", src)
    for src in ["x=ricepdf(1,-1,1);", "x=ricepdf(1,1,0);",
                "x=nakagamipdf(1,0,1);", "x=nakagamicdf(1,1,-1);",
                "x=logisticpdf(0,0,-1);", "x=tlocationscalecdf(0,0,1,0);",
                "x=logisticinv(1.5,0,1);", "x=riceinv(-0.1,1,1);",
                "x=pdf('Normal',0,0,-1);", "x=cdf('Beta',0.5,-1,2);"]:
        cmp("invalid-param-nan", src, [[np.nan]])


if __name__ == "__main__":
    for s in SEEDS:
        one_seed(s)
    tot_e = sum(e for e, _ in results.values())
    tot_m = sum(m for _, m in results.values())
    for k in sorted(results):
        e, m = results[k]
        print(f"{k:28s} {m:6d} / {e}")
    print(f"TOTAL {tot_m} / {tot_e}")
