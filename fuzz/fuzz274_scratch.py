#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 274 Lane 2: distribution-family differential fuzz vs SciPy.

Families: pdf/cdf/inv for norm/logn/exp/gam/beta/chi2/t/f/ev/wbl/rayl/
unif/gev/gp/nct/ncx2/ncf/bino/poiss/geo/nbin/hyge/unid, plus missing
*stat/*like/trnd name probes and invalid-parameter contract probes
(MathWorks: out-of-range parameters give NaN, not an error).
GEV is called in MathWorks order (x,k,sigma,mu) for pdf/cdf and
(p,k,mu,sigma) for gevinv (documented quirk).
"""
import sys
import numpy as np
from scipy import stats as st
import mr

SEEDS = [274274, 2718, 42]
fails = []          # (seed, section, detail)
counts = {}         # section -> [cases, mismatches]

def lit(a):
    a = np.atleast_1d(np.asarray(a, dtype=float)).ravel()
    return "[" + " ".join(repr(float(v)) for v in a) + "]"

def call(src):
    try:
        return np.asarray(mr.run_source(src).env["x"], dtype=float).ravel(), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)

def check(seed, section, src, ref, rtol=1e-8, atol=1e-11):
    ref = np.atleast_1d(np.asarray(ref, dtype=float)).ravel()
    got, err = call(src)
    c = counts.setdefault(section, [0, 0])
    c[0] += len(ref)
    if err is not None:
        c[1] += len(ref)
        fails.append((seed, section, f"{src} -> ERROR {err} ref[:3]={ref[:3]}"))
        return
    if got.shape != ref.shape:
        c[1] += len(ref)
        fails.append((seed, section, f"{src} shape {got.shape} != {ref.shape}"))
        return
    bad = ~((np.isnan(got) & np.isnan(ref)) |
            (np.isinf(got) & np.isinf(ref) & (np.sign(got) == np.sign(ref))) |
            (np.abs(got - ref) <= atol + rtol * np.abs(ref)))
    n = int(bad.sum())
    if n:
        c[1] += n
        i = int(np.argmax(bad))
        fails.append((seed, section,
                      f"{src} [{n}/{len(ref)} bad] first i={i} got={got[i]!r} ref={ref[i]!r}"))

def run_seed(seed):
    rng = np.random.default_rng(seed)
    N = 60
    # ---- continuous, x drawn around support, params random
    mu = rng.normal(0, 2, N); sg = rng.uniform(0.2, 3, N)
    x = mu + sg * rng.normal(0, 1.5, N); p = rng.uniform(0.001, 0.999, N)
    check(seed, "normpdf", f"x=normpdf({lit(x)},{lit(mu)},{lit(sg)});", st.norm.pdf(x, mu, sg))
    check(seed, "normcdf", f"x=normcdf({lit(x)},{lit(mu)},{lit(sg)});", st.norm.cdf(x, mu, sg))
    check(seed, "normcdf-upper", f"x=normcdf({lit(x)},{lit(mu)},{lit(sg)},'upper');", st.norm.sf(x, mu, sg))
    check(seed, "norminv", f"x=norminv({lit(p)},{lit(mu)},{lit(sg)});", st.norm.ppf(p, mu, sg))
    check(seed, "lognpdf", f"x=lognpdf({lit(np.exp(x/2))},{lit(mu/2)},{lit(sg)});",
          st.lognorm.pdf(np.exp(x/2), sg, scale=np.exp(mu/2)))
    check(seed, "logncdf", f"x=logncdf({lit(np.exp(x/2))},{lit(mu/2)},{lit(sg)});",
          st.lognorm.cdf(np.exp(x/2), sg, scale=np.exp(mu/2)))
    check(seed, "logninv", f"x=logninv({lit(p)},{lit(mu/2)},{lit(sg)});",
          st.lognorm.ppf(p, sg, scale=np.exp(mu/2)))
    check(seed, "evpdf", f"x=evpdf({lit(x)},{lit(mu)},{lit(sg)});", st.gumbel_l.pdf(x, mu, sg))
    check(seed, "evcdf", f"x=evcdf({lit(x)},{lit(mu)},{lit(sg)});", st.gumbel_l.cdf(x, mu, sg))
    check(seed, "evinv", f"x=evinv({lit(p)},{lit(mu)},{lit(sg)});", st.gumbel_l.ppf(p, mu, sg))

    a = rng.uniform(0.3, 8, N); b = rng.uniform(0.3, 8, N)
    xb = rng.uniform(-0.1, 1.1, N); xp = rng.uniform(0, 12, N)
    check(seed, "betapdf", f"x=betapdf({lit(xb)},{lit(a)},{lit(b)});", st.beta.pdf(xb, a, b))
    check(seed, "betacdf", f"x=betacdf({lit(xb)},{lit(a)},{lit(b)});", st.beta.cdf(xb, a, b))
    check(seed, "betainv", f"x=betainv({lit(p)},{lit(a)},{lit(b)});", st.beta.ppf(p, a, b))
    check(seed, "gampdf", f"x=gampdf({lit(xp)},{lit(a)},{lit(b)});", st.gamma.pdf(xp, a, scale=b))
    check(seed, "gamcdf", f"x=gamcdf({lit(xp)},{lit(a)},{lit(b)});", st.gamma.cdf(xp, a, scale=b))
    check(seed, "gaminv", f"x=gaminv({lit(p)},{lit(a)},{lit(b)});", st.gamma.ppf(p, a, scale=b))
    check(seed, "exppdf", f"x=exppdf({lit(xp)},{lit(b)});", st.expon.pdf(xp, scale=b))
    check(seed, "expcdf", f"x=expcdf({lit(xp)},{lit(b)});", st.expon.cdf(xp, scale=b))
    check(seed, "expinv", f"x=expinv({lit(p)},{lit(b)});", st.expon.ppf(p, scale=b))
    check(seed, "wblpdf", f"x=wblpdf({lit(xp)},{lit(b)},{lit(a/2)});",
          st.weibull_min.pdf(xp, a/2, scale=b))
    check(seed, "wblcdf", f"x=wblcdf({lit(xp)},{lit(b)},{lit(a/2)});",
          st.weibull_min.cdf(xp, a/2, scale=b))
    check(seed, "wblinv", f"x=wblinv({lit(p)},{lit(b)},{lit(a/2)});",
          st.weibull_min.ppf(p, a/2, scale=b))
    check(seed, "raylpdf", f"x=raylpdf({lit(xp)},{lit(b)});", st.rayleigh.pdf(xp, scale=b))
    check(seed, "raylcdf", f"x=raylcdf({lit(xp)},{lit(b)});", st.rayleigh.cdf(xp, scale=b))
    check(seed, "raylinv", f"x=raylinv({lit(p)},{lit(b)});", st.rayleigh.ppf(p, scale=b))
    lo = rng.normal(0, 2, N); hi = lo + rng.uniform(0.2, 5, N)
    xu = lo + rng.uniform(-0.2, 1.2, N) * (hi - lo)
    check(seed, "unifpdf", f"x=unifpdf({lit(xu)},{lit(lo)},{lit(hi)});",
          st.uniform.pdf(xu, lo, hi - lo))
    check(seed, "unifcdf", f"x=unifcdf({lit(xu)},{lit(lo)},{lit(hi)});",
          st.uniform.cdf(xu, lo, hi - lo))
    check(seed, "unifinv", f"x=unifinv({lit(p)},{lit(lo)},{lit(hi)});",
          st.uniform.ppf(p, lo, hi - lo))

    nu = rng.uniform(0.5, 40, N); nu2 = rng.uniform(0.5, 40, N)
    check(seed, "chi2pdf", f"x=chi2pdf({lit(xp)},{lit(nu)});", st.chi2.pdf(xp, nu))
    check(seed, "chi2cdf", f"x=chi2cdf({lit(xp)},{lit(nu)});", st.chi2.cdf(xp, nu))
    check(seed, "chi2inv", f"x=chi2inv({lit(p)},{lit(nu)});", st.chi2.ppf(p, nu))
    check(seed, "tpdf", f"x=tpdf({lit(x)},{lit(nu)});", st.t.pdf(x, nu))
    check(seed, "tcdf", f"x=tcdf({lit(x)},{lit(nu)});", st.t.cdf(x, nu))
    check(seed, "tinv", f"x=tinv({lit(p)},{lit(nu)});", st.t.ppf(p, nu))
    check(seed, "fpdf", f"x=fpdf({lit(xp/3)},{lit(nu)},{lit(nu2)});", st.f.pdf(xp/3, nu, nu2))
    check(seed, "fcdf", f"x=fcdf({lit(xp/3)},{lit(nu)},{lit(nu2)});", st.f.cdf(xp/3, nu, nu2))
    check(seed, "finv", f"x=finv({lit(p)},{lit(nu)},{lit(nu2)});", st.f.ppf(p, nu, nu2))
    delta = rng.normal(0, 2, N); lam = rng.uniform(0, 10, N)
    check(seed, "nctpdf", f"x=nctpdf({lit(x)},{lit(nu)},{lit(delta)});", st.nct.pdf(x, nu, delta))
    check(seed, "nctcdf", f"x=nctcdf({lit(x)},{lit(nu)},{lit(delta)});", st.nct.cdf(x, nu, delta))
    check(seed, "nctinv", f"x=nctinv({lit(p)},{lit(nu)},{lit(delta)});", st.nct.ppf(p, nu, delta))
    check(seed, "ncx2pdf", f"x=ncx2pdf({lit(xp)},{lit(nu)},{lit(lam)});", st.ncx2.pdf(xp, nu, lam))
    check(seed, "ncx2cdf", f"x=ncx2cdf({lit(xp)},{lit(nu)},{lit(lam)});", st.ncx2.cdf(xp, nu, lam))
    check(seed, "ncx2inv", f"x=ncx2inv({lit(p)},{lit(nu)},{lit(lam)});", st.ncx2.ppf(p, nu, lam))
    check(seed, "ncfpdf", f"x=ncfpdf({lit(xp/3)},{lit(nu)},{lit(nu2)},{lit(lam)});",
          st.ncf.pdf(xp/3, nu, nu2, lam))
    check(seed, "ncfcdf", f"x=ncfcdf({lit(xp/3)},{lit(nu)},{lit(nu2)},{lit(lam)});",
          st.ncf.cdf(xp/3, nu, nu2, lam))
    check(seed, "ncfinv", f"x=ncfinv({lit(p)},{lit(nu)},{lit(nu2)},{lit(lam)});",
          st.ncf.ppf(p, nu, nu2, lam))

    k = rng.uniform(-0.45, 0.45, N)
    # scipy genextreme shape c = -k (MATLAB k); genpareto c = k
    check(seed, "gevpdf-MWorder", f"x=gevpdf({lit(x)},{lit(k)},{lit(sg)},{lit(mu)});",
          st.genextreme.pdf(x, -k, loc=mu, scale=sg))
    check(seed, "gevcdf-MWorder", f"x=gevcdf({lit(x)},{lit(k)},{lit(sg)},{lit(mu)});",
          st.genextreme.cdf(x, -k, loc=mu, scale=sg))
    check(seed, "gevinv-MWorder", f"x=gevinv({lit(p)},{lit(k)},{lit(mu)},{lit(sg)});",
          st.genextreme.ppf(p, -k, loc=mu, scale=sg))
    theta = rng.normal(0, 1, N)
    xg = theta + rng.uniform(0, 4, N)
    check(seed, "gppdf", f"x=gppdf({lit(xg)},{lit(k)},{lit(sg)},{lit(theta)});",
          st.genpareto.pdf(xg, k, loc=theta, scale=sg))
    check(seed, "gpcdf", f"x=gpcdf({lit(xg)},{lit(k)},{lit(sg)},{lit(theta)});",
          st.genpareto.cdf(xg, k, loc=theta, scale=sg))
    check(seed, "gpinv", f"x=gpinv({lit(p)},{lit(k)},{lit(sg)},{lit(theta)});",
          st.genpareto.ppf(p, k, loc=theta, scale=sg))

    # ---- discrete
    ntr = rng.integers(1, 60, N).astype(float); pr = rng.uniform(0.02, 0.98, N)
    kk = np.floor(rng.uniform(0, 1, N) * (ntr + 2))
    check(seed, "binopdf", f"x=binopdf({lit(kk)},{lit(ntr)},{lit(pr)});", st.binom.pmf(kk, ntr, pr))
    check(seed, "binocdf", f"x=binocdf({lit(kk)},{lit(ntr)},{lit(pr)});", st.binom.cdf(kk, ntr, pr))
    check(seed, "binoinv", f"x=binoinv({lit(p)},{lit(ntr)},{lit(pr)});", st.binom.ppf(p, ntr, pr))
    lamd = rng.uniform(0.05, 30, N); kd = rng.integers(0, 45, N).astype(float)
    check(seed, "poisspdf", f"x=poisspdf({lit(kd)},{lit(lamd)});", st.poisson.pmf(kd, lamd))
    check(seed, "poisscdf", f"x=poisscdf({lit(kd)},{lit(lamd)});", st.poisson.cdf(kd, lamd))
    check(seed, "poissinv", f"x=poissinv({lit(p)},{lit(lamd)});", st.poisson.ppf(p, lamd))
    check(seed, "geopdf", f"x=geopdf({lit(kd)},{lit(pr)});", st.geom.pmf(kd + 1, pr))
    check(seed, "geocdf", f"x=geocdf({lit(kd)},{lit(pr)});", st.geom.cdf(kd + 1, pr))
    check(seed, "geoinv", f"x=geoinv({lit(p)},{lit(pr)});", st.geom.ppf(p, pr) - 1)
    r_ = rng.integers(1, 30, N).astype(float)
    check(seed, "nbinpdf", f"x=nbinpdf({lit(kd)},{lit(r_)},{lit(pr)});", st.nbinom.pmf(kd, r_, pr))
    check(seed, "nbincdf", f"x=nbincdf({lit(kd)},{lit(r_)},{lit(pr)});", st.nbinom.cdf(kd, r_, pr))
    check(seed, "nbininv", f"x=nbininv({lit(p)},{lit(r_)},{lit(pr)});", st.nbinom.ppf(p, r_, pr))
    M = rng.integers(10, 100, N).astype(float)
    K = np.floor(rng.uniform(0.1, 0.9, N) * M)
    Nd = np.floor(rng.uniform(0.1, 0.9, N) * M)
    kh = np.floor(rng.uniform(0, 1, N) * (np.minimum(K, Nd) + 2))
    check(seed, "hygepdf", f"x=hygepdf({lit(kh)},{lit(M)},{lit(K)},{lit(Nd)});",
          st.hypergeom.pmf(kh, M, K, Nd))
    check(seed, "hygecdf", f"x=hygecdf({lit(kh)},{lit(M)},{lit(K)},{lit(Nd)});",
          st.hypergeom.cdf(kh, M, K, Nd))
    check(seed, "hygeinv", f"x=hygeinv({lit(p)},{lit(M)},{lit(K)},{lit(Nd)});",
          st.hypergeom.ppf(p, M, K, Nd))
    nn = rng.integers(1, 50, N).astype(float)
    ku = rng.integers(0, 55, N).astype(float)
    check(seed, "unidpdf", f"x=unidpdf({lit(ku)},{lit(nn)});", st.randint.pmf(ku, 1, nn + 1))
    check(seed, "unidcdf", f"x=unidcdf({lit(ku)},{lit(nn)});", st.randint.cdf(ku, 1, nn + 1))
    check(seed, "unidinv", f"x=unidinv({lit(p)},{lit(nn)});", st.randint.ppf(p, 1, nn + 1))

    # ---- invalid-parameter contract: MathWorks returns NaN
    bad_calls = [
        "x=normpdf(0,0,-1);", "x=normpdf(0,0,0);", "x=normcdf(0,0,-1);",
        "x=norminv(-0.1);", "x=norminv(1.1);", "x=norminv(0.5,0,-1);",
        "x=betapdf(0.5,-1,2);", "x=betainv(1.5,2,2);", "x=gampdf(1,-1,1);",
        "x=exppdf(1,-1);", "x=chi2pdf(1,-2);", "x=tpdf(0,-1);",
        "x=binopdf(1,10,1.5);", "x=binopdf(1,-3,0.5);", "x=poisspdf(1,-1);",
        "x=unifpdf(0.5,1,0);", "x=unifinv(1.2,0,1);", "x=wblpdf(1,-1,1);",
        "x=raylpdf(1,-1);", "x=geopdf(1,0);", "x=geopdf(1,1.5);",
        "x=hygepdf(1,10,20,3);", "x=lognpdf(1,0,-1);", "x=evpdf(0,0,-1);",
        "x=fpdf(1,-1,2);", "x=nbinpdf(1,-1,0.5);", "x=unidpdf(1,0);",
    ]
    for src in bad_calls:
        check(seed, "invalid-param-NaN", src, [np.nan])

    # ---- missing documented names (probe: defined?)
    missing = """betastat chi2stat evstat expstat fstat gamstat geostat gevstat
    gpstat hygestat lognstat nbinstat ncfstat nctstat ncx2stat normstat
    poisstat raylstat tstat unidstat unifstat weibstat wblstat
    betalike evlike explike gamlike gevlike lognlike nbinlike normlike
    wbllike weiblike trnd""".split()
    for name in missing:
        c = counts.setdefault("missing-names", [0, 0])
        c[0] += 1
        if name not in mr.BUILTINS:
            c[1] += 1
            fails.append((seed, "missing-names", f"{name} undefined"))

if __name__ == "__main__":
    for s in SEEDS:
        before = {k: list(v) for k, v in counts.items()}
        run_seed(s)
        tot = sum(v[0] for v in counts.values()) - sum(v[0] for v in before.values())
        bad = sum(v[1] for v in counts.values()) - sum(v[1] for v in before.values())
        print(f"seed {s}: {bad} mismatches / {tot} cases")
    print("\nper-section (all seeds): cases mismatches")
    for k in sorted(counts):
        print(f"  {k:22s} {counts[k][0]:6d} {counts[k][1]:6d}")
    print(f"\nTOTAL {sum(v[1] for v in counts.values())} / {sum(v[0] for v in counts.values())}")
    seen = set()
    print("\nfirst failure per section:")
    for seed, sec, detail in fails:
        if sec in seen:
            continue
        seen.add(sec)
        print(f"  [{sec}] seed={seed} {detail[:300]}")
    if "--all" in sys.argv:
        for seed, sec, detail in fails:
            print(f"FAIL [{sec}] seed={seed} {detail[:300]}")
