#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 230 (Lane 2): interpolation-family differential fuzz.

Family: interp2, interp3, interpn, griddata, griddatan,
spline, pchip, makima (function and interp1 method), plus
interp1 spline/pchip methods for context.  Inventory before
this step: interp2/griddata/spline/pchip exist in mr.py;
interp3, interpn, makima, griddatan are undefined (every
call an EvalError) and are implemented in ext_fuzz230.py.

Reference: SciPy (RegularGridInterpolator linear/nearest,
CubicSpline bc_type='not-a-knot' for spline, PchipInterpolator,
griddata linear/nearest/cubic) plus the documented MathWorks
contract where the two differ (pages read 2026-12-24):
interp2/interp3/interpn extrapolate by default for 'spline'
and 'makima', NaN outside for the other methods (incl.
interpn 'pchip'); extrapval fills outside queries; makima is
modified Akima (weights |m_{i+1}-m_i| + |m_{i+1}+m_i|/2 on
the secant slopes, end slopes linearly extrapolated) -- NOT
scipy Akima1DInterpolator, whose difference is measured and
reported separately, never counted a mismatch.  Tensor
spline/makima/pchip references are tensor Hermite patches
with per-axis slopes from the 1-D reference; 'cubic' on a
uniform grid is judged against separable Keys cubic
convolution (a=-1/2, quadratic-extrapolation padding), the
documented R2020b+ interp1 'cubic' kernel, assumed for
interp2/interp3/interpn.  Nearest ties take the larger
coordinate per axis (interp1's documented tie rule, assumed
for the grid functions).  Exact grid-point queries return
the sample value even beside a NaN neighbour (linear/
nearest).  griddata 'natural' is judged by properties only
(linear reproduction, exact at samples, NaN outside hull);
'v4' by exactness at samples only -- MATLAB v4 is the
biharmonic spline, scipy thin-plate RBF is a different
surface, so values are not judged.  A raw Python exception
leaking out of run_source is always a mismatch.

Excluded as unverified: single/logical class preservation,
sparse/table/datetime inputs, option case variants,
extrapval-as-method strings, spline/pchip descending x,
griddata duplicate-point averaging and NaN sample values,
'cubic' minimum-points-per-dimension error, query-vector
expansion in interp3 (judged same-size only; interpn vector
expansion judged as ndgrid, labelled probable in the
report).
"""
import math
import random
import sys
from collections import Counter
from itertools import product as iproduct

import numpy as np
from scipy.interpolate import (Akima1DInterpolator, CubicSpline,
                               PchipInterpolator,
                               RegularGridInterpolator, griddata)

import mr

MISM = []
CLASS_N = Counter()
AKIMA_DIFF = []


def fmt(v):
    v = float(v)
    if math.isnan(v):
        return "NaN"
    if math.isinf(v):
        return "Inf" if v > 0 else "-Inf"
    return repr(v)


def mat(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return fmt(a)
    if a.ndim == 1:
        return "[" + " ".join(fmt(v) for v in a) + "]"
    if a.ndim == 2:
        return "[" + "; ".join(
            " ".join(fmt(v) for v in row) for row in a) + "]"
    raise ValueError("mat ndim")


def cat3(a):
    """3-D literal via cat(3,...)."""
    a = np.asarray(a, dtype=float)
    return "cat(3," + ",".join(mat(a[:, :, k])
                               for k in range(a.shape[2])) + ")"


def close(g, w, tol=2e-9):
    g, w = complex(g), complex(w)
    for gg, ww in ((g.real, w.real), (g.imag, w.imag)):
        if math.isnan(ww):
            if not math.isnan(gg):
                return False
        elif math.isinf(ww):
            if gg != ww:
                return False
        elif math.isnan(gg) or math.isinf(gg):
            return False
        elif abs(gg - ww) > tol * max(1.0, abs(ww)):
            return False
    return True


def check(cls, src, want, tol=2e-9):
    CLASS_N[cls] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    got = np.asarray(env["x"])
    want = np.asarray(want, dtype=complex)
    if want.ndim == 0:
        want = want.reshape(1, 1)
    elif want.ndim == 1:
        want = want.reshape(1, -1)  # row-vector queries
    if got.shape != want.shape:
        MISM.append((cls, src,
                     f"shape {got.shape} != {want.shape}"))
        return
    for g, w in zip(got.ravel(), want.ravel()):
        if not close(g, w, tol):
            MISM.append((cls, src, f"got {g} want {w}"))
            return


def expect_error(cls, src):
    CLASS_N[cls] += 1
    try:
        mr.run_source(src)
    except mr.EvalError:
        return
    except Exception as e:
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    MISM.append((cls, src, "expected EvalError, succeeded"))


# ---------- references ----------
def makima_slopes(x, v, axis=0):
    v = np.moveaxis(np.asarray(v, dtype=float), axis, 0)
    m = np.diff(v, axis=0) / np.diff(x).reshape(
        (-1,) + (1,) * (v.ndim - 1))
    if len(m) > 1:
        me = np.concatenate(([3 * m[0] - 2 * m[1], 2 * m[0] - m[1]],
                             m,
                             [2 * m[-1] - m[-2],
                              3 * m[-1] - 2 * m[-2]]), axis=0)
    else:
        me = np.concatenate(([m[0], m[0]], m, [m[0], m[0]]),
                            axis=0)
    w1 = np.abs(me[3:] - me[2:-1]) + np.abs(me[3:] + me[2:-1]) / 2
    w2 = np.abs(me[1:-2] - me[:-3]) + np.abs(me[1:-2] + me[:-3]) / 2
    den = w1 + w2
    d = np.where(den == 0, (me[1:-2] + me[2:-1]) / 2,
                 (w1 * me[1:-2] + w2 * me[2:-1])
                 / np.where(den == 0, 1, den))
    return np.moveaxis(d, 0, axis)


def slopes_for(method, coords, V, axis):
    if method == "makima":
        return makima_slopes(coords, V, axis)
    if method == "spline":
        if len(coords) == 2:
            s = np.diff(V, axis=axis) / (coords[1] - coords[0])
            return np.concatenate([s, s], axis=axis)
        return CubicSpline(coords, V, axis=axis,
                           bc_type="not-a-knot").derivative()(coords)
    if method == "pchip":
        return PchipInterpolator(coords, V, axis=axis
                                 ).derivative()(coords)
    raise ValueError(method)


def hermite_nd(coords_list, V, queries, method):
    """Tensor Hermite patch; queries: list of flat arrays.
    Extrapolates with the end cells (caller masks/fills)."""
    n = len(coords_list)
    V = np.asarray(V, dtype=float)
    # derivative tensors for every subset of axes
    derivs = {tuple([0] * n): V}
    for r in range(1, n + 1):
        for subset in iproduct(*[[0, 1]] * n):
            if sum(subset) != r:
                continue
            ax = max(j for j in range(n) if subset[j])
            prev = tuple(0 if i == ax else subset[i]
                         for i in range(n))
            derivs[subset] = slopes_for(method, coords_list[ax],
                                        derivs[prev], ax)
    idx, t, h = [], [], []
    for d in range(n):
        c = coords_list[d]
        i = np.clip(np.searchsorted(c, queries[d]) - 1,
                    0, len(c) - 2)
        idx.append(i)
        h.append(c[i + 1] - c[i])
        t.append((queries[d] - c[i]) / h[d])

    def basis(tt):
        return (2 * tt**3 - 3 * tt**2 + 1, tt**3 - 2 * tt**2 + tt,
                -2 * tt**3 + 3 * tt**2, tt**3 - tt**2)

    out = np.zeros_like(queries[0], dtype=float)
    for corner in iproduct([0, 1], repeat=n):
        node = tuple(idx[d] + corner[d] for d in range(n))
        for subset in iproduct([0, 1], repeat=n):
            coef = derivs[subset][node].astype(float)
            for d in range(n):
                b = basis(t[d])
                if subset[d]:
                    coef = coef * h[d] * b[1 if corner[d] == 0 else 3]
                else:
                    coef = coef * b[0 if corner[d] == 0 else 2]
            out = out + coef
    return out


def keys_w(s):
    s = abs(s)
    if s <= 1:
        return 1.5 * s**3 - 2.5 * s**2 + 1
    if s < 2:
        return -0.5 * s**3 + 2.5 * s**2 - 4 * s + 2
    return 0.0


def cubic_conv_nd(coords_list, V, queries):
    """Separable Keys convolution on uniform grids, quadratic
    extrapolation padding (one node each end)."""
    V = np.asarray(V, dtype=float)
    for d, c in enumerate(coords_list):
        lo = 3 * np.take(V, [0], axis=d) \
            - 3 * np.take(V, [1], axis=d) \
            + np.take(V, [2], axis=d)
        hi = 3 * np.take(V, [-1], axis=d) \
            - 3 * np.take(V, [-2], axis=d) \
            + np.take(V, [-3], axis=d)
        V = np.concatenate([lo, V, hi], axis=d)
    out = np.zeros_like(queries[0], dtype=float)
    ranges = []
    for d, c in enumerate(coords_list):
        step = c[1] - c[0]
        u = (queries[d] - c[0]) / step + 1  # padded index space
        base = np.floor(u).astype(int)
        ranges.append((u, base))
    for off in iproduct([-1, 0, 1, 2], repeat=len(coords_list)):
        node = tuple(np.clip(ranges[d][1] + off[d], 0,
                             V.shape[d] - 1)
                     for d in range(len(coords_list)))
        w = np.ones_like(out)
        for d in range(len(coords_list)):
            w = w * np.array([keys_w(uu - (bb + off[d]))
                              for uu, bb in zip(ranges[d][0],
                                                ranges[d][1])])
        out = out + w * V[node]
    return out


def grid_ref(coords_list, V, queries, method, extrapval="default"):
    """queries flat list; returns flat values per MATLAB rule."""
    inside = np.ones_like(queries[0], dtype=bool)
    for d, c in enumerate(coords_list):
        inside &= (queries[d] >= c[0]) & (queries[d] <= c[-1])
    finite = np.ones_like(inside)
    for q in queries:
        finite &= np.isfinite(q)
    if method in ("linear", "nearest"):
        rgi = RegularGridInterpolator(
            coords_list, V, method=method, bounds_error=False,
            fill_value=None)
        vals = rgi(np.column_stack(queries))
        if method == "nearest":
            # tie -> larger coordinate (RGI tie rule differs)
            node = []
            for d, c in enumerate(coords_list):
                i = np.clip(np.searchsorted(c, queries[d]), 1,
                            len(c) - 1)
                pick = np.where(
                    queries[d] - c[i - 1] < c[i] - queries[d],
                    i - 1, i)
                pick = np.where(queries[d] <= c[0], 0, pick)
                pick = np.where(queries[d] >= c[-1], len(c) - 1,
                                pick)
                node.append(pick)
            vals = np.asarray(V, dtype=float)[tuple(node)]
    elif method == "cubic":
        vals = cubic_conv_nd(coords_list, V, queries)
    else:
        vals = hermite_nd(coords_list, V, queries, method)
    out = np.full_like(vals, np.nan, dtype=float)
    if extrapval == "default":
        if method in ("spline", "makima"):
            out[finite] = vals[finite]
        else:
            out[inside & finite] = vals[inside & finite]
    elif extrapval == "extrap":
        out[finite] = vals[finite]
    else:
        out[inside & finite] = vals[inside & finite]
        out[finite & ~inside] = extrapval
    return out


def grid_vec(rng, n, lo=-3.0, hi=3.0, uniform=False):
    if uniform:
        a = rng.uniform(lo, 0)
        return a + np.arange(n) * rng.uniform(0.4, 1.2)
    return np.sort(rng.uniform(lo, hi, n))


def queries_in(rng, coords_list, m, margin=0.0):
    qs = []
    for c in coords_list:
        span = c[-1] - c[0]
        qs.append(rng.uniform(c[0] - margin * span,
                              c[-1] + margin * span, m))
    return qs


# ---------- suites ----------
def suite_interp2(rng):
    for method in ("linear", "nearest", "spline", "makima",
                   "cubic"):
        for k in range(44):
            nx, ny = rng.randint(3, 7), rng.randint(3, 7)
            if method == "spline":
                nx, ny = max(nx, 4), max(ny, 4)
            x = grid_vec(rng, nx, uniform=(method == "cubic"))
            y = grid_vec(rng, ny, uniform=(method == "cubic"))
            V = rng.normal(size=(ny, nx)) * 3
            if k % 5 == 4:  # descending grid, V flipped with it
                xs, Vs = x[::-1], V[:, ::-1]
            else:
                xs, Vs = x, V
            m = rng.randint(1, 6)
            qx, qy = queries_in(rng, [x, y], m, margin=0.25)
            mode = k % 4
            if mode == 0:
                src = (f"x=interp2({mat(xs)},{mat(y)},{mat(Vs)},"
                       f"{mat(qx)},{mat(qy)},'{method}');")
                want = grid_ref([y, x], V, [qy, qx], method)
                # note: V axes are (y, x)
            elif mode == 1:
                ev = rng.uniform(-5, 5)
                src = (f"x=interp2({mat(xs)},{mat(y)},{mat(Vs)},"
                       f"{mat(qx)},{mat(qy)},'{method}',{fmt(ev)});")
                want = grid_ref([y, x], V, [qy, qx], method, ev)
            elif mode == 2:  # meshgrid matrices for X, Y
                X, Y = np.meshgrid(xs, y)
                src = (f"x=interp2({mat(X)},{mat(Y)},{mat(Vs)},"
                       f"{mat(qx)},{mat(qy)},'{method}');")
                want = grid_ref([y, x], V, [qy, qx], method)
            else:  # query matrix shape kept
                qx2, qy2 = qx.reshape(1, -1), qy.reshape(1, -1)
                src = (f"x=interp2({mat(xs)},{mat(y)},{mat(Vs)},"
                       f"{mat(qx2)},{mat(qy2)},'{method}');")
                want = grid_ref([y, x], V, [qy, qx],
                                method).reshape(1, -1)
            check(f"interp2_{method}", src, want, tol=5e-9)
    # default-grid and refinement forms
    for k in range(16):
        V = rng.normal(size=(rng.randint(3, 5), rng.randint(3, 5)))
        method = rng.choice(["linear", "nearest", "spline",
                             "makima"])
        if method == "spline" and min(V.shape) < 4:
            V = rng.normal(size=(4, 5))
        qx = rng.uniform(0.5, V.shape[1] + 0.5, 4)
        qy = rng.uniform(0.5, V.shape[0] + 0.5, 4)
        src = (f"x=interp2({mat(V)},{mat(qx)},{mat(qy)},"
               f"'{method}');")
        want = grid_ref([np.arange(1, V.shape[0] + 1, dtype=float),
                         np.arange(1, V.shape[1] + 1, dtype=float)],
                        V, [qy, qx], method)
        check("interp2_defaultgrid", src, want, tol=5e-9)
    for k in range(10):
        V = rng.normal(size=(4, 5))
        method = rng.choice(["linear", "nearest", "makima",
                             "spline"])
        src = f"x=interp2({mat(V)},1,'{method}');"
        qy = np.arange(1, 4.5, 0.5)
        qx = np.arange(1, 5.5, 0.5)
        QY, QX = np.meshgrid(qy, qx, indexing="ij")
        want = grid_ref([np.arange(1, 5, dtype=float),
                         np.arange(1, 6, dtype=float)],
                        V, [QY.ravel(), QX.ravel()],
                        method).reshape(QY.shape)
        check("interp2_refine", src, want, tol=5e-9)
    # NaN in data / query, exact knots
    for k in range(24):
        x = grid_vec(rng, 5)
        y = grid_vec(rng, 4)
        V = rng.normal(size=(4, 5))
        V[rng.integers(4), rng.integers(5)] = np.nan
        method = rng.choice(["linear", "nearest"])
        # queries: exact knots + interior points
        qx = np.array([x[0], x[2], x[-1],
                       rng.uniform(x[0], x[-1])])
        qy = np.array([y[0], y[1], y[-1],
                       rng.uniform(y[0], y[-1])])
        if k % 3 == 2:
            qx[3] = np.nan
        src = (f"x=interp2({mat(x)},{mat(y)},{mat(V)},"
               f"{mat(qx)},{mat(qy)},'{method}');")
        want = grid_ref([y, x], V, [qy, qx], method)
        # exact-knot rule: knot query returns its sample even
        # if a neighbour is NaN (linear weights are 0/1 there)
        for j in range(3):
            iy = int(np.where(y == qy[j])[0][0])
            ix = int(np.where(x == qx[j])[0][0])
            want[j] = V[iy, ix]
        check("interp2_nan", src, want, tol=5e-9)
    # nearest ties (exact midpoints)
    for k in range(12):
        x = np.arange(4, dtype=float)
        y = np.arange(3, dtype=float)
        V = rng.normal(size=(3, 4))
        qx = np.array([0.5, 1.5, 2.5])
        qy = np.array([0.5, 1.5, 0.0])
        src = (f"x=interp2({mat(x)},{mat(y)},{mat(V)},"
               f"{mat(qx)},{mat(qy)},'nearest');")
        want = grid_ref([y, x], V, [qy, qx], "nearest")
        check("interp2_nearest_tie", src, want)


def suite_1d(rng):
    # spline / pchip / makima functions + interp1 methods
    for name in ("spline", "pchip", "makima"):
        for k in range(36):
            n = rng.randint(4, 9)
            x = grid_vec(rng, n)
            y = rng.normal(size=n) * 2
            xq = rng.uniform(x[0] - 0.3, x[-1] + 0.3, 5)
            if name == "spline":
                ref = CubicSpline(x, y, bc_type="not-a-knot",
                                  extrapolate=True)
            elif name == "pchip":
                ref = PchipInterpolator(x, y, extrapolate=True)
            else:
                d = makima_slopes(x, y)
                from scipy.interpolate import CubicHermiteSpline
                ref = CubicHermiteSpline(x, y, d, extrapolate=True)
                ak = Akima1DInterpolator(x, y)
                xi = np.clip(xq, x[0], x[-1])
                AKIMA_DIFF.append(
                    float(np.max(np.abs(ref(xi) - ak(xi)))))
            if k % 3 == 2:  # pp form, evaluated by ppval
                src = (f"pp={name}({mat(x)},{mat(y)});"
                       f"x=ppval(pp,{mat(xq)});")
            else:
                src = f"x={name}({mat(x)},{mat(y)},{mat(xq)});"
            check(f"{name}_fn", src, ref(xq), tol=5e-9)
    # clamped spline (end slopes), matrix y
    for k in range(14):
        n = rng.randint(4, 8)
        x = grid_vec(rng, n)
        y = rng.normal(size=n)
        d0, d1 = rng.normal(size=2)
        xq = rng.uniform(x[0], x[-1], 4)
        ref = CubicSpline(x, y, bc_type=((1, d0), (1, d1)),
                          extrapolate=True)
        yy = np.concatenate([[d0], y, [d1]])
        src = f"x=spline({mat(x)},{mat(yy)},{mat(xq)});"
        check("spline_clamped", src, ref(xq), tol=5e-9)
    for k in range(14):
        n = rng.randint(4, 8)
        x = grid_vec(rng, n)
        Y = rng.normal(size=(n, 3))  # pchip/makima: columns
        xq = rng.uniform(x[0], x[-1], 4)
        name = rng.choice(["pchip", "makima"])
        wants = []
        for j in range(3):
            if name == "pchip":
                r = PchipInterpolator(x, Y[:, j],
                                      extrapolate=True)
            else:
                from scipy.interpolate import CubicHermiteSpline
                r = CubicHermiteSpline(
                    x, Y[:, j], makima_slopes(x, Y[:, j]),
                    extrapolate=True)
            wants.append(r(xq))
        # ppval of a dim-3 pp: dim-by-numel
        src = (f"pp={name}({mat(x)},{mat(Y)});"
               f"x=ppval(pp,{mat(xq)});")
        check(f"{name}_matrix_pp", src, np.array(wants),
              tol=5e-9)
    # interp1 methods incl. extrapolation defaults
    for method in ("linear", "nearest", "pchip", "spline",
                   "makima", "cubic"):
        for k in range(20):
            n = rng.randint(4, 8)
            x = grid_vec(rng, n, uniform=(method == "cubic"))
            y = rng.normal(size=n)
            xq = rng.uniform(x[0] - 0.4, x[-1] + 0.4, 5)
            if method in ("linear", "nearest"):
                want = grid_ref([x], y, [xq], method)
            elif method == "cubic":
                want = grid_ref([x], y, [xq], "cubic")
            elif method == "pchip":
                # interp1 (unlike interpn) extrapolates by
                # default for pchip as well as spline/makima
                want = grid_ref([x], y, [xq], method, "extrap")
            else:
                want = grid_ref([x], y, [xq], method)
            src = (f"x=interp1({mat(x)},{mat(y)},{mat(xq)},"
                   f"'{method}');")
            check(f"interp1_{method}", src, want, tol=5e-9)
    # NaN y propagation (probable contract, separate class)
    for name in ("spline", "pchip", "makima"):
        for k in range(6):
            x = np.arange(5, dtype=float)
            y = rng.normal(size=5)
            y[2] = np.nan
            src = f"x={name}({mat(x)},{mat(y)},[0.5 2.5]);"
            check(f"{name}_nan_y", src, [np.nan, np.nan])


def suite_griddata(rng):
    for method in ("linear", "nearest", "cubic"):
        for k in range(26):
            n = rng.randint(12, 30)
            px, py = rng.uniform(-2, 2, n), rng.uniform(-2, 2, n)
            v = rng.normal(size=n)
            qx, qy = rng.uniform(-2.2, 2.2, 5), \
                rng.uniform(-2.2, 2.2, 5)
            src = (f"x=griddata({mat(px)},{mat(py)},{mat(v)},"
                   f"{mat(qx)},{mat(qy)},'{method}');")
            want = griddata((px, py), v, (qx, qy),
                            method=method)
            check(f"griddata_{method}", src, want, tol=1e-7)
    # natural: linear reproduction + exact at samples + NaN out
    for k in range(12):
        n = rng.randint(10, 18)
        px, py = rng.uniform(-2, 2, n), rng.uniform(-2, 2, n)
        v = 2 * px - 3 * py + 1
        qx = np.array([px[0], 0.0, 5.0])
        qy = np.array([py[0], 0.0, 5.0])
        src = (f"x=griddata({mat(px)},{mat(py)},{mat(v)},"
               f"{mat(qx)},{mat(qy)},'natural');")
        want = np.array([v[0], 1.0, np.nan])
        check("griddata_natural", src, want, tol=1e-7)
    # v4: exact at samples only
    for k in range(8):
        n = rng.randint(10, 16)
        px, py = rng.uniform(-2, 2, n), rng.uniform(-2, 2, n)
        v = rng.normal(size=n)
        src = (f"x=griddata({mat(px)},{mat(py)},{mat(v)},"
               f"{mat(px[:3])},{mat(py[:3])},'v4');")
        check("griddata_v4_exact", src, v[:3], tol=1e-6)
    # query row/column meshgrid reading
    for k in range(10):
        n = 16
        px, py = rng.uniform(-2, 2, n), rng.uniform(-2, 2, n)
        v = rng.normal(size=n)
        qx = np.array([-1.0, 0.0, 1.0])
        qy = np.array([-0.5, 0.5])
        src = (f"x=griddata({mat(px)},{mat(py)},{mat(v)},"
               f"{mat(qx)},{mat(qy.reshape(-1,1))},'linear');")
        QX, QY = np.meshgrid(qx, qy)
        want = griddata((px, py), v, (QX, QY), method="linear")
        check("griddata_querygrid", src, want, tol=1e-7)
    # 3-D griddata form (documented)
    for k in range(10):
        n = 30
        px, py, pz = (rng.uniform(-2, 2, n) for _ in range(3))
        v = rng.normal(size=n)
        q = [rng.uniform(-1, 1, 3) for _ in range(3)]
        src = (f"x=griddata({mat(px)},{mat(py)},{mat(pz)},"
               f"{mat(v)},{mat(q[0])},{mat(q[1])},{mat(q[2])},"
               f"'linear');")
        want = griddata((px, py, pz), v, tuple(q),
                        method="linear")
        check("griddata_3d", src, want, tol=1e-7)


def suite_interp3(rng):
    for method in ("linear", "nearest", "spline", "makima",
                   "cubic"):
        for k in range(22):
            nx, ny, nz = (rng.randint(4, 6) for _ in range(3))
            x = grid_vec(rng, nx, uniform=(method == "cubic"))
            y = grid_vec(rng, ny, uniform=(method == "cubic"))
            z = grid_vec(rng, nz, uniform=(method == "cubic"))
            V = rng.normal(size=(ny, nx, nz))  # meshgrid format
            m = rng.randint(1, 5)
            qx, qy, qz = queries_in(rng, [x, y, z], m,
                                    margin=0.2)
            # reference axes order (y, x, z)
            want = grid_ref([y, x, z], V, [qy, qx, qz], method)
            if k % 3 == 2:
                ev = rng.uniform(-4, 4)
                src = (f"x=interp3({mat(x)},{mat(y)},{mat(z)},"
                       f"{cat3(V)},{mat(qx)},{mat(qy)},{mat(qz)},"
                       f"'{method}',{fmt(ev)});")
                want = grid_ref([y, x, z], V, [qy, qx, qz],
                                method, ev)
            else:
                src = (f"x=interp3({mat(x)},{mat(y)},{mat(z)},"
                       f"{cat3(V)},{mat(qx)},{mat(qy)},{mat(qz)},"
                       f"'{method}');")
            check(f"interp3_{method}", src, want, tol=5e-9)
    for k in range(12):  # default grid + refinement
        V = rng.normal(size=(4, 5, 4))
        if k % 2 == 0:
            qx = rng.uniform(0.5, 5.5, 4)
            qy = rng.uniform(0.5, 4.5, 4)
            qz = rng.uniform(0.5, 4.5, 4)
            src = (f"x=interp3({cat3(V)},{mat(qx)},{mat(qy)},"
                   f"{mat(qz)},'linear');")
            want = grid_ref(
                [np.arange(1, 5, dtype=float),
                 np.arange(1, 6, dtype=float),
                 np.arange(1, 5, dtype=float)],
                V, [qy, qx, qz], "linear")
        else:
            src = f"x=interp3({cat3(V)},1,'linear');"
            qy = np.arange(1, 4.5, 0.5)
            qx = np.arange(1, 5.5, 0.5)
            qz = np.arange(1, 4.5, 0.5)
            QY, QX, QZ = np.meshgrid(qy, qx, qz, indexing="ij")
            want = grid_ref(
                [np.arange(1, 5, dtype=float),
                 np.arange(1, 6, dtype=float),
                 np.arange(1, 5, dtype=float)],
                V, [QY.ravel(), QX.ravel(), QZ.ravel()],
                "linear").reshape(QY.shape)
        check("interp3_default_refine", src, want, tol=5e-9)


def suite_interpn(rng):
    for method in ("linear", "nearest", "spline", "makima",
                   "pchip", "cubic"):
        for k in range(22):
            nd = rng.choice([1, 2, 3, 4])
            sizes = [rng.randint(4, 6) for _ in range(nd)]
            coords = [grid_vec(rng, s,
                               uniform=(method == "cubic"))
                      for s in sizes]
            V = rng.normal(size=sizes) if nd > 1 else \
                rng.normal(size=sizes[0])
            m = rng.randint(1, 5)
            qs = queries_in(rng, coords, m, margin=0.2)
            want = grid_ref(coords, np.asarray(V), qs, method)
            args = ",".join(mat(c) for c in coords)
            varg = cat3(V) if nd == 3 else mat(V) \
                if nd <= 2 else None
            if nd == 4:
                # build via reshape of a vector (column-major)
                flat = np.asarray(V).ravel(order="F")
                varg = (f"reshape({mat(flat)},"
                        + ",".join(str(s) for s in sizes) + ")")
            qargs = ",".join(mat(q) for q in qs)
            if k % 4 == 3:
                ev = rng.uniform(-4, 4)
                src = (f"x=interpn({args},{varg},{qargs},"
                       f"'{method}',{fmt(ev)});")
                want = grid_ref(coords, np.asarray(V), qs,
                                method, ev)
            else:
                src = (f"x=interpn({args},{varg},{qargs},"
                       f"'{method}');")
            check(f"interpn_{method}", src, want, tol=5e-9)
    # default grid, refinement, query-vector ndgrid expansion
    for k in range(14):
        V = rng.normal(size=(4, 5))
        if k % 3 == 0:
            q1 = rng.uniform(0.5, 4.5, 4)
            q2 = rng.uniform(0.5, 5.5, 4)
            src = f"x=interpn({mat(V)},{mat(q1)},{mat(q2)});"
            want = grid_ref([np.arange(1, 5, dtype=float),
                             np.arange(1, 6, dtype=float)],
                            V, [q1, q2], "linear")
            check("interpn_defaultgrid", src, want, tol=5e-9)
        elif k % 3 == 1:
            src = f"x=interpn({mat(V)},1);"
            q1 = np.arange(1, 4.5, 0.5)
            q2 = np.arange(1, 5.5, 0.5)
            Q1, Q2 = np.meshgrid(q1, q2, indexing="ij")
            want = grid_ref([np.arange(1, 5, dtype=float),
                             np.arange(1, 6, dtype=float)],
                            V, [Q1.ravel(), Q2.ravel()],
                            "linear").reshape(Q1.shape)
            check("interpn_refine", src, want, tol=5e-9)
        else:
            x1 = grid_vec(rng, 4)
            x2 = grid_vec(rng, 5)
            q1 = np.linspace(x1[0], x1[-1], 3)
            q2 = np.linspace(x2[0], x2[-1], 4)
            src = (f"x=interpn({mat(x1)},{mat(x2)},{mat(V)},"
                   f"{mat(q1)},{mat(q2)});")
            Q1, Q2 = np.meshgrid(q1, q2, indexing="ij")
            want = grid_ref([x1, x2], V,
                            [Q1.ravel(), Q2.ravel()],
                            "linear").reshape(Q1.shape)
            check("interpn_queryvec", src, want, tol=5e-9)


def suite_griddatan(rng):
    for method in ("linear", "nearest"):
        for k in range(24):
            nd = rng.choice([2, 3, 4])
            n = rng.randint(25, 45)
            P = rng.uniform(-2, 2, (n, nd))
            v = rng.normal(size=n)
            Q = rng.uniform(-2.2, 2.2, (5, nd))
            src = (f"x=griddatan({mat(P)},{mat(v)},"
                   f"{mat(Q)},'{method}');")
            want = griddata(P, v, Q, method=method)
            check(f"griddatan_{method}", src, want.reshape(-1, 1),
                  tol=1e-7)
    for k in range(10):  # natural: linear reproduction
        nd = rng.choice([2, 3])
        n = rng.randint(20, 35)
        P = rng.uniform(-2, 2, (n, nd))
        coef = rng.normal(size=nd)
        v = P @ coef + 0.7
        Q = np.vstack([P[0], np.zeros(nd),
                       np.full(nd, 9.0)])
        src = (f"x=griddatan({mat(P)},{mat(v)},{mat(Q)},"
               f"'natural');")
        want = np.array([[v[0]], [0.7], [np.nan]])
        check("griddatan_natural", src, want, tol=1e-6)


def suite_errors(rng):
    cases = [
        # non-monotonic / duplicate grid
        "x=interp2([0 2 1],[0 1],[1 2 3;4 5 6],0.5,0.5);",
        "x=interp2([0 1 1],[0 1],[1 2 3;4 5 6],0.5,0.5);",
        "x=interp2([0 NaN 2],[0 1],[1 2 3;4 5 6],0.5,0.5);",
        # size mismatch V vs grid
        "x=interp2([0 1 2],[0 1],[1 2;3 4],0.5,0.5);",
        "x=interp2([0 1],[0 1 2],[1 2;3 4],0.5,0.5);",
        # query size mismatch
        "x=interp2([0 1],[0 1],[1 2;3 4],[0.5 0.6;0.1 0.2],"
        "[0.5 0.6;0.1 0.2;0.3 0.4]);",
        # bad method
        "x=interp2([0 1],[0 1],[1 2;3 4],0.5,0.5,'pchip');",
        "x=interp2([0 1],[0 1],[1 2;3 4],0.5,0.5,'bogus');",
        "x=griddata([0 1 0],[0 0 1],[1 2 3],0.5,0.5,'spline');",
        "x=spline([0 1 1],[1 2 3],0.5);",
        "x=spline([0 2 1],[1 2 3],0.5);",
        "x=spline([0 1 2],[1 2],0.5);",
        "x=pchip([0 1 1],[1 2 3],0.5);",
        "x=pchip([0 1 2],[1 2],0.5);",
        "x=makima([0 1 1],[1 2 3],0.5);",
        "x=makima([0 1 2],[1 2],0.5);",
        "x=griddata([0 1],[0 0],[1 2 3],0.5,0.5);",
        "x=interp3([0 1],[0 1],[0 1],ones(2,2,3),0.5,0.5,0.5);",
        "x=interp3([0 2 1],[0 1],[0 1],ones(2,3,2),0.5,0.5,0.5);",
        "x=interp3([0 1],[0 1],[0 1],ones(2,2,2),0.5,0.5,0.5,"
        "'pchip');",
        "x=interpn([0 1],[0 1],[1 2;3 4],[0.5 0.6],0.5);",
        "x=interpn([0 2 1],[1 2 3],0.5);",
        "x=interpn([0 1],[0 1],[1 2;3 4],0.5,0.5,'bogus');",
        "x=griddatan([0 0;1 0;0 1],[1 2], [0.5 0.5]);",
        "x=griddatan([0 0;1 0;0 1],[1 2 3],[0.5 0.5 0.5]);",
        "x=griddatan([0 0;1 0;0 1],[1 2 3],[0.5 0.5],'cubic');",
        "x=interp2([0 1],[0 1],[1 2;3 4],0.5,0.5,'linear',"
        "[1 2]);",
    ]
    for src in cases:
        expect_error("errors", src)
    # collinear griddata linear: error (no triangulation)
    expect_error("errors",
                 "x=griddata([0 1 2],[0 1 2],[1 2 3],0.5,0.5);")


def run(seed):
    rng = np.random.default_rng(seed)
    # adapt: suites use rng.integers/choice/uniform/normal --
    # Generator has all but choice on list; wrap choice
    class R:
        def __init__(self, g):
            self.g = g

        def __getattr__(self, name):
            return getattr(self.g, name)

        def choice(self, seq):
            return seq[int(self.g.integers(len(seq)))]

        def randint(self, lo, hi):
            return int(self.g.integers(lo, hi + 1))

    r = R(rng)
    suite_interp2(r)
    suite_1d(r)
    suite_griddata(r)
    suite_interp3(r)
    suite_interpn(r)
    suite_griddatan(r)
    suite_errors(r)


if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]] or [230230, 2718, 42]
    for seed in seeds:
        before_n = sum(CLASS_N.values())
        before_m = len(MISM)
        run(seed)
        print(f"seed {seed}: cases {sum(CLASS_N.values())-before_n}"
              f" mismatches {len(MISM)-before_m}")
    total = sum(CLASS_N.values())
    print(f"TOTAL cases {total} mismatches {len(MISM)}")
    by = Counter(c for c, _, _ in MISM)
    for cls in sorted(CLASS_N):
        print(f"  {cls}: {by.get(cls,0)}/{CLASS_N[cls]}")
    if AKIMA_DIFF:
        print(f"makima vs scipy Akima1DInterpolator: max diff "
              f"over {len(AKIMA_DIFF)} cases = "
              f"{max(AKIMA_DIFF):.6g} (documented difference, "
              f"not a mismatch)")
    shown = Counter()
    for cls, src, why in MISM:
        if shown[cls] < 2:
            print(f"  [{cls}] {src[:160]} :: {why}")
            shown[cls] += 1
