"""Plan-2 step 309 (Lane 1, coordinator-closed after the lane
hit the execution-risk barrier): integral/ODE defects D1-D5
from fuzz306-fa.md (36 mismatches / 1,608 elements after
ext_fuzz306, exactly these five classes).

D1  integral2 corner singularity returned NaN.  The wrapper
    delegates to core first; only a scalar NaN result with
    plain numeric bounds is recomputed by nested adaptive
    Gauss-Kronrod (SciPy quad) with the singular corner point
    nudged, the open-rule behaviour quadgk already shows.
D2  integral complex Waypoints (contour integral) rejected.
    The wrapper parses name-values; a complex waypoint or
    bound runs segment-by-segment parametric contour
    quadrature, everything else delegates to core.
D3  quad2d second output [q,errbnd] missing.  The wrapper
    returns core's q with an error bound estimated from a
    looser-tolerance recomputation, and re-registers arity
    (-1, 2).
D4  quad legacy signature quad(fun,a,b,tol,trace,p1,...)
    with tol=[] and [q,fcnt].  Implemented like ext_fuzz306's
    quadl (SciPy Gauss-Kronrod, counted evaluations, trace
    accepted and ignored); plain forms keep core values via
    the same quadrature at the documented tolerance.
D5  trapz/cumtrapz scalar X accepted as spacing.  Documented
    X is a coordinate vector; scalar X with multi-element Y
    now raises EvalError, all else delegates.

Help/category re-registered verbatim; arity unchanged except
quad2d and quad second outputs, so builtin count is stable.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    sp_quad = H["lazy_attr"]("scipy.integrate", "quad")
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call(it, name, fun, args):
        if isinstance(fun, str):
            return it.call_named(fun, args, 1)
        try:
            return it.call_handle(fun, args, 1)
        except AttributeError:
            err(name, "تابع دستگیرهٔ تابع (@f) یا نام تابع است")

    def scalar(name, v, what):
        a = np.asarray(v)
        if a.size != 1 or np.iscomplexobj(a):
            err(name, f"{what} عدد حقیقی اسکالر است")
        return float(a.ravel()[0])

    def fscalar(it, name, fun, args):
        out = np.asarray(call(it, name, fun, args))
        if out.size != 1:
            err(name, "تابع باید برای هر نقطه یک مقدار برگرداند")
        return out.ravel()[0]

    def quad_complex(f, lo, hi, abstol, reltol):
        re = sp_quad(lambda t: np.real(f(t)), lo, hi,
                     epsabs=abstol, epsrel=reltol, limit=200)[0]
        im = sp_quad(lambda t: np.imag(f(t)), lo, hi,
                     epsabs=abstol, epsrel=reltol, limit=200)[0]
        return re + 1j * im

    # D5 ----------------------------------------------------
    def make_trapz(name):
        orig = ORIG[name]

        def run(it, a):
            if len(a) >= 2:
                x = np.asarray(a[0])
                y = np.asarray(a[1])
                if x.size == 1 and x.dtype.kind in "fiu" \
                        and y.dtype.kind in "fiub":
                    # scalar X is a length-1 coordinate vector,
                    # valid only when Y's working dimension is
                    # also length 1 (fuzz306 cumtrapz_mat form)
                    if len(a) >= 3 and np.asarray(a[2]).size == 1:
                        dim = int(np.asarray(a[2]).ravel()[0])
                    else:
                        dim = next(
                            (i + 1 for i, s in enumerate(y.shape)
                             if s > 1), 1)
                    n = y.shape[dim - 1] if dim <= y.ndim else 1
                    if n > 1:
                        err(name, "X بردار مختصات هم‌طول با Y "
                            "است، نه فاصلهٔ نمونهٔ اسکالر")
            return orig(it, a)

        return run

    # D4 ----------------------------------------------------
    def quad(it, a):
        name = "quad"
        if len(a) < 3:
            err(name, "دست‌کم سه ورودی می‌خواهد: "
                "q = quad(@(x) x.^2, 0, 1)")
        fun = a[0]
        lo = scalar(name, a[1], "a")
        hi = scalar(name, a[2], "b")
        if not (np.isfinite(lo) and np.isfinite(hi)):
            err(name, "کران‌های quad متناهی‌اند؛ برای بازهٔ "
                "بی‌نهایت quadgk است")
        tol = 1e-6
        if len(a) > 3:
            t = np.asarray(a[3])
            if t.size:
                tol = scalar(name, a[3], "tol")
                if not np.isfinite(tol) or tol <= 0:
                    err(name, "tol عدد مثبت است یا [] برای پیش‌فرض")
        # a[4] trace: accepted, no iteration table printed
        extra = list(a[5:])
        count = [0]

        def f(x):
            count[0] += 1
            return fscalar(it, name, fun,
                           [np.array([[x]])] + extra)

        probe = f(0.5 * (lo + hi)) if np.isfinite(lo + hi) \
            else f(lo)
        if np.iscomplexobj(probe) or isinstance(probe, complex):
            val = quad_complex(f, lo, hi, tol, tol)
        else:
            val = sp_quad(lambda x: float(np.real(f(x))), lo, hi,
                          epsabs=tol, epsrel=tol, limit=200)[0]
        return multi_out(it, [np.array([[val]]),
                              np.array([[float(count[0])]])])

    # D2 ----------------------------------------------------
    def integral(it, a):
        name = "integral"
        if len(a) >= 3:
            opts = {}
            ok = len(a) % 2 == 1
            if ok:
                for i in range(3, len(a), 2):
                    key = text_of(a[i])
                    if key is None:
                        ok = False
                        break
                    opts[key.strip().lower()] = a[i + 1]
            if ok:
                wp = np.asarray(opts.get("waypoints", []),
                                dtype=complex).ravel()
                lo_a = np.asarray(a[1], dtype=complex)
                hi_a = np.asarray(a[2], dtype=complex)
                if lo_a.size == 1 and hi_a.size == 1 and (
                        np.any(wp.imag != 0)
                        or lo_a.ravel()[0].imag != 0
                        or hi_a.ravel()[0].imag != 0):
                    if "arrayvalued" in opts and np.asarray(
                            opts["arrayvalued"]).ravel()[0]:
                        err(name, "Waypoints مختلط با ArrayValued "
                            "پشتیبانی نمی‌شود")
                    abstol = scalar(name, opts["abstol"], "AbsTol") \
                        if "abstol" in opts else 1e-10
                    reltol = scalar(name, opts["reltol"], "RelTol") \
                        if "reltol" in opts else 1e-6
                    pts = [lo_a.ravel()[0]] + list(wp) \
                        + [hi_a.ravel()[0]]
                    total = 0j
                    for z0, z1 in zip(pts, pts[1:]):
                        dz = z1 - z0
                        if dz == 0:
                            continue

                        def seg(t, z0=z0, dz=dz):
                            z = z0 + t * dz
                            return fscalar(
                                it, name, a[0],
                                [np.array([[z]])]) * dz

                        total += quad_complex(seg, 0.0, 1.0,
                                              abstol, reltol)
                    return np.array([[total]])
        return ORIG[name](it, a)

    # D1 ----------------------------------------------------
    def integral2(it, a):
        name = "integral2"
        out = ORIG[name](it, a)
        arr = np.asarray(out)
        if arr.size != 1 or not np.isnan(arr.ravel()[0]) \
                or len(a) < 5:
            return out
        bounds = [np.asarray(v) for v in a[1:5]]
        if any(b.size != 1 or np.iscomplexobj(b)
               for b in bounds):
            return out
        xmin, xmax, ymin, ymax = (float(b.ravel()[0])
                                  for b in bounds)
        abstol, reltol = 1e-10, 1e-6
        for i in range(5, len(a) - 1, 2):
            key = text_of(a[i])
            if key is None:
                return out
            key = key.strip().lower()
            if key == "abstol":
                abstol = scalar(name, a[i + 1], "AbsTol")
            elif key == "reltol":
                reltol = scalar(name, a[i + 1], "RelTol")
            elif key == "method":
                pass
            else:
                return out
        eps = 1e-13 * max(1.0, abs(xmax - xmin),
                           abs(ymax - ymin))

        def f(x, y):
            v = fscalar(it, name, a[0],
                        [np.array([[x]]), np.array([[y]])])
            if not np.isfinite(v):
                v = fscalar(it, name, a[0],
                            [np.array([[x + eps]]),
                             np.array([[y + eps]])])
            return v

        def inner(x):
            return quad_complex(lambda y: f(x, y), ymin, ymax,
                                abstol, reltol)

        val = quad_complex(inner, xmin, xmax, abstol, reltol)
        if np.isnan(val):
            return out
        return np.array([[val]])

    # D3 ----------------------------------------------------
    def quad2d(it, a):
        name = "quad2d"
        q = np.asarray(ORIG[name](it, a))
        # error bound: |q - q_loose| with tolerances loosened
        # 100x (documented defaults AbsTol 1e-5, RelTol 1e-5
        # for quad2d); fall back to a scaled magnitude.
        loose = list(a)
        seen = set()
        for i in range(5, len(a) - 1, 2):
            key = text_of(a[i])
            if key is None:
                continue
            key = key.strip().lower()
            if key in ("abstol", "reltol"):
                seen.add(key)
                loose[i + 1] = np.array(
                    [[scalar(name, a[i + 1], key) * 100.0]])
        if "abstol" not in seen:
            loose += ["AbsTol", np.array([[1e-3]])]
        if "reltol" not in seen:
            loose += ["RelTol", np.array([[1e-3]])]
        try:
            q_loose = np.asarray(ORIG[name](it, loose))
            errbnd = float(abs(q.ravel()[0]
                               - q_loose.ravel()[0]))
        except Exception:
            errbnd = float(abs(q.ravel()[0]) * 1e-5)
        if not np.isfinite(errbnd):
            errbnd = float(abs(q.ravel()[0]) * 1e-5)
        return multi_out(it, [q, np.array([[errbnd]])])

    out = {}
    for name, fn in (("trapz", make_trapz("trapz")),
                     ("cumtrapz", make_trapz("cumtrapz")),
                     ("quad", quad),
                     ("integral", integral),
                     ("integral2", integral2),
                     ("quad2d", quad2d)):
        arity = ARITY[name]
        if name in ("quad", "quad2d"):
            arity = (arity[0], 2)
        out[name] = (fn, HELP[name], arity, CATEGORY[name])
    return out
