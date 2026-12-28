#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 198 (Lane 2): FFT family differential fuzz.

Reference: NumPy for transform values, MathWorks documented
contract for everything around them:
  - fft/ifft(X[,n[,dim[,symflag]]]): first non-singleton dim by
    default (a 0 size is non-singleton, so fft(zeros(1,0),3) is
    1-by-3); n is [] or a NONNEGATIVE integer scalar -- n=0
    returns an empty matrix (size 0 along dim); pad/truncate to
    n; dim a positive integer scalar; dim > ndims with n=[]
    returns X itself, with n given pads/truncates the singleton
    dimension to n.  fft output is always complex.
  - ifft tests conjugate symmetry (v(k) = conj(v(-k)), DC and
    Nyquist real): a symmetric input gives a REAL output without
    any flag; 'nonsymmetric' forces complex.  'symmetric' treats
    the input as conjugate symmetric by ignoring the second half
    (negative frequencies): indices 0..floor(N/2) are kept (DC /
    Nyquist imaginary parts ignored), the rest are the conjugate
    mirror.  ifft2/ifftn take the same symflag and the same
    symmetry test (2-D/ND Hermitian).
  - fft2/ifft2(X,m,n): m,n positive integer scalars, pad/truncate
    the first two dims, pages transform independently.
  - fftn/ifftn(X,sz): sz a vector of positive integers with
    length(sz) >= ndims(X); longer sz pads new dimensions.
  - fftshift/ifftshift(X[,dim]): rearrangement only, class
    preserved (logical stays logical), dim > ndims is identity.
  - trailing singleton dimensions do not exist in output size.
  - NaN/Inf propagate partwise as in NumPy.

Excluded as unverified: fft2 with m only or [] m/n (Taraz
extension), single/int classes (no single in Taraz), sparse
input, char/cell fftshift (documented types exclude them --
probed as errors), arbitrary non-Hermitian input to
ifft2/ifftn 'symmetric' (which half is kept is not documented
precisely enough; exactly-Hermitian inputs are fuzzed), empty
result dtype, snap-tiny relative error below 1e-9.
"""
import math
import random
import sys
from collections import Counter

import numpy as np

import mr

MISM = []
CLASS_N = Counter()


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, complex):
        return f"({fmt(v.real)}+{fmt(v.imag)}*1i)"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return repr(v)
    return repr(v)


def src_of(arr):
    """Taraz source for a numpy array (<=3-D)."""
    if arr.dtype == bool:
        vals = [bool(v) for v in arr.ravel(order="F")]
    elif np.iscomplexobj(arr):
        vals = [complex(v) for v in arr.ravel(order="F")]
    else:
        vals = [float(v) for v in arr.ravel(order="F")]
    flat = "[" + " ".join(fmt(v) for v in vals) + "]"
    if arr.ndim == 2 and arr.shape[0] > 0 and arr.shape[1] > 0:
        rows = []
        for i in range(arr.shape[0]):
            row = []
            for j in range(arr.shape[1]):
                v = arr[i, j]
                row.append(fmt(bool(v) if arr.dtype == bool else
                               complex(v) if np.iscomplexobj(arr)
                               else float(v)))
            rows.append(" ".join(row))
        return "[" + ";".join(rows) + "]"
    dims = ", ".join(str(s) for s in arr.shape)
    return f"reshape({flat}, {dims})" if dims else flat


def trim(shape):
    shape = list(shape)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


def first_nonsingleton(shape):
    for i, s in enumerate(shape):
        if s != 1:
            return i
    return 0


def pad_trunc(arr, shape):
    out = np.zeros(shape, dtype=complex)
    sl = tuple(slice(0, min(a, b)) for a, b in zip(arr.shape, shape))
    if arr.size and all(s > 0 for s in shape):
        out[sl] = arr[sl]
    return out


def hermitian(arr, axes):
    """Exact conjugate symmetry X[idx] = conj(X[-idx]) over axes."""
    idx = [np.arange(s) for s in arr.shape]
    neg = []
    for ax, s in enumerate(arr.shape):
        i = np.arange(s)
        neg.append((-i) % s if ax in axes else i)
    grids = np.ix_(*neg)
    return bool(np.array_equal(arr, np.conj(arr[grids])))


def symmetrize_1d(arr, axis):
    """Keep indices 0..floor(N/2) along axis (DC/Nyquist imag
    dropped), mirror-conjugate the rest."""
    n = arr.shape[axis]
    out = np.array(arr, dtype=complex)
    keep = n // 2 + 1
    for k in range(n):
        src = k if k < keep else n - k
        dst = [slice(None)] * arr.ndim
        src_sl = [slice(None)] * arr.ndim
        dst[axis] = k
        src_sl[axis] = src
        if k < keep:
            out[tuple(dst)] = arr[tuple(src_sl)]
        else:
            out[tuple(dst)] = np.conj(arr[tuple(src_sl)])
    for k in {0, n // 2 if n % 2 == 0 else -1}:
        if k >= 0:
            sl = [slice(None)] * arr.ndim
            sl[axis] = k
            out[tuple(sl)] = np.real(out[tuple(sl)])
    return out


def ref_fft1(name, arr, n, dim, symflag=None):
    """Returns (array, dtype_kind) or 'error' handled by caller.
    n: None = absent/[] ; dim: None = default."""
    arr = arr.reshape(trim(arr.shape))
    shape = list(arr.shape)
    if dim is None:
        dim = first_nonsingleton(shape)
    if dim >= len(shape):
        if n is None:
            return arr.copy(), ("bool" if arr.dtype == bool else
                                "complex" if np.iscomplexobj(arr)
                                else "float")
        shape = shape + [1] * (dim + 1 - len(shape))
    if n is None:
        n = shape[dim]
    out_shape = list(shape)
    out_shape[dim] = n
    work = pad_trunc(np.asarray(arr, dtype=complex), out_shape) \
        if len(out_shape) == arr.ndim else pad_trunc(
            np.asarray(arr, dtype=complex).reshape(
                arr.shape + (1,) * (len(out_shape) - arr.ndim)),
            out_shape)
    if n == 0 or work.size == 0:
        return np.zeros(trim(out_shape), dtype=complex), "empty"
    if name == "ifft" and symflag == "symmetric":
        work = symmetrize_1d(work, dim)
        out = np.fft.ifft(work, axis=dim)
        return out.real.reshape(trim(out_shape)), "float"
    fn = np.fft.fft if name == "fft" else np.fft.ifft
    out = fn(work, axis=dim)
    if name == "ifft" and symflag != "nonsymmetric" \
            and hermitian(work, {dim}):
        return out.real.reshape(trim(out_shape)), "float"
    return out.reshape(trim(out_shape)), "complex"


def ref_fft2(name, arr, m, n, symflag=None):
    arr = arr.reshape(trim(arr.shape))
    shape = list(arr.shape)
    while len(shape) < 2:
        shape.append(1)
    if m is None:
        m = shape[0]
    if n is None:
        n = shape[1]
    out_shape = [m, n] + shape[2:]
    work = pad_trunc(np.asarray(arr, dtype=complex).reshape(shape),
                     out_shape)
    if work.size == 0:
        return np.zeros(trim(out_shape), dtype=complex), "empty"
    fn = np.fft.fft2 if name == "fft2" else np.fft.ifft2
    out = fn(work, axes=(0, 1))
    if name == "ifft2" and symflag == "symmetric":
        return out.real.reshape(trim(out_shape)), "float"
    if name == "ifft2" and symflag != "nonsymmetric" \
            and hermitian(work, {0, 1}):
        return out.real.reshape(trim(out_shape)), "float"
    return out.reshape(trim(out_shape)), "complex"


def ref_fftn(name, arr, sz, symflag=None):
    arr = arr.reshape(trim(arr.shape))
    if sz is None:
        sz = list(arr.shape)
    work = pad_trunc(np.asarray(arr, dtype=complex).reshape(
        arr.shape + (1,) * max(0, len(sz) - arr.ndim)), list(sz))
    if work.size == 0:
        return np.zeros(trim(sz), dtype=complex), "empty"
    fn = np.fft.fftn if name == "fftn" else np.fft.ifftn
    out = fn(work)
    axes = set(range(len(sz)))
    if name == "ifftn" and symflag == "symmetric":
        return out.real.reshape(trim(sz)), "float"
    if name == "ifftn" and symflag != "nonsymmetric" \
            and hermitian(work, axes):
        return out.real.reshape(trim(sz)), "float"
    return out.reshape(trim(sz)), "complex"


def part_eq(a, b, tol):
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= tol


def check(cls, src, expected):
    CLASS_N[cls] += 1
    try:
        got = mr.run_source(src).env["x"]
    except mr.EvalError as e:
        if expected != "error":
            MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    if expected == "error":
        MISM.append((cls, src, f"no error, got "
                               f"{type(got).__name__} "
                               f"{getattr(got, 'shape', '')} "
                               f"{getattr(got, 'dtype', '')}"))
        return
    exp, kind = expected
    if not isinstance(got, np.ndarray):
        MISM.append((cls, src, f"not dense: {type(got).__name__}"))
        return
    if tuple(got.shape) != tuple(exp.shape):
        MISM.append((cls, src, f"shape {got.shape} != {exp.shape}"))
        return
    if kind == "bool" and got.dtype != bool:
        MISM.append((cls, src, f"dtype {got.dtype} != logical"))
        return
    if kind == "float" and np.iscomplexobj(got):
        MISM.append((cls, src, "complex dtype, expected real"))
        return
    if kind == "complex" and not np.iscomplexobj(got):
        MISM.append((cls, src, f"dtype {got.dtype}, expected complex"))
        return
    scale = 1.0
    finite = np.abs(exp[np.isfinite(exp)]) if exp.size else []
    if len(finite):
        scale = max(1.0, float(np.max(finite)))
    tol = 1e-9 * scale
    for a, b in zip(got.ravel(order="F"), exp.ravel(order="F")):
        a, b = complex(a), complex(b)
        if not (part_eq(a.real, b.real, tol)
                and part_eq(a.imag, b.imag, tol)):
            MISM.append((cls, src,
                         f"values {got.ravel(order='F').tolist()} "
                         f"!= {exp.ravel(order='F').tolist()}"))
            return


POOL = [-4.0, -1.5, -0.5, 0.0, 0.5, 1.0, 2.0, 3.5]


def rand_arr(rng, shape, kind="real"):
    n = int(np.prod(shape)) if shape else 0
    if kind == "bool":
        vals = [rng.random() < 0.5 for _ in range(n)]
        return np.array(vals, dtype=bool).reshape(shape, order="F")
    if kind == "complex":
        vals = [complex(rng.choice(POOL), rng.choice(POOL))
                for _ in range(n)]
        return np.array(vals, dtype=complex).reshape(shape, order="F")
    if kind == "nan_inf":
        pool = POOL + [float("nan"), float("inf"), float("-inf")]
        vals = [rng.choice(pool) for _ in range(n)]
        return np.array(vals, dtype=float).reshape(shape, order="F")
    vals = [rng.choice(POOL) for _ in range(n)]
    return np.array(vals, dtype=float).reshape(shape, order="F")


def rand_shape(rng, nd=None):
    nd = nd or rng.choice([2, 2, 2, 3])
    shape = [rng.randint(1, 5) for _ in range(nd)]
    if rng.random() < 0.25:
        shape[rng.randrange(nd)] = 1
    return shape


def gen_fft1(rng, cls):
    name = "fft" if cls in ("core_fft", "zero_length",
                            "dim_beyond", "empty") else "ifft"
    if cls == "empty":
        shape = rng.choice([(0, 0), (0, 1), (1, 0), (0, 3), (3, 0),
                            (1, 0, 2), (2, 1, 0), (0, 2, 2)])
        arr = np.zeros(shape)
        n = rng.choice([None, 0, 1, 2, 4])
        dim = rng.choice([None, None, 0, 1, 2])
        parts = [src_of(arr)]
        if n is not None or dim is not None:
            parts.append("[]" if n is None else str(n))
        if dim is not None:
            parts.append(str(dim + 1))
        src = f"x = {name}({', '.join(parts)});"
        check(cls, src, ref_fft1(name, arr, n, dim))
        return
    shape = rand_shape(rng)
    kind = rng.choice(["real", "real", "complex"])
    arr = rand_arr(rng, shape, kind)
    if cls == "zero_length":
        n = 0
        dim = rng.choice([None, 0, 1, 2, 3])
    elif cls == "dim_beyond":
        n = rng.choice([None, 1, 2, 3])
        dim = rng.choice([2, 3, 4])
    else:
        n = rng.choice([None, None, 1, 2, 3, 4, 6, 8])
        dim = rng.choice([None, None, 0, 1, 2])
    symflag = None
    if name == "ifft" and rng.random() < 0.3:
        symflag = rng.choice(["symmetric", "nonsymmetric"])
    parts = [src_of(arr)]
    if dim is not None:
        parts.append("[]" if n is None else str(n))
        parts.append(str(dim + 1))
    elif n is not None:
        parts.append(str(n))
    if symflag:
        parts.append(f"'{symflag}'")
    src = f"x = {name}({', '.join(parts)});"
    check(cls, src, ref_fft1(name, arr, n, dim, symflag))


def gen_symmetric(rng):
    cls = "symmetric_flag"
    shape = rand_shape(rng)
    arr = rand_arr(rng, shape, rng.choice(["real", "complex"]))
    n = rng.choice([None, None, 2, 3, 4, 6])
    dim = rng.choice([None, 0, 1])
    parts = [src_of(arr)]
    if n is not None or dim is not None or rng.random() < 0.5:
        parts.append("[]" if n is None else str(n))
        if dim is not None:
            parts.append(str(dim + 1))
    parts.append("'symmetric'")
    src = f"x = ifft({', '.join(parts)});"
    check(cls, src, ref_fft1("ifft", arr, n, dim, "symmetric"))


def gen_autoreal(rng):
    cls = "ifft_autoreal"
    which = rng.choice(["ifft", "ifft2", "ifftn"])
    shape = rand_shape(rng, nd=2 if which != "fftn" else None)
    real = rand_arr(rng, shape)
    if which == "ifft":
        dim = rng.choice([None, 0, 1])
        d = first_nonsingleton(shape) if dim is None else dim
        spec = np.fft.fft(real, axis=d)
        parts = [src_of(spec)]
        if dim is not None:
            parts += ["[]", str(dim + 1)]
        flag = rng.choice([None, None, "nonsymmetric"])
        if flag:
            parts.append(f"'{flag}'")
        src = f"x = ifft({', '.join(parts)});"
        check(cls, src, ref_fft1("ifft", spec, None, dim, flag))
    elif which == "ifft2":
        spec = np.fft.fft2(real)
        flag = rng.choice([None, None, "symmetric", "nonsymmetric"])
        parts = [src_of(spec)] + ([f"'{flag}'"] if flag else [])
        src = f"x = ifft2({', '.join(parts)});"
        check(cls, src, ref_fft2("ifft2", spec, None, None, flag))
    else:
        spec = np.fft.fftn(real)
        flag = rng.choice([None, None, "symmetric", "nonsymmetric"])
        parts = [src_of(spec)] + ([f"'{flag}'"] if flag else [])
        src = f"x = ifftn({', '.join(parts)});"
        check(cls, src, ref_fftn("ifftn", spec, None, flag))


def gen_fft2(rng):
    cls = "fft2"
    name = rng.choice(["fft2", "ifft2"])
    shape = rand_shape(rng)
    arr = rand_arr(rng, shape, rng.choice(["real", "complex"]))
    if rng.random() < 0.5:
        src = f"x = {name}({src_of(arr)});"
        check(cls, src, ref_fft2(name, arr, None, None))
    else:
        m, n = rng.randint(1, 7), rng.randint(1, 7)
        src = f"x = {name}({src_of(arr)}, {m}, {n});"
        check(cls, src, ref_fft2(name, arr, m, n))


def gen_fftn(rng):
    cls = "fftn"
    name = rng.choice(["fftn", "ifftn"])
    shape = rand_shape(rng)
    arr = rand_arr(rng, shape, rng.choice(["real", "complex"]))
    r = rng.random()
    if r < 0.4:
        src = f"x = {name}({src_of(arr)});"
        check(cls, src, ref_fftn(name, arr, None))
    elif r < 0.55:
        # short sz / [] : documented error
        sz = [rng.randint(1, 4)] if rng.random() < 0.7 else []
        sz_src = "[" + " ".join(map(str, sz)) + "]"
        src = f"x = {name}({src_of(arr)}, {sz_src});"
        if len(sz) >= len(trim(shape)):
            check(cls, src, ref_fftn(name, arr, sz))
        else:
            check("fftn_short_sz", src, "error")
    else:
        k = len(shape) + rng.choice([0, 0, 1, 2])
        sz = [rng.randint(1, 6) for _ in range(k)]
        if rng.random() < 0.3:
            sz[-1] = 1  # trailing singleton must trim
        sep = ";" if rng.random() < 0.25 else " "
        sz_src = "[" + sep.join(map(str, sz)) + "]"
        src = f"x = {name}({src_of(arr)}, {sz_src});"
        check(cls, src, ref_fftn(name, arr, sz))


def gen_shift(rng):
    cls = "shift"
    name = rng.choice(["fftshift", "ifftshift"])
    shape = rand_shape(rng)
    kind = rng.choice(["real", "complex", "bool", "bool"])
    arr = rand_arr(rng, shape, kind)
    dim = rng.choice([None, None, 0, 1, 2, 4])
    parts = [src_of(arr)] + ([str(dim + 1)] if dim is not None
                             else [])
    src = f"x = {name}({', '.join(parts)});"
    fn = np.fft.fftshift if name == "fftshift" else np.fft.ifftshift
    if dim is None:
        exp = fn(arr)
    elif dim >= arr.ndim:
        exp = arr.copy()
    else:
        exp = fn(arr, axes=(dim,))
    exp = exp.reshape(trim(exp.shape))
    kind_out = "bool" if kind == "bool" else \
        "complex" if kind == "complex" else "float"
    check("logical_shift" if kind == "bool" else cls, src,
          (exp, kind_out))


def gen_nan_inf(rng):
    cls = "nan_inf"
    name = rng.choice(["fft", "ifft", "fft2", "fftn"])
    shape = rand_shape(rng, nd=2)
    arr = rand_arr(rng, shape, "nan_inf")
    if name in ("fft", "ifft"):
        check(cls, f"x = {name}({src_of(arr)});",
              ref_fft1(name, arr, None, None))
    elif name == "fft2":
        check(cls, f"x = fft2({src_of(arr)});",
              ref_fft2("fft2", arr, None, None))
    else:
        check(cls, f"x = fftn({src_of(arr)});",
              ref_fftn("fftn", arr, None))


ERROR_CASES = [
    "x = fft([1 2], -1);", "x = fft([1 2], 2.5);",
    "x = fft([1 2], NaN);", "x = fft([1 2], Inf);",
    "x = fft([1 2], [2 2]);", "x = fft([1 2], 2+1i);",
    "x = fft([1 2], 2, 0);", "x = fft([1 2], 2, -1);",
    "x = fft([1 2], 2, 1.5);", "x = fft([1 2], 2, NaN);",
    "x = fft([1 2], 2, Inf);", "x = fft([1 2], 2, [1 2]);",
    "x = fft([1 2], 2, 1+1i);", "x = fft('ab');",
    "x = fft({1 2});", "x = fft([1 2], 'symmetric');",
    "x = ifft([1 2], 'bogus');", "x = ifft([1 2], 2, 1, 'x');",
    "x = fft([1 2], 2, 1, 1);", "x = fft();",
    "x = fft2([1 2;3 4], 0, 2);", "x = fft2([1 2;3 4], 2, 0);",
    "x = fft2([1 2;3 4], -1, 2);", "x = fft2([1 2;3 4], 2.5, 2);",
    "x = fft2([1 2;3 4], NaN, 2);", "x = fft2([1 2;3 4], Inf, 2);",
    "x = fft2([1 2;3 4], 2, 2, 2);",
    "x = fftn([1 2;3 4], [0 2]);", "x = fftn([1 2;3 4], [-1 2]);",
    "x = fftn([1 2;3 4], [2.5 2]);", "x = fftn([1 2;3 4], [NaN 2]);",
    "x = fftn([1 2;3 4], [Inf 2]);", "x = fftn([1 2;3 4], [2+1i 2]);",
    "x = fftn([1 2;3 4], [2 2;2 2]);",
    "x = fftshift([1 2 3], 0);", "x = fftshift([1 2 3], -1);",
    "x = fftshift([1 2 3], 1.5);", "x = fftshift([1 2 3], NaN);",
    "x = fftshift([1 2 3], Inf);", "x = fftshift([1 2 3], []);",
    "x = fftshift([1 2 3], [1 2]);", "x = fftshift([1 2 3], 1+1i);",
    "x = fftshift('abcd');", "x = fftshift({1 2 3 4});",
    "x = fftshift([1 2], 1, 2);", "x = ifftshift();",
]


def run(seed, n):
    global MISM, CLASS_N
    MISM, CLASS_N = [], Counter()
    rng = random.Random(seed)
    gens = ([lambda: gen_fft1(rng, "core_fft")] * 3
            + [lambda: gen_fft1(rng, "core_ifft")] * 3
            + [lambda: gen_fft2(rng)] * 2
            + [lambda: gen_fftn(rng)] * 2
            + [lambda: gen_shift(rng)] * 2
            + [lambda: gen_symmetric(rng)] * 2
            + [lambda: gen_autoreal(rng)] * 2
            + [lambda: gen_nan_inf(rng)]
            + [lambda: gen_fft1(rng, "zero_length")]
            + [lambda: gen_fft1(rng, "dim_beyond")]
            + [lambda: gen_fft1(rng, "empty")]
            + [lambda: check("error_contract",
                             rng.choice(ERROR_CASES), "error")] * 2)
    for _ in range(n):
        rng.choice(gens)()
    by = Counter(c for c, _, _ in MISM)
    print(f"seed {seed}: cases {sum(CLASS_N.values())} "
          f"mismatches {len(MISM)}")
    for cls in sorted(CLASS_N):
        print(f"  {cls}: {by.get(cls, 0)}/{CLASS_N[cls]}")
    seen = Counter()
    for cls, src, why in MISM:
        if seen[cls] < 3:
            print(f"  [{cls}] {src}  -- {why}")
            seen[cls] += 1
    return len(MISM)


if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]] or [198198, 2718, 42]
    total = sum(run(s, 1700) for s in seeds)
    print(f"TOTAL mismatches {total}")
