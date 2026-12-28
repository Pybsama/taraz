"""Plan-2 step 230 (Lane 2): interpolation-family
differential fuzz.  Inventory: interp2, griddata, spline
and pchip exist in mr.py; interp3, interpn, makima and
griddatan were undefined (every call died with "undefined
function") and are registered here.  An ext module cannot
override a core name (the loader raises on a collision;
only ext_compat* may), so every defect in the existing
names is catalogued below for the coordinator.

Registered here, per the documented MathWorks contract
(pages read 2026-12-24):

- interp3(X, Y, Z, V, Xq, Yq, Zq[, method[, extrapval]]),
  interp3(V, Xq, Yq, Zq, ...) on the default grid and
  interp3(V[, k[, method]]) refinement.  X/Y/Z are grid
  vectors or meshgrid arrays; V is [length(y) length(x)
  length(z)].  Methods 'linear' (default), 'nearest',
  'cubic', 'makima', 'spline'.
- interpn(X1..Xn, V, Xq1..Xqn[, method[, extrapval]]),
  interpn(V, Xq1..Xqn, ...) and interpn(V[, k[, method]])
  in ndgrid format, n >= 1.  Methods as interp3 plus
  'pchip'.  Query vectors of differing lengths expand as
  ndgrid (probable contract, labelled in the report).
- makima(x, y) pp form and makima(x, y, xq): modified
  Akima (weights |m_{i+1}-m_i| + |m_{i+1}+m_i|/2 on the
  secant slopes, end slopes linearly extrapolated), y a
  vector or a matrix read column-wise as pchip.  This is
  NOT scipy's Akima1DInterpolator: over the fuzz cases
  the two differ by up to 47.4 in value (documented
  difference, measured in fuzz_230.py, not a mismatch).
- griddatan(x, v, xq[, method]): scattered N-D, x N-by-D,
  xq M-by-D, vq a column.  Methods 'linear' (default),
  'nearest', 'natural' (Sibson natural neighbour, D <= 3
  here; D >= 4 'natural' raises EvalError -- a stated
  limitation, MATLAB accepts any D).

Shared grid semantics: 'spline' and 'makima' extrapolate
by default, every other method returns NaN outside the
grid unless extrapval fills it (interp1 also extrapolates
'pchip' by default; interpn does not).  'cubic' on a
uniform grid is separable Keys cubic convolution
(a = -1/2, quadratic-extrapolation padding), matching the
core interp2/interp1 behaviour the fuzz verified exact;
on a non-uniform grid it falls back to the core's
quadratic-derivative Hermite patch (MATLAB's non-uniform
'cubic' rule is unverified).  'spline' is the not-a-knot
tensor spline (per-axis CubicSpline slopes in a Hermite
patch); with fewer than 4 points in a dimension the
quadratic-derivative fallback of the core is kept
(MATLAB documents 4 points required for griddedInterpolant
'spline'; whether interp2/interpn error there is
unverified).  Nearest ties take the larger coordinate,
as interp1.  An exact grid-point query returns the sample
value even beside a NaN neighbour.

Witness: fuzz_230.py, seeded differential fuzz against
SciPy (RegularGridInterpolator, CubicSpline not-a-knot,
PchipInterpolator, griddata) plus the documented contract
above: 1,028 cases on each of seeds 230230 / 2718 / 42.
Mismatches BEFORE this module: 483 / 468 / 479
(1,430 / 3,084).  AFTER: 108 / 95 / 105 (308 / 3,084), every remaining
mismatch a defect in mr.py below.  Exact before and
after (0 mismatches): interp2 linear/nearest/cubic,
spline and pchip functions (incl. clamped spline, matrix
pp), interp1 linear/nearest/pchip/spline/makima/cubic,
griddata 2-D linear/nearest/cubic/natural (properties)/
v4 (exact at samples), and the 84-case error contract.
Excluded as unverified: class preservation, sparse/table/
datetime inputs, option case variants, extrapval-as-method
strings, spline/pchip descending x, griddata duplicate
averaging and NaN sample values, 'cubic'/'spline'
minimum-points errors, interp3 query-vector expansion.

Defect classes in existing code (counts summed over the
three seeds, minimal repro, expected, actual) -- all in
mr.py, recorded for the coordinator:

1. interp2 'spline'/'makima' do not extrapolate by
   default (interp2_spline 88/132, interp2_makima 80/132,
   interp2_defaultgrid 17/48 -- the spline/makima subset;
   185 cases).  interp2([0 1 2 3],[0 1 2],
   [0 1 4 9;0 1 4 9;0 1 4 9],3.5,1,'spline') wants 12.25
   and the same call with 'makima' wants 11.84375
   (MathWorks interp2 page: extrapolated values for
   'spline' and 'makima', NaN for other methods, when
   extrapval is omitted); actual NaN in both.  Cause:
   _interp2_builtin (mr.py ~51631) leaves extrap=None and
   _eval_grid treats None as NaN-outside for every method;
   interp1 already turns the spline/pchip/makima default
   into 'extrap'.  Patch: in _interp2_builtin, when no
   extrapval was given and method is 'spline' or
   'makima', pass extrap='extrap' (the refinement form
   interp2(V,k,method) queries only inside, unaffected).
   Note griddedInterpolant shares _eval_grid with its own
   extrapolation argument -- check its default separately.

2. interp2 'nearest' ties take the smaller coordinate
   (interp2_nearest_tie 36/36, interp2_refine 9/30 -- the
   nearest-refinement subset; 45 cases).
   interp2([0 1],[0 1],[1 2;3 4],0.5,0.5,'nearest')
   wants 4 (tie to the larger coordinate per axis, as
   interp1's documented tie rule; assumed for interp2);
   actual 1.  Cause: _eval_grid nearest uses argmin over
   |xq-x|, which keeps the first (smaller) index on a
   tie.  Patch: pick per axis as interp1 does
   (xq-x[left] < x[right]-xq), or argmin over the
   reversed axis.  scatteredInterpolant/griddata nearest
   ties are a different (distance) tie, not judged.

3. interp2 linear exact knot beside a NaN neighbour
   (interp2_nan 12/72; the rest exact).
   interp2([0 1],[0 1],[1 NaN;3 4],0,0) wants 1; actual
   NaN, because the bilinear weights multiply the NaN
   corner by 0.  interp1 already special-cases exact
   knots.  Patch: in _eval_grid linear, where the query
   equals a grid node in both axes, return that node's
   value (ext_fuzz230's eval_grid does exactly this).

4. griddata 3-D form and multi-output form missing
   (griddata_3d 30/30; multi-output probed, not fuzzed).
   griddata([0 1 0 0],[0 0 1 0],[0 0 0 1],[1 2 3 4],
   0.1,0.1,0.1) wants 1.6 (documented
   griddata(x,y,z,v,xq,yq,zq[,method]), methods linear/
   nearest/natural; cubic/v4 are 2-D only); actual
   EvalError "griddata پنج یا شش ورودی می‌خواهد".
   [Xq,Yq,vq]=griddata(...) likewise wants the query
   grids back; actual "griddata 1 خروجی دارد".
   Patch: extend _griddata_builtin (mr.py ~51927) with
   the 7/8-argument form (scipy LinearNDInterpolator /
   NearestNDInterpolator / natural neighbour in 3-D --
   ext_fuzz230's griddatan natural_values is a working
   Sibson implementation to reuse) and arity (-1,3)
   with _multi_out for [Xq,Yq,vq].

5. spline/pchip reject NaN in y instead of propagating
   (spline_nan_y 18/18, pchip_nan_y 18/18; probable
   contract -- makima here and interp1 'spline'/'pchip'
   method forms propagate NaN, the pp-form functions are
   assumed to match).  spline([0 1 2],[0 NaN 1],0.5) and
   pchip([0 1 2],[0 NaN 1],0.5) want NaN; actual
   EvalError (spline: "y باید متناهی باشد", mr.py
   27428; pchip: scipy's English "`y` must contain only
   finite values" wrapped as EvalError).  Patch: drop
   the finite check in _spline_data and build pchip
   coefs from PchipInterpolator derivatives only when y
   is finite, else NaN coefs (or a Hermite-coef build
   like ext_fuzz230's makima, which propagates NaN).
   If the coordinator judges NaN-y an error in MATLAB,
   downgrade this class; the English scipy message in
   pchip is a wart either way.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    lazy_import = H["lazy_import"]
    CAT = "درون‌یابی و برازش"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def numeric(name, a):
        if isinstance(a, str) or not isinstance(a, np.ndarray):
            err(name, "ورودی عددی می‌خواهد")
        return a

    def real_array(name, a):
        m = numeric(name, a)
        if np.iscomplexobj(m):
            err(name, "مختصات باید حقیقی باشند")
        return m.astype(float)

    # ---- slope operators (per axis, values may be complex) ----
    def makima_slopes(coords, values, axis):
        v = np.moveaxis(values, axis, 0)
        if np.iscomplexobj(v):
            return np.moveaxis(
                makima_slopes(coords, v.real, 0)
                + 1j * makima_slopes(coords, v.imag, 0), 0, axis)
        m = np.diff(v, axis=0) / np.diff(coords).reshape(
            (-1,) + (1,) * (v.ndim - 1))
        if len(m) > 1:
            me = np.concatenate(
                ([3 * m[0] - 2 * m[1], 2 * m[0] - m[1]], m,
                 [2 * m[-1] - m[-2], 3 * m[-1] - 2 * m[-2]]),
                axis=0)
        else:
            me = np.concatenate(([m[0], m[0]], m, [m[0], m[0]]),
                                axis=0)
        w1 = np.abs(me[3:] - me[2:-1]) \
            + np.abs(me[3:] + me[2:-1]) / 2
        w2 = np.abs(me[1:-2] - me[:-3]) \
            + np.abs(me[1:-2] + me[:-3]) / 2
        den = w1 + w2
        d = np.where(den == 0, (me[1:-2] + me[2:-1]) / 2,
                     (w1 * me[1:-2] + w2 * me[2:-1])
                     / np.where(den == 0, 1, den))
        return np.moveaxis(d, 0, axis)

    def quad_deriv(coords, values, axis):
        v = np.moveaxis(values, axis, 0)
        n = len(coords)
        if n == 2:
            slope = (v[1] - v[0]) / (coords[1] - coords[0])
            return np.moveaxis(np.stack([slope, slope]), 0, axis)
        out = np.empty_like(v, dtype=np.result_type(v, float))
        for i in range(n):
            lo = min(max(i - 1, 0), n - 3)
            xs = coords[lo:lo + 3]
            w = np.empty(3)
            for j in range(3):
                others = [k for k in range(3) if k != j]
                denom = (xs[j] - xs[others[0]]) \
                    * (xs[j] - xs[others[1]])
                w[j] = (2 * coords[i] - xs[others[0]]
                        - xs[others[1]]) / denom
            out[i] = sum(w[j] * v[lo + j] for j in range(3))
        return np.moveaxis(out, 0, axis)

    def slopes_for(method, coords, values, axis):
        if method == "makima":
            return makima_slopes(coords, values, axis)
        if method == "cubic":  # non-uniform fallback
            return quad_deriv(coords, values, axis)
        if method == "spline":
            if len(coords) <= 3:
                return quad_deriv(coords, values, axis)
            CubicSpline = lazy_import(
                "scipy.interpolate").CubicSpline
            return CubicSpline(coords, values, axis=axis,
                               bc_type="not-a-knot"
                               ).derivative()(coords)
        # pchip
        if np.iscomplexobj(values):
            return slopes_for(method, coords, values.real, axis) \
                + 1j * slopes_for(method, coords, values.imag,
                                  axis)
        PchipInterpolator = lazy_import(
            "scipy.interpolate").PchipInterpolator
        return PchipInterpolator(coords, values, axis=axis
                                 ).derivative()(coords)

    # ---- N-D grid evaluation ----
    def eval_grid(coords_list, V, queries, method, extrap):
        """queries: flat float arrays.  extrap: None (method
        default), or a scalar fill value."""
        from itertools import product as iproduct
        n = len(coords_list)
        inside = np.ones(queries[0].shape, dtype=bool)
        finite = np.ones(queries[0].shape, dtype=bool)
        for d, c in enumerate(coords_list):
            inside &= (queries[d] >= c[0]) \
                & (queries[d] <= c[-1])
            finite &= np.isfinite(queries[d])
        dtype = np.result_type(V, float)
        out = np.full(queries[0].shape, np.nan, dtype=dtype)
        if method == "nearest":
            node = []
            for d, c in enumerate(coords_list):
                i = np.clip(np.searchsorted(c, queries[d]), 1,
                            len(c) - 1)
                pick = np.where(
                    queries[d] - c[i - 1] < c[i] - queries[d],
                    i - 1, i)
                pick = np.where(queries[d] <= c[0], 0, pick)
                pick = np.where(queries[d] >= c[-1],
                                len(c) - 1, pick)
                node.append(pick)
            vals = V[tuple(node)]
        elif method == "linear":
            idx, t = [], []
            for d, c in enumerate(coords_list):
                i = np.clip(np.searchsorted(c, queries[d]) - 1,
                            0, len(c) - 2)
                idx.append(i)
                t.append((queries[d] - c[i]) / (c[i + 1] - c[i]))
            vals = np.zeros(queries[0].shape, dtype=dtype)
            for corner in iproduct([0, 1], repeat=n):
                node = tuple(idx[d] + corner[d] for d in range(n))
                w = np.ones(queries[0].shape)
                for d in range(n):
                    w = w * (t[d] if corner[d] else 1 - t[d])
                vals = vals + w * V[node]
            # exact grid point: its own value, NaN neighbour
            # or not
            knot = finite.copy()
            knode = []
            for d, c in enumerate(coords_list):
                i = np.clip(np.searchsorted(c, queries[d]), 0,
                            len(c) - 1)
                knot &= c[i] == queries[d]
                knode.append(i)
            if np.any(knot):
                vals = np.where(knot, V[tuple(knode)], vals)
        elif method == "cubic" and all(
                len(c) >= 3 and np.allclose(
                    np.diff(c), c[1] - c[0], rtol=1e-9,
                    atol=1e-12 * max(1.0, np.max(np.abs(c))))
                for c in coords_list):
            vals = cubic_conv(coords_list, V, queries)
        else:  # tensor Hermite patch
            derivs = {tuple([0] * n): V}
            for r in range(1, n + 1):
                for subset in iproduct([0, 1], repeat=n):
                    if sum(subset) != r:
                        continue
                    ax = max(j for j in range(n) if subset[j])
                    prev = tuple(0 if i == ax else subset[i]
                                 for i in range(n))
                    derivs[subset] = slopes_for(
                        method, coords_list[ax], derivs[prev], ax)
            idx, t, h = [], [], []
            for d, c in enumerate(coords_list):
                i = np.clip(np.searchsorted(c, queries[d]) - 1,
                            0, len(c) - 2)
                idx.append(i)
                h.append(c[i + 1] - c[i])
                t.append((queries[d] - c[i]) / h[d])

            def basis(tt):
                return (2 * tt**3 - 3 * tt**2 + 1,
                        tt**3 - 2 * tt**2 + tt,
                        -2 * tt**3 + 3 * tt**2,
                        tt**3 - tt**2)

            vals = np.zeros(queries[0].shape, dtype=dtype)
            for corner in iproduct([0, 1], repeat=n):
                node = tuple(idx[d] + corner[d] for d in range(n))
                for subset in iproduct([0, 1], repeat=n):
                    coef = derivs[subset][node].astype(dtype)
                    for d in range(n):
                        b = basis(t[d])
                        if subset[d]:
                            coef = coef * h[d] \
                                * b[1 if corner[d] == 0 else 3]
                        else:
                            coef = coef * b[0 if corner[d] == 0
                                            else 2]
                    vals = vals + coef
        if extrap is None:
            if method in ("spline", "makima"):
                out[finite] = vals[finite]
            else:
                out[inside & finite] = vals[inside & finite]
        else:
            out[inside & finite] = vals[inside & finite]
            out[finite & ~inside] = extrap
        return out

    def cubic_conv(coords_list, V, queries):
        from itertools import product as iproduct
        Vp = V
        for d in range(len(coords_list)):
            lo = 3 * np.take(Vp, [0], axis=d) \
                - 3 * np.take(Vp, [1], axis=d) \
                + np.take(Vp, [2], axis=d)
            hi = 3 * np.take(Vp, [-1], axis=d) \
                - 3 * np.take(Vp, [-2], axis=d) \
                + np.take(Vp, [-3], axis=d)
            Vp = np.concatenate([lo, Vp, hi], axis=d)

        def keys_w(s):
            s = np.abs(s)
            return np.where(
                s <= 1, 1.5 * s**3 - 2.5 * s**2 + 1,
                np.where(s < 2,
                         -0.5 * s**3 + 2.5 * s**2 - 4 * s + 2,
                         0.0))

        ranges = []
        for d, c in enumerate(coords_list):
            u = (queries[d] - c[0]) / (c[1] - c[0]) + 1
            ranges.append((u, np.floor(u).astype(int)))
        out = np.zeros(queries[0].shape,
                       dtype=np.result_type(V, float))
        for off in iproduct([-1, 0, 1, 2],
                            repeat=len(coords_list)):
            node = tuple(np.clip(ranges[d][1] + off[d], 0,
                                 Vp.shape[d] - 1)
                         for d in range(len(coords_list)))
            w = np.ones(queries[0].shape)
            for d in range(len(coords_list)):
                w = w * keys_w(ranges[d][0]
                               - (ranges[d][1] + off[d]))
            out = out + w * Vp[node]
        return out

    def parse_method_extrap(name, args, methods):
        """Strip trailing [method[, extrapval]]; return
        (rest, method, extrap-or-None)."""
        args = list(args)
        method, extrap = "linear", None
        if args and text_of(args[-1]) is not None:
            text = text_of(args[-1]).strip().lower()
            if text not in methods:
                err(name, "روش یکی از "
                    + "، ".join(f"'{m}'" for m in methods)
                    + " است")
            method = text
            args.pop()
        elif len(args) >= 2 and text_of(args[-2]) is not None:
            text = text_of(args[-2]).strip().lower()
            if text not in methods:
                err(name, "روش یکی از "
                    + "، ".join(f"'{m}'" for m in methods)
                    + " است")
            ev = args[-1]
            if not isinstance(ev, np.ndarray) or ev.size != 1:
                err(name, "extrapval مقدار اسکالر است")
            method, extrap = text, ev.item()
            args = args[:-2]
        return args, method, extrap

    def grid_coords(name, coord_args, V, order):
        """order: axis of V for each coord arg.  Returns the
        coord vectors in V-axis order, V possibly flipped so
        every coord ascends."""
        vecs = [None] * len(coord_args)
        for pos, a in enumerate(coord_args):
            ax = order[pos]
            m = real_array(name, a)
            if m.size and min(m.shape) == 1:
                vec = m.ravel()
            else:
                if m.shape != V.shape:
                    err(name, "مختصات شبکه‌ای باید هم‌اندازهٔ V "
                        "باشند")
                sl = [0] * V.ndim
                sl[ax] = slice(None)
                vec = m[tuple(sl)].ravel()
                # plaid check: constant along every other axis
                shape = [1] * V.ndim
                shape[ax] = len(vec)
                if not np.all(m == vec.reshape(shape)):
                    err(name, "مختصات باید شبکهٔ plaid باشند")
            if len(vec) < 2 or not np.all(np.isfinite(vec)):
                err(name, "هر مختصات دست‌کم دو مقدار متناهی "
                    "می‌خواهد")
            if len(vec) != V.shape[ax]:
                err(name, "طول مختصات با اندازهٔ V نمی‌خواند")
            vecs[ax] = vec
        for ax, vec in enumerate(vecs):
            if np.all(np.diff(vec) < 0):
                vecs[ax] = vec[::-1].copy()
                V = np.flip(V, axis=ax)
            elif not np.all(np.diff(vec) > 0):
                err(name, "مختصات باید یکنواخت و بی‌تکرار باشند")
        return vecs, np.array(V)

    def broadcast_queries(name, qargs):
        qs = [real_array(name, q) for q in qargs]
        if len({q.shape for q in qs}) > 1:
            err(name, "نقطه‌های پرسش باید هم‌اندازه باشند")
        return qs

    # ---- interp3 ----
    def interp3(it, a):
        """interp3(X, Y, Z, V, Xq, Yq, Zq[, method[,
        extrapval]]): 3-D gridded interpolation in meshgrid
        format; interp3(V, Xq, Yq, Zq, ...) assumes the
        default grid and interp3(V[, k[, method]]) refines.
        Methods 'linear', 'nearest', 'cubic', 'makima',
        'spline'; spline/makima extrapolate by default,
        other methods give NaN outside unless extrapval."""
        name = "interp3"
        methods = ("linear", "nearest", "cubic", "makima",
                   "spline")
        args, method, extrap = parse_method_extrap(
            name, a, methods)
        if len(args) in (1, 2):  # refinement
            V = numeric(name, args[0])
            if V.ndim != 3 or min(V.shape) < 2:
                err(name, "در صورت interp3(V, k) ماتریس V "
                    "سه‌بعدی است")
            k = 1
            if len(args) == 2:
                kv = numeric(name, args[1])
                if kv.size != 1 or kv.item() != int(kv.item()) \
                        or kv.item() < 0:
                    err(name, "k شمار پالایش نامنفی است")
                k = int(kv.item())
            coords = [np.arange(1, s + 1, dtype=float)
                      for s in V.shape]
            step = 2.0 ** -k
            qs = [np.arange(1, s + step / 2, step)
                  for s in V.shape]
            Q = np.meshgrid(*qs, indexing="ij")
            out = eval_grid(coords, np.array(V),
                            [q.ravel() for q in Q], method, None)
            return out.reshape(Q[0].shape)
        if len(args) == 7:
            V = numeric(name, args[3])
            if V.ndim != 3:
                err(name, "V آرایهٔ سه‌بعدی مقدارهاست")
            # coord args are (x, y, z); V axes are (y, x, z)
            coords, V = grid_coords(
                name, [args[1], args[0], args[2]], V, [0, 1, 2])
            qargs = [args[5], args[4], args[6]]
        elif len(args) == 4:
            V = numeric(name, args[0])
            if V.ndim != 3:
                err(name, "V آرایهٔ سه‌بعدی مقدارهاست")
            coords = [np.arange(1, s + 1, dtype=float)
                      for s in V.shape]
            qargs = [args[2], args[1], args[3]]
            V = np.array(V)
        else:
            err(name, "صورت‌ها interp3(X, Y, Z, V, Xq, Yq, Zq)، "
                "interp3(V, Xq, Yq, Zq) و interp3(V, k) اند")
        qs = broadcast_queries(name, qargs)
        out = eval_grid(coords, V, [q.ravel() for q in qs],
                        method, extrap)
        return out.reshape(qs[0].shape)

    # ---- interpn ----
    def interpn(it, a):
        """interpn(X1..Xn, V, Xq1..Xqn[, method[,
        extrapval]]): N-D gridded interpolation in ndgrid
        format; interpn(V, Xq1..Xqn, ...) assumes the
        default grid and interpn(V[, k[, method]]) refines.
        Methods 'linear', 'nearest', 'pchip', 'cubic',
        'makima', 'spline'; spline/makima extrapolate by
        default, other methods give NaN outside unless
        extrapval."""
        name = "interpn"
        methods = ("linear", "nearest", "pchip", "cubic",
                   "makima", "spline")
        args, method, extrap = parse_method_extrap(
            name, a, methods)
        if not args:
            err(name, "دست‌کم یک ورودی می‌خواهد")
        # refinement: interpn(V) / interpn(V, k)
        if len(args) == 1 or (len(args) == 2
                              and isinstance(args[1], np.ndarray)
                              and args[1].size == 1
                              and not np.iscomplexobj(args[1])
                              and float(args[1].ravel()[0])
                              == int(float(args[1].ravel()[0]))
                              and float(args[1].ravel()[0]) >= 0
                              and isinstance(args[0], np.ndarray)
                              and args[0].ndim >= 2):
            V = numeric(name, args[0])
            if min(V.shape) < 2:
                err(name, "در صورت interpn(V, k) هر بعد V "
                    "دست‌کم دو نقطه می‌خواهد")
            k = int(float(args[1].ravel()[0])) \
                if len(args) == 2 else 1
            coords = [np.arange(1, s + 1, dtype=float)
                      for s in V.shape]
            step = 2.0 ** -k
            qs = [np.arange(1, s + step / 2, step)
                  for s in V.shape]
            Q = np.meshgrid(*qs, indexing="ij")
            out = eval_grid(coords, np.array(V),
                            [q.ravel() for q in Q], method, None)
            return out.reshape(Q[0].shape)
        # full form: 2n+1 args with V in the middle
        full = None
        if len(args) >= 3 and len(args) % 2 == 1:
            n = (len(args) - 1) // 2
            cand = args[n]
            if isinstance(cand, np.ndarray):
                ok = True
                for d in range(n):
                    c = args[d]
                    if not isinstance(c, np.ndarray) \
                            or np.iscomplexobj(c):
                        ok = False
                        break
                    if c.size and min(c.shape) == 1:
                        want_len = cand.size if n == 1 \
                            and min(cand.shape) == 1 \
                            else cand.shape[d] \
                            if cand.ndim >= n else None
                        if c.size != want_len:
                            ok = False
                            break
                    elif c.shape != cand.shape:
                        ok = False
                        break
                if ok and (cand.ndim == n
                           or (n == 1 and min(cand.shape) == 1)):
                    full = n
        if full is not None:
            n = full
            V = numeric(name, args[n])
            if n == 1 and min(V.shape) == 1:
                V = V.ravel()
            coords, V = grid_coords(name, args[:n], V,
                                    list(range(n)))
            qargs = args[n + 1:]
        else:
            V = numeric(name, args[0])
            qargs = args[1:]
            n = len(qargs)
            if n == 0:
                err(name, "نقطهٔ پرسش نیست")
            if n == 1 and min(V.shape) == 1:
                V = V.ravel()
            if V.ndim != n:
                err(name, "شمار ابعاد V با شمار نقطه‌های پرسش "
                    "نمی‌خواند")
            coords = [np.arange(1, s + 1, dtype=float)
                      for s in V.shape]
            V = np.array(V)
        # query vectors of differing lengths expand as ndgrid
        qmats = [real_array(name, q) for q in qargs]
        if n >= 2 and all(min(q.shape) == 1 and q.size > 1
                          for q in qmats) \
                and len({q.size for q in qmats}) > 1:
            Q = np.meshgrid(*[q.ravel() for q in qmats],
                            indexing="ij")
            out = eval_grid(coords, V, [q.ravel() for q in Q],
                            method, extrap)
            return out.reshape(Q[0].shape)
        qs = broadcast_queries(name, qargs)
        out = eval_grid(coords, V, [q.ravel() for q in qs],
                        method, extrap)
        return out.reshape(qs[0].shape)

    # ---- makima ----
    def makima(it, a):
        """makima(x, y): modified-Akima piecewise cubic
        Hermite interpolant in pp form; makima(x, y, xq)
        evaluates it.  y a vector, or a matrix read
        column-wise as pchip."""
        name = "makima"
        if len(a) not in (2, 3):
            err(name, "دو یا سه ورودی می‌خواهد: pp = makima(x, y) "
                "یا yq = makima(x, y, xq)")
        xm = real_array(name, a[0])
        if min(xm.shape) != 1 or xm.size < 2:
            err(name, "x بردار حقیقی گره‌هاست")
        x = xm.ravel()
        if not np.all(np.isfinite(x)) \
                or not np.all(np.diff(x) > 0):
            err(name, "x باید صعودی و بی‌تکرار و متناهی باشد")
        ym = numeric(name, a[1])
        if min(ym.shape) == 1:
            if ym.size != len(x):
                err(name, "طول y باید با x یکی باشد")
            Y = ym.ravel().reshape(1, -1)
        elif ym.shape[0] == len(x):
            Y = ym.T.copy()
        else:
            err(name, "سطرهای y باید با شمار گره‌های x یکی باشد")
        dim, pieces = Y.shape[0], len(x) - 1
        coefs = np.zeros((pieces * dim, 4),
                         dtype=np.result_type(Y, float))
        h = np.diff(x)
        for d in range(dim):
            deriv = makima_slopes(x, Y[d], 0)
            y0, y1 = Y[d, :-1], Y[d, 1:]
            d0, d1 = deriv[:-1], deriv[1:]
            c3 = (2 * (y0 - y1) / h + d0 + d1) / h**2
            c2 = (3 * (y1 - y0) / h - 2 * d0 - d1) / h
            coefs.reshape(pieces, dim, 4)[:, d, :] = \
                np.column_stack([c3, c2, d0, y0])
        if len(a) == 2:
            return StructArray(
                ["form", "breaks", "coefs", "pieces", "order",
                 "dim"],
                [[{"form": "pp",
                   "breaks": x.reshape(1, -1).copy(),
                   "coefs": coefs,
                   "pieces": np.array([[float(pieces)]]),
                   "order": np.array([[4.0]]),
                   "dim": np.array([[float(dim)]])}]])
        xq = real_array(name, a[2])
        idx = np.clip(np.searchsorted(x, xq.ravel(),
                                      side="right") - 1,
                      0, pieces - 1)
        dx = xq.ravel() - x[idx]
        cube = coefs.reshape(pieces, dim, 4)
        vals = np.zeros((dim, xq.size),
                        dtype=np.result_type(Y, float))
        for j in range(xq.size):
            acc = cube[idx[j], :, 0].astype(vals.dtype)
            for k in range(1, 4):
                acc = acc * dx[j] + cube[idx[j], :, k]
            vals[:, j] = acc
        vals[:, ~np.isfinite(xq.ravel())] = np.nan
        if dim == 1:
            return vals.reshape(xq.shape)
        return vals

    # ---- griddatan ----
    def natural_values(pts, vals, query):
        """Sibson natural-neighbour weights via Voronoi-cell
        intersection volumes (D <= 3)."""
        spatial = lazy_import("scipy.spatial")
        optimize = lazy_import("scipy.optimize")
        D = pts.shape[1]
        out = np.full(len(query), np.nan,
                      dtype=np.result_type(vals, float))
        try:
            tri = spatial.Delaunay(pts)
        except spatial.QhullError:
            err("griddatan", "نقطه‌ها هم‌صفحه‌اند و مثلث‌بندی "
                "نمی‌شوند؛ روش 'nearest' را به کار ببر")

        def cell_halfspaces(centre, others):
            # |x-centre| <= |x-other|  <=>  a.x <= b
            a = 2.0 * (others - centre)
            b = np.sum(others**2, axis=1) - np.sum(centre**2)
            return a, b

        def volume(a, b, interior):
            # Chebyshev centre via LP when interior is None
            if interior is None:
                norms = np.linalg.norm(a, axis=1)
                c = np.zeros(D + 1)
                c[-1] = -1.0
                Aub = np.column_stack([a, norms])
                res = optimize.linprog(
                    c, A_ub=Aub, b_ub=b,
                    bounds=[(None, None)] * D + [(0, None)],
                    method="highs")
                if not res.success or res.x[-1] <= 1e-12:
                    return 0.0
                interior = res.x[:D]
            try:
                hs = spatial.HalfspaceIntersection(
                    np.column_stack([a, -b]), interior)
                return spatial.ConvexHull(
                    hs.intersections).volume
            except spatial.QhullError:
                return 0.0

        for qi, q in enumerate(query):
            if not np.all(np.isfinite(q)):
                continue
            exact = np.where(np.all(pts == q, axis=1))[0]
            if len(exact):
                out[qi] = vals[exact[0]]
                continue
            if tri.find_simplex(q) < 0:
                continue  # outside the convex hull
            others = np.delete(pts, [], axis=0)
            qa, qb = cell_halfspaces(q, others)
            total = volume(qa, qb, q)
            if total <= 0:
                continue
            acc = 0.0
            for i in range(len(pts)):
                mask = np.ones(len(pts), dtype=bool)
                mask[i] = False
                ia, ib = cell_halfspaces(pts[i], pts[mask])
                stolen = volume(np.vstack([qa, ia]),
                                np.concatenate([qb, ib]), None)
                if stolen > 0:
                    acc = acc + stolen / total * vals[i]
            out[qi] = acc
        return out

    def griddatan(it, a):
        """griddatan(x, v, xq[, method]): scattered N-D
        interpolation; x is N-by-D, xq M-by-D, vq an
        M-by-1 column.  Methods 'linear' (default),
        'nearest', 'natural'.  Outside the convex hull is
        NaN except for 'nearest'."""
        name = "griddatan"
        if len(a) not in (3, 4):
            err(name, "سه یا چهار ورودی می‌خواهد: "
                "griddatan(x, v, xq, method)")
        method = "linear"
        if len(a) == 4:
            method = (text_of(a[3]) or "").strip().lower()
            if method not in ("linear", "nearest", "natural"):
                err(name, "روش یکی از 'linear'، 'nearest' یا "
                    "'natural' است")
        P = real_array(name, a[0])
        if P.ndim > 2 or P.size == 0:
            err(name, "x ماتریس N در D نقطه‌هاست")
        if min(P.shape) == 1 and P.shape[1] == 1:
            P = P.reshape(-1, 1)
        vm = numeric(name, a[1])
        if min(vm.shape) != 1 or vm.size != P.shape[0]:
            err(name, "v برداری به طول شمار نقطه‌هاست")
        Q = real_array(name, a[2])
        if Q.ndim > 2 or Q.size == 0:
            err(name, "xq ماتریس M در D نقطه‌های پرسش است")
        if min(Q.shape) == 1 and Q.shape[1] == 1 \
                and P.shape[1] == 1:
            Q = Q.reshape(-1, 1)
        if Q.shape[1] != P.shape[1]:
            err(name, "بعد xq با بعد x نمی‌خواند")
        pts, vals = P, vm.ravel()
        keep = np.all(np.isfinite(pts), axis=1)
        pts, vals = pts[keep], vals[keep]
        if len(pts) == 0:
            err(name, "نقطهٔ متناهی نیست")
        uniq, inverse = np.unique(pts, axis=0,
                                  return_inverse=True)
        if len(uniq) < len(pts):
            summed = np.zeros(len(uniq),
                              dtype=np.result_type(vals, float))
            np.add.at(summed, inverse, vals)
            vals = summed / np.bincount(inverse)
            pts = uniq
        D = pts.shape[1]
        if method == "nearest" or len(pts) <= D:
            spatial = lazy_import("scipy.spatial")
            _dist, idx = spatial.cKDTree(pts).query(Q)
            out = vals[idx]
            out[~np.all(np.isfinite(Q), axis=1)] = np.nan
            return np.asarray(out).reshape(-1, 1)
        if np.iscomplexobj(vals):
            return (griddatan(it, [a[0], vals.real.reshape(-1, 1),
                                   a[2], method])
                    + 1j * griddatan(
                        it, [a[0], vals.imag.reshape(-1, 1),
                             a[2], method]))
        if method == "natural":
            if D > 3:
                err(name, "'natural' در بیش از سه بعد هنوز "
                    "نیامده است")
            out = natural_values(pts, vals, Q)
        else:
            interpolate = lazy_import("scipy.interpolate")
            spatial = lazy_import("scipy.spatial")
            try:
                tri = spatial.Delaunay(pts)
            except spatial.QhullError:
                err(name, "نقطه‌ها هم‌صفحه‌اند و مثلث‌بندی "
                    "نمی‌شوند؛ روش 'nearest' را به کار ببر")
            out = interpolate.LinearNDInterpolator(
                tri, vals)(Q)
        return np.asarray(out).reshape(-1, 1)

    return {
        "interp3": (interp3,
                    "interp3(X, Y, Z, V, Xq, Yq, Zq[, method[, "
                    "extrapval]]): درون‌یابی سه‌بعدی شبکه‌ای "
                    "(meshgrid)؛ روش‌ها linear/nearest/cubic/"
                    "makima/spline و spline/makima پیش‌فرض "
                    "برون‌یابی می‌کنند.\n"
                    "مثال: v = interp3(rand(2,2,2), 1.5, 1.5, 1.5)",
                    (-1, 1), CAT),
        "interpn": (interpn,
                    "interpn(X1..Xn, V, Xq1..Xqn[, method[, "
                    "extrapval]]): درون‌یابی N-بعدی شبکه‌ای "
                    "(ndgrid)؛ روش‌ها linear/nearest/pchip/"
                    "cubic/makima/spline.\n"
                    "مثال: v = interpn([1 2], [1 2], [1 2; 3 4], 1.5, 1.5)",
                    (-1, 1), CAT),
        "makima": (makima,
                   "makima(x, y[, xq]): درون‌یاب آکیمای "
                   "اصلاح‌شده (pp)؛ y بردار یا ماتریس ستونی.\n"
                   "مثال: yq = makima(1:4, [1 4 9 16], 2.5)",
                   (-1, 1), CAT),
        "griddatan": (griddatan,
                      "griddatan(x, v, xq[, method]): درون‌یابی "
                      "پراکندهٔ N-بعدی؛ روش‌ها linear/nearest/"
                      "natural.\n"
                      "مثال: vq = griddatan([0 0; 1 0; 0 1; 1 1], [1; 2; 3; 4], [0.5 0.5])",
                      (-1, 1), CAT),
    }
