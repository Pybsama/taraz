"""گام ۵۷۴ — ماندهٔ مستند Lidar Toolbox (لاین ۲).

هستهٔ لیدار پیش‌تر پوشش یافته بود (گام ۴۶۶ و بستن نقص‌هایش
در گام ۴۶۹): pointCloud و pcdownsample و pcdenoise و
pcnormals و pcfitplane و pcfitsphere و pcfitcylinder و
pcsegdist و pcmerge و pctransform و rigidtform3d و
affinetform3d و pcwrite و pcread و removeInvalidPoints و
findPointsInROI و select و pcshow و pcregistericp و
pcregisterndt و pcregistercpd و pcorganize و lidarParameters
و pc2scan و pcfitcuboid و segmentGroundFromLidarData و pccat
و pcalign و pcmedian و pcbin و blockedPointCloud و lidarScan
و getblock و gather در آغاز لاین builtin بودند (۴٬۴۹۶ نام)
و دست نخوردند. این گام ماندهٔ مستند و غایب را می‌سازد:
planeModel و sphereModel و cylinderModel و cuboidModel و
findNearestNeighbors و extractFPFHFeatures و
extractEigenFeatures و pcmatchfeatures و pcshowMatchedFeatures
و pcshowpair و scanContextDescriptor و lasFileReader و
lasFileWriter و readPointCloud و writePointCloud و
lidarPointAttributes و estimateLidarCameraTransform و
projectLidarPointsOnImage و fuseCameraToLidar و
bboxCameraToLidar و bboxLidarToCamera و
detectRectangularPlanePoints و lidarCameraCalibrator و
pcplayer و pcviewer و pcfitcuboidalign و estgeotform3d و
showShape.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: planeModel
با بردار 1x4 پارامتر و Normal نانرمال‌شده و مثال cuboidModel
با Parameters برابر [11.4873 8.5997 -1.6138 3.6713 1.3220
1.7576 0 0 0.9999] و Center و Dimensions و Orientation
درجه‌ای؛ findNearestNeighbors با (ptCloud,point,K) و صورت
camMatrix و گزینه‌های Sort و MaxLeafChecks و خروجی ستونی
indices و dists؛ lasFileWriter با PointDataFormat پیش‌فرض 3
و قالب‌های 0 و 1 و 2 و 3 و 6 و 7 و 8 و XYZScale و XYZOffset
و پسوند پیش‌فرض .laz و پشتیبانی تا LAS 1.4 و فقط ابر
ناسازمان‌یافته؛ readPointCloud با Classification و خروجی
دوم lidarPointAttributes و writePointCloud با سه ورودی؛
estimateLidarCameraTransform با ptCloudPlanes و imageCorners
به صورت 4x2xP یا 4x3xP و intrinsics و Lidar3DCorners و
خروجی tform و errors؛ projectLidarPointsOnImage با
(ptCloudIn|worldPoints,intrinsics,tform) و ImageSize و
[imPts,indices]؛ fuseCameraToLidar با
(I,ptCloud,intrinsics,cameraToLidarTform)؛ bboxCameraToLidar
با (bboxesCamera,ptCloudIn,intrinsics,tform) و ClusterThreshold
پیش‌فرض 1 و خروجی N-by-9 و indices و boxesUsed؛
bboxLidarToCamera با (bboxesLidar,intrinsics,tform[,L]) و
ProjectedCuboid و خروجی M-by-4 به صورت [x y width height]؛
detectRectangularPlanePoints با planeDimensions میلی‌متری و
MinDistance و ROI و RemoveGround و خروجی ptCloudPlanes و
ptCloudUsed و indicesCell؛ estgeotform3d با MaxDistance
پیش‌فرض 1.5 و MaxNumTrials پیش‌فرض 1000 و
[tform,inlierIndex,status] و قرارداد premultiply؛ و
extractFPFHFeatures و pcmatchfeatures با Method و
pcshowMatchedFeatures و pcshowpair و pcplayer و pcviewer و
scanContextDescriptor و extractEigenFeatures و showShape و
pcfitcuboidalign از فهرست‌های رسمی توابع. شیءها ساختار
خانه‌اند با میدان LidarClass574؛ LAS واقعی با سرآیند
227 بایتی و قالب‌های نقطهٔ 0 تا 3 و 6 تا 8 نوشته و خوانده
می‌شود. ثبت با glob خودکار ext_*.py در mr.py است؛ mr.py و
aot.py دست نخوردند و هیچ نام موجودی override نمی‌شود.
شاهد فازینگ در test_fuzz574.py و گزارش fuzz574-fa.md است.
"""

import math
import os
import struct as _st
import time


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
    cat = "لیدار"
    CLS = "LidarClass574"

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

    # ---------- point cloud / tform / intrinsics ----------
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
        pairs.append(("IsOrganized",
                      np.array([[False]])))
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

    def points_of(name, v, what="نقطه‌ها"):
        f = fields_of(v)
        if f is not None and "Location" in f:
            return cloud_of(name, v, what)[1]
        a = arr(name, v, what)
        if a.ndim == 3 and a.shape[2] == 3:
            return a.reshape(-1, 3)
        if a.ndim != 2 or a.shape[1] != 3:
            err(name, f"{what} ماتریس Mx3 باشد")
        return a

    def tform_struct(A, cls="rigidtform3d"):
        A = np.asarray(A, dtype=float)
        return struct_of([
            ("Rotation", A[:3, :3].copy()),
            ("Translation", row(A[:3, 3])),
            ("A", A.copy()),
            ("TformClass", cls),
        ])

    def affine_of(name, v, what="tform"):
        f = fields_of(v)
        if f is not None and "A" in f:
            A = arr(name, f["A"], what + ".A")
        elif f is not None and "Rotation" in f:
            R = arr(name, f["Rotation"], what + ".Rotation")
            t = vec(name, f.get("Translation", [0, 0, 0]),
                    what + ".Translation", 3)
            A = np.eye(4)
            A[:3, :3] = R
            A[:3, 3] = t
            return A
        else:
            A = arr(name, v, what)
        if A.shape != (4, 4):
            err(name, f"{what} شیء rigidtform3d باشد")
        return A

    def apply_A(A, pts):
        pts = np.asarray(pts, dtype=float).reshape(-1, 3)
        return pts @ A[:3, :3].T + A[:3, 3]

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

    def project(name, pts_cam, fl, pp, size):
        z = pts_cam[:, 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = fl[0] * pts_cam[:, 0] / z + pp[0]
            v = fl[1] * pts_cam[:, 1] / z + pp[1]
        keep = (z > 0) & np.isfinite(u) & np.isfinite(v)
        if size is not None:
            keep &= (u >= 0.5) & (u <= size[1] + 0.5) \
                & (v >= 0.5) & (v <= size[0] + 0.5)
        return np.column_stack([u, v]), keep

    def kabsch(src, dst, similarity=False):
        src = np.asarray(src, dtype=float)
        dst = np.asarray(dst, dtype=float)
        cs, cd = src.mean(0), dst.mean(0)
        X, Y = src - cs, dst - cd
        U, S, Vt = np.linalg.svd(X.T @ Y)
        D = np.diag([1.0, 1.0,
                     np.sign(np.linalg.det(Vt.T @ U.T))])
        R = Vt.T @ D @ U.T
        scale = 1.0
        if similarity:
            var = float((X ** 2).sum())
            scale = float((S * np.diag(D)).sum() / var) \
                if var > 0 else 1.0
        A = np.eye(4)
        A[:3, :3] = scale * R
        A[:3, 3] = cd - scale * R @ cs
        return A

    def euler_R(deg):
        x, y, z = np.deg2rad(np.asarray(deg, dtype=float))
        Rx = np.array([[1, 0, 0],
                       [0, math.cos(x), -math.sin(x)],
                       [0, math.sin(x), math.cos(x)]])
        Ry = np.array([[math.cos(y), 0, math.sin(y)],
                       [0, 1, 0],
                       [-math.sin(y), 0, math.cos(y)]])
        Rz = np.array([[math.cos(z), -math.sin(z), 0],
                       [math.sin(z), math.cos(z), 0],
                       [0, 0, 1]])
        return Rz @ Ry @ Rx

    # ---------- models ----------
    def model_struct(cls, params, extra):
        pairs = [("Parameters", row(params))]
        pairs += extra
        pairs.append(("ModelClass", cls))
        pairs.append((CLS, cls))
        return struct_of(pairs)

    def b_plane_model(it, a):
        name = "planeModel"
        need(name, a, 1, 1)
        p = vec(name, a[0], "parameters", 4)
        if np.linalg.norm(p[:3]) == 0:
            err(name, "Normal ناصفر باشد")
        return model_struct(name, p,
                            [("Normal", row(p[:3]))])

    def b_sphere_model(it, a):
        name = "sphereModel"
        need(name, a, 1, 1)
        p = vec(name, a[0], "parameters", 4)
        if p[3] <= 0:
            err(name, "Radius مثبت باشد")
        return model_struct(name, p,
                            [("Center", row(p[:3])),
                             ("Radius",
                              np.array([[p[3]]]))])

    def b_cylinder_model(it, a):
        name = "cylinderModel"
        need(name, a, 1, 3)
        p = vec(name, a[0], "parameters")
        if p.size not in (7, 8):
            err(name, "parameters بردار 7تایی باشد")
        o = opts_of(name, a[1:], ["Height"])
        height = float(p[7]) if p.size == 8 else 0.0
        if "Height" in o:
            height = scalar(name, o["Height"], "Height")
        if p[6] <= 0 or np.linalg.norm(p[3:6]) == 0 \
                or height < 0:
            err(name, "Radius و Height نامنفی و "
                "Orientation ناصفر باشد")
        return model_struct(name, p[:7], [
            ("Center", row(p[:3])),
            ("Orientation", row(p[3:6])),
            ("Radius", np.array([[p[6]]])),
            ("Height", np.array([[height]]))])

    def b_cuboid_model(it, a):
        name = "cuboidModel"
        need(name, a, 1, 1)
        p = vec(name, a[0], "params", 9)
        if np.any(p[3:6] <= 0):
            err(name, "Dimensions مثبت باشد")
        return model_struct(name, p, [
            ("Center", row(p[:3])),
            ("Dimensions", row(p[3:6])),
            ("Orientation", row(p[6:9]))])

    def b_pcfitcuboidalign(it, a):
        name = "pcfitcuboidalign"
        need(name, a, 1, 2)
        _, loc = cloud_of(name, a[0])
        if len(a) == 2:
            idx = vec(name, a[1], "indices").astype(int)
            if np.any(idx < 1) or np.any(idx > len(loc)):
                err(name, "indices در بازهٔ ابر باشد")
            loc = loc[idx - 1]
        loc = loc[np.all(np.isfinite(loc), axis=1)]
        if not len(loc):
            err(name, "ابر نقطهٔ متناهی ندارد")
        lo, hi = loc.min(0), loc.max(0)
        p = np.concatenate([(lo + hi) / 2, hi - lo,
                            [0.0, 0.0, 0.0]])
        return model_struct("cuboidModel", p, [
            ("Center", row(p[:3])),
            ("Dimensions", row(p[3:6])),
            ("Orientation", row(p[6:9]))])

    # ---------- neighbours / features ----------
    def b_find_nearest(it, a):
        name = "findNearestNeighbors"
        need(name, a, 3, 7)
        _, loc = cloud_of(name, a[0])
        q = arr(name, a[1], "point")
        if q.size == 3:
            q = q.reshape(1, 3)
        elif q.ndim != 2 or q.shape[1] != 3:
            err(name, "point بردار [x y z] باشد")
        k = int_of(name, a[2], "K", 1)
        rest = list(a[3:])
        if rest and text_of(rest[0]) is None \
                and fields_of(rest[0]) is None:
            cam = arr(name, rest[0], "camMatrix")
            if cam.shape != (4, 3):
                err(name, "camMatrix ماتریس 4x3 باشد")
            rest = rest[1:]
        o = opts_of(name, rest, ["Sort", "MaxLeafChecks"])
        sort = logical(name, o["Sort"], "Sort") \
            if "Sort" in o else True
        if "MaxLeafChecks" in o:
            mlc = scalar(name, o["MaxLeafChecks"],
                         "MaxLeafChecks")
            if mlc <= 0:
                err(name, "MaxLeafChecks مثبت باشد")
        if k > len(loc):
            err(name, "K از شمار نقطه‌ها بیشتر است")
        idx_out, dist_out = [], []
        for point in q:
            d = np.linalg.norm(loc - point, axis=1)
            order = np.lexsort((np.arange(len(loc)), d))
            sel = order[:k]
            if not sort:
                sel = np.sort(sel)
            idx_out.append(sel + 1)
            dist_out.append(d[sel])
        idx = np.asarray(idx_out, dtype=float)
        dist = np.asarray(dist_out, dtype=float)
        if len(q) == 1:
            idx, dist = idx.T, dist.T
        return multi_out(it, [idx, dist])

    def normals_of(loc, given=None, k=10):
        if given is not None:
            n = np.asarray(given, dtype=float).reshape(-1, 3)
            if len(n) == len(loc) and np.all(
                    np.isfinite(n)):
                ln = np.linalg.norm(n, axis=1,
                                     keepdims=True)
                return n / np.maximum(ln, 1e-300)
        n = np.zeros_like(loc)
        kk = min(k + 1, len(loc))
        for i, p in enumerate(loc):
            d = np.linalg.norm(loc - p, axis=1)
            sel = np.argsort(d, kind="stable")[:kk]
            X = loc[sel] - loc[sel].mean(0)
            if len(sel) < 3 or np.all(X == 0):
                n[i] = [0, 0, 1]
                continue
            _, _, vt = np.linalg.svd(X, full_matrices=False)
            v = vt[-1]
            if np.dot(v, -p) < 0:
                v = -v
            n[i] = v / max(np.linalg.norm(v), 1e-300)
        return n

    def b_fpfh(it, a):
        name = "extractFPFHFeatures"
        need(name, a, 1, 5)
        f, loc = cloud_of(name, a[0])
        rest = list(a[1:])
        indices = None
        if rest and text_of(rest[0]) is None:
            indices = vec(name, rest[0],
                          "indices").astype(int)
            rest = rest[1:]
        o = opts_of(name, rest,
                    ["NumNeighbors", "Radius"])
        knn = int_of(name, o["NumNeighbors"],
                     "NumNeighbors", 1) \
            if "NumNeighbors" in o else 30
        radius = scalar(name, o["Radius"], "Radius") \
            if "Radius" in o else None
        if radius is not None and radius <= 0:
            err(name, "Radius مثبت باشد")
        finite = np.all(np.isfinite(loc), axis=1)
        if not np.all(finite):
            loc = loc[finite]
        if len(loc) < 2:
            err(name, "ابر دست‌کم دو نقطه می‌خواهد")
        normals = normals_of(loc, f.get("Normal"))
        neigh = []
        for i, p in enumerate(loc):
            d = np.linalg.norm(loc - p, axis=1)
            if radius is not None:
                sel = np.where((d > 0) & (d <= radius))[0]
            else:
                sel = np.argsort(d, kind="stable")[1:knn + 1]
                sel = sel[d[sel] > 0]
            neigh.append((sel, d[sel]))
        spfh = np.zeros((len(loc), 33))
        for i, (sel, dist) in enumerate(neigh):
            if not len(sel):
                continue
            for j in sel:
                dvec = loc[j] - loc[i]
                dvec = dvec / np.linalg.norm(dvec)
                na, nb, dd = normals[i], normals[j], dvec
                if abs(np.dot(nb, dd)) > abs(np.dot(na, dd)):
                    na, nb, dd = nb, na, -dd
                u = na
                v = np.cross(u, dd)
                nv = np.linalg.norm(v)
                if nv < 1e-12:
                    continue
                v = v / nv
                w = np.cross(u, v)
                alpha = float(np.dot(v, nb))
                phi = float(np.dot(u, dd))
                theta = math.atan2(float(np.dot(w, nb)),
                                   float(np.dot(u, nb)))
                bins = [min(10, max(0, int((alpha + 1)
                                           / 2 * 11))),
                        min(10, max(0, int((phi + 1)
                                           / 2 * 11))),
                        min(10, max(0, int((theta + math.pi)
                                           / (2 * math.pi)
                                           * 11)))]
                for g, b in enumerate(bins):
                    spfh[i, g * 11 + b] += 1.0
            for g in range(3):
                s = spfh[i, g * 11:(g + 1) * 11].sum()
                if s > 0:
                    spfh[i, g * 11:(g + 1) * 11] /= s
        feat = spfh.copy()
        for i, (sel, dist) in enumerate(neigh):
            if len(sel):
                feat[i] += (spfh[sel] / dist[:, None]) \
                    .sum(0) / len(sel)
        for g in range(3):
            s = feat[:, g * 11:(g + 1) * 11].sum(
                axis=1, keepdims=True)
            feat[:, g * 11:(g + 1) * 11] = np.where(
                s > 0, feat[:, g * 11:(g + 1) * 11]
                / np.maximum(s, 1e-300), 0.0)
        if indices is not None:
            if np.any(indices < 1) \
                    or np.any(indices > len(feat)):
                err(name, "indices در بازهٔ ابر باشد")
            feat = feat[indices - 1]
        return feat

    def b_eigen_features(it, a):
        name = "extractEigenFeatures"
        need(name, a, 2, 2)
        _, loc = cloud_of(name, a[0])
        labels = vec(name, a[1], "labels")
        if len(labels) != len(loc):
            err(name, "labels هم‌طول ابر باشد")
        segs = sorted(set(labels[labels > 0].astype(int)))
        if not segs:
            err(name, "برچسب مثبت نیست")
        fields = ["Feature", "Centroid", "Eigenvalues",
                  CLS]
        data = []
        for s in segs:
            pts = loc[labels == s]
            cen = pts.mean(0)
            X = pts - cen
            cov = X.T @ X / max(len(pts), 1)
            ev = np.linalg.eigvalsh(cov)[::-1]
            ev = np.maximum(ev, 0.0)
            l1, l2, l3 = ev
            eps = 1e-300
            feat = np.array([
                (l1 - l2) / max(l1, eps),
                (l2 - l3) / max(l1, eps),
                l3 / max(l1, eps),
                (max(l1 * l2 * l3, 0.0)) ** (1 / 3),
                (l1 - l3) / max(l1, eps),
                -sum((e / max(ev.sum(), eps))
                     * math.log(e / max(ev.sum(), eps))
                     for e in ev if e > 0),
                ev.sum(),
                l3 / max(ev.sum(), eps)])
            data.append({"Feature": row(feat),
                         "Centroid": row(cen),
                         "Eigenvalues": row(ev),
                         CLS: "eigenFeature"})
        return StructArray(fields, [data])

    def feature_matrix(name, v, what):
        f = fields_of(v)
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

    def b_pcmatch(it, a):
        name = "pcmatchfeatures"
        need(name, a, 4, 10)
        f1 = feature_matrix(name, a[0], "features1")
        f2 = feature_matrix(name, a[1], "features2")
        cloud_of(name, a[2], "ptCloud1")
        cloud_of(name, a[3], "ptCloud2")
        if f1.shape[1] != f2.shape[1]:
            err(name, "بعد ویژگی‌ها یکسان باشد")
        o = opts_of(name, a[4:], ["Method", "MatchThreshold",
                                  "RejectRatio", "MaxRatio"])
        method = text_arg(name, o.get("Method", "Exhaustive"),
                          "Method",
                          ["Exhaustive", "Approximate"])
        threshold = scalar(name, o["MatchThreshold"],
                           "MatchThreshold") \
            if "MatchThreshold" in o else None
        ratio = 0.95
        for key in ("RejectRatio", "MaxRatio"):
            if key in o:
                ratio = scalar(name, o[key], key)
        if not 0 < ratio <= 1:
            err(name, "RejectRatio در (0,1] باشد")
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
            if threshold is not None \
                    and D[i, j] > threshold:
                continue
            pairs.append([i + 1, j + 1])
            scores.append(D[i, j])
        pairs_a = np.asarray(pairs, dtype=float) \
            .reshape(-1, 2)
        return multi_out(it, [pairs_a, col(scores)])

    def axes_struct(kind, counts, limits):
        pairs = [(CLS, kind),
                 ("Count", row(counts))]
        for ax, lim in zip("XYZ", limits):
            pairs.append((ax + "Limits", row(lim)))
        return struct_of(pairs)

    def limits_of(loc):
        if not len(loc):
            return [[0, 1]] * 3
        return [[float(loc[:, i].min()),
                 float(loc[:, i].max())] for i in range(3)]

    def b_pcshowpair(it, a):
        name = "pcshowpair"
        need(name, a, 2, 8)
        _, l1 = cloud_of(name, a[0], "ptCloud1")
        _, l2 = cloud_of(name, a[1], "ptCloud2")
        opts_of(name, a[2:], ["MarkerSize", "VerticalAxis",
                              "VerticalAxisDir", "Axes"])
        both = np.vstack([l1, l2]) if len(l1) + len(l2) \
            else np.zeros((0, 3))
        return axes_struct("axes", [len(l1), len(l2)],
                           limits_of(both))

    def b_pcshow_matched(it, a):
        name = "pcshowMatchedFeatures"
        need(name, a, 4, 10)
        counts, locs = [], []
        for i in range(4):
            if isinstance(a[i], StructArray) \
                    and "Centroid" in a[i].fields:
                cents = [np.asarray(c["Centroid"],
                                    dtype=float).ravel()
                         for r in a[i].data for c in r]
                loc = np.asarray(cents).reshape(-1, 3)
            else:
                _, loc = cloud_of(name, a[i],
                                  f"ورودی {i + 1}")
            counts.append(len(loc))
            locs.append(loc)
        opts_of(name, a[4:], ["Method", "MarkerSize",
                              "VerticalAxis", "Axes"])
        both = np.vstack(locs) if sum(counts) \
            else np.zeros((0, 3))
        return axes_struct("axes", counts, limits_of(both))

    def b_scan_context(it, a):
        name = "scanContextDescriptor"
        need(name, a, 1, 7)
        _, loc = cloud_of(name, a[0])
        o = opts_of(name, a[1:], ["NumRingBins",
                                  "NumSectorBins",
                                  "MaxRadius"])
        rings = int_of(name, o["NumRingBins"],
                       "NumRingBins", 1) \
            if "NumRingBins" in o else 20
        sectors = int_of(name, o["NumSectorBins"],
                         "NumSectorBins", 1) \
            if "NumSectorBins" in o else 60
        r = np.hypot(loc[:, 0], loc[:, 1])
        max_r = scalar(name, o["MaxRadius"], "MaxRadius") \
            if "MaxRadius" in o else \
            (float(r.max()) if len(r) else 1.0)
        if max_r <= 0:
            err(name, "MaxRadius مثبت باشد")
        desc = np.zeros((rings, sectors))
        ang = np.mod(np.arctan2(loc[:, 1], loc[:, 0]),
                     2 * math.pi)
        for i in range(len(loc)):
            if r[i] > max_r or not np.isfinite(loc[i]).all():
                continue
            rb = min(rings - 1, int(r[i] / max_r * rings))
            sb = min(sectors - 1,
                     int(ang[i] / (2 * math.pi) * sectors))
            desc[rb, sb] = max(desc[rb, sb], loc[i, 2])
        return desc

    # ---------- LAS ----------
    LAS_FMT_LEN = {0: 20, 1: 28, 2: 26, 3: 34,
                   6: 30, 7: 36, 8: 38}
    CLASS_NAMES = {0: "Created, never classified",
                   1: "Unclassified", 2: "Ground",
                   3: "Low Vegetation",
                   4: "Medium Vegetation",
                   5: "High Vegetation", 6: "Building",
                   7: "Low Point (noise)", 8: "Reserved",
                   9: "Water", 10: "Rail",
                   11: "Road Surface", 12: "Reserved",
                   13: "Wire - Guard (Shield)",
                   14: "Wire - Conductor (Phase)",
                   15: "Transmission Tower",
                   16: "Wire-structure Connector",
                   17: "Bridge Deck",
                   18: "High Noise"}

    def las_path(name, v, for_write=False):
        p = text_arg(name, v, "fileName")
        root, ext = os.path.splitext(p)
        if not ext:
            p = p + ".laz"
            ext = ".laz"
        if ext.lower() not in (".las", ".laz"):
            err(name, "پسوند پرونده .las یا .laz باشد")
        return p

    def attrs_struct(cls_, gps, ret, nret, scan,
                     user=None, source=None):
        n = len(cls_)
        return struct_of([
            ("Classification", col(cls_)),
            ("GPSTimeStamp", col(gps)),
            ("LaserReturn", col(ret)),
            ("NumReturns", col(nret)),
            ("ScanAngle", col(scan)),
            ("UserData",
             col(user if user is not None
                 else np.zeros(n))),
            ("PointSourceID",
             col(source if source is not None
                 else np.zeros(n))),
            (CLS, "lidarPointAttributes")])

    def b_lidar_attrs(it, a):
        name = "lidarPointAttributes"
        keys = ["Classification", "GPSTimeStamp",
                "LaserReturn", "NumReturns", "ScanAngle",
                "UserData", "PointSourceID"]
        o = opts_of(name, a, keys)
        vals = {}
        n = 0
        for k in keys:
            if k in o:
                vals[k] = vec(name, o[k], k)
                n = max(n, len(vals[k]))
        for k in keys:
            if k not in vals:
                default = 1.0 if k in ("LaserReturn",
                                       "NumReturns") else 0.0
                vals[k] = np.full(n, default)
            elif len(vals[k]) != n:
                err(name, "طول میدان‌ها یکسان باشد")
        return attrs_struct(vals["Classification"],
                            vals["GPSTimeStamp"],
                            vals["LaserReturn"],
                            vals["NumReturns"],
                            vals["ScanAngle"],
                            vals["UserData"],
                            vals["PointSourceID"])

    def parse_las(name, path):
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError:
            err(name, f"پرونده یافت نشد: {path}")
        if len(data) < 227 or data[:4] != b"LASF":
            err(name, "پرونده LAS معتبر نیست (نشان LASF)")
        ver = f"{data[24]}.{data[25]}"
        header_size = _st.unpack_from("<H", data, 94)[0]
        offset = _st.unpack_from("<I", data, 96)[0]
        fmt = data[104] & 0x3F
        rec_len = _st.unpack_from("<H", data, 105)[0]
        npts = _st.unpack_from("<I", data, 107)[0]
        if fmt not in LAS_FMT_LEN \
                or rec_len < LAS_FMT_LEN[fmt]:
            err(name, f"PointDataFormat {fmt} پشتیبانی "
                "نمی‌شود")
        if offset + npts * rec_len > len(data):
            err(name, "پرونده LAS بریده است")
        scale = np.array(_st.unpack_from("<3d", data, 131))
        off = np.array(_st.unpack_from("<3d", data, 155))
        system = data[26:58].split(b"\0")[0] \
            .decode("ascii", "replace")
        loc = np.zeros((npts, 3))
        inten = np.zeros(npts)
        cls_ = np.zeros(npts)
        gps = np.zeros(npts)
        ret = np.ones(npts)
        nret = np.ones(npts)
        scan = np.zeros(npts)
        user = np.zeros(npts)
        source = np.zeros(npts)
        color = np.zeros((npts, 3)) if fmt in (2, 3, 7, 8) \
            else None
        for i in range(npts):
            b = offset + i * rec_len
            xyz = _st.unpack_from("<3i", data, b)
            loc[i] = np.array(xyz) * scale + off
            inten[i] = _st.unpack_from("<H", data, b + 12)[0]
            if fmt <= 3:
                flags = data[b + 14]
                ret[i] = flags & 0x07
                nret[i] = (flags >> 3) & 0x07
                cls_[i] = data[b + 15] & 0x1F
                scan[i] = _st.unpack_from(
                    "<b", data, b + 16)[0]
                user[i] = data[b + 17]
                source[i] = _st.unpack_from(
                    "<H", data, b + 18)[0]
                pos = b + 20
                if fmt in (1, 3):
                    gps[i] = _st.unpack_from(
                        "<d", data, pos)[0]
                    pos += 8
                if fmt in (2, 3):
                    color[i] = _st.unpack_from(
                        "<3H", data, pos)
            else:
                flags = _st.unpack_from("<H", data, b + 14)[0]
                ret[i] = flags & 0x0F
                nret[i] = (flags >> 4) & 0x0F
                cls_[i] = data[b + 16]
                user[i] = data[b + 17]
                scan[i] = _st.unpack_from(
                    "<h", data, b + 18)[0] * 0.006
                source[i] = _st.unpack_from(
                    "<H", data, b + 20)[0]
                gps[i] = _st.unpack_from("<d", data, b + 22)[0]
                if fmt in (7, 8):
                    color[i] = _st.unpack_from(
                        "<3H", data, b + 30)
        return {"version": ver, "format": fmt,
                "system": system, "scale": scale,
                "offset": off, "loc": loc, "intensity": inten,
                "classification": cls_, "gps": gps,
                "return": ret, "num_returns": nret,
                "scan": scan, "user": user,
                "source": source, "color": color,
                "header_size": header_size}

    def b_las_reader(it, a):
        name = "lasFileReader"
        need(name, a, 1, 1)
        path = las_path(name, a[0])
        if path.lower().endswith(".laz"):
            err(name, "LAZ فشرده در خانه خوانده نمی‌شود؛ "
                "پرونده .las بدهید")
        d = parse_las(name, path)
        loc = d["loc"]
        cls_vals, counts = np.unique(
            d["classification"].astype(int),
            return_counts=True)
        class_table = TableArray(
            ["ClassificationValue", "ClassName",
             "NumberOfPoints"],
            [col(cls_vals),
             StringArray([[CLASS_NAMES.get(int(c),
                                           "Unknown")]
                          for c in cls_vals]),
             col(counts)])
        ret_vals, ret_counts = np.unique(
            d["return"].astype(int), return_counts=True)
        ret_table = TableArray(
            ["LaserReturn", "NumberOfPoints"],
            [col(ret_vals), col(ret_counts)])
        vlr = TableArray(
            ["RecordID", "Description", "Data"],
            [np.zeros((0, 1)),
             StringArray([]), CellArray([])])
        pairs = [("FileName", path),
                 ("LasVersion", d["version"])]
        for i, ax in enumerate("XYZ"):
            pairs.append((ax + "Limits",
                          row([loc[:, i].min(),
                               loc[:, i].max()])
                          if len(loc) else row([0, 0])))
        pairs += [
            ("GPSTimeLimits",
             row([d["gps"].min(), d["gps"].max()])
             if len(loc) else row([0, 0])),
            ("SystemIdentifier", d["system"]),
            ("PointDataFormat",
             np.array([[float(d["format"])]])),
            ("ClassificationInfo", class_table),
            ("LaserReturnInfo", ret_table),
            ("VariableLengthRecords", vlr),
            (CLS, "lasFileReader")]
        return struct_of(pairs)

    def b_las_writer(it, a):
        name = "lasFileWriter"
        need(name, a, 1, 9)
        path = las_path(name, a[0], True)
        o = opts_of(name, a[1:], ["LasVersion",
                                  "PointDataFormat",
                                  "XYZScale", "XYZOffset"])
        version = text_arg(name, o.get("LasVersion", "1.2"),
                           "LasVersion",
                           ["1.0", "1.1", "1.2", "1.3", "1.4"])
        fmt = int_of(name, o["PointDataFormat"],
                     "PointDataFormat") \
            if "PointDataFormat" in o else 3
        if fmt not in LAS_FMT_LEN:
            err(name, "PointDataFormat یکی از 0 و 1 و 2 و 3 "
                "و 6 و 7 و 8 باشد")
        if fmt >= 6 and version != "1.4":
            err(name, "قالب‌های 6 تا 8 نسخهٔ 1.4 می‌خواهند")
        scale = vec(name, o["XYZScale"], "XYZScale", 3) \
            if "XYZScale" in o else np.full(3, 0.001)
        if np.any(scale <= 0):
            err(name, "XYZScale مثبت باشد")
        offset = vec(name, o["XYZOffset"], "XYZOffset", 3) \
            if "XYZOffset" in o else None
        return struct_of([
            ("FileName", path),
            ("LasVersion", version),
            ("PointDataFormat", np.array([[float(fmt)]])),
            ("XYZScale", row(scale)),
            ("XYZOffset",
             row(offset) if offset is not None
             else np.zeros((0, 0))),
            (CLS, "lasFileWriter")])

    def b_read_point_cloud(it, a):
        name = "readPointCloud"
        need(name, a, 1, 7)
        f = fields_of(a[0])
        if f is None or f.get(CLS) != "lasFileReader":
            err(name, "ورودی lasFileReader باشد")
        o = opts_of(name, a[1:], ["Classification", "ROI",
                                  "Attributes"])
        d = parse_las(name, f["FileName"])
        keep = np.ones(len(d["loc"]), dtype=bool)
        if "Classification" in o:
            wanted = vec(name, o["Classification"],
                         "Classification")
            keep &= np.isin(d["classification"], wanted)
        if "ROI" in o:
            roi = vec(name, o["ROI"], "ROI", 6)
            for i in range(3):
                keep &= (d["loc"][:, i] >= roi[2 * i]) \
                    & (d["loc"][:, i] <= roi[2 * i + 1])
        idx = np.where(keep)[0]
        color = None
        if d["color"] is not None:
            color = np.round(d["color"][idx] / 257.0)
        pc = cloud_struct(d["loc"][idx], color=color,
                          intensity=d["intensity"][idx])
        attrs = attrs_struct(
            d["classification"][idx], d["gps"][idx],
            d["return"][idx], d["num_returns"][idx],
            d["scan"][idx], d["user"][idx],
            d["source"][idx])
        return multi_out(it, [pc, attrs])

    def b_write_point_cloud(it, a):
        name = "writePointCloud"
        need(name, a, 2, 3)
        wf = fields_of(a[0])
        if wf is None or wf.get(CLS) != "lasFileWriter":
            err(name, "ورودی نخست lasFileWriter باشد")
        path = wf["FileName"]
        if path.lower().endswith(".laz"):
            err(name, "LAZ فشرده در خانه نوشته نمی‌شود؛ "
                "پسوند .las بدهید")
        pf, loc = cloud_of(name, a[1])
        if not len(loc):
            err(name, "ابر تهی نوشته نمی‌شود")
        if pf.get("IsOrganized") is not None and bool(
                np.asarray(pf["IsOrganized"]).ravel()[0]):
            err(name, "فقط ابر ناسازمان‌یافته نوشته می‌شود")
        fmt = int(np.asarray(wf["PointDataFormat"])
                  .ravel()[0])
        version = wf["LasVersion"]
        scale = np.asarray(wf["XYZScale"], dtype=float) \
            .ravel()
        off_arr = np.asarray(wf["XYZOffset"], dtype=float)
        offset = off_arr.ravel() if off_arr.size == 3 \
            else np.floor(loc.min(0))
        n = len(loc)
        attrs = {"classification": np.zeros(n),
                 "gps": np.zeros(n), "return": np.ones(n),
                 "num_returns": np.ones(n),
                 "scan": np.zeros(n), "user": np.zeros(n),
                 "source": np.zeros(n)}
        if len(a) == 3:
            af = fields_of(a[2])
            if af is None or af.get(CLS) \
                    != "lidarPointAttributes":
                err(name, "ورودی سوم lidarPointAttributes "
                    "باشد")
            for key, field in [
                    ("classification", "Classification"),
                    ("gps", "GPSTimeStamp"),
                    ("return", "LaserReturn"),
                    ("num_returns", "NumReturns"),
                    ("scan", "ScanAngle"),
                    ("user", "UserData"),
                    ("source", "PointSourceID")]:
                v = np.asarray(af[field], dtype=float).ravel()
                if len(v) not in (0, n):
                    err(name, f"{field} هم‌طول ابر باشد")
                if len(v) == n:
                    attrs[key] = v
        inten = np.zeros(n)
        if "Intensity" in pf:
            inten = np.asarray(pf["Intensity"],
                               dtype=float).ravel()
        color = np.zeros((n, 3))
        if "Color" in pf:
            color = np.asarray(pf["Color"], dtype=float) \
                .reshape(-1, 3)
            if color.max(initial=0) <= 255:
                color = color * 257.0
        rec_len = LAS_FMT_LEN[fmt]
        by_ret = np.zeros(15, dtype=int)
        for r in attrs["return"].astype(int):
            if 1 <= r <= 15:
                by_ret[r - 1] += 1
        now = time.localtime()
        header = bytearray(227)
        header[0:4] = b"LASF"
        header[24] = int(version.split(".")[0])
        header[25] = int(version.split(".")[1])
        header[26:32] = b"MATLAB"
        header[58:64] = b"Taraz\0"
        _st.pack_into("<H", header, 90, now.tm_yday)
        _st.pack_into("<H", header, 92, now.tm_year)
        _st.pack_into("<H", header, 94, 227)
        _st.pack_into("<I", header, 96, 227)
        header[104] = fmt
        _st.pack_into("<H", header, 105, rec_len)
        _st.pack_into("<I", header, 107, n)
        for i in range(5):
            _st.pack_into("<I", header, 111 + 4 * i,
                          int(by_ret[i]))
        _st.pack_into("<3d", header, 131, *scale)
        _st.pack_into("<3d", header, 155, *offset)
        _st.pack_into("<6d", header, 179,
                      loc[:, 0].max(), loc[:, 0].min(),
                      loc[:, 1].max(), loc[:, 1].min(),
                      loc[:, 2].max(), loc[:, 2].min())
        body = bytearray()
        q = np.round((loc - offset) / scale).astype(np.int64)
        if np.any(np.abs(q) > 2 ** 31 - 1):
            err(name, "مختصات بیرون از بازهٔ LAS است")
        for i in range(n):
            rec = bytearray(rec_len)
            _st.pack_into("<3i", rec, 0, *q[i])
            _st.pack_into("<H", rec, 12,
                          int(np.clip(inten[i], 0, 65535)))
            if fmt <= 3:
                rec[14] = int(np.clip(attrs["return"][i],
                                      0, 7)) | \
                    (int(np.clip(attrs["num_returns"][i],
                                 0, 7)) << 3)
                rec[15] = int(np.clip(
                    attrs["classification"][i], 0, 31))
                _st.pack_into("<b", rec, 16, int(np.clip(
                    round(attrs["scan"][i]), -90, 90)))
                rec[17] = int(np.clip(attrs["user"][i],
                                      0, 255))
                _st.pack_into("<H", rec, 18, int(np.clip(
                    attrs["source"][i], 0, 65535)))
                pos = 20
                if fmt in (1, 3):
                    _st.pack_into("<d", rec, pos,
                                  float(attrs["gps"][i]))
                    pos += 8
                if fmt in (2, 3):
                    _st.pack_into("<3H", rec, pos, *[
                        int(np.clip(c, 0, 65535))
                        for c in color[i]])
            else:
                flags = int(np.clip(attrs["return"][i],
                                    0, 15)) | \
                    (int(np.clip(attrs["num_returns"][i],
                                 0, 15)) << 4)
                _st.pack_into("<H", rec, 14, flags)
                rec[16] = int(np.clip(
                    attrs["classification"][i], 0, 255))
                rec[17] = int(np.clip(attrs["user"][i],
                                      0, 255))
                _st.pack_into("<h", rec, 18, int(np.clip(
                    round(attrs["scan"][i] / 0.006),
                    -30000, 30000)))
                _st.pack_into("<H", rec, 20, int(np.clip(
                    attrs["source"][i], 0, 65535)))
                _st.pack_into("<d", rec, 22,
                              float(attrs["gps"][i]))
                if fmt in (7, 8):
                    _st.pack_into("<3H", rec, 30, *[
                        int(np.clip(c, 0, 65535))
                        for c in color[i]])
            body += rec
        try:
            with open(path, "wb") as fh:
                fh.write(bytes(header) + bytes(body))
        except OSError as exc:
            err(name, f"نوشتن پرونده نشد: {exc}")
        return np.zeros((0, 0))

    # ---------- calibration / fusion ----------
    def b_project(it, a):
        name = "projectLidarPointsOnImage"
        need(name, a, 3, 5)
        pts = points_of(name, a[0], "ptCloudIn")
        fl, pp, size = intrinsics_of(name, a[1])
        A = affine_of(name, a[2])
        o = opts_of(name, a[3:], ["ImageSize"])
        if "ImageSize" in o:
            size = vec(name, o["ImageSize"], "ImageSize", 2)
        cam = apply_A(A, pts)
        uv, keep = project(name, cam, fl, pp, size)
        idx = np.where(keep)[0] + 1
        return multi_out(it, [uv[keep], col(idx)])

    def b_fuse(it, a):
        name = "fuseCameraToLidar"
        need(name, a, 4, 4)
        img = arr(name, a[0], "I")
        pf, loc = cloud_of(name, a[1])
        fl, pp, size = intrinsics_of(name, a[2])
        if size is None:
            size = np.array([img.shape[0], img.shape[1]],
                            dtype=float)
        A_cam_to_lidar = affine_of(name, a[3])
        A = np.linalg.inv(A_cam_to_lidar)
        cam = apply_A(A, loc)
        uv, keep = project(name, cam, fl, pp, size)
        idx = np.where(keep)[0]
        rows = np.clip(np.round(uv[idx, 1]).astype(int),
                       1, img.shape[0]) - 1
        cols = np.clip(np.round(uv[idx, 0]).astype(int),
                       1, img.shape[1]) - 1
        if img.ndim == 3:
            color = img[rows, cols, :3]
        else:
            g = img[rows, cols]
            color = np.column_stack([g, g, g])
        inten = None
        if "Intensity" in pf:
            inten = np.asarray(pf["Intensity"],
                               dtype=float).ravel()[idx]
        return cloud_struct(loc[idx], color=color,
                            intensity=inten)

    def cuboid_corners(p):
        center, dims, rot = p[:3], p[3:6], p[6:9]
        signs = np.array([[sx, sy, sz]
                          for sx in (-1, 1)
                          for sy in (-1, 1)
                          for sz in (-1, 1)], dtype=float)
        local = signs * dims / 2
        return center + local @ euler_R(rot).T

    def b_bbox_lidar_to_camera(it, a):
        name = "bboxLidarToCamera"
        need(name, a, 3, 7)
        f = fields_of(a[0])
        if f is not None and "Parameters" in f:
            boxes = row(vec(name, f["Parameters"],
                            "bboxesLidar.Parameters", 9))
            rest = list(a[1:])
        else:
            boxes = arr(name, a[0], "bboxesLidar")
            if boxes.size == 9:
                boxes = boxes.reshape(1, 9)
            if boxes.ndim != 2 or boxes.shape[1] != 9:
                err(name, "bboxesLidar ماتریس Nx9 باشد")
            rest = list(a[1:])
        fl, pp, size = intrinsics_of(name, rest[0])
        A = affine_of(name, rest[1])
        tail = list(rest[2:])
        if tail and text_of(tail[0]) is None:
            arr(name, tail[0], "L")
            tail = tail[1:]
        o = opts_of(name, tail, ["ProjectedCuboid"])
        projected = logical(name, o["ProjectedCuboid"],
                            "ProjectedCuboid") \
            if "ProjectedCuboid" in o else False
        out, used = [], []
        for p in boxes:
            corners = cuboid_corners(p)
            cam = apply_A(A, corners)
            uv, keep = project(name, cam, fl, pp, size)
            if not np.all(cam[:, 2] > 0) or not np.any(keep):
                used.append(False)
                continue
            used.append(True)
            if projected:
                out.append(uv.ravel())
            else:
                lo, hi = uv.min(0), uv.max(0)
                out.append([lo[0], lo[1],
                            hi[0] - lo[0], hi[1] - lo[1]])
        width = 16 if projected else 4
        out_a = np.asarray(out, dtype=float) \
            .reshape(-1, width)
        return multi_out(it, [out_a,
                              row([1.0 if u else 0.0
                                   for u in used])])

    def b_bbox_camera_to_lidar(it, a):
        name = "bboxCameraToLidar"
        need(name, a, 4, 6)
        boxes = arr(name, a[0], "bboxesCamera")
        if boxes.size == 4:
            boxes = boxes.reshape(1, 4)
        if boxes.ndim != 2 or boxes.shape[1] != 4:
            err(name, "bboxesCamera ماتریس Mx4 باشد")
        _, loc = cloud_of(name, a[1], "ptCloudIn")
        fl, pp, size = intrinsics_of(name, a[2])
        A_cam_to_lidar = affine_of(name, a[3])
        o = opts_of(name, a[4:], ["ClusterThreshold"])
        thresh = scalar(name, o["ClusterThreshold"],
                        "ClusterThreshold") \
            if "ClusterThreshold" in o else 1.0
        if thresh <= 0:
            err(name, "ClusterThreshold مثبت باشد")
        cam = apply_A(np.linalg.inv(A_cam_to_lidar), loc)
        uv, keep = project(name, cam, fl, pp, size)
        out, index_cells, used = [], [], []
        for bx, by, bw, bh in boxes:
            sel = np.where(keep & (uv[:, 0] >= bx)
                           & (uv[:, 0] <= bx + bw)
                           & (uv[:, 1] >= by)
                           & (uv[:, 1] <= by + bh))[0]
            if not len(sel):
                used.append(False)
                index_cells.append(np.zeros((0, 1)))
                continue
            # largest distance-cluster within the frustum
            pts = loc[sel]
            seen = np.zeros(len(sel), dtype=bool)
            best = []
            for s in range(len(sel)):
                if seen[s]:
                    continue
                stack, comp = [s], []
                seen[s] = True
                while stack:
                    u = stack.pop()
                    comp.append(u)
                    d = np.linalg.norm(pts - pts[u], axis=1)
                    for w in np.where((d <= thresh)
                                      & ~seen)[0]:
                        seen[w] = True
                        stack.append(int(w))
                if len(comp) > len(best):
                    best = comp
            chosen = sel[np.asarray(best, dtype=int)]
            pts = loc[chosen]
            lo, hi = pts.min(0), pts.max(0)
            out.append(np.concatenate(
                [(lo + hi) / 2, hi - lo, [0, 0, 0]]))
            index_cells.append(col(chosen + 1))
            used.append(True)
        out_a = np.asarray(out, dtype=float).reshape(-1, 9)
        if len(boxes) == 1:
            indices = index_cells[0]
        else:
            indices = CellArray(
                [[c for c in index_cells
                  if c.size]] or [np.zeros((0, 1))])
        return multi_out(it, [out_a, indices,
                              row([1.0 if u else 0.0
                                   for u in used])])

    def plane_corners(loc):
        cen = loc.mean(0)
        X = loc - cen
        _, _, vt = np.linalg.svd(X, full_matrices=False)
        axes = vt[:2]
        proj = X @ axes.T
        lo, hi = proj.min(0), proj.max(0)
        corners = []
        for sx, sy in [(lo[0], lo[1]), (hi[0], lo[1]),
                       (hi[0], hi[1]), (lo[0], hi[1])]:
            corners.append(cen + sx * axes[0]
                           + sy * axes[1])
        return np.asarray(corners)

    def b_estimate_lidar_camera(it, a):
        name = "estimateLidarCameraTransform"
        need(name, a, 2, 7)
        planes = a[0]
        corners_img = arr(name, a[1], "imageCorners")
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            intrinsics_of(name, rest[0])
            rest = rest[1:]
        o = opts_of(name, rest, ["Lidar3DCorners",
                                 "InitialTransform"])
        if corners_img.ndim == 2:
            corners_img = corners_img[:, :, None]
        if corners_img.ndim != 3 \
                or corners_img.shape[0] != 4 \
                or corners_img.shape[1] not in (2, 3):
            err(name, "imageCorners آرایهٔ 4x3xP باشد")
        if corners_img.shape[1] == 2:
            err(name, "imageCorners دوبعدی با intrinsics "
                "در خانه ساخته نشده است")
        dst = corners_img.transpose(2, 0, 1).reshape(-1, 3)
        if "Lidar3DCorners" in o:
            lc = arr(name, o["Lidar3DCorners"],
                     "Lidar3DCorners")
            if lc.ndim == 2:
                lc = lc[:, :, None]
            src = lc.transpose(2, 0, 1).reshape(-1, 3)
        else:
            if isinstance(planes, CellArray):
                items = [c for r in planes.data for c in r]
            elif isinstance(planes, StructArray) \
                    and planes.shape != (1, 1):
                items = [struct_of(list(
                    zip(planes.fields,
                        [cell[f] for f in planes.fields])))
                    for r in planes.data for cell in r]
            else:
                items = [planes]
            src_list = []
            for item in items:
                _, loc = cloud_of(name, item,
                                  "ptCloudPlanes")
                src_list.append(plane_corners(loc))
            src = np.vstack(src_list)
        if len(src) != len(dst) or len(src) < 4:
            err(name, "گوشه‌های لیدار و تصویر هم‌شمار "
                "و دست‌کم چهار باشند")
        A = kabsch(src, dst)
        resid = np.linalg.norm(apply_A(A, src) - dst, axis=1)
        errors = struct_of([
            ("MeanError", np.array([[resid.mean()]])),
            ("MaxError", np.array([[resid.max()]])),
            ("Errors", col(resid)),
            (CLS, "lidarCameraErrors")])
        return multi_out(it, [tform_struct(A), errors])

    def b_detect_rect(it, a):
        name = "detectRectangularPlanePoints"
        need(name, a, 2, 8)
        dims = vec(name, a[1], "planeDimensions", 2) / 1000.0
        if np.any(dims <= 0):
            err(name, "planeDimensions مثبت باشد")
        o = opts_of(name, a[2:], ["MinDistance", "ROI",
                                  "RemoveGround"])
        min_dist = scalar(name, o["MinDistance"],
                          "MinDistance") \
            if "MinDistance" in o else 0.5
        remove_ground = logical(name, o["RemoveGround"],
                                "RemoveGround") \
            if "RemoveGround" in o else False
        if isinstance(a[0], CellArray):
            items = [c for r in a[0].data for c in r]
        elif isinstance(a[0], StructArray) \
                and a[0].shape != (1, 1):
            items = [struct_of(list(zip(
                a[0].fields,
                [cell[f] for f in a[0].fields])))
                for r in a[0].data for cell in r]
        else:
            items = [a[0]]
        out_clouds, used, index_cells = [], [], []
        for item in items:
            _, loc = cloud_of(name, item, "ptCloudIn")
            cand = np.arange(len(loc))
            if "ROI" in o:
                roi = vec(name, o["ROI"], "ROI", 6)
                mask = np.ones(len(loc), dtype=bool)
                for i in range(3):
                    mask &= (loc[:, i] >= roi[2 * i]) \
                        & (loc[:, i] <= roi[2 * i + 1])
                cand = np.where(mask)[0]
            if remove_ground and len(cand):
                zmin = loc[cand, 2].min()
                cand = cand[loc[cand, 2] > zmin + 0.05]
            pts = loc[cand]
            best, best_score = None, None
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
                    for w in np.where((d <= min_dist)
                                      & ~seen)[0]:
                        seen[w] = True
                        stack.append(int(w))
                if len(comp) < 4:
                    continue
                cp = pts[np.asarray(comp)]
                cen = cp.mean(0)
                _, sv, vt = np.linalg.svd(
                    cp - cen, full_matrices=False)
                proj = (cp - cen) @ vt[:2].T
                ext = np.sort(proj.max(0) - proj.min(0))
                want = np.sort(dims)
                resid = np.abs((cp - cen) @ vt[2]).max()
                score = float(np.sum(
                    np.abs(ext - want) / want)) + resid
                if best_score is None or score < best_score:
                    best_score = score
                    best = cand[np.asarray(comp)]
            if best is None or best_score > 1.0:
                used.append(False)
                index_cells.append(np.zeros((0, 1)))
            else:
                used.append(True)
                out_clouds.append(cloud_struct(loc[best]))
                index_cells.append(col(best + 1))
        if len(items) == 1:
            plane = out_clouds[0] if out_clouds \
                else cloud_struct(np.zeros((0, 3)))
            indices = CellArray([[index_cells[0]]])
        else:
            plane = CellArray([[c for c in out_clouds]])
            indices = CellArray([[c for c in index_cells]])
        return multi_out(it, [plane,
                              row([1.0 if u else 0.0
                                   for u in used]),
                              indices])

    def b_lidar_camera_calibrator(it, a):
        name = "lidarCameraCalibrator"
        need(name, a, 0, 5)
        pairs = [(CLS, "lidarCameraCalibrator")]
        if len(a) >= 1:
            pairs.append(("ImageFilesPath",
                          text_arg(name, a[0],
                                   "imageFilesPath")))
        if len(a) >= 2:
            pairs.append(("PointCloudFilesPath",
                          text_arg(name, a[1],
                                   "pcFilesPath")))
        if len(a) >= 3:
            sq = scalar(name, a[2], "checkerSize")
            if sq <= 0:
                err(name, "checkerSize مثبت باشد")
            pairs.append(("CheckerSize",
                          np.array([[sq]])))
        if len(a) >= 4:
            pad = vec(name, a[3], "padding", 4)
            if np.any(pad < 0):
                err(name, "padding نامنفی باشد")
            pairs.append(("Padding", row(pad)))
        return struct_of(pairs)

    # ---------- display / misc ----------
    def b_pcplayer(it, a):
        name = "pcplayer"
        need(name, a, 0, 9)
        limits = [[-10, 10]] * 3
        rest = list(a)
        if rest and text_of(rest[0]) is None \
                and fields_of(rest[0]) is None:
            for i in range(min(3, len(rest))):
                if text_of(rest[i]) is not None:
                    break
                lim = vec(name, rest[i], "limits", 2)
                if lim[0] >= lim[1]:
                    err(name, "حدها افزایشی باشند")
                limits[i] = lim.tolist()
            rest = rest[min(3, len(rest)):]
        opts_of(name, rest, ["VerticalAxis",
                             "VerticalAxisDir"])
        return axes_struct("pcplayer", [0], limits)

    def b_pcviewer(it, a):
        name = "pcviewer"
        need(name, a, 1, 7)
        _, loc = cloud_of(name, a[0])
        opts_of(name, a[1:], ["PointSize", "BackgroundColor",
                              "CameraPosition"])
        return axes_struct("pcviewer", [len(loc)],
                           limits_of(loc))

    def b_show_shape(it, a):
        name = "showShape"
        need(name, a, 1, 9)
        shape = text_arg(name, a[0], "shape",
                         ["rectangle", "circle", "line",
                          "polygon", "cuboid", "point"])
        rest = list(a[1:])
        count = 0
        limits = [[0, 1]] * 3
        if rest and text_of(rest[0]) is None:
            pos = arr(name, rest[0], "position")
            count = pos.shape[0]
            rest = rest[1:]
        opts_of(name, rest, ["Color", "LineWidth", "Parent",
                             "Opacity"])
        s = axes_struct("axes", [count], limits)
        f = fields_of(s)
        f["Shape"] = shape
        return s

    def b_estgeotform3d(it, a):
        name = "estgeotform3d"
        need(name, a, 3, 9)
        src = points_of(name, a[0], "matchedPoints1")
        dst = points_of(name, a[1], "matchedPoints2")
        if len(src) != len(dst):
            err(name, "نقطه‌های متناظر هم‌شمار باشند")
        kind = text_arg(name, a[2], "transformType",
                        ["rigid", "similarity", "affine"])
        o = opts_of(name, a[3:], ["MaxDistance",
                                  "MaxNumTrials",
                                  "Confidence"])
        max_dist = scalar(name, o["MaxDistance"],
                          "MaxDistance") \
            if "MaxDistance" in o else 1.5
        if max_dist <= 0:
            err(name, "MaxDistance مثبت باشد")
        if "MaxNumTrials" in o:
            int_of(name, o["MaxNumTrials"],
                   "MaxNumTrials", 1)
        minimum = 3 if kind != "affine" else 4
        if len(src) < minimum:
            err(name, f"دست‌کم {minimum} جفت نقطه لازم است")
        rng = np.random.default_rng(574574)
        best = None
        trials = 300 if len(src) > minimum else 1
        for _ in range(trials):
            if len(src) == minimum:
                sel = np.arange(len(src))
            else:
                sel = rng.choice(len(src), minimum,
                                 replace=False)
            if kind == "affine":
                M = np.column_stack(
                    [src[sel], np.ones(minimum)])
                try:
                    coef, *_ = np.linalg.lstsq(
                        M, dst[sel], rcond=None)
                except np.linalg.LinAlgError:
                    continue
                A = np.eye(4)
                A[:3, :] = coef.T
            else:
                A = kabsch(src[sel], dst[sel],
                           similarity=(kind == "similarity"))
            resid = np.linalg.norm(
                apply_A(A, src) - dst, axis=1)
            inl = resid <= max_dist
            score = (int(inl.sum()), -float(resid[inl].sum())
                     if inl.any() else 0.0)
            if best is None or score > best[0]:
                best = (score, A, inl)
        _, A, inl = best
        if inl.sum() >= minimum:
            if kind == "affine":
                M = np.column_stack(
                    [src[inl], np.ones(int(inl.sum()))])
                coef, *_ = np.linalg.lstsq(M, dst[inl],
                                           rcond=None)
                A = np.eye(4)
                A[:3, :] = coef.T
            else:
                A = kabsch(src[inl], dst[inl],
                           similarity=(kind == "similarity"))
            resid = np.linalg.norm(
                apply_A(A, src) - dst, axis=1)
            inl = resid <= max_dist
        status = 0.0 if inl.sum() >= minimum else 1.0
        cls = {"rigid": "rigidtform3d",
               "similarity": "simtform3d",
               "affine": "affinetform3d"}[kind]
        return multi_out(it, [tform_struct(A, cls),
                              col(inl.astype(float)),
                              np.array([[status]])])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("planeModel", b_plane_model,
        "model = planeModel(parameters)\n"
        "مدل صفحه با Parameters چهارتایی و Normal.\n"
        "مثال: m=planeModel([0 0 1 -2]); s=m.Normal(3)")
    reg("sphereModel", b_sphere_model,
        "model = sphereModel(parameters)\n"
        "مدل کره با Center و Radius.\n"
        "مثال: m=sphereModel([1 2 3 4]); s=m.Radius")
    reg("cylinderModel", b_cylinder_model,
        "model = cylinderModel(parameters)\n"
        "مدل استوانه با Center و Orientation و Radius.\n"
        "مثال: m=cylinderModel([0 0 1 0 0 1 2]); s=m.Radius")
    reg("cuboidModel", b_cuboid_model,
        "model = cuboidModel(params)\n"
        "مدل مکعب‌مستطیل با Center و Dimensions و "
        "Orientation درجه‌ای.\n"
        "مثال: m=cuboidModel([11.4873 8.5997 -1.6138 "
        "3.6713 1.3220 1.7576 0 0 0.9999]); s=m.Center(1)")
    reg("findNearestNeighbors", b_find_nearest,
        "[indices,dists] = findNearestNeighbors(ptCloud,"
        "point,K)\nنزدیک‌ترین همسایه‌های نقطه در ابر.\n"
        "مثال: pc=pointCloud([0 0 0;3 4 0]); "
        "[i,d]=findNearestNeighbors(pc,[0 0 0],2); s=d(2)",
        (-1, 2))
    reg("extractFPFHFeatures", b_fpfh,
        "features = extractFPFHFeatures(ptCloud)\n"
        "توصیف‌گر FPFH سی‌وسه‌بعدی هر نقطه.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;0 0 1;"
        "1 1 1]); F=extractFPFHFeatures(pc); s=size(F,2)")
    reg("extractEigenFeatures", b_eigen_features,
        "[features,segments] = extractEigenFeatures"
        "(ptCloud,labels)\nویژگی مقادیر ویژهٔ هر بخش.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;2 0 0]); "
        "f=extractEigenFeatures(pc,[1;1;1]); s=f.Centroid(1)")
    reg("pcmatchfeatures", b_pcmatch,
        "[indexPairs,scores] = pcmatchfeatures(features1,"
        "features2,ptCloud1,ptCloud2)\n"
        "تطبیق ویژگی‌های دو ابر.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0]); "
        "[p,s2]=pcmatchfeatures([0 0;10 10],[0 0;10 10],"
        "pc,pc); s=size(p,1)", (-1, 2))
    reg("pcshowMatchedFeatures", b_pcshow_matched,
        "ax = pcshowMatchedFeatures(ptCloud1,ptCloud2,"
        "matchedPtCloud1,matchedPtCloud2)\n"
        "نمایش ابرها با نقطه‌های تطبیق‌یافته.\n"
        "مثال: pc=pointCloud([0 0 0;1 1 1]); "
        "ax=pcshowMatchedFeatures(pc,pc,pc,pc); s=ax.Count(1)")
    reg("pcshowpair", b_pcshowpair,
        "ax = pcshowpair(ptCloud1,ptCloud2)\n"
        "نمایش تفاوت دو ابر نقطه‌ای.\n"
        "مثال: pc=pointCloud([0 0 0;1 1 1]); "
        "ax=pcshowpair(pc,pc); s=ax.Count(2)")
    reg("scanContextDescriptor", b_scan_context,
        "descriptor = scanContextDescriptor(ptCloud)\n"
        "توصیف‌گر Scan Context حلقه و قطاع.\n"
        "مثال: pc=pointCloud([1 0 2;0 1 3]); "
        "D=scanContextDescriptor(pc); s=size(D,2)")
    reg("lasFileReader", b_las_reader,
        "lasReader = lasFileReader(fileName)\n"
        "خوانندهٔ پروندهٔ LAS با فرادادهٔ سرآیند.\n"
        "مثال: f=[tempname '.las']; w=lasFileWriter(f); "
        "writePointCloud(w,pointCloud([0 0 0;1 1 1])); "
        "r=lasFileReader(f); s=r.PointDataFormat; delete(f)")
    reg("lasFileWriter", b_las_writer,
        "lasWriter = lasFileWriter(fileName[,Name,Value])\n"
        "نویسندهٔ LAS؛ PointDataFormat پیش‌فرض 3.\n"
        "مثال: w=lasFileWriter('x.las'); "
        "s=w.PointDataFormat")
    reg("readPointCloud", b_read_point_cloud,
        "[ptCloud,ptAttributes] = readPointCloud(lasReader"
        "[,Name,Value])\nخواندن ابر و ویژگی‌های نقطه از LAS.\n"
        "مثال: f=[tempname '.las']; w=lasFileWriter(f); "
        "writePointCloud(w,pointCloud([0 0 0;1 1 1])); "
        "pc=readPointCloud(lasFileReader(f)); s=pc.Count; "
        "delete(f)", (-1, 2))
    reg("writePointCloud", b_write_point_cloud,
        "writePointCloud(lasWriter,ptCloud[,ptAttributes])\n"
        "نوشتن ابر ناسازمان‌یافته در LAS.\n"
        "مثال: f=[tempname '.las']; "
        "writePointCloud(lasFileWriter(f),"
        "pointCloud([0 0 0;1 1 1])); s=exist(f,'file'); "
        "delete(f)")
    reg("lidarPointAttributes", b_lidar_attrs,
        "ptAttributes = lidarPointAttributes(Name,Value)\n"
        "ویژگی‌های نقطهٔ لیدار: Classification و "
        "GPSTimeStamp و LaserReturn و ScanAngle.\n"
        "مثال: a=lidarPointAttributes('Classification',"
        "[2;6]); s=a.Classification(2)")
    reg("estimateLidarCameraTransform",
        b_estimate_lidar_camera,
        "[tform,errors] = estimateLidarCameraTransform"
        "(ptCloudPlanes,imageCorners[,intrinsics])\n"
        "تبدیل صلب لیدار به دوربین از صفحهٔ شطرنجی.\n"
        "مثال: pc=pointCloud([0 0 5;1 0 5;1 1 5;0 1 5]); "
        "t=estimateLidarCameraTransform(pc,"
        "[0 0 5;1 0 5;1 1 5;0 1 5]); s=t.Translation(1)",
        (-1, 2))
    reg("projectLidarPointsOnImage", b_project,
        "[imPts,indices] = projectLidarPointsOnImage"
        "(ptCloudIn,intrinsics,tform)\n"
        "تصویر نقطه‌های لیدار روی تصویر.\n"
        "مثال: ci=cameraIntrinsics([100 100],[50 50],"
        "[480 640]); p=projectLidarPointsOnImage("
        "[0 0 10],ci,rigidtform3d); s=p(1)", (-1, 2))
    reg("fuseCameraToLidar", b_fuse,
        "ptCloudOut = fuseCameraToLidar(I,ptCloud,"
        "intrinsics,tform)\nرنگ تصویر روی ابر لیدار.\n"
        "مثال: I=zeros(10,10,3); I(:,:,1)=255; "
        "ci=cameraIntrinsics([10 10],[5 5],[10 10]); "
        "pc=fuseCameraToLidar(I,pointCloud([0 0 10]),ci,"
        "rigidtform3d); s=pc.Color(1)")
    reg("bboxCameraToLidar", b_bbox_camera_to_lidar,
        "[bboxesLidar,indices,boxesUsed] = "
        "bboxCameraToLidar(bboxesCamera,ptCloudIn,"
        "intrinsics,tform)\nجعبهٔ سه‌بعدی از جعبهٔ تصویر.\n"
        "مثال: ci=cameraIntrinsics([100 100],[50 50],"
        "[480 640]); pc=pointCloud([0 0 10;0.1 0 10]); "
        "b=bboxCameraToLidar([40 40 20 20],pc,ci,"
        "rigidtform3d); s=b(3)", (-1, 3))
    reg("bboxLidarToCamera", b_bbox_lidar_to_camera,
        "[bboxesCamera,boxesUsed] = bboxLidarToCamera"
        "(bboxesLidar,intrinsics,tform)\n"
        "جعبهٔ دوبعدی تصویر از جعبهٔ سه‌بعدی لیدار.\n"
        "مثال: ci=cameraIntrinsics([100 100],[50 50],"
        "[480 640]); b=bboxLidarToCamera("
        "[0 0 10 2 2 2 0 0 0],ci,rigidtform3d); s=b(3)",
        (-1, 2))
    reg("detectRectangularPlanePoints", b_detect_rect,
        "[ptCloudPlanes,ptCloudUsed,indicesCell] = "
        "detectRectangularPlanePoints(ptCloudIn,"
        "planeDimensions)\nصفحهٔ مستطیلی با ابعاد میلی‌متری.\n"
        "مثال: [x,y]=meshgrid(0:0.1:1,0:0.1:0.5); "
        "pc=pointCloud([x(:) y(:) 5*ones(numel(x),1)]); "
        "[p,u]=detectRectangularPlanePoints(pc,[1000 500]); "
        "s=u", (-1, 3))
    reg("lidarCameraCalibrator", b_lidar_camera_calibrator,
        "lidarCameraCalibrator(imageFilesPath,"
        "pcFilesPath,checkerSize,padding)\n"
        "برنامهٔ کالیبراسیون لیدار و دوربین.\n"
        "مثال: app=lidarCameraCalibrator('img','pc',81,"
        "[0 0 0 0]); s=app.CheckerSize")
    reg("pcplayer", b_pcplayer,
        "player = pcplayer(xlimits,ylimits,zlimits)\n"
        "نمایشگر جریان ابر نقطه‌ای.\n"
        "مثال: p=pcplayer([-10 10],[-10 10],[-5 5]); "
        "s=p.ZLimits(2)")
    reg("pcviewer", b_pcviewer,
        "viewer = pcviewer(ptCloud)\n"
        "بازبین ابر نقطه‌ای بزرگ.\n"
        "مثال: v=pcviewer(pointCloud([0 0 0;1 1 1])); "
        "s=v.Count")
    reg("pcfitcuboidalign", b_pcfitcuboidalign,
        "model = pcfitcuboidalign(ptCloudIn[,indices])\n"
        "مکعب‌مستطیل هم‌راستا با محورها.\n"
        "مثال: m=pcfitcuboidalign(pointCloud("
        "[0 0 0;2 4 1])); s=m.Dimensions(2)")
    reg("estgeotform3d", b_estgeotform3d,
        "[tform,inlierIndex,status] = estgeotform3d"
        "(matchedPoints1,matchedPoints2,transformType)\n"
        "تبدیل هندسی سه‌بعدی از جفت‌نقطه‌ها.\n"
        "مثال: P=[0 0 0;1 0 0;0 1 0;0 0 1]; "
        "t=estgeotform3d(P,P+[1 2 3],'rigid'); "
        "s=t.Translation(1)", (-1, 3))
    reg("showShape", b_show_shape,
        "ax = showShape(shape,position)\n"
        "نمایش شکل روی تصویر یا ابر نقطه‌ای.\n"
        "مثال: ax=showShape('rectangle',[1 1 10 10]); "
        "s=ax.Count")
    return S
