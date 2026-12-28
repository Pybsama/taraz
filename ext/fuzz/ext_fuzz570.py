"""گام ۵۷۰ — هستهٔ Medical Imaging Toolbox (لاین ۲).

خانواده در تراز غایب بود: medicalVolume و medicalref3d و
extractSlice و sliceLimits و sliceCorners و
intrinsicToWorldMapping و oneSliceIntrinsicToWorldMapping و
dicomread و dicominfo و dicomwrite و dicomCollection و
dicomreadVolume و dicomlookup و dicomuid و dicomanon و
dicomdict و niftiinfo و niftiread و niftiwrite و
analyze75info و analyze75read و imsegkmeans و imsegkmeans3
و grayconnected و activecontour و imsegfmm و imseggeodesic
و gradientweight هیچ‌یک builtin نبودند (۴٬۴۴۸ نام در آغاز
لاین؛ intrinsicToWorld و worldToIntrinsic و affinetform3d و
imref3d و graydiffweight پیش‌تر بودند و دست نخوردند).
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
medicalVolume از DICOM و NIfTI و NRRD می‌خواند و Voxels و
VolumeGeometry و SpatialUnits و Orientation و VoxelSpacing
و NormalVector و NumCoronalSlices و NumSagittalSlices و
NumTransverseSlices و PlaneMapping و Modality و
WindowCenters و WindowWidths دارد و مثالش VoxelSpacing
برابر [0.7285 0.7285 2.5] و NormalVector برابر [0 0 1] و
PlaneMapping برابر ["sagittal" "coronal" "transverse"] است؛
medicalref3d با (volumeSize,tform) و
(volumeSize,position,pixelSpacing,cosines) و VolumeSize و
Position و VoxelDistances و PatientCoordinateSystem و
PixelSpacing و IsAffine و IsAxesAligned و IsMixed؛
extractSlice(medVol,slice,direction) با direction از
transverse و coronal و sagittal و خروجی برش و position و
spacings؛ sliceLimits با [XLim,YLim,ZLim]؛ sliceCorners با
ماتریس 4x3 گوشه‌ها ساعتگرد از بالا-چپ؛ dicomwrite با
(X,filename) و (X,cmap,filename) و meta_struct و info و
Name-Value و Endian پیش‌فرض ieee-le و VR پیش‌فرض implicit
و مثال CreateMode برابر copy و نوع‌های int8 و int16 و
uint8 و uint16؛ dicomread با filename و info و UseVRHeuristic
پیش‌فرض true و قاب‌ها؛ dicomlookup با مثال
('7FE0','0010') و (40,4) و ('TransferSyntaxUID')؛
dicomanon با keep و update و WritePrivate پیش‌فرض false؛
dicomCollection با IncludeSubfolders و جدول چهارده‌ستونی
StudyDateTime تا Filenames؛ dicomreadVolume حجم چهاربعدی
rows و columns و samples و slices؛ niftiwrite با Combined
و Endian پیش‌فرض little و Version پیش‌فرض NIfTI1 و افزودن
پسوند .nii و جفت .hdr و .img در Combined برابر false؛
niftiinfo و niftiread با filename و info و PixelDimensions؛
analyze75info با ByteOrder از ieee-le و ieee-be و جفت
.hdr و .img؛ imsegkmeans و imsegkmeans3 با NormalizeInput
پیش‌فرض true و NumAttempts پیش‌فرض 3 و MaxIterations
پیش‌فرض 100 و Threshold پیش‌فرض 1e-4 و centers؛
grayconnected با همسایگی ۸تایی و tolerance پیش‌فرض 32
برای صحیح و 0.1 برای شناور و بازهٔ seed±tolerance؛
activecontour با n پیش‌فرض 100 و method پیش‌فرض Chan-Vese
و edge و SmoothFactor و مثال 300 تکرار؛ imsegfmm با
(W,mask,thresh) و (W,C,R,thresh) و (W,C,R,P,thresh) و
thresh در [0,1] و D نرمال‌شده و Inf برای وزن صفر یا NaN و
مثال thresh برابر 0.01 و 0.002؛ imseggeodesic با دو یا سه
scribble و AdaptiveChannelWeighting پیش‌فرض false و [L,P]؛
و gradientweight با sigma و RolloffFactor و WeightCutoff و
مثال sigma برابر 1.5 و RolloffFactor برابر 3 و
WeightCutoff برابر 0.25. شیءها ساختار خانه‌اند با میدان
کلاس درونی MedClass570. ثبت با glob خودکار ext_*.py در
mr.py است؛ mr.py دست نخورده و هیچ نام موجودی override
نمی‌شود. شاهد فازینگ در test_fuzz570.py و گزارش
fuzz570-fa.md است.
"""

import gzip
import heapq
import math
import os
import struct as _struct
import time
import uuid


def register(H):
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
    cat = "تصویربرداری پزشکی"
    CLS = "MedClass570"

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

    # ---------- geometry core ----------
    # Intrinsic point (x, y, z) is 1-based (column, row,
    # slice).  The affine A maps [x y z 1]' to patient
    # coordinates; A[:3, 3] is the centre of voxel (1,1,1).
    def ref_struct(volume_size, A, pcs="LPS+",
                   position=None, pixel_spacing=None):
        vs = np.asarray(volume_size, dtype=float).ravel()
        p = int(vs[2])
        if position is None:
            position = np.array(
                [A[:3, :3] @ [1.0, 1.0, k + 1.0]
                 + A[:3, 3] for k in range(p)])
        if pixel_spacing is None:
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
            ("Position", np.asarray(position, dtype=float)),
            ("VoxelDistances", CellArray(
                [[row_d, col_d, slc_d]])),
            ("PatientCoordinateSystem", pcs),
            ("PixelSpacing",
             np.asarray(pixel_spacing, dtype=float)),
            ("IsAffine", np.array([[1.0]])),
            ("IsAxesAligned",
             np.array([[1.0 if aligned else 0.0]])),
            ("IsMixed", np.array([[0.0]])),
            ("Affine570", np.asarray(A, dtype=float)),
        ])

    def ref_affine(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "medicalref3d":
            err(name, "ورودی medicalref3d باشد")
        return f, np.asarray(f["Affine570"], dtype=float)

    def tform_struct(A):
        A = np.asarray(A, dtype=float)
        return struct_of([
            ("Rotation", A[:3, :3].copy()),
            ("Translation", row(A[:3, 3])),
            ("A", A.copy()),
            ("TformClass", "affinetform3d"),
        ])

    def affine_of_tform(name, v):
        f = fields_of(v)
        if f is not None and "A" in f:
            A = arr_nd(name, f["A"], "tform.A")
            if A.shape != (4, 4):
                err(name, "tform.A ماتریس 4x4 باشد")
            return A
        A = arr_nd(name, v, "tform")
        if A.shape != (4, 4):
            err(name, "tform شیء affinetform3d باشد")
        return A

    def volume_struct(voxels, A, pcs="LPS+", modality="unknown",
                      spatial_units="mm", window_centers=None,
                      window_widths=None):
        V = np.asarray(voxels)
        if V.ndim == 2:
            V = V[:, :, None]
        vs = np.array(V.shape[:3], dtype=float)
        ref = ref_struct(vs, A, pcs)
        spacing = np.array([np.linalg.norm(A[:3, 0]),
                            np.linalg.norm(A[:3, 1]),
                            np.linalg.norm(A[:3, 2])])
        # PlaneMapping: which anatomical plane each array
        # dimension steps through (dim1 rows -> coronal
        # slices, dim2 cols -> sagittal, dim3 -> transverse
        # for the usual transverse acquisition).
        normal = A[:3, 2] / max(spacing[2], 1e-300)
        wc = (np.zeros((0, 1)) if window_centers is None
              else col(window_centers))
        ww = (np.zeros((0, 1)) if window_widths is None
              else col(window_widths))
        return struct_of([
            (CLS, "medicalVolume"),
            ("Voxels", V),
            ("VolumeGeometry", ref),
            ("SpatialUnits", spatial_units),
            ("Orientation", "transverse"),
            ("VoxelSpacing", row(spacing)),
            ("NormalVector", row(normal)),
            ("NumCoronalSlices",
             np.array([[float(V.shape[0])]])),
            ("NumSagittalSlices",
             np.array([[float(V.shape[1])]])),
            ("NumTransverseSlices",
             np.array([[float(V.shape[2])]])),
            ("PlaneMapping", StringArray(
                [["sagittal", "coronal", "transverse"]])),
            ("Modality", modality),
            ("WindowCenters", wc),
            ("WindowWidths", ww),
        ])

    def volume_fields(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "medicalVolume":
            err(name, "ورودی medicalVolume باشد")
        return f

    def b_medicalref3d(it, a):
        name = "medicalref3d"
        # split trailing name-value pairs
        rest = list(a)
        opts = {}
        if len(rest) >= 2 and text_of(rest[-2]) is not None \
                and text_of(rest[-2]).lower() in (
                        "patientcoordinatesystem",):
            opts = opts_of(name, rest[-2:],
                           ["PatientCoordinateSystem"])
            rest = rest[:-2]
        pcs = "LPS+"
        if "PatientCoordinateSystem" in opts:
            pcs = text_arg(name,
                           opts["PatientCoordinateSystem"],
                           "PatientCoordinateSystem",
                           ["LPS+", "RAS+"])
        if len(rest) == 2:
            vs = vec_of(name, rest[0], "volumeSize", 3)
            if np.any(vs < 1) or np.any(vs != np.round(vs)):
                err(name, "volumeSize سه عدد صحیح مثبت باشد")
            A = affine_of_tform(name, rest[1])
            return ref_struct(vs, A, pcs)
        if len(rest) == 4:
            vs = vec_of(name, rest[0], "volumeSize", 3)
            if np.any(vs < 1) or np.any(vs != np.round(vs)):
                err(name, "volumeSize سه عدد صحیح مثبت باشد")
            p = int(vs[2])
            position = arr_nd(name, rest[1], "position")
            if position.shape != (p, 3):
                err(name, "position ماتریس p-by-3 باشد")
            ps = arr_nd(name, rest[2], "pixelSpacing")
            if ps.size == 2:
                ps = np.tile(ps.ravel(), (p, 1))
            elif ps.shape != (p, 2):
                err(name, "pixelSpacing بردار 2تایی یا "
                    "p-by-2 باشد")
            if np.any(ps <= 0):
                err(name, "pixelSpacing مثبت باشد")
            cos = arr_nd(name, rest[3], "cosines")
            if cos.ndim != 3 or cos.shape[:2] != (2, 3) \
                    or cos.shape[2] != p:
                err(name, "cosines آرایهٔ 2-by-3-by-p باشد")
            # cosines(1,:,k): row direction (along columns,
            # +x intrinsic); cosines(2,:,k): column
            # direction (along rows, +y intrinsic).
            col_dir = cos[0, :, 0]
            row_dir = cos[1, :, 0]
            if p > 1:
                slice_vec = np.mean(
                    np.diff(position, axis=0), axis=0)
            else:
                n = np.cross(col_dir, row_dir)
                nn = np.linalg.norm(n)
                slice_vec = n / nn if nn > 0 else \
                    np.array([0.0, 0.0, 1.0])
            A = np.eye(4)
            A[:3, 0] = col_dir * ps[0, 0]
            A[:3, 1] = row_dir * ps[0, 1]
            A[:3, 2] = slice_vec
            A[:3, 3] = position[0] - A[:3, 0] - A[:3, 1] \
                - A[:3, 2]
            return ref_struct(vs, A, pcs, position=position,
                              pixel_spacing=ps)
        err(name, "medicalref3d(volumeSize,tform) یا "
            "(volumeSize,position,pixelSpacing,cosines)")

    def slice_plane(name, f, a):
        need(name, a, 3, 3)
        idx = int_of(name, a[1], "slice", lo=1)
        direction = text_arg(
            name, a[2], "direction",
            ["transverse", "coronal", "sagittal"])
        V = np.asarray(f["Voxels"])
        counts = {"transverse": V.shape[2],
                  "coronal": V.shape[0],
                  "sagittal": V.shape[1]}
        if idx > counts[direction]:
            err(name, "slice بیرون از حجم است")
        _, A = ref_affine(name, f["VolumeGeometry"])
        return V, A, idx, direction

    def slice_array(V, idx, direction):
        if direction == "transverse":
            return np.asarray(V[:, :, idx - 1])
        if direction == "coronal":
            return np.asarray(V[idx - 1, :, :])
        return np.asarray(V[:, idx - 1, :])

    def slice_corners_xyz(V, A, idx, direction):
        # intrinsic (x=col, y=row, z=slice) corners,
        # clockwise from upper-left of the slice plane
        nr, nc, ns = V.shape[:3]
        if direction == "transverse":
            pts = [(1, 1, idx), (nc, 1, idx),
                   (nc, nr, idx), (1, nr, idx)]
        elif direction == "coronal":
            pts = [(1, idx, 1), (nc, idx, 1),
                   (nc, idx, ns), (1, idx, ns)]
        else:
            pts = [(idx, 1, 1), (idx, nr, 1),
                   (idx, nr, ns), (idx, 1, ns)]
        P = np.array(pts, dtype=float)
        return P @ A[:3, :3].T + A[:3, 3]

    def b_extract_slice(it, a):
        name = "extractSlice"
        f = volume_fields(name, a[0]) if a else err(
            name, "medicalVolume می‌خواهد")
        V, A, idx, direction = slice_plane(name, f, a)
        sl = slice_array(V, idx, direction)
        corners = slice_corners_xyz(V, A, idx, direction)
        position = corners[0]
        spacing = np.asarray(f["VoxelSpacing"],
                             dtype=float).ravel()
        if direction == "transverse":
            spacings = spacing[:2]
        elif direction == "coronal":
            spacings = spacing[[0, 2]]
        else:
            spacings = spacing[[1, 2]]
        return multi_out(it, [sl, row(position),
                              row(spacings)])

    def b_slice_limits(it, a):
        name = "sliceLimits"
        f = volume_fields(name, a[0]) if a else err(
            name, "medicalVolume می‌خواهد")
        V, A, idx, direction = slice_plane(name, f, a)
        corners = slice_corners_xyz(V, A, idx, direction)
        # limits cover voxel extents: pad half a voxel
        # step along each intrinsic axis of the plane
        half = 0.5 * (np.abs(A[:3, 0]) + np.abs(A[:3, 1])
                      + np.abs(A[:3, 2]))
        lo = corners.min(axis=0) - half
        hi = corners.max(axis=0) + half
        # the axis normal to the plane keeps centre limits
        return multi_out(it, [row([lo[0], hi[0]]),
                              row([lo[1], hi[1]]),
                              row([lo[2], hi[2]])])

    def b_slice_corners(it, a):
        name = "sliceCorners"
        f = volume_fields(name, a[0]) if a else err(
            name, "medicalVolume می‌خواهد")
        V, A, idx, direction = slice_plane(name, f, a)
        return slice_corners_xyz(V, A, idx, direction)

    def b_intrinsic_mapping(it, a):
        name = "intrinsicToWorldMapping"
        need(name, a, 1, 1)
        v = a[0]
        if cls_of(v) == "medicalVolume":
            v = fields_of(v)["VolumeGeometry"]
        _, A = ref_affine(name, v)
        return tform_struct(A)

    def b_one_slice_mapping(it, a):
        name = "oneSliceIntrinsicToWorldMapping"
        need(name, a, 2, 3)
        v = a[0]
        if cls_of(v) == "medicalVolume":
            v = fields_of(v)["VolumeGeometry"]
        f, A = ref_affine(name, v)
        idx = int_of(name, a[1], "slice", lo=1)
        vs = np.asarray(f["VolumeSize"], dtype=float).ravel()
        if idx > vs[2]:
            err(name, "slice بیرون از حجم است")
        # 2-D intrinsic (x, y) of the slice to patient:
        # A_slice = [colVec rowVec originOfSlice]
        B = np.eye(4)
        B[:3, 0] = A[:3, 0]
        B[:3, 1] = A[:3, 1]
        B[:3, 2] = A[:3, 2]
        B[:3, 3] = A[:3, :3] @ [0.0, 0.0, idx] + A[:3, 3]
        return tform_struct(B)

    # ---------- DICOM ----------
    # (group, element) -> (name, VR); documented subset of
    # the standard data dictionary.
    DICOM_DICT = {
        (0x0002, 0x0000): ("FileMetaInformationGroupLength", "UL"),
        (0x0002, 0x0001): ("FileMetaInformationVersion", "OB"),
        (0x0002, 0x0002): ("MediaStorageSOPClassUID", "UI"),
        (0x0002, 0x0003): ("MediaStorageSOPInstanceUID", "UI"),
        (0x0002, 0x0010): ("TransferSyntaxUID", "UI"),
        (0x0002, 0x0012): ("ImplementationClassUID", "UI"),
        (0x0002, 0x0013): ("ImplementationVersionName", "SH"),
        (0x0008, 0x0005): ("SpecificCharacterSet", "CS"),
        (0x0008, 0x0008): ("ImageType", "CS"),
        (0x0008, 0x0016): ("SOPClassUID", "UI"),
        (0x0008, 0x0018): ("SOPInstanceUID", "UI"),
        (0x0008, 0x0020): ("StudyDate", "DA"),
        (0x0008, 0x0021): ("SeriesDate", "DA"),
        (0x0008, 0x0022): ("AcquisitionDate", "DA"),
        (0x0008, 0x0023): ("ContentDate", "DA"),
        (0x0008, 0x0030): ("StudyTime", "TM"),
        (0x0008, 0x0031): ("SeriesTime", "TM"),
        (0x0008, 0x0050): ("AccessionNumber", "SH"),
        (0x0008, 0x0060): ("Modality", "CS"),
        (0x0008, 0x0070): ("Manufacturer", "LO"),
        (0x0008, 0x0080): ("InstitutionName", "LO"),
        (0x0008, 0x0090): ("ReferringPhysicianName", "PN"),
        (0x0008, 0x1030): ("StudyDescription", "LO"),
        (0x0008, 0x103E): ("SeriesDescription", "LO"),
        (0x0010, 0x0010): ("PatientName", "PN"),
        (0x0010, 0x0020): ("PatientID", "LO"),
        (0x0010, 0x0030): ("PatientBirthDate", "DA"),
        (0x0010, 0x0040): ("PatientSex", "CS"),
        (0x0010, 0x1010): ("PatientAge", "AS"),
        (0x0018, 0x0050): ("SliceThickness", "DS"),
        (0x0018, 0x0088): ("SpacingBetweenSlices", "DS"),
        (0x0020, 0x000D): ("StudyInstanceUID", "UI"),
        (0x0020, 0x000E): ("SeriesInstanceUID", "UI"),
        (0x0020, 0x0010): ("StudyID", "SH"),
        (0x0020, 0x0011): ("SeriesNumber", "IS"),
        (0x0020, 0x0013): ("InstanceNumber", "IS"),
        (0x0020, 0x0032): ("ImagePositionPatient", "DS"),
        (0x0020, 0x0037): ("ImageOrientationPatient", "DS"),
        (0x0028, 0x0002): ("SamplesPerPixel", "US"),
        (0x0028, 0x0004): ("PhotometricInterpretation", "CS"),
        (0x0028, 0x0006): ("PlanarConfiguration", "US"),
        (0x0028, 0x0008): ("NumberOfFrames", "IS"),
        (0x0028, 0x0010): ("Rows", "US"),
        (0x0028, 0x0011): ("Columns", "US"),
        (0x0028, 0x0030): ("PixelSpacing", "DS"),
        (0x0028, 0x0100): ("BitsAllocated", "US"),
        (0x0028, 0x0101): ("BitsStored", "US"),
        (0x0028, 0x0102): ("HighBit", "US"),
        (0x0028, 0x0103): ("PixelRepresentation", "US"),
        (0x0028, 0x1050): ("WindowCenter", "DS"),
        (0x0028, 0x1051): ("WindowWidth", "DS"),
        (0x0028, 0x1052): ("RescaleIntercept", "DS"),
        (0x0028, 0x1053): ("RescaleSlope", "DS"),
        (0x7FE0, 0x0010): ("PixelData", "OW"),
    }
    DICOM_BY_NAME = {v[0].lower(): (k, v[1])
                     for k, v in DICOM_DICT.items()}
    SECONDARY_CAPTURE = "1.2.840.10008.5.1.4.1.1.7"
    CT_IMAGE = "1.2.840.10008.5.1.4.1.1.2"
    MR_IMAGE = "1.2.840.10008.5.1.4.1.1.4"
    dict_state = {"name": "dicom-dict.mat"}

    def new_uid():
        u = uuid.uuid4().int
        return ("1.2.826.0.1.3680043.9.7433."
                + str(u % 10 ** 24))[:64]

    def b_dicomuid(it, a):
        need("dicomuid", a, 0, 0)
        return new_uid()

    def b_dicomdict(it, a):
        name = "dicomdict"
        need(name, a, 1, 2)
        cmd = text_arg(name, a[0], "command",
                       ["get", "set", "factory"])
        if cmd == "get":
            return dict_state["name"]
        if cmd == "factory":
            dict_state["name"] = "dicom-dict.mat"
            return dict_state["name"]
        need(name, a, 2, 2)
        dict_state["name"] = text_arg(name, a[1], "dictionary")
        return dict_state["name"]

    def tag_value(name, v, what):
        t = text_of(v)
        if t is not None:
            try:
                return int(t.strip(), 16)
            except ValueError:
                err(name, f"{what} برچسب هگز باشد")
        x = scalar_of(name, v, what)
        if x != int(x) or x < 0 or x > 0xFFFF:
            err(name, f"{what} عدد صحیح در بازه باشد")
        return int(x)

    def b_dicomlookup(it, a):
        name = "dicomlookup"
        if len(a) == 1:
            attr = text_arg(name, a[0], "name")
            hit = DICOM_BY_NAME.get(attr.lower())
            if hit is None:
                err(name, f"ویژگی '{attr}' در فرهنگ نیست")
            (g, e), _vr = hit
            return multi_out(it, [np.array([[float(g)]]),
                                  np.array([[float(e)]])])
        if len(a) == 2:
            g = tag_value(name, a[0], "group")
            e = tag_value(name, a[1], "element")
            hit = DICOM_DICT.get((g, e))
            if hit is None:
                err(name, "برچسب در فرهنگ نیست")
            return hit[0]
        err(name, "dicomlookup(group,element) یا (name)")

    _LONG_VRS = {"OB", "OW", "OF", "SQ", "UC", "UR", "UT",
                 "UN"}

    def encode_value(vr, value, endian):
        if vr == "US":
            vals = np.atleast_1d(np.asarray(value, dtype=float))
            return b"".join(_struct.pack(
                endian + "H", int(v)) for v in vals)
        if vr == "SS":
            vals = np.atleast_1d(np.asarray(value, dtype=float))
            return b"".join(_struct.pack(
                endian + "h", int(v)) for v in vals)
        if vr == "UL":
            return _struct.pack(endian + "I", int(value))
        if vr in ("OB", "OW", "UN"):
            return bytes(value)
        if vr in ("DS", "IS"):
            vals = np.atleast_1d(np.asarray(value, dtype=float))
            txt = "\\".join(
                str(int(v)) if vr == "IS"
                else repr(float(v)) for v in vals)
            raw = txt.encode("ascii")
        else:
            raw = str(value).encode("ascii", "replace")
        if len(raw) % 2:
            raw += b"\x00" if vr == "UI" else b" "
        return raw

    def encode_element(tag, vr, value, endian="<",
                       explicit=True):
        raw = value if isinstance(value, (bytes, bytearray)) \
            and vr in ("OB", "OW", "UN") \
            else encode_value(vr, value, endian)
        if len(raw) % 2:
            raw += b"\x00"
        head = _struct.pack(endian + "HH", tag[0], tag[1])
        if explicit:
            if vr in _LONG_VRS:
                head += vr.encode() + b"\x00\x00" \
                    + _struct.pack(endian + "I", len(raw))
            else:
                head += vr.encode() \
                    + _struct.pack(endian + "H", len(raw))
        else:
            head += _struct.pack(endian + "I", len(raw))
        return head + bytes(raw)

    def decode_value(vr, raw, endian):
        if vr == "US":
            n = len(raw) // 2
            return np.array(_struct.unpack(
                endian + "H" * n, raw[:2 * n]), dtype=float)
        if vr == "SS":
            n = len(raw) // 2
            return np.array(_struct.unpack(
                endian + "h" * n, raw[:2 * n]), dtype=float)
        if vr == "UL":
            return np.array([_struct.unpack(
                endian + "I", raw[:4])[0]], dtype=float)
        if vr in ("OB", "OW", "UN", "OF"):
            return raw
        txt = raw.decode("ascii", "replace").strip("\x00 ")
        if vr in ("DS", "IS"):
            if not txt:
                return np.zeros(0)
            try:
                return np.array([float(p) for p in
                                 txt.split("\\") if p != ""])
            except ValueError:
                return txt
        return txt

    def parse_dicom(name, path):
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            err(name, f"پرونده خوانده نشد: {exc}")
        if len(data) < 132 or data[128:132] != b"DICM":
            err(name, "پرونده DICOM نیست (نشان DICM نیست)")
        pos = 132
        attrs = {}
        transfer = "1.2.840.10008.1.2.1"
        pixel = None
        pixel_pos = None
        # file meta: always explicit VR little endian
        while pos + 8 <= len(data):
            g, e = _struct.unpack_from("<HH", data, pos)
            if g != 0x0002:
                break
            vr = data[pos + 4:pos + 6].decode("ascii",
                                              "replace")
            if vr in _LONG_VRS:
                ln = _struct.unpack_from("<I", data,
                                         pos + 8)[0]
                start = pos + 12
            else:
                ln = _struct.unpack_from("<H", data,
                                         pos + 6)[0]
                start = pos + 8
            raw = data[start:start + ln]
            hit = DICOM_DICT.get((g, e))
            if hit:
                attrs[hit[0]] = decode_value(hit[1], raw, "<")
            pos = start + ln
        transfer = str(attrs.get("TransferSyntaxUID",
                                 transfer))
        if transfer == "1.2.840.10008.1.2":
            explicit, endian = False, "<"
        elif transfer == "1.2.840.10008.1.2.2":
            explicit, endian = True, ">"
        else:
            explicit, endian = True, "<"
        while pos + 8 <= len(data):
            g, e = _struct.unpack_from(endian + "HH", data,
                                       pos)
            if explicit:
                vr = data[pos + 4:pos + 6].decode(
                    "ascii", "replace")
                if vr in _LONG_VRS:
                    ln = _struct.unpack_from(
                        endian + "I", data, pos + 8)[0]
                    start = pos + 12
                else:
                    ln = _struct.unpack_from(
                        endian + "H", data, pos + 6)[0]
                    start = pos + 8
            else:
                hit = DICOM_DICT.get((g, e))
                vr = hit[1] if hit else "UN"
                ln = _struct.unpack_from(endian + "I", data,
                                         pos + 4)[0]
                start = pos + 8
            if ln == 0xFFFFFFFF:
                err(name, "طول نامعین DICOM ساخته نشده است")
            raw = data[start:start + ln]
            if (g, e) == (0x7FE0, 0x0010):
                pixel = raw
                pixel_pos = start
            else:
                hit = DICOM_DICT.get((g, e))
                key = hit[0] if hit else \
                    f"Private_{g:04X}_{e:04X}"
                attrs[key] = decode_value(
                    hit[1] if hit else "UN", raw, endian)
            pos = start + ln
        return attrs, pixel, pixel_pos, len(data), endian

    def dicom_pixels(name, attrs, pixel, endian, frames=None):
        if pixel is None:
            err(name, "PixelData در پرونده نیست")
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
        dt = {(8, False): np.uint8, (8, True): np.int8,
              (16, False): np.uint16,
              (16, True): np.int16}.get((bits, signed))
        if dt is None:
            err(name, f"BitsAllocated برابر {bits} "
                "ساخته نشده است")
        flat = np.frombuffer(pixel, dtype=np.dtype(dt)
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
                attrs.get("PlanarConfiguration", [0]))[0])
            if planar == 1:
                vol = flat.reshape(nframes, spp, rows, cols)
                vol = np.transpose(vol, (2, 3, 1, 0))
            else:
                vol = flat.reshape(nframes, rows, cols, spp)
                vol = np.transpose(vol, (1, 2, 3, 0))
        if frames is not None:
            idx = [int(f) - 1 for f in frames]
            if any(i < 0 or i >= nframes for i in idx):
                err(name, "شمارهٔ قاب بیرون از بازه است")
            vol = vol[..., idx]
        if vol.ndim == 3 and vol.shape[2] == 1:
            vol = vol[:, :, 0]
        if vol.ndim == 4 and vol.shape[3] == 1:
            vol = vol[:, :, :, 0]
        return vol

    def meta_value(v):
        if isinstance(v, np.ndarray):
            return v.astype(float).ravel() \
                if v.size != 1 else float(v.ravel()[0])
        return v

    def write_dicom_file(name, path, image, meta):
        X = np.asarray(image)
        if X.ndim == 2:
            frames, spp = 1, 1
            frames_data = [X]
        elif X.ndim == 3 and X.shape[2] == 3:
            frames, spp = 1, 3
            frames_data = [X]
        elif X.ndim == 4:
            spp = X.shape[2]
            frames = X.shape[3]
            frames_data = [X[:, :, :, k]
                           for k in range(frames)]
        elif X.ndim == 3:
            frames, spp = X.shape[2], 1
            frames_data = [X[:, :, k] for k in range(frames)]
        else:
            err(name, "X ماتریس یا آرایهٔ چهاربعدی باشد")
        rows, cols = X.shape[0], X.shape[1]
        if X.dtype in (np.uint8, np.int8, np.uint16,
                       np.int16):
            dt = X.dtype.type
        else:
            vals = X.astype(float)
            if not np.all(np.isfinite(vals)) or \
                    not np.all(vals == np.round(vals)):
                err(name, "X از نوع int8 یا int16 یا uint8 "
                    "یا uint16 باشد")
            if vals.min() >= 0 and vals.max() <= 255:
                dt = np.uint8
            elif vals.min() >= 0 and vals.max() <= 65535:
                dt = np.uint16
            elif vals.min() >= -32768 and vals.max() <= 32767:
                dt = np.int16
            else:
                err(name, "دامنهٔ X بیرون از نوع‌های DICOM است")
        bits = 8 * np.dtype(dt).itemsize
        signed = dt in (np.int8, np.int16)
        vr_opt = str(meta.pop("_VR", "implicit")).lower()
        endian_opt = str(meta.pop("_Endian",
                                  "ieee-le")).lower()
        explicit = vr_opt == "explicit"
        endian = ">" if endian_opt == "ieee-be" else "<"
        if explicit and endian == ">":
            transfer = "1.2.840.10008.1.2.2"
        elif explicit:
            transfer = "1.2.840.10008.1.2.1"
        else:
            transfer = "1.2.840.10008.1.2"
            endian = "<"
        sop_class = str(meta.get("SOPClassUID",
                                 SECONDARY_CAPTURE))
        sop_instance = str(meta.get("SOPInstanceUID",
                                    new_uid()))
        attrs = {
            "SOPClassUID": sop_class,
            "SOPInstanceUID": sop_instance,
            "Modality": str(meta.get("Modality", "OT")),
            "SamplesPerPixel": float(spp),
            "PhotometricInterpretation":
                "RGB" if spp == 3 else "MONOCHROME2",
            "Rows": float(rows),
            "Columns": float(cols),
            "BitsAllocated": float(bits),
            "BitsStored": float(bits),
            "HighBit": float(bits - 1),
            "PixelRepresentation": 1.0 if signed else 0.0,
        }
        if spp == 3:
            attrs["PlanarConfiguration"] = 0.0
        if frames > 1:
            attrs["NumberOfFrames"] = float(frames)
        for key, value in meta.items():
            if key.startswith("_"):
                continue
            if key not in attrs:
                attrs[key] = value
        # pixel bytes, frame by frame, row-major
        chunks = []
        for fr in frames_data:
            arr = np.asarray(fr).astype(
                np.dtype(dt).newbyteorder(endian))
            chunks.append(arr.tobytes(order="C"))
        pixel = b"".join(chunks)
        if len(pixel) % 2:
            pixel += b"\x00"
        meta_elems = b"".join([
            encode_element((0x0002, 0x0001), "OB",
                           b"\x00\x01"),
            encode_element((0x0002, 0x0002), "UI", sop_class),
            encode_element((0x0002, 0x0003), "UI",
                           sop_instance),
            encode_element((0x0002, 0x0010), "UI", transfer),
            encode_element((0x0002, 0x0012), "UI",
                           "1.2.826.0.1.3680043.9.7433"),
            encode_element((0x0002, 0x0013), "SH",
                           "TARAZ_570"),
        ])
        out = [b"\x00" * 128 + b"DICM",
               encode_element((0x0002, 0x0000), "UL",
                              len(meta_elems)),
               meta_elems]
        for tag in sorted(DICOM_DICT):
            attr, vr = DICOM_DICT[tag]
            if tag[0] == 0x0002 or attr == "PixelData":
                continue
            if attr in attrs:
                out.append(encode_element(
                    tag, vr, attrs[attr], endian, explicit))
        out.append(encode_element(
            (0x7FE0, 0x0010), "OW" if bits == 16 else "OB",
            pixel, endian, explicit))
        try:
            with open(path, "wb") as fh:
                fh.write(b"".join(out))
        except OSError as exc:
            err(name, f"پرونده نوشته نشد: {exc}")
        return attrs

    _DICOM_OPTIONS = ["CreateMode", "VR", "Endian",
                      "TransferSyntax", "ObjectType",
                      "SOPClassUID", "Dictionary",
                      "WritePrivate"]

    def collect_meta(name, rest):
        meta = {}
        i = 0
        while i < len(rest):
            item = rest[i]
            f = fields_of(item)
            if f is not None:
                for k, v in f.items():
                    if k == CLS:
                        continue
                    meta[k] = meta_value(v)
                i += 1
                continue
            key = text_of(item)
            if key is None or i + 1 >= len(rest):
                err(name, "گزینه‌ها جفت نام-مقدار باشند")
            value = rest[i + 1]
            canon = next((k for k in _DICOM_OPTIONS
                          if k.lower() == key.lower()), None)
            if canon is not None:
                meta["_" + canon] = text_of(value) \
                    if text_of(value) is not None else value
            else:
                hit = DICOM_BY_NAME.get(key.lower())
                if hit is None:
                    err(name, f"ویژگی '{key}' شناخته نیست")
                meta[DICOM_DICT[hit[0]][0]] = meta_value(value) \
                    if not isinstance(value, str) else value
            i += 2
        return meta

    def b_dicomwrite(it, a):
        name = "dicomwrite"
        need(name, a, 2)
        X = arr_nd(name, a[0], "X", keep_dtype=True)
        rest = list(a[1:])
        # (X, cmap, filename) form
        if len(rest) >= 2 and text_of(rest[0]) is None \
                and fields_of(rest[0]) is None \
                and text_of(rest[1]) is not None:
            cmap = arr_nd(name, rest[0], "cmap")
            if cmap.ndim != 2 or cmap.shape[1] != 3:
                err(name, "cmap ماتریس c-by-3 باشد")
            rest = rest[1:]
        filename = text_arg(name, rest[0], "filename")
        meta = collect_meta(name, rest[1:])
        if "_VR" in meta:
            meta["_VR"] = text_arg(name, meta["_VR"], "VR",
                                   ["implicit", "explicit"])
        if "_Endian" in meta:
            meta["_Endian"] = text_arg(
                name, meta["_Endian"], "Endian",
                ["ieee-le", "ieee-be"])
        if "_CreateMode" in meta:
            text_arg(name, meta["_CreateMode"], "CreateMode",
                     ["create", "copy"])
        if "_ObjectType" in meta:
            meta["SOPClassUID"] = {
                "Secondary Capture Image Storage":
                    SECONDARY_CAPTURE,
                "CT Image Storage": CT_IMAGE,
                "MR Image Storage": MR_IMAGE,
            }.get(str(meta["_ObjectType"]), SECONDARY_CAPTURE)
        if "_SOPClassUID" in meta:
            meta["SOPClassUID"] = str(meta["_SOPClassUID"])
        write_dicom_file(name, filename, X, meta)
        return struct_of([
            ("BadAttribute", CellArray([[]])),
            ("MissingCondition", CellArray([[]])),
            ("MissingData", CellArray([[]])),
        ])

    def dicom_info_struct(name, path):
        attrs, pixel, pixel_pos, size, endian = \
            parse_dicom(name, path)
        rows = int(np.atleast_1d(attrs.get("Rows", [0]))[0])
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
            ("StartOfPixelData",
             np.array([[float(pixel_pos or 0)]])),
        ]
        for key in sorted(attrs):
            v = attrs[key]
            if isinstance(v, np.ndarray):
                v = row(v) if v.size > 1 else \
                    np.array([[float(v.ravel()[0])]]) \
                    if v.size == 1 else np.zeros((0, 0))
            elif isinstance(v, (bytes, bytearray)):
                v = np.frombuffer(bytes(v),
                                  dtype=np.uint8).reshape(-1, 1)
            pairs.append((key, v))
        return struct_of(pairs), attrs, pixel, endian

    def b_dicominfo(it, a):
        name = "dicominfo"
        need(name, a, 1)
        filename = text_arg(name, a[0], "filename")
        opts_of(name, a[1:], ["Dictionary", "UseVRHeuristic"])
        info, _attrs, _pixel, _endian = dicom_info_struct(
            name, filename)
        return info

    def b_dicomread(it, a):
        name = "dicomread"
        need(name, a, 1)
        rest = list(a[1:])
        frames = None
        if rest and text_of(rest[0]) is None:
            frames = vec_of(name, rest[0], "frames")
            rest = rest[1:]
        opts_of(name, rest, ["Dictionary", "UseVRHeuristic"])
        f = fields_of(a[0])
        if f is not None:
            if "Filename" not in f:
                err(name, "info میدان Filename داشته باشد")
            filename = text_arg(name, f["Filename"],
                                "info.Filename")
        else:
            filename = text_arg(name, a[0], "filename")
        attrs, pixel, _pos, _size, endian = parse_dicom(
            name, filename)
        return dicom_pixels(name, attrs, pixel, endian,
                            frames)

    def b_dicomanon(it, a):
        name = "dicomanon"
        need(name, a, 2)
        file_in = text_arg(name, a[0], "file_in")
        file_out = text_arg(name, a[1], "file_out")
        keep = []
        update = {}
        rest = list(a[2:])
        i = 0
        while i < len(rest):
            key = text_of(rest[i])
            if key is None or i + 1 >= len(rest):
                err(name, "گزینه‌ها جفت نام-مقدار باشند")
            low = key.strip().lower()
            if low == "keep":
                v = rest[i + 1]
                if isinstance(v, CellArray):
                    keep = [text_of(x) for x in
                            v.flat_column_major()]
                elif text_of(v) is not None:
                    keep = [text_of(v)]
                elif isinstance(v, StringArray):
                    keep = [x for row_ in v.data for x in row_]
                else:
                    err(name, "keep سلول رشته‌ها باشد")
            elif low == "update":
                f = fields_of(rest[i + 1])
                if f is None:
                    err(name, "update ساختار باشد")
                update = {k: meta_value(v)
                          for k, v in f.items()}
            elif low in ("writeprivate", "usevrheuristic"):
                logical_of(name, rest[i + 1], key)
            else:
                err(name, f"گزینهٔ '{key}' شناخته نیست")
            i += 2
        attrs, pixel, _pos, _size, endian = parse_dicom(
            name, file_in)
        image = dicom_pixels(name, attrs, pixel, endian)
        if image.ndim == 3 and \
                int(np.atleast_1d(attrs.get(
                    "SamplesPerPixel", [1]))[0]) == 1:
            image = image[:, :, None, :] \
                if False else image
        confidential = [
            "PatientName", "PatientID", "PatientBirthDate",
            "PatientSex", "PatientAge", "StudyDate",
            "SeriesDate", "AcquisitionDate", "ContentDate",
            "StudyTime", "SeriesTime", "AccessionNumber",
            "InstitutionName", "ReferringPhysicianName",
            "StudyID", "StudyDescription",
        ]
        meta = {}
        for k, v in attrs.items():
            if k.startswith("Private_"):
                continue
            if isinstance(v, np.ndarray):
                meta[k] = v.ravel() if v.size > 1 else \
                    float(v.ravel()[0])
            elif isinstance(v, str):
                meta[k] = v
        for k in confidential:
            if k in meta and k not in keep:
                meta[k] = ""
        for k in ("SOPInstanceUID", "StudyInstanceUID",
                  "SeriesInstanceUID"):
            if k not in keep:
                meta[k] = new_uid()
        meta.update(update)
        meta["_VR"] = "explicit"
        # multi-frame grayscale: write as 4-D
        if image.ndim == 3 and int(np.atleast_1d(
                attrs.get("SamplesPerPixel", [1]))[0]) == 1 \
                and "NumberOfFrames" in attrs:
            image = image[:, :, None, :]
        write_dicom_file(name, file_out, image, meta)
        return np.zeros((0, 0))

    def dicom_files_in(folder, include_sub):
        found = []
        if os.path.isfile(folder):
            return [folder]
        if not os.path.isdir(folder):
            return found
        if include_sub:
            for root, _dirs, files in os.walk(folder):
                for fn in sorted(files):
                    found.append(os.path.join(root, fn))
        else:
            for fn in sorted(os.listdir(folder)):
                p = os.path.join(folder, fn)
                if os.path.isfile(p):
                    found.append(p)
        # keep only files with the DICM magic
        out = []
        for p in found:
            try:
                with open(p, "rb") as fh:
                    head = fh.read(132)
                if len(head) == 132 and head[128:] == b"DICM":
                    out.append(p)
            except OSError:
                continue
        return out

    def b_dicom_collection(it, a):
        name = "dicomCollection"
        need(name, a, 1)
        folder = text_arg(name, a[0], "folder")
        opts = opts_of(name, a[1:], ["IncludeSubfolders"])
        include = logical_of(name, opts["IncludeSubfolders"],
                             "IncludeSubfolders") \
            if "IncludeSubfolders" in opts else False
        files = dicom_files_in(folder, include)
        series = {}
        order = []
        for path in files:
            attrs, _p, _pos, _s, _e = parse_dicom(name, path)
            key = (str(attrs.get("StudyInstanceUID", "")),
                   str(attrs.get("SeriesInstanceUID", "")))
            if key not in series:
                series[key] = {"attrs": attrs, "files": []}
                order.append(key)
            series[key]["files"].append((path, attrs))
        names = ["StudyDateTime", "SeriesDateTime",
                 "PatientName", "PatientSex", "Modality",
                 "Rows", "Columns", "Channels", "Frames",
                 "StudyDescription", "SeriesDescription",
                 "StudyInstanceUID", "SeriesInstanceUID",
                 "Filenames"]
        cols = {n: [] for n in names}
        for key in order:
            entry = series[key]
            attrs = entry["attrs"]
            nfiles = len(entry["files"])
            frames_attr = attrs.get("NumberOfFrames")
            frames = int(np.atleast_1d(frames_attr)[0]) \
                if frames_attr is not None else nfiles
            cols["StudyDateTime"].append(
                str(attrs.get("StudyDate", "")))
            cols["SeriesDateTime"].append(
                str(attrs.get("SeriesDate", "")))
            cols["PatientName"].append(
                str(attrs.get("PatientName", "")))
            cols["PatientSex"].append(
                str(attrs.get("PatientSex", "")))
            cols["Modality"].append(
                str(attrs.get("Modality", "")))
            cols["Rows"].append(float(np.atleast_1d(
                attrs.get("Rows", [0]))[0]))
            cols["Columns"].append(float(np.atleast_1d(
                attrs.get("Columns", [0]))[0]))
            cols["Channels"].append(float(np.atleast_1d(
                attrs.get("SamplesPerPixel", [1]))[0]))
            cols["Frames"].append(float(frames))
            cols["StudyDescription"].append(
                str(attrs.get("StudyDescription", "")))
            cols["SeriesDescription"].append(
                str(attrs.get("SeriesDescription", "")))
            cols["StudyInstanceUID"].append(key[0])
            cols["SeriesInstanceUID"].append(key[1])
            cols["Filenames"].append(StringArray(
                [[p] for p, _at in entry["files"]]))
        table_cols = []
        for n in names:
            if n in ("Rows", "Columns", "Channels",
                     "Frames"):
                table_cols.append(col(cols[n])
                                  if cols[n]
                                  else np.zeros((0, 1)))
            elif n == "Filenames":
                table_cols.append(CellArray(
                    [[c] for c in cols[n]]))
            else:
                table_cols.append(StringArray(
                    [[s] for s in cols[n]]))
        return TableArray(names, table_cols)

    def sorted_series_files(name, files):
        entries = []
        for path in files:
            attrs, pixel, _pos, _s, endian = parse_dicom(
                name, path)
            inst = attrs.get("InstanceNumber")
            inst = float(np.atleast_1d(inst)[0]) \
                if inst is not None else 0.0
            ipp = attrs.get("ImagePositionPatient")
            ipp = np.atleast_1d(ipp).astype(float) \
                if ipp is not None else np.zeros(3)
            entries.append((inst, tuple(ipp), path, attrs,
                            pixel, endian))
        entries.sort(key=lambda t: (t[0], t[1]))
        return entries

    def b_dicomread_volume(it, a):
        name = "dicomreadVolume"
        need(name, a, 1, 2)
        source = a[0]
        files = []
        if isinstance(source, TableArray):
            # row name or first row
            row_idx = 0
            if len(a) == 2:
                rn = text_of(a[1])
                if rn is not None and rn.startswith("s"):
                    try:
                        row_idx = int(rn[1:]) - 1
                    except ValueError:
                        row_idx = 0
                else:
                    row_idx = int_of(name, a[1], "row",
                                     lo=1) - 1
            col_idx = source.names.index("Filenames") \
                if "Filenames" in source.names else None
            if col_idx is None:
                err(name, "جدول ستون Filenames داشته باشد")
            colobj = source.cols[col_idx]
            cell = colobj.data[row_idx][0] \
                if isinstance(colobj, CellArray) \
                else colobj[row_idx]
            if isinstance(cell, StringArray):
                files = [r[0] for r in cell.data]
            elif isinstance(cell, str):
                files = [cell]
        elif isinstance(source, CellArray):
            files = [text_of(x) for x in
                     source.flat_column_major()]
        else:
            folder = text_arg(name, source, "source")
            files = dicom_files_in(folder, False)
            if not files and os.path.isfile(folder):
                files = [folder]
        if not files:
            err(name, "پروندهٔ DICOM یافت نشد")
        entries = sorted_series_files(name, files)
        slices = []
        positions = []
        spacings = []
        orientations = []
        for _inst, _ipp, _path, attrs, pixel, endian \
                in entries:
            img = dicom_pixels(name, attrs, pixel, endian)
            if img.ndim == 2:
                img = img[:, :, None]
            elif img.ndim == 3 and int(np.atleast_1d(
                    attrs.get("SamplesPerPixel", [1]))[0]) \
                    == 1:
                # multi-frame file: each frame a slice
                for k in range(img.shape[2]):
                    slices.append(img[:, :, k][:, :, None])
                continue
            slices.append(img)
            ipp = attrs.get("ImagePositionPatient")
            positions.append(np.atleast_1d(ipp).astype(float)
                             if ipp is not None
                             else np.zeros(3))
            ps = attrs.get("PixelSpacing")
            spacings.append(np.atleast_1d(ps).astype(float)
                            if ps is not None
                            else np.ones(2))
            iop = attrs.get("ImageOrientationPatient")
            orientations.append(
                np.atleast_1d(iop).astype(float)
                if iop is not None
                else np.array([1., 0, 0, 0, 1, 0]))
        # fill geometry for multi-frame expansions
        while len(positions) < len(slices):
            positions.append(np.zeros(3))
            spacings.append(np.ones(2))
            orientations.append(
                np.array([1., 0, 0, 0, 1, 0]))
        V = np.stack(slices, axis=3)
        spatial = struct_of([
            ("PatientPositions", np.array(positions)),
            ("PixelSpacings", np.array(spacings)),
            ("PatientOrientations", np.array(orientations)),
        ])
        dim = row(np.array(V.shape, dtype=float))
        return multi_out(it, [V, spatial, dim])

    # ---------- NIfTI-1 / Analyze 7.5 ----------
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

    def read_file_bytes(name, path):
        try:
            if path.endswith(".gz"):
                with gzip.open(path, "rb") as fh:
                    return fh.read()
            with open(path, "rb") as fh:
                return fh.read()
        except OSError as exc:
            err(name, f"پرونده خوانده نشد: {exc}")

    def parse_nifti_header(name, data):
        if len(data) < 348:
            err(name, "سرآیند NIfTI کوتاه است")
        sizeof_hdr = _struct.unpack_from("<i", data, 0)[0]
        endian = "<"
        if sizeof_hdr != 348:
            sizeof_hdr = _struct.unpack_from(">i", data, 0)[0]
            endian = ">"
            if sizeof_hdr != 348:
                err(name, "سرآیند NIfTI-1 نیست")
        dim = _struct.unpack_from(endian + "8h", data, 40)
        nd = int(dim[0])
        shape = tuple(int(dim[i + 1]) for i in range(nd))
        datatype, bitpix = _struct.unpack_from(
            endian + "hh", data, 70)
        pixdim = _struct.unpack_from(endian + "8f", data, 76)
        vox_offset = _struct.unpack_from(
            endian + "f", data, 108)[0]
        scl_slope, scl_inter = _struct.unpack_from(
            endian + "ff", data, 112)
        descrip = data[148:228].split(b"\x00")[0].decode(
            "ascii", "replace")
        aux_file = data[228:252].split(b"\x00")[0].decode(
            "ascii", "replace")
        qform, sform = _struct.unpack_from(
            endian + "hh", data, 252)
        quatern = _struct.unpack_from(endian + "fff", data,
                                      256)
        qoffset = _struct.unpack_from(endian + "fff", data,
                                      268)
        srow_x = _struct.unpack_from(endian + "4f", data, 280)
        srow_y = _struct.unpack_from(endian + "4f", data, 296)
        srow_z = _struct.unpack_from(endian + "4f", data, 312)
        magic = data[344:348]
        return {
            "endian": endian, "shape": shape,
            "datatype": int(datatype), "bitpix": int(bitpix),
            "pixdim": pixdim, "vox_offset": float(vox_offset),
            "scl_slope": float(scl_slope),
            "scl_inter": float(scl_inter),
            "descrip": descrip, "aux_file": aux_file,
            "qform": int(qform), "sform": int(sform),
            "quatern": quatern, "qoffset": qoffset,
            "srow": (srow_x, srow_y, srow_z),
            "magic": magic,
        }

    def nifti_affine(hdr):
        # voxel-index (0-based) to RAS+ mm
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

    def nifti_info_struct(name, path, hdr):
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
            ("vox_offset", np.array([[hdr["vox_offset"]]])),
            ("scl_slope", np.array([[hdr["scl_slope"]]])),
            ("scl_inter", np.array([[hdr["scl_inter"]]])),
            ("descrip", hdr["descrip"]),
            ("aux_file", hdr["aux_file"]),
            ("qform_code", np.array([[float(hdr["qform"])]])),
            ("sform_code", np.array([[float(hdr["sform"])]])),
            ("quatern_b", np.array([[hdr["quatern"][0]]])),
            ("quatern_c", np.array([[hdr["quatern"][1]]])),
            ("quatern_d", np.array([[hdr["quatern"][2]]])),
            ("qoffset_x", np.array([[hdr["qoffset"][0]]])),
            ("qoffset_y", np.array([[hdr["qoffset"][1]]])),
            ("qoffset_z", np.array([[hdr["qoffset"][2]]])),
            ("srow_x", row(hdr["srow"][0])),
            ("srow_y", row(hdr["srow"][1])),
            ("srow_z", row(hdr["srow"][2])),
            ("magic", hdr["magic"].split(b"\x00")[0]
             .decode("ascii", "replace")),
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
            ("Format", "NIfTI1"),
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

    def b_niftiinfo(it, a):
        name = "niftiinfo"
        need(name, a, 1, 1)
        path = nifti_path(name, text_arg(name, a[0],
                                         "filename"))
        data = read_file_bytes(name, path)
        hdr = parse_nifti_header(name, data)
        return nifti_info_struct(name, path, hdr)

    def read_nifti_volume(name, path):
        data = read_file_bytes(name, path)
        hdr = parse_nifti_header(name, data)
        if hdr["magic"].startswith(b"ni1"):
            img_path = path[:-4] + ".img" \
                if path.endswith(".hdr") else path + ".img"
            img = read_file_bytes(name, img_path)
            offset = 0
        else:
            img = data
            offset = int(hdr["vox_offset"]) or 352
        dt = NIFTI_TYPES.get(hdr["datatype"])
        if dt is None:
            err(name, "datatype ناشناختهٔ NIfTI")
        flat = np.frombuffer(
            img, dtype=np.dtype(dt[0]).newbyteorder(
                hdr["endian"]), offset=offset)
        count = int(np.prod(hdr["shape"]))
        if flat.size < count:
            err(name, "دادهٔ NIfTI کوتاه‌تر از ابعاد است")
        V = flat[:count].reshape(hdr["shape"], order="F")
        return np.array(V), hdr

    def b_niftiread(it, a):
        name = "niftiread"
        need(name, a, 1, 1)
        f = fields_of(a[0])
        if f is not None:
            if "Filename" not in f:
                err(name, "info میدان Filename داشته باشد")
            filename = text_arg(name, f["Filename"],
                                "info.Filename")
        else:
            filename = text_arg(name, a[0], "filename")
        path = nifti_path(name, filename)
        V, _hdr = read_nifti_volume(name, path)
        return V

    def build_nifti(name, V, info_f, endian, combined):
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
        else:
            for i in range(len(shape)):
                pixdim[i + 1] = 1.0
        if A is None:
            A = np.diag([pixdim[1], pixdim[2], pixdim[3],
                         1.0])
        elif info_f is not None and \
                "PixelDimensions" in info_f:
            # an edited PixelDimensions rescales the
            # transform columns to the new spacing
            for i in range(3):
                norm = np.linalg.norm(A[:3, i])
                if norm > 0:
                    A[:3, i] *= pixdim[i + 1] / norm
        hdr = bytearray(348)
        _struct.pack_into(endian + "i", hdr, 0, 348)
        dim = [len(shape)] + shape + [1] * (7 - len(shape))
        _struct.pack_into(endian + "8h", hdr, 40, *dim)
        _struct.pack_into(endian + "hh", hdr, 70, code,
                          bitpix)
        _struct.pack_into(endian + "8f", hdr, 76, *pixdim)
        _struct.pack_into(endian + "f", hdr, 108,
                          352.0 if combined else 0.0)
        _struct.pack_into(endian + "ff", hdr, 112, 1.0, 0.0)
        raw_desc = descrip.encode("ascii", "replace")[:80]
        hdr[148:148 + len(raw_desc)] = raw_desc
        _struct.pack_into(endian + "hh", hdr, 252, 1, 1)
        # qform quaternion from the rotation part of the
        # affine; sform carries the full affine
        R = A[:3, :3].copy()
        for i in range(3):
            n = np.linalg.norm(R[:, i])
            if n > 0:
                R[:, i] /= n
        if np.linalg.det(R) < 0:
            R[:, 2] *= -1
            pixdim[0] = -1.0
            _struct.pack_into(endian + "8f", hdr, 76,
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
            # fall back to sform-only for exotic rotations
            _struct.pack_into(endian + "h", hdr, 252, 0)
        if qw < 0:
            qw, qx, qy, qz = -qw, -qx, -qy, -qz
        _struct.pack_into(endian + "fff", hdr, 256,
                          float(qx), float(qy), float(qz))
        _struct.pack_into(endian + "fff", hdr, 268,
                          float(A[0, 3]), float(A[1, 3]),
                          float(A[2, 3]))
        _struct.pack_into(endian + "4f", hdr, 280, *A[0])
        _struct.pack_into(endian + "4f", hdr, 296, *A[1])
        _struct.pack_into(endian + "4f", hdr, 312, *A[2])
        hdr[344:348] = b"n+1\x00" if combined else b"ni1\x00"
        body = V.astype(V.dtype.newbyteorder(endian)) \
            .tobytes(order="F")
        return bytes(hdr), body

    def b_niftiwrite(it, a):
        name = "niftiwrite"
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
        if "Version" in opts:
            ver = text_arg(name, opts["Version"], "Version",
                           ["NIfTI1", "NIfTI2"])
            if ver == "NIfTI2":
                err(name, "NIfTI2 ساخته نشده است")
        hdr, body = build_nifti(name, V, info_f, endian,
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
                for ext in (".nii.gz", ".nii", ".hdr", ".img"):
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

    # Analyze 7.5: same 348-byte header family, .hdr/.img
    def analyze_paths(name, filename):
        base = filename
        for ext in (".hdr", ".img"):
            if base.endswith(ext):
                base = base[:-4]
                break
        hdr_path = base + ".hdr"
        img_path = base + ".img"
        if not os.path.isfile(hdr_path):
            err(name, f"پروندهٔ '{hdr_path}' یافت نشد")
        return hdr_path, img_path

    def b_analyze75info(it, a):
        name = "analyze75info"
        need(name, a, 1)
        filename = text_arg(name, a[0], "filename")
        opts = opts_of(name, a[1:], ["ByteOrder"])
        hdr_path, _img = analyze_paths(name, filename)
        data = read_file_bytes(name, hdr_path)
        if "ByteOrder" in opts:
            text_arg(name, opts["ByteOrder"], "ByteOrder",
                     ["ieee-le", "ieee-be"])
        hdr = parse_nifti_header(name, data)
        dt = NIFTI_TYPES.get(hdr["datatype"],
                             (None, "unknown"))[1]
        shape = hdr["shape"]
        try:
            size = os.path.getsize(hdr_path)
            mtime = time.strftime(
                "%d-%b-%Y %H:%M:%S",
                time.localtime(os.path.getmtime(hdr_path)))
        except OSError:
            size, mtime = 0, ""
        return struct_of([
            ("Filename", os.path.abspath(hdr_path)),
            ("FileModDate", mtime),
            ("FileSize", np.array([[float(size)]])),
            ("Format", "Analyze75"),
            ("FormatVersion", np.array([[7.5]])),
            ("Width", np.array([[float(shape[0])
                                 if shape else 0]])),
            ("Height", np.array([[float(shape[1])
                                  if len(shape) > 1 else 0]])),
            ("BitDepth", np.array(
                [[float(hdr["bitpix"])]])),
            ("ColorType", "grayscale"),
            ("ByteOrder",
             "ieee-le" if hdr["endian"] == "<" else "ieee-be"),
            ("HdrDataType", dt),
            ("ImgDataType", dt),
            ("Dimensions", row(shape)),
            ("VoxelDimensions", row(
                [hdr["pixdim"][i + 1]
                 for i in range(len(shape))])),
            ("Description", hdr["descrip"]),
            ("AuxFile", hdr["aux_file"]),
            ("Orientation", np.array([[0.0]])),
        ])

    def b_analyze75read(it, a):
        name = "analyze75read"
        need(name, a, 1)
        f = fields_of(a[0])
        if f is not None:
            if "Filename" not in f:
                err(name, "info میدان Filename داشته باشد")
            filename = text_arg(name, f["Filename"],
                                "info.Filename")
        else:
            filename = text_arg(name, a[0], "filename")
        hdr_path, img_path = analyze_paths(name, filename)
        data = read_file_bytes(name, hdr_path)
        hdr = parse_nifti_header(name, data)
        img = read_file_bytes(name, img_path)
        dt = NIFTI_TYPES.get(hdr["datatype"])
        if dt is None:
            err(name, "datatype ناشناختهٔ Analyze")
        flat = np.frombuffer(
            img, dtype=np.dtype(dt[0]).newbyteorder(
                hdr["endian"]))
        count = int(np.prod(hdr["shape"]))
        if flat.size < count:
            err(name, "دادهٔ Analyze کوتاه‌تر از ابعاد است")
        return np.array(flat[:count].reshape(
            hdr["shape"], order="F"))

    # ---------- medicalVolume ----------
    def b_medical_volume(it, a):
        name = "medicalVolume"
        need(name, a, 1, 1)
        source = text_arg(name, a[0], "source")
        if os.path.isdir(source):
            files = dicom_files_in(source, False)
            if not files:
                err(name, "در پوشه پروندهٔ DICOM نیست")
            entries = sorted_series_files(name, files)
            slices = []
            modality = "unknown"
            wc, ww = [], []
            positions, spacings, orientations = [], [], []
            for _i, _ipp, _p, attrs, pixel, endian in entries:
                img = dicom_pixels(name, attrs, pixel, endian)
                if img.ndim == 3 and int(np.atleast_1d(
                        attrs.get("SamplesPerPixel",
                                  [1]))[0]) == 1:
                    for k in range(img.shape[2]):
                        slices.append(img[:, :, k])
                else:
                    slices.append(img)
                modality = str(attrs.get("Modality",
                                         modality))
                if "WindowCenter" in attrs:
                    wc.append(float(np.atleast_1d(
                        attrs["WindowCenter"])[0]))
                if "WindowWidth" in attrs:
                    ww.append(float(np.atleast_1d(
                        attrs["WindowWidth"])[0]))
                ipp = attrs.get("ImagePositionPatient")
                positions.append(
                    np.atleast_1d(ipp).astype(float)
                    if ipp is not None else np.zeros(3))
                ps = attrs.get("PixelSpacing")
                spacings.append(
                    np.atleast_1d(ps).astype(float)
                    if ps is not None else np.ones(2))
                iop = attrs.get("ImageOrientationPatient")
                orientations.append(
                    np.atleast_1d(iop).astype(float)
                    if iop is not None
                    else np.array([1., 0, 0, 0, 1, 0]))
            V = np.stack(slices, axis=2)
            # rescale to stored units when slope/intercept
            # are present in the first slice
            first = entries[0][3]
            slope = float(np.atleast_1d(
                first.get("RescaleSlope", [1]))[0])
            inter = float(np.atleast_1d(
                first.get("RescaleIntercept", [0]))[0])
            if slope != 1.0 or inter != 0.0:
                V = V.astype(float) * slope + inter
            iop = orientations[0]
            col_dir = iop[:3]
            row_dir = iop[3:]
            ps = spacings[0]
            if len(positions) > 1:
                slice_vec = np.mean(
                    np.diff(np.array(positions), axis=0),
                    axis=0)
            else:
                slice_vec = np.cross(col_dir, row_dir)
            A = np.eye(4)
            A[:3, 0] = col_dir * ps[1]
            A[:3, 1] = row_dir * ps[0]
            A[:3, 2] = slice_vec
            A[:3, 3] = positions[0] - A[:3, 0] - A[:3, 1] \
                - A[:3, 2]
            return volume_struct(V, A, "LPS+", modality,
                                 window_centers=wc or None,
                                 window_widths=ww or None)
        path = source
        if not os.path.isfile(path):
            for cand in (source + ".nii",
                         source + ".nii.gz"):
                if os.path.isfile(cand):
                    path = cand
                    break
            else:
                err(name, f"منبع '{source}' یافت نشد")
        with open(path, "rb") as fh:
            head = fh.read(132)
        if len(head) == 132 and head[128:] == b"DICM":
            attrs, pixel, _pos, _s, endian = parse_dicom(
                name, path)
            img = dicom_pixels(name, attrs, pixel, endian)
            if img.ndim == 2:
                img = img[:, :, None]
            slope = float(np.atleast_1d(
                attrs.get("RescaleSlope", [1]))[0])
            inter = float(np.atleast_1d(
                attrs.get("RescaleIntercept", [0]))[0])
            if slope != 1.0 or inter != 0.0:
                img = img.astype(float) * slope + inter
            ps = attrs.get("PixelSpacing")
            ps = np.atleast_1d(ps).astype(float) \
                if ps is not None else np.ones(2)
            thick = float(np.atleast_1d(
                attrs.get("SliceThickness", [1]))[0])
            A = np.diag([ps[1], ps[0], thick, 1.0])
            A[:3, 3] = -np.array([ps[1], ps[0], thick])
            wc = [float(np.atleast_1d(
                attrs["WindowCenter"])[0])] \
                if "WindowCenter" in attrs else None
            ww = [float(np.atleast_1d(
                attrs["WindowWidth"])[0])] \
                if "WindowWidth" in attrs else None
            return volume_struct(
                img, A, "LPS+",
                str(attrs.get("Modality", "unknown")),
                window_centers=wc, window_widths=ww)
        # NIfTI (RAS+): array dims are (x, y, z); Taraz
        # Voxels keep file order, geometry maps intrinsic
        # (col=x, row=y, slice=z) through the sform/qform.
        V, hdr = read_nifti_volume(name, path)
        if V.ndim == 2:
            V = V[:, :, None]
        if V.ndim > 3:
            V = V[:, :, :, 0]
        A0 = nifti_affine(hdr)  # 0-based voxel -> RAS
        A = A0.copy()
        A[:3, 3] = A0[:3, 3] - A0[:3, :3].sum(axis=1)
        return volume_struct(V, A, "RAS+", "unknown")

    # ---------- segmentation ----------
    def kmeans_core(X, k, attempts, max_iter, thresh,
                    normalize):
        # X: n-by-c float. Deterministic quantile seeding
        # for attempt 0, fixed-seed k-means++ after that;
        # MATLAB is nondeterministic here (catalogued).
        n, c = X.shape
        mu = X.mean(axis=0)
        sd = X.std(axis=0)
        sd[sd == 0] = 1.0
        Z = (X - mu) / sd if normalize else X.copy()
        best = None
        rng = np.random.RandomState(570570)
        for attempt in range(attempts):
            if attempt == 0:
                qs = (np.arange(k) + 0.5) / k
                centers = np.quantile(Z, qs, axis=0)
                centers = np.atleast_2d(centers)
                if centers.shape[0] != k:
                    centers = np.resize(centers, (k, c))
            else:
                centers = [Z[rng.randint(n)]]
                for _ in range(k - 1):
                    d2 = np.min(
                        ((Z[:, None, :]
                          - np.array(centers)[None]) ** 2)
                        .sum(axis=2), axis=1)
                    total = d2.sum()
                    if total <= 0:
                        centers.append(Z[rng.randint(n)])
                    else:
                        pick = rng.choice(
                            n, p=d2 / total)
                        centers.append(Z[pick])
                centers = np.array(centers)
            labels = np.zeros(n, dtype=int)
            for _ in range(max_iter):
                d2 = ((Z[:, None, :] - centers[None]) ** 2) \
                    .sum(axis=2)
                new_labels = np.argmin(d2, axis=1)
                new_centers = centers.copy()
                for j in range(k):
                    members = Z[new_labels == j]
                    if len(members):
                        new_centers[j] = members.mean(axis=0)
                shift = np.max(np.abs(
                    new_centers - centers)) if k else 0.0
                centers, labels = new_centers, new_labels
                if shift < thresh:
                    break
            inertia = float(((Z - centers[labels]) ** 2)
                            .sum())
            if best is None or inertia < best[0]:
                best = (inertia, labels.copy(),
                        centers.copy())
        _inertia, labels, centers = best
        real_centers = centers * sd + mu if normalize \
            else centers
        # sort clusters by first-channel centre so labels
        # are stable (MATLAB order is arbitrary)
        order = np.argsort(real_centers[:, 0],
                           kind="stable")
        remap = np.empty(k, dtype=int)
        remap[order] = np.arange(k)
        return remap[labels] + 1, real_centers[order]

    def seg_kmeans(name, a, volume):
        need(name, a, 2)
        I = arr_nd(name, a[0], "I")
        k = int_of(name, a[1], "k", lo=1)
        opts = opts_of(name, a[2:], [
            "NormalizeInput", "NumAttempts",
            "MaxIterations", "Threshold"])
        normalize = logical_of(
            name, opts["NormalizeInput"], "NormalizeInput") \
            if "NormalizeInput" in opts else True
        attempts = int_of(name, opts["NumAttempts"],
                          "NumAttempts", lo=1) \
            if "NumAttempts" in opts else 3
        max_iter = int_of(name, opts["MaxIterations"],
                          "MaxIterations", lo=1) \
            if "MaxIterations" in opts else 100
        thresh = scalar_of(name, opts["Threshold"],
                           "Threshold") \
            if "Threshold" in opts else 1e-4
        if thresh <= 0:
            err(name, "Threshold مثبت باشد")
        if volume:
            if I.ndim == 3:
                shape, channels = I.shape, 1
                X = I.reshape(-1, 1)
            elif I.ndim == 4:
                shape = I.shape[:3]
                channels = I.shape[3]
                X = I.reshape(-1, channels)
            else:
                err(name, "V حجم سه‌بعدی باشد")
        else:
            if I.ndim == 2:
                shape, channels = I.shape, 1
                X = I.reshape(-1, 1)
            elif I.ndim == 3:
                shape = I.shape[:2]
                channels = I.shape[2]
                X = I.reshape(-1, channels)
            else:
                err(name, "I تصویر دوبعدی باشد")
        if not np.all(np.isfinite(X)):
            err(name, "I متناهی باشد")
        if k > X.shape[0]:
            err(name, "k از شمار پیکسل‌ها بیشتر است")
        labels, centers = kmeans_core(
            X, k, attempts, max_iter, thresh, normalize)
        L = labels.reshape(shape).astype(float)
        return L, centers

    def b_imsegkmeans(it, a):
        L, centers = seg_kmeans("imsegkmeans", a, False)
        return multi_out(it, [L, centers])

    def b_imsegkmeans3(it, a):
        L, centers = seg_kmeans("imsegkmeans3", a, True)
        return multi_out(it, [L, centers])

    def b_grayconnected(it, a):
        name = "grayconnected"
        need(name, a, 3)
        I = arr_nd(name, a[0], "I", keep_dtype=True)
        if I.ndim != 2:
            err(name, "I تصویر خاکستری دوبعدی باشد")
        r = int_of(name, a[1], "row", lo=1, hi=I.shape[0])
        c = int_of(name, a[2], "column", lo=1, hi=I.shape[1])
        rest = list(a[3:])
        tol = None
        if rest and text_of(rest[0]) is None:
            tol = scalar_of(name, rest[0], "tolerance")
            rest = rest[1:]
        opts = opts_of(name, rest, ["Connectivity"])
        conn = 8
        if "Connectivity" in opts:
            conn = int_of(name, opts["Connectivity"],
                          "Connectivity")
            if conn not in (4, 8):
                err(name, "Connectivity برابر 4 یا 8 باشد")
        vals = I.astype(float)
        if tol is None:
            integer_like = np.issubdtype(I.dtype,
                                         np.integer) or (
                np.all(vals == np.round(vals))
                and vals.max() > 1.0)
            tol = 32.0 if integer_like else 0.1
        if tol < 0:
            err(name, "tolerance نامنفی باشد")
        seed = vals[r - 1, c - 1]
        inside = np.abs(vals - seed) <= tol
        mask = np.zeros(I.shape, dtype=bool)
        stack = [(r - 1, c - 1)]
        mask[r - 1, c - 1] = True
        steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if conn == 8:
            steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        while stack:
            y, x = stack.pop()
            for dy, dx in steps:
                ny, nx = y + dy, x + dx
                if 0 <= ny < I.shape[0] \
                        and 0 <= nx < I.shape[1] \
                        and inside[ny, nx] \
                        and not mask[ny, nx]:
                    mask[ny, nx] = True
                    stack.append((ny, nx))
        return mask

    def gaussian_blur_nd(A, sigma):
        if sigma <= 0:
            return A.copy()
        rad = max(1, int(math.ceil(3 * sigma)))
        x = np.arange(-rad, rad + 1, dtype=float)
        kern = np.exp(-0.5 * (x / sigma) ** 2)
        kern /= kern.sum()
        out = A.astype(float)
        for axis in range(A.ndim):
            pad_width = [(0, 0)] * A.ndim
            pad_width[axis] = (rad, rad)
            padded = np.pad(out, pad_width, mode="edge")
            acc = np.zeros_like(out)
            for i, w in enumerate(kern):
                sl = [slice(None)] * A.ndim
                sl[axis] = slice(i, i + A.shape[axis])
                acc += w * padded[tuple(sl)]
            out = acc
        return out

    def b_gradientweight(it, a):
        name = "gradientweight"
        need(name, a, 1)
        I = arr_nd(name, a[0], "I")
        if I.ndim not in (2, 3):
            err(name, "I تصویر خاکستری یا حجم باشد")
        rest = list(a[1:])
        sigma = 1.0
        if rest and text_of(rest[0]) is None:
            sigma = scalar_of(name, rest[0], "sigma")
            rest = rest[1:]
        opts = opts_of(name, rest,
                       ["RolloffFactor", "WeightCutoff"])
        rolloff = scalar_of(name, opts["RolloffFactor"],
                            "RolloffFactor") \
            if "RolloffFactor" in opts else 3.0
        cutoff = scalar_of(name, opts["WeightCutoff"],
                           "WeightCutoff") \
            if "WeightCutoff" in opts else 0.25
        if sigma <= 0 or rolloff <= 0:
            err(name, "sigma و RolloffFactor مثبت باشند")
        if not (1e-3 <= cutoff <= 1.0):
            err(name, "WeightCutoff در بازهٔ [1e-3,1] باشد")
        smooth = gaussian_blur_nd(I, sigma)
        grads = np.gradient(smooth)
        mag = np.sqrt(sum(g ** 2 for g in grads))
        scale = rolloff * max(float(np.mean(mag)), 1e-300) \
            if np.any(mag > 0) else 1.0
        W = np.exp(-((mag / scale) ** 2))
        W = np.where(W < cutoff, 1e-3, W)
        return W

    def neighbours(idx, shape):
        # idx flat index; yield (flat, step) 4/6-connected
        coords = np.unravel_index(idx, shape)
        for axis in range(len(shape)):
            for delta in (-1, 1):
                c = list(coords)
                c[axis] += delta
                if 0 <= c[axis] < shape[axis]:
                    yield np.ravel_multi_index(
                        tuple(c), shape)

    def dijkstra(cost, seeds, shape):
        # cost: flat per-voxel entry cost (>=0, inf barred)
        dist = np.full(cost.size, np.inf)
        heap = []
        for s in seeds:
            if dist[s] > 0:
                dist[s] = 0.0
                heapq.heappush(heap, (0.0, int(s)))
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            for v in neighbours(u, shape):
                if not np.isfinite(cost[v]):
                    continue
                nd = d + 0.5 * (cost[u] + cost[v]) \
                    if np.isfinite(cost[u]) else np.inf
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, int(v)))
        return dist

    def b_imsegfmm(it, a):
        name = "imsegfmm"
        need(name, a, 3, 5)
        W = arr_nd(name, a[0], "W")
        if W.ndim not in (2, 3):
            err(name, "W آرایهٔ دوبعدی یا سه‌بعدی باشد")
        if np.any(W[~np.isnan(W)] < 0):
            err(name, "W نامنفی باشد")
        if len(a) == 3:
            mask = arr_nd(name, a[1], "mask")
            if mask.shape != W.shape:
                err(name, "mask هم‌اندازهٔ W باشد")
            seeds = np.flatnonzero(mask != 0)
            thresh = scalar_of(name, a[2], "thresh")
        elif len(a) == 4:
            if W.ndim != 2:
                err(name, "صورت C و R برای تصویر دوبعدی است")
            C = vec_of(name, a[1], "C").astype(int)
            R = vec_of(name, a[2], "R").astype(int)
            if C.size != R.size:
                err(name, "C و R هم‌اندازه باشند")
            seeds = (R - 1) * W.shape[1] + (C - 1)
            thresh = scalar_of(name, a[3], "thresh")
        else:
            if W.ndim != 3:
                err(name, "صورت C و R و P برای حجم است")
            C = vec_of(name, a[1], "C").astype(int)
            R = vec_of(name, a[2], "R").astype(int)
            P = vec_of(name, a[3], "P").astype(int)
            if not (C.size == R.size == P.size):
                err(name, "C و R و P هم‌اندازه باشند")
            seeds = np.ravel_multi_index(
                (R - 1, C - 1, P - 1), W.shape)
            thresh = scalar_of(name, a[4], "thresh")
        if not (0.0 <= thresh <= 1.0):
            err(name, "thresh در بازهٔ [0,1] باشد")
        if len(seeds) == 0:
            err(name, "بذر تهی است")
        flat_w = W.ravel()
        cost = np.where((flat_w == 0) | np.isnan(flat_w),
                        np.inf, 1.0 / np.maximum(flat_w,
                                                  1e-300))
        # seeds themselves are reachable even at zero weight
        cost[np.asarray(seeds, dtype=int)] = np.minimum(
            cost[np.asarray(seeds, dtype=int)], 1.0)
        dist = dijkstra(cost, seeds, W.shape)
        finite = dist[np.isfinite(dist)]
        D = dist.copy()
        if finite.size and finite.max() > 0:
            D = np.where(np.isfinite(D),
                         D / finite.max(), np.inf)
        D = D.reshape(W.shape)
        BW = D <= thresh
        return multi_out(it, [BW, D])

    def rgb_to_ycbcr(RGB):
        R, G, B = RGB[:, :, 0], RGB[:, :, 1], RGB[:, :, 2]
        Y = 0.299 * R + 0.587 * G + 0.114 * B
        Cb = -0.168736 * R - 0.331264 * G + 0.5 * B + 0.5
        Cr = 0.5 * R - 0.418688 * G - 0.081312 * B + 0.5
        return np.stack([Y, Cb, Cr], axis=2)

    def b_imseggeodesic(it, a):
        name = "imseggeodesic"
        need(name, a, 3)
        RGB = arr_nd(name, a[0], "RGB")
        if RGB.ndim != 3 or RGB.shape[2] != 3:
            err(name, "RGB تصویر رنگی m-by-n-by-3 باشد")
        rest = list(a[3:])
        scribbles = [arr_nd(name, a[1], "BW1"),
                     arr_nd(name, a[2], "BW2")]
        if rest and text_of(rest[0]) is None:
            scribbles.append(arr_nd(name, rest[0], "BW3"))
            rest = rest[1:]
        opts = opts_of(name, rest,
                       ["AdaptiveChannelWeighting"])
        adaptive = logical_of(
            name, opts["AdaptiveChannelWeighting"],
            "AdaptiveChannelWeighting") \
            if "AdaptiveChannelWeighting" in opts else False
        shape = RGB.shape[:2]
        masks = []
        for i, bw in enumerate(scribbles):
            if bw.shape != shape:
                err(name, f"BW{i + 1} هم‌اندازهٔ RGB باشد")
            masks.append(bw != 0)
        for i in range(len(masks)):
            for j in range(i + 1, len(masks)):
                if np.any(masks[i] & masks[j]):
                    err(name, "scribbleها هم‌پوشانی نداشته "
                        "باشند")
        img = RGB / 255.0 if RGB.max() > 1.5 else RGB
        feats = rgb_to_ycbcr(np.clip(img, 0, 1))
        X = feats.reshape(-1, 3)
        dists = []
        for mask in masks:
            seeds = np.flatnonzero(mask.ravel())
            if len(seeds) == 0:
                err(name, "scribble تهی است")
            samples = X[seeds]
            mu = samples.mean(axis=0)
            var = samples.var(axis=0) + 1e-4
            if adaptive:
                w = 1.0 / var
                w = w / w.mean()
            else:
                w = np.ones(3)
            nll = 0.5 * np.sum(
                w * ((X - mu) ** 2) / var
                + np.log(var), axis=1)
            # entry cost grows with class improbability
            cost = np.exp(np.clip(
                nll - np.min(nll), 0, 30)) - 1.0 + 0.01
            dists.append(dijkstra(cost, seeds, shape))
        D = np.stack(dists, axis=1)
        labels = (np.argmin(D, axis=1) + 1).reshape(shape)
        logits = -D / max(float(np.median(
            D[np.isfinite(D)])), 1e-12)
        logits = logits - logits.max(axis=1, keepdims=True)
        P = np.exp(logits)
        P = P / P.sum(axis=1, keepdims=True)
        P = P.reshape(shape + (len(masks),))
        return multi_out(it, [labels.astype(float), P])

    def signed_distance(mask):
        # exact EDT via scipy when present, else chamfer
        try:
            from scipy import ndimage
            inside = ndimage.distance_transform_edt(mask)
            outside = ndimage.distance_transform_edt(~mask)
            return inside - outside
        except Exception:
            phi = np.where(mask, 1.0, -1.0)
            return gaussian_blur_nd(phi, 1.0)

    def curvature(phi):
        grads = np.gradient(phi)
        norm = np.sqrt(sum(g ** 2 for g in grads)) + 1e-10
        unit = [g / norm for g in grads]
        div = sum(np.gradient(unit[i], axis=i)
                  for i in range(phi.ndim))
        return div, norm

    def b_activecontour(it, a):
        name = "activecontour"
        need(name, a, 2)
        A = arr_nd(name, a[0], "A")
        mask_in = arr_nd(name, a[1], "mask")
        rest = list(a[2:])
        n_iter = 100
        method = "Chan-Vese"
        if rest and text_of(rest[0]) is None \
                and np.asarray(as_array(rest[0])).size == 1:
            n_iter = int_of(name, rest[0], "n", lo=0)
            rest = rest[1:]
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).lower() in (
                        "chan-vese", "edge"):
            method = text_arg(name, rest[0], "method",
                              ["Chan-Vese", "edge"])
            rest = rest[1:]
        opts = opts_of(name, rest,
                       ["SmoothFactor", "ContractionBias"])
        smooth = scalar_of(name, opts["SmoothFactor"],
                           "SmoothFactor") \
            if "SmoothFactor" in opts else \
            (0.0 if method == "Chan-Vese" else 1.0)
        bias = scalar_of(name, opts["ContractionBias"],
                         "ContractionBias") \
            if "ContractionBias" in opts else 0.0
        if smooth < 0:
            err(name, "SmoothFactor نامنفی باشد")
        colour = A.ndim == 3 and mask_in.ndim == 2
        if colour:
            if method == "edge":
                err(name, "روش edge برای تصویر رنگی نیست")
            if A.shape[:2] != mask_in.shape:
                err(name, "mask هم‌اندازهٔ A باشد")
            channels = [A[:, :, c] for c in range(A.shape[2])]
            shape = A.shape[:2]
        else:
            if A.ndim not in (2, 3):
                err(name, "A تصویر دوبعدی یا حجم باشد")
            if mask_in.shape != A.shape:
                err(name, "mask هم‌اندازهٔ A باشد")
            channels = [A]
            shape = A.shape
        mask = mask_in != 0
        if not np.any(mask) or np.all(mask):
            return mask.copy()
        phi = signed_distance(mask)
        # edge indicator from gradient magnitude
        if method == "edge":
            img = channels[0]
            gmag = np.sqrt(sum(
                g ** 2 for g in np.gradient(
                    gaussian_blur_nd(img, 1.0))))
            scale = float(gmag.max()) or 1.0
            g = np.exp(-((gmag / (0.3 * scale)) ** 2))
        history = []
        unchanged = 0
        for step in range(n_iter):
            kappa, gnorm = curvature(phi)
            inside = phi > 0
            if not np.any(inside) or np.all(inside):
                break
            if method == "Chan-Vese":
                force = np.zeros(shape)
                for ch in channels:
                    c1 = ch[inside].mean()
                    c2 = ch[~inside].mean()
                    span = max(float(ch.max() - ch.min()),
                               1e-12)
                    force += ((ch - c2) ** 2
                              - (ch - c1) ** 2) / span ** 2
                speed = force / len(channels) \
                    + smooth * kappa - bias
            else:
                speed = g * (smooth * kappa - 1.0 - bias)
            # sign-preserving speed normalisation: the
            # sparse-field evolution in MATLAB moves the
            # contour by sign, not raw force magnitude
            if method == "Chan-Vese":
                peak = max(float(np.max(np.abs(speed))),
                           1e-12)
                speed = np.tanh(speed / (0.1 * peak))
            phi = phi + 0.25 * speed * gnorm
            if (step + 1) % 20 == 0:
                phi = signed_distance(phi > 0)
            current = phi > 0
            if history and np.array_equal(current,
                                          history[-1]):
                unchanged += 1
                if unchanged >= 80:
                    break
            else:
                unchanged = 0
            history.append(current.copy())
            if len(history) > 2:
                history.pop(0)
        return phi > 0

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("medicalVolume", b_medical_volume,
        "medVol = medicalVolume(source)\n"
        "حجم پزشکی از پوشهٔ DICOM یا پروندهٔ DICOM/NIfTI با "
        "Voxels و VolumeGeometry و VoxelSpacing.\n"
        "مثال: f=[tempname '.nii']; niftiwrite(ones(4,5,6),f);"
        " mv=medicalVolume(f); s=mv.NumTransverseSlices; "
        "delete(f)")
    reg("medicalref3d", b_medicalref3d,
        "R = medicalref3d(volumeSize,tform) یا "
        "(volumeSize,position,pixelSpacing,cosines)\n"
        "ارجاع فضایی حجم پزشکی با VolumeSize و Position و "
        "PixelSpacing و PatientCoordinateSystem.\n"
        "مثال: R=medicalref3d([4 5 6],affinetform3d(eye(4)));"
        " s=R.VolumeSize(3)")
    reg("extractSlice", b_extract_slice,
        "[slice,position,spacings] = "
        "extractSlice(medVol,slice,direction)\n"
        "برش transverse یا coronal یا sagittal از حجم پزشکی.\n"
        "مثال: f=[tempname '.nii']; "
        "niftiwrite(reshape(1:120,4,5,6),f); "
        "mv=medicalVolume(f); "
        "[sl,pos,sp]=extractSlice(mv,3,'transverse'); "
        "s=sl(1,1); delete(f)", (-1, 3))
    reg("sliceLimits", b_slice_limits,
        "[XLim,YLim,ZLim] = sliceLimits(medVol,slice,"
        "direction)\n"
        "کران‌های برش در مختصات بیمار.\n"
        "مثال: f=[tempname '.nii']; niftiwrite(ones(4,5,6),f);"
        " mv=medicalVolume(f); "
        "[x,y,z]=sliceLimits(mv,3,'transverse'); s=x(2); "
        "delete(f)", (-1, 3))
    reg("sliceCorners", b_slice_corners,
        "xyz = sliceCorners(medVol,slice,direction)\n"
        "مختصات چهار گوشهٔ برش، ماتریس 4x3 ساعتگرد از بالا-چپ.\n"
        "مثال: f=[tempname '.nii']; niftiwrite(ones(4,5,6),f);"
        " mv=medicalVolume(f); "
        "xyz=sliceCorners(mv,2,'coronal'); s=xyz(1,1); "
        "delete(f)")
    reg("intrinsicToWorldMapping", b_intrinsic_mapping,
        "tform = intrinsicToWorldMapping(R)\n"
        "تبدیل آفین از مختصات ذاتی به مختصات بیمار.\n"
        "مثال: R=medicalref3d([4 5 6],affinetform3d(eye(4)));"
        " t=intrinsicToWorldMapping(R); s=t.A(1,1)")
    reg("oneSliceIntrinsicToWorldMapping",
        b_one_slice_mapping,
        "tform = oneSliceIntrinsicToWorldMapping(R,slice)\n"
        "تبدیل آفین برش slice از ذاتی به بیمار.\n"
        "مثال: R=medicalref3d([4 5 6],affinetform3d(eye(4)));"
        " t=oneSliceIntrinsicToWorldMapping(R,3); s=t.A(3,4)")
    reg("dicomwrite", b_dicomwrite,
        "status = dicomwrite(X,filename[,meta][,Name,Value])\n"
        "نوشتن تصویر DICOM؛ VR پیش‌فرض implicit و Endian "
        "پیش‌فرض ieee-le.\n"
        "مثال: f=[tempname '.dcm']; "
        "dicomwrite(uint16([1 2;3 4]),f,'Modality','CT'); "
        "s=exist(f,'file'); delete(f)")
    reg("dicomread", b_dicomread,
        "X = dicomread(filename|info[,frames])\n"
        "خواندن دادهٔ پیکسل DICOM.\n"
        "مثال: f=[tempname '.dcm']; "
        "dicomwrite(uint16([1 2;3 4]),f); X=dicomread(f); "
        "s=double(X(2,2)); delete(f)")
    reg("dicominfo", b_dicominfo,
        "info = dicominfo(filename)\n"
        "فرادادهٔ DICOM به صورت ساختار.\n"
        "مثال: f=[tempname '.dcm']; "
        "dicomwrite(uint16(ones(4,5)),f,'Modality','CT'); "
        "info=dicominfo(f); s=info.Rows; delete(f)")
    reg("dicomCollection", b_dicom_collection,
        "collection = dicomCollection(folder[,"
        "'IncludeSubfolders',tf])\n"
        "جدول سری‌های DICOM پوشه.\n"
        "مثال: d=tempname; mkdir(d); "
        "dicomwrite(uint16(ones(4,5)),fullfile(d,'a.dcm'),"
        "'SeriesInstanceUID','1.2.3'); "
        "c=dicomCollection(d); s=c.Rows(1); "
        "delete(fullfile(d,'a.dcm')); rmdir(d)")
    reg("dicomreadVolume", b_dicomread_volume,
        "[V,spatial,dim] = dicomreadVolume(source)\n"
        "حجم چهاربعدی از مجموعهٔ DICOM.\n"
        "مثال: d=tempname; mkdir(d); "
        "dicomwrite(uint16(ones(4,5)),fullfile(d,'a.dcm'),"
        "'InstanceNumber',1); "
        "dicomwrite(uint16(2*ones(4,5)),fullfile(d,'b.dcm'),"
        "'InstanceNumber',2); [V,sp,dim]=dicomreadVolume(d); "
        "s=dim(4); delete(fullfile(d,'a.dcm')); "
        "delete(fullfile(d,'b.dcm')); rmdir(d)", (-1, 3))
    reg("dicomlookup", b_dicomlookup,
        "name = dicomlookup(group,element) و "
        "[group,element] = dicomlookup(name)\n"
        "جست‌وجو در فرهنگ دادهٔ DICOM.\n"
        "مثال: s=dicomlookup('7FE0','0010')", (-1, 2))
    reg("dicomuid", b_dicomuid,
        "uid = dicomuid()\n"
        "شناسهٔ یکتای سراسری DICOM.\n"
        "مثال: u=dicomuid(); s=numel(u)")
    reg("dicomanon", b_dicomanon,
        "dicomanon(file_in,file_out[,'keep',fields]"
        "[,'update',attrs])\n"
        "بی‌نام‌سازی پروندهٔ DICOM.\n"
        "مثال: f=[tempname '.dcm']; g=[tempname '.dcm']; "
        "dicomwrite(uint16(ones(4,5)),f,'PatientName','X'); "
        "dicomanon(f,g); info=dicominfo(g); "
        "s=numel(info.PatientName); delete(f); delete(g)")
    reg("dicomdict", b_dicomdict,
        "dictionary = dicomdict('get'|'factory') و "
        "dicomdict('set',dictionary)\n"
        "فرهنگ دادهٔ فعال DICOM.\n"
        "مثال: s=dicomdict('get')")
    reg("niftiwrite", b_niftiwrite,
        "niftiwrite(V,filename[,info][,Name,Value])\n"
        "نوشتن حجم NIfTI؛ Combined و Endian و Version.\n"
        "مثال: f=[tempname '.nii']; niftiwrite(ones(4,5,6),f);"
        " s=exist(f,'file'); delete(f)")
    reg("niftiread", b_niftiread,
        "V = niftiread(filename|info)\n"
        "خواندن حجم NIfTI.\n"
        "مثال: f=[tempname '.nii']; "
        "niftiwrite(reshape(1:120,4,5,6),f); V=niftiread(f); "
        "s=V(1,1,1); delete(f)")
    reg("niftiinfo", b_niftiinfo,
        "info = niftiinfo(filename)\n"
        "فرادادهٔ NIfTI با ImageSize و PixelDimensions و "
        "Datatype و Transform.\n"
        "مثال: f=[tempname '.nii']; niftiwrite(ones(4,5,6),f);"
        " info=niftiinfo(f); s=info.ImageSize(3); delete(f)")
    reg("analyze75info", b_analyze75info,
        "info = analyze75info(filename[,'ByteOrder',order])\n"
        "فرادادهٔ مجموعهٔ Analyze 7.5 از پروندهٔ .hdr.\n"
        "مثال: f=tempname; niftiwrite(ones(4,5,6),f,"
        "'Combined',false); info=analyze75info(f); "
        "s=info.Dimensions(3); delete([f '.hdr']); "
        "delete([f '.img'])")
    reg("analyze75read", b_analyze75read,
        "X = analyze75read(info|filename)\n"
        "خواندن دادهٔ Analyze 7.5 از پروندهٔ .img.\n"
        "مثال: f=tempname; "
        "niftiwrite(reshape(1:120,4,5,6),f,'Combined',false);"
        " X=analyze75read(f); s=X(1,1,1); "
        "delete([f '.hdr']); delete([f '.img'])")
    reg("imsegkmeans", b_imsegkmeans,
        "[L,centers] = imsegkmeans(I,k[,Name,Value])\n"
        "بخش‌بندی تصویر با k-means؛ NormalizeInput پیش‌فرض "
        "true و NumAttempts پیش‌فرض 3.\n"
        "مثال: I=[zeros(10,10) ones(10,10)]; "
        "[L,C]=imsegkmeans(I,2); s=C(2,1)", (-1, 2))
    reg("imsegkmeans3", b_imsegkmeans3,
        "[L,centers] = imsegkmeans3(V,k[,Name,Value])\n"
        "بخش‌بندی حجم با k-means.\n"
        "مثال: V=zeros(6,6,6); V(2:5,2:5,2:5)=1; "
        "[L,C]=imsegkmeans3(V,2); s=C(2,1)", (-1, 2))
    reg("grayconnected", b_grayconnected,
        "BW = grayconnected(I,row,column[,tolerance])\n"
        "ناحیهٔ همبند هم‌شدت با flood-fill؛ tolerance پیش‌فرض "
        "32 صحیح و 0.1 شناور.\n"
        "مثال: I=zeros(10,10); I(3:6,3:6)=100; "
        "BW=grayconnected(I,4,4,10); s=sum(BW(:))")
    reg("activecontour", b_activecontour,
        "BW = activecontour(A,mask[,n][,method][,Name,Value])\n"
        "بخش‌بندی با کانتور فعال؛ n پیش‌فرض 100 و method "
        "پیش‌فرض Chan-Vese.\n"
        "مثال: A=zeros(30,30); A(10:20,10:20)=1; "
        "m=zeros(30,30); m(13:17,13:17)=1; "
        "BW=activecontour(A,m,300); s=sum(BW(:))")
    reg("imsegfmm", b_imsegfmm,
        "[BW,D] = imsegfmm(W,mask,thresh) یا "
        "(W,C,R,thresh) یا (W,C,R,P,thresh)\n"
        "بخش‌بندی fast marching؛ thresh در [0,1].\n"
        "مثال: W=ones(20,20); m=zeros(20,20); m(10,10)=1; "
        "[BW,D]=imsegfmm(W,m,0.01); s=sum(BW(:))", (-1, 2))
    reg("imseggeodesic", b_imseggeodesic,
        "[L,P] = imseggeodesic(RGB,BW1,BW2[,BW3][,Name,Value])"
        "\nبخش‌بندی رنگی ژئودزیک با scribbleها.\n"
        "مثال: RGB=zeros(20,20,3); RGB(:,11:20,1)=1; "
        "b1=zeros(20,20); b1(9:11,2:4)=1; "
        "b2=zeros(20,20); b2(9:11,17:19)=1; "
        "[L,P]=imseggeodesic(RGB,b1,b2); s=L(10,18)",
        (-1, 2))
    reg("gradientweight", b_gradientweight,
        "W = gradientweight(I[,sigma][,Name,Value])\n"
        "وزن پیکسل از گرادیان؛ RolloffFactor و WeightCutoff.\n"
        "مثال: W=gradientweight(ones(10,10),1.5,"
        "'RolloffFactor',3,'WeightCutoff',0.25); s=W(1,1)")
    return S
