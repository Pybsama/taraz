#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 226 (Lane 2): special-functions differential fuzz --
gamma/gammaln/beta/betaln, gammainc/gammaincinv (lower/
upper/scaled), betainc/betaincinv (lower/upper), erf/erfc/
erfcx/erfi/erfinv/erfcinv, psi (digamma + polygamma),
besselj/y/i/k/h (scaled forms, negative and complex z),
airy (k=0..3, scaled), legendre (unnorm/sch/norm),
ellipke/ellipj, expint, factorial/nchoosek, plus shapes,
broadcasting, empties and the error contract.

Reference: SciPy (scipy.special; mpmath for complex
polygamma, which SciPy does not support) as the independent
implementation, with the documented MathWorks contract
(pages read 2026-12-24) where SciPy and MATLAB differ:
erfinv outside [-1,1] and erfcinv outside [0,2] return NaN
(not an error); besselh(nu,Z) defaults to kind 1;
gammainc scaled forms multiply by Gamma(a+1)*exp(x)/x^a;
legendre 'sch'/'norm' drop the Condon-Shortley phase and
scale by sqrt(2*(n-m)!/(n+m)!) (m>0; 1 for m=0) resp.
sqrt((n+1/2)*(n-m)!/(n+m)!); expint on the negative real
axis takes the -i*pi branch (E1(-x+i0) = -Ei(x)-i*pi); gammaln/betaln
on negative reals are log of the absolute value.
Complex beta/betaln/gammaln/polygamma are judged against
the complex analytic continuations (scipy loggamma/beta/
polygamma); MATLAB complex support for beta/gammaln is
probable but not page-verified -- those classes are kept
separate so the coordinator can downgrade them to an
EvalError contract if needed.  A raw Python exception
(TypeError etc.) leaking out of run_source is always a
mismatch: MATLAB either returns a value or raises its own
error, never a host-language crash.

Excluded as unverified: sign of exact zeros, ierr second
outputs beyond the overflow spot values, single/logical
class preservation, sparse/table/datetime inputs, option
case variants, nchoosek with vector k, dawson/sinint/
cosint/fresnelc/fresnels/ellipkinc/ellipeinc (present in
Taraz, not core MATLAB special functions).
"""
import math
import random
import sys
from collections import Counter

import numpy as np
from scipy import special as sp

import mpmath

import mr

MISM = []
CLASS_N = Counter()


def fmt(v):
    if isinstance(v, complex):
        return f"({v.real!r}+{v.imag!r}i)"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return repr(v)
    return str(v)


def close(got, want, tol=2e-9):
    got = complex(got)
    want = complex(want)
    for g, w in ((got.real, want.real), (got.imag, want.imag)):
        if math.isnan(w):
            if not math.isnan(g):
                return False
        elif math.isinf(w):
            if g != w:
                return False
        elif math.isnan(g) or math.isinf(g):
            return False
        elif abs(g - w) > tol * max(1.0, abs(w)):
            return False
    return True


def check(cls, src, want, var="x", tol=2e-9):
    """want: scalar or nested list matching var's shape."""
    CLASS_N[cls] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append((cls, src,
                     f"CRASH {type(e).__name__}: {e}"))
        return
    got = np.asarray(env[var])
    want_arr = np.asarray(want, dtype=complex)
    if want_arr.ndim == 0:
        want_arr = want_arr.reshape(1, 1)
    if got.shape != want_arr.shape:
        MISM.append((cls, src,
                     f"shape {got.shape} != {want_arr.shape}"))
        return
    for g, w in zip(got.ravel(), want_arr.ravel()):
        if not close(g, w, tol):
            MISM.append((cls, src, f"got {g} want {w}"))
            return


def expect_error(cls, src):
    CLASS_N[cls] += 1
    try:
        mr.run_source(src)
    except mr.EvalError:
        return
    except Exception as e:
        MISM.append((cls, src,
                     f"CRASH {type(e).__name__}: {e}"))
        return
    MISM.append((cls, src, "expected EvalError, succeeded"))


def scaled_gammainc(x, a, upper):
    """Gamma(a+1) e^x / x^a * P-or-Q(x,a), log-domain series
    (independent of the core's route)."""
    if x == 0:
        return 1.0 if not upper else math.inf
    # series for P when x < a+1, continued fraction via
    # scipy Q otherwise (Q not tiny there)
    if x < a + 1:
        term = 1.0 / a
        s = term
        n = 1
        while n < 10000:
            term *= x / (a + n)
            s += term
            if abs(term) < abs(s) * 1e-16:
                break
            n += 1
        # P = e^{-x} x^a / Gamma(a) * s
        # scaledlower = Gamma(a+1) e^x/x^a * P = a * s
        lower = a * s
        if not upper:
            return lower
        p = math.exp(-x + a * math.log(x)
                     - math.lgamma(a)) * s
        try:
            return (math.exp(math.lgamma(a + 1) + x
                             - a * math.log(x)) * (1.0 - p))
        except OverflowError:
            return math.inf
    q = sp.gammaincc(a, x)
    try:
        factor = math.exp(math.lgamma(a + 1) + x
                          - a * math.log(x))
    except OverflowError:
        factor = math.inf
    return factor * (q if upper else 1.0 - q)


def fuzz(seed):
    rng = random.Random(seed)
    U = rng.uniform
    ch = rng.choice

    # --- gamma / gammaln, real (incl. negative, poles) ---
    for _ in range(120):
        x = ch([U(-30, 30), U(0.01, 170), U(-5, -0.01),
                float(rng.randint(-5, 20)),
                ch([0.0, -1.0, -2.0, 0.5, -0.5, 171.0,
                    math.inf, math.nan])])
        check("gamma_real", f"x=gamma({fmt(x)});",
              sp.gamma(x))
        check("gammaln_real", f"x=gammaln({fmt(x)});",
              sp.gammaln(x))
    for _ in range(60):
        z = complex(U(-5, 5), U(-5, 5))
        check("gamma_complex", f"x=gamma({fmt(z)});",
              sp.gamma(z))
        check("gammaln_complex", f"x=gammaln({fmt(z)});",
              sp.loggamma(z))

    # --- beta / betaln ---
    for _ in range(100):
        a = ch([U(0.01, 50), U(-5, 5), float(rng.randint(0, 10))])
        b = ch([U(0.01, 50), U(-5, 5), float(rng.randint(0, 10))])
        check("beta_real", f"x=beta({fmt(a)},{fmt(b)});",
              sp.beta(a, b))
        check("betaln_real", f"x=betaln({fmt(a)},{fmt(b)});",
              sp.betaln(a, b))
    for _ in range(40):
        a = complex(U(0.1, 5), U(-3, 3))
        b = complex(U(0.1, 5), U(-3, 3))
        check("beta_complex", f"x=beta({fmt(a)},{fmt(b)});",
              np.exp(sp.loggamma(a) + sp.loggamma(b)
                     - sp.loggamma(a + b)))
        check("betaln_complex",
              f"x=betaln({fmt(a)},{fmt(b)});",
              sp.loggamma(a) + sp.loggamma(b)
              - sp.loggamma(a + b))

    # --- gammainc / gammaincinv ---
    for _ in range(120):
        x = ch([U(0, 30), U(0, 0.01), U(30, 300), 0.0])
        a = ch([U(0.01, 30), U(0.01, 0.5), U(30, 200)])
        check("gammainc_lower",
              f"x=gammainc({fmt(x)},{fmt(a)});",
              sp.gammainc(a, x))
        check("gammainc_upper",
              f"x=gammainc({fmt(x)},{fmt(a)},'upper');",
              sp.gammaincc(a, x))
        check("gammainc_scaledlower",
              f"x=gammainc({fmt(x)},{fmt(a)},'scaledlower');",
              scaled_gammainc(x, a, False))
        check("gammainc_scaledupper",
              f"x=gammainc({fmt(x)},{fmt(a)},'scaledupper');",
              scaled_gammainc(x, a, True), tol=1e-7)
    for _ in range(80):
        y = ch([U(0, 1), 0.0, 1.0, U(0, 1e-6), 1 - U(0, 1e-6)])
        a = ch([U(0.05, 30), U(30, 200)])
        check("gammaincinv_lower",
              f"x=gammaincinv({fmt(y)},{fmt(a)});",
              sp.gammaincinv(a, y), tol=1e-7)
        check("gammaincinv_upper",
              f"x=gammaincinv({fmt(y)},{fmt(a)},'upper');",
              sp.gammainccinv(a, y), tol=1e-7)

    # --- betainc / betaincinv ---
    for _ in range(100):
        x = ch([U(0, 1), 0.0, 1.0])
        a = U(0.05, 50)
        b = U(0.05, 50)
        check("betainc_lower",
              f"x=betainc({fmt(x)},{fmt(a)},{fmt(b)});",
              sp.betainc(a, b, x))
        check("betainc_upper",
              f"x=betainc({fmt(x)},{fmt(a)},{fmt(b)},'upper');",
              sp.betainc(b, a, 1.0 - x))
    for _ in range(60):
        y = ch([U(0, 1), 0.0, 1.0])
        a = U(0.05, 50)
        b = U(0.05, 50)
        check("betaincinv_lower",
              f"x=betaincinv({fmt(y)},{fmt(a)},{fmt(b)});",
              sp.betaincinv(a, b, y), tol=1e-7)
        check("betaincinv_upper",
              f"x=betaincinv({fmt(y)},{fmt(a)},{fmt(b)},'upper');",
              sp.betaincinv(a, b, 1.0 - y), tol=1e-7)

    # --- error functions ---
    for _ in range(100):
        x = ch([U(-6, 6), U(-30, 30), 0.0,
                ch([math.inf, -math.inf, math.nan])])
        check("erf_real", f"x=erf({fmt(x)});", sp.erf(x))
        check("erfc_real", f"x=erfc({fmt(x)});", sp.erfc(x))
        check("erfcx_real", f"x=erfcx({fmt(x)});", sp.erfcx(x))
        check("erfi_real", f"x=erfi({fmt(x)});", sp.erfi(x))
    for _ in range(50):
        z = complex(U(-3, 3), U(-3, 3))
        check("erf_complex", f"x=erf({fmt(z)});", sp.erf(z))
        check("erfc_complex", f"x=erfc({fmt(z)});", sp.erfc(z))
        check("erfcx_complex", f"x=erfcx({fmt(z)});",
              sp.erfcx(z))
    for _ in range(80):
        x = ch([U(-1, 1), U(-3, 3), -1.0, 1.0, 0.0,
                math.inf, -math.inf, math.nan])
        want = sp.erfinv(x) if -1 <= x <= 1 else math.nan
        check("erfinv", f"x=erfinv({fmt(x)});", want)
        y = ch([U(0, 2), U(-2, 4), 0.0, 2.0, 1.0,
                math.inf, math.nan])
        want = sp.erfcinv(y) if 0 <= y <= 2 else math.nan
        check("erfcinv", f"x=erfcinv({fmt(y)});", want)

    # --- psi / polygamma ---
    for _ in range(80):
        x = ch([U(-10, 20), U(0.01, 100),
                float(rng.randint(-3, 10)), 0.0])
        check("psi_real", f"x=psi({fmt(x)});", sp.digamma(x))
        k = rng.randint(1, 3)
        check("polygamma_real",
              f"x=psi({k},{fmt(x)});", sp.polygamma(k, x))
    for _ in range(50):
        z = complex(U(-3, 5), U(-3, 3))
        check("psi_complex", f"x=psi({fmt(z)});",
              sp.digamma(z))
        k = rng.randint(0, 3)
        check("polygamma_complex",
              f"x=psi({k},{fmt(z)});",
              complex(mpmath.polygamma(k, z)))

    # --- Bessel ---
    bessel = [("besselj", sp.jv, sp.jve),
              ("bessely", sp.yv, sp.yve),
              ("besseli", sp.iv, sp.ive),
              ("besselk", sp.kv, sp.kve)]
    for _ in range(90):
        nu = ch([U(-5, 10), float(rng.randint(0, 8)), 0.5])
        z = ch([U(0, 30), U(-30, 0), U(0, 0.01), 0.0,
                complex(U(-5, 5), U(-5, 5))])
        # MATLAB z is complex-capable: negative real z takes
        # the analytic continuation (upper branch), where
        # SciPy's real ufuncs return NaN
        zr = complex(z, 0.0) if isinstance(z, float) and z < 0 else z
        for name, fn, fne in bessel:
            check(name, f"x={name}({fmt(nu)},{fmt(z)});",
                  fn(nu, zr))
            # scaled reference by the documented factor, not
            # SciPy's *e ufuncs (they return NaN at z=0
            # singularities where the factor is 1)
            if name in ("besselj", "bessely"):
                factor = math.exp(-abs(complex(z).imag))
            elif name == "besseli":
                factor = math.exp(-abs(complex(z).real))
            elif z == 0:
                factor = 1.0  # exp(0); inf*(1+0j) is inf+nanj
            else:
                factor = np.exp(complex(z))
            check(name + "_scaled",
                  f"x={name}({fmt(nu)},{fmt(z)},1);",
                  fn(nu, zr) * factor)
    for _ in range(70):
        nu = ch([U(-5, 10), float(rng.randint(0, 8))])
        z = ch([U(0.01, 30), U(-30, -0.01),
                complex(U(-5, 5), U(-5, 5))])
        check("besselh1", f"x=besselh({fmt(nu)},1,{fmt(z)});",
              sp.hankel1(nu, z))
        check("besselh2", f"x=besselh({fmt(nu)},2,{fmt(z)});",
              sp.hankel2(nu, z))
        check("besselh1_scaled",
              f"x=besselh({fmt(nu)},1,{fmt(z)},1);",
              sp.hankel1e(nu, z))
        check("besselh2_scaled",
              f"x=besselh({fmt(nu)},2,{fmt(z)},1);",
              sp.hankel2e(nu, z))
        check("besselh_default_kind",
              f"x=besselh({fmt(nu)},{fmt(z)});",
              sp.hankel1(nu, z))
    # Bessel at infinite z (documented limits)
    for name, want in [("besselj", math.nan),
                       ("bessely", math.nan),
                       ("besseli", math.inf),
                       ("besselk", 0.0)]:
        check("bessel_inf_z", f"x={name}(1,Inf);", want)
        check("bessel_inf_z", f"x={name}(0,Inf);",
              math.inf if name == "besseli" else want)

    # --- Airy ---
    for _ in range(70):
        k = rng.randint(0, 3)
        z = ch([U(-10, 10), complex(U(-3, 3), U(-3, 3))])
        ai, aip, bi, bip = sp.airy(z)
        want = [ai, aip, bi, bip][k]
        check("airy", f"x=airy({k},{fmt(z)});", want)
        ais, aips, bis, bips = sp.airye(z)
        want_s = [ais, aips, bis, bips][k]
        check("airy_scaled", f"x=airy({k},{fmt(z)},1);",
              want_s)

    # --- Legendre ---
    for _ in range(50):
        n = rng.randint(0, 8)
        x = U(-1, 1)
        base = [sp.lpmv(m, n, x) for m in range(n + 1)]
        check("legendre_unnorm",
              f"x=legendre({n},{fmt(x)});",
              [[v] for v in base])
        sch = [base[0]] + [
            (-1) ** m * base[m]
            * math.sqrt(2 * math.factorial(n - m)
                        / math.factorial(n + m))
            for m in range(1, n + 1)]
        check("legendre_sch",
              f"x=legendre({n},{fmt(x)},'sch');",
              [[v] for v in sch])
        norm = [(-1) ** m * base[m]
                * math.sqrt((n + 0.5)
                            * math.factorial(n - m)
                            / math.factorial(n + m))
                for m in range(n + 1)]
        check("legendre_norm",
              f"x=legendre({n},{fmt(x)},'norm');",
              [[v] for v in norm])

    # --- elliptic ---
    for _ in range(60):
        m = ch([U(0, 1), 0.0, 1.0])
        check("ellipke_K", f"[x,e]=ellipke({fmt(m)});",
              sp.ellipk(m))
        check("ellipke_E", f"[k,x]=ellipke({fmt(m)});",
              sp.ellipe(m))
        u = U(-5, 5)
        sn, cn, dn, _ = sp.ellipj(u, m)
        check("ellipj_sn",
              f"[x,c,d]=ellipj({fmt(u)},{fmt(m)});", sn)
        check("ellipj_cn",
              f"[s,x,d]=ellipj({fmt(u)},{fmt(m)});", cn)
        check("ellipj_dn",
              f"[s,c,x]=ellipj({fmt(u)},{fmt(m)});", dn)

    # --- expint / factorial / nchoosek ---
    for _ in range(70):
        x = ch([U(0.01, 30), U(-30, -0.01), 0.0,
                complex(U(-3, 3), U(-3, 3))])
        want = (sp.exp1(complex(x, 0.0))
                if isinstance(x, float) and x < 0
                else sp.exp1(x))
        check("expint", f"x=expint({fmt(x)});", want)
    for _ in range(50):
        n = rng.randint(0, 175)
        want = float(math.factorial(n)) if n <= 170 else math.inf
        check("factorial", f"x=factorial({n});", want)
        n2 = rng.randint(0, 200)
        k = rng.randint(0, n2)
        check("nchoosek", f"x=nchoosek({n2},{k});",
              float(math.comb(n2, k)), tol=1e-12)
    for _ in range(30):
        v = [rng.randint(0, 12) for _ in range(4)]
        check("nchoosek_set",
              f"x=nchoosek([{v[0]} {v[1]} {v[2]} {v[3]}],2);",
              [[v[i], v[j]] for i in range(4)
               for j in range(i + 1, 4)])

    # --- shapes / broadcast / empty ---
    for _ in range(40):
        a, b, c, d = (U(0.1, 5) for _ in range(4))
        check("shape_gamma_mat",
              f"x=gamma([{fmt(a)} {fmt(b)};{fmt(c)} {fmt(d)}]);",
              [[sp.gamma(a), sp.gamma(b)],
               [sp.gamma(c), sp.gamma(d)]])
        check("shape_beta_bcast",
              f"x=beta([{fmt(a)};{fmt(b)}],[{fmt(c)} {fmt(d)}]);",
              [[sp.beta(a, c), sp.beta(a, d)],
               [sp.beta(b, c), sp.beta(b, d)]])
        check("shape_bessel_bcast",
              f"x=besselj([{fmt(a)};{fmt(b)}],"
              f"[{fmt(c)} {fmt(d)}]);",
              [[sp.jv(a, c), sp.jv(a, d)],
               [sp.jv(b, c), sp.jv(b, d)]])
        check("shape_erf_empty", "x=erf([]);",
              np.empty((0, 0)))
        check("shape_gamma_empty", "x=gamma(zeros(0,3));",
              np.empty((0, 3)))

    # --- error contract ---
    bad = [
        "x=gamma(1,2);", "x=beta(1);", "x=erf('a');",
        "x=gamma('a');", "x=betainc(1.5,2,3);",
        "x=betainc(-0.1,2,3);", "x=betainc(0.5,-1,3);",
        "x=betainc(0.5,2,3,'bogus');",
        "x=gammainc(-1,2);", "x=gammainc(1,-2);",
        "x=gammainc(1,2,'bogus');",
        "x=gammaincinv(1.5,2);", "x=gammaincinv(-0.1,2);",
        "x=betaincinv(1.5,2,3);", "x=betaincinv(0.5,-2,3);",
        "x=legendre(-1,0.5);", "x=legendre(2.5,0.5);",
        "x=legendre(2,1.5);", "x=legendre(2,0.5,'bogus');",
        "x=ellipke(2);", "x=ellipke(-1);",
        "[s,c,d]=ellipj(0.7,2);", "[s,c,d]=ellipj(0.7,-1);",
        "x=psi(-1,1.5);", "x=psi(1.5,1.5);",
        "x=airy(4,1);", "x=airy(0,1,2);",
        "x=besselh(1,3,2);", "x=besselj(1,2,2);",
        "x=factorial(-1);", "x=factorial(0.5);",
        "x=nchoosek(5,7);", "x=nchoosek(5,-1);",
        "x=nchoosek(5.5,2);", "x=erfinv('a');",
        "x=beta([1 2],[1 2 3]);",
    ]
    for i in range(105):
        expect_error("errors", bad[i % len(bad)])


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [226226, 2718, 42]
    for seed in seeds:
        MISM.clear()
        CLASS_N.clear()
        fuzz(seed)
        total = sum(CLASS_N.values())
        print(f"seed {seed}: {total} cases, "
              f"{len(MISM)} mismatches")
        by = Counter(c for c, _, _ in MISM)
        for cls in sorted(CLASS_N):
            print(f"  {cls}: {by.get(cls, 0)}/{CLASS_N[cls]}")
        seen = set()
        for cls, src, why in MISM:
            if cls not in seen:
                seen.add(cls)
                print(f"  first {cls}: {src} -> {why}")


if __name__ == "__main__":
    main()
