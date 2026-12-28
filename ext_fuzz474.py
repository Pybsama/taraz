"""گام ۴۷۴ — هستهٔ جعبهٔ مرزی Computer Vision (هم‌پوشانی و NMS و برش).

شاهد fuzz_474.py است (سه بذر): فازینگ دیفرانسیلی در برابر
فرمول‌های مستند MathWorks و مرجع‌های مستقل در فازر (هم‌پوشانی
محوری با فرمول مستقیم، چرخیده با شمارش رأس و بدنهٔ محدب
SciPy، NMS حریصانهٔ جداگانه). پیش از گام هر ۲۰ نام نامزد غایب
بودند؛ ۶ نام مستند ساخته شد و ۱۱ نام بی‌سند رد شد (points2bbox
و bboxiou و bboxArea و bboxCenter و bboxwh2xyxy و xyxy2bbox و
bbox2mask و mask2bbox و nms و nonmaxsuppression و anchorBoxes؛
نام‌های مستند همسایه bboxerase و bboxwarp و balanceBoxLabels و
estimateAnchorBoxes برای گام بعد ماندند). جزئیات در
fuzz474-fa.md.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    cat = "بینایی ماشین و جعبهٔ مرزی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} ماتریس عددی حقیقی است")
            a = a.real
        try:
            a = np.asarray(a, dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def text(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از " + " و ".join(allowed) + " است")
        return t

    def nv(name, args, allowed):
        if len(args) % 2:
            err(name, "نام-مقدارها جفت‌اند")
        out = {}
        for i in range(0, len(args), 2):
            k = text(name, args[i], "نام گزینه", allowed)
            if k in out:
                err(name, f"گزینهٔ {k} تکراری است")
            out[k] = args[i + 1]
        return out

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    # ---------- box parsing and geometry ----------
    def boxes(name, v, widths=(4, 5), what="bbox"):
        a = mat(name, v, what)
        if a.size == 0:
            return np.zeros((0, widths[0]))
        if a.shape[1] not in widths:
            err(name, f"{what} ماتریس M×" +
                " یا M×".join(str(w) for w in widths) + " است")
        # width/height (or xlen/ylen[/zlen]) must be positive
        dims = (2, 3) if a.shape[1] in (4, 5) else (3, 4, 5)
        for d in dims:
            if np.any(a[:, d] <= 0):
                err(name, f"{what} پهنا و بلندی مثبت دارد")
        return a

    def corners(box):
        """4x2 corners, upper-left first, then clockwise on screen
        (y down).  Rotated yaw is clockwise-positive (documented),
        which in y-down coordinates is the matrix
        [cos -sin; sin cos] applied to the offsets."""
        if len(box) == 4:
            x, y, w, h = box
            return np.array([[x, y], [x + w, y],
                             [x + w, y + h], [x, y + h]])
        xc, yc, w, h, yaw = box
        t = math.radians(yaw)
        c, s = math.cos(t), math.sin(t)
        off = np.array([[-w / 2, -h / 2], [w / 2, -h / 2],
                        [w / 2, h / 2], [-w / 2, h / 2]])
        rot = np.array([[c, -s], [s, c]])
        return off @ rot.T + np.array([xc, yc])

    def poly_area(p):
        if len(p) < 3:
            return 0.0
        x, y = p[:, 0], p[:, 1]
        return abs(float(np.sum(x * np.roll(y, -1)
                                - np.roll(x, -1) * y))) / 2.0

    def clip(subject, clipper):
        """Sutherland-Hodgman: clip convex subject by convex
        clipper (both corner-ordered the same way)."""
        # signed area sign fixes the inside half-plane test
        x, y = clipper[:, 0], clipper[:, 1]
        sign = 1.0 if np.sum(x * np.roll(y, -1)
                             - np.roll(x, -1) * y) >= 0 else -1.0
        out = [tuple(p) for p in subject]
        m = len(clipper)
        for i in range(m):
            if not out:
                break
            ax, ay = clipper[i]
            bx, by = clipper[(i + 1) % m]
            ex, ey = bx - ax, by - ay

            def side(p):
                return sign * (ex * (p[1] - ay) - ey * (p[0] - ax))

            inp, out = out, []
            for j in range(len(inp)):
                cur, prv = inp[j], inp[j - 1]
                sc, sp = side(cur), side(prv)
                if sc >= -1e-12:
                    if sp < -1e-12:
                        t = sp / (sp - sc)
                        out.append((prv[0] + t * (cur[0] - prv[0]),
                                    prv[1] + t * (cur[1] - prv[1])))
                    out.append(cur)
                elif sp >= -1e-12:
                    t = sp / (sp - sc)
                    out.append((prv[0] + t * (cur[0] - prv[0]),
                                prv[1] + t * (cur[1] - prv[1])))
        return np.array(out) if out else np.zeros((0, 2))

    def overlap_matrix(A, B, ratio):
        ca = [corners(b) for b in A]
        cb = [corners(b) for b in B]
        area_a = A[:, 2] * A[:, 3]
        area_b = B[:, 2] * B[:, 3]
        out = np.zeros((len(A), len(B)))
        for i in range(len(A)):
            for j in range(len(B)):
                inter = poly_area(clip(ca[i], cb[j]))
                if inter <= 0:
                    continue
                if ratio == "Union":
                    den = area_a[i] + area_b[j] - inter
                else:
                    den = min(area_a[i], area_b[j])
                out[i, j] = inter / den if den > 0 else 0.0
        return out

    # ---------- bboxOverlapRatio / bbox2points ----------
    def b_overlap(it, a):
        need("bboxOverlapRatio", a, 2, 3)
        A = boxes("bboxOverlapRatio", a[0], what="bboxA")
        B = boxes("bboxOverlapRatio", a[1], what="bboxB")
        ratio = text("bboxOverlapRatio", a[2], "ratioType",
                     ["Union", "Min"]) if len(a) > 2 else "Union"
        if len(A) == 0 or len(B) == 0:
            return np.zeros((len(A), len(B)))
        return overlap_matrix(A, B, ratio)

    def b_points(it, a):
        need("bbox2points", a, 1, 1)
        A = boxes("bbox2points", a[0], what="rectangle")
        if len(A) == 0:
            err("bbox2points", "rectangle تهی نیست")
        pts = np.stack([corners(b) for b in A], axis=2)
        return pts[:, :, 0] if len(A) == 1 else pts

    # ---------- bboxresize ----------
    def b_resize(it, a):
        need("bboxresize", a, 2, 2)
        A = boxes("bboxresize", a[0], widths=(4, 5, 9),
                  what="bboxA").copy()
        s = mat("bboxresize", a[1], "scale").ravel()
        if s.size == 1:
            hs = ws = float(s[0])
            zs = float(s[0])
        elif s.size == 2 and A.shape[1] in (4, 5):
            hs, ws = float(s[0]), float(s[1])  # [height width]
            zs = 1.0
        elif s.size == 3 and A.shape[1] == 9:
            hs, ws, zs = float(s[0]), float(s[1]), float(s[2])
        else:
            err("bboxresize", "scale اسکالر یا بردار [بلندی پهنا] است")
        if hs <= 0 or ws <= 0 or zs <= 0:
            err("bboxresize", "scale مثبت است")
        if A.shape[1] == 4:
            cx = A[:, 0] + A[:, 2] / 2
            cy = A[:, 1] + A[:, 3] / 2
            A[:, 2] *= ws
            A[:, 3] *= hs
            A[:, 0] = cx - A[:, 2] / 2
            A[:, 1] = cy - A[:, 3] / 2
        elif A.shape[1] == 5:
            A[:, 2] *= ws
            A[:, 3] *= hs
        else:
            A[:, 3] *= ws
            A[:, 4] *= hs
            A[:, 5] *= zs
        return A

    # ---------- bboxcrop ----------
    def b_crop(it, a):
        need("bboxcrop", a, 2)
        A = boxes("bboxcrop", a[0], widths=(4, 5), what="bboxA")
        win = mat("bboxcrop", a[1], "window").ravel()
        if win.size != 4:
            err("bboxcrop", "window بردار چهارتایی [x y w h] است")
        if win[2] <= 0 or win[3] <= 0:
            err("bboxcrop", "window پهنا و بلندی مثبت دارد")
        opts = nv("bboxcrop", a[2:], ["OverlapThreshold"])
        thr = scalar("bboxcrop", opts["OverlapThreshold"],
                     "OverlapThreshold") \
            if "OverlapThreshold" in opts else 1.0
        if not (0 < thr <= 1):
            err("bboxcrop", "OverlapThreshold در (0,1] است")
        wx, wy, ww, wh = win
        kept, idx = [], []
        if A.shape[1] == 5:
            if thr != 1.0:
                err("bboxcrop",
                    "برای جعبهٔ چرخیده فقط OverlapThreshold=1 "
                    "پشتیبانی می‌شود")
            for i, b in enumerate(A):
                p = corners(b)
                if (np.all(p[:, 0] >= wx) and np.all(p[:, 1] >= wy)
                        and np.all(p[:, 0] <= wx + ww)
                        and np.all(p[:, 1] <= wy + wh)):
                    kept.append([b[0] - wx, b[1] - wy,
                                 b[2], b[3], b[4]])
                    idx.append(i + 1)
        else:
            for i, b in enumerate(A):
                x1 = max(b[0], wx)
                y1 = max(b[1], wy)
                x2 = min(b[0] + b[2], wx + ww)
                y2 = min(b[1] + b[3], wy + wh)
                if x2 <= x1 or y2 <= y1:
                    continue
                frac = ((x2 - x1) * (y2 - y1)) / (b[2] * b[3])
                if frac >= thr:
                    kept.append([x1 - wx, y1 - wy,
                                 x2 - x1, y2 - y1])
                    idx.append(i + 1)
        out = np.array(kept) if kept else np.zeros((0, A.shape[1]))
        return multi_out(it, [out,
                              np.array(idx, dtype=float).reshape(-1, 1)])

    # ---------- NMS ----------
    def nms_opts(name, args):
        opts = nv(name, args,
                  ["RatioType", "OverlapThreshold", "NumStrongest"])
        ratio = text(name, opts["RatioType"], "RatioType",
                     ["Union", "Min"]) \
            if "RatioType" in opts else "Union"
        thr = scalar(name, opts["OverlapThreshold"],
                     "OverlapThreshold") \
            if "OverlapThreshold" in opts else 0.5
        if not (0 <= thr <= 1):
            err(name, "OverlapThreshold در [0,1] است")
        num = scalar(name, opts["NumStrongest"], "NumStrongest") \
            if "NumStrongest" in opts else math.inf
        # scalar() rejects non-finite, so inf arrives only as default
        if num < 1 or (math.isfinite(num) and num != int(num)):
            err(name, "NumStrongest عدد صحیح مثبت یا inf است")
        return ratio, thr, num

    def nms(A, scores, ratio, thr, num, labels=None):
        order = sorted(range(len(A)),
                       key=lambda i: (-scores[i], i))
        if labels is not None:
            # suppress only within the same label
            kept = []
            for i in order:
                if len(kept) >= num:
                    break
                same = [k for k in kept if labels[k] == labels[i]]
                if same:
                    ov = overlap_matrix(A[same], A[i:i + 1], ratio)
                    if np.any(ov > thr):
                        continue
                kept.append(i)
            return kept
        kept = []
        for i in order:
            if len(kept) >= num:
                break
            if kept:
                ov = overlap_matrix(A[kept], A[i:i + 1], ratio)
                if np.any(ov > thr):
                    continue
            kept.append(i)
        return kept

    def vec(name, v, what, n):
        a = mat(name, v, what).ravel()
        if a.size != n:
            err(name, f"{what} بردار طول {n} است")
        return a

    def b_select(it, a):
        need("selectStrongestBbox", a, 2)
        A = boxes("selectStrongestBbox", a[0], what="bboxes")
        scores = vec("selectStrongestBbox", a[1], "scores", len(A))
        ratio, thr, num = nms_opts("selectStrongestBbox", a[2:])
        kept = nms(A, scores, ratio, thr, num)
        return multi_out(it, [
            A[kept] if kept else np.zeros((0, A.shape[1])),
            scores[kept].reshape(-1, 1),
            np.array([k + 1 for k in kept], dtype=float)
            .reshape(-1, 1)])

    def b_select_mc(it, a):
        need("selectStrongestBboxMulticlass", a, 3)
        A = boxes("selectStrongestBboxMulticlass", a[0],
                  what="bboxes")
        scores = vec("selectStrongestBboxMulticlass", a[1],
                     "scores", len(A))
        labels = vec("selectStrongestBboxMulticlass", a[2],
                     "labels", len(A))
        ratio, thr, num = nms_opts(
            "selectStrongestBboxMulticlass", a[3:])
        kept = nms(A, scores, ratio, thr, num, labels=labels)
        return multi_out(it, [
            A[kept] if kept else np.zeros((0, A.shape[1])),
            scores[kept].reshape(-1, 1),
            labels[kept].reshape(-1, 1),
            np.array([k + 1 for k in kept], dtype=float)
            .reshape(-1, 1)])

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("bboxOverlapRatio", b_overlap,
        "overlapRatio = bboxOverlapRatio(bboxA,bboxB) یا "
        "bboxOverlapRatio(bboxA,bboxB,ratioType)\n"
        "نسبت هم‌پوشانی هر جفت جعبه (M×N)؛ ratioType ‏'Union' "
        "(پیش‌فرض، اشتراک بر اجتماع) یا 'Min' (اشتراک بر کمینهٔ "
        "مساحت). جعبه M×4 ‏[x y w h] یا چرخیدهٔ M×5 ‏"
        "[xctr yctr w h yaw].\n"
        "مثال: r = bboxOverlapRatio([150 80 100 100],[200 130 100 100])",
        (-1, 1))
    add("bbox2points", b_points,
        "points = bbox2points(rectangle)\n"
        "چهار گوشهٔ [x y] جعبه از گوشهٔ بالا-چپ؛ یک جعبه 4×2 و "
        "M جعبه 4×2×M. جعبه M×4 یا چرخیدهٔ M×5 با yaw درجه و "
        "ساعت‌گرد مثبت.\nمثال: p = bbox2points([10 20 50 60])",
        (-1, 1))
    add("bboxresize", b_resize,
        "bboxB = bboxresize(bboxA,scale)\n"
        "تغییر اندازهٔ جعبه‌ها حول مرکزشان؛ scale اسکالر یا "
        "[مقیاس بلندی، مقیاس پهنا]. جعبه M×4 یا M×5 یا مکعب M×9.\n"
        "مثال: b = bboxresize([410 230 100 90],1.5)", (-1, 1))
    add("bboxcrop", b_crop,
        "[bboxB,indices] = bboxcrop(bboxA,window) یا "
        "bboxcrop(bboxA,window,'OverlapThreshold',t)\n"
        "برش جعبه‌ها به پنجرهٔ [x y w h]؛ خروجی نسبت به مبدأ "
        "پنجره است و indices شمارهٔ جعبه‌های مانده. آستانهٔ "
        "پیش‌فرض 1 (فقط جعبهٔ کاملاً درون پنجره)؛ کمتر از آن "
        "جعبهٔ نیمه‌بیرون بریده می‌شود اگر سهم درونش دست‌کم t "
        "باشد.\nمثال: [b,i] = bboxcrop([10 10 50 50],[0 0 100 100])",
        (-1, 2))
    add("selectStrongestBbox", b_select,
        "[selectedBboxes,selectedScores,index] = "
        "selectStrongestBbox(bboxes,scores,Name,Value)\n"
        "سرکوب غیربیشینه (NMS): قوی‌ترین جعبه‌ها می‌مانند و "
        "هم‌پوشان‌های بالای OverlapThreshold (پیش‌فرض 0.5) حذف "
        "می‌شوند؛ گزینه‌ها RatioType و OverlapThreshold و "
        "NumStrongest.\n"
        "مثال: [b,s,i] = selectStrongestBbox([0 0 10 10;1 1 10 10],[0.9;0.8])",
        (-1, 3))
    add("selectStrongestBboxMulticlass", b_select_mc,
        "[selectedBboxes,selectedScores,selectedLabels,index] = "
        "selectStrongestBboxMulticlass(bboxes,scores,labels,Name,Value)\n"
        "NMS چندکلاسه: سرکوب فقط میان جعبه‌های هم‌برچسب؛ "
        "گزینه‌ها RatioType و OverlapThreshold (پیش‌فرض 0.5) و "
        "NumStrongest.\n"
        "مثال: [b,s,l,i] = selectStrongestBboxMulticlass("
        "[0 0 10 10;1 1 10 10],[0.9;0.8],[1;2])", (-1, 4))
    return S
