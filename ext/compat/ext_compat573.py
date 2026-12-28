# -*- coding: utf-8 -*-
"""گام ۵۷۳ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ Medical
Imaging Toolbox گام ۵۷۰ (لاین ۱ سازگاری).

قراردادها پیش از ساخت از صفحه‌های رسمی MathWorks خوانده
شد (۲۰۲۶-۱۲-۲۶): updateOrientation(medVol,direction) با
جهت‌های coronal و sagittal و transverse و معادل کد جهت
["inferior","left","posterior"] و
["inferior","posterior","left"] و
["posterior","left","inferior"] و صورت کد سه‌عنصری
orientationCode با left/right و inferior/superior و
posterior/anterior و DataDimensionMeaning و PlaneMapping؛
medicalImage(filename) با Pixels و Colormap و
SpatialUnits و FrameTime و NumFrames و PixelSpacing و
Modality و WindowCenter و WindowWidth و extractFrame؛
volshow(V) و volshow(medVol) با شیء Volume و گزینه‌های
Colormap و Alphamap و RenderingStyle و OverlayData و
labelvolshow(L,V) که در نسخهٔ جاری حذف شده و جانشینش
volshow با OverlayData است و medicalImageLabeler برنامهٔ
تعاملی است؛ dicomContours(info) با جدول ROIs
(Number و Name و ContourData و GeometricType و Color) و
plotContour و addContour(contour,number,name,contours,
geometricType,color) و deleteContour و convertToInfo و
createMask(contour,number,referenceInfo)؛
dicomfind(info|filename,attribute) با جدول Location و
Value سلولی و dicomupdate(info,attributeInfo) و
dicomupdate(info,attribute,value) و dicomdisp(filename)؛
activecontour با SmoothFactor پیش‌فرض 0 برای Chan-Vese و
1 برای edge و ContractionBias پیش‌فرض 0 و 0.3؛
dicomCollection با StudyDateTime از نوع datetime و
SeriesDateTime سلول datetime و Filenames سلول آرایهٔ
رشته‌ای و نام سطر s1 و s2؛ superpixels3(A,N) با Method
پیش‌فرض slic0 و Compactness پیش‌فرض 0.001 برای slic0 و
0.05 برای slic و NumIterations؛ edge3(V,"approxcanny",
thresh[,sigma]) با low برابر 0.4*thresh برای آستانهٔ
اسکالر و edge3(V,"Sobel",thresh[,"nothinning"])؛
regionprops3 با basic برابر Volume و Centroid و
BoundingBox و all هجده ویژگی شکلی و پنج ویژگی مقداری؛
grabcut(A,L,ROI[,foremask,backmask]|[,foreind,backind])
با Connectivity پیش‌فرض 8 دوبعدی و 26 سه‌بعدی. قالب
NRRD از مشخصات Teem (سرآیند متنی، type و dimension و
sizes و encoding و endian و space directions و space
origin و data file) و NIfTI-2 از مشخصات آن (سرآیند 540
بایتی و magic برابر n+2 و vox_offset برابر 544) و DICOM
RLE و کپسوله‌سازی از PS3.5 خوانده شد. ثبت با glob خودکار
ext_*.py است و این ماژول پس از ext_fuzz570 بار می‌شود؛
mr.py دست نخورده است.

D1 نیمه: class و isa و isobject و fieldnames و
properties و methods و disp و length و isempty و size
برای شیءهای MedClass570 و updateOrientation هر دو صورت
و DataDimensionMeaning ساخته شد؛ مانده با پین: نحو
نقطه‌ای mv.updateOrientation('coronal') قلاب میدان/روش
در mr.py می‌خواهد و شیءها ساختارپایه‌اند.
D2 نیمه: medicalImage و extractFrame و volshow و
labelvolshow (حذف‌شده در نسخهٔ جاری، با OverlayData) و
medicalImageLabeler و خواندن NRRD و Interfile در
medicalVolume و medicalImage ساخته شد؛ مانده با پین:
رندر تعاملی و برنامهٔ برچسب‌گذاری گرافیکی ساخته نشده و
شیء نمایش فقط داده و گزینه‌ها را نگه می‌دارد.
D3 نیمه: activecontour روش edge با معادلهٔ geodesic
کامل (جملهٔ انتقال grad(g)) و پیش‌فرض‌های مستند
SmoothFactor و ContractionBias بازنویسی شد و مربع
کاشته‌شده به 121 پیکسل دقیق می‌رسد؛ ماندهٔ برچسب:
k-means قطعی و مرتب است (متلب غیرقطعی است) و برابری
عددی با MATLAB زنده وارسی نشده است.
D4 نیمه: dicomContours و plotContour و addContour و
deleteContour و convertToInfo و createMask و dicomfind و
dicomupdate و dicomdisp و توالی‌های تو‌در‌تو با طول
معین و نامعین و پیکسل کپسوله‌شدهٔ RLE و JPEG پایه و
deflated و فرهنگ دادهٔ گسترش‌یافته ساخته شد؛ مانده با
پین: JPEG2000 و JPEG-LS و JPEG lossless خوانده نمی‌شود
و فرهنگ داده هنوز زیرمجموعه است نه فرهنگ کامل.
D5 بسته: niftiwrite با Version برابر NIfTI2 سرآیند 540
بایتی واقعی می‌نویسد و niftiread و niftiinfo و
medicalVolume آن را می‌خوانند.
D6 بسته: StudyDateTime ستون datetime و SeriesDateTime
سلول datetime و نام سطر s1.. و Filenames سلول آرایهٔ
رشته‌ای شد.
D7 نیمه: superpixels3 با SLIC سه‌بعدی و edge3 با
approxcanny و Sobel و regionprops3 با basic و all و
grabcut با برش گراف روی ناحیه‌های برچسب ساخته شد؛
ماندهٔ برچسب: برابری عددی با MATLAB زنده و SurfaceArea
دقیق Crofton و Orientation دقیق واریسی نشده است.
D8 جزئی: پیش‌فرض‌های SmoothFactor و ContractionBias و
Compactness و جهت‌های پیش‌فرض updateOrientation و نوع
ستون‌های dicomCollection از سند وارسی شد؛ ماندهٔ برچسب
در compat573-fa.md است و برابری عددی با MATLAB زنده
وارسی نشده است.
"""

import bz2
import datetime as _dt
import gzip
import heapq
import math
import os
import struct as _struct
import tempfile
import time
import zlib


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
    datenum_of = H["datenum_of"]
    cat = "تصویربرداری پزشکی"
    CLS = "MedClass570"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    MED_CLS = ("medicalVolume", "medicalref3d",
               "medicalImage", "dicomContours", "Volume",
               "medicalImageLabeler")
    METHODS = {
        "medicalVolume": ["extractSlice", "sliceLimits",
                          "sliceCorners",
                          "updateOrientation",
                          "intrinsicToWorldMapping",
                          "oneSliceIntrinsicToWorldMapping",
                          "volshow"],
        "medicalref3d": ["intrinsicToWorldMapping",
                         "oneSliceIntrinsicToWorldMapping"],
        "medicalImage": ["extractFrame"],
        "dicomContours": ["plotContour", "addContour",
                          "deleteContour",
                          "convertToInfo", "createMask"],
        "Volume": [],
        "medicalImageLabeler": [],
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
        f = fields_of(v)
        return f.get(CLS) if f is not None else None

    def is_med(v):
        return cls_of(v) in MED_CLS

    def public_fields(f):
        return [k for k in f
                if k != CLS and k != "Affine570"
                and not k.endswith("573")
                and not k.startswith("_")]

    def arr_nd(name, v, what="ورودی", keep_dtype=False):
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
        return a if keep_dtype else a.astype(float)

    def scalar_of(name, v, what):
        a = arr_nd(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def vec_of(name, v, what, n=None):
        a = arr_nd(name, v, what).ravel()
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
        if isinstance(v, str):
            v = v.strip().lower()
            if v in ("true", "1"):
                return True
            if v in ("false", "0"):
                return False
            err(name, f"{what} منطقی باشد")
        a = arr_nd(name, v, what)
        if a.size != 1 or a.ravel()[0] not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر باشد")
        return bool(a.ravel()[0])

    def int_of(name, v, what, lo=None, hi=None):
        x = scalar_of(name, v, what)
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

    def text_list(name, v, what):
        if isinstance(v, StringArray):
            return [x for r in v.data for x in r]
        if isinstance(v, CellArray):
            out = [text_of(x) for x in
                   v.flat_column_major()]
            if any(x is None for x in out):
                err(name, f"{what} رشته‌ها باشد")
            return out
        t = text_of(v)
        if t is not None:
            return [t]
        err(name, f"{what} رشته یا آرایهٔ رشته‌ای باشد")

    # ---------- D1: object protocol ----------
    def class573(it, a):
        if a and is_med(a[0]):
            return cls_of(a[0])
        return ORIG["class"](it, a)

    def isa573(it, a):
        if len(a) == 2 and is_med(a[0]):
            want = text_of(a[1])
            if want is None:
                err("isa", "isa(x,'class') می‌خواهد")
            return np.array([[want == cls_of(a[0])]])
        return ORIG["isa"](it, a)

    def isobject573(it, a):
        if a and is_med(a[0]):
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def fieldnames573(it, a):
        if a and is_med(a[0]):
            return CellArray([[x] for x in
                              public_fields(
                                  fields_of(a[0]))])
        return ORIG["fieldnames"](it, a)

    def properties573(it, a):
        if a and is_med(a[0]):
            return fieldnames573(it, a)
        return ORIG["properties"](it, a)

    def methods573(it, a):
        if a and is_med(a[0]):
            return CellArray([[x] for x in
                              METHODS.get(cls_of(a[0]),
                                          [])])
        return ORIG["methods"](it, a)

    def disp573(it, a):
        if a and is_med(a[0]):
            f = fields_of(a[0])
            lines = [f"  {cls_of(a[0])} with properties:"]
            for key in public_fields(f):
                v = f[key]
                if isinstance(v, np.ndarray) \
                        and v.size == 1:
                    shown = f"{float(v.ravel()[0]):g}"
                elif isinstance(v, np.ndarray):
                    shown = ("[" + "x".join(
                        str(s) for s in v.shape)
                        + f" {v.dtype.name}]")
                elif isinstance(v, StructArray):
                    shown = (f"[{v.shape[0]}x{v.shape[1]}"
                             " struct]")
                elif isinstance(v, StringArray):
                    shown = "[" + " ".join(
                        f'"{x}"' for r in v.data
                        for x in r) + "]"
                elif isinstance(v, str):
                    shown = f'"{v}"'
                elif isinstance(v, TableArray):
                    shown = (f"[{v.height}x{v.width}"
                             " table]")
                else:
                    shown = type(v).__name__
                lines.append(f"    {key}: {shown}")
            print("\n".join(lines))
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    def length573(it, a):
        if a and is_med(a[0]):
            return np.array([[1.0]])
        return ORIG["length"](it, a)

    def isempty573(it, a):
        if a and is_med(a[0]):
            return np.array([[False]])
        return ORIG["isempty"](it, a)

    def size573(it, a):
        if a and is_med(a[0]):
            if len(a) == 1:
                return np.array([[1.0, 1.0]])
            dim = int_of("size", a[1], "dim", lo=1)
            return np.array([[1.0]])
        return ORIG["size"](it, a)

    # ---------- geometry / orientation (D1, D2) ----------
    # Array dims are (row, col, slice); intrinsic axes are
    # (x=col, y=row, z=slice).  The affine A maps intrinsic
    # [x y z 1]' to patient coordinates and A[:3,3] sits so
    # that voxel (1,1,1) centre is A[:3,:3]@[1,1,1]+A[:3,3]
    # (the step-570 convention).
    AXIS_WORDS = {  # patient axis -> (positive, negative)
        "LPS+": [("left", "right"),
                 ("posterior", "anterior"),
                 ("superior", "inferior")],
        "RAS+": [("right", "left"),
                 ("anterior", "posterior"),
                 ("superior", "inferior")],
    }
    WORD_AXIS = {"left": 0, "right": 0, "posterior": 1,
                 "anterior": 1, "superior": 2,
                 "inferior": 2}
    AXIS_PLANE = ["sagittal", "coronal", "transverse"]

    def dim_vectors(A):
        # step vector of each array dim (row, col, slice)
        return [A[:3, 1].copy(), A[:3, 0].copy(),
                A[:3, 2].copy()]

    def meaning_of(A, pcs):
        words = AXIS_WORDS.get(pcs, AXIS_WORDS["LPS+"])
        out = []
        for v in dim_vectors(A):
            axis = int(np.argmax(np.abs(v)))
            out.append(words[axis][0] if v[axis] >= 0
                       else words[axis][1])
        return out

    def ref_struct(volume_size, A, pcs="LPS+"):
        vs = np.asarray(volume_size, dtype=float).ravel()
        p = int(vs[2])
        position = np.array(
            [A[:3, :3] @ [1.0, 1.0, k + 1.0] + A[:3, 3]
             for k in range(p)])
        ps = np.array([np.linalg.norm(A[:3, 0]),
                       np.linalg.norm(A[:3, 1])])
        pixel_spacing = np.tile(ps, (p, 1))
        row_d = np.tile(A[:3, 1], (p, 1))
        col_d = np.tile(A[:3, 0], (p, 1))
        slc_d = np.tile(A[:3, 2], (p, 1))
        axes = np.abs(A[:3, :3]) > 1e-12
        aligned = bool(np.all(axes.sum(axis=0) == 1)
                       and np.all(axes.sum(axis=1) == 1))
        return struct_of([
            (CLS, "medicalref3d"),
            ("VolumeSize", row(vs)),
            ("Position", position),
            ("VoxelDistances", CellArray(
                [[row_d, col_d, slc_d]])),
            ("PatientCoordinateSystem", pcs),
            ("PixelSpacing", pixel_spacing),
            ("IsAffine", np.array([[1.0]])),
            ("IsAxesAligned",
             np.array([[1.0 if aligned else 0.0]])),
            ("IsMixed", np.array([[0.0]])),
            ("Affine570", np.asarray(A, dtype=float)),
        ])

    def volume_struct(voxels, A, pcs="LPS+",
                      modality="unknown",
                      spatial_units="mm",
                      window_centers=None,
                      window_widths=None, meaning=None):
        V = np.asarray(voxels)
        if V.ndim == 2:
            V = V[:, :, None]
        vs = np.array(V.shape[:3], dtype=float)
        if meaning is None:
            meaning = meaning_of(A, pcs)
        planes = [AXIS_PLANE[WORD_AXIS[w]] for w in meaning]
        spacing = np.array([np.linalg.norm(A[:3, 0]),
                            np.linalg.norm(A[:3, 1]),
                            np.linalg.norm(A[:3, 2])])
        normal = A[:3, 2] / max(spacing[2], 1e-300)
        counts = {}
        for d, w in enumerate(meaning):
            counts[AXIS_PLANE[WORD_AXIS[w]]] = V.shape[d]
        wc = (np.zeros((0, 1)) if window_centers is None
              else col(window_centers))
        ww = (np.zeros((0, 1)) if window_widths is None
              else col(window_widths))
        return struct_of([
            (CLS, "medicalVolume"),
            ("Voxels", V),
            ("VolumeGeometry", ref_struct(vs, A, pcs)),
            ("SpatialUnits", spatial_units),
            ("Orientation", planes[2]),
            ("VoxelSpacing", row(spacing)),
            ("NormalVector", row(normal)),
            ("NumCoronalSlices", np.array(
                [[float(counts.get("coronal", 0))]])),
            ("NumSagittalSlices", np.array(
                [[float(counts.get("sagittal", 0))]])),
            ("NumTransverseSlices", np.array(
                [[float(counts.get("transverse", 0))]])),
            ("PlaneMapping", StringArray([planes])),
            ("DataDimensionMeaning",
             StringArray([list(meaning)])),
            ("Modality", modality),
            ("WindowCenters", wc),
            ("WindowWidths", ww),
        ])

    def volume_fields(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "medicalVolume":
            err(name, "ورودی medicalVolume باشد")
        return f

    def affine_of_volume(name, f):
        ref = fields_of(f["VolumeGeometry"])
        if ref is None or "Affine570" not in ref:
            err(name, "VolumeGeometry هندسهٔ آفین ندارد")
        return np.asarray(ref["Affine570"], dtype=float), \
            ref.get("PatientCoordinateSystem", "LPS+")

    def enrich_volume(v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "medicalVolume":
            return v
        A, pcs = affine_of_volume("medicalVolume", f)
        meaning = meaning_of(A, pcs)
        wc = np.asarray(f.get("WindowCenters",
                              np.zeros((0, 1))),
                        dtype=float).ravel()
        ww = np.asarray(f.get("WindowWidths",
                              np.zeros((0, 1))),
                        dtype=float).ravel()
        return volume_struct(
            f["Voxels"], A, pcs,
            modality=f.get("Modality", "unknown"),
            spatial_units=f.get("SpatialUnits", "mm"),
            window_centers=wc if wc.size else None,
            window_widths=ww if ww.size else None,
            meaning=meaning)

    DIRECTION_CODES = {
        "coronal": ["inferior", "left", "posterior"],
        "sagittal": ["inferior", "posterior", "left"],
        "transverse": ["posterior", "left", "inferior"],
    }

    def b_update_orientation(it, a):
        name = "updateOrientation"
        need(name, a, 2, 2)
        f = volume_fields(name, a[0])
        words = text_list(name, a[1], "direction")
        words = [w.strip().lower() for w in words]
        if len(words) == 1:
            if words[0] not in DIRECTION_CODES:
                err(name, "direction یکی از coronal و "
                    "sagittal و transverse باشد")
            target = DIRECTION_CODES[words[0]]
        elif len(words) == 3:
            if any(w not in WORD_AXIS for w in words):
                err(name, "orientationCode از left و right "
                    "و posterior و anterior و superior و "
                    "inferior باشد")
            if sorted(WORD_AXIS[w] for w in words) != \
                    [0, 1, 2]:
                err(name, "orientationCode هر محور تشریحی "
                    "را یک بار داشته باشد")
            target = words
        else:
            err(name, "direction رشته یا کد سه‌عنصری باشد")
        V = np.asarray(f["Voxels"])
        A, pcs = affine_of_volume(name, f)
        current = meaning_of(A, pcs)
        if "DataDimensionMeaning" in f:
            cur = text_list(name, f["DataDimensionMeaning"],
                            "DataDimensionMeaning")
            if len(cur) == 3 and sorted(
                    WORD_AXIS.get(w, -1) for w in cur) == \
                    [0, 1, 2]:
                current = [w.lower() for w in cur]
        old_of_axis = {WORD_AXIS[w]: d
                       for d, w in enumerate(current)}
        perm = []
        flips = []
        for w in target:
            d = old_of_axis[WORD_AXIS[w]]
            perm.append(d)
            flips.append(current[d] != w)
        W = np.transpose(V, axes=perm)
        for j, flip in enumerate(flips):
            if flip:
                W = np.flip(W, axis=j)
        W = np.ascontiguousarray(W)
        vecs = dim_vectors(A)
        new_vecs = [(-vecs[perm[j]] if flips[j]
                     else vecs[perm[j]]) for j in range(3)]
        centre0 = A[:3, :3] @ [1.0, 1.0, 1.0] + A[:3, 3]
        for j, flip in enumerate(flips):
            if flip:
                centre0 = centre0 + \
                    (V.shape[perm[j]] - 1) * vecs[perm[j]]
        B = np.eye(4)
        B[:3, 0] = new_vecs[1]   # col = new dim 2
        B[:3, 1] = new_vecs[0]   # row = new dim 1
        B[:3, 2] = new_vecs[2]   # slice = new dim 3
        B[:3, 3] = centre0 - B[:3, :3].sum(axis=1)
        return volume_struct(
            W, B, pcs,
            modality=f.get("Modality", "unknown"),
            spatial_units=f.get("SpatialUnits", "mm"),
            meaning=target)

    def slice_dim_of(name, f, direction):
        planes = None
        if "PlaneMapping" in f:
            planes = [w.lower() for w in text_list(
                name, f["PlaneMapping"], "PlaneMapping")]
        if planes and direction in planes:
            return planes.index(direction)
        return {"coronal": 0, "sagittal": 1,
                "transverse": 2}[direction]

    def slice_general(name, a, what):
        f = volume_fields(name, a[0]) if a else err(
            name, "medicalVolume می‌خواهد")
        need(name, a, 3, 3)
        idx = int_of(name, a[1], "slice", lo=1)
        direction = text_arg(
            name, a[2], "direction",
            ["transverse", "coronal", "sagittal"])
        V = np.asarray(f["Voxels"])
        d = slice_dim_of(name, f, direction)
        if idx > V.shape[d]:
            err(name, "slice بیرون از حجم است")
        A, _pcs = affine_of_volume(name, f)
        sl = np.take(V, idx - 1, axis=d)
        rest = [j for j in range(3) if j != d]
        corners = []
        for ra, cb in ((0, 0), (0, 1), (1, 1), (1, 0)):
            pos = [0, 0, 0]
            pos[d] = idx
            pos[rest[0]] = 1 if ra == 0 else V.shape[rest[0]]
            pos[rest[1]] = 1 if cb == 0 else V.shape[rest[1]]
            # array (row, col, slice) -> intrinsic (x, y, z)
            intr = np.array([pos[1], pos[0], pos[2]],
                            dtype=float)
            corners.append(A[:3, :3] @ intr + A[:3, 3])
        corners = np.array(corners)
        if what == "corners":
            return corners
        if what == "limits":
            half = 0.5 * (np.abs(A[:3, 0])
                          + np.abs(A[:3, 1])
                          + np.abs(A[:3, 2]))
            lo = corners.min(axis=0) - half
            hi = corners.max(axis=0) + half
            return multi_out(it_global[0], [
                row([lo[0], hi[0]]), row([lo[1], hi[1]]),
                row([lo[2], hi[2]])])
        spacing = np.asarray(f["VoxelSpacing"],
                             dtype=float).ravel()
        normal_axis = {0: 1, 1: 0, 2: 2}[d]
        spacings = [spacing[j] for j in range(3)
                    if j != normal_axis]
        return multi_out(it_global[0], [
            sl, row(corners[0]), row(spacings)])

    it_global = [None]

    def make_slice_override(orig_name, what):
        def fn(it, a):
            if a and cls_of(a[0]) == "medicalVolume":
                f = fields_of(a[0])
                direction = text_of(a[2]) if len(a) > 2 \
                    else None
                planes = None
                if "PlaneMapping" in f:
                    planes = [w.lower() for w in text_list(
                        orig_name, f["PlaneMapping"],
                        "PlaneMapping")]
                # the step-570 path already matches the
                # documented contract for the original
                # plane order; the general path serves
                # reoriented volumes.
                if planes is None or planes == [
                        "coronal", "sagittal",
                        "transverse"]:
                    return ORIG[orig_name](it, a)
                it_global[0] = it
                return slice_general(orig_name, a, what)
            return ORIG[orig_name](it, a)
        return fn

    # ---------- NRRD / Interfile (D2) ----------
    NRRD_TYPES = {
        "signed char": np.int8, "int8": np.int8,
        "int8_t": np.int8, "char": np.int8,
        "unsigned char": np.uint8, "uchar": np.uint8,
        "uint8": np.uint8, "uint8_t": np.uint8,
        "short": np.int16, "short int": np.int16,
        "signed short": np.int16, "int16": np.int16,
        "int16_t": np.int16,
        "ushort": np.uint16, "unsigned short": np.uint16,
        "uint16": np.uint16, "uint16_t": np.uint16,
        "int": np.int32, "signed int": np.int32,
        "int32": np.int32, "int32_t": np.int32,
        "uint": np.uint32, "unsigned int": np.uint32,
        "uint32": np.uint32, "uint32_t": np.uint32,
        "longlong": np.int64, "long long": np.int64,
        "int64": np.int64, "int64_t": np.int64,
        "ulonglong": np.uint64,
        "unsigned long long": np.uint64,
        "uint64": np.uint64, "uint64_t": np.uint64,
        "float": np.float32, "double": np.float64,
    }

    def read_bytes(name, path):
        try:
            if path.endswith(".gz"):
                with gzip.open(path, "rb") as fh:
                    return fh.read()
            with open(path, "rb") as fh:
                return fh.read()
        except OSError as exc:
            err(name, f"پرونده خوانده نشد: {exc}")

    def parse_nrrd(name, path):
        data = read_bytes(name, path)
        if not data[:4] == b"NRRD":
            err(name, "پرونده NRRD نیست")
        # header is ASCII lines ended by a blank line
        pos = 0
        fields = {}
        while pos < len(data):
            nl = data.find(b"\n", pos)
            if nl < 0:
                err(name, "سرآیند NRRD ناتمام است")
            line = data[pos:nl].decode(
                "ascii", "replace").rstrip("\r")
            pos = nl + 1
            if line.strip() == "":
                break
            if line.startswith("#") or \
                    line.startswith("NRRD"):
                continue
            if ":=" in line:
                continue
            if ":" in line:
                key, val = line.split(":", 1)
                fields[key.strip().lower()] = val.strip()
        typ = fields.get("type", "").lower()
        if typ not in NRRD_TYPES:
            err(name, f"نوع NRRD برابر {typ} ساخته نشده است")
        dt = NRRD_TYPES[typ]
        dim = int(fields.get("dimension", "0") or 0)
        sizes = [int(x) for x in
                 fields.get("sizes", "").split()]
        if dim < 2 or len(sizes) != dim:
            err(name, "dimension و sizes در NRRD ناسازگار است")
        encoding = fields.get("encoding", "raw").lower()
        endian = fields.get("endian", "little").lower()
        byteorder = ">" if endian == "big" else "<"
        body = data[pos:]
        if "data file" in fields or "datafile" in fields:
            rel = fields.get("data file",
                             fields.get("datafile", ""))
            if rel.upper() == "LIST":
                err(name, "NRRD با data file برابر LIST "
                    "ساخته نشده است")
            dpath = rel if os.path.isabs(rel) else \
                os.path.join(os.path.dirname(
                    os.path.abspath(path)), rel)
            body = read_bytes(name, dpath)
        line_skip = int(fields.get("line skip",
                                   fields.get("lineskip",
                                              "0")) or 0)
        for _ in range(line_skip):
            nl = body.find(b"\n")
            if nl < 0:
                err(name, "دادهٔ NRRD کوتاه است")
            body = body[nl + 1:]
        byte_skip = int(fields.get("byte skip",
                                   fields.get("byteskip",
                                              "0")) or 0)
        count = int(np.prod(sizes))
        if encoding in ("raw",):
            raw = body[byte_skip:] if byte_skip >= 0 else \
                body[len(body) - count
                     * np.dtype(dt).itemsize:]
            flat = np.frombuffer(
                raw, dtype=np.dtype(dt).newbyteorder(
                    byteorder))
        elif encoding in ("gzip", "gz"):
            raw = gzip.decompress(body)
            flat = np.frombuffer(
                raw, dtype=np.dtype(dt).newbyteorder(
                    byteorder))
        elif encoding in ("bzip2", "bz2"):
            raw = bz2.decompress(body)
            flat = np.frombuffer(
                raw, dtype=np.dtype(dt).newbyteorder(
                    byteorder))
        elif encoding in ("ascii", "text", "txt"):
            vals = np.fromstring(body, sep=" ")
            flat = vals.astype(dt)
        elif encoding == "hex":
            raw = bytes.fromhex(
                "".join(body.decode("ascii", "replace")
                        .split()))
            flat = np.frombuffer(
                raw, dtype=np.dtype(dt).newbyteorder(
                    byteorder))
        else:
            err(name, f"encoding برابر {encoding} در NRRD "
                "ساخته نشده است")
        if flat.size < count:
            err(name, "دادهٔ NRRD کوتاه‌تر از sizes است")
        arr = np.array(flat[:count].reshape(
            sizes, order="F")).astype(dt)
        # geometry: space directions are per axis, the
        # space origin is the centre of voxel (0,0,0)
        space = fields.get("space", "").lower()
        pcs = "RAS+" if "right" in space else "LPS+"
        directions = None
        if "space directions" in fields:
            toks = fields["space directions"].split()
            directions = []
            for tok in toks:
                if tok.lower() == "none":
                    directions.append(None)
                else:
                    directions.append(np.array(
                        [float(x) for x in tok.strip("()")
                         .split(",")]))
        spacings = None
        if "spacings" in fields:
            spacings = [float(x) for x in
                        fields["spacings"].split()]
        origin = np.zeros(3)
        if "space origin" in fields:
            origin = np.array([float(x) for x in
                               fields["space origin"]
                               .strip("()").split(",")])
        units = "unknown"
        if "space units" in fields:
            u = fields["space units"].split()
            if u:
                units = u[0].strip('"')
                if units in ("mm", "millimeter",
                             "millimeters"):
                    units = "mm"
        return arr, sizes, directions, spacings, origin, \
            pcs, units

    def nrrd_volume(name, path):
        arr, sizes, directions, spacings, origin, pcs, \
            units = parse_nrrd(name, path)
        if arr.ndim == 4:
            # leading non-spatial (channel) axis
            if directions and directions[0] is None:
                arr = arr[0]
                sizes = sizes[1:]
                directions = directions[1:]
                if spacings:
                    spacings = spacings[1:]
            else:
                err(name, "NRRD چهاربعدی فضایی ساخته نشده است")
        if arr.ndim == 2:
            arr = arr[:, :, None]
            sizes = sizes + [1]
        if arr.ndim != 3:
            err(name, "حجم NRRD سه‌بعدی باشد")
        # NRRD axes are (x, y, z); Voxels are
        # (row=y, col=x, slice=z)
        V = np.ascontiguousarray(
            np.transpose(arr, (1, 0, 2)))
        vecs = []
        for axis in range(3):
            if directions and axis < len(directions) \
                    and directions[axis] is not None:
                vecs.append(np.asarray(
                    directions[axis], dtype=float))
            elif spacings and axis < len(spacings) \
                    and math.isfinite(spacings[axis]):
                v = np.zeros(3)
                v[axis] = spacings[axis]
                vecs.append(v)
            else:
                v = np.zeros(3)
                v[axis] = 1.0
                vecs.append(v)
        A = np.eye(4)
        A[:3, 0] = vecs[0]   # col step (x axis)
        A[:3, 1] = vecs[1]   # row step (y axis)
        A[:3, 2] = vecs[2]   # slice step (z axis)
        A[:3, 3] = origin - A[:3, :3].sum(axis=1)
        return volume_struct(V, A, pcs,
                             spatial_units=units)

    def parse_interfile(name, path):
        base = path
        for ext in (".hdr", ".img", ".i33", ".ima"):
            if base.lower().endswith(ext):
                base = base[:-len(ext)]
                break
        hdr_path = base + ".hdr"
        if not os.path.isfile(hdr_path):
            err(name, f"پروندهٔ '{hdr_path}' یافت نشد")
        fields = {}
        with open(hdr_path, "r", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("!") and \
                        ":=" not in line:
                    if ":=" not in line:
                        continue
                if ":=" in line:
                    key, val = line.split(":=", 1)
                    key = key.strip().lstrip("!").lower()
                    fields[key] = val.strip()
        def iget(key, default=0):
            try:
                return int(float(fields.get(key, default)))
            except (TypeError, ValueError):
                return default
        ndim = iget("number of dimensions", 3)
        sizes = [iget(f"matrix size [{i + 1}]", 0)
                 for i in range(max(ndim, 1))]
        if any(s <= 0 for s in sizes):
            err(name, "matrix size در Interfile ناقص است")
        nbytes = iget("number of bytes per pixel", 2)
        fmt = fields.get("number format", "").lower()
        if "float" in fmt:
            dt = np.float32 if nbytes == 4 else np.float64
        elif "unsigned" in fmt:
            dt = {1: np.uint8, 2: np.uint16,
                  4: np.uint32}.get(nbytes)
        else:
            dt = {1: np.int8, 2: np.int16,
                  4: np.int32}.get(nbytes)
        if dt is None:
            err(name, "نوع دادهٔ Interfile ساخته نشده است")
        data_name = fields.get("name of data file",
                               fields.get("data file name",
                                          ""))
        if data_name:
            dpath = data_name if os.path.isabs(data_name) \
                else os.path.join(os.path.dirname(
                    os.path.abspath(hdr_path)), data_name)
        else:
            dpath = None
            for ext in (".img", ".i33", ".ima", ".raw"):
                if os.path.isfile(base + ext):
                    dpath = base + ext
                    break
            if dpath is None:
                err(name, "پروندهٔ دادهٔ Interfile یافت نشد")
        raw = read_bytes(name, dpath)
        offset = iget("data offset in bytes", 0)
        flat = np.frombuffer(
            raw[offset:],
            dtype=np.dtype(dt).newbyteorder("<"))
        count = int(np.prod(sizes))
        if flat.size < count:
            err(name, "دادهٔ Interfile کوتاه‌تر از ابعاد است")
        arr = np.array(flat[:count].reshape(
            sizes, order="F")).astype(dt)
        scale = []
        for i in range(3):
            try:
                scale.append(float(fields.get(
                    f"scaling factor (mm/pixel) [{i + 1}]",
                    1.0)))
            except ValueError:
                scale.append(1.0)
        modality = fields.get("study modality",
                              fields.get("modality",
                                         "unknown"))
        return arr, sizes, scale, modality

    def interfile_volume(name, path):
        arr, sizes, scale, modality = parse_interfile(
            name, path)
        if arr.ndim == 2:
            arr = arr[:, :, None]
            sizes = sizes + [1]
        if arr.ndim > 3:
            arr = arr[:, :, :, 0]
        V = np.ascontiguousarray(
            np.transpose(arr, (1, 0, 2)))
        A = np.diag([scale[0], scale[1], scale[2], 1.0])
        A[:3, 3] = -np.array(scale)
        return volume_struct(V, A, "RAS+",
                             modality=modality)

    # ---------- NIfTI-2 (D5) ----------
    NIFTI_TYPES = {
        2: (np.uint8, "uint8"), 4: (np.int16, "int16"),
        8: (np.int32, "int32"), 16: (np.float32, "single"),
        64: (np.float64, "double"), 256: (np.int8, "int8"),
        512: (np.uint16, "uint16"),
        768: (np.uint32, "uint32"),
        1024: (np.int64, "int64"),
        1280: (np.uint64, "uint64"),
    }
    NIFTI_CODE = {v[1]: k for k, v in NIFTI_TYPES.items()}

    def nifti2_header(name, data):
        if len(data) < 540:
            return None
        for endian in ("<", ">"):
            if _struct.unpack_from(endian + "i", data,
                                   0)[0] == 540 and \
                    data[4:7] in (b"n+2", b"ni2"):
                break
        else:
            return None
        datatype, bitpix = _struct.unpack_from(
            endian + "hh", data, 12)
        dim = _struct.unpack_from(endian + "8q", data, 16)
        nd = int(dim[0])
        shape = tuple(int(dim[i + 1]) for i in range(nd))
        pixdim = _struct.unpack_from(endian + "8d",
                                     data, 104)
        vox_offset = _struct.unpack_from(
            endian + "q", data, 168)[0]
        scl_slope, scl_inter = _struct.unpack_from(
            endian + "dd", data, 176)
        descrip = data[240:320].split(b"\x00")[0].decode(
            "ascii", "replace")
        aux_file = data[320:344].split(b"\x00")[0].decode(
            "ascii", "replace")
        qform, sform = _struct.unpack_from(
            endian + "ii", data, 344)
        quatern = _struct.unpack_from(endian + "3d",
                                      data, 352)
        qoffset = _struct.unpack_from(endian + "3d",
                                      data, 376)
        srow = tuple(_struct.unpack_from(
            endian + "4d", data, 400 + 32 * i)
            for i in range(3))
        return {"endian": endian, "shape": shape,
                "datatype": int(datatype),
                "bitpix": int(bitpix), "pixdim": pixdim,
                "vox_offset": int(vox_offset),
                "scl_slope": float(scl_slope),
                "scl_inter": float(scl_inter),
                "descrip": descrip, "aux_file": aux_file,
                "qform": int(qform), "sform": int(sform),
                "quatern": quatern, "qoffset": qoffset,
                "srow": srow, "magic": data[4:12]}

    def nifti_affine(hdr):
        if hdr["sform"] > 0:
            A = np.eye(4)
            A[0, :] = hdr["srow"][0]
            A[1, :] = hdr["srow"][1]
            A[2, :] = hdr["srow"][2]
            return A
        if hdr["qform"] > 0:
            b, c, d = hdr["quatern"]
            a2 = 1.0 - (b * b + c * c + d * d)
            a = math.sqrt(a2) if a2 > 0 else 0.0
            R = np.array([
                [a*a+b*b-c*c-d*d, 2*b*c-2*a*d,
                 2*b*d+2*a*c],
                [2*b*c+2*a*d, a*a+c*c-b*b-d*d,
                 2*c*d-2*a*b],
                [2*b*d-2*a*c, 2*c*d+2*a*b,
                 a*a+d*d-c*c-b*b]])
            pix = np.array(hdr["pixdim"][1:4], dtype=float)
            qfac = -1.0 if hdr["pixdim"][0] < 0 else 1.0
            A = np.eye(4)
            A[:3, :3] = R @ np.diag(
                [pix[0], pix[1], pix[2] * qfac])
            A[:3, 3] = hdr["qoffset"]
            return A
        pix = np.array(hdr["pixdim"][1:4], dtype=float)
        pix[pix == 0] = 1.0
        A = np.eye(4)
        A[:3, :3] = np.diag(pix)
        return A

    def nifti2_info_struct(name, path, hdr):
        dt = NIFTI_TYPES.get(hdr["datatype"],
                             (None, "unknown"))[1]
        shape = hdr["shape"]
        pix = [float(hdr["pixdim"][i + 1])
               for i in range(len(shape))]
        A = nifti_affine(hdr)
        transform = struct_of([
            ("T", A.T.copy()),
            ("Dimensionality", np.array([[3.0]])),
            ("TformClass", "affine3d"),
        ])
        raw = struct_of([
            ("dim", row([len(shape)] + list(shape)
                        + [1] * (7 - len(shape)))),
            ("datatype", np.array(
                [[float(hdr["datatype"])]])),
            ("bitpix", np.array([[float(hdr["bitpix"])]])),
            ("pixdim", row(hdr["pixdim"])),
            ("vox_offset", np.array(
                [[float(hdr["vox_offset"])]])),
            ("scl_slope", np.array([[hdr["scl_slope"]]])),
            ("scl_inter", np.array([[hdr["scl_inter"]]])),
            ("descrip", hdr["descrip"]),
            ("aux_file", hdr["aux_file"]),
            ("qform_code", np.array(
                [[float(hdr["qform"])]])),
            ("sform_code", np.array(
                [[float(hdr["sform"])]])),
            ("quatern_b", np.array([[hdr["quatern"][0]]])),
            ("quatern_c", np.array([[hdr["quatern"][1]]])),
            ("quatern_d", np.array([[hdr["quatern"][2]]])),
            ("qoffset_x", np.array([[hdr["qoffset"][0]]])),
            ("qoffset_y", np.array([[hdr["qoffset"][1]]])),
            ("qoffset_z", np.array([[hdr["qoffset"][2]]])),
            ("srow_x", row(hdr["srow"][0])),
            ("srow_y", row(hdr["srow"][1])),
            ("srow_z", row(hdr["srow"][2])),
            ("magic", "n+2"),
        ])
        try:
            size = os.path.getsize(path)
            mtime = time.strftime(
                "%d-%b-%Y %H:%M:%S",
                time.localtime(os.path.getmtime(path)))
        except OSError:
            size, mtime = 0, ""
        return struct_of([
            ("Filename", os.path.abspath(path)),
            ("FileModDate", mtime),
            ("FileSize", np.array([[float(size)]])),
            ("Format", "NIfTI2"),
            ("ImageSize", row(shape)),
            ("PixelDimensions", row(pix)),
            ("Datatype", dt),
            ("BitsPerPixel", np.array(
                [[float(hdr["bitpix"])]])),
            ("SpaceUnits", "Millimeter"),
            ("TimeUnits", "Second"),
            ("Description", hdr["descrip"]),
            ("AuxFile", hdr["aux_file"]),
            ("TransformName",
             "Sform" if hdr["sform"] > 0 else
             "Qform" if hdr["qform"] > 0 else "None"),
            ("Transform", transform),
            ("raw", raw),
        ])

    def nifti_path(name, filename):
        for cand in (filename, filename + ".nii",
                     filename + ".nii.gz",
                     filename + ".hdr"):
            if os.path.isfile(cand):
                return cand
        err(name, f"پروندهٔ '{filename}' یافت نشد")

    def read_nifti2(name, path):
        data = read_bytes(name, path)
        hdr = nifti2_header(name, data)
        if hdr is None:
            return None, None
        dt = NIFTI_TYPES.get(hdr["datatype"])
        if dt is None:
            err(name, "datatype ناشناختهٔ NIfTI-2")
        offset = hdr["vox_offset"] or 544
        flat = np.frombuffer(
            data, dtype=np.dtype(dt[0]).newbyteorder(
                hdr["endian"]), offset=offset)
        count = int(np.prod(hdr["shape"]))
        if flat.size < count:
            err(name, "دادهٔ NIfTI-2 کوتاه‌تر از ابعاد است")
        V = np.array(flat[:count].reshape(
            hdr["shape"], order="F"))
        return V, hdr

    def build_nifti2(name, V, info_f, endian, combined):
        V = np.asarray(V)
        if V.ndim < 2 or V.ndim > 4:
            err(name, "V حجم دوبعدی تا چهاربعدی باشد")
        if V.dtype == bool:
            V = V.astype(np.uint8)
        dtype_name = {np.dtype(np.uint8): "uint8",
                      np.dtype(np.int8): "int8",
                      np.dtype(np.uint16): "uint16",
                      np.dtype(np.int16): "int16",
                      np.dtype(np.uint32): "uint32",
                      np.dtype(np.int32): "int32",
                      np.dtype(np.uint64): "uint64",
                      np.dtype(np.int64): "int64",
                      np.dtype(np.float32): "single",
                      np.dtype(np.float64): "double"}.get(
                          V.dtype)
        if dtype_name is None:
            err(name, "نوع V پشتیبانی نمی‌شود")
        code = NIFTI_CODE[dtype_name]
        bitpix = 8 * V.dtype.itemsize
        shape = list(V.shape)
        pixdim = [1.0] * 8
        descrip = ""
        A = None
        if info_f is not None:
            if "ImageSize" in info_f:
                want = np.asarray(info_f["ImageSize"],
                                  dtype=float).ravel()
                if list(want.astype(int)) != shape:
                    err(name, "اندازهٔ V با info نمی‌خواند")
            if "PixelDimensions" in info_f:
                pix = np.asarray(
                    info_f["PixelDimensions"],
                    dtype=float).ravel()
                for i, p in enumerate(pix[:len(shape)]):
                    pixdim[i + 1] = float(p)
            if "Description" in info_f:
                descrip = str(info_f["Description"])[:80]
            if "Transform" in info_f:
                tf = fields_of(info_f["Transform"])
                if tf is not None and "T" in tf:
                    A = np.asarray(tf["T"], dtype=float).T
        if A is None:
            A = np.diag([pixdim[1], pixdim[2], pixdim[3],
                         1.0])
        elif info_f is not None and \
                "PixelDimensions" in info_f:
            for i in range(3):
                norm = np.linalg.norm(A[:3, i])
                if norm > 0:
                    A[:3, i] *= pixdim[i + 1] / norm
        hdr = bytearray(540)
        _struct.pack_into(endian + "i", hdr, 0, 540)
        hdr[4:12] = b"n+2\x00\r\n\x1a\n" if combined \
            else b"ni2\x00\r\n\x1a\n"
        _struct.pack_into(endian + "hh", hdr, 12,
                          code, bitpix)
        dim = [len(shape)] + shape + [1] * (7 - len(shape))
        _struct.pack_into(endian + "8q", hdr, 16, *dim)
        _struct.pack_into(endian + "8d", hdr, 104, *pixdim)
        _struct.pack_into(endian + "q", hdr, 168,
                          544 if combined else 0)
        _struct.pack_into(endian + "dd", hdr, 176, 1.0, 0.0)
        raw_desc = descrip.encode("ascii", "replace")[:80]
        hdr[240:240 + len(raw_desc)] = raw_desc
        _struct.pack_into(endian + "ii", hdr, 344, 1, 1)
        R = A[:3, :3].copy()
        for i in range(3):
            n = np.linalg.norm(R[:, i])
            if n > 0:
                R[:, i] /= n
        if np.linalg.det(R) < 0:
            R[:, 2] *= -1
            pixdim[0] = -1.0
            _struct.pack_into(endian + "8d", hdr, 104,
                              *pixdim)
        trace = np.trace(R)
        if trace > 0:
            s = math.sqrt(trace + 1.0) * 2
            qw = 0.25 * s
            qx = (R[2, 1] - R[1, 2]) / s
            qy = (R[0, 2] - R[2, 0]) / s
            qz = (R[1, 0] - R[0, 1]) / s
        else:
            qw, qx, qy, qz = 1.0, 0.0, 0.0, 0.0
            _struct.pack_into(endian + "i", hdr, 344, 0)
        if qw < 0:
            qw, qx, qy, qz = -qw, -qx, -qy, -qz
        _struct.pack_into(endian + "3d", hdr, 352,
                          float(qx), float(qy), float(qz))
        _struct.pack_into(endian + "3d", hdr, 376,
                          float(A[0, 3]), float(A[1, 3]),
                          float(A[2, 3]))
        _struct.pack_into(endian + "4d", hdr, 400, *A[0])
        _struct.pack_into(endian + "4d", hdr, 432, *A[1])
        _struct.pack_into(endian + "4d", hdr, 464, *A[2])
        body = V.astype(V.dtype.newbyteorder(endian)) \
            .tobytes(order="F")
        return bytes(hdr), body

    def b_niftiwrite573(it, a):
        name = "niftiwrite"
        # only the NIfTI2 form is new; the rest delegates
        version = None
        for i in range(len(a) - 1):
            t = text_of(a[i])
            if t is not None and t.lower() == "version":
                version = text_of(a[i + 1])
        if version is None or version.lower() != "nifti2":
            return ORIG["niftiwrite"](it, a)
        need(name, a, 2)
        V = arr_nd(name, a[0], "V", keep_dtype=True)
        filename = text_arg(name, a[1], "filename")
        rest = list(a[2:])
        info_f = None
        if rest and fields_of(rest[0]) is not None:
            info_f = fields_of(rest[0])
            rest = rest[1:]
        opts = opts_of(name, rest,
                       ["Combined", "Endian", "Version"])
        combined = logical_of(name, opts["Combined"],
                              "Combined") \
            if "Combined" in opts else True
        endian = "<"
        if "Endian" in opts:
            e = text_arg(name, opts["Endian"], "Endian",
                         ["little", "big"])
            endian = ">" if e == "big" else "<"
        hdr, body = build_nifti2(name, V, info_f, endian,
                                 combined)
        try:
            if combined:
                path = filename
                if not (path.endswith(".nii")
                        or path.endswith(".nii.gz")):
                    path += ".nii"
                if path.endswith(".gz"):
                    with gzip.open(path, "wb") as fh:
                        fh.write(hdr + b"\x00" * 4 + body)
                else:
                    with open(path, "wb") as fh:
                        fh.write(hdr + b"\x00" * 4 + body)
            else:
                base = filename
                for ext in (".nii.gz", ".nii", ".hdr",
                            ".img"):
                    if base.endswith(ext):
                        base = base[:-len(ext)]
                        break
                with open(base + ".hdr", "wb") as fh:
                    fh.write(hdr)
                with open(base + ".img", "wb") as fh:
                    fh.write(body)
        except OSError as exc:
            err(name, f"پرونده نوشته نشد: {exc}")
        return np.zeros((0, 0))

    def b_niftiinfo573(it, a):
        name = "niftiinfo"
        if a and text_of(a[0]) is not None:
            try:
                path = nifti_path(name, text_of(a[0]))
            except EvalError:
                return ORIG["niftiinfo"](it, a)
            data = read_bytes(name, path)
            hdr = nifti2_header(name, data)
            if hdr is not None:
                return nifti2_info_struct(name, path, hdr)
        return ORIG["niftiinfo"](it, a)

    def b_niftiread573(it, a):
        name = "niftiread"
        filename = None
        if a:
            f = fields_of(a[0])
            if f is not None and "Filename" in f:
                filename = text_of(f["Filename"])
            else:
                filename = text_of(a[0])
        if filename is not None:
            try:
                path = nifti_path(name, filename)
            except EvalError:
                return ORIG["niftiread"](it, a)
            if not path.endswith(".hdr"):
                V, hdr = read_nifti2(name, path)
                if hdr is not None:
                    return V
            if path.endswith(".hdr"):
                # NIfTI-2 pair: header in .hdr, data .img
                data = read_bytes(name, path)
                hdr = nifti2_header(name, data)
                if hdr is not None:
                    img = read_bytes(name,
                                     path[:-4] + ".img")
                    dt = NIFTI_TYPES.get(hdr["datatype"])
                    flat = np.frombuffer(
                        img, dtype=np.dtype(dt[0])
                        .newbyteorder(hdr["endian"]))
                    count = int(np.prod(hdr["shape"]))
                    return np.array(flat[:count].reshape(
                        hdr["shape"], order="F"))
        return ORIG["niftiread"](it, a)

    # ---------- DICOM expanded dictionary (D4) ----------
    # Documented subset of the standard data dictionary,
    # wider than step 570 (RT structure set, sequences,
    # frame timing); still not the complete dictionary.
    DICOM_DICT = {
        (0x0002, 0x0000): ("FileMetaInformationGroupLength", "UL"),
        (0x0002, 0x0001): ("FileMetaInformationVersion", "OB"),
        (0x0002, 0x0002): ("MediaStorageSOPClassUID", "UI"),
        (0x0002, 0x0003): ("MediaStorageSOPInstanceUID", "UI"),
        (0x0002, 0x0010): ("TransferSyntaxUID", "UI"),
        (0x0002, 0x0012): ("ImplementationClassUID", "UI"),
        (0x0002, 0x0013): ("ImplementationVersionName", "SH"),
        (0x0002, 0x0016): ("SourceApplicationEntityTitle", "AE"),
        (0x0008, 0x0005): ("SpecificCharacterSet", "CS"),
        (0x0008, 0x0008): ("ImageType", "CS"),
        (0x0008, 0x0012): ("InstanceCreationDate", "DA"),
        (0x0008, 0x0013): ("InstanceCreationTime", "TM"),
        (0x0008, 0x0014): ("InstanceCreatorUID", "UI"),
        (0x0008, 0x0016): ("SOPClassUID", "UI"),
        (0x0008, 0x0018): ("SOPInstanceUID", "UI"),
        (0x0008, 0x0020): ("StudyDate", "DA"),
        (0x0008, 0x0021): ("SeriesDate", "DA"),
        (0x0008, 0x0022): ("AcquisitionDate", "DA"),
        (0x0008, 0x0023): ("ContentDate", "DA"),
        (0x0008, 0x0030): ("StudyTime", "TM"),
        (0x0008, 0x0031): ("SeriesTime", "TM"),
        (0x0008, 0x0032): ("AcquisitionTime", "TM"),
        (0x0008, 0x0033): ("ContentTime", "TM"),
        (0x0008, 0x0050): ("AccessionNumber", "SH"),
        (0x0008, 0x0060): ("Modality", "CS"),
        (0x0008, 0x0070): ("Manufacturer", "LO"),
        (0x0008, 0x0080): ("InstitutionName", "LO"),
        (0x0008, 0x0090): ("ReferringPhysicianName", "PN"),
        (0x0008, 0x0100): ("CodeValue", "SH"),
        (0x0008, 0x0102): ("CodingSchemeDesignator", "SH"),
        (0x0008, 0x0104): ("CodeMeaning", "LO"),
        (0x0008, 0x1030): ("StudyDescription", "LO"),
        (0x0008, 0x103E): ("SeriesDescription", "LO"),
        (0x0008, 0x1040): ("InstitutionalDepartmentName", "LO"),
        (0x0008, 0x1050): ("PerformingPhysicianName", "PN"),
        (0x0008, 0x1060): ("NameOfPhysiciansReadingStudy", "PN"),
        (0x0008, 0x1090): ("ManufacturerModelName", "LO"),
        (0x0008, 0x1110): ("ReferencedStudySequence", "SQ"),
        (0x0008, 0x1115): ("ReferencedSeriesSequence", "SQ"),
        (0x0008, 0x1140): ("ReferencedImageSequence", "SQ"),
        (0x0008, 0x1150): ("ReferencedSOPClassUID", "UI"),
        (0x0008, 0x1155): ("ReferencedSOPInstanceUID", "UI"),
        (0x0008, 0x2111): ("DerivationDescription", "ST"),
        (0x0010, 0x0010): ("PatientName", "PN"),
        (0x0010, 0x0020): ("PatientID", "LO"),
        (0x0010, 0x0030): ("PatientBirthDate", "DA"),
        (0x0010, 0x0040): ("PatientSex", "CS"),
        (0x0010, 0x1000): ("OtherPatientIDs", "LO"),
        (0x0010, 0x1010): ("PatientAge", "AS"),
        (0x0010, 0x1020): ("PatientSize", "DS"),
        (0x0010, 0x1030): ("PatientWeight", "DS"),
        (0x0018, 0x0015): ("BodyPartExamined", "CS"),
        (0x0018, 0x0050): ("SliceThickness", "DS"),
        (0x0018, 0x0060): ("KVP", "DS"),
        (0x0018, 0x0080): ("RepetitionTime", "DS"),
        (0x0018, 0x0081): ("EchoTime", "DS"),
        (0x0018, 0x0088): ("SpacingBetweenSlices", "DS"),
        (0x0018, 0x0093): ("PercentSampling", "DS"),
        (0x0018, 0x1000): ("DeviceSerialNumber", "LO"),
        (0x0018, 0x1020): ("SoftwareVersions", "LO"),
        (0x0018, 0x1063): ("FrameTime", "DS"),
        (0x0018, 0x1100): ("ReconstructionDiameter", "DS"),
        (0x0018, 0x1150): ("ExposureTime", "IS"),
        (0x0018, 0x1151): ("XRayTubeCurrent", "IS"),
        (0x0018, 0x1210): ("ConvolutionKernel", "SH"),
        (0x0018, 0x5100): ("PatientPosition", "CS"),
        (0x0020, 0x000D): ("StudyInstanceUID", "UI"),
        (0x0020, 0x000E): ("SeriesInstanceUID", "UI"),
        (0x0020, 0x0010): ("StudyID", "SH"),
        (0x0020, 0x0011): ("SeriesNumber", "IS"),
        (0x0020, 0x0012): ("AcquisitionNumber", "IS"),
        (0x0020, 0x0013): ("InstanceNumber", "IS"),
        (0x0020, 0x0032): ("ImagePositionPatient", "DS"),
        (0x0020, 0x0037): ("ImageOrientationPatient", "DS"),
        (0x0020, 0x0052): ("FrameOfReferenceUID", "UI"),
        (0x0020, 0x1040): ("PositionReferenceIndicator", "LO"),
        (0x0020, 0x1041): ("SliceLocation", "DS"),
        (0x0028, 0x0002): ("SamplesPerPixel", "US"),
        (0x0028, 0x0004): ("PhotometricInterpretation", "CS"),
        (0x0028, 0x0006): ("PlanarConfiguration", "US"),
        (0x0028, 0x0008): ("NumberOfFrames", "IS"),
        (0x0028, 0x0009): ("FrameIncrementPointer", "AT"),
        (0x0028, 0x0010): ("Rows", "US"),
        (0x0028, 0x0011): ("Columns", "US"),
        (0x0028, 0x0030): ("PixelSpacing", "DS"),
        (0x0028, 0x0034): ("PixelAspectRatio", "IS"),
        (0x0028, 0x0100): ("BitsAllocated", "US"),
        (0x0028, 0x0101): ("BitsStored", "US"),
        (0x0028, 0x0102): ("HighBit", "US"),
        (0x0028, 0x0103): ("PixelRepresentation", "US"),
        (0x0028, 0x0106): ("SmallestImagePixelValue", "US"),
        (0x0028, 0x0107): ("LargestImagePixelValue", "US"),
        (0x0028, 0x1050): ("WindowCenter", "DS"),
        (0x0028, 0x1051): ("WindowWidth", "DS"),
        (0x0028, 0x1052): ("RescaleIntercept", "DS"),
        (0x0028, 0x1053): ("RescaleSlope", "DS"),
        (0x0028, 0x1054): ("RescaleType", "LO"),
        (0x0028, 0x2110): ("LossyImageCompression", "CS"),
        (0x0032, 0x1032): ("RequestingPhysician", "PN"),
        (0x0032, 0x1060): ("RequestedProcedureDescription", "LO"),
        (0x0040, 0x0275): ("RequestAttributesSequence", "SQ"),
        (0x0040, 0x1001): ("RequestedProcedureID", "SH"),
        (0x3006, 0x0002): ("StructureSetLabel", "SH"),
        (0x3006, 0x0004): ("StructureSetName", "LO"),
        (0x3006, 0x0006): ("StructureSetDate", "DA"),
        (0x3006, 0x0008): ("StructureSetTime", "TM"),
        (0x3006, 0x0010): ("ReferencedFrameOfReferenceSequence", "SQ"),
        (0x3006, 0x0020): ("StructureSetROISequence", "SQ"),
        (0x3006, 0x0022): ("ROINumber", "IS"),
        (0x3006, 0x0024): ("ReferencedFrameOfReferenceUID", "UI"),
        (0x3006, 0x0026): ("ROIName", "LO"),
        (0x3006, 0x0028): ("ROIDescription", "ST"),
        (0x3006, 0x002A): ("ROIDisplayColor", "IS"),
        (0x3006, 0x002C): ("ROIVolume", "DS"),
        (0x3006, 0x0039): ("ROIContourSequence", "SQ"),
        (0x3006, 0x0040): ("ContourSequence", "SQ"),
        (0x3006, 0x0042): ("ContourGeometricType", "CS"),
        (0x3006, 0x0044): ("ContourSlabThickness", "DS"),
        (0x3006, 0x0045): ("ContourOffsetVector", "DS"),
        (0x3006, 0x0046): ("NumberOfContourPoints", "IS"),
        (0x3006, 0x0050): ("ContourData", "DS"),
        (0x3006, 0x0080): ("RTROIObservationsSequence", "SQ"),
        (0x3006, 0x0082): ("ObservationNumber", "IS"),
        (0x3006, 0x0084): ("ReferencedROINumber", "IS"),
        (0x3006, 0x0085): ("ROIObservationLabel", "SH"),
        (0x3006, 0x00A4): ("RTROIInterpretedType", "CS"),
        (0x300E, 0x0002): ("ApprovalStatus", "CS"),
        (0x7FE0, 0x0010): ("PixelData", "OW"),
    }
    DICOM_BY_NAME = {v[0].lower(): (k, v[1])
                     for k, v in DICOM_DICT.items()}
    _LONG_VRS = ("OB", "OW", "OF", "SQ", "UC", "UR",
                 "UT", "UN")

    def b_dicomlookup573(it, a):
        name = "dicomlookup"
        need(name, a, 1, 2)
        if len(a) == 1:
            t = text_of(a[0])
            if t is not None and t.lower() in \
                    DICOM_BY_NAME:
                (g, e), _vr = DICOM_BY_NAME[t.lower()]
                return multi_out(it, [
                    np.array([[float(g)]]),
                    np.array([[float(e)]])])
            return ORIG["dicomlookup"](it, a)
        def tag_value(v):
            t = text_of(v)
            if t is not None:
                return int(t.strip(), 16)
            return int(scalar_of(name, v, "tag"))
        try:
            g, e = tag_value(a[0]), tag_value(a[1])
        except (ValueError, EvalError):
            return ORIG["dicomlookup"](it, a)
        hit = DICOM_DICT.get((g, e))
        if hit:
            return hit[0]
        return ORIG["dicomlookup"](it, a)

    # ---------- DICOM parser with sequences (D4) ----------
    def decode_value(vr, raw, endian):
        if vr in ("US", "SS", "UL", "SL", "FL", "FD",
                  "AT"):
            fmt, size = {"US": ("H", 2), "SS": ("h", 2),
                         "UL": ("I", 4), "SL": ("i", 4),
                         "FL": ("f", 4), "FD": ("d", 8),
                         "AT": ("HH", 4)}[vr]
            n = len(raw) // size
            if vr == "AT":
                vals = []
                for i in range(n):
                    g, e = _struct.unpack_from(
                        endian + "HH", raw, i * 4)
                    vals.append(g * 65536 + e)
                return np.array(vals, dtype=float)
            return np.array(_struct.unpack(
                endian + fmt * n, raw[:size * n]),
                dtype=float)
        if vr in ("OB", "OW", "OF", "UN", "UC", "UR"):
            return raw
        txt = raw.decode("ascii", "replace") \
            .strip("\x00 ")
        if vr in ("DS", "IS"):
            if not txt:
                return np.zeros(0)
            try:
                return np.array([float(p) for p in
                                 txt.split("\\") if p != ""])
            except ValueError:
                return txt
        return txt

    def parse_dicom573(name, path):
        data = read_bytes(name, path)
        if len(data) < 132 or data[128:132] != b"DICM":
            err(name, "پرونده DICOM نیست (نشان DICM نیست)")
        elements = []   # for dicomdisp
        state = {"pixel": None, "pixel_pos": None,
                 "fragments": None, "transfer": None}

        def parse_dataset(pos, end, explicit, endian,
                          level):
            attrs = {}
            while pos + 8 <= end:
                g, e = _struct.unpack_from(
                    endian + "HH", data, pos)
                if g == 0xFFFE:
                    # item / delimitation handled by caller
                    return attrs, pos
                start = pos
                if explicit:
                    vr = data[pos + 4:pos + 6].decode(
                        "ascii", "replace")
                    if vr in _LONG_VRS:
                        ln = _struct.unpack_from(
                            endian + "I", data, pos + 8)[0]
                        vpos = pos + 12
                    else:
                        ln = _struct.unpack_from(
                            endian + "H", data, pos + 6)[0]
                        vpos = pos + 8
                else:
                    hit = DICOM_DICT.get((g, e))
                    vr = hit[1] if hit else "UN"
                    ln = _struct.unpack_from(
                        endian + "I", data, pos + 4)[0]
                    vpos = pos + 8
                hit = DICOM_DICT.get((g, e))
                key = hit[0] if hit else \
                    f"Private_{g:04X}_{e:04X}"
                if vr == "SQ" or (ln == 0xFFFFFFFF
                                  and (g, e) !=
                                  (0x7FE0, 0x0010)):
                    items, pos = parse_sequence(
                        vpos, ln, explicit, endian,
                        level + 1)
                    pairs = [(f"Item_{i + 1}", item)
                             for i, item in enumerate(items)]
                    value = struct_of(pairs) if pairs else \
                        StructArray([], [[{}]])
                    attrs[key] = value
                    elements.append(
                        (start, level, g, e, "SQ",
                         0 if ln == 0xFFFFFFFF else ln,
                         key, f"{len(items)} item(s)"))
                    continue
                if (g, e) == (0x7FE0, 0x0010) and \
                        ln == 0xFFFFFFFF:
                    frags, pos = parse_fragments(
                        vpos, endian)
                    state["fragments"] = frags
                    state["pixel_pos"] = vpos
                    elements.append(
                        (start, level, g, e, vr, 0, key,
                         f"{len(frags)} fragment(s)"))
                    continue
                if ln == 0xFFFFFFFF:
                    err(name, "طول نامعین DICOM برای "
                        f"({g:04X},{e:04X}) ساخته نشده است")
                raw = data[vpos:vpos + ln]
                if (g, e) == (0x7FE0, 0x0010):
                    state["pixel"] = raw
                    state["pixel_pos"] = vpos
                    shown = "*Binary*"
                else:
                    value = decode_value(
                        hit[1] if hit else vr, raw, endian)
                    attrs[key] = value
                    if isinstance(value, str):
                        shown = f"[{value} ]"
                    elif isinstance(value, np.ndarray):
                        shown = "[" + " ".join(
                            f"{x:g}" for x in
                            value.ravel()[:6]) + " ]"
                    else:
                        shown = "*Binary*"
                elements.append(
                    (start, level, g, e, vr, ln, key, shown))
                pos = vpos + ln
            return attrs, pos

        def parse_sequence(pos, ln, explicit, endian,
                           level):
            items = []
            end = len(data) if ln == 0xFFFFFFFF \
                else pos + ln
            while pos + 8 <= end:
                g, e = _struct.unpack_from(
                    endian + "HH", data, pos)
                iln = _struct.unpack_from(
                    endian + "I", data, pos + 4)[0]
                if (g, e) == (0xFFFE, 0xE0DD):
                    return items, pos + 8
                if (g, e) != (0xFFFE, 0xE000):
                    err(name, "توالی DICOM خراب است")
                ipos = pos + 8
                if iln == 0xFFFFFFFF:
                    item, ipos = parse_dataset(
                        ipos, len(data), explicit, endian,
                        level)
                    # item delimitation
                    if ipos + 8 <= len(data):
                        g2, e2 = _struct.unpack_from(
                            endian + "HH", data, ipos)
                        if (g2, e2) == (0xFFFE, 0xE00D):
                            ipos += 8
                    pos = ipos
                else:
                    item, _ = parse_dataset(
                        ipos, ipos + iln, explicit,
                        endian, level)
                    pos = ipos + iln
                items.append(struct_of(
                    list(item.items())) if item else
                    StructArray([], [[{}]]))
            return items, pos

        def parse_fragments(pos, endian):
            frags = []
            while pos + 8 <= len(data):
                g, e = _struct.unpack_from(
                    endian + "HH", data, pos)
                iln = _struct.unpack_from(
                    endian + "I", data, pos + 4)[0]
                if (g, e) == (0xFFFE, 0xE0DD):
                    return frags, pos + 8
                if (g, e) != (0xFFFE, 0xE000):
                    err(name, "قطعه‌های پیکسل DICOM خراب است")
                frags.append(data[pos + 8:pos + 8 + iln])
                pos = pos + 8 + iln
            return frags, pos

        # file meta: explicit VR little endian, group 0002
        pos = 132
        meta = {}
        while pos + 8 <= len(data):
            g, e = _struct.unpack_from("<HH", data, pos)
            if g != 0x0002:
                break
            vr = data[pos + 4:pos + 6].decode(
                "ascii", "replace")
            if vr in _LONG_VRS:
                ln = _struct.unpack_from(
                    "<I", data, pos + 8)[0]
                vpos = pos + 12
            else:
                ln = _struct.unpack_from(
                    "<H", data, pos + 6)[0]
                vpos = pos + 8
            hit = DICOM_DICT.get((g, e))
            key = hit[0] if hit else \
                f"Private_{g:04X}_{e:04X}"
            value = decode_value(hit[1] if hit else vr,
                                 data[vpos:vpos + ln], "<")
            meta[key] = value
            elements.append(
                (pos, 0, g, e, vr, ln, key,
                 f"[{value} ]" if isinstance(value, str)
                 else "*Binary*"))
            pos = vpos + ln
        transfer = str(meta.get(
            "TransferSyntaxUID",
            "1.2.840.10008.1.2.1"))
        state["transfer"] = transfer
        if transfer == "1.2.840.10008.1.2":
            explicit, endian = False, "<"
        elif transfer == "1.2.840.10008.1.2.2":
            explicit, endian = True, ">"
        elif transfer == "1.2.840.10008.1.2.1.99":
            # deflated explicit VR little endian
            raw = zlib.decompress(data[pos:], -15)
            data = data[:pos] + raw
            explicit, endian = True, "<"
        else:
            explicit, endian = True, "<"
        attrs, _ = parse_dataset(pos, len(data), explicit,
                                 endian, 0)
        merged = dict(meta)
        merged.update(attrs)
        return merged, state, elements, len(data), endian

    def rle_decode(name, frag, rows, cols, spp, bits):
        if len(frag) < 64:
            err(name, "قطعهٔ RLE کوتاه است")
        nseg = _struct.unpack_from("<I", frag, 0)[0]
        offsets = [_struct.unpack_from(
            "<I", frag, 4 + 4 * i)[0]
            for i in range(min(nseg, 15))]
        segments = []
        for i, off in enumerate(offsets):
            end = offsets[i + 1] if i + 1 < len(offsets) \
                else len(frag)
            seg = frag[off:end]
            out = bytearray()
            j = 0
            while j < len(seg) and len(out) < rows * cols:
                n = seg[j]
                j += 1
                if n <= 127:
                    out += seg[j:j + n + 1]
                    j += n + 1
                elif n >= 129:
                    if j < len(seg):
                        out += bytes([seg[j]]) * (257 - n)
                        j += 1
                # 128 is a no-op
            segments.append(bytes(out[:rows * cols]))
        bytes_per = bits // 8
        expect = spp * bytes_per
        if len(segments) < expect:
            err(name, "بخش‌های RLE ناقص است")
        # segments are ordered most-significant byte first
        # per sample
        planes = []
        for s in range(spp):
            chunk = segments[s * bytes_per:
                             (s + 1) * bytes_per]
            if bytes_per == 1:
                planes.append(np.frombuffer(
                    chunk[0], dtype=np.uint8)
                    .reshape(rows, cols))
            else:
                hi = np.frombuffer(chunk[0],
                                   dtype=np.uint8)
                lo = np.frombuffer(chunk[1],
                                   dtype=np.uint8)
                planes.append(
                    (hi.astype(np.uint16) * 256
                     + lo).reshape(rows, cols))
        if spp == 1:
            return planes[0]
        return np.stack(planes, axis=2)

    def jpeg_decode(name, blob):
        # reuse the in-tree baseline JPEG codec through
        # its builtin on a temporary file
        if "imageio" not in ORIG:
            err(name, "رمزگشای JPEG در دسترس نیست")
        fd, tmp = tempfile.mkstemp(suffix=".jpg")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(blob)
            out = ORIG["imageio"](
                _it[0], ["read", tmp])
            img = out[0] if isinstance(out, tuple) else out
            return np.asarray(img)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass

    _it = [None]

    def dicom_pixels573(name, attrs, state, endian,
                         frames=None):
        rows = int(np.atleast_1d(attrs["Rows"])[0])
        cols = int(np.atleast_1d(attrs["Columns"])[0])
        spp = int(np.atleast_1d(
            attrs.get("SamplesPerPixel", [1]))[0])
        bits = int(np.atleast_1d(
            attrs.get("BitsAllocated", [16]))[0])
        signed = int(np.atleast_1d(
            attrs.get("PixelRepresentation", [0]))[0]) == 1
        nframes = 1
        if "NumberOfFrames" in attrs:
            nframes = int(np.atleast_1d(
                attrs["NumberOfFrames"])[0])
        transfer = state.get("transfer") or ""
        frags = state.get("fragments")
        if frags is not None:
            # first fragment is the basic offset table
            body = frags[1:] if frags else []
            if transfer == "1.2.840.10008.1.2.5":
                imgs = [rle_decode(name, frag, rows, cols,
                                   spp, bits)
                        for frag in body]
            elif transfer in (
                    "1.2.840.10008.1.2.4.50",
                    "1.2.840.10008.1.2.4.51"):
                imgs = [jpeg_decode(name, frag)
                        for frag in body]
                imgs = [np.asarray(im) for im in imgs]
            elif transfer.startswith(
                    "1.2.840.10008.1.2.4."):
                err(name, "DICOM فشرده با نحو انتقال "
                    f"{transfer} ساخته نشده است "
                    "(JPEG2000 و JPEG-LS و JPEG lossless "
                    "در پین D4 است)")
            else:
                err(name, "پیکسل کپسوله‌شده با نحو انتقال "
                    f"{transfer} ساخته نشده است")
            if not imgs:
                err(name, "قطعهٔ پیکسل در پرونده نیست")
            if signed and bits == 16:
                imgs = [im.astype(np.uint16)
                        .view(np.int16) for im in imgs]
            if spp == 1:
                vol = np.stack(
                    [np.asarray(im).reshape(rows, cols)
                     for im in imgs], axis=2)
            else:
                vol = np.stack(imgs, axis=3)
        else:
            pixel = state.get("pixel")
            if pixel is None:
                err(name, "PixelData در پرونده نیست")
            dt = {(8, False): np.uint8, (8, True): np.int8,
                  (16, False): np.uint16,
                  (16, True): np.int16}.get((bits, signed))
            if dt is None:
                err(name, f"BitsAllocated برابر {bits} "
                    "ساخته نشده است")
            flat = np.frombuffer(
                pixel, dtype=np.dtype(dt)
                .newbyteorder(endian))
            expect = rows * cols * spp * nframes
            if flat.size < expect:
                err(name, "PixelData کوتاه‌تر از ابعاد است")
            flat = flat[:expect].astype(dt)
            if spp == 1:
                vol = flat.reshape(nframes, rows, cols)
                vol = np.transpose(vol, (1, 2, 0))
            else:
                planar = int(np.atleast_1d(
                    attrs.get("PlanarConfiguration",
                              [0]))[0])
                if planar == 1:
                    vol = flat.reshape(
                        nframes, spp, rows, cols)
                    vol = np.transpose(vol, (2, 3, 1, 0))
                else:
                    vol = flat.reshape(
                        nframes, rows, cols, spp)
                    vol = np.transpose(vol, (1, 2, 3, 0))
        if frames is not None:
            idx = [int(f) - 1 for f in frames]
            nf = vol.shape[2] if spp == 1 else vol.shape[3]
            if any(i < 0 or i >= nf for i in idx):
                err(name, "شمارهٔ قاب بیرون از بازه است")
            vol = vol[:, :, idx] if spp == 1 \
                else vol[:, :, :, idx]
        if vol.ndim == 3 and vol.shape[2] == 1:
            vol = vol[:, :, 0]
        if vol.ndim == 4 and vol.shape[3] == 1:
            vol = vol[:, :, :, 0]
        return vol

    def dicom_info573(name, path):
        attrs, state, _el, size, endian = \
            parse_dicom573(name, path)
        rows = int(np.atleast_1d(
            attrs.get("Rows", [0]))[0])
        cols = int(np.atleast_1d(
            attrs.get("Columns", [0]))[0])
        bits = int(np.atleast_1d(
            attrs.get("BitsAllocated", [0]))[0])
        spp = int(np.atleast_1d(
            attrs.get("SamplesPerPixel", [1]))[0])
        try:
            mtime = time.strftime(
                "%d-%b-%Y %H:%M:%S",
                time.localtime(os.path.getmtime(path)))
        except OSError:
            mtime = ""
        pairs = [
            ("Filename", os.path.abspath(path)),
            ("FileModDate", mtime),
            ("FileSize", np.array([[float(size)]])),
            ("Format", "DICOM"),
            ("FormatVersion", np.array([[3.0]])),
            ("Width", np.array([[float(cols)]])),
            ("Height", np.array([[float(rows)]])),
            ("BitDepth", np.array([[float(bits * spp)]])),
            ("ColorType",
             "truecolor" if spp == 3 else "grayscale"),
            ("SelectedFrames", np.zeros((0, 0))),
            ("StartOfPixelData", np.array(
                [[float(state.get("pixel_pos") or 0)]])),
        ]
        for key in sorted(attrs):
            v = attrs[key]
            if isinstance(v, np.ndarray):
                v = row(v) if v.size > 1 else \
                    np.array([[float(v.ravel()[0])]]) \
                    if v.size == 1 else np.zeros((0, 0))
            elif isinstance(v, (bytes, bytearray)):
                v = np.frombuffer(bytes(v),
                                  dtype=np.uint8) \
                    .reshape(-1, 1)
            pairs.append((key, v))
        return struct_of(pairs), attrs, state, endian

    def b_dicominfo573(it, a):
        name = "dicominfo"
        need(name, a, 1)
        filename = text_arg(name, a[0], "filename")
        opts_of(name, a[1:], ["Dictionary",
                              "UseVRHeuristic"])
        info, _attrs, _state, _endian = dicom_info573(
            name, filename)
        return info

    def b_dicomread573(it, a):
        name = "dicomread"
        _it[0] = it
        need(name, a, 1)
        rest = list(a[1:])
        frames = None
        if rest and text_of(rest[0]) is None:
            frames = vec_of(name, rest[0], "frames")
            rest = rest[1:]
        opts_of(name, rest, ["Dictionary",
                             "UseVRHeuristic"])
        f = fields_of(a[0])
        if f is not None:
            if "Filename" not in f:
                err(name, "info میدان Filename داشته باشد")
            filename = text_arg(name, f["Filename"],
                                "info.Filename")
        else:
            filename = text_arg(name, a[0], "filename")
        attrs, state, _el, _size, endian = \
            parse_dicom573(name, filename)
        return dicom_pixels573(name, attrs, state, endian,
                               frames)

    def b_dicomdisp(it, a):
        name = "dicomdisp"
        need(name, a, 1)
        filename = text_arg(name, a[0], "filename")
        opts_of(name, a[1:], ["Dictionary",
                              "UseVRHeuristic"])
        attrs, state, elements, size, _endian = \
            parse_dicom573(name, filename)
        lines = [
            f"File: {os.path.abspath(filename)} "
            f"({size} bytes)",
            "File begins with group 0002 metadata at "
            "byte 132.",
            f"Transfer syntax: {state.get('transfer')}.",
            "Location Level     Tag     VR       Size"
            "         Name                             Data",
        ]
        for off, level, g, e, vr, ln, key, shown in \
                elements:
            lines.append(
                f"{off:07d}    {level}   "
                f"({g:04X},{e:04X}) {vr:<2} "
                f"{ln:>10} bytes - {key:<32} {shown}")
        print("\n".join(lines))
        return np.zeros((0, 0))

    def find_in_struct(f, attribute, prefix, out):
        for key, v in f.items():
            loc = f"{prefix}.{key}" if prefix else key
            if key == attribute:
                out.append((loc, v))
            if isinstance(v, StructArray) and \
                    v.shape == (1, 1):
                find_in_struct(v.data[0][0], attribute,
                               loc, out)

    def info_fields(name, v):
        f = fields_of(v)
        if f is not None:
            return f
        filename = text_arg(name, v, "info یا filename")
        info, _a, _s, _e = dicom_info573(name, filename)
        return fields_of(info)

    def b_dicomfind(it, a):
        name = "dicomfind"
        need(name, a, 2, 2)
        f = info_fields(name, a[0])
        attribute = text_arg(name, a[1], "attribute")
        found = []
        find_in_struct(f, attribute, "", found)
        return TableArray(
            ["Location", "Value"],
            [CellArray([[loc] for loc, _v in found]),
             CellArray([[v] for _loc, v in found])])

    def set_at_location(f, location, value):
        parts = location.split(".")
        cur = f
        for part in parts[:-1]:
            nxt = cur.get(part)
            if not (isinstance(nxt, StructArray)
                    and nxt.shape == (1, 1)):
                return False
            cur = nxt.data[0][0]
        if parts[-1] not in cur:
            return False
        cur[parts[-1]] = value
        return True

    def b_dicomupdate(it, a):
        name = "dicomupdate"
        need(name, a, 2, 3)
        f = info_fields(name, a[0])
        new_f = _copy.deepcopy(f)
        if len(a) == 2 and isinstance(a[1], TableArray):
            table = a[1]
            if "Location" not in table.names or \
                    "Value" not in table.names:
                err(name, "attributeInfo جدول Location و "
                    "Value باشد")
            loc_col = table.cols[
                table.names.index("Location")]
            val_col = table.cols[
                table.names.index("Value")]
            for i in range(table.height):
                loc = loc_col.data[i][0]
                val = val_col.data[i][0]
                if not set_at_location(new_f, loc, val):
                    err(name, f"مکان '{loc}' در info نیست")
        elif len(a) == 3:
            attribute = text_arg(name, a[1], "attribute")
            found = []
            find_in_struct(new_f, attribute, "", found)
            if not found:
                err(name, f"ویژگی '{attribute}' در info نیست")
            for loc, _v in found:
                set_at_location(new_f, loc, a[2])
        else:
            err(name, "dicomupdate(info,attributeInfo) یا "
                "(info,attribute,value)")
        return struct_of(list(new_f.items()))

    # ---------- dicomContours (D4) ----------
    def seq_items(f, key):
        v = f.get(key) if f else None
        sf = fields_of(v) if v is not None else None
        if sf is None:
            return []
        items = []
        for k in sorted(sf, key=lambda x: int(
                x.split("_")[1]) if x.startswith("Item_")
                and x.split("_")[1].isdigit() else 0):
            if k.startswith("Item_"):
                items.append(fields_of(sf[k]) or {})
        return items

    def scalar_field(f, key, default=0.0):
        v = f.get(key) if f else None
        if v is None:
            return default
        if isinstance(v, np.ndarray):
            return float(v.ravel()[0]) if v.size \
                else default
        try:
            return float(v)
        except (TypeError, ValueError):
            return default

    def contours_table(rois):
        # rois: list of dicts Number/Name/ContourData
        # (list of Nx3)/GeometricType (list of str)/Color
        return TableArray(
            ["Number", "Name", "ContourData",
             "GeometricType", "Color"],
            [col([r["Number"] for r in rois])
             if rois else np.zeros((0, 1)),
             CellArray([[r["Name"]] for r in rois]),
             CellArray([[CellArray(
                 [[c] for c in r["ContourData"]])]
                 for r in rois]),
             CellArray([[CellArray(
                 [[g] for g in r["GeometricType"]])]
                 for r in rois]),
             CellArray([[col(r["Color"])]
                        for r in rois])])

    def contours_object(rois, info_f=None):
        return struct_of([
            (CLS, "dicomContours"),
            ("ROIs", contours_table(rois)),
            ("Info573", struct_of(list(info_f.items()))
             if info_f else np.zeros((0, 0))),
        ])

    def rois_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "dicomContours":
            err(name, "ورودی dicomContours باشد")
        table = f["ROIs"]
        rois = []
        for i in range(table.height):
            number = float(table.cols[0][i, 0])
            roi_name = table.cols[1].data[i][0]
            cd_cell = table.cols[2].data[i][0]
            contours = [row_ for row_ in
                        (cd_cell.data[j][0] for j in
                         range(cd_cell.shape[0]))] \
                if isinstance(cd_cell, CellArray) else []
            gt_cell = table.cols[3].data[i][0]
            gtypes = [gt_cell.data[j][0] for j in
                      range(gt_cell.shape[0])] \
                if isinstance(gt_cell, CellArray) else []
            color = np.asarray(
                table.cols[4].data[i][0],
                dtype=float).ravel()
            rois.append({"Number": number,
                         "Name": roi_name,
                         "ContourData": contours,
                         "GeometricType": gtypes,
                         "Color": color})
        info_f = fields_of(f.get("Info573")) \
            if isinstance(f.get("Info573"),
                          StructArray) else None
        return rois, info_f

    def b_dicom_contours(it, a):
        name = "dicomContours"
        need(name, a, 1, 1)
        f = info_fields(name, a[0])
        roi_seq = seq_items(f, "StructureSetROISequence")
        contour_seq = seq_items(f, "ROIContourSequence")
        if not roi_seq and not contour_seq:
            err(name, "info توالی StructureSetROISequence "
                "یا ROIContourSequence ندارد")
        by_number = {}
        for item in contour_seq:
            num = scalar_field(item, "ReferencedROINumber")
            contours = []
            gtypes = []
            for citem in seq_items(item, "ContourSequence"):
                data = citem.get("ContourData")
                pts = np.asarray(data, dtype=float) \
                    .ravel() if data is not None \
                    else np.zeros(0)
                contours.append(
                    pts.reshape(-1, 3) if pts.size
                    else np.zeros((0, 3)))
                gtypes.append(str(citem.get(
                    "ContourGeometricType", "")))
            color = item.get("ROIDisplayColor")
            color = np.asarray(color, dtype=float).ravel() \
                if color is not None else np.zeros(3)
            by_number[num] = (contours, gtypes, color)
        rois = []
        if roi_seq:
            for item in roi_seq:
                num = scalar_field(item, "ROINumber")
                contours, gtypes, color = by_number.get(
                    num, ([], [], np.zeros(3)))
                if color.size != 3:
                    c2 = item.get("ROIDisplayColor")
                    color = np.asarray(
                        c2, dtype=float).ravel() \
                        if c2 is not None else np.zeros(3)
                rois.append({
                    "Number": num,
                    "Name": str(item.get("ROIName", "")),
                    "ContourData": contours,
                    "GeometricType": gtypes,
                    "Color": color if color.size == 3
                    else np.zeros(3)})
        else:
            for num, (contours, gtypes, color) in \
                    sorted(by_number.items()):
                rois.append({
                    "Number": num, "Name": "",
                    "ContourData": contours,
                    "GeometricType": gtypes,
                    "Color": color if color.size == 3
                    else np.zeros(3)})
        return contours_object(rois, f)

    def b_plot_contour(it, a):
        name = "plotContour"
        need(name, a, 1, 3)
        rois, _info = rois_of(name, a[0])
        numbers = [r["Number"] for r in rois]
        if len(a) >= 2 and text_of(a[1]) is None and \
                fields_of(a[1]) is None:
            numbers = [float(x) for x in
                       vec_of(name, a[1], "number")]
            for n in numbers:
                if n not in [r["Number"] for r in rois]:
                    err(name, f"ROI شمارهٔ {n:g} نیست")
        # headless: no figure is drawn (pinned in D4);
        # the handle records what would be plotted
        return struct_of([
            ("Type", "hggroup"),
            ("ROINumbers", row(numbers)),
            ("NumContours", np.array([[float(sum(
                len(r["ContourData"]) for r in rois
                if r["Number"] in numbers))]])),
        ])

    def b_add_contour(it, a):
        name = "addContour"
        need(name, a, 4, 6)
        rois, info_f = rois_of(name, a[0])
        number = scalar_of(name, a[1], "number")
        if number in [r["Number"] for r in rois]:
            err(name, f"ROI شمارهٔ {number:g} از پیش هست")
        roi_name = text_arg(name, a[2], "name")
        contours = []
        if isinstance(a[3], CellArray):
            for item in a[3].flat_column_major():
                pts = arr_nd(name, item, "contours")
                if pts.ndim != 2 or pts.shape[1] != 3:
                    err(name, "هر کانتور ماتریس N-by-3 باشد")
                contours.append(pts)
        else:
            pts = arr_nd(name, a[3], "contours")
            if pts.ndim != 2 or pts.shape[1] != 3:
                err(name, "contours سلول ماتریس‌های "
                    "N-by-3 باشد")
            contours = [pts]
        gtypes = ["CLOSED_PLANAR"] * len(contours)
        color = np.zeros(3)
        if len(a) >= 5:
            g = text_list(name, a[4], "geometricType")
            gtypes = g if len(g) == len(contours) \
                else g * len(contours)
        if len(a) >= 6:
            color = vec_of(name, a[5], "color", 3)
        rois.append({"Number": number, "Name": roi_name,
                     "ContourData": contours,
                     "GeometricType": gtypes,
                     "Color": color})
        rois.sort(key=lambda r: r["Number"])
        return contours_object(rois, info_f)

    def b_delete_contour(it, a):
        name = "deleteContour"
        need(name, a, 2, 2)
        rois, info_f = rois_of(name, a[0])
        numbers = [float(x) for x in
                   vec_of(name, a[1], "number")]
        kept = [r for r in rois
                if r["Number"] not in numbers]
        if len(kept) == len(rois):
            err(name, "ROI خواسته‌شده نیست")
        return contours_object(kept, info_f)

    def b_convert_to_info(it, a):
        name = "convertToInfo"
        need(name, a, 1, 1)
        rois, info_f = rois_of(name, a[0])
        out = _copy.deepcopy(info_f) if info_f else {}
        roi_items = []
        contour_items = []
        for r in rois:
            roi_items.append(struct_of([
                ("ROINumber",
                 np.array([[r["Number"]]])),
                ("ROIName", r["Name"]),
            ]))
            c_items = []
            for pts, gt in zip(r["ContourData"],
                               r["GeometricType"]):
                c_items.append(struct_of([
                    ("ContourGeometricType", gt),
                    ("NumberOfContourPoints",
                     np.array([[float(len(pts))]])),
                    ("ContourData",
                     row(np.asarray(pts,
                                    dtype=float).ravel())),
                ]))
            contour_items.append(struct_of([
                ("ReferencedROINumber",
                 np.array([[r["Number"]]])),
                ("ROIDisplayColor", row(r["Color"])),
                ("ContourSequence", struct_of(
                    [(f"Item_{i + 1}", item)
                     for i, item in enumerate(c_items)])),
            ]))
        out["StructureSetROISequence"] = struct_of(
            [(f"Item_{i + 1}", item)
             for i, item in enumerate(roi_items)])
        out["ROIContourSequence"] = struct_of(
            [(f"Item_{i + 1}", item)
             for i, item in enumerate(contour_items)])
        return struct_of(list(out.items()))

    def b_create_mask(it, a):
        name = "createMask"
        need(name, a, 3, 3)
        rois, _info = rois_of(name, a[0])
        number = scalar_of(name, a[1], "number")
        roi = next((r for r in rois
                    if r["Number"] == number), None)
        if roi is None:
            err(name, f"ROI شمارهٔ {number:g} نیست")
        ref = a[2]
        rf = fields_of(ref)
        if rf is not None and rf.get(CLS) == \
                "medicalref3d":
            _f, A = rf, np.asarray(rf["Affine570"],
                                   dtype=float)
            vs = np.asarray(rf["VolumeSize"],
                            dtype=float).ravel()
            shape = tuple(int(x) for x in vs)
            # patient -> intrinsic (x, y, z), 1-based
            Ainv = np.linalg.inv(A)
            def to_index(pts):
                intr = (Ainv[:3, :3] @ pts.T).T \
                    + Ainv[:3, 3]
                return intr[:, 1], intr[:, 0], intr[:, 2]
        elif rf is not None and "ImageSize" in rf:
            vs = np.asarray(rf["ImageSize"],
                            dtype=float).ravel()
            shape = tuple(int(x) for x in vs)
            xl = np.asarray(rf["XWorldLimits"],
                            dtype=float).ravel()
            yl = np.asarray(rf["YWorldLimits"],
                            dtype=float).ravel()
            zl = np.asarray(rf["ZWorldLimits"],
                            dtype=float).ravel()
            def to_index(pts):
                col_i = 1 + (pts[:, 0] - xl[0]) / \
                    max(xl[1] - xl[0], 1e-300) \
                    * shape[1]
                row_i = 1 + (pts[:, 1] - yl[0]) / \
                    max(yl[1] - yl[0], 1e-300) \
                    * shape[0]
                sl_i = 1 + (pts[:, 2] - zl[0]) / \
                    max(zl[1] - zl[0], 1e-300) \
                    * shape[2]
                return row_i, col_i, sl_i
        else:
            err(name, "referenceInfo از نوع imref3d یا "
                "medicalref3d باشد")
        mask = np.zeros(shape, dtype=bool)
        yy, xx = np.mgrid[1:shape[0] + 1, 1:shape[1] + 1]
        for pts in roi["ContourData"]:
            if len(pts) < 3:
                continue
            r_i, c_i, s_i = to_index(
                np.asarray(pts, dtype=float))
            k = int(round(float(np.median(s_i)))) - 1
            if k < 0 or k >= shape[2]:
                continue
            # even-odd point-in-polygon on the slice grid
            inside = np.zeros(xx.shape, dtype=bool)
            n = len(pts)
            for i in range(n):
                x1, y1 = c_i[i], r_i[i]
                x2, y2 = c_i[(i + 1) % n], \
                    r_i[(i + 1) % n]
                if y1 == y2:
                    continue
                cond = ((y1 > yy) != (y2 > yy)) & \
                    (xx < (x2 - x1) * (yy - y1)
                     / (y2 - y1) + x1)
                inside ^= cond
            mask[:, :, k] |= inside
        return mask

    # ---------- dicomCollection datetime (D6) ----------
    def dicom_datetime(date_txt, time_txt):
        date_txt = str(date_txt or "").strip()
        time_txt = str(time_txt or "").strip()
        digits = "".join(ch for ch in date_txt
                         if ch.isdigit())
        if len(digits) < 8:
            return float("nan")
        try:
            year, month, day = (int(digits[0:4]),
                                int(digits[4:6]),
                                int(digits[6:8]))
            tdigits = "".join(ch for ch in time_txt
                              if ch.isdigit())
            hour = int(tdigits[0:2]) if len(tdigits) >= 2 \
                else 0
            minute = int(tdigits[2:4]) \
                if len(tdigits) >= 4 else 0
            second = int(tdigits[4:6]) \
                if len(tdigits) >= 6 else 0
            micro = 0
            if "." in time_txt:
                frac = time_txt.split(".", 1)[1]
                frac = "".join(ch for ch in frac
                               if ch.isdigit())
                micro = int((frac + "000000")[:6]) \
                    if frac else 0
            when = _dt.datetime(year, month, day, hour,
                                minute, second, micro)
        except ValueError:
            return float("nan")
        return datenum_of(when)

    def b_dicom_collection573(it, a):
        name = "dicomCollection"
        table = ORIG["dicomCollection"](it, a)
        if not isinstance(table, TableArray):
            return table
        names = list(table.names)
        cols = list(table.cols)
        file_idx = names.index("Filenames")
        study_vals = []
        series_vals = []
        for i in range(table.height):
            cell = cols[file_idx].data[i][0]
            first = cell.data[0][0] \
                if isinstance(cell, StringArray) \
                and cell.data else None
            study = float("nan")
            series = float("nan")
            if first:
                try:
                    attrs, _s, _e, _sz, _en = \
                        parse_dicom573(name, first)
                    study = dicom_datetime(
                        attrs.get("StudyDate", ""),
                        attrs.get("StudyTime", ""))
                    series = dicom_datetime(
                        attrs.get("SeriesDate", ""),
                        attrs.get("SeriesTime", ""))
                except EvalError:
                    pass
            study_vals.append([study])
            series_vals.append(
                [DateTimeArray([[series]])]
                if not math.isnan(series)
                else [np.zeros((0, 0))])
        cols[names.index("StudyDateTime")] = \
            DateTimeArray(study_vals)
        cols[names.index("SeriesDateTime")] = \
            CellArray(series_vals)
        rownames = [f"s{i + 1}"
                    for i in range(table.height)]
        return TableArray(names, cols, rownames=rownames)

    # ---------- medicalVolume formats (D2) ----------
    def is_nrrd_path(path):
        low = path.lower()
        if low.endswith((".nrrd", ".nhdr", ".nrrd.gz",
                         ".nhdr.gz")):
            return True
        try:
            with open(path, "rb") as fh:
                return fh.read(4) == b"NRRD"
        except OSError:
            return False

    def is_interfile_path(path):
        low = path.lower()
        if low.endswith(".hdr"):
            try:
                with open(path, "r", errors="replace") as fh:
                    head = fh.read(4096).lower()
                return "!interfile" in head or \
                    "number of dimensions" in head
            except OSError:
                return False
        if low.endswith((".img", ".i33", ".ima")):
            hdr = os.path.splitext(path)[0] + ".hdr"
            return os.path.exists(hdr) and \
                is_interfile_path(hdr)
        return False

    def b_medical_volume573(it, a):
        name = "medicalVolume"
        _it[0] = it
        need(name, a, 1)
        src = text_of(a[0])
        if src is not None and os.path.isfile(src):
            if is_nrrd_path(src):
                return nrrd_volume(name, src)
            if is_interfile_path(src):
                return interfile_volume(name, src)
            low = src.lower()
            if low.endswith((".nii", ".nii.gz", ".hdr",
                             ".img")):
                hdr = nifti2_header(name, read_bytes(name, src))
                if hdr is not None:
                    if low.endswith(".hdr"):
                        img_path = os.path.splitext(src)[0] \
                            + ".img"
                        dt = NIFTI_TYPES.get(
                            hdr["datatype"])
                        if dt is None:
                            err(name, "datatype ناشناختهٔ "
                                "NIfTI-2")
                        data = np.frombuffer(
                            read_bytes(name, img_path),
                            dtype=np.dtype(dt[0])
                            .newbyteorder(hdr["endian"]))
                        voxels = data[:int(np.prod(
                            hdr["shape"]))].reshape(
                            hdr["shape"], order="F")
                    else:
                        voxels, hdr = read_nifti2(name, src)
                    voxels = np.asarray(voxels)
                    if voxels.ndim == 2:
                        voxels = voxels[:, :, None]
                    elif voxels.ndim > 3:
                        voxels = voxels[:, :, :, 0]
                    A = nifti_affine(hdr)
                    return volume_struct(
                        voxels, A, "RAS+",
                        modality="unknown",
                        spatial_units="mm")
        vol = ORIG["medicalVolume"](it, a)
        return enrich_volume(vol)

    # ---------- medicalImage / viewers (D2) ----------
    def image_object(pixels, spacing, modality,
                     window_center, window_width, units,
                     frame_time):
        pixels = np.asarray(pixels)
        if pixels.ndim == 2:
            pixels = pixels[:, :, None]
            num_frames = 1
        elif pixels.ndim == 3:
            num_frames = pixels.shape[2]
        elif pixels.ndim == 4:
            num_frames = pixels.shape[2]
        else:
            err("medicalImage", "ابعاد پیکسل نادرست است")
        return struct_of([
            (CLS, "medicalImage"),
            ("Pixels", pixels),
            ("Colormap", np.zeros((0, 0))),
            ("SpatialUnits", units),
            ("FrameTime", frame_time),
            ("NumFrames",
             np.array([[float(num_frames)]])),
            ("PixelSpacing", row(spacing)),
            ("Modality", modality),
            ("WindowCenter", window_center),
            ("WindowWidth", window_width),
        ])

    def b_medical_image(it, a):
        name = "medicalImage"
        _it[0] = it
        need(name, a, 1, 1)
        filename = text_arg(name, a[0], "filename")
        if not os.path.isfile(filename):
            err(name, f"پرونده '{filename}' نیست")
        if is_nrrd_path(filename):
            vol = nrrd_volume(name, filename)
            f = fields_of(vol)
            spacing = np.asarray(f["VoxelSpacing"],
                                 dtype=float).ravel()[:2]
            return image_object(
                f["Voxels"], spacing, f["Modality"],
                f.get("WindowCenters", np.zeros((0, 0))),
                f.get("WindowWidths", np.zeros((0, 0))),
                f["SpatialUnits"], np.zeros((0, 0)))
        if is_interfile_path(filename):
            vol = interfile_volume(name, filename)
            f = fields_of(vol)
            spacing = np.asarray(f["VoxelSpacing"],
                                 dtype=float).ravel()[:2]
            return image_object(
                f["Voxels"], spacing, f["Modality"],
                f.get("WindowCenters", np.zeros((0, 0))),
                f.get("WindowWidths", np.zeros((0, 0))),
                f["SpatialUnits"], np.zeros((0, 0)))
        low = filename.lower()
        if low.endswith((".nii", ".nii.gz")):
            if nifti2_header(name, read_bytes(name, filename)) \
                    is not None:
                voxels, hdr = read_nifti2(name, filename)
                spacing = hdr["pixdim"][:2]
            else:
                info = ORIG["niftiinfo"](it, [filename])
                voxels = ORIG["niftiread"](it, [filename])
                spacing = np.asarray(
                    fields_of(info)["PixelDimensions"],
                    dtype=float).ravel()[:2]
            return image_object(
                np.asarray(voxels), spacing, "unknown",
                np.zeros((0, 0)), np.zeros((0, 0)), "mm",
                np.zeros((0, 0)))
        # DICOM
        attrs, state, _el, _size, endian = \
            parse_dicom573(name, filename)
        pixels = dicom_pixels573(name, attrs, state,
                                 endian)
        spacing = attrs.get("PixelSpacing")
        spacing = np.asarray(spacing, dtype=float).ravel() \
            if spacing is not None else np.array([1.0, 1.0])
        if spacing.size < 2:
            spacing = np.array([spacing[0], spacing[0]]) \
                if spacing.size == 1 else np.ones(2)
        wc = attrs.get("WindowCenter")
        ww = attrs.get("WindowWidth")
        frame_time = attrs.get("FrameTime")
        return image_object(
            pixels, spacing[:2],
            str(attrs.get("Modality", "unknown")),
            row(np.asarray(wc, dtype=float).ravel())
            if wc is not None else np.zeros((0, 0)),
            row(np.asarray(ww, dtype=float).ravel())
            if ww is not None else np.zeros((0, 0)),
            "mm" if "PixelSpacing" in attrs else "unknown",
            np.array([[float(np.atleast_1d(frame_time)[0])]])
            if frame_time is not None
            else np.zeros((0, 0)))

    def b_extract_frame(it, a):
        name = "extractFrame"
        need(name, a, 2, 2)
        f = fields_of(a[0])
        if f is None or f.get(CLS) != "medicalImage":
            err(name, "ورودی medicalImage باشد")
        pixels = np.asarray(f["Pixels"])
        num = pixels.shape[2] if pixels.ndim >= 3 else 1
        k = int_of(name, a[1], "frame")
        if k < 1 or k > num:
            err(name, f"قاب {k} بیرون از ۱ تا {num} است")
        if pixels.ndim == 4:
            return pixels[:, :, k - 1, :]
        return pixels[:, :, k - 1]

    _VOLSHOW_OPTS = ["Colormap", "Alphamap",
                     "RenderingStyle", "OverlayData",
                     "OverlayAlpha", "OverlayAlphamap",
                     "Transformation", "SpatialUnits",
                     "DisplayRange", "Parent",
                     "BackgroundColor"]

    def volume_viewer(name, data, overlay, opts,
                      transformation, units):
        if "Colormap" in opts:
            cmap = arr_nd(name, opts["Colormap"],
                          "Colormap")
            if cmap.ndim != 2 or cmap.shape[1] != 3 or \
                    cmap.min() < 0 or cmap.max() > 1:
                err(name, "Colormap ماتریس N-by-3 در "
                    "بازهٔ [0,1] باشد")
            opts["Colormap"] = cmap
        if "Alphamap" in opts:
            am = vec_of(name, opts["Alphamap"], "Alphamap")
            if am.min() < 0 or am.max() > 1:
                err(name, "Alphamap در بازهٔ [0,1] باشد")
            opts["Alphamap"] = col(am)
        if "OverlayAlpha" in opts:
            oa = scalar_of(name, opts["OverlayAlpha"],
                           "OverlayAlpha")
            if oa < 0 or oa > 1:
                err(name, "OverlayAlpha در بازهٔ [0,1] باشد")
            opts["OverlayAlpha"] = np.array([[oa]])
        if "OverlayData" in opts:
            overlay = np.asarray(opts.pop("OverlayData"))
            if overlay.shape != np.asarray(data).shape:
                err(name, "OverlayData هم‌اندازهٔ حجم باشد")
        pairs = [
            (CLS, "Volume"),
            ("Data", np.asarray(data)),
            ("OverlayData", overlay if overlay is not None
             else np.zeros((0, 0))),
            ("Colormap", opts.pop(
                "Colormap", np.zeros((0, 0)))),
            ("Alphamap", opts.pop(
                "Alphamap", np.zeros((0, 0)))),
            ("RenderingStyle", str(opts.pop(
                "RenderingStyle", "VolumeRendering"))),
            ("Transformation", opts.pop(
                "Transformation", transformation)),
            ("SpatialUnits", str(opts.pop(
                "SpatialUnits", units))),
        ]
        for key in sorted(opts):
            pairs.append((key, opts[key]))
        return struct_of(pairs)

    def b_volshow(it, a):
        name = "volshow"
        need(name, a, 1)
        f = fields_of(a[0])
        rest = list(a[1:])
        if f is not None and f.get(CLS) == "medicalVolume":
            data = np.asarray(f["Voxels"])
            A = np.asarray(f["Affine570"], dtype=float)
            transformation = struct_of([
                ("T", A.T.copy()),
                ("PatientCoordinateSystem",
                 f["PatientCoordinateSystem"]),
            ])
            units = f["SpatialUnits"]
        else:
            data = arr_nd(name, a[0], "V")
            if data.ndim != 3:
                err(name, "V حجم سه‌بعدی باشد")
            transformation = np.zeros((0, 0))
            units = "unknown"
        if rest and fields_of(rest[0]) is not None and \
                text_of(rest[0]) is None:
            # configuration struct or viewer: merge fields
            cfg = fields_of(rest[0])
            merged = []
            for k, v in cfg.items():
                if k in _VOLSHOW_OPTS:
                    merged += [k, v]
            rest = merged + rest[1:]
        opts = opts_of(name, rest, _VOLSHOW_OPTS)
        # headless: the object stores data and options;
        # interactive rendering is pinned (D2)
        return volume_viewer(name, data, None, opts,
                             transformation, units)

    def b_labelvolshow(it, a):
        name = "labelvolshow"
        need(name, a, 1)
        labels = arr_nd(name, a[0], "L")
        if labels.ndim != 3:
            err(name, "L حجم برچسب سه‌بعدی باشد")
        rest = list(a[1:])
        data = labels
        if rest and text_of(rest[0]) is None:
            data = arr_nd(name, rest[0], "V")
            if data.shape != labels.shape:
                err(name, "V و L هم‌اندازه باشند")
            rest = rest[1:]
        opts = opts_of(name, rest, _VOLSHOW_OPTS)
        return volume_viewer(name, data, labels, opts,
                             np.zeros((0, 0)), "unknown")

    def b_medical_labeler(it, a):
        name = "medicalImageLabeler"
        need(name, a, 0, 1)
        session = ""
        if a:
            t = text_of(a[0])
            if t is not None:
                session = t
            elif fields_of(a[0]) is None:
                err(name, "ورودی مسیر نشست یا شیء "
                    "groundTruth باشد")
        # headless: the interactive app is pinned (D2)
        return struct_of([
            (CLS, "medicalImageLabeler"),
            ("SessionPath", session),
        ])

    # ---------- activecontour edge (D3) ----------
    def gaussian_blur(img, sigma):
        radius = max(1, int(math.ceil(3 * sigma)))
        x = np.arange(-radius, radius + 1)
        kernel = np.exp(-x ** 2 / (2 * sigma ** 2))
        kernel /= kernel.sum()
        out = img.astype(float)
        for axis in range(out.ndim):
            pad = [(0, 0)] * out.ndim
            pad[axis] = (radius, radius)
            padded = np.pad(out, pad, mode="edge")
            moved = np.moveaxis(padded, axis, 0)
            conv = np.zeros(
                (moved.shape[0] - 2 * radius,)
                + moved.shape[1:])
            for i, w in enumerate(kernel):
                conv += w * moved[i:i + conv.shape[0]]
            out = np.moveaxis(conv, 0, axis)
        return out

    def signed_distance(mask):
        try:
            from scipy import ndimage
            inside = ndimage.distance_transform_edt(mask)
            outside = ndimage.distance_transform_edt(
                ~mask)
            return inside - outside
        except ImportError:
            return np.where(mask, 1.0, -1.0)

    def edge_activecontour(name, img, mask, n, smooth,
                           bias):
        # geodesic active contour: speed g*(smooth*kappa
        # - bias) with advection grad(g).grad(phi); the
        # advection term is what stops the contour on
        # the edge instead of leaking past it (step 570
        # lacked it and overshot the planted square)
        blurred = gaussian_blur(img, 1.0)
        grads = np.gradient(blurred)
        gmag = np.sqrt(sum(g ** 2 for g in grads))
        peak = gmag.max()
        if peak <= 0:
            return mask.copy()
        g = np.exp(-(gmag / (0.3 * peak)) ** 2)
        grad_g = np.gradient(g)
        phi = signed_distance(mask)
        for step in range(n):
            grad_phi = np.gradient(phi)
            norm = np.sqrt(sum(gr ** 2 for gr in grad_phi))
            norm = np.maximum(norm, 1e-10)
            kappa = sum(np.gradient(
                grad_phi[i] / norm, axis=i)
                for i in range(phi.ndim))
            speed = g * (smooth * kappa - bias)
            advection = sum(grad_g[i] * grad_phi[i]
                            for i in range(phi.ndim))
            phi = phi + 0.5 * (speed * norm + advection)
            if (step + 1) % 20 == 0:
                phi = signed_distance(phi > 0)
        return phi > 0

    def b_activecontour573(it, a):
        name = "activecontour"
        need(name, a, 2)
        rest = list(a[2:])
        n = 100
        method = "chan-vese"
        positional = []
        while rest and text_of(rest[0]) is None and \
                len(positional) < 1:
            positional.append(rest.pop(0))
        if positional:
            n = int_of(name, positional[0], "n")
            if n < 0:
                err(name, "n نامنفی باشد")
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).lower() in (
                    "chan-vese", "edge"):
            method = text_of(rest.pop(0)).lower()
        if method != "edge":
            return ORIG["activecontour"](it, a)
        opts = opts_of(name, rest,
                       ["SmoothFactor", "ContractionBias"])
        smooth = scalar_of(name, opts["SmoothFactor"],
                           "SmoothFactor") \
            if "SmoothFactor" in opts else 1.0
        bias = scalar_of(name, opts["ContractionBias"],
                         "ContractionBias") \
            if "ContractionBias" in opts else 0.3
        if smooth < 0:
            err(name, "SmoothFactor نامنفی باشد")
        img = np.asarray(a[0], dtype=float)
        mask = np.asarray(a[1])
        if img.ndim == 3 and mask.ndim == 2:
            err(name, "تصویر رنگی فقط با روش Chan-Vese")
        if img.shape != mask.shape:
            err(name, "ماسک و تصویر هم‌اندازه باشند")
        return edge_activecontour(
            name, img, mask.astype(bool), n, smooth, bias)

    # ---------- superpixels3 (D7) ----------
    def b_superpixels3(it, a):
        name = "superpixels3"
        need(name, a, 2)
        vol = arr_nd(name, a[0], "A")
        if vol.ndim != 3:
            err(name, "A حجم سه‌بعدی باشد")
        n_want = int_of(name, a[1], "N")
        if n_want < 1:
            err(name, "N مثبت باشد")
        opts = opts_of(name, a[2:],
                       ["Compactness", "Method",
                        "NumIterations"])
        method = str(opts.get("Method", "slic0")).lower()
        if method not in ("slic", "slic0"):
            err(name, "Method یا 'slic0' یا 'slic' باشد")
        compact = scalar_of(name, opts["Compactness"],
                            "Compactness") \
            if "Compactness" in opts else \
            (0.001 if method == "slic0" else 0.05)
        if compact <= 0:
            err(name, "Compactness مثبت باشد")
        iterations = int_of(name, opts["NumIterations"],
                            "NumIterations") \
            if "NumIterations" in opts else 10
        if iterations < 1:
            err(name, "NumIterations مثبت باشد")
        shape = vol.shape
        lo, hi = float(vol.min()), float(vol.max())
        img = (vol - lo) / (hi - lo) if hi > lo \
            else np.zeros_like(vol)
        total = int(np.prod(shape))
        spacing = (total / n_want) ** (1.0 / 3.0)
        ideal = [s / spacing for s in shape]
        counts = None
        best_score = None
        for c0 in range(max(1, int(ideal[0]) - 1),
                        int(ideal[0]) + 3):
            for c1 in range(max(1, int(ideal[1]) - 1),
                            int(ideal[1]) + 3):
                for c2 in range(max(1, int(ideal[2]) - 1),
                                int(ideal[2]) + 3):
                    prod = c0 * c1 * c2
                    score = abs(math.log(prod / n_want)) \
                        + 0.1 * sum(
                            abs(math.log(c / i))
                            for c, i in zip(
                                (c0, c1, c2), ideal))
                    if best_score is None or \
                            score < best_score:
                        best_score = score
                        counts = [c0, c1, c2]
        axes = [np.linspace(0, s - 1, c + 2)[1:-1]
                if c > 1 else np.array([(s - 1) / 2.0])
                for s, c in zip(shape, counts)]
        centres = np.array(
            np.meshgrid(*axes, indexing="ij")
            ).reshape(3, -1).T
        centre_val = np.array([
            img[tuple(int(round(x)) for x in c)]
            for c in centres])
        coords = np.array(
            np.indices(shape)).reshape(3, -1).T.astype(float)
        flat = img.ravel()
        labels = np.zeros(total, dtype=int)
        for _step in range(iterations):
            # assignment in blocks to bound memory
            best = np.full(total, np.inf)
            for ci in range(len(centres)):
                d_spatial = np.sqrt(
                    ((coords - centres[ci]) ** 2).sum(1))
                d_colour = np.abs(flat - centre_val[ci])
                dist = np.sqrt(
                    d_colour ** 2
                    + (compact * d_spatial / spacing) ** 2)
                take = dist < best
                best[take] = dist[take]
                labels[take] = ci
            for ci in range(len(centres)):
                member = labels == ci
                if member.any():
                    centres[ci] = coords[member].mean(0)
                    centre_val[ci] = flat[member].mean()
            if method == "slic0":
                # adaptive compactness from the largest
                # colour distance seen (SLIC0 idea)
                d_colour = np.abs(
                    flat - centre_val[labels])
                peak = float(d_colour.max())
                if peak > 0:
                    compact = max(compact, peak)
        lab = labels.reshape(shape)
        # enforce connectivity: split disconnected parts,
        # merge tiny fragments into the largest neighbour
        try:
            from scipy import ndimage
            structure = np.zeros((3, 3, 3), dtype=int)
            structure[1, 1, :] = 1
            structure[1, :, 1] = 1
            structure[:, 1, 1] = 1
            connected = np.zeros_like(lab)
            next_id = 0
            for ci in range(len(centres)):
                comp, ncomp = ndimage.label(
                    lab == ci, structure=structure)
                for k in range(1, ncomp + 1):
                    next_id += 1
                    connected[comp == k] = next_id
            lab = connected
            sizes = np.bincount(lab.ravel())
            threshold = max(1, total // (n_want * 4))
            for region in range(1, len(sizes)):
                if sizes[region] == 0 or \
                        sizes[region] >= threshold:
                    continue
                dilated = ndimage.binary_dilation(
                    lab == region, structure=structure)
                neighbours = lab[dilated
                                 & (lab != region)]
                if neighbours.size:
                    values, counts_n = np.unique(
                        neighbours, return_counts=True)
                    lab[lab == region] = values[
                        int(np.argmax(counts_n))]
        except ImportError:
            lab = lab + 1
        _uniq, inverse = np.unique(lab, return_inverse=True)
        out = (inverse.reshape(shape) + 1).astype(float)
        return multi_out(it, [out, np.array(
            [[float(out.max())]])])

    # ---------- edge3 (D7) ----------
    def b_edge3(it, a):
        name = "edge3"
        need(name, a, 1)
        vol = arr_nd(name, a[0], "V")
        if vol.ndim != 3:
            err(name, "V حجم سه‌بعدی باشد")
        rest = list(a[1:])
        method = "approxcanny"
        if rest and text_of(rest[0]) is not None:
            method = text_of(rest.pop(0)).lower()
        if method not in ("approxcanny", "canny", "sobel"):
            err(name, "روش 'approxcanny' یا 'Sobel' باشد")
        thresh = None
        if rest and text_of(rest[0]) is None:
            thresh = vec_of(name, rest.pop(0), "thresh")
        sigma = np.ones(3)
        thinning = True
        for arg in rest:
            t = text_of(arg)
            if t is not None:
                if t.lower() == "nothinning":
                    thinning = False
                elif t.lower() == "thinning":
                    thinning = True
                else:
                    err(name, f"گزینهٔ '{t}' شناخته نیست")
            else:
                s = vec_of(name, arg, "sigma")
                sigma = np.repeat(s, 3) if s.size == 1 \
                    else s
                if sigma.size != 3 or (sigma <= 0).any():
                    err(name, "sigma اسکالر یا ۱-by-۳ مثبت باشد")
        if thresh is None:
            high = 0.1
            low = 0.4 * high
        elif thresh.size == 1:
            high = float(thresh[0])
            low = 0.4 * high
        elif thresh.size == 2:
            low, high = float(thresh[0]), float(thresh[1])
        else:
            err(name, "thresh اسکالر یا [low high] باشد")
        if not (0 <= low <= high):
            err(name, "آستانه‌ها نامعتبر است")
        lo_v, hi_v = float(vol.min()), float(vol.max())
        img = (vol - lo_v) / (hi_v - lo_v) if hi_v > lo_v \
            else np.zeros_like(vol)
        if method == "sobel":
            smooth_kernel = np.array([1.0, 2.0, 1.0]) / 4
            deriv_kernel = np.array([-1.0, 0.0, 1.0]) / 2
            grads = []
            for axis in range(3):
                g = img
                for other in range(3):
                    kernel = deriv_kernel if other == axis \
                        else smooth_kernel
                    pad = [(0, 0)] * 3
                    pad[other] = (1, 1)
                    padded = np.pad(g, pad, mode="edge")
                    moved = np.moveaxis(padded, other, 0)
                    conv = sum(kernel[i] * moved[i:i + g.shape[other]]
                               for i in range(3))
                    g = np.moveaxis(conv, 0, other)
                grads.append(g)
        else:
            blurred = img
            for axis in range(3):
                if sigma[axis] > 0:
                    radius = max(1, int(math.ceil(
                        3 * sigma[axis])))
                    x = np.arange(-radius, radius + 1)
                    kernel = np.exp(
                        -x ** 2 / (2 * sigma[axis] ** 2))
                    kernel /= kernel.sum()
                    pad = [(0, 0)] * 3
                    pad[axis] = (radius, radius)
                    padded = np.pad(blurred, pad,
                                    mode="edge")
                    moved = np.moveaxis(padded, axis, 0)
                    conv = np.zeros(
                        (moved.shape[0] - 2 * radius,)
                        + moved.shape[1:])
                    for i, w in enumerate(kernel):
                        conv += w * moved[i:i + conv.shape[0]]
                    blurred = np.moveaxis(conv, 0, axis)
            grads = list(np.gradient(blurred))
        mag = np.sqrt(sum(g ** 2 for g in grads))
        peak = mag.max()
        if peak <= 0:
            return np.zeros(vol.shape, dtype=bool)
        mag = mag / peak
        if thinning:
            # nonmaximum suppression along the dominant
            # gradient direction (26-neighbourhood)
            direction = np.stack(
                [np.round(g / np.maximum(
                    np.sqrt(sum(x ** 2 for x in grads)),
                    1e-300)).astype(int) for g in grads])
            padded = np.pad(mag, 1, mode="edge")
            keep = np.ones(mag.shape, dtype=bool)
            centre = np.indices(mag.shape)
            for sign in (1, -1):
                idx = tuple(
                    centre[d] + 1 + sign * direction[d]
                    for d in range(3))
                keep &= mag >= padded[idx]
            mag = np.where(keep, mag, 0.0)
        strong = mag >= high
        weak = mag >= low
        try:
            from scipy import ndimage
            comp, ncomp = ndimage.label(
                weak, structure=np.ones((3, 3, 3)))
            if ncomp:
                good = np.unique(comp[strong])
                good = good[good > 0]
                return np.isin(comp, good)
            return strong
        except ImportError:
            return strong

    # ---------- regionprops3 (D7) ----------
    _RP_SHAPE = ["Volume", "Centroid", "BoundingBox",
                 "SubarrayIdx", "Image", "EquivDiameter",
                 "Extent", "VoxelIdxList", "VoxelList",
                 "PrincipalAxisLength", "Orientation",
                 "EigenVectors", "EigenValues",
                 "ConvexHull", "ConvexImage",
                 "ConvexVolume", "Solidity", "SurfaceArea"]
    _RP_VALUE = ["MaxIntensity", "MeanIntensity",
                 "MinIntensity", "VoxelValues",
                 "WeightedCentroid"]

    def regionprops_rows(name, shape, regions, gray):
        # regions: list of (rows, cols, slices) 0-based
        rows_out = []
        nrows, ncols, _ns = shape
        for rr, cc, ss in regions:
            if rr.size == 0:
                rows_out.append(None)
                continue
            pts = np.stack([cc + 1, rr + 1, ss + 1],
                           axis=1).astype(float)  # x,y,z
            volume = float(len(pts))
            centroid = pts.mean(0)
            mins = pts.min(0)
            maxs = pts.max(0)
            widths = maxs - mins + 1
            bbox = np.concatenate([mins - 0.5, widths])
            equiv = (6 * volume / math.pi) ** (1.0 / 3.0)
            extent = volume / float(np.prod(widths))
            centred = pts - centroid
            cov = centred.T @ centred / volume \
                + np.eye(3) / 12.0
            evals, evecs = np.linalg.eigh(cov)
            order = np.argsort(-evals, kind="stable")
            evals = np.maximum(evals[order], 0)
            evecs = evecs[:, order]
            for j in range(3):
                k = int(np.argmax(np.abs(evecs[:, j])))
                if evecs[k, j] < 0:
                    evecs[:, j] = -evecs[:, j]
            if np.linalg.det(evecs) < 0:
                evecs[:, 2] = -evecs[:, 2]
            axis_len = 2 * np.sqrt(5 * evals)
            # Euler angles of the eigenvector frame
            sy = math.hypot(evecs[0, 0], evecs[1, 0])
            if sy > 1e-12:
                ang = np.array([
                    math.atan2(evecs[2, 1], evecs[2, 2]),
                    math.atan2(-evecs[2, 0], sy),
                    math.atan2(evecs[1, 0], evecs[0, 0])])
            else:
                ang = np.array([
                    math.atan2(-evecs[1, 2], evecs[1, 1]),
                    math.atan2(-evecs[2, 0], sy), 0.0])
            orientation = np.degrees(ang)
            # convex hull / image / volume
            try:
                from scipy.spatial import ConvexHull, \
                    Delaunay
                if len(np.unique(pts, axis=0)) >= 4:
                    hull = ConvexHull(pts)
                    hull_pts = pts[np.unique(hull.vertices)]
                    tri = Delaunay(pts)
                    grid_r, grid_c, grid_s = np.mgrid[
                        int(rr.min()):int(rr.max()) + 1,
                        int(cc.min()):int(cc.max()) + 1,
                        int(ss.min()):int(ss.max()) + 1]
                    grid_pts = np.stack(
                        [grid_c.ravel() + 1,
                         grid_r.ravel() + 1,
                         grid_s.ravel() + 1],
                        axis=1).astype(float)
                    inside = tri.find_simplex(grid_pts) >= 0
                    convex_image = inside.reshape(
                        grid_r.shape)
                else:
                    raise ValueError("degenerate")
            except Exception:
                hull_pts = np.unique(pts, axis=0)
                convex_image = np.zeros(
                    tuple(int(w) for w in
                          [widths[1], widths[0],
                           widths[2]]), dtype=bool)
                convex_image[rr - rr.min(),
                             cc - cc.min(),
                             ss - ss.min()] = True
            convex_volume = float(convex_image.sum())
            # face-count surface area; MATLAB uses a
            # Crofton estimator, exact value pinned (D7)
            occ = np.zeros(
                tuple(int(w) + 2 for w in
                      [widths[1], widths[0], widths[2]]),
                dtype=bool)
            occ[rr - rr.min() + 1, cc - cc.min() + 1,
                ss - ss.min() + 1] = True
            faces = 0
            for axis in range(3):
                faces += int(np.abs(np.diff(
                    occ.astype(int), axis=axis)).sum())
            image = np.zeros(
                tuple(int(w) for w in
                      [widths[1], widths[0], widths[2]]),
                dtype=bool)
            image[rr - rr.min(), cc - cc.min(),
                  ss - ss.min()] = True
            linear = rr + cc * nrows + ss * nrows * ncols + 1
            record = {
                "Volume": volume,
                "Centroid": centroid,
                "BoundingBox": bbox,
                "SubarrayIdx": CellArray([[
                    row(np.arange(rr.min(), rr.max() + 1)
                        + 1),
                    row(np.arange(cc.min(), cc.max() + 1)
                        + 1),
                    row(np.arange(ss.min(), ss.max() + 1)
                        + 1)]]),
                "Image": image,
                "EquivDiameter": equiv,
                "Extent": extent,
                "VoxelIdxList": col(np.sort(linear)),
                "VoxelList": pts,
                "PrincipalAxisLength": axis_len,
                "Orientation": orientation,
                "EigenVectors": evecs,
                "EigenValues": col(evals),
                "ConvexHull": hull_pts,
                "ConvexImage": convex_image,
                "ConvexVolume": convex_volume,
                "Solidity": volume / convex_volume
                if convex_volume else 0.0,
                "SurfaceArea": float(faces),
            }
            if gray is not None:
                values = np.asarray(gray)[rr, cc, ss] \
                    .astype(float)
                record["MaxIntensity"] = float(values.max())
                record["MeanIntensity"] = \
                    float(values.mean())
                record["MinIntensity"] = float(values.min())
                record["VoxelValues"] = col(values)
                total_w = values.sum()
                record["WeightedCentroid"] = \
                    (pts * values[:, None]).sum(0) / total_w \
                    if total_w != 0 else centroid
            rows_out.append(record)
        return rows_out

    def b_regionprops3(it, a):
        name = "regionprops3"
        need(name, a, 1)
        rest = list(a[1:])
        gray = None
        if rest and text_of(rest[0]) is None and \
                not isinstance(rest[0], CellArray):
            gray = arr_nd(name, rest.pop(0), "V")
        props = []
        for arg in rest:
            props += text_list(name, arg, "properties")
        f = fields_of(a[0])
        regions = []
        shape = None
        if f is not None and "PixelIdxList" in f:
            shape = tuple(int(x) for x in np.asarray(
                f["ImageSize"], dtype=float).ravel())
            pixel_lists = f["PixelIdxList"]
            items = pixel_lists.flat_column_major() \
                if isinstance(pixel_lists, CellArray) \
                else [pixel_lists]
            for item in items:
                linear = np.asarray(item, dtype=float) \
                    .ravel().astype(int) - 1
                rr = linear % shape[0]
                cc = (linear // shape[0]) % shape[1]
                ss = linear // (shape[0] * shape[1])
                regions.append((rr, cc, ss))
        else:
            arr = arr_nd(name, a[0], "BW")
            if arr.ndim != 3:
                err(name, "ورودی حجم سه‌بعدی باشد")
            shape = arr.shape
            if set(np.unique(arr)).issubset({0.0, 1.0}):
                try:
                    from scipy import ndimage
                    comp, ncomp = ndimage.label(
                        arr > 0,
                        structure=np.ones((3, 3, 3)))
                except ImportError:
                    err(name, "scipy برای برچسب‌گذاری لازم است")
                found = []
                for k in range(1, ncomp + 1):
                    rr, cc, ss = np.nonzero(comp == k)
                    linear = rr + cc * shape[0] \
                        + ss * shape[0] * shape[1]
                    found.append((int(linear.min()),
                                  (rr, cc, ss)))
                found.sort(key=lambda t: t[0])
                regions = [r for _k, r in found]
            else:
                labels = np.floor(arr)
                top = int(labels.max()) if labels.size else 0
                for k in range(1, top + 1):
                    regions.append(np.nonzero(labels == k))
        if gray is not None and gray.shape != shape:
            err(name, "V هم‌اندازهٔ حجم باشد")
        if not props or [p.lower() for p in props] == \
                ["basic"]:
            wanted = ["Volume", "Centroid", "BoundingBox"]
        elif [p.lower() for p in props] == ["all"]:
            wanted = list(_RP_SHAPE)
            if gray is not None:
                wanted += _RP_VALUE
        else:
            wanted = []
            known = {p.lower(): p
                     for p in _RP_SHAPE + _RP_VALUE}
            for p in props:
                if p.lower() not in known:
                    err(name, f"ویژگی '{p}' شناخته نیست")
                canon = known[p.lower()]
                if canon in _RP_VALUE and gray is None:
                    err(name, f"ویژگی '{p}' حجم خاکستری "
                        "می‌خواهد")
                wanted.append(canon)
        records = regionprops_rows(name, shape, regions,
                                   gray)
        multi = {"Centroid": 3, "BoundingBox": 6,
                 "PrincipalAxisLength": 3,
                 "Orientation": 3, "WeightedCentroid": 3}
        cells = {"SubarrayIdx", "Image", "VoxelIdxList",
                 "VoxelList", "EigenVectors",
                 "EigenValues", "ConvexHull",
                 "ConvexImage", "VoxelValues"}
        cols = []
        for prop in wanted:
            if prop in multi:
                data = np.full((len(records), multi[prop]),
                               np.nan)
                for i, rec in enumerate(records):
                    if rec is not None:
                        data[i] = rec[prop]
                cols.append(data)
            elif prop in cells:
                cols.append(CellArray([
                    [rec[prop] if rec is not None
                     else np.zeros((0, 0))]
                    for rec in records]))
            else:
                cols.append(col([
                    rec[prop] if rec is not None else 0.0
                    for rec in records]) if records
                    else np.zeros((0, 1)))
        return TableArray(wanted, cols)

    # ---------- grabcut (D7) ----------
    def maxflow_cut(n_nodes, edges, source, sink):
        # Dinic; edges (u, v, capacity) undirected cut
        graph = [[] for _ in range(n_nodes)]

        def add_edge(u, v, cap):
            graph[u].append([v, cap, len(graph[v])])
            graph[v].append([u, 0.0, len(graph[u]) - 1])

        for u, v, cap in edges:
            add_edge(u, v, cap)
            add_edge(v, u, cap)
        while True:
            level = [-1] * n_nodes
            level[source] = 0
            queue = [source]
            for u in queue:
                for v, cap, _rev in graph[u]:
                    if cap > 1e-12 and level[v] < 0:
                        level[v] = level[u] + 1
                        queue.append(v)
            if level[sink] < 0:
                break
            it_index = [0] * n_nodes

            def dfs(u, flow):
                if u == sink:
                    return flow
                while it_index[u] < len(graph[u]):
                    edge = graph[u][it_index[u]]
                    v, cap, rev = edge
                    if cap > 1e-12 and \
                            level[v] == level[u] + 1:
                        pushed = dfs(v, min(flow, cap))
                        if pushed > 1e-12:
                            edge[1] -= pushed
                            graph[v][rev][1] += pushed
                            return pushed
                    it_index[u] += 1
                return 0.0

            while dfs(source, float("inf")) > 1e-12:
                pass
        seen = [False] * n_nodes
        stack = [source]
        seen[source] = True
        while stack:
            u = stack.pop()
            for v, cap, _rev in graph[u]:
                if cap > 1e-12 and not seen[v]:
                    seen[v] = True
                    stack.append(v)
        return seen

    def b_grabcut(it, a):
        name = "grabcut"
        need(name, a, 3)
        img = np.asarray(a[0], dtype=float)
        labels = arr_nd(name, a[1], "L")
        roi = np.asarray(a[2]).astype(bool)
        if img.ndim == 3 and labels.ndim == 2 and \
                img.shape[:2] == labels.shape:
            spatial = labels.shape
            feat = img.reshape(-1, img.shape[2])
        elif img.ndim in (2, 3) and \
                img.shape == labels.shape:
            spatial = labels.shape
            feat = img.reshape(-1, 1)
        else:
            err(name, "A و L و ROI هم‌اندازه باشند")
        if roi.shape != spatial:
            err(name, "ROI هم‌اندازهٔ L باشد")
        rest = list(a[3:])
        fore_mask = np.zeros(spatial, dtype=bool)
        back_mask = np.zeros(spatial, dtype=bool)
        positional = []
        while rest and text_of(rest[0]) is None and \
                len(positional) < 2:
            positional.append(rest.pop(0))
        if positional:
            first = np.asarray(positional[0])
            if first.shape == spatial:
                fore_mask = first.astype(bool)
                if len(positional) == 2:
                    back_mask = np.asarray(
                        positional[1]).astype(bool)
            else:
                fore_idx = np.asarray(
                    positional[0], dtype=float).ravel() \
                    .astype(int) - 1
                fore_mask.ravel(order="F")[fore_idx] = True
                if len(positional) == 2:
                    back_idx = np.asarray(
                        positional[1], dtype=float).ravel() \
                        .astype(int) - 1
                    back_mask.ravel(order="F")[back_idx] = True
        opts = opts_of(name, rest, ["Connectivity"])
        ndim = len(spatial)
        connectivity = int_of(
            name, opts["Connectivity"], "Connectivity") \
            if "Connectivity" in opts else \
            (8 if ndim == 2 else 26)
        if connectivity not in (4, 8, 6, 18, 26):
            err(name, "Connectivity نامعتبر است")
        uniq, inverse = np.unique(
            labels, return_inverse=True)
        node_of = inverse.reshape(spatial)
        n_nodes = len(uniq)
        counts = np.bincount(node_of.ravel(),
                             minlength=n_nodes).astype(float)
        node_feat = np.zeros((n_nodes, feat.shape[1]))
        for d in range(feat.shape[1]):
            node_feat[:, d] = np.bincount(
                node_of.ravel(), weights=feat[:, d],
                minlength=n_nodes) / np.maximum(counts, 1)
        # adjacency with boundary lengths
        offsets = []
        for delta in np.ndindex(*([3] * ndim)):
            delta = tuple(d - 1 for d in delta)
            if all(d == 0 for d in delta):
                continue
            manhattan = sum(abs(d) for d in delta)
            if ndim == 2 and connectivity == 4 and \
                    manhattan != 1:
                continue
            if ndim == 3 and connectivity == 6 and \
                    manhattan != 1:
                continue
            if ndim == 3 and connectivity == 18 and \
                    manhattan > 2:
                continue
            if delta > tuple(-d for d in delta):
                offsets.append(delta)
        boundary = {}
        for delta in offsets:
            src = [slice(max(0, -d), spatial[i]
                         - max(0, d))
                   for i, d in enumerate(delta)]
            dst = [slice(max(0, d), spatial[i]
                         - max(0, -d))
                   for i, d in enumerate(delta)]
            u = node_of[tuple(src)].ravel()
            v = node_of[tuple(dst)].ravel()
            diff = u != v
            for uu, vv in zip(u[diff], v[diff]):
                key = (min(uu, vv), max(uu, vv))
                boundary[key] = boundary.get(key, 0) + 1
        roi_frac = np.bincount(
            node_of.ravel(), weights=roi.ravel(),
            minlength=n_nodes) / np.maximum(counts, 1)
        fore_frac = np.bincount(
            node_of.ravel(), weights=fore_mask.ravel(),
            minlength=n_nodes) / np.maximum(counts, 1)
        back_frac = np.bincount(
            node_of.ravel(), weights=back_mask.ravel(),
            minlength=n_nodes) / np.maximum(counts, 1)
        hard_fore = fore_frac > 0
        hard_back = (back_frac > 0) | (roi_frac == 0)
        hard_back &= ~hard_fore
        is_fore = (roi_frac > 0.5) | hard_fore
        is_fore &= ~hard_back
        if not is_fore.any() or is_fore.all():
            err(name, "ROI پیش‌زمینه و پس‌زمینه هر دو "
                "داشته باشد")
        # contrast scale from neighbouring feature gaps
        gaps = [float(np.sum((node_feat[u]
                               - node_feat[v]) ** 2))
                for u, v in boundary]
        sigma2 = float(np.mean(gaps)) if gaps else 1.0
        sigma2 = max(sigma2, 1e-12)
        lam = 50.0
        for _round in range(10):
            def model(mask_nodes):
                w = counts[mask_nodes]
                x = node_feat[mask_nodes]
                mean = (x * w[:, None]).sum(0) / w.sum()
                centred = x - mean
                cov = (centred * w[:, None]).T @ centred \
                    / w.sum() + np.eye(x.shape[1]) * 1e-6
                return mean, cov

            def unary(mask_nodes):
                mean, cov = model(mask_nodes)
                inv = np.linalg.inv(cov)
                sign, logdet = np.linalg.slogdet(cov)
                centred = node_feat - mean
                maha = np.einsum(
                    "ij,jk,ik->i", centred, inv, centred)
                return 0.5 * (maha + logdet)

            d_fore = unary(is_fore)
            d_back = unary(~is_fore)
            scale = np.sqrt(counts)
            source, sink = n_nodes, n_nodes + 1
            edges = []
            big = 1e9
            for i in range(n_nodes):
                # source side = foreground
                edges.append((source, i,
                              float(d_back[i] * scale[i])
                              if not hard_back[i] else 0.0))
                edges.append((i, sink,
                              float(d_fore[i] * scale[i])
                              if not hard_fore[i] else 0.0))
                if hard_fore[i]:
                    edges.append((source, i, big))
                if hard_back[i]:
                    edges.append((i, sink, big))
            for (u, v), length in boundary.items():
                gap = float(np.sum(
                    (node_feat[u] - node_feat[v]) ** 2))
                weight = lam * length * math.exp(
                    -gap / (2 * sigma2))
                edges.append((u, v, weight))
            seen = maxflow_cut(n_nodes + 2, edges,
                               source, sink)
            new_fore = np.array(seen[:n_nodes])
            new_fore |= hard_fore
            new_fore &= ~hard_back
            if np.array_equal(new_fore, is_fore):
                is_fore = new_fore
                break
            is_fore = new_fore
            if not is_fore.any() or is_fore.all():
                break
        return is_fore[node_of]

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        note = "\nگام ۵۷۳: " + note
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

    reg("updateOrientation", b_update_orientation,
        "medVolOut = updateOrientation(medVol,direction)\n"
        "medVolOut = updateOrientation(medVol,"
        "orientationCode)\n"
        "جهت‌گیری حجم پزشکی را به coronal یا sagittal یا "
        "transverse می‌برد یا کد سه‌جهتهٔ کالبدی می‌گیرد؛ "
        "جای واکسل‌ها در فضای بیمار ثابت می‌ماند.\n"
        "مثال: f=[tempname '.nii']; "
        "niftiwrite(ones(2,3,4),f); mv=medicalVolume(f); "
        "mv2=updateOrientation(mv,'coronal'); "
        "s=size(mv2.Voxels); delete(f)", (-1, 1))
    reg("medicalImage", b_medical_image,
        "medImg = medicalImage(filename)\n"
        "تصویر پزشکی دوبعدی یا چندقابی را از DICOM یا "
        "NIfTI یا NRRD یا Interfile می‌خواند؛ میدان‌ها "
        "Pixels و PixelSpacing و Modality و NumFrames.\n"
        "مثال: f=[tempname '.dcm']; "
        "dicomwrite(uint8(ones(4,5)*7),f); "
        "mi=medicalImage(f); s=mi.NumFrames; delete(f)",
        (-1, 1))
    reg("extractFrame", b_extract_frame,
        "frame = extractFrame(medImg,frameNumber)\n"
        "قاب خواسته‌شدهٔ تصویر پزشکی را بیرون می‌کشد.\n"
        "مثال: f=[tempname '.dcm']; "
        "dicomwrite(uint8(ones(4,5)*7),f); "
        "mi=medicalImage(f); fr=extractFrame(mi,1); "
        "s=sum(fr(:)); delete(f)", (-1, 1))
    reg("volshow", b_volshow,
        "vol = volshow(V)\n"
        "vol = volshow(medVol,'OverlayData',labels)\n"
        "شیء نمایش حجم؛ در این پیاده‌سازی بی‌سر داده و "
        "گزینه‌ها را نگه می‌دارد و رسم تعاملی در پین D2 "
        "است.\n"
        "مثال: v=volshow(ones(3,3,3)); s=class(v)",
        (-1, 1))
    reg("labelvolshow", b_labelvolshow,
        "vol = labelvolshow(L,V)\n"
        "نمایش برچسب روی حجم؛ در MATLAB کنونی حذف شده و "
        "جایش volshow با OverlayData است؛ این‌جا برای "
        "سازگاری قدیمی است و بی‌سر اجرا می‌شود.\n"
        "مثال: v=labelvolshow(ones(3,3,3),ones(3,3,3)); "
        "s=sum(v.OverlayData(:))", (-1, 1))
    reg("medicalImageLabeler", b_medical_labeler,
        "medicalImageLabeler\n"
        "medicalImageLabeler(sessionPath)\n"
        "برنامهٔ برچسب‌گذاری تصویر پزشکی؛ در این "
        "پیاده‌سازی بی‌سر شیء نشست را برمی‌گرداند و "
        "رابط گرافیکی در پین D2 است.\n"
        "مثال: app=medicalImageLabeler; s=class(app)",
        (0, 1))
    reg("dicomContours", b_dicom_contours,
        "contour = dicomContours(info)\n"
        "کانتورهای RT را از info دایکام بیرون می‌کشد؛ "
        "میدان ROIs جدول Number و Name و ContourData و "
        "GeometricType و Color است.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',1,"
        "'ROIName','GTV'))); c=dicomContours(info); "
        "s=height(c.ROIs)", (-1, 1))
    reg("plotContour", b_plot_contour,
        "h = plotContour(contour)\n"
        "h = plotContour(contour,number)\n"
        "کانتور ROI را رسم می‌کند؛ بی‌سر، دستهٔ ثبت "
        "برمی‌گرداند و رسم واقعی در پین D4 است.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',1,"
        "'ROIName','GTV'))); c=dicomContours(info); "
        "h=plotContour(c,1); s=h.ROINumbers", (-1, 1))
    reg("addContour", b_add_contour,
        "contourOut = addContour(contour,number,name,"
        "contours)\n"
        "ROI تازه با کانتورهای N-by-3 به شیء کانتور "
        "می‌افزاید.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',1,"
        "'ROIName','GTV'))); c=dicomContours(info); "
        "c=addContour(c,2,'CTV',{[0 0 0;1 0 0;1 1 0]}); "
        "s=height(c.ROIs)", (-1, 1))
    reg("deleteContour", b_delete_contour,
        "contourOut = deleteContour(contour,number)\n"
        "ROI شمارهٔ خواسته‌شده را از شیء کانتور "
        "برمی‌دارد.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',1,"
        "'ROIName','GTV'))); c=dicomContours(info); "
        "c=deleteContour(c,1); s=height(c.ROIs)", (-1, 1))
    reg("convertToInfo", b_convert_to_info,
        "info = convertToInfo(contour)\n"
        "شیء کانتور را به info دایکام با توالی‌های "
        "StructureSetROISequence و ROIContourSequence "
        "برمی‌گرداند.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',1,"
        "'ROIName','GTV'))); c=dicomContours(info); "
        "info2=convertToInfo(c); "
        "s=info2.StructureSetROISequence.Item_1.ROINumber",
        (-1, 1))
    reg("createMask", b_create_mask,
        "mask = createMask(contour,number,referenceInfo)\n"
        "از کانتور ROI روی مرجع imref3d یا medicalref3d "
        "ماسک منطقی سه‌بعدی می‌سازد.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',1,"
        "'ROIName','GTV'))); c=dicomContours(info); "
        "c=addContour(c,2,'CTV',{[1 1 1;4 1 1;4 4 1;"
        "1 4 1]}); R=imref3d([5 5 3]); "
        "m=createMask(c,2,R); s=sum(m(:))", (-1, 1))
    reg("dicomfind", b_dicomfind,
        "attributeInfo = dicomfind(info,attribute)\n"
        "همهٔ رخدادهای ویژگی را در info، توالی‌های "
        "تودرتو هم، با مکان نقطه‌ای پیدا می‌کند؛ جدول "
        "Location و Value برمی‌گرداند.\n"
        "مثال: info=struct('StructureSetROISequence',"
        "struct('Item_1',struct('ROINumber',7))); "
        "t=dicomfind(info,'ROINumber'); s=height(t)",
        (-1, 1))
    reg("dicomupdate", b_dicomupdate,
        "infoOut = dicomupdate(info,attribute,value)\n"
        "infoOut = dicomupdate(info,attributeInfo)\n"
        "مقدار ویژگی را در همهٔ مکان‌هایش، یا بر پایهٔ "
        "جدول Location و Value، به‌روز می‌کند.\n"
        "مثال: info=struct('ROINumber',1); "
        "info2=dicomupdate(info,'ROINumber',4); "
        "s=info2.ROINumber", (-1, 1))
    reg("dicomdisp", b_dicomdisp,
        "dicomdisp(filename)\n"
        "ساختار پروندهٔ دایکام را با مکان و برچسب و VR "
        "و اندازه و نام و داده چاپ می‌کند.\n"
        "مثال: f=[tempname '.dcm']; "
        "dicomwrite(uint8(ones(2,2)),f); dicomdisp(f); "
        "s=1; delete(f)", (-1, 1))
    reg("superpixels3", b_superpixels3,
        "[L,NumLabels] = superpixels3(A,N)\n"
        "ابرپیکسل سه‌بعدی SLIC؛ گزینه‌ها Compactness و "
        "Method ('slic0' پیش‌فرض یا 'slic') و "
        "NumIterations.\n"
        "مثال: A=zeros(6,6,6); A(1:3,:,:)=1; "
        "[L,n]=superpixels3(A,8); s=n", (-1, 2))
    reg("edge3", b_edge3,
        "BW = edge3(V,'approxcanny',thresh)\n"
        "BW = edge3(V,'Sobel',thresh)\n"
        "لبهٔ سه‌بعدی؛ thresh اسکالر آستانهٔ بالا و "
        "آستانهٔ پایین ۰٫۴ آن است.\n"
        "مثال: V=zeros(7,7,7); V(3:5,3:5,3:5)=1; "
        "BW=edge3(V,'approxcanny',0.2); s=sum(BW(:))",
        (-1, 1))
    reg("regionprops3", b_regionprops3,
        "stats = regionprops3(BW)\n"
        "stats = regionprops3(BW,V,'all')\n"
        "ویژگی ناحیه‌های سه‌بعدی؛ پیش‌فرض Volume و "
        "Centroid و BoundingBox.\n"
        "مثال: BW=false(9,9,3); BW(4:6,4:6,1:3)=true; "
        "st=regionprops3(BW); s=st.Volume(1)", (-1, 1))
    reg("grabcut", b_grabcut,
        "BW = grabcut(A,L,ROI)\n"
        "BW = grabcut(A,L,ROI,foreind,backind)\n"
        "جداسازی پیش‌زمینه با برش گراف روی ناحیه‌های "
        "برچسب L؛ ROI ناحیهٔ آغازین پیش‌زمینه است.\n"
        "مثال: A=zeros(10,10); A(4:7,4:7)=1; "
        "L=ones(10,10); L(4:7,4:7)=2; "
        "ROI=false(10,10); ROI(3:8,3:8)=true; "
        "BW=grabcut(A,L,ROI); s=sum(BW(:))", (-1, 1))

    override("class", class573,
             "شیءهای پزشکی گام ۵۷۰ نام کلاس خود را "
             "برمی‌گردانند.")
    override("isa", isa573,
             "isa برای شیءهای پزشکی گام ۵۷۰ کار می‌کند.")
    override("isobject", isobject573,
             "شیءهای پزشکی گام ۵۷۰ شیء شمرده می‌شوند.")
    override("fieldnames", fieldnames573,
             "میدان‌های درونی شیء پزشکی پنهان است.")
    override("properties", properties573,
             "ویژگی‌های شیء پزشکی فهرست می‌شود.")
    override("methods", methods573,
             "روش‌های شیء پزشکی فهرست می‌شود.")
    override("disp", disp573,
             "نمایش شیء پزشکی میدان‌های عمومی آن است.")
    override("length", length573,
             "طول شیء پزشکی یک است.")
    override("isempty", isempty573,
             "شیء پزشکی تهی نیست.")
    override("size", size573,
             "اندازهٔ شیء پزشکی [1 1] است.")
    override("medicalVolume", b_medical_volume573,
             "NRRD و Interfile و NIfTI-2 هم خوانده "
             "می‌شود و DataDimensionMeaning و "
             "PlaneMapping از آفین برمی‌آید.")
    override("extractSlice", make_slice_override(
        "extractSlice", "slice"),
             "برش حجم بازجهت‌یافته هم درست بریده می‌شود.")
    override("sliceLimits", make_slice_override(
        "sliceLimits", "limits"),
             "حدود برش حجم بازجهت‌یافته هم درست است.")
    override("sliceCorners", make_slice_override(
        "sliceCorners", "corners"),
             "گوشه‌های برش حجم بازجهت‌یافته هم درست است.")
    override("activecontour", b_activecontour573,
             "روش edge کانتور فعال ژئودزیک با جملهٔ "
             "همرفتی و پیش‌فرض‌های مستند SmoothFactor "
             "برابر ۱ و ContractionBias برابر ۰٫۳ است.")
    override("dicominfo", b_dicominfo573,
             "توالی‌های تودرتو با طول معین و نامعین و "
             "فرهنگ گسترده‌تر خوانده می‌شود.")
    override("dicomread", b_dicomread573,
             "پیکسل کپسوله‌شدهٔ RLE و JPEG پایه و نحو "
             "انتقال فشرده (deflated) خوانده می‌شود؛ "
             "JPEG2000 و JPEG-LS در پین D4 است.")
    override("dicomlookup", b_dicomlookup573,
             "فرهنگ گسترده‌تر، از جمله برچسب‌های RT.")
    override("dicomCollection", b_dicom_collection573,
             "StudyDateTime از نوع datetime و "
             "SeriesDateTime سلول datetime و نام سطرها "
             "s1 و s2 است.")
    override("niftiwrite", b_niftiwrite573,
             "گزینهٔ Version با مقدار 'NIfTI2' سربرگ "
             "۵۴۰ بایتی واقعی می‌نویسد.")
    override("niftiread", b_niftiread573,
             "پروندهٔ NIfTI-2 هم خوانده می‌شود.")
    override("niftiinfo", b_niftiinfo573,
             "پروندهٔ NIfTI-2 هم شناخته می‌شود.")
    return S
