#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 326 Lane 2 scratch: IMAGE PROCESSING basics fuzz.

Differential fuzzing, seeds 326326/2718/42, elementwise counts,
against scipy.ndimage references and closed-form documented
MathWorks contracts.  Established Taraz conventions from step
258 are respected and not counted as defects: 'symmetric'
padding mirrors without repeating the edge pixel, imresize
default method is bilinear, im2int16 maps [0,1] to [0,32767],
edge thresholds are fractions of the max gradient, wiener2
denominator is max(var,noise).  Everything else follows the
documented MathWorks contract (integer image classes rescale,
imrotate default nearest, antialiasing on by default when
shrinking, fspecial even sizes centred between pixels, ...).
"""
import math
from collections import defaultdict

import numpy as np
from scipy import ndimage as ndi

import mr

SEEDS = [326326, 2718, 42]
stats = defaultdict(lambda: [0, 0])   # section -> [elements, bad]
examples = defaultdict(list)


class It:
    def __init__(self, nout=1, seed=326):
        self._nout_stack = [nout]
        self._rng = np.random.default_rng(seed)
        self._rng_seed = seed


def call(name, args, nout=1, seed=326):
    if name not in mr.BUILTINS:
        raise mr.EvalError(f"undefined function: {name}")
    return mr.BUILTINS[name](It(nout, seed), list(args))


def sc(x):
    return np.array([[float(x)]])


def record(section, n, bad, detail=""):
    stats[section][0] += n
    stats[section][1] += bad
    if bad and len(examples[section]) < 3:
        examples[section].append(detail)


def check(section, name, args, ref, nout=1, tol=1e-9, seed=326):
    ref = np.asarray(ref, dtype=float)
    n = max(ref.size, 1)
    try:
        got = call(name, args, nout, seed)
        if nout > 1:
            got = got[0]
        got = np.asarray(got, dtype=float)
        if got.shape != ref.shape:
            record(section, n, n,
                   f"{name} shape {got.shape} ref {ref.shape}")
            return
        bad = int(np.sum(~np.isclose(got, ref, rtol=0, atol=tol,
                                     equal_nan=True)))
        record(section, n, bad,
               f"{name} got={got} ref={ref}" if bad else "")
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def check_multi(section, name, args, refs, tol=1e-9):
    refs = [np.asarray(r, dtype=float) for r in refs]
    n = sum(max(r.size, 1) for r in refs)
    try:
        got = call(name, args, len(refs))
        if not isinstance(got, (list, tuple)):
            got = [got]
        bad = 0
        detail = ""
        for g, r in zip(got, refs):
            g = np.asarray(g, dtype=float)
            if g.shape != r.shape:
                bad += max(r.size, 1)
                detail = f"{name} shape {g.shape} ref {r.shape}"
            else:
                b = int(np.sum(~np.isclose(g, r, rtol=0, atol=tol,
                                           equal_nan=True)))
                bad += b
                if b:
                    detail = f"{name} got={g} ref={r}"
        if len(got) < len(refs):
            bad += sum(max(r.size, 1) for r in refs[len(got):])
        record(section, n, bad, detail)
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def check_invalid(section, name, args):
    """Invalid input: one element, must raise EvalError (no leak)."""
    try:
        call(name, args)
        record(section, 1, 1, f"{name} accepted invalid {args!r}")
    except mr.EvalError:
        record(section, 1, 0)
    except Exception as e:  # noqa: BLE001
        record(section, 1, 1,
               f"{name} raw leak {type(e).__name__}: {e}")


def imgs(rng, count):
    shapes = [(6, 7), (7, 6), (5, 5), (8, 9), (4, 6), (9, 8)]
    for i in range(count):
        s = shapes[i % len(shapes)]
        kind = i % 4
        if kind == 0:
            yield rng.random(s)
        elif kind == 1:
            yield rng.integers(0, 256, s).astype(float) / 255.0
        elif kind == 2:
            a = rng.random(s)
            a[a < 0.5] = 0.0
            yield a
        else:
            yield np.round(rng.random(s) * 4) / 4.0


def mirror_idx(i, n):
    if n == 1:
        return 0
    p = 2 * n - 2
    j = i % p
    return j if j < n else p - j


def pad_ref(A, pads, mode, cval=0.0):
    """House symmetric = mirror without edge repeat."""
    A = np.asarray(A, float)
    if mode == 'zeros':
        return np.pad(A, pads, mode='constant', constant_values=cval)
    if mode == 'replicate':
        return np.pad(A, pads, mode='edge')
    if mode == 'circular':
        return np.pad(A, pads, mode='wrap')
    if mode == 'symmetric':
        return np.pad(A, pads, mode='reflect')
    raise ValueError(mode)


# ---------------------------------------------------------- conversions
def sec_convert(rng):
    vals = np.array([[-0.2, 0, 0.25, 0.5, 0.75, 1, 1.2]])
    check('im2uint8', 'im2uint8', [vals],
          np.clip(np.floor(vals * 255 + 0.5), 0, 255))
    check('im2uint16', 'im2uint16', [vals],
          np.clip(np.floor(vals * 65535 + 0.5), 0, 65535))
    # house convention: im2int16 [0,1] -> [0,32767]
    check('im2int16_house', 'im2int16', [vals],
          np.clip(np.floor(vals * 32767 + 0.5), 0, 32767))
    check('im2double_double', 'im2double', [vals], vals)
    check('im2single_double', 'im2single', [vals], vals)
    check('im2bw', 'im2bw', [vals], (vals > 0.5).astype(float))
    check('im2bw_level', 'im2bw', [vals, sc(0.25)],
          (vals > 0.25).astype(float))
    for A in imgs(rng, 12):
        lo, hi = A.min(), A.max()
        ref = (A - lo) / (hi - lo) if hi > lo else np.zeros_like(A)
        check('mat2gray', 'mat2gray', [A], ref)
        check('mat2gray_range', 'mat2gray',
              [A, np.array([[0.2, 0.8]])],
              np.clip((A - 0.2) / 0.6, 0, 1))
        check('imcomplement', 'imcomplement', [A], 1 - A)
        B = rng.random(A.shape)
        check('imadd', 'imadd', [A, B], A + B)
        check('imsubtract', 'imsubtract', [A, B], A - B)
        check('immultiply', 'immultiply', [A, B], A * B)
        check('imabsdiff', 'imabsdiff', [A, B], np.abs(A - B))
        check('imdivide', 'imdivide', [A, B + 0.1], A / (B + 0.1))
        check('imlincomb', 'imlincomb',
              [sc(2), A, sc(-1), B, sc(0.5)], 2 * A - B + 0.5)
        RGB = rng.random(A.shape + (3,))
        check('rgb2gray', 'rgb2gray', [RGB],
              RGB @ np.array([0.2989, 0.5870, 0.1140]))
    check('imdivide_zero', 'imdivide',
          [np.array([[1.0, -1.0, 0.0]]), np.zeros((1, 3))],
          np.array([[np.inf, -np.inf, np.nan]]))
    # colormap form: m-by-3 map -> m-by-3 gray map, equal columns
    cmap = rng.random((7, 3))
    g = cmap @ np.array([0.2989, 0.5870, 0.1140])
    check('rgb2gray_map', 'rgb2gray', [cmap], np.tile(g[:, None], 3))
    # logical arithmetic saturates / complements
    check('imcomplement_logical', 'imcomplement',
          [np.array([[True, False]])], [[0.0, 1.0]])
    check('imadd_logical', 'imadd',
          [np.array([[True, True]]), np.array([[True, False]])],
          [[1.0, 1.0]])


def sec_integer_class(rng):
    """Documented MathWorks integer-class rescaling/saturation."""
    u8 = rng.integers(0, 256, (6, 7)).astype(np.uint8)
    u8b = rng.integers(0, 256, (6, 7)).astype(np.uint8)
    u16 = rng.integers(0, 65536, (6, 7)).astype(np.uint16)
    i16 = rng.integers(-32768, 32768, (6, 7)).astype(np.int16)
    check('int_im2double_u8', 'im2double', [u8], u8 / 255.0)
    check('int_im2double_u16', 'im2double', [u16], u16 / 65535.0)
    check('int_im2double_i16', 'im2double', [i16],
          (i16.astype(float) + 32768) / 65535.0)
    check('int_im2single_u8', 'im2single', [u8], u8 / 255.0)
    check('int_im2uint8_u8', 'im2uint8', [u8], u8.astype(float))
    check('int_im2uint8_u16', 'im2uint8', [u16],
          np.floor(u16 / 257.0 + 0.5))
    check('int_im2uint8_i16', 'im2uint8', [i16],
          np.floor((i16.astype(float) + 32768) / 257.0 + 0.5))
    check('int_im2uint16_u8', 'im2uint16', [u8], u8.astype(float) * 257)
    check('int_imcomplement_u8', 'imcomplement', [u8],
          255.0 - u8.astype(float))
    check('int_imadd_u8', 'imadd', [u8, u8b],
          np.minimum(u8.astype(float) + u8b, 255))
    check('int_imsubtract_u8', 'imsubtract', [u8, u8b],
          np.maximum(u8.astype(float) - u8b, 0))
    check('int_immultiply_u8', 'immultiply', [u8, u8b],
          np.minimum(u8.astype(float) * u8b, 255))
    check('int_imabsdiff_u8', 'imabsdiff', [u8, u8b],
          np.abs(u8.astype(float) - u8b))
    RGB8 = rng.integers(0, 256, (5, 6, 3)).astype(np.uint8)
    check('int_rgb2gray_u8', 'rgb2gray', [RGB8],
          np.floor(RGB8 @ np.array([0.2989, 0.5870, 0.1140]) + 0.5))
    check('int_imadjust_u8', 'imadjust',
          [u8, np.array([[0.25, 0.75]]), np.array([[0.0, 1.0]])],
          np.floor(np.clip((u8 / 255.0 - 0.25) / 0.5, 0, 1) * 255
                   + 0.5))
    check('int_stretchlim_u8', 'stretchlim', [u8, sc(0)],
          [[u8.min() / 255.0], [u8.max() / 255.0]], tol=1e-9)
    check('int_imnoise_u8_zero', 'imnoise',
          [u8, 'gaussian', sc(0), sc(0)], u8.astype(float))
    check('int_imhist_u8', 'imhist', [u8],
          np.bincount(u8.ravel(), minlength=256).reshape(-1, 1)
          .astype(float))


# ---------------------------------------------------------- fspecial
def fspecial_ref(kind, sz, param=None):
    if kind == 'average':
        return np.ones(sz) / np.prod(sz)
    # centred coordinates: even size centres between pixels
    ys = np.arange(sz[0]) - (sz[0] - 1) / 2.0
    xs = np.arange(sz[1]) - (sz[1] - 1) / 2.0
    x, y = np.meshgrid(xs, ys)
    if kind == 'gaussian':
        h = np.exp(-(x ** 2 + y ** 2) / (2 * param ** 2))
        h[h < np.finfo(float).eps * h.max()] = 0
        return h / h.sum()
    if kind == 'log':
        arg = (x ** 2 + y ** 2) / (2 * param ** 2)
        h = -np.exp(-arg) * (1 - arg) / (np.pi * param ** 4)
        h[np.exp(-arg) < np.finfo(float).eps] = 0
        h -= h.sum() / h.size
        return h
    raise ValueError(kind)


def sec_fspecial(rng):
    for sz in [(3, 3), (5, 5), (3, 5), (1, 3)]:
        check('fspecial_average', 'fspecial',
              ['average', np.array([sz], float)],
              fspecial_ref('average', sz))
    for sz, sig in [((3, 3), 0.5), ((5, 5), 1.0), ((5, 7), 2.0),
                    ((7, 7), 1.5)]:
        check('fspecial_gaussian', 'fspecial',
              ['gaussian', np.array([sz], float), sc(sig)],
              fspecial_ref('gaussian', sz, sig), tol=1e-12)
    for sz, sig in [((2, 2), 1.0), ((4, 4), 1.0), ((2, 4), 0.7),
                    ((4, 6), 1.3)]:
        check('fspecial_gaussian_even', 'fspecial',
              ['gaussian', np.array([sz], float), sc(sig)],
              fspecial_ref('gaussian', sz, sig), tol=1e-12)
    for sz, sig in [((5, 5), 0.5), ((5, 5), 1.0), ((7, 7), 1.4),
                    ((4, 4), 1.0)]:
        check('fspecial_log', 'fspecial',
              ['log', np.array([sz], float), sc(sig)],
              fspecial_ref('log', sz, sig), tol=1e-9)
    check('fspecial_sobel', 'fspecial', ['sobel'],
          [[1., 2, 1], [0, 0, 0], [-1, -2, -1]])
    check('fspecial_prewitt', 'fspecial', ['prewitt'],
          [[1., 1, 1], [0, 0, 0], [-1, -1, -1]])
    for alpha in [0.0, 0.2, 0.5, 1.0]:
        h = np.array([[alpha, 1 - alpha, alpha],
                      [1 - alpha, -4, 1 - alpha],
                      [alpha, 1 - alpha, alpha]]) / (alpha + 1)
        check('fspecial_laplacian', 'fspecial',
              ['laplacian', sc(alpha)], h)
        hu = (1.0 / (alpha + 1)) * np.array(
            [[-alpha, alpha - 1, -alpha],
             [alpha - 1, alpha + 5, alpha - 1],
             [-alpha, alpha - 1, -alpha]])
        check('fspecial_unsharp', 'fspecial', ['unsharp', sc(alpha)], hu)
    # disk: weights proportional to pixel area inside the circle,
    # reference by fine supersampling
    for r in [1, 2, 3, 5]:
        n = 2 * r + 1
        sub = 60
        ref = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                ys = i - r - 0.5 + (np.arange(sub) + 0.5) / sub
                xs = j - r - 0.5 + (np.arange(sub) + 0.5) / sub
                xx, yy = np.meshgrid(xs, ys)
                ref[i, j] = np.mean(xx ** 2 + yy ** 2 <= r * r)
        ref /= ref.sum()
        check('fspecial_disk', 'fspecial', ['disk', sc(r)], ref,
              tol=3e-3)
    check('fspecial_motion0', 'fspecial', ['motion', sc(5), sc(0)],
          np.ones((1, 5)) / 5)
    check('fspecial_motion90', 'fspecial', ['motion', sc(5), sc(90)],
          np.ones((5, 1)) / 5)
    # motion 45: sum 1, symmetric under transpose+flip
    try:
        h = np.asarray(call('fspecial', ['motion', sc(9), sc(45)]),
                       float)
        ok = (abs(h.sum() - 1) < 1e-12
              and np.allclose(h, h.T) and np.allclose(h, h[::-1, ::-1]))
        record('fspecial_motion45', h.size, 0 if ok else h.size,
               f"h sum {h.sum()}")
    except Exception as e:  # noqa: BLE001
        record('fspecial_motion45', 81, 81, f"ERR {e}")


# ---------------------------------------------------------- imfilter
def corr_ref(A, h, mode='zeros', cval=0.0, full=False,
             anchor='floor'):
    A = np.asarray(A, float)
    h = np.asarray(h, float)
    if anchor == 'ceil':
        ar, ac = h.shape[0] // 2, h.shape[1] // 2
    else:
        ar = (h.shape[0] - 1) // 2 if h.shape[0] % 2 \
            else h.shape[0] // 2 - 1
        ac = (h.shape[1] - 1) // 2 if h.shape[1] % 2 \
            else h.shape[1] // 2 - 1
    if full:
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
    pads = ((ar, h.shape[0] - 1 - ar), (ac, h.shape[1] - 1 - ac))
    P = pad_ref(A, pads, mode, cval)
    out = np.zeros_like(A)
    for u in range(h.shape[0]):
        for v in range(h.shape[1]):
            out += h[u, v] * P[u:u + A.shape[0], v:v + A.shape[1]]
    return out


def sec_imfilter(rng):
    for A in imgs(rng, 18):
        for kshape in [(3, 3), (2, 2), (1, 3), (3, 1), (2, 3), (5, 5)]:
            h = rng.normal(size=kshape)
            for mode in ['zeros', 'replicate', 'symmetric', 'circular']:
                args = [A, h] if mode == 'zeros' else [A, h, mode]
                check('imfilter', 'imfilter', args,
                      corr_ref(A, h, mode), tol=1e-10)
                check('imfilter_conv', 'imfilter', args + ['conv'],
                      corr_ref(A, h[::-1, ::-1], mode), tol=1e-10)
            check('imfilter_full', 'imfilter', [A, h, 'full'],
                  corr_ref(A, h, full=True), tol=1e-10)
            check('imfilter_scalar_pad', 'imfilter', [A, h, sc(0.7)],
                  corr_ref(A, h, 'zeros', 0.7), tol=1e-10)
            check('filter2', 'filter2', [h, A],
                  corr_ref(A, h, anchor='ceil'), tol=1e-10)
        # RGB: filter per channel
        RGB = rng.random(A.shape + (3,))
        h = rng.normal(size=(3, 3))
        ref = np.stack([corr_ref(RGB[:, :, c], h) for c in range(3)],
                       axis=2)
        check('imfilter_rgb', 'imfilter', [RGB, h], ref, tol=1e-10)
    # conv2 shapes
    for A in imgs(rng, 6):
        h = rng.normal(size=(3, 2))
        check('conv2_full', 'conv2', [A, h],
              corr_ref(A, h[::-1, ::-1], full=True), tol=1e-10)
        check('conv2_same', 'conv2', [A, h, 'same'],
              ndi.convolve(A, h, mode='constant'), tol=1e-10)


# ---------------------------------------------------------- morphology
def strel_ref(shape, *params):
    if shape == 'square':
        w = params[0]
        return np.ones((w, w), bool)
    if shape == 'rectangle':
        return np.ones(params[0], bool)
    if shape == 'diamond':
        r = params[0]
        y, x = np.mgrid[-r:r + 1, -r:r + 1]
        return np.abs(x) + np.abs(y) <= r
    if shape == 'disk':
        r = params[0]
        y, x = np.mgrid[-r:r + 1, -r:r + 1]
        return x ** 2 + y ** 2 <= r * r
    if shape == 'octagon':
        r = params[0]
        y, x = np.mgrid[-r:r + 1, -r:r + 1]
        return (np.abs(x) <= r) & (np.abs(y) <= r) & \
            (np.abs(x) + np.abs(y) <= r + r // 3)
    raise ValueError(shape)


def sec_morph(rng):
    ses = [('square', 3), ('diamond', 2), ('disk', 2),
           ('rectangle', (2, 3)), ('octagon', 3)]
    for A in imgs(rng, 15):
        BW = A > 0.5
        for shape, p in ses:
            try:
                se_obj = call('strel', [shape, np.array([[p]], float)
                                        if not isinstance(p, tuple)
                                        else np.array([p], float)])
                nh = np.asarray(call('getnhood', [se_obj]), bool)
            except Exception as e:  # noqa: BLE001
                record('strel_nhood', 9, 9, f"{shape} ERR {e}")
                continue
            ref_nh = strel_ref(shape, p)
            record('strel_nhood', ref_nh.size,
                   int(np.sum(nh != ref_nh)) if nh.shape == ref_nh.shape
                   else ref_nh.size, f"{shape} nh={nh} ref={ref_nh}")
            origin = tuple(((s + 1) // 2 - 1) - s // 2
                           for s in ref_nh.shape)
            check('imerode_binary', 'imerode', [BW.astype(float), se_obj],
                  ndi.binary_erosion(BW, structure=ref_nh,
                                     border_value=1,
                                     origin=origin).astype(float))
            check('imdilate_binary', 'imdilate',
                  [BW.astype(float), se_obj],
                  ndi.binary_dilation(BW, structure=ref_nh,
                                      border_value=0,
                                      origin=origin).astype(float))
            check('imerode_gray', 'imerode', [A, se_obj],
                  ndi.grey_erosion(A, footprint=ref_nh, mode='constant',
                                   cval=np.inf, origin=origin))
            check('imdilate_gray', 'imdilate', [A, se_obj],
                  ndi.grey_dilation(A, footprint=ref_nh, mode='constant',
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
        # reconstruction / hmax / regional max
        marker = np.minimum(A, rng.random(A.shape))
        ref = marker.copy()
        for _ in range(300):
            new = np.minimum(
                ndi.grey_dilation(ref, footprint=np.ones((3, 3)),
                                  mode='constant', cval=-np.inf), A)
            if np.array_equal(new, ref):
                break
            ref = new
        check('imreconstruct', 'imreconstruct', [marker, A], ref)
        m = A - 0.2
        refh = m.copy()
        for _ in range(300):
            new = np.minimum(
                ndi.grey_dilation(refh, footprint=np.ones((3, 3)),
                                  mode='constant', cval=-np.inf), A)
            if np.array_equal(new, refh):
                break
            refh = new
        check('imhmax', 'imhmax', [A, sc(0.2)], refh)
    # documented strel forms
    for name, args, ref_nh in [
            ('cube', ['cube', sc(3)], np.ones((3, 3, 3), bool)),
            ('sphere', ['sphere', sc(2)],
             np.array([[[0, 0, 0, 0, 0]] * 5] * 5, bool)),
            ('nhoodform', [np.array([[1., 0], [0, 1]])],
             np.array([[True, False], [False, True]]))]:
        try:
            se_obj = call('strel', args)
            nh = np.asarray(call('getnhood', [se_obj]), bool)
            if name == 'sphere':
                zz, yy, xx = np.mgrid[-2:3, -2:3, -2:3]
                ref_nh = xx ** 2 + yy ** 2 + zz ** 2 <= 4
            record(f'strel_{name}', ref_nh.size,
                   int(np.sum(nh != ref_nh))
                   if nh.shape == ref_nh.shape else ref_nh.size,
                   f"nh shape {nh.shape} ref {ref_nh.shape}")
        except Exception as e:  # noqa: BLE001
            record(f'strel_{name}', ref_nh.size, ref_nh.size,
                   f"ERR {type(e).__name__}: {e}")
    # disk decomposition n: n=0 exact disk; default n=4 and n=8 are
    # documented approximations, different from exact for r=5
    for n in [0, 4, 8]:
        try:
            se_obj = call('strel', ['disk', sc(5), sc(n)])
            nh = np.asarray(call('getnhood', [se_obj]), bool)
            exact = strel_ref('disk', 5)
            if n == 0:
                bad = int(np.sum(nh != exact))
            else:
                # approximation must differ from exact disk and be
                # symmetric; exact equality = n ignored
                bad = nh.size if np.array_equal(nh, exact) else 0
            record(f'strel_disk_n{n}', nh.size, bad,
                   f"n={n} sum={nh.sum()} exact={exact.sum()}")
        except Exception as e:  # noqa: BLE001
            record(f'strel_disk_n{n}', 121, 121, f"ERR {e}")
    check_invalid('invalid_strel_disk_n', 'strel',
                  ['disk', sc(3), sc(7)])


# ---------------------------------------------------------- bw / region
def label_ref(BW, conn):
    structure = np.ones((3, 3)) if conn == 8 else np.array(
        [[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    lab, n = ndi.label(BW, structure=structure)
    order = []
    for j in range(BW.shape[1]):
        for i in range(BW.shape[0]):
            if lab[i, j] and lab[i, j] not in order:
                order.append(lab[i, j])
    remap = {old: k + 1 for k, old in enumerate(order)}
    ref = np.zeros_like(lab, dtype=float)
    for old, new in remap.items():
        ref[lab == old] = new
    return ref, n


def sec_bw(rng):
    for _ in range(30):
        BW = rng.random((7, 8)) > rng.uniform(0.35, 0.75)
        for conn in (8, 4):
            ref, n = label_ref(BW, conn)
            check_multi('bwlabel', 'bwlabel',
                        [BW.astype(float), sc(conn)], [ref, [[n]]])
            P = np.pad(BW, 1)
            if conn == 8:
                neigh = [P[i:i + BW.shape[0], j:j + BW.shape[1]]
                         for i in range(3) for j in range(3)
                         if (i, j) != (1, 1)]
            else:
                neigh = [P[:-2, 1:-1], P[2:, 1:-1],
                         P[1:-1, :-2], P[1:-1, 2:]]
            refp = BW & ~np.all(np.stack(neigh), axis=0)
            check('bwperim', 'bwperim', [BW.astype(float), sc(conn)],
                  refp.astype(float))
        # bwareaopen / imfill / imclearborder
        lab, n = ndi.label(BW, structure=np.ones((3, 3)))
        for p in (2, 5):
            keep = np.zeros_like(BW)
            for k in range(1, n + 1):
                if np.sum(lab == k) >= p:
                    keep[lab == k] = True
            check('bwareaopen', 'bwareaopen',
                  [BW.astype(float), sc(p)], keep.astype(float))
        labb, nb = ndi.label(~BW, structure=np.array(
            [[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        border = set(np.unique(np.concatenate(
            [labb[0], labb[-1], labb[:, 0], labb[:, -1]]))) - {0}
        filled = BW.copy()
        for k in range(1, nb + 1):
            if k not in border:
                filled[labb == k] = True
        check('imfill', 'imfill', [BW.astype(float), 'holes'],
              filled.astype(float))
        borderf = set(np.unique(np.concatenate(
            [lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        cleared = BW & ~np.isin(lab, list(borderf)) if borderf else BW
        check('imclearborder', 'imclearborder', [BW.astype(float)],
              cleared.astype(float))
        # bwdist metrics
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
        # regionprops basics on the label image
        L, nobj = label_ref(BW, 8)
        try:
            stats_r = call('regionprops', [L])
            bad, tot, detail = 0, 0, ""
            for k in range(1, nobj + 1):
                ys, xs = np.where(L == k)
                area = len(xs)
                fields = {
                    'Area': [area],
                    'Centroid': [xs.mean() + 1, ys.mean() + 1],
                    'BoundingBox': [xs.min() + 0.5, ys.min() + 0.5,
                                    xs.max() - xs.min() + 1,
                                    ys.max() - ys.min() + 1],
                    'Extent': [area / ((xs.max() - xs.min() + 1)
                                       * (ys.max() - ys.min() + 1))],
                    'EquivDiameter': [math.sqrt(4 * area / math.pi)],
                    'PixelIdxList': sorted(
                        (xs * L.shape[0] + ys + 1).tolist()),
                }
                d = stats_r.data[0][k - 1]
                for f, refv in fields.items():
                    got = np.asarray(d[f], float).ravel()
                    tot += len(refv)
                    if got.shape != np.asarray(refv).shape or \
                            not np.allclose(got, refv, atol=1e-9):
                        bad += len(refv)
                        detail = f"k={k} {f} got={got} ref={refv}"
            record('regionprops', tot, bad, detail)
        except Exception as e:  # noqa: BLE001
            record('regionprops', 10, 10, f"ERR {e}")


# ---------------------------------------------------------- geometry
def kernel_weights(u, scale, method, aa):
    if method == 'nearest':
        return None
    if method in ('bilinear', 'linear', 'triangle'):
        width, kern = 1.0, lambda t: np.maximum(0, 1 - np.abs(t))
    elif method in ('bicubic', 'cubic'):
        width = 2.0

        def kern(t):
            a = -0.5
            t = np.abs(t)
            return np.where(
                t <= 1, (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1,
                np.where(t < 2,
                         a * t ** 3 - 5 * a * t ** 2 + 8 * a * t - 4 * a,
                         0))
    elif method == 'box':
        width, kern = 0.5, lambda t: (np.abs(t) < 0.5).astype(float) \
            + 0.5 * (np.abs(t) == 0.5)
    elif method in ('lanczos2', 'lanczos3'):
        width = 2.0 if method == 'lanczos2' else 3.0

        def kern(t, w=width):
            t = np.asarray(t, float)
            out = np.sinc(t) * np.sinc(t / w)
            out[np.abs(t) >= w] = 0
            return out
    else:
        raise ValueError(method)
    if scale < 1 and aa:
        wdt = width / scale
        idx = np.arange(math.floor(u - wdt) + 1,
                        math.floor(u + wdt) + 1).astype(int)
        w = kern((u - idx) * scale)
    else:
        idx = np.arange(math.floor(u - width) + 1,
                        math.floor(u + width) + 1).astype(int)
        w = kern(u - idx)
    if w.sum() == 0:
        w = np.ones_like(w)
    return idx, w / w.sum()


def resize_ref(A, out_shape, method, aa=True):
    A = np.asarray(A, float)
    # separable: rows then cols, mirror index mapping
    def resize_axis(M, out_n, axis):
        in_n = M.shape[axis]
        scale = out_n / in_n
        M = np.moveaxis(M, axis, 0)
        rest = M.shape[1:]
        M2 = M.reshape(in_n, -1)
        out = np.zeros((out_n, M2.shape[1]))
        for j in range(out_n):
            u = (j + 0.5) / scale - 0.5
            if method == 'nearest':
                ii = min(max(int(math.floor(u + 0.5)), 0), in_n - 1)
                out[j] = M2[ii]
            else:
                idx, w = kernel_weights(u, scale, method, aa)
                ii = np.array([mirror_idx(int(k), in_n) for k in idx])
                out[j] = w @ M2[ii]
        out = out.reshape((out_n,) + rest)
        return np.moveaxis(out, 0, axis)
    return resize_axis(resize_axis(A, out_shape[0], 0),
                       out_shape[1], 1)


def sec_geometry(rng):
    for A in imgs(rng, 14):
        for out in [(10, 12), (3, 4), (6, 6)]:
            for method in ['nearest', 'bilinear', 'bicubic']:
                aa = True
                if method == 'nearest':
                    # exact .5 ties: tie-break convention uncertain
                    tie = False
                    for inn, outn in zip(A.shape, out):
                        u = (np.arange(outn) + 0.5) * inn / outn - 0.5
                        if np.any(np.abs(u - np.floor(u) - 0.5) < 1e-12):
                            tie = True
                    if tie:
                        continue
                ref = resize_ref(A, out, method, aa)
                # avoid nearest ties on downscale
                extra = [] if method == 'nearest' else \
                    ['Antialiasing', True]
                check('imresize_explicit', 'imresize',
                      [A, np.array([out], float), method] + extra,
                      ref, tol=1e-9)
        for scale in [2.0, 1.5]:
            out = tuple(math.ceil(s * scale) for s in A.shape)
            check('imresize_scale_bicubic', 'imresize',
                  [A, sc(scale), 'bicubic'],
                  resize_ref(A, out, 'bicubic'), tol=1e-9)
        # downscale: antialiasing default on (bilinear + bicubic)
        out = tuple(max(1, math.ceil(s * 0.5)) for s in A.shape)
        for method in ['bilinear', 'bicubic']:
            check('imresize_down_aa_default', 'imresize',
                  [A, sc(0.5), method],
                  resize_ref(A, out, method, aa=True), tol=1e-9)
            check('imresize_down_aa_off', 'imresize',
                  [A, sc(0.5), method, 'Antialiasing', False],
                  resize_ref(A, out, method, aa=False), tol=1e-9)
        # documented kernel names
        for method in ['box', 'triangle', 'cubic', 'linear',
                       'lanczos2', 'lanczos3']:
            out2 = (A.shape[0] * 2, A.shape[1] * 2)
            check('imresize_kernels', 'imresize',
                  [A, sc(2), method],
                  resize_ref(A, out2, method), tol=1e-9)
        # rotate multiples of 90, loose + crop, nearest
        for ang, ref in [(90, np.rot90(A)), (180, np.rot90(A, 2)),
                         (270, np.rot90(A, 3)), (0, A)]:
            check('imrotate_90', 'imrotate', [A, sc(ang), 'nearest'],
                  ref)
        # arbitrary angle, explicit nearest/bilinear, loose:
        # reference by inverse mapping about the centre
        for ang in [31.0, -19.0]:
            for method in ['nearest', 'bilinear']:
                ref = rotate_ref(A, ang, method, 'loose')
                check('imrotate_arbitrary', 'imrotate',
                      [A, sc(ang), method], ref, tol=1e-9)
                loose = rotate_ref(A, ang, method, 'loose')
                refc = np.zeros_like(A)
                r0 = (loose.shape[0] - A.shape[0]) // 2
                c0 = (loose.shape[1] - A.shape[1]) // 2
                for ii in range(A.shape[0]):
                    for jj in range(A.shape[1]):
                        li, lj = ii + r0, jj + c0
                        if 0 <= li < loose.shape[0] and \
                                0 <= lj < loose.shape[1]:
                            refc[ii, jj] = loose[li, lj]
                check('imrotate_crop', 'imrotate',
                      [A, sc(ang), method, 'crop'], refc, tol=1e-9)
            # default method is nearest (documented)
            check('imrotate_default_method', 'imrotate', [A, sc(ang)],
                  rotate_ref(A, ang, 'nearest', 'loose'))
            # bicubic documented
            check('imrotate_bicubic', 'imrotate',
                  [A, sc(ang), 'bicubic'],
                  rotate_ref(A, ang, 'bicubic', 'loose'), tol=1e-9)
        # translate
        for dx, dy in [(1, 0), (0, 2), (-2, -1)]:
            ref = np.zeros_like(A)
            for i in range(A.shape[0]):
                for j in range(A.shape[1]):
                    si, sj = i - dy, j - dx
                    if 0 <= si < A.shape[0] and 0 <= sj < A.shape[1]:
                        ref[i, j] = A[si, sj]
            check('imtranslate_int', 'imtranslate',
                  [A, np.array([[dx, dy]], float)], ref)
            check('imtranslate_positional_method', 'imtranslate',
                  [A, np.array([[dx, dy]], float), 'nearest'], ref)
        # fractional linear + cubic (Catmull-Rom separable)
        for dx, dy in [(0.5, 0.25), (-0.3, 0.7)]:
            check('imtranslate_linear', 'imtranslate',
                  [A, np.array([[dx, dy]], float)],
                  translate_ref(A, dx, dy, 'linear'), tol=1e-9)
            check('imtranslate_cubic', 'imtranslate',
                  [A, np.array([[dx, dy]], float), 'cubic'],
                  translate_ref(A, dx, dy, 'cubic'), tol=1e-9)
        # imcrop / padarray
        if A.shape[0] >= 4 and A.shape[1] >= 4:
            check('imcrop', 'imcrop', [A, np.array([[2., 2, 2, 1]])],
                  A[1:3, 1:4])
            check('imcrop_clip', 'imcrop',
                  [A, np.array([[1., 1, 100, 100]])], A)
        for mode in ['zeros', 'replicate', 'symmetric', 'circular']:
            args = [A, np.array([[1., 2]])] + \
                ([] if mode == 'zeros' else [mode])
            check('padarray', 'padarray', args,
                  pad_ref(A, ((1, 1), (2, 2)), mode))
            check('padarray_pre', 'padarray', args + ['pre']
                  if mode != 'zeros' else [A, np.array([[1., 2]]),
                                           sc(0), 'pre'],
                  pad_ref(A, ((1, 0), (2, 0)), mode))
        # imwarp: identity, translation (full + same), scale, rotate90
        eye = call('affine2d', [np.eye(3)])
        check('imwarp_identity', 'imwarp', [A, eye], A, tol=1e-9)
        T = np.eye(3)
        T[2, 0] = 2
        T[2, 1] = 1
        tform = call('affine2d', [T])
        ref_full = np.zeros((A.shape[0] + 1, A.shape[1] + 2))
        ref_full[1:, 2:] = A
        check('imwarp_translate_full', 'imwarp',
              [A, tform, 'nearest'], ref_full)
        ref_same = np.zeros_like(A)
        ref_same[1:, 2:] = A[:-1, :-2]
        check('imwarp_translate_same', 'imwarp',
              [A, tform, 'nearest', 'OutputView', 'same'], ref_same)
        S = np.diag([2.0, 2.0, 1.0])
        check('imwarp_scale', 'imwarp',
              [A, call('affine2d', [S]), 'nearest'],
              np.repeat(np.repeat(A, 2, axis=0), 2, axis=1))


def rotate_ref(A, ang_deg, method, bbox):
    A = np.asarray(A, float)
    th = math.radians(ang_deg)
    # output size (loose): rotated corner extents, pixel centres
    h, w = A.shape
    corners = np.array([[0.5, 0.5], [w + 0.5, 0.5],
                        [0.5, h + 0.5], [w + 0.5, h + 0.5]])
    c_in = np.array([(w + 1) / 2.0, (h + 1) / 2.0])
    R = np.array([[math.cos(th), -math.sin(th)],
                  [math.sin(th), math.cos(th)]])
    # image y axis points down; CCW rotation in world coords is
    # R applied with y flipped -- use the standard imrotate map:
    # [x'; y'] = [cos sin; -sin cos] [x; y] in (col,row) coords
    R = np.array([[math.cos(th), math.sin(th)],
                  [-math.sin(th), math.cos(th)]])
    rot = (corners - c_in) @ R.T + c_in
    if bbox == 'loose':
        ow = int(math.ceil(rot[:, 0].max() - rot[:, 0].min()))
        oh = int(math.ceil(rot[:, 1].max() - rot[:, 1].min()))
    else:
        oh, ow = h, w
    c_out = np.array([(ow + 1) / 2.0, (oh + 1) / 2.0])
    out = np.zeros((oh, ow))
    for i in range(oh):
        for j in range(ow):
            p = np.array([j + 1.0, i + 1.0]) - c_out
            q = R.T @ p + c_in
            x, y = q[0] - 1, q[1] - 1   # 0-based pixel coords
            out[i, j] = sample_ref(A, y, x, method)
    return out


def sample_ref(A, y, x, method):
    h, w = A.shape
    if method == 'nearest':
        ii, jj = int(math.floor(y + 0.5)), int(math.floor(x + 0.5))
        if 0 <= ii < h and 0 <= jj < w:
            return A[ii, jj]
        return 0.0
    if method == 'bilinear':
        y0, x0 = math.floor(y), math.floor(x)
        fy, fx = y - y0, x - x0
        s = 0.0
        for dy in (0, 1):
            for dx in (0, 1):
                ii, jj = y0 + dy, x0 + dx
                v = A[ii, jj] if 0 <= ii < h and 0 <= jj < w else 0.0
                s += v * (fy if dy else 1 - fy) * (fx if dx else 1 - fx)
        return s
    if method == 'bicubic':
        def kern(t):
            a = -0.5
            t = abs(t)
            if t <= 1:
                return (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1
            if t < 2:
                return a * t ** 3 - 5 * a * t ** 2 + 8 * a * t - 4 * a
            return 0.0
        s = 0.0
        for ii in range(math.floor(y) - 1, math.floor(y) + 3):
            for jj in range(math.floor(x) - 1, math.floor(x) + 3):
                v = A[ii, jj] if 0 <= ii < h and 0 <= jj < w else 0.0
                s += v * kern(y - ii) * kern(x - jj)
        return s
    raise ValueError(method)


def translate_ref(A, dx, dy, method):
    out = np.zeros_like(A)
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            out[i, j] = sample_ref(A, i - dy, j - dx,
                                   'bilinear' if method == 'linear'
                                   else 'bicubic')
    return out


# ---------------------------------------------------------- intensity
def hist_ref(A, n=256):
    # imhist bins are centred at linspace(0,1,n): nearest centre
    idx = np.clip(np.floor(np.asarray(A, float) * (n - 1) + 0.5),
                  0, n - 1)
    return np.bincount(idx.astype(int).ravel(),
                       minlength=n).astype(float)


def otsu_ref(counts):
    counts = np.asarray(counts, float)
    p = counts / counts.sum()
    omega = np.cumsum(p)
    mu = np.cumsum(p * np.arange(len(p)))
    with np.errstate(divide='ignore', invalid='ignore'):
        sb = (mu[-1] * omega - mu) ** 2 / (omega * (1 - omega))
    sb[~np.isfinite(sb)] = 0
    idx = np.flatnonzero(sb == sb.max())
    level = idx.mean() / (len(counts) - 1)
    var = np.sum(p * (np.arange(len(p)) - mu[-1]) ** 2)
    eff = sb.max() / var if var > 0 else 0.0
    return level, eff


def sec_intensity(rng):
    for A in imgs(rng, 16):
        counts = hist_ref(A)
        centers = np.linspace(0, 1, 256)
        check_multi('imhist', 'imhist', [A],
                    [counts.reshape(-1, 1), centers.reshape(-1, 1)],
                    tol=1e-12)
        for n in (4, 16, 64):
            c = hist_ref(A, n)
            check_multi('imhist_n', 'imhist', [A, sc(n)],
                        [c.reshape(-1, 1),
                         np.linspace(0, 1, n).reshape(-1, 1)],
                        tol=1e-12)
        p = counts[counts > 0] / A.size
        check('entropy', 'entropy', [A],
              [[-np.sum(p * np.log2(p))]], tol=1e-12)
        if A.max() > A.min():
            level, eff = otsu_ref(counts)
            check_multi('graythresh', 'graythresh', [A],
                        [[[level]], [[eff]]], tol=1e-9)
            check('imbinarize_global', 'imbinarize', [A],
                  (A > level).astype(float))
        t = float(rng.uniform(0, 1))
        check('imbinarize_level', 'imbinarize', [A, sc(t)],
              (A > t).astype(float))
        for lo, hi, bo, to, gam in [(0.2, 0.8, 0, 1, 1),
                                    (0, 1, 1, 0, 1),
                                    (0.1, 0.9, 0.2, 0.7, 2.0),
                                    (0, 1, 0, 1, 0.5)]:
            u = np.clip((A - lo) / (hi - lo), 0, 1)
            check('imadjust_explicit', 'imadjust',
                  [A, np.array([[lo, hi]]), np.array([[bo, to]]),
                   sc(gam)], bo + (to - bo) * u ** gam)
        # stretchlim tol: fraction saturated each tail
        for tol in (0.0, 0.01, 0.1):
            try:
                lh = np.asarray(call('stretchlim', [A, sc(tol)]),
                                float).ravel()
                below = np.mean(A < lh[0] - 1e-12)
                above = np.mean(A > lh[1] + 1e-12)
                ok = below <= tol + 1.5 / A.size and \
                    above <= tol + 1.5 / A.size and lh[0] <= lh[1]
                if tol == 0:
                    ok = ok and abs(lh[0] - A.min()) < 1e-12 and \
                        abs(lh[1] - A.max()) < 1e-12
                record('stretchlim', 2, 0 if ok else 2,
                       f"tol={tol} lh={lh}")
            except Exception as e:  # noqa: BLE001
                record('stretchlim', 2, 2, f"ERR {e}")
        # histeq: monotone, in [0,1], reaches near 1
        try:
            J = np.asarray(call('histeq', [A]), float)
            order = np.argsort(A.ravel())
            mono = np.all(np.diff(J.ravel()[order]) >= -1e-12)
            ok = mono and J.min() >= 0 and J.max() <= 1 and \
                (A.max() == A.min() or J.max() > 0.95)
            record('histeq_contract', A.size, 0 if ok else A.size,
                   f"J range {J.min()}-{J.max()} mono={mono}")
        except Exception as e:  # noqa: BLE001
            record('histeq_contract', A.size, A.size, f"ERR {e}")


# ---------------------------------------------------------- gradient/edge
def grad_ref(A, method):
    A = np.asarray(A, float)
    P = np.pad(A, 1, mode='edge')
    if method == 'sobel':
        kx = np.array([[-1., 0, 1], [-2, 0, 2], [-1, 0, 1]])
    elif method == 'prewitt':
        kx = np.array([[-1., 0, 1], [-1, 0, 1], [-1, 0, 1]])
    elif method == 'central':
        kx = np.array([[0., 0, 0], [-1, 0, 1], [0, 0, 0]]) / 2
    elif method == 'intermediate':
        Gx = np.zeros_like(A)
        Gy = np.zeros_like(A)
        Gx[:, :-1] = A[:, 1:] - A[:, :-1]
        Gy[:-1, :] = A[1:, :] - A[:-1, :]
        return Gx, Gy
    else:
        raise ValueError(method)
    Gx = ndi.correlate(P, kx, mode='constant')[1:-1, 1:-1]
    Gy = ndi.correlate(P, kx.T, mode='constant')[1:-1, 1:-1]
    return Gx, Gy


def sec_gradient_edge(rng):
    for A in imgs(rng, 14):
        for m in ['sobel', 'prewitt', 'central', 'intermediate']:
            Gx, Gy = grad_ref(A, m)
            check_multi('imgradientxy', 'imgradientxy', [A, m],
                        [Gx, Gy], tol=1e-10)
            if m != 'central':
                mag = np.hypot(Gx, Gy)
                direction = np.degrees(np.arctan2(-Gy, Gx))
                try:
                    g, d = call('imgradient', [A, m], 2)
                    dd = (np.asarray(d, float) - direction + 180) \
                        % 360 - 180
                    bad = int(np.sum(~np.isclose(
                        np.asarray(g, float), mag, atol=1e-10)))
                    bad += int(np.sum(np.abs(dd) > 1e-7))
                    record('imgradient', 2 * A.size, bad,
                           f"{m} mag/dir mismatch")
                except Exception as e:  # noqa: BLE001
                    record('imgradient', 2 * A.size, 2 * A.size,
                           f"ERR {e}")
    # edge: step localisation + constant image must be empty
    for _ in range(6):
        A = np.zeros((10, 12))
        A[:, 6:] = 1
        A = A + rng.normal(0, 0.01, A.shape)
        for m in ['sobel', 'prewitt', 'roberts', 'log', 'canny',
                  'zerocross', 'approxcanny']:
            try:
                BW = np.asarray(call('edge', [A, m]), bool)
                cols = np.where(BW.any(axis=0))[0]
                ok = len(cols) and np.all(np.abs(cols - 5.5) <= 1.5) \
                    and BW.sum() >= 5
                record('edge_step', A.size, 0 if ok else A.size,
                       f"{m} cols={cols} sum={BW.sum()}")
            except Exception as e:  # noqa: BLE001
                record('edge_step', A.size, A.size,
                       f"{m} ERR {type(e).__name__}: {e}")
    for m in ['sobel', 'prewitt', 'roberts', 'log', 'canny',
              'zerocross']:
        for val in (0.0, 0.5, 1.0):
            A = np.full((8, 9), val)
            check('edge_constant', 'edge', [A, m], np.zeros_like(A))


# ---------------------------------------------------------- filters
def sec_filters(rng):
    for A in imgs(rng, 14):
        for sz in [(3, 3), (3, 5), (1, 3), (5, 5)]:
            check('medfilt2', 'medfilt2', [A, np.array([sz], float)],
                  ndi.median_filter(A, size=sz, mode='constant'))
            check('medfilt2_symmetric', 'medfilt2',
                  [A, np.array([sz], float), 'symmetric'],
                  ndi.median_filter(A, size=sz, mode='mirror'))
            check('medfilt2_replicate', 'medfilt2',
                  [A, np.array([sz], float), 'replicate'],
                  ndi.median_filter(A, size=sz, mode='nearest'))
            for order in (1, int(np.prod(sz))):
                check('ordfilt2', 'ordfilt2',
                      [A, sc(order), np.ones(sz)],
                      ndi.rank_filter(A, order - 1, size=sz,
                                      mode='constant'))
        # even neighbourhood: median = mean of two middle values,
        # window anchored upper-left (ordfilt2 even domain origin)
        for sz in [(2, 2), (2, 3), (4, 4)]:
            ref = medfilt_even_ref(A, sz)
            check('medfilt2_even', 'medfilt2',
                  [A, np.array([sz], float)], ref)
        # indexed form: zero padding for uint8-like, ones for double
        check('medfilt2_indexed', 'medfilt2', [A, 'indexed'],
              ndi.median_filter(A, size=(3, 3), mode='constant',
                                cval=1.0))
        for sz in (3, 5):
            check('imboxfilt', 'imboxfilt', [A, sc(sz)],
                  ndi.uniform_filter(A, size=sz, mode='nearest'))
        for sig in (0.5, 1.0, 2.0):
            ksz = 2 * math.ceil(2 * sig) + 1
            x = np.arange(ksz) - ksz // 2
            k = np.exp(-x ** 2 / (2 * sig ** 2))
            k /= k.sum()
            ref = ndi.convolve1d(
                ndi.convolve1d(A, k, axis=0, mode='nearest'),
                k, axis=1, mode='nearest')
            check('imgaussfilt', 'imgaussfilt', [A, sc(sig)], ref,
                  tol=1e-10)
            # imsharpen: I + amount*(I-blur), radius=sigma
            check('imsharpen', 'imsharpen',
                  [A, 'Radius', sc(sig), 'Amount', sc(0.8),
                   'Threshold', sc(0)],
                  A + 0.8 * (A - ref), tol=1e-9)
        P = np.pad(A, 1, mode='reflect')
        wins = np.stack([P[i:i + A.shape[0], j:j + A.shape[1]]
                         for i in range(3) for j in range(3)])
        check('rangefilt', 'rangefilt', [A], wins.max(0) - wins.min(0))
        check('stdfilt', 'stdfilt', [A], wins.std(0, ddof=1))
        ent = np.zeros_like(A)
        for i in range(A.shape[0]):
            for j in range(A.shape[1]):
                c = hist_ref(P[i:i + 3, j:j + 3])
                p = c[c > 0] / 9
                ent[i, j] = -np.sum(p * np.log2(p))
        check('entropyfilt', 'entropyfilt', [A, np.ones((3, 3))], ent,
              tol=1e-10)
        # wiener2 house formula, mirror padding
        for sz in [(3, 3), (5, 5)]:
            mu = ndi.uniform_filter(A, size=sz, mode='mirror')
            var = ndi.uniform_filter(A * A, size=sz, mode='mirror') \
                - mu ** 2
            var = np.maximum(var, 0)
            noise = var.mean()
            ref = mu + np.maximum(0, var - noise) / \
                np.maximum(var, noise) * (A - mu) \
                if noise > 0 else A.copy()
            check_multi('wiener2', 'wiener2',
                        [A, np.array([sz], float)],
                        [ref, [[noise]]], tol=1e-8)
        # integral image + box filter
        J = np.zeros((A.shape[0] + 1, A.shape[1] + 1))
        J[1:, 1:] = np.cumsum(np.cumsum(A, axis=0), axis=1)
        check('integralImage', 'integralImage', [A], J, tol=1e-10)
        try:
            B = np.asarray(call('integralBoxFilter',
                                [J, np.array([[3., 3]])]), float)
            ref = ndi.uniform_filter(A, size=3, mode='constant',
                                     cval=0.0)
            # integralBoxFilter output is the valid region
            refv = np.zeros((A.shape[0] - 2, A.shape[1] - 2))
            for i in range(refv.shape[0]):
                for j in range(refv.shape[1]):
                    refv[i, j] = A[i:i + 3, j:j + 3].mean()
            record('integralBoxFilter', refv.size,
                   int(np.sum(~np.isclose(B, refv, atol=1e-10)))
                   if B.shape == refv.shape else refv.size,
                   f"shape {B.shape} ref {refv.shape}")
        except Exception as e:  # noqa: BLE001
            record('integralBoxFilter', 9, 9, f"ERR {e}")


def medfilt_even_ref(A, sz):
    # window rows i-(m//2-1)..i+m//2 (anchor upper-left of centre),
    # zero padding, median = mean of two middle order statistics
    m, n = sz
    pads = ((m // 2 - 1 if m % 2 == 0 else m // 2,
             m // 2 if m % 2 == 0 else m // 2),
            (n // 2 - 1 if n % 2 == 0 else n // 2,
             n // 2 if n % 2 == 0 else n // 2))
    # ordfilt2 even domain origin is floor((size+1)/2)-1 from top:
    pads = (( (m + 1) // 2 - 1, m - (m + 1) // 2),
            ((n + 1) // 2 - 1, n - (n + 1) // 2))
    P = np.pad(A, pads, mode='constant')
    out = np.zeros_like(A)
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            w = np.sort(P[i:i + m, j:j + n].ravel())
            k = len(w)
            out[i, j] = w[k // 2] if k % 2 else \
                0.5 * (w[k // 2 - 1] + w[k // 2])
    return out


# ---------------------------------------------------------- noise / colour
def sec_noise_colour(rng):
    A = np.full((60, 60), 0.5)
    check('imnoise_gaussian_zero', 'imnoise',
          [A, 'gaussian', sc(0.1), sc(0)], np.full_like(A, 0.6))
    check('imnoise_sp_zero', 'imnoise',
          [A, 'salt & pepper', sc(0)], A)
    check('imnoise_speckle_zero', 'imnoise',
          [A, 'speckle', sc(0)], A)
    # statistical: gaussian mean/var, salt&pepper fraction
    try:
        J = np.asarray(call('imnoise', [A, 'gaussian', sc(0),
                                        sc(0.01)], seed=7), float)
        ok = abs(J.mean() - 0.5) < 0.01 and abs(J.var() - 0.01) < 0.003
        record('imnoise_gaussian_stats', 2, 0 if ok else 2,
               f"mean={J.mean():.4f} var={J.var():.4f}")
        J = np.asarray(call('imnoise', [A, 'salt & pepper', sc(0.2)],
                            seed=7), float)
        frac = np.mean(J != 0.5)
        ok = abs(frac - 0.2) < 0.03 and \
            set(np.unique(J)) <= {0.0, 0.5, 1.0}
        record('imnoise_sp_stats', 2, 0 if ok else 2,
               f"frac={frac:.3f}")
    except Exception as e:  # noqa: BLE001
        record('imnoise_stats', 4, 4, f"ERR {e}")
    import colorsys
    for _ in range(10):
        RGB = rng.random((5, 6, 3))
        hsv = np.zeros_like(RGB)
        for i in range(5):
            for j in range(6):
                hsv[i, j] = colorsys.rgb_to_hsv(*RGB[i, j])
        check('rgb2hsv', 'rgb2hsv', [RGB], hsv, tol=1e-9)
        check('hsv2rgb', 'hsv2rgb', [hsv], RGB, tol=1e-9)
        M = np.array([[65.481, 128.553, 24.966],
                      [-37.797, -74.203, 112.0],
                      [112.0, -93.786, -18.214]]) / 255.0
        off = np.array([16, 128, 128]) / 255.0
        ycbcr = RGB @ M.T + off
        check('rgb2ycbcr', 'rgb2ycbcr', [RGB], ycbcr, tol=1e-6)
        check('ycbcr2rgb', 'ycbcr2rgb', [ycbcr], RGB, tol=1e-5)
        M2 = np.array([[0.299, 0.587, 0.114],
                       [0.596, -0.274, -0.322],
                       [0.211, -0.523, 0.312]])
        check('rgb2ntsc', 'rgb2ntsc', [RGB], RGB @ M2.T, tol=1e-9)
        check('ntsc2rgb', 'ntsc2rgb', [RGB @ M2.T], RGB, tol=1e-6)
        lin = np.where(RGB <= 0.04045, RGB / 12.92,
                       ((RGB + 0.055) / 1.055) ** 2.4)
        M3 = np.array([[0.4124564, 0.3575761, 0.1804375],
                       [0.2126729, 0.7151522, 0.0721750],
                       [0.0193339, 0.1191920, 0.9503041]])
        xyz = lin @ M3.T
        check('rgb2xyz', 'rgb2xyz', [RGB], xyz, tol=1e-6)
        check('xyz2rgb', 'xyz2rgb', [xyz], RGB, tol=1e-6)
        try:
            lab = call('rgb2lab', [RGB])
            back = np.asarray(call('lab2rgb', [lab]), float)
            record('lab_roundtrip', RGB.size,
                   int(np.sum(np.abs(back - RGB) > 1e-6)),
                   f"maxerr {np.max(np.abs(back - RGB))}")
        except Exception as e:  # noqa: BLE001
            record('lab_roundtrip', RGB.size, RGB.size, f"ERR {e}")
        # indexed forms
        G = rng.random((5, 6))
        for n in (4, 16):
            idx = np.minimum(np.floor(G * n), n - 1)
            refmap = np.tile(np.linspace(0, 1, n).reshape(-1, 1),
                             (1, 3))
            check_multi('gray2ind', 'gray2ind', [G, sc(n)],
                        [idx, refmap], tol=1e-12)
        cmap = rng.random((4, 3))
        X = rng.integers(1, 5, (5, 6)).astype(float)
        ref = cmap[(X - 1).astype(int)]
        check('ind2rgb', 'ind2rgb', [X, cmap], ref)
        check('ind2gray', 'ind2gray', [X, cmap],
              ref @ np.array([0.2989, 0.5870, 0.1140]))
        L = rng.integers(0, 4, (5, 6)).astype(float)
        refl = np.zeros((5, 6, 3))
        for k in range(1, 4):
            refl[L == k] = cmap[k - 1]
        check('label2rgb_cmap', 'label2rgb', [L, cmap], refl)


# ---------------------------------------------------------- new names
def sec_new(rng):
    for _ in range(4):
        RGB = rng.random((5, 6, 3))
        check_multi('new_imsplit', 'imsplit', [RGB],
                    [RGB[:, :, 0], RGB[:, :, 1], RGB[:, :, 2]])
        A = rng.random((4, 5))
        H = rng.normal(size=(3, 2))
        # convmtx2: T @ A(:) == conv2(A,H)(:) column-major
        C = ndi.convolve(A, H, mode='constant')
        # full convolution via brute
        full = corr_ref(A, H[::-1, ::-1], full=True)
        try:
            T = np.asarray(call('convmtx2', [H, sc(4), sc(5)]), float)
            got = (T @ A.ravel(order='F')).reshape(full.shape,
                                                   order='F')
            record('new_convmtx2', full.size,
                   int(np.sum(~np.isclose(got, full, atol=1e-10)))
                   if T.shape == (full.size, A.size) else full.size,
                   f"T shape {T.shape}")
        except Exception as e:  # noqa: BLE001
            record('new_convmtx2', full.size, full.size, f"ERR {e}")
        V = rng.random((5, 6, 4))
        J = np.zeros((6, 7, 5))
        J[1:, 1:, 1:] = np.cumsum(np.cumsum(np.cumsum(
            V, axis=0), axis=1), axis=2)
        check('new_integralImage3', 'integralImage3', [V], J,
              tol=1e-10)
        check('new_medfilt3', 'medfilt3', [V],
              ndi.median_filter(V, size=(3, 3, 3), mode='mirror'))
        check('new_medfilt3_zeros', 'medfilt3',
              [V, np.array([[3., 3, 3]]), 'zeros'],
              ndi.median_filter(V, size=(3, 3, 3), mode='constant'))
        check('new_imadjustn', 'imadjustn',
              [V, np.array([[0.2, 0.8]]), np.array([[0., 1.]]), sc(2)],
              np.clip((V - 0.2) / 0.6, 0, 1) ** 2)
        check('new_imboxfilt3', 'imboxfilt3', [V],
              ndi.uniform_filter(V, size=3, mode='nearest'))
        check('new_imboxfilt3_norm', 'imboxfilt3',
              [V, sc(3), 'NormalizationFactor', sc(1)],
              ndi.uniform_filter(V, size=3, mode='nearest') * 27)
        sig = 1.0
        ksz = 2 * math.ceil(2 * sig) + 1
        x = np.arange(ksz) - ksz // 2
        k = np.exp(-x ** 2 / (2 * sig ** 2))
        k /= k.sum()
        ref = V
        for ax in range(3):
            ref = ndi.convolve1d(ref, k, axis=ax, mode='nearest')
        check('new_imgaussfilt3', 'imgaussfilt3', [V, sc(sig)], ref,
              tol=1e-10)
        # 3-D gradients: sobel weights [1 3 1] smoothing, [-1 0 1]
        # derivative (documented z planes), replicate border
        Gx, Gy, Gz = grad3_ref(V, 'sobel')
        check_multi('new_imgradientxyz', 'imgradientxyz', [V],
                    [Gx, Gy, Gz], tol=1e-10)
        mag = np.sqrt(Gx ** 2 + Gy ** 2 + Gz ** 2)
        az = np.degrees(np.arctan2(-Gy, Gx))
        el = np.degrees(np.arctan2(Gz, np.hypot(Gx, Gy)))
        check_multi('new_imgradient3', 'imgradient3', [V],
                    [mag, az, el], tol=1e-9)
        for m in ['prewitt', 'central', 'intermediate']:
            Gx, Gy, Gz = grad3_ref(V, m)
            check_multi('new_imgradientxyz_methods',
                        'imgradientxyz', [V, m], [Gx, Gy, Gz],
                        tol=1e-10)
        # ordfiltn: order statistic, zero padding
        dom = np.ones((3, 3, 3))
        check('new_ordfiltn', 'ordfiltn', [V, sc(14), dom],
              ndi.rank_filter(V, 13, size=(3, 3, 3), mode='constant'))
        check('new_ordfiltn_min', 'ordfiltn', [V, sc(1), dom],
              ndi.rank_filter(V, 0, size=(3, 3, 3), mode='constant'))
        # intlut / impixel
        lut = rng.integers(0, 256, 256).astype(float)
        Au = rng.integers(0, 256, (5, 6)).astype(float)
        check('new_intlut', 'intlut', [Au, lut.reshape(-1, 1)],
              lut[Au.astype(int)])
        cols = np.array([[1., 3, 6]])
        rows = np.array([[1., 2, 5]])
        check('new_impixel_gray', 'impixel', [RGB[:, :, 0], cols, rows],
              np.array([[RGB[0, 0, 0]], [RGB[1, 2, 0]],
                        [RGB[4, 5, 0]]]))
        check('new_impixel_rgb', 'impixel', [RGB, cols, rows],
              np.array([RGB[0, 0], RGB[1, 2], RGB[4, 5]]))
    # imref3d / getheight struct fields
    try:
        R = call('imref3d', [np.array([[10., 20, 30]])])
        d = R.data[0][0]
        fields = {
            'ImageSize': [10, 20, 30],
            'XWorldLimits': [0.5, 20.5],
            'YWorldLimits': [0.5, 10.5],
            'ZWorldLimits': [0.5, 30.5],
            'PixelExtentInWorldX': [1],
            'PixelExtentInWorldY': [1],
            'PixelExtentInWorldZ': [1],
            'ImageExtentInWorldX': [20],
            'ImageExtentInWorldY': [10],
            'ImageExtentInWorldZ': [30],
        }
        bad = tot = 0
        detail = ""
        for f, refv in fields.items():
            tot += len(refv)
            got = np.asarray(d[f], float).ravel() if f in d else None
            if got is None or not np.allclose(got, refv):
                bad += len(refv)
                detail = f"{f} got={got} ref={refv}"
        record('new_imref3d', tot, bad, detail)
    except Exception as e:  # noqa: BLE001
        record('new_imref3d', 15, 15, f"ERR {type(e).__name__}: {e}")
    try:
        se_obj = call('strel', ['disk', sc(2)])
        check('new_getheight', 'getheight', [se_obj],
              np.zeros((5, 5)))
    except Exception as e:  # noqa: BLE001
        record('new_getheight', 25, 25, f"ERR {e}")
    # checkerboard() documented default n=10, 8x8 tiles
    try:
        I = np.asarray(call('checkerboard', []), float)
        ref = np.kron((np.indices((8, 8)).sum(0) % 2 == 0).astype(float),
                      np.ones((10, 10)))
        ok = I.shape == ref.shape and np.array_equal(I, ref)
        record('checkerboard_default', 1, 0 if ok else 1,
               f"shape {I.shape}")
    except Exception as e:  # noqa: BLE001
        record('checkerboard_default', 1, 1, f"ERR {e}")


def grad3_ref(V, method):
    V = np.asarray(V, float)
    if method == 'intermediate':
        Gx = np.zeros_like(V)
        Gy = np.zeros_like(V)
        Gz = np.zeros_like(V)
        Gx[:, :-1, :] = V[:, 1:, :] - V[:, :-1, :]
        Gy[:-1, :, :] = V[1:, :, :] - V[:-1, :, :]
        Gz[:, :, :-1] = V[:, :, :-1] - V[:, :, 1:]  # z toward viewer
        return Gx, Gy, Gz
    if method == 'sobel':
        smooth = np.array([1., 3, 1])
        deriv = np.array([-1., 0, 1])
    elif method == 'prewitt':
        smooth = np.array([1., 1, 1])
        deriv = np.array([-1., 0, 1])
    elif method == 'central':
        smooth = np.array([0., 1, 0])
        deriv = np.array([-0.5, 0, 0.5])
    else:
        raise ValueError(method)
    # axes: 0=y(rows), 1=x(cols), 2=z(planes)
    def apply_kernels(kernels):
        out = V
        for ax, k in enumerate(kernels):
            out = ndi.convolve1d(out, k[::-1], axis=ax, mode='nearest')
        return out
    Gx = apply_kernels([smooth, deriv, smooth])
    Gy = apply_kernels([deriv, smooth, smooth])
    Gz = -apply_kernels([smooth, smooth, deriv])  # z toward viewer: z-1 plane weights positive
    return Gx, Gy, Gz


# ---------------------------------------------------------- psf/deconv
def sec_psf(rng):
    A = rng.random((6, 7))
    delta3 = np.zeros((3, 3)); delta3[1, 1] = 1
    delta2 = np.zeros((2, 2)); delta2[1, 1] = 1  # even centre
    check('psf2otf_delta', 'psf2otf', [delta3, np.array([[6., 7]])],
          np.ones((6, 7)), tol=1e-10)
    check('psf2otf_delta_even', 'psf2otf',
          [delta2, np.array([[2., 2]])], np.ones((2, 2)), tol=1e-10)
    check('otf2psf_ones', 'otf2psf', [np.ones((3, 3)),
          np.array([[3., 3]])], delta3, tol=1e-10)
    check('deconvwnr_delta', 'deconvwnr', [A, delta3, sc(0)], A,
          tol=1e-8)
    check('deconvlucy_delta', 'deconvlucy', [A, delta3], A, tol=1e-6)
    check('deconvreg_delta', 'deconvreg', [A, delta3], A, tol=1e-5)
    check('deconvreg_delta_even', 'deconvreg', [A, delta2], A,
          tol=1e-5)


# ---------------------------------------------------------- invalid
def sec_invalid(rng):
    A = rng.random((5, 6))
    cases = [
        ('fspecial', ['nosuch']),
        ('fspecial', ['gaussian', sc(0), sc(1)]),
        ('fspecial', ['gaussian', sc(3), sc(-1)]),
        ('fspecial', ['disk', sc(-1)]),
        ('imfilter', [A, np.ones((3, 3)), 'nosuch']),
        ('imresize', [A, sc(-1)]),
        ('imresize', [A, sc(2), 'nosuch']),
        ('imrotate', [A, sc(30), 'nosuch']),
        ('edge', [A, 'nosuch']),
        ('strel', ['nosuch', sc(3)]),
        ('strel', ['disk', sc(-2)]),
        ('strel', ['square', sc(2)]),      # width must be odd
        ('medfilt2', [A, np.array([[0., 3]])]),
        ('imboxfilt', [A, sc(2)]),          # odd size documented
        ('imgaussfilt', [A, sc(-1)]),
        ('imgaussfilt', [A, sc(1), 'FilterSize', sc(4)]),
        ('imadjust', [A, np.array([[0.8, 0.2]])]),
        ('imcrop', [A, np.array([[1., 1, -1, 2]])]),
        ('padarray', [A, np.array([[-1., 1]])]),
        ('bwlabel', [A, sc(6)]),
        ('imhist', [A, sc(0)]),
        ('graythresh', [np.zeros((0, 0))]),
        ('imtranslate', [A, np.array([[1., 2, 3]])]),
        ('imnoise', [A, 'nosuch']),
        ('rgb2gray', [rng.random((4, 4, 2))]),
        ('imgradientxy', [A, 'nosuch']),
        ('ordfilt2', [A, sc(10), np.ones((3, 3))]),
        ('wiener2', [A, np.array([[3., 3]]), sc(-1)]),
        ('checkerboard', [sc(0)]),
        ('imwarp', [A, sc(3)]),
    ]
    for name, args in cases:
        check_invalid('invalid', name, args)


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        sec_convert(rng)
        sec_integer_class(rng)
        sec_fspecial(rng)
        sec_imfilter(rng)
        sec_morph(rng)
        sec_bw(rng)
        sec_geometry(rng)
        sec_intensity(rng)
        sec_gradient_edge(rng)
        sec_filters(rng)
        sec_noise_colour(rng)
        sec_new(rng)
        sec_psf(rng)
        sec_invalid(rng)
    tot = sum(v[0] for v in stats.values())
    bad = sum(v[1] for v in stats.values())
    for section in sorted(stats):
        n, b = stats[section]
        mark = '' if b == 0 else '  <--'
        print(f"{section:34s} {b:7d} / {n:7d}{mark}")
        for ex in examples[section]:
            if b:
                print(f"    {ex[:220]}")
    print(f"TOTAL {bad} / {tot}")
    print(f"builtins {len(mr.BUILTINS)}")


if __name__ == '__main__':
    main()
