"""گام ۵۶۶ — ماندهٔ هستهٔ Computer Vision Toolbox (لاین ۲).

خانواده در تراز غایب بود: detectSURFFeatures و
detectSIFTFeatures و detectORBFeatures و
detectBRISKFeatures و detectKAZEFeatures و
detectMSERFeatures و SURFPoints و SIFTPoints و ORBPoints و
BRISKPoints و KAZEPoints و cornerPoints و MSERRegions و
cameraIntrinsics و cameraParameters و undistortPoints و
undistortImage و pointsToWorld و worldToImage و extrinsics
و intrinsics و triangulate و estimateFundamentalMatrix و
estimateEssentialMatrix و generateCheckerboardPoints و
detectCheckerboardPoints و estimateWorldCameraPose و
cameraProjection هیچ‌یک builtin نبودند (۴٬۴۰۴ نام در آغاز
لاین؛ detectHarrisFeatures و detectFASTFeatures و
extractFeatures و matchFeatures پیش‌تر بودند و دست
نخوردند). قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
detectSURFFeatures با MetricThreshold و NumOctaves و
NumScaleLevels و ROI و مثال MetricThreshold برابر 100؛
detectSIFTFeatures با ContrastThreshold پیش‌فرض 0.0133 و
EdgeThreshold پیش‌فرض 10 و NumLayersInOctave پیش‌فرض 3 و
Sigma پیش‌فرض 1.6؛ detectORBFeatures با ScaleFactor و
NumLevels و ROI و مثال ScaleFactor برابر 1.01 و NumLevels
برابر 3 و کمینهٔ 63 در 63 برای هر سطح؛
detectBRISKFeatures با MinContrast و
detectKAZEFeatures با Threshold و NumOctaves و
NumScaleLevels؛ detectMSERFeatures با ThresholdDelta در
بازهٔ (0,100] و RegionAreaRange و MaxAreaVariation و ROI و
مثال RegionAreaRange برابر [30 14000]؛ SURFPoints با
Location و Count و Scale و Metric و Orientation و
SignOfLaplacian؛ cameraIntrinsics(focalLength,
principalPoint,imageSize) با مثال focalLength برابر
[309.4362 344.2161] و principalPoint برابر
[318.9034 257.5352] و imageSize برابر [480 640] و
RadialDistortion و TangentialDistortion و Skew و K؛ مدل
اعوجاج شعاعی x(1+k1 r^2+k2 r^4+k3 r^6) و مماسی
[2 p1 x y + p2(r^2+2x^2) , p1(r^2+2y^2)+2 p2 x y]؛
cameraParameters با IntrinsicMatrix و RadialDistortion
دو یا سه یا شش‌ضریبی و TangentialDistortion و ImageSize و
Intrinsics؛ undistortImage با OutputView پیش‌فرض same و
full و valid و FillValues و interp؛ undistortPoints؛
pointsToWorld(intrinsics,rotationMatrix,
translationVector,imagePoints) روی صفحهٔ X-Y و
worldToImage و extrinsics(imagePoints,worldPoints,
cameraParams) با دست‌کم چهار نقطهٔ هم‌صفحه و خروجی
rotationMatrix سه‌درسه و translationVector یک‌درسه؛
triangulate(matchedPoints1,matchedPoints2,
camProjection1,camProjection2) با reprojectionErrors و
validIndex؛ estimateEssentialMatrix با MaxNumTrials و
Confidence در (0,100) و MaxDistance و مثال MaxNumTrials
برابر 500؛ estimateFundamentalMatrix با Method و
NumTrials و DistanceThreshold و Confidence؛
generateCheckerboardPoints(boardSize,squareSize) با
M=(boardSize(1)-1)(boardSize(2)-1) و نقطهٔ [0,0] گوشهٔ
پایین‌راست مربع بالا-چپ و مثال [8 8] با squareSize برابر
10؛ detectCheckerboardPoints با boardSize و شکست با
imagePoints تهی و boardSize برابر [0,0]؛
estimateWorldCameraPose با دست‌کم چهار نقطه و
MaxNumTrials و Confidence و MaxReprojectionError و
worldOrientation و worldLocation و inliers و status؛ و
cameraProjection با camProjection برابر
K*[tform.R tform.Translation']. شیءها ساختار خانه‌اند با
میدان کلاس درونی CVClass566. ثبت با glob خودکار ext_*.py
در mr.py است؛ mr.py دست نخورده و هیچ نام موجودی override
نمی‌شود. شاهد فازینگ در test_fuzz566.py و گزارش
fuzz566-fa.md است.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "بینایی رایانه‌ای"
    CLS = "CVClass566"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(pairs):
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cls_of(v):
        f = fields_of(v)
        return f.get(CLS) if f is not None else None

    def arr_of(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray)):
            err(name, f"{what} ماتریس عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def scalar_of(name, v, what):
        a = arr_of(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def vec_of(name, v, what, n=None):
        a = arr_of(name, v, what).ravel()
        if n is not None and a.size != n:
            err(name, f"{what} بردار {n}تایی باشد")
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def opts_of(name, a, keys):
        return name_value(name, list(a), keys) if a else {}

    def text_arg(name, v, what, allowed=None):
        t = v if isinstance(v, str) else text_of(v)
        if t is None or not t.strip():
            err(name, f"{what} رشتهٔ ناتهی باشد")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " باشد")
        return t

    def logical_of(name, v, what):
        a = arr_of(name, v, what)
        if a.size != 1 or a.ravel()[0] not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر باشد")
        return bool(a.ravel()[0])

    def int_opt(name, opts, key, default, lo, hi=None):
        if key not in opts:
            return default
        x = scalar_of(name, opts[key], key)
        if x != int(x) or x < lo or (hi and x > hi):
            err(name, f"{key} عدد صحیح در بازه باشد")
        return int(x)

    def float_opt(name, opts, key, default, lo=None,
                  hi=None, lo_open=False, hi_open=False):
        if key not in opts:
            return default
        x = scalar_of(name, opts[key], key)
        if not math.isfinite(x):
            err(name, f"{key} متناهی باشد")
        if lo is not None and (x <= lo if lo_open
                               else x < lo):
            err(name, f"{key} در بازه باشد")
        if hi is not None and (x >= hi if hi_open
                               else x > hi):
            err(name, f"{key} در بازه باشد")
        return x

    # ---------- image helpers ----------
    def image_of(name, v, roi=None):
        a = arr_of(name, v, "I")
        if a.size == 0 or min(a.shape) < 3:
            err(name, "I تصویر دوبعدی دست‌کم 3 در 3 باشد")
        if not np.all(np.isfinite(a)):
            err(name, "I متناهی باشد")
        ox = oy = 0.0
        if roi is not None:
            r = vec_of(name, roi, "ROI", 4)
            if np.any(r[2:] < 1) or r[0] < 1 or r[1] < 1:
                err(name, "ROI به صورت [x y width height] "
                    "مثبت باشد")
            x0 = int(round(r[0])) - 1
            y0 = int(round(r[1])) - 1
            x1 = x0 + int(round(r[2]))
            y1 = y0 + int(round(r[3]))
            if x1 > a.shape[1] or y1 > a.shape[0]:
                err(name, "ROI درون تصویر باشد")
            a = a[y0:y1, x0:x1]
            ox, oy = float(x0), float(y0)
        # normalise intensity to [0,1] when it looks like
        # 8/16-bit data; already-normalised data is kept
        mx = float(a.max())
        if mx > 1.0:
            a = a / mx
        return a, ox, oy

    def blur(a, sigma):
        if sigma <= 0:
            return a.copy()
        rad = max(1, int(math.ceil(3.0 * sigma)))
        x = np.arange(-rad, rad + 1, dtype=float)
        k = np.exp(-0.5 * (x / sigma) ** 2)
        k = k / k.sum()
        pad = np.pad(a, ((0, 0), (rad, rad)),
                     mode="edge")
        tmp = np.zeros_like(a)
        for i, w in enumerate(k):
            tmp += w * pad[:, i:i + a.shape[1]]
        pad = np.pad(tmp, ((rad, rad), (0, 0)),
                     mode="edge")
        out = np.zeros_like(a)
        for i, w in enumerate(k):
            out += w * pad[i:i + a.shape[0], :]
        return out

    def gradients(a):
        gy, gx = np.gradient(a)
        return gx, gy

    def local_maxima(resp, thresh, border=2):
        """3x3 local maxima of resp above thresh."""
        pts = []
        h, w = resp.shape
        for y in range(border, h - border):
            for x in range(border, w - border):
                v = resp[y, x]
                if v <= thresh:
                    continue
                win = resp[y - 1:y + 2, x - 1:x + 2]
                if v >= win.max() and \
                        np.count_nonzero(win == v) == 1:
                    pts.append((x, y, float(v)))
        return pts

    def nms(pts, min_dist):
        """pts: (x,y,metric,scale,orient,sign) strongest
        first, suppress neighbours within min_dist."""
        out = []
        for p in sorted(pts, key=lambda q: -q[2]):
            if all((p[0] - q[0]) ** 2
                   + (p[1] - q[1]) ** 2
                   >= min_dist ** 2 for q in out):
                out.append(p)
        return out

    # ---------- point objects ----------
    POINT_DEFAULT_SCALE = {
        "SURFPoints": 1.6, "SIFTPoints": 1.6,
        "ORBPoints": 1.0, "BRISKPoints": 1.0,
        "KAZEPoints": 1.6, "cornerPoints": 1.0,
    }

    def points_struct(cls, loc, metric=None, scale=None,
                      orient=None, sign=None):
        loc = np.asarray(loc, dtype=float)
        if loc.size == 0:
            loc = np.zeros((0, 2))
        loc = loc.reshape(-1, 2)
        n = loc.shape[0]
        def col(v, default):
            if v is None:
                return np.full((n, 1), float(default))
            a = np.asarray(v, dtype=float).ravel()
            if a.size == 1:
                a = np.full(n, a[0])
            return a.reshape(n, 1)
        pairs = [
            ("Location", loc),
            ("Count", np.array([[float(n)]])),
            ("Metric", col(metric, 0.0)),
            ("Scale", col(scale,
                          POINT_DEFAULT_SCALE.get(cls, 1.0))),
            ("Orientation", col(orient, 0.0)),
        ]
        if cls == "SURFPoints":
            pairs.append(("SignOfLaplacian",
                          col(sign, 0.0)))
        pairs.append((CLS, cls))
        return struct_of(pairs)

    def make_points_ctor(cls):
        def fn(it, a):
            name = cls
            loc = np.zeros((0, 2))
            rest = list(a)
            if rest and text_of(rest[0]) is None:
                loc = arr_of(name, rest[0], "location")
                if loc.size and loc.shape[1] != 2:
                    err(name, "location ماتریس M در 2 باشد")
                if not np.all(np.isfinite(loc)):
                    err(name, "location متناهی باشد")
                rest = rest[1:]
            keys = ["Metric", "Scale", "Orientation"]
            if cls == "SURFPoints":
                keys.append("SignOfLaplacian")
            opts = opts_of(name, rest, keys)
            n = loc.reshape(-1, 2).shape[0] \
                if loc.size else 0
            vals = {}
            for k in keys:
                if k in opts:
                    v = vec_of(name, opts[k], k)
                    if v.size not in (1, n):
                        err(name, f"{k} اسکالر یا به شمار "
                            "نقطه‌ها باشد")
                    vals[k] = v
            if "Scale" in vals and np.any(vals["Scale"] <= 0):
                err(name, "Scale مثبت باشد")
            if cls == "SURFPoints" and \
                    "Scale" in vals and \
                    np.any(vals["Scale"] < 1.6):
                err(name, "Scale دست‌کم 1.6 باشد")
            if "SignOfLaplacian" in vals and not np.all(
                    np.isin(vals["SignOfLaplacian"],
                            [-1.0, 0.0, 1.0])):
                err(name, "SignOfLaplacian یکی از -1 و 0 و "
                    "1 باشد")
            return points_struct(
                cls, loc, vals.get("Metric"),
                vals.get("Scale"), vals.get("Orientation"),
                vals.get("SignOfLaplacian"))
        return fn

    def location_of(name, v, what="points"):
        f = fields_of(v)
        if f is not None and "Location" in f and \
                str(f.get(CLS, "")).endswith("Points") or \
                (f is not None and f.get(CLS)
                 == "MSERRegions"):
            return np.asarray(f["Location"], dtype=float) \
                .reshape(-1, 2)
        a = arr_of(name, v, what)
        if a.size == 0:
            return np.zeros((0, 2))
        if a.shape[1] != 2:
            err(name, f"{what} ماتریس M در 2 باشد")
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    # ---------- detectors ----------
    def blob_detect(img, sigmas, thresh):
        """Scale-normalised LoG extrema (bright and dark)."""
        cand = []
        resps = []
        for s in sigmas:
            b = blur(img, s)
            lap = (np.roll(b, 1, 0) + np.roll(b, -1, 0)
                   + np.roll(b, 1, 1) + np.roll(b, -1, 1)
                   - 4.0 * b)
            lap[:1, :] = lap[-1:, :] = 0
            lap[:, :1] = lap[:, -1:] = 0
            resps.append(s * s * lap)
        gx, gy = gradients(blur(img, 1.0))
        for i, s in enumerate(sigmas):
            resp = resps[i]
            for sign in (-1.0, 1.0):
                r = sign * resp
                for x, y, v in local_maxima(
                        r, thresh, border=2):
                    # scale-space extremum check
                    ok = True
                    for j in (i - 1, i + 1):
                        if 0 <= j < len(resps):
                            nb = sign * resps[j][
                                y - 1:y + 2, x - 1:x + 2]
                            if nb.size and v < nb.max():
                                ok = False
                    if ok:
                        cand.append((
                            float(x), float(y), float(v),
                            float(s),
                            float(math.atan2(gy[y, x],
                                             gx[y, x])),
                            float(-sign)))
        return cand

    def corner_detect(img, thresh_frac):
        gx, gy = gradients(img)
        ixx = blur(gx * gx, 1.0)
        iyy = blur(gy * gy, 1.0)
        ixy = blur(gx * gy, 1.0)
        det = ixx * iyy - ixy * ixy
        tr = ixx + iyy
        resp = det - 0.04 * tr * tr
        mx = float(resp.max()) if resp.size else 0.0
        if mx <= 0:
            return []
        pts = []
        for x, y, v in local_maxima(resp, thresh_frac * mx,
                                    border=2):
            pts.append((float(x), float(y), float(v), 1.0,
                        float(math.atan2(gy[y, x],
                                         gx[y, x])), 0.0))
        return pts

    def finish_points(cls, cand, ox, oy, metric_scale=1.0,
                      min_dist=4.0):
        cand = nms(cand, min_dist)
        if not cand:
            return points_struct(cls, np.zeros((0, 2)))
        loc = np.array([[p[0] + 1.0 + ox, p[1] + 1.0 + oy]
                        for p in cand])
        return points_struct(
            cls, loc,
            metric=np.array([p[2] * metric_scale
                             for p in cand]),
            scale=np.array([max(p[3], 1.6)
                            if cls in ("SURFPoints",
                                       "SIFTPoints",
                                       "KAZEPoints")
                            else p[3] for p in cand]),
            orient=np.array([p[4] for p in cand]),
            sign=np.array([p[5] for p in cand]))

    def detect_surf(it, a):
        name = "detectSURFFeatures"
        if not a:
            err(name, "detectSURFFeatures(I) می‌خواهد")
        opts = opts_of(name, a[1:], ["MetricThreshold",
                                     "NumOctaves",
                                     "NumScaleLevels",
                                     "ROI"])
        mt = float_opt(name, opts, "MetricThreshold",
                       1000.0, lo=0.0)
        noct = int_opt(name, opts, "NumOctaves", 3, 1)
        nlev = int_opt(name, opts, "NumScaleLevels", 4, 3)
        img, ox, oy = image_of(name, a[0],
                               opts.get("ROI"))
        sigmas = []
        for o in range(noct):
            for lv in range(nlev):
                sigmas.append(1.2 * (2.0 ** (o + lv / nlev)))
        # metric is |LoG| scaled by 1e4 (see D8)
        cand = blob_detect(img, sigmas, mt / 1.0e4)
        return finish_points("SURFPoints", cand, ox, oy,
                             metric_scale=1.0e4)

    def detect_sift(it, a):
        name = "detectSIFTFeatures"
        if not a:
            err(name, "detectSIFTFeatures(I) می‌خواهد")
        opts = opts_of(name, a[1:], ["ContrastThreshold",
                                     "EdgeThreshold",
                                     "NumLayersInOctave",
                                     "Sigma", "ROI"])
        ct = float_opt(name, opts, "ContrastThreshold",
                       0.0133, lo=0.0, hi=1.0)
        et = float_opt(name, opts, "EdgeThreshold", 10.0,
                       lo=1.0)
        nlayers = int_opt(name, opts, "NumLayersInOctave",
                          3, 1)
        sigma = float_opt(name, opts, "Sigma", 1.6,
                          lo=0.0, lo_open=True)
        img, ox, oy = image_of(name, a[0],
                               opts.get("ROI"))
        sigmas = [sigma * (2.0 ** (i / nlayers))
                  for i in range(3 * nlayers)]
        cand = blob_detect(img, sigmas, ct)
        # edge rejection: keep points whose Hessian
        # eigenvalue ratio is below EdgeThreshold (approx.
        # via structure tensor at the point)
        gx, gy = gradients(img)
        ixx = blur(gx * gx, 1.0)
        iyy = blur(gy * gy, 1.0)
        ixy = blur(gx * gy, 1.0)
        kept = []
        for p in cand:
            x, y = int(p[0]), int(p[1])
            tr = ixx[y, x] + iyy[y, x]
            det = ixx[y, x] * iyy[y, x] - ixy[y, x] ** 2
            if det <= 0 or tr * tr / max(det, 1e-300) \
                    < (et + 1.0) ** 2 / et:
                kept.append(p)
        return finish_points("SIFTPoints", kept, ox, oy)

    def detect_orb(it, a):
        name = "detectORBFeatures"
        if not a:
            err(name, "detectORBFeatures(I) می‌خواهد")
        opts = opts_of(name, a[1:], ["ScaleFactor",
                                     "NumLevels", "ROI"])
        sf = float_opt(name, opts, "ScaleFactor", 1.2,
                       lo=1.0, lo_open=True)
        nlev = int_opt(name, opts, "NumLevels", 8, 1)
        img, ox, oy = image_of(name, a[0],
                               opts.get("ROI"))
        cand = []
        cur = img
        for lv in range(nlev):
            if min(cur.shape) < 9:
                break
            scale = sf ** lv
            for p in corner_detect(cur, 0.01):
                cand.append((p[0] * scale, p[1] * scale,
                             p[2], scale, p[4], 0.0))
            # downsample by ScaleFactor (nearest)
            nh = int(cur.shape[0] / sf)
            nw = int(cur.shape[1] / sf)
            if nh < 9 or nw < 9:
                break
            yi = (np.arange(nh) * sf).astype(int)
            xi = (np.arange(nw) * sf).astype(int)
            cur = blur(cur, 0.8)[np.ix_(yi, xi)]
        return finish_points("ORBPoints", cand, ox, oy)

    def detect_brisk(it, a):
        name = "detectBRISKFeatures"
        if not a:
            err(name, "detectBRISKFeatures(I) می‌خواهد")
        opts = opts_of(name, a[1:], ["MinContrast",
                                     "MinQuality",
                                     "NumOctaves", "ROI"])
        mc = float_opt(name, opts, "MinContrast", 0.2,
                       lo=0.0, hi=1.0)
        mq = float_opt(name, opts, "MinQuality", 0.01,
                       lo=0.0, hi=1.0)
        noct = int_opt(name, opts, "NumOctaves", 4, 1)
        img, ox, oy = image_of(name, a[0],
                               opts.get("ROI"))
        cand = []
        cur = img
        for o in range(noct):
            if min(cur.shape) < 9:
                break
            scale = 2.0 ** o
            # FAST-like contrast: local range must exceed
            # MinContrast, Harris quality above MinQuality
            for p in corner_detect(cur, mq):
                x, y = int(p[0]), int(p[1])
                win = cur[max(0, y - 3):y + 4,
                          max(0, x - 3):x + 4]
                if float(win.max() - win.min()) >= mc:
                    cand.append((p[0] * scale,
                                 p[1] * scale, p[2],
                                 scale, p[4], 0.0))
            nh, nw = cur.shape[0] // 2, cur.shape[1] // 2
            if nh < 9 or nw < 9:
                break
            cur = blur(cur, 1.0)[::2, ::2][:nh, :nw]
        return finish_points("BRISKPoints", cand, ox, oy)

    def detect_kaze(it, a):
        name = "detectKAZEFeatures"
        if not a:
            err(name, "detectKAZEFeatures(I) می‌خواهد")
        opts = opts_of(name, a[1:], ["Diffusion",
                                     "Threshold",
                                     "NumOctaves",
                                     "NumScaleLevels",
                                     "ROI"])
        if "Diffusion" in opts:
            text_arg(name, opts["Diffusion"], "Diffusion",
                     ["region", "sharpedge", "edge"])
        th = float_opt(name, opts, "Threshold", 0.01,
                       lo=0.0)
        noct = int_opt(name, opts, "NumOctaves", 3, 1)
        nlev = int_opt(name, opts, "NumScaleLevels", 4, 1)
        img, ox, oy = image_of(name, a[0],
                               opts.get("ROI"))
        sigmas = [1.6 * (2.0 ** (o + lv / nlev))
                  for o in range(noct)
                  for lv in range(nlev)]
        cand = blob_detect(img, sigmas, th)
        return finish_points("KAZEPoints", cand, ox, oy)

    def components(mask):
        h, w = mask.shape
        seen = np.zeros_like(mask, dtype=bool)
        comps = []
        for y in range(h):
            for x in range(w):
                if not mask[y, x] or seen[y, x]:
                    continue
                stack = [(y, x)]
                seen[y, x] = True
                pix = []
                while stack:
                    cy, cx = stack.pop()
                    pix.append((cx, cy))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w \
                                    and mask[ny, nx] \
                                    and not seen[ny, nx]:
                                seen[ny, nx] = True
                                stack.append((ny, nx))
                comps.append(pix)
        return comps

    def mser_struct(regions, ox=0.0, oy=0.0):
        # regions: list of pixel lists (x,y) zero-based
        n = len(regions)
        loc = np.zeros((n, 2))
        axes = np.zeros((n, 2))
        orient = np.zeros((n, 1))
        for i, pix in enumerate(regions):
            p = np.array(pix, dtype=float)
            c = p.mean(axis=0)
            loc[i] = [c[0] + 1.0 + ox, c[1] + 1.0 + oy]
            if len(pix) > 2:
                cov = np.cov((p - c).T)
                vals, vecs = np.linalg.eigh(cov)
                vals = np.maximum(vals, 0.0)
                axes[i] = [2.0 * math.sqrt(vals[1]),
                           2.0 * math.sqrt(vals[0])]
                orient[i, 0] = math.atan2(vecs[1, 1],
                                          vecs[0, 1])
            else:
                axes[i] = [1.0, 1.0]
        return struct_of([
            ("Location", loc),
            ("Count", np.array([[float(n)]])),
            ("Axes", axes),
            ("Orientation", orient),
            ("PixelList566", regions),
            (CLS, "MSERRegions"),
        ])

    def mser_regions_ctor(it, a):
        name = "MSERRegions"
        if not a:
            return mser_struct([])
        # MSERRegions(pixelList) with a cell of Mx2 lists
        v = a[0]
        if isinstance(v, CellArray):
            regions = []
            for cell in v.flat_column_major():
                p = arr_of(name, cell, "pixelList")
                if p.size and p.shape[1] != 2:
                    err(name, "pixelList هر خانه M در 2 باشد")
                regions.append([(float(r[0]) - 1.0,
                                 float(r[1]) - 1.0)
                                for r in p])
            return mser_struct(regions)
        err(name, "MSERRegions(pixelList) می‌خواهد")

    def detect_mser(it, a):
        name = "detectMSERFeatures"
        if not a:
            err(name, "detectMSERFeatures(I) می‌خواهد")
        opts = opts_of(name, a[1:], ["ThresholdDelta",
                                     "RegionAreaRange",
                                     "MaxAreaVariation",
                                     "ROI"])
        td = float_opt(name, opts, "ThresholdDelta", 2.0,
                       lo=0.0, lo_open=True, hi=100.0)
        if "RegionAreaRange" in opts:
            rr = vec_of(name, opts["RegionAreaRange"],
                        "RegionAreaRange", 2)
            if rr[0] < 1 or rr[1] < rr[0]:
                err(name, "RegionAreaRange به صورت "
                    "[minArea maxArea] باشد")
        else:
            rr = np.array([30.0, 14000.0])
        mav = float_opt(name, opts, "MaxAreaVariation",
                        0.25, lo=0.0, lo_open=True)
        img, ox, oy = image_of(name, a[0],
                               opts.get("ROI"))
        lo_i, hi_i = float(img.min()), float(img.max())
        if hi_i <= lo_i:
            return multi_out(it, [mser_struct([]),
                                  struct_of([
                                      ("Connectivity",
                                       np.array([[8.0]])),
                                      ("ImageSize",
                                       np.array(
                                           [[float(
                                               img.shape[0]),
                                             float(
                                                 img.shape[1])
                                             ]])),
                                      ("NumObjects",
                                       np.array([[0.0]])),
                                      (CLS, "cc566")])])
        # stability across threshold steps of ThresholdDelta
        # percent of the intensity range, both polarities
        step = td / 100.0 * (hi_i - lo_i)
        levels = np.arange(lo_i + step, hi_i, step) \
            if step > 0 else np.array([])
        if levels.size == 0:
            levels = np.array([(lo_i + hi_i) / 2.0])
        found = []
        for polarity in (1, -1):
            prev = {}
            for t in levels:
                mask = img > t if polarity > 0 \
                    else img < t
                for pix in components(mask):
                    area = len(pix)
                    if not (rr[0] <= area <= rr[1]):
                        continue
                    if area >= 0.95 * img.size:
                        continue
                    p = np.array(pix, dtype=float)
                    c = tuple(np.round(p.mean(axis=0), 0))
                    key = (polarity, c)
                    old = prev.get(key)
                    if old is not None:
                        var = abs(area - old) / max(old, 1)
                        if var <= mav:
                            found.append(pix)
                    prev[key] = area
        # deduplicate near-identical centroids
        uniq = []
        for pix in sorted(found, key=len, reverse=True):
            c = np.array(pix, dtype=float).mean(axis=0)
            if all(np.hypot(*(c - np.array(q, dtype=float)
                               .mean(axis=0))) > 3.0
                   for q in uniq):
                uniq.append(pix)
        regions = mser_struct(uniq, ox, oy)
        cc = struct_of([
            ("Connectivity", np.array([[8.0]])),
            ("ImageSize", np.array([[float(img.shape[0]),
                                     float(img.shape[1])]])),
            ("NumObjects", np.array([[float(len(uniq))]])),
            (CLS, "cc566"),
        ])
        return multi_out(it, [regions, cc])

    # ---------- camera intrinsics / parameters ----------
    def intrinsics_pairs(f, pp, imsize, rad, tan, skew):
        fx, fy = float(f[0]), float(f[1])
        cx, cy = float(pp[0]), float(pp[1])
        K = np.array([[fx, skew, cx],
                      [0.0, fy, cy],
                      [0.0, 0.0, 1.0]])
        return [
            ("FocalLength", np.array([[fx, fy]])),
            ("PrincipalPoint", np.array([[cx, cy]])),
            ("ImageSize", np.array([[float(imsize[0]),
                                     float(imsize[1])]])),
            ("RadialDistortion",
             np.asarray(rad, dtype=float).reshape(1, -1)),
            ("TangentialDistortion",
             np.asarray(tan, dtype=float).reshape(1, 2)),
            ("Skew", np.array([[float(skew)]])),
            ("K", K),
            ("IntrinsicMatrix", K.T.copy()),
            (CLS, "cameraIntrinsics"),
        ]

    def check_distortion(name, rad, tan):
        if rad.size not in (2, 3, 6):
            err(name, "RadialDistortion بردار 2 یا 3 یا "
                "6تایی باشد")
        if tan.size != 2:
            err(name, "TangentialDistortion بردار 2تایی "
                "باشد")

    def camera_intrinsics(it, a):
        name = "cameraIntrinsics"
        if len(a) < 3:
            err(name, "cameraIntrinsics(focalLength,"
                "principalPoint,imageSize) می‌خواهد")
        f = vec_of(name, a[0], "focalLength", 2)
        pp = vec_of(name, a[1], "principalPoint", 2)
        imsize = vec_of(name, a[2], "imageSize", 2)
        if np.any(f <= 0):
            err(name, "focalLength مثبت باشد")
        if np.any(imsize <= 0) or \
                np.any(imsize != np.round(imsize)):
            err(name, "imageSize دو عدد صحیح مثبت باشد")
        opts = opts_of(name, a[3:], ["RadialDistortion",
                                     "TangentialDistortion",
                                     "Skew"])
        rad = vec_of(name, opts["RadialDistortion"],
                     "RadialDistortion") \
            if "RadialDistortion" in opts \
            else np.zeros(2)
        tan = vec_of(name, opts["TangentialDistortion"],
                     "TangentialDistortion") \
            if "TangentialDistortion" in opts \
            else np.zeros(2)
        check_distortion(name, rad, tan)
        skew = float_opt(name, opts, "Skew", 0.0)
        return struct_of(intrinsics_pairs(
            f, pp, imsize, rad, tan, skew))

    def intrinsics_dict(name, v):
        """Extract (f, pp, imsize, rad, tan, skew, K)."""
        f = fields_of(v)
        if f is not None and f.get(CLS) in (
                "cameraIntrinsics", "cameraParameters"):
            src = f
            if f.get(CLS) == "cameraParameters" and \
                    isinstance(f.get("Intrinsics"),
                               StructArray):
                src = f["Intrinsics"].data[0][0]
            fl = np.asarray(src["FocalLength"],
                            dtype=float).ravel()
            pp = np.asarray(src["PrincipalPoint"],
                            dtype=float).ravel()
            imsize = np.asarray(src["ImageSize"],
                                dtype=float).ravel()
            rad = np.asarray(src["RadialDistortion"],
                             dtype=float).ravel()
            tan = np.asarray(src["TangentialDistortion"],
                             dtype=float).ravel()
            skew = float(np.asarray(src["Skew"],
                                    dtype=float).ravel()[0])
            K = np.asarray(src["K"], dtype=float)
            return fl, pp, imsize, rad, tan, skew, K
        err(name, "cameraIntrinsics یا cameraParameters "
            "باشد")

    def camera_parameters(it, a):
        name = "cameraParameters"
        opts = opts_of(name, a, [
            "IntrinsicMatrix", "K", "Intrinsics",
            "FocalLength", "PrincipalPoint", "ImageSize",
            "RadialDistortion", "TangentialDistortion",
            "Skew", "RotationMatrices",
            "TranslationVectors", "WorldPoints",
            "WorldUnits", "EstimateSkew",
            "NumRadialDistortionCoefficients",
            "EstimateTangentialDistortion"])
        f = np.zeros(2)
        pp = np.zeros(2)
        imsize = np.zeros(2)
        rad = np.zeros(2)
        tan = np.zeros(2)
        skew = 0.0
        if "Intrinsics" in opts:
            f, pp, imsize, rad, tan, skew, _ = \
                intrinsics_dict(name, opts["Intrinsics"])
        if "K" in opts:
            K = arr_of(name, opts["K"], "K")
            if K.shape != (3, 3):
                err(name, "K ماتریس 3 در 3 باشد")
            f = np.array([K[0, 0], K[1, 1]])
            pp = np.array([K[0, 2], K[1, 2]])
            skew = float(K[0, 1])
        if "IntrinsicMatrix" in opts:
            im = arr_of(name, opts["IntrinsicMatrix"],
                        "IntrinsicMatrix")
            if im.shape != (3, 3):
                err(name, "IntrinsicMatrix ماتریس 3 در 3 "
                    "باشد")
            K = im.T
            f = np.array([K[0, 0], K[1, 1]])
            pp = np.array([K[0, 2], K[1, 2]])
            skew = float(K[0, 1])
        if "FocalLength" in opts:
            f = vec_of(name, opts["FocalLength"],
                       "FocalLength", 2)
        if "PrincipalPoint" in opts:
            pp = vec_of(name, opts["PrincipalPoint"],
                        "PrincipalPoint", 2)
        if "ImageSize" in opts:
            imsize = vec_of(name, opts["ImageSize"],
                            "ImageSize", 2)
            if np.any(imsize < 0):
                err(name, "ImageSize نامنفی باشد")
        if "RadialDistortion" in opts:
            rad = vec_of(name, opts["RadialDistortion"],
                         "RadialDistortion")
        if "TangentialDistortion" in opts:
            tan = vec_of(name, opts["TangentialDistortion"],
                         "TangentialDistortion")
        check_distortion(name, rad, tan)
        if "Skew" in opts:
            skew = float_opt(name, opts, "Skew", 0.0)
        nrad = int_opt(name, opts,
                       "NumRadialDistortionCoefficients",
                       int(rad.size), 2)
        if nrad not in (2, 3, 6):
            err(name, "NumRadialDistortionCoefficients "
                "یکی از 2 و 3 و 6 باشد")
        est_skew = logical_of(name, opts["EstimateSkew"],
                              "EstimateSkew") \
            if "EstimateSkew" in opts else False
        est_tan = logical_of(
            name, opts["EstimateTangentialDistortion"],
            "EstimateTangentialDistortion") \
            if "EstimateTangentialDistortion" in opts \
            else False
        world_units = text_arg(name, opts["WorldUnits"],
                               "WorldUnits") \
            if "WorldUnits" in opts else "mm"
        rot = arr_of(name, opts["RotationMatrices"],
                     "RotationMatrices") \
            if "RotationMatrices" in opts \
            else np.zeros((0, 3))
        trans = arr_of(name, opts["TranslationVectors"],
                       "TranslationVectors") \
            if "TranslationVectors" in opts \
            else np.zeros((0, 3))
        if trans.size and trans.shape[1] != 3:
            err(name, "TranslationVectors ماتریس M در 3 "
                "باشد")
        wp = arr_of(name, opts["WorldPoints"],
                    "WorldPoints") \
            if "WorldPoints" in opts else np.zeros((0, 2))
        pairs = intrinsics_pairs(f, pp, imsize, rad, tan,
                                 skew)
        intr = struct_of(pairs)
        d = dict(pairs)
        return struct_of([
            ("Intrinsics", intr),
            ("FocalLength", d["FocalLength"]),
            ("PrincipalPoint", d["PrincipalPoint"]),
            ("ImageSize", d["ImageSize"]),
            ("RadialDistortion", d["RadialDistortion"]),
            ("TangentialDistortion",
             d["TangentialDistortion"]),
            ("Skew", d["Skew"]),
            ("K", d["K"]),
            ("IntrinsicMatrix", d["IntrinsicMatrix"]),
            ("RotationMatrices", rot),
            ("TranslationVectors", trans),
            ("WorldPoints", wp),
            ("WorldUnits", world_units),
            ("EstimateSkew",
             np.array([[est_skew]])),
            ("NumRadialDistortionCoefficients",
             np.array([[float(nrad)]])),
            ("EstimateTangentialDistortion",
             np.array([[est_tan]])),
            ("MeanReprojectionError",
             np.array([[float("nan")]])),
            (CLS, "cameraParameters"),
        ])

    def intrinsics_fn(it, a):
        name = "intrinsics"
        if not a:
            err(name, "intrinsics(cameraParams) می‌خواهد")
        f, pp, imsize, rad, tan, skew, _ = \
            intrinsics_dict(name, a[0])
        if len(a) > 1:
            imsize = vec_of(name, a[1], "imageSize", 2)
            if np.any(imsize <= 0):
                err(name, "imageSize مثبت باشد")
        if len(a) > 2:
            err(name, "intrinsics حداکثر دو ورودی می‌خواهد")
        return struct_of(intrinsics_pairs(
            f, pp, imsize, rad, tan, skew))

    # ---------- distortion ----------
    def distort_norm(xy, rad, tan):
        x, y = xy[:, 0], xy[:, 1]
        r2 = x * x + y * y
        if rad.size == 2:
            factor = 1.0 + rad[0] * r2 + rad[1] * r2 ** 2
        elif rad.size == 3:
            factor = 1.0 + rad[0] * r2 + rad[1] * r2 ** 2 \
                + rad[2] * r2 ** 3
        else:
            factor = (1.0 + rad[0] * r2 + rad[1] * r2 ** 2
                      + rad[2] * r2 ** 3) / \
                     (1.0 + rad[3] * r2 + rad[4] * r2 ** 2
                      + rad[5] * r2 ** 3)
        p1, p2 = tan[0], tan[1]
        xd = x * factor + 2.0 * p1 * x * y \
            + p2 * (r2 + 2.0 * x * x)
        yd = y * factor + p1 * (r2 + 2.0 * y * y) \
            + 2.0 * p2 * x * y
        return np.column_stack([xd, yd])

    def undistort_norm(xyd, rad, tan):
        xy = xyd.copy()
        for _ in range(100):
            x, y = xy[:, 0], xy[:, 1]
            r2 = x * x + y * y
            if rad.size == 2:
                factor = 1.0 + rad[0] * r2 \
                    + rad[1] * r2 ** 2
            elif rad.size == 3:
                factor = 1.0 + rad[0] * r2 \
                    + rad[1] * r2 ** 2 + rad[2] * r2 ** 3
            else:
                factor = (1.0 + rad[0] * r2
                          + rad[1] * r2 ** 2
                          + rad[2] * r2 ** 3) / \
                         (1.0 + rad[3] * r2
                          + rad[4] * r2 ** 2
                          + rad[5] * r2 ** 3)
            p1, p2 = tan[0], tan[1]
            tx = 2.0 * p1 * x * y + p2 * (r2 + 2.0 * x * x)
            ty = p1 * (r2 + 2.0 * y * y) + 2.0 * p2 * x * y
            new = np.column_stack([(xyd[:, 0] - tx) / factor,
                                   (xyd[:, 1] - ty) / factor])
            if np.max(np.abs(new - xy)) < 1e-14:
                xy = new
                break
            xy = new
        return xy

    def undistort_points(it, a):
        name = "undistortPoints"
        if len(a) != 2:
            err(name, "undistortPoints(points,intrinsics) "
                "می‌خواهد")
        pts = location_of(name, a[0])
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[1])
        if np.any(f <= 0):
            err(name, "FocalLength مثبت باشد")
        if pts.shape[0] == 0:
            return np.zeros((0, 2))
        # pixel -> normalised distorted (undo K)
        yd = (pts[:, 1] - pp[1]) / f[1]
        xd = (pts[:, 0] - pp[0] - skew * yd) / f[0]
        xy = undistort_norm(np.column_stack([xd, yd]),
                            rad, tan)
        u = f[0] * xy[:, 0] + skew * xy[:, 1] + pp[0]
        v = f[1] * xy[:, 1] + pp[1]
        return np.column_stack([u, v])

    def undistort_image(it, a):
        name = "undistortImage"
        if len(a) < 2:
            err(name, "undistortImage(I,intrinsics) "
                "می‌خواهد")
        img = arr_of(name, a[0], "I")
        if img.size == 0 or not np.all(np.isfinite(img)):
            err(name, "I تصویر متناهی باشد")
        rest = list(a[2:])
        interp = "bilinear"
        if rest and text_of(rest[0]) is not None:
            interp = text_arg(name, rest[0], "interp",
                              ["bilinear", "nearest",
                               "cubic"])
            rest = rest[1:]
        opts = opts_of(name, rest, ["OutputView",
                                    "FillValues"])
        view = text_arg(name, opts["OutputView"],
                        "OutputView",
                        ["same", "full", "valid"]) \
            if "OutputView" in opts else "same"
        fill = scalar_of(name, opts["FillValues"],
                         "FillValues") \
            if "FillValues" in opts else 0.0
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[1])
        if np.any(f <= 0):
            err(name, "FocalLength مثبت باشد")
        if np.all(imsize > 0) and tuple(
                int(x) for x in imsize) != img.shape:
            err(name, "ImageSize با اندازهٔ تصویر "
                "ناسازگار است")
        h, w = img.shape
        # output canvas: principal point shift for full /
        # valid from undistorted border points
        shift = np.zeros(2)
        out_h, out_w = h, w
        if view in ("full", "valid"):
            bx = np.concatenate([
                np.arange(1, w + 1), np.arange(1, w + 1),
                np.ones(h), np.full(h, float(w))])
            by = np.concatenate([
                np.ones(w), np.full(w, float(h)),
                np.arange(1, h + 1), np.arange(1, h + 1)])
            border = np.column_stack([bx, by])
            yd = (border[:, 1] - pp[1]) / f[1]
            xd = (border[:, 0] - pp[0] - skew * yd) / f[0]
            xy = undistort_norm(
                np.column_stack([xd, yd]), rad, tan)
            ub = f[0] * xy[:, 0] + skew * xy[:, 1] + pp[0]
            vb = f[1] * xy[:, 1] + pp[1]
            if view == "full":
                x_lo, x_hi = ub.min(), ub.max()
                y_lo, y_hi = vb.min(), vb.max()
            else:
                # valid: inner extent of the border curves
                x_lo = max(ub[:w].min(), ub[w:2 * w].min(),
                           1.0)
                x_hi = min(ub.max(), float(w))
                y_lo = max(vb.min(), 1.0)
                y_hi = min(vb.max(), float(h))
                x_lo = max(1.0, min(x_lo, float(w)))
                y_lo = max(1.0, min(y_lo, float(h)))
            shift = np.array([1.0 - math.floor(x_lo),
                              1.0 - math.floor(y_lo)])
            out_w = int(math.ceil(x_hi) - math.floor(x_lo)
                        + 1)
            out_h = int(math.ceil(y_hi) - math.floor(y_lo)
                        + 1)
            out_w = max(out_w, 1)
            out_h = max(out_h, 1)
        # output pixel (undistorted) -> source (distorted)
        xs, ys = np.meshgrid(np.arange(1, out_w + 1),
                             np.arange(1, out_h + 1))
        u = xs - shift[0]
        v = ys - shift[1]
        yn = (v - pp[1]) / f[1]
        xn = (u - pp[0] - skew * yn) / f[0]
        xyd = distort_norm(
            np.column_stack([xn.ravel(), yn.ravel()]),
            rad, tan)
        su = f[0] * xyd[:, 0] + skew * xyd[:, 1] + pp[0]
        sv = f[1] * xyd[:, 1] + pp[1]
        su = su.reshape(out_h, out_w)
        sv = sv.reshape(out_h, out_w)
        out = np.full((out_h, out_w), fill)
        if interp == "nearest":
            xi = np.round(su).astype(int) - 1
            yi = np.round(sv).astype(int) - 1
            ok = (xi >= 0) & (xi < w) & (yi >= 0) \
                & (yi < h)
            out[ok] = img[yi[ok], xi[ok]]
        else:
            x0 = np.floor(su).astype(int) - 1
            y0 = np.floor(sv).astype(int) - 1
            dx = su - np.floor(su)
            dy = sv - np.floor(sv)
            out = np.zeros((out_h, out_w))
            wsum = np.zeros((out_h, out_w))
            for oy_, wy in ((0, 1 - dy), (1, dy)):
                for ox_, wx in ((0, 1 - dx), (1, dx)):
                    xi, yi = x0 + ox_, y0 + oy_
                    ok = (xi >= 0) & (xi < w) & (yi >= 0) \
                        & (yi < h)
                    weight = wx * wy
                    vals = np.where(
                        ok, img[np.clip(yi, 0, h - 1),
                                np.clip(xi, 0, w - 1)],
                        fill)
                    out += weight * vals
                    wsum += weight
            out = out / np.maximum(wsum, 1e-300)
        if cls_of(a[1]) == "cameraParameters":
            second = np.array([[shift[0], shift[1]]]) \
                if view != "same" else np.zeros((1, 2))
            # newOrigin convention: origin shift of the
            # undistorted image (see D8)
            second = np.array([[-shift[0], -shift[1]]])
            if view == "same":
                second = np.zeros((1, 2))
        else:
            second = struct_of(intrinsics_pairs(
                f, pp + shift,
                np.array([out_h, out_w], dtype=float),
                np.zeros(2), np.zeros(2), skew))
        return multi_out(it, [out, second])

    # ---------- projection geometry ----------
    def rotation_of(name, v, what="rotationMatrix"):
        R = arr_of(name, v, what)
        if R.shape != (3, 3) or not np.all(
                np.isfinite(R)):
            err(name, f"{what} ماتریس 3 در 3 باشد")
        return R

    def world_to_image(it, a):
        name = "worldToImage"
        if len(a) != 4:
            err(name, "worldToImage(intrinsics,"
                "rotationMatrix,translationVector,"
                "worldPoints) می‌خواهد")
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[0])
        Rpost = rotation_of(name, a[1])
        t = vec_of(name, a[2], "translationVector", 3)
        wp = arr_of(name, a[3], "worldPoints")
        if wp.size == 0:
            return np.zeros((0, 2))
        if wp.shape[1] == 2:
            wp = np.column_stack([wp, np.zeros(len(wp))])
        elif wp.shape[1] != 3:
            err(name, "worldPoints ماتریس M در 2 یا 3 باشد")
        if not np.all(np.isfinite(wp)):
            err(name, "worldPoints متناهی باشد")
        Rpre = Rpost.T
        Xc = wp @ Rpre.T + t
        with np.errstate(divide="ignore", invalid="ignore"):
            xn = Xc[:, 0] / Xc[:, 2]
            yn = Xc[:, 1] / Xc[:, 2]
        u = f[0] * xn + skew * yn + pp[0]
        v = f[1] * yn + pp[1]
        out = np.column_stack([u, v])
        out[Xc[:, 2] <= 0] = np.nan
        return out

    def points_to_world(it, a):
        name = "pointsToWorld"
        if len(a) != 4:
            err(name, "pointsToWorld(intrinsics,"
                "rotationMatrix,translationVector,"
                "imagePoints) می‌خواهد")
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[0])
        if np.any(f <= 0):
            err(name, "FocalLength مثبت باشد")
        Rpost = rotation_of(name, a[1])
        t = vec_of(name, a[2], "translationVector", 3)
        pts = location_of(name, a[3], "imagePoints")
        if pts.shape[0] == 0:
            return np.zeros((0, 2))
        Rpre = Rpost.T
        yn = (pts[:, 1] - pp[1]) / f[1]
        xn = (pts[:, 0] - pp[0] - skew * yn) / f[0]
        d_cam = np.column_stack([xn, yn,
                                 np.ones(len(pts))])
        d_world = d_cam @ Rpre
        C = -Rpre.T @ t
        with np.errstate(divide="ignore", invalid="ignore"):
            lam = -C[2] / d_world[:, 2]
        out = C[:2] + lam[:, None] * d_world[:, :2]
        out[~np.isfinite(lam)] = np.nan
        return out

    def normalize_pts(pts):
        c = pts.mean(axis=0)
        d = np.hypot(*(pts - c).T).mean()
        s = math.sqrt(2.0) / d if d > 0 else 1.0
        T = np.array([[s, 0, -s * c[0]],
                      [0, s, -s * c[1]],
                      [0, 0, 1.0]])
        ph = np.column_stack([pts, np.ones(len(pts))])
        return (T @ ph.T).T[:, :2], T

    def dlt_homography(src, dst):
        sn, Ts = normalize_pts(src)
        dn, Td = normalize_pts(dst)
        rows = []
        for (x, y), (u, v) in zip(sn, dn):
            rows.append([0, 0, 0, -x, -y, -1,
                         v * x, v * y, v])
            rows.append([x, y, 1, 0, 0, 0,
                         -u * x, -u * y, -u])
        _, _, vt = np.linalg.svd(np.array(rows))
        Hn = vt[-1].reshape(3, 3)
        H = np.linalg.inv(Td) @ Hn @ Ts
        return H / H[2, 2] if H[2, 2] != 0 else H

    def extrinsics_fn(it, a):
        name = "extrinsics"
        if len(a) != 3:
            err(name, "extrinsics(imagePoints,worldPoints,"
                "cameraParams) می‌خواهد")
        ip = location_of(name, a[0], "imagePoints")
        wp = arr_of(name, a[1], "worldPoints")
        if wp.size == 0 or wp.shape[1] != 2:
            err(name, "worldPoints ماتریس M در 2 باشد")
        if len(ip) != len(wp) or len(ip) < 4:
            err(name, "دست‌کم چهار جفت نقطهٔ هم‌شمار "
                "می‌خواهد")
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[2])
        if np.any(f <= 0):
            err(name, "FocalLength مثبت باشد")
        H = dlt_homography(wp, ip)
        M = np.linalg.inv(K) @ H
        scale = 1.0 / np.linalg.norm(M[:, 0])
        # sign: mean depth of world points positive
        for sgn in (1.0, -1.0):
            Ms = sgn * scale * M
            r1, r2, t = Ms[:, 0], Ms[:, 1], Ms[:, 2]
            r3 = np.cross(r1, r2)
            R0 = np.column_stack([r1, r2, r3])
            U, _, Vt = np.linalg.svd(R0)
            Rpre = U @ Vt
            if np.linalg.det(Rpre) < 0:
                Rpre = -Rpre
            depths = (np.column_stack(
                [wp, np.zeros(len(wp))]) @ Rpre.T + t)[:, 2]
            if np.mean(depths) > 0:
                break
        return multi_out(it, [Rpre.T.copy(),
                              t.reshape(1, 3)])

    def camera_projection(it, a):
        name = "cameraProjection"
        if len(a) not in (2, 3):
            err(name, "cameraProjection(intrinsics,tform) "
                "می‌خواهد")
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[0])
        if len(a) == 3:
            Rpre = rotation_of(name, a[1], "R")
            t = vec_of(name, a[2], "Translation", 3)
        else:
            tf = fields_of(a[1])
            if tf is None or "R" not in tf:
                err(name, "tform با میدان‌های R و "
                    "Translation باشد")
            Rpre = rotation_of(name, tf["R"], "R")
            t = vec_of(name, tf["Translation"],
                       "Translation", 3)
        return K @ np.column_stack([Rpre, t])

    def triangulate_fn(it, a):
        name = "triangulate"
        if len(a) != 4:
            err(name, "triangulate(matchedPoints1,"
                "matchedPoints2,camProjection1,"
                "camProjection2) می‌خواهد")
        p1 = location_of(name, a[0], "matchedPoints1")
        p2 = location_of(name, a[1], "matchedPoints2")
        if len(p1) != len(p2):
            err(name, "نقطه‌های متناظر هم‌شمار باشند")
        P1 = arr_of(name, a[2], "camProjection1")
        P2 = arr_of(name, a[3], "camProjection2")
        for P, what in ((P1, "camProjection1"),
                        (P2, "camProjection2")):
            if P.shape != (3, 4) or not np.all(
                    np.isfinite(P)):
                err(name, f"{what} ماتریس 3 در 4 باشد")
        n = len(p1)
        world = np.full((n, 3), np.nan)
        errors = np.full((n, 1), np.nan)
        valid = np.zeros((n, 1), dtype=bool)
        for i in range(n):
            rows = []
            for p, P in ((p1[i], P1), (p2[i], P2)):
                rows.append(p[0] * P[2] - P[0])
                rows.append(p[1] * P[2] - P[1])
            _, _, vt = np.linalg.svd(np.array(rows))
            X = vt[-1]
            if abs(X[3]) < 1e-300:
                continue
            X = X[:3] / X[3]
            world[i] = X
            errs = []
            ok = True
            for p, P in ((p1[i], P1), (p2[i], P2)):
                q = P @ np.append(X, 1.0)
                if q[2] <= 0:
                    ok = False
                proj = q[:2] / q[2] if q[2] != 0 \
                    else np.array([np.nan, np.nan])
                errs.append(float(np.hypot(*(proj - p))))
            errors[i, 0] = float(np.mean(errs))
            valid[i, 0] = ok and np.all(np.isfinite(X))
        return multi_out(it, [world, errors, valid])

    # ---------- fundamental / essential ----------
    def eight_point(p1, p2):
        n1, T1 = normalize_pts(p1)
        n2, T2 = normalize_pts(p2)
        rows = []
        for (x, y), (u, v) in zip(n1, n2):
            rows.append([u * x, u * y, u,
                         v * x, v * y, v, x, y, 1.0])
        _, _, vt = np.linalg.svd(np.array(rows))
        F = vt[-1].reshape(3, 3)
        U, S, Vt = np.linalg.svd(F)
        S[2] = 0.0
        F = U @ np.diag(S) @ Vt
        F = T2.T @ F @ T1
        nrm = np.linalg.norm(F)
        return F / nrm if nrm > 0 else F

    def sampson(F, p1, p2):
        ph1 = np.column_stack([p1, np.ones(len(p1))])
        ph2 = np.column_stack([p2, np.ones(len(p2))])
        Fp1 = ph1 @ F.T
        Ftp2 = ph2 @ F
        num = np.sum(ph2 * Fp1, axis=1) ** 2
        den = Fp1[:, 0] ** 2 + Fp1[:, 1] ** 2 \
            + Ftp2[:, 0] ** 2 + Ftp2[:, 1] ** 2
        with np.errstate(divide="ignore", invalid="ignore"):
            return num / den

    def estimate_fundamental(it, a):
        name = "estimateFundamentalMatrix"
        if len(a) < 2:
            err(name, "estimateFundamentalMatrix("
                "matchedPoints1,matchedPoints2) می‌خواهد")
        p1 = location_of(name, a[0], "matchedPoints1")
        p2 = location_of(name, a[1], "matchedPoints2")
        if len(p1) != len(p2):
            err(name, "نقطه‌های متناظر هم‌شمار باشند")
        opts = opts_of(name, a[2:], ["Method", "NumTrials",
                                     "DistanceThreshold",
                                     "Confidence"])
        method = text_arg(name, opts["Method"], "Method",
                          ["RANSAC", "MSAC", "LMedS",
                           "LTS"]) if "Method" in opts \
            else "RANSAC"
        ntrials = int_opt(name, opts, "NumTrials", 2000, 1)
        dth = float_opt(name, opts, "DistanceThreshold",
                        0.01, lo=0.0, lo_open=True)
        conf = float_opt(name, opts, "Confidence", 99.0,
                         lo=0.0, lo_open=True, hi=100.0,
                         hi_open=True)
        n = len(p1)
        if n < 8:
            return multi_out(it, [np.zeros((3, 3)),
                                  np.zeros((n, 1),
                                           dtype=bool),
                                  np.array([[1.0]])])
        F = eight_point(p1, p2)
        dist = sampson(F, p1, p2)
        inliers = dist <= dth
        if inliers.sum() < max(8, n // 2) and n > 8:
            rng = np.random.RandomState(0)
            best = inliers
            bestF = F
            for _ in range(min(ntrials, 500)):
                idx = rng.choice(n, 8, replace=False)
                Fc = eight_point(p1[idx], p2[idx])
                dc = sampson(Fc, p1, p2)
                inl = dc <= dth
                if inl.sum() > best.sum():
                    best, bestF = inl, Fc
            F, inliers = bestF, best
            if inliers.sum() >= 8:
                F = eight_point(p1[inliers], p2[inliers])
                inliers = sampson(F, p1, p2) <= dth
        status = 0.0 if inliers.sum() >= 8 else 2.0
        return multi_out(it, [F, inliers.reshape(n, 1),
                              np.array([[status]])])

    def estimate_essential(it, a):
        name = "estimateEssentialMatrix"
        if len(a) < 3:
            err(name, "estimateEssentialMatrix("
                "matchedPoints1,matchedPoints2,intrinsics) "
                "می‌خواهد")
        p1 = location_of(name, a[0], "matchedPoints1")
        p2 = location_of(name, a[1], "matchedPoints2")
        if len(p1) != len(p2):
            err(name, "نقطه‌های متناظر هم‌شمار باشند")
        rest = list(a[3:])
        intr2 = a[2]
        if rest and fields_of(rest[0]) is not None:
            intr2 = rest[0]
            rest = rest[1:]
        opts = opts_of(name, rest, ["MaxNumTrials",
                                    "Confidence",
                                    "MaxDistance"])
        ntrials = int_opt(name, opts, "MaxNumTrials",
                          1000, 1)
        conf = float_opt(name, opts, "Confidence", 99.0,
                         lo=0.0, lo_open=True, hi=100.0,
                         hi_open=True)
        maxd = float_opt(name, opts, "MaxDistance", 1.0,
                         lo=0.0, lo_open=True)
        _, _, _, _, _, _, K1 = intrinsics_dict(name, a[2])
        _, _, _, _, _, _, K2 = intrinsics_dict(name, intr2)
        n = len(p1)
        if n < 8:
            return multi_out(it, [np.zeros((3, 3)),
                                  np.zeros((n, 1),
                                           dtype=bool)])
        def to_norm(p, K):
            ph = np.column_stack([p, np.ones(len(p))])
            q = ph @ np.linalg.inv(K).T
            return q[:, :2] / q[:, 2:3]
        q1, q2 = to_norm(p1, K1), to_norm(p2, K2)
        E = eight_point(q1, q2)
        U, S, Vt = np.linalg.svd(E)
        if np.linalg.det(U) < 0:
            U = -U
        if np.linalg.det(Vt) < 0:
            Vt = -Vt
        E = U @ np.diag([1.0, 1.0, 0.0]) @ Vt
        F = np.linalg.inv(K2).T @ E @ np.linalg.inv(K1)
        inliers = sampson(F, p1, p2) <= maxd
        if inliers.sum() < max(8, n // 2) and n > 8:
            rng = np.random.RandomState(0)
            best, bestE = inliers, E
            for _ in range(min(ntrials, 500)):
                idx = rng.choice(n, 8, replace=False)
                Ec = eight_point(q1[idx], q2[idx])
                Uc, _, Vtc = np.linalg.svd(Ec)
                Ec = Uc @ np.diag([1.0, 1.0, 0.0]) @ Vtc
                Fc = np.linalg.inv(K2).T @ Ec \
                    @ np.linalg.inv(K1)
                inl = sampson(Fc, p1, p2) <= maxd
                if inl.sum() > best.sum():
                    best, bestE = inl, Ec
            E, inliers = bestE, best
        return multi_out(it, [E, inliers.reshape(n, 1)])

    # ---------- checkerboard ----------
    def generate_checkerboard(it, a):
        name = "generateCheckerboardPoints"
        if len(a) != 2:
            err(name, "generateCheckerboardPoints("
                "boardSize,squareSize) می‌خواهد")
        bs = vec_of(name, a[0], "boardSize", 2)
        if np.any(bs < 2) or np.any(bs != np.round(bs)):
            err(name, "boardSize دو عدد صحیح دست‌کم 2 باشد")
        sq = scalar_of(name, a[1], "squareSize")
        if not math.isfinite(sq) or sq <= 0:
            err(name, "squareSize مثبت متناهی باشد")
        xs = np.arange(int(bs[1]) - 1) * sq
        ys = np.arange(int(bs[0]) - 1) * sq
        # column-major: y varies fastest
        pts = np.array([[x, y] for x in xs for y in ys],
                       dtype=float)
        return pts

    def runs_of(line):
        runs = []
        start = 0
        for i in range(1, len(line) + 1):
            if i == len(line) or line[i] != line[start]:
                runs.append((start, i - 1, bool(line[start])))
                start = i
        return runs

    def detect_checkerboard(it, a):
        name = "detectCheckerboardPoints"
        if not a:
            err(name, "detectCheckerboardPoints(I) "
                "می‌خواهد")
        opts = opts_of(name, a[1:], ["PartialDetections",
                                     "HighDistortion"])
        for k in opts:
            logical_of(name, opts[k], k)
        img, ox, oy = image_of(name, a[0])
        fail = [np.zeros((0, 2)), np.zeros((1, 2)),
                np.array([[False]])]
        lo_i, hi_i = float(img.min()), float(img.max())
        if hi_i <= lo_i:
            return multi_out(it, fail)
        bw = img > (lo_i + hi_i) / 2.0
        h, w = bw.shape
        # central row / column runs of an axis-aligned
        # board; trim partial border runs by requiring
        # near-equal interior run lengths
        def board_axis(line):
            runs = [r for r in runs_of(line)
                    if r[1] - r[0] + 1 >= 3]
            if len(runs) < 4:
                return None
            lens = np.array([r[1] - r[0] + 1
                             for r in runs], dtype=float)
            med = np.median(lens)
            if np.max(np.abs(lens - med)) > 0.34 * med:
                return None
            bounds = [r[1] + 1 for r in runs[:-1]]
            return len(runs), bounds
        row = board_axis(bw[h // 2, :])
        col = board_axis(bw[:, w // 2])
        if row is None or col is None:
            return multi_out(it, fail)
        ncols, xbounds = row[0], row[1]
        nrows, ybounds = col[0], col[1]
        # xbounds are column boundaries, ybounds row ones
        xs = [b + 0.5 for b in xbounds]
        ys = [b + 0.5 for b in ybounds]
        pts = np.array([[x, y] for x in xs for y in ys],
                       dtype=float)
        board = np.array([[float(nrows), float(ncols)]])
        return multi_out(it, [pts, board,
                              np.array([[True]])])

    # ---------- world camera pose (PnP DLT) ----------
    def estimate_world_pose(it, a):
        name = "estimateWorldCameraPose"
        if len(a) < 3:
            err(name, "estimateWorldCameraPose(imagePoints,"
                "worldPoints,cameraParams) می‌خواهد")
        ip = location_of(name, a[0], "imagePoints")
        wp = arr_of(name, a[1], "worldPoints")
        if wp.size == 0 or wp.shape[1] != 3:
            err(name, "worldPoints ماتریس M در 3 باشد")
        if len(ip) != len(wp):
            err(name, "نقطه‌ها هم‌شمار باشند")
        opts = opts_of(name, a[3:], ["MaxNumTrials",
                                     "Confidence",
                                     "MaxReprojectionError"])
        ntrials = int_opt(name, opts, "MaxNumTrials",
                          1000, 1)
        conf = float_opt(name, opts, "Confidence", 99.0,
                         lo=0.0, lo_open=True, hi=100.0,
                         hi_open=True)
        maxerr = float_opt(name, opts,
                           "MaxReprojectionError", 1.0,
                           lo=0.0, lo_open=True)
        f, pp, imsize, rad, tan, skew, K = \
            intrinsics_dict(name, a[2])
        if np.any(f <= 0):
            err(name, "FocalLength مثبت باشد")
        n = len(ip)
        if n < 4:
            return multi_out(it, [np.eye(3),
                                  np.zeros((1, 3)),
                                  np.zeros((n, 1),
                                           dtype=bool),
                                  np.array([[1.0]])])
        # DLT for P with normalised image points
        yn = (ip[:, 1] - pp[1]) / f[1]
        xn = (ip[:, 0] - pp[0] - skew * yn) / f[0]
        rows = []
        for (x, y), X in zip(np.column_stack([xn, yn]),
                             wp):
            Xh = np.append(X, 1.0)
            rows.append(np.concatenate(
                [np.zeros(4), -Xh, y * Xh]))
            rows.append(np.concatenate(
                [Xh, np.zeros(4), -x * Xh]))
        _, _, vt = np.linalg.svd(np.array(rows))
        P = vt[-1].reshape(3, 4)
        M = P[:, :3]
        # RQ decomposition M = K0 R via QR of flipped M.T
        J = np.eye(3)[::-1]
        Q, Rq = np.linalg.qr(J @ M.T @ J)
        K0 = J @ Rq.T @ J
        Rpre = J @ Q.T @ J
        signs = np.sign(np.diag(K0))
        signs[signs == 0] = 1.0
        D = np.diag(signs)
        K0 = K0 @ D
        Rpre = D @ Rpre
        if np.linalg.det(Rpre) < 0:
            Rpre = -Rpre
            K0 = -K0
        scale = K0[2, 2]
        t = np.linalg.solve(K0, P[:, 3]) \
            if abs(scale) > 0 else np.zeros(3)
        # depths must be positive; flip P sign if needed
        depths = (wp @ Rpre.T + t)[:, 2]
        if np.mean(depths) < 0:
            # recompute with -P: R unchanged, t negated
            # through K0 sign flip
            t = -t
            depths = (wp @ Rpre.T + t)[:, 2]
        # orthonormalise
        U, _, Vt = np.linalg.svd(Rpre)
        Rpre = U @ Vt
        if np.linalg.det(Rpre) < 0:
            Rpre = -Rpre
        Xc = wp @ Rpre.T + t
        with np.errstate(divide="ignore", invalid="ignore"):
            proj = np.column_stack([
                f[0] * Xc[:, 0] / Xc[:, 2]
                + skew * Xc[:, 1] / Xc[:, 2] + pp[0],
                f[1] * Xc[:, 1] / Xc[:, 2] + pp[1]])
        errs = np.hypot(*(proj - ip).T)
        inliers = (errs <= maxerr) & (Xc[:, 2] > 0)
        status = 0.0 if inliers.sum() >= 4 else 2.0
        orientation = Rpre.T.copy()
        location = (-Rpre.T @ t).reshape(1, 3)
        return multi_out(it, [orientation, location,
                              inliers.reshape(n, 1),
                              np.array([[status]])])

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("detectSURFFeatures", detect_surf,
        "points = detectSURFFeatures(I,Name,Value)\n"
        "نقطه‌های SURF؛ MetricThreshold و NumOctaves و "
        "NumScaleLevels و ROI.\n"
        "مثال: I=zeros(64,64); I(28:36,28:36)=1; "
        "p=detectSURFFeatures(I,'MetricThreshold',100); "
        "s=p.Count")
    reg("detectSIFTFeatures", detect_sift,
        "points = detectSIFTFeatures(I,Name,Value)\n"
        "نقطه‌های SIFT؛ ContrastThreshold پیش‌فرض 0.0133 و "
        "EdgeThreshold پیش‌فرض 10 و Sigma پیش‌فرض 1.6.\n"
        "مثال: I=zeros(64,64); I(28:36,28:36)=1; "
        "p=detectSIFTFeatures(I); s=p.Count")
    reg("detectORBFeatures", detect_orb,
        "points = detectORBFeatures(I,Name,Value)\n"
        "نقطه‌های ORB؛ ScaleFactor و NumLevels و ROI.\n"
        "مثال: I=zeros(80,80); I(20:50,20:50)=1; "
        "p=detectORBFeatures(I,'ScaleFactor',1.01,"
        "'NumLevels',3); s=p.Count")
    reg("detectBRISKFeatures", detect_brisk,
        "points = detectBRISKFeatures(I,Name,Value)\n"
        "نقطه‌های BRISK؛ MinContrast و MinQuality و "
        "NumOctaves و ROI.\n"
        "مثال: I=zeros(80,80); I(20:50,20:50)=1; "
        "p=detectBRISKFeatures(I,'MinContrast',0.01); "
        "s=p.Count")
    reg("detectKAZEFeatures", detect_kaze,
        "points = detectKAZEFeatures(I,Name,Value)\n"
        "نقطه‌های KAZE؛ Threshold و NumOctaves و "
        "NumScaleLevels و Diffusion و ROI.\n"
        "مثال: I=zeros(64,64); I(28:36,28:36)=1; "
        "p=detectKAZEFeatures(I); s=p.Count")
    reg("detectMSERFeatures", detect_mser,
        "[regions,cc] = detectMSERFeatures(I,Name,Value)\n"
        "ناحیه‌های MSER؛ ThresholdDelta و RegionAreaRange "
        "و MaxAreaVariation و ROI.\n"
        "مثال: I=zeros(64,64); I(20:40,20:40)=1; "
        "r=detectMSERFeatures(I,'RegionAreaRange',"
        "[30 14000]); s=r.Count", (-1, 2))
    for cls in ("SURFPoints", "SIFTPoints", "ORBPoints",
                "BRISKPoints", "KAZEPoints",
                "cornerPoints"):
        reg(cls, make_points_ctor(cls),
            f"points = {cls}(location,Name,Value)\n"
            "شیء نقطه‌ها با Location و Count و Metric و "
            "Scale و Orientation.\n"
            f"مثال: p={cls}([10 20;30 40]); s=p.Count")
    reg("MSERRegions", mser_regions_ctor,
        "regions = MSERRegions(pixelList)\n"
        "شیء ناحیه‌های MSER با Location و Axes و "
        "Orientation و Count.\n"
        "مثال: r=MSERRegions(); s=r.Count")
    reg("cameraIntrinsics", camera_intrinsics,
        "intrinsics = cameraIntrinsics(focalLength,"
        "principalPoint,imageSize,Name,Value)\n"
        "پارامترهای درونی دوربین با RadialDistortion و "
        "TangentialDistortion و Skew و K.\n"
        "مثال: k=cameraIntrinsics([309.4362 344.2161],"
        "[318.9034 257.5352],[480 640]); "
        "s=k.FocalLength(1)")
    reg("cameraParameters", camera_parameters,
        "cameraParams = cameraParameters(Name,Value)\n"
        "پارامترهای دوربین با IntrinsicMatrix و "
        "RadialDistortion و ImageSize و Intrinsics.\n"
        "مثال: cp=cameraParameters('IntrinsicMatrix',"
        "[500 0 0;0 500 0;320 240 1],'ImageSize',"
        "[480 640]); s=cp.FocalLength(1)")
    reg("intrinsics", intrinsics_fn,
        "intrinsics = intrinsics(cameraParams[,imageSize])\n"
        "پارامترهای درونی از cameraParameters.\n"
        "مثال: cp=cameraParameters('FocalLength',"
        "[500 500],'PrincipalPoint',[320 240],"
        "'ImageSize',[480 640]); k=intrinsics(cp); "
        "s=k.K(1,1)")
    reg("undistortPoints", undistort_points,
        "undistortedPoints = undistortPoints(points,"
        "intrinsics)\n"
        "حذف اعوجاج شعاعی و مماسی از نقطه‌های تصویر.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640],'RadialDistortion',[-0.1 0.01]); "
        "p=undistortPoints([420 240],k); s=p(1)")
    reg("undistortImage", undistort_image,
        "[J,camIntrinsics] = undistortImage(I,intrinsics,"
        "interp,Name,Value)\n"
        "حذف اعوجاج لنز؛ OutputView پیش‌فرض same و full و "
        "valid و FillValues.\n"
        "مثال: k=cameraIntrinsics([500 500],[32 32],"
        "[64 64],'RadialDistortion',[-0.1 0]); "
        "J=undistortImage(ones(64,64),k); s=J(32,32)",
        (-1, 2))
    reg("pointsToWorld", points_to_world,
        "worldPoints = pointsToWorld(intrinsics,"
        "rotationMatrix,translationVector,imagePoints)\n"
        "نقطه‌های تصویر روی صفحهٔ X-Y جهان.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); w=pointsToWorld(k,eye(3),"
        "[0 0 10],[320 240]); s=w(1)")
    reg("worldToImage", world_to_image,
        "imagePoints = worldToImage(intrinsics,"
        "rotationMatrix,translationVector,worldPoints)\n"
        "تصویر نقطه‌های جهان در دوربین.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); p=worldToImage(k,eye(3),"
        "[0 0 10],[0 0 0]); s=p(1)")
    reg("extrinsics", extrinsics_fn,
        "[rotationMatrix,translationVector] = "
        "extrinsics(imagePoints,worldPoints,cameraParams)\n"
        "موقعیت دوربین کالیبره از نقطه‌های هم‌صفحه.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); [R,t]=extrinsics("
        "[320 240;370 240;320 290;370 290],"
        "[0 0;1 0;0 1;1 1],k); s=t(3)", (-1, 2))
    reg("cameraProjection", camera_projection,
        "camProjection = cameraProjection(intrinsics,"
        "tform)\n"
        "ماتریس تصویر دوربین K*[R Translation'] سه‌درچهار.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); P=cameraProjection(k,eye(3),"
        "[0 0 10]); s=P(1,1)")
    reg("triangulate", triangulate_fn,
        "[worldPoints,reprojectionErrors,validIndex] = "
        "triangulate(matchedPoints1,matchedPoints2,"
        "camProjection1,camProjection2)\n"
        "موقعیت سه‌بعدی نقطه‌های متناظر استریو.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); P1=cameraProjection(k,eye(3),"
        "[0 0 0]); P2=cameraProjection(k,eye(3),"
        "[-1 0 0]); w=triangulate([320 240],[270 240],"
        "P1,P2); s=w(3)", (-1, 3))
    reg("estimateFundamentalMatrix", estimate_fundamental,
        "[fMatrix,epipolarInliers,status] = "
        "estimateFundamentalMatrix(matchedPoints1,"
        "matchedPoints2,Name,Value)\n"
        "ماتریس بنیادی با Method و NumTrials و "
        "DistanceThreshold و Confidence.\n"
        "مثال: x=(1:10)'; p1=[100+10*x 100+7*x]; "
        "p2=p1+[5*ones(10,1) zeros(10,1)]; "
        "[F,inl]=estimateFundamentalMatrix(p1,p2); "
        "s=sum(double(inl))", (-1, 3))
    reg("estimateEssentialMatrix", estimate_essential,
        "[E,inliersIndex] = estimateEssentialMatrix("
        "matchedPoints1,matchedPoints2,intrinsics,"
        "Name,Value)\n"
        "ماتریس اساسی با MaxNumTrials و Confidence و "
        "MaxDistance.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); x=(1:10)'; p1=[100+10*x 100+7*x]; "
        "p2=p1+[5*ones(10,1) zeros(10,1)]; "
        "[E,inl]=estimateEssentialMatrix(p1,p2,k,"
        "'MaxNumTrials',500); s=sum(double(inl))",
        (-1, 2))
    reg("generateCheckerboardPoints",
        generate_checkerboard,
        "worldPoints = generateCheckerboardPoints("
        "boardSize,squareSize)\n"
        "گوشه‌های صفحهٔ شطرنجی؛ شمار "
        "(boardSize(1)-1)(boardSize(2)-1).\n"
        "مثال: w=generateCheckerboardPoints([8 8],10); "
        "s=size(w,1)")
    reg("detectCheckerboardPoints", detect_checkerboard,
        "[imagePoints,boardSize,imagesUsed] = "
        "detectCheckerboardPoints(I)\n"
        "گوشه‌های صفحهٔ شطرنجی در تصویر.\n"
        "مثال: I=checkerboard(10,4,4); "
        "[p,bs]=detectCheckerboardPoints(I); s=bs(1)",
        (-1, 3))
    reg("estimateWorldCameraPose", estimate_world_pose,
        "[worldOrientation,worldLocation,inliers,status]"
        " = estimateWorldCameraPose(imagePoints,"
        "worldPoints,cameraParams,Name,Value)\n"
        "ژست دوربین کالیبره در جهان با MaxNumTrials و "
        "Confidence و MaxReprojectionError.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); wp=[0 0 10;1 0 10;0 1 10;1 1 10;"
        "0 0 11;1 1 11]; ip=worldToImage(k,eye(3),"
        "[0 0 0],wp); [o,l]=estimateWorldCameraPose("
        "ip,wp,k); s=l(3)", (-1, 4))
    return S
