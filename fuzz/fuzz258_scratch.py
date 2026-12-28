#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 258 Lane 2 scratch: IMAGE family differential fuzz.

References: scipy.ndimage (correlate/convolve, median/rank,
grey/binary morphology, label, distance_transform_edt),
closed-form MathWorks contracts (fspecial kernels, Sobel/
Prewitt/central gradients, Otsu on the 256-bin histogram,
colour matrices, im2* scaling, psf2otf FFT, wiener2 local
statistics), brute-force enumeration (bwdist metrics, imfill,
imreconstruct, bwconvhull point-in-hull, regionprops moments,
bweuler objects-holes) and documented behaviour where scipy
semantics differ (imfilter anchor/padding, morphology border
values, imhist fixed [0,1] bins, imrotate crop centre,
regionprops Perimeter/MajorAxisLength/PixelIdxList order).
Taraz help-text conventions are respected where stated
(imresize bilinear default, edge thresholds as fractions of
max gradient, imdivide by zero = 0 is NOT respected: the
MathWorks contract is Inf for double, so it is counted).
"""
import itertools
import math
from collections import defaultdict

import numpy as np
from scipy import ndimage as ndi

import mr

SEEDS = [258258, 2718, 42]
stats = defaultdict(lambda: [0, 0])
examples = defaultdict(list)


class It:
    def __init__(self, nout=1):
        self._nout_stack = [nout]
        self._rng = np.random.default_rng(258)


def call(name, args, nout=1):
    return mr.BUILTINS[name](It(nout), list(args))


def sc(x):
    return np.array([[float(x)]])


def record(section, ok, detail=""):
    stats[section][0] += 1
    if not ok:
        stats[section][1] += 1
        if len(examples[section]) < 3:
            examples[section].append(detail)


def close(a, b, tol=1e-9):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(
        np.allclose(a, b, rtol=0, atol=tol, equal_nan=True))


def check(section, name, args, ref, nout=1, tol=1e-9):
    try:
        got = call(name, args, nout)
        if nout > 1:
            got = got[0]
        ok = close(got, ref, tol)
        record(section, ok,
               f"{name} got={np.asarray(got)} ref={np.asarray(ref)}")
    except Exception as e:  # noqa: BLE001
        record(section, False, f"{name} ERR {type(e).__name__}: {e}")


def probe(section, name, args, nout=1):
    """Documented form must not error."""
    try:
        call(name, args, nout)
        record(section, True)
    except Exception as e:  # noqa: BLE001
        record(section, False, f"{name} ERR {type(e).__name__}: {e}")


def images(rng, n, lo=0.0, hi=1.0):
    shapes = [(1, 1), (1, 5), (5, 1), (3, 3), (4, 6), (6, 4),
              (7, 7), (2, 3), (8, 5)]
    for i in range(n):
        s = shapes[i % len(shapes)]
        kind = i % 5
        if kind == 0:
            yield rng.uniform(lo, hi, s)
        elif kind == 1:
            yield np.full(s, rng.uniform(lo, hi))
        elif kind == 2:
            yield rng.integers(0, 256, s).astype(float)
        elif kind == 3:
            yield (rng.random(s) > 0.5).astype(float)
        else:
            a = rng.uniform(lo, hi, s)
            if a.size > 2:
                a.flat[0], a.flat[-1] = lo, hi
            yield a


# --------------------------------------------------------------- imfilter
def sec_imfilter(rng):
    modes = [(None, 'constant', 0.0), ('replicate', 'nearest', 0.0),
             ('symmetric', 'reflect', 0.0), ('circular', 'wrap', 0.0)]
    for A in images(rng, 45):
        for kshape in [(3, 3), (2, 2), (1, 3), (3, 1), (2, 3), (5, 5)]:
            h = rng.normal(size=kshape)
            for opt, smode, cv in modes:
                # scipy correlate anchor: origin shifts centre;
                # MATLAB anchor index floor((k+1)/2)-1, scipy
                # centre (k-1)//2 for odd, k//2-? -> use origin
                origin = tuple((k - 1) // 2 - (k // 2) + (0 if k % 2 else 0)
                               for k in kshape)
                # brute reference instead (anchor a=(k-1)//2 when
                # k odd, k//2-1... verified: even k anchor 0 for
                # k=2 i.e. (k//2)-1; odd k=3 anchor 1=(k-1)//2)
                ref = brute_corr(A, h, opt)
                args = [A, h] + ([opt] if opt else [])
                check('imfilter', 'imfilter', args, ref)
                refc = brute_corr(A, h[::-1, ::-1], opt)
                check('imfilter_conv', 'imfilter',
                      args + ['conv'], refc)
            # full
            ref = brute_corr_full(A, h)
            check('imfilter_full', 'imfilter', [A, h, 'full'], ref)
            # scalar padding
            check('imfilter_scalarpad', 'imfilter', [A, h, sc(0.7)],
                  brute_corr(A, h, 0.7))
    # NaN propagation
    A = np.array([[np.nan, 1.0], [2.0, 3.0]])
    check('imfilter_nan', 'imfilter', [A, np.ones((3, 3))],
          brute_corr(A, np.ones((3, 3)), None))


def pad_index(i, n, opt):
    if 0 <= i < n:
        return i
    if opt is None or isinstance(opt, float):
        return None
    if opt == 'replicate':
        return min(max(i, 0), n - 1)
    if opt == 'circular':
        return i % n
    if opt == 'symmetric':  # mirror about edge pixel centre
        if n == 1:
            return 0
        p = 2 * n - 2
        j = i % p
        return j if j < n else p - j
    raise ValueError(opt)


def brute_corr(A, h, opt):
    # MATLAB symmetric padding mirrors WITHOUT repeating edge:
    # ... c b | a b c d | c b ...  (scipy 'mirror')
    def idx(i, n):
        if opt == 'symmetric':
            if n == 1:
                return 0
            # reflect about centre of edge pixel: -1 -> 1
            while i < 0 or i >= n:
                if i < 0:
                    i = -i
                if i >= n:
                    i = 2 * (n - 1) - i
            return i
        return pad_index(i, n, opt)
    A = np.asarray(A, float)
    h = np.asarray(h, float)
    ar = (h.shape[0] - 1) // 2 if h.shape[0] % 2 else h.shape[0] // 2 - 1
    ac = (h.shape[1] - 1) // 2 if h.shape[1] % 2 else h.shape[1] // 2 - 1
    out = np.zeros_like(A)
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            s = 0.0
            for u in range(h.shape[0]):
                for v in range(h.shape[1]):
                    ii, jj = idx(i + u - ar, A.shape[0]), \
                        idx(j + v - ac, A.shape[1])
                    if ii is None or jj is None:
                        val = opt if isinstance(opt, float) else 0.0
                    else:
                        val = A[ii, jj]
                    s += val * h[u, v]
            out[i, j] = s
    return out


def brute_corr_full(A, h):
    A = np.asarray(A, float)
    h = np.asarray(h, float)
    out = np.zeros((A.shape[0] + h.shape[0] - 1,
                    A.shape[1] + h.shape[1] - 1))
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            s = 0.0
            for u in range(h.shape[0]):
                for v in range(h.shape[1]):
                    ai = i - (h.shape[0] - 1 - u)
                    aj = j - (h.shape[1] - 1 - v)
                    if 0 <= ai < A.shape[0] and 0 <= aj < A.shape[1]:
                        s += A[ai, aj] * h[u, v]
            out[i, j] = s
    return out


# --------------------------------------------------------------- fspecial
def sec_fspecial(rng):
    for sz in [3, 5, [2, 3], [4, 4]]:
        s = np.array([sz], float) if isinstance(sz, list) else sc(sz)
        shape = tuple(sz) if isinstance(sz, list) else (sz, sz)
        check('fspecial_average', 'fspecial', ['average', s],
              np.ones(shape) / np.prod(shape))
    for sz, sig in [(3, 0.5), (5, 1.0), (5, 2.0), (7, 1.5), (3, 2.0)]:
        y, x = np.mgrid[-(sz // 2):sz // 2 + 1, -(sz // 2):sz // 2 + 1]
        h = np.exp(-(x ** 2 + y ** 2) / (2 * sig ** 2))
        h[h < np.finfo(float).eps * h.max()] = 0
        h /= h.sum()
        check('fspecial_gaussian', 'fspecial',
              ['gaussian', sc(sz), sc(sig)], h)
    check('fspecial_sobel', 'fspecial', ['sobel'],
          np.array([[1., 2, 1], [0, 0, 0], [-1, -2, -1]]))
    check('fspecial_prewitt', 'fspecial', ['prewitt'],
          np.array([[1., 1, 1], [0, 0, 0], [-1, -1, -1]]))
    for alpha in [0.2, 0.5, 1.0, 0.0]:
        h = np.array([[alpha, 1 - alpha, alpha],
                      [1 - alpha, -4, 1 - alpha],
                      [alpha, 1 - alpha, alpha]]) / (alpha + 1)
        check('fspecial_laplacian', 'fspecial',
              ['laplacian', sc(alpha)], h)
    for sz, sig in [(5, 0.5), (5, 1.0), (7, 1.4)]:
        y, x = np.mgrid[-(sz // 2):sz // 2 + 1, -(sz // 2):sz // 2 + 1]
        arg = (x ** 2 + y ** 2) / (2 * sig ** 2)
        h = np.exp(-arg)
        h[h < np.finfo(float).eps * h.max()] = 0
        s = h.sum()
        if s:
            h = h * ((x ** 2 + y ** 2 - 2 * sig ** 2) /
                     (sig ** 4)) / s if False else h
        # MathWorks log: h = exp(-arg).*(arg-1) scaled, zero-sum
        h2 = -np.exp(-arg) * (1 - arg) / (np.pi * sig ** 4)
        h2[np.exp(-arg) < np.finfo(float).eps * 1] = 0
        h2 -= h2.sum() / h2.size
        check('fspecial_log', 'fspecial', ['log', sc(sz), sc(sig)],
              h2, tol=1e-6)
    for alpha in [0.2, 0.5, 0.9]:
        h = np.array([[-1., -1, -1], [-1, 8, -1], [-1, -1, -1]]) \
            * alpha / (alpha + 1) + np.array(
                [[0., 0, 0], [0, 1, 0], [0, 0, 0]]) \
            if False else None
        # unsharp: h = 1/(1-a) * [[-a... ]] known form:
        h = (1.0 / (alpha + 1)) * np.array(
            [[-alpha, alpha - 1, -alpha],
             [alpha - 1, alpha + 5, alpha - 1],
             [-alpha, alpha - 1, -alpha]])
        check('fspecial_unsharp', 'fspecial', ['unsharp', sc(alpha)], h)
    # disk: MathWorks weights proportional to pixel area inside
    # circle: boundary weights strictly fractional, sum 1, size
    for r in [1, 2, 3, 5]:
        try:
            h = np.asarray(call('fspecial', ['disk', sc(r)]), float)
            frac = np.any((h > 0) & (h < h.max() * 0.999))
            record('fspecial_disk',
                   h.shape == (2 * r + 1, 2 * r + 1)
                   and abs(h.sum() - 1) < 1e-12 and frac
                   and close(h, h.T) and close(h, h[::-1]),
                   f"r={r} h=\n{h}")
        except Exception as e:  # noqa: BLE001
            record('fspecial_disk', False, f"ERR {e}")
    probe('fspecial_motion', 'fspecial', ['motion'])
    probe('fspecial_motion', 'fspecial', ['motion', sc(9), sc(0)])


# --------------------------------------------------------------- gradient
def grad_ref(A, method):
    A = np.asarray(A, float)
    P = np.pad(A, 1, mode='edge')
    if method == 'sobel':
        kx = np.array([[-1., 0, 1], [-2, 0, 2], [-1, 0, 1]])
        ky = kx.T
    elif method == 'prewitt':
        kx = np.array([[-1., 0, 1], [-1, 0, 1], [-1, 0, 1]])
        ky = kx.T
    elif method in ('central', 'centraldiff'):
        kx = np.array([[0., 0, 0], [-1, 0, 1], [0, 0, 0]]) / 2
        ky = kx.T
    elif method == 'intermediate':
        Gx = np.zeros_like(A)
        Gy = np.zeros_like(A)
        Gx[:, :-1] = A[:, 1:] - A[:, :-1]
        Gy[:-1, :] = A[1:, :] - A[:-1, :]
        return Gx, Gy
    Gx = ndi.correlate(P, kx, mode='constant')[1:-1, 1:-1]
    Gy = ndi.correlate(P, ky, mode='constant')[1:-1, 1:-1]
    return Gx, Gy


def sec_gradient(rng):
    for A in images(rng, 30):
        for m in ['sobel', 'prewitt', 'central', 'intermediate']:
            Gx, Gy = grad_ref(A, m)
            try:
                gx, gy = call('imgradientxy', [A, m], 2)
                record('imgradientxy', close(gx, Gx) and close(gy, Gy),
                       f"{m} A={A} gx={gx} ref={Gx}")
            except Exception as e:  # noqa: BLE001
                record('imgradientxy', False, f"{m} ERR {e}")
            if m == 'central':
                continue
            mag = np.hypot(Gx, Gy)
            direction = np.degrees(np.arctan2(-Gy, Gx))
            try:
                g, d = call('imgradient', [A, m], 2)
                dd = (np.asarray(d, float) - direction + 180) % 360 - 180
                record('imgradient',
                       close(g, mag) and np.max(np.abs(dd)) < 1e-7,
                       f"{m} mag={g} ref={mag} dir={d} ref={direction}")
            except Exception as e:  # noqa: BLE001
                record('imgradient', False, f"{m} ERR {e}")
    for m in ['roberts', 'centraldiff']:
        probe('imgradientxy_methods', 'imgradientxy',
              [np.ones((3, 3)), m], 2)
    for m in ['roberts', 'centraldiff', 'intermediate']:
        probe('imgradient_methods', 'imgradient',
              [np.ones((3, 3)), m], 2)


# --------------------------------------------------------------- threshold
def otsu_ref(counts):
    counts = np.asarray(counts, float)
    p = counts / counts.sum()
    omega = np.cumsum(p)
    mu = np.cumsum(p * np.arange(len(p)))
    mu_t = mu[-1]
    with np.errstate(divide='ignore', invalid='ignore'):
        sigma_b2 = (mu_t * omega - mu) ** 2 / (omega * (1 - omega))
    sigma_b2[~np.isfinite(sigma_b2)] = 0
    idx = np.flatnonzero(sigma_b2 == sigma_b2.max())
    level = idx.mean() / (len(counts) - 1)
    var_total = np.sum(p * (np.arange(len(p)) - mu_t) ** 2)
    eff = sigma_b2.max() / var_total if var_total > 0 else 0.0
    return level, eff


def hist256(A):
    idx = np.clip(np.floor(np.asarray(A, float) * 256), 0, 255)
    return np.bincount(idx.astype(int).ravel(), minlength=256)


def sec_threshold(rng):
    for A in images(rng, 40, 0, 1):
        if A.max() > 1:
            A = A / 255.0
        if A.max() == A.min():
            continue
        level, eff = otsu_ref(hist256(A))
        try:
            lv, em = call('graythresh', [A], 2)
            record('graythresh',
                   close(lv, [[level]], 1e-9)
                   and close(em, [[eff]], 1e-9),
                   f"A range {A.min()} {A.max()} lv={lv} ref={level} "
                   f"em={em} ref={eff}")
        except Exception as e:  # noqa: BLE001
            record('graythresh', False, f"ERR {e}")
        counts = hist256(A)
        lv2, eff2 = otsu_ref(counts)
        try:
            lv, em = call('otsuthresh', [counts.reshape(-1, 1)], 2)
            record('otsuthresh',
                   close(lv, [[lv2]], 1e-9) and close(em, [[eff2]], 1e-9),
                   f"lv={lv} ref={lv2}")
        except Exception as e:  # noqa: BLE001
            record('otsuthresh', False, f"ERR {e}")
        check('imbinarize_global', 'imbinarize', [A],
              (A > level).astype(float))
        t = rng.uniform(0, 1)
        check('imbinarize_level', 'imbinarize', [A, sc(t)],
              (A > t).astype(float))
        # multithresh N=1 equals graythresh; N=2 brute DP
        try:
            th = np.asarray(call('multithresh', [A, sc(1)]), float)
            record('multithresh1', close(th.ravel(), [level], 1e-9),
                   f"th={th} ref={level}")
        except Exception as e:  # noqa: BLE001
            record('multithresh1', False, f"ERR {e}")
    for _ in range(15):
        A = rng.random((6, 6))
        counts = hist256(A)
        # brute 2 thresholds maximising between-class variance
        p = counts / counts.sum()
        best, arg = -1, None
        omega = np.cumsum(p)
        mu = np.cumsum(p * np.arange(256))
        for t1 in range(254):
            for t2 in range(t1 + 1, 255):
                w = [omega[t1], omega[t2] - omega[t1], 1 - omega[t2]]
                if min(w) <= 0:
                    continue
                m = [mu[t1], mu[t2] - mu[t1], mu[-1] - mu[t2]]
                val = sum(mm * mm / ww for mm, ww in zip(m, w))
                if val > best:
                    best, arg = val, (t1, t2)
        try:
            th = np.asarray(call('multithresh', [A, sc(2)]), float)
            ref = np.array(arg) / 255.0
            record('multithresh2',
                   th.size == 2 and np.all(np.abs(th.ravel() - ref)
                                           <= 1.5 / 255),
                   f"th={th.ravel()} ref={ref}")
        except Exception as e:  # noqa: BLE001
            record('multithresh2', False, f"ERR {e}")
    probe('imbinarize_adaptive', 'imbinarize',
          [rng.random((8, 8)), 'adaptive'])
    # adaptthresh documented formula: local mean, factor 1.1 at
    # sensitivity 0.5 bright, neighbourhood 2*floor(size/16)+1
    for A in [rng.random((16, 16)), rng.random((32, 20))]:
        sz = [2 * (s // 16) + 1 for s in A.shape]
        mu = ndi.uniform_filter(A, size=sz, mode='nearest')
        ref = np.clip(mu * 1.1, 0, 1)
        check('adaptthresh', 'adaptthresh', [A], ref, tol=1e-9)


# --------------------------------------------------------------- histogram etc
def sec_hist(rng):
    for A in images(rng, 25, 0, 1):
        if A.max() > 1:
            A = A / 255.0
        try:
            counts, centers = call('imhist', [A], 2)
            counts = np.asarray(counts, float).ravel()
            centers = np.asarray(centers, float).ravel()
            record('imhist_contract',
                   counts.size == 256 and counts.sum() == A.size
                   and centers[0] < 0.01 and centers[-1] > 0.99,
                   f"range {A.min():.3f}-{A.max():.3f} centers "
                   f"{centers[0]:.4f}..{centers[-1]:.4f} "
                   f"sum={counts.sum()} n={A.size}")
        except Exception as e:  # noqa: BLE001
            record('imhist_contract', False, f"ERR {e}")
        # histeq: monotone, output in [0,1], max near 1 for
        # non-constant input spanning subrange
        try:
            J = np.asarray(call('histeq', [A]), float)
            order = np.argsort(A.ravel())
            mono = np.all(np.diff(J.ravel()[order]) >= -1e-12)
            record('histeq_contract',
                   mono and J.min() >= 0 and J.max() <= 1
                   and (A.max() == A.min() or J.max() > 0.95),
                   f"range {A.min():.3f}-{A.max():.3f} J "
                   f"{J.min():.3f}-{J.max():.3f} mono={mono}")
        except Exception as e:  # noqa: BLE001
            record('histeq_contract', False, f"ERR {e}")
    # imadjust explicit
    for A in images(rng, 20, 0, 1):
        if A.max() > 1:
            A = A / 255.0
        for lo, hi, bo, to, gam in [(0.2, 0.8, 0, 1, 1), (0, 1, 1, 0, 1),
                                    (0.1, 0.9, 0.2, 0.7, 2.0),
                                    (0, 1, 0, 1, 0.5)]:
            u = np.clip((A - lo) / (hi - lo), 0, 1)
            ref = bo + (to - bo) * u ** gam
            check('imadjust_explicit', 'imadjust',
                  [A, np.array([[lo, hi]]), np.array([[bo, to]]),
                   sc(gam)], ref)
    # imadjust default: stretchlim saturation, map to [0,1]
    for A in [np.linspace(0.1, 0.9, 9).reshape(3, 3),
              rng.uniform(0.2, 0.8, (10, 10)),
              np.linspace(0, 1, 101).reshape(1, -1)]:
        lohi = np.asarray(call('stretchlim', [A]), float).ravel()
        lo, hi = lohi[0], lohi[1]
        ref = np.clip((A - lo) / (hi - lo), 0, 1) if hi > lo else A
        check('imadjust_default', 'imadjust', [A], ref)
    # stretchlim: tol fraction saturated each tail
    for n in [10, 100, 101, 1000]:
        A = np.arange(n, dtype=float).reshape(1, -1) / max(n - 1, 1)
        for tol in [0.0, 0.01, 0.1, 0.25]:
            try:
                lh = np.asarray(call('stretchlim', [A, sc(tol)]),
                                float).ravel()
                # at most tol*n values strictly below low (plus
                # ties), low is a data value or quantile
                below = np.mean(A < lh[0] - 1e-12)
                above = np.mean(A > lh[1] + 1e-12)
                record('stretchlim',
                       below <= tol + 1.5 / n and above <= tol + 1.5 / n
                       and lh[0] <= lh[1],
                       f"n={n} tol={tol} lh={lh} below={below} "
                       f"above={above}")
            except Exception as e:  # noqa: BLE001
                record('stretchlim', False, f"ERR {e}")
    # arithmetic
    for A in images(rng, 20, 0, 1):
        B = rng.random(A.shape)
        check('imadd', 'imadd', [A, B], A + B)
        check('imsubtract', 'imsubtract', [A, B], A - B)
        check('immultiply', 'immultiply', [A, B], A * B)
        check('imabsdiff', 'imabsdiff', [A, B], np.abs(A - B))
        check('imcomplement', 'imcomplement', [A], 1 - A)
        check('imlincomb', 'imlincomb',
              [sc(2), A, sc(-1), B, sc(0.5)], 2 * A - B + 0.5)
        Bd = B + 0.1
        check('imdivide', 'imdivide', [A, Bd], A / Bd)
    check('imdivide_zero', 'imdivide',
          [np.array([[1.0, -1.0, 0.0]]), np.zeros((1, 3))],
          np.array([[np.inf, -np.inf, np.nan]]))
    # entropy / psnr / immse / imquantize
    for A in images(rng, 15, 0, 1):
        if A.max() > 1:
            A = A / 255.0
        counts = hist256(A)
        p = counts[counts > 0] / A.size
        check('entropy', 'entropy', [A], [[-np.sum(p * np.log2(p))]])
        B = rng.random(A.shape)
        mse = np.mean((A - B) ** 2)
        check('immse', 'immse', [A, B], [[mse]])
        check('psnr', 'psnr', [A, B],
              [[10 * np.log10(1.0 / mse) if mse else np.inf]])
        levels = np.array([[0.25, 0.5, 0.75]])
        idx = np.digitize(A, levels.ravel(), right=True) + 1
        try:
            q, ix = call('imquantize', [A, levels], 2)
            record('imquantize', close(q, idx) and close(ix, idx),
                   f"q={q} ref={idx}")
        except Exception as e:  # noqa: BLE001
            record('imquantize', False, f"ERR {e}")


# --------------------------------------------------------------- filters
def sec_filters(rng):
    for A in images(rng, 30):
        for sz in [(3, 3), (3, 5), (1, 3), (5, 5)]:
            check('medfilt2_zeros', 'medfilt2',
                  [A, np.array([sz], float)],
                  ndi.median_filter(A, size=sz, mode='constant'))
            check('medfilt2_symmetric', 'medfilt2',
                  [A, np.array([sz], float), 'symmetric'],
                  ndi.median_filter(A, size=sz, mode='mirror'))
            check('medfilt2_replicate', 'medfilt2',
                  [A, np.array([sz], float), 'replicate'],
                  ndi.median_filter(A, size=sz, mode='nearest'))
            for order in [1, int(np.prod(sz))]:
                check('ordfilt2', 'ordfilt2',
                      [A, sc(order), np.ones(sz)],
                      ndi.rank_filter(A, order - 1, size=sz,
                                      mode='constant'))
        # imboxfilt default replicate
        for sz in [3, 5]:
            check('imboxfilt', 'imboxfilt', [A, sc(sz)],
                  ndi.uniform_filter(A, size=sz, mode='nearest'))
        # imgaussfilt sigma, replicate, size 2*ceil(2s)+1
        for sig in [0.5, 1.0, 2.0]:
            ksz = 2 * math.ceil(2 * sig) + 1
            x = np.arange(ksz) - ksz // 2
            k = np.exp(-x ** 2 / (2 * sig ** 2))
            k /= k.sum()
            ref = ndi.convolve1d(
                ndi.convolve1d(A, k, axis=0, mode='nearest'),
                k, axis=1, mode='nearest')
            check('imgaussfilt', 'imgaussfilt', [A, sc(sig)], ref,
                  tol=1e-9)
        # range/stdfilt 3x3 symmetric (mirror)
        P = np.pad(A, 1, mode='reflect')
        wins = np.stack([P[i:i + A.shape[0], j:j + A.shape[1]]
                         for i in range(3) for j in range(3)])
        check('rangefilt', 'rangefilt', [A],
              wins.max(0) - wins.min(0))
        check('stdfilt', 'stdfilt', [A],
              wins.std(0, ddof=1) if A.size else A)
        # entropyfilt ones(3) symmetric
        if A.max() <= 1:
            ent = np.zeros_like(A)
            for i in range(A.shape[0]):
                for j in range(A.shape[1]):
                    w = P[i:i + 3, j:j + 3]
                    c = hist256(w)
                    p = c[c > 0] / 9
                    ent[i, j] = -np.sum(p * np.log2(p))
            check('entropyfilt', 'entropyfilt', [A, np.ones((3, 3))],
                  ent)
    probe('imgaussfilt_default_sigma', 'imgaussfilt',
          [rng.random((5, 5))])
    # wiener2 formula, mirror padding
    for A in [rng.random((6, 7)) * 10, rng.random((5, 5))]:
        for sz in [None, (3, 3), (5, 5), (3, 5)]:
            use = sz or (3, 3)
            mu = ndi.uniform_filter(A, size=use, mode='mirror')
            var = ndi.uniform_filter(A * A, size=use,
                                     mode='mirror') - mu ** 2
            noise = var.mean()
            ref = mu + np.maximum(0, var - noise) / \
                (var + np.finfo(float).eps) * (A - mu)
            args = [A] if sz is None else [A, np.array([sz], float)]
            try:
                J, nz = call('wiener2', args, 2)
                record('wiener2',
                       close(J, ref, 1e-8) and close(nz, [[noise]], 1e-8),
                       f"sz={sz} nz={nz} ref={noise} J00="
                       f"{np.asarray(J).flat[0]} ref={ref.flat[0]}")
            except Exception as e:  # noqa: BLE001
                record('wiener2', False, f"sz={sz} ERR {e}")
            # explicit noise
            if sz:
                ref2 = mu + np.maximum(0, var - 0.01) / \
                    (var + np.finfo(float).eps) * (A - mu)
                check('wiener2_noise', 'wiener2',
                      [A, np.array([sz], float), sc(0.01)], ref2,
                      tol=1e-8)


# --------------------------------------------------------------- morphology
def sec_morph(rng):
    ses = [np.ones((3, 3)), np.array([[0., 1, 0], [1, 1, 1], [0, 1, 0]]),
           np.ones((2, 2)), np.ones((1, 3)), np.ones((3, 1)),
           np.ones((5, 5))]
    for A in images(rng, 30):
        BW = A > np.median(A)
        for se in ses:
            fp = se > 0
            # MATLAB binary erosion pads 1, dilation pads 0;
            # even SE origin: floor((size+1)/2) 1-indexed
            origin = tuple((s - 1) // 2 - s // 2 + (1 if s % 2 == 0
                                                     else 0)
                           for s in se.shape)
            # scipy origin: 0 = centre (s//2); MATLAB origin
            # index (s+1)//2-1 -> shift = that - s//2
            origin = tuple(((s + 1) // 2 - 1) - s // 2
                           for s in se.shape)
            check('imerode_binary', 'imerode', [BW.astype(float), se],
                  ndi.binary_erosion(BW, structure=fp, border_value=1,
                                     origin=origin).astype(float))
            check('imdilate_binary', 'imdilate', [BW.astype(float), se],
                  ndi.binary_dilation(BW, structure=fp, border_value=0,
                                      origin=origin).astype(float))
            check('imerode_gray', 'imerode', [A, se],
                  ndi.grey_erosion(A, footprint=fp, mode='constant',
                                   cval=np.inf, origin=origin))
            check('imdilate_gray', 'imdilate', [A, se],
                  ndi.grey_dilation(A, footprint=fp, mode='constant',
                                    cval=-np.inf, origin=origin))
        se = np.ones((3, 3))
        er = ndi.grey_erosion(A, footprint=se > 0, mode='constant',
                              cval=np.inf)
        op = ndi.grey_dilation(er, footprint=se > 0, mode='constant',
                               cval=-np.inf)
        di = ndi.grey_dilation(A, footprint=se > 0, mode='constant',
                               cval=-np.inf)
        cl = ndi.grey_erosion(di, footprint=se > 0, mode='constant',
                              cval=np.inf)
        check('imopen', 'imopen', [A, se], op)
        check('imclose', 'imclose', [A, se], cl)
        check('imtophat', 'imtophat', [A, se], A - op)
        check('imbothat', 'imbothat', [A, se], cl - A)
    # imfill holes / imclearborder / areaopen / bwselect brute
    for _ in range(30):
        BW = rng.random((7, 8)) > 0.55
        lab, n = ndi.label(~BW, structure=np.array([[0,1,0],[1,1,1],[0,1,0]]))
        border = set(np.unique(np.concatenate(
            [lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        filled = BW.copy()
        for k in range(1, n + 1):
            if k not in border:
                filled[lab == k] = True
        check('imfill', 'imfill', [BW.astype(float)],
              filled.astype(float))
        labf, nf = ndi.label(BW, structure=np.ones((3, 3)))
        borderf = set(np.unique(np.concatenate(
            [labf[0], labf[-1], labf[:, 0], labf[:, -1]]))) - {0}
        cleared = BW & ~np.isin(labf, list(borderf)) if borderf else BW
        check('imclearborder', 'imclearborder', [BW.astype(float)],
              cleared.astype(float))
        for p in [2, 4]:
            keep = np.zeros_like(BW)
            for k in range(1, nf + 1):
                if np.sum(labf == k) >= p:
                    keep[labf == k] = True
            check('bwareaopen', 'bwareaopen',
                  [BW.astype(float), sc(p)], keep.astype(float))
    # imreconstruct / hmax / hmin / regional
    for A in images(rng, 15, 0, 1):
        if A.max() > 1:
            A = A / 255.0
        marker = np.minimum(A, rng.random(A.shape))
        ref = marker.copy()
        for _ in range(200):
            dil = ndi.grey_dilation(ref, footprint=np.ones((3, 3)),
                                    mode='constant', cval=-np.inf)
            new = np.minimum(dil, A)
            if np.array_equal(new, ref):
                break
            ref = new
        check('imreconstruct', 'imreconstruct', [marker, A], ref)
        h = 0.2
        ref_h = None
        m = A - h
        ref_h = m.copy()
        for _ in range(200):
            dil = ndi.grey_dilation(ref_h, footprint=np.ones((3, 3)),
                                    mode='constant', cval=-np.inf)
            new = np.minimum(dil, A)
            if np.array_equal(new, ref_h):
                break
            ref_h = new
        check('imhmax', 'imhmax', [A, sc(h)], ref_h)
        # regional max: plateau not adjacent to higher
        dil = ndi.grey_dilation(A, footprint=np.ones((3, 3)),
                                mode='constant', cval=-np.inf)
        # plateau-aware brute via label of equal values
        ref_rm = np.zeros(A.shape, bool)
        seen = np.zeros(A.shape, bool)
        for i in range(A.shape[0]):
            for j in range(A.shape[1]):
                if seen[i, j]:
                    continue
                stack, comp = [(i, j)], []
                seen[i, j] = True
                while stack:
                    a, b = stack.pop()
                    comp.append((a, b))
                    for da in (-1, 0, 1):
                        for db in (-1, 0, 1):
                            na, nb = a + da, b + db
                            if 0 <= na < A.shape[0] and \
                                    0 <= nb < A.shape[1] and \
                                    not seen[na, nb] and \
                                    A[na, nb] == A[i, j]:
                                seen[na, nb] = True
                                stack.append((na, nb))
                higher = any(
                    0 <= a + da < A.shape[0] and
                    0 <= b + db < A.shape[1] and
                    A[a + da, b + db] > A[i, j]
                    for a, b in comp for da in (-1, 0, 1)
                    for db in (-1, 0, 1))
                if not higher:
                    for a, b in comp:
                        ref_rm[a, b] = True
        check('imregionalmax', 'imregionalmax', [A],
              ref_rm.astype(float))


# --------------------------------------------------------------- bw / region
def sec_bw(rng):
    for _ in range(40):
        BW = rng.random((6, 7)) > rng.uniform(0.3, 0.8)
        for conn, structure in [(8, np.ones((3, 3))),
                                (4, np.array([[0, 1, 0], [1, 1, 1],
                                              [0, 1, 0]]))]:
            lab, n = ndi.label(BW, structure=structure)
            # MATLAB labels in column-major scan order
            order = []
            for j in range(BW.shape[1]):
                for i in range(BW.shape[0]):
                    if lab[i, j] and lab[i, j] not in order:
                        order.append(lab[i, j])
            remap = {old: k + 1 for k, old in enumerate(order)}
            ref = np.vectorize(lambda x: remap.get(x, 0))(lab)
            try:
                L, num = call('bwlabel', [BW.astype(float), sc(conn)], 2)
                record('bwlabel', close(L, ref) and close(num, [[n]]),
                       f"conn={conn} L={L} ref={ref} num={num} n={n}")
            except Exception as e:  # noqa: BLE001
                record('bwlabel', False, f"ERR {e}")
            # bwperim: foreground with a conn-neighbour background
            # (outside counts as background)
            P = np.pad(BW, 1)
            if conn == 8:
                neigh = [P[i:i + BW.shape[0], j:j + BW.shape[1]]
                         for i in range(3) for j in range(3)
                         if (i, j) != (1, 1)]
            else:
                neigh = [P[0:-2, 1:-1], P[2:, 1:-1],
                         P[1:-1, 0:-2], P[1:-1, 2:]]
            ref_p = BW & ~np.all(np.stack(neigh), axis=0)
            check('bwperim', 'bwperim', [BW.astype(float), sc(conn)],
                  ref_p.astype(float))
        # bwdist metrics brute
        pts = np.argwhere(BW)
        for method in ['euclidean', 'cityblock', 'chessboard',
                       'quasi-euclidean']:
            ref = np.full(BW.shape, np.inf)
            for i in range(BW.shape[0]):
                for j in range(BW.shape[1]):
                    if len(pts):
                        d = np.abs(pts - [i, j]).astype(float)
                        if method == 'euclidean':
                            vals = np.hypot(d[:, 0], d[:, 1])
                        elif method == 'cityblock':
                            vals = d.sum(1)
                        elif method == 'chessboard':
                            vals = d.max(1)
                        else:
                            vals = d.max(1) + (np.sqrt(2) - 1) * d.min(1)
                        ref[i, j] = vals.min()
            check('bwdist', 'bwdist', [BW.astype(float), method], ref)
        # bweuler: objects (8) - holes (4 background)
        _, nobj = ndi.label(BW, structure=np.ones((3, 3)))
        labb, nb = ndi.label(~BW, structure=np.array(
            [[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        border = set(np.unique(np.concatenate(
            [labb[0], labb[-1], labb[:, 0], labb[:, -1]]))) - {0}
        holes = nb - len(border)
        check('bweuler', 'bweuler', [BW.astype(float)],
              [[nobj - holes]])
        # bwboundaries: set of boundary pixels = bwperim set,
        # no repeated points, steps adjacent
        try:
            B, L, N, Aadj = call('bwboundaries', [BW.astype(float)], 4)
            perim = set(map(tuple, np.argwhere(
                BW & ~ndi.binary_erosion(BW, structure=np.ones((3, 3)),
                                         border_value=0)) + 1))
            got_pts = []
            ok = True
            for cell in B.data:
                pts_b = [tuple(x) for x in
                         np.asarray(cell[0], float).reshape(-1, 2)]
                if len(pts_b) != len(set(pts_b)):
                    ok = False
                got_pts += pts_b
            record('bwboundaries',
                   ok and set(got_pts) >= perim
                   and len(got_pts) <= max(len(perim) * 2, 1),
                   f"BW=\n{BW.astype(int)} boundaries="
                   f"{[np.asarray(c[0]).shape for c in B.data]} "
                   f"perim={len(perim)} got={len(got_pts)}")
        except Exception as e:  # noqa: BLE001
            record('bwboundaries', False, f"ERR {e}")
        # bwconvhull union brute point-in-hull (pixel centres)
        if BW.sum() >= 3:
            from scipy.spatial import ConvexHull, QhullError
            pts = np.argwhere(BW)[:, ::-1].astype(float)
            try:
                hull = ConvexHull(pts)
                eq = hull.equations
                ref = np.zeros(BW.shape, bool)
                for i in range(BW.shape[0]):
                    for j in range(BW.shape[1]):
                        ref[i, j] = np.all(eq[:, :2] @ [j, i]
                                           + eq[:, 2] <= 1e-9)
                check('bwconvhull_union', 'bwconvhull',
                      [BW.astype(float), 'union'], ref.astype(float))
            except QhullError:
                pass
    # bwdist all zero
    try:
        D, IDX = call('bwdist', [np.zeros((3, 3))], 2)
        record('bwdist_empty',
               np.all(np.isinf(np.asarray(D, float)))
               and np.all(np.asarray(IDX, float) == 0),
               f"D={D} IDX={IDX}")
    except Exception as e:  # noqa: BLE001
        record('bwdist_empty', False, f"ERR {e}")
    # regionprops
    for _ in range(25):
        BW = rng.random((7, 8)) > 0.6
        lab, n = ndi.label(BW, structure=np.ones((3, 3)))
        order = []
        for j in range(BW.shape[1]):
            for i in range(BW.shape[0]):
                if lab[i, j] and lab[i, j] not in order:
                    order.append(lab[i, j])
        remap = {old: k + 1 for k, old in enumerate(order)}
        L = np.vectorize(lambda x: remap.get(x, 0))(lab).astype(float)
        try:
            stats_r = call('regionprops', [L])
            ok, detail = True, ""
            if n == 0:
                record('regionprops', True)
                continue
            for k in range(1, n + 1):
                ys, xs = np.where(L == k)
                area = len(xs)
                cent = [xs.mean() + 1, ys.mean() + 1]
                bbox = [xs.min() + 0.5, ys.min() + 0.5,
                        xs.max() - xs.min() + 1,
                        ys.max() - ys.min() + 1]
                extent = area / (bbox[2] * bbox[3])
                equiv = math.sqrt(4 * area / math.pi)
                idx = sorted((xs * L.shape[0] + ys + 1).tolist())
                # second central moments (point pixels)
                x = xs - xs.mean()
                y = ys - ys.mean()
                mu20, mu02, mu11 = (x * x).mean(), (y * y).mean(), \
                    (x * y).mean()
                common = math.sqrt(max((mu20 - mu02) ** 2
                                       + 4 * mu11 ** 2, 0))
                major = 4 * math.sqrt((mu20 + mu02 + common) / 2)
                minor = 4 * math.sqrt(max((mu20 + mu02 - common) / 2, 0))
                ecc = math.sqrt(max(1 - (minor / major) ** 2, 0)) \
                    if major > 0 else 0.0
                d = stats_r.data[0][k - 1]
                fields = {
                    'Area': area, 'Centroid': cent,
                    'BoundingBox': bbox, 'Extent': extent,
                    'EquivDiameter': equiv,
                    'MajorAxisLength': major,
                    'MinorAxisLength': minor, 'Eccentricity': ecc,
                }
                for f, ref in fields.items():
                    got = np.asarray(d[f], float).ravel()
                    if not close(got, np.asarray(ref, float).ravel(),
                                 1e-8):
                        ok = False
                        detail = f"k={k} {f} got={got} ref={ref}"
                got_idx = np.asarray(d['PixelIdxList'], float).ravel()
                if not close(got_idx, idx):
                    ok = False
                    detail = f"k={k} PixelIdxList got={got_idx} ref={idx}"
                # Perimeter: boundary-centre path length; for a
                # filled rectangle w x h it is 2(w-1)+2(h-1),
                # single pixel 0.  Only assert rectangles here.
            record('regionprops', ok, detail)
        except Exception as e:  # noqa: BLE001
            record('regionprops', False, f"ERR {e}")
    for (h, w) in [(1, 1), (1, 4), (2, 2), (3, 5), (4, 1)]:
        L = np.ones((h, w))
        try:
            d = call('regionprops', [L]).data[0][0]
            per = float(np.asarray(d['Perimeter'], float).ravel()[0])
            ref = 2 * (w - 1) + 2 * (h - 1)
            record('regionprops_perimeter', abs(per - ref) < 1e-9,
                   f"{h}x{w} per={per} ref={ref}")
        except Exception as e:  # noqa: BLE001
            record('regionprops_perimeter', False, f"ERR {e}")
    for prop in ['PixelList', 'ConvexArea', 'FilledArea',
                 'EulerNumber', 'Extrema', 'ConvexHull',
                 'ConvexImage', 'FilledImage', 'Image',
                 'SubarrayIdx', 'WeightedCentroid',
                 'MeanIntensity', 'MaxIntensity', 'MinIntensity',
                 'PixelValues', 'Orientation']:
        probe('regionprops_props', 'regionprops',
              [np.array([[1., 1], [0, 1]]), prop])


# --------------------------------------------------------------- geometry
def resize_ref(A, out_shape, method):
    A = np.asarray(A, float)
    ref = np.zeros(out_shape)
    for i in range(out_shape[0]):
        for j in range(out_shape[1]):
            y = (i + 0.5) * A.shape[0] / out_shape[0] - 0.5
            x = (j + 0.5) * A.shape[1] / out_shape[1] - 0.5
            if method == 'nearest':
                ref[i, j] = A[min(max(round(y), 0), A.shape[0] - 1),
                              min(max(round(x), 0), A.shape[1] - 1)]
            else:
                y0, x0 = math.floor(y), math.floor(x)
                fy, fx = y - y0, x - x0
                s = 0.0
                for dy in (0, 1):
                    for dx in (0, 1):
                        yy = min(max(y0 + dy, 0), A.shape[0] - 1)
                        xx = min(max(x0 + dx, 0), A.shape[1] - 1)
                        s += A[yy, xx] * (fy if dy else 1 - fy) * \
                            (fx if dx else 1 - fx)
                ref[i, j] = s
    return ref


def sec_geometry(rng):
    for A in images(rng, 25):
        for out in [(4, 6), (6, 4), (3, 3), (1, 1), (10, 7)]:
            for m in ['nearest', 'bilinear']:
                check('imresize', 'imresize',
                      [A, np.array([out], float), m],
                      resize_ref(A, out, m), tol=1e-9)
        for scale in [0.5, 2.0, 1.5]:
            out = tuple(math.ceil(s * scale) for s in A.shape)
            check('imresize_scale', 'imresize',
                  [A, sc(scale), 'nearest'],
                  resize_ref(A, out, 'nearest'))
        # rotate multiples of 90 loose
        for ang, ref in [(90, np.rot90(A)), (180, np.rot90(A, 2)),
                         (270, np.rot90(A, 3)), (-90, np.rot90(A, 3)),
                         (0, A), (360, A)]:
            check('imrotate_loose90', 'imrotate',
                  [A, sc(ang), 'nearest'], ref, tol=1e-9)
            # crop: centre crop/pad of loose result
            loose = ref
            crop = np.zeros_like(A)
            r0 = (loose.shape[0] - A.shape[0]) // 2
            c0 = (loose.shape[1] - A.shape[1]) // 2
            for i in range(A.shape[0]):
                for j in range(A.shape[1]):
                    li, lj = i + r0, j + c0
                    if 0 <= li < loose.shape[0] and \
                            0 <= lj < loose.shape[1]:
                        crop[i, j] = loose[li, lj]
            check('imrotate_crop90', 'imrotate',
                  [A, sc(ang), 'nearest', 'crop'], crop, tol=1e-9)
        # translate integer
        for dx, dy in [(1, 0), (0, 1), (-1, 2), (2, -1)]:
            ref = np.zeros_like(A)
            for i in range(A.shape[0]):
                for j in range(A.shape[1]):
                    si, sj = i - dy, j - dx
                    if 0 <= si < A.shape[0] and 0 <= sj < A.shape[1]:
                        ref[i, j] = A[si, sj]
            check('imtranslate', 'imtranslate',
                  [A, np.array([[dx, dy]], float)], ref)
        # imcrop integer rect [xmin ymin w h] 1-based centres
        if A.shape[0] >= 3 and A.shape[1] >= 3:
            check('imcrop', 'imcrop',
                  [A, np.array([[2., 1, 1, 2]])], A[0:3, 1:3])
            check('imcrop_clip', 'imcrop',
                  [A, np.array([[1., 1, 100, 100]])], A)
    probe('imresize_bicubic', 'imresize',
          [rng.random((4, 4)), sc(2), 'bicubic'])
    probe('imresize_antialiasing', 'imresize',
          [rng.random((4, 4)), sc(0.5), 'Antialiasing', False])


# --------------------------------------------------------------- colour
def sec_colour(rng):
    for _ in range(30):
        RGB = rng.random((4, 5, 3))
        check('rgb2gray', 'rgb2gray', [RGB],
              RGB @ np.array([0.2989, 0.5870, 0.1140]))
        # hsv roundtrip + formula via colorsys per pixel
        import colorsys
        hsv = np.zeros_like(RGB)
        for i in range(4):
            for j in range(5):
                hsv[i, j] = colorsys.rgb_to_hsv(*RGB[i, j])
        check('rgb2hsv', 'rgb2hsv', [RGB], hsv, tol=1e-9)
        check('hsv2rgb', 'hsv2rgb', [hsv], RGB, tol=1e-9)
        # ycbcr studio swing, normalised
        M = np.array([[65.481, 128.553, 24.966],
                      [-37.797, -74.203, 112.0],
                      [112.0, -93.786, -18.214]]) / 255.0
        off = np.array([16, 128, 128]) / 255.0
        ycbcr = RGB @ M.T + off
        check('rgb2ycbcr', 'rgb2ycbcr', [RGB], ycbcr, tol=1e-6)
        check('ycbcr2rgb', 'ycbcr2rgb', [ycbcr], RGB, tol=1e-5)
        # ntsc (YIQ)
        M2 = np.array([[0.299, 0.587, 0.114],
                       [0.596, -0.274, -0.322],
                       [0.211, -0.523, 0.312]])
        check('rgb2ntsc', 'rgb2ntsc', [RGB], RGB @ M2.T, tol=1e-9)
        check('ntsc2rgb', 'ntsc2rgb', [RGB @ M2.T], RGB, tol=1e-6)
        # xyz sRGB D65
        lin = np.where(RGB <= 0.04045, RGB / 12.92,
                       ((RGB + 0.055) / 1.055) ** 2.4)
        M3 = np.array([[0.4124564, 0.3575761, 0.1804375],
                       [0.2126729, 0.7151522, 0.0721750],
                       [0.0193339, 0.1191920, 0.9503041]])
        xyz = lin @ M3.T
        check('rgb2xyz', 'rgb2xyz', [RGB], xyz, tol=1e-6)
        check('xyz2rgb', 'xyz2rgb', [xyz], RGB, tol=1e-6)
        # lab roundtrip
        try:
            lab = call('rgb2lab', [RGB])
            back = call('lab2rgb', [lab])
            record('lab_roundtrip', close(back, RGB, 1e-6),
                   f"max err {np.max(np.abs(np.asarray(back)-RGB))}")
        except Exception as e:  # noqa: BLE001
            record('lab_roundtrip', False, f"ERR {e}")
    # im2* scaling
    vals = np.array([[-0.1, 0, 0.25, 0.5, 0.75, 1, 1.1]])
    check('im2uint8', 'im2uint8', [vals],
          np.clip(np.round(vals * 255), 0, 255))
    check('im2uint16', 'im2uint16', [vals],
          np.clip(np.round(vals * 65535), 0, 65535))
    check('im2int16', 'im2int16', [vals],
          np.clip(np.round(vals * 32767), 0, 32767))
    check('im2bw', 'im2bw', [vals], (vals > 0.5).astype(float))
    check('im2logical', 'im2logical', [vals],
          (vals != 0).astype(float))
    # gray2ind / ind2gray / label2rgb
    for _ in range(15):
        A = rng.random((4, 4))
        for n in [4, 16, 64]:
            try:
                X, cmap = call('gray2ind', [A, sc(n)], 2)
                idx = np.minimum(np.floor(A * n), n - 1)
                refmap = np.tile(np.linspace(0, 1, n).reshape(-1, 1),
                                 (1, 3))
                record('gray2ind',
                       close(X, idx) and close(cmap, refmap),
                       f"n={n} X={X} ref={idx}")
            except Exception as e:  # noqa: BLE001
                record('gray2ind', False, f"ERR {e}")
        L = rng.integers(0, 4, (4, 4)).astype(float)
        cmap = rng.random((3, 3))
        ref = np.zeros((4, 4, 3))
        for k in range(1, 4):
            ref[L == k] = cmap[k - 1]
        check('label2rgb', 'label2rgb', [L, cmap], ref)


# --------------------------------------------------------------- edge/noise/misc
def sec_edge_noise(rng):
    for _ in range(20):
        A = np.zeros((10, 12))
        A[:, 6:] = 1
        A = A + rng.normal(0, 0.01, A.shape)
        for m in ['sobel', 'prewitt', 'roberts', 'log', 'canny',
                  'zerocross']:
            try:
                BW, th = call('edge', [A, m], 2)
                BW = np.asarray(BW, bool)
                cols = np.where(BW.any(axis=0))[0]
                record('edge_step',
                       len(cols) and np.all(np.abs(cols - 5.5) <= 1.5)
                       and BW.sum() >= 5,
                       f"{m} cols={cols} sum={BW.sum()}")
            except Exception as e:  # noqa: BLE001
                record('edge_step', False, f"{m} ERR {e}")
        BW, th = call('edge', [np.ones((6, 6))], 2)
        record('edge_constant', not np.asarray(BW, bool).any(),
               f"BW sum={np.asarray(BW).sum()}")
    probe('edge_approxcanny', 'edge', [rng.random((8, 8)),
                                       'approxcanny'], 2)
    # imnoise distributions (direct rng)
    def noise(name, A, args):
        it = It()
        it._rng = np.random.default_rng(7)
        return np.asarray(mr.BUILTINS['imnoise'](it, [A] + args), float)
    A = np.full((200, 200), 0.5)
    J = noise('gaussian', A, ['gaussian', sc(0), sc(0.01)])
    record('imnoise_gaussian',
           abs(J.mean() - 0.5) < 0.005 and abs(J.var() - 0.01) < 0.002
           and J.min() >= 0 and J.max() <= 1,
           f"mean={J.mean():.4f} var={J.var():.4f}")
    J = noise('sp', A, ['salt & pepper', sc(0.2)])
    frac = np.mean(J != 0.5)
    record('imnoise_sp',
           abs(frac - 0.2) < 0.02
           and set(np.unique(J)) <= {0.0, 0.5, 1.0}
           and abs(np.mean(J == 0) - np.mean(J == 1)) < 0.02,
           f"frac={frac:.3f} uniq={np.unique(J)}")
    J = noise('speckle', A, ['speckle', sc(0.04)])
    record('imnoise_speckle',
           abs(J.mean() - 0.5) < 0.01
           and abs(J.var() - 0.25 * 0.04) < 0.003,
           f"mean={J.mean():.4f} var={J.var():.4f}")
    probe('imnoise_localvar', 'imnoise', [A, 'localvar',
                                          np.full_like(A, 0.01)])
    # psf2otf
    for psf in [np.ones((3, 3)) / 9, rng.random((3, 5))]:
        psf = psf / psf.sum()
        out = (9, 11)
        padded = np.zeros(out)
        padded[:psf.shape[0], :psf.shape[1]] = psf
        ref = np.fft.fft2(np.roll(padded,
                                  (-(psf.shape[0] // 2),
                                   -(psf.shape[1] // 2)),
                                  axis=(0, 1)))
        try:
            got = np.asarray(call('psf2otf',
                                  [psf, np.array([out], float)]),
                             complex)
            record('psf2otf', close(got.real, ref.real, 1e-9)
                   and close(got.imag, ref.imag, 1e-9),
                   f"maxerr={np.max(np.abs(got-ref))}")
        except Exception as e:  # noqa: BLE001
            record('psf2otf', False, f"ERR {e}")
    # adapthisteq properties
    for A in images(rng, 10, 0, 1):
        if A.max() > 1 or A.size < 16:
            continue
        J = np.asarray(call('adapthisteq', [A]), float)
        record('adapthisteq_range',
               J.shape == A.shape and J.min() >= -1e-9
               and J.max() <= 1 + 1e-9,
               f"J {J.min()}..{J.max()}")
    # strel shapes
    shapes = {
        ('diamond', 1): [[0, 1, 0], [1, 1, 1], [0, 1, 0]],
        ('diamond', 2): [[0, 0, 1, 0, 0], [0, 1, 1, 1, 0],
                         [1, 1, 1, 1, 1], [0, 1, 1, 1, 0],
                         [0, 0, 1, 0, 0]],
        ('square', 3): np.ones((3, 3)).tolist(),
        ('disk', 1): [[0, 1, 0], [1, 1, 1], [0, 1, 0]],
        ('disk', 2): [[0, 0, 1, 0, 0], [0, 1, 1, 1, 0],
                      [1, 1, 1, 1, 1], [0, 1, 1, 1, 0],
                      [0, 0, 1, 0, 0]],
        ('octagon', 3): [[0, 0, 1, 1, 1, 0, 0],
                         [0, 1, 1, 1, 1, 1, 0],
                         [1, 1, 1, 1, 1, 1, 1],
                         [1, 1, 1, 1, 1, 1, 1],
                         [1, 1, 1, 1, 1, 1, 1],
                         [0, 1, 1, 1, 1, 1, 0],
                         [0, 0, 1, 1, 1, 0, 0]],
    }
    for (shape, r), ref in shapes.items():
        try:
            se = call('strel', [shape, sc(r)])
            nh = np.asarray(se.data[0][0]['Neighborhood'], float)
            record('strel', close(nh, np.array(ref, float)),
                   f"{shape}{r} nh=\n{nh}")
        except Exception as e:  # noqa: BLE001
            record('strel', False, f"{shape} ERR {e}")


def sec_new(rng):
    for _ in range(20):
        A = rng.random((6, 7))
        B = rng.random((6, 7))
        check('new_mean2', 'mean2', [A], [[A.mean()]])
        check('new_std2', 'std2', [A], [[A.std(ddof=1)]])
        x, y = A.ravel() - A.mean(), B.ravel() - B.mean()
        check('new_corr2', 'corr2', [A, B],
              [[float(x @ y) / math.sqrt(float(x @ x) * float(y @ y))]])
        check('new_rgb2lin', 'rgb2lin', [A],
              np.where(A <= 0.04045, A / 12.92,
                       ((A + 0.055) / 1.055) ** 2.4))
        try:
            back = call('lin2rgb', [call('rgb2lin', [A])])
            record('new_lin_roundtrip', close(back, A, 1e-12),
                   f"maxerr={np.max(np.abs(np.asarray(back)-A))}")
        except Exception as e:  # noqa: BLE001
            record('new_lin_roundtrip', False, f"ERR {e}")
        try:
            v, smap = call('ssim', [A, A], 2)
            record('new_ssim_self',
                   close(v, [[1.0]], 1e-12)
                   and close(smap, np.ones_like(A), 1e-12),
                   f"v={v}")
            v2 = float(np.asarray(call('ssim', [A, B]), float))
            record('new_ssim_range', -1 <= v2 <= 1, f"v={v2}")
        except Exception as e:  # noqa: BLE001
            record('new_ssim_self', False, f"ERR {e}")
        # normxcorr2: template planted in A peaks at 1
        T = rng.random((3, 3))
        C = np.asarray(call('normxcorr2', [T, A]), float)
        record('new_normxcorr2_shape',
               C.shape == (A.shape[0] + 2, A.shape[1] + 2)
               and np.max(np.abs(C)) <= 1 + 1e-9,
               f"shape={C.shape} max={np.max(np.abs(C))}")
        A2 = rng.random((8, 9))
        A2[2:5, 3:6] = T
        C2 = np.asarray(call('normxcorr2', [T, A2]), float)
        peak = np.unravel_index(np.argmax(C2), C2.shape)
        record('new_normxcorr2_peak',
               abs(C2[peak] - 1) < 1e-9 and peak == (2 + 2, 3 + 2),
               f"peak={peak} val={C2[peak]}")
        # bwhitmiss isolated pixels
        BW = rng.random((7, 7)) > 0.7
        se = -np.ones((3, 3)); se[1, 1] = 1
        P = np.pad(BW, 1)
        ref = BW & ~np.any(np.stack(
            [P[i:i + 7, j:j + 7] for i in range(3) for j in range(3)
             if (i, j) != (1, 1)]), axis=0)
        check('new_bwhitmiss', 'bwhitmiss', [BW.astype(float), se],
              ref.astype(float))
        # poly2mask rectangle
        check('new_poly2mask', 'poly2mask',
              [np.array([[2., 5, 5, 2]]), np.array([[2., 2, 4, 4]]),
               sc(6), sc(7)],
              np.pad(np.ones((3, 4)), ((1, 2), (1, 2))))
        # ind2ind exact palette permutation
        map1 = rng.random((5, 3))
        perm = rng.permutation(5)
        X = rng.integers(0, 5, (4, 4)).astype(float)
        ref = np.array([[int(np.where(perm == int(v))[0][0])
                         for v in row] for row in X], float)
        check('new_ind2ind', 'ind2ind', [X, map1, map1[perm]], ref)
        # graydiffweight seed pixels near zero for euclidean
        mask = np.zeros((6, 7)); mask[0, 0] = 1
        W = np.asarray(call('graydiffweight', [A, mask]), float)
        record('new_graydiffweight',
               W.min() >= 0 and W.max() <= 1 and W[0, 0] == 0,
               f"W00={W[0,0]} range={W.min()}..{W.max()}")
    for n, p, q in [(1, 8, 8), (2, 2, 3), (3, 1, 1)]:
        rows = (np.arange(p * n) // n) % 2
        cols = (np.arange(q * n) // n) % 2
        check('new_checkerboard', 'checkerboard',
              [sc(n), sc(p), sc(q)],
              (rows[:, None] == cols[None, :]).astype(float))



MISSING = ['checkerboard', 'phantom', 'membrane', 'corr2', 'mean2',
           'std2', 'ssim', 'multissim', 'niqe', 'brisque', 'piqe',
           'bwmorph', 'bwpack', 'bwunpack', 'bwhitmiss',
           'bwtraceboundary', 'poly2mask', 'roipoly', 'rgb2lin',
           'lin2rgb', 'lab2double', 'ind2ind', 'qtdecomp',
           'qtgetblk', 'qtsetblk', 'radon', 'iradon', 'fanbeam',
           'ifanbeam', 'imfindlines', 'graydist', 'graydiffweight',
           'imsegkmeans', 'superpixels', 'activecontour',
           'imfuse', 'imtile', 'montage', 'imshowpair', 'imshow',
           'imagesc', 'imfinfo', 'impixel', 'improfile',
           'imcontour', 'getrect', 'imref3d', 'regionprops3',
           'imresize3', 'imrotate3', 'imgaussfilt3', 'medfilt3',
           'normxcorr2', 'deconvblind', 'illuminant', 'chromadapt',
           'grayconnected', 'imregister', 'imregtform']


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        sec_imfilter(rng)
        sec_fspecial(rng)
        sec_gradient(rng)
        sec_threshold(rng)
        sec_hist(rng)
        sec_filters(rng)
        sec_morph(rng)
        sec_bw(rng)
        sec_geometry(rng)
        sec_colour(rng)
        sec_edge_noise(rng)
        sec_new(rng)
    for name in MISSING:
        record('missing_names', name in mr.BUILTINS, name)
    total = sum(v[0] for v in stats.values())
    bad = sum(v[1] for v in stats.values())
    for section in sorted(stats):
        n, b = stats[section]
        print(f"{section:28s} {b:5d} / {n:5d}")
        for ex in examples[section]:
            print("   ", ex[:300].replace("\n", " | "))
    print(f"TOTAL {bad} / {total}")


if __name__ == '__main__':
    main()
