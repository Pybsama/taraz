#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 362 Lane 2: differential fuzz of the sparse matrix family.

Reference: scipy.sparse (independent implementation) + documented
MathWorks contract (sparse/full/issparse/nnz/nzmax/nonzeros/find/
spfun/spones/speye/sprand*/spdiags/spalloc/sprank/spparms/amd/
colamd/symamd/symrcm/etree/dmperm/gplot).  A sparse result is
observed through full() plus issparse()/nnz() probes in the same
source, so shape, values, sparsity flag and stored-nonzero count
are all elements.  Invalid inputs are one element and must raise
EvalError (a raw Python leak mismatches).
"""
import math
import random
import sys

import numpy as np
import scipy.sparse as sp

import mr

SEEDS = [362362, 2718, 42]
CASES = []


def case(section, src, expect=None, invalid=False, tag=None):
    CASES.append(dict(section=section, src=src, expect=expect or {},
                      invalid=invalid, tag=tag))


def numtok(v):
    v = complex(v)
    def r(x):
        return "nan" if math.isnan(x) else round(x, 9)
    return ("num", r(v.real), r(v.imag))


def canon(v):
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else (
            "complex" if np.iscomplexobj(v) else "double")
        out = [("shape",) + tuple(v.shape), ("kind", kind)]
        for x in v.ravel(order="C"):
            out.append(("bool", bool(x)) if kind == "logical"
                       else numtok(x))
        return out
    return [("other", type(v).__name__, str(v)[:40])]


def expect_of(arr):
    return canon(np.asarray(arr, dtype=float))


def fmt_mat(A):
    A = np.asarray(A, dtype=float)
    if A.size == 0:
        return "zeros(%d,%d)" % A.shape
    rows = [" ".join(repr(float(x)) for x in row) for row in A]
    return "[" + ";".join(rows) + "]"


def fmt_vec(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def probe(expr):
    """Observe a sparse-valued expr: full values + issparse + nnz."""
    return ("S_=%s; x=full(S_); isp=issparse(S_); nz=nnz(S_);"
            % expr)


def expect_sparse(M):
    M = sp.coo_matrix(M)
    e = {"x": expect_of(M.toarray()),
         "isp": canon(np.array([[True]])),
         "nz": expect_of([[float(M.nnz)]])}
    return e


def rand_sparse(rng, m=None, n=None, density=0.35):
    m = m or rng.randint(1, 6)
    n = n or rng.randint(1, 6)
    A = np.zeros((m, n))
    for i in range(m):
        for j in range(n):
            if rng.random() < density:
                A[i, j] = rng.choice([-3, -1.5, 0.5, 1, 2, 4])
    return A


def build(rng):
    for seed in SEEDS:
        rng = random.Random(seed)
        np_rng = np.random.default_rng(seed)

        # ---- constructor forms
        for k in range(14):
            A = rand_sparse(rng)
            m, n = A.shape
            case("ctor-full", probe("sparse(%s)" % fmt_mat(A)),
                 expect_sparse(sp.coo_matrix(A)))
            coo = sp.coo_matrix(A)
            i = (coo.row + 1).tolist()
            j = (coo.col + 1).tolist()
            s = coo.data.tolist()
            if s:
                case("ctor-ijs", probe(
                    "sparse(%s,%s,%s)" % (fmt_vec(i), fmt_vec(j),
                                          fmt_vec(s))),
                    expect_sparse(sp.coo_matrix(
                        (s, (coo.row, coo.col)),
                        shape=(max(i), max(j)))))
                case("ctor-ijsmn", probe(
                    "sparse(%s,%s,%s,%d,%d)" % (fmt_vec(i), fmt_vec(j),
                                                fmt_vec(s), m, n)),
                    expect_sparse(coo))
                # duplicate entries sum (documented)
                A2 = A.copy()
                A2[i[0] - 1, j[0] - 1] += 10.0
                case("ctor-dup", probe(
                    "sparse(%s,%s,%s,%d,%d)" % (
                        fmt_vec(i + i[:1]), fmt_vec(j + j[:1]),
                        fmt_vec(s + [10.0]), m, n)),
                    expect_sparse(sp.coo_matrix(A2)))
                # scalar s broadcast
                case("ctor-scalar-s", probe(
                    "sparse(%s,%s,7,%d,%d)" % (fmt_vec(i), fmt_vec(j),
                                               m, n)),
                    expect_sparse(sp.coo_matrix(
                        ([7.0] * len(i), (coo.row, coo.col)),
                        shape=(m, n))))
            case("ctor-mn", probe("sparse(%d,%d)" % (m, n)),
                 expect_sparse(sp.coo_matrix((m, n))))
            # logical sparse
            L = (A != 0)
            case("ctor-logical",
                 "S_=sparse(%s~=0); x=full(S_); isp=issparse(S_);"
                 " nz=nnz(S_);" % fmt_mat(A),
                 {"x": canon(L), "isp": canon(np.array([[True]])),
                  "nz": expect_of([[float(L.sum())]])})
            # complex sparse
            case("ctor-complex", probe(
                "sparse(%s+1i*%s)" % (fmt_mat(A), fmt_mat(A * 2))),
                {"x": canon(A + 2j * A), "isp": canon(np.array([[True]])),
                 "nz": expect_of([[float(np.count_nonzero(A))]])})

        # ---- queries
        for k in range(10):
            A = rand_sparse(rng)
            coo = sp.coo_matrix(A)
            src0 = "S_=sparse(%s); " % fmt_mat(A)
            case("q-nnz", src0 + "x=nnz(S_);",
                 {"x": expect_of([[float(coo.nnz)]])})
            case("q-nzmax", src0 + "x=nzmax(S_);",
                 {"x": expect_of([[float(coo.nnz)]])})
            nz_sorted = coo.tocsc().data  # column-major order
            case("q-nonzeros", src0 + "x=nonzeros(S_);",
                 {"x": expect_of(nz_sorted.reshape(-1, 1))
                  if len(nz_sorted) else expect_of(np.zeros((0, 1)))})
            _f = (np.flatnonzero(A.ravel(order="F")) + 1).astype(float)
            case("q-find", src0 + "x=find(S_);",
                 {"x": expect_of(_f.reshape(1, -1)
                                 if A.shape[0] == 1 else
                                 _f.reshape(-1, 1))})
            case("q-find3", src0 + "[ii,jj,ss]=find(S_);"
                 " x=[ii jj ss];",
                 {"x": expect_of(np.column_stack([
                     coo.tocsc().tocoo().row + 1,
                     coo.tocsc().tocoo().col + 1,
                     coo.tocsc().data]).astype(float))
                  if coo.nnz else expect_of(np.zeros((0, 3)))})
            case("q-issparse-full", "x=issparse(%s);" % fmt_mat(A),
                 {"x": canon(np.array([[False]]))})
            case("q-sprank", src0 + "x=sprank(S_);",
                 {"x": expect_of([[float(np.linalg.matrix_rank(A))]])})
            case("q-size", src0 + "x=size(S_);",
                 {"x": expect_of([list(A.shape)])})
            case("q-spones", probe("spones(sparse(%s))" % fmt_mat(A)),
                 expect_sparse(sp.coo_matrix((A != 0).astype(float))))
            case("q-spfun", probe(
                "spfun(@(v) v.^2+1, sparse(%s))" % fmt_mat(A)),
                expect_sparse(sp.coo_matrix(
                    np.where(A != 0, A ** 2 + 1, 0.0))))
            case("q-spalloc", probe("spalloc(%d,%d,5)" % A.shape),
                 expect_sparse(sp.coo_matrix(A.shape)))
            case("q-speye", probe("speye(%d,%d)" % A.shape),
                 expect_sparse(sp.eye(A.shape[0], A.shape[1],
                                      format="coo")))

        # ---- spdiags
        for k in range(8):
            m, n = rng.randint(2, 6), rng.randint(2, 6)
            d = rng.choice([-2, -1, 0, 1, 2])
            L = min(m, n) + 2
            B = np.array([rng.choice([1, 2, -1, 3])
                          for _ in range(L)], dtype=float)
            # documented: column of B holds the diagonal, padded
            M = np.zeros((m, n))
            for t, val in enumerate(B):
                # spdiags packs: for d>=0 first d entries are pad
                idx = t - d if d >= 0 else t
                i = idx
                j = idx + d
                if 0 <= i < m and 0 <= j < n:
                    M[i, j] = val
            case("spdiags-make", probe(
                "spdiags(%s,%d,%d,%d)" % (fmt_vec(B).replace(
                    " ", ";"), d, m, n)),
                expect_sparse(sp.coo_matrix(M)))
            A = rand_sparse(rng, m, n)
            diag = np.array([A[i, i + d] for i in range(m)
                             if 0 <= i + d < n])
            # extracted column is padded to min(m,n) per docs:
            # leading zeros for d>0, trailing for d<0
            p = min(m, n)
            col = np.zeros(p)
            if d >= 0:
                col[d:d + len(diag)] = diag[:p - d] if d < p else []
            else:
                col[:len(diag)] = diag[:p]
            case("spdiags-extract",
                 "x=spdiags(sparse(%s),%d);" % (fmt_mat(A), d),
                 {"x": expect_of(col.reshape(-1, 1))})

        # ---- arithmetic / algebra
        for k in range(12):
            A = rand_sparse(rng)
            B = rand_sparse(rng, A.shape[0], A.shape[1])
            sa, sb = fmt_mat(A), fmt_mat(B)
            case("arith-add", probe("sparse(%s)+sparse(%s)"
                                    % (sa, sb)),
                 expect_sparse(sp.coo_matrix(A + B)))
            case("arith-sub", probe("sparse(%s)-sparse(%s)"
                                    % (sa, sb)),
                 expect_sparse(sp.coo_matrix(A - B)))
            case("arith-times", probe("sparse(%s).*sparse(%s)"
                                      % (sa, sb)),
                 expect_sparse(sp.coo_matrix(A * B)))
            case("arith-scalar", probe("sparse(%s)*3" % sa),
                 expect_sparse(sp.coo_matrix(A * 3)))
            case("arith-scalar-div", probe("sparse(%s)/2" % sa),
                 expect_sparse(sp.coo_matrix(A / 2)))
            case("arith-transpose", probe("sparse(%s)'" % sa),
                 expect_sparse(sp.coo_matrix(A.T)))
            case("arith-neg", probe("-sparse(%s)" % sa),
                 expect_sparse(sp.coo_matrix(-A)))
            C = rand_sparse(rng, A.shape[1], rng.randint(1, 5))
            case("arith-mtimes", probe("sparse(%s)*sparse(%s)"
                                       % (sa, fmt_mat(C))),
                 expect_sparse(sp.coo_matrix(A @ C)))
            case("arith-mtimes-full",
                 "x=sparse(%s)*%s;" % (sa, fmt_mat(C)),
                 {"x": expect_of(A @ C)})
            case("arith-full-mtimes",
                 "x=%s*sparse(%s);" % (fmt_mat(A), fmt_mat(C)),
                 {"x": expect_of(A @ C)})
            if A.shape[0] == A.shape[1]:
                case("arith-pow2", probe("sparse(%s)^2" % sa),
                     expect_sparse(sp.coo_matrix(A @ A)))
            # sparse + full scalar -> full documented? sparse+scalar
            # is an error in MATLAB for non-scalar? Actually
            # sparse + scalar returns full matrix.
            case("arith-plus-scalar",
                 "S_=sparse(%s)+1; x=full(S_); isp=issparse(S_);"
                 % sa,
                 {"x": expect_of(A + 1), "isp": canon(np.array([[False]]))})

        # ---- reductions and structure
        for k in range(10):
            A = rand_sparse(rng)
            sa = fmt_mat(A)
            src0 = "S_=sparse(%s); " % sa
            case("red-sum1", src0 + "x=full(sum(S_,1));",
                 {"x": expect_of(A.sum(axis=0, keepdims=True))})
            case("red-sum2", src0 + "x=full(sum(S_,2));",
                 {"x": expect_of(A.sum(axis=1, keepdims=True))})
            case("red-sum", src0 + "x=full(sum(S_));",
                 {"x": expect_of(A.sum(axis=0, keepdims=True)
                                 if A.shape[0] > 1 else
                                 np.array([[A.sum()]]))})
            case("red-prod1", src0 + "x=full(prod(S_,1));",
                 {"x": expect_of(A.prod(axis=0, keepdims=True))})
            case("red-max1", src0 + "x=full(max(S_,[],1));",
                 {"x": expect_of(A.max(axis=0, keepdims=True))})
            case("red-min2", src0 + "x=full(min(S_,[],2));",
                 {"x": expect_of(A.min(axis=1, keepdims=True))})
            case("red-mean1", src0 + "x=full(mean(S_,1));",
                 {"x": expect_of(A.mean(axis=0, keepdims=True))})
            case("red-diag", src0 + "x=full(diag(S_));",
                 {"x": expect_of(np.diag(A.ravel())
                                 if min(A.shape) == 1 else
                                 np.diag(A).reshape(-1, 1))})
            case("red-tril", probe("tril(sparse(%s))" % sa),
                 expect_sparse(sp.coo_matrix(np.tril(A))))
            case("red-triu1", probe("triu(sparse(%s),1)" % sa),
                 expect_sparse(sp.coo_matrix(np.triu(A, 1))))
            case("red-horzcat", probe("[sparse(%s) sparse(%s)]"
                                      % (sa, sa)),
                 expect_sparse(sp.coo_matrix(np.hstack([A, A]))))
            case("red-vertcat", probe("[sparse(%s);sparse(%s)]"
                                      % (sa, sa)),
                 expect_sparse(sp.coo_matrix(np.vstack([A, A]))))
            case("red-reshape", probe("reshape(sparse(%s),%d,%d)"
                                      % (sa, A.shape[1], A.shape[0])),
                 expect_sparse(sp.coo_matrix(
                     A.reshape(A.shape[1], A.shape[0], order="F"))))
            case("red-index", src0 + "x=S_(1,:); isp=issparse(x);"
                 " x=full(x);",
                 {"x": expect_of(A[:1, :]),
                  "isp": canon(np.array([[True]]))})
            case("red-index-assign",
                 src0 + "S_(1,1)=99; x=full(S_); isp=issparse(S_);",
                 {"x": expect_of(np.where(
                     np.indices(A.shape)[0] + np.indices(A.shape)[1]
                     == 0, 99.0, A)),
                  "isp": canon(np.array([[True]]))})
            case("red-any", src0 + "x=full(any(S_,1));",
                 {"x": canon((A != 0).any(axis=0, keepdims=True))})
            case("red-all", src0 + "x=full(all(S_,2));",
                 {"x": canon((A != 0).all(axis=1, keepdims=True))})

        # ---- permutations / graph structure (validity witnesses)
        for k in range(6):
            n = rng.randint(3, 7)
            A = rand_sparse(rng, n, n, 0.4)
            A = A + A.T
            np.fill_diagonal(A, 2.0)
            sa = fmt_mat(A)
            for fn in ("amd", "symamd", "symrcm", "colamd",
                       "colperm"):
                case("perm-" + fn,
                     "p=%s(sparse(%s)); x=sort(p);" % (fn, sa),
                     {"x": expect_of(
                         np.arange(1, n + 1).reshape(1, -1)
                         .astype(float))})
            case("perm-etree",
                 "x=etree(sparse(%s));" % sa,
                 {"x": None})  # filled below via scipy? see note
            CASES.pop()  # etree reference is MATLAB-specific;
            # pinned separately in the guard test instead.
            case("perm-dmperm",
                 "[p,q]=dmperm(sparse(%s)); x=sort(p); y=sort(q);"
                 % sa,
                 {"x": expect_of(np.arange(1, n + 1)
                                 .reshape(1, -1).astype(float)),
                  "y": expect_of(np.arange(1, n + 1)
                                 .reshape(1, -1).astype(float))})

        # ---- random sparse (properties only)
        for k in range(4):
            m, n = rng.randint(3, 8), rng.randint(3, 8)
            d = rng.choice([0.2, 0.5])
            for fn in ("sprand", "sprandn"):
                case("rand-" + fn,
                     "S_=%s(%d,%d,%s); x=[issparse(S_) "
                     "nnz(S_)<=round(%s*%d*%d) size(S_,1) "
                     "size(S_,2)];" % (fn, m, n, d, d, m, n),
                     {"x": expect_of([[1.0, 1.0, float(m),
                                       float(n)]])})
            case("rand-sprandsym",
                 "S_=sprandsym(%d,%s); x=[issparse(S_) "
                 "norm(full(S_)-full(S_)')<1e-12];" % (m, d),
                 {"x": canon(np.array([[True, True]]))})

        # ---- spparms / gplot existence
        case("misc-spparms", "x=spparms('default');",
             {"x": None})
        CASES.pop()
        case("misc-gplot-exist", "x=exist('gplot');",
             {"x": expect_of([[5.0]])})

        # ---- invalid inputs
        case("misc-nnz-char", "x=nnz('abc');",
             {"x": expect_of([[3.0]])})
        bad = [
            "x=sparse([1 2],[1 2 3],[3 4]);",    # length mismatch
            "x=sparse([0],[1],[3],2,2);",        # index 0
            "x=sparse([3],[1],[3],2,2);",        # index out of range
            "x=sparse([1.5],[1],[3],2,2);",      # fractional index
            "x=sparse(-1,3);",                   # negative size
            "x=spalloc(2,2,-1);",
            "x=speye(-2);",
            "x=sprand(3,3,1.5);",                # density > 1
        ]
        for src in bad:
            case("invalid", src, invalid=True)


def run():
    build(None)
    total = bad = 0
    by_section = {}
    examples = {}
    for c in CASES:
        if c["invalid"]:
            total += 1
            try:
                mr.run_source(c["src"])
                ok = False
            except mr.EvalError:
                ok = True
            except Exception:
                ok = False
            if not ok:
                bad += 1
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + 1
                examples.setdefault(c["section"], c["src"])
            continue
        try:
            env = mr.run_source(c["src"]).env
            got = {k: canon(env[k]) for k in c["expect"]}
        except Exception as e:
            got = None
            err = "%s: %s" % (type(e).__name__, e)
        for k, want in c["expect"].items():
            total += len(want)
            if got is None:
                bad += len(want)
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + len(want)
                examples.setdefault(c["section"],
                                    c["src"] + " -> " + err)
            else:
                g = got[k]
                n = max(len(g), len(want))
                miss = sum(1 for a, b in zip(g, want) if a != b) \
                    + abs(len(g) - len(want))
                if miss:
                    bad += miss
                    by_section[c["section"]] = \
                        by_section.get(c["section"], 0) + miss
                    examples.setdefault(
                        c["section"],
                        "%s var %s got %s want %s"
                        % (c["src"][:120], k, g[:6], want[:6]))
    print("sparse fuzz362: %d/%d elements mismatched, %d cases"
          % (bad, total, len(CASES)))
    for s in sorted(by_section):
        print("  %-18s %6d  e.g. %s" % (s, by_section[s],
                                        examples[s][:220]))
    return bad, total


if __name__ == "__main__":
    sys.exit(0 if run()[0] == 0 else 1)
