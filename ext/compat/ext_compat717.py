# -*- coding: utf-8 -*-
"""گام ۷۱۷ — سازگاری Curve Fitting Toolbox: نقص‌های
D1 تا D8 گام ۷۱۴ (fuzz714-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz714؛ mr.py دست نخورد.
۳ نام تازهٔ مستند (fnplt و slvblk و rpmak؛ غیبت هر سه
پیش از ساخت در برابر mr.BUILTINS با جمع کل ۵۶۶۲
راستی‌آزمایی شد) و ۱۴ override (fnval و fnder و spapi
و spap2 و spaps و cscvn و fnbrk و fn2fm و fncmb و
fnint و fnzeros و fnrfn و fnxtr و spcol). قراردادها از
صفحات رسمی MathWorks Curve Fitting Toolbox: fnval و
fnder روی همهٔ فرم‌ها؛ fnplt(f,interv) نقاط منحنی؛
rpmak(breaks,coefs,dim) pp گویا با سطر مخرج در هر
قطعه؛ slvblk(A,b) حل دستگاه بلوکی spcol با پرچم
'slvblk'؛ spapi و spap2 شبکه‌ای با سلول گره و سایت؛
spaps برداری و rho پارامتر هموارسازی؛ fnzeros بازهٔ
براکت؛ fncmb تقسیم به فرم گویا rB و حفظ فرم ورودی؛
fnbrk(f) نام فرم؛ cscvn باز با شرط طبیعی و بسته
دوره‌ای؛ fnxtr با مرتبهٔ برون‌یابی.
حدس‌های برچسب‌خورده: جهت‌گیری ماتریس مقدارهای شبکه‌ای
(z(i,j) در (x(i),y(j)))، چیدمان دقیق بلوک slvblk و
پهنای دقیق براکت fnzeros و شمار پیش‌فرض نقاط fnplt و
مقیاس rho در spaps (اینجا rho=1/lambda، وزن داده در
هدف rho*SSE+roughness) و گره‌های spap2(l,k,x,y) از
aptknt روی زیرتوالی هم‌فاصلهٔ x و معنای مرتبه در fnxtr
(برش تیلور قطعهٔ انتهایی تا درجهٔ order-1) با متلب
زنده وریفای نشده‌اند.
D1 نیمه‌بسته: fnval و fnder روی B- و rB و rp و
شبکه‌ای دوسویه و spapi و spap2 سلولی؛ stform و rSt و
tpapi و tpaps مرز ماند و سنجاق دارد.
D2 نیمه‌بسته: pp به B کمینه با چندگانگی از پیوستگی
واقعی هر شکست (csapi سه‌سایتی number=5) و fnrfn و
fnint روی B- دقیق؛ سنجاق ۷۱۴ برداشته شد.
D3 نیمه‌بسته: spaps با dim>1 و rho=1/lambda و
گره‌های spap2(l,...) از aptknt زیرتوالی؛ سنجاق
برداری برداشته شد و مقیاس rho حدس ماند.
D4 نیمه‌بسته: fnzeros براکت با پهنای مثبت و fnxtr
مرتبه‌ای؛ سنجاق براکت برداشته شد و پهنای دقیق حدس
ماند.
D5 نیمه‌بسته: تقسیم اسپلاین به rB گویا با fnval دقیق
و ضرب dim>1 مؤلفه‌ای و حفظ فرم؛ سنجاق تقسیم
برداشته شد و تقسیم dim>1 و مشتق rB مرز ماند.
D6 نیمه‌بسته: spcol با 'slvblk' فرم بلوکی و slvblk
حل‌کنندهٔ آن؛ سنجاق برداشته شد و چیدمان دقیق متلب و
bkbrk مرز ماند.
D7 نیمه‌بسته: cscvn باز طبیعی و بسته دوره‌ای؛
spcrv همان نمونه‌برداری ماند و سنجاق شمار نقاطش در
۷۱۴ و نگهبان هست.
D8 نیمه‌بسته: fnbrk(f) نام فرم و چندخروجی بخش‌ها؛
knt2mlt هم‌طول بردار گره ماند (با مثال مستند
سازگار)؛ سنجاق fnbrk برداشته شد.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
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
        if a.ndim != 2 or np.any(~np.isfinite(a)):
            err(name, f"{what} دوبعدی متناهی لازم است")
        return a

    def vec(name, v, what="ورودی"):
        return mat(name, v, what).ravel()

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

    def cell_items(v):
        if isinstance(v, CellArray):
            return [c for r in v.data for c in r]
        return None

    # ---------- representations ----------
    def b_struct(knots, coefs, form="B-"):
        knots = np.asarray(knots, float).ravel()
        coefs = np.atleast_2d(np.asarray(coefs, float))
        dim = coefs.shape[0] - 1 if form == "rB" \
            else coefs.shape[0]
        return struct_of({
            "form": form, "knots": row(knots),
            "coefs": coefs, "number": sc(coefs.shape[1]),
            "order": sc(len(knots) - coefs.shape[1]),
            "dim": sc(dim)})

    def pp_struct(breaks, coefs, dim=1, form="pp"):
        breaks = np.asarray(breaks, float).ravel()
        coefs = np.atleast_2d(np.asarray(coefs, float))
        return struct_of({
            "form": form, "breaks": row(breaks),
            "coefs": coefs, "pieces": sc(len(breaks) - 1),
            "order": sc(coefs.shape[1]), "dim": sc(dim)})

    def tensor_struct(knots_list, coefs, orders):
        return struct_of({
            "form": "B-",
            "knots": CellArray([[row(k) for k in knots_list]]),
            "coefs": np.asarray(coefs, float),
            "number": row([c.shape[1] if False else
                           len(knots_list[i]) - orders[i]
                           for i, c in enumerate(
                               [0, 0])]),
            "order": row(orders), "dim": sc(1)})

    def parse(name, v):
        d = sdict(v)
        if d is None or "form" not in d:
            err(name, "ساختار اسپلاین لازم است")
        form = d["form"]
        if form in ("B-", "rB") and \
                isinstance(d.get("knots"), CellArray):
            ks = [np.asarray(c, float).ravel()
                  for c in cell_items(d["knots"])]
            orders = np.asarray(d["order"], float).ravel()
            return {"form": "tensor", "knots": ks,
                    "coefs": np.asarray(d["coefs"], float),
                    "order": [int(o) for o in orders],
                    "dim": 1,
                    "number": [len(ks[i]) - int(orders[i])
                               for i in range(len(ks))]}
        if form in ("B-", "rB"):
            knots = np.asarray(d["knots"], float).ravel()
            coefs = np.atleast_2d(np.asarray(d["coefs"], float))
            order = len(knots) - coefs.shape[1]
            if order < 1 or np.any(np.diff(knots) < 0):
                err(name, "B-form ناسازگار است")
            dim = coefs.shape[0] - 1 if form == "rB" \
                else coefs.shape[0]
            return {"form": form, "knots": knots,
                    "coefs": coefs, "order": order,
                    "dim": dim, "number": coefs.shape[1]}
        if form in ("pp", "rp"):
            breaks = np.asarray(d["breaks"], float).ravel()
            coefs = np.atleast_2d(np.asarray(d["coefs"], float))
            dim = int(np.asarray(d["dim"]).ravel()[0]) \
                if "dim" in d else 1
            pieces = len(breaks) - 1
            rows = pieces * (dim + 1) if form == "rp" \
                else pieces * dim
            if pieces < 1 or np.any(np.diff(breaks) <= 0) \
                    or coefs.shape[0] != rows:
                err(name, "ppform ناسازگار است")
            return {"form": form, "breaks": breaks,
                    "coefs": coefs, "order": coefs.shape[1],
                    "dim": dim, "pieces": pieces}
        err(name, f"فرم {form} پشتیبانی نمی‌شود (مرز D1)")

    def to_struct(s):
        if s["form"] in ("B-", "rB"):
            return b_struct(s["knots"], s["coefs"], s["form"])
        if s["form"] == "tensor":
            return tensor_struct(s["knots"], s["coefs"],
                                 s["order"])
        return pp_struct(s["breaks"], s["coefs"], s["dim"],
                         s["form"])

    def basis_matrix(knots, k, x, derivs=None):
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
                vals = bs(x) if r == 0 else \
                    bs.derivative(int(r))(x) if r < k \
                    else np.zeros(len(x))
                sel = derivs == r
                A[sel, j] = vals[sel]
        return A

    def deriv_orders(x):
        seen, out = {}, []
        for v in x:
            r = seen.get(v, 0)
            out.append(r)
            seen[v] = r + 1
        return np.array(out, int)

    def b_eval(s, x):
        A = basis_matrix(s["knots"], s["order"], x)
        vals = s["coefs"] @ A.T
        if s["form"] == "rB":
            return vals[:-1] / vals[-1]
        return vals

    def pp_eval(s, x):
        x = np.asarray(x, float).ravel()
        breaks, coefs = s["breaks"], s["coefs"]
        dim, k = s["dim"], s["order"]
        idx = np.clip(np.searchsorted(breaks, x,
                                      side="right") - 1,
                      0, s["pieces"] - 1)
        stride = dim + 1 if s["form"] == "rp" else dim
        rows = dim + 1 if s["form"] == "rp" else dim
        out = np.zeros((rows, len(x)))
        for d in range(rows):
            c = coefs[idx * stride + d]
            dx = x - breaks[idx]
            val = np.zeros(len(x))
            for j in range(k):
                val = val * dx + c[:, j]
            out[d] = val
        if s["form"] == "rp":
            return out[:-1] / out[-1]
        return out

    def eval_spline(s, x):
        if s["form"] in ("B-", "rB"):
            return b_eval(s, x)
        return pp_eval(s, x)

    def b_to_pp(s):
        from scipy.interpolate import PPoly
        if s["form"] == "rB":
            err("fn2fm", "تبدیل rB به pp دقیق نیست (مرز D5)")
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
            for j, i in enumerate(keep):
                coefs[j * s["dim"] + d] = pp.c[:, i]
        return {"form": "pp", "breaks": breaks,
                "coefs": coefs, "order": k,
                "dim": s["dim"], "pieces": pieces}

    def pp_to_b(s):
        # minimal knots: interior multiplicity from actual
        # continuity at each break (D2 fix)
        breaks, k, dim = s["breaks"], s["order"], s["dim"]
        mults = [k]
        for j in range(1, s["pieces"]):
            h = breaks[j] - breaks[j - 1]
            cont = -1
            for r in range(k):
                left = np.polyval(
                    np.polyder(s["coefs"][(j - 1) * dim], r), h) \
                    if dim == 1 else None
                if dim > 1:
                    ok = all(abs(np.polyval(np.polyder(
                        s["coefs"][(j - 1) * dim + d], r), h)
                        - np.polyval(np.polyder(
                            s["coefs"][j * dim + d], r), 0))
                        < 1e-9 for d in range(dim))
                else:
                    ok = abs(left - np.polyval(
                        np.polyder(s["coefs"][j * dim], r), 0)) \
                        < 1e-9
                if ok:
                    cont = r
                else:
                    break
            mults.append(min(k, max(1, k - 1 - cont)))
        mults.append(k)
        knots = np.concatenate(
            [[b] * m for b, m in zip(breaks, mults)])
        number = len(knots) - k
        pts = []
        for j in range(s["pieces"]):
            a, b = breaks[j], breaks[j + 1]
            for m in range(k + 2):
                u = 0.5 * (1 - math.cos(
                    math.pi * (m + 0.5) / (k + 2)))
                pts.append(a + (b - a) * u)
        pts = np.array(pts)
        A = basis_matrix(knots, k, pts)
        vals = pp_eval(s, pts)
        coefs, *_ = np.linalg.lstsq(A, vals.T, rcond=None)
        return {"form": "B-", "knots": knots,
                "coefs": coefs.T, "order": k, "dim": dim,
                "number": number}

    def as_pp(s):
        return s if s["form"] == "pp" else b_to_pp(s)

    def as_b(s):
        return s if s["form"] == "B-" else pp_to_b(s)

    def refine_b(s, new_knots):
        # insert only multiplicities not already present
        extra = []
        for v in np.unique(new_knots):
            have = int(np.sum(s["knots"] == v))
            want = int(np.sum(np.asarray(new_knots) == v))
            extra += [v] * max(0, want - have)
        knots = np.sort(np.concatenate(
            [s["knots"], np.array(extra, float)]))
        k = s["order"]
        breaks = np.unique(knots)
        pts = []
        for j in range(len(breaks) - 1):
            a, b = breaks[j], breaks[j + 1]
            for m in range(k + 2):
                u = 0.5 * (1 - math.cos(
                    math.pi * (m + 0.5) / (k + 2)))
                pts.append(a + (b - a) * u)
        pts = np.array(pts)
        A = basis_matrix(knots, k, pts)
        vals = b_eval(s, pts)
        coefs, *_ = np.linalg.lstsq(A, vals.T, rcond=None)
        return {"form": "B-", "knots": knots,
                "coefs": coefs.T, "order": k,
                "dim": s["dim"], "number": len(knots) - k}

    def interval_of(s):
        if s["form"] in ("pp", "rp"):
            return s["breaks"][0], s["breaks"][-1]
        k = s["order"]
        return s["knots"][k - 1], s["knots"][-k]

    def augknt_core(knots, k):
        knots = np.sort(np.asarray(knots, float).ravel())
        breaks, counts = np.unique(knots, return_counts=True)
        out = [breaks[0]] * k
        for b, m in zip(breaks[1:-1], counts[1:-1]):
            out += [b] * int(m)
        out += [breaks[-1]] * k
        return np.array(out, float)

    def aveknt_core(t, k):
        t = np.asarray(t, float).ravel()
        if k == 1:
            return t.copy()
        n = len(t) - k
        return np.array([np.mean(t[i + 1:i + k])
                         for i in range(n)])

    def aptknt_core(tau, k):
        tau = np.asarray(tau, float).ravel()
        k = min(k, len(tau))
        if k <= 1:
            return tau.copy(), k
        inner = aveknt_core(tau, k) if len(tau) > k \
            else np.zeros(0)
        return augknt_core(np.concatenate(
            [[tau[0]], inner, [tau[-1]]]), k), k

    def data_xy(name, x, y):
        x = vec(name, x, "x")
        ym = mat(name, y, "y")
        if ym.shape[1] != len(x):
            if ym.size == len(x):
                ym = row(ym)
            else:
                err(name, "اندازهٔ x و y ناسازگار است")
        return x, ym

    def shift_coefs(c, dx):
        c = np.asarray(c, float)
        asc = c[::-1]
        out = np.zeros(len(c))
        for i in range(len(c)):
            for j in range(i, len(c)):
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

    # ---------- fnval / fnder / fnplt ----------
    def b_fnval(it, a):
        need("fnval", a, 2, 2)
        s = parse("fnval", a[0])
        if s["form"] == "tensor":
            items = cell_items(a[1])
            if items is not None:
                xs = [vec("fnval", c, "sites") for c in items]
                A1 = basis_matrix(s["knots"][0],
                                  s["order"][0], xs[0])
                A2 = basis_matrix(s["knots"][1],
                                  s["order"][1], xs[1])
                return A1 @ s["coefs"] @ A2.T
            pts = mat("fnval", a[1], "sites")
            if pts.shape[0] != 2:
                err("fnval", "نقاط شبکه‌ای 2xn است")
            A1 = basis_matrix(s["knots"][0], s["order"][0],
                              pts[0])
            A2 = basis_matrix(s["knots"][1], s["order"][1],
                              pts[1])
            return row(np.sum((A1 @ s["coefs"]) * A2, axis=1))
        x = mat("fnval", a[1], "x")
        vals = eval_spline(s, x.ravel())
        if s["dim"] == 1:
            return vals.reshape(x.shape)
        return vals

    def b_fnder(it, a):
        need("fnder", a, 1, 2)
        s = parse("fnder", a[0])
        if s["form"] in ("rB", "rp"):
            err("fnder", "مشتق فرم گویا مرز D5 است")
        if s["form"] == "tensor":
            orders = vec("fnder", a[1], "order") \
                if len(a) > 1 else np.array([1.0, 0.0])
            from scipy.interpolate import BSpline
            coefs = s["coefs"]
            knots = list(s["knots"])
            ords = list(s["order"])
            for axis in range(2):
                for _ in range(int(orders[axis])):
                    # differentiate along axis via 1-D splines
                    if axis == 0:
                        cols = []
                        for j in range(coefs.shape[1]):
                            bs = BSpline(knots[0], coefs[:, j],
                                         ords[0] - 1)
                            d = bs.derivative(1)
                            cols.append(d.c[:len(d.t)-d.k-1])
                            new_t = d.t
                        coefs = np.array(cols).T
                        knots[0] = new_t
                    else:
                        rows_ = []
                        for i in range(coefs.shape[0]):
                            bs = BSpline(knots[1], coefs[i],
                                         ords[1] - 1)
                            d = bs.derivative(1)
                            rows_.append(d.c[:len(d.t)-d.k-1])
                            new_t = d.t
                        coefs = np.array(rows_)
                        knots[1] = new_t
                    ords[axis] -= 1
            return tensor_struct(knots, coefs, ords)
        k = posint("fnder", a[1], "k") if len(a) > 1 else 1
        if s["form"] == "B-":
            from scipy.interpolate import BSpline
            rows_ = []
            new_t = None
            for d in range(s["dim"]):
                bs = BSpline(s["knots"], s["coefs"][d],
                             s["order"] - 1)
                dd = bs.derivative(k)
                rows_.append(dd.c[:len(dd.t)-dd.k-1])
                new_t = dd.t
            return b_struct(new_t, np.array(rows_))
        # pp derivative
        if k >= s["order"]:
            return pp_struct(s["breaks"],
                             np.zeros((s["pieces"] * s["dim"],
                                       1)), s["dim"])
        out = s["coefs"].copy()
        for _ in range(k):
            powers = np.arange(out.shape[1] - 1, 0, -1)
            out = out[:, :-1] * powers
        return pp_struct(s["breaks"], out, s["dim"])

    def b_fnplt(it, a):
        need("fnplt", a, 1, 3)
        s = parse("fnplt", a[0])
        if s["form"] == "tensor":
            err("fnplt", "شبکه‌ای مرز D1 است")
        lo, hi = interval_of(s)
        n = 101
        for v in a[1:]:
            if text_of(v) is not None:
                continue
            vv = vec("fnplt", v, "interv")
            if len(vv) == 2:
                lo, hi = vv
            elif len(vv) == 1:
                n = int(vv[0])
        x = np.linspace(lo, hi, n)
        vals = eval_spline(s, x)
        if s["dim"] == 1:
            return np.vstack([x, vals])
        return vals

    def b_rpmak(it, a):
        need("rpmak", a, 2, 3)
        breaks = vec("rpmak", a[0], "breaks")
        coefs = mat("rpmak", a[1], "coefs")
        dim = posint("rpmak", a[2], "dim") \
            if len(a) > 2 else 1
        if len(breaks) < 2 or np.any(np.diff(breaks) <= 0) \
                or coefs.shape[0] != (len(breaks) - 1) * (dim + 1):
            err("rpmak", "breaks و coefs ناسازگار است")
        return pp_struct(breaks, coefs, dim, "rp")

    # ---------- spapi / spap2 (incl. gridded) ----------
    def tensor_solve(name, a, least):
        knots_in = cell_items(a[0])
        sites_in = cell_items(a[2] if least else a[1])
        if knots_in is None or sites_in is None or \
                len(sites_in) != 2:
            err(name, "سلول گره و سایت لازم است")
        xs = [vec(name, c, "sites") for c in sites_in]
        z = mat(name, a[3] if least else a[2], "values")
        if z.shape == (len(xs[1]), len(xs[0])) and \
                z.shape != (len(xs[0]), len(xs[1])):
            z = z.T
        if z.shape != (len(xs[0]), len(xs[1])):
            err(name, "اندازهٔ مقدارهای شبکه‌ای ناسازگار است")
        knots, orders = [], []
        for i in range(2):
            kv = vec(name, knots_in[i], "knots")
            if kv.size == 1:
                kn, k = aptknt_core(xs[i], int(kv[0]))
            elif least:
                k = int(vec(name, a[1], "k")[i]) \
                    if mat(name, a[1]).size > 1 else \
                    posint(name, a[1], "k")
                kn = kv
            else:
                kn = kv
                k = len(kn) - len(xs[i])
            knots.append(kn)
            orders.append(k)
        A = [basis_matrix(knots[i], orders[i], xs[i])
             for i in range(2)]
        if least:
            C = np.linalg.pinv(A[0]) @ z @ \
                np.linalg.pinv(A[1]).T
        else:
            C = np.linalg.solve(A[0], z)
            C = np.linalg.solve(A[1], C.T).T
        return tensor_struct(knots, C, orders)

    def b_spapi(it, a):
        need("spapi", a, 3, 3)
        if cell_items(a[0]) is not None or \
                cell_items(a[1]) is not None:
            return tensor_solve("spapi", a, False)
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
            err("spapi", "شرایط Schoenberg-Whitney برقرار نیست")
        return b_struct(knots, coefs)

    def b_spap2(it, a):
        need("spap2", a, 4, 5)
        if cell_items(a[0]) is not None or \
                cell_items(a[2]) is not None:
            return tensor_solve("spap2", a, True)
        k = posint("spap2", a[1], "k")
        x, y = data_xy("spap2", a[2], a[3])
        first = mat("spap2", a[0], "knots")
        if first.size == 1:
            pieces = posint("spap2", a[0], "l")
            # D3 fix: aptknt on an equally spaced
            # subsequence of x (labelled guess)
            m = min(len(x), pieces + k - 1)
            idx = np.unique(np.round(np.linspace(
                0, len(x) - 1, m)).astype(int))
            knots, _ = aptknt_core(x[idx], k)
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

    # ---------- spaps (vector dim, rho=1/lambda) ----------
    def b_spaps(it, a):
        need("spaps", a, 2, 4)
        x, y = data_xy("spaps", a[0], a[1])
        dim = y.shape[0]
        tol = scalar("spaps", a[2], "tol") \
            if len(a) > 2 else None
        w = np.ones(len(x))
        if len(a) > 3:
            w = vec("spaps", a[3], "w")
            if len(w) != len(x) or np.any(w <= 0):
                err("spaps", "w ناسازگار است")
        order = np.argsort(x)
        x, y, w = x[order], y[:, order], w[order]
        if tol is not None and tol > 0:
            Xl = np.vstack([x, np.ones(len(x))]).T
            coef_l, *_ = np.linalg.lstsq(
                Xl * np.sqrt(w)[:, None],
                (y * np.sqrt(w)).T, rcond=None)
            vals_l = (Xl @ coef_l).T
            if tol >= float(np.sum(w * (y - vals_l) ** 2)):
                coefs = np.zeros((dim, 4))
                coefs[:, 2] = coef_l[0]
                coefs[:, 3] = coef_l[1] - coef_l[0] * x[0]
                line = {"form": "pp",
                        "breaks": np.array([x[0], x[-1]]),
                        "coefs": coefs, "order": 4,
                        "dim": dim, "pieces": 1}
                return multi_out(it, [
                    to_struct(pp_to_b(line)), vals_l, sc(0.0)])
        knots = augknt_core(x, 4)
        A = basis_matrix(knots, 4, x)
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
        rhs = AtW @ y.T

        def solve_lam(lam):
            c = np.linalg.solve(M + lam * P, rhs)
            r = y.T - A @ c
            return c, float(np.sum(w[:, None] * r * r))

        if tol is None or tol <= 0:
            c, _ = solve_lam(0.0)
            rho = np.inf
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
            c, _ = solve_lam(lam)
            rho = 1.0 / lam if lam > 0 else np.inf
        return multi_out(it, [b_struct(knots, c.T),
                              (A @ c).T, sc(rho)])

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
        from scipy.interpolate import CubicSpline
        if n == 2:
            coefs = np.zeros((dim, 4))
            coefs[:, 2] = (pts[:, 1] - pts[:, 0]) / t[1]
            coefs[:, 3] = pts[:, 0]
        else:
            bc = "periodic" if closed else "natural"
            coefs = np.zeros(((n - 1) * dim, 4))
            for d in range(dim):
                cs = CubicSpline(t, pts[d], bc_type=bc,
                                 extrapolate=True)
                for j in range(n - 1):
                    coefs[j * dim + d] = cs.c[:, j]
        return pp_struct(t, coefs, dim)

    # ---------- postprocessing ----------
    def b_fnbrk(it, a):
        need("fnbrk", a, 1, 2)
        s = parse("fnbrk", a[0])
        if s["form"] == "tensor":
            parts = {"form": "B-", "order": row(s["order"]),
                     "dim": sc(1),
                     "knots": CellArray(
                         [[row(k) for k in s["knots"]]]),
                     "coefs": s["coefs"],
                     "number": row(s["number"])}
            order_parts = [parts["knots"], s["coefs"],
                           row(s["number"]), row(s["order"]),
                           sc(1)]
        elif s["form"] in ("B-", "rB"):
            lo, hi = interval_of(s)
            parts = {"form": s["form"],
                     "order": sc(s["order"]),
                     "dim": sc(s["dim"]),
                     "interv": row([lo, hi]),
                     "interval": row([lo, hi]),
                     "knots": row(s["knots"]),
                     "coefs": s["coefs"],
                     "number": sc(s["number"])}
            order_parts = [row(s["knots"]), s["coefs"],
                           sc(s["number"]), sc(s["order"]),
                           sc(s["dim"])]
        else:
            lo, hi = interval_of(s)
            parts = {"form": s["form"],
                     "order": sc(s["order"]),
                     "dim": sc(s["dim"]),
                     "interv": row([lo, hi]),
                     "interval": row([lo, hi]),
                     "breaks": row(s["breaks"]),
                     "coefs": s["coefs"],
                     "pieces": sc(s["pieces"])}
            order_parts = [row(s["breaks"]), s["coefs"],
                           sc(s["pieces"]), sc(s["order"]),
                           sc(s["dim"])]
        if len(a) == 1:
            requested = it._nout_stack[-1] \
                if getattr(it, "_nout_stack", None) else 1
            if requested <= 1:
                return parts["form"]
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
            if s["form"] == "rB":
                return to_struct(s)
            return to_struct(as_b(s))
        if form == "pp":
            return to_struct(as_pp(s))
        if form == "rB":
            b = as_b(s) if s["form"] != "rB" else s
            if s["form"] == "rB":
                return to_struct(s)
            coefs = np.vstack([b["coefs"],
                               np.ones((1, b["number"]))])
            return b_struct(b["knots"], coefs, "rB")
        err("fn2fm", "فرم مقصد pp یا B- یا rB است (مرز D1)")

    def b_fnrfn(it, a):
        need("fnrfn", a, 2, 2)
        s = parse("fnrfn", a[0])
        extra = vec("fnrfn", a[1], "breaks")
        if s["form"] == "B-":
            return to_struct(refine_b(s, extra))
        return to_struct(refine_pp(as_pp(s), extra))

    def b_fnxtr(it, a):
        need("fnxtr", a, 1, 3)
        orig = parse("fnxtr", a[0])
        s = as_pp(orig)
        lo0, hi0 = s["breaks"][0], s["breaks"][-1]
        interv = None
        order = None
        for v in a[1:]:
            vv = vec("fnxtr", v, "interv")
            if len(vv) == 2:
                interv = vv
            elif len(vv) == 1:
                order = int(vv[0])
            else:
                err("fnxtr", "interv بازهٔ [a b] است")
        if interv is None:
            lo = lo0 - (s["breaks"][1] - lo0)
            hi = hi0 + (hi0 - s["breaks"][-2])
            interv = np.array([lo, hi])
        if interv[1] <= interv[0]:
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
                c = shift_coefs(
                    s["coefs"][old * dim + d],
                    breaks[j] - s["breaks"][old])
                if order is not None and \
                        (breaks[j + 1] <= lo0 or
                         breaks[j] >= hi0):
                    # truncate Taylor at the endpoint to
                    # degree order-1 (labelled guess)
                    end = lo0 if breaks[j + 1] <= lo0 else hi0
                    ce = shift_coefs(
                        s["coefs"][old * dim + d],
                        end - s["breaks"][old])
                    keep = max(1, min(order, s["order"]))
                    ce[:s["order"] - keep] = 0.0
                    c = shift_coefs(ce, breaks[j] - end)
                coefs[j * dim + d] = c
        out = {"form": "pp", "breaks": breaks,
               "coefs": coefs, "order": s["order"],
               "dim": dim, "pieces": len(breaks) - 1}
        if orig["form"] == "B-":
            return to_struct(pp_to_b(out))
        return pp_struct(breaks, coefs, dim)

    def b_fnint(it, a):
        need("fnint", a, 1, 2)
        orig = parse("fnint", a[0])
        if orig["form"] in ("rB", "rp", "tensor"):
            err("fnint", "انتگرال فرم گویا/شبکه‌ای مرز D5 است")
        const = np.zeros(orig["dim"])
        if len(a) > 1:
            cv = vec("fnint", a[1], "const")
            if len(cv) == 1:
                const[:] = cv[0]
            elif len(cv) == orig["dim"]:
                const = cv
            else:
                err("fnint", "const ناسازگار است")
        if orig["form"] == "B-":
            from scipy.interpolate import BSpline
            rows_ = []
            new_t = None
            for d in range(orig["dim"]):
                bs = BSpline(orig["knots"], orig["coefs"][d],
                             orig["order"] - 1)
                anti = bs.antiderivative()
                c = anti.c[:len(anti.t)-anti.k-1] + const[d] - anti(
                    orig["knots"][orig["order"] - 1])
                rows_.append(c)
                new_t = anti.t
            return b_struct(new_t, np.array(rows_))
        s = orig
        dim, k = s["dim"], s["order"]
        coefs = np.zeros((s["pieces"] * dim, k + 1))
        running = const.copy()
        for j in range(s["pieces"]):
            h = s["breaks"][j + 1] - s["breaks"][j]
            for d in range(dim):
                c = s["coefs"][j * dim + d]
                ic = np.zeros(k + 1)
                for i in range(k):
                    ic[i] = c[i] / (k - i)
                ic[k] = running[d]
                coefs[j * dim + d] = ic
                running[d] = np.polyval(ic, h)
        return pp_struct(s["breaks"], coefs, dim)

    def piece_roots(c, lo, hi):
        c = np.trim_zeros(np.asarray(c, float), "f")
        if len(c) < 2:
            return []
        out = []
        for r in np.roots(c):
            if abs(r.imag) < 1e-9 and lo - 1e-9 <= r.real <= hi:
                out.append(min(max(r.real, lo), hi))
        return out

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
        # bracket intervals of positive width (D4 fix;
        # exact MATLAB width unverified)
        half = 4e-8
        return np.array([[r - half for r in dedup],
                         [r + half for r in dedup]])

    def b_fncmb(it, a):
        need("fncmb", a, 2, 3)
        if len(a) == 2:
            s = parse("fncmb", a[0])
            c = scalar("fncmb", a[1], "scalar")
            out = dict(s)
            out["coefs"] = s["coefs"] * c
            if s["form"] == "rB":
                out["coefs"] = s["coefs"].copy()
                out["coefs"][:-1] *= c
            return to_struct(out)
        op = text_of(a[1])
        if op not in ("+", "-", "*", "/"):
            err("fncmb", "عملگر + - * / است")
        if sdict(a[0]) is None:
            c = scalar("fncmb", a[0], "scalar")
            s = parse("fncmb", a[2])
            if op == "/" and s["dim"] == 1 and \
                    s["form"] in ("B-", "pp"):
                b = as_b(s)
                coefs = np.vstack(
                    [np.full((1, b["number"]), c),
                     b["coefs"]])
                return b_struct(b["knots"], coefs, "rB")
            pp = as_pp(s)
            out = dict(pp)
            if op == "*":
                out["coefs"] = pp["coefs"] * c
            elif op == "+":
                out["coefs"] = pp["coefs"].copy()
                out["coefs"][:, -1] += c
            elif op == "-":
                out["coefs"] = -pp["coefs"]
                out["coefs"][:, -1] += c
            else:
                err("fncmb", "تقسیم اسکالر بر اسپلاین مرز D5 است")
            if s["form"] == "B-":
                return to_struct(pp_to_b(out))
            return to_struct(out)
        s = parse("fncmb", a[0])
        if sdict(a[2]) is None:
            c = vec("fncmb", a[2], "scalar")
            if s["form"] in ("B-", "rB") and len(c) == 1:
                out = dict(s)
                if op == "*":
                    out["coefs"] = s["coefs"].copy()
                    out["coefs"][:s["dim"]] *= c[0]
                elif op == "/" and c[0] != 0:
                    out["coefs"] = s["coefs"].copy()
                    out["coefs"][:s["dim"]] /= c[0]
                elif op in ("+", "-") and s["form"] == "B-":
                    pp = as_pp(s)
                    pp["coefs"] = pp["coefs"].copy()
                    pp["coefs"][:, -1] += \
                        (1 if op == "+" else -1) * c[0]
                    return to_struct(pp_to_b(pp))
                else:
                    err("fncmb", "عمل اسکالر ناسازگار است")
                return to_struct(out)
            pp = as_pp(s)
            out = dict(pp)
            if op == "*":
                if len(c) != 1:
                    err("fncmb", "ضرب اسکالر لازم است")
                out["coefs"] = pp["coefs"] * c[0]
            elif op in ("+", "-"):
                sign = 1 if op == "+" else -1
                if len(c) == 1:
                    c = np.full(pp["dim"], c[0])
                if len(c) != pp["dim"]:
                    err("fncmb", "ثابت با dim ناسازگار است")
                out["coefs"] = pp["coefs"].copy()
                for j in range(pp["pieces"]):
                    for d in range(pp["dim"]):
                        out["coefs"][j * pp["dim"] + d, -1] \
                            += sign * c[d]
            else:
                if len(c) != 1 or c[0] == 0:
                    err("fncmb", "تقسیم بر اسکالر ناصفر")
                out["coefs"] = pp["coefs"] / c[0]
            return to_struct(out)
        g = parse("fncmb", a[2])
        if s["dim"] != g["dim"]:
            err("fncmb", "dim دو اسپلاین ناسازگار است")
        if op == "/":
            if s["dim"] != 1:
                err("fncmb", "تقسیم فقط dim=1 (مرز D5)")
            sb, gb = as_b(s), as_b(g)
            # common refinement, then rational B-form
            sb2 = refine_b(sb, gb["knots"])
            gb2 = refine_b(gb, sb["knots"])
            if sb2["knots"].shape != gb2["knots"].shape or \
                    not np.allclose(sb2["knots"], gb2["knots"]):
                # orders differ: go through pp pieces
                sp, gp = as_pp(s), as_pp(g)
                breaks = np.unique(np.concatenate(
                    [sp["breaks"], gp["breaks"]]))
                sr = refine_pp(sp, breaks)
                gr = refine_pp(gp, breaks)
                coefs = np.zeros((sr["pieces"] * 2,
                                  max(sr["order"],
                                      gr["order"])))
                for j in range(sr["pieces"]):
                    coefs[2 * j, -sr["order"]:] = sr["coefs"][j]
                    coefs[2 * j + 1, -gr["order"]:] = \
                        gr["coefs"][j]
                return pp_struct(breaks, coefs, 1, "rp")
            coefs = np.vstack([sb2["coefs"], gb2["coefs"]])
            return b_struct(sb2["knots"], coefs, "rB")
        sp, gp = as_pp(s), as_pp(g)
        breaks = np.unique(np.concatenate(
            [sp["breaks"], gp["breaks"]]))
        lo = max(sp["breaks"][0], gp["breaks"][0])
        hi = min(sp["breaks"][-1], gp["breaks"][-1])
        breaks = breaks[(breaks >= lo) & (breaks <= hi)]
        if len(breaks) < 2:
            err("fncmb", "بازهٔ مشترک تهی است")
        sr, gr = refine_pp(sp, breaks), refine_pp(gp, breaks)

        def restrict(r):
            keep = [j for j in range(r["pieces"])
                    if r["breaks"][j] >= lo - 1e-12
                    and r["breaks"][j + 1] <= hi + 1e-12]
            return np.vstack([
                r["coefs"][j * r["dim"]:(j + 1) * r["dim"]]
                for j in keep])

        sc_, gc_ = restrict(sr), restrict(gr)
        dim = s["dim"]
        pieces = len(breaks) - 1
        if op in ("+", "-"):
            k = max(sp["order"], gp["order"])

            def pad(c, kk):
                return np.hstack(
                    [np.zeros((c.shape[0], k - kk)), c])

            coefs = pad(sc_, sp["order"]) + \
                (1 if op == "+" else -1) * pad(gc_, gp["order"])
            order = k
        else:  # componentwise product, any dim (D5 fix)
            order = sp["order"] + gp["order"] - 1
            coefs = np.zeros((pieces * dim, order))
            for j in range(pieces):
                for d in range(dim):
                    coefs[j * dim + d] = np.convolve(
                        sc_[j * dim + d], gc_[j * dim + d])
        out = {"form": "pp", "breaks": breaks,
               "coefs": coefs, "order": order, "dim": dim,
               "pieces": pieces}
        if s["form"] == "B-":
            return to_struct(pp_to_b(out))
        return pp_struct(breaks, coefs, dim)

    # ---------- spcol / slvblk ----------
    def b_spcol(it, a):
        need("spcol", a, 3, 4)
        knots = vec("spcol", a[0], "knots")
        k = posint("spcol", a[1], "k")
        tau = vec("spcol", a[2], "tau")
        block = False
        if len(a) > 3:
            if text_of(a[3]) != "slvblk":
                err("spcol", "پرچم فقط slvblk است")
            block = True
        if np.any(np.diff(knots) < 0) or len(knots) - k < 1:
            err("spcol", "knots ناسازگار است")
        A = basis_matrix(knots, k, tau, deriv_orders(tau))
        if not block:
            return A
        # block form (D6): each row [start, k values];
        # exact MATLAB layout unverified
        out = np.zeros((len(tau), k + 1))
        number = A.shape[1]
        for i in range(len(tau)):
            nz = np.where(np.abs(A[i]) > 0)[0]
            start = int(nz[0]) if len(nz) else 0
            start = min(start, max(0, number - k))
            out[i, 0] = start + 1
            seg = A[i, start:start + k]
            out[i, 1:1 + len(seg)] = seg
        return out

    def b_slvblk(it, a):
        need("slvblk", a, 2, 2)
        A = mat("slvblk", a[0], "A")
        b = mat("slvblk", a[1], "b")
        if b.shape[0] != A.shape[0]:
            err("slvblk", "اندازهٔ b ناسازگار است")
        k = A.shape[1] - 1
        starts = A[:, 0].astype(int) - 1
        if np.any(starts < 0):
            err("slvblk", "فرم بلوکی spcol لازم است")
        number = int(np.max(starts)) + k
        dense = np.zeros((A.shape[0], number))
        for i in range(A.shape[0]):
            dense[i, starts[i]:starts[i] + k] = A[i, 1:]
        try:
            return np.linalg.solve(dense, b)
        except np.linalg.LinAlgError:
            err("slvblk", "دستگاه بلوکی تکین است")

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("fnval", b_fnval,
        "y = fnval(f,x)\nارزیابی اسپلاین در هر فرم (pp و "
        "B- و rB و شبکه‌ای).\nمثال: s=fnval(spmak([0 0 1 1],"
        "[0 1]),0.5)", (2, 1))
    reg("fnder", b_fnder,
        "g = fnder(f,k)\nمشتق اسپلاین با حفظ فرم. "
        "\nمثال: o=fnder(spmak([0 0 1 1],[0 1])); "
        "s=fnval(o,0.5)")
    reg("fnplt", b_fnplt,
        "points = fnplt(f,interv)\nنقاط منحنی اسپلاین. "
        "\nمثال: o=fnplt(csapi([0 1 2],[0 1 0])); s=o(2,51)")
    reg("rpmak", b_rpmak,
        "rp = rpmak(breaks,coefs,dim)\nساخت pp گویا با سطر "
        "مخرج در هر قطعه.\nمثال: o=rpmak([0 1],[0 1;0 1]); "
        "s=fnval(o,0.5)")
    reg("slvblk", b_slvblk,
        "x = slvblk(A,b)\nحل دستگاه بلوکی spcol با پرچم "
        "slvblk.\nمثال: s=slvblk(spcol([0 0 1 1],2,"
        "[0.25;0.75],'slvblk'),[0.25;0.75]); s=s(2)")
    reg("spapi", b_spapi,
        "sp = spapi(knots,x,y) یا spapi(k,x,y)\nدرون‌یابی "
        "اسپلاین B-form و شبکه‌ای سلولی.\nمثال: "
        "o=spapi(2,[0 1 2],[0 1 0]); s=o.order")
    reg("spap2", b_spap2,
        "sp = spap2(knots,k,x,y)\nتقریب کمترین مربعات "
        "اسپلاین و شبکه‌ای سلولی.\nمثال: "
        "o=spap2(1,2,[0 1 2],[0 1 2]); s=o.coefs(1)")
    reg("spaps", b_spaps,
        "[sp,values,rho] = spaps(x,y,tol)\nهموارساز مکعبی "
        "برداری با تلرانس.\nمثال: o=spaps([0 1 2 3],"
        "[0 1 0 1],0.1); s=o.order", (-1, 3))
    reg("cscvn", b_cscvn,
        "pp = cscvn(points)\nمنحنی مکعبی پارامتری؛ باز "
        "طبیعی و بسته دوره‌ای.\nمثال: "
        "o=cscvn([0 1 1;0 0 1]); s=o.dim")
    reg("fnbrk", b_fnbrk,
        "part = fnbrk(f,part)\nبخش فرم اسپلاین؛ بی‌بخش نام "
        "فرم.\nمثال: s=fnbrk(spmak([0 0 1 1],[0 1]),'order')",
        (-1, 5))
    reg("fn2fm", b_fn2fm,
        "g = fn2fm(f,form)\nتبدیل فرم اسپلاین به pp یا B- "
        "یا rB؛ pp به B کمینه.\nمثال: "
        "o=fn2fm(spmak([0 0 1 1],[0 1]),'pp'); s=o.pieces")
    reg("fncmb", b_fncmb,
        "g = fncmb(f,op,h)\nحساب اسپلاین‌ها با حفظ فرم؛ "
        "تقسیم به rB.\nمثال: o=fncmb(csapi([0 1],[0 1]),-1);"
        " s=o.coefs(4)")
    reg("fnint", b_fnint,
        "g = fnint(f,const)\nانتگرال اسپلاین با حفظ فرم. "
        "\nمثال: o=fnint(ppmak([0 1],[0 1])); s=o.order")
    reg("fnzeros", b_fnzeros,
        "z = fnzeros(f,interv)\nبازه‌های براکت ریشه‌های "
        "اسپلاین.\nمثال: s=fnzeros(ppmak([0 2],[1 -1])); "
        "s=s(1)")
    reg("fnrfn", b_fnrfn,
        "g = fnrfn(f,breaks)\nپالایش افراز اسپلاین با حفظ "
        "فرم.\nمثال: o=fnrfn(csapi([0 2],[0 1]),1); "
        "s=o.pieces")
    reg("fnxtr", b_fnxtr,
        "g = fnxtr(f,interv,order)\nبرون‌یابی اسپلاین به "
        "بازه با مرتبهٔ دلخواه.\nمثال: "
        "o=fnxtr(ppmak([0 1],[1 0]),[-1 2]); s=o.pieces")
    reg("spcol", b_spcol,
        "A = spcol(knots,k,tau)\nماتریس هم‌مکانی B-spline؛ "
        "با 'slvblk' فرم بلوکی.\nمثال: "
        "s=spcol([0 0 1 1],2,[0.5]); s=s(1)")
    return S
