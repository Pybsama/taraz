# -*- coding: utf-8 -*-
"""گام ۵۶۹ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ Computer
Vision Toolbox گام ۵۶۶ (لاین ۱ سازگاری).

قراردادها پیش از ساخت از صفحه‌های رسمی MathWorks خوانده
شد: selectStrongest و selectUniform(points,N,imageSize) و
selectMetricThreshold روش‌های شیءهای نقطه‌اند؛
estimateCameraParameters(imagePoints,worldPoints) با
imagePoints به صورت M در 2 در numImages (تک‌دوربین) یا
M در 2 در numPairs در 2 (استریو) و خروجی‌های
[cameraParams,imagesUsed,estimationErrors] و گزینه‌های
ImageSize و WorldUnits و EstimateSkew و
EstimateTangentialDistortion و
NumRadialDistortionCoefficients (2 یا 3) و
InitialRadialDistortion؛ stereoParameters(
cameraParameters1,cameraParameters2,poseCamera2) با
CameraParameters1 و CameraParameters2 و PoseCamera2 و
FundamentalMatrix و EssentialMatrix؛
rectifyStereoImages(I1,I2,stereoParams) با
[J1,J2,reprojectionMatrix] و صورت camMatrix1 و
camMatrix2 و R1 و R2 و interp پیش‌فرض linear و
OutputView پیش‌فرض valid و full و FillValues؛
fisheyeIntrinsics با MappingCoefficients و
DistortionCenter و ImageSize و StretchMatrix و مدل
Scaramuzza؛ undistortFisheyeImage(I,intrinsics) با
[J,camIntrinsics] و interp و OutputView و ScaleFactor و
FillValues؛ detectCheckerboardPoints با نام فایل و
cell نام‌ها و PartialDetections پیش‌فرض true (نقطهٔ
گمشده [NaN NaN]) و HighDistortion پیش‌فرض false و
کمینهٔ صفحهٔ 4 در 4؛ triangulate با stereoParameters؛
triangulateMultiview(pointTracks,cameraPoses,intrinsics)
با reprojectionErrors میانگین و validIndex؛
bundleAdjustment(xyzPoints,pointTracks,cameraPoses,
intrinsics) با [xyzRefinedPoints,refinedPoses]؛
reconstructScene(disparityMap,reprojectionMatrix) با
خروجی M در N در 3؛ pointTrack(viewIds,points)؛
acfObjectDetector(classifier,trainingOptions) و
detect(detector,I) و trainACFObjectDetector؛
peopleDetector از R2024b آشکارساز عمیق پیش‌آموزش‌دیده
است و cascadeObjectDetector نام مستند نیست (نام سند
vision.CascadeObjectDetector است) و
estimateStereoParameters در سند جاری نیست؛
insertObjectAnnotation(I,shape,position,label) با
rectangle و circle و line؛ extractFeatures با Method
پیش‌فرض Auto و Block و SURF و SIFT و KAZE و BRISK و
ORB و FREAK و BlockSize پیش‌فرض 11 و FeatureSize.
ثبت با glob خودکار ext_*.py است و این ماژول پس از
ext_fuzz566 بار می‌شود؛ mr.py دست نخورده است.

D1 نیمه: class و isa و isobject و fieldnames و
properties و methods و disp و length و isempty برای
شیءهای CVClass566 و selectStrongest و selectUniform و
selectMetricThreshold به صورت تابعی ساخته شد؛ صورت
نقطه‌ای p.selectStrongest(1) قلاب میدان در mr.py
می‌خواهد و پین ماند.
D2 نیمه: estimateCameraParameters تک و استریو (Zhang و
پالایش LM) و stereoParameters و rectifyStereoImages
ساخته شد؛ estimateStereoParameters بی‌سند جاری رد شد.
D3 نیمه: extractFeatures روی شیءهای نقطه با توصیف‌گر
تحلیلی هر روش و validPoints هم‌کلاس و binaryFeatures
ساخته شد؛ برابری عددی توصیف‌گر با MATLAB زنده و
الگوریتم دقیق OpenCV ادعا نمی‌شود.
D4 نیمه: fisheyeIntrinsics و undistortFisheyeImage و
undistortFisheyePoints و cubic واقعی و بوم full و
valid از منحنی مرزی ساخته شد؛ قرارداد دقیق بوم و
ScaleFactor برچسب وارسی‌نشده دارد.
D5 نیمه: نام فایل و cell و صفحهٔ چرخیده و
PartialDetections با NaN ساخته شد؛ HighDistortion
واقعی و صفحهٔ پرسپکتیو شدید پین ماند.
D6 نیمه: triangulate با stereoParameters و
triangulateMultiview و bundleAdjustment و
reconstructScene و pointTrack ساخته شد؛
imageviewset و worldpointset ساخته نشد.
D7 نیمه: insertObjectAnnotation و
acfObjectDetector و trainACFObjectDetector و detect
ساخته شد؛ peopleDetector و peopleDetectorACF
پیش‌آموزش‌دیده و cascadeObjectDetector بی‌سند پین
ماند و وزن پیش‌آموزش جعل نشد.
D8 جزئی: پیش‌فرض‌های مستند وارسی‌شده در
compat569-fa.md است و مانده برچسب دارد؛ برابری عددی
با MATLAB زنده وارسی نشده است.
"""

import math
import os


def register(H):
    import copy as _copy

    import mr as _mr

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
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    least_squares = H["lazy_attr"](
        "scipy.optimize", "least_squares")

    POINT_CLS = ("SURFPoints", "SIFTPoints", "ORBPoints",
                 "BRISKPoints", "KAZEPoints",
                 "cornerPoints", "MSERRegions")
    CV_CLS = POINT_CLS + (
        "cameraIntrinsics", "cameraParameters",
        "stereoParameters", "fisheyeIntrinsics",
        "binaryFeatures", "pointTrack",
        "acfObjectDetector", "peopleDetector",
        "peopleDetectorACF", "cc566")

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

    def is_cv(v):
        return cls_of(v) in CV_CLS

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

    def nd_of(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray):
            err(name, f"{what} آرایهٔ عددی باشد")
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

    # ---------- points objects ----------
    def points_pairs(cls, loc, metric=None, scale=None,
                     orient=None, sign=None, axes=None,
                     pixel_list=None):
        loc = np.asarray(loc, dtype=float)
        loc = loc.reshape(-1, 2) if loc.size \
            else np.zeros((0, 2))
        n = len(loc)

        def col(v, default):
            if v is None:
                return np.full((n, 1), float(default))
            a = np.asarray(v, dtype=float).ravel()
            if a.size == 1:
                a = np.full(n, a[0])
            return a.reshape(n, 1)

        if cls == "MSERRegions":
            pairs = [("Location", loc),
                     ("Count", np.array([[float(n)]])),
                     ("Axes", np.asarray(
                         axes if axes is not None
                         else np.ones((n, 2)),
                         dtype=float).reshape(n, 2)),
                     ("Orientation", col(orient, 0.0))]
            if pixel_list is not None:
                pairs.append(("PixelList", pixel_list))
                pairs.append(("PixelList566", pixel_list))
            pairs.append((CLS, cls))
            return pairs
        default_scale = 1.6 if cls in (
            "SURFPoints", "SIFTPoints", "KAZEPoints") \
            else 1.0
        pairs = [("Location", loc),
                 ("Count", np.array([[float(n)]])),
                 ("Metric", col(metric, 0.0)),
                 ("Scale", col(scale, default_scale)),
                 ("Orientation", col(orient, 0.0))]
        if cls == "SURFPoints":
            pairs.append(("SignOfLaplacian",
                          col(sign, 0.0)))
        pairs.append((CLS, cls))
        return pairs

    def points_struct(cls, loc, **kw):
        return struct_of(points_pairs(cls, loc, **kw))

    def subset_points(v, idx):
        f = fields_of(v)
        cls = f[CLS]
        loc = np.asarray(f["Location"], dtype=float) \
            .reshape(-1, 2)
        idx = np.asarray(idx, dtype=int)
        if cls == "MSERRegions":
            axes = np.asarray(f["Axes"], dtype=float) \
                .reshape(-1, 2)
            orient = np.asarray(f["Orientation"],
                                dtype=float).ravel()
            pl = f.get("PixelList", f.get("PixelList566"))
            sub_pl = [pl[i] for i in idx] \
                if pl is not None else None
            return points_struct(
                cls, loc[idx], axes=axes[idx],
                orient=orient[idx], pixel_list=sub_pl)
        return points_struct(
            cls, loc[idx],
            metric=np.asarray(f["Metric"], dtype=float)
            .ravel()[idx],
            scale=np.asarray(f["Scale"], dtype=float)
            .ravel()[idx],
            orient=np.asarray(f["Orientation"],
                              dtype=float).ravel()[idx],
            sign=(np.asarray(f["SignOfLaplacian"],
                             dtype=float).ravel()[idx]
                  if "SignOfLaplacian" in f else None))

    def points_input(name, v):
        """(cls or None, location Mx2, metric or None)."""
        f = fields_of(v)
        if f is not None and f.get(CLS) in POINT_CLS:
            loc = np.asarray(f["Location"], dtype=float) \
                .reshape(-1, 2)
            metric = np.asarray(f["Metric"], dtype=float) \
                .ravel() if "Metric" in f else None
            return f[CLS], loc, metric
        a = arr_of(name, v, "points")
        if a.size == 0:
            return None, np.zeros((0, 2)), None
        if a.shape[1] != 2 or not np.all(np.isfinite(a)):
            err(name, "points شیء نقطه یا ماتریس M در 2 "
                "متناهی باشد")
        return None, a, None

    def select_strongest(it, a):
        name = "selectStrongest"
        if len(a) != 2:
            err(name, "selectStrongest(points,N) می‌خواهد")
        cls, loc, metric = points_input(name, a[0])
        if metric is None:
            err(name, "points شیء نقطه با Metric باشد")
        n = scalar_of(name, a[1], "N")
        if n != int(n) or n < 1:
            err(name, "N عدد صحیح مثبت باشد")
        order = np.argsort(-metric, kind="stable")
        idx = np.sort(order[:int(n)])
        # strongest first, as documented examples show
        idx = order[:int(n)]
        return multi_out(it, [subset_points(a[0], idx),
                              (idx + 1).reshape(-1, 1)
                              .astype(float)])

    def select_metric_threshold(it, a):
        name = "selectMetricThreshold"
        if len(a) != 2:
            err(name, "selectMetricThreshold(points,"
                "threshold) می‌خواهد")
        cls, loc, metric = points_input(name, a[0])
        if metric is None:
            err(name, "points شیء نقطه با Metric باشد")
        th = scalar_of(name, a[1], "threshold")
        idx = np.nonzero(metric >= th)[0]
        return multi_out(it, [subset_points(a[0], idx),
                              (idx + 1).reshape(-1, 1)
                              .astype(float)])

    def select_uniform(it, a):
        name = "selectUniform"
        if len(a) != 3:
            err(name, "selectUniform(points,N,imageSize) "
                "می‌خواهد")
        cls, loc, metric = points_input(name, a[0])
        n = scalar_of(name, a[1], "N")
        if n != int(n) or n < 1:
            err(name, "N عدد صحیح مثبت باشد")
        imsize = vec_of(name, a[2], "imageSize", 2)
        if np.any(imsize <= 0):
            err(name, "imageSize مثبت باشد")
        n = int(n)
        if metric is None:
            metric = np.zeros(len(loc))
        if len(loc) <= n:
            idx = np.arange(len(loc))
        else:
            # grid cells over the image, strongest per
            # cell first, then fill by metric
            side = max(1, int(math.ceil(math.sqrt(
                n * imsize[1] / max(imsize[0], 1.0)))))
            rows = max(1, int(math.ceil(n / side)))
            cx = np.clip((loc[:, 0] - 1.0) / imsize[1]
                         * side, 0, side - 1).astype(int)
            cy = np.clip((loc[:, 1] - 1.0) / imsize[0]
                         * rows, 0, rows - 1).astype(int)
            cell = cy * side + cx
            order = np.argsort(-metric, kind="stable")
            chosen, seen = [], set()
            for i in order:
                if cell[i] not in seen:
                    seen.add(cell[i])
                    chosen.append(i)
                if len(chosen) >= n:
                    break
            if len(chosen) < n:
                for i in order:
                    if i not in chosen:
                        chosen.append(i)
                    if len(chosen) >= n:
                        break
            idx = np.array(chosen[:n], dtype=int)
        out = subset_points(a[0], idx) if cls else loc[idx]
        return multi_out(it, [out, (idx + 1)
                              .reshape(-1, 1).astype(float)])

    # ---------- object protocol (D1) ----------
    def public_fields(f):
        return [k for k in f
                if k not in (CLS, "PixelList566")]

    METHODS = {
        "SURFPoints": ["selectStrongest", "selectUniform",
                       "selectMetricThreshold", "plot",
                       "isempty", "length", "size"],
        "SIFTPoints": ["selectStrongest", "selectUniform",
                       "selectMetricThreshold", "plot",
                       "isempty", "length", "size"],
        "ORBPoints": ["selectStrongest", "selectUniform",
                      "selectMetricThreshold", "plot",
                      "isempty", "length", "size"],
        "BRISKPoints": ["selectStrongest",
                        "selectUniform",
                        "selectMetricThreshold", "plot",
                        "isempty", "length", "size"],
        "KAZEPoints": ["selectStrongest", "selectUniform",
                       "selectMetricThreshold", "plot",
                       "isempty", "length", "size"],
        "cornerPoints": ["selectStrongest",
                         "selectUniform",
                         "selectMetricThreshold", "plot",
                         "isempty", "length", "size"],
        "MSERRegions": ["selectStrongest",
                        "selectUniform", "plot",
                        "isempty", "length", "size"],
        "cameraIntrinsics": [],
        "cameraParameters": [],
        "stereoParameters": [],
        "fisheyeIntrinsics": [],
        "binaryFeatures": ["isempty", "length", "size"],
        "pointTrack": [],
        "acfObjectDetector": ["detect", "toStruct"],
        "peopleDetector": ["detect"],
        "peopleDetectorACF": ["detect"],
    }

    def class569(it, a):
        if a and is_cv(a[0]):
            return cls_of(a[0])
        return ORIG["class"](it, a)

    def isa569(it, a):
        if len(a) == 2 and is_cv(a[0]):
            want = text_of(a[1])
            if want is None:
                err("isa", "isa(x,'class') می‌خواهد")
            return np.array([[want == cls_of(a[0])]])
        return ORIG["isa"](it, a)

    def isobject569(it, a):
        if a and is_cv(a[0]):
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def fieldnames569(it, a):
        if a and is_cv(a[0]):
            return CellArray([[x] for x in
                              public_fields(
                                  fields_of(a[0]))])
        return ORIG["fieldnames"](it, a)

    def properties569(it, a):
        if a and is_cv(a[0]):
            return fieldnames569(it, a)
        return ORIG["properties"](it, a)

    def methods569(it, a):
        if a and is_cv(a[0]):
            return CellArray([[x] for x in
                              METHODS.get(cls_of(a[0]),
                                          [])])
        return ORIG["methods"](it, a)

    def disp569(it, a):
        if a and is_cv(a[0]):
            f = fields_of(a[0])
            lines = [f"  {cls_of(a[0])} with properties:"]
            for key in public_fields(f):
                v = f[key]
                if isinstance(v, np.ndarray) \
                        and v.size == 1:
                    shown = f"{float(v.ravel()[0]):g}"
                elif isinstance(v, np.ndarray):
                    shown = (f"[{v.shape[0]}x{v.shape[1]}"
                             " double]")
                elif isinstance(v, StructArray):
                    shown = (f"[{v.nrows}x{v.ncols}"
                             " struct]")
                elif isinstance(v, str):
                    shown = f"'{v}'"
                else:
                    shown = type(v).__name__
                lines.append(f"    {key}: {shown}")
            print("\n".join(lines))
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    def length569(it, a):
        if a and is_cv(a[0]):
            f = fields_of(a[0])
            if "Count" in f:
                return np.array(
                    [[float(np.asarray(f["Count"])
                            .ravel()[0])]])
            if "NumFeatures" in f:
                return np.array(
                    [[float(np.asarray(f["NumFeatures"])
                            .ravel()[0])]])
            return np.array([[1.0]])
        return ORIG["length"](it, a)

    def isempty569(it, a):
        if a and is_cv(a[0]):
            return np.array(
                [[length569(it, a)[0, 0] == 0]])
        return ORIG["isempty"](it, a)

    def size569(it, a):
        if a and is_cv(a[0]) and len(a) == 1:
            n = length569(it, a)[0, 0]
            return np.array([[n, 1.0]])
        return ORIG["size"](it, a)

    # ---------- camera intrinsics helpers ----------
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

    def intrinsics_dict(name, v):
        f = fields_of(v)
        if f is not None and f.get(CLS) in (
                "cameraIntrinsics", "cameraParameters"):
            src = f
            if f.get(CLS) == "cameraParameters" and \
                    isinstance(f.get("Intrinsics"),
                               StructArray):
                src = f["Intrinsics"].data[0][0]
            return (
                np.asarray(src["FocalLength"],
                           dtype=float).ravel(),
                np.asarray(src["PrincipalPoint"],
                           dtype=float).ravel(),
                np.asarray(src["ImageSize"],
                           dtype=float).ravel(),
                np.asarray(src["RadialDistortion"],
                           dtype=float).ravel(),
                np.asarray(src["TangentialDistortion"],
                           dtype=float).ravel(),
                float(np.asarray(src["Skew"],
                                 dtype=float).ravel()[0]),
                np.asarray(src["K"], dtype=float))
        err(name, "cameraIntrinsics یا cameraParameters "
            "باشد")

    def camera_params_struct(f, pp, imsize, rad, tan,
                             skew, extra=None):
        pairs = intrinsics_pairs(f, pp, imsize, rad, tan,
                                 skew)
        intr = struct_of(pairs)
        d = dict(pairs)
        out = [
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
            ("RotationMatrices", np.zeros((0, 3))),
            ("TranslationVectors", np.zeros((0, 3))),
            ("WorldPoints", np.zeros((0, 2))),
            ("WorldUnits", "mm"),
            ("EstimateSkew", np.array([[False]])),
            ("NumRadialDistortionCoefficients",
             np.array([[float(len(rad))]])),
            ("EstimateTangentialDistortion",
             np.array([[False]])),
            ("MeanReprojectionError",
             np.array([[float("nan")]])),
            ("ReprojectionErrors", np.zeros((0, 2))),
            ("ReprojectedPoints", np.zeros((0, 2))),
            ("NumViews", np.array([[0.0]])),
        ]
        if extra:
            keys = [k for k, _ in out]
            for k, v in extra:
                if k in keys:
                    out[keys.index(k)] = (k, v)
                else:
                    out.append((k, v))
        out.append((CLS, "cameraParameters"))
        return struct_of(out)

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
        return np.column_stack([
            x * factor + 2.0 * p1 * x * y
            + p2 * (r2 + 2.0 * x * x),
            y * factor + p1 * (r2 + 2.0 * y * y)
            + 2.0 * p2 * x * y])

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
            new = np.column_stack(
                [(xyd[:, 0] - tx) / factor,
                 (xyd[:, 1] - ty) / factor])
            if np.max(np.abs(new - xy)) < 1e-14:
                xy = new
                break
            xy = new
        return xy

    def project_points(f, pp, skew, rad, tan, Rpre, t,
                       wp3):
        Xc = wp3 @ Rpre.T + t
        with np.errstate(divide="ignore", invalid="ignore"):
            xn = Xc[:, 0] / Xc[:, 2]
            yn = Xc[:, 1] / Xc[:, 2]
        xy = distort_norm(np.column_stack([xn, yn]),
                          rad, tan)
        return np.column_stack([
            f[0] * xy[:, 0] + skew * xy[:, 1] + pp[0],
            f[1] * xy[:, 1] + pp[1]]), Xc

    def rodrigues(rvec):
        theta = np.linalg.norm(rvec)
        if theta < 1e-14:
            return np.eye(3) + np.array([
                [0, -rvec[2], rvec[1]],
                [rvec[2], 0, -rvec[0]],
                [-rvec[1], rvec[0], 0]])
        k = rvec / theta
        Kx = np.array([[0, -k[2], k[1]],
                       [k[2], 0, -k[0]],
                       [-k[1], k[0], 0]])
        return np.eye(3) + math.sin(theta) * Kx \
            + (1 - math.cos(theta)) * (Kx @ Kx)

    def rotation_vector(R):
        cos_t = np.clip((np.trace(R) - 1) / 2, -1, 1)
        theta = math.acos(cos_t)
        if theta < 1e-12:
            return np.zeros(3)
        axis = np.array([R[2, 1] - R[1, 2],
                         R[0, 2] - R[2, 0],
                         R[1, 0] - R[0, 1]]) \
            / (2 * math.sin(theta))
        return theta * axis

    # ---------- extractFeatures (D3) ----------
    def blur(a, sigma):
        if sigma <= 0:
            return a.copy()
        rad = max(1, int(math.ceil(3.0 * sigma)))
        x = np.arange(-rad, rad + 1, dtype=float)
        k = np.exp(-0.5 * (x / sigma) ** 2)
        k = k / k.sum()
        pad = np.pad(a, ((0, 0), (rad, rad)), mode="edge")
        tmp = np.zeros_like(a)
        for i, w in enumerate(k):
            tmp += w * pad[:, i:i + a.shape[1]]
        pad = np.pad(tmp, ((rad, rad), (0, 0)), mode="edge")
        out = np.zeros_like(a)
        for i, w in enumerate(k):
            out += w * pad[i:i + a.shape[0], :]
        return out

    def sample_bilinear(img, xs, ys):
        h, w = img.shape
        x0 = np.floor(xs).astype(int)
        y0 = np.floor(ys).astype(int)
        dx, dy = xs - x0, ys - y0
        out = np.zeros_like(xs, dtype=float)
        for oy, wy in ((0, 1 - dy), (1, dy)):
            for ox, wx in ((0, 1 - dx), (1, dx)):
                xi = np.clip(x0 + ox, 0, w - 1)
                yi = np.clip(y0 + oy, 0, h - 1)
                out += wx * wy * img[yi, xi]
        return out

    def descriptor(img, x, y, scale, orient, method,
                   feature_size):
        """Analytic descriptor: gradient histogram (SIFT/
        SURF/KAZE), binary pair tests (BRISK/ORB/FREAK),
        or normalised patch (Block handled by caller)."""
        gx_img = np.gradient(blur(img, 1.0), axis=1)
        gy_img = np.gradient(blur(img, 1.0), axis=0)
        if method in ("SIFT", "SURF", "KAZE"):
            # 4x4 cells x 8 orientations = 128 (SIFT);
            # SURF/KAZE use 4x4x4=64 sign-split sums
            cells = 4
            bins = 8 if method == "SIFT" else 4
            half = 8.0 * max(scale, 1.0) / 1.6
            offs = np.linspace(-half, half, 16)
            dxg, dyg = np.meshgrid(offs, offs)
            ca, sa = math.cos(-orient), math.sin(-orient)
            rx = ca * dxg - sa * dyg
            ry = sa * dxg + ca * dyg
            xs = x - 1.0 + rx.ravel()
            ys = y - 1.0 + ry.ravel()
            gx = sample_bilinear(gx_img, xs, ys)
            gy = sample_bilinear(gy_img, xs, ys)
            # rotate gradients into the point frame
            rgx = ca * gx - sa * gy
            rgy = sa * gx + ca * gy
            mag = np.hypot(rgx, rgy)
            if method == "SIFT":
                ang = np.mod(np.arctan2(rgy, rgx),
                             2 * math.pi)
                bidx = np.minimum(
                    (ang / (2 * math.pi) * bins)
                    .astype(int), bins - 1)
                cell_x = np.minimum(
                    ((dxg.ravel() + half)
                     / (2 * half + 1e-12) * cells)
                    .astype(int), cells - 1)
                cell_y = np.minimum(
                    ((dyg.ravel() + half)
                     / (2 * half + 1e-12) * cells)
                    .astype(int), cells - 1)
                desc = np.zeros(cells * cells * bins)
                np.add.at(desc, (cell_y * cells + cell_x)
                          * bins + bidx, mag)
            else:
                desc = np.zeros(cells * cells * bins)
                cell_x = np.minimum(
                    ((dxg.ravel() + half)
                     / (2 * half + 1e-12) * cells)
                    .astype(int), cells - 1)
                cell_y = np.minimum(
                    ((dyg.ravel() + half)
                     / (2 * half + 1e-12) * cells)
                    .astype(int), cells - 1)
                base = (cell_y * cells + cell_x) * bins
                np.add.at(desc, base + 0, rgx)
                np.add.at(desc, base + 1, rgy)
                np.add.at(desc, base + 2, np.abs(rgx))
                np.add.at(desc, base + 3, np.abs(rgy))
            if feature_size == 64 and desc.size == 128:
                desc = desc.reshape(64, 2).sum(axis=1)
            nrm = np.linalg.norm(desc)
            if nrm > 0:
                desc = desc / nrm
                desc = np.minimum(desc, 0.2)
                nrm = np.linalg.norm(desc)
                if nrm > 0:
                    desc = desc / nrm
            return desc
        # binary: deterministic pair tests on a ring/grid
        # pattern rotated by orientation, scaled by scale
        rng = np.random.RandomState(
            {"BRISK": 5661, "ORB": 5662,
             "FREAK": 5663}[method])
        nbits = 512 if method == "FREAK" else 256
        if method == "ORB":
            nbits = 256
        pts1 = rng.normal(0, 6.0, (nbits, 2))
        pts2 = rng.normal(0, 6.0, (nbits, 2))
        s = max(scale, 1.0) / 1.6
        ca, sa = math.cos(orient), math.sin(orient)

        def rot(pts):
            return np.column_stack([
                x - 1.0 + s * (ca * pts[:, 0]
                               - sa * pts[:, 1]),
                y - 1.0 + s * (sa * pts[:, 0]
                               + ca * pts[:, 1])])
        p1, p2 = rot(pts1), rot(pts2)
        sm = blur(img, 1.0)
        v1 = sample_bilinear(sm, p1[:, 0], p1[:, 1])
        v2 = sample_bilinear(sm, p2[:, 0], p2[:, 1])
        bits = (v1 < v2).astype(np.uint8)
        return np.packbits(bits)

    AUTO_METHOD = {
        "SURFPoints": "SURF", "SIFTPoints": "SIFT",
        "KAZEPoints": "KAZE", "BRISKPoints": "BRISK",
        "ORBPoints": "ORB", "cornerPoints": "FREAK",
        "MSERRegions": "SURF",
    }
    BINARY_METHODS = ("BRISK", "ORB", "FREAK")

    def binary_features_struct(feats, method):
        feats = np.asarray(feats)
        if feats.size == 0:
            feats = np.zeros((0, 32), dtype=np.uint8)
        return struct_of([
            ("Features", feats.astype(float)),
            ("NumFeatures",
             np.array([[float(len(feats))]])),
            ("Method", method),
            (CLS, "binaryFeatures"),
        ])

    def binary_features_ctor(it, a):
        name = "binaryFeatures"
        if not a:
            return binary_features_struct(
                np.zeros((0, 32)), "")
        feats = arr_of(name, a[0], "features")
        if np.any(feats < 0) or np.any(feats > 255) \
                or np.any(feats != np.round(feats)):
            err(name, "features بایت‌های 0 تا 255 باشد")
        return binary_features_struct(feats, "")

    def extract_features569(it, a):
        name = "extractFeatures"
        if len(a) < 2:
            err(name, "extractFeatures(I,points) می‌خواهد")
        img = arr_of(name, a[0], "I")
        if img.size == 0 or not np.all(np.isfinite(img)):
            err(name, "I تصویر متناهی باشد")
        opts = opts_of(name, a[2:], ["Method",
                                     "BlockSize",
                                     "FeatureSize", "ROI"])
        method = text_arg(
            name, opts["Method"], "Method",
            ["Auto", "Block", "SURF", "SIFT", "KAZE",
             "BRISK", "ORB", "FREAK"]) \
            if "Method" in opts else "Auto"
        block = int_opt(name, opts, "BlockSize", 11, 1)
        if block % 2 == 0:
            err(name, "BlockSize فرد باشد")
        fsize = int_opt(name, opts, "FeatureSize", 64, 1)
        if fsize not in (64, 128):
            err(name, "FeatureSize یکی از 64 و 128 باشد")
        cls, loc, metric = points_input(name, a[1])
        if method == "Auto":
            method = AUTO_METHOD.get(cls, "Block")
        f = fields_of(a[1]) if cls else None
        scales = np.asarray(f["Scale"], dtype=float) \
            .ravel() if f is not None and "Scale" in f \
            else np.full(len(loc), 1.6)
        orients = np.asarray(f["Orientation"],
                             dtype=float).ravel() \
            if f is not None and "Orientation" in f \
            else np.zeros(len(loc))
        if cls == "MSERRegions" and f is not None:
            axes = np.asarray(f["Axes"], dtype=float)
            if len(axes):
                scales = np.maximum(
                    0.25 * np.sqrt(np.maximum(
                        axes[:, 0] * axes[:, 1], 0.0)
                        / 4.0), 1.6)
        h, w = img.shape
        feats, keep = [], []
        for i, (x, y) in enumerate(loc):
            margin = block // 2 if method == "Block" \
                else 2
            if x - margin < 1 or x + margin > w \
                    or y - margin < 1 or y + margin > h:
                continue
            if method == "Block":
                cx, cy = int(round(x)), int(round(y))
                half = block // 2
                patch = img[cy - half - 1:cy + half,
                            cx - half - 1:cx + half]
                vec = patch.ravel(order="F").astype(float)
                vec = vec - vec.mean()
                nrm = np.linalg.norm(vec)
                if nrm > 0:
                    vec = vec / nrm
                feats.append(vec)
            else:
                feats.append(descriptor(
                    img, x, y, float(scales[i]),
                    float(orients[i]), method, fsize))
            keep.append(i)
        keep = np.array(keep, dtype=int)
        if method in BINARY_METHODS:
            feat_arr = np.array(feats, dtype=np.uint8) \
                if feats else np.zeros((0, 32),
                                       dtype=np.uint8)
            features = binary_features_struct(feat_arr,
                                              method)
        else:
            width = block * block if method == "Block" \
                else (128 if method == "SIFT"
                      and fsize == 128 else 64)
            features = np.array(feats, dtype=float) \
                if feats else np.zeros((0, width))
        valid = subset_points(a[1], keep) if cls \
            else loc[keep].reshape(-1, 2)
        return multi_out(it, [features, valid])

    # ---------- calibration (D2) ----------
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

    def calibrate_views(name, views, world, imsize,
                        nrad, est_skew, est_tan,
                        init_rad):
        """views: list of Mx2 image points (NaN = missing).
        Returns dict with intrinsics, extrinsics, errors."""
        wp3 = np.column_stack([world,
                               np.zeros(len(world))])
        Hs, used = [], []
        for ip in views:
            ok = np.all(np.isfinite(ip), axis=1)
            if ok.sum() < 4:
                Hs.append(None)
                used.append(False)
                continue
            Hs.append(dlt_homography(world[ok], ip[ok]))
            used.append(True)
        good = [H for H in Hs if H is not None]
        if len(good) < 2:
            err(name, "دست‌کم دو نمای معتبر می‌خواهد")
        # Zhang closed form for B = K^-T K^-1
        def vij(H, i, j):
            hi, hj = H[:, i], H[:, j]
            return np.array([
                hi[0] * hj[0],
                hi[0] * hj[1] + hi[1] * hj[0],
                hi[1] * hj[1],
                hi[2] * hj[0] + hi[0] * hj[2],
                hi[2] * hj[1] + hi[1] * hj[2],
                hi[2] * hj[2]])
        rows = []
        for H in good:
            rows.append(vij(H, 0, 1))
            rows.append(vij(H, 0, 0) - vij(H, 1, 1))
        _, _, vt = np.linalg.svd(np.array(rows))
        b = vt[-1]
        if b[0] < 0:
            b = -b
        B11, B12, B22, B13, B23, B33 = b
        denom = B11 * B22 - B12 ** 2
        if B11 <= 0 or denom <= 0:
            # degenerate closed form: seed from image size
            fx = fy = float(max(imsize)) if np.any(
                imsize > 0) else 500.0
            cx = imsize[1] / 2.0 if imsize[1] > 0 else 320.0
            cy = imsize[0] / 2.0 if imsize[0] > 0 else 240.0
            skew = 0.0
        else:
            cy = (B12 * B13 - B11 * B23) / denom
            lam = B33 - (B13 ** 2 + cy * (B12 * B13
                                          - B11 * B23)) / B11
            fx = math.sqrt(abs(lam / B11))
            fy = math.sqrt(abs(lam * B11 / denom))
            skew = -B12 * fx ** 2 * fy / lam if lam else 0.0
            cx = skew * cy / fy - B13 * fx ** 2 / lam \
                if lam else imsize[1] / 2.0
        if not est_skew:
            skew = 0.0
        K0 = np.array([[fx, skew, cx], [0, fy, cy],
                       [0, 0, 1.0]])
        extr = []
        for H in Hs:
            if H is None:
                extr.append((np.eye(3), np.zeros(3)))
                continue
            M = np.linalg.inv(K0) @ H
            scale = 1.0 / np.linalg.norm(M[:, 0])
            best = None
            for sgn in (1.0, -1.0):
                Ms = sgn * scale * M
                r1, r2, t = Ms[:, 0], Ms[:, 1], Ms[:, 2]
                r3 = np.cross(r1, r2)
                R0 = np.column_stack([r1, r2, r3])
                U, _, Vt = np.linalg.svd(R0)
                R = U @ Vt
                if np.linalg.det(R) < 0:
                    R = -R
                depths = (wp3 @ R.T + t)[:, 2]
                if np.mean(depths) > 0:
                    best = (R, t)
                    break
                best = (R, t)
            extr.append(best)
        rad0 = np.zeros(nrad)
        if init_rad is not None:
            k = min(nrad, len(init_rad))
            rad0[:k] = init_rad[:k]
        # parameter vector: fx fy cx cy [skew] rad [tan]
        # then per-view rvec(3) t(3)
        head = [fx, fy, cx, cy]
        if est_skew:
            head.append(skew)
        head.extend(rad0.tolist())
        if est_tan:
            head.extend([0.0, 0.0])
        nhead = len(head)
        x0 = list(head)
        for R, t in extr:
            x0.extend(rotation_vector(R).tolist())
            x0.extend(t.tolist())
        x0 = np.array(x0, dtype=float)
        masks = [np.all(np.isfinite(ip), axis=1)
                 for ip in views]

        def unpack(x):
            i = 4
            fx_, fy_, cx_, cy_ = x[:4]
            skew_ = x[i] if est_skew else 0.0
            i += 1 if est_skew else 0
            rad_ = x[i:i + nrad]
            i += nrad
            tan_ = x[i:i + 2] if est_tan else np.zeros(2)
            return fx_, fy_, cx_, cy_, skew_, rad_, tan_

        def residuals(x):
            fx_, fy_, cx_, cy_, skew_, rad_, tan_ = \
                unpack(x)
            out = []
            for vi, ip in enumerate(views):
                if not used[vi]:
                    continue
                base = nhead + 6 * vi
                R = rodrigues(x[base:base + 3])
                t = x[base + 3:base + 6]
                proj, _ = project_points(
                    np.array([fx_, fy_]),
                    np.array([cx_, cy_]), skew_, rad_,
                    tan_, R, t, wp3[masks[vi]])
                out.append((proj - ip[masks[vi]]).ravel())
            return np.concatenate(out) if out \
                else np.zeros(1)

        sol = least_squares(residuals, x0, method="lm",
                            max_nfev=4000)
        x = sol.x
        fx_, fy_, cx_, cy_, skew_, rad_, tan_ = unpack(x)
        extr = []
        for vi in range(len(views)):
            base = nhead + 6 * vi
            extr.append((rodrigues(x[base:base + 3]),
                         x[base + 3:base + 6].copy()))
        reproj, errors = [], []
        for vi, ip in enumerate(views):
            R, t = extr[vi]
            proj, _ = project_points(
                np.array([fx_, fy_]),
                np.array([cx_, cy_]), skew_, rad_, tan_,
                R, t, wp3)
            reproj.append(proj)
            errors.append(proj - ip)
        # standard errors from the Jacobian (approx.)
        try:
            J = sol.jac
            dof = max(len(sol.fun) - len(x), 1)
            s2 = float(sol.fun @ sol.fun) / dof
            cov = np.linalg.pinv(J.T @ J) * s2
            se = np.sqrt(np.maximum(np.diag(cov), 0.0))
        except Exception:
            se = np.full(len(x), np.nan)
        return {
            "f": np.array([fx_, fy_]),
            "pp": np.array([cx_, cy_]),
            "skew": float(skew_), "rad": np.array(rad_),
            "tan": np.array(tan_), "extr": extr,
            "used": used, "reproj": reproj,
            "errors": errors, "se": se, "nhead": nhead,
            "est_skew": est_skew, "est_tan": est_tan,
        }

    def params_from_calib(cal, world, imsize, units,
                          nrad):
        errs = np.array(cal["errors"]) \
            if cal["errors"] else np.zeros((0, 0, 2))
        finite = np.isfinite(errs)
        mean_err = float(np.sqrt(np.nanmean(
            np.sum(errs ** 2, axis=2)))) \
            if errs.size and np.any(finite) else float("nan")
        rot_mats = np.zeros((3, 3, len(cal["extr"])))
        trans = np.zeros((len(cal["extr"]), 3))
        for i, (R, t) in enumerate(cal["extr"]):
            rot_mats[:, :, i] = R.T
            trans[i] = t
        extra = [
            ("RotationMatrices", rot_mats),
            ("TranslationVectors", trans),
            ("WorldPoints", world),
            ("WorldUnits", units),
            ("EstimateSkew",
             np.array([[cal["est_skew"]]])),
            ("NumRadialDistortionCoefficients",
             np.array([[float(nrad)]])),
            ("EstimateTangentialDistortion",
             np.array([[cal["est_tan"]]])),
            ("MeanReprojectionError",
             np.array([[mean_err]])),
            ("ReprojectionErrors", errs),
            ("ReprojectedPoints",
             np.array(cal["reproj"])
             if cal["reproj"] else np.zeros((0, 2))),
            ("NumViews",
             np.array([[float(sum(cal["used"]))]])),
        ]
        return camera_params_struct(
            cal["f"], cal["pp"], imsize, cal["rad"],
            cal["tan"], cal["skew"], extra), mean_err

    def estimation_errors_struct(cal):
        se = cal["se"]
        i = 4
        skew_se = se[i] if cal["est_skew"] else 0.0
        i += 1 if cal["est_skew"] else 0
        nrad = len(cal["rad"])
        rad_se = se[i:i + nrad]
        i += nrad
        tan_se = se[i:i + 2] if cal["est_tan"] \
            else np.zeros(2)
        return struct_of([
            ("FocalLengthError", se[:2].reshape(1, 2)),
            ("PrincipalPointError", se[2:4].reshape(1, 2)),
            ("SkewError", np.array([[skew_se]])),
            ("RadialDistortionError",
             np.asarray(rad_se).reshape(1, -1)),
            ("TangentialDistortionError",
             np.asarray(tan_se).reshape(1, 2)),
            (CLS, "estimationErrors566"),
        ])

    def estimate_camera_parameters(it, a):
        name = "estimateCameraParameters"
        if len(a) < 2:
            err(name, "estimateCameraParameters("
                "imagePoints,worldPoints) می‌خواهد")
        ip = nd_of(name, a[0], "imagePoints")
        world = arr_of(name, a[1], "worldPoints")
        if world.ndim != 2 or world.shape[1] != 2 \
                or len(world) <= 3:
            err(name, "worldPoints ماتریس M در 2 با M "
                "بزرگ‌تر از 3 باشد")
        opts = opts_of(name, a[2:], [
            "ImageSize", "WorldUnits", "EstimateSkew",
            "EstimateTangentialDistortion",
            "NumRadialDistortionCoefficients",
            "InitialRadialDistortion"])
        imsize = vec_of(name, opts["ImageSize"],
                        "ImageSize", 2) \
            if "ImageSize" in opts else np.zeros(2)
        units = text_arg(name, opts["WorldUnits"],
                         "WorldUnits") \
            if "WorldUnits" in opts else "mm"
        est_skew = logical_of(name, opts["EstimateSkew"],
                              "EstimateSkew") \
            if "EstimateSkew" in opts else False
        est_tan = logical_of(
            name, opts["EstimateTangentialDistortion"],
            "EstimateTangentialDistortion") \
            if "EstimateTangentialDistortion" in opts \
            else False
        nrad = int_opt(
            name, opts, "NumRadialDistortionCoefficients",
            2, 2, 3)
        init_rad = vec_of(name,
                          opts["InitialRadialDistortion"],
                          "InitialRadialDistortion") \
            if "InitialRadialDistortion" in opts else None
        if ip.ndim == 3:
            if ip.shape[1] != 2 or ip.shape[0] != len(world):
                err(name, "imagePoints به صورت M در 2 در "
                    "numImages باشد")
            if ip.shape[2] < 2:
                err(name, "numImages دست‌کم 2 باشد")
            views = [ip[:, :, i]
                     for i in range(ip.shape[2])]
            cal = calibrate_views(
                name, views, world, imsize, nrad,
                est_skew, est_tan, init_rad)
            params, _ = params_from_calib(
                cal, world, imsize, units, nrad)
            used = np.array(cal["used"], dtype=bool) \
                .reshape(-1, 1)
            return multi_out(it, [
                params, used,
                estimation_errors_struct(cal)])
        if ip.ndim == 4:
            if ip.shape[1] != 2 or ip.shape[3] != 2 \
                    or ip.shape[0] != len(world):
                err(name, "imagePoints استریو به صورت M "
                    "در 2 در numPairs در 2 باشد")
            if ip.shape[2] <= 2:
                err(name, "numPairs بزرگ‌تر از 2 باشد")
            cals = []
            for cam in range(2):
                views = [ip[:, :, i, cam]
                         for i in range(ip.shape[2])]
                cals.append(calibrate_views(
                    name, views, world, imsize, nrad,
                    est_skew, est_tan, init_rad))
            # relative pose per pair, median rotation
            rel_R, rel_t = [], []
            for i in range(ip.shape[2]):
                R1, t1 = cals[0]["extr"][i]
                R2, t2 = cals[1]["extr"][i]
                rel_R.append(R2 @ R1.T)
                rel_t.append(t2 - R2 @ R1.T @ t1)
            R_rel = rel_R[len(rel_R) // 2]
            # average rotations via quaternion-free mean
            M = np.mean(rel_R, axis=0)
            U, _, Vt = np.linalg.svd(M)
            R_rel = U @ Vt
            if np.linalg.det(R_rel) < 0:
                R_rel = -R_rel
            t_rel = np.median(rel_t, axis=0)
            cp1, _ = params_from_calib(
                cals[0], world, imsize, units, nrad)
            cp2, _ = params_from_calib(
                cals[1], world, imsize, units, nrad)
            stereo = stereo_struct(cp1, cp2, R_rel, t_rel)
            used = np.array(
                [u1 and u2 for u1, u2 in zip(
                    cals[0]["used"], cals[1]["used"])],
                dtype=bool).reshape(-1, 1)
            return multi_out(it, [
                stereo, used,
                estimation_errors_struct(cals[0])])
        err(name, "imagePoints آرایهٔ سه یا چهاربعدی باشد")

    def stereo_struct(cp1, cp2, R_rel, t_rel):
        f1 = intrinsics_dict("stereoParameters", cp1)
        f2 = intrinsics_dict("stereoParameters", cp2)
        K1, K2 = f1[6], f2[6]
        # Xc2 = R_rel Xc1 + t_rel
        E = np.array([[0, -t_rel[2], t_rel[1]],
                      [t_rel[2], 0, -t_rel[0]],
                      [-t_rel[1], t_rel[0], 0]]) @ R_rel
        F = np.linalg.inv(K2).T @ E @ np.linalg.inv(K1)
        pose = struct_of([
            ("R", R_rel),
            ("Rotation", R_rel),
            ("Translation", t_rel.reshape(1, 3)),
            ("A", np.vstack([
                np.column_stack([R_rel, t_rel]),
                [0, 0, 0, 1.0]])),
            (CLS, "rigidPose569"),
        ])
        _errs = [float(np.asarray(
            fields_of(cp)["MeanReprojectionError"])
            .ravel()[0]) for cp in (cp1, cp2)]
        _errs = [v for v in _errs if np.isfinite(v)]
        mean_err = float(np.mean(_errs)) if _errs \
            else float("nan")
        return struct_of([
            ("CameraParameters1", cp1),
            ("CameraParameters2", cp2),
            ("PoseCamera2", pose),
            ("RotationOfCamera2", R_rel),
            ("TranslationOfCamera2",
             t_rel.reshape(1, 3)),
            ("FundamentalMatrix", F),
            ("EssentialMatrix", E),
            ("MeanReprojectionError",
             np.array([[mean_err]])),
            (CLS, "stereoParameters"),
        ])

    def as_camera_params(name, v):
        f = fields_of(v)
        if f is not None and f.get(CLS) == \
                "cameraParameters":
            return v
        if f is not None and f.get(CLS) == \
                "cameraIntrinsics":
            fl, pp, imsize, rad, tan, skew, _ = \
                intrinsics_dict(name, v)
            return camera_params_struct(
                fl, pp, imsize, rad, tan, skew)
        err(name, "cameraParameters یا cameraIntrinsics "
            "باشد")

    def stereo_parameters(it, a):
        name = "stereoParameters"
        if len(a) == 3:
            cp1 = as_camera_params(name, a[0])
            cp2 = as_camera_params(name, a[1])
            pf = fields_of(a[2])
            if pf is None:
                err(name, "poseCamera2 شیء rigidtform3d "
                    "باشد")
            R = pf.get("R", pf.get("Rotation"))
            t = pf.get("Translation")
            if R is None or t is None:
                err(name, "poseCamera2 میدان R و "
                    "Translation داشته باشد")
            R = arr_of(name, R, "R")
            t = vec_of(name, t, "Translation", 3)
            if R.shape != (3, 3):
                err(name, "R ماتریس 3 در 3 باشد")
            return stereo_struct(cp1, cp2, R, t)
        if len(a) == 4:
            # legacy form (cp1, cp2, rotation, translation)
            cp1 = as_camera_params(name, a[0])
            cp2 = as_camera_params(name, a[1])
            R = arr_of(name, a[2], "rotation")
            t = vec_of(name, a[3], "translation", 3)
            if R.shape != (3, 3):
                err(name, "rotation ماتریس 3 در 3 باشد")
            return stereo_struct(cp1, cp2, R, t)
        err(name, "stereoParameters(cameraParameters1,"
            "cameraParameters2,poseCamera2) می‌خواهد")

    # ---------- image warp / undistort (D4) ----------
    def warp_image(img, su, sv, interp, fill):
        """Sample img at 1-based (su,sv) grids."""
        h, w = img.shape
        if interp == "nearest":
            xi = np.round(su).astype(int) - 1
            yi = np.round(sv).astype(int) - 1
            ok = (xi >= 0) & (xi < w) & (yi >= 0) \
                & (yi < h)
            out = np.full(su.shape, fill)
            out[ok] = img[yi[ok], xi[ok]]
            return out
        if interp in ("bilinear", "linear"):
            x0 = np.floor(su).astype(int) - 1
            y0 = np.floor(sv).astype(int) - 1
            dx, dy = su - np.floor(su), sv - np.floor(sv)
            out = np.zeros(su.shape)
            for oy, wy in ((0, 1 - dy), (1, dy)):
                for ox, wx in ((0, 1 - dx), (1, dx)):
                    xi, yi = x0 + ox, y0 + oy
                    ok = (xi >= 0) & (xi < w) & (yi >= 0) \
                        & (yi < h)
                    vals = np.where(
                        ok, img[np.clip(yi, 0, h - 1),
                                np.clip(xi, 0, w - 1)],
                        fill)
                    out += wx * wy * vals
            return out
        # cubic Catmull-Rom, separable
        def weights(t):
            t2, t3 = t * t, t * t * t
            return [(-0.5 * t3 + t2 - 0.5 * t),
                    (1.5 * t3 - 2.5 * t2 + 1.0),
                    (-1.5 * t3 + 2.0 * t2 + 0.5 * t),
                    (0.5 * t3 - 0.5 * t2)]
        x0 = np.floor(su).astype(int) - 1
        y0 = np.floor(sv).astype(int) - 1
        wx = weights(su - np.floor(su))
        wy = weights(sv - np.floor(sv))
        out = np.zeros(su.shape)
        for j in range(4):
            for i in range(4):
                xi, yi = x0 + i - 1, y0 + j - 1
                ok = (xi >= 0) & (xi < w) & (yi >= 0) \
                    & (yi < h)
                vals = np.where(
                    ok, img[np.clip(yi, 0, h - 1),
                            np.clip(xi, 0, w - 1)], fill)
                out += wy[j] * wx[i] * vals
        return out

    def undistort_image569(it, a):
        name = "undistortImage"
        if len(a) < 2:
            err(name, "undistortImage(I,intrinsics) "
                "می‌خواهد")
        img = arr_of(name, a[0], "I")
        if img.size == 0 or not np.all(np.isfinite(img)):
            err(name, "I تصویر متناهی باشد")
        rest = list(a[2:])
        interp = "bilinear"
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).lower() in (
                    "bilinear", "nearest", "cubic",
                    "linear"):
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
        shift = np.zeros(2)
        out_h, out_w = h, w
        if view in ("full", "valid"):
            bx = np.concatenate([
                np.arange(1, w + 1), np.arange(1, w + 1),
                np.ones(h), np.full(h, float(w))])
            by = np.concatenate([
                np.ones(w), np.full(w, float(h)),
                np.arange(1, h + 1), np.arange(1, h + 1)])
            yd = (by - pp[1]) / f[1]
            xd = (bx - pp[0] - skew * yd) / f[0]
            xy = undistort_norm(
                np.column_stack([xd, yd]), rad, tan)
            ub = f[0] * xy[:, 0] + skew * xy[:, 1] + pp[0]
            vb = f[1] * xy[:, 1] + pp[1]
            if view == "full":
                x_lo, x_hi = ub.min(), ub.max()
                y_lo, y_hi = vb.min(), vb.max()
            else:
                # largest axis rectangle inside the
                # undistorted border curves: inner extent
                # from each side's curve
                top, bot = ub[:w], ub[w:2 * w]
                left_v, right_v = vb[2 * w:2 * w + h], \
                    vb[2 * w + h:]
                x_lo = max(ub[2 * w:2 * w + h].max(), 1.0)
                x_hi = min(ub[2 * w + h:].min(),
                           float(w))
                y_lo = max(vb[:w].max(), 1.0)
                y_hi = min(vb[w:2 * w].min(), float(h))
                if x_hi <= x_lo:
                    x_lo, x_hi = 1.0, float(w)
                if y_hi <= y_lo:
                    y_lo, y_hi = 1.0, float(h)
            shift = np.array([1.0 - math.floor(x_lo),
                              1.0 - math.floor(y_lo)])
            out_w = max(int(math.ceil(x_hi)
                            - math.floor(x_lo) + 1), 1)
            out_h = max(int(math.ceil(y_hi)
                            - math.floor(y_lo) + 1), 1)
        xs, ys = np.meshgrid(np.arange(1, out_w + 1),
                             np.arange(1, out_h + 1))
        u, v = xs - shift[0], ys - shift[1]
        yn = (v - pp[1]) / f[1]
        xn = (u - pp[0] - skew * yn) / f[0]
        xyd = distort_norm(
            np.column_stack([xn.ravel(), yn.ravel()]),
            rad, tan)
        su = (f[0] * xyd[:, 0] + skew * xyd[:, 1]
              + pp[0]).reshape(out_h, out_w)
        sv = (f[1] * xyd[:, 1] + pp[1]) \
            .reshape(out_h, out_w)
        out = warp_image(img, su, sv, interp, fill)
        if cls_of(a[1]) == "cameraParameters":
            second = np.array([[-shift[0], -shift[1]]]) \
                if view != "same" else np.zeros((1, 2))
        else:
            second = struct_of(intrinsics_pairs(
                f, pp + shift,
                np.array([out_h, out_w], dtype=float),
                np.zeros(2), np.zeros(2), skew))
        return multi_out(it, [out, second])

    # ---------- fisheye (D4) ----------
    def fisheye_intrinsics(it, a):
        name = "fisheyeIntrinsics"
        if len(a) < 3:
            err(name, "fisheyeIntrinsics("
                "mappingCoefficients,distortionCenter,"
                "imageSize) می‌خواهد")
        coeffs = vec_of(name, a[0], "mappingCoefficients")
        if coeffs.size not in (4, 5):
            err(name, "mappingCoefficients بردار 4 یا "
                "5تایی باشد")
        center = vec_of(name, a[1], "distortionCenter", 2)
        imsize = vec_of(name, a[2], "imageSize", 2)
        if np.any(imsize <= 0):
            err(name, "imageSize مثبت باشد")
        opts = opts_of(name, a[3:], ["StretchMatrix"])
        stretch = arr_of(name, opts["StretchMatrix"],
                         "StretchMatrix") \
            if "StretchMatrix" in opts else np.eye(2)
        if stretch.shape != (2, 2):
            err(name, "StretchMatrix ماتریس 2 در 2 باشد")
        return struct_of([
            ("MappingCoefficients",
             coeffs.reshape(1, -1)),
            ("DistortionCenter", center.reshape(1, 2)),
            ("ImageSize", imsize.reshape(1, 2)),
            ("StretchMatrix", stretch),
            (CLS, "fisheyeIntrinsics"),
        ])

    def fisheye_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "fisheyeIntrinsics":
            # cameraParameters with fisheye intrinsics
            if f is not None and isinstance(
                    f.get("Intrinsics"), StructArray):
                return fisheye_of(name, f["Intrinsics"])
            err(name, "fisheyeIntrinsics باشد")
        return (np.asarray(f["MappingCoefficients"],
                           dtype=float).ravel(),
                np.asarray(f["DistortionCenter"],
                           dtype=float).ravel(),
                np.asarray(f["ImageSize"],
                           dtype=float).ravel(),
                np.asarray(f["StretchMatrix"],
                           dtype=float))

    def fisheye_rays(coeffs, center, stretch, pts):
        """Scaramuzza model: ray = [x, y, f(rho)] with
        f(rho) = a0 + a1 rho + ... (a1 usually 0)."""
        d = (pts - center) @ np.linalg.inv(stretch).T
        rho = np.hypot(d[:, 0], d[:, 1])
        z = np.zeros_like(rho)
        for i, c in enumerate(coeffs):
            z = z + c * rho ** i
        rays = np.column_stack([d, z])
        nrm = np.linalg.norm(rays, axis=1, keepdims=True)
        return rays / np.maximum(nrm, 1e-300)

    def undistort_fisheye_points(it, a):
        name = "undistortFisheyePoints"
        if len(a) < 2:
            err(name, "undistortFisheyePoints(points,"
                "intrinsics) می‌خواهد")
        pts = arr_of(name, a[0], "points")
        if pts.size and pts.shape[1] != 2:
            err(name, "points ماتریس M در 2 باشد")
        coeffs, center, imsize, stretch = fisheye_of(
            name, a[1])
        opts = opts_of(name, a[2:], ["ScaleFactor"])
        scale = float_opt(name, opts, "ScaleFactor", 1.0,
                          lo=0.0, lo_open=True)
        focal = abs(coeffs[0]) * scale
        if focal <= 0:
            err(name, "MappingCoefficients(1) ناصفر باشد")
        rays = fisheye_rays(coeffs, center, stretch, pts)
        with np.errstate(divide="ignore", invalid="ignore"):
            u = focal * rays[:, 0] / rays[:, 2] + center[0]
            v = focal * rays[:, 1] / rays[:, 2] + center[1]
        out = np.column_stack([u, v])
        out[rays[:, 2] <= 0] = np.nan
        cam = struct_of(intrinsics_pairs(
            np.array([focal, focal]), center, imsize,
            np.zeros(2), np.zeros(2), 0.0))
        return multi_out(it, [out, cam])

    def undistort_fisheye_image(it, a):
        name = "undistortFisheyeImage"
        if len(a) < 2:
            err(name, "undistortFisheyeImage(I,intrinsics) "
                "می‌خواهد")
        img = arr_of(name, a[0], "I")
        if img.size == 0 or not np.all(np.isfinite(img)):
            err(name, "I تصویر متناهی باشد")
        rest = list(a[2:])
        interp = "bilinear"
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).lower() in (
                    "bilinear", "nearest", "cubic",
                    "linear"):
            interp = text_arg(name, rest[0], "interp",
                              ["bilinear", "nearest",
                               "cubic"])
            rest = rest[1:]
        opts = opts_of(name, rest, ["OutputView",
                                    "ScaleFactor",
                                    "FillValues"])
        view = text_arg(name, opts["OutputView"],
                        "OutputView",
                        ["same", "full", "valid"]) \
            if "OutputView" in opts else "same"
        scale = float_opt(name, opts, "ScaleFactor", 1.0,
                          lo=0.0, lo_open=True)
        fill = scalar_of(name, opts["FillValues"],
                         "FillValues") \
            if "FillValues" in opts else 0.0
        coeffs, center, imsize, stretch = fisheye_of(
            name, a[1])
        focal = abs(coeffs[0]) * scale
        if focal <= 0:
            err(name, "MappingCoefficients(1) ناصفر باشد")
        h, w = img.shape
        shift = np.zeros(2)
        out_h, out_w = h, w
        if view in ("full", "valid"):
            bx = np.concatenate([
                np.arange(1, w + 1), np.arange(1, w + 1),
                np.ones(h), np.full(h, float(w))])
            by = np.concatenate([
                np.ones(w), np.full(w, float(h)),
                np.arange(1, h + 1), np.arange(1, h + 1)])
            rays = fisheye_rays(
                coeffs, center, stretch,
                np.column_stack([bx, by]))
            ok = rays[:, 2] > 0.05
            if np.any(ok):
                ub = focal * rays[ok, 0] / rays[ok, 2] \
                    + center[0]
                vb = focal * rays[ok, 1] / rays[ok, 2] \
                    + center[1]
                if view == "full":
                    x_lo, x_hi = ub.min(), ub.max()
                    y_lo, y_hi = vb.min(), vb.max()
                else:
                    x_lo = max(np.percentile(ub, 2), 1.0)
                    x_hi = min(np.percentile(ub, 98),
                               float(w))
                    y_lo = max(np.percentile(vb, 2), 1.0)
                    y_hi = min(np.percentile(vb, 98),
                               float(h))
                shift = np.array([1.0 - math.floor(x_lo),
                                  1.0 - math.floor(y_lo)])
                out_w = max(int(math.ceil(x_hi)
                                - math.floor(x_lo) + 1), 1)
                out_h = max(int(math.ceil(y_hi)
                                - math.floor(y_lo) + 1), 1)
        xs, ys = np.meshgrid(np.arange(1, out_w + 1),
                             np.arange(1, out_h + 1))
        u, v = xs - shift[0], ys - shift[1]
        # virtual pinhole ray -> fisheye image point:
        # solve rho from theta via the mapping polynomial
        xn = (u - center[0]) / focal
        yn = (v - center[1]) / focal
        theta = np.arctan(np.hypot(xn, yn))
        # rho(theta): invert z(rho)/rho = cot(theta)
        rho = focal * np.tan(np.minimum(theta, 1.4))
        for _ in range(60):
            z = np.zeros_like(rho)
            dz = np.zeros_like(rho)
            for i, c in enumerate(coeffs):
                z = z + c * rho ** i
                if i >= 1:
                    dz = dz + i * c * rho ** (i - 1)
            # g(rho) = atan2(rho, z) - theta
            g = np.arctan2(rho, z) - theta
            dg = (z - rho * dz) / (rho ** 2 + z ** 2)
            step = g / np.where(np.abs(dg) < 1e-12,
                                1e-12, dg)
            rho = np.maximum(rho - step, 0.0)
            if np.max(np.abs(step)) < 1e-10:
                break
        ang = np.arctan2(yn, xn)
        d = np.column_stack([(rho * np.cos(ang)).ravel(),
                             (rho * np.sin(ang)).ravel()])
        pts = d @ stretch.T + center
        su = pts[:, 0].reshape(out_h, out_w)
        sv = pts[:, 1].reshape(out_h, out_w)
        out = warp_image(img, su, sv, interp, fill)
        cam = struct_of(intrinsics_pairs(
            np.array([focal, focal]), center + shift,
            np.array([out_h, out_w], dtype=float),
            np.zeros(2), np.zeros(2), 0.0))
        return multi_out(it, [out, cam])

    # ---------- rectify / triangulate / scene (D2/D6) --
    def rectification(sp):
        f = fields_of(sp)
        cp1, cp2 = f["CameraParameters1"], \
            f["CameraParameters2"]
        R_rel = np.asarray(f["RotationOfCamera2"],
                           dtype=float)
        t_rel = np.asarray(f["TranslationOfCamera2"],
                           dtype=float).ravel()
        i1 = intrinsics_dict("rectifyStereoImages", cp1)
        i2 = intrinsics_dict("rectifyStereoImages", cp2)
        # Bouguet: rectified x-axis along the baseline
        # (camera2 centre in camera1 coords)
        C2 = -R_rel.T @ t_rel
        baseline = np.linalg.norm(C2)
        if baseline < 1e-12:
            err("rectifyStereoImages",
                "خط پایهٔ استریو صفر است")
        e1 = C2 / baseline
        # e2 orthogonal to e1 and optical axis approx.
        zaxis = np.array([0.0, 0.0, 1.0])
        e2 = np.cross(zaxis, e1)
        if np.linalg.norm(e2) < 1e-9:
            e2 = np.array([0.0, 1.0, 0.0])
        e2 = e2 / np.linalg.norm(e2)
        e3 = np.cross(e1, e2)
        R_rect = np.vstack([e1, e2, e3])
        # split rotation between the cameras
        R1 = R_rect
        R2 = R_rect @ R_rel.T
        focal = float(np.mean([i1[0][0], i1[0][1],
                               i2[0][0], i2[0][1]]))
        pp = (i1[1] + i2[1]) / 2.0
        K_rect = np.array([[focal, 0, pp[0]],
                           [0, focal, pp[1]],
                           [0, 0, 1.0]])
        return i1, i2, R_rel, t_rel, R1, R2, K_rect, \
            baseline

    def rectify_stereo_images(it, a):
        name = "rectifyStereoImages"
        if len(a) < 3:
            err(name, "rectifyStereoImages(I1,I2,"
                "stereoParams) می‌خواهد")
        img1 = arr_of(name, a[0], "I1")
        img2 = arr_of(name, a[1], "I2")
        rest = list(a[3:])
        interp = "linear"
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).lower() in (
                    "bilinear", "nearest", "cubic",
                    "linear"):
            interp = text_arg(name, rest[0], "interp",
                              ["linear", "nearest",
                               "cubic", "bilinear"])
            rest = rest[1:]
        opts = opts_of(name, rest, ["OutputView",
                                    "FillValues"])
        view = text_arg(name, opts["OutputView"],
                        "OutputView", ["valid", "full"]) \
            if "OutputView" in opts else "valid"
        fill = scalar_of(name, opts["FillValues"],
                         "FillValues") \
            if "FillValues" in opts else 0.0
        if cls_of(a[2]) == "stereoParameters":
            i1, i2, R_rel, t_rel, R1, R2, K_rect, \
                baseline = rectification(a[2])
            cams = [(img1, i1, R1), (img2, i2, R2)]
            h, w = img1.shape
            # canvas from rectified border points
            def rectified_border(intr, Rr, shape):
                hh, ww = shape
                bx = np.concatenate([
                    np.arange(1, ww + 1),
                    np.arange(1, ww + 1), np.ones(hh),
                    np.full(hh, float(ww))])
                by = np.concatenate([
                    np.ones(ww), np.full(ww, float(hh)),
                    np.arange(1, hh + 1),
                    np.arange(1, hh + 1)])
                f_, pp_, _, rad_, tan_, skew_, _ = intr
                yd = (by - pp_[1]) / f_[1]
                xd = (bx - pp_[0] - skew_ * yd) / f_[0]
                xy = undistort_norm(
                    np.column_stack([xd, yd]), rad_, tan_)
                rays = np.column_stack(
                    [xy, np.ones(len(xy))])
                rr = rays @ Rr.T
                with np.errstate(divide="ignore",
                                 invalid="ignore"):
                    u = K_rect[0, 0] * rr[:, 0] / rr[:, 2] \
                        + K_rect[0, 2]
                    v = K_rect[1, 1] * rr[:, 1] / rr[:, 2] \
                        + K_rect[1, 2]
                return u, v
            borders = [rectified_border(intr, Rr, img.shape)
                       for img, intr, Rr in cams]
            if view == "full":
                x_lo = min(b[0].min() for b in borders)
                x_hi = max(b[0].max() for b in borders)
                y_lo = min(b[1].min() for b in borders)
                y_hi = max(b[1].max() for b in borders)
            else:
                x_lo = max(b[0].min() for b in borders)
                x_hi = min(b[0].max() for b in borders)
                y_lo = max(b[1].min() for b in borders)
                y_hi = min(b[1].max() for b in borders)
                if x_hi <= x_lo or y_hi <= y_lo:
                    x_lo, x_hi = 1.0, float(w)
                    y_lo, y_hi = 1.0, float(h)
            shift = np.array([1.0 - math.floor(x_lo),
                              1.0 - math.floor(y_lo)])
            out_w = max(int(math.ceil(x_hi)
                            - math.floor(x_lo) + 1), 1)
            out_h = max(int(math.ceil(y_hi)
                            - math.floor(y_lo) + 1), 1)
            K_out = K_rect.copy()
            K_out[0, 2] += shift[0]
            K_out[1, 2] += shift[1]
            outs = []
            for img, intr, Rr in cams:
                f_, pp_, _, rad_, tan_, skew_, _ = intr
                xs, ys = np.meshgrid(
                    np.arange(1, out_w + 1),
                    np.arange(1, out_h + 1))
                xn = (xs - K_out[0, 2]) / K_out[0, 0]
                yn = (ys - K_out[1, 2]) / K_out[1, 1]
                rays = np.column_stack(
                    [xn.ravel(), yn.ravel(),
                     np.ones(xn.size)])
                cam_rays = rays @ Rr
                with np.errstate(divide="ignore",
                                 invalid="ignore"):
                    xy = cam_rays[:, :2] \
                        / cam_rays[:, 2:3]
                xyd = distort_norm(xy, rad_, tan_)
                su = (f_[0] * xyd[:, 0] + skew_ * xyd[:, 1]
                      + pp_[0]).reshape(out_h, out_w)
                sv = (f_[1] * xyd[:, 1] + pp_[1]) \
                    .reshape(out_h, out_w)
                outs.append(warp_image(
                    img, su, sv, interp, fill))
            focal = K_out[0, 0]
            cx, cy = K_out[0, 2], K_out[1, 2]
            Q = np.array([
                [1, 0, 0, -cx],
                [0, 1, 0, -cy],
                [0, 0, 0, focal],
                [0, 0, -1.0 / baseline, 0]])
            cam1 = K_out @ np.column_stack(
                [np.eye(3), np.zeros(3)])
            # camera2 centre at (baseline,0,0) rectified
            cam2 = K_out @ np.column_stack(
                [np.eye(3), np.array([-baseline, 0, 0])])
            return multi_out(it, [outs[0], outs[1], Q,
                                  cam1, cam2, R1, R2])
        # tform form: projective 3x3 matrices
        outs = []
        for img, tf in ((img1, a[2]), (img2, a[3]
                         if len(a) > 3 else None)):
            if tf is None:
                err(name, "tform2 می‌خواهد")
            Hm = arr_of(name, tf, "tform")
            if Hm.shape != (3, 3):
                err(name, "tform ماتریس 3 در 3 باشد")
            h, w = img.shape
            xs, ys = np.meshgrid(np.arange(1, w + 1),
                                 np.arange(1, h + 1))
            pts = np.column_stack([xs.ravel(), ys.ravel(),
                                   np.ones(xs.size)])
            src = pts @ np.linalg.inv(Hm).T
            su = (src[:, 0] / src[:, 2]).reshape(h, w)
            sv = (src[:, 1] / src[:, 2]).reshape(h, w)
            outs.append(warp_image(img, su, sv, interp,
                                   fill))
        return multi_out(it, outs)

    def triangulate_dlt(p_list, P_list):
        n = len(p_list[0])
        world = np.full((n, 3), np.nan)
        errors = np.full((n, 1), np.nan)
        valid = np.zeros((n, 1), dtype=bool)
        for i in range(n):
            rows, obs = [], []
            for p, P in zip(p_list, P_list):
                if not np.all(np.isfinite(p[i])):
                    continue
                rows.append(p[i][0] * P[2] - P[0])
                rows.append(p[i][1] * P[2] - P[1])
                obs.append((p[i], P))
            if len(obs) < 2:
                continue
            _, _, vt = np.linalg.svd(np.array(rows))
            X = vt[-1]
            if abs(X[3]) < 1e-300:
                continue
            X = X[:3] / X[3]
            world[i] = X
            errs, ok = [], True
            for p, P in obs:
                q = P @ np.append(X, 1.0)
                if q[2] <= 0:
                    ok = False
                proj = q[:2] / q[2] if q[2] != 0 \
                    else np.array([np.nan, np.nan])
                errs.append(float(np.hypot(*(proj - p))))
            errors[i, 0] = float(np.mean(errs))
            valid[i, 0] = ok and np.all(np.isfinite(X))
        return world, errors, valid

    def location_of(name, v, what="points"):
        cls, loc, _ = points_input(name, v)
        return loc

    def triangulate569(it, a):
        name = "triangulate"
        if len(a) == 3 and cls_of(a[2]) == \
                "stereoParameters":
            p1 = location_of(name, a[0], "matchedPoints1")
            p2 = location_of(name, a[1], "matchedPoints2")
            if len(p1) != len(p2):
                err(name, "نقطه‌های متناظر هم‌شمار باشند")
            f = fields_of(a[2])
            i1 = intrinsics_dict(
                name, f["CameraParameters1"])
            i2 = intrinsics_dict(
                name, f["CameraParameters2"])
            R_rel = np.asarray(f["RotationOfCamera2"],
                               dtype=float)
            t_rel = np.asarray(f["TranslationOfCamera2"],
                               dtype=float).ravel()
            P1 = i1[6] @ np.column_stack(
                [np.eye(3), np.zeros(3)])
            P2 = i2[6] @ np.column_stack([R_rel, t_rel])
            world, errors, valid = triangulate_dlt(
                [p1, p2], [P1, P2])
            return multi_out(it, [world, errors, valid])
        return ORIG["triangulate"](it, a)

    def reconstruct_scene(it, a):
        name = "reconstructScene"
        if len(a) != 2:
            err(name, "reconstructScene(disparityMap,"
                "reprojectionMatrix) می‌خواهد")
        disp = arr_of(name, a[0], "disparityMap")
        if cls_of(a[1]) == "stereoParameters":
            # derive Q from the stereo geometry
            i1, i2, R_rel, t_rel, R1, R2, K_rect, \
                baseline = rectification(a[1])
            focal = K_rect[0, 0]
            cx, cy = K_rect[0, 2], K_rect[1, 2]
            Q = np.array([[1, 0, 0, -cx],
                          [0, 1, 0, -cy],
                          [0, 0, 0, focal],
                          [0, 0, -1.0 / baseline, 0]])
        else:
            Q = arr_of(name, a[1], "reprojectionMatrix")
            if Q.shape != (4, 4):
                err(name, "reprojectionMatrix ماتریس 4 "
                    "در 4 باشد")
        h, w = disp.shape
        xs, ys = np.meshgrid(np.arange(1, w + 1),
                             np.arange(1, h + 1))
        vec = np.stack([xs, ys, disp, np.ones_like(disp)],
                       axis=2).reshape(-1, 4)
        out = vec @ Q.T
        with np.errstate(divide="ignore", invalid="ignore"):
            xyz = out[:, :3] / out[:, 3:4]
        xyz[~np.isfinite(disp).ravel()] = np.nan
        return xyz.reshape(h, w, 3)

    # ---------- checkerboard (D5) ----------
    def saddle_corners(img):
        """Inner checkerboard corners as saddle points:
        Harris response local maxima, NMS by spacing."""
        bw = blur(img, 1.0)
        gy, gx = np.gradient(bw)
        ixx = blur(gx * gx, 1.5)
        iyy = blur(gy * gy, 1.5)
        ixy = blur(gx * gy, 1.5)
        det = ixx * iyy - ixy * ixy
        tr = ixx + iyy
        resp = det - 0.04 * tr * tr
        mx = float(resp.max()) if resp.size else 0.0
        if mx <= 0:
            return np.zeros((0, 2))
        cand = []
        h, w = resp.shape
        for y in range(2, h - 2):
            for x in range(2, w - 2):
                v = resp[y, x]
                if v < 0.08 * mx:
                    continue
                win = resp[y - 1:y + 2, x - 1:x + 2]
                if v >= win.max() and \
                        np.count_nonzero(win == v) == 1:
                    cand.append((x + 1.0, y + 1.0, v))
        if len(cand) < 4:
            return np.zeros((0, 2))
        pts = np.array([[c[0], c[1]] for c in cand])
        # spacing from nearest neighbours
        d = np.hypot(pts[:, None, 0] - pts[None, :, 0],
                     pts[:, None, 1] - pts[None, :, 1])
        np.fill_diagonal(d, np.inf)
        spacing = float(np.median(d.min(axis=1)))
        # keep true saddles: intensity around a circle
        # is dominated by the 2nd harmonic (alternating
        # quadrants); border corners/edges are 1st-
        # harmonic dominated
        radius = max(3.0, 0.35 * spacing)
        angs = np.linspace(0, 2 * math.pi, 16,
                           endpoint=False)
        def is_saddle(x, y):
            xs = x - 1 + radius * np.cos(angs)
            ys = y - 1 + radius * np.sin(angs)
            if xs.min() < 0 or ys.min() < 0 \
                    or xs.max() > w - 1 \
                    or ys.max() > h - 1:
                return False
            vals = sample_bilinear(bw, xs, ys)
            vals = vals - vals.mean()
            amp1 = abs(np.sum(vals * np.exp(-1j * angs))) \
                / 8
            amp2 = abs(np.sum(
                vals * np.exp(-2j * angs))) / 8
            return amp2 > 0.18 and amp2 > 1.6 * amp1
        keep = [i for i in range(len(pts))
                if is_saddle(pts[i][0], pts[i][1])]
        if len(keep) >= 6:
            cand = [cand[i] for i in keep]
            pts = pts[keep]
        order = np.argsort([-c[2] for c in cand])
        kept = []
        for i in order:
            if all(np.hypot(*(pts[i] - pts[j]))
                   >= 0.6 * spacing for j in kept):
                kept.append(i)
        return pts[kept]

    def lattice_grid(pts):
        """Fit a 2-D lattice to corner points (RANSAC
        over basis pairs); returns (grid points
        column-major, boardSize, found mask) or None."""
        if len(pts) < 6:
            return None
        d = np.hypot(pts[:, None, 0] - pts[None, :, 0],
                     pts[:, None, 1] - pts[None, :, 1])
        np.fill_diagonal(d, np.inf)
        spacing = float(np.median(d.min(axis=1)))
        best = None
        for oi in range(len(pts)):
            vecs = pts - pts[oi]
            lens = np.hypot(vecs[:, 0], vecs[:, 1])
            cand = [vecs[i] for i in range(len(pts))
                    if 0.75 * spacing <= lens[i]
                    <= 1.3 * spacing]
            for b1 in cand:
                for b2 in cand:
                    if abs(np.dot(b1, b2)) > \
                            0.35 * spacing ** 2:
                        continue
                    B = np.column_stack([b1, b2])
                    try:
                        coords = np.linalg.solve(
                            B, (pts - pts[oi]).T).T
                    except np.linalg.LinAlgError:
                        continue
                    ij = np.round(coords)
                    errv = np.max(np.abs(coords - ij),
                                  axis=1)
                    score = int(np.sum(errv < 0.25))
                    if best is None or score > best[0]:
                        best = (score, pts[oi].copy(),
                                B.copy())
            if best is not None and best[0] >= len(pts):
                break
        if best is None or best[0] < 6:
            return None
        _, origin, B = best
        # orient: b1 roughly +x, b2 roughly +y
        b1, b2 = B[:, 0].copy(), B[:, 1].copy()
        if abs(b1[0]) < abs(b2[0]):
            b1, b2 = b2, b1
        if b1[0] < 0:
            b1 = -b1
        if b2[1] < 0:
            b2 = -b2
        B = np.column_stack([b1, b2])
        for _ in range(3):
            coords = np.linalg.solve(B, (pts - origin).T).T
            ij = np.round(coords).astype(int)
            ok = np.max(np.abs(coords - ij), axis=1) < 0.3
            if ok.sum() < 6:
                return None
            # least-squares refine origin and basis
            A = np.column_stack([np.ones(ok.sum()),
                                 ij[ok].astype(float)])
            sol, *_ = np.linalg.lstsq(A, pts[ok],
                                      rcond=None)
            origin = sol[0]
            B = sol[1:].T
        pts_f, ij_f = pts[ok], ij[ok]
        ij_f = ij_f - ij_f.min(axis=0)
        ncol = int(ij_f[:, 0].max()) + 1
        nrow = int(ij_f[:, 1].max()) + 1
        if ncol < 3 or nrow < 3:
            return None
        grid = np.full((nrow, ncol, 2), np.nan)
        for p, (i, j) in zip(pts_f, ij_f):
            grid[j, i] = p
        found = np.all(np.isfinite(grid), axis=2)
        if found.mean() < 0.5:
            return None
        base = origin + B @ np.array(
            [ij[ok].min(axis=0)[0],
             ij[ok].min(axis=0)[1]], dtype=float)
        filled = grid.copy()
        for j in range(nrow):
            for i in range(ncol):
                if not np.all(np.isfinite(filled[j, i])):
                    filled[j, i] = base + B @ np.array(
                        [i, j], dtype=float)
        pts_out = np.array([filled[j, i]
                            for i in range(ncol)
                            for j in range(nrow)])
        found_out = np.array([found[j, i]
                              for i in range(ncol)
                              for j in range(nrow)])
        board = np.array([[float(nrow + 1),
                           float(ncol + 1)]])
        return pts_out, board, found_out

    def detect_board_image(img, partial):
        lo, hi = float(img.min()), float(img.max())
        if hi <= lo:
            return None
        norm = (img - lo) / (hi - lo)
        pts = saddle_corners(norm)
        got = lattice_grid(pts)
        if got is None:
            return None
        pts_out, board, found = got
        if not np.all(found):
            if not partial:
                return None
            pts_out = pts_out.copy()
            pts_out[~found] = np.nan
        return pts_out, board

    def detect_checkerboard569(it, a):
        name = "detectCheckerboardPoints"
        if not a:
            err(name, "detectCheckerboardPoints(I) "
                "می‌خواهد")
        # split positional inputs from name-values
        pos = []
        rest = list(a)
        while rest and not (text_of(rest[0]) is not None
                            and text_of(rest[0]) in (
                                "PartialDetections",
                                "HighDistortion")):
            pos.append(rest.pop(0))
            if len(pos) == 2:
                break
        opts = opts_of(name, rest, ["PartialDetections",
                                    "HighDistortion"])
        partial = logical_of(
            name, opts["PartialDetections"],
            "PartialDetections") \
            if "PartialDetections" in opts else True
        if "HighDistortion" in opts:
            logical_of(name, opts["HighDistortion"],
                       "HighDistortion")
        fail = [np.zeros((0, 2)), np.zeros((1, 2)),
                np.array([[False]])]

        def load_image(v):
            t = text_of(v)
            if t is not None:
                if not os.path.exists(t):
                    err(name, f"فایل تصویر نیست: {t}")
                img = ORIG["imread"](it, [t])
                img = np.asarray(img, dtype=float)
                if img.ndim == 3:
                    img = img.mean(axis=2)
                return img
            img = nd_of(name, v, "I")
            if img.ndim == 3:
                img = img.mean(axis=2)
            if img.ndim != 2:
                err(name, "I تصویر دوبعدی باشد")
            return img

        def is_file_list(v):
            return isinstance(v, CellArray)

        # stereo pair of file lists / images
        if len(pos) == 2:
            results = []
            for v in pos:
                if is_file_list(v):
                    imgs = [load_image(x) for x in
                            v.flat_column_major()]
                else:
                    imgs = [load_image(v)]
                results.append(imgs)
            n = min(len(results[0]), len(results[1]))
            boards, used, size = [], [], None
            for i in range(n):
                d1 = detect_board_image(results[0][i],
                                        partial)
                d2 = detect_board_image(results[1][i],
                                        partial)
                if d1 is None or d2 is None:
                    used.append(False)
                    continue
                used.append(True)
                size = d1[1]
                boards.append((d1[0], d2[0]))
            if not boards:
                return multi_out(it, [
                    np.zeros((0, 2)), np.zeros((1, 2)),
                    np.zeros((n, 1), dtype=bool)])
            m = len(boards[0][0])
            out = np.zeros((m, 2, len(boards), 2))
            for i, (p1, p2) in enumerate(boards):
                out[:, :, i, 0] = p1
                out[:, :, i, 1] = p2
            return multi_out(it, [
                out, size,
                np.array(used, dtype=bool).reshape(-1, 1)])
        v = pos[0]
        if is_file_list(v):
            imgs = [load_image(x) for x in
                    v.flat_column_major()]
            boards, used, size = [], [], None
            for img in imgs:
                d = detect_board_image(img, partial)
                if d is None:
                    used.append(False)
                    continue
                used.append(True)
                size = d[1]
                boards.append(d[0])
            if not boards:
                return multi_out(it, [
                    np.zeros((0, 2)), np.zeros((1, 2)),
                    np.zeros((len(imgs), 1), dtype=bool)])
            out = np.stack(boards, axis=2)
            return multi_out(it, [
                out, size,
                np.array(used, dtype=bool).reshape(-1, 1)])
        img = load_image(v)
        # axis-aligned fast path keeps the 566 contract
        try:
            orig = ORIG["detectCheckerboardPoints"](
                it, [img, "PartialDetections",
                     np.array([[partial]]),
                     "HighDistortion",
                     np.array([[False]])])
        except Exception:
            orig = None
        d = detect_board_image(img, partial)
        if orig is not None:
            vals = orig if isinstance(orig, tuple) else None
            if vals is not None and len(vals) >= 2 \
                    and np.asarray(vals[0]).size:
                orig_pts = np.asarray(vals[0],
                                      dtype=float)
                orig_finite = int(np.sum(np.all(
                    np.isfinite(orig_pts), axis=1))) \
                    if orig_pts.ndim == 2 else 0
                if d is None or orig_finite >= int(
                        np.sum(np.all(np.isfinite(d[0]),
                                      axis=1))):
                    return orig
        if d is None:
            return multi_out(it, fail)
        return multi_out(it, [d[0], d[1],
                              np.array([[True]])])

    # ---------- multiview / bundle (D6) ----------
    def point_track_ctor(it, a):
        name = "pointTrack"
        if len(a) != 2:
            err(name, "pointTrack(viewIds,points) می‌خواهد")
        view_ids = vec_of(name, a[0], "viewIds")
        pts = arr_of(name, a[1], "points")
        if pts.shape[1] != 2 or len(pts) != len(view_ids):
            err(name, "points ماتریس M در 2 هم‌شمار "
                "viewIds باشد")
        return struct_of([
            ("ViewIds", view_ids.reshape(-1, 1)),
            ("Points", pts),
            (CLS, "pointTrack"),
        ])

    def tracks_of(name, v):
        """List of (viewIds, points) from a cell array of
        pointTrack, a struct array, or one pointTrack."""
        if isinstance(v, CellArray):
            return [tracks_of(name, x)[0]
                    for x in v.flat_column_major()]
        if isinstance(v, StructArray):
            out = []
            for d in v.flat_column_major():
                if d.get(CLS) != "pointTrack":
                    err(name, "pointTracks آرایهٔ pointTrack "
                        "باشد")
                out.append((
                    np.asarray(d["ViewIds"], dtype=float)
                    .ravel(),
                    np.asarray(d["Points"], dtype=float)
                    .reshape(-1, 2)))
            return out
        err(name, "pointTracks آرایهٔ pointTrack باشد")

    def poses_of(name, v):
        """dict viewId -> (Rpre, t) with Xc = Rpre Xw + t,
        from a table (ViewId/Orientation/Location or
        ViewId/AbsolutePose), struct array, or cell."""
        poses = {}

        def add(view_id, orientation, location):
            # orientation: world-from-camera rotation
            # (postmultiply convention of the 566 lane:
            # orientation = Rpre.T), location: centre
            Rpre = np.asarray(orientation, dtype=float).T
            loc = np.asarray(location, dtype=float).ravel()
            poses[float(view_id)] = (Rpre, -Rpre @ loc)

        if hasattr(v, "names") and hasattr(v, "cols"):
            cols = dict(zip(v.names, v.cols))
            if "ViewId" not in cols:
                err(name, "cameraPoses ستون ViewId داشته "
                    "باشد")
            ids = np.asarray(cols["ViewId"],
                             dtype=float).ravel()
            for i, vid in enumerate(ids):
                if "AbsolutePose" in cols:
                    cell = cols["AbsolutePose"]
                    pose = cell.flat_column_major()[i] \
                        if isinstance(cell, CellArray) \
                        else cell
                    pf = fields_of(pose)
                    R = pf.get("R", pf.get("Rotation"))
                    t = pf.get("Translation")
                    add(vid, R, t)
                elif "Orientation" in cols \
                        and "Location" in cols:
                    oc, lc = cols["Orientation"], \
                        cols["Location"]
                    orient = oc.flat_column_major()[i] \
                        if isinstance(oc, CellArray) \
                        else np.asarray(oc)[:, :, i]
                    loc = lc.flat_column_major()[i] \
                        if isinstance(lc, CellArray) \
                        else np.asarray(lc)[i]
                    add(vid, orient, loc)
                else:
                    err(name, "cameraPoses ستون "
                        "Orientation و Location یا "
                        "AbsolutePose داشته باشد")
            return poses
        if isinstance(v, CellArray):
            for x in v.flat_column_major():
                poses.update(poses_of(name, x))
            return poses
        if isinstance(v, StructArray):
            for d in v.flat_column_major():
                vid = float(np.asarray(d["ViewId"])
                            .ravel()[0])
                add(vid, d["Orientation"], d["Location"])
            return poses
        err(name, "cameraPoses جدول یا ساختار ژست باشد")

    def poses_struct(poses):
        dicts = []
        for vid in sorted(poses):
            Rpre, t = poses[vid]
            dicts.append({
                "ViewId": np.array([[vid]]),
                "Orientation": Rpre.T.copy(),
                "Location": (-Rpre.T @ t).reshape(1, 3),
                CLS: "cameraPose569",
            })
        if not dicts:
            return struct_of([
                ("ViewId", np.zeros((0, 1))),
                ("Orientation", np.eye(3)),
                ("Location", np.zeros((1, 3))),
                (CLS, "cameraPose569")])
        return StructArray(
            ["ViewId", "Orientation", "Location", CLS],
            [[d] for d in dicts])

    def intrinsics_for(name, v, view_id, poses):
        f = fields_of(v)
        if f is not None and f.get(CLS) in (
                "cameraIntrinsics", "cameraParameters"):
            return intrinsics_dict(name, v)
        if isinstance(v, CellArray):
            ids = sorted(poses)
            idx = ids.index(view_id) \
                if view_id in ids else 0
            items = v.flat_column_major()
            return intrinsics_dict(
                name, items[min(idx, len(items) - 1)])
        err(name, "intrinsics شیء cameraIntrinsics باشد")

    def triangulate_multiview(it, a):
        name = "triangulateMultiview"
        if len(a) != 3:
            err(name, "triangulateMultiview(pointTracks,"
                "cameraPoses,intrinsics) می‌خواهد")
        tracks = tracks_of(name, a[0])
        poses = poses_of(name, a[1])
        world = np.full((len(tracks), 3), np.nan)
        errors = np.full((len(tracks), 1), np.nan)
        valid = np.zeros((len(tracks), 1), dtype=bool)
        for i, (vids, pts) in enumerate(tracks):
            p_list, P_list = [], []
            for vid, p in zip(vids, pts):
                if float(vid) not in poses:
                    continue
                Rpre, t = poses[float(vid)]
                intr = intrinsics_for(name, a[2],
                                      float(vid), poses)
                P_list.append(intr[6] @ np.column_stack(
                    [Rpre, t]))
                p_list.append(p.reshape(1, 2))
            if len(P_list) < 2:
                continue
            w1, e1, v1 = triangulate_dlt(p_list, P_list)
            world[i], errors[i], valid[i] = \
                w1[0], e1[0], v1[0]
        return multi_out(it, [world, errors, valid])

    def bundle_adjustment(it, a):
        name = "bundleAdjustment"
        if len(a) < 4:
            err(name, "bundleAdjustment(xyzPoints,"
                "pointTracks,cameraPoses,intrinsics) "
                "می‌خواهد")
        xyz = arr_of(name, a[0], "xyzPoints")
        if xyz.shape[1] != 3:
            err(name, "xyzPoints ماتریس M در 3 باشد")
        tracks = tracks_of(name, a[1])
        if len(tracks) != len(xyz):
            err(name, "pointTracks هم‌شمار xyzPoints باشد")
        poses = poses_of(name, a[2])
        opts = opts_of(name, a[4:], [
            "FixedViewId", "PointsUndistorted",
            "MaxIterations", "AbsoluteTolerance",
            "RelativeTolerance"])
        fixed = None
        if "FixedViewId" in opts:
            fixed = scalar_of(name, opts["FixedViewId"],
                              "FixedViewId")
        max_iter = int_opt(name, opts, "MaxIterations",
                           50, 1)
        view_ids = sorted(poses)
        free_views = [v for v in view_ids if v != fixed] \
            if fixed is not None else view_ids[1:]
        # observations: (point idx, view id, pixel, intr)
        obs = []
        for i, (vids, pts) in enumerate(tracks):
            for vid, p in zip(vids, pts):
                if float(vid) in poses:
                    obs.append((i, float(vid), p,
                                intrinsics_for(
                                    name, a[3],
                                    float(vid), poses)))
        if not obs:
            err(name, "مشاهدهٔ معتبر نیست")
        x0 = [xyz.ravel().copy()]
        for vid in free_views:
            Rpre, t = poses[vid]
            x0.append(rotation_vector(Rpre))
            x0.append(t.copy())
        x0 = np.concatenate(x0)
        npts = len(xyz)

        def unpack(x):
            pts3 = x[:3 * npts].reshape(-1, 3)
            cur = dict(poses)
            base = 3 * npts
            for k, vid in enumerate(free_views):
                Rpre = rodrigues(
                    x[base + 6 * k:base + 6 * k + 3])
                t = x[base + 6 * k + 3:base + 6 * k + 6]
                cur[vid] = (Rpre, t)
            return pts3, cur

        def residuals(x):
            pts3, cur = unpack(x)
            out = np.empty(2 * len(obs))
            for k, (i, vid, p, intr) in enumerate(obs):
                Rpre, t = cur[vid]
                proj, _ = project_points(
                    intr[0], intr[1], intr[5], intr[3],
                    intr[4], Rpre, t,
                    pts3[i].reshape(1, 3))
                out[2 * k:2 * k + 2] = proj[0] - p
            return out

        sol = least_squares(
            residuals, x0,
            method="lm" if len(obs) * 2 >= len(x0)
            else "trf",
            max_nfev=200 * max_iter)
        pts3, cur = unpack(sol.x)
        errs = np.full((len(xyz), 1), np.nan)
        per = {}
        for k, (i, vid, p, intr) in enumerate(obs):
            r = sol.fun[2 * k:2 * k + 2]
            per.setdefault(i, []).append(
                float(np.hypot(*r)))
        for i, vals in per.items():
            errs[i, 0] = float(np.mean(vals))
        return multi_out(it, [pts3, poses_struct(cur),
                              errs])

    # ---------- object annotation / detectors (D7) -----
    COLORS = {
        "red": (1, 0, 0), "green": (0, 1, 0),
        "blue": (0, 0, 1), "yellow": (1, 1, 0),
        "cyan": (0, 1, 1), "magenta": (1, 0, 1),
        "white": (1, 1, 1), "black": (0, 0, 0),
        "orange": (1, 0.5, 0),
    }

    def insert_object_annotation(it, a):
        name = "insertObjectAnnotation"
        if len(a) < 4:
            err(name, "insertObjectAnnotation(I,shape,"
                "position,label) می‌خواهد")
        img = nd_of(name, a[0], "I")
        if img.ndim not in (2, 3):
            err(name, "I تصویر دوبعدی یا رنگی باشد")
        shape = text_arg(name, a[1], "shape",
                         ["rectangle", "circle", "line",
                          "polygon"])
        pos = arr_of(name, a[2], "position")
        label = a[3]
        labels = None
        if isinstance(label, CellArray):
            labels = [text_of(x) for x in
                      label.flat_column_major()]
        elif text_of(label) is not None:
            labels = [text_of(label)]
        elif isinstance(label, (int, float)) or \
                (isinstance(label, np.ndarray)):
            vals = arr_of(name, label, "label").ravel()
            labels = [f"{v:g}" for v in vals]
        else:
            labels = [str(label)]
        opts = opts_of(name, a[4:], [
            "Color", "LineWidth", "FontSize",
            "TextBoxOpacity", "TextColor"])
        color = (1.0, 1.0, 0.0)
        if "Color" in opts:
            t = text_of(opts["Color"])
            if t is not None:
                if t.lower() not in COLORS:
                    err(name, "Color نام رنگ مستند باشد")
                color = COLORS[t.lower()]
            else:
                cv = vec_of(name, opts["Color"], "Color", 3)
                color = tuple(cv)
        line_width = int_opt(name, opts, "LineWidth", 1, 1)
        if "FontSize" in opts:
            float_opt(name, opts, "FontSize", 12, lo=0,
                      lo_open=True)
        if "TextBoxOpacity" in opts:
            float_opt(name, opts, "TextBoxOpacity", 0.6,
                      lo=0.0, hi=1.0)
        gray = img.ndim == 2
        out = np.repeat(img[:, :, None], 3, axis=2) \
            if gray else img.copy()
        h, w = out.shape[:2]
        scale = 255.0 if float(np.max(np.abs(img))) > 1.5 \
            else 1.0
        col = np.array(color) * scale

        def paint(xs, ys):
            for x, y in zip(xs, ys):
                for dy in range(line_width):
                    for dx in range(line_width):
                        xi, yi = int(round(x)) + dx - 1, \
                            int(round(y)) + dy - 1
                        if 0 <= xi < w and 0 <= yi < h:
                            out[yi, xi] = col

        if shape == "rectangle":
            if pos.size and pos.shape[1] != 4:
                err(name, "position مستطیل M در 4 باشد")
            boxes = pos
        elif shape == "circle":
            if pos.size and pos.shape[1] != 3:
                err(name, "position دایره M در 3 باشد")
            boxes = pos
        else:
            boxes = pos.reshape(1, -1) if pos.size \
                else pos
        for i, row in enumerate(boxes):
            if shape == "rectangle":
                x, y, bw, bh = row
                xs = np.concatenate([
                    np.arange(x, x + bw + 1),
                    np.arange(x, x + bw + 1),
                    np.full(int(bh) + 1, x),
                    np.full(int(bh) + 1, x + bw)])
                ys = np.concatenate([
                    np.full(int(bw) + 1, y),
                    np.full(int(bw) + 1, y + bh),
                    np.arange(y, y + bh + 1),
                    np.arange(y, y + bh + 1)])
                paint(xs, ys)
                # label strip above the box (glyphs are
                # not rendered; see catalogue)
                lab = labels[min(i, len(labels) - 1)] \
                    if labels else ""
                strip_w = max(4, 6 * len(str(lab)))
                for yy in range(int(y) - 12, int(y)):
                    for xx in range(int(x),
                                    int(x) + strip_w):
                        if 0 <= xx < w and 0 <= yy < h:
                            out[yy, xx] = col
            elif shape == "circle":
                cx, cy, r = row
                th = np.linspace(0, 2 * math.pi, 360)
                paint(cx + r * np.cos(th),
                      cy + r * np.sin(th))
            else:
                pts = row.reshape(-1, 2)
                for p, q in zip(pts, np.roll(pts, -1,
                                             axis=0)):
                    steps = int(max(abs(q[0] - p[0]),
                                    abs(q[1] - p[1]))) + 1
                    paint(np.linspace(p[0], q[0], steps),
                          np.linspace(p[1], q[1], steps))
        return out[:, :, 0] if gray else out

    def hog_feature(img, box):
        """Gradient-orientation histogram over a box,
        4x4 cells x 9 bins, L2 normalised (ACF-lite)."""
        x, y, bw, bh = [int(round(v)) for v in box]
        h, w = img.shape
        x0, y0 = max(x - 1, 0), max(y - 1, 0)
        x1, y1 = min(x0 + bw, w), min(y0 + bh, h)
        patch = img[y0:y1, x0:x1]
        if patch.size == 0 or min(patch.shape) < 4:
            return np.zeros(4 * 4 * 9)
        # resize to 32x32 by nearest sampling
        yi = (np.linspace(0, patch.shape[0] - 1, 32)
              .astype(int))
        xi = (np.linspace(0, patch.shape[1] - 1, 32)
              .astype(int))
        p = patch[np.ix_(yi, xi)]
        gy, gx = np.gradient(p)
        mag = np.hypot(gx, gy)
        ang = np.mod(np.arctan2(gy, gx), math.pi)
        bins = np.minimum((ang / math.pi * 9).astype(int),
                          8)
        feat = np.zeros(4 * 4 * 9)
        for cy in range(4):
            for cx in range(4):
                cell_mag = mag[cy * 8:(cy + 1) * 8,
                               cx * 8:(cx + 1) * 8]
                cell_bin = bins[cy * 8:(cy + 1) * 8,
                                cx * 8:(cx + 1) * 8]
                base = (cy * 4 + cx) * 9
                np.add.at(feat, base + cell_bin.ravel(),
                          cell_mag.ravel())
        nrm = np.linalg.norm(feat)
        return feat / nrm if nrm > 0 else feat

    def acf_detector_struct(model_name, train_size,
                            weights, bias):
        return struct_of([
            ("ModelName", model_name),
            ("ObjectTrainingSize",
             np.array(train_size, dtype=float)
             .reshape(1, 2)),
            ("NumWeakLearners",
             np.array([[float(len(weights))]])),
            ("Classifier569", np.asarray(weights,
                                         dtype=float)),
            ("Bias569", np.array([[float(bias)]])),
            (CLS, "acfObjectDetector"),
        ])

    def train_acf(it, a):
        name = "trainACFObjectDetector"
        if not a:
            err(name, "trainACFObjectDetector("
                "trainingData) می‌خواهد")
        opts = opts_of(name, a[1:], [
            "ObjectTrainingSize", "NegativeSamplesFactor",
            "Verbose", "NumStages"])
        train_size = vec_of(
            name, opts["ObjectTrainingSize"],
            "ObjectTrainingSize", 2) \
            if "ObjectTrainingSize" in opts \
            else np.array([32.0, 32.0])
        # trainingData: cell array of {image, boxes} rows
        # or a table with image/box columns
        rows = []
        v = a[0]
        if isinstance(v, CellArray):
            items = v.flat_column_major()
            # rows of two cells: image, boxes
            if v.shape[1] == 2:
                for r in range(v.shape[0]):
                    rows.append((v.data[r][0],
                                 v.data[r][1]))
            else:
                err(name, "trainingData سلول M در 2 "
                    "{تصویر، جعبه‌ها} باشد")
        elif hasattr(v, "names") and hasattr(v, "cols"):
            cols = dict(zip(v.names, v.cols))
            img_col = next((cols[k] for k in cols
                            if k.lower() in (
                                "image", "images",
                                "imagefilename")), None)
            box_col = next((cols[k] for k in cols
                            if k.lower() not in (
                                "image", "images",
                                "imagefilename",
                                "labels")), None)
            if img_col is None or box_col is None:
                err(name, "trainingData ستون تصویر و "
                    "جعبه داشته باشد")
            imgs = img_col.flat_column_major() \
                if isinstance(img_col, CellArray) \
                else [img_col]
            boxes = box_col.flat_column_major() \
                if isinstance(box_col, CellArray) \
                else [box_col]
            rows = list(zip(imgs, boxes))
        else:
            err(name, "trainingData جدول یا سلول باشد")
        pos_feats, neg_feats = [], []
        rng = np.random.RandomState(569)
        for img_v, box_v in rows:
            img = nd_of(name, img_v, "image")
            if img.ndim == 3:
                img = img.mean(axis=2)
            boxes = arr_of(name, box_v, "boxes")
            if boxes.size and boxes.shape[1] != 4:
                err(name, "boxes ماتریس M در 4 باشد")
            for box in boxes:
                pos_feats.append(hog_feature(img, box))
            # negative windows away from positives
            h, w = img.shape
            th, tw = int(train_size[0]), int(train_size[1])
            for _ in range(max(4, 4 * len(boxes))):
                if w <= tw or h <= th:
                    break
                x = rng.randint(1, w - tw)
                y = rng.randint(1, h - th)
                def _iou(b):
                    x0 = max(x, b[0]); y0 = max(y, b[1])
                    x1 = min(x + tw, b[0] + b[2])
                    y1 = min(y + th, b[1] + b[3])
                    inter = max(x1 - x0, 0) * max(y1 - y0, 0)
                    union = tw * th + b[2] * b[3] - inter
                    return inter / union if union else 0.0
                if any(_iou(b) > 0.3 for b in boxes):
                    continue
                neg_feats.append(hog_feature(
                    img, [x, y, tw, th]))
        if not pos_feats or not neg_feats:
            err(name, "نمونهٔ مثبت و منفی کافی نیست")
        X = np.array(pos_feats + neg_feats)
        yv = np.array([1.0] * len(pos_feats)
                      + [-1.0] * len(neg_feats))
        # ridge linear classifier (analytic ACF-lite)
        lam = 1.0
        Xb = np.column_stack([X, np.ones(len(X))])
        coef = np.linalg.solve(
            Xb.T @ Xb + lam * np.eye(Xb.shape[1]),
            Xb.T @ yv)
        return acf_detector_struct(
            "acf", train_size, coef[:-1], coef[-1])

    def acf_object_detector(it, a):
        name = "acfObjectDetector"
        if len(a) != 2:
            err(name, "acfObjectDetector(classifier,"
                "trainingOptions) می‌خواهد؛ ساخت از راه "
                "trainACFObjectDetector است")
        cf = fields_of(a[0])
        tf = fields_of(a[1])
        if cf is None or tf is None:
            err(name, "classifier و trainingOptions "
                "ساختار باشد")
        weights = np.asarray(cf.get("Weights", []),
                             dtype=float).ravel()
        bias = float(np.asarray(cf.get("Bias", [[0.0]]))
                     .ravel()[0])
        size = np.asarray(
            tf.get("ObjectTrainingSize", [[32, 32]]),
            dtype=float).ravel()
        model = tf.get("ModelName", "acf")
        return acf_detector_struct(model, size, weights,
                                   bias)

    def people_detector(it, a):
        name = "peopleDetector"
        model = "medium-network"
        if a and text_of(a[0]) is not None:
            model = text_arg(name, a[0], "model")
        return struct_of([
            ("ModelName", model),
            (CLS, "peopleDetector"),
        ])

    def people_detector_acf(it, a):
        name = "peopleDetectorACF"
        model = "inria-100x41"
        if a and text_of(a[0]) is not None:
            model = text_arg(name, a[0], "model",
                             ["inria-100x41",
                              "caltech-50x21"])
        size = [100, 41] if model == "inria-100x41" \
            else [50, 21]
        return struct_of([
            ("ModelName", model),
            ("ObjectTrainingSize",
             np.array([size], dtype=float)),
            (CLS, "peopleDetectorACF"),
        ])

    def detect569(it, a):
        name = "detect"
        if len(a) < 2:
            err(name, "detect(detector,I) می‌خواهد")
        cls = cls_of(a[0])
        if cls in ("peopleDetector", "peopleDetectorACF"):
            err(name, "وزن پیش‌آموزش‌دیدهٔ این آشکارساز "
                "در تراز نیست و جعل نمی‌شود")
        if cls != "acfObjectDetector":
            err(name, "detector شیء acfObjectDetector "
                "باشد")
        f = fields_of(a[0])
        weights = np.asarray(f["Classifier569"],
                             dtype=float).ravel()
        bias = float(np.asarray(f["Bias569"]).ravel()[0])
        size = np.asarray(f["ObjectTrainingSize"],
                          dtype=float).ravel()
        img = nd_of(name, a[1], "I")
        if img.ndim == 3:
            img = img.mean(axis=2)
        rest = list(a[2:])
        roi = None
        if rest and text_of(rest[0]) is None:
            roi = vec_of(name, rest[0], "roi", 4)
            rest = rest[1:]
        opts = opts_of(name, rest, [
            "WindowStride", "NumScaleLevels",
            "SelectStrongest", "MinSize", "Threshold"])
        stride = int_opt(name, opts, "WindowStride", 4, 1)
        threshold = float_opt(name, opts, "Threshold",
                              0.0)
        h, w = img.shape
        th, tw = int(size[0]), int(size[1])
        x_lo, y_lo, x_hi, y_hi = 1, 1, w - tw, h - th
        if roi is not None:
            x_lo, y_lo = int(roi[0]), int(roi[1])
            x_hi = int(roi[0] + roi[2] - tw)
            y_hi = int(roi[1] + roi[3] - th)
        cand = []
        for y in range(y_lo, max(y_hi, y_lo) + 1, stride):
            for x in range(x_lo, max(x_hi, x_lo) + 1,
                           stride):
                feat = hog_feature(img, [x, y, tw, th])
                if len(feat) != len(weights):
                    err(name, "ابعاد طبقه‌بند ناسازگار است")
                score = float(feat @ weights + bias)
                if score > threshold:
                    cand.append(([x, y, tw, th], score))
        # non-maximum suppression by overlap
        cand.sort(key=lambda c: -c[1])
        kept = []
        for box, score in cand:
            def iou(b):
                x0 = max(box[0], b[0])
                y0 = max(box[1], b[1])
                x1 = min(box[0] + box[2], b[0] + b[2])
                y1 = min(box[1] + box[3], b[1] + b[3])
                inter = max(x1 - x0, 0) * max(y1 - y0, 0)
                union = box[2] * box[3] + b[2] * b[3] \
                    - inter
                return inter / union if union else 0.0
            if all(iou(b) < 0.5 for b, _ in kept):
                kept.append((box, score))
        bboxes = np.array([b for b, _ in kept],
                          dtype=float).reshape(-1, 4)
        scores = np.array([s for _, s in kept],
                          dtype=float).reshape(-1, 1)
        return multi_out(it, [bboxes, scores])

    # ---------- MSER PixelList / cc (D8) ----------
    def with_pixel_list(v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "MSERRegions":
            return v
        if "PixelList" in f:
            return v
        pairs = []
        for k, val in f.items():
            pairs.append((k, val))
            if k == "Orientation":
                pl = f.get("PixelList566", [])
                pairs.append(("PixelList", [
                    np.array([[x + 1.0, y + 1.0]
                              for x, y in region],
                             dtype=float).reshape(-1, 2)
                    if len(region) else np.zeros((0, 2))
                    for region in pl]))
        return struct_of(pairs)

    def detect_mser569(it, a):
        out = ORIG["detectMSERFeatures"](it, a)
        vals = out if isinstance(out, tuple) else None
        if vals is None:
            return with_pixel_list(out)
        regions = with_pixel_list(vals[0])
        if len(vals) < 2:
            return multi_out(it, [regions])
        cc_f = fields_of(vals[1])
        pairs = [(k, v) for k, v in cc_f.items()
                 if k != CLS]
        pl = fields_of(regions).get("PixelList", [])
        img_shape = np.asarray(cc_f["ImageSize"],
                               dtype=float).ravel()
        idx_list = []
        for region in pl:
            if len(region):
                idx = (region[:, 0] - 1) * img_shape[0] \
                    + region[:, 1]
            else:
                idx = np.zeros(0)
            idx_list.append(idx.reshape(-1, 1))
        pairs.append(("PixelIdxList", idx_list))
        pairs.append((CLS, "cc566"))
        return multi_out(it, [regions, struct_of(pairs)])

    def mser_regions569(it, a):
        return with_pixel_list(ORIG["MSERRegions"](it, a))

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        note = "\nگام ۵۶۹: " + note
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = head.rstrip() + note \
                + "\nمثال:" + tail
        else:
            help_text = help_text + note
        S[name] = (fn, help_text,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    reg("selectStrongest", select_strongest,
        "[pointsOut,indices] = selectStrongest(points,N)\n"
        "قوی‌ترین نقطه‌ها بر پایهٔ Metric.\n"
        "مثال: p=SURFPoints([1 2;3 4],'Metric',[1;9]); "
        "q=selectStrongest(p,1); s=q.Location(1)", (-1, 2))
    reg("selectUniform", select_uniform,
        "[pointsOut,indices] = selectUniform(points,N,"
        "imageSize)\n"
        "زیرمجموعهٔ یکنواخت توزیع‌شدهٔ قوی‌ترین نقطه‌ها.\n"
        "مثال: p=SURFPoints([1 1;50 50;99 99],"
        "'Metric',[1;2;3]); q=selectUniform(p,2,"
        "[100 100]); s=q.Count", (-1, 2))
    reg("selectMetricThreshold", select_metric_threshold,
        "[pointsOut,indices] = selectMetricThreshold("
        "points,threshold)\n"
        "نقطه‌های با Metric دست‌کم آستانه.\n"
        "مثال: p=SURFPoints([1 2;3 4],'Metric',[1;9]); "
        "q=selectMetricThreshold(p,5); s=q.Count",
        (-1, 2))
    reg("estimateCameraParameters",
        estimate_camera_parameters,
        "[cameraParams,imagesUsed,estimationErrors] = "
        "estimateCameraParameters(imagePoints,"
        "worldPoints,Name,Value)\n"
        "کالیبراسیون تک یا استریو؛ ImageSize و "
        "WorldUnits و EstimateSkew و "
        "EstimateTangentialDistortion و "
        "NumRadialDistortionCoefficients.\n"
        "مثال: w=generateCheckerboardPoints([6 7],10); "
        "k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); ip1=worldToImage(k,eye(3),"
        "[0 0 500],w); ip2=worldToImage(k,eye(3),"
        "[10 0 520],w); ip=cat(3,ip1,ip2); "
        "cp=estimateCameraParameters(ip,w,'ImageSize',"
        "[480 640]); s=cp.FocalLength(1)", (-1, 3))
    reg("stereoParameters", stereo_parameters,
        "stereoParams = stereoParameters("
        "cameraParameters1,cameraParameters2,"
        "poseCamera2)\n"
        "پارامترهای سامانهٔ استریو با PoseCamera2 و "
        "FundamentalMatrix و EssentialMatrix.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); cp=cameraParameters('Intrinsics',k); "
        "sp=stereoParameters(cp,cp,rigidtform3d(eye(3),"
        "[-100 0 0])); s=sp.TranslationOfCamera2(1)")
    reg("rectifyStereoImages", rectify_stereo_images,
        "[J1,J2,reprojectionMatrix,camMatrix1,"
        "camMatrix2,R1,R2] = rectifyStereoImages(I1,I2,"
        "stereoParams,interp,Name,Value)\n"
        "راست‌سازی استریو؛ OutputView پیش‌فرض valid و "
        "full و FillValues.\n"
        "مثال: k=cameraIntrinsics([500 500],[32 32],"
        "[64 64]); cp=cameraParameters('Intrinsics',k); "
        "sp=stereoParameters(cp,cp,rigidtform3d(eye(3),"
        "[-10 0 0])); [J1,J2,Q]=rectifyStereoImages("
        "ones(64,64),ones(64,64),sp); s=Q(3,4)",
        (-1, 7))
    reg("fisheyeIntrinsics", fisheye_intrinsics,
        "intrinsics = fisheyeIntrinsics("
        "mappingCoefficients,distortionCenter,imageSize)\n"
        "پارامترهای درونی چشم‌ماهی با مدل Scaramuzza و "
        "StretchMatrix.\n"
        "مثال: fi=fisheyeIntrinsics([300 0 -0.001 0],"
        "[320 240],[480 640]); s=fi.MappingCoefficients(1)")
    reg("undistortFisheyeImage", undistort_fisheye_image,
        "[J,camIntrinsics] = undistortFisheyeImage(I,"
        "intrinsics,interp,Name,Value)\n"
        "حذف اعوجاج چشم‌ماهی؛ OutputView و ScaleFactor "
        "و FillValues.\n"
        "مثال: fi=fisheyeIntrinsics([32 0 0 0],[32 32],"
        "[64 64]); J=undistortFisheyeImage("
        "ones(64,64),fi); s=J(32,32)", (-1, 2))
    reg("undistortFisheyePoints",
        undistort_fisheye_points,
        "[undistortedPoints,camIntrinsics] = "
        "undistortFisheyePoints(points,intrinsics)\n"
        "نقطه‌های چشم‌ماهی در دوربین پین‌هول مجازی.\n"
        "مثال: fi=fisheyeIntrinsics([300 0 0 0],"
        "[320 240],[480 640]); p=undistortFisheyePoints("
        "[320 240],fi); s=p(1)", (-1, 2))
    reg("pointTrack", point_track_ctor,
        "track = pointTrack(viewIds,points)\n"
        "نقطهٔ متناظر در چند نما با ViewIds و Points.\n"
        "مثال: t=pointTrack([1 2],[10 20;11 20]); "
        "s=t.ViewIds(2)")
    reg("triangulateMultiview", triangulate_multiview,
        "[worldPoints,reprojectionErrors,validIndex] = "
        "triangulateMultiview(pointTracks,cameraPoses,"
        "intrinsics)\n"
        "موقعیت سه‌بعدی از چند نما.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); t={pointTrack([1 2],"
        "[320 240;270 240])}; poses=struct('ViewId',"
        "{1;2},'Orientation',{eye(3);eye(3)},"
        "'Location',{[0 0 0];[1 0 0]}); "
        "w=triangulateMultiview(t,poses,k); s=w(3)",
        (-1, 3))
    reg("bundleAdjustment", bundle_adjustment,
        "[xyzRefinedPoints,refinedPoses,"
        "reprojectionErrors] = bundleAdjustment("
        "xyzPoints,pointTracks,cameraPoses,intrinsics)\n"
        "پالایش نقطه‌ها و ژست‌ها با کمینهٔ خطای "
        "بازتصویر.\n"
        "مثال: k=cameraIntrinsics([500 500],[320 240],"
        "[480 640]); t={pointTrack([1 2],"
        "[320 240;270 240])}; poses=struct('ViewId',"
        "{1;2},'Orientation',{eye(3);eye(3)},"
        "'Location',{[0 0 0];[1 0 0]}); "
        "w=bundleAdjustment([0 0 10],t,poses,k); s=w(3)",
        (-1, 3))
    reg("reconstructScene", reconstruct_scene,
        "xyzPoints = reconstructScene(disparityMap,"
        "reprojectionMatrix)\n"
        "صحنهٔ سه‌بعدی از نقشهٔ اختلاف منظر؛ خروجی "
        "M در N در 3.\n"
        "مثال: Q=[1 0 0 -32;0 1 0 -32;0 0 0 5;"
        "0 0 0.01 0]; xyz=reconstructScene("
        "10*ones(4,4),Q); s=xyz(1,1,3)")
    reg("insertObjectAnnotation",
        insert_object_annotation,
        "J = insertObjectAnnotation(I,shape,position,"
        "label,Name,Value)\n"
        "حاشیه‌نویسی rectangle و circle و line با Color "
        "و LineWidth.\n"
        "مثال: J=insertObjectAnnotation(zeros(40,40),"
        "'rectangle',[5 5 20 20],'obj'); s=J(5,5)")
    reg("acfObjectDetector", acf_object_detector,
        "detector = acfObjectDetector(classifier,"
        "trainingOptions)\n"
        "آشکارساز ACF از طبقه‌بند و گزینه‌های آموزش؛ "
        "ساخت معمول از trainACFObjectDetector است.\n"
        "مثال: d=acfObjectDetector(struct('Weights',"
        "zeros(1,144),'Bias',0),struct("
        "'ObjectTrainingSize',[32 32])); "
        "s=d.ObjectTrainingSize(1)")
    reg("trainACFObjectDetector", train_acf,
        "detector = trainACFObjectDetector(trainingData,"
        "Name,Value)\n"
        "آموزش آشکارساز ACF از تصویرها و جعبه‌ها.\n"
        "مثال: I=zeros(80,80); I(20:50,20:50)=1; "
        "d=trainACFObjectDetector({I,[20 20 31 31]}); "
        "s=d.ObjectTrainingSize(1)")
    reg("peopleDetector", people_detector,
        "detector = peopleDetector(model)\n"
        "آشکارساز عمیق پیش‌آموزش‌دیدهٔ انسان؛ وزن آن "
        "در تراز نیست و detect خطای صادقانه می‌دهد.\n"
        "مثال: d=peopleDetector(); s=1")
    reg("peopleDetectorACF", people_detector_acf,
        "detector = peopleDetectorACF(model)\n"
        "آشکارساز ACF انسان با مدل inria-100x41 یا "
        "caltech-50x21؛ وزن پیش‌آموزش در تراز نیست.\n"
        "مثال: d=peopleDetectorACF(); "
        "s=d.ObjectTrainingSize(1)")
    reg("detect", detect569,
        "[bboxes,scores] = detect(detector,I,roi,"
        "Name,Value)\n"
        "آشکارسازی با acfObjectDetector آموزش‌دیده.\n"
        "مثال: I=zeros(80,80); I(20:50,20:50)=1; "
        "d=trainACFObjectDetector({I,[20 20 31 31]}); "
        "[b,sc]=detect(d,I); s=size(b,1)", (-1, 2))
    reg("binaryFeatures", binary_features_ctor,
        "features = binaryFeatures(features)\n"
        "بردارهای ویژگی دودویی با Features و "
        "NumFeatures.\n"
        "مثال: f=binaryFeatures(uint8([1 2 3])); "
        "s=f.NumFeatures")

    override("class", class569,
             "class شیءهای Computer Vision نام کلاس "
             "مستند را می‌دهد.")
    override("isa", isa569,
             "isa کلاس مستند شیءهای Computer Vision را "
             "می‌شناسد.")
    override("isobject", isobject569,
             "شیءهای Computer Vision شیء شمرده می‌شوند.")
    override("fieldnames", fieldnames569,
             "ویژگی‌های عمومی، بی میدان کلاس درونی.")
    override("properties", properties569,
             "ویژگی‌های عمومی شیء.")
    override("methods", methods569,
             "روش‌های مستند هر کلاس.")
    override("disp", disp569,
             "نمایش ویژگی‌های عمومی شیء.")
    override("length", length569,
             "شمار نقطه‌ها یا ویژگی‌های شیء.")
    override("isempty", isempty569,
             "تهی‌بودن شیء نقطه یا ویژگی.")
    override("size", size569,
             "اندازهٔ شیء نقطه به صورت [Count 1].")
    override("extractFeatures", extract_features569,
             "Methodهای SURF و SIFT و KAZE و BRISK و "
             "ORB و FREAK و Auto بر پایهٔ کلاس نقطه و "
             "validPoints هم‌کلاس افزوده شد؛ توصیف‌گر "
             "تحلیلی است و برابری عددی با MATLAB زنده "
             "ادعا نمی‌شود.")
    override("undistortImage", undistort_image569,
             "cubic واقعی Catmull-Rom و بوم full و "
             "valid از منحنی مرزی افزوده شد.")
    override("triangulate", triangulate569,
             "صورت triangulate با stereoParameters "
             "افزوده شد.")
    override("detectCheckerboardPoints",
             detect_checkerboard569,
             "نام فایل و cell نام‌ها و صفحهٔ چرخیده و "
             "PartialDetections با NaN افزوده شد؛ "
             "HighDistortion واقعی ساخته نشد.")
    override("detectMSERFeatures", detect_mser569,
             "PixelList و PixelIdxList مستند افزوده شد.")
    override("MSERRegions", mser_regions569,
             "PixelList مستند افزوده شد.")
    return S
