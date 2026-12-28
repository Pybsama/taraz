#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 210 (Lane 2): linear-algebra family differential fuzz --
eig / svd / qr / lu / chol, plus pinv / rank / cond.

Reference: NumPy (eig/eigh/svd/qr/cholesky/pinv/matrix_rank/
cond) and SciPy (generalised eig) for values, judged through
the documented MathWorks contract where the two differ:

  - eig: e = eig(A) column; [V,D] A*V = V*D with unit-norm V
    (orthonormal for symmetric/Hermitian/skew-Hermitian);
    [V,D,W] W'*A = D*W'*B with unit-norm W (W = V symmetric);
    outputForm 'vector'/'matrix' combines with balanceOption
    and with algorithm, so D = eig(A,'matrix') is diagonal
    and eig(A,B,'qz'/'chol','vector') is legal; algorithm
    'chol'/'qz' is documented for eig(A,B,...); with the
    'chol' algorithm (default for Hermitian A, Hermitian
    positive definite B) V is B-normalised; input containing
    NaN or Inf is an error.  Eigenvalue order and eigenvector
    sign/phase are NOT documented and are not judged.
  - svd: s descending column; [U,S,V] full, 'econ' economy,
    svd(A,0) is 'econ' only when m > n and full when m <= n;
    outputForm 'vector'/'matrix' (since R2021b) combines
    with 'econ'/0, so S = svd(A,'matrix') is the diagonal
    matrix; NaN/Inf input is an error.
  - qr: [Q,R] full, 'econ' economy (same as full when
    m <= n), [Q,R,P] column pivoting with A*P = Q*R and
    abs(diag(R)) decreasing for full A; outputForm
    'matrix' (default) / 'vector'; qr(A,0) is exactly
    qr(A,'econ','vector').  Sign of diag(R) is not judged.
  - lu: [L,U] A = L*U (L permuted), [L,U,P] P*A = L*U with
    unit lower-trapezoidal L (m-by-min(m,n)), upper U,
    partial-pivoting multipliers bounded by 1; 'vector'
    gives A(p,:) = L*U; one output is the combined factor.
  - chol: R upper / L lower from the named triangle only,
    positive diagonal; [R,flag] never errors, flag is the
    first non-positive-definite leading pivot and R then
    factors the leading (flag-1) block (full input).
  - pinv/rank: default tol = max(size(A))*eps(norm(A));
    pinv treats singular values SMALLER than tol as zero
    (sv == tol is kept), rank counts sv > tol; pinv returns
    NaN values for nonfinite input (R2021b).
  - cond: p = 2 ratio of extreme singular values (also
    rectangular), p = 1/Inf/'fro' via norm(A,p)*norm(inv(A),p)
    (square only); singular is Inf; empty is 0 by
    convention; nonfinite input returns NaN (R2021b).
  - Option strings are accepted as string scalars ("econ")
    as well as char vectors ('econ') in current MATLAB.

Excluded as unverified: sparse forms (lu 4/5 outputs, chol
3 outputs, qr(S,B), eig sparse); single/int classes;
N-D/page-wise forms; option case/whitespace variants;
negative or NaN tol for pinv/rank; two-output svd;
lu/chol outputForm with fewer outputs than the permutation
needs; exact QR/LU sign and pivot choices beyond the
documented bounds; chol with imaginary diagonal.
"""
import math
import random
import sys
from collections import Counter

import numpy as np
from scipy import linalg as sla

import mr

MISM = []
CLASS_N = Counter()
EPS = float(np.finfo(float).eps)


def fmt(v):
    v = complex(v)
    if v.imag == 0:
        return repr(float(v.real))
    sign = "+" if v.imag >= 0 else "-"
    return f"({v.real!r}{sign}{abs(v.imag)!r}i)"


def mat_src(A):
    A = np.asarray(A)
    if A.size == 0:
        return f"zeros({A.shape[0]},{A.shape[1]})"
    rows = [" ".join(fmt(v) for v in row)
            for row in np.atleast_2d(A)]
    return "[" + ";".join(rows) + "]"


def check(cls, src, validator):
    """validator: 'error' or fn(env) -> None (ok) / why-string."""
    CLASS_N[cls] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        if validator != "error":
            MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    if validator == "error":
        MISM.append((cls, src, "no error"))
        return
    why = validator(env)
    if why:
        MISM.append((cls, src, why))


def rand_mat(rng, m, n, cplx=False, scale=1.0):
    A = np.array([[rng.gauss(0, scale) for _ in range(n)]
                  for _ in range(m)])
    if cplx:
        A = A + 1j * np.array(
            [[rng.gauss(0, scale) for _ in range(n)]
             for _ in range(m)])
    return A


def sym_of(A):
    return (A + A.conj().T) / 2


def spd(rng, n, cplx=False):
    X = rand_mat(rng, n, n, cplx)
    return X @ X.conj().T + n * np.eye(n)


def get(env, name):
    v = env.get(name)
    return v if isinstance(v, np.ndarray) else None


def close(A, B, tol):
    A, B = np.asarray(A), np.asarray(B)
    return A.shape == B.shape and bool(
        np.all(np.abs(A - B) <= tol))


def scale(A):
    return max(1.0, float(np.linalg.norm(np.asarray(A))))


def match_vals(got, want, tol):
    got = [complex(v) for v in np.asarray(got).ravel()]
    want = [complex(v) for v in np.asarray(want).ravel()]
    if len(got) != len(want):
        return False
    for w in want:
        if not got:
            return False
        k = min(range(len(got)), key=lambda i: abs(got[i] - w))
        if abs(got[k] - w) > tol:
            return False
        got.pop(k)
    return True


def is_perm_mat(P, n):
    P = np.asarray(P)
    return P.shape == (n, n) and bool(
        np.all((P == 0) | (P == 1))) and bool(
        np.all(P.sum(axis=0) == 1)) and bool(
        np.all(P.sum(axis=1) == 1))


def is_perm_vec(p, n):
    p = np.asarray(p)
    return p.shape == (1, n) and sorted(
        int(v) for v in p.ravel()) == list(range(1, n + 1))


def upper_trap(M, tol=1e-9):
    M = np.asarray(M)
    return all(abs(M[i, j]) <= tol * scale(M)
               for i in range(M.shape[0])
               for j in range(min(i, M.shape[1])))


def lower_trap(M, tol=1e-9):
    M = np.asarray(M)
    return all(abs(M[i, j]) <= tol * scale(M)
               for i in range(M.shape[0])
               for j in range(i + 1, M.shape[1]))


def orth_cols(Q, tol=1e-9):
    Q = np.asarray(Q)
    if Q.shape[1] == 0:
        return True
    return close(Q.conj().T @ Q, np.eye(Q.shape[1]), tol)


# ---------------------------------------------------------------- eig

def gen_eig_values(rng):
    n = rng.randint(1, 6)
    kind = rng.choice(["general", "complex", "sym", "herm",
                       "skew", "tri", "diag", "jordan",
                       "scaled"])
    if kind == "general":
        A = rand_mat(rng, n, n)
    elif kind == "complex":
        A = rand_mat(rng, n, n, cplx=True)
    elif kind == "sym":
        A = sym_of(rand_mat(rng, n, n))
    elif kind == "herm":
        A = sym_of(rand_mat(rng, n, n, cplx=True))
    elif kind == "skew":
        X = rand_mat(rng, n, n)
        A = X - X.T
    elif kind == "tri":
        A = np.triu(rand_mat(rng, n, n))
    elif kind == "diag":
        A = np.diag([rng.uniform(-5, 5) for _ in range(n)])
    elif kind == "jordan":
        A = np.diag([rng.uniform(-3, 3)] * n) \
            + np.diag(np.ones(max(n - 1, 0)), 1)
    else:
        A = np.diag([10.0 ** rng.randint(-120, 120)
                     for _ in range(n)])
    want = np.linalg.eigvals(A)
    tol = 1e-7 * max(1.0, float(np.max(np.abs(want))))
    def val(env, A=A, want=want, tol=tol, n=n):
        d = get(env, "d")
        if d is None or d.shape != (n, 1):
            return f"d shape {None if d is None else d.shape}"
        if not match_vals(d, want, tol):
            return f"d={d.ravel()} want {want}"
        return None
    check("eig_values", f"d=eig({mat_src(A)});", val)


def gen_eig_pair(rng):
    n = rng.randint(1, 6)
    kind = rng.choice(["general", "complex", "sym", "herm",
                       "skewherm", "defective"])
    if kind == "general":
        A = rand_mat(rng, n, n)
    elif kind == "complex":
        A = rand_mat(rng, n, n, cplx=True)
    elif kind == "sym":
        A = sym_of(rand_mat(rng, n, n))
    elif kind == "herm":
        A = sym_of(rand_mat(rng, n, n, cplx=True))
    elif kind == "skewherm":
        X = rand_mat(rng, n, n, cplx=True)
        A = X - X.conj().T
    else:
        A = np.diag([2.0] * n) + np.diag(np.ones(max(n - 1, 0)), 1)
    three = rng.random() < 0.5
    lhs = "[V,D,W]" if three else "[V,D]"
    def val(env, A=A, kind=kind, three=three, n=n):
        V, D = get(env, "V"), get(env, "D")
        if V is None or D is None or V.shape != (n, n) \
                or D.shape != (n, n):
            return "V/D shape"
        if not close(D, np.diag(np.diag(D)), 1e-10 * scale(D)):
            return "D not diagonal"
        if not close(A @ V, V @ D, 1e-8 * scale(A)):
            return "A*V != V*D"
        norms = np.linalg.norm(V, axis=0)
        if not np.all(np.abs(norms - 1) <= 1e-9):
            return f"V norms {norms}"
        if kind in ("sym", "herm", "skewherm") \
                and not orth_cols(V):
            return "V not orthonormal"
        if kind in ("sym", "herm") and np.max(
                np.abs(np.imag(np.diag(D)))) > 1e-9 * scale(A):
            return "D not real"
        if three:
            W = get(env, "W")
            if W is None or W.shape != (n, n):
                return "W shape"
            if not close(W.conj().T @ A, D @ W.conj().T,
                         1e-8 * scale(A)):
                return "W'*A != D*W'"
            wnorms = np.linalg.norm(W, axis=0)
            if not np.all(np.abs(wnorms - 1) <= 1e-9):
                return f"W norms {wnorms}"
            if kind == "sym" and not close(W, V, 1e-9):
                return "symmetric W != V"
        return None
    check("eig_pair", f"{lhs}=eig({mat_src(A)});", val)


def gen_eig_forms(rng):
    n = rng.randint(2, 5)
    A = rand_mat(rng, n, n)
    B = spd(rng, n)
    want = np.linalg.eigvals(A)
    gwant = sla.eigvals(A, B)
    tol = 1e-7 * scale(A)
    variant = rng.randint(0, 8)
    def val(env, variant=variant, n=n, tol=tol):
        if variant == 0:
            V, d = get(env, "V"), get(env, "d")
            if d is None or d.shape != (n, 1) or V is None:
                return "vector form shape"
            if not close(A @ V, V @ np.diag(d.ravel()),
                         1e-8 * scale(A)):
                return "residual"
        elif variant == 1:
            D = get(env, "D")
            if D is None or D.shape != (n, n):
                return f"1-out matrix shape {None if D is None else D.shape}"
            if not match_vals(np.diag(D), want, tol):
                return "values"
        elif variant == 2:
            d = get(env, "d")
            if d is None or d.shape != (n, 1) \
                    or not match_vals(d, want, tol):
                return "1-out vector"
        elif variant == 3:
            V, D = get(env, "V"), get(env, "D")
            if D is None or D.shape != (n, n) or V is None \
                    or not close(A @ V, V @ D, 1e-8 * scale(A)):
                return "matrix form"
        elif variant in (4, 5, 6):
            V, d = get(env, "V"), get(env, "d")
            if variant == 4:
                V, D = get(env, "V"), get(env, "D")
                if V is None or D is None or not close(
                        A @ V, V @ D, 1e-8 * scale(A)):
                    return "nobalance residual"
            elif d is None or d.shape != (n, 1) or V is None \
                    or not close(A @ V, V @ np.diag(d.ravel()),
                                 1e-8 * scale(A)):
                return "balance+vector residual"
        elif variant == 7:
            D = get(env, "D")
            if D is None or D.shape != (n, n):
                return "generalised 1-out matrix shape"
            if not match_vals(np.diag(D), gwant, 1e-6 * scale(A)):
                return "generalised values"
        else:
            V, d, W = get(env, "V"), get(env, "d"), get(env, "W")
            if d is None or d.shape != (n, 1) or V is None \
                    or W is None:
                return "3-out vector shape"
            if not close(W.conj().T @ A,
                         np.diag(d.ravel()) @ W.conj().T,
                         1e-8 * scale(A)):
                return "W residual"
        return None
    srcs = [
        f"[V,d]=eig({mat_src(A)},'vector');",
        f"D=eig({mat_src(A)},'matrix');",
        f"d=eig({mat_src(A)},'vector');",
        f"[V,D]=eig({mat_src(A)},'matrix');",
        f"[V,D]=eig({mat_src(A)},'nobalance');",
        f"[V,d]=eig({mat_src(A)},'balance','vector');",
        f"[V,d]=eig({mat_src(A)},'nobalance','vector');",
        f"D=eig({mat_src(A)},{mat_src(B)},'matrix');",
        f"[V,d,W]=eig({mat_src(A)},'vector');",
    ]
    check("eig_forms", srcs[variant], val)


def gen_eig_generalized(rng):
    n = rng.randint(2, 5)
    kind = rng.choice(["general", "sympd", "hermpd",
                       "singularB", "symindef"])
    if kind == "general":
        A, B = rand_mat(rng, n, n), rand_mat(rng, n, n) \
            + n * np.eye(n)
    elif kind == "sympd":
        A, B = sym_of(rand_mat(rng, n, n)), spd(rng, n)
    elif kind == "hermpd":
        A = sym_of(rand_mat(rng, n, n, cplx=True))
        B = spd(rng, n, cplx=True)
    elif kind == "singularB":
        A = np.eye(n)
        u, v = rand_mat(rng, n, 1), rand_mat(rng, n, 1)
        B = u @ v.T
    else:
        A = sym_of(rand_mat(rng, n, n))
        B = sym_of(rand_mat(rng, n, n))
    def val(env, A=A, B=B, kind=kind, n=n):
        V, D = get(env, "V"), get(env, "D")
        if V is None or D is None or V.shape != (n, n) \
                or D.shape != (n, n):
            return "shape"
        d = np.diag(D)
        if kind == "singularB":
            # QZ beta can be tiny-but-nonzero, giving a huge
            # finite eigenvalue where Inf is the exact value;
            # MATLAB's LAPACK path has the same behaviour.
            big = np.isinf(d) | (np.abs(d) > 1e12)
            if int(np.sum(big)) != n - 1:
                return f"Inf count {d}"
            fin = ~big
            if not close(A @ V[:, fin],
                         B @ V[:, fin] @ np.diag(d[fin]),
                         1e-8):
                return "finite residual"
            return None
        if not close(A @ V, B @ V @ D,
                     1e-7 * scale(A) * scale(V)):
            return "A*V != B*V*D"
        if kind in ("sympd", "hermpd"):
            if not close(V.conj().T @ B @ V, np.eye(n), 1e-8):
                return "V not B-orthonormal"
            if np.max(np.abs(np.imag(d))) > 1e-9 * scale(A):
                return "D not real"
        return None
    check("eig_generalized",
          f"[V,D]=eig({mat_src(A)},{mat_src(B)});", val)


def gen_eig_algorithm(rng):
    n = rng.randint(2, 4)
    A = sym_of(rand_mat(rng, n, n))
    B = spd(rng, n)
    variant = rng.randint(0, 4)
    def val(env, A=A, B=B, n=n, variant=variant):
        if variant == 2:
            d = get(env, "d")
            if d is None or d.shape != (n, 1):
                return "shape"
            return None if match_vals(
                d, sla.eigvals(A, B), 1e-7 * scale(A)) \
                else "values"
        V = get(env, "V")
        D = get(env, "d") if variant == 3 else get(env, "D")
        if V is None or D is None:
            return "shape"
        Dm = np.diag(D.ravel()) if variant == 3 else D
        if not close(A @ V, B @ V @ Dm, 1e-7 * scale(A) * scale(V)):
            return "residual"
        if variant == 4:
            W = get(env, "W")
            if W is None or not close(
                    W.conj().T @ A, Dm @ W.conj().T @ B,
                    1e-7 * scale(A) * scale(W)):
                return "W residual"
        return None
    srcs = [
        f"[V,D]=eig({mat_src(A)},{mat_src(B)},'qz');",
        f"[V,D]=eig({mat_src(A)},{mat_src(B)},'chol');",
        f"d=eig({mat_src(A)},{mat_src(B)},'qz');",
        f"[V,d]=eig({mat_src(A)},{mat_src(B)},'chol','vector');",
        f"[V,D,W]=eig({mat_src(A)},{mat_src(B)},'qz');",
    ]
    check("eig_algorithm", srcs[variant], val)


def gen_eig_near_symmetric(rng):
    # Asymmetry inside np.allclose(rtol=1e-5) but far above
    # rounding: MATLAB's symmetry detection is exact (a
    # rounded symmetric matrix famously returns complex
    # eigenvalues), so the true nonsymmetric eigenvalues are
    # owed, not the symmetrised ones.
    s = rng.choice([10.0, 100.0, 1000.0]) \
        * rng.choice([1, -1])
    d = abs(s) * rng.uniform(3e-6, 9e-6)
    A = np.array([[rng.uniform(-2, 2), s],
                  [s + d, rng.uniform(-2, 2)]])
    want = np.linalg.eigvals(A)
    def val(env, want=want, s=s):
        got = get(env, "d")
        if got is None or not match_vals(
                got, want, 1e-9 * abs(s)):
            return f"d={None if got is None else got.ravel()} want {want}"
        return None
    check("eig_near_symmetric", f"d=eig({mat_src(A)});", val)


def gen_eig_edge(rng):
    variant = rng.randint(0, 10)
    A = rand_mat(rng, 3, 3)
    cases = [
        ("d=eig([]);", lambda e: None if get(e, "d") is not None
         and get(e, "d").shape == (0, 1) else "shape"),
        ("[V,D,W]=eig([]);", lambda e: None if all(
            get(e, k) is not None and get(e, k).shape == (0, 0)
            for k in "VDW") else "shape"),
        ("[V,d]=eig([],'vector');", lambda e: None if
         get(e, "V").shape == (0, 0)
         and get(e, "d").shape == (0, 1) else "shape"),
        ("d=eig(3+4i);", lambda e: None if close(
            get(e, "d"), [[3 + 4j]], 1e-12) else "value"),
        (f"d=eig({mat_src(rand_mat(rng, 2, 3))});", "error"),
        (f"d=eig({mat_src(A)},{mat_src(rand_mat(rng, 2, 2))});",
         "error"),
        (f"d=eig({mat_src(A)},'bogus');", "error"),
        ("d=eig([NaN 0;0 1]);", "error"),
        ("d=eig([Inf 0;0 1]);", "error"),
        (f"[a,b,c,d]=eig({mat_src(A)});", "error"),
        (f"d=eig({mat_src(A)},diag([1 Inf 1]));", "error"),
    ]
    src, val = cases[variant]
    check("eig_edge_error", src, val)


# ---------------------------------------------------------------- svd

def svd_shapes(m, n, econ):
    k = min(m, n)
    if econ:
        return (m, k), (k, k), (n, k)
    return (m, m), (m, n), (n, n)


def gen_svd_values(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    kind = rng.choice(["general", "complex", "zero",
                       "rankdef", "scaled", "vector"])
    if kind == "vector":
        m, n = rng.choice([(1, rng.randint(1, 6)),
                           (rng.randint(1, 6), 1)])
    A = rand_mat(rng, m, n, cplx=(kind == "complex"))
    if kind == "zero":
        A = np.zeros((m, n))
    elif kind == "rankdef":
        A = rand_mat(rng, m, 1) @ rand_mat(rng, 1, n)
    elif kind == "scaled":
        A = A * 10.0 ** rng.choice([-120, -40, 40, 120])
    want = np.linalg.svd(A, compute_uv=False)
    def val(env, want=want):
        s = get(env, "s")
        if s is None or s.shape != (len(want), 1):
            return "shape"
        if not close(s.ravel(), want,
                     1e-9 * max(1.0, want.max(initial=0))):
            return f"s={s.ravel()} want {want}"
        if np.any(np.diff(s.ravel()) > 1e-12 * scale(s)):
            return "not descending"
        return None
    check("svd_values", f"s=svd({mat_src(A)});", val)


def gen_svd_factors(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    econ = rng.random() < 0.5
    A = rand_mat(rng, m, n, cplx=rng.random() < 0.3)
    if rng.random() < 0.2:
        A = rand_mat(rng, m, 1) @ rand_mat(rng, 1, n)
    opt = ",'econ'" if econ else ""
    def val(env, A=A, m=m, n=n, econ=econ):
        U, S, V = get(env, "U"), get(env, "S"), get(env, "V")
        us, ss, vs = svd_shapes(m, n, econ)
        if U is None or S is None or V is None or (
                U.shape, S.shape, V.shape) != (us, ss, vs):
            return f"shapes {None if U is None else U.shape} {None if S is None else S.shape} {None if V is None else V.shape}"
        if not close(U @ S @ V.conj().T, A, 1e-9 * scale(A)):
            return "reconstruction"
        if not orth_cols(U) or not orth_cols(V):
            return "not unitary"
        d = np.diag(S)
        if np.any(d < -1e-12) or np.any(np.diff(d) > 1e-10):
            return f"S diag {d}"
        if not close(S, np.diag(d) if S.shape[0] == S.shape[1]
                     else np.pad(np.diag(d),
                                 ((0, S.shape[0] - len(d)),
                                  (0, S.shape[1] - len(d)))),
                     1e-10 * scale(S)):
            return "S not diagonal"
        return None
    check("svd_factors", f"[U,S,V]=svd({mat_src(A)}{opt});", val)


def gen_svd_zero_form(rng):
    m, n = rng.choice([(5, 2), (4, 3), (2, 5), (3, 4),
                       (1, 4), (4, 1), (3, 3)])
    A = rand_mat(rng, m, n)
    econ = m > n  # svd(A,0): econ iff m > n, else full
    def val(env, A=A, m=m, n=n, econ=econ):
        U, S, V = get(env, "U"), get(env, "S"), get(env, "V")
        if U is None or S is None or V is None or (
                U.shape, S.shape, V.shape) != svd_shapes(m, n, econ):
            return f"shapes {None if U is None else U.shape} {None if S is None else S.shape} {None if V is None else V.shape} want {svd_shapes(m, n, econ)}"
        if not close(U @ S @ V.conj().T, A, 1e-9 * scale(A)):
            return "reconstruction"
        return None
    check("svd_zero_form", f"[U,S,V]=svd({mat_src(A)},0);", val)


def gen_svd_outputform(rng):
    m, n = rng.randint(2, 5), rng.randint(2, 5)
    A = rand_mat(rng, m, n)
    want = np.linalg.svd(A, compute_uv=False)
    variant = rng.randint(0, 4)
    def val(env, A=A, m=m, n=n, want=want, variant=variant):
        S = get(env, "S") if variant != 4 else get(env, "s")
        if variant in (0, 2, 3, 4):
            if S is None or S.shape != (min(m, n), 1):
                return f"vector shape {None if S is None else S.shape}"
            if not close(S.ravel(), want, 1e-9 * scale(A)):
                return "values"
        else:
            if S is None or S.shape != (m, n):
                return f"matrix shape {None if S is None else S.shape}"
            if not close(np.diag(S), want[:min(m, n)],
                         1e-9 * scale(A)):
                return "values"
        if variant in (0, 2, 3):
            U, V = get(env, "U"), get(env, "V")
            if U is None or V is None:
                return "U/V missing"
            k = min(m, n)
            Sm = np.zeros((U.shape[1], V.shape[1]))
            np.fill_diagonal(Sm, S.ravel())
            if not close(U @ Sm @ V.conj().T, A,
                         1e-9 * scale(A)):
                return "reconstruction"
        return None
    srcs = [
        f"[U,S,V]=svd({mat_src(A)},'vector');",
        f"S=svd({mat_src(A)},'matrix');",
        f"[U,S,V]=svd({mat_src(A)},'econ','vector');",
        f"[U,S,V]=svd({mat_src(A)},0,'vector');",
        f"s=svd({mat_src(A)},'vector');",
    ]
    check("svd_outputform", srcs[variant], val)


def gen_svd_edge(rng):
    variant = rng.randint(0, 8)
    def shapes_val(us, ss, vs):
        def val(env):
            U, S, V = get(env, "U"), get(env, "S"), get(env, "V")
            if U is None or S is None or V is None or (
                    U.shape, S.shape, V.shape) != (us, ss, vs):
                return "shapes"
            return None
        return val
    cases = [
        ("[U,S,V]=svd(zeros(0,3));",
         shapes_val((0, 0), (0, 3), (3, 3))),
        ("[U,S,V]=svd(zeros(3,0),'econ');",
         shapes_val((3, 0), (0, 0), (0, 0))),
        ("s=svd(zeros(0,3));", lambda e: None if
         get(e, "s").shape == (0, 1) else "shape"),
        ("[U,S,V]=svd(-3);", lambda e: None if close(
            get(e, "S"), [[3.0]], 1e-12) and close(
            get(e, "U") @ get(e, "S") @ get(e, "V").T,
            [[-3.0]], 1e-12) else "scalar"),
        ("s=svd([NaN 1;2 3]);", "error"),
        ("s=svd([Inf 1;2 3]);", "error"),
        (f"s=svd({mat_src(rand_mat(rng, 2, 2))},'bogus');",
         "error"),
        (f"[a,b,c,d]=svd({mat_src(rand_mat(rng, 2, 2))});",
         "error"),
        ("s=svd();", "error"),
    ]
    src, val = cases[variant]
    check("svd_edge_error", src, val)


# ----------------------------------------------------------------- qr

def qr_shapes(m, n, econ):
    k = min(m, n) if econ else m
    return (m, k), (k, n)


def gen_qr_factors(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    A = rand_mat(rng, m, n, cplx=rng.random() < 0.3)
    variant = rng.choice(["full", "econ", "ronly", "ronly_econ"])
    def val(env, A=A, m=m, n=n, variant=variant):
        if variant.startswith("ronly"):
            R = get(env, "R")
            k = min(m, n) if variant == "ronly_econ" else m
            if R is None or R.shape != (k, n):
                return f"R shape {None if R is None else R.shape}"
            if not upper_trap(R):
                return "R not upper"
            if not close(R.conj().T @ R, A.conj().T @ A,
                         1e-8 * scale(A) ** 2):
                return "R'*R != A'*A"
            return None
        Q, R = get(env, "Q"), get(env, "R")
        qs, rs = qr_shapes(m, n, variant == "econ")
        if Q is None or R is None or (Q.shape, R.shape) != (qs, rs):
            return "shapes"
        if not close(Q @ R, A, 1e-9 * scale(A)):
            return "reconstruction"
        if not orth_cols(Q):
            return "Q not orthonormal"
        if not upper_trap(R):
            return "R not upper"
        return None
    srcs = {
        "full": f"[Q,R]=qr({mat_src(A)});",
        "econ": f"[Q,R]=qr({mat_src(A)},'econ');",
        "ronly": f"R=qr({mat_src(A)});",
        "ronly_econ": f"R=qr({mat_src(A)},'econ');",
    }
    check("qr_factors", srcs[variant], val)


def gen_qr_pivot(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    A = rand_mat(rng, m, n, cplx=rng.random() < 0.25)
    if rng.random() < 0.25:
        A[:, -1] = A[:, 0] * rng.uniform(-2, 2)  # rank deficient
    variant = rng.choice(["matrix", "vector", "econ_matrix",
                          "econ_vector"])
    econ = variant.startswith("econ")
    def val(env, A=A, m=m, n=n, variant=variant, econ=econ):
        Q, R, P = get(env, "Q"), get(env, "R"), get(env, "P")
        qs, rs = qr_shapes(m, n, econ)
        if Q is None or R is None or P is None \
                or (Q.shape, R.shape) != (qs, rs):
            return "shapes"
        if variant.endswith("vector"):
            if not is_perm_vec(P, n):
                return f"P not perm vector {P.shape}"
            Ap = A[:, [int(v) - 1 for v in P.ravel()]]
        else:
            if not is_perm_mat(P, n):
                return "P not perm matrix"
            Ap = A @ P
        if not close(Q @ R, Ap, 1e-9 * scale(A)):
            return "A*P != Q*R"
        if not orth_cols(Q) or not upper_trap(R):
            return "Q/R form"
        d = np.abs(np.diag(R))
        if np.any(np.diff(d) > 1e-9 * scale(A)):
            return f"abs(diag(R)) not decreasing {d}"
        return None
    opt = {"matrix": "", "vector": ",'vector'",
           "econ_matrix": ",'econ','matrix'",
           "econ_vector": ",'econ','vector'"}[variant]
    check("qr_pivot", f"[Q,R,P]=qr({mat_src(A)}{opt});", val)


def gen_qr_forms(rng):
    m, n = rng.choice([(5, 2), (4, 3), (2, 5), (3, 3)])
    A = rand_mat(rng, m, n)
    variant = rng.randint(0, 3)
    def val(env, A=A, m=m, n=n, variant=variant):
        Q, R = get(env, "Q"), get(env, "R")
        qs, rs = qr_shapes(m, n, True)
        if Q is None or R is None or (Q.shape, R.shape) != (qs, rs):
            return "econ shapes"
        if variant == 3:
            return None if close(Q @ R, A, 1e-9 * scale(A)) \
                else "reconstruction"
        P = get(env, "P")
        if P is None:
            return "P missing"
        if variant in (0, 2):
            if not is_perm_vec(P, n):
                return f"P should be vector, shape {P.shape}"
            Ap = A[:, [int(v) - 1 for v in P.ravel()]]
        else:
            if not is_perm_mat(P, n):
                return "P should be matrix"
            Ap = A @ P
        if not close(Q @ R, Ap, 1e-9 * scale(A)):
            return "reconstruction"
        return None
    srcs = [
        f"[Q,R,P]=qr({mat_src(A)},0);",          # econ + vector
        f"[Q,R,P]=qr({mat_src(A)},'matrix');",   # full + matrix
        f"[Q,R,P]=qr({mat_src(A)},'econ','vector');",
        f"[Q,R]=qr({mat_src(A)},0);",
    ]
    # variant 1 is full, not econ: adjust validator shapes
    if variant == 1:
        def val(env, A=A, m=m, n=n):
            Q, R, P = get(env, "Q"), get(env, "R"), get(env, "P")
            if Q is None or R is None or P is None or (
                    Q.shape, R.shape) != ((m, m), (m, n)):
                return "full shapes"
            if not is_perm_mat(P, n):
                return "P should be matrix"
            if not close(Q @ R, A @ P, 1e-9 * scale(A)):
                return "reconstruction"
            return None
    check("qr_forms", srcs[variant], val)


def gen_qr_edge(rng):
    variant = rng.randint(0, 8)
    def nan_val(env):
        Q, R = get(env, "Q"), get(env, "R")
        if Q is None or R is None:
            return "missing"
        if not (np.any(np.isnan(Q)) or np.any(np.isnan(R))):
            return "no NaN in factors"
        return None
    cases = [
        ("[Q,R,P]=qr(zeros(0,3),'vector');", lambda e: None if
         get(e, "Q").shape == (0, 0) and get(e, "R").shape == (0, 3)
         and is_perm_vec(get(e, "P"), 3) else "shapes"),
        ("[Q,R,P]=qr(zeros(3,0));", lambda e: None if
         get(e, "Q").shape == (3, 3) and get(e, "R").shape == (3, 0)
         and get(e, "P").shape == (0, 0) else "shapes"),
        ("[Q,R]=qr(zeros(0,3),'econ');", lambda e: None if
         get(e, "Q").shape == (0, 0)
         and get(e, "R").shape == (0, 3) else "shapes"),
        ("[Q,R,P]=qr(zeros(3));", lambda e: None if
         close(get(e, "R"), np.zeros((3, 3)), 1e-12)
         and orth_cols(get(e, "Q")) else "zero"),
        ("[Q,R]=qr(-3);", lambda e: None if close(
            get(e, "Q") @ get(e, "R"), [[-3.0]], 1e-12)
            else "scalar"),
        ("[Q,R]=qr([NaN 1;2 3]);", nan_val),
        ("[Q,R]=qr([Inf 1;2 3]);", nan_val),
        (f"[Q,R]=qr({mat_src(rand_mat(rng, 2, 2))},'bogus');",
         "error"),
        (f"[a,b,c,d]=qr({mat_src(rand_mat(rng, 2, 2))});",
         "error"),
    ]
    src, val = cases[variant]
    check("qr_edge", src, val)


# ----------------------------------------------------------------- lu

def lu_shapes(m, n):
    k = min(m, n)
    return (m, k), (k, n)


def gen_lu_factors(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    A = rand_mat(rng, m, n, cplx=rng.random() < 0.25)
    if rng.random() < 0.2:
        A[-1, :] = A[0, :] * 2  # singular-ish rows
    variant = rng.choice(["three", "two", "vector", "one",
                          "matrix"])
    def val(env, A=A, m=m, n=n, variant=variant):
        L, U = get(env, "L"), get(env, "U")
        ls, us = lu_shapes(m, n)
        if variant == "one":
            Y = get(env, "Y")
            if Y is None or Y.shape != (m, n) or L is None \
                    or U is None:
                return "Y shape"
            want = np.zeros((m, n), dtype=np.result_type(Y, float))
            want[:ls[0], :ls[1]] += np.tril(L, -1)
            want[:us[0], :us[1]] += U
            if not close(Y, want, 1e-10 * scale(A)):
                return "combined != tril(L,-1)+U"
            return None
        if L is None or U is None or (L.shape, U.shape) != (ls, us):
            return f"L/U shapes {None if L is None else L.shape} {None if U is None else U.shape}"
        if not upper_trap(U):
            return "U not upper"
        if variant == "two":
            if not close(L @ U, A, 1e-9 * scale(A)):
                return "L*U != A"
            return None
        if not lower_trap(L):
            return "L not lower"
        k = min(m, n)
        if not close(np.diag(L)[:k], np.ones(k), 1e-12):
            return "L not unit diagonal"
        # LAPACK partial pivoting bounds multipliers by 1 for
        # real A; complex pivoting compares |re|+|im|, so the
        # magnitude bound there is sqrt(2).
        bound = math.sqrt(2) if np.iscomplexobj(A) else 1.0
        if np.max(np.abs(np.tril(L, -1)), initial=0) \
                > bound + 1e-9:
            return "multiplier over pivot bound"
        P = get(env, "P")
        if variant == "vector":
            if not is_perm_vec(P, m):
                return "p not perm vector"
            Ap = A[[int(v) - 1 for v in P.ravel()], :]
        else:
            if not is_perm_mat(P, m):
                return "P not perm matrix"
            Ap = P @ A
        if not close(L @ U, Ap, 1e-9 * scale(A)):
            return "P*A != L*U"
        return None
    srcs = {
        "three": f"[L,U,P]=lu({mat_src(A)});",
        "two": f"[L,U]=lu({mat_src(A)});",
        "vector": f"[L,U,P]=lu({mat_src(A)},'vector');",
        "one": f"Y=lu({mat_src(A)});[L,U,P]=lu({mat_src(A)});",
        "matrix": f"[L,U,P]=lu({mat_src(A)},'matrix');",
    }
    check("lu_factors", srcs[variant], val)


def gen_lu_edge(rng):
    variant = rng.randint(0, 9)
    def nan_val(env):
        L, U = get(env, "L"), get(env, "U")
        if L is None or U is None:
            return "missing"
        if not (np.any(np.isnan(L)) or np.any(np.isnan(U))):
            return "no NaN in factors"
        return None
    cases = [
        ("[L,U,P]=lu(zeros(0,3));", lambda e: None if
         get(e, "L").shape == (0, 0) and get(e, "U").shape == (0, 3)
         and get(e, "P").shape == (0, 0) else "shapes"),
        ("[L,U,P]=lu(zeros(3,0));", lambda e: None if
         get(e, "L").shape == (3, 0) and get(e, "U").shape == (0, 0)
         and close(get(e, "P"), np.eye(3), 0) else "shapes"),
        ("[L,U,p]=lu(zeros(3,0),'vector');", lambda e: None if
         get(e, "L").shape == (3, 0)
         and is_perm_vec(get(e, "p"), 3) else "shapes"),
        ("Y=lu(zeros(0,3));", lambda e: None if
         get(e, "Y").shape == (0, 3) else "shape"),
        ("[L,U,P]=lu([]);", lambda e: None if all(
            get(e, k).shape == (0, 0) for k in "LUP") else "shapes"),
        ("[L,U,P]=lu(zeros(3));", lambda e: None if close(
            get(e, "U"), np.zeros((3, 3)), 1e-12)
            and close(get(e, "L"), np.eye(3), 1e-12) else "zero"),
        ("[L,U]=lu([NaN 1;2 3]);", nan_val),
        ("[L,U]=lu([Inf 1;2 3]);", nan_val),
        (f"[L,U]=lu({mat_src(rand_mat(rng, 2, 2))},'bogus');",
         "error"),
        (f"[a,b,c,d]=lu({mat_src(rand_mat(rng, 2, 2))});",
         "error"),
    ]
    src, val = cases[variant]
    check("lu_edge", src, val)


# --------------------------------------------------------------- chol

def gen_chol_factors(rng):
    n = rng.randint(1, 6)
    cplx = rng.random() < 0.3
    A = spd(rng, n, cplx=cplx)
    variant = rng.choice(["upper", "lower", "flag_upper",
                          "flag_lower", "triangle"])
    Ain = A.copy()
    if variant == "triangle":
        # Ignored triangle replaced by garbage: chol reads
        # only the named triangle.
        lower = rng.random() < 0.5
        G = rand_mat(rng, n, n, scale=100)
        if lower:
            Ain = np.tril(A) + np.triu(G, 1)
        else:
            Ain = np.triu(A) + np.tril(G, -1)
        variant = "lower" if lower else "upper"
    lower = "lower" in variant
    opt = ",'lower'" if lower else (
        ",'upper'" if variant == "flag_upper" else "")
    lhs = "[R,p]" if variant.startswith("flag") else "R"
    def val(env, A=A, n=n, lower=lower, variant=variant):
        R = get(env, "R")
        if R is None or R.shape != (n, n):
            return "shape"
        if lower:
            if not lower_trap(R) or not close(
                    R @ R.conj().T, A, 1e-9 * scale(A)):
                return "L*L' != A"
        else:
            if not upper_trap(R) or not close(
                    R.conj().T @ R, A, 1e-9 * scale(A)):
                return "R'*R != A"
        d = np.diag(R)
        if np.any(np.abs(np.imag(d)) > 1e-12) \
                or np.any(np.real(d) <= 0):
            return f"diag not positive {d}"
        if variant.startswith("flag"):
            p = get(env, "p")
            if p is None or p[0, 0] != 0:
                return "flag != 0"
        return None
    check("chol_factors", f"{lhs}=chol({mat_src(Ain)}{opt});", val)


def gen_chol_fail(rng):
    n = rng.randint(2, 6)
    q = rng.randint(0, n - 1)  # good leading block; flag = q+1
    A = sym_of(rand_mat(rng, n, n))
    if q:
        A[:q, :q] = spd(rng, q)
    A[q, q] = -abs(rng.gauss(0, 1)) - 0.5
    if rng.random() < 0.3:
        A = np.diag([rng.uniform(0.5, 3) for _ in range(q)]
                    + [rng.choice([0.0, -1.0])]
                    + [rng.uniform(-2, 2)
                       for _ in range(n - q - 1)])
    lower = rng.random() < 0.5
    one_out = rng.random() < 0.25
    opt = ",'lower'" if lower else ""
    def val(env, A=A, q=q, lower=lower):
        R, p = get(env, "R"), get(env, "p")
        if p is None or p[0, 0] != q + 1:
            return f"flag {None if p is None else p[0,0]} want {q+1}"
        if R is None or R.shape != (q, q):
            return f"R shape {None if R is None else R.shape} want {(q,q)}"
        if q:
            lead = A[:q, :q]
            got = R @ R.conj().T if lower else R.conj().T @ R
            if not close(got, lead, 1e-9 * scale(lead)):
                return "leading factor"
            if np.any(np.real(np.diag(R)) <= 0):
                return "diag not positive"
        return None
    if one_out:
        check("chol_fail", f"R=chol({mat_src(A)}{opt});", "error")
    else:
        check("chol_fail", f"[R,p]=chol({mat_src(A)}{opt});", val)


def gen_chol_edge(rng):
    variant = rng.randint(0, 7)
    cases = [
        ("[R,p]=chol([]);", lambda e: None if
         get(e, "R").shape == (0, 0)
         and get(e, "p")[0, 0] == 0 else "empty"),
        ("R=chol(4);", lambda e: None if close(
            get(e, "R"), [[2.0]], 1e-12) else "scalar"),
        ("[R,p]=chol(-4);", lambda e: None if
         get(e, "p")[0, 0] == 1
         and get(e, "R").shape == (0, 0) else "neg scalar"),
        ("[R,p]=chol([NaN 0;0 1]);", lambda e: None if
         get(e, "p")[0, 0] >= 1 else "NaN flag"),
        (f"R=chol({mat_src(rand_mat(rng, 2, 3))});", "error"),
        (f"R=chol({mat_src(spd(rng, 2))},'bogus');", "error"),
        (f"[a,b,c]=chol({mat_src(spd(rng, 2))});", "error"),
        (f"R=chol({mat_src(spd(rng, 2))},'vector');", "error"),
    ]
    src, val = cases[variant]
    check("chol_edge", src, val)


# ------------------------------------------------------- pinv/rank/cond

def matlab_tol(A, sv):
    if len(sv) == 0 or sv[0] == 0:
        return max(A.shape) * 5e-324
    return max(A.shape) * float(np.spacing(sv[0]))


def pinv_expected(A, tol=None):
    U, sv, Vt = np.linalg.svd(A, full_matrices=False)
    if tol is None:
        tol = matlab_tol(A, sv)
    keep = sv >= tol  # smaller than tol is zero; == kept
    if not np.any(keep):
        return np.zeros((A.shape[1], A.shape[0]),
                        dtype=np.result_type(A, float))
    return (Vt.conj().T[:, keep] * (1.0 / sv[keep])) \
        @ U.conj().T[keep, :]


def gen_pinv_values(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    cplx = rng.random() < 0.4
    A = rand_mat(rng, m, n, cplx=cplx)
    if rng.random() < 0.25:
        A = rand_mat(rng, m, 1, cplx=cplx) \
            @ rand_mat(rng, 1, n, cplx=cplx)
    use_tol = rng.random() < 0.6
    tol = rng.choice([1e-6, 1e-3, 0.05, 0.3])
    want = pinv_expected(A, tol if use_tol else None)
    def val(env, A=A, want=want):
        B = get(env, "B")
        if B is None or B.shape != want.shape:
            return "shape"
        if not close(B, want, 1e-8 * max(1.0, scale(want))):
            return f"B={B} want {want}"
        # Moore-Penrose identity only when tol truncated no
        # nonzero singular value.
        if close(A @ want @ A, A, 1e-8 * scale(A)) and not close(
                A @ B @ A, A, 1e-8 * scale(A)):
            return "A*B*A != A"
        return None
    src = f"B=pinv({mat_src(A)},{tol!r});" if use_tol \
        else f"B=pinv({mat_src(A)});"
    check("pinv_values", src, val)


def gen_pinv_default_tol(rng):
    variant = rng.randint(0, 2)
    if variant == 0:
        # smax in (1,2): MATLAB tol = 2*eps(smax) = 4.44e-16,
        # NumPy rcond cutoff = 1e-15*smax -- sv between them
        # is kept by MATLAB, dropped by NumPy.
        smax = rng.uniform(1.1, 1.9)
        s = rng.uniform(5e-16, 9e-16)
        A = np.diag([smax, s])
    elif variant == 1:
        # Large n: MATLAB tol = n*eps(1) grows past NumPy's
        # fixed 1e-15 cutoff -- sv between them is dropped
        # by MATLAB, kept by NumPy.
        n = rng.randint(30, 80)
        s = 0.5 * n * EPS
        d = np.ones(n)
        d[1] = s
        A = np.diag(d)
    else:
        # Rotated version of variant 0.
        smax = rng.uniform(1.1, 1.9)
        s = rng.uniform(5e-16, 9e-16)
        Q, _ = np.linalg.qr(rand_mat(rng, 3, 3))
        A = Q @ np.diag([smax, s, 0.5]) @ Q.T
    want = pinv_expected(A)
    def val(env, want=want):
        B = get(env, "B")
        if B is None or not close(
                B, want, 1e-6 * max(1.0, scale(want))):
            return f"B diag-ish {None if B is None else np.diag(B)} want {np.diag(want)}"
        return None
    check("pinv_default_tol", f"B=pinv({mat_src(A)});", val)


def gen_pinv_boundary(rng):
    d1 = rng.uniform(1.5, 4)
    d2 = rng.choice([0.5, 0.25, 0.1, 2.0])
    A = np.diag([d1, d2])
    variant = rng.randint(0, 2)
    tol = [d2, d2 * 1.0000001, d1][variant]
    want = pinv_expected(A, tol)
    def val(env, want=want):
        B = get(env, "B")
        if B is None or not close(B, want, 1e-10):
            return f"B={None if B is None else np.diag(B)} want {np.diag(want)}"
        return None
    check("pinv_boundary", f"B=pinv({mat_src(A)},{tol!r});", val)


def gen_rank_values(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    A = rand_mat(rng, m, n, cplx=rng.random() < 0.25)
    if rng.random() < 0.3:
        r = rng.randint(0, min(m, n))
        A = rand_mat(rng, m, r) @ rand_mat(rng, r, n) \
            if r else np.zeros((m, n))
    sv = np.linalg.svd(A, compute_uv=False)
    use_tol = rng.random() < 0.5
    tol = rng.choice([1e-8, 1e-4, 0.05, 0.5])
    if use_tol:
        want = int(np.sum(sv > tol))
    else:
        want = int(np.sum(sv > matlab_tol(A, sv)))
    def val(env, want=want):
        r = get(env, "r")
        if r is None or r[0, 0] != want:
            return f"r={None if r is None else r[0,0]} want {want}"
        return None
    src = f"r=rank({mat_src(A)},{tol!r});" if use_tol \
        else f"r=rank({mat_src(A)});"
    check("rank_values", src, val)


def gen_rank_default_tol(rng):
    # eps(smax) vs smax*eps: with smax in (1,2) MATLAB's
    # tol = n*eps(smax) is smaller than NumPy's
    # smax*n*eps by the factor smax.
    if rng.random() < 0.5:
        smax = rng.uniform(1.2, 1.95)
        s = 2 * EPS * math.sqrt(smax)
        A = np.diag([smax, s])
    else:
        n = rng.randint(5, 40)
        smax = rng.uniform(1.2, 1.95)
        s = n * EPS * math.sqrt(smax)
        d = np.ones(n)
        d[0], d[1] = smax, s
        A = np.diag(d)
        Q, _ = np.linalg.qr(rand_mat(rng, n, n))
        A = Q @ A @ Q.T
    sv = np.linalg.svd(A, compute_uv=False)
    want = int(np.sum(sv > matlab_tol(A, sv)))
    def val(env, want=want):
        r = get(env, "r")
        if r is None or r[0, 0] != want:
            return f"r={None if r is None else r[0,0]} want {want}"
        return None
    check("rank_default_tol", f"r=rank({mat_src(A)});", val)


def gen_cond_values(rng):
    variant = rng.choice(["square_p", "rect2", "singular",
                          "diag", "scalar_vec"])
    if variant == "square_p":
        n = rng.randint(2, 6)
        A = rand_mat(rng, n, n, cplx=rng.random() < 0.25) \
            + n * np.eye(n)
        p = rng.choice([1, 2, "Inf", "'fro'"])
        want = float(abs(np.linalg.cond(
            A, {"Inf": np.inf, "'fro'": "fro"}.get(p, p))))
        src = f"c=cond({mat_src(A)},{p});"
    elif variant == "rect2":
        m, n = rng.randint(1, 6), rng.randint(1, 6)
        A = rand_mat(rng, m, n)
        sv = np.linalg.svd(A, compute_uv=False)
        want = float(sv[0] / sv[-1]) if sv[-1] > 0 else np.inf
        src = f"c=cond({mat_src(A)});"
    elif variant == "singular":
        n = rng.randint(2, 5)
        A = rand_mat(rng, n, 1) @ rand_mat(rng, 1, n)
        p = rng.choice(["", ",1", ",Inf", ",'fro'"])
        want = np.inf
        src = f"c=cond({mat_src(A)}{p});"
    elif variant == "diag":
        d = [10.0 ** rng.uniform(-6, 6)
             for _ in range(rng.randint(2, 5))]
        A = np.diag(d)
        want = max(d) / min(d)
        src = f"c=cond({mat_src(A)});"
    else:
        A = rng.choice([np.array([[3.0, 4.0]]),
                        np.array([[3.0], [4.0]]),
                        np.array([[5.0]]), np.array([[0.0]])])
        want = 1.0 if np.any(A) else np.inf
        src = f"c=cond({mat_src(A)});"
    def val(env, want=want):
        c = get(env, "c")
        if c is None:
            return "missing"
        got = float(np.real(c[0, 0]))
        if math.isinf(want):
            return None if math.isinf(got) else f"c={got} want Inf"
        if abs(got - want) > 1e-8 * want:
            return f"c={got} want {want}"
        return None
    check("cond_values", src, val)


def gen_cond_edge(rng):
    variant = rng.randint(0, 9)
    def scalar_want(want):
        def val(env):
            c = get(env, "c")
            if c is None:
                return "missing"
            got = float(np.real(c[0, 0]))
            if math.isnan(want):
                return None if math.isnan(got) else f"c={got} want NaN"
            if abs(got - want) > 1e-9 * max(1.0, abs(want)):
                return f"c={got} want {want}"
            return None
        return val
    A = rand_mat(rng, 3, 2)
    cases = [
        ("c=cond([]);", scalar_want(0.0)),
        ("c=cond(zeros(0,3));", scalar_want(0.0)),
        ("c=cond([NaN 1;2 3]);", scalar_want(np.nan)),
        ("c=cond([Inf 1;2 3],1);", scalar_want(np.nan)),
        ("c=cond(diag([1 1e-17]));", scalar_want(1e17)),
        ("c=cond(diag([1 1e-17]),1);", scalar_want(1e17)),
        (f"c=cond({mat_src(A)},1);", "error"),
        (f"c=cond({mat_src(A)},'fro');", "error"),
        (f"c=cond({mat_src(rand_mat(rng, 2, 2))},3);", "error"),
        ("B=pinv([NaN 1;2 3]);", lambda e: None if
         get(e, "B") is not None and get(e, "B").shape == (2, 2)
         and np.all(np.isnan(get(e, "B"))) else "pinv NaN"),
    ]
    src, val = cases[variant]
    # pinv nonfinite rides in this generator but is its own class
    cls = "pinv_nonfinite" if variant == 9 else "cond_edge"
    if variant == 9 and rng.random() < 0.5:
        src = "B=pinv([Inf 1;2 3]);"
    check(cls, src, val)


def gen_string_options(rng):
    A = spd(rng, 3)
    variant = rng.randint(0, 7)
    cases = [
        (f'[V,d]=eig({mat_src(A)},"vector");',
         lambda e: None if get(e, "d").shape == (3, 1)
         else "shape"),
        (f'[U,S,V]=svd({mat_src(A)},"econ");',
         lambda e: None if get(e, "S").shape == (3, 3)
         else "shape"),
        (f'[Q,R]=qr({mat_src(A)},"econ");',
         lambda e: None if get(e, "Q").shape == (3, 3)
         else "shape"),
        (f'[L,U,p]=lu({mat_src(A)},"vector");',
         lambda e: None if is_perm_vec(get(e, "p"), 3)
         else "shape"),
        (f'R=chol({mat_src(A)},"lower");',
         lambda e: None if lower_trap(get(e, "R")) else "form"),
        (f'c=cond({mat_src(A)},"fro");',
         lambda e: None if get(e, "c") is not None else "missing"),
        (f'[V,D]=eig({mat_src(A)},"nobalance");',
         lambda e: None if get(e, "D").shape == (3, 3)
         else "shape"),
        (f'[Q,R,p]=qr({mat_src(A)},"vector");',
         lambda e: None if is_perm_vec(get(e, "p"), 3)
         else "shape"),
    ]
    src, val = cases[variant]
    check("string_options", src, val)


def gen_errors_misc(rng):
    A = rand_mat(rng, 3, 3)
    variant = rng.randint(0, 10)
    cases = [
        "d=eig('abc');",
        "s=svd('abc');",
        f"[a,b]=rank({mat_src(A)});",
        f"[a,b]=pinv({mat_src(A)});",
        f"[a,b]=cond({mat_src(A)});",
        f"B=pinv({mat_src(A)},[1 2]);",
        f"r=rank({mat_src(A)},[1 2]);",
        f"c=cond({mat_src(A)},[1 2]);",
        "r=rank();",
        f"d=eig({mat_src(A)},{mat_src(A)},{mat_src(A)});",
        "r=rank([Inf 1;2 3]);",
    ]
    check("errors_misc", cases[variant], "error")


GENS = [
    (gen_eig_values, 120),
    (gen_eig_pair, 100),
    (gen_eig_forms, 80),
    (gen_eig_generalized, 100),
    (gen_eig_algorithm, 50),
    (gen_eig_near_symmetric, 40),
    (gen_eig_edge, 60),
    (gen_svd_values, 90),
    (gen_svd_factors, 100),
    (gen_svd_zero_form, 40),
    (gen_svd_outputform, 60),
    (gen_svd_edge, 40),
    (gen_qr_factors, 110),
    (gen_qr_pivot, 90),
    (gen_qr_forms, 50),
    (gen_qr_edge, 50),
    (gen_lu_factors, 110),
    (gen_lu_edge, 60),
    (gen_chol_factors, 100),
    (gen_chol_fail, 70),
    (gen_chol_edge, 30),
    (gen_pinv_values, 90),
    (gen_pinv_default_tol, 50),
    (gen_pinv_boundary, 20),
    (gen_rank_values, 70),
    (gen_rank_default_tol, 40),
    (gen_cond_values, 90),
    (gen_cond_edge, 50),
    (gen_string_options, 60),
    (gen_errors_misc, 40),
]


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [210210, 2718, 42]
    grand_cases = grand_mism = 0
    for seed in seeds:
        rng = random.Random(seed)
        MISM.clear()
        CLASS_N.clear()
        for gen, n in GENS:
            for _ in range(n):
                gen(rng)
        cases = sum(CLASS_N.values())
        grand_cases += cases
        grand_mism += len(MISM)
        print(f"seed {seed}: {cases} cases, "
              f"{len(MISM)} mismatches")
        by_class = Counter(c for c, _, _ in MISM)
        for cls in sorted(CLASS_N):
            print(f"  {cls}: {by_class.get(cls, 0)}/{CLASS_N[cls]}")
        shown = Counter()
        for cls, src, why in MISM:
            if shown[cls] < 2:
                print(f"    [{cls}] {src[:160]} -> {why}")
                shown[cls] += 1
    print(f"TOTAL: {grand_mism}/{grand_cases} mismatches")
    return 1 if grand_mism else 0


if __name__ == "__main__":
    sys.exit(main())
