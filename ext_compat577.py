# -*- coding: utf-8 -*-
"""گام ۵۷۷ — رسیدگی به کاتالوگ D1 تا D8 ماندهٔ Lidar
Toolbox گام ۵۷۴ (لاین ۱ سازگاری).

قراردادها پیش از ساخت از صفحه‌های رسمی MathWorks و مشخصات
قالب‌ها خوانده شد (۲۰۲۶-۱۲-۲۶): planeModel با پارامتر
[a b c d] و معادلهٔ ax+by+cz=d و Normal نانرمال‌شده؛
scanContextDescriptor با NumBins پیش‌فرض [20 60] و
MinPointsPerBin پیش‌فرض 5 و SensorOrigin پیش‌فرض [0 0] و
RadialRange پیش‌فرض گسترهٔ کامل ابر؛ eigenFeature با بردار
هفت‌عنصری [linearity planarity scattering omnivariance
anisotropy eigenentropy changeInCurvature] و Centroid و
extractEigenFeatures با خروجی دوم segments؛ pcmatchfeatures
با صورت دوورودی ویژگی‌ها و RejectRatio پیش‌فرض 0.95؛
lasFileWriter با LasVersion پیش‌فرض "latest" و XYZScale و
XYZOffset پیش‌فرض "auto" و lasFileReader با Count و
NumReturns و NumClasses و FileSourceID و ProjectID و
GPSTimeLimits از نوع duration؛ velodyneFileReader و
hesaiFileReader با DeviceModel اجباری و ousterFileReader با
CalibrationFile اجباری و readFrame و hasFrame و reset و
e57FileReader با FileName و FormatName و GUID و Version و
LibraryVersion و CreationDate و NumPointClouds و
PointCloudIndex و readPointCloud و hasPointCloud و readCRS
و ibeoLidarReader با readMessages؛
pointPillarsObjectDetector با (pcRange,class,anchorBox) و
VoxelSize پیش‌فرض [0.16 0.16] و NumPillars پیش‌فرض 12000
و NumPointsPerPillar پیش‌فرض 100 و ModelName پیش‌فرض ' ' و
detect با Threshold پیش‌فرض 0.5 و SelectStrongest پیش‌فرض
true و MiniBatchSize پیش‌فرض 8؛ estimateBoardCornersCamera
با صورت‌های checkerboard و charuco-board و aprilgrid و
سفارشی و Padding و خروجی 4x3xP متری و boardSize میلی‌متری؛
estimateBoardCornersLidar با (ptCloudArr,clusterThreshold,
boardSize) و PlaneFitDistance و ROI؛
estimateCheckerboardCorners3d با (I,intrinsics,checkerSize)
و Padding و خروجی دوم boardSize و سوم imagesUsed؛ و
estimateLidarCameraTransform با imageCorners دوبعدی
4x2xP به‌همراه intrinsics. قالب VLP-16 از راهنمای رسمی
Velodyne (بستهٔ 1206 بایتی، دوازده بلوک 100 بایتی با نشان
FFEE و آزیموت صدم‌درجه و فاصلهٔ 2 میلی‌متری و زاویه‌های
عمودی جدول کانال) و E57 از مشخصات ASTM (سرآیند 48 بایتی
ASTM-E57، صفحهٔ 1024 بایتی با 4 بایت CRC، بخش XML و
CompressedVector با بستهٔ داده و bytestream بیت‌بسته) و
PCAP از مشخصات آن (magic و پیوند اترنت و UDP) خوانده شد.
ثبت با glob خودکار ext_*.py است و این ماژول پس از
ext_fuzz574 و ext_compat573 بار می‌شود؛ mr.py دست نخورده
است.

D1 نیمه: پروتکل شیء (class و isa و isobject و fieldnames
و properties و methods و disp و length و isempty و size)
برای شیءهای LidarClass574 ساخته شد؛ مانده با پین: شیءها
همچنان ساختارپایه‌اند و نحو نقطه‌ای روش (reader.readFrame)
قلاب mr.py می‌خواهد.
D2 نگه‌داشته: LAZ فشرده (LASzip) ساخته نشد و خطای نام‌دار
می‌دهد؛ فشرده‌سازی جعلی با پسوند .laz نوشته نمی‌شود.
D3 نیمه: هر پنج خواننده با امضای مستند ساخته شد؛ PCAP
واقعی خوانده می‌شود و قاب VLP-16 (و PuckLITE و PuckHiRes
با همان جدول) به ابر نقطه بدل می‌شود و E57 واقعی
(CompressedVector با Float و Integer و ScaledInteger و
مختصات دکارتی و کروی) خوانده می‌شود؛ مانده با پین:
کالیبراسیون مدل‌های دیگر Velodyne و بار دادهٔ Ouster و
Hesai و پیام‌های IDC خوانده نمی‌شود و خطای صادقانه
می‌دهد.
D4 نیمه: pointPillarsObjectDetector با ویژگی‌ها و
پیش‌فرض‌های مستند ساخته شد و detect روی آشکارساز
آموزش‌ندیده خطای صادقانه می‌دهد؛ دو نام
squeezesegv2ObjectDetector و pointnetplusObjectDetector
در مستند MathWorks نیستند (فقط squeezesegv2Layers و
pointnetplusLayers هست) و ساخته نشدند؛ شبکهٔ آموزش‌دیده و
آموزش در پین است.
D5 نیمه: نمایشگرها پروتکل شیء و گزینهٔ Method مستند
(overlay پیش‌فرض و montage) گرفتند؛ مانده با پین: Axes
واقعی و رسم سه‌بعدی نیست و class برابر 'axes' است نه
'matlab.graphics.axis.Axes'.
D6 نیمه: extractEigenFeatures بردار هفت‌عنصری مستند و
خروجی دوم segments گرفت و eigenFeature ساخته شد و
scanContextDescriptor گزینه‌های مستند گرفت؛ مانده با
پین: مقیاس صدی FPFH در مستند MathWorks نیامد و
نرمال‌سازی جمع یک ماند و برابری عددی با MATLAB زنده
وارسی نشده است.
D7 نیمه: هر سه تابع گوشهٔ صفحه و صورت دوبعدی
estimateLidarCameraTransform ساخته شد؛ ماندهٔ برچسب:
ترتیب گوشه و قرارداد Padding و جهت شبکهٔ صفحه از متن
صفحه‌ها قطعی نشد و برابری عددی با MATLAB ادعا نمی‌شود.
D8 جزئی: پیش‌فرض‌های LasVersion و XYZScale و XYZOffset و
NumBins و MinPointsPerBin و SensorOrigin و RejectRatio و
VoxelSize و NumPillars و NumPointsPerPillar و Threshold و
معادلهٔ صفحه از سند وارسی و نشانده شد؛ ماندهٔ برچسب در
compat577-fa.md است.
"""

import datetime as _dt
import json
import math
import os
import struct as _st
import xml.etree.ElementTree as _et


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
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    DateTimeArray = H["DateTimeArray"]
    DurationArray = H["DurationArray"]
    datenum_of = H["datenum_of"]
    cat = "لیدار"
    CLS = "LidarClass574"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    LIDAR_CLS = (
        "planeModel", "sphereModel", "cylinderModel",
        "cuboidModel", "lidarPointAttributes",
        "lasFileReader", "lasFileWriter",
        "lidarCameraCalibrator", "eigenFeature", "axes",
        "pcplayer", "pcviewer", "lidarCameraErrors",
        "velodyneFileReader", "ousterFileReader",
        "hesaiFileReader", "e57FileReader",
        "ibeoLidarReader", "pointPillarsObjectDetector")
    METHODS = {
        "lasFileReader": ["readPointCloud"],
        "lasFileWriter": ["writePointCloud"],
        "velodyneFileReader": ["readFrame", "hasFrame",
                               "reset"],
        "ousterFileReader": ["readFrame", "hasFrame",
                             "reset"],
        "hesaiFileReader": ["readFrame", "hasFrame",
                            "reset"],
        "e57FileReader": ["readPointCloud", "hasPointCloud",
                          "readCRS", "reset"],
        "ibeoLidarReader": ["readMessages"],
        "pointPillarsObjectDetector": ["detect"],
    }

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(pairs):
        if isinstance(pairs, dict):
            pairs = list(pairs.items())
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cls_of(v):
        if isinstance(v, StructArray) and CLS in v.fields:
            for r in v.data:
                for cell in r:
                    if cell.get(CLS) in LIDAR_CLS:
                        return cell[CLS]
        return None

    def is_lidar(v):
        return cls_of(v) is not None

    def public_fields(f):
        return [k for k in f
                if k != CLS and k not in ("ModelClass",)
                and not k.endswith("577")
                and not k.startswith("_")]

    def arr(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray, TableArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def vec(name, v, what, n=None):
        a = arr(name, v, what).ravel()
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
            for x in allowed:
                if t.lower() == x.lower():
                    return x
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " باشد")
        return t

    def logical(name, v, what):
        if isinstance(v, str):
            v = v.strip().lower()
            if v in ("true", "1"):
                return True
            if v in ("false", "0"):
                return False
            err(name, f"{what} منطقی باشد")
        a = arr(name, v, what)
        if a.size != 1 or a.ravel()[0] not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر باشد")
        return bool(a.ravel()[0])

    def int_of(name, v, what, lo=None, hi=None):
        x = scalar(name, v, what)
        if x != int(x) or not math.isfinite(x):
            err(name, f"{what} عدد صحیح باشد")
        if lo is not None and x < lo:
            err(name, f"{what} دست‌کم {lo} باشد")
        if hi is not None and x > hi:
            err(name, f"{what} حداکثر {hi} باشد")
        return int(x)

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def col(v):
        return np.asarray(v, dtype=float).reshape(-1, 1)

    def cloud_struct(loc, color=None, intensity=None,
                     normal=None):
        loc = np.asarray(loc, dtype=float).reshape(-1, 3)
        pairs = [("Location", loc.copy()),
                 ("Count", np.array([[float(len(loc))]]))]
        for i, ax in enumerate("XYZ"):
            if len(loc):
                pairs.append((ax + "Limits",
                              row([loc[:, i].min(),
                                   loc[:, i].max()])))
            else:
                pairs.append((ax + "Limits",
                              row([np.inf, -np.inf])))
        pairs.append(("IsOrganized", np.array([[False]])))
        if color is not None:
            pairs.append(("Color",
                          np.asarray(color, dtype=float)
                          .reshape(-1, 3)))
        if intensity is not None:
            pairs.append(("Intensity",
                          col(np.asarray(intensity,
                                         dtype=float).ravel())))
        if normal is not None:
            pairs.append(("Normal",
                          np.asarray(normal, dtype=float)
                          .reshape(-1, 3)))
        pairs.append(("PointCloudClass", "pointCloud"))
        return struct_of(pairs)

    def cloud_of(name, v, what="ptCloud"):
        f = fields_of(v)
        if f is None or "Location" not in f:
            err(name, f"{what} شیء pointCloud باشد")
        loc = np.asarray(f["Location"], dtype=float)
        if loc.ndim == 3:
            loc = loc.reshape(-1, 3)
        if loc.size == 0:
            loc = loc.reshape(0, 3)
        if loc.ndim != 2 or loc.shape[1] != 3:
            err(name, f"{what}.Location ماتریس Mx3 باشد")
        return f, loc

    def tform_struct(A, cls="rigidtform3d"):
        A = np.asarray(A, dtype=float)
        return struct_of([
            ("Rotation", A[:3, :3].copy()),
            ("Translation", row(A[:3, 3])),
            ("A", A.copy()),
            ("TformClass", cls),
        ])

    def intrinsics_of(name, v):
        f = fields_of(v)
        if f is not None and "FocalLength" in f:
            fl = vec(name, f["FocalLength"],
                     "intrinsics.FocalLength", 2)
            pp = vec(name, f["PrincipalPoint"],
                     "intrinsics.PrincipalPoint", 2)
            size = None
            if "ImageSize" in f:
                size = vec(name, f["ImageSize"],
                           "intrinsics.ImageSize", 2)
            return fl, pp, size
        K = arr(name, v, "intrinsics")
        if K.shape == (3, 3):
            return (np.array([K[0, 0], K[1, 1]]),
                    np.array([K[0, 2], K[1, 2]]), None)
        err(name, "intrinsics شیء cameraIntrinsics باشد")

    def duration_s(seconds):
        return DurationArray(
            [[float(s) / 86400.0 for s in seconds]], "s")

    # ---------- D1: object protocol ----------
    def class577(it, a):
        if a and is_lidar(a[0]):
            return cls_of(a[0])
        return ORIG["class"](it, a)

    def isa577(it, a):
        if len(a) == 2 and is_lidar(a[0]):
            want = text_of(a[1])
            if want is None:
                err("isa", "isa(x,'class') می‌خواهد")
            return np.array([[want == cls_of(a[0])]])
        return ORIG["isa"](it, a)

    def isobject577(it, a):
        if a and is_lidar(a[0]):
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def fieldnames577(it, a):
        if a and is_lidar(a[0]):
            f = fields_of(a[0])
            if f is None:
                f = a[0].data[0][0]
            return CellArray([[x] for x in public_fields(f)])
        return ORIG["fieldnames"](it, a)

    def properties577(it, a):
        if a and is_lidar(a[0]):
            return fieldnames577(it, a)
        return ORIG["properties"](it, a)

    def methods577(it, a):
        if a and is_lidar(a[0]):
            return CellArray(
                [[x] for x in METHODS.get(cls_of(a[0]), [])])
        return ORIG["methods"](it, a)

    def disp577(it, a):
        if a and is_lidar(a[0]):
            f = fields_of(a[0])
            if f is None:
                f = a[0].data[0][0]
                shape = a[0].shape
                print(f"  {shape[0]}x{shape[1]} "
                      f"{cls_of(a[0])} array with properties:")
                for key in public_fields(f):
                    print(f"    {key}")
                return np.zeros((0, 0))
            print(f"  {cls_of(a[0])} with properties:")
            for key in public_fields(f):
                v = f[key]
                if isinstance(v, np.ndarray) and v.size == 1:
                    shown = f"{float(v.ravel()[0]):g}"
                elif isinstance(v, np.ndarray):
                    shown = ("[" + "x".join(
                        str(s) for s in v.shape)
                        + f" {v.dtype.name}]")
                elif isinstance(v, StructArray):
                    shown = (f"[{v.shape[0]}x{v.shape[1]}"
                             " struct]")
                elif isinstance(v, StringArray):
                    shown = "[string]"
                elif isinstance(v, CellArray):
                    shown = (f"{{{v.shape[0]}x{v.shape[1]}"
                             " cell}")
                elif isinstance(v, TableArray):
                    shown = (f"[{v.shape[0]}x{v.shape[1]}"
                             " table]")
                else:
                    shown = repr(v)
                print(f"    {key}: {shown}")
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    def length577(it, a):
        if a and is_lidar(a[0]):
            return np.array([[float(max(a[0].shape))]])
        return ORIG["length"](it, a)

    def isempty577(it, a):
        if a and is_lidar(a[0]):
            return np.array([[False]])
        return ORIG["isempty"](it, a)

    def size577(it, a):
        if a and is_lidar(a[0]):
            if len(a) == 2:
                d = int_of("size", a[1], "dim", 1)
                s = a[0].shape
                return np.array(
                    [[float(s[d - 1] if d <= len(s) else 1)]])
            return row(a[0].shape)
        return ORIG["size"](it, a)

    # ---------- D6: eigen features / scan context ----------
    def eigen_feature_struct(feat, cen):
        return struct_of([
            ("Feature", row(feat)),
            ("Centroid", row(cen)),
            (CLS, "eigenFeature")])

    def b_eigen_feature(it, a):
        name = "eigenFeature"
        need(name, a, 2, 2)
        feat = vec(name, a[0], "featureVector", 7)
        cen = vec(name, a[1], "centroid", 3)
        return eigen_feature_struct(feat, cen)

    def b_extract_eigen577(it, a):
        name = "extractEigenFeatures"
        need(name, a, 2, 2)
        _, loc = cloud_of(name, a[0])
        labels = vec(name, a[1], "labels")
        if len(labels) != len(loc):
            err(name, "labels هم‌طول ابر باشد")
        segs = sorted(set(labels[labels > 0].astype(int)))
        if not segs:
            err(name, "برچسب مثبت نیست")
        data, seg_data = [], []
        for s in segs:
            pts = loc[labels == s]
            cen = pts.mean(0)
            X = pts - cen
            cov = X.T @ X / max(len(pts), 1)
            ev = np.maximum(
                np.linalg.eigvalsh(cov)[::-1], 0.0)
            l1, l2, l3 = ev
            eps = 1e-300
            total = max(ev.sum(), eps)
            feat = np.array([
                (l1 - l2) / max(l1, eps),
                (l2 - l3) / max(l1, eps),
                l3 / max(l1, eps),
                (max(l1 * l2 * l3, 0.0)) ** (1 / 3),
                (l1 - l3) / max(l1, eps),
                -sum((e / total) * math.log(e / total)
                     for e in ev if e > 0),
                l3 / total])
            data.append({"Feature": row(feat),
                         "Centroid": row(cen),
                         CLS: "eigenFeature"})
            seg = fields_of(cloud_struct(pts))
            seg_data.append(seg)
        features = StructArray(
            ["Feature", "Centroid", CLS], [data])
        seg_fields = list(seg_data[0].keys())
        segments = StructArray(seg_fields, [seg_data])
        return multi_out(it, [features, segments])

    def b_scan_context577(it, a):
        name = "scanContextDescriptor"
        need(name, a, 1, 11)
        _, loc = cloud_of(name, a[0])
        o = opts_of(name, a[1:], [
            "NumBins", "MinPointsPerBin", "SensorOrigin",
            "RadialRange", "NumRingBins", "NumSectorBins",
            "MaxRadius"])
        legacy = any(k in o for k in (
            "NumRingBins", "NumSectorBins", "MaxRadius"))
        rings, sectors = 20, 60
        if "NumBins" in o:
            nb = vec(name, o["NumBins"], "NumBins", 2)
            if np.any(nb != np.round(nb)) or np.any(nb < 1):
                err(name, "NumBins دو عدد صحیح مثبت باشد")
            rings, sectors = int(nb[0]), int(nb[1])
        if "NumRingBins" in o:
            rings = int_of(name, o["NumRingBins"],
                           "NumRingBins", 1)
        if "NumSectorBins" in o:
            sectors = int_of(name, o["NumSectorBins"],
                             "NumSectorBins", 1)
        origin = vec(name, o["SensorOrigin"],
                     "SensorOrigin", 2) \
            if "SensorOrigin" in o else np.zeros(2)
        xy = loc[:, :2] - origin
        r = np.hypot(xy[:, 0], xy[:, 1])
        if "RadialRange" in o:
            rr = vec(name, o["RadialRange"], "RadialRange", 2)
            if rr[0] < 0 or rr[1] <= rr[0]:
                err(name, "RadialRange بازهٔ افزایشی نامنفی باشد")
            r_lo, r_hi = float(rr[0]), float(rr[1])
        elif "MaxRadius" in o:
            r_lo = 0.0
            r_hi = scalar(name, o["MaxRadius"], "MaxRadius")
            if r_hi <= 0:
                err(name, "MaxRadius مثبت باشد")
        else:
            r_lo = 0.0
            r_hi = float(r.max()) if len(r) else 1.0
            if r_hi <= 0:
                r_hi = 1.0
        if "MinPointsPerBin" in o:
            min_pts = int_of(name, o["MinPointsPerBin"],
                             "MinPointsPerBin", 1)
        else:
            # documented default 5; legacy house options keep
            # the step-574 semantics so its guard stays exact
            min_pts = 1 if legacy else 5
        desc = np.zeros((rings, sectors))
        count = np.zeros((rings, sectors), dtype=int)
        ang = np.mod(np.arctan2(xy[:, 1], xy[:, 0]),
                     2 * math.pi)
        for i in range(len(loc)):
            if r[i] < r_lo or r[i] > r_hi \
                    or not np.isfinite(loc[i]).all():
                continue
            rb = min(rings - 1,
                     int((r[i] - r_lo) / (r_hi - r_lo)
                         * rings))
            sb = min(sectors - 1,
                     int(ang[i] / (2 * math.pi) * sectors))
            if count[rb, sb] == 0:
                desc[rb, sb] = loc[i, 2]
            else:
                desc[rb, sb] = max(desc[rb, sb], loc[i, 2])
            count[rb, sb] += 1
        desc[count < min_pts] = 0.0
        return desc

    def feature_matrix(name, v, what):
        if isinstance(v, StructArray) and "Feature" in v.fields:
            rows = []
            for r in v.data:
                for cell in r:
                    rows.append(np.asarray(
                        cell["Feature"], dtype=float).ravel())
            return np.asarray(rows)
        a = arr(name, v, what)
        if a.ndim != 2:
            err(name, f"{what} ماتریس ویژگی باشد")
        return a

    def b_pcmatch577(it, a):
        name = "pcmatchfeatures"
        need(name, a, 2, 10)
        f1 = feature_matrix(name, a[0], "features1")
        f2 = feature_matrix(name, a[1], "features2")
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            # documented 4-input form with the two clouds
            if len(rest) < 2 or text_of(rest[1]) is not None:
                err(name, "ptCloud1 و ptCloud2 با هم بیایند")
            cloud_of(name, rest[0], "ptCloud1")
            cloud_of(name, rest[1], "ptCloud2")
            rest = rest[2:]
        if f1.shape[1] != f2.shape[1]:
            err(name, "بعد ویژگی‌ها یکسان باشد")
        o = opts_of(name, rest, ["Method", "MatchThreshold",
                                 "RejectRatio", "MaxRatio"])
        text_arg(name, o.get("Method", "Exhaustive"),
                 "Method", ["Exhaustive", "Approximate"])
        threshold = scalar(name, o["MatchThreshold"],
                           "MatchThreshold") \
            if "MatchThreshold" in o else None
        ratio = 0.95
        for key in ("RejectRatio", "MaxRatio"):
            if key in o:
                ratio = scalar(name, o[key], key)
        if not 0 < ratio <= 1:
            err(name, "RejectRatio در (0,1] باشد")
        if not len(f1) or not len(f2):
            return multi_out(it, [np.zeros((0, 2)),
                                  np.zeros((0, 1))])
        D = np.linalg.norm(f1[:, None, :] - f2[None, :, :],
                           axis=2)
        pairs, scores = [], []
        for i in range(len(f1)):
            order = np.argsort(D[i], kind="stable")
            j = int(order[0])
            if int(np.argmin(D[:, j])) != i:
                continue
            if len(order) > 1 and D[i, order[1]] > 0 \
                    and D[i, j] / D[i, order[1]] > ratio:
                continue
            if threshold is not None and D[i, j] > threshold:
                continue
            pairs.append([i + 1, j + 1])
            scores.append(D[i, j])
        return multi_out(it, [
            np.asarray(pairs, dtype=float).reshape(-1, 2),
            col(scores)])

    # ---------- D5: display options ----------
    def show_wrap(orig_name, opt_keys):
        def wrapped(it, a):
            rest = [x for x in a
                    if text_of(x) is not None]
            method = None
            for i, x in enumerate(a):
                if text_of(x) is not None \
                        and text_of(x).lower() == "method" \
                        and i + 1 < len(a):
                    method = text_arg(
                        orig_name, a[i + 1], "Method",
                        ["overlay", "montage"])
            call_args = list(a)
            if orig_name == "pcshowpair":
                stripped, i = [], 0
                while i < len(call_args):
                    if text_of(call_args[i]) is not None \
                            and text_of(call_args[i]).lower() \
                            == "method" \
                            and i + 1 < len(call_args):
                        i += 2
                        continue
                    stripped.append(call_args[i])
                    i += 1
                call_args = stripped
            out = ORIG[orig_name](it, call_args)
            f = fields_of(out)
            if f is not None and orig_name in (
                    "pcshowpair", "pcshowMatchedFeatures"):
                g = dict(f)
                g["Method"] = method or "overlay"
                return StructArray(list(g.keys()), [[g]])
            return out
        return wrapped

    # ---------- D8: LAS documented defaults / reader props ----------
    def b_las_writer577(it, a):
        name = "lasFileWriter"
        need(name, a, 1, 9)
        # documented defaults are strings; translate them to
        # the step-574 numeric form for the original builder
        # and restore the documented surface afterwards
        args = list(a)
        seen = {}
        i = 1
        while i + 1 < len(args) + 1 and i < len(args):
            key = text_of(args[i])
            if key is None or i + 1 >= len(args):
                break
            seen[key] = args[i + 1]
            i += 2
        version = text_arg(name, seen.get("LasVersion",
                                          "latest"),
                           "LasVersion",
                           ["latest", "1.0", "1.1", "1.2",
                            "1.3", "1.4"])
        scale_auto = False
        offset_auto = False
        if "XYZScale" in seen \
                and text_of(seen["XYZScale"]) is not None:
            text_arg(name, seen["XYZScale"], "XYZScale",
                     ["auto"])
            scale_auto = True
        if "XYZOffset" in seen \
                and text_of(seen["XYZOffset"]) is not None:
            text_arg(name, seen["XYZOffset"], "XYZOffset",
                     ["auto"])
            offset_auto = True
        if "XYZScale" not in seen:
            scale_auto = True
        if "XYZOffset" not in seen:
            offset_auto = True
        new_args = [args[0]]
        i = 1
        while i < len(args):
            key = text_of(args[i])
            if key is None or i + 1 >= len(args):
                new_args.append(args[i])
                i += 1
                continue
            if key == "LasVersion":
                new_args += [key, "1.4" if version == "latest"
                             else version]
            elif key in ("XYZScale", "XYZOffset") and \
                    text_of(args[i + 1]) is not None:
                pass  # auto: original default applies
            else:
                new_args += [args[i], args[i + 1]]
            i += 2
        if "LasVersion" not in seen:
            new_args += ["LasVersion", "1.4"]
        out = ORIG[name](it, new_args)
        f = fields_of(out)
        f["LasVersion"] = version
        if scale_auto:
            f["XYZScale577"] = f["XYZScale"]
            f["XYZScale"] = "auto"
        if offset_auto:
            f["XYZOffset577"] = f["XYZOffset"]
            f["XYZOffset"] = "auto"
        return out

    def b_write_point_cloud577(it, a):
        name = "writePointCloud"
        if a:
            f = fields_of(a[0])
            if f is not None and f.get(CLS) == "lasFileWriter":
                g = dict(f)
                if g.get("LasVersion") == "latest":
                    g["LasVersion"] = "1.4"
                if isinstance(g.get("XYZScale"), str):
                    g["XYZScale"] = g.get(
                        "XYZScale577", row([0.001] * 3))
                if isinstance(g.get("XYZOffset"), str):
                    g["XYZOffset"] = g.get(
                        "XYZOffset577", np.zeros((0, 0)))
                writer = StructArray(list(g.keys()), [[g]])
                return ORIG[name](it, [writer] + list(a[1:]))
        return ORIG[name](it, a)

    def b_las_reader577(it, a):
        name = "lasFileReader"
        out = ORIG[name](it, a)
        f = fields_of(out)
        if f is None:
            return out
        path = f["FileName"]
        try:
            with open(path, "rb") as fh:
                header = fh.read(227)
        except OSError:
            return out
        if len(header) >= 227 and header[:4] == b"LASF":
            f["Count"] = np.array(
                [[float(_st.unpack_from("<I", header, 107)[0])]])
            f["FileSourceID"] = np.array(
                [[float(_st.unpack_from("<H", header, 4)[0])]])
            guid = header[8:24]
            f["ProjectID"] = (
                f"{guid[0:4][::-1].hex()}-"
                f"{guid[4:6][::-1].hex()}-"
                f"{guid[6:8][::-1].hex()}-"
                f"{guid[8:10].hex()}-{guid[10:16].hex()}")
        ret_info = f.get("LaserReturnInfo")
        if isinstance(ret_info, TableArray) \
                and ret_info.cols:
            vals = np.asarray(ret_info.cols[0],
                              dtype=float).ravel()
            f["NumReturns"] = np.array(
                [[float(vals.max()) if len(vals) else 1.0]])
        cls_info = f.get("ClassificationInfo")
        if isinstance(cls_info, TableArray) \
                and cls_info.cols:
            vals = np.asarray(cls_info.cols[0],
                              dtype=float).ravel()
            f["NumClasses"] = np.array(
                [[float(vals.max()) if len(vals) else 1.0]])
        gps = f.get("GPSTimeLimits")
        if isinstance(gps, np.ndarray) and gps.size == 2:
            f["GPSTimeLimits"] = duration_s(gps.ravel())
        # rebuild so the new fields are in the field list
        return StructArray(list(f.keys()), [[f]])

    def b_read_point_cloud577(it, a):
        # E57 readers share the documented readPointCloud name
        if a:
            f = fields_of(a[0])
            if f is not None and f.get(CLS) == "e57FileReader":
                return e57_read_point_cloud(it, a)
        return ORIG["readPointCloud"](it, a)

    # ---------- D3: PCAP / Velodyne ----------
    def read_file_bytes(name, path):
        try:
            with open(path, "rb") as fh:
                return fh.read()
        except OSError:
            err(name, f"پرونده یافت نشد: {path}")

    def parse_pcap(name, path):
        data = read_file_bytes(name, path)
        if len(data) < 24:
            err(name, "پرونده PCAP معتبر نیست")
        magic = data[:4]
        if magic == b"\xd4\xc3\xb2\xa1":
            endian, nano = "<", False
        elif magic == b"\xa1\xb2\xc3\xd4":
            endian, nano = ">", False
        elif magic == b"\x4d\x3c\xb2\xa1":
            endian, nano = "<", True
        elif magic == b"\xa1\xb2\x3c\x4d":
            endian, nano = ">", True
        else:
            err(name, "پرونده PCAP معتبر نیست (magic)")
        linktype = _st.unpack_from(endian + "I", data, 20)[0]
        packets = []
        pos = 24
        while pos + 16 <= len(data):
            ts_sec, ts_frac, incl, _orig = _st.unpack_from(
                endian + "IIII", data, pos)
            pos += 16
            if pos + incl > len(data):
                err(name, "پرونده PCAP بریده است")
            frame = data[pos:pos + incl]
            pos += incl
            ts = ts_sec + ts_frac / (1e9 if nano else 1e6)
            payload = udp_payload(frame, linktype)
            if payload is not None:
                packets.append((ts, payload[0], payload[1],
                                payload[2]))
        return packets

    def udp_payload(frame, linktype):
        if linktype == 1:  # Ethernet
            if len(frame) < 14:
                return None
            ethertype = _st.unpack_from(">H", frame, 12)[0]
            off = 14
            if ethertype == 0x8100 and len(frame) >= 18:
                ethertype = _st.unpack_from(">H", frame, 16)[0]
                off = 18
            if ethertype != 0x0800:
                return None
            ip = frame[off:]
        elif linktype == 101:  # raw IP
            ip = frame
        elif linktype == 113:  # Linux cooked
            if len(frame) < 16 or _st.unpack_from(
                    ">H", frame, 14)[0] != 0x0800:
                return None
            ip = frame[16:]
        else:
            return None
        if len(ip) < 20 or ip[0] >> 4 != 4 or ip[9] != 17:
            return None
        ihl = (ip[0] & 0x0F) * 4
        if len(ip) < ihl + 8:
            return None
        sport, dport, ulen = _st.unpack_from(
            ">HHH", ip, ihl)
        body = ip[ihl + 8: ihl + ulen] if ulen >= 8 \
            else ip[ihl + 8:]
        return sport, dport, body

    VLP16_ANGLES = [-15, 1, -13, 3, -11, 5, -9, 7,
                    -7, 9, -5, 11, -3, 13, -1, 15]
    VELODYNE_MODELS = ["VLP16", "PuckLITE", "PuckHiRes",
                       "VLP32C", "HDL32E", "HDL64E",
                       "VLS128", "VelarrayH800"]
    HESAI_MODELS = ["Pandar128E3X", "Pandar64", "PandarQT",
                    "PandarXT32", "PandarXT16", "Pandar40P",
                    "Pandar40M", "QT128", "AT128"]

    def velodyne_packets(packets):
        return [(ts, body) for ts, _s, _d, body in packets
                if len(body) == 1206
                and body[0] == 0xFF and body[1] == 0xEE]

    def velodyne_frames(packets):
        frames, current, prev_az = [], [], None
        for ts, body in velodyne_packets(packets):
            az = _st.unpack_from("<H", body, 2)[0]
            if current and prev_az is not None \
                    and az < prev_az - 18000:
                frames.append(current)
                current = []
            current.append((ts, body))
            prev_az = _st.unpack_from(
                "<H", body, 11 * 100 + 2)[0]
        if current:
            frames.append(current)
        return frames

    def decode_vlp16(frame_packets):
        pts, inten = [], []
        for _ts, body in frame_packets:
            for blk in range(12):
                base = blk * 100
                if body[base] != 0xFF or body[base + 1] != 0xEE:
                    continue
                az = math.radians(
                    _st.unpack_from("<H", body, base + 2)[0]
                    / 100.0)
                for ch in range(32):
                    off = base + 4 + ch * 3
                    raw = _st.unpack_from("<H", body, off)[0]
                    if raw == 0:
                        continue
                    dist = raw * 0.002
                    el = math.radians(
                        VLP16_ANGLES[ch % 16])
                    pts.append([
                        dist * math.cos(el) * math.sin(az),
                        dist * math.cos(el) * math.cos(az),
                        dist * math.sin(el)])
                    inten.append(float(body[off + 2]))
        return (np.asarray(pts, dtype=float).reshape(-1, 3),
                np.asarray(inten, dtype=float))

    def pcap_reader(name, a, cls, models=None,
                    calibration=False):
        need(name, a, 2, 2)
        path = text_arg(name, a[0], "fileName")
        if not path.lower().endswith(".pcap"):
            err(name, "پسوند پرونده .pcap باشد")
        packets = parse_pcap(name, path)
        pairs = [("FileName", path)]
        if calibration:
            calib = text_arg(name, a[1], "calibrationFile")
            raw = read_file_bytes(name, calib)
            try:
                json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                err(name, "پرونده کالیبراسیون JSON معتبر نیست")
            pairs.append(("CalibrationFile", calib))
        else:
            model = text_arg(name, a[1], "deviceModel",
                             models)
            pairs.append(("DeviceModel", model))
        times = [p[0] for p in packets]
        start = times[0] if times else 0.0
        end = times[-1] if times else 0.0
        pairs += [
            ("StartTime", duration_s([start])),
            ("EndTime", duration_s([end])),
            ("CurrentTime", duration_s([start])),
            ("PacketCount577",
             np.array([[float(len(packets))]])),
            (CLS, cls)]
        return struct_of(pairs)

    def b_velodyne_reader(it, a):
        return pcap_reader("velodyneFileReader", a,
                           "velodyneFileReader",
                           VELODYNE_MODELS)

    def b_hesai_reader(it, a):
        return pcap_reader("hesaiFileReader", a,
                           "hesaiFileReader", HESAI_MODELS)

    def b_ouster_reader(it, a):
        return pcap_reader("ousterFileReader", a,
                           "ousterFileReader",
                           calibration=True)

    def reader_frames(name, f):
        packets = parse_pcap(name, f["FileName"])
        if f.get(CLS) == "velodyneFileReader":
            return velodyne_frames(packets), packets
        return None, packets

    def b_has_frame(it, a):
        name = "hasFrame"
        need(name, a, 1, 1)
        f = fields_of(a[0])
        if f is None or f.get(CLS) not in (
                "velodyneFileReader", "ousterFileReader",
                "hesaiFileReader"):
            err(name, "ورودی خوانندهٔ PCAP باشد")
        frames, packets = reader_frames(name, f)
        if frames is not None:
            return np.array([[bool(frames)]])
        return np.array([[bool(packets)]])

    def b_read_frame(it, a):
        name = "readFrame"
        need(name, a, 1, 5)
        f = fields_of(a[0])
        if f is None or f.get(CLS) not in (
                "velodyneFileReader", "ousterFileReader",
                "hesaiFileReader"):
            err(name, "ورودی خوانندهٔ PCAP باشد")
        rest = list(a[1:])
        frame_no = 1
        if rest and text_of(rest[0]) is None:
            if isinstance(rest[0], DurationArray):
                want = float(np.asarray(
                    rest[0].data, dtype=float).ravel()[0]) \
                    * 86400.0
                frames, _p = reader_frames(name, f)
                if frames:
                    starts = [fr[0][0] for fr in frames]
                    frame_no = 1 + sum(
                        1 for s in starts if s < want)
                    frame_no = min(frame_no, len(frames))
            else:
                frame_no = int_of(name, rest[0],
                                  "frameNumber", 1)
            rest = rest[1:]
        opts_of(name, rest, ["ReadMode"])
        cls = f[CLS]
        if cls != "velodyneFileReader":
            err(name, f"بار دادهٔ {cls} در خانه خوانده "
                "نمی‌شود؛ پین D3")
        if f.get("DeviceModel") not in (
                "VLP16", "PuckLITE", "PuckHiRes"):
            err(name, "کالیبراسیون این مدل Velodyne در خانه "
                "ساخته نشده است؛ پین D3")
        frames, _p = reader_frames(name, f)
        if not frames or frame_no > len(frames):
            err(name, "قابی در پرونده نیست")
        pts, inten = decode_vlp16(frames[frame_no - 1])
        return cloud_struct(pts, intensity=inten)

    def b_reset577(it, a):
        if a:
            f = fields_of(a[0])
            if f is not None and f.get(CLS) in (
                    "velodyneFileReader", "ousterFileReader",
                    "hesaiFileReader", "e57FileReader"):
                g = dict(f)
                if "CurrentTime" in g:
                    g["CurrentTime"] = g["StartTime"]
                if "PointCloudIndex" in g:
                    g["PointCloudIndex"] = np.array([[1.0]])
                return StructArray(list(g.keys()), [[g]])
        return ORIG["reset"](it, a)

    def b_ibeo_reader(it, a):
        name = "ibeoLidarReader"
        need(name, a, 1, 1)
        path = text_arg(name, a[0], "fileName")
        if not path.lower().endswith(".idc"):
            err(name, "پسوند پرونده .idc باشد")
        data = read_file_bytes(name, path)
        return struct_of([
            ("FileName", path),
            ("FileSize577", np.array([[float(len(data))]])),
            (CLS, "ibeoLidarReader")])

    def b_read_messages(it, a):
        name = "readMessages"
        need(name, a, 1, 5)
        f = fields_of(a[0])
        if f is not None and f.get(CLS) == "ibeoLidarReader":
            err(name, "پیام‌های IDC در خانه خوانده نمی‌شود؛ "
                "پین D3")
        err(name, "ورودی ibeoLidarReader باشد")

    # ---------- D3: E57 ----------
    def e57_logical(name, path):
        data = read_file_bytes(name, path)
        if len(data) < 48 or data[:8] != b"ASTM-E57":
            err(name, "پرونده E57 معتبر نیست (نشان ASTM-E57)")
        major, minor = _st.unpack_from("<II", data, 8)
        _phys_len, xml_off, xml_len, page_size = \
            _st.unpack_from("<QQQQ", data, 16)
        if page_size < 8 or page_size > 1 << 24:
            err(name, "pageSize پرونده E57 معتبر نیست")
        logical = bytearray()
        for pos in range(0, len(data), page_size):
            logical += data[pos:pos + page_size - 4]
        return bytes(logical), major, minor, xml_off, \
            xml_len, page_size

    def phys_to_logical(phys, page_size):
        return (phys // page_size) * (page_size - 4) \
            + phys % page_size

    def xml_tag(elem):
        return elem.tag.rsplit("}", 1)[-1]

    def xml_child(elem, tag):
        for child in elem:
            if xml_tag(child) == tag:
                return child
        return None

    def xml_text(elem, tag, default=""):
        child = xml_child(elem, tag) if elem is not None \
            else None
        if child is None or child.text is None:
            return default
        return child.text.strip()

    def e57_parse(name, path):
        logical, major, minor, xml_off, xml_len, page = \
            e57_logical(name, path)
        start = phys_to_logical(xml_off, page)
        xml_bytes = logical[start:start + xml_len]
        try:
            root = _et.fromstring(xml_bytes)
        except _et.ParseError:
            err(name, "بخش XML پرونده E57 معتبر نیست")
        scans = []
        data3d = xml_child(root, "data3D")
        if data3d is not None:
            for child in data3d:
                if xml_tag(child) == "vectorChild":
                    scans.append(child)
        return {"logical": logical, "major": major,
                "minor": minor, "page": page, "root": root,
                "scans": scans}

    def b_e57_reader(it, a):
        name = "e57FileReader"
        need(name, a, 1, 1)
        path = text_arg(name, a[0], "fileName")
        if not path.lower().endswith(".e57"):
            err(name, "پسوند پرونده .e57 باشد")
        info = e57_parse(name, path)
        root = info["root"]
        pairs = [
            ("FileName", path),
            ("FormatName", xml_text(root, "formatName")),
            ("GUID", xml_text(root, "guid")),
            ("Version", f"{info['major']}.{info['minor']}"),
            ("LibraryVersion",
             xml_text(root, "e57LibraryVersion")),
        ]
        created = xml_child(root, "creationDateTime")
        gps = xml_text(created, "dateTimeValue")
        if gps:
            when = _dt.datetime(1980, 1, 6,
                                tzinfo=_dt.timezone.utc) \
                + _dt.timedelta(seconds=float(gps))
            pairs.append(("CreationDate", DateTimeArray(
                [[datenum_of(when.replace(tzinfo=None))]])))
        pairs += [
            ("NumPointClouds",
             np.array([[float(len(info["scans"]))]])),
            ("PointCloudIndex", np.array([[1.0]])),
            (CLS, "e57FileReader")]
        return struct_of(pairs)

    def bit_unpack(stream, count, width):
        if width == 0:
            return np.zeros(count, dtype=np.int64)
        out = np.zeros(count, dtype=np.int64)
        acc, acc_bits, pos = 0, 0, 0
        mask = (1 << width) - 1
        for i in range(count):
            while acc_bits < width:
                if pos >= len(stream):
                    acc |= 0 << acc_bits
                    acc_bits += 8
                else:
                    acc |= stream[pos] << acc_bits
                    pos += 1
                    acc_bits += 8
            out[i] = acc & mask
            acc >>= width
            acc_bits -= width
        return out

    def e57_decode_scan(name, info, scan):
        points = xml_child(scan, "points")
        if points is None:
            err(name, "اسکن E57 بخش points ندارد")
        file_off = int(points.get("fileOffset", "0"))
        record_count = int(points.get("recordCount", "0"))
        proto = xml_child(points, "prototype")
        fields = list(proto) if proto is not None else []
        logical, page = info["logical"], info["page"]
        start = phys_to_logical(file_off, page)
        if start + 32 > len(logical) \
                or logical[start] != 1:
            err(name, "بخش CompressedVector معتبر نیست")
        section_len = _st.unpack_from(
            "<Q", logical, start + 8)[0]
        end = min(len(logical), start + section_len)
        streams = [bytearray() for _ in fields]
        pos = start + 32
        while pos + 6 <= end:
            packet_type = logical[pos]
            packet_len = _st.unpack_from(
                "<H", logical, pos + 2)[0] + 1
            if packet_len < 6 or pos + packet_len > end + 4:
                break
            if packet_type == 1:
                n_streams = _st.unpack_from(
                    "<H", logical, pos + 4)[0]
                if n_streams == len(fields):
                    lengths = [
                        _st.unpack_from(
                            "<H", logical,
                            pos + 6 + 2 * i)[0]
                        for i in range(n_streams)]
                    body = pos + 6 + 2 * n_streams
                    for i, ln in enumerate(lengths):
                        streams[i] += logical[body:body + ln]
                        body += ln
            aligned = (packet_len + 3) & ~3
            nxt = pos + aligned
            if nxt + 6 <= end and logical[nxt] not in (0, 1):
                nxt = pos + packet_len
            if nxt <= pos:
                break
            pos = nxt
        columns = {}
        for field, stream in zip(fields, streams):
            tag = xml_tag(field)
            ftype = field.get("type", "")
            if ftype == "Float":
                if field.get("precision") == "single":
                    vals = np.frombuffer(
                        bytes(stream[:4 * record_count]),
                        dtype="<f4").astype(float)
                else:
                    vals = np.frombuffer(
                        bytes(stream[:8 * record_count]),
                        dtype="<f8").astype(float)
                if len(vals) < record_count:
                    vals = np.pad(
                        vals, (0, record_count - len(vals)))
            elif ftype in ("Integer", "ScaledInteger"):
                lo = int(field.get("minimum", "0"))
                hi = int(field.get(
                    "maximum", str(2 ** 63 - 1)))
                width = max(0, (hi - lo).bit_length())
                raw = lo + bit_unpack(
                    bytes(stream), record_count, width)
                vals = raw.astype(float)
                if ftype == "ScaledInteger":
                    scale = float(field.get("scale", "1"))
                    offset = float(field.get("offset", "0"))
                    vals = vals * scale + offset
            else:
                continue
            columns[tag] = vals
        return columns, record_count

    def e57_read_point_cloud(it, a):
        name = "readPointCloud"
        need(name, a, 1, 2)
        f = fields_of(a[0])
        path = f["FileName"]
        info = e57_parse(name, path)
        idx = int_of(name, a[1], "ptCloudNum", 1) \
            if len(a) == 2 else int(
                np.asarray(f["PointCloudIndex"]).ravel()[0])
        if idx > len(info["scans"]):
            err(name, "ptCloudNum از شمار ابرها بیشتر است")
        scan = info["scans"][idx - 1]
        cols, n = e57_decode_scan(name, info, scan)
        if all(k in cols for k in
               ("cartesianX", "cartesianY", "cartesianZ")):
            loc = np.column_stack([cols["cartesianX"],
                                   cols["cartesianY"],
                                   cols["cartesianZ"]])
            if "cartesianInvalidState" in cols:
                loc[cols["cartesianInvalidState"] != 0] = np.nan
        elif all(k in cols for k in
                 ("sphericalRange", "sphericalAzimuth",
                  "sphericalElevation")):
            r = cols["sphericalRange"]
            az, el = cols["sphericalAzimuth"], \
                cols["sphericalElevation"]
            loc = np.column_stack([
                r * np.cos(el) * np.cos(az),
                r * np.cos(el) * np.sin(az),
                r * np.sin(el)])
            if "sphericalInvalidState" in cols:
                loc[cols["sphericalInvalidState"] != 0] = np.nan
        else:
            err(name, "مختصات دکارتی یا کروی در اسکن نیست")
        color = None
        if all(k in cols for k in
               ("colorRed", "colorGreen", "colorBlue")):
            color = np.column_stack([cols["colorRed"],
                                     cols["colorGreen"],
                                     cols["colorBlue"]])
            if color.size and color.max() > 255:
                color = np.round(color / 257.0)
        pc = cloud_struct(loc, color=color,
                          intensity=cols.get("intensity"))
        attrs = struct_of([
            ("Classification",
             col(cols.get("classification",
                          np.zeros(n)))),
            ("ReturnCount",
             col(cols.get("returnCount", np.ones(n)))),
            ("ReturnIndex",
             col(cols.get("returnIndex", np.zeros(n)))),
            ("TimeStamp",
             col(cols.get("timeStamp", np.zeros(n))))])
        pose = xml_child(scan, "pose")
        A = np.eye(4)
        if pose is not None:
            rot = xml_child(pose, "rotation")
            trans = xml_child(pose, "translation")
            if rot is not None:
                w = float(xml_text(rot, "w", "1"))
                x = float(xml_text(rot, "x", "0"))
                y = float(xml_text(rot, "y", "0"))
                z = float(xml_text(rot, "z", "0"))
                A[:3, :3] = np.array([
                    [1 - 2 * (y * y + z * z),
                     2 * (x * y - z * w),
                     2 * (x * z + y * w)],
                    [2 * (x * y + z * w),
                     1 - 2 * (x * x + z * z),
                     2 * (y * z - x * w)],
                    [2 * (x * z - y * w),
                     2 * (y * z + x * w),
                     1 - 2 * (x * x + y * y)]])
            if trans is not None:
                A[:3, 3] = [float(xml_text(trans, k, "0"))
                            for k in ("x", "y", "z")]
        metadata = struct_of([
            ("PointAttributes", attrs),
            ("RelativePose", tform_struct(A))])
        return multi_out(it, [pc, metadata])

    def b_has_point_cloud(it, a):
        name = "hasPointCloud"
        need(name, a, 1, 1)
        f = fields_of(a[0])
        if f is None or f.get(CLS) != "e57FileReader":
            err(name, "ورودی e57FileReader باشد")
        idx = float(np.asarray(
            f["PointCloudIndex"]).ravel()[0])
        num = float(np.asarray(
            f["NumPointClouds"]).ravel()[0])
        return np.array([[idx <= num]])

    def b_read_crs(it, a):
        name = "readCRS"
        need(name, a, 1, 1)
        f = fields_of(a[0])
        if f is None or f.get(CLS) != "e57FileReader":
            err(name, "ورودی e57FileReader باشد")
        info = e57_parse(name, f["FileName"])
        return xml_text(info["root"], "coordinateMetadata")

    # ---------- D4: PointPillars detector ----------
    def b_point_pillars(it, a):
        name = "pointPillarsObjectDetector"
        need(name, a, 3, 11)
        args = list(a)
        network = None
        if fields_of(args[0]) is not None:
            network = args[0]
            args = args[1:]
            if len(args) < 3:
                err(name, "pcRange و class و anchorBox بیاید")
        pc_range = vec(name, args[0], "pcRange", 6)
        if not (pc_range[0] < pc_range[1]
                and pc_range[2] < pc_range[3]
                and pc_range[4] < pc_range[5]):
            err(name, "pcRange بازه‌های افزایشی باشد")
        classes = args[1]
        if isinstance(classes, (CellArray, StringArray)):
            class_names = classes
        elif text_of(classes) is not None:
            class_names = CellArray([[text_of(classes)]])
        else:
            err(name, "class نام کلاس‌ها باشد")
        anchors = args[2]
        if isinstance(anchors, CellArray):
            anchor_boxes = anchors
        else:
            anchor_boxes = CellArray(
                [[arr(name, anchors, "anchorBox")]])
        o = opts_of(name, args[3:], [
            "ModelName", "VoxelSize", "NumPillars",
            "NumPointsPerPillar"])
        model_name = text_of(o["ModelName"]) \
            if "ModelName" in o else " "
        if model_name is None:
            err(name, "ModelName رشته باشد")
        voxel = vec(name, o["VoxelSize"], "VoxelSize", 2) \
            if "VoxelSize" in o else np.array([0.16, 0.16])
        if np.any(voxel <= 0):
            err(name, "VoxelSize مثبت باشد")
        num_pillars = int_of(name, o["NumPillars"],
                             "NumPillars", 1) \
            if "NumPillars" in o else 12000
        num_points = int_of(name, o["NumPointsPerPillar"],
                            "NumPointsPerPillar", 1) \
            if "NumPointsPerPillar" in o else 100
        pairs = [
            ("ModelName", model_name),
            ("PointCloudRange", row(pc_range)),
            ("ClassNames", class_names),
            ("AnchorBoxes", anchor_boxes),
            ("VoxelSize", row(voxel)),
            ("NumPillars", np.array([[float(num_pillars)]])),
            ("NumPointsPerPillar",
             np.array([[float(num_points)]])),
        ]
        if network is not None:
            pairs.append(("Network", network))
        pairs.append((CLS, "pointPillarsObjectDetector"))
        return struct_of(pairs)

    def b_detect577(it, a):
        if a:
            f = fields_of(a[0])
            if f is not None and f.get(CLS) == \
                    "pointPillarsObjectDetector":
                need("detect", a, 2, 8)
                cloud_of("detect", a[1], "ptCloud")
                o = opts_of("detect", a[2:], [
                    "Threshold", "SelectStrongest",
                    "MiniBatchSize"])
                if "Threshold" in o:
                    thr = scalar("detect", o["Threshold"],
                                 "Threshold")
                    if not 0 <= thr <= 1:
                        err("detect",
                            "Threshold در [0,1] باشد")
                if "SelectStrongest" in o:
                    logical("detect", o["SelectStrongest"],
                            "SelectStrongest")
                if "MiniBatchSize" in o:
                    int_of("detect", o["MiniBatchSize"],
                           "MiniBatchSize", 1)
                err("detect", "شبکهٔ آموزش‌دیده در خانه نیست؛ "
                    "آشکارساز آموزش‌ندیده detect ندارد (پین D4)")
        return ORIG["detect"](it, a)

    # ---------- D7: board corners ----------
    def homography_extrinsics(world_xy, image_xy, fl, pp):
        # world in mm on z=0 plane, image in pixels
        n = len(world_xy)
        A = []
        for (x, y), (u, v) in zip(world_xy, image_xy):
            A.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
            A.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
        _u, _s, vt = np.linalg.svd(np.asarray(A, dtype=float))
        Hm = vt[-1].reshape(3, 3)
        K = np.array([[fl[0], 0, pp[0]],
                      [0, fl[1], pp[1]],
                      [0, 0, 1.0]])
        B = np.linalg.inv(K) @ Hm
        scale = 1.0 / max(np.linalg.norm(B[:, 0]), 1e-300)
        if B[2, 2] * scale < 0:
            scale = -scale
        r1, r2, t = scale * B[:, 0], scale * B[:, 1], \
            scale * B[:, 2]
        r3 = np.cross(r1, r2)
        R = np.column_stack([r1, r2, r3])
        U, _s2, Vt = np.linalg.svd(R)
        R = U @ Vt
        if np.linalg.det(R) < 0:
            R = -R
        return R, t

    def board_corners_from_grid(name, image_pts, world_xy,
                                rect, fl, pp):
        if len(image_pts) < 4:
            return np.full((4, 3), np.nan)
        try:
            R, t = homography_extrinsics(
                world_xy, image_pts, fl, pp)
        except np.linalg.LinAlgError:
            return np.full((4, 3), np.nan)
        x0, x1, y0, y1 = rect
        corners_xy = np.array([[x0, y0], [x1, y0],
                               [x1, y1], [x0, y1]], dtype=float)
        pts3 = np.column_stack(
            [corners_xy, np.zeros(4)])
        return (pts3 @ R.T + t) / 1000.0

    def checkerboard_grid(pattern_dims, square):
        short, long_ = int(pattern_dims[0]), \
            int(pattern_dims[1])
        cols, rows = long_ - 1, short - 1
        world = np.array(
            [[c * square, r * square]
             for r in range(rows) for c in range(cols)],
            dtype=float)
        return world, cols, rows

    def b_estimate_board_camera(it, a):
        name = "estimateBoardCornersCamera"
        need(name, a, 5, 8)
        args = list(a)
        pattern = text_of(args[0])
        padding = np.zeros(4)
        # trailing Padding name-value
        if len(args) >= 2 and text_of(args[-2]) is not None \
                and text_of(args[-2]).lower() == "padding":
            padding = vec(name, args[-1], "Padding", 4)
            if np.any(padding < 0):
                err(name, "Padding نامنفی باشد")
            args = args[:-2]
        if pattern is not None:
            pattern = text_arg(
                name, args[0], "pattern",
                ["checkerboard", "charuco-board",
                 "aprilgrid"])
            image_pts = arr(name, args[1], "imagePoints")
            fl, pp, _size = intrinsics_of(name, args[2])
            dims = vec(name, args[3], "patternDims", 2)
            if np.any(dims < 2) \
                    or np.any(dims != np.round(dims)):
                err(name, "patternDims دو عدد صحیح باشد")
            if pattern == "aprilgrid":
                need(name, args, 6, 6)
                tag = scalar(name, args[4], "tagSize")
                spacing = scalar(name, args[5],
                                 "tagSpacing")
                if tag <= 0 or spacing < 0:
                    err(name, "tagSize مثبت باشد")
                rows, cols = int(dims[0]), int(dims[1])
                pitch = tag + spacing
                world = []
                for r in range(rows):
                    for c in range(cols):
                        x0, y0 = c * pitch, r * pitch
                        world += [[x0, y0], [x0 + tag, y0],
                                  [x0 + tag, y0 + tag],
                                  [x0, y0 + tag]]
                world = np.asarray(world, dtype=float)
                rect = (-padding[0],
                        cols * pitch - spacing + padding[2],
                        -padding[1],
                        rows * pitch - spacing + padding[3])
                board_size = row([
                    cols * pitch - spacing
                    + padding[0] + padding[2],
                    rows * pitch - spacing
                    + padding[1] + padding[3]])
            else:
                need(name, args, 5, 5)
                square = scalar(name, args[4], "squareSize")
                if square <= 0:
                    err(name, "squareSize مثبت باشد")
                if pattern == "checkerboard":
                    world, cols, rows = checkerboard_grid(
                        dims, square)
                    rect = (-(square + padding[0]),
                            (cols - 1) * square + square
                            + padding[2],
                            -(square + padding[1]),
                            (rows - 1) * square + square
                            + padding[3])
                    board_size = row([
                        dims[1] * square
                        + padding[0] + padding[2],
                        dims[0] * square
                        + padding[1] + padding[3]])
                else:  # charuco-board
                    rows = int(dims[0]) - 1
                    cols = int(dims[1]) - 1
                    if rows < 1 or cols < 1:
                        err(name, "patternDims بزرگ‌تر باشد")
                    world = np.array(
                        [[c * square, r * square]
                         for r in range(rows)
                         for c in range(cols)], dtype=float)
                    rect = (-(square + padding[0]),
                            (cols - 1) * square + square
                            + padding[2],
                            -(square + padding[1]),
                            (rows - 1) * square + square
                            + padding[3])
                    board_size = row([
                        dims[1] * square
                        + padding[0] + padding[2],
                        dims[0] * square
                        + padding[1] + padding[3]])
        else:
            need(name, args, 5, 5)
            image_pts = arr(name, args[0], "imagePoints")
            world = arr(name, args[1], "worldPoints")
            if world.ndim != 2 or world.shape[1] != 2:
                err(name, "worldPoints ماتریس Nx2 باشد")
            fl, pp, _size = intrinsics_of(name, args[2])
            origin_dist = vec(name, args[3],
                              "originDistance", 2)
            bsize = vec(name, args[4], "boardSize", 2)
            if np.any(bsize <= 0):
                err(name, "boardSize مثبت باشد")
            rect = (-origin_dist[0] - padding[0],
                    bsize[0] - origin_dist[0] + padding[2],
                    -origin_dist[1] - padding[1],
                    bsize[1] - origin_dist[1] + padding[3])
            board_size = row(bsize + [padding[0]
                                      + padding[2],
                                      padding[1]
                                      + padding[3]])
        if image_pts.ndim == 2:
            image_pts = image_pts[:, :, None]
        if image_pts.ndim != 3 or image_pts.shape[1] != 2:
            err(name, "imagePoints ماتریس Nx2 باشد")
        if image_pts.shape[0] != len(world):
            err(name, "شمار imagePoints با شبکه نمی‌خواند")
        corners = np.zeros((4, 3, image_pts.shape[2]))
        for p in range(image_pts.shape[2]):
            corners[:, :, p] = board_corners_from_grid(
                name, image_pts[:, :, p], world, rect,
                fl, pp)
        return multi_out(it, [corners, board_size])

    def b_estimate_checkerboard3d(it, a):
        name = "estimateCheckerboardCorners3d"
        need(name, a, 3, 5)
        fl, pp, _size = intrinsics_of(name, a[1])
        square = scalar(name, a[2], "checkerSize")
        if square <= 0:
            err(name, "checkerSize مثبت باشد")
        o = opts_of(name, a[3:], ["Padding"])
        padding = vec(name, o["Padding"], "Padding", 4) \
            if "Padding" in o else np.zeros(4)
        images = []
        first = a[0]
        if isinstance(first, CellArray):
            items = [c for r in first.data for c in r]
            for item in items:
                path = text_of(item)
                if path is None:
                    images.append(arr(name, item, "I"))
                else:
                    images.append(np.asarray(
                        ORIG["imread"](it, [path]),
                        dtype=float))
        elif text_of(first) is not None:
            images.append(np.asarray(
                ORIG["imread"](it, [text_of(first)]),
                dtype=float))
        elif isinstance(first, StringArray):
            for path in [x for r in first.data for x in r]:
                images.append(np.asarray(
                    ORIG["imread"](it, [path]), dtype=float))
        else:
            img = arr(name, first, "I")
            if img.ndim == 4:
                images = [img[:, :, :, i]
                          for i in range(img.shape[3])]
            else:
                images = [img]
        all_corners, used, board_size = [], [], None
        for img in images:
            pts, dims = detect_checkerboard_via(it, img)
            if pts is None or len(np.asarray(pts)) < 4:
                all_corners.append(np.full((4, 3), np.nan))
                used.append(0.0)
                continue
            pts = np.asarray(pts, dtype=float).reshape(-1, 2)
            dims = np.asarray(dims, dtype=float).ravel()
            short, long_ = int(dims[0]), int(dims[1])
            spread = pts.max(0) - pts.min(0)
            if spread[0] >= spread[1]:
                cols, rows = long_ - 1, short - 1
                pdims = [short, long_]
            else:
                cols, rows = short - 1, long_ - 1
                pdims = [long_, short]
            if cols * rows != len(pts):
                all_corners.append(np.full((4, 3), np.nan))
                used.append(0.0)
                continue
            order = np.lexsort((pts[:, 0], pts[:, 1]))
            pts = pts[order]
            for r in range(rows):
                chunk = pts[r * cols:(r + 1) * cols]
                pts[r * cols:(r + 1) * cols] = chunk[
                    np.argsort(chunk[:, 0])]
            world, _c, _r = checkerboard_grid(pdims, square)
            rect = (-(square + padding[0]),
                    (cols - 1) * square + square + padding[2],
                    -(square + padding[1]),
                    (rows - 1) * square + square + padding[3])
            board_size = row([
                pdims[1] * square + padding[0] + padding[2],
                pdims[0] * square + padding[1] + padding[3]])
            all_corners.append(board_corners_from_grid(
                name, pts, world, rect, fl, pp))
            used.append(1.0)
        corners = np.stack(all_corners, axis=2) \
            if all_corners else np.zeros((4, 3, 0))
        if board_size is None:
            board_size = np.zeros((1, 2))
        return multi_out(it, [corners, board_size,
                              row(used)])

    def detect_checkerboard_via(it, img):
        # house multi-output builtins slice by it._nout_stack
        stack = getattr(it, "_nout_stack", None)
        if stack is None:
            return None, None
        stack.append(2)
        try:
            out = ORIG["detectCheckerboardPoints"](it, [img])
        except Exception:
            return None, None
        finally:
            stack.pop()
        if isinstance(out, (list, tuple)) and len(out) >= 2:
            return out[0], out[1]
        return None, None

    def cloud_items(name, v):
        if isinstance(v, CellArray):
            return [c for r in v.data for c in r]
        if isinstance(v, StructArray) and v.shape != (1, 1) \
                and "Location" in v.fields:
            return [StructArray(
                v.fields,
                [[{f: cell[f] for f in v.fields}]])
                for r in v.data for cell in r]
        return [v]

    def plane_corners_of(loc):
        cen = loc.mean(0)
        X = loc - cen
        _u, _s, vt = np.linalg.svd(X, full_matrices=False)
        axes = vt[:2]
        proj = X @ axes.T
        lo, hi = proj.min(0), proj.max(0)
        return np.asarray([
            cen + sx * axes[0] + sy * axes[1]
            for sx, sy in [(lo[0], lo[1]), (hi[0], lo[1]),
                           (hi[0], hi[1]), (lo[0], hi[1])]])

    def b_estimate_board_lidar(it, a):
        name = "estimateBoardCornersLidar"
        need(name, a, 3, 9)
        cluster_thr = scalar(name, a[1], "clusterThreshold")
        if cluster_thr <= 0:
            err(name, "clusterThreshold مثبت باشد")
        board_mm = vec(name, a[2], "boardSize", 2)
        if np.any(board_mm <= 0):
            err(name, "boardSize مثبت باشد")
        o = opts_of(name, a[3:], ["PlaneFitDistance", "ROI"])
        plane_fit = scalar(name, o["PlaneFitDistance"],
                           "PlaneFitDistance") \
            if "PlaneFitDistance" in o else 0.05
        if plane_fit <= 0:
            err(name, "PlaneFitDistance مثبت باشد")
        want = np.sort(board_mm / 1000.0)[::-1]
        corners_list, board_clouds = [], []
        for item in cloud_items(name, a[0]):
            _f, loc = cloud_of(name, item, "ptCloudArr")
            cand = np.arange(len(loc))
            if "ROI" in o:
                roi = vec(name, o["ROI"], "ROI", 6)
                mask = np.ones(len(loc), dtype=bool)
                for i in range(3):
                    mask &= (loc[:, i] >= roi[2 * i]) \
                        & (loc[:, i] <= roi[2 * i + 1])
                cand = np.where(mask)[0]
            pts = loc[cand]
            best = None
            seen = np.zeros(len(cand), dtype=bool)
            for s in range(len(cand)):
                if seen[s]:
                    continue
                stack, comp = [s], []
                seen[s] = True
                while stack:
                    u = stack.pop()
                    comp.append(u)
                    d = np.linalg.norm(pts - pts[u], axis=1)
                    for w in np.where((d <= cluster_thr)
                                      & ~seen)[0]:
                        seen[w] = True
                        stack.append(int(w))
                if len(comp) < 4:
                    continue
                cp = pts[np.asarray(comp)]
                cen = cp.mean(0)
                _u, _s, vt = np.linalg.svd(
                    cp - cen, full_matrices=False)
                proj = (cp - cen) @ vt[:2].T
                ext = proj.max(0) - proj.min(0)
                resid = np.abs((cp - cen) @ vt[2]).max()
                order = np.argsort(ext)[::-1]
                score = float(np.sum(
                    np.abs(np.sort(ext)[::-1] - want)
                    / want)) + resid / plane_fit
                if best is None or score < best[0]:
                    best = (score, cp, cen, vt, proj, ext,
                            order, resid)
            if best is None or best[7] > plane_fit * 4:
                corners_list.append(np.full((4, 3), np.nan))
                board_clouds.append(
                    cloud_struct(np.zeros((0, 3))))
                continue
            _score, cp, cen, vt, proj, ext, order, _r = best
            axes = vt[:2][order]
            dims_m = want
            center2 = (proj.max(0) + proj.min(0)) / 2
            center = cen + center2[order[0]] * axes[0] \
                + center2[order[1]] * axes[1]
            corners = np.asarray([
                center + sx * dims_m[0] / 2 * axes[0]
                + sy * dims_m[1] / 2 * axes[1]
                for sx, sy in [(-1, -1), (1, -1),
                               (1, 1), (-1, 1)]])
            corners_list.append(corners)
            board_clouds.append(cloud_struct(cp))
        corners = np.stack(corners_list, axis=2)
        if len(board_clouds) == 1:
            board_out = board_clouds[0]
        else:
            fields = board_clouds[0].fields
            board_out = StructArray(fields, [[
                fields_of(c) for c in board_clouds]])
        return multi_out(it, [corners, board_out])

    # ---------- D7: 2-D imageCorners PnP ----------
    def pnp_solve(src, uv, fl, pp):
        xn = (uv[:, 0] - pp[0]) / fl[0]
        yn = (uv[:, 1] - pp[1]) / fl[1]
        A = []
        for (x, y, z), u, v in zip(src, xn, yn):
            A.append([x, y, z, 1, 0, 0, 0, 0,
                      -u * x, -u * y, -u * z, -u])
            A.append([0, 0, 0, 0, x, y, z, 1,
                      -v * x, -v * y, -v * z, -v])
        _u, _s, vt = np.linalg.svd(np.asarray(A, dtype=float))
        P = vt[-1].reshape(3, 4)
        M, t = P[:, :3], P[:, 3]
        U, S, Vt = np.linalg.svd(M)
        R = U @ Vt
        scale = S.mean()
        if np.linalg.det(R) < 0:
            R, scale = -R, -scale
        t = t / scale
        if np.median((src @ R.T + t)[:, 2]) < 0:
            R, t = -R, -t
            U, _s2, Vt = np.linalg.svd(R)
            R = U @ Vt

        def residuals(params):
            w = params[:3]
            theta = np.linalg.norm(w)
            if theta < 1e-14:
                dR = np.eye(3) + np.array(
                    [[0, -w[2], w[1]], [w[2], 0, -w[0]],
                     [-w[1], w[0], 0]])
            else:
                k = w / theta
                Kx = np.array([[0, -k[2], k[1]],
                               [k[2], 0, -k[0]],
                               [-k[1], k[0], 0]])
                dR = np.eye(3) + math.sin(theta) * Kx \
                    + (1 - math.cos(theta)) * (Kx @ Kx)
            cam = src @ (dR @ R).T + (t + params[3:])
            proj = np.column_stack([
                fl[0] * cam[:, 0] / cam[:, 2] + pp[0],
                fl[1] * cam[:, 1] / cam[:, 2] + pp[1]])
            return (proj - uv).ravel(), dR

        params = np.zeros(6)
        for _ in range(60):
            r0, _d = residuals(params)
            if np.linalg.norm(r0) < 1e-12:
                break
            J = np.zeros((len(r0), 6))
            for j in range(6):
                step = np.zeros(6)
                step[j] = 1e-7
                J[:, j] = (residuals(params + step)[0]
                           - r0) / 1e-7
            delta, *_ = np.linalg.lstsq(J, -r0, rcond=None)
            params = params + delta
            if np.linalg.norm(delta) < 1e-13:
                break
        _r, dR = residuals(params)
        R = dR @ R
        t = t + params[3:]
        cam = src @ R.T + t
        proj = np.column_stack([
            fl[0] * cam[:, 0] / cam[:, 2] + pp[0],
            fl[1] * cam[:, 1] / cam[:, 2] + pp[1]])
        resid = np.linalg.norm(proj - uv, axis=1)
        A_out = np.eye(4)
        A_out[:3, :3] = R
        A_out[:3, 3] = t
        return A_out, resid

    def b_estimate_lidar_camera577(it, a):
        name = "estimateLidarCameraTransform"
        need(name, a, 2, 7)
        corners = a[1]
        is_2d = False
        if not isinstance(corners, (StructArray, CellArray)) \
                and text_of(corners) is None:
            carr = as_array(corners)
            if isinstance(carr, np.ndarray) and (
                    (carr.ndim == 2 and carr.shape[1] == 2)
                    or (carr.ndim == 3
                        and carr.shape[1] == 2)):
                is_2d = True
        if not is_2d:
            return ORIG[name](it, a)
        rest = list(a[2:])
        intrinsics = None
        if rest and text_of(rest[0]) is None:
            intrinsics = rest[0]
            rest = rest[1:]
        if intrinsics is None:
            err(name, "imageCorners دوبعدی intrinsics می‌خواهد")
        fl, pp, _size = intrinsics_of(name, intrinsics)
        o = opts_of(name, rest, ["Lidar3DCorners",
                                 "InitialTransform"])
        carr = np.asarray(carr, dtype=float)
        if carr.ndim == 2:
            carr = carr[:, :, None]
        if carr.shape[0] != 4:
            err(name, "imageCorners آرایهٔ 4x2xP باشد")
        dst = carr.transpose(2, 0, 1).reshape(-1, 2)
        if "Lidar3DCorners" in o:
            lc = arr(name, o["Lidar3DCorners"],
                     "Lidar3DCorners")
            if lc.ndim == 2:
                lc = lc[:, :, None]
            src = lc.transpose(2, 0, 1).reshape(-1, 3)
        else:
            src_list = []
            for item in cloud_items(name, a[0]):
                _f, loc = cloud_of(name, item,
                                   "ptCloudPlanes")
                src_list.append(plane_corners_of(loc))
            src = np.vstack(src_list)
        if len(src) != len(dst) or len(src) < 4:
            err(name, "گوشه‌های لیدار و تصویر هم‌شمار باشند")
        A, resid = pnp_solve(src, dst, fl, pp)
        errors = struct_of([
            ("MeanError", np.array([[resid.mean()]])),
            ("MaxError", np.array([[resid.max()]])),
            ("Errors", col(resid)),
            (CLS, "lidarCameraErrors")])
        return multi_out(it, [tform_struct(A), errors])

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        note = "\nگام ۵۷۷: " + note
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

    reg("eigenFeature", b_eigen_feature,
        "features = eigenFeature(featureVector,centroid)\n"
        "بردار هفت‌عنصری [linearity planarity scattering "
        "omnivariance anisotropy eigenentropy "
        "changeInCurvature] و مرکز را نگه می‌دارد.\n"
        "مثال: f=eigenFeature([1 0 0 0 1 0 0],[1 2 3]); "
        "s=f.Centroid(2)", (-1, 1))
    reg("velodyneFileReader", b_velodyne_reader,
        "reader = velodyneFileReader(fileName,deviceModel)\n"
        "خوانندهٔ PCAP ولوداین؛ deviceModel اجباری است و "
        "قاب VLP-16 با readFrame خوانده می‌شود.\n"
        "مثال: s=exist('velodyneFileReader')", (-1, 1))
    reg("ousterFileReader", b_ouster_reader,
        "reader = ousterFileReader(fileName,"
        "calibrationFile)\n"
        "خوانندهٔ PCAP آوستر؛ calibrationFile JSON اجباری "
        "است و بار داده در پین D3 است.\n"
        "مثال: s=exist('ousterFileReader')", (-1, 1))
    reg("hesaiFileReader", b_hesai_reader,
        "reader = hesaiFileReader(fileName,deviceModel)\n"
        "خوانندهٔ PCAP هسای؛ deviceModel اجباری است و بار "
        "داده در پین D3 است.\n"
        "مثال: s=exist('hesaiFileReader')", (-1, 1))
    reg("e57FileReader", b_e57_reader,
        "reader = e57FileReader(fileName)\n"
        "[ptCloud,metadata] = readPointCloud(reader,idx)\n"
        "خوانندهٔ E57 با FormatName و GUID و Version و "
        "NumPointClouds.\n"
        "مثال: s=exist('e57FileReader')", (-1, 1))
    reg("ibeoLidarReader", b_ibeo_reader,
        "reader = ibeoLidarReader(fileName)\n"
        "خوانندهٔ IDC ایبئو؛ readMessages در پین D3 است.\n"
        "مثال: s=exist('ibeoLidarReader')", (-1, 1))
    reg("readFrame", b_read_frame,
        "ptCloud = readFrame(reader)\n"
        "ptCloud = readFrame(reader,frameNumber)\n"
        "قاب بعدی یا شماره‌دار خوانندهٔ PCAP را می‌خواند.\n"
        "مثال: s=exist('readFrame')", (-1, 2))
    reg("hasFrame", b_has_frame,
        "tf = hasFrame(reader)\n"
        "بودن قاب در خوانندهٔ PCAP را می‌گوید.\n"
        "مثال: s=exist('hasFrame')", (-1, 1))
    reg("readMessages", b_read_messages,
        "ptClouds = readMessages(reader)\n"
        "پیام‌های IDC؛ در خانه در پین D3 است.\n"
        "مثال: s=exist('readMessages')", (-1, 2))
    reg("hasPointCloud", b_has_point_cloud,
        "tf = hasPointCloud(reader)\n"
        "بودن ابر بعدی در پروندهٔ E57 را می‌گوید.\n"
        "مثال: s=exist('hasPointCloud')", (-1, 1))
    reg("readCRS", b_read_crs,
        "crs = readCRS(reader)\n"
        "دادهٔ دستگاه مختصات مرجع E57 را برمی‌گرداند.\n"
        "مثال: s=exist('readCRS')", (-1, 1))
    reg("pointPillarsObjectDetector", b_point_pillars,
        "detector = pointPillarsObjectDetector(pcRange,"
        "class,anchorBox)\n"
        "آشکارساز آموزش‌ندیده با VoxelSize پیش‌فرض "
        "[0.16 0.16] و NumPillars پیش‌فرض 12000 و "
        "NumPointsPerPillar پیش‌فرض 100؛ detect در پین "
        "D4 است.\n"
        "مثال: d=pointPillarsObjectDetector("
        "[-10 10 -10 10 -2 2],{'Car'},"
        "{[1.9 4.5 1.7 -1.78 0]}); s=d.NumPillars",
        (-1, 1))
    reg("estimateBoardCornersCamera",
        b_estimate_board_camera,
        "[corners,boardSize] = estimateBoardCornersCamera"
        "(\"checkerboard\",imagePoints,intrinsics,"
        "patternDims,squareSize)\n"
        "گوشه‌های سه‌بعدی صفحهٔ کالیبراسیون در قاب دوربین، "
        "4x3xP متر؛ Padding میلی‌متری است.\n"
        "مثال: ci=cameraIntrinsics([100 100],[50 50],"
        "[100 100]); pts=[40 40;60 40;40 60;60 60]; "
        "[c,bs]=estimateBoardCornersCamera(pts,"
        "[0 0;100 0;0 100;100 100],ci,[50 50],"
        "[200 200]); s=bs(1)", (-1, 2))
    reg("estimateBoardCornersLidar",
        b_estimate_board_lidar,
        "[corners,ptCloudBoard] = "
        "estimateBoardCornersLidar(ptCloudArr,"
        "clusterThreshold,boardSize)\n"
        "گوشه‌های صفحه در قاب لیدار با خوشه‌بندی و برازش "
        "صفحه؛ boardSize میلی‌متری است.\n"
        "مثال: [x,y]=meshgrid(0:0.1:1,0:0.1:0.5); "
        "pc=pointCloud([x(:) y(:) zeros(numel(x),1)]); "
        "[c,b]=estimateBoardCornersLidar(pc,0.2,"
        "[1000 500]); s=b.Count", (-1, 2))
    reg("estimateCheckerboardCorners3d",
        b_estimate_checkerboard3d,
        "[corners,boardSize,imagesUsed] = "
        "estimateCheckerboardCorners3d(I,intrinsics,"
        "checkerSize)\n"
        "گوشه‌های سه‌بعدی صفحهٔ شطرنجی از تصویر؛ در نسخهٔ "
        "کنونی جانشینش estimateBoardCornersCamera است.\n"
        "مثال: s=exist('estimateCheckerboardCorners3d')",
        (-1, 3))

    override("class", class577,
             "شیءهای لیدار گام ۵۷۴ نام کلاس خود را "
             "برمی‌گردانند.")
    override("isa", isa577,
             "isa برای شیءهای لیدار گام ۵۷۴ کار می‌کند.")
    override("isobject", isobject577,
             "شیءهای لیدار گام ۵۷۴ شیء شمرده می‌شوند.")
    override("fieldnames", fieldnames577,
             "میدان‌های درونی شیء لیدار پنهان است.")
    override("properties", properties577,
             "ویژگی‌های شیء لیدار فهرست می‌شود.")
    override("methods", methods577,
             "روش‌های شیء لیدار فهرست می‌شود.")
    override("disp", disp577,
             "نمایش شیء لیدار میدان‌های عمومی آن است.")
    override("length", length577,
             "طول شیء لیدار اندازهٔ آرایهٔ آن است.")
    override("isempty", isempty577,
             "شیء لیدار تهی نیست.")
    override("size", size577,
             "اندازهٔ شیء لیدار اندازهٔ آرایهٔ آن است.")
    override("extractEigenFeatures", b_extract_eigen577,
             "بردار هفت‌عنصری مستند و خروجی دوم segments "
             "دارد.", arity=(-1, 2))
    override("scanContextDescriptor", b_scan_context577,
             "گزینه‌های مستند NumBins و MinPointsPerBin و "
             "SensorOrigin و RadialRange دارد؛ گزینه‌های "
             "خانهٔ گام ۵۷۴ هم پذیرفته می‌شود.")
    override("pcmatchfeatures", b_pcmatch577,
             "صورت دوورودی ویژگی‌ها هم پذیرفته می‌شود و "
             "RejectRatio پیش‌فرض 0.95 است.")
    override("pcshowpair", show_wrap("pcshowpair", None),
             "گزینهٔ Method با overlay پیش‌فرض و montage "
             "پذیرفته می‌شود؛ رسم واقعی در پین D5 است.")
    override("pcshowMatchedFeatures",
             show_wrap("pcshowMatchedFeatures", None),
             "گزینهٔ Method با overlay پیش‌فرض و montage "
             "پذیرفته می‌شود؛ رسم واقعی در پین D5 است.")
    override("lasFileWriter", b_las_writer577,
             "LasVersion پیش‌فرض \"latest\" و XYZScale و "
             "XYZOffset پیش‌فرض \"auto\" است.")
    override("writePointCloud", b_write_point_cloud577,
             "مقدارهای \"latest\" و \"auto\" نویسندهٔ LAS "
             "هنگام نوشتن حل می‌شود.")
    override("lasFileReader", b_las_reader577,
             "Count و NumReturns و NumClasses و "
             "FileSourceID و ProjectID دارد و "
             "GPSTimeLimits از نوع duration است.")
    override("readPointCloud", b_read_point_cloud577,
             "خوانندهٔ E57 هم با همین نام خوانده می‌شود.")
    override("reset", b_reset577,
             "خواننده‌های PCAP و E57 به آغاز برمی‌گردند.")
    override("detect", b_detect577,
             "detect آشکارساز PointPillars آموزش‌ندیده "
             "خطای صادقانه می‌دهد؛ پین D4.")
    override("estimateLidarCameraTransform",
             b_estimate_lidar_camera577,
             "صورت imageCorners دوبعدی 4x2xP با "
             "intrinsics با PnP حل می‌شود.")
    return S
