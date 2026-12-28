#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 370 Lane 2: differential fuzz of the ARRAY MANIPULATION family.

Reference: NumPy (column-major/Fortran order where MATLAB differs)
plus the documented MathWorks contract; where they differ MathWorks
wins, namely: reshape/sub2ind/ind2sub are column-major; squeeze
leaves 2-D arrays unaffected (row vectors stay rows) but
squeeze(1x1x3) is 3x1; shiftdim(A,n>0) wraps the leading dims to
the end, shiftdim(A,n<0) prepends singletons, [B,n]=shiftdim(A)
strips leading singletons; flip(A) flips the first non-singleton
dimension; circshift(A,k) shifts the first non-singleton dimension;
repmat(A,n) tiles n-by-n; meshgrid(x,y) is len(y)-by-len(x) while
ndgrid(x,y) is len(x)-by-len(y); toeplitz(c) conjugates for the
first row and a c(1)~=r(1) clash uses c(1) (hankel uses c(end));
padarray 'symmetric' repeats the edge element (mirror about the
border, NumPy 'symmetric'); magic(n<3) returns the nonmagic
[1 3;4 2] / 1 / [] and a non-integer n is floored; logspace(a,pi)
ends at pi, linspace(a,b,1) is b; size(A,dim) beyond ndims is 1 and
size accepts a dimension vector.  An element is one compared token:
a shape/kind token or one numeric/logical entry.  Invalid inputs
are one element and must raise EvalError.
"""
import itertools
import math
import random
import sys

import numpy as np

import mr

SEEDS = [370370, 2718, 42]
CASES = []


def case(section, src, expect=None, invalid=False):
    CASES.append(dict(section=section, src=src,
                      expect=expect or {}, invalid=invalid))


# ---------------- canonical forms ----------------
def mshape(shape):
    shape = list(shape)
    while len(shape) < 2:
        shape.append(1)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


def canon(v):
    if isinstance(v, str):
        return [("char", len(v))] + [("c", ch) for ch in v]
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else "double"
        out = [("shape",) + mshape(v.shape), ("kind", kind)]
        for x in np.asarray(v).ravel(order="F"):
            if kind == "logical":
                out.append(("bool", bool(x)))
            elif np.iscomplexobj(v) or isinstance(x, complex):
                x = complex(x)
                out.append(("num", _r(x.real), _r(x.imag)))
            else:
                out.append(("num", _r(float(x)), 0.0))
        return out
    return [("other", type(v).__name__, str(v)[:40])]


def _r(x):
    if math.isnan(x):
        return "nan"
    if math.isinf(x):
        return "inf" if x > 0 else "-inf"
    return round(x, 9)


def E(mat):
    return canon(np.asarray(mat))


def Ebool(mat):
    return canon(np.asarray(mat, dtype=bool))


def num(x):
    if isinstance(x, complex):
        return "(%r%s%ri)" % (x.real, "+" if x.imag >= 0 else "-",
                              abs(x.imag))
    return repr(float(x)) if float(x) != int(x) else str(int(x))


def lit(A):
    """MATLAB literal for a numpy array (column-major reshape)."""
    A = np.asarray(A)
    if A.dtype == bool:
        inner = lit(A.astype(float))
        return "logical(%s)" % inner
    if A.size == 0:
        s = mshape(A.shape)
        return "zeros(%s)" % ",".join(str(d) for d in s)
    vals = " ".join(num(complex(x) if np.iscomplexobj(A) else float(x))
                    for x in A.ravel(order="F"))
    s = mshape(A.shape)
    if s == (1, 1):
        return vals
    return "reshape([%s],%s)" % (vals, ",".join(str(d) for d in s))


def vec(v):
    return "[" + " ".join(num(float(x)) for x in v) + "]"


def rand_mat(rng, shape, lo=-9, hi=9):
    n = int(np.prod(shape)) if shape else 1
    vals = [rng.randint(lo, hi) + rng.choice([0, 0, 0.5])
            for _ in range(n)]
    return np.array(vals, dtype=float).reshape(shape, order="F")


# ---------------- reference helpers ----------------
def ref_squeeze(A):
    A = np.asarray(A)
    A = A.reshape(mshape(A.shape))  # trailing singletons absent
    if A.ndim <= 2:
        return A
    kept = [d for d in A.shape if d != 1]
    if not kept:
        return A.reshape(1, 1)
    if len(kept) == 1:
        return A.reshape(kept[0], 1)
    return A.reshape(kept)


def ref_shiftdim(A, n):
    A = np.asarray(A)
    if n < 0:
        return A.reshape((1,) * (-n) + A.shape)
    if n == 0:
        return A
    dims = list(range(A.ndim))
    order = dims[n:] + dims[:n]
    return np.transpose(A, order)


def build():
    for seed in SEEDS:
        rng = random.Random(seed)

        # ---- reshape
        for shape in [(2, 3), (3, 2), (1, 6), (6, 1), (2, 3, 2),
                      (4, 3), (1, 1), (0, 3), (3, 0)]:
            A = rand_mat(rng, shape)
            n = A.size
            for target in [(n, 1), (1, n), (2, n // 2) if n % 2 == 0
                           else (n, 1)]:
                if int(np.prod(target)) != n:
                    continue
                case("reshape", "x=reshape(%s,%d,%d);"
                     % (lit(A), target[0], target[1]),
                     {"x": E(A.reshape(target, order="F"))})
            if n:
                case("reshape-vec", "x=reshape(%s,[%d 1]);"
                     % (lit(A), n), {"x": E(A.reshape(n, 1,
                                                      order="F"))})
                case("reshape-infer", "x=reshape(%s,[],%d);"
                     % (lit(A), n), {"x": E(A.reshape(1, n,
                                                      order="F"))})
                case("reshape-infer2", "x=reshape(%s,%d,[]);"
                     % (lit(A), n), {"x": E(A.reshape(n, 1,
                                                      order="F"))})
                case("reshape-3d", "x=reshape(%s,%d,1,1);"
                     % (lit(A), n), {"x": E(A.reshape(n, 1,
                                                      order="F"))})
        A = rand_mat(rng, (2, 6))
        case("reshape-3d2", "x=reshape(%s,2,3,2);" % lit(A),
             {"x": E(A.reshape(2, 3, 2, order="F"))})
        case("reshape-empty", "x=reshape([],0,3);",
             {"x": E(np.zeros((0, 3)))})
        case("reshape-empty2", "x=reshape(zeros(0,3),3,0);",
             {"x": E(np.zeros((3, 0)))})

        # ---- permute / ipermute
        A = rand_mat(rng, (2, 3, 4))
        for order in itertools.permutations([1, 2, 3]):
            case("permute", "x=permute(%s,%s);"
                 % (lit(A), vec(order)),
                 {"x": E(np.transpose(A, [o - 1 for o in order]))})
            case("ipermute", "x=ipermute(%s,%s);"
                 % (lit(np.transpose(A, [o - 1 for o in order])),
                    vec(order)), {"x": E(A)})
        B = rand_mat(rng, (2, 3))
        case("permute-extra", "x=permute(%s,[2 3 1]);" % lit(B),
             {"x": E(np.transpose(B.reshape(2, 3, 1), (1, 2, 0)))})
        case("permute-2d", "x=permute(%s,[2 1]);" % lit(B),
             {"x": E(B.T)})

        # ---- squeeze / shiftdim
        for shape in [(1, 3), (3, 1), (1, 1), (2, 3), (1, 1, 3),
                      (1, 3, 1), (3, 1, 1), (2, 1, 3), (1, 2, 3),
                      (2, 3, 1, 2), (1, 1, 1, 4), (4, 1, 1)]:
            A = rand_mat(rng, shape)
            case("squeeze", "x=squeeze(%s);" % lit(A),
                 {"x": E(ref_squeeze(A))})
            case("squeeze-size", "x=size(squeeze(%s));" % lit(A),
                 {"x": E(np.array([mshape(ref_squeeze(A).shape)],
                                  dtype=float))})
        for shape in [(2, 3), (2, 3, 4), (1, 3), (3, 1)]:
            A = rand_mat(rng, shape)
            for n in (-2, -1, 0, 1, 2):
                if n > A.ndim:
                    continue
                case("shiftdim", "x=shiftdim(%s,%d);" % (lit(A), n),
                     {"x": E(ref_shiftdim(A, n))})
        for shape, nshift in [((1, 1, 3), 2), ((1, 3), 1),
                              ((2, 3), 0), ((1, 1, 2, 3), 2)]:
            A = rand_mat(rng, shape)
            B = A.reshape(shape[nshift:]) if nshift else A
            if B.ndim == 1:
                B = B.reshape(-1, 1)
            case("shiftdim-strip", "[x,n]=shiftdim(%s);" % lit(A),
                 {"x": E(B), "n": E([[float(nshift)]])})

        # ---- flip family / rot90
        for shape in [(2, 3), (1, 4), (4, 1), (2, 3, 2), (1, 3, 2)]:
            A = rand_mat(rng, shape)
            first = next((i for i, d in enumerate(A.shape)
                          if d != 1), 0)
            case("flip", "x=flip(%s);" % lit(A),
                 {"x": E(np.flip(A, axis=first))})
            for dim in (1, 2, 3):
                if dim <= A.ndim:
                    case("flip-dim", "x=flip(%s,%d);" % (lit(A), dim),
                         {"x": E(np.flip(A, axis=dim - 1))})
                    case("flipdim", "x=flipdim(%s,%d);" % (lit(A), dim),
                         {"x": E(np.flip(A, axis=dim - 1))})
            case("fliplr", "x=fliplr(%s);" % lit(A),
                 {"x": E(np.flip(A, axis=1))})
            case("flipud", "x=flipud(%s);" % lit(A),
                 {"x": E(np.flip(A, axis=0))})
            for k in (-3, -1, 0, 1, 2, 5):
                case("rot90", "x=rot90(%s,%d);" % (lit(A), k),
                     {"x": E(np.rot90(A, k, axes=(0, 1)))})
        case("flip-char", "x=flip('abc');", {"x": canon("cba")})

        # ---- circshift
        for shape in [(2, 3), (1, 5), (5, 1), (2, 3, 2)]:
            A = rand_mat(rng, shape)
            for k in (-7, -1, 0, 1, 3, 8):
                first = next((i for i, d in enumerate(A.shape)
                              if d != 1), 0)
                case("circshift", "x=circshift(%s,%d);" % (lit(A), k),
                     {"x": E(np.roll(A, k, axis=first))})
                for dim in (1, 2):
                    case("circshift-dim",
                         "x=circshift(%s,%d,%d);" % (lit(A), k, dim),
                         {"x": E(np.roll(A, k, axis=dim - 1))})
            K = [rng.randint(-3, 3) for _ in range(A.ndim)]
            case("circshift-vec", "x=circshift(%s,%s);"
                 % (lit(A), vec(K)),
                 {"x": E(np.roll(A, K, axis=tuple(range(A.ndim))))})

        # ---- repmat / repelem
        for shape in [(2, 3), (1, 3), (3, 1), (1, 1), (2, 3, 2)]:
            A = rand_mat(rng, shape)
            for reps in [(2, 2), (1, 3), (3, 1), (0, 2), (2, 0),
                         (1, 1)]:
                case("repmat", "x=repmat(%s,%d,%d);"
                     % (lit(A), reps[0], reps[1]),
                     {"x": E(np.tile(A, reps + (1,) *
                                     (A.ndim - 2)))})
            case("repmat-vec", "x=repmat(%s,[2 3]);" % lit(A),
                 {"x": E(np.tile(A, (2, 3) + (1,) * (A.ndim - 2)))})
            case("repmat-one", "x=repmat(%s,2);" % lit(A),
                 {"x": E(np.tile(A, (2, 2) + (1,) * (A.ndim - 2)))})
            for reps in [(2, 3), (1, 1), (3, 1), (1, 2)]:
                case("repelem", "x=repelem(%s,%d,%d);"
                     % (lit(A), reps[0], reps[1]),
                     {"x": E(np.repeat(np.repeat(A, reps[0], axis=0),
                                       reps[1], axis=1))})
        v = rand_mat(rng, (1, 4))
        counts = [2, 0, 1, 3]
        case("repelem-counts", "x=repelem(%s,%s);"
             % (lit(v), vec(counts)),
             {"x": E(np.repeat(v, counts, axis=1))})
        vc = rand_mat(rng, (4, 1))
        case("repelem-counts-col", "x=repelem(%s,%s);"
             % (lit(vc), vec(counts)),
             {"x": E(np.repeat(vc, counts, axis=0))})
        A = rand_mat(rng, (2, 2, 2))
        case("repelem-3d", "x=repelem(%s,2,1,3);" % lit(A),
             {"x": E(np.repeat(np.repeat(A, 2, axis=0), 3, axis=2))})
        case("repmat-char", "x=repmat('ab',2,2);",
             {"x": canon("abab") if False else
              [("charmatrix", 2, 4)] + [("c", c) for c in "abababab"]})

        # ---- cat family
        A = rand_mat(rng, (2, 3))
        B = rand_mat(rng, (2, 3))
        C = rand_mat(rng, (4, 3))
        D = rand_mat(rng, (2, 5))
        case("cat1", "x=cat(1,%s,%s);" % (lit(A), lit(C)),
             {"x": E(np.concatenate([A, C], axis=0))})
        case("cat2", "x=cat(2,%s,%s);" % (lit(A), lit(D)),
             {"x": E(np.concatenate([A, D], axis=1))})
        case("cat3", "x=cat(3,%s,%s);" % (lit(A), lit(B)),
             {"x": E(np.stack([A, B], axis=2))})
        case("cat4", "x=cat(4,%s,%s);" % (lit(A), lit(B)),
             {"x": E(np.concatenate([A[:, :, None, None],
                                     B[:, :, None, None]],
                                    axis=3))})
        case("cat-empty1", "x=cat(1,[],%s);" % lit(A), {"x": E(A)})
        case("cat-empty2", "x=cat(2,%s,[]);" % lit(A), {"x": E(A)})
        case("horzcat", "x=horzcat(%s,%s);" % (lit(A), lit(D)),
             {"x": E(np.concatenate([A, D], axis=1))})
        case("vertcat", "x=vertcat(%s,%s);" % (lit(A), lit(C)),
             {"x": E(np.concatenate([A, C], axis=0))})
        case("cat-scalar", "x=cat(2,7,%s);" % lit(rand_mat(rng, (1, 3))),
             {"x": E(np.concatenate(
                 [np.array([[7.0]]),
                  np.asarray(eval("np.zeros((1,3))"))], axis=1))
              if False else E(np.zeros((1, 4)))})
        # (cat-scalar replaced below with a real pair)
        CASES.pop()
        row = rand_mat(rng, (1, 3))
        case("cat-scalar", "x=cat(2,7,%s);" % lit(row),
             {"x": E(np.concatenate([np.array([[7.0]]), row],
                                    axis=1))})
        case("cat-logical", "x=cat(1,logical([1 0]),logical([0 1]));",
             {"x": Ebool([[True, False], [False, True]])})

        # ---- ndgrid / meshgrid
        xv = [rng.randint(-5, 5) for _ in range(3)]
        yv = [rng.randint(-5, 5) for _ in range(4)]
        zv = [rng.randint(-5, 5) for _ in range(2)]
        X, Y = np.meshgrid(xv, yv)
        case("meshgrid", "[x,y]=meshgrid(%s,%s);" % (vec(xv), vec(yv)),
             {"x": E(X.astype(float)), "y": E(Y.astype(float))})
        Xn, Yn = np.meshgrid(xv, yv, indexing="ij")
        case("ndgrid", "[x,y]=ndgrid(%s,%s);" % (vec(xv), vec(yv)),
             {"x": E(Xn.astype(float)), "y": E(Yn.astype(float))})
        X3, Y3, Z3 = np.meshgrid(xv, yv, zv)
        case("meshgrid3", "[x,y,z]=meshgrid(%s,%s,%s);"
             % (vec(xv), vec(yv), vec(zv)),
             {"x": E(X3.astype(float)), "y": E(Y3.astype(float)),
              "z": E(Z3.astype(float))})
        Xn3, Yn3, Zn3 = np.meshgrid(xv, yv, zv, indexing="ij")
        case("ndgrid3", "[x,y,z]=ndgrid(%s,%s,%s);"
             % (vec(xv), vec(yv), vec(zv)),
             {"x": E(Xn3.astype(float)), "y": E(Yn3.astype(float)),
              "z": E(Zn3.astype(float))})
        X1, Y1 = np.meshgrid(xv, xv)
        case("meshgrid1", "[x,y]=meshgrid(%s);" % vec(xv),
             {"x": E(X1.astype(float)), "y": E(Y1.astype(float))})
        case("meshgrid-col", "[x,y]=meshgrid(%s,%s);"
             % (lit(np.array(xv, dtype=float).reshape(-1, 1)),
                vec(yv)),
             {"x": E(X.astype(float)), "y": E(Y.astype(float))})

        # ---- sub2ind / ind2sub
        for sz in [(2, 3), (4, 5), (3, 3, 2)]:
            subs = [[rng.randint(1, d) for _ in range(5)] for d in sz]
            idx = np.ravel_multi_index(
                [np.array(s) - 1 for s in subs], sz, order="F") + 1
            case("sub2ind", "x=sub2ind(%s,%s);"
                 % (vec(sz), ",".join(vec(s) for s in subs)),
                 {"x": E(idx.reshape(1, -1).astype(float))})
            back = np.unravel_index(idx - 1, sz, order="F")
            outs = ",".join("s%d" % i for i in range(len(sz)))
            case("ind2sub", "[%s]=ind2sub(%s,%s);"
                 % (outs, vec(sz), vec(idx)),
                 {"s%d" % i: E((back[i] + 1).reshape(1, -1)
                               .astype(float))
                  for i in range(len(sz))})
        case("sub2ind-scalar", "x=sub2ind([2 3],2,3);",
             {"x": E([[6.0]])})
        case("ind2sub-one-out", "x=ind2sub([2 3],6);",
             {"x": E([[2.0]])})

        # ---- size family / predicates
        for shape in [(0, 0), (0, 3), (3, 0), (1, 1), (1, 3), (3, 1),
                      (2, 3), (2, 3, 4), (2, 3, 1), (1, 1, 3)]:
            A = rand_mat(rng, shape)
            ms = mshape(shape)
            case("size", "x=size(%s);" % lit(A),
                 {"x": E(np.array([ms], dtype=float))})
            for dim in (1, 2, 3, 5):
                want = ms[dim - 1] if dim <= len(ms) else 1
                case("size-dim", "x=size(%s,%d);" % (lit(A), dim),
                     {"x": E([[float(want)]])})
            case("size-vecdim", "x=size(%s,[2 1]);" % lit(A),
                 {"x": E(np.array([[ms[1], ms[0]]], dtype=float))})
            case("size-multi", "[r,c]=size(%s);" % lit(A),
                 {"r": E([[float(ms[0])]]),
                  "c": E([[float(int(np.prod(ms[1:])) )]])})
            case("size-multi3", "[r,c,p]=size(%s);" % lit(A),
                 {"r": E([[float(ms[0])]]),
                  "c": E([[float(ms[1])]]),
                  "p": E([[float(ms[2]) if len(ms) > 2 else 1.0]])})
            case("length", "x=length(%s);" % lit(A),
                 {"x": E([[float(max(ms)) if A.size else 0.0]])})
            case("numel", "x=numel(%s);" % lit(A),
                 {"x": E([[float(A.size)]])})
            case("ndims", "x=ndims(%s);" % lit(A),
                 {"x": E([[float(len(ms))]])})
            case("isempty", "x=isempty(%s);" % lit(A),
                 {"x": Ebool([[A.size == 0]])})
            case("isscalar", "x=isscalar(%s);" % lit(A),
                 {"x": Ebool([[ms == (1, 1)]])})
            isvec = len(ms) == 2 and (ms[0] == 1) != (ms[1] == 1) \
                or ms == (1, 1)
            case("isvector", "x=isvector(%s);" % lit(A),
                 {"x": Ebool([[bool(isvec)]])})
            case("isrow", "x=isrow(%s);" % lit(A),
                 {"x": Ebool([[ms[0] == 1 and len(ms) == 2
                               and ms[1] > 0]])})
            case("iscolumn", "x=iscolumn(%s);" % lit(A),
                 {"x": Ebool([[ms[1] == 1 and len(ms) == 2
                               and ms[0] > 0]])})
            case("ismatrix", "x=ismatrix(%s);" % lit(A),
                 {"x": Ebool([[len(ms) == 2]])})

        # ---- diag / tril / triu
        A = rand_mat(rng, (3, 4))
        for k in (-3, -1, 0, 1, 2, 4):
            d = np.diag(A, k)
            case("diag-extract", "x=diag(%s,%d);" % (lit(A), k),
                 {"x": E(d.reshape(-1, 1).astype(float))})
            case("tril", "x=tril(%s,%d);" % (lit(A), k),
                 {"x": E(np.tril(A, k))})
            case("triu", "x=triu(%s,%d);" % (lit(A), k),
                 {"x": E(np.triu(A, k))})
        v = rand_mat(rng, (1, 4))
        for k in (-2, 0, 1, 3):
            case("diag-build", "x=diag(%s,%d);" % (lit(v), k),
                 {"x": E(np.diag(v.ravel(), k))})
            case("diag-build-col", "x=diag(%s,%d);"
                 % (lit(v.reshape(-1, 1)), k),
                 {"x": E(np.diag(v.ravel(), k))})
        case("diag-scalar", "x=diag(7);", {"x": E([[7.0]])})
        case("diag-empty", "x=diag([]);", {"x": E(np.zeros((0, 0)))})

        # ---- blkdiag / kron / toeplitz / hankel
        A = rand_mat(rng, (2, 3))
        B = rand_mat(rng, (1, 2))
        C = rand_mat(rng, (3, 1))
        from scipy.linalg import block_diag as _bd
        case("blkdiag", "x=blkdiag(%s,%s,%s);" % (lit(A), lit(B),
                                                  lit(C)),
             {"x": E(_bd(A, B, C))})
        case("blkdiag-scalar", "x=blkdiag(7,%s);" % lit(A),
             {"x": E(_bd(np.array([[7.0]]), A))})
        case("kron", "x=kron(%s,%s);" % (lit(A), lit(B)),
             {"x": E(np.kron(A, B))})
        case("kron-scalar", "x=kron(3,%s);" % lit(A),
             {"x": E(3 * A)})
        from scipy.linalg import toeplitz as _toep, hankel as _hank
        c = [rng.randint(-5, 5) for _ in range(4)]
        r = [c[0]] + [rng.randint(-5, 5) for _ in range(2)]
        case("toeplitz-cr", "x=toeplitz(%s,%s);" % (vec(c), vec(r)),
             {"x": E(_toep(c, r).astype(float))})
        case("toeplitz-c", "x=toeplitz(%s);" % vec(c),
             {"x": E(_toep(c).astype(float))})
        cc = [complex(a, b) for a, b in
              [(1, 0), (2, 1), (3, -1), (0, 2)]]
        case("toeplitz-complex", "x=toeplitz([%s]);"
             % " ".join(num(z) for z in cc),
             {"x": E(_toep(cc))})
        rbad = [c[0] + 9] + r[1:]
        case("toeplitz-clash", "x=toeplitz(%s,%s);"
             % (vec(c), vec(rbad)),
             {"x": E(_toep(c, [c[0]] + rbad[1:]).astype(float))})
        hr = [c[-1]] + [rng.randint(-5, 5) for _ in range(2)]
        case("hankel-cr", "x=hankel(%s,%s);" % (vec(c), vec(hr)),
             {"x": E(_hank(c, hr).astype(float))})
        case("hankel-c", "x=hankel(%s);" % vec(c),
             {"x": E(_hank(c).astype(float))})
        hbad = [c[-1] + 9] + hr[1:]
        case("hankel-clash", "x=hankel(%s,%s);" % (vec(c), vec(hbad)),
             {"x": E(_hank(c, [c[-1]] + hbad[1:]).astype(float))})

        # ---- padarray
        A = rand_mat(rng, (2, 3))
        for pad in [(1, 1), (2, 0), (0, 3), (1, 2)]:
            pw = [(pad[0], pad[0]), (pad[1], pad[1])]
            case("padarray", "x=padarray(%s,%s);" % (lit(A), vec(pad)),
                 {"x": E(np.pad(A, pw))})
            case("padarray-val", "x=padarray(%s,%s,7);"
                 % (lit(A), vec(pad)),
                 {"x": E(np.pad(A, pw, constant_values=7))})
            case("padarray-pre", "x=padarray(%s,%s,7,'pre');"
                 % (lit(A), vec(pad)),
                 {"x": E(np.pad(A, [(pad[0], 0), (pad[1], 0)],
                                constant_values=7))})
            case("padarray-post", "x=padarray(%s,%s,'post');"
                 % (lit(A), vec(pad)),
                 {"x": E(np.pad(A, [(0, pad[0]), (0, pad[1])]))})
            for mode, npmode in [("replicate", "edge"),
                                 ("symmetric", "symmetric"),
                                 ("circular", "wrap")]:
                case("padarray-" + mode,
                     "x=padarray(%s,%s,'%s');" % (lit(A), vec(pad),
                                                  mode),
                     {"x": E(np.pad(A, pw, mode=npmode))})
        A3 = rand_mat(rng, (2, 2, 2))
        case("padarray-3d", "x=padarray(%s,[1 0 2]);" % lit(A3),
             {"x": E(np.pad(A3, [(1, 1), (0, 0), (2, 2)]))})

        # ---- constructors: magic/pascal/hilb/eye/ones/zeros
        case("magic0", "x=magic(0);", {"x": E(np.zeros((0, 0)))})
        case("magic1", "x=magic(1);", {"x": E([[1.0]])})
        case("magic2", "x=magic(2);",
             {"x": E([[1.0, 3.0], [4.0, 2.0]])})
        case("magic3", "x=magic(3);",
             {"x": E([[8, 1, 6], [3, 5, 7], [4, 9, 2]])})
        case("magic4", "x=magic(4);",
             {"x": E([[16, 2, 3, 13], [5, 11, 10, 8],
                      [9, 7, 6, 12], [4, 14, 15, 1]])})
        case("magic5", "x=magic(5);",
             {"x": E([[17, 24, 1, 8, 15], [23, 5, 7, 14, 16],
                      [4, 6, 13, 20, 22], [10, 12, 19, 21, 3],
                      [11, 18, 25, 2, 9]])})
        case("magic-floor", "x=magic(3.7);",
             {"x": E([[8, 1, 6], [3, 5, 7], [4, 9, 2]])})
        from scipy.linalg import pascal as _pas, hilbert as _hil
        for n in (1, 3, 5):
            case("pascal", "x=pascal(%d);" % n,
                 {"x": E(_pas(n).astype(float))})
            case("pascal1", "x=pascal(%d,1);" % n,
                 {"x": E(_pas(n, kind="lower").astype(float))})
            case("pascal2", "x=pascal(%d,2);" % n,
                 {"x": E(_pas(n, kind="upper").astype(float))})
            case("hilb", "x=hilb(%d);" % n, {"x": E(_hil(n))})
        case("invhilb3", "x=invhilb(3);",
             {"x": E([[9, -36, 30], [-36, 192, -180],
                      [30, -180, 180]])})
        for src, want in [("eye(3)", np.eye(3)),
                          ("eye(2,4)", np.eye(2, 4)),
                          ("eye(4,2)", np.eye(4, 2)),
                          ("eye([2 3])", np.eye(2, 3)),
                          ("eye(0)", np.zeros((0, 0))),
                          ("ones(2,3)", np.ones((2, 3))),
                          ("ones(3)", np.ones((3, 3))),
                          ("ones([2 3 2])", np.ones((2, 3, 2))),
                          ("ones(0,3)", np.zeros((0, 3))),
                          ("zeros(3,2)", np.zeros((3, 2))),
                          ("zeros(2)", np.zeros((2, 2))),
                          ("zeros(1,0)", np.zeros((1, 0)))]:
            case("ctor", "x=%s;" % src, {"x": E(want)})
        case("ones-logical", "x=ones(2,2,'logical');",
             {"x": Ebool([[True, True], [True, True]])})
        case("zeros-logical", "x=zeros(1,3,'logical');",
             {"x": Ebool([[False, False, False]])})
        case("eye-logical", "x=eye(2,'logical');",
             {"x": Ebool([[True, False], [False, True]])})

        # ---- linspace / logspace / colon
        for a, b, n in [(1, 2, 5), (2, 1, 4), (0, 1, 1), (0, 1, 0),
                        (-3, 3, 7), (1, 1, 3)]:
            want = np.linspace(a, b, n).reshape(1, -1) if n \
                else np.zeros((1, 0))
            if n == 1:
                want = np.array([[float(b)]])
            case("linspace", "x=linspace(%s,%s,%d);" % (a, b, n),
                 {"x": E(want)})
        case("linspace-default", "x=linspace(0,1);",
             {"x": E(np.linspace(0, 1, 100).reshape(1, -1))})
        case("linspace-complex", "x=linspace(1+1i,3+3i,3);",
             {"x": E(np.linspace(1 + 1j, 3 + 3j, 3).reshape(1, -1))})
        for a, b, n in [(0, 2, 3), (1, 3, 5), (2, 0, 4), (0, 1, 1)]:
            want = np.logspace(a, b, n).reshape(1, -1)
            if n == 1:
                want = np.array([[10.0 ** b]])
            case("logspace", "x=logspace(%s,%s,%d);" % (a, b, n),
                 {"x": E(want)})
        case("logspace-pi", "x=logspace(0,pi,4);",
             {"x": E(np.array([[1.0, 10 ** (math.log10(math.pi)
                                            / 3),
                                10 ** (2 * math.log10(math.pi) / 3),
                                math.pi]]))})
        case("logspace-default-len", "x=length(logspace(0,2));",
             {"x": E([[50.0]])})
        for src, want in [("colon(1,5)", [1, 2, 3, 4, 5]),
                          ("colon(1,2,9)", [1, 3, 5, 7, 9]),
                          ("colon(5,-1,1)", [5, 4, 3, 2, 1]),
                          ("colon(1,0.5,2)", [1, 1.5, 2]),
                          ("colon(1,0,5)", []),
                          ("colon(3,1)", [])]:
            w = np.array([want], dtype=float) if want \
                else np.zeros((1, 0))
            case("colon", "x=%s;" % src, {"x": E(w)})

        # ---- transpose / page family / bsxfun / deal
        A = rand_mat(rng, (2, 3))
        Ac = A + 1j * rand_mat(rng, (2, 3))
        case("transpose", "x=transpose(%s);" % lit(Ac),
             {"x": E(Ac.T)})
        case("ctranspose", "x=ctranspose(%s);" % lit(Ac),
             {"x": E(Ac.conj().T)})
        P = rand_mat(rng, (2, 3, 2)) + 1j * rand_mat(rng, (2, 3, 2))
        case("pagetranspose", "x=pagetranspose(%s);" % lit(P),
             {"x": E(np.transpose(P, (1, 0, 2)))})
        case("pagectranspose", "x=pagectranspose(%s);" % lit(P),
             {"x": E(np.transpose(P.conj(), (1, 0, 2)))})
        A3 = rand_mat(rng, (2, 3, 2))
        B3 = rand_mat(rng, (3, 2, 2))
        case("pagemtimes", "x=pagemtimes(%s,%s);" % (lit(A3), lit(B3)),
             {"x": E(np.einsum("ijk,jlk->ilk", A3, B3))})
        B2 = rand_mat(rng, (3, 2))
        case("pagemtimes-expand", "x=pagemtimes(%s,%s);"
             % (lit(A3), lit(B2)),
             {"x": E(np.einsum("ijk,jl->ilk", A3, B2))})
        case("pagemtimes-transpose",
             "x=pagemtimes(%s,'transpose',%s,'none');"
             % (lit(np.transpose(A3, (1, 0, 2))), lit(B3)),
             {"x": E(np.einsum("ijk,jlk->ilk", A3, B3))})
        case("pagemtimes-ctranspose",
             "x=pagemtimes(%s,'ctranspose',%s,'none');"
             % (lit(np.transpose(P, (1, 0, 2))), lit(B3)),
             {"x": E(np.einsum("ijk,jlk->ilk", P.conj(), B3))})
        S = rand_mat(rng, (3, 3, 2))
        S = np.einsum("ijk,ljk->ilk", S, S) \
            + 3 * np.eye(3)[:, :, None]
        case("pageinv", "x=pageinv(%s);" % lit(S),
             {"x": E(np.linalg.inv(np.transpose(S, (2, 0, 1)))
                     .transpose(1, 2, 0))})
        case("pagenorm", "x=pagenorm(%s);" % lit(A3),
             {"x": E(np.array([[[np.linalg.norm(A3[:, :, 0], 2)],
                                [np.linalg.norm(A3[:, :, 1], 2)]]])
                     .reshape(1, 1, 2))})
        case("pagenorm-fro", "x=pagenorm(%s,'fro');" % lit(A3),
             {"x": E(np.array([np.linalg.norm(A3[:, :, 0], "fro"),
                               np.linalg.norm(A3[:, :, 1], "fro")])
                     .reshape(1, 1, 2))})
        case("pagesvd-s", "[u,s,v]=pagesvd(%s); x=size(s);"
             % lit(A3), {"x": E(np.array([[2.0, 3.0, 2.0]]))})
        sv = np.linalg.svd(np.transpose(A3, (2, 0, 1)),
                           compute_uv=False)
        case("pagesvd-svals",
             "[u,s,v]=pagesvd(%s); x=[s(1,1,1) s(2,2,1) "
             "s(1,1,2) s(2,2,2)];" % lit(A3),
             {"x": E(np.array([[sv[0, 0], sv[0, 1],
                                sv[1, 0], sv[1, 1]]]))})
        ev = np.linalg.eigvals(np.transpose(S, (2, 0, 1)))
        case("pageeig-size", "[v,d]=pageeig(%s); x=size(d);"
             % lit(S), {"x": E(np.array([[3.0, 3.0, 2.0]]))})
        case("pageeig-vals",
             "[v,d]=pageeig(%s); x=sort([d(1,1,1) d(2,2,1) "
             "d(3,3,1)]);" % lit(S),
             {"x": E(np.sort(ev[0].real).reshape(1, -1))})
        for name in ("pagetranspose", "pagectranspose", "pagemtimes",
                     "pagenorm", "pageinv", "pagesvd", "pageeig"):
            case("exist-" + name, "x=exist('%s');" % name,
                 {"x": E([[5.0]])})
        col = rand_mat(rng, (3, 1))
        row = rand_mat(rng, (1, 4))
        case("bsxfun-plus", "x=bsxfun(@plus,%s,%s);"
             % (lit(col), lit(row)), {"x": E(col + row)})
        case("bsxfun-times", "x=bsxfun(@times,%s,%s);"
             % (lit(col), lit(row)), {"x": E(col * row)})
        case("bsxfun-max", "x=bsxfun(@max,%s,%s);"
             % (lit(col), lit(row)), {"x": E(np.maximum(col, row))})
        case("bsxfun-eq", "x=bsxfun(@eq,%s,%s);"
             % (lit(col), lit(row)), {"x": Ebool(col == row)})
        case("deal", "[a,b]=deal(3,4);",
             {"a": E([[3.0]]), "b": E([[4.0]])})
        case("deal-one", "[a,b]=deal(5);",
             {"a": E([[5.0]]), "b": E([[5.0]])})

        # ---- invalid inputs
        for src in ["x=reshape(1:6,4,2);",
                    "x=reshape(1:6,[],[]);",
                    "x=permute(ones(2,3),[1 1]);",
                    "x=permute(ones(2,3),[1 0]);",
                    "x=flip(ones(2,3),0);",
                    "x=circshift(ones(2,3),[1 2 3 4]);",
                    "x=repmat(ones(2),-1,2);",
                    "x=repelem([1 2],-1);",
                    "x=cat(1,ones(2,3),ones(2,4));",
                    "x=cat(0,1,2);",
                    "x=sub2ind([2 3],3,1);",
                    "x=sub2ind([2 3],0,1);",
                    "x=padarray(ones(2),[1 1],'bogus');",
                    "x=padarray(ones(2),[-1 1]);",
                    "x=ones(-1,2);",
                    "x=size(ones(2),0);",
                    "x=diag(ones(2),0.5);",
                    "x=magic(-3);",
                    "x=shiftdim(ones(2,3),0.5);",
                    "x=rot90(ones(2),0.5);"]:
            case("invalid", src, invalid=True)


def run():
    build()
    total = bad = 0
    by_section, examples = {}, {}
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
        err = ""
        try:
            env = mr.run_source(c["src"]).env
            got = {k: canon(env[k]) for k in c["expect"]}
        except Exception as e:
            got, err = None, "%s: %s" % (type(e).__name__, e)
        for k, want in c["expect"].items():
            total += len(want)
            if got is None:
                miss = len(want)
            else:
                g = got[k]
                miss = sum(1 for a, b in zip(g, want) if a != b) \
                    + abs(len(g) - len(want))
            if miss:
                bad += miss
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + miss
                examples.setdefault(
                    c["section"],
                    "%s var %s %s" % (c["src"][:130], k, err))
    print("array fuzz370: %d/%d elements mismatched, %d cases"
          % (bad, total, len(CASES)))
    for s in sorted(by_section):
        print("  %-22s %6d  e.g. %s" % (s, by_section[s],
                                        examples[s][:220]))
    return bad, total


if __name__ == "__main__":
    sys.exit(0 if run()[0] == 0 else 1)
