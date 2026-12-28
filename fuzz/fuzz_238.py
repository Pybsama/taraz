#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 238 (Lane 2) witness: sparse-matrix family
seeded differential fuzz.

Judged against SciPy sparse (csc_matrix / diags), dense
NumPy references for eigs/svds values, and the documented
MathWorks contract (pages read 2026-12-24), including the
sparse propagation rules: unary functions preserve
storage (chol/diag/sum/max named explicitly in the
MathWorks sparse-operations page), binary operators are
sparse when both operands are sparse, mixed results are
full unless the operation preserves sparsity (S.*F,
S&F, concatenation), A\\B takes the storage class of B,
and submatrix indexing preserves storage unless scalar.
spy/spparms judge the two names registered in
ext_fuzz238.py (undefined before it).  D1..D11 encode
the correct MATLAB behaviour for the eleven core-defect
classes catalogued in ext_fuzz238.py, so a mismatch
there is the defect itself, counted, never hidden.
Error cases for the new names require the documented
name in the message, so an "undefined function" error
cannot pass as a match.  A raw Python exception leaking
out of run_source is always a mismatch.

Excluded as unverified: sprand/sprandn exact nnz (the
contract is approximately density*m*n; shape, sparsity,
pattern for sprand(S) and value range are judged),
eigs/svds eigenvector signs and ordering (sorted values
and residuals judged), k >= n for eigs/svds, size-vector
forms speye([m n]) / sprand([m n], d), min/mean/prod/
any/all/sort/cumsum storage class, condest/normest,
explicit-zero storage beyond nzmax allocation (D2).

Run in this directory for the after state; run from a
copy without ext_fuzz238.py for the before state.
"""
import random
import sys
from collections import Counter

import numpy as np
from scipy import sparse as sp

import mr

SEEDS = (238238, 2718, 42)
MISM = []
CLASS_N = Counter()
CLASS_MISM = Counter()


def record(cls, seed, src, reason):
    CLASS_MISM[cls] += 1
    MISM.append((cls, seed, src, reason))


def as_num(v):
    if hasattr(v, "full"):
        v = v.full()
    return np.asarray(v, dtype=complex)


def check_close(cls, seed, src, expected, atol=1e-9):
    CLASS_N[cls] += 1
    try:
        got = as_num(mr.run_source(src).env["x"])
    except Exception as e:  # noqa: BLE001 - judged below
        record(cls, seed, src,
               f"{type(e).__name__}: {str(e)[:140]}")
        return
    exp = as_num(expected)
    if got.shape != exp.shape:
        record(cls, seed, src,
               f"shape {got.shape} != {exp.shape}")
        return
    err = np.max(np.abs(got - exp)) if got.size else 0.0
    if err > atol:
        record(cls, seed, src,
               f"max err {err:.3g}; got {got.ravel()[:4]} "
               f"exp {exp.ravel()[:4]}")


def check_pred(cls, seed, src, pred, label):
    CLASS_N[cls] += 1
    try:
        r = mr.run_source(src)
        ok = bool(pred(r.env, r.output))
    except Exception as e:  # noqa: BLE001 - judged below
        record(cls, seed, src,
               f"{type(e).__name__}: {str(e)[:140]}")
        return
    if not ok:
        record(cls, seed, src, label)


def check_err(cls, seed, src, needle=None):
    CLASS_N[cls] += 1
    try:
        mr.run_source(src)
    except mr.EvalError as e:
        if needle and needle not in str(e):
            record(cls, seed, src,
                   f"error lacks {needle!r}: {str(e)[:120]}")
        return
    except Exception as e:  # noqa: BLE001 - judged below
        record(cls, seed, src,
               f"raw {type(e).__name__}: {str(e)[:140]}")
        return
    record(cls, seed, src, "no error raised")


def fmt(v):
    if isinstance(v, complex):
        return f"({v.real!r}{v.imag:+}i)"
    return repr(float(v))


def mat(A):
    A = np.asarray(A)
    if A.size == 0:
        return f"zeros({A.shape[0]},{A.shape[1]})"
    return "[" + ";".join(
        " ".join(fmt(v) for v in row) for row in A) + "]"


def vec(v):
    return "[" + " ".join(fmt(x) for x in np.ravel(v)) + "]"


def rand_sparse(rng, m=None, n=None, density=0.45,
                complex_=False):
    m = m or rng.randint(1, 7)
    n = n or rng.randint(1, 7)
    A = np.zeros((m, n), dtype=complex if complex_ else float)
    for i in range(m):
        for j in range(n):
            if rng.random() < density:
                v = rng.choice([-3, -1.5, -1, 0.5, 1, 2, 4])
                A[i, j] = v + (1j * rng.choice([-2, 1, 3])
                               if complex_ else 0)
    return A


def run_seed(seed):
    rng = random.Random(seed)

    # ---- construction ----
    for t in range(48):
        m, n = rng.randint(1, 7), rng.randint(1, 7)
        k = rng.randint(0, 12)
        ii = [rng.randint(1, m) for _ in range(k)]
        jj = [rng.randint(1, n) for _ in range(k)]
        vv = [rng.choice([-2, -1, 0, 1, 3]) for _ in range(k)]
        ref = sp.csc_matrix(
            (vv, ([i - 1 for i in ii], [j - 1 for j in jj])),
            shape=(m, n)).toarray()
        form = t % 6
        if form == 0:
            src = (f"x=full(sparse({vec(ii)},{vec(jj)},"
                   f"{vec(vv)},{m},{n}));")
            check_close("construct", seed, src, ref)
        elif form == 1 and k:
            # inferred size = max(i) x max(j)
            ref2 = sp.csc_matrix(
                (vv, ([i - 1 for i in ii],
                      [j - 1 for j in jj]))).toarray()
            src = (f"x=full(sparse({vec(ii)},{vec(jj)},"
                   f"{vec(vv)}));")
            check_close("construct", seed, src, ref2)
        elif form == 2:
            src = f"x=full(sparse({mat(ref)}));"
            check_close("construct", seed, src, ref)
        elif form == 3 and k:
            # scalar v broadcast
            c = rng.choice([-2, 1, 5])
            ref3 = sp.csc_matrix(
                ([c] * k, ([i - 1 for i in ii],
                           [j - 1 for j in jj])),
                shape=(m, n)).toarray()
            src = (f"x=full(sparse({vec(ii)},{vec(jj)},{c},"
                   f"{m},{n}));")
            check_close("construct", seed, src, ref3)
        elif form == 4:
            A = rand_sparse(rng, m, n, complex_=True)
            src = f"x=full(sparse({mat(A)}));"
            check_close("construct", seed, src, A)
        elif form == 3:
            src = (f"x=full(sparse({vec(ii)},{vec(jj)},"
                   f"{vec(vv)},{m},{n}));")
            check_close("construct", seed, src, ref)
        else:
            src = (f"S=sparse({m},{n});"
                   f"x=[issparse(S) size(S) nnz(S)];")
            check_close("construct", seed, src,
                        [[1, m, n, 0]])

    # ---- queries: nnz/nonzeros/find/spones/full/nzmax ----
    for t in range(48):
        A = rand_sparse(rng)
        S = f"sparse({mat(A)})"
        csc = sp.csc_matrix(A)
        form = t % 6
        if form == 0:
            check_close("query", seed,
                        f"x=[nnz({S}) nzmax({S}) "
                        f"issparse({S}) issparse(full({S}))];",
                        [[csc.nnz, csc.nnz, 1, 0]])
        elif form == 1:
            # nonzeros: column-major order
            check_close("query", seed,
                        f"x=nonzeros({S});",
                        A.ravel(order="F")[
                            A.ravel(order="F") != 0].reshape(-1, 1)
                        if csc.nnz else np.zeros((0, 1)))
        elif form == 2:
            i, j = np.nonzero(A.T)  # column-major scan
            v = A[j, i]
            exp = (np.column_stack([j + 1, i + 1, v])
                   if csc.nnz else np.zeros((0, 3)))
            check_close("query", seed,
                        f"[i,j,v]=find({S});x=[i j v];", exp)
        elif form == 3:
            lin = np.flatnonzero(A.ravel(order="F")) + 1
            kk = rng.randint(1, 3)
            exp = lin[-kk:]
            exp = exp.reshape(1, -1) if A.shape[0] == 1 \
                else exp.reshape(-1, 1)
            if not csc.nnz:
                exp = np.zeros((1, 0)) if A.shape[0] == 1 \
                    else np.zeros((0, 1))
            check_close("query", seed,
                        f"x=find({S},{kk},'last');", exp)
        elif form == 4:
            check_close("query", seed,
                        f"x=full(spones({S}));",
                        (A != 0).astype(float))
        else:
            check_close("query", seed,
                        f"x=[size({S}) numel({S}) length({S})];",
                        [[A.shape[0], A.shape[1], A.size,
                          max(A.shape)]])

    # ---- spdiags ----
    for t in range(36):
        m, n = rng.randint(2, 7), rng.randint(2, 7)
        form = t % 3
        if form == 0:
            # construction: B columns are diagonals, padded
            # per the documented alignment (super-diagonals
            # from the lower part of the column when m>=n,
            # sub-diagonals from the upper part; mirrored
            # when m<n) -- reference built by extraction
            # round-trip through scipy diags instead: choose
            # A banded, extract B in Python by the same
            # documented padding, then construct in Taraz.
            A = rand_sparse(rng, m, n, 0.5)
            ds = sorted({j - i for i in range(m)
                         for j in range(n) if A[i, j] != 0})
            if not ds:
                ds = [0]
            L = min(m, n)
            B = np.zeros((L, len(ds)))
            for c, d in enumerate(ds):
                diag = np.diag(A, d)
                if m >= n:
                    # super: lower part; sub: upper part
                    if d > 0:
                        B[L - len(diag):, c] = diag
                    else:
                        B[:len(diag), c] = diag
                else:
                    if d > 0:
                        B[:len(diag), c] = diag
                    else:
                        B[L - len(diag):, c] = diag
            ref = np.zeros((m, n))
            for d in ds:
                ref += np.diag(np.diag(A, d), d) \
                    if m == n else _place_diag(m, n, d,
                                               np.diag(A, d))
            src = (f"x=full(spdiags({mat(B)},{vec(ds)},"
                   f"{m},{n}));")
            check_close("D5", seed, src, ref)
        elif form == 1:
            A = rand_sparse(rng, m, n, 0.5)
            ds = sorted({j - i for i in range(m)
                         for j in range(n) if A[i, j] != 0})
            if not ds:
                ds = [0]
                A[0, 0] = 1
            L = min(m, n)
            B = np.zeros((L, len(ds)))
            for c, d in enumerate(ds):
                diag = np.diag(A, d)
                if m >= n:
                    if d > 0:
                        B[L - len(diag):, c] = diag
                    else:
                        B[:len(diag), c] = diag
                else:
                    if d > 0:
                        B[:len(diag), c] = diag
                    else:
                        B[L - len(diag):, c] = diag
            src = f"[B,d]=spdiags(sparse({mat(A)}));x=B;"
            check_close("D5", seed, src, B)
        else:
            # tridiagonal second-difference style
            nn_ = rng.randint(2, 8)
            e = np.ones(nn_)
            ref = (np.diag(-2 * e) + np.diag(e[:-1], 1)
                   + np.diag(e[:-1], -1))
            src = (f"e=ones({nn_},1);"
                   f"x=full(spdiags([e -2*e e],-1:1,"
                   f"{nn_},{nn_}));")
            check_close("D5", seed, src, ref)

    # ---- generators / pattern tools ----
    for t in range(42):
        form = t % 7
        if form == 0:
            m, n = rng.randint(0, 6), rng.randint(0, 6)
            check_close("generators", seed,
                        f"S=speye({m},{n});"
                        f"x=[issparse(S) nnz(S)];"
                        f"y=full(S);",
                        [[1, min(m, n)]])
            check_close("generators", seed,
                        f"x=full(speye({m},{n}));",
                        np.eye(m, n))
        elif form == 1:
            m, n = rng.randint(2, 9), rng.randint(2, 9)
            dens = rng.choice([0, 0.25, 0.5, 1])
            src = (f"rng({seed + t});S=sprand({m},{n},"
                   f"{dens});v=nonzeros(S);"
                   f"x=[issparse(S) size(S) nnz(S) "
                   f"min([v;1]) max([v;0])];")
            check_pred("generators", seed, src,
                       lambda env, out, m=m, n=n, d=dens:
                       env["x"][0, 0] == 1
                       and list(env["x"][0, 1:3]) == [m, n]
                       and abs(env["x"][0, 3] - d * m * n)
                       <= max(2, 0.35 * m * n)
                       and 0 < env["x"][0, 4]
                       and env["x"][0, 5] < 1,
                       "sprand shape/nnz/range")
        elif form == 2:
            A = rand_sparse(rng)
            if not np.any(A):
                A[0, 0] = 1
            src = (f"rng({seed + t});"
                   f"S=sprandn(sparse({mat(A)}));"
                   f"x=[issparse(S) nnz(S)];"
                   f"y=full(spones(S));")
            check_pred("generators", seed, src,
                       lambda env, out, A=A:
                       env["x"][0, 0] == 1
                       and env["x"][0, 1] == np.count_nonzero(A)
                       and np.array_equal(
                           np.asarray(env["y"]),
                           (A != 0).astype(float)),
                       "sprandn(S) pattern")
        elif form == 3:
            A = rand_sparse(rng)
            src = (f"x=full(spfun(@(v) v.^2+1,"
                   f"sparse({mat(A)})));")
            ref = np.where(A != 0, A ** 2 + 1, 0)
            check_close("generators", seed, src, ref)
        elif form == 4:
            m, n, k = (rng.randint(1, 6), rng.randint(1, 6),
                       rng.randint(0, 9))
            check_close("generators", seed,
                        f"S=spalloc({m},{n},{k});"
                        f"x=[issparse(S) size(S) nnz(S)];",
                        [[1, m, n, 0]])
        elif form == 5:
            m, n = rng.randint(1, 6), rng.randint(1, 6)
            k = rng.randint(1, 8)
            rows = [[rng.randint(1, m), rng.randint(1, n),
                     rng.choice([-2, 1, 3])] for _ in range(k)]
            ref = sp.csc_matrix(
                ([r[2] for r in rows],
                 ([r[0] - 1 for r in rows],
                  [r[1] - 1 for r in rows])),
                shape=(m, n)).toarray() \
                if max(r[0] for r in rows) == m and \
                max(r[1] for r in rows) == n else None
            # spconvert size = max index; compare full only
            ref = sp.csc_matrix(
                ([r[2] for r in rows],
                 ([r[0] - 1 for r in rows],
                  [r[1] - 1 for r in rows]))).toarray()
            check_close("generators", seed,
                        f"x=full(spconvert({mat(rows)}));", ref)
        else:
            nn_ = rng.randint(2, 7)
            src = (f"rng({seed + t});"
                   f"S=sprandsym({nn_},0.5);"
                   f"x=[issparse(S) "
                   f"max(max(abs(full(S-S'))))];")
            check_pred("generators", seed, src,
                       lambda env, out:
                       env["x"][0, 0] == 1
                       and env["x"][0, 1] < 1e-12,
                       "sprandsym symmetric sparse")

    # ---- arithmetic / concatenation / transpose ----
    for t in range(72):
        form = t % 12
        if form in (0, 1, 2, 3):
            A = rand_sparse(rng)
            B = rand_sparse(rng, A.shape[0], A.shape[1])
            op, ref = [("+", A + B), ("-", A - B),
                       (".*", A * B),
                       ("+", A + B)][form]
            if form == 3:
                src = (f"x=[issparse(sparse({mat(A)})+"
                       f"sparse({mat(B)})) "
                       f"issparse(sparse({mat(A)})+{mat(B)}) "
                       f"issparse(sparse({mat(A)}).*"
                       f"{mat(B)}) "
                       f"issparse(sparse({mat(A)})&"
                       f"{mat(B != 0)})];")
                check_close("arith", seed, src, [[1, 0, 1, 1]])
            else:
                src = (f"x=full(sparse({mat(A)}){op}"
                       f"sparse({mat(B)}));")
                check_close("arith", seed, src, ref)
        elif form == 4:
            A = rand_sparse(rng)
            B = rand_sparse(rng, A.shape[1], rng.randint(1, 6))
            src = (f"S=sparse({mat(A)})*sparse({mat(B)});"
                   f"x=full(S);y=issparse(S);")
            check_pred("arith", seed, src,
                       lambda env, out, A=A, B=B:
                       np.allclose(as_num(env["x"]), A @ B)
                       and env["y"][0, 0] == 1,
                       "sparse*sparse value+storage")
        elif form == 5:
            A = rand_sparse(rng, complex_=True)
            src = f"S=sparse({mat(A)});x=full(S');y=full(S.');"
            check_pred("arith", seed, src,
                       lambda env, out, A=A:
                       np.allclose(as_num(env["x"]), A.conj().T)
                       and np.allclose(as_num(env["y"]), A.T),
                       "transpose/ctranspose")
        elif form == 6:
            A = rand_sparse(rng)
            B = rand_sparse(rng, A.shape[0], rng.randint(1, 5))
            src = (f"S=[sparse({mat(A)}) {mat(B)}];"
                   f"x=full(S);y=issparse(S);")
            check_pred("arith", seed, src,
                       lambda env, out, A=A, B=B:
                       np.allclose(as_num(env["x"]),
                                   np.hstack([A, B]))
                       and env["y"][0, 0] == 1,
                       "horzcat mixed sparse")
        elif form == 7:
            A = rand_sparse(rng)
            B = rand_sparse(rng, rng.randint(1, 5), A.shape[1])
            src = (f"S=[sparse({mat(A)});sparse({mat(B)})];"
                   f"x=full(S);y=issparse(S);")
            check_pred("arith", seed, src,
                       lambda env, out, A=A, B=B:
                       np.allclose(as_num(env["x"]),
                                   np.vstack([A, B]))
                       and env["y"][0, 0] == 1,
                       "vertcat sparse")
        elif form == 8:
            A = rand_sparse(rng, rng.randint(1, 4),
                            rng.randint(1, 4))
            B = rand_sparse(rng, rng.randint(1, 3),
                            rng.randint(1, 3))
            src = (f"S=kron(sparse({mat(A)}),"
                   f"sparse({mat(B)}));x=full(S);"
                   f"y=issparse(S);")
            check_pred("arith", seed, src,
                       lambda env, out, A=A, B=B:
                       np.allclose(as_num(env["x"]),
                                   np.kron(A, B))
                       and env["y"][0, 0] == 1, "kron sparse")
        elif form == 9:
            A = rand_sparse(rng)
            c = rng.choice([-2, 0.5, 3])
            src = (f"S=sparse({mat(A)});"
                   f"x=[issparse(S*{c}) issparse(S/{c}) "
                   f"issparse(S+{c}) issparse(-S) "
                   f"issparse(S.^2) issparse(S>0) "
                   f"issparse(S==0) issparse(~S)];")
            check_close("arith", seed, src,
                        [[1, 1, 0, 1, 1, 1, 0, 0]])
        elif form == 10:
            A = rand_sparse(rng, rng.randint(1, 4),
                            rng.randint(1, 4))
            src = (f"S=blkdiag(sparse({mat(A)}),"
                   f"sparse({mat(A)}));x=full(S);"
                   f"y=issparse(S);")
            ref = np.zeros((2 * A.shape[0], 2 * A.shape[1]))
            ref[:A.shape[0], :A.shape[1]] = A
            ref[A.shape[0]:, A.shape[1]:] = A
            check_pred("arith", seed, src,
                       lambda env, out, ref=ref:
                       np.allclose(as_num(env["x"]), ref)
                       and env["y"][0, 0] == 1, "blkdiag sparse")
        else:
            A = rand_sparse(rng)
            src = (f"S=sparse({mat(A)});"
                   f"x=[issparse(repmat(S,2,2)) "
                   f"issparse(reshape(S,1,numel(S))) "
                   f"issparse(S(:)) issparse(S(1,:)) "
                   f"issparse(S(1,1)) issparse(diag(S))];")
            check_close("arith", seed, src,
                        [[1, 1, 1, 1, 0, 1]])

    # ---- indexing / assignment ----
    for t in range(24):
        A = rand_sparse(rng, rng.randint(2, 6),
                        rng.randint(2, 6))
        form = t % 4
        if form == 0:
            i = rng.randint(1, A.shape[0])
            check_close("indexing", seed,
                        f"x=full(sparse({mat(A)})({i},:));",
                        A[i - 1:i, :])
        elif form == 1:
            p = list(rng.sample(range(1, A.shape[0] + 1),
                                A.shape[0]))
            check_close("indexing", seed,
                        f"x=full(sparse({mat(A)})"
                        f"({vec(p)},:));",
                        A[[q - 1 for q in p], :])
        elif form == 2:
            i, j = (rng.randint(1, A.shape[0]),
                    rng.randint(1, A.shape[1]))
            v = rng.choice([0, 7])
            ref = A.copy()
            ref[i - 1, j - 1] = v
            src = (f"S=sparse({mat(A)});S({i},{j})={v};"
                   f"x=full(S);y=issparse(S);")
            check_pred("indexing", seed, src,
                       lambda env, out, ref=ref:
                       np.allclose(as_num(env["x"]), ref)
                       and env["y"][0, 0] == 1,
                       "sparse assignment")
        else:
            # value semantics: copy then mutate
            src = (f"S=sparse({mat(A)});T=S;T(1,1)=99;"
                   f"x=full(S);")
            check_close("indexing", seed, src, A)

    # ---- mldivide / mrdivide ----
    for t in range(36):
        form = t % 4
        nn_ = rng.randint(2, 7)
        A = rand_sparse(rng, nn_, nn_, 0.6) \
            + (4 * nn_ + 1) * np.eye(nn_)
        b = np.array([rng.choice([-2, 1, 3])
                      for _ in range(nn_)], dtype=float)
        if form == 0:
            src = (f"x=sparse({mat(A)})\\{mat(b.reshape(-1,1))};")
            check_close("solve", seed, src,
                        np.linalg.solve(A, b).reshape(-1, 1),
                        atol=1e-8)
        elif form == 1:
            src = (f"S=sparse({mat(A)})\\"
                   f"sparse({mat(b.reshape(-1,1))});"
                   f"x=full(S);y=issparse(S);")
            check_pred("solve", seed, src,
                       lambda env, out, A=A, b=b:
                       np.allclose(as_num(env["x"]).ravel(),
                                   np.linalg.solve(A, b),
                                   atol=1e-8)
                       and env["y"][0, 0] == 1,
                       "sparse\\sparse storage = B")
        elif form == 2:
            src = f"x={vec(b)}/sparse({mat(A)});"
            check_close("solve", seed, src,
                        np.linalg.solve(A.T, b).reshape(1, -1),
                        atol=1e-8)
        else:
            # overdetermined least squares, residual judged
            m = nn_ + 2
            A2 = rand_sparse(rng, m, nn_, 0.6)
            A2[:nn_] += nn_ * np.eye(nn_)
            b2 = A2 @ b
            src = (f"x=sparse({mat(A2)})\\"
                   f"{mat(b2.reshape(-1,1))};")
            check_close("solve", seed, src,
                        b.reshape(-1, 1), atol=1e-7)

    # ---- lu / qr / chol / eigs / svds ----
    for t in range(42):
        form = t % 7
        nn_ = rng.randint(2, 7)
        if form == 0:
            A = rand_sparse(rng, nn_, nn_, 0.6) \
                + (4 * nn_ + 1) * np.eye(nn_)
            src = (f"[L,U,P]=lu(sparse({mat(A)}));"
                   f"x=full(P*sparse({mat(A)})-L*U);")
            check_close("factor", seed, src,
                        np.zeros((nn_, nn_)), atol=1e-8)
        elif form == 1:
            A = rand_sparse(rng, nn_, nn_, 0.6) \
                + (4 * nn_ + 1) * np.eye(nn_)
            src = (f"[Q,R]=qr(sparse({mat(A)}));"
                   f"x=[max(max(abs(full(Q*R)-{mat(A)}))) "
                   f"issparse(Q) issparse(R)];")
            check_pred("D11", seed, src,
                       lambda env, out:
                       env["x"][0, 0] < 1e-9
                       and list(env["x"][0, 1:]) == [1, 1],
                       "qr sparse residual+storage")
        elif form == 2:
            B = rand_sparse(rng, nn_, nn_, 0.6)
            A = B @ B.T + (4 * nn_ + 1) * np.eye(nn_)
            src = (f"R=chol(sparse({mat(A)}));"
                   f"x=full(R'*R);")
            check_close("factor", seed, src, A, atol=1e-7)
        elif form == 3:
            d = sorted(rng.sample(range(1, 20), nn_))
            k = rng.randint(1, nn_ - 1)
            src = (f"x=sort(eigs(sparse(diag({vec(d)})),"
                   f"{k}));")
            check_close("factor", seed, src,
                        np.array(d[-k:], dtype=float)
                        .reshape(-1, 1), atol=1e-7)
        elif form == 4:
            B = rand_sparse(rng, nn_, nn_, 0.6)
            A = B + B.T
            ev = np.linalg.eigvalsh(A)
            src = (f"[V,D,flag]=eigs(sparse({mat(A)}),2,"
                   f"'smallestabs');"
                   f"x=[sort(diag(D))' flag];")
            # magnitudes judged: a tie in |lambda| may
            # legitimately return either sign
            exp = np.sort(np.abs(ev))[:2]
            check_pred("factor", seed, src,
                       lambda env, out, exp=exp:
                       np.allclose(
                           np.sort(np.abs(
                               as_num(env["x"]).ravel()[:2])),
                           exp, atol=1e-6)
                       and env["x"][0, 2] == 0,
                       "eigs smallestabs + flag")
        elif form == 5:
            A = rand_sparse(rng, nn_ + 1, nn_, 0.6)
            sv = np.linalg.svd(A, compute_uv=False)
            src = (f"[U,S,V,flag]=svds(sparse({mat(A)}),2);"
                   f"x=[sort(diag(S))' flag "
                   f"max(max(abs(full(U*S*V')-{mat(A)})))];")
            check_pred("factor", seed, src,
                       lambda env, out, sv=sv:
                       np.allclose(
                           as_num(env["x"]).ravel()[:2],
                           np.sort(sv[:2]), atol=1e-6)
                       and env["x"][0, 2] == 0,
                       "svds values + flag")
        else:
            A = rand_sparse(rng, nn_, nn_, 0.6) \
                + (4 * nn_ + 1) * np.eye(nn_)
            src = (f"x=[det(sparse({mat(A)})) "
                   f"rank(sparse({mat(A)})) "
                   f"trace(sparse({mat(A)}))];")
            check_close("factor", seed, src,
                        [[np.linalg.det(A), nn_,
                          np.trace(A)]], atol=1e-6)

    # ---- spy / spparms (new names) ----
    for t in range(24):
        form = t % 6
        A = rand_sparse(rng, rng.randint(1, 6),
                        rng.randint(1, 8), 0.4)
        if form == 0:
            src = f"spy(sparse({mat(A)}));x=1;"
            exp_rows = ["".join("." if v else " "
                                for v in row).rstrip()
                        for row in (A != 0)]
            exp_rows.append(f"nz = {np.count_nonzero(A)}")
            check_pred("spy_spparms", seed, src,
                       lambda env, out, e=exp_rows:
                       list(out) == e, "spy grid + nz")
        elif form == 1:
            src = f"spy({mat(A)},'r*',2);x=1;"
            check_pred("spy_spparms", seed, src,
                       lambda env, out, A=A:
                       out[-1] == f"nz = {np.count_nonzero(A)}"
                       and sum(r.count("*") for r in out)
                       == np.count_nonzero(A),
                       "spy LineSpec marker")
        elif form == 2:
            check_close("spy_spparms", seed,
                        "spparms('default');"
                        "x=[spparms('autommd') "
                        "spparms('piv_tol') "
                        "spparms('spumoni')];",
                        [[1, 0.1, 0]])
        elif form == 3:
            check_close("spy_spparms", seed,
                        "spparms('autommd',0,'spumoni',2);"
                        "x=[spparms('autommd') "
                        "spparms('spumoni')];"
                        "spparms('default');",
                        [[0, 2]])
        elif form == 4:
            check_close("spy_spparms", seed,
                        "spparms('tight');"
                        "x=[spparms('thr_rel') "
                        "spparms('exact_d') "
                        "spparms('autommd')];"
                        "spparms('default');",
                        [[1, 1, 1]])
        else:
            check_close("spy_spparms", seed,
                        "spparms('default');x=spparms();",
                        np.array([[0], [1.1], [1], [0], [3],
                                  [3], [0.5], [1], [1], [0.1],
                                  [0.5], [1]], dtype=float))

    # ---- error contract ----
    errs = [
        "x=sparse([0],[1],[1]);",
        "x=sparse([5],[1],[1],2,2);",
        "x=sparse([1 2],[1],[1 2]);",
        "x=sparse(-1,3);",
        "x=speye(-2);",
        "x=sprand(2,2,1.5);",
        "x=sprandn(2,2,-0.1);",
        "x=spdiags([1;2],[0 1],2,2);",
        "x=chol(sparse([1 2;2 1]));",
        "x=find(sparse(eye(2)),1,'lastt');",
        "x=spfun(3,sparse(eye(2)));",
        "x=spones('a');",
        "x=eigs(sparse([1 2;3 4]),1,'bogus');",
        "x=svds(sparse([1 2;3 4]),1,'bogus');",
        "S=sparse([1 0;0 2]);x=S+[1 2 3];",
        "S=sparse([1 0;0 2]);x=S(3,1);",
        "S=sparse([1 0;0 2]);x=S(0,1);",
        "x=spy(sparse(eye(2)),'zz');",
        "x=spy(sparse(eye(2)),0);",
        "x=spy(sparse(eye(2)),'r*',-1);",
        "x=spparms('bogus');",
        "x=spparms('autommd','x');",
        "x=spparms([1 2 3]);",
    ]
    for src in errs:
        needle = None
        if "'zz'" in src:
            needle = "LineSpec"
        elif "spy" in src:
            needle = "MarkerSize"
        elif "spparms('bogus')" in src:
            needle = "bogus"
        elif "spparms" in src:
            needle = "spparms:"
        check_err("errors", seed, src, needle)

    # ---- D1: matrix power of sparse ----
    for t in range(9):
        nn_ = rng.randint(2, 5)
        A = rand_sparse(rng, nn_, nn_, 0.6) + (4 * nn_ + 1) * np.eye(nn_)
        p = [0, 2, 3][t % 3]
        src = (f"S=sparse({mat(A)})^{p};"
               f"x=full(S);y=issparse(S);")
        check_pred("D1", seed, src,
                   lambda env, out, A=A, p=p:
                   np.allclose(as_num(env["x"]),
                               np.linalg.matrix_power(A, p),
                               atol=1e-7)
                   and env["y"][0, 0] == 1,
                   "S^p value + sparse storage")

    # ---- D2: nzmax allocation ----
    for t in range(9):
        m, n = rng.randint(2, 6), rng.randint(2, 6)
        k = rng.randint(3, 20)
        if t % 2 == 0:
            src = f"x=nzmax(spalloc({m},{n},{k}));"
        else:
            src = (f"x=nzmax(sparse(1,1,5,{m},{n},{k}));")
        check_close("D2", seed, src, [[k]])

    # ---- D3: logical sparse class ----
    for t in range(9):
        A = (rand_sparse(rng, rng.randint(1, 5),
                         rng.randint(1, 5), 0.5) != 0)
        form = t % 3
        if form == 0:
            src = (f"S=sparse(logical({mat(A.astype(float))}));"
                   f"x=[islogical(S) issparse(S)];"
                   f"y=class(S);")
            check_pred("D3", seed, src,
                       lambda env, out:
                       list(env["x"][0]) == [1, 1]
                       and env["y"] == "logical",
                       "class(sparse(logical))")
        elif form == 1:
            src = "x=class(sparse(true));"
            check_pred("D3", seed, src,
                       lambda env, out: env["x"] == "logical",
                       "class(sparse(true))")
        else:
            src = ("S=sparse([1 2],[2 1],logical([1 1]));"
                   "x=class(S);")
            check_pred("D3", seed, src,
                       lambda env, out: env["x"] == "logical",
                       "class(sparse(i,j,logical))")

    # ---- D4: lu/chol/inv storage + extra outputs ----
    for t in range(12):
        nn_ = rng.randint(2, 6)
        B = rand_sparse(rng, nn_, nn_, 0.6)
        A = B @ B.T + (4 * nn_ + 1) * np.eye(nn_)
        form = t % 4
        if form == 0:
            src = (f"[L,U,P]=lu(sparse({mat(A)}));"
                   f"x=[issparse(L) issparse(U) issparse(P) "
                   f"issparse(lu(sparse({mat(A)})))];")
            check_close("D4", seed, src, [[1, 1, 1, 1]])
        elif form == 1:
            src = (f"x=[issparse(chol(sparse({mat(A)}))) "
                   f"issparse(inv(sparse({mat(A)})))];")
            check_close("D4", seed, src, [[1, 1]])
        elif form == 2:
            src = (f"[L,U,P,Q]=lu(sparse({mat(A)}));"
                   f"x=full(P*sparse({mat(A)})*Q-L*U);")
            check_close("D4", seed, src,
                        np.zeros((nn_, nn_)), atol=1e-8)
        else:
            src = (f"[R,p,S]=chol(sparse({mat(A)}));"
                   f"x=[p max(max(abs(full(R'*R)-"
                   f"full(S'*sparse({mat(A)})*S))))];")
            check_pred("D4", seed, src,
                       lambda env, out:
                       env["x"][0, 0] == 0
                       and env["x"][0, 1] < 1e-8,
                       "chol 3-output permutation")

    # ---- D5: spdiags forms + d orientation ----
    for t in range(12):
        nn_ = rng.randint(3, 6)
        A = rand_sparse(rng, nn_, nn_, 0.5)
        form = t % 3
        if form == 0:
            # extraction of specified diagonals
            d = rng.choice([-1, 0, 1])
            diag = np.diag(A, d)
            B = np.zeros((nn_, 1))
            if d > 0:
                B[nn_ - len(diag):, 0] = diag
            else:
                B[:len(diag), 0] = diag
            src = f"x=spdiags(sparse({mat(A)}),{d});"
            check_close("D5", seed, src, B)
        elif form == 1:
            # replace diagonals of A
            v = np.array([rng.choice([-2, 1, 3])
                          for _ in range(nn_)], dtype=float)
            ref = A.copy()
            np.fill_diagonal(ref, v)
            src = (f"x=full(spdiags({mat(v.reshape(-1,1))},0,"
                   f"sparse({mat(A)})));")
            check_close("D5", seed, src, ref)
        else:
            src = (f"[B,d]=spdiags(sparse({mat(A)}));"
                   f"x=size(d);")
            ds = {j - i for i in range(nn_)
                  for j in range(nn_) if A[i, j] != 0}
            check_close("D5", seed, src,
                        [[max(len(ds), 1), 1]])

    # ---- D6: sprand/sprandn reciprocal-condition arg ----
    for t in range(8):
        nn_ = rng.randint(4, 8)
        name = "sprand" if t % 2 == 0 else "sprandn"
        src = (f"rng({seed + t});"
               f"S={name}({nn_},{nn_},0.5,0.1);"
               f"x=[issparse(S) size(S) nnz(S)];")
        check_pred("D6", seed, src,
                   lambda env, out, nn_=nn_:
                   env["x"][0, 0] == 1
                   and list(env["x"][0, 1:3]) == [nn_, nn_]
                   and env["x"][0, 3] > 0,
                   f"{name} rc form")

    # ---- D7: unary / columnwise storage preservation ----
    for t in range(12):
        A = rand_sparse(rng, rng.randint(2, 6),
                        rng.randint(2, 6), 0.5)
        fn = ["abs", "sin", "sqrt", "real", "conj", "tril",
              "triu", "fliplr", "flipud", "rot90", "sum",
              "max"][t % 12]
        src = f"x=issparse({fn}(sparse({mat(A)})));"
        check_close("D7", seed, src, [[1]])

    # ---- D8: binary sparse/sparse storage ----
    for t in range(9):
        A = rand_sparse(rng, rng.randint(2, 5),
                        rng.randint(2, 5), 0.5)
        op = ["./", ".^", "=="][t % 3]
        src = (f"S=sparse({mat(A)});"
               f"x=issparse(S{op}S);")
        check_close("D8", seed, src, [[1]])

    # ---- D9: sparse logical mask indexing ----
    for t in range(9):
        A = rand_sparse(rng, rng.randint(2, 6),
                        rng.randint(2, 6), 0.5)
        vals = A.ravel(order="F")
        vals = vals[vals != 0].reshape(-1, 1) \
            if np.any(A) else np.zeros((0, 1))
        src = f"S=sparse({mat(A)});x=full(S(S~=0));"
        check_close("D9", seed, src, vals)

    # ---- D10: integer-literal ./ ----
    for t in range(6):
        A = rand_sparse(rng, rng.randint(2, 5),
                        rng.randint(2, 5), 0.5)
        A[A == 0] = 2  # keep finite
        if t % 2 == 0:
            src = f"x=full(2./sparse({mat(A)}));"
        else:
            src = f"x=2./{mat(A)};"
        check_close("D10", seed, src, 2.0 / A)


    # ---- D11: qr(sparse) column permutation ----
    for t in range(9):
        nn_ = rng.randint(2, 6)
        A = rand_sparse(rng, nn_ + 1, nn_, 0.6) \
            if t % 2 == 0 else \
            rand_sparse(rng, nn_, nn_ + 1, 0.6)
        src = (f"[Q,R]=qr(sparse({mat(A)}));"
               f"x=max(max(abs(full(Q*R)-{mat(A)})));")
        check_close("D11", seed, src, [[0]], atol=1e-9)


def _place_diag(m, n, d, diag):
    ref = np.zeros((m, n))
    for k, v in enumerate(diag):
        i = k + max(-d, 0)
        j = k + max(d, 0)
        ref[i, j] = v
    return ref


def main():
    for seed in SEEDS:
        run_seed(seed)
    total = sum(CLASS_N.values())
    mism = sum(CLASS_MISM.values())
    print(f"cases {total} mismatches {mism}")
    for cls in sorted(CLASS_N):
        print(f"  {cls}: {CLASS_MISM[cls]}/{CLASS_N[cls]}")
    seen = Counter()
    for cls, seed, src, reason in MISM:
        seen[cls] += 1
        if seen[cls] <= 3:
            print(f"MISM {cls} seed={seed} {src[:110]} "
                  f":: {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
