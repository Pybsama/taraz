#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 306 Lane-2 fuzz: numerical integration + ODE family vs
SciPy/NumPy adapted to the documented MathWorks contract.

Adaptations / tolerance choices (documented contract):
- trapz/cumtrapz: first non-singleton dimension by default,
  X coordinates (row or column) or unit spacing, dim may exceed
  ndims (length-1 dimension, integral zero); tight tol 1e-10.
- integral/integral2/integral3/quad2d/dblquad/triplequad:
  adaptive quadrature vs analytic values; default options
  judged at 2e-6 relative (documented default RelTol 1e-6),
  explicit tight AbsTol/RelTol judged at 1e-9 relative, so an
  ignored tolerance option is a clear violation, solver noise
  is not.  Waypoints may be complex (contour integration).
  ArrayValued integrand returns a matrix per point.
- quad/quadl/quadv (legacy, not recommended): q = quad(fun,
  a, b, tol, trace, p1, ...) with tol=[] the default and
  [q, fcnt] the documented second output; quadl the same
  signature (adaptive Lobatto); quadv vector-valued integrand
  returning a column per point.  quadgk: [q, err], AbsTol/
  RelTol/Waypoints/MaxIntervalCount options, infinite limits.
  dblquad/triplequad: fun(x,y)/fun(x,y,z), x vector, other
  arguments scalar, optional tol and method ('quad'/'quadl').
- ODE solvers ode45/ode23/ode113/ode78/ode89/ode15s/ode23s/
  ode23t/ode23tb/ode15i vs analytic solutions at requested
  tspan points: default tolerances judged at 5e-3 relative
  (documented RelTol 1e-3), explicit RelTol 1e-10/AbsTol
  1e-12 judged at 1e-7 relative.  [t,y] orientation: t column,
  y rows per time; sol struct x/y/yp/solver (+xe/ye/ie with
  Events); deval(sol,x[,idx]) and [y,yp]=deval; odextend.
  Events: value/isterminal/direction, direction 0 both ways,
  an event zero at t0 is not reported there.
- odeset/odeget: every documented field round-trips, names
  case-insensitive, odeset(old,new) and odeset(old,'Name',v)
  merge, odeget(o,'name',default) uses default when unset.
Element counting: shape error / error-instead-of-value counts
all reference elements; invalid-input case counts 1 and must
raise mr.EvalError (raw Python leak = mismatch); string and
property results count 1.  NaN/Inf compared componentwise
where the definition is unambiguous (trapz family).
"""
import sys
import numpy as np
import mr

SEEDS = [306306, 2718, 42]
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
    return "[" + ";".join(" ".join(fmt(v) for v in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env["x"]


def _comp_ok(g, r, tol):
    if np.isnan(r):
        return np.isnan(g)
    if np.isinf(r):
        return g == r
    return np.isfinite(g) and abs(g - r) <= tol * max(1.0, abs(r))


def check(sec, src, ref, tol=1e-8):
    ref = np.asarray(ref, dtype=complex)
    st = stats.setdefault(sec, [0, 0])
    st[1] += max(ref.size, 1)
    try:
        got = np.asarray(run(src), dtype=complex)
    except Exception as e:
        st[0] += max(ref.size, 1)
        examples.setdefault(
            sec, f"{src} -> {type(e).__name__}: {e} refshape={ref.shape}")
        return
    if got.shape != ref.shape:
        if got.size == ref.size == 1:
            got = got.reshape(ref.shape)
        else:
            st[0] += max(ref.size, 1)
            examples.setdefault(
                sec, f"{src} shape {got.shape} ref {ref.shape}")
            return
    bad = sum(0 if ((np.isnan(r.real) and np.isnan(g.real))
                    or (np.isnan(r.imag) and np.isnan(g.imag))
                    or (_comp_ok(g.real, r.real, tol)
                        and _comp_ok(g.imag, r.imag, tol))) else 1
              for g, r in zip(got.ravel(), ref.ravel()))
    st[0] += bad
    if bad:
        examples.setdefault(sec, f"{src} got={got} ref={ref}")


def check_err(sec, src):
    st = stats.setdefault(sec, [0, 0])
    st[1] += 1
    try:
        run(src)
        st[0] += 1
        examples.setdefault(sec, f"{src} -> no error")
    except mr.EvalError:
        pass
    except Exception as e:
        st[0] += 1
        examples.setdefault(
            sec, f"{src} -> raw leak {type(e).__name__}: {e}")


def check_str(sec, src, ref):
    st = stats.setdefault(sec, [0, 0])
    st[1] += 1
    try:
        got = run(src)
    except Exception as e:
        st[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if got != ref:
        st[0] += 1
        examples.setdefault(sec, f"{src} got={got!r} ref={ref!r}")


def check_pred(sec, src, pred, what):
    """One-element property check (err estimate, fcnt, MaxStep)."""
    st = stats.setdefault(sec, [0, 0])
    st[1] += 1
    try:
        got = float(np.asarray(run(src), dtype=float).ravel()[0])
    except Exception as e:
        st[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if not pred(got):
        st[0] += 1
        examples.setdefault(sec, f"{src} got={got} want {what}")


def trapz_ref(x, y, axis):
    return np.trapz(y, x, axis=axis)


def cumtrapz_ref(x, y, axis):
    from scipy.integrate import cumulative_trapezoid
    return cumulative_trapezoid(y, x, axis=axis, initial=0)


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---- trapz / cumtrapz (tight) ----
    for n in (2, 3, 7, 12):
        y = rng.normal(size=n)
        x = np.sort(rng.uniform(-2, 3, size=n))
        check("trapz_vec", f"x=trapz({fmt(x)},{fmt(y)});",
              [[trapz_ref(x, y, 0)]], 1e-10)
        check("trapz_vec", f"x=trapz({fmt(y)});",
              [[trapz_ref(None, y, 0)]], 1e-10)
        check("trapz_vec", f"x=trapz({fmt(y.reshape(-1,1))});",
              [[trapz_ref(None, y, 0)]], 1e-10)
        check("cumtrapz_vec", f"x=cumtrapz({fmt(x)},{fmt(y)});",
              [cumtrapz_ref(x, y, 0)], 1e-10)
        check("cumtrapz_vec", f"x=cumtrapz({fmt(y.reshape(-1,1))});",
              cumtrapz_ref(None, y, 0).reshape(-1, 1), 1e-10)
        yc = y + 1j * rng.normal(size=n)
        check("trapz_vec", f"x=trapz({fmt(x)},{fmt(yc)});",
              [[trapz_ref(x, yc, 0)]], 1e-10)
    for shape in ((3, 4), (5, 2), (1, 6), (6, 1)):
        y = rng.normal(size=shape)
        check("trapz_mat", f"x=trapz({fmt(y)});",
              trapz_ref(None, y, 0 if shape[0] > 1 else 1)
              .reshape(1, -1) if shape[0] > 1 else
              [[trapz_ref(None, y[0], 0)]], 1e-10)
        check("trapz_mat", f"x=trapz({fmt(y)},1);",
              trapz_ref(None, y, 0).reshape(1, -1), 1e-10)
        check("trapz_mat", f"x=trapz({fmt(y)},2);",
              trapz_ref(None, y, 1).reshape(-1, 1), 1e-10)
        check("cumtrapz_mat", f"x=cumtrapz({fmt(y)});",
              cumtrapz_ref(None, y, 0 if shape[0] > 1 else 1),
              1e-10)
        check("cumtrapz_mat", f"x=cumtrapz({fmt(y)},2);",
              cumtrapz_ref(None, y, 1), 1e-10)
        xx = np.sort(rng.uniform(0, 2, size=shape[0]))
        if shape[0] > 1:
            check("trapz_mat",
                  f"x=trapz({fmt(xx.reshape(-1,1))},{fmt(y)});",
                  trapz_ref(xx, y, 0).reshape(1, -1), 1e-10)
        check("cumtrapz_mat",
              f"x=cumtrapz({fmt(xx)},{fmt(y)},1);",
              cumtrapz_ref(xx, y, 0), 1e-10)
    y = rng.normal(size=(3, 4))
    check("trapz_edge", f"x=trapz({fmt(y)},3);", np.zeros((3, 4)), 1e-10)
    check("trapz_edge", "x=trapz(5);", [[0]], 1e-10)
    check("trapz_edge", "x=trapz([]);", [[0]], 1e-10)
    check("trapz_edge", "x=cumtrapz(5);", [[0]], 1e-10)
    check("trapz_edge", "x=trapz([0 2 1],[0 4 1]);", [[1.5]], 1e-10)
    check("trapz_edge", "x=trapz([0 1 2],[0 nan 4]);", [[np.nan]], 1e-10)
    check("trapz_edge", "x=trapz([0 1],[inf 1]);", [[np.inf]], 1e-10)
    check("trapz_edge", "x=cumtrapz([0 1 2],[0 nan 4]);",
          [[0, np.nan, np.nan]], 1e-10)

    # ---- integral (analytic) ----
    k = float(rng.uniform(0.5, 3))
    a = float(rng.uniform(-1, 0))
    b = float(rng.uniform(1, 2))
    cases = [
        (f"@ (x) x.^2", 0, 1, 1 / 3),
        (f"@(x) sin({k!r}*x)", 0, np.pi, (1 - np.cos(k * np.pi)) / k),
        (f"@(x) exp({a!r}*x)", 0, b, (np.exp(a * b) - 1) / a),
        ("@(x) 1./(1+x.^2)", 0, 1, np.pi / 4),
        ("@(x) sqrt(x)", 0, 4, 16 / 3),
        ("@(x) 1./sqrt(x)", 0, 1, 2.0),
        ("@(x) exp(-x.^2)", -np.inf, np.inf, np.sqrt(np.pi)),
        ("@(x) exp(-x)", 0, np.inf, 1.0),
        ("@(x) x", 1, 0, -0.5),
        ("@(x) abs(x-0.5)", 0, 1, 0.25),
        ("@(x) sin(50*x)", 0, 1, (1 - np.cos(50)) / 50),
        ("@(x) 1./(1+100*(x-0.3).^2)", 0, 1,
         (np.arctan(7) + np.arctan(3)) / 10),
        ("@(x) x.*exp(1i*x)", 0, 1,
         np.exp(1j) * (1 - 1j) - 1),  # integral x e^{ix}
        ("@(x) log(x)", 0, 1, -1.0),
    ]
    # fix the x*exp(ix) analytic: [e^{ix}(x/i + 1)]... use scipy
    from scipy.integrate import quad as sp_quad
    cases[12] = ("@(x) x.*exp(1i*x)", 0, 1,
                 sp_quad(lambda t: t * np.cos(t), 0, 1)[0]
                 + 1j * sp_quad(lambda t: t * np.sin(t), 0, 1)[0])
    for fun, lo, hi, ref in cases:
        los = "-inf" if lo == -np.inf else repr(float(lo))
        his = "inf" if hi == np.inf else repr(float(hi))
        check("integral", f"x=integral({fun},{los},{his});",
              [[ref]], 2e-6)
        check("integral_tight",
              f"x=integral({fun},{los},{his},'AbsTol',1e-12,"
              f"'RelTol',1e-10);", [[ref]], 1e-9)
    check("integral", "x=integral(@(x) abs(x-0.5),0,1,"
          "'Waypoints',0.5);", [[0.25]], 2e-6)
    check("integral", "x=integral(@(x) [x; x.^2; sin(x)],0,1,"
          "'ArrayValued',true);",
          [[0.5], [1 / 3], [1 - np.cos(1)]], 2e-6)
    check("integral", "x=integral(@(x) ones(size(x)),0,2);",
          [[2]], 2e-6)
    # complex waypoints: contour 1 -> i -> -1 of 1/z is i*pi
    check("integral_waypoints_complex",
          "x=integral(@(x) 1./x,1,-1,'Waypoints',1i);",
          [[1j * np.pi]], 2e-6)
    check("integral_waypoints_complex",
          "x=integral(@(x) 1./x,1,-1,'Waypoints',-1i);",
          [[-1j * np.pi]], 2e-6)
    check("integral_waypoints_complex",
          "x=integral(@(x) exp(x),0,1,'Waypoints',0.5+0.5i);",
          [[np.e - 1]], 2e-6)

    # ---- integral2 / integral3 / quad2d / dblquad ----
    check("integral2", "x=integral2(@(x,y) x.*y,0,1,0,1);",
          [[0.25]], 2e-6)
    check("integral2", "x=integral2(@(x,y) x.*y,0,1,0,@(x) x);",
          [[0.125]], 2e-6)
    check("integral2", "x=integral2(@(x,y) sin(x+y),0,pi,0,pi);",
          [[0]], 2e-6)
    check("integral2", "x=integral2(@(x,y) exp(x+y),0,1,0,1);",
          [[(np.e - 1) ** 2]], 2e-6)
    check("integral2", "x=integral2(@(x,y) x.*y,1,0,0,1);",
          [[-0.25]], 2e-6)
    check("integral2", "x=integral2(@(x,y) x.*y,0,1,0,1,"
          "'Method','tiled');", [[0.25]], 2e-6)
    check("integral2", "x=integral2(@(x,y) x.*y,0,1,0,1,"
          "'Method','iterated','AbsTol',1e-12,'RelTol',1e-10);",
          [[0.25]], 1e-9)
    # singular corner: int int (x+y)^-1/2 = (4/3)(2^1.5 - 2)
    check("integral2_singular",
          "x=integral2(@(x,y) 1./sqrt(x+y),0,1,0,1);",
          [[(4 / 3) * (2 ** 1.5 - 2)]], 2e-6)
    check("integral2_singular",
          "x=integral2(@(x,y) 1./sqrt(x.^2+y.^2),0,1,0,1);",
          [[2 * np.arcsinh(1)]], 2e-6)
    check("integral3", "x=integral3(@(x,y,z) x.*y.*z,0,1,0,1,0,1);",
          [[0.125]], 2e-6)
    check("integral3",
          "x=integral3(@(x,y,z) x.*y.*z,0,1,0,@(x)x,0,@(x,y)1);",
          [[0.0625]], 2e-6)
    check("quad2d", "x=quad2d(@(x,y) x.*y,0,1,0,1);", [[0.25]], 2e-6)
    check("quad2d", "x=quad2d(@(x,y) x.*y,0,1,0,@(x)x);",
          [[0.125]], 2e-6)
    check("quad2d_err", "[q,e]=quad2d(@(x,y) x.*y,0,1,0,1); x=e;",
          [[0]], 1e-6)
    check_pred("quad2d_err",
               "[q,e]=quad2d(@(x,y) sin(x+y),0,1,0,1); x=e;",
               lambda v: 0 <= v < 1e-4, "0<=err<1e-4")
    check("dblquad", "x=dblquad(@(x,y) x.*y,0,1,0,1);", [[0.25]], 2e-6)
    check("dblquad", "x=dblquad(@(x,y) x.*y,0,1,0,1,1e-12);",
          [[0.25]], 1e-9)
    check("dblquad", "x=dblquad(@(x,y) x.*y,0,1,0,1,1e-10,'quadl');",
          [[0.25]], 1e-9)
    check("triplequad",
          "x=triplequad(@(x,y,z) x.*y.*z,0,1,0,1,0,1);",
          [[0.125]], 2e-6)
    check("triplequad",
          "x=triplequad(@(x,y,z) exp(x+y+z),0,1,0,1,0,1,1e-10);",
          [[(np.e - 1) ** 3]], 1e-9)
    check("triplequad",
          "x=triplequad(@(x,y,z) x.*y.*z,0,1,0,1,0,1,[],'quadl');",
          [[0.125]], 2e-6)

    # ---- quad / quadl / quadv / quadgk ----
    for name in ("quad", "quadl", "quadgk"):
        check(name, f"x={name}(@(x) x.^2,0,1);", [[1 / 3]], 2e-6)
        check(name, f"x={name}(@(x) sin(x),0,pi);", [[2]], 2e-6)
        check(name, f"x={name}(@(x) exp(-x.^2),0,1);",
              [[sp_quad(lambda t: np.exp(-t * t), 0, 1)[0]]], 2e-6)
    check("quad", "x=quad(@(x) x.^2,0,1,1e-12);", [[1 / 3]], 1e-10)
    check("quad_legacy_sig", "x=quad(@(x) x.^2,0,1,[],0);",
          [[1 / 3]], 2e-6)
    check("quad_legacy_sig", "x=quad(@(x,p) p*x.^2,0,1,1e-10,0,3);",
          [[1.0]], 1e-9)
    check_pred("quad_legacy_sig",
               "[q,fc]=quad(@(x) sin(x),0,pi); x=fc;",
               lambda v: v >= 3 and v == int(v), "fcnt>=3 integer")
    check("quadl_legacy_sig", "x=quadl(@(x) x.^2,0,1,[],0);",
          [[1 / 3]], 2e-6)
    check("quadl_legacy_sig", "x=quadl(@(x,p) p*x.^2,0,1,1e-10,0,3);",
          [[1.0]], 1e-9)
    check_pred("quadl_legacy_sig",
               "[q,fc]=quadl(@(x) sin(x),0,pi); x=fc;",
               lambda v: v >= 3 and v == int(v), "fcnt>=3 integer")
    check("quadl", "x=quadl(@(x) 1./sqrt(x),0,1);", [[2]], 2e-6)
    check("quadv", "x=quadv(@(x) [x; x.^2],0,1);",
          [[0.5], [1 / 3]], 2e-6)
    check("quadv", "x=quadv(@(x) [sin(x); cos(x)],0,pi/2,1e-10);",
          [[1], [1]], 1e-9)
    check("quadgk", "x=quadgk(@(x) 1./sqrt(x),0,1);", [[2]], 2e-6)
    check("quadgk", "x=quadgk(@(x) exp(-x),0,inf);", [[1]], 2e-6)
    check("quadgk", "x=quadgk(@(x) abs(x-0.5),0,1,'Waypoints',0.5);",
          [[0.25]], 2e-6)
    check("quadgk", "x=quadgk(@(x) x.^2,0,1,'AbsTol',1e-13,"
          "'RelTol',1e-12,'MaxIntervalCount',100);", [[1 / 3]], 1e-10)
    check_pred("quadgk_err", "[q,e]=quadgk(@(x) sin(x),0,pi); x=e;",
               lambda v: 0 <= v < 1e-6, "0<=err<1e-6")

    # ---- ODE values at requested points ----
    solvers = ["ode45", "ode23", "ode113", "ode78", "ode89",
               "ode15s", "ode23s", "ode23t", "ode23tb"]
    ts = np.linspace(0, 1, 5)
    for s in solvers:
        check(f"ode_values_{s}",
              f"[t,y]={s}(@(t,y) -y,{fmt(ts)},1); x=y';",
              [np.exp(-ts)], 5e-3)
        check(f"ode_values_{s}",
              f"[t,y]={s}(@(t,y) -y,{fmt(ts)},1,"
              f"odeset('RelTol',1e-10,'AbsTol',1e-12)); x=y';",
              [np.exp(-ts)], 1e-7)
        check(f"ode_values_{s}",
              f"[t,y]={s}(@(t,y) [y(2);-y(1)],[0 pi/2 pi],[0;1]);"
              f" x=y(end,:);", [[0, -1]], 5e-3)
        check(f"ode_values_{s}",
              f"[t,y]={s}(@(t,y) -y,[1 0.5 0],exp(-1)); x=y';",
              [np.exp(-np.array([1, 0.5, 0]))], 5e-3)
    check("ode15i", "[t,y]=ode15i(@(t,y,yp) yp+y,[0 0.5 1],1,-1);"
          " x=y';", [np.exp(-ts[[0, 2, 4]])], 5e-3)
    lam = float(rng.uniform(1, 5))
    for s in ("ode45", "ode15s", "ode23s"):
        check("ode_stiff",
              f"[t,y]={s}(@(t,y) -1000*(y-cos(t))-sin(t),"
              f"[0 1],1); x=y(end);", [[np.cos(1)]], 5e-3)
        check("ode_logistic",
              f"[t,y]={s}(@(t,y) {lam!r}*y.*(1-y),[0 2],0.1,"
              f"odeset('RelTol',1e-10,'AbsTol',1e-12)); x=y(end);",
              [[1 / (1 + 9 * np.exp(-2 * lam))]], 1e-7)
    check("ode_complex",
          "[t,y]=ode45(@(t,y) 1i*y,[0 1],1);"
          " x=[real(y(end)) imag(y(end))];",
          [[np.cos(1), np.sin(1)]], 5e-3)
    check("ode_complex",
          "[t,y]=ode15s(@(t,y) 1i*y,[0 1],1);"
          " x=[real(y(end)) imag(y(end))];",
          [[np.cos(1), np.sin(1)]], 5e-3)
    check("ode_row_y0",
          "[t,y]=ode45(@(t,y) -y,[0 1],[1 2]); x=y(end,:);",
          [[np.exp(-1), 2 * np.exp(-1)]], 5e-3)
    check("ode_mass",
          "[t,y]=ode45(@(t,y) -y,[0 1],1,odeset('Mass',2));"
          " x=y(end);", [[np.exp(-0.5)]], 5e-3)
    check("ode_mass",
          "[t,y]=ode15s(@(t,y) -y,[0 1],1,odeset('Mass',2));"
          " x=y(end);", [[np.exp(-0.5)]], 5e-3)
    check("ode_nonnegative",
          "[t,y]=ode45(@(t,y) -1,[0 1],0.5,"
          "odeset('NonNegative',1)); x=y(end);", [[0]], 5e-3)
    check("ode_extra_args",
          "[t,y]=ode45(@(t,y,p) -p*y,[0 1],1,[],2); x=y(end);",
          [[np.exp(-2)]], 5e-3)
    check_pred("ode_maxstep",
               "[t,y]=ode45(@(t,y) -y,[0 1],1,"
               "odeset('MaxStep',0.05,'Refine',1));"
               " x=max(diff(t));",
               lambda v: v <= 0.05 + 1e-12, "max step<=0.05")
    check("ode_tspan_shape",
          "[t,y]=ode45(@(t,y) -y,linspace(0,1,7),1);"
          " x=[size(t) size(y)];", [[7, 1, 7, 1]], 1e-10)

    # ---- sol / deval / odextend / events ----
    check("deval",
          "sol=ode45(@(t,y)-y,[0 1],1,"
          "odeset('RelTol',1e-10,'AbsTol',1e-12));"
          " x=deval(sol,[0 0.5 1]);",
          [[1, np.exp(-0.5), np.exp(-1)]], 1e-7)
    check("deval",
          "sol=ode45(@(t,y)[y(2);-y(1)],[0 1],[0;1],"
          "odeset('RelTol',1e-10,'AbsTol',1e-12));"
          " x=deval(sol,0.5,2);", [[np.cos(0.5)]], 1e-7)
    check("deval",
          "sol=ode45(@(t,y)-y,[0 1],1,"
          "odeset('RelTol',1e-10,'AbsTol',1e-12));"
          " [y,yp]=deval(sol,0.5); x=[y yp];",
          [[np.exp(-0.5), -np.exp(-0.5)]], 1e-7)
    check_str("sol_fields",
              "sol=ode45(@(t,y)-y,[0 1],1); x=sol.solver;", "ode45")
    check("odextend",
          "sol=ode45(@(t,y)-y,[0 1],1);"
          " sol2=odextend(sol,@(t,y)-y,2); x=deval(sol2,2);",
          [[np.exp(-2)]], 5e-3)
    ev = ("function [v,ist,dir]=ev(t,y); v=y-0.5; ist=1; dir=-1; end; ")
    check("ode_events",
          ev + "[t,y,te,ye,ie]=ode45(@(t,y)-y,[0 5],1,"
          "odeset('Events',@ev)); x=[te ye ie t(end)];",
          [[np.log(2), 0.5, 1, np.log(2)]], 5e-3)
    check("ode_events",
          ev + "sol=ode45(@(t,y)-y,[0 5],1,odeset('Events',@ev));"
          " x=[sol.xe sol.ye sol.ie];",
          [[np.log(2), 0.5, 1]], 5e-3)
    ev2 = ("function [v,ist,dir]=ev(t,y); v=y(1); ist=0; dir=0; end; ")
    check("ode_events",
          ev2 + "[t,y,te,ye,ie]=ode45(@(t,y)[y(2);-y(1)],[0 7],"
          "[0;1],odeset('Events',@ev)); x=te';",
          [[np.pi, 2 * np.pi]], 5e-3)

    # ---- odeset / odeget ----
    fields = [("RelTol", "1e-9", 1e-9), ("AbsTol", "1e-11", 1e-11),
              ("MaxStep", "0.1", 0.1), ("InitialStep", "0.01", 0.01),
              ("Refine", "2", 2), ("MaxOrder", "2", 2),
              ("NonNegative", "1", 1), ("NormControl", "'on'", None),
              ("Stats", "'on'", None), ("BDF", "'on'", None),
              ("Vectorized", "'on'", None),
              ("MassSingular", "'yes'", None)]
    for name, lit, ref in fields:
        if ref is not None:
            check("odeset_odeget",
                  f"x=odeget(odeset('{name}',{lit}),'{name}');",
                  [[ref]], 1e-12)
        else:
            check_str("odeset_odeget",
                      f"x=odeget(odeset('{name}',{lit}),'{name}');",
                      lit.strip("'"))
    check("odeset_odeget",
          "o=odeset(odeset('RelTol',1e-6),odeset('AbsTol',1e-9));"
          " x=[odeget(o,'RelTol') odeget(o,'AbsTol')];",
          [[1e-6, 1e-9]], 1e-12)
    check("odeset_odeget",
          "o=odeset(odeset('RelTol',1e-6),'AbsTol',1e-9);"
          " x=[odeget(o,'reltol') odeget(o,'ABSTOL')];",
          [[1e-6, 1e-9]], 1e-12)
    check("odeset_odeget", "x=odeget(odeset(),'RelTol',1e-3);",
          [[1e-3]], 1e-12)
    check("odeset_odeget", "x=isempty(odeget(odeset(),'RelTol'));",
          [[1]], 1e-12)

    # ---- invalid inputs (1 element each, EvalError required) ----
    bad = [
        "x=trapz([0 1],[1 2 3]);",
        "x=trapz([1 2;3 4],0);",
        "x=trapz([1 2;3 4],1.5);",
        "x=trapz('abc');",
        "x=cumtrapz([0 1],[1 2 3]);",
        "x=integral(@(x) x,0,1,'Bogus',1);",
        "x=integral(@(x) x,0,1,'AbsTol',-1);",
        "x=integral(@(x) x,0,1,'RelTol',-1);",
        "x=integral(5,0,1);",
        "x=integral(@(x) x,0);",
        "x=integral2(@(x,y) x.*y,0,1,0,1,'Method','bogus');",
        "x=integral2(@(x,y) x.*y,0,1,0);",
        "x=quad(@(x) x,0);",
        "x=quadgk(@(x) x,0,1,'Bogus',1);",
        "x=quadgk(@(x) x,0,1,'AbsTol',-1);",
        "x=dblquad(@(x,y) x.*y,0,1,0);",
        "[t,y]=ode45(@(t,y)-y,[0 1 0.5],1); x=y(end);",
        "[t,y]=ode45(@(t,y)-y,[0],1); x=y;",
        "[t,y]=ode45(@(t,y)-y,[0 0],1); x=y;",
        "[t,y]=ode45(5,[0 1],1); x=y(end);",
        "x=odeset('Bogus',1);",
        "x=odeget(odeset('RelTol',1e-9),'Bogus');",
        "sol=ode45(@(t,y)-y,[0 1],1); x=deval(sol,0.5,3);",
        "x=quadl(@(x) x,0);",
        "x=triplequad(@(x,y,z) x.*y.*z,0,1,0,1,0);",
        "x=quadv(@(x) [x; x.^2],0);",
    ]
    for src in bad:
        check_err("invalid", src)
    # scalar X is not a coordinate vector (documented: X vector
    # of coordinates, same length as Y along the dimension)
    check_err("trapz_scalar_x", "x=trapz(2,[1 2 3]);")
    check_err("trapz_scalar_x", "x=cumtrapz(2,[1 2 3]);")
    # invalid option values must be rejected somewhere clean
    check_err("odeset_invalid_value",
              "[t,y]=ode45(@(t,y)-y,[0 1],1,"
              "odeset('RelTol','abc')); x=y(end);")

tot_bad = sum(v[0] for v in stats.values())
tot = sum(v[1] for v in stats.values())
for sec in sorted(stats):
    bad, n = stats[sec]
    print(f"{sec:32s} {bad:5d} / {n:5d}"
          + (f"   e.g. {examples[sec]}" if sec in examples else ""))
print(f"{'TOTAL':32s} {tot_bad:5d} / {tot:5d}")
