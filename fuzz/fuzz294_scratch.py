#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 294 Lane 2: POLYNOMIAL + SPECIAL-FUNCTION family fuzz.

Reference: NumPy/SciPy (independent) adapted to the documented
MathWorks contract: coefficients highest-degree first; roots a
column (constant polynomial -> 0-by-1); conv 'same' is the
central part the size of u and 'valid' only where v fully
overlaps u; deconv b = conv(a,q)+r with r the size of b;
residue r,p columns and k a row (empty when deg b < deg a);
polyfit [p,S,mu] fits in (x-mu(1))/mu(2) with mu(2)=std(x),
S.df = N-(n+1), S.normr the residual norm and S.R the QR
R factor (checked via R'*R = V'*V, signs not unique);
polyval(p,x,S) delta = normr/sqrt(df)*sqrt(1+||v/R||^2);
bessel scale factors exp(-abs(imag z)) for J/Y, exp(-abs(real
z)) for I, exp(z) for K, exp(-+i z) for H1/H2; airy scale
exp(zeta) for Ai/Ai' and exp(-abs(real zeta)) for Bi/Bi',
zeta = 2/3 z^(3/2); legendre includes (-1)^m, 'sch' and
'norm' drop it with their documented factors; gammainc
'scaledlower'/'scaledupper' multiply by
Gamma(a+1)*exp(x)/x^a; ellipj/ellipke parameter m in [0,1];
erfinv outside [-1,1] and erfcinv outside [0,2] are NaN.
Missing documented names counted here: polyvalm, convmtx.
Uncertain contract points are NOT counted (see fuzz294-fa.md):
empty polyval/polyder/polyint, roots([]) and roots of the zero
polynomial, compan of a constant, polyfit degree >= points,
mixed row/column conv and column deconv orientation, sign of
gamma at negative-integer poles (nonfinite only), gammaln/
betaln of negative arguments, deconv by the zero polynomial,
roots with Inf/NaN coefficients, polyval delta with df = 0.
Counts are per compared element; a wrong shape or an error
where a value is due counts every reference element as
mismatched.  Invalid-input cases count one element each and
also fail on a raw Python leak (non-EvalError).
"""
import math

import numpy as np
from scipy import special as sp

import mr

SEEDS = [294294, 2718, 42]
counts = {}
fails = []
per_seed = {}


def bump(section, n, bad, detail="", seed=None):
    c = counts.setdefault(section, [0, 0])
    c[0] += n
    c[1] += bad
    if seed is not None:
        s = per_seed.setdefault(seed, [0, 0])
        s[0] += n
        s[1] += bad
    if bad and detail and len(fails) < 4000:
        fails.append((section, detail))


def lit(A):
    A = np.asarray(A)
    if A.size == 0:
        return "[]"
    rows = []
    for r in np.atleast_2d(A):
        cells = []
        for v in r:
            if np.iscomplexobj(A) or isinstance(v, complex):
                z = complex(v)
                cells.append(f"({z.real:.17g}{z.imag:+.17g}i)")
            elif math.isnan(v):
                cells.append("NaN")
            elif math.isinf(v):
                cells.append("Inf" if v > 0 else "-Inf")
            else:
                cells.append(f"{float(v):.17g}")
        rows.append(" ".join(cells))
    return "[" + "; ".join(rows) + "]"


def run(src):
    return mr.run_source(src).env


def close(g, r, tol=1e-8):
    g, r = complex(g), complex(r)
    if math.isnan(r.real) or math.isnan(r.imag):
        return math.isnan(g.real) or math.isnan(g.imag)
    if math.isinf(r.real) or math.isinf(r.imag):
        return g == r
    return abs(g - r) <= tol * max(1.0, abs(r))


def cmp_mat(section, src, ref, var="x", tol=1e-8, seed=None):
    ref = np.atleast_2d(np.asarray(ref, dtype=complex))
    n = max(1, ref.size)
    try:
        got = np.asarray(run(src)[var], dtype=complex)
    except Exception as e:  # noqa: BLE001
        bump(section, n, n, f"{src[:90]} -> ERR {type(e).__name__}: {e}"[:190], seed)
        return None
    if got.shape != ref.shape:
        bump(section, n, n,
             f"{src[:90]} shape {got.shape} != {ref.shape}", seed)
        return got
    bad = sum(0 if close(g, r, tol) else 1
              for g, r in zip(got.ravel(), ref.ravel()))
    bump(section, n, bad,
         f"{src[:90]} got={got.tolist()} ref={ref.tolist()}"[:190]
         if bad else "", seed)
    return got


def resid(section, R, scale=1.0, seed=None, detail=""):
    R = np.atleast_2d(np.asarray(R, dtype=complex))
    n = max(1, R.size)
    bad = int(np.sum(np.abs(R) > 1e-8 * max(1.0, scale)))
    bump(section, n, bad, detail if bad else "", seed)


def check_err(section, src, seed=None):
    try:
        v = run(src)["x"]
        bump(section, 1, 1, f"{src} -> {np.asarray(v).tolist()} "
                            "expected error", seed)
    except Exception as e:  # noqa: BLE001
        raw = type(e).__name__ != "EvalError"
        bump(section, 1, 1 if raw else 0,
             f"{src} -> raw leak {type(e).__name__}: {e}" if raw else "",
             seed)


def sorted_cmp(section, src, ref, var="x", tol=1e-7, seed=None):
    ref = np.sort_complex(np.asarray(ref, dtype=complex).ravel())
    n = max(1, ref.size)
    try:
        got = np.asarray(run(src)[var], dtype=complex)
    except Exception as e:  # noqa: BLE001
        bump(section, n, n, f"{src[:90]} -> ERR {e}"[:190], seed)
        return
    if got.shape != (ref.size, 1):
        bump(section, n, n, f"{src[:90]} shape {got.shape}", seed)
        return
    got = np.sort_complex(got.ravel())
    bad = int(np.sum(np.abs(got - ref) > tol * np.maximum(1, np.abs(ref))))
    bump(section, n, bad, f"{src[:90]} got={got} ref={ref}"[:190]
         if bad else "", seed)


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    polys = [np.array([5.0]), np.array([2.0, -3]),
             rng.standard_normal(3), rng.standard_normal(4),
             rng.standard_normal(6),
             rng.standard_normal(4) + 1j * rng.standard_normal(4),
             np.array([1.0, 0, 0, -1]), np.array([3.0, 0, -2, 0, 1])]
    xs = [np.array([[0.5]]), rng.standard_normal((1, 5)),
          rng.standard_normal((4, 1)), rng.standard_normal((2, 3)),
          rng.standard_normal((1, 4)) + 1j * rng.standard_normal((1, 4))]

    # ---- polyval / polyder / polyint / poly / compan
    for p in polys:
        for x in xs:
            cmp_mat("polyval", f"x=polyval({lit(p.reshape(1, -1))},"
                    f"{lit(x)});", np.polyval(p, x), seed=seed)
        # MATLAB polyder of a constant is 0 (NumPy returns [])
        cmp_mat("polyder", f"x=polyder({lit(p.reshape(1, -1))});",
                np.polyder(p).reshape(1, -1) if len(p) > 1
                else [[0.0]], seed=seed)
        cmp_mat("polyint", f"x=polyint({lit(p.reshape(1, -1))});",
                np.polyint(p).reshape(1, -1), seed=seed)
        cmp_mat("polyint-k", f"x=polyint({lit(p.reshape(1, -1))},2.5);",
                np.polyint(p, k=2.5).reshape(1, -1), seed=seed)
        if len(p) >= 2 and p[0] != 0:
            n = len(p) - 1
            C = np.zeros((n, n), dtype=complex)
            C[0, :] = -p[1:] / p[0]
            if n > 1:
                C[1:, :-1] = np.eye(n - 1)
            cmp_mat("compan", f"x=compan({lit(p.reshape(1, -1))});",
                    C, seed=seed)
    for p, q in ((polys[2], polys[3]), (polys[4], polys[2])):
        cmp_mat("polyder-prod",
                f"x=polyder({lit(p.reshape(1, -1))},"
                f"{lit(q.reshape(1, -1))});",
                np.polyder(np.polymul(p, q)).reshape(1, -1), seed=seed)
    # polyval with mu and with S/delta (documented formulas)
    cmp_mat("polyval-mu", "x=polyval([1 2 3],[2 4],[],[1 2]);",
            np.polyval([1, 2, 3], [0.5, 1.5]).reshape(1, -1), seed=seed)
    S = "struct('R',[2 0.5;0 1],'df',3,'normr',0.6)"
    xv = np.array([0.0, 1.0, -2.0])
    R = np.array([[2.0, 0.5], [0, 1]])
    V = np.column_stack([xv, np.ones(3)])
    delta = 0.6 / math.sqrt(3) * np.sqrt(
        1 + np.sum(np.linalg.solve(R.T, V.T) ** 2, axis=0))
    cmp_mat("polyval-delta",
            f"[y,d]=polyval([1 1],{lit(xv.reshape(1, -1))},{S}); x=d;",
            delta.reshape(1, -1), seed=seed)
    cmp_mat("polyval-delta-y",
            f"[y,d]=polyval([1 1],{lit(xv.reshape(1, -1))},{S}); x=y;",
            np.polyval([1, 1], xv).reshape(1, -1), seed=seed)

    # ---- roots / poly (constructed, sorted)
    root_sets = [np.array([1.0, -2]), np.array([0.5, 0.5, -1]),
                 np.array([1 + 2j, 1 - 2j, -3]),
                 rng.standard_normal(4),
                 np.array([0.0, 0, 2.0]), np.array([3.0])]
    for rts in root_sets:
        p = np.poly(rts)
        if np.max(np.abs(p.imag)) < 1e-12:
            p = p.real
        sorted_cmp("roots", f"x=roots({lit(p.reshape(1, -1))});",
                   rts, tol=1e-6, seed=seed)
        cmp_mat("poly", f"x=poly({lit(rts.reshape(1, -1))});",
                p.reshape(1, -1), tol=1e-7, seed=seed)
    cmp_mat("roots-leading-zeros", "x=roots([0 0 1 -1]);", [[1.0]],
            seed=seed)
    cmp_mat("roots-constant-shape", "x=size(roots([5]));", [[0, 1]],
            seed=seed)
    cmp_mat("poly-empty", "x=poly([]);", [[1.0]], seed=seed)
    A = rng.standard_normal((3, 3))
    cmp_mat("poly-matrix", f"x=poly({lit(A)});",
            np.poly(A).reshape(1, -1), tol=1e-7, seed=seed)
    # polyeig: residual (A0 + lam A1) x = 0 per column
    A0, A1 = rng.standard_normal((3, 3)), np.eye(3) + 0.3 * rng.standard_normal((3, 3))
    try:
        e = run(f"[X,ev]=polyeig({lit(A0)},{lit(A1)});")
        X = np.asarray(e["X"], dtype=complex)
        ev = np.asarray(e["ev"], dtype=complex).ravel()
        bump("polyeig-shape", 2,
             0 if X.shape == (3, 3) and ev.shape == (3,) else 2,
             f"{X.shape} {ev.shape}", seed)
        for j in range(3):
            resid("polyeig-resid", (A0 + ev[j] * A1) @ X[:, j],
                  np.linalg.norm(A0) + abs(ev[j]) * np.linalg.norm(A1),
                  seed)
    except Exception as ex:  # noqa: BLE001
        bump("polyeig-resid", 9, 9, f"polyeig ERR {ex}", seed)

    # ---- polyfit
    for deg in (0, 1, 2, 3):
        x = np.sort(rng.standard_normal(9)) * 2
        y = np.polyval(rng.standard_normal(deg + 1), x) \
            + 0.01 * rng.standard_normal(9)
        cmp_mat("polyfit", f"x=polyfit({lit(x.reshape(1, -1))},"
                f"{lit(y.reshape(1, -1))},{deg});",
                np.polyfit(x, y, deg).reshape(1, -1), tol=1e-7,
                seed=seed)
        # mu form: coefficients in scaled variable, mu itself
        mu = np.array([x.mean(), x.std(ddof=1)])
        z = (x - mu[0]) / mu[1]
        src = (f"[p,S,mu]=polyfit({lit(x.reshape(1, -1))},"
               f"{lit(y.reshape(1, -1))},{deg});")
        cmp_mat("polyfit-mu-p", src + " x=p;",
                np.polyfit(z, y, deg).reshape(1, -1), tol=1e-7,
                seed=seed)
        cmp_mat("polyfit-mu", src + " x=mu;", mu.reshape(-1, 1),
                seed=seed)
        resid_y = y - np.polyval(np.polyfit(z, y, deg), z)
        cmp_mat("polyfit-S-df", src + " x=S.df;", [[9 - deg - 1]],
                seed=seed)
        cmp_mat("polyfit-S-normr", src + " x=S.normr;",
                [[np.linalg.norm(resid_y)]], tol=1e-7, seed=seed)
        try:
            Rm = np.asarray(run(src + " x=S.R;")["x"], dtype=complex)
            V = np.vander(z, deg + 1)
            resid("polyfit-S-R", Rm.conj().T @ Rm - V.T @ V,
                  np.linalg.norm(V) ** 2, seed)
            resid("polyfit-S-Rtri", np.tril(Rm, -1),
                  np.linalg.norm(V), seed)
        except Exception as ex:  # noqa: BLE001
            bump("polyfit-S-R", (deg + 1) ** 2, (deg + 1) ** 2,
                 f"S.R ERR {ex}", seed)
    # polyfit with two-column y: one fit per column, rows of p
    x = np.linspace(-1, 1, 7)
    Y = np.column_stack([x ** 2 + 1, 2 * x - 3])
    cmp_mat("polyfit-ycols",
            f"x=polyfit({lit(x.reshape(1, -1))},{lit(Y)},2);",
            np.array([np.polyfit(x, Y[:, 0], 2),
                      np.polyfit(x, Y[:, 1], 2)]), tol=1e-7, seed=seed)

    # ---- conv / deconv
    vecs = [rng.standard_normal(1), rng.standard_normal(3),
            rng.standard_normal(5),
            rng.standard_normal(4) + 1j * rng.standard_normal(4)]
    for u in vecs:
        for v in vecs:
            full = np.convolve(u, v)
            cmp_mat("conv", f"x=conv({lit(u.reshape(1, -1))},"
                    f"{lit(v.reshape(1, -1))});",
                    full.reshape(1, -1), seed=seed)
            cmp_mat("conv-col", f"x=conv({lit(u.reshape(-1, 1))},"
                    f"{lit(v.reshape(-1, 1))});",
                    full.reshape(-1, 1), seed=seed)
            start = len(v) // 2
            cmp_mat("conv-same", f"x=conv({lit(u.reshape(1, -1))},"
                    f"{lit(v.reshape(1, -1))},'same');",
                    full[start:start + len(u)].reshape(1, -1),
                    seed=seed)
            if len(u) >= len(v):
                valid = np.convolve(u, v, mode="valid")
                cmp_mat("conv-valid",
                        f"x=conv({lit(u.reshape(1, -1))},"
                        f"{lit(v.reshape(1, -1))},'valid');",
                        valid.reshape(1, -1), seed=seed)
            else:
                cmp_mat("conv-valid-empty",
                        f"x=size(conv({lit(u.reshape(1, -1))},"
                        f"{lit(v.reshape(1, -1))},'valid'));",
                        [[1, 0]], seed=seed)
    cmp_mat("conv-empty-shape", "x=size(conv([],[1 2]));", [[0, 0]],
            seed=seed)
    cmp_mat("conv-empty-shape2", "x=size(conv([1 2],[]));", [[0, 0]],
            seed=seed)
    for a in (np.array([1.0, 1]), rng.standard_normal(3),
              np.array([2.0, -1, 0.5])):
        for q0 in (rng.standard_normal(3), np.array([1.0])):
            r0 = rng.standard_normal(len(a) + len(q0) - 1)
            r0[:len(q0)] = 0  # remainder degree < deg a
            b = np.convolve(a, q0) + r0
            src = f"[q,r]=deconv({lit(b.reshape(1, -1))}," \
                  f"{lit(a.reshape(1, -1))});"
            cmp_mat("deconv-q", src + " x=q;", q0.reshape(1, -1),
                    tol=1e-7, seed=seed)
            cmp_mat("deconv-r", src + " x=r;", r0.reshape(1, -1),
                    tol=1e-7, seed=seed)
    cmp_mat("deconv-short-q", "[q,r]=deconv([1 1],[1 0 1]); x=q;",
            [[0.0]], seed=seed)
    cmp_mat("deconv-short-r", "[q,r]=deconv([1 1],[1 0 1]); x=r;",
            [[1.0, 1]], seed=seed)

    # ---- residue (constructed distinct poles; repeated by
    # reconstruction invariant) and its inverse
    for poles, res, k in (
            (np.array([-1.0, -2]), np.array([1.0, 2]), np.array([])),
            (np.array([-1.0, -2, -3]), rng.standard_normal(3),
             np.array([0.5])),
            (np.array([1j, -1j]), np.array([0.5, 0.5]), np.array([])),
            (np.array([-0.5 + 1j, -0.5 - 1j, -2]),
             np.array([1 + 0.5j, 1 - 0.5j, 2]), np.array([1.0, -1]))):
        a = np.poly(poles)
        b = np.zeros(len(poles), dtype=complex)
        for i in range(len(poles)):
            others = np.delete(poles, i)
            term = res[i] * (np.poly(others) if len(others)
                             else np.array([1.0]))
            b[len(b) - len(term):] += term
        if len(k):
            b = np.convolve(a, k) + np.concatenate(
                [np.zeros(len(k) + len(a) - 1 - len(b)), b])
        if np.max(np.abs(np.imag(np.concatenate([a, b])))) < 1e-12:
            a, b = a.real, b.real
        src = (f"[r,p,k]=residue({lit(b.reshape(1, -1))},"
               f"{lit(a.reshape(1, -1))});")
        try:
            e = run(src)
            gr = np.asarray(e["r"], dtype=complex).ravel()
            gp = np.asarray(e["p"], dtype=complex).ravel()
            gk = np.asarray(e["k"], dtype=complex)
            order = np.argsort(np.abs(gp - poles[:, None]), axis=1)
            bad = 0
            used = set()
            for i in range(len(poles)):
                j = next(j for j in order[i] if j not in used)
                used.add(j)
                bad += 0 if abs(gp[j] - poles[i]) < 1e-7 else 1
                bad += 0 if abs(gr[j] - res[i]) < 1e-6 else 1
            bump("residue-rp", 2 * len(poles), bad,
                 f"got r={gr} p={gp} ref r={res} p={poles}", seed)
            bump("residue-kshape", 1,
                 0 if gk.shape == (1, len(k)) or
                 (len(k) == 0 and gk.size == 0) else 1,
                 f"k shape {gk.shape}", seed)
            if len(k):
                cmp_mat("residue-k", src + " x=k;", k.reshape(1, -1),
                        tol=1e-7, seed=seed)
        except Exception as ex:  # noqa: BLE001
            bump("residue-rp", 2 * len(poles), 2 * len(poles),
                 f"residue ERR {ex}", seed)
        # inverse form rebuilds b, a
        cmp_mat("residue-inverse-b",
                f"[bb,aa]=residue({lit(res.reshape(-1, 1))},"
                f"{lit(poles.reshape(-1, 1))},"
                f"{lit(k.reshape(1, -1)) if len(k) else '[]'}); x=bb;",
                b.reshape(1, -1), tol=1e-7, seed=seed)
        cmp_mat("residue-inverse-a",
                f"[bb,aa]=residue({lit(res.reshape(-1, 1))},"
                f"{lit(poles.reshape(-1, 1))},"
                f"{lit(k.reshape(1, -1)) if len(k) else '[]'}); x=aa;",
                a.reshape(1, -1), tol=1e-7, seed=seed)
    # repeated pole 1/(s+1)^2: r = [0;1] in MATLAB ordering
    cmp_mat("residue-repeated-r", "[r,p,k]=residue([1],[1 2 1]); x=r;",
            [[0.0], [1.0]], tol=1e-7, seed=seed)
    cmp_mat("residue-repeated-p", "[r,p,k]=residue([1],[1 2 1]); x=p;",
            [[-1.0], [-1.0]], tol=1e-7, seed=seed)

    # ---- polyvalm / convmtx (missing documented names)
    for p in polys[:5]:
        M = rng.standard_normal((3, 3))
        ref = np.zeros((3, 3), dtype=complex)
        for c in p:
            ref = ref @ M + c * np.eye(3)
        cmp_mat("polyvalm", f"x=polyvalm({lit(p.reshape(1, -1))},"
                f"{lit(M)});", ref, tol=1e-7, seed=seed)
    for h, n in ((np.array([1.0, 2]), 3), (rng.standard_normal(3), 4),
                 (np.array([2.0]), 3)):
        C = np.zeros((n + len(h) - 1, n))
        for j in range(n):
            C[j:j + len(h), j] = h
        cmp_mat("convmtx", f"x=convmtx({lit(h.reshape(1, -1))},{n});",
                C, seed=seed)
    # polyarea: absolute shoelace
    for pts in (np.array([[0.0, 0], [1, 0], [1, 1], [0, 1]]),
                rng.standard_normal((6, 2))):
        xx, yy = pts[:, 0], pts[:, 1]
        ref = abs(np.sum(xx * np.roll(yy, -1)
                         - np.roll(xx, -1) * yy)) / 2
        cmp_mat("polyarea", f"x=polyarea({lit(xx.reshape(1, -1))},"
                f"{lit(yy.reshape(1, -1))});", [[ref]], seed=seed)

    # ---- gamma family
    gx = np.concatenate([rng.uniform(0.1, 6, 6),
                         rng.uniform(-4.5, -0.2, 4) + 0.37])
    cmp_mat("gamma", f"x=gamma({lit(gx.reshape(1, -1))});",
            sp.gamma(gx).reshape(1, -1), tol=1e-9, seed=seed)
    gz = rng.standard_normal(4) + 1j * rng.standard_normal(4) + 1
    cmp_mat("gamma-complex", f"x=gamma({lit(gz.reshape(1, -1))});",
            sp.gamma(gz).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("gamma-0", "x=gamma(0);", [[np.inf]], seed=seed)
    cmp_mat("gamma-inf", "x=gamma(Inf);", [[np.inf]], seed=seed)
    cmp_mat("gamma-nan", "x=gamma(NaN);", [[np.nan]], seed=seed)
    try:
        v = float(np.asarray(run("x=gamma(-2);")["x"]).ravel()[0])
        bump("gamma-pole-nonfinite", 1, 0 if not math.isfinite(v) else 1,
             f"gamma(-2)={v}", seed)
    except Exception as ex:  # noqa: BLE001
        bump("gamma-pole-nonfinite", 1, 1, f"ERR {ex}", seed)
    px = rng.uniform(0.1, 8, 6)
    cmp_mat("gammaln", f"x=gammaln({lit(px.reshape(1, -1))});",
            sp.gammaln(px).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("gammaln-0", "x=gammaln(0);", [[np.inf]], seed=seed)
    ba, bb = rng.uniform(0.2, 5, 5), rng.uniform(0.2, 5, 5)
    cmp_mat("beta", f"x=beta({lit(ba.reshape(1, -1))},"
            f"{lit(bb.reshape(1, -1))});",
            sp.beta(ba, bb).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("betaln", f"x=betaln({lit(ba.reshape(1, -1))},"
            f"{lit(bb.reshape(1, -1))});",
            sp.betaln(ba, bb).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("beta-pole", "x=beta(0,1);", [[np.inf]], seed=seed)
    # gammainc: MATLAB (x, a), SciPy (a, x)
    for xv_, av in zip(rng.uniform(0, 6, 5), rng.uniform(0.2, 5, 5)):
        lo, up = sp.gammainc(av, xv_), sp.gammaincc(av, xv_)
        factor = sp.gamma(av + 1) * math.exp(xv_) / xv_ ** av \
            if xv_ > 0 else 0
        for typ, ref in (("", lo), (",'upper'", up),
                         (",'lower'", lo),
                         (",'scaledlower'", lo * factor),
                         (",'scaledupper'", up * factor)):
            cmp_mat(f"gammainc{typ.strip(',').strip(chr(39)) or '-default'}",
                    f"x=gammainc({xv_:.17g},{av:.17g}{typ});",
                    [[ref]], tol=1e-9, seed=seed)
        cmp_mat("gammaincinv",
                f"x=gammaincinv({lo:.17g},{av:.17g});",
                [[sp.gammaincinv(av, lo)]], tol=1e-7, seed=seed)
        cmp_mat("gammaincinv-upper",
                f"x=gammaincinv({up:.17g},{av:.17g},'upper');",
                [[sp.gammainccinv(av, up)]], tol=1e-7, seed=seed)
    cmp_mat("gammainc-0", "x=gammainc(0,2);", [[0.0]], seed=seed)
    cmp_mat("gammainc-inf", "x=gammainc(Inf,2);", [[1.0]], seed=seed)
    cmp_mat("gammaincinv-0", "x=gammaincinv(0,2);", [[0.0]], seed=seed)
    cmp_mat("gammaincinv-1", "x=gammaincinv(1,2);", [[np.inf]],
            seed=seed)
    cmp_mat("gammainc-broadcast",
            "x=size(gammainc([1 2],[2;3]));", [[2, 2]], seed=seed)
    # betainc
    for xv_, av, bv in zip(rng.uniform(0, 1, 5),
                           rng.uniform(0.3, 5, 5),
                           rng.uniform(0.3, 5, 5)):
        lo = sp.betainc(av, bv, xv_)
        cmp_mat("betainc", f"x=betainc({xv_:.17g},{av:.17g},"
                f"{bv:.17g});", [[lo]], tol=1e-9, seed=seed)
        cmp_mat("betainc-upper",
                f"x=betainc({xv_:.17g},{av:.17g},{bv:.17g},'upper');",
                [[1 - lo]], tol=1e-9, seed=seed)
        cmp_mat("betaincinv",
                f"x=betaincinv({lo:.17g},{av:.17g},{bv:.17g});",
                [[sp.betaincinv(av, bv, lo)]], tol=1e-7, seed=seed)
    cmp_mat("betainc-ends", "x=betainc([0 1],2,3);", [[0.0, 1]],
            seed=seed)
    cmp_mat("betaincinv-ends", "x=betaincinv([0 1],2,3);", [[0.0, 1]],
            seed=seed)
    cmp_mat("betainc-broadcast", "x=size(betainc(0.5,[2;3],[3 4]));",
            [[2, 2]], seed=seed)

    # ---- erf family
    ex = rng.standard_normal(8) * 2
    cmp_mat("erf", f"x=erf({lit(ex.reshape(1, -1))});",
            sp.erf(ex).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("erfc", f"x=erfc({lit(ex.reshape(1, -1))});",
            sp.erfc(ex).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("erfcx", f"x=erfcx({lit(ex.reshape(1, -1))});",
            sp.erfcx(ex).reshape(1, -1), tol=1e-8, seed=seed)
    cmp_mat("erfi", f"x=erfi({lit((ex / 2).reshape(1, -1))});",
            sp.erfi(ex / 2).reshape(1, -1), tol=1e-8, seed=seed)
    ez = rng.standard_normal(4) + 1j * rng.standard_normal(4)
    cmp_mat("erf-complex", f"x=erf({lit(ez.reshape(1, -1))});",
            sp.erf(ez).reshape(1, -1), tol=1e-9, seed=seed)
    ey = rng.uniform(-0.95, 0.95, 5)
    cmp_mat("erfinv", f"x=erfinv({lit(ey.reshape(1, -1))});",
            sp.erfinv(ey).reshape(1, -1), tol=1e-9, seed=seed)
    ey2 = rng.uniform(0.05, 1.95, 5)
    cmp_mat("erfcinv", f"x=erfcinv({lit(ey2.reshape(1, -1))});",
            sp.erfcinv(ey2).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("erfinv-ends", "x=erfinv([-1 1]);", [[-np.inf, np.inf]],
            seed=seed)
    cmp_mat("erfinv-outside", "x=erfinv([-2 2]);",
            [[np.nan, np.nan]], seed=seed)
    cmp_mat("erfcinv-ends", "x=erfcinv([0 2]);", [[np.inf, -np.inf]],
            seed=seed)
    cmp_mat("erfcinv-outside", "x=erfcinv([-1 3]);",
            [[np.nan, np.nan]], seed=seed)

    # ---- Bessel family
    nus = np.array([0.0, 1, 2, 0.5, -1, -0.5, 3.7])
    zs = np.concatenate([rng.uniform(0.1, 8, 4),
                         rng.standard_normal(2)
                         + 1j * rng.standard_normal(2) + 2])
    for name, fn, scale_fn in (
            ("besselj", sp.jv, lambda z: np.exp(-abs(z.imag))),
            ("bessely", sp.yv, lambda z: np.exp(-abs(z.imag))),
            ("besseli", sp.iv, lambda z: np.exp(-abs(z.real))),
            ("besselk", sp.kv, lambda z: np.exp(z))):
        ref = np.array([[fn(nu, z) for nu in nus] for z in zs])
        cmp_mat(name, f"x={name}({lit(nus.reshape(1, -1))},"
                f"{lit(zs.reshape(-1, 1))});", ref, tol=1e-8,
                seed=seed)
        ref_s = ref * np.array([[scale_fn(z)] for z in zs])
        cmp_mat(name + "-scale",
                f"x={name}({lit(nus.reshape(1, -1))},"
                f"{lit(zs.reshape(-1, 1))},1);", ref_s, tol=1e-8,
                seed=seed)
        cmp_mat(name + "-ierr",
                f"[J,ierr]={name}(0,1); x=ierr;", [[0.0]], seed=seed)
    for kind, fn, sgn in ((1, sp.hankel1, -1), (2, sp.hankel2, 1)):
        ref = np.array([[fn(nu, z) for nu in nus] for z in zs])
        cmp_mat(f"besselh{kind}",
                f"x=besselh({lit(nus.reshape(1, -1))},{kind},"
                f"{lit(zs.reshape(-1, 1))});", ref, tol=1e-8,
                seed=seed)
        ref_s = ref * np.array([[np.exp(sgn * 1j * z)] for z in zs])
        cmp_mat(f"besselh{kind}-scale",
                f"x=besselh({lit(nus.reshape(1, -1))},{kind},"
                f"{lit(zs.reshape(-1, 1))},1);", ref_s, tol=1e-8,
                seed=seed)
    cmp_mat("besselj-zero", "x=besselj([0 1 2],0);", [[1.0, 0, 0]],
            seed=seed)
    cmp_mat("bessely-zero", "x=bessely([0 1],0);",
            [[-np.inf, -np.inf]], seed=seed)
    cmp_mat("besselk-zero", "x=besselk([0 1],0);",
            [[np.inf, np.inf]], seed=seed)
    cmp_mat("besseli-zero", "x=besseli([0 1],0);", [[1.0, 0]],
            seed=seed)

    # ---- airy
    az = np.concatenate([rng.standard_normal(4),
                         rng.standard_normal(2)
                         + 1j * rng.standard_normal(2)])
    Ai, Aip, Bi, Bip = sp.airy(az)
    zeta = 2.0 / 3.0 * az * np.sqrt(az.astype(complex))
    for k, ref, sf in ((0, Ai, np.exp(zeta)), (1, Aip, np.exp(zeta)),
                       (2, Bi, np.exp(-np.abs(zeta.real))),
                       (3, Bip, np.exp(-np.abs(zeta.real)))):
        cmp_mat(f"airy{k}", f"x=airy({k},{lit(az.reshape(1, -1))});",
                ref.reshape(1, -1), tol=1e-8, seed=seed)
        cmp_mat(f"airy{k}-scale",
                f"x=airy({k},{lit(az.reshape(1, -1))},1);",
                (ref * sf).reshape(1, -1), tol=1e-8, seed=seed)
    cmp_mat("airy-default", f"x=airy({lit(az.reshape(1, -1))});",
            Ai.reshape(1, -1), tol=1e-8, seed=seed)
    cmp_mat("airy-ierr", "[w,ierr]=airy(0,1); x=ierr;", [[0.0]],
            seed=seed)

    # ---- legendre
    for n in (0, 1, 2, 3, 5):
        lx = rng.uniform(-1, 1, 4)
        base = np.array([sp.lpmv(m, n, lx) for m in range(n + 1)])
        cmp_mat("legendre", f"x=legendre({n},{lit(lx.reshape(1, -1))});",
                base, tol=1e-9, seed=seed)
        sch = base.copy()
        norm = base.copy()
        for m in range(n + 1):
            ratio = math.factorial(n - m) / math.factorial(n + m)
            if m > 0:
                sch[m] = math.sqrt(2 * ratio) * (-1) ** m * base[m]
            norm[m] = math.sqrt((2 * n + 1) / 2 * ratio) \
                * (-1) ** m * base[m]
        cmp_mat("legendre-sch",
                f"x=legendre({n},{lit(lx.reshape(1, -1))},'sch');",
                sch, tol=1e-9, seed=seed)
        cmp_mat("legendre-norm",
                f"x=legendre({n},{lit(lx.reshape(1, -1))},'norm');",
                norm, tol=1e-9, seed=seed)
    cmp_mat("legendre-ends", "x=legendre(3,[-1 1]);",
            np.array([[sp.lpmv(m, 3, v) for v in (-1, 1)]
                      for m in range(4)]), seed=seed)
    # matrix X: output is (n+1)-by-size(X)
    Xm = rng.uniform(-1, 1, (2, 3))
    try:
        got = np.asarray(run(f"x=legendre(2,{lit(Xm)});")["x"],
                         dtype=complex)
        ref = np.array([sp.lpmv(m, 2, Xm) for m in range(3)])
        bump("legendre-matrix-shape", 3,
             0 if got.shape == (3, 2, 3) else 3, f"{got.shape}", seed)
        if got.shape == ref.shape:
            bad = int(np.sum(np.abs(got - ref) > 1e-9))
            bump("legendre-matrix", ref.size, bad, "", seed)
    except Exception as ex:  # noqa: BLE001
        bump("legendre-matrix", 18, 18, f"ERR {ex}", seed)
    cmp_mat("legendre-empty-shape", "x=size(legendre(2,[]));",
            [[3, 0]], seed=seed)

    # ---- elliptic
    ms = np.array([0.0, 0.25, 0.5, 0.9])
    cmp_mat("ellipke-K", f"[K,E]=ellipke({lit(ms.reshape(1, -1))}); x=K;",
            sp.ellipk(ms).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("ellipke-E", f"[K,E]=ellipke({lit(ms.reshape(1, -1))}); x=E;",
            sp.ellipe(ms).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("ellipke-1", "[K,E]=ellipke(1); x=[K E];",
            [[np.inf, 1.0]], seed=seed)
    us = rng.standard_normal(5)
    for m in (0.0, 0.5, 1.0):
        sn, cn, dn, _ = sp.ellipj(us, m)
        src = f"[sn,cn,dn]=ellipj({lit(us.reshape(1, -1))},{m});"
        cmp_mat("ellipj-sn", src + " x=sn;", sn.reshape(1, -1),
                tol=1e-9, seed=seed)
        cmp_mat("ellipj-cn", src + " x=cn;", cn.reshape(1, -1),
                tol=1e-9, seed=seed)
        cmp_mat("ellipj-dn", src + " x=dn;", dn.reshape(1, -1),
                tol=1e-9, seed=seed)

    # ---- expint / sinint / cosint / fresnel / dawson / psi
    px2 = rng.uniform(0.1, 5, 5)
    cmp_mat("expint", f"x=expint({lit(px2.reshape(1, -1))});",
            sp.exp1(px2).reshape(1, -1), tol=1e-9, seed=seed)
    pz = rng.standard_normal(4) + 1j * rng.standard_normal(4) + 1
    cmp_mat("expint-complex", f"x=expint({lit(pz.reshape(1, -1))});",
            sp.exp1(pz).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("expint-neg", "x=expint([-1 -2]);",
            sp.exp1(np.array([-1.0, -2]) + 0j).reshape(1, -1)
            if False else np.array(
                [[sp.exp1(-1 + 0j), sp.exp1(-2 + 0j)]]),
            tol=1e-9, seed=seed)
    cmp_mat("expint-0", "x=expint(0);", [[np.inf]], seed=seed)
    si, ci = sp.sici(px2)
    cmp_mat("sinint", f"x=sinint({lit(px2.reshape(1, -1))});",
            si.reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("cosint", f"x=cosint({lit(px2.reshape(1, -1))});",
            ci.reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("sinint-neg", "x=sinint(-1);", [[-sp.sici(1)[0]]],
            seed=seed)
    cmp_mat("cosint-neg", "x=cosint(-1);",
            [[sp.sici(1)[1] + 1j * math.pi]], seed=seed)
    cmp_mat("cosint-0", "x=cosint(0);", [[-np.inf]], seed=seed)
    fs, fc = sp.fresnel(px2)
    cmp_mat("fresnelc", f"x=fresnelc({lit(px2.reshape(1, -1))});",
            fc.reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("fresnels", f"x=fresnels({lit(px2.reshape(1, -1))});",
            fs.reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("fresnel-neg", "x=[fresnelc(-1) fresnels(-1)];",
            [[-sp.fresnel(1)[1], -sp.fresnel(1)[0]]], seed=seed)
    cmp_mat("dawson", f"x=dawson({lit(px2.reshape(1, -1))});",
            sp.dawsn(px2).reshape(1, -1), tol=1e-9, seed=seed)
    cmp_mat("psi", f"x=psi({lit(px2.reshape(1, -1))});",
            sp.digamma(px2).reshape(1, -1), tol=1e-9, seed=seed)
    for k in (0, 1, 2, 3):
        cmp_mat(f"psi{k}", f"x=psi({k},{lit(px2.reshape(1, -1))});",
                sp.polygamma(k, px2).reshape(1, -1), tol=1e-8,
                seed=seed)
    cmp_mat("psi-neg", "x=psi([-0.5 -1.5]);",
            sp.digamma(np.array([-0.5, -1.5])).reshape(1, -1),
            tol=1e-9, seed=seed)
    cmp_mat("factorial", "x=factorial([0 1 5 20]);",
            [[1.0, 1, 120, float(math.factorial(20))]], seed=seed)
    cmp_mat("factorial-overflow", "x=factorial(171);", [[np.inf]],
            seed=seed)
    cmp_mat("gamma-empty-shape", "x=size(gamma([]));", [[0, 0]],
            seed=seed)
    cmp_mat("erf-empty-shape", "x=size(erf([]));", [[0, 0]], seed=seed)

    # ---- invalid inputs
    for src in ("x=gamma('a');", "x=erf('a');", "x=polyval('a',1);",
                "x=roots('a');", "x=conv('a',[1]);",
                "x=besselj('a',1);", "x=gamma(1,2);", "x=erf(1,2);",
                "x=roots([1 1],2);", "x=polyfit([0 1],[1 2],-1);",
                "x=polyfit([0 1],[1 2],1.5);",
                "x=polyfit([0 1],[1 2 3],1);",
                "x=conv([1 2],[1 1],'foo');",
                "x=conv([1 2;3 4],[1 1]);",
                "x=gammainc(1,2,'foo');", "x=gammainc(-1,2);",
                "x=gammainc(1,-2);", "x=gammaincinv(1.5,2);",
                "x=betainc(1.5,2,3);", "x=betainc(0.5,-1,3);",
                "x=betaincinv(-0.5,2,3);",
                "x=legendre(2,2);", "x=legendre(-1,0.5);",
                "x=legendre(2.5,0.5);", "x=legendre(2,0.5,'foo');",
                "x=airy(4,1);", "x=airy([0 1],1);",
                "x=ellipke(2);", "x=ellipj(1,2);",
                "x=factorial(-1);", "x=factorial(0.5);",
                "x=psi(-1,1);", "x=besselh(0,3,1);",
                "x=polyvalm([1 1],[1 2 3;4 5 6]);",
                "x=convmtx([1 2],0);", "x=convmtx([1 2],2.5);"):
        check_err("invalid", src, seed)

tot = sum(c[0] for c in counts.values())
bad = sum(c[1] for c in counts.values())
print(f"TOTAL {bad} / {tot}")
for s in SEEDS:
    print(f"seed {s}: {per_seed[s][1]} / {per_seed[s][0]}")
for sec in sorted(counts):
    n, b = counts[sec]
    if b:
        print(f"BAD {sec}: {b} / {n}")
print("--- clean sections ---")
print(", ".join(f"{s}({counts[s][0]})" for s in sorted(counts)
                if counts[s][1] == 0))
print("--- sample fails ---")
seen = set()
for sec, d in fails:
    if sec not in seen:
        seen.add(sec)
        print(sec, "|", d)
