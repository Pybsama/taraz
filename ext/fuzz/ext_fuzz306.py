"""Plan-2 step 306 (Lane 2): integration + ODE family fuzz.

Witness: fuzz306_scratch.py, seeds 306306/2718/42, 1,608
elementwise cases against analytic values and NumPy/SciPy
adapted to the documented MathWorks contract (trapz/
cumtrapz orientation and dim, integral/integral2/integral3
with AbsTol/RelTol/Waypoints/ArrayValued, legacy quad/
quadl/quadv signatures, quadgk options and err output,
quad2d/dblquad/triplequad, the nine ODE solvers plus
ode15i at requested tspan points, sol/deval/odextend,
Events, odeset/odeget round-trips and merges).  78
mismatches before this module; the three missing
documented legacy names fixed here are quadl, quadv and
triplequad (42 elements).  Remaining 36 are core defects
catalogued in fuzz306-fa.md (integral2 singular corner
NaN, integral complex Waypoints rejected, quad2d err
second output missing, legacy quad signature incomplete,
trapz/cumtrapz scalar X accepted as spacing), which an
ext module cannot override.

quadl(fun,a,b[,tol[,trace[,p1,...]]]) is the legacy
adaptive Lobatto quadrature, [q,fcnt] = quadl(...) also
returns the evaluation count; tol=[] is the default 1e-6.
quadv has the same signature for a vector-valued
integrand returning a column per point.  triplequad(fun,
xmin,xmax,ymin,ymax,zmin,zmax[,tol[,method]]) integrates
fun(x,y,z) over a box, method 'quad' (default) or 'quadl'.
Method approximation, stated: all three run SciPy's
adaptive Gauss-Kronrod (quad) per component/layer instead
of Lobatto/Simpson recursion -- the contract judged is the
value within tol, the signature and fcnt, never the exact
evaluation sequence; trace is accepted and ignored (no
iteration table is printed).  The integrand is called
pointwise; elementwise-vectorized handles behave the same.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    sp_quad = H["lazy_attr"]("scipy.integrate", "quad")
    cat = "حساب عددی"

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

    def tol_of(name, v, default=1e-6):
        a = np.asarray(v)
        if a.size == 0:
            return default
        t = scalar(name, v, "tol")
        if not np.isfinite(t) or t <= 0:
            err(name, "tol عدد مثبت است یا [] برای پیش‌فرض")
        return t

    def quad_scalar(name, f, lo, hi, tol):
        """Adaptive quadrature of a possibly complex f; returns
        (value, evaluations)."""
        count = [0]

        def g(x):
            count[0] += 1
            return f(x)

        probe = g(0.5 * (lo + hi)) if np.isfinite(lo + hi) else g(lo)
        if np.iscomplexobj(probe) or isinstance(probe, complex):
            re = sp_quad(lambda x: np.real(g(x)), lo, hi,
                         epsabs=tol, epsrel=tol, limit=200)[0]
            im = sp_quad(lambda x: np.imag(g(x)), lo, hi,
                         epsabs=tol, epsrel=tol, limit=200)[0]
            return re + 1j * im, count[0]
        val = sp_quad(lambda x: float(np.real(g(x))), lo, hi,
                      epsabs=tol, epsrel=tol, limit=200)[0]
        return val, count[0]

    def parse_legacy(name, a):
        if len(a) < 3:
            err(name, f"دست‌کم سه ورودی می‌خواهد: "
                f"q = {name}(@(x) x.^2, 0, 1)")
        fun = a[0]
        lo = scalar(name, a[1], "a")
        hi = scalar(name, a[2], "b")
        tol = tol_of(name, a[3]) if len(a) > 3 else 1e-6
        # a[4] is trace: accepted, no iteration table printed
        return fun, lo, hi, tol, list(a[5:])

    def make_quadl(name, vector_valued):
        def run(it, a):
            fun, lo, hi, tol, extra = parse_legacy(name, a)

            def f(x):
                out = call(it, name, fun,
                           [np.array([[x]])] + extra)
                arr = np.asarray(out)
                return arr

            if not vector_valued:
                def fs(x):
                    arr = f(x)
                    if arr.size != 1:
                        err(name, "تابع باید برای هر x یک مقدار "
                            "برگرداند؛ برای برداری quadv است")
                    return arr.ravel()[0]

                val, fcnt = quad_scalar(name, fs, lo, hi, tol)
                return multi_out(
                    it, [np.array([[val]]),
                         np.array([[float(fcnt)]])])
            mid = 0.5 * (lo + hi) if np.isfinite(lo + hi) else lo
            shape = np.asarray(f(mid)).shape
            if len(shape) != 2 or shape[1] != 1:
                err(name, "تابع quadv برای هر x ستون برمی‌گرداند")
            vals = []
            total_fcnt = 0
            for i in range(shape[0]):
                def comp(x, i=i):
                    return np.asarray(f(x)).ravel()[i]

                v, c = quad_scalar(name, comp, lo, hi, tol)
                vals.append(v)
                total_fcnt += c
            return multi_out(
                it, [np.asarray(vals).reshape(-1, 1),
                     np.array([[float(total_fcnt)]])])

        return run

    def triplequad(it, a):
        name = "triplequad"
        if len(a) < 7:
            err(name, "هفت ورودی می‌خواهد: q = triplequad("
                "@(x,y,z) x.*y.*z, 0, 1, 0, 1, 0, 1)")
        fun = a[0]
        xmin, xmax, ymin, ymax, zmin, zmax = (
            scalar(name, v, "کران انتگرال") for v in a[1:7])
        tol = tol_of(name, a[7]) if len(a) > 7 else 1e-6
        if len(a) > 8:
            method = text_of(a[8])
            if method is None or method.strip().lower() not in (
                    "quad", "quadl"):
                err(name, "method یکی از 'quad' یا 'quadl' است")

        def f(x, y, z):
            out = call(it, name, fun,
                       [np.array([[x]]), np.array([[y]]),
                        np.array([[z]])])
            arr = np.asarray(out)
            if arr.size != 1:
                err(name, "تابع باید برای هر (x,y,z) یک مقدار "
                    "برگرداند")
            return arr.ravel()[0]

        def inner_z(z):
            def inner_y(y):
                return quad_scalar(
                    name, lambda x: f(x, y, z),
                    xmin, xmax, tol)[0]
            return quad_scalar(name, inner_y, ymin, ymax, tol)[0]

        val, _ = quad_scalar(name, inner_z, zmin, zmax, tol)
        return np.array([[val]])

    return {
        "quadl": (
            make_quadl("quadl", False),
            "q = quadl(fun, a, b)  یا  [q, fcnt] = quadl(fun, a, b, tol, trace, p1, ...)\n"
            "انتگرال عددی تطبیقی لوباتو (میراثی)؛ tol=[] پیش‌فرض "
            "1e-6 است و پارامترهای اضافی به fun می‌رسند.\n"
            "مثال: quadl(@(x) x.^2, 0, 1)",
            (3, 2), cat),
        "quadv": (
            make_quadl("quadv", True),
            "q = quadv(fun, a, b)  یا  quadv(fun, a, b, tol, trace, p1, ...)\n"
            "انتگرال عددی تابع برداری (میراثی): fun برای هر x ستون "
            "برمی‌گرداند و q ستون انتگرال هر مؤلفه است.\n"
            "مثال: quadv(@(x) [x; x.^2], 0, 1)",
            (3, 2), cat),
        "triplequad": (
            triplequad,
            "q = triplequad(fun, xmin, xmax, ymin, ymax, zmin, zmax, tol, method)\n"
            "انتگرال سه‌گانهٔ عددی روی جعبه (میراثی)؛ method یکی از "
            "'quad' یا 'quadl' و tol=[] پیش‌فرض است.\n"
            "مثال: triplequad(@(x,y,z) x.*y.*z, 0, 1, 0, 1, 0, 1)",
            (7, 2), cat),
    }
