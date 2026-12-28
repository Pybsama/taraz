"""گام ۴۷۷ (Lane 1) — بستن نقص‌های D1 تا D9 جعبهٔ مرزی در fuzz474-fa.md.

سند هر حکم صفحه‌های رسمی MathWorks است (خوانده‌شده ۲۰۲۶-۱۲-۲۶):
bboxwarp و bboxcrop و bboxresize و bboxOverlapRatio و
selectStrongestBboxMulticlass و estimateAnchorBoxes و فهرست
Object Detection (bboxerase و balanceBoxLabels) و مثال
Object Detection in Large Satellite Imagery برای
balanceBoxLabels. ثبت خودکار ext_compat است و این ماژول پس از
ext_fuzz474 بار می‌شود و شش نام آن را بازنویسی می‌کند؛ mr.py
دست نخورد.

حکم‌ها: D1 هر چهار همسایه ساخته شد (bboxerase و bboxwarp هستهٔ
عددی مستند؛ balanceBoxLabels و estimateAnchorBoxes با ورودی
خانه، چون blockedImage و boxLabelDatastore در تراز نیستند —
blockedImages ماتریس M×2 اندازهٔ تصویر و trainingData جدول/سلول
جعبه‌های M×4 پذیرفته می‌شود و خروجی balanceBoxLabels ساختار
blockLocationSetمانند است). D2 ‏NumStrongest=inf صریح پذیرفته
شد. D3 برچسب categorical پذیرفته و با همان نوع برگردانده
می‌شود؛ سند فقط categorical یا عددی می‌گوید و رشته/سلول رشته‌ای
خطاست. D4 فرمول چاپی سند bboxcrop
(area(intersect)/area(union(bboxB,window)) و «بیشتر از آستانه»)
با پیش‌فرض 1 و مثال خود سند ناسازگار است، پس تعریف
intersect/area(bboxA) با «دست‌کم آستانه» ماند. D5 آمیختن
M×4 و M×5 ماند، چون سند هر ورودی را جدا M×4 یا M×5 می‌گوید و
شرط هم‌نوعی ندارد؛ وریفای‌نشده با MATLAB زنده. D6
‏bbox2points([]) تهی 0×2 می‌دهد (قرارداد خانه، سند ساکت است).
D7 برش مکعب M×9 با پنجرهٔ شش‌تایی و scale برداری دوتایی
[بلندی پهنا] برای مکعب (عمق بی‌تغییر) افزوده شد. D8
‏NumStrongest اسکالر سقف کلی است و بردار سقف هر دسته فقط با
برچسب categorical مستند است، هر دو پیاده شد. D9 indices ستونی
ماند (index در selectStrongestBboxMulticlass مستند M×1 است).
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
    TableArray = H["TableArray"]
    CategoricalArray = H["CategoricalArray"]
    multi_out = H["multi_out"]
    cat = "بینایی ماشین و جعبهٔ مرزی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی", finite=True):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray,
                    TableArray, CategoricalArray)):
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
        if a.ndim != 2 or (finite and not np.all(np.isfinite(a))):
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

    def threshold(name, opts, key, default):
        thr = scalar(name, opts[key], key) if key in opts else default
        if not (0 < thr <= 1):
            err(name, f"{key} در (0,1] است")
        return thr

    # ---------- box parsing and geometry ----------
    def boxes(name, v, widths=(4, 5), what="bbox"):
        a = mat(name, v, what)
        if a.size == 0:
            return np.zeros((0, widths[0]))
        if a.shape[1] not in widths:
            err(name, f"{what} ماتریس M×" +
                " یا M×".join(str(w) for w in widths) + " است")
        dims = (2, 3) if a.shape[1] in (4, 5) else (3, 4, 5)
        for d in dims:
            if np.any(a[:, d] <= 0):
                err(name, f"{what} پهنا و بلندی مثبت دارد")
        return a

    def corners(box):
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

    def rect_poly(x, y, w, h):
        return np.array([[x, y], [x + w, y],
                         [x + w, y + h], [x, y + h]], dtype=float)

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

    def cuboid_corners(box):
        """8x3 corners of an M-by-9 cuboid, ZYX Euler angles."""
        ctr = np.array(box[:3], dtype=float)
        half = np.array(box[3:6], dtype=float) / 2.0
        xr, yr, zr = (math.radians(v) for v in box[6:9])
        cx, sx = math.cos(xr), math.sin(xr)
        cy, sy = math.cos(yr), math.sin(yr)
        cz, sz = math.cos(zr), math.sin(zr)
        rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        rot = rz @ ry @ rx
        offs = np.array([[i, j, k] for i in (-1, 1)
                         for j in (-1, 1) for k in (-1, 1)],
                        dtype=float) * half
        return offs @ rot.T + ctr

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
            # D6: house empty contract (docs are silent)
            return np.zeros((0, 2))
        pts = np.stack([corners(b) for b in A], axis=2)
        return pts[:, :, 0] if len(A) == 1 else pts

    # ---------- bboxresize (D7: cuboid 2-element scale) ----------
    def b_resize(it, a):
        need("bboxresize", a, 2, 2)
        A = boxes("bboxresize", a[0], widths=(4, 5, 9),
                  what="bboxA").copy()
        s = mat("bboxresize", a[1], "scale").ravel()
        if s.size == 1:
            hs = ws = zs = float(s[0])
        elif s.size == 2:
            # [height width]; cuboid depth unchanged (D7)
            hs, ws, zs = float(s[0]), float(s[1]), 1.0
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

    # ---------- bboxcrop (D4 verdict, D7 cuboid, D9 column) ----------
    def crop_cuboid(name, A, win, thr):
        if win.size != 6:
            err(name, "window مکعب بردار شش‌تایی "
                "[x y z width height depth] است")
        if np.any(win[3:] <= 0):
            err(name, "window ابعاد مثبت دارد")
        lo_w, hi_w = win[:3], win[:3] + win[3:]
        kept, idx = [], []
        for i, b in enumerate(A):
            if np.any(np.abs(b[6:9]) > 1e-12):
                if thr != 1.0:
                    err(name, "برای مکعب چرخیده فقط "
                        "OverlapThreshold=1 پشتیبانی می‌شود")
                p = cuboid_corners(b)
                if (np.all(p >= lo_w) and np.all(p <= hi_w)):
                    kept.append(np.r_[b[:3] - lo_w, b[3:]])
                    idx.append(i + 1)
                continue
            lo = np.maximum(b[:3] - b[3:6] / 2, lo_w)
            hi = np.minimum(b[:3] + b[3:6] / 2, hi_w)
            size = hi - lo
            if np.any(size <= 0):
                continue
            frac = float(np.prod(size) / np.prod(b[3:6]))
            if frac >= thr:
                kept.append(np.r_[(lo + hi) / 2 - lo_w, size,
                                  b[6:9]])
                idx.append(i + 1)
        return kept, idx

    def b_crop(it, a):
        need("bboxcrop", a, 2)
        A = boxes("bboxcrop", a[0], widths=(4, 5, 9), what="bboxA")
        win = mat("bboxcrop", a[1], "window").ravel()
        opts = nv("bboxcrop", a[2:], ["OverlapThreshold"])
        thr = threshold("bboxcrop", opts, "OverlapThreshold", 1.0)
        if A.shape[1] == 9:
            kept, idx = crop_cuboid("bboxcrop", A, win, thr)
        else:
            if win.size != 4:
                err("bboxcrop",
                    "window بردار چهارتایی [x y w h] است")
            if win[2] <= 0 or win[3] <= 0:
                err("bboxcrop", "window پهنا و بلندی مثبت دارد")
            wx, wy, ww, wh = win
            kept, idx = [], []
            if A.shape[1] == 5:
                if thr != 1.0:
                    err("bboxcrop",
                        "برای جعبهٔ چرخیده فقط OverlapThreshold=1 "
                        "پشتیبانی می‌شود")
                for i, b in enumerate(A):
                    p = corners(b)
                    if (np.all(p[:, 0] >= wx)
                            and np.all(p[:, 1] >= wy)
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
                    # D4: intersect/area(box); the printed
                    # union formula contradicts the default 1
                    frac = ((x2 - x1) * (y2 - y1)) / (b[2] * b[3])
                    if frac >= thr:
                        kept.append([x1 - wx, y1 - wy,
                                     x2 - x1, y2 - y1])
                        idx.append(i + 1)
        out = np.array(kept, dtype=float) if kept \
            else np.zeros((0, A.shape[1]))
        return multi_out(it, [out,
                              np.array(idx, dtype=float)
                              .reshape(-1, 1)])

    # ---------- bboxerase (D1) ----------
    def b_erase(it, a):
        need("bboxerase", a, 2)
        A = boxes("bboxerase", a[0], widths=(4, 5, 9), what="bboxA")
        win = mat("bboxerase", a[1], "window").ravel()
        opts = nv("bboxerase", a[2:], ["EraseThreshold"])
        thr = threshold("bboxerase", opts, "EraseThreshold", 1.0)
        kept, idx = [], []
        if A.shape[1] == 9:
            if win.size != 6:
                err("bboxerase", "window مکعب بردار شش‌تایی است")
            if np.any(win[3:] <= 0):
                err("bboxerase", "window ابعاد مثبت دارد")
            lo_w, hi_w = win[:3], win[:3] + win[3:]
            for i, b in enumerate(A):
                if np.any(np.abs(b[6:9]) > 1e-12):
                    if thr != 1.0:
                        err("bboxerase", "برای مکعب چرخیده فقط "
                            "EraseThreshold=1 پشتیبانی می‌شود")
                    p = cuboid_corners(b)
                    frac = 1.0 if (np.all(p >= lo_w)
                                   and np.all(p <= hi_w)) else 0.0
                else:
                    lo = np.maximum(b[:3] - b[3:6] / 2, lo_w)
                    hi = np.minimum(b[:3] + b[3:6] / 2, hi_w)
                    size = np.clip(hi - lo, 0, None)
                    frac = float(np.prod(size) / np.prod(b[3:6]))
                if frac < thr:
                    kept.append(b)
                    idx.append(i + 1)
        else:
            if win.size != 4:
                err("bboxerase",
                    "window بردار چهارتایی [x y w h] است")
            if win[2] <= 0 or win[3] <= 0:
                err("bboxerase", "window پهنا و بلندی مثبت دارد")
            wp = rect_poly(*win)
            for i, b in enumerate(A):
                inter = poly_area(clip(corners(b), wp))
                frac = inter / (b[2] * b[3])
                if frac < thr:
                    kept.append(b)
                    idx.append(i + 1)
        out = np.array(kept, dtype=float) if kept \
            else np.zeros((0, A.shape[1]))
        return multi_out(it, [out,
                              np.array(idx, dtype=float)
                              .reshape(-1, 1)])

    # ---------- bboxwarp (D1) ----------
    def struct_field(v, field):
        if isinstance(v, StructArray) and v.shape == (1, 1) \
                and field in v.fields:
            return v.data[0][0][field]
        return None

    def parse_tform2(name, v):
        t = struct_field(v, "T")
        if t is not None:
            m = mat(name, t, "tform.T")
            if m.shape != (3, 3):
                err(name, "tform ماتریس 3×3 است")
            return m
        m = mat(name, v, "tform")
        if m.shape != (3, 3):
            err(name, "tform شیء affine2d یا ماتریس 3×3 است")
        return m

    def parse_ref(name, v, dim):
        fields = ("XWorldLimits", "YWorldLimits",
                  "ZWorldLimits")[:dim]
        lims = []
        for f in fields:
            raw = struct_field(v, f)
            if raw is None:
                err(name, f"ref شیء imref{dim}d است")
            lim = mat(name, raw, f).ravel()
            if lim.size != 2 or lim[1] <= lim[0]:
                err(name, f"{f} بازهٔ صعودی است")
            lims.append(lim)
        return lims

    def b_warp(it, a):
        need("bboxwarp", a, 3)
        A = boxes("bboxwarp", a[0], widths=(4, 5, 9), what="bboxA")
        opts = nv("bboxwarp", a[3:], ["OverlapThreshold"])
        thr = threshold("bboxwarp", opts, "OverlapThreshold", 1.0)
        kept, idx = [], []
        if A.shape[1] == 9:
            # affinetform3d struct (Rotation/Translation or A)
            rot = struct_field(a[1], "Rotation")
            tr = struct_field(a[1], "Translation")
            if rot is None:
                m = mat("bboxwarp", a[1], "tform")
                if m.shape != (4, 4):
                    err("bboxwarp", "tform شیء affinetform3d یا "
                        "ماتریس 4×4 است")
                rot_m, tr_v = m[:3, :3], m[:3, 3]
            else:
                rot_m = mat("bboxwarp", rot, "tform.Rotation")
                tr_v = mat("bboxwarp", tr,
                           "tform.Translation").ravel()
            if rot_m.shape != (3, 3) or tr_v.size != 3:
                err("bboxwarp", "tform سه‌بعدی نادرست است")
            if not np.allclose(rot_m, np.diag(np.diag(rot_m)),
                               atol=1e-12) \
                    or np.any(np.diag(rot_m) <= 0):
                err("bboxwarp", "برای مکعب فقط مقیاس محوری مثبت و "
                    "انتقال پشتیبانی می‌شود")
            lims = parse_ref("bboxwarp", a[2], 3)
            lo_w = np.array([l[0] for l in lims])
            hi_w = np.array([l[1] for l in lims])
            scale = np.diag(rot_m)
            for i, b in enumerate(A):
                nb = b.copy()
                nb[:3] = b[:3] * scale + tr_v
                nb[3:6] = b[3:6] * scale
                if np.any(np.abs(b[6:9]) > 1e-12):
                    if thr != 1.0:
                        err("bboxwarp", "برای مکعب چرخیده فقط "
                            "OverlapThreshold=1 پشتیبانی می‌شود")
                    p = cuboid_corners(nb)
                    frac = 1.0 if (np.all(p >= lo_w)
                                   and np.all(p <= hi_w)) else 0.0
                    if frac >= thr:
                        kept.append(nb)
                        idx.append(i + 1)
                    continue
                lo = np.maximum(nb[:3] - nb[3:6] / 2, lo_w)
                hi = np.minimum(nb[:3] + nb[3:6] / 2, hi_w)
                size = hi - lo
                if np.any(size <= 0):
                    continue
                frac = float(np.prod(size) / np.prod(nb[3:6]))
                if frac >= thr:
                    kept.append(np.r_[(lo + hi) / 2, size, nb[6:9]])
                    idx.append(i + 1)
        else:
            m = parse_tform2("bboxwarp", a[1])
            if not np.allclose(m[:, 2], [0, 0, 1], atol=1e-12):
                err("bboxwarp", "tform آفین است")
            lin, tr_v = m[:2, :2], m[2, :2]
            lims = parse_ref("bboxwarp", a[2], 2)
            (x0, x1), (y0, y1) = lims
            ref_poly = rect_poly(x0, y0, x1 - x0, y1 - y0)
            if A.shape[1] == 5:
                # scale/rotation/translation only; no shear or
                # reflection for rotated rectangles (documented)
                if abs(float(np.dot(lin[0], lin[1]))) > 1e-9 \
                        or np.linalg.det(lin) <= 0:
                    err("bboxwarp", "برای جعبهٔ چرخیده برش و "
                        "بازتاب پشتیبانی نمی‌شود")
                sx = float(np.linalg.norm(lin[0]))
                sy = float(np.linalg.norm(lin[1]))
                ang = math.degrees(math.atan2(lin[0, 1], lin[0, 0]))
                for i, b in enumerate(A):
                    ctr = np.array(b[:2]) @ lin + tr_v
                    nb = np.array([ctr[0], ctr[1], b[2] * sx,
                                   b[3] * sy, b[4] + ang])
                    inter = poly_area(clip(corners(nb), ref_poly))
                    if inter / (nb[2] * nb[3]) >= thr:
                        kept.append(nb)
                        idx.append(i + 1)
            else:
                for i, b in enumerate(A):
                    p = corners(b) @ lin + tr_v
                    clipped = clip(p, ref_poly)
                    if len(clipped) < 3:
                        continue
                    frac = poly_area(clipped) / poly_area(p)
                    if frac >= thr:
                        lo = clipped.min(axis=0)
                        hi = clipped.max(axis=0)
                        kept.append([lo[0], lo[1],
                                     hi[0] - lo[0], hi[1] - lo[1]])
                        idx.append(i + 1)
        out = np.array(kept, dtype=float) if kept \
            else np.zeros((0, A.shape[1]))
        return multi_out(it, [out,
                              np.array(idx, dtype=float)
                              .reshape(-1, 1)])

    # ---------- NMS (D2 inf, D3 categorical, D8 caps) ----------
    def parse_numstrongest(name, opts, ncat=None):
        """Scalar inf/positive int (total cap), or, with
        categorical labels, a per-category vector (D8)."""
        if "NumStrongest" not in opts:
            return math.inf
        v = mat(name, opts["NumStrongest"], "NumStrongest",
                finite=False).ravel()
        if v.size == 1:
            num = float(v[0])
            if num < 1 or (math.isfinite(num) and num != int(num)):
                err(name, "NumStrongest عدد صحیح مثبت یا inf است")
            return num
        if ncat is None:
            err(name, "NumStrongest برداری فقط با برچسب "
                "categorical مستند است")
        if v.size != ncat:
            err(name, "طول NumStrongest برداری برابر شمار "
                "دسته‌هاست")
        for num in v:
            if num < 1 or (math.isfinite(num) and num != int(num)):
                err(name, "NumStrongest عدد صحیح مثبت یا inf است")
        return v.astype(float)

    def nms_opts(name, args, ncat=None):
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
        return ratio, thr, parse_numstrongest(name, opts, ncat)

    def nms(A, scores, ratio, thr, num, labels=None, caps=None):
        order = sorted(range(len(A)),
                       key=lambda i: (-scores[i], i))
        kept = []
        per = {}
        for i in order:
            if caps is None and len(kept) >= num:
                break
            if caps is not None and per.get(labels[i], 0) \
                    >= caps[labels[i]]:
                continue
            same = [k for k in kept
                    if labels is None or labels[k] == labels[i]]
            if same:
                ov = overlap_matrix(A[same], A[i:i + 1], ratio)
                if np.any(ov > thr):
                    continue
            kept.append(i)
            if caps is not None:
                per[labels[i]] = per.get(labels[i], 0) + 1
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
        name = "selectStrongestBboxMulticlass"
        need(name, a, 3)
        A = boxes(name, a[0], what="bboxes")
        scores = vec(name, a[1], "scores", len(A))
        raw = a[2]
        if isinstance(raw, CategoricalArray):
            rows = [r[0] if r else None for r in raw.data]
            if len(rows) != len(A) or raw.shape[1] != 1:
                err(name, "labels بردار M×1 است")
            cats = list(raw.cats)
            labels = rows
            ratio, thr, num = nms_opts(name, a[3:], ncat=len(cats))
            caps = None
            if isinstance(num, np.ndarray):
                caps = {c: float(num[j])
                        for j, c in enumerate(cats)}
                caps.setdefault(None, math.inf)
                kept = nms(A, scores, ratio, thr, math.inf,
                           labels=labels, caps=caps)
            else:
                kept = nms(A, scores, ratio, thr, num,
                           labels=labels)
            sel = CategoricalArray([[labels[k]] for k in kept],
                                   cats, raw.ordinal, ncols=1)
            return multi_out(it, [
                A[kept] if kept else np.zeros((0, A.shape[1])),
                scores[kept].reshape(-1, 1),
                sel,
                np.array([k + 1 for k in kept], dtype=float)
                .reshape(-1, 1)])
        if text_of(raw) is not None or isinstance(
                raw, (CellArray, StringArray, StructArray,
                      TableArray)):
            err(name, "labels بردار categorical یا عددی M×1 است")
        labels = vec(name, raw, "labels", len(A))
        ratio, thr, num = nms_opts(name, a[3:])
        kept = nms(A, scores, ratio, thr, num, labels=list(labels))
        return multi_out(it, [
            A[kept] if kept else np.zeros((0, A.shape[1])),
            scores[kept].reshape(-1, 1),
            labels[kept].reshape(-1, 1),
            np.array([k + 1 for k in kept], dtype=float)
            .reshape(-1, 1)])

    # ---------- estimateAnchorBoxes (D1) ----------
    def collect_boxes(name, v):
        """All M-by-4 boxes from a table/cell/matrix (house
        stand-in for a boxLabelDatastore)."""
        out = []

        def add_cell(cell):
            if isinstance(cell, CellArray):
                for row in cell.data:
                    for item in row:
                        add_cell(item)
                return
            a = mat(name, cell, "boxes")
            if a.size == 0:
                return
            if a.shape[1] != 4:
                err(name, "جعبه‌ها M×4 ‏[x y width height] است")
            if np.any(a[:, 2:] <= 0):
                err(name, "پهنا و بلندی جعبه مثبت است")
            out.append(a)

        if isinstance(v, TableArray):
            for col in v.cols:
                if isinstance(col, CellArray):
                    add_cell(col)
                elif isinstance(col, np.ndarray) \
                        and col.ndim == 2 and col.shape[1] == 4:
                    add_cell(col)
                # non-box columns (labels/images) are skipped
        elif isinstance(v, CellArray):
            add_cell(v)
        else:
            add_cell(v)
        if not out:
            err(name, "trainingData جعبهٔ M×4 ندارد")
        return np.vstack(out)

    def b_anchors(it, a):
        name = "estimateAnchorBoxes"
        need(name, a, 2, 2)
        all_boxes = collect_boxes(name, a[0])
        k = scalar(name, a[1], "numAnchors")
        if k < 1 or k != int(k):
            err(name, "numAnchors عدد صحیح مثبت است")
        k = int(k)
        wh = all_boxes[:, 2:4].astype(float)
        if k > len(wh):
            err(name, "numAnchors از شمار جعبه‌ها بیشتر است")
        # deterministic k-means with IoU distance (documented
        # metric 1 - bboxOverlapRatio on centred shapes)
        order = np.argsort(wh[:, 0] * wh[:, 1], kind="stable")
        picks = order[np.linspace(0, len(wh) - 1, k)
                      .round().astype(int)]
        centers = wh[picks].copy()

        def iou_wh(pts, ctr):
            inter = (np.minimum(pts[:, None, 0], ctr[None, :, 0])
                     * np.minimum(pts[:, None, 1],
                                  ctr[None, :, 1]))
            union = (pts[:, None, 0] * pts[:, None, 1]
                     + ctr[None, :, 0] * ctr[None, :, 1] - inter)
            return inter / union

        assign = np.zeros(len(wh), dtype=int)
        for _ in range(100):
            iou = iou_wh(wh, centers)
            new_assign = np.argmax(iou, axis=1)
            new_centers = centers.copy()
            for j in range(k):
                members = wh[new_assign == j]
                if len(members):
                    new_centers[j] = members.mean(axis=0)
                else:
                    far = int(np.argmin(iou.max(axis=1)))
                    new_centers[j] = wh[far]
            if np.array_equal(new_assign, assign) and \
                    np.allclose(new_centers, centers):
                centers = new_centers
                assign = new_assign
                break
            assign, centers = new_assign, new_centers
        mean_iou = float(iou_wh(wh, centers).max(axis=1).mean())
        # anchor boxes are [height width], sorted by area
        anchors = centers[:, ::-1]
        anchors = anchors[np.argsort(anchors[:, 0] * anchors[:, 1],
                                     kind="stable")]
        return multi_out(it, [anchors,
                              np.array([[mean_iou]])])

    # ---------- balanceBoxLabels (D1) ----------
    def b_balance(it, a):
        name = "balanceBoxLabels"
        need(name, a, 4)
        opts = nv(name, a[4:], ["OverlapThreshold", "Levels"])
        thr = threshold(name, opts, "OverlapThreshold", 1.0)
        levels = scalar(name, opts["Levels"], "Levels") \
            if "Levels" in opts else 1.0
        if levels < 1 or levels != int(levels):
            err(name, "Levels عدد صحیح مثبت است")
        sizes = mat(name, a[1], "blockedImages")
        if sizes.shape[1] not in (2, 3) or np.any(sizes <= 0):
            err(name, "blockedImages ماتریس M×2 اندازهٔ تصویر "
                "[rows cols] است (قرارداد خانه)")
        block = mat(name, a[2], "blockSize").ravel()
        if block.size not in (2, 3) or np.any(block <= 0) \
                or np.any(block != np.round(block)):
            err(name, "blockSize بردار [rows cols] مثبت است")
        num_obs = scalar(name, a[3], "numObservations")
        if num_obs < 1 or num_obs != int(num_obs):
            err(name, "numObservations عدد صحیح مثبت است")
        num_obs = int(num_obs)
        # per-class box lists: table columns or cell columns,
        # each cell M-by-4 for one image
        classes = []
        if isinstance(a[0], TableArray):
            cols = [c for c in a[0].cols
                    if isinstance(c, CellArray)]
        elif isinstance(a[0], CellArray):
            cols = [CellArray([[row[j]] for row in a[0].data])
                    for j in range(a[0].shape[1])]
        else:
            err(name, "boxLabels جدول یا سلول جعبه‌هاست")
        if not cols:
            err(name, "boxLabels ستون جعبه ندارد")
        for col in cols:
            items = []
            for img, row in enumerate(col.data):
                cell = row[0] if row else np.zeros((0, 4))
                if isinstance(cell, CellArray):
                    continue
                bx = mat(name, cell, "boxes")
                if bx.size == 0:
                    continue
                if bx.shape[1] != 4:
                    err(name, "جعبه‌ها M×4 است")
                for b in bx:
                    items.append((img, b))
            classes.append(items)
        if all(not c for c in classes):
            err(name, "boxLabels جعبه‌ای ندارد")
        # rarest class first, round-robin oversampling
        order = sorted(range(len(classes)),
                       key=lambda j: (len(classes[j]), j))
        order = [j for j in order if classes[j]]
        ptr = {j: 0 for j in order}
        bh, bw = float(block[0]), float(block[1])
        img_no, origins = [], []
        guard = 0
        while len(img_no) < num_obs:
            guard += 1
            if guard > 100 * num_obs + 1000:
                err(name, "بلوک واجد شرایط کافی نیست")
            for j in order:
                if len(img_no) >= num_obs:
                    break
                items = classes[j]
                for _ in range(len(items)):
                    img, b = items[ptr[j] % len(items)]
                    ptr[j] += 1
                    if img >= len(sizes):
                        err(name, "شمار تصویرها با boxLabels "
                            "نمی‌خواند")
                    rows, cols_n = sizes[img, 0], sizes[img, 1]
                    cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
                    ox = min(max(cx - bw / 2, 0.0),
                             max(cols_n - bw, 0.0))
                    oy = min(max(cy - bh / 2, 0.0),
                             max(rows - bh, 0.0))
                    ix = max(min(b[0] + b[2], ox + bw)
                             - max(b[0], ox), 0.0)
                    iy = max(min(b[1] + b[3], oy + bh)
                             - max(b[1], oy), 0.0)
                    if ix * iy / (b[2] * b[3]) >= thr:
                        img_no.append(img + 1)
                        origins.append([oy + 1, ox + 1])
                        break
        fields = ["ImageNumber", "BlockOrigin", "BlockSize",
                  "Levels"]
        row = {"ImageNumber": np.array(img_no, dtype=float)
               .reshape(-1, 1),
               "BlockOrigin": np.array(origins, dtype=float),
               "BlockSize": block.reshape(1, -1),
               "Levels": np.array([[levels]])}
        return StructArray(fields, [[row]])

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("bboxOverlapRatio", b_overlap,
        "overlapRatio = bboxOverlapRatio(bboxA,bboxB) یا "
        "bboxOverlapRatio(bboxA,bboxB,ratioType)\n"
        "نسبت هم‌پوشانی هر جفت جعبه (M×N)؛ ratioType ‏'Union' "
        "(پیش‌فرض، اشتراک بر اجتماع) یا 'Min' (اشتراک بر کمینهٔ "
        "مساحت). جعبه M×4 ‏[x y w h] یا چرخیدهٔ M×5 ‏"
        "[xctr yctr w h yaw]؛ هر ورودی جدا یکی از این دو است.\n"
        "مثال: r = bboxOverlapRatio([150 80 100 100],[200 130 100 100])",
        (-1, 1))
    add("bbox2points", b_points,
        "points = bbox2points(rectangle)\n"
        "چهار گوشهٔ [x y] جعبه از گوشهٔ بالا-چپ؛ یک جعبه 4×2 و "
        "M جعبه 4×2×M و ورودی تهی 0×2. جعبه M×4 یا چرخیدهٔ M×5 "
        "با yaw درجه و ساعت‌گرد مثبت.\n"
        "مثال: p = bbox2points([10 20 50 60])", (-1, 1))
    add("bboxresize", b_resize,
        "bboxB = bboxresize(bboxA,scale)\n"
        "تغییر اندازهٔ جعبه‌ها حول مرکزشان؛ scale اسکالر یا "
        "[مقیاس بلندی، مقیاس پهنا] (برای مکعب M×9 عمق بی‌تغییر "
        "می‌ماند و بردار سه‌تایی عمق را هم مقیاس می‌کند). جعبه "
        "M×4 یا M×5 یا مکعب M×9.\n"
        "مثال: b = bboxresize([410 230 100 90],1.5)", (-1, 1))
    add("bboxcrop", b_crop,
        "[bboxB,indices] = bboxcrop(bboxA,window) یا "
        "bboxcrop(bboxA,window,'OverlapThreshold',t)\n"
        "برش جعبه‌ها به پنجرهٔ [x y w h] (مکعب M×9: پنجرهٔ "
        "شش‌تایی [x y z width height depth])؛ خروجی نسبت به "
        "مبدأ پنجره و indices ستونی شمارهٔ جعبه‌های مانده است. "
        "آستانهٔ پیش‌فرض 1 (فقط جعبهٔ کاملاً درون)؛ کمتر از آن "
        "جعبهٔ نیمه‌بیرون بریده می‌شود اگر سهم درونش دست‌کم t "
        "باشد.\nمثال: [b,i] = bboxcrop([10 10 50 50],[0 0 100 100])",
        (-1, 2))
    add("bboxerase", b_erase,
        "[bboxB,indices] = bboxerase(bboxA,window) یا "
        "bboxerase(bboxA,window,'EraseThreshold',t)\n"
        "حذف جعبه‌هایی که سهم درون پنجرهٔ [x y w h] (مکعب: "
        "شش‌تایی) بودنشان دست‌کم t است (پیش‌فرض 1)؛ indices "
        "ستونی شمارهٔ جعبه‌های مانده است.\n"
        "مثال: [b,i] = bboxerase([10 10 50 50;200 200 10 10],"
        "[0 0 100 100])", (-1, 2))
    add("bboxwarp", b_warp,
        "[bboxB,indices] = bboxwarp(bboxA,tform,ref) یا "
        "bboxwarp(bboxA,tform,ref,'OverlapThreshold',t)\n"
        "تبدیل هندسی جعبه‌ها با tform ‏(affine2d و برای مکعب "
        "affinetform3d) به نمای خروجی ref ‏(imref2d/imref3d)؛ "
        "فقط مقیاس و چرخش و انتقال، و برای جعبهٔ چرخیده برش و "
        "بازتاب نیست. آستانهٔ پیش‌فرض 1 سهم درون نما بودن است "
        "و indices ستونی است.\n"
        "مثال: [b,i] = bboxwarp([10 10 50 50],"
        "affine2d([2 0 0;0 2 0;0 0 1]),imref2d([200 200]))",
        (-1, 2))
    add("selectStrongestBbox", b_select,
        "[selectedBboxes,selectedScores,index] = "
        "selectStrongestBbox(bboxes,scores,Name,Value)\n"
        "سرکوب غیربیشینه (NMS): قوی‌ترین جعبه‌ها می‌مانند و "
        "هم‌پوشان‌های بالای OverlapThreshold (پیش‌فرض 0.5) حذف "
        "می‌شوند؛ گزینه‌ها RatioType و OverlapThreshold و "
        "NumStrongest (عدد صحیح مثبت یا inf، پیش‌فرض inf).\n"
        "مثال: [b,s,i] = selectStrongestBbox([0 0 10 10;1 1 10 10],[0.9;0.8])",
        (-1, 3))
    add("selectStrongestBboxMulticlass", b_select_mc,
        "[selectedBboxes,selectedScores,selectedLabels,index] = "
        "selectStrongestBboxMulticlass(bboxes,scores,labels,"
        "Name,Value)\n"
        "NMS چندکلاسه: سرکوب فقط میان جعبه‌های هم‌برچسب؛ "
        "labels بردار M×1 categorical یا عددی است و با همان نوع "
        "برمی‌گردد. NumStrongest اسکالر سقف کلی و با برچسب "
        "categorical بردار سقف هر دسته است (inf مجاز).\n"
        "مثال: [b,s,l,i] = selectStrongestBboxMulticlass("
        "[0 0 10 10;1 1 10 10],[0.9;0.8],[1;2])", (-1, 4))
    add("estimateAnchorBoxes", b_anchors,
        "[anchorBoxes,meanIoU] = estimateAnchorBoxes("
        "trainingData,numAnchors)\n"
        "برآورد جعبه‌های لنگر با k-means و فاصلهٔ IoU؛ خروجی "
        "numAnchors×2 ‏[height width] و meanIoU میانگین IoU "
        "بهترین لنگر هر جعبه است. trainingData جدول یا سلول "
        "جعبه‌های M×4 است (جانشین خانهٔ boxLabelDatastore).\n"
        "مثال: [ab,m] = estimateAnchorBoxes({[0 0 10 20;"
        "0 0 12 18]},1)", (-1, 2))
    add("balanceBoxLabels", b_balance,
        "bSet = balanceBoxLabels(boxLabels,blockedImages,"
        "blockSize,numObservations,Name,Value)\n"
        "نمونه‌برداری متوازن بلوک‌ها از کلاس‌های کم‌نما؛ "
        "boxLabels جدول/سلول جعبه‌های هر کلاس، blockedImages "
        "ماتریس M×2 اندازهٔ تصویر [rows cols] (قرارداد خانه، "
        "چون blockedImage در تراز نیست)، blockSize ‏[rows cols] "
        "و گزینه‌های OverlapThreshold و Levels. خروجی ساختار "
        "ImageNumber و BlockOrigin و BlockSize و Levels است.\n"
        "مثال: s = balanceBoxLabels({[10 10 20 20]},"
        "[100 100],[50 50],1)", (-1, 1))
    return S
