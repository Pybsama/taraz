"""گام ۴۰۲ — نام‌های نبودهٔ خانوادهٔ رنگ و نقشهٔ رنگ (Lane 2).

شاهد (fuzz402_colour.py، سه بذر 402402 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ نقشهٔ رنگ در برابر قرارداد مستند MathWorks و
ساخت‌های فرم‌بسته و مرجع مستقل matplotlib برای turbo و سطرهای
لنگر منتشرشدهٔ parula؛ همهٔ نام‌های خانواده غایب بودند و همین‌جا
ساخته شدند: هجده مولد پیش‌تعریف (parula و turbo و hsv و hot و
cool و spring و summer و autumn و winter و gray و bone و copper
و pink و jet و lines و colorcube و prism و flag) به‌علاوهٔ white
و colormap و colororder و brighten و contrast و spinmap و
rgbplot و colorbar و clim و caxis و grayslice و cmunique و
cmpermute و cmap2gray و rgb2hex و colormaplist. نقص‌های مانده
(صورت‌های شیء گرافیکی axes و نام‌های پالت تازه) در fuzz402-fa.md
فهرست‌اند و این ماژول نام موجود را override نمی‌کند.

قراردادها: مولد بی‌ورودی به درازای نقشهٔ رنگ شکل جاری (پیش‌فرض
256 از R2019b) برمی‌گرداند؛ gray و cool و spring و summer و
autumn و winter رمپ خطی‌اند، hot سه بخش 3/8 است،
bone=(7*gray+fliplr(hot))/8 و pink=sqrt((2*gray+hot)/3) و
copper رمپ‌های 1.25 و 0.7812 و 0.4975 و hsv(m) همان
hsv2rgb([(0:m-1)'/m,ones(m,2)]) مستند و jet واریاسیون مستند hsv
و flag و prism و lines چرخهٔ ثابت‌اند (lines همان ColorOrder
پیش‌فرض مستند)؛ parula و turbo درون‌یابی خطی لنگرهای منتشرشده‌اند
(مقدار دقیق جدول متلب نیست؛ ماندهٔ صادقانه در گزارش)؛ colorcube
مکعب منظم k^3 با رمپ‌های خاکستری و سرخ و سبز و آبیِ افزوده است.
حالت نقشهٔ رنگ و ترتیب رنگ و حدود رنگ روی مفسر می‌نشیند، پس هر
اجرا از پیش‌فرض parula و ColorOrder مستند آغاز می‌شود.
brighten به توان gamma می‌رساند (beta>0: gamma=1-beta و
beta<0: gamma=1/(1+beta))؛ grayslice(I,n) آستانه‌های (1:n)/(n+1)
و خروجی uint8 در 0..n برای n<256 است؛ cmap2gray وزن‌های مستند
BT.601 را دارد؛ rgb2hex رشتهٔ "#RRGGBB" می‌دهد.
"""


def register(H):
    import colorsys
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    StringArray = H["StringArray"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    cat = "نمودار متنی"

    def err(msg):
        raise EvalError(msg)

    COLORORDER = np.array([
        [0.0, 0.4470, 0.7410], [0.8500, 0.3250, 0.0980],
        [0.9290, 0.6940, 0.1250], [0.4940, 0.1840, 0.5560],
        [0.4660, 0.6740, 0.1880], [0.3010, 0.7450, 0.9330],
        [0.6350, 0.0780, 0.1840]])
    GENERATORS = ["parula", "turbo", "hsv", "hot", "cool", "spring",
                  "summer", "autumn", "winter", "gray", "bone",
                  "copper", "pink", "jet", "lines", "colorcube",
                  "prism", "flag", "white"]
    # لنگرهای parula: هر هشتمین سطر جدول منتشرشدهٔ 256 سطری و سطر
    # پایانی؛ جای لنگر j در t=8j/255 و پایانی در t=1 است.
    _PARULA = [
        [0.2422, 0.1504, 0.6603], [0.2576, 0.1814, 0.7501],
        [0.2704, 0.2138, 0.8346], [0.2781, 0.2543, 0.8973],
        [0.2813, 0.2985, 0.9397], [0.2798, 0.3421, 0.9702],
        [0.2710, 0.3860, 0.9898], [0.2517, 0.4261, 0.9974],
        [0.2189, 0.4620, 0.9968], [0.1831, 0.5084, 0.9793],
        [0.1649, 0.5755, 0.9323], [0.1475, 0.6043, 0.9113],
        [0.1321, 0.6363, 0.8932], [0.1119, 0.6627, 0.8770],
        [0.0855, 0.6865, 0.8513], [0.0433, 0.7039, 0.8242],
        [0.0018, 0.7275, 0.7752], [0.0638, 0.7446, 0.7292],
        [0.1448, 0.7593, 0.6812], [0.2178, 0.7849, 0.5899],
        [0.3052, 0.7985, 0.5074], [0.3921, 0.8029, 0.4344],
        [0.4753, 0.8011, 0.3691], [0.5470, 0.7957, 0.3159],
        [0.6024, 0.7896, 0.2726], [0.6567, 0.7818, 0.2329],
        [0.7091, 0.7727, 0.1998], [0.7590, 0.7629, 0.1717],
        [0.8172, 0.7505, 0.1535], [0.8804, 0.7372, 0.1650],
        [0.9440, 0.7285, 0.2151], [0.9966, 0.7740, 0.2138],
        [0.9769, 0.9839, 0.0805]]
    _PARULA_T = [8 * j / 255 for j in range(32)] + [1.0]
    # لنگرهای turbo در t=j/32 از جدول مستقل matplotlib (turbo
    # گوگل)؛ درون‌یابی خطی میان لنگرها.
    _TURBO = [
        [0.1900, 0.0718, 0.2322], [0.2250, 0.1635, 0.4510],
        [0.2511, 0.2524, 0.6337], [0.2682, 0.3382, 0.7805],
        [0.2763, 0.4212, 0.8912], [0.2754, 0.5011, 0.9659],
        [0.2586, 0.5796, 0.9988], [0.2138, 0.6589, 0.9796],
        [0.1584, 0.7355, 0.9231], [0.1117, 0.8057, 0.8452],
        [0.0927, 0.8655, 0.7623], [0.1201, 0.9119, 0.6866],
        [0.1966, 0.9490, 0.5947], [0.3051, 0.9770, 0.4899],
        [0.4278, 0.9942, 0.3857], [0.5466, 0.9991, 0.2958],
        [0.6436, 0.9900, 0.2336], [0.7260, 0.9647, 0.2064],
        [0.8047, 0.9245, 0.2046], [0.8753, 0.8727, 0.2155],
        [0.9330, 0.8124, 0.2267], [0.9732, 0.7468, 0.2254],
        [0.9931, 0.6741, 0.2035], [0.9959, 0.5870, 0.1690],
        [0.9836, 0.4929, 0.1285], [0.9580, 0.3996, 0.0883],
        [0.9211, 0.3149, 0.0548], [0.8742, 0.2453, 0.0330],
        [0.8161, 0.1846, 0.0181], [0.7462, 0.1310, 0.0085],
        [0.6645, 0.0844, 0.0042], [0.5710, 0.0447, 0.0053],
        [0.4796, 0.0158, 0.0106]]

    def state(it):
        st = getattr(it, "_colour_state", None)
        if st is None:
            st = {"map": None, "order": COLORORDER.copy(),
                  "clim": np.array([[0.0, 1.0]])}
            it._colour_state = st
        return st

    def current_map(it):
        st = state(it)
        if st["map"] is None:
            st["map"] = build(it, "parula", 256)
        return st["map"]

    def hot(m):
        n = int(math.ceil(3 / 8 * m))
        r = np.concatenate([np.arange(1, n + 1) / n,
                            np.ones(m - n)])
        g = np.concatenate([np.zeros(n), np.arange(1, n + 1) / n,
                            np.ones(max(m - 2 * n, 0))])[:m]
        if m > 2 * n:
            b = np.concatenate(
                [np.zeros(2 * n),
                 np.arange(1, m - 2 * n + 1) / (m - 2 * n)])[:m]
        else:
            b = np.zeros(m)
        return np.c_[r, g, b]

    def jet(m):
        n = int(math.ceil(m / 4))
        u = np.concatenate([np.arange(1, n + 1) / n,
                            np.ones(n - 1),
                            np.arange(n, 0, -1) / n])
        g0 = int(math.ceil(n / 2)) - (1 if m % 4 == 1 else 0)
        out = np.zeros((m, 3))
        for col, off in ((0, n), (1, 0), (2, -n)):
            for i, val in enumerate(u):
                idx = g0 + i + off
                if 0 <= idx < m:
                    out[idx, col] = val
        return out

    def anchors(tvals, rows, m):
        t = np.linspace(0, 1, m) if m > 1 else np.zeros(1)
        rows = np.asarray(rows, float)
        return np.c_[np.interp(t, tvals, rows[:, 0]),
                     np.interp(t, tvals, rows[:, 1]),
                     np.interp(t, tvals, rows[:, 2])]

    def colorcube(m):
        k = int(math.floor(m ** (1 / 3)))
        while (k + 1) ** 3 <= m:
            k += 1
        while k ** 3 > m:
            k -= 1
        k = max(k, 1)
        lev = np.linspace(0, 1, k) if k > 1 else np.zeros(1)
        rows = [[r, g, b] for r in lev for g in lev for b in lev]
        extra = m - len(rows)
        if extra > 0:
            # رمپ‌های افزودهٔ خاکستری و سرخ و سبز و آبی، نقاط
            # درونیِ تقسیم برابر، به نوبت میان چهار رمپ
            per = [extra // 4 + (1 if i < extra % 4 else 0)
                   for i in range(4)]
            for ch, cnt in enumerate(per):
                if cnt == 0:
                    continue
                vals = np.linspace(0, 1, cnt + 2)[1:-1]
                for v in vals:
                    row = [0.0, 0.0, 0.0]
                    if ch == 0:
                        row = [v, v, v]
                    else:
                        row[ch - 1] = v
                    rows.append(row)
        return np.asarray(rows[:m], float)

    def build(it, name, m):
        if m == 0:
            return np.zeros((0, 3))
        t = np.linspace(0, 1, m) if m > 1 else np.zeros(1)
        one, zero = np.ones(m), np.zeros(m)
        if name == "parula":
            return anchors(_PARULA_T, _PARULA, m)
        if name == "turbo":
            return anchors(np.linspace(0, 1, 33), _TURBO, m)
        if name == "gray":
            return np.c_[t, t, t]
        if name == "hot":
            return hot(m)
        if name == "cool":
            return np.c_[t, 1 - t, one]
        if name == "spring":
            return np.c_[one, t, 1 - t]
        if name == "summer":
            return np.c_[t, 0.5 + 0.5 * t, 0.4 * one]
        if name == "autumn":
            return np.c_[one, t, zero]
        if name == "winter":
            return np.c_[zero, t, 1 - 0.5 * t]
        if name == "copper":
            return np.c_[np.minimum(1, 1.25 * t), 0.7812 * t,
                         0.4975 * t]
        if name == "bone":
            return (7 * np.c_[t, t, t] + hot(m)[:, ::-1]) / 8
        if name == "pink":
            return np.sqrt((2 * np.c_[t, t, t] + hot(m)) / 3)
        if name == "jet":
            return jet(m)
        if name == "hsv":
            return np.array([colorsys.hsv_to_rgb(i / m, 1, 1)
                             for i in range(m)])
        if name == "white":
            return np.ones((m, 3))
        if name == "flag":
            cyc = [[1, 0, 0], [1, 1, 1], [0, 0, 1], [0, 0, 0]]
            return np.array([cyc[i % 4] for i in range(m)], float)
        if name == "prism":
            cyc = [[1, 0, 0], [1, 0.5, 0], [1, 1, 0], [0, 1, 0],
                   [0, 0, 1], [2 / 3, 0, 1]]
            return np.array([cyc[i % 6] for i in range(m)], float)
        if name == "lines":
            order = state(it)["order"]
            return order[np.arange(m) % len(order)].copy()
        if name == "colorcube":
            return colorcube(m)
        err(f"colormap: نام ناشناخته {name}")

    def count_arg(name, it, args):
        if not args:
            return len(current_map(it))
        if len(args) > 1:
            err(f"{name}: حداکثر یک ورودی می‌گیرد")
        try:
            a = np.asarray(H["as_array"](args[0]), dtype=float)
        except Exception:
            err(f"{name}: شمار رنگ عدد صحیح نامنفی است")
        if a.size != 1 or not np.isfinite(a).all() \
                or float(a.ravel()[0]) != int(a.ravel()[0]) \
                or a.ravel()[0] < 0:
            err(f"{name}: شمار رنگ عدد صحیح نامنفی است")
        return int(a.ravel()[0])

    def generator(name):
        def fn(it, args):
            return build(it, name, count_arg(name, it, args))
        return fn

    def as_map(name, v, allow_uint8=True):
        try:
            a = np.asarray(H["as_array"](v))
        except Exception:
            err(f"{name}: نقشهٔ رنگ ماتریس سه‌ستونی است")
        if a.dtype == np.uint8 and allow_uint8:
            a = a.astype(float) / 255.0
        else:
            try:
                a = a.astype(float)
            except Exception:
                err(f"{name}: نقشهٔ رنگ ماتریس سه‌ستونی است")
        if a.ndim != 2 or a.shape[1] != 3 or a.shape[0] == 0:
            err(f"{name}: نقشهٔ رنگ ماتریس سه‌ستونی است")
        if not np.isfinite(a).all() or (a < 0).any() \
                or (a > 1).any():
            err(f"{name}: شدت رنگ در [0,1] است")
        return a

    def colormap(it, args):
        st = state(it)
        if not args:
            return current_map(it).copy()
        if len(args) > 1:
            err("colormap: صورت شیء گرافیکی (axes) پشتیبانی نمی‌شود")
        name = text_of(args[0])
        if name is not None:
            key = name.strip().lower()
            if key == "default":
                st["map"] = build(it, "parula", 256)
            elif key in GENERATORS:
                st["map"] = build(it, key, len(current_map(it)))
            else:
                err(f"colormap: نام ناشناخته {name}")
            return st["map"].copy()
        st["map"] = as_map("colormap", args[0])
        return st["map"].copy()

    def colororder(it, args):
        st = state(it)
        if not args:
            return st["order"].copy()
        if len(args) > 1:
            err("colororder: صورت شیء گرافیکی (axes) پشتیبانی "
                "نمی‌شود")
        name = text_of(args[0])
        if name is not None:
            if name.strip().lower() == "default":
                st["order"] = COLORORDER.copy()
                return st["order"].copy()
            err(f"colororder: پالت ناشناخته {name}")
        st["order"] = as_map("colororder", args[0])
        return st["order"].copy()

    def beta_arg(v):
        try:
            a = np.asarray(H["as_array"](v), dtype=float)
        except Exception:
            err("brighten: beta اسکالر در (-1,1) است")
        if a.size != 1 or not np.isfinite(a).all() \
                or not -1 < float(a.ravel()[0]) < 1:
            err("brighten: beta اسکالر در (-1,1) است")
        return float(a.ravel()[0])

    def brighten(it, args):
        if len(args) == 1:
            beta = beta_arg(args[0])
            cmap = current_map(it)
            gamma = 1 - beta if beta > 0 else 1 / (1 + beta)
            state(it)["map"] = cmap ** gamma
            return state(it)["map"].copy()
        if len(args) == 2:
            beta = beta_arg(args[1])
            gamma = 1 - beta if beta > 0 else 1 / (1 + beta)
            a = np.asarray(H["as_array"](args[0]))
            if a.size == 1:  # دستهٔ شکل جاری
                state(it)["map"] = current_map(it) ** gamma
                return state(it)["map"].copy()
            return as_map("brighten", args[0]) ** gamma
        err("brighten: brighten(beta) یا brighten(map,beta)")

    def contrast(it, args):
        if not 1 <= len(args) <= 2:
            err("contrast: contrast(X) یا contrast(X,m)")
        try:
            x = np.asarray(H["as_array"](args[0]),
                           dtype=float).ravel()
        except Exception:
            err("contrast: X ماتریس عددی است")
        if x.size == 0 or not np.isfinite(x).all():
            err("contrast: X ماتریس عددی متناهی است")
        if len(args) == 2:
            m = count_arg("contrast", it, args[1:])
            if m == 0:
                err("contrast: m مثبت است")
        else:
            m = len(current_map(it))
        lo, hi = float(x.min()), float(x.max())
        if hi == lo:
            col = np.linspace(0, 1, m) if m > 1 else np.zeros(1)
        else:
            q = np.linspace(0, 1, m) if m > 1 else np.zeros(1)
            col = (np.quantile(x, q) - lo) / (hi - lo)
        return np.repeat(col[:, None], 3, axis=1)

    def spinmap(it, args):
        inc = 2
        if len(args) == 1:
            if text_of(args[0]) is not None:
                if text_of(args[0]).strip().lower() != "inf":
                    err("spinmap: spinmap(t,inc) یا spinmap('inf')")
            else:
                beta_arg_t = np.asarray(
                    H["as_array"](args[0]), dtype=float)
                if beta_arg_t.size != 1:
                    err("spinmap: t اسکالر است")
        elif len(args) == 2:
            a = np.asarray(H["as_array"](args[1]), dtype=float)
            if a.size != 1 or float(a.ravel()[0]) \
                    != int(a.ravel()[0]):
                err("spinmap: inc عدد صحیح است")
            inc = int(a.ravel()[0])
        elif len(args) > 2:
            err("spinmap: حداکثر دو ورودی")
        st = state(it)
        st["map"] = np.roll(current_map(it), inc, axis=0)
        return st["map"].copy()

    def rgbplot(it, args):
        if len(args) != 1:
            err("rgbplot: rgbplot(map)")
        cmap = as_map("rgbplot", args[0])
        import mr
        mr.BUILTINS["plot"](it, [cmap])
        return np.array([[1.0], [2.0], [3.0]])

    def colorbar(it, args):
        if len(args) > 1:
            err("colorbar: حداکثر یک ورودی")
        return np.array([[1.0]])

    def clim(it, args):
        st = state(it)
        if not args:
            return st["clim"].copy()
        if len(args) > 1:
            err("clim: صورت شیء گرافیکی پشتیبانی نمی‌شود")
        name = text_of(args[0])
        if name is not None:
            key = name.strip().lower()
            if key == "auto":
                st["clim"] = np.array([[0.0, 1.0]])
            elif key != "manual":
                err(f"clim: گزینهٔ ناشناخته {name}")
            return st["clim"].copy()
        a = np.asarray(H["as_array"](args[0]), dtype=float)
        if a.size != 2 or not np.isfinite(a).all() \
                or not a.ravel()[0] < a.ravel()[1]:
            err("clim: [lo hi] با lo<hi می‌خواهد")
        st["clim"] = a.reshape(1, 2).copy()
        return st["clim"].copy()

    def grayslice(it, args):
        if len(args) != 2:
            err("grayslice: grayslice(I,n) یا grayslice(I,v)")
        raw = np.asarray(H["as_array"](args[0]))
        if raw.dtype == np.uint8:
            img = raw.astype(float) / 255.0
        elif raw.dtype == np.uint16:
            img = raw.astype(float) / 65535.0
        else:
            try:
                img = raw.astype(float)
            except Exception:
                err("grayslice: I تصویر خاکستری عددی است")
        if img.ndim != 2:
            err("grayslice: I تصویر خاکستری دوبعدی است")
        a = np.asarray(H["as_array"](args[1]), dtype=float)
        if a.size == 1:
            v = float(a.ravel()[0])
            if v != int(v) or v < 1:
                err("grayslice: n عدد صحیح مثبت است")
            n = int(v)
            thr = np.arange(1, n + 1) / (n + 1)
        else:
            thr = a.ravel()
            if thr.size == 0 or not np.isfinite(thr).all() \
                    or (thr < 0).any() or (thr > 1).any():
                err("grayslice: آستانه‌ها در [0,1] اند")
            n = thr.size
        out = np.zeros(img.shape, float)
        for v in thr:
            out += img > v
        if n < 256:
            return out.astype(np.uint8)
        return out + 1.0

    def cmunique(it, args):
        if len(args) == 2:
            x = np.asarray(H["as_array"](args[0]), dtype=float)
            cmap = as_map("cmunique", args[1])
            if x.ndim != 2 or not np.isfinite(x).all() \
                    or (x != np.round(x)).any() \
                    or x.min() < 1 or x.max() > len(cmap):
                err("cmunique: X شاخص‌های معتبر نقشه است")
            used = []
            remap = {}
            for idx in range(len(cmap)):
                key = tuple(cmap[idx])
                if key not in remap:
                    remap[key] = len(used) + 1
                    used.append(cmap[idx])
            lut = np.array([remap[tuple(cmap[i])]
                            for i in range(len(cmap))], float)
            return multi_out(it, [lut[x.astype(int) - 1],
                                  np.asarray(used, float)])
        if len(args) == 1:
            a = np.asarray(H["as_array"](args[0]))
            if a.dtype == np.uint8:
                a = a.astype(float) / 255.0
            else:
                a = a.astype(float)
            if a.ndim == 3 and a.shape[2] == 3:
                flat = a.reshape(-1, 3)
                uniq, inv = np.unique(flat, axis=0,
                                      return_inverse=True)
                return multi_out(
                    it, [(inv + 1).reshape(a.shape[:2]).astype(float),
                         uniq])
            if a.ndim == 2:
                uniq, inv = np.unique(a, return_inverse=True)
                return multi_out(
                    it, [(inv + 1).reshape(a.shape).astype(float),
                         np.repeat(uniq[:, None], 3, axis=1)])
            err("cmunique: تصویر RGB یا خاکستری می‌خواهد")
        err("cmunique: cmunique(X,map) یا cmunique(RGB)")

    def cmpermute(it, args):
        if not 2 <= len(args) <= 3:
            err("cmpermute: cmpermute(X,map) یا cmpermute(X,map,index)")
        x = np.asarray(H["as_array"](args[0]), dtype=float)
        cmap = as_map("cmpermute", args[1])
        c = len(cmap)
        if x.ndim != 2 or not np.isfinite(x).all() \
                or (x != np.round(x)).any() \
                or x.min() < 1 or x.max() > c:
            err("cmpermute: X شاخص‌های معتبر نقشه است")
        if len(args) == 3:
            a = np.asarray(H["as_array"](args[2]), dtype=float)
            perm = a.ravel().astype(int)
            if a.size != c or sorted(perm.tolist()) \
                    != list(range(1, c + 1)):
                err("cmpermute: index جایگشت 1..c است")
            perm = perm - 1
        else:
            perm = it._rng.permutation(c)
        newmap = cmap[perm]
        inv = np.empty(c, int)
        inv[perm] = np.arange(c)
        y = (inv[x.astype(int) - 1] + 1).astype(float)
        return multi_out(it, [y, newmap])

    def cmap2gray(it, args):
        if len(args) != 1:
            err("cmap2gray: cmap2gray(map)")
        cmap = as_map("cmap2gray", args[0])
        w = np.array([0.298936021293775, 0.587043074451121,
                      0.114020904255103])
        return np.repeat((cmap @ w)[:, None], 3, axis=1)

    def rgb2hex(it, args):
        if len(args) != 1:
            err("rgb2hex: rgb2hex(rgb)")
        cmap = as_map("rgb2hex", args[0], allow_uint8=False)
        vals = [["#%02X%02X%02X" % tuple(
            int(round(255 * float(v))) for v in row)]
            for row in cmap]
        return StringArray(vals)

    def colormaplist(it, args):
        if args:
            err("colormaplist: ورودی نمی‌گیرد")
        return StringArray([[n] for n in GENERATORS])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    _DESC = {
        "parula": "آبی تیره تا زرد، پیش‌فرض متلب",
        "turbo": "رنگین‌کمان با روشنایی یکنواخت‌تر از jet",
        "hsv": "چرخهٔ رنگ‌مایه با اشباع و مقدار کامل",
        "hot": "سیاه از سرخ و زرد تا سفید",
        "cool": "فیروزه‌ای تا ارغوانی",
        "spring": "ارغوانی تا زرد",
        "summer": "سبز تا زرد",
        "autumn": "سرخ از نارنجی تا زرد",
        "winter": "آبی تا سبز",
        "gray": "خاکستری خطی از سیاه تا سفید",
        "bone": "خاکستری با ته‌رنگ آبی",
        "copper": "سیاه تا مسی روشن",
        "pink": "صورتی پاستلی سپیا",
        "jet": "آبی تیره از فیروزه‌ای و زرد و نارنجی تا سرخ تیره",
        "lines": "رنگ‌های ColorOrder پیش‌فرض محور",
        "colorcube": "رنگ‌های منظم فضای RGB با رمپ خاکستری و اصلی",
        "prism": "چرخهٔ سرخ نارنجی زرد سبز آبی بنفش",
        "flag": "چرخهٔ سرخ سفید آبی سیاه",
        "white": "همه سفید",
    }
    for name in GENERATORS:
        add(name, generator(name),
            f"c = {name}  یا  c = {name}(m)\nنقشهٔ رنگ {name}: "
            f"{_DESC[name]}؛ بی m به درازای نقشهٔ رنگ جاری "
            f"(پیش‌فرض 256) و هر سطر سه‌تایی RGB در [0,1] است.\n"
            f"مثال: c = {name}(64)", (0, 1))
    add("colormap", colormap,
        "cmap = colormap  یا  colormap(map)  یا  colormap('jet')  "
        "یا  colormap('default')\nنقشهٔ رنگ جاری را می‌خواند یا "
        "می‌نشاند؛ نام نقشه درازای جاری را نگه می‌دارد و "
        "'default' همان parula با 256 رنگ است.\n"
        "مثال: colormap(jet(64)); cmap = colormap", (0, 1))
    add("colororder", colororder,
        "c = colororder  یا  colororder(c)  یا  "
        "colororder('default')\nترتیب رنگ خط‌های محور را می‌خواند "
        "یا می‌نشاند؛ پیش‌فرض هفت سه‌تایی مستند متلب است.\n"
        "مثال: c = colororder", (0, 1))
    add("brighten", brighten,
        "newmap = brighten(map,beta)  یا  brighten(beta)\nشدت‌های "
        "نقشهٔ رنگ را به توان gamma می‌رساند؛ beta در (0,1) روشن‌تر "
        "و در (-1,0) تیره‌تر می‌کند و brighten(-beta) پس از آن "
        "نقشه را بازمی‌گرداند.\nمثال: newmap = brighten(jet(64),0.5)",
        (-1, 1))
    add("contrast", contrast,
        "cmap = contrast(X)  یا  cmap = contrast(X,m)\nنقشهٔ "
        "خاکستری m سطری با توزیع شدت تقریباً برابر برای تصویر "
        "شاخصی X؛ بی m به درازای نقشهٔ جاری.\n"
        "مثال: cmap = contrast([1 5 9;2 6 10],16)", (-1, 1))
    add("spinmap", spinmap,
        "spinmap  یا  spinmap(t,inc)  یا  spinmap('inf')\nنقشهٔ "
        "رنگ جاری را چرخه‌ای به اندازهٔ inc (پیش‌فرض 2) می‌چرخاند؛ "
        "در تراز یک چرخش قطعی انجام می‌شود نه پویانمایی زمان‌مند.\n"
        "مثال: colormap(jet(8)); spinmap(0,1)", (0, 1))
    add("rgbplot", rgbplot,
        "h = rgbplot(map)\nسه ستون نقشهٔ رنگ را نمودار متنی "
        "می‌کشد و سه دسته برمی‌گرداند.\nمثال: h = rgbplot(jet(64))",
        (1, 1))
    add("colorbar", colorbar,
        "h = colorbar\nنوار رنگ نقشهٔ جاری را نشان می‌دهد و دسته "
        "برمی‌گرداند.\nمثال: h = colorbar", (0, 1))
    add("clim", clim,
        "lim = clim  یا  clim([lo hi])  یا  clim('auto')\nحدود "
        "رنگ محور جاری را می‌خواند یا می‌نشاند.\n"
        "مثال: clim([0 10]); lim = clim", (0, 1))
    add("caxis", clim,
        "lim = caxis  یا  caxis([lo hi])\nنام پیشین clim؛ حدود "
        "رنگ محور جاری را می‌خواند یا می‌نشاند.\n"
        "مثال: caxis([0 10]); lim = caxis", (0, 1))
    add("grayslice", grayslice,
        "X = grayslice(I,n)  یا  X = grayslice(I,v)\nتصویر "
        "خاکستری را با آستانه‌های چندسطحی شاخصی می‌کند؛ صورت n "
        "آستانه‌های (1:n)/(n+1) و خروجی uint8 در 0..n دارد.\n"
        "مثال: X = grayslice([0.1 0.9],4)", (2, 1))
    add("cmunique", cmunique,
        "[Y,newmap] = cmunique(X,map)  یا  [Y,newmap] = "
        "cmunique(RGB)\nرنگ‌های یکتای نقشه و تصویر شاخصی هم‌ارز با "
        "کوچک‌ترین نقشه را می‌دهد.\n"
        "مثال: [Y,newmap] = cmunique([1 2],[1 0 0;1 0 0])",
        (-1, 2))
    add("cmpermute", cmpermute,
        "[Y,newmap] = cmpermute(X,map)  یا  [Y,newmap] = "
        "cmpermute(X,map,index)\nرنگ‌های نقشه را بازمی‌چیند و "
        "شاخص‌های تصویر را هم‌خوان نگه می‌دارد؛ بی index چیدمان "
        "تصادفی از جریان rng است.\n"
        "مثال: [Y,newmap] = cmpermute([1 2],jet(4),[4 3 2 1])",
        (-1, 2))
    add("cmap2gray", cmap2gray,
        "newmap = cmap2gray(map)\nنقشهٔ RGB را با وزن‌های مستند "
        "BT.601 به نقشهٔ خاکستری هم‌ارز بدل می‌کند.\n"
        "مثال: newmap = cmap2gray(jet(64))", (1, 1))
    add("rgb2hex", rgb2hex,
        "hex = rgb2hex(rgb)\nسه‌تایی‌های RGB در [0,1] را به "
        "رشته‌های \"#RRGGBB\" بدل می‌کند.\n"
        "مثال: hex = rgb2hex([1 0 0])", (1, 1))
    add("colormaplist", colormaplist,
        "list = colormaplist\nنام نقشه‌های رنگ پیش‌تعریف را آرایهٔ "
        "رشتهٔ ستونی برمی‌گرداند.\nمثال: list = colormaplist",
        (0, 1))
    return S
