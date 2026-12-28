#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 302 Lane-2 fuzz: FFT/spectral family vs NumPy/SciPy + MathWorks contract.

Adaptations (documented MathWorks contract vs NumPy/SciPy):
- fft/ifft operate along the first non-singleton dimension by
  default (matrix: columns, row vector: along the row); n pads
  with trailing zeros or truncates; n=[] is the default length;
  dim may exceed ndims (length-1 dimension, padded to n).
- ifft/ifft2/ifftn 'symmetric' treats the spectrum as conjugate
  symmetric: only the first half (DC..Nyquist) is used, DC and
  Nyquist imaginary parts are ignored, the rest is the conjugate
  mirror, output is real.  'nonsymmetric' is the plain inverse.
  A half spectrum zero-padded to full length with 'symmetric'
  equals the inverse of the full conjugate-symmetric spectrum.
- fft2(X,m,n) / fftn(X,sz) pad/truncate each transformed
  dimension; fft2 on an N-D array transforms each page;
  length(sz) must be at least ndims(X).
- fftshift/ifftshift swap halves along all dimensions, or one
  dim; dim beyond ndims is a no-op.
- dct/idct are unitary (scipy norm='ortho'), Type 1..4 (DCT-2
  default, DCT-2/DCT-3 inverse pair, DCT-1/DCT-4 self-inverse);
  n pads/truncates, [] placeholders keep defaults, dim selects
  the axis.  dct2/idct2 are the separable 2-D unitary transform
  with optional m,n size.  dctmtx/dftmtx are the transform
  matrices.
- czt(x,m,w,a): y(k) = sum_n x(n) * (a*w^-k)^-n, defaults
  m=length, w=exp(-2i*pi/m), a=1 (the DFT); matrix columnwise.
  (Taraz's extra dim argument is judged against the same
  definition along that dimension.)
- goertzel(x,i[,dim]): DFT bins at 1-based indices i.
- hilbert(xr[,n]): analytic signal, n-point FFT (pad/truncate,
  output length n), matrix columnwise, row vector along the row,
  imaginary part of complex input ignored (scipy.signal.hilbert).
- rceps(x) = real(ifft(log(abs(fft(x))))) along the working dim.
- nextpow2(n): smallest p with 2^p >= abs(n), elementwise
  (nextpow2(0)=0).
- fftw('planner') returns the planner method ('estimate'
  default), fftw('planner',method) sets it and returns the
  previous; fftw('dwisdom'/'swisdom') returns saved wisdom,
  fftw(wisdom,info) applies it ([] clears) and returns the
  previous.  String results count as one element each.
Element counting: shape error / error-instead-of-value counts
all reference elements; invalid-input case counts 1 and must
raise mr.EvalError (raw Python leak = mismatch).  NaN/Inf are
compared componentwise (NaN matches NaN, Inf matches same-sign
Inf) on patterns where the DFT definition is unambiguous.
"""
import sys
import numpy as np
from scipy.fft import dct as sp_dct, idct as sp_idct, dctn, idctn
from scipy.signal import hilbert as sp_hilbert
import mr

SEEDS = [302302, 2718, 42]
stats = {}
examples = {}


def fmt(a):
    a = np.asarray(a)
    if a.ndim == 0:
        v = a.item()
        if isinstance(v, complex) or np.iscomplexobj(a):
            return f"({v.real!r}+{v.imag!r}i)"
        return repr(float(v))
    if a.ndim == 1:
        return "[" + " ".join(fmt(v) for v in a) + "]"
    return "[" + ";".join(" ".join(fmt(v) for v in row) for row in a) + "]"


def fmt_nd(a):
    a = np.asarray(a)
    flat = " ".join(fmt(v) for v in a.ravel(order="F"))
    dims = ",".join(str(s) for s in a.shape)
    return f"reshape([{flat}],{dims})"


def run(src):
    return mr.run_source(src).env["x"]


def _comp_ok(g, r):
    if np.isnan(r):
        return np.isnan(g)
    if np.isinf(r):
        return g == r
    return np.isfinite(g) and abs(g - r) <= 1e-8 * max(1.0, abs(r))


def check(sec, src, ref):
    ref = np.asarray(ref, dtype=complex)
    st = stats.setdefault(sec, [0, 0]); st[1] += max(ref.size, 1)
    try:
        got = np.asarray(run(src), dtype=complex)
    except Exception as e:
        st[0] += max(ref.size, 1)
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e} refshape={ref.shape}")
        return
    if got.shape != ref.shape:
        if got.size == ref.size == 1:
            got = got.reshape(ref.shape)
        else:
            st[0] += max(ref.size, 1)
            examples.setdefault(sec, f"{src} shape {got.shape} ref {ref.shape}")
            return
    bad = sum(0 if ((np.isnan(r.real) and np.isnan(g.real))
                    or (np.isnan(r.imag) and np.isnan(g.imag))
                    or (_comp_ok(g.real, r.real)
                        and _comp_ok(g.imag, r.imag))) else 1
              for g, r in zip(got.ravel(), ref.ravel()))
    st[0] += bad
    if bad:
        examples.setdefault(sec, f"{src} got={got} ref={ref}")


def check_err(sec, src):
    st = stats.setdefault(sec, [0, 0]); st[1] += 1
    try:
        run(src)
        st[0] += 1; examples.setdefault(sec, f"{src} -> no error")
    except mr.EvalError:
        pass
    except Exception as e:
        st[0] += 1; examples.setdefault(sec, f"{src} -> raw {type(e).__name__}: {e}")


def check_str(sec, src, ref):
    st = stats.setdefault(sec, [0, 0]); st[1] += 1
    try:
        got = run(src)
    except Exception as e:
        st[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e} ref={ref!r}")
        return
    # char array may come back as str or array of chars/codes
    if isinstance(got, str):
        s = got
    else:
        arr = np.asarray(got)
        if arr.dtype.kind in "US":
            s = "".join(arr.ravel().astype(str))
        elif arr.size == 0:
            s = ""
        else:
            s = "".join(chr(int(c)) for c in arr.ravel())
    if s != ref:
        st[0] += 1
        examples.setdefault(sec, f"{src} got={s!r} ref={ref!r}")


def first_nonsingleton(shape):
    for i, s in enumerate(shape):
        if s != 1:
            return i
    return 0


def sym_spectrum(Y, axis):
    """Conjugate-symmetrize spectrum along axis from its first half."""
    Y = np.array(Y, dtype=complex)
    n = Y.shape[axis]
    if n == 0:
        return Y
    Y = np.moveaxis(Y, axis, 0)
    out = Y.copy()
    out[0] = out[0].real
    if n % 2 == 0 and n > 1:
        out[n // 2] = out[n // 2].real
    for k in range(n // 2 + 1, n):
        out[k] = np.conj(Y[n - k])
    return np.moveaxis(out, 0, axis)


def pad_trunc(a, n, axis):
    a = np.asarray(a, dtype=complex)
    if n is None:
        return a
    shape = list(a.shape)
    if axis >= len(shape):
        shape += [1] * (axis - len(shape) + 1)
        a = a.reshape(shape)
    shape[axis] = n
    out = np.zeros(shape, dtype=complex)
    src = [slice(None)] * len(shape)
    dst = [slice(None)] * len(shape)
    take = min(n, a.shape[axis])
    src[axis] = slice(0, take); dst[axis] = slice(0, take)
    out[tuple(dst)] = a[tuple(src)]
    return out


def ifft_sym_ref(a, n=None, axis=None):
    a = np.asarray(a, dtype=complex)
    if axis is None:
        axis = first_nonsingleton(a.shape)
    Y = pad_trunc(a, n, axis)
    return np.fft.ifft(sym_spectrum(Y, axis), axis=axis).real


def dct_ref(a, n=None, axis=0, typ=2, inverse=False):
    a = np.asarray(a, dtype=complex)
    fn = sp_idct if inverse else sp_dct
    if np.all(a.imag == 0):
        return fn(a.real, type=typ, n=n, axis=axis, norm="ortho")
    return (fn(a.real, type=typ, n=n, axis=axis, norm="ortho")
            + 1j * fn(a.imag, type=typ, n=n, axis=axis, norm="ortho"))


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    # ---------- fft / ifft vectors ----------
    for trial in range(5):
        n = int(rng.choice([1, 2, 3, 5, 7, 8, 13, 16]))
        v = rng.normal(0, 2, n)
        vc = v + 1j * rng.normal(0, 2, n)
        for vec, tag in [(v, "real"), (vc, "complex")]:
            check(f"fft-vec-{tag}", f"x=fft({fmt(vec)});",
                  np.fft.fft(vec).reshape(1, -1))
            check(f"fft-vec-{tag}", f"x=fft({fmt(vec.reshape(-1,1))});",
                  np.fft.fft(vec).reshape(-1, 1))
            check(f"ifft-vec-{tag}", f"x=ifft({fmt(vec)});",
                  np.fft.ifft(vec).reshape(1, -1))
            for m in [max(1, n - 2), n + 3]:
                shp = (m, 1) if n == 1 else (1, m)
                check("fft-n", f"x=fft({fmt(vec)},{m});",
                      np.fft.fft(vec, m).reshape(shp))
                check("ifft-n", f"x=ifft({fmt(vec)},{m});",
                      np.fft.ifft(vec, m).reshape(shp))
        check("fft-empty-n", f"x=fft({fmt(v)},[]);",
              np.fft.fft(v).reshape(1, -1))
    # ---------- fft / ifft matrix + dim ----------
    M = rng.normal(0, 2, (4, 3))
    Mc = M + 1j * rng.normal(0, 2, (4, 3))
    for A in (M, Mc):
        check("fft-matrix", f"x=fft({fmt(A)});", np.fft.fft(A, axis=0))
        check("fft-dim2", f"x=fft({fmt(A)},[],2);", np.fft.fft(A, axis=1))
        check("fft-dim-n", f"x=fft({fmt(A)},6,2);", np.fft.fft(A, 6, axis=1))
        check("fft-dim-n", f"x=fft({fmt(A)},2,1);", np.fft.fft(A, 2, axis=0))
        check("ifft-matrix", f"x=ifft({fmt(A)});", np.fft.ifft(A, axis=0))
        check("ifft-dim2", f"x=ifft({fmt(A)},[],2);", np.fft.ifft(A, axis=1))
    check("fft-dim-beyond", f"x=fft({fmt(M)},3,3);",
          np.fft.fft(M[:, :, None], 3, axis=2))
    check("fft-scalar", "x=fft(5);", np.array([[5.]]))
    check("fft-scalar-n", "x=fft(5,4);", np.fft.fft([5.], 4).reshape(4, 1))
    check("fft-zero-n", "x=fft([1 2 3],0);", np.empty((1, 0)))
    check("fft-zero-n", "x=fft([1 2;3 4],0);", np.empty((0, 2)))
    # ND
    A3 = rng.normal(0, 2, (2, 3, 4))
    check("fft-nd", f"x=fft({fmt_nd(A3)});", np.fft.fft(A3, axis=0))
    check("fft-nd-dim", f"x=fft({fmt_nd(A3)},5,3);", np.fft.fft(A3, 5, axis=2))
    check("ifft-nd-dim", f"x=ifft({fmt_nd(A3)},2,2);", np.fft.ifft(A3, 2, axis=1))
    # empty shapes
    check("fft-empty", "x=fft([]);", np.empty((0, 0)))
    check("fft-empty", "x=fft(zeros(0,3));", np.empty((0, 3)))
    check("fft-empty", "x=fft(zeros(3,0));", np.empty((3, 0)))
    check("fft-empty", "x=fft(zeros(0,3),5,1);", np.zeros((5, 3)))
    check("ifft-empty", "x=ifft([]);", np.empty((0, 0)))
    # Inf / NaN (unambiguous patterns)
    check("fft-infnan", "x=fft([Inf 0 0]);", np.array([[np.inf] * 3]))
    check("fft-infnan", "x=fft([1 Inf]);", np.array([[np.inf, -np.inf]]))
    check("fft-infnan", "x=fft([NaN 1 2]);", np.full((1, 3), np.nan))
    check("ifft-infnan", "x=ifft([Inf 0]);", np.array([[np.inf, np.inf]]))
    check("fft-infnan", "x=fft([1 NaN;2 3]);",
          np.array([[3., np.nan], [-1., np.nan]]))
    # isreal contract
    check("isreal", "x=isreal(fft([1 2 3]));", np.array([[0.]]))
    check("isreal", "x=isreal(ifft([6 -1.5+0.8660254037844386i -1.5-0.8660254037844386i]));",
          np.array([[1.]]))
    check("isreal", "x=isreal(ifft([6 -1.5+0.8660254037844386i -1.5-0.8660254037844386i],'symmetric'));",
          np.array([[1.]]))
    # ---------- ifft symmetric ----------
    for n in [4, 5, 8, 7]:
        sig = rng.normal(0, 2, n)
        Y = np.fft.fft(sig)
        check("ifft-symmetric", f"x=ifft({fmt(Y)},'symmetric');",
              sig.reshape(1, -1))
        check("ifft-nonsymmetric", f"x=ifft({fmt(Y)},'nonsymmetric');",
              np.fft.ifft(Y).reshape(1, -1))
        # half spectrum zero-padded
        half = Y[: n // 2 + 1]
        padded = np.concatenate([half, np.zeros(n - len(half))])
        check("ifft-symmetric-half", f"x=ifft({fmt(padded)},'symmetric');",
              sig.reshape(1, -1))
        # implicit: half spectrum with n argument
        check("ifft-symmetric-half", f"x=ifft({fmt(half)},{n},'symmetric');",
              sig.reshape(1, -1))
        # non-symmetric input: first half wins
        Ybad = Y + rng.normal(0, 1, n)
        check("ifft-symmetric-bad", f"x=ifft({fmt(Ybad)},'symmetric');",
              ifft_sym_ref(Ybad).reshape(1, -1))
        check("ifft-symmetric-n", f"x=ifft({fmt(Y)},{n+3},'symmetric');",
              ifft_sym_ref(Y, n + 3).reshape(1, -1))
    check("ifft-symmetric-dim",
          f"x=ifft({fmt(np.fft.fft(M,axis=1))},[],2,'symmetric');", M)
    check("ifft-symmetric-dim",
          f"x=ifft({fmt(M)},[],2,'symmetric');",
          np.apply_along_axis(lambda r: ifft_sym_ref(r), 1, M))
    # ---------- fft2 / ifft2 ----------
    for A in (M, Mc):
        check("fft2", f"x=fft2({fmt(A)});", np.fft.fft2(A))
        check("ifft2", f"x=ifft2({fmt(A)});", np.fft.ifft2(A))
        check("fft2-size", f"x=fft2({fmt(A)},6,5);", np.fft.fft2(A, s=(6, 5)))
        check("fft2-size", f"x=fft2({fmt(A)},2,2);", np.fft.fft2(A, s=(2, 2)))
        check("fft2-size1", f"x=fft2({fmt(A)},6);", np.fft.fft2(A, s=(6, A.shape[1])))
        check("ifft2-size", f"x=ifft2({fmt(A)},6,5);", np.fft.ifft2(A, s=(6, 5)))
    check("fft2-nd", f"x=fft2({fmt_nd(A3)});", np.fft.fft2(A3, axes=(0, 1)))
    check("fft2-empty", "x=fft2([]);", np.empty((0, 0)))
    check("fft2-vec", f"x=fft2({fmt(M[0])});", np.fft.fft2(M[0].reshape(1, -1)))
    Y2 = np.fft.fft2(M)
    check("ifft2-symmetric", f"x=ifft2({fmt(Y2)},'symmetric');", M)
    check("ifft2-nonsymmetric", f"x=ifft2({fmt(Y2)},'nonsymmetric');", M)
    # ---------- fftn / ifftn ----------
    check("fftn", f"x=fftn({fmt(M)});", np.fft.fftn(M))
    check("fftn", f"x=fftn({fmt_nd(A3)});", np.fft.fftn(A3))
    check("ifftn", f"x=ifftn({fmt_nd(A3)});", np.fft.ifftn(A3))
    check("fftn-size", f"x=fftn({fmt(M)},[6 5]);", np.fft.fftn(M, s=(6, 5)))
    check("fftn-size", f"x=fftn({fmt(M)},[2 2 3]);", np.fft.fftn(M[:, :, None], s=(2, 2, 3)))
    check("fftn-size", f"x=fftn({fmt_nd(A3)},[3 2 5]);",
          np.fft.fftn(A3, s=(3, 2, 5)))
    check("ifftn-size", f"x=ifftn({fmt(M)},[6 5]);", np.fft.ifftn(M, s=(6, 5)))
    check("fftn-scalar", "x=fftn(5);", np.array([[5.]]))
    check("fftn-empty", "x=fftn([]);", np.empty((0, 0)))
    Yn = np.fft.fftn(A3)
    check("ifftn-symmetric", f"x=ifftn({fmt_nd(Yn)},'symmetric');", A3)
    check("ifftn-nonsymmetric", f"x=ifftn({fmt(M)},'nonsymmetric');",
          np.fft.ifftn(M))
    # ---------- fftshift / ifftshift ----------
    for n in [4, 5, 1]:
        v = rng.normal(0, 2, n)
        check("fftshift-vec", f"x=fftshift({fmt(v)});",
              np.fft.fftshift(v).reshape(1, -1))
        check("ifftshift-vec", f"x=ifftshift({fmt(v)});",
              np.fft.ifftshift(v).reshape(1, -1))
        check("fftshift-vec", f"x=fftshift({fmt(v.reshape(-1,1))});",
              np.fft.fftshift(v).reshape(-1, 1))
    check("fftshift-matrix", f"x=fftshift({fmt(M)});", np.fft.fftshift(M))
    check("fftshift-dim", f"x=fftshift({fmt(M)},1);", np.fft.fftshift(M, axes=0))
    check("fftshift-dim", f"x=fftshift({fmt(M)},2);", np.fft.fftshift(M, axes=1))
    check("ifftshift-dim", f"x=ifftshift({fmt(M)},2);", np.fft.ifftshift(M, axes=1))
    check("fftshift-dim-beyond", f"x=fftshift({fmt(M)},3);", M)
    check("fftshift-nd", f"x=fftshift({fmt_nd(A3)});", np.fft.fftshift(A3))
    check("fftshift-nd-dim", f"x=fftshift({fmt_nd(A3)},3);",
          np.fft.fftshift(A3, axes=2))
    check("fftshift-empty", "x=fftshift([]);", np.empty((0, 0)))
    check("fftshift-infnan", "x=fftshift([Inf NaN 1]);",
          np.array([[1., np.inf, np.nan]]))
    # ---------- dct / idct ----------
    for trial in range(3):
        n = int(rng.choice([2, 3, 5, 8]))
        v = rng.normal(0, 2, n)
        vc = v + 1j * rng.normal(0, 2, n)
        for typ in [1, 2, 3, 4]:
            check(f"dct-type{typ}", f"x=dct({fmt(v)},'Type',{typ});",
                  dct_ref(v, axis=0, typ=typ).reshape(1, -1))
            check(f"idct-type{typ}", f"x=idct({fmt(v)},'Type',{typ});",
                  dct_ref(v, axis=0, typ=typ, inverse=True).reshape(1, -1))
        check("dct-default", f"x=dct({fmt(v)});",
              dct_ref(v, axis=0).reshape(1, -1))
        check("dct-complex", f"x=dct({fmt(vc)});",
              dct_ref(vc, axis=0).reshape(1, -1))
        check("dct-n", f"x=dct({fmt(v)},{n+3});",
              dct_ref(v, n=n + 3, axis=0).reshape(1, -1))
        check("dct-n", f"x=dct({fmt(v)},{max(2,n-1)});",
              dct_ref(v, n=max(2, n - 1), axis=0).reshape(1, -1))
        check("idct-n", f"x=idct({fmt(v)},{n+2});",
              dct_ref(v, n=n + 2, axis=0, inverse=True).reshape(1, -1))
    check("dct-matrix", f"x=dct({fmt(M)});", dct_ref(M, axis=0))
    check("dct-dim2", f"x=dct({fmt(M)},[],2);", dct_ref(M, axis=1))
    check("dct-dim-n", f"x=dct({fmt(M)},6,2);", dct_ref(M, n=6, axis=1))
    check("idct-dim2", f"x=idct({fmt(M)},[],2);",
          dct_ref(M, axis=1, inverse=True))
    # documented [] placeholders with Type
    v3 = rng.normal(0, 2, 5)
    check("dct-placeholder", f"x=dct({fmt(v3)},[],[],'Type',3);",
          dct_ref(v3, axis=0, typ=3).reshape(1, -1))
    check("dct-placeholder", f"x=dct({fmt(v3)},7,[],'Type',4);",
          dct_ref(v3, n=7, axis=0, typ=4).reshape(1, -1))
    check("dct-placeholder", f"x=idct({fmt(v3)},[],[],'Type',3);",
          dct_ref(v3, axis=0, typ=3, inverse=True).reshape(1, -1))
    check("dct-placeholder", f"x=dct({fmt(M)},[],[],'Type',4);",
          dct_ref(M, axis=0, typ=4))
    check("dct-scalar", "x=dct(5);", np.array([[5.]]))
    check("dct-infnan", "x=dct([NaN 1 2]);", np.full((1, 3), np.nan))
    # dct2 / idct2 / matrices
    check("dct2", f"x=dct2({fmt(M)});", dctn(M, type=2, norm="ortho"))
    check("idct2", f"x=idct2({fmt(M)});", idctn(M, type=2, norm="ortho"))
    check("dct2-size", f"x=dct2({fmt(M)},6,5);",
          dctn(M, type=2, norm="ortho", s=(6, 5)))
    check("dct2-size", f"x=dct2({fmt(M)},2,2);",
          dctn(M, type=2, norm="ortho", s=(2, 2)))
    check("idct2-size", f"x=idct2({fmt(M)},6,5);",
          idctn(M, type=2, norm="ortho", s=(6, 5)))
    for n in [1, 2, 4]:
        k = np.arange(n)
        dft = np.exp(-2j * np.pi * np.outer(k, k) / n) if n else np.empty((0, 0))
        check("dftmtx", f"x=dftmtx({n});", dft)
        check("dctmtx", f"x=dctmtx({n});",
              sp_dct(np.eye(n), type=2, norm="ortho", axis=0)
              if n else np.empty((0, 0)))
    # ---------- czt ----------
    for trial in range(3):
        n = int(rng.choice([3, 5, 8]))
        v = rng.normal(0, 2, n) + 1j * rng.normal(0, 2, n)
        check("czt-default", f"x=czt({fmt(v)});",
              np.fft.fft(v).reshape(1, -1))
        m = n + 4
        w = np.exp(-2j * np.pi * 0.7 / m) * 0.98
        a = np.exp(2j * np.pi * 0.1)
        z = a * w ** (-np.arange(m))
        ref = np.array([np.sum(v * zz ** (-np.arange(n))) for zz in z])
        check("czt-contour",
              f"x=czt({fmt(v)},{m},{fmt(w)},{fmt(a)});", ref.reshape(1, -1))
        check("czt-m", f"x=czt({fmt(v)},{m});",
              np.array([np.sum(v * np.exp(-2j * np.pi * k * np.arange(n) / m))
                        for k in range(m)]).reshape(1, -1))
    check("czt-matrix", f"x=czt({fmt(M)});", np.fft.fft(M, axis=0))
    check("czt-dim2", f"x=czt({fmt(M)},[],[],[],2);", np.fft.fft(M, axis=1))
    # ---------- goertzel ----------
    v = rng.normal(0, 2, 9)
    idx = [1, 3, 9]
    check("goertzel", f"x=goertzel({fmt(v)},{fmt(np.array(idx,float))});",
          np.fft.fft(v)[[i - 1 for i in idx]].reshape(1, -1))
    check("goertzel-matrix", f"x=goertzel({fmt(M)},[1 3]);",
          np.fft.fft(M, axis=0)[[0, 2], :])
    check("goertzel-dim2", f"x=goertzel({fmt(M)},[1 2],2);",
          np.fft.fft(M, axis=1)[:, [0, 1]])
    check("goertzel-col", f"x=goertzel({fmt(v.reshape(-1,1))},[2;5]);",
          np.fft.fft(v)[[1, 4]].reshape(-1, 1))
    # ---------- hilbert ----------
    for n in [4, 5, 8]:
        v = rng.normal(0, 2, n)
        check("hilbert", f"x=hilbert({fmt(v)});",
              sp_hilbert(v).reshape(1, -1))
        check("hilbert-n", f"x=hilbert({fmt(v)},{n+3});",
              sp_hilbert(v, n + 3).reshape(1, -1))
        check("hilbert-n", f"x=hilbert({fmt(v)},{max(2,n-2)});",
              sp_hilbert(v, max(2, n - 2)).reshape(1, -1))
        vc = v + 1j * rng.normal(0, 2, n)
        check("hilbert-complex", f"x=hilbert({fmt(vc)});",
              sp_hilbert(v).reshape(1, -1))
    check("hilbert-matrix", f"x=hilbert({fmt(M)});", sp_hilbert(M, axis=0))
    check("hilbert-matrix-n", f"x=hilbert({fmt(M)},7);",
          sp_hilbert(M, 7, axis=0))
    check("hilbert-scalar", "x=hilbert(5);", np.array([[5.]]))
    # ---------- rceps / nextpow2 ----------
    v = rng.normal(0, 2, 8)
    check("rceps", f"x=rceps({fmt(v)});",
          np.fft.ifft(np.log(np.abs(np.fft.fft(v)))).real.reshape(1, -1))
    check("rceps-matrix", f"x=rceps({fmt(M)});",
          np.fft.ifft(np.log(np.abs(np.fft.fft(M, axis=0))), axis=0).real)
    vals = np.array([0., 0.3, 0.5, 1, 2, 3, 1000, -8])
    ref = np.array([0 if t == 0 else np.ceil(np.log2(abs(t))) for t in vals])
    check("nextpow2", f"x=nextpow2({fmt(vals)});", ref.reshape(1, -1))
    # ---------- fftw ----------
    check_str("fftw", "x=fftw('planner');", "estimate")
    check_str("fftw",
              "fftw('planner','measure'); x=fftw('planner');"
              " fftw('planner','estimate');", "measure")
    check_str("fftw",
              "x=fftw('planner','patient'); fftw('planner','estimate');",
              "estimate")
    check_str("fftw", "fftw('dwisdom',[]); x=fftw('dwisdom');", "")
    check_str("fftw",
              "fftw('dwisdom','wisdom-abc'); x=fftw('dwisdom');"
              " fftw('dwisdom',[]);", "wisdom-abc")
    check_str("fftw",
              "fftw('swisdom','s-xyz'); x=fftw('swisdom');"
              " fftw('swisdom',[]);", "s-xyz")
    check_str("fftw",
              "fftw('dwisdom','old'); x=fftw('dwisdom',[]);", "old")
    # ---------- errors ----------
    for src in ["x=fft([1 2 3],-1);", "x=fft([1 2 3],2.5);",
                "x=fft([1 2 3],[2 3]);", "x=fft('ab');",
                "x=fft([1 2 3],3,0);", "x=fft([1 2 3],3,1.5);",
                "x=ifft([1 2 3],'bogus');", "x=ifft([1 2 3],-2);",
                "x=fft2([1 2;3 4],-1,2);", "x=fft2([1 2;3 4],2.5,2);",
                "x=fftn([1 2;3 4],[3]);", "x=fftn([1 2;3 4],[3 -1]);",
                "x=fftn([1 2;3 4],[3 2.5]);", "x=ifftn([1 2;3 4],'bogus');",
                "x=fftshift([1 2 3],0);", "x=fftshift([1 2 3],1.5);",
                "x=dct([1 2 3],0);", "x=dct([1 2 3],2.5);",
                "x=dct([1 2 3],'Type',5);", "x=dct([1 2 3],'Bogus',2);",
                "x=dct('ab');", "x=dct2([1 2;3 4],0,2);",
                "x=czt([1 2 3],0);", "x=czt([1 2 3],2.5);",
                "x=goertzel([1 2 3],0);", "x=goertzel([1 2 3],4);",
                "x=goertzel([1 2 3],1.5);",
                "x=hilbert([1 2 3],0);", "x=hilbert([1 2 3],2.5);",
                "x=dftmtx(-1);", "x=dftmtx(2.5);", "x=dctmtx(0);",
                "x=nextpow2('a');",
                "x=fftw('bogus');", "x=fftw('planner','bogus');",
                "x=fftw('dwisdom',5);", "x=fftw();"]:
        check_err("errors", src)

tot_m = sum(v[0] for v in stats.values()); tot = sum(v[1] for v in stats.values())
for sec in sorted(stats):
    m, t = stats[sec]
    print(f"{sec:24s} {m:5d}/{t}")
    if m and sec in examples:
        print("   ex:", examples[sec][:300])
print(f"TOTAL {tot_m}/{tot}")
