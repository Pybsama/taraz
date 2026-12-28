#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 298 Lane-2 fuzz: interpolation family vs SciPy + MathWorks contract.

Adaptations (documented MathWorks contract vs SciPy):
- interp1 default extrapolation: NaN for linear/nearest/next/previous/
  cubic/v5cubic, method-extrapolation for pchip/spline/makima.
  'extrap' extends the method; a scalar fills outside.
- nearest/next/previous tie/exact: nearest tie -> larger x; next =
  first sample >= xq, previous = last sample <= xq.
- spline = not-a-knot CubicSpline; pchip = PchipInterpolator;
  makima = modified Akima (weights |m2-m1|+|m2+m1|/2), NOT scipy Akima.
- cubic/v5cubic on uniform x = Keys cubic convolution a=-1/2 with
  quadratic-extrapolation padding (non-uniform cubic not judged).
- interp2/interp3/interpn spline/makima extrapolate by default,
  others NaN; interpn pchip NaN outside (unlike interp1).
- griddata/scattered natural: judged by linear reproduction + exact
  samples (Sibson property), linear/nearest vs scipy ND interpolators.
- pp coefs: rows per piece, descending powers, (x-break) basis.
- interpft: trigonometric interpolation; reference by direct DFT
  zero-pad/truncate definition, real input -> real output.
Element counting: shape error / error-instead-of-value counts all
reference elements; invalid-input case counts 1 and must raise
mr.EvalError (raw Python leak = mismatch).
"""
import sys
import numpy as np
from scipy.interpolate import (CubicSpline, PchipInterpolator,
                               LinearNDInterpolator, NearestNDInterpolator,
                               RegularGridInterpolator)
import mr

SEEDS = [298298, 2718, 42]
stats = {}   # section -> [mismatch, total]
examples = {}

def fmt(a):
    a = np.asarray(a)
    if a.ndim == 0:
        return repr(float(a)) if np.isrealobj(a) else f"({a.real}+{a.imag}i)"
    if a.ndim == 1:
        return "[" + " ".join(fmt(v) for v in a) + "]"
    return "[" + ";".join(" ".join(fmt(v) for v in row) for row in a) + "]"

def run(src):
    return mr.run_source(src).env["x"]

def check(sec, src, ref):
    ref = np.asarray(ref, dtype=complex)
    st = stats.setdefault(sec, [0, 0]); st[1] += ref.size
    try:
        got = np.asarray(run(src), dtype=complex)
    except Exception as e:
        st[0] += ref.size
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e} ref={ref}")
        return
    if got.shape != ref.shape:
        # scalar/row/col leniency only for 1-element
        if got.size == ref.size == 1:
            got = got.reshape(ref.shape)
        else:
            st[0] += ref.size
            examples.setdefault(sec, f"{src} shape {got.shape} ref {ref.shape} got={got} ref={ref}")
            return
    bad = 0
    for g, r in zip(got.ravel(), ref.ravel()):
        if np.isnan(r.real) or np.isnan(r.imag):
            ok = np.isnan(g.real) or np.isnan(g.imag)
        elif np.isinf(r):
            ok = g == r
        else:
            ok = abs(g - r) <= 1e-8 * max(1.0, abs(r))
        bad += 0 if ok else 1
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

# ---- references ----
def makima_ref(x, v, xq):
    # modified Akima (MathWorks): secant slopes m, extended at both
    # ends by linear extrapolation of the slope sequence; node slope
    # weighted by w1=|m_{i+1}-m_i|+|m_{i+1}+m_i|/2 (right pair) and
    # w2=|m_{i-1}-m_{i-2}|+|m_{i-1}+m_{i-2}|/2 (left pair).
    x = np.asarray(x, float); v = np.asarray(v, float)
    m = np.diff(v) / np.diff(x)
    if len(m) > 1:
        me = np.concatenate([[3*m[0]-2*m[1], 2*m[0]-m[1]], m,
                             [2*m[-1]-m[-2], 3*m[-1]-2*m[-2]]])
    else:
        me = np.array([m[0]]*5)
    w1 = np.abs(me[3:] - me[2:-1]) + np.abs(me[3:] + me[2:-1]) / 2
    w2 = np.abs(me[1:-2] - me[:-3]) + np.abs(me[1:-2] + me[:-3]) / 2
    den = w1 + w2
    d = np.where(den == 0, (me[1:-2] + me[2:-1]) / 2,
                 (w1 * me[1:-2] + w2 * me[2:-1]) / np.where(den == 0, 1, den))
    from scipy.interpolate import CubicHermiteSpline
    return CubicHermiteSpline(x, v, d, extrapolate=True)(xq)

def cubic_conv_ref(x, v, xq):
    # uniform x, Keys a=-1/2, quadratic-extrapolation padding
    x = np.asarray(x, float); v = np.asarray(v, float)
    h = x[1] - x[0]
    # pad two each side by quadratic extrapolation through first/last 3
    def qext(idx, pts):
        c = np.polyfit(idx, pts, 2); return c
    cl = np.polyfit([0, 1, 2], v[:3], 2); cr = np.polyfit([0, 1, 2], v[-3:], 2)
    vp = np.concatenate([[np.polyval(cl, -2), np.polyval(cl, -1)], v,
                         [np.polyval(cr, 3), np.polyval(cr, 4)]])
    out = []
    for q in np.atleast_1d(xq):
        t = (q - x[0]) / h; i = int(np.floor(t)); u = t - i
        # samples i-1..i+2 in v -> vp index i+1..i+4, clamp segment
        i = min(max(i, 0), len(x) - 2); u = t - i
        p = vp[i+1:i+5]
        # Catmull-Rom / Keys a=-1/2 kernel weights
        w = np.array([-0.5*u + u*u - 0.5*u**3,
                      1 - 2.5*u*u + 1.5*u**3,
                      0.5*u + 2*u*u - 1.5*u**3,
                      -0.5*u*u + 0.5*u**3])
        out.append(w @ p)
    return np.array(out)

def interp1_ref(x, v, xq, method, extrap):
    """extrap: None=default, 'extrap', or scalar."""
    x = np.asarray(x, float); v = np.asarray(v, complex); xq = np.asarray(xq, float)
    out = np.full(xq.shape, np.nan + 0j)
    inside = (xq >= x[0]) & (xq <= x[-1])
    if method == "linear":
        f = lambda q: np.interp(q, x, v.real) + 1j*np.interp(q, x, v.imag)
        # exact knot beside NaN handled by np.interp? no: patch exact
        vals = f(xq)
        for i, q in enumerate(xq.ravel()):
            j = np.where(x == q)[0]
            if len(j): vals.ravel()[i] = v[j[0]]
        out = vals
        if extrap is None:
            out = np.where(inside, out, np.nan)
        elif extrap != "extrap":
            out = np.where(inside, out, extrap)
        else:  # extend end segments
            lo = xq < x[0]; hi = xq > x[-1]
            out = np.where(lo, v[0] + (v[1]-v[0])/(x[1]-x[0])*(xq-x[0]), out)
            out = np.where(hi, v[-1] + (v[-1]-v[-2])/(x[-1]-x[-2])*(xq-x[-1]), out)
        return out
    if method in ("nearest", "next", "previous"):
        for i, q in enumerate(xq.ravel()):
            if method == "nearest":
                # tie -> larger x
                j = int(np.argmin(np.abs(x - q)[::-1])); j = len(x)-1-j
                out.ravel()[i] = v[j] if inside.ravel()[i] or extrap == "extrap" else np.nan
            elif method == "next":
                j = np.searchsorted(x, q, "left")
                out.ravel()[i] = v[min(j, len(x)-1)] if (j < len(x) and q >= x[0]) or extrap == "extrap" else np.nan
                if extrap == "extrap" and q < x[0]: out.ravel()[i] = v[0]
            else:
                j = np.searchsorted(x, q, "right") - 1
                out.ravel()[i] = v[max(j, 0)] if (j >= 0 and q <= x[-1]) or extrap == "extrap" else np.nan
                if extrap == "extrap" and q > x[-1]: out.ravel()[i] = v[-1]
        if extrap is not None and extrap != "extrap":
            out = np.where(inside, out, extrap)
        return out
    if method == "spline":
        f = CubicSpline(x, v, bc_type="not-a-knot", extrapolate=True)
        out = f(xq)
    elif method == "pchip":
        out = PchipInterpolator(x, v, extrapolate=True)(xq)
    elif method == "makima":
        out = makima_ref(x, v.real, xq) + 1j*makima_ref(x, v.imag, xq) \
            if np.any(v.imag) else makima_ref(x, v.real, xq)
    elif method in ("cubic", "v5cubic"):
        out = cubic_conv_ref(x, v.real, xq)
        if extrap is None:
            out = np.where(inside, out, np.nan)
    if extrap is not None and extrap != "extrap":
        out = np.where(inside, out, extrap)
    return np.asarray(out, complex)

def interpft_ref(x, n, dim=0):
    # independent reference: scipy.signal.resample is the
    # documented FFT-interpolation equivalent of interpft
    from scipy.signal import resample
    return resample(np.asarray(x, complex), n, axis=dim)

for seed in SEEDS:
    rng = np.random.default_rng(seed)
    # ---------- interp1 methods ----------
    for trial in range(6):
        n = int(rng.integers(4, 9))
        x = np.sort(rng.uniform(0, 5, n)); x[0] = 0.0
        v = rng.normal(0, 3, n)
        xq = rng.uniform(-1, 6, 12)
        for method in ["linear", "nearest", "next", "previous",
                       "pchip", "spline", "makima"]:
            for extrap, es in [(None, ""), ("extrap", ",'extrap'"),
                               (-99.0, ",-99")]:
                if method in ("pchip", "spline", "makima") and extrap == "extrap":
                    continue  # same as default
                ref = interp1_ref(x, v, xq, method, extrap)
                check(f"interp1-{method}",
                      f"x=interp1({fmt(x)},{fmt(v)},{fmt(xq)},'{method}'{es});",
                      ref.reshape(1, -1))
    # cubic/v5cubic uniform
    for trial in range(4):
        x = np.arange(6.0); v = rng.normal(0, 3, 6)
        xq = rng.uniform(-0.5, 5.5, 10)
        for method in ["cubic", "v5cubic"]:
            ref = interp1_ref(x, v, xq, method, None)
            check(f"interp1-{method}",
                  f"x=interp1({fmt(x)},{fmt(v)},{fmt(xq)},'{method}');",
                  ref.reshape(1, -1))
    # matrix Y, complex, NaN v, xq shape, v-only
    x = np.array([0., 1, 2, 4]); Y = rng.normal(0, 2, (4, 3)); xq = np.array([0.5, 3.0, 5.0])
    for method in ["linear", "spline", "pchip"]:
        ref = np.column_stack([interp1_ref(x, Y[:, j], xq, method, None)
                               for j in range(3)])
        check("interp1-matrixY",
              f"x=interp1({fmt(x)},{fmt(Y)},{fmt(xq)},'{method}');", ref)
    vc = rng.normal(0, 2, 4) + 1j*rng.normal(0, 2, 4)
    check("interp1-complex",
          f"x=interp1({fmt(x)},{fmt(vc)},{fmt(xq)},'linear');",
          interp1_ref(x, vc, xq, "linear", None).reshape(1, -1))
    vn = np.array([0., np.nan, 2, 3])
    check("interp1-nanv", f"x=interp1({fmt(x)},{fmt(vn)},[0 0.5 1 2 4]);",
          interp1_ref(x, vn, np.array([0., .5, 1, 2, 4]), "linear", None).reshape(1, -1))
    check("interp1-xqcol", f"x=interp1({fmt(x)},{fmt(Y[:,0])},[0.5;3]);",
          interp1_ref(x, Y[:, 0], np.array([0.5, 3.0]), "linear", None).reshape(2, 1))
    check("interp1-vonly", f"x=interp1({fmt(Y[:,0])},[1.5 2.5 9]);",
          interp1_ref(np.arange(1., 5), Y[:, 0], np.array([1.5, 2.5, 9.]), "linear", None).reshape(1, -1))
    # exact knots / ties
    check("interp1-ties", "x=interp1([0 2 4],[0 20 40],[1 3],'nearest');",
          np.array([[20., 40.]]))
    check("interp1-nextprev", "x=interp1([0 2 4],[0 20 40],[0 2 4],'next');",
          np.array([[0., 20., 40.]]))
    check("interp1-nextprev", "x=interp1([0 2 4],[0 20 40],[0 2 4],'previous');",
          np.array([[0., 20., 40.]]))
    # ---------- interp2 ----------
    gx = np.array([0., 1, 2, 3]); gy = np.array([0., 2, 3])
    V = rng.normal(0, 3, (3, 4))
    qx = rng.uniform(-0.5, 3.5, (2, 5)); qy = rng.uniform(-0.5, 3.5, (2, 5))
    for method in ["linear", "nearest"]:
        f = RegularGridInterpolator((gy, gx), V, method=method,
                                    bounds_error=False, fill_value=np.nan)
        ref = f(np.stack([qy, qx], -1))
        # nearest tie -> larger: scipy rounds half to even index? avoid ties (random)
        check(f"interp2-{method}",
              f"x=interp2({fmt(gx)},{fmt(gy)},{fmt(V)},{fmt(qx)},{fmt(qy)},'{method}');", ref)
    # spline tensor: separable not-a-knot via CubicSpline axis fits
    def tensor_spline(gx, gy, V, qx, qy):
        # fit along x for each row, evaluate; then along y
        tmp = np.array([CubicSpline(gx, V[i], bc_type="not-a-knot",
                                    extrapolate=True)(qx.ravel())
                        for i in range(len(gy))])  # (ny, nq)
        out = np.array([CubicSpline(gy, tmp[:, j], bc_type="not-a-knot",
                                    extrapolate=True)(qy.ravel()[j])
                        for j in range(qx.size)])
        return out.reshape(qx.shape)
    check("interp2-spline",
          f"x=interp2({fmt(gx)},{fmt(gy)},{fmt(V)},{fmt(qx)},{fmt(qy)},'spline');",
          tensor_spline(gx, gy, V, qx, qy))
    check("interp2-extrapval",
          f"x=interp2({fmt(gx)},{fmt(gy)},{fmt(V)},5,1,'linear',-7);",
          np.array([[-7.]]))
    check("interp2-refine", f"x=interp2({fmt(V)},1);",
          RegularGridInterpolator((np.arange(1, 6, 2.0), np.arange(1, 8, 2.0)),
                                  V, bounds_error=False)(
              np.stack(np.meshgrid(np.arange(1, 6), np.arange(1, 8),
                                   indexing="ij"), -1)))
    Xg, Yg = np.meshgrid(gx, gy)
    check("interp2-meshgrid",
          f"x=interp2({fmt(Xg)},{fmt(Yg)},{fmt(V)},0.5,1);",
          RegularGridInterpolator((gy, gx), V)([[1, 0.5]]).reshape(1, 1))
    check("interp2-nanknot", "x=interp2([0 1],[0 1],[1 NaN;3 4],0,0);",
          np.array([[1.]]))
    # ---------- interp3 / interpn ----------
    gz = np.array([0., 1, 2])
    V3 = rng.normal(0, 2, (3, 4, 3))  # [y x z]
    q = [rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 2)]
    f3 = RegularGridInterpolator((gy, gx, gz), V3, bounds_error=False,
                                 fill_value=np.nan)
    check("interp3-linear",
          f"V=zeros(3,4,3); x=interp3({fmt(gx)},{fmt(gy)},{fmt(gz)},"
          f"cat(3,{fmt(V3[:,:,0])},{fmt(V3[:,:,1])},{fmt(V3[:,:,2])}),"
          f"{q[0]},{q[1]},{q[2]});",
          f3([[q[1], q[0], q[2]]]).reshape(1, 1))
    # interpn ndgrid format: V size [len(x1) len(x2)]
    Vn = rng.normal(0, 2, (4, 3))
    fn = RegularGridInterpolator((gx, gy), Vn, bounds_error=False,
                                 fill_value=np.nan)
    check("interpn-linear",
          f"x=interpn({fmt(gx)},{fmt(gy)},{fmt(Vn)},{q[0]},{q[1]});",
          fn([[q[0], q[1]]]).reshape(1, 1))
    check("interpn-pchip-out", "x=interpn([0 1 2 3],[0 1 4 9],3.5,'pchip');",
          np.array([[np.nan]]))
    check("interpn-spline-out", "x=interpn([0 1 2 3],[0 1 4 9],3.5,'spline');",
          np.array([[12.25]]))
    # ---------- spline/pchip/makima pp, ppval, mkpp/unmkpp ----------
    xs = np.array([0., 1, 2, 4]); ys = rng.normal(0, 3, 4)
    xq2 = np.array([-1., 0.5, 3, 5])
    cs = CubicSpline(xs, ys, bc_type="not-a-knot", extrapolate=True)
    check("spline-ppval", f"x=spline({fmt(xs)},{fmt(ys)},{fmt(xq2)});",
          cs(xq2).reshape(1, -1))
    check("spline-coefs", f"pp=spline({fmt(xs)},{fmt(ys)}); x=pp.coefs;",
          cs.c.T)
    csc = CubicSpline(xs, ys, bc_type=((1, 0.5), (1, -1.0)), extrapolate=True)
    ycl = np.concatenate([[0.5], ys, [-1.0]])
    check("spline-clamped", f"x=spline({fmt(xs)},{fmt(ycl)},{fmt(xq2)});",
          csc(xq2).reshape(1, -1))
    pc = PchipInterpolator(xs, ys, extrapolate=True)
    check("pchip-ppval", f"x=pchip({fmt(xs)},{fmt(ys)},{fmt(xq2)});",
          pc(xq2).reshape(1, -1))
    check("pchip-coefs", f"pp=pchip({fmt(xs)},{fmt(ys)}); x=pp.coefs;", pc.c.T)
    check("makima-ppval", f"x=makima({fmt(xs)},{fmt(ys)},{fmt(xq2)});",
          makima_ref(xs, ys, xq2).reshape(1, -1))
    # mkpp / unmkpp / ppval extrapolates polynomial
    br = np.array([0., 1, 2]); cf = rng.normal(0, 2, (2, 3))
    ref = np.array([np.polyval(cf[0], 0.5), np.polyval(cf[1], 0.5),
                    np.polyval(cf[1], 2.0)])  # xq 0.5,1.5,3 -> dx .5,.5,1? 3-1=2
    check("mkpp-ppval", f"x=ppval(mkpp({fmt(br)},{fmt(cf)}),[0.5 1.5 3]);",
          ref.reshape(1, -1))
    check("unmkpp", f"[b,c,l,k,d]=unmkpp(mkpp({fmt(br)},{fmt(cf)})); x=[l k d];",
          np.array([[2., 3., 1.]]))
    check("unmkpp-coefs", f"[b,c]=unmkpp(mkpp({fmt(br)},{fmt(cf)})); x=c;", cf)
    # ppval matrix-y spline (dim)
    Ym = rng.normal(0, 2, (4, 2))
    refm = np.column_stack([CubicSpline(xs, Ym[:, j], bc_type="not-a-knot",
                                        extrapolate=True)(xq2) for j in range(2)])
    # MATLAB spline matrix y: rows? y(i,:)?? spline(x,Y) Y columns? documented:
    # if y is matrix, each row?? -- use interp1-like column form via ppval shape
    check("spline-matrixY", f"x=spline({fmt(xs)},{fmt(Ym.T)},{fmt(xq2)});", refm.T)
    # fnder
    check("fnder", f"x=ppval(fnder(spline({fmt(xs)},{fmt(ys)})),{fmt(xq2)});",
          cs.derivative()(xq2).reshape(1, -1))
    # ---------- griddata ----------
    pts = rng.uniform(0, 4, (14, 2)); vals = 1 + 2*pts[:, 0] - pts[:, 1]
    qpts = rng.uniform(0.5, 3.5, (2, 4))
    qx2 = qpts[0]; qy2 = qpts[1]
    for method, ref_f in [("linear", LinearNDInterpolator(pts, vals)),
                          ("nearest", NearestNDInterpolator(pts, vals)),
                          ("natural", None)]:
        if ref_f is not None:
            ref = ref_f(qx2, qy2)
        else:
            ref = 1 + 2*qx2 - qy2  # natural reproduces linear inside hull
            # only where inside convex hull
            inside = ~np.isnan(LinearNDInterpolator(pts, vals)(qx2, qy2))
            ref = np.where(inside, ref, np.nan)
        check(f"griddata-{method}",
              f"x=griddata({fmt(pts[:,0])},{fmt(pts[:,1])},{fmt(vals)},"
              f"{fmt(qx2)},{fmt(qy2)},'{method}');", ref.reshape(1, -1))
    check("griddata-outside",
          f"x=griddata({fmt(pts[:,0])},{fmt(pts[:,1])},{fmt(vals)},10,10,'linear');",
          np.array([[np.nan]]))
    pts3 = rng.uniform(0, 3, (16, 3)); vals3 = 1 + pts3.sum(1)
    q3 = np.array([1., 1, 1])
    ref3 = LinearNDInterpolator(pts3, vals3)(q3)
    check("griddata-3d",
          f"x=griddata({fmt(pts3[:,0])},{fmt(pts3[:,1])},{fmt(pts3[:,2])},"
          f"{fmt(vals3)},1,1,1,'linear');", np.asarray(ref3).reshape(1, 1))
    # ---------- gridded / scattered ----------
    fext = RegularGridInterpolator((gy, gx), V, bounds_error=False,
                                   fill_value=None)
    check("gridded-2d",
          f"F=griddedInterpolant({fmt(gx)},{fmt(gy)},{fmt(V)}); x=F({fmt(qx)},{fmt(qy)});",
          fext(np.stack([qy, qx], -1)))
    check("gridded-none",
          f"F=griddedInterpolant({fmt(gx)},{fmt(gy)},{fmt(V)},'linear','none'); x=F(5,1);",
          np.array([[np.nan]]))
    check("gridded-nearest-extrap",
          f"F=griddedInterpolant({fmt(gx)},{fmt(gy)},{fmt(V)},'linear','nearest'); x=F(5,0);",
          np.array([[V[0, -1]]]))
    check("gridded-clip",
          f"F=griddedInterpolant({fmt(gx)},{fmt(gy)},{fmt(V)},'linear','clip'); x=F(5,0);",
          np.array([[V[0, -1]]]))
    # documented 1-D and 3-D gridded forms (core defect probe)
    check("gridded-1d", "F=griddedInterpolant([0 1 2],[0 1 4]); x=F(0.5);",
          np.array([[0.5]]))
    check("gridded-1d-spline",
          "F=griddedInterpolant([0 1 2 3],[0 1 4 9],'spline'); x=F(3.5);",
          np.array([[12.25]]))
    check("gridded-3d",
          "F=griddedInterpolant({[0 1],[0 1],[0 1]},cat(3,[1 2;3 4],[5 6;7 8])); x=F(0.5,0.5,0.5);",
          np.array([[4.5]]))
    check("gridded-Vonly", "F=griddedInterpolant([1 2;3 4]); x=F(1.5,1.5);",
          np.array([[2.5]]))
    check("scattered-2d",
          f"F=scatteredInterpolant({fmt(pts[:,0])},{fmt(pts[:,1])},{fmt(vals)}); x=F({fmt(qx2)},{fmt(qy2)});",
          (1 + 2*qx2 - qy2).reshape(1, -1))
    check("scattered-none",
          f"F=scatteredInterpolant({fmt(pts[:,0])},{fmt(pts[:,1])},{fmt(vals)},'linear','none'); x=F(10,10);",
          np.array([[np.nan]]))
    check("scattered-3d",
          f"F=scatteredInterpolant({fmt(pts3[:,0])},{fmt(pts3[:,1])},{fmt(pts3[:,2])},{fmt(vals3)}); x=F(1,1,1);",
          np.asarray(ref3).reshape(1, 1))
    # ---------- interpft ----------
    sig = rng.normal(0, 2, 8)
    check("interpft-up", f"x=interpft({fmt(sig)},16);",
          interpft_ref(sig, 16).real.reshape(1, -1))
    check("interpft-down", f"x=interpft({fmt(sig)},5);",
          interpft_ref(sig, 5).real.reshape(1, -1))
    check("interpft-down-even", f"x=interpft({fmt(sig)},4);",
          interpft_ref(sig, 4).real.reshape(1, -1))
    sigc = sig + 1j*rng.normal(0, 2, 8)
    check("interpft-complex", f"x=interpft({fmt(sigc)},12);",
          interpft_ref(sigc, 12).reshape(1, -1))
    M = rng.normal(0, 2, (4, 3))
    check("interpft-dim1", f"x=interpft({fmt(M)},8,1);",
          interpft_ref(M, 8, dim=0).real)
    check("interpft-dim2", f"x=interpft({fmt(M)},6,2);",
          interpft_ref(M, 6, dim=1).real)
    check("interpft-col", f"x=interpft({fmt(sig.reshape(-1,1))},16);",
          interpft_ref(sig, 16).real.reshape(-1, 1))
    check("interpft-identity", f"x=interpft({fmt(sig)},8);", sig.reshape(1, -1))
    # ---------- errors ----------
    for src in ["x=interp1([0 1 1],[0 1 2],0.5);",
                "x=interp1([0 NaN 2],[0 1 2],0.5);",
                "x=interp1([0 1 2],[0 1],0.5);",
                "x=interp1([0 1 2],[0 1 2],0.5,'bogus');",
                "x=interp2([0 1],[0 1],[1 2 3;4 5 6],0.5,0.5);",
                "x=spline([0 1 1],[0 1 2],0.5);",
                "x=pchip([0 2 1],[0 1 2],0.5);",
                "x=mkpp([0 0 1],[1 1;1 1]);",
                "x=griddata([0 1],[0 1],[1 2],0.5,0.5,'bogus');",
                "x=interpft([1 2 3],0);",
                "x=interpft([1 2 3],2.5);",
                "x=interp1([0 1],'ab',0.5);"]:
        check_err("errors", src)

tot_m = sum(v[0] for v in stats.values()); tot = sum(v[1] for v in stats.values())
for sec in sorted(stats):
    m, t = stats[sec]
    print(f"{sec:24s} {m:5d}/{t}")
    if m and sec in examples:
        print("   ex:", examples[sec][:300])
print(f"TOTAL {tot_m}/{tot}")
