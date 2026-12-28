# -*- coding: utf-8 -*-
"""گام ۶۲۵ — سازگاری PDE Toolbox: نقص‌های D1 تا D8 گام ۶۲۲.

D1: decsg با قطعه‌های کمانی دایره (نوع ۱) و بیضی (نوع ۴)
در قالب مستند dl و فرمول مجموعه‌ای چندشکل (+ و * و - و
پرانتز) با مرز بولی چندضلعی‌شده، و نام تازهٔ csgdel.
D2: initmesh بی‌ساختار دلونی برای هندسهٔ غیرمستطیلی و
درجه‌بندی Hgrad؛ مستطیل بی‌درجه‌بندی عیناً به نسخهٔ
۶۲۲ سپرده می‌شود تا شمارش‌های فازینگ دست نخورد.
D3: صورت‌های مستند assempde: ‏[Ks,Fs] و [Kc,Fc,B,ud] و
[K,M,F,Q,G,H,R] و ورودی ماتریسی و مدل؛ صورت سه‌خروجی
پین ۶۲۲ مستند نبود و اصلاح شد.
D4: دستگیرهٔ ضریب (location,state) و صورت میراثی
(p,t,u,time) در assema و elliptic و assempde و solvepde،
به‌همراه c تانسوری و عبارت متنی.
D5: معناشناسی دستگیرهٔ مدل: geometryFromEdges و
generateMesh و specifyCoefficients و
specifyBoundaryCondition مدل را درجا تغییر می‌دهند و
انتساب لازم نیست (انتساب هم کار می‌کند).
D6: حل درجهٔ دوم واقعی P2 در solvepde با حل در همهٔ
گره‌های مش درجهٔ دوم و درون‌یابی و گرادیان درجهٔ دوم.
D7: ضرایب وابسته به زمان و حالت در parabolic و
hyperbol با انتگرال‌گیری نمایی منجمد در زیرگام‌ها.
D8: adaptmesh با برآوردگر پرش شار pdejmps و گزینش
pdeadworst و pdeadgsc (سه نام تازه) و پالایش انتخابی
دونیمه‌سازی بلندترین لبه یا منظم؛ ترتیب خروجی مستند
[u,p,e,t] است و گزینه‌های خانهٔ Maxiter و Hmax ترتیب
خانهٔ [p,e,t,u] و پالایش یکنواخت ۶۲۲ را نگه می‌دارند.
چهار نام تازه csgdel و pdejmps و pdeadworst و pdeadgsc
پیش از ساخت غایب راستی‌آزمایی شدند (builtin=4980).
ثبت با glob خودکار ext_compat*.py؛ mr.py دست نخورد.
"""

import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]
    multi_out = H["multi_out"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "معادلات دیفرانسیل جزئی"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۲۵: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۲۵: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def new(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if nout <= 1:
            return out
        return list(out)

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def field(v, key, default=None):
        if isinstance(v, StructArray) and v.data and \
                v.data[0] and isinstance(v.data[0][0], dict):
            return v.data[0][0].get(key, default)
        return default

    def model_dict(v):
        if isinstance(v, StructArray) and v.data and \
                v.data[0] and isinstance(v.data[0][0], dict):
            return v.data[0][0]
        err("createpde", "مدل PDE لازم است")

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    def is_model(v):
        d = field(v, "NumPDE")
        return d is not None and field(v, "Coefficients") \
            is not None

    def mat(name, v, what="ورودی"):
        if isinstance(v, SparseArray):
            v = v.full()
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)) \
                or is_handle(v):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی متناهی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def col(x):
        return np.asarray(x, dtype=float).reshape(-1, 1)

    def one(x):
        return np.array([[float(x)]])

    def nv(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip().lower() not in allowed:
                err(name, f"گزینهٔ ناشناخته: {k}")
            out[k.strip().lower()] = args[i + 1]
        return out

    # ---------- geometry shapes (D1) ----------
    def parse_shape(name, g):
        typ = int(g[0])
        if typ == 1:
            if len(g) < 4 or g[3] <= 0:
                err(name, "دایره [1;xc;yc;r] با r مثبت است")
            return ("circle", float(g[1]), float(g[2]),
                    float(g[3]))
        if typ in (2, 3):
            n = int(g[1])
            if n < 3 or len(g) < 2 + 2 * n:
                err(name, "چندضلعی ناقص است")
            pts = np.array([g[2:2 + n], g[2 + n:2 + 2 * n]],
                           dtype=float)
            if _signed_area(pts) < 0:
                pts = pts[:, ::-1]
            return ("poly", pts)
        if typ == 4:
            if len(g) < 6 or g[3] <= 0 or g[4] <= 0:
                err(name, "بیضی [4;xc;yc;a;b;angle] است")
            return ("ellipse", float(g[1]), float(g[2]),
                    float(g[3]), float(g[4]), float(g[5]))
        err(name, f"نوع هندسهٔ پشتیبانی‌نشده: {typ}")

    def _signed_area(pts):
        x, y = pts[0], pts[1]
        return 0.5 * float(np.sum(
            x * np.roll(y, -1) - np.roll(x, -1) * y))

    def shape_polygon(shape, narc=256):
        if shape[0] == "poly":
            return shape[1]
        if shape[0] == "circle":
            _, cx, cy, r = shape
            th = np.linspace(0, 2 * math.pi, narc,
                             endpoint=False)
            return np.array([cx + r * np.cos(th),
                             cy + r * np.sin(th)])
        _, cx, cy, a, b, ang = shape
        th = np.linspace(0, 2 * math.pi, narc, endpoint=False)
        ca, sa = math.cos(ang), math.sin(ang)
        ex, ey = a * np.cos(th), b * np.sin(th)
        return np.array([cx + ca * ex - sa * ey,
                         cy + sa * ex + ca * ey])

    def point_in_shape(shape, pts):
        # pts 2 x m -> bool m (boundary counts as inside)
        if shape[0] == "circle":
            _, cx, cy, r = shape
            return (pts[0] - cx) ** 2 + (pts[1] - cy) ** 2 \
                <= r * r * (1 + 1e-12)
        if shape[0] == "ellipse":
            _, cx, cy, a, b, ang = shape
            ca, sa = math.cos(ang), math.sin(ang)
            dx, dy = pts[0] - cx, pts[1] - cy
            ex = ca * dx + sa * dy
            ey = -sa * dx + ca * dy
            return (ex / a) ** 2 + (ey / b) ** 2 \
                <= 1 + 1e-12
        return _point_in_polygon(shape[1], pts)

    def _point_in_polygon(poly, pts):
        # even-odd ray casting, vectorised over pts
        x, y = pts[0], pts[1]
        inside = np.zeros(len(x), dtype=bool)
        n = poly.shape[1]
        for i in range(n):
            x1, y1 = poly[:, i]
            x2, y2 = poly[:, (i + 1) % n]
            cond = (y1 > y) != (y2 > y)
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            inside ^= cond & (x < xin)
        return inside

    def dl_single(shape):
        if shape[0] == "poly":
            pts = shape[1]
            n = pts.shape[1]
            cols = []
            for i in range(n):
                x1, y1 = pts[:, i]
                x2, y2 = pts[:, (i + 1) % n]
                cols.append([2, x1, y1, x2, y2, 1, 0])
            return np.array(cols, dtype=float).T
        if shape[0] == "circle":
            _, cx, cy, r = shape
            cols = []
            for k in range(4):
                a1, a2 = k * math.pi / 2, (k + 1) * math.pi / 2
                cols.append([1, cx + r * math.cos(a1),
                             cy + r * math.sin(a1),
                             cx + r * math.cos(a2),
                             cy + r * math.sin(a2),
                             1, 0, cx, cy, r])
            return np.array(cols, dtype=float).T
        _, cx, cy, a, b, ang = shape
        ca, sa = math.cos(ang), math.sin(ang)

        def ept(th):
            ex, ey = a * math.cos(th), b * math.sin(th)
            return (cx + ca * ex - sa * ey,
                    cy + sa * ex + ca * ey)
        cols = []
        for k in range(4):
            x1, y1 = ept(k * math.pi / 2)
            x2, y2 = ept((k + 1) * math.pi / 2)
            cols.append([4, x1, y1, x2, y2, 1, 0, cx, cy,
                         a, b, ang])
        return np.array(cols, dtype=float).T

    def parse_formula(name, sf, names):
        toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[-+*()]",
                          sf)
        if "".join(toks) != re.sub(r"\s+", "", sf):
            err(name, "فرمول مجموعه‌ای نامعتبر است")
        pos = [0]

        def peek():
            return toks[pos[0]] if pos[0] < len(toks) \
                else None

        def take(tok=None):
            t = peek()
            if tok is not None and t != tok:
                err(name, "فرمول مجموعه‌ای نامعتبر است")
            pos[0] += 1
            return t

        # precedence (MathWorks): - highest, then *, then +
        def parse_plus():
            node = parse_times()
            while peek() == "+":
                take("+")
                node = ("+", node, parse_times())
            return node

        def parse_times():
            node = parse_minus()
            while peek() == "*":
                take("*")
                node = ("*", node, parse_minus())
            return node

        def parse_minus():
            node = parse_atom()
            while peek() == "-":
                take("-")
                node = ("-", node, parse_atom())
            return node

        def parse_atom():
            t = take()
            if t == "(":
                node = parse_plus()
                take(")")
                return node
            if t not in names:
                err(name, f"نام شکل در فرمول نیست: {t}")
            return ("shape", names.index(t))

        node = parse_plus()
        if pos[0] != len(toks):
            err(name, "فرمول مجموعه‌ای نامعتبر است")
        return node

    def eval_formula(node, membership):
        # membership: list of bool arrays
        if node[0] == "shape":
            return membership[node[1]]
        left = eval_formula(node[1], membership)
        right = eval_formula(node[2], membership)
        if node[0] == "+":
            return left | right
        if node[0] == "*":
            return left & right
        return left & ~right

    def parse_names(name, v, nshape):
        names = []
        if isinstance(v, CellArray):
            flat = [c for row in v.data for c in row]
            for c in flat:
                t = text_of(c)
                if t is None:
                    err(name, "ns نام‌های متنی است")
                names.append(t.strip())
        elif text_of(v) is not None:
            names = [text_of(v).strip()]
        else:
            a = mat(name, v, "ns")
            # columns are names in char codes, padded 0/32
            for j in range(a.shape[1]):
                chars = [chr(int(c)) for c in a[:, j]
                         if int(c) not in (0, 32)]
                names.append("".join(chars))
        if len(names) != nshape:
            err(name, "شمار نام‌های ns با شکل‌ها برابر نیست")
        return names

    def boolean_dl(name, shapes, node):
        polys = [shape_polygon(s) for s in shapes]
        segs = []  # (p1, p2, shape idx)
        for si, poly in enumerate(polys):
            for i in range(poly.shape[1]):
                segs.append((poly[:, i],
                             poly[:, (i + 1) % poly.shape[1]],
                             si))
        scale = max(1.0, max(float(np.max(np.abs(p)))
                             for p in polys))
        cols = []
        patterns = []
        seen = set()
        for (p1, p2, si) in segs:
            d = p2 - p1
            length = float(np.hypot(*d))
            if length == 0:
                continue
            cuts = [0.0, 1.0]
            for (q1, q2, sj) in segs:
                if sj == si:
                    continue
                e = q2 - q1
                denom = d[0] * e[1] - d[1] * e[0]
                if abs(denom) > 1e-14 * scale * scale:
                    t = ((q1[0] - p1[0]) * e[1]
                         - (q1[1] - p1[1]) * e[0]) / denom
                    s = ((q1[0] - p1[0]) * d[1]
                         - (q1[1] - p1[1]) * d[0]) / denom
                    if 0 < t < 1 and 0 <= s <= 1:
                        cuts.append(t)
                else:
                    # collinear: project q endpoints
                    if abs((q1[0] - p1[0]) * d[1]
                           - (q1[1] - p1[1]) * d[0]) \
                            <= 1e-12 * scale * length:
                        for q in (q1, q2):
                            t = float(np.dot(q - p1, d)
                                      / (length * length))
                            if 0 < t < 1:
                                cuts.append(t)
            cuts = sorted(set(round(c, 12) for c in cuts))
            normal = np.array([-d[1], d[0]]) / length
            # probe offset must clear the chord sagitta of
            # polygonised arcs, yet stay local
            eps = min(max(1e-9 * scale, 0.005 * length),
                      0.001 * scale)
            for k in range(len(cuts) - 1):
                a_pt = p1 + cuts[k] * d
                b_pt = p1 + cuts[k + 1] * d
                if np.hypot(*(b_pt - a_pt)) < 1e-12 * scale:
                    continue
                key = tuple(sorted([
                    (round(a_pt[0], 9), round(a_pt[1], 9)),
                    (round(b_pt[0], 9), round(b_pt[1], 9))]))
                if key in seen:
                    continue
                mid = (a_pt + b_pt) / 2
                sides = []
                for sgn in (1, -1):
                    probe = (mid + sgn * eps * normal
                             ).reshape(2, 1)
                    memb = [point_in_shape(s, probe)
                            for s in shapes]
                    sides.append((
                        bool(eval_formula(node, memb)[0]),
                        tuple(bool(m[0]) for m in memb)))
                if sides[0][0] == sides[1][0]:
                    continue
                seen.add(key)
                if sides[0][0]:
                    start, end = a_pt, b_pt
                    patterns.append(sides[0][1])
                else:
                    start, end = b_pt, a_pt
                    patterns.append(sides[1][1])
                cols.append([2, start[0], start[1], end[0],
                             end[1], 1, 0])
        if not cols:
            return np.zeros((7, 0)), np.zeros((0, len(shapes)))
        dl = np.array(cols, dtype=float).T
        uniq = sorted(set(patterns))
        bt = np.array([[1.0 if v else 0.0 for v in pat]
                       for pat in uniq])
        return dl, bt

    def b_decsg(it, a):
        name = "decsg"
        if not 1 <= len(a) <= 3:
            err(name, "dl = decsg(gd,sf,ns)")
        gd = mat(name, a[0], "gd")
        shapes = [parse_shape(name, gd[:, j])
                  for j in range(gd.shape[1])]
        if len(a) == 1:
            if len(shapes) == 1:
                dl, bt = dl_single(shapes[0]), one(1)
            else:
                node = ("shape", 0)
                for i in range(1, len(shapes)):
                    node = ("+", node, ("shape", i))
                dl, bt = boolean_dl(name, shapes, node)
        else:
            sf = text_of(a[1])
            if sf is None:
                err(name, "sf رشتهٔ فرمول مجموعه‌ای است")
            names = parse_names(name, a[2], len(shapes)) \
                if len(a) == 3 else \
                [f"S{i + 1}" for i in range(len(shapes))]
            node = parse_formula(name, sf, names)
            if len(shapes) == 1 and node == ("shape", 0):
                dl, bt = dl_single(shapes[0]), one(1)
            else:
                dl, bt = boolean_dl(name, shapes, node)
        if nout_of(it) >= 2:
            return multi_out(it, [dl, bt])
        return dl

    def b_csgdel(it, a):
        name = "csgdel"
        if len(a) not in (2, 3):
            err(name, "[dl1,bt1] = csgdel(dl,bt,bl)")
        dl = mat(name, a[0], "dl").copy()
        bt = mat(name, a[1], "bt")
        if dl.shape[0] < 7:
            err(name, "dl ماتریس هندسهٔ تجزیه‌شده است")
        if len(a) == 3:
            bl = [int(v) - 1 for v in
                  mat(name, a[2], "bl").ravel(order="F")]
        else:
            bl = list(range(dl.shape[1]))
        # union-find over region labels joined by deleted
        # border segments (both sides nonzero)
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        delete = []
        for j in bl:
            if not 0 <= j < dl.shape[1]:
                err(name, "شناسهٔ مرز بیرون بازه است")
            left, right = int(dl[5, j]), int(dl[6, j])
            if left != 0 and right != 0:
                delete.append(j)
                parent[find(left)] = find(right)
        keep = [j for j in range(dl.shape[1])
                if j not in set(delete)]
        # compact relabel of merged regions, exterior stays 0
        roots = []
        for j in keep:
            for lab in (int(dl[5, j]), int(dl[6, j])):
                if lab != 0 and find(lab) not in roots:
                    roots.append(find(lab))
        relabel = {root: i + 1 for i, root in enumerate(roots)}
        dl1 = dl[:, keep].copy() if keep else \
            np.zeros((dl.shape[0], 0))
        for jj in range(dl1.shape[1]):
            for row in (5, 6):
                lab = int(dl1[row, jj])
                dl1[row, jj] = 0 if lab == 0 else \
                    relabel[find(lab)]
        # bt rows merged by OR over merged regions
        if bt.size and bt.shape[0] >= max(
                [int(v) for v in dl[5]] + [int(v) for v in dl[6]]
                + [0]):
            bt1 = np.zeros((len(roots), bt.shape[1]))
            for lab in range(1, bt.shape[0] + 1):
                if find(lab) in relabel:
                    bt1[relabel[find(lab)] - 1] = np.maximum(
                        bt1[relabel[find(lab)] - 1],
                        bt[lab - 1])
        else:
            bt1 = bt
        if nout_of(it) >= 2:
            return multi_out(it, [dl1, bt1])
        return dl1


    # ---------- dl utilities / meshing (D2) ----------
    def dl_boundary_segments(dl):
        # segments with exactly one exterior side; if none,
        # fall back to all segments
        if dl.shape[1] == 0:
            return []
        idx = [j for j in range(dl.shape[1])
               if (dl[5, j] == 0) != (dl[6, j] == 0)]
        return idx if idx else list(range(dl.shape[1]))

    def segment_points(dl, j, nsub=1):
        typ = int(dl[0, j])
        p1 = dl[1:3, j]
        p2 = dl[3:5, j]
        if typ == 1 and dl.shape[0] >= 10:
            cx, cy, r = dl[7, j], dl[8, j], dl[9, j]
            a1 = math.atan2(p1[1] - cy, p1[0] - cx)
            a2 = math.atan2(p2[1] - cy, p2[0] - cx)
            # orientation: selected region left of travel;
            # arc from p1 to p2 the short signed way that
            # keeps centre on the right for a CCW outer arc
            while a2 <= a1:
                a2 += 2 * math.pi
            if a2 - a1 > math.pi + 1e-9 and dl[5, j] != 0:
                a2 -= 2 * math.pi
            th = np.linspace(a1, a2, nsub + 1)
            return np.array([cx + r * np.cos(th),
                             cy + r * np.sin(th)])
        if typ == 4 and dl.shape[0] >= 12:
            cx, cy = dl[7, j], dl[8, j]
            aa, bb, ang = dl[9, j], dl[10, j], dl[11, j]
            ca, sa = math.cos(ang), math.sin(ang)

            def param(pt):
                dx, dy = pt[0] - cx, pt[1] - cy
                return math.atan2((-sa * dx + ca * dy) / bb,
                                  (ca * dx + sa * dy) / aa)
            a1, a2 = param(p1), param(p2)
            while a2 <= a1:
                a2 += 2 * math.pi
            if a2 - a1 > math.pi + 1e-9 and dl[5, j] != 0:
                a2 -= 2 * math.pi
            th = np.linspace(a1, a2, nsub + 1)
            ex, ey = aa * np.cos(th), bb * np.sin(th)
            return np.array([cx + ca * ex - sa * ey,
                             cy + sa * ex + ca * ey])
        ts = np.linspace(0, 1, nsub + 1)
        return p1.reshape(2, 1) + np.outer(p2 - p1, ts)

    def segment_length(dl, j):
        pts = segment_points(dl, j, 16)
        return float(np.sum(np.hypot(*np.diff(pts, axis=1))))

    def dl_bbox(dl):
        pts = []
        for j in dl_boundary_segments(dl):
            pts.append(segment_points(dl, j, 32))
        allpts = np.hstack(pts)
        return (allpts[0].min(), allpts[0].max(),
                allpts[1].min(), allpts[1].max())

    def point_in_dl(dl, pts):
        # even-odd over polygonised boundary segments
        inside = np.zeros(pts.shape[1], dtype=bool)
        for j in dl_boundary_segments(dl):
            poly = segment_points(dl, j, 24)
            for i in range(poly.shape[1] - 1):
                x1, y1 = poly[:, i]
                x2, y2 = poly[:, i + 1]
                cond = (y1 > pts[1]) != (y2 > pts[1])
                with np.errstate(divide="ignore",
                                 invalid="ignore"):
                    xin = x1 + (pts[1] - y1) * (x2 - x1) \
                        / (y2 - y1)
                inside ^= cond & (pts[0] < xin)
        return inside

    def dist_to_dl(dl, pts):
        # distance to polygonised boundary (chunked)
        bpts = []
        for j in dl_boundary_segments(dl):
            bpts.append(segment_points(
                dl, j, max(8, int(segment_length(dl, j)
                                  / 0.02) + 1))[:, :-1])
        bpts = np.hstack(bpts)
        out = np.full(pts.shape[1], np.inf)
        for i in range(pts.shape[1]):
            d2 = np.sum((bpts - pts[:, i:i + 1]) ** 2, axis=0)
            out[i] = math.sqrt(float(d2.min()))
        return out

    def is_rectangle_dl(dl):
        if dl.shape[1] != 4 or np.any(dl[0] != 2):
            return False
        x0, x1, y0, y1 = dl_bbox(dl)
        corners = {(round(x0, 9), round(y0, 9)),
                   (round(x1, 9), round(y0, 9)),
                   (round(x1, 9), round(y1, 9)),
                   (round(x0, 9), round(y1, 9))}
        ends = set()
        for j in range(4):
            ends.add((round(dl[1, j], 9), round(dl[2, j], 9)))
            ends.add((round(dl[3, j], 9), round(dl[4, j], 9)))
        return ends == corners

    def unstructured_mesh(name, dl, h, hgrad=None,
                          jiggle=0):
        from scipy.spatial import Delaunay
        x0, x1, y0, y1 = dl_bbox(dl)
        hb = h / 2 if hgrad else h
        # boundary points, subdivided per segment
        bpts = []
        bedges = []  # (i, j, segment id) 0-based points
        point_index = {}

        def add_point(pt):
            key = (round(float(pt[0]), 9),
                   round(float(pt[1]), 9))
            if key not in point_index:
                point_index[key] = len(bpts)
                bpts.append(np.array(pt, dtype=float))
            return point_index[key]

        for j in dl_boundary_segments(dl):
            nsub = max(1, int(math.ceil(
                segment_length(dl, j) / hb)))
            pts = segment_points(dl, j, nsub)
            ids = [add_point(pts[:, k])
                   for k in range(pts.shape[1])]
            for k in range(nsub):
                bedges.append((ids[k], ids[k + 1], j + 1))
        nb = len(bpts)
        # interior triangular lattice, thinned by grading
        smin = hb
        cand = []
        row = 0
        yy = y0 + smin * math.sqrt(3) / 2
        while yy < y1 - 1e-12:
            offset = smin / 2 if row % 2 else 0.0
            xx = x0 + offset + smin / 2
            while xx < x1 - 1e-12:
                # deterministic jitter, hash of lattice site
                hx = math.sin(xx * 127.1 + yy * 311.7) * 43758.5453
                hy = math.sin(xx * 269.5 + yy * 183.3) * 28001.8384
                jx = (hx - math.floor(hx) - 0.5) * 0.3 * smin
                jy = (hy - math.floor(hy) - 0.5) * 0.3 * smin
                cand.append([xx + jx, yy + jy])
                xx += smin
            yy += smin * math.sqrt(3) / 2
            row += 1
        if cand:
            cand = np.array(cand, dtype=float).T
            inside = point_in_dl(dl, cand)
            dist = dist_to_dl(dl, cand)
            if hgrad:
                slocal = np.minimum(
                    h, hb * hgrad ** (dist / hb))
                keep_prob = (smin / slocal) ** 2
                hashes = np.array([
                    (math.sin(cand[0, i] * 12.9898
                              + cand[1, i] * 78.233)
                     * 43758.5453) % 1.0
                    for i in range(cand.shape[1])])
                keep = inside & (dist > 0.35 * slocal) \
                    & (hashes < keep_prob)
            else:
                keep = inside & (dist > 0.35 * h)
            interior = cand[:, keep]
        else:
            interior = np.zeros((2, 0))
        pts = np.hstack([np.array(bpts).T, interior]) \
            if nb else interior
        if pts.shape[1] < 3:
            err(name, "مش ساخته نشد؛ Hmax را کوچک‌تر کنید")
        tri = Delaunay(pts.T)
        tris = []
        for simplex in tri.simplices:
            cent = pts[:, simplex].mean(axis=1).reshape(2, 1)
            if not point_in_dl(dl, cent)[0]:
                continue
            a_, b_, c_ = simplex
            area2 = ((pts[0, b_] - pts[0, a_])
                     * (pts[1, c_] - pts[1, a_])
                     - (pts[0, c_] - pts[0, a_])
                     * (pts[1, b_] - pts[1, a_]))
            if abs(area2) < 1e-14:
                continue
            if area2 < 0:
                b_, c_ = c_, b_
            tris.append([a_ + 1, b_ + 1, c_ + 1, 1])
        if not tris:
            err(name, "مش ساخته نشد؛ Hmax را کوچک‌تر کنید")
        t = np.array(tris, dtype=float).T
        e = np.array([[i + 1, j + 1, 0, 1, seg, 1, 0]
                      for (i, j, seg) in bedges],
                     dtype=float).T if bedges else \
            np.zeros((7, 0))
        p = pts
        for _ in range(int(jiggle)):
            p = _jiggle_once(p, e, t)
        return p, e, t

    def _jiggle_once(p, e, t):
        boundary = set()
        if e.size:
            boundary = set(int(v) - 1 for v in
                           np.concatenate([e[0], e[1]]))
        nbrs = [set() for _ in range(p.shape[1])]
        idx = t[:3].astype(int) - 1
        for k in range(t.shape[1]):
            for i in idx[:, k]:
                nbrs[i].update(j for j in idx[:, k] if j != i)
        q = p.copy()
        for i in range(p.shape[1]):
            if i not in boundary and nbrs[i]:
                q[:, i] = np.mean(p[:, sorted(nbrs[i])], axis=1)
        return q

    def b_initmesh(it, a):
        name = "initmesh"
        if not a:
            err(name, "[p,e,t] = initmesh(g,'Hmax',h)")
        if is_handle(a[0]) or text_of(a[0]) is not None:
            err(name, "هندسهٔ تابعی initmesh پشتیبانی نمی‌شود")
        dl = mat(name, a[0], "g")
        o = nv(name, a[1:], {"hmax", "hgrad", "jiggle",
                             "jiggleiter", "init", "mesher",
                             "mesherversion"})
        x0, x1, y0, y1 = dl_bbox(dl)
        h = scalar(name, o["hmax"], "Hmax") if "hmax" in o \
            else max(x1 - x0, y1 - y0) / 8
        if h <= 0:
            err(name, "Hmax مثبت است")
        hgrad = scalar(name, o["hgrad"], "Hgrad") \
            if "hgrad" in o else None
        if hgrad is not None and not 1 <= hgrad <= 2:
            err(name, "Hgrad در بازهٔ [1,2] است")
        jiggle = 0
        if "jiggleiter" in o:
            jiggle = int(scalar(name, o["jiggleiter"],
                                "JiggleIter"))
        elif "jiggle" in o:
            jiggle = 1
        if is_rectangle_dl(dl) and hgrad is None \
                and not jiggle:
            outs = call_orig(name, it, a, 3)
            return multi_out(it, outs[:max(nout_of(it), 1)])
        p, e, t = unstructured_mesh(name, dl, h, hgrad,
                                    jiggle)
        outs = [p, e, t]
        return multi_out(it, outs[:max(nout_of(it), 1)]) \
            if nout_of(it) != 3 else multi_out(it, outs)

    # ---------- coefficients (D4, D7) ----------
    def tri_geom(p, t):
        idx = t[:3].astype(int) - 1
        x = p[0][idx]
        y = p[1][idx]
        d = ((x[1] - x[0]) * (y[2] - y[0])
             - (x[2] - x[0]) * (y[1] - y[0]))
        b = np.array([y[1] - y[2], y[2] - y[0], y[0] - y[1]])
        c_ = np.array([x[2] - x[1], x[0] - x[2],
                       x[1] - x[0]])
        return idx, x, y, d, b, c_

    def grads(p, t, u):
        idx, x, y, d, b, c_ = tri_geom(p, t)
        ux = np.sum(b * u[idx], axis=0) / d
        uy = np.sum(c_ * u[idx], axis=0) / d
        return ux, uy

    def handle_kind(v):
        params = list(getattr(v, "params", []) or [])
        if params and params[0] in ("location", "region"):
            return "location"
        if len(params) >= 4:
            return "legacy"
        if len(params) == 3 and params[0] == "p":
            return "legacy"
        return "xy"

    def coeff_is_dynamic(v):
        if is_handle(v):
            params = list(getattr(v, "params", []) or [])
            return handle_kind(v) in ("location", "legacy") \
                or any(p in ("time", "t", "state")
                       for p in params)
        txt = text_of(v)
        return txt is not None and bool(
            re.search(r"\b(t|u|ux|uy)\b", txt))

    def eval_text_coeff(name, txt, pts, u_pts, ux_pts,
                        uy_pts, time):
        expr = txt.strip()
        if not re.fullmatch(
                r"[A-Za-z0-9_+\-*/().^,\s]+", expr):
            err(name, "عبارت ضریب نامعتبر است")
        expr = expr.replace(".^", "**").replace("^", "**")
        expr = expr.replace(".*", "*").replace("./", "/")
        names = {"x": pts[0], "y": pts[1], "t": time,
                 "u": u_pts, "ux": ux_pts, "uy": uy_pts,
                 "sd": np.ones(pts.shape[1]),
                 "sin": np.sin, "cos": np.cos, "exp": np.exp,
                 "log": np.log, "sqrt": np.sqrt,
                 "abs": np.abs, "pi": math.pi}
        used = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr))
        if not used <= set(names):
            err(name, f"نام ناشناخته در عبارت ضریب: {used}")
        try:
            out = eval(expr, {"__builtins__": {}}, names)
        except Exception as exc:
            err(name, f"عبارت ضریب ارزیابی نشد: {exc}")
        return np.asarray(out, dtype=float)

    def coeff_points(name, it, v, pts, p, t, u_nodes, time,
                     what):
        """Coefficient values at pts (2 x m).

        Returns array shape (m,) for scalar coefficients or
        (m,2,2) for a tensor c.  u_nodes gives state values
        interpolated by the caller through u_pts hooks:
        here state.u is the nodal-average at triangle
        centroids when pts are centroids, else zeros unless
        the caller passes u_nodes as ('pts', values)."""
        m = pts.shape[1]
        if isinstance(u_nodes, tuple) and u_nodes \
                and u_nodes[0] == "pts":
            u_pts = np.asarray(u_nodes[1], dtype=float)
            ux_pts = np.asarray(u_nodes[2], dtype=float)
            uy_pts = np.asarray(u_nodes[3], dtype=float)
        elif u_nodes is not None and t is not None \
                and m == t.shape[1]:
            idx = t[:3].astype(int) - 1
            u_pts = np.asarray(u_nodes, dtype=float)[idx] \
                .mean(axis=0)
            ux_pts, uy_pts = grads(
                p, t, np.asarray(u_nodes, dtype=float))
        else:
            u_pts = np.zeros(m)
            ux_pts = np.zeros(m)
            uy_pts = np.zeros(m)
        if is_handle(v):
            kind = handle_kind(v)
            params = list(getattr(v, "params", []) or [])
            if kind == "location":
                location = struct({
                    "x": pts[0].reshape(1, -1),
                    "y": pts[1].reshape(1, -1),
                    "z": np.zeros((1, m)),
                    "subdomain": np.ones((1, m))})
                state = struct({
                    "u": u_pts.reshape(1, -1),
                    "ux": ux_pts.reshape(1, -1),
                    "uy": uy_pts.reshape(1, -1),
                    "uz": np.zeros((1, m)),
                    "time": one(time)})
                args = [location, state][:max(len(params), 1)]
                out = it.call_handle(v, args, 1)
            elif kind == "legacy":
                u_arg = col(u_nodes) if isinstance(
                    u_nodes, np.ndarray) else \
                    np.zeros((p.shape[1], 1))
                args = [p, t, u_arg, one(time)][:len(params)]
                out = it.call_handle(v, args, 1)
            elif len(params) == 3:
                out = it.call_handle(
                    v, [pts[0].reshape(1, -1),
                        pts[1].reshape(1, -1), one(time)], 1)
            elif len(params) == 1:
                out = it.call_handle(
                    v, [pts[0].reshape(1, -1)], 1)
            else:
                out = it.call_handle(
                    v, [pts[0].reshape(1, -1),
                        pts[1].reshape(1, -1)], 1)
            return _coeff_array(name, out, m, what)
        txt = text_of(v)
        if txt is not None:
            out = eval_text_coeff(name, txt, pts, u_pts,
                                  ux_pts, uy_pts, time)
            return _coeff_array(name, out, m, what)
        return _coeff_array(name, v, m, what)

    def _coeff_array(name, out, m, what):
        if isinstance(out, np.ndarray) and out.ndim == 1:
            out = out.reshape(1, -1)
        a = mat(name, out, what)
        if a.size == 1:
            return np.full(m, a.ravel()[0])
        if a.shape == (2, 2) and what == "c":
            return np.tile(a, (m, 1, 1))
        if a.shape[1] == m and a.shape[0] in (2, 3, 4) \
                and what == "c" and a.size != m:
            # tensor rows: [c11;c12;c21;c22] or symmetric
            # [c11;c12;c22] or diagonal [c11;c22]
            tensor = np.zeros((m, 2, 2))
            if a.shape[0] == 4:
                tensor[:, 0, 0], tensor[:, 0, 1] = a[0], a[1]
                tensor[:, 1, 0], tensor[:, 1, 1] = a[2], a[3]
            elif a.shape[0] == 3:
                tensor[:, 0, 0], tensor[:, 0, 1] = a[0], a[1]
                tensor[:, 1, 0], tensor[:, 1, 1] = a[1], a[2]
            else:
                tensor[:, 0, 0], tensor[:, 1, 1] = a[0], a[1]
            return tensor
        arr = a.ravel(order="F")
        if arr.size == m:
            return arr
        err(name, f"{what} اسکالر یا به‌شمار نقطهٔ ارزیابی است")

    def assemble(name, it, p, t, cv, av, fv, u_nodes=None,
                 time=0.0, mask=None):
        idx, x, y, d, b, c_ = tri_geom(p, t)
        nt = t.shape[1]
        cent = np.array([x.mean(axis=0), y.mean(axis=0)])
        cval = coeff_points(name, it, cv, cent, p, t,
                            u_nodes, time, "c")
        aval = coeff_points(name, it, av, cent, p, t,
                            u_nodes, time, "a")
        fval = coeff_points(name, it, fv, cent, p, t,
                            u_nodes, time, "f")
        if aval.ndim != 1 or fval.ndim != 1:
            err(name, "a و f اسکالرند")
        n = p.shape[1]
        K = np.zeros((n, n))
        M = np.zeros((n, n))
        F = np.zeros(n)
        area = np.abs(d) / 2
        # gradients of basis functions: grad phi_i =
        # (b_i, c_i) / d
        for k in range(nt):
            if mask is not None and not mask[k]:
                continue
            nodes = idx[:, k]
            grad = np.array([b[:, k], c_[:, k]]) / d[k]
            if cval.ndim == 3:
                ke = area[k] * grad.T @ cval[k] @ grad
            else:
                ke = cval[k] * area[k] * (grad.T @ grad)
            me = aval[k] * area[k] / 12 * (
                np.ones((3, 3)) + np.eye(3))
            fe = fval[k] * area[k] / 3 * np.ones(3)
            for i in range(3):
                F[nodes[i]] += fe[i]
                for j in range(3):
                    K[nodes[i], nodes[j]] += ke[i, j]
                    M[nodes[i], nodes[j]] += me[i, j]
        return K, M, F

    def boundary(name, bmat, p, e):
        n = p.shape[1]
        Q = np.zeros((n, n))
        G = np.zeros(n)
        Hm = np.zeros((n, n))
        R = np.zeros(n)
        if bmat is None or bmat.size == 0 or e.size == 0:
            return Q, G, Hm, R
        for k in range(e.shape[1]):
            seg = int(e[4, k]) - 1 if e.shape[0] > 4 else 0
            if seg < 0 or seg >= bmat.shape[1]:
                continue
            bc = bmat[:, seg]
            typ = int(bc[0])
            if bmat.shape[0] >= 4:
                v1, v2 = bc[2], bc[3]
            else:
                v1, v2 = bc[1], bc[2]
            i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
            L = float(np.hypot(*(p[:, i] - p[:, j])))
            em = L / 6 * np.array([[2.0, 1.0], [1.0, 2.0]])
            ev = L / 2 * np.ones(2)
            if typ == 0:
                for ii, ni in enumerate((i, j)):
                    G[ni] += v2 * ev[ii]
                    for jj, nj in enumerate((i, j)):
                        Q[ni, nj] += v1 * em[ii, jj]
            else:
                for ii, ni in enumerate((i, j)):
                    R[ni] += v2 * ev[ii]
                    for jj, nj in enumerate((i, j)):
                        Hm[ni, nj] += v1 * em[ii, jj]
        return Q, G, Hm, R

    def parse_b(name, v):
        if is_handle(v) or text_of(v) is not None:
            err(name, "شرط مرزی تابعی/متنی پشتیبانی نمی‌شود")
        m = mat(name, v, "b")
        return m if m.size else np.zeros((0, 0))

    def solve_dirichlet(K, F, Hm, R):
        n = len(F)
        u = np.zeros(n)
        fixed = np.abs(np.diag(Hm)) > 0
        if np.any(fixed):
            try:
                u[fixed] = np.linalg.solve(
                    Hm[np.ix_(fixed, fixed)], R[fixed])
            except np.linalg.LinAlgError:
                u[fixed] = R[fixed] / np.diag(Hm)[fixed]
        free = ~fixed
        if np.any(free):
            rhs = F[free] - K[np.ix_(free, fixed)] @ u[fixed]
            u[free] = np.linalg.solve(
                K[np.ix_(free, free)], rhs)
        return u, fixed

    def elliptic_solve(name, it, bmat, p, e, t, cv, av, fv,
                       u0=None, time=0.0):
        dynamic = any(coeff_is_dynamic(v)
                      for v in (cv, av, fv))
        u = np.zeros(p.shape[1]) if u0 is None else \
            np.asarray(u0, dtype=float).copy()
        for _ in range(50 if dynamic else 1):
            K, M, F = assemble(name, it, p, t, cv, av, fv,
                               u_nodes=u, time=time)
            Q, G, Hm, R = boundary(name, bmat, p, e)
            u_new, _ = solve_dirichlet(K + M + Q, F + G,
                                       Hm, R)
            if np.max(np.abs(u_new - u)) < 1e-12:
                return u_new
            u = u_new
        return u

    def b_assema(it, a):
        name = "assema"
        if len(a) != 5:
            err(name, "[K,M,F] = assema(p,t,c,a,f)")
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        K, M, F = assemble(name, it, p, t, a[2], a[3], a[4])
        return multi_out(it, [SparseArray(K), SparseArray(M),
                              col(F)])

    def b_elliptic(it, a):
        name = "elliptic"
        if len(a) != 7:
            err(name, "u = elliptic(b,p,e,t,c,a,f)")
        bmat = parse_b(name, a[0])
        p = mat(name, a[1], "p")
        e = mat(name, a[2], "e")
        t = mat(name, a[3], "t")
        return col(elliptic_solve(name, it, bmat, p, e, t,
                                  a[4], a[5], a[6]))

    def b_pdecgrad(it, a):
        name = "pdecgrad"
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        u = mat(name, a[3], "u").ravel(order="F")
        idx, x, y, d, b, c_ = tri_geom(p, t)
        cent = np.array([x.mean(axis=0), y.mean(axis=0)])
        cval = coeff_points(name, it, a[2], cent, p, t, u,
                            0.0, "c")
        ux, uy = grads(p, t, u)
        if cval.ndim == 3:
            qx = cval[:, 0, 0] * ux + cval[:, 0, 1] * uy
            qy = cval[:, 1, 0] * ux + cval[:, 1, 1] * uy
        else:
            qx, qy = cval * ux, cval * uy
        return multi_out(it, [qx.reshape(1, -1),
                              qy.reshape(1, -1)])


    # ---------- assempde forms (D3) ----------
    def reduced_form(K, M, F, Q, G, Hm, R):
        A = K + M + Q
        rhs = F + G
        if Hm.size == 0 or not np.any(Hm):
            return A, rhs, np.eye(len(rhs)), np.zeros(len(rhs))
        # B spans null(H); ud solves H ud = R (least norm)
        _, sv, vt = np.linalg.svd(Hm)
        rank = int(np.sum(sv > max(Hm.shape) * (sv[0]
                                                 if len(sv)
                                                 else 0)
                          * 1e-12))
        B = vt[rank:].T
        ud = np.linalg.lstsq(Hm, R, rcond=None)[0]
        Kc = B.T @ A @ B
        Fc = B.T @ (rhs - A @ ud)
        return Kc, Fc, B, ud

    def stiff_form(K, M, F, Q, G, Hm, R):
        A = K + M + Q
        rhs = F + G
        if Hm.size == 0 or not np.any(Hm):
            return A, rhs
        scale = float(np.max(np.abs(np.diag(A)))) or 1.0
        alpha = 1e6 * scale
        Ks = A + alpha * (Hm.T @ Hm)
        Fs = rhs + alpha * (Hm.T @ R)
        return Ks, Fs

    def assempde_outputs(it, mats):
        K, M, F, Q, G, Hm, R = mats
        nout = nout_of(it)
        if nout <= 1:
            Kc, Fc, B, ud = reduced_form(K, M, F, Q, G, Hm, R)
            return col(B @ np.linalg.solve(Kc, Fc) + ud)
        if nout == 2:
            Ks, Fs = stiff_form(K, M, F, Q, G, Hm, R)
            return multi_out(it, [SparseArray(Ks), col(Fs)])
        if nout == 4:
            Kc, Fc, B, ud = reduced_form(K, M, F, Q, G, Hm, R)
            return multi_out(it, [SparseArray(Kc), col(Fc),
                                  SparseArray(B), col(ud)])
        if nout == 7:
            return multi_out(it, [SparseArray(K),
                                  SparseArray(M), col(F),
                                  SparseArray(Q), col(G),
                                  SparseArray(Hm), col(R)])
        err("assempde",
            "خروجی‌های مستند ۱ یا ۲ یا ۴ یا ۷ تاست")

    def _is_matrix_form(a):
        if len(a) != 7:
            return False
        if isinstance(a[0], SparseArray):
            return True
        try:
            shapes = []
            for v in a:
                if isinstance(v, SparseArray):
                    shapes.append(v.full().shape)
                else:
                    shapes.append(np.asarray(
                        as_array(v), dtype=float).shape)
        except Exception:
            return False
        # legacy form: b (<=4 x ns), p (2 x n), e (7 x ne),
        # t (4 x nt)
        if len(shapes[1]) == 2 and shapes[1][0] == 2 and \
                len(shapes[2]) == 2 and shapes[2][0] == 7 and \
                len(shapes[3]) == 2 and shapes[3][0] == 4:
            return False
        return shapes[0][0] == shapes[0][1] == shapes[1][0]

    def b_assempde(it, a):
        name = "assempde"
        if len(a) >= 1 and is_model(a[0]):
            if len(a) != 4:
                err(name, "u = assempde(model,c,a,f)")
            mats, _info = model_matrices(
                name, it, a[0], coef_override=(a[1], a[2],
                                               a[3]))
            return assempde_outputs(it, mats)
        if _is_matrix_form(a):
            mats = []
            for v in a:
                mv = mat(name, v, "ماتریس المان محدود")
                mats.append(mv)
            K, M, F, Q, G, Hm, R = mats
            return assempde_outputs(
                it, (K, M, F.ravel(order="F"), Q,
                     G.ravel(order="F"), Hm,
                     R.ravel(order="F")))
        if len(a) < 7:
            err(name, "u = assempde(b,p,e,t,c,a,f)")
        bmat = parse_b(name, a[0])
        p = mat(name, a[1], "p")
        e = mat(name, a[2], "e")
        t = mat(name, a[3], "t")
        u0 = None
        time = 0.0
        sdl = None
        rest = list(a[7:])
        # documented tails: u0, time, [],sdl combinations
        if rest and mat(name, rest[0]).size == 0:
            rest = rest[1:]
            if rest:
                sdl = mat(name, rest[0], "sdl").ravel(
                    order="F")
                rest = rest[1:]
        if rest:
            first = mat(name, rest[0])
            if first.size == 1:
                time = float(first.ravel()[0])
            else:
                u0 = first.ravel(order="F")
            rest = rest[1:]
        if rest:
            second = mat(name, rest[0])
            if second.size == 0:
                rest = rest[1:]
                if rest:
                    sdl = mat(name, rest[0], "sdl").ravel(
                        order="F")
            elif second.size == 1:
                time = float(second.ravel()[0])
                rest = rest[1:]
                if rest:
                    sdl = mat(name, rest[0], "sdl").ravel(
                        order="F")
        mask = None
        if sdl is not None and t.shape[0] > 3:
            mask = np.isin(t[3], sdl)
        dynamic = any(coeff_is_dynamic(v) for v in a[4:7])
        u = np.zeros(p.shape[1]) if u0 is None else u0.copy()
        mats = None
        for _ in range(50 if dynamic and nout_of(it) <= 1
                       else 1):
            K, M, F = assemble(name, it, p, t, a[4], a[5],
                               a[6], u_nodes=u, time=time,
                               mask=mask)
            Q, G, Hm, R = boundary(name, bmat, p, e)
            mats = (K, M, F, Q, G, Hm, R)
            if nout_of(it) > 1:
                break
            Kc, Fc, B, ud = reduced_form(*mats)
            u_new = B @ np.linalg.solve(Kc, Fc) + ud
            if np.max(np.abs(u_new - u)) < 1e-12:
                u = u_new
                break
            u = u_new
        if nout_of(it) <= 1:
            return col(u)
        return assempde_outputs(it, mats)

    # ---------- time-dependent solvers (D7) ----------
    def time_solve(name, it, a, second_order):
        from scipy.linalg import expm
        off = 1 if second_order else 0
        tlist = mat(name, a[1 + off], "tlist").ravel(
            order="F")
        bmat = parse_b(name, a[2 + off])
        p = mat(name, a[3 + off], "p")
        e = mat(name, a[4 + off], "e")
        t = mat(name, a[5 + off], "t")
        cv, av, fv, dv = a[6 + off:10 + off]
        n = p.shape[1]

        def vec_of(v, time):
            if is_handle(v):
                kind = handle_kind(v)
                if kind == "location":
                    location = struct({
                        "x": p[0].reshape(1, -1),
                        "y": p[1].reshape(1, -1)})
                    state = struct({"time": one(time)})
                    out = it.call_handle(
                        v, [location, state], 1)
                else:
                    out = it.call_handle(
                        v, [p[0].reshape(1, -1),
                            p[1].reshape(1, -1)], 1)
                arr = mat(name, out).ravel(order="F")
            else:
                arr = mat(name, v).ravel(order="F")
            return np.full(n, arr[0]) if arr.size == 1 \
                else arr

        _, _, _, _, _, _ = tri_geom(p, t)
        Q0, G0, Hm, R = boundary(name, bmat, p, e)
        fixed = np.abs(np.diag(Hm)) > 0
        free = ~fixed
        u_dir = np.zeros(n)
        if np.any(fixed):
            try:
                u_dir[fixed] = np.linalg.solve(
                    Hm[np.ix_(fixed, fixed)], R[fixed])
            except np.linalg.LinAlgError:
                u_dir[fixed] = R[fixed] / np.diag(Hm)[fixed]
        u_cur = vec_of(a[0], tlist[0]).astype(float).copy()
        u_cur[fixed] = u_dir[fixed]
        v_cur = vec_of(a[1], tlist[0]).astype(float).copy() \
            if second_order else np.zeros(n)
        dynamic = any(coeff_is_dynamic(v)
                      for v in (cv, av, fv, dv))
        out = np.zeros((n, len(tlist)))

        def system(time, u_state):
            K, Ma, F = assemble(name, it, p, t, cv, av, fv,
                                u_nodes=u_state, time=time)
            _, Md, _ = assemble(name, it, p, t, 0.0, dv, 0.0,
                                u_nodes=u_state, time=time)
            K = K + Ma + Q0
            F = F + G0
            Kf = K[np.ix_(free, free)]
            Mf = Md[np.ix_(free, free)]
            rhs = F[free] - K[np.ix_(free, fixed)] \
                @ u_dir[fixed]
            return Kf, Mf, rhs

        for i, tt in enumerate(tlist):
            if i > 0 and tt > tlist[i - 1]:
                dt_total = tt - tlist[i - 1]
                nsub = 1 if not dynamic else max(
                    1, int(math.ceil(dt_total / 0.002)))
                nsub = min(nsub, 5000)
                dt = dt_total / nsub
                for sub in range(nsub):
                    t_mid = tlist[i - 1] + (sub + 0.5) * dt
                    Kf, Mf, rhs = system(t_mid, u_cur)
                    Minv = np.linalg.inv(Mf)
                    if not second_order:
                        A = -Minv @ Kf
                        bvec = Minv @ rhs
                        # augmented exponential for affine ODE
                        m = len(bvec)
                        aug = np.zeros((m + 1, m + 1))
                        aug[:m, :m] = A
                        aug[:m, m] = bvec
                        step = expm(aug * dt)
                        y = step[:m, :m] @ u_cur[free] \
                            + step[:m, m]
                        u_cur = u_dir.copy()
                        u_cur[free] = y
                    else:
                        m = int(free.sum())
                        A = np.zeros((2 * m, 2 * m))
                        A[:m, m:] = np.eye(m)
                        A[m:, :m] = -Minv @ Kf
                        bvec = np.concatenate(
                            [np.zeros(m), Minv @ rhs])
                        aug = np.zeros((2 * m + 1, 2 * m + 1))
                        aug[:2 * m, :2 * m] = A
                        aug[:2 * m, 2 * m] = bvec
                        step = expm(aug * dt)
                        state = np.concatenate(
                            [u_cur[free], v_cur[free]])
                        state = step[:2 * m, :2 * m] @ state \
                            + step[:2 * m, 2 * m]
                        u_cur = u_dir.copy()
                        u_cur[free] = state[:m]
                        v_cur = np.zeros(n)
                        v_cur[free] = state[m:]
            out[:, i] = u_cur
        return out

    def b_parabolic(it, a):
        if len(a) != 10:
            err("parabolic",
                "u = parabolic(u0,tlist,b,p,e,t,c,a,f,d)")
        return time_solve("parabolic", it, a, False)

    def b_hyperbol(it, a):
        if len(a) != 11:
            err("hyperbol",
                "u = hyperbol(u0,ut0,tlist,b,p,e,t,c,a,f,d)")
        return time_solve("hyperbol", it, a, True)


    # ---------- error estimator / adaptmesh (D8) ----------
    def error_indicator(name, it, p, t, cv, av, fv, u,
                         alpha, beta, m_order):
        idx, x, y, d, b, c_ = tri_geom(p, t)
        nt = t.shape[1]
        cent = np.array([x.mean(axis=0), y.mean(axis=0)])
        cval = coeff_points(name, it, cv, cent, p, t, u,
                            0.0, "c")
        aval = coeff_points(name, it, av, cent, p, t, u,
                            0.0, "a")
        fval = coeff_points(name, it, fv, cent, p, t, u,
                            0.0, "f")
        ux, uy = grads(p, t, u)
        if cval.ndim == 3:
            qx = cval[:, 0, 0] * ux + cval[:, 0, 1] * uy
            qy = cval[:, 1, 0] * ux + cval[:, 1, 1] * uy
        else:
            qx, qy = cval * ux, cval * uy
        area = np.abs(d) / 2
        h_tri = np.sqrt(2 * area)
        u_cent = u[idx].mean(axis=0)
        residual = fval - aval * u_cent
        eta2 = alpha * h_tri ** (2 * m_order) * area \
            * residual ** 2
        edges = {}
        for k in range(nt):
            for i, j in [(0, 1), (1, 2), (2, 0)]:
                key = tuple(sorted((int(idx[i, k]),
                                    int(idx[j, k]))))
                edges.setdefault(key, []).append(k)
        for (i, j), ks in edges.items():
            if len(ks) != 2:
                continue
            dvec = p[:, j] - p[:, i]
            length = float(np.hypot(*dvec))
            if length == 0:
                continue
            normal = np.array([dvec[1], -dvec[0]]) / length
            jump = (qx[ks[0]] - qx[ks[1]]) * normal[0] \
                + (qy[ks[0]] - qy[ks[1]]) * normal[1]
            contrib = beta * length ** (2 * m_order - 1) \
                * length * jump ** 2
            for k in ks:
                eta2[k] += contrib
        return np.maximum(eta2, 0).reshape(1, -1)

    def b_pdejmps(it, a):
        name = "pdejmps"
        if len(a) != 9:
            err(name, "errf = pdejmps(p,t,c,a,f,u,alpha,"
                      "beta,m)")
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        u = mat(name, a[5], "u").ravel(order="F")
        return error_indicator(
            name, it, p, t, a[2], a[3], a[4], u,
            scalar(name, a[6], "alpha"),
            scalar(name, a[7], "beta"),
            scalar(name, a[8], "m"))

    def select_worst(errf, par):
        errf = np.asarray(errf, dtype=float).ravel()
        if errf.size == 0 or errf.max() <= 0:
            return np.zeros(0, dtype=int)
        return np.where(errf > par * errf.max())[0]

    def select_gsc(errf, par, u):
        errf = np.asarray(errf, dtype=float).ravel()
        if errf.size == 0 or errf.max() <= 0:
            return np.zeros(0, dtype=int)
        # equidistribution criterion: indicator above par
        # times its root-mean-square over the mesh
        scale = float(np.sqrt(np.mean(errf ** 2)))
        return np.where(errf > par * scale)[0]

    def b_pdeadworst(it, a):
        name = "pdeadworst"
        if len(a) != 8:
            err(name, "it = pdeadworst(p,t,cc,aa,ff,u,errf,"
                      "Par)")
        errf = mat(name, a[6], "errf")
        par = scalar(name, a[7], "Par")
        return (select_worst(errf, par) + 1).reshape(1, -1) \
            .astype(float)

    def b_pdeadgsc(it, a):
        name = "pdeadgsc"
        if len(a) != 8:
            err(name, "it = pdeadgsc(p,t,cc,aa,ff,u,errf,"
                      "Par)")
        errf = mat(name, a[6], "errf")
        u = mat(name, a[5], "u").ravel(order="F")
        par = scalar(name, a[7], "Par")
        return (select_gsc(errf, par, u) + 1).reshape(1, -1) \
            .astype(float)

    def refine_uniform(p, e, t):
        pts = [tuple(p[:, i]) for i in range(p.shape[1])]
        mid = {}

        def midpoint(i, j):
            key = (min(i, j), max(i, j))
            if key not in mid:
                pts.append(tuple((p[:, i] + p[:, j]) / 2))
                mid[key] = len(pts)
            return mid[key]

        tris = []
        for k in range(t.shape[1]):
            i, j, l = (int(t[0, k]) - 1, int(t[1, k]) - 1,
                       int(t[2, k]) - 1)
            mij = midpoint(i, j) - 1
            mjl = midpoint(j, l) - 1
            mli = midpoint(l, i) - 1
            sub = t[3, k] if t.shape[0] > 3 else 1
            for tri in [(i, mij, mli), (mij, j, mjl),
                        (mli, mjl, l), (mij, mjl, mli)]:
                tris.append([tri[0] + 1, tri[1] + 1,
                             tri[2] + 1, sub])
        edges = []
        if e is not None and e.size:
            for k in range(e.shape[1]):
                i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
                mm = midpoint(i, j)
                for s_, e_ in [(i + 1, mm), (mm, j + 1)]:
                    row = e[:, k].copy()
                    row[0], row[1] = s_, e_
                    edges.append(row)
        p2 = np.array(pts, dtype=float).T
        t2 = np.array(tris, dtype=float).T
        e2 = np.array(edges, dtype=float).T if edges else \
            np.zeros((7, 0))
        return p2, e2, t2

    def refine_selected(p, e, t, marked, method):
        marked = set(int(v) for v in marked)
        if not marked:
            return p, e, t
        if method == "regular":
            return _refine_red_green(p, e, t, marked)
        return _refine_longest(p, e, t, marked)

    def _split_boundary(e, pts, split_map):
        # split_map: frozenset({i,j}) 0-based -> midpoint id
        edges = []
        if e is None or not e.size:
            return np.zeros((7, 0))
        for k in range(e.shape[1]):
            i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
            key = frozenset((i, j))
            if key in split_map:
                mm = split_map[key]
                for s_, e_ in [(i + 1, mm + 1), (mm + 1, j + 1)]:
                    row = e[:, k].copy()
                    row[0], row[1] = s_, e_
                    edges.append(row)
            else:
                edges.append(e[:, k].copy())
        return np.array(edges, dtype=float).T

    def _refine_red_green(p, e, t, marked):
        pts = [tuple(p[:, i]) for i in range(p.shape[1])]
        mid = {}

        def midpoint(i, j):
            key = frozenset((i, j))
            if key not in mid:
                pts.append(tuple((p[:, i] + p[:, j]) / 2))
                mid[key] = len(pts) - 1
            return mid[key]

        idx = t[:3].astype(int) - 1
        for k in marked:
            for i, j in [(0, 1), (1, 2), (2, 0)]:
                midpoint(int(idx[i, k]), int(idx[j, k]))
        tris = []
        for k in range(t.shape[1]):
            v = [int(idx[i, k]) for i in range(3)]
            sub = t[3, k] if t.shape[0] > 3 else 1
            mids = {}
            for i, j in [(0, 1), (1, 2), (2, 0)]:
                key = frozenset((v[i], v[j]))
                if key in mid:
                    mids[tuple(sorted((i, j)))] = mid[key]
            if k in marked or len(mids) == 3:
                m01 = midpoint(v[0], v[1])
                m12 = midpoint(v[1], v[2])
                m20 = midpoint(v[2], v[0])
                cand = [(v[0], m01, m20), (m01, v[1], m12),
                        (m20, m12, v[2]), (m01, m12, m20)]
            elif len(mids) == 0:
                cand = [tuple(v)]
            elif len(mids) == 1:
                (i, j), mm = next(iter(mids.items()))
                other = 3 - i - j
                cand = [(v[i], mm, v[other]),
                        (mm, v[j], v[other])]
            else:
                # two hanging edges share a vertex
                shared = [i for i in range(3)
                          if sum(1 for (a_, b_) in mids
                                 if i in (a_, b_)) == 2][0]
                others = [i for i in range(3) if i != shared]
                m_a = mids[tuple(sorted((shared, others[0])))]
                m_b = mids[tuple(sorted((shared, others[1])))]
                cand = [(v[shared], m_a, m_b),
                        (m_a, v[others[0]], v[others[1]]),
                        (m_a, v[others[1]], m_b)]
            for tri in cand:
                tris.append([tri[0] + 1, tri[1] + 1,
                             tri[2] + 1, sub])
        p2 = np.array(pts, dtype=float).T
        t2 = np.array(tris, dtype=float).T
        e2 = _split_boundary(e, pts, mid)
        return p2, e2, t2

    def _refine_longest(p, e, t, marked):
        pts = [np.array(p[:, i], dtype=float)
               for i in range(p.shape[1])]
        tris = [[int(t[0, k]) - 1, int(t[1, k]) - 1,
                 int(t[2, k]) - 1,
                 t[3, k] if t.shape[0] > 3 else 1]
                for k in range(t.shape[1])]
        split_map = {}
        queue = sorted(marked, reverse=True)
        # ids of marked triangles are stable only until a
        # bisection replaces them; process with a work list
        # of triangle tuples instead
        work = [tuple(tris[k][:3]) for k in sorted(marked)]
        done = set()
        while work:
            target = work.pop()
            # find a current triangle with these vertices
            pos = None
            for i, tri in enumerate(tris):
                if tuple(sorted(tri[:3])) == \
                        tuple(sorted(target)):
                    pos = i
                    break
            if pos is None or target in done:
                continue
            done.add(target)
            tri = tris[pos]
            v = tri[:3]
            lengths = []
            for i, j in [(0, 1), (1, 2), (2, 0)]:
                lengths.append(float(np.hypot(
                    *(pts[v[i]] - pts[v[j]]))))
            ei, ej = [(0, 1), (1, 2), (2, 0)][
                int(np.argmax(lengths))]
            a_, b_ = v[ei], v[ej]
            key = frozenset((a_, b_))
            if key not in split_map:
                pts.append((pts[a_] + pts[b_]) / 2)
                split_map[key] = len(pts) - 1
            mm = split_map[key]
            # bisect every current triangle sharing the edge
            new_tris = []
            for tri2 in tris:
                w = tri2[:3]
                if a_ in w and b_ in w:
                    other = [x for x in w
                             if x not in (a_, b_)][0]
                    new_tris.append([a_, mm, other, tri2[3]])
                    new_tris.append([mm, b_, other, tri2[3]])
                else:
                    new_tris.append(tri2)
            tris = new_tris
        p2 = np.array(pts, dtype=float).T
        t2 = np.array([[tri[0] + 1, tri[1] + 1, tri[2] + 1,
                        tri[3]] for tri in tris],
                      dtype=float).T
        e2 = _split_boundary(e, pts, split_map)
        return p2, e2, t2

    def b_adaptmesh(it, a):
        name = "adaptmesh"
        if len(a) < 5:
            err(name, "[u,p,e,t] = adaptmesh(g,b,c,a,f)")
        dl = mat(name, a[0], "g")
        bmat = parse_b(name, a[1])
        o = nv(name, a[5:], {"nsol", "maxiter", "maxt",
                             "hmax", "tripick", "ngen", "par",
                             "rmethod", "mesh", "nonlin",
                             "toln", "jac", "mesherversion"})
        house = "maxiter" in o or "hmax" in o
        x0, x1, y0, y1 = dl_bbox(dl)
        if house:
            h = scalar(name, o["hmax"], "Hmax") \
                if "hmax" in o else max(x1 - x0, y1 - y0) / 4
            maxiter = int(scalar(name, o["maxiter"],
                                 "Maxiter")) \
                if "maxiter" in o else 3
            maxt = int(scalar(name, o["maxt"], "Maxt")) \
                if "maxt" in o else 100000
            if is_rectangle_dl(dl):
                outs = call_orig("initmesh", it,
                                 [dl, "Hmax", one(h)], 3)
                p, e, t = outs
            else:
                p, e, t = unstructured_mesh(name, dl, h)
            u = None
            for itn in range(maxiter + 1):
                u = elliptic_solve(name, it, bmat, p, e, t,
                                   a[2], a[3], a[4])
                if t.shape[1] >= maxt or itn == maxiter:
                    break
                p, e, t = refine_uniform(p, e, t)
            outs = [p, e, t, col(u)]
            return multi_out(it, outs[:max(nout_of(it), 1)])
        # documented selective adaptation
        maxt = scalar(name, o["maxt"], "Maxt") \
            if "maxt" in o else math.inf
        ngen = int(scalar(name, o["ngen"], "Ngen")) \
            if "ngen" in o else 10
        par = scalar(name, o["par"], "Par") \
            if "par" in o else 0.5
        rmethod = "longest"
        if "rmethod" in o:
            rmethod = text_of(o["rmethod"]).strip().lower()
            if rmethod not in ("longest", "regular"):
                err(name, "Rmethod longest یا regular است")
        tripick = o.get("tripick", "pdeadworst")
        if "mesh" in o:
            mesh_arg = o["mesh"]
            if isinstance(mesh_arg, CellArray):
                cells = [c for row in mesh_arg.data
                         for c in row]
                if len(cells) != 3:
                    err(name, "Mesh سه‌تایی {p,e,t} است")
                p = mat(name, cells[0], "p")
                e = mat(name, cells[1], "e")
                t = mat(name, cells[2], "t")
            else:
                err(name, "Mesh سه‌تایی {p,e,t} است")
        elif is_rectangle_dl(dl):
            p, e, t = call_orig("initmesh", it, [dl], 3)
        else:
            h = max(x1 - x0, y1 - y0) / 8
            p, e, t = unstructured_mesh(name, dl, h)
        u = elliptic_solve(name, it, bmat, p, e, t,
                           a[2], a[3], a[4])
        for _gen in range(ngen):
            if t.shape[1] >= maxt:
                break
            errf = error_indicator(name, it, p, t, a[2], a[3],
                                   a[4], u, 0.15, 0.15, 1)
            if is_handle(tripick):
                cent = np.array([
                    p[0][t[:3].astype(int) - 1].mean(axis=0),
                    p[1][t[:3].astype(int) - 1].mean(axis=0)])
                cc = coeff_points(name, it, a[2], cent, p, t,
                                  u, 0.0, "c")
                aa = coeff_points(name, it, a[3], cent, p, t,
                                  u, 0.0, "a")
                ff = coeff_points(name, it, a[4], cent, p, t,
                                  u, 0.0, "f")
                picked = it.call_handle(
                    tripick,
                    [p, t, np.atleast_2d(cc), np.atleast_2d(aa),
                     np.atleast_2d(ff), col(u), errf,
                     one(par)], 1)
                marked = mat(name, picked, "Tripick") \
                    .ravel(order="F").astype(int) - 1
            else:
                pick_name = text_of(tripick).strip().lower() \
                    if text_of(tripick) else ""
                if pick_name == "pdeadworst":
                    marked = select_worst(errf, par)
                elif pick_name == "pdeadgsc":
                    marked = select_gsc(errf, par, u)
                else:
                    err(name, "Tripick pdeadworst یا "
                              "pdeadgsc یا دستگیره است")
            if len(marked) == 0:
                break
            p, e, t = refine_selected(p, e, t, marked,
                                      rmethod)
            u = elliptic_solve(name, it, bmat, p, e, t,
                               a[2], a[3], a[4])
        outs = [col(u), p, e, t]
        return multi_out(it, outs[:max(nout_of(it), 1)])


    # ---------- modern model workflow (D5, D6) ----------
    def b_createpde(it, a):
        name = "createpde"
        n = int(scalar(name, a[0], "N")) if a else 1
        return struct({
            "NumPDE": one(n),
            "PDESystemSize": one(n),
            "Geometry": np.zeros((0, 0)),
            "Mesh": np.zeros((0, 0)),
            "Coefficients": struct({
                "m": one(0), "d": one(0), "c": one(1),
                "a": one(0), "f": one(0)}),
            "DirichletEdges": np.zeros((0, 0)),
            "DirichletU": one(0),
            "NeumannEdges": np.zeros((0, 0)),
            "NeumannQ": one(0), "NeumannG": one(0),
            "MeshHmax": np.zeros((0, 0)),
            "NumEdges": np.zeros((0, 0)),
            "Vertices": np.zeros((0, 0)),
            "Nodes": np.zeros((0, 0)),
            "Elements": np.zeros((0, 0)),
            "MaxElementSize": np.zeros((0, 0)),
            "_dl": np.zeros((0, 0)),
            "_baseP": np.zeros((0, 0)),
            "_baseE": np.zeros((0, 0)),
            "_baseT": np.zeros((0, 0)),
            "_bc": [],
            "_order": one(2),
        })

    def b_geometry_from_edges(it, a):
        name = "geometryFromEdges"
        if len(a) != 2:
            err(name, "geometryFromEdges(model,dl)")
        d = model_dict(a[0])
        dl = mat(name, a[1], "dl")
        verts = np.unique(np.concatenate(
            [dl[1:3].T, dl[3:5].T]), axis=0)
        d["_dl"] = dl
        d["Geometry"] = struct({
            "NumEdges": one(dl.shape[1]),
            "NumFaces": one(1),
            "NumVertices": one(verts.shape[0]),
            "Vertices": verts.T})
        d["NumEdges"] = one(dl.shape[1])
        d["Vertices"] = verts.T
        return struct(d)

    def _model_dl(name, d):
        dl = d.get("_dl")
        if dl is not None and np.asarray(dl).size:
            return np.asarray(dl, dtype=float)
        geo = d.get("Geometry")
        if geo is not None and not isinstance(geo, StructArray) \
                and np.asarray(geo).size:
            return np.asarray(geo, dtype=float)
        err(name, "نخست هندسه لازم است")

    def _quadratic_mesh(p, e, t, dl=None):
        pts = [tuple(p[:, i]) for i in range(p.shape[1])]
        mid = {}

        def midpoint(i, j):
            key = (min(i, j), max(i, j))
            if key not in mid:
                pt = (p[:, i] + p[:, j]) / 2
                # project boundary midpoints onto arcs
                if dl is not None and e is not None and e.size:
                    for k in range(e.shape[1]):
                        ei, ej = int(e[0, k]) - 1, \
                            int(e[1, k]) - 1
                        if {ei, ej} == {i, j}:
                            seg = int(e[4, k]) - 1
                            if 0 <= seg < dl.shape[1] and \
                                    int(dl[0, seg]) in (1, 4):
                                seg_pts = segment_points(
                                    dl, seg, 2)
                                pt = seg_pts[:, 1]
                            break
                pts.append(tuple(pt))
                mid[key] = len(pts)
            return mid[key]

        elems = []
        for k in range(t.shape[1]):
            i, j, l = (int(t[0, k]) - 1, int(t[1, k]) - 1,
                       int(t[2, k]) - 1)
            elems.append([i + 1, j + 1, l + 1,
                          midpoint(i, j), midpoint(j, l),
                          midpoint(l, i)])
        nodes = np.array(pts, dtype=float).T
        elements = np.array(elems, dtype=float).T
        return nodes, elements

    def b_generate_mesh(it, a):
        name = "generateMesh"
        if not a:
            err(name, "mesh = generateMesh(model,'Hmax',h)")
        d = model_dict(a[0])
        o = nv(name, a[1:], {"hmax", "hmin",
                             "geometricorder", "hgrad",
                             "jiggleiter"})
        dl = _model_dl(name, d)
        x0, x1, y0, y1 = dl_bbox(dl)
        h = scalar(name, o["hmax"], "Hmax") if "hmax" in o \
            else max(x1 - x0, y1 - y0) / 10
        if h <= 0:
            err(name, "Hmax مثبت است")
        hgrad = scalar(name, o["hgrad"], "Hgrad") \
            if "hgrad" in o else None
        order = "quadratic"
        if "geometricorder" in o:
            order = text_of(o["geometricorder"]).strip().lower()
        if order not in ("linear", "quadratic"):
            err(name, "GeometricOrder خطی یا درجهٔ دوم است")
        jiggle = int(scalar(name, o["jiggleiter"],
                            "JiggleIter")) \
            if "jiggleiter" in o else 0
        if is_rectangle_dl(dl) and hgrad is None \
                and not jiggle:
            p, e, t = call_orig("initmesh", it,
                                [dl, "Hmax", one(h)], 3)
        else:
            p, e, t = unstructured_mesh(name, dl, h, hgrad,
                                        jiggle)
        if order == "linear":
            nodes, elements = p, t[:3].copy()
            order_num = 1
        else:
            nodes, elements = _quadratic_mesh(p, e, t, dl)
            order_num = 2
        mesh = struct({
            "Nodes": nodes, "Elements": elements,
            "MaxElementSize": one(h),
            "MinElementSize": one(
                float(np.asarray(o["hmin"]).ravel()[0])
                if "hmin" in o else 0),
            "GeometricOrder": order,
            "Hgrad": one(hgrad if hgrad else 1.3)})
        d["Mesh"] = mesh
        d["MeshHmax"] = one(h)
        d["Nodes"] = nodes
        d["Elements"] = elements
        d["MaxElementSize"] = one(h)
        d["_baseP"] = p
        d["_baseE"] = e
        d["_baseT"] = t
        d["_order"] = one(order_num)
        return struct(d)

    def b_specify_coefficients(it, a):
        name = "specifyCoefficients"
        d = model_dict(a[0])
        o = nv(name, a[1:], {"m", "d", "c", "a", "f",
                             "face", "edge", "vertex"})
        coef = {}
        old = d.get("Coefficients")
        for k in ("m", "d", "c", "a", "f"):
            coef[k] = field(old, k, one(0))
            if k in o:
                coef[k] = o[k]
        d["Coefficients"] = struct(coef)
        return struct(d)

    def b_specify_bc(it, a):
        name = "specifyBoundaryCondition"
        if len(a) < 2:
            err(name, "specifyBoundaryCondition(model,type,...)")
        d = model_dict(a[0])
        typ = text_of(a[1])
        if typ is None:
            err(name, "نوع شرط مرزی رشته است")
        typ = typ.strip().lower()
        o = nv(name, a[2:], {"edge", "face", "u", "q", "g",
                             "h", "r", "vectorized"})
        edges = mat(name, o.get("edge", np.zeros((0, 0))),
                    "Edge").ravel(order="F")
        bc_list = d.get("_bc")
        if not isinstance(bc_list, list):
            bc_list = []
            d["_bc"] = bc_list
        if typ == "dirichlet":
            entry = ("dirichlet", o.get("u", one(0)),
                     o.get("h", one(1)), o.get("r", None))
            d["DirichletEdges"] = edges.reshape(1, -1)
            d["DirichletU"] = o.get("u", one(0))
        elif typ == "neumann":
            entry = ("neumann", o.get("q", one(0)),
                     o.get("g", one(0)), None)
            d["NeumannEdges"] = edges.reshape(1, -1)
            d["NeumannQ"] = o.get("q", one(0))
            d["NeumannG"] = o.get("g", one(0))
        else:
            err(name, "نوع dirichlet یا neumann است")
        for edge_id in edges:
            bc_list[:] = [bc for bc in bc_list
                          if bc[0] != int(edge_id)]
            bc_list.append((int(edge_id),) + entry)
        return struct(d)

    def _bc_value(name, it, v, pts, time=0.0):
        m = pts.shape[1]
        if is_handle(v):
            kind = handle_kind(v)
            params = list(getattr(v, "params", []) or [])
            if kind == "location":
                location = struct({
                    "x": pts[0].reshape(1, -1),
                    "y": pts[1].reshape(1, -1)})
                state = struct({
                    "u": np.zeros((1, m)),
                    "time": one(time)})
                out = it.call_handle(
                    v, [location, state][:max(len(params), 1)],
                    1)
            else:
                out = it.call_handle(
                    v, [pts[0].reshape(1, -1),
                        pts[1].reshape(1, -1)], 1)
            arr = mat(name, out).ravel(order="F")
        elif text_of(v) is not None:
            arr = np.asarray(eval_text_coeff(
                name, text_of(v), pts, np.zeros(m),
                np.zeros(m), np.zeros(m), time),
                dtype=float).ravel(order="F")
        else:
            arr = mat(name, v).ravel(order="F")
        return np.full(m, arr[0]) if arr.size == 1 else arr

    # Dunavant 7-point rule, barycentric, degree 5
    _QUAD7 = [
        (1 / 3, 1 / 3, 1 / 3, 0.225),
        (0.797426985353087, 0.101286507323456,
         0.101286507323456, 0.125939180544827),
        (0.101286507323456, 0.797426985353087,
         0.101286507323456, 0.125939180544827),
        (0.101286507323456, 0.101286507323456,
         0.797426985353087, 0.125939180544827),
        (0.059715871789770, 0.470142064105115,
         0.470142064105115, 0.132394152788506),
        (0.470142064105115, 0.059715871789770,
         0.470142064105115, 0.132394152788506),
        (0.470142064105115, 0.470142064105115,
         0.059715871789770, 0.132394152788506),
    ]

    def _p2_shape(lam):
        # lam: 3 barycentric coords -> 6 shape values and
        # derivatives w.r.t. lam (6 x 3)
        l1, l2, l3 = lam
        shape = np.array([
            l1 * (2 * l1 - 1), l2 * (2 * l2 - 1),
            l3 * (2 * l3 - 1), 4 * l1 * l2, 4 * l2 * l3,
            4 * l3 * l1])
        dshape = np.array([
            [4 * l1 - 1, 0, 0], [0, 4 * l2 - 1, 0],
            [0, 0, 4 * l3 - 1], [4 * l2, 4 * l1, 0],
            [0, 4 * l3, 4 * l2], [4 * l3, 0, 4 * l1]],
            dtype=float)
        return shape, dshape

    def model_matrices(name, it, model, coef_override=None,
                       u_nodes=None, time=0.0):
        d = model_dict(model)
        dl = _model_dl(name, d)
        if not np.asarray(d.get("_baseP", [])).size:
            # house behaviour: auto-generate a mesh
            b_generate_mesh(it, [model])
        p = np.asarray(d["_baseP"], dtype=float)
        e = np.asarray(d["_baseE"], dtype=float)
        t = np.asarray(d["_baseT"], dtype=float)
        order = int(np.asarray(d.get("_order", one(1)))
                    .ravel()[0])
        nodes = np.asarray(d["Nodes"], dtype=float)
        elements = np.asarray(d["Elements"], dtype=float)
        coef = d.get("Coefficients")
        if coef_override is not None:
            cv, av, fv = coef_override
            mv = field(coef, "m", one(0))
            dv = field(coef, "d", one(0))
        else:
            mv = field(coef, "m", one(0))
            dv = field(coef, "d", one(0))
            cv = field(coef, "c", one(1))
            av = field(coef, "a", one(0))
            fv = field(coef, "f", one(0))
        n = nodes.shape[1]
        bc_list = d.get("_bc") or []
        bc_by_edge = {bc[0]: bc[1:] for bc in bc_list}
        if order == 1:
            K, M, F = assemble(name, it, p, t, cv, av, fv,
                               u_nodes=u_nodes, time=time)
            _, Md, _ = assemble(name, it, p, t, 0.0, dv, 0.0,
                                u_nodes=u_nodes, time=time)
            _, Mm, _ = assemble(name, it, p, t, 0.0, mv, 0.0,
                                u_nodes=u_nodes, time=time)
            Q = np.zeros((n, n))
            G = np.zeros(n)
            Hm = np.zeros((n, n))
            R = np.zeros(n)
            if e.size:
                for k in range(e.shape[1]):
                    seg = int(e[4, k])
                    if seg not in bc_by_edge:
                        continue
                    typ, v1, v2, _extra = bc_by_edge[seg]
                    i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
                    L = float(np.hypot(*(p[:, i] - p[:, j])))
                    em = L / 6 * np.array([[2.0, 1.0],
                                           [1.0, 2.0]])
                    pts = p[:, [i, j]]
                    if typ == "dirichlet":
                        uv = _bc_value(name, it, v1, pts, time)
                        for ii, ni in enumerate((i, j)):
                            R[ni] += L / 2 * uv[ii]
                            for jj, nj in enumerate((i, j)):
                                Hm[ni, nj] += em[ii, jj]
                    else:
                        qv = _bc_value(name, it, v1, pts, time)
                        gv = _bc_value(name, it, v2, pts, time)
                        for ii, ni in enumerate((i, j)):
                            G[ni] += L / 2 * gv[ii]
                            for jj, nj in enumerate((i, j)):
                                Q[ni, nj] += qv[ii] * em[ii, jj]
            info = {"p": p, "e": e, "t": t, "order": 1,
                    "nodes": nodes, "elements": elements,
                    "Md": Md, "Mm": Mm, "dl": dl}
            return (K, M, F, Q, G, Hm, R), info
        # quadratic P2 assembly
        idx, x, y, det, bcoef, ccoef = tri_geom(p, t)
        area = np.abs(det) / 2
        # gradient of barycentric coords per element:
        # grad L_i = (b_i, c_i) / det  (2 x 3 x nt)
        grad_lam = np.array([bcoef, ccoef]) / det
        nt = t.shape[1]
        # quadrature points over all elements
        qpts = []
        for lam in _QUAD7:
            lam_arr = np.array(lam[:3])
            qpts.append(np.einsum(
                "j,ijk->ik", lam_arr,
                nodes[:, elements[:3].astype(int) - 1]))
        qpts_all = np.hstack(qpts)  # 2 x (7*nt)
        if u_nodes is not None:
            u_q = []
            for lam in _QUAD7:
                shape, _ = _p2_shape(np.array(lam[:3]))
                u_q.append(shape @ np.asarray(
                    u_nodes, dtype=float)[
                    elements.astype(int) - 1])
            u_q = np.concatenate(u_q)
            ux_q = np.zeros_like(u_q)
            uy_q = np.zeros_like(u_q)
        else:
            u_q = np.zeros(qpts_all.shape[1])
            ux_q = np.zeros_like(u_q)
            uy_q = np.zeros_like(u_q)
        state = ("pts", u_q, ux_q, uy_q)
        cval = coeff_points(name, it, cv, qpts_all, p, t,
                            state, time, "c")
        aval = coeff_points(name, it, av, qpts_all, p, t,
                            state, time, "a")
        fval = coeff_points(name, it, fv, qpts_all, p, t,
                            state, time, "f")
        dval = coeff_points(name, it, dv, qpts_all, p, t,
                            state, time, "d")
        mval = coeff_points(name, it, mv, qpts_all, p, t,
                            state, time, "m")
        K = np.zeros((n, n))
        M = np.zeros((n, n))
        Md = np.zeros((n, n))
        Mm = np.zeros((n, n))
        F = np.zeros(n)
        elem_idx = elements.astype(int) - 1
        for qi, lam in enumerate(_QUAD7):
            shape, dshape = _p2_shape(np.array(lam[:3]))
            weight = lam[3]
            sl = slice(qi * nt, (qi + 1) * nt)
            for k in range(nt):
                nodes_k = elem_idx[:, k]
                grad = dshape @ grad_lam[:, :, k].T
                # grad: 6 x 2
                ck = cval[qi * nt + k]
                if cval.ndim == 3:
                    ke = weight * area[k] * grad @ ck @ grad.T
                else:
                    ke = weight * area[k] * ck * (grad @ grad.T)
                me = weight * area[k] * aval[qi * nt + k] \
                    * np.outer(shape, shape)
                mde = weight * area[k] * dval[qi * nt + k] \
                    * np.outer(shape, shape)
                mme = weight * area[k] * mval[qi * nt + k] \
                    * np.outer(shape, shape)
                fe = weight * area[k] * fval[qi * nt + k] \
                    * shape
                for i in range(6):
                    F[nodes_k[i]] += fe[i]
                    for j in range(6):
                        K[nodes_k[i], nodes_k[j]] += ke[i, j]
                        M[nodes_k[i], nodes_k[j]] += me[i, j]
                        Md[nodes_k[i], nodes_k[j]] += mde[i, j]
                        Mm[nodes_k[i], nodes_k[j]] += mme[i, j]
        # boundary conditions on P2 edges
        Q = np.zeros((n, n))
        G = np.zeros(n)
        Hm = np.zeros((n, n))
        R = np.zeros(n)
        # map base edge (i,j) -> quadratic midpoint node
        mid_of = {}
        for k in range(nt):
            corners = elem_idx[:3, k]
            mids = elem_idx[3:, k]
            for (i, j), mm in zip([(0, 1), (1, 2), (2, 0)],
                                  mids):
                mid_of[frozenset((int(corners[i]),
                                   int(corners[j])))] = int(mm)
        gauss = [(-math.sqrt(3 / 5), 5 / 9), (0.0, 8 / 9),
                 (math.sqrt(3 / 5), 5 / 9)]
        if e.size:
            for k in range(e.shape[1]):
                seg = int(e[4, k])
                if seg not in bc_by_edge:
                    continue
                typ, v1, v2, _extra = bc_by_edge[seg]
                i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
                mm = mid_of.get(frozenset((i, j)))
                if mm is None:
                    continue
                edge_nodes = [i, mm, j]
                L = float(np.hypot(*(nodes[:, i]
                                     - nodes[:, j])))
                for s_, w_ in gauss:
                    # s in [-1,1]; shapes for nodes at
                    # -1, 0, 1
                    shape = np.array([
                        s_ * (s_ - 1) / 2, 1 - s_ * s_,
                        s_ * (s_ + 1) / 2])
                    pt = (nodes[:, edge_nodes] @ shape) \
                        .reshape(2, 1)
                    jac = L / 2
                    if typ == "dirichlet":
                        uv = _bc_value(name, it, v1, pt,
                                       time)[0]
                        for ii, ni in enumerate(edge_nodes):
                            R[ni] += w_ * jac * shape[ii] * uv
                            for jj, nj in enumerate(edge_nodes):
                                Hm[ni, nj] += w_ * jac \
                                    * shape[ii] * shape[jj]
                    else:
                        qv = _bc_value(name, it, v1, pt,
                                       time)[0]
                        gv = _bc_value(name, it, v2, pt,
                                       time)[0]
                        for ii, ni in enumerate(edge_nodes):
                            G[ni] += w_ * jac * shape[ii] * gv
                            for jj, nj in enumerate(edge_nodes):
                                Q[ni, nj] += w_ * jac * qv \
                                    * shape[ii] * shape[jj]
        info = {"p": p, "e": e, "t": t, "order": 2,
                "nodes": nodes, "elements": elements,
                "Md": Md, "Mm": Mm, "dl": dl}
        return (K, M, F, Q, G, Hm, R), info

    def _nodal_gradients(info, u):
        nodes = info["nodes"]
        elements = info["elements"]
        p, t = info["p"], info["t"]
        n = nodes.shape[1]
        gx = np.zeros(n)
        gy = np.zeros(n)
        wsum = np.zeros(n)
        idx, x, y, det, bcoef, ccoef = tri_geom(p, t)
        area = np.abs(det) / 2
        if info["order"] == 1:
            ux, uy = grads(p, t, u)
            for k in range(t.shape[1]):
                for node in idx[:, k]:
                    gx[node] += area[k] * ux[k]
                    gy[node] += area[k] * uy[k]
                    wsum[node] += area[k]
        else:
            grad_lam = np.array([bcoef, ccoef]) / det
            elem_idx = elements.astype(int) - 1
            node_lams = [np.array([1, 0, 0.]), np.array([0, 1, 0.]),
                         np.array([0, 0, 1.]),
                         np.array([0.5, 0.5, 0]),
                         np.array([0, 0.5, 0.5]),
                         np.array([0.5, 0, 0.5])]
            for k in range(t.shape[1]):
                nodes_k = elem_idx[:, k]
                for i, lam in enumerate(node_lams):
                    _shape, dshape = _p2_shape(lam)
                    grad = dshape @ grad_lam[:, :, k].T
                    g = grad.T @ u[nodes_k]
                    gx[nodes_k[i]] += area[k] * g[0]
                    gy[nodes_k[i]] += area[k] * g[1]
                    wsum[nodes_k[i]] += area[k]
        wsum[wsum == 0] = 1
        return gx / wsum, gy / wsum

    def b_solvepde(it, a):
        name = "solvepde"
        if not a or not is_model(a[0]):
            err(name, "results = solvepde(model)")
        model = a[0]
        d = model_dict(model)
        coef = d.get("Coefficients")
        dynamic = any(coeff_is_dynamic(field(coef, k, one(0)))
                      for k in ("c", "a", "f"))
        if len(a) >= 2:
            # transient: solvepde(model, tlist)
            tlist = mat(name, a[1], "tlist").ravel(order="F")
            return _solvepde_transient(name, it, model, tlist)
        u = None
        mats = info = None
        for _ in range(50 if dynamic else 1):
            mats, info = model_matrices(
                name, it, model, u_nodes=u)
            K, M, F, Q, G, Hm, R = mats
            u_new, _fixed = solve_dirichlet(K + M + Q, F + G,
                                            Hm, R)
            if u is not None and np.max(
                    np.abs(u_new - u)) < 1e-12:
                u = u_new
                break
            u = u_new
        gx, gy = _nodal_gradients(info, u)
        mesh = struct({"Nodes": info["nodes"],
                       "Elements": info["elements"],
                       "MaxElementSize": d.get(
                           "MaxElementSize", one(0)),
                       "GeometricOrder":
                           "quadratic" if info["order"] == 2
                           else "linear"})
        return struct({
            "NodalSolution": col(u),
            "XGradients": col(gx),
            "YGradients": col(gy),
            "Mesh": mesh,
            "pdeP": info["nodes"],
            "pdeT": info["t"],
            "pdeElements": info["elements"],
            "pdeOrder": one(info["order"]),
            "pdeBaseP": info["p"],
        })

    def _solvepde_transient(name, it, model, tlist):
        from scipy.linalg import expm
        d = model_dict(model)
        coef = d.get("Coefficients")
        mv = field(coef, "m", one(0))
        dv = field(coef, "d", one(0))
        dynamic = any(coeff_is_dynamic(field(coef, k, one(0)))
                      for k in ("m", "d", "c", "a", "f"))
        mats, info = model_matrices(name, it, model)
        K, M, F, Q, G, Hm, R = mats
        n = len(F)
        fixed = np.abs(np.diag(Hm)) > 0
        free = ~fixed
        u_dir = np.zeros(n)
        if np.any(fixed):
            u_dir[fixed] = np.linalg.solve(
                Hm[np.ix_(fixed, fixed)], R[fixed])
        # initial conditions stored by specifyCoefficients
        # workflow are out of scope; start from Dirichlet
        # state (documented initial conditions need
        # setInitialConditions, not in this step)
        u_cur = u_dir.copy()
        v_cur = np.zeros(n)
        second = bool(np.any(info["Mm"]))
        out = np.zeros((n, len(tlist)))
        for i, tt in enumerate(tlist):
            if i > 0 and tt > tlist[i - 1]:
                dt_total = tt - tlist[i - 1]
                nsub = 1 if not dynamic else max(
                    1, int(math.ceil(dt_total / 0.002)))
                dt = dt_total / min(nsub, 5000)
                for sub in range(min(nsub, 5000)):
                    t_mid = tlist[i - 1] + (sub + 0.5) * dt
                    mats, info = model_matrices(
                        name, it, model, u_nodes=u_cur,
                        time=t_mid)
                    K, M, F, Q, G, Hm, R = mats
                    A_mat = K + M + Q
                    rhs_all = F + G
                    Kf = A_mat[np.ix_(free, free)]
                    rhs = rhs_all[free] - A_mat[
                        np.ix_(free, fixed)] @ u_dir[fixed]
                    if second:
                        Mf = info["Mm"][np.ix_(free, free)]
                        Df = info["Md"][np.ix_(free, free)]
                        Minv = np.linalg.inv(Mf)
                        m = int(free.sum())
                        A = np.zeros((2 * m, 2 * m))
                        A[:m, m:] = np.eye(m)
                        A[m:, :m] = -Minv @ Kf
                        A[m:, m:] = -Minv @ Df
                        bvec = np.concatenate(
                            [np.zeros(m), Minv @ rhs])
                        aug = np.zeros((2 * m + 1, 2 * m + 1))
                        aug[:2 * m, :2 * m] = A
                        aug[:2 * m, 2 * m] = bvec
                        step = expm(aug * dt)
                        state = np.concatenate(
                            [u_cur[free], v_cur[free]])
                        state = step[:2 * m, :2 * m] @ state \
                            + step[:2 * m, 2 * m]
                        u_cur = u_dir.copy()
                        u_cur[free] = state[:m]
                        v_cur = np.zeros(n)
                        v_cur[free] = state[m:]
                    else:
                        Mf = info["Md"][np.ix_(free, free)]
                        Minv = np.linalg.inv(Mf)
                        A = -Minv @ Kf
                        bvec = Minv @ rhs
                        m = len(bvec)
                        aug = np.zeros((m + 1, m + 1))
                        aug[:m, :m] = A
                        aug[:m, m] = bvec
                        step = expm(aug * dt)
                        y = step[:m, :m] @ u_cur[free] \
                            + step[:m, m]
                        u_cur = u_dir.copy()
                        u_cur[free] = y
            out[:, i] = u_cur
        gx, gy = _nodal_gradients(info, u_cur)
        mesh = struct({"Nodes": info["nodes"],
                       "Elements": info["elements"],
                       "GeometricOrder":
                           "quadratic" if info["order"] == 2
                           else "linear"})
        return struct({
            "NodalSolution": out,
            "XGradients": col(gx),
            "YGradients": col(gy),
            "Mesh": mesh,
            "pdeP": info["nodes"],
            "pdeT": info["t"],
            "pdeElements": info["elements"],
            "pdeOrder": one(info["order"]),
            "pdeBaseP": info["p"],
        })

    def _locate(p, t, xq, yq):
        idx = t[:3].astype(int) - 1
        tri_pts = p[:, idx]
        out_k = np.full(len(xq), -1, dtype=int)
        bary = np.zeros((len(xq), 3))
        for i in range(len(xq)):
            A = tri_pts[:, 1:, :] - tri_pts[:, :1, :]
            rhs = np.array([xq[i], yq[i]])[:, None] \
                - tri_pts[:, 0, :]
            det = A[0, 0] * A[1, 1] - A[0, 1] * A[1, 0]
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                l1 = (rhs[0] * A[1, 1] - rhs[1] * A[0, 1]) / det
                l2 = (A[0, 0] * rhs[1] - A[1, 0] * rhs[0]) / det
            l0 = 1 - l1 - l2
            ok = (l0 >= -1e-10) & (l1 >= -1e-10) \
                & (l2 >= -1e-10)
            ks = np.where(ok)[0]
            if len(ks):
                k = int(ks[0])
                out_k[i] = k
                bary[i] = [l0[k], l1[k], l2[k]]
        return out_k, bary

    def _query_points(name, a, start):
        if len(a) == start + 1:
            loc = mat(name, a[start], "locations")
            return loc[0], loc[1], loc.shape
        xq = mat(name, a[start], "xq")
        yq = mat(name, a[start + 1], "yq")
        return xq.ravel(order="F"), yq.ravel(order="F"), \
            xq.shape

    def b_interpolate_solution(it, a):
        name = "interpolateSolution"
        if field(a[0], "pdeElements") is None:
            return call_orig(name, it, a, 1)
        base_p = np.asarray(field(a[0], "pdeBaseP"),
                            dtype=float)
        t = np.asarray(field(a[0], "pdeT"), dtype=float)
        elements = np.asarray(field(a[0], "pdeElements"),
                              dtype=float)
        order = int(np.asarray(field(a[0], "pdeOrder"))
                    .ravel()[0])
        u = np.asarray(field(a[0], "NodalSolution"),
                       dtype=float)
        u = u[:, -1] if u.ndim == 2 and u.shape[1] > 1 \
            else u.ravel(order="F")
        xq, yq, shape = _query_points(name, a, 1)
        ks, bary = _locate(base_p, t, xq, yq)
        vals = np.full(len(xq), np.nan)
        elem_idx = elements.astype(int) - 1
        for i, k in enumerate(ks):
            if k < 0:
                continue
            if order == 2:
                shape_fn, _ = _p2_shape(bary[i])
                vals[i] = shape_fn @ u[elem_idx[:, k]]
            else:
                vals[i] = bary[i] @ u[elem_idx[:3, k]]
        return vals.reshape(shape, order="F")

    def b_evaluate_gradient(it, a):
        name = "evaluateGradient"
        if field(a[0], "pdeElements") is None:
            return multi_out(it, call_orig(name, it, a, 2))
        base_p = np.asarray(field(a[0], "pdeBaseP"),
                            dtype=float)
        t = np.asarray(field(a[0], "pdeT"), dtype=float)
        elements = np.asarray(field(a[0], "pdeElements"),
                              dtype=float)
        order = int(np.asarray(field(a[0], "pdeOrder"))
                    .ravel()[0])
        u = np.asarray(field(a[0], "NodalSolution"),
                       dtype=float)
        u = u[:, -1] if u.ndim == 2 and u.shape[1] > 1 \
            else u.ravel(order="F")
        xq, yq, shape = _query_points(name, a, 1)
        ks, bary = _locate(base_p, t, xq, yq)
        idx, x, y, det, bcoef, ccoef = tri_geom(base_p, t)
        grad_lam = np.array([bcoef, ccoef]) / det
        elem_idx = elements.astype(int) - 1
        gx = np.full(len(xq), np.nan)
        gy = np.full(len(xq), np.nan)
        for i, k in enumerate(ks):
            if k < 0:
                continue
            if order == 2:
                _shape, dshape = _p2_shape(bary[i])
                grad = dshape @ grad_lam[:, :, k].T
                g = grad.T @ u[elem_idx[:, k]]
            else:
                ux, uy = grads(base_p, t, u)
                g = np.array([ux[k], uy[k]])
            gx[i], gy[i] = g
        return multi_out(it, [gx.reshape(shape, order="F"),
                              gy.reshape(shape, order="F")])

    # ---------- registration ----------
    override("decsg", b_decsg,
             "قطعهٔ کمانی دایره و بیضی و فرمول مجموعه‌ای "
             "چندشکل نشست.", (-1, 2))
    override("initmesh", b_initmesh,
             "مش بی‌ساختار دلونی و درجه‌بندی Hgrad نشست.")
    override("assema", b_assema,
             "دستگیرهٔ (location,state) و (p,t,u,time) و "
             "c تانسوری نشست.")
    override("assempde", b_assempde,
             "صورت‌های [Ks,Fs] و [Kc,Fc,B,ud] و "
             "[K,M,F,Q,G,H,R] و ورودی ماتریسی و مدل نشست.",
             (-1, 7))
    override("elliptic", b_elliptic,
             "دستگیرهٔ ضریب (location,state) نشست.")
    override("parabolic", b_parabolic,
             "ضریب وابسته به زمان و حالت نشست.")
    override("hyperbol", b_hyperbol,
             "ضریب وابسته به زمان و حالت نشست.")
    override("adaptmesh", b_adaptmesh,
             "برآوردگر پرش شار و گزینش انتخابی و ترتیب "
             "مستند [u,p,e,t] نشست.")
    override("pdecgrad", b_pdecgrad,
             "c تانسوری و دستگیرهٔ (location,state) نشست.")
    override("createpde", b_createpde,
             "مدل با معناشناسی دستگیره نشست.")
    override("geometryFromEdges", b_geometry_from_edges,
             "مدل درجا تغییر می‌کند؛ انتساب لازم نیست.")
    override("generateMesh", b_generate_mesh,
             "مدل درجا تغییر می‌کند و مش غیرمستطیلی و "
             "درجه‌بندی نشست.")
    override("specifyCoefficients",
             b_specify_coefficients,
             "مدل درجا تغییر می‌کند؛ انتساب لازم نیست.")
    override("specifyBoundaryCondition", b_specify_bc,
             "مدل درجا تغییر می‌کند و شرط‌ها روی لبه‌ها "
             "انباشته می‌شوند.")
    override("solvepde", b_solvepde,
             "حل درجهٔ دوم P2 در همهٔ گره‌ها و صورت "
             "گذرای tlist نشست.")
    override("interpolateSolution",
             b_interpolate_solution,
             "درون‌یابی درجهٔ دوم نشست.")
    override("evaluateGradient", b_evaluate_gradient,
             "گرادیان درجهٔ دوم نشست.")
    new("csgdel", b_csgdel,
        "[dl1,bt1] = csgdel(dl,bt,bl)\nحذف مرزهای میان "
        "زیرناحیه‌ها از هندسهٔ تجزیه‌شده.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [dl1,bt1]=csgdel(dl,1); s=size(dl1,2)", (-1, 2))
    new("pdejmps", b_pdejmps,
        "errf = pdejmps(p,t,c,a,f,u,alpha,beta,m)\n"
        "برآوردگر خطای پرش شار برای تطبیق مش.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5);"
        " errf=pdejmps(p,t,1,0,1,zeros(size(p,2),1),"
        "0.15,0.15,1); s=max(errf)", (9, 1))
    new("pdeadworst", b_pdeadworst,
        "it = pdeadworst(p,t,cc,aa,ff,u,errf,Par)\n"
        "گزینش مثلث‌های بدتر از کسر Par از بدترین خطا.\n"
        "مثال: s=pdeadworst([0 1 0;0 0 1],[1;2;3;1],1,0,1,"
        "[0;0;0],[0.1 0.9],0.5)", (-1, 1))
    new("pdeadgsc", b_pdeadgsc,
        "it = pdeadgsc(p,t,cc,aa,ff,u,errf,Par)\n"
        "گزینش مثلث‌ها با معیار تلرانس نسبی هم‌توزیعی.\n"
        "مثال: s=pdeadgsc([0 1 0;0 0 1],[1;2;3;1],1,0,1,"
        "[0;0;0],[0.1 0.9],0.5)", (-1, 1))
    return S
