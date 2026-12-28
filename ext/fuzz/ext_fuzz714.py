"""گام ۷۱۴ — ماندهٔ اسپلاین Curve Fitting Toolbox (لاین ۲).

هستهٔ fit و fittype در گام‌های ۴۴۶ و ۴۴۹ ساخته شده بود و
گام ۲۹۸ نام‌های csapi و fnint و fnplt و spapi را صریحاً
«شمرده نشدند» گذاشته بود؛ نام «Curve Fitting» در
PHASES-fa.md فقط در همان گام‌ها آمده است. غیبت هر ۲۴ نام
زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۵۶۲۸ و با لاین‌های موازی در حرکت؛
افزودهٔ این فایل دقیقاً ۲۴ است). قراردادها از فهرست‌ها و
صفحات رسمی MathWorks Curve Fitting Toolbox خوانده شد:
spmak(knots,coefs) با order=length(knots)-number و
مثال مستند spmak(1:10,3:8)؛ ppmak(breaks,coefs)؛
spapi(knots,x,y) با k=length(knots)-length(x) و
spapi(k,x,y) هم‌ارز spapi(aptknt(x,k),x,y) و تکرار سایت
به معنای شرط مشتق؛ spap2(knots,k,x,y,w) کمترین مربعات و
spap2(l,k,x,y) با l قطعه؛ spaps(x,y,tol) هموارساز مکعبی
با sum w*(y-f(x))^2=tol؛ csapi درون‌یاب مکعبی
not-a-knot به فرم pp؛ cscvn(points) منحنی مکعبی
پارامتری؛ augknt با چندگانگی دقیق k در دو سر و مثال
augknt([1 2 3 3 3],2)=[1 1 2 3 3]؛ aveknt میانگین‌های
Greville؛ brk2knt و knt2brk و knt2mlt؛ aptknt با
augknt([tau(1),aveknt(tau,k),tau(end)],k)؛ fnbrk و
fn2fm و fncmb (از جمله fncmb(f,-1)) و fnint و
fnmin با [minval,minsite] و fnzeros و fnjmp و fnrfn و
fnxtr؛ spcol ماتریس هم‌مکانی با شرط مشتق در تکرار سایت؛
spcrv نقاط منحنی کنترل. تک‌متغیره (با dim برداری در
ضرایب)؛ چندمتغیرهٔ شبکه‌ای و fnval روی B-form هسته
نیست (مرز صریح D1 و D8). انحراف‌ها D1 تا D8 در
fuzz714-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و خط سیم‌کشی تازه‌ای لازم نیست.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    cat = "Curve Fitting Toolbox"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} باید دوبعدی باشد")
        if np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی است")
        return a

    def vec(name, v, what="ورودی"):
        a = mat(name, v, what)
        return a.ravel()

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر لازم است")
        return float(a.ravel()[0])

    def posint(name, v, what):
        x = scalar(name, v, what)
        if x != int(x) or x < 1:
            err(name, f"{what} عدد صحیح مثبت است")
        return int(x)

    def sc(x):
        return np.array([[float(x)]])

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def sdict(v):
        if not isinstance(v, StructArray) or \
                len(v.data) != 1 or len(v.data[0]) != 1:
            return None
        return v.data[0][0]

    # ---------- spline representations ----------
    # B-form dict: form B-, knots, coefs (dim x number),
    # number, order, dim.  pp dict: form pp, breaks,
    # coefs (pieces*dim x order), pieces, order, dim.
    def b_struct(knots, coefs):
        knots = np.asarray(knots, dtype=float).ravel()
        coefs = np.atleast_2d(np.asarray(coefs, dtype=float))
        return struct_of({
            "form": "B-", "knots": row(knots),
            "coefs": coefs, "number": sc(coefs.shape[1]),
            "order": sc(len(knots) - coefs.shape[1]),
            "dim": sc(coefs.shape[0])})

    def pp_struct(breaks, coefs, dim=1):
        breaks = np.asarray(breaks, dtype=float).ravel()
        coefs = np.atleast_2d(np.asarray(coefs, dtype=float))
        pieces = len(breaks) - 1
        return struct_of({
            "form": "pp", "breaks": row(breaks),
            "coefs": coefs, "pieces": sc(pieces),
            "order": sc(coefs.shape[1]), "dim": sc(dim)})

    def parse(name, v):
        d = sdict(v)
        if d is None or "form" not in d:
            err(name, "ساختار اسپلاین (pp یا B-) لازم است")
        form = d["form"]
        if form == "B-":
            knots = np.asarray(d["knots"], float).ravel()
            coefs = np.atleast_2d(
                np.asarray(d["coefs"], float))
            order = int(np.asarray(d["order"]).ravel()[0]) \
                if "order" in d else len(knots) - coefs.shape[1]
            if len(knots) - coefs.shape[1] != order or \
                    order < 1 or np.any(np.diff(knots) < 0):
                err(name, "B-form ناسازگار است")
            return {"form": "B-", "knots": knots,
                    "coefs": coefs, "order": order,
                    "dim": coefs.shape[0],
                    "number": coefs.shape[1]}
        if form == "pp":
            breaks = np.asarray(d["breaks"], float).ravel()
            coefs = np.atleast_2d(
                np.asarray(d["coefs"], float))
            dim = int(np.asarray(d["dim"]).ravel()[0]) \
                if "dim" in d else 1
            pieces = len(breaks) - 1
            if pieces < 1 or np.any(np.diff(breaks) <= 0) \
                    or coefs.shape[0] != pieces * dim:
                err(name, "ppform ناسازگار است")
            return {"form": "pp", "breaks": breaks,
                    "coefs": coefs, "order": coefs.shape[1],
                    "dim": dim, "pieces": pieces}
        err(name, f"فرم {form} پشتیبانی نمی‌شود (مرز D1)")

    def to_struct(s):
        if s["form"] == "B-":
            return b_struct(s["knots"], s["coefs"])
        return pp_struct(s["breaks"], s["coefs"], s["dim"])

    def b_to_pp(s):
        from scipy.interpolate import PPoly
        t, c, k = s["knots"], s["coefs"], s["order"]
        breaks = np.unique(t)
        if len(breaks) < 2:
            err("fn2fm", "بازهٔ پایه تهی است")
        pieces = len(breaks) - 1
        coefs = np.zeros((pieces * s["dim"], k))
        for d in range(s["dim"]):
            pp = PPoly.from_spline(
                (t, np.ascontiguousarray(c[d]), k - 1))
            keep = [i for i in range(len(pp.x) - 1)
                    if pp.x[i + 1] > pp.x[i]]
            if len(keep) != pieces:
                err("fn2fm", "تبدیل B به pp ناسازگار است")
            for j, i in enumerate(keep):
                coefs[j * s["dim"] + d] = pp.c[:, i]
        return {"form": "pp", "breaks": breaks,
                "coefs": coefs, "order": k,
                "dim": s["dim"], "pieces": pieces}

    def pp_to_b(s):
        # exact but non-minimal: interior multiplicity =
        # order, so each piece is independent (D2).
        breaks, k, dim = s["breaks"], s["order"], s["dim"]
        pieces = s["pieces"]
        knots = []
        for i, b in enumerate(breaks):
            knots += [b] * k
        knots = np.array(knots, float)
        number = len(knots) - k
        # collocation at k Chebyshev nodes per piece
        pts = []
        for j in range(pieces):
            a, b = breaks[j], breaks[j + 1]
            for m in range(k):
                u = 0.5 * (1 - math.cos(
                    math.pi * (m + 0.5) / k))
                pts.append(a + (b - a) * u)
        A = basis_matrix(knots, k, np.array(pts))
        vals = pp_eval(s, np.array(pts))  # dim x pts
        coefs = np.linalg.solve(A, vals.T).T
        return {"form": "B-", "knots": knots,
                "coefs": coefs, "order": k, "dim": dim,
                "number": number}

    def as_pp(s):
        return s if s["form"] == "pp" else b_to_pp(s)

    def as_b(s):
        return s if s["form"] == "B-" else pp_to_b(s)

    def pp_eval(s, x):
        x = np.asarray(x, float).ravel()
        breaks, coefs = s["breaks"], s["coefs"]
        dim, k = s["dim"], s["order"]
        idx = np.clip(np.searchsorted(
            breaks, x, side="right") - 1,
            0, s["pieces"] - 1)
        out = np.zeros((dim, len(x)))
        for d in range(dim):
            c = coefs[idx * dim + d]
            dx = x - breaks[idx]
            val = np.zeros(len(x))
            for j in range(k):
                val = val * dx + c[:, j]
            out[d] = val
        return out

    def basis_matrix(knots, k, x, derivs=None):
        """B-spline basis (or derivative rows) at x."""
        from scipy.interpolate import BSpline
        knots = np.asarray(knots, float)
        number = len(knots) - k
        x = np.asarray(x, float).ravel()
        if derivs is None:
            derivs = np.zeros(len(x), int)
        A = np.zeros((len(x), number))
        for j in range(number):
            c = np.zeros(number)
            c[j] = 1.0
            bs = BSpline(knots, c, k - 1, extrapolate=True)
            for r in np.unique(derivs):
                if r == 0:
                    vals = bs(x)
                elif r < k:
                    vals = bs.derivative(int(r))(x)
                else:
                    vals = np.zeros(len(x))
                sel = derivs == r
                A[sel, j] = vals[sel]
        return A

    def deriv_orders(x):
        seen = {}
        out = []
        for v in x:
            r = seen.get(v, 0)
            out.append(r)
            seen[v] = r + 1
        return np.array(out, int)

    def interval_of(s):
        if s["form"] == "pp":
            return s["breaks"][0], s["breaks"][-1]
        k = s["order"]
        return s["knots"][k - 1], s["knots"][-k]

    # ---------- knot utilities ----------
    def augknt_core(knots, k, mults=None):
        knots = np.sort(np.asarray(knots, float).ravel())
        if len(knots) < 2:
            err("augknt", "دست‌کم دو گره لازم است")
        breaks, counts = np.unique(knots, return_counts=True)
        out = [breaks[0]] * k
        interior = breaks[1:-1]
        if mults is None:
            ms = counts[1:-1]
        else:
            mults = np.asarray(mults, float).ravel()
            if len(mults) == 1:
                ms = np.maximum(counts[1:-1],
                                int(mults[0]))
            elif len(mults) == len(interior):
                ms = np.maximum(counts[1:-1],
                                mults.astype(int))
            else:
                err("augknt", "اندازهٔ mults نادرست است")
        for b, m in zip(interior, ms):
            out += [b] * int(m)
        out += [breaks[-1]] * k
        return np.array(out, float)

    def aveknt_core(t, k):
        t = np.asarray(t, float).ravel()
        if k == 1:
            return t.copy()
        n = len(t) - k
        if n < 1:
            err("aveknt", "گره برای این مرتبه کم است")
        return np.array([
            np.mean(t[i + 1:i + k]) for i in range(n)])

    def aptknt_core(tau, k):
        tau = np.asarray(tau, float).ravel()
        k = min(k, len(tau))
        if k <= 1:
            return tau.copy(), k
        inner = aveknt_core(tau, k) if len(tau) > k \
            else np.zeros(0)
        knots = augknt_core(
            np.concatenate([[tau[0]], inner, [tau[-1]]]), k)
        return knots, k

    # ---------- constructors ----------
    def b_spmak(it, a):
        need("spmak", a, 2, 2)
        knots = vec("spmak", a[0], "knots")
        coefs = mat("spmak", a[1], "coefs")
        if coefs.shape[0] == 1 or coefs.shape[1] == 1:
            coefs = row(coefs)
        if np.any(np.diff(knots) < 0):
            err("spmak", "knots ناکاهشی است")
        order = len(knots) - coefs.shape[1]
        if order < 1:
            err("spmak", "شمار گره و ضریب ناسازگار است")
        return b_struct(knots, coefs)

    def b_ppmak(it, a):
        need("ppmak", a, 2, 3)
        breaks = vec("ppmak", a[0], "breaks")
        coefs = mat("ppmak", a[1], "coefs")
        dim = posint("ppmak", a[2], "dim") \
            if len(a) > 2 else 1
        if len(breaks) < 2 or np.any(np.diff(breaks) <= 0):
            err("ppmak", "breaks صعودی لازم است")
        if coefs.shape[0] != (len(breaks) - 1) * dim:
            err("ppmak", "شمار سطر coefs ناسازگار است")
        return pp_struct(breaks, coefs, dim)

    def data_xy(name, x, y):
        x = vec(name, x, "x")
        ym = mat(name, y, "y")
        if ym.shape[1] != len(x):
            if ym.size == len(x):
                ym = row(ym)
            else:
                err(name, "اندازهٔ x و y ناسازگار است")
        return x, ym

    def b_spapi(it, a):
        need("spapi", a, 3, 3)
        x, y = data_xy("spapi", a[1], a[2])
        first = mat("spapi", a[0], "knots")
        if first.size == 1:
            k = posint("spapi", a[0], "k")
            knots, k = aptknt_core(x, k)
            if len(knots) - k != len(x):
                err("spapi", "سایت برای این مرتبه کم است")
        else:
            knots = first.ravel()
            k = len(knots) - len(x)
            if k < 1 or np.any(np.diff(knots) < 0):
                err("spapi", "knots ناسازگار است")
        A = basis_matrix(knots, k, x, deriv_orders(x))
        try:
            coefs = np.linalg.solve(A, y.T).T
        except np.linalg.LinAlgError:
            err("spapi", "شرایط Schoenberg-Whitney "
                         "برقرار نیست")
        return b_struct(knots, coefs)

    def b_spap2(it, a):
        need("spap2", a, 4, 5)
        k = posint("spap2", a[1], "k")
        x, y = data_xy("spap2", a[2], a[3])
        first = mat("spap2", a[0], "knots")
        if first.size == 1:
            pieces = posint("spap2", a[0], "l")
            breaks = np.linspace(x.min(), x.max(),
                                 pieces + 1)
            knots = augknt_core(breaks, k)
        else:
            knots = first.ravel()
            if np.any(np.diff(knots) < 0) or \
                    len(knots) - k < 1:
                err("spap2", "knots ناسازگار است")
        w = np.ones(len(x))
        if len(a) > 4:
            w = vec("spap2", a[4], "w")
            if len(w) != len(x) or np.any(w < 0):
                err("spap2", "w ناسازگار است")
        A = basis_matrix(knots, k, x)
        Aw = A * np.sqrt(w)[:, None]
        coefs, *_ = np.linalg.lstsq(
            Aw, (y * np.sqrt(w)).T, rcond=None)
        return b_struct(knots, coefs.T)

    def b_spaps(it, a):
        need("spaps", a, 2, 4)
        x, y = data_xy("spaps", a[0], a[1])
        if y.shape[0] != 1:
            err("spaps", "فقط dim=1 (مرز D3)")
        y = y.ravel()
        tol = scalar("spaps", a[2], "tol") \
            if len(a) > 2 else None
        w = np.ones(len(x))
        if len(a) > 3:
            w = vec("spaps", a[3], "w")
            if len(w) != len(x) or np.any(w <= 0):
                err("spaps", "w ناسازگار است")
        order = np.argsort(x)
        x, y, w = x[order], y[order], w[order]
        if tol is not None and tol > 0:
            # tol beyond the linear-fit SSE: rho -> inf
            # limit is the weighted least-squares line
            Xl = np.vstack([x, np.ones(len(x))]).T
            coef_l, *_ = np.linalg.lstsq(
                Xl * np.sqrt(w)[:, None],
                y * np.sqrt(w), rcond=None)
            vals_l = Xl @ coef_l
            if tol >= float(np.sum(w * (y - vals_l) ** 2)):
                line = {"form": "pp",
                        "breaks": np.array([x[0], x[-1]]),
                        "coefs": np.array(
                            [[0.0, 0.0, coef_l[0],
                              coef_l[1] - coef_l[0] * x[0]]]),
                        "order": 4, "dim": 1, "pieces": 1}
                return multi_out(it, [
                    to_struct(pp_to_b(line)), row(vals_l),
                    sc(np.inf)])
        knots = augknt_core(x, 4)
        A = basis_matrix(knots, 4, x)
        # penalty: integral of (f'')^2 on basic interval
        from scipy.interpolate import BSpline
        number = len(knots) - 4
        gx, gw = np.polynomial.legendre.leggauss(8)
        P = np.zeros((number, number))
        breaks = np.unique(knots)
        for j in range(len(breaks) - 1):
            lo, hi = breaks[j], breaks[j + 1]
            pts = 0.5 * (hi - lo) * gx + 0.5 * (hi + lo)
            D2 = basis_matrix(knots, 4, pts,
                              np.full(len(pts), 2))
            P += (D2 * (gw * 0.5 * (hi - lo))[:, None]).T @ D2
        AtW = A.T * w
        M = AtW @ A
        rhs = AtW @ y

        def solve_lam(lam):
            c = np.linalg.solve(M + lam * P, rhs)
            r = y - A @ c
            return c, float(np.sum(w * r * r))

        if tol is None or tol <= 0:
            # default: interpolate (tol=0 limit)
            c, sse = solve_lam(0.0) if tol == 0 else \
                solve_lam(1e-12)
            lam = 0.0
        else:
            lo_l, hi_l = 0.0, 1.0
            _, sse_hi = solve_lam(hi_l)
            while sse_hi < tol and hi_l < 1e18:
                hi_l *= 10
                _, sse_hi = solve_lam(hi_l)
            for _ in range(200):
                mid = math.sqrt(max(lo_l, 1e-300) * hi_l) \
                    if lo_l > 0 else hi_l / 2
                _, sse = solve_lam(mid)
                if sse < tol:
                    lo_l = mid
                else:
                    hi_l = mid
                if hi_l / max(lo_l, 1e-300) < 1 + 1e-12:
                    break
            lam = 0.5 * (lo_l + hi_l)
            c, sse = solve_lam(lam)
        sp = b_struct(knots, row(c))
        return multi_out(it, [sp, row(A @ c), sc(lam)])

    def cubic_pp(x, y, bc):
        from scipy.interpolate import CubicSpline
        cs = CubicSpline(x, y, bc_type=bc,
                         extrapolate=True)
        # cs.c: (4, pieces) descending powers
        return cs.x, cs.c.T

    def b_csapi(it, a):
        need("csapi", a, 2, 3)
        x, y = data_xy("csapi", a[0], a[1])
        if np.any(np.diff(x) <= 0) or len(x) < 2:
            err("csapi", "x صعودی لازم است")
        dim = y.shape[0]
        if len(x) == 2:
            breaks = x
            slope = (y[:, 1] - y[:, 0]) / (x[1] - x[0])
            coefs = np.zeros((dim, 4))
            coefs[:, 2] = slope
            coefs[:, 3] = y[:, 0]
        else:
            breaks = x
            coefs = np.zeros(((len(x) - 1) * dim, 4))
            for d in range(dim):
                _, cd = cubic_pp(x, y[d], "not-a-knot")
                for j in range(len(x) - 1):
                    coefs[j * dim + d] = cd[j]
        s = {"form": "pp", "breaks": breaks,
             "coefs": coefs, "order": 4, "dim": dim,
             "pieces": len(breaks) - 1}
        if len(a) > 2:
            return pp_eval(s, vec("csapi", a[2], "xx"))
        return pp_struct(breaks, coefs, dim)

    def b_cscvn(it, a):
        need("cscvn", a, 1, 1)
        pts = mat("cscvn", a[0], "points")
        if pts.shape[1] < 2:
            err("cscvn", "دست‌کم دو نقطه لازم است")
        dim, n = pts.shape
        closed = n > 2 and np.allclose(pts[:, 0], pts[:, -1])
        seg = np.linalg.norm(np.diff(pts, axis=1), axis=0)
        if np.any(seg <= 0):
            err("cscvn", "نقاط تکراری مجاز نیست")
        t = np.concatenate([[0], np.cumsum(seg)])
        if closed:
            from scipy.interpolate import CubicSpline
            coefs = np.zeros(((n - 1) * dim, 4))
            for d in range(dim):
                cs = CubicSpline(t, pts[d],
                                 bc_type="periodic",
                                 extrapolate=True)
                for j in range(n - 1):
                    coefs[j * dim + d] = cs.c[:, j]
        elif n == 2:
            coefs = np.zeros((dim, 4))
            coefs[:, 2] = (pts[:, 1] - pts[:, 0]) / t[1]
            coefs[:, 3] = pts[:, 0]
        else:
            coefs = np.zeros(((n - 1) * dim, 4))
            for d in range(dim):
                _, cd = cubic_pp(t, pts[d], "not-a-knot")
                for j in range(n - 1):
                    coefs[j * dim + d] = cd[j]
        return pp_struct(t, coefs, dim)

    # ---------- knot functions ----------
    def b_augknt(it, a):
        need("augknt", a, 2, 3)
        knots = vec("augknt", a[0], "knots")
        k = posint("augknt", a[1], "k")
        mults = vec("augknt", a[2], "mults") \
            if len(a) > 2 else None
        out = augknt_core(knots, k, mults)
        return multi_out(it, [row(out),
                              sc(len(out) - len(knots))])

    def b_aveknt(it, a):
        need("aveknt", a, 2, 2)
        t = vec("aveknt", a[0], "t")
        k = posint("aveknt", a[1], "k")
        return row(aveknt_core(t, k))

    def b_brk2knt(it, a):
        need("brk2knt", a, 2, 2)
        breaks = vec("brk2knt", a[0], "breaks")
        mults = vec("brk2knt", a[1], "mults")
        if len(mults) == 1:
            mults = np.full(len(breaks), mults[0])
        if len(mults) != len(breaks) or \
                np.any(mults < 0) or \
                np.any(mults != np.floor(mults)):
            err("brk2knt", "mults ناسازگار است")
        out = []
        for b, m in zip(breaks, mults):
            out += [b] * int(m)
        return row(out)

    def b_knt2brk(it, a):
        need("knt2brk", a, 1, 1)
        knots = np.sort(vec("knt2brk", a[0], "knots"))
        breaks, counts = np.unique(knots, return_counts=True)
        return multi_out(it, [row(breaks),
                              row(counts.astype(float))])

    def b_knt2mlt(it, a):
        need("knt2mlt", a, 1, 1)
        knots = vec("knt2mlt", a[0], "knots")
        _, inv, counts = np.unique(
            knots, return_inverse=True, return_counts=True)
        return row(counts[inv].astype(float))

    def b_aptknt(it, a):
        need("aptknt", a, 2, 2)
        tau = vec("aptknt", a[0], "tau")
        k = posint("aptknt", a[1], "k")
        if np.any(np.diff(tau) < 0):
            err("aptknt", "tau ناکاهشی است")
        knots, kused = aptknt_core(tau, k)
        return multi_out(it, [row(knots), sc(kused)])

    # ---------- postprocessing ----------
    def b_fnbrk(it, a):
        need("fnbrk", a, 1, 2)
        s = parse("fnbrk", a[0])
        lo, hi = interval_of(s)
        parts = {
            "form": s["form"], "order": sc(s["order"]),
            "dim": sc(s["dim"]),
            "interv": row([lo, hi]),
            "interval": row([lo, hi]),
        }
        if s["form"] == "B-":
            parts.update({
                "knots": row(s["knots"]),
                "coefs": s["coefs"],
                "number": sc(s["number"])})
            order_parts = [row(s["knots"]), s["coefs"],
                           sc(s["number"]), sc(s["order"]),
                           sc(s["dim"])]
        else:
            parts.update({
                "breaks": row(s["breaks"]),
                "coefs": s["coefs"],
                "pieces": sc(s["pieces"])})
            order_parts = [row(s["breaks"]), s["coefs"],
                           sc(s["pieces"]), sc(s["order"]),
                           sc(s["dim"])]
        if len(a) == 1:
            return multi_out(it, order_parts)
        name = text_of(a[1])
        if name is None or name not in parts:
            err("fnbrk", "نام بخش ناشناخته است")
        return parts[name]

    def b_fn2fm(it, a):
        need("fn2fm", a, 2, 2)
        s = parse("fn2fm", a[0])
        form = text_of(a[1])
        if form in ("B-", "B"):
            return to_struct(as_b(s))
        if form == "pp":
            return to_struct(as_pp(s))
        err("fn2fm", "فرم مقصد pp یا B- است (مرز D1)")

    def shift_coefs(coefs_row, dx):
        """Taylor shift: poly in (x) -> poly in (x-dx),
        descending coefficients."""
        c = np.asarray(coefs_row, float)
        k = len(c)
        # ascending powers
        asc = c[::-1]
        out = np.zeros(k)
        for i in range(k):
            for j in range(i, k):
                out[i] += asc[j] * math.comb(j, i) * \
                    dx ** (j - i)
        return out[::-1]

    def refine_pp(s, new_breaks):
        breaks = np.unique(np.concatenate(
            [s["breaks"], new_breaks]))
        breaks = breaks[(breaks >= s["breaks"][0]) &
                        (breaks <= s["breaks"][-1])]
        dim = s["dim"]
        coefs = np.zeros(((len(breaks) - 1) * dim,
                          s["order"]))
        for j in range(len(breaks) - 1):
            old = np.clip(np.searchsorted(
                s["breaks"], breaks[j], side="right") - 1,
                0, s["pieces"] - 1)
            for d in range(dim):
                coefs[j * dim + d] = shift_coefs(
                    s["coefs"][old * dim + d],
                    breaks[j] - s["breaks"][old])
        return {"form": "pp", "breaks": breaks,
                "coefs": coefs, "order": s["order"],
                "dim": dim, "pieces": len(breaks) - 1}

    def b_fnrfn(it, a):
        need("fnrfn", a, 2, 2)
        s = parse("fnrfn", a[0])
        extra = vec("fnrfn", a[1], "breaks")
        pp = refine_pp(as_pp(s), extra)
        if s["form"] == "B-":
            return to_struct(pp_to_b(pp))
        return to_struct(pp)

    def b_fnxtr(it, a):
        need("fnxtr", a, 1, 2)
        s = as_pp(parse("fnxtr", a[0]))
        if len(a) == 1:
            # extend by one piece length each side (D4)
            lo = s["breaks"][0] - \
                (s["breaks"][1] - s["breaks"][0])
            hi = s["breaks"][-1] + \
                (s["breaks"][-1] - s["breaks"][-2])
            interv = np.array([lo, hi])
        else:
            interv = vec("fnxtr", a[1], "interv")
            if len(interv) != 2 or interv[1] <= interv[0]:
                err("fnxtr", "interv بازهٔ [a b] است")
        breaks = np.unique(np.concatenate(
            [[interv[0]], s["breaks"], [interv[1]]]))
        dim = s["dim"]
        coefs = np.zeros(((len(breaks) - 1) * dim,
                          s["order"]))
        for j in range(len(breaks) - 1):
            mid = 0.5 * (breaks[j] + breaks[j + 1])
            old = np.clip(np.searchsorted(
                s["breaks"], mid, side="right") - 1,
                0, s["pieces"] - 1)
            for d in range(dim):
                coefs[j * dim + d] = shift_coefs(
                    s["coefs"][old * dim + d],
                    breaks[j] - s["breaks"][old])
        return pp_struct(breaks, coefs, dim)

    def b_fnint(it, a):
        need("fnint", a, 1, 2)
        orig = parse("fnint", a[0])
        s = as_pp(orig)
        dim, k = s["dim"], s["order"]
        const = np.zeros(dim)
        if len(a) > 1:
            cv = vec("fnint", a[1], "const")
            if len(cv) == 1:
                const[:] = cv[0]
            elif len(cv) == dim:
                const = cv
            else:
                err("fnint", "const ناسازگار است")
        coefs = np.zeros((s["pieces"] * dim, k + 1))
        running = const.copy()
        for j in range(s["pieces"]):
            h = s["breaks"][j + 1] - s["breaks"][j]
            for d in range(dim):
                c = s["coefs"][j * dim + d]
                # integrate descending coefs
                ic = np.zeros(k + 1)
                for i in range(k):
                    power = k - 1 - i
                    ic[i] = c[i] / (power + 1)
                ic[k] = running[d]
                coefs[j * dim + d] = ic
                running[d] = np.polyval(ic, h)
        out = {"form": "pp", "breaks": s["breaks"],
               "coefs": coefs, "order": k + 1, "dim": dim,
               "pieces": s["pieces"]}
        if orig["form"] == "B-":
            return to_struct(pp_to_b(out))
        return to_struct(out)

    def piece_roots(c, lo, hi):
        c = np.trim_zeros(np.asarray(c, float), "f")
        if len(c) < 2:
            return []
        roots = np.roots(c)
        out = []
        for r in roots:
            if abs(r.imag) < 1e-9:
                x = r.real
                if lo - 1e-9 <= x <= hi:
                    out.append(min(max(x, lo), hi))
        return out

    def b_fnmin(it, a):
        need("fnmin", a, 1, 2)
        s = as_pp(parse("fnmin", a[0]))
        if s["dim"] != 1:
            err("fnmin", "فقط اسکالر-مقدار")
        lo, hi = s["breaks"][0], s["breaks"][-1]
        if len(a) > 1:
            interv = vec("fnmin", a[1], "interv")
            if len(interv) != 2:
                err("fnmin", "interv بازهٔ [a b] است")
            lo, hi = interv
        cands = [lo, hi]
        for j in range(s["pieces"]):
            a0, b0 = s["breaks"][j], s["breaks"][j + 1]
            c = s["coefs"][j]
            dc = np.polyder(c)
            for u in piece_roots(dc, 0, b0 - a0):
                if lo <= a0 + u <= hi:
                    cands.append(a0 + u)
            for x in (a0, b0):
                if lo <= x <= hi:
                    cands.append(x)
        vals = [(float(pp_eval(s, np.array([x]))[0, 0]), x)
                for x in cands]
        # left limits at jumps inside interval
        for j in range(1, s["pieces"]):
            x = s["breaks"][j]
            if lo <= x <= hi:
                h = x - s["breaks"][j - 1]
                vals.append(
                    (float(np.polyval(s["coefs"][j - 1], h)),
                     x))
        minval, minsite = min(vals)
        return multi_out(it, [sc(minval), sc(minsite)])

    def b_fnzeros(it, a):
        need("fnzeros", a, 1, 2)
        s = as_pp(parse("fnzeros", a[0]))
        if s["dim"] != 1:
            err("fnzeros", "فقط اسکالر-مقدار")
        lo, hi = s["breaks"][0], s["breaks"][-1]
        if len(a) > 1:
            interv = vec("fnzeros", a[1], "interv")
            if len(interv) != 2:
                err("fnzeros", "interv بازهٔ [a b] است")
            lo, hi = interv
        roots = []
        for j in range(s["pieces"]):
            a0, b0 = s["breaks"][j], s["breaks"][j + 1]
            for u in piece_roots(s["coefs"][j], 0, b0 - a0):
                x = a0 + u
                if lo - 1e-9 <= x <= hi + 1e-9:
                    roots.append(x)
        roots.sort()
        dedup = []
        for r in roots:
            if not dedup or abs(r - dedup[-1]) > 1e-7:
                dedup.append(r)
        if not dedup:
            return np.zeros((2, 0))
        return np.array([dedup, dedup])

    def b_fnjmp(it, a):
        need("fnjmp", a, 2, 2)
        s = as_pp(parse("fnjmp", a[0]))
        x = vec("fnjmp", a[1], "x")
        out = np.zeros((s["dim"], len(x)))
        for i, xv in enumerate(x):
            # right value
            right = pp_eval(s, np.array([xv]))[:, 0]
            # left limit: piece ending at xv if xv is a break
            j = np.where(np.isclose(s["breaks"], xv))[0]
            if len(j) and 0 < j[0] < s["pieces"]:
                jj = j[0] - 1
                h = xv - s["breaks"][jj]
                left = np.array([
                    np.polyval(s["coefs"][jj * s["dim"] + d], h)
                    for d in range(s["dim"])])
            else:
                left = right
            out[:, i] = right - left
        return out

    def b_fncmb(it, a):
        need("fncmb", a, 2, 3)
        # forms: fncmb(f,scalar), fncmb(f,op,g),
        # fncmb(scalar,op,f) handled by swapping sign ops
        if len(a) == 2:
            s = as_pp(parse("fncmb", a[0]))
            c = scalar("fncmb", a[1], "scalar")
            out = dict(s)
            out["coefs"] = s["coefs"] * c
            return to_struct(out)
        op = text_of(a[1])
        if op not in ("+", "-", "*", "/"):
            err("fncmb", "عملگر + - * / است")
        # scalar op spline
        if sdict(a[0]) is None:
            c = scalar("fncmb", a[0], "scalar")
            s = as_pp(parse("fncmb", a[2]))
            out = dict(s)
            if op == "*":
                out["coefs"] = s["coefs"] * c
            elif op == "+":
                out["coefs"] = s["coefs"].copy()
                out["coefs"][:, -1] += c
            elif op == "-":
                out["coefs"] = -s["coefs"]
                out["coefs"][:, -1] += c
            else:
                err("fncmb", "تقسیم اسکالر بر اسپلاین "
                             "پشتیبانی نمی‌شود (مرز D5)")
            return to_struct(out)
        s = as_pp(parse("fncmb", a[0]))
        if sdict(a[2]) is None:
            c = vec("fncmb", a[2], "scalar")
            out = dict(s)
            if op == "*":
                if len(c) != 1:
                    err("fncmb", "ضرب اسکالر لازم است")
                out["coefs"] = s["coefs"] * c[0]
            elif op in ("+", "-"):
                sign = 1 if op == "+" else -1
                if len(c) == 1:
                    c = np.full(s["dim"], c[0])
                if len(c) != s["dim"]:
                    err("fncmb", "ثابت با dim ناسازگار است")
                out["coefs"] = s["coefs"].copy()
                for j in range(s["pieces"]):
                    for d in range(s["dim"]):
                        out["coefs"][j * s["dim"] + d, -1] \
                            += sign * c[d]
            else:
                if len(c) != 1 or c[0] == 0:
                    err("fncmb", "تقسیم بر اسکالر ناصفر")
                out["coefs"] = s["coefs"] / c[0]
            return to_struct(out)
        g = as_pp(parse("fncmb", a[2]))
        if s["dim"] != g["dim"]:
            err("fncmb", "dim دو اسپلاین ناسازگار است")
        # common refinement
        breaks = np.unique(np.concatenate(
            [s["breaks"], g["breaks"]]))
        lo = max(s["breaks"][0], g["breaks"][0])
        hi = min(s["breaks"][-1], g["breaks"][-1])
        breaks = breaks[(breaks >= lo) & (breaks <= hi)]
        if len(breaks) < 2:
            err("fncmb", "بازهٔ مشترک تهی است")
        sr = refine_pp(s, breaks)
        gr = refine_pp(g, breaks)
        # restrict to common breaks
        def restrict(r):
            keep = [j for j in range(r["pieces"])
                    if r["breaks"][j] >= lo - 1e-12
                    and r["breaks"][j + 1] <= hi + 1e-12]
            coefs = np.vstack([
                r["coefs"][j * r["dim"]:(j + 1) * r["dim"]]
                for j in keep])
            return coefs
        sc_, gc_ = restrict(sr), restrict(gr)
        dim = s["dim"]
        pieces = len(breaks) - 1
        if op in ("+", "-"):
            k = max(s["order"], g["order"])
            def pad(c, kk):
                return np.hstack(
                    [np.zeros((c.shape[0], k - kk)), c])
            coefs = pad(sc_, s["order"]) + \
                (1 if op == "+" else -1) * \
                pad(gc_, g["order"])
            order = k
        elif op == "*":
            if dim != 1:
                err("fncmb", "ضرب فقط dim=1 (مرز D5)")
            order = s["order"] + g["order"] - 1
            coefs = np.zeros((pieces, order))
            for j in range(pieces):
                coefs[j] = np.convolve(sc_[j], gc_[j])
        else:
            err("fncmb", "تقسیم دو اسپلاین پشتیبانی "
                         "نمی‌شود (مرز D5)")
        return pp_struct(breaks, coefs, dim)

    # ---------- collocation / curve points ----------
    def b_spcol(it, a):
        need("spcol", a, 3, 4)
        knots = vec("spcol", a[0], "knots")
        k = posint("spcol", a[1], "k")
        tau = vec("spcol", a[2], "tau")
        if len(a) > 3:
            flag = text_of(a[3])
            if flag != "slvblk":
                err("spcol", "پرچم فقط slvblk است")
            # dense matrix returned anyway (D6)
        if np.any(np.diff(knots) < 0) or \
                len(knots) - k < 1:
            err("spcol", "knots ناسازگار است")
        return basis_matrix(knots, k, tau, deriv_orders(tau))

    def b_spcrv(it, a):
        need("spcrv", a, 1, 2)
        coefs = mat("spcrv", a[0], "coefs")
        k = posint("spcrv", a[1], "k") if len(a) > 1 else 4
        n = coefs.shape[1]
        if k > n:
            err("spcrv", "مرتبه از شمار نقاط بیشتر است")
        breaks = np.linspace(0, 1, n - k + 2)
        knots = augknt_core(breaks, k)
        # subdivision-like sampling (D7: count differs)
        m = max(10 * (n - k + 1), 20)
        x = np.linspace(0, 1, m)
        A = basis_matrix(knots, k, x)
        return coefs @ A.T

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("spmak", b_spmak,
        "sp = spmak(knots,coefs)\nساخت B-form از گره و "
        "ضریب.\nمثال: o=spmak(1:10,3:8); s=o.order")
    reg("ppmak", b_ppmak,
        "pp = ppmak(breaks,coefs)\nساخت ppform از شکست و "
        "ضریب.\nمثال: o=ppmak([0 1],[0 1]); s=o.order")
    reg("spapi", b_spapi,
        "sp = spapi(knots,x,y) یا spapi(k,x,y)\nدرون‌یابی "
        "اسپلاین B-form.\nمثال: o=spapi(2,[0 1 2],[0 1 0]);"
        " s=o.order")
    reg("spap2", b_spap2,
        "sp = spap2(knots,k,x,y)\nتقریب کمترین مربعات "
        "اسپلاین.\nمثال: o=spap2(1,2,[0 1 2],[0 1 2]);"
        " s=o.coefs(1)")
    reg("spaps", b_spaps,
        "[sp,values,rho] = spaps(x,y,tol)\nهموارساز مکعبی "
        "با تلرانس.\nمثال: o=spaps([0 1 2 3],[0 1 0 1],0.1);"
        " s=o.order", (-1, 3))
    reg("csapi", b_csapi,
        "pp = csapi(x,y)\nدرون‌یاب مکعبی not-a-knot. "
        "\nمثال: o=csapi([0 1 2],[0 1 0]); s=o.pieces")
    reg("cscvn", b_cscvn,
        "pp = cscvn(points)\nمنحنی مکعبی پارامتری از نقاط. "
        "\nمثال: o=cscvn([0 1 1;0 0 1]); s=o.dim")
    reg("augknt", b_augknt,
        "[knots,addl] = augknt(breaks,k,mults)\nافزودن "
        "چندگانگی دو سر گره‌ها.\nمثال: s=augknt([0 1 2],4);"
        " s=s(2)", (-1, 2))
    reg("aveknt", b_aveknt,
        "tau = aveknt(t,k)\nمیانگین‌های Greville گره‌ها. "
        "\nمثال: s=aveknt([0 0 1 2 2],3); s=s(2)")
    reg("brk2knt", b_brk2knt,
        "knots = brk2knt(breaks,mults)\nشکست و چندگانگی به "
        "گره.\nمثال: s=brk2knt([0 1],[2 2]); s=s(3)")
    reg("knt2brk", b_knt2brk,
        "[breaks,mults] = knt2brk(knots)\nگره به شکست و "
        "چندگانگی.\nمثال: [b,m]=knt2brk([0 0 1 1]); s=m(1)",
        (-1, 2))
    reg("knt2mlt", b_knt2mlt,
        "mlt = knt2mlt(knots)\nچندگانگی هر گره. "
        "\nمثال: s=knt2mlt([0 0 1]); s=s(1)")
    reg("aptknt", b_aptknt,
        "[knots,k] = aptknt(tau,k)\nگرهٔ پذیرفتنی برای "
        "درون‌یابی.\nمثال: s=aptknt([0 1 2 3],4); s=s(2)",
        (-1, 2))
    reg("fnbrk", b_fnbrk,
        "part = fnbrk(f,part)\nبخش فرم اسپلاین. "
        "\nمثال: s=fnbrk(spmak([0 0 1 1],[0 1]),'order')",
        (-1, 5))
    reg("fn2fm", b_fn2fm,
        "g = fn2fm(f,form)\nتبدیل فرم اسپلاین به pp یا B-. "
        "\nمثال: o=fn2fm(spmak([0 0 1 1],[0 1]),'pp');"
        " s=o.pieces")
    reg("fncmb", b_fncmb,
        "g = fncmb(f,op,h)\nحساب اسپلاین‌ها و اسکالر. "
        "\nمثال: o=fncmb(csapi([0 1],[0 1]),-1);"
        " s=o.coefs(4)")
    reg("fnint", b_fnint,
        "g = fnint(f,const)\nانتگرال اسپلاین. "
        "\nمثال: o=fnint(ppmak([0 1],[0 1])); s=o.order")
    reg("fnmin", b_fnmin,
        "[minval,minsite] = fnmin(f,interv)\nکمینهٔ اسپلاین "
        "در بازه.\nمثال: [v,x]=fnmin(csapi([0 1 2],"
        "[0 -1 0])); s=v", (-1, 2))
    reg("fnzeros", b_fnzeros,
        "z = fnzeros(f,interv)\nریشه‌های اسپلاین در بازه. "
        "\nمثال: s=fnzeros(ppmak([0 2],[1 -1])); s=s(1)")
    reg("fnjmp", b_fnjmp,
        "j = fnjmp(f,x)\nپرش f(x+)-f(x-) در x. "
        "\nمثال: s=fnjmp(ppmak([0 1 2],[0 0;0 1]),1)")
    reg("fnrfn", b_fnrfn,
        "g = fnrfn(f,breaks)\nپالایش افراز اسپلاین. "
        "\nمثال: o=fnrfn(csapi([0 2],[0 1]),1); s=o.pieces")
    reg("fnxtr", b_fnxtr,
        "g = fnxtr(f,interv)\nبرون‌یابی اسپلاین به بازه. "
        "\nمثال: o=fnxtr(ppmak([0 1],[1 0]),[-1 2]);"
        " s=o.pieces")
    reg("spcol", b_spcol,
        "A = spcol(knots,k,tau)\nماتریس هم‌مکانی B-spline. "
        "\nمثال: s=spcol([0 0 1 1],2,[0.5]); s=s(1)")
    reg("spcrv", b_spcrv,
        "points = spcrv(coefs,k)\nنقاط منحنی B-spline از "
        "نقاط کنترل.\nمثال: o=spcrv([0 1 2;0 1 0],3);"
        " s=o(1,1)")
    return S
