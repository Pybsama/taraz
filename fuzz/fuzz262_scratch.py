#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 262 Lane-2 scratch: sparse family differential fuzz.

Seeds 262262/2718/42.  References: scipy.sparse (coo/csc/diags,
spsolve/lstsq), numpy dense arithmetic, MathWorks contracts
(scalar i/j/v expansion in sparse, speye(sz)/speye()/
negative-as-zero, bandwidth forms, storage propagation,
spdiags alignment, find orientation/k forms).
Prints per-section cases/mismatches and first repro per class.
"""
import collections
import numpy as np
from scipy import sparse as sp
from scipy.sparse import linalg as spla

import mr

SEEDS = [262262, 2718, 42]
counts = collections.Counter()
bad = collections.Counter()
repro = {}


def check(section, cls, ok, detail=""):
    counts[section] += 1
    if not ok:
        bad[cls] += 1
        repro.setdefault(cls, detail)


class It:
    def __init__(self, nout=1):
        self._nout_stack = [nout]
        self._rng = np.random.default_rng(262)

    def call_named(self, name, args, nout=1):
        return mr.BUILTINS[name](It(nout), list(args))


def call(name, args, nout=1):
    return mr.BUILTINS[name](It(nout), list(args))


def dense_of(v):
    if isinstance(v, mr.SparseArray):
        return v.full()
    return np.asarray(v)


def is_sp(v):
    return isinstance(v, mr.SparseArray)


def close(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape:
        return False
    if a.dtype == bool or b.dtype == bool:
        return np.array_equal(a.astype(bool), b.astype(bool))
    return np.allclose(a, b, rtol=1e-9, atol=1e-9, equal_nan=True)


def lit(A):
    A = np.asarray(A)
    if A.size == 0:
        return "[]"
    rows = []
    for r in A:
        cells = []
        for x in np.atleast_1d(r):
            if isinstance(x, (bool, np.bool_)):
                cells.append("true" if x else "false")
            elif np.iscomplex(x) or isinstance(x, complex):
                cells.append(f"({x.real!r}+{x.imag!r}i)")
            elif np.isnan(x):
                cells.append("nan")
            elif np.isinf(x):
                cells.append("inf" if x > 0 else "-inf")
            else:
                cells.append(repr(float(x)))
        rows.append(" ".join(cells))
    return "[" + ";".join(rows) + "]"


def run(src):
    return mr.run_source(src).env


def rand_mat(rng, m, n, density=0.4, kind="real"):
    A = rng.normal(size=(m, n)) * 2
    A[rng.random((m, n)) > density] = 0
    if kind == "complex":
        A = A + 1j * rng.normal(size=(m, n)) * (A != 0)
    if kind == "logical":
        A = A != 0
    return A


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---- sparse(i,j,v[,m,n[,nz]]): duplicates, zeros, scalar forms
    for t in range(220):
        m, n = rng.integers(1, 8, 2)
        k = int(rng.integers(0, 20))
        i = rng.integers(1, m + 1, k).astype(float)
        j = rng.integers(1, n + 1, k).astype(float)
        kind = ["real", "complex", "logical"][t % 3]
        if kind == "logical":
            v = rng.random(k) < 0.7
        elif kind == "complex":
            v = rng.normal(size=k) + 1j * rng.normal(size=k)
            v[rng.random(k) < 0.2] = 0
        else:
            v = rng.normal(size=k)
            v[rng.random(k) < 0.2] = 0
        form = t % 5
        try:
            if form == 0:
                S = call("sparse", [i.reshape(-1, 1), j.reshape(1, -1),
                                    np.asarray(v).reshape(-1, 1)])
                shape = (int(i.max()) if k else 0,
                         int(j.max()) if k else 0)
                # maxima before zero removal (already in i/j)
            elif form == 1:
                S = call("sparse", [i, j, v, np.array([[float(m)]]),
                                    np.array([[float(n)]])])
                shape = (m, n)
            elif form == 2:  # scalar v
                vv = v[:1] if k else np.array([1.0])
                S = call("sparse", [i, j, vv, np.array([[float(m)]]),
                                    np.array([[float(n)]])])
                v = np.full(k, vv[0]) if k else v
                shape = (m, n)
            elif form == 3:  # scalar i (MathWorks expansion)
                ii = i[:1] if k else np.array([1.0])
                S = call("sparse", [ii, j, v])
                i = np.full(k, ii[0]) if k else i
                shape = (int(i.max()) if k else 0,
                         int(j.max()) if k else 0)
            else:  # scalar j
                jj = j[:1] if k else np.array([1.0])
                S = call("sparse", [i, jj, v])
                j = np.full(k, jj[0]) if k else j
                shape = (int(i.max()) if k else 0,
                         int(j.max()) if k else 0)
            if kind == "logical":
                ref = np.zeros(shape, bool)
                for a, b, c in zip(i, j, v):
                    ref[int(a) - 1, int(b) - 1] |= bool(c)
            else:
                ref = sp.coo_matrix(
                    (v, (i.astype(int) - 1, j.astype(int) - 1)),
                    shape=shape).toarray() if k else np.zeros(shape)
            ok = is_sp(S) and S.shape == shape and close(S.full(), ref) \
                and S.mat.nnz == int(np.count_nonzero(ref))
            check("sparse_triplet", "D-sparse-triplet", ok,
                  f"form={form} kind={kind} i={i} j={j} v={v}")
        except Exception as e:
            cls = "D1-scalar-ij" if form in (2, 3, 4) else "D-sparse-triplet"
            check("sparse_triplet", cls, False,
                  f"form={form} kind={kind} k={k} i={i} j={j} v={v}: {type(e).__name__} {e}")

    # nzmax allocation
    for t in range(30):
        nz = int(rng.integers(0, 15))
        S = call("sparse", [np.array([1., 2]), np.array([1., 2]),
                            np.array([1., 1]), np.array([[3.]]),
                            np.array([[3.]]), np.array([[float(nz)]])])
        got = float(np.asarray(call("nzmax", [S])).ravel()[0])
        check("nzmax", "D-nzmax", got == max(nz, 2),
              f"nz={nz} nzmax={got}")

    # ---- sparse(A)/full/issparse/nnz/nonzeros/find/spones
    for t in range(260):
        m, n = rng.integers(1, 9, 2)
        kind = ["real", "complex", "logical"][t % 3]
        A = rand_mat(rng, m, n, 0.35, kind)
        if t % 17 == 0 and kind == "real":
            A[0, 0] = np.nan
            if m > 1:
                A[1, 0] = np.inf
        S = call("sparse", [A])
        ref_nz = A.ravel(order="F")[A.ravel(order="F") != 0] \
            if kind != "logical" else A.ravel(order="F")[A.ravel(order="F")]
        check("sparse_full", "D-sparse-full",
              is_sp(S) and close(S.full(), A)
              and close(call("full", [S]), A)
              and bool(np.asarray(call("issparse", [S])).ravel()[0])
              and not bool(np.asarray(call("issparse", [A])).ravel()[0]),
              f"kind={kind} A={A}")
        check("nnz_nonzeros", "D-nnz-nonzeros",
              float(np.asarray(call("nnz", [S])).ravel()[0])
              == len(ref_nz)
              and close(call("nonzeros", [S]),
                        np.asarray(ref_nz).reshape(-1, 1)),
              f"kind={kind} A={A} nz={call('nonzeros', [S])}")
        # find: linear, [i,j,v], k first/last
        lin = np.flatnonzero(A.ravel(order="F") != 0) + 1
        got = np.asarray(call("find", [S]), float).ravel()
        check("find", "D-find", close(got, lin),
              f"A={A} got={got} lin={lin}")
        ijv = call("find", [S], nout=3)
        ii, jj = np.nonzero(A.T)
        # column-major order: sort by (col,row)
        order = np.lexsort((jj, ii)) if False else None
        pairs = sorted(zip(*np.nonzero(A)), key=lambda p: (p[1], p[0]))
        exp_i = np.array([p[0] + 1 for p in pairs], float).reshape(-1, 1)
        exp_j = np.array([p[1] + 1 for p in pairs], float).reshape(-1, 1)
        exp_v = np.array([A[p] for p in pairs]).reshape(-1, 1) \
            if pairs else np.empty((0, 1))
        check("find_ijv", "D13-find-complex",
              close(ijv[0], exp_i) and close(ijv[1], exp_j)
              and close(ijv[2], exp_v),
              f"A={A} ijv={ijv}")
        for kk, direc in [(1, None), (2, "last"), (0, None)]:
            args = [S, np.array([[float(kk)]])] + ([direc] if direc else [])
            try:
                got = np.asarray(call("find", args), float).ravel()
                exp = lin[:kk] if direc is None else lin[-kk:]
                check("find_k", "D-find-k", close(got, exp),
                      f"k={kk} {direc} got={got} exp={exp}")
            except Exception as e:
                check("find_k", "D2-find-k0" if kk == 0 else "D-find-k",
                      False, f"k={kk}: {e}")
        O = call("spones", [S])
        check("spones", "D-spones",
              is_sp(O) and close(O.full(), (A != 0).astype(float)),
              f"A={A}")
        # spfun
        F = call("spfun", ["sin", S]) if kind == "real" else None
        if F is not None:
            exp = np.where(A != 0, np.sin(A), 0)
            check("spfun", "D-spfun", is_sp(F) and close(F.full(), exp),
                  f"A={A}")

    # find orientation on row vectors
    for t in range(40):
        v = rand_mat(rng, 1, 8, 0.5)
        env = run(f"x=find(sparse({lit(v)})); y=size(x);")
        exp = np.flatnonzero(v.ravel() != 0) + 1
        check("find_row", "D-find-row",
              close(env["x"], exp.reshape(1, -1)), f"v={v} x={env['x']}")

    # ---- spdiags build/extract/replace vs MathWorks alignment
    def ref_extract(A, ds):
        m, n = A.shape
        rows = min(m, n)
        cols = []
        for d in ds:
            diag = np.diagonal(A, offset=d)
            col = np.zeros(rows, dtype=A.dtype)
            if (m >= n and d > 0) or (m < n and d < 0):
                col[rows - len(diag):] = diag
            else:
                col[:len(diag)] = diag
            cols.append(col)
        return np.column_stack(cols) if cols else np.empty((rows, 0))

    def ref_build(B, ds, m, n):
        # MathWorks alignment (verified on the documented
        # 5x6 extract example and the 4x7 build example):
        # m>=n: superdiagonals in lower part of B column,
        # subdiagonals in upper part; m<n mirrored.
        out = np.zeros((m, n), dtype=B.dtype)
        rows = min(m, n)
        for k, d in enumerate(ds):
            diag = np.diagonal(out, offset=d)
            length = len(diag)
            col = B[:, k]
            take = min(length, len(col))
            if (m >= n and d > 0) or (m < n and d < 0):
                vals = col[len(col) - take:]
                seg = vals[length - take:] if take else vals
            else:
                seg = col[:take]
            ii = np.arange(max(0, -d), max(0, -d) + length)
            if length:
                out[ii, ii + d] += seg[:length] if len(seg) >= length \
                    else np.pad(seg, (0, length - len(seg)))
        return out

    for t in range(300):
        m, n = [int(x) for x in rng.integers(1, 9, 2)]
        A = rand_mat(rng, m, n, 0.4)
        ds = sorted(rng.choice(np.arange(-(m - 1), n),
                                size=min(m + n - 1, int(rng.integers(1, 5))),
                                replace=False).tolist())
        Bout, dout = call("spdiags", [call("sparse", [A])], nout=2)
        exp_ds = [d for d in range(-(m - 1), n)
                  if np.any(np.diagonal(A, offset=d) != 0)] or [0]
        check("spdiags_extract", "D-spdiags-extract",
              close(Bout, ref_extract(A, exp_ds))
              and close(np.asarray(dout).ravel(), exp_ds),
              f"A={A} ds={exp_ds} Bout={Bout} dout={dout}")
        B = rng.normal(size=(min(m, n), len(ds)))
        try:
            S = call("spdiags", [B, np.array(ds, float), np.array([[float(m)]]),
                                 np.array([[float(n)]])])
            check("spdiags_build", "D-spdiags-build",
                  is_sp(S) and close(S.full(), ref_build(B, ds, m, n)),
                  f"B={B} ds={ds} {m}x{n}")
        except Exception as e:
            check("spdiags_build", "D-spdiags-build", False, f"{e}")
        # replace
        try:
            S = call("spdiags", [B, np.array(ds, float),
                                 call("sparse", [A])])
            exp = A.copy()
            built = ref_build(B, ds, m, n)
            for d in ds:
                idx = [(i, i + d) for i in range(m) if 0 <= i + d < n]
                for i, jj in idx:
                    exp[i, jj] = built[i, jj]
            check("spdiags_replace", "D-spdiags-replace",
                  is_sp(S) and close(S.full(), exp), f"A={A} B={B} ds={ds}")
        except Exception as e:
            check("spdiags_replace", "D-spdiags-replace", False, f"{e}")
        # extract named (incl duplicates / out of range occasionally)
        if t % 10 == 0:
            ds2 = ds + ds[:1]
            try:
                Bout = call("spdiags", [A, np.array(ds2, float)], nout=1)
                if isinstance(Bout, tuple):
                    Bout = Bout[0]
                check("spdiags_dup_extract", "D-spdiags-dup",
                      close(Bout, ref_extract(A, ds2)), f"ds2={ds2}")
            except Exception as e:
                check("spdiags_dup_extract", "D-spdiags-dup", False, f"{e}")
            try:
                S = call("spdiags", [np.ones((min(m, n), 2)),
                                     np.array([0., 0.]),
                                     np.array([[float(m)]]),
                                     np.array([[float(n)]])])
                check("spdiags_dup_build", "D3-spdiags-dup-build",
                      close(S.full(), ref_build(np.ones((min(m, n), 2)),
                                                [0, 0], m, n)),
                      f"{m}x{n} S={dense_of(S)}")
            except Exception as e:
                check("spdiags_dup_build", "D3-spdiags-dup-build", False,
                      f"{type(e).__name__} {e}")
            # logical Bin build
            try:
                S = call("spdiags", [np.array([[True], [False]]),
                                     np.array([0.]),
                                     np.array([[2.]]), np.array([[2.]])])
                check("spdiags_logical", "D4-spdiags-logical",
                      is_sp(S) and close(S.full(),
                                         [[True, False], [False, False]]),
                      f"S={dense_of(S)}")
            except Exception as e:
                check("spdiags_logical", "D4-spdiags-logical", False,
                      f"{type(e).__name__} {e}")
            # out-of-range offset build (empty diagonal)
            try:
                S = call("spdiags", [np.ones((2, 1)), np.array([5.]),
                                     np.array([[2.]]), np.array([[2.]])])
                check("spdiags_oor", "D-spdiags-oor",
                      close(S.full(), np.zeros((2, 2))), f"S={dense_of(S)}")
            except Exception as e:
                check("spdiags_oor", "D5-spdiags-oor", False,
                      f"{type(e).__name__} {e}")

    # ---- speye forms
    for t in range(60):
        m, n = [int(x) for x in rng.integers(0, 7, 2)]
        S = call("speye", [np.array([[float(m)]]), np.array([[float(n)]])])
        check("speye", "D-speye",
              is_sp(S) and close(S.full(), np.eye(m, n)), f"{m}x{n}")
        for src, exp in [(f"x=speye([{m} {n}]);", np.eye(m, n)),
                         (f"x=speye({-m});", np.eye(0, 0)),
                         ("x=speye();", np.eye(1, 1)),
                         (f"x=speye({m},'logical');", np.eye(m, m))]:
            try:
                env = run(src + "y=issparse(x);")
                x = env["x"]
                check("speye_forms", "D6-speye-forms",
                      is_sp(x) and close(dense_of(x), exp), src)
            except Exception as e:
                check("speye_forms", "D6-speye-forms", False,
                      f"{src} {type(e).__name__} {e}")

    # sparse(m,n,typename) + negative sizes
    for src in ["x=sparse(2,3,'logical');", "x=sparse(-1,3);",
                "x=sparse(3,-1);"]:
        try:
            env = run(src + "y=size(x);z=issparse(x);")
            exp = [2, 3] if "logical" in src else \
                ([0, 3] if "-1,3" in src else [3, 0])
            check("sparse_forms", "D7-sparse-forms",
                  close(env["y"], [exp]), src)
        except Exception as e:
            check("sparse_forms", "D7-sparse-forms", False,
                  f"{src} {type(e).__name__} {e}")

    # ---- arithmetic sparse/dense/scalar (values + storage)
    # storage rule: mixed +,-,*,comparisons full; .*,./,.^,&,|
    # sparse if either sparse; both sparse sparse; scalar
    # comparison sparse iff f(0,scalar) is false.
    for t in range(240):
        m = n = int(rng.integers(2, 6))
        A = rand_mat(rng, m, n, 0.45)
        B = rand_mat(rng, m, n, 0.6)
        op = ["+", "-", ".*", "./", ".^", ">", "<", "==", "~=",
              "&", "|", "*"][t % 12]
        form = t % 4  # SS SD DS Sscalar
        if op == "*":
            form = t % 3
        lhs = f"sparse({lit(A)})" if form in (0, 1, 3) else lit(A)
        if form == 3:
            rhs, Br = "2", 2.0
        else:
            rhs = f"sparse({lit(B)})" if form in (0, 2) else lit(B)
            Br = B
        if op in ("&", "|"):
            exp = (A != 0) & (Br != 0) if op == "&" else \
                (A != 0) | (Br != 0)
        elif op == "*":
            exp = A @ Br
        else:
            with np.errstate(all="ignore"):
                pyop = {"+": "+", "-": "-", ".*": "*", "./": "/",
                        ">": ">", "<": "<", "==": "==",
                        "~=": "!="}.get(op)
                if op == ".^":
                    exp = np.power(A.astype(complex),
                                   np.asarray(Br, dtype=float))
                    exp = np.where((A == 0) & (np.asarray(Br) < 0),
                                   np.inf, exp)
                    if np.all(np.isreal(exp)):
                        exp = exp.real
                else:
                    exp = eval(f"A {pyop} Br")
        if form == 0:
            exp_sp = True
        elif form == 3:
            if op in ("+", "-"):
                exp_sp = False
            elif op in (">", "<", "==", "~="):
                exp_sp = not bool(eval(
                    f"0 {'!=' if op == '~=' else op} 2"))
            else:
                exp_sp = True
        else:
            exp_sp = op in (".*", "./", ".^", "&", "|")
        try:
            env = run(f"x={lhs} {op} {rhs}; y=issparse(x);")
            x = env["x"]
            ok = close(dense_of(x), exp) and \
                bool(np.asarray(env["y"]).ravel()[0]) == exp_sp
            check("arith", "D-arith", ok,
                  f"op={op} form={form} A={A} B={Br} x={dense_of(x)} "
                  f"sp={env['y']} exp_sp={exp_sp}")
        except Exception as e:
            check("arith", "D-arith", False, f"op={op} form={form} {e}")
    # xor storage
    for src in ["x=xor(sparse([1 0;0 1]>0),sparse([1 1;0 0]>0));",
                "x=xor(sparse([1 0;0 1]>0),[1 1;0 0]>0);"]:
        env = run(src + "y=issparse(x);")
        check("xor", "D8-xor-storage",
              bool(np.asarray(env["y"]).ravel()[0]), src)

    # ---- sparse A\\b
    for t in range(200):
        shape_kind = t % 4
        if shape_kind == 0:
            m = n = int(rng.integers(2, 8))
        elif shape_kind == 1:
            m, n = int(rng.integers(4, 9)), int(rng.integers(2, 5))
        elif shape_kind == 2:
            m, n = int(rng.integers(2, 5)), int(rng.integers(4, 9))
        else:
            m = n = int(rng.integers(2, 7))
        A = rand_mat(rng, m, n, 0.5)
        if shape_kind == 3:
            A = A + np.eye(m) * 3  # well-conditioned square
        elif shape_kind == 0:
            A = A + np.eye(m) * 3
        nrhs = 1 + (t % 3 == 0)
        b = rng.normal(size=(m, nrhs))
        sparse_b = t % 5 == 0
        src = f"A=sparse({lit(A)}); b={lit(b)}; " + \
            ("b=sparse(b); " if sparse_b else "") + \
            "x=A\\b; y=issparse(x);"
        try:
            env = run(src)
            x = dense_of(env["x"])
            if m >= n:
                exp, *_ = np.linalg.lstsq(A, b, rcond=None)
                ok = close(x, exp)
            else:
                # basic solution: residual exact, at most m nonzeros
                # per column (MathWorks QR basic solution)
                exp_ls, *_ = np.linalg.lstsq(A, b, rcond=None)
                ok = np.allclose(np.linalg.norm(A @ x - b),
                                 np.linalg.norm(A @ exp_ls - b),
                                 atol=1e-8) and \
                    (np.linalg.matrix_rank(A) < m or
                     all(np.count_nonzero(np.abs(x[:, k]) > 1e-10) <= m
                         for k in range(x.shape[1])))
            exp_sp = sparse_b
            ok = ok and bool(np.asarray(env["y"]).ravel()[0]) == exp_sp
            check("backslash", "D-backslash", ok,
                  f"{m}x{n} sparse_b={sparse_b} resid={np.max(np.abs(A@x-b)) if x.size else 0} nnzcol={[int(np.count_nonzero(np.abs(x[:,k])>1e-10)) for k in range(x.shape[1])]} sp={env['y']} x={x}")
        except Exception as e:
            check("backslash", "D-backslash", False, f"{m}x{n} {e}")
    # singular square: MathWorks warns + Inf/NaN (LU), not lstsq
    for src in ["A=sparse([1 1;1 1]); x=A\\[1;2];",
                "A=sparse([1 0;0 0]); x=A\\[1;1];",
                "A=sparse(zeros(0,0)); x=A\\zeros(0,1);"]:
        try:
            env = run(src)
            x = dense_of(env["x"])
            ok = x.size == 0 or not np.all(np.isfinite(x))
            check("backslash_singular", "D9-backslash-singular", ok,
                  f"{src} x={x}")
        except Exception as e:
            check("backslash_singular", "D9-backslash-singular", False,
                  f"{src} {type(e).__name__} {e}")

    # ---- bandwidth forms / missing names
    for t in range(40):
        m = n = int(rng.integers(2, 8))
        A = rand_mat(rng, m, n, 0.4)
        ii, jj = np.nonzero(A)
        lower = int(np.max(ii - jj)) if len(ii) else 0
        lower = max(lower, 0)
        upper = max(int(np.max(jj - ii)) if len(ii) else 0, 0)
        for src, exp in [
                (f"[a,b]=bandwidth(sparse({lit(A)})); x=[a b];",
                 [[lower, upper]]),
                (f"x=bandwidth(sparse({lit(A)}),'lower');", [[lower]]),
                (f"x=bandwidth(sparse({lit(A)}),'upper');", [[upper]])]:
            try:
                env = run(src)
                check("bandwidth", "D10-bandwidth",
                      close(env["x"], exp), src)
            except Exception as e:
                check("bandwidth", "D10-bandwidth", False,
                      f"{src} {type(e).__name__} {e}")
    for name in ["etreeplot", "gplot", "symbfact", "treelayout",
                 "treeplot", "unmesh"]:
        check("missing_names", "D11-missing-names",
              name in mr.BUILTINS, name)

    # unary / columnwise storage propagation (general rule)
    for expr in ["sort(A)", "cumsum(A)", "diff(A)", "isnan(A)",
                 "double(A)", "mean(A)", "prod(A)", "any(A)",
                 "all(A)"]:
        env = run(f"A=sparse([2 0;0 3]); x={expr}; y=issparse(x);")
        check("unary_storage", "D12-unary-storage",
              bool(np.asarray(env["y"]).ravel()[0]), expr)

print("sections:", dict(counts))
print("total cases:", sum(counts.values()))
print("mismatches by class:", dict(bad), "total", sum(bad.values()))
for cls in sorted(repro):
    print(cls, bad[cls], "::", repro[cls][:300])
