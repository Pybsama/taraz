#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 290 Lane 2: LINEAR-ALGEBRA family differential fuzz.

Reference: NumPy (independent) for uniquely-defined values
(det/inv/pinv/rank/norm/cond/svd values/eig values/subspace/
orth-null spans/mldivide-linsolve solutions) and invariant
residuals for factorisations whose signs/order are not unique
(lu/qr/chol/svd/eig vectors/balance/hess/schur/rsf2csf and the
missing csf2rsf/planerot/qrdelete/qrinsert), adapted to the
documented MathWorks contract: inv/mldivide/linsolve of a
singular square matrix warn and return Inf/NaN entries (not an
error, not a least-norm solution); chol reads only the named
triangle and reports p>0 for non-positive-definite input;
balance accepts 'noperm' and 'noscale'; schur(A,B) and
hess(A,B) are the generalised forms; svd/eig/rank/orth/null
error on NaN/Inf; norm(A,p) for a matrix is p in {1,2,inf,fro}
while norm(v,p) takes any p; empty hess/schur/balance are
empty.  Uncertain contract points are NOT counted (see
fuzz290-fa.md): cond/rcond/pinv with NaN/Inf, inv with Inf,
qr/lu NaN patterns, subspace of a zero matrix, rcond([]),
cond([]), empty eig/svd/null shapes, planerot sign, exact
Inf sign pattern of a singular inverse, rcond estimate
(counted only to a factor of 10).
Counts are per compared element; a wrong shape or an error
where a value is due counts every reference element as
mismatched.  Invalid-input cases count one element each and
also fail on a raw Python leak (non-EvalError).
"""
import math

import numpy as np

import mr

SEEDS = [290290, 2718, 42]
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


def nonfinite(section, src, shape, seed=None):
    """Singular inv/mldivide/linsolve: Inf/NaN entries, no error."""
    n = shape[0] * shape[1]
    try:
        got = np.asarray(run(src)["x"], dtype=complex)
    except Exception as e:  # noqa: BLE001
        bump(section, n, n, f"{src[:90]} -> ERR {e}"[:190], seed)
        return
    if got.shape != shape:
        bump(section, n, n, f"{src[:90]} shape {got.shape}", seed)
        return
    bad = int(np.sum(np.isfinite(got)))
    bump(section, n, bad,
         f"{src[:90]} finite entries {got.tolist()}"[:190] if bad else "",
         seed)


def orth_np(A, tol=None):
    U, s, _ = np.linalg.svd(A, full_matrices=False)
    if tol is None:
        tol = max(A.shape) * np.finfo(float).eps * (s[0] if s.size else 0)
    return U[:, s > tol]


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    squares, spds, syms, rects, vecs = [], [], [], [], []
    for n in (1, 2, 3, 4, 5):
        squares.append(rng.standard_normal((n, n)) + n * np.eye(n))
        M = rng.standard_normal((n, n))
        spds.append(M @ M.T + n * np.eye(n))
        syms.append((M + M.T) / 2)
    squares.append(rng.integers(-3, 4, size=(4, 4)).astype(float)
                   + 4 * np.eye(4))
    squares.append(rng.standard_normal((3, 3))
                   + 1j * rng.standard_normal((3, 3)) + 3 * np.eye(3))
    squares.append(np.diag(np.logspace(0, -6, 4)))          # ill-cond
    squares.append(np.eye(3)[[1, 2, 0]])                    # permutation
    singular = [np.outer([1.0, 2, 3], [2.0, -1, 0.5]),
                np.array([[1.0, 2], [2, 4]]), np.zeros((3, 3)),
                np.array([[1.0, 0, 0], [0, 1, 0], [1, 1, 0]])]
    for (m, n) in ((3, 2), (2, 3), (4, 2), (2, 4), (5, 3)):
        rects.append(rng.standard_normal((m, n)))
    rects.append(np.outer([1.0, 2, 3, 4], [1.0, -1]))       # rank 1
    rects.append(rng.standard_normal((3, 2))
                 + 1j * rng.standard_normal((3, 2)))
    for n in (1, 2, 5, 8):
        vecs.append(rng.standard_normal(n))
    vecs.append(rng.standard_normal(4) + 1j * rng.standard_normal(4))

    # ---- det / inv / pinv / rank / cond / rcond (unique values)
    for A in squares + singular + spds[:3]:
        cmp_mat("det", f"x=det({lit(A)});", [[np.linalg.det(A)]], seed=seed)
    cmp_mat("det-nan", "x=det([1 NaN;3 4]);", [[np.nan]], seed=seed)
    cmp_mat("det-inf", "x=det([Inf 0;0 2]);", [[np.inf]], seed=seed)
    cmp_mat("det-empty", "x=det([]);", [[1.0]], seed=seed)
    for A in squares + spds[:3]:
        cmp_mat("inv", f"x=inv({lit(A)});", np.linalg.inv(A), seed=seed)
    for A in singular:
        nonfinite("inv-singular", f"x=inv({lit(A)});", A.shape, seed)
    cmp_mat("inv-nan", "x=inv([NaN 0;0 1]);",
            np.full((2, 2), np.nan), seed=seed)
    cmp_mat("inv-empty-shape", "x=size(inv([]));", [[0, 0]], seed=seed)
    for A in squares[:5] + rects + singular:
        s = np.linalg.svd(A, compute_uv=False)
        tol = max(A.shape) * np.finfo(float).eps * (s[0] if s.size else 0)
        ref = np.linalg.pinv(A, rcond=tol / s[0] if s.size and s[0] else 0)
        cmp_mat("pinv", f"x=pinv({lit(A)});", ref, tol=1e-7, seed=seed)
        for t in (0.05, 0.5):
            ref = np.linalg.pinv(A, rcond=t / s[0] if s[0] else 0)
            cmp_mat("pinv-tol", f"x=pinv({lit(A)},{t});", ref,
                    tol=1e-7, seed=seed)
        cmp_mat("rank", f"x=rank({lit(A)});",
                [[np.linalg.matrix_rank(A)]], seed=seed)
        for t in (0.05, 0.5, 2.0):
            cmp_mat("rank-tol", f"x=rank({lit(A)},{t});",
                    [[int(np.sum(s > t))]], seed=seed)
    for A in squares + singular + rects[:5]:
        s = np.linalg.svd(A, compute_uv=False)
        # exactly-singular constructions: s[-1] at rounding level
        # is Inf, as LAPACK/MATLAB report for cond([1 2;2 4])
        ref = s[0] / s[-1] if s[-1] > max(A.shape) \
            * np.finfo(float).eps * s[0] else np.inf
        cmp_mat("cond", f"x=cond({lit(A)});", [[ref]], tol=1e-7, seed=seed)
    for A in squares[:6] + singular[:2]:
        for p, key in ((1, 1), ("inf", np.inf)):
            try:
                ref = np.linalg.cond(A, key)
            except np.linalg.LinAlgError:
                ref = np.inf
            cmp_mat("cond-p", f"x=cond({lit(A)},{p});", [[ref]],
                    tol=1e-7, seed=seed)
        ref = np.linalg.norm(A, "fro") * np.linalg.norm(
            np.linalg.pinv(A), "fro") if np.linalg.matrix_rank(A) == len(A) \
            else np.inf
        cmp_mat("cond-fro", f"x=cond({lit(A)},'fro');", [[ref]],
                tol=1e-7, seed=seed)
        # rcond: 1-norm reciprocal estimate, factor-of-10 tolerance
        try:
            got = float(np.asarray(run(f"x=rcond({lit(A)});")["x"]).ravel()[0])
            ref = 1.0 / np.linalg.cond(A, 1)
            ok = (got == 0 and ref == 0) or (
                got > 0 and ref > 0 and abs(math.log10(got / ref)) < 1)
            bump("rcond", 1, 0 if ok else 1,
                 f"rcond got {got} ref {ref}" if not ok else "", seed)
        except Exception as e:  # noqa: BLE001
            bump("rcond", 1, 1, f"rcond ERR {e}", seed)

    # ---- norm
    for v in vecs:
        for p in (1, 2, 3, 0.5):
            cmp_mat("norm-vec", f"x=norm({lit(v.reshape(1, -1))},{p});",
                    [[np.linalg.norm(v, p)]], seed=seed)
        cmp_mat("norm-vec-inf", f"x=norm({lit(v.reshape(1, -1))},inf);",
                [[np.linalg.norm(v, np.inf)]], seed=seed)
        cmp_mat("norm-vec-neginf",
                f"x=norm({lit(v.reshape(1, -1))},-inf);",
                [[np.linalg.norm(v, -np.inf)]], seed=seed)
        cmp_mat("norm-vec-fro", f"x=norm({lit(v.reshape(1, -1))},'fro');",
                [[np.linalg.norm(v)]], seed=seed)
        cmp_mat("norm-vec-default", f"x=norm({lit(v.reshape(-1, 1))});",
                [[np.linalg.norm(v)]], seed=seed)
    for A in squares[:6] + rects:
        cmp_mat("norm-mat", f"x=norm({lit(A)});",
                [[np.linalg.norm(A, 2)]], seed=seed)
        for p, key in ((1, 1), ("inf", np.inf), ("'fro'", "fro")):
            cmp_mat("norm-mat-p", f"x=norm({lit(A)},{p});",
                    [[np.linalg.norm(A, key)]], seed=seed)
    cmp_mat("norm-nan", "x=norm([NaN 1]);", [[np.nan]], seed=seed)
    cmp_mat("norm-inf", "x=norm([Inf 1]);", [[np.inf]], seed=seed)
    cmp_mat("norm-empty", "x=norm([]);", [[0.0]], seed=seed)
    check_err("norm-mat-badp", "x=norm([1 2;3 4],3);", seed)
    check_err("norm-mat-neginf", "x=norm([1 2;3 4],-inf);", seed)

    # ---- lu / qr / chol (invariants)
    for A in squares + rects + singular:
        m, n = A.shape
        try:
            e = run(f"[L,U,P]=lu({lit(A)});")
            L, U, P = (np.asarray(e[k], dtype=complex) for k in "LUP")
            resid("lu-recon", P @ A - L @ U, np.linalg.norm(A), seed)
            resid("lu-L", np.triu(L, 1), 1, seed)
            resid("lu-Ldiag", np.diag(L) - 1, 1, seed)
            resid("lu-U", np.tril(U, -1), np.linalg.norm(A), seed)
            resid("lu-P", P @ P.T - np.eye(m), 1, seed)
        except Exception as ex:  # noqa: BLE001
            bump("lu-recon", m * n, m * n, f"lu ERR {ex}", seed)
        try:
            e = run(f"[L,U]=lu({lit(A)});")
            L, U = (np.asarray(e[k], dtype=complex) for k in "LU")
            resid("lu2-recon", A - L @ U, np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("lu2-recon", m * n, m * n, f"lu2 ERR {ex}", seed)
        try:
            e = run(f"[L,U,p]=lu({lit(A)},'vector');")
            L, U = (np.asarray(e[k], dtype=complex) for k in "LU")
            p = np.asarray(e["p"]).ravel().astype(int) - 1
            resid("lu-vector", A[p] - L @ U, np.linalg.norm(A), seed)
            bump("lu-vector-perm", 1,
                 0 if sorted(p) == list(range(m)) else 1, "", seed)
        except Exception as ex:  # noqa: BLE001
            bump("lu-vector", m * n, m * n, f"lu vector ERR {ex}", seed)
    for A in squares + rects + singular:
        m, n = A.shape
        try:
            e = run(f"[Q,R]=qr({lit(A)});")
            Q, R = (np.asarray(e[k], dtype=complex) for k in "QR")
            bump("qr-shape", 2, 0 if Q.shape == (m, m)
                 and R.shape == (m, n) else 2, f"qr {Q.shape}{R.shape}",
                 seed)
            resid("qr-recon", Q @ R - A, np.linalg.norm(A), seed)
            resid("qr-orth", Q.conj().T @ Q - np.eye(m), 1, seed)
            resid("qr-R", np.tril(R, -1), np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("qr-recon", m * n, m * n, f"qr ERR {ex}", seed)
        try:
            e = run(f"[Q,R]=qr({lit(A)},'econ');")
            Q, R = (np.asarray(e[k], dtype=complex) for k in "QR")
            k = min(m, n)
            bump("qr-econ-shape", 2, 0 if Q.shape == (m, k)
                 and R.shape == (k, n) else 2,
                 f"qr econ {Q.shape}{R.shape}", seed)
            resid("qr-econ-recon", Q @ R - A, np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("qr-econ-recon", m * n, m * n, f"qr econ ERR {ex}", seed)
        try:
            e = run(f"[Q,R,E]=qr({lit(A)},'vector');")
            Q, R = (np.asarray(e[k], dtype=complex) for k in "QR")
            E = np.asarray(e["E"]).ravel().astype(int) - 1
            resid("qr-pivot-recon", Q @ R - A[:, E],
                  np.linalg.norm(A), seed)
            bump("qr-pivot-perm", 1,
                 0 if sorted(E) == list(range(n)) else 1, "", seed)
            d = np.abs(np.diag(R[:min(m, n), :n]))
            bump("qr-pivot-order", max(1, len(d) - 1),
                 int(np.sum(np.diff(d) > 1e-8 * max(1, d[0] if len(d) else 1))),
                 f"diag R {d}", seed)
        except Exception as ex:  # noqa: BLE001
            bump("qr-pivot-recon", m * n, m * n, f"qr pivot ERR {ex}", seed)
    for A in spds:
        n = len(A)
        cmp_mat("chol", f"x=chol({lit(A)});",
                np.linalg.cholesky(A).T, seed=seed)
        cmp_mat("chol-lower", f"x=chol({lit(A)},'lower');",
                np.linalg.cholesky(A), seed=seed)
        # only the named triangle is read
        B = A.copy(); B[np.tril_indices(n, -1)] = 99
        cmp_mat("chol-upper-triangle", f"x=chol({lit(B)});",
                np.linalg.cholesky(A).T, seed=seed)
        B = A.copy(); B[np.triu_indices(n, 1)] = 99
        cmp_mat("chol-lower-triangle", f"x=chol({lit(B)},'lower');",
                np.linalg.cholesky(A), seed=seed)
        cmp_mat("chol-p0", f"[R,p]=chol({lit(A)}); x=p;", [[0]], seed=seed)
    for A, pexp in ((np.array([[1.0, 2], [2, 1]]), 2),
                    (np.array([[0.0, 0], [0, 1]]), 1),
                    (np.array([[1.0, 0], [0, 0]]), 2),
                    (np.diag([2.0, 1, -1]), 3)):
        cmp_mat("chol-nonpd-p", f"[R,p]=chol({lit(A)}); x=p;",
                [[pexp]], seed=seed)
        cmp_mat("chol-nonpd-Rshape", f"[R,p]=chol({lit(A)}); x=size(R);",
                [[pexp - 1, pexp - 1]], seed=seed)
        check_err("chol-nonpd-err", f"x=chol({lit(A)});", seed)

    # ---- svd / eig
    for A in squares + rects + singular:
        m, n = A.shape
        cmp_mat("svd-values", f"x=svd({lit(A)});",
                np.linalg.svd(A, compute_uv=False).reshape(-1, 1),
                seed=seed)
        try:
            e = run(f"[U,S,V]=svd({lit(A)});")
            U, S, V = (np.asarray(e[k], dtype=complex) for k in "USV")
            bump("svd-shape", 3, 0 if U.shape == (m, m)
                 and S.shape == (m, n) and V.shape == (n, n) else 3,
                 f"svd {U.shape}{S.shape}{V.shape}", seed)
            resid("svd-recon", U @ S @ V.conj().T - A,
                  np.linalg.norm(A), seed)
            resid("svd-orth", U.conj().T @ U - np.eye(m), 1, seed)
        except Exception as ex:  # noqa: BLE001
            bump("svd-recon", m * n, m * n, f"svd ERR {ex}", seed)
        try:
            e = run(f"[U,S,V]=svd({lit(A)},'econ');")
            U, S, V = (np.asarray(e[k], dtype=complex) for k in "USV")
            k = min(m, n)
            bump("svd-econ-shape", 3, 0 if U.shape == (m, k)
                 and S.shape == (k, k) and V.shape == (n, k) else 3,
                 f"svd econ {U.shape}{S.shape}{V.shape}", seed)
            resid("svd-econ-recon", U @ S @ V.conj().T - A,
                  np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("svd-econ-recon", m * n, m * n, f"svd econ ERR {ex}", seed)
        try:
            e = run(f"[U,S,V]=svd({lit(A)},'vector');")
            S = np.asarray(e["S"], dtype=complex)
            cmp_mat("svd-vector", f"x=svd({lit(A)},'vector');",
                    np.linalg.svd(A, compute_uv=False).reshape(-1, 1),
                    seed=seed)
            bump("svd-vector-shape", 1,
                 0 if S.shape == (min(m, n), 1) else 1, f"{S.shape}", seed)
        except Exception as ex:  # noqa: BLE001
            bump("svd-vector", min(m, n), min(m, n), f"svd vector {ex}",
                 seed)
    for A in squares + syms + singular:
        n = len(A)
        ref = np.sort_complex(np.linalg.eigvals(A))
        try:
            got = np.asarray(run(f"x=eig({lit(A)});")["x"],
                             dtype=complex).ravel()
            got = np.sort_complex(got)
            bad = int(np.sum(np.abs(got - ref)
                             > 1e-7 * np.maximum(1, np.abs(ref)))) \
                if got.shape == ref.shape else n
            bump("eig-values", n, bad, f"eig {got} vs {ref}", seed)
        except Exception as ex:  # noqa: BLE001
            bump("eig-values", n, n, f"eig ERR {ex}", seed)
        try:
            e = run(f"[V,D]=eig({lit(A)});")
            V, D = (np.asarray(e[k], dtype=complex) for k in "VD")
            resid("eig-recon", A @ V - V @ D, np.linalg.norm(A), seed)
            resid("eig-Vnorm", np.linalg.norm(V, axis=0) - 1, 1, seed)
            resid("eig-Doff", D - np.diag(np.diag(D)),
                  np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("eig-recon", n * n, n * n, f"eig VD ERR {ex}", seed)
        try:
            e = run(f"[V,D,W]=eig({lit(A)});")
            D, W = (np.asarray(e[k], dtype=complex) for k in "DW")
            resid("eig-left", W.conj().T @ A - D @ W.conj().T,
                  np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("eig-left", n * n, n * n, f"eig W ERR {ex}", seed)
    # generalised eig: SPD B (ascending, B-orthonormal), singular B
    for A, B in ((syms[2], spds[2]), (squares[2], np.eye(3)),
                 (np.diag([2.0, 3]), np.diag([1.0, 0]))):
        n = len(A)
        try:
            e = run(f"[V,D]=eig({lit(A)},{lit(B)});")
            V, D = (np.asarray(e[k], dtype=complex) for k in "VD")
            resid("eig-gen-recon", A @ V - B @ V @ D,
                  np.linalg.norm(A), seed)
            d = np.diag(D)
            bump("eig-gen-order", max(1, n - 1),
                 int(np.sum(np.diff(np.real(d)) < -1e-8)), f"{d}", seed)
        except Exception as ex:  # noqa: BLE001
            bump("eig-gen-recon", n * n, n * n, f"eig gen ERR {ex}", seed)
    cmp_mat("eig-vector-opt", "[V,D]=eig([2 1;1 2],'vector'); x=size(D);",
            [[2, 1]], seed=seed)

    # ---- mldivide / linsolve
    for A in squares[:6]:
        b = rng.standard_normal((len(A), 2))
        cmp_mat("mldivide", f"x={lit(A)}\\{lit(b)};",
                np.linalg.solve(A, b), tol=1e-7, seed=seed)
        cmp_mat("linsolve", f"x=linsolve({lit(A)},{lit(b)});",
                np.linalg.solve(A, b), tol=1e-7, seed=seed)
        cmp_mat("linsolve-rcond",
                f"[x,r]=linsolve({lit(A)},{lit(b)}); x=r;",
                [[1.0 / np.linalg.cond(A, 1)]], tol=0.5, seed=seed)
    for A in rects[:5]:
        m, n = A.shape
        b = rng.standard_normal((m, 1))
        if m >= n:
            ref, *_ = np.linalg.lstsq(A, b, rcond=None)
            cmp_mat("mldivide-tall", f"x={lit(A)}\\{lit(b)};", ref,
                    tol=1e-7, seed=seed)
        else:
            try:
                x = np.asarray(run(f"x={lit(A)}\\{lit(b)};")["x"],
                               dtype=complex)
                resid("mldivide-wide-resid", A @ x - b,
                      np.linalg.norm(b), seed)
                bump("mldivide-wide-basic", 1,
                     0 if np.sum(np.abs(x) > 1e-10) <= m else 1,
                     f"nnz {np.sum(np.abs(x) > 1e-10)} > {m}", seed)
            except Exception as ex:  # noqa: BLE001
                bump("mldivide-wide-resid", m, m, f"wide ERR {ex}", seed)
    for A in singular[:2]:
        b = np.ones((len(A), 1))
        nonfinite("mldivide-singular", f"x={lit(A)}\\{lit(b)};",
                  (len(A), 1), seed)
        nonfinite("linsolve-singular",
                  f"x=linsolve({lit(A)},{lit(b)});", (len(A), 1), seed)
    # linsolve opts
    cmp_mat("linsolve-LT",
            "x=linsolve([2 0;1 3],[2;4],struct('LT',true));",
            [[1], [1]], seed=seed)
    cmp_mat("linsolve-UT",
            "x=linsolve([2 1;0 3],[3;3],struct('UT',true));",
            [[1], [1]], seed=seed)
    cmp_mat("linsolve-POSDEF",
            "x=linsolve([4 2;2 3],[6;5],struct('POSDEF',true));",
            [[1], [1]], seed=seed)
    cmp_mat("linsolve-SYM",
            "x=linsolve([2 1;1 2],[3;3],struct('SYM',true));",
            [[1], [1]], seed=seed)
    cmp_mat("linsolve-RECT",
            "x=linsolve([1 0;0 1;1 1],[1;2;3],struct('RECT',true));",
            [[1], [2]], seed=seed)
    cmp_mat("linsolve-TRANSA",
            "x=linsolve([1 0 0;0 1 0],[1;2;3],struct('TRANSA',true));",
            [[1], [2]], seed=seed)
    cmp_mat("linsolve-UHESS",
            "x=linsolve([2 1 0;1 3 1;0 1 4],[3;5;5],"
            "struct('UHESS',true));", [[1], [1], [1]], seed=seed)
    check_err("linsolve-badopt",
              "x=linsolve([2 0;0 4],[2;8],struct('FOO',true));", seed)
    check_err("mldivide-dim", "x=[1 2;3 4]\\[1;2;3];", seed)

    # ---- orth / null / subspace
    for A in rects + squares[:5] + singular:
        m, n = A.shape
        r = np.linalg.matrix_rank(A)
        try:
            Q = np.asarray(run(f"x=orth({lit(A)});")["x"], dtype=complex)
            bump("orth-shape", 2, 0 if Q.shape == (m, r) else 2,
                 f"orth {Q.shape} rank {r}", seed)
            if r:
                resid("orth-orth", Q.conj().T @ Q - np.eye(r), 1, seed)
                resid("orth-span", A - Q @ (Q.conj().T @ A),
                      np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("orth-shape", 2, 2, f"orth ERR {ex}", seed)
        try:
            Z = np.asarray(run(f"x=null({lit(A)});")["x"], dtype=complex)
            bump("null-shape", 2, 0 if Z.shape == (n, n - r) else 2,
                 f"null {Z.shape} rank {r}", seed)
            if n > r:
                resid("null-resid", A @ Z, np.linalg.norm(A), seed)
                resid("null-orth", Z.conj().T @ Z - np.eye(n - r), 1, seed)
            Zr = np.asarray(run(f"x=null({lit(A)},'r');")["x"],
                            dtype=complex)
            bump("null-r-shape", 2, 0 if Zr.shape == (n, n - r) else 2,
                 f"null r {Zr.shape}", seed)
            if n > r:
                resid("null-r-resid", A @ Zr, np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("null-shape", 2, 2, f"null ERR {ex}", seed)
    cmp_mat("orth-tol", "x=size(orth(diag([2 0.001]),0.01));",
            [[2, 1]], seed=seed)
    cmp_mat("null-tol", "x=size(null(diag([2 0.001]),0.01));",
            [[2, 1]], seed=seed)
    for A, B in ((rng.standard_normal((5, 2)), rng.standard_normal((5, 3))),
                 (np.eye(4, 2), np.eye(4, 2)),
                 (np.array([[1.0], [0]]), np.array([[0.0], [1]])),
                 (rng.standard_normal((4, 2)), rng.standard_normal((4, 2)))):
        Qa, Qb = orth_np(A), orth_np(B)
        s = np.linalg.svd(Qa.conj().T @ Qb, compute_uv=False)
        ref = math.acos(min(1.0, s.min())) if s.size else math.pi / 2
        if Qa.shape[1] != Qb.shape[1]:
            ref = math.pi / 2 if min(Qa.shape[1], Qb.shape[1]) == 0 else ref
        cmp_mat("subspace", f"x=subspace({lit(A)},{lit(B)});", [[ref]],
                tol=1e-7, seed=seed)

    # ---- balance / hess / schur / rsf2csf (+ missing names)
    for A in squares[:6] + [np.array([[1.0, 1000], [0.001, 2]]),
                            np.array([[0.0, 1, 0], [0, 0, 1],
                                      [1e6, 0, 0]])]:
        n = len(A)
        for opt, sec in (("", "balance"), (",'noperm'", "balance-noperm"),
                         (",'noscale'", "balance-noscale")):
            try:
                e = run(f"[T,B]=balance({lit(A)}{opt});")
                T, B = (np.asarray(e[k], dtype=complex) for k in "TB")
                resid(sec + "-recon", np.linalg.inv(T) @ A @ T - B,
                      np.linalg.norm(A), seed)
                if opt == ",'noperm'":
                    resid(sec + "-diag", T - np.diag(np.diag(T)), 1, seed)
                if opt == ",'noscale'":
                    resid(sec + "-perm", T @ T.T - np.eye(n), 1, seed)
                    resid(sec + "-entries",
                          np.abs(T) - (np.abs(T) > 0), 1, seed)
                # T = perm * diag(powers of two): one nonzero per
                # row/col, each a power of two
                nz = np.abs(T) > 0
                bump(sec + "-Tstruct", 2 * n,
                     int(np.sum(nz.sum(axis=1) != 1)
                         + np.sum(nz.sum(axis=0) != 1)), f"T={T}", seed)
                vals = np.abs(T[nz])
                bump(sec + "-Tpow2", n,
                     int(np.sum(np.abs(np.log2(vals)
                                       - np.round(np.log2(vals))) > 1e-9)),
                     f"T vals {vals}", seed)
            except Exception as ex:  # noqa: BLE001
                bump(sec + "-recon", n * n, n * n,
                     f"balance{opt} ERR {ex}", seed)
        try:
            e = run(f"[P,H]=hess({lit(A)});")
            P, H = (np.asarray(e[k], dtype=complex) for k in "PH")
            resid("hess-recon", P @ H @ P.conj().T - A,
                  np.linalg.norm(A), seed)
            resid("hess-orth", P.conj().T @ P - np.eye(n), 1, seed)
            resid("hess-structure", np.tril(H, -2), np.linalg.norm(A), seed)
        except Exception as ex:  # noqa: BLE001
            bump("hess-recon", n * n, n * n, f"hess ERR {ex}", seed)
        for opt, sec in (("", "schur-real"), (",'complex'", "schur-complex")):
            try:
                e = run(f"[U,T]=schur({lit(A)}{opt});")
                U, T = (np.asarray(e[k], dtype=complex) for k in "UT")
                resid(sec + "-recon", U @ T @ U.conj().T - A,
                      np.linalg.norm(A), seed)
                resid(sec + "-orth", U.conj().T @ U - np.eye(n), 1, seed)
                if opt:
                    resid(sec + "-tri", np.tril(T, -1),
                          np.linalg.norm(A), seed)
                else:
                    resid(sec + "-quasitri", np.tril(T, -2),
                          np.linalg.norm(A), seed)
                    resid(sec + "-real", np.imag(T), np.linalg.norm(A),
                          seed)
            except Exception as ex:  # noqa: BLE001
                bump(sec + "-recon", n * n, n * n, f"schur{opt} {ex}", seed)
    # generalised schur / hess (documented, expected missing/wrong)
    A, B = squares[2], spds[2]
    try:
        e = run(f"[AA,BB,Q,Z]=schur({lit(A)},{lit(B)});")
        AA, BB, Q, Z = (np.asarray(e[k], dtype=complex)
                        for k in ("AA", "BB", "Q", "Z"))
        resid("schur-gen-recon", Q @ AA @ Z.conj().T - A,
              np.linalg.norm(A), seed)
        resid("schur-gen-reconB", Q @ BB @ Z.conj().T - B,
              np.linalg.norm(B), seed)
        resid("schur-gen-quasitri", np.tril(AA, -2), np.linalg.norm(A),
              seed)
        resid("schur-gen-triB", np.tril(BB, -1), np.linalg.norm(B), seed)
    except Exception as ex:  # noqa: BLE001
        bump("schur-gen-recon", 36, 36, f"schur(A,B) ERR {ex}", seed)
    try:
        e = run(f"[AA,BB,Q,Z]=hess({lit(A)},{lit(B)});")
        AA, BB, Q, Z = (np.asarray(e[k], dtype=complex)
                        for k in ("AA", "BB", "Q", "Z"))
        resid("hess-gen-recon", Q @ AA @ Z.conj().T - A,
              np.linalg.norm(A), seed)
        resid("hess-gen-reconB", Q @ BB @ Z.conj().T - B,
              np.linalg.norm(B), seed)
        resid("hess-gen-structure", np.tril(AA, -2), np.linalg.norm(A),
              seed)
        resid("hess-gen-triB", np.tril(BB, -1), np.linalg.norm(B), seed)
    except Exception as ex:  # noqa: BLE001
        bump("hess-gen-recon", 36, 36, f"hess(A,B) ERR {ex}", seed)
    # rsf2csf / csf2rsf round trip on a rotation-like matrix
    A = np.array([[0.0, -1, 0], [1, 0, 0], [0, 0, 2]])
    try:
        e = run(f"[U,T]=schur({lit(A)}); [Uc,Tc]=rsf2csf(U,T);")
        Uc, Tc = (np.asarray(e[k], dtype=complex) for k in ("Uc", "Tc"))
        resid("rsf2csf-recon", Uc @ Tc @ Uc.conj().T - A, 2, seed)
        resid("rsf2csf-tri", np.tril(Tc, -1), 2, seed)
        resid("rsf2csf-orth", Uc.conj().T @ Uc - np.eye(3), 1, seed)
    except Exception as ex:  # noqa: BLE001
        bump("rsf2csf-recon", 27, 27, f"rsf2csf ERR {ex}", seed)
    try:
        e = run(f"[Uc,Tc]=schur({lit(A)},'complex'); "
                "[U,T]=csf2rsf(Uc,Tc);")
        U, T = (np.asarray(e[k], dtype=complex) for k in ("U", "T"))
        resid("csf2rsf-recon", U @ T @ U.conj().T - A, 2, seed)
        resid("csf2rsf-quasitri", np.tril(T, -2), 2, seed)
        resid("csf2rsf-real", np.imag(U) + np.imag(T), 2, seed)
        resid("csf2rsf-orth", U.conj().T @ U - np.eye(3), 1, seed)
    except Exception as ex:  # noqa: BLE001
        bump("csf2rsf-recon", 36, 36, f"csf2rsf ERR {ex}", seed)
    # planerot / qrdelete / qrinsert (documented, expected missing)
    for v in (np.array([3.0, 4]), np.array([-3.0, 4]),
              rng.standard_normal(2), np.array([0.0, 5]),
              np.array([5.0, 0])):
        try:
            e = run(f"[G,y]=planerot({lit(v.reshape(-1, 1))});")
            G = np.asarray(e["G"], dtype=complex)
            y = np.asarray(e["y"], dtype=complex).ravel()
            resid("planerot-recon", G @ v - y, np.linalg.norm(v), seed)
            resid("planerot-orth", G @ G.conj().T - np.eye(2), 1, seed)
            bump("planerot-y", 2,
                 (0 if abs(y[1]) < 1e-10 else 1)
                 + (0 if abs(abs(y[0]) - np.linalg.norm(v)) < 1e-10 else 1),
                 f"y={y}", seed)
        except Exception as ex:  # noqa: BLE001
            bump("planerot-recon", 8, 8, f"planerot ERR {ex}", seed)
    A = squares[3]  # 4x4
    try:
        e = run(f"[Q,R]=qr({lit(A)}); [Q1,R1]=qrdelete(Q,R,2);")
        Q1, R1 = (np.asarray(e[k], dtype=complex) for k in ("Q1", "R1"))
        Ared = np.delete(A, 1, axis=1)
        bump("qrdelete-shape", 2, 0 if Q1.shape == (4, 4)
             and R1.shape == (4, 3) else 2, f"{Q1.shape}{R1.shape}", seed)
        resid("qrdelete-recon", Q1 @ R1 - Ared, np.linalg.norm(A), seed)
        resid("qrdelete-orth", Q1.conj().T @ Q1 - np.eye(4), 1, seed)
        resid("qrdelete-tri", np.tril(R1, -1), np.linalg.norm(A), seed)
    except Exception as ex:  # noqa: BLE001
        bump("qrdelete-recon", 32, 32, f"qrdelete ERR {ex}", seed)
    xnew = rng.standard_normal(4)
    try:
        e = run(f"[Q,R]=qr({lit(A)}); "
                f"[Q1,R1]=qrinsert(Q,R,2,{lit(xnew.reshape(-1, 1))});")
        Q1, R1 = (np.asarray(e[k], dtype=complex) for k in ("Q1", "R1"))
        Ains = np.insert(A, 1, xnew, axis=1)
        bump("qrinsert-shape", 2, 0 if Q1.shape == (4, 4)
             and R1.shape == (4, 5) else 2, f"{Q1.shape}{R1.shape}", seed)
        resid("qrinsert-recon", Q1 @ R1 - Ains, np.linalg.norm(A), seed)
        resid("qrinsert-orth", Q1.conj().T @ Q1 - np.eye(4), 1, seed)
        resid("qrinsert-tri", np.tril(R1, -1), np.linalg.norm(A), seed)
    except Exception as ex:  # noqa: BLE001
        bump("qrinsert-recon", 44, 44, f"qrinsert ERR {ex}", seed)

    # ---- empty shapes / invalid inputs
    cmp_mat("hess-empty", "x=size(hess([]));", [[0, 0]], seed=seed)
    cmp_mat("schur-empty", "[U,T]=schur([]); x=size(T);", [[0, 0]],
            seed=seed)
    cmp_mat("balance-empty", "x=size(balance([]));", [[0, 0]], seed=seed)
    for src in ("x=det('a');", "x=inv('a');", "x=det([1 2;3 4],5);",
                "x=inv([1 2;3 4],5);", "x=det([1 2 3;4 5 6]);",
                "x=inv([1 2 3;4 5 6]);", "x=eig([1 2 3;4 5 6]);",
                "x=chol([1 2 3;4 5 6]);", "x=hess([1 2 3;4 5 6]);",
                "x=schur([1 2 3;4 5 6]);", "x=balance([1 2 3;4 5 6]);",
                "x=rcond([1 2 3;4 5 6]);", "x=svd([NaN 1;2 3]);",
                "x=svd([Inf 1;2 3]);", "x=eig([NaN 1;2 3]);",
                "x=rank([NaN 1;2 3]);", "x=orth([NaN;1]);",
                "x=null([NaN 1]);", "x=chol([4 2;2 3],'middle');",
                "x=svd([1 2;3 4],'foo');", "x=eig([1 2;3 4],'foo');",
                "x=qr([1 2;3 4],'foo');", "x=lu([1 2;3 4],'foo');",
                "x=null([1 0],'x');", "x=balance([1 2;3 4],'foo');",
                "x=schur([1 2;3 4],'foo');", "x=norm([1 2],'x');",
                "x=cond([1 2;3 4],'x');", "x=subspace([1;0;0],[1;0]);",
                "x=pinv('a');", "x=rank('a');", "x=norm('a');",
                "x=lu('a');", "x=qr('a');", "x=chol('a');", "x=svd('a');",
                "x=eig('a');", "x=orth('a');", "x=null('a');"):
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
