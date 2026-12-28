"""گام ۴۶۶ — هستهٔ Lidar/Point Cloud (ابر نقطه‌ای سه‌بعدی).

شاهد fuzz_466.py است (سه بذر): فازینگ دیفرانسیلی در برابر
قراردادهای مستند MathWorks و مرجع‌های مستقل در فازر (برازش
صفحه/کره/استوانه، خوشه‌بندی اقلیدسی، میانگین وکسل، حذف نویز
kNN، نرمال PCA، تبدیل صلب). پیش از گام هر ۱۷ نام غایب بودند؛
جزئیات در fuzz466-fa.md. ابر نقطه و مدل‌ها و tform ساختارند نه
کلاس (نقص D1). نام‌های organizePointCloud و lidarPointCloud و
pcFitPlane مستند نیستند و ساخته نشدند (صورت مستند pcorganize و
pointCloud و pcfitplane است).
"""

import math
import os


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "لیدار و ابر نقطه‌ای"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی", finite=True):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or (finite and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def scalar(name, v, what, positive=False, nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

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

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def fields(v):
        return v.data[0][0]

    # ---------- point cloud core ----------
    def make_pc(loc, color=None, normal=None, intensity=None):
        loc = np.asarray(loc, dtype=float).reshape(-1, 3)
        n = loc.shape[0]
        fin = loc[np.all(np.isfinite(loc), axis=1)]
        def lim(j):
            if fin.shape[0] == 0:
                return np.array([[np.nan, np.nan]])
            return np.array([[fin[:, j].min(), fin[:, j].max()]])
        d = {"Location": loc, "Count": np.array([[float(n)]]),
             "XLimits": lim(0), "YLimits": lim(1), "ZLimits": lim(2),
             "IsOrganized": np.array([[False]])}
        if color is not None:
            d["Color"] = np.asarray(color, dtype=float)
        if normal is not None:
            d["Normal"] = np.asarray(normal, dtype=float)
        if intensity is not None:
            d["Intensity"] = np.asarray(intensity, dtype=float)
        d["PointCloudClass"] = "pointCloud"
        return struct_of(d)

    def pc_of(name, v):
        if not is_struct(v):
            err(name, "ورودی pointCloud می‌خواهد")
        f = fields(v)
        if f.get("PointCloudClass") != "pointCloud" or \
                "Location" not in f:
            err(name, "ورودی pointCloud می‌خواهد")
        return f

    def loc_of(name, v):
        return np.asarray(pc_of(name, v)["Location"], dtype=float)

    def subset(f, idx):
        idx = np.asarray(idx, dtype=int)
        kw = {}
        for key, arg in (("Color", "color"), ("Normal", "normal"),
                         ("Intensity", "intensity")):
            if key in f:
                a = np.asarray(f[key], dtype=float)
                if a.shape[0] == np.asarray(f["Location"]).shape[0]:
                    kw[arg] = a[idx]
        return make_pc(np.asarray(f["Location"], float)[idx], **kw)

    def b_point_cloud(it, a):
        need("pointCloud", a, 1)
        loc = mat("pointCloud", a[0], "xyz", finite=False)
        if loc.shape[1] != 3:
            err("pointCloud", "xyz باید M×3 باشد")
        o = nv("pointCloud", a[1:], ["Color", "Normal", "Intensity"])
        kw = {}
        if "Color" in o:
            c = mat("pointCloud", o["Color"], "Color")
            if c.shape != loc.shape or c.min() < 0 or c.max() > 255:
                err("pointCloud", "Color باید M×3 در [0,255] باشد")
            kw["color"] = c
        if "Normal" in o:
            nn = mat("pointCloud", o["Normal"], "Normal")
            if nn.shape != loc.shape:
                err("pointCloud", "Normal باید M×3 باشد")
            kw["normal"] = nn
        if "Intensity" in o:
            inten = mat("pointCloud", o["Intensity"], "Intensity")
            if inten.size != loc.shape[0]:
                err("pointCloud", "Intensity باید M عنصر داشته باشد")
            kw["intensity"] = inten.reshape(-1, 1)
        return make_pc(loc, **kw)

    def grid_average(loc, step):
        if loc.shape[0] == 0:
            return loc.reshape(0, 3)
        keys = np.floor(loc / step).astype(np.int64)
        order = np.lexsort((keys[:, 2], keys[:, 1], keys[:, 0]))
        ks, ls = keys[order], loc[order]
        starts = np.r_[0, np.flatnonzero(
            np.any(ks[1:] != ks[:-1], axis=1)) + 1]
        return np.add.reduceat(ls, starts, axis=0) / \
            np.diff(np.r_[starts, len(ls)])[:, None]

    def b_downsample(it, a):
        need("pcdownsample", a, 3, 3)
        f = pc_of("pcdownsample", a[0])
        loc = np.asarray(f["Location"], float)
        method = text("pcdownsample", a[1], "method",
                      ["gridAverage", "random", "nonuniformGridSample"])
        if method == "gridAverage":
            step = scalar("pcdownsample", a[2], "gridStep",
                          positive=True)
            return make_pc(grid_average(loc, step))
        if method == "random":
            pct = scalar("pcdownsample", a[2], "percentage",
                         positive=True)
            if pct > 1:
                err("pcdownsample", "percentage در (0,1] است")
            k = max(1, int(round(pct * loc.shape[0])))
            idx = np.sort(np.random.default_rng(0).choice(
                loc.shape[0], size=k, replace=False))
            return subset(f, idx)
        maxn = scalar("pcdownsample", a[2], "maxNumPoints",
                      positive=True)
        if maxn != int(maxn):
            err("pcdownsample", "maxNumPoints صحیح است")
        # deterministic stride sample capped at maxNumPoints (D3)
        if loc.shape[0] <= int(maxn):
            return subset(f, np.arange(loc.shape[0]))
        idx = np.unique(np.linspace(
            0, loc.shape[0] - 1, int(maxn)).round().astype(int))
        return subset(f, idx)

    def dists(loc):
        d = loc[:, None, :] - loc[None, :, :]
        return np.sqrt(np.sum(d * d, axis=2))

    def b_denoise(it, a):
        need("pcdenoise", a, 1)
        f = pc_of("pcdenoise", a[0])
        loc = np.asarray(f["Location"], float)
        o = nv("pcdenoise", a[1:],
               ["NumNeighbors", "Threshold", "PreserveStructure"])
        k = int(scalar("pcdenoise", o.get("NumNeighbors", 4.0)
                       if not isinstance(o.get("NumNeighbors"), float)
                       else o["NumNeighbors"], "NumNeighbors",
                       positive=True)) if "NumNeighbors" in o else 4
        thr = scalar("pcdenoise", o["Threshold"], "Threshold",
                     nonnegative=True) if "Threshold" in o else 1.0
        if loc.shape[0] <= k:
            err("pcdenoise", "نقطه‌ها بیش از NumNeighbors باشند")
        D = dists(loc)
        np.fill_diagonal(D, np.inf)
        mean_k = np.sort(D, axis=1)[:, :k].mean(axis=1)
        mu, sd = mean_k.mean(), mean_k.std()
        keep = mean_k <= mu + thr * sd
        out = subset(f, np.flatnonzero(keep))
        return multi_out(it, [out,
                              (np.flatnonzero(keep) + 1).reshape(-1, 1)
                              .astype(float)])

    def b_normals(it, a):
        need("pcnormals", a, 1, 2)
        loc = loc_of("pcnormals", a[0])
        k = 6
        if len(a) == 2:
            k = int(scalar("pcnormals", a[1], "k", positive=True))
        if k < 3 or loc.shape[0] < k:
            err("pcnormals", "k>=3 و نقطه‌ها دست‌کم k باشند")
        D = dists(loc)
        idx = np.argsort(D, axis=1)[:, :k]
        out = np.zeros_like(loc)
        for i in range(loc.shape[0]):
            pts = loc[idx[i]]
            c = pts - pts.mean(axis=0)
            _, _, vt = np.linalg.svd(c, full_matrices=False)
            n = vt[-1]
            # orient toward sensor origin; deterministic tie-break
            s = float(np.dot(n, -loc[i]))
            if s < 0 or (s == 0 and n[np.argmax(np.abs(n))] < 0):
                n = -n
            out[i] = n
        return out

    def ransac_inliers(name, loc, max_dist, fit, dist_fn, min_pts):
        n = loc.shape[0]
        if n < min_pts:
            err(name, "نقطهٔ کافی نیست")
        rng = np.random.default_rng(466)
        best = None
        trials = 400 if n > min_pts else 1
        for _ in range(trials):
            sample = loc if n == min_pts else loc[rng.choice(
                n, size=min_pts, replace=False)]
            try:
                model = fit(sample)
            except Exception:
                continue
            if model is None:
                continue
            inl = dist_fn(model, loc) <= max_dist
            if best is None or inl.sum() > best[1].sum():
                best = (model, inl)
        if best is None or best[1].sum() < min_pts:
            err(name, "مدلی با درون‌نهادهٔ کافی یافت نشد")
        model = fit(loc[best[1]])
        inl = dist_fn(model, loc) <= max_dist
        if inl.sum() >= min_pts:
            model = fit(loc[inl])
            inl = dist_fn(model, loc) <= max_dist
        return model, inl

    def fit_plane(pts):
        c = pts.mean(axis=0)
        _, s, vt = np.linalg.svd(pts - c, full_matrices=False)
        if len(s) < 2 or s[1] <= 1e-12 * max(1.0, s[0]):
            return None
        n = vt[-1]
        j = int(np.argmax(np.abs(n)))
        if n[j] < 0:
            n = -n
        return n, -float(np.dot(n, c))

    def b_fitplane(it, a):
        need("pcfitplane", a, 2)
        loc = loc_of("pcfitplane", a[0])
        maxd = scalar("pcfitplane", a[1], "maxDistance", positive=True)
        o = nv("pcfitplane", a[2:],
               ["ReferenceVector", "MaxAngularDistance"])
        ref = None
        if "ReferenceVector" in o:
            ref = mat("pcfitplane", o["ReferenceVector"],
                      "ReferenceVector").ravel()
            if ref.size != 3 or np.linalg.norm(ref) == 0:
                err("pcfitplane", "ReferenceVector بردار سه‌تایی است")
            ref = ref / np.linalg.norm(ref)
        maxang = scalar("pcfitplane", o["MaxAngularDistance"],
                        "MaxAngularDistance", positive=True) \
            if "MaxAngularDistance" in o else 5.0
        if maxang > 90:
            err("pcfitplane", "MaxAngularDistance در (0,90] است")
        (n, d), inl = ransac_inliers(
            "pcfitplane", loc, maxd, fit_plane,
            lambda m, p: np.abs(p @ m[0] + m[1]), 3)
        if ref is not None:
            if math.degrees(math.acos(min(1.0, abs(float(
                    np.dot(n, ref)))))) > maxang:
                err("pcfitplane",
                    "صفحه‌ای در زاویهٔ مجاز از ReferenceVector نیست")
            if np.dot(n, ref) < 0:
                n, d = -n, -d
        model = struct_of({
            "Parameters": np.array([[n[0], n[1], n[2], d]]),
            "Normal": n.reshape(1, 3), "ModelClass": "planeModel"})
        return multi_out(it, [model,
                              (np.flatnonzero(inl) + 1).reshape(-1, 1)
                              .astype(float),
                              (np.flatnonzero(~inl) + 1).reshape(-1, 1)
                              .astype(float)])

    def fit_sphere(pts):
        A = np.c_[2 * pts, np.ones(len(pts))]
        b = np.sum(pts * pts, axis=1)
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        r2 = sol[3] + np.dot(sol[:3], sol[:3])
        if r2 <= 0:
            return None
        return sol[:3], math.sqrt(r2)

    def b_fitsphere(it, a):
        need("pcfitsphere", a, 2, 2)
        loc = loc_of("pcfitsphere", a[0])
        maxd = scalar("pcfitsphere", a[1], "maxDistance",
                      positive=True)
        (c, r), inl = ransac_inliers(
            "pcfitsphere", loc, maxd, fit_sphere,
            lambda m, p: np.abs(np.linalg.norm(p - m[0], axis=1)
                                - m[1]), 4)
        model = struct_of({
            "Parameters": np.array([[c[0], c[1], c[2], r]]),
            "Center": c.reshape(1, 3),
            "Radius": np.array([[r]]), "ModelClass": "sphereModel"})
        return multi_out(it, [model,
                              (np.flatnonzero(inl) + 1).reshape(-1, 1)
                              .astype(float),
                              (np.flatnonzero(~inl) + 1).reshape(-1, 1)
                              .astype(float)])

    def circle_fit(pts2):
        A = np.c_[2 * pts2, np.ones(len(pts2))]
        b = np.sum(pts2 * pts2, axis=1)
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        r2 = sol[2] + np.dot(sol[:2], sol[:2])
        if r2 <= 0:
            return None
        return sol[:2], math.sqrt(r2)

    def b_fitcylinder(it, a):
        need("pcfitcylinder", a, 2)
        loc = loc_of("pcfitcylinder", a[0])
        maxd = scalar("pcfitcylinder", a[1], "maxDistance",
                      positive=True)
        o = nv("pcfitcylinder", a[2:],
               ["ReferenceVector", "MaxAngularDistance"])
        if "ReferenceVector" in o:
            axis = mat("pcfitcylinder", o["ReferenceVector"],
                       "ReferenceVector").ravel()
            if axis.size != 3 or np.linalg.norm(axis) == 0:
                err("pcfitcylinder", "ReferenceVector سه‌تایی است")
            axis = axis / np.linalg.norm(axis)
        else:
            c0 = loc.mean(axis=0)
            _, _, vt = np.linalg.svd(loc - c0, full_matrices=False)
            axis = vt[0]
        j = int(np.argmax(np.abs(axis)))
        if axis[j] < 0:
            axis = -axis
        # orthonormal basis perpendicular to axis
        helper = np.eye(3)[int(np.argmin(np.abs(axis)))]
        u = np.cross(axis, helper); u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        proj = np.c_[loc @ u, loc @ v]
        (c2, r), inl = ransac_inliers(
            "pcfitcylinder", proj, maxd,
            lambda p: circle_fit(p),
            lambda m, p: np.abs(np.linalg.norm(p - m[0], axis=1)
                                - m[1]), 3)
        center = c2[0] * u + c2[1] * v
        # shift center along axis to inlier centroid projection
        cen = loc[inl].mean(axis=0)
        center = center + axis * float(np.dot(cen - center, axis))
        height = float((loc[inl] @ axis).max()
                       - (loc[inl] @ axis).min())
        model = struct_of({
            "Parameters": np.array([[center[0], center[1], center[2],
                                     axis[0], axis[1], axis[2], r]]),
            "Center": center.reshape(1, 3),
            "Orientation": axis.reshape(1, 3),
            "Radius": np.array([[r]]),
            "Height": np.array([[height]]),
            "ModelClass": "cylinderModel"})
        return multi_out(it, [model,
                              (np.flatnonzero(inl) + 1).reshape(-1, 1)
                              .astype(float),
                              (np.flatnonzero(~inl) + 1).reshape(-1, 1)
                              .astype(float)])

    def b_segdist(it, a):
        need("pcsegdist", a, 2)
        loc = loc_of("pcsegdist", a[0])
        mind = scalar("pcsegdist", a[1], "minDistance", positive=True)
        o = nv("pcsegdist", a[2:], ["NumClusterPoints"])
        lo, hi = 1, loc.shape[0]
        if "NumClusterPoints" in o:
            r = mat("pcsegdist", o["NumClusterPoints"],
                    "NumClusterPoints").ravel()
            if r.size != 2 or r[0] < 1 or r[1] < r[0]:
                err("pcsegdist", "NumClusterPoints بازهٔ [min max] است")
            lo, hi = int(r[0]), int(r[1])
        D = dists(loc)
        labels = np.zeros(loc.shape[0], dtype=int)
        cur = 0
        for i in range(loc.shape[0]):
            if labels[i]:
                continue
            cur += 1
            stack, labels[i] = [i], cur
            while stack:
                p = stack.pop()
                for q in np.flatnonzero((D[p] <= mind)
                                        & (labels == 0)):
                    labels[q] = cur
                    stack.append(int(q))
        # drop clusters outside [lo,hi] to label 0, renumber by
        # first occurrence
        out = np.zeros_like(labels)
        nxt = 0
        for c in range(1, cur + 1):
            members = np.flatnonzero(labels == c)
            if lo <= len(members) <= hi:
                nxt += 1
                out[members] = nxt
        return multi_out(it, [out.reshape(-1, 1).astype(float),
                              np.array([[float(nxt)]])])

    def b_merge(it, a):
        need("pcmerge", a, 3, 3)
        la = loc_of("pcmerge", a[0])
        lb = loc_of("pcmerge", a[1])
        step = scalar("pcmerge", a[2], "gridStep", nonnegative=True)
        loc = np.vstack([la, lb])
        if step > 0:
            loc = grid_average(loc, step)
        return make_pc(loc)

    def tform_of(name, v):
        if is_struct(v):
            f = fields(v)
            if "Rotation" in f and "Translation" in f:
                R = np.asarray(f["Rotation"], float)
                t = np.asarray(f["Translation"], float).ravel()
                if R.shape != (3, 3) or t.size != 3:
                    err(name, "tform نامعتبر است")
                return R, t
            err(name, "tform باید rigidtform3d/affinetform3d باشد")
        A = mat(name, v, "tform")
        if A.shape != (4, 4) or not np.allclose(
                A[3], [0, 0, 0, 1], atol=1e-9):
            err(name, "tform ماتریس ۴×۴ همگن است")
        return A[:3, :3], A[:3, 3]

    def b_transform(it, a):
        need("pctransform", a, 2, 2)
        f = pc_of("pctransform", a[0])
        R, t = tform_of("pctransform", a[1])
        loc = np.asarray(f["Location"], float) @ R.T + t
        kw = {}
        if "Normal" in f:
            # inverse-transpose for affine correctness
            try:
                N = np.asarray(f["Normal"], float) @ \
                    np.linalg.inv(R).T
            except np.linalg.LinAlgError:
                err("pctransform", "tform تکین است")
            nn = np.linalg.norm(N, axis=1, keepdims=True)
            kw["normal"] = np.divide(N, nn, out=np.zeros_like(N),
                                     where=nn > 0)
        if "Color" in f:
            kw["color"] = np.asarray(f["Color"], float)
        if "Intensity" in f:
            kw["intensity"] = np.asarray(f["Intensity"], float)
        return make_pc(loc, **kw)

    def make_tform(name, cls):
        def f(it, a):
            need(name, a, 1, 2)
            if len(a) == 1:
                A = mat(name, a[0], "A")
                if A.shape != (4, 4) or not np.allclose(
                        A[3], [0, 0, 0, 1], atol=1e-9):
                    err(name, "A ماتریس ۴×۴ همگن است")
                R, t = A[:3, :3], A[:3, 3]
            else:
                R = mat(name, a[0], "R")
                t = mat(name, a[1], "t").ravel()
                if R.shape != (3, 3) or t.size != 3:
                    err(name, "R سه‌درسه و t سه‌تایی است")
            if cls == "rigidtform3d" and not np.allclose(
                    R @ R.T, np.eye(3), atol=1e-8):
                err(name, "R چرخش متعامد است")
            A = np.eye(4); A[:3, :3] = R; A[:3, 3] = t
            return struct_of({"Rotation": R,
                              "Translation": t.reshape(1, 3),
                              "A": A, "TformClass": cls})
        return f

    def b_remove_invalid(it, a):
        need("removeInvalidPoints", a, 1, 1)
        f = pc_of("removeInvalidPoints", a[0])
        loc = np.asarray(f["Location"], float)
        keep = np.flatnonzero(np.all(np.isfinite(loc), axis=1))
        return multi_out(it, [subset(f, keep),
                              (keep + 1).reshape(-1, 1).astype(float)])

    def b_roi(it, a):
        need("findPointsInROI", a, 2, 2)
        loc = loc_of("findPointsInROI", a[0])
        roi = mat("findPointsInROI", a[1], "roi").ravel()
        if roi.size != 6 or np.any(roi[0::2] > roi[1::2]):
            err("findPointsInROI",
                "roi برابر [xmin xmax ymin ymax zmin zmax] است")
        m = np.all((loc >= roi[0::2]) & (loc <= roi[1::2]), axis=1)
        return (np.flatnonzero(m) + 1).reshape(-1, 1).astype(float)

    def b_select(it, a):
        need("select", a, 2, 2)
        f = pc_of("select", a[0])
        idx = mat("select", a[1], "indices").ravel()
        n = np.asarray(f["Location"]).shape[0]
        if np.any(idx != np.round(idx)) or np.any(idx < 1) \
                or np.any(idx > n):
            err("select", "indices در [1,Count] صحیح‌اند")
        return subset(f, idx.astype(int) - 1)

    def b_pcwrite(it, a):
        need("pcwrite", a, 2)
        f = pc_of("pcwrite", a[0])
        path = text("pcwrite", a[1], "filename")
        o = nv("pcwrite", a[2:], ["Encoding"])
        enc = text("pcwrite", o["Encoding"], "Encoding",
                   ["ascii", "binary"]) if "Encoding" in o else "ascii"
        if enc != "ascii":
            err("pcwrite", "فقط Encoding ascii پشتیبانی می‌شود")
        loc = np.asarray(f["Location"], float)
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".ply", ".pcd"):
            err("pcwrite", "پسوند .ply یا .pcd است")
        try:
            with open(path, "w", encoding="ascii") as fh:
                if ext == ".ply":
                    fh.write("ply\nformat ascii 1.0\n"
                              f"element vertex {len(loc)}\n"
                              "property float x\nproperty float y\n"
                              "property float z\nend_header\n")
                else:
                    fh.write("# .PCD v0.7\nVERSION 0.7\n"
                              "FIELDS x y z\nSIZE 4 4 4\n"
                              "TYPE F F F\nCOUNT 1 1 1\n"
                              f"WIDTH {len(loc)}\nHEIGHT 1\n"
                              "VIEWPOINT 0 0 0 1 0 0 0\n"
                              f"POINTS {len(loc)}\nDATA ascii\n")
                for p in loc:
                    fh.write("%.17g %.17g %.17g\n" % tuple(p))
        except OSError as e:
            err("pcwrite", f"نوشتن فایل نشد: {e.strerror}")
        return np.array([[1.0]])

    def b_pcread(it, a):
        need("pcread", a, 1, 1)
        path = text("pcread", a[0], "filename")
        try:
            with open(path, encoding="ascii", errors="strict") as fh:
                lines = fh.read().splitlines()
        except OSError as e:
            err("pcread", f"خواندن فایل نشد: {e.strerror}")
        except UnicodeDecodeError:
            err("pcread", "فقط PLY/PCD اسکی پشتیبانی می‌شود")
        start = None
        for i, ln in enumerate(lines):
            if ln.strip() in ("end_header", "DATA ascii"):
                start = i + 1
                break
            if ln.startswith("DATA") and "ascii" not in ln:
                err("pcread", "فقط DATA ascii پشتیبانی می‌شود")
            if ln.startswith("format") and "ascii" not in ln:
                err("pcread", "فقط format ascii پشتیبانی می‌شود")
        if start is None:
            err("pcread", "سربرگ PLY/PCD یافت نشد")
        pts = []
        for ln in lines[start:]:
            parts = ln.split()
            if len(parts) < 3:
                continue
            try:
                pts.append([float(parts[0]), float(parts[1]),
                            float(parts[2])])
            except ValueError:
                err("pcread", "سطر نقطه نامعتبر است")
        return make_pc(np.array(pts).reshape(-1, 3))

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("pointCloud", b_point_cloud,
        "pc = pointCloud(xyz,Name,Value)\nابر نقطه‌ای M×3 با "
        "Color/Normal/Intensity و Count و کران‌ها (ساختار).\n"
        "مثال: pc = pointCloud([0 0 0;1 0 0;0 1 0])", (-1, 1))
    add("pcdownsample", b_downsample,
        "out = pcdownsample(pc,'gridAverage',gridStep) یا "
        "'random',pct یا 'nonuniformGridSample',maxNumPoints\n"
        "کاهش نمونه؛ gridAverage میانگین هر وکسل است.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); q = pcdownsample(pc,'gridAverage',0.5)", (-1, 1))
    add("pcdenoise", b_denoise,
        "[out,indices] = pcdenoise(pc,'NumNeighbors',k,"
        "'Threshold',t)\nحذف نویز با میانگین فاصلهٔ k همسایه "
        "(پیش‌فرض k=4 و t=1).\nمثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); q = pcdenoise(pc)", (-1, 2))
    add("pcnormals", b_normals,
        "n = pcnormals(pc,k)\nنرمال PCA از k همسایه (پیش‌فرض "
        "6)، جهت به سوی مبدأ.\nمثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); n = pcnormals(pc,4)", (-1, 1))
    add("pcfitplane", b_fitplane,
        "[model,inliers,outliers] = pcfitplane(pc,maxDistance,"
        "Name,Value)\nبرازش صفحه با ReferenceVector و "
        "MaxAngularDistance؛ model.Parameters برابر [a b c d].\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); m = pcfitplane(pc,0.1)", (-1, 3))
    add("pcfitsphere", b_fitsphere,
        "[model,inliers,outliers] = pcfitsphere(pc,maxDistance)\n"
        "برازش کره؛ model.Center و model.Radius.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); m = pcfitsphere(pc,0.1)", (-1, 3))
    add("pcfitcylinder", b_fitcylinder,
        "[model,inliers,outliers] = pcfitcylinder(pc,maxDistance,"
        "'ReferenceVector',v)\nبرازش استوانه؛ model.Center و "
        "Orientation و Radius و Height.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); m = pcfitcylinder(pc,0.1,'ReferenceVector',[0 0 1])", (-1, 3))
    add("pcsegdist", b_segdist,
        "[labels,numClusters] = pcsegdist(pc,minDistance,"
        "'NumClusterPoints',[lo hi])\nخوشه‌بندی اقلیدسی؛ برچسب "
        "0 یعنی بیرون بازهٔ اندازه.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); [l,n] = pcsegdist(pc,0.5)", (-1, 2))
    add("pcmerge", b_merge,
        "out = pcmerge(a,b,gridStep)\nادغام دو ابر با میانگین "
        "وکسل gridStep (0 یعنی الحاق ساده).\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); q = pcmerge(pc,pc,0.1)", (-1, 1))
    add("pctransform", b_transform,
        "out = pctransform(pc,tform)\nتبدیل همگن ۴×۴ یا "
        "rigidtform3d/affinetform3d (پیش‌ضرب).\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); q = pctransform(pc,rigidtform3d(eye(3),[1 0 0]))",
        (-1, 1))
    add("rigidtform3d", make_tform("rigidtform3d", "rigidtform3d"),
        "t = rigidtform3d(R,translation) یا rigidtform3d(A)\n"
        "تبدیل صلب سه‌بعدی (ساختار) با Rotation و Translation.\n"
        "مثال: t = rigidtform3d(eye(3),[1 2 3])", (-1, 1))
    add("affinetform3d", make_tform("affinetform3d", "affinetform3d"),
        "t = affinetform3d(A) یا affinetform3d(R,translation)\n"
        "تبدیل آفین سه‌بعدی (ساختار).\n"
        "مثال: t = affinetform3d(eye(4))", (-1, 1))
    add("pcwrite", b_pcwrite,
        "pcwrite(pc,filename)\nنوشتن PLY/PCD اسکی.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); pcwrite(pc,'cloud.ply')", (-1, 1))
    add("pcread", b_pcread,
        "pc = pcread(filename)\nخواندن PLY/PCD اسکی.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); pcwrite(pc,'cloud.ply'); pc = pcread('cloud.ply')", (-1, 1))
    add("removeInvalidPoints", b_remove_invalid,
        "[out,indices] = removeInvalidPoints(pc)\nحذف نقطه‌های "
        "NaN/Inf.\nمثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); q = removeInvalidPoints(pc)", (-1, 2))
    add("findPointsInROI", b_roi,
        "idx = findPointsInROI(pc,[xmin xmax ymin ymax zmin zmax])\n"
        "شاخص نقطه‌های درون جعبه.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); idx = findPointsInROI(pc,[-1 1 -1 1 -1 1])", (-1, 1))
    add("select", b_select,
        "out = select(pc,indices)\nزیرمجموعهٔ ابر با شاخص‌ها.\n"
        "مثال: pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); q = select(pc,[1 3])", (-1, 1))
    return S
